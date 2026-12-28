#!/usr/bin/env python3
"""Independent witness for coursett.m (step 608).

Recomputes everything from the instance constants parsed out
of coursett.m: derived counts, LP bound and exact optimum
(scipy.optimize.milp / HiGHS, presolve on, sparse model
written here), the five heuristics reimplemented from the
specification in the sample header (including evaluation
counts), and the thirteen sensitivity scenarios re-solved
exactly.  Printed timetables are also checked directly for
hard feasibility and soft cost.  The sample output comes
from running mr.py on coursett.m, or from a file path given
as argv[1] (a captured run of the same command).
"""
import math
import os
import re
import subprocess
import sys

import numpy as np
from scipy.optimize import LinearConstraint, Bounds, milp, linprog
from scipy.sparse import lil_matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "coursett.m")).read()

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


C, D, P, R, Q = 14, 5, 4, 3, 4
T = D * P
L = [int(x) for x in parse_vec("L")]
stu = parse_vec("stu")
teach = [int(x) for x in parse_vec("teach")]
mind = [int(x) for x in parse_vec("mind")]
caps = parse_vec("caps")
curr = parse_mat("curr", C, Q)
unav = parse_mat("unav", C, T)
w = parse_vec("w")
maxL = max(L)

conf = np.zeros((C, C), dtype=int)
for i in range(C):
    for j in range(C):
        if i != j and (np.any((curr[i] == 1) & (curr[j] == 1))
                       or teach[i] == teach[j]):
            conf[i, j] = 1
deg = conf.sum(axis=1)


def cost_comp(slotM, roomM, Lx, mindx, Dx, Px, wx):
    extra = short = 0
    for c in range(C):
        rooms = {roomM[c][k] for k in range(maxL)
                 if slotM[c][k] > 0}
        days = {(slotM[c][k] - 1) // Px
                for k in range(maxL) if slotM[c][k] > 0}
        if rooms:
            extra += len(rooms) - 1
        short += max(0, mindx[c] - len(days))
    iso = 0
    for q in range(Q):
        occ = [0] * (Dx * Px)
        for c in range(C):
            if curr[c, q] == 1:
                for k in range(maxL):
                    if slotM[c][k] > 0:
                        occ[slotM[c][k] - 1] += 1
        for d in range(Dx):
            for p in range(Px):
                t = d * Px + p
                if occ[t] > 0:
                    nb = (occ[t - 1] if p > 0 else 0) + \
                         (occ[t + 1] if p < Px - 1 else 0)
                    if nb == 0:
                        iso += occ[t]
    comp = [extra, short, iso]
    return comp, wx[0] * extra + wx[1] * short + wx[2] * iso


def hard_ok(slotM, roomM, Lx, unavx, Dx, Px, capsx):
    Tx = Dx * Px
    for c in range(C):
        slots = [slotM[c][k] for k in range(maxL)
                 if slotM[c][k] > 0]
        if len(slots) != Lx[c] or len(set(slots)) != len(slots):
            return False
        for k in range(maxL):
            t, r = slotM[c][k], roomM[c][k]
            if t > 0 and (t > Tx or capsx[r - 1] < stu[c]
                          or unavx[c, t - 1] == 1):
                return False
    for c in range(C):
        for cc in range(C):
            if c != cc and conf[c, cc]:
                sc = {slotM[c][k] for k in range(maxL)
                      if slotM[c][k] > 0}
                scc = {slotM[cc][k] for k in range(maxL)
                       if slotM[cc][k] > 0}
                if sc & scc:
                    return False
    seen = set()
    for c in range(C):
        for k in range(maxL):
            if slotM[c][k] > 0:
                key = (slotM[c][k], roomM[c][k])
                if key in seen:
                    return False
                seen.add(key)
    return True


