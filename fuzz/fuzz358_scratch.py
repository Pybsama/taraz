#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 358 Lane 2: differential fuzz of table/categorical family.

Reference: independent Python arithmetic + documented MathWorks
contract (table/array2table/cell2table/struct2table/table2array/
table2cell/table2struct/height/width/head/tail/summary/sortrows/
rowfun/varfun/join/innerjoin/outerjoin/groupsummary/groupcounts/
categorical and the *cats family, R2026b pages).  Element counting:
a case's expected value is a flat token list (shape, names,
categories, ordinal flag and every cell value are elements); a
wrong shape or an error on a valid call mismatches every element.
A structurally invalid input is one element and must raise
EvalError (a raw Python leak mismatches).
"""
import math
import random
import statistics
import sys
from collections import Counter, defaultdict

import mr
import numpy as np

SEEDS = [358358, 2718, 42]
CASES = []


def case(section, src, expect=None, invalid=False, tag=None):
    CASES.append(dict(section=section, src=src, expect=expect or {},
                      invalid=invalid, tag=tag))


# ---------------------------------------------------------- canon
def numtok(v):
    v = float(v)
    return ("num", "nan" if math.isnan(v) else round(v, 9))


def canon(v):
    if isinstance(v, np.ndarray):
        kind = "logical" if v.dtype == bool else (
            "complex" if np.iscomplexobj(v) else "double")
        out = [("shape",) + tuple(v.shape), ("kind", kind)]
        for x in v.ravel(order="C"):
            out.append(("bool", bool(x)) if kind == "logical"
                       else numtok(x))
        return out
    if isinstance(v, str):
        return [("char", v)]
    if isinstance(v, mr.CellArray):
        out = [("cell",) + tuple(v.shape)]
        for row in v.data:
            for x in row:
                out += canon(x)
        return out
    if isinstance(v, mr.StringArray):
        out = [("string",) + tuple(v.shape)]
        for row in v.data:
            for x in row:
                out.append(("str", x))
        return out
    if isinstance(v, mr.CategoricalArray):
        out = [("cat",) + tuple(v.shape)]
        for row in v.data:
            for x in row:
                out.append(("catelem", x))
        out += [("catname", c) for c in v.cats]
        out.append(("ordinal", bool(v.ordinal)))
        return out
    if isinstance(v, mr.DateTimeArray):
        out = [("datetime",) + tuple(v.shape)]
        for row in v.data:
            for x in row:
                out.append(numtok(x))
        return out
    if isinstance(v, mr.DurationArray):
        out = [("duration",) + tuple(v.shape)]
        for row in v.data:
            for x in row:
                out.append(numtok(x))
        return out
    if isinstance(v, mr.TableArray):
        out = [("table", v.height, v.width)]
        out += [("varname", n) for n in v.names]
        if v.rownames:
            out += [("rowname", n) for n in v.rownames]
        else:
            out.append(("rownames", None))
        for c in v.cols:
            out += canon(c)
        return out
    if isinstance(v, mr.StructArray):
        out = [("struct",) + tuple(v.shape)]
        out += [("field", f) for f in v.fields]
        for row in v.data:
            for d in row:
                for f in v.fields:
                    out += canon(d[f])
        return out
    return [("other", type(v).__name__, repr(v)[:80])]


# ------------------------------------------------- expected builders
def E_num(mat, kind="double"):
    if mat and not isinstance(mat[0], (list, tuple)):
        mat = [[x] for x in mat]
    r = len(mat)
    c = len(mat[0]) if r else 0
    out = [("shape", r, c), ("kind", kind)]
    for row in mat:
        for x in row:
            out.append(("bool", bool(x)) if kind == "logical"
                       else numtok(x))
    return out


def E_bool(mat):
    return E_num(mat, "logical")


def E_cellstr(vals, shape=None):
    if shape is None:
        shape = (len(vals), 1)
    return [("cell",) + shape] + [("char", v) for v in vals]


def E_string(vals, shape=None):
    if shape is None:
        shape = (len(vals), 1)
    return [("string",) + shape] + [("str", v) for v in vals]


def E_cat(elems, cats, ordinal=False, shape=None):
    if shape is None:
        shape = (len(elems), 1)
    out = [("cat",) + shape] + [("catelem", e) for e in elems]
    out += [("catname", c) for c in cats]
    out.append(("ordinal", ordinal))
    return out


def E_table(names, cols, rownames=None):
    h = 0
    # height from first col token shape if present
    out = [("table", None, len(names))]
    out += [("varname", n) for n in names]
    if rownames:
        out += [("rowname", n) for n in rownames]
        h = len(rownames)
    else:
        out.append(("rownames", None))
    for c in cols:
        out += c
    return out


def fix_height(tokens, h):
    tokens = list(tokens)
    tokens[0] = ("table", h, tokens[0][2])
    return tokens


def E_struct(fields, rows):
    """rows: list of dict field -> token list; column struct."""
    out = [("struct", len(rows), 1)]
    out += [("field", f) for f in fields]
    for d in rows:
        for f in fields:
            out += d[f]
    return out


# --------------------------------------------------- source builders
def vec(vals):
    return "[" + ";".join(fmt(x) for x in vals) + "]"


def rowvec(vals):
    return "[" + " ".join(fmt(x) for x in vals) + "]"


def mat(rows):
    return "[" + ";".join(" ".join(fmt(x) for x in r) for r in rows) + "]"


def fmt(x):
    if isinstance(x, bool):
        return "true" if x else "false"
    if isinstance(x, float) and math.isnan(x):
        return "NaN"
    return repr(x)


def cellstr(vals):
    return "{" + ";".join(f"'{v}'" for v in vals) + "}"


def names_cell(vals):
    return "{" + ",".join(f"'{v}'" for v in vals) + "}"


def datenum(y, m, d):
    import datetime
    return datetime.date(y, m, d).toordinal() + 366


LABELS = ["ant", "bee", "cat", "dog", "elk"]


def gen(seed):
    rng = random.Random(seed)
    for trial in range(6):
        h = rng.randint(2, 9)
        a = [rng.randint(-5, 20) for _ in range(h)]
        b = [rng.randint(0, 50) for _ in range(h)]
        g = [rng.randint(1, 3) for _ in range(h)]
        lab = [rng.choice(LABELS[:4]) for _ in range(h)]
        lg = [rng.random() < 0.5 for _ in range(h)]
        cats = sorted(set(lab))
        rn = [f"r{i+1}" for i in range(h)]

        # ---- table construction
        src = (f"x=table({vec(a)},{vec(b)},'VariableNames',"
               f"{{'A','B'}});")
        case("table", src, {"x": fix_height(E_table(
            ["A", "B"], [E_num(a), E_num(b)]), h)})
        src = f"x=table({vec(a)},{cellstr(lab)},{vec(lg)});"
        case("table", src, {"x": fix_height(E_table(
            ["Var1", "Var2", "Var3"],
            [E_num(a), E_cellstr(lab), E_bool(lg)]), h)})
        src = (f"x=table({vec(a)},categorical({cellstr(lab)}),"
               f"'VariableNames',{{'A','C'}},'RowNames',"
               f"{names_cell(rn)});")
        case("table", src, {"x": fix_height(E_table(
            ["A", "C"], [E_num(a), E_cat(lab, cats)], rn), h)})
        wide = [[a[i], b[i]] for i in range(h)]
        src = (f"x=table({mat(wide)},{vec(g)},'VariableNames',"
               f"{{'W','G'}}); y=width(x); z=height(x);")
        case("table", src, {
            "x": fix_height(E_table(["W", "G"],
                                    [E_num(wide), E_num(g)]), h),
            "y": E_num([[2]]), "z": E_num([[h]])})
        src = (f"x=table(string({cellstr(lab)}),{vec(a)});"
               f"y=istable(x); z=istable({vec(a)});")
        case("table", src, {
            "x": fix_height(E_table(["Var1", "Var2"],
                                    [E_string(lab), E_num(a)]), h),
            "y": E_bool([[True]]), "z": E_bool([[False]])})

        # ---- array2table
        src = f"x=array2table({mat(wide)});"
        case("array2table", src, {"x": fix_height(E_table(
            ["Var1", "Var2"],
            [E_num([r[0] for r in wide]),
             E_num([r[1] for r in wide])]), h)})
        src = (f"x=array2table({mat(wide)},'VariableNames',"
               f"{{'A','B'}},'RowNames',{names_cell(rn)});")
        case("array2table", src, {"x": fix_height(E_table(
            ["A", "B"], [E_num(a), E_num(b)], rn), h)}, tag="D1")
        src = f"x=array2table({cellstr(lab)});"
        case("array2table", src, {"x": fix_height(E_table(
            ["Var1"], [E_cellstr(lab)]), h)})
        src = (f"x=array2table(categorical({cellstr(lab)}));"
               f"y=x.Var1;")
        case("array2table", src, {
            "x": fix_height(E_table(["Var1"],
                                    [E_cat(lab, cats)]), h),
            "y": E_cat(lab, cats)})

        # ---- cell2table (new name)
        cells = "{" + ";".join(
            f"{a[i]},'{lab[i]}',{fmt(lg[i])}" for i in range(h)) + "}"
        src = (f"x=cell2table({cells},'VariableNames',"
               f"{{'A','C','L'}});")
        case("cell2table", src, {"x": fix_height(E_table(
            ["A", "C", "L"],
            [E_num(a), E_string(lab), E_bool(lg)]), h)})
        src = (f"x=cell2table({cells},'RowNames',"
               f"{names_cell(rn)});")
        case("cell2table", src, {"x": fix_height(E_table(
            ["Var1", "Var2", "Var3"],
            [E_num(a), E_string(lab), E_bool(lg)], rn), h)})

        # ---- struct2table
        src = (f"s=struct('A',{{{','.join(fmt(x) for x in a)}}},"
               f"'B',{{{','.join(fmt(x) for x in b)}}});"
               f"x=struct2table(s);")
        case("struct2table", src, {"x": fix_height(E_table(
            ["A", "B"], [E_num(a), E_num(b)]), h)})
        src = f"s=struct('A',{vec(a)},'B',{vec(b)});x=struct2table(s);"
        case("struct2table", src, {"x": fix_height(E_table(
            ["A", "B"], [E_num(a), E_num(b)]), h)})

        # ---- table2array / table2cell / table2struct
        src = (f"T=table({vec(a)},{vec(b)});x=table2array(T);")
        case("table2array", src,
             {"x": E_num([[a[i], b[i]] for i in range(h)])})
        src = f"T=table({vec(lg)},{vec([not v for v in lg])});" \
              f"x=table2array(T);"
        case("table2array", src, {"x": E_bool(
            [[lg[i], not lg[i]] for i in range(h)])}, tag="D8")
        src = (f"T=table(string({cellstr(lab)}),"
               f"string({cellstr(lab[::-1])}));x=table2array(T);")
        case("table2array", src, {"x": E_string(
            [v for pair in zip(lab, lab[::-1]) for v in pair],
            (h, 2))})
        src = (f"T=table({vec(a)},{cellstr(lab)},{vec(lg)},"
               f"'VariableNames',{{'A','C','L'}});"
               f"x=table2cell(T);")
        exp = [("cell", h, 3)]
        for i in range(h):
            exp += E_num([[a[i]]]) + [("char", lab[i])] \
                + E_bool([[lg[i]]])
        case("table2cell", src, {"x": exp})
        src = (f"T=table({vec(a)},categorical({cellstr(lab)}),"
               f"'VariableNames',{{'A','C'}});x=table2cell(T);")
        exp = [("cell", h, 2)]
        for i in range(h):
            exp += E_num([[a[i]]]) + E_cat([lab[i]], cats)
        case("table2cell", src, {"x": exp})
        src = (f"T=table({vec(a)},{vec(b)},'VariableNames',"
               f"{{'A','B'}});x=table2struct(T);")
        case("table2struct", src, {"x": E_struct(
            ["A", "B"],
            [{"A": E_num([[a[i]]]), "B": E_num([[b[i]]])}
             for i in range(h)])})
        src = (f"T=table({vec(a)},{vec(b)},'VariableNames',"
               f"{{'A','B'}});x=table2struct(T,'ToScalar',true);")
        case("table2struct", src, {"x": E_struct(
            ["A", "B"], [{"A": E_num(a), "B": E_num(b)}])})
        src = (f"T=table({vec(a)},{cellstr(lab)},'VariableNames',"
               f"{{'A','C'}});x=table2struct(T);")
        case("table2struct", src, {"x": E_struct(
            ["A", "C"],
            [{"A": E_num([[a[i]]]), "C": [("char", lab[i])]}
             for i in range(h)])}, tag="D8")

        # ---- head / tail / size
        for k in (0, 1, 3, h, h + 4):
            src = (f"T=table({vec(a)},{vec(b)},'VariableNames',"
                   f"{{'A','B'}});x=head(T,{k});y=tail(T,{k});")
            kh = min(k, h)
            case("headtail", src, {
                "x": fix_height(E_table(
                    ["A", "B"],
                    [E_num(a[:kh]) if kh else E_num([], ),
                     E_num(b[:kh]) if kh else E_num([])]), kh)
                if kh else fix_height(E_table(
                    ["A", "B"],
                    [[("shape", 0, 1), ("kind", "double")]] * 2), 0),
                "y": fix_height(E_table(
                    ["A", "B"],
                    [E_num(a[h-kh:]) if kh else
                     [("shape", 0, 1), ("kind", "double")],
                     E_num(b[h-kh:]) if kh else
                     [("shape", 0, 1), ("kind", "double")]]), kh)})
        src = f"T=table({vec(a)});x=size(T);y=size(T,1);z=size(T,2);"
        case("headtail", src, {"x": E_num([[h, 1]]),
                               "y": E_num([[h]]), "z": E_num([[1]])})

        # ---- sortrows
        order = sorted(range(h), key=lambda i: (a[i], b[i]))
        src = (f"T=table({vec(a)},{vec(b)},'VariableNames',"
               f"{{'A','B'}});x=sortrows(T);")
        case("sortrows", src, {"x": fix_height(E_table(
            ["A", "B"], [E_num([a[i] for i in order]),
                         E_num([b[i] for i in order])]), h)})
        order = sorted(range(h), key=lambda i: -a[i])
        src = (f"T=table({vec(a)},{vec(b)},'VariableNames',"
               f"{{'A','B'}},'RowNames',{names_cell(rn)});"
               f"x=sortrows(T,'A','descend');")
        # stable: ties keep original order
        case("sortrows", src, {"x": fix_height(E_table(
            ["A", "B"], [E_num([a[i] for i in order]),
                         E_num([b[i] for i in order])],
            [rn[i] for i in order]), h)})
        order = sorted(range(h), key=lambda i: cats.index(lab[i]))
        src = (f"T=table(categorical({cellstr(lab)}),{vec(b)},"
               f"'VariableNames',{{'C','B'}});x=sortrows(T,'C');")
        case("sortrows", src, {"x": fix_height(E_table(
            ["C", "B"], [E_cat([lab[i] for i in order], cats),
                         E_num([b[i] for i in order])]), h)})

        # ---- rowfun / varfun
        src = (f"T=table({vec(a)},{vec(b)},'VariableNames',"
               f"{{'A','B'}});x=rowfun(@(u,v) u+v,T,"
               f"'OutputVariableNames','S');")
        case("rowfun", src, {"x": fix_height(E_table(
            ["S"], [E_num([a[i] + b[i] for i in range(h)])]), h)})
        src = (f"T=table({vec(a)},{vec(b)},'VariableNames',"
               f"{{'A','B'}});x=rowfun(@(u,v) u*v,T,"
               f"'OutputFormat','uniform');")
        case("rowfun", src,
             {"x": E_num([a[i] * b[i] for i in range(h)])})
        src = (f"T=table({vec(a)},{vec(b)},'VariableNames',"
               f"{{'A','B'}});x=varfun(@mean,T);")
        case("varfun", src, {"x": fix_height(E_table(
            ["mean_A", "mean_B"],
            [E_num([[sum(a) / h]]), E_num([[sum(b) / h]])]), 1)})
        src = (f"T=table({vec(g)},{vec(b)},'VariableNames',"
               f"{{'G','B'}});x=varfun(@sum,T,"
               f"'GroupingVariables','G');")
        groups = sorted(set(g))
        case("varfun", src, {"x": fix_height(E_table(
            ["G", "GroupCount", "sum_B"],
            [E_num(groups),
             E_num([g.count(v) for v in groups]),
             E_num([sum(b[i] for i in range(h) if g[i] == v)
                    for v in groups])]), len(groups))})

        # ---- groupsummary / groupcounts
        for method, fn in (("mean", lambda v: sum(v) / len(v)),
                           ("sum", sum), ("min", min), ("max", max),
                           ("median", statistics.median)):
            src = (f"T=table({vec(g)},{vec(b)},'VariableNames',"
                   f"{{'G','B'}});x=groupsummary(T,'G','{method}',"
                   f"'B');")
            case("groupsummary", src, {"x": fix_height(E_table(
                ["G", "GroupCount", f"{method}_B"],
                [E_num(groups),
                 E_num([g.count(v) for v in groups]),
                 E_num([fn([b[i] for i in range(h) if g[i] == v])
                        for v in groups])]), len(groups))})
        src = (f"T=table(categorical({cellstr(lab)}),{vec(b)},"
               f"'VariableNames',{{'C','B'}});"
               f"x=groupsummary(T,'C','mean','B');")
        case("groupsummary", src, {"x": fix_height(E_table(
            ["C", "GroupCount", "mean_B"],
            [E_cat(cats, cats),
             E_num([lab.count(v) for v in cats]),
             E_num([sum(b[i] for i in range(h) if lab[i] == v)
                    / lab.count(v) for v in cats])]), len(cats))})
        src = (f"T=table({vec(g)},{vec(b)},'VariableNames',"
               f"{{'G','B'}});x=groupcounts(T,'G');")
        case("groupcounts", src, {"x": fix_height(E_table(
            ["G", "GroupCount", "Percent"],
            [E_num(groups), E_num([g.count(v) for v in groups]),
             E_num([100 * g.count(v) / h for v in groups])]),
            len(groups))})
        src = (f"T=table(categorical({cellstr(lab)}),{vec(b)},"
               f"'VariableNames',{{'C','B'}});x=groupcounts(T,'C');")
        case("groupcounts", src, {"x": fix_height(E_table(
            ["C", "GroupCount", "Percent"],
            [E_cat(cats, cats), E_num([lab.count(v) for v in cats]),
             E_num([100 * lab.count(v) / h for v in cats])]),
            len(cats))})

        # ---- categorical construction and ops
        src = (f"c=categorical({cellstr(lab)});x=categories(c);"
               f"y=countcats(c);z=iscategorical(c);w=isordinal(c);")
        case("categorical", src, {
            "x": E_cellstr(cats),
            "y": E_num([lab.count(v) for v in cats]),
            "z": E_bool([[True]]), "w": E_bool([[False]])})
        vals = [rng.randint(1, 3) for _ in range(h)]
        src = (f"c=categorical({vec(vals)},[1 2 3],"
               f"{{'low','mid','high'}},'Ordinal',true);"
               f"x=categories(c);y=countcats(c);z=isordinal(c);"
               f"w=double(c);")
        case("categorical", src, {
            "x": E_cellstr(["low", "mid", "high"]),
            "y": E_num([vals.count(v) for v in (1, 2, 3)]),
            "z": E_bool([[True]]), "w": E_num(vals)})
        src = (f"c=categorical({vec(vals)});x=categories(c);"
               f"y=countcats(c);")
        vcats = [str(v) for v in sorted(set(vals))]
        case("categorical", src, {
            "x": E_cellstr(vcats),
            "y": E_num([vals.count(int(v)) for v in vcats])})
        src = (f"c=categorical({cellstr(lab)});"
               f"x=iscategory(c,{{'{cats[0]}','nope'}});"
               f"y=isprotected(c);")
        case("categorical", src, {
            "x": E_bool([[True, False]]), "y": E_bool([[False]])})
        src = (f"c=categorical({cellstr(lab)},'Ordinal',true);"
               f"x=isprotected(c);y=isordinal(c);")
        case("categorical", src, {"x": E_bool([[True]]),
                                  "y": E_bool([[True]])})
        # comparisons / unique / sort / ismember
        src = (f"c=categorical({cellstr(lab)});"
               f"x=(c=='{cats[0]}');y=unique(c);z=sort(c);")
        case("catops", src, {
            "x": E_bool([v == cats[0] for v in lab]),
            "y": E_cat(cats, cats),
            "z": E_cat(sorted(lab, key=cats.index), cats)})
        src = (f"c=categorical({cellstr(lab)},"
               f"{names_cell(cats)},'Ordinal',true);"
               f"x=(c<'{cats[-1]}');y=min(c);z=max(c);")
        case("catops", src, {
            "x": E_bool([cats.index(v) < len(cats) - 1 for v in lab]),
            "y": E_cat([min(lab, key=cats.index)], cats, True),
            "z": E_cat([max(lab, key=cats.index)], cats, True)})
        # modify cats
        rev = cats[::-1]
        src = (f"c=categorical({cellstr(lab)});"
               f"d=reordercats(c,{names_cell(rev)});"
               f"x=categories(d);y=countcats(d);")
        case("catmodify", src, {
            "x": E_cellstr(rev),
            "y": E_num([lab.count(v) for v in rev])})
        src = (f"c=categorical({cellstr(lab)});"
               f"d=addcats(c,'zebra');x=categories(d);"
               f"y=countcats(d);e=removecats(d);z=categories(e);")
        case("catmodify", src, {
            "x": E_cellstr(cats + ["zebra"]),
            "y": E_num([lab.count(v) for v in cats] + [0]),
            "z": E_cellstr(cats)})
        src = (f"c=categorical({cellstr(lab)});"
               f"d=renamecats(c,'{cats[0]}','renamed');"
               f"x=categories(d);y=string(d);")
        newcats = ["renamed" if v == cats[0] else v for v in cats]
        case("catmodify", src, {
            "x": E_cellstr(newcats),
            "y": E_string(["renamed" if v == cats[0] else v
                           for v in lab])})
        if len(cats) >= 2:
            src = (f"c=categorical({cellstr(lab)});"
                   f"d=mergecats(c,{{'{cats[0]}','{cats[1]}'}},"
                   f"'merged');x=categories(d);y=string(d);")
            mcats = ["merged"] + cats[2:]
            case("catmodify", src, {
                "x": E_cellstr(mcats),
                "y": E_string(["merged" if v in cats[:2] else v
                               for v in lab])})
            src = (f"c=categorical({cellstr(lab)});"
                   f"d=setcats(c,{{'{cats[0]}','zebra'}});"
                   f"x=categories(d);y=isundefined(d);")
            case("catmodify", src, {
                "x": E_cellstr([cats[0], "zebra"]),
                "y": E_bool([v != cats[0] for v in lab])})
            src = (f"c=categorical({cellstr(lab)});"
                   f"d=removecats(c,'{cats[0]}');"
                   f"x=categories(d);y=isundefined(d);")
            case("catmodify", src, {
                "x": E_cellstr(cats[1:]),
                "y": E_bool([v == cats[0] for v in lab])})

        # ---- joins (keys 1..h shuffled right)
        keys = list(range(1, h + 1))
        perm = keys[:]
        rng.shuffle(perm)
        yv = [100 + k for k in perm]
        src = (f"A=table({vec(keys)},{vec(a)},'VariableNames',"
               f"{{'K','X'}});B=table({vec(perm)},{vec(yv)},"
               f"'VariableNames',{{'K','Y'}});[x,ib]=join(A,B);")
        ib = [perm.index(k) + 1 for k in keys]
        case("join", src, {
            "x": fix_height(E_table(
                ["K", "X", "Y"],
                [E_num(keys), E_num(a),
                 E_num([100 + k for k in keys])]), h),
            "ib": E_num(ib)})
        # innerjoin with duplicate left keys
        lk = [rng.randint(1, 3) for _ in range(h)]
        rk = [1, 2, 3]
        src = (f"A=table({vec(lk)},{vec(a)},'VariableNames',"
               f"{{'K','X'}});B=table({vec(rk)},[10;20;30],"
               f"'VariableNames',{{'K','Y'}});x=innerjoin(A,B);")
        rows = [(lk[i], a[i], 10 * lk[i]) for i in
                sorted(range(h), key=lambda i: lk[i])]
        case("join", src, {"x": fix_height(E_table(
            ["K", "X", "Y"],
            [E_num([r[0] for r in rows]),
             E_num([r[1] for r in rows]),
             E_num([r[2] for r in rows])]), len(rows))},
             tag="D4")
        # outerjoin default: separate key variables
        src = (f"A=table([1;2;3],[10;20;30],'VariableNames',"
               f"{{'K','X'}});B=table([2;3;4],[200;300;400],"
               f"'VariableNames',{{'K','Y'}});x=outerjoin(A,B);")
        case("join", src, {"x": fix_height(E_table(
            ["K_Tleft", "X", "K_Tright", "Y"],
            [E_num([1, 2, 3, float("nan")]),
             E_num([10, 20, 30, float("nan")]),
             E_num([float("nan"), 2, 3, 4]),
             E_num([float("nan"), 200, 300, 400])]), 4)}, tag="D4")

    # ---------- deterministic contract cases (per seed) ----------
    D = [
        # D1 constructor contract
        ("ctor", "x=table([1;2],[3;4],'VariableNames',{'A','A'});",
         None, True, "D1"),
        ("ctor", "x=table([1;2],3);", None, True, "D1"),
        ("ctor", "T=table([1;2],[3;4],'VariableNames',"
                 "{'A B','1C'});x=T.Properties.VariableNames;",
         {"x": E_cellstr(["A B", "1C"], (1, 2))}, False, "D1"),
        ("ctor", "s=struct('A',[1;2],'B',[3;4]);"
                 "x=struct2table(s,'AsArray',true);",
         {"x": fix_height(E_table(["A", "B"],
                                  [E_num([1, 2]), E_num([3, 4])]),
                          1)}, False, "D1"),
        ("ctor", "s=struct('A',{1,2},'B',{3,4});"
                 "x=struct2table(s,'RowNames',{'r1','r2'});",
         {"x": fix_height(E_table(["A", "B"],
                                  [E_num([1, 2]), E_num([3, 4])],
                                  ["r1", "r2"]), 2)}, False, "D1"),
        ("ctor", "T=table([1;2],[3;4],'DimensionNames',"
                 "{'Obs','Vars'});x=T.Properties.DimensionNames;",
         {"x": E_cellstr(["Obs", "Vars"], (1, 2))}, False, "D1"),
        # D2 height/width arrays + Properties
        ("props", "x=height([1 2;3 4]);y=width([1 2;3 4]);",
         {"x": E_num([[2]]), "y": E_num([[2]])}, False, "D2"),
        ("props", "x=height({'a','b';'c','d'});y=width('abc');",
         {"x": E_num([[2]]), "y": E_num([[3]])}, False, "D2"),
        ("props", "c=categorical({'a';'b'});x=height(c);y=width(c);",
         {"x": E_num([[2]]), "y": E_num([[1]])}, False, "D2"),
        ("props", "T=table([1;2],[3;4],'RowNames',{'r1','r2'});"
                  "x=T.Properties.RowNames;",
         {"x": E_cellstr(["r1", "r2"])}, False, "D2"),
        ("props", "T=table([1;2]);x=T.Properties.VariableDescriptions;"
                  "y=T.Properties.VariableUnits;"
                  "z=T.Properties.Description;",
         {"x": E_cellstr([""], (1, 1)),
          "y": E_cellstr([""], (1, 1)), "z": [("char", "")]},
         False, "D2"),
        # D3 summary
        ("summary", "T=table([3;1;2],[10;20;30],'VariableNames',"
                    "{'A','B'});s=summary(T);x=s.A.Min;y=s.A.Median;"
                    "z=s.A.Max;w=s.A.Mean;v=s.A.NumMissing;",
         {"x": E_num([[1]]), "y": E_num([[2]]), "z": E_num([[3]]),
          "w": E_num([[2]]), "v": E_num([[0]])}, False, "D3"),
        ("summary", "T=table(categorical({'b';'a';'b'}),[1;2;3],"
                    "'VariableNames',{'C','X'});s=summary(T);"
                    "x=s.C.Categories;y=s.C.Counts;",
         {"x": E_cellstr(["a", "b"]), "y": E_num([1, 2])},
         False, "D3"),
        ("summary", "c=categorical({'b';'a';'b'});s=summary(c);"
                    "x=s.Categories;y=s.Counts;",
         {"x": E_cellstr(["a", "b"]), "y": E_num([1, 2])},
         False, "D3"),
        ("summary", "s=summary([3;1;2]);x=s.Min;y=s.Median;z=s.Max;",
         {"x": E_num([[1]]), "y": E_num([[2]]), "z": E_num([[3]])},
         False, "D3"),
        # D4 joins
        ("join", "A=table([1;2],[10;20],'VariableNames',{'K','X'});"
                 "B=table([2;3],[30;40],'VariableNames',{'K','Y'});"
                 "x=outerjoin(A,B,'Type','left','MergeKeys',true);",
         {"x": fix_height(E_table(
             ["K", "X", "Y"],
             [E_num([1, 2]), E_num([10, 20]),
              E_num([float("nan"), 30])]), 2)}, False, "D4"),
        ("join", "A=table([1;2],[10;20],'VariableNames',{'K','X'});"
                 "B=table([2;3],[30;40],'VariableNames',{'J','Y'});"
                 "x=innerjoin(A,B,'LeftKeys','K','RightKeys','J');",
         {"x": fix_height(E_table(
             ["K", "X", "Y"],
             [E_num([2]), E_num([20]), E_num([30])]), 1)},
         False, "D4"),
        ("join", "A=table([1;2],[10;20],'VariableNames',{'K','X'});"
                 "B=table([2;3],[30;40],'VariableNames',{'K','Y'});"
                 "[x,il,ir]=innerjoin(A,B);",
         {"x": fix_height(E_table(
             ["K", "X", "Y"],
             [E_num([2]), E_num([20]), E_num([30])]), 1),
          "il": E_num([2]), "ir": E_num([1])}, False, "D4"),
        ("join", "A=table([1;2],[10;20],'VariableNames',{'K','X'});"
                 "B=table([1;2],[30;40],'VariableNames',{'K','X'});"
                 "x=innerjoin(A,B,'Keys','K');",
         {"x": fix_height(E_table(
             ["K", "X_Tleft", "X_Tright"],
             [E_num([1, 2]), E_num([10, 20]),
              E_num([30, 40])]), 2)}, False, "D4"),
        # D5 group family gaps
        ("group", "T=table([1;1;2],[10;20;30],'VariableNames',"
                  "{'G','X'});x=grouptransform(T,'G','mean','X');",
         {"x": fix_height(E_table(
             ["G", "X"], [E_num([1, 1, 2]),
                          E_num([15, 15, 30])]), 3)}, False, "D5"),
        ("group", "c=categorical({'b';'a';'b'});x=findgroups(c);",
         {"x": E_num([2, 1, 2])}, False, "D5"),
        # D6 categorical construction
        ("categorical", "c=categorical([10;20;10],[10 20 30]);"
                        "x=categories(c);y=countcats(c);",
         {"x": E_cellstr(["10", "20", "30"]),
          "y": E_num([2, 1, 0])}, False, "D6"),
        ("categorical", "c=categorical([1;2;3],[1 2 3],"
                        "{'a','a','b'});x=categories(c);y=string(c);",
         {"x": E_cellstr(["a", "b"]),
          "y": E_string(["a", "a", "b"])}, False, "D6"),
        ("categorical", "c=categorical(datetime(2023,1,[2;1;2]));"
                        "x=countcats(c);y=categories(c);",
         {"x": E_num([1, 2]),
          "y": E_cellstr(["01-Jan-2023", "02-Jan-2023"])},
         False, "D6"),
        ("categorical", "c=categorical({' b ';'a'});x=categories(c);",
         {"x": E_cellstr(["a", "b"])}, False, "D6"),
        ("categorical", "c=categorical({'b';'a'},'Protected',true);"
                        "x=isprotected(c);",
         {"x": E_bool([[True]])}, False, "D6"),
        # D7 categorical ops
        ("catops", "c=categorical({'b','a';'a','b'});x=countcats(c);"
                   "y=countcats(c,2);",
         {"x": E_num([[1, 1], [1, 1]]),
          "y": E_num([[1, 1], [1, 1]])}, False, "D7"),
        ("catops", "c=categorical({'b';'a';'c'});"
                   "d=reordercats(c,[3 1 2]);x=categories(d);",
         {"x": E_cellstr(["c", "a", "b"])}, False, "D7"),
        ("catops", "c=categorical({'b';'a'});d=reordercats(c);"
                   "x=categories(d);",
         {"x": E_cellstr(["a", "b"])}, False, "D7"),
        ("catmodify", "c=categorical({'b';'a'});"
                      "d=renamecats(c,{'z','y'});x=categories(d);"
                      "y=string(d);",
         {"x": E_cellstr(["z", "y"]),
          "y": E_string(["y", "z"])}, False, "D7"),
        ("catmodify", "c=categorical({'b';'a';'c'});"
                      "d=addcats(c,'z','Before','b');"
                      "x=categories(d);",
         {"x": E_cellstr(["a", "z", "b", "c"])}, False, "D7"),
        ("catmodify", "c=categorical({'b';'a'},'Ordinal',true);"
                      "d=addcats(c,'z');",
         None, True, "D7"),
        ("catmodify", "c=categorical({'b';'a';'c'},'Ordinal',true);"
                      "d=mergecats(c,{'a','c'},'ac');",
         None, True, "D7"),
        # D8/D9 type fidelity + concat
        ("concat", "T=table([1;2],[3;4],'VariableNames',{'A','B'});"
                   "U=table([5;6],'VariableNames',{'A'});V=[T U];",
         None, True, "D9"),
        # var manipulation (expected clean)
        ("varmanip", "T=table([1;2],[3;4],'VariableNames',"
                     "{'A','B'});x=addvars(T,[5;6],"
                     "'NewVariableNames','C','Before','A');",
         {"x": fix_height(E_table(
             ["C", "A", "B"],
             [E_num([5, 6]), E_num([1, 2]), E_num([3, 4])]), 2)},
         False, None),
        ("varmanip", "T=table([1;2],[3;4],'VariableNames',"
                     "{'A','B'});x=removevars(T,'A');"
                     "y=renamevars(T,'A','X');z=movevars(T,'B',"
                     "'Before','A');",
         {"x": fix_height(E_table(["B"], [E_num([3, 4])]), 2),
          "y": fix_height(E_table(["X", "B"],
                                  [E_num([1, 2]),
                                   E_num([3, 4])]), 2),
          "z": fix_height(E_table(["B", "A"],
                                  [E_num([3, 4]),
                                   E_num([1, 2])]), 2)},
         False, None),
        ("varmanip", "T=table({'b';'a'},[1;2],'VariableNames',"
                     "{'C','X'});x=convertvars(T,'C','categorical');",
         {"x": fix_height(E_table(
             ["C", "X"], [E_cat(["b", "a"], ["a", "b"]),
                          E_num([1, 2])]), 2)}, False, None),
        ("setops", "A=table([1;2],[10;20],'VariableNames',{'A','B'});"
                   "B=table([2;3],[20;30],'VariableNames',{'A','B'});"
                   "x=intersect(A,B);y=setdiff(A,B);z=union(A,B);"
                   "w=ismember(A,B);",
         {"x": fix_height(E_table(["A", "B"],
                                  [E_num([2]), E_num([20])]), 1),
          "y": fix_height(E_table(["A", "B"],
                                  [E_num([1]), E_num([10])]), 1),
          "z": fix_height(E_table(["A", "B"],
                                  [E_num([1, 2, 3]),
                                   E_num([10, 20, 30])]), 3),
          "w": E_bool([False, True])}, False, None),
        ("groupsummary",
         "T=table([1;1;2],[10;20;30],'VariableNames',{'G','X'});"
         "x=groupsummary(T,'G',{'mean','sum'},'X');"
         "y=groupsummary(T,'G');",
         {"x": fix_height(E_table(
             ["G", "GroupCount", "mean_X", "sum_X"],
             [E_num([1, 2]), E_num([2, 1]), E_num([15, 30]),
              E_num([30, 30])]), 2),
          "y": fix_height(E_table(
             ["G", "GroupCount"],
             [E_num([1, 2]), E_num([2, 1])]), 2)}, False, None),
        ("groupsummary",
         "T=table(categorical({'a';'a';'b'},{'a','b','c'}),"
         "[10;20;30],'VariableNames',{'G','X'});"
         "x=groupsummary(T,'G','mean','X','IncludeEmptyGroups',true);"
         "y=groupsummary(T,'G','mean','X');",
         {"x": fix_height(E_table(
             ["G", "GroupCount", "mean_X"],
             [E_cat(["a", "b", "c"], ["a", "b", "c"]),
              E_num([2, 1, 0]), E_num([15, 30, float("nan")])]), 3),
          "y": fix_height(E_table(
             ["G", "GroupCount", "mean_X"],
             [E_cat(["a", "b"], ["a", "b", "c"]),
              E_num([2, 1]), E_num([15, 30])]), 2)}, False, None),
        ("categorical",
         "c=categorical([1;2;NaN]);x=categories(c);"
         "y=isundefined(c);z=countcats(c);",
         {"x": E_cellstr(["1", "2"]),
          "y": E_bool([False, False, True]),
          "z": E_num([1, 1])}, False, None),
        ("categorical",
         "c=categorical({'b';'a'},{'a','b','c'});x=countcats(c);"
         "y=removecats(c);z=categories(y);",
         {"x": E_num([1, 1, 0]), "y": E_cat(["b", "a"], ["a", "b"]),
          "z": E_cellstr(["a", "b"])}, False, None),
    ]
    for section, src, expect, invalid, tag in D:
        case(section, src, expect, invalid, tag)

    # ---------- structurally invalid inputs ----------
    INV = [
        "x=table([1;2],[3;4;5]);",
        "x=table([1;2],'VariableNames',{'A','B'});",
        "x=table([1;2],[3;4],'RowNames',{'r1'});",
        "x=table([1;2],[3;4],'RowNames',{'r','r'});",
        "x=array2table([1 2;3 4],'VariableNames',{'A'});",
        ("x=array2table([1 2;3 4],'VariableNames',{'A','A'});",
         "D1"),
        "x=cell2table([1 2;3 4]);",
        "x=cell2table({1,2;3,4},'VariableNames',{'A'});",
        "x=cell2table({1,2;3,4},'VariableNames',{'A','A'});",
        "x=table2cell([1 2;3 4]);",
        "x=table2array(table([1;2],{'a';'b'}));",
        "x=struct2table([1 2;3 4]);",
        "T=table([1;2]);x=head(T,-1);",
        ("T=table([1;2]);x=tail(T,1.5);", "D2"),
        "T=table([1;2],[3;4],'VariableNames',{'A','B'});"
        "x=sortrows(T,'Z');",
        "T=table([1;2],[3;4],'VariableNames',{'A','B'});"
        "x=sortrows(T,'A','sideways');",
        "A=table([1;2],'VariableNames',{'K'});"
        "B=table([1;2],'VariableNames',{'J'});x=join(A,B);",
        "A=table([1;2],[10;20],'VariableNames',{'K','X'});"
        "B=table([1;1],[30;40],'VariableNames',{'K','Y'});"
        "x=join(A,B);",
        "A=table([1;2],[10;20],'VariableNames',{'K','X'});"
        "B=table([2;3],[30;40],'VariableNames',{'K','Y'});"
        "x=join(A,B);",
        "A=table([1;2],'VariableNames',{'K'});"
        "B=table([1;2],'VariableNames',{'K'});"
        "x=innerjoin(A,B,'Keys','Z');",
        "T=table([1;1;2],[10;20;30],'VariableNames',{'G','X'});"
        "x=groupsummary(T,'G','bogus','X');",
        "T=table([1;1;2],[10;20;30],'VariableNames',{'G','X'});"
        "x=groupsummary(T,'Z','mean','X');",
        "T=table([1;1;2],[10;20;30],'VariableNames',{'G','X'});"
        "x=groupcounts(T,'Z');",
        "c=categorical([1;2],[1 2 3],{'a','b'});",
        ("c=categorical({'a';'b'});d=renamecats(c,'z','y');",
         "D7"),
        "c=categorical({'a';'b'});d=reordercats(c,{'a','a'});",
        "c=categorical({'a';'b'});d=reordercats(c,{'a'});",
        "c=categorical({'a';'b';'c'});d=mergecats(c,{'a','z'},'az');",
        "c=categorical({'a';'b'});d=setcats(c,{'a','a'});",
        ("c=categorical({'a';'b'});d=removecats(c,'z');", "D7"),
        "x=countcats([1;2]);",
        "x=categories([1;2]);",
        "T=table([1;2],[3;4],'VariableNames',{'A','B'});"
        "x=varfun(@mean,T,'InputVariables','Z');",
        "c=categorical({'a';'b'});x=(c<'b');",
        "x=height();",
        "x=iscategory([1;2],'a');",
        "x=isprotected([1;2]);",
    ]
    for item in INV:
        if isinstance(item, tuple):
            case("invalid", item[0], invalid=True, tag=item[1])
        else:
            case("invalid", item, invalid=True)


def tokens_equal(exp, act):
    if len(exp) != len(act):
        return False
    for e, a in zip(exp, act):
        if e[0] == "num" and a[0] == "num":
            if e[1] == "nan" or a[1] == "nan":
                if e[1] != a[1]:
                    return False
            elif abs(e[1] - a[1]) > 1e-7 * max(1, abs(e[1])):
                return False
        elif e != a:
            return False
    return True


def main():
    for seed in SEEDS:
        gen(seed)
    total = mism = 0
    by_section = defaultdict(lambda: [0, 0])
    by_tag = defaultdict(lambda: [0, 0])
    bad = []
    for c in CASES:
        if c["invalid"]:
            n = 1
            total += n
            by_section[c["section"]][0] += n
            if c["tag"]:
                by_tag[c["tag"]][0] += n
            try:
                mr.run_source(c["src"])
                ok = False
                why = "no error"
            except mr.EvalError:
                ok = True
                why = ""
            except Exception as ex:  # raw leak
                ok = False
                why = f"raw {type(ex).__name__}: {ex}"
            if not ok:
                mism += n
                by_section[c["section"]][1] += n
                if c["tag"]:
                    by_tag[c["tag"]][1] += n
                bad.append((c, why))
            continue
        n = sum(len(v) for v in c["expect"].values())
        total += n
        by_section[c["section"]][0] += n
        if c["tag"]:
            by_tag[c["tag"]][0] += n
        try:
            env = mr.run_source(c["src"]).env
            ok = all(tokens_equal(exp, canon(env[var]))
                     for var, exp in c["expect"].items())
            why = "" if ok else "value/shape mismatch"
            if not ok:
                for var, exp in c["expect"].items():
                    act = canon(env[var])
                    if not tokens_equal(exp, act):
                        why += f" [{var}] exp={exp[:14]} act={act[:14]}"
        except Exception as ex:
            ok = False
            why = f"{type(ex).__name__}: {ex}"
        if not ok:
            mism += n
            by_section[c["section"]][1] += n
            if c["tag"]:
                by_tag[c["tag"]][1] += n
            bad.append((c, why))
    print(f"elements={total} mismatches={mism} cases={len(CASES)}")
    for s in sorted(by_section):
        t, m = by_section[s]
        print(f"  {s}: {m}/{t}")
    for t in sorted(by_tag):
        tot, m = by_tag[t]
        print(f"  tag {t}: {m}/{tot}")
    untagged = [b for b in bad if not b[0]["tag"]]
    print(f"untagged bad cases: {len(untagged)}")
    for c, why in bad:
        print(("TAGGED " + str(c["tag"]) if c["tag"] else "UNTAGGED"),
              c["section"], c["src"][:130], "||", why[:300])
    return 0


if __name__ == "__main__":
    sys.exit(main())
