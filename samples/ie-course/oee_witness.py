#!/usr/bin/env python3
"""Independent witness for oee.m (OEE and the TPM six
big losses, Nakajima).

Independent routes, deliberately not the .m's float
code:
(1) Exact rational arithmetic: every factor, loss,
    share, inverse-design value and sweep point is
    recomputed with fractions.Fraction from the raw
    inputs, so no rounding path is shared with the
    interpreter's doubles. The telescoping identity
    PPT = six losses + fully productive time and
    OEE = fully/PPT are checked exactly, as exact
    Fraction equalities, not to a tolerance.
(2) Hand cases worked by hand here:
      perfect: A = P = Q = OEE = 1.
      case 2: PPT 400, run 360, A = 0.90,
        P = 300/360 = 5/6, Q = 285/300 = 0.95,
        OEE = 0.7125; waterfall 30+10+20+40+10+5
        + 285 fully = 400.
    Baseline by hand: A = 360/440 = 9/11,
      P = 300/360 = 5/6, Q = 570/600 = 19/20,
      OEE = 57/88 = 0.647727...; losses
      45+35+24+36+9+6 = 155, fully 285, sum 440.
    Improvement total count is derived, not assumed:
      run 405 - minor 10 - reduced-speed 18 (halved
      from 36) = 377 ideal minutes, / 0.5 = 754
      units; good 742, fully 371, OEE = 371/440.
(3) Inverse design by bisection on OEE(A) = target
    (monotone in A), not by the .m's closed form
    target/(P*Q); baseline 0.85 must have NO root
    (OEE at A = 1 is P*Q = 19/24 < 0.85), the 0.75
    root and the improvement 0.85 root must match
    the printed A_needed values. Single-lever P and
    Q needed for 0.85 are likewise shown > 1, so no
    single factor can reach the target from baseline.
(4) Marginals by exact finite differences: OEE with
    one factor raised by exactly 1/100, minus OEE,
    times 100, must equal the printed pp gain; the
    per-minute gain by removing exactly one
    unplanned minute at held P, Q; the per-defect
    gain by converting exactly one defect to good.
(5) Structural/decision checks: loss shares sum to
    exactly 1; largest single loss is breakdown,
    largest category is availability; OEE <= each
    factor; TEEP < OEE (loading < 1); sweeps
    monotone and the breakdown/defect/minor sweeps
    pass exactly through baseline OEE at the
    baseline point; improvement OEE above baseline
    but still below 0.85; P > 1 boundary flags a
    wrong ideal cycle; run/shift (charging planned
    stops) is below true availability.

The .m is run twice through mr.run_source; streams
must be identical and every printed number checked
against the exact-rational stream. Prints PASS n/n.
"""
import os
import sys
from fractions import Fraction as Fr

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "oee.m"), encoding="utf-8").read()
sys.path.insert(0, ROOT)

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def calc(shift, planned, bd, su, minor, ic, total, proc, startup):
    """Exact [PPT run A P Q OEE good fully reduced
    quality loading TEEP minor-f speed-f] as Fractions.
    ic may be int/str/Fraction; converted exactly."""
    ic = Fr(str(ic)) if not isinstance(ic, Fr) else ic
    ppt = shift - planned
    run = ppt - bd - su
    a = Fr(run, ppt)
    p = ic * total / run
    good = total - proc - startup
    q = Fr(good, total)
    oee = a * p * q
    fully = ic * good
    reduced = run - minor - ic * total
    quality = ic * (proc + startup)
    loading = Fr(ppt, shift)
    teep = fully / shift
    minor_f = Fr(run - minor, run)
    speed_f = ic * total / (run - minor)
    return [ppt, run, a, p, q, oee, good, fully, reduced,
            quality, loading, teep, minor_f, speed_f]


