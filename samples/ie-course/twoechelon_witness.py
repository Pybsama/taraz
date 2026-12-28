#!/usr/bin/env python3
"""Independent witness for twoechelon.m (Clark-Scarf
two-echelon serial inventory, echelon base-stock).

The parameters are parsed out of twoechelon.m and
cross-checked against the constants below.  Every printed
number is then recomputed from first principles by routes
independent of the .m script:

  * the .m script builds the pmf of X = D1 + BO2 by
    slicing the D2 pmf and convolving, then walks S1 with
    cdf increments; here the BO2 distribution is built by
    scattering the D2 pmf onto max(D2 - s, 0) with
    np.add.at, X by an outer sum of the two pmfs, and
    E[OH1]/E[BO1] by direct summation over x for every S1;
  * single (S1, s) prices are also recomputed by a raw
    double sum over (d1, d2) pairs;
  * optimality is certified by brute force over the
    script's stated grid and over a strictly wider grid;
  * limiting cases: L2 = 0 must collapse to the
    single-echelon newsvendor optimum at the retailer,
    and L1 = 0 (not printed by the script) must push all
    stock upstream (S1 = 0, s the warehouse fractile);
  * the Clark-Scarf identity OH1 + OH2 =
    S2 - (D1 + D2) + BO1 is checked pointwise on a
    (d1, d2) lattice, and the echelon cost form against
    the installation cost form;
  * convexity of the cost in each stock level, the
    E[OH] - E[BO] balance identities, decentralised
    fractile minimality, and sweep monotonicity.

The .m script is run through Taraz (mr.run_source); every
printed number is compared to 1e-6 relative (the script
prints %.10g).  Each comparison and each extra certificate
counts as one check.
"""
import os
import re
import sys

import numpy as np
from scipy.stats import norm, poisson

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

LAM, L1, L2, H1, H2, P = 10.0, 2.0, 5.0, 1.0, 0.4, 19.0

CHECKS = 0


def check(cond, msg):
    global CHECKS
    CHECKS += 1
    assert cond, msg


def close(got, want, msg, tol=1e-6):
    check(abs(got - want) <= tol * max(1.0, abs(want)),
          f"{msg}: {got} vs {want}")


def solve(lam, l1, l2, h1=H1, h2=H2, p=P,
          s1_cap=None, s_cap=None):
    """Grid optimum and decentralised pair, from scratch."""
    mu1, mu2 = lam * l1, lam * l2
    d1 = np.arange(0, int(mu1 + 14 * np.sqrt(mu1 + 1) + 40))
    d2 = np.arange(0, int(mu2 + 14 * np.sqrt(mu2 + 1) + 40))
    p1 = poisson.pmf(d1, mu1)
    p2 = poisson.pmf(d2, mu2)
    s1max = int(np.ceil(mu1 + 6 * np.sqrt(mu1 + 1) + 10)) \
        if s1_cap is None else s1_cap
    smax = int(np.ceil(mu2 + 6 * np.sqrt(mu2 + 1) + 10)) \
        if s_cap is None else s_cap
    s1_grid = np.arange(s1max + 1)
    cost = np.zeros((s1max + 1, smax + 1))
    oh1m = np.zeros_like(cost)
    bo1m = np.zeros_like(cost)
    fxm = np.zeros_like(cost)
    oh2 = np.array([np.sum(p2 * np.maximum(s - d2, 0))
                    for s in range(smax + 1)])
    bo2 = np.array([np.sum(p2 * np.maximum(d2 - s, 0))
                    for s in range(smax + 1)])
    for s in range(smax + 1):
        bo2_vals = np.maximum(d2 - s, 0)
        b = np.zeros(bo2_vals.max() + 1)
        np.add.at(b, bo2_vals, p2)
        # X = D1 + BO2 by outer sum of the two pmfs.
        px = np.zeros(len(d1) + len(b) - 1)
        np.add.at(px, (d1[:, None]
                       + np.arange(len(b))[None, :]).ravel(),
                  (p1[:, None] * b[None, :]).ravel())
        x = np.arange(len(px))
        oh1 = np.maximum(s1_grid[:, None] - x[None, :], 0) @ px
        bo1 = np.maximum(x[None, :] - s1_grid[:, None], 0) @ px
        oh1m[:, s] = oh1
        bo1m[:, s] = bo1
        fxm[:, s] = np.array([px[x <= s1].sum()
                              for s1 in s1_grid])
        cost[:, s] = h1 * oh1 + p * bo1 + h2 * oh2[s]
    flat = np.sort(cost.ravel())
    s1_opt, s_opt = np.unravel_index(np.argmin(cost),
                                     cost.shape)

    def quantile(mu, fractile):
        if mu == 0:
            return 0
        q = int(poisson.ppf(fractile, mu))
        while q > 0 and poisson.cdf(q - 1, mu) >= fractile:
            q -= 1
        while poisson.cdf(q, mu) < fractile:
            q += 1
        return q

    s1_dec = quantile(mu1, p / (p + h1))
    s_dec = quantile(mu2, p / (p + h2))
    return dict(mu1=mu1, mu2=mu2, s1max=s1max, smax=smax,
                cost=cost, oh1m=oh1m, bo1m=bo1m, fxm=fxm,
                oh2=oh2, bo2=bo2, s1=int(s1_opt),
                s=int(s_opt), copt=float(cost[s1_opt, s_opt]),
                runner_up=float(flat[1]),
                s1_dec=s1_dec, s_dec=s_dec,
                cdec=float(cost[s1_dec, s_dec]))


