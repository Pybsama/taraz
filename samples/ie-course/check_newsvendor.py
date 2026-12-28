#!/usr/bin/env python3
"""Independent checker for newsvendor.m (single-period
inventory: normal demand, empirical discrete demand,
and three products under one purchase budget).

The instance (economics, empirical support and
probabilities, product table, budget, enumeration grid)
is parsed out of newsvendor.m and cross-checked against
the constants below, so script and checker cannot
silently disagree about the data. Everything else is
recomputed here from the definitions in the .m header,
written independently of the .m code:

  * normal-demand expectations use SciPy's norm
    (ppf/cdf/pdf) and the standard loss function; the
    optimal expected profit and shortage are also
    recomputed by trapezoid integration of the profit
    function against the normal density on a fine grid,
    and Q* is cross-checked by a fine-grid (0.01 step)
    maximisation of expected profit;
  * the empirical optimum is brute-forced over every
    integer Q from 0 to 200 (wider than the script's
    50..150 grid) and over the support points alone;
  * the budget multiplier lambda is found with Brent's
    method (scipy.optimize.brentq) on the spend
    function, and the constrained quantities are
    cross-checked against a direct SLSQP maximisation
    of total expected profit subject to the budget.

The instance claims are asserted, not assumed: the
critical fractile exceeds 1/2 so Q* exceeds mean
demand, the fill rate exceeds the in-stock probability,
mismatch cost equals the value of perfect information,
the empirical optimum equals the critical-fractile-rule
quantity, the fitted-normal approximation loses a small
positive amount on the empirical distribution while
over-predicting its own profit, and the budget binds
(lambda > 0, every constrained Q below its unconstrained
value, spend equal to the budget). The .m script is run
through Taraz (mr.run_source); integers are compared
exactly, other values to 1e-6 relative (the script
prints %.10g), with 1e-9 absolute slack for the
near-zero budget slack.
"""
import math
import os
import re
import sys

import numpy as np
from scipy.optimize import brentq, minimize
from scipy.stats import norm

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

# Expected raw data, cross-checked against newsvendor.m.
MU, SIGMA, R, C, S, G = 100, 20, 80, 40, 15, 10
D_EMP = [60, 70, 80, 90, 100, 110, 120, 130, 140]
PR_EMP = [0.05, 0.08, 0.14, 0.20, 0.22, 0.15, 0.09, 0.05,
          0.02]
GRID_LO, GRID_HI = 50, 150
TARGETS = [0.90, 0.95, 0.99]
SENS = [(10, 25), (25, 25), (50, 25), (100, 25),
        (50, 5), (50, 10), (50, 50), (50, 100)]
# Per product: mu, sigma, r, c, s, g.
PRODUCTS = [(100, 20, 80, 40, 15, 10),
            (60, 15, 60, 35, 10, 5),
            (40, 10, 100, 55, 20, 15)]
BUDGET = 8000


def parse_m_data(source):
    code = "\n".join(line.split("%")[0]
                     for line in source.splitlines())

    def scalar(name):
        return float(re.search(
            r"\b" + name + r"\s*=\s*([0-9.]+);",
            code).group(1))

    def array(name):
        return [float(v) for v in re.search(
            r"\b" + name + r"\s*=\s*\[([0-9. ]+)\];",
            code).group(1).split()]

    scalars = tuple(scalar(k) for k in
                    ["mu", "sigma", "r", "c", "s", "g"])
    grid = (int(scalar("grid_lo")), int(scalar("grid_hi")))
    budget = scalar("B")
    d_emp, pr_emp = array("d_emp"), array("pr_emp")
    cols = [array(k) for k in
            ["Pmu", "Psig", "Pr", "Pc", "Ps", "Pg"]]
    products = [tuple(col[i] for col in cols)
                for i in range(len(cols[0]))]
    return scalars, d_emp, pr_emp, grid, products, budget


def normal_stats(Q, mu, sigma, r, c, s, g):
    """Loss-function expectations at stock Q under
    normal demand. Returns (shortage, leftover, sales,
    profit, fill rate, in-stock probability)."""
    z = (Q - mu) / sigma
    short = sigma * (norm.pdf(z) - z * (1 - norm.cdf(z)))
    left = sigma * (norm.pdf(z) + z * norm.cdf(z))
    sales = mu - short
    profit = r * sales + s * left - c * Q - g * short
    return short, left, sales, profit, sales / mu, \
        norm.cdf(z)


