#!/usr/bin/env python3
"""Independent witness for assortmnl.m (step 624).

Recomputes everything from the constants parsed out of
assortmnl.m, with formulations written independently of
the sample: assortments are enumerated as itertools
combinations of product indices (the sample scans bit
masks over precomputed subset sums), greedy orders come
from Python sorted with explicit tie keys (the sample
selection-sorts by hand), local search moves are set
add/drop/swap operations (the sample flips mask bits),
and bounds and sensitivity scenarios are re-solved by
the same combination enumeration under varied
parameters.  Identities checked on top of the printed
numbers: choice probabilities plus the outside option
sum to one, expected margin contributions sum to the
gross margin, gross minus fixed equals the optimum,
and purchase plus outside units equal N before and
after the cannibalisation addition.  The sample output
comes from running mr.py on assortmnl.m, or from a file
path given as argv[1].
"""
import itertools
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "assortmnl.m")).read()

checks = 0
fails = []


def chk(name, got, want, tol=5e-6):
    global checks
    checks += 1
    if not (abs(float(got) - float(want)) <= tol):
        fails.append(f"{name}: got {got} want {want}")


def parse_vec(name):
    m = re.search(rf"^{name} = \[(.*?)\];", SRC, re.S | re.M)
    return [float(x) for x in
            m.group(1).replace("...", " ").replace(",", " ")
            .split()]


def parse_scalar(name):
    m = re.search(rf"^{name} = ([0-9.]+);", SRC, re.M)
    return float(m.group(1))


N = parse_scalar("N")
V0 = parse_scalar("v0")
CAP = parse_scalar("CAP")
M = parse_vec("m")
V = parse_vec("v")
A = parse_vec("a")
F = parse_vec("f")
n = len(M)
assert n == 12 and len(V) == len(A) == len(F) == n


def profit(S, sm=1.0, sv=1.0, sf=1.0, v0=V0, cap=CAP,
           shock=None):
    """Expected profit of assortment S (tuple of
    0-based indices); -inf if over the slot cap."""
    if sum(A[i] for i in S) > cap:
        return float("-inf")
    vs = [V[i] * sv * (shock[1] if shock and i == shock[0]
                       else 1.0) for i in S]
    return (N * sum(M[i] * sm * x for i, x in zip(S, vs))
            / (v0 + sum(vs))
            - sf * sum(F[i] for i in S))


def exact(**kw):
    """Exact optimum by combination enumeration.
    Ties break toward the smaller mask, matching the
    sample's first-strict-maximum mask scan."""
    best = None
    for r in range(n + 1):
        for S in itertools.combinations(range(n), r):
            p = profit(S, **kw)
            mask = sum(1 << i for i in S)
            if (best is None or p > best[0] + 1e-12
                    or (abs(p - best[0]) <= 1e-12
                        and mask < best[2])):
                best = (p, S, mask)
    return best


def greedy(score):
    order = sorted(range(n), key=lambda i: (-score[i], i))
    S = ()
    cur = 0.0
    for i in order:
        cand = tuple(sorted(S + (i,)))
        p = profit(cand)
        if p > cur:
            cur, S = p, cand
    return cur, S


def nested():
    order = sorted(range(n), key=lambda i: (-M[i], i))
    best, best_S = 0.0, ()
    for k in range(1, n + 1):
        S = tuple(sorted(order[:k]))
        p = profit(S)
        if p > best:
            best, best_S = p, S
    return best, best_S


def local_search(start):
    S = set(start)
    cur = profit(tuple(sorted(S)))
    steps = 0
    while True:
        cands = []
        for i in range(n):
            cands.append(S - {i} if i in S else S | {i})
            if i in S:
                for j in range(n):
                    if j not in S:
                        cands.append((S - {i}) | {j})
        best_p, best_S = cur, set(S)
        for C in cands:
            p = profit(tuple(sorted(C)))
            if p > best_p:
                best_p, best_S = p, set(C)
        if best_p <= cur:
            return cur, tuple(sorted(S)), steps
        cur, S = best_p, best_S
        steps += 1


def mask_of(S):
    return sum(1 << i for i in S)


def slots(S):
    return sum(A[i] for i in S)


# --- independent recomputation -------------------
opt_p, opt_S, opt_mask = exact()
den = V0 + sum(V[i] for i in opt_S)
gross = N * sum(M[i] * V[i] for i in opt_S) / den
fixed = sum(F[i] for i in opt_S)

single = max(((profit((i,)), i) for i in range(n)),
             key=lambda t: t[0])

scores = [M, V, [M[i] * V[i] / A[i] for i in range(n)],
          [M[i] * V[i] for i in range(n)],
          [M[i] / A[i] for i in range(n)]]
heur = [greedy(s) for s in scores]
heur.append(nested())
loc_p, loc_S, loc_steps = local_search(heur[2][1])
heur.append((loc_p, loc_S))

bounds = [exact(cap=999), exact(sf=0.0),
          exact(cap=999, sf=0.0)]