def losses(bd, su, minor, vec, ic, proc, startup):
    ic = Fr(str(ic)) if not isinstance(ic, Fr) else ic
    return [Fr(bd), Fr(su), Fr(minor), vec[8],
            ic * proc, ic * startup]


# (2) Hand cases.
h1 = calc(480, 80, 0, 0, 0, 2, 200, 0, 0)
check(h1[2:6] == [Fr(1)] * 4, f"perfect hand case {h1[2:6]}")
h2 = calc(480, 80, 30, 10, 20, 1, 300, 10, 5)
check(h2[2:6] == [Fr(9, 10), Fr(5, 6), Fr(19, 20), Fr(57, 80)],
      f"hand case 2 factors {h2[2:6]}")
check(sum(losses(30, 10, 20, h2, 1, 10, 5)) + h2[7] == 400,
      "hand case 2 waterfall does not telescope to PPT")

# Baseline and improvement, exact.
b = calc(480, 40, 45, 35, 24, "0.5", 600, 18, 12)
check(b[2] == Fr(9, 11) and b[3] == Fr(5, 6) and b[4] == Fr(19, 20),
      f"baseline factors {b[2:5]}")
check(b[5] == Fr(57, 88), f"baseline OEE {b[5]} != 57/88")
check(b[6] == 570 and b[7] == 285, "baseline good/fully wrong")
# Improvement total derived from freed time.
run2 = 440 - 20 - 15
total2 = (run2 - 10 - Fr(36, 2)) / Fr(1, 2)
check(total2 == 754, f"derived improvement total {total2} != 754")
g = calc(480, 40, 20, 15, 10, "0.5", 754, 8, 4)
check(g[5] == Fr(371, 440), f"improvement OEE {g[5]} != 371/440")
check(g[8] == 18 and b[8] == 36,
      "reduced-speed loss not halved 36 -> 18")
check(g[6] == 742 and g[7] == 371, "improvement good/fully wrong")

lb = losses(45, 35, 24, b, "0.5", 18, 12)
lg = losses(20, 15, 10, g, "0.5", 8, 4)
check(lb == [45, 35, 24, 36, 9, 6], f"baseline losses {lb}")
check(lg == [20, 15, 10, 18, 4, 2], f"improvement losses {lg}")
# (1) Exact telescoping and product identities.
for name, vec, ls in [("baseline", b, lb), ("improvement", g, lg)]:
    check(sum(ls) + vec[7] == vec[0],
          f"{name} waterfall does not telescope to PPT")
    check(vec[5] == vec[7] / vec[0],
          f"{name} OEE != fully/PPT exactly")
    check(vec[11] == vec[10] * vec[5],
          f"{name} TEEP != loading*OEE exactly")
    check(vec[3] == vec[12] * vec[13],
          f"{name} P != minor-factor*speed-factor exactly")
    check(vec[5] <= min(vec[2], vec[3], vec[4]),
          f"{name} OEE above a factor")
    check(vec[11] < vec[5], f"{name} TEEP not below OEE")
    check(all(x > 0 for x in ls), f"{name} non-positive loss")

shares = [x / sum(lb) for x in lb]
check(sum(shares) == 1, "baseline loss shares do not sum to 1")
check(max(range(6), key=lambda j: lb[j]) == 0,
      "largest baseline loss is not breakdown")
cat = [lb[0] + lb[1], lb[2] + lb[3], lb[4] + lb[5]]
check(cat == [80, 60, 15], f"category losses {cat}")
check(max(range(3), key=lambda j: cat[j]) == 0,
      "largest loss category is not availability")
cat_shares = [c / sum(lb) for c in cat]
check(sum(cat_shares) == 1, "category shares do not sum to 1")

# (5) Decisions.
target = Fr(85, 100)
wc = Fr(90, 100) * Fr(95, 100) * Fr(999, 1000)
check(b[5] < target < wc or b[5] < wc,
      "baseline not below world-class benchmark")
check(b[5] < g[5] < target,
      "improvement not strictly between baseline and 0.85")
