#!/usr/bin/env python3
"""Independent witness for pandora.m
(Pandora's box / Weitzman index search:
open costly-to-inspect options in
decreasing reservation index
z, E[(v - z)+] = c, stop when the best
in hand reaches the next index.  After
Weitzman 1979; correlation limits after
Kleinberg, Waggoner and Weyl 2016).

Pure Python, standard library only.
Four routes.  (1) The printed stream is
rebuilt from first principles: moments,
reservation indices by bisection, exact
enumeration of all value combinations
for every policy, sweep and segment.
(2) Certificates by different methods,
none assuming Weitzman's theorem:
dynamic programming over (opened set,
best in hand) for the independent case;
brute force over all 120 orders with
index stopping, independent and
correlated; dynamic programming over
the posterior (observed values) for the
comonotone coupling, whose marginals
are checked against the original laws.
(3) Closed anchors: z values by hand
(A 76, B 180, C 90, D 89.5, E 100),
zB(p) = 200 - 4/p, B/D index crossing
s = 109.5/19, cost-scale break-even
s* = 40.5 where D's index hits the
outside option.  (4) Failure readings:
mean/cheapest/mean-stopping policies
all earn 89.5 against optimal 109.44;
open-everything 103.76 and below the
outside option at cost scale 4; under
correlation the index policy earns
101.7 against a DP optimum of 109 and
an independence forecast of 109.44.
A seeded simulation of the index policy
(200,000 searches) cross-checks the
exact enumeration.

Run from the repository root:
  python3 samples/ie-course/pandora_witness.py
"""

import itertools
import math
import random
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
SRC = (ROOT / "samples" / "ie-course"
       / "pandora.m").read_text()

checks = 0
failures = []


def check(cond, msg):
    global checks
    checks += 1
    if not cond:
        failures.append(msg)


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1.0, abs(b))


# Boxes A B C D E: values, probs, cost.
BOX = [([60, 80], [0.5, 0.5], 2),
       ([0, 200], [0.8, 0.2], 4),
       ([40, 100], [0.5, 0.5], 5),
       ([90, 95], [0.9, 0.1], 1),
       ([20, 70, 130], [0.4, 0.4, 0.2], 6)]
V0 = 50.0
NAMES = "ABCDE"


def combos(boxes=BOX):
    out = []
    for idx in itertools.product(
            *[range(len(v)) for v, p, c in boxes]):
        prob = 1.0
        vals = []
        for i, k in enumerate(idx):
            prob *= boxes[i][1][k]
            vals.append(boxes[i][0][k])
        out.append((prob, vals))
    return out


def resv(vals, ps, c):
    lo, hi = -1000.0, max(vals)
    for _ in range(200):
        mid = (lo + hi) / 2
        e = sum(p * max(v - mid, 0)
                for v, p in zip(vals, ps))
        if e > c:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def order_desc(key):
    return sorted(range(5), key=lambda i: (-key[i], i))


def eval_pol(order, thr, scale=1.0, v0=V0,
             comb=None, boxes=BOX):
    """Exact policy expectation; returns the
    same 20-vector the .m evalPol returns."""
    if comb is None:
        comb = combos(boxes)
    out = [0.0] * 20
    for prob, vals in comb:
        best, cost, opened = v0, 0.0, 0
        for i in order:
            if best >= thr[i]:
                break
            cost += scale * boxes[i][2]
            opened += 1
            best = max(best, vals[i])
        pay = best - cost
        out[0] += prob * pay
        out[1] += prob * opened
        out[2] += prob * cost
        out[3] += prob * best
        if opened == 1:
            out[4] += prob
        if pay < 50:
            out[5] += prob
        if pay >= 100:
            out[6] += prob
        if best == v0:
            out[7] += prob
        out[8 + opened] += prob
        out[14 + opened] += prob * pay
    return out


MEANS = [sum(p * v for v, p in zip(vs, ps))
         for vs, ps, c in BOX]
SDS = [math.sqrt(sum(p * v * v
                     for v, p in zip(vs, ps))
                 - m * m)
       for (vs, ps, c), m in zip(BOX, MEANS)]
ZS = [resv(vs, ps, c) for vs, ps, c in BOX]
ORD = order_desc(ZS)
OPT = eval_pol(ORD, ZS)

