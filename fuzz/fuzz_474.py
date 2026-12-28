#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 474 differential fuzzer: Computer Vision bbox core.

Three seeds (474474, 2718, 42). References are independent of the
Taraz implementation: axis-aligned overlap by the direct interval
formula, rotated overlap by vertex enumeration (corners inside the
other box plus edge crossings) with scipy ConvexHull area (the
Taraz side clips polygons Sutherland-Hodgman), corner points via
complex rotation, resize via the x - w*(s-1)/2 arrangement, crop
via separate interval arithmetic, and a separately written greedy
NMS. Documented MathWorks example pinned: bboxOverlapRatio
[150 80 100 100] vs +50 shift = 0.0833. Nothing here calls the
Taraz implementation; the Taraz side is driven only through
mr.run_source. Invalid inputs pass only on EvalError without an
undefined-name marker. Eleven undocumented candidate names
(points2bbox, bboxiou, bboxArea, bboxCenter, bboxwh2xyxy,
xyxy2bbox, bbox2mask, mask2bbox, nms, nonmaxsuppression,
anchorBoxes) are rejected and pinned in the guard, not fuzzed;
documented neighbours bboxerase, bboxwarp, balanceBoxLabels and
estimateAnchorBoxes remain for a later step.
"""
import math

import numpy as np
from scipy.spatial import ConvexHull, QhullError

import mr

SEEDS = (474474, 2718, 42)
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


def cmp(section, got, want, tol=1e-9):
    got = np.asarray(got, dtype=float)
    want = np.asarray(want, dtype=float)
    if got.shape != want.shape:
        rec(section, max(want.size, 1), max(want.size, 1))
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
def overlap_axis(A, B, ratio):
    """Direct interval formula, vectorised."""
    A, B = np.asarray(A, float), np.asarray(B, float)
    ix = (np.minimum(A[:, None, 0] + A[:, None, 2],
                     B[None, :, 0] + B[None, :, 2])
          - np.maximum(A[:, None, 0], B[None, :, 0]))
    iy = (np.minimum(A[:, None, 1] + A[:, None, 3],
                     B[None, :, 1] + B[None, :, 3])
          - np.maximum(A[:, None, 1], B[None, :, 1]))
    inter = np.clip(ix, 0, None) * np.clip(iy, 0, None)
    aa = (A[:, 2] * A[:, 3])[:, None]
    ab = (B[:, 2] * B[:, 3])[None, :]
    den = aa + ab - inter if ratio == "Union" else np.minimum(aa, ab)
    return np.where(inter > 0, inter / den, 0.0)


def corners_ref(box):
    """Corner points via complex rotation (yaw clockwise on
    screen, y down: multiply offset by exp(+i*yaw) in x+iy)."""
    if len(box) == 4:
        x, y, w, h = box
        return np.array([[x, y], [x + w, y], [x + w, y + h],
                         [x, y + h]])
    xc, yc, w, h, yaw = box
    off = np.array([-w / 2 - 1j * h / 2, w / 2 - 1j * h / 2,
                    w / 2 + 1j * h / 2, -w / 2 + 1j * h / 2])
    rot = off * np.exp(1j * math.radians(yaw)) + (xc + 1j * yc)
    return np.c_[rot.real, rot.imag]


def _inside(p, poly):
    """Point in convex polygon via consistent cross signs."""
    crosses = []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        crosses.append((b[0] - a[0]) * (p[1] - a[1])
                       - (b[1] - a[1]) * (p[0] - a[0]))
    crosses = np.array(crosses)
    return bool(np.all(crosses >= -1e-9)
                or np.all(crosses <= 1e-9))


def _seg_cross(p1, p2, p3, p4):
    d = (p2[0] - p1[0]) * (p4[1] - p3[1]) \
        - (p2[1] - p1[1]) * (p4[0] - p3[0])
    if abs(d) < 1e-15:
        return None
    t = ((p3[0] - p1[0]) * (p4[1] - p3[1])
         - (p3[1] - p1[1]) * (p4[0] - p3[0])) / d
    u = ((p3[0] - p1[0]) * (p2[1] - p1[1])
         - (p3[1] - p1[1]) * (p2[0] - p1[0])) / d
    if 0 <= t <= 1 and 0 <= u <= 1:
        return p1 + t * (p2 - p1)
    return None


def overlap_poly(A, B, ratio):
    """Rotated overlap by vertex enumeration + ConvexHull area."""
    out = np.zeros((len(A), len(B)))
    for i, ba in enumerate(A):
        pa = corners_ref(ba)
        for j, bb in enumerate(B):
            pb = corners_ref(bb)
            pts = [p for p in pa if _inside(p, pb)]
            pts += [p for p in pb if _inside(p, pa)]
            for x in range(4):
                for y in range(4):
                    c = _seg_cross(pa[x], pa[(x + 1) % 4],
                                   pb[y], pb[(y + 1) % 4])
                    if c is not None:
                        pts.append(c)
            if len(pts) < 3:
                continue
            pts = np.unique(np.round(np.array(pts), 9), axis=0)
            if len(pts) < 3:
                continue
            try:
                inter = ConvexHull(pts).volume  # area in 2-D
            except QhullError:
                continue
            aa, ab = ba[2] * ba[3], bb[2] * bb[3]
            den = aa + ab - inter if ratio == "Union" \
                else min(aa, ab)
            out[i, j] = inter / den if den > 0 else 0.0
    return out


def resize_ref(A, hs, ws):
    A = np.array(A, float)
    if A.shape[1] == 4:
        A[:, 0] -= A[:, 2] * (ws - 1) / 2
        A[:, 1] -= A[:, 3] * (hs - 1) / 2
        A[:, 2] *= ws
        A[:, 3] *= hs
    elif A.shape[1] == 5:
        A[:, 2] *= ws
        A[:, 3] *= hs
    else:
        A[:, 3] *= ws
        A[:, 4] *= hs
        A[:, 5] *= hs  # scalar-only path in fuzzer for cuboids
    return A


def crop_ref(A, win, thr):
    kept, idx = [], []
    for i, b in enumerate(A):
        if len(b) == 5:
            p = corners_ref(b)
            if (p[:, 0].min() >= win[0] and p[:, 1].min() >= win[1]
                    and p[:, 0].max() <= win[0] + win[2]
                    and p[:, 1].max() <= win[1] + win[3]):
                kept.append([b[0] - win[0], b[1] - win[1],
                             b[2], b[3], b[4]])
                idx.append(i + 1)
            continue
        lo = np.maximum(b[:2], win[:2])
        hi = np.minimum(b[:2] + b[2:], win[:2] + win[2:])
        size = hi - lo
        if np.any(size <= 0):
            continue
        if size[0] * size[1] / (b[2] * b[3]) >= thr:
            kept.append([lo[0] - win[0], lo[1] - win[1],
                         size[0], size[1]])
            idx.append(i + 1)
    out = np.array(kept) if kept else np.zeros((0, A.shape[1]))
    return out, np.array(idx, float).reshape(-1, 1)


def nms_ref(A, scores, ratio, thr, num, labels=None):
    ov = overlap_axis(A, A, ratio) if A.shape[1] == 4 \
        else overlap_poly(A, A, ratio)
    order = np.argsort(-np.asarray(scores), kind="stable")
    kept = []
    for i in order:
        if len(kept) >= num:
            break
        if any((labels is None or labels[k] == labels[i])
               and ov[k, i] > thr for k in kept):
            continue
        kept.append(int(i))
    return kept


def rand_boxes(rng, m, rotated=False):
    xy = rng.uniform(-50, 400, size=(m, 2))
    wh = rng.uniform(1, 200, size=(m, 2))
    A = np.c_[xy, wh]
    if rotated:
        A = np.c_[A, rng.uniform(-180, 180, size=m)]
    return A


def main():
    # ---- documented MathWorks example + hand cases ----
    e = run("r=bboxOverlapRatio([150 80 100 100],[200 130 150 150]);"
            "p=bbox2points([10 20 50 60]);"
            "b=bboxresize([410 230 100 90],1.5);")
    cmp("examples", arr(e, "r"), [[0.0833]], tol=2e-4)
    cmp("examples", arr(e, "p"),
        [[10, 20], [60, 20], [60, 80], [10, 80]])
    cmp("examples", arr(e, "b"), [[385, 207.5, 150, 135]])
    e = run("[b,s,i]=selectStrongestBbox("
            "[0 0 10 10;1 1 10 10;100 100 10 10],[0.9;0.8;0.7]);")
    cmp("examples", arr(e, "i"), [[1], [3]])
    cmp("examples", arr(e, "s"), [[0.9], [0.7]])

    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        for trial in range(24):
            # axis-aligned overlap, both ratio types
            A = rand_boxes(rng, 7)
            B = rand_boxes(rng, 5)
            e = run(f"u=bboxOverlapRatio({lit(A)},{lit(B)});"
                    f"m=bboxOverlapRatio({lit(A)},{lit(B)},'Min');")
            cmp("overlap_axis", arr(e, "u"),
                overlap_axis(A, B, "Union"))
            cmp("overlap_axis", arr(e, "m"),
                overlap_axis(A, B, "Min"))
            # rotated overlap (hull reference) + mixed 4 vs 5
            R = rand_boxes(rng, 6, rotated=True)
            S = rand_boxes(rng, 4, rotated=True)
            e = run(f"u=bboxOverlapRatio({lit(R)},{lit(S)});"
                    f"m=bboxOverlapRatio({lit(R)},{lit(S)},'Min');"
                    f"x=bboxOverlapRatio({lit(A[:3])},{lit(S)});")
            cmp("overlap_rot", arr(e, "u"),
                overlap_poly(R, S, "Union"), tol=1e-7)
            cmp("overlap_rot", arr(e, "m"),
                overlap_poly(R, S, "Min"), tol=1e-7)
            cmp("overlap_rot", arr(e, "x"),
                overlap_poly(A[:3], S, "Union"), tol=1e-7)
            # corner points, single and stacked, axis and rotated
            e = run(f"p=bbox2points({lit(R)});"
                    f"q=bbox2points({lit(A[:1])});")
            want = np.stack([corners_ref(b) for b in R], axis=2)
            cmp("points", arr(e, "p"), want)
            cmp("points", arr(e, "q"), corners_ref(A[0]))
            # resize: scalar, [h w], rotated, cuboid scalar
            sc = float(rng.uniform(0.2, 3))
            hs, ws = rng.uniform(0.2, 3, size=2)
            cub = np.c_[rng.uniform(-50, 400, size=(3, 3)),
                        rng.uniform(1, 100, size=(3, 3)),
                        rng.uniform(-180, 180, size=(3, 3))]
            e = run(f"a=bboxresize({lit(A)},{sc!r});"
                    f"b=bboxresize({lit(A)},[{hs!r} {ws!r}]);"
                    f"c=bboxresize({lit(R)},[{hs!r} {ws!r}]);"
                    f"d=bboxresize({lit(cub)},{sc!r});")
            cmp("resize", arr(e, "a"), resize_ref(A, sc, sc))
            cmp("resize", arr(e, "b"), resize_ref(A, hs, ws))
            cmp("resize", arr(e, "c"), resize_ref(R, hs, ws))
            cmp("resize", arr(e, "d"), resize_ref(cub, sc, sc))
            # crop: default threshold 1 and a lower threshold,
            # plus rotated fully-inside rule
            win = np.array([rng.uniform(-20, 100),
                            rng.uniform(-20, 100),
                            rng.uniform(100, 400),
                            rng.uniform(100, 400)])
            thr = float(rng.uniform(0.1, 0.95))
            e = run(f"[a,ia]=bboxcrop({lit(A)},{lit(win)});"
                    f"[b,ib]=bboxcrop({lit(A)},{lit(win)},"
                    f"'OverlapThreshold',{thr!r});"
                    f"[c,ic]=bboxcrop({lit(R)},{lit(win)});")
            for key, ikey, src, t in (("a", "ia", A, 1.0),
                                      ("b", "ib", A, thr),
                                      ("c", "ic", R, 1.0)):
                wb, wi = crop_ref(src, win, t)
                cmp("crop", arr(e, key), wb)
                cmp("crop", arr(e, ikey), wi)
            # NMS single class: defaults, Min, NumStrongest
            scores = rng.uniform(0, 1, size=len(A))
            e = run(f"[b,s,i]=selectStrongestBbox({lit(A)},"
                    f"{lit(scores.reshape(-1, 1))});"
                    f"[b2,s2,i2]=selectStrongestBbox({lit(A)},"
                    f"{lit(scores.reshape(-1, 1))},'RatioType',"
                    f"'Min','OverlapThreshold',0.3,"
                    f"'NumStrongest',3);")
            for key, ikey, ratio, t, num in (
                    ("b", "i", "Union", 0.5, math.inf),
                    ("b2", "i2", "Min", 0.3, 3)):
                kept = nms_ref(A, scores, ratio, t, num)
                cmp("nms", arr(e, key), A[kept])
                cmp("nms", arr(e, ikey),
                    np.array([k + 1 for k in kept], float)
                    .reshape(-1, 1))
            cmp("nms", arr(e, "s"),
                scores[nms_ref(A, scores, "Union", 0.5, math.inf)]
                .reshape(-1, 1))
            # NMS multiclass + rotated NMS
            labels = rng.integers(1, 4, size=len(A)).astype(float)
            rscores = rng.uniform(0, 1, size=len(R))
            e = run(f"[b,s,l,i]=selectStrongestBboxMulticlass("
                    f"{lit(A)},{lit(scores.reshape(-1, 1))},"
                    f"{lit(labels.reshape(-1, 1))},"
                    f"'OverlapThreshold',0.4);"
                    f"[rb,rs,ri]=selectStrongestBbox({lit(R)},"
                    f"{lit(rscores.reshape(-1, 1))});")
            kept = nms_ref(A, scores, "Union", 0.4, math.inf,
                           labels=labels)
            cmp("nms_mc", arr(e, "b"), A[kept])
            cmp("nms_mc", arr(e, "l"), labels[kept].reshape(-1, 1))
            cmp("nms_mc", arr(e, "i"),
                np.array([k + 1 for k in kept], float)
                .reshape(-1, 1))
            rkept = nms_ref(R, rscores, "Union", 0.5, math.inf)
            cmp("nms_mc", arr(e, "rb"), R[rkept])
            cmp("nms_mc", arr(e, "ri"),
                np.array([k + 1 for k in rkept], float)
                .reshape(-1, 1))

    bad = [
        "r=bboxOverlapRatio([0 0 10],[0 0 10 10]);",
        "r=bboxOverlapRatio([0 0 -10 10],[0 0 10 10]);",
        "r=bboxOverlapRatio([0 0 10 10],[0 0 10 0]);",
        "r=bboxOverlapRatio([0 0 10 10],[0 0 10 10],'Bogus');",
        "r=bboxOverlapRatio([0 0 10 10]);",
        "r=bboxOverlapRatio('x',[0 0 10 10]);",
        "p=bbox2points([0 0 10]);",
        "p=bbox2points([0 0 0 10]);",
        "p=bbox2points([0 0 10 10 30 40]);",
        "b=bboxresize([0 0 10 10],0);",
        "b=bboxresize([0 0 10 10],-2);",
        "b=bboxresize([0 0 10 10],[1 2 3]);",
        "b=bboxresize([0 0 10 10],[1 -2]);",
        "b=bboxcrop([0 0 10 10],[0 0 100]);",
        "b=bboxcrop([0 0 10 10],[0 0 -100 100]);",
        "b=bboxcrop([0 0 10 10],[0 0 100 100],"
        "'OverlapThreshold',0);",
        "b=bboxcrop([0 0 10 10],[0 0 100 100],"
        "'OverlapThreshold',1.5);",
        "b=bboxcrop([50 50 10 10 30],[0 0 100 100],"
        "'OverlapThreshold',0.5);",
        "b=bboxcrop([0 0 10 10],[0 0 100 100],'Bogus',1);",
        "[b,s,i]=selectStrongestBbox([0 0 10 10],[0.9;0.8]);",
        "[b,s,i]=selectStrongestBbox([0 0 10 10],0.9,"
        "'OverlapThreshold',1.5);",
        "[b,s,i]=selectStrongestBbox([0 0 10 10],0.9,"
        "'RatioType','Bogus');",
        "[b,s,i]=selectStrongestBbox([0 0 10 10],0.9,"
        "'NumStrongest',0);",
        "[b,s,i]=selectStrongestBbox([0 0 10 10],0.9,"
        "'NumStrongest',1.5);",
        "[b,s,l,i]=selectStrongestBboxMulticlass("
        "[0 0 10 10],[0.9],[1;2]);",
        "[b,s,l,i]=selectStrongestBboxMulticlass("
        "[0 0 10 10],0.9,'cat');",
        "r=bboxOverlapRatio([0 0 10 10],[0 0 10 10],'Union',1);",
        "b=bboxresize([0 0 10 10]);",
    ]
    for src in bad:
        invalid("invalid", src)

    tot_c = tot_e = tot_b = 0
    for sec in sorted(stats):
        c, e, b = stats[sec]
        print(f"{sec:14s} cases={c:5d} elements={e:7d} bad={b}")
        tot_c += c
        tot_e += e
        tot_b += b
    print(f"TOTAL cases={tot_c} elements={tot_e} bad={tot_b}")


if __name__ == "__main__":
    main()
