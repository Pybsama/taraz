#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 214 (Lane 2): sorting family differential fuzz --
sort / sortrows / issorted / issortedrows / topkrows /
mink / maxk (all core builtins in mr.py).

Reference: NumPy stable argsort for real data without NaN,
judged through the documented MathWorks contract where the
two differ:

  - sort(A[,dim][,direction][,'MissingPlacement',p]
    [,'ComparisonMethod',m]): default dim is the first
    nonsingleton dimension; dim beyond ndims is the
    identity with index ones; ties keep input order in
    both directions (stable); NaN (missing) placement
    'auto' is last ascending, first descending, 'first'/
    'last' pin it; ComparisonMethod 'auto' is 'real' for
    real input and 'abs' for complex, 'real' orders by
    real part then imaginary part, 'abs' by magnitude
    then phase angle in (-pi, pi] -- so for real input
    under 'abs', +2 (phase 0) precedes -2 (phase pi)
    ascending.  String-scalar options ("descend") are
    accepted wherever char options are.  Logical, char,
    cellstr, string (with <missing>) and categorical
    (undefined = missing, category order) inputs sort.
  - sortrows(A[,column][,direction]...): lexicographic
    by the named columns, negative column = descending,
    direction 'ascend'/'descend' or a cell array with one
    entry per sorted column (a cell direction does not
    broadcast); with an explicit direction the columns
    must be positive; MissingPlacement/ComparisonMethod
    as in sort, per column.  String, categorical and
    table inputs sort by rows; table sortrows accepts
    the name-value pairs too.
  - issorted(A[,dim][,direction]...): direction ascend
    (default) / descend / strictascend / strictdescend /
    monotonic; MissingPlacement and ComparisonMethod as
    in sort.  issorted(A,'rows'[,column][,direction])
    is issortedrows.  String, categorical, datetime and
    duration inputs are supported.
  - issortedrows(A[,column][,direction]...): rows
    lexicographic as sortrows, direction scalar or cell
    per column, MissingPlacement and ComparisonMethod
    name-values; cellstr, string, categorical, table
    and datetime inputs supported.
  - mink/maxk(A,k[,dim][,'ComparisonMethod',m]): k is a
    positive integer scalar (k = 0 is an error); k larger
    than the operating dimension returns the whole slice
    sorted; missing values come last and are returned
    only when fewer than k non-missing values exist;
    ties keep input order; ComparisonMethod as in sort.
    Datetime/duration inputs supported.
  - topkrows(X,k[,col][,direction]...): default col is
    every column, default direction 'descend'; rows with
    missing values in a sort column come last regardless
    of direction and are returned only if needed to
    reach k rows; k positive integer; col positive;
    direction scalar or cell with one entry per column.
  - Bad dim/column/k/direction/option values are errors
    (EvalError), never raw Python crashes.