check(all(close(z, w, 1e-9) for z, w in
          zip(ZS, [76, 180, 90, 89.5, 100])),
      f"indices {ZS}")
check(ORD == [1, 4, 2, 3, 0],
      f"order {[NAMES[i] for i in ORD]}")
check(close(OPT[0], 109.44, 1e-9)
      and close(OPT[1], 2.76, 1e-9)
      and close(OPT[2], 12.32, 1e-9)
      and close(OPT[3], 121.76, 1e-9),
      f"headline {OPT[:4]}")
for i, (vs, ps, c) in enumerate(BOX):
    exc = sum(p * max(v - ZS[i], 0)
              for v, p in zip(vs, ps))
    check(close(exc, c, 1e-9),
          f"box {NAMES[i]} reservation eq {exc} vs {c}")

# --- rebuild the printed stream ---
exp = [V0, 5, sum(c for vs, ps, c in BOX)]
for i, (vs, ps, c) in enumerate(BOX):
    exc = sum(p * max(v - ZS[i], 0)
              for v, p in zip(vs, ps))
    exp += [i + 1, c, MEANS[i], SDS[i], max(vs),
            ZS[i], exc, ZS[i] - MEANS[i]]
for pos, i in enumerate(ORD):
    exp += [pos + 1, i + 1, ZS[i], BOX[i][2],
            MEANS[i]]
exp += OPT[:8] + [OPT[0] - V0, OPT[0] - 89.5]
for k in range(6):
    pr, contrib = OPT[8 + k], OPT[14 + k]
    exp += [k, pr, contrib / pr if pr else 0.0,
            contrib]

mean_ord = order_desc(MEANS)
cheap_ord = order_desc([-c for vs, ps, c in BOX])
all_thr = [1e9] * 5
policies = [OPT,
            eval_pol(mean_ord, ZS),
            eval_pol(cheap_ord, ZS),
            eval_pol(mean_ord, MEANS),
            eval_pol(ORD, all_thr),
            eval_pol([3, 0, 1, 2, 4],
                     [0, 0, 0, 1e9, 0]),
            eval_pol(ORD, [0] * 5)]
for pid, r in enumerate(policies, 1):
    exp += [pid, r[0], r[1], r[2], OPT[0] - r[0],
            100 * (OPT[0] - r[0]) / OPT[0]]
check(all(close(policies[j][0], 89.5, 1e-9)
          for j in (1, 2, 3, 5)),
      "mean/cheapest/mean-stop/D-only all 89.5")
check(close(policies[4][0], 103.76, 1e-9)
      and close(policies[6][0], V0, 1e-12),
      "open-all 103.76, none 50")

scale_rows = {}
for s in [0.25, 0.5, 1, 1.5, 2, 3, 4, 6]:
    z2 = [resv(vs, ps, s * c) for vs, ps, c in BOX]
    o2 = order_desc(z2)
    r = eval_pol(o2, z2, scale=s)
    ra = eval_pol(o2, all_thr, scale=s)
    scale_rows[s] = (o2, r, ra, z2)
    exp += [s, o2[0] + 1, r[0], r[1], ra[0],
            z2[1], z2[3]]
check(scale_rows[6][0][0] == 3,
      "D first at cost scale 6")
check(scale_rows[4][2][0] < V0,
      "open-all below outside at scale 4")


def payoff_at_scale(s):
    z2 = [resv(vs, ps, s * c) for vs, ps, c in BOX]
    return eval_pol(order_desc(z2), z2,
                    scale=s)[0], z2


lo, hi = 1.0, 100.0
for _ in range(80):
    mid = (lo + hi) / 2
    if payoff_at_scale(mid)[0] > V0:
        lo = mid
    else:
        hi = mid
s_star = (lo + hi) / 2
pay_star, z_star = payoff_at_scale(s_star)
s_flip = (200 - 90.5) / 19
exp += [s_star, pay_star, z_star[3], s_flip,
        200 - 20 * s_flip, 0.04, ZS[0],
        200 - 4 / 0.04]
check(close(s_star, 40.5, 1e-6),
      f"s* {s_star}")
