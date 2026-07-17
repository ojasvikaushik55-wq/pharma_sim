"""
app.py
------------------------------------------------------------------------
Entry, Competition & Licensing Policy in Indian Pharmacy Markets
A single Streamlit app that IS the classroom presentation: sidebar
navigation acts as slide navigation, the "Live Simulation" slide is a
Hayday-style town map that reacts to sliders in real time, and every
number on screen doubles as a live teaching prop.

Run with:  streamlit run app.py

All of the underlying economics (demand, Cournot profit, the MLE
likelihood, the government's welfare objective) live untouched in
sim_core.py -- this file is purely presentation and interaction.
"""

import os
import time
import tempfile
from dataclasses import asdict

import numpy as np
import matplotlib.pyplot as plt
import streamlit as st

import sim_core as sc
import plots as pl
import ui
import pptx_export as pe

# ------------------------------------------------------------------ setup

DEFAULTS = asdict(sc.Params())
FIELDS = list(DEFAULTS.keys())  # a,b,c,delta,gamma,sigma,M,F0_strict,F0_reform,w1,w2,w3,pop_min,pop_max,pop_median,pop_spread,seed,n_max

PAGES = [
    "1 \u00b7 Title",
    "2 \u00b7 The Question",
    "3 \u00b7 The Economic Model",
    "4 \u00b7 Game Theory Layer",
    "5 \u00b7 \U0001F3AE Live Simulation",
    "6 \u00b7 Estimation Reveal",
    "7 \u00b7 Policy Optimization",
    "8 \u00b7 Conclusion",
]

WIDGET_RESET_KEYS = FIELDS + ["pop_range", "tau_grid_range", "tau", "cournot_n_demo", "tau_guess", "reveal_tau_star"]


def show_fig(container, fig, **kw):
    kw.setdefault("use_container_width", True)
    container.pyplot(fig, **kw)
    plt.close(fig)


def init_session_state():
    for f in FIELDS:
        st.session_state.setdefault(f, DEFAULTS[f])
    st.session_state.setdefault("pop_range", (DEFAULTS["pop_min"], DEFAULTS["pop_max"]))
    st.session_state.setdefault("tau_grid_range", (0.0, 1.0))
    st.session_state.setdefault("tau", 0.5)
    st.session_state.setdefault("nav_page", PAGES[0])
    st.session_state.setdefault("course_name", "")
    st.session_state.setdefault("presenter_name", "")
    st.session_state.setdefault("results", None)
    st.session_state.setdefault("results_key", None)
    st.session_state.setdefault("pptx_ready", False)


def get_params() -> sc.Params:
    pop_min, pop_max = st.session_state["pop_range"]
    st.session_state["pop_min"] = float(pop_min)
    st.session_state["pop_max"] = float(pop_max)
    kwargs = {f: st.session_state[f] for f in FIELDS}
    return sc.Params(**kwargs)


# ------------------------------------------------------------- cached core

@st.cache_data(show_spinner=False)
def cached_towns_df(param_dict):
    p = sc.Params(**param_dict)
    df_base, _ = sc.make_towns(p)
    return df_base


@st.cache_data(show_spinner=False)
def cached_quick_snapshot(param_dict, tau):
    p = sc.Params(**param_dict)
    df_base = cached_towns_df(param_dict)
    return sc.quick_snapshot(p, tau, df_base)


@st.cache_data(show_spinner=False)
def cached_pipeline(param_dict, welfare_points, welfare_reps, tau_min, tau_max):
    p = sc.Params(**param_dict)
    return sc.run_full_pipeline(p, welfare_points=welfare_points, welfare_reps=welfare_reps,
                                 tau_min=tau_min, tau_max=tau_max)


def ensure_results(param_dict, tau_min, tau_max):
    return cached_pipeline(param_dict, 25, 15, tau_min, tau_max)


# ---------------------------------------------------------------- sidebar

