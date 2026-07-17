"""
pptx_export.py
------------------------------------------------------------------------
Builds a static .pptx backup deck that mirrors the live Streamlit
"slides" exactly -- same numbers, same charts (reusing plots.py) -- so
that if the live demo dies mid-class, the presenter can flip to this
file and keep going without missing a beat.

Uses python-pptx (per the course requirement), not a templating engine,
so it has zero dependency beyond what's already in requirements.txt.
"""

from io import BytesIO

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from PIL import Image

import plots as pl
import sim_core as sc

# ---- palette (matches plots.py) ----
NAVY = RGBColor(0x16, 0x21, 0x38)
INK = RGBColor(0x1a, 0x1a, 0x2e)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
MUTED = RGBColor(0x5a, 0x5a, 0x6a)
STRICT = RGBColor(0xc0, 0x39, 0x2b)
REFORM = RGBColor(0x29, 0x80, 0xb9)
WELFARE = RGBColor(0x27, 0xae, 0x60)
ACCENT = RGBColor(0x8e, 0x44, 0xad)
PALE_CARD = RGBColor(0xf4, 0xf6, 0xf9)

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)
FONT = "Calibri"


# ---------------------------------------------------------------- helpers

def _blank_slide(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def _bg(slide, rgb):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb


def _textbox(slide, left, top, width, height, text, size=18, bold=False,
             color=INK, align=PP_ALIGN.LEFT, italic=False, anchor=None):
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.word_wrap = True
    if anchor is not None:
        tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    run.font.name = FONT
    return tb


def _bullets(slide, left, top, width, height, items, size=17, color=INK,
             space_after=12, bold_first_words=None):
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        run = p.add_run()
        run.text = f"\u2022  {item}"
        run.font.size = Pt(size)
        run.font.color.rgb = color
        run.font.name = FONT
    return tb


def _card(slide, left, top, width, height, fill=PALE_CARD, line=None):
    shp = slide.shapes.add_shape(1, left, top, width, height)  # 1 = RECTANGLE
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(1)
    shp.shadow.inherit = False
    return shp


def _picture_from_fig(slide, fig, left, top, max_w, max_h, dpi=200):
    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, bbox_inches="tight", transparent=True)
    buf.seek(0)
    im = Image.open(buf)
    w_px, h_px = im.size
    aspect = h_px / w_px
    width = max_w
    height = int(width * aspect)
    if height > max_h:
        height = max_h
        width = int(height / aspect)
    left_adj = left + (max_w - width) // 2
    top_adj = top + (max_h - height) // 2
    buf.seek(0)
    slide.shapes.add_picture(buf, left_adj, top_adj, width=width, height=height)
    import matplotlib.pyplot as plt
    plt.close(fig)


def _footer(slide, text):
    _textbox(slide, Inches(0.5), Inches(7.08), Inches(9), Inches(0.35), text,
              size=10.5, color=MUTED)


def _kicker_title(slide, kicker, title, kicker_color=ACCENT):
    _textbox(slide, Inches(0.6), Inches(0.35), Inches(11), Inches(0.4), kicker.upper(),
              size=13, bold=True, color=kicker_color)
    _textbox(slide, Inches(0.6), Inches(0.68), Inches(12), Inches(0.9), title,
              size=30, bold=True, color=INK)


# ---------------------------------------------------------------- slides

def slide_title(prs, course_name, presenter_name, teaser_fig):
    s = _blank_slide(prs)
    _bg(s, NAVY)
    _textbox(s, Inches(0.9), Inches(1.5), Inches(7.2), Inches(0.5),
              (course_name or "Structural I.O. / Game Theory").upper(), size=15, bold=True, color=REFORM)
    _textbox(s, Inches(0.9), Inches(2.05), Inches(9.5), Inches(2.0),
              "Entry, Competition & Licensing Policy\nin Indian Pharmacy Markets",
              size=36, bold=True, color=WHITE)
    _textbox(s, Inches(0.9), Inches(4.15), Inches(9.0), Inches(0.9),
              "Can a government predict how firms will respond to regulation \u2014 and choose "
              "the licensing rule that serves patients best?",
              size=17, italic=True, color=RGBColor(0xcf, 0xd8, 0xe8))
    _textbox(s, Inches(0.9), Inches(6.55), Inches(6), Inches(0.5), presenter_name or "", size=14, color=RGBColor(0xaa,0xb8,0xcc))
    if teaser_fig is not None:
        _picture_from_fig(s, teaser_fig, Inches(8.6), Inches(1.5), Inches(4.1), Inches(4.6))
    return s


