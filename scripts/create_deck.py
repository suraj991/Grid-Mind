"""
Generate GridSense AZ hackathon pitch deck — 5 slides.
"""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pathlib import Path

# ── colour palette ──────────────────────────────────────────────
BG_DARK    = RGBColor(0x0F, 0x11, 0x15)
BG_CARD    = RGBColor(0x1A, 0x1D, 0x23)
GREEN      = RGBColor(0x1D, 0x9E, 0x75)
AMBER      = RGBColor(0xEF, 0x9F, 0x27)
RED        = RGBColor(0xE2, 0x4B, 0x4A)
WHITE      = RGBColor(0xF0, 0xF0, 0xF0)
LIGHT_GRAY = RGBColor(0xA0, 0xA0, 0xA0)
TEAL_DARK  = RGBColor(0x0A, 0x68, 0x47)
ORANGE     = RGBColor(0xD8, 0x5A, 0x30)

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

prs = Presentation()
prs.slide_width  = SLIDE_W
prs.slide_height = SLIDE_H


# ── helpers ─────────────────────────────────────────────────────
def _add_bg(slide, colour=BG_DARK):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = colour


def _rect(slide, left, top, w, h, fill_rgb, radius=None):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, w, h)
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_rgb
    shape.line.fill.background()
    shape.shadow.inherit = False
    return shape