check(g[6] - b[6] == 172, "good-count gain != 172 units")

# (3) Inverse design: closed form exact + bisection.
a_need = target / (b[3] * b[4])
check(a_need == Fr(102, 95) and a_need > 1,
      f"baseline A_needed {a_need} not 102/95 > 1")
check(b[3] * b[4] == Fr(19, 24) < target,
      "max baseline OEE at A=1 not 19/24 < 0.85")
p_need = target / (b[2] * b[4])
q_need = target / (b[2] * b[3])
check(p_need > 1 and q_need > 1,
      "a single lever reaches 0.85 from baseline")
a_need75 = Fr(75, 100) / (b[3] * b[4])
budget75 = b[0] * (1 - a_need75)
cut75 = 80 - budget75
check(0 < budget75 < 80, "0.75 unplanned budget not inside (0,80)")
a_need_g = target / (g[3] * g[4])
budget_g = g[0] * (1 - a_need_g)
cut_g = 35 - budget_g
check(g[2] < a_need_g <= 1, "improvement A_needed not in (A, 1]")
check(0 < cut_g < 35, "improvement additional cut not in (0,35)")


def bisect_a(p, q, tgt):
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if mid * float(p) * float(q) < float(tgt):
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


check(abs(bisect_a(b[3], b[4], Fr(75, 100)) - float(a_need75)) < 1e-12,
      "bisection A for 0.75 != closed form")
check(abs(bisect_a(g[3], g[4], target) - float(a_need_g)) < 1e-12,
      "bisection A for improvement 0.85 != closed form")
check(1.0 * float(b[3]) * float(b[4]) < float(target),
      "baseline OEE(A) brackets 0.85: infeasibility wrong")

# (4) Marginals by exact finite differences (pp).
marg = [b[3] * b[4], b[2] * b[4], b[2] * b[3]]
fd = [((b[2] + Fr(1, 100)) * b[3] * b[4] - b[5]) * 100,
      (b[2] * (b[3] + Fr(1, 100)) * b[4] - b[5]) * 100,
      (b[2] * b[3] * (b[4] + Fr(1, 100)) - b[5]) * 100]
check(fd == marg, f"finite-difference marginals {fd} != {marg}")
check(marg[0] > marg[1] > marg[2],
      "marginal order is not A > P > Q per pp")
per_min = 100 * b[3] * b[4] / b[0]
fd_min = ((Fr(361, 440)) * b[3] * b[4] - b[5]) * 100
check(fd_min == per_min, "per-minute gain != finite difference")
per_good = 100 * Fr(1, 2) / b[0]
fd_good = (Fr(571, 2) / 440 - b[5]) * 100
check(fd_good == per_good,
      "per-converted-defect gain != finite difference")

# Sweeps, exact.
a_sweep = [Fr(70 + 5 * i, 100) * b[3] * b[4] for i in range(7)]
p_sweep = [b[2] * Fr(70 + 5 * i, 100) * b[4] for i in range(7)]
q_sweep = [b[2] * b[3] * Fr(85 + 3 * i, 100) for i in range(6)]
bd_sweep = [Fr(440 - 35 - x, 440) * b[3] * b[4]
            for x in [0, 15, 30, 45, 60, 90]]
def_sweep = [b[2] * b[3] * Fr(600 - x, 600)
             for x in [0, 10, 20, 30, 45, 60]]
min_sweep = [b[2] * (Fr(360 - x, 360) * b[13]) * b[4]
             for x in [0, 12, 24, 36, 48]]
for name, sw in [("A", a_sweep), ("P", p_sweep), ("Q", q_sweep)]:
    check(all(sw[i] < sw[i + 1] for i in range(len(sw) - 1)),
          f"{name} sweep not strictly increasing")
