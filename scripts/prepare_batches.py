"""
Retailrocket E-Commerce Clickstream — Preprocessing, Batch Splitting & Local Ground-Truth Verification.

Usage:
  1) Split real Kaggle events.csv into batches:
     python scripts/prepare_batches.py --input data/events.csv --out-dir data/batches_50k --batch-size 50000

  2) Generate a realistic synthetic sample (for quick local/AWS smoke testing before downloading Kaggle):
     python scripts/prepare_batches.py --generate-sample 150000 --out-dir data/batches_50k --batch-size 50000

  3) Also upload batches directly to S3:
     python scripts/prepare_batches.py --input data/events.csv --out-dir data/batches_50k --batch-size 50000 --s3-bucket <bucket> --s3-prefix input/50k
"""

import argparse
import csv
import json
import os
import random
import time
from collections import Counter
from datetime import datetime, timezone

VALID_EVENTS = {"view", "addtocart", "transaction"}


def generate_sample_csv(out_csv: str, num_rows: int, seed: int = 42) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(out_csv)), exist_ok=True)
    rng = random.Random(seed)
    # Retailrocket timestamps are Unix epoch in milliseconds (May-Sep 2015)
    base_ms = 1433221332117
    item_pool = [rng.randint(10000, 499999) for _ in range(500)]
    hot_items = item_pool[:25]

    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "visitorid", "event", "itemid", "transactionid"])
        for i in range(num_rows):
            # Inject ~0.2% malformed rows to verify worker validation
            if i % 500 == 499:
                writer.writerow(["bad_ts", "12345", "unknown_evt", "", ""])
                continue
            ts = base_ms + rng.randint(0, 14 * 24 * 3600 * 1000)
            visitor = rng.randint(1, 50000)
            r = rng.random()
            if r < 0.90:
                evt = "view"
                tx = ""
            elif r < 0.975:
                evt = "addtocart"
                tx = ""
            else:
                evt = "transaction"
                tx = str(rng.randint(1, 20000))
            item = rng.choice(hot_items) if rng.random() < 0.35 else rng.choice(item_pool)
            writer.writerow([ts, visitor, evt, item, tx])
    print(f"[INFO] Generated synthetic Retailrocket CSV: {out_csv} ({num_rows:,} rows)")