def render_sidebar():
    st.sidebar.markdown("### \U0001F48A Pharmacy Policy Sim")
    st.sidebar.caption("Sidebar = slide navigation. Sliders drive the live simulation on every slide.")
    st.sidebar.radio("Navigate", PAGES, key="nav_page", label_visibility="collapsed")
    st.sidebar.divider()

    csa, csb = st.sidebar.columns(2)
    if csa.button("\U0001F3B2 Shuffle towns", use_container_width=True):
        st.session_state["seed"] = int(np.random.default_rng().integers(0, 1_000_000))
        st.rerun()
    if csb.button("\u21a9\ufe0f Reset all", use_container_width=True):
        for k in WIDGET_RESET_KEYS:
            if k in DEFAULTS:
                st.session_state[k] = DEFAULTS[k]
        st.session_state["pop_range"] = (DEFAULTS["pop_min"], DEFAULTS["pop_max"])
        st.session_state["tau_grid_range"] = (0.0, 1.0)
        st.session_state["tau"] = 0.5
        st.session_state["results"] = None
        st.session_state["results_key"] = None
        st.session_state["pptx_ready"] = False
        st.rerun()

    with st.sidebar.expander("Demand & cost (a, b, c)"):
        st.slider("a \u2014 demand intercept", 10.0, 25.0, key="a", step=0.5)
        st.slider("b \u2014 demand slope", 0.2, 3.0, key="b", step=0.1)
        st.slider("c \u2014 marginal cost", 5.0, 20.0, key="c", step=0.5)

    with st.sidebar.expander("Licensing / fixed cost"):
        st.slider("F0 \u2014 strict regime base fixed cost", 1.0, 12.0, key="F0_strict", step=0.25)
        st.slider("F0 \u2014 reform regime base fixed cost", 0.5, 10.0, key="F0_reform", step=0.25)
        st.slider("\u03b4 \u2014 fixed-cost congestion", 0.0, 1.5, key="delta", step=0.05)
        st.slider("\u03b3 \u2014 remoteness effect", -0.5, 1.0, key="gamma", step=0.02)
        st.slider("\u03c3 \u2014 cost-shock std dev", 0.2, 3.0, key="sigma", step=0.1)

    with st.sidebar.expander("Towns"):
        st.slider("M \u2014 number of towns", 50, 500, key="M", step=10)
        st.slider("Population range ('000s residents)", 1, 300, key="pop_range")
        st.slider("Typical town size ('000s, lognormal center)", 5, 100, key="pop_median")
        st.slider("Town-size spread (lognormal \u03c3)", 0.1, 1.5, key="pop_spread", step=0.05)

    with st.sidebar.expander("Government preferences (w1, w2, w3)"):
        st.slider("w1 \u2014 weight on access", 0.0, 20.0, key="w1", step=0.5)
        st.slider("w2 \u2014 weight on congestion cost", 0.0, 5.0, key="w2", step=0.1)
        st.slider("w3 \u2014 weight on quality / counterfeit risk", 0.0, 5.0, key="w3", step=0.1)

    with st.sidebar.expander("Welfare-curve \u03c4 range"):
        st.slider("Stringency range to search over", 0.0, 1.0, key="tau_grid_range", step=0.05)

    st.sidebar.divider()
    st.sidebar.text_input("Course / project label", key="course_name", placeholder="e.g. Applied Game Theory, Sem VI")
    st.sidebar.text_input("Your name", key="presenter_name", placeholder="e.g. Presented by A. Sharma")

    st.sidebar.divider()
    if st.sidebar.button("\U0001F4E4 Export current results to PPTX", use_container_width=True):
        try:
            with st.spinner("Building the backup slide deck\u2026"):
                p = get_params()
                pd_ = asdict(p)
                tau_min, tau_max = st.session_state["tau_grid_range"]
                results = ensure_results(pd_, tau_min, tau_max)
                out_path = os.path.join(tempfile.gettempdir(), "pharmacy_policy_backup_deck.pptx")
                pe.build_pptx(out_path, p, results, st.session_state["tau"],
                               st.session_state.get("course_name", ""), st.session_state.get("presenter_name", ""))
                with open(out_path, "rb") as fh:
                    st.session_state["pptx_bytes"] = fh.read()
                st.session_state["pptx_ready"] = True
        except Exception as e:
            st.sidebar.error(f"Couldn't build the deck ({e}). Try more moderate slider values.")

    if st.session_state.get("pptx_ready"):
        st.sidebar.download_button(
            "\u2b07\ufe0f Download .pptx", data=st.session_state["pptx_bytes"],
            file_name="pharmacy_policy_backup_deck.pptx",
            mime="application/vnd.openxmlformats-officedocument.presentationml.presentation",
            use_container_width=True,
        )


