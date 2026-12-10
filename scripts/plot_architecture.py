"""
Generate a crisp 300-DPI AWS Serverless System Architecture Diagram for Chapter 3.

Usage:
  python scripts/plot_architecture.py --out report_overleaf/graphics/00_aws_architecture.png
"""

import argparse
import os
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

plt.rcParams["font.sans-serif"] = ["Arial", "DejaVu Sans"]


def draw_box(ax, x, y, w, h, title, subtitle="", fc="#FFFFFF", ec="#0056A6", lw=1.6, title_color="#0F172A", sub_color="#475569", fontsize=9.2):
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.06,rounding_size=0.14",
        facecolor=fc, edgecolor=ec, linewidth=lw, zorder=3
    )
    ax.add_patch(box)
    if subtitle:
        ax.text(x + w / 2, y + h * 0.65, title, ha="center", va="center",
                fontsize=fontsize, fontweight="bold", color=title_color, zorder=4)
        ax.text(x + w / 2, y + h * 0.28, subtitle, ha="center", va="center",
                fontsize=7.6, color=sub_color, zorder=4)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center",
                fontsize=fontsize, fontweight="bold", color=title_color, zorder=4)


def draw_arrow(ax, x1, y1, x2, y2, label="", color="#334155", ls="-", rad=0.0, lx_off=0.0, ly_off=0.14, fontsize=7.3):
    arr = FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle="-|>,head_length=6,head_width=3.5",
        connectionstyle=f"arc3,rad={rad}",
        color=color, linestyle=ls, linewidth=1.45, zorder=5
    )
    ax.add_patch(arr)
    if label:
        mx = (x1 + x2) / 2 + lx_off
        my = (y1 + y2) / 2 + ly_off
        ax.text(mx, my, label, ha="center", va="center", fontsize=fontsize,
                color=color, fontweight="semibold",
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.88), zorder=6)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="report_overleaf/graphics/00_aws_architecture.png")
    args = parser.parse_args()

    fig, ax = plt.subplots(figsize=(12.4, 6.8), dpi=300)
    ax.set_xlim(0, 12.4)
    ax.set_ylim(0, 6.8)
    ax.axis("off")
    fig.patch.set_facecolor("white")

    # Outer AWS Cloud Container
    aws_box = FancyBboxPatch(
        (3.15, 0.25), 9.05, 6.3,
        boxstyle="round,pad=0.08,rounding_size=0.18",
        facecolor="#F8FAFC", edgecolor="#0056A6", linewidth=1.8, linestyle="-", zorder=1
    )
    ax.add_patch(aws_box)
    ax.text(3.4, 6.32, "AWS Cloud  |  Region: ap-southeast-1 (Singapore)  |  100% Serverless",
            ha="left", va="center", fontsize=9.6, fontweight="bold", color="#0056A6", zorder=2)

    # Sub-tier shading: Public Web & API Tier
    web_tier = FancyBboxPatch(
        (3.38, 4.78), 8.58, 1.32,
        boxstyle="round,pad=0.05,rounding_size=0.12",
        facecolor="#EFF6FF", edgecolor="#93C5FD", linewidth=1.0, linestyle="--", zorder=2
    )
    ax.add_patch(web_tier)
    ax.text(3.52, 5.95, "Public Serverless Web & API Layer", fontsize=8.0, fontweight="bold", color="#1D4ED8", zorder=3)

    # Sub-tier shading: Map-Reduce Compute Tier
    mr_tier = FancyBboxPatch(
        (3.38, 2.55), 8.58, 1.98,
        boxstyle="round,pad=0.05,rounding_size=0.12",
        facecolor="#FFFBEB", edgecolor="#FCD34D", linewidth=1.0, linestyle="--", zorder=2
    )
    ax.add_patch(mr_tier)
    ax.text(3.52, 4.38, "Serverless Map-Reduce Compute Layer", fontsize=8.0, fontweight="bold", color="#B45309", zorder=3)

    # External Client & Local Prep (Left)
    draw_box(ax, 0.2, 4.92, 2.5, 1.05, "Public Web Browser",
             "HTTPS UI (Chart.js)\nLive Demo & Run Trigger", fc="#FFFFFF", ec="#16836D", title_color="#0F766E")
    draw_box(ax, 0.2, 1.35, 2.5, 1.15, "Retailrocket Dataset",
             "events.csv (2.75M rows)\nprepare_batches.py (CSV Split)", fc="#FFFFFF", ec="#475569")

    # Web & API Layer boxes
    draw_box(ax, 3.6, 4.92, 2.35, 0.88, "AWS Amplify Hosting",
             "index.html + config.js\nManaged HTTPS / TLS", fc="#FFFFFF", ec="#2563EB")
    draw_box(ax, 6.45, 4.92, 2.4, 0.88, "API Gateway (HTTP v2)",
             "6 REST Routes | Origin CORS\nThrottle: 5 req/s, burst 10", fc="#FFFFFF", ec="#2563EB")
    draw_box(ax, 9.35, 4.92, 2.4, 0.88, "Dashboard API Lambda",
             "Python 3.12 | 256 MB | 30s\nRUN_PASSCODE Guard", fc="#FFFFFF", ec="#F59E0B")

    # Map-Reduce Compute Layer boxes (leaving clean right channel at x=11.75 for API->S3)
    draw_box(ax, 3.55, 2.75, 2.45, 1.35, "AWS Step Functions",
             "Standard Workflow\nInline Map State\nMaxConcurrencyPath = 1/5/10", fc="#FFFFFF", ec="#C54444")
    draw_box(ax, 6.45, 2.75, 2.25, 1.35, "Lambda Workers (x N)",
             "Python 3.12 | 512–2048 MB\nParallel CSV Validation &\nPartial Aggregations", fc="#FFFFFF", ec="#F59E0B")
    draw_box(ax, 9.10, 2.75, 2.15, 1.35, "Lambda Aggregator",
             "Python 3.12 | 512 MB\nMerges Partial JSONs ->\nsummary.json", fc="#FFFFFF", ec="#F59E0B")

    # Private S3 Bucket
    draw_box(ax, 3.6, 1.18, 8.15, 1.02, "Amazon S3 — Private Bucket (retailrocket-cloud-npc, Block Public Access ON)",
             "input/<exp>/batch-*.csv   |   output/<run_id>/partials/*.json   |   output/<run_id>/summary.json   |   results/benchmark_results.json",
             fc="#ECFDF5", ec="#16836D", title_color="#065F46", fontsize=9.0)

    # Supporting Governance Bar (IAM & CloudWatch)
    draw_box(ax, 3.6, 0.40, 3.9, 0.56, "AWS IAM (3 Least-Privilege Roles)",
             "Lambda S3/Logs  |  SFN Invoke  |  API Read-Only + SFN",
             fc="#F1F5F9", ec="#64748B", lw=1.2, fontsize=8.1)
    draw_box(ax, 7.85, 0.40, 3.9, 0.56, "Amazon CloudWatch Logs & Metrics",
             "Duration, Init Duration (Cold Start), Max Memory Used",
             fc="#F1F5F9", ec="#64748B", lw=1.2, fontsize=8.1)

    # Arrows: Browser -> Amplify & API Gateway (orthogonal routing under Amplify)
    draw_arrow(ax, 2.72, 5.52, 3.58, 5.52, "1. Load UI", color="#1D4ED8", ly_off=0.22)
    ax.plot([2.72, 2.95, 2.95, 7.65], [5.02, 5.02, 4.65, 4.65], color="#16836D", linewidth=1.45, zorder=5)
    draw_arrow(ax, 7.65, 4.65, 7.65, 4.90, "", color="#16836D")
    ax.text(4.85, 4.65, "2. HTTPS REST (GET / POST)", ha="center", va="center", fontsize=7.3,
            color="#16836D", fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="none", alpha=0.95), zorder=6)

    # API Gateway -> Dashboard API Lambda
    draw_arrow(ax, 8.87, 5.36, 9.33, 5.36, "Proxy", color="#2563EB", ly_off=0.20)

    # Dashboard API Lambda -> Step Functions (StartExecution / DescribeExecution)
    draw_arrow(ax, 9.85, 4.90, 5.05, 4.12, "Start / DescribeExecution", color="#C54444", rad=0.04, lx_off=0.65, ly_off=0.08)

    # Dashboard API Lambda -> S3 (Read-only via clean right channel at x=11.62)
    draw_arrow(ax, 11.62, 4.90, 11.62, 2.22, "Read\nJSON", color="#16836D", ls="--", lx_off=0.0, ly_off=0.0)

    # Step Functions -> Workers -> Aggregator
    draw_arrow(ax, 6.02, 3.42, 6.43, 3.42, "Map", color="#B45309", ly_off=0.22)
    draw_arrow(ax, 8.72, 3.42, 9.08, 3.42, "Fan-In", color="#B45309", ly_off=0.22)

    # Local Dataset -> S3
    draw_arrow(ax, 2.72, 1.75, 3.58, 1.75, "Upload CSV", color="#475569", ly_off=0.22)

    # S3 <-> Workers & Aggregator
    draw_arrow(ax, 7.20, 2.22, 7.20, 2.73, "Read CSV", color="#16836D", lx_off=-0.46, ly_off=0.0)
    draw_arrow(ax, 7.95, 2.73, 7.95, 2.22, "Write\nPartials", color="#B45309", lx_off=0.42, ly_off=0.0)
    draw_arrow(ax, 9.80, 2.22, 9.80, 2.73, "Read\nPartials", color="#16836D", lx_off=-0.44, ly_off=0.0)
    draw_arrow(ax, 10.55, 2.73, 10.55, 2.22, "Write\nsummary", color="#B45309", lx_off=0.44, ly_off=0.0)

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    plt.savefig(args.out, dpi=300, bbox_inches="tight", pad_inches=0.08)
    plt.close()
    print(f"[ARCH] Saved {args.out}")


if __name__ == "__main__":
    main()