sens_spec = [
    (0.6, dict(v0=0.6)),
    (1.6, dict(v0=1.6)),
    (0.8, dict(sm=0.8)),
    (1.25, dict(sm=1.25)),
    (0.5, dict(sf=0.5)),
    (2.0, dict(sf=2.0)),
    (9.0, dict(cap=9)),
    (15.0, dict(cap=15)),
    (0.75, dict(sv=0.75)),
    (1.3, dict(sv=1.3)),
    (1.8, dict(shock=(8, 1.8))),
    (1.8, dict(shock=(2, 1.8))),
]
sens = [(val, exact(**kw)) for val, kw in sens_spec]

# best swap at the optimum
swap = max(
    ((profit(tuple(sorted((set(opt_S) - {i}) | {j}))), i, j)
     for i in opt_S for j in range(n) if j not in opt_S),
    key=lambda t: t[0])

# cannibalisation: add product 1 (index 0)
big_S = tuple(sorted(opt_S + (0,)))
big_den = V0 + sum(V[i] for i in big_S)
big_p = profit(big_S)

# --- expected printed sequence -------------------
expected = []
expected += [n, N, V0, CAP]
for i in range(n):
    expected += [M[i], V[i], A[i], F[i]]
expected += [0.0, single[1] + 1, single[0]]
expected += [
    opt_p, len(opt_S), slots(opt_S), CAP - slots(opt_S),
    sum(V[i] for i in opt_S), den,
    sum(V[i] for i in opt_S) / den, V0 / den,
    gross, fixed, N * sum(V[i] for i in opt_S) / den,
    gross / N, opt_mask,
]
expected += [1 if i in opt_S else 0 for i in range(n)]
for i in range(n):
    prob = V[i] / den if i in opt_S else 0.0
    expected += [prob, N * prob, N * prob * M[i]]
for i in range(n):
    if i in opt_S:
        expected.append(profit(
            tuple(x for x in opt_S if x != i)))
    else:
        expected.append(-1)
for i in range(n):
    if i not in opt_S and slots(opt_S) + A[i] <= CAP:
        expected.append(profit(
            tuple(sorted(opt_S + (i,)))))
    else:
        expected.append(-1)
expected += [swap[0], swap[1] + 1, swap[2] + 1]
expected += [
    big_p, big_p - opt_p, N * V[0] / big_den,
    N * sum(V[i] for i in opt_S) / den,
    N * sum(V[i] for i in opt_S) / big_den,
    N * sum(V[i] for i in opt_S) / den,
    N * sum(V[i] for i in big_S) / big_den,
    N * V0 / den, N * V0 / big_den,
]
for h, (p, S) in enumerate(heur):
    expected += [p, opt_p - p,
                 100 * (opt_p - p) / opt_p,
                 len(S), slots(S), mask_of(S)]
    if h == 6:
        expected.append(loc_steps)
for p, S, mk in bounds:
    expected += [p, p - opt_p,
                 100 * (p - opt_p) / opt_p,
                 len(S), slots(S), mk]
for val, (p, S, mk) in sens:
    expected += [val, p, len(S), slots(S), mk,
                 p - opt_p]

# --- sample output -------------------------------
if len(sys.argv) > 1:
    out = open(sys.argv[1]).read()
else:
    out = subprocess.run(
        [sys.executable, os.path.join(ROOT, "mr.py"),
         os.path.join(HERE, "assortmnl.m")],
        capture_output=True, text=True,
        check=True).stdout
got = [float(x) for x in out.split()]

chk("printed count", len(got), len(expected), tol=0)
for idx, (g, w) in enumerate(zip(got, expected)):
    # %.10g printing: relative tolerance for large values
    chk(f"line {idx + 1}", g, w,
        tol=max(5e-6, abs(w) * 1e-9))

# --- identities ----------------------------------
chk("probabilities sum to 1",
    sum(V[i] / den for i in opt_S) + V0 / den, 1.0,
    tol=1e-12)
chk("contributions sum to gross",
    sum(N * V[i] / den * M[i] for i in opt_S), gross,
    tol=1e-9)
chk("gross - fixed = optimum", gross - fixed, opt_p,
    tol=1e-9)
chk("purchase + outside units = N (optimum)",
    N * sum(V[i] for i in opt_S) / den + N * V0 / den, N,
    tol=1e-9)
chk("purchase + outside units = N (enlarged)",
    N * sum(V[i] for i in big_S) / big_den
    + N * V0 / big_den, N, tol=1e-9)
chk("local search reaches optimum", loc_p, opt_p,
    tol=1e-9)
chk("bounds dominate optimum",
    min(p for p, _, _ in bounds) >= opt_p, 1, tol=0)

print(f"optimum {opt_p:.4f} set "
      f"{tuple(i + 1 for i in opt_S)} mask {opt_mask}")
if fails:
    print(f"FAIL {len(fails)}/{checks}")
    for fmsg in fails[:20]:
        print(" ", fmsg)
    sys.exit(1)
print(f"PASS {checks}/{checks}")
