"""
AWS Lambda Dashboard API — Serverless Backend for Public Web Dashboard.

Compatible with:
  - Amazon API Gateway HTTP API (Payload format v2.0)
  - AWS Lambda Function URL
  - Amazon API Gateway REST API (v1.0 fallback)

Environment Variables:
  BUCKET_NAME        (required) Private S3 bucket containing input/ and output/
  STATE_MACHINE_ARN  (required for POST /run & GET /status) Step Functions ARN
  OUTPUT_PREFIX      (optional, default: "output")
  ALLOWED_ORIGIN     (optional, default: "*") CORS Access-Control-Allow-Origin
  RUN_PASSCODE       (optional, default: "") Passcode to guard POST /run

Endpoints:
  GET  /health
  GET  /runs
  GET  /summary[?run_id=<id>]
  GET  /benchmarks
  POST /run            {"dataset": "input/full_100k", "concurrency": 5, "passcode": "..."}
  GET  /status?execution_arn=<arn>
"""

import base64
import hmac
import json
import logging
import os
import re
from datetime import datetime, timezone

logger = logging.getLogger()
logger.setLevel(logging.INFO)

_s3_client = None
_sfn_client = None

ALLOWED_DATASETS = {
    "input/full_100k": "Full Dataset (2.75M rows · 28 batches × 100k)",
    "input/exp2_100k": "500k Slice (5 batches × 100k)",
    "input/exp2_50k": "500k Slice (10 batches × 50k)",
    "input/exp2_10k": "500k Slice (50 batches × 10k)",
}

SAFE_RUN_ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,80}$")


def get_s3():
    global _s3_client
    if _s3_client is None:
        import boto3
        _s3_client = boto3.client("s3")
    return _s3_client


def get_sfn():
    global _sfn_client
    if _sfn_client is None:
        import boto3
        _sfn_client = boto3.client("stepfunctions")
    return _sfn_client


def _cors_headers() -> dict:
    return {
        "Content-Type": "application/json; charset=utf-8",
        "Access-Control-Allow-Origin": os.environ.get("ALLOWED_ORIGIN", "*"),
        "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type,X-Run-Passcode",
    }


def _response(status_code: int, payload=None) -> dict:
    if status_code == 204:
        return {"statusCode": 204, "headers": _cors_headers(), "body": ""}
    return {
        "statusCode": status_code,
        "headers": _cors_headers(),
        "body": json.dumps(payload, default=str),
    }


def _parse_request(event: dict) -> tuple[str, str, dict, dict, dict]:
    """Normalize HTTP API v2.0, Lambda Function URL, and REST API v1.0 events."""
    http_ctx = event.get("requestContext", {}).get("http")
    if http_ctx:
        method = (http_ctx.get("method") or "GET").upper()
        path = event.get("rawPath") or "/"
    else:
        method = (event.get("httpMethod") or "GET").upper()
        path = event.get("path") or "/"

    # Strip optional stage prefix (e.g. /prod/summary -> /summary)
    stage = event.get("requestContext", {}).get("stage")
    if stage and stage != "$default" and path.startswith(f"/{stage}/"):
        path = path[len(stage) + 1:]

    path = "/" + path.strip("/") if path.strip("/") else "/"
    query = event.get("queryStringParameters") or {}
    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}

    raw_body = event.get("body") or ""
    if raw_body and event.get("isBase64Encoded"):
        raw_body = base64.b64decode(raw_body).decode("utf-8", errors="replace")

    body = {}
    if raw_body:
        try:
            body = json.loads(raw_body)
        except json.JSONDecodeError:
            body = {"_invalid_json": True}

    return method, path, query, headers, body


def _read_s3_json(s3, bucket: str, key: str):
    obj = s3.get_object(Bucket=bucket, Key=key)
    return json.loads(obj["Body"].read().decode("utf-8"))