def slide_question(prs):
    s = _blank_slide(prs)
    _bg(s, WHITE)
    _kicker_title(s, "The Question", "Should India loosen pharmacy licensing rules?")
    _textbox(s, Inches(0.6), Inches(1.75), Inches(11.5), Inches(1.4),
              "Current PCI-style norms (strict floor-area, staffing, and clustering rules) vs. a "
              "Jan Aushadhi-style reform (lower compliance cost for generic outlets).",
              size=18, color=MUTED)
    _bullets(s, Inches(0.7), Inches(3.15), Inches(11), Inches(3.2), [
        "Stricter licensing raises the fixed cost of opening a pharmacy \u2192 fewer entrants, but tighter oversight.",
        "Looser licensing lowers that cost \u2192 more access, but a higher risk of under-monitored, low-quality outlets.",
        "A regulator has to pick a stringency level \u2014 this project asks what that choice should be, and shows it can be estimated from data on how many pharmacies actually open.",
    ], size=19, space_after=22)
    _footer(s, "Structural entry model \u2022 Bresnahan & Reiss (1991) style \u2022 Stackelberg government-firm game")
    return s


def slide_model(prs, a, b, c, cournot_fig):
    s = _blank_slide(prs)
    _bg(s, WHITE)
    _kicker_title(s, "The Economic Model", "Firms compete \u00e0 la Cournot in every town")
    eq1 = pl.fig_equation(r"$p = a - b \cdot Q$", figsize=(4.6, 0.8), fontsize=22)
    eq2 = pl.fig_equation(r"$v(n) = \dfrac{(a-c)^2}{b\,(n+1)^2}$", figsize=(4.6, 1.0), fontsize=22)
    eq3 = pl.fig_equation(r"$\Pi(n) = S_m \cdot v(n) - \left[F_0 + \delta(n-1) + \gamma x_m + \varepsilon_m\right]$",
                           figsize=(6.6, 0.9), fontsize=19)
    _picture_from_fig(s, eq1, Inches(0.6), Inches(1.75), Inches(4.9), Inches(0.9))
    _textbox(s, Inches(0.6), Inches(2.62), Inches(5.6), Inches(0.5),
              "Demand falls as total quantity Q rises.", size=13.5, color=MUTED, italic=True)
    _picture_from_fig(s, eq2, Inches(0.6), Inches(3.15), Inches(4.9), Inches(1.05))
    _textbox(s, Inches(0.6), Inches(4.2), Inches(5.6), Inches(0.55),
              "Variable profit per firm shrinks as more firms (n) enter.", size=13.5, color=MUTED, italic=True)
    _picture_from_fig(s, eq3, Inches(0.6), Inches(4.75), Inches(6.6), Inches(0.95))
    _textbox(s, Inches(0.6), Inches(5.75), Inches(5.9), Inches(0.7),
              "A firm enters town m only while its net profit stays non-negative.", size=13.5, color=MUTED, italic=True)
    _picture_from_fig(s, cournot_fig, Inches(7.5), Inches(1.75), Inches(5.2), Inches(4.9))
    _footer(s, f"Calibration shown: a={a:g}, b={b:g}, c={c:g}")
    return s


def slide_game_theory(prs, diagram_fig):
    s = _blank_slide(prs)
    _bg(s, WHITE)
    _kicker_title(s, "The Game Theory Layer", "Two nested games, one policy problem")
    _picture_from_fig(s, diagram_fig, Inches(0.9), Inches(1.85), Inches(11.5), Inches(3.1))
    _bullets(s, Inches(0.9), Inches(5.1), Inches(11.3), Inches(1.9), [
        "Firms vs. firms (Cournot): within a town, pharmacies are quantity-setters; profit per firm falls as rivals enter, so entry is a free-entry Nash equilibrium.",
        "Government vs. firms (Stackelberg): the regulator moves first, setting stringency \u03c4; firms then play the Cournot-entry game taking F0(\u03c4) as given.",
    ], size=16.5, space_after=14)
    _footer(s, "The government must anticipate firms' equilibrium response before choosing its policy.")
    return s


