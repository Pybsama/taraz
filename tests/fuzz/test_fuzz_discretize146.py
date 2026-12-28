#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 146 guard: seeded differential fuzz of discretize /
discretize2 / histcounts against an independent MathWorks-contract
reference (explicit interval scan, no searchsorted).

Contract: bins are [e_i, e_{i+1}) with the last bin closed on both
ends; 'IncludedEdge','right' mirrors to (e_i, e_{i+1}] with the
first edge in bin 1. NaN and out-of-range -> NaN; +/-Inf bins when
an edge is +/-Inf. histcounts shares the left-included rule
(finite/NaN core only here: histcounts lives in mr.py and its
Inf-input/Inf-edge rejection is a reported, unfixed defect).
"""
import math
import random

import numpy as np

from mr import run_source, EvalError


def lit(v):
    if math.isnan(v):
        return "nan"
    if math.isinf(v):
        return "inf" if v > 0 else "-inf"
    return repr(float(v))


def vec(a):
    return "[" + " ".join(lit(v) for v in a) + "]"


def ref_bin(v, edges, incl="left"):
    if math.isnan(v):
        return math.nan
    k = len(edges) - 1
    for i in range(k):
        lo, hi = edges[i], edges[i + 1]
        if incl == "left":
            if (lo <= v < hi) or (i == k - 1 and lo <= v == hi):
                return i + 1
        else:
            if (lo < v <= hi) or (i == 0 and lo == v <= hi):
                return i + 1
    return math.nan


def same(a, b):
    return (math.isnan(a) and math.isnan(b)) or a == b


cases = 0
for seed in (146001, 146002):
    rng = random.Random(seed)
    # discretize, explicit edges (incl. Inf edges and integer ties)
    for trial in range(220):
        nb = rng.randint(1, 8)
        edges = []
        for v in sorted(rng.uniform(-10, 10) for _ in range(nb + 1)):
            if edges and v <= edges[-1] + 1e-6:
                v = edges[-1] + rng.uniform(0.01, 2)
            edges.append(v)
        regime = trial % 5
        if regime == 1:
            edges[0] = -math.inf
        elif regime == 2:
            edges[-1] = math.inf
        elif regime == 3:
            edges[0], edges[-1] = -math.inf, math.inf
        elif regime == 4:
            edges = [float(i) for i in range(nb + 1)]
        xs = []
        for _ in range(40):
            u = rng.random()
            if u < 0.3:
                xs.append(rng.choice(edges))
            elif u < 0.4:
                xs.append(rng.choice([math.nan, math.inf, -math.inf]))
            elif u < 0.5:
                xs.append(rng.uniform(-15, 15))
            else:
                xs.append(rng.uniform(-10, 10))
        incl = "right" if trial % 2 else "left"
        src = (f"b = discretize({vec(xs)}, {vec(edges)}, "
               f"'IncludedEdge', '{incl}');")
        got = np.asarray(run_source(src).env["b"], dtype=float).ravel()
        assert len(got) == len(xs), src
        for v, g in zip(xs, got):
            cases += 1
            assert same(float(g), ref_bin(v, edges, incl)), \
                (src, v, g, ref_bin(v, edges, incl))
    # discretize, nbins form (edges = linspace of finite min/max)
    for trial in range(80):
        xs = [rng.uniform(-5, 5) for _ in range(30)] + \
            [math.nan, math.inf, -math.inf]
        nb = rng.randint(1, 10)
        incl = "right" if trial % 2 else "left"
        fin = [v for v in xs if math.isfinite(v)]
        edges = list(np.linspace(min(fin), max(fin), nb + 1))
        src = (f"[b, e] = discretize({vec(xs)}, {nb}, "
               f"'IncludedEdge', '{incl}');")
        env = run_source(src).env
        assert np.allclose(np.asarray(env["e"], dtype=float).ravel(),
                           edges), src
        got = np.asarray(env["b"], dtype=float).ravel()
        for v, g in zip(xs, got):
            cases += 1
            assert same(float(g), ref_bin(v, edges, incl)), (src, v, g)
    # discretize2: bins vs returned edges, counts, withinSS from bins
    for trial in range(120):
        method = rng.choice(["uniform", "quantile", "jenks", "kmeans",
                             "fd", "scott", "sturges", "sqrt"])
        xs = [round(rng.uniform(0, 10), rng.choice([0, 1, 3]))
              for _ in range(25)] + [math.nan]
        incl = "right" if trial % 2 else "left"
        if method in ("fd", "scott", "sturges", "sqrt"):
            src = (f"[b, e, info] = discretize2({vec(xs)}, '{method}', "
                   f"'IncludedEdge', '{incl}');")
        else:
            src = (f"[b, e, info] = discretize2({vec(xs)}, '{method}', "
                   f"{rng.randint(1, 6)}, 'IncludedEdge', '{incl}');")
        env = run_source(src + " w = info.withinSS; "
                               "c = info.counts;").env
        b = np.asarray(env["b"], dtype=float).ravel()
        edges = list(np.asarray(env["e"], dtype=float).ravel())
        for v, g in zip(xs, b):
            cases += 1
            assert same(float(g), ref_bin(v, edges, incl)), \
                (src, v, g, edges)
        cref = [float(sum(1 for g in b if g == j))
                for j in range(1, len(edges))]
        assert list(np.asarray(env["c"], dtype=float).ravel()) == cref, \
            src
        wss = 0.0
        for j in range(1, len(edges)):
            seg = [v for v, g in zip(xs, b) if g == j]
            if seg:
                m = sum(seg) / len(seg)
                wss += sum((v - m) ** 2 for v in seg)
        wgot = float(np.asarray(env["w"], dtype=float).ravel()[0])
        assert abs(wgot - wss) <= 1e-6 * max(1.0, abs(wss)), \
            (src, wgot, wss)
    # histcounts explicit edges, finite/NaN core (mr.py)
    for trial in range(80):
        nb = rng.randint(1, 6)
        edges = sorted(rng.uniform(-5, 5) for _ in range(nb + 1))
        for i in range(1, len(edges)):
            if edges[i] <= edges[i - 1]:
                edges[i] = edges[i - 1] + 0.5
        xs = [rng.choice([rng.uniform(-7, 7), rng.choice(edges),
                          math.nan]) for _ in range(40)]
        src = f"[n, e] = histcounts({vec(xs)}, {vec(edges)});"
        n = np.asarray(run_source(src).env["n"], dtype=float).ravel()
        cref = [0.0] * (len(edges) - 1)
        for v in xs:
            cases += 1
            r = ref_bin(v, edges, "left")
            if not math.isnan(r):
                cref[int(r) - 1] += 1
        assert list(n) == cref, (src, list(n), cref)

# Regression specials (step 146 defects)
env = run_source("b = discretize([-inf 0.5 inf], [-inf 0 1 inf]);").env
assert list(np.asarray(env["b"], dtype=float).ravel()) == [1, 2, 3]
env = run_source("b = discretize([-inf 0.5 inf], [-inf 0 1 inf], "
                 "'IncludedEdge', 'right');").env
assert list(np.asarray(env["b"], dtype=float).ravel()) == [1, 2, 3]
env = run_source("b = discretize([0.5 3; -inf inf], [-inf 1 inf]);").env
assert np.asarray(env["b"]).shape == (2, 2)
assert list(np.asarray(env["b"], dtype=float).ravel()) == [1, 2, 1, 2]
# Inf against finite edges stays NaN; scalar / empty / constant
env = run_source("b = discretize([inf -inf], [0 1]);").env
assert np.isnan(np.asarray(env["b"], dtype=float)).all()
env = run_source("b = discretize(1.5, [0 1 2 3]);").env
assert float(np.asarray(env["b"], dtype=float).ravel()[0]) == 2
env = run_source("b = discretize([], [0 1 2]);").env
assert np.asarray(env["b"]).size == 0
env = run_source("[b, e] = discretize([5 5 5], 2);").env
assert list(np.asarray(env["e"], dtype=float).ravel()) == [4.5, 5, 5.5]
# withinSS under IncludedEdge right: bins [1 1 2] on [0 5 10] edges
# -> seg {0,5} SS 12.5, seg {10} SS 0
env = run_source("[b, e, info] = discretize2([0 5 10], 'uniform', 2, "
                 "'IncludedEdge', 'right'); w = info.withinSS;").env
assert float(np.asarray(env["w"], dtype=float).ravel()[0]) == 12.5

errs = 0
for bad in ("b = discretize([1 2], inf);",
            "b = discretize([1 2], nan);",
            "b = discretize([1+2i 2], [0 1 2 3]);",
            "b = discretize([0.5 1.5], [0 1+1i 2]);",
            "b = discretize([1 2], 2+1i);",
            "b = discretize2([1 2], 'uniform', inf);",
            "b = discretize2([1 2], 'uniform', nan);",
            "b = discretize2([1+2i 2], 'uniform', 2);"):
    try:
        run_source(bad)
    except EvalError:
        errs += 1
assert errs == 8, errs

print(f"fuzz discretize146: all tests passed ({cases} element cases, "
      "2 seeds)")
