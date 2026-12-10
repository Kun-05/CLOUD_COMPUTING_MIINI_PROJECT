"""
Generate the HCMUT CSE Final Report (DOCX + Markdown) for Group Cloud_NPC:
"Serverless E-Commerce Clickstream Analytics and Parallel Processing Using AWS Lambda"

Reads real verified metrics directly from:
  - results/aws_full_summary.json
  - results/benchmark_results.csv
  - results/charts/*.png
  - results/screenshots/*.png

Outputs:
  - report/Final_Report_Cloud_NPC.docx
  - report/Final_Report_Cloud_NPC.md
"""

import csv
import json
import os
import statistics
from collections import defaultdict
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
REPORT_DIR = ROOT / "report"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

NAVY = RGBColor(0x1B, 0x36, 0x5D)
ACCENT = RGBColor(0x02, 0x67, 0xA3)
DARK = RGBColor(0x1F, 0x29, 0x37)
MUTED = RGBColor(0x4B, 0x55, 0x63)


def set_cell_shading(cell, fill_hex: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=80, bottom=80, left=110, right=110) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_table_borders(table, border_color="CBD5E1") -> None:
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="single" w:sz="6" w:space="0" w:color="{border_color}"/>'
        f'  <w:bottom w:val="single" w:sz="8" w:space="0" w:color="1B365D"/>'
        f'  <w:insideH w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        f'  <w:left w:val="none"/>'
        f'  <w:right w:val="none"/>'
        f'  <w:insideV w:val="none"/>'
        f"</w:tblBorders>"
    )
    tblPr.append(borders)


def add_page_number_field(paragraph) -> None:
    run = paragraph.add_run("Page ")
    run.font.size = Pt(9)
    run.font.color.rgb = MUTED
    fldChar1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls("w"))
    instrText = parse_xml(r'<w:instrText %s xml:space="preserve"> PAGE </w:instrText>' % nsdecls("w"))
    fldChar2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w"))
    fldChar3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w"))
    r_num = paragraph.add_run()
    r_num.font.size = Pt(9)
    r_num.font.color.rgb = MUTED
    r_num._r.append(fldChar1)
    r_num._r.append(instrText)
    r_num._r.append(fldChar2)
    r_num._r.append(fldChar3)


def add_heading_1(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(16)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    # Bottom accent line on H1
    pPr = p._p.get_or_add_pPr()
    pBdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="8" w:space="4" w:color="1B365D"/></w:pBdr>'
    )
    pPr.append(pBdr)
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(14)
    r.font.color.rgb = NAVY


def add_heading_2(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(11.5)
    r.font.color.rgb = ACCENT


def add_body(doc: Document, text: str, bold_prefix: str | None = None, space_after: float = 6) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.bold = True
        rb.font.size = Pt(10.5)
        rb.font.color.rgb = DARK
    r = p.add_run(text)
    r.font.size = Pt(10.5)
    r.font.color.rgb = DARK


def add_bullet(doc: Document, bold_prefix: str, text: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.12
    rb = p.add_run(bold_prefix)
    rb.bold = True
    rb.font.size = Pt(10.2)
    rb.font.color.rgb = DARK
    r = p.add_run(text)
    r.font.size = Pt(10.2)
    r.font.color.rgb = DARK


def add_callout(doc: Document, title: str, text: str) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    set_cell_shading(cell, "EFF6FF")
    set_cell_margins(cell, top=110, bottom=110, left=160, right=140)
    tcPr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'  <w:left w:val="single" w:sz="24" w:space="0" w:color="0267A3"/>'
        f'  <w:top w:val="none"/><w:right w:val="none"/><w:bottom w:val="none"/>'
        f"</w:tcBorders>"
    )
    tcPr.append(borders)
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.15
    rt = p.add_run(title + "\n")
    rt.bold = True
    rt.font.size = Pt(10.2)
    rt.font.color.rgb = NAVY
    rb = p.add_run(text)
    rb.font.size = Pt(10)
    rb.font.color.rgb = DARK
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)


def add_styled_table(doc: Document, headers: list[str], rows: list[list[str]], col_alignments=None) -> None:
    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl)

    # Header row
    hdr_cells = tbl.rows[0].cells
    for idx, text in enumerate(headers):
        cell = hdr_cells[idx]
        set_cell_shading(cell, "1B365D")
        set_cell_margins(cell, top=90, bottom=90, left=90, right=90)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        p.alignment = col_alignments[idx] if col_alignments else WD_ALIGN_PARAGRAPH.LEFT
        r = p.add_run(text)
        r.bold = True
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    # Data rows
    for r_idx, row_vals in enumerate(rows):
        row_cells = tbl.rows[r_idx + 1].cells
        bg = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row_vals):
            cell = row_cells[c_idx]
            set_cell_shading(cell, bg)
            set_cell_margins(cell, top=70, bottom=70, left=90, right=90)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.alignment = col_alignments[c_idx] if col_alignments else WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(str(val))
            r.font.size = Pt(9.3)
            r.font.color.rgb = DARK

    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)


def add_figure(doc: Document, img_path: Path, caption: str, width_in: float = 6.1) -> None:
    if not img_path.exists():
        add_body(doc, f"[Missing image: {img_path}]")
        return
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(3)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(img_path), width=Inches(width_in))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_after = Pt(10)
    r = p_cap.add_run(caption)
    r.italic = True
    r.font.size = Pt(9.2)
    r.font.color.rgb = MUTED