check(payoff_at_scale(40.4)[0] > V0
      and payoff_at_scale(40.6)[0] < V0 + 0.2
      and close(payoff_at_scale(40.5)[0], V0, 1e-6),
      "s* bracket")
check(close(200 - 20 * s_flip, 90.5 - s_flip, 1e-12),
      "B/D crossing algebra")

for p in [0.01, 0.04, 0.05, 0.1, 0.2, 0.3]:
    boxes2 = list(BOX)
    boxes2[1] = ([0, 200], [1 - p, p], 4)
    z2 = list(ZS)
    z2[1] = resv([0, 200], [1 - p, p], 4)
    o2 = order_desc(z2)
    r = eval_pol(o2, z2, comb=combos(boxes2),
                 boxes=boxes2)
    exp += [p, z2[1], o2[0] + 1, r[0], r[1], r[4]]
    # zB = 200 - 4/p while zB >= 0 (p >= 0.02);
    # below that the mean segment binds:
    # zB = 200 p - 4 (=-2 at p = 0.01).
    z_want = 200 - 4 / p if p >= 0.02 else 200 * p - 4
    check(close(z2[1], z_want, 1e-9),
          f"zB(p={p}) {z2[1]}")

for v in [0, 30, 50, 70, 90, 110]:
    r = eval_pol(ORD, ZS, v0=float(v))
    exp += [v, r[0], r[1], r[2], r[0] - v]

# Correlated segments: common uniform.
SEG = [(0.4, [60, 0, 40, 90, 20]),
       (0.1, [60, 0, 40, 90, 70]),
       (0.3, [80, 0, 100, 90, 70]),
       (0.1, [80, 200, 100, 90, 130]),
       (0.1, [80, 200, 100, 95, 130])]
# Marginals of the coupling = original laws.
for i, (vs, ps, c) in enumerate(BOX):
    got = {}
    for prob, vals in SEG:
        got[vals[i]] = got.get(vals[i], 0) + prob
    check(all(close(got.get(v, 0), p, 1e-12)
              for v, p in zip(vs, ps)),
          f"segment marginal box {NAMES[i]} {got}")


def seg_pol(order, thr):
    ep = ek = 0.0
    rows = []
    for prob, vals in SEG:
        best, cost, opened = V0, 0.0, 0
        for i in order:
            if best >= thr[i]:
                break
            cost += BOX[i][2]
            opened += 1
            best = max(best, vals[i])
        rows.append((best - cost, opened, best))
        ep += prob * (best - cost)
        ek += prob * opened
    return ep, ek, rows


corr_idx = seg_pol(ORD, ZS)
for (prob, vals), (pay, opened, best) in zip(
        SEG, corr_idx[2]):
    exp += [prob, pay, opened, best,
            max([V0] + vals) - 18]
corr_all = seg_pol(ORD, all_thr)
corr_c = seg_pol([2, 1, 4, 3, 0], ZS)
corr_d = seg_pol([3, 1, 4, 2, 0], ZS)
corr_bd = seg_pol([1, 3, 2, 4, 0], ZS)
exp += [corr_idx[0], corr_idx[1], corr_all[0],
        corr_c[0], corr_d[0], corr_bd[0], OPT[0],
        OPT[0] - corr_idx[0],
        corr_bd[0] - corr_idx[0]]
check(close(corr_idx[0], 101.7, 1e-9)
      and close(corr_all[0], 97.0, 1e-9)
      and close(corr_bd[0], 107.2, 1e-9),
      f"correlated {corr_idx[0]} {corr_all[0]} "
      f"{corr_bd[0]}")

exp += [1, 1, 1, 1, 1, 1, 1, 1]
check(len(exp) == 316, f"stream length {len(exp)}")

# --- certificate 1: DP, independent case ---
@lru_cache(maxsize=None)
def dp_indep(opened_mask, best):
    val = best
    for i in range(5):
        if opened_mask >> i & 1:
            continue
        vs, ps, c = BOX[i]
        ev = -c + sum(
            p * dp_indep(opened_mask | (1 << i),
                         max(best, v))
            for v, p in zip(vs, ps))
        val = max(val, ev)
    return val


dp_val = dp_indep(0, V0)
check(close(dp_val, OPT[0], 1e-9),
      f"DP independent {dp_val} vs index {OPT[0]}")

