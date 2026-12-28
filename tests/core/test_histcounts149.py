#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 149 guard: histcounts Inf/NaN semantics and the
discretize 'categorical' form, seeded differential fuzz against
an independent reference written from the documented MathWorks
contract (explicit interval scan; no mr.py / ext logic reused).

Contract (MathWorks histcounts / discretize documentation):
- histcounts bins are [edges(i), edges(i+1)) except the last bin,
  which includes both edges. Edges must be strictly increasing
  and may explicitly include -Inf (first) and/or Inf (last);
  a NaN edge is invalid.
- histcounts ignores every NaN in x. It likewise ignores Inf and
  -Inf in x unless the bin edges explicitly specify Inf / -Inf
  as a bin edge: +Inf then falls in the last bin, -Inf in the
  first bin. Finite values outside [edges(1), edges(end)] are
  not counted. With explicit edges, x with no countable value
  (all NaN/Inf/outside, or empty) gives zero counts, not an error.
- Without explicit edges (auto / nbins / 'BinWidth') the edges
  are finite (Taraz: nbins = linspace over the finite min/max,
  a constant finite sample widened by 0.5 each side; BinWidth
  bins anchored on multiples of the width), so NaN and +/-Inf
  in x are ignored for both the edges and the counts.
- discretize(x, edgesOrNbins, 'categorical'[, catnames]) returns
  an ORDINAL categorical array, same shape as x, whose categories
  are catnames (one per bin, unique) or, by default, interval
  labels '[lo, hi)' with the last '[lo, hi]' ('IncludedEdge',
  'right' mirrors to '(lo, hi]' with the first '[lo, hi]').
  NaN and out-of-range elements are <undefined>; +/-Inf bins
  when the matching edge is +/-Inf, as in numeric discretize.
