"""
plots.py
------------------------------------------------------------------------
All matplotlib figures live here, in one place, so the live Streamlit
pages and the offline PPTX export always show *exactly* the same charts
built from *exactly* the same numbers. Nothing here changes the
underlying model -- these functions only visualize outputs produced by
sim_core.py.
"""

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

STRICT_COLOR = "#c0392b"
REFORM_COLOR = "#2980b9"
WELFARE_COLOR = "#27ae60"
ACCENT = "#8e44ad"
GRID_KW = dict(alpha=0.25)

plt.rcParams.update({
    "font.size": 12,
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
})


def _new_fig(figsize=(6, 4.2)):
    fig, ax = plt.subplots(figsize=figsize)
    return fig, ax


def fig_entry_distribution(data_strict, data_reform, n_max):
    fig, ax = _new_fig()
    bins = np.arange(0, n_max + 2) - 0.5
    ax.hist(data_strict["n_firms"], bins=bins, alpha=0.65, label="Strict licensing", color=STRICT_COLOR)
    ax.hist(data_reform["n_firms"], bins=bins, alpha=0.65, label="Reformed licensing", color=REFORM_COLOR)
    ax.set_xlabel("Number of pharmacies in town")
    ax.set_ylabel("Number of towns")
    ax.set_title("Entry outcomes: strict vs. reformed licensing")
    ax.legend()
    ax.grid(True, axis="y", **GRID_KW)
    fig.tight_layout()
    return fig


def fig_entry_thresholds(th_strict, th_reform):
    fig, ax = _new_fig()
    ns = np.arange(1, len(th_strict) + 1)
    ax.plot(ns, th_strict, "o-", color=STRICT_COLOR, linewidth=2, label="Strict licensing")
    ax.plot(ns, th_reform, "s-", color=REFORM_COLOR, linewidth=2, label="Reformed licensing")
    ax.set_xlabel("n (number of firms)")
    ax.set_ylabel("Entry threshold S(n)")
    ax.set_title("Estimated entry thresholds (recovered via MLE)")
    ax.legend()
    ax.grid(True, **GRID_KW)
    fig.tight_layout()
    return fig


def fig_welfare_curve(taus, welfare_curve, tau_star):
    fig, ax = _new_fig()
    ax.plot(taus, welfare_curve, color=WELFARE_COLOR, linewidth=2.5)
    ax.axvline(tau_star, linestyle="--", color="gray")
    ax.scatter([tau_star], [welfare_curve[int(np.argmax(welfare_curve))]], color=WELFARE_COLOR,
               s=90, zorder=5, edgecolor="white", linewidth=1.5)
    ax.set_xlabel(r"Licensing stringency $\tau$  (0 = liberal, 1 = strict)")
    ax.set_ylabel("Government welfare objective")
    ax.set_title(f"Government's optimal policy: " + r"$\tau^*$" + f" = {tau_star:.2f}")
    ax.grid(True, **GRID_KW)
    fig.tight_layout()
    return fig


def fig_access_oversupply(taus, access_curve, oversupply_curve):
    fig, ax = _new_fig()
    ax.plot(taus, access_curve, color=REFORM_COLOR, linewidth=2.2, label="Access")
    ax.set_xlabel(r"Licensing stringency $\tau$")
    ax.set_ylabel("Access (pharmacies / '000 pop)", color=REFORM_COLOR)
    ax.tick_params(axis="y", labelcolor=REFORM_COLOR)
    ax2 = ax.twinx()
    ax2.plot(taus, oversupply_curve, color=STRICT_COLOR, linewidth=2.2, label="Oversight / quality risk")
    ax2.set_ylabel("Oversight / quality-risk cost", color=STRICT_COLOR)
    ax2.tick_params(axis="y", labelcolor=STRICT_COLOR)
    ax.set_title("The regulator's trade-off")
    fig.tight_layout()
    return fig


def fig_cournot_minidemo(n_display, a, b, c, n_max=8):
    """Small interactive-feeling chart: profit per firm falling as n grows,
    with the currently-selected n highlighted."""
    fig, ax = _new_fig(figsize=(6, 3.6))
    ns = np.arange(1, n_max + 1)
    profit = (a - c) ** 2 / (b * (ns + 1) ** 2)
    ax.plot(ns, profit, "-", color=ACCENT, linewidth=2.5, zorder=2)
    ax.scatter(ns, profit, color=ACCENT, s=45, zorder=3)
    cur_profit = (a - c) ** 2 / (b * (n_display + 1) ** 2)
    ax.scatter([n_display], [cur_profit], color=WELFARE_COLOR, s=220, zorder=5,
               edgecolor="white", linewidth=2)
    ax.annotate(f"n = {n_display}\nv(n) = {cur_profit:.2f}", (n_display, cur_profit),
                textcoords="offset points", xytext=(12, 12), fontsize=11, fontweight="bold",
                color=WELFARE_COLOR)
    ax.set_xlabel("n (firms competing a la Cournot)")
    ax.set_ylabel("Variable profit per firm, per unit market size")
    ax.set_title("Profit per firm falls as more firms enter")
    ax.grid(True, **GRID_KW)
    fig.tight_layout()
    return fig


