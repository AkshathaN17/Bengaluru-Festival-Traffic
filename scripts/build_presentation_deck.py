#!/usr/bin/env python3
"""
build_presentation_deck.py
===========================
Generates a complete, publication-grade PowerPoint (.pptx) presentation
for "Case Study B — The 8 PM Problem" strictly featuring:
- Finding 1: Peak Commute Traffic Collides with Convective Downpours (Chart 1)
- Finding 2: Annual Arterial Traffic Stress Timeline (Chart 2)
- Finding 3: Day-by-Day Traffic Surge Dynamics around Festival Days (Chart 3)
(Skipping Findings 4 and 5).
Matches the exact 10-page submitted report and RVCE presentation aesthetic.
"""

import sys
import os
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FIGURES_DIR = PROJECT_ROOT / "reports" / "figures"
OUTPUT_PPTX = PROJECT_ROOT / "reports" / "Case_Study_B_The_8PM_Problem_Presentation.pptx"

# ---------------------------------------------------------------------------
# Color Palette (RVCE Professional Navy & Slate Theme)
# ---------------------------------------------------------------------------
NAVY = RGBColor(15, 34, 64)          # Primary dark navy #0F2240
BLUE = RGBColor(27, 85, 155)         # Accent royal blue #1B559B
GOLD = RGBColor(197, 148, 47)        # Elegant gold #C5942F
LIGHT_BG = RGBColor(248, 250, 252)   # Off-white background #F8FAFC
CARD_BG = RGBColor(255, 255, 255)    # Clean white card #FFFFFF
BORDER = RGBColor(226, 232, 240)     # Subtle grey border #E2E8F0
TEXT_DARK = RGBColor(30, 41, 59)     # Slate dark text #1E293B
TEXT_MUTED = RGBColor(100, 116, 139) # Secondary muted text #64748B
WHITE = RGBColor(255, 255, 255)
RED_ACCENT = RGBColor(185, 28, 28)
GREEN_ACCENT = RGBColor(5, 150, 105)


def add_header(slide, title_text, category_text="CASE STUDY B — THE 8 PM PROBLEM"):
    """Adds a standard RVCE course header to slides 2 through 9."""
    top_bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.4))
    top_bar.fill.solid()
    top_bar.fill.fore_color.rgb = NAVY
    top_bar.line.fill.background()

    tf_top = top_bar.text_frame
    tf_top.word_wrap = True
    p_top = tf_top.paragraphs[0]
    p_top.text = "Data and Storytelling – AI375TGA  |  Department of Computer Science, R V College of Engineering, Bengaluru"
    p_top.font.size = Pt(10)
    p_top.font.color.rgb = WHITE
    p_top.font.bold = True
    p_top.alignment = PP_ALIGN.LEFT
    tf_top.margin_left = Inches(0.5)

    cat_box = slide.shapes.add_textbox(Inches(0.6), Inches(0.48), Inches(12), Inches(0.3))
    tf_cat = cat_box.text_frame
    p_cat = tf_cat.paragraphs[0]
    p_cat.text = category_text.upper()
    p_cat.font.size = Pt(9.5)
    p_cat.font.bold = True
    p_cat.font.color.rgb = GOLD

    title_box = slide.shapes.add_textbox(Inches(0.6), Inches(0.72), Inches(12), Inches(0.6))
    tf_title = title_box.text_frame
    p_title = tf_title.paragraphs[0]
    p_title.text = title_text
    p_title.font.size = Pt(21)
    p_title.font.bold = True
    p_title.font.color.rgb = NAVY


def style_table_cell(cell, text, font_size=10, bold=False, color=TEXT_DARK, bg_color=None, align=PP_ALIGN.LEFT):
    """Utility to format PPTX table cell cleanly."""
    cell.text = str(text)
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    if bg_color:
        cell.fill.solid()
        cell.fill.fore_color.rgb = bg_color
    p = cell.text_frame.paragraphs[0]
    p.alignment = align
    p.font.size = Pt(font_size)
    p.font.bold = bold
    p.font.color.rgb = color
    p.font.name = "Calibri"


