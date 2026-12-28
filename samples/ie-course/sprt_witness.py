#!/usr/bin/env python3
"""Independent witness for sprt.m (Wald SPRT lot
acceptance, p0 = 0.01 against p1 = 0.06, alpha =
0.05, beta = 0.10, truncation cap 300, against the
smallest-n fixed single-sampling plan).

The instance (p0, p1, alpha, beta, cap, ci, boundary
table sizes, p grid, observed lots, sensitivity
sets) is parsed out of sprt.m and cross-checked
against the constants below, so script and witness
cannot silently disagree about the data.  Everything
else is recomputed independently from the
specification in the .m header, by different means
where the script had a choice:

  * exact Pa / ASN / truncation by a dict-based
    absorbing-state propagation over defective
    counts (the script uses a dense vector with a
    proved loop bound), with probability-mass
    conservation Pa + Pr = 1 certified at every p;
  * the fixed plan by SciPy binom.cdf search (the
    script uses the pmf recurrence), plus a
    certificate that no smaller n admits any c;
  * Wald's h by SciPy brentq on the defining
    equation (the script bisects by hand), with
    h(p0) = 1 and h(p1) = -1 certified exactly;
  * boundary table certified from the LLR
    definition: the printed largest accepting d
    really accepts and d + 1 does not, likewise for
    rejection;
  * observed lots re-run unit by unit from their
    defective positions, decision and stopping LLR
    certified against the boundaries, and the
    previous unit certified still undecided;
  * OC monotonicity in p, ASN within [1, cap], and
    achieved risks on the conservative side of the
    nominal alpha / beta at the base setting.

The .m script is run through the Taraz CLI (mr.py);
every printed number is compared (integers exactly,
other values to 1e-6 relative; the script prints
%.10g).  Each comparison and each certificate counts
as one check.  Prints PASS n/n.
"""
import math
import os
import re
import subprocess
import sys

from scipy.optimize import brentq
from scipy.stats import binom

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "sprt.m"),
           encoding="utf-8").read()

P0, P1, ALPHA, BETA, CAP, CI = 0.01, 0.06, 0.05, 0.10, 300, 2
BND_N = [10, 20, 40, 60, 80, 100, 150, 200, 300]
GRID = [0.005, 0.01, 0.02, 0.03, 0.04, 0.05, 0.06,
        0.08, 0.10]
LOTS = [[30, 0, 0, 0, 0], [5, 14, 0, 0, 0],
        [25, 55, 90, 0, 0]]
SENS_AB = [(0.05, 0.10), (0.01, 0.10), (0.05, 0.05),
           (0.10, 0.20)]
SENS_P1 = [0.04, 0.06, 0.08]

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


# --- instance parsed from the .m, cross-checked ----
def parse_scalar(name):
    m = re.search(rf"^{name} = ([0-9.]+);", SRC, re.M)
    return float(m.group(1))


def parse_vec(name):
    m = re.search(rf"^{name} = \[(.*?)\];", SRC, re.M)
    return [float(x) for x in m.group(1).split()]


check(parse_scalar("p0") == P0, "p0 in .m disagrees")
check(parse_scalar("p1") == P1, "p1 in .m disagrees")
check(parse_scalar("alpha") == ALPHA,
      "alpha in .m disagrees")
check(parse_scalar("beta") == BETA, "beta in .m disagrees")
check(parse_scalar("cap") == CAP, "cap in .m disagrees")
check(parse_scalar("ci") == CI, "ci in .m disagrees")
check(parse_vec("bnd_n") == BND_N,
      "boundary sizes in .m disagree")
check(parse_vec("grid") == GRID, "p grid in .m disagrees")
check(parse_vec("sens_p1") == SENS_P1,
      "sensitivity p1 set in .m disagrees")
lots_m = re.search(r"^lots = \[(.*?)\];", SRC, re.M | re.S)
lots_parsed = [[int(x) for x in row.split()]
               for row in lots_m.group(1).split(";")]