def fig_game_theory_diagram():
    """Government (Stackelberg leader) -> Firms (Cournot followers) -> Market outcome.
    Built entirely from matplotlib shapes -- no graphviz / external assets."""
    fig, ax = plt.subplots(figsize=(9, 3.6))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 4)
    ax.axis("off")

    def box(x, y, w, h, text, color, sub=None):
        b = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.08,rounding_size=0.12",
                            linewidth=2, edgecolor=color, facecolor=color + "22")
        ax.add_patch(b)
        ax.text(x + w / 2, y + h / 2 + (0.28 if sub else 0), text, ha="center", va="center",
                fontsize=13, fontweight="bold", color=color)
        if sub:
            ax.text(x + w / 2, y + h / 2 - 0.35, sub, ha="center", va="center",
                     fontsize=9.5, color="#444")

    box(0.3, 1.0, 2.7, 2.0, "GOVERNMENT", STRICT_COLOR, "moves first:\nsets stringency \u03c4")
    box(3.85, 1.0, 2.7, 2.0, "FIRMS", REFORM_COLOR, "move second:\nCournot entry game\ngiven F0(\u03c4)")
    box(7.4, 1.0, 2.3, 2.0, "MARKET\nOUTCOME", WELFARE_COLOR, "n* pharmacies\nper town")

    arrow_style = dict(arrowstyle="-|>", mutation_scale=22, linewidth=2.2, color="#555")
    ax.add_patch(FancyArrowPatch((3.0, 2.0), (3.85, 2.0), **arrow_style))
    ax.add_patch(FancyArrowPatch((6.55, 2.0), (7.4, 2.0), **arrow_style))

    ax.text(1.65, 3.35, "STAGE 1", ha="center", fontsize=10, color=STRICT_COLOR, fontweight="bold")
    ax.text(5.2, 3.35, "STAGE 2", ha="center", fontsize=10, color=REFORM_COLOR, fontweight="bold")
    ax.text(5.0, 0.35, "Government anticipates the firms' response before choosing \u03c4  \u2014  a Stackelberg game",
            ha="center", fontsize=10.5, style="italic", color="#333")
    fig.tight_layout()
    return fig


def fig_estimation_comparison(true_strict, est_strict, true_reform, est_reform):
    """Grouped bar chart: true vs. estimated F0 for each regime -- the
    'proof' chart, mirrored into the PPTX export."""
    fig, ax = _new_fig(figsize=(6.5, 4.2))
    labels = ["F0\n(strict)", "F0\n(reform)"]
    true_vals = [true_strict, true_reform]
    est_vals = [est_strict, est_reform]
    x = np.arange(len(labels))
    width = 0.32
    ax.bar(x - width / 2, true_vals, width, label="True", color="#7f8c8d")
    ax.bar(x + width / 2, est_vals, width, label="MLE estimate", color=WELFARE_COLOR)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel("Base fixed cost F0")
    ax.set_title("Recovered vs. true parameters")
    ax.legend()
    for xi, (t, e) in enumerate(zip(true_vals, est_vals)):
        ax.text(xi - width / 2, t + 0.08, f"{t:.2f}", ha="center", fontsize=9)
        ax.text(xi + width / 2, e + 0.08, f"{e:.2f}", ha="center", fontsize=9)
    fig.tight_layout()
    return fig


def fig_town_map_static(df_base, n_eq, tau, F0_tau):
    """A static 'screenshot' of the live map for the PPTX backup deck:
    each town as a point, x = remoteness, y = population, size/color by
    equilibrium n."""
    fig, ax = _new_fig(figsize=(7, 4.6))
    pop = df_base["population_000s"].values
    remote = df_base["remoteness"].values
    sizes = 25 + 60 * n_eq
    sc = ax.scatter(remote, pop, s=sizes, c=n_eq, cmap="YlGnBu", edgecolor="#333", linewidth=0.4, alpha=0.85)
    cbar = fig.colorbar(sc, ax=ax)
    cbar.set_label("Equilibrium pharmacies (n*)")
    ax.set_xlabel("Remoteness index")
    ax.set_ylabel("Town population ('000s)")
    ax.set_title(f"Simulated towns at \u03c4 = {tau:.2f}  (F0 = {F0_tau:.2f})")
    fig.tight_layout()
    return fig


def fig_equation(latex_str, figsize=(6, 1.1), fontsize=22, color="#1a1a2e"):
    """Renders a LaTeX/mathtext string as a standalone image (matplotlib's
    built-in mathtext, no system LaTeX install required) -- used to embed
    equations into the PPTX export."""
    fig = plt.figure(figsize=figsize)
    fig.text(0.5, 0.5, latex_str, ha="center", va="center", fontsize=fontsize, color=color)
    fig.patch.set_alpha(0)
    return fig
