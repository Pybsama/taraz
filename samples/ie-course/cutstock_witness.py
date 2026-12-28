#!/usr/bin/env python3
"""Independent witness for cutstock.m (1-D cutting stock).

The raw instance (piece lengths, base demands, base and
alternative stock lengths, demand growth factor, DP unit)
is parsed out of cutstock.m and cross-checked against the
constants below, so script and witness cannot silently
disagree about the instance. Every printed number is then
checked by routes that do not reuse the .m code:

  * ALL cutting patterns are enumerated from scratch for
    each case (base, demand +20%, stock 7500 mm) and the
    full-pattern LP relaxation and integer program are
    solved with SciPy/HiGHS (linprog / milp). The printed
    LP optimum must equal the enumerated LP optimum and
    the printed integer bar count the enumerated integer
    optimum -- so the column-generation bound and the
    integer solution over generated patterns only are
    both proved against the complete pattern set;
  * the printed dual prices pi are validated as a
    certificate: pi >= 0 and pi . a <= 1 for EVERY
    enumerated pattern a (dual feasibility over the full
    set, which is exactly what the pricing knapsack
    certifies), with dem . pi equal to the LP optimum
    (strong duality);
  * the printed patterns, LP counts, integer counts and
    rounded-up counts are validated as certificates:
    every pattern fits the stock, used length and trim
    recompute, patterns are distinct and start with the
    five single-length patterns, LP production meets
    demand and sums to the LP optimum, integer production
    and surplus recompute and meet demand, the integer
    count equals ceil(LP optimum) (the in-script proof
    of optimality), rounding counts are ceil of the
    printed LP counts;
  * the column-generation history is checked for shape:
    one pattern added per non-final iteration, RMP
    objectives strictly decreasing to the LP optimum,
    pricing values above 1 until the final iteration,
    where the best pattern values at most 1;
  * first-fit decreasing, waste split (trim /
    overproduction / total), waste percents, integrality
    gap and the sensitivity deltas are recomputed from
    the raw data.

The .m script is run through Taraz (mr.run_source);
integers, counts and lengths are compared exactly, the
rest to 1e-6 relative (the script prints %.10g).
"""
import math
import os
import re
import sys

import numpy as np
from scipy import sparse
from scipy.optimize import Bounds, LinearConstraint, linprog, milp

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

# Expected raw data, cross-checked against cutstock.m.
LENS = [2650, 2200, 1850, 1300, 850]
DEM = [41, 58, 73, 99, 130]
LBASE, GROWTH, LALT, UNIT = 6000, 1.2, 7500, 50
M = len(LENS)


def parse_m_data(source):
    """Extract lens/dem/Lbase/growth/Lalt/unit."""
    code = "\n".join(line.split("%")[0]
                     for line in source.splitlines())

    def vec(name):
        body = re.search(rf"\b{name}\s*=\s*\[(.*?)\];",
                         code, re.S).group(1)
        return [int(float(v)) for v in body.split()]

    def scalar(name):
        return float(re.search(rf"\b{name}\s*=\s*([\d.]+);",
                               code).group(1))

    return (vec("lens"), vec("dem"), int(scalar("Lbase")),
            scalar("growth"), int(scalar("Lalt")),
            int(scalar("unit")))


