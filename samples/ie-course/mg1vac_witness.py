#!/usr/bin/env python3
"""Independent witness for mg1vac.m (M/G/1 queue with
server vacations: multiple vacations, single
vacation, N-policy, vacation-length optimisation
against a switching cost, and mis-specification).

The .m script is run through Taraz (mr.run_source);
every printed number is consumed exactly once and
compared with a recomputation that shares no code
with the script:

  * Mean waits use the Levy-Yechiali / Fuhrmann-
    Cooper decomposition formulas: PK wait plus
    E[V^2]/(2 E[V]) for multiple vacations,
    E[V^2]/(2 (E[V] + q/lambda)) with
    q = E[exp(-lambda V)] for a single vacation,
    and (N-1)/(2 lambda) for the N-policy.
  * q is analytic for the deterministic, Erlang-2
    and exponential vacations and adaptive
    quadrature (scipy.integrate.quad) for the
    lognormal, where the script uses a trapezoid
    grid in log V.
  * The three policy formulas themselves are
    verified against a truncated continuous-time
    Markov chain in the exponential special case
    (lambda = 0.8, mu = 1, exponential vacations of
    mean 2, states (mode, n) truncated at n = 300,
    stationary distribution by linear solve): MV,
    SV and N = 1, 2, 5, 10 mean waits from the chain
    must match the formulas to 1e-9.  This is the
    brute-force leg: it assumes none of the
    decomposition results.
  * Optima are recomputed by brute-force scan
    (SV on the same 0.01 grid, N over 1..50) and
    the MV optimum from its first-order condition;
    identities are asserted, not assumed: SV
    vacation + idle fractions sum to 1-rho, the MV
    busy fraction is rho at every v, the N-policy
    optimum beats both vacation optima, and every
    mis-specification understates the wait.

Integers, tabulated inputs and booleans are compared
exactly, other values to 1e-6 relative (the script
prints %.10g and its lognormal q is a trapezoid
grid).
"""
import math
import os
import sys

import numpy as np
from scipy import integrate

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

LAM = 0.8
ES = 1.0
ES2 = 4.0
RHO = LAM * ES
WQ0 = LAM * ES2 / (2.0 * (1.0 - RHO))
CW = 1.0
CS = 50.0
VMEAN = 2.0
CV2_LIST = [0.0, 0.5, 1.0, 9.0]
N_LIST = [1, 2, 3, 4, 5, 8, 10, 20]
V_LIST = [0.5, 1, 2, 4, 5, 8, 10]
RHO_LIST = [0.5, 0.7, 0.8, 0.9, 0.95]


def q_of(cv2, lam=LAM, v=VMEAN):
    """P(no arrival during a vacation)."""
    if cv2 == 0.0:
        return math.exp(-lam * v)
    if cv2 == 0.5:
        return (1.0 + lam * v / 2.0) ** -2
    if cv2 == 1.0:
        return 1.0 / (1.0 + lam * v)
    s2 = math.log(1.0 + cv2)
    sig = math.sqrt(s2)
    mu = math.log(v) - s2 / 2.0
    return integrate.quad(
        lambda u: math.exp(-lam * math.exp(u))
        * math.exp(-0.5 * ((u - mu) / sig) ** 2)
        / (sig * math.sqrt(2.0 * math.pi)),
        -30.0, 30.0, epsabs=1e-13, limit=300)[0]


def ctmc_wq(policy, lam=0.8, mu=1.0, nu=0.5, n_pol=1,
            trunc=300):
    """Mean wait from a truncated CTMC, exponential
    service and vacations.  Brute force: no
    decomposition formula is used."""
    states = []
    if policy in ("MV", "SV"):
        states += [("v", n) for n in range(trunc + 1)]
        if policy == "SV":
            states += [("i", 0)]
    else:
        states += [("o", n) for n in range(n_pol)]
    states += [("b", n) for n in range(1, trunc + 1)]
    idx = {s: k for k, s in enumerate(states)}
    m = len(states)
    q = np.zeros((m, m))

    def add(a, b, rate):
        if b in idx:
            q[idx[a], idx[b]] += rate

    for mode, n in states:
        if mode == "v":
            if n < trunc:
                add((mode, n), ("v", n + 1), lam)
            if n == 0:
                if policy == "SV":
                    add((mode, n), ("i", 0), nu)
                # MV: vacation restarts, self-loop.
            else:
                add((mode, n), ("b", n), nu)
        elif mode == "i":
            add((mode, n), ("b", 1), lam)
        elif mode == "o":
            add((mode, n),
                ("o", n + 1) if n + 1 < n_pol
                else ("b", n_pol), lam)
        else:
            if n < trunc:
                add((mode, n), ("b", n + 1), lam)
            add((mode, n),
                ("b", n - 1) if n > 1
                else (("v", 0) if policy in ("MV", "SV")
                      else ("o", 0)), mu)
    q[np.arange(m), np.arange(m)] = -q.sum(axis=1)
    a = q.T.copy()
    a[-1] = 1.0
    b = np.zeros(m)
    b[-1] = 1.0
    pi = np.linalg.solve(a, b)
    mean_n = sum(p * s[1] for p, s in zip(pi, states))
    return mean_n / lam - 1.0 / mu