check(lots_parsed == LOTS, "observed lots in .m disagree")
ab_m = re.search(r"^sens_ab = \[(.*?)\];", SRC, re.M | re.S)
ab_parsed = [tuple(float(x) for x in row.split())
             for row in ab_m.group(1).split(";")]
check(ab_parsed == SENS_AB,
      "sensitivity (alpha, beta) set in .m disagrees")


# --- independent recomputation ---------------------
def params(p0, p1, alpha, beta):
    A = (1 - beta) / alpha
    B = beta / (1 - alpha)
    L1 = math.log(p1 / p0)
    L0 = math.log((1 - p1) / (1 - p0))
    s = -L0 / (L1 - L0)
    return A, B, L1, L0, s


def llr(n, d, p0, p1):
    return (d * math.log(p1 / p0)
            + (n - d) * math.log((1 - p1) / (1 - p0)))


def sprt_exact(p, p0, p1, alpha, beta, cap=CAP):
    """Dict-state absorbing propagation; returns
    (Pa, ASN, truncation prob, Pr)."""
    A, B, _, _, _ = params(p0, p1, alpha, beta)
    logA, logB = math.log(A), math.log(B)
    dist = {0: 1.0}
    pa = pr = asn = trunc = 0.0
    for n in range(1, cap + 1):
        ndist = {}
        for d, prob in dist.items():
            for dd, q in ((d, prob * (1 - p)),
                          (d + 1, prob * p)):
                v = llr(n, dd, p0, p1)
                if v <= logB:
                    pa += q
                    asn += q * n
                elif v >= logA:
                    pr += q
                    asn += q * n
                elif n == cap:
                    trunc += q
                    asn += q * n
                    if v < 0:
                        pa += q
                    else:
                        pr += q
                else:
                    ndist[dd] = ndist.get(dd, 0.0) + q
        dist = ndist
        if not dist:
            break
    check(abs(pa + pr - 1.0) < 1e-12,
          f"mass not conserved at p={p}: Pa+Pr={pa + pr}")
    check(1.0 <= asn <= cap,
          f"ASN out of range at p={p}: {asn}")
    check(0.0 <= trunc <= 1.0,
          f"truncation prob out of range at p={p}")
    return pa, asn, trunc, pr


def wald_h(p, p0, p1):
    f = lambda h: (p * (p1 / p0) ** h
                   + (1 - p) * ((1 - p1) / (1 - p0)) ** h
                   - 1.0)
    _, _, _, _, s = params(p0, p1, ALPHA, BETA)
    if p < s:
        h = brentq(f, 1e-9, 8.0, xtol=1e-14)
    else:
        h = brentq(f, -8.0, -1e-9, xtol=1e-14)
    check(abs(f(h)) < 1e-10,
          f"Wald h does not solve its equation at p={p}")
    return h


A, B, L1, L0, S = params(P0, P1, ALPHA, BETA)
logA, logB = math.log(A), math.log(B)
hA = logA / (L1 - L0)
hB = logB / (L1 - L0)
check(abs(wald_h(P0, P0, P1) - 1.0) < 1e-9,
      "h(p0) is not 1")
check(abs(wald_h(P1, P0, P1) + 1.0) < 1e-9,
      "h(p1) is not -1")
check(P0 < S < P1, "indifference s not between p0 and p1")

expected = [P0, P1, ALPHA, BETA, CAP, CI, A, B, logA, logB,
            L1, L0, S, hA, hB, math.ceil(logB / L0)]
check(llr(math.ceil(logB / L0), 0, P0, P1) <= logB
      < llr(math.ceil(logB / L0) - 1, 0, P0, P1),
      "zero-defective acceptance n is not minimal")

for n in BND_N:
    acc = math.floor(hB + S * n)
    rej = math.ceil(hA + S * n)
    expected += [n, acc, rej]
    if acc >= 0:
        check(llr(n, acc, P0, P1) <= logB
              < llr(n, acc + 1, P0, P1),
              f"accept boundary wrong at n={n}")
    else:
        check(llr(n, 0, P0, P1) > logB,
              f"acceptance possible at n={n} but "
              f"table says none")
    check(llr(n, rej, P0, P1) >= logA
          > llr(n, rej - 1, P0, P1),
          f"reject boundary wrong at n={n}")

