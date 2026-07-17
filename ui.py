"""
ui.py
------------------------------------------------------------------------
Presentation-layer helpers for app.py: the projector-friendly CSS theme,
the Hayday-style town-tile map, and the estimation "reveal" card grid.
None of this touches the economics -- it only renders numbers that
sim_core.py already computed.
"""

import html as _html

CSS = """
<style>
/* ---- projector-friendly base sizing ---- */
section.main > div.block-container {
    padding-top: 1.6rem;
    max-width: 1300px;
}
html, body, [class*="css"]  { font-size: 17px; }
h1 { font-size: 2.35rem !important; }
h2 { font-size: 1.7rem !important; }
h3 { font-size: 1.32rem !important; }
p, li { font-size: 1.05rem; line-height: 1.55; }

/* ---- sidebar ---- */
section[data-testid="stSidebar"] { width: 340px !important; }
section[data-testid="stSidebar"] .block-container { padding-top: 1rem; }

/* ---- HUD metric cards ---- */
div[data-testid="stMetric"] {
    background: #ffffff;
    border: 1px solid #e6e9ee;
    border-bottom: 4px solid var(--hud-accent, #2980b9);
    border-radius: 12px;
    padding: 0.9rem 1rem 0.7rem 1rem;
    box-shadow: 0 2px 6px rgba(20,30,50,0.06);
}
div[data-testid="stMetricLabel"] { font-size: 0.92rem !important; color: #5a5a6a; }
div[data-testid="stMetricValue"] { font-size: 1.9rem !important; }

/* ---- town map ---- */
.town-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(96px, 1fr));
    gap: 8px;
    max-height: 480px;
    overflow-y: auto;
    padding: 12px;
    background: #f6f8fb;
    border: 1px solid #e2e6ec;
    border-radius: 14px;
}
.town-tile {
    border: 2px solid #ccc;
    border-radius: 10px;
    padding: 7px 4px 6px 4px;
    text-align: center;
    box-shadow: 0 1px 3px rgba(0,0,0,0.06);
    transition: transform 0.18s ease, box-shadow 0.18s ease;
}
.town-tile:hover { transform: translateY(-2px) scale(1.04); box-shadow: 0 4px 10px rgba(0,0,0,0.12); }
.tile-icon { font-size: 1.35rem; line-height: 1; }
.tile-pills { font-size: 0.92rem; letter-spacing: -1px; margin: 3px 0 2px 0; min-height: 1.1em; }
.tile-pop { font-size: 0.68rem; color: #56606e; font-weight: 600; }
.map-legend { display:flex; gap:16px; flex-wrap:wrap; margin: 6px 0 12px 0; font-size:0.85rem; color:#444;}
.map-legend span.swatch { display:inline-block; width:12px; height:12px; border-radius:3px; margin-right:5px; vertical-align:middle; }

/* ---- estimation reveal cards ---- */
.reveal-grid { display:grid; grid-template-columns: repeat(auto-fit, minmax(230px,1fr)); gap:14px; margin-top:10px;}
.reveal-card { border-radius:14px; padding:16px 18px; border:1px solid #e2e6ec; background:#fff; box-shadow:0 2px 6px rgba(20,30,50,0.05);}
.reveal-card.close { background:#f0faf3; border-color:#bfe8cc; }
.reveal-card .rlabel { font-size:0.85rem; color:#5a5a6a; font-weight:600; text-transform:uppercase; letter-spacing:0.03em;}
.reveal-card .rrow { display:flex; justify-content:space-between; align-items:baseline; margin-top:8px;}
.reveal-card .rtrue { font-size:1.05rem; color:#556; }
.reveal-card .rest { font-size:1.55rem; font-weight:700; }
.reveal-card .rest.match { color:#219150; }
.reveal-card .rest.off { color:#c0392b; }
.reveal-check { font-size:1.15rem; margin-left:6px; }
</style>
"""


TIERS = [
    (0, 0, "#f1f2f4", "#a9adb4", "no pharmacies (desert)"),
    (1, 2, "#fff7e2", "#d9a520", "sparse (1-2)"),
    (3, 4, "#e9f8ee", "#27ae60", "healthy (3-4)"),
    (5, 6, "#e3f5ee", "#0e8f4f", "thriving (5-6)"),
    (7, 99, "#f3ecf9", "#8e44ad", "crowded / oversight risk (7+)"),
]


def _tier_for_n(n):
    for lo, hi, bg, border, _label in TIERS:
        if lo <= n <= hi:
            return bg, border
    return TIERS[-1][2], TIERS[-1][3]


def _pop_icon(pop_000s):
    if pop_000s < 15:
        return "\U0001F3E1"  # house
    if pop_000s < 50:
        return "\U0001F3D8\uFE0F"  # houses
    return "\U0001F3D9\uFE0F"  # cityscape


def map_legend_html():
    swatches = "".join(
        f'<span><span class="swatch" style="background:{bg};border:1px solid {border};"></span>{_html.escape(label)}</span>'
        for _, _, bg, border, label in TIERS
    )
    return f'<div class="map-legend">{swatches}</div>'


def town_map_html(df_base, n_eq, max_tiles=350):
    """Returns (html_string, shown_count, total_count). Sorted by
    population (largest first) so the map reads like a real settlement
    hierarchy; capped at max_tiles so huge M values stay responsive."""
    df = df_base.copy()
    df["n_eq"] = n_eq
    df = df.sort_values("population_000s", ascending=False)
    total = len(df)
    if total > max_tiles:
        df = df.head(max_tiles)
    tiles = []
    for _, r in df.iterrows():
        n = int(r["n_eq"])
        bg, border = _tier_for_n(n)
        icon = _pop_icon(r["population_000s"])
        pills = "\U0001F48A" * min(n, 8) if n > 0 else "\u2014"
        title = f"Town {int(r['town'])}: {r['population_000s']:.0f}k residents, {n} pharmacies"
        tiles.append(
            f'<div class="town-tile" style="background:{bg};border-color:{border};" title="{_html.escape(title)}">'
            f'<div class="tile-icon">{icon}</div>'
            f'<div class="tile-pills">{pills}</div>'
            f'<div class="tile-pop">{r["population_000s"]:.0f}k</div>'
            f'</div>'
        )
    return f'<div class="town-grid">{"".join(tiles)}</div>', min(total, max_tiles), total


def estimation_reveal_html(rows, tolerance=0.6):
    """rows: list of (label, true_value, est_value, fmt) tuples."""
    cards = []
    for label, true_v, est_v, fmt in rows:
        close = abs(true_v - est_v) <= tolerance
        cls = "close" if close else ""
        check = '<span class="reveal-check">\u2705</span>' if close else '<span class="reveal-check">\u2013</span>'
        est_cls = "match" if close else "off"
        cards.append(
            f'<div class="reveal-card {cls}">'
            f'<div class="rlabel">{_html.escape(label)}</div>'
            f'<div class="rrow"><span class="rtrue">true: {fmt.format(true_v)}</span>'
            f'<span class="rest {est_cls}">{fmt.format(est_v)}{check}</span></div>'
            f'</div>'
        )
    return f'<div class="reveal-grid">{"".join(cards)}</div>'