def _list_completed_runs(s3, bucket: str, output_prefix: str) -> list[dict]:
    prefix = output_prefix.strip("/") + "/"
    runs = []
    paginator = s3.get_paginator("list_objects_v2")
    for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
        for obj in page.get("Contents", []):
            key = obj["Key"]
            if key.endswith("/summary.json"):
                rel = key[len(prefix):]
                parts = rel.split("/")
                if len(parts) == 2 and parts[1] == "summary.json":
                    runs.append({
                        "run_id": parts[0],
                        "summary_key": key,
                        "size_bytes": obj.get("Size", 0),
                        "last_modified": obj["LastModified"].isoformat()
                        if hasattr(obj.get("LastModified"), "isoformat")
                        else str(obj.get("LastModified", "")),
                    })
    runs.sort(key=lambda r: r["last_modified"], reverse=True)
    return runs


def _list_batch_keys(s3, bucket: str, dataset_prefix: str) -> list[str]:
    prefix = dataset_prefix.strip("/") + "/"
    keys = []
    paginator = s3.get_paginator("list_objects_v2")
    for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
        for obj in page.get("Contents", []):
            k = obj["Key"]
            fname = k.rsplit("/", 1)[-1]
            if k.endswith(".csv") and not fname.startswith("_"):
                keys.append(k)
    return sorted(keys)


def handle_health() -> dict:
    return _response(200, {
        "status": "ok",
        "service": "retailrocket-dashboard-api",
        "bucket": os.environ.get("BUCKET_NAME", ""),
        "region": os.environ.get("AWS_REGION", "ap-southeast-1"),
        "passcode_required": bool(os.environ.get("RUN_PASSCODE", "")),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    })


def handle_runs(s3, bucket: str, output_prefix: str) -> dict:
    runs = _list_completed_runs(s3, bucket, output_prefix)
    datasets = [{"prefix": k, "label": v} for k, v in ALLOWED_DATASETS.items()]
    return _response(200, {
        "runs": runs,
        "count": len(runs),
        "datasets": datasets,
    })


def handle_summary(s3, bucket: str, output_prefix: str, query: dict) -> dict:
    run_id = (query.get("run_id") or "").strip()
    if run_id:
        if not SAFE_RUN_ID_RE.match(run_id):
            return _response(400, {"error": "Invalid run_id format."})
        key = f"{output_prefix.strip('/')}/{run_id}/summary.json"
        try:
            data = _read_s3_json(s3, bucket, key)
            return _response(200, data)
        except Exception as exc:
            logger.warning("Summary not found for %s: %s", key, exc)
            return _response(404, {"error": f"Summary not found for run_id={run_id}."})

    runs = _list_completed_runs(s3, bucket, output_prefix)
    if runs:
        latest = runs[0]
        data = _read_s3_json(s3, bucket, latest["summary_key"])
        return _response(200, data)

    # Fallback to pre-uploaded default summary if no Step Functions run exists yet
    for fallback_key in ("results/real_full/summary.json", "dashboard/summary.json"):
        try:
            return _response(200, _read_s3_json(s3, bucket, fallback_key))
        except Exception:
            continue

    return _response(404, {"error": "No summary.json found in S3 bucket."})


def handle_benchmarks(s3, bucket: str) -> dict:
    for key in ("results/benchmark_results.json", "dashboard/benchmark_results.json"):
        try:
            data = _read_s3_json(s3, bucket, key)
            return _response(200, data)
        except Exception:
            continue
    return _response(200, [])


