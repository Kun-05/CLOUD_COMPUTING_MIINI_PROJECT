"""
Generate Unified 300-DPI Academic Benchmark Charts from results/benchmark_results.csv.

Unified Color Palette:
  - Primary Blue (#0056A6): Workflow runtime
  - AWS Orange   (#F59E0B): Worker latency
  - Teal         (#16836D): Throughput & measured speedup
  - Muted Red    (#C54444): Estimated cost (mUSD/run)
  - Slate Gray   (#64748B): Ideal linear scaling baseline

Usage:
  python scripts/plot_benchmarks.py --input results/benchmark_results.csv --out-dir results/charts
"""

import argparse
import csv
import os
import statistics
from collections import defaultdict

import matplotlib.pyplot as plt

plt.rcParams.update({
    "font.sans-serif": ["Arial", "DejaVu Sans"],
    "font.size": 9.5,
    "axes.titlesize": 10.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 9.5,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})

C_BLUE = "#0056A6"
C_ORANGE = "#F59E0B"
C_TEAL = "#16836D"
C_RED = "#C54444"
C_SLATE = "#64748B"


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
    speedups = [med_wf[0] / w for w in med_wf]

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(12.6, 3.8), dpi=300)
    labels = [f"C = {c}" for c in concs]

    # Panel 1: Workflow Runtime
    bars1 = ax1.bar(labels, med_wf, color=C_BLUE, width=0.52)
    ax1.set_title("(a) Median Workflow Runtime")
    ax1.set_ylabel("Workflow Time (seconds)")
    ax1.set_ylim(0, max(med_wf) * 1.18)
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    for b, v in zip(bars1, med_wf):
        ax1.text(b.get_x() + b.get_width() / 2, v + max(med_wf) * 0.025, f"{v:.2f} s", ha="center", fontweight="bold", fontsize=8.8)

    # Panel 2: Actual vs. Ideal Linear Speedup
    ax2.plot(concs, concs, color=C_SLATE, linestyle="--", marker="s", markersize=5.5, linewidth=1.8, label="Ideal Linear")
    ax2.plot(concs, speedups, color=C_TEAL, linestyle="-", marker="o", markersize=6.5, linewidth=2.2, label="Measured Speedup")
    ax2.set_title("(b) Measured vs. Ideal Speedup")
    ax2.set_xlabel("MaxConcurrency (P)")
    ax2.set_ylabel("Speedup (x)")
    ax2.set_xticks(concs)
    ax2.set_xlim(0.2, max(concs) + 1.0)
    ax2.set_ylim(0, max(concs) * 1.15)
    ax2.grid(True, linestyle="--", alpha=0.35)
    ax2.legend(loc="upper left", frameon=True, fontsize=8.5)
    for c, s in zip(concs, speedups):
        if c == 1:
            ax2.annotate(f"{s:.2f}x", (c, s), xytext=(c + 0.85, s - 0.35), ha="center", fontweight="bold", color=C_TEAL, fontsize=8.8)
        else:
            ax2.annotate(f"{s:.2f}x", (c, s), xytext=(c - 0.3, s - 0.95), ha="center", fontweight="bold", color=C_TEAL, fontsize=8.8)

    # Panel 3: Throughput
    bars3 = ax3.bar(labels, [t / 1000.0 for t in med_tp], color=C_TEAL, width=0.52)
    ax3.set_title("(c) Pipeline Throughput")
    ax3.set_ylabel("Throughput (k events / s)")
    ax3.set_ylim(0, max(med_tp) / 1000.0 * 1.18)
    ax3.grid(axis="y", linestyle="--", alpha=0.35)
    for b, v in zip(bars3, med_tp):
        ax3.text(b.get_x() + b.get_width() / 2, (v / 1000.0) + max(med_tp) / 1000.0 * 0.025, f"{v:,.0f}", ha="center", fontweight="bold", fontsize=8.5)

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
    med_cost_musd = [statistics.median(float(x["estimated_cost_usd"]) * 1000.0 for x in grouped[b]) for b in bsizes]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.8, 3.9), dpi=300)
    labels = [f"{b//1000}k rows\n({500000//b} batches)" for b in bsizes]
    x = list(range(len(labels)))
    w = 0.35

    # Panel 1: Workflow & Avg Worker Runtime
    b1 = ax1.bar([i - w / 2 for i in x], med_wf, width=w, label="Total Workflow (s)", color=C_BLUE)
    b2 = ax1.bar([i + w / 2 for i in x], med_wk, width=w, label="Avg Worker (s)", color=C_ORANGE)
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels)
    ax1.set_ylabel("Median Duration (seconds)")
    ax1.set_ylim(0, max(med_wf) * 1.22)
    ax1.set_title("(a) Workflow vs. Avg Worker Runtime")
    ax1.legend(frameon=True, fontsize=8.5)
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    for bar, v in zip(b1, med_wf):
        ax1.text(bar.get_x() + bar.get_width() / 2, v + 0.16, f"{v:.2f}s", ha="center", fontweight="bold", fontsize=8.5, color=C_BLUE)
    for bar, v in zip(b2, med_wk):
        ax1.text(bar.get_x() + bar.get_width() / 2, v + 0.16, f"{v:.2f}s", ha="center", fontweight="bold", fontsize=8.5, color="#B45309")

    # Panel 2: Estimated Cost (mUSD/run)
    b3 = ax2.bar(labels, med_cost_musd, width=0.5, color=C_RED)
    ax2.set_ylabel("Estimated Cost (mUSD / run)")
    ax2.set_ylim(0, max(med_cost_musd) * 1.22)
    ax2.set_title("(b) Estimated On-Demand Cost per Run")
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    for bar, v in zip(b3, med_cost_musd):
        ax2.text(bar.get_x() + bar.get_width() / 2, v + 0.10, f"{v:.2f} mUSD", ha="center", fontweight="bold", fontsize=8.8, color=C_RED)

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
    med_wf = [statistics.median(float(x["workflow_ms"]) / 1000.0 for x in grouped[m]) for m in mems]
    med_cost_musd = [statistics.median(float(x["estimated_cost_usd"]) * 1000.0 for x in grouped[m]) for m in mems]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.8, 3.9), dpi=300)
    labels = [f"{m} MB" for m in mems]

    # Panel 1: Avg Worker Duration (ms)
    b1 = ax1.bar(labels, med_wk, color=C_ORANGE, width=0.5)
    ax1.set_ylabel("Median Avg Worker Duration (ms)")
    ax1.set_ylim(0, max(med_wk) * 1.22)
    ax1.set_title("(a) Worker Latency Reduction (vCPU Scaling)")
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    for bar, v, wf in zip(b1, med_wk, med_wf):
        ax1.text(bar.get_x() + bar.get_width() / 2, v + 75, f"{v:,.0f} ms\n(WF: {wf:.2f}s)", ha="center", fontweight="bold", fontsize=8.3, color="#92400E")

    # Panel 2: Estimated Cost (mUSD/run) starting at 0 (no exaggerated y-axis)
    b2 = ax2.bar(labels, med_cost_musd, color=C_RED, width=0.5)
    ax2.set_ylabel("Estimated Cost (mUSD / run)")
    ax2.set_ylim(0, max(med_cost_musd) * 1.32)
    ax2.set_title("(b) Estimated Cost Stability (0-Based Scale)")
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    for bar, v in zip(b2, med_cost_musd):
        ax2.text(bar.get_x() + bar.get_width() / 2, v + 0.08, f"{v:.2f} mUSD", ha="center", fontweight="bold", fontsize=8.8, color=C_RED)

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
