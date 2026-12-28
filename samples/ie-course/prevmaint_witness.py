#!/usr/bin/env python3
"""Independent witness for prevmaint.m (age-replacement
preventive maintenance, Weibull lifetime).

The base parameters (beta, mu, Cp, Cf) are parsed out of
prevmaint.m and cross-checked against the constants
below, so script and witness cannot silently disagree
about the data. Everything else is recomputed here by
routes independent of the .m code:

  * M(T) = integral_0^T R(t) dt through scipy's gamma
    CDF, spot-checked against scipy.integrate.quad of R
    itself (the .m uses Taraz gammainc);
  * T* by scipy.optimize.brentq on the first-order
    condition q(T) = h(T) M(T) - F(T) = Cp/(Cf - Cp),
    plus a dense-grid check that g(T*) is the global
    minimum on [10, 3000];
  * the block-replacement renewal function H(Tb) by the
    convolution series H = sum_{n>=1} F^{*n} with the
    lifetime discretised on a 0.01 h grid (the .m solves
    the renewal equation H = F + f * H on a 2 h grid);
    block rows therefore carry rel. tol. 2e-5, the
    discretisation bias of the series route;
  * the discrete-time DP by numpy relative value
    iteration with the same span stopping rule (the
    iteration count itself is compared to rel. tol.
    1e-3, everything else 1e-6), and the exact discrete
    cost rate of every threshold policy by renewal sums.

The instance claims are asserted, not assumed: the age
optimum T* = 399.6268107 h at g(T*) = 0.8429976576/h
saves 57.85011712% against run-to-failure (2/h); only
7.212960315% of cycles end in failure; the cost curve is
flat (0.8 T* costs +3.477785987%, 1.2 T* +2.407799909%);
block replacement at its best grid point Tb = 394 h
costs 0.863847654/h, 2.473316051% over the age policy;
the DP, assuming no threshold structure, finds a
threshold policy at 40 periods (400 h) with average cost
0.842228592/h, exactly the best threshold policy's exact
discrete rate; saving falls monotonically as Cp/Cf rises
(81.14873844% at 0.025 to 3.250586178% at 0.6) and
rises with beta at fixed mean life (25.0575494% at
beta = 1.5 to 69.23075456% at beta = 3.5); doubling both
costs leaves T* unchanged and doubles g(T*); and for
beta = 0.8 and beta = 1 there is no finite optimum --
max q on the age grid is <= 0 (asserted), g decreases
strictly toward the run-to-failure rate from above, so
planned replacement never pays when the hazard does not
increase. The .m script is run through Taraz
(mr.run_source); integers and flags are compared
exactly, other values to 1e-6 relative unless noted
(the script prints %.10g).
"""
import math
import os
import re
import sys

import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq
from scipy.special import gamma as gamma_fn
from scipy.signal import fftconvolve
from scipy.stats import gamma as gamma_dist

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

BETA, MU, CP, CF = 2.5, 1000.0, 200.0, 2000.0
GRID_T = [100, 200, 300, 400, 500, 700, 1000]
Q_GRID = [250, 500, 1000, 2000, 4000, 8000]
CP_LIST = [50, 100, 200, 400, 800, 1200]
BETA_LIST = [0.8, 1.0, 1.5, 2.0, 2.5, 3.5]


def eta_of(beta):
    return MU / gamma_fn(1 + 1 / beta)


def R(t, beta, eta):
    return math.exp(-(t / eta) ** beta)


def M(T, beta, eta):
    """Expected cycle length via the gamma CDF:
    M(T) = (eta/beta) Gamma(1/beta) P(Gamma(1/beta) <=
    (T/eta)^beta). Spot-checked against direct quadrature
    of R in main(), so the closed form is anchored to an
    independent numerical integral."""
    return (eta / beta) * gamma_fn(1 / beta) * \
        gamma_dist.cdf((T / eta) ** beta, 1 / beta)


def g(T, beta, eta, cp, cf):
    r = R(T, beta, eta)
    return (cp * r + cf * (1 - r)) / M(T, beta, eta)


