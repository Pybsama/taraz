#!/usr/bin/env python3
"""Independent witness for dea.m (CCR + BCC data envelopment).

The instance (input matrix X, output matrix Y, ten
branches, two inputs, two outputs) is parsed out of
dea.m and cross-checked against the constants below, so
script and witness cannot silently disagree about the
data. Every printed number is then recomputed from the
raw data by routes independent of the .m script:

  * the input-oriented CCR envelopment LP per branch
    (min theta s.t. X'lambda <= theta*x_i,
    Y'lambda >= y_i, lambda >= 0) and the second-phase
    normalised-slack LP at the radial optimum, both
    solved here with SciPy linprog (HiGHS) from matrices
    built in this file;
  * the CCR multiplier (dual) form per branch,
    max u'y_i s.t. v'x_i = 1, u'Y - v'X <= 0, u, v >= 0,
    whose optimum must equal the envelopment theta --
    strong duality as an independent certificate that no
    smaller radial contraction is feasible;
  * feasibility and optimality certificates checked on
    the numbers dea.m actually printed: its lambda rows
    must be nonnegative, must produce at least the
    branch's outputs from at most theta times its
    inputs, its slacks must satisfy the phase-2 balance
    equations, and its normalised slack total must equal
    the independently computed phase-2 optimum (so the
    printed peers are not merely feasible but optimal,
    even where an alternative optimal peer set exists).

The base data are also re-solved under BCC (VRS): the
envelopment LP plus sum(lambda) = 1, its multiplier dual
max u'y_i + u0 s.t. v'x_i = 1, u'Y - v'X + u0 <= 0 with
u0 free, phase-2 slacks with the convexity row, and
scale efficiency thetaCCR/thetaBCC per branch. The
what-if (branch 5's budget 9 -> 6) is re-solved for
all ten branches the same way.

Extension (step 784), also recomputed here from the
raw data with SciPy HiGHS, sharing no code with the
.m radial helper: NIRS (sum lambda <= 1) and the
returns-to-scale classification; output-oriented
CCR/BCC expansion phi (reciprocal identity under
CRS, non-reciprocity under VRS); Andersen-Petersen
super-efficiency under CCR and BCC (the BCC LP for
branch 7 must come back infeasible here too);
multiplier weight-share ranges -- min/max virtual
share of output 1 and input 1 over all optimal
weights, four extra LPs per branch; and the three
failure injections, an outlier branch, a zero-input
branch, and one then two junk input/output pairs,
each re-solved for every branch.  Printed-stream
certificates additionally check the identities on
the printed numbers themselves (thetaCCR <=
thetaNIRS <= thetaBCC, 1/phiCCR = thetaCCR,
superCCR >= thetaCCR, adding a branch or a
dimension never raises / lowers a theta the wrong
way, share ranges inside [0, 1]).

The .m script is run
through Taraz (mr.run_source); every printed number is
compared, integers and raw data exactly, the rest to
1e-6 relative (the script prints %.10g).
"""
import math
import os
import re
import sys

import numpy as np
from scipy.optimize import linprog

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

# Expected raw data, cross-checked against dea.m.
X_DATA = np.array([[4, 6], [6, 4], [5, 5], [8, 8], [6, 9],
                   [9, 6], [10, 10], [4, 9], [9, 4],
                   [5, 8]], dtype=float)
Y_DATA = np.array([[12, 9], [11, 10], [13, 11], [16, 13],
                   [12, 9], [12, 11], [17, 14], [10, 7],
                   [9, 8], [14, 11]], dtype=float)
N, M, S = 10, 2, 2
WHATIF_DMU, WHATIF_INPUT, WHATIF_NEW = 4, 1, 6.0  # 0-based


def parse_m_data(source):
    code = "\n".join(line.split("%")[0]
                     for line in source.splitlines())

    def matrix(name):
        body = re.search(rf"\b{name}\s*=\s*\[(.*?)\];",
                         code, re.S).group(1)
        rows = [row.replace("...", " ") for row in
                body.split(";")]
        return np.array([[float(v) for v in row.split()]
                         for row in rows if row.split()])

    return matrix("X"), matrix("Y")


