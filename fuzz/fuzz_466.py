#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 466 differential fuzzer: Lidar/point-cloud core.

Three seeds (466466, 2718, 42). References are independent:
voxel means by dict grouping, kNN denoise by the documented
mean-distance rule, PCA normals via covariance eigendecomposition,
plane/sphere/cylinder parameters from the generating geometry
(known ground truth, not a refit), Euclidean clustering by BFS,
rigid transforms by direct matrix algebra, PLY/PCD round-trip.
Nothing here calls the Taraz implementation; the Taraz side is
driven only through mr.run_source. Invalid inputs pass only on
EvalError without an undefined-name marker.
"""
import math
import os
import sys
import tempfile

import numpy as np

import mr

SEEDS = (466466, 2718, 42)
stats = {}


def rec(section, n_elem, bad):
    c, e, b = stats.get(section, (0, 0, 0))
    stats[section] = (c + 1, e + n_elem, b + bad)


def lit(a):
    a = np.asarray(a, dtype=float)
    if a.ndim == 1:
        a = a.reshape(1, -1)
    return "[" + ";".join(" ".join("%.17g" % x for x in row)
                          for row in a) + "]"


def run(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=float)


def field(e, name, f):
    return e[name].data[0][0][f]


def cmp(section, got, want, tol=1e-8):
    got = np.asarray(got, dtype=float)
    want = np.asarray(want, dtype=float)
    if got.shape != want.shape:
        rec(section, want.size, want.size)
        return
    bad = int(np.sum(np.abs(got - want) >
                     tol * np.maximum(1.0, np.abs(want))))
    rec(section, want.size, bad)


def invalid(section, src):
    try:
        run(src)
        rec(section, 1, 1)
    except mr.EvalError as e:
        rec(section, 1, 1 if "تعریف‌نشده" in str(e) else 0)


# ---------- independent references ----------
def grid_ref(loc, step):
    groups = {}
    for p in loc:
        groups.setdefault(tuple(np.floor(p / step).astype(int)),
                          []).append(p)
    return np.array([np.mean(groups[k], axis=0)
                     for k in sorted(groups)])


def denoise_ref(loc, k, thr):
    D = np.sqrt(((loc[:, None] - loc[None]) ** 2).sum(2))
    np.fill_diagonal(D, np.inf)
    m = np.sort(D, axis=1)[:, :k].mean(1)
    return np.flatnonzero(m <= m.mean() + thr * m.std())


def normals_ref(loc, k):
    D = np.sqrt(((loc[:, None] - loc[None]) ** 2).sum(2))
    idx = np.argsort(D, axis=1)[:, :k]
    out = []
    for i in range(len(loc)):
        c = np.cov(loc[idx[i]].T)
        w, v = np.linalg.eigh(c)
        out.append(v[:, 0])
    return np.array(out)


def seg_ref(loc, mind, lo=1, hi=None):
    hi = len(loc) if hi is None else hi
    D = np.sqrt(((loc[:, None] - loc[None]) ** 2).sum(2))
    lab = np.zeros(len(loc), int)
    cur = 0
    for i in range(len(loc)):
        if lab[i]:
            continue
        cur += 1
        stack, lab[i] = [i], cur
        while stack:
            p = stack.pop()
            for q in np.flatnonzero((D[p] <= mind) & (lab == 0)):
                lab[q] = cur
                stack.append(int(q))
    out, nxt = np.zeros_like(lab), 0
    for c in range(1, cur + 1):
        mem = np.flatnonzero(lab == c)
        if lo <= len(mem) <= hi:
            nxt += 1
            out[mem] = nxt
    return out, nxt


def main():
    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        for trial in range(6):
            n = int(rng.integers(12, 40))
            loc = rng.normal(scale=3, size=(n, 3))
            src = f"pc=pointCloud({lit(loc)});"
            e = run(src + "c=pc.Count;xl=pc.XLimits;yl=pc.YLimits;"
                          "zl=pc.ZLimits;loc=pc.Location;")
            cmp("props", arr(e, "c"), [[n]])
            cmp("props", arr(e, "xl"), [[loc[:, 0].min(),
                                         loc[:, 0].max()]])
            cmp("props", arr(e, "yl"), [[loc[:, 1].min(),
                                         loc[:, 1].max()]])
            cmp("props", arr(e, "zl"), [[loc[:, 2].min(),
                                         loc[:, 2].max()]])
            cmp("props", arr(e, "loc"), loc)
            step = float(rng.uniform(0.5, 2.5))
            e = run(src + f"q=pcdownsample(pc,'gridAverage',{step!r});"
                          "o=q.Location;")
            cmp("grid", arr(e, "o"), grid_ref(loc, step))
            # denoise with planted far outliers
            loc2 = np.vstack([rng.normal(scale=0.5, size=(30, 3)),
                              rng.normal(loc=30, scale=1,
                                         size=(3, 3))])
            e = run(f"pc=pointCloud({lit(loc2)});"
                    "[q,idx]=pcdenoise(pc,'NumNeighbors',4,"
                    "'Threshold',1);o=q.Location;")
            keep = denoise_ref(loc2, 4, 1.0)
            cmp("denoise", arr(e, "idx").ravel(), keep + 1)
            cmp("denoise", arr(e, "o"), loc2[keep])
            # normals on a known plane patch: |dot| with true normal
            nv = rng.normal(size=3); nv /= np.linalg.norm(nv)
            u = np.cross(nv, [1, 0, 0])
            if np.linalg.norm(u) < 0.1:
                u = np.cross(nv, [0, 1, 0])
            u /= np.linalg.norm(u)
            v = np.cross(nv, u)
            ab = rng.uniform(-2, 2, size=(25, 2))
            ploc = ab[:, :1] * u + ab[:, 1:] * v + 2 * nv
            e = run(f"pc=pointCloud({lit(ploc)});n=pcnormals(pc,6);")
            got = arr(e, "n")
            cmp("normals", np.abs(got @ nv), np.ones(len(ploc)),
                tol=1e-6)
            cmp("normals", np.linalg.norm(got, axis=1),
                np.ones(len(ploc)), tol=1e-9)
            # plane fit vs generating plane + outliers
            ploc2 = np.vstack([ploc, ploc[:4] + 5 * nv])
            e = run(f"pc=pointCloud({lit(ploc2)});"
                    "[m,inl,out]=pcfitplane(pc,0.01);"
                    "par=m.Parameters;")
            par = arr(e, "par").ravel()
            cmp("plane", [np.abs(par[:3] @ nv)], [1.0], tol=1e-6)
            cmp("plane", [abs(par[3])], [2.0], tol=1e-6)
            cmp("plane", arr(e, "inl").ravel(),
                np.arange(1, len(ploc) + 1))
            cmp("plane", arr(e, "out").ravel(),
                np.arange(len(ploc) + 1, len(ploc2) + 1))
            # sphere fit vs generating sphere
            cen = rng.normal(scale=2, size=3)
            rad = float(rng.uniform(1, 4))
            dirs = rng.normal(size=(30, 3))
            dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
            sloc = cen + rad * dirs
            sloc = np.vstack([sloc, cen + 3 * rad * dirs[:3]])
            e = run(f"pc=pointCloud({lit(sloc)});"
                    "[m,inl,out]=pcfitsphere(pc,0.01);"
                    "cc=m.Center;rr=m.Radius;")
            cmp("sphere", arr(e, "cc").ravel(), cen, tol=1e-6)
            cmp("sphere", arr(e, "rr"), [[rad]], tol=1e-6)
            cmp("sphere", arr(e, "inl").ravel(), np.arange(1, 31))
            # cylinder fit, axis z, known centre/radius/height
            th = rng.uniform(0, 2 * math.pi, 40)
            zz = rng.uniform(-1.5, 1.5, 40)
            cr = float(rng.uniform(0.5, 2))
            ccx, ccy = rng.normal(scale=1, size=2)
            cloc = np.c_[ccx + cr * np.cos(th), ccy + cr * np.sin(th),
                         zz]
            e = run(f"pc=pointCloud({lit(cloc)});"
                    "[m,inl,out]=pcfitcylinder(pc,0.01,"
                    "'ReferenceVector',[0 0 1]);"
                    "cc=m.Center;oo=m.Orientation;rr=m.Radius;"
                    "hh=m.Height;")
            cmp("cylinder", arr(e, "cc").ravel()[:2], [ccx, ccy],
                tol=1e-6)
            cmp("cylinder", np.abs(arr(e, "oo").ravel()), [0, 0, 1],
                tol=1e-9)
            cmp("cylinder", arr(e, "rr"), [[cr]], tol=1e-6)
            cmp("cylinder", arr(e, "hh"), [[zz.max() - zz.min()]],
                tol=1e-9)
            cmp("cylinder", arr(e, "inl").ravel(), np.arange(1, 41))
            # segmentation: three separated blobs
            blobs = np.vstack([
                rng.normal(loc=c, scale=0.05, size=(8, 3))
                for c in ([0, 0, 0], [10, 0, 0], [0, 10, 0])])
            blobs = np.vstack([blobs, [[30, 30, 30]]])
            e = run(f"pc=pointCloud({lit(blobs)});"
                    "[lab,nc]=pcsegdist(pc,0.5);")
            want, nwant = seg_ref(blobs, 0.5)
            cmp("segdist", arr(e, "lab").ravel(), want)
            cmp("segdist", arr(e, "nc"), [[nwant]])
            e = run(f"pc=pointCloud({lit(blobs)});"
                    "[lab,nc]=pcsegdist(pc,0.5,"
                    "'NumClusterPoints',[2 100]);")
            want, nwant = seg_ref(blobs, 0.5, lo=2, hi=100)
            cmp("segdist", arr(e, "lab").ravel(), want)
            cmp("segdist", arr(e, "nc"), [[nwant]])
            # merge + transform + roi + select + invalid points
            la, lb = loc[:10], loc[10:20]
            e = run(f"a=pointCloud({lit(la)});b=pointCloud({lit(lb)});"
                    "q=pcmerge(a,b,0);o=q.Location;"
                    "q2=pcmerge(a,b,1.5);o2=q2.Location;")
            cmp("merge", arr(e, "o"), np.vstack([la, lb]))
            cmp("merge", arr(e, "o2"),
                grid_ref(np.vstack([la, lb]), 1.5))
            ang = float(rng.uniform(-3, 3))
            R = np.array([[math.cos(ang), -math.sin(ang), 0],
                          [math.sin(ang), math.cos(ang), 0],
                          [0, 0, 1]])
            t = rng.normal(size=3)
            e = run(f"pc=pointCloud({lit(loc)});"
                    f"tf=rigidtform3d({lit(R)},{lit(t)});"
                    "q=pctransform(pc,tf);o=q.Location;"
                    "A=tf.A;")
            cmp("transform", arr(e, "o"), loc @ R.T + t)
            A = np.eye(4); A[:3, :3] = R; A[:3, 3] = t
            cmp("transform", arr(e, "A"), A)
            roi = np.array([-1, 1, -2, 2, -3, 3], float)
            e = run(src + f"idx=findPointsInROI(pc,{lit(roi)});"
                          "q=select(pc,[1 3 5]);o=q.Location;")
            m = np.all((loc >= roi[0::2]) & (loc <= roi[1::2]),
                       axis=1)
            cmp("roi_select", arr(e, "idx").ravel(),
                np.flatnonzero(m) + 1)
            cmp("roi_select", arr(e, "o"), loc[[0, 2, 4]])
            locn = loc.copy()
            locn[1] = np.nan
            locn[3, 0] = np.inf
            e = run(f"pc=pointCloud({lit(locn)});"
                    "[q,idx]=removeInvalidPoints(pc);o=q.Location;")
            keep = np.flatnonzero(np.all(np.isfinite(locn), axis=1))
            cmp("roi_select", arr(e, "idx").ravel(), keep + 1)
            cmp("roi_select", arr(e, "o"), locn[keep])
            # random downsample: count + subset property only
            e = run(src + "q=pcdownsample(pc,'random',0.5);"
                          "o=q.Location;c=q.Count;")
            k = max(1, int(round(0.5 * len(loc))))
            cmp("random", arr(e, "c"), [[k]])
            subset_ok = all(any(np.allclose(p, q) for q in loc)
                            for p in arr(e, "o"))
            rec("random", 1, 0 if subset_ok else 1)
        # IO round-trip (PLY + PCD ascii)
        loc = rng.normal(size=(15, 3))
        with tempfile.TemporaryDirectory() as td:
            for ext in ("ply", "pcd"):
                path = os.path.join(td, f"c.{ext}")
                e = run(f"pc=pointCloud({lit(loc)});"
                        f"pcwrite(pc,'{path}');"
                        f"q=pcread('{path}');o=q.Location;")
                cmp("io", arr(e, "o"), loc, tol=1e-12)
    # invalid inputs
    base = "pc=pointCloud([0 0 0;1 0 0;0 1 0;0 0 1;1 1 1]);"
    for src in [
            "pc=pointCloud([1 2]);",
            "pc=pointCloud('x');",
            base + "q=pcdownsample(pc,'bogus',1);",
            base + "q=pcdownsample(pc,'gridAverage',-1);",
            base + "q=pcdownsample(pc,'random',2);",
            base + "q=pcdenoise(pc,'NumNeighbors',99);",
            base + "n=pcnormals(pc,2);",
            base + "m=pcfitplane(pc,-0.1);",
            base + "m=pcfitsphere(pc,0);",
            base + "m=pcfitcylinder(pc,0.1,'ReferenceVector',[0 0 0]);",
            base + "[l,n]=pcsegdist(pc,0);",
            base + "[l,n]=pcsegdist(pc,1,'NumClusterPoints',[5 2]);",
            base + "q=pcmerge(pc,pc,-1);",
            base + "q=pctransform(pc,eye(3));",
            "t=rigidtform3d([2 0 0;0 1 0;0 0 1],[0 0 0]);",
            base + "idx=findPointsInROI(pc,[1 -1 0 1 0 1]);",
            base + "q=select(pc,[1 99]);",
            base + "pcwrite(pc,'x.xyz');",
            "pc=pcread('/nonexistent466/cloud.ply');",
            "q=pcdownsample([1 2 3],'gridAverage',1);",
    ]:
        invalid("invalid", src)
    total_c = total_e = total_b = 0
    for sec in sorted(stats):
        c, e, b = stats[sec]
        total_c += c; total_e += e; total_b += b
        print(f"{sec}: cases={c} elements={e} mismatches={b}")
    print(f"TOTAL cases={total_c} elements={total_e} "
          f"mismatches={total_b}")
    return 1 if total_b else 0


if __name__ == "__main__":
    sys.exit(main())