# --- certificate 2: all 120 orders ---
best_indep = max(
    (eval_pol(list(o), ZS)[0], o)
    for o in itertools.permutations(range(5)))
check(close(best_indep[0], OPT[0], 1e-9),
      f"best fixed order indep {best_indep}")
best_corr = max(
    (seg_pol(list(o), ZS)[0], o)
    for o in itertools.permutations(range(5)))
check(close(best_corr[0], 107.2, 1e-9)
      and best_corr[1] == (1, 3, 2, 4, 0),
      f"best fixed order corr {best_corr}")

# --- certificate 3: DP over the posterior
# under the comonotone coupling ---
@lru_cache(maxsize=None)
def dp_corr(obs):
    ws = [(p, v) for p, v in SEG
          if all(obs[i] == -999 or obs[i] == v[i]
                 for i in range(5))]
    tot = sum(p for p, v in ws)
    best = max([V0] + [o for o in obs if o != -999])
    val = best
    for i in range(5):
        if obs[i] != -999:
            continue
        groups = {}
        for p, v in ws:
            groups[v[i]] = groups.get(v[i], 0) + p
        ev = -BOX[i][2]
        for vi, pw in groups.items():
            no = list(obs)
            no[i] = vi
            ev += (pw / tot) * dp_corr(tuple(no))
        val = max(val, ev)
    return val


dp_corr_val = dp_corr((-999,) * 5)
check(close(dp_corr_val, 109.0, 1e-9),
      f"DP correlated {dp_corr_val}")
check(dp_corr_val - corr_idx[0] > 7,
      "index policy loses >7 under correlation")

# --- certificate 4: seeded simulation ---
rng = random.Random(732)
n_sim = 200000
tot_pay = tot_k = 0.0
for _ in range(n_sim):
    vals = []
    for vs, ps, c in BOX:
        u = rng.random()
        acc = 0.0
        pick = vs[-1]
        for v, p in zip(vs, ps):
            acc += p
            if u < acc:
                pick = v
                break
        vals.append(pick)
    best, cost, opened = V0, 0.0, 0
    for i in ORD:
        if best >= ZS[i]:
            break
        cost += BOX[i][2]
        opened += 1
        best = max(best, vals[i])
    tot_pay += best - cost
    tot_k += opened
sim_pay = tot_pay / n_sim
sim_k = tot_k / n_sim
check(abs(sim_pay - OPT[0]) < 0.6,
      f"sim payoff {sim_pay} vs {OPT[0]}")
check(abs(sim_k - OPT[1]) < 0.02,
      f"sim opened {sim_k} vs {OPT[1]}")

# --- run the .m twice through mr.run_source ---
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(val)
                 for val in interp.output])
check(outs[0] == outs[1],
      "two mr.run_source runs differ")
vals = outs[0]
check(len(vals) == 316,
      f"printed {len(vals)}, expected 316")
check(len(exp) == 316,
      f"witness stream {len(exp)}, expected 316")
for i, want in enumerate(exp):
    check(close(vals[i], want, 1e-6),
          f"printed[{i}] {vals[i]} != witness {want}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (pandora: indices "
      f"A {ZS[0]:.0f} B {ZS[1]:.0f} C {ZS[2]:.0f} "
      f"D {ZS[3]} E {ZS[4]:.0f}, order B E C D A "
      f"vs mean order D A C E B; optimal payoff "
      f"{OPT[0]} opened {OPT[1]} cost {OPT[2]} "
      f"gross {OPT[3]}, A never opened; "
      f"mean/cheapest/mean-stop/D-only all 89.5 "
      f"(loss 19.94), open-all 103.76, none 50; "
      f"cost scale 6 flips first place to D, "
      f"open-all below outside at scale 4, "
      f"break-even s* {s_star:.1f}; zB(p) tie at "
      f"p 0.04; correlated index {corr_idx[0]} vs "
      f"DP optimum {dp_corr_val:.0f} and forecast "
      f"{OPT[0]}, best fixed order B D C E A "
      f"{best_corr[0]}; DP independent {dp_val} "
      f"and 120-order brute force certify the "
      f"index policy; sim {n_sim} payoff "
      f"{sim_pay:.3f} opened {sim_k:.3f}; two "
      f"mr.run_source runs identical).")