def solve_ccr(X, Y, vrs=False):
    """CCR (vrs=False) or BCC (vrs=True), input-oriented.

    Returns theta, lam, slack_in, slack_out; asserts the
    multiplier-form optimum equals theta for every
    branch (strong duality certificate)."""
    n, m = X.shape
    s = Y.shape[1]
    theta = np.zeros(n)
    lam = np.zeros((n, n))
    slack_in = np.zeros((n, m))
    slack_out = np.zeros((n, s))
    for i in range(n):
        # Phase 1 envelopment: variables [theta, lambda].
        c = np.concatenate([[1.0], np.zeros(n)])
        a_ub = np.vstack([
            np.hstack([-X[i].reshape(m, 1), X.T]),
            np.hstack([np.zeros((s, 1)), -Y.T])])
        b_ub = np.concatenate([np.zeros(m), -Y[i]])
        a_eq1 = (np.concatenate([[0.0], np.ones(n)])
                 .reshape(1, -1) if vrs else None)
        r = linprog(c, A_ub=a_ub, b_ub=b_ub, A_eq=a_eq1,
                    b_eq=np.array([1.0]) if vrs else None,
                    bounds=[(0, None)] * (n + 1),
                    method="highs")
        assert r.success, (i, r.message)
        theta[i] = r.x[0]

        # Multiplier form: variables [u (s), v (m)] plus,
        # for BCC, a free intercept u0: max u'y_i (+ u0)
        # s.t. v'x_i = 1, u'Y - v'X (+ u0) <= 0.
        c_dual = np.concatenate([-Y[i], np.zeros(m),
                                 [-1.0] if vrs else []])
        a_dual = np.hstack([Y, -X,
                            np.ones((n, 1)) if vrs
                            else np.zeros((n, 0))])
        a_eq_dual = np.concatenate(
            [np.zeros(s), X[i],
             [0.0] if vrs else []]).reshape(1, -1)
        rd = linprog(c_dual, A_ub=a_dual,
                     b_ub=np.zeros(n), A_eq=a_eq_dual,
                     b_eq=np.array([1.0]),
                     bounds=([(0, None)] * (s + m)
                             + ([(None, None)] if vrs
                                else [])),
                     method="highs")
        assert rd.success, (i, rd.message)
        assert abs(-rd.fun - theta[i]) < 1e-9, \
            (i, -rd.fun, theta[i])

        # Phase 2: maximise normalised slacks at theta.
        # Variables [lambda, s_in, s_out].
        c2 = np.concatenate([np.zeros(n), -1.0 / X[i],
                             -1.0 / Y[i]])
        a_eq = np.block([
            [X.T, np.eye(m), np.zeros((m, s))],
            [Y.T, np.zeros((s, m)), -np.eye(s)]])
        b_eq = np.concatenate([theta[i] * X[i], Y[i]])
        if vrs:
            a_eq = np.vstack([a_eq, np.concatenate(
                [np.ones(n), np.zeros(m + s)])])
            b_eq = np.concatenate([b_eq, [1.0]])
        r2 = linprog(c2, A_eq=a_eq, b_eq=b_eq,
                     bounds=[(0, None)] * (n + m + s),
                     method="highs")
        assert r2.success, (i, r2.message)
        lam[i] = np.maximum(r2.x[:n], 0.0)
        slack_in[i] = np.maximum(r2.x[n:n + m], 0.0)
        slack_out[i] = np.maximum(r2.x[n + m:], 0.0)
        lam[i][lam[i] < 1e-10] = 0.0
        slack_in[i][slack_in[i] < 1e-10] = 0.0
        slack_out[i][slack_out[i] < 1e-10] = 0.0
    return theta, lam, slack_in, slack_out


def efficient_flags(theta, slack_in, slack_out):
    return np.array([
        1.0 if theta[i] > 1 - 1e-9
        and slack_in[i].sum() + slack_out[i].sum() < 1e-7
        else 0.0 for i in range(len(theta))])


def radial(X, Y, mode):
    """Radial DEA scores, independently built.

    mode: 'ccr', 'bcc', 'nirs' input-oriented theta;
    'ccr_out', 'bcc_out' output expansion phi;
    'super_ccr', 'super_bcc' input theta with the
    branch itself excluded (value 0.0 and flag -2
    where infeasible, mirroring the .m convention).
    Returns (scores, exitflags) with 1 = optimal."""
    nn, mm = X.shape
    ss = Y.shape[1]
    out_mode = mode.endswith('_out')
    scores = np.zeros(nn)
    flags = np.zeros(nn)
    for i in range(nn):
        if out_mode:
            c = np.concatenate([[-1.0], np.zeros(nn)])
            a_ub = np.vstack([
                np.hstack([np.zeros((mm, 1)), X.T]),
                np.hstack([Y[i].reshape(ss, 1), -Y.T])])
            b_ub = np.concatenate([X[i], np.zeros(ss)])
        else:
            c = np.concatenate([[1.0], np.zeros(nn)])
            a_ub = np.vstack([
                np.hstack([-X[i].reshape(mm, 1), X.T]),
                np.hstack([np.zeros((ss, 1)), -Y.T])])
            b_ub = np.concatenate([np.zeros(mm), -Y[i]])
        a_eq = b_eq = None
        if mode in ('bcc', 'bcc_out', 'super_bcc'):
            a_eq = np.concatenate(
                [[0.0], np.ones(nn)]).reshape(1, -1)
            b_eq = np.array([1.0])
        elif mode == 'nirs':
            a_ub = np.vstack([a_ub, np.concatenate(
                [[0.0], np.ones(nn)])])
            b_ub = np.concatenate([b_ub, [1.0]])
        bounds = [(0, None)] * (nn + 1)
        if mode.startswith('super'):
            bounds[1 + i] = (0, 0)
        r = linprog(c, A_ub=a_ub, b_ub=b_ub, A_eq=a_eq,
                    b_eq=b_eq, bounds=bounds,
                    method="highs")
        if r.success:
            scores[i] = r.x[0]
            flags[i] = 1
        else:
            assert r.status == 2, (mode, i, r.message)
            scores[i] = 0.0
            flags[i] = -2
    return scores, flags


def share_ranges(X, Y, theta):
    """Min/max virtual shares over all optimal CCR
    multiplier weights: output-1 share u1*y_i1/theta_i
    and input-1 share v1*x_i1, with v'x_i = 1,
    u'y_i = theta_i, u'Y - v'X <= 0, u, v >= 0."""
    nn = X.shape[0]
    out_lo = np.zeros(nn)
    out_hi = np.zeros(nn)
    in_lo = np.zeros(nn)
    in_hi = np.zeros(nn)
    for i in range(nn):
        a_ub = np.hstack([Y, -X])
        a_eq = np.array([[0, 0, X[i, 0], X[i, 1]],
                         [Y[i, 0], Y[i, 1], 0, 0]],
                        dtype=float)
        b_eq = np.array([1.0, theta[i]])
        for k, coef in enumerate(
                [Y[i, 0] / theta[i], X[i, 0]]):
            c = np.zeros(4)
            c[0 if k == 0 else 2] = coef
            lo = linprog(c, A_ub=a_ub,
                         b_ub=np.zeros(nn), A_eq=a_eq,
                         b_eq=b_eq,
                         bounds=[(0, None)] * 4,
                         method="highs")
            hi = linprog(-c, A_ub=a_ub,
                         b_ub=np.zeros(nn), A_eq=a_eq,
                         b_eq=b_eq,
                         bounds=[(0, None)] * 4,
                         method="highs")
            assert lo.success and hi.success, (i, k)
            if k == 0:
                out_lo[i], out_hi[i] = lo.fun, -hi.fun
            else:
                in_lo[i], in_hi[i] = lo.fun, -hi.fun
    return out_lo, out_hi, in_lo, in_hi