def all_patterns(stock):
    """Every nonzero count vector fitting the stock."""
    pats = []

    def rec(i, rem, cur):
        if i == M:
            if any(cur):
                pats.append(tuple(cur))
            return
        for k in range(rem // LENS[i] + 1):
            cur.append(k)
            rec(i + 1, rem - k * LENS[i], cur)
            cur.pop()

    rec(0, stock, [])
    return pats


def full_solve(stock, dem):
    """LP optimum and integer optimum over ALL patterns,
    by HiGHS; also returns the pattern list."""
    pats = all_patterns(stock)
    a = np.array(pats, dtype=float).T      # M x P
    lp = linprog(np.ones(len(pats)), A_ub=-a,
                 b_ub=-np.array(dem, dtype=float),
                 bounds=(0, None), method="highs")
    assert lp.status == 0, lp.message
    ilp = milp(np.ones(len(pats)),
               integrality=np.ones(len(pats)),
               bounds=Bounds(0, np.inf),
               constraints=LinearConstraint(
                   sparse.csr_matrix(a), dem, np.inf))
    assert ilp.status == 0, ilp.message
    return pats, float(lp.fun), int(round(ilp.fun))


def ffd(stock, dem):
    """First-fit decreasing on the expanded piece list."""
    items = []
    for length, d in zip(LENS, dem):
        items += [length] * d
    items.sort(reverse=True)
    room = []
    for it in items:
        for b in range(len(room)):
            if room[b] >= it:
                room[b] -= it
                break
        else:
            room.append(stock - it)
    return len(room)


def main():
    with open(os.path.join(HERE, "cutstock.m"),
              encoding="utf-8") as fh:
        source = fh.read()
    assert parse_m_data(source) == (LENS, DEM, LBASE,
                                    GROWTH, LALT, UNIT), \
        "cutstock.m data differs from witness constants"
    assert all(v % UNIT == 0 for v in LENS + [LBASE, LALT])

    dem2 = [math.ceil(GROWTH * d) for d in DEM]
    cases = [(LBASE, DEM), (LBASE, dem2), (LALT, DEM)]
    solved = [full_solve(stock, dem) for stock, dem in cases]

    # Instance claims the .m header and the note make:
    # (all patterns, LP optimum, integer optimum,
    #  CG iterations, final patterns, rounding, FFD).
    claims = [(72, 104.27777777777779, 105, 7, 11, 107, 110),
              (72, 125.83333333333333, 126, 7, 11, 128, 133),
              (154, 81.47727272727273, 82, 10, 14, 83, 84)]
    for (pats, lp_opt, int_opt), claim in zip(solved, claims):
        assert len(pats) == claim[0]
        assert math.isclose(lp_opt, claim[1], rel_tol=1e-9)
        assert int_opt == claim[2]
        assert int_opt == math.ceil(lp_opt - 1e-9)

    printed = [float(v) for v in run_source(source).output]
    pos = [0]
    checks = [0]

    def take(label, want, exact=False):
        got = printed[pos[0]]
        pos[0] += 1
        checks[0] += 1
        if exact:
            assert got == want, \
                f"row {pos[0]} {label}: {got} != {want}"
        else:
            assert math.isclose(got, want, rel_tol=1e-6,
                                abs_tol=1e-9), \
                f"row {pos[0]} {label}: {got} != {want}"
        return got

    def take_raw(label):
        got = printed[pos[0]]
        pos[0] += 1
        checks[0] += 1
        return got

    take("lengths", M, True)
    for i in range(M):
        take(f"lens({i + 1})", LENS[i], True)
    take("DP unit", UNIT, True)

    summaries = []
    for ci, ((stock, dem), (pats, lp_opt, int_opt),
             claim) in enumerate(zip(cases, solved, claims)):
        label = ["base", "demand+20%", "stock7500"][ci]
        total_len = sum(l * d for l, d in zip(LENS, dem))
        take(f"{label} stock length", stock, True)
        for i in range(M):
            take(f"{label} dem({i + 1})", dem[i], True)
        take(f"{label} total demanded length", total_len, True)
        take(f"{label} length lower bound", total_len / stock)
        take(f"{label} ceil length bound",
             math.ceil(total_len / stock), True)
        iters = int(take(f"{label} CG iterations",
                         claim[3], True))
        ncols = int(take(f"{label} final patterns",
                         claim[4], True))
        assert ncols == M + iters - 1, (label, ncols, iters)

        hist_obj, hist_price = [], []
        for k in range(iters):
            hist_obj.append(take_raw(f"{label} RMP objective"))
            price = take_raw(f"{label} pricing value")
            hist_price.append(price)
            take(f"{label} reduced cost", 1 - price)
        assert all(hist_obj[k] > hist_obj[k + 1]
                   for k in range(iters - 1)), label
        assert math.isclose(hist_obj[-1], lp_opt,
                            rel_tol=1e-6), label
        assert all(p > 1 for p in hist_price[:-1]), label
        assert hist_price[-1] <= 1 + 1e-6, label

        patterns, lp_x, int_x, round_x = [], [], [], []
        for j in range(ncols):
            pat = tuple(int(take_raw(f"{label} pattern count"))
                        for _ in range(M))
            patterns.append(pat)
            used = sum(l * c for l, c in zip(LENS, pat))
            assert 0 < used <= stock, (label, pat)
            take(f"{label} pattern used length", used, True)
            take(f"{label} pattern trim", stock - used, True)
            lp_x.append(take_raw(f"{label} LP count"))
            int_x.append(int(take_raw(f"{label} integer count")))
            round_x.append(int(take_raw(f"{label} rounded count")))
        assert len(set(patterns)) == ncols, label
        for i in range(M):       # initial single-length set
            want = tuple(stock // LENS[i] if k == i else 0
                         for k in range(M))
            assert patterns[i] == want, (label, i, patterns[i])
        assert all(v >= -1e-9 for v in lp_x), label
        assert math.isclose(sum(lp_x), lp_opt, rel_tol=1e-6), label
        for i in range(M):
            made = sum(patterns[j][i] * lp_x[j]
                       for j in range(ncols))
            assert made >= dem[i] - 1e-6, (label, i, made)
        assert all(v >= 0 for v in int_x), label
        assert sum(int_x) == int_opt, label
        for j in range(ncols):
            assert round_x[j] == math.ceil(lp_x[j] - 1e-6), \
                (label, j, round_x[j], lp_x[j])

        pi = [take_raw(f"{label} dual price") for _ in range(M)]
        assert all(v >= -1e-12 for v in pi), label
        worst = max(sum(p * c for p, c in zip(pi, pat))
                    for pat in pats)
        assert worst <= 1 + 1e-6, (label, worst)
        take(f"{label} dem.pi", sum(d * p for d, p in zip(dem, pi)))
        # Printed pi is rounded to 10 digits, so dem.pi
        # recomputed from it differs from the full-precision
        # gap by ~1e-9; the gap itself must be ~0.
        gap = take_raw(f"{label} strong duality gap")
        assert abs(gap) <= 1e-9, (label, gap)
        take(f"{label} LP optimum", lp_opt)
        take(f"{label} ceil LP optimum",
             math.ceil(lp_opt - 1e-9), True)
        take(f"{label} integer bars", int_opt, True)
        produced = [sum(patterns[j][i] * int_x[j]
                        for j in range(ncols)) for i in range(M)]
        for i in range(M):
            take(f"{label} produced({i + 1})", produced[i], True)
            assert produced[i] >= dem[i], (label, i)
        for i in range(M):
            take(f"{label} surplus({i + 1})",
                 produced[i] - dem[i], True)
        trim = int_opt * stock - sum(
            l * p for l, p in zip(LENS, produced))
        over = sum(l * (p - d)
                   for l, p, d in zip(LENS, produced, dem))
        waste = int_opt * stock - total_len
        assert trim + over == waste, label
        waste_pct = 100 * waste / (int_opt * stock)
        take(f"{label} trim waste", trim, True)
        take(f"{label} overproduction", over, True)
        take(f"{label} total waste", waste, True)
        take(f"{label} waste %", waste_pct)
        take(f"{label} trim %", 100 * trim / (int_opt * stock))
        take(f"{label} integrality gap", int_opt - lp_opt)
        take(f"{label} integrality gap %",
             100 * (int_opt / lp_opt - 1))
        take(f"{label} rounding bars", claim[5], True)
        assert sum(round_x) == claim[5], label
        take(f"{label} rounding excess",
             claim[5] - int_opt, True)
        ffd_bars = ffd(stock, dem)
        assert ffd_bars == claim[6], (label, ffd_bars)
        take(f"{label} FFD bars", ffd_bars, True)
        take(f"{label} FFD excess", ffd_bars - int_opt, True)
        take(f"{label} linprog exitflag", 1, True)
        take(f"{label} intlinprog exitflag", 1, True)
        summaries.append((lp_opt, int_opt, waste_pct, iters,
                          ncols, len(pats)))

    for a, b in [(1, 0), (2, 0)]:
        take("sensitivity LP delta",
             summaries[a][0] - summaries[b][0])
        take("sensitivity integer delta",
             summaries[a][1] - summaries[b][1], True)
        take("sensitivity waste % delta",
             summaries[a][2] - summaries[b][2])

    assert pos[0] == len(printed), (pos[0], len(printed))
    assert checks[0] == len(printed)

    print(f"PASS {checks[0]}/{len(printed)}: printed values "
          f"match the independent recomputation (all patterns "
          f"enumerated per case and LP/integer optima solved "
          f"over the full pattern set with HiGHS; printed "
          f"dual prices feasible for every enumerated "
          f"pattern with strong duality; printed patterns "
          f"and LP/integer/rounding counts validated as "
          f"certificates; CG history, FFD, waste split and "
          f"sensitivity deltas recomputed; integers exact, "
          f"other values rel. tol. 1e-6).")
    for (stock, dem), (lp_opt, int_opt, waste_pct, iters,
                       ncols, npats), claim in zip(
                           cases, summaries, claims):
        print(f"L={stock}, dem={dem}: {npats} patterns "
              f"enumerated; CG {iters} iterations, {ncols} "
              f"patterns generated incl. initial; LP bound "
              f"{lp_opt:.10g}, integer optimum {int_opt} "
              f"(= ceil LP), integrality gap "
              f"{int_opt - lp_opt:.10g} bars "
              f"({100 * (int_opt / lp_opt - 1):.10g}%), waste "
              f"{waste_pct:.10g}%; rounding {claim[5]}, "
              f"FFD {claim[6]}.")


if __name__ == "__main__":
    main()