def split_and_verify(input_csv: str, out_dir: str, batch_size: int, max_rows: int | None = None) -> dict:
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.perf_counter()

    # Ground-truth counters for local verification
    total_rows = 0
    valid_events = 0
    invalid_rows = 0
    event_counts = Counter()
    events_by_hour = Counter()
    events_by_day = Counter()
    item_views = Counter()

    batch_idx = 0
    rows_in_batch = 0
    writer = None
    out_file = None
    batch_files = []

    def open_next_batch():
        nonlocal batch_idx, rows_in_batch, writer, out_file
        if out_file:
            out_file.close()
        batch_idx += 1
        rows_in_batch = 0
        fname = f"batch-{batch_idx:04d}.csv"
        fpath = os.path.join(out_dir, fname)
        batch_files.append(fname)
        out_file = open(fpath, "w", newline="", encoding="utf-8")
        writer = csv.writer(out_file)
        writer.writerow(["timestamp", "visitorid", "event", "itemid", "transactionid"])

    with open(input_csv, "r", encoding="utf-8", errors="replace") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if max_rows is not None and total_rows >= max_rows:
                break
            if rows_in_batch == 0 or rows_in_batch >= batch_size:
                open_next_batch()

            ts_raw = (row.get("timestamp") or "").strip()
            visitor = (row.get("visitorid") or "").strip()
            evt = (row.get("event") or "").strip().lower()
            itemid = (row.get("itemid") or "").strip()
            txid = (row.get("transactionid") or "").strip()

            writer.writerow([ts_raw, visitor, evt, itemid, txid])
            rows_in_batch += 1
            total_rows += 1

            # Local ground-truth validation (exact same rules as Worker Lambda)
            if evt not in VALID_EVENTS or not itemid or not ts_raw:
                invalid_rows += 1
                continue
            try:
                ts_ms = int(ts_raw)
                dt = datetime.fromtimestamp(ts_ms / 1000.0, tz=timezone.utc)
            except (ValueError, OSError):
                invalid_rows += 1
                continue

            valid_events += 1
            event_counts[evt] += 1
            events_by_hour[f"{dt.hour:02d}"] += 1
            events_by_day[dt.strftime("%Y-%m-%d")] += 1
            if evt == "view":
                item_views[itemid] += 1

    if out_file:
        out_file.close()

    elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
    view_c = event_counts["view"]
    tx_c = event_counts["transaction"]
    ground_truth = {
        "source_file": os.path.basename(input_csv),
        "batch_size": batch_size,
        "batch_count": len(batch_files),
        "batch_files": batch_files,
        "total_rows_read": total_rows,
        "total_events": valid_events,
        "view_count": view_c,
        "addtocart_count": event_counts["addtocart"],
        "transaction_count": tx_c,
        "invalid_rows": invalid_rows,
        "transaction_to_view_ratio": round(tx_c / view_c, 6) if view_c > 0 else 0.0,
        "events_by_hour": dict(sorted(events_by_hour.items())),
        "events_by_day": dict(sorted(events_by_day.items())),
        "top_10_viewed_items": [
            {"itemid": k, "views": v} for k, v in item_views.most_common(10)
        ],
        "local_processing_ms": elapsed_ms,
        "timezone": "UTC",
    }

    gt_path = os.path.join(out_dir, "_ground_truth.json")
    with open(gt_path, "w", encoding="utf-8") as gf:
        json.dump(ground_truth, gf, indent=2)

    print(
        f"[OK] Split {total_rows:,} rows into {len(batch_files)} batches "
        f"(batch_size={batch_size:,}) in {elapsed_ms} ms."
    )
    print(
        f"     Valid={valid_events:,} | Invalid={invalid_rows:,} | "
        f"Views={view_c:,} | AddToCart={event_counts['addtocart']:,} | Transactions={tx_c:,}"
    )
    print(f"     Ground truth saved to: {gt_path}")
    return ground_truth


def upload_batches_to_s3(out_dir: str, batch_files: list[str], bucket: str, prefix: str) -> None:
    import boto3

    s3 = boto3.client("s3")
    prefix = prefix.strip("/")
    for idx, fname in enumerate(batch_files, 1):
        local_path = os.path.join(out_dir, fname)
        key = f"{prefix}/{fname}" if prefix else fname
        s3.upload_file(local_path, bucket, key)
        if idx % 10 == 0 or idx == len(batch_files):
            print(f"[S3] Uploaded {idx}/{len(batch_files)} -> s3://{bucket}/{key}")


def main():
    parser = argparse.ArgumentParser(description="Prepare Retailrocket batches for AWS Lambda.")
    parser.add_argument("--input", type=str, help="Path to Kaggle events.csv")
    parser.add_argument("--generate-sample", type=int, default=0,
                        help="Generate synthetic sample CSV with N rows if Kaggle file not yet downloaded")
    parser.add_argument("--out-dir", type=str, required=True, help="Directory to save batch CSVs")
    parser.add_argument("--batch-size", type=int, default=50000, help="Rows per batch CSV (default: 50000)")
    parser.add_argument("--max-rows", type=int, default=None, help="Optional cap on total rows to process")
    parser.add_argument("--s3-bucket", type=str, default=None, help="Optional S3 bucket to upload batches")
    parser.add_argument("--s3-prefix", type=str, default="input", help="S3 key prefix (default: input)")
    args = parser.parse_args()

    input_csv = args.input
    if args.generate_sample > 0:
        input_csv = os.path.join(args.out_dir, "_sample_events.csv")
        generate_sample_csv(input_csv, args.generate_sample)

    if not input_csv or not os.path.exists(input_csv):
        raise SystemExit("[ERROR] Provide --input path/to/events.csv or --generate-sample N")

    gt = split_and_verify(input_csv, args.out_dir, args.batch_size, args.max_rows)

    if args.s3_bucket:
        upload_batches_to_s3(args.out_dir, gt["batch_files"], args.s3_bucket, args.s3_prefix)


if __name__ == "__main__":
    main()