def solve_exact(Lx, mindx, unavx, Dx, Px, capsx, wx,
                integer=True):
    """Exact CB-CTT model, sparse, written independently."""
    Tx, Rx = Dx * Px, len(capsx)
    triples = [(c, t, r) for c in range(C) for t in range(Tx)
               for r in range(Rx)
               if capsx[r] >= stu[c] and unavx[c, t] == 0]
    xi = {tr: i for i, tr in enumerate(triples)}
    nx = len(triples)
    ny, nz, ns, niso = C * Rx, C * Dx, C, Q * Tx
    N = nx + ny + nz + ns + niso
    y0, z0, s0, i0 = nx, nx + ny, nx + ny + nz, \
        nx + ny + nz + ns
    f = np.zeros(N)
    f[y0:y0 + ny] = wx[0]
    f[s0:s0 + ns] = wx[1]
    f[i0:] = wx[2]
    rows, lo, hi = [], [], []

    def row(terms, a, b):
        rows.append(terms)
        lo.append(a)
        hi.append(b)

    for c in range(C):  # all lectures
        row([(xi[tr], 1) for tr in triples if tr[0] == c],
            Lx[c], Lx[c])
    for c in range(C):  # one per course-slot
        for t in range(Tx):
            row([(xi[(c, t, r)], 1) for r in range(Rx)
                 if (c, t, r) in xi], -np.inf, 1)
    for (c, t, r), i in xi.items():  # y >= x
        row([(i, 1), (y0 + c * Rx + r, -1)], -np.inf, 0)
    for c in range(C):  # z day indicators
        for d in range(Dx):
            day = [(c, d * Px + p, r) for p in range(Px)
                   for r in range(Rx)]
            day = [xi[tr] for tr in day if tr in xi]
            for p in range(Px):
                slot = [xi[(c, d * Px + p, r)]
                        for r in range(Rx)
                        if (c, d * Px + p, r) in xi]
                row([(i, 1) for i in slot] +
                    [(z0 + c * Dx + d, -1)], -np.inf, 0)
            row([(z0 + c * Dx + d, 1)] +
                [(i, -1) for i in day], -np.inf, 0)
    for c in range(C):  # shortfall, one room at least
        row([(s0 + c, -1)] +
            [(z0 + c * Dx + d, -1) for d in range(Dx)],
            -np.inf, -mindx[c])
        row([(y0 + c * Rx + r, -1) for r in range(Rx)],
            -np.inf, -1)
    for q in range(Q):  # curriculum-slot
        for t in range(Tx):
            row([(xi[tr], 1) for tr in triples
                 if tr[1] == t and curr[tr[0], q] == 1],
                -np.inf, 1)
    for g in range(1, max(teach) + 1):  # teacher-slot
        for t in range(Tx):
            row([(xi[tr], 1) for tr in triples
                 if tr[1] == t and teach[tr[0]] == g],
                -np.inf, 1)
    for t in range(Tx):  # room-slot
        for r in range(Rx):
            row([(xi[tr], 1) for tr in triples
                 if tr[1] == t and tr[2] == r], -np.inf, 1)
    for q in range(Q):  # isolated lectures
        for d in range(Dx):
            for p in range(Px):
                t = d * Px + p
                terms = [(i0 + q * Tx + t, -1)]
                for tr, i in xi.items():
                    if curr[tr[0], q] == 1:
                        if tr[1] == t:
                            terms.append((i, 1))
                        if p > 0 and tr[1] == t - 1:
                            terms.append((i, -1))
                        if p < Px - 1 and tr[1] == t + 1:
                            terms.append((i, -1))
                row(terms, -np.inf, 0)
    A = lil_matrix((len(rows), N))
    for ri, terms in enumerate(rows):
        for ci, v in terms:
            A[ri, ci] += v
    ub = np.ones(N)
    ub[s0:s0 + ns] = Dx
    if integer:
        integrality = np.zeros(N)
        integrality[:nx] = 1
        res = milp(f, integrality=integrality,
                   bounds=Bounds(np.zeros(N), ub),
                   constraints=LinearConstraint(
                       A.tocsr(), lo, hi))
        if not res.success:
            return -2, -1, [-1, -1, -1], None, None
        slotM = [[0] * max(Lx) for _ in range(C)]
        roomM = [[0] * max(Lx) for _ in range(C)]
        cnt = [0] * C
        for (c, t, r), i in xi.items():
            if res.x[i] > 0.5:
                slotM[c][cnt[c]] = t + 1
                roomM[c][cnt[c]] = r + 1
                cnt[c] += 1
        comp, cost = cost_comp(slotM, roomM, Lx, mindx,
                               Dx, Px, wx)
        return 1, cost, comp, slotM, roomM
    res = linprog(f, A_ub=A.tocsr(), b_ub=np.array(hi),
                  bounds=[(0, u) for u in ub], method="highs")
    # equality rows were encoded lo==hi; linprog above treats
    # them as <=, so redo properly with milp integrality 0.
    res = milp(f, integrality=np.zeros(N),
               bounds=Bounds(np.zeros(N), ub),
               constraints=LinearConstraint(A.tocsr(), lo, hi))
    if not res.success:
        return -2, -1, [-1, -1, -1], None, None
    return 1, res.fun - wx[0] * C, [0, 0, 0], None, None


