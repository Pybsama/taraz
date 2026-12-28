#!/usr/bin/env python3
"""Independent witness for nurseroster.m (step 616).

Recomputes everything from the instance constants parsed
out of nurseroster.m: derived counts, LP bound (with the
fairness chord cut) and exact optimum (scipy.optimize.milp
/ HiGHS, presolve on, sparse model written here), the five
heuristics reimplemented from the specification in the
sample header (including evaluation counts and rosters),
and the thirteen sensitivity scenarios re-solved exactly.
Printed rosters are also checked directly for hard
feasibility (exact coverage, senior requirement, one shift
per day, rest after night, consecutive-day windows,
contract and night bounds, unavailable days) and for their
preference/deviation components.  Each scenario's printed
preference/deviation split is certified attainable at the
scenario optimum by a second solve fixing both components,
since the split need not be unique.  The sample output
comes from running mr.py on nurseroster.m, or from a file
path given as argv[1] (a captured run of the same command).
"""
import math
import os
import re
import subprocess
import sys

import numpy as np
from scipy.optimize import LinearConstraint, Bounds, milp
from scipy.sparse import lil_matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "nurseroster.m")).read()

checks = 0
fails = []


def chk(name, got, want, tol=1e-6):
    global checks
    checks += 1
    if not (abs(float(got) - float(want)) <= tol):
        fails.append(f"{name}: got {got} want {want}")


def parse_vec(name):
    m = re.search(rf"^{name} = \[(.*?)\];", SRC, re.S | re.M)
    return [float(x) for x in
            m.group(1).replace("...", " ").replace(",", " ")
            .split()]


def parse_mat(name, rows, cols):
    m = re.search(rf"^{name} = \[(.*?)\];", SRC, re.S | re.M)
    vals = [float(x) for x in
            m.group(1).replace(";", " ").split()]
    assert len(vals) == rows * cols, (name, len(vals))
    return np.array(vals).reshape(rows, cols)


def parse_scalar(name):
    m = re.search(rf"^{name} = ([0-9.]+);", SRC, re.M)
    return float(m.group(1))


N, D = 12, 7
senior = [int(x) for x in parse_vec("senior")]
demD = parse_vec("demD")
demN = parse_vec("demN")
prefD = parse_mat("prefD", N, D)
prefN = parse_mat("prefN", N, D)
unavail = parse_mat("unavail", N, D)
pf = parse_scalar("pf")
mins = int(parse_scalar("mins"))
maxs = int(parse_scalar("maxs"))
minn = int(parse_scalar("minn"))
maxn = int(parse_scalar("maxn"))
maxcons = int(parse_scalar("maxcons"))

# Parameter dict mirrors the sample's par vector:
# pf, prefscale, demd_wd, demd_we, maxcons, rest,
# senior_req, unavail_on, maxs, mins, extraday, demn_we
PAR0 = dict(pf=pf, prefscale=1.0, demd_wd=0, demd_we=0,
            maxcons=maxcons, rest=1, senior_req=1,
            unavail_on=1, maxs=maxs, mins=mins,
            extraday=0, demn_we=0)


def setup(par):
    DD = D + par["extraday"]
    demDt, demNt = [], []
    for d in range(DD):
        base = d if d < D else d - D
        if d % 7 >= 5:
            demDt.append(demD[base] + par["demd_we"])
            demNt.append(demN[base] + par["demn_we"])
        else:
            demDt.append(demD[base] + par["demd_wd"])
            demNt.append(demN[base])
    return DD, demDt, demNt, sum(demNt) / N


def allowed(par, n, d):
    return not (par["unavail_on"] and d < D
                and unavail[n, d])


