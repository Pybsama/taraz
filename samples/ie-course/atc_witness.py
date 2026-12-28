#!/usr/bin/env python3
"""Independent witness for atc.m (ATC dispatching
parameter study for 1||sum w_j T_j: n = 10 jobs,
look-ahead K swept over [0.5 1 1.5 2 3 4 5] crossed
with due-date tightness alpha in [0.6 0.8 1.0 1.3],
d = round(alpha * d0), against WSPT, EDD and the
exact optimum).

The instance (p, w, d0, alphas, Ks) is parsed out of
atc.m and cross-checked against the constants below,
so script and witness cannot silently disagree about
the data.  Everything else is recomputed independently
from the specification in the .m header, by different
means where the script had a choice:

  * exact optimum by the reverse subset recursion
    F(S) = min over j in S of F(S - j) +
    w(j) max(0, sum_{i in S} p(i) - d(j)) with
    memoisation (the script runs the forward DP
    appending one job at a time), the optimal
    sequence rebuilt from the argmin, ties to the
    smallest last job -- so the sequence itself may
    legitimately differ from the script's when optima
    tie, and only its cost, feasibility and tardiness
    profile are pinned, not its identity;
  * one alpha (1.0) additionally by brute-force
    enumeration of all 10! = 3628800 permutations,
    a method neither DP uses;
  * ATC, WSPT and EDD rebuilt from their rules
    (sorted() for the static rules, the script
    selects repeatedly);
  * every printed sequence certified a permutation
    and its cost recomputed from scratch; every gap
    checked nonnegative (no rule beats the optimum).

The .m script is run through the Taraz CLI (mr.py);
every printed number is compared (integers exactly,
other values to 1e-6 relative; the script prints
%.10g).  Each comparison and each certificate counts
as one check.  Prints PASS n/n.
"""
import itertools
import math
import os
import re
import subprocess
import sys
from fractions import Fraction
from functools import lru_cache

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "atc.m"),
           encoding="utf-8").read()

N = 10
P = [2, 9, 4, 6, 5, 2, 13, 10, 2, 6]
W = [4, 1, 3, 4, 6, 10, 4, 1, 10, 4]
D0 = [34, 27, 17, 42, 42, 38, 31, 29, 43, 17]
ALPHAS = [Fraction(3, 5), Fraction(4, 5), Fraction(1),
          Fraction(13, 10)]
KS = [Fraction(1, 2), Fraction(1), Fraction(3, 2),
      Fraction(2), Fraction(3), Fraction(4), Fraction(5)]

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


# --- instance parsed from the .m, cross-checked ----
def parse_vec(name):
    m = re.search(rf"^{name} = \[(.*?)\];", SRC, re.M)
    return m.group(1).split()


check([int(x) for x in parse_vec("p")] == P,
      "processing times in .m disagree")
check([int(x) for x in parse_vec("w")] == W,
      "weights in .m disagree")
check([int(x) for x in parse_vec("d0")] == D0,
      "base due dates in .m disagree")
check([Fraction(x) for x in parse_vec("alphas")] == ALPHAS,
      "alphas in .m disagree")
check([Fraction(x) for x in parse_vec("Ks")] == KS,
      "K values in .m disagree")
check(all(p > 0 for p in P) and all(w > 0 for w in W),
      "a processing time or weight is not positive")
SUMP = sum(P)


def due(alpha):
    # round half up, exactly, on Fractions; no
    # alpha * d0 lands on a half in this instance.
    out = []
    for x in D0:
        v = alpha * x
        check(v.denominator != 2,
              f"alpha*d0 = {v} is a half, rounding "
              f"convention would matter")
        out.append(math.floor(v + Fraction(1, 2)))
    return out


def seq_cost(seq, d):
    t = c = 0
    for j in seq:
        t += P[j]
        c += W[j] * max(0, t - d[j])
    return c


def certify(seq, d, label):
    check(sorted(seq) == list(range(N)),
          f"{label}: sequence is not a permutation")
    return seq_cost(seq, d)


# --- exact optimum, reverse recursion --------------
def exact(d):
    psum = [0] * (1 << N)
    for mask in range(1, 1 << N):
        lsb = mask & -mask
        i = lsb.bit_length() - 1
        psum[mask] = psum[mask ^ lsb] + P[i]

    @lru_cache(maxsize=None)
    def F(mask):
        if mask == 0:
            return 0
        return min(F(mask ^ (1 << j)) +
                   W[j] * max(0, psum[mask] - d[j])
                   for j in range(N) if mask >> j & 1)

    full = (1 << N) - 1
    seq, mask = [], full
    while mask:
        j = min((j for j in range(N) if mask >> j & 1),
                key=lambda j: (F(mask ^ (1 << j)) +
                               W[j] * max(0, psum[mask]
                                          - d[j]), j))
        seq.append(j)
        mask ^= 1 << j
    seq.reverse()
    return F(full), seq


