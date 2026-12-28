#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 194 (Lane 2): accumarray differential fuzz.

Reference written from the documented MathWorks/Octave contract,
independent of mr.py's implementation:
  - subs rows are subscripts, one column per output dimension
    (a row vector subs is ONE multi-dimensional subscript);
    cell subs is one vector per dimension.
  - val is a scalar (reused) or a vector with one element per
    subs row; fun receives each group's values as a column
    vector in input order and returns a scalar, or a 1x1 cell
    giving a cell result (empty bins then hold [] unless a
    fillval is given).
  - sz is a row vector with one element per subs column, except
    one-column subs where sz may be [n 1] or [1 n] and the
    subscripts are linear indices into that vector.
  - empty bins take fillval (default 0), except @min/@max whose
    default fill is 0 when every val is non-positive /
    non-negative respectively, NaN otherwise (logical val:
    false for @min, true for @max, logical result).
  - min/max omit NaN; complex min/max order by magnitude, then
    phase.  Trailing singleton dimensions do not exist in the
    output size.  issparse gives a sparse result and requires
    fillval 0 and at most 2 dimensions.

Excluded as unverified/ambiguous: scalar sz, sz longer than the
subs column count (trailing ones), fun given as a char name
(Taraz extension), char/cell val, extreme-cancellation sums
(MATLAB summation order is not fsum), mean of overflow-scale
values, issparse numeric values other than 0/1.
"""
import math
import random
import sys
from collections import Counter, defaultdict

import numpy as np

import mr

MISM = []
COUNTS = Counter()
CLASS_N = Counter()


def fmt(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, complex):
        return f"({fmt(v.real)}+{fmt(v.imag)}*1i)"
    if isinstance(v, float):
        if math.isnan(v):
            return "NaN"
        if math.isinf(v):
            return "Inf" if v > 0 else "-Inf"
        return repr(v)
    return repr(v)


def matvec(vals, row=False):
    sep = " " if row else ";"
    return "[" + sep.join(fmt(v) for v in vals) + "]"


def trim(shape):
    shape = list(shape)
    while len(shape) > 2 and shape[-1] == 1:
        shape.pop()
    return tuple(shape)


# ---- reference -------------------------------------------------
def ref_fun(name, vals):
    if name == "sum":
        return sum(vals)
    if name == "mean":
        return sum(vals) / len(vals)
    if name == "prod":
        out = vals[0]
        for v in vals[1:]:
            out = out * v
        return out
    if name in ("min", "max"):
        keep = [v for v in vals
                if not (isinstance(v, complex)
                        and (math.isnan(v.real) or math.isnan(v.imag)))
                and not (isinstance(v, float) and math.isnan(v))]
        if not keep:
            return float("nan")
        if any(isinstance(v, complex) for v in keep):
            key = lambda z: (abs(z), math.atan2(z.imag, z.real))
        else:
            key = lambda z: z
        return (min if name == "min" else max)(keep, key=key)
    if name == "custom2":
        return sum(vals) * 2 - len(vals)
    if name == "first":
        return vals[0]
    if name == "last":
        return vals[-1]
    if name == "count":
        return float(len(vals))
    if name == "range":
        return max(vals) - min(vals)
    raise AssertionError(name)


FUN_SRC = {
    "sum": "@sum", "mean": "@mean", "min": "@min", "max": "@max",
    "prod": "@prod", "custom2": "@(v) sum(v)*2-numel(v)",
    "first": "@(v) v(1)", "last": "@(v) v(end)",
    "count": "@(v) numel(v)", "range": "@(v) max(v)-min(v)",
    "cell": "@(v) {v}", "cell_sum": "@(v) {sum(v)}",
}


def reference(rows, vals, sz, fun, fill, sparse):
    """rows: list of subscript tuples; vals: list (already
    broadcast); fill: None = default.  Returns (kind, shape,
    flat column-major values, dtype-kind)."""
    nd = len(rows[0]) if rows else (len(sz) if sz else 1)
    linear = False
    if sz is None:
        shape = [max((r[d] for r in rows), default=0)
                 for d in range(nd)]
        if nd == 1:
            shape = [shape[0], 1]
    elif nd == 1 and len(sz) == 2:
        shape = list(sz)
        linear = True
    else:
        shape = list(sz)
    groups = {}
    for r, v in zip(rows, vals):
        groups.setdefault(r, []).append(v)
    cell_mode = fun in ("cell", "cell_sum")
    logical = vals and all(isinstance(v, bool) for v in vals)
    if fill is not None:
        fillv = fill
    elif cell_mode:
        fillv = None  # empty cell
    elif fun in ("min", "max") and logical:
        fillv = False if fun == "min" else True
    elif fun in ("min", "max") and vals:
        if any(isinstance(v, complex) for v in vals):
            fillv = float("nan")
        elif fun == "min" and all(v <= 0 for v in vals):
            fillv = 0.0
        elif fun == "max" and all(v >= 0 for v in vals):
            fillv = 0.0
        else:
            fillv = float("nan")
    else:
        fillv = 0.0
    results = {}
    for r, g in groups.items():
        if fun == "cell":
            results[r] = ("col", list(g))
        elif fun == "cell_sum":
            results[r] = ("scalar", sum(g))
        else:
            results[r] = ref_fun(fun or "sum", g)
    shape_t = trim(shape)
    total = 1
    for s in shape_t:
        total *= s
    flat = [fillv] * total

    def lin_index(r):
        if linear:
            return r[0] - 1
        idx, stride = 0, 1
        for d in range(len(r)):
            idx += (r[d] - 1) * stride
            stride *= shape[d]
        return idx

    for r, v in results.items():
        flat[lin_index(r)] = v
    if cell_mode:
        return ("cell", shape_t, flat, None)
    if logical and fun in ("min", "max") \
            and isinstance(fillv, bool):
        kind = "bool"
    elif any(isinstance(v, complex) for v in flat):
        kind = "complex"
    else:
        kind = "float"
    return ("sparse" if sparse else "dense", shape_t, flat, kind)


def val_eq(a, b):
    if isinstance(a, complex) or isinstance(b, complex):
        a, b = complex(a), complex(b)
        return val_eq(a.real, b.real) and val_eq(a.imag, b.imag)
    a, b = float(a), float(b)
    if math.isnan(a) or math.isnan(b):
        return math.isnan(a) and math.isnan(b)
    return a == b


def check(cls, src, expected):
    """expected: reference tuple, or 'error'."""
    CLASS_N[cls] += 1
    try:
        got = mr.run_source(src).env["x"]
    except mr.EvalError as e:
        if expected != "error":
            MISM.append((cls, src, f"EvalError: {e}"))
        return
    except Exception as e:  # crash: never the contract
        MISM.append((cls, src, f"CRASH {type(e).__name__}: {e}"))
        return
    if expected == "error":
        MISM.append((cls, src, f"no error, got "
                               f"{type(got).__name__} "
                               f"{getattr(got, 'shape', '')}"))
        return
    kind, shape, flat, dkind = expected
    if kind == "cell":
        if not isinstance(got, mr.CellArray):
            MISM.append((cls, src, f"not cell: {type(got).__name__}"))
            return
        if tuple(got.shape) != shape:
            MISM.append((cls, src, f"cell shape {got.shape} != {shape}"))
            return
        cells = got.flat_column_major()
        for c, e in zip(cells, flat):
            if e is None:
                ok = isinstance(c, np.ndarray) and c.size == 0
            elif isinstance(e, tuple) and e[0] == "col":
                ok = (isinstance(c, np.ndarray)
                      and c.shape == (len(e[1]), 1)
                      and all(val_eq(a, b) for a, b in
                              zip(c.ravel(), e[1])))
            elif isinstance(e, tuple):
                ok = (isinstance(c, np.ndarray) and c.size == 1
                      and val_eq(c.ravel()[0], e[1]))
            else:
                ok = val_eq(c, e) if np.isscalar(c) else (
                    isinstance(c, np.ndarray) and c.size == 1
                    and val_eq(c.ravel()[0], e))
            if not ok:
                MISM.append((cls, src, f"cell content {c!r} != {e!r}"))
                return
        return
    if kind == "sparse":
        if not isinstance(got, mr.SparseArray):
            MISM.append((cls, src, f"not sparse: {type(got).__name__}"))
            return
        arr = np.asarray(got.full())
    else:
        if isinstance(got, mr.SparseArray) or \
                not isinstance(got, np.ndarray):
            MISM.append((cls, src, f"not dense: {type(got).__name__}"))
            return
        arr = got
    if tuple(arr.shape) != shape:
        MISM.append((cls, src, f"shape {arr.shape} != {shape}"))
        return
    if dkind == "bool" and arr.dtype != bool:
        MISM.append((cls, src, f"dtype {arr.dtype} != logical"))
        return
    got_flat = arr.ravel(order="F")
    for a, b in zip(got_flat, flat):
        if not val_eq(a, b):
            MISM.append((cls, src,
                         f"values {got_flat.tolist()} != {flat}"))
            return


def build_src(subs_src, val_src, sz=None, fun=None, fill="ABSENT",
              sparse=None):
    parts = [subs_src, val_src]
    if sz is not None or fun is not None or fill != "ABSENT" \
            or sparse is not None:
        parts.append("[]" if sz is None else matvec(sz, row=True))
    if fun is not None or fill != "ABSENT" or sparse is not None:
        parts.append("[]" if fun is None else FUN_SRC[fun])
    if fill != "ABSENT" or sparse is not None:
        parts.append("[]" if fill is None or fill == "ABSENT"
                     else fmt(fill) if not isinstance(fill, str)
                     else fill)
    if sparse is not None:
        parts.append("true" if sparse else "false")
    return "x = accumarray(" + ", ".join(parts) + ");"


def gen_case(rng, cls):
    nd = {"core_1d": 1, "core_2d": 2, "core_nd": rng.choice([3, 3, 4]),
          "cell_subs": rng.choice([1, 2, 3]),
          "sz_forms": rng.choice([1, 2, 3]),
          "fun_handles": rng.choice([1, 2]),
          "fillval": rng.choice([1, 2]),
          "sparse": rng.choice([1, 2]),
          "nan_inf": rng.choice([1, 2]),
          "complex": rng.choice([1, 2]),
          "logical": 1, "custom": rng.choice([1, 2])}[cls]
    n = rng.randint(2 if nd >= 2 else 1, 9)
    hi = [rng.randint(1, 4) for _ in range(nd)]
    rows = [tuple(rng.randint(1, hi[d]) for d in range(nd))
            for _ in range(n)]
    scalar_val = rng.random() < 0.25
    if cls == "logical":
        vals = [rng.random() < 0.5 for _ in range(n)]
    elif cls == "complex":
        vals = [complex(rng.choice([-2, -0.5, 0, 1, 3]),
                        rng.choice([-1, 0, 0.5, 2]))
                for _ in range(n)]
    elif cls == "nan_inf":
        pool = [float("nan"), float("inf"), float("-inf"),
                -3.0, 0.0, 2.0, 5.0]
        vals = [rng.choice(pool) for _ in range(n)]
    else:
        vals = [rng.choice([-4, -1.5, -0.5, 0, 0.5, 1, 2, 3.5, 10])
                for _ in range(n)]
    if scalar_val:
        vals = [vals[0]] * n
    fun = None
    fill = "ABSENT"
    sz = None
    sparse = None
    if cls in ("fun_handles", "custom", "logical", "complex",
               "nan_inf", "fillval", "sparse"):
        fun = rng.choice(["sum", "mean", "min", "max", "prod"]
                         if cls != "custom" else
                         ["custom2", "first", "last", "count",
                          "range", "cell", "cell_sum"])
        if cls == "nan_inf" and fun == "range":
            fun = "sum"
    if cls == "fillval" or rng.random() < 0.3:
        fill = rng.choice([-1.0, 9.0, 0.0, float("nan"),
                           float("inf")])
        if cls == "complex" and rng.random() < 0.4:
            fill = complex(0, 1)
    if cls == "sz_forms" or rng.random() < 0.35:
        base = [max(r[d] for r in rows) for d in range(nd)]
        if nd == 1:
            m = base[0] + rng.randint(0, 2)
            sz = [m, 1] if rng.random() < 0.5 else [1, m]
        else:
            sz = [b + rng.randint(0, 2) for b in base]
    if cls == "sparse":
        sparse = True
        if nd > 2:
            nd = 2
            rows = [r[:2] for r in rows]
            sz = None
        fill = rng.choice([0.0, None, "ABSENT"])
        if fun in ("cell", "cell_sum"):
            fun = "sum"
    # subs source
    if cls == "cell_subs":
        cols = [[r[d] for r in rows] for d in range(nd)]
        subs_src = "{" + ", ".join(
            matvec(c, row=rng.random() < 0.5) for c in cols) + "}"
    elif nd == 1:
        subs_src = matvec([r[0] for r in rows])
    else:
        subs_src = "[" + ";".join(
            " ".join(str(v) for v in r) for r in rows) + "]"
    val_src = fmt(vals[0]) if scalar_val else matvec(
        vals, row=rng.random() < 0.5)
    if cls == "logical" and not scalar_val:
        val_src = matvec(vals, row=rng.random() < 0.5)
    src = build_src(subs_src, val_src, sz, fun, fill, sparse)
    exp = reference(rows, vals, sz, fun,
                    None if fill in ("ABSENT", None) else fill,
                    bool(sparse))
    if sparse and fun in ("min", "max") \
            and fill in ("ABSENT", None):
        # default @min/@max fill is NaN unless the sign rule
        # makes it 0; sparse requires fillval 0
        if not ((fun == "min" and all(v <= 0 for v in vals))
                or (fun == "max" and all(v >= 0 for v in vals))):
            exp = "error"
    check(cls, src, exp)


def gen_row_subs(rng):
    cls = "row_subs"
    k = rng.randint(2, 4)
    row = tuple(rng.randint(1, 3) for _ in range(k))
    subs_src = matvec(list(row), row=True)
    if rng.random() < 0.5:
        v = rng.choice([-2.0, 0.5, 10.0])
        src = build_src(subs_src, fmt(v))
        check(cls, src, reference([row], [v], None, None, None,
                                  False))
    else:
        vals = [rng.choice([1.0, 2.0]) for _ in range(k)]
        src = build_src(subs_src, matvec(vals, row=True))
        check(cls, src, "error")  # val length != subs rows (1)


def gen_empty(rng):
    cls = "empty_subs"
    nd = rng.choice([1, 2, 3])
    sz = [rng.randint(0, 3) for _ in range(nd)]
    if nd == 1:
        sz = [sz[0], 1] if rng.random() < 0.5 else [1, sz[0]]
        subs_src = "zeros(0,1)"
    else:
        subs_src = f"zeros(0,{nd})"
    fun = rng.choice([None, "sum", "min", "max", "mean"])
    fill = rng.choice(["ABSENT", -1.0, 0.0])
    val_src = rng.choice(["[]", "1", "zeros(0,1)"])
    src = build_src(subs_src, val_src, sz, fun, fill)
    rows = []
    exp = reference(rows, [], sz, fun,
                    None if fill == "ABSENT" else fill, False)
    # reference nd from sz; shape is sz trimmed
    check(cls, src, exp)


def gen_errors(rng):
    cls = "error_contract"
    cases = [
        "x = accumarray([0;1],[1;2]);",
        "x = accumarray([-1;1],[1;2]);",
        "x = accumarray([1.5;2],[1;2]);",
        "x = accumarray([NaN;1],[1;2]);",
        "x = accumarray([Inf;1],[1;2]);",
        "x = accumarray([1+2i;2],[1;2]);",
        "x = accumarray([1;2],[1;2;3]);",
        "x = accumarray([1;2;1;2],[10 30;20 40]);",  # val matrix
        "x = accumarray([1;2],[]);",
        "x = accumarray([1 1;2 2],[1;2],[3 1]);",
        "x = accumarray([1;2],[1;2],[1 1]);",
        "x = accumarray([1;2],[1;2],[-1 1]);",
        "x = accumarray([1;2],[1;2],[2.5 1]);",
        "x = accumarray([1;2],[1;2],[NaN 1]);",
        "x = accumarray([1;2],[1;2],[2;1]);",      # sz column
        "x = accumarray([1 1;2 2],[1;2],[2;2]);",  # sz column
        "x = accumarray([1;2],[1;2],[2+1i 1]);",   # sz complex
        "x = accumarray([1;2],[1;2],[],5);",
        "x = accumarray([1;2],[1;2],[],@(v) [1 2]);",
        "x = accumarray([1;2],[1;2],[],@(v) []);",
        "x = accumarray([1;2],[1;2],[],@(v) {1,2});",
        "x = accumarray([1;3],[1;3],[3 1],[],[1 2]);",
        "x = accumarray([1;3],[1;3],[3 1],[],{99});",
        "x = accumarray([1;2],[1;2],[],[],0,'yes');",
        "x = accumarray([1;2],[1;2],[],[],0,[true true]);",
        "x = accumarray([1 1 1;2 1 2],[1;2],[],[],0,true);",
        "x = accumarray([1;3],[1;3],[3 1],[],9,true);",
        "x = accumarray([1;2],[1;2],[],@(v) {v},0,true);",
        "x = accumarray({[1;2],[1;1;1]},[1;2]);",
        "x = accumarray([1;2]);",
        "x = accumarray([1;2],[1;2],[],[],0,true,1);",
        "x = accumarray('ab',[1;2]);",
    ]
    check(cls, rng.choice(cases), "error")


def gen_extreme(rng):
    cls = "extreme_sum"
    big = rng.choice([1e308, -1e308, 8e307])
    cases = [
        (f"x = accumarray([1;1],[{big!r};{big!r}]);",
         reference([(1,), (1,)], [big, big], None, None, None,
                   False)),
        ("x = accumarray([1;1;1],[Inf;-Inf;1]);",
         reference([(1,)] * 3, [float("inf"), float("-inf"), 1.0],
                   None, None, None, False)),
        (f"x = accumarray([1;1],[{big!r};{big!r}],[],@sum);",
         reference([(1,), (1,)], [big, big], None, "sum", None,
                   False)),
    ]
    src, exp = rng.choice(cases)
    check(cls, src, exp)



def gen_deterministic(rng):
    cases = [
        ("cell_nd",
         "x = accumarray([1 1 1;2 2 2],[10;20],[],@(v) {v});",
         reference([(1, 1, 1), (2, 2, 2)], [10.0, 20.0], None,
                   "cell", None, False)),
        ("cell_nd",
         "x = accumarray([1 2 1;2 1 2],[10;20],[2 2 2],"
         "@(v) {sum(v)}, {0});",
         reference([(1, 2, 1), (2, 1, 2)], [10.0, 20.0],
                   [2, 2, 2], "cell_sum", 0.0, False)),
        ("scalar_result",
         "x = accumarray([1;1],[(1+2i);(3+0i)]);",
         reference([(1,), (1,)], [1 + 2j, 3 + 0j], None, None,
                   None, False)),
        ("scalar_result",
         "x = accumarray([1;2],[10;20],[],@(v) 1i);",
         ("dense", (2, 1), [1j, 1j], "complex")),
        ("scalar_result",
         "x = accumarray([1;2],[10;20],[],@(v) true);",
         ("dense", (2, 1), [True, True], "bool")),
    ]
    cls, src, exp = rng.choice(cases)
    check(cls, src, exp)


CLASSES = (["core_1d"] * 3 + ["core_2d"] * 3 + ["core_nd"] * 2
           + ["cell_subs"] * 2 + ["sz_forms"] * 2
           + ["fun_handles"] * 3 + ["fillval"] * 2 + ["sparse"]
           + ["nan_inf"] * 2 + ["complex"] * 2 + ["logical"]
           + ["custom"] * 2)


def run(seed, n):
    global MISM, CLASS_N
    MISM, CLASS_N = [], Counter()
    rng = random.Random(seed)
    for i in range(n):
        r = rng.random()
        if r < 0.06:
            gen_row_subs(rng)
        elif r < 0.10:
            gen_empty(rng)
        elif r < 0.16:
            gen_errors(rng)
        elif r < 0.18:
            gen_extreme(rng)
        elif r < 0.21:
            gen_deterministic(rng)
        else:
            gen_case(rng, rng.choice(CLASSES))
    by = Counter(c for c, _, _ in MISM)
    print(f"seed {seed}: cases {sum(CLASS_N.values())} "
          f"mismatches {len(MISM)}")
    for cls in sorted(CLASS_N):
        print(f"  {cls}: {by.get(cls, 0)}/{CLASS_N[cls]}")
    seen = Counter()
    for cls, src, why in MISM:
        if seen[cls] < 3:
            print(f"  [{cls}] {src}  -- {why}")
            seen[cls] += 1
    return len(MISM)


if __name__ == "__main__":
    seeds = [int(s) for s in sys.argv[1:]] or [194194, 2718, 42]
    total = sum(run(s, 1700) for s in seeds)
    print(f"TOTAL mismatches {total}")
