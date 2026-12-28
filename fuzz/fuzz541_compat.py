#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Seeded fuzz for step 541 (Navigation D1-D8) against
independent NumPy references.

References are written separately from ext_compat541.py:
Dijkstra for A*, direct cell lookup for the validator,
brute-force centre distances for signedDistanceMap,
closed-form log-odds for ray/update, dict model for
occupancyMap3D, geometric invariants for Dubins/
Reeds-Shepp curves, quaternion slerp for SE3.
"""
import heapq
import math

import numpy as np

import mr

CASES = 0
ELEMENTS = 0
MISMATCHES = 0


def check(cond, count=1):
    global ELEMENTS, MISMATCHES
    ELEMENTS += count
    if not cond:
        MISMATCHES += 1


def close(a, b, tol=1e-9):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    check(a.shape == b.shape and np.allclose(a, b, atol=tol),
          max(a.size, 1))


def env(src):
    return mr.run_source(src).env


def lit(x):
    x = np.atleast_2d(np.asarray(x, dtype=float))
    return "[" + ";".join(
        " ".join(repr(float(v)) for v in row)
        for row in x) + "]"


def dijkstra(grid, start, goal):
    rows, cols = grid.shape
    dist = {start: 0.0}
    heap = [(0.0, start)]
    while heap:
        d, node = heapq.heappop(heap)
        if d > dist.get(node, math.inf) + 1e-12:
            continue
        if node == goal:
            return d
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                if di == 0 and dj == 0:
                    continue
                nxt = (node[0] + di, node[1] + dj)
                if not (0 <= nxt[0] < rows
                        and 0 <= nxt[1] < cols):
                    continue
                if grid[nxt] != 0:
                    continue
                nd = d + math.hypot(di, dj)
                if nd < dist.get(nxt, math.inf) - 1e-12:
                    dist[nxt] = nd
                    heapq.heappush(heap, (nd, nxt))
    return math.inf


def main():
    global CASES
    rng = np.random.default_rng(541541)

    # A* vs Dijkstra
    for _ in range(60):
        CASES += 1
        grid = (rng.random((12, 12)) < 0.25).astype(float)
        grid[0, 0] = 0
        grid[11, 11] = 0
        ref = dijkstra(grid, (0, 0), (11, 11))
        e = env(f"m=binaryOccupancyMap({lit(grid)});"
                "p=plannerAStarGrid(m);"
                "[path,dbg]=plan(p,[1 1],[12 12]);"
                "cost=dbg.PathCost;n=size(path,1);")
        if math.isinf(ref):
            check(e["n"][0, 0] == 0)
        else:
            close(e["cost"], [[ref]], 1e-9)
            path = e["path"].astype(int) - 1
            check(tuple(path[0]) == (0, 0)
                  and tuple(path[-1]) == (11, 11), 4)
            check(all(grid[tuple(p)] == 0 for p in path),
                  len(path))

    # validator vs cell lookup
    for _ in range(40):
        CASES += 1
        grid = rng.random((10, 10))
        states = np.column_stack([
            rng.uniform(0, 10, 20), rng.uniform(0, 10, 20),
            rng.uniform(-3, 3, 20)])
        e = env(f"m=occupancyMap({lit(grid)});"
                "v=validatorOccupancyMap();v.Map=m;"
                f"ok=isStateValid(v,{lit(states)});")
        ref = []
        for x, y, _t in states:
            col = int(math.ceil(x))
            row = 10 - int(math.ceil(y)) + 1
            if 1 <= row <= 10 and 1 <= col <= 10:
                ref.append(grid[row - 1, col - 1] < 0.2)
            else:
                ref.append(False)
        check(np.array_equal(
            e["ok"].ravel().astype(bool), np.array(ref)), 20)

    # pure pursuit invariants + curvature closed form
    for _ in range(40):
        CASES += 1
        wps = np.cumsum(rng.normal(size=(5, 2)), axis=0)
        pose = np.array([wps[0, 0], wps[0, 1],
                         rng.uniform(-3, 3)])
        look = float(rng.uniform(0.5, 2.0))
        e = env("pp=controllerPurePursuit("
                f"'LookaheadDistance',{look!r},"
                "'MaxCurvature',100);"
                f"pp.Waypoints={lit(wps)};"
                f"[v,k,la]=step(pp,{lit(pose)});")
        la = e["la"].ravel()
        dist = np.linalg.norm(la - pose[:2])
        check(dist <= look + 1e-9
              or np.allclose(la, wps[-1]))
        alpha = math.atan2(la[1] - pose[1],
                           la[0] - pose[0]) - pose[2]
        if dist > 0:
            close(e["k"], [[2 * math.sin(alpha) / dist]],
                  1e-9)

    # VFH: clear scan steers to target, blocked ahead avoids
    for _ in range(20):
        CASES += 1
        target = float(rng.uniform(-1, 1))
        e = env("v=controllerVFH();"
                "s=step(v,10*ones(1,500),"
                f"linspace(-pi,pi,500),{target!r});")
        check(abs(e["s"][0, 0] - target) < 0.1)
    for _ in range(10):
        CASES += 1
        e = env("ranges=10*ones(1,500);"
                "ranges(225:275)=1.0;"
                "v=controllerVFH();"
                "s=step(v,ranges,linspace(-pi,pi,500),0);")
        check(abs(e["s"][0, 0]) > 0.1)

    # PRM path validity
    for seed in range(10):
        CASES += 1
        e = env("m=binaryOccupancyMap(10,10);"
                "prm=mobileRobotPRM(m,40);"
                f"rng({1000 + seed});"
                "path=findpath(prm,[1 1],[9 9]);")
        path = e["path"]
        check(len(path) >= 2
              and np.allclose(path[0], [1, 1])
              and np.allclose(path[-1], [9, 9]), 5)

    # range sensor vs wall geometry
    for _ in range(20):
        CASES += 1
        wall_x = float(rng.integers(6, 10)) + 0.5
        e = env("r=rangeSensor('Range',[0 10],"
                "'HorizontalAngle',[0 0],"
                "'HorizontalAngleResolution',0.1);"
                "m=binaryOccupancyMap(12,12);"
                f"setOccupancy(m,[{wall_x!r} 5.5],1);"
                "[ranges,angles]=step(r,[5 5.5 0],m);"
                "v=ranges(1);")
        # cell spans [wall_x-0.5, wall_x+0.5]; entry dist
        check(abs(e["v"][0, 0] - (wall_x - 0.5 - 5)) <= 0.26)

    # occupancyMap3D vs dict
    for _ in range(30):
        CASES += 1
        pts = rng.integers(0, 5, size=(15, 3)).astype(float) \
            + 0.5
        vals = rng.uniform(0.01, 0.99, 15)
        src = "m=occupancyMap3D(1);"
        for p, v in zip(pts, vals):
            src += f"setOccupancy(m,{lit(p)},{v!r});"
        src += f"got=getOccupancy(m,{lit(pts)});"
        src += f"chk=checkOccupancy(m,{lit(pts)});"
        e = env(src)
        store = {}
        for p, v in zip(pts, vals):
            store[tuple(np.floor(p))] = min(max(v, 0.001),
                                            0.999)
        ref = np.array([store[tuple(np.floor(p))]
                        for p in pts])
        close(e["got"].ravel(), ref, 1e-12)
        ref_chk = np.where(ref < 0.2, 0,
                           np.where(ref > 0.65, 1, -1))
        check(np.array_equal(e["chk"].ravel(), ref_chk), 15)

    # signed distance vs brute force
    for _ in range(30):
        CASES += 1
        grid = (rng.random((8, 9)) < 0.3).astype(float)
        if grid.sum() == 0 or grid.sum() == grid.size:
            grid[0, 0] = 1
            grid[-1, -1] = 0
        e = env(f"m=signedDistanceMap({lit(grid)});"
                "d=distance(m);")
        occ = np.argwhere(grid != 0)
        free = np.argwhere(grid == 0)
        ref = np.zeros_like(grid)
        for i in range(8):
            for j in range(9):
                if grid[i, j] == 0:
                    ref[i, j] = np.min(np.linalg.norm(
                        occ - [i, j], axis=1))
                else:
                    ref[i, j] = -np.min(np.linalg.norm(
                        free - [i, j], axis=1))
        close(e["d"], ref, 1e-9)

    # mapLayer / multiLayerMap round trip
    for _ in range(30):
        CASES += 1
        data = rng.normal(size=(6, 7))
        i, j = int(rng.integers(1, 7)), int(rng.integers(1, 8))
        e = env(f"l=mapLayer({lit(data)},'LayerName','a');"
                "ml=multiLayerMap({l});"
                f"v=getMapData(ml,'a',[{i} {j}],'grid');"
                f"setMapData(ml,'a',[{i} {j}],3.25,'grid');"
                f"v2=getMapData(ml,'a',[{i} {j}],'grid');")
        close(e["v"], [[data[i - 1, j - 1]]], 1e-12)
        close(e["v2"], [[3.25]], 1e-12)

    # raycast contiguity + endpoint cell
    for _ in range(30):
        CASES += 1
        start = rng.uniform(1, 9, 2)
        end = rng.uniform(1, 9, 2)
        e = env("m=occupancyMap(10,10);"
                f"[ep,mid]=raycast(m,{lit(start)},"
                f"{lit(end)});")
        cells = np.vstack([e["mid"], e["ep"]]) \
            if len(e["mid"]) else e["ep"]
        ref_end = [10 - math.ceil(end[1]) + 1,
                   math.ceil(end[0])]
        check(np.allclose(cells[-1], ref_end), 2)
        if len(cells) > 1:
            steps = np.max(np.abs(np.diff(cells, axis=0)),
                           axis=1)
            check(np.all(steps <= 1), len(steps))

    # log-odds update closed form
    for _ in range(40):
        CASES += 1
        obs = rng.uniform(0.05, 0.95, 6)
        src = "m=occupancyMap(10,10,10);"
        for o in obs:
            src += f"updateOccupancy(m,[5 5],{o!r});"
        src += "v=getOccupancy(m,[5 5]);"
        e = env(src)
        ref = 0.5
        for o in obs:
            lo = math.log(ref / (1 - ref)) \
                + math.log(o / (1 - o))
            ref = min(max(1 / (1 + math.exp(-lo)), 0.001),
                      0.999)
        close(e["v"], [[ref]], 1e-9)

    # insertRay anchor family: repeated identical scans
    for reps in (1, 2, 3, 5):
        CASES += 1
        src = ("map=occupancyMap(10,10,20);"
               "scan=lidarScan(3*ones(100,1),"
               "linspace(-pi/2,pi/2,100)');")
        src += "insertRay(map,[5 5 0],scan,20);" * reps
        src += "v=getOccupancy(map,[8 5]);"
        e = env(src)
        lo = reps * math.log(0.7 / 0.3)
        close(e["v"], [[1 / (1 + math.exp(-lo))]], 1e-9)

    # buildMap endpoint occupancy
    for _ in range(10):
        CASES += 1
        e = env("scan=lidarScan(3*ones(50,1),"
                "linspace(-pi/2,pi/2,50)');"
                "m=buildMap({scan},[5 5 0],10,20);"
                "v=getOccupancy(m,[8 5]);r=m.Resolution;")
        check(e["v"][0, 0] > 0.65)
        close(e["r"], [[10.0]])

    # move / syncWith vs numpy shift
    for _ in range(30):
        CASES += 1
        grid = (rng.random((10, 10)) < 0.3).astype(float)
        e = env(f"a=binaryOccupancyMap({lit(grid)});"
                f"b=binaryOccupancyMap({lit(grid)});"
                "syncWith(a,b);v=getOccupancy(a);"
                "move(a,[2 0]);loc=a.GridLocationInWorld;"
                "w=getOccupancy(a,[7.5 5.5]);")
        close(e["v"], grid, 0)
        close(e["loc"], [[2.0, 0.0]])
        # world point 7.5 was at 7.5 before move; cell col 8
        row = 10 - math.ceil(5.5) + 1
        close(e["w"], [[grid[row - 1, 7]]], 0)

    # navPath append/interpolate
    for _ in range(30):
        CASES += 1
        states = np.column_stack([
            rng.uniform(0, 10, 4), rng.uniform(0, 10, 4),
            rng.uniform(-3, 3, 4)])
        e = env("p=navPath(stateSpaceSE2("
                "[0 10;0 10;-pi pi]));"
                f"append(p,{lit(states)});n=p.NumStates;"
                "interpolate(p,9);n2=p.NumStates;"
                "first=p.States(1,:);last=p.States(end,:);")
        close(e["n"], [[4.0]])
        close(e["n2"], [[9.0]])
        close(e["first"], states[:1], 1e-9)
        close(e["last"], states[-1:], 1e-9)

    # SE3 distance/interpolate vs slerp reference
    for _ in range(30):
        CASES += 1
        q1 = rng.standard_normal(4)
        q1 /= np.linalg.norm(q1)
        q2 = rng.standard_normal(4)
        q2 /= np.linalg.norm(q2)
        s1 = np.concatenate([rng.normal(size=3), q1])
        s2 = np.concatenate([rng.normal(size=3), q2])
        e = env("ss=stateSpaceSE3();"
                f"d=distance(ss,{lit(s1)},{lit(s2)});"
                f"m=interpolate(ss,{lit(s1)},{lit(s2)},0.5);")
        ang = 2 * math.acos(min(1, abs(np.dot(q1, q2))))
        ref_d = math.hypot(
            np.linalg.norm(s2[:3] - s1[:3]), 0.1 * ang)
        close(e["d"], [[ref_d]], 1e-9)
        mid = e["m"].ravel()
        close(mid[:3], (s1[:3] + s2[:3]) / 2, 1e-9)
        check(abs(np.linalg.norm(mid[3:]) - 1) < 1e-9)

    # sampling bounds and shapes
    for seed in range(20):
        CASES += 1
        e = env(f"rng({seed});"
                "s=sampleUniform(stateSpaceSE2("
                "[0 10;0 5;-pi pi]),50);"
                "g=sampleGaussian(stateSpaceSE2(),"
                "[0 0 0],0.5,50);")
        s = e["s"]
        check(s.shape == (50, 3)
              and np.all(s[:, 0] >= 0)
              and np.all(s[:, 0] <= 10)
              and np.all(s[:, 1] >= 0)
              and np.all(s[:, 1] <= 5), 5)
        check(e["g"].shape == (50, 3), 2)

    # Dubins / Reeds-Shepp invariants
    for _ in range(60):
        CASES += 1
        s1 = np.array([rng.uniform(-5, 5),
                       rng.uniform(-5, 5),
                       rng.uniform(-3, 3)])
        s2 = np.array([rng.uniform(-5, 5),
                       rng.uniform(-5, 5),
                       rng.uniform(-3, 3)])
        radius = float(rng.uniform(0.5, 2.0))
        e = env("ss=stateSpaceDubins();"
                f"ss.MinTurningRadius={radius!r};"
                f"d=distance(ss,{lit(s1)},{lit(s2)});"
                f"a=interpolate(ss,{lit(s1)},{lit(s2)},0);"
                f"b=interpolate(ss,{lit(s1)},{lit(s2)},1);"
                f"m=interpolate(ss,{lit(s1)},{lit(s2)},0.5);"
                "rs=stateSpaceReedsShepp();"
                f"rs.MinTurningRadius={radius!r};"
                f"dr=distance(rs,{lit(s1)},{lit(s2)});"
                f"br=interpolate(rs,{lit(s1)},{lit(s2)},1);")
        close(e["a"], s1.reshape(1, 3), 1e-9)
        # heading may wrap
        check(np.allclose(e["b"].ravel()[:2], s2[:2],
                          atol=1e-9), 2)
        check(e["d"][0, 0]
              >= np.linalg.norm(s2[:2] - s1[:2]) - 1e-9)
        check(e["dr"][0, 0] <= e["d"][0, 0] + 1e-9)
        check(np.allclose(e["br"].ravel()[:2], s2[:2],
                          atol=1e-9), 2)
        check(np.all(np.isfinite(e["m"])), 3)

    # resampling vs centre-sampling reference
    for _ in range(30):
        CASES += 1
        grid = (rng.random((10, 10)) < 0.4).astype(float)
        e = env(f"src=binaryOccupancyMap({lit(grid)},1);"
                "m=occupancyMap(src,2);g=m.GridSize;"
                "v=getOccupancy(m);")
        close(e["g"], [[20.0, 20.0]])
        ref = np.zeros((20, 20))
        for i in range(20):
            for j in range(20):
                x = (j + 0.5) / 2
                y = (20 - i - 0.5) / 2
                col = int(math.ceil(x))
                row = 10 - int(math.ceil(y)) + 1
                ref[i, j] = 0.999 if grid[row - 1, col - 1] \
                    else 0.001
        close(e["v"], ref, 1e-12)

    # class semantics
    for _ in range(10):
        CASES += 1
        e = env("m=binaryOccupancyMap(5,5);c=class(m);"
                "a=isa(m,'binaryOccupancyMap');"
                "b=isa(m,'occupancyMap');"
                "o=isobject(m);f=fieldnames(m);"
                "c2=class(audioOscillator());")
        check(e["c"] == "binaryOccupancyMap")
        check(bool(e["a"][0, 0]) and not bool(e["b"][0, 0])
              and bool(e["o"][0, 0]), 3)
        names = [row[0] for row in e["f"].data]
        check("Grid538" not in names
              and "Resolution" in names, 2)
        check(e["c2"] == "audioOscillator")

    print(f"cases={CASES} elements={ELEMENTS} "
          f"mismatches={MISMATCHES}")
    return MISMATCHES


if __name__ == "__main__":
    raise SystemExit(1 if main() else 0)
