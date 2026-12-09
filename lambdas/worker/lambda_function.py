"""
AWS Lambda Worker — Retailrocket Clickstream Batch Processor.

Input event schema (from AWS Step Functions Map state):
{
  "bucket": "retailrocket-serverless-project",
  "key": "input/50k/batch-0001.csv",
  "run_id": "run-001",
  "output_prefix": "output"   # optional, default "output"
}

Output written to S3:
  s3://<bucket>/<output_prefix>/<run_id>/<batch_id>.json
"""

import csv
import io
import json
import logging
import os
import time
from collections import Counter
from datetime import datetime, timezone

logger = logging.getLogger()
logger.setLevel(logging.INFO)

VALID_EVENTS = {"view", "addtocart", "transaction"}

_s3_client = None


def get_s3():
    global _s3_client
    if _s3_client is None:
        import boto3
        _s3_client = boto3.client("s3")
    return _s3_client


def process_csv_stream(text_stream, batch_id: str, run_id: str) -> dict:
    t0 = time.perf_counter()

    total_events = 0
    invalid_rows = 0
    event_counts = Counter()
    events_by_hour = Counter()
    events_by_day = Counter()
    item_views = Counter()

    reader = csv.DictReader(text_stream)
    for row in reader:
        ts_raw = (row.get("timestamp") or "").strip()
        evt = (row.get("event") or "").strip().lower()
        itemid = (row.get("itemid") or "").strip()

        if evt not in VALID_EVENTS or not itemid or not ts_raw:
            invalid_rows += 1
            continue

        try:
            ts_ms = int(ts_raw)
            dt = datetime.fromtimestamp(ts_ms / 1000.0, tz=timezone.utc)
        except (ValueError, OSError):
            invalid_rows += 1
            continue

        total_events += 1
        event_counts[evt] += 1
        events_by_hour[f"{dt.hour:02d}"] += 1
        events_by_day[dt.strftime("%Y-%m-%d")] += 1
        if evt == "view":
            item_views[itemid] += 1

    duration_ms = round((time.perf_counter() - t0) * 1000, 2)

    return {
        "batch_id": batch_id,
        "run_id": run_id,
        "total_events": total_events,
        "view_count": event_counts["view"],
        "addtocart_count": event_counts["addtocart"],
        "transaction_count": event_counts["transaction"],
        "invalid_rows": invalid_rows,
        "events_by_hour": dict(sorted(events_by_hour.items())),
        "events_by_day": dict(sorted(events_by_day.items())),
        "item_views": dict(item_views),
        "duration_ms": duration_ms,
        "memory_limit_mb": int(os.environ.get("AWS_LAMBDA_FUNCTION_MEMORY_SIZE", "0")),
        "timezone": "UTC",
    }


def lambda_handler(event, context):
    handler_start = time.perf_counter()

    bucket = event["bucket"]
    key = event["key"]
    run_id = event["run_id"]
    output_prefix = event.get("output_prefix", "output").strip("/")

    batch_filename = os.path.basename(key)
    batch_id = os.path.splitext(batch_filename)[0]

    logger.info("Worker start | run_id=%s batch_id=%s s3://%s/%s", run_id, batch_id, bucket, key)

    s3 = get_s3()
    obj = s3.get_object(Bucket=bucket, Key=key)
    raw_bytes = obj["Body"].read()
    text_stream = io.StringIO(raw_bytes.decode("utf-8", errors="replace"))

    result = process_csv_stream(text_stream, batch_id=batch_id, run_id=run_id)
    result["total_handler_ms"] = round((time.perf_counter() - handler_start) * 1000, 2)
    result["source_key"] = key

    out_key = f"{output_prefix}/{run_id}/partials/{batch_id}.json"
    s3.put_object(
        Bucket=bucket,
        Key=out_key,
        Body=json.dumps(result).encode("utf-8"),
        ContentType="application/json",
    )

    logger.info(
        "Worker done | batch_id=%s events=%d invalid=%d duration_ms=%.2f out=%s",
        batch_id,
        result["total_events"],
        result["invalid_rows"],
        result["total_handler_ms"],
        out_key,
    )

    # Return lightweight metadata to Step Functions (avoids 256 KB Step Functions payload limit)
    return {
        "batch_id": batch_id,
        "partial_key": out_key,
        "total_events": result["total_events"],
        "invalid_rows": result["invalid_rows"],
        "duration_ms": result["duration_ms"],
        "total_handler_ms": result["total_handler_ms"],
    }
