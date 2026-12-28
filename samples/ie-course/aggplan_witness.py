#!/usr/bin/env python3
"""Independent witness for aggplan.m (aggregate planning).

The raw instance (12-month demand, production rate,
initial workforce/inventory, terminal target, all cost
rates, overtime fraction, subcontract cap, what-if
factors) is parsed out of aggplan.m and cross-checked
against the constants below, so script and witness
cannot silently disagree about the instance. Every
printed number is then checked by routes that do not
reuse the .m code:

  * each case (base, demand +15%, holding cost doubled)
    is rebuilt from the raw data as a MILP -- integer
    workforce/hires/fires, regular production capped by
    workforce, overtime capped at ot_frac of regular
    capacity, subcontract cap, inventory/backlog balance,
    terminal stock target and zero terminal backlog --
    and solved to proven optimality with SciPy/HiGHS
    (milp); its LP relaxation is solved with HiGHS too.
    The printed optimum must equal the HiGHS optimum
    and the printed LP bound the HiGHS LP bound;
  * the printed monthly plan is validated as a
    certificate, not compared with HiGHS's own plan
    (alternative optima are legitimate): workforce,
    hires and fires are integers with hires/fires
    exactly the positive/negative workforce changes,
    regular and overtime production respect their
    workforce caps, subcontracting respects its cap,
    the inventory/backlog balance holds every month,
    inventory and backlog are never both positive, the
    terminal conditions hold, and the recomputed cost
    components sum to the printed total, which equals
    the HiGHS optimum -- a feasible plan at the proven
    optimum cost is optimal, whoever found it;
  * chase and level are recomputed from their
    definitions: chase workforce/production/inventory
    month by month, level workforce from the
    cumulative-demand closed form
    W = max_t ceil((cumD_t + target*[t=T] - I0)/(prod*t))
    rather than the .m feasibility scan, then both
    costed on the same accounting and their excess
    over the optimum checked;
  * totals, peaks, active-month counts, workforce
    range, cost per unit and the what-if deltas are
    recomputed from the printed plan and raw data;
  * the LP bound of every case and sweep point is
    recomputed with scipy.optimize.linprog from an
    independently built formulation (variables
    interleaved month by month, W H F P O S I B per
    month, A_ub/A_eq/bounds), not from the block
    formulation the MILP check uses;
  * inventory balance and cost of every printed plan
    (mixed optimum, chase, level, both what-ifs) are
    recomputed in exact Fraction arithmetic from the
    printed decimal strings, with no tolerance;
  * sensitivity sweeps (holding multiplier
    0.25/0.5/1/2/4, overtime cap fraction
    0/0.05/0.10/0.15/0.25/0.50) are re-solved from
    scratch, their optima and LP bounds checked
    against recorded claims, monotonicity in the
    swept parameter asserted, the anchor rows tied
    to the certificate-validated base/what-if plans,
    and each row's printed totals costed exactly in
    Fractions to the printed optimum;
  * a small 3-month instance is solved three ways:
    exact integer DP (state = previous workforce and
    net inventory, production split P/O/S enumerated
    per workforce), scipy linprog, and an exact
    Fraction dual certificate (primal feasible, dual
    feasible, objectives equal), proving the LP
    optimum value independently of the solver.

The .m script is run through Taraz (mr.run_source);
integers and counts are compared exactly, the rest to
1e-6 relative (the script prints %.10g).
"""
import math
import os
import re
import sys
from fractions import Fraction

import numpy as np
from scipy import sparse
from scipy.optimize import Bounds, LinearConstraint, linprog, milp

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

# Expected raw data, cross-checked against aggplan.m.
D = [1400, 1300, 1500, 1700, 1900, 2100, 2300, 2200,
     1900, 1700, 1500, 1600]
PROD, W0, I0, TARGET = 20, 85, 200, 100
WAGE, HIRE, FIRE = 1600, 1800, 2600
HOLD, BACK, OT, SUB = 20, 100, 145, 155
OT_FRAC, SUB_CAP = 0.15, 300
GROWTH, HOLD_MULT = 1.15, 2
T = len(D)


