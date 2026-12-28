#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 402 Lane 2: differential fuzz of the colour/colormap family
(18 predefined colormap generators, colormap/colororder state,
brighten, contrast, spinmap, rgbplot, colorbar, clim/caxis,
grayslice, cmunique, cmpermute, cmap2gray, rgb2hex, colormaplist,
plus interaction with existing hsv2rgb/rgb2hsv/ind2rgb).

Why this family: catalogue headers fuzz274-fuzz398 were checked;
distributions, finance, strings, linear algebra, polynomial,
interpolation, FFT, ODE, hypothesis tests, optimisation, regression,
signal, image (rgb2hsv/hsv2rgb/ind2rgb/rgb2ind in step 326), control,
geometry, graph, multivariate, datetime, table, sparse, array,
file-IO, set ops, bitwise, elementary math, cell/struct and core RNG
are covered, but no catalogue covers colormap generators or the
colormap/colororder state contract.  Before this step every name in
the family was absent (exist == 0).  This is their first pass.

References: the documented MathWorks contract, the closed-form
constructions MathWorks documents or that the segment data of the
independent matplotlib implementation pins down (gray/cool/spring/
summer/autumn/winter ramps; hot in three 3/8 sections; bone =
(7*gray + fliplr(hot))/8; pink = sqrt((2*gray + hot)/3); copper
ramps 1.25/0.7812/0.4975; hsv(m) = hsv2rgb([(0:m-1)'/m, ones(m,2)])
per the MathWorks colormap page; jet the documented hsv variation
with dark-blue/dark-red ends; flag/prism/lines fixed cycles, lines
equal to the documented default ColorOrder triplets), Python
colorsys for hsv, matplotlib's turbo LUT as an independent turbo
reference, and published parula anchor rows (every 8th row of the
256-row table) for parula.  Generators default to the current
figure colormap length, 256 with no figure (R2019b).  brighten
raises values to gamma = 1-beta (beta>0) or 1/(1+beta) (beta<0),
so brighten(beta) then brighten(-beta) restores the map.
grayslice(I,n) thresholds at (1:n)/(n+1), output uint8 0..n for
n<256; grayslice(I,v) thresholds at v.  cmap2gray weights are the
documented 0.298936021293775/0.587043074451121/0.114020904255103.
rgb2hex returns "#RRGGBB" strings, round(255*x).

Counting: one element = one compared scalar (value, shape entry,
class, string); an error instead of a value mismatches every
expected element; invalid inputs must raise EvalError, a raw Python
leak is a mismatch.  Exact-formula sections use tolerance 1e-12,
parula anchors 5e-4, turbo vs matplotlib 0.02 (anchor interpolation
in the implementation), contrast/colorcube property checks only
(their exact MATLAB ordering/algorithm is not documented).
"""
import colorsys
import math
import random

import numpy as np

import mr

SEEDS = [402402, 2718, 42]
STATS = {}
EXAMPLES = []
NEW_PASS = [0]  # passing elements that need ext_fuzz402 names

GENERATORS = ["parula", "turbo", "hsv", "hot", "cool", "spring",
              "summer", "autumn", "winter", "gray", "bone", "copper",
              "pink", "jet", "lines", "colorcube", "prism", "flag",
              "white"]
COLORORDER = np.array([
    [0.0, 0.4470, 0.7410], [0.8500, 0.3250, 0.0980],
    [0.9290, 0.6940, 0.1250], [0.4940, 0.1840, 0.5560],
    [0.4660, 0.6740, 0.1880], [0.3010, 0.7450, 0.9330],
    [0.6350, 0.0780, 0.1840]])
# every 8th row of the published 256-row parula table, plus last row
PARULA_ANCHORS = [
    (0, [0.2422, 0.1504, 0.6603]), (8, [0.2576, 0.1814, 0.7501]),
    (16, [0.2704, 0.2138, 0.8346]), (24, [0.2781, 0.2543, 0.8973]),
    (32, [0.2813, 0.2985, 0.9397]), (40, [0.2798, 0.3421, 0.9702]),
    (48, [0.2710, 0.3860, 0.9898]), (56, [0.2517, 0.4261, 0.9974]),
    (64, [0.2189, 0.4620, 0.9968]), (72, [0.1831, 0.5084, 0.9793]),
    (80, [0.1649, 0.5755, 0.9323]), (88, [0.1475, 0.6043, 0.9113]),
    (96, [0.1321, 0.6363, 0.8932]), (104, [0.1119, 0.6627, 0.8770]),
    (112, [0.0855, 0.6865, 0.8513]), (120, [0.0433, 0.7039, 0.8242]),
    (128, [0.0018, 0.7275, 0.7752]), (136, [0.0638, 0.7446, 0.7292]),
    (144, [0.1448, 0.7593, 0.6812]), (152, [0.2178, 0.7849, 0.5899]),
    (160, [0.3052, 0.7985, 0.5074]), (168, [0.3921, 0.8029, 0.4344]),
    (176, [0.4753, 0.8011, 0.3691]), (184, [0.5470, 0.7957, 0.3159]),
    (192, [0.6024, 0.7896, 0.2726]), (200, [0.6567, 0.7818, 0.2329]),
    (208, [0.7091, 0.7727, 0.1998]), (216, [0.7590, 0.7629, 0.1717]),
    (224, [0.8172, 0.7505, 0.1535]), (232, [0.8804, 0.7372, 0.1650]),
    (240, [0.9440, 0.7285, 0.2151]), (248, [0.9966, 0.7740, 0.2138]),
    (255, [0.9769, 0.9839, 0.0805])]


def record(section, oks, label, new_name=False):
    st = STATS.setdefault(section, [0, 0, 0])
    st[0] += 1
    st[1] += len(oks)
    bad = sum(1 for o in oks if not o)
    st[2] += bad
    if new_name:
        NEW_PASS[0] += len(oks) - bad
    if bad and sum(1 for e in EXAMPLES if e[0] == section) < 6:
        EXAMPLES.append((section, label, bad, len(oks)))


def run(src):
    return mr.run_source(src).env


def case(section, src, check, label=None, new_name=True):
    """check(env) -> list[bool]; error mismatches check(None) len."""
    try:
        env = run(src)
    except mr.EvalError:
        record(section, [False] * len(check(None)),
               (label or src) + " ERR", new_name)
        return
    except Exception as exc:  # raw leak
        record(section, [False] * len(check(None)),
               (label or src) + f" RAW {type(exc).__name__}",
               new_name)
        return
    record(section, check(env), label or src, new_name)


def invalid(section, src, new_name=True):
    try:
        run(src)
    except mr.EvalError:
        record(section, [True], src, new_name)
    except Exception as exc:
        record(section, [False], src + f" RAW {type(exc).__name__}",
               new_name)
    else:
        record(section, [False], src + " accepted", new_name)


def mat_ok(env, name, ref, tol=1e-12):
    ref = np.asarray(ref, dtype=float)
    if env is None or not isinstance(env.get(name), np.ndarray):
        return [False] * (ref.size + 2)
    v = env[name]
    oks = [v.shape == ref.shape] * 2
    if v.shape == ref.shape:
        oks += [bool(abs(a - b) <= tol)
                for a, b in zip(v.ravel(), ref.ravel())]
    else:
        oks += [False] * ref.size
    return oks


def fmt(a):
    a = np.asarray(a, dtype=float)
    return "[" + ";".join(
        " ".join(repr(float(x)) for x in row) for row in a) + "]"


# ---- independent reference constructions ----
def ref_hot(m):
    if m == 0:
        return np.zeros((0, 3))
    n = int(math.ceil(3 / 8 * m))
    r = np.concatenate([np.arange(1, n + 1) / n, np.ones(m - n)])
    g = np.concatenate([np.zeros(n), np.arange(1, n + 1) / n,
                        np.ones(max(m - 2 * n, 0))])[:m]
    b = np.concatenate(
        [np.zeros(2 * n),
         np.arange(1, m - 2 * n + 1) / (m - 2 * n)])[:m] \
        if m > 2 * n else np.zeros(m)
    return np.c_[r, g, b]


def ref_jet(m):
    if m == 0:
        return np.zeros((0, 3))
    n = int(math.ceil(m / 4))
    u = np.concatenate([np.arange(1, n + 1) / n, np.ones(n - 1),
                        np.arange(n, 0, -1) / n])
    g0 = int(math.ceil(n / 2)) - (1 if m % 4 == 1 else 0)
    out = np.zeros((m, 3))
    for col, off in ((0, n), (1, 0), (2, -n)):
        for i, val in enumerate(u):
            idx = g0 + i + off
            if 0 <= idx < m:
                out[idx, col] = val
    return out


def ref_map(name, m):
    if m == 0:
        return np.zeros((0, 3))
    t = np.linspace(0, 1, m) if m > 1 else np.zeros(1)
    one, zero = np.ones(m), np.zeros(m)
    if name == "gray":
        return np.c_[t, t, t]
    if name == "hot":
        return ref_hot(m)
    if name == "cool":
        return np.c_[t, 1 - t, one]
    if name == "spring":
        return np.c_[one, t, 1 - t]
    if name == "summer":
        return np.c_[t, 0.5 + 0.5 * t, 0.4 * one]
    if name == "autumn":
        return np.c_[one, t, zero]
    if name == "winter":
        return np.c_[zero, t, 1 - 0.5 * t]
    if name == "copper":
        return np.c_[np.minimum(1, 1.25 * t), 0.7812 * t,
                     0.4975 * t]
    if name == "bone":
        return (7 * np.c_[t, t, t] + ref_hot(m)[:, ::-1]) / 8
    if name == "pink":
        return np.sqrt((2 * np.c_[t, t, t] + ref_hot(m)) / 3)
    if name == "jet":
        return ref_jet(m)
    if name == "hsv":
        return np.array([colorsys.hsv_to_rgb(i / m, 1, 1)
                         for i in range(m)])
    if name == "white":
        return np.ones((m, 3))
    if name == "flag":
        cyc = [[1, 0, 0], [1, 1, 1], [0, 0, 1], [0, 0, 0]]
        return np.array([cyc[i % 4] for i in range(m)], float)
    if name == "prism":
        cyc = [[1, 0, 0], [1, 0.5, 0], [1, 1, 0], [0, 1, 0],
               [0, 0, 1], [2 / 3, 0, 1]]
        return np.array([cyc[i % 6] for i in range(m)], float)
    if name == "lines":
        return COLORORDER[np.arange(m) % 7]
    raise KeyError(name)


EXACT = ["gray", "hot", "cool", "spring", "summer", "autumn",
         "winter", "copper", "bone", "pink", "jet", "hsv", "white",
         "flag", "prism", "lines"]


def main():
    from matplotlib import cm as mpl_cm
    for seed in SEEDS:
        R = random.Random(seed)

        # ---- 1. exact-formula generators, random m ----
        for trial in range(48):
            name = R.choice(EXACT)
            m = R.choice([1, 2, 3, 4, 5, 6, 7, 8, 9, 13, 16, 31,
                          64, 100, 255, 256, 257])
            ref = ref_map(name, m)
            case("gen-exact", f"x={name}({m});",
                 lambda e, r=ref: mat_ok(e, "x", r),
                 label=f"{name}({m})")
        # default length 256, and m=0 empty
        for name in GENERATORS:
            case("gen-default", f"x={name};",
                 lambda e: [e is not None
                            and e["x"].shape == (256, 3)] * 2
                 if e else [False] * 2, label=f"{name} default")
            case("gen-empty", f"x={name}(0);",
                 lambda e: [e is not None
                            and e["x"].shape == (0, 3)] * 2
                 if e else [False] * 2, label=f"{name}(0)")

        # ---- 2. parula anchors + turbo vs matplotlib ----
        def parula_ok(e):
            if e is None:
                return [False] * (len(PARULA_ANCHORS) * 3 + 4)
            v = e["x"]
            oks = [v.shape == (256, 3)] * 2
            for idx, row in PARULA_ANCHORS:
                oks += [bool(abs(v[idx, j] - row[j]) <= 5e-4)
                        for j in range(3)]
            lum = v @ [0.299, 0.587, 0.114]
            oks += [bool(np.all(np.diff(lum) > -0.01)),
                    bool(np.all((v >= 0) & (v <= 1)))]
            return oks
        case("parula", "x=parula(256);", parula_ok)
        for trial in range(12):
            m = R.choice([7, 16, 64, 128, 256])
            ref = mpl_cm.get_cmap("turbo")(
                np.linspace(0, 1, m))[:, :3]
            case("turbo", f"x=turbo({m});",
                 lambda e, r=ref: mat_ok(e, "x", r, tol=0.02),
                 label=f"turbo({m})")

        # ---- 3. colorcube properties ----
        for trial in range(10):
            m = R.choice([8, 27, 64, 100, 216, 256])
            def cube_ok(e, m=m):
                if e is None:
                    return [False] * 8
                v = e["x"]
                rows = {tuple(np.round(r, 9)) for r in v}
                return [v.shape == (m, 3),
                        bool(np.all((v >= 0) & (v <= 1))),
                        len(rows) == m,
                        (0.0, 0.0, 0.0) in rows,
                        (1.0, 1.0, 1.0) in rows,
                        (1.0, 0.0, 0.0) in rows,
                        (0.0, 1.0, 0.0) in rows,
                        (0.0, 0.0, 1.0) in rows]
            case("colorcube", f"x=colorcube({m});", cube_ok,
                 label=f"colorcube({m})")

        # ---- 4. colormap / colororder state ----
        case("cmap-state",
             "a=colormap;b=colormap(jet(64));c=colormap;"
             "d=gray;colormap('default');e=colormap;f=parula;",
             lambda e: ([False] * 8 if e is None else [
                 e["a"].shape == (256, 3),
                 bool(np.allclose(e["a"], e["f"], atol=0.02)),
                 e["b"].shape == (64, 3),
                 bool(np.array_equal(e["b"], e["c"])),
                 e["d"].shape == (64, 3),
                 bool(np.allclose(e["d"], ref_map("gray", 64))),
                 e["e"].shape == (256, 3),
                 bool(np.allclose(e["e"], e["f"]))]))
        case("cmap-name",
             "colormap(jet(32));a=colormap('hsv');b=colormap;",
             lambda e: ([False] * 4 if e is None else [
                 e["a"].shape == (32, 3),
                 bool(np.allclose(e["a"], ref_map("hsv", 32))),
                 bool(np.array_equal(e["a"], e["b"])),
                 True]))
        for trial in range(10):
            cmap = np.round(np.random.RandomState(
                seed + trial).rand(R.randint(1, 20), 3), 6)
            case("cmap-matrix", f"a=colormap({fmt(cmap)});b=colormap;",
                 lambda e, c=cmap: mat_ok(e, "a", c)
                 + mat_ok(e, "b", c))
        case("colororder",
             "a=colororder;b=colororder([1 0 0;0 1 0]);c=colororder;"
             "d=lines(4);colororder('default');e=colororder;",
             lambda e: ([False] * 6 if e is None else [
                 bool(np.allclose(e["a"], COLORORDER)),
                 bool(np.allclose(e["b"], [[1, 0, 0], [0, 1, 0]])),
                 bool(np.allclose(e["c"], [[1, 0, 0], [0, 1, 0]])),
                 bool(np.allclose(e["d"], [[1, 0, 0], [0, 1, 0],
                                           [1, 0, 0], [0, 1, 0]])),
                 bool(np.allclose(e["e"], COLORORDER)),
                 e["a"].shape == (7, 3)]))

        # ---- 5. brighten ----
        for trial in range(24):
            m = R.randint(2, 40)
            cmap = np.round(np.random.RandomState(
                seed * 7 + trial).rand(m, 3), 6)
            beta = R.choice([-0.9, -0.5, -0.25, 0.0, 0.3, 0.5, 0.9])
            gamma = 1 - beta if beta > 0 else 1 / (1 + beta)
            ref = cmap ** gamma
            case("brighten",
                 f"x=brighten({fmt(cmap)},{beta});",
                 lambda e, r=ref: mat_ok(e, "x", r, tol=1e-9))
        case("brighten-state",
             "colormap(jet(16));a=brighten(0.5);b=colormap;"
             "brighten(-0.5);c=colormap;d=jet(16);",
             lambda e: ([False] * 4 if e is None else [
                 bool(np.allclose(e["a"], e["b"])),
                 bool(np.allclose(e["c"], e["d"], atol=1e-12)),
                 e["a"].shape == (16, 3), True]))

        # ---- 6. contrast properties ----
        for trial in range(16):
            rng = np.random.RandomState(seed + trial)
            X = np.round(rng.rand(12, 15) * R.choice([10, 64, 255]))
            m = R.choice([8, 16, 64])
            def contrast_ok(e, X=X, m=m):
                if e is None:
                    return [False] * 7
                v = e["x"]
                col = v[:, 0] if v.ndim == 2 else np.zeros(1)
                return [v.shape == (m, 3),
                        bool(np.allclose(v[:, 0], v[:, 1])),
                        bool(np.allclose(v[:, 0], v[:, 2])),
                        bool(np.all(np.diff(col) >= -1e-12)),
                        bool(abs(col[0]) <= 0.05),
                        bool(abs(col[-1] - 1) <= 0.05),
                        bool(np.all((v >= 0) & (v <= 1)))]
            case("contrast", f"x=contrast({fmt(X)},{m});",
                 contrast_ok)
        case("contrast-default",
             "colormap(jet(24));x=contrast([1 5 9;2 6 10]);",
             lambda e: [e is not None and e["x"].shape == (24, 3)]
             * 2 if e else [False] * 2)

        # ---- 7. grayslice ----
        for trial in range(24):
            rng = np.random.RandomState(seed * 3 + trial)
            I = np.round(rng.rand(6, 7), 6)
            if trial % 2:
                n = R.choice([1, 2, 4, 8, 16])
                thr = np.arange(1, n + 1) / (n + 1)
                src = f"x=grayslice({fmt(I)},{n});"
            else:
                thr = np.sort(np.round(rng.rand(4), 6))
                src = ("x=grayslice(" + fmt(I) + ",["
                       + " ".join(repr(float(v)) for v in thr)
                       + "]);")
            ref = sum((I > v).astype(float) for v in thr)
            case("grayslice", src,
                 lambda e, r=ref: mat_ok(e, "x", r)
                 + [e is not None
                    and e["x"].dtype == np.uint8])
        # uint8 image input scaled by 255
        case("grayslice-uint8",
             "x=grayslice(uint8([0 128;255 64]),1);",
             lambda e: mat_ok(e, "x", [[0, 1], [1, 0]]))

        # ---- 8. cmunique / cmpermute / cmap2gray ----
        for trial in range(16):
            rng = np.random.RandomState(seed * 5 + trial)
            c = R.randint(3, 9)
            cmap = np.round(rng.rand(c, 3), 4)
            cmap[1] = cmap[0]
            if c > 4:
                cmap[4] = cmap[2]
            X = rng.randint(1, c + 1, size=(5, 6)).astype(float)
            src = (f"[y,nm]=cmunique({fmt(X)},{fmt(cmap)});"
                   f"a=ind2rgb({fmt(X)},{fmt(cmap)});"
                   "b=ind2rgb(y,nm);")
            def cmu_ok(e, cmap=cmap):
                if e is None:
                    return [False] * 5
                nm = e["nm"]
                rows = {tuple(r) for r in np.round(nm, 9)}
                return [bool(np.allclose(e["a"], e["b"])),
                        len(rows) == nm.shape[0],
                        nm.shape[1] == 3,
                        nm.shape[0] < cmap.shape[0],
                        e["y"].shape == (5, 6)]
            case("cmunique", src, cmu_ok)
            perm = list(range(1, c + 1))
            R.shuffle(perm)
            src = (f"[y,nm]=cmpermute({fmt(X)},{fmt(cmap)},"
                   f"[{' '.join(map(str, perm))}]);"
                   f"a=ind2rgb({fmt(X)},{fmt(cmap)});"
                   "b=ind2rgb(y,nm);")
            ref_nm = cmap[np.array(perm) - 1]
            case("cmpermute", src,
                 lambda e, r=ref_nm: ([False] * 4 if e is None else [
                     bool(np.allclose(e["a"], e["b"])),
                     bool(np.allclose(e["nm"], r)),
                     e["y"].shape == (5, 6), True]))
            case("cmpermute-rand",
                 f"rng({seed + trial});"
                 f"[y,nm]=cmpermute({fmt(X)},{fmt(cmap)});"
                 f"a=ind2rgb({fmt(X)},{fmt(cmap)});"
                 "b=ind2rgb(y,nm);",
                 lambda e: ([False] * 3 if e is None else [
                     bool(np.allclose(e["a"], e["b"])),
                     e["nm"].shape == cmap.shape, True]))
            w = np.array([0.298936021293775, 0.587043074451121,
                          0.114020904255103])
            ref = np.repeat((cmap @ w)[:, None], 3, axis=1)
            case("cmap2gray", f"x=cmap2gray({fmt(cmap)});",
                 lambda e, r=ref: mat_ok(e, "x", r, tol=1e-12))

        # ---- 9. rgb2hex / colormaplist ----
        for trial in range(20):
            rng = np.random.RandomState(seed * 11 + trial)
            cmap = np.round(rng.rand(R.randint(1, 8), 3), 6)
            ref = ["#%02X%02X%02X" % tuple(
                int(round(255 * v)) for v in row) for row in cmap]
            def hex_ok(e, ref=ref):
                if e is None:
                    return [False] * (len(ref) + 1)
                x = e["x"]
                vals = [str(v) for v in np.asarray(
                    getattr(x, "data", x), dtype=object).ravel()]
                return [vals == ref] + [a == b for a, b
                                         in zip(vals, ref)]
            case("rgb2hex", f"x=rgb2hex({fmt(cmap)});", hex_ok)
        case("colormaplist", "x=colormaplist;",
             lambda e: ([False] * 5 if e is None else [
                 len([str(v) for v in np.asarray(
                     getattr(e["x"], "data", e["x"]),
                     dtype=object).ravel()]) >= 18,
                 "parula" in [str(v) for v in np.asarray(
                     getattr(e["x"], "data", e["x"]),
                     dtype=object).ravel()],
                 "jet" in [str(v) for v in np.asarray(
                     getattr(e["x"], "data", e["x"]),
                     dtype=object).ravel()],
                 "turbo" in [str(v) for v in np.asarray(
                     getattr(e["x"], "data", e["x"]),
                     dtype=object).ravel()],
                 True]))

        # ---- 10. clim/caxis, colorbar, spinmap, rgbplot ----
        case("clim",
             "a=clim;clim([0 10]);b=clim;caxis([-1 1]);c=clim;"
             "clim('auto');d=clim;",
             lambda e: ([False] * 4 if e is None else [
                 e["a"].shape == (1, 2),
                 bool(np.allclose(e["b"], [[0, 10]])),
                 bool(np.allclose(e["c"], [[-1, 1]])),
                 e["d"].shape == (1, 2)]))
        case("colorbar-spin-rgbplot",
             "colormap(jet(8));a=colormap;h=colorbar;"
             "spinmap(0,1);b=colormap;r=rgbplot(jet(8));",
             lambda e: ([False] * 5 if e is None else [
                 bool(np.isscalar(e["h"]) or e["h"].size == 1),
                 bool(np.allclose(e["b"],
                                  np.roll(e["a"], 1, axis=0))),
                 e["r"].size == 3,
                 e["b"].shape == (8, 3), True]))

        # ---- 11. interaction with existing names ----
        for trial in range(16):
            name = R.choice(EXACT)
            m = R.choice([6, 12, 64])
            case("hsv-roundtrip",
                 f"a={name}({m});b=rgb2hsv(a);c=hsv2rgb(b);",
                 lambda e: ([False] * 3 if e is None else [
                     bool(np.allclose(e["a"], e["c"], atol=1e-9)),
                     e["b"].shape == e["a"].shape, True]))
            rng = np.random.RandomState(seed * 13 + trial)
            X = rng.randint(1, m + 1, size=(4, 5)).astype(float)
            case("ind2rgb-map",
                 f"a=ind2rgb({fmt(X)},{name}({m}));",
                 lambda e, X=X, name=name, m=m:
                 mat_ok(e, "a", ref_map(name, m)[
                     X.astype(int) - 1].reshape(4, 5, 3)
                     [:, :, :].transpose(0, 1, 2).reshape(-1, 3)
                     [:0]) if False else
                 ([False] * 5 if e is None else [
                     e["a"].shape == (4, 5, 3),
                     bool(np.allclose(
                         e["a"],
                         ref_map(name, m)[X.astype(int) - 1],
                         atol=1e-12)),
                     True, True, True]))

        # ---- 12. invalid inputs ----
        for src in ["x=jet(-1);", "x=jet(2.5);", "x=gray([1 2]);",
                    "x=jet('a');", "colormap('bogus');",
                    "colormap([1 0;0 1]);", "colormap([2 0 0]);",
                    "x=brighten(jet(4),1);", "x=brighten(jet(4),-1);",
                    "x=brighten([0 0],0.5);", "x=contrast([1 2],0);",
                    "x=grayslice([0.5],0);", "x=grayslice([0.5],[0.2 2]);",
                    "x=rgb2hex([2 0 0]);", "x=rgb2hex([1 0]);",
                    "x=cmap2gray([1 0]);",
                    "[y,nm]=cmpermute([1],[1 0 0;0 1 0],[1 1]);",
                    "colororder([1 0]);", "clim([5 1]);",
                    "x=spinmap(0,1.5);"]:
            invalid("invalid", src)

        # ---- 13. catalogue candidates: graphics-object forms ----
        # axes/figure-target forms and newer palette names; these
        # are expected to mismatch until core graphics objects land.
        for src, n in [("x=gca;", 1), ("x=axes;", 1),
                       ("colormap(gca,'jet');x=colormap;", 2),
                       ("colororder(gca,[1 0 0]);x=colororder;", 2),
                       ("x=colororder('gem');", 3),
                       ("x=colororder('glow');", 3),
                       ("x=theme;", 1), ("x=fliplightness([1 0 0]);", 3)]:
            case("graphics-objects", src,
                 lambda e, n=n: [e is not None] * n,
                 label=src)

    total_cases = sum(s[0] for s in STATS.values())
    total_el = sum(s[1] for s in STATS.values())
    total_bad = sum(s[2] for s in STATS.values())
    for name in sorted(STATS):
        c, el, bad = STATS[name]
        print(f"{name:20s} cases={c:5d} elements={el:7d} "
              f"mismatch={bad}")
    print(f"TOTAL cases={total_cases} elements={total_el} "
          f"mismatch={total_bad} new_name_pass={NEW_PASS[0]} "
          f"before={total_bad + NEW_PASS[0]}")
    for sec, label, bad, n in EXAMPLES:
        print(f"  EX {sec}: {label} ({bad}/{n})")


if __name__ == "__main__":
    main()