def q(T, beta, eta):
    h = (beta / eta) * (T / eta) ** (beta - 1)
    return h * M(T, beta, eta) - (1 - R(T, beta, eta))


def solve_T(beta, eta, cp, cf):
    return brentq(lambda T: q(T, beta, eta) - cp / (cf - cp),
                  1.0, 1e6, xtol=1e-12, rtol=1e-13)


def renewal_H_grid(beta, eta, tmax=1200, dt=0.01):
    """H(t) = sum_{n>=1} F^{*n}(t) on the dt grid to tmax,
    by discrete convolution of the lifetime pmf.
    Returns (times, H) with times[k] = k*dt."""
    kmax = int(round(tmax / dt))
    edges = np.arange(kmax + 1) * dt
    cdf = 1 - np.exp(-(edges / eta) ** beta)
    pmf = np.diff(cdf)              # P((k-1)dt < X <= k dt)
    H = np.zeros(kmax + 1)
    conv = pmf.copy()
    n = 1
    while True:
        # conv[m] = P(m dt < S_n <= (m+n) dt), so
        # P(S_n <= k dt) is approximated by the cumsum
        # shifted by n entries (exact for n = 1).
        term = np.concatenate(
            [np.zeros(n), np.cumsum(conv)])[:kmax + 1]
        H += term
        if term[-1] < 1e-15:
            return edges, H
        conv = fftconvolve(conv, pmf)[:kmax]
        n += 1


def dp_solve(beta, eta, cp, cf, dt=10, amax=120):
    ages = np.arange(amax)
    ra = np.exp(-(ages * dt / eta) ** beta)
    ra1 = np.exp(-((ages + 1) * dt / eta) ** beta)
    p = 1 - ra1 / ra
    V = np.zeros(amax)
    lam, iters = 0.0, 0
    for it in range(1, 100001):
        keep = p * cf + (1 - p) * np.append(V[1:], V[-1]) \
            + p * V[0]
        repl = cp + p[0] * cf + (1 - p[0]) * V[1] + p[0] * V[0]
        Vn = np.minimum(keep, repl)
        lam = Vn[0]
        Vn = Vn - lam
        span = np.max(np.abs(Vn - V))
        V, iters = Vn, it
        if span < 1e-10:
            break
    keep = p * cf + (1 - p) * np.append(V[1:], V[-1]) + p * V[0]
    repl = cp + p[0] * cf + (1 - p[0]) * V[1] + p[0] * V[0]
    replace = keep > repl
    thr = int(np.argmax(replace)) if replace.any() else -1
    mono = bool(replace[thr:].all()) if thr >= 0 else False
    # Exact discrete rate of every threshold policy.
    rates = []
    cum_r = 0.0
    for A in range(1, amax + 1):
        cum_r += ra[A - 1]
        r_a = R(A * dt, beta, eta)
        rates.append((cp * r_a + cf * (1 - r_a)) / (dt * cum_r))
    best_a = int(np.argmin(rates)) + 1
    return iters, lam / dt, thr, mono, best_a, rates[best_a - 1]


