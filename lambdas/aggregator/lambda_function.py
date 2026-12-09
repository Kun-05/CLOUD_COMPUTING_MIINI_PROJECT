"""
AWS Lambda Aggregator — Merges partial batch JSON results into summary.json.

Input event schema (from AWS Step Functions after Map state completes):
{
  "bucket": "retailrocket-serverless-project",
  "run_id": "run-001",
  "output_prefix": "output",
  "worker_results": [
    {"batch_id": "batch-0001", "partial_key": "output/run-001/partials/batch-0001.json", ...},
    ...
  ]
}

Output written to S3:
  s3://<bucket>/<output_prefix>/<run_id>/summary.json
"""

import json
import logging
import os
import time
from collections import Counter
from datetime import datetime, timezone

logger = logging.getLogger()
logger.setLevel(logging.INFO)

_s3_client = None


def get_s3():
    global _s3_client
    if _s3_client is None:
        import boto3
        _s3_client = boto3.client("s3")
    return _s3_client


def merge_partials(partials: list[dict], run_id: str) -> dict:
    t0 = time.perf_counter()

    total_events = 0
    view_count = 0
    addtocart_count = 0
    transaction_count = 0
    invalid_rows = 0

    events_by_hour = Counter()
    events_by_day = Counter()
    item_views = Counter()
    worker_durations_ms = []
    worker_handler_ms = []

    for part in partials:
        total_events += int(part.get("total_events", 0))
        view_count += int(part.get("view_count", 0))
        addtocart_count += int(part.get("addtocart_count", 0))
        transaction_count += int(part.get("transaction_count", 0))
        invalid_rows += int(part.get("invalid_rows", 0))

        for h, c in part.get("events_by_hour", {}).items():
            events_by_hour[h] += int(c)
        for d, c in part.get("events_by_day", {}).items():
            events_by_day[d] += int(c)
        for item_id, c in part.get("item_views", {}).items():
            item_views[item_id] += int(c)

        if "duration_ms" in part:
            worker_durations_ms.append(float(part["duration_ms"]))
        if "total_handler_ms" in part:
            worker_handler_ms.append(float(part["total_handler_ms"]))

    agg_ms = round((time.perf_counter() - t0) * 1000, 2)
    tx_to_view = round(transaction_count / view_count, 6) if view_count > 0 else 0.0

    return {
        "run_id": run_id,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "timezone": "UTC",
        "batch_count": len(partials),
        "total_events": total_events,
        "view_count": view_count,
        "addtocart_count": addtocart_count,
        "transaction_count": transaction_count,
        "invalid_rows": invalid_rows,
        "transaction_to_view_ratio": tx_to_view,
        "ratio_note": "Event ratio (transactions / views), not unique-visitor conversion rate.",
        "events_by_hour": dict(sorted(events_by_hour.items())),
        "events_by_day": dict(sorted(events_by_day.items())),
        "top_10_viewed_items": [
            {"itemid": k, "views": v} for k, v in item_views.most_common(10)
        ],
        "worker_stats": {
            "count": len(worker_durations_ms),
            "avg_parse_ms": round(sum(worker_durations_ms) / len(worker_durations_ms), 2) if worker_durations_ms else 0.0,
            "max_parse_ms": round(max(worker_durations_ms), 2) if worker_durations_ms else 0.0,
            "avg_handler_ms": round(sum(worker_handler_ms) / len(worker_handler_ms), 2) if worker_handler_ms else 0.0,
            "max_handler_ms": round(max(worker_handler_ms), 2) if worker_handler_ms else 0.0,
            "sum_handler_ms": round(sum(worker_handler_ms), 2),
        },
        "aggregator_merge_ms": agg_ms,
        "aggregator_memory_limit_mb": int(os.environ.get("AWS_LAMBDA_FUNCTION_MEMORY_SIZE", "0")),
    }


def lambda_handler(event, context):
    handler_start = time.perf_counter()

    bucket = event["bucket"]
    run_id = event["run_id"]
    output_prefix = event.get("output_prefix", "output").strip("/")
    worker_results = event.get("worker_results", [])

    s3 = get_s3()
    partials = []

    if worker_results:
        partial_keys = [w["partial_key"] for w in worker_results if "partial_key" in w]
    else:
        # Fallback: list partials directly from S3 under output/<run_id>/partials/
        prefix = f"{output_prefix}/{run_id}/partials/"
        paginator = s3.get_paginator("list_objects_v2")
        partial_keys = []
        for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
            for obj in page.get("Contents", []):
                if obj["Key"].endswith(".json"):
                    partial_keys.append(obj["Key"])

    logger.info("Aggregator start | run_id=%s partials=%d", run_id, len(partial_keys))

    for pkey in partial_keys:
        obj = s3.get_object(Bucket=bucket, Key=pkey)
        partials.append(json.loads(obj["Body"].read().decode("utf-8")))

    summary = merge_partials(partials, run_id=run_id)
    summary["aggregator_total_handler_ms"] = round((time.perf_counter() - handler_start) * 1000, 2)

    summary_key = f"{output_prefix}/{run_id}/summary.json"
    s3.put_object(
        Bucket=bucket,
        Key=summary_key,
        Body=json.dumps(summary, indent=2).encode("utf-8"),
        ContentType="application/json",
    )

    logger.info(
        "Aggregator done | run_id=%s total_events=%d summary=s3://%s/%s duration_ms=%.2f",
        run_id,
        summary["total_events"],
        bucket,
        summary_key,
        summary["aggregator_total_handler_ms"],
    )

    return {
        "run_id": run_id,
        "summary_key": summary_key,
        "batch_count": summary["batch_count"],
        "total_events": summary["total_events"],
        "view_count": summary["view_count"],
        "addtocart_count": summary["addtocart_count"],
        "transaction_count": summary["transaction_count"],
        "invalid_rows": summary["invalid_rows"],
        "worker_stats": summary["worker_stats"],
        "aggregator_total_handler_ms": summary["aggregator_total_handler_ms"],
    }
