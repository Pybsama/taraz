#!/usr/bin/env python3
"""Independent witness for taguchi.m (Taguchi L9 robust design).

The orthogonal array and the 9-by-3 response matrix are parsed
out of taguchi.m and cross-checked against the constants below,
so script and witness cannot silently disagree about the data.
Everything else is recomputed here from first principles with
NumPy/SciPy, independently of the .m code:

  * array validity is asserted directly: every level occurs
    3 times in every column and every pair of columns contains
    all 9 level combinations exactly once (strength-2 OA);
  * eta per run is -10*log10(mean(y^2)) (smaller-the-better),
    level means / deltas / ranks come from boolean masks, and
    the ANOVA sums of squares are checked two ways: the
    level-mean formula the .m uses, and the saturated additive
    model fitted by least squares on effect-coded dummies,
    whose fitted values must reproduce the 9 etas exactly and
    whose 81-combination enumeration must peak at A3B1C2D3;
  * the F critical value is scipy.stats.f.ppf(0.95, 1, 2), the
    pooled error variance is SS_D/2, and the Taguchi
    confirmation interval uses n_eff = 9/(1+6) = 9/7;
  * the doubled-noise what-if rebuilds each run's mean square
    as ybar^2 + 2*(mean(y^2) - ybar^2) from the raw data.

The instance claims are asserted, not assumed: factor ranking
by delta is A > B > C > D with contributions about
63.2 / 23.5 / 12.2 / 1.1 percent (summing to 100, the array
being saturated); D's contribution under 2% justifies pooling
it for the error term and setting it at its cheapest level;
the chosen optimum A3B1C2D1 is not one of the 9 runs; the
predicted eta beats the best observed run (run 7, A3B1C3D2);
the eta sacrificed by cheap D is smaller than the CI half
width; doubling the confirmation replicates from 3 to 6
narrows the interval by less than 10% because the 1/n_eff
prediction term dominates; and doubling the noise variance
leaves every factor's best level unchanged while predicted
eta drops by only about 0.04 dB. The .m script is run through
Taraz (mr.run_source); integers are compared exactly, other
values to 1e-6 relative (the script prints %.10g).
"""
import itertools
import math
import os
import re
import sys

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

OA = np.array([[1, 1, 1, 1], [1, 2, 2, 2], [1, 3, 3, 3],
               [2, 1, 2, 3], [2, 2, 3, 1], [2, 3, 1, 2],
               [3, 1, 3, 2], [3, 2, 1, 3], [3, 3, 2, 1]])
Y = np.array([[8.955, 9.205, 9.380], [8.735, 8.985, 9.160],
              [9.885, 10.135, 10.310], [5.925, 6.375, 6.690],
              [8.385, 8.835, 9.150], [9.075, 9.525, 9.840],
              [4.775, 5.625, 6.220], [6.355, 7.205, 7.800],
              [5.775, 6.625, 7.220]])
NAMES = "ABCD"


def parse_m_data(source):
    code = "\n".join(line.split("%")[0]
                     for line in source.splitlines())

    def matrix(name):
        body = re.search(rf"\b{name}\s*=\s*\[(.*?)\];", code,
                         re.S).group(1)
        return np.array([[float(v) for v in row.split()]
                         for row in body.split(";") if row.split()])

    return matrix("OA"), matrix("Y")


def level_means(values):
    """Mean of values at each level of each factor (4-by-3)."""
    return np.array([[values[OA[:, f] == lev].mean()
                      for lev in (1, 2, 3)] for f in range(4)])