def brute(d):
    best = None
    for perm in itertools.permutations(range(N)):
        t = c = 0
        for j in perm:
            t += P[j]
            if t > d[j]:
                c += W[j] * (t - d[j])
                if best is not None and c >= best:
                    break
        if best is None or c < best:
            best = c
    return best


# --- dispatching rules, rebuilt --------------------
def atc(d, K):
    rem = list(range(N))
    t = 0
    seq = []
    while rem:
        pbar = sum(P[j] for j in rem) / len(rem)
        j = max(rem, key=lambda j: (
            (W[j] / P[j]) * math.exp(
                -max(d[j] - P[j] - t, 0) / (float(K) * pbar)),
            -j))
        seq.append(j)
        rem.remove(j)
        t += P[j]
    return seq


# --- expected printed values -----------------------
# Entries are numbers, or ("seq_cost_only", seq, d)
# markers for the optimal sequence block, whose exact
# identity is not pinned under ties (see docstring);
# the marker expands to the script's own sequence,
# certified separately below.
expected = [N] + P + W + D0
expected += [SUMP, Fraction(SUMP, N),
             Fraction(sum(W), N), min(D0), max(D0),
             len(ALPHAS), len(KS)]
expected += ALPHAS + KS

rows = []
gap_pct_sum = [Fraction(0)] * len(KS)
gap_pct_max = [Fraction(0)] * len(KS)
opt_count = [0] * len(KS)
wspt_gap_sum = edd_gap_sum = Fraction(0)
best_opt_alphas = k2_opt_alphas = 0

for alpha in ALPHAS:
    d = due(alpha)
    optcost, optseq = exact(d)
    check(certify(optseq, d, f"alpha={alpha} optimum")
          == optcost,
          f"alpha={alpha}: witness optimum sequence "
          f"does not attain its DP value")
    if alpha == 1:
        check(brute(d) == optcost,
              "alpha=1: brute-force enumeration over "
              "10! permutations disagrees with the DP")
    t, comp, tard = 0, [], []
    for j in optseq:
        t += P[j]
        comp.append(t)
        tard.append(max(0, t - d[j]))
    check(comp[-1] == SUMP,
          f"alpha={alpha}: makespan is not sum(p)")
    expected += [alpha] + d
    expected += [Fraction(sum(d), N),
                 Fraction(sum(d), N * SUMP), optcost]
    expected += [("optseq", d, optcost)]
    # completion/tardiness/ntardy belong to the
    # script's optimal sequence; under a tie they may
    # differ from the witness's, so they are certified
    # from the printed sequence itself below and
    # marked here.
    expected += [("optprofile", d)] * (2 * N + 1)

    statics = {}
    for name, seq in (
            ("WSPT", sorted(range(N),
                            key=lambda j: (Fraction(P[j],
                                                     W[j]),
                                           j))),
            ("EDD", sorted(range(N),
                           key=lambda j: (d[j], j)))):
        c = certify(seq, d, f"alpha={alpha} {name}")
        check(c >= optcost,
              f"alpha={alpha}: {name} beats the optimum")
        gp = Fraction(100 * (c - optcost), optcost)
        statics[name] = (seq, c, gp)
        expected += [j + 1 for j in seq]
        expected += [c, c - optcost, gp]
    wspt_gap_sum += statics["WSPT"][2]
    edd_gap_sum += statics["EDD"][2]

    atc_rows = []
    for ki, K in enumerate(KS):
        seq = atc(d, K)
        c = certify(seq, d, f"alpha={alpha} ATC K={K}")
        check(c >= optcost,
              f"alpha={alpha} K={K}: ATC beats optimum")
        gp = Fraction(100 * (c - optcost), optcost)
        atc_rows.append((seq, c, gp))
        gap_pct_sum[ki] += gp
        gap_pct_max[ki] = max(gap_pct_max[ki], gp)
        if c == optcost:
            opt_count[ki] += 1
        expected += [K] + [j + 1 for j in seq]
        expected += [c, c - optcost, gp]
    bestk = min(range(len(KS)),
                key=lambda ki: (atc_rows[ki][1], ki))
    bc, bgp = atc_rows[bestk][1], atc_rows[bestk][2]
    expected += [KS[bestk], bc, bc - optcost, bgp]
    if bc == optcost:
        best_opt_alphas += 1
    k2 = KS.index(Fraction(2))
    expected += [atc_rows[k2][1], atc_rows[k2][2]]
    if atc_rows[k2][1] == optcost:
        k2_opt_alphas += 1
    rows.append(dict(alpha=alpha, d=d, opt=optcost,
                     optseq=optseq, statics=statics,
                     atc=atc_rows, bestk=bestk))

bestk = min(range(len(KS)),
            key=lambda ki: (gap_pct_sum[ki], ki))
for ki, K in enumerate(KS):
    expected += [K, gap_pct_sum[ki] / len(ALPHAS),
                 gap_pct_max[ki], opt_count[ki]]