def cost_comp(roster, par):
    """roster[n][d] in {0 off, 1 day, 2 night}."""
    DD, _, _, tgt = setup(par)
    pref = 0.0
    nights = [0] * N
    for n in range(N):
        for d in range(DD):
            base = d if d < D else d - D
            if roster[n][d] == 1:
                pref += par["prefscale"] * prefD[n, base]
            elif roster[n][d] == 2:
                pref += par["prefscale"] * prefN[n, base]
                nights[n] += 1
    dev = sum(abs(nights[n] - tgt) for n in range(N))
    return [pref, dev], pref + par["pf"] * dev


def hard_ok(roster, par):
    DD, demDt, demNt, _ = setup(par)
    if len(roster[0]) != DD:
        return False
    for d in range(DD):
        for s, dem in [(1, demDt[d]), (2, demNt[d])]:
            got = [n for n in range(N) if roster[n][d] == s]
            if len(got) != dem:
                return False
            if sum(senior[n] for n in got) \
                    < par["senior_req"]:
                return False
    for n in range(N):
        days = [d for d in range(DD) if roster[n][d] > 0]
        nights = [d for d in range(DD) if roster[n][d] == 2]
        if any(roster[n][d] not in (0, 1, 2)
               for d in range(DD)):
            return False
        if any(not allowed(par, n, d) for d in days):
            return False
        if not (par["mins"] <= len(days) <= par["maxs"]):
            return False
        if not (minn <= len(nights) <= maxn):
            return False
        if par["rest"] and any(
                roster[n][d] == 2 and roster[n][d + 1] == 1
                for d in range(DD - 1)):
            return False
        mc = par["maxcons"]
        for d0 in range(DD - mc):
            if sum(1 for d in days
                   if d0 <= d <= d0 + mc) > mc:
                return False
    return True


def solve_exact(par, integer=True, fix_pref=None,
                fix_dev=None, cost_cap=None):
    """Exact rostering model, sparse, independent."""
    DD, demDt, demNt, tgt = setup(par)
    pairs = [(n, d, s) for n in range(N) for d in range(DD)
             for s in (1, 2) if allowed(par, n, d)]
    xi = {q: j for j, q in enumerate(pairs)}
    nx = len(pairs)
    nvar = nx + N
    f = np.zeros(nvar)
    for (n, d, s), j in xi.items():
        base = d if d < D else d - D
        f[j] = par["prefscale"] * (
            prefD[n, base] if s == 1 else prefN[n, base])
    f[nx:] = par["pf"]
    rows, lo, hi = [], [], []

    def row(terms, a, b):
        rows.append(terms)
        lo.append(a)
        hi.append(b)

    for d in range(DD):
        for s, dem in [(1, demDt[d]), (2, demNt[d])]:
            row([(xi[q], 1) for q in pairs
                 if q[1] == d and q[2] == s], dem, dem)
            if par["senior_req"] > 0:
                row([(xi[q], 1) for q in pairs
                     if q[1] == d and q[2] == s
                     and senior[q[0]]],
                    par["senior_req"], np.inf)
    for n in range(N):
        for d in range(DD):
            row([(xi[q], 1) for q in pairs
                 if q[0] == n and q[1] == d], -np.inf, 1)
        if par["rest"]:
            for d in range(DD - 1):
                t = [(xi[q], 1) for q in
                     [(n, d, 2), (n, d + 1, 1)] if q in xi]
                if t:
                    row(t, -np.inf, 1)
        mc = par["maxcons"]
        for d0 in range(DD - mc):
            row([(xi[q], 1) for q in pairs
                 if q[0] == n and d0 <= q[1] <= d0 + mc],
                -np.inf, mc)
        row([(xi[q], 1) for q in pairs if q[0] == n],
            par["mins"], par["maxs"])
        row([(xi[q], 1) for q in pairs
             if q[0] == n and q[2] == 2], minn, maxn)
        row([(xi[q], 1) for q in pairs
             if q[0] == n and q[2] == 2] + [(nx + n, -1)],
            -np.inf, tgt)
        row([(xi[q], -1) for q in pairs
             if q[0] == n and q[2] == 2] + [(nx + n, -1)],
            -np.inf, -tgt)
        fl, ce = math.floor(tgt), math.ceil(tgt)
        if ce > fl:
            slope = ((ce - tgt) - (tgt - fl)) / (ce - fl)
            inter = (tgt - fl) - slope * fl
            row([(xi[q], slope) for q in pairs
                 if q[0] == n and q[2] == 2]
                + [(nx + n, -1)], -np.inf, -inter)
    if fix_pref is not None:
        row([(j, f[j]) for j in range(nx)],
            fix_pref, fix_pref)
        row([(nx + n, 1) for n in range(N)],
            fix_dev, fix_dev)
        row([(j, f[j]) for j in range(nvar)],
            -np.inf, cost_cap)
    A = lil_matrix((len(rows), nvar))
    for ri, terms in enumerate(rows):
        for ci, v in terms:
            A[ri, ci] += v
    ub = np.ones(nvar)
    ub[nx:] = 10
    integrality = np.zeros(nvar)
    if integer:
        integrality[:nx] = 1
    res = milp(f, integrality=integrality,
               bounds=Bounds(np.zeros(nvar), ub),
               constraints=LinearConstraint(A.tocsr(), lo, hi))
    if not res.success:
        return -2, -1, [-1, -1], None
    if not integer:
        return 1, res.fun, [0, 0], None
    roster = [[0] * DD for _ in range(N)]
    for (n, d, s), j in xi.items():
        if res.x[j] > 0.5:
            roster[n][d] = s
    comp, cost = cost_comp(roster, par)
    return 1, cost, comp, roster