for name, sw in [("breakdown", bd_sweep), ("defect", def_sweep),
                 ("minor", min_sweep)]:
    check(all(sw[i] > sw[i + 1] for i in range(len(sw) - 1)),
          f"{name} sweep not strictly decreasing")
check(bd_sweep[3] == b[5], "breakdown sweep misses baseline OEE")
check(def_sweep[3] == b[5], "defect sweep misses baseline OEE")
check(min_sweep[2] == b[5], "minor sweep misses baseline OEE")
check(a_sweep[-1] == Fr(19, 24), "A sweep endpoint != P*Q")
check(q_sweep[-1] == b[2] * b[3], "Q sweep endpoint != A*P")

# Boundaries.
p_over = Fr(1, 2) * 800 / b[1]
check(p_over == Fr(10, 9) and p_over > 1,
      "P>1 boundary value wrong")
a_wrong = Fr(b[1], 480)
check(a_wrong == Fr(3, 4) and a_wrong < b[2],
      "run/shift not below true availability")

# Expected printed stream (145), exact values floated.
expected = [480, 40, 45, 35, 24, Fr(1, 2), 600, 18, 12, target]
expected += h1[2:6] + h2[2:6]
expected += b
expected += [20, 15, 10, 754, 8, 4]
expected += g
expected += lb + [sum(lb), b[7], sum(lb) + b[7]]
expected += shares + cat + cat_shares
expected += lg + [sum(lg), g[7]]
expected += [a_need, 0, b[3] * b[4], a_need75, budget75, cut75,
             p_need, q_need, a_need_g, budget_g, cut_g,
             target - g[5], wc]
expected += marg + [per_min, per_good]
expected += a_sweep + p_sweep + q_sweep + bd_sweep + def_sweep \
    + min_sweep
expected += [p_over, 1, a_wrong, Fr(0), Fr(0), Fr(0), Fr(0),
             Fr(0), Fr(0)]
expected = [float(x) for x in expected]
check(len(expected) == 145, f"expected stream {len(expected)} != 145")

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

print("OEE: baseline A/P/Q "
      f"{float(b[2]):.4f}/{float(b[3]):.4f}/{float(b[4]):.4f} "
      f"OEE {float(b[5]):.4%} TEEP {float(b[11]):.4%} "
      f"good {b[6]} fully {float(b[7]):g} min; losses "
      f"{[int(x) for x in lb]} sum {int(sum(lb))} "
      f"(avail/perf/qual {[int(c) for c in cat]}, breakdown "
      f"share {float(shares[0]):.1%}); improvement "
      f"A/P/Q {float(g[2]):.4f}/{float(g[3]):.4f}/"
      f"{float(g[4]):.4f} OEE {float(g[5]):.4%} "
      f"TEEP {float(g[11]):.4%} good {g[6]} "
      f"(+{g[6] - b[6]}, OEE +{float((g[5] - b[5]) * 100):.2f} pp); "
      f"baseline A needed for 85% {float(a_need):.4f} "
      f"(infeasible, max {float(b[3] * b[4]):.4%}; P/Q needed "
      f"{float(p_need):.4f}/{float(q_need):.4f}); for 75% "
      f"A {float(a_need75):.4f}, unplanned budget "
      f"{float(budget75):.2f} min, cut {float(cut75):.2f}; "
      f"improvement A needed for 85% {float(a_need_g):.4f}, "
      f"budget {float(budget_g):.2f} min, extra cut "
      f"{float(cut_g):.2f} min, gap "
      f"{float((target - g[5]) * 100):.2f} pp; world class "
      f"{float(wc):.4%}; marginals pp per +1pp A/P/Q "
      f"{float(marg[0]):.4f}/{float(marg[1]):.4f}/"
      f"{float(marg[2]):.4f}, per minute {float(per_min):.4f} pp, "
      f"per converted defect {float(per_good):.4f} pp")
if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for lab in failures[:20]:
        print("  -", lab)
    sys.exit(1)
print(f"PASS {checks}/{checks}")
