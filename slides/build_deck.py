#!/usr/bin/env python3
"""
Build the PG-Shield submission deck (SLIDES.pptx) with python-pptx.

Run from the repository root:
    python3 slides/build_deck.py
Then export:
    soffice --headless --convert-to pdf --outdir . SLIDES.pptx
"""

from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
SHOTS = ROOT / "docs" / "assessment_screenshots"

# ---------------------------------------------------------------- palette ----
INK = RGBColor(0x0B, 0x0E, 0x14)      # near-black, dashboard background
PANEL = RGBColor(0x12, 0x17, 0x21)
SLATE = RGBColor(0x25, 0x30, 0x42)
TEXT = RGBColor(0x0F, 0x17, 0x22)
PAPER = RGBColor(0xF5, 0xF7, 0xFA)
CARD = RGBColor(0xFF, 0xFF, 0xFF)
LINE = RGBColor(0xDC, 0xE3, 0xEB)
MUTED = RGBColor(0x5B, 0x6B, 0x7C)
LIGHT = RGBColor(0xE6, 0xED, 0xF3)
LIGHT_MUTED = RGBColor(0x8B, 0x98, 0xA9)
ACCENT = RGBColor(0x25, 0x63, 0xEB)
ACCENT_SOFT = RGBColor(0xE8, 0xEF, 0xFD)
GREEN = RGBColor(0x10, 0xB9, 0x81)
GREEN_DARK = RGBColor(0x04, 0x78, 0x57)
GREEN_SOFT = RGBColor(0xE7, 0xF7, 0xF1)
RED = RGBColor(0xEF, 0x44, 0x44)
RED_DARK = RGBColor(0xB9, 0x1C, 0x1C)
RED_SOFT = RGBColor(0xFD, 0xEC, 0xEC)
AMBER = RGBColor(0xF5, 0x9E, 0x0B)
AMBER_DARK = RGBColor(0x92, 0x40, 0x0E)
AMBER_SOFT = RGBColor(0xFE, 0xF3, 0xD8)

BODY = "Calibri"
MONO = "Courier New"


# ---------------------------------------------------------------- helpers ----
def add_slide(prs, dark=False):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg = INK if dark else PAPER
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = bg
    return slide


def textbox(slide, x, y, w, h, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    return tf


def para(tf, text="", size=14, color=TEXT, bold=False, italic=False,
         font=BODY, align=PP_ALIGN.LEFT, before=0, after=0, line=None,
         first=False, spacing=None):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    p.alignment = align
    p.space_before = Pt(before)
    p.space_after = Pt(after)
    if line is not None:
        p.line_spacing = line
    if text:
        run = p.add_run()
        run.text = text
        set_run(run, size, color, bold, italic, font, spacing)
    return p


def set_run(run, size=14, color=TEXT, bold=False, italic=False, font=BODY,
            spacing=None):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.name = font
    run.font.color.rgb = color
    if spacing:
        run._r.get_or_add_rPr().set("spc", str(spacing))


def shape(slide, kind, x, y, w, h, fill=None, line=None, width=0.75,
          radius=None, dash=None):
    s = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(width)
        if dash:
            s.line.dash_style = dash
    s.shadow.inherit = False
    if radius is not None and kind == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    s.text_frame.word_wrap = True
    return s


def label(slide, x, y, w, text, size=10.5, color=ACCENT, bold=True,
          align=PP_ALIGN.LEFT, spacing=140):
    tf = textbox(slide, x, y, w, 0.26)
    para(tf, text, size=size, color=color, bold=bold, align=align,
         first=True, spacing=spacing)


def title(slide, text, size=34):
    tf = textbox(slide, 0.7, 0.66, 12.0, 0.75)
    para(tf, text, size=size, color=TEXT, bold=True, first=True, line=0.95)


def footer(slide, number, dark=False):
    tf = textbox(slide, 0.7, 7.08, 7.0, 0.24)
    para(tf, "PG-Shield  ·  CSSF4017P / CSSF4023P  ·  PBL Assignment 2",
         size=8.5, color=LIGHT_MUTED if dark else MUTED, first=True)
    tf2 = textbox(slide, 11.9, 7.08, 0.75, 0.24)
    para(tf2, f"{number:02d}", size=8.5,
         color=LIGHT_MUTED if dark else MUTED, first=True, align=PP_ALIGN.RIGHT)


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def card(slide, x, y, w, h, fill=CARD, line=LINE, radius=0.08, width=0.75,
         dash=None):
    return shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h,
                 fill=fill, line=line, width=width, radius=radius, dash=dash)


def pill(slide, x, y, w, h, text, fill, color, size=8.5, bold=True):
    shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill=fill,
          radius=0.5)
    tf = textbox(slide, x, y, w, h, anchor=MSO_ANCHOR.MIDDLE)
    para(tf, text, size=size, color=color, bold=bold,
         align=PP_ALIGN.CENTER, first=True, spacing=60)


def badge(slide, x, y, d, text, fill=ACCENT, color=CARD, size=12):
    shape(slide, MSO_SHAPE.OVAL, x, y, d, d, fill=fill)
    tf = textbox(slide, x, y, d, d, anchor=MSO_ANCHOR.MIDDLE)
    para(tf, text, size=size, color=color, bold=True,
         align=PP_ALIGN.CENTER, first=True)


