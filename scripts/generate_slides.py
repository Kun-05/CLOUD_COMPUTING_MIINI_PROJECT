"""
Generate the 13-slide widescreen (16:9) PowerPoint deck for Group Cloud_NPC:
"Serverless E-Commerce Clickstream Analytics & Parallel Processing Using AWS Lambda"

Embeds all 8 real verified AWS screenshots and 300-DPI benchmark charts plus HCMUT logo.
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
LOGO = ROOT / "report_overleaf" / "graphics" / "hcmut.png"

# Palette
NAVY = RGBColor(0x0F, 0x17, 0x2A)       # Deep navy (title slide / header bar)
NAVY_MID = RGBColor(0x1B, 0x36, 0x5D)   # HCMUT navy
BLUE = RGBColor(0x02, 0x84, 0xC7)       # Accent blue
ORANGE = RGBColor(0xF5, 0x9E, 0x0B)     # AWS amber/orange
GREEN = RGBColor(0x10, 0xB9, 0x81)      # Success green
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
    # Top navy bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(1.05))
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()

    # Orange accent strip
    strip = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(1.05), Inches(13.333), Inches(0.05))
    strip.fill.solid()
    strip.fill.fore_color.rgb = ORANGE
    strip.line.fill.background()

    # Title
    tb = slide.shapes.add_textbox(Inches(0.55), Inches(0.12), Inches(11.4), Inches(0.55))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title
    r.font.name = "Calibri"
    r.font.size = Pt(24)
    r.font.bold = True
    r.font.color.rgb = WHITE

    # Subtitle
    sb = slide.shapes.add_textbox(Inches(0.55), Inches(0.64), Inches(11.4), Inches(0.32))
    stf = sb.text_frame
    stf.margin_left = stf.margin_top = stf.margin_right = stf.margin_bottom = 0
    sp = stf.paragraphs[0]
    sr = sp.add_run()
    sr.text = subtitle
    sr.font.name = "Calibri"
    sr.font.size = Pt(12.5)
    sr.font.color.rgb = SOFT_LIGHT

    # Footer
    ft = slide.shapes.add_textbox(Inches(0.55), Inches(7.12), Inches(10.5), Inches(0.28))
    ftf = ft.text_frame
    fp = ftf.paragraphs[0]
    fr = fp.add_run()
    fr.text = "Cloud Computing Mini-Project (HK1 2026–2027)  •  Group Cloud_NPC  •  CSE – HCMUT"
    fr.font.name = "Calibri"
    fr.font.size = Pt(10)
    fr.font.color.rgb = TEXT_MUTED

    pg = slide.shapes.add_textbox(Inches(11.8), Inches(7.12), Inches(1.0), Inches(0.28))
    pgp = pg.text_frame.paragraphs[0]
    pgp.alignment = PP_ALIGN.RIGHT
    pgr = pgp.add_run()
    pgr.text = f"{page_num} / 13"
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
    # Top accent bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left + 0.02), Inches(top), Inches(width - 0.04), Inches(0.07))
    bar.fill.solid()
    bar.fill.fore_color.rgb = accent
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(left + 0.16), Inches(top + 0.14), Inches(width - 0.32), Inches(height - 0.2))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0

    p1 = tf.paragraphs[0]
    r1 = p1.add_run()
    r1.text = label.upper()
    r1.font.name = "Calibri"
    r1.font.size = Pt(10)
    r1.font.bold = True
    r1.font.color.rgb = TEXT_MUTED

    p2 = tf.add_paragraph()
    p2.space_before = Pt(3)
    r2 = p2.add_run()
    r2.text = value
    r2.font.name = "Calibri"
    r2.font.size = Pt(22)
    r2.font.bold = True
    r2.font.color.rgb = accent

    p3 = tf.add_paragraph()
    p3.space_before = Pt(2)
    r3 = p3.add_run()
    r3.text = sub
    r3.font.name = "Calibri"
    r3.font.size = Pt(10.5)
    r3.font.color.rgb = TEXT_DARK


def add_bullets(slide, left, top, width, height, items: list[tuple[str, str]], font_size=13.5, space_after=7):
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
    """Fit an image cleanly inside a bounding box preserving aspect ratio."""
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


def add_simple_table(slide, left, top, width, height, headers, rows, font_size=11.5):
    tbl_shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    tbl = tbl_shape.table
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
            p.alignment = PP_ALIGN.LEFT if c_idx == 0 else PP_ALIGN.CENTER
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

    # Decorative accent bar on left
    accent = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.22), Inches(7.5))
    accent.fill.solid()
    accent.fill.fore_color.rgb = ORANGE
    accent.line.fill.background()

    if LOGO.exists():
        add_picture_fit(s1, LOGO, 11.1, 0.55, 1.55, 1.55)

    # University label
    tb_u = s1.shapes.add_textbox(Inches(0.85), Inches(0.65), Inches(9.8), Inches(0.75))
    tf_u = tb_u.text_frame
    p = tf_u.paragraphs[0]
    r = p.add_run()
    r.text = "HO CHI MINH CITY UNIVERSITY OF TECHNOLOGY (HCMUT – VNU-HCM)\nFaculty of Computer Science and Engineering  •  HPC Lab"
    r.font.name = "Calibri"
    r.font.size = Pt(13)
    r.font.color.rgb = SOFT_LIGHT

    # Badge
    badge = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.85), Inches(1.8), Inches(3.9), Inches(0.45))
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

    # Main Title
    tb_t = s1.shapes.add_textbox(Inches(0.85), Inches(2.45), Inches(11.4), Inches(1.8))
    tf_t = tb_t.text_frame
    tf_t.word_wrap = True
    pt = tf_t.paragraphs[0]
    rt = pt.add_run()
    rt.text = "Serverless E-Commerce Clickstream Analytics\nand Parallel Processing Using AWS Lambda"
    rt.font.name = "Calibri"
    rt.font.size = Pt(36)
    rt.font.bold = True
    rt.font.color.rgb = WHITE

    # Subtitle
    tb_s = s1.shapes.add_textbox(Inches(0.85), Inches(4.35), Inches(11.0), Inches(0.7))
    tf_s = tb_s.text_frame
    tf_s.word_wrap = True
    ps = tf_s.paragraphs[0]
    rs = ps.add_run()
    rs.text = "Empirical Evaluation on Retailrocket Dataset (2.75M Events) • AWS S3, Step Functions Map, Lambda & CloudWatch"
    rs.font.name = "Calibri"
    rs.font.size = Pt(16)
    rs.font.color.rgb = ORANGE

    # Metadata Footer Card
    meta = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.85), Inches(5.45), Inches(11.6), Inches(1.4))
    meta.fill.solid()
    meta.fill.fore_color.rgb = RGBColor(0x1E, 0x29, 0x3B)
    meta.line.color.rgb = RGBColor(0x33, 0x41, 0x55)
    mtf = meta.text_frame
    mtf.word_wrap = True
    mtf.margin_left = Inches(0.3)
    mtf.margin_top = Inches(0.2)
    mp1 = mtf.paragraphs[0]
    mr1 = mp1.add_run()
    mr1.text = "Group Cloud_NPC:   Nguyen Tan Hung (2352439)   |   Phan Tran Quoc Tuan (2353273)"
    mr1.font.name = "Calibri"
    mr1.font.size = Pt(15)
    mr1.font.bold = True
    mr1.font.color.rgb = WHITE
    mp2 = mtf.add_paragraph()
    mp2.space_before = Pt(8)
    mr2 = mp2.add_run()
    mr2.text = "Instructor: Assoc. Prof. Thoai Nam   •   Region: AWS ap-southeast-1 (Singapore)   •   December 2026"
    mr2.font.name = "Calibri"
    mr2.font.size = Pt(13)
    mr2.font.color.rgb = SOFT_LIGHT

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
        ("Sequential Bottleneck: ", "Processing millions of clickstream events on a single process is slow and cannot scale elastically."),
        ("Idle Server Waste: ", "Periodic batch analytics wastes money on permanently provisioned EC2 instances."),
        ("Serverless Promise: ", "AWS Lambda + Step Functions offer automatic parallel scaling, zero server ops, and millisecond pay-per-use billing."),
        ("Engineering Reality: ", "Must evaluate real-world Cold Starts, state-transition fees, Amdahl's Law bottlenecks, and vCPU-to-RAM scaling."),
    ], font_size=14, space_after=12)

    add_card(s2, 6.8, 1.35, 5.98, 3.65, CARD_TINT, BLUE)
    t2r = s2.shapes.add_textbox(Inches(7.05), Inches(1.55), Inches(5.5), Inches(0.45))
    r = t2r.text_frame.paragraphs[0].add_run()
    r.text = "Three Empirical Research Questions"
    r.font.size = Pt(18)
    r.font.bold = True
    r.font.color.rgb = NAVY_MID
    add_bullets(s2, 7.05, 2.12, 5.5, 2.7, [
        ("RQ1 (Parallelism): ", "How do runtime, speedup, efficiency, and cost scale across Concurrency = 1, 5, and 10?"),
        ("RQ2 (Batch Size): ", "How does splitting into 10k / 50k / 100k rows affect orchestration overhead and cost?"),
        ("RQ3 (Memory Tuning): ", "How does 512 / 1024 / 2048 MB RAM impact latency, real memory usage, and cost?"),
    ], font_size=13.5, space_after=10)

    add_card(s2, 6.8, 5.2, 5.98, 1.7, CARD_BG, BORDER)
    add_bullets(s2, 7.05, 5.38, 5.5, 1.4, [
        ("In Scope: ", "Retailrocket events.csv (2.75M rows), AWS S3 + Step Functions + Lambda, 100% accuracy check, 27 live AWS runs."),
        ("Non-Goals: ", "No user auth, no Kafka streaming, no recommender ML or cross-table item_properties joins."),
    ], font_size=12.5, space_after=6)

    # ==================== SLIDE 3: DATASET & BATCH DESIGN ====================
    s3 = prs.slides.add_slide(blank)
    add_header(s3, "2. Dataset Characterization & Batch Partitioning", "Retailrocket E-Commerce Clickstream (Kaggle events.csv — 94.2 MB)", 3)

    add_kpi_card(s3, 0.55, 1.35, 2.9, 1.4, "Total Valid Events", "2,756,101", "0 malformed rows • 139 days", BLUE)
    add_kpi_card(s3, 3.65, 1.35, 2.9, 1.4, "Product Views", "2,664,312", "96.67% of all events", NAVY_MID)
    add_kpi_card(s3, 6.75, 1.35, 2.9, 1.4, "Add to Cart", "69,332", "2.52% of all events", ORANGE)
    add_kpi_card(s3, 9.85, 1.35, 2.93, 1.4, "Transactions", "22,457", "0.84% Tx/View event ratio", GREEN)

    t3 = s3.shapes.add_textbox(Inches(0.55), Inches(3.0), Inches(12.2), Inches(0.4))
    r = t3.text_frame.paragraphs[0].add_run()
    r.text = "Four Controlled S3 Batch Sets (93 CSV Objects Total) + Local Ground Truth"
    r.font.size = Pt(16)
    r.font.bold = True
    r.font.color.rgb = NAVY_MID

    add_simple_table(
        s3, 0.55, 3.5, 12.23, 2.3,
        ["S3 Prefix", "Rows", "Batch Size", "Batches", "Experimental Purpose"],
        [
            ["input/full_100k/", "2,756,101 (Full)", "100,000", "28", "Exp 1 (Concurrency) & Exp 3 (Memory Tuning)"],
            ["input/exp2_10k/", "500,000 (Slice)", "10,000", "50", "Exp 2 (Fine-grained batch overhead)"],
            ["input/exp2_50k/", "500,000 (Slice)", "50,000", "10", "Exp 2 (Medium batch balance)"],
            ["input/exp2_100k/", "500,000 (Slice)", "100,000", "5", "Exp 2 (Coarse-grained batch)"],
        ],
        font_size=12.5,
    )

    add_card(s3, 0.55, 6.0, 12.23, 0.9, CARD_TINT, BLUE)
    add_bullets(s3, 0.75, 6.14, 11.8, 0.7, [
        ("Why only events.csv? ", "Independent event rows fit embarrassingly parallel Map-Reduce cleanly; prepare_batches.py streams rows and emits _ground_truth.json for 100% accuracy verification."),
    ], font_size=12.5, space_after=0)

    # ==================== SLIDE 4: SERVERLESS ARCHITECTURE ====================
    s4 = prs.slides.add_slide(blank)
    add_header(s4, "3. Serverless Map-Reduce Architecture on AWS", "Region ap-southeast-1 (Singapore) • Zero Always-On Servers • Least-Privilege IAM", 4)

    # Visual pipeline boxes
    steps = [
        ("1. Local Split", "prepare_batches.py\nClean & split CSV\n+ Ground Truth", NAVY_MID),
        ("2. Amazon S3", "Private Bucket\ninput/ (93 CSVs)\noutput/<run_id>/", BLUE),
        ("3. Step Functions", "Map State\nMaxConcurrencyPath\n(1 / 5 / 10) + Retry", ORANGE),
        ("4. Lambda Workers", "Parallel Python 3.12\nRead 1 CSV batch\nWrite partial JSON", GREEN),
        ("5. Aggregator", "Lambda Reduce\nMerge partials ->\nsummary.json", NAVY_MID),
        ("6. Dashboard", "Static HTML5 +\nChart.js Viewer\n(Zero Backend)", BLUE),
    ]
    x = 0.45
    for idx, (st_title, st_body, col) in enumerate(steps):
        box = s4.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(1.65), Inches(1.92), Inches(1.85))
        box.fill.solid()
        box.fill.fore_color.rgb = col
        box.line.fill.background()
        tf = box.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = Inches(0.1)
        p1 = tf.paragraphs[0]
        p1.alignment = PP_ALIGN.CENTER
        r1 = p1.add_run()
        r1.text = st_title
        r1.font.size = Pt(13.5)
        r1.font.bold = True
        r1.font.color.rgb = WHITE
        p2 = tf.add_paragraph()
        p2.alignment = PP_ALIGN.CENTER
        p2.space_before = Pt(8)
        r2 = p2.add_run()
        r2.text = st_body
        r2.font.size = Pt(11)
        r2.font.color.rgb = WHITE
        if idx < len(steps) - 1:
            arr = s4.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + 1.95), Inches(2.4), Inches(0.17), Inches(0.32))
            arr.fill.solid()
            arr.fill.fore_color.rgb = TEXT_MUTED
            arr.line.fill.background()
        x += 2.13

    # Bottom 3 engineering cards
    add_card(s4, 0.55, 3.9, 3.9, 2.9, CARD_BG, BORDER)
    add_bullets(s4, 0.75, 4.1, 3.5, 2.5, [
        ("Zero-Dependency Lambda: ", "Pure Python 3.12 stdlib + built-in boto3 (<4 KB zip). No pandas/numpy bloat."),
        ("Payload Safety: ", "Workers write partials to S3 and return tiny metadata to stay well under Step Functions' 256 KB limit."),
    ], font_size=12.5, space_after=10)

    add_card(s4, 4.72, 3.9, 3.9, 2.9, CARD_BG, BORDER)
    add_bullets(s4, 4.92, 4.1, 3.5, 2.5, [
        ("Reproducible IaC: ", "Both AWS SAM template.yaml and one-command deploy_to_aws.py (boto3)."),
        ("Run Isolation: ", "Timestamped run_id isolates every run under output/<run_id>/ — safe to re-run without overwriting."),
    ], font_size=12.5, space_after=10)

    add_card(s4, 8.88, 3.9, 3.9, 2.9, CARD_BG, BORDER)
    add_bullets(s4, 9.08, 4.1, 3.5, 2.5, [
        ("Security (IAM): ", "Private S3 (Public Access Blocked) + 2 separate least-privilege IAM roles."),
        ("Observability: ", "CloudWatch logs capture Duration, Billed Duration, Init Duration (Cold Start), and Max Memory Used."),
    ], font_size=12.5, space_after=10)

    # ==================== SLIDE 5: AWS INFRASTRUCTURE EVIDENCE ====================
    s5 = prs.slides.add_slide(blank)
    add_header(s5, "4. Live AWS Deployment Evidence", "Real Execution on AWS Step Functions & Amazon S3 (ap-southeast-1)", 5)

    add_card(s5, 0.55, 1.35, 5.2, 5.5, CARD_BG, BORDER)
    add_picture_fit(s5, SHOTS / "02_aws_step_functions.png", 0.7, 1.5, 4.9, 4.7)
    c5l = s5.shapes.add_textbox(Inches(0.7), Inches(6.28), Inches(4.9), Inches(0.5))
    r = c5l.text_frame.paragraphs[0].add_run()
    r.text = "AWS Step Functions Graph View: 28 batches (Iteration #27) → AggregateResults Succeeded"
    r.font.size = Pt(11.5)
    r.font.bold = True
    r.font.color.rgb = NAVY_MID

    add_card(s5, 6.0, 1.35, 6.78, 5.5, CARD_BG, BORDER)
    add_picture_fit(s5, SHOTS / "01_aws_s3.png", 6.15, 1.5, 6.48, 4.7)
    c5r = s5.shapes.add_textbox(Inches(6.15), Inches(6.28), Inches(6.48), Inches(0.5))
    r = c5r.text_frame.paragraphs[0].add_run()
    r.text = "Amazon S3 (retailrocket-cloud-npc): Isolated output/<run_id>/partials/ & summary.json (5.2 KB)"
    r.font.size = Pt(11.5)
    r.font.bold = True
    r.font.color.rgb = NAVY_MID

    # ==================== SLIDE 6: CLOUDWATCH & VERIFICATION ====================
    s6 = prs.slides.add_slide(blank)
    add_header(s6, "5. CloudWatch Telemetry & 100% Accuracy Verification", "Direct Proof of Cold Start, Low Memory Footprint & Exact Ground-Truth Match", 6)

    add_card(s6, 0.55, 1.35, 12.23, 3.85, CARD_BG, BORDER)
    add_picture_fit(s6, SHOTS / "03_aws_cloudwatch_logs.png", 0.7, 1.45, 11.93, 3.65)

    add_kpi_card(s6, 0.55, 5.4, 2.9, 1.45, "Cold Start (Init)", "80.81 ms", "Zero-dependency Python 3.12", ORANGE)
    add_kpi_card(s6, 3.65, 5.4, 2.9, 1.45, "Actual RAM Used", "114–117 MB", "Even at 2048 MB allocation", BLUE)
    add_kpi_card(s6, 6.75, 5.4, 2.9, 1.45, "Accuracy Check", "100% Match", "AWS vs Local Ground Truth", GREEN)
    add_kpi_card(s6, 9.85, 5.4, 2.93, 1.45, "Reliability", "27 / 27 OK", "0 failed runs, 0 dropped rows", NAVY_MID)

    # ==================== SLIDE 7: INTERACTIVE DASHBOARD ====================
    s7 = prs.slides.add_slide(blank)
    add_header(s7, "6. Interactive Clickstream Analytics Dashboard", "Loaded with Live AWS Output (run_id: memory-b100000-c5-m2048-r3-20261209T131703)", 7)

    add_card(s7, 0.55, 1.35, 8.2, 5.5, CARD_BG, BORDER)
    add_picture_fit(s7, SHOTS / "summary.png", 0.68, 1.45, 7.94, 5.3)

    add_card(s7, 8.95, 1.35, 3.83, 5.5, CARD_TINT, BLUE)
    t7 = s7.shapes.add_textbox(Inches(9.15), Inches(1.55), Inches(3.4), Inches(0.4))
    r = t7.text_frame.paragraphs[0].add_run()
    r.text = "Key Analytical Findings"
    r.font.size = Pt(16)
    r.font.bold = True
    r.font.color.rgb = NAVY_MID
    add_bullets(s7, 9.15, 2.08, 3.45, 4.6, [
        ("Live AWS Telemetry: ", "28 batches processed; Avg Worker = 895.4 ms; Aggregator = 4,862.16 ms."),
        ("Diurnal Pattern: ", "Clear UTC activity peak between 16:00 and 22:00 (~180k events/hour)."),
        ("Top Viewed Item: ", "#187946 leads with 3,410 views, followed by #461686 (2,539)."),
        ("Zero-Backend UI: ", "Single static HTML5 + Chart.js file works online or offline for reliable demos."),
    ], font_size=12.8, space_after=10)

    # ==================== SLIDE 8: EXP 1 CONCURRENCY ====================
    s8 = prs.slides.add_slide(blank)
    add_header(s8, "7. Experiment 1: Parallelism, Speedup & Amdahl's Law", "Full 2.75M Events (28 Batches × 100k, 512 MB RAM, Median of 3 Repeats)", 8)

    add_card(s8, 0.55, 1.35, 7.6, 5.5, CARD_BG, BORDER)
    add_picture_fit(s8, CHARTS / "exp1_concurrency.png", 0.68, 1.45, 7.34, 5.3)

    add_kpi_card(s8, 8.35, 1.35, 2.15, 1.35, "Speedup (c=10)", "6.31×", "101.8 s → 16.1 s", GREEN)
    add_kpi_card(s8, 10.63, 1.35, 2.15, 1.35, "Est. Cost", "$0.0030", "Flat from c=1 to c=10", ORANGE)

    add_card(s8, 8.35, 2.9, 4.43, 3.95, CARD_BG, BORDER)
    add_bullets(s8, 8.55, 3.08, 4.05, 3.6, [
        ("Elastic Pay-Per-Use: ", "6.31× faster (170,974 ev/s) with virtually zero extra cost."),
        ("Amdahl's Law Ceiling: ", "Efficiency drops 78.6% (c=5) → 63.1% (c=10) because the sequential Aggregator takes ~5.1 s (32% of runtime at c=10)."),
        ("Wave Quantization: ", "28 batches / 10 workers = ceil(28/10) = 3 waves."),
        ("Cold Start Tail: ", "r1 max worker = 4.93 s vs warm r2/r3 = 3.39 s (+1.5 s tail)."),
    ], font_size=12.3, space_after=8)

    # ==================== SLIDE 9: EXP 2 BATCH SIZE ====================
    s9 = prs.slides.add_slide(blank)
    add_header(s9, "8. Experiment 2: Batch Granularity & Orchestration Overhead", "Fixed 500k-Row Slice (Concurrency = 5, 512 MB RAM, 10k vs 50k vs 100k)", 9)

    add_card(s9, 0.55, 1.35, 7.6, 5.5, CARD_BG, BORDER)
    add_picture_fit(s9, CHARTS / "exp2_batch_size.png", 0.68, 1.45, 7.34, 5.3)

    add_kpi_card(s9, 8.35, 1.35, 2.15, 1.35, "10k vs 100k", "1.69×", "Slower (7.33 vs 4.33 s)", ORANGE)
    add_kpi_card(s9, 10.63, 1.35, 2.15, 1.35, "Cost Penalty", "6.5×", "$0.00401 vs $0.00061", RGBColor(0xDC, 0x26, 0x26))

    add_card(s9, 8.35, 2.9, 4.43, 3.95, CARD_BG, BORDER)
    add_bullets(s9, 8.55, 3.08, 4.05, 3.6, [
        ("State Transition Fees: ", "50 tiny batches (10k) trigger ~8× more Step Functions transitions ($0.000025 each) than 5 batches (100k)."),
        ("S3 Fan-In Overhead: ", "Aggregator takes 2,305 ms reading 50 JSONs vs only 806 ms for 5 JSONs."),
        ("Cloud Design Rule: ", "For lightweight CSV analytics, coarse batches (50k–100k rows) maximize throughput (115k ev/s) and minimize cost."),
    ], font_size=12.5, space_after=10)

    # ==================== SLIDE 10: EXP 3 MEMORY TUNING ====================
    s10 = prs.slides.add_slide(blank)
    add_header(s10, "9. Experiment 3: AWS Lambda Memory & vCPU Power Tuning", "Full 2.75M Events (28 Batches × 100k, Concurrency = 5, 512 / 1024 / 2048 MB)", 10)

    add_card(s10, 0.55, 1.35, 7.6, 5.5, CARD_BG, BORDER)
    add_picture_fit(s10, CHARTS / "exp3_memory_cost.png", 0.68, 1.45, 7.34, 5.3)

    add_kpi_card(s10, 8.35, 1.35, 2.15, 1.35, "512 → 1024 MB", "1.98×", "Same cost ($0.00298)", GREEN)
    add_kpi_card(s10, 10.63, 1.35, 2.15, 1.35, "Peak @ 2048 MB", "238.9k", "ev/s (11.54 s, +3.7% $)", BLUE)

    add_card(s10, 8.35, 2.9, 4.43, 3.95, CARD_BG, BORDER)
    add_bullets(s10, 8.55, 3.08, 4.05, 3.6, [
        ("Linear vCPU Scaling: ", "CloudWatch proved workers only use 114–117 MB RAM — speedup comes from AWS scaling vCPU linearly with allocated RAM."),
        ("Sweet Spot (1024 MB): ", "Cuts workflow time by 38% (25.04 s → 15.48 s) for essentially $0 extra cost."),
        ("Diminishing Returns: ", "Above ~1,769 MB (>1 vCPU), single-threaded Python and fixed S3 I/O (~56 ms) limit further linear gains."),
    ], font_size=12.3, space_after=9)

    # ==================== SLIDE 11: COST & OPTIMAL CONFIG ====================
    s11 = prs.slides.add_slide(blank)
    add_header(s11, "10. Cost Governance & Optimal Production Configuration", "27 Live Runs (>54M Cumulative Events) Executed Within AWS Free Tier", 11)

    add_kpi_card(s11, 0.55, 1.4, 3.9, 1.5, "Total 27-Run On-Demand Cost", "< $0.08 USD", "$0.00 under AWS Free Tier", GREEN)
    add_kpi_card(s11, 4.72, 1.4, 3.9, 1.5, "Budget Guardrail", "$5 / month", "AWS Budgets Alert configured", ORANGE)
    add_kpi_card(s11, 8.88, 1.4, 3.9, 1.5, "Recommended Config", "100k • 1024 MB • c=10", "~10–12 s total • ~$0.003/run", BLUE)

    add_simple_table(
        s11, 0.55, 3.25, 12.23, 2.45,
        ["Design Dimension", "Worst Tested", "Optimal Choice", "Measured Impact"],
        [
            ["Parallelism (Exp 1)", "Concurrency = 1 (101.8 s)", "Concurrency = 10 (16.1 s)", "6.31× speedup at identical cost (~$0.0030)"],
            ["Batch Size (Exp 2)", "10,000 rows / 50 batches", "100,000 rows / 5 batches", "1.69× faster and 6.5× cheaper ($0.00061)"],
            ["Worker RAM (Exp 3)", "512 MB (3,109 ms/worker)", "1024 MB (1,569 ms/worker)", "38% faster workflow at identical cost ($0.00298)"],
        ],
        font_size=12.5,
    )

    add_card(s11, 0.55, 5.95, 12.23, 0.9, CARD_TINT, BLUE)
    add_bullets(s11, 0.75, 6.1, 11.8, 0.7, [
        ("Post-Demo Cleanup Plan: ", "Empty & delete S3 bucket, delete Step Functions State Machine & Lambda functions, and deactivate temporary IAM Access Keys after grading."),
    ], font_size=12.5, space_after=0)

    # ==================== SLIDE 12: LIVE DEMO FLOW ====================
    s12 = prs.slides.add_slide(blank)
    add_header(s12, "11. Live AWS Demo Walkthrough", "End-to-End Verification on Live Cloud Infrastructure (~2 Minutes)", 12)

    demo_steps = [
        ("Step 1", "Amazon S3 Input Batches", "Show private bucket retailrocket-cloud-npc containing 93 cleaned CSV batches across input/full_100k and exp2_*."),
        ("Step 2", "Trigger Step Functions Map", "Execute retailrocket-parallel-workflow live with MaxConcurrency = 5 or 10 and watch Graph View turn green."),
        ("Step 3", "Inspect CloudWatch Logs", "Open /aws/lambda/retailrocket-clickstream-worker to show INIT_START, Init Duration, and Max Memory Used (~114 MB)."),
        ("Step 4", "Visualize on Dashboard", "Load live summary.json & benchmark_results.json into dashboard/index.html to inspect charts and KPIs."),
    ]
    y = 1.45
    for num, title, desc in demo_steps:
        add_card(s12, 0.75, y, 11.8, 1.18, CARD_BG, BORDER)
        pill = s12.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.95), Inches(y + 0.27), Inches(1.35), Inches(0.62))
        pill.fill.solid()
        pill.fill.fore_color.rgb = BLUE
        pill.line.fill.background()
        pp = pill.text_frame.paragraphs[0]
        pp.alignment = PP_ALIGN.CENTER
        pr = pp.add_run()
        pr.text = num
        pr.font.size = Pt(14)
        pr.font.bold = True
        pr.font.color.rgb = WHITE

        tb = s12.shapes.add_textbox(Inches(2.55), Inches(y + 0.16), Inches(9.75), Inches(0.9))
        tf = tb.text_frame
        tf.word_wrap = True
        p1 = tf.paragraphs[0]
        r1 = p1.add_run()
        r1.text = title
        r1.font.size = Pt(15.5)
        r1.font.bold = True
        r1.font.color.rgb = NAVY_MID
        p2 = tf.add_paragraph()
        p2.space_before = Pt(3)
        r2 = p2.add_run()
        r2.text = desc
        r2.font.size = Pt(12.5)
        r2.font.color.rgb = TEXT_DARK
        y += 1.36

    # ==================== SLIDE 13: LIMITATIONS, FUTURE WORK & Q&A ====================
    s13 = prs.slides.add_slide(blank)
    add_header(s13, "12. Limitations, Future Work & Conclusion", "Summary of Contributions — Group Cloud_NPC", 13)

    add_card(s13, 0.55, 1.4, 5.9, 3.8, CARD_BG, BORDER)
    t13l = s13.shapes.add_textbox(Inches(0.8), Inches(1.58), Inches(5.4), Inches(0.4))
    r = t13l.text_frame.paragraphs[0].add_run()
    r.text = "Limitations & Future Improvements"
    r.font.size = Pt(17)
    r.font.bold = True
    r.font.color.rgb = NAVY_MID
    add_bullets(s13, 0.8, 2.1, 5.4, 2.9, [
        ("Aggregator Bottleneck: ", "42% of Aggregator time (~2.04 s) is sequential S3 GETs → use ThreadPoolExecutor + 1024 MB RAM to cut >60%."),
        ("Massive Scale: ", "Migrate from Inline Map (256 KB limit) to Step Functions Distributed Map."),
        ("Real-Time & Stateful: ", "Adopt Kinesis Data Streams + HyperLogLog / Athena for unique-visitor funnels."),
    ], font_size=13, space_after=10)

    add_card(s13, 6.75, 1.4, 6.03, 3.8, CARD_TINT, BLUE)
    t13r = s13.shapes.add_textbox(Inches(7.0), Inches(1.58), Inches(5.5), Inches(0.4))
    r = t13r.text_frame.paragraphs[0].add_run()
    r.text = "Key Takeaways"
    r.font.size = Pt(17)
    r.font.bold = True
    r.font.color.rgb = NAVY_MID
    add_bullets(s13, 7.0, 2.1, 5.5, 2.9, [
        ("100% Verified Accuracy: ", "2,756,101 real events matched local ground truth across 27 live AWS runs."),
        ("6.31× Speedup at Flat Cost: ", "101.8 s → 16.1 s (~$0.0030/run), bounded quantitatively by Amdahl's Law."),
        ("Smart Tuning Matters: ", "Batch size (100k) saves 6.5× cost; 1024 MB RAM doubles worker speed for $0 extra."),
    ], font_size=13, space_after=10)

    # Thank you banner
    ty = s13.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.55), Inches(5.48), Inches(12.23), Inches(1.35))
    ty.fill.solid()
    ty.fill.fore_color.rgb = NAVY
    ty.line.fill.background()
    tytf = ty.text_frame
    p1 = tytf.paragraphs[0]
    p1.alignment = PP_ALIGN.CENTER
    p1.space_before = Pt(14)
    r1 = p1.add_run()
    r1.text = "Thank You for Listening!  —  Questions & Discussion"
    r1.font.size = Pt(22)
    r1.font.bold = True
    r1.font.color.rgb = WHITE
    p2 = tytf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    p2.space_before = Pt(6)
    r2 = p2.add_run()
    r2.text = "Group Cloud_NPC: Nguyen Tan Hung (2352439) & Phan Tran Quoc Tuan (2353273)  •  CSE – HCMUT"
    r2.font.size = Pt(13)
    r2.font.color.rgb = ORANGE

    out_path = SLIDES_DIR / "Cloud_NPC_MiniProject_Slides.pptx"
    prs.save(str(out_path))
    return out_path


if __name__ == "__main__":
    p = build_deck()
    print(f"[OK] Generated PowerPoint: {p} ({p.stat().st_size:,} bytes)")
