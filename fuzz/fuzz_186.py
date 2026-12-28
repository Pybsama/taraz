#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Lane-2 seeded differential fuzz, Plan-2 step 186: the set
family (unique, ismember, intersect, union, setdiff, setxor,
ismembertol).

Oracle: the MathWorks documented contract, implemented
independently below from the documentation (not from mr.py):

  - Elements are taken in column-major linear order; 'rows'
    treats each row as one entity.  NaN (either part, for
    complex) is missing and distinct from everything, itself
    included, unless TreatMissingAsDistinct=false, which
    groups missing values (documented for the binary set
    functions and ismember, and for unique since R2026a).
    -0 equals 0; the reported value comes from the first
    occurrence (the last under unique's 'last' and under
    'legacy', which also makes ia/ib/ic row vectors).
  - 'sorted' (default) orders ascending, missing last; complex
    values order by magnitude then phase angle in (-pi, pi],
    per column under 'rows'.  'stable' keeps first-appearance
    order (setxor: A-only values in A order, then B-only in B
    order; intersect in A order).
  - Orientation: unique's C is a row vector iff A is one
    (1-by-n, n may be 0; [] itself gives []), else a column;
    union/intersect/setxor C is a row iff both inputs are row
    vectors; setdiff C follows A.  ia/ib/ic are column vectors
    (row under 'legacy').  ismember Lia/Locb have A's size
    (a column under 'rows'); Locb is the lowest index in B,
    0 when absent.
  - ismembertol: u,v within tolerance iff
    abs(u-v) <= tol*DS, DS defaulting to max(abs([A(:);B(:)]))
    (per column under ByRows; MATLAB max ignores NaN), tol
    defaulting to 1e-12; DataScale overrides DS (a vector per
    column under ByRows, Inf ignores a column); NaN is within
    tolerance of nothing, equal infinities are within.
    OutputAllIndices makes LocB a cell array of index columns
    (0 when no match).  The single Locb choice among several
    matches is undocumented; the harness expects the nearest
    match, then the lowest index (MathWorks Answers), so that
    choice is pinned, not independently witnessed.

The set names are core builtins in mr.py and an ext module
cannot override a core builtin (the loader raises on a name
collision), so mismatches found here are core defects for the
coordinator; see ext_fuzz186.py for the classified list with
minimal repros and test_fuzz_186.py for the guard.

    python3 fuzz_186.py [seed]