def picture(slide, path, x, y, max_w, max_h, caption=None, caption_w=None,
            pad=0.10):
    path = Path(path)
    iw, ih = Image.open(path).size
    scale = min((max_w - 2 * pad) / iw, (max_h - 2 * pad) / ih)
    w, h = iw * scale, ih * scale
    # centred white mount
    card(slide, x, y, max_w, h + 2 * pad, fill=CARD, line=LINE, radius=0.04)
    px, py = x + (max_w - w) / 2, y + pad
    pic = slide.shapes.add_picture(str(path), Inches(px), Inches(py),
                                   Inches(w), Inches(h))
    pic.line.color.rgb = LINE
    pic.line.width = Pt(0.5)
    if caption:
        tf = textbox(slide, x + 0.02, y + h + 2 * pad + 0.06,
                     caption_w or max_w, 0.3)
        para(tf, caption, size=9, color=MUTED, first=True)
    return h + 2 * pad


def table(slide, data, x, y, w, col_ratios, row_h, header_h, font_size=9.5,
          header_fill=SLATE, header_color=CARD, label_fill=None,
          label_color=None, row_fills=(CARD, PAPER)):
    rows, cols = len(data), len(data[0])
    total_h = header_h + row_h * (rows - 1)
    shp = slide.shapes.add_table(rows, cols, Inches(x), Inches(y),
                                 Inches(w), Inches(total_h))
    tbl = shp.table
    tbl.first_row = False
    tbl.horz_banding = False
    tbl.vert_banding = False
    tblPr = tbl._tbl.tblPr
    for old in tblPr.findall(qn("a:tableStyleId")):
        tblPr.remove(old)
    style = tblPr.makeelement(qn("a:tableStyleId"), {})
    style.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"  # No Style, No Grid
    tblPr.append(style)

    for i, ratio in enumerate(col_ratios):
        tbl.columns[i].width = Inches(w * ratio)
    tbl.rows[0].height = Inches(header_h)
    for r in range(1, rows):
        tbl.rows[r].height = Inches(row_h)

    for r in range(rows):
        for c in range(cols):
            cell = tbl.cell(r, c)
            cell.margin_left = Inches(0.09)
            cell.margin_right = Inches(0.09)
            cell.margin_top = Inches(0.03)
            cell.margin_bottom = Inches(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            if r == 0:
                bg, fg, bold = header_fill, header_color, True
            elif c == 0 and label_fill is not None:
                bg, fg, bold = label_fill, (label_color or header_fill), True
            else:
                bg = row_fills[(r - 1) % len(row_fills)]
                fg, bold = TEXT, (c == 0)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT
            p.line_spacing = 0.92
            run = p.add_run()
            run.text = str(data[r][c])
            set_run(run, size=font_size, color=fg, bold=bold)
    return total_h


# ------------------------------------------------------------------ slides ---
def slide_title(prs):
    s = add_slide(prs, dark=True)

    label(s, 0.9, 1.05, 8.0, "PBL ASSIGNMENT 2  ·  CSSF4017P / CSSF4023P", 11,
          ACCENT, spacing=200)
    tf = textbox(s, 0.86, 1.42, 7.4, 1.15)
    para(tf, "PG-Shield", size=72, color=CARD, bold=True, first=True)
    tf = textbox(s, 0.9, 2.62, 7.0, 1.5)
    para(tf, "Zero-trust database security and automated intrusion containment",
         size=24, color=LIGHT, first=True, line=1.12)
    tf = textbox(s, 0.9, 4.18, 7.3, 0.9)
    para(tf, "Track C — Database Security (primary)", size=13.5,
         color=LIGHT, bold=True, first=True)
    para(tf, "Track D — Application Security (secondary)", size=13.5,
         color=LIGHT_MUTED, before=2)

    # team placeholders
    tf = textbox(s, 0.9, 5.42, 7.4, 1.25)
    para(tf, "Aryan Singh Shaktawat  ·  Harshdeep Singh  ·  Rohan Batra",
         size=12, color=LIGHT, first=True, before=0, after=3)
    para(tf, "SAP IDs  500119503  ·  500120596  ·  500120597",
         size=10.5, color=LIGHT_MUTED, before=2)
    para(tf, "Batch 4 (CSF)  ·  8 December 2026",
         size=10.5, color=LIGHT_MUTED, before=2)

    tf = textbox(s, 0.9, 6.72, 7.3, 0.3)
    para(tf, "Local Docker lab  ·  PostgreSQL 16  ·  synthetic data only  ·  FOSS",
         size=9.5, color=LIGHT_MUTED, first=True)

    # status panel — echoes the live dashboard
    panel = card(s, 8.85, 1.38, 3.75, 4.95, fill=PANEL, line=SLATE, radius=0.06)
    panel.line.width = Pt(1)
    tf = textbox(s, 9.12, 1.66, 3.2, 0.3)
    para(tf, "CONTROL STATUS", size=9.5, color=LIGHT_MUTED, bold=True,
         first=True, spacing=160)

    rows = [
        ("TLS + SCRAM-SHA-256", "ENFORCED", GREEN),
        ("Row-level security", "ENFORCED", GREEN),
        ("Masking + pgcrypto", "ENFORCED", GREEN),
        ("DAM auto-lockout", "ACTIVE", GREEN),
        ("Baseline :5433", "LOOPBACK ONLY", AMBER),
    ]
    for i, (name, state, color) in enumerate(rows):
        ry = 2.12 + i * 0.76
        shape(s, MSO_SHAPE.OVAL, 9.14, ry + 0.09, 0.11, 0.11, fill=color)
        tf = textbox(s, 9.38, ry, 2.0, 0.3)
        para(tf, name, size=10, color=LIGHT, first=True)
        tf = textbox(s, 9.38, ry + 0.24, 3.0, 0.24)
        para(tf, state, size=7.5, color=color, bold=True, first=True,
             spacing=80)

    tf = textbox(s, 9.12, 6.0, 3.2, 0.3)
    para(tf, "localhost only  ·  127.0.0.1", size=8, color=LIGHT_MUTED,
         first=True)

    notes(s, "Title. Introduce PG-Shield as a local, reproducible lab that shows "
             "what happens when tenant isolation, masking and containment live "
             "inside PostgreSQL instead of only in application code. "
             "Fill in team names, SAP IDs and batch before presenting.")


def slide_problem(prs):
    s = add_slide(prs)
    label(s, 0.7, 0.34, 6.0, "01 / PROBLEM")
    title(s, "One shared credential is one breach away")

    tf = textbox(s, 0.7, 1.62, 6.15, 1.5)
    para(tf, "Most applications connect to PostgreSQL with a single high-privilege "
             "account. One IDOR, one injection bug, or one stolen analyst password "
             "then reaches every tenant's raw PII — and the database itself raises "
             "no alert.", size=15, color=MUTED, first=True, line=1.22)

    stats = [("1", "shared database role"),
             ("2+", "tenants exposed at once"),
             ("0", "database-level alerts")]
    for i, (num, cap) in enumerate(stats):
        sx = 0.7 + i * 2.1
        tf = textbox(s, sx, 3.42, 2.0, 0.7)
        para(tf, num, size=40, color=TEXT, bold=True, first=True)
        tf = textbox(s, sx, 4.12, 1.85, 0.6)
        para(tf, cap, size=11, color=MUTED, first=True, line=1.05)

    take = card(s, 0.7, 5.22, 6.15, 1.28, fill=RED_SOFT, line=RGBColor(0xF3, 0xC4, 0xC4))
    tf = textbox(s, 0.98, 5.44, 5.6, 0.9)
    para(tf, "If the application is the only control, one bug is a full breach.",
         size=14, color=RED_DARK, bold=True, first=True, line=1.1)
    para(tf, "Defense in depth means the database must refuse on its own.",
         size=11, color=MUTED, before=3)

    # blast-radius diagram
    card(s, 7.3, 1.62, 5.35, 4.9, fill=CARD, line=LINE)
    tf = textbox(s, 7.58, 1.86, 4.8, 0.3)
    para(tf, "BLAST RADIUS", size=9.5, color=MUTED, bold=True, first=True,
         spacing=160)

    hub = shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 8.05, 2.22, 3.9, 0.72,
                fill=TEXT, radius=0.18)
    tf = textbox(s, 8.05, 2.22, 3.9, 0.72, anchor=MSO_ANCHOR.MIDDLE)
    para(tf, "shared application role", size=12, color=CARD, bold=True,
         align=PP_ALIGN.CENTER, first=True)

    # bus line
    bus = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(10.0), Inches(3.08),
                                 Inches(10.0), Inches(3.42))
    bus.line.color.rgb = RGBColor(0xC9, 0xD2, 0xDC)
    bus.line.width = Pt(1.25)

    targets = [("Tenant A", "raw PII"), ("Tenant B", "raw PII"),
               ("Analyst", "raw PII")]
    for i, (tenant, detail) in enumerate(targets):
        ty = 3.42 + i * 0.78
        shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 7.58, ty, 4.78, 0.58,
              fill=RED_SOFT, line=RGBColor(0xF3, 0xC4, 0xC4), radius=0.16)
        tf = textbox(s, 7.78, ty, 2.8, 0.58, anchor=MSO_ANCHOR.MIDDLE)
        para(tf, tenant, size=11.5, color=TEXT, bold=True, first=True)
        para(tf, detail, size=9, color=MUTED, before=1)
        pill(s, 10.98, ty + 0.14, 1.18, 0.3, "EXPOSED", RED, CARD, size=7.5)

    tf = textbox(s, 7.58, 5.9, 4.8, 0.35)
    para(tf, "One credential  →  every tenant boundary removed.", size=9.5,
         color=MUTED, first=True)

    footer(s, 2)
    notes(s, "Frame the risk in one sentence: a shared, over-privileged database "
             "account turns any single application flaw into a cross-tenant data "
             "breach. The right-hand diagram is the attack surface; the next "
             "slides show how the hardened database removes it.")