def main():
    with open(os.path.join(HERE, "taguchi.m")) as fh:
        source = fh.read()
    oa_m, y_m = parse_m_data(source)
    assert np.array_equal(oa_m, OA) and np.array_equal(y_m, Y)

    # Orthogonal-array validity, from the definition.
    for f in range(4):
        assert [int((OA[:, f] == lev).sum()) for lev in (1, 2, 3)] \
            == [3, 3, 3]
    for f, g in itertools.combinations(range(4), 2):
        pairs = {(int(a), int(b)) for a, b in OA[:, [f, g]]}
        assert pairs == set(itertools.product((1, 2, 3), repeat=2))

    r = 3
    ybar = Y.mean(axis=1)
    sd = Y.std(axis=1, ddof=1)
    eta = -10.0 * np.log10((Y ** 2).mean(axis=1))
    grand = eta.mean()
    lev_eta = level_means(eta)
    lev_ybar = level_means(ybar)
    delta = lev_eta.max(axis=1) - lev_eta.min(axis=1)
    rank = np.array([1 + int((delta > delta[f]).sum())
                     for f in range(4)])
    ss = np.array([3.0 * ((lev_eta[f] - grand) ** 2).sum()
                   for f in range(4)])
    ss_total = float(((eta - grand) ** 2).sum())
    contrib = 100.0 * ss / ss_total

    # Saturated additive model by least squares (effect coding):
    # fitted values must reproduce eta, and the best of all 81
    # combinations under it must be the S/N-best levels.
    def design(combos):
        cols = [np.ones(len(combos))]
        for f in range(4):
            for lev in (1, 2):
                cols.append(np.array(
                    [1.0 if c[f] == lev else
                     (-1.0 if c[f] == 3 else 0.0) for c in combos]))
        return np.column_stack(cols)

    beta, *_ = np.linalg.lstsq(design([tuple(row) for row in OA]),
                               eta, rcond=None)
    fitted = design([tuple(row) for row in OA]) @ beta
    assert np.allclose(fitted, eta, atol=1e-10), (fitted, eta)
    all_combos = list(itertools.product((1, 2, 3), repeat=4))
    combo_eta = design(all_combos) @ beta
    best_combo = all_combos[int(np.argmax(combo_eta))]

    pooled = int(np.argmin(ss))
    df_e = 2
    ve = ss[pooled] / df_e
    f_crit = float(stats.f.ppf(0.95, 1, df_e))
    best_level = lev_eta.argmax(axis=1) + 1
    chosen = np.array([1 if f == pooled else best_level[f]
                       for f in range(4)])
    in_array = any(tuple(row) == tuple(chosen) for row in OA)
    run_best = int(np.argmax(eta)) + 1
    eta_best_obs = float(eta.max())
    retained = [f for f in range(4) if f != pooled]
    eta_pred = grand + sum(lev_eta[f, chosen[f] - 1] - grand
                           for f in retained)
    sacrifice = float(lev_eta[pooled, best_level[pooled] - 1]
                      - lev_eta[pooled, chosen[pooled] - 1])
    n_eff = 9.0 / (1 + 2 * len(retained))

    def half_width(r_conf):
        return math.sqrt(f_crit * ve * (1.0 / n_eff + 1.0 / r_conf))

    half3, half6 = half_width(3), half_width(6)
    rms = lambda e: math.sqrt(10.0 ** (-e / 10.0))  # noqa: E731

    # What-if: noise variance doubled, means unchanged.
    msd2 = ybar ** 2 + 2.0 * ((Y ** 2).mean(axis=1) - ybar ** 2)
    eta2 = -10.0 * np.log10(msd2)
    grand2 = eta2.mean()
    lev_eta2 = level_means(eta2)
    delta2 = lev_eta2.max(axis=1) - lev_eta2.min(axis=1)
    best2 = lev_eta2.argmax(axis=1) + 1
    eta_pred2 = grand2 + sum(lev_eta2[f, chosen[f] - 1] - grand2
                             for f in retained)

    # The instance claims.
    assert list(rank) == [1, 2, 3, 4], rank
    assert np.allclose(contrib, [63.22, 23.47, 12.21, 1.10],
                       atol=0.01), contrib
    assert math.isclose(contrib.sum(), 100.0, rel_tol=1e-12)
    assert abs(ss_total - ss.sum()) < 1e-10  # saturated array
    assert pooled == 3 and contrib[pooled] < 2.0
    assert tuple(best_level) == (3, 1, 2, 3) == best_combo
    assert tuple(chosen) == (3, 1, 2, 1) and not in_array
    assert run_best == 7 and eta_pred > eta_best_obs
    assert sacrifice < half3
    assert 0.9 * half3 < half6 < half3
    assert tuple(best2) == tuple(best_level)
    assert 0.0 < eta_pred - eta_pred2 < 0.1

    expected = [("runs", 9, True), ("factors", 4, True),
                ("levels", 3, True), ("replicates", r, True),
                ("confirmation replicates", 3, True),
                ("confidence level", 0.95, False)]
    for i in range(9):
        for f in range(4):
            expected.append((f"run {i + 1} factor {NAMES[f]} level",
                             int(OA[i, f]), True))
        expected += [(f"run {i + 1} mean y", float(ybar[i]), False),
                     (f"run {i + 1} sd y", float(sd[i]), False),
                     (f"run {i + 1} eta (dB)", float(eta[i]), False)]
    expected.append(("grand mean eta", float(grand), False))
    for f in range(4):
        for lev in range(3):
            expected.append((f"{NAMES[f]} level {lev + 1} mean eta",
                             float(lev_eta[f, lev]), False))
        expected += [(f"{NAMES[f]} delta eta", float(delta[f]), False),
                     (f"{NAMES[f]} rank", int(rank[f]), True),
                     (f"{NAMES[f]} SS", float(ss[f]), False),
                     (f"{NAMES[f]} contribution %",
                      float(contrib[f]), False)]
        for lev in range(3):
            expected.append((f"{NAMES[f]} level {lev + 1} mean ybar",
                             float(lev_ybar[f, lev]), False))
    expected += [("SS total", ss_total, False),
                 ("residual SS (saturated)", ss_total - ss.sum(), False),
                 ("pooled factor index", pooled + 1, True),
                 ("pooled Ve", float(ve), False),
                 ("error df", df_e, True),
                 ("F crit (0.95;1,2)", f_crit, False)]
    for f in range(4):
        expected.append((f"{NAMES[f]} S/N-best level",
                         int(best_level[f]), True))
    for f in range(4):
        expected.append((f"{NAMES[f]} chosen level",
                         int(chosen[f]), True))
    expected += [
        ("chosen combo in array (0/1)", int(in_array), True),
        ("best observed run", run_best, True),
        ("best observed eta", eta_best_obs, False),
        ("predicted eta at optimum", float(eta_pred), False),
        ("gain over grand mean (dB)", float(eta_pred - grand), False),
        ("gain over best observed (dB)",
         float(eta_pred - eta_best_obs), False),
        ("eta sacrificed by cheap D", sacrifice, False),
        ("predicted RMS roughness", rms(eta_pred), False),
        ("n_eff", n_eff, False),
        ("CI half width r=3", half3, False),
        ("eta CI lower", float(eta_pred - half3), False),
        ("eta CI upper", float(eta_pred + half3), False),
        ("RMS CI lower", rms(eta_pred + half3), False),
        ("RMS CI upper", rms(eta_pred - half3), False),
        ("CI half width r=6", half6, False),
        ("what-if grand eta (noise x2)", float(grand2), False),
    ]
    for f in range(4):
        expected += [(f"what-if {NAMES[f]} delta",
                      float(delta2[f]), False),
                     (f"what-if {NAMES[f]} best level",
                      int(best2[f]), True)]
    expected += [
        ("what-if optimum unchanged (0/1)",
         int(tuple(best2) == tuple(best_level)), True),
        ("what-if predicted eta", float(eta_pred2), False),
        ("what-if predicted RMS", rms(eta_pred2), False),
        ("what-if predicted eta drop",
         float(eta_pred - eta_pred2), False),
    ]

    printed = [float(v) for v in run_source(source).output]
    assert len(printed) == len(expected), (len(printed),
                                           len(expected))
    print(f"{'#':>3}  {'quantity':<38} {'Taraz (.m)':>12} "
          f"{'independent':>12}")
    for i, ((label, want, exact), got) in enumerate(
            zip(expected, printed)):
        print(f"{i + 1:>3}  {label:<38} {got:>12.10g} "
              f"{want:>12.10g}")
        if exact:
            assert got == want, f"row {i + 1} {label}: {got} != {want}"
        else:
            assert math.isclose(got, want, rel_tol=1e-6,
                                abs_tol=1e-12), \
                f"row {i + 1} {label}: {got} != {want}"

    print(f"PASS {len(expected)}/{len(expected)}: printed values "
          f"match the independent recomputation (OA strength-2 "
          f"checked pairwise; saturated additive model by least "
          f"squares reproduces all 9 etas and peaks over all 81 "
          f"combinations at A3B1C2D3; F crit from scipy; integers "
          f"exact, other values rel. tol. 1e-6).")
    print(f"Ranking A>B>C>D, contributions "
          f"{contrib[0]:.2f}/{contrib[1]:.2f}/{contrib[2]:.2f}/"
          f"{contrib[3]:.2f}%; chosen optimum A3B1C2D1 (not in "
          f"array), predicted eta {eta_pred:.6g} dB vs best "
          f"observed run {run_best} {eta_best_obs:.6g} dB, "
          f"predicted RMS {rms(eta_pred):.6g} um, 95% CI "
          f"[{eta_pred - half3:.6g}, {eta_pred + half3:.6g}] dB "
          f"(RMS [{rms(eta_pred + half3):.6g}, "
          f"{rms(eta_pred - half3):.6g}] um); doubled noise "
          f"variance keeps the optimum, predicted eta "
          f"{eta_pred2:.6g} dB.")


if __name__ == "__main__":
    main()