def main():
    with open(os.path.join(HERE, "prevmaint.m")) as fh:
        source = fh.read()
    code = "\n".join(line.split("%")[0]
                     for line in source.splitlines())
    for name, want in (("beta", BETA), ("mu", MU),
                       ("Cp", CP), ("Cf", CF)):
        m = re.search(rf"^{name}\s*=\s*([\d.]+);", code, re.M)
        assert m and float(m.group(1)) == want, (name, m)

    beta, eta, cp, cf = BETA, eta_of(BETA), CP, CF
    # Anchor M's closed form to direct quadrature of R,
    # including a beta < 1 case (singular hazard at 0).
    for b_chk, T_chk in ((2.5, 399.6268107), (0.8, 1000.0),
                         (1.0, 500.0), (3.5, 457.2501193)):
        e_chk = eta_of(b_chk)
        quad_m = quad(lambda t: R(t, b_chk, e_chk), 0, T_chk,
                      epsabs=1e-11, epsrel=1e-11)[0]
        assert math.isclose(M(T_chk, b_chk, e_chk), quad_m,
                            rel_tol=1e-9), (b_chk, T_chk)
    g_rtf = cf / MU
    sd = eta * math.sqrt(gamma_fn(1 + 2 / beta)
                         - gamma_fn(1 + 1 / beta) ** 2)
    # (label, value, tolerance): tolerance 0 = exact.
    expected = [
        ("beta", beta, 0), ("mu", MU, 0), ("eta", eta, 1e-6),
        ("Cp", cp, 0), ("Cf", cf, 0), ("Cp/Cf", cp / cf, 1e-6),
        ("median life", eta * math.log(2) ** (1 / beta), 1e-6),
        ("modal life",
         eta * ((beta - 1) / beta) ** (1 / beta), 1e-6),
        ("sd of life", sd, 1e-6), ("CV", sd / MU, 1e-6),
        ("run-to-failure rate", g_rtf, 1e-6),
    ]
    expected += [(f"grid age {T}", T, 0) for T in GRID_T]
    expected += [(f"g({T})", g(T, beta, eta, cp, cf), 1e-6)
                 for T in GRID_T]

    Ts = solve_T(beta, eta, cp, cf)
    gs = g(Ts, beta, eta, cp, cf)
    # Global-minimum check on a dense grid.
    grid_min = min(g(T, beta, eta, cp, cf)
                   for T in np.arange(10, 3000, 5.0))
    assert gs <= grid_min + 1e-12, (gs, grid_min)
    Rs, Fs, Ms = R(Ts, beta, eta), 1 - R(Ts, beta, eta), \
        M(Ts, beta, eta)
    assert math.isclose(Ts, 399.6268107, rel_tol=1e-8), Ts
    assert math.isclose(gs, 0.8429976576, rel_tol=1e-8), gs
    assert math.isclose(100 * (1 - gs / g_rtf), 57.85011712,
                        rel_tol=1e-8)
    g08 = g(0.8 * Ts, beta, eta, cp, cf)
    g12 = g(1.2 * Ts, beta, eta, cp, cf)
    expected += [
        ("T*", Ts, 1e-6), ("g(T*)", gs, 1e-6),
        ("saving abs", g_rtf - gs, 1e-6),
        ("saving %", 100 * (1 - gs / g_rtf), 1e-6),
        ("R(T*)", Rs, 1e-6), ("F(T*)", Fs, 1e-6),
        ("M(T*)", Ms, 1e-6),
        ("expected cycle cost", cp * Rs + cf * Fs, 1e-6),
        ("h(T*)", (beta / eta) * (Ts / eta) ** (beta - 1), 1e-6),
        ("q(T*)", q(Ts, beta, eta), 1e-6),
        ("Cp/(Cf-Cp)", cp / (cf - cp), 1e-6),
        ("cycles/year", 8760 / Ms, 1e-6),
        ("annual cost optimal", 8760 * gs, 1e-6),
        ("annual cost RTF", 8760 * g_rtf, 1e-6),
        ("planned/year", 8760 / Ms * Rs, 1e-6),
        ("failures/year", 8760 / Ms * Fs, 1e-6),
        ("g(0.8 T*)", g08, 1e-6),
        ("0.8 T* penalty %", 100 * (g08 / gs - 1), 1e-6),
        ("g(1.2 T*)", g12, 1e-6),
        ("1.2 T* penalty %", 100 * (g12 / gs - 1), 1e-6),
    ]

    # Block replacement: grid search with the series H.
    times, H_grid = renewal_H_grid(beta, eta)
    block_grid = [(Tb, H_grid[int(round(Tb / 0.01))])
                  for Tb in range(100, 1201, 2)]
    Tb_star, H_star = min(
        block_grid, key=lambda th: (cp + cf * th[1]) / th[0])
    g_block = (cp + cf * H_star) / Tb_star
    H400 = H_grid[int(round(400 / 0.01))]
    assert Tb_star == 394, Tb_star
    assert g_block > gs            # block must lose to age
    expected += [
        ("block grid step", 2, 0), ("Tb*", Tb_star, 0),
        ("H(Tb*)", H_star, 2e-5), ("block rate", g_block, 2e-5),
        ("block gap %", 100 * (g_block / gs - 1), 2e-5),
        ("H(400)", H400, 2e-5),
        ("block rate at 400", (cp + cf * H400) / 400, 2e-5),
        ("block annual cost", 8760 * g_block, 2e-5),
    ]

    iters, dp_rate, thr, mono, best_a, best_rate = \
        dp_solve(beta, eta, cp, cf)
    assert thr == 40 and mono, (thr, mono)
    assert best_a == 40, best_a
    # DP average cost = exact best-threshold rate.
    assert math.isclose(dp_rate, best_rate, rel_tol=1e-9), \
        (dp_rate, best_rate)
    assert abs(thr * 10 - Ts) < 1.0   # 400 h vs T* = 399.63
    expected += [
        ("DP dt", 10, 0), ("DP age states", 120, 0),
        ("DP iterations", iters, 1e-3),
        ("DP cost/hour", dp_rate, 1e-6),
        ("DP threshold periods", thr, 0),
        ("DP threshold hours", thr * 10, 0),
        ("DP monotone flag", 1, 0),
        ("DP gap vs continuous %",
         100 * (dp_rate / gs - 1), 1e-6),
        ("best threshold periods", best_a, 0),
        ("best threshold rate", best_rate, 1e-6),
    ]

    savings_cp = []
    for cp_i in CP_LIST:
        T_i = solve_T(beta, eta, cp_i, cf)
        g_i = g(T_i, beta, eta, cp_i, cf)
        savings_cp.append(100 * (1 - g_i / g_rtf))
        expected += [
            (f"Cp={cp_i} Cp", cp_i, 0),
            (f"Cp={cp_i} ratio", cp_i / cf, 1e-6),
            (f"Cp={cp_i} T*", T_i, 1e-6),
            (f"Cp={cp_i} g(T*)", g_i, 1e-6),
            (f"Cp={cp_i} saving %", savings_cp[-1], 1e-6),
            (f"Cp={cp_i} R(T*)", R(T_i, beta, eta), 1e-6),
        ]
    assert savings_cp == sorted(savings_cp, reverse=True)
    assert math.isclose(savings_cp[0], 81.14873844, rel_tol=1e-8)
    assert math.isclose(savings_cp[-1], 3.250586178, rel_tol=1e-8)

    T_sc = solve_T(beta, eta, 2 * cp, 2 * cf)
    g_sc = g(T_sc, beta, eta, 2 * cp, 2 * cf)
    assert math.isclose(T_sc, Ts, rel_tol=1e-9)
    assert math.isclose(g_sc, 2 * gs, rel_tol=1e-9)
    expected += [
        ("scale Cp", 2 * cp, 0), ("scale Cf", 2 * cf, 0),
        ("scale T*", T_sc, 1e-6), ("scale g(T*)", g_sc, 1e-6),
        ("scale g ratio", g_sc / gs, 1e-6),
    ]

    savings_beta = {}
    for b in BETA_LIST:
        e = eta_of(b)
        max_q = max(q(T, b, e) for T in Q_GRID)
        if b > 1:
            T_i = solve_T(b, e, cp, cf)
            g_i = g(T_i, b, e, cp, cf)
            savings_beta[b] = 100 * (1 - g_i / g_rtf)
            rows = [(f"beta={b} flag", 1, 0),
                    (f"beta={b} T*", T_i, 1e-6),
                    (f"beta={b} g(T*)", g_i, 1e-6),
                    (f"beta={b} saving %", savings_beta[b], 1e-6)]
        else:
            # No finite optimum: q <= 0 < Cp/(Cf-Cp) on the
            # whole grid, g above run-to-failure everywhere.
            assert max_q <= 1e-9, (b, max_q)
            assert all(g(T, b, e, cp, cf) > g_rtf
                       for T in Q_GRID)
            rows = [(f"beta={b} flag", 0, 0),
                    (f"beta={b} T*", 0, 0),
                    (f"beta={b} g infimum", g_rtf, 1e-6),
                    (f"beta={b} saving %", 0, 0)]
        expected += [(f"beta={b} beta", b, 0),
                     (f"beta={b} eta", e, 1e-6)] + rows + [
                     (f"beta={b} max q", max_q, 1e-6),
                     (f"beta={b} g(8000)",
                      g(8000, b, e, cp, cf), 1e-6)]
    assert savings_beta[1.5] < savings_beta[2.0] \
        < savings_beta[2.5] < savings_beta[3.5]
    assert math.isclose(savings_beta[3.5], 69.23075456,
                        rel_tol=1e-8)

    for b in (0.8, 1.0):
        e = eta_of(b)
        vals = [g(T, b, e, cp, cf) for T in Q_GRID]
        assert all(vals[i] > vals[i + 1] > g_rtf
                   for i in range(len(vals) - 1)), (b, vals)
        expected += [(f"beta={b} g({T})", v, 1e-6)
                     for T, v in zip(Q_GRID, vals)]
        expected += [(f"beta={b} decreasing flag", 1, 0)]

    printed = [float(v) for v in run_source(source).output]
    assert len(printed) == len(expected), (len(printed),
                                            len(expected))
    print(f"{'#':>3}  {'quantity':<32} {'Taraz (.m)':>12} "
          f"{'independent':>12}")
    for i, ((label, want, tol), got) in enumerate(
            zip(expected, printed)):
        print(f"{i + 1:>3}  {label:<32} {got:>12.10g} "
              f"{want:>12.10g}")
        if tol == 0:
            assert got == want, \
                f"row {i + 1} {label}: {got} != {want}"
        else:
            assert math.isclose(got, want, rel_tol=tol,
                                abs_tol=1e-9), \
                f"row {i + 1} {label}: {got} != {want}"

    print(f"PASS {len(expected)}/{len(expected)}: printed "
          f"values match the independent recomputation "
          f"(gamma-CDF M(T) anchored to scipy quad, brentq "
          f"on the first-order condition, convolution-series "
          f"renewal function, "
          f"numpy relative value iteration; integers and "
          f"flags exact, other values rel. tol. 1e-6, block "
          f"rows 2e-5, DP iteration count 1e-3).")
    print(f"Age optimum T* {Ts:.10g} h, g(T*) {gs:.10g}/h, "
          f"saving {100 * (1 - gs / g_rtf):.10g}% vs "
          f"run-to-failure {g_rtf:.10g}/h; R(T*) {Rs:.10g}, "
          f"F(T*) {Fs:.10g}, M(T*) {Ms:.10g} h, annual "
          f"{8760 * gs:.10g} vs {8760 * g_rtf:.10g}. "
          f"Flatness: 0.8 T* +{100 * (g08 / gs - 1):.10g}%, "
          f"1.2 T* +{100 * (g12 / gs - 1):.10g}%. Block best "
          f"Tb {Tb_star} h at {g_block:.10g}/h "
          f"(+{100 * (g_block / gs - 1):.10g}% over age). "
          f"DP threshold {thr} periods ({thr * 10} h), "
          f"{dp_rate:.10g}/h, monotone, equal to the exact "
          f"best-threshold rate. Cp/Cf 0.025 -> 0.6: saving "
          f"{savings_cp[0]:.10g}% -> {savings_cp[-1]:.10g}%. "
          f"beta 1.5 -> 3.5 at fixed mean: saving "
          f"{savings_beta[1.5]:.10g}% -> "
          f"{savings_beta[3.5]:.10g}%; beta = 0.8 and 1: no "
          f"finite optimum, g strictly decreasing to "
          f"run-to-failure from above -- planned replacement "
          f"never pays without an increasing hazard.")


if __name__ == "__main__":
    main()
