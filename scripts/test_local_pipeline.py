"""
End-to-End Local Verification Test for Retailrocket Serverless Pipeline.

Generates a 150,000-row synthetic Retailrocket dataset, splits into 50,000-row batches,
executes the exact Worker & Aggregator core functions locally, and asserts 100% match
against local ground truth. Also writes results/local_test/summary.json for dashboard testing.
"""

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.join(ROOT, "lambdas", "worker"))
sys.path.insert(0, os.path.join(ROOT, "lambdas", "aggregator"))

import prepare_batches
import importlib.util


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    test_dir = os.path.join(ROOT, "results", "local_test")
    batch_dir = os.path.join(test_dir, "batches")
    os.makedirs(batch_dir, exist_ok=True)

    sample_csv = os.path.join(test_dir, "sample_events.csv")
    prepare_batches.generate_sample_csv(sample_csv, num_rows=150_000, seed=42)
    gt = prepare_batches.split_and_verify(sample_csv, batch_dir, batch_size=50_000)

    worker_mod = load_module("worker_fn", os.path.join(ROOT, "lambdas", "worker", "lambda_function.py"))
    agg_mod = load_module("agg_fn", os.path.join(ROOT, "lambdas", "aggregator", "lambda_function.py"))

    partials = []
    for fname in gt["batch_files"]:
        batch_id = os.path.splitext(fname)[0]
        with open(os.path.join(batch_dir, fname), "r", encoding="utf-8") as f:
            part = worker_mod.process_csv_stream(f, batch_id=batch_id, run_id="local-test-001")
            part["total_handler_ms"] = part["duration_ms"]
            partials.append(part)

    summary = agg_mod.merge_partials(partials, run_id="local-test-001")
    summary["aggregator_total_handler_ms"] = summary["aggregator_merge_ms"]

    summary_path = os.path.join(test_dir, "summary.json")
    with open(summary_path, "w", encoding="utf-8") as sf:
        json.dump(summary, sf, indent=2)

    # Strict assertions against ground truth
    for field in [
        "total_events", "view_count", "addtocart_count", "transaction_count",
        "invalid_rows", "transaction_to_view_ratio", "events_by_hour",
        "events_by_day", "top_10_viewed_items",
    ]:
        assert summary[field] == gt[field], f"Mismatch on {field}: {summary[field]} != {gt[field]}"

    print("[PASS] 100% exact match between Worker+Aggregator pipeline and Ground Truth!")
    print(f"       Total valid events : {summary['total_events']:,} (invalid skipped: {summary['invalid_rows']:,})")
    print(f"       Views / Cart / Tx  : {summary['view_count']:,} / {summary['addtocart_count']:,} / {summary['transaction_count']:,}")
    print(f"       Tx/View Event Ratio: {summary['transaction_to_view_ratio']*100:.2f}%")
    print(f"       Summary saved to   : {summary_path}")


if __name__ == "__main__":
    main()
