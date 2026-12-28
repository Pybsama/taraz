#!/usr/bin/env python3
"""Independent witness for hotelling.m (Hotelling T^2 chart).

The Phase I (25x2) and Phase II (10x2) data matrices are
parsed out of hotelling.m and cross-checked against the
constants below, so script and witness cannot silently
disagree about the data. Everything else is recomputed
here from the Montgomery formulas with numpy/scipy,
independently of the .m code:

  * Phase I retrospective limit (parameters estimated from
    the same n points): UCL = ((n-1)^2/n) *
    Beta_{1-alpha}(p/2, (n-p-1)/2), alpha = 0.005;
  * removal of the signalled points, re-estimation from
    the survivors, redrawn Beta limit at the smaller n;
  * Phase II limit for a new point against estimates from
    a Phase I sample of size n: UCL = p (n+1) (n-1) /
    (n^2 - n p) * F_{1-alpha}(p, n-p), plus the chi-square
    large-n approximation chi2_{1-alpha}(p);
  * univariate Shewhart comparison xbar_j +- 3 s_j on the
    cleaned estimates (familywise false alarm about
    2*0.0027 = 0.0054, close to alpha = 0.005);
  * MYT decomposition of the signalled Phase II point,
    both orderings, each asserted to sum back to T^2.

The instance claims are asserted, not assumed: Phase I
signals exactly observations 8 (gross shift of both
characteristics) and 19 (correlation break: diameter
high, hardness low, inside both univariate limits); after
removal no survivor signals on the redrawn chart; in
Phase II the T^2 chart signals exactly observation 4
(another correlation break, z = (+1.88, -1.10), missed by
both univariate charts) while the univariate charts
signal exactly observation 8 (gross shift along the
correlation direction, which T^2 does not flag because
the exact F limit at n = 23 is far above the chi-square
approximation -- each chart catches the point the other
misses); and in the MYT decomposition of Phase II
observation 4 the conditional terms carry over 80% of
T^2 in both orderings, so the broken relationship, not
either marginal, is the fault. The .m script is run
through Taraz (mr.run_source); integers and flags are
compared exactly, other values to 1e-6 relative (the
script prints %.10g).
"""
import math
import os
import re
import sys

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

X = np.array([
    [24.95, 59.93], [24.97, 57.55], [25.03, 60.60],
    [24.98, 58.86], [25.03, 58.51], [24.94, 56.87],
    [24.98, 58.64], [25.19, 67.00], [24.98, 58.35],
    [24.98, 60.31], [25.08, 61.74], [25.01, 59.21],
    [25.10, 63.84], [25.06, 60.93], [25.05, 62.98],
    [24.97, 58.21], [25.02, 61.49], [24.98, 58.57],
    [25.10, 57.40], [25.03, 60.41], [24.98, 59.30],
    [25.00, 57.80], [25.05, 61.32], [25.06, 63.47],
    [25.00, 58.94]])
Y = np.array([
    [25.10, 61.58], [24.95, 58.79], [25.00, 60.62],
    [25.09, 57.80], [24.95, 58.59], [25.00, 61.73],
    [25.07, 63.30], [25.16, 66.00], [24.95, 60.22],
    [25.05, 60.68]])
N, P, M, ALPHA = 25, 2, 10, 0.005


def parse_m_data(source):
    code = "\n".join(line.split("%")[0]
                     for line in source.splitlines())

    def matrix(name):
        body = re.search(rf"\b{name}\s*=\s*\[(.*?)\];", code,
                         re.S).group(1)
        return np.array([[float(v) for v in row.split()]
                         for row in body.split(";") if row.split()])

    return matrix("X"), matrix("Y")


def t2_values(A, xbar, S):
    D = A - xbar
    return np.einsum("ij,jk,ik->i", D, np.linalg.inv(S), D)


def beta_ucl(n):
    return ((n - 1) ** 2 / n) * stats.beta.ppf(
        1 - ALPHA, P / 2, (n - P - 1) / 2)


