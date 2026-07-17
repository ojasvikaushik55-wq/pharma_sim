"""
sim_core.py
------------------------------------------------------------------------
The economics engine behind the "Entry, Competition & Licensing Policy
in Indian Pharmacy Markets" classroom app.

Every equation, the MLE likelihood, and the government's optimization
in this file are copied UNCHANGED from the original simulation.py. The
only thing that changed is mechanical: the module-level constants in
simulation.py (a, b, c, delta, gamma, sigma, M, F0_strict, F0_reform,
w1, w2, w3, population settings) are now fields on a `Params` dataclass
and get passed into the functions as arguments, instead of being hard
coded globals — that's what lets the Streamlit sliders drive the model.
Nothing about *how* equilibrium is computed, *how* the likelihood is
built, or *how* the government's welfare objective is scored has been
touched.

Reference (unchanged from simulation.py docstring):
  Demand (per-capita, linear): p = a - b*q_total_per_capita
  Variable profit per firm, n firms Cournot-competing:
      v(n) = (a - c)^2 / (b * (n+1)^2)
  Town-level variable profit = S_m * v(n)
  Fixed cost of the n-th entrant in town m:
      F_m(n) = F0 + delta*(n-1) + gamma*x_m + eps_m
  Equilibrium n*: largest n with Pi(n) = S_m*v(n) - F_m(n) >= 0
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
import numpy as np
import pandas as pd
from scipy import stats, optimize

N_MAX_DEFAULT = 8


@dataclass(frozen=True)
class Params:
    """Every slider in the app maps to one field here. Defaults match
    the original simulation.py exactly."""
    a: float = 17.0
    b: float = 1.0
    c: float = 12.0
    delta: float = 0.35
    gamma: float = 0.08
    sigma: float = 1.0
    M: int = 250
    F0_strict: float = 6.0
    F0_reform: float = 3.5
    w1: float = 10.0
    w2: float = 1.4
    w3: float = 1.6
    pop_min: float = 5.0
    pop_max: float = 150.0
    pop_median: float = 25.0      # lognormal location (rng.lognormal mean=log(pop_median))
    pop_spread: float = 0.55      # lognormal sigma
    seed: int = 42
    n_max: int = N_MAX_DEFAULT

    def as_key(self):
        """A hashable tuple, safe to use as a cache key."""
        return tuple(asdict(self).values())


# ----------------------------------------------------------------------
# 1 & 2. Economic primitives (formulas copied verbatim from simulation.py,
#         just with a/b/c/delta/gamma passed in rather than read as globals)
# ----------------------------------------------------------------------

def variable_profit_per_s(n, a, b, c):
    """Cournot variable profit per unit of market size, n active firms."""
    return (a - c) ** 2 / (b * (n + 1) ** 2)


def fixed_cost(n, F0, x_m, eps_m, delta, gamma):
    return F0 + delta * (n - 1) + gamma * x_m + eps_m


def equilibrium_n(S_m, x_m, eps_m, F0, a, b, c, delta, gamma, n_max=N_MAX_DEFAULT):
    """Largest n such that profit(n) >= 0 (identical logic to simulation.py)."""
    n_star = 0
    for n in range(1, n_max + 1):
        profit_n = S_m * variable_profit_per_s(n, a, b, c) - fixed_cost(n, F0, x_m, eps_m, delta, gamma)
        if profit_n >= 0:
            n_star = n
        else:
            break
    return n_star


# ----------------------------------------------------------------------
# Synthetic Indian towns
# ----------------------------------------------------------------------

def make_towns(p: Params):
    """Draw the town panel (population, remoteness) and return it along
    with the rng object *still positioned* right after those draws, so
    downstream calls (regime simulation, welfare curve) can keep pulling
    from the same continuing stream -- exactly like the single module
    level `rng` in simulation.py."""
    rng = np.random.default_rng(p.seed)
    population = rng.lognormal(mean=np.log(p.pop_median), sigma=p.pop_spread, size=p.M)
    population = np.clip(population, p.pop_min, p.pop_max)
    S = population / 10.0
    remoteness = rng.beta(2, 3, size=p.M)
    df_base = pd.DataFrame({
        "town": np.arange(p.M),
        "population_000s": population,
        "S": S,
        "remoteness": remoteness,
    })
    return df_base, rng


def simulate_regime(p: Params, F0, label, df_base, rng):
    S = df_base["S"].values
    x = df_base["remoteness"].values
    eps = rng.normal(0, p.sigma, size=p.M)
    n_eq = [equilibrium_n(S[i], x[i], eps[i], F0, p.a, p.b, p.c, p.delta, p.gamma, p.n_max)
            for i in range(p.M)]
    out = df_base.copy()
    out["n_firms"] = n_eq
    out["eps"] = eps
    out["regime"] = label
    return out


# ----------------------------------------------------------------------
# 4. Structural estimation (MLE) -- likelihood copied verbatim
# ----------------------------------------------------------------------

def neg_log_likelihood(theta, S_vec, x_vec, n_vec, a, b, c, n_max=N_MAX_DEFAULT):
    # sigma normalized to 1, exactly as in simulation.py: only theta/sigma
    # is identified from entry counts alone (standard probit-style scale
    # normalization).
    F0_, delta_, gamma_ = theta
    ll = 0.0
    for S_m, x_m, n_m in zip(S_vec, x_vec, n_vec):
        def net_profit(n):
            return S_m * variable_profit_per_s(n, a, b, c) - (F0_ + delta_ * (n - 1) + gamma_ * x_m)
        upper = stats.norm.cdf(net_profit(n_m))
        if n_m < n_max:
            lower = stats.norm.cdf(net_profit(n_m + 1))
        else:
            lower = 0.0
        prob = max(upper - lower, 1e-10)
        ll += np.log(prob)
    return -ll


def estimate(data: pd.DataFrame, p: Params):
    theta0 = np.array([4.0, 0.2, 0.1])
    res = optimize.minimize(
        neg_log_likelihood, theta0,
        args=(data["S"].values, data["remoteness"].values, data["n_firms"].values, p.a, p.b, p.c, p.n_max),
        method="Nelder-Mead",
        options={"maxiter": 4000, "xatol": 1e-4, "fatol": 1e-4},
    )
    F0_hat, delta_hat, gamma_hat = res.x
    return {"F0_hat": F0_hat, "delta_hat": delta_hat, "gamma_hat": gamma_hat,
            "sigma_hat": 1.0, "converged": bool(res.success), "nll": float(res.fun)}


def entry_thresholds(data: pd.DataFrame, p: Params, F0_hat: float, n_levels=5):
    """BR91 Table-5-style entry thresholds S(n), using the *estimated* F0
    and the *true* delta/gamma (mirrors simulation.py exactly)."""
    x_bar = data["remoteness"].mean()
    thresholds = []
    for n in range(1, n_levels + 1):
        denom = variable_profit_per_s(n, p.a, p.b, p.c)
        numer = F0_hat + p.delta * (n - 1) + p.gamma * x_bar
        S_star = numer / denom if denom > 1e-9 else np.inf
        thresholds.append(S_star)
    return thresholds


# ----------------------------------------------------------------------
# 6. Government's problem (Stackelberg leader) -- objective copied verbatim
# ----------------------------------------------------------------------

def F0_of_tau(tau, p: Params):
    return p.F0_reform + tau * (p.F0_strict - p.F0_reform)


def government_welfare(tau, p: Params, df_base, rng, n_firms_cap=6):
    """One noisy draw of the government's welfare objective at stringency
    tau. Returns (welfare, access, oversight_risk, n_eq_array)."""
    F0_tau = F0_of_tau(tau, p)
    S = df_base["S"].values
    x = df_base["remoteness"].values
    population = df_base["population_000s"].values
    eps = rng.normal(0, p.sigma, size=p.M)
    n_eq = np.array([equilibrium_n(S[i], x[i], eps[i], F0_tau, p.a, p.b, p.c, p.delta, p.gamma, p.n_max)
                      for i in range(p.M)])
    access = (n_eq / population).mean()
    congestion_cost = np.mean(np.maximum(n_eq - n_firms_cap, 0) ** 2)
    quality_risk_cost = 0.02 / (tau + 0.12)
    welfare = p.w1 * access - p.w2 * congestion_cost - p.w3 * quality_risk_cost
    return welfare, access, congestion_cost + quality_risk_cost, n_eq


def welfare_curve_data(p: Params, df_base, rng, tau_min=0.0, tau_max=1.0, n_points=25, reps=15, n_firms_cap=6):
    taus = np.linspace(tau_min, tau_max, n_points)
    welfare_curve, access_curve, oversupply_curve = [], [], []
    for tau in taus:
        reps_out = [government_welfare(tau, p, df_base, rng, n_firms_cap) for _ in range(reps)]
        welfare_curve.append(float(np.mean([r[0] for r in reps_out])))
        access_curve.append(float(np.mean([r[1] for r in reps_out])))
        oversupply_curve.append(float(np.mean([r[2] for r in reps_out])))
    welfare_curve = np.array(welfare_curve)
    tau_star = float(taus[int(np.argmax(welfare_curve))])
    return taus, welfare_curve, np.array(access_curve), np.array(oversupply_curve), tau_star


# ----------------------------------------------------------------------
# Convenience wrappers used by the Streamlit app
# ----------------------------------------------------------------------

def run_full_pipeline(p: Params, welfare_points=25, welfare_reps=15, tau_min=0.0, tau_max=1.0):
    """Runs the entire simulate -> estimate -> optimize pipeline, in the
    same order and off the same continuing rng stream as simulation.py,
    so with default parameters it reproduces summary.txt almost exactly."""
    df_base, rng = make_towns(p)
    data_strict = simulate_regime(p, p.F0_strict, "Strict licensing (status quo)", df_base, rng)
    data_reform = simulate_regime(p, p.F0_reform, "Reformed licensing (Jan Aushadhi-style)", df_base, rng)

    est_strict = estimate(data_strict, p)
    est_reform = estimate(data_reform, p)

    th_strict = entry_thresholds(data_strict, p, est_strict["F0_hat"])
    th_reform = entry_thresholds(data_reform, p, est_reform["F0_hat"])

    taus, welfare_curve, access_curve, oversupply_curve, tau_star = welfare_curve_data(
        p, df_base, rng, tau_min=tau_min, tau_max=tau_max, n_points=welfare_points, reps=welfare_reps)

    return dict(
        df_base=df_base, data_strict=data_strict, data_reform=data_reform,
        est_strict=est_strict, est_reform=est_reform,
        th_strict=th_strict, th_reform=th_reform,
        taus=taus, welfare_curve=welfare_curve, access_curve=access_curve,
        oversupply_curve=oversupply_curve, tau_star=tau_star,
    )


def quick_snapshot(p: Params, tau: float, df_base: pd.DataFrame):
    """Cheap, no-MLE readout used to drive the live map + HUD as sliders
    move (no optimizer call, so this is near-instant even for M~500)."""
    rng = np.random.default_rng(p.seed + 90210)  # independent, deterministic stream
    welfare, access, oversight_risk, n_eq = government_welfare(tau, p, df_base, rng)
    return dict(
        n_eq=n_eq,
        avg_pharmacies=float(np.mean(n_eq)),
        access=float(access),
        oversight_risk=float(oversight_risk),
        welfare=float(welfare),
        F0_tau=F0_of_tau(tau, p),
    )