def emp_stats(Q, r=R, c=C, s=S, g=G):
    """Exact expectations over the empirical support."""
    d = np.asarray(D_EMP, dtype=float)
    p = np.asarray(PR_EMP, dtype=float)
    short = float((np.maximum(d - Q, 0) * p).sum())
    left = float((np.maximum(Q - d, 0) * p).sum())
    sales = float((np.minimum(d, Q) * p).sum())
    profit = r * sales + s * left - c * Q - g * short
    mean_d = float((d * p).sum())
    instock = float(p[d <= Q].sum())
    return short, left, sales, profit, sales / mean_d, \
        instock


def main():
    with open(os.path.join(HERE, "newsvendor.m")) as fh:
        source = fh.read()
    scalars, d_emp, pr_emp, grid, products, budget = \
        parse_m_data(source)
    assert scalars == (MU, SIGMA, R, C, S, G), scalars
    assert d_emp == D_EMP and pr_emp == PR_EMP
    assert grid == (GRID_LO, GRID_HI), grid
    assert products == [tuple(map(float, p))
                        for p in PRODUCTS], products
    assert budget == BUDGET, budget
    assert math.isclose(sum(PR_EMP), 1.0, abs_tol=1e-12)

    # ---- (A) Normal demand --------------------------
    cu, co = R - C + G, C - S
    cr = cu / (cu + co)
    z_star = norm.ppf(cr)
    q_star = MU + z_star * SIGMA
    q_int = round(q_star)
    short, left, sales, profit, fill, instock = \
        normal_stats(q_star, MU, SIGMA, R, C, S, G)
    mismatch = cu * short + co * left
    perfect = (R - C) * MU
    profit_mu = normal_stats(MU, MU, SIGMA, R, C, S, G)[3]
    profit_int = normal_stats(q_int, MU, SIGMA, R, C, S,
                              G)[3]

    # Independent witnesses for part A: trapezoid
    # integration against the density, and a fine-grid
    # maximisation over Q.
    x = np.linspace(MU - 12 * SIGMA, MU + 12 * SIGMA,
                    480001)
    pdf = norm.pdf(x, MU, SIGMA)
    integrand = (R * np.minimum(q_star, x)
                 + S * np.maximum(q_star - x, 0)
                 - C * q_star
                 - G * np.maximum(x - q_star, 0)) * pdf
    profit_quad = float(np.trapz(integrand, x))
    short_quad = float(np.trapz(
        np.maximum(x - q_star, 0) * pdf, x))
    assert math.isclose(profit_quad, profit, rel_tol=1e-7), \
        (profit_quad, profit)
    assert math.isclose(short_quad, short, rel_tol=1e-7), \
        (short_quad, short)
    q_grid = np.arange(MU - 3 * SIGMA, MU + 3 * SIGMA,
                       0.01)
    profits_grid = [normal_stats(q, MU, SIGMA, R, C, S,
                                 G)[3] for q in q_grid]
    q_grid_best = float(q_grid[int(np.argmax(profits_grid))])
    assert abs(q_grid_best - q_star) <= 0.01 + 1e-9, \
        (q_grid_best, q_star)

    # The part A claims.
    assert cr > 0.5 and q_star > MU
    assert fill > instock
    assert math.isclose(mismatch, perfect - profit,
                        rel_tol=1e-12)
    assert profit > profit_mu > 0
    assert 0 < profit - profit_int < 1

    service = []
    for t in TARGETS:
        zt = norm.ppf(t)
        qt = MU + zt * SIGMA
        st = normal_stats(qt, MU, SIGMA, R, C, S, G)
        service.append((t, zt, qt, st[3], profit - st[3],
                        st[4]))
        assert st[3] < profit  # service above optimum costs

    sens_rows = []
    for cu_k, co_k in SENS:
        cr_k = cu_k / (cu_k + co_k)
        z_k = norm.ppf(cr_k)
        q_k = MU + z_k * SIGMA
        short_k = SIGMA * (norm.pdf(z_k)
                           - z_k * (1 - norm.cdf(z_k)))
        left_k = SIGMA * (norm.pdf(z_k)
                          + z_k * norm.cdf(z_k))
        sens_rows.append((cu_k, co_k, cr_k, z_k, q_k,
                          cu_k * short_k + co_k * left_k,
                          norm.cdf(z_k),
                          1 - short_k / MU))
    # Mismatch cost at the optimum is (Cu+Co)*sigma*phi(z).
    for row in sens_rows:
        assert math.isclose(
            row[5], (row[0] + row[1]) * SIGMA
            * norm.pdf(row[3]), rel_tol=1e-12), row

    # ---- (B) Empirical discrete demand --------------
    d = np.asarray(D_EMP, dtype=float)
    p = np.asarray(PR_EMP, dtype=float)
    cdf = np.cumsum(p)
    mean_emp = float((d * p).sum())
    var_emp = float((p * (d - mean_emp) ** 2).sum())
    sd_emp = math.sqrt(var_emp)

    # Brute force wider than the script's grid, and over
    # the support points alone; ties to the smallest Q.
    wide = [(emp_stats(q)[3], q) for q in range(0, 201)]
    profit_e, q_emp = max(wide, key=lambda t: (t[0], -t[1]))
    support_best = max((emp_stats(q)[3], q) for q in D_EMP)
    assert support_best == (profit_e, q_emp), support_best
    runner = max(((emp_stats(q)[3], q)
                  for q in range(GRID_LO, GRID_HI + 1)
                  if q != q_emp),
                 key=lambda t: (t[0], -t[1]))
    profit_second, q_second = runner
    short_e, left_e, sales_e, _, fill_e, instock_e = \
        emp_stats(q_emp)
    q_cf = next(D_EMP[i] for i in range(len(D_EMP))
                if cdf[i] >= cr)
    profit_cf = emp_stats(q_cf)[3]
    profit_lo = emp_stats(q_emp - 10)[3]
    profit_hi = emp_stats(q_emp + 10)[3]

    q_norm = mean_emp + z_star * sd_emp
    q_norm_int = round(q_norm)
    profit_norm_emp = emp_stats(q_norm_int)[3]
    profit_pred = normal_stats(q_norm, mean_emp, sd_emp,
                               R, C, S, G)[3]
    profit_a_emp = emp_stats(q_int)[3]
    q_mean_int = round(mean_emp)
    profit_rm = emp_stats(q_mean_int)[3]

    # The part B claims.
    assert q_emp == q_cf and profit_e == profit_cf
    assert 0 < profit_e - profit_norm_emp \
        < 0.01 * profit_e  # normal approx: small loss
    assert profit_pred > profit_norm_emp  # and optimistic
    assert profit_e > profit_a_emp > profit_rm

    # ---- (C) Three products, one budget -------------
    pcu = [r_ - c_ + g_ for (_, _, r_, c_, _, g_)
           in PRODUCTS]
    pco = [c_ - s_ for (_, _, _, c_, s_, _) in PRODUCTS]
    uncon = []
    for (mu_i, sig_i, r_i, c_i, s_i, g_i), cu_i, co_i in \
            zip(PRODUCTS, pcu, pco):
        cr_i = cu_i / (cu_i + co_i)
        z_i = norm.ppf(cr_i)
        q_i = mu_i + z_i * sig_i
        prof_i = normal_stats(q_i, mu_i, sig_i, r_i, c_i,
                              s_i, g_i)[3]
        uncon.append((cr_i, z_i, q_i, c_i * q_i, prof_i))
    spend_u = sum(row[3] for row in uncon)
    profit_u = sum(row[4] for row in uncon)
    assert spend_u > BUDGET  # the budget binds

    def spend_at(lam):
        total = 0.0
        for (mu_i, sig_i, r_i, c_i, s_i, g_i), cu_i, co_i \
                in zip(PRODUCTS, pcu, pco):
            cr_i = (cu_i - lam * c_i) / (cu_i + co_i)
            total += c_i * (mu_i + norm.ppf(cr_i) * sig_i)
        return total

    lam_hi = 0.99 * min(cu_i / prod[3] for cu_i, prod
                         in zip(pcu, PRODUCTS))
    assert spend_at(0) > BUDGET > spend_at(lam_hi)
    lam = brentq(lambda v: spend_at(v) - BUDGET, 0,
                 lam_hi, xtol=1e-14)
    con = []
    for (mu_i, sig_i, r_i, c_i, s_i, g_i), cu_i, co_i in \
            zip(PRODUCTS, pcu, pco):
        cr_i = (cu_i - lam * c_i) / (cu_i + co_i)
        q_i = mu_i + norm.ppf(cr_i) * sig_i
        st = normal_stats(q_i, mu_i, sig_i, r_i, c_i, s_i,
                          g_i)
        con.append((cr_i, q_i, c_i * q_i, st[3], st[4],
                    st[5]))
    spend_c = sum(row[2] for row in con)
    profit_c = sum(row[3] for row in con)

    # Direct constrained maximisation as a second witness.
    def neg_profit(qs):
        return -sum(normal_stats(q, *prod)[3]
                    for q, prod in zip(qs, PRODUCTS))

    def neg_profit_jac(qs):
        # d(profit)/dQ = Cu*(1-F(Q)) - Co*F(Q).
        return np.array([
            -(cu_i * (1 - norm.cdf(q, prod[0], prod[1]))
              - co_i * norm.cdf(q, prod[0], prod[1]))
            for q, prod, cu_i, co_i
            in zip(qs, PRODUCTS, pcu, pco)])

    res = minimize(
        neg_profit, [0.8 * row[2] for row in uncon],
        jac=neg_profit_jac,
        method="SLSQP", bounds=[(0, None)] * 3,
        constraints=[{"type": "ineq",
                      "fun": lambda qs: BUDGET - sum(
                          PRODUCTS[i][3] * qs[i]
                          for i in range(3)),
                      "jac": lambda qs: np.array(
                          [-prod[3] for prod in PRODUCTS],
                          dtype=float)}],
        options={"ftol": 1e-9, "maxiter": 500})
    assert res.success, res.message
    for q_slsqp, row in zip(res.x, con):
        assert abs(q_slsqp - row[1]) < 1e-3, (q_slsqp, row)
    assert math.isclose(-res.fun, profit_c, rel_tol=1e-7), \
        (-res.fun, profit_c)

    # The part C claims.
    assert lam > 0
    assert all(con[i][1] < uncon[i][2] for i in range(3))
    assert math.isclose(spend_c, BUDGET, rel_tol=1e-9)
    assert 0 < profit_c < profit_u

    # ---- Expected printed values, in order ----------
    expected = [
        ("mean demand mu", MU, True),
        ("demand sd sigma", SIGMA, True),
        ("selling price r", R, True),
        ("unit cost c", C, True),
        ("salvage value s", S, True),
        ("shortage penalty g", G, True),
        ("underage cost Cu = r-c+g", cu, True),
        ("overage cost Co = c-s", co, True),
        ("critical fractile Cu/(Cu+Co)", cr, False),
        ("z at optimum", z_star, False),
        ("optimal stock Q*", q_star, False),
        ("Q* rounded", q_int, True),
        ("in-stock probability at Q*", instock, False),
        ("stockout probability at Q*", 1 - instock, False),
        ("expected shortage at Q*", short, False),
        ("expected leftover at Q*", left, False),
        ("expected sales at Q*", sales, False),
        ("fill rate at Q*", fill, False),
        ("sales revenue r*sales", R * sales, False),
        ("salvage revenue s*leftover", S * left, False),
        ("purchase cost c*Q*", C * q_star, False),
        ("shortage penalty g*shortage", G * short, False),
        ("expected profit at Q*", profit, False),
        ("mismatch cost Cu*short+Co*left", mismatch, False),
        ("perfect-information profit", perfect, True),
        ("value of perfect information",
         perfect - profit, False),
        ("expected profit at Q = mu", profit_mu, False),
        ("gain of Q* over Q = mu", profit - profit_mu,
         False),
        ("gain of Q* over Q = mu (%)",
         100 * (profit / profit_mu - 1), False),
        ("expected profit at rounded Q*", profit_int, False),
        ("rounding loss", profit - profit_int, False),
    ]
    for t, zt, qt, prof_t, penalty, fill_t in service:
        expected += [
            (f"service target {t}", t, False),
            (f"z for service {t}", zt, False),
            (f"Q for service {t}", qt, False),
            (f"expected profit at service {t}", prof_t,
             False),
            (f"profit penalty at service {t}", penalty,
             False),
            (f"fill rate at service {t}", fill_t, False),
        ]
    for cu_k, co_k, cr_k, z_k, q_k, mm_k, in_k, fill_k \
            in sens_rows:
        expected += [
            (f"sensitivity Cu={cu_k} Co={co_k} Cu", cu_k,
             True),
            (f"sensitivity Cu={cu_k} Co={co_k} Co", co_k,
             True),
            (f"sensitivity Cu={cu_k} Co={co_k} fractile",
             cr_k, False),
            (f"sensitivity Cu={cu_k} Co={co_k} z", z_k,
             False),
            (f"sensitivity Cu={cu_k} Co={co_k} Q", q_k,
             False),
            (f"sensitivity Cu={cu_k} Co={co_k} mismatch",
             mm_k, False),
            (f"sensitivity Cu={cu_k} Co={co_k} in-stock",
             in_k, False),
            (f"sensitivity Cu={cu_k} Co={co_k} fill rate",
             fill_k, False),
        ]
    expected.append(("empirical support points",
                     len(D_EMP), True))
    expected += [(f"empirical demand point {i + 1}",
                  D_EMP[i], True) for i in range(len(D_EMP))]
    expected += [(f"empirical probability {i + 1}",
                  PR_EMP[i], False)
                 for i in range(len(PR_EMP))]
    expected += [(f"empirical CDF {i + 1}", float(cdf[i]),
                  False) for i in range(len(D_EMP))]
    expected += [
        ("empirical mean", mean_emp, False),
        ("empirical variance", var_emp, False),
        ("empirical sd", sd_emp, False),
        ("enumeration grid low", GRID_LO, True),
        ("enumeration grid high", GRID_HI, True),
        ("enumeration grid count", GRID_HI - GRID_LO + 1,
         True),
        ("empirical optimal Q", q_emp, True),
        ("empirical optimal profit (brute force)",
         profit_e, False),
        ("empirical expected shortage", short_e, False),
        ("empirical expected leftover", left_e, False),
        ("empirical expected sales", sales_e, False),
        ("empirical fill rate", fill_e, False),
        ("empirical in-stock probability", instock_e,
         False),
        ("empirical runner-up Q", q_second, True),
        ("empirical runner-up profit", profit_second,
         False),
        ("empirical margin over runner-up",
         profit_e - profit_second, False),
        ("critical-fractile-rule Q", q_cf, True),
        ("critical-fractile-rule profit", profit_cf, False),
        ("empirical margin over fractile rule",
         profit_e - profit_cf, False),
        ("empirical profit at Q*-10", profit_lo, False),
        ("empirical profit at Q*+10", profit_hi, False),
        ("fitted-normal Q (continuous)", q_norm, False),
        ("fitted-normal Q (rounded)", q_norm_int, True),
        ("fitted-normal Q true empirical profit",
         profit_norm_emp, False),
        ("fitted-normal gap below empirical opt",
         profit_e - profit_norm_emp, False),
        ("fitted-normal gap (%)",
         100 * (1 - profit_norm_emp / profit_e), False),
        ("fitted-normal predicted profit", profit_pred,
         False),
        ("fitted-normal prediction error",
         profit_pred - profit_norm_emp, False),
        ("fitted-normal prediction error (%)",
         100 * (profit_pred / profit_norm_emp - 1), False),
        ("part A rounded Q* empirical profit",
         profit_a_emp, False),
        ("part A Q* gap below empirical opt",
         profit_e - profit_a_emp, False),
        ("part A Q* gap (%)",
         100 * (1 - profit_a_emp / profit_e), False),
        ("rounded empirical mean Q", q_mean_int, True),
        ("rounded mean empirical profit", profit_rm, False),
        ("rounded mean gap below empirical opt",
         profit_e - profit_rm, False),
        ("rounded mean gap (%)",
         100 * (1 - profit_rm / profit_e), False),
        ("number of products", len(PRODUCTS), True),
        ("purchase budget B", BUDGET, True),
    ]
    for i, prod in enumerate(PRODUCTS):
        for name, val in zip(["mu", "sigma", "r", "c", "s",
                              "g"], prod):
            expected.append(
                (f"product {i + 1} {name}", val, True))
    for i in range(len(PRODUCTS)):
        expected += [
            (f"product {i + 1} Cu", pcu[i], True),
            (f"product {i + 1} Co", pco[i], True),
        ]
    for i, (cr_i, z_i, q_i, spend_i, prof_i) in \
            enumerate(uncon):
        expected += [
            (f"product {i + 1} unconstrained fractile",
             cr_i, False),
            (f"product {i + 1} unconstrained z", z_i, False),
            (f"product {i + 1} unconstrained Q", q_i, False),
            (f"product {i + 1} unconstrained spend",
             spend_i, False),
            (f"product {i + 1} unconstrained profit",
             prof_i, False),
        ]
    expected += [
        ("unconstrained total spend", spend_u, False),
        ("unconstrained total profit", profit_u, False),
        ("unconstrained spend above budget",
         spend_u - BUDGET, False),
        ("budget multiplier lambda (Brent)", lam, False),
    ]
    for i, (cr_i, q_i, spend_i, prof_i, fill_i, in_i) in \
            enumerate(con):
        expected += [
            (f"product {i + 1} constrained fractile",
             cr_i, False),
            (f"product {i + 1} constrained Q", q_i, False),
            (f"product {i + 1} constrained spend",
             spend_i, False),
            (f"product {i + 1} constrained profit",
             prof_i, False),
            (f"product {i + 1} constrained fill rate",
             fill_i, False),
            (f"product {i + 1} constrained in-stock",
             in_i, False),
        ]
    expected += [
        ("constrained total spend", spend_c, False),
        ("constrained total profit", profit_c, False),
        ("budget slack", BUDGET - spend_c, False),
        ("budget profit loss", profit_u - profit_c, False),
        ("budget profit loss (%)",
         100 * (1 - profit_c / profit_u), False),
        ("budget utilisation (%)",
         100 * spend_c / BUDGET, False),
    ]

    printed = [float(x) for x in run_source(source).output]
    assert len(printed) == len(expected), (len(printed),
                                            len(expected))

    print(f"{'#':>3}  {'quantity':<46} {'Taraz (.m)':>12} "
          f"{'independent':>12}")
    for i, ((label, want, exact), got) in enumerate(
            zip(expected, printed)):
        print(f"{i + 1:>3}  {label:<46} {got:>12.10g} "
              f"{want:>12.10g}")
        if exact:
            assert got == want, \
                f"row {i + 1} {label}: {got} != {want}"
        else:
            assert math.isclose(got, want, rel_tol=1e-6,
                                abs_tol=1e-9), \
                f"row {i + 1} {label}: {got} != {want}"

    print(f"PASS {len(expected)}/{len(expected)}: printed "
          f"values match the independent recomputation "
          f"(SciPy loss function cross-checked by trapezoid "
          f"integration and a 0.01-step grid maximisation, "
          f"empirical optimum by brute force over Q = "
          f"0..200 and over the support points, budget "
          f"multiplier by Brent's method cross-checked "
          f"against SLSQP; integers exact, other values "
          f"rel. tol. 1e-6).")
    print(f"Normal: Cu={cu}, Co={co}, fractile "
          f"{cr:.10g}, Q*={q_star:.10g} (rounded {q_int}), "
          f"expected profit {profit:.10g}, fill rate "
          f"{fill:.10g}, in-stock {instock:.10g}.")
    print(f"Empirical: mean {mean_emp:.10g}, sd "
          f"{sd_emp:.10g}, optimum Q={q_emp} profit "
          f"{profit_e:.10g}; fitted-normal Q={q_norm:.10g} "
          f"(rounded {q_norm_int}) true profit "
          f"{profit_norm_emp:.10g}, gap "
          f"{profit_e - profit_norm_emp:.10g} "
          f"({100 * (1 - profit_norm_emp / profit_e):.4g}%).")
    print(f"Budget: unconstrained spend {spend_u:.10g} "
          f"profit {profit_u:.10g}; lambda {lam:.10g}, "
          f"constrained Q="
          f"{[round(row[1], 6) for row in con]}, spend "
          f"{spend_c:.10g}, profit {profit_c:.10g} "
          f"(-{100 * (1 - profit_c / profit_u):.4g}%).")


if __name__ == "__main__":
    main()