# ------------------------------------------------------------------ pages

def page_title():
    left, right = st.columns([1.3, 1])
    with left:
        st.markdown(f"##### {st.session_state.get('course_name') or 'Structural I.O. & Game Theory'}")
        st.title("Entry, Competition & Licensing Policy in Indian Pharmacy Markets")
        st.markdown("*Can a regulator predict how pharmacies will respond to licensing rules \u2014 "
                     "and choose the policy that serves patients best?*")
        if st.session_state.get("presenter_name"):
            st.caption(st.session_state["presenter_name"])
        st.info("Use the sidebar to move through this presentation like slides \u2014 every slider updates "
                "the simulation live, everywhere in the app.")
    with right:
        try:
            p = get_params()
            pd_ = asdict(p)
            df_base = cached_towns_df(pd_)
            snap = cached_quick_snapshot(pd_, st.session_state["tau"])
            fig = pl.fig_town_map_static(df_base, snap["n_eq"], st.session_state["tau"], snap["F0_tau"])
            show_fig(st, fig)
        except Exception:
            pass


def page_question():
    st.markdown("##### The Question")
    st.title("Should India loosen pharmacy licensing rules?")
    st.markdown("Two regimes: a **strict PCI-style** licensing regime (status quo) vs. a "
                "**Jan Aushadhi-style reform** with lower compliance costs for generic outlets.")
    st.markdown("""
- Stricter licensing raises the fixed cost of opening a pharmacy \u2192 fewer entrants, but tighter oversight of who sells medicine.
- Looser licensing lowers that cost \u2192 more access, but a higher risk of under-monitored, low-quality outlets.
- A regulator has to pick a stringency level somewhere between those extremes \u2014 this project asks **what that choice should be, and whether it can be backed by data on how many pharmacies actually open.**
""")


def page_model():
    st.markdown("##### The Economic Model")
    st.title("Firms compete \u00e0 la Cournot in every town")
    c1, c2 = st.columns([1, 1])
    with c1:
        st.latex(r"p = a - b \cdot Q")
        st.caption("Demand falls as total quantity Q rises.")
        st.latex(r"v(n) = \frac{(a-c)^2}{b\,(n+1)^2}")
        st.caption("Variable profit per firm shrinks as more firms (n) enter the town.")
        st.latex(r"\Pi(n) = S_m \cdot v(n) - \big[F_0 + \delta(n{-}1) + \gamma x_m + \varepsilon_m\big]")
        st.caption("A firm enters town m only while its expected net profit stays non-negative.")
        st.markdown("**Takeaway:** more entrants \u2192 smaller slice of the market each \u2192 entry "
                     "self-limits once profit hits zero.")
    with c2:
        p = get_params()
        n_demo = st.slider("Try it: number of competing firms (n)", 1, int(p.n_max), value=3, key="cournot_n_demo")
        show_fig(st, pl.fig_cournot_minidemo(n_demo, p.a, p.b, p.c, p.n_max))


def page_game_theory():
    st.markdown("##### The Game Theory Layer")
    st.title("Two nested games, one policy problem")
    show_fig(st, pl.fig_game_theory_diagram())
    st.markdown("""
- **Firms vs. firms (Cournot):** within a town, pharmacies are quantity-setters; profit per firm falls as rivals enter \u2014 a classic free-entry Nash equilibrium.
- **Government vs. firms (Stackelberg):** the regulator moves *first*, choosing licensing stringency \u03c4. Firms then play the Cournot-entry game taking the resulting fixed cost F0(\u03c4) as given.
- The government must **anticipate** how firms will respond before it picks \u03c4 \u2014 that anticipation is what makes it a Stackelberg game rather than a plain optimization.
""")