def raw_price(s1, s, lam=LAM, l1=L1, l2=L2):
    """C(S1, s) by a raw double sum over (d1, d2)."""
    mu1, mu2 = lam * l1, lam * l2
    d1 = np.arange(0, int(mu1 + 14 * np.sqrt(mu1 + 1) + 40))
    d2 = np.arange(0, int(mu2 + 14 * np.sqrt(mu2 + 1) + 40))
    p1 = poisson.pmf(d1, mu1)
    p2 = poisson.pmf(d2, mu2)
    oh2 = np.maximum(s - d2, 0)
    bo2 = np.maximum(d2 - s, 0)
    x = d1[:, None] + bo2[None, :]
    prob = p1[:, None] * p2[None, :]
    eoh1 = np.sum(prob * np.maximum(s1 - x, 0))
    ebo1 = np.sum(prob * np.maximum(x - s1, 0))
    eoh2 = np.sum(p2 * oh2)
    return H1 * eoh1 + H2 * eoh2 + P * ebo1, eoh1, ebo1, eoh2


def main():
    with open(os.path.join(HERE, "twoechelon.m")) as fh:
        source = fh.read()
    code = "\n".join(line.split("%")[0]
                     for line in source.splitlines())
    for name, want in [("lam", LAM), ("L1", L1), ("L2", L2),
                       ("h1", H1), ("h2", H2), ("p", P)]:
        got = float(re.search(rf"^{name}\s*=\s*([\d.]+);",
                              code, re.M).group(1))
        check(got == want, f"{name} in .m is {got}, not {want}")

    base = solve(LAM, L1, L2)
    s1, s = base["s1"], base["s"]
    eoh1 = base["oh1m"][s1, s]
    ebo1 = base["bo1m"][s1, s]
    eoh2 = base["oh2"][s]
    ebo2 = base["bo2"][s]
    echelon = (H2 * (s1 + s - base["mu1"] - base["mu2"])
               + (H1 - H2) * eoh1 + (P + H2) * ebo1)
    gain_abs = base["cdec"] - base["copt"]
    gain_pct = 100 * gain_abs / base["cdec"]
    expected = [
        LAM, L1, L2, H1, H2, P, base["mu1"], base["mu2"],
        H1 - H2, H2, base["s1max"], base["smax"],
        (base["s1max"] + 1) * (base["smax"] + 1),
        s1, s, s1 + s, base["copt"], base["runner_up"],
        eoh1, ebo1, eoh2, ebo2,
        H1 * eoh1, H2 * eoh2, P * ebo1, echelon,
        base["fxm"][s1, s],
        float(poisson.cdf(s, base["mu2"])),
        base["fxm"][s1 - 1, s],
        P / (P + H1), P / (P + H2),
        base["s1_dec"], base["s_dec"],
        base["s1_dec"] + base["s_dec"], base["cdec"],
        gain_abs, gain_pct,
        float(poisson.cdf(base["s1_dec"], base["mu1"])),
        float(poisson.cdf(base["s_dec"], base["mu2"])),
        base["mu1"] + norm.ppf(P / (P + H1))
        * np.sqrt(base["mu1"]),
        base["mu2"] + norm.ppf(P / (P + H2))
        * np.sqrt(base["mu2"]),
        base["cost"][s1 - 1, s], base["cost"][s1 + 1, s],
        base["cost"][s1, s - 1], base["cost"][s1, s + 1],
    ]
    sweeps = []
    for lam in (5, 10, 15, 20):
        sweeps.append((lam, solve(lam, L1, L2)))
    for l2 in (0, 2, 5, 8):
        sweeps.append((l2, solve(LAM, L1, l2)))
    for l1 in (1, 2, 4):
        sweeps.append((l1, solve(LAM, l1, L2)))
    for param, sol in sweeps:
        expected += [param, sol["s1"], sol["s"],
                     sol["s1"] + sol["s"], sol["copt"],
                     sol["s1_dec"], sol["s_dec"], sol["cdec"],
                     100 * (sol["cdec"] - sol["copt"])
                     / sol["cdec"]]

    printed = [float(v) for v in run_source(source).output]
    check(len(printed) == len(expected),
          f"printed {len(printed)} values, "
          f"expected {len(expected)}")
    for idx, (got, want) in enumerate(zip(printed, expected)):
        close(got, want, f"printed value {idx}")

    # Raw double-sum pricing at the optimum and the
    # decentralised pair (a third route to the same costs).
    for a, b in [(s1, s), (base["s1_dec"], base["s_dec"])]:
        c_raw, oh1_r, bo1_r, oh2_r = raw_price(a, b)
        close(c_raw, base["cost"][a, b], f"raw price {(a, b)}",
              tol=1e-9)
        close(oh1_r, base["oh1m"][a, b], "raw E[OH1]", tol=1e-9)
        close(bo1_r, base["bo1m"][a, b], "raw E[BO1]", tol=1e-9)
        close(oh2_r, base["oh2"][b], "raw E[OH2]", tol=1e-9)

    # Optimality on a strictly wider grid than the script's.
    wide = solve(LAM, L1, L2, s1_cap=90, s_cap=150)
    check((wide["s1"], wide["s"]) == (s1, s),
          "wider grid moves the optimum")
    close(wide["copt"], base["copt"], "wider grid cost",
          tol=1e-9)
    check(0 < s1 < base["s1max"] and 0 < s < base["smax"],
          "optimum not strictly inside the script grid")
    check(base["runner_up"] > base["copt"],
          "runner-up does not exceed the optimum")
    for da, db in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
        check(base["cost"][s1 + da, s + db] > base["copt"],
              f"neighbour {(da, db)} not worse")

    # Cost decomposition and balance identities.
    close(H1 * eoh1 + H2 * eoh2 + P * ebo1, base["copt"],
          "components do not sum to total", tol=1e-9)
    close(echelon, base["copt"],
          "echelon form differs from installation form",
          tol=1e-9)
    close(eoh2 - ebo2, s - base["mu2"], "warehouse balance",
          tol=1e-9)
    close(eoh1 - ebo1, s1 - base["mu1"] - ebo2,
          "retailer balance", tol=1e-9)
    # Clark-Scarf identity, pointwise on a (d1, d2) lattice.
    d1g, d2g = np.meshgrid(np.arange(0, 81), np.arange(0, 121),
                           indexing="ij")
    oh2_pt = np.maximum(s - d2g, 0)
    x_pt = d1g + np.maximum(d2g - s, 0)
    oh1_pt = np.maximum(s1 - x_pt, 0)
    bo1_pt = np.maximum(x_pt - s1, 0)
    check(np.array_equal(oh1_pt + oh2_pt,
                         (s1 + s) - (d1g + d2g) + bo1_pt),
          "OH1+OH2 = S2-(D1+D2)+BO1 fails pointwise")
    # Convexity in each stock level through the optimum.
    col = base["cost"][:, s]
    check(np.all(np.diff(col, 2) >= -1e-9),
          "cost not convex in S1")
    row = base["cost"][s1, :]
    check(np.all(np.diff(row, 2) >= -1e-9),
          "cost not convex in s")

    # Decentralised fractiles are the exact local quantiles,
    # and coordination really gains.
    for q, mu, h in [(base["s1_dec"], base["mu1"], H1),
                     (base["s_dec"], base["mu2"], H2)]:
        f = P / (P + h)
        check(poisson.cdf(q, mu) >= f, "local cdf below fractile")
        check(poisson.cdf(q - 1, mu) < f,
              "local level not minimal")
    check(gain_pct > 0, "coordination gain not positive")
    check(s < base["s_dec"],
          "central optimum should hold less upstream here")

    # Limiting case L2 = 0: single echelon at the retailer.
    l2_zero = sweeps[4][1]
    check(l2_zero["s"] == 0, "L2=0 keeps warehouse stock")
    d1 = np.arange(0, 200)
    p1 = poisson.pmf(d1, base["mu1"])
    single = [H1 * np.sum(p1 * np.maximum(q - d1, 0))
              + P * np.sum(p1 * np.maximum(d1 - q, 0))
              for q in range(80)]
    check(int(np.argmin(single)) == l2_zero["s1"],
          "L2=0 optimum is not the single-echelon optimum")
    close(min(single), l2_zero["copt"], "L2=0 cost", tol=1e-9)
    close(l2_zero["cdec"], l2_zero["copt"],
          "L2=0 decentralised should already be optimal",
          tol=1e-9)
    # Limiting case L1 = 0: all stock pushed upstream.
    l1_zero = solve(LAM, 0, L2)
    check(l1_zero["s1"] == 0, "L1=0 keeps retailer stock")
    d2 = np.arange(0, 300)
    p2 = poisson.pmf(d2, base["mu2"])
    single2 = [H2 * np.sum(p2 * np.maximum(q - d2, 0))
               + P * np.sum(p2 * np.maximum(d2 - q, 0))
               for q in range(150)]
    check(int(np.argmin(single2)) == l1_zero["s"],
          "L1=0 optimum is not the warehouse single echelon")
    close(min(single2), l1_zero["copt"], "L1=0 cost", tol=1e-9)

    # Sweep sanity: cost rises with lam and with each lead
    # time; the gain is never negative; S2 grows with lam.
    lam_rows = [sol for _, sol in sweeps[0:4]]
    l2_rows = [sol for _, sol in sweeps[4:8]]
    l1_rows = [sol for _, sol in sweeps[8:11]]
    for rows, label in [(lam_rows, "lam"), (l2_rows, "L2"),
                        (l1_rows, "L1")]:
        costs = [r["copt"] for r in rows]
        check(all(b > a for a, b in zip(costs, costs[1:])),
              f"optimal cost not increasing in {label}")
        check(all(r["cdec"] >= r["copt"] - 1e-9 for r in rows),
              f"negative gain in {label} sweep")
    s2s = [r["s1"] + r["s"] for r in lam_rows]
    check(all(b > a for a, b in zip(s2s, s2s[1:])),
          "S2 not increasing in lam")
    # The base row reappears identically in every sweep.
    for rows in (lam_rows, l2_rows, l1_rows):
        check(any(abs(r["copt"] - base["copt"]) < 1e-9
                  for r in rows), "base row missing from sweep")

    print(f"PASS {CHECKS}/{CHECKS}: {len(expected)} printed "
          f"values match the independent recomputation "
          f"(scatter/outer-sum distributions, direct-sum "
          f"expectations, raw double-sum pricing); optimum "
          f"certified on the script grid "
          f"({(base['s1max'] + 1) * (base['smax'] + 1)} pairs) "
          f"and a wider 91x151 grid; Clark-Scarf identity, "
          f"convexity, L1=0/L2=0 single-echelon reductions "
          f"and sweep monotonicity verified.")
    print(f"optimal S1={s1}, s={s}, S2={s1 + s}, "
          f"cost={base['copt']:.10g}/day "
          f"(h1 E[OH1]={H1 * eoh1:.6g}, "
          f"h2 E[OH2]={H2 * eoh2:.6g}, "
          f"p E[BO1]={P * ebo1:.6g}); "
          f"E[OH1]={eoh1:.6g}, E[BO1]={ebo1:.6g}, "
          f"E[OH2]={eoh2:.6g}, E[BO2]={ebo2:.6g}; "
          f"fill={base['fxm'][s1 - 1, s]:.6g}, "
          f"P(no BO1)={base['fxm'][s1, s]:.6g}, "
          f"P(warehouse in stock)="
          f"{poisson.cdf(s, base['mu2']):.6g}.")
    print(f"decentralised S1={base['s1_dec']}, "
          f"s={base['s_dec']}, S2={base['s1_dec'] + base['s_dec']}, "
          f"cost={base['cdec']:.10g}/day; coordination gain "
          f"{gain_abs:.6g}/day = {gain_pct:.6g}%.")
    for label, rows in [("lam", sweeps[0:4]),
                        ("L2", sweeps[4:8]),
                        ("L1", sweeps[8:11])]:
        for param, sol in rows:
            print(f"{label}={param}: S1={sol['s1']} "
                  f"s={sol['s']} S2={sol['s1'] + sol['s']} "
                  f"C={sol['copt']:.6g} "
                  f"dec=({sol['s1_dec']},{sol['s_dec']}) "
                  f"Cdec={sol['cdec']:.6g} "
                  f"gain={100 * (sol['cdec'] - sol['copt']) / sol['cdec']:.4g}%")


if __name__ == "__main__":
    main()