def slide_objectives(prs):
    s = add_slide(prs)
    label(s, 0.7, 0.34, 6.0, "02 / OBJECTIVES & SCOPE")
    title(s, "What the lab sets out to prove")

    cards = [
        ("01", "Transport & identity",
         "Reject plaintext connections. Authenticate every session with "
         "SCRAM-SHA-256 over TLS."),
        ("02", "Tenant isolation",
         "Bind row-level security to the database identity, not to application "
         "middleware."),
        ("03", "Data minimisation",
         "Give analysts a security-barrier masked view; keep identifiers "
         "encrypted at rest."),
        ("04", "Detect & contain",
         "Turn audit logs into automatic NOLOGIN and session termination, with "
         "an immutable ledger."),
    ]
    for i, (num, head, body) in enumerate(cards):
        cx = 0.7 + (i % 2) * 4.02
        cy = 1.62 + (i // 2) * 2.4
        card(s, cx, cy, 3.86, 2.2)
        badge(s, cx + 0.28, cy + 0.27, 0.46, num, fill=ACCENT, size=11)
        tf = textbox(s, cx + 0.88, cy + 0.33, 2.7, 0.35)
        para(tf, head, size=15, color=TEXT, bold=True, first=True)
        tf = textbox(s, cx + 0.28, cy + 0.95, 3.25, 1.05)
        para(tf, body, size=11.5, color=MUTED, first=True, line=1.12)

    # scope panel
    card(s, 8.88, 1.62, 3.75, 4.6, fill=TEXT, line=TEXT)
    tf = textbox(s, 9.14, 1.86, 3.2, 0.3)
    para(tf, "SCOPE", size=9.5, color=LIGHT_MUTED, bold=True, first=True,
         spacing=160)
    tf = textbox(s, 9.14, 2.2, 3.15, 0.3)
    para(tf, "In", size=11, color=GREEN, bold=True, first=True)
    tf = textbox(s, 9.14, 2.5, 3.2, 1.5)
    for i, t in enumerate(["Local Docker lab", "Synthetic dummy data",
                           "Free and open-source tools", "Side-by-side baseline"]):
        para(tf, t, size=11, color=LIGHT, first=(i == 0), before=3)
    tf = textbox(s, 9.14, 4.12, 3.15, 0.3)
    para(tf, "Out", size=11, color=AMBER, bold=True, first=True)
    tf = textbox(s, 9.14, 4.42, 3.2, 1.5)
    for i, t in enumerate(["Production deployment", "Real patient data",
                           "Internet exposure", "HA, KMS, SIEM integration"]):
        para(tf, t, size=11, color=LIGHT_MUTED, first=(i == 0), before=3)

    tf = textbox(s, 0.7, 6.48, 11.9, 0.3)
    para(tf, "Success criterion: all five attacks succeed against the baseline "
             "and all five are blocked by the hardened target.",
         size=10.5, color=MUTED, first=True, italic=True)

    footer(s, 3)
    notes(s, "Four objectives, one per control family. Scope is deliberately "
             "narrow: a local, synthetic, free-software lab. State the success "
             "criterion explicitly so the demo slide has something to measure.")


def slide_concepts(prs):
    s = add_slide(prs)
    label(s, 0.7, 0.34, 8.0, "03 / COURSE CONCEPTS")
    title(s, "Unit III and Unit IV, enforced together")

    columns = [
        (0.7, "UNIT III  ·  DATABASE SECURITY", ACCENT,
         [("Authentication", "hostssl-only HBA + SCRAM-SHA-256"),
          ("Authorization", "least-privilege roles; PUBLIC revoked"),
          ("Confidentiality", "RLS, security-barrier masking, pgcrypto"),
          ("Monitoring", "csvlog DAM, containment, append-only ledger")]),
        (6.78, "UNIT IV  ·  APPLICATION SECURITY", GREEN_DARK,
         [("Broken access control", "RLS survives IDOR and app bugs"),
          ("Injection & destructive ops", "app roles cannot DROP, UPDATE or DELETE"),
          ("Secrets hygiene", "git-ignored .env; no hardcoded credentials"),
          ("Secure design", "STRIDE, defense in depth, fail closed")]),
    ]
    for x, head, color, rows in columns:
        tf = textbox(s, x, 1.6, 5.8, 0.3)
        para(tf, head, size=10, color=color, bold=True, first=True, spacing=140)
        for i, (concept, impl) in enumerate(rows):
            ry = 2.05 + i * 1.03
            if i:
                shape(s, MSO_SHAPE.RECTANGLE, x, ry - 0.1, 5.8, 0.012,
                      fill=LINE)
            tf = textbox(s, x, ry, 5.8, 0.3)
            para(tf, concept.upper(), size=9, color=MUTED, bold=True,
                 first=True, spacing=100)
            tf = textbox(s, x, ry + 0.28, 5.8, 0.5)
            para(tf, impl, size=13.5, color=TEXT, first=True)

    card(s, 0.7, 6.18, 11.93, 0.62, fill=ACCENT_SOFT, line=RGBColor(0xC7, 0xD8, 0xFA))
    tf = textbox(s, 0.98, 6.18, 11.4, 0.62, anchor=MSO_ANCHOR.MIDDLE)
    para(tf, "The database is the last line of defense — so it must be able to "
             "say no on its own.", size=13, color=ACCENT, bold=True, first=True)

    footer(s, 4)
    notes(s, "Make the course mapping explicit: Unit III concepts become SQL "
             "policies and roles; Unit IV concepts explain why those controls "
             "must not depend on the application. One line per concept — do not "
             "read the slide.")


def slide_design(prs, dark=False):
    s = add_slide(prs)
    label(s, 0.7, 0.34, 8.0, "04 / DESIGN & THREAT MODEL")
    title(s, "Defense in depth, mapped to STRIDE")

    # layered architecture
    layers = [
        ("01  EDGE", "Clients",
         "Tenant apps, analyst, CLI — no superuser access", SLATE),
        ("02  DATA", "PostgreSQL 16 hardened",
         "hostssl + SCRAM · RLS · RBAC · masking view · pgcrypto", GREEN_DARK),
        ("03  DETECT", "CSV audit log → DAM sentinel",
         "brute force, unauthorised access, destructive DDL", ACCENT),
        ("04  RESPOND", "Containment",
         "SECURITY DEFINER lockout · terminate sessions · ledger", RED_DARK),
    ]
    for i, (tag, head, sub, color) in enumerate(layers):
        y = 1.6 + i * 1.02
        card(s, 0.7, y, 5.65, 0.9)
        shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 0.7, y, 1.12, 0.9,
              fill=color, radius=0.1)
        tf = textbox(s, 0.7, y, 1.12, 0.9, anchor=MSO_ANCHOR.MIDDLE)
        para(tf, tag, size=8.5, color=CARD, bold=True, align=PP_ALIGN.CENTER,
             first=True, spacing=60)
        tf = textbox(s, 2.02, y + 0.14, 4.15, 0.3)
        para(tf, head, size=12.5, color=TEXT, bold=True, first=True)
        tf = textbox(s, 2.02, y + 0.47, 4.2, 0.32)
        para(tf, sub, size=9.5, color=MUTED, first=True)

    tf = textbox(s, 0.7, 5.86, 5.65, 0.55)
    para(tf, "The deliberately weak db-insecure :5433 is a local baseline only, "
             "bound to 127.0.0.1.", size=9.5, color=RED_DARK, first=True,
         line=1.1)

    stride = [
        ["ID", "Threat vector", "Control in this build"],
        ["S", "Stolen analyst credentials or a spoofed dashboard client",
         "SCRAM-SHA-256, fail-closed secrets, least-privilege roles"],
        ["T", "App role runs UPDATE, DELETE or DROP TABLE",
         "SELECT/INSERT only; alert raised; append-only incident ledger"],
        ["R", "Actor denies cross-tenant reads or destructive actions",
         "log_statement=all csvlog + immutable security_incidents"],
        ["I", "IDOR or raw-table query returns another tenant's PII",
         "RLS policies + security-barrier masking + pgcrypto ciphertext"],
        ["D", "Credential brute force exhausts or locks out accounts",
         "Sentinel threshold, NOLOGIN, pg_terminate_backend"],
        ["E", "sec_responder or analyst attempts to gain admin rights",
         "SECURITY DEFINER, locked search_path, protected-role denylist"],
    ]
    table(s, stride, 6.62, 1.6, 6.05, [0.09, 0.46, 0.45], 0.76, 0.4,
          font_size=9.4, label_fill=ACCENT_SOFT, label_color=ACCENT,
          row_fills=(CARD, PAPER))

    footer(s, 5)
    notes(s, "Left: the four-layer defense stack, from edge to response. Right: "
             "the STRIDE table required by the brief. Each threat maps to a "
             "control that exists in the repository; name the file if asked. "
             "Spoofing and isolation are the two highest-risk rows.")


