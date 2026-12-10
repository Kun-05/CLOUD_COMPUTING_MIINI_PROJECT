"""
Generate the 14-slide widescreen (16:9) PowerPoint deck for Group Cloud_NPC:
"Serverless E-Commerce Clickstream Analytics & Parallel Processing Using AWS Lambda"

Synchronized 100% with the final 23-page LaTeX report (Final_Report_Cloud_NPC.pdf):
  - Embeds the 300-DPI AWS System Architecture Diagram (00_aws_architecture.png)
  - Showcases the live public AWS Amplify + API Gateway web app (04_live_web_dashboard.png)
  - Embeds all 3 unified 300-DPI benchmark charts (exp1/exp2/exp3) + AWS Console screenshots
  - Uses exact verified numbers and tightened v4 scientific wording throughout.

Output: slides/Cloud_NPC_MiniProject_Slides.pptx
"""

from pathlib import Path
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
SLIDES_DIR = ROOT / "slides"
SLIDES_DIR.mkdir(parents=True, exist_ok=True)

SHOTS = ROOT / "results" / "screenshots"
CHARTS = ROOT / "results" / "charts"
GRAPHICS = ROOT / "report_overleaf" / "graphics"
LOGO = GRAPHICS / "hcmut.png"

TOTAL_SLIDES = 14
LIVE_WEB_URL = "https://prod.d2k96i2vne9bym.amplifyapp.com/"

# Unified Palette (matched to academic charts & HCMUT theme)
NAVY = RGBColor(0x0F, 0x17, 0x2A)       # Deep navy (title slide / header bar)
NAVY_MID = RGBColor(0x1B, 0x36, 0x5D)   # HCMUT navy
BLUE = RGBColor(0x00, 0x56, 0xA6)       # Primary blue (workflow runtime)
ORANGE = RGBColor(0xF5, 0x9E, 0x0B)     # AWS amber/orange (worker latency)
TEAL = RGBColor(0x16, 0x83, 0x6D)       # Teal (throughput / speedup / live)
RED = RGBColor(0xC5, 0x44, 0x44)        # Muted red (cost)
BG_LIGHT = RGBColor(0xF8, 0xFA, 0xFC)   # Slide light background
CARD_BG = RGBColor(0xFF, 0xFF, 0xFF)    # White card
CARD_TINT = RGBColor(0xEF, 0xF6, 0xFF)  # Light blue tint card
BORDER = RGBColor(0xCB, 0xD5, 0xE1)     # Slate border
TEXT_DARK = RGBColor(0x1E, 0x29, 0x3B)  # Dark slate text
TEXT_MUTED = RGBColor(0x47, 0x55, 0x69) # Muted text
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
SOFT_LIGHT = RGBColor(0xCB, 0xD5, 0xE1)


def set_slide_bg(slide, color: RGBColor) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, title: str, subtitle: str, page_num: int) -> None:
    set_slide_bg(slide, BG_LIGHT)
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(1.05))
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()

    strip = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(1.05), Inches(13.333), Inches(0.05))
    strip.fill.solid()
    strip.fill.fore_color.rgb = ORANGE
    strip.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.55), Inches(0.12), Inches(12.2), Inches(0.52))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    r = tf.paragraphs[0].add_run()
    r.text = title
    r.font.name = "Calibri"
    r.font.size = Pt(23.5)
    r.font.bold = True
    r.font.color.rgb = WHITE

    sb = slide.shapes.add_textbox(Inches(0.55), Inches(0.64), Inches(12.2), Inches(0.32))
    stf = sb.text_frame
    stf.margin_left = stf.margin_top = stf.margin_right = stf.margin_bottom = 0
    sr = stf.paragraphs[0].add_run()
    sr.text = subtitle
    sr.font.name = "Calibri"
    sr.font.size = Pt(12.5)
    sr.font.color.rgb = SOFT_LIGHT

    ft = slide.shapes.add_textbox(Inches(0.55), Inches(7.12), Inches(10.8), Inches(0.28))
    fr = ft.text_frame.paragraphs[0].add_run()
    fr.text = "Cloud Computing Mini-Project (HK1 2026–2027)  •  Group Cloud_NPC  •  CSE – HCMUT"
    fr.font.name = "Calibri"
    fr.font.size = Pt(10)
    fr.font.color.rgb = TEXT_MUTED

    pg = slide.shapes.add_textbox(Inches(11.8), Inches(7.12), Inches(1.0), Inches(0.28))
    pgp = pg.text_frame.paragraphs[0]
    pgp.alignment = PP_ALIGN.RIGHT
    pgr = pgp.add_run()
    pgr.text = f"{page_num} / {TOTAL_SLIDES}"
    pgr.font.name = "Calibri"
    pgr.font.size = Pt(10.5)
    pgr.font.bold = True
    pgr.font.color.rgb = NAVY_MID


def add_card(slide, left, top, width, height, fill_color=CARD_BG, border_color=BORDER):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.adjustments[0] = 0.04
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    shape.line.color.rgb = border_color
    shape.line.width = Pt(1)
    return shape


