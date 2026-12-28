#!/usr/bin/env python3
"""Independent checker for ssinv.m ((s,S) inventory).

The instance constants (lam, K, h, p, Dmax and the search grid)
are parsed out of ssinv.m itself and cross-checked against the
constants below, so the script and this checker cannot silently
disagree about the instance. Everything else is recomputed
independently from the specification in the .m header, by a
different algorithm: where the .m script evaluates a policy by
renewal-cycle recursions, this checker builds the Markov chain
of the on-hand level y at the start of a period (after the
ordering decision), y in (s, S], with transition
y -> S if y - D <= s else y - D, solves for its stationary
distribution with a linear system, and reads every per-period
average off that distribution. Demand probabilities come from
scipy.stats.poisson, truncated at Dmax and renormalised as
specified.

The decisive witness is exact: every (s,S) pair in a grid wider
than the .m search grid (s in [-10, 40], S <= 60) is evaluated
by the stationary-distribution method, so the printed optimum
is confirmed globally, strictly inside both grids, with its
runner-up in the .m grid. The best base-stock level and the
EOQ pair are likewise rebuilt from their definitions. The .m
script is run through Taraz (mr.run_source). Integers are
compared exactly; other values to 1e-6 relative (the script
prints %.10g), the discarded tail to 1e-12 absolute (it is a
1 - sum cancellation in the .m script).
"""
import math
import os
import re
import sys

import numpy as np
from scipy.stats import poisson

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

# Expected raw data, cross-checked against what ssinv.m declares.
LAM, K, H, P, DMAX = 10, 30, 1, 19, 35
S_MIN, S_MAX, BIG_S_MAX = -5, 30, 50

# Demand pmf from SciPy, truncated at DMAX and renormalised.
_raw = np.array([poisson.pmf(d, LAM) for d in range(DMAX + 1)])
TAIL = float(poisson.sf(DMAX, LAM))
PMF = _raw / _raw.sum()
MEAN_D = float(sum(d * PMF[d] for d in range(DMAX + 1)))


def parse_m_data(source):
    """Extract the instance constants from the .m source."""
    code = "\n".join(line.split("%")[0]
                     for line in source.splitlines())

    def scalar(name):
        return int(re.search(rf"\b{name}\s*=\s*(-?\d+)\s*;",
                             code).group(1))

    return (scalar("lam"), scalar("K"), scalar("h"),
            scalar("p"), scalar("Dmax"), scalar("s_min"),
            scalar("s_max"), scalar("S_max"))


def period_rewards(y):
    """(g(y), E[(y-D)+], E[(D-y)+], P(D<=y)) for one period
    starting with y on hand, from the demand pmf alone."""
    d = np.arange(DMAX + 1)
    ei = float(PMF @ np.maximum(y - d, 0))
    es = float(PMF @ np.maximum(d - y, 0))
    pn = float(PMF[d <= y].sum())
    return H * ei + P * es, ei, es, pn


def policy(s, big_s):
    """Per-period averages of (s,S) from the stationary
    distribution of the start-of-period on-hand level."""
    levels = list(range(s + 1, big_s + 1))
    m = len(levels)
    trans = np.zeros((m, m))
    for i, y in enumerate(levels):
        # Demand d < y - s: next level y - d (column y-d-s-1).
        stay = min(y - s, DMAX + 1)
        for d in range(stay):
            trans[i, y - d - s - 1] += PMF[d]
        # Demand d >= y - s: position falls to <= s, order to S.
        trans[i, m - 1] += PMF[stay:].sum()
    # Stationary distribution: pi = pi @ trans, sum(pi) = 1.
    a = trans.T - np.eye(m)
    a[-1, :] = 1.0
    b = np.zeros(m)
    b[-1] = 1.0
    pi = np.linalg.solve(a, b)
    assert abs(pi.sum() - 1) < 1e-9 and pi.min() > -1e-9
    rewards = np.array([period_rewards(y) for y in levels])
    g_avg, avg_inv, avg_short, p_nostock = pi @ rewards
    # An order is placed at the next review iff y - D <= s.
    freq = float(sum(pi[i] * PMF[min(y - s, DMAX + 1):].sum()
                     for i, y in enumerate(levels)))
    cost = K * freq + g_avg
    return {
        "s": s, "S": big_s, "cost": cost, "tau": 1.0 / freq,
        "freq": freq, "qty": LAM / freq, "avg_inv": avg_inv,
        "avg_short": avg_short,
        "fill": 100 * (1 - avg_short / LAM),
        "nostock": 100 * p_nostock, "setup": K * freq,
        "hold": H * avg_inv, "pen": P * avg_short,
    }


def block_rows(label, pol):
    return [
        (f"{label} s", pol["s"], True),
        (f"{label} S", pol["S"], True),
        (f"{label} average cost per period", pol["cost"], False),
        (f"{label} expected cycle length", pol["tau"], False),
        (f"{label} orders per period", pol["freq"], False),
        (f"{label} average order quantity", pol["qty"], False),
        (f"{label} average ending inventory",
         pol["avg_inv"], False),
        (f"{label} expected units short per period",
         pol["avg_short"], False),
        (f"{label} fill rate (%)", pol["fill"], False),
        (f"{label} P(no stockout) (%)", pol["nostock"], False),
        (f"{label} setup cost per period", pol["setup"], False),
        (f"{label} holding cost per period", pol["hold"], False),
        (f"{label} penalty cost per period", pol["pen"], False),
    ]