def slide_implementation(prs):
    s = add_slide(prs)
    label(s, 0.7, 0.34, 8.0, "05 / IMPLEMENTATION")
    title(s, "Built as code, reproducible in one command")

    steps = [
        ("1", "Configure", "cp .env.example .env",
         "Secrets externalised; every port stays on 127.0.0.1."),
        ("2", "Provision", "docker compose up -d --build",
         "Four services: baseline, hardened PostgreSQL, sentinel, dashboard."),
        ("3", "Verify", "python tests/attack_simulator.py",
         "Five attacks, before vs after, with JSON evidence output."),
        ("4", "Recover", "sh scripts/encrypted_backup.sh",
         "AES-256-CBC + PBKDF2, SHA-256 verified restore test."),
    ]
    for i, (num, head, cmd, desc) in enumerate(steps):
        y = 1.62 + i * 1.24
        badge(s, 0.7, y + 0.08, 0.42, num, fill=TEXT if i % 2 == 0 else ACCENT,
              size=10)
        tf = textbox(s, 1.28, y, 2.0, 0.3)
        para(tf, head, size=13.5, color=TEXT, bold=True, first=True)
        tf = textbox(s, 1.28, y + 0.32, 4.9, 0.3)
        para(tf, cmd, size=9.5, color=ACCENT, font=MONO, first=True)
        tf = textbox(s, 1.28, y + 0.62, 4.95, 0.4)
        para(tf, desc, size=10, color=MUTED, first=True, line=1.05)

    # code panel
    card(s, 6.78, 1.6, 5.85, 4.98, fill=PANEL, line=PANEL)
    shape(s, MSO_SHAPE.OVAL, 7.02, 1.82, 0.1, 0.1, fill=GREEN)
    tf = textbox(s, 7.22, 1.74, 4.9, 0.26)
    para(tf, "db/01_init_hardened.sql", size=9, color=LIGHT_MUTED, font=MONO,
         first=True)

    sql = [
        "ALTER TABLE patient_records",
        "  ENABLE ROW LEVEL SECURITY;",
        "ALTER TABLE patient_records",
        "  FORCE ROW LEVEL SECURITY;",
        "",
        "CREATE POLICY tenant_isolation_select",
        "  ON patient_records FOR SELECT USING (",
        "    current_user = 'app_tenant_a'",
        "      AND tenant_id = 'hospital_a' OR",
        "    current_user = 'app_tenant_b'",
        "      AND tenant_id = 'hospital_b');",
        "",
        "CREATE VIEW v_patient_records_masked",
        "  WITH (security_barrier = true) AS ...",
        "",
        "REVOKE ALL ON patient_records",
        "  FROM analyst_role;",
    ]
    tf = textbox(s, 7.02, 2.16, 5.35, 4.2)
    for i, line in enumerate(sql):
        para(tf, line, size=9.2, color=LIGHT, font=MONO, first=(i == 0),
             before=0, line=1.32)
    tf = textbox(s, 6.78, 6.66, 5.85, 0.3)
    para(tf, "RLS is forced, so even the table owner is filtered.",
         size=9, color=MUTED, first=True)

    footer(s, 6)
    notes(s, "Walk the four commands, then point at the SQL: RLS is enabled and "
             "forced; the policy is bound to current_user; analysts are revoked "
             "from the base table and restricted to a security-barrier view. "
             "This is the core of the report's implementation section.")


