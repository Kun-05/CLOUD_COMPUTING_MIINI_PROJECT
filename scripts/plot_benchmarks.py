"""
Generate 300-DPI Benchmark Charts from results/benchmark_results.csv for Final Report & Slides.

Usage:
  python scripts/plot_benchmarks.py --input results/benchmark_results.csv --out-dir results/charts
"""

import argparse
import csv
import os
import statistics
from collections import defaultdict

import matplotlib.pyplot as plt

plt.rcParams["font.sans-serif"] = ["Arial", "DejaVu Sans"]


def load_rows(csv_path: str) -> list[dict]:
    with open(csv_path, "r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def plot_concurrency(rows: list[dict], out_dir: str) -> None:
    sub = [r for r in rows if r["experiment"] == "concurrency"]
    if not sub:
        return
    grouped = defaultdict(list)
    for r in sub:
        grouped[int(r["concurrency"])].append(r)

    concs = sorted(grouped.keys())
    med_wf = [statistics.median(float(x["workflow_ms"]) / 1000.0 for x in grouped[c]) for c in concs]
    med_tp = [statistics.median(float(x["throughput_events_per_sec"]) for x in grouped[c]) for c in concs]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.2), dpi=300)
    labels = [f"C = {c}" for c in concs]

    bars1 = ax1.bar(labels, med_wf, color=["#64748B", "#0284C7", "#FF9900"][:len(concs)], width=0.5)
    ax1.set_title("Total Workflow Runtime vs. Concurrency", fontweight="bold")
    ax1.set_ylabel("Median Workflow Time (seconds)")
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    for b, v in zip(bars1, med_wf):
        ax1.text(b.get_x() + b.get_width() / 2, v + max(med_wf) * 0.02, f"{v:.2f}s", ha="center", fontweight="bold")

    bars2 = ax2.bar(labels, med_tp, color=["#64748B", "#059669", "#7C3AED"][:len(concs)], width=0.5)
    ax2.set_title("Throughput vs. Concurrency", fontweight="bold")
    ax2.set_ylabel("Events / Second")
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    for b, v in zip(bars2, med_tp):
        ax2.text(b.get_x() + b.get_width() / 2, v + max(med_tp) * 0.02, f"{v:,.0f}", ha="center", fontweight="bold")

    plt.tight_layout()
    out = os.path.join(out_dir, "exp1_concurrency.png")
    plt.savefig(out, dpi=300, bbox_inches="tight")
    plt.close()
    print(f"[CHART] Saved {out}")


def plot_batch_size(rows: list[dict], out_dir: str) -> None:
    sub = [r for r in rows if r["experiment"] == "batch_size"]
    if not sub:
        return
    grouped = defaultdict(list)
    for r in sub:
        grouped[int(r["batch_size"])].append(r)

    bsizes = sorted(grouped.keys())
    med_wf = [statistics.median(float(x["workflow_ms"]) / 1000.0 for x in grouped[b]) for b in bsizes]
    med_wk = [statistics.median(float(x["avg_worker_ms"]) / 1000.0 for x in grouped[b]) for b in bsizes]

    fig, ax = plt.subplots(figsize=(7.0, 4.2), dpi=300)
    labels = [f"{b//1000}k rows" for b in bsizes]
    x = range(len(labels))
    w = 0.35
    ax.bar([i - w / 2 for i in x], med_wf, width=w, label="Total Workflow (s)", color="#0284C7")
    ax.bar([i + w / 2 for i in x], med_wk, width=w, label="Avg Worker (s)", color="#FF9900")
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels)
    ax.set_ylabel("Median Duration (seconds)")
    ax.set_title("Impact of Batch Size on Workflow & Worker Runtime", fontweight="bold")
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    plt.tight_layout()
    out = os.path.join(out_dir, "exp2_batch_size.png")
    plt.savefig(out, dpi=300, bbox_inches="tight")
    plt.close()
    print(f"[CHART] Saved {out}")


def plot_memory(rows: list[dict], out_dir: str) -> None:
    sub = [r for r in rows if r["experiment"] == "memory"]
    if not sub:
        return
    grouped = defaultdict(list)
    for r in sub:
        grouped[int(r["worker_memory_mb"])].append(r)

    mems = sorted(grouped.keys())
    med_wk = [statistics.median(float(x["avg_worker_ms"]) for x in grouped[m]) for m in mems]
    med_cost = [statistics.median(float(x["estimated_cost_usd"]) * 1000.0 for x in grouped[m]) for m in mems]

    fig, ax1 = plt.subplots(figsize=(7.2, 4.2), dpi=300)
    labels = [f"{m} MB" for m in mems]
    ax1.bar(labels, med_wk, color="#0284C7", width=0.45, label="Avg Worker Duration (ms)")
    ax1.set_ylabel("Avg Worker Duration (ms)", color="#0284C7", fontweight="bold")
    ax1.grid(axis="y", linestyle="--", alpha=0.4)

    ax2 = ax1.twinx()
    ax2.plot(labels, med_cost, color="#DC2626", marker="o", linewidth=2.2, label="Est. Cost ($ × 10^-3)")
    ax2.set_ylabel("Estimated Cost (milli-USD / run)", color="#DC2626", fontweight="bold")
    ax1.set_title("Lambda Memory Tuning: Latency vs. Estimated Cost", fontweight="bold")

    plt.tight_layout()
    out = os.path.join(out_dir, "exp3_memory_cost.png")
    plt.savefig(out, dpi=300, bbox_inches="tight")
    plt.close()
    print(f"[CHART] Saved {out}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="results/benchmark_results.csv")
    parser.add_argument("--out-dir", default="results/charts")
    args = parser.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    rows = load_rows(args.input)
    plot_concurrency(rows, args.out_dir)
    plot_batch_size(rows, args.out_dir)
    plot_memory(rows, args.out_dir)


if __name__ == "__main__":
    main()
