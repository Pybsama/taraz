#!/usr/bin/env python3
"""Independent witness for orblock.m (step 612).

Recomputes everything from the instance constants parsed out
of orblock.m: derived counts, LP bound and exact optimum
(scipy.optimize.milp / HiGHS, presolve on, sparse model
written here), the reduced instance by exhaustive depth-first
enumeration of every allowed assignment (pruned only by a
lower bound: waiting so far plus current overtime, both of
which can only grow) as well as by MILP, the five heuristics
reimplemented from the specification in the sample header
(including evaluation counts and assignments), and the
thirteen sensitivity scenarios re-solved exactly.  Printed
assignments are also checked directly for hard feasibility
(specialty designation, ready/due window, surgeon
availability, block hard cap, surgeon daily cap) and for
their waiting/overtime components.  The sample output comes
from running mr.py on orblock.m, or from a file path given
as argv[1] (a captured run of the same command).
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
SRC = open(os.path.join(HERE, "orblock.m")).read()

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


N, D, B, S, G = 28, 4, 4, 3, 6
K = D * B
surg = [int(x) - 1 for x in parse_vec("surg")]
spec = [int(x) for x in parse_vec("spec")]
dur = parse_vec("dur")
ready = [int(x) - 1 for x in parse_vec("ready")]
due = [int(x) - 1 for x in parse_vec("due")]
w = parse_vec("w")
avail = parse_mat("avail", G, D)
bspec = parse_mat("bspec", D, B)
bcap = parse_vec("bcap")
turn = parse_scalar("turn")
cw = parse_scalar("cw")
co = parse_scalar("co")
otmax = parse_scalar("otmax")
scap = parse_scalar("scap")
red = [int(x) - 1 for x in parse_vec("red")]
reddays = int(parse_scalar("reddays"))

# Parameter dict mirrors the sample's par vector:
# co, cw, capadd, otmax, turn, openclosed, relaxavail,
# extraday, ready0, absentg, absentd, daylimit
PAR0 = dict(co=co, cw=cw, capadd=0, otmax=otmax, turn=turn,
            openclosed=0, relaxavail=0, extraday=0, ready0=0,
            absentg=-1, absentd=-1, daylimit=0)


def dtot(par):
    return par["daylimit"] if par["daylimit"] else \
        D + par["extraday"]


def allowed(i, k, par):
    d, b = k // B, k % B
    bs = bspec[d if d < D else 0, b]
    if bs not in (0, spec[i]):
        return False
    if par["openclosed"] and bs == 0:
        return False
    rdy = 0 if par["ready0"] else ready[i]
    du = due[i] + (1 if par["extraday"] else 0)
    if d < rdy or d > du:
        return False
    if not par["relaxavail"] and d < D:
        if avail[surg[i], d] == 0:
            return False
        if par["absentg"] == surg[i] and \
                par["absentd"] == d:
            return False
    return True


def cost_comp(assign, par, subset=None):
    """assign: dict surgery -> block (0-based)."""
    loads = [0.0] * (dtot(par) * B)
    wait = 0.0
    for i, k in assign.items():
        if subset is not None and i not in subset:
            continue
        loads[k] += dur[i] + par["turn"]
        rdy = 0 if par["ready0"] else ready[i]
        wait += par["cw"] * w[i] * (k // B - rdy)
    ot = sum(max(0.0, loads[k] - bcap[k % B] - par["capadd"])
             for k in range(len(loads)))
    return [wait, ot], wait + par["co"] * ot


def hard_ok(assign, par, subset):
    if set(assign) != set(subset):
        return False
    loads = [0.0] * (dtot(par) * B)
    sd = {}
    for i, k in assign.items():
        if not allowed(i, k, par):
            return False
        eff = dur[i] + par["turn"]
        loads[k] += eff
        key = (surg[i], k // B)
        sd[key] = sd.get(key, 0.0) + eff
    if any(loads[k] > bcap[k % B] + par["capadd"]
           + par["otmax"] + 1e-9 for k in range(len(loads))):
        return False
    return all(v <= scap + 1e-9 for v in sd.values())


def solve_exact(par, subset, integer=True, fix_wait=None,
                cost_cap=None):
    """Exact block-assignment model, sparse, independent."""
    KK = dtot(par) * B
    pairs = [(i, k) for i in subset for k in range(KK)
             if allowed(i, k, par)]
    xi = {p: j for j, p in enumerate(pairs)}
    nx = len(pairs)
    nvar = nx + KK
    f = np.zeros(nvar)
    for (i, k), j in xi.items():
        rdy = 0 if par["ready0"] else ready[i]
        f[j] = par["cw"] * w[i] * (k // B - rdy)
    f[nx:] = par["co"]
    rows, lo, hi = [], [], []

    def row(terms, a, b):
        rows.append(terms)
        lo.append(a)
        hi.append(b)

    for i in subset:
        row([(xi[p], 1) for p in pairs if p[0] == i], 1, 1)
    for k in range(KK):
        row([(xi[p], dur[p[0]] + par["turn"])
             for p in pairs if p[1] == k] +
            [(nx + k, -1)], -np.inf,
            bcap[k % B] + par["capadd"])
    for g in range(G):
        for d in range(dtot(par)):
            row([(xi[p], dur[p[0]] + par["turn"])
                 for p in pairs
                 if surg[p[0]] == g and p[1] // B == d],
                -np.inf, scap)
    if fix_wait is not None:
        # Attainability check for a printed component split:
        # some optimal assignment must realise exactly this
        # waiting cost (the split need not be unique -- at
        # co = 1, waiting 1230 + overtime 165 and waiting
        # 1200 + overtime 195 both cost 1395).
        row([(j, f[j]) for j in range(nx)],
            fix_wait, fix_wait)
        row([(j, f[j]) for j in range(nvar)],
            -np.inf, cost_cap)
    A = lil_matrix((len(rows), nvar))
    for ri, terms in enumerate(rows):
        for ci, v in terms:
            A[ri, ci] += v
    ub = np.ones(nvar)
    ub[nx:] = par["otmax"]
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
    assign = {i: k for (i, k), j in xi.items()
              if res.x[j] > 0.5}
    comp, cost = cost_comp(assign, par, set(subset))
    return 1, cost, comp, assign


def brute_reduced(par, subset):
    """Exhaustive DFS over allowed assignments of the
    reduced instance; prunes only when waiting so far plus
    current overtime already reaches the incumbent (both
    terms are monotone as more surgeries are placed)."""
    KK = dtot(par) * B
    opts = [[k for k in range(KK) if allowed(i, k, par)]
            for i in subset]
    loads = [0.0] * KK
    sd = {}
    best = [math.inf]
    nodes = [0]

    def dfs(t, wait):
        nodes[0] += 1
        ot = sum(max(0.0, loads[k] - bcap[k % B])
                 for k in range(KK))
        if wait + par["co"] * ot >= best[0]:
            return
        if t == len(subset):
            best[0] = wait + par["co"] * ot
            return
        i = subset[t]
        eff = dur[i] + par["turn"]
        for k in opts[t]:
            if loads[k] + eff > bcap[k % B] + par["otmax"]:
                continue
            key = (surg[i], k // B)
            if sd.get(key, 0.0) + eff > scap:
                continue
            loads[k] += eff
            sd[key] = sd.get(key, 0.0) + eff
            dfs(t + 1, wait + par["cw"] * w[i]
                * (k // B - ready[i]))
            loads[k] -= eff
            sd[key] -= eff

    dfs(0, 0.0)
    return best[0], nodes[0]


def greedy(mode):
    if mode == 1:
        order = sorted(range(N),
                       key=lambda i: (ready[i], due[i], i))
    elif mode == 2:
        order = sorted(range(N),
                       key=lambda i: (due[i], -w[i], i))
    else:
        order = sorted(range(N), key=lambda i: (-dur[i], i))
    assign = {}
    loads = [0.0] * K
    sd = {}
    evals = 0
    for i in order:
        eff = dur[i] + turn
        best = None
        for k in range(K):
            if not allowed(i, k, PAR0):
                continue
            evals += 1
            if loads[k] + eff > bcap[k % B] + otmax:
                continue
            if sd.get((surg[i], k // B), 0.0) + eff > scap:
                continue
            if mode == 1:
                val = (0, k // B, k)
            else:
                ota = max(0.0, loads[k] + eff - bcap[k % B])
                otb = max(0.0, loads[k] - bcap[k % B])
                val = (cw * w[i] * (k // B - ready[i])
                       + co * (ota - otb), k // B, k)
            if best is None or val < best[0]:
                best = (val, k)
        if best is None:
            return 0, assign, evals
        k = best[1]
        assign[i] = k
        loads[k] += eff
        key = (surg[i], k // B)
        sd[key] = sd.get(key, 0.0) + eff
    return 1, assign, evals


def local_search(assign):
    assign = dict(assign)
    _, cur = cost_comp(assign, PAR0)
    moves = evals = 0
    while True:
        loads = [0.0] * K
        sd = {}
        for i, k in assign.items():
            loads[k] += dur[i] + turn
            key = (surg[i], k // B)
            sd[key] = sd.get(key, 0.0) + dur[i] + turn
        best = (cur, None)
        for i in range(N):
            old = assign[i]
            eff = dur[i] + turn
            for k in range(K):
                if k == old or not allowed(i, k, PAR0):
                    continue
                evals += 1
                if loads[k] + eff > bcap[k % B] + otmax:
                    continue
                sdl = sd.get((surg[i], k // B), 0.0)
                if k // B == old // B:
                    sdl -= eff
                if sdl + eff > scap:
                    continue
                trial = dict(assign)
                trial[i] = k
                _, val = cost_comp(trial, PAR0)
                if val < best[0]:
                    best = (val, (i, k))
        if best[1] is None:
            return assign, moves, evals
        i, k = best[1]
        assign[i] = k
        cur = best[0]
        moves += 1


def main():
    if len(sys.argv) > 1:
        text = open(sys.argv[1]).read()
    else:
        text = subprocess.run(
            [sys.executable, os.path.join(ROOT, "mr.py"),
             os.path.join(HERE, "orblock.m")],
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

    eff = [dur[i] + turn for i in range(N)]
    blockcap = [bcap[b] for d in range(D) for b in range(B)]
    allowedn = [sum(1 for k in range(K)
                    if allowed(i, k, PAR0)) for i in range(N)]
    cmp_block("header", [N, D, B, K, S, G, sum(eff),
                         sum(blockcap), sum(allowedn)])
    cmp_block("surg", [g + 1 for g in surg])
    cmp_block("spec", spec)
    cmp_block("dur", dur)
    cmp_block("ready", [r + 1 for r in ready])
    cmp_block("due", [r + 1 for r in due])
    cmp_block("w", w)
    cmp_block("avail", avail.ravel().tolist())
    cmp_block("bspec", bspec.ravel().tolist())
    cmp_block("bcap", bcap)
    cmp_block("params", [turn, cw, co, otmax, scap])
    cmp_block("spec counts",
              [sum(1 for i in range(N) if spec[i] == s)
               for s in range(1, S + 1)])
    cmp_block("spec minutes",
              [sum(eff[i] for i in range(N) if spec[i] == s)
               for s in range(1, S + 1)])
    cmp_block("surg counts",
              [sum(1 for i in range(N) if surg[i] == g)
               for g in range(G)])
    cmp_block("surg minutes",
              [sum(eff[i] for i in range(N) if surg[i] == g)
               for g in range(G)])
    cmp_block("allowedn", allowedn)
    cmp_block("blockcap", blockcap)
    cmp_block("designated cap",
              [sum(bcap[b] for d in range(D) for b in range(B)
                   if bspec[d, b] == s)
               for s in range(1, S + 1)])
    cmp_block("open cap",
              [sum(bcap[b] for d in range(D) for b in range(B)
                   if bspec[d, b] == 0)])

    _, lpbound, _, _ = solve_exact(PAR0, list(range(N)),
                                   integer=False)
    flag, optcost, optcomp, _ = solve_exact(PAR0,
                                            list(range(N)))
    cmp_block("bounds", [lpbound, optcost - lpbound,
                         100 * (optcost - lpbound) / optcost])
    cmp_block("optimum", [flag, optcost, optcomp[0],
                          optcomp[1], co * optcomp[1]])
    optassign = {i: int(x) - 1
                 for i, x in enumerate(take(N))}
    chk("optimum hard feasible",
        hard_ok(optassign, PAR0, list(range(N))), 1)
    comp, cost = cost_comp(optassign, PAR0)
    chk("optimum printed cost", cost, optcost)
    chk("optimum printed wait", comp[0], optcomp[0])
    chk("optimum printed overtime", comp[1], optcomp[1])
    loads = [0.0] * K
    cases = [0] * K
    sdload = [[0.0] * D for _ in range(G)]
    wwait = 0
    for i, k in optassign.items():
        loads[k] += eff[i]
        cases[k] += 1
        sdload[surg[i]][k // B] += eff[i]
        wwait += w[i] * (k // B - ready[i])
    cmp_block("opt loads", loads)
    otper = [max(0.0, loads[k] - blockcap[k])
             for k in range(K)]
    cmp_block("opt overtime per block", otper)
    cmp_block("opt cases", cases)
    cmp_block("opt surgeon-day loads",
              [sdload[g][d] for g in range(G)
               for d in range(D)])
    cmp_block("opt summary",
              [wwait, max(otper),
               sum(1 for c in cases if c > 0),
               sum(max(0.0, blockcap[k] - loads[k])
                   for k in range(K))])

    parred = dict(PAR0, daylimit=reddays)
    rflag, rcost, rcomp, _ = solve_exact(parred, red)
    brutecost, nodes = brute_reduced(parred, red)
    chk("reduced brute force = MILP", brutecost, rcost)
    cmp_block("reduced head", [len(red), reddays]
              + [i + 1 for i in red]
              + [rflag, rcost, rcomp[0], rcomp[1]])
    rassign = {red[t]: int(x) - 1
               for t, x in enumerate(take(len(red)))}
    chk("reduced hard feasible",
        hard_ok(rassign, parred, red), 1)
    comp, cost = cost_comp(rassign, parred, set(red))
    chk("reduced printed cost", cost, rcost)
    chk("reduced printed wait", comp[0], rcomp[0])
    chk("reduced printed overtime", comp[1], rcomp[1])

    heur = []
    f1, a1, e1 = greedy(1)
    heur.append((f1, a1, 0, e1))
    f2, a2, e2 = greedy(2)
    heur.append((f2, a2, 0, e2))
    f3, a3, e3 = greedy(3)
    heur.append((f3, a3, 0, e3))
    a4, m4, e4 = local_search(a2)
    heur.append((1, a4, m4, e4))
    a5, m5, e5 = local_search(a3)
    heur.append((1, a5, m5, e5))
    for h, (hf, ha, hm, he) in enumerate(heur):
        hcomp, hcost = cost_comp(ha, PAR0)
        cmp_block(f"H{h + 1} head",
                  [hf, hcost, hcomp[0], hcomp[1],
                   hcost - optcost,
                   100 * (hcost - optcost) / optcost,
                   hm, he])
        cmp_block(f"H{h + 1} assignment",
                  [ha[i] + 1 for i in range(N)])
        chk(f"H{h + 1} hard feasible",
            hard_ok(ha, PAR0, list(range(N))), 1)

    scen_pars = [
        dict(PAR0, co=2 * co),
        dict(PAR0, co=co / 2),
        dict(PAR0, cw=2 * cw),
        dict(PAR0, capadd=-60),
        dict(PAR0, capadd=60),
        dict(PAR0, openclosed=1),
        dict(PAR0, relaxavail=1),
        dict(PAR0, turn=turn + 10),
        dict(PAR0, otmax=0),
        dict(PAR0, otmax=60),
        dict(PAR0, extraday=1),
        dict(PAR0, ready0=1),
        dict(PAR0, absentg=0, absentd=2),
    ]
    for scen, par in enumerate(scen_pars, start=1):
        sflag, scost, scomp, _ = solve_exact(
            par, list(range(N)))
        got = take(5)
        chk(f"scen{scen} index", got[0], scen)
        chk(f"scen{scen} flag", got[1], sflag)
        chk(f"scen{scen} cost", got[2], scost)
        if sflag == 1:
            chk(f"scen{scen} cost = wait + co*overtime",
                got[3] + par["co"] * got[4], scost)
            aflag, _, _, _ = solve_exact(
                par, list(range(N)), fix_wait=got[3],
                cost_cap=scost + 1e-6)
            chk(f"scen{scen} printed split attainable "
                f"at the optimum", aflag, 1)
        else:
            chk(f"scen{scen} wait -1", got[3], -1)
            chk(f"scen{scen} overtime -1", got[4], -1)

    chk("all printed values consumed", pos, len(v))
    if fails:
        print("FAIL", len(fails), "of", checks)
        for f_ in fails[:30]:
            print(" ", f_)
        return 1
    print(f"PASS {checks}/{checks} "
          f"(reduced brute-force nodes {nodes})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