def slide_results(prs):
    s = add_slide(prs)
    label(s, 0.7, 0.34, 8.0, "06 / DEMO — BEFORE VS AFTER")
    title(s, "Five attacks. Two databases. One result.")

    h = picture(s, SHOTS / "02-before-after-results.png", 0.7, 1.58, 6.55,
                5.12, caption="Dashboard: Run 5-Attack Comparison against both targets.")

    results = [
        ("5 / 5", "VULNERABLE", "db-insecure :5433 baseline", RED, RED_SOFT),
        ("5 / 5", "PROTECTED", "db-hardened :5434", GREEN, GREEN_SOFT),
        ("< 3 s", "AUTO-LOCKOUT", "after three failed logins", ACCENT, ACCENT_SOFT),
    ]
    for i, (num, status, detail, color, bg) in enumerate(results):
        y = 1.62 + i * 1.5
        card(s, 7.55, y, 5.05, 1.28, fill=bg, line=LINE)
        tf = textbox(s, 7.82, y + 0.18, 3.0, 0.6)
        para(tf, num, size=30, color=TEXT, bold=True, first=True)
        tf = textbox(s, 7.82, y + 0.82, 3.6, 0.3)
        para(tf, detail, size=9.5, color=MUTED, first=True)
        pill(s, 10.62, y + 0.42, 1.72, 0.34, status, color, CARD, size=8)

    tf = textbox(s, 7.55, 6.12, 5.05, 0.7)
    para(tf, "Checks: plaintext transport · cross-tenant IDOR · raw PII access · "
             "credential brute force · destructive DDL.",
         size=9.5, color=MUTED, first=True, line=1.1)

    footer(s, 7)
    notes(s, "The headline result: identical checks, opposite outcomes. In the "
             "baseline every exploit succeeds; in the hardened target every one "
             "is blocked. Point at the two 5/5 figures, then note that lockout "
             "happens without an operator in the loop.")