def place_ok(slotM, roomM, c, t, r):
    if caps[r - 1] < stu[c] or unav[c, t - 1] == 1:
        return False
    for cc in range(C):
        for k in range(maxL):
            if slotM[cc][k] == t and (
                    roomM[cc][k] == r or cc == c
                    or conf[c, cc]):
                return False
    return True


def greedy(mode, order):
    slotM = [[0] * maxL for _ in range(C)]
    roomM = [[0] * maxL for _ in range(C)]
    placed = [False] * C
    evals = 0
    for step in range(C):
        if mode == 3:
            c, bsat, bL, bdeg = None, -1, -1, -1
            for i in range(C):
                if not placed[i]:
                    seen = {slotM[cc][k] for cc in range(C)
                            if placed[cc] and conf[i, cc]
                            for k in range(maxL)
                            if slotM[cc][k] > 0}
                    sat = len(seen)
                    if sat > bsat or (sat == bsat and (
                            L[i] > bL or (L[i] == bL
                                          and deg[i] > bdeg))):
                        c, bsat, bL, bdeg = i, sat, L[i], deg[i]
        else:
            c = order[step]
        for k in range(L[c]):
            if mode == 1:
                done = False
                for t in range(1, T + 1):
                    for r in range(1, R + 1):
                        if not done:
                            evals += 1
                            if place_ok(slotM, roomM, c, t, r):
                                slotM[c][k], roomM[c][k] = t, r
                                done = True
                if not done:
                    return 0, slotM, roomM, evals
            else:
                best = (math.inf, 0, 0)
                for t in range(1, T + 1):
                    for r in range(1, R + 1):
                        if place_ok(slotM, roomM, c, t, r):
                            evals += 1
                            slotM[c][k], roomM[c][k] = t, r
                            _, val = cost_comp(
                                slotM, roomM, L, mind, D, P, w)
                            slotM[c][k] = roomM[c][k] = 0
                            if val < best[0]:
                                best = (val, t, r)
                if best[1] == 0:
                    return 0, slotM, roomM, evals
                slotM[c][k], roomM[c][k] = best[1], best[2]
        placed[c] = True
    return 1, slotM, roomM, evals