def greedy(mode):
    par = PAR0
    DD, demDt, demNt, tgt = setup(par)
    slots = ([(d, 2, 1) for d in range(DD)]
             + [(d, 2, 0) for d in range(DD)
                for _ in range(int(demNt[d]) - 1)]
             + [(d, 1, 1) for d in range(DD)]
             + [(d, 1, 0) for d in range(DD)
                for _ in range(int(demDt[d]) - 1)])
    roster = [[0] * DD for _ in range(N)]
    tot = [0] * N
    nights = [0] * N
    evals = 0

    def feasible(n, d, s):
        if not allowed(par, n, d) or roster[n][d] != 0:
            return False
        if s == 1 and d > 0 and roster[n][d - 1] == 2:
            return False
        if s == 2 and d < DD - 1 and roster[n][d + 1] == 1:
            return False
        if tot[n] >= par["maxs"]:
            return False
        if s == 2 and nights[n] >= maxn:
            return False
        mc = par["maxcons"]
        days = {dd for dd in range(DD)
                if roster[n][dd] > 0} | {d}
        for d0 in range(max(0, d - mc),
                        min(d, DD - mc - 1) + 1):
            if sum(1 for dd in days
                   if d0 <= dd <= d0 + mc) > mc:
                return False
        return True

    for d, s, senior_only in slots:
        best = None
        for n in range(N):
            if senior_only and not senior[n]:
                continue
            evals += 1
            if not feasible(n, d, s):
                continue
            pref = prefD[n, d] if s == 1 else prefN[n, d]
            if mode == 1:
                score = pref
                if tot[n] < par["mins"]:
                    score -= 4
                if s == 2 and nights[n] < minn:
                    score -= 4
            elif mode == 2:
                score = pref + 2 * tot[n] \
                    + (3 * nights[n] if s == 2 else 0)
            else:
                marg = pf * (abs(nights[n] + 1 - tgt)
                             - abs(nights[n] - tgt)) \
                    if s == 2 else 0
                score = pref + tot[n] + marg
            rem = sum(1 for dd in range(DD)
                      if dd != d and roster[n][dd] == 0
                      and allowed(par, n, dd))
            if par["mins"] - tot[n] > rem:
                score -= 100
            if s == 2 and minn - nights[n] > rem:
                score -= 100
            key = (score, n)
            if best is None or key < best[0]:
                best = (key, n)
        if best is None:
            return 0, roster, evals
        n = best[1]
        roster[n][d] = s
        tot[n] += 1
        if s == 2:
            nights[n] += 1
    return (1 if hard_ok(roster, par) else 0), roster, evals