def slide_proof(prs):
    s = add_slide(prs)
    label(s, 0.7, 0.34, 8.0, "07 / DEMO — INSIDE THE DATABASE")
    title(s, "Isolation, masking and encryption")

    picture(s, SHOTS / "09-five-check-results-matrix.png", 0.7, 1.56, 6.35,
            3.4, caption="The five-check matrix: every baseline row red, every hardened row green.")

    picture(s, SHOTS / "06-masked-analyst-view.png", 7.35, 1.56, 2.6, 2.42,
            caption="Analyst view is masked.")
    picture(s, SHOTS / "08-encrypted-storage-tab.png", 10.15, 1.56, 2.6, 2.05,
            caption="gov_id stored as ciphertext.")

    # proof strip
    card(s, 0.7, 5.62, 12.05, 1.12, fill=CARD, line=LINE)
    facts = [("3 of 6", "rows visible to tenant A — RLS, not app code"),
             ("aa***@example.test", "analyst email after dynamic masking"),
             ("BYTEA", "pgcrypto ciphertext, never plaintext on disk")]
    for i, (big, small) in enumerate(facts):
        x = 0.98 + i * 3.95
        tf = textbox(s, x, 5.78, 3.6, 0.4)
        para(tf, big, size=17, color=ACCENT if i == 1 else TEXT, bold=True,
             first=True)
        tf = textbox(s, x, 6.2, 3.55, 0.4)
        para(tf, small, size=9.5, color=MUTED, first=True, line=1.05)

    tf = textbox(s, 0.7, 6.86, 11.9, 0.25)
    para(tf, "Same database, three different identities: superuser, tenant app, "
             "analyst — each sees exactly what its role allows.",
         size=9, color=MUTED, first=True, italic=True)

    footer(s, 8)
    notes(s, "Move from outcome to mechanism. The matrix is the evidence; the "
             "two screenshots show RLS and masking at row level, and pgcrypto "
             "ciphertext at rest. Emphasise that the analyst never touches the "
             "base table.")