def load_benchmark_medians(csv_path: Path):
    rows = list(csv.DictReader(csv_path.open("r", encoding="utf-8")))

    def agg_group(exp_name, key_fn):
        grouped = defaultdict(list)
        for r in rows:
            if r["experiment"] == exp_name:
                grouped[key_fn(r)].append(r)
        out = {}
        for k, grp in sorted(grouped.items()):
            out[k] = {
                "batch_count": int(grp[0]["batch_count"]),
                "batch_size": int(grp[0]["batch_size"]),
                "concurrency": int(grp[0]["concurrency"]),
                "memory_mb": int(grp[0]["worker_memory_mb"]),
                "total_events": int(grp[0]["total_events"]),
                "workflow_ms": statistics.median(float(x["workflow_ms"]) for x in grp),
                "workflow_r1_ms": float(grp[0]["workflow_ms"]),
                "avg_worker_ms": statistics.median(float(x["avg_worker_ms"]) for x in grp),
                "max_worker_r1_ms": float(grp[0]["max_worker_ms"]),
                "max_worker_warm_ms": statistics.median(float(x["max_worker_ms"]) for x in grp[1:]),
                "aggregator_ms": statistics.median(float(x["aggregator_ms"]) for x in grp),
                "throughput": statistics.median(float(x["throughput_events_per_sec"]) for x in grp),
                "cost_usd": statistics.median(float(x["estimated_cost_usd"]) for x in grp),
            }
        return out

    exp1 = agg_group("concurrency", lambda r: int(r["concurrency"]))
    exp2 = agg_group("batch_size", lambda r: int(r["batch_size"]))
    exp3 = agg_group("memory", lambda r: int(r["worker_memory_mb"]))
    return rows, exp1, exp2, exp3