def main():
    with open(os.path.join(HERE, "dea.m")) as fh:
        source = fh.read()
    x_m, y_m = parse_m_data(source)
    assert np.array_equal(x_m, X_DATA), x_m
    assert np.array_equal(y_m, Y_DATA), y_m
    # Output 2 (on time) never exceeds output 1 (closed).
    assert np.all(Y_DATA[:, 1] <= Y_DATA[:, 0])

    theta, lam, s_in, s_out = solve_ccr(X_DATA, Y_DATA)
    eff = efficient_flags(theta, s_in, s_out)
    target_in = theta.reshape(-1, 1) * X_DATA - s_in
    target_out = Y_DATA + s_out

    # Instance claims the .m header makes.
    assert [i + 1 for i in range(N) if eff[i]] == [1, 2, 3]
    assert int(np.argmin(theta)) + 1 == 7
    # Non-radial slacks: branches 8, 9, 10 carry input
    # slack; 4, 6, 7, 9, 10 carry output slack.
    assert [i + 1 for i in range(N)
            if s_in[i].sum() > 1e-7] == [8, 9, 10]
    assert [i + 1 for i in range(N)
            if s_out[i].sum() > 1e-7] == [4, 6, 7, 8, 9, 10]
    # Branch 5 is branch 1 scaled by 1.5 in both inputs
    # at identical outputs: theta 2/3, sole peer branch 1.
    assert abs(theta[4] - 2.0 / 3.0) < 1e-9
    assert lam[4, 0] == 1.0 and lam[4].sum() == 1.0

    # What-if: branch 5 budget 9 -> 6, all re-solved.
    X2 = X_DATA.copy()
    X2[WHATIF_DMU, WHATIF_INPUT] = WHATIF_NEW
    theta2, lam2, s_in2, s_out2 = solve_ccr(X2, Y_DATA)
    eff2 = efficient_flags(theta2, s_in2, s_out2)
    target_in2 = theta2.reshape(-1, 1) * X2 - s_in2
    target_out2 = Y_DATA + s_out2
    # Only branch 5's score moves; frontier stays {1,2,3};
    # its peer switches from branch 1 to branch 3.
    others = [i for i in range(N) if i != WHATIF_DMU]
    assert np.allclose(theta2[others], theta[others],
                       atol=1e-9)
    assert [i + 1 for i in range(N) if eff2[i]] == [1, 2, 3]
    assert abs(theta2[4] - 10.0 / 13.0) < 1e-9
    assert abs(lam2[4, 2] - 12.0 / 13.0) < 1e-9
    assert abs(lam2[4].sum() - 12.0 / 13.0) < 1e-9

    # BCC (VRS) on the base data + scale efficiency.
    theta_b, lam_b, s_in_b, s_out_b = solve_ccr(
        X_DATA, Y_DATA, vrs=True)
    eff_b = efficient_flags(theta_b, s_in_b, s_out_b)
    scale_eff = theta / theta_b
    assert np.all(theta_b >= theta - 1e-9)
    assert np.all(scale_eff <= 1 + 1e-9)
    # 8 radially BCC-efficient, 6 strongly: 8 and 9 are
    # weakly efficient (thetaBCC = 1 with slacks).
    assert [i + 1 for i in range(N)
            if theta_b[i] > 1 - 1e-9] == \
        [1, 2, 3, 4, 7, 8, 9, 10]
    assert [i + 1 for i in range(N) if eff_b[i]] == \
        [1, 2, 3, 4, 7, 10]
    assert abs(s_in_b[7, 1] - 3.0) < 1e-9
    assert abs(s_in_b[8, 0] - 3.0) < 1e-9
    # Scale-efficient (SE = 1): 1, 2, 3 and inefficient 5,
    # whose whole gap is pure technical waste.
    assert [i + 1 for i in range(N)
            if scale_eff[i] > 1 - 1e-9] == [1, 2, 3, 5]
    assert int(np.argmin(scale_eff)) + 1 == 7
    assert abs(theta_b.mean() - 0.95) < 1e-9


    # --- Extension (step 784) ---
    theta_n, _ = radial(X_DATA, Y_DATA, 'nirs')
    assert np.all(theta_n >= theta - 1e-9)
    assert np.all(theta_n <= theta_b + 1e-9)
    rts = np.array([
        0.0 if scale_eff[i] > 1 - 1e-9
        else (-1.0 if abs(theta_b[i] - theta_n[i]) < 1e-9
              else 1.0) for i in range(N)])
    # CRS 1,2,3,5; DRS 4,6,7,10; IRS 8,9.
    assert [i + 1 for i in range(N) if rts[i] == 0] == \
        [1, 2, 3, 5]
    assert [i + 1 for i in range(N) if rts[i] == -1] == \
        [4, 6, 7, 10]
    assert [i + 1 for i in range(N) if rts[i] == 1] == [8, 9]

    phi_c, _ = radial(X_DATA, Y_DATA, 'ccr_out')
    phi_b, _ = radial(X_DATA, Y_DATA, 'bcc_out')
    # CRS reciprocity exact; VRS not: worst gap branch 9
    # (thetaBCC 1 against 1/phiBCC 9/11), then branch 8.
    assert np.max(np.abs(1.0 / phi_c - theta)) < 1e-9
    diff_b = np.abs(1.0 / phi_b - theta_b)
    assert int(np.argmax(diff_b)) + 1 == 9
    assert abs(diff_b.max() - 2.0 / 11.0) < 1e-9
    assert abs(1.0 / phi_b[4] - 9.0 / 11.0) < 1e-9
    assert abs(theta_b[4] - 2.0 / 3.0) < 1e-9
    # Weakly efficient 8, 9 still expand outputs.
    assert abs(phi_b[7] - 1.2) < 1e-9
    assert abs(phi_b[8] - 11.0 / 9.0) < 1e-9

    sup_c, _ = radial(X_DATA, Y_DATA, 'super_ccr')
    sup_b, sup_b_ef = radial(X_DATA, Y_DATA, 'super_bcc')
    sup_order = np.argsort(-sup_c, kind='stable') + 1
    assert list(sup_order[:3]) == [3, 2, 1]
    assert np.all(sup_c >= theta - 1e-9)
    # Inefficient branches unchanged by exclusion.
    ineff = [i for i in range(N) if theta[i] < 1 - 1e-9]
    assert np.allclose(sup_c[ineff], theta[ineff],
                       atol=1e-9)
    # BCC super-efficiency infeasible only for branch 7.
    assert [i + 1 for i in range(N)
            if sup_b_ef[i] == -2] == [7]
    assert abs(sup_b[7] - 1.0) < 1e-9
    assert abs(sup_b[8] - 1.0) < 1e-9

    out_lo, out_hi, in_lo, in_hi = share_ranges(
        X_DATA, Y_DATA, theta)
    for lo, hi in [(out_lo, out_hi), (in_lo, in_hi)]:
        assert np.all(lo >= -1e-9) and np.all(hi <= 1 + 1e-9)
        assert np.all(lo <= hi + 1e-9)
    # Output-1 share unidentified on [0,1]: 1,2,3,5;
    # forced 0: 6,10; forced 1: 4,7,8,9.
    assert [i + 1 for i in range(N)
            if out_hi[i] - out_lo[i] > 0.999] == [1, 2, 3, 5]
    assert [i + 1 for i in range(N)
            if out_hi[i] < 1e-9] == [6, 10]
    assert [i + 1 for i in range(N)
            if out_lo[i] > 1 - 1e-9] == [4, 7, 8, 9]

    x_out = np.array([2.0, 2.0])
    y_out = np.array([20.0, 18.0])
    theta_out, _ = radial(np.vstack([X_DATA, x_out]),
                          np.vstack([Y_DATA, y_out]), 'ccr')
    drop_out = theta - theta_out[:N]
    assert theta_out[N] > 1 - 1e-9
    assert np.all(theta_out[:N] <= 0.30 + 1e-9)
    assert int(np.argmax(drop_out)) + 1 == 3
    assert abs(drop_out.max() - 0.74) < 1e-9
    assert drop_out.mean() > 0.6

    x_zero = np.array([0.0, 6.0])
    y_zero = np.array([12.0, 9.0])
    theta_zero, _ = radial(np.vstack([X_DATA, x_zero]),
                           np.vstack([Y_DATA, y_zero]),
                           'ccr')
    drop_zero = theta - theta_zero[:N]
    assert theta_zero[N] > 1 - 1e-9
    assert [i + 1 for i in range(N)
            if drop_zero[i] > 1e-9] == [1, 5, 8, 10]
    assert int(np.argmax(drop_zero)) + 1 == 8
    assert theta_zero[7] < 0.5

    junk_in1 = np.array([7, 3, 9, 2, 8, 4, 6, 5, 10, 1],
                        dtype=float)
    junk_out1 = np.array([2, 9, 4, 10, 1, 7, 3, 8, 5, 6],
                         dtype=float)
    junk_in2 = np.array([2, 9, 4, 10, 1, 7, 3, 8, 5, 6],
                        dtype=float)
    junk_out2 = np.array([8, 1, 7, 3, 9, 2, 10, 4, 6, 5],
                         dtype=float)
    theta_j1, _ = radial(
        np.hstack([X_DATA, junk_in1.reshape(-1, 1)]),
        np.hstack([Y_DATA, junk_out1.reshape(-1, 1)]),
        'ccr')
    theta_j2, _ = radial(
        np.hstack([X_DATA, junk_in1.reshape(-1, 1),
                   junk_in2.reshape(-1, 1)]),
        np.hstack([Y_DATA, junk_out1.reshape(-1, 1),
                   junk_out2.reshape(-1, 1)]), 'ccr')
    # Dimensions never hurt; junk manufactures efficiency.
    assert np.all(theta_j1 >= theta - 1e-9)
    assert np.all(theta_j2 >= theta_j1 - 1e-9)
    assert int(np.sum(theta_j1 > 1 - 1e-9)) == 6
    assert int(np.sum(theta_j2 > 1 - 1e-9)) == 10
    assert abs(theta_j2.mean() - 1.0) < 1e-9

    flags_ext = [
        1.0 if (np.sum(rts == 1) == 2
                and np.sum(rts == 0) == 4
                and np.sum(rts == -1) == 4) else 0.0,
        1.0 if (np.max(np.abs(1.0 / phi_c - theta)) < 1e-9
                and diff_b.max() > 0.15) else 0.0,
        1.0 if (list(sup_order[:3]) == [3, 2, 1]
                and sup_c[2] > 1.15) else 0.0,
        1.0 if (np.sum(sup_b_ef == -2) == 1
                and sup_b_ef[6] == -2
                and abs(sup_b[7] - 1) < 1e-9) else 0.0,
        1.0 if (np.sum(out_hi - out_lo > 0.999) == 4
                and np.sum(out_hi < 1e-9) == 2
                and np.sum(out_lo > 1 - 1e-9) == 4) else 0.0,
        1.0 if (drop_out.mean() > 0.6
                and np.sum(theta_out[:N] > 1 - 1e-9) == 0
                and theta_out[N] > 1 - 1e-9) else 0.0,
        1.0 if (int(np.argmax(drop_zero)) + 1 == 8
                and theta_zero[7] < 0.5
                and np.sum(drop_zero > 1e-9) == 4) else 0.0,
        1.0 if (np.sum(theta_j1 > 1 - 1e-9) == 6
                and np.sum(theta_j2 > 1 - 1e-9) == 10
                and np.all(theta_j1 >= theta - 1e-9)
                and np.all(theta_j2 >= theta_j1 - 1e-9))
        else 0.0]
    assert flags_ext == [1.0] * 8, flags_ext

    expected = []   # (label, value, exact?)

    def add(label, value, exact=False):
        expected.append((label, float(value), exact))

    add("n branches", N, True)
    add("m inputs", M, True)
    add("s outputs", S, True)
    for i in range(N):
        for j in range(M):
            add(f"X({i + 1},{j + 1})", X_DATA[i, j], True)
    for i in range(N):
        for r in range(S):
            add(f"Y({i + 1},{r + 1})", Y_DATA[i, r], True)
    for i in range(N):
        add(f"theta({i + 1})", theta[i])
    for i in range(N):
        add(f"efficient flag({i + 1})", eff[i], True)
    add("number efficient", eff.sum(), True)
    for i in range(N):
        for j in range(N):
            add(f"lambda({i + 1},{j + 1})", lam[i, j])
    for i in range(N):
        for j in range(M):
            add(f"slackIn({i + 1},{j + 1})", s_in[i, j])
    for i in range(N):
        for r in range(S):
            add(f"slackOut({i + 1},{r + 1})", s_out[i, r])
    for i in range(N):
        for j in range(M):
            add(f"targetIn({i + 1},{j + 1})",
                target_in[i, j])
    for i in range(N):
        for r in range(S):
            add(f"targetOut({i + 1},{r + 1})",
                target_out[i, r])
    add("mean theta", theta.mean())
    add("smallest theta", theta.min())
    add("worst branch", int(np.argmin(theta)) + 1, True)
    add("what-if branch", WHATIF_DMU + 1, True)
    add("what-if input", WHATIF_INPUT + 1, True)
    add("what-if old value",
        X_DATA[WHATIF_DMU, WHATIF_INPUT], True)
    add("what-if new value", WHATIF_NEW, True)
    for i in range(N):
        add(f"what-if theta({i + 1})", theta2[i])
    for j in range(N):
        add(f"what-if lambda(5,{j + 1})", lam2[4, j])
    for j in range(M):
        add(f"what-if slackIn(5,{j + 1})", s_in2[4, j])
    for r in range(S):
        add(f"what-if slackOut(5,{r + 1})", s_out2[4, r])
    for j in range(M):
        add(f"what-if targetIn(5,{j + 1})",
            target_in2[4, j])
    for r in range(S):
        add(f"what-if targetOut(5,{r + 1})",
            target_out2[4, r])
    add("what-if theta gain", theta2[4] - theta[4])
    add("what-if number efficient", eff2.sum(), True)
    for i in range(N):
        add(f"thetaBCC({i + 1})", theta_b[i])
    for i in range(N):
        add(f"BCC efficient flag({i + 1})", eff_b[i], True)
    add("BCC number strongly efficient", eff_b.sum(), True)
    for i in range(N):
        for j in range(N):
            add(f"lambdaBCC({i + 1},{j + 1})", lam_b[i, j])
    for i in range(N):
        for j in range(M):
            add(f"BCC slackIn({i + 1},{j + 1})",
                s_in_b[i, j])
    for i in range(N):
        for r in range(S):
            add(f"BCC slackOut({i + 1},{r + 1})",
                s_out_b[i, r])
    for i in range(N):
        add(f"scaleEff({i + 1})", scale_eff[i])
    add("mean thetaBCC", theta_b.mean())
    add("mean scaleEff", scale_eff.mean())
    add("smallest scaleEff", scale_eff.min())
    add("worst scale branch",
        int(np.argmin(scale_eff)) + 1, True)


    # Extension printed stream, in .m order.
    for i in range(N):
        add(f"thetaNIRS({i + 1})", theta_n[i])
    for i in range(N):
        add(f"RTS code({i + 1})", rts[i], True)
    add("RTS count IRS", np.sum(rts == 1), True)
    add("RTS count CRS", np.sum(rts == 0), True)
    add("RTS count DRS", np.sum(rts == -1), True)
    for i in range(N):
        add(f"phiCCR({i + 1})", phi_c[i])
    for i in range(N):
        add(f"1/phiCCR({i + 1})", 1.0 / phi_c[i])
    for i in range(N):
        add(f"phiBCC({i + 1})", phi_b[i])
    for i in range(N):
        add(f"1/phiBCC({i + 1})", 1.0 / phi_b[i])
    add("max |1/phiCCR-thetaCCR|",
        np.max(np.abs(1.0 / phi_c - theta)))
    add("max |1/phiBCC-thetaBCC|", diff_b.max())
    add("branch of max BCC orientation gap",
        int(np.argmax(diff_b)) + 1, True)
    for i in range(N):
        add(f"superCCR({i + 1})", sup_c[i])
    for i in range(N):
        add(f"superCCR rank {i + 1} branch",
            sup_order[i], True)
    for i in range(N):
        add(f"superBCC({i + 1})", sup_b[i])
    for i in range(N):
        add(f"superBCC exitflag({i + 1})", sup_b_ef[i],
            True)
    add("infeasible BCC super LPs",
        np.sum(sup_b_ef == -2), True)
    for i in range(N):
        add(f"outShareMin({i + 1})", out_lo[i])
    for i in range(N):
        add(f"outShareMax({i + 1})", out_hi[i])
    for i in range(N):
        add(f"inShareMin({i + 1})", in_lo[i])
    for i in range(N):
        add(f"inShareMax({i + 1})", in_hi[i])
    add("widest output-share range",
        np.max(out_hi - out_lo))
    add("branches output share full [0,1]",
        np.sum(out_hi - out_lo > 0.999), True)
    add("branches output share forced 0",
        np.sum(out_hi < 1e-9), True)
    add("branches output share forced 1",
        np.sum(out_lo > 1 - 1e-9), True)
    for j in range(M):
        add(f"outlier input({j + 1})", x_out[j], True)
    for r in range(S):
        add(f"outlier output({r + 1})", y_out[r], True)
    for i in range(N + 1):
        add(f"theta with outlier({i + 1})", theta_out[i])
    add("mean theta orig with outlier",
        theta_out[:N].mean())
    add("mean drop from outlier", drop_out.mean())
    add("largest drop from outlier", drop_out.max())
    add("branch of largest outlier drop",
        int(np.argmax(drop_out)) + 1, True)
    add("orig efficient with outlier",
        np.sum(theta_out[:N] > 1 - 1e-9), True)
    for j in range(M):
        add(f"zero-input input({j + 1})", x_zero[j], True)
    for r in range(S):
        add(f"zero-input output({r + 1})", y_zero[r], True)
    for i in range(N + 1):
        add(f"theta with zero-input({i + 1})",
            theta_zero[i])
    add("largest drop from zero-input", drop_zero.max())
    add("branch of largest zero-input drop",
        int(np.argmax(drop_zero)) + 1, True)
    add("orig branches moved by zero-input",
        np.sum(drop_zero > 1e-9), True)
    add("mean theta orig with zero-input",
        theta_zero[:N].mean())
    for i in range(N):
        add(f"junkIn1({i + 1})", junk_in1[i], True)
    for i in range(N):
        add(f"junkOut1({i + 1})", junk_out1[i], True)
    for i in range(N):
        add(f"theta junk1({i + 1})", theta_j1[i])
    add("radially efficient junk1",
        np.sum(theta_j1 > 1 - 1e-9), True)
    add("mean theta junk1", theta_j1.mean())
    for i in range(N):
        add(f"junkIn2({i + 1})", junk_in2[i], True)
    for i in range(N):
        add(f"junkOut2({i + 1})", junk_out2[i], True)
    for i in range(N):
        add(f"theta junk2({i + 1})", theta_j2[i])
    add("radially efficient junk2",
        np.sum(theta_j2 > 1 - 1e-9), True)
    add("mean theta junk2", theta_j2.mean())
    add("n branches (rule of thumb)", N, True)
    add("3*(m+s) base", 3 * (M + S), True)
    add("3*(m+s) one junk pair", 3 * (M + S + 2), True)
    add("3*(m+s) two junk pairs", 3 * (M + S + 4), True)
    for i in range(8):
        add(f"extension flag {i + 1}", flags_ext[i], True)

    printed = [float(v) for v in run_source(source).output]
    assert len(printed) == len(expected), \
        (len(printed), len(expected))

    print(f"{'#':>3}  {'quantity':<34} {'Taraz (.m)':>14} "
          f"{'independent':>14}")
    for i, ((label, want, exact), got) in enumerate(
            zip(expected, printed)):
        print(f"{i + 1:>3}  {label:<34} {got:>14.10g} "
              f"{want:>14.10g}")
        if exact:
            assert got == want, \
                f"row {i + 1} {label}: {got} != {want}"
        else:
            assert math.isclose(got, want, rel_tol=1e-6,
                                abs_tol=1e-9), \
                f"row {i + 1} {label}: {got} != {want}"

    # Certificates on the printed numbers themselves:
    # slice the base-case lambda / slack blocks back out
    # of the printed stream (offsets follow the print
    # order documented in dea.m) and verify feasibility,
    # the phase-2 balances, and slack optimality against
    # the independent phase-2 optimum.
    base = 3 + N * M + N * S          # first theta row
    p_theta = np.array(printed[base:base + N])
    p_lam = np.array(printed[base + 2 * N + 1:
                             base + 2 * N + 1 + N * N]
                     ).reshape(N, N)
    p_sin = np.array(printed[base + 2 * N + 1 + N * N:
                             base + 2 * N + 1 + N * N
                             + N * M]).reshape(N, M)
    p_sout = np.array(printed[base + 2 * N + 1 + N * N
                              + N * M:
                              base + 2 * N + 1 + N * N
                              + N * M + N * S]
                      ).reshape(N, S)
    for i in range(N):
        assert np.all(p_lam[i] >= -1e-12)
        assert np.all(X_DATA.T @ p_lam[i]
                      <= p_theta[i] * X_DATA[i] + 1e-7), i
        assert np.all(Y_DATA.T @ p_lam[i]
                      >= Y_DATA[i] - 1e-7), i
        assert np.allclose(
            X_DATA.T @ p_lam[i] + p_sin[i],
            p_theta[i] * X_DATA[i], atol=1e-6), i
        assert np.allclose(
            Y_DATA.T @ p_lam[i] - p_sout[i],
            Y_DATA[i], atol=1e-6), i
        printed_slack_obj = float(
            np.sum(p_sin[i] / X_DATA[i])
            + np.sum(p_sout[i] / Y_DATA[i]))
        optimal_slack_obj = float(
            np.sum(s_in[i] / X_DATA[i])
            + np.sum(s_out[i] / Y_DATA[i]))
        assert abs(printed_slack_obj
                   - optimal_slack_obj) < 1e-6, i

    # Same certificates for the printed BCC block, plus
    # convexity sum(lambdaBCC) = 1 and scaleEff identity.
    # Pre-extension stream was 456 numbers; the BCC
    # block is its tail, the extension follows it.
    bbase = 456 - (2 * N + 1 + N * N + N * M
                   + N * S + N + 4)
    p_theta_b = np.array(printed[bbase:bbase + N])
    p_lam_b = np.array(printed[bbase + 2 * N + 1:
                               bbase + 2 * N + 1 + N * N]
                       ).reshape(N, N)
    p_sin_b = np.array(printed[bbase + 2 * N + 1 + N * N:
                               bbase + 2 * N + 1 + N * N
                               + N * M]).reshape(N, M)
    p_sout_b = np.array(printed[bbase + 2 * N + 1 + N * N
                                + N * M:
                                bbase + 2 * N + 1 + N * N
                                + N * M + N * S]
                        ).reshape(N, S)
    p_scale = np.array(printed[bbase + 2 * N + 1 + N * N
                               + N * M + N * S:
                               bbase + 3 * N + 1 + N * N
                               + N * M + N * S])
    for i in range(N):
        assert abs(p_lam_b[i].sum() - 1.0) < 1e-6, i
        assert np.all(X_DATA.T @ p_lam_b[i]
                      <= p_theta_b[i] * X_DATA[i]
                      + 1e-7), i
        assert np.all(Y_DATA.T @ p_lam_b[i]
                      >= Y_DATA[i] - 1e-7), i
        assert np.allclose(
            X_DATA.T @ p_lam_b[i] + p_sin_b[i],
            p_theta_b[i] * X_DATA[i], atol=1e-6), i
        assert np.allclose(
            Y_DATA.T @ p_lam_b[i] - p_sout_b[i],
            Y_DATA[i], atol=1e-6), i
        assert abs(p_scale[i]
                   - p_theta[i] / p_theta_b[i]) < 1e-6, i
        printed_obj_b = float(
            np.sum(p_sin_b[i] / X_DATA[i])
            + np.sum(p_sout_b[i] / Y_DATA[i]))
        optimal_obj_b = float(
            np.sum(s_in_b[i] / X_DATA[i])
            + np.sum(s_out_b[i] / Y_DATA[i]))
        assert abs(printed_obj_b - optimal_obj_b) < 1e-6, i


    # Certificates on the printed extension stream
    # (starts at offset 456): identities must hold on
    # the printed numbers themselves, not only on the
    # recomputation.
    ext = printed[456:]
    cur = 0

    def take(k):
        nonlocal cur
        vals = np.array(ext[cur:cur + k])
        cur += k
        return vals

    p_theta_n = take(N)
    p_rts = take(N)
    take(3)
    p_phi_c = take(N)
    p_eff_c = take(N)
    p_phi_b = take(N)
    p_eff_b = take(N)
    take(3)
    p_sup_c = take(N)
    take(N)
    p_sup_b = take(N)
    p_sup_b_ef = take(N)
    take(1)
    p_out_lo = take(N)
    p_out_hi = take(N)
    p_in_lo = take(N)
    p_in_hi = take(N)
    take(4)
    take(M + S)
    p_theta_out = take(N + 1)
    take(5)
    take(M + S)
    p_theta_zero = take(N + 1)
    take(4)
    take(2 * N)
    p_theta_j1 = take(N)
    take(2)
    take(2 * N)
    p_theta_j2 = take(N)
    take(2 + 4 + 8)
    assert cur == len(ext), (cur, len(ext))
    assert np.all(p_theta_n >= p_theta - 1e-6)
    assert np.all(p_theta_n <= p_theta_b + 1e-6)
    for i in range(N):
        want_rts = (0 if p_theta[i] / p_theta_b[i]
                    > 1 - 1e-6
                    else (-1 if abs(p_theta_b[i]
                                    - p_theta_n[i])
                          < 1e-6 else 1))
        assert p_rts[i] == want_rts, i
    assert np.allclose(p_eff_c, 1.0 / p_phi_c, atol=1e-6)
    assert np.allclose(p_eff_b, 1.0 / p_phi_b, atol=1e-6)
    assert np.max(np.abs(p_eff_c - p_theta)) < 1e-6
    assert np.max(np.abs(p_eff_b - p_theta_b)) > 0.15
    assert np.all(p_sup_c >= p_theta - 1e-6)
    assert [i + 1 for i in range(N)
            if p_sup_b_ef[i] == -2] == [7]
    assert p_sup_b[6] == 0
    for lo, hi in [(p_out_lo, p_out_hi),
                   (p_in_lo, p_in_hi)]:
        assert np.all(lo >= -1e-6)
        assert np.all(hi <= 1 + 1e-6)
        assert np.all(lo <= hi + 1e-6)
    # Adding a branch never raises a theta; adding a
    # dimension never lowers one.
    assert np.all(p_theta_out[:N] <= p_theta + 1e-6)
    assert np.all(p_theta_zero[:N] <= p_theta + 1e-6)
    assert np.all(p_theta_j1 >= p_theta - 1e-6)
    assert np.all(p_theta_j2 >= p_theta_j1 - 1e-6)

    print(f"PASS {len(expected)}/{len(expected)}: printed "
          f"values match the independent recomputation "
          f"(CCR and BCC envelopment and normalised-slack "
          f"phase 2 "
          f"by SciPy HiGHS from the raw data, theta "
          f"certified per branch (both models) by the "
          f"multiplier dual "
          f"form to 1e-9, printed lambda/slacks verified "
          f"feasible and slack-optimal; extension "
          f"(NIRS/RTS, output orientation, super-"
          f"efficiency, weight-share ranges, outlier, "
          f"zero-input, junk dimensions) recomputed "
          f"the same way with printed-stream identity "
          f"certificates; integers and raw data exact, "
          f"other values rel. tol. 1e-6).")
    print(f"theta={np.round(theta, 6).tolist()}; "
          f"efficient={[i + 1 for i in range(N) if eff[i]]}; "
          f"mean theta={float(theta.mean()):.10g}; "
          f"worst branch 7 theta={float(theta.min()):.10g}.")
    for i in range(N):
        peers = [(j + 1, round(float(lam[i, j]), 6))
                 for j in range(N) if lam[i, j] > 1e-9]
        print(f"DMU {i + 1}: theta={theta[i]:.10g} "
              f"peers={peers} "
              f"slackIn={np.round(s_in[i], 6).tolist()} "
              f"slackOut={np.round(s_out[i], 6).tolist()} "
              f"targetIn={np.round(target_in[i], 6).tolist()} "
              f"targetOut="
              f"{np.round(target_out[i], 6).tolist()}")
    print(f"thetaBCC={np.round(theta_b, 6).tolist()}; "
          f"BCC strongly efficient="
          f"{[i + 1 for i in range(N) if eff_b[i]]}; "
          f"weakly efficient (thetaBCC=1 with slack)="
          f"{[i + 1 for i in range(N) if theta_b[i] > 1 - 1e-9 and not eff_b[i]]}; "
          f"scaleEff={np.round(scale_eff, 6).tolist()}; "
          f"mean thetaBCC={float(theta_b.mean()):.10g}; "
          f"mean scaleEff={float(scale_eff.mean()):.10g}; "
          f"worst scale branch 7 "
          f"SE={float(scale_eff.min()):.10g}.")
    print(f"What-if branch 5 budget 9->6: theta "
          f"{float(theta[4]):.10g} -> "
          f"{float(theta2[4]):.10g} "
          f"(gain {float(theta2[4] - theta[4]):.10g}), "
          f"peer branch 3 lambda={float(lam2[4, 2]):.10g}, "
          f"slackOut={np.round(s_out2[4], 6).tolist()}, "
          f"targetIn={np.round(target_in2[4], 6).tolist()}, "
          f"other thetas unchanged, efficient still "
          f"{[i + 1 for i in range(N) if eff2[i]]}.")
    print(f"RTS: CRS={[i + 1 for i in range(N) if rts[i] == 0]} "
          f"DRS={[i + 1 for i in range(N) if rts[i] == -1]} "
          f"IRS={[i + 1 for i in range(N) if rts[i] == 1]}; "
          f"thetaNIRS={np.round(theta_n, 6).tolist()}.")
    print(f"Output orientation: phiCCR="
          f"{np.round(phi_c, 6).tolist()} (1/phi=theta); "
          f"phiBCC={np.round(phi_b, 6).tolist()}; "
          f"1/phiBCC={np.round(1.0 / phi_b, 6).tolist()} "
          f"vs thetaBCC, worst gap branch 9 "
          f"({float(diff_b.max()):.10g}).")
    print(f"Super-efficiency CCR="
          f"{np.round(sup_c, 6).tolist()} order "
          f"{list(sup_order)}; BCC="
          f"{np.round(sup_b, 6).tolist()} infeasible "
          f"branch 7 only.")
    print(f"Weight shares output-1: min="
          f"{np.round(out_lo, 6).tolist()} max="
          f"{np.round(out_hi, 6).tolist()}; full [0,1] "
          f"branches 1,2,3,5, forced 0 branches 6,10, "
          f"forced 1 branches 4,7,8,9.")
    print(f"Outlier [2 2]->[20 18]: theta orig="
          f"{np.round(theta_out[:N], 6).tolist()} mean "
          f"{float(theta.mean()):.10g} -> "
          f"{float(theta_out[:N].mean()):.10g}, largest "
          f"drop branch 3 ({float(drop_out.max()):.10g}).")
    print(f"Zero-input [0 6]->[12 9]: theta orig="
          f"{np.round(theta_zero[:N], 6).tolist()}, "
          f"moved branches 1,5,8,10, worst branch 8 "
          f"-> {float(theta_zero[7]):.10g}.")
    print(f"Junk dimensions: radially efficient "
          f"3 -> {int(np.sum(theta_j1 > 1 - 1e-9))} -> "
          f"{int(np.sum(theta_j2 > 1 - 1e-9))}, mean "
          f"theta {float(theta.mean()):.10g} -> "
          f"{float(theta_j1.mean()):.10g} -> "
          f"{float(theta_j2.mean()):.10g}; rule of thumb "
          f"n>=3(m+s): 10 < 12 base.")



if __name__ == "__main__":
    main()