def page_live_sim():
    st.markdown("##### \U0001F3AE Live Simulation \u2014 The Main Event")
    st.title("Move the dial. Watch the towns respond.")

    p = get_params()
    pd_ = asdict(p)
    df_base = cached_towns_df(pd_)

    tau = st.slider(
        "\U0001F39A\ufe0f Licensing stringency \u03c4  (0 = liberal / Jan Aushadhi-style \u2026 1 = current strict PCI norms)",
        0.0, 1.0, key="tau", step=0.01,
    )
    try:
        snap = cached_quick_snapshot(pd_, tau)
    except Exception as e:
        st.error(f"Couldn't compute the map at these settings ({e}). Try more moderate slider values.")
        return

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Avg. pharmacies / town", f"{snap['avg_pharmacies']:.2f}")
    c2.metric("Access score", f"{snap['access']:.3f}")
    c3.metric("Oversight risk score", f"{snap['oversight_risk']:.3f}")
    c4.metric("Government welfare", f"{snap['welfare']:.3f}")
    st.caption(f"F0(\u03c4) = {snap['F0_tau']:.2f} \u2014 these update instantly as you move the slider, "
               "before you even click Run.")

    st.markdown(ui.map_legend_html(), unsafe_allow_html=True)
    map_html, shown, total = ui.town_map_html(df_base, snap["n_eq"])
    st.markdown(map_html, unsafe_allow_html=True)
    if shown < total:
        st.caption(f"Showing the {shown} largest of {total} towns (map capped for readability).")
    if snap["avg_pharmacies"] < 0.05:
        st.warning("Almost every town is a pharmacy desert at these settings \u2014 try lowering F0 or "
                   "pulling \u03c4 toward the liberal end.")

    st.divider()
    run_col, msg_col = st.columns([1, 3])
    run_clicked = run_col.button("\u25b6\ufe0f Run Simulation", type="primary", use_container_width=True,
                                  key="run_sim_button")
    if run_clicked:
        try:
            status = st.status("Running the full pipeline\u2026", expanded=True)
            status.write(f"Generating {p.M} synthetic Indian towns\u2026")
            time.sleep(0.3)
            status.write("Solving the Cournot entry equilibrium in every town\u2026")
            time.sleep(0.3)
            status.write("Estimating parameters via maximum likelihood (strict regime)\u2026")
            time.sleep(0.3)
            status.write("Estimating parameters via maximum likelihood (reform regime)\u2026")
            time.sleep(0.3)
            status.write("Optimizing the government's licensing policy over \u03c4\u2026")
            tau_min, tau_max = st.session_state["tau_grid_range"]
            results = cached_pipeline(pd_, 25, 15, tau_min, tau_max)
            time.sleep(0.2)
            status.update(label="Pipeline complete \u2705", state="complete", expanded=False)
            st.session_state["results"] = results
            st.session_state["results_key"] = pd_
            st.success(
                f"Done \u2014 recovered F0\u2248{results['est_strict']['F0_hat']:.2f} (strict) / "
                f"{results['est_reform']['F0_hat']:.2f} (reform); optimal \u03c4* = {results['tau_star']:.2f}. "
                "Head to the Estimation Reveal and Policy Optimization slides to see it."
            )
        except Exception as e:
            st.error(f"The simulation hit an edge case with the current settings ({e}). "
                     "Try pulling the sliders back toward the middle of their range and running again.")