def add_kpi_card(slide, left, top, width, height, label: str, value: str, sub: str, accent=BLUE):
    add_card(slide, left, top, width, height, CARD_BG, BORDER)
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left + 0.02), Inches(top), Inches(width - 0.04), Inches(0.07))
    bar.fill.solid()
    bar.fill.fore_color.rgb = accent
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(left + 0.14), Inches(top + 0.13), Inches(width - 0.28), Inches(height - 0.18))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0

    r1 = tf.paragraphs[0].add_run()
    r1.text = label.upper()
    r1.font.name = "Calibri"
    r1.font.size = Pt(9.5)
    r1.font.bold = True
    r1.font.color.rgb = TEXT_MUTED

    p2 = tf.add_paragraph()
    p2.space_before = Pt(3)
    r2 = p2.add_run()
    r2.text = value
    r2.font.name = "Calibri"
    r2.font.size = Pt(21)
    r2.font.bold = True
    r2.font.color.rgb = accent

    p3 = tf.add_paragraph()
    p3.space_before = Pt(2)
    r3 = p3.add_run()
    r3.text = sub
    r3.font.name = "Calibri"
    r3.font.size = Pt(10)
    r3.font.color.rgb = TEXT_DARK


def add_bullets(slide, left, top, width, height, items: list[tuple[str, str]], font_size=13, space_after=7):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    for idx, (bold_part, rest) in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = 1.15
        rb = p.add_run()
        rb.text = "• " + bold_part
        rb.font.name = "Calibri"
        rb.font.size = Pt(font_size)
        rb.font.bold = True
        rb.font.color.rgb = NAVY_MID
        rr = p.add_run()
        rr.text = rest
        rr.font.name = "Calibri"
        rr.font.size = Pt(font_size)
        rr.font.color.rgb = TEXT_DARK


def add_picture_fit(slide, img_path: Path, box_left, box_top, box_w, box_h):
    with Image.open(img_path) as im:
        iw, ih = im.size
    aspect = iw / ih
    box_aspect = box_w / box_h
    if aspect > box_aspect:
        w = box_w
        h = box_w / aspect
        left = box_left
        top = box_top + (box_h - h) / 2
    else:
        h = box_h
        w = box_h * aspect
        top = box_top
        left = box_left + (box_w - w) / 2
    slide.shapes.add_picture(str(img_path), Inches(left), Inches(top), width=Inches(w), height=Inches(h))


def add_simple_table(slide, left, top, width, height, headers, rows, font_size=11.5, col_widths=None):
    tbl_shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    tbl = tbl_shape.table
    if col_widths:
        for idx, cw in enumerate(col_widths):
            tbl.columns[idx].width = Inches(cw)
    for c_idx, h in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY_MID
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = h
        r.font.name = "Calibri"
        r.font.size = Pt(font_size)
        r.font.bold = True
        r.font.color.rgb = WHITE

    for r_idx, row in enumerate(rows):
        bg = CARD_TINT if r_idx % 2 == 1 else WHITE
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx + 1, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if c_idx in (0, len(headers) - 1) and len(headers) <= 3 else (PP_ALIGN.LEFT if c_idx == 0 else PP_ALIGN.CENTER)
            r = p.add_run()
            r.text = str(val)
            r.font.name = "Calibri"
            r.font.size = Pt(font_size)
            r.font.color.rgb = TEXT_DARK