def parse_m_data(source):
    """Extract D and every scalar parameter."""
    code = "\n".join(line.split("%")[0]
                     for line in source.splitlines())
    body = re.search(r"\bD\s*=\s*\[(.*?)\];", code, re.S).group(1)
    dem = [int(float(v)) for v in body.split()]

    def scalar(name):
        return float(re.search(rf"\b{name}\s*=\s*([\d.]+);",
                               code).group(1))

    names = ["prod", "W0", "I0", "target", "wage", "hire_c",
             "fire_c", "hold_c", "back_c", "ot_c", "sub_c",
             "ot_frac", "sub_cap", "growth", "hold_mult"]
    return dem, tuple(scalar(n) for n in names)


def lp_formulation(dem, hold, ot_frac, prod=PROD, w0=W0,
                   i0=I0, target=TARGET, wage=WAGE,
                   hire=HIRE, fire=FIRE, back=BACK, ot=OT,
                   sub=SUB, sub_cap=SUB_CAP):
    """Independent LP formulation for linprog: variables
    interleaved month by month (W H F P O S I B each
    month), unlike the block layout of highs_solve."""
    T_ = len(dem)
    n = 8 * T_
    rates = [wage, hire, fire, 0, ot, sub, hold, back]
    c = np.array([rates[k] for _ in range(T_)
                  for k in range(8)], float)
    a_eq, b_eq, a_ub, b_ub = [], [], [], []
    for t in range(T_):
        r = np.zeros(n)               # workforce balance
        r[8 * t] = 1; r[8 * t + 1] = -1; r[8 * t + 2] = 1
        if t > 0:
            r[8 * (t - 1)] = -1; b_eq.append(0.0)
        else:
            b_eq.append(float(w0))
        a_eq.append(r)
        r = np.zeros(n)               # inventory balance
        r[8 * t + 6] = 1; r[8 * t + 7] = -1
        r[8 * t + 3] = -1; r[8 * t + 4] = -1; r[8 * t + 5] = -1
        if t > 0:
            r[8 * (t - 1) + 6] = -1; r[8 * (t - 1) + 7] = 1
            b_eq.append(-float(dem[t]))
        else:
            b_eq.append(float(i0 - dem[t]))
        a_eq.append(r)
        r = np.zeros(n)               # regular capacity
        r[8 * t + 3] = 1; r[8 * t] = -prod
        a_ub.append(r); b_ub.append(0.0)
        r = np.zeros(n)               # overtime capacity
        r[8 * t + 4] = 1; r[8 * t] = -ot_frac * prod
        a_ub.append(r); b_ub.append(0.0)
    bounds = [(0.0, None)] * n
    for t in range(T_):
        bounds[8 * t + 5] = (0.0, float(sub_cap))
    bounds[8 * (T_ - 1) + 6] = (float(target), None)
    bounds[8 * (T_ - 1) + 7] = (0.0, 0.0)
    return c, np.array(a_ub), np.array(b_ub), \
        np.array(a_eq), np.array(b_eq), bounds


def lp_bound(dem, hold, ot_frac=OT_FRAC):
    """LP relaxation optimum via scipy linprog (HiGHS)
    on the interleaved formulation."""
    c, a_ub, b_ub, a_eq, b_eq, bounds = lp_formulation(
        dem, hold, ot_frac)
    res = linprog(c, A_ub=a_ub, b_ub=b_ub, A_eq=a_eq,
                  b_eq=b_eq, bounds=bounds, method="highs")
    assert res.status == 0, res.message
    return float(res.fun)