Exit 0 = 0 mismatches; prints case/mismatch counts by class.
"""
import math
import sys
import warnings

import numpy as np

import mr

warnings.filterwarnings("ignore")

SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 186186
rng = np.random.default_rng(SEED)

cases = {}
mismatches = []


def case(cls, ok, detail=""):
    cases[cls] = cases.get(cls, 0) + 1
    if not ok:
        mismatches.append((cls, detail))


# ----------------------------------------------------- reference
def is_missing(x):
    if isinstance(x, complex):
        return math.isnan(x.real) or math.isnan(x.imag)
    return isinstance(x, float) and math.isnan(x)


def norm_key(x, missing_equal):
    """Grouping key; None = distinct from everything."""
    if is_missing(x):
        return ("missing",) if missing_equal else None
    if isinstance(x, tuple):          # a row
        if any(is_missing(v) for v in x) and not missing_equal:
            return None
        return tuple(norm_key(v, True) for v in x)
    if isinstance(x, complex):
        return (0.0 if x.real == 0 else x.real,
                0.0 if x.imag == 0 else x.imag)
    if isinstance(x, float):
        return (0.0 if x == 0 else x, 0.0)
    return x


def sort_key(x, cx=False):
    if isinstance(x, tuple):
        return tuple(sort_key(v, cx) for v in x)
    if is_missing(x):
        return (1, 0.0, 0.0)
    if isinstance(x, complex) or cx:
        z = complex(x)
        ang = math.atan2(z.imag, z.real)
        if ang == -math.pi:
            ang = math.pi
        return (0, abs(z), ang)
    if isinstance(x, str):
        return (0, x, 0.0)
    return (0, float(x), 0.0)


class Groups:
    """Distinct items in first-appearance order."""

    def __init__(self, items, missing_equal=False):
        # items: list of (value, 1-based index)
        self.groups = []
        self.by_key = {}
        for value, idx in items:
            key = norm_key(value, missing_equal)
            if key is not None and key in self.by_key:
                self.by_key[key]["last"] = (value, idx)
                continue
            g = {"key": key, "first": (value, idx),
                 "last": (value, idx)}
            self.groups.append(g)
            if key is not None:
                self.by_key[key] = g


def ordered(groups, order):
    if order == "stable":
        return list(groups)
    return sorted(groups, key=lambda g: sort_key(g["first"][0]))


def pack(values, row, rows=False, ncols=None, kind="float",
         empty00=False):
    if rows:
        if not values:
            return np.empty((0, ncols),
                            dtype=bool if kind == "bool" else
                            complex if kind == "complex" else float)
        return np.array([list(v) for v in values],
                        dtype=bool if kind == "bool" else
                        complex if kind == "complex" else float)
    if kind == "char":
        return "".join(values)
    if kind == "cellstr":
        return list(values)
    dtype = bool if kind == "bool" else \
        complex if kind == "complex" else float
    if not values and empty00:
        return np.empty((0, 0), dtype=dtype)
    if row:
        return np.array([values], dtype=dtype).reshape(1, -1)
    return np.array(values, dtype=dtype).reshape(-1, 1)


def idx_vec(indices, legacy=False):
    if legacy:
        return np.array([float(i) for i in indices]).reshape(1, -1)
    return np.array([float(i) for i in indices]).reshape(-1, 1)


def items_of(A, rows):
    """(value, index) list, column-major (or per row)."""
    A = np.asarray(A)
    if rows:
        return [(tuple(A[i].tolist()), i + 1)
                for i in range(A.shape[0])]
    flat = A.ravel(order="F")
    return [(x.item() if hasattr(x, "item") else x, i + 1)
            for i, x in enumerate(flat)]


def kind_of(A):
    A = np.asarray(A)
    if A.dtype == bool:
        return "bool"
    if np.iscomplexobj(A):
        return "complex"
    return "float"


def ref_unique(A, order="sorted", occurrence="first", rows=False,
               legacy=False, missing_equal=False, kind=None):
    kind = kind or kind_of(A)
    items = items_of(A, rows)
    gs = Groups(items, missing_equal)
    ordr = ordered(gs.groups, order)
    pick = occurrence
    values = [g[pick][0] for g in ordr]
    shape = np.asarray(A).shape
    is_row = len(shape) == 2 and shape[0] == 1
    C = pack(values, is_row, rows,
             np.asarray(A).shape[1] if rows else None, kind,
             empty00=(shape == (0, 0) and not rows))
    ia = idx_vec([g[pick][1] for g in ordr], legacy)
    place = {id(g): i + 1 for i, g in enumerate(ordr)}
    distinct = [g for g in gs.groups if g["key"] is None]
    ic = []
    for value, _i in items:
        key = norm_key(value, missing_equal)
        g = distinct.pop(0) if key is None else gs.by_key[key]
        ic.append(place[id(g)])
    return {"c": C, "ia": ia, "ic": idx_vec(ic, legacy)}


def ref_binary(name, A, B, order="sorted", rows=False,
               legacy=False, missing_equal=False, kind=None):
    kind = kind or ("complex" if "complex" in
                    (kind_of(A), kind_of(B)) else
                    "bool" if kind_of(A) == kind_of(B) == "bool"
                    else "float")
    ga = Groups(items_of(A, rows), missing_equal)
    gb = Groups(items_of(B, rows), missing_equal)
    if name == "union":
        entries = [(g, "a") for g in ga.groups] + [
            (g, "b") for g in gb.groups
            if g["key"] is None or g["key"] not in ga.by_key]
    elif name == "intersect":
        entries = [(g, "ab") for g in ga.groups
                   if g["key"] is not None
                   and g["key"] in gb.by_key]
    elif name == "setdiff":
        entries = [(g, "a") for g in ga.groups
                   if g["key"] is None
                   or g["key"] not in gb.by_key]
    else:  # setxor
        entries = [(g, "a") for g in ga.groups
                   if g["key"] is None
                   or g["key"] not in gb.by_key] + [
            (g, "b") for g in gb.groups
            if g["key"] is None or g["key"] not in ga.by_key]
    if order == "sorted":
        entries = sorted(
            entries,
            key=lambda e: sort_key(e[0]["first"][0],
                                   kind == "complex"))
    pick = "last" if legacy else "first"
    values = [g[pick][0] for g, _s in entries]
    a_row = np.asarray(A).shape[0] == 1 \
        if np.asarray(A).ndim == 2 else False
    b_row = np.asarray(B).shape[0] == 1 \
        if np.asarray(B).ndim == 2 else False
    row = a_row if name == "setdiff" else (a_row and b_row)
    empty00 = np.asarray(A).shape == (0, 0) \
        and np.asarray(B).shape == (0, 0)
    C = pack(values, row, rows,
             np.asarray(A).shape[1] if rows else None, kind,
             empty00=empty00)
    out = {"c": C,
           "ia": idx_vec([g[pick][1] for g, s in entries
                          if s in ("a", "ab")], legacy)}
    if name != "setdiff":
        out["ib"] = idx_vec([
            gb.by_key[g["key"]][pick][1] if s == "ab"
            else g[pick][1]
            for g, s in entries if s in ("b", "ab")], legacy)
    return out


def ref_ismember(A, B, rows=False, missing_equal=False):
    first_in_b = {}
    for value, idx in items_of(B, rows):
        key = norm_key(value, missing_equal)
        if key is not None and key not in first_in_b:
            first_in_b[key] = idx
    lia, loc = [], []
    for value, _i in items_of(A, rows):
        key = norm_key(value, missing_equal)
        hit = first_in_b.get(key, 0) if key is not None else 0
        lia.append(hit != 0)
        loc.append(float(hit))
    shape = (len(lia), 1) if rows else np.asarray(A).shape
    return {"l": np.array(lia, dtype=bool).reshape(shape, order="F"),
            "loc": np.array(loc).reshape(shape, order="F")}


def ref_ismembertol(A, B, tol=1e-12, by_rows=False, data_scale=None,
                    all_idx=False):
    A = np.asarray(A, dtype=float)
    B = np.asarray(B, dtype=float)
    if by_rows:
        a_items = [list(r) for r in A]
        b_items = [list(r) for r in B]
        ncols = A.shape[1]
        if data_scale is None:
            both = np.vstack([A, B]) if A.shape[0] + B.shape[0] \
                else np.empty((0, ncols))
            scales = []
            for j in range(ncols):
                col = np.abs(both[:, j])
                col = col[~np.isnan(col)]
                scales.append(float(col.max()) if col.size else 0.0)
        elif np.isscalar(data_scale):
            scales = [float(data_scale)] * ncols
        else:
            scales = [float(x) for x in data_scale]
        shape = (A.shape[0], 1)
    else:
        a_items = [[float(x)] for x in A.ravel(order="F")]
        b_items = [[float(x)] for x in B.ravel(order="F")]
        if data_scale is None:
            pool = np.abs(np.concatenate(
                [A.ravel(), B.ravel()])) if A.size + B.size \
                else np.empty(0)
            pool = pool[~np.isnan(pool)]
            scales = [float(pool.max()) if pool.size else 0.0]
        else:
            scales = [float(data_scale)]
        shape = A.shape

    def within(u, v):
        for x, y, ds in zip(u, v, scales):
            if x == y:
                continue
            if math.isnan(x) or math.isnan(y):
                return False
            if abs(x - y) > tol * ds:
                return False
        return True

    def distance(u, v):
        worst = 0.0
        for x, y, ds in zip(u, v, scales):
            if x == y:
                continue
            denom = tol * ds
            worst = max(worst, abs(x - y) / denom
                        if denom else math.inf)
        return worst

    lia, loc, cells = [], [], []
    for u in a_items:
        hits = [j for j, v in enumerate(b_items) if within(u, v)]
        lia.append(bool(hits))
        loc.append(float(min(hits, key=lambda j: (
            distance(u, b_items[j]), j)) + 1) if hits else 0.0)
        cells.append([j + 1 for j in hits] or [0])
    out = {"l": np.array(lia, dtype=bool).reshape(shape, order="F")}
    if all_idx:
        out["loc"] = ("cells", shape, cells)
    else:
        out["loc"] = np.array(loc).reshape(shape, order="F")
    return out


# ------------------------------------------------------- calling
def num(v):
    was_complex = isinstance(v, complex)
    v = complex(v)
    def part(x):
        if math.isnan(x):
            return "NaN"
        if math.isinf(x):
            return "Inf" if x > 0 else "-Inf"
        return repr(float(x))
    if v.imag == 0 and not was_complex:
        return part(v.real)
    return f"complex({part(v.real)},{part(v.imag)})"


def lit(A):
    A = np.asarray(A)
    if A.size == 0:
        if A.ndim != 2:
            return "[]"
        z = f"zeros({A.shape[0]},{A.shape[1]})"
        return f"complex({z},{z})" if np.iscomplexobj(A) else z
    if A.ndim > 2:
        flat = A.ravel(order="F")
        return (f"reshape({lit(flat.reshape(1, -1))},"
                f"{','.join(map(str, A.shape))})")
    if A.dtype == bool:
        rows = [" ".join("true" if x else "false" for x in row)
                for row in A]
    elif np.iscomplexobj(A):
        rows = [" ".join(num(complex(x)) for x in row) for row in A]
    else:
        rows = [" ".join(num(float(x)) for x in row) for row in A]
    return "[" + ";".join(rows) + "]"


def same(got, exp):
    """Exact comparison incl. dtype kind and zero signbits."""
    if isinstance(exp, str):
        return isinstance(got, str) and got == exp
    if isinstance(exp, list):            # cellstr column
        try:
            return [row[0] for row in got.data] == exp
        except Exception:                # noqa: BLE001
            return False
    if isinstance(exp, tuple):           # ismembertol cells
        _tag, shape, cells = exp
        try:
            if got.shape != shape:
                return False
            flat = [got.data[i][j]
                    for j in range(shape[1])
                    for i in range(shape[0])]
            return all(
                np.asarray(cell).shape == (len(want), 1)
                and np.asarray(cell, dtype=float).ravel().tolist()
                == [float(w) for w in want]
                for cell, want in zip(flat, cells))
        except Exception:                # noqa: BLE001
            return False
    if not isinstance(got, np.ndarray):
        return False
    if got.shape != exp.shape:
        return False
    if (got.dtype == bool) != (exp.dtype == bool):
        return False
    if np.iscomplexobj(got) != np.iscomplexobj(exp):
        return False
    g = got.astype(complex).ravel()
    e = exp.astype(complex).ravel()
    for x, y in zip(g, e):
        for a, b in ((x.real, y.real), (x.imag, y.imag)):
            if math.isnan(a) and math.isnan(b):
                continue
            if a != b:
                return False
            if a == 0 and math.copysign(1, a) != math.copysign(1, b):
                return False
    return True


def check(cls, src, expected):
    try:
        env = mr.run_source(src).env
    except Exception as exc:             # noqa: BLE001
        case(cls, False, f"{src} -> ERROR {exc}")
        return
    bad = [k for k, exp in expected.items()
           if k not in env or not same(env[k], exp)]
    case(cls, not bad,
         f"{src} -> bad {bad} got "
         + ", ".join(f"{k}={env.get(k)!r}"[:90] for k in bad)
         + " want "
         + ", ".join(f"{k}={expected[k]!r}"[:90] for k in bad))


def check_err(cls, src):
    try:
        mr.run_source(src)
    except mr.EvalError:
        case(cls, True)
    except Exception as exc:             # noqa: BLE001
        case(cls, False, f"{src} -> wrong error {exc!r}")
    else:
        case(cls, False, f"{src} -> no error")


# ------------------------------------------------------- generators
POOL = [0.0, -0.0, 1.0, 2.0, 3.0, -1.0, 2.5, np.nan, np.inf,
        -np.inf, 1.0, 2.0, 3.0, 0.0]
CPOOL = [0j, 1 + 1j, 1 - 1j, 2 + 0j, -1j, 1j, 2 - 2j, 1 + 1j,
         complex(np.nan, 1), complex(1, np.nan), complex(np.inf, 1),
         -2 + 0j, 0 - 0j]


def rand_mat(shape, pool=POOL, dtype=float):
    vals = [pool[int(rng.integers(len(pool)))]
            for _ in range(int(np.prod(shape)) if shape else 0)]
    return np.array(vals, dtype=dtype).reshape(shape)


def flags(*opts):
    return "".join(f",'{o}'" for o in opts if o)


SHAPES = [(1, 1), (1, 5), (6, 1), (3, 4), (4, 3), (2, 2), (1, 9),
          (8, 1), (2, 3, 2), (1, 1, 4)]
EMPTY = [(0, 0), (1, 0), (0, 1), (0, 3), (3, 0)]

# unique, real
for _ in range(700):
    shape = SHAPES[int(rng.integers(len(SHAPES)))]
    A = rand_mat(shape)
    order = str(rng.choice(["sorted", "stable"]))
    occ = str(rng.choice(["first", "last"]))
    show_order, show_occ = rng.random() < 0.8, rng.random() < 0.8
    src = f"[c,ia,ic]=unique({lit(A)}" + flags(
        order if show_order else None,
        occ if show_occ else None) + ");"
    check("unique_real", src,
          ref_unique(A, order if show_order else "sorted",
                     occ if show_occ else "first"))
for shape in EMPTY:
    for order in ("sorted", "stable"):
        A = np.zeros(shape)
        check("unique_real",
              f"[c,ia,ic]=unique({lit(A)},'{order}');",
              ref_unique(A, order))

# unique, rows
for _ in range(350):
    m, k = int(rng.integers(0, 7)), int(rng.integers(1, 4))
    pool = [tuple(rand_mat((k,)).tolist())
            for _ in range(int(rng.integers(1, 5)))]
    A = np.array([pool[int(rng.integers(len(pool)))]
                  for _ in range(m)], dtype=float).reshape(m, k)
    order = str(rng.choice(["sorted", "stable"]))
    occ = str(rng.choice(["first", "last"]))
    src = (f"[c,ia,ic]=unique({lit(A)},'rows'"
           + flags(order, occ) + ");")
    check("unique_rows", src, ref_unique(A, order, occ, rows=True))

# unique, TreatMissingAsDistinct (R2026a)
for _ in range(120):
    rows = rng.random() < 0.4
    if rows:
        A = rand_mat((int(rng.integers(1, 6)), 2))
    else:
        A = rand_mat(SHAPES[int(rng.integers(8))])
    order = str(rng.choice(["sorted", "stable"]))
    occ = str(rng.choice(["first", "last"]))
    tf = bool(rng.random() < 0.7)
    src = (f"[c,ia,ic]=unique({lit(A)}"
           + flags("rows" if rows else None, order, occ)
           + f",'TreatMissingAsDistinct',"
             f"{'true' if tf else 'false'});")
    check("unique_treatmissing", src,
          ref_unique(A, order, occ, rows=rows,
                     missing_equal=not tf))

# binary set ops, real
BIN = ("union", "intersect", "setdiff", "setxor")
for _ in range(900):
    name = str(rng.choice(BIN))
    A = rand_mat(SHAPES[int(rng.integers(8))])
    B = rand_mat(SHAPES[int(rng.integers(8))])
    order = str(rng.choice(["sorted", "stable"]))
    miss = rng.random() < 0.25
    outs = "[c,ia]=" if name == "setdiff" else "[c,ia,ib]="
    src = (f"{outs}{name}({lit(A)},{lit(B)}" + flags(order)
           + (",'TreatMissingAsDistinct',false" if miss else "")
           + ");")
    check("binary_real", src,
          ref_binary(name, A, B, order, missing_equal=miss))
for name in BIN:
    for sa in EMPTY + [(1, 3), (3, 1)]:
        for sb in EMPTY + [(1, 2), (2, 1)]:
            A, B = rand_mat(sa), rand_mat(sb)
            outs = "[c,ia]=" if name == "setdiff" else "[c,ia,ib]="
            check("binary_empty",
                  f"{outs}{name}({lit(A)},{lit(B)});",
                  ref_binary(name, A, B))

# binary, rows
for _ in range(400):
    name = str(rng.choice(BIN))
    k = int(rng.integers(1, 4))
    pool = [tuple(rand_mat((k,)).tolist())
            for _ in range(int(rng.integers(1, 6)))]
    A = np.array([pool[int(rng.integers(len(pool)))]
                  for _ in range(int(rng.integers(0, 6)))],
                 dtype=float).reshape(-1, k)
    B = np.array([pool[int(rng.integers(len(pool)))]
                  for _ in range(int(rng.integers(0, 6)))],
                 dtype=float).reshape(-1, k)
    order = str(rng.choice(["sorted", "stable"]))
    miss = rng.random() < 0.25
    outs = "[c,ia]=" if name == "setdiff" else "[c,ia,ib]="
    src = (f"{outs}{name}({lit(A)},{lit(B)},'rows'"
           + flags(order)
           + (",'TreatMissingAsDistinct',false" if miss else "")
           + ");")
    check("binary_rows", src,
          ref_binary(name, A, B, order, rows=True,
                     missing_equal=miss))

# ismember
for _ in range(450):
    A = rand_mat(SHAPES[int(rng.integers(len(SHAPES)))])
    B = rand_mat(SHAPES[int(rng.integers(8))])
    miss = rng.random() < 0.25
    src = (f"[l,loc]=ismember({lit(A)},{lit(B)}"
           + (",'TreatMissingAsDistinct',false" if miss else "")
           + ");")
    check("ismember", src, ref_ismember(A, B, missing_equal=miss))
for _ in range(250):
    k = int(rng.integers(1, 4))
    pool = [tuple(rand_mat((k,)).tolist())
            for _ in range(int(rng.integers(1, 6)))]
    A = np.array([pool[int(rng.integers(len(pool)))]
                  for _ in range(int(rng.integers(0, 6)))],
                 dtype=float).reshape(-1, k)
    B = np.array([pool[int(rng.integers(len(pool)))]
                  for _ in range(int(rng.integers(0, 6)))],
                 dtype=float).reshape(-1, k)
    miss = rng.random() < 0.25
    src = (f"[l,loc]=ismember({lit(A)},{lit(B)},'rows'"
           + (",'TreatMissingAsDistinct',false" if miss else "")
           + ");")
    check("ismember_rows", src,
          ref_ismember(A, B, rows=True, missing_equal=miss))

# legacy (last occurrence, row index vectors; C orientation
# pinned only where documented: unique follows A, binary both-row)
for _ in range(200):
    A = rand_mat(SHAPES[int(rng.integers(8))])
    order = str(rng.choice(["sorted", "stable"]))
    with_order = rng.random() < 0.5
    src = (f"[c,ia,ic]=unique({lit(A)}"
           + flags(order if with_order else None, "legacy") + ");")
    check("legacy", src,
          ref_unique(A, order if with_order else "sorted",
                     "last", legacy=True))
for _ in range(200):
    name = str(rng.choice(BIN))
    A = rand_mat((1, int(rng.integers(0, 7))))
    B = rand_mat((1, int(rng.integers(0, 7))))
    outs = "[c,ia]=" if name == "setdiff" else "[c,ia,ib]="
    check("legacy", f"{outs}{name}({lit(A)},{lit(B)},'legacy');",
          ref_binary(name, A, B, legacy=True))

# complex: unique / binary / ismember, element and rows
for _ in range(300):
    A = rand_mat(SHAPES[int(rng.integers(8))], CPOOL, complex)
    order = str(rng.choice(["sorted", "stable"]))
    occ = str(rng.choice(["first", "last"]))
    check("complex_unique",
          f"[c,ia,ic]=unique({lit(A)}" + flags(order, occ) + ");",
          ref_unique(A, order, occ))
for _ in range(150):
    m, k = int(rng.integers(1, 6)), int(rng.integers(1, 4))
    pool = [tuple(rand_mat((k,), CPOOL, complex).tolist())
            for _ in range(int(rng.integers(1, 5)))]
    A = np.array([pool[int(rng.integers(len(pool)))]
                  for _ in range(m)], dtype=complex).reshape(m, k)
    order = str(rng.choice(["sorted", "stable"]))
    check("complex_rows",
          f"[c,ia,ic]=unique({lit(A)},'rows','{order}');",
          ref_unique(A, order, rows=True))
for _ in range(400):
    name = str(rng.choice(BIN))
    A = rand_mat(SHAPES[int(rng.integers(8))], CPOOL, complex)
    B = rand_mat(SHAPES[int(rng.integers(8))], CPOOL, complex)
    if rng.random() < 0.3:
        B = np.real(B)
    order = str(rng.choice(["sorted", "stable"]))
    outs = "[c,ia]=" if name == "setdiff" else "[c,ia,ib]="
    check("complex_binary",
          f"{outs}{name}({lit(A)},{lit(B)},'{order}');",
          ref_binary(name, A, B, order))
for _ in range(200):
    A = rand_mat(SHAPES[int(rng.integers(8))], CPOOL, complex)
    B = rand_mat(SHAPES[int(rng.integers(8))], CPOOL, complex)
    check("complex_ismember",
          f"[l,loc]=ismember({lit(A)},{lit(B)});",
          ref_ismember(A, B))
for _ in range(100):
    k = int(rng.integers(1, 4))
    pool = [tuple(rand_mat((k,), CPOOL, complex).tolist())
            for _ in range(int(rng.integers(1, 5)))]
    A = np.array([pool[int(rng.integers(len(pool)))]
                  for _ in range(int(rng.integers(0, 5)))],
                 dtype=complex).reshape(-1, k)
    B = np.array([pool[int(rng.integers(len(pool)))]
                  for _ in range(int(rng.integers(0, 5)))],
                 dtype=complex).reshape(-1, k)
    name = str(rng.choice(BIN + ("ismember",)))
    if name == "ismember":
        check("complex_rows",
              f"[l,loc]=ismember({lit(A)},{lit(B)},'rows');",
              ref_ismember(A, B, rows=True))
    else:
        outs = "[c,ia]=" if name == "setdiff" else "[c,ia,ib]="
        check("complex_rows",
              f"{outs}{name}({lit(A)},{lit(B)},'rows');",
              ref_binary(name, A, B, rows=True))

# logical / char / cellstr
for _ in range(120):
    A = rng.random(SHAPES[int(rng.integers(8))]) < 0.5
    B = rng.random(SHAPES[int(rng.integers(8))]) < 0.5
    which = rng.random()
    if which < 0.4:
        check("logical", f"[c,ia,ic]=unique({lit(A)});",
              ref_unique(A))
    elif which < 0.8:
        name = str(rng.choice(BIN))
        outs = "[c,ia]=" if name == "setdiff" else "[c,ia,ib]="
        check("logical", f"{outs}{name}({lit(A)},{lit(B)});",
              ref_binary(name, A, B))
    else:
        check("logical", f"[l,loc]=ismember({lit(A)},{lit(B)});",
              ref_ismember(A, B))
WORDS = ["ant", "bee", "cat", "ant", "dog", "bee", "elk"]
for _ in range(120):
    a = [WORDS[int(rng.integers(len(WORDS)))]
         for _ in range(int(rng.integers(0, 6)))]
    b = [WORDS[int(rng.integers(len(WORDS)))]
         for _ in range(int(rng.integers(0, 6)))]
    la = "{" + ",".join(f"'{w}'" for w in a) + "}" if a else "{}"
    lb = "{" + ",".join(f"'{w}'" for w in b) + "}" if b else "{}"
    # reference over string items (column cell result)
    def s_items(words):
        return [(w, i + 1) for i, w in enumerate(words)]
    which = rng.random()
    order = str(rng.choice(["sorted", "stable"]))
    if which < 0.4:
        gs = Groups(s_items(a))
        ordr = ordered(gs.groups, order)
        exp = {"c": [g["first"][0] for g in ordr],
               "ia": idx_vec([g["first"][1] for g in ordr])}
        place = {id(g): i + 1 for i, g in enumerate(ordr)}
        exp["ic"] = idx_vec([place[id(gs.by_key[w])] for w in a])
        check("cellstr", f"[c,ia,ic]=unique({la},'{order}');", exp)
    elif which < 0.8:
        name = str(rng.choice(BIN))
        ga, gb = Groups(s_items(a)), Groups(s_items(b))
        if name == "union":
            ent = [(g, "a") for g in ga.groups] + [
                (g, "b") for g in gb.groups if g["key"] not in ga.by_key]
        elif name == "intersect":
            ent = [(g, "ab") for g in ga.groups if g["key"] in gb.by_key]
        elif name == "setdiff":
            ent = [(g, "a") for g in ga.groups
                   if g["key"] not in gb.by_key]
        else:
            ent = [(g, "a") for g in ga.groups
                   if g["key"] not in gb.by_key] + [
                (g, "b") for g in gb.groups if g["key"] not in ga.by_key]
        if order == "sorted":
            ent = sorted(ent, key=lambda e: sort_key(e[0]["first"][0]))
        exp = {"c": [g["first"][0] for g, _s in ent],
               "ia": idx_vec([g["first"][1] for g, s in ent
                              if s in ("a", "ab")])}
        if name != "setdiff":
            exp["ib"] = idx_vec([
                gb.by_key[g["key"]]["first"][1] if s == "ab"
                else g["first"][1]
                for g, s in ent if s in ("b", "ab")])
        outs = "[c,ia]=" if name == "setdiff" else "[c,ia,ib]="
        check("cellstr", f"{outs}{name}({la},{lb},'{order}');", exp)
    else:
        first = {}
        for w, i in s_items(b):
            first.setdefault(w, i)
        exp = {"l": np.array([w in first for w in a],
                             dtype=bool).reshape(1, -1),
               "loc": np.array([float(first.get(w, 0)) for w in a])
               .reshape(1, -1)}
        if not a:
            exp = {"l": np.empty((0, 0), dtype=bool),
                   "loc": np.empty((0, 0))}
        check("cellstr", f"[l,loc]=ismember({la},{lb});", exp)
for _ in range(80):
    a = "".join(str(rng.choice(list("abcde")))
                for _ in range(int(rng.integers(0, 8))))
    b = "".join(str(rng.choice(list("abcde")))
                for _ in range(int(rng.integers(0, 8))))
    order = str(rng.choice(["sorted", "stable"]))
    if rng.random() < 0.5:
        gs = Groups([(ch, i + 1) for i, ch in enumerate(a)])
        ordr = ordered(gs.groups, order)
        exp = {"c": "".join(g["first"][0] for g in ordr),
               "ia": idx_vec([g["first"][1] for g in ordr])}
        place = {id(g): i + 1 for i, g in enumerate(ordr)}
        exp["ic"] = idx_vec([place[id(gs.by_key[ch])] for ch in a])
        check("char", f"[c,ia,ic]=unique('{a}','{order}');", exp)
    else:
        first = {}
        for i, ch in enumerate(b):
            first.setdefault(ch, i + 1)
        exp = {"l": np.array([ch in first for ch in a],
                             dtype=bool).reshape(1, -1),
               "loc": np.array([float(first.get(ch, 0))
                                for ch in a]).reshape(1, -1)}
        check("char", f"[l,loc]=ismember('{a}','{b}');", exp)

# ismembertol, elementwise
for _ in range(500):
    A = np.round(rng.normal(0, 5, SHAPES[int(rng.integers(8))]), 2)
    B = np.round(rng.normal(0, 5, SHAPES[int(rng.integers(8))]), 2)
    for M in (A, B):
        r = rng.random(M.shape)
        M[r < 0.06] = np.nan
        M[(r >= 0.06) & (r < 0.09)] = np.inf
    tol = float(rng.choice([1e-12, 1e-6, 0.01, 0.1, 0.5]))
    ds = rng.choice([None, 1.0, 10.0, 0.0])
    all_idx = bool(rng.random() < 0.3)
    src = f"[l,loc]=ismembertol({lit(A)},{lit(B)},{tol!r}"
    if ds is not None:
        src += f",'DataScale',{float(ds)!r}"
    if all_idx:
        src += ",'OutputAllIndices',true"
    src += ");"
    check("ismembertol", src,
          ref_ismembertol(A, B, tol, data_scale=ds,
                          all_idx=all_idx))
# default tol
for _ in range(60):
    A = rng.normal(0, 5, (1, 6))
    B = A + rng.normal(0, 1e-13, (1, 6))
    check("ismembertol", f"[l,loc]=ismembertol({lit(A)},{lit(B)});",
          ref_ismembertol(A, B))
# ismembertol, ByRows
for _ in range(350):
    k = int(rng.integers(1, 4))
    A = np.round(rng.normal(0, 5, (int(rng.integers(0, 6)), k)), 2)
    B = np.round(rng.normal(0, 5, (int(rng.integers(0, 6)), k)), 2)
    for M in (A, B):
        if M.size:
            M[rng.random(M.shape) < 0.06] = np.nan
    tol = float(rng.choice([0.01, 0.1, 0.5]))
    which = rng.random()
    if which < 0.4:
        ds, ds_src = None, ""
    elif which < 0.7:
        ds = float(rng.choice([1.0, 10.0]))
        ds_src = f",'DataScale',{ds!r}"
    else:
        ds = [float(rng.choice([0.0, 1.0, 10.0, np.inf]))
              for _ in range(k)]
        ds_src = ",'DataScale',[" + " ".join(
            "Inf" if math.isinf(x) else repr(x) for x in ds) + "]"
    all_idx = bool(rng.random() < 0.3)
    src = (f"[l,loc]=ismembertol({lit(A)},{lit(B)},{tol!r},"
           f"'ByRows',true{ds_src}"
           + (",'OutputAllIndices',true" if all_idx else "") + ");")
    check("ismembertol_rows", src,
          ref_ismembertol(A, B, tol, by_rows=True, data_scale=ds,
                          all_idx=all_idx))
# ismembertol, ND elementwise (Lia same size as A)
for _ in range(40):
    A = np.round(rng.normal(0, 5, (2, 2, 2)), 2)
    B = np.round(rng.normal(0, 5, (1, 5)), 2)
    check("ismembertol_nd",
          f"[l,loc]=ismembertol({lit(A)},{lit(B)},0.1,"
          f"'DataScale',1);",
          ref_ismembertol(A, B, 0.1, data_scale=1.0))

# error contract
for src in [
        "c=unique();", "c=union([1]);", "c=intersect([1]);",
        "c=setdiff([1]);", "c=setxor([1]);", "l=ismember([1]);",
        "l=ismembertol([1]);",
        "c=unique([1 2],'bogus');", "c=unique([1 2],3);",
        "c=unique([1 2],'stable','sorted');",
        "c=unique([1 2],'first','last');",
        "c=unique([1 2],'rows','rows');",
        "c=unique([1 2],'legacy','stable','last');",
        "c=union([1],[2],'first');", "c=intersect([1],[2],'last');",
        "c=setdiff([1],[2],'stable','legacy');",
        "c=setxor([1],[2],'sorted','stable');",
        "c=union([1 2],[1 2 3],'rows');",
        "c=union({'a'},[1]);", "c=unique({'a','b'},'rows');",
        "c=union([1],[2],'TreatMissingAsDistinct');",
        "c=union([1],[2],'TreatMissingAsDistinct',2);",
        "l=ismember([1],[1],'stable');",
        "l=ismember([1 2],[1 2 3],'rows');",
        "l=ismember([1],[1],'rows','rows');",
        "l=ismembertol([1],[1],0);", "l=ismembertol([1],[1],-0.1);",
        "l=ismembertol([1],[1],NaN);",
        "l=ismembertol([1],[1],0.1,'DataScale',-1);",
        "l=ismembertol([1],[1],0.1,'DataScale',[1 2]);",
        "l=ismembertol([1 2],[1],0.1,'ByRows',true);",
        "l=ismembertol([1],[1],0.1,'Bogus',true);",
        "l=ismembertol([1],[1],0.1,'ByRows',2);",
]:
    check_err("errors", src)

# -------------------------------------------------------- report
total = sum(cases.values())
print(f"seed={SEED} cases={total} mismatches={len(mismatches)}")
for cls in sorted(cases):
    bad = sum(1 for c, _ in mismatches if c == cls)
    print(f"  {cls}: {cases[cls] - bad}/{cases[cls]} ok"
          f" ({bad} mismatches)")
seen = set()
for cls, detail in mismatches:
    if cls not in seen:
        seen.add(cls)
        print(f"FIRST {cls}: {detail[:340]}")
sys.exit(1 if mismatches else 0)
