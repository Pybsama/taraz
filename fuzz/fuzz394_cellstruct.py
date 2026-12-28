#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 394 Lane 2: differential fuzz of the CELL/STRUCT family
(cellfun/structfun/arrayfun/spfun, cell2mat/mat2cell/num2cell,
struct2cell/cell2struct, fieldnames/rmfield/orderfields/isfield/
getfield/setfield, deal, cellstr/iscellstr, cell/struct constructors,
iscell/isstruct, celldisp/cellplot).  cell2table/struct2table/
table2struct were covered by the step-358 table pass and are excluded.

Why this family: every Lane-2 catalogue header steps 274-390 and
every test_fuzz guard header steps 206-390 was checked; array
manipulation (370) touched deal only in passing and table (358)
touched the table converters, but cell/struct manipulation appears
in none of them.  This is its first pass.

References: independent Python semantics plus the documented
MathWorks contract -- cellfun/structfun/arrayfun UniformOutput
true concatenates scalar outputs at the input size (structfun: a
COLUMN vector with one element per field of a SCALAR structure),
UniformOutput false wraps in cells (structfun: a structure with
the same fields), ErrorHandler receives a structure with fields
identifier/message/index plus the failing inputs, multiple outputs
are collected per output, cellfun string names isempty/islogical/
isreal/length/ndims/prodofsize and 'size'/'isclass' with their
extra argument, arrayfun also takes structure and string arrays,
spfun applies only to nonzeros and a zero result simply drops
that entry, cell2mat concatenates blocks (char cells pad with
spaces), mat2cell(A,rowDist) alone gives an n-by-1 cell column,
num2cell(A,dims) keeps the listed dimensions inside each cell and
works for any array class, struct2cell is fields-by-size(S),
cell2struct(C,fields,dim) folds dimension dim into fields,
fieldnames is a column cellstr, orderfields sorts or follows a
permutation/cellstr/structure, isfield accepts a cellstr or string
array of names, getfield/setfield accept {index} and nested
field/{index} paths, deal copies one input to all outputs or
distributes n inputs to n outputs, cellstr trims trailing spaces
and preserves the size of a cellstr/string input, cell(m,n,p) is
documented, celldisp/cellplot are documented names.

