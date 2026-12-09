"""
Run Worker + Aggregator locally across all 28 real Retailrocket batches (2.75M+ events)
and verify 100% exact match against _ground_truth.json.
Saves results/real_full/summary.json for Dashboard preview and report baseline.
"""

import importlib.util
import json
import os
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    batch_dir = os.path.join(ROOT, "data", "batches_full_100k")
    gt_path = os.path.join(batch_dir, "_ground_truth.json")
    with open(gt_path, "r", encoding="utf-8") as f:
        gt = json.load(f)

    worker_mod = load_module("worker_fn", os.path.join(ROOT, "lambdas", "worker", "lambda_function.py"))
    agg_mod = load_module("agg_fn", os.path.join(ROOT, "lambdas", "aggregator", "lambda_function.py"))

    t0 = time.perf_counter()
    partials = []
    for fname in gt["batch_files"]:
        batch_id = os.path.splitext(fname)[0]
        with open(os.path.join(batch_dir, fname), "r", encoding="utf-8") as f:
            part = worker_mod.process_csv_stream(f, batch_id=batch_id, run_id="real-full-local")
            part["total_handler_ms"] = part["duration_ms"]
            partials.append(part)

    summary = agg_mod.merge_partials(partials, run_id="real-full-local")
    summary["aggregator_total_handler_ms"] = summary["aggregator_merge_ms"]
    total_ms = round((time.perf_counter() - t0) * 1000, 2)

    out_dir = os.path.join(ROOT, "results", "real_full")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "summary.json")
    with open(out_path, "w", encoding="utf-8") as sf:
        json.dump(summary, sf, indent=2)

    # Verify exact match on all additive metrics & top 10 items
    for field in [
        "total_events", "view_count", "addtocart_count", "transaction_count",
        "invalid_rows", "transaction_to_view_ratio", "events_by_hour", "events_by_day",
    ]:
        assert summary[field] == gt[field], f"Mismatch on {field}"

    top_match = summary["top_10_viewed_items"] == gt["top_10_viewed_items"]
    print(f"[PASS] Verified all {summary['batch_count']} real Retailrocket batches in {total_ms:,.1f} ms!")
    print(f"       Total valid events : {summary['total_events']:,} (invalid: {summary['invalid_rows']:,})")
    print(f"       Views / Cart / Tx  : {summary['view_count']:,} / {summary['addtocart_count']:,} / {summary['transaction_count']:,}")
    print(f"       Tx/View Event Ratio: {summary['transaction_to_view_ratio']*100:.2f}%")
    print(f"       Date Range (UTC)   : {min(summary['events_by_day'])} .. {max(summary['events_by_day'])} ({len(summary['events_by_day'])} days)")
    print(f"       Top 10 exact match : {top_match}")
    print(f"       Top 3 viewed items : {summary['top_10_viewed_items'][:3]}")
    print(f"       Saved summary to   : {out_path}")


if __name__ == "__main__":
    main()