def local_search(slotM, roomM):
    slotM = [row[:] for row in slotM]
    roomM = [row[:] for row in roomM]
    _, cur = cost_comp(slotM, roomM, L, mind, D, P, w)
    moves = evals = 0
    while True:
        best = (cur, None)
        for c in range(C):
            for k in range(L[c]):
                oldt, oldr = slotM[c][k], roomM[c][k]
                slotM[c][k] = roomM[c][k] = 0
                for t in range(1, T + 1):
                    for r in range(1, R + 1):
                        if t != oldt or r != oldr:
                            evals += 1
                            if place_ok(slotM, roomM, c, t, r):
                                slotM[c][k], roomM[c][k] = t, r
                                _, val = cost_comp(
                                    slotM, roomM, L, mind,
                                    D, P, w)
                                slotM[c][k] = roomM[c][k] = 0
                                if val < best[0]:
                                    best = (val, (c, k, t, r))
                slotM[c][k], roomM[c][k] = oldt, oldr
        if best[1] is None:
            return slotM, roomM, moves, evals
        c, k, t, r = best[1]
        slotM[c][k], roomM[c][k] = t, r
        cur = best[0]
        moves += 1


def sorted_tt(slotM, roomM):
    out_s, out_r = [], []
    for c in range(C):
        pairs = sorted((slotM[c][k], roomM[c][k])
                       for k in range(L[c]))
        pairs += [(0, 0)] * (maxL - L[c])
        out_s += [p[0] for p in pairs]
        out_r += [p[1] for p in pairs]
    return out_s, out_r


def remap(unavx, D0, P0, Dx, Px):
    out = np.zeros((C, Dx * Px))
    for c in range(C):
        for d in range(Dx):
            whole = d < D0 and all(
                unavx[c, d * P0 + p] == 1 for p in range(P0))
            for p in range(Px):
                if d < D0 and p < P0:
                    out[c, d * Px + p] = unavx[c, d * P0 + p]
                elif d < D0 and whole:
                    out[c, d * Px + p] = 1
    return out