expected += [KS[bestk], gap_pct_sum[bestk] / len(ALPHAS),
             gap_pct_max[bestk],
             wspt_gap_sum / len(ALPHAS),
             edd_gap_sum / len(ALPHAS),
             best_opt_alphas, k2_opt_alphas]

# --- run the script and compare every value --------
out = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "atc.m")],
    capture_output=True, text=True, timeout=300)
check(out.returncode == 0,
      f"mr.py exited {out.returncode}: {out.stderr[:200]}")
printed = [float(x) for x in out.stdout.split()]
expanded = sum(N if isinstance(e, tuple)
               and e[0] == "optseq" else 1
               for e in expected)
check(len(printed) == expanded,
      f"printed {len(printed)} values, "
      f"expected {expanded}")

pos = 0
idx = 0
printed_optseq = None
while idx < len(expected):
    want = expected[idx]
    if isinstance(want, tuple) and want[0] == "optseq":
        _, d, optcost = want
        seq = [int(x) - 1 for x in printed[pos:pos + N]]
        pos += N
        check(certify(seq, d, "printed optimal sequence")
              == optcost,
              "printed optimal sequence does not attain "
              "the exact optimum")
        printed_optseq = seq
        idx += 1
        continue
    if isinstance(want, tuple) and want[0] == "optprofile":
        _, d = want
        block = printed[pos:pos + 2 * N + 1]
        pos += 2 * N + 1
        t, comp, tard = 0, [], []
        for j in printed_optseq:
            t += P[j]
            comp.append(t)
            tard.append(max(0, t - d[j]))
        check(block[:N] == comp,
              "printed optimal completion times disagree "
              "with the printed sequence")
        check(block[N:2 * N] == tard,
              "printed optimal tardiness disagrees with "
              "the printed sequence")
        check(block[2 * N] == sum(1 for x in tard if x > 0),
              "printed tardy count disagrees")
        idx += 2 * N + 1
        continue
    got = printed[pos]
    pos += 1
    want_f = float(want)
    if want_f.is_integer():
        check(got == want_f,
              f"value {pos - 1}: printed {got}, "
              f"expected {want_f}")
    else:
        check(abs(got - want_f) <= 1e-6 * abs(want_f),
              f"value {pos - 1}: printed {got}, "
              f"expected {want_f}")
    idx += 1
check(pos == len(printed),
      f"consumed {pos} printed values of {len(printed)}")

if failures:
    print(f"FAIL: {len(failures)} of {checks} checks failed")
    for f in failures[:20]:
        print(" ", f)
    sys.exit(1)
print(f"PASS {checks}/{checks}: every printed value "
      f"matches the independent recomputation (optimum "
      f"by reverse subset recursion over 2^{N} masks, "
      f"cross-checked at alpha=1 by brute force over "
      f"10! permutations; ATC/WSPT/EDD rebuilt from "
      f"their rules; integers exact, other values rel. "
      f"tol. 1e-6), plus certificates: every printed "
      f"sequence is a permutation with recomputed cost, "
      f"the printed optimal sequence attains the exact "
      f"optimum at every alpha, and no rule's gap is "
      f"negative.")
print(f"Instance: {N} jobs, sum(p)={SUMP}, p={P}, "
      f"w={W}, d0={D0}.")
for r in rows:
    print(f"alpha={float(r['alpha'])}: d={r['d']}, "
          f"opt={r['opt']} seq={[j + 1 for j in r['optseq']]}, "
          f"WSPT={r['statics']['WSPT'][1]} "
          f"(+{float(r['statics']['WSPT'][2]):.2f}%), "
          f"EDD={r['statics']['EDD'][1]} "
          f"(+{float(r['statics']['EDD'][2]):.2f}%), "
          f"ATC costs by K="
          f"{[c for _, c, _ in r['atc']]}, "
          f"best K={float(KS[r['bestk']])}.")
for ki, K in enumerate(KS):
    print(f"K={float(K)}: mean gap "
          f"{float(gap_pct_sum[ki] / len(ALPHAS)):.4f}%, "
          f"max gap {float(gap_pct_max[ki]):.4f}%, "
          f"optimal at {opt_count[ki]}/{len(ALPHAS)} alphas.")
print(f"Overall best K={float(KS[bestk])} (mean gap "
      f"{float(gap_pct_sum[bestk] / len(ALPHAS)):.4f}%, "
      f"max {float(gap_pct_max[bestk]):.4f}%); WSPT mean "
      f"gap {float(wspt_gap_sum / len(ALPHAS)):.4f}%, EDD "
      f"mean gap {float(edd_gap_sum / len(ALPHAS)):.4f}%; "
      f"best-K ATC optimal at {best_opt_alphas}/"
      f"{len(ALPHAS)} alphas, K=2 ATC optimal at "
      f"{k2_opt_alphas}/{len(ALPHAS)}.")