"""
import math
import random

import numpy as np

from mr import run_source, EvalError, CategoricalArray


def lit(v):
    if math.isnan(v):
        return "nan"
    if math.isinf(v):
        return "inf" if v > 0 else "-inf"
    return repr(float(v))


def vec(a):
    return "[" + " ".join(lit(v) for v in a) + "]"


def ref_bin(v, edges, incl="left"):
    """1-based bin of v by explicit interval scan, or None."""
    if math.isnan(v):
        return None
    k = len(edges) - 1
    for i in range(k):
        lo, hi = edges[i], edges[i + 1]
        if incl == "left":
            if (lo <= v < hi) or (i == k - 1 and lo <= v == hi):
                return i + 1
        else:
            if (lo < v <= hi) or (i == 0 and lo == v <= hi):
                return i + 1
    return None


def ref_counts(xs, edges):
    counts = [0.0] * (len(edges) - 1)
    for v in xs:
        b = ref_bin(v, edges, "left")
        if b is not None:
            counts[b - 1] += 1
    return counts


def fmt_edge(v):
    if math.isinf(v):
        return "Inf" if v > 0 else "-Inf"
    return f"{v:.15g}"


def ref_catnames(edges, incl="left"):
    names = []
    k = len(edges) - 1
    for i in range(k):
        lo, hi = fmt_edge(edges[i]), fmt_edge(edges[i + 1])
        if incl == "left":
            names.append(f"[{lo}, {hi}]" if i == k - 1
                         else f"[{lo}, {hi})")
        else:
            names.append(f"[{lo}, {hi}]" if i == 0
                         else f"({lo}, {hi}]")
    return names


mismatches = 0
cases = 0
examples = []


def note(ok, what):
    global mismatches
    if not ok:
        mismatches += 1
        if len(examples) < 8:
            examples.append(what)


def gen_edges(rng, trial):
    nb = rng.randint(1, 7)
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
        edges = [float(i - 2) for i in range(nb + 1)]
        if trial % 10 == 4:
            edges[0], edges[-1] = -math.inf, math.inf
    return edges


def gen_xs(rng, edges, n=40):
    xs = []
    for _ in range(n):
        u = rng.random()
        if u < 0.25:
            xs.append(rng.choice(edges))
        elif u < 0.45:
            xs.append(rng.choice([math.nan, math.inf, -math.inf]))
        elif u < 0.6:
            xs.append(rng.uniform(-15, 15))
        else:
            xs.append(rng.uniform(-10, 10))
    return xs


for seed in (149001, 149002):
    rng = random.Random(seed)
    # histcounts, explicit edges (positional and 'BinEdges')
    for trial in range(140):
        edges = gen_edges(rng, trial)
        xs = gen_xs(rng, edges)
        if trial % 3 == 2:
            src = (f"[n, e] = histcounts({vec(xs)}, "
                   f"'BinEdges', {vec(edges)});")
        else:
            src = f"[n, e] = histcounts({vec(xs)}, {vec(edges)});"
        cases += len(xs)
        try:
            env = run_source(src).env
            got = list(np.asarray(env["n"], dtype=float).ravel())
            got_e = list(np.asarray(env["e"], dtype=float).ravel())
            ok = got == ref_counts(xs, edges) and \
                len(got_e) == len(edges) and all(
                    (math.isinf(a) and math.isinf(b)
                     and (a > 0) == (b > 0)) or a == b
                    for a, b in zip(got_e, edges))
        except Exception as exc:  # noqa: BLE001 - counted below
            ok, got = False, repr(exc)
        note(ok, (src, got, ref_counts(xs, edges)))
    # histcounts, nbins / BinWidth / auto: nonfinite x ignored
    for trial in range(70):
        xs = [rng.uniform(-5, 5) for _ in range(30)] + \
            [math.nan, math.inf, -math.inf, math.inf]
        fin = [v for v in xs if math.isfinite(v)]
        mode = trial % 3
        if mode == 0:
            nb = rng.randint(1, 9)
            edges = list(np.linspace(min(fin), max(fin), nb + 1))
            src = f"[n, e] = histcounts({vec(xs)}, {nb});"
        elif mode == 1:
            w = rng.choice([0.5, 1.0, 2.5])
            src = (f"[n, e] = histcounts({vec(xs)}, "
                   f"'BinWidth', {w});")
            edges = None
        else:
            src = f"[n, e] = histcounts({vec(xs)});"
            edges = None
        cases += len(xs)
        try:
            env = run_source(src).env
            got = list(np.asarray(env["n"], dtype=float).ravel())
            got_e = list(np.asarray(env["e"], dtype=float).ravel())
            ok = all(math.isfinite(v) for v in got_e) and \
                got == ref_counts(xs, got_e)
            if edges is not None:
                ok = ok and np.allclose(got_e, edges)
        except Exception as exc:  # noqa: BLE001
            ok, got = False, repr(exc)
        note(ok, (src, got))
    # discretize 'categorical': named and default, both edges sides
    for trial in range(90):
        edges = gen_edges(rng, trial)
        xs = gen_xs(rng, edges, n=30)
        incl = "right" if trial % 2 else "left"
        nb = len(edges) - 1
        if trial % 3 == 0:
            cats = [f"cat{i + 1}" for i in range(nb)]
            cat_arg = ", {" + ",".join(f"'{c}'" for c in cats) + "}"
        else:
            cats = ref_catnames(edges, incl)
            cat_arg = ""
        src = (f"y = discretize({vec(xs)}, {vec(edges)}, "
               f"'categorical'{cat_arg}, "
               f"'IncludedEdge', '{incl}');")
        cases += len(xs)
        try:
            y = run_source(src).env["y"]
            want = [None if ref_bin(v, edges, incl) is None
                    else cats[ref_bin(v, edges, incl) - 1]
                    for v in xs]
            ok = isinstance(y, CategoricalArray) and y.ordinal \
                and list(y.cats) == cats \
                and y.data == [want]
            got = (type(y).__name__, getattr(y, "cats", None),
                   getattr(y, "data", None))
        except Exception as exc:  # noqa: BLE001
            ok, got = False, repr(exc)
        note(ok, (src, got))

# Specials, each counted as one case
specials = [
    # (source, var, expected counts or None for error)
    ("n = histcounts([inf -inf nan 0.5], [0 1]);", "n", [1.0]),
    ("n = histcounts([inf -inf nan 0.5], [-inf 0 1 inf]);", "n",
     [1.0, 1.0, 1.0]),
    ("n = histcounts([inf inf -inf], [-inf inf]);", "n", [3.0]),
    ("n = histcounts([inf -inf nan], [0 1 2]);", "n", [0.0, 0.0]),
    ("n = histcounts([], [0 1 2]);", "n", [0.0, 0.0]),
    ("n = histcounts([nan nan], [-inf inf]);", "n", [0.0]),
    ("[n, e] = histcounts([1 inf 2 -inf nan], 2);", "n", [1.0, 1.0]),
    ("n = histcounts([1 inf 2], 'BinWidth', 1);", "n", [1.0, 1.0]),
    ("n = histcounts([0.5; inf; 1.5; -inf], [0 1 2]);", "n",
     [1.0, 1.0]),
    ("n = histcounts([0.5 1.5; inf -inf], [-inf 1 inf]);", "n",
     [2.0, 2.0]),
    ("n = histcounts([1 2], [0 nan 3]);", "n", None),
    ("n = histcounts([1 2], [0 inf inf]);", "n", None),
    ("n = histcounts([1 2], [-inf -inf 3]);", "n", None),
    ("n = histcounts([1 2], [2 1]);", "n", None),
    ("n = histcounts([1+2i 2], [0 3]);", "n", None),
    ("n = histcounts([1 2], [0 1+1i 3]);", "n", None),
    ("n = histcounts([inf -inf], 2);", "n", None),
    ("n = histcounts([nan], 'BinWidth', 1);", "n", None),
]
for src, var, want in specials:
    cases += 1
    try:
        got = list(np.asarray(run_source(src).env[var],
                               dtype=float).ravel())
        ok = want is not None and got == want
    except EvalError:
        got, ok = "EvalError", want is None
    except Exception as exc:  # noqa: BLE001
        got, ok = repr(exc), False
    note(ok, (src, got, want))

cat_specials = [
    ("y = discretize([0.5 1.5 9 nan], [0 1 2], 'categorical', "
     "{'low','high'});",
     ("low", "high"), [["low", "high", None, None]]),
    ("y = discretize([-inf 0.5 inf], [-inf 0 1 inf], "
     "'categorical');",
     ("[-Inf, 0)", "[0, 1)", "[1, Inf]"),
     [["[-Inf, 0)", "[0, 1)", "[1, Inf]"]]),
    ("y = discretize([0 0.5 1], [0 1 2], 'categorical', "
     "'IncludedEdge', 'right');",
     ("[0, 1]", "(1, 2]"), [["[0, 1]", "[0, 1]", "[0, 1]"]]),
    ("[y, e] = discretize([0.5 1.5], 2, 'categorical', "
     "{'a','b'});",
     ("a", "b"), [["a", "b"]]),
    ("y = discretize([0.5 1.5; 2.5 nan], [0 1 2 3], "
     "'categorical', {'a','b','c'});",
     ("a", "b", "c"), [["a", "b"], ["c", None]]),
]
for src, cats, data in cat_specials:
    cases += 1
    try:
        y = run_source(src).env["y"]
        ok = isinstance(y, CategoricalArray) and y.ordinal \
            and tuple(y.cats) == cats and y.data == data
        got = (getattr(y, "cats", None), getattr(y, "data", None))
    except Exception as exc:  # noqa: BLE001
        ok, got = False, repr(exc)
    note(ok, (src, got, cats, data))

for bad in ("y = discretize([0.5], [0 1 2], 'categorical', {'a'});",
            "y = discretize([0.5], [0 1 2], 'categorical', "
            "{'a','a'});",
            "y = discretize([0.5], [0 1 2], 'categorical', "
            "{'a', 3});",
            "y = discretize([0.5], [0 1], 'ordinal');",
            "y = discretize([0.5], [0 inf inf]);",
            "y = discretize([0.5], [-inf -inf 1], 'categorical');",
            "y = discretize([0.5], [0 1], 'categorical', "
            "{'a'}, 'IncludedEdge', 'middle');"):
    cases += 1
    try:
        run_source(bad)
        note(False, (bad, "no error"))
    except EvalError:
        pass
    except Exception as exc:  # noqa: BLE001
        note(False, (bad, repr(exc)))

print(f"histcounts149: {cases} cases, {mismatches} mismatches")
for ex in examples:
    print("  mismatch:", ex)
assert mismatches == 0, mismatches
print("histcounts149: all tests passed")