def page_estimation():
    st.markdown("##### The Estimation \u201cReveal\u201d")
    st.title("Can we recover the truth from entry counts alone?")
    p = get_params()
    pd_ = asdict(p)
    tau_min, tau_max = st.session_state["tau_grid_range"]
    try:
        with st.spinner("Estimating\u2026"):
            results = ensure_results(pd_, tau_min, tau_max)
    except Exception as e:
        st.error(f"Estimation hit an edge case at these settings ({e}). Try more moderate sliders.")
        return

    rows = [
        ("F0 \u2014 strict regime", p.F0_strict, results["est_strict"]["F0_hat"], "{:.2f}"),
        ("F0 \u2014 reform regime", p.F0_reform, results["est_reform"]["F0_hat"], "{:.2f}"),
        ("\u03b4 \u2014 congestion (strict fit)", p.delta, results["est_strict"]["delta_hat"], "{:.2f}"),
        ("\u03b3 \u2014 remoteness (strict fit)", p.gamma, results["est_strict"]["gamma_hat"], "{:.2f}"),
    ]
    st.markdown(ui.estimation_reveal_html(rows), unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    with c1:
        show_fig(c1, pl.fig_estimation_comparison(p.F0_strict, results["est_strict"]["F0_hat"],
                                                    p.F0_reform, results["est_reform"]["F0_hat"]))
    with c2:
        show_fig(c2, pl.fig_entry_thresholds(results["th_strict"], results["th_reform"]))

    st.markdown("**Takeaway:** only town size, remoteness, and firm counts went into the likelihood \u2014 "
                "no price or profit data \u2014 and the model still recovers the true fixed cost closely. "
                "That's the identification result Bresnahan & Reiss (1991) is known for.")


def page_policy():
    st.markdown("##### Policy Optimization")
    st.title("What stringency should the regulator choose?")
    p = get_params()
    pd_ = asdict(p)
    tau_min, tau_max = st.session_state["tau_grid_range"]
    try:
        with st.spinner("Solving the government's problem\u2026"):
            results = ensure_results(pd_, tau_min, tau_max)
    except Exception as e:
        st.error(f"Optimization hit an edge case at these settings ({e}). Try more moderate sliders.")
        return

    show_fig(st, pl.fig_welfare_curve(results["taus"], results["welfare_curve"], results["tau_star"]))

    st.markdown("#### \U0001F3AE If you were the regulator\u2026")
    st.markdown("Drag the slider to pick a stringency. Can you find the welfare-maximizing policy "
                "before revealing the answer?")
    lo, hi = float(results["taus"].min()), float(results["taus"].max())
    default_guess = st.session_state.get("tau_guess", (lo + hi) / 2)
    default_guess = min(max(default_guess, lo), hi)
    tau_guess = st.slider("Your proposed stringency \u03c4", lo, hi, value=default_guess, step=0.01, key="tau_guess")
    guess_welfare = float(np.interp(tau_guess, results["taus"], results["welfare_curve"]))
    st.metric("Welfare at your chosen \u03c4", f"{guess_welfare:.3f}")

    reveal = st.checkbox("Reveal the regulator's optimal \u03c4*", key="reveal_tau_star")
    if reveal:
        gap = abs(tau_guess - results["tau_star"])
        st.success(
            f"Optimal \u03c4* = {results['tau_star']:.2f} "
            f"(welfare = {results['welfare_curve'].max():.3f}). You were {gap:.2f} away on the stringency scale."
        )
        show_fig(st, pl.fig_access_oversupply(results["taus"], results["access_curve"], results["oversupply_curve"]))

    st.markdown("**Takeaway:** welfare peaks at an interior \u03c4* \u2014 neither full deregulation nor the "
                "strict status quo is optimal once quality/counterfeit risk is weighed against access.")


def page_conclusion():
    st.markdown("##### Conclusion & Real-World Extension")
    st.title("From simulation to a real policy brief")
    st.markdown("""
- Replace simulated entry counts with real data: **Economic Census / ASI** establishment counts, **Census** town population, and **PCI** state-level registration data.
- Add **Jan Aushadhi Kendra** counts (Pharmaceuticals & Medical Devices Bureau of India) and **GST** input-tax-credit rules for a richer fixed-cost model.
- Extend the Cournot stage to a conduct-parameter model if price data becomes available (new empirical industrial organization).
- Re-run the government's optimization under different access-vs-risk weights (w1 / w2 / w3) as a sensitivity check on regulator preferences.
""")
    st.markdown("> **Takeaway:** how far to liberalize pharmacy licensing is a data-driven question, not "
                "just an ideological one \u2014 and the data this model needs is realistic to collect.")
    st.divider()
    st.markdown("##### Export a backup deck")
    st.caption("Use the \U0001F4E4 **Export current results to PPTX** button in the sidebar \u2014 it "
                "regenerates the deck from whatever parameters are on screen right now.")


PAGE_RENDERERS = {
    PAGES[0]: page_title,
    PAGES[1]: page_question,
    PAGES[2]: page_model,
    PAGES[3]: page_game_theory,
    PAGES[4]: page_live_sim,
    PAGES[5]: page_estimation,
    PAGES[6]: page_policy,
    PAGES[7]: page_conclusion,
}


# -------------------------------------------------------------------- main

def main():
    st.set_page_config(page_title="Pharmacy Licensing Policy \u2014 Live Simulation",
                        page_icon="\U0001F48A", layout="wide")
    st.markdown(ui.CSS, unsafe_allow_html=True)
    init_session_state()
    render_sidebar()
    PAGE_RENDERERS[st.session_state["nav_page"]]()


main()