def local_search(roster):
    roster = [row[:] for row in roster]
    _, cur = cost_comp(roster, PAR0)
    moves = evals = 0
    while True:
        best = (cur, None)
        for d in range(D):
            for n1 in range(N):
                for n2 in range(n1 + 1, N):
                    if roster[n1][d] == roster[n2][d]:
                        continue
                    evals += 1
                    roster[n1][d], roster[n2][d] = \
                        roster[n2][d], roster[n1][d]
                    if hard_ok(roster, PAR0):
                        _, val = cost_comp(roster, PAR0)
                        if val < best[0]:
                            best = (val, (d, n1, n2))
                    roster[n1][d], roster[n2][d] = \
                        roster[n2][d], roster[n1][d]
        if best[1] is None:
            return roster, moves, evals
        d, n1, n2 = best[1]
        roster[n1][d], roster[n2][d] = \
            roster[n2][d], roster[n1][d]
        cur = best[0]
        moves += 1


def main():
    if len(sys.argv) > 1:
        text = open(sys.argv[1]).read()
    else:
        text = subprocess.run(
            [sys.executable, os.path.join(ROOT, "mr.py"),
             os.path.join(HERE, "nurseroster.m")],
            capture_output=True, text=True,
            timeout=3600).stdout
    v = [float(x) for x in text.split()]
    pos = 0

    def take(n):
        nonlocal pos
        out = v[pos:pos + n]
        pos += n
        return out

    def cmp_block(name, want):
        got = take(len(want))
        for i, (g, wn) in enumerate(zip(got, want)):
            chk(f"{name}[{i}]", g, wn)

    def take_roster():
        vals = take(N * D)
        return [[int(vals[n * D + d]) for d in range(D)]
                for n in range(N)]

    allowedn = sum(2 for n in range(N) for d in range(D)
                   if allowed(PAR0, n, d))
    tgt = sum(demN) / N
    cmp_block("header",
              [N, D, sum(senior), sum(demD), sum(demN),
               sum(demD) + sum(demN), allowedn, pf, tgt,
               mins, maxs, minn, maxn, maxcons])
    cmp_block("senior", senior)
    cmp_block("demD", demD)
    cmp_block("demN", demN)
    cmp_block("prefD", prefD.ravel().tolist())
    cmp_block("prefN", prefN.ravel().tolist())
    cmp_block("unavail", unavail.ravel().tolist())
    cmp_block("derived head",
              [prefD.sum(), prefN.sum()])
    cmp_block("unavail per nurse",
              unavail.sum(axis=1).tolist())
    cmp_block("unavail per day",
              unavail.sum(axis=0).tolist())
    cmp_block("derived tail",
              [demD[5] + demD[6], demN[5] + demN[6],
               prefD.sum() / (N * D),
               prefN.sum() / (N * D)])

    _, lpbound, _, _ = solve_exact(PAR0, integer=False)
    flag, optcost, optcomp, _ = solve_exact(PAR0)
    cmp_block("bounds", [lpbound, optcost - lpbound,
                         100 * (optcost - lpbound) / optcost])
    cmp_block("optimum", [flag, optcost, optcomp[0],
                          optcomp[1], pf * optcomp[1]])
    optroster = take_roster()
    chk("optimum hard feasible",
        hard_ok(optroster, PAR0), 1)
    comp, cost = cost_comp(optroster, PAR0)
    chk("optimum printed cost", cost, optcost)
    chk("optimum printed pref", comp[0], optcomp[0])
    chk("optimum printed dev", comp[1], optcomp[1])
    tot = [sum(1 for d in range(D) if optroster[n][d] > 0)
           for n in range(N)]
    nights = [sum(1 for d in range(D)
                  if optroster[n][d] == 2) for n in range(N)]
    daysh = [sum(1 for d in range(D)
                 if optroster[n][d] == 1) for n in range(N)]
    wknd = [sum(1 for d in (5, 6) if optroster[n][d] > 0)
            for n in range(N)]
    cmp_block("opt tot", tot)
    cmp_block("opt nights", nights)
    cmp_block("opt day shifts", daysh)
    cmp_block("opt weekend", wknd)
    cmp_block("opt covD",
              [sum(1 for n in range(N)
                   if optroster[n][d] == 1)
               for d in range(D)])
    cmp_block("opt covN",
              [sum(1 for n in range(N)
                   if optroster[n][d] == 2)
               for d in range(D)])
    cmp_block("opt senD",
              [sum(senior[n] for n in range(N)
                   if optroster[n][d] == 1)
               for d in range(D)])
    cmp_block("opt senN",
              [sum(senior[n] for n in range(N)
                   if optroster[n][d] == 2)
               for d in range(D)])
    cmp_block("opt summary",
              [min(tot), max(tot), min(nights), max(nights),
               sum(1 for t in tot if t == mins),
               sum(1 for t in tot if t == maxs)])

    heur = []
    starts = {}
    for mode in (1, 2, 3):
        gf, ga, ge = greedy(mode)
        heur.append((gf, ga, 0, ge))
        starts[mode] = ga
    for mode in (2, 3):
        la, lm, le = local_search(starts[mode])
        heur.append((1, la, lm, le))
    for h, (hf, ha, hm, he) in enumerate(heur):
        hcomp, hcost = cost_comp(ha, PAR0)
        cmp_block(f"H{h + 1} head",
                  [hf, hcost, hcomp[0], hcomp[1],
                   hcost - optcost,
                   100 * (hcost - optcost) / optcost,
                   hm, he])
        cmp_block(f"H{h + 1} roster",
                  [ha[n][d] for n in range(N)
                   for d in range(D)])
        chk(f"H{h + 1} hard feasible",
            hard_ok(ha, PAR0), 1)

    scen_pars = [
        dict(PAR0, pf=2 * pf),
        dict(PAR0, pf=0.0),
        dict(PAR0, demd_wd=1),
        dict(PAR0, demd_we=-1),
        dict(PAR0, maxcons=2),
        dict(PAR0, demn_we=1),
        dict(PAR0, rest=0),
        dict(PAR0, senior_req=0),
        dict(PAR0, unavail_on=0),
        dict(PAR0, senior_req=2),
        dict(PAR0, mins=3),
        dict(PAR0, prefscale=2.0),
        dict(PAR0, extraday=1),
    ]
    for scen, par in enumerate(scen_pars, start=1):
        sflag, scost, scomp, _ = solve_exact(par)
        got = take(5)
        chk(f"scen{scen} index", got[0], scen)
        chk(f"scen{scen} flag", got[1], sflag)
        chk(f"scen{scen} cost", got[2], scost)
        if sflag == 1:
            chk(f"scen{scen} cost = pref + pf*dev",
                got[3] + par["pf"] * got[4], scost)
            aflag, _, _, _ = solve_exact(
                par, fix_pref=got[3], fix_dev=got[4],
                cost_cap=scost + 1e-6)
            chk(f"scen{scen} printed split attainable "
                f"at the optimum", aflag, 1)
        else:
            chk(f"scen{scen} pref -1", got[3], -1)
            chk(f"scen{scen} dev -1", got[4], -1)

    chk("all printed values consumed", pos, len(v))
    if fails:
        print("FAIL", len(fails), "of", checks)
        for f_ in fails[:30]:
            print(" ", f_)
        return 1
    print(f"PASS {checks}/{checks}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