def handle_run(s3, sfn, bucket: str, output_prefix: str, headers: dict, body: dict) -> dict:
    if body.get("_invalid_json"):
        return _response(400, {"error": "Request body must be valid JSON."})

    expected_passcode = os.environ.get("RUN_PASSCODE", "")
    if expected_passcode:
        provided = str(body.get("passcode") or headers.get("x-run-passcode") or "")
        if not hmac.compare_digest(provided, expected_passcode):
            return _response(403, {"error": "Invalid or missing passcode."})

    sm_arn = os.environ.get("STATE_MACHINE_ARN", "").strip()
    if not sm_arn:
        return _response(500, {"error": "STATE_MACHINE_ARN is not configured on Lambda."})

    dataset = str(body.get("dataset") or "input/full_100k").strip().strip("/")
    if dataset not in ALLOWED_DATASETS:
        return _response(400, {
            "error": "Unsupported dataset prefix.",
            "allowed_datasets": list(ALLOWED_DATASETS.keys()),
        })

    try:
        concurrency = int(body.get("concurrency", 5))
    except (TypeError, ValueError):
        return _response(400, {"error": "concurrency must be an integer between 1 and 10."})

    if concurrency < 1 or concurrency > 10:
        return _response(400, {"error": "concurrency must be between 1 and 10."})

    batch_keys = _list_batch_keys(s3, bucket, dataset)
    if not batch_keys:
        return _response(404, {"error": f"No CSV batch files found under s3://{bucket}/{dataset}/."})

    short_ds = dataset.split("/")[-1]
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_id = f"web-{short_ds}-c{concurrency}-{ts}"

    payload = {
        "bucket": bucket,
        "run_id": run_id,
        "output_prefix": output_prefix.strip("/"),
        "max_concurrency": concurrency,
        "batch_keys": batch_keys,
    }

    resp = sfn.start_execution(
        stateMachineArn=sm_arn,
        name=run_id,
        input=json.dumps(payload),
    )

    return _response(202, {
        "run_id": run_id,
        "execution_arn": resp["executionArn"],
        "status": "RUNNING",
        "dataset": dataset,
        "concurrency": concurrency,
        "batch_count": len(batch_keys),
        "started_at": datetime.now(timezone.utc).isoformat(),
    })


def handle_status(sfn, query: dict) -> dict:
    exec_arn = (query.get("execution_arn") or "").strip()
    if not exec_arn:
        return _response(400, {"error": "Missing required query parameter: execution_arn."})

    sm_arn = os.environ.get("STATE_MACHINE_ARN", "").strip()
    if sm_arn:
        # Step Functions execution ARN format:
        # arn:aws:states:<region>:<acct>:execution:<sm_name>:<exec_name>
        expected_prefix = sm_arn.replace(":stateMachine:", ":execution:") + ":"
        if not exec_arn.startswith(expected_prefix):
            return _response(403, {"error": "execution_arn does not belong to this state machine."})

    desc = sfn.describe_execution(executionArn=exec_arn)
    status = desc["status"]
    start_date = desc.get("startDate")
    stop_date = desc.get("stopDate")

    workflow_ms = None
    if start_date and stop_date:
        workflow_ms = round((stop_date - start_date).total_seconds() * 1000, 2)

    result = {
        "execution_arn": exec_arn,
        "run_id": desc.get("name", ""),
        "status": status,
        "start_date": start_date.isoformat() if hasattr(start_date, "isoformat") else str(start_date or ""),
        "stop_date": stop_date.isoformat() if hasattr(stop_date, "isoformat") else str(stop_date or ""),
        "workflow_ms": workflow_ms,
    }

    if status == "SUCCEEDED" and desc.get("output"):
        try:
            result["output"] = json.loads(desc["output"])
        except json.JSONDecodeError:
            result["output"] = desc["output"]
    elif status in ("FAILED", "TIMED_OUT", "ABORTED"):
        result["error"] = desc.get("error", "")
        result["cause"] = desc.get("cause", "")

    return _response(200, result)


def lambda_handler(event, context):
    method, path, query, headers, body = _parse_request(event)

    if method == "OPTIONS":
        return _response(204)

    if method == "GET" and path in ("/", "/health"):
        return handle_health()

    bucket = os.environ.get("BUCKET_NAME", "").strip()
    output_prefix = os.environ.get("OUTPUT_PREFIX", "output").strip("/")
    if not bucket:
        return _response(500, {"error": "BUCKET_NAME is not configured on Lambda."})

    try:
        if method == "GET" and path == "/runs":
            return handle_runs(get_s3(), bucket, output_prefix)

        if method == "GET" and path == "/summary":
            return handle_summary(get_s3(), bucket, output_prefix, query)

        if method == "GET" and path == "/benchmarks":
            return handle_benchmarks(get_s3(), bucket)

        if method == "POST" and path == "/run":
            return handle_run(get_s3(), get_sfn(), bucket, output_prefix, headers, body)

        if method == "GET" and path == "/status":
            return handle_status(get_sfn(), query)

        return _response(404, {"error": f"Route not found: {method} {path}"})
    except Exception as exc:
        logger.exception("Unhandled error on %s %s", method, path)
        return _response(500, {"error": str(exc)})