def highs_solve(dem, hold, ot_frac=OT_FRAC):
    """MILP optimum (block formulation, HiGHS milp) and
    LP bound (interleaved formulation, linprog), both
    rebuilt from the raw data.

    Variable blocks of length T: W H F P O S I B.
    """
    n = 8 * T
    c = np.zeros(n)
    for k, rate in enumerate([WAGE, HIRE, FIRE, 0, OT, SUB,
                              hold, BACK]):
        c[k * T:(k + 1) * T] = rate
    rows, lo, hi = [], [], []
    for t in range(T):
        r = np.zeros(n)               # workforce balance
        r[t] = 1
        r[T + t] = -1
        r[2 * T + t] = 1
        if t > 0:
            r[t - 1] = -1
            rows.append(r); lo.append(0); hi.append(0)
        else:
            rows.append(r); lo.append(W0); hi.append(W0)
        r = np.zeros(n)               # inventory balance
        r[6 * T + t] = 1
        r[7 * T + t] = -1
        r[3 * T + t] = -1
        r[4 * T + t] = -1
        r[5 * T + t] = -1
        if t > 0:
            r[6 * T + t - 1] = -1
            r[7 * T + t - 1] = 1
            rows.append(r); lo.append(-dem[t]); hi.append(-dem[t])
        else:
            rows.append(r)
            lo.append(I0 - dem[t]); hi.append(I0 - dem[t])
        r = np.zeros(n)               # regular capacity
        r[3 * T + t] = 1
        r[t] = -PROD
        rows.append(r); lo.append(-np.inf); hi.append(0)
        r = np.zeros(n)               # overtime capacity
        r[4 * T + t] = 1
        r[t] = -ot_frac * PROD
        rows.append(r); lo.append(-np.inf); hi.append(0)
    lb = np.zeros(n)
    lb[7 * T - 1] = TARGET            # I(T) >= target
    ub = np.full(n, np.inf)
    ub[5 * T:6 * T] = SUB_CAP
    ub[8 * T - 1] = 0                 # B(T) = 0
    cons = LinearConstraint(sparse.csr_matrix(np.array(rows)),
                            lo, hi)
    integr = np.zeros(n)
    integr[:3 * T] = 1
    res = milp(c, integrality=integr, bounds=Bounds(lb, ub),
               constraints=cons)
    assert res.status == 0, res.message
    return float(res.fun), lp_bound(dem, hold, ot_frac)


def strategy_cost(work, prodn, inv):
    """Hires, fires, components, total for a regular-time
    -only strategy, on the MILP's accounting."""
    hires = fires = 0
    prev = W0
    for w in work:
        hires += max(w - prev, 0)
        fires += max(prev - w, 0)
        prev = w
    comp = [WAGE * sum(work), HIRE * hires, FIRE * fires,
            0, 0, HOLD * sum(inv), 0]
    return hires, fires, comp, sum(comp)