def build_deck() -> Path:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # ==================== SLIDE 1: TITLE ====================
    s1 = prs.slides.add_slide(blank)
    set_slide_bg(s1, NAVY)

    accent = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.22), Inches(7.5))
    accent.fill.solid()
    accent.fill.fore_color.rgb = ORANGE
    accent.line.fill.background()

    if LOGO.exists():
        add_picture_fit(s1, LOGO, 11.15, 0.50, 1.55, 1.55)

    tb_u = s1.shapes.add_textbox(Inches(0.85), Inches(0.60), Inches(9.8), Inches(0.75))
    r = tb_u.text_frame.paragraphs[0].add_run()
    r.text = "HO CHI MINH CITY UNIVERSITY OF TECHNOLOGY (HCMUT – VNU-HCM)\nFaculty of Computer Science and Engineering  •  HPC Lab"
    r.font.name = "Calibri"
    r.font.size = Pt(13)
    r.font.color.rgb = SOFT_LIGHT

    badge = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.85), Inches(1.65), Inches(4.1), Inches(0.45))
    badge.fill.solid()
    badge.fill.fore_color.rgb = BLUE
    badge.line.fill.background()
    bp = badge.text_frame.paragraphs[0]
    bp.alignment = PP_ALIGN.CENTER
    br = bp.add_run()
    br.text = "CLOUD COMPUTING MINI-PROJECT"
    br.font.name = "Calibri"
    br.font.size = Pt(13)
    br.font.bold = True
    br.font.color.rgb = WHITE

    tb_t = s1.shapes.add_textbox(Inches(0.85), Inches(2.28), Inches(11.4), Inches(1.75))
    tf_t = tb_t.text_frame
    tf_t.word_wrap = True
    rt = tf_t.paragraphs[0].add_run()
    rt.text = "Serverless E-Commerce Clickstream Analytics\nand Parallel Processing Using AWS Lambda"
    rt.font.name = "Calibri"
    rt.font.size = Pt(35)
    rt.font.bold = True
    rt.font.color.rgb = WHITE

    tb_s = s1.shapes.add_textbox(Inches(0.85), Inches(4.12), Inches(11.5), Inches(0.65))
    tf_s = tb_s.text_frame
    tf_s.word_wrap = True
    rs = tf_s.paragraphs[0].add_run()
    rs.text = "Retailrocket Dataset (2.75M Events) • AWS S3, Step Functions, Lambda, API Gateway & Amplify Hosting"
    rs.font.name = "Calibri"
    rs.font.size = Pt(15.5)
    rs.font.color.rgb = ORANGE

    meta = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.85), Inches(5.05), Inches(11.65), Inches(1.85))
    meta.fill.solid()
    meta.fill.fore_color.rgb = RGBColor(0x1E, 0x29, 0x3B)
    meta.line.color.rgb = RGBColor(0x33, 0x41, 0x55)
    mtf = meta.text_frame
    mtf.word_wrap = True
    mtf.margin_left = Inches(0.3)
    mtf.margin_top = Inches(0.2)

    mp1 = mtf.paragraphs[0]
    mp1.alignment = PP_ALIGN.LEFT
    mr1 = mp1.add_run()
    mr1.text = "Group Cloud_NPC (50% / 50%):   Nguyen Tan Hung (2352439)   |   Phan Tran Quoc Tuan (2353273)"
    mr1.font.name = "Calibri"
    mr1.font.size = Pt(15)
    mr1.font.bold = True
    mr1.font.color.rgb = WHITE

    mp2 = mtf.add_paragraph()
    mp2.alignment = PP_ALIGN.LEFT
    mp2.space_before = Pt(7)
    mr2 = mp2.add_run()
    mr2.text = "Instructor: Assoc. Prof. Thoai Nam   •   Region: AWS ap-southeast-1 (Singapore)   •   December 2026"
    mr2.font.name = "Calibri"
    mr2.font.size = Pt(13)
    mr2.font.color.rgb = SOFT_LIGHT

    mp3 = mtf.add_paragraph()
    mp3.alignment = PP_ALIGN.LEFT
    mp3.space_before = Pt(7)
    mr3 = mp3.add_run()
    mr3.text = f"Live Public Web App:   {LIVE_WEB_URL}"
    mr3.font.name = "Calibri"
    mr3.font.size = Pt(13.5)
    mr3.font.bold = True
    mr3.font.color.rgb = RGBColor(0x34, 0xD3, 0x99)

    # ==================== SLIDE 2: PROBLEM & RESEARCH QUESTIONS ====================
    s2 = prs.slides.add_slide(blank)
    add_header(s2, "1. Motivation, Problem Statement & Research Questions", "Why Serverless Map-Reduce for E-Commerce Clickstream Analytics?", 2)

    add_card(s2, 0.55, 1.35, 5.9, 5.55, CARD_BG, BORDER)
    t2l = s2.shapes.add_textbox(Inches(0.8), Inches(1.55), Inches(5.4), Inches(0.45))
    r = t2l.text_frame.paragraphs[0].add_run()
    r.text = "Problem & Cloud Motivation"
    r.font.size = Pt(18)
    r.font.bold = True
    r.font.color.rgb = NAVY_MID
    add_bullets(s2, 0.8, 2.15, 5.4, 4.5, [
        ("Sequential Bottleneck: ", "Processing millions of clickstream rows on one host is slow and hard to scale horizontally."),
        ("Idle Provisioning Overhead: ", "Periodic analytical jobs leave always-on virtual machines idle between runs."),
        ("Serverless Paradigm (FaaS): ", "AWS Lambda + Step Functions provide elastic parallelism, zero server ops, and millisecond billing."),
        ("Systems Trade-offs: ", "Requires empirical evaluation of first-run latency, orchestration overhead, Amdahl's Law, and memory–vCPU coupling."),
    ], font_size=13.8, space_after=11)

    add_card(s2, 6.8, 1.35, 5.98, 3.65, CARD_TINT, BLUE)
    t2r = s2.shapes.add_textbox(Inches(7.05), Inches(1.55), Inches(5.5), Inches(0.45))
    r = t2r.text_frame.paragraphs[0].add_run()
    r.text = "Three Empirical Research Questions"
    r.font.size = Pt(18)
    r.font.bold = True
    r.font.color.rgb = NAVY_MID
    add_bullets(s2, 7.05, 2.12, 5.5, 2.7, [
        ("RQ1 (Parallel Scalability): ", "How do workflow latency, throughput, efficiency, and modeled cost scale across Concurrency = 1, 5, and 10?"),
        ("RQ2 (Batch Granularity): ", "How does splitting into 10k / 50k / 100k rows impact orchestration transitions, fan-in, and cost?"),
        ("RQ3 (Memory–vCPU Tuning): ", "How does 512 / 1024 / 2048 MB worker RAM impact latency, actual RAM usage, and cost efficiency?"),
    ], font_size=13.2, space_after=9)

    add_card(s2, 6.8, 5.2, 5.98, 1.7, CARD_BG, BORDER)
    add_bullets(s2, 7.05, 5.36, 5.5, 1.45, [
        ("In Scope: ", "Retailrocket events.csv (2.75M rows), AWS S3 + Step Functions + Lambda, 27 live AWS runs, public Amplify + API Gateway web app."),
        ("Explicit Non-Goals: ", "No multi-user auth, no Kafka/Kinesis streaming, no recommender ML or item_properties joins."),
    ], font_size=12.2, space_after=6)

    # ==================== SLIDE 3: DATASET & BATCH DESIGN ====================
    s3 = prs.slides.add_slide(blank)
    add_header(s3, "2. Dataset Characterization & Batch Partitioning", "Retailrocket E-Commerce Clickstream (Kaggle events.csv — 94.2 MB, 139 Days UTC)", 3)

    add_kpi_card(s3, 0.55, 1.35, 2.9, 1.4, "Total Valid Events", "2,756,101", "0 malformed rows • May–Sep 2015", BLUE)
    add_kpi_card(s3, 3.65, 1.35, 2.9, 1.4, "Product Views", "2,664,312", "96.67% of all events", NAVY_MID)
    add_kpi_card(s3, 6.75, 1.35, 2.9, 1.4, "Add to Cart", "69,332", "2.52% of all events", ORANGE)
    add_kpi_card(s3, 9.85, 1.35, 2.93, 1.4, "Transactions", "22,457", "0.84% Tx/View event ratio", TEAL)

    t3 = s3.shapes.add_textbox(Inches(0.55), Inches(2.98), Inches(12.2), Inches(0.4))
    r = t3.text_frame.paragraphs[0].add_run()
    r.text = "Four Controlled S3 Batch Sets (93 CSV Objects Total) + Local Ground Truth"
    r.font.size = Pt(16)
    r.font.bold = True
    r.font.color.rgb = NAVY_MID

    add_simple_table(
        s3, 0.55, 3.45, 12.23, 2.35,
        ["S3 Prefix", "Rows", "Batch Size", "Batches", "Experimental Purpose"],
        [
            ["input/full_100k/", "2,756,101 (Full)", "Up to 100k*", "28", "Exp 1 (Concurrency) & Exp 3 (Memory Tuning)"],
            ["input/exp2_10k/", "500,000 (Slice)", "10,000", "50", "Exp 2 (Fine-grained batch overhead)"],
            ["input/exp2_50k/", "500,000 (Slice)", "50,000", "10", "Exp 2 (Medium batch balance)"],
            ["input/exp2_100k/", "500,000 (Slice)", "100,000", "5", "Exp 2 (Coarse-grained batch)"],
        ],
        font_size=12.3,
    )

    add_card(s3, 0.55, 6.0, 12.23, 0.9, CARD_TINT, BLUE)
    add_bullets(s3, 0.75, 6.13, 11.8, 0.7, [
        ("Partitioning & Ground Truth: ", "*Full dataset = 27 × 100,000 + 56,101 rows. prepare_batches.py streams CSVs and generates _ground_truth.json for 1:1 aggregate verification."),
    ], font_size=12.2, space_after=0)

    # ==================== SLIDE 4: END-TO-END AWS ARCHITECTURE ====================
    s4 = prs.slides.add_slide(blank)
    add_header(s4, "3. End-to-End AWS Serverless Architecture", "Region ap-southeast-1 (Singapore) • Map-Reduce Compute + Public HTTPS Web Tier", 4)

    add_card(s4, 0.55, 1.30, 12.23, 4.45, CARD_BG, BORDER)
    add_picture_fit(s4, GRAPHICS / "00_aws_architecture.png", 0.65, 1.36, 12.03, 4.33)

    add_card(s4, 0.55, 5.90, 3.9, 1.05, CARD_TINT, BLUE)
    add_bullets(s4, 0.72, 6.00, 3.6, 0.9, [
        ("Minimal-Dependency Python 3.12: ", "Stdlib + pre-installed boto3 (<4 KB zip), zero heavy native deps."),
    ], font_size=11.5, space_after=0)

    add_card(s4, 4.72, 5.90, 3.9, 1.05, CARD_TINT, BLUE)
    add_bullets(s4, 4.89, 6.00, 3.6, 0.9, [
        ("Private S3 + Least-Privilege IAM: ", "Block Public Access ON; 3 separate IAM roles for Pipeline, SFN, and API."),
    ], font_size=11.5, space_after=0)

    add_card(s4, 8.88, 5.90, 3.9, 1.05, CARD_TINT, BLUE)
    add_bullets(s4, 9.05, 6.00, 3.6, 0.9, [
        ("One-Command Provisioning: ", "AWS SAM template.yaml + pure-boto3 deploy_to_aws.py --deploy-frontend."),
    ], font_size=11.5, space_after=0)

    # ==================== SLIDE 5: PUBLIC SERVERLESS WEB & API LAYER ====================
    s5 = prs.slides.add_slide(blank)
    add_header(s5, "4. Public Serverless Web & API Layer", "Exposing Analytics & On-Demand Pipeline Control While Keeping S3 Strictly Private", 5)

    t5l = s5.shapes.add_textbox(Inches(0.55), Inches(1.30), Inches(7.7), Inches(0.4))
    r = t5l.text_frame.paragraphs[0].add_run()
    r.text = "Amazon API Gateway HTTP API v2 (retailrocket-dashboard-http-api)"
    r.font.size = Pt(15.5)
    r.font.bold = True
    r.font.color.rgb = NAVY_MID

    add_simple_table(
        s5, 0.55, 1.78, 7.8, 5.05,
        ["Method", "Route", "Dashboard API Lambda Behavior"],
        [
            ["GET", "/health", "Returns service health, region, and passcode status"],
            ["GET", "/runs", "Lists output/<run_id>/summary.json (newest first) & datasets"],
            ["GET", "/summary", "Reads latest or specific (?run_id=...) summary from private S3"],
            ["GET", "/benchmarks", "Serves results/benchmark_results.json for interactive view"],
            ["POST", "/run", "Validates passcode, dataset & concurrency (1–10) → StartExecution"],
            ["GET", "/status", "Verifies project ARN prefix → polls DescribeExecution"],
        ],
        font_size=11.8,
        col_widths=[1.05, 1.65, 5.10],
    )

    add_card(s5, 8.6, 1.35, 4.18, 5.48, CARD_TINT, BLUE)
    t5r = s5.shapes.add_textbox(Inches(8.8), Inches(1.52), Inches(3.8), Inches(0.4))
    r = t5r.text_frame.paragraphs[0].add_run()
    r.text = "Security & Hosting Architecture"
    r.font.size = Pt(16)
    r.font.bold = True
    r.font.color.rgb = NAVY_MID
    add_bullets(s5, 8.8, 2.02, 3.8, 4.65, [
        ("AWS Amplify Hosting: ", "Serves dashboard/index.html + auto-generated config.js over managed HTTPS/TLS."),
        ("Dedicated IAM Role: ", "retailrocket-api-exec-role has read-only S3 + scoped SFN Start/Describe permissions."),
        ("Origin-Locked CORS: ", "Deployer automatically locks API CORS to the live Amplify HTTPS domain."),
        ("Abuse Guardrails: ", "API Gateway throttling (5 req/s, burst 10) + constant-time hmac RUN_PASSCODE check on POST /run."),
        ("Live Polling UX: ", "UI triggers POST /run, polls GET /status every 2s, and refreshes charts on SUCCEEDED."),
    ], font_size=12.0, space_after=8)

    # ==================== SLIDE 6: AWS INFRASTRUCTURE EVIDENCE ====================
    s6 = prs.slides.add_slide(blank)
    add_header(s6, "5. Live AWS Pipeline Deployment Evidence", "Verified Execution on AWS Step Functions & Amazon S3 (ap-southeast-1)", 6)

    add_card(s6, 0.55, 1.35, 5.2, 5.5, CARD_BG, BORDER)
    add_picture_fit(s6, SHOTS / "02_aws_step_functions.png", 0.7, 1.48, 4.9, 4.65)
    c6l = s6.shapes.add_textbox(Inches(0.7), Inches(6.20), Inches(4.9), Inches(0.55))
    c6l.text_frame.word_wrap = True
    p6l = c6l.text_frame.paragraphs[0]
    p6l.alignment = PP_ALIGN.CENTER
    r = p6l.add_run()
    r.text = "Step Functions Graph View: 28 batches (Iter #27) → AggregateResults Succeeded"
    r.font.size = Pt(11.0)
    r.font.bold = True
    r.font.color.rgb = NAVY_MID

    add_card(s6, 6.0, 1.35, 6.78, 5.5, CARD_BG, BORDER)
    add_picture_fit(s6, SHOTS / "01_aws_s3.png", 6.15, 1.48, 6.48, 4.65)
    c6r = s6.shapes.add_textbox(Inches(6.15), Inches(6.20), Inches(6.48), Inches(0.55))
    c6r.text_frame.word_wrap = True
    p6r = c6r.text_frame.paragraphs[0]
    p6r.alignment = PP_ALIGN.CENTER
    r = p6r.add_run()
    r.text = "Amazon S3 (retailrocket-cloud-npc): Isolated output/<run_id>/partials/ & summary.json (5.2 KB)"
    r.font.size = Pt(11.0)
    r.font.bold = True
    r.font.color.rgb = NAVY_MID

    # ==================== SLIDE 7: CLOUDWATCH & VERIFICATION ====================
    s7 = prs.slides.add_slide(blank)
    add_header(s7, "6. CloudWatch Telemetry & Accuracy Verification", "Low Initialization Latency, Small Memory Footprint & Exact Ground-Truth Match", 7)

    add_card(s7, 0.55, 1.35, 12.23, 3.85, CARD_BG, BORDER)
    add_picture_fit(s7, SHOTS / "03_aws_cloudwatch_logs.png", 0.7, 1.45, 11.93, 3.65)

    add_kpi_card(s7, 0.55, 5.4, 2.9, 1.45, "Inspected Init Duration", "80.81 ms", "Python 3.12 (minimal-dep zip)", ORANGE)
    add_kpi_card(s7, 3.65, 5.4, 2.9, 1.45, "Actual RAM Used", "114 MB", "Under 2048 MB allocation", BLUE)
    add_kpi_card(s7, 6.75, 5.4, 2.9, 1.45, "Full-Dataset Check", "Exact Match", "All verified aggregate metrics", TEAL)
    add_kpi_card(s7, 9.85, 5.4, 2.93, 1.45, "Benchmark Runs", "27 / 27 OK", "0 execution failures, 0 invalid rows", NAVY_MID)

    # ==================== SLIDE 8: PUBLIC WEB DASHBOARD (LIVE) ====================
    s8 = prs.slides.add_slide(blank)
    add_header(s8, "7. Live Public Serverless Web Application", f"Deployed on AWS Amplify: {LIVE_WEB_URL}", 8)

    add_card(s8, 0.55, 1.35, 8.25, 5.5, CARD_BG, BORDER)
    add_picture_fit(s8, SHOTS / "04_live_web_dashboard.png", 0.65, 1.42, 8.05, 5.36)

    add_card(s8, 9.0, 1.35, 3.78, 5.5, CARD_TINT, BLUE)
    t8 = s8.shapes.add_textbox(Inches(9.2), Inches(1.52), Inches(3.4), Inches(0.4))
    r = t8.text_frame.paragraphs[0].add_run()
    r.text = "Live Web Capabilities"
    r.font.size = Pt(16)
    r.font.bold = True
    r.font.color.rgb = NAVY_MID
    add_bullets(s8, 9.2, 2.02, 3.4, 4.7, [
        ("LIVE · AWS Status: ", "Auto-connects to API Gateway and loads all 28 AWS runs in Run History."),
        ("On-Demand Execution: ", "Shown after triggering a live 500k-row run (web-exp2_100k-c5) from the browser."),
        ("Full-Dataset Insights: ", "Switching to the 2.75M run shows UTC peak 16:00–22:00 & Top item #187946 (3,410 views)."),
        ("Offline Fallback: ", "Retains local JSON upload buttons for reliable offline demos."),
    ], font_size=12.2, space_after=9)

    # ==================== SLIDE 9: EXP 1 CONCURRENCY ====================
    s9 = prs.slides.add_slide(blank)
    add_header(s9, "8. Experiment 1: Parallelism, Speedup & Amdahl's Law", "Full 2.75M Events (28 Batches up to 100k, 512 MB RAM, Median of 3 Repeats)", 9)

    add_card(s9, 0.55, 1.35, 7.85, 5.5, CARD_BG, BORDER)
    add_picture_fit(s9, CHARTS / "exp1_concurrency.png", 0.65, 1.45, 7.65, 5.3)

    add_kpi_card(s9, 8.6, 1.35, 2.02, 1.35, "Median Speedup", "6.31×", "101.8 s → 16.1 s (C=10)", TEAL)
    add_kpi_card(s9, 10.75, 1.35, 2.03, 1.35, "Modeled Cost", "$0.0030", "Nearly flat C=1 → C=10", ORANGE)

    add_card(s9, 8.6, 2.88, 4.18, 3.97, CARD_BG, BORDER)
    add_bullets(s9, 8.78, 3.04, 3.85, 3.7, [
        ("Elastic Pay-Per-Use: ", "Increasing MaxConcurrency 1 → 10 reaches 170,974 ev/s at nearly constant modeled cost."),
        ("Amdahl's Law Model: ", "With P=1 Aggregator baseline s ≈ 5.2%, model predicts S(5) ≈ 4.13 (actual 3.93) and S(10) ≈ 6.80 (actual 6.31)."),
        ("Efficiency Decline: ", "78.6% (C=5) → 63.1% (C=10) due to ~5.1 s Aggregator (32% at C=10) & idealized batch grouping (ceil(28/10)=3)."),
        ("First-Run Tail: ", "r1 (17.61 s) exceeded r2/r3 (16.12 / 15.87 s), potentially reflecting cold-start overhead."),
    ], font_size=11.6, space_after=7)

    # ==================== SLIDE 10: EXP 2 BATCH SIZE ====================
    s10 = prs.slides.add_slide(blank)
    add_header(s10, "9. Experiment 2: Batch Granularity & Orchestration Overhead", "Fixed 500k-Row Slice (Concurrency = 5, 512 MB RAM, 10k vs 50k vs 100k Rows)", 10)

    add_card(s10, 0.55, 1.35, 7.85, 5.5, CARD_BG, BORDER)
    add_picture_fit(s10, CHARTS / "exp2_batch_size.png", 0.65, 1.45, 7.65, 5.3)

    add_kpi_card(s10, 8.6, 1.35, 2.02, 1.35, "10k vs 100k", "1.69×", "Slower (7.33 vs 4.33 s)", ORANGE)
    add_kpi_card(s10, 10.75, 1.35, 2.03, 1.35, "Modeled Cost", "~6.5×", "4.01 vs 0.61 mUSD/run", RED)

    add_card(s10, 8.6, 2.88, 4.18, 3.97, CARD_BG, BORDER)
    add_bullets(s10, 8.78, 3.04, 3.85, 3.7, [
        ("Over-Partitioning Penalty: ", "50 small batches (10k) are 1.69× slower and ~6.5× higher in modeled cost than 5 batches (100k)."),
        ("Transition Overhead: ", "Adopted transition model assigns ~8.1× more transitions to 50 batches vs. 5 batches (1 mUSD = $0.001)."),
        ("S3 Fan-In Bottleneck: ", "Aggregator takes 2,305 ms reading 50 partial JSONs vs. 806 ms for 5 JSONs."),
        ("Design Takeaway: ", "Coarse 100k-row batches delivered the best throughput (115,420 ev/s) on the 500k slice."),
    ], font_size=11.8, space_after=8)

    # ==================== SLIDE 11: EXP 3 MEMORY TUNING ====================
    s11 = prs.slides.add_slide(blank)
    add_header(s11, "10. Experiment 3: Lambda Memory & vCPU Tuning", "Full 2.75M Events (28 Batches, Concurrency = 5, Manual 512 / 1024 / 2048 MB)", 11)

    add_card(s11, 0.55, 1.35, 7.85, 5.5, CARD_BG, BORDER)
    add_picture_fit(s11, CHARTS / "exp3_memory_cost.png", 0.65, 1.45, 7.65, 5.3)

    add_kpi_card(s11, 8.6, 1.35, 2.02, 1.35, "512 → 1024 MB", "1.98×", "Nearly identical cost", TEAL)
    add_kpi_card(s11, 10.75, 1.35, 2.03, 1.35, "Median @ 2048", "238.9k", "ev/s (peak 243.6k in r2)", BLUE)

    add_card(s11, 8.6, 2.88, 4.18, 3.97, CARD_BG, BORDER)
    add_bullets(s11, 8.78, 3.04, 3.85, 3.7, [
        ("Memory-Proportional vCPU: ", "Workers used only 114 MB RAM even at 2048 MB — speedup is consistent with AWS proportional vCPU allocation."),
        ("Cost–Latency Sweet Spot: ", "1024 MB cuts workflow latency 38% (25.04 s → 15.48 s) at nearly identical modeled cost (2.97 vs 2.98 mUSD)."),
        ("Lowest Tested Latency: ", "2048 MB reaches 11.54 s median workflow (238,913 ev/s median; 243,644 ev/s peak in r2) for +3.7% cost."),
        ("Diminishing Returns: ", "Single-threaded Python approaches 1 full vCPU while fixed S3 I/O stays constant."),
    ], font_size=11.6, space_after=7)

    # ==================== SLIDE 12: COST GOVERNANCE & RECOMMENDED CONFIGS ====================
    s12 = prs.slides.add_slide(blank)
    add_header(s12, "11. Cost Governance & Recommended Configurations", "Transparent Model-Based Cost Estimates Across 27 Live Runs (54.11M Cumulative Rows)", 12)

    add_kpi_card(s12, 0.55, 1.35, 3.9, 1.48, "27-Run Modeled Cost", "$0.0715 USD", "Potentially covered by Free Tier", TEAL)
    add_kpi_card(s12, 4.72, 1.35, 3.9, 1.48, "Governance & Guardrails", "$5 Alert + Throttle", "Budget notification • 5 req/s • Passcode", ORANGE)
    add_kpi_card(s12, 8.88, 1.35, 3.9, 1.48, "Lowest Tested Latency", "11.54 s (2048 MB, C=5)", "Candidate next: 1024/2048 MB + C=10", BLUE)

    add_simple_table(
        s12, 0.55, 3.08, 12.23, 2.38,
        ["Experiment", "Worst Tested", "Best Tested", "Measured Outcome"],
        [
            ["Exp 1: Parallelism", "Concurrency = 1 (101.77 s)", "Concurrency = 10 (16.12 s)", "6.31× median speedup at nearly flat modeled cost"],
            ["Exp 2: Batch Size", "10k rows / 50 batches", "100k rows / 5 batches", "1.69× faster & ~6.5× lower modeled cost (500k slice)"],
            ["Exp 3: Worker RAM", "512 MB (25.04 s WF)", "1024 MB (balance) / 2048 MB (fast)", "38% faster @ 1024 MB (~same cost); 11.54 s @ 2048 MB"],
        ],
        font_size=12.0,
    )

    add_card(s12, 0.55, 5.72, 12.23, 1.18, CARD_TINT, BLUE)
    add_bullets(s12, 0.75, 5.84, 11.85, 1.0, [
        ("Cost Model Scope: ", "Estimates use ap-southeast-1 x86_64 Lambda/SFN rates, handler duration, and heuristic 4 + 3N transitions (excluding S3) — comparative estimates, not actual AWS billing."),
        ("Teardown Plan: ", "Post-submission cleanup deletes Amplify app, API Gateway, 3 Lambdas, Step Functions, and S3 bucket."),
    ], font_size=11.5, space_after=4)

    # ==================== SLIDE 13: LIVE WEB DEMO WALKTHROUGH ====================
    s13 = prs.slides.add_slide(blank)
    add_header(s13, "12. Live Web & AWS Demo Walkthrough", f"End-to-End Interactive Demo on {LIVE_WEB_URL} (~2 Minutes)", 13)

    demo_steps = [
        ("Step 1", "Open Public Amplify Web App", f"Visit {LIVE_WEB_URL} — green 'LIVE · AWS (ap-southeast-1)' pill confirms API Gateway connection and loads all 28 AWS runs from private S3."),
        ("Step 2", "Trigger Live Step Functions Run", "Select '500k Slice (5 batches × 100k)' + Concurrency = 5, enter RUN_PASSCODE, and click 'Run on AWS' — watch status poll RUNNING → SUCCEEDED (~4–5 s)."),
        ("Step 3", "Verify on AWS Console", "Show Step Functions Graph View turning green, S3 output/<run_id>/summary.json, and CloudWatch Logs (Init Duration & Max Memory Used)."),
        ("Step 4", "Inspect Full 2.75M Analytics", "Switch Run History dropdown to memory-b100000-c5-m2048-r3 to explore full 2,756,101-event charts and 27-run benchmark table."),
    ]
    y = 1.42
    for num, title, desc in demo_steps:
        add_card(s13, 0.75, y, 11.8, 1.20, CARD_BG, BORDER)
        pill = s13.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.95), Inches(y + 0.28), Inches(1.35), Inches(0.62))
        pill.fill.solid()
        pill.fill.fore_color.rgb = TEAL if num in ("Step 1", "Step 2") else BLUE
        pill.line.fill.background()
        pp = pill.text_frame.paragraphs[0]
        pp.alignment = PP_ALIGN.CENTER
        pr = pp.add_run()
        pr.text = num
        pr.font.size = Pt(14)
        pr.font.bold = True
        pr.font.color.rgb = WHITE

        tb = s13.shapes.add_textbox(Inches(2.55), Inches(y + 0.14), Inches(9.75), Inches(0.95))
        tf = tb.text_frame
        tf.word_wrap = True
        r1 = tf.paragraphs[0].add_run()
        r1.text = title
        r1.font.size = Pt(15.5)
        r1.font.bold = True
        r1.font.color.rgb = NAVY_MID
        p2 = tf.add_paragraph()
        p2.space_before = Pt(3)
        r2 = p2.add_run()
        r2.text = desc
        r2.font.size = Pt(12.2)
        r2.font.color.rgb = TEXT_DARK
        y += 1.38

    # ==================== SLIDE 14: LIMITATIONS, CONCLUSION & Q&A ====================
    s14 = prs.slides.add_slide(blank)
    add_header(s14, "13. Limitations, Future Work & Conclusion", "Summary of Contributions — Group Cloud_NPC", 14)

    add_card(s14, 0.55, 1.35, 6.05, 3.92, CARD_BG, BORDER)
    t14l = s14.shapes.add_textbox(Inches(0.78), Inches(1.50), Inches(5.6), Inches(0.4))
    r = t14l.text_frame.paragraphs[0].add_run()
    r.text = "Limitations & Future Work"
    r.font.size = Pt(16.5)
    r.font.bold = True
    r.font.color.rgb = NAVY_MID
    add_bullets(s14, 0.78, 1.98, 5.6, 3.15, [
        ("Aggregator Fan-In: ", "Parallel S3 GETs (ThreadPoolExecutor) + 1024 MB RAM is a key candidate to reduce the ~2.04 s sequential I/O share."),
        ("Large-Scale Orchestration: ", "Step Functions Distributed Map overcomes Inline Map payload, concurrency, and history limits."),
        ("Cross-Batch Analytics: ", "HyperLogLog for approximate distinct visitors; visitor-keyed partitioning / Athena for exact counts & ordered funnels."),
        ("Methodology Limits: ", "3 repeats/group, single dataset, OFAT design, model-based cost estimates, no injected fault-recovery benchmarks."),
    ], font_size=11.6, space_after=7)

    add_card(s14, 6.80, 1.35, 5.98, 3.92, CARD_TINT, BLUE)
    t14r = s14.shapes.add_textbox(Inches(7.02), Inches(1.50), Inches(5.55), Inches(0.4))
    r = t14r.text_frame.paragraphs[0].add_run()
    r.text = "Key Takeaways"
    r.font.size = Pt(16.5)
    r.font.bold = True
    r.font.color.rgb = NAVY_MID
    add_bullets(s14, 7.02, 1.98, 5.55, 3.15, [
        ("Verified Pipeline: ", "Exact agreement on all verified full-dataset aggregate metrics; 27/27 AWS runs succeeded with 0 invalid rows."),
        ("Serverless Elasticity: ", "6.31× median speedup (101.8 s → 16.1 s) at nearly constant modeled cost (~$0.0030/run)."),
        ("Tuning Insights: ", "100k batches avoid 6.5× modeled cost overhead; 1024–2048 MB reaches 238.9k ev/s median (243.6k peak)."),
        ("Full-Stack Serverless Web: ", "Public Amplify + API Gateway app enables live remote execution while keeping S3 private."),
    ], font_size=11.8, space_after=7)

    ty = s14.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.55), Inches(5.48), Inches(12.23), Inches(1.42))
    ty.fill.solid()
    ty.fill.fore_color.rgb = NAVY
    ty.line.fill.background()
    tytf = ty.text_frame
    p1 = tytf.paragraphs[0]
    p1.alignment = PP_ALIGN.CENTER
    p1.space_before = Pt(10)
    r1 = p1.add_run()
    r1.text = "Thank You for Listening!  —  Questions & Live Demo"
    r1.font.size = Pt(21.5)
    r1.font.bold = True
    r1.font.color.rgb = WHITE

    p2 = tytf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    p2.space_before = Pt(5)
    r2 = p2.add_run()
    r2.text = f"Live Web App: {LIVE_WEB_URL}   •   Group Cloud_NPC (CSE – HCMUT)"
    r2.font.size = Pt(13)
    r2.font.color.rgb = ORANGE

    out_path = SLIDES_DIR / "Cloud_NPC_MiniProject_Slides.pptx"
    prs.save(str(out_path))
    return out_path


if __name__ == "__main__":
    p = build_deck()
    print(f"[OK] Generated PowerPoint ({TOTAL_SLIDES} slides): {p} ({p.stat().st_size:,} bytes)")