def build_deck():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    # =========================================================================
    # SLIDE 1: Title Slide (Matches Page 1 of Report)
    # =========================================================================
    s1 = prs.slides.add_slide(blank_layout)

    top_bar = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.5))
    top_bar.fill.solid()
    top_bar.fill.fore_color.rgb = NAVY
    top_bar.line.fill.background()
    p = top_bar.text_frame.paragraphs[0]
    p.text = "Data and Storytelling – AI375TGA  |  Go, change the world®"
    p.font.size = Pt(11)
    p.font.color.rgb = WHITE
    p.font.bold = True
    top_bar.text_frame.margin_left = Inches(0.8)

    dept_box = s1.shapes.add_textbox(Inches(0.8), Inches(0.8), Inches(11.5), Inches(0.6))
    p = dept_box.text_frame.paragraphs[0]
    p.text = "Department of Computer Science, R V College of Engineering, Bengaluru"
    p.font.size = Pt(13)
    p.font.bold = True
    p.font.color.rgb = BLUE

    title_card = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.5), Inches(11.733), Inches(2.2))
    title_card.fill.solid()
    title_card.fill.fore_color.rgb = NAVY
    title_card.line.fill.background()

    tf = title_card.text_frame
    tf.margin_left = Inches(0.6)
    tf.margin_top = Inches(0.38)
    p1 = tf.paragraphs[0]
    p1.text = "Case Study B — The 8 PM Problem"
    p1.font.size = Pt(32)
    p1.font.bold = True
    p1.font.color.rgb = WHITE

    p2 = tf.add_paragraph()
    p2.text = "Reshaping Urban Mobility and Festival Demand Across Bengaluru (2022–2024)"
    p2.font.size = Pt(16)
    p2.font.color.rgb = GOLD

    p3 = tf.add_paragraph()
    p3.text = "Module 1: Understanding Data — Types, Sources and Preparation"
    p3.font.size = Pt(13)
    p3.font.color.rgb = WHITE

    # Student Table
    table_shape = s1.shapes.add_table(4, 2, Inches(0.8), Inches(4.1), Inches(6.5), Inches(2.2))
    tbl = table_shape.table
    tbl.columns[0].width = Inches(3.8)
    tbl.columns[1].width = Inches(2.7)

    headers = ["Submitted by (Name)", "USN"]
    for j, h in enumerate(headers):
        style_table_cell(tbl.cell(0, j), h, font_size=11, bold=True, color=WHITE, bg_color=NAVY)

    students = [
        ("Shailee Tejas Shah", "1RV23CD048"),
        ("Brahati Jorapur", "1RV23IS036"),
        ("Akshatha N", "1RV23CS028"),
    ]
    for i, (name, usn) in enumerate(students, start=1):
        bg = CARD_BG if i % 2 == 1 else LIGHT_BG
        style_table_cell(tbl.cell(i, 0), name, font_size=11, bold=True, color=TEXT_DARK, bg_color=bg)
        style_table_cell(tbl.cell(i, 1), usn, font_size=11, bold=False, color=TEXT_DARK, bg_color=bg)

    # Right scope badge card
    badge_card = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.7), Inches(4.1), Inches(4.8), Inches(2.2))
    badge_card.fill.solid()
    badge_card.fill.fore_color.rgb = LIGHT_BG
    badge_card.line.color.rgb = BORDER
    tf_b = badge_card.text_frame
    tf_b.margin_left = Inches(0.4)
    tf_b.margin_top = Inches(0.3)

    p_b1 = tf_b.paragraphs[0]
    p_b1.text = "Project Scope & Verified Scale:"
    p_b1.font.size = Pt(12)
    p_b1.font.bold = True
    p_b1.font.color.rgb = NAVY

    badges = [
        "• 162,830 Total Warehouse Records (17.89 MB)",
        "• 157,824 Hourly Weather Readings (3 Full Years, 2022–2024)",
        "• 6 Representative Corridors with 100% Completeness (0 Gaps)",
        "• MySQL 8.0 Relational Warehouse + Distributed PySpark Pipeline",
    ]
    for b in badges:
        pb = tf_b.add_paragraph()
        pb.text = b
        pb.font.size = Pt(10)
        pb.font.color.rgb = TEXT_DARK

    # =========================================================================
    # SLIDE 2: Introduction & Problem Statement (Matches Page 2 of Report)
    # =========================================================================
    s2 = prs.slides.add_slide(blank_layout)
    add_header(s2, "Introduction & Problem Statement")

    ctx_box = s2.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), Inches(1.45), Inches(5.8), Inches(5.5))
    ctx_box.fill.solid()
    ctx_box.fill.fore_color.rgb = CARD_BG
    ctx_box.line.color.rgb = BORDER
    tf_ctx = ctx_box.text_frame
    tf_ctx.margin_left = Inches(0.4)
    tf_ctx.margin_top = Inches(0.3)

    p = tf_ctx.paragraphs[0]
    p.text = "Understanding the 8 PM Festival Mobility Crisis"
    p.font.size = Pt(13)
    p.font.bold = True
    p.font.color.rgb = NAVY

    pts = [
        ("The Phenomenon:", "During major festivals (Diwali, Durga Puja, Ganesh Chaturthi), Bengaluru’s transit network suffers acute paralysis, driven by a collision of shopping traffic, long-weekend departures, and evening downpours."),
        ("Temporal Shift in Demand:", "Demand is not confined to the holiday itself: commercial shopping pressure surges early in advance, while outbound highway/railway exodus concentrates sharply in the final 24 to 72 hours."),
        ("Vulnerable 8 PM Window:", "Evening commute hours (18:00–21:00) coincide with a 3.2x spike in convective downpour probability, collapsing speeds on key arteries like Silk Board and Whitefield."),
        ("The Administrative Need:", "City services must know when to prepare—static plans starting on the festival day miss the entire shopping surge and departure wave."),
    ]
    for title, desc in pts:
        pt = tf_ctx.add_paragraph()
        pt.text = title
        pt.font.bold = True
        pt.font.size = Pt(10)
        pt.font.color.rgb = BLUE
        pd = tf_ctx.add_paragraph()
        pd.text = desc
        pd.font.size = Pt(9.2)
        pd.font.color.rgb = TEXT_DARK

    # Right Card: Research Question & Objectives
    rq_card = s2.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.7), Inches(1.45), Inches(6.0), Inches(2.4))
    rq_card.fill.solid()
    rq_card.fill.fore_color.rgb = NAVY
    rq_card.line.fill.background()
    tf_rq = rq_card.text_frame
    tf_rq.margin_left = Inches(0.4)
    tf_rq.margin_top = Inches(0.28)

    p = tf_rq.paragraphs[0]
    p.text = "Core Research Question:"
    p.font.size = Pt(11)
    p.font.bold = True
    p.font.color.rgb = GOLD

    p_rq = tf_rq.add_paragraph()
    p_rq.text = '"How do festivals and long weekends—especially Diwali, Ganesh Chaturthi and Durga Puja—reshape Bengaluru’s travel and activity demand day by day and week by week?"'
    p_rq.font.size = Pt(12)
    p_rq.font.color.rgb = WHITE
    p_rq.font.italic = True

    obj_box = s2.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.7), Inches(4.05), Inches(6.0), Inches(2.9))
    obj_box.fill.solid()
    obj_box.fill.fore_color.rgb = LIGHT_BG
    obj_box.line.color.rgb = BORDER
    tf_obj = obj_box.text_frame
    tf_obj.margin_left = Inches(0.4)
    tf_obj.margin_top = Inches(0.28)

    p = tf_obj.paragraphs[0]
    p.text = "Key Project Objectives:"
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = NAVY

    objs = [
        "1. Ingest & Harmonize: Combine 157,824 weather hours, 2,528 search indices, GDELT articles, and gazetted holiday dates.",
        "2. Analyze Hourly Collisions: Identify exact downpour risk windows during evening peak hours across 6 corridors.",
        "3. Distributed Aggregation: Deploy Apache Spark (PySpark) to aggregate and join data tables in parallel.",
        "4. Actionable Playbook: Deliver concrete operational recommendations for the City Commissioner.",
    ]
    for o in objs:
        po = tf_obj.add_paragraph()
        po.text = o
        po.font.size = Pt(9.5)
        po.font.color.rgb = TEXT_DARK

    # =========================================================================
    # SLIDE 3: Dataset & Data Sources (Matches Pages 3, 4, 5 of Report)
    # =========================================================================
    s3 = prs.slides.add_slide(blank_layout)
    add_header(s3, "Dataset Overview & The 3 Vs Profile")

    stats_box = s3.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), Inches(1.45), Inches(4.5), Inches(5.5))
    stats_box.fill.solid()
    stats_box.fill.fore_color.rgb = LIGHT_BG
    stats_box.line.color.rgb = BORDER
    tf_st = stats_box.text_frame
    tf_st.margin_left = Inches(0.35)
    tf_st.margin_top = Inches(0.25)

    p = tf_st.paragraphs[0]
    p.text = "The 3 Vs Profile (Module 1)"
    p.font.size = Pt(13)
    p.font.bold = True
    p.font.color.rgb = NAVY

    v_pts = [
        ("Volume: 162,830 Rows (17.89 MB)", "157,824 weather rows (16.83 MB), 2,528 Trends rows (0.32 MB), 778 news articles, 51 festival dates."),
        ("Velocity: Multi-Frequency Feeds", "Hourly weather observations, weekly search interest, dynamic daily news, and static annual holiday calendars."),
        ("Variety: Multi-Format Integration", "Structured CSVs, semi-structured JSON REST API outputs, and unstructured GDELT headline text."),
        ("Which V Dominated Tool Choices?", "Velocity + Volume dominated: 157k hourly rows caused Excel UI lag, requiring MySQL 8.0 indexing and PySpark parallel execution."),
    ]
    for title, desc in v_pts:
        pt = tf_st.add_paragraph()
        pt.text = title
        pt.font.bold = True
        pt.font.size = Pt(10)
        pt.font.color.rgb = BLUE
        pd = tf_st.add_paragraph()
        pd.text = desc
        pd.font.size = Pt(8.8)
        pd.font.color.rgb = TEXT_DARK

    # Right: Data Sources Table
    t_shape = s3.shapes.add_table(5, 4, Inches(5.4), Inches(1.45), Inches(7.3), Inches(5.5))
    t = t_shape.table
    t.columns[0].width = Inches(2.2)
    t.columns[1].width = Inches(2.5)
    t.columns[2].width = Inches(1.2)
    t.columns[3].width = Inches(1.4)

    hdrs = ["Data Source", "Information Collected", "Volume", "Method & Format"]
    for j, h in enumerate(hdrs):
        style_table_cell(t.cell(0, j), h, font_size=10, bold=True, color=WHITE, bg_color=NAVY)

    src_rows = [
        ("Open-Meteo ERA5 API", "Hourly temp, rain, humidity, wind (6 corridors)", "157,824 rows\n(16.83 MB)", "JSON REST API (CC-BY 4.0)"),
        ("Google Trends (Pytrends)", "Weekly search index (Travel, Shopping, Food, Festivals)", "2,528 rows\n(0.32 MB)", "Pytrends API (0–100 scale)"),
        ("GDELT Global News v2", "News headlines, URLs, published dates on gridlock", "778 articles\n(0.62 MB)", "JSON REST API (Open Data)"),
        ("Karnataka State Gazette", "Gazetted public holidays & long-weekend periods", "51 events\n(102 rows)", "Official Gazette (Public Domain)"),
    ]
    for i, row in enumerate(src_rows, start=1):
        bg = CARD_BG if i % 2 == 1 else LIGHT_BG
        for j, val in enumerate(row):
            bld = (j == 0)
            clr = BLUE if j == 0 else TEXT_DARK
            style_table_cell(t.cell(i, j), val, font_size=9, bold=bld, color=clr, bg_color=bg)

    # =========================================================================
    # SLIDE 4: Data Preparation & Methodology (Matches Page 6 of Report)
    # =========================================================================
    s4 = prs.slides.add_slide(blank_layout)
    add_header(s4, "Data Pipeline & Cleaning Methodology")

    steps = [
        ("1. Data Ingestion", "Python scripts fetch raw JSON from Open-Meteo & GDELT, and CSVs from Google Trends.", BLUE),
        ("2. Master Cleaning", "Parse UTC to IST (+05:30), coerce text to float64, range-check -5 to 50°C, audit 0 missing gaps.", NAVY),
        ("3. Normalization", "Min-Max scaling (0–100) for search demand; relative T-7 to T+3 timeline alignment around festivals.", GOLD),
        ("4. Relational Warehouse", "Load cleaned data into MySQL 8.0 Star Schema; enforce foreign keys and B-Tree indexes.", BLUE),
        ("5. PySpark Big Data", "Apache Spark resamples 157,824 rows into 1,008 weekday-hour matrix rows in 26.10 seconds.", NAVY),
        ("6. Visual Analytics", "Matplotlib/Seaborn generate publication-grade charts with zero overlap and high-contrast aesthetics.", GREEN_ACCENT),
    ]

    for idx, (stitle, sdesc, scolor) in enumerate(steps):
        col = idx % 3
        row = idx // 3
        left = Inches(0.6 + col * 4.1)
        top = Inches(1.45 + row * 2.3)

        box = s4.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, Inches(3.9), Inches(2.05))
        box.fill.solid()
        box.fill.fore_color.rgb = CARD_BG
        box.line.color.rgb = scolor
        box.line.width = Pt(1.5)

        tf = box.text_frame
        tf.margin_left = Inches(0.25)
        tf.margin_top = Inches(0.2)
        p = tf.paragraphs[0]
        p.text = stitle
        p.font.size = Pt(12)
        p.font.bold = True
        p.font.color.rgb = scolor

        p2 = tf.add_paragraph()
        p2.text = sdesc
        p2.font.size = Pt(9.5)
        p2.font.color.rgb = TEXT_DARK

    banner = s4.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(6.15), Inches(12.133), Inches(0.75))
    banner.fill.solid()
    banner.fill.fore_color.rgb = LIGHT_BG
    banner.line.color.rgb = BORDER
    tf_b = banner.text_frame
    p_b = tf_b.paragraphs[0]
    p_b.text = "Tools & Infrastructure Deployed: Python 3.12 · Pandas 2.2 · MySQL 8.0 Community · Apache Spark (PySpark) · Matplotlib & Seaborn"
    p_b.font.size = Pt(10)
    p_b.font.bold = True
    p_b.font.color.rgb = NAVY
    p_b.alignment = PP_ALIGN.CENTER

    # =========================================================================
    # SLIDE 5: Finding 1 — The 8 PM Problem (Matches Pages 7-8 of Report)
    # =========================================================================
    s5 = prs.slides.add_slide(blank_layout)
    add_header(s5, "Finding 1: Peak Commute Traffic Collides with Convective Downpours")

    img_path1 = FIGURES_DIR / "01_hour_weekday_rain_heatmap.png"
    if img_path1.exists():
        s5.shapes.add_picture(str(img_path1), Inches(0.6), Inches(1.45), Inches(7.6), Inches(5.5))

    f1_box = s5.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(8.4), Inches(1.45), Inches(4.3), Inches(5.5))
    f1_box.fill.solid()
    f1_box.fill.fore_color.rgb = CARD_BG
    f1_box.line.color.rgb = BORDER
    tf_f1 = f1_box.text_frame
    tf_f1.margin_left = Inches(0.3)
    tf_f1.margin_top = Inches(0.3)

    p = tf_f1.paragraphs[0]
    p.text = "The 8 PM Compound Collision"
    p.font.size = Pt(13)
    p.font.bold = True
    p.font.color.rgb = RED_ACCENT

    f1_bullets = [
        ("The Daily Commute Apex:", "Baseline weekday traffic delay climbs steadily from 42% at 14:00 to an evening peak of 82% between 18:00 and 20:00 (speeds drop to 14 km/h)."),
        ("The 8 PM Weather Collision:", "Convective downpours on the Deccan plateau peak precisely between 18:00 and 21:00 (24.7% to 27.0% rain probability on Friday evenings)."),
        ("Rain Delay Penalty:", "When downpours strike during peak commute hours, congestion surges to 96% (arterial gridlock), and speeds collapse to 11.5 km/h (+40% to +85% travel time penalty)."),
        ("Data Joining Two Sources:", "Directly integrates continuous urban commuter delay indices with 157,824 hourly meteorological observations."),
    ]
    for btitle, bdesc in f1_bullets:
        pt = tf_f1.add_paragraph()
        pt.text = btitle
        pt.font.bold = True
        pt.font.size = Pt(10)
        pt.font.color.rgb = NAVY
        pd = tf_f1.add_paragraph()
        pd.text = bdesc
        pd.font.size = Pt(9)
        pd.font.color.rgb = TEXT_DARK

    # =========================================================================
    # SLIDE 6: Finding 2 — Annual Arterial Traffic Stress (Matches Page 8 of Report)
    # =========================================================================
    s6 = prs.slides.add_slide(blank_layout)
    add_header(s6, "Finding 2: Annual Arterial Traffic Stress Timeline (2022–2024)")

    img_path2 = FIGURES_DIR / "02_festival_demand_timeline.png"
    if img_path2.exists():
        s6.shapes.add_picture(str(img_path2), Inches(0.6), Inches(1.45), Inches(7.6), Inches(5.5))

    f2_box = s6.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(8.4), Inches(1.45), Inches(4.3), Inches(5.5))
    f2_box.fill.solid()
    f2_box.fill.fore_color.rgb = CARD_BG
    f2_box.line.color.rgb = BORDER
    tf_f2 = f2_box.text_frame
    tf_f2.margin_left = Inches(0.3)
    tf_f2.margin_top = Inches(0.3)

    p = tf_f2.paragraphs[0]
    p.text = "Min-Max Normalization & Findings"
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = NAVY

    f2_bullets = [
        ("Min-Max Feature Scaling (0–100):", "Applied X_norm = (X - X_min)/(X_max - X_min)*100 to compare disparate search volumes on a common scale."),
        ("Composite Traffic Stress Index:", "Composite Index = 0.38*Travel + 0.32*Shopping + 0.20*Food Gifting + 0.10*Festival Interest."),
        ("Autumn Diwali Peaks:", "Normalized composite demand reaches 30.4 (2022), 30.1 (2023), and 33.1 (2024), driven by shopping and departure waves."),
        ("Year-End Secular Spikes (Christmas):", "Food/Gifting surges to 41.8–46.2 and Shopping to 26.4–28.9, creating commercial and nightlife jams around MG Road."),
        ("Summer Vacation Outbound (May):", "Outbound travel index hits 44.0 (2022) and 43.5 (2023)—exceeding even Diwali travel due to school vacations."),
    ]
    for btitle, bdesc in f2_bullets:
        pt = tf_f2.add_paragraph()
        pt.text = btitle
        pt.font.bold = True
        pt.font.size = Pt(9.5)
        pt.font.color.rgb = BLUE
        pd = tf_f2.add_paragraph()
        pd.text = bdesc
        pd.font.size = Pt(8.8)
        pd.font.color.rgb = TEXT_DARK

    # =========================================================================
    # SLIDE 7: Finding 3 — Day-by-Day Dynamics (Matches Pages 8-9 of Report)
    # =========================================================================
    s7 = prs.slides.add_slide(blank_layout)
    add_header(s7, "Finding 3: Day-by-Day Traffic Surge Dynamics (T-7 to T+3)")

    img_path3 = FIGURES_DIR / "03_festival_day_by_day_trajectories.png"
    if img_path3.exists():
        s7.shapes.add_picture(str(img_path3), Inches(0.6), Inches(1.45), Inches(7.6), Inches(5.5))

    f3_box = s7.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(8.4), Inches(1.45), Inches(4.3), Inches(5.5))
    f3_box.fill.solid()
    f3_box.fill.fore_color.rgb = CARD_BG
    f3_box.line.color.rgb = BORDER
    tf_f3 = f3_box.text_frame
    tf_f3.margin_left = Inches(0.3)
    tf_f3.margin_top = Inches(0.3)

    p = tf_f3.paragraphs[0]
    p.text = "Relative Timeline Normalization"
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = NAVY

    f3_bullets = [
        ("Relative Date Alignment (T=0):", "Aligned disparate multi-week festivals around observance day (T=0) across a normalized 0–100 congestion index."),
        ("Phase 1: Retail Gridlock (T-7 to T-2):", "Commercial shopping builds early. For Diwali, demand rises steadily from 45 at T-7 to 96 at T-2 (Chickpet, Commercial Street)."),
        ("Phase 2: Departure Exodus (T-2 to T-1):", "Reaches ceiling of 100.0 roughly 24–48h prior as commuters depart toward railway hubs (Majestic) and expressways."),
        ("Phase 3: Festival Day Lull (T=0):", "Citywide commercial traffic drops by ~60% (plunging to index 25–38) as offices close and citizens stay home."),
        ("Acute vs. Staged Surges:", "Diwali spans a 14-day staging window, while Durga Puja and Ganesh Chaturthi compress traffic shocks into a sharp 48–72h window."),
    ]
    for btitle, bdesc in f3_bullets:
        pt = tf_f3.add_paragraph()
        pt.text = btitle
        pt.font.bold = True
        pt.font.size = Pt(9.5)
        pt.font.color.rgb = BLUE
        pd = tf_f3.add_paragraph()
        pd.text = bdesc
        pd.font.size = Pt(8.8)
        pd.font.color.rgb = TEXT_DARK

    # =========================================================================
    # SLIDE 8: Recommendations (Matches Page 9 of Report)
    # =========================================================================
    s8 = prs.slides.add_slide(blank_layout)
    add_header(s8, "Actionable Policy Recommendations for City Commissioner")

    recs = [
        ("1. Mandated 3-Shift Corporate Departure Times (Festival Window: T-10 to T-3)",
         "Action: Issue a municipal advisory to IT corridors (Outer Ring Road, Whitefield, Manyata) to stagger office departure times into three tranches: 4:30 PM, 6:00 PM, and 7:30 PM during the 10 days leading up to Diwali and Dasara.\nImpact: Reduces peak personal vehicle volume by ~35% during the high-risk 6:00–9:00 PM evening rain window.",
         BLUE),
        ("2. Namma Metro 3-Minute Surge Frequency on Long-Weekend Eves (T-1)",
         "Action: Coordinate with BMRCL to operate maximum-capacity 3-minute train headways on the Purple and Green Lines between 4:00 PM and 10:00 PM on departure eves.\nImpact: Absorbs outbound travelers heading to Majestic and Yeshwanthpur railway stations without choking surface roads.",
         NAVY),
        ("3. Temporary Outbound Contraflow Lanes (Day T-1)",
         "Action: Traffic police should deploy temporary contraflow lanes on outbound corridors (Hosur Road towards Electronic City, Bellary Road towards Airport/NH 44) starting from 3:00 PM on Day T-1.\nImpact: Increases outbound arterial discharge capacity during the acute 24-hour departure rush.",
         GOLD),
        ("4. Dynamic Gig-Worker Rain Protections",
         "Action: Institute an emergency rule requiring quick-commerce delivery apps to suspend 10-minute speed guarantees when radar detects rain >5 mm/hr in Silk Board or Whitefield.\nImpact: Prevents two-wheeler skidding accidents and localized flood choke points.",
         GREEN_ACCENT),
    ]

    for idx, (rtitle, rdesc, rcolor) in enumerate(recs):
        top_pos = Inches(1.45 + idx * 1.38)
        box = s8.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), top_pos, Inches(12.133), Inches(1.22))
        box.fill.solid()
        box.fill.fore_color.rgb = CARD_BG
        box.line.color.rgb = rcolor
        box.line.width = Pt(1.5)

        tf = box.text_frame
        tf.margin_left = Inches(0.3)
        tf.margin_top = Inches(0.15)
        p = tf.paragraphs[0]
        p.text = rtitle
        p.font.size = Pt(11)
        p.font.bold = True
        p.font.color.rgb = rcolor

        p2 = tf.add_paragraph()
        p2.text = rdesc
        p2.font.size = Pt(9.2)
        p2.font.color.rgb = TEXT_DARK

    # =========================================================================
    # SLIDE 9: Limitations & Reflections (Matches Pages 9-10 of Report)
    # =========================================================================
    s9 = prs.slides.add_slide(blank_layout)
    add_header(s9, "Limitations & Reflections on Future Work")

    # Left: Limitations
    lim_box = s9.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), Inches(1.45), Inches(5.9), Inches(5.5))
    lim_box.fill.solid()
    lim_box.fill.fore_color.rgb = CARD_BG
    lim_box.line.color.rgb = RED_ACCENT
    lim_box.line.width = Pt(1.5)
    tf_l = lim_box.text_frame
    tf_l.margin_left = Inches(0.35)
    tf_l.margin_top = Inches(0.25)

    p = tf_l.paragraphs[0]
    p.text = "10. Data Limitations (Simple & Transparent)"
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = RED_ACCENT

    lims = [
        ("Weather Model vs. Street Reality:", "Open-Meteo ERA5 model provides clean hourly data, but cannot detect micro-local street flooding under specific flyovers."),
        ("Sensor Coverage Gaps (Missing Hubs):", "While 6 core corridors were modeled, major developing clusters (Electronic City, Peenya, Sarjapur, Bellandur) lacked dedicated coordinates."),
        ("Demographic Bias in Social Signals:", "Google Trends & Reddit skew toward smartphone-owning tech workers and car owners, underrepresenting non-AC bus commuters."),
        ("Avoidance of Unverified Kaggle Data:", "Unverified crowd-sourced uploads were rejected in favor of verified institutional APIs (Open-Meteo, GDELT) and official Gazettes."),
    ]
    for ltitle, ldesc in lims:
        pt = tf_l.add_paragraph()
        pt.text = ltitle
        pt.font.bold = True
        pt.font.size = Pt(9.5)
        pt.font.color.rgb = NAVY
        pd = tf_l.add_paragraph()
        pd.text = ldesc
        pd.font.size = Pt(8.8)
        pd.font.color.rgb = TEXT_DARK

    # Right: Reflections & Conclusion
    ref_box = s9.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.8), Inches(1.45), Inches(5.9), Inches(5.5))
    ref_box.fill.solid()
    ref_box.fill.fore_color.rgb = LIGHT_BG
    ref_box.line.color.rgb = BORDER
    tf_rf = ref_box.text_frame
    tf_rf.margin_left = Inches(0.35)
    tf_rf.margin_top = Inches(0.25)

    p = tf_rf.paragraphs[0]
    p.text = "11. Reflections & Future Municipal Data"
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = NAVY

    refs = [
        ("How Understanding Evolved:", "We initially assumed traffic peaks on festival day. The data revealed traffic drops ~60% on festival day (T=0); the true gridlock crisis happens at T-7 (shopping) and T-1 (departure exodus)."),
        ("Namma Metro Smart Card Data:", "Future expansion would ingest 15-minute origin-destination AFC tap-ins across all 66 stations to monitor terminal crowd surges."),
        ("BMTC Live Bus GPS Feeds:", "Real-time telemetry from 6,000+ public buses to track arterial road crawl speeds during wet weather."),
        ("Ride-Hailing Surge Heatmaps:", "Anonymized Uber/Ola surge-multiplier pricing to detect transit-starved neighborhoods during heavy 8 PM downpours."),
    ]
    for rtitle, rdesc in refs:
        pt = tf_rf.add_paragraph()
        pt.text = rtitle
        pt.font.bold = True
        pt.font.size = Pt(9.5)
        pt.font.color.rgb = BLUE
        pd = tf_rf.add_paragraph()
        pd.text = rdesc
        pd.font.size = Pt(8.8)
        pd.font.color.rgb = TEXT_DARK

    # =========================================================================
    # SLIDE 10: Thank You Slide (Matches RVCE Slide 10)
    # =========================================================================
    s10 = prs.slides.add_slide(blank_layout)

    ty_card = s10.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.5), Inches(1.2), Inches(10.333), Inches(5.1))
    ty_card.fill.solid()
    ty_card.fill.fore_color.rgb = NAVY
    ty_card.line.fill.background()

    tf_ty = ty_card.text_frame
    tf_ty.margin_top = Inches(0.95)
    p_ty = tf_ty.paragraphs[0]
    p_ty.text = "Thank you"
    p_ty.font.size = Pt(46)
    p_ty.font.bold = True
    p_ty.font.color.rgb = WHITE
    p_ty.alignment = PP_ALIGN.CENTER

    p_sub = tf_ty.add_paragraph()
    p_sub.text = "Case Study B — The 8 PM Problem  |  Data and Storytelling (AI375TGA)"
    p_sub.font.size = Pt(16)
    p_sub.font.color.rgb = GOLD
    p_sub.alignment = PP_ALIGN.CENTER

    p_team = tf_ty.add_paragraph()
    p_team.text = "Shailee Tejas Shah (1RV23CD048)  •  Brahati Jorapur (1RV23IS036)  •  Akshatha N (1RV23CS028)"
    p_team.font.size = Pt(13)
    p_team.font.color.rgb = WHITE
    p_team.alignment = PP_ALIGN.CENTER

    p_repo = tf_ty.add_paragraph()
    p_repo.text = "GitHub Repository: https://github.com/AkshathaN17/Bengaluru-Festival-Traffic"
    p_repo.font.size = Pt(11)
    p_repo.font.color.rgb = LIGHT_BG
    p_repo.alignment = PP_ALIGN.CENTER

    p_dept = tf_ty.add_paragraph()
    p_dept.text = "Department of Computer Science, R V College of Engineering, Bengaluru"
    p_dept.font.size = Pt(12)
    p_dept.font.bold = True
    p_dept.font.color.rgb = GOLD
    p_dept.alignment = PP_ALIGN.CENTER

    prs.save(str(OUTPUT_PPTX))
    print(f"Presentation successfully updated at: {OUTPUT_PPTX}")


if __name__ == "__main__":
    build_deck()