Counting: one element = one compared scalar/char/string leaf of
the expected tree (field names count one each); a container whose
shape differs mismatches every leaf under it; an empty expected
container counts one shape element; an error instead of a value
mismatches every expected element; invalid inputs must raise
EvalError, a raw Python leak is a mismatch.  Numeric tolerance
1e-12 relative; logical and double are distinct classes.
"""
import math
import random
import sys

import numpy as np

import mr

SEEDS = [394394, 2718, 42]
STATS = {}
EXAMPLES = []
LABEL_STATS = {}


def record(section, oks, label):
    st = STATS.setdefault(section, [0, 0, 0])
    st[0] += 1
    st[1] += len(oks)
    bad = sum(1 for o in oks if not o)
    st[2] += bad
    key = (section, label.split(" ERR")[0].split(" SRC")[0]
           .split(" OUT")[0].split(" accepted")[0]
           .split(" raw")[0])
    ls = LABEL_STATS.setdefault(key, [0, 0, 0])
    ls[0] += 1
    ls[1] += len(oks)
    ls[2] += bad
    if bad and sum(1 for e in EXAMPLES if e[0] == section) < 5:
        EXAMPLES.append((section, label, bad, len(oks)))


# ---------- expected-tree helpers ----------
# tree forms: ('arr', shape, kind, flat-row-major tuple)
#             ('char', text) ('cell', shape, rows) ('ndcell', shape, flat)
#             ('struct', shape, fields, rows-of-dicts)
#             ('string', shape, rows) ('sparse', shape, flat)

def arr(shape, flat, kind="f"):
    return ("arr", tuple(shape), kind, tuple(flat))


def scal(v, kind="f"):
    return arr((1, 1), [v], kind)


def mat(rows, kind="f"):
    r = len(rows)
    c = len(rows[0]) if r else 0
    return arr((r, c), [v for row in rows for v in row], kind)


def cell(shape, rows):
    return ("cell", tuple(shape), rows)


def struct(shape, fields, rows):
    return ("struct", tuple(shape), tuple(fields), rows)


def leafcount(t):
    k = t[0]
    if k == "arr":
        return max(1, len(t[3]))
    if k == "char":
        return 1
    if k == "cell":
        n = sum(leafcount(x) for row in t[2] for x in row)
        return max(1, n)
    if k == "ndcell":
        return max(1, sum(leafcount(x) for x in t[2]))
    if k == "struct":
        n = len(t[2]) + sum(leafcount(v) for row in t[3]
                            for d in row for v in d.values())
        return max(1, n)
    if k == "string":
        return max(1, sum(len(row) for row in t[2]))
    if k == "sparse":
        return max(1, len(t[2]))
    raise AssertionError(k)


def normalize(v):
    if isinstance(v, np.ndarray):
        kind = {"b": "b", "c": "c"}.get(v.dtype.kind, "f")
        return arr(v.shape, list(v.ravel()), kind)
    if isinstance(v, str):
        return ("char", v)
    if isinstance(v, mr.CellArray):
        if v._nd_shape is not None:
            return ("ndcell", tuple(v._nd_shape),
                    [normalize(x) for x in v._nd_flat])
        rows = [[normalize(x) for x in row] for row in v.data]
        return cell(v.shape, rows)
    if isinstance(v, mr.StructArray):
        rows = [[{f: normalize(d[f]) for f in v.fields} for d in row]
                for row in v.data]
        return struct(v.shape, v.fields, rows)
    if isinstance(v, mr.StringArray):
        return ("string", tuple(v.shape), [list(r) for r in v.data])
    if isinstance(v, mr.SparseArray):
        full = v.mat.toarray()
        return ("sparse", tuple(full.shape), tuple(full.ravel()))
    return ("other", type(v).__name__, repr(v)[:80])


def leaf_eq(g, w, kind):
    if kind == "b":
        return bool(g) == bool(w)
    g, w = complex(g), complex(w)
    if math.isnan(w.real) or math.isnan(w.imag):
        return math.isnan(g.real) or math.isnan(g.imag)
    if math.isinf(w.real) or math.isinf(w.imag):
        return g == w
    return abs(g - w) <= 1e-12 * (1 + abs(w))


def compare(got, want):
    """Return list of bool, one per expected leaf."""
    if want[0] == "arr":
        if got[0] != "arr" or got[1] != want[1] or got[2] != want[2]:
            return [False] * leafcount(want)
        if not want[3]:
            return [True]
        return [leaf_eq(g, w, want[2]) for g, w in zip(got[3], want[3])]
    if want[0] == "char":
        return [got == want]
    if want[0] == "cell":
        if got[0] != "cell" or got[1] != want[1]:
            return [False] * leafcount(want)
        oks = []
        for grow, wrow in zip(got[2], want[2]):
            for g, w in zip(grow, wrow):
                oks += compare(g, w)
        return oks or [True]
    if want[0] == "ndcell":
        if got[0] != "ndcell" or got[1] != want[1]:
            return [False] * leafcount(want)
        oks = []
        for g, w in zip(got[2], want[2]):
            oks += compare(g, w)
        return oks or [True]
    if want[0] == "struct":
        if got[0] != "struct" or got[1] != want[1]:
            return [False] * leafcount(want)
        oks = [gf == wf for gf, wf in zip(got[2], want[2])]
        oks += [False] * (len(want[2]) - len(oks))
        for grow, wrow in zip(got[3], want[3]):
            for g, w in zip(grow, wrow):
                for f in want[2]:
                    if f in g:
                        oks += compare(g[f], w[f])
                    else:
                        oks += [False] * leafcount(w[f])
        return oks or [True]
    if want[0] == "string":
        if got[0] != "string" or got[1] != want[1]:
            return [False] * leafcount(want)
        oks = [g == w for grow, wrow in zip(got[2], want[2])
               for g, w in zip(grow, wrow)]
        return oks or [True]
    if want[0] == "sparse":
        if got[0] != "sparse" or got[1] != want[1]:
            return [False] * leafcount(want)
        return [leaf_eq(g, w, "f") for g, w in zip(got[2], want[2])]
    raise AssertionError(want[0])


def case(section, src, checks, label):
    """checks: list of (envkey, expected tree)."""
    try:
        env = mr.run_source(src).env
    except Exception as e:  # noqa: BLE001 - counted, not hidden
        record(section, [False] * sum(leafcount(w) for _, w in checks),
               f"{label} ERR {type(e).__name__}: {e} SRC {src}")
        return
    oks = []
    for key, want in checks:
        if key not in env:
            oks += [False] * leafcount(want)
        else:
            oks += compare(normalize(env[key]), want)
    if not all(oks):
        label += f" SRC {src}"
    record(section, oks, label)


def invalid(section, src, label):
    try:
        mr.run_source(src)
        record(section, [False], label + " accepted SRC " + src)
    except mr.EvalError:
        record(section, [True], label)
    except Exception as e:  # noqa: BLE001
        record(section, [False],
               f"{label} raw {type(e).__name__}: {e} SRC {src}")


def output_case(section, src, needles, label):
    try:
        out = "\n".join(mr.run_source(src).output)
    except Exception as e:  # noqa: BLE001
        record(section, [False] * len(needles),
               f"{label} ERR {type(e).__name__}: {e} SRC {src}")
        return
    record(section, [n in out for n in needles],
           label + f" OUT {out!r} SRC {src}")


# ---------- source literal builders ----------

def num(v):
    return repr(float(v))


def matlit(rows):
    return "[" + ";".join(" ".join(num(v) for v in row)
                           for row in rows) + "]"


def celllit(rows):
    return "{" + ";".join(",".join(x for x in row) for row in rows) + "}"


def rand_mat(rng, r, c, lo=-9, hi=9):
    return [[rng.randint(lo, hi) + rng.choice([0, 0.5])
             for _ in range(c)] for _ in range(r)]


FIELDS = ["alpha", "beta", "gamma", "delta", "eps_f", "zeta"]


def struct_src(fields, rows):
    """rows: list of list of dicts field->source literal."""
    parts = []
    for f in fields:
        vals = [d[f] for row in rows for d in row]
        if len(rows) == 1 and len(rows[0]) == 1:
            parts.append(f"'{f}',{vals[0]}")
        else:
            cell_rows = [[d[f] for d in row] for row in rows]
            parts.append(f"'{f}',{celllit(cell_rows)}")
    return "struct(" + ",".join(parts) + ")"


# ---------- sections ----------

def sec_cellfun_uniform(rng):
    S = "cellfun_uniform"
    for _ in range(28):
        r, c = rng.randint(1, 3), rng.randint(1, 4)
        vals = rand_mat(rng, r, c)
        k, b = rng.randint(-3, 3), rng.randint(-5, 5)
        src = (f"C={celllit([[num(v) for v in row] for row in vals])};"
               f"x=cellfun(@(v) v*{k}+{b},C);")
        case(S, src, [("x", mat([[v * k + b for v in row]
                                 for row in vals]))], "affine")
    for _ in range(14):
        r, c = rng.randint(1, 3), rng.randint(1, 3)
        a, b = rand_mat(rng, r, c), rand_mat(rng, r, c)
        src = (f"A={celllit([[num(v) for v in row] for row in a])};"
               f"B={celllit([[num(v) for v in row] for row in b])};"
               "x=cellfun(@plus,A,B);y=cellfun(@(u,v) u*v-v,A,B);")
        case(S, src, [("x", mat([[a[i][j] + b[i][j] for j in range(c)]
                                 for i in range(r)])),
                      ("y", mat([[a[i][j] * b[i][j] - b[i][j]
                                  for j in range(c)]
                                 for i in range(r)]))], "two-input")
    for _ in range(16):
        # mixed contents, string-name forms
        items = []  # (src, length, isempty, isreal, islogical, ndims,
        #              prodofsize, size1, size2, isdouble, ischar)
        for _ in range(rng.randint(2, 5)):
            t = rng.randint(0, 5)
            if t == 0:
                v = rng.randint(-9, 9)
                items.append((num(v), 1, 0, 1, 0, 2, 1, 1, 1, 1, 0))
            elif t == 1:
                n = rng.randint(0, 4)
                items.append((matlit([list(range(n))]) if n else "[]",
                              n, int(n == 0), 1, 0, 2, n, int(n > 0) or 0,
                              n, 1, 0))
                if n == 0:
                    items[-1] = ("[]", 0, 1, 1, 0, 2, 0, 0, 0, 1, 0)
            elif t == 2:
                w = "".join(rng.choice("abc") for _ in
                            range(rng.randint(0, 4)))
                items.append((f"'{w}'", len(w), int(not w), 1, 0, 2,
                              len(w), 1, len(w), 0, 1))
            elif t == 3:
                items.append(("true", 1, 0, 1, 1, 2, 1, 1, 1, 0, 0))
            elif t == 4:
                items.append(("1i", 1, 0, 0, 0, 2, 1, 1, 1, 1, 0))
            else:
                m = rand_mat(rng, 2, 3)
                items.append((matlit(m), 3, 0, 1, 0, 2, 6, 2, 3, 1, 0))
        cl = celllit([[it[0] for it in items]])
        names = [("length", 1, "f"), ("isempty", 2, "b"),
                 ("isreal", 3, "b"), ("islogical", 4, "b"),
                 ("ndims", 5, "f"), ("prodofsize", 6, "f")]
        for nm, idx, kind in names:
            case(S, f"C={cl};x=cellfun('{nm}',C);",
                 [("x", mat([[it[idx] for it in items]], kind))],
                 f"string-name {nm}")
        for dim, idx in ((1, 7), (2, 8)):
            case(S, f"C={cl};x=cellfun('size',C,{dim});",
                 [("x", mat([[it[idx] for it in items]]))],
                 f"string-name size dim{dim}")
        for cls, idx in (("double", 9), ("char", 10)):
            case(S, f"C={cl};x=cellfun('isclass',C,'{cls}');",
                 [("x", mat([[it[idx] for it in items]], "b"))],
                 f"string-name isclass {cls}")
    for _ in range(10):
        vals = rand_mat(rng, 2, 3)
        cl = celllit([[num(v) for v in row] for row in vals])
        case(S, f"C={cl};x=cellfun(@(v) v>0,C);",
             [("x", mat([[v > 0 for v in row] for row in vals], "b"))],
             "logical out")
        case(S, f"C={cl};x=cellfun(@(v) 'a',C);",
             [("x", ("char", "aaa\naaa"))], "char out")
    # empty cell input keeps its size
    case(S, "x=cellfun(@(v) v,cell(0,3));",
         [("x", arr((0, 3), []))], "empty 0x3 uniform")
    case(S, "x=cellfun(@(v) v,cell(3,0),'UniformOutput',false);",
         [("x", cell((3, 0), [[], [], []]))], "empty 3x0 nonuniform")


def sec_cellfun_modes(rng):
    S = "cellfun_modes"
    for _ in range(18):
        r, c = rng.randint(1, 3), rng.randint(1, 3)
        vals = rand_mat(rng, r, c)
        cl = celllit([[num(v) for v in row] for row in vals])
        src = (f"C={cl};x=cellfun(@(v) [v v*2],C,"
               "'UniformOutput',false);")
        want = cell((r, c), [[mat([[v, v * 2]]) for v in row]
                             for row in vals])
        case(S, src, [("x", want)], "nonuniform vectors")
    for _ in range(12):
        # ErrorHandler: failing element replaced, index reported
        vals = [rng.randint(1, 9) for _ in range(4)]
        bad = rng.randint(0, 3)
        cells = [num(v) for v in vals]
        cells[bad] = "'txt'"
        src = (f"C={celllit([cells])};"
               "x=cellfun(@(v) v*2,C,'ErrorHandler',"
               "@(s,v) -s.index);")
        want = [v * 2 for v in vals]
        want[bad] = -(bad + 1)  # linear index, row vector
        case(S, src, [("x", mat([want]))], "ErrorHandler index")
    for _ in range(10):
        mats = [rand_mat(rng, rng.randint(1, 3), rng.randint(1, 4))
                for _ in range(3)]
        cl = celllit([[matlit(m) for m in mats]])
        src = f"C={cl};[a,b]=cellfun(@size,C);"
        case(S, src, [("a", mat([[len(m) for m in mats]])),
                      ("b", mat([[len(m[0]) for m in mats]]))],
             "multiple outputs @size")
    for _ in range(8):
        vals = [rng.randint(-9, 9) for _ in range(3)]
        cl = celllit([[num(v) for v in vals]])
        src = f"C={cl};[a,b]=cellfun(@(v) deal(v,v*2),C);"
        case(S, src, [("a", mat([vals])),
                      ("b", mat([[v * 2 for v in vals]]))],
             "multiple outputs deal")


def sec_arrayfun(rng):
    S = "arrayfun"
    for _ in range(24):
        r, c = rng.randint(1, 4), rng.randint(1, 4)
        vals = rand_mat(rng, r, c)
        k = rng.randint(-3, 3)
        src = (f"A={matlit(vals)};x=arrayfun(@(v) v*v+{k},A);"
               "y=arrayfun(@(v) [v -v],A,'UniformOutput',false);")
        case(S, src, [("x", mat([[v * v + k for v in row]
                                 for row in vals])),
                      ("y", cell((r, c),
                                 [[mat([[v, -v]]) for v in row]
                                  for row in vals]))], "uniform+cell")
    for _ in range(10):
        vals = [rng.randint(1, 9) for _ in range(4)]
        bad = rng.randint(0, 3)
        src_vals = list(vals)
        # error via indexing: func takes element, errors on sentinel
        src = (f"A={matlit([vals])};"
               f"x=arrayfun(@(v) v/(v-{vals[bad]})+v,A,"
               "'ErrorHandler',@(s,v) -s.index);")
        # v/(v-v)=Inf is not an error in MATLAB; use error() guard
        src = (f"A={matlit([vals])};"
               f"x=arrayfun(@(v) deal_if(v,{vals[bad]}),A);")
        # simpler documented-error route: log of negative is complex,
        # so use a handler case with sqrt of char-free sentinel via
        # indexing a fixed vector
        src = (f"A={matlit([vals])};w=[10 20 30];"
               "x=arrayfun(@(v) w(v),A,'ErrorHandler',"
               "@(s,v) -s.index);")
        want = []
        for i, v in enumerate(vals):
            want.append([10, 20, 30][v - 1] if 1 <= v <= 3
                        else -(i + 1))
        case(S, src, [("x", mat([want]))], "ErrorHandler")
    for _ in range(10):
        vals = [rng.randint(-9, 9) for _ in range(3)]
        src = (f"A={matlit([vals])};"
               "[a,b]=arrayfun(@(v) deal(v,v*2),A);")
        case(S, src, [("a", mat([vals])),
                      ("b", mat([[v * 2 for v in vals]]))],
             "multiple outputs")
    for _ in range(10):
        # structure array input (documented example form)
        vecs = [[rng.randint(0, 9) for _ in range(rng.randint(1, 4))]
                for _ in range(3)]
        cells = celllit([[matlit([v]) for v in vecs]])
        src = (f"S=struct('f',{cells});"
               "x=arrayfun(@(s) mean(s.f),S);"
               "y=arrayfun(@(s) numel(s.f),S);")
        case(S, src, [("x", mat([[sum(v) / len(v) for v in vecs]])),
                      ("y", mat([[len(v) for v in vecs]]))],
             "struct input")
    for _ in range(8):
        words = ["".join(rng.choice("abcde")
                         for _ in range(rng.randint(1, 4)))
                 for _ in range(3)]
        cl = celllit([[f"'{w}'" for w in words]])
        src = (f"A=string({cl});x=arrayfun(@(v) strlength(v),A);"
               "y=arrayfun(@(v) upper(v),A,'UniformOutput',false);")
        case(S, src, [("x", mat([[len(w) for w in words]])),
                      ("y", cell((1, 3),
                                 [[("string", (1, 1), [[w.upper()]])
                                   for w in words]]))],
             "string input")
    case(S, "x=arrayfun(@(v) upper(v),'ab','UniformOutput',false);",
         [("x", cell((1, 2), [[("char", "A"), ("char", "B")]]))],
         "char input")
    case(S, "x=size(arrayfun(@(v) v,zeros(0,3)));",
         [("x", mat([[0, 3]]))], "empty keeps size")


def sec_structfun(rng):
    S = "structfun"
    for _ in range(20):
        nf = rng.randint(2, 4)
        fields = rng.sample(FIELDS, nf)
        vals = [rng.randint(-9, 9) + rng.choice([0, 0.5])
                for _ in range(nf)]
        ssrc = struct_src(fields, [[{f: num(v)
                                     for f, v in zip(fields, vals)}]])
        case(S, f"S={ssrc};x=structfun(@(v) v*2,S);",
             [("x", mat([[v * 2] for v in vals]))],
             "uniform column")
        case(S, f"S={ssrc};x=structfun(@(v) [v v],S,"
                "'UniformOutput',false);",
             [("x", struct((1, 1), fields,
                           [[{f: mat([[v, v]])
                              for f, v in zip(fields, vals)}]]))],
             "nonuniform struct")
    for _ in range(10):
        fields = rng.sample(FIELDS, 3)
        mats = [rand_mat(rng, rng.randint(1, 3), rng.randint(1, 4))
                for _ in fields]
        ssrc = struct_src(fields, [[{f: matlit(m)
                                     for f, m in zip(fields, mats)}]])
        src = f"S={ssrc};[a,b]=structfun(@size,S);"
        case(S, src, [("a", mat([[len(m)] for m in mats])),
                      ("b", mat([[len(m[0])] for m in mats]))],
             "multiple outputs @size")
    for _ in range(10):
        fields = rng.sample(FIELDS, 3)
        vals = [rng.randint(1, 9) for _ in fields]
        bad = rng.randint(0, 2)
        lits = [num(v) for v in vals]
        lits[bad] = "'txt'"
        ssrc = struct_src(fields, [[dict(zip(fields, lits))]])
        src = (f"S={ssrc};x=structfun(@(v) v*2,S,'ErrorHandler',"
               "@(s,v) -s.index);")
        want = [[v * 2] for v in vals]
        want[bad] = [-(bad + 1)]
        case(S, src, [("x", mat(want))], "ErrorHandler")
    case(S, "x=structfun(@(v) v,struct());",
         [("x", arr((0, 1), []))], "empty struct column")
    case(S, "x=structfun(@(v) v>0,struct('a',1,'b',-2));",
         [("x", mat([[True], [False]], "b"))], "logical column")


def sec_spfun(rng):
    S = "spfun"
    for _ in range(24):
        r, c = rng.randint(2, 4), rng.randint(2, 4)
        vals = [[rng.choice([0, 0, rng.randint(-9, 9) or 3])
                 for _ in range(c)] for _ in range(r)]
        mode = rng.randint(0, 2)
        if mode == 0:
            fn, f = "@(v) v.^2", lambda v: v * v
        elif mode == 1:
            fn, f = "@exp", math.exp
        else:
            cut = rng.choice([v for row in vals for v in row if v]
                             or [1])
            fn, f = f"@(v) v-{cut}", lambda v, cut=cut: v - cut
        src = (f"A={matlit(vals)};x=spfun({fn},sparse(A));"
               "y=full(x);z=issparse(x);")
        want = [[f(v) if v else 0.0 for v in row] for row in vals]
        case(S, src, [("y", mat(want)), ("z", scal(True, "b"))],
             f"mode{mode}")
    for _ in range(8):
        vals = rand_mat(rng, 3, 3)
        vals = [[0 if rng.random() < 0.5 else v for v in row]
                for row in vals]
        src = (f"A={matlit(vals)};x=spfun(@(v) v*3,A);"
               "y=full(x);z=issparse(x);")
        case(S, src, [("y", mat([[v * 3 if v else 0.0 for v in row]
                                 for row in vals])),
                      ("z", scal(True, "b"))], "full input")
    case(S, "x=spfun(@(v) 0,sparse([1 0;0 3]));y=full(x);z=nnz(x);",
         [("y", mat([[0, 0], [0, 0]])), ("z", scal(0))],
         "all-zero result")


def sec_cell2mat(rng):
    S = "cell2mat"
    for _ in range(24):
        # random block partition of a matrix
        rb = [rng.randint(1, 2) for _ in range(rng.randint(1, 3))]
        cb = [rng.randint(1, 2) for _ in range(rng.randint(1, 3))]
        full = rand_mat(rng, sum(rb), sum(cb))
        blocks, r0 = [], 0
        for h in rb:
            row, c0 = [], 0
            for w in cb:
                blk = [row_[c0:c0 + w] for row_ in full[r0:r0 + h]]
                row.append(matlit(blk))
                c0 += w
            blocks.append(row)
            r0 += h
        src = f"x=cell2mat({celllit(blocks)});"
        case(S, src, [("x", mat(full))], "numeric blocks")
    for _ in range(12):
        words = ["".join(rng.choice("abcd")
                         for _ in range(rng.randint(1, 4)))
                 for _ in range(rng.randint(2, 4))]
        cl_row = celllit([[f"'{w}'" for w in words]])
        cl_col = celllit([[f"'{w}'"] for w in words])
        width = max(len(w) for w in words)
        padded = "\n".join(w.ljust(width) for w in words)
        src = f"x=cell2mat({cl_row});y=cell2mat({cl_col});"
        case(S, src, [("x", ("char", "".join(words))),
                      ("y", ("char", padded))], "char cells")
    for _ in range(10):
        a = [[rng.random() < 0.5 for _ in range(2)] for _ in range(2)]
        lit = celllit([["true" if v else "false" for v in row]
                       for row in a])
        # logical blocks: wrap each row as a logical vector cell
        rows = []
        for row in a:
            rows.append("[" + " ".join("true" if v else "false"
                                       for v in row) + "]")
        src = f"x=cell2mat({celllit([[rows[0]], [rows[1]]])});"
        case(S, src, [("x", mat(a, "b"))], "logical blocks")
    case(S, "x=cell2mat({[],[1 2];[3 4],[]});",
         [("x", mat([[1, 2], [3, 4]]))], "empty cells dropped")
    case(S, "x=cell2mat({});", [("x", arr((0, 0), []))], "empty cell")
    case(S, "x=cell2mat({[],[]});", [("x", arr((0, 0), []))],
         "two empty cells")
    case(S, "x=cell2mat({1,true});", [("x", mat([[1, 1]]))],
         "double+logical promotes")


def sec_mat2cell_num2cell(rng):
    S = "mat2cell_num2cell"
    for _ in range(24):
        rb = [rng.randint(0, 2) for _ in range(rng.randint(1, 3))]
        cb = [rng.randint(1, 2) for _ in range(rng.randint(1, 3))]
        if sum(rb) == 0:
            rb[0] = 1
        full = rand_mat(rng, sum(rb), sum(cb))
        src = (f"A={matlit(full)};"
               f"x=mat2cell(A,{matlit([rb])},{matlit([cb])});")
        rows, r0 = [], 0
        for h in rb:
            row, c0 = [], 0
            for w in cb:
                blk = [r_[c0:c0 + w] for r_ in full[r0:r0 + h]]
                row.append(mat(blk) if h and w else
                           arr((h, w), []))
                c0 += w
            rows.append(row)
            r0 += h
        case(S, src, [("x", cell((len(rb), len(cb)), rows))],
             "mat2cell split")
    for _ in range(10):
        rb = [rng.randint(1, 2) for _ in range(rng.randint(1, 3))]
        full = rand_mat(rng, sum(rb), rng.randint(1, 3))
        src = f"A={matlit(full)};x=mat2cell(A,{matlit([rb])});"
        rows, r0 = [], 0
        for h in rb:
            rows.append([mat(full[r0:r0 + h])])
            r0 += h
        case(S, src, [("x", cell((len(rb), 1), rows))],
             "mat2cell rowDist only")
    for _ in range(16):
        r, c = rng.randint(1, 3), rng.randint(1, 4)
        vals = rand_mat(rng, r, c)
        base = f"A={matlit(vals)};"
        case(S, base + "x=num2cell(A);",
             [("x", cell((r, c), [[scal(v) for v in row]
                                  for row in vals]))], "num2cell plain")
        case(S, base + "x=num2cell(A,1);",
             [("x", cell((1, c),
                         [[mat([[vals[i][j]] for i in range(r)])
                           for j in range(c)]]))], "num2cell dim1")
        case(S, base + "x=num2cell(A,2);",
             [("x", cell((r, 1), [[mat([row])] for row in vals]))],
             "num2cell dim2")
        case(S, base + "x=num2cell(A,[1 2]);",
             [("x", cell((1, 1), [[mat(vals)]]))],
             "num2cell dims vector")
    for _ in range(8):
        words = ["".join(rng.choice("abcde")
                         for _ in range(rng.randint(1, 3)))
                 for _ in range(3)]
        cl = celllit([[f"'{w}'" for w in words]])
        case(S, "x=num2cell('abc');",
             [("x", cell((1, 3), [[("char", ch) for ch in "abc"]]))],
             "num2cell char")
        case(S, f"x=num2cell(string({cl}));",
             [("x", cell((1, 3), [[("string", (1, 1), [[w]])
                                   for w in words]]))],
             "num2cell string")
        case(S, f"x=num2cell({cl});",
             [("x", cell((1, 3), [[cell((1, 1), [[("char", w)]])
                                   for w in words]]))],
             "num2cell cell")
    for _ in range(6):
        vals = [rng.randint(-9, 9) for _ in range(3)]
        cl = celllit([[num(v) for v in vals]])
        src = f"S=struct('a',{cl});x=num2cell(S);"
        want = cell((1, 3), [[struct((1, 1), ["a"],
                                      [[{"a": scal(v)}]])
                              for v in vals]])
        case(S, src, [("x", want)], "num2cell struct")
    case(S, "x=num2cell(zeros(0,3));",
         [("x", cell((0, 3), []))], "num2cell empty keeps size")
    case(S, "x=mat2cell(zeros(0,3),[],[1 2]);",
         [("x", cell((0, 2), []))], "mat2cell empty keeps size")
    case(S, "x=mat2cell('abcdef',[1],[2 2 2]);",
         [("x", cell((1, 3), [[("char", "ab"), ("char", "cd"),
                               ("char", "ef")]]))], "mat2cell char")


def sec_struct2cell_cell2struct(rng):
    S = "struct2cell_cell2struct"
    for _ in range(20):
        nf = rng.randint(2, 3)
        fields = rng.sample(FIELDS, nf)
        n = rng.randint(1, 4)
        vals = {f: [rng.randint(-9, 9) for _ in range(n)]
                for f in fields}
        rows = [[{f: num(vals[f][j]) for f in fields}
                 for j in range(n)]]
        ssrc = struct_src(fields, rows)
        src = f"S={ssrc};x=struct2cell(S);"
        want = cell((nf, n), [[scal(vals[f][j]) for j in range(n)]
                              for f in fields])
        case(S, src, [("x", want)], "struct2cell 1xN")
    for _ in range(10):
        fields = rng.sample(FIELDS, 2)
        vals = {f: [[rng.randint(-9, 9) for _ in range(2)]
                    for _ in range(2)] for f in fields}
        rows = [[{f: num(vals[f][i][j]) for f in fields}
                 for j in range(2)] for i in range(2)]
        ssrc = struct_src(fields, rows)
        src = f"S={ssrc};x=struct2cell(S);"
        # fields-by-2-by-2, column-major flat: (f,i,j) j outer? ND
        # cell flat order in Taraz nd representation is unknown;
        # compare through size + linear contents instead
        src = (f"S={ssrc};x=struct2cell(S);y=size(x);"
               "a=x{1,1,1};b=x{2,2,2};c=x{1,2,1};")
        case(S, src, [("y", mat([[2, 2, 2]])),
                      ("a", scal(vals[fields[0]][0][0])),
                      ("b", scal(vals[fields[1]][1][1])),
                      ("c", scal(vals[fields[0]][1][0]))],
             "struct2cell MxN ND")
    for _ in range(20):
        nf = rng.randint(2, 3)
        fields = rng.sample(FIELDS, nf)
        n = rng.randint(1, 3)
        vals = [[rng.randint(-9, 9) for _ in range(n)]
                for _ in range(nf)]
        cl = celllit([[num(v) for v in row] for row in vals])
        fl = celllit([[f"'{f}'" for f in fields]])
        want_row = [[{fields[i]: scal(vals[i][j])
                      for i in range(nf)} for j in range(n)]]
        want_col = [[{fields[i]: scal(vals[i][j])
                      for i in range(nf)}] for j in range(n)]
        case(S, f"C={cl};x=cell2struct(C,{fl},1);",
             [("x", struct((1, n), fields, want_row))],
             "cell2struct dim1")
        case(S, f"C={cl};x=cell2struct(C',string({fl}),2);",
             [("x", struct((n, 1), fields, want_col))],
             "cell2struct dim2 string fields")
    case(S, "x=struct2cell(struct());",
         [("x", cell((0, 1), []))], "struct2cell no fields")
    case(S, "x=cell2struct(cell(2,0),{'a','b'},1);y=fieldnames(x);",
         [("y", cell((2, 1), [[("char", "a")], [("char", "b")]]))],
         "cell2struct empty")


def sec_fieldops(rng):
    S = "fieldops"
    for _ in range(20):
        nf = rng.randint(2, 4)
        fields = rng.sample(FIELDS, nf)
        vals = [rng.randint(-9, 9) for _ in fields]
        ssrc = struct_src(fields, [[dict(zip(fields,
                                            [num(v) for v in vals]))]])
        drop = rng.choice(fields)
        keep = [f for f in fields if f != drop]
        kvals = [v for f, v in zip(fields, vals) if f != drop]
        src = (f"S={ssrc};x=fieldnames(S);y=rmfield(S,'{drop}');"
               "z=orderfields(S);")
        order = sorted(fields)
        ovals = [vals[fields.index(f)] for f in order]
        case(S, src, [
            ("x", cell((nf, 1), [[("char", f)] for f in fields])),
            ("y", struct((1, 1), keep,
                         [[dict(zip(keep,
                                    [scal(v) for v in kvals]))]])),
            ("z", struct((1, 1), order,
                         [[dict(zip(order,
                                    [scal(v) for v in ovals]))]])),
        ], "fieldnames/rmfield/orderfields alpha")
    for _ in range(14):
        fields = rng.sample(FIELDS, 3)
        vals = [rng.randint(-9, 9) for _ in fields]
        perm = list(range(3))
        rng.shuffle(perm)
        order = [fields[p] for p in perm]
        ovals = [vals[p] for p in perm]
        ssrc = struct_src(fields, [[dict(zip(fields,
                                            [num(v) for v in vals]))]])
        perm_src = matlit([[p + 1 for p in perm]])
        cl = celllit([[f"'{f}'" for f in order]])
        tsrc = struct_src(order, [[{f: "0" for f in order}]])
        src = (f"S={ssrc};a=orderfields(S,{perm_src});"
               f"b=orderfields(S,{cl});c=orderfields(S,{tsrc});")
        want = struct((1, 1), order,
                      [[dict(zip(order, [scal(v) for v in ovals]))]])
        case(S, src, [("a", want), ("b", want), ("c", want)],
             "orderfields perm/cellstr/struct")
    for _ in range(14):
        fields = rng.sample(FIELDS, 3)
        ssrc = struct_src(fields, [[{f: "1" for f in fields}]])
        names = fields + ["nope", "alsono"]
        rng.shuffle(names)
        cl = celllit([[f"'{n}'" for n in names]])
        want = mat([[n in fields for n in names]], "b")
        case(S, f"S={ssrc};x=isfield(S,{cl});", [("x", want)],
             "isfield cellstr")
        case(S, f"S={ssrc};x=isfield(S,string({cl}));",
             [("x", want)], "isfield string array")
        case(S, f"S={ssrc};x=isfield(S,'{fields[0]}');",
             [("x", scal(True, "b"))], "isfield char")
    for _ in range(16):
        n = rng.randint(2, 3)
        vals = [rng.randint(-9, 9) for _ in range(n)]
        cl = celllit([[num(v) for v in vals]])
        i = rng.randint(1, n)
        new = rng.randint(10, 99)
        base = f"S=struct('a',{cl});"
        case(S, base + f"x=getfield(S,{{{i}}},'a');",
             [("x", scal(vals[i - 1]))], "getfield indexed")
        case(S, base + f"T=setfield(S,{{{i}}},'a',{new});"
             f"x=T({i}).a;",
             [("x", scal(new))], "setfield indexed")
        case(S, f"S=struct('a',{vals[0]});"
             f"T=setfield(S,'c',{new});x=T.c;",
             [("x", scal(new))], "setfield new field")
    for _ in range(10):
        v = rng.randint(-9, 9)
        src = (f"S=struct('a',struct('b',{v}));"
               "x=getfield(S,'a','b');"
               "T=setfield(struct(),'a','b',7);y=T.a.b;"
               "U=setfield(S,'a','c',8);z=U.a.c;w=U.a.b;")
        case(S, src, [("x", scal(v)), ("y", scal(7)),
                      ("z", scal(8)), ("w", scal(v))],
             "nested get/set")
    for _ in range(8):
        # getfield into a cell-valued field with {k}
        vals = [rng.randint(-9, 9) for _ in range(3)]
        cl = celllit([[num(v) for v in vals]])
        k = rng.randint(1, 3)
        src = (f"S=struct('a',{{{cl}}});"
               f"x=getfield(S,'a',{{{k}}});")
        # struct('a',{{...}}) makes 1x1 struct whose a is the cell
        case(S, src, [("x", scal(vals[k - 1]))],
             "getfield cell index")
    case(S, "x=fieldnames(struct());",
         [("x", cell((0, 1), []))], "fieldnames no fields")
    case(S, "S=rmfield(struct('a',1),'a');x=fieldnames(S);",
         [("x", cell((0, 1), []))], "fieldnames after rmfield all")


def sec_deal_cellstr_ctor(rng):
    S = "deal_cellstr_ctor"
    for _ in range(14):
        vals = [rng.randint(-9, 9) for _ in range(3)]
        cl = celllit([[num(v) for v in vals]])
        src = (f"C={cl};[a,b,c]=deal(C{{:}});"
               f"[d,e]=deal({vals[0]});"
               f"S=struct('a',{cl});[f,g,h]=deal(S.a);")
        case(S, src, [("a", scal(vals[0])), ("b", scal(vals[1])),
                      ("c", scal(vals[2])), ("d", scal(vals[0])),
                      ("e", scal(vals[0])), ("f", scal(vals[0])),
                      ("g", scal(vals[1])), ("h", scal(vals[2]))],
             "deal expansion")
    for _ in range(12):
        words = ["".join(rng.choice("abcde")
                         for _ in range(rng.randint(1, 4)))
                 for _ in range(3)]
        cl_row = celllit([[f"'{w}'" for w in words]])
        cl_col = celllit([[f"'{w}'"] for w in words])
        row = cell((1, 3), [[("char", w) for w in words]])
        col = cell((3, 1), [[("char", w)] for w in words])
        case(S, f"x=cellstr({cl_row});", [("x", row)],
             "cellstr cellstr row")
        case(S, f"x=cellstr({cl_col});", [("x", col)],
             "cellstr cellstr col")
        case(S, f"x=cellstr(string({cl_row}));", [("x", row)],
             "cellstr string row")
        case(S, f"x=cellstr(string({cl_col}));", [("x", col)],
             "cellstr string col")
        case(S, f"x=cellstr('{words[0]}   ');",
             [("x", cell((1, 1), [[("char", words[0])]]))],
             "cellstr trims trailing")
    for src, want, label in [
            ("x=iscellstr({'a','b'});", True, "iscellstr true"),
            ("x=iscellstr({});", True, "iscellstr empty"),
            ("x=iscellstr(cell(0,3));", True, "iscellstr 0x3"),
            ("x=iscellstr({'a',1});", False, "iscellstr mixed"),
            ("x=iscellstr('a');", False, "iscellstr char"),
            ("x=iscellstr({string('a')});", False, "iscellstr string"),
            ("x=iscell({1});", True, "iscell"),
            ("x=isstruct(struct());", True, "isstruct"),
            ("x=iscell(1);", False, "iscell false"),
            ("x=isstruct({1});", False, "isstruct false")]:
        case(S, src, [("x", scal(want, "b"))], label)
    for _ in range(10):
        m, n = rng.randint(0, 3), rng.randint(0, 3)
        src = (f"x=cell({m},{n});y=cell([{m} {n}]);"
               f"z=cell({max(m,1)});")
        empty = arr((0, 0), [])
        want = cell((m, n), [[empty] * n for _ in range(m)])
        k = max(m, 1)
        case(S, src, [("x", want), ("y", want),
                      ("z", cell((k, k), [[empty] * k
                                          for _ in range(k)]))],
             "cell sizes")
    case(S, "x=cell(2,2,2);y=size(x);",
         [("y", mat([[2, 2, 2]]))], "cell ND")
    case(S, "x=cell([2 3 2]);y=size(x);",
         [("y", mat([[2, 3, 2]]))], "cell size vector ND")
    for _ in range(12):
        n = rng.randint(2, 3)
        a = [rng.randint(-9, 9) for _ in range(n)]
        cl = celllit([[num(v) for v in a]])
        src = (f"S=struct('a',{cl},'b',7);x=S({n}).a;y=S(1).b;"
               "z=size(S);")
        case(S, src, [("x", scal(a[-1])), ("y", scal(7)),
                      ("z", mat([[1, n]]))], "struct distribution")
    case(S, "x=struct();y=size(x);z=fieldnames(x);",
         [("y", mat([[1, 1]])), ("z", cell((0, 1), []))],
         "struct() empty")
    case(S, "x=struct('a',{});y=size(x);z=fieldnames(x);",
         [("y", mat([[0, 0]])),
          ("z", cell((1, 1), [[("char", "a")]]))],
         "struct empty cell field")


def sec_celldisp_cellplot(rng):
    S = "celldisp_cellplot"
    case(S, "a=exist('celldisp');b=exist('cellplot');",
         [("a", scal(5)), ("b", scal(5))], "exist")
    for _ in range(6):
        vals = [rng.randint(10, 99) for _ in range(3)]
        cl = celllit([[num(v) for v in vals]])
        output_case(S, f"C={cl};celldisp(C);",
                    [str(vals[0]), str(vals[2])], "celldisp values")
        output_case(S, f"C={cl};celldisp(C,'mycell');",
                    ["mycell"], "celldisp name")
    output_case(S, "celldisp({[1 2],'ab'});", ["ab"],
                "celldisp mixed")
    for _ in range(4):
        vals = [rng.randint(1, 9) for _ in range(2)]
        cl = celllit([[num(v) for v in vals]])
        case(S, f"C={cl};cellplot(C);x=1;",
             [("x", scal(1))], "cellplot statement")
    invalid(S, "celldisp(1);", "celldisp non-cell")
    invalid(S, "cellplot(1);", "cellplot non-cell")
    invalid(S, "celldisp({1},2);", "celldisp bad name")


def sec_invalid(rng):
    S = "invalid"
    cases = [
        ("x=cellfun(@plus,{1,2},{1,2,3});", "cellfun size mismatch"),
        ("x=cellfun(@(v) [v v],{1,2});", "cellfun uniform nonscalar"),
        ("x=arrayfun(@(v) [v v],[1 2]);", "arrayfun uniform nonscalar"),
        ("x=arrayfun(@plus,[1 2],[1 2 3]);", "arrayfun size mismatch"),
        ("x=structfun(@(v) [v v],struct('a',1));",
         "structfun uniform nonscalar"),
        ("x=cellfun(@(v) v,{1},'Bogus',true);", "cellfun bad option"),
        ("x=cell2mat({[1 2];[3 4 5]});", "cell2mat width mismatch"),
        ("x=cell2mat({'a',1});", "cell2mat char+double"),
        ("x=cell2mat({{1},{2}});", "cell2mat nested cell"),
        ("x=cell2mat(1);", "cell2mat non-cell"),
        ("x=mat2cell([1 2;3 4],[1 2],[2]);", "mat2cell sum mismatch"),
        ("x=mat2cell([1 2;3 4],[2],[1 2]);", "mat2cell col sum"),
        ("x=cell2struct({1,2},{'a','b','c'},1);",
         "cell2struct field count"),
        ("x=cell2struct({1;2},{'a','b'},3);", "cell2struct dim"),
        ("x=rmfield(struct('a',1),'z');", "rmfield missing"),
        ("x=orderfields(struct('a',1,'b',2),[1 1]);",
         "orderfields bad perm"),
        ("x=orderfields(struct('a',1),{'a','b'});",
         "orderfields extra name"),
        ("x=getfield(struct('a',1),'z');", "getfield missing"),
        ("x=fieldnames([1 2]);", "fieldnames non-struct"),
        ("x=cellstr(1);", "cellstr numeric"),
        ("x=struct('a',1,'b');", "struct odd args"),
        ("x=struct('1a',1);", "struct invalid field name"),
        ("x=struct('a',{1,2},'b',{3,4,5});", "struct cell mismatch"),
        ("[a,b,c]=deal(1,2);", "deal too many outputs"),
        ("x=cell(-1,2);", "cell negative size"),
        ("x=isfield(struct('a',1),1);", "isfield numeric name"),
        ("x=spfun(@(v) v,'ab');", "spfun char input"),
        ("x=num2cell([1 2],0);", "num2cell dim zero"),
    ]
    for src, label in cases:
        invalid(S, src, label)


def main():
    for seed in SEEDS:
        rng = random.Random(seed)
        sec_cellfun_uniform(rng)
        sec_cellfun_modes(rng)
        sec_arrayfun(rng)
        sec_structfun(rng)
        sec_spfun(rng)
        sec_cell2mat(rng)
        sec_mat2cell_num2cell(rng)
        sec_struct2cell_cell2struct(rng)
        sec_fieldops(rng)
        sec_deal_cellstr_ctor(rng)
        sec_celldisp_cellplot(rng)
        sec_invalid(rng)
    tot_c = tot_e = tot_b = 0
    for section in sorted(STATS):
        c, e, b = STATS[section]
        tot_c += c
        tot_e += e
        tot_b += b
        print(f"{section}: cases={c} elements={e} mismatch={b}")
    print(f"TOTAL: cases={tot_c} elements={tot_e} mismatch={tot_b}")
    print(f"builtins={len(mr.BUILTINS)}")
    for (section, label), (c, e, b) in sorted(LABEL_STATS.items()):
        if b:
            print(f"  LABEL [{section}] {label}: cases={c} "
                  f"elements={e} mismatch={b}")
    for section, label, bad, n in EXAMPLES:
        print(f"  [{section}] {bad}/{n} {label[:300]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
