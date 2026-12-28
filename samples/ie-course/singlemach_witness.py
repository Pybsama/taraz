#!/usr/bin/env python3
"""Independent witness for singlemach.m (single-machine
scheduling theory: SPT for sum C, Smith WSPT for sum wC,
EDD for L_max/T_max, Moore-Hodgson for sum U).

Independent routes, deliberately not the .m's rule code:
(1) Exact optima for THIS 12-job instance by subset DP
    (2^12 states) for sum C, sum wC, L_max and sum U --
    each rule's printed objective must equal the DP optimum
    for its own criterion. The DP shares no logic with the
    dispatching rules.
(2) Theorem verification by brute force: 400 seeded random
    instances (n = 5..8, varied due-date tightness) -- all
    n! permutations enumerated; SPT/WSPT/EDD/MH (implemented
    here from the textbook statements) must each attain the
    brute-force optimum of their objective on every instance.
(3) Edge cases by brute force: n=1; all jobs already late;
    all jobs early under every order; identical p/w/d ties;
    one huge job among unit jobs; zero-slack chain.
(4) Structural: MH kept set is feasible (all on time) and
    maximal (no rejected job can be inserted keeping all
    on time -- checked by trying every insertion position
    and every superset via DP optimum count).

The .m is run twice through mr.run_source; streams must be
identical and every printed number checked. Prints PASS n/n.
"""
import itertools
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "singlemach.m"), encoding="utf-8").read()
sys.path.insert(0, ROOT)

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


P = [3, 5, 2, 6, 4, 7, 3, 5, 8, 4, 6, 2]
W = [2, 5, 1, 4, 3, 2, 6, 3, 5, 1, 4, 2]
D = [10, 18, 7, 25, 14, 30, 12, 20, 35, 9, 28, 6]
N = 12


def metrics(seq, p, w, d):
    t = 0
    comp = []
    for j in seq:
        t += p[j]
        comp.append(t)
    return {
        "comp": comp,
        "sumC": sum(comp),
        "sumwC": sum(w[j] * c for j, c in zip(seq, comp)),
        "Lmax": max(c - d[j] for j, c in zip(seq, comp)),
        "Tmax": max(max(0, c - d[j]) for j, c in zip(seq, comp)),
        "sumT": sum(max(0, c - d[j]) for j, c in zip(seq, comp)),
        "sumU": sum(1 for j, c in zip(seq, comp) if c > d[j]),
    }


def rules(p, w, d):
    n = len(p)
    spt = sorted(range(n), key=lambda j: (p[j], j))
    wspt = sorted(range(n), key=lambda j: (p[j] / w[j], j))
    edd = sorted(range(n), key=lambda j: (d[j], j))
    kept, rej, t = [], [], 0
    for j in edd:
        kept.append(j)
        t += p[j]
        if t > d[j]:
            k = max(kept, key=lambda x: (p[x], x))
            kept.remove(k)
            rej.append(k)
            t -= p[k]
    mh = kept + sorted(rej, key=lambda j: (d[j], j))
    return spt, wspt, edd, mh, kept, rej


# (1) Subset-DP exact optima for the 12-job instance.
def dp_optima(p, w, d):
    n = len(p)
    size = 1 << n
    sump = [0] * size
    for mask in range(1, size):
        b = mask & -mask
        j = b.bit_length() - 1
        sump[mask] = sump[mask ^ b] + p[j]
    INF = float("inf")
    # dp[mask] = best (sumC, sumwC, Lmax, sumU) scheduling mask first;
    # last job j completes at sump[mask].
    dp = [[INF] * 4 for _ in range(size)]
    dp[0] = [0, 0, -10**9, 0]
    for mask in range(1, size):
        c = sump[mask]
        for j in range(n):
            if mask >> j & 1:
                prev = dp[mask ^ (1 << j)]
                cand = [prev[0] + c,
                        prev[1] + w[j] * c,
                        max(prev[2], c - d[j]),
                        prev[3] + (1 if c > d[j] else 0)]
                for k in range(4):
                    if cand[k] < dp[mask][k]:
                        dp[mask][k] = cand[k]
    return dp[size - 1]  # sumC, sumwC, Lmax, sumU optima


opt = dp_optima(P, W, D)
spt, wspt, edd, mh, kept, rej = rules(P, W, D)
seqs = [spt, wspt, edd, mh]
mets = [metrics(s, P, W, D) for s in seqs]
check(mets[0]["sumC"] == opt[0], f"SPT sumC {mets[0]['sumC']} != DP {opt[0]}")
check(mets[1]["sumwC"] == opt[1], f"WSPT sumwC {mets[1]['sumwC']} != DP {opt[1]}")
check(mets[2]["Lmax"] == opt[2], f"EDD Lmax {mets[2]['Lmax']} != DP {opt[2]}")
check(mets[2]["Tmax"] == max(0, opt[2]), "EDD Tmax != max(0,Lmax opt)")
check(mets[3]["sumU"] == opt[3], f"MH sumU {mets[3]['sumU']} != DP {opt[3]}")
check(len(kept) == N - opt[3], "MH kept count != n - optimal tardy")
# Every rule strictly worse than optimum on some other criterion
# (the workflow's point); at least these known contrasts:
check(mets[1]["sumU"] > opt[3], "WSPT tardy count should exceed MH")
check(mets[2]["sumwC"] > opt[1], "EDD sumwC should exceed WSPT")
check(mets[3]["Lmax"] > opt[2], "MH Lmax should exceed EDD")