def main():
    with open(os.path.join(HERE, "hotelling.m")) as fh:
        source = fh.read()
    x_m, y_m = parse_m_data(source)
    assert np.array_equal(x_m, X) and np.array_equal(y_m, Y)

    # Phase I, first pass.
    xbar = X.mean(axis=0)
    S = np.cov(X, rowvar=False)
    r = S[0, 1] / math.sqrt(S[0, 0] * S[1, 1])
    ucl1 = beta_ucl(N)
    T2 = t2_values(X, xbar, S)
    flag = T2 > ucl1
    sig = np.where(flag)[0]

    # Removal, re-estimation, redrawn chart.
    Xc = X[~flag]
    nc = len(Xc)
    xbarc = Xc.mean(axis=0)
    Sc = np.cov(Xc, rowvar=False)
    rc = Sc[0, 1] / math.sqrt(Sc[0, 0] * Sc[1, 1])
    uclc = beta_ucl(nc)
    T2c = t2_values(Xc, xbarc, Sc)
    T2_removed = t2_values(X[sig], xbarc, Sc)

    # Phase II against the cleaned estimates.
    ucl_f = (P * (nc + 1) * (nc - 1) / (nc ** 2 - nc * P)
             * stats.f.ppf(1 - ALPHA, P, nc - P))
    ucl_chi2 = stats.chi2.ppf(1 - ALPHA, P)
    sd = np.sqrt(np.diag(Sc))
    T2y = t2_values(Y, xbarc, Sc)
    Z = (Y - xbarc) / sd
    f_t2 = T2y > ucl_f
    f_univ = (np.abs(Z) > 3).any(axis=1)
    sig_y = int(np.where(f_t2)[0][0])

    # MYT decomposition of the signalled Phase II point.
    z1, z2 = Z[sig_y]
    marg1 = z1 ** 2
    cond21 = ((z2 - rc * z1) / math.sqrt(1 - rc ** 2)) ** 2
    marg2 = z2 ** 2
    cond12 = ((z1 - rc * z2) / math.sqrt(1 - rc ** 2)) ** 2
    assert math.isclose(marg1 + cond21, T2y[sig_y],
                        rel_tol=1e-12)
    assert math.isclose(marg2 + cond12, T2y[sig_y],
                        rel_tol=1e-12)

    # The instance claims.
    assert list(sig + 1) == [8, 19], list(sig + 1)
    assert int((T2c > uclc).sum()) == 0
    assert list(np.where(f_t2)[0] + 1) == [4]
    assert list(np.where(f_univ)[0] + 1) == [8]
    # The correlation breaks stay inside both univariate
    # limits (cleaned estimates); the gross shifts do not.
    z19 = (X[18] - xbarc) / sd
    assert (np.abs(z19) <= 3).all()
    assert (np.abs(Z[3]) <= 3).all()
    assert (np.abs((X[7] - xbarc) / sd) > 3).all()
    # Conditional terms dominate the MYT split.
    assert cond21 / T2y[sig_y] > 0.8
    assert cond12 / T2y[sig_y] > 0.8
    # The exact F limit is materially above the chi-square
    # approximation at this Phase I size.
    assert ucl_f > 1.4 * ucl_chi2

    expected = [("n", N, True), ("p", P, True),
                ("alpha", ALPHA, False)]
    for i in range(N):
        for j in range(P):
            expected.append((f"X[{i + 1},{j + 1}]",
                             float(X[i, j]), False))
    for i in range(M):
        for j in range(P):
            expected.append((f"Y[{i + 1},{j + 1}]",
                             float(Y[i, j]), False))
    expected += [("phase I xbar1", float(xbar[0]), False),
                 ("phase I xbar2", float(xbar[1]), False)]
    for a in range(P):
        for b in range(P):
            expected.append((f"phase I S[{a + 1},{b + 1}]",
                             float(S[a, b]), False))
    expected += [("phase I r", float(r), False),
                 ("phase I Beta UCL", float(ucl1), False)]
    for i in range(N):
        expected += [(f"phase I T2[{i + 1}]", float(T2[i]), False),
                     (f"phase I flag[{i + 1}]",
                      int(flag[i]), True)]
    expected.append(("phase I signals", len(sig), True))
    for i in sig:
        expected.append(("phase I signal index", int(i) + 1, True))
    expected += [("cleaned n", nc, True),
                 ("cleaned xbar1", float(xbarc[0]), False),
                 ("cleaned xbar2", float(xbarc[1]), False)]
    for a in range(P):
        for b in range(P):
            expected.append((f"cleaned S[{a + 1},{b + 1}]",
                             float(Sc[a, b]), False))
    expected += [("cleaned r", float(rc), False),
                 ("cleaned Beta UCL", float(uclc), False),
                 ("cleaned max T2", float(T2c.max()), False),
                 ("cleaned signals",
                  int((T2c > uclc).sum()), True)]
    for i, v in zip(sig, T2_removed):
        expected.append((f"removed obs {i + 1} T2 cleaned",
                         float(v), False))
    expected += [("phase II F UCL", float(ucl_f), False),
                 ("phase II chi2 UCL approx",
                  float(ucl_chi2), False),
                 ("univ LCL1", float(xbarc[0] - 3 * sd[0]), False),
                 ("univ UCL1", float(xbarc[0] + 3 * sd[0]), False),
                 ("univ LCL2", float(xbarc[1] - 3 * sd[1]), False),
                 ("univ UCL2", float(xbarc[1] + 3 * sd[1]), False)]
    for i in range(M):
        expected += [(f"phase II T2[{i + 1}]",
                      float(T2y[i]), False),
                     (f"phase II T2 flag[{i + 1}]",
                      int(f_t2[i]), True),
                     (f"phase II z1[{i + 1}]",
                      float(Z[i, 0]), False),
                     (f"phase II z2[{i + 1}]",
                      float(Z[i, 1]), False),
                     (f"phase II univ flag[{i + 1}]",
                      int(f_univ[i]), True)]
    expected += [
        ("phase II T2 signals", int(f_t2.sum()), True),
        ("phase II univ signals", int(f_univ.sum()), True),
        ("T2 only", int((f_t2 & ~f_univ).sum()), True),
        ("univ only", int((~f_t2 & f_univ).sum()), True),
        ("both", int((f_t2 & f_univ).sum()), True),
        ("neither", int((~f_t2 & ~f_univ).sum()), True),
        ("MYT point index", sig_y + 1, True),
        ("MYT T2", float(T2y[sig_y]), False),
        ("MYT z1^2", float(marg1), False),
        ("MYT cond 2|1", float(cond21), False),
        ("MYT z2^2", float(marg2), False),
        ("MYT cond 1|2", float(cond12), False),
        ("MYT cond 2|1 share %",
         float(100 * cond21 / T2y[sig_y]), False),
        ("MYT cond 1|2 share %",
         float(100 * cond12 / T2y[sig_y]), False),
    ]

    printed = [float(v) for v in run_source(source).output]
    assert len(printed) == len(expected), (len(printed),
                                           len(expected))
    print(f"{'#':>3}  {'quantity':<32} {'Taraz (.m)':>12} "
          f"{'independent':>12}")
    for i, ((label, want, exact), got) in enumerate(
            zip(expected, printed)):
        print(f"{i + 1:>3}  {label:<32} {got:>12.10g} "
              f"{want:>12.10g}")
        if exact:
            assert got == want, f"row {i + 1} {label}: {got} != {want}"
        else:
            assert math.isclose(got, want, rel_tol=1e-6,
                                abs_tol=1e-12), \
                f"row {i + 1} {label}: {got} != {want}"

    print(f"PASS {len(expected)}/{len(expected)}: printed values "
          f"match the independent recomputation (Montgomery "
          f"Beta/F/chi-square limits via scipy.stats, MYT "
          f"terms asserted to sum to T^2 in both orderings; "
          f"integers and flags exact, other values rel. "
          f"tol. 1e-6).")
    print(f"Phase I Beta UCL {ucl1:.6g}, signals "
          f"{list(sig + 1)} (T2 {T2[7]:.6g} and {T2[18]:.6g}); "
          f"cleaned n={nc}, xbar ({xbarc[0]:.6g}, "
          f"{xbarc[1]:.6g}), r={rc:.6g}, redrawn Beta UCL "
          f"{uclc:.6g}, max survivor T2 {T2c.max():.6g}, "
          f"no further signals; removed points under cleaned "
          f"estimates T2 {T2_removed[0]:.6g} and "
          f"{T2_removed[1]:.6g}. Phase II F UCL {ucl_f:.6g} "
          f"(chi-square approx {ucl_chi2:.6g}): T2 signals "
          f"{list(np.where(f_t2)[0] + 1)} (T2 {T2y[3]:.6g}, "
          f"z=({Z[3, 0]:.4g},{Z[3, 1]:.4g}), missed by both "
          f"univariate charts), univariate signals "
          f"{list(np.where(f_univ)[0] + 1)} (T2 {T2y[7]:.6g}, "
          f"below the F UCL). MYT of point 4: z1^2 "
          f"{marg1:.6g} + cond 2|1 {cond21:.6g} "
          f"({100 * cond21 / T2y[sig_y]:.4g}%), z2^2 "
          f"{marg2:.6g} + cond 1|2 {cond12:.6g} "
          f"({100 * cond12 / T2y[sig_y]:.4g}%).")


if __name__ == "__main__":
    main()