def slide_analysis(prs):
    s = add_slide(prs)
    label(s, 0.7, 0.34, 8.0, "08 / SECURITY ANALYSIS")
    title(s, "Where the controls are strong")

    cols = [
        ("TRANSPORT & IDENTITY", "STRONG", GREEN, GREEN_SOFT,
         ["hostssl-only HBA rejects plaintext",
          "SCRAM-SHA-256 password verifiers",
          "DB ports bound to 127.0.0.1"]),
        ("DATA PLANE", "STRONG", GREEN, GREEN_SOFT,
         ["RLS enabled and forced per tenant",
          "security_barrier view blocks leaky functions",
          "pgcrypto keeps IDs encrypted at rest"]),
        ("DETECTION & RESPONSE", "EFFECTIVE", ACCENT, ACCENT_SOFT,
         ["csvlog parsed into structured JSONL alerts",
          "Automatic NOLOGIN + session termination",
          "Append-only incident ledger"]),
    ]
    for i, (head, status, color, bg, bullets) in enumerate(cols):
        x = 0.7 + i * 4.06
        card(s, x, 1.6, 3.88, 3.9)
        pill(s, x + 0.28, 1.86, 1.18, 0.3, status, bg, color, size=7.5)
        tf = textbox(s, x + 0.28, 2.32, 3.35, 0.3)
        para(tf, head, size=10.5, color=TEXT, bold=True, first=True,
             spacing=60)
        for j, b in enumerate(bullets):
            by = 2.78 + j * 0.82
            shape(s, MSO_SHAPE.OVAL, x + 0.3, by + 0.08, 0.09, 0.09, fill=color)
            tf = textbox(s, x + 0.52, by, 3.05, 0.7)
            para(tf, b, size=11, color=MUTED, first=True, line=1.08)

    card(s, 0.7, 5.72, 12.05, 0.95, fill=AMBER_SOFT,
         line=RGBColor(0xF2, 0xD3, 0x9A))
    tf = textbox(s, 0.98, 5.72, 11.5, 0.95, anchor=MSO_ANCHOR.MIDDLE)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    r1 = p.add_run(); r1.text = "Residual risk — "
    set_run(r1, size=12, color=AMBER_DARK, bold=True)
    r2 = p.add_run()
    r2.text = ("TLS is required, but test clients use sslmode=require: traffic is "
               "encrypted, yet the self-signed certificate is not verified. "
               "Production needs a pinned CA and verify-full.")
    set_run(r2, size=11, color=TEXT)

    footer(s, 9)
    notes(s, "Be balanced: the controls are strong for the threats they cover, "
             "but the TLS caveat is real. Say it before an examiner does. The "
             "amber callout is the bridge to the limitations slide.")


def slide_limits(prs):
    s = add_slide(prs)
    label(s, 0.7, 0.34, 8.0, "09 / LIMITATIONS & NEXT STEPS")
    title(s, "Honest limits, concrete next steps")

    left = [
        "No certificate verification — sslmode=require, not verify-full.",
        "Demo key and backup passphrase live in .env, not a KMS or Vault.",
        "Single host: no HA, no log shipping, no off-box backups.",
        "Log-based detection has a polling window; no edge rate limiting.",
        "Six synthetic rows, not a production schema or load profile.",
    ]
    right = [
        "Pin a private CA; enforce verify-full and hostssl-only HBA.",
        "Move keys to KMS/Vault; rotate and use envelope encryption.",
        "Ship logs to a SIEM; add alert routing and runbooks.",
        "Add pgaudit and statement timeouts; rate-limit at the edge.",
        "Test with production-sized, genuinely multi-tenant data.",
    ]

    card(s, 0.7, 1.6, 5.95, 4.5, fill=CARD, line=LINE)
    tf = textbox(s, 0.98, 1.86, 5.4, 0.3)
    para(tf, "WHAT THIS LAB DOES NOT SOLVE", size=10, color=AMBER_DARK,
         bold=True, first=True, spacing=120)
    for i, item in enumerate(left):
        y = 2.3 + i * 0.72
        shape(s, MSO_SHAPE.OVAL, 1.0, y + 0.08, 0.09, 0.09, fill=AMBER)
        tf = textbox(s, 1.22, y, 5.15, 0.62)
        para(tf, item, size=12, color=TEXT, first=True, line=1.08)

    card(s, 6.78, 1.6, 5.95, 4.5, fill=CARD, line=LINE)
    tf = textbox(s, 7.06, 1.86, 5.4, 0.3)
    para(tf, "RECOMMENDED NEXT STEPS", size=10, color=ACCENT, bold=True,
         first=True, spacing=120)
    for i, item in enumerate(right):
        y = 2.3 + i * 0.72
        shape(s, MSO_SHAPE.OVAL, 7.08, y + 0.08, 0.09, 0.09, fill=ACCENT)
        tf = textbox(s, 7.3, y, 5.15, 0.62)
        para(tf, item, size=12, color=TEXT, first=True, line=1.08)

    card(s, 0.7, 6.28, 12.03, 0.55, fill=GREEN_SOFT,
         line=RGBColor(0xBF, 0xE8, 0xD8))
    tf = textbox(s, 0.98, 6.28, 11.5, 0.55, anchor=MSO_ANCHOR.MIDDLE)
    para(tf, "Already fixed in this revision: secrets moved out of code into a "
             "git-ignored .env; database and dashboard ports bound to 127.0.0.1.",
         size=10.5, color=GREEN_DARK, first=True)

    footer(s, 10)
    notes(s, "Do not oversell. Read the first limitation out loud, then the "
             "matching next step. The green strip records the two hygiene fixes "
             "made in this revision, so the deck and repository agree.")