def small_instance_check():
    """3-month instance solved by exact integer DP, by
    linprog, and by an exact Fraction dual certificate.

    D=[30 50 40], prod=10, W0=3, I0=0, target=0, wage
    100, hire 50, fire 70, hold 2, backlog 30, overtime
    25 capped at 0.2*prod*W, subcontract 35 capped at
    10/month.  Incumbent W=4,4,4 producing 40/month
    costs 1200 wage + 50 hire + 20 holding = 1270, so
    any month with W>=13 (wage alone 1300) is worse and
    the DP workforce bound 12 cuts nothing optimal;
    net inventory above total demand 120 is dominated
    (cutting production never raises cost), and below
    -120 is impossible.  All costs are nonnegative, so
    pruning partial DP cost above the incumbent is safe.
    """
    dem = [30, 50, 40]
    prod, w0, i0, target = 10, 3, 0, 0
    wage, hire, fire = 100, 50, 70
    hold, back, ot, sub, otf, sub_cap = 2, 30, 25, 35, \
        Fraction(1, 5), 10
    incumbent = 1270

    # Exact DP: state (previous workforce, net stock).
    def split_cost(w):
        best = {}
        for pp in range(prod * w + 1):
            for oo in range(int(otf * prod * w) + 1):
                for ss in range(sub_cap + 1):
                    q, cost = pp + oo + ss, ot * oo + sub * ss
                    if q not in best or cost < best[q][0]:
                        best[q] = (cost, pp, oo, ss)
        return best

    splits = {w: split_cost(w) for w in range(13)}
    states = {(w0, i0): (0, ())}
    for t in range(3):
        new = {}
        for (wp, net), (cost, path) in states.items():
            for w in range(13):
                wc = wage * w + hire * max(w - wp, 0) \
                    + fire * max(wp - w, 0)
                if cost + wc > incumbent:
                    continue
                for q, (sc, pp, oo, ss) in splits[w].items():
                    net2 = net + q - dem[t]
                    if net2 > 120 or net2 < -120:
                        continue
                    cc = cost + wc + sc \
                        + hold * max(net2, 0) \
                        + back * max(-net2, 0)
                    if cc > incumbent:
                        continue
                    key = (w, net2)
                    if key not in new or cc < new[key][0]:
                        new[key] = (cc, path
                                    + ((w, pp, oo, ss, net2),))
        states = new
    dp_cost, dp_path = min(
        (cost, path) for (w, net), (cost, path)
        in states.items() if net >= target)
    assert dp_cost == incumbent, dp_cost

    # LP by linprog on the interleaved formulation.
    c, a_ub, b_ub, a_eq, b_eq, bounds = lp_formulation(
        dem, hold, float(otf), prod=prod, w0=w0, i0=i0,
        target=target, wage=wage, hire=hire, fire=fire,
        back=back, ot=ot, sub=sub, sub_cap=sub_cap)
    res = linprog(c, A_ub=a_ub, b_ub=b_ub, A_eq=a_eq,
                  b_eq=b_eq, bounds=bounds, method="highs")
    assert res.status == 0, res.message
    assert math.isclose(res.fun, dp_cost, rel_tol=1e-9)

    # Exact dual certificate in Fractions.  With y the
    # equality marginals, z<=0 the A_ub marginals and
    # lo>=0 the lower-bound marginals (upper marginals
    # are all zero here), c = A_eq^T y + A_ub^T z + lo
    # and b_eq.y + b_ub.z + sum(lb*lo) = primal optimum
    # prove no feasible plan costs less: for feasible x,
    # c.x = y.b_eq + z.(A_ub x) + lo.x
    #     >= y.b_eq + z.b_ub + lo.lb  (z<=0, lo>=0).
    def fr(v):
        return Fraction(v).limit_denominator(10 ** 6)

    x = [fr(v) for v in res.x]
    y = [fr(v) for v in res.eqlin.marginals]
    z = [fr(v) for v in res.ineqlin.marginals]
    lo_m = [fr(v) for v in res.lower.marginals]
    up_m = [fr(v) for v in res.upper.marginals]
    assert all(v == 0 for v in up_m)
    assert all(v <= 0 for v in z)
    assert all(v >= 0 for v in lo_m)
    f_eq = [[fr(v) for v in row] for row in a_eq]
    f_ub = [[fr(v) for v in row] for row in a_ub]
    f_c = [fr(v) for v in c]
    for row, rhs in zip(f_eq, b_eq):
        assert sum(a * v for a, v in zip(row, x)) == fr(rhs)
    for row, rhs in zip(f_ub, b_ub):
        assert sum(a * v for a, v in zip(row, x)) <= fr(rhs)
    for v, (lb, ub) in zip(x, bounds):
        assert v >= fr(lb)
        if ub is not None:
            assert v <= fr(ub)
    for j in range(len(x)):
        assert f_c[j] == sum(f_eq[i][j] * y[i]
                             for i in range(len(y))) \
            + sum(f_ub[i][j] * z[i] for i in range(len(z))) \
            + lo_m[j], j
    primal = sum(a * v for a, v in zip(f_c, x))
    dual = sum(fr(rhs) * v for rhs, v in zip(b_eq, y)) \
        + sum(fr(rhs) * v for rhs, v in zip(b_ub, z)) \
        + sum(fr(lb) * v
              for (lb, _), v in zip(bounds, lo_m))
    assert primal == dual == dp_cost, (primal, dual)
    return dp_cost, float(res.fun), dual, dp_path