# (4) MH kept set feasible + maximal by insertion test.
t = 0
for j in kept:
    t += P[j]
    check(t <= D[j], f"kept job {j+1} late in MH order")
for r in rej:
    for pos in range(len(kept) + 1):
        trial = kept[:pos] + [r] + kept[pos:]
        tt, ok = 0, True
        for j in trial:
            tt += P[j]
            if tt > D[j]:
                ok = False
        check(not ok, f"rejected {r+1} insertable at {pos} all-on-time")


# (2)+(3) Brute-force theorem verification.
def brute_check(p, w, d, label):
    n = len(p)
    best = [10**18] * 4  # sumC, sumwC, Lmax, sumU
    for perm in itertools.permutations(range(n)):
        m = metrics(list(perm), p, w, d)
        vals = [m["sumC"], m["sumwC"], m["Lmax"], m["sumU"]]
        for k in range(4):
            if vals[k] < best[k]:
                best[k] = vals[k]
    s, ws, e, mh_, _, _ = rules(p, w, d)
    check(metrics(s, p, w, d)["sumC"] == best[0], f"{label}: SPT not optimal")
    check(metrics(ws, p, w, d)["sumwC"] == best[1], f"{label}: WSPT not optimal")
    check(metrics(e, p, w, d)["Lmax"] == best[2], f"{label}: EDD not optimal")
    check(metrics(mh_, p, w, d)["sumU"] == best[3], f"{label}: MH not optimal")


rng = random.Random(20261225)
for trial in range(400):
    n = rng.choice([5, 6, 7, 7, 8])
    p = [rng.randint(1, 10) for _ in range(n)]
    w = [rng.randint(1, 10) for _ in range(n)]
    total = sum(p)
    tight = rng.choice([0.3, 0.5, 0.8, 1.2])
    d = [max(1, int(rng.uniform(0.1, tight) * total)) for _ in range(n)]
    brute_check(p, w, d, f"rand{trial}")

edge_cases = [
    ([5], [3], [4], "n=1 late"),
    ([5], [3], [9], "n=1 early"),
    ([4, 4, 4], [1, 1, 1], [3, 3, 3], "all late ties"),
    ([2, 3, 4], [5, 1, 2], [100, 100, 100], "all early"),
    ([3, 3, 3, 3], [2, 2, 2, 2], [6, 6, 6, 6], "identical ties"),
    ([1, 1, 1, 20], [1, 9, 1, 1], [2, 3, 4, 21], "huge job"),
    ([2, 2, 2, 2], [4, 3, 2, 1], [2, 4, 6, 8], "zero slack"),
    ([6, 5, 4], [1, 10, 1], [6, 11, 15], "weight skew"),
]
for p, w, d, label in edge_cases:
    brute_check(p, w, d, label)

# Expected printed stream.
expected = [N, sum(P)] + P + W + D
for s, m in zip(seqs, mets):
    expected += [j + 1 for j in s] + m["comp"]
    expected += [m["sumC"], m["sumwC"], m["Lmax"], m["Tmax"],
                 m["sumT"], m["sumU"]]
expected += [len(kept), len(rej)] + [j + 1 for j in rej]
expected += [mets[1]["sumC"] - mets[0]["sumC"],
             mets[2]["sumC"] - mets[0]["sumC"],
             mets[3]["sumC"] - mets[0]["sumC"],
             mets[0]["sumwC"] - mets[1]["sumwC"],
             mets[2]["sumwC"] - mets[1]["sumwC"],
             mets[3]["sumwC"] - mets[1]["sumwC"],
             mets[0]["Lmax"] - mets[2]["Lmax"],
             mets[1]["Lmax"] - mets[2]["Lmax"],
             mets[3]["Lmax"] - mets[2]["Lmax"],
             mets[0]["sumU"] - mets[3]["sumU"],
             mets[1]["sumU"] - mets[3]["sumU"],
             mets[2]["sumU"] - mets[3]["sumU"]]
check(all(g >= 0 for g in expected[-12:]), "a printed gap is negative")

import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
check(len(v) == len(expected),
      f"printed {len(v)} values, expected {len(expected)}")
for idx, (got, want) in enumerate(zip(v, expected)):
    check(abs(got - want) <= 1e-9 * max(1.0, abs(want)),
          f"printed[{idx}] {got} != {want}")

print(f"SINGLEMACH: n=12 total p={sum(P)}; "
      f"SPT sumC={mets[0]['sumC']} (DP opt {opt[0]}), "
      f"WSPT sumwC={mets[1]['sumwC']} (DP opt {opt[1]}), "
      f"EDD Lmax={mets[2]['Lmax']} Tmax={mets[2]['Tmax']} (DP opt {opt[2]}), "
      f"MH sumU={mets[3]['sumU']} on-time {len(kept)}/{N} "
      f"rejected {[j+1 for j in rej]} (DP opt {opt[3]}); "
      f"cross-price: WSPT {mets[1]['sumU']} tardy vs MH {mets[3]['sumU']}, "
      f"EDD sumwC {mets[2]['sumwC']} vs WSPT {mets[1]['sumwC']}, "
      f"MH Lmax {mets[3]['Lmax']} vs EDD {mets[2]['Lmax']}; "
      f"theorems brute-forced on 400 random + {len(edge_cases)} edge instances")
if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for lab in failures[:20]:
        print("  -", lab)
    sys.exit(1)
print(f"PASS {checks}/{checks}")
