# Entry, Competition & Licensing Policy in Indian Pharmacy Markets
### A Streamlit app that *is* the classroom presentation

This turns your `simulation.py` model into one seamless, gamified
Streamlit portal: sidebar navigation acts as slide navigation, and the
"Live Simulation" slide is a Hayday-style town map that reacts to
sliders in real time. Nothing about the economics was re-derived — the
demand system, the Cournot profit formula, the MLE likelihood, and the
government's welfare objective are copied unchanged into `sim_core.py`;
only the module-level constants became slider-driven arguments.

## 1. Setup (one-time)

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

That's the full dependency list — `streamlit`, `numpy`, `pandas`,
`scipy`, `matplotlib`, `python-pptx`, `Pillow`. No API keys, no
internet calls anywhere in the app: every icon on the map is a Unicode
emoji, every chart is matplotlib, and the equations are rendered with
Streamlit's built-in `st.latex` (MathJax, bundled with Streamlit) /
matplotlib mathtext (bundled with matplotlib) — nothing is fetched from
the network at runtime. **You can run this on a plane with no wifi.**

## 2. Run it

```bash
streamlit run app.py
```

It opens at `http://localhost:8501`. Project that URL in class.

## 3. Files

| File | What it is |
|---|---|
| `app.py` | The Streamlit app — all 8 "slides," sidebar nav, sliders, HUD, map, and the PPTX-export button. |
| `sim_core.py` | The economics, verbatim from `simulation.py`, parameterized so sliders can drive it. `run_full_pipeline(p)` with default `p = Params()` reproduces your original `summary.txt` numbers exactly (verified: F0_hat, tau*, entry thresholds all match to full float precision). |
| `plots.py` | Every matplotlib chart, shared by the live app and the PPTX export so they always agree. |
| `ui.py` | The CSS theme, the HTML town-tile map, and the estimation "reveal" card grid. |
| `pptx_export.py` | Builds the backup `.pptx` deck (via `python-pptx`) from whatever parameters are live in the app. |
| `requirements.txt` | Pip install list (above). |

## 4. How the 8 "slides" work

Sidebar radio buttons move between:

1. **Title** — project title + a live map thumbnail.
2. **The Question** — the PCI-strict vs. Jan-Aushadhi-reform framing.
3. **The Economic Model** — Cournot equations (`st.latex`) + a mini interactive demo (drag `n`, watch profit per firm fall).
4. **The Game Theory Layer** — a matplotlib diagram of the Stackelberg government → Cournot firms structure.
5. **🎮 Live Simulation** — the main event: a τ (stringency) slider, a HUD (avg. pharmacies / access / oversight risk / welfare) that updates *before* you click anything, a Hayday-style map of towns with pharmacy emoji, and a **Run Simulation** button that plays out a staged status log (generate towns → solve Cournot → MLE → optimize) for dramatic effect, then unlocks the next two slides.
6. **Estimation Reveal** — true vs. MLE-recovered parameters as green-highlighted "reveal" cards, plus the entry-threshold chart.
7. **Policy Optimization** — the welfare curve over τ with τ* marked, and a "guess the regulator's policy" mini-game.
8. **Conclusion** — the real-data extension bullets (Economic Census, PCI registrations, Jan Aushadhi Kendra data).

All parameter sliders — `a, b, c, F0_strict, F0_reform, δ, γ, σ, M`,
population range, `w1/w2/w3`, and the τ search range — live in the
sidebar under collapsible sections, so they don't clutter the
non-simulation slides but are always one click away. A **🎲 Shuffle
towns** button redraws a fresh random set of towns (new seed); **↩️
Reset all** restores every slider to the values in your original
`simulation.py`.

## 5. Performance

The full simulate → estimate → optimize pipeline (250 towns × 2 regimes
× MLE × a 25-point welfare curve with 15 repetitions each) runs in
roughly 2–4 seconds on a normal laptop — comfortably under the 10-second
bar for a live class. The HUD and map, which don't run the MLE step,
update in well under 100ms as you drag the τ slider.

## 6. Edge cases

If you push sliders to extremes (e.g. `a ≈ c`, or `F0` far above any
achievable profit), every town ends up with zero pharmacies. The app
won't crash — the HUD shows 0s, the map turns into a grid of "desert"
tiles, and you'll see an on-screen nudge to pull the sliders back
toward the middle. If the pipeline still throws an unexpected error at
some extreme combination, you'll get a friendly on-screen message
instead of a stack trace.

## 7. Exporting the backup deck

Click **📤 Export current results to PPTX** in the sidebar at any time.
It reruns the pipeline at whatever parameters are currently set,
rebuilds every chart with `plots.py` (the same functions the live app
uses), and gives you a **⬇️ Download .pptx** button. Fill in "Course /
project label" and "Your name" in the sidebar first if you want them on
the title slide. Keep this file on a USB stick as your fallback if the
live demo dies mid-class.

## 8. A note on the design choices

- The map is capped at the 350 largest towns for readability if you
  push `M` above that — a caption tells you when it's truncated.
- Colors and tiers on the map (desert / sparse / healthy / thriving /
  crowded) are keyed to the same congestion cap (`n > 6`) the welfare
  function already penalizes, so the visual language matches the model.
- The HUD numbers before you click "Run" are a cheap, no-MLE snapshot
  (`sim_core.quick_snapshot`) — the MLE estimation and welfare curve
  only run on "Run Simulation" or when you visit the Estimation/Policy
  slides, since MLE is the one genuinely non-trivial cost in the
  pipeline.