def build_docx(summary: dict, raw_rows, exp1, exp2, exp3) -> Path:
    doc = Document()

    # Page setup (A4 with clean 0.85in margins)
    for sec in doc.sections:
        sec.page_width = Inches(8.27)
        sec.page_height = Inches(11.69)
        sec.top_margin = Inches(0.85)
        sec.bottom_margin = Inches(0.85)
        sec.left_margin = Inches(0.85)
        sec.right_margin = Inches(0.85)
        sec.different_first_page_header_footer = True

        # Header (pages 2+)
        hdr = sec.header.paragraphs[0]
        hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        rh = hdr.add_run("Cloud Computing Mini-Project (HK1 2026–2027)  |  Group Cloud_NPC  |  CSE – HCMUT")
        rh.font.size = Pt(8.5)
        rh.font.color.rgb = MUTED

        # Footer (pages 2+)
        ftr = sec.footer.paragraphs[0]
        ftr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        add_page_number_field(ftr)

    # Default Normal style font
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = DARK

    # ==================== COVER PAGE ====================
    p_univ = doc.add_paragraph()
    p_univ.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_univ.paragraph_format.space_before = Pt(18)
    p_univ.paragraph_format.space_after = Pt(2)
    r1 = p_univ.add_run("VIETNAM NATIONAL UNIVERSITY – HO CHI MINH CITY\n")
    r1.bold = True
    r1.font.size = Pt(12)
    r1.font.color.rgb = NAVY
    r2 = p_univ.add_run("HO CHI MINH CITY UNIVERSITY OF TECHNOLOGY (HCMUT)\n")
    r2.bold = True
    r2.font.size = Pt(13)
    r2.font.color.rgb = NAVY
    r3 = p_univ.add_run("FACULTY OF COMPUTER SCIENCE AND ENGINEERING\nHIGH PERFORMANCE COMPUTING LAB (HPC LAB)")
    r3.font.size = Pt(10.5)
    r3.font.color.rgb = MUTED

    # Divider line
    p_div = doc.add_paragraph()
    p_div.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_div.paragraph_format.space_before = Pt(16)
    p_div.paragraph_format.space_after = Pt(28)
    rd = p_div.add_run("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    rd.font.color.rgb = ACCENT

    p_course = doc.add_paragraph()
    p_course.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_course.paragraph_format.space_after = Pt(10)
    rc = p_course.add_run("CLOUD COMPUTING — MINI-PROJECT FINAL REPORT")
    rc.bold = True
    rc.font.size = Pt(13)
    rc.font.color.rgb = ACCENT

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(6)
    p_title.paragraph_format.space_after = Pt(14)
    rt = p_title.add_run(
        "Serverless E-Commerce Clickstream Analytics\nand Parallel Processing Using AWS Lambda"
    )
    rt.bold = True
    rt.font.size = Pt(22)
    rt.font.color.rgb = NAVY

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(36)
    rs = p_sub.add_run(
        "An Empirical Evaluation of Serverless Map-Reduce Orchestration, Parallel Speedup,\n"
        "Batch Granularity Overhead, and AWS Lambda Power Tuning on the Retailrocket Dataset"
    )
    rs.italic = True
    rs.font.size = Pt(11)
    rs.font.color.rgb = MUTED

    # Metadata box on cover page
    meta_tbl = doc.add_table(rows=6, cols=2)
    meta_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(meta_tbl, "94A3B8")
    meta_rows = [
        ("Course", "Cloud Computing (Semester 1, 2026–2027)"),
        ("Instructor", "Assoc. Prof. Thoai Nam — HPC Lab, CSE – HCMUT"),
        ("Group Name", "Cloud_NPC"),
        ("Team Members", "Nguyen Tan Hung (2352439)\nPhan Tran Quoc Tuan (2353273)"),
        ("Cloud Platform", "Amazon Web Services (AWS) — Region ap-southeast-1 (Singapore)"),
        ("Submission Date", "December 12, 2026"),
    ]
    for idx, (k, v) in enumerate(meta_rows):
        c0, c1 = meta_tbl.rows[idx].cells
        set_cell_shading(c0, "EFF6FF")
        set_cell_shading(c1, "FFFFFF")
        set_cell_margins(c0, top=90, bottom=90, left=130, right=110)
        set_cell_margins(c1, top=90, bottom=90, left=130, right=110)
        p0 = c0.paragraphs[0]
        p0.paragraph_format.space_after = Pt(0)
        rk = p0.add_run(k)
        rk.bold = True
        rk.font.size = Pt(10.2)
        rk.font.color.rgb = NAVY
        p1 = c1.paragraphs[0]
        p1.paragraph_format.space_after = Pt(0)
        rv = p1.add_run(v)
        rv.font.size = Pt(10.2)
        rv.font.color.rgb = DARK

    p_loc = doc.add_paragraph()
    p_loc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_loc.paragraph_format.space_before = Pt(72)
    rl = p_loc.add_run("Ho Chi Minh City, December 2026")
    rl.bold = True
    rl.font.size = Pt(10.5)
    rl.font.color.rgb = NAVY

    doc.add_page_break()

    # ==================== ABSTRACT & TOC ====================
    add_heading_1(doc, "Abstract")
    add_body(
        doc,
        "Modern e-commerce platforms generate millions of user interaction events (views, cart additions, and "
        "transactions) that require scalable batch analytics without incurring the operational overhead and idle "
        "cost of permanently provisioned servers. In this mini-project, we design, deploy, verify, and empirically "
        "benchmark a fully serverless Map-Reduce data processing pipeline on Amazon Web Services (AWS) using the "
        "real-world Retailrocket E-Commerce Clickstream Dataset (2,756,101 events across 139 days). "
        "The pipeline partitions raw CSV records into independent batches stored in Amazon S3, orchestrates "
        "parallel AWS Lambda Workers via an AWS Step Functions Map State with dynamic concurrency control, "
        "merges partial batch statistics through a Lambda Aggregator into a consolidated summary.json, and "
        "visualizes both clickstream insights and benchmark telemetry on a static interactive dashboard."
    )
    add_body(
        doc,
        "Across 27 controlled benchmark executions in AWS ap-southeast-1 (0 failed executions, 100% exact "
        "numerical agreement with local ground truth), our results demonstrate three core Cloud Computing "
        "principles: (1) increasing worker concurrency from 1 to 10 reduces end-to-end workflow runtime from "
        "101.77 s to 16.12 s (6.31x speedup, 170,974 events/s) while keeping estimated cost virtually unchanged "
        "at ~$0.0030 per run, with sub-linear scaling explained quantitatively by Amdahl's Law due to the ~5.1 s "
        "sequential Aggregator stage; (2) overly fine batch partitioning (10,000 rows/batch, 50 batches) is both "
        "1.69x slower and 6.5x more expensive than 100,000-row batches due to Step Functions state transition fees "
        "and S3 I/O fan-in overhead; and (3) AWS Lambda Power Tuning from 512 MB to 1024 MB cuts worker latency "
        "in half (3,109 ms to 1,569 ms) at identical cost ($0.00297 vs. $0.00298), while CloudWatch telemetry "
        "(Max Memory Used = 114–117 MB at 2048 MB allocation) proves that speedup stems from proportional vCPU "
        "allocation rather than RAM scarcity."
    )

    add_heading_1(doc, "Table of Contents")
    toc_items = [
        ("1.", "Introduction & Problem Statement"),
        ("2.", "Dataset Characterization & Preprocessing"),
        ("3.", "Serverless Architecture & AWS Infrastructure Design"),
        ("4.", "Implementation, Verification & Interactive Dashboard"),
        ("5.", "Experimental Setup & Empirical Performance Evaluation"),
        ("6.", "Cost Governance & Cost–Performance Optimization"),
        ("7.", "Limitations, Risk Mitigation & Future Work"),
        ("8.", "Conclusion, Team Contribution & References"),
    ]
    add_styled_table(
        doc,
        ["Section", "Title"],
        [[a, b] for a, b in toc_items],
        [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT],
    )

    doc.add_page_break()

    # ==================== SECTION 1 ====================
    add_heading_1(doc, "1. Introduction & Problem Statement")
    add_heading_2(doc, "1.1 Motivation & Cloud Computing Context")
    add_body(
        doc,
        "Clickstream logs capture fine-grained customer behavior on e-commerce storefronts. Processing millions "
        "of historical events on a single sequential process is slow, difficult to scale horizontally, and poorly "
        "suited to bursty analytical workloads where compute resources would sit idle between batch runs. "
        "Serverless Computing (Function-as-a-Service, FaaS) addresses this challenge by offering automatic "
        "elastic concurrency, zero server administration, and fine-grained pay-per-use billing (per millisecond "
        "of execution and allocated memory)."
    )
    add_body(
        doc,
        "However, migrating a data-processing workload to Serverless introduces non-trivial engineering trade-offs: "
        "cold start initialization latency, orchestration overhead across state transitions, S3 network I/O, "
        "sequential aggregation bottlenecks (Amdahl's Law), and the coupling of vCPU capacity to Lambda memory "
        "configuration. This project investigates these trade-offs empirically on live AWS infrastructure."
    )

    add_heading_2(doc, "1.2 Research Questions")
    add_bullet(doc, "RQ1 (Parallel Scalability): ", "How do total workflow runtime, throughput (events/s), parallel efficiency, and estimated cost change as Lambda concurrency scales from 1 to 5 and 10 workers?")
    add_bullet(doc, "RQ2 (Batch Granularity & Overhead): ", "How does batch size (10,000 vs. 50,000 vs. 100,000 rows/batch) affect invocation count, Step Functions orchestration overhead, Aggregator fan-in latency, and cost?")
    add_bullet(doc, "RQ3 (Memory–vCPU Power Tuning): ", "How does allocating 512 MB, 1024 MB, or 2048 MB to AWS Lambda Workers affect execution time, actual RAM utilization, and cost–performance efficiency?")

    add_heading_2(doc, "1.3 Project Scope & Explicit Non-Goals")
    add_body(
        doc,
        "To maintain a sharp focus on Cloud Computing architecture and empirical benchmarking, our scope covers "
        "end-to-end serverless batch analytics over the Retailrocket events.csv file: data cleaning, partitioning, "
        "S3 storage, Step Functions Map orchestration, parallel Lambda execution, aggregation, 100% ground-truth "
        "verification, cost modeling, and dashboard visualization. Out-of-scope features intentionally excluded "
        "from the MVP include user authentication, real-time Kafka/Kinesis streaming, machine-learning product "
        "recommendation, cross-batch unique-visitor funnel joins, and joining the auxiliary item_properties tables "
        "(which belong to recommender-system workloads rather than embarrassingly parallel Map-Reduce benchmarking)."
    )

    # ==================== SECTION 2 ====================
    add_heading_1(doc, "2. Dataset Characterization & Preprocessing")
    add_heading_2(doc, "2.1 Retailrocket E-Commerce Clickstream Dataset")
    add_body(
        doc,
        "We use the publicly available Retailrocket E-Commerce Dataset from Kaggle (events.csv, 94.2 MB), "
        "comprising anonymized storefront interactions recorded between May 3, 2015 and September 18, 2015 (139 days). "
        "Each record contains five fields: timestamp (Unix epoch in milliseconds), visitorid, event "
        "(view, addtocart, or transaction), itemid, and transactionid (populated only for purchases)."
    )

    ds_rows = [
        ["Total Valid Events", f"{summary['total_events']:,} (0 malformed rows)"],
        ["Time Coverage (UTC)", "2015-05-03 to 2015-09-18 (139 days)"],
        ["Product Views (view)", f"{summary['view_count']:,} ({summary['view_count']/summary['total_events']*100:.2f}%)"],
        ["Add to Cart (addtocart)", f"{summary['addtocart_count']:,} ({summary['addtocart_count']/summary['total_events']*100:.2f}%)"],
        ["Transactions (transaction)", f"{summary['transaction_count']:,} ({summary['transaction_count']/summary['total_events']*100:.2f}%)"],
        ["Transaction / View Event Ratio", f"{summary['transaction_to_view_ratio']*100:.2f}% (event ratio, not unique-visitor conversion rate)"],
        ["Top 3 Viewed Items", "#187946 (3,410 views), #461686 (2,539 views), #5411 (2,325 views)"],
    ]
    add_styled_table(
        doc,
        ["Dataset Metric", "Verified Value (UTC)"],
        ds_rows,
        [WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT],
    )

    add_heading_2(doc, "2.2 Batch Partitioning & Ground-Truth Generation")
    add_body(
        doc,
        "The preprocessing script (scripts/prepare_batches.py) streams events.csv row-by-row without loading "
        "the entire dataset into memory, validates every record using the exact rules enforced inside the AWS "
        "Lambda Worker, writes self-contained CSV batches (each with its own header row), and computes a local "
        "_ground_truth.json file for 1:1 accuracy verification. Four batch sets were generated and uploaded to S3 "
        "(93 CSV objects in total) to isolate one independent variable per experiment:"
    )

    batch_rows = [
        ["input/full_100k/", "2,756,101 (Full)", "100,000", "28", "Exp 1 (Concurrency) & Exp 3 (Memory)"],
        ["input/exp2_10k/", "500,000 (Slice)", "10,000", "50", "Exp 2 (Fine-grained batch overhead)"],
        ["input/exp2_50k/", "500,000 (Slice)", "50,000", "10", "Exp 2 (Medium batch balance)"],
        ["input/exp2_100k/", "500,000 (Slice)", "100,000", "5", "Exp 2 (Coarse-grained batch)"],
    ]
    add_styled_table(
        doc,
        ["S3 Prefix", "Rows", "Batch Size", "Batches", "Experimental Purpose"],
        batch_rows,
        [WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.LEFT],
    )

    # ==================== SECTION 3 ====================
    add_heading_1(doc, "3. Serverless Architecture & AWS Infrastructure Design")
    add_heading_2(doc, "3.1 End-to-End Map-Reduce Serverless Workflow")
    add_body(
        doc,
        "Our architecture implements a two-stage Map-Reduce pattern using managed AWS Serverless services in "
        "region ap-southeast-1 (Singapore). Input CSV batches are stored in a private Amazon S3 bucket "
        "(retailrocket-cloud-npc). An AWS Step Functions Standard State Machine (retailrocket-parallel-workflow) "
        "accepts a JSON execution payload containing the target S3 bucket, a unique timestamped run_id, the list "
        "of input batch keys, and a dynamic max_concurrency parameter."
    )
    add_bullet(doc, "Map Stage (ProcessBatchesInParallel): ", "Uses a Step Functions Inline Map state with MaxConcurrencyPath bound to $.max_concurrency (1, 5, or 10). Each iteration invokes retailrocket-clickstream-worker with exponential-backoff retry (3 attempts, 2x backoff).")
    add_bullet(doc, "Worker Lambda (retailrocket-clickstream-worker): ", "Streams one CSV batch from S3, validates every row, aggregates event counts, UTC hourly/daily distributions, and per-item view counts, then writes output/<run_id>/partials/batch-XXXX.json to S3. Only lightweight metadata is returned to Step Functions to stay well below the 256 KB state payload limit.")
    add_bullet(doc, "Reduce Stage (AggregateResults): ", "Once all Map iterations succeed, Step Functions invokes retailrocket-clickstream-aggregator, which reads all partial JSON objects for that run_id, merges additive counters incrementally without touching raw CSVs, extracts the global Top 10 viewed items, records worker timing statistics, and writes output/<run_id>/summary.json.")
    add_bullet(doc, "Observability & Security: ", "Amazon CloudWatch captures per-invocation logs, Duration, Billed Duration, Init Duration (Cold Start), and Max Memory Used. All S3 Public Access Block flags are enabled, and two separate IAM Roles enforce least-privilege access (S3 bucket-scoped read/write + CloudWatch Logs for Lambda; scoped lambda:InvokeFunction for Step Functions).")

    add_figure(
        doc,
        ROOT / "results" / "screenshots" / "02_aws_step_functions.png",
        "Figure 1: AWS Step Functions Graph View showing a completed 28-batch parallel Map-Reduce execution (Iteration #27, 0-indexed) with both ProcessBatchesInParallel and AggregateResults succeeded.",
        width_in=4.3,
    )

    add_figure(
        doc,
        ROOT / "results" / "screenshots" / "01_aws_s3.png",
        "Figure 2: Private Amazon S3 bucket (retailrocket-cloud-npc) isolating outputs by run_id into intermediate partials/ and final consolidated summary.json (5.2 KB).",
        width_in=6.1,
    )

    # ==================== SECTION 4 ====================
    add_heading_1(doc, "4. Implementation, Verification & Interactive Dashboard")
    add_heading_2(doc, "4.1 Zero-Dependency Lambda Runtime & Infrastructure-as-Code")
    add_body(
        doc,
        "Both Lambda functions target Python 3.12 and rely exclusively on the Python standard library (csv, io, "
        "json, collections.Counter, datetime) plus the built-in AWS SDK (boto3). Avoiding third-party native "
        "packages such as pandas or numpy keeps deployment packages under 4 KB, eliminating dependency bloat and "
        "minimizing Cold Start initialization latency (measured at just 80.81 ms in CloudWatch)."
    )
    add_body(
        doc,
        "Infrastructure reproducibility is supported in two ways: an AWS SAM / CloudFormation template "
        "(infrastructure/template.yaml + infrastructure/step_functions_asl.json) and a pure-boto3 one-command "
        "deployment script (scripts/deploy_to_aws.py) that idempotently provisions S3, IAM Roles, Lambda functions, "
        "Step Functions, and uploads all 93 batch files."
    )

    add_heading_2(doc, "4.2 Accuracy Verification (Local & AWS Cloud)")
    add_body(
        doc,
        "Correctness was validated at three levels: (1) a synthetic 150,000-row smoke test injecting 300 "
        "malformed rows (scripts/test_local_pipeline.py) confirmed accurate bad-row filtering; (2) full local "
        "simulation across all 28 real batches (scripts/verify_real_dataset.py) matched _ground_truth.json "
        "100%; and (3) the live AWS output downloaded from S3 (results/aws_full_summary.json, run_id: "
        f"{summary['run_id']}) was verified against local ground truth with zero discrepancies across all "
        "2,756,101 events, event type totals, hourly/daily histograms, and Top 10 viewed items."
    )

    add_figure(
        doc,
        ROOT / "results" / "screenshots" / "03_aws_cloudwatch_logs.png",
        "Figure 3: Amazon CloudWatch Logs for retailrocket-clickstream-worker (2048 MB) confirming Python 3.12 cold start (Init Duration = 80.81 ms), batch completion (100,000 events, 0 invalid), and actual RAM usage (Max Memory Used = 114 MB).",
        width_in=6.2,
    )

    add_heading_2(doc, "4.3 Interactive Clickstream & Benchmark Dashboard")
    add_body(
        doc,
        "A standalone static dashboard (dashboard/index.html built with HTML5 and Chart.js) ingests both "
        "summary.json and benchmark_results.json directly in the browser without requiring a backend server. "
        "Figure 4 displays the verified AWS analytics summary for run memory-b100000-c5-m2048-r3-20261209T131703 "
        "(Avg Worker = 895.4 ms, Aggregator = 4,862.16 ms), revealing clear diurnal shopping patterns (peak UTC "
        "activity between 16:00 and 22:00) and weekly seasonality across the 139-day period. Figure 5 renders "
        "all 27 live AWS benchmark executions in tabular and chart form."
    )

    add_figure(
        doc,
        ROOT / "results" / "screenshots" / "summary.png",
        "Figure 4: Static Analytics Dashboard loaded with live AWS summary.json (2,756,101 events across 28 batches).",
        width_in=6.1,
    )

    add_figure(
        doc,
        ROOT / "results" / "screenshots" / "benchmark.png",
        "Figure 5: Dashboard Benchmark View summarizing all 27 AWS Step Functions executions across Exp 1, Exp 2, and Exp 3.",
        width_in=5.4,
    )

    # ==================== SECTION 5 ====================
    add_heading_1(doc, "5. Experimental Setup & Empirical Performance Evaluation")
    add_heading_2(doc, "5.1 Methodology & Metrics")
    add_body(
        doc,
        "All 27 benchmark runs were executed on December 9, 2026 in AWS ap-southeast-1 using scripts/run_benchmark.py. "
        "Each configuration was repeated 3 times (r1, r2, r3) to capture both initial cold-start behavior (r1) "
        "and steady-state warm performance (r2, r3). We report the median across the 3 repeats to avoid skew from "
        "single-run cold starts, and explicitly distinguish end-to-end Step Functions workflow time from inner "
        "Lambda worker execution time. All 27 executions succeeded with 0 errors and 0 dropped records."
    )

    # --- EXP 1 ---
    add_heading_2(doc, "5.2 Experiment 1: Parallelism & Speedup (Concurrency = 1, 5, 10)")
    c1_wf = exp1[1]["workflow_ms"]
    exp1_rows = []
    for c in [1, 5, 10]:
        d = exp1[c]
        sp = c1_wf / d["workflow_ms"]
        eff = (sp / c) * 100.0
        exp1_rows.append([
            str(c),
            f"{d['workflow_ms']/1000:.2f} s",
            f"{sp:.2f}x",
            f"{eff:.1f}%",
            f"{d['avg_worker_ms']:,.0f} ms",
            f"{d['aggregator_ms']:,.0f} ms",
            f"{d['throughput']:,.0f}",
            f"${d['cost_usd']:.5f}",
        ])
    add_styled_table(
        doc,
        ["Conc.", "Workflow (med)", "Speedup", "Efficiency", "Avg Worker", "Aggregator", "Throughput (ev/s)", "Est. Cost"],
        exp1_rows,
        [WD_ALIGN_PARAGRAPH.CENTER] + [WD_ALIGN_PARAGRAPH.RIGHT] * 7,
    )

    add_figure(
        doc,
        ROOT / "results" / "charts" / "exp1_concurrency.png",
        "Figure 6: Experiment 1 — End-to-end workflow runtime, parallel speedup vs. ideal linear scaling, and throughput across Concurrency = 1, 5, and 10 (2,756,101 events, 28 batches, 512 MB RAM).",
        width_in=6.1,
    )

    add_callout(
        doc,
        "Key Insights — Experiment 1 (Amdahl's Law, Wave Quantization & Cold Start)",
        "1. Near-zero cost penalty for 6.31x speedup: Scaling from 1 to 10 parallel workers cuts total runtime from "
        "101.77 s to 16.12 s (throughput rises from 27,081 to 170,974 events/s), while estimated cost stays flat "
        "at ~$0.00300/run because total worker compute-seconds remain nearly constant.\n"
        "2. Amdahl's Law bottleneck: Parallel efficiency drops from 78.6% (c=5) to 63.1% (c=10) because the "
        "sequential Aggregator stage takes a fixed ~5.1 s (5% of total runtime at c=1, but 32% at c=10). In "
        "addition, 28 batches scheduled across 10 workers require ceil(28/10) = 3 execution waves (with 8 workers "
        "active in the final wave), imposing a quantization floor.\n"
        "3. Cold Start visibility: In r1 (cold) at c=10, max_worker_ms reached 4,934 ms (workflow = 17.61 s), "
        "whereas warm runs r2/r3 dropped to ~3,392 ms (workflow = 16.12 s / 15.87 s) — a ~1.5 s cold-start tail."
    )

    # --- EXP 2 ---
    add_heading_2(doc, "5.3 Experiment 2: Batch Granularity & Orchestration Overhead (10k vs. 50k vs. 100k)")
    exp2_rows = []
    for bs in [10000, 50000, 100000]:
        d = exp2[bs]
        exp2_rows.append([
            f"{bs:,}",
            str(d["batch_count"]),
            f"{d['workflow_ms']/1000:.2f} s",
            f"{d['avg_worker_ms']:,.0f} ms",
            f"{d['aggregator_ms']:,.0f} ms",
            f"{d['throughput']:,.0f}",
            f"${d['cost_usd']:.5f}",
        ])
    add_styled_table(
        doc,
        ["Batch Size", "Batches", "Workflow (med)", "Avg Worker", "Aggregator", "Throughput (ev/s)", "Est. Cost"],
        exp2_rows,
        [WD_ALIGN_PARAGRAPH.RIGHT] * 7,
    )

    add_figure(
        doc,
        ROOT / "results" / "charts" / "exp2_batch_size.png",
        "Figure 7: Experiment 2 — Impact of batch granularity (10k, 50k, 100k rows/batch) on total workflow runtime, throughput, and estimated cost over a fixed 500,000-row slice (Concurrency = 5, 512 MB RAM).",
        width_in=6.1,
    )

    add_callout(
        doc,
        "Key Insights — Experiment 2 (Why Over-Partitioning Hurts Both Speed and Cost)",
        "Splitting 500,000 rows into 50 tiny 10k-row batches is 1.69x slower (7.33 s vs. 4.33 s) and 6.5x more "
        "expensive ($0.00401 vs. $0.00061) than using 5 batches of 100k rows. Two cloud mechanisms explain this: "
        "(1) AWS Step Functions Standard Workflows charge $0.000025 per state transition, so 50 batches trigger ~8x "
        "more transitions than 5 batches; and (2) the Aggregator must perform 50 sequential S3 GET requests and "
        "JSON merges (2,305 ms vs. 806 ms). For lightweight CSV analytics, coarse batches (50k–100k rows) are "
        "strongly superior."
    )

    # --- EXP 3 ---
    add_heading_2(doc, "5.4 Experiment 3: AWS Lambda Memory & vCPU Power Tuning (512 vs. 1024 vs. 2048 MB)")
    m512_wk = exp3[512]["avg_worker_ms"]
    exp3_rows = []
    for m in [512, 1024, 2048]:
        d = exp3[m]
        w_sp = m512_wk / d["avg_worker_ms"]
        exp3_rows.append([
            f"{m} MB",
            f"{d['workflow_ms']/1000:.2f} s",
            f"{d['avg_worker_ms']:,.0f} ms",
            f"{w_sp:.2f}x",
            f"{d['aggregator_ms']:,.0f} ms",
            f"{d['throughput']:,.0f}",
            f"${d['cost_usd']:.5f}",
        ])
    add_styled_table(
        doc,
        ["Worker RAM", "Workflow (med)", "Avg Worker", "Worker Speedup", "Aggregator", "Throughput (ev/s)", "Est. Cost"],
        exp3_rows,
        [WD_ALIGN_PARAGRAPH.CENTER] + [WD_ALIGN_PARAGRAPH.RIGHT] * 6,
    )

    add_figure(
        doc,
        ROOT / "results" / "charts" / "exp3_memory_cost.png",
        "Figure 8: Experiment 3 — AWS Lambda Power Tuning showing worker latency reduction vs. estimated run cost across 512 MB, 1024 MB, and 2048 MB (2,756,101 events, 28 batches, Concurrency = 5).",
        width_in=6.1,
    )

    add_callout(
        doc,
        "Key Insights — Experiment 3 (Proportional vCPU Scaling & Optimal Sweet Spot)",
        "CloudWatch logs (Figure 3) reveal that each worker consumes only 114–117 MB of actual RAM even when "
        "allocated 2048 MB. Yet doubling memory from 512 MB to 1024 MB speeds up workers by 1.98x (3,109 ms -> "
        "1,569 ms) and cuts total workflow time by 38% (25.04 s -> 15.48 s) at virtually identical cost ($0.00297 "
        "vs. $0.00298). This directly confirms AWS Lambda's linear vCPU-to-memory allocation model. Moving to "
        "2048 MB reaches 238,913 events/s (11.54 s total, 3.47x faster workers) for only +3.7% extra cost, with "
        "diminishing returns beyond ~1,769 MB because single-threaded Python cannot saturate >1 vCPU and S3 I/O "
        "(~56 ms/worker) remains fixed."
    )

    # ==================== SECTION 6 ====================
    add_heading_1(doc, "6. Cost Governance & Cost–Performance Optimization")
    add_body(
        doc,
        "Using standard AWS on-demand pricing (Lambda: $0.0000166667 per GB-second and $0.20 per 1M requests; "
        "Step Functions Standard: $0.000025 per state transition), our entire 27-run benchmark suite over "
        "more than 54 million cumulative event rows incurred an estimated on-demand cost of under $0.08 USD "
        "(and $0.00 within the AWS Free Tier of 1M Lambda requests, 400,000 GB-seconds, and 4,000 Step Functions "
        "state transitions per month). An AWS Billing Budget Alert ($5/month) was configured prior to deployment."
    )
    add_body(
        doc,
        "Recommended Production Configuration: Combining our findings from all three experiments, the optimal "
        "cost–performance operating point for Retailrocket clickstream batch analytics is Batch Size = 100,000 "
        "rows (28 batches), Worker Memory = 1024 MB (or 2048 MB when latency SLAs dominate), and Concurrency = 10. "
        "This configuration minimizes Step Functions transition fees, exploits linear vCPU scaling without paying "
        "for unused multi-core capacity, and processes all 2.75M events in roughly 10–12 seconds for ~$0.003 per run."
    )

    # ==================== SECTION 7 ====================
    add_heading_1(doc, "7. Limitations, Risk Mitigation & Future Work")
    add_bullet(doc, "Sequential Aggregator Bottleneck: ", "In our aws_full_summary.json telemetry, the Aggregator (512 MB) spent 4,862 ms total — 2,822 ms merging JSON counters and ~2,040 ms (42%) performing sequential S3 GET/PUT calls across 28 partial files. Using Python ThreadPoolExecutor for concurrent S3 downloads and raising Aggregator RAM to 1024 MB would cut this sequential bottleneck by >60%, directly improving Amdahl's speedup ceiling.")
    add_bullet(doc, "Historical Batch vs. Real-Time Streaming: ", "Retailrocket events.csv is a static historical archive. Real-time clickstream ingestion would replace S3 batch drops with Amazon Kinesis Data Streams or MSK feeding Lambda event-source mappings.")
    add_bullet(doc, "Cross-Batch Stateful Analytics: ", "Additive metrics (views, cart additions, transactions, hourly/daily histograms) aggregate exactly across batches, whereas exact unique-visitor counts or per-user conversion funnels require either HyperLogLog sketches, visitor-keyed partitioning (shuffle), or DynamoDB/Athena.")
    add_bullet(doc, "Step Functions Scale Limits: ", "Standard Inline Map states are bounded by the 256 KB payload limit and 40 concurrent iterations. Scaling to tens of thousands of S3 objects would transition cleanly to Step Functions Distributed Map reading directly from an S3 prefix.")

    # ==================== SECTION 8 ====================
    add_heading_1(doc, "8. Conclusion, Team Contribution & References")
    add_heading_2(doc, "8.1 Conclusion")
    add_body(
        doc,
        "We successfully designed, deployed, verified, and benchmarked an end-to-end Serverless Parallel "
        "Clickstream Analytics pipeline on AWS using S3, Step Functions Map, AWS Lambda, IAM, and CloudWatch. "
        "Across 2.75 million real e-commerce events and 27 live AWS executions, the system achieved 100% "
        "numerical accuracy against local ground truth, up to 6.31x parallel speedup at constant cost, 238,913 "
        "events/s peak throughput at 2048 MB, and clear empirical evidence of Amdahl's Law, orchestration "
        "overhead, cold starts, and Lambda vCPU-to-memory scaling."
    )

    add_heading_2(doc, "8.2 Team Contribution")
    contrib_rows = [
        ["Nguyen Tan Hung (2352439)", "50%", "AWS architecture & IaC (SAM template, Step Functions ASL, boto3 deploy), Lambda Worker & Aggregator implementation, live AWS benchmarking, CloudWatch telemetry."],
        ["Phan Tran Quoc Tuan (2353273)", "50%", "Dataset exploration & batch splitting/ground-truth pipeline, local & AWS accuracy verification, interactive Chart.js dashboard, benchmark plotting, report & presentation."],
    ]
    add_styled_table(
        doc,
        ["Student Name (ID)", "Contribution", "Responsibilities"],
        contrib_rows,
        [WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT],
    )

    add_heading_2(doc, "8.3 References")
    refs = [
        "[1] Retailrocket Recommender System Dataset, Kaggle. https://www.kaggle.com/datasets/retailrocket/ecommerce-dataset",
        "[2] Amazon Web Services, AWS Lambda Developer Guide — Configuring Lambda Function Memory & Pricing. https://docs.aws.amazon.com/lambda/",
        "[3] Amazon Web Services, AWS Step Functions Developer Guide — Using Map State for Dynamic Parallelism. https://docs.aws.amazon.com/step-functions/",
        "[4] D. E. Comer, The Cloud Computing Book: The Future of Computing Explained, CRC Press, 2021.",
        "[5] G. M. Amdahl, 'Validity of the Single Processor Approach to Achieving Large Scale Computing Capabilities,' AFIPS Conference Proceedings, 1967.",
    ]
    for ref in refs:
        add_body(doc, ref, space_after=3)

    out_docx = REPORT_DIR / "Final_Report_Cloud_NPC.docx"
    doc.save(str(out_docx))
    return out_docx


def build_markdown(summary: dict, exp1, exp2, exp3) -> Path:
    c1_wf = exp1[1]["workflow_ms"]
    md = f"""# Serverless E-Commerce Clickstream Analytics and Parallel Processing Using AWS Lambda

**University:** Ho Chi Minh City University of Technology (HCMUT – VNU-HCM)  
**Faculty:** Computer Science and Engineering — High Performance Computing Lab (HPC Lab)  
**Course:** Cloud Computing (Semester 1, 2026–2027) | **Instructor:** Assoc. Prof. Thoai Nam  
**Group:** `Cloud_NPC` — Nguyen Tan Hung (`2352439`) & Phan Tran Quoc Tuan (`2353273`)  
**Submission Date:** December 12, 2026

---

## Abstract
This report presents the design, deployment, verification, and empirical benchmarking of a **Serverless Map-Reduce Clickstream Analytics Pipeline** on **AWS (`ap-southeast-1`)** using the real-world **Retailrocket E-Commerce Dataset** (`2,756,101` valid events across 139 days). Across **27 live AWS executions** (0 errors, 100% exact agreement with local ground truth):
- **Parallelism (Exp 1):** Scaling concurrency `1 -> 10` reduces median workflow time from **101.77 s to 16.12 s (6.31x speedup, 170,974 ev/s)** at constant cost (**~$0.0030/run**), bounded by Amdahl's Law (~5.1 s sequential Aggregator).
- **Batch Size (Exp 2):** Over-partitioning into 50 batches of 10k rows is **1.69x slower** and **6.5x more expensive** (`$0.00401` vs. `$0.00061`) than 5 batches of 100k rows due to Step Functions transition fees and S3 fan-in overhead.
- **Memory Power Tuning (Exp 3):** Increasing Lambda RAM `512 -> 1024 MB` halves worker duration (`3,109 ms -> 1,569 ms`) at identical cost (`$0.00297` vs. `$0.00298`), while CloudWatch confirms actual usage is only **114–117 MB** (`Init Duration = 80.81 ms`), proving proportional vCPU scaling.

---

## 1. Verified Dataset Summary (`events.csv`)
| Metric | Verified Value (UTC) |
| :--- | ---: |
| Total Valid Events | `{summary['total_events']:,}` (0 invalid) |
| Product Views (`view`) | `{summary['view_count']:,}` (96.67%) |
| Add to Cart (`addtocart`) | `{summary['addtocart_count']:,}` (2.52%) |
| Transactions (`transaction`) | `{summary['transaction_count']:,}` (0.81%) |
| Transaction / View Event Ratio | `{summary['transaction_to_view_ratio']*100:.2f}%` |
| AWS Verified Run ID | `{summary['run_id']}` |

---

## 2. Empirical AWS Benchmark Summary (Median of 3 Repeats)

### Experiment 1 — Parallelism (2.75M rows, 28 batches × 100k, 512 MB)
| Concurrency | Workflow (median) | Speedup | Efficiency | Avg Worker | Aggregator | Throughput (ev/s) | Est. Cost |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | {exp1[1]['workflow_ms']/1000:.2f} s | 1.00x | 100.0% | {exp1[1]['avg_worker_ms']:,.0f} ms | {exp1[1]['aggregator_ms']:,.0f} ms | {exp1[1]['throughput']:,.0f} | ${exp1[1]['cost_usd']:.5f} |
| 5 | {exp1[5]['workflow_ms']/1000:.2f} s | {c1_wf/exp1[5]['workflow_ms']:.2f}x | {(c1_wf/exp1[5]['workflow_ms'])/5*100:.1f}% | {exp1[5]['avg_worker_ms']:,.0f} ms | {exp1[5]['aggregator_ms']:,.0f} ms | {exp1[5]['throughput']:,.0f} | ${exp1[5]['cost_usd']:.5f} |
| 10 | {exp1[10]['workflow_ms']/1000:.2f} s | {c1_wf/exp1[10]['workflow_ms']:.2f}x | {(c1_wf/exp1[10]['workflow_ms'])/10*100:.1f}% | {exp1[10]['avg_worker_ms']:,.0f} ms | {exp1[10]['aggregator_ms']:,.0f} ms | {exp1[10]['throughput']:,.0f} | ${exp1[10]['cost_usd']:.5f} |

### Experiment 2 — Batch Size (500k rows, Concurrency = 5, 512 MB)
| Batch Size | Batches | Workflow (median) | Avg Worker | Aggregator | Throughput (ev/s) | Est. Cost |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 10,000 | 50 | {exp2[10000]['workflow_ms']/1000:.2f} s | {exp2[10000]['avg_worker_ms']:,.0f} ms | {exp2[10000]['aggregator_ms']:,.0f} ms | {exp2[10000]['throughput']:,.0f} | ${exp2[10000]['cost_usd']:.5f} |
| 50,000 | 10 | {exp2[50000]['workflow_ms']/1000:.2f} s | {exp2[50000]['avg_worker_ms']:,.0f} ms | {exp2[50000]['aggregator_ms']:,.0f} ms | {exp2[50000]['throughput']:,.0f} | ${exp2[50000]['cost_usd']:.5f} |
| 100,000 | 5 | {exp2[100000]['workflow_ms']/1000:.2f} s | {exp2[100000]['avg_worker_ms']:,.0f} ms | {exp2[100000]['aggregator_ms']:,.0f} ms | {exp2[100000]['throughput']:,.0f} | ${exp2[100000]['cost_usd']:.5f} |

### Experiment 3 — Memory Tuning (2.75M rows, 28 batches × 100k, Concurrency = 5)
| Worker RAM | Workflow (median) | Avg Worker | Worker Speedup | Aggregator | Throughput (ev/s) | Est. Cost |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 512 MB | {exp3[512]['workflow_ms']/1000:.2f} s | {exp3[512]['avg_worker_ms']:,.0f} ms | 1.00x | {exp3[512]['aggregator_ms']:,.0f} ms | {exp3[512]['throughput']:,.0f} | ${exp3[512]['cost_usd']:.5f} |
| 1024 MB | {exp3[1024]['workflow_ms']/1000:.2f} s | {exp3[1024]['avg_worker_ms']:,.0f} ms | {exp3[512]['avg_worker_ms']/exp3[1024]['avg_worker_ms']:.2f}x | {exp3[1024]['aggregator_ms']:,.0f} ms | {exp3[1024]['throughput']:,.0f} | ${exp3[1024]['cost_usd']:.5f} |
| 2048 MB | {exp3[2048]['workflow_ms']/1000:.2f} s | {exp3[2048]['avg_worker_ms']:,.0f} ms | {exp3[512]['avg_worker_ms']/exp3[2048]['avg_worker_ms']:.2f}x | {exp3[2048]['aggregator_ms']:,.0f} ms | {exp3[2048]['throughput']:,.0f} | ${exp3[2048]['cost_usd']:.5f} |

---

## 3. Embedded Evidence & Figures
- `../results/screenshots/02_aws_step_functions.png` — AWS Step Functions Graph View (28-batch Map-Reduce)
- `../results/screenshots/01_aws_s3.png` — Amazon S3 Bucket (`partials/` & `summary.json`)
- `../results/screenshots/03_aws_cloudwatch_logs.png` — CloudWatch Logs (`Init Duration = 80.81 ms`, `Max Memory Used = 114 MB`)
- `../results/screenshots/summary.png` & `benchmark.png` — Interactive Dashboard
- `../results/charts/exp1_concurrency.png`, `exp2_batch_size.png`, `exp3_memory_cost.png` — 300-DPI Benchmark Charts
"""
    out_md = REPORT_DIR / "Final_Report_Cloud_NPC.md"
    out_md.write_text(md, encoding="utf-8")
    return out_md


def main():
    summary = json.loads((ROOT / "results" / "aws_full_summary.json").read_text(encoding="utf-8"))
    raw_rows, exp1, exp2, exp3 = load_benchmark_medians(ROOT / "results" / "benchmark_results.csv")
    docx_path = build_docx(summary, raw_rows, exp1, exp2, exp3)
    md_path = build_markdown(summary, exp1, exp2, exp3)
    print(f"[OK] Generated Word Report : {docx_path} ({docx_path.stat().st_size:,} bytes)")
    print(f"[OK] Generated MD Report   : {md_path} ({md_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