def main():
    with open(os.path.join(HERE, "aggplan.m"),
              encoding="utf-8") as fh:
        source = fh.read()
    dem_m, scalars = parse_m_data(source)
    assert dem_m == D, "aggplan.m demand differs"
    assert scalars == (PROD, W0, I0, TARGET, WAGE, HIRE,
                       FIRE, HOLD, BACK, OT, SUB, OT_FRAC,
                       SUB_CAP, GROWTH, HOLD_MULT), \
        "aggplan.m parameters differ from witness constants"

    dem_a = [math.ceil(GROWTH * d) for d in D]
    cases = [("base", D, HOLD),
             ("demand+15%", dem_a, HOLD),
             ("holding x2", D, HOLD_MULT * HOLD)]
    solved = [highs_solve(dem, hold) for _, dem, hold in cases]

    # Instance claims the .m header and the note make:
    # (MILP optimum, LP bound) per case, chase and level
    # totals and the level workforce.
    claims = [(1848330, 1848246.987951807),
              (2111830, 2111322.5),
              (1884500, 1884500.0)]
    for (opt, lp), (want_opt, want_lp) in zip(solved, claims):
        assert math.isclose(opt, want_opt, rel_tol=1e-9), opt
        assert math.isclose(lp, want_lp, rel_tol=1e-9), lp
    base_opt = solved[0][0]

    # Chase, recomputed from its definition.
    chase_w, chase_p, chase_i = [], [], []
    inv = I0
    for t in range(T):
        need = max(D[t] + (TARGET if t == T - 1 else 0) - inv, 0)
        chase_w.append(math.ceil(need / PROD))
        chase_p.append(need)
        inv += need - D[t]
        chase_i.append(inv)
    # Level workforce from the cumulative closed form.
    cum = np.cumsum(D)
    level_w = max(math.ceil((cum[t]
                             + (TARGET if t == T - 1 else 0)
                             - I0) / (PROD * (t + 1)))
                  for t in range(T))
    assert level_w == 90, level_w
    level_p = [PROD * level_w] * T
    level_i, inv = [], I0
    for t in range(T):
        inv += level_p[t] - D[t]
        level_i.append(inv)
    assert min(level_i) >= 0 and level_i[-1] >= TARGET
    assert strategy_cost(chase_w, chase_p, chase_i)[3] == 1968000
    assert strategy_cost([level_w] * T, level_p,
                         level_i)[3] == 1925000

    raw = list(run_source(source).output)
    printed = [float(v) for v in raw]
    pos = [0]
    checks = [0]
    raw_taken = []

    def take(label, want, exact=False):
        got = printed[pos[0]]
        raw_taken.append(raw[pos[0]])
        pos[0] += 1
        checks[0] += 1
        if exact:
            assert got == want, \
                f"row {pos[0]} {label}: {got} != {want}"
        else:
            assert math.isclose(got, want, rel_tol=1e-6,
                                abs_tol=1e-9), \
                f"row {pos[0]} {label}: {got} != {want}"
        return got

    def take_raw(label):
        got = printed[pos[0]]
        raw_taken.append(raw[pos[0]])
        pos[0] += 1
        checks[0] += 1
        return got

    take("horizon", T, True)
    for t in range(T):
        take(f"D({t + 1})", D[t], True)
    for label, want in [("prod", PROD), ("W0", W0),
                        ("I0", I0), ("target", TARGET),
                        ("wage", WAGE), ("hire_c", HIRE),
                        ("fire_c", FIRE), ("hold_c", HOLD),
                        ("back_c", BACK), ("ot_c", OT),
                        ("sub_c", SUB), ("ot_frac", OT_FRAC),
                        ("sub_cap", SUB_CAP),
                        ("growth", GROWTH),
                        ("hold_mult", HOLD_MULT)]:
        take(label, want)
    take("total demand", sum(D), True)
    take("average demand", sum(D) / T)
    take("peak demand", max(D), True)
    take("peak month", D.index(max(D)) + 1, True)

    def check_case(label, dem, hold, opt, lp):
        for t in range(T):
            take(f"{label} D({t + 1})", dem[t], True)
        take(f"{label} holding cost", hold)
        take(f"{label} LP bound", lp)
        take(f"{label} MILP optimum", opt)
        take(f"{label} integrality gap", opt - lp)
        take(f"{label} integrality gap %",
             100 * (opt / lp - 1))
        take(f"{label} linprog exitflag", 1, True)
        take(f"{label} intlinprog exitflag", 1, True)
        plan = {k: [] for k in "WHFPOSIB"}
        for _ in range(T):
            for k in "WHFPOSIB":
                plan[k].append(take_raw(f"{label} plan {k}"))
        # Certificate: feasibility of the printed plan.
        prev_w, prev_net = W0, I0
        for t in range(T):
            w, h, f = plan["W"][t], plan["H"][t], plan["F"][t]
            assert w == round(w) and h == round(h) \
                and f == round(f), (label, t, w, h, f)
            assert h == max(w - prev_w, 0), (label, t, h, w)
            assert f == max(prev_w - w, 0), (label, t, f, w)
            prev_w = w
            assert -1e-6 <= plan["P"][t] <= PROD * w + 1e-6, \
                (label, t, plan["P"][t], w)
            assert -1e-6 <= plan["O"][t] \
                <= OT_FRAC * PROD * w + 1e-6, (label, t)
            assert -1e-6 <= plan["S"][t] <= SUB_CAP + 1e-6, \
                (label, t)
            assert plan["I"][t] >= -1e-6 \
                and plan["B"][t] >= -1e-6, (label, t)
            assert min(plan["I"][t], plan["B"][t]) <= 1e-6, \
                (label, t)
            net = prev_net + plan["P"][t] + plan["O"][t] \
                + plan["S"][t] - dem[t]
            assert math.isclose(plan["I"][t] - plan["B"][t],
                                net, rel_tol=1e-6,
                                abs_tol=1e-6), (label, t, net)
            prev_net = net
        assert plan["I"][-1] >= TARGET - 1e-6, label
        assert abs(plan["B"][-1]) <= 1e-6, label
        # Exact Fraction balance from the printed strings.
        plan_raw = raw_taken[-8 * T:]
        fplan = {k: [Fraction(plan_raw[8 * t + j])
                     for t in range(T)]
                 for j, k in enumerate("WHFPOSIB")}
        prev_w, prev_net = Fraction(W0), Fraction(I0)
        for t in range(T):
            assert fplan["H"][t] - fplan["F"][t] \
                == fplan["W"][t] - prev_w, (label, t)
            prev_w = fplan["W"][t]
            net = prev_net + fplan["P"][t] + fplan["O"][t] \
                + fplan["S"][t] - dem[t]
            assert fplan["I"][t] - fplan["B"][t] == net, \
                (label, t, net)
            assert fplan["P"][t] <= PROD * fplan["W"][t]
            assert fplan["O"][t] \
                <= Fraction(OT_FRAC).limit_denominator(1000) \
                * PROD * fplan["W"][t]
            assert fplan["S"][t] <= SUB_CAP
            prev_net = net
        assert fplan["I"][-1] >= TARGET
        assert fplan["B"][-1] == 0
        ftots = {k: sum(fplan[k]) for k in "WHFPOSIB"}
        frates = [WAGE, HIRE, FIRE, OT, SUB,
                  Fraction(hold).limit_denominator(1000), BACK]
        fcomp = [r * ftots[k] for r, k in
                 zip(frates, "WHFOSIB")]
        mark = len(raw_taken)
        totals = {k: sum(plan[k]) for k in "WHFPOSIB"}
        for k in "WHFPOSIB":
            take(f"{label} total {k}", totals[k])
        comp = [WAGE * totals["W"], HIRE * totals["H"],
                FIRE * totals["F"], OT * totals["O"],
                SUB * totals["S"], hold * totals["I"],
                BACK * totals["B"]]
        for c in comp:
            take(f"{label} cost component", c)
        total = sum(comp)
        take(f"{label} total cost", total)
        # Printed totals/components/total, exact Fractions.
        seg = raw_taken[mark:mark + 16]
        assert [Fraction(v) for v in seg[:8]] \
            == [ftots[k] for k in "WHFPOSIB"], label
        assert [Fraction(v) for v in seg[8:15]] == fcomp, label
        assert Fraction(seg[15]) == sum(fcomp), label
        # Feasible (above) at the HiGHS optimum: optimal.
        assert math.isclose(total, opt, rel_tol=1e-6), \
            (label, total, opt)
        take(f"{label} peak inventory", max(plan["I"]))
        take(f"{label} peak backlog", max(plan["B"]))
        for k in "OSB":
            take(f"{label} months with {k}",
                 sum(1 for v in plan[k] if v > 1e-6), True)
        take(f"{label} min workforce", min(plan["W"]), True)
        take(f"{label} max workforce", max(plan["W"]), True)
        take(f"{label} cost per unit", opt / sum(dem))
        return plan, comp

    def check_strategy(label, work, prodn, inv):
        for t in range(T):
            take(f"{label} W({t + 1})", work[t], True)
        for t in range(T):
            take(f"{label} P({t + 1})", prodn[t], True)
        for t in range(T):
            take(f"{label} I({t + 1})", inv[t], True)
        hires, fires, comp, total = strategy_cost(work,
                                                  prodn, inv)
        # Exact Fraction balance and cost of the strategy.
        net = Fraction(I0)
        for t in range(T):
            net += prodn[t] - D[t]
            assert net == inv[t] and net >= 0, (label, t)
            assert prodn[t] <= PROD * work[t], (label, t)
        fcomp = [Fraction(v) for v in comp]
        assert sum(fcomp) == total, label
        take(f"{label} total hires", hires, True)
        take(f"{label} total fires", fires, True)
        take(f"{label} peak inventory", max(inv), True)
        take(f"{label} ending inventory", inv[-1], True)
        for c in comp:
            take(f"{label} cost component", c, True)
        take(f"{label} total cost", total, True)
        take(f"{label} excess over optimum", total - base_opt)
        take(f"{label} excess %",
             100 * (total / base_opt - 1))
        return total

    plans = []
    plans.append(check_case(*cases[0], *solved[0]))
    chase_total = check_strategy("chase", chase_w, chase_p,
                                 chase_i)
    take("level workforce", level_w, True)
    level_total = check_strategy("level", [level_w] * T,
                                 level_p, level_i)
    for (label, dem, hold), (opt, lp) in zip(cases[1:],
                                             solved[1:]):
        plans.append(check_case(label, dem, hold, opt, lp))
        take(f"{label} delta", opt - base_opt)
        take(f"{label} delta %", 100 * (opt / base_opt - 1))

    # Sensitivity sweeps: re-solved from scratch, checked
    # against recorded claims, monotonicity asserted,
    # anchor rows tied to the validated plans above, and
    # each row's totals costed exactly in Fractions.
    base_totals = [sum(plans[0][0][k]) for k in "WHFPOSIB"]
    hold2_totals = [sum(plans[2][0][k]) for k in "WHFPOSIB"]
    hold_sweep = [(0.25, 1751500, 1751055.5555555555),
                  (0.5, 1787200, 1787142.8571428572),
                  (1, 1848330, 1848246.9879518072),
                  (2, 1884500, 1884500.0),
                  (4, 1891800, 1891800.0)]
    ot_sweep = [(0, 1850000, 1849750.0),
                (0.05, 1849090, 1848907.4074074074),
                (0.10, 1848700, 1848573.1707317073),
                (0.15, 1848330, 1848246.9879518072),
                (0.25, 1847650, 1847617.6470588234),
                (0.50, 1847600, 1847500.0)]

    def check_sweep(label, rows, hold_of, otf_of, anchors):
        objs = []
        for param, want_opt, want_lp in rows:
            hold, otf = hold_of(param), otf_of(param)
            opt, lp = highs_solve(D, hold, otf)
            assert math.isclose(opt, want_opt, rel_tol=1e-9), \
                (label, param, opt)
            assert math.isclose(lp, want_lp, rel_tol=1e-9), \
                (label, param, lp)
            take(f"{label} param", param)
            take(f"{label} LP bound", lp)
            take(f"{label} optimum", opt)
            take(f"{label} delta", opt - base_opt)
            take(f"{label} delta %",
                 100 * (opt / base_opt - 1))
            tots = [take_raw(f"{label} total") for _ in range(8)]
            peak_i = take_raw(f"{label} peak inventory")
            ftots = [Fraction(v)
                     for v in raw_taken[-9:-1]]
            rates = [WAGE, HIRE, FIRE, 0, OT, SUB,
                     Fraction(hold).limit_denominator(1000),
                     BACK]
            # Exact cost of the printed totals = optimum.
            assert sum(r * v for r, v in zip(rates, ftots)) \
                == Fraction(want_opt), (label, param)
            # Aggregate capacity and stock sanity.
            assert ftots[3] <= PROD * ftots[0], (label, param)
            assert ftots[4] <= Fraction(otf).limit_denominator(
                1000) * PROD * ftots[0], (label, param)
            assert ftots[5] <= T * SUB_CAP, (label, param)
            assert ftots[6] >= 0 and ftots[7] >= 0
            assert Fraction(raw_taken[-1]) >= ftots[6] / T
            if param in anchors:
                assert tots == anchors[param], (label, param)
            objs.append(opt)
        return objs

    hold_objs = check_sweep(
        "hold sweep", hold_sweep,
        lambda m: HOLD * m, lambda m: OT_FRAC,
        {1: base_totals, 2: hold2_totals})
    assert hold_objs == sorted(hold_objs), hold_objs
    ot_objs = check_sweep(
        "overtime sweep", ot_sweep,
        lambda f: HOLD, lambda f: f,
        {0.15: base_totals})
    assert ot_objs == sorted(ot_objs, reverse=True), ot_objs

    assert pos[0] == len(printed), (pos[0], len(printed))
    assert checks[0] == len(printed)

    small = small_instance_check()

    print(f"PASS {checks[0]}/{len(printed)}: printed values "
          f"match the independent recomputation (each case "
          f"rebuilt from the raw data and solved to proven "
          f"optimality with HiGHS, LP bound likewise; "
          f"printed plans validated as feasible "
          f"certificates at the optimum cost; chase and "
          f"level recomputed from their definitions, level "
          f"workforce by the cumulative closed form; "
          f"integers exact, other values rel. tol. 1e-6; "
          f"LP bounds by linprog on an interleaved "
          f"formulation; plan balances and costs exact in "
          f"Fractions; sensitivity sweeps re-solved and "
          f"monotone).")
    for (label, dem, hold), (opt, lp), (plan, comp) in zip(
            cases, solved, plans):
        print(f"{label}: demand {sum(dem)}, holding {hold}; "
              f"optimum {opt:.10g}, LP bound {lp:.10g}, "
              f"gap {opt - lp:.10g} "
              f"({100 * (opt / lp - 1):.10g}%); workforce "
              f"{min(plan['W']):.10g}..{max(plan['W']):.10g}, "
              f"hires {sum(plan['H']):.10g}, fires "
              f"{sum(plan['F']):.10g}, overtime "
              f"{sum(plan['O']):.10g}, subcontract "
              f"{sum(plan['S']):.10g}, peak stock "
              f"{max(plan['I']):.10g}, peak backlog "
              f"{max(plan['B']):.10g}.")
    print("hold sweep optima "
          + " ".join(f"{v:.10g}" for v in hold_objs)
          + " at multipliers [0.25 0.5 1 2 4]; overtime "
          "sweep optima "
          + " ".join(f"{v:.10g}" for v in ot_objs)
          + " at cap fractions [0 0.05 0.10 0.15 0.25 "
          "0.50].")
    print(f"small instance: DP optimum {small[0]}, linprog "
          f"LP optimum {small[1]:.10g}, exact Fraction dual "
          f"certificate objective {small[2]}; DP plan "
          f"{small[3]}.")
    print(f"chase {chase_total:.10g} "
          f"(+{chase_total - base_opt:.10g}, "
          f"{100 * (chase_total / base_opt - 1):.10g}% over "
          f"optimum); level {level_total:.10g} "
          f"(+{level_total - base_opt:.10g}, "
          f"{100 * (level_total / base_opt - 1):.10g}% over "
          f"optimum), level workforce {level_w}.")


if __name__ == "__main__":
    main()