# Fixed plan by SciPy, with minimality certificate.
fixed = None
for n in range(1, 301):
    for c in range(0, 21):
        if (binom.cdf(c, n, P0) >= 1 - ALPHA
                and binom.cdf(c, n, P1) <= BETA):
            fixed = (n, c)
            break
    if fixed:
        break
fixed_n, fixed_c = fixed
for n in range(1, fixed_n):
    check(not any(binom.cdf(c, n, P0) >= 1 - ALPHA
                  and binom.cdf(c, n, P1) <= BETA
                  for c in range(0, 21)),
          f"fixed plan n={fixed_n} not minimal, "
          f"n={n} also feasible")
pa_f0 = binom.cdf(fixed_c, fixed_n, P0)
pa_f1 = binom.cdf(fixed_c, fixed_n, P1)
expected += [fixed_n, fixed_c, pa_f0, pa_f1, 1 - pa_f0,
             pa_f1, CI * fixed_n]

grid_rows = []
for p in GRID:
    pa, asn, trunc, _ = sprt_exact(p, P0, P1, ALPHA, BETA)
    h = wald_h(p, P0, P1)
    pa_w = (A ** h - 1) / (A ** h - B ** h)
    asn_w = ((pa_w * logB + (1 - pa_w) * logA)
             / (p * L1 + (1 - p) * L0))
    saving = 100 * (fixed_n - asn) / fixed_n
    grid_rows.append((p, pa, asn, trunc, h, pa_w, asn_w,
                      saving))
    expected += [p, pa, asn, trunc, h, pa_w, asn_w,
                 binom.cdf(fixed_c, fixed_n, p), saving,
                 CI * asn, CI * fixed_n]
check(all(grid_rows[i][1] > grid_rows[i + 1][1]
          for i in range(len(GRID) - 1)),
      "exact OC is not strictly decreasing in p")
check(all(r[7] > 0 for r in grid_rows),
      "SPRT ASN does not beat fixed n somewhere on grid")
pa_p0, asn_p0 = grid_rows[1][1], grid_rows[1][2]
pa_p1, asn_p1 = grid_rows[6][1], grid_rows[6][2]
check(1 - pa_p0 < ALPHA,
      "achieved producer risk not below nominal alpha")
check(pa_p1 < BETA,
      "achieved consumer risk not below nominal beta")
check(asn_p0 > grid_rows[1][6] and asn_p1 > grid_rows[6][6],
      "exact ASN not above Wald ASN at p0/p1 (overshoot)")
worst = max(grid_rows, key=lambda r: r[2])
expected += [1 - pa_p0, pa_p1, asn_p0, asn_p1, worst[2],
             worst[0], min(r[7] for r in grid_rows)]

lot_rows = []
for lot_id, pos in enumerate(LOTS, start=1):
    defectives = {x for x in pos if x > 0}
    d = 0
    stop = None
    for n in range(1, CAP + 1):
        d += n in defectives
        v = llr(n, d, P0, P1)
        if v <= logB:
            stop = (n, d, v, 1)
            break
        if v >= logA:
            stop = (n, d, v, -1)
            break
        if n == CAP:
            stop = (n, d, v, 0)
    n, d, v, decision = stop
    d_prev = d - (n in defectives)
    v_prev = llr(n - 1, d_prev, P0, P1) if n > 1 else 0.0
    if decision == 1:
        check(v <= logB < v_prev,
              f"lot {lot_id}: acceptance not a first crossing")
    elif decision == -1:
        check(v >= logA > v_prev,
              f"lot {lot_id}: rejection not a first crossing")
    lot_rows.append((lot_id, n, d, v, decision))
    expected += [lot_id] + pos + [
        n, d, v, v_prev, decision, CI * n,
        100 * (fixed_n - n) / fixed_n]

