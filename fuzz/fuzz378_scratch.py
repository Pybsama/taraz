#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 378 Lane 2: differential fuzz of the SET OPERATIONS family
(unique, union, intersect, setdiff, setxor, ismember, ismembertol,
uniquetol).

Reference: NumPy/Python set semantics + the documented MathWorks
contract; where they differ MathWorks wins, namely: C is sorted
ascending (complex by magnitude then phase angle, NaN/missing last)
and is a row vector only when both inputs are row vectors (unique:
when A is a row vector; cellstr results are always column); ia/ib/ic
are column vectors and hold first occurrences; 'stable' keeps order
of first appearance (A then B); 'legacy' restores R2012b behaviour
(last occurrence indices, index vectors in input orientation,
union([],row) a row); NaN and missing are distinct from everything
including themselves unless TreatMissingAsDistinct=false, so
ismember(NaN,NaN) is false and each NaN survives unique/union;
ismember Locb is the lowest index in B ('legacy': highest);
'rows' treats rows as entities sorted lexicographically;
ismembertol/uniquetol scale tol by the data magnitude (DataScale
overrides), uniquetol selects the lowest value of each tolerance
cluster ('highest' the highest), ismembertol Locb is the closest
match and OutputAllIndices makes Locb/IA a cell array of index
columns (0 where no match); text classes may combine (char with
cellstr, cellstr with string).  An element is one compared token:
a shape/kind token or one numeric/logical/char entry.  Invalid
inputs are one element and must raise EvalError (never raw Python).
"""
import math
import random
import sys

import numpy as np

import mr

SEEDS = [378378, 2718, 42]
CASES = []


def case(section, src, expect=None, invalid=False):
    CASES.append(dict(section=section, src=src,
                      expect=expect or {}, invalid=invalid))


# ---------------- canonical forms (as fuzz374) ----------------
def mshape(shape):
    shape = list(shape)
    while len(shape) < 2:
        shape.append(1)
    while len(shape) > 2 and shape[-1] == 1:
        shape.pop()
    return tuple(shape)


def _r(x):
    if math.isnan(x):
        return "nan"
    if math.isinf(x):
        return "inf" if x > 0 else "-inf"
    return round(x, 9)


def canon(v):
    if isinstance(v, str):
        return [("char", len(v))] + [("c", ch) for ch in v]
    if isinstance(v, mr.StringArray):
        out = [("string",) + tuple(v.shape)]
        for row in v.data:
            for x in row:
                out += [("missing",)] if x is None else \
                    [("s", len(x))] + [("c", ch) for ch in x]
        return out
    if isinstance(v, mr.CellArray):
        out = [("cell",) + tuple(v.shape)]
        for row in v.data:
            for x in row:
                out += canon(x)
        return out
    if isinstance(v, (mr.CategoricalArray, mr.DateTimeArray,
                      mr.DurationArray)):
        out = [(type(v).__name__,) + tuple(v.shape)]
        for row in v.data:
            for x in row:
                out += [("s", x)] if isinstance(x, str) else \
                    [("num", _r(float(x)), 0.0)]
        return out
    if isinstance(v, np.ndarray):
        kind = "logical" if v.dtype == bool else "double"
        out = [("shape",) + mshape(v.shape), ("kind", kind)]
        for x in np.asarray(v).ravel(order="F"):
            if kind == "logical":
                out.append(("bool", bool(x)))
            elif np.iscomplexobj(v) or isinstance(x, complex):
                x = complex(x)
                out.append(("num", _r(x.real), _r(x.imag)))
            else:
                out.append(("num", _r(float(x)), 0.0))
        return out
    return [("other", type(v).__name__, str(v)[:40])]


def E(mat):
    if isinstance(mat, np.ndarray):
        return canon(mat)
    flatv = [x for row in mat for x in
             (row if isinstance(row, list) else [row])]
    dt = complex if any(isinstance(x, complex) for x in flatv) \
        else float
    return canon(np.asarray(mat, dtype=dt))


def Ebool(mat):
    return canon(np.asarray(mat, dtype=bool))


def Ecell(rows):
    return canon(mr.CellArray(rows))


def Estring(rows):
    return canon(mr.StringArray(rows))


# ---------------- literals ----------------
def num(x):
    if isinstance(x, bool):
        return "true" if x else "false"
    if isinstance(x, complex):
        sign = "+" if x.imag >= 0 else "-"
        return "(%s%s%si)" % (num(x.real), sign, num(abs(x.imag)))
    if x is None:
        return "missing"
    if math.isnan(x):
        return "NaN"
    if math.isinf(x):
        return "Inf" if x > 0 else "-Inf"
    return repr(float(x)) if float(x) != int(x) else str(int(x))


def lit(A):
    """2-D list of numbers/bools/complex -> MATLAB literal."""
    rows = [" ".join(num(x) for x in row) for row in A]
    return "[" + ";".join(rows) + "]"


def q(s):
    return "'" + s.replace("'", "''") + "'"


def lit_cell(vals, row=True):
    sep = "," if row else ";"
    return "{" + sep.join(q(v) for v in vals) + "}"


def lit_string(vals, row=True):
    sep = " " if row else ";"
    return "[" + sep.join(
        "missing" if v is None else '"%s"' % v for v in vals) + "]"


def flat(A):
    """Column-major flatten of a 2-D list."""
    return [A[i][j] for j in range(len(A[0])) for i in range(len(A))]


def is_row(A):
    return len(A) == 1 and len(A[0]) > 0


# ---------------- reference semantics ----------------
def is_missing_val(v):
    return v is None or (isinstance(v, float) and math.isnan(v)) \
        or (isinstance(v, complex) and (math.isnan(v.real)
                                        or math.isnan(v.imag)))


def key_of(v, side, idx, distinct=True):
    if isinstance(v, tuple):          # a row entity
        return tuple(key_of(x, side, (idx, j), distinct)
                     for j, x in enumerate(v))
    if is_missing_val(v):
        return ("miss", side, idx) if distinct else ("miss",)
    if isinstance(v, bool):
        return ("bool", v)
    if isinstance(v, complex):
        return ("cplx", v.real + 0.0, v.imag + 0.0)
    if isinstance(v, (int, float)):
        return ("num", float(v) + 0.0)
    return ("txt", v)


def sort_key(v):
    if isinstance(v, tuple):
        return tuple(sort_key(x) for x in v)
    if is_missing_val(v):
        return (1, 0.0, 0.0, "")
    if isinstance(v, bool):
        return (0, float(v), 0.0, "")
    if isinstance(v, complex):
        return (0, abs(v), math.atan2(v.imag, v.real), "")
    if isinstance(v, (int, float)):
        return (0, float(v), 0.0, "")
    return (0, 0.0, 0.0, v)


def entries(vals, side, distinct=True):
    """key -> dict(value, first, last, order) in appearance order."""
    out = {}
    for i, v in enumerate(vals):
        k = key_of(v, side, i, distinct)
        if k in out:
            out[k]["last"] = i + 1
        else:
            out[k] = dict(value=v, first=i + 1, last=i + 1,
                          order=len(out))
    return out


def ordered_keys(keys, ea, eb, order, which):
    """which: 'union'|'intersect'|'setdiff'|'setxor'|'unique'"""
    if order == "stable":
        def rank(k):
            if k in ea:
                return (0, ea[k]["order"])
            return (1, eb[k]["order"])
        return sorted(keys, key=rank)
    src = ea if which in ("intersect", "setdiff", "unique") else None
    def val(k):
        if k in ea:
            return ea[k]["value"]
        return eb[k]["value"]
    return sorted(keys, key=lambda k: (sort_key(val(k)),
                                       0 if k in ea else 1,
                                       ea[k]["order"] if k in ea
                                       else eb[k]["order"]))


def orient(vals, row):
    if not vals:
        return [[]] if row else []
    return [list(vals)] if row else [[v] for v in vals]


def idx_vec(idxs, row=False):
    return orient([float(i) for i in idxs], row)


def ref_binary(op, A, B, order="sorted", legacy=False,
               distinct=True, rows=False, kind="num"):
    """A, B: 2-D lists (or row-entity lists when rows=True).
    Returns dict of expected canon for c/ia/ib (kind-aware C)."""
    if rows:
        av = [tuple(r) for r in A]
        bv = [tuple(r) for r in B]
    else:
        av, bv = flat(A), flat(B)
    ea = entries(av, "a", distinct)
    eb = entries(bv, "b", distinct)
    ka, kb = set(ea), set(eb)
    if op == "union":
        keys = ka | kb
    elif op == "intersect":
        keys = ka & kb
    elif op == "setdiff":
        keys = ka - kb
    else:
        keys = ka ^ kb
    keys = ordered_keys(keys, ea, eb,
                        "sorted" if legacy else order, op)
    def val(k):
        return ea[k]["value"] if k in ea else eb[k]["value"]
    vals = [val(k) for k in keys]
    occ = "last" if legacy else "first"
    ia = [ea[k][occ] for k in keys
          if k in ea and (op != "union" or True)
          and not (op == "setxor" and k in kb)]
    # union/setxor: ia only for keys contributed by A alone or shared
    if op == "union":
        ia = [ea[k][occ] for k in keys if k in ea]
        ib = [eb[k][occ] for k in keys if k not in ea]
    elif op == "intersect":
        ia = [ea[k][occ] for k in keys]
        ib = [eb[k][occ] for k in keys]
    elif op == "setdiff":
        ia = [ea[k][occ] for k in keys]
        ib = None
    else:  # setxor
        ia = [ea[k][occ] for k in keys if k in ea]
        ib = [eb[k][occ] for k in keys if k in eb]
    if rows:
        c = E([list(v) for v in vals]) if vals else \
            E(np.zeros((0, len(A[0]))))
    elif kind == "cell":
        c = Ecell([[v] for v in vals])
    elif kind == "string":
        row = is_row(A) and is_row(B) and not legacy
        c = Estring(orient(vals, row))
    elif kind == "char":
        c = canon("".join(vals))
    elif kind == "bool":
        row = is_row(A) and is_row(B)
        c = Ebool(orient(vals, row))
    else:
        row = is_row(A) and is_row(B)
        c = E(orient(vals, row))
    ia_row = legacy          # pre-R2013a index vectors are rows
    ib_row = legacy
    out = {"c": c, "ia": E(idx_vec(ia, ia_row))}
    if ib is not None:
        out["ib"] = E(idx_vec(ib, ib_row))
    return out


def ref_unique(A, order="sorted", occ="first", legacy=False,
               distinct=True, rows=False, kind="num"):
    if rows:
        av = [tuple(r) for r in A]
    else:
        av = flat(A)
    ea = entries(av, "a", distinct)
    keys = ordered_keys(set(ea), ea, {}, 
                        "sorted" if legacy else order, "unique")
    vals = [ea[k]["value"] for k in keys]
    pos = {k: i + 1 for i, k in enumerate(keys)}
    ic = [pos[key_of(v, "a", i, distinct)] for i, v in enumerate(av)]
    use = "last" if (legacy or occ == "last") else "first"
    ia = [ea[k][use] for k in keys]
    if rows:
        c = E([list(v) for v in vals]) if vals else \
            E(np.zeros((0, len(A[0]))))
    elif kind == "cell":
        c = Ecell([[v] for v in vals])
    elif kind == "string":
        c = Estring(orient(vals, is_row(A)))
    elif kind == "char":
        c = canon("".join(vals))
    elif kind == "bool":
        c = Ebool(orient(vals, is_row(A)))
    else:
        c = E(orient(vals, is_row(A)))
    ia_row = legacy
    return {"c": c, "ia": E(idx_vec(ia, ia_row)),
            "ic": E(idx_vec(ic, ia_row))}


def ref_ismember(A, B, rows=False, legacy=False, distinct=True,
                 kind="num"):
    if rows:
        av = [tuple(r) for r in A]
        bv = [tuple(r) for r in B]
        shape = (len(A), 1)
    else:
        av, bv = flat(A), flat(B)
        shape = (len(A), len(A[0]))
    eb = entries(bv, "b", distinct)
    lia, locb = [], []
    for i, v in enumerate(av):
        k = key_of(v, "a", i, distinct)
        # a missing A element matches only when not distinct
        hit = eb.get(k)
        if distinct and ((rows and any(is_missing_val(x)
                                       for x in v))
                         or (not rows and is_missing_val(v))):
            hit = None
        lia.append(hit is not None)
        locb.append(0 if hit is None else
                    hit["last" if legacy else "first"])
    lia_m = np.array(lia, dtype=bool).reshape(shape, order="F")
    loc_m = np.array(locb, dtype=float).reshape(shape, order="F")
    return {"lia": canon(lia_m), "locb": canon(loc_m)}


# ---------------- generation ----------------
WORDS = ["alpha", "beta", "gamma", "delta", "omega", "kappa",
         "Beta", "Alpha", "zeta", "mu"]


def rand_vec(rng, pool, shape):
    n = shape[0] * shape[1]
    vals = [rng.choice(pool) for _ in range(n)]
    return [[vals[j * shape[0] + i] for j in range(shape[1])]
            for i in range(shape[0])]


def shape_choice(rng):
    return rng.choice([(1, rng.randint(1, 7)),
                       (rng.randint(1, 7), 1),
                       (rng.randint(2, 3), rng.randint(2, 3)),
                       (1, 1)])


def build():
    for seed in SEEDS:
        rng = random.Random(seed)
        pool = [rng.randint(-3, 6) for _ in range(6)]

        # ---- numeric binary ops + unique, all orders
        for trial in range(26):
            A = rand_vec(rng, pool, shape_choice(rng))
            B = rand_vec(rng, pool, shape_choice(rng))
            op = rng.choice(["union", "intersect", "setdiff",
                             "setxor"])
            order = rng.choice(["sorted", "stable"])
            opts = "" if order == "sorted" and rng.random() < 0.5 \
                else ",'%s'" % order
            exp = ref_binary(op, A, B, order)
            outs = "[c,ia]" if op == "setdiff" else "[c,ia,ib]"
            case(op, "%s=%s(%s,%s%s);" % (outs, op, lit(A), lit(B),
                                          opts), exp)
            uorder = rng.choice(["sorted", "stable"])
            occ = rng.choice(["first", "last"])
            uopts = ",'%s','%s'" % (uorder, occ)
            case("unique", "[c,ia,ic]=unique(%s%s);"
                 % (lit(A), uopts),
                 ref_unique(A, uorder, occ))
            case("ismember", "[lia,locb]=ismember(%s,%s);"
                 % (lit(A), lit(B)), ref_ismember(A, B))

        # ---- legacy (same-orientation pairs)
        for trial in range(10):
            sh = rng.choice([(1, rng.randint(2, 6)),
                             (rng.randint(2, 6), 1)])
            A = rand_vec(rng, pool, sh)
            B = rand_vec(rng, pool, sh)
            op = rng.choice(["union", "intersect", "setdiff",
                             "setxor"])
            exp = ref_binary(op, A, B, legacy=True)
            outs = "[c,ia]" if op == "setdiff" else "[c,ia,ib]"
            case("legacy", "%s=%s(%s,%s,'legacy');"
                 % (outs, op, lit(A), lit(B)), exp)
            case("legacy", "[c,ia,ic]=unique(%s,'legacy');"
                 % lit(A), ref_unique(A, legacy=True))
            case("ismember-legacy",
                 "[lia,locb]=ismember(%s,%s,'legacy');"
                 % (lit(A), lit(B)),
                 ref_ismember(A, B, legacy=True))

        # ---- NaN / Inf / -0
        for trial in range(8):
            p = pool + [float("nan"), float("inf"), float("-inf"),
                        -0.0, 0.0]
            A = rand_vec(rng, p, (1, rng.randint(3, 7)))
            B = rand_vec(rng, p, (1, rng.randint(2, 6)))
            op = rng.choice(["union", "intersect", "setdiff",
                             "setxor"])
            exp = ref_binary(op, A, B)
            outs = "[c,ia]" if op == "setdiff" else "[c,ia,ib]"
            case("nan", "%s=%s(%s,%s);" % (outs, op, lit(A), lit(B)),
                 exp)
            case("nan", "[c,ia,ic]=unique(%s);" % lit(A),
                 ref_unique(A))
            case("nan", "[lia,locb]=ismember(%s,%s);"
                 % (lit(A), lit(B)), ref_ismember(A, B))
            case("nan-distinct-false",
                 "[c,ia,ic]=unique(%s,'TreatMissingAsDistinct',"
                 "false);" % lit(A), ref_unique(A, distinct=False))

        # ---- complex (magnitude/angle order)
        for trial in range(7):
            cp = [complex(rng.randint(-3, 3), rng.randint(-3, 3))
                  for _ in range(6)]
            A = rand_vec(rng, cp, (1, rng.randint(3, 7)))
            B = rand_vec(rng, cp, (1, rng.randint(2, 5)))
            case("complex", "[c,ia,ic]=unique(%s);" % lit(A),
                 ref_unique(A))
            op = rng.choice(["union", "intersect", "setxor"])
            case("complex", "[c,ia,ib]=%s(%s,%s);"
                 % (op, lit(A), lit(B)), ref_binary(op, A, B))
            case("complex", "[lia,locb]=ismember(%s,%s);"
                 % (lit(A), lit(B)), ref_ismember(A, B))

        # ---- logical
        for trial in range(5):
            A = rand_vec(rng, [True, False], shape_choice(rng))
            B = rand_vec(rng, [True, False], shape_choice(rng))
            case("logical", "[c,ia,ic]=unique(%s);" % lit(A),
                 ref_unique(A, kind="bool"))
            op = rng.choice(["union", "intersect", "setxor",
                             "setdiff"])
            exp = ref_binary(op, A, B, kind="bool")
            outs = "[c,ia]" if op == "setdiff" else "[c,ia,ib]"
            case("logical", "%s=%s(%s,%s);" % (outs, op, lit(A),
                                               lit(B)), exp)

        # ---- rows
        for trial in range(12):
            ncol = rng.randint(1, 3)
            A = rand_vec(rng, pool, (rng.randint(1, 6), ncol))
            B = rand_vec(rng, pool, (rng.randint(1, 5), ncol))
            order = rng.choice(["sorted", "stable"])
            op = rng.choice(["union", "intersect", "setdiff",
                             "setxor"])
            exp = ref_binary(op, A, B, order, rows=True)
            outs = "[c,ia]" if op == "setdiff" else "[c,ia,ib]"
            case("rows", "%s=%s(%s,%s,'rows','%s');"
                 % (outs, op, lit(A), lit(B), order), exp)
            case("rows", "[c,ia,ic]=unique(%s,'rows','%s');"
                 % (lit(A), order),
                 ref_unique(A, order, rows=True))
            case("rows", "[lia,locb]=ismember(%s,%s,'rows');"
                 % (lit(A), lit(B)), ref_ismember(A, B, rows=True))

        # ---- cellstr / string / char
        for trial in range(12):
            wa = [rng.choice(WORDS) for _ in range(rng.randint(1, 6))]
            wb = [rng.choice(WORDS) for _ in range(rng.randint(1, 5))]
            A = [wa]
            B = [wb]
            op = rng.choice(["union", "intersect", "setdiff",
                             "setxor"])
            order = rng.choice(["sorted", "stable"])
            exp = ref_binary(op, A, B, order, kind="cell")
            outs = "[c,ia]" if op == "setdiff" else "[c,ia,ib]"
            case("cellstr", "%s=%s(%s,%s,'%s');"
                 % (outs, op, lit_cell(wa, rng.random() < 0.5),
                    lit_cell(wb, rng.random() < 0.5), order), exp)
            case("cellstr", "[c,ia,ic]=unique(%s,'%s');"
                 % (lit_cell(wa, rng.random() < 0.5), order),
                 ref_unique(A, order, kind="cell"))
            case("cellstr", "[lia,locb]=ismember(%s,%s);"
                 % (lit_cell(wa), lit_cell(wb)),
                 ref_ismember(A, B))
            # string arrays keep orientation rule
            A2 = [wa] if rng.random() < 0.5 else [[w] for w in wa]
            B2 = [wb] if rng.random() < 0.5 else [[w] for w in wb]
            exp = ref_binary(op, A2, B2, order, kind="string")
            case("string", "%s=%s(%s,%s,'%s');"
                 % (outs, op, lit_string(flat(A2), is_row(A2)),
                    lit_string(flat(B2), is_row(B2)), order), exp)
            case("string", "[c,ia,ic]=unique(%s,'%s');"
                 % (lit_string(flat(A2), is_row(A2)), order),
                 ref_unique(A2, order, kind="string"))
            case("string", "[lia,locb]=ismember(%s,%s);"
                 % (lit_string(wa), lit_string(wb)),
                 ref_ismember(A, B))
            # char vectors
            ca = "".join(rng.choice("abcde")
                         for _ in range(rng.randint(1, 7)))
            cb = "".join(rng.choice("abcde")
                         for _ in range(rng.randint(1, 6)))
            case("char", "[c,ia,ic]=unique(%s);" % q(ca),
                 ref_unique([list(ca)], kind="char"))
            op2 = rng.choice(["union", "intersect", "setdiff",
                              "setxor"])
            exp = ref_binary(op2, [list(ca)], [list(cb)], kind="char")
            outs2 = "[c,ia]" if op2 == "setdiff" else "[c,ia,ib]"
            case("char", "%s=%s(%s,%s);" % (outs2, op2, q(ca), q(cb)),
                 exp)
            case("char", "[lia,locb]=ismember(%s,%s);"
                 % (q(ca), q(cb)),
                 ref_ismember([list(ca)], [list(cb)]))

        # ---- mixed text classes (documented combinations)
        for trial in range(6):
            wa = [rng.choice(WORDS) for _ in range(rng.randint(2, 5))]
            wb = [rng.choice(WORDS) for _ in range(rng.randint(2, 4))]
            op = rng.choice(["union", "intersect", "setdiff",
                             "setxor"])
            outs = "[c,ia]" if op == "setdiff" else "[c,ia,ib]"
            # cellstr + string -> string column
            exp = ref_binary(op, [[w] for w in wa],
                             [[w] for w in wb], kind="string")
            case("mixed-text", "%s=%s(%s,%s);"
                 % (outs, op, lit_cell(wa, False),
                    lit_string(wb, False)), exp)
            # char + cellstr of single letters -> cellstr column;
            # ia indexes the char vector, ib the cellstr
            ca = "".join(rng.choice("abcde")
                         for _ in range(rng.randint(2, 6)))
            letters = [rng.choice("abcde")
                       for _ in range(rng.randint(2, 4))]
            exp = ref_binary(op, [list(ca)], [letters], kind="cell")
            case("mixed-text", "%s=%s(%s,%s);"
                 % (outs, op, q(ca), lit_cell(letters)), exp)
            case("mixed-text", "[lia,locb]=ismember(%s,%s);"
                 % (lit_cell(wa), lit_string(wb)),
                 ref_ismember([wa], [wb]))

        # ---- string missing / TreatMissingAsDistinct
        for trial in range(6):
            wa = [rng.choice(WORDS + [None, None])
                  for _ in range(rng.randint(3, 7))]
            wb = [rng.choice(WORDS + [None])
                  for _ in range(rng.randint(2, 5))]
            for distinct, opt in [(True, ""),
                                  (False, ",'TreatMissingAsDistinct',"
                                          "false")]:
                case("missing",
                     "[c,ia,ic]=unique(%s%s);"
                     % (lit_string(wa), opt),
                     ref_unique([wa], distinct=distinct,
                                kind="string"))
                op = rng.choice(["union", "intersect", "setdiff",
                                 "setxor"])
                exp = ref_binary(op, [wa], [wb], distinct=distinct,
                                 kind="string")
                outs = "[c,ia]" if op == "setdiff" else "[c,ia,ib]"
                case("missing", "%s=%s(%s,%s%s);"
                     % (outs, op, lit_string(wa), lit_string(wb),
                        opt), exp)
                case("missing", "[lia,locb]=ismember(%s,%s%s);"
                     % (lit_string(wa), lit_string(wb), opt),
                     ref_ismember([wa], [wb], distinct=distinct))

        # ---- ismembertol / uniquetol
        for trial in range(12):
            centres = sorted(rng.sample(range(-20, 40), 4))
            tol = rng.choice([0.01, 0.001])
            A = [[c + rng.choice([0, 0.0001, -0.0002])
                  for c in centres for _ in range(rng.randint(1, 2))]]
            rng.shuffle(A[0])
            scale = max(abs(x) for x in A[0])
            # reference clusters: tight, gaps >> tol*scale
            vals = sorted(A[0])
            groups = [[vals[0]]]
            for v in vals[1:]:
                if v - groups[-1][0] <= tol * scale:
                    groups[-1].append(v)
                else:
                    groups.append([v])
            for occ in ("lowest", "highest"):
                reps = [g[0] if occ == "lowest" else g[-1]
                        for g in groups]
                ia = [(A[0].index(r) + 1) if occ == "lowest" else
                      (len(A[0]) - A[0][::-1].index(r))
                      for r in reps]
                ic = []
                for v in A[0]:
                    for gi, g in enumerate(groups):
                        if v in g:
                            ic.append(gi + 1)
                            break
                case("uniquetol",
                     "[c,ia,ic]=uniquetol(%s,%g,'%s');"
                     % (lit(A), tol, occ),
                     {"c": E([reps]), "ia": E(idx_vec(ia)),
                      "ic": E(idx_vec(ic))})
            # OutputAllIndices: IA cell same shape as C (row here)
            cells = []
            for g in groups:
                idxs = sorted(i + 1 for i, v in enumerate(A[0])
                              if v in g)
                cells.append(np.array([[float(i)] for i in idxs]))
            case("uniquetol-all",
                 "[c,ia,ic]=uniquetol(%s,%g,'OutputAllIndices',"
                 "true);" % (lit(A), tol),
                 {"c": E([[g[0] for g in groups]]),
                  "ia": Ecell([cells]),
                  "ic": E(idx_vec(ic))})
            # ismembertol against centres
            B = [[float(c) for c in centres] +
                 [float(centres[0]) + 0.00015]]
            scale2 = max(max(abs(x) for x in A[0]),
                         max(abs(x) for x in B[0]))
            lia, locb, allidx = [], [], []
            for v in A[0]:
                hits = [j + 1 for j, b in enumerate(B[0])
                        if abs(v - b) <= tol * scale2]
                lia.append(bool(hits))
                if hits:
                    best = min(hits, key=lambda j:
                               (abs(v - B[0][j - 1]), j))
                    locb.append(best)
                else:
                    locb.append(0)
                allidx.append(np.array(
                    [[float(j)] for j in hits] or [[0.0]]))
            case("ismembertol",
                 "[lia,locb]=ismembertol(%s,%s,%g);"
                 % (lit(A), lit(B), tol),
                 {"lia": Ebool([lia]), "locb": E([[float(x)
                                                    for x in locb]])})
            case("ismembertol-all",
                 "[lia,locb]=ismembertol(%s,%s,%g,"
                 "'OutputAllIndices',true);"
                 % (lit(A), lit(B), tol),
                 {"lia": Ebool([lia]), "locb": Ecell([allidx])})
            # DataScale=1 makes tol absolute
            case("ismembertol-scale",
                 "x=ismembertol(%s,%s,%g,'DataScale',1);"
                 % (lit(A), lit(B), tol),
                 {"x": Ebool([[any(abs(v - b) <= tol
                                    for b in B[0])
                               for v in A[0]]])})

        # ---- uniquetol/ismembertol ByRows
        for trial in range(5):
            rowsA = [[float(rng.randint(0, 5)),
                      float(rng.randint(0, 5))]
                     for _ in range(rng.randint(3, 6))]
            rowsA.append([rowsA[0][0] + 0.0001, rowsA[0][1]])
            tol = 0.01
            scale = max(abs(x) for r in rowsA for x in r) or 1
            srt = sorted(rowsA)
            groups = []
            for r in srt:
                for g in groups:
                    rep = g[0]
                    if all(abs(r[j] - rep[j]) <= tol * scale
                           for j in range(2)):
                        g.append(r)
                        break
                else:
                    groups.append([r])
            reps = [g[0] for g in groups]
            ia = [rowsA.index(r) + 1 for r in reps]
            ic = []
            for r in rowsA:
                for gi, g in enumerate(groups):
                    if r in g:
                        ic.append(gi + 1)
                        break
            case("uniquetol-rows",
                 "[c,ia,ic]=uniquetol(%s,%g,'ByRows',true);"
                 % (lit(rowsA), tol),
                 {"c": E(reps), "ia": E(idx_vec(ia)),
                  "ic": E(idx_vec(ic))})
            B = [rowsA[0], [99.0, 99.0]]
            lia, locb = [], []
            for r in rowsA:
                hits = [j + 1 for j, b in enumerate(B)
                        if all(abs(r[k] - b[k]) <= tol * 99
                               for k in range(2))]
                lia.append(bool(hits))
                locb.append(hits[0] if hits else 0)
            case("ismembertol-rows",
                 "[lia,locb]=ismembertol(%s,%s,%g,'ByRows',true);"
                 % (lit(rowsA), lit(B), tol),
                 {"lia": Ebool([[x] for x in lia]),
                  "locb": E([[float(x)] for x in locb])})

        # ---- categorical / datetime / duration (small, exact)
        wa = [rng.choice(["red", "green", "blue"])
              for _ in range(6)]
        wb = [rng.choice(["red", "green", "blue"])
              for _ in range(4)]
        ea = entries(wa, "a")
        vals = sorted(ea[k]["value"] for k in ea)
        case("categorical",
             "c=unique(categorical(%s));" % lit_cell(wa),
             {"c": canon(mr.CategoricalArray([vals]))})
        case("categorical",
             "[lia,locb]=ismember(categorical(%s),"
             "categorical(%s));" % (lit_cell(wa), lit_cell(wb)),
             ref_ismember([wa], [wb]))
        days_a = [rng.randint(1, 9) for _ in range(6)]
        days_b = [rng.randint(1, 9) for _ in range(4)]
        base = 739251.0     # datenum 2024-01-01 minus 1
        case("datetime",
             "c=unique(datetime(2024,1,%s));" % lit([days_a]),
             {"c": canon(mr.DateTimeArray(
                 [[base + d for d in sorted(set(days_a))]]))})
        case("datetime",
             "[lia,locb]=ismember(datetime(2024,1,%s),"
             "datetime(2024,1,%s));" % (lit([days_a]), lit([days_b])),
             ref_ismember([days_a], [days_b]))
        hrs = [rng.randint(1, 9) for _ in range(6)]
        case("duration", "c=unique(hours(%s));" % lit([hrs]),
             {"c": canon(mr.DurationArray(
                 [[h / 24.0 for h in sorted(set(hrs))]]))})

    # ---- deterministic empties / orientation corners
    case("empty", "x=unique([]);", {"x": E(np.zeros((0, 0)))})
    case("empty", "x=union([],[]);", {"x": E(np.zeros((0, 0)))})
    case("empty", "x=union([],[1 2]);", {"x": E([[1.0], [2.0]])})
    case("empty", "x=union([],[1 2],'legacy');",
         {"x": E([[1.0, 2.0]])})
    case("empty", "x=union(zeros(1,0),[1 2]);",
         {"x": E([[1.0, 2.0]])})
    case("empty", "x=intersect([1],[2]);", {"x": E(np.zeros((1, 0)))})
    case("empty", "x=setdiff([1 2],[1 2]);",
         {"x": E(np.zeros((1, 0)))})
    case("empty", "x=setdiff([],[1 2]);", {"x": E(np.zeros((0, 1)))})
    case("empty", "[lia,locb]=ismember([],[1 2]);",
         {"lia": Ebool(np.zeros((0, 0), dtype=bool)),
          "locb": E(np.zeros((0, 0)))})
    case("empty", "x=unique(zeros(0,3),'rows');",
         {"x": E(np.zeros((0, 3)))})

    # ---- invalid inputs: EvalError, never raw Python
    for src in [
            "x=unique([1 2],'bogus');",
            "x=unique([1 2],'stable','sorted');",
            "x=unique({'a','b'},'rows');",
            "x=union([1 2],{'a'});",
            "x=union([1],[2],'stable','sorted');",
            "x=union([1 2;3 4],[1 2 3],'rows');",
            "x=ismember([1 2;3 4],[1 2 3],'rows');",
            "x=ismember([1],{'a'});",
            "x=setdiff([1 2],[2],'legacy','stable');",
            "[c,ia,ib]=setdiff([1 2],[2]);",
            "x=ismembertol([1],[1],-1);",
            "x=uniquetol([1 2],-0.1);",
            "x=uniquetol([1 2],0.1,'bogus');",
            "x=ismembertol([1 2;3 4],[1 2 3],0.1,'ByRows',true);",
            "x=intersect([1],[2],'rows','bogus');",
            "x=unique([1 2],'first','last');",
    ]:
        case("invalid", src, invalid=True)


def run():
    build()
    total = bad = 0
    by_section, examples = {}, {}
    for c in CASES:
        if c["invalid"]:
            total += 1
            try:
                mr.run_source(c["src"])
                ok = False
            except mr.EvalError:
                ok = True
            except Exception:
                ok = False
            if not ok:
                bad += 1
                by_section[c["section"]] = \
                    by_section.get(c["section"], 0) + 1
                examples.setdefault(c["section"], c["src"])
            continue
        err = ""
        try:
            env = mr.run_source(c["src"]).env
            got = {k: canon(env[k]) for k in c["expect"]}
        except Exception as e:
            got, err = None, "%s: %s" % (type(e).__name__, e)
        for k, want in c["expect"].items():
            total += len(want)
            if got is None:
                miss = len(want)
            else:
                g = got[k]
                miss = sum(1 for a, b in zip(g, want) if a != b) \
                    + abs(len(g) - len(want))
            if miss:
                bad += miss
                by_section[c["section"]] = \
                    by_section.get(c["section"], 0) + miss
                examples.setdefault(
                    c["section"],
                    "%s var %s %s" % (c["src"][:130], k, err))
    print("setops fuzz378: %d/%d elements mismatched, %d cases"
          % (bad, total, len(CASES)))
    for s in sorted(by_section):
        print("  %-22s %6d  e.g. %s" % (s, by_section[s],
                                        examples[s][:220]))
    return bad, total


if __name__ == "__main__":
    sys.exit(0 if run()[0] == 0 else 1)
