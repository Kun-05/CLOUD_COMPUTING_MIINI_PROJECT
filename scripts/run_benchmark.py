"""
Automated Benchmark Runner for Retailrocket Serverless Parallel Processing on AWS.

Runs Experiments 1 (Concurrency: 1, 5, 10), 2 (Batch Sizes), and 3 (Memory: 512, 1024, 2048 MB)
against AWS Step Functions + AWS Lambda, recording:
  - Total workflow wall-clock time (ms) vs worker-only average/sum duration
  - Orchestration + S3 overhead
  - Throughput (events / sec)
  - Estimated AWS Lambda + Step Functions cost (USD, ap-southeast-1 on-demand rates)

Example:
  python scripts/run_benchmark.py ^
    --bucket retailrocket-cloud-npc ^
    --prefix input/50k ^
    --state-machine-arn arn:aws:states:ap-southeast-1:123456789012:stateMachine:retailrocket-parallel-workflow ^
    --worker-function retailrocket-clickstream-worker ^
    --experiment concurrency ^
    --concurrencies 1 5 10 ^
    --memory-mb 512 ^
    --batch-size 50000 ^
    --repeats 3
"""

import argparse
import csv
import json
import os
import statistics
import time
from datetime import datetime, timezone

# AWS ap-southeast-1 standard on-demand pricing (USD)
LAMBDA_REQ_PRICE = 0.20 / 1_000_000          # $0.20 per 1M requests
LAMBDA_GB_SEC_PRICE = 0.0000166667           # $0.0000166667 per GB-second (x86_64)
SFN_STATE_TRANSITION_PRICE = 0.025 / 1000    # $0.025 per 1,000 state transitions (Standard)


def estimate_run_cost_usd(batch_count: int, sum_worker_ms: float, worker_mem_mb: int,
                          agg_ms: float, agg_mem_mb: int = 512) -> float:
    total_requests = batch_count + 1
    worker_gb_sec = (sum_worker_ms / 1000.0) * (worker_mem_mb / 1024.0)
    agg_gb_sec = (agg_ms / 1000.0) * (agg_mem_mb / 1024.0)
    # Approximate state transitions: 1 start + Map + (3 per batch) + Aggregator + End
    transitions = 4 + batch_count * 3
    cost = (
        total_requests * LAMBDA_REQ_PRICE
        + (worker_gb_sec + agg_gb_sec) * LAMBDA_GB_SEC_PRICE
        + transitions * SFN_STATE_TRANSITION_PRICE
    )
    return round(cost, 8)


def list_batch_keys(s3, bucket: str, prefix: str) -> list[str]:
    prefix = prefix.strip("/") + "/"
    keys = []
    paginator = s3.get_paginator("list_objects_v2")
    for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
        for obj in page.get("Contents", []):
            k = obj["Key"]
            if k.endswith(".csv") and not os.path.basename(k).startswith("_"):
                keys.append(k)
    return sorted(keys)


def set_lambda_memory(lam, func_name: str, memory_mb: int) -> None:
    lam.update_function_configuration(FunctionName=func_name, MemorySize=memory_mb)
    waiter = lam.get_waiter("function_updated_v2")
    waiter.wait(FunctionName=func_name)
    print(f"[LAMBDA] Updated {func_name} memory -> {memory_mb} MB")


def run_single_execution(sfn, bucket: str, batch_keys: list[str], sm_arn: str,
                         run_id: str, concurrency: int, output_prefix: str = "output") -> dict:
    payload = {
        "bucket": bucket,
        "run_id": run_id,
        "output_prefix": output_prefix,
        "max_concurrency": concurrency,
        "batch_keys": batch_keys,
    }
    t0 = time.perf_counter()
    resp = sfn.start_execution(
        stateMachineArn=sm_arn,
        name=run_id,
        input=json.dumps(payload),
    )
    exec_arn = resp["executionArn"]

    while True:
        desc = sfn.describe_execution(executionArn=exec_arn)
        status = desc["status"]
        if status in ("SUCCEEDED", "FAILED", "TIMED_OUT", "ABORTED"):
            break
        time.sleep(0.75)

    wall_ms = round((time.perf_counter() - t0) * 1000, 2)
    sfn_ms = round((desc["stopDate"] - desc["startDate"]).total_seconds() * 1000, 2)

    if status != "SUCCEEDED":
        raise RuntimeError(f"Execution {run_id} ended with status={status}: {desc.get('cause')}")

    out = json.loads(desc["output"])
    return {
        "status": status,
        "wall_ms": wall_ms,
        "workflow_ms": sfn_ms,
        "output": out,
    }