def main():
    # Brute-force verification of the policy formulas
    # in the exponential special case (E[S^2] = 2).
    wq0_exp = LAM * 2.0 / (2.0 * (1.0 - RHO))
    q_exp = q_of(1.0)
    assert abs(ctmc_wq("MV")
               - (wq0_exp + VMEAN)) < 1e-9
    assert abs(ctmc_wq("SV") - (wq0_exp + 2 * VMEAN ** 2
               / (2.0 * (VMEAN + q_exp / LAM)))) < 1e-9
    for n_pol in (1, 2, 5, 10):
        assert abs(ctmc_wq("N", n_pol=n_pol)
                   - (wq0_exp + (n_pol - 1)
                      / (2.0 * LAM))) < 1e-9

    with open(os.path.join(HERE, "mg1vac.m")) as fh:
        source = fh.read()
    printed = [float(v) for v in run_source(source).output]
    cursor = 0
    checks = 0

    def take(expected, exact=False):
        nonlocal cursor, checks
        value = printed[cursor]
        cursor += 1
        checks += 1
        if exact:
            assert value == expected, (cursor, value, expected)
        else:
            tol = 1e-6 * max(1.0, abs(expected))
            assert abs(value - expected) <= tol, \
                (cursor, value, expected)

    def take_row(row, exact_cols=()):
        for k, v in enumerate(row):
            take(v, exact=(k in exact_cols))

    # Header.
    take_row([LAM, ES, ES2, RHO, WQ0, WQ0 + ES,
              LAM * (WQ0 + ES)], exact_cols=(0, 1, 2))

    # Vacation-shape rows.
    shape = []
    for cv2 in CV2_LIST:
        ev2 = VMEAN ** 2 * (1.0 + cv2)
        q = q_of(cv2)
        mv_extra = ev2 / (2.0 * VMEAN)
        sv_extra = ev2 / (2.0 * (VMEAN + q / LAM))
        p_vac = (1.0 - RHO) * VMEAN / (VMEAN + q / LAM)
        row = [cv2, ev2, q, mv_extra, WQ0 + mv_extra,
               sv_extra, WQ0 + sv_extra,
               LAM * (WQ0 + mv_extra + ES), p_vac,
               (1.0 - RHO) - p_vac]
        shape.append(row)
        take_row(row, exact_cols=(0,))
        assert abs(row[8] + row[9] - (1.0 - RHO)) < 1e-12
        assert row[6] < row[4]          # SV beats MV
    assert shape[3][4] > 2.0 * shape[0][4] - 1.0

    # N-policy rows.
    for n_pol in N_LIST:
        extra = (n_pol - 1) / (2.0 * LAM)
        start = LAM * (1.0 - RHO) / n_pol
        take_row([n_pol, extra, WQ0 + extra,
                  LAM * (WQ0 + extra + ES), start,
                  CW * LAM * (WQ0 + extra) + CS * start],
                 exact_cols=(0,))

    # Deterministic MV sweep.
    for v in V_LIST:
        q = math.exp(-LAM * v)
        wq = WQ0 + v / 2.0
        start = (1.0 - RHO) / v
        off = v / (1.0 - q)
        busy = LAM * off * ES / (1.0 - RHO)
        take_row([v, wq, start,
                  CW * LAM * wq + CS * start, off,
                  1.0 / (1.0 - q), busy, off + busy],
                 exact_cols=(0,))
        assert abs(busy / (off + busy) - RHO) < 1e-12

    # Deterministic SV sweep.
    for v in V_LIST:
        q = math.exp(-LAM * v)
        wq = WQ0 + v * v / (2.0 * (v + q / LAM))
        start = (1.0 - RHO) / (v + q / LAM)
        p_vac = (1.0 - RHO) * v / (v + q / LAM)
        take_row([v, q, wq, p_vac, (1.0 - RHO) - p_vac,
                  start, CW * LAM * wq + CS * start],
                 exact_cols=(0,))

    # Optima.
    mv_v = math.sqrt(2.0 * CS * (1.0 - RHO) / (CW * LAM))
    mv_cost = CW * LAM * (WQ0 + mv_v / 2.0) \
        + CS * (1.0 - RHO) / mv_v
    mv_cost1 = CW * LAM * (WQ0 + 0.5) + CS * (1.0 - RHO)

    def sv_cost(v):
        q = math.exp(-LAM * v)
        return CW * LAM * (WQ0 + v * v
                           / (2.0 * (v + q / LAM))) \
            + CS * (1.0 - RHO) / (v + q / LAM)

    sv_v = min((i / 100.0 for i in range(1, 3001)),
               key=sv_cost)
    n_star = min(range(1, 51),
                 key=lambda n: CW * LAM
                 * (WQ0 + (n - 1) / (2.0 * LAM))
                 + CS * LAM * (1.0 - RHO) / n)
    n_cost = CW * LAM * (WQ0 + (n_star - 1) / (2.0 * LAM)) \
        + CS * LAM * (1.0 - RHO) / n_star
    n_cost1 = CW * LAM * WQ0 + CS * LAM * (1.0 - RHO)
    take_row([mv_v, mv_cost, mv_cost1, sv_v,
              sv_cost(sv_v), sv_cost(1.0), n_star,
              n_cost, n_cost1], exact_cols=(6,))
    assert n_cost < sv_cost(sv_v) < mv_cost

    # Load sweep.
    load = []
    for r in RHO_LIST:
        lam = r / ES
        w0 = lam * ES2 / (2.0 * (1.0 - r))
        q = 1.0 / (1.0 + lam * VMEAN)
        mv_wq = w0 + VMEAN
        sv_wq = w0 + 2.0 * VMEAN ** 2 \
            / (2.0 * (VMEAN + q / lam))
        n_wq = w0 + 4.0 / (2.0 * lam)
        load.append([r, w0, mv_wq, sv_wq, n_wq,
                     mv_wq / w0])
        take_row(load[-1], exact_cols=(0,))
    assert load[0][5] > 1.9 and load[-1][5] < 1.06

    # Mis-specification rows.
    pred = [WQ0, WQ0 + 1.0, WQ0 + 1.0,
            LAM * 2.0 / (2.0 * (1.0 - RHO)) + 1.0]
    act = [shape[2][4], shape[2][4], shape[3][4],
           shape[2][4]]
    mis = []
    for p, a in zip(pred, act):
        mis.append([p, a, a / p, a - p])
        take_row(mis[-1])
        assert a > p                    # always understates
    assert mis[2][2] > 1.99

    # Boolean checks.
    expected_bools = [
        shape[3][4] > 2.0 * shape[0][4] - 1.0,
        shape[2][6] < shape[2][4],
        n_cost < sv_cost(sv_v),
        sv_cost(sv_v) < mv_cost,
        load[0][5] > 1.9,
        load[-1][5] < 1.06,
        mis[2][2] > 1.99,
        True,                           # busy fraction = rho
    ]
    for expected in expected_bools:
        take(1.0 if expected else 0.0, exact=True)

    assert cursor == len(printed), (cursor, len(printed))
    assert checks == len(printed), (checks, len(printed))
    print(f"PASS {checks}/{len(printed)}: every printed "
          f"value checked against the decomposition "
          f"formulas (lognormal q by adaptive "
          f"quadrature), themselves verified against a "
          f"truncated CTMC in the exponential case "
          f"(MV/SV/N=1,2,5,10 to 1e-9); Wq0 {WQ0:.4f}, "
          f"MV wait at E[V]=2 det {shape[0][4]:.4f}, "
          f"exp {shape[2][4]:.4f}, lognormal "
          f"{shape[3][4]:.4f}; SV exp {shape[2][6]:.6f}; "
          f"optima MV v* {mv_v:.4f} cost {mv_cost:.4f}, "
          f"SV v* {sv_v:.2f} cost {sv_cost(sv_v):.6f}, "
          f"N* {n_star} cost {n_cost:.4f} (naive "
          f"{mv_cost1:.2f}/{sv_cost(1.0):.4f}/"
          f"{n_cost1:.2f}); MV/Wq0 {load[0][5]:.4f} at "
          f"rho 0.5 to {load[-1][5]:.6f} at rho 0.95; "
          f"mis-specification ratios "
          f"{[round(r[2], 4) for r in mis]}; inputs and "
          f"booleans exact, other values rel. tol. 1e-6).")


if __name__ == "__main__":
    main()