def _text_box(slide, left, top, w, h, text, size=18, bold=False,
              colour=WHITE, align=PP_ALIGN.LEFT, font_name="Calibri"):
    tb = slide.shapes.add_textbox(left, top, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(size)
    p.font.bold = bold
    p.font.color.rgb = colour
    p.font.name = font_name
    p.alignment = align
    return tb


def _bullet_list(slide, left, top, w, h, items, size=17, colour=WHITE,
                 bullet_colour=GREEN, spacing=Pt(8)):
    tb = slide.shapes.add_textbox(left, top, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.text = item
        p.font.size = Pt(size)
        p.font.color.rgb = colour
        p.font.name = "Calibri"
        p.space_after = spacing
        p.level = 0
    return tb


def _accent_line(slide, left, top, w, colour=GREEN):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, w, Pt(4))
    shape.fill.solid()
    shape.fill.fore_color.rgb = colour
    shape.line.fill.background()
    shape.shadow.inherit = False


def _stat_card(slide, left, top, w, h, number, label, accent=GREEN):
    _rect(slide, left, top, w, h, BG_CARD)
    _accent_line(slide, left, top, w, accent)
    _text_box(slide, left + Inches(0.2), top + Inches(0.15), w - Inches(0.4), Inches(0.6),
              number, size=28, bold=True, colour=accent)
    _text_box(slide, left + Inches(0.2), top + Inches(0.65), w - Inches(0.4), Inches(0.4),
              label, size=12, colour=LIGHT_GRAY)


def _badge(slide, left, top, text, fill=GREEN):
    w, h = Inches(2.2), Inches(0.35)
    shape = _rect(slide, left, top, w, h, fill)
    shape.text_frame.paragraphs[0].text = text
    shape.text_frame.paragraphs[0].font.size = Pt(11)
    shape.text_frame.paragraphs[0].font.bold = True
    shape.text_frame.paragraphs[0].font.color.rgb = WHITE
    shape.text_frame.paragraphs[0].font.name = "Calibri"
    shape.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
    shape.text_frame.vertically_centered = True


# ════════════════════════════════════════════════════════════════
#  SLIDE 1 — PROBLEM
# ════════════════════════════════════════════════════════════════
s1 = prs.slides.add_slide(prs.slide_layouts[6])  # blank
_add_bg(s1)

_badge(s1, Inches(0.8), Inches(0.5), "APS ENERGY HACKATHON", TEAL_DARK)

_text_box(s1, Inches(0.8), Inches(1.2), Inches(7), Inches(1),
          "The Grid Wasn't Built\nfor What's Coming", size=42, bold=True, colour=WHITE)

_accent_line(s1, Inches(0.8), Inches(2.9), Inches(1.5), GREEN)

_text_box(s1, Inches(0.8), Inches(3.15), Inches(6.5), Inches(0.5),
          "Arizona's distribution grid faces compounding stress it can't see in advance.",
          size=16, colour=LIGHT_GRAY)

bullets_1 = [
    "Phoenix hit 110 °F+ for 31 consecutive days in 2023 — grid near collapse",
    "Residential AC drives 40 %+ summer load spikes with no advance warning",
    "EV adoption is adding unplanned evening peaks on already-stressed feeders",
    "Utilities react AFTER outages — no feeder-level, hour-ahead visibility",
    "One overloaded transformer can cascade into neighbourhood-wide blackouts",
]
_bullet_list(s1, Inches(0.8), Inches(3.8), Inches(6.5), Inches(3.5), bullets_1, size=16)

# Right side — visual placeholder card
_rect(s1, Inches(8.2), Inches(1.2), Inches(4.5), Inches(5.5), BG_CARD)
_text_box(s1, Inches(8.5), Inches(1.5), Inches(4), Inches(0.5),
          "VISUAL: Heat map of Phoenix", size=14, bold=True, colour=AMBER)
_text_box(s1, Inches(8.5), Inches(2.1), Inches(4), Inches(1.5),
          "Map showing 31-day heat dome event with\noverloaded feeder hotspots turning red.\n\n"
          "Side annotation: \"31 days > 110 °F\"\n\"Peak demand: 7,400 MW\"",
          size=13, colour=LIGHT_GRAY)

# Tagline at bottom
_text_box(s1, Inches(0.8), Inches(6.8), Inches(11), Inches(0.5),
          "\"See the stress before the outage.\"",
          size=20, bold=True, colour=GREEN, align=PP_ALIGN.LEFT)


# ════════════════════════════════════════════════════════════════
#  SLIDE 2 — DATA & INPUTS
# ════════════════════════════════════════════════════════════════
s2 = prs.slides.add_slide(prs.slide_layouts[6])
_add_bg(s2)

_text_box(s2, Inches(0.8), Inches(0.5), Inches(5), Inches(0.7),
          "Data & Inputs", size=36, bold=True, colour=WHITE)
_accent_line(s2, Inches(0.8), Inches(1.25), Inches(1.2), GREEN)

_text_box(s2, Inches(0.8), Inches(1.5), Inches(11), Inches(0.5),
          "Three data streams fused into a single spatio-temporal feature matrix",
          size=16, colour=LIGHT_GRAY)

# Three cards
card_w = Inches(3.6)
card_h = Inches(4.2)
gap = Inches(0.4)
start_x = Inches(0.8)
card_y = Inches(2.3)

# Card 1 — Grid Topology
_rect(s2, start_x, card_y, card_w, card_h, BG_CARD)
_accent_line(s2, start_x, card_y, card_w, GREEN)
_text_box(s2, start_x + Inches(0.25), card_y + Inches(0.2), card_w - Inches(0.5), Inches(0.4),
          "GRID TOPOLOGY", size=14, bold=True, colour=GREEN)
grid_bullets = [
    "IEEE 123-bus test feeder",
    "123 nodes: residential, commercial, industrial",
    "Impedance-weighted edges (real line params)",
    "Geo-located across Tempe, AZ (~5 km radius)",
    "Thermal limits per bus: 500 / 1,200 / 3,000 kW",
]
_bullet_list(s2, start_x + Inches(0.25), card_y + Inches(0.7),
             card_w - Inches(0.5), Inches(3.2), grid_bullets, size=13, colour=LIGHT_GRAY)

# Card 2 — Weather
x2 = start_x + card_w + gap
_rect(s2, x2, card_y, card_w, card_h, BG_CARD)
_accent_line(s2, x2, card_y, card_w, AMBER)
_text_box(s2, x2 + Inches(0.25), card_y + Inches(0.2), card_w - Inches(0.5), Inches(0.4),
          "WEATHER (PHOENIX, AZ)", size=14, bold=True, colour=AMBER)
wx_bullets = [
    "3 years hourly data (2021 – 2024)",
    "Temperature, humidity, solar irradiance",
    "Summer highs: 105 – 115 °F daily",
    "Heat dome event: Jul 10 – 31, 2023 (+8 – 12 °F)",
    "Realistic diurnal & seasonal patterns",
]
_bullet_list(s2, x2 + Inches(0.25), card_y + Inches(0.7),
             card_w - Inches(0.5), Inches(3.2), wx_bullets, size=13, colour=LIGHT_GRAY)

# Card 3 — Load
x3 = x2 + card_w + gap
_rect(s2, x3, card_y, card_w, card_h, BG_CARD)
_accent_line(s2, x3, card_y, card_w, RED)
_text_box(s2, x3 + Inches(0.25), card_y + Inches(0.2), card_w - Inches(0.5), Inches(0.4),
          "LOAD TRACES (PER-BUS)", size=14, bold=True, colour=RED)
load_bullets = [
    "123 buses × 26,280 hours = 3.2 M data points",
    "Residential: morning & evening peaks + AC",
    "Commercial: weekday 8–6 pattern",
    "Industrial: flat with slight daytime rise",
    "+2.5 % load per °F above 95 °F (residential)",
]
_bullet_list(s2, x3 + Inches(0.25), card_y + Inches(0.7),
             card_w - Inches(0.5), Inches(3.2), load_bullets, size=13, colour=LIGHT_GRAY)

# Feature matrix callout
_rect(s2, Inches(0.8), Inches(6.7), Inches(11.7), Inches(0.55), TEAL_DARK)
_text_box(s2, Inches(1), Inches(6.73), Inches(11.3), Inches(0.5),
          "Feature matrix shape:  (T × 123 buses × 6 features)  →  "
          "[load_norm, temp_norm, hour_sin, hour_cos, dow_sin, dow_cos]",
          size=13, bold=True, colour=WHITE, align=PP_ALIGN.CENTER)


# ════════════════════════════════════════════════════════════════
#  SLIDE 3 — MODEL & APPROACH
# ════════════════════════════════════════════════════════════════
s3 = prs.slides.add_slide(prs.slide_layouts[6])
_add_bg(s3)

_text_box(s3, Inches(0.8), Inches(0.5), Inches(8), Inches(0.7),
          "Model & Approach", size=36, bold=True, colour=WHITE)
_accent_line(s3, Inches(0.8), Inches(1.25), Inches(1.2), GREEN)

_text_box(s3, Inches(0.8), Inches(1.5), Inches(11), Inches(0.5),
          "T-GCN: a Temporal Graph Convolutional Network that learns BOTH space and time",
          size=16, colour=LIGHT_GRAY)

# Left — Architecture
_rect(s3, Inches(0.8), Inches(2.3), Inches(5.8), Inches(4.7), BG_CARD)
_text_box(s3, Inches(1.1), Inches(2.5), Inches(5), Inches(0.4),
          "ARCHITECTURE", size=14, bold=True, colour=GREEN)

arch_bullets = [
    "GCN replaces linear layers inside GRU gates",
    "Graph convolution captures spatial neighbour effects",
    "GRU captures temporal load dynamics (multi-hour horizon)",
    "2-layer stacked T-GCN cells → dropout → FC output",
    "Input: (T, 123, 6)  →  Output: (123, 1) — next-step load per bus",
]
_bullet_list(s3, Inches(1.1), Inches(3.0), Inches(5.2), Inches(2.5),
             arch_bullets, size=14, colour=LIGHT_GRAY)

# Architecture diagram placeholder
_rect(s3, Inches(1.3), Inches(5.3), Inches(4.8), Inches(1.3), RGBColor(0x22, 0x25, 0x2B))
_text_box(s3, Inches(1.5), Inches(5.35), Inches(4.4), Inches(1.2),
          "Input (T,N,F) → [T-GCN Cell 1] → Dropout → [T-GCN Cell 2] → FC → (N,1)\n"
          "                    ↑ edge_index + edge_weight from grid graph",
          size=12, colour=LIGHT_GRAY, align=PP_ALIGN.CENTER)

# Right — Physics Loss + Decision Layer
_rect(s3, Inches(7.0), Inches(2.3), Inches(5.5), Inches(2.2), BG_CARD)
_accent_line(s3, Inches(7.0), Inches(2.3), Inches(5.5), AMBER)
_text_box(s3, Inches(7.3), Inches(2.5), Inches(5), Inches(0.4),
          "PHYSICS-INFORMED LOSS", size=14, bold=True, colour=AMBER)
phys_bullets = [
    "MSE on predicted vs actual load",
    "Thermal penalty: penalise predictions > bus kW limit",
    "Voltage proxy: high impedance × high flow = violation",
    "Total = MSE + 0.15 × (thermal + 0.1 × voltage)",
]
_bullet_list(s3, Inches(7.3), Inches(3.0), Inches(4.8), Inches(1.8),
             phys_bullets, size=13, colour=LIGHT_GRAY)

# Decision layer card
_rect(s3, Inches(7.0), Inches(4.8), Inches(5.5), Inches(2.2), BG_CARD)
_accent_line(s3, Inches(7.0), Inches(4.8), Inches(5.5), RED)
_text_box(s3, Inches(7.3), Inches(5.0), Inches(5), Inches(0.4),
          "DECISION LAYER (ALERTS)", size=14, bold=True, colour=RED)
dec_bullets = [
    "stress > 130 %  →  STORAGE DISPATCH (critical)",
    "stress > 110 %  →  DEMAND RESPONSE (warning)",
    "stress >  90 %  →  LOAD SHIFT (caution)",
    "else                →  MONITOR (normal)",
]
_bullet_list(s3, Inches(7.3), Inches(5.5), Inches(4.8), Inches(1.8),
             dec_bullets, size=13, colour=LIGHT_GRAY)


# ════════════════════════════════════════════════════════════════
#  SLIDE 4 — SCENARIOS & RESULTS
# ════════════════════════════════════════════════════════════════
s4 = prs.slides.add_slide(prs.slide_layouts[6])
_add_bg(s4)

_text_box(s4, Inches(0.8), Inches(0.5), Inches(8), Inches(0.7),
          "Scenarios & Results", size=36, bold=True, colour=WHITE)
_accent_line(s4, Inches(0.8), Inches(1.25), Inches(1.2), GREEN)

# Four scenario stat rows
scenarios = [
    ("BASELINE",           "88.7 MW",  "49 / 123", "219 %",  GREEN,  "Normal summer afternoon"),
    ("HEAT DOME JUL 2023", "151.1 MW", "75 / 123", "339 %",  AMBER,  "31-day extreme heat event"),
    ("EV SURGE 20 %",      "73.5 MW",  "65 / 123", "169 %",  ORANGE, "20 % EV penetration, 5–9 pm"),
    ("EV SURGE 40 %",      "84.5 MW",  "75 / 123", "200 %",  RED,    "40 % EV penetration, 5–9 pm"),
]

row_y = Inches(1.8)
row_h = Inches(1.15)
row_gap = Inches(0.15)

# Header row
headers = ["SCENARIO", "TOTAL LOAD", "BREACHED", "PEAK STRESS", "DESCRIPTION"]
hx = [Inches(0.8), Inches(4.2), Inches(6.0), Inches(7.8), Inches(9.6)]
hw = [Inches(3.2), Inches(1.6), Inches(1.6), Inches(1.6), Inches(3.2)]
for hdr, x, w in zip(headers, hx, hw):
    _text_box(s4, x, row_y - Inches(0.35), w, Inches(0.3),
              hdr, size=11, bold=True, colour=LIGHT_GRAY)

for i, (name, load, breach, stress, colour, desc) in enumerate(scenarios):
    y = row_y + i * (row_h + row_gap)
    _rect(s4, Inches(0.8), y, Inches(11.7), row_h, BG_CARD)
    # accent strip
    _rect(s4, Inches(0.8), y, Inches(0.08), row_h, colour)

    _text_box(s4, Inches(1.1), y + Inches(0.15), Inches(3), Inches(0.4),
              name, size=16, bold=True, colour=colour)
    _text_box(s4, Inches(4.2), y + Inches(0.15), Inches(1.5), Inches(0.4),
              load, size=16, bold=True, colour=WHITE)
    _text_box(s4, Inches(6.0), y + Inches(0.15), Inches(1.5), Inches(0.4),
              breach, size=16, bold=True, colour=WHITE)
    _text_box(s4, Inches(7.8), y + Inches(0.15), Inches(1.5), Inches(0.4),
              stress, size=16, bold=True, colour=colour)
    _text_box(s4, Inches(9.6), y + Inches(0.15), Inches(3), Inches(0.4),
              desc, size=13, colour=LIGHT_GRAY)

    # Sub-labels
    _text_box(s4, Inches(4.2), y + Inches(0.55), Inches(1.5), Inches(0.3),
              "network load", size=10, colour=LIGHT_GRAY)
    _text_box(s4, Inches(6.0), y + Inches(0.55), Inches(1.5), Inches(0.3),
              "feeders", size=10, colour=LIGHT_GRAY)
    _text_box(s4, Inches(7.8), y + Inches(0.55), Inches(1.5), Inches(0.3),
              "max bus", size=10, colour=LIGHT_GRAY)

# Model metrics
_rect(s4, Inches(0.8), Inches(6.7), Inches(11.7), Inches(0.55), TEAL_DARK)
_text_box(s4, Inches(1.0), Inches(6.73), Inches(11.3), Inches(0.5),
          "Model Accuracy  ·  MAE: 41.5 kW  ·  RMSE: 59.1 kW  ·  "
          "59 % of buses within 10 % error  ·  Inference: < 100 ms on CPU",
          size=13, bold=True, colour=WHITE, align=PP_ALIGN.CENTER)


# ════════════════════════════════════════════════════════════════
#  SLIDE 5 — IMPACT & WHY IT MATTERS
# ════════════════════════════════════════════════════════════════
s5 = prs.slides.add_slide(prs.slide_layouts[6])
_add_bg(s5)

_text_box(s5, Inches(0.8), Inches(0.5), Inches(8), Inches(0.7),
          "Impact & Why It Matters", size=36, bold=True, colour=WHITE)
_accent_line(s5, Inches(0.8), Inches(1.25), Inches(1.2), GREEN)

_text_box(s5, Inches(0.8), Inches(1.5), Inches(11), Inches(0.5),
          "GridSense AZ gives utility planners hour-ahead, feeder-level visibility — before the outage.",
          size=17, colour=LIGHT_GRAY)

# Three impact cards
impact_card_w = Inches(3.6)
impact_card_h = Inches(2.6)
impact_y = Inches(2.3)

# Card 1 — Operational
_rect(s5, Inches(0.8), impact_y, impact_card_w, impact_card_h, BG_CARD)
_accent_line(s5, Inches(0.8), impact_y, impact_card_w, GREEN)
_text_box(s5, Inches(1.1), impact_y + Inches(0.2), Inches(3), Inches(0.4),
          "FOR OPERATORS", size=14, bold=True, colour=GREEN)
op_bullets = [
    "48-hour advance warning of feeder stress",
    "Automated action recommendations per bus",
    "Prioritised dispatch: storage → DR → load shift",
]
_bullet_list(s5, Inches(1.1), impact_y + Inches(0.7), Inches(3.2), Inches(1.8),
             op_bullets, size=14, colour=LIGHT_GRAY)

# Card 2 — Financial
_rect(s5, Inches(4.8), impact_y, impact_card_w, impact_card_h, BG_CARD)
_accent_line(s5, Inches(4.8), impact_y, impact_card_w, AMBER)
_text_box(s5, Inches(5.1), impact_y + Inches(0.2), Inches(3), Inches(0.4),
          "FOR THE BOTTOM LINE", size=14, bold=True, colour=AMBER)
fin_bullets = [
    "Avoid costly emergency generation dispatch",
    "Extend transformer life with proactive de-loading",
    "Defer capital upgrades with smarter load management",
]
_bullet_list(s5, Inches(5.1), impact_y + Inches(0.7), Inches(3.2), Inches(1.8),
             fin_bullets, size=14, colour=LIGHT_GRAY)

# Card 3 — Community
_rect(s5, Inches(8.8), impact_y, impact_card_w, impact_card_h, BG_CARD)
_accent_line(s5, Inches(8.8), impact_y, impact_card_w, RED)
_text_box(s5, Inches(9.1), impact_y + Inches(0.2), Inches(3), Inches(0.4),
          "FOR COMMUNITIES", size=14, bold=True, colour=RED)
com_bullets = [
    "Fewer blackouts during deadly AZ heat waves",
    "Equitable grid: identify underserved feeders first",
    "Future-proof for EV adoption & electrification",
]
_bullet_list(s5, Inches(9.1), impact_y + Inches(0.7), Inches(3.2), Inches(1.8),
             com_bullets, size=14, colour=LIGHT_GRAY)

# Tech stack bar
_rect(s5, Inches(0.8), Inches(5.2), Inches(11.7), Inches(0.5), BG_CARD)
_text_box(s5, Inches(1.0), Inches(5.22), Inches(11.3), Inches(0.45),
          "Tech Stack:   PyTorch  ·  PyG (Graph Neural Networks)  ·  FastAPI  ·  "
          "React + TypeScript  ·  Leaflet Maps  ·  Recharts",
          size=12, colour=LIGHT_GRAY, align=PP_ALIGN.CENTER)

# CTA / closing
_rect(s5, Inches(2.5), Inches(6.0), Inches(8.3), Inches(1.1), TEAL_DARK)
_text_box(s5, Inches(2.8), Inches(6.05), Inches(7.7), Inches(0.5),
          "GridSense AZ", size=30, bold=True, colour=WHITE, align=PP_ALIGN.CENTER)
_text_box(s5, Inches(2.8), Inches(6.6), Inches(7.7), Inches(0.4),
          "See the stress before the outage.  |  Physics-informed AI for the grid of tomorrow.",
          size=14, colour=LIGHT_GRAY, align=PP_ALIGN.CENTER)


# ── save ────────────────────────────────────────────────────────
out_path = Path(__file__).resolve().parent.parent / "GridSense_AZ_Pitch.pptx"
prs.save(str(out_path))
print(f"✓ Saved: {out_path}")