def slide_reflection(prs):
    s = add_slide(prs, dark=True)
    label(s, 0.7, 0.5, 8.0, "10 / REFLECTION & KEY LEARNINGS", 10.5, ACCENT)
    tf = textbox(s, 0.7, 0.95, 11.9, 0.8)
    para(tf, "Reflection and key learnings", size=40, color=CARD, bold=True, first=True)
    tf = textbox(s, 0.7, 1.96, 11.2, 0.75)
    para(tf, "About 150 words each: what you learned, what was hard, and what "
             "you would do differently.",
         size=15, color=LIGHT_MUTED, first=True, line=1.15)

    names = ["ARYAN SINGH SHAKTAWAT", "HARSHDEEP SINGH", "ROHAN BATRA"]
    for i in range(3):
        x = 0.7 + i * 4.06
        card(s, x, 3.05, 3.82, 2.55, fill=PANEL, line=SLATE, radius=0.06)
        tf = textbox(s, x + 0.3, 3.3, 3.35, 0.3)
        para(tf, names[i], size=9, color=LIGHT_MUTED, bold=True,
             first=True, spacing=100)
        tf = textbox(s, x + 0.3, 3.72, 3.2, 1.5)
        para(tf, "Write your own reflection here.", size=13, color=LIGHT,
             first=True, line=1.15)
        para(tf, "Replace before submission.", size=10, color=AMBER,
             italic=True, before=8)

    tf = textbox(s, 0.7, 6.05, 11.9, 0.5)
    para(tf, "This section is intentionally left unfilled — it must be written "
             "by each team member.", size=10.5, color=LIGHT_MUTED, first=True,
         italic=True)

    footer(s, 11, dark=True)
    notes(s, "Placeholder slide. Each member writes roughly 150 words. Do not "
             "present this without replacing the text — the brief requires "
             "personal reflection.")


def slide_disclosure(prs):
    s = add_slide(prs)
    label(s, 0.7, 0.34, 8.0, "11 / DISCLOSURE & REFERENCES")
    title(s, "AI disclosure and references")

    card(s, 0.7, 1.6, 5.35, 4.95, fill=AMBER_SOFT,
         line=RGBColor(0xF2, 0xD3, 0x9A))
    tf = textbox(s, 0.98, 1.84, 4.8, 0.3)
    para(tf, "AI-TOOL DISCLOSURE", size=10, color=AMBER_DARK, bold=True,
         first=True, spacing=140)
    fields = ["Tool(s) used", "What they helped with",
              "Estimated share of final content", "How the team verified it"]
    for i, f in enumerate(fields):
        y = 2.28 + i * 0.98
        tf = textbox(s, 0.98, y, 4.8, 0.26)
        para(tf, f, size=9, color=MUTED, bold=True, first=True)
        shape(s, MSO_SHAPE.RECTANGLE, 0.98, y + 0.38, 4.7, 0.012,
              fill=RGBColor(0xC9, 0xAE, 0x7B))
    tf = textbox(s, 0.98, 6.05, 4.8, 0.35)
    para(tf, "Complete honestly, per the assessment brief.", size=9.5,
         color=AMBER_DARK, first=True, italic=True)

    tf = textbox(s, 6.35, 1.62, 5.0, 0.3)
    para(tf, "REFERENCES", size=10, color=ACCENT, bold=True, first=True,
         spacing=140)
    refs = [
        "PostgreSQL 16 — Row Security Policies. postgresql.org/docs/16/ddl-rowsecurity.html",
        "PostgreSQL 16 — pgcrypto. postgresql.org/docs/16/pgcrypto.html",
        "PostgreSQL 16 — SSL Support / SCRAM. postgresql.org/docs/16/libpq-ssl.html",
        "PostgreSQL 16 — Log File Maintenance (csvlog). postgresql.org/docs/16/logfile-maintenance.html",
        "OWASP Top 10 (2021) — A01 Broken Access Control. owasp.org/Top10",
        "OWASP ASVS 4.0.3 — Authentication and Data Protection. owasp.org/www-project-application-security-verification-standard",
        "NIST SP 800-207 — Zero Trust Architecture. csrc.nist.gov",
        "Microsoft — STRIDE threat model. learn.microsoft.com",
        "NIST SP 800-53 Rev. 5 — AC, AU, SC control families. csrc.nist.gov",
    ]
    tf = textbox(s, 6.35, 2.0, 6.3, 4.6)
    for i, ref in enumerate(refs):
        para(tf, f"{i + 1:02d}   {ref}", size=9.4, color=TEXT, first=(i == 0),
             before=0 if i == 0 else 7, line=1.06)

    tf = textbox(s, 0.7, 6.78, 11.9, 0.25)
    para(tf, "Full citations and in-text numbering appear in REPORT.md.",
         size=9, color=MUTED, first=True, italic=True)

    footer(s, 12)
    notes(s, "Disclosure is a placeholder for the team to complete. References "
             "are the primary vendor and standards documents backing the "
             "controls; the report carries the full numbered list.")


def main():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = "PG-Shield — Zero-Trust Database Security"
    prs.core_properties.subject = "PBL Assignment 2, CSSF4017P / CSSF4023P"
    prs.core_properties.author = "PG-Shield team"

    slide_title(prs)
    slide_problem(prs)
    slide_objectives(prs)
    slide_concepts(prs)
    slide_design(prs)
    slide_implementation(prs)
    slide_results(prs)
    slide_proof(prs)
    slide_analysis(prs)
    slide_limits(prs)
    slide_reflection(prs)
    slide_disclosure(prs)

    out = ROOT / "SLIDES.pptx"
    prs.save(out)
    print(f"wrote {out} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    main()