def main():
    if len(sys.argv) > 1:
        text = open(sys.argv[1]).read()
    else:
        text = subprocess.run(
            [sys.executable, os.path.join(ROOT, "mr.py"),
             os.path.join(HERE, "coursett.m")],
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

    cmp_block("header", [C, D, P, T, R, Q, sum(L),
                         int(deg.sum()) // 2])
    cmp_block("L", L)
    cmp_block("stu", stu)
    cmp_block("teach", teach)
    cmp_block("mind", mind)
    cmp_block("caps", caps)
    cmp_block("curr", curr.ravel().tolist())
    cmp_block("unav", unav.ravel().tolist())
    cmp_block("deg", deg.tolist())
    cmp_block("currsizes", curr.sum(axis=0).tolist())
    cmp_block("currlect",
              [sum(L[c] for c in range(C) if curr[c, q])
               for q in range(Q)])
    cmp_block("teachcounts",
              [teach.count(g) for g in range(1, 10)])
    cmp_block("roomlect",
              [sum(L[c] for c in range(C)
                   if min(r for r in range(R)
                          if caps[r] >= stu[c]) == rr)
               for rr in range(R)])
    allowed = sum(1 for c in range(C) for t in range(T)
                  for r in range(R)
                  if caps[r] >= stu[c] and unav[c, t] == 0)
    cmp_block("allowed", [allowed])

    _, lpbound, _, _, _ = solve_exact(
        L, mind, unav, D, P, caps, w, integer=False)
    shortlb = sum(max(0, mind[c] - sum(
        1 for d in range(D)
        if any(unav[c, d * P + p] == 0 for p in range(P))))
        for c in range(C))
    cmp_block("bounds", [lpbound, shortlb, 5 * shortlb,
                         math.ceil(lpbound - 1e-9)])

    flag, optcost, optcomp, _, _ = solve_exact(
        L, mind, unav, D, P, caps, w)
    cmp_block("optimum", [flag, optcost] + optcomp)
    optslot = [int(x) for x in take(C * maxL)]
    optroom = [int(x) for x in take(C * maxL)]
    slotM = [optslot[c * maxL:(c + 1) * maxL]
             for c in range(C)]
    roomM = [optroom[c * maxL:(c + 1) * maxL]
             for c in range(C)]
    chk("optimum hard feasible",
        hard_ok(slotM, roomM, L, unav, D, P, caps), 1)
    comp, cost = cost_comp(slotM, roomM, L, mind, D, P, w)
    chk("optimum printed cost", cost, optcost)
    for i in range(3):
        chk(f"optimum printed comp[{i}]", comp[i], optcomp[i])

    order2 = sorted(range(C),
                    key=lambda i: (-L[i], -deg[i], i))
    # order_by2 in the sample: decreasing L, ties larger
    # degree, then smaller index (first best kept).
    heur = []
    f1, s1, r1, e1 = greedy(1, list(range(C)))
    heur.append((f1, s1, r1, 0, e1))
    f2, s2, r2, e2 = greedy(2, order2)
    heur.append((f2, s2, r2, 0, e2))
    f3, s3, r3, e3 = greedy(3, list(range(C)))
    heur.append((f3, s3, r3, 0, e3))
    ls4, lr4, m4, e4 = local_search(s2, r2)
    heur.append((1, ls4, lr4, m4, e4))
    ls5, lr5, m5, e5 = local_search(s3, r3)
    heur.append((1, ls5, lr5, m5, e5))
    for h, (hf, hs, hr, hm, he) in enumerate(heur):
        hcomp, hcost = cost_comp(hs, hr, L, mind, D, P, w)
        cmp_block(f"H{h + 1} head",
                  [hf, hcost] + hcomp +
                  [hcost - optcost,
                   100 * (hcost - optcost) / optcost, hm, he])
        ss, sr = sorted_tt(hs, hr)
        cmp_block(f"H{h + 1} slots", ss)
        cmp_block(f"H{h + 1} rooms", sr)
        chk(f"H{h + 1} hard feasible",
            hard_ok(hs, hr, L, unav, D, P, caps), 1)

    for scen in range(1, 14):
        sD, sP, scaps = D, P, caps
        sL, smind, sunav, sw = L, mind, unav, w
        if scen == 1:
            scaps = [30, 80]
        elif scen == 2:
            scaps = [30, 50, 50, 80]
        elif scen == 3:
            sP = 3
            sunav = remap(unav, D, P, sD, sP)
        elif scen == 4:
            sP = 2
            sunav = remap(unav, D, P, sD, sP)
        elif scen == 5:
            sP = 5
            sunav = remap(unav, D, P, sD, sP)
        elif scen == 6:
            sD = 4
            sunav = remap(unav, D, P, sD, sP)
        elif scen == 7:
            sD = 6
            sunav = remap(unav, D, P, sD, sP)
        elif scen == 8:
            sD = 3
            sunav = remap(unav, D, P, sD, sP)
        elif scen == 9:
            sunav = unav.copy()
            for d in range(D):
                sunav[0, d * P:(d + 1) * P] = \
                    0 if d < 3 else 1
        elif scen == 10:
            sunav = unav.copy()
            for d in range(D):
                sunav[0, d * P:(d + 1) * P] = \
                    0 if d < 4 else 1
        elif scen == 11:
            sL = [x + 1 for x in L]
            smind = [min(D, mind[c] + 1) for c in range(C)]
        elif scen == 12:
            sw = [1, 0, 2]
        elif scen == 13:
            sw = [1, 1, 2]
        sflag, scost, scomp, _, _ = solve_exact(
            sL, smind, sunav, sD, sP, scaps, sw)
        got = take(6)
        # A component with zero weight is not determined
        # by optimality (scenario 12: shortfall 11 in the
        # sample, 15 in this solver, both at cost 0), so
        # only weighted components are pinned.
        want = [scen, sflag, scost] + scomp
        for i, (g, wn) in enumerate(zip(got, want)):
            if i >= 3 and sw[i - 3] == 0:
                continue
            chk(f"scen{scen}[{i}]", g, wn)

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