sens_rows = []
for a2, b2 in SENS_AB:
    A2, B2, _, _, _ = params(P0, P1, a2, b2)
    pa0, asn0, _, _ = sprt_exact(P0, P0, P1, a2, b2)
    pa1, asn1, _, _ = sprt_exact(P1, P0, P1, a2, b2)
    _, asn_mid, _, _ = sprt_exact(0.03, P0, P1, a2, b2)
    sens_rows.append((a2, b2, pa0, asn0, pa1, asn1, asn_mid))
    expected += [a2, b2, A2, B2, pa0, asn0, pa1, asn1, asn_mid]

p1_rows = []
for q1 in SENS_P1:
    _, _, _, _, s_q = params(P0, q1, ALPHA, BETA)
    pa0, asn0, _, _ = sprt_exact(P0, P0, q1, ALPHA, BETA)
    pa1, asn1, _, _ = sprt_exact(q1, P0, q1, ALPHA, BETA)
    p1_rows.append((q1, s_q, pa0, asn0, pa1, asn1))
    expected += [q1, s_q, pa0, asn0, pa1, asn1]

# --- run the script and compare every value --------
out = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "sprt.m")],
    capture_output=True, text=True, timeout=300)
check(out.returncode == 0,
      f"mr.py exited {out.returncode}: {out.stderr[:200]}")
printed = [float(x) for x in out.stdout.split()]
check(len(printed) == len(expected),
      f"printed {len(printed)} values, "
      f"expected {len(expected)}")
for i, (want, got) in enumerate(zip(expected, printed)):
    if float(want).is_integer():
        check(got == want,
              f"value {i}: printed {got}, expected {want}")
    else:
        check(abs(got - want) <= 1e-6 * abs(want),
              f"value {i}: printed {got}, expected {want}")

if failures:
    print(f"FAIL: {len(failures)} of {checks} checks failed")
    for f in failures[:20]:
        print(" ", f)
    sys.exit(1)
print(f"PASS {checks}/{checks}: every printed value "
      f"matches the independent recomputation (exact "
      f"Pa/ASN by dict-state absorbing propagation with "
      f"mass conservation, fixed plan by SciPy binom "
      f"search with minimality certificate, Wald h by "
      f"brentq, boundaries and lot crossings certified "
      f"from the LLR definition; integers exact, other "
      f"values rel. tol. 1e-6).")
print(f"SPRT p0={P0} p1={P1} alpha={ALPHA} beta={BETA} "
      f"cap={CAP}: A={A:.6g} B={B:.6g} s={S:.6g}; "
      f"achieved alpha={1 - pa_p0:.6g} (ASN {asn_p0:.4f}), "
      f"achieved beta={pa_p1:.6g} (ASN {asn_p1:.4f}); "
      f"fixed plan n={fixed_n} c={fixed_c} "
      f"Pa(p0)={pa_f0:.6g} Pa(p1)={pa_f1:.6g}.")
for r in grid_rows:
    print(f"p={r[0]:.3f}: Pa exact={r[1]:.6f} "
          f"ASN exact={r[2]:.3f} trunc={r[3]:.3g} "
          f"Pa Wald={r[5]:.6f} ASN Wald={r[6]:.3f} "
          f"saving vs fixed={r[7]:.2f}%.")
for lot_id, n, d, v, decision in lot_rows:
    word = {1: "accept", -1: "reject", 0: "truncated"}[decision]
    print(f"lot {lot_id}: {word} at n={n}, d={d}, "
          f"LLR={v:.6f}.")
for a2, b2, pa0, asn0, pa1, asn1, asn_mid in sens_rows:
    print(f"alpha={a2} beta={b2}: Pa(p0)={pa0:.6f} "
          f"ASN(p0)={asn0:.3f} Pa(p1)={pa1:.6f} "
          f"ASN(p1)={asn1:.3f} ASN(0.03)={asn_mid:.3f}.")
for q1, s_q, pa0, asn0, pa1, asn1 in p1_rows:
    print(f"p1={q1}: s={s_q:.6f} Pa(p0)={pa0:.6f} "
          f"ASN(p0)={asn0:.3f} Pa(p1)={pa1:.6f} "
          f"ASN(p1)={asn1:.3f}.")