def slide_live_sim(prs, tau, F0_tau, avg_ph, access, oversight, welfare, map_fig):
    s = _blank_slide(prs)
    _bg(s, WHITE)
    _kicker_title(s, "Live Simulation \u2014 Snapshot", f"Stringency \u03c4 = {tau:.2f}   \u2192   F0(\u03c4) = {F0_tau:.2f}")
    _picture_from_fig(s, map_fig, Inches(0.5), Inches(1.7), Inches(7.3), Inches(5.1))

    cards = [
        ("Avg. pharmacies / town", f"{avg_ph:.2f}", REFORM),
        ("Access score", f"{access:.3f}", WELFARE),
        ("Oversight risk score", f"{oversight:.3f}", STRICT),
        ("Government welfare", f"{welfare:.3f}", ACCENT),
    ]
    x0, y0, w, h, gap = Inches(8.1), Inches(1.9), Inches(4.6), Inches(1.05), Inches(0.28)
    for i, (label, val, color) in enumerate(cards):
        top = y0 + i * (h + gap)
        _card(s, x0, top, w, h)
        _textbox(s, x0 + Inches(0.25), top + Inches(0.12), w - Inches(0.5), Inches(0.35), label,
                  size=13, color=MUTED)
        _textbox(s, x0 + Inches(0.25), top + Inches(0.42), w - Inches(0.5), Inches(0.6), val,
                  size=26, bold=True, color=color)
    _footer(s, "This snapshot reflects the parameters active in the app at export time \u2014 re-export any time to refresh it.")
    return s


def slide_estimation(prs, p, est_strict, est_reform, comparison_fig):
    s = _blank_slide(prs)
    _bg(s, WHITE)
    _kicker_title(s, "The Estimation \u201cReveal\u201d", "Can we recover the truth from entry counts alone?")
    _picture_from_fig(s, comparison_fig, Inches(0.6), Inches(1.7), Inches(6.0), Inches(4.6))

    rows = [
        ("F0 (strict)", p.F0_strict, est_strict["F0_hat"]),
        ("F0 (reform)", p.F0_reform, est_reform["F0_hat"]),
        ("delta (congestion)", p.delta, est_strict["delta_hat"]),
        ("gamma (remoteness)", p.gamma, est_strict["gamma_hat"]),
    ]
    left, top = Inches(7.0), Inches(1.9)
    col_w = [Inches(3.3), Inches(1.7), Inches(1.9)]
    headers = ["Parameter", "True", "MLE estimate"]
    _card(s, left, top, sum(col_w, Emu(0)), Inches(0.55), fill=NAVY)
    cx = left
    for htext, w in zip(headers, col_w):
        _textbox(s, cx + Inches(0.15), top + Inches(0.1), w - Inches(0.2), Inches(0.4), htext,
                  size=14, bold=True, color=WHITE)
        cx += w
    row_h = Inches(0.62)
    for i, (name, true_v, est_v) in enumerate(rows):
        rtop = top + Inches(0.55) + i * row_h
        fill = WHITE if i % 2 == 0 else PALE_CARD
        _card(s, left, rtop, sum(col_w, Emu(0)), row_h, fill=fill)
        close = abs(true_v - est_v) < 0.6
        vals = [name, f"{true_v:.2f}", (f"\u2713 " if close else "") + f"{est_v:.2f}"]
        colors = [INK, MUTED, WELFARE if close else STRICT]
        cx = left
        for v, w, col in zip(vals, col_w, colors):
            _textbox(s, cx + Inches(0.15), rtop + Inches(0.12), w - Inches(0.2), Inches(0.4), v,
                      size=13.5, color=col, bold=(col != INK and col != MUTED))
            cx += w
    _bullets(s, Inches(7.0), Inches(5.1), Inches(5.6), Inches(1.8), [
        "Only (town size, remoteness, firm count) were used \u2014 no price or profit data.",
        "Close recovery of F0 across both regimes is the identification \u201cproof.\u201d",
    ], size=14.5, space_after=10)
    _footer(s, "Maximum likelihood, ordered-probit-style entry-threshold model (Bresnahan & Reiss, 1991)")
    return s