def append_csv(csv_path: str, rows: list[dict]) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(csv_path)), exist_ok=True)
    fieldnames = [
        "timestamp_utc", "experiment", "run_id", "batch_size", "batch_count",
        "concurrency", "worker_memory_mb", "repeat_idx", "total_events",
        "invalid_rows", "workflow_ms", "avg_worker_ms", "max_worker_ms",
        "sum_worker_ms", "aggregator_ms", "throughput_events_per_sec",
        "estimated_cost_usd",
    ]
    exists = os.path.exists(csv_path)
    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        if not exists:
            w.writeheader()
        for r in rows:
            w.writerow(r)


def main():
    parser = argparse.ArgumentParser(description="Run Retailrocket AWS Step Functions benchmarks.")
    parser.add_argument("--bucket", required=True)
    parser.add_argument("--prefix", required=True, help="S3 prefix containing batch-*.csv")
    parser.add_argument("--state-machine-arn", required=True)
    parser.add_argument("--worker-function", default="retailrocket-clickstream-worker")
    parser.add_argument("--experiment", choices=["concurrency", "batch_size", "memory"], required=True)
    parser.add_argument("--concurrencies", type=int, nargs="+", default=[1, 5, 10])
    parser.add_argument("--memories", type=int, nargs="+", default=[512])
    parser.add_argument("--batch-size", type=int, default=50000)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--out-csv", default="results/benchmark_results.csv")
    parser.add_argument("--out-json", default="results/benchmark_results.json")
    args = parser.parse_args()

    import boto3
    s3 = boto3.client("s3")
    sfn = boto3.client("stepfunctions")
    lam = boto3.client("lambda")

    batch_keys = list_batch_keys(s3, args.bucket, args.prefix)
    if not batch_keys:
        raise SystemExit(f"[ERROR] No CSV batches found in s3://{args.bucket}/{args.prefix}")
    print(f"[INFO] Found {len(batch_keys)} batches under s3://{args.bucket}/{args.prefix}")

    recorded_rows = []
    for mem_mb in args.memories:
        set_lambda_memory(lam, args.worker_function, mem_mb)
        for conc in args.concurrencies:
            wf_times = []
            for rep in range(1, args.repeats + 1):
                ts_tag = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
                run_id = f"{args.experiment}-b{args.batch_size}-c{conc}-m{mem_mb}-r{rep}-{ts_tag}"
                print(f"[RUN] {run_id} ...")
                res = run_single_execution(sfn, args.bucket, batch_keys, args.state_machine_arn, run_id, conc)
                out = res["output"]
                ws = out["worker_stats"]
                wf_ms = res["workflow_ms"]
                total_ev = int(out["total_events"])
                throughput = round(total_ev / (wf_ms / 1000.0), 2) if wf_ms > 0 else 0.0
                est_cost = estimate_run_cost_usd(
                    batch_count=len(batch_keys),
                    sum_worker_ms=float(ws["sum_handler_ms"]),
                    worker_mem_mb=mem_mb,
                    agg_ms=float(out["aggregator_total_handler_ms"]),
                )
                row = {
                    "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                    "experiment": args.experiment,
                    "run_id": run_id,
                    "batch_size": args.batch_size,
                    "batch_count": len(batch_keys),
                    "concurrency": conc,
                    "worker_memory_mb": mem_mb,
                    "repeat_idx": rep,
                    "total_events": total_ev,
                    "invalid_rows": int(out["invalid_rows"]),
                    "workflow_ms": wf_ms,
                    "avg_worker_ms": ws["avg_handler_ms"],
                    "max_worker_ms": ws["max_handler_ms"],
                    "sum_worker_ms": ws["sum_handler_ms"],
                    "aggregator_ms": out["aggregator_total_handler_ms"],
                    "throughput_events_per_sec": throughput,
                    "estimated_cost_usd": est_cost,
                }
                recorded_rows.append(row)
                wf_times.append(wf_ms)
                print(
                    f"      workflow={wf_ms:.0f} ms | avg_worker={ws['avg_handler_ms']:.0f} ms | "
                    f"throughput={throughput:,.0f} ev/s | est_cost=${est_cost:.6f}"
                )
            med = statistics.median(wf_times)
            print(f"  => Median workflow time (conc={conc}, mem={mem_mb}MB): {med:.1f} ms")

    append_csv(args.out_csv, recorded_rows)
    # Also save JSON array for Dashboard import
    existing = []
    if os.path.exists(args.out_json):
        with open(args.out_json, "r", encoding="utf-8") as jf:
            existing = json.load(jf)
    existing.extend(recorded_rows)
    os.makedirs(os.path.dirname(os.path.abspath(args.out_json)), exist_ok=True)
    with open(args.out_json, "w", encoding="utf-8") as jf:
        json.dump(existing, jf, indent=2)
    print(f"[DONE] Saved {len(recorded_rows)} runs -> {args.out_csv} & {args.out_json}")


if __name__ == "__main__":
    main()