Excluded as unverified: single/int class preservation;
option case/whitespace variants; repeated options;
empty column spec; logical dim/k arguments; mink/maxk
on string/categorical/char; issorted on tables;
ComparisonMethod/MissingPlacement on text inputs;
monotonic with auto missing placement; char matrices
(the parser rejects multi-row char literals outright).
"""
import functools
import math
import random
import sys
from collections import Counter

import numpy as np

import mr

MISM = []
CLASS_N = Counter()


# ------------------------------------------------------------ harness
def run(src):
    return mr.run_source(src).env


def check(cls, src, validate):
    CLASS_N[cls] += 1
    try:
        env = run(src)
    except mr.EvalError as e:
        MISM.append((cls, src, f"EvalError: {e}"))
        return
    except Exception as e:  # raw crash is a mismatch
        MISM.append((cls, src, f"CRASH {type(e).__name__}: {e}"))
        return
    why = validate(env)
    if why:
        MISM.append((cls, src, why))


def expect_error(cls, src):
    CLASS_N[cls] += 1
    try:
        run(src)
    except mr.EvalError:
        return
    except Exception as e:
        MISM.append((cls, src,
                     f"CRASH {type(e).__name__}: {e}"))
        return
    MISM.append((cls, src, "expected EvalError, succeeded"))


def arr_of(v):
    if type(v) is np.ndarray:
        return v
    if hasattr(v, "full"):
        return np.asarray(v.full())
    return None


def shape_ok(got, want):
    got = tuple(got)
    want = tuple(want)
    if 0 in want:
        return got == want
    pad = got + (1,) * (len(want) - len(got))
    return pad == want


def arr_eq(got, want):
    """got: env value, want: np array.  Returns why or None."""
    g = arr_of(got)
    if g is None:
        return f"not an array: {type(got).__name__}"
    want = np.asarray(want)
    if not shape_ok(g.shape, want.shape):
        return f"shape {g.shape} != {want.shape}"
    if g.size != want.size:
        return f"size {g.size} != {want.size}"
    gf = np.asarray(g, dtype=complex).reshape(want.shape)
    wf = np.asarray(want, dtype=complex)
    def part_eq(a, b):
        return (a == b) | (np.isnan(a) & np.isnan(b))
    eq = part_eq(gf.real, wf.real) & part_eq(gf.imag, wf.imag)
    if not bool(np.all(eq)):
        return f"value {g!r} != {want!r}"
    return None


def grid_data(v):
    """Nested-list data of a cell/string/categorical grid."""
    data = getattr(v, "data", None)
    if data is None:
        return None
    return [list(row) for row in data]


def grid_eq(got, want_rows):
    data = grid_data(got)
    if data is None:
        if isinstance(got, str) and len(want_rows) == 1:
            data = [[got]]
        else:
            return f"not a grid: {type(got).__name__}"
    if data != want_rows:
        return f"data {data!r} != {want_rows!r}"
    return None


def bool_eq(got, want):
    g = arr_of(got)
    if g is None or g.size != 1 or bool(g.item()) != bool(want):
        return f"value {got!r} != {want}"
    return None


# ------------------------------------------------------------ literals
def fmt_num(v):
    v = complex(v)
    if v.imag == 0 and not math.copysign(1.0, v.imag) < 0:
        r = v.real
        if math.isnan(r):
            return "NaN"
        if math.isinf(r):
            return "Inf" if r > 0 else "-Inf"
        return repr(float(r))
    def part(x):
        if math.isnan(x):
            return "NaN"
        if math.isinf(x):
            return "Inf" if x > 0 else "-Inf"
        return repr(float(x))
    return f"({part(v.real)}+({part(v.imag)})*1i)"


def mat_lit(A):
    A = np.asarray(A)
    if A.dtype == bool:
        rows = [" ".join("true" if x else "false" for x in row)
                for row in A]
    else:
        rows = [" ".join(fmt_num(x) for x in row) for row in A]
    return "[" + "; ".join(rows) + "]"


def cellstr_lit(rows):
    return "{" + "; ".join(
        ", ".join(f"'{x}'" for x in row) for row in rows) + "}"


def string_lit(rows):
    def one(x):
        return "missing" if x is None else f'"{x}"'
    return "[" + "; ".join(
        " ".join(one(x) for x in row) for row in rows) + "]"


# ------------------------------------------------------------ reference
def is_miss(z):
    z = complex(z)
    return math.isnan(z.real) or math.isnan(z.imag)


def num_key(z, method):
    z = complex(z)
    if method == "abs":
        ang = math.atan2(z.imag, z.real)
        if ang == -math.pi:
            ang = math.pi
        return (abs(z), ang)
    return (z.real, z.imag)


def resolve_method(method, is_complex):
    if method == "auto":
        return "abs" if is_complex else "real"
    return method


def ref_order_num(vals, descend, missing="auto",
                  method="auto", is_complex=False,
                  missing_last=False):
    method = resolve_method(method, is_complex)
    if missing_last:
        first = False
    elif missing == "first":
        first = True
    elif missing == "last":
        first = False
    else:
        first = descend
    sign = -1.0 if descend else 1.0

    def key(i):
        if is_miss(vals[i]):
            return (0 if first else 1, 0.0, 0.0)
        p, t = num_key(vals[i], method)
        return (1 if first else 0, sign * p, sign * t)
    return sorted(range(len(vals)), key=key)


def ref_order_text(vals, descend, missing="auto",
                   missing_last=False):
    if missing_last:
        first = False
    elif missing == "first":
        first = True
    elif missing == "last":
        first = False
    else:
        first = descend
    present = [i for i, v in enumerate(vals) if v is not None]
    absent = [i for i, v in enumerate(vals) if v is None]
    present.sort(key=lambda i: vals[i], reverse=descend)
    return absent + present if first else present + absent


def row_order(rows, cols, signs, missing="auto",
              method="auto", is_complex=False,
              missing_last=False, text=False):
    """Lexicographic row order; cols 0-based, signs descend
    booleans.  rows: list of value lists."""
    def cmp(r1, r2):
        for c, desc in zip(cols, signs):
            x, y = rows[r1][c], rows[r2][c]
            if text:
                xm, ym = x is None, y is None
            else:
                xm, ym = is_miss(x), is_miss(y)
            if xm and ym:
                continue
            if xm or ym:
                if missing_last:
                    first = False
                elif missing == "first":
                    first = True
                elif missing == "last":
                    first = False
                else:
                    first = desc
                if xm:
                    return -1 if first else 1
                return 1 if first else -1
            if text:
                kx, ky = x, y
            else:
                m = resolve_method(method, is_complex)
                kx, ky = num_key(x, m), num_key(y, m)
            if kx != ky:
                hit = -1 if kx < ky else 1
                return -hit if desc else hit
        return 0
    return sorted(range(len(rows)),
                  key=functools.cmp_to_key(cmp))


def slice_sorted(vals, direction, missing, method,
                 is_complex):
    method = resolve_method(method, is_complex)
    if direction == "monotonic":
        return (slice_sorted(vals, "ascend", missing, method,
                             is_complex)
                or slice_sorted(vals, "descend", missing,
                                method, is_complex))
    descend = direction.endswith("descend")
    strict = direction.startswith("strict")
    if missing == "auto":
        place_first = descend
    else:
        place_first = missing == "first"
    seen_value = seen_miss = False
    for v in vals:
        if is_miss(v):
            seen_miss = True
            if seen_value and place_first:
                return False
        else:
            if seen_miss and not place_first:
                return False
            seen_value = True
    keys = [num_key(v, method) for v in vals if not is_miss(v)]
    for a, b in zip(keys, keys[1:]):
        if descend:
            if not (a > b if strict else a >= b):
                return False
        else:
            if not (a < b if strict else a <= b):
                return False
    return True


def first_nonsingleton(shape):
    for i, d in enumerate(shape):
        if d != 1:
            return i + 1
    return 1


def sort_ref(A, dim, descend, missing, method):
    A = np.asarray(A)
    shape = A.shape
    use = dim if dim is not None else first_nonsingleton(shape)
    if use > len(shape):
        return A.copy(), np.ones(shape)
    axis = use - 1
    moved = np.moveaxis(A, axis, 0)
    n = moved.shape[0]
    slices = moved.reshape(n, int(np.prod(moved.shape[1:])))
    out = np.empty_like(slices)
    idx = np.empty(slices.shape, dtype=float)
    for j in range(slices.shape[1]):
        order = ref_order_num(list(slices[:, j]), descend,
                              missing, method,
                              np.iscomplexobj(A))
        out[:, j] = slices[order, j]
        idx[:, j] = [i + 1 for i in order]
    B = np.moveaxis(out.reshape(moved.shape), 0, axis)
    I = np.moveaxis(idx.reshape(moved.shape), 0, axis)
    return B, I


def opt_args(dim=None, direction=None, missing=None,
             method=None, quote="'"):
    parts = []
    if dim is not None:
        parts.append(str(dim))
    if direction is not None:
        parts.append(f"{quote}{direction}{quote}")
    if missing is not None:
        parts.append(f"'MissingPlacement', {quote}{missing}{quote}")
    if method is not None:
        parts.append(
            f"'ComparisonMethod', {quote}{method}{quote}")
    return "".join(", " + p for p in parts)


REAL_POOL = [-2, -1, -1, -0.5, 0, 0, 0.5, 1, 1, 2, 2, 3,
             float("inf"), float("-inf"), float("nan")]
CPLX_POOL = [0, 1, -1, 1j, -1j, 1 + 1j, 1 - 1j, -1 + 1j,
             -1 - 1j, 2, -2, 2j, -2j, 0.5, 3 + 4j, -3 - 4j,
             complex(float("nan"), 0), complex(float("inf"), 0),
             complex(float("-inf"), 0)]
WORDS = ["a", "b", "aa", "ab", "ba", "c", "b", "a"]


def rand_real(rng, shape):
    return np.array([rng.choice(REAL_POOL)
                     for _ in range(int(np.prod(shape)))],
                    dtype=float).reshape(shape)


def rand_cplx(rng, shape):
    return np.array([rng.choice(CPLX_POOL)
                     for _ in range(int(np.prod(shape)))],
                    dtype=complex).reshape(shape)


# ------------------------------------------------------------ generators
def gen_sort_real(rng):
    shape = rng.choice([(1, rng.randint(1, 7)),
                        (rng.randint(1, 7), 1),
                        (rng.randint(1, 4), rng.randint(1, 4)),
                        (2, 3, 2), (3, 1, 2)])
    A = rand_real(rng, shape)
    dim = rng.choice([None, 1, 2, 3, 4])
    direction = rng.choice([None, "ascend", "descend"])
    missing = rng.choice([None, "auto", "first", "last"])
    method = rng.choice([None, "auto", "real", "abs"])
    if len(shape) == 3:
        lit = ("reshape([" + " ".join(
            fmt_num(x) for x in A.ravel(order="F"))
            + f"], {shape[0]}, {shape[1]}, {shape[2]})")
    else:
        lit = mat_lit(A)
    src = (f"A = {lit}; [B, I] = sort(A"
           + opt_args(dim, direction, missing, method) + ");")
    B, I = sort_ref(A, dim, direction == "descend",
                    missing or "auto", method or "auto")
    # NumPy cross-check of the reference on the plain path
    if (method in (None, "auto", "real")
            and not np.isnan(A).any()):
        use = dim or first_nonsingleton(shape)
        if use <= len(shape):
            w = -A if direction == "descend" else A
            assert np.array_equal(
                I, np.argsort(w, axis=use - 1,
                              kind="stable") + 1)
    check("sort_real", src,
          lambda e: arr_eq(e["B"], B) or arr_eq(e["I"], I))


def gen_sort_complex(rng):
    shape = rng.choice([(1, rng.randint(1, 7)),
                        (rng.randint(1, 7), 1),
                        (rng.randint(1, 4), rng.randint(1, 4))])
    A = rand_cplx(rng, shape)
    dim = rng.choice([None, 1, 2, 3])
    direction = rng.choice([None, "ascend", "descend"])
    missing = rng.choice([None, "auto", "first", "last"])
    method = rng.choice([None, "auto", "real", "abs"])
    src = (f"A = {mat_lit(A)}; [B, I] = sort(A"
           + opt_args(dim, direction, missing, method) + ");")
    if not np.any(A.imag != 0):
        A = A.real
    B, I = sort_ref(A, dim, direction == "descend",
                    missing or "auto", method or "auto")
    check("sort_complex", src,
          lambda e: arr_eq(e["B"], B) or arr_eq(e["I"], I))


def gen_sort_text_logical(rng):
    kind = rng.choice(["logical", "char", "cellstr",
                       "string", "categorical"])
    direction = rng.choice([None, "ascend", "descend"])
    descend = direction == "descend"
    if kind == "logical":
        shape = (rng.randint(1, 4), rng.randint(1, 4))
        A = np.array([rng.random() < 0.5
                      for _ in range(shape[0] * shape[1])]
                     ).reshape(shape)
        dim = rng.choice([None, 1, 2, 3])
        src = (f"A = {mat_lit(A)}; [B, I] = sort(A"
               + opt_args(dim, direction) + ");")
        B, I = sort_ref(A.astype(float), dim, descend,
                        "auto", "auto")
        check("sort_logical", src,
              lambda e: arr_eq(e["B"], B.astype(bool))
              or arr_eq(e["I"], I))
    elif kind == "char":
        word = "".join(rng.choice("cbaab")
                       for _ in range(rng.randint(1, 7)))
        dim = rng.choice([None, 1, 2, 3])
        src = (f"[B, I] = sort('{word}'"
               + opt_args(dim, direction) + ");")
        use = dim or (2 if len(word) != 1 else 1)
        if use == 2:
            order = ref_order_text(list(word), descend)
            want_b = "".join(word[i] for i in order)
            want_i = np.array([[i + 1 for i in order]],
                              dtype=float)
        else:
            want_b = word
            want_i = np.ones((1, len(word)))
        check("sort_char", src,
              lambda e: (None if e["B"] == want_b
                         else f"B {e['B']!r} != {want_b!r}")
              or arr_eq(e["I"], want_i))
    elif kind in ("cellstr", "string"):
        shape = (rng.randint(1, 4), rng.randint(1, 3))
        rows = [[rng.choice(WORDS) for _ in range(shape[1])]
                for _ in range(shape[0])]
        missing = None
        if kind == "string":
            rows = [[None if rng.random() < 0.2 else x
                     for x in row] for row in rows]
            missing = rng.choice([None, "first", "last"])
            lit = string_lit(rows)
        else:
            lit = cellstr_lit(rows)
        dim = rng.choice([None, 1, 2, 3])
        src = (f"A = {lit}; [B, I] = sort(A"
               + opt_args(dim, direction, missing) + ");")
        use = dim or first_nonsingleton(shape)
        want = [list(r) for r in rows]
        idx = [[1.0] * shape[1] for _ in range(shape[0])]
        if use == 1:
            for j in range(shape[1]):
                order = ref_order_text(
                    [rows[i][j] for i in range(shape[0])],
                    descend, missing or "auto")
                for i in range(shape[0]):
                    want[i][j] = rows[order[i]][j]
                    idx[i][j] = order[i] + 1
        elif use == 2:
            for i in range(shape[0]):
                order = ref_order_text(rows[i], descend,
                                       missing or "auto")
                want[i] = [rows[i][j] for j in order]
                idx[i] = [j + 1 for j in order]
        check(f"sort_{kind}", src,
              lambda e: grid_eq(e["B"], want)
              or arr_eq(e["I"], np.array(idx)))
    else:  # categorical
        cats = ["a", "b", "c"]
        n = rng.randint(1, 7)
        vals = [rng.choice(cats + [None]) for _ in range(n)]
        col = rng.random() < 0.5
        missing = rng.choice([None, "first", "last"])
        cells = ["'x'" if v is None else f"'{v}'" for v in vals]
        sep = "; " if col else ", "
        lit = ("categorical({" + sep.join(cells)
               + "}, {'a', 'b', 'c'})")
        src = (f"A = {lit}; [B, I] = sort(A"
               + opt_args(None, direction, missing) + ");")
        keys = [None if v is None else cats.index(v)
                for v in vals]
        order = ref_order_text(keys, descend,
                               missing or "auto")
        want_i = np.array([[i + 1 for i in order]],
                          dtype=float)
        if col:
            want_i = want_i.T
        check("sort_categorical", src,
              lambda e: arr_eq(e["I"], want_i))


def gen_sort_string_options(rng):
    fn = rng.choice(["sort", "sort", "sortrows", "sortrows",
                     "issorted", "issortedrows", "mink",
                     "maxk", "topkrows"])
    A = rand_real(rng, (rng.randint(2, 4), rng.randint(2, 3)))
    lit = mat_lit(A)
    if fn == "sort":
        form = rng.choice(["dir", "missing_name",
                           "missing_val", "method_val"])
        if form == "dir":
            args = ', "descend"'
            B, I = sort_ref(A, None, True, "auto", "auto")
        elif form == "missing_name":
            args = ', "MissingPlacement", \'first\''
            B, I = sort_ref(A, None, False, "first", "auto")
        elif form == "missing_val":
            args = ', \'MissingPlacement\', "first"'
            B, I = sort_ref(A, None, False, "first", "auto")
        else:
            args = ', \'ComparisonMethod\', "abs"'
            B, I = sort_ref(A, None, False, "auto", "abs")
        src = f"A = {lit}; [B, I] = sort(A{args});"
        check("string_options_sort", src,
              lambda e: arr_eq(e["B"], B) or arr_eq(e["I"], I))
    elif fn == "sortrows":
        form = rng.choice(["dir", "cell_string", "missing"])
        rows = [list(r) for r in A]
        if form == "dir":
            args = ', "descend"'
            order = row_order(rows, list(range(A.shape[1])),
                              [True] * A.shape[1])
        elif form == "cell_string":
            args = ', 1, {"descend"}'
            order = row_order(rows, [0], [True])
        else:
            args = ', "MissingPlacement", "first"'
            order = row_order(rows, list(range(A.shape[1])),
                              [False] * A.shape[1],
                              missing="first")
        src = f"A = {lit}; [B, I] = sortrows(A{args});"
        want_i = np.array([[i + 1] for i in order], dtype=float)
        check("string_options_sortrows", src,
              lambda e: arr_eq(e["I"], want_i))
    elif fn == "issorted":
        src = f"A = {lit}; x = issorted(A, \"descend\");"
        want = all(slice_sorted(list(A[:, j]), "descend",
                                "auto", "auto", False)
                   for j in range(A.shape[1]))
        check("string_options_issorted", src,
              lambda e: bool_eq(e["x"], want))
    elif fn == "issortedrows":
        src = f"A = {lit}; x = issortedrows(A, \"descend\");"
        order = row_order([list(r) for r in A],
                          list(range(A.shape[1])),
                          [True] * A.shape[1])
        check("string_options_issortedrows", src,
              lambda e: bool_eq(e["x"],
                                order == list(range(len(A)))))
    elif fn in ("mink", "maxk"):
        src = (f"A = {lit}; [B, I] = {fn}(A, 1, "
               f"\"ComparisonMethod\", \"abs\");")
        want_i = np.array(
            [[ref_order_num(list(A[:, j]), fn == "maxk",
                            method="abs",
                            missing_last=True)[0] + 1
              for j in range(A.shape[1])]], dtype=float)
        check(f"string_options_{fn}", src,
              lambda e: arr_eq(e["I"], want_i))
    else:
        src = f"A = {lit}; [B, I] = topkrows(A, 1, 1, \"ascend\");"
        order = row_order([list(r) for r in A], [0], [False],
                          missing_last=True)
        want_i = np.array([[order[0] + 1]], dtype=float)
        check("string_options_topkrows", src,
              lambda e: arr_eq(e["I"], want_i))


def gen_sortrows_num(rng):
    shape = (rng.randint(1, 6), rng.randint(1, 4))
    is_c = rng.random() < 0.25
    A = rand_cplx(rng, shape) if is_c else rand_real(rng, shape)
    is_c = bool(np.iscomplexobj(A) and np.any(A.imag != 0))
    rows = [list(r) for r in A]
    ncols = shape[1]
    form = rng.choice(["none", "signed", "dir_scalar",
                       "dir_cell", "dir_alone"])
    missing = rng.choice([None, "auto", "first", "last"])
    method = rng.choice([None, "auto", "real", "abs"])
    tail = ""
    if missing is not None:
        tail += f", 'MissingPlacement', '{missing}'"
    if method is not None:
        tail += f", 'ComparisonMethod', '{method}'"
    if form == "none":
        cols = list(range(ncols))
        signs = [False] * ncols
        args = ""
    elif form == "signed":
        cols = rng.sample(range(ncols),
                          rng.randint(1, ncols))
        signs = [rng.random() < 0.5 for _ in cols]
        spec = [(-(c + 1) if s else c + 1)
                for c, s in zip(cols, signs)]
        args = ", [" + " ".join(str(s) for s in spec) + "]"
    elif form in ("dir_scalar", "dir_cell"):
        cols = rng.sample(range(ncols),
                          rng.randint(1, ncols))
        signs = [rng.random() < 0.5 for _ in cols]
        spec = "[" + " ".join(str(c + 1) for c in cols) + "]"
        if form == "dir_scalar":
            signs = [signs[0]] * len(cols)
            args = (f", {spec}, "
                    f"'{'descend' if signs[0] else 'ascend'}'")
        else:
            cell = "{" + ", ".join(
                f"'{'descend' if s else 'ascend'}'"
                for s in signs) + "}"
            args = f", {spec}, {cell}"
    else:
        cols = list(range(ncols))
        signs = [True] * ncols
        args = ", 'descend'"
    src = f"A = {mat_lit(A)}; [B, I] = sortrows(A{args}{tail});"
    order = row_order(rows, cols, signs, missing or "auto",
                      method or "auto", is_c)
    want_b = A[order] if order else A.reshape(0, ncols)
    want_i = np.array([[i + 1] for i in order], dtype=float)
    check("sortrows_num", src,
          lambda e: arr_eq(e["B"], want_b)
          or arr_eq(e["I"], want_i))


def gen_sortrows_text_table(rng):
    kind = rng.choice(["cellstr", "string", "categorical",
                       "table", "table_missing", "char"])
    shape = (rng.randint(2, 5), rng.randint(1, 3))
    descend = rng.random() < 0.5
    direction = "descend" if descend else "ascend"
    if kind in ("cellstr", "string", "categorical"):
        if kind == "categorical":
            cats = ["a", "b", "c"]
            vals = [[rng.choice(cats + [None])
                     for _ in range(shape[1])]
                    for _ in range(shape[0])]
            cells = [["'x'" if v is None else f"'{v}'"
                      for v in row] for row in vals]
            lit = ("categorical({" + "; ".join(
                ", ".join(r) for r in cells)
                + "}, {'a', 'b', 'c'})")
            keys = [[None if v is None else cats.index(v)
                     for v in row] for row in vals]
            rows = keys
            text = True
        elif kind == "string":
            rows = [[None if rng.random() < 0.2
                     else rng.choice(WORDS)
                     for _ in range(shape[1])]
                    for _ in range(shape[0])]
            lit = string_lit(rows)
            text = True
        else:
            rows = [[rng.choice(WORDS) for _ in range(shape[1])]
                    for _ in range(shape[0])]
            lit = cellstr_lit(rows)
            text = True
        col = rng.randint(1, shape[1])
        missing = rng.choice([None, "first", "last"])
        tail = (f", 'MissingPlacement', '{missing}'"
                if missing else "")
        src = (f"A = {lit}; [B, I] = sortrows(A, {col}, "
               f"'{direction}'{tail});")
        order = row_order(rows, [col - 1], [descend],
                          missing or "auto", text=text)
        want_i = np.array([[i + 1] for i in order],
                          dtype=float)
        check(f"sortrows_{kind}", src,
              lambda e: arr_eq(e["I"], want_i))
    elif kind.startswith("table"):
        A = rand_real(rng, (shape[0], 2))
        rows = [list(r) for r in A]
        if kind == "table_missing":
            args = (f", 'Var1', '{direction}', "
                    f"'MissingPlacement', 'first'")
            order = row_order(rows, [0], [descend],
                              missing="first")
        else:
            form = rng.choice(["name", "index", "dir",
                               "method"])
            if form == "name":
                args = f", 'Var2', '{direction}'"
                order = row_order(rows, [1], [descend])
            elif form == "index":
                args = f", 2, '{direction}'"
                order = row_order(rows, [1], [descend])
            elif form == "dir":
                args = f", '{direction}'"
                order = row_order(rows, [0, 1],
                                  [descend, descend])
            else:
                args = (f", 'Var1', '{direction}', "
                        f"'ComparisonMethod', 'abs'")
                order = row_order(rows, [0], [descend],
                                  method="abs")
        src = (f"T = table({mat_lit(A[:, [0]])}, "
               f"{mat_lit(A[:, [1]])}); "
               f"[B, I] = sortrows(T{args});")
        want_i = np.array([[i + 1] for i in order],
                          dtype=float)
        check(f"sortrows_{kind}", src,
              lambda e: arr_eq(e["I"], want_i))
    else:
        word = "".join(rng.choice("cba")
                       for _ in range(rng.randint(1, 6)))
        src = f"[B, I] = sortrows('{word}');"
        check("sortrows_char", src,
              lambda e: (None if e["B"] == word
                         else f"B {e['B']!r} != {word!r}")
              or arr_eq(e["I"], np.array([[1.0]])))


def gen_issorted_num(rng):
    shape = rng.choice([(rng.randint(0, 7), 1),
                        (1, rng.randint(0, 7)),
                        (rng.randint(1, 4), rng.randint(1, 4))])
    is_c = rng.random() < 0.3
    A = rand_cplx(rng, shape) if is_c else rand_real(rng, shape)
    is_c = bool(np.iscomplexobj(A) and np.any(A.imag != 0))
    dim = rng.choice([None, 1, 2, 3])
    direction = rng.choice(["ascend", "descend",
                            "strictascend", "strictdescend",
                            "monotonic", None])
    missing = rng.choice([None, "auto", "first", "last"])
    method = rng.choice([None, "auto", "real", "abs"])
    if direction == "monotonic" and (missing in (None, "auto")):
        # auto missing placement under monotonic is excluded
        A = np.where(np.isnan(np.asarray(A, dtype=complex)),
                     0, A)
        if not is_c:
            A = A.real
    if rng.random() < 0.5 and A.size:
        # bias toward sorted: sort along the operating dim
        use = dim or first_nonsingleton(shape)
        if use <= 2:
            B, _ = sort_ref(A, use, direction in
                            ("descend", "strictdescend"),
                            missing or "auto", method or "auto")
            A = B
            if rng.random() < 0.4 and A.size > 1:
                flat = A.ravel(order="F").copy()
                i, j = rng.sample(range(len(flat)), 2)
                flat[i], flat[j] = flat[j], flat[i]
                A = flat.reshape(shape, order="F")
    args = opt_args(dim, direction, missing, method)
    lit = mat_lit(A) if A.size else f"zeros({shape[0]}, {shape[1]})"
    src = f"A = {lit}; x = issorted(A{args});"
    use = dim or first_nonsingleton(shape)
    if use > len(shape):
        want = True
    else:
        moved = np.moveaxis(A, use - 1, 0)
        slices = moved.reshape(moved.shape[0], int(np.prod(moved.shape[1:])))
        want = all(slice_sorted(list(slices[:, j]),
                                direction or "ascend",
                                missing or "auto",
                                method or "auto", is_c)
                   for j in range(slices.shape[1]))
    check("issorted_num", src, lambda e: bool_eq(e["x"], want))


def gen_issorted_typed(rng):
    kind = rng.choice(["string", "categorical", "datetime",
                       "duration", "cellstr", "char"])
    direction = rng.choice(["ascend", "descend",
                            "strictascend", "monotonic"])
    descend = direction == "descend"
    n = rng.randint(0, 6)
    if kind == "string":
        vals = [None if rng.random() < 0.2
                else rng.choice(WORDS) for _ in range(n)]
        if direction == "monotonic" and None in vals:
            vals = [v or "a" for v in vals]
        missing = rng.choice([None, "first", "last"])
        rows = [[v] for v in vals] or [[None]][:0]
        lit = string_lit(rows) if n else 'strings(0, 1)'
        tail = (f", 'MissingPlacement', '{missing}'"
                if missing else "")
        src = f"A = {lit}; x = issorted(A, '{direction}'{tail});"
        order = ref_order_text(vals, descend, missing or "auto")
        if direction == "strictascend":
            present = [v for v in vals if v is not None]
            want = (order == list(range(n))
                    and len(set(present)) == len(present))
        elif direction == "monotonic":
            want = (vals == sorted(vals)
                    or vals == sorted(vals, reverse=True))
        else:
            want = order == list(range(n))
        check("issorted_string", src,
              lambda e: bool_eq(e["x"], want))
    elif kind == "categorical":
        cats = ["a", "b", "c"]
        vals = [rng.choice(cats + [None]) for _ in range(n)]
        if direction == "monotonic" and None in vals:
            vals = [v or "a" for v in vals]
        missing = rng.choice([None, "first", "last"])
        cells = ["'x'" if v is None else f"'{v}'" for v in vals]
        lit = ("categorical({" + "; ".join(cells)
               + "}, {'a', 'b', 'c'})") if n else \
            "categorical(cell(0, 1), {'a', 'b', 'c'})"
        tail = (f", 'MissingPlacement', '{missing}'"
                if missing else "")
        src = f"A = {lit}; x = issorted(A, '{direction}'{tail});"
        keys = [None if v is None else cats.index(v)
                for v in vals]
        order = ref_order_text(keys, descend, missing or "auto")
        if direction == "strictascend":
            present = [v for v in keys if v is not None]
            want = (order == list(range(n))
                    and len(set(present)) == len(present))
        elif direction == "monotonic":
            want = (keys == sorted(keys)
                    or keys == sorted(keys, reverse=True))
        else:
            want = order == list(range(n))
        check("issorted_categorical", src,
              lambda e: bool_eq(e["x"], want))
    elif kind in ("datetime", "duration"):
        vals = [rng.randint(1, 28) for _ in range(n)]
        if kind == "datetime":
            lit = ("datetime(2024, 1, ["
                   + "; ".join(str(v) for v in vals) + "])")
        else:
            lit = ("hours([" + "; ".join(str(v) for v in vals)
                   + "])")
        src = f"A = {lit}; x = issorted(A, '{direction}');"
        if direction == "strictascend":
            want = all(a < b for a, b in zip(vals, vals[1:]))
        elif direction == "monotonic":
            want = (vals == sorted(vals)
                    or vals == sorted(vals, reverse=True))
        elif descend:
            want = all(a >= b for a, b in zip(vals, vals[1:]))
        else:
            want = all(a <= b for a, b in zip(vals, vals[1:]))
        check(f"issorted_{kind}", src,
              lambda e: bool_eq(e["x"], want))
    elif kind == "cellstr":
        vals = [rng.choice(WORDS) for _ in range(n)]
        lit = cellstr_lit([[v] for v in vals]) if n \
            else "cell(0, 1)"
        src = f"A = {lit}; x = issorted(A, '{direction}');"
        if direction == "strictascend":
            want = all(a < b for a, b in zip(vals, vals[1:]))
        elif direction == "monotonic":
            want = (vals == sorted(vals)
                    or vals == sorted(vals, reverse=True))
        elif descend:
            want = all(a >= b for a, b in zip(vals, vals[1:]))
        else:
            want = all(a <= b for a, b in zip(vals, vals[1:]))
        check("issorted_cellstr", src,
              lambda e: bool_eq(e["x"], want))
    else:
        word = "".join(rng.choice("cbaab")
                       for _ in range(rng.randint(0, 6)))
        src = f"x = issorted('{word}', '{direction}');"
        vals = list(word)
        if direction == "strictascend":
            want = all(a < b for a, b in zip(vals, vals[1:]))
        elif direction == "monotonic":
            want = (vals == sorted(vals)
                    or vals == sorted(vals, reverse=True))
        elif descend:
            want = all(a >= b for a, b in zip(vals, vals[1:]))
        else:
            want = all(a <= b for a, b in zip(vals, vals[1:]))
        check("issorted_char", src,
              lambda e: bool_eq(e["x"], want))


def gen_issorted_rows_mode(rng):
    shape = (rng.randint(1, 5), rng.randint(1, 3))
    A = rand_real(rng, shape)
    rows = [list(r) for r in A]
    form = rng.choice(["plain", "column", "column_dir",
                       "missing", "method"])
    if form == "plain":
        args = "'rows'"
        cols = list(range(shape[1]))
        signs = [False] * shape[1]
        missing, method = "auto", "auto"
    elif form == "column":
        cols = rng.sample(range(shape[1]),
                          rng.randint(1, shape[1]))
        signs = [rng.random() < 0.5 for _ in cols]
        spec = [(-(c + 1) if s else c + 1)
                for c, s in zip(cols, signs)]
        args = ("'rows', [" + " ".join(str(s) for s in spec)
                + "]")
        missing, method = "auto", "auto"
    elif form == "column_dir":
        cols = rng.sample(range(shape[1]),
                          rng.randint(1, shape[1]))
        descend = rng.random() < 0.5
        signs = [descend] * len(cols)
        spec = "[" + " ".join(str(c + 1) for c in cols) + "]"
        args = (f"'rows', {spec}, "
                f"'{'descend' if descend else 'ascend'}'")
        missing, method = "auto", "auto"
    elif form == "missing":
        args = "'rows', 'MissingPlacement', 'first'"
        cols = list(range(shape[1]))
        signs = [False] * shape[1]
        missing, method = "first", "auto"
    else:
        args = "'rows', 'ComparisonMethod', 'abs'"
        cols = list(range(shape[1]))
        signs = [False] * shape[1]
        missing, method = "auto", "abs"
    src = f"A = {mat_lit(A)}; x = issorted(A, {args});"
    order = row_order(rows, cols, signs, missing, method)
    want = order == list(range(shape[0]))
    check("issorted_rows_mode", src,
          lambda e: bool_eq(e["x"], want))


def gen_issortedrows_num(rng):
    shape = (rng.randint(0, 6), rng.randint(1, 4))
    is_c = rng.random() < 0.25
    A = rand_cplx(rng, shape) if is_c else rand_real(rng, shape)
    is_c = bool(np.iscomplexobj(A) and np.any(A.imag != 0))
    rows = [list(r) for r in A]
    form = rng.choice(["none", "signed", "dir_scalar",
                       "dir_cell", "dir_alone", "method"])
    missing = rng.choice([None, "auto", "first", "last"])
    method = "auto"
    tail = (f", 'MissingPlacement', '{missing}'"
            if missing else "")
    cls = "issortedrows_num"
    if form == "none":
        cols = list(range(shape[1]))
        signs = [False] * shape[1]
        args = ""
    elif form == "signed":
        cols = rng.sample(range(shape[1]),
                          rng.randint(1, shape[1]))
        signs = [rng.random() < 0.5 for _ in cols]
        spec = [(-(c + 1) if s else c + 1)
                for c, s in zip(cols, signs)]
        args = ", [" + " ".join(str(s) for s in spec) + "]"
    elif form in ("dir_scalar", "dir_cell"):
        cols = rng.sample(range(shape[1]),
                          rng.randint(1, shape[1]))
        signs = [rng.random() < 0.5 for _ in cols]
        spec = "[" + " ".join(str(c + 1) for c in cols) + "]"
        if form == "dir_scalar":
            signs = [signs[0]] * len(cols)
            args = (f", {spec}, "
                    f"'{'descend' if signs[0] else 'ascend'}'")
        else:
            cell = "{" + ", ".join(
                f"'{'descend' if s else 'ascend'}'"
                for s in signs) + "}"
            args = f", {spec}, {cell}"
            cls = "issortedrows_cell_direction"
    elif form == "dir_alone":
        cols = list(range(shape[1]))
        signs = [True] * shape[1]
        args = ", 'descend'"
    else:
        cols = list(range(shape[1]))
        signs = [False] * shape[1]
        method = rng.choice(["abs", "real"])
        args = f", 'ComparisonMethod', '{method}'"
        cls = "issortedrows_comparison"
    if rng.random() < 0.4 and shape[0] > 1:
        order = row_order(rows, cols, signs, missing or "auto",
                          method, is_c)
        A = A[order]
        rows = [list(r) for r in A]
    lit = mat_lit(A) if A.size else f"zeros({shape[0]}, {shape[1]})"
    src = f"A = {lit}; x = issortedrows(A{args}{tail});"
    order = row_order(rows, cols, signs, missing or "auto",
                      method, is_c)
    want = order == list(range(shape[0]))
    check(cls, src, lambda e: bool_eq(e["x"], want))


def gen_issortedrows_typed(rng):
    kind = rng.choice(["cellstr", "string", "categorical",
                       "table", "datetime"])
    shape = (rng.randint(0, 5), rng.randint(1, 2))
    descend = rng.random() < 0.5
    direction = "descend" if descend else "ascend"
    if kind == "table":
        A = rand_real(rng, (max(shape[0], 1), 2))
        rows = [list(r) for r in A]
        form = rng.choice(["plain", "name", "dir"])
        if form == "plain":
            args, cols, signs = "", [0, 1], [False, False]
        elif form == "name":
            args = f", 'Var2', '{direction}'"
            cols, signs = [1], [descend]
        else:
            args = f", '{direction}'"
            cols, signs = [0, 1], [descend, descend]
        src = (f"T = table({mat_lit(A[:, [0]])}, "
               f"{mat_lit(A[:, [1]])}); "
               f"x = issortedrows(T{args});")
        order = row_order(rows, cols, signs)
        want = order == list(range(len(A)))
        check("issortedrows_table", src,
              lambda e: bool_eq(e["x"], want))
        return
    if kind == "datetime":
        vals = [[rng.randint(1, 28) for _ in range(shape[1])]
                for _ in range(shape[0])]
        cols_lit = []
        for j in range(shape[1]):
            days = [vals[i][j] for i in range(shape[0])]
            cols_lit.append(
                "datetime(2024, 1, ["
                + "; ".join(str(d) for d in days) + "])")
        lit = "[" + " ".join(cols_lit) + "]" \
            if shape[1] > 1 else cols_lit[0]
        src = f"A = {lit}; x = issortedrows(A, '{direction}');"
        order = row_order(vals, list(range(shape[1])),
                          [descend] * shape[1])
        want = order == list(range(shape[0]))
        check("issortedrows_datetime", src,
              lambda e: bool_eq(e["x"], want))
        return
    if kind == "categorical":
        cats = ["a", "b", "c"]
        vals = [[rng.choice(cats + [None])
                 for _ in range(shape[1])]
                for _ in range(shape[0])]
        cells = [["'x'" if v is None else f"'{v}'" for v in row]
                 for row in vals]
        lit = ("categorical({" + "; ".join(
            ", ".join(r) for r in cells)
            + "}, {'a', 'b', 'c'})") if shape[0] else \
            f"categorical(cell(0, {shape[1]}), {{'a', 'b', 'c'}})"
        rows = [[None if v is None else cats.index(v)
                 for v in row] for row in vals]
    elif kind == "string":
        rows = [[None if rng.random() < 0.2
                 else rng.choice(WORDS)
                 for _ in range(shape[1])]
                for _ in range(shape[0])]
        lit = string_lit(rows) if shape[0] else f"strings(0, {shape[1]})"
    else:
        rows = [[rng.choice(WORDS) for _ in range(shape[1])]
                for _ in range(shape[0])]
        lit = cellstr_lit(rows) if shape[0] else f"cell(0, {shape[1]})"
    col = rng.randint(1, shape[1])
    src = (f"A = {lit}; x = issortedrows(A, {col}, "
           f"'{direction}');")
    order = row_order(rows, [col - 1], [descend], text=True)
    want = order == list(range(shape[0]))
    check(f"issortedrows_{kind}", src,
          lambda e: bool_eq(e["x"], want))


def gen_mink_maxk(rng):
    fn = rng.choice(["mink", "maxk"])
    descend = fn == "maxk"
    kind = rng.choice(["real", "real", "complex", "logical",
                       "abs_tie", "neg_pi", "datetime"])
    if kind == "datetime":
        n = rng.randint(1, 6)
        vals = [rng.randint(1, 28) for _ in range(n)]
        k = rng.randint(1, n + 1)
        lit = ("datetime(2024, 1, ["
               + "; ".join(str(v) for v in vals) + "])")
        src = f"A = {lit}; [B, I] = {fn}(A, {k});"
        order = ref_order_num(vals, descend,
                              missing_last=True)[:min(k, n)]
        want_i = np.array([[i + 1] for i in order],
                          dtype=float)
        check("mink_maxk_datetime", src,
              lambda e: arr_eq(e["I"], want_i))
        return
    if kind == "neg_pi":
        # phase of -1-0i is pi in (-pi, pi], not -pi
        src = (f"[B, I] = {fn}([complex(-1, -0) exp(3i) 0], "
               f"3);")
        vals = [complex(-1, -0.0), complex(math.cos(3),
                                          math.sin(3)), 0]
        order = ref_order_num(vals, descend, method="abs",
                              is_complex=True,
                              missing_last=True)
        want_i = np.array([[i + 1 for i in order]],
                          dtype=float)
        check("mink_maxk_neg_pi", src,
              lambda e: arr_eq(e["I"], want_i))
        return
    shape = rng.choice([(1, rng.randint(1, 7)),
                        (rng.randint(1, 7), 1),
                        (rng.randint(1, 4), rng.randint(1, 4))])
    if kind == "complex":
        A = rand_cplx(rng, shape)
    elif kind == "logical":
        A = np.array([rng.random() < 0.5
                      for _ in range(shape[0] * shape[1])]
                     ).reshape(shape)
    elif kind == "abs_tie":
        pool = [-2, 2, -1, 1, 0, -3, 3]
        A = np.array([rng.choice(pool)
                      for _ in range(shape[0] * shape[1])],
                     dtype=float).reshape(shape)
    else:
        A = rand_real(rng, shape)
    dim = rng.choice([None, 1, 2, 3])
    method = ("abs" if kind == "abs_tie"
              else rng.choice([None, "auto", "real", "abs"]))
    use = dim or first_nonsingleton(shape)
    n_op = shape[use - 1] if use <= len(shape) else 1
    k = rng.randint(1, n_op + 2)
    args = f", {k}"
    if dim is not None:
        args += f", {dim}"
    if method is not None:
        args += f", 'ComparisonMethod', '{method}'"
    src = f"A = {mat_lit(A)}; [B, I] = {fn}(A{args});"
    Af = A.astype(float) if A.dtype == bool else A
    padded_shape = shape + (1,) * max(0, use - len(shape))
    padded = np.asarray(Af).reshape(padded_shape)
    moved = np.moveaxis(padded, use - 1, 0)
    n = moved.shape[0]
    take = min(k, n)
    slices = moved.reshape(n, int(np.prod(moved.shape[1:])))
    out = np.empty((take, slices.shape[1]),
                   dtype=slices.dtype)
    idx = np.empty((take, slices.shape[1]))
    for j in range(slices.shape[1]):
        order = ref_order_num(list(slices[:, j]), descend,
                              method=method or "auto",
                              is_complex=np.iscomplexobj(Af),
                              missing_last=True)[:take]
        out[:, j] = slices[order, j]
        idx[:, j] = [i + 1 for i in order]
    out_shape = list(moved.shape)
    out_shape[0] = take
    want_b = np.moveaxis(out.reshape(out_shape), 0, use - 1)
    want_i = np.moveaxis(idx.reshape(out_shape), 0, use - 1)
    if A.dtype == bool:
        want_b = want_b.astype(bool)
    cls = "mink_maxk_abs_tie" if kind == "abs_tie" \
        else "mink_maxk"
    check(cls, src,
          lambda e: arr_eq(e["B"], want_b)
          or arr_eq(e["I"], want_i))


def gen_topkrows(rng):
    kind = rng.choice(["num", "num", "complex", "cellstr",
                       "string", "table"])
    shape = (rng.randint(0, 6), rng.randint(1, 3))
    k = rng.randint(1, shape[0] + 2)
    descend_default = True
    if kind in ("num", "complex"):
        is_c = kind == "complex"
        A = rand_cplx(rng, shape) if is_c \
            else rand_real(rng, shape)
        is_c = bool(np.iscomplexobj(A)
                    and np.any(A.imag != 0))
        rows = [list(r) for r in A]
        lit = mat_lit(A) if shape[0] else \
            f"zeros(0, {shape[1]})"
        text = False
    elif kind == "table":
        A = rand_real(rng, (max(shape[0], 1), 2))
        rows = [list(r) for r in A]
        shape = A.shape
        lit = None
        text = False
        is_c = False
    else:
        rows = [[None if kind == "string"
                 and rng.random() < 0.2
                 else rng.choice(WORDS)
                 for _ in range(shape[1])]
                for _ in range(shape[0])]
        lit = (string_lit(rows) if kind == "string"
               else cellstr_lit(rows)) if shape[0] else \
            (f"strings(0, {shape[1]})" if kind == "string"
             else f"cell(0, {shape[1]})")
        text = True
        is_c = False
    form = rng.choice(["none", "col", "col_dir_scalar",
                       "col_dir_cell", "dir_alone", "method"])
    method = "auto"
    ncols = shape[1]
    if form == "none":
        cols = list(range(ncols))
        signs = [descend_default] * ncols
        args = ""
    elif form == "col":
        cols = rng.sample(range(ncols),
                          rng.randint(1, ncols))
        signs = [True] * len(cols)
        args = ", [" + " ".join(str(c + 1) for c in cols) + "]"
    elif form in ("col_dir_scalar", "col_dir_cell"):
        cols = rng.sample(range(ncols),
                          rng.randint(1, ncols))
        signs = [rng.random() < 0.5 for _ in cols]
        spec = "[" + " ".join(str(c + 1) for c in cols) + "]"
        if form == "col_dir_scalar":
            signs = [signs[0]] * len(cols)
            args = (f", {spec}, "
                    f"'{'descend' if signs[0] else 'ascend'}'")
        else:
            cell = "{" + ", ".join(
                f"'{'descend' if s else 'ascend'}'"
                for s in signs) + "}"
            args = f", {spec}, {cell}"
    elif form == "dir_alone":
        cols = list(range(ncols))
        signs = [False] * ncols
        args = ", 'ascend'"
    else:
        cols = list(range(ncols))
        signs = [True] * ncols
        method = rng.choice(["abs", "real"])
        args = f", 'ComparisonMethod', '{method}'"
    if kind == "table":
        src = (f"T = table({mat_lit(A[:, [0]])}, "
               f"{mat_lit(A[:, [1]])}); "
               f"[B, I] = topkrows(T, {k}{args});")
    else:
        src = f"A = {lit}; [B, I] = topkrows(A, {k}{args});"
    order = row_order(rows, cols, signs, method=method,
                      is_complex=is_c, missing_last=True,
                      text=text)[:k]
    want_i = np.array([[i + 1] for i in order],
                      dtype=float).reshape(-1, 1)
    check(f"topkrows_{kind}", src,
          lambda e: arr_eq(e["I"], want_i))


def gen_empty_shapes(rng):
    cases = [
        ("[B, I] = sort(zeros(0, 3));", (0, 3), (0, 3)),
        ("[B, I] = sort(zeros(3, 0));", (3, 0), (3, 0)),
        ("[B, I] = sort(zeros(1, 0), 'descend');",
         (1, 0), (1, 0)),
        ("[B, I] = sort(zeros(0, 1), 2);", (0, 1), (0, 1)),
        ("[B, I] = sort([]);", (0, 0), (0, 0)),
        ("[B, I] = sortrows(zeros(0, 3));", (0, 3), (0, 1)),
        ("[B, I] = sortrows(zeros(3, 0));", (3, 0), (3, 1)),
        ("[B, I] = mink(zeros(0, 3), 2);", (0, 3), (0, 3)),
        ("[B, I] = mink(zeros(3, 0), 2);", (2, 0), (2, 0)),
        ("[B, I] = maxk(zeros(1, 0), 2);", (1, 0), (1, 0)),
        ("[B, I] = mink(zeros(0, 0), 2);", (0, 0), (0, 0)),
        ("[B, I] = mink(zeros(3, 2), 2, 2);", (3, 2), (3, 2)),
        ("[B, I] = topkrows(zeros(0, 3), 2);",
         (0, 3), (0, 1)),
        ("[B, I] = topkrows(zeros(3, 0), 2);",
         (2, 0), (2, 1)),
        ("[B, I] = sort('');", None, (1, 0)),
        ("[B, I] = sort(cell(0, 2));", (0, 2), (0, 2)),
        ("[B, I] = sortrows(cell(0, 2));", (0, 2), (0, 1)),
        ("[B, I] = topkrows(cell(0, 2), 2);",
         (0, 2), (0, 1)),
    ]
    bool_cases = [
        "x = issorted(zeros(0, 3));",
        "x = issorted(zeros(3, 0));",
        "x = issortedrows(zeros(0, 3));",
        "x = issortedrows(zeros(3, 0));",
        "x = issorted([]);",
    ]
    if rng.random() < 0.25:
        src = rng.choice(bool_cases)
        check("empty_shapes", src,
              lambda e: bool_eq(e["x"], True))
        return
    src, bshape, ishape = rng.choice(cases)

    def validate(e):
        if bshape is not None:
            b = e["B"]
            got = getattr(b, "shape", None)
            if got is None:
                return f"B has no shape: {type(b).__name__}"
            if tuple(got) != bshape:
                return f"B shape {got} != {bshape}"
        i = arr_of(e["I"])
        if i is None or tuple(i.shape) != ishape:
            return (f"I shape "
                    f"{None if i is None else i.shape} "
                    f"!= {ishape}")
        return None
    check("empty_shapes", src, validate)


def gen_errors(rng):
    templates = [
        "[B, I] = sort([3 1], 0);",
        "[B, I] = sort([3 1], -1);",
        "[B, I] = sort([3 1], 1.5);",
        "[B, I] = sort([3 1], NaN);",
        "[B, I] = sort([3 1], Inf);",
        "[B, I] = sort([3 1], [1 2]);",
        "[B, I] = sort([3 1], 'bogus');",
        "[B, I] = sort([3 1], 'MissingPlacement', 'bogus');",
        "[B, I] = sort([3 1], 'ComparisonMethod', 'bogus');",
        "[B, I] = sort([3 1], 'MissingPlacement');",
        "[B, I, J] = sort([3 1]);",
        "B = sort();",
        "[B, I] = sortrows([3 1; 1 2], 0);",
        "[B, I] = sortrows([3 1; 1 2], 3);",
        "[B, I] = sortrows([3 1; 1 2], -3);",
        "[B, I] = sortrows([3 1; 1 2], 1.5);",
        "[B, I] = sortrows([3 1; 1 2], [1 2], {'descend'});",
        "[B, I] = sortrows([3 1; 1 2], -1, 'descend');",
        "[B, I] = sortrows(reshape(1:8, 2, 2, 2));",
        "[B, I] = sortrows([3 1; 1 2], 'bogus');",
        "x = issorted([1; 2], 0);",
        "x = issorted([1; 2], -1);",
        "x = issorted([1; 2], 1.5);",
        "x = issorted([1; 2], 'bogus');",
        "x = issorted([1; 2], 'MissingPlacement', 'bogus');",
        "x = issortedrows([3 1; 1 2], 0);",
        "x = issortedrows([3 1; 1 2], 3);",
        "x = issortedrows([1; 3], -1, 'descend');",
        "x = issortedrows(reshape(1:8, 2, 2, 2));",
        "[B, I] = mink([3 1], 0);",
        "[B, I] = maxk([3 1], 0);",
        "[B, I] = mink([3 1], -1);",
        "[B, I] = mink([3 1], 1.5);",
        "[B, I] = mink([3 1], NaN);",
        "[B, I] = mink([3 1], Inf);",
        "[B, I] = mink([3 1], [1 2]);",
        "[B, I] = mink([3 1], 1, 0);",
        "[B, I] = mink([3 1], 1, 'ComparisonMethod', 'bogus');",
        "[B, I, J] = mink([3 1], 1);",
        "[B, I] = topkrows([3 1; 1 2], 0);",
        "[B, I] = topkrows([3 1; 1 2], -1);",
        "[B, I] = topkrows([3 1; 1 2], 1.5);",
        "[B, I] = topkrows([3 1; 1 2], 1, 0);",
        "[B, I] = topkrows([3 1; 1 2], 1, -1);",
        "[B, I] = topkrows([3 1; 1 2], 1, 3);",
        "[B, I] = topkrows([3 1; 1 2], 1, [1 2], {'descend'});",
        "[B, I] = topkrows([3 1; 1 2], 1, 1, 'bogus');",
    ]
    expect_error("errors", rng.choice(templates))


def gen_sparse_datetime(rng):
    kind = rng.choice(["sparse_sort", "sparse_sortrows",
                       "sparse_mink", "sparse_topkrows",
                       "sparse_issortedrows",
                       "datetime_sort", "datetime_sortrows",
                       "datetime_topkrows", "duration_mink",
                       "duration_issorted"])
    if kind.startswith("sparse"):
        shape = (rng.randint(1, 4), rng.randint(1, 4))
        A = rand_real(rng, shape)
        A[np.isnan(A)] = 0
        lit = f"sparse({mat_lit(A)})"
        if kind == "sparse_sort":
            dim = rng.choice([None, 1, 2])
            src = (f"A = {lit}; [B, I] = sort(A"
                   + opt_args(dim) + ");")
            B, I = sort_ref(A, dim, False, "auto", "auto")
            check(kind, src,
                  lambda e: arr_eq(e["B"], B)
                  or arr_eq(e["I"], I))
        elif kind == "sparse_sortrows":
            src = f"A = {lit}; [B, I] = sortrows(A);"
            order = row_order([list(r) for r in A],
                              list(range(shape[1])),
                              [False] * shape[1])
            want_i = np.array([[i + 1] for i in order],
                              dtype=float)
            check(kind, src,
                  lambda e: arr_eq(e["I"], want_i))
        elif kind == "sparse_mink":
            k = rng.randint(1, shape[0] + 1)
            src = f"A = {lit}; [B, I] = mink(A, {k});"
            if shape[0] == 1:
                order = ref_order_num(list(A[0]), False,
                                      missing_last=True)
                want_i = np.array(
                    [[i + 1 for i in order[:k]]], dtype=float)
            else:
                take = min(k, shape[0])
                want_i = np.array(
                    [[ref_order_num(list(A[:, j]), False,
                                    missing_last=True)[t] + 1
                      for j in range(shape[1])]
                     for t in range(take)], dtype=float)
            check(kind, src,
                  lambda e: arr_eq(e["I"], want_i))
        elif kind == "sparse_topkrows":
            k = rng.randint(1, shape[0] + 1)
            src = f"A = {lit}; [B, I] = topkrows(A, {k});"
            order = row_order([list(r) for r in A],
                              list(range(shape[1])),
                              [True] * shape[1],
                              missing_last=True)[:k]
            want_i = np.array([[i + 1] for i in order],
                              dtype=float)
            check(kind, src,
                  lambda e: arr_eq(e["I"], want_i))
        else:
            src = f"A = {lit}; x = issortedrows(A);"
            order = row_order([list(r) for r in A],
                              list(range(shape[1])),
                              [False] * shape[1])
            check(kind, src,
                  lambda e: bool_eq(
                      e["x"], order == list(range(shape[0]))))
        return
    n = rng.randint(1, 6)
    vals = [rng.randint(1, 28) for _ in range(n)]
    if kind.startswith("datetime"):
        lit = ("datetime(2024, 1, ["
               + "; ".join(str(v) for v in vals) + "])")
    else:
        lit = "hours([" + "; ".join(str(v) for v in vals) + "])"
    if kind == "datetime_sort":
        src = f"A = {lit}; [B, I] = sort(A, 'descend');"
        order = ref_order_num(vals, True)
        want_i = np.array([[i + 1] for i in order],
                          dtype=float)
        check(kind, src, lambda e: arr_eq(e["I"], want_i))
    elif kind == "datetime_sortrows":
        src = f"A = {lit}; [B, I] = sortrows(A);"
        order = ref_order_num(vals, False)
        want_i = np.array([[i + 1] for i in order],
                          dtype=float)
        check(kind, src, lambda e: arr_eq(e["I"], want_i))
    elif kind == "datetime_topkrows":
        k = rng.randint(1, n + 1)
        src = f"A = {lit}; [B, I] = topkrows(A, {k});"
        order = ref_order_num(vals, True,
                              missing_last=True)[:k]
        want_i = np.array([[i + 1] for i in order],
                          dtype=float)
        check(kind, src, lambda e: arr_eq(e["I"], want_i))
    elif kind == "duration_mink":
        k = rng.randint(1, n + 1)
        src = f"A = {lit}; [B, I] = mink(A, {k});"
        order = ref_order_num(vals, False,
                              missing_last=True)[:min(k, n)]
        want_i = np.array([[i + 1] for i in order],
                          dtype=float)
        check(kind, src, lambda e: arr_eq(e["I"], want_i))
    else:
        src = f"A = {lit}; x = issorted(A);"
        check(kind, src,
              lambda e: bool_eq(e["x"], vals == sorted(vals)))


GENS = [
    (gen_sort_real, 220),
    (gen_sort_complex, 180),
    (gen_sort_text_logical, 150),
    (gen_sort_string_options, 80),
    (gen_sortrows_num, 200),
    (gen_sortrows_text_table, 100),
    (gen_issorted_num, 180),
    (gen_issorted_typed, 80),
    (gen_issorted_rows_mode, 50),
    (gen_issortedrows_num, 150),
    (gen_issortedrows_typed, 50),
    (gen_mink_maxk, 200),
    (gen_topkrows, 150),
    (gen_empty_shapes, 70),
    (gen_errors, 100),
    (gen_sparse_datetime, 80),
]


def main():
    seeds = [int(s) for s in sys.argv[1:]] or [214214, 2718, 42]
    grand_cases = grand_mism = 0
    for seed in seeds:
        rng = random.Random(seed)
        MISM.clear()
        CLASS_N.clear()
        for gen, n in GENS:
            for _ in range(n):
                gen(rng)
        cases = sum(CLASS_N.values())
        grand_cases += cases
        grand_mism += len(MISM)
        print(f"seed {seed}: {cases} cases, "
              f"{len(MISM)} mismatches")
        by_class = Counter(c for c, _, _ in MISM)
        for cls in sorted(CLASS_N):
            print(f"  {cls}: {by_class.get(cls, 0)}/"
                  f"{CLASS_N[cls]}")
        shown = Counter()
        for cls, src, why in MISM:
            if shown[cls] < 2:
                print(f"    [{cls}] {src[:170]} -> {why[:170]}")
                shown[cls] += 1
    print(f"TOTAL: {grand_mism}/{grand_cases} mismatches")
    return 1 if grand_mism else 0


if __name__ == "__main__":
    sys.exit(main())