def main():
    with open(os.path.join(HERE, "ssinv.m"),
              encoding="utf-8") as fh:
        source = fh.read()
    assert parse_m_data(source) == (LAM, K, H, P, DMAX, S_MIN,
                                    S_MAX, BIG_S_MAX), \
        "ssinv.m data differs from the checker's constants"

    # Global optimum over a wider grid than the .m search grid,
    # plus the runner-up inside the .m grid.
    wide = [(policy(s, big_s)["cost"], s, big_s)
            for s in range(-10, 41)
            for big_s in range(s + 1, 61)]
    wide.sort()
    opt_cost, opt_s, opt_big_s = wide[0]
    assert S_MIN < opt_s < S_MAX and opt_big_s < BIG_S_MAX, \
        "optimum not strictly inside the .m grid"
    grid = sorted(c for c, s, big_s in wide
                  if S_MIN <= s <= S_MAX
                  and big_s <= BIG_S_MAX)
    n_policies = sum(BIG_S_MAX - s
                     for s in range(S_MIN, S_MAX + 1))
    assert len(grid) == n_policies
    runner_up = grid[1]

    # Newsvendor level, EOQ pair, best base-stock level.
    cf = P / (P + H)
    s_nv = next(y for y in range(-10, 61)
                if period_rewards(y)[3] >= cf)
    q_eoq = math.sqrt(2 * K * LAM / H)
    q_round = round(q_eoq)
    bs = min((policy(big_s - 1, big_s) for big_s in range(-4, 51)),
             key=lambda pol: pol["cost"])
    opt = policy(opt_s, opt_big_s)
    eoq = policy(s_nv, s_nv + q_round)
    assert bs["S"] == s_nv  # base-stock S is the NV quantile

    expected = [
        ("demand rate lam", LAM, True),
        ("setup cost K", K, True),
        ("holding cost h", H, True),
        ("penalty cost p", P, True),
        ("demand truncation Dmax", DMAX, True),
        ("discarded demand tail", TAIL, False),
        ("mean of truncated demand", MEAN_D, False),
        ("critical fractile p/(p+h)", cf, False),
        ("newsvendor level", s_nv, True),
        ("newsvendor one-period cost g", period_rewards(s_nv)[0],
         False),
        ("EOQ quantity", q_eoq, False),
        ("EOQ quantity rounded", q_round, True),
        ("grid s low", S_MIN, True),
        ("grid s high", S_MAX, True),
        ("grid S maximum", BIG_S_MAX, True),
        ("(s,S) pairs evaluated", n_policies, True),
        ("runner-up average cost", runner_up, False),
    ]
    for label, pol in (("optimal (s,S)", opt),
                       ("best base-stock", bs),
                       ("EOQ heuristic", eoq)):
        expected += block_rows(label, pol)
    expected += [
        ("base-stock gap over optimum", bs["cost"] - opt_cost,
         False),
        ("base-stock gap over optimum (%)",
         100 * (bs["cost"] / opt_cost - 1), False),
        ("EOQ gap over optimum", eoq["cost"] - opt_cost, False),
        ("EOQ gap over optimum (%)",
         100 * (eoq["cost"] / opt_cost - 1), False),
    ]

    printed = [float(v) for v in run_source(source).output]
    assert len(printed) == len(expected), (len(printed),
                                            len(expected))

    # The printed policy blocks themselves, from scratch: cost
    # split, cycle identities and fill rate must cohere.
    for at in (17, 30, 43):
        cost, tau, freq, qty = printed[at + 2:at + 6]
        short, fill = printed[at + 7], printed[at + 8]
        split = sum(printed[at + 10:at + 13])
        assert math.isclose(split, cost, rel_tol=1e-6), at
        assert math.isclose(freq * tau, 1, rel_tol=1e-6), at
        assert math.isclose(qty, LAM * tau, rel_tol=1e-6), at
        assert math.isclose(fill, 100 * (1 - short / LAM),
                            rel_tol=1e-6), at

    print(f"{'#':>3}  {'quantity':<48} {'Taraz (.m)':>12} "
          f"{'independent':>12}")
    for i, ((label, want, exact), got) in enumerate(
            zip(expected, printed)):
        print(f"{i + 1:>3}  {label:<48} {got:>12.10g} "
              f"{want:>12.10g}")
        if exact:
            assert got == want, \
                f"row {i + 1} {label}: {got} != {want}"
        else:
            # The tail is a 1 - sum cancellation in the .m
            # script, so it is compared absolutely (1e-12,
            # still far below the printed claim of 1e-9).
            atol = 1e-12 if label == "discarded demand tail" \
                else 1e-15
            assert math.isclose(got, want, rel_tol=1e-6,
                                abs_tol=atol), \
                f"row {i + 1} {label}: {got} != {want}"

    print(f"PASS: {len(expected)}/{len(expected)} printed "
          f"values match the independent recomputation "
          f"(stationary-distribution Markov chain vs the .m "
          f"renewal-cycle recursions, SciPy Poisson demand, "
          f"printed blocks checked for internal coherence; "
          f"integers exact, other values rel. tol. 1e-6).")
    print(f"Exact optimum (s,S) = ({opt_s}, {opt_big_s}) at "
          f"{opt_cost:.10g} per period, confirmed over "
          f"{len(wide)} pairs in the wider grid s in [-10,40], "
          f"S <= 60 (runner-up in the .m grid {runner_up:.10g}); "
          f"best base-stock S = {bs['S']} at {bs['cost']:.10g} "
          f"(gap {bs['cost'] - opt_cost:.10g} = "
          f"{100 * (bs['cost'] / opt_cost - 1):.4g}%), EOQ "
          f"heuristic ({eoq['s']}, {eoq['S']}) at "
          f"{eoq['cost']:.10g} (gap "
          f"{eoq['cost'] - opt_cost:.10g} = "
          f"{100 * (eoq['cost'] / opt_cost - 1):.4g}%).")


if __name__ == "__main__":
    main()