def slide_policy(prs, welfare_fig, access_fig, tau_star):
    s = _blank_slide(prs)
    _bg(s, WHITE)
    _kicker_title(s, "Policy Optimization", f"The regulator's best stringency: \u03c4* = {tau_star:.2f}")
    _picture_from_fig(s, welfare_fig, Inches(0.5), Inches(1.75), Inches(6.2), Inches(4.5))
    _picture_from_fig(s, access_fig, Inches(6.9), Inches(1.75), Inches(6.0), Inches(4.5))
    _bullets(s, Inches(0.7), Inches(6.35), Inches(11.5), Inches(0.9), [
        "Welfare peaks at an interior \u03c4* \u2014 neither full deregulation nor the current strict regime maximizes it.",
    ], size=15.5)
    _footer(s, "W(\u03c4) = w1\u00b7access(\u03c4) \u2212 w2\u00b7congestion(\u03c4) \u2212 w3\u00b7quality-risk(\u03c4)")
    return s


def slide_conclusion(prs):
    s = _blank_slide(prs)
    _bg(s, NAVY)
    _textbox(s, Inches(0.6), Inches(0.5), Inches(11), Inches(0.4), "CONCLUSION & REAL-WORLD EXTENSION",
              size=15, bold=True, color=REFORM)
    _textbox(s, Inches(0.6), Inches(0.95), Inches(11.5), Inches(0.9),
              "From simulation to a real policy brief", size=28, bold=True, color=WHITE)
    _bullets(s, Inches(0.7), Inches(2.1), Inches(11.5), Inches(3.0), [
        "Replace simulated entry counts with real data: Economic Census / ASI establishment counts, Census town population, and PCI state-level registration data.",
        "Add Jan Aushadhi Kendra counts (Pharmaceuticals & Medical Devices Bureau of India) and GST input-tax-credit rules for a richer fixed-cost model.",
        "Extend the Cournot stage to a conduct-parameter model if price data becomes available (new empirical I.O.).",
        "Re-run the government's optimization under different access-vs-risk weights (w1/w2/w3) as a sensitivity check.",
    ], size=17, color=RGBColor(0xe4, 0xe9, 0xf2), space_after=18)
    _textbox(s, Inches(0.7), Inches(6.35), Inches(11.5), Inches(0.8),
              "Takeaway: licensing reform that\u2019s too aggressive is a data-driven -- not just an ideological -- question.",
              size=16, italic=True, color=WELFARE)
    return s


# ---------------------------------------------------------------- build

def build_pptx(out_path, p: sc.Params, results: dict, current_tau: float,
                course_name: str = "", presenter_name: str = ""):
    """Regenerates the full backup deck from whatever parameter values and
    results dict are currently active in the app. `results` is the dict
    returned by sim_core.run_full_pipeline(p)."""
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    df_base = results["df_base"]
    snap = sc.quick_snapshot(p, current_tau, df_base)

    teaser_fig = pl.fig_town_map_static(df_base, snap["n_eq"], current_tau, snap["F0_tau"])
    slide_title(prs, course_name, presenter_name, teaser_fig)

    slide_question(prs)

    cournot_fig = pl.fig_cournot_minidemo(3, p.a, p.b, p.c, p.n_max)
    slide_model(prs, p.a, p.b, p.c, cournot_fig)

    diagram_fig = pl.fig_game_theory_diagram()
    slide_game_theory(prs, diagram_fig)

    map_fig = pl.fig_town_map_static(df_base, snap["n_eq"], current_tau, snap["F0_tau"])
    slide_live_sim(prs, current_tau, snap["F0_tau"], snap["avg_pharmacies"], snap["access"],
                    snap["oversight_risk"], snap["welfare"], map_fig)

    comparison_fig = pl.fig_estimation_comparison(
        p.F0_strict, results["est_strict"]["F0_hat"], p.F0_reform, results["est_reform"]["F0_hat"])
    slide_estimation(prs, p, results["est_strict"], results["est_reform"], comparison_fig)

    welfare_fig = pl.fig_welfare_curve(results["taus"], results["welfare_curve"], results["tau_star"])
    access_fig = pl.fig_access_oversupply(results["taus"], results["access_curve"], results["oversupply_curve"])
    slide_policy(prs, welfare_fig, access_fig, results["tau_star"])

    slide_conclusion(prs)

    prs.save(out_path)
    return out_path
