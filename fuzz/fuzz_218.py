#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 218 (Lane 2): string family differential fuzz --
contains/startsWith/endsWith/count/erase/replace/split/join/
strip/pad/reverse/lower/upper/strtrim/deblank/strlength/
strcmp/strcmpi/strncmp/strncmpi/strcat/strfind/strrep/strtok/
strsplit/strjoin/extractBefore/extractAfter/extractBetween/
insertBefore/insertAfter, plus the absent names compose/
strjust/matches/extract/replaceBetween (ext-fixable, see
ext_fuzz218.py).

Reference: the documented MathWorks contract, implemented
independently in this harness (pages read 2026-12-24):
count matches patterns in order left to right and a text
segment is matched only once; erase/replace/strip/split/join
keep the input kind (char->char, cellstr->cellstr,
string->string; split of char/cellstr gives a cell array);
split orients pieces along the first trailing singleton
dimension (scalar -> column, column vector -> pieces across
columns, padded with missing) or along dim when given, and
[x,match] returns the delimiters; join concatenates along
the last non-singleton dimension or dim, delimiter may be an
array with N-1 elements along the join dimension, missing
elements make the joined result missing; pad(str) pads to
the longest element, pad also takes side and/or a pad
character in any documented position; extractBefore/After
take a pattern or a numeric position (scalar or same size
as str), extractBetween takes patterns (boundaries excluded
by default) or positions (included by default) and the
'Boundaries' name-value; insertBefore/After take a pattern
or a position; compose(formatSpec,A,...) formats each row,
extra operators stay literal, extra columns recycle the
format into extra columns, char formatSpec gives cellstr;
strjust moves existing whitespace (right default, left,
center); matches is whole-string equality with any pattern;
extract returns every (non-overlapping) occurrence as a
column; replaceBetween replaces between patterns/positions
with the same Boundaries rules.  Missing text: contains/
startsWith/endsWith/matches false, count/strlength NaN,
erase/replace/strip/pad/reverse/lower/upper/strtrim/
deblank/extract*/insert* propagate missing, strcmp false.

Excluded as unverified: unmatched extractBefore/After/
Between result ('' vs missing), replace 'IgnoreCase',
strcat trailing-space trimming for string input, extract
with no match, strjust center with an odd whitespace total,
row-vector split default orientation (3-D result), pattern
objects, char matrices, option case/whitespace variants.
"""
import random
import sys
from collections import Counter

import numpy as np

import mr

MISM = []
CLASS_N = Counter()
WORDS = ["hello", "world", "aaa", "abab", "a,b,c", "x y z",
         "Hello", "HELLO", "aaab", "abcabc", "", "a", "ba",
         "one-two", "  pad  ", "aXbXc", "key=value", "zzz"]
PATS = ["a", "aa", "l", "lo", "x", ",", " ", "ab", "z", "",
        "ell", "A", "-", "="]


def run(src):
    return mr.run_source(src).env


def check(cls, src, validate):
    CLASS_N[cls] += 1
    try:
        env = run(src)
    except mr.EvalError as e:
        MISM.append((cls, src, f"EvalError: {e}"))
        return
    except Exception as e:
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


def kind_data(v):
    if isinstance(v, str):
        return "char", [[v]]
    if isinstance(v, mr.StringArray):
        return "string", [list(r) for r in v.data]
    if isinstance(v, mr.CellArray):
        return "cell", [[c.data if hasattr(c, "data") else c
                         for c in r] for r in v.data]
    return type(v).__name__, v


def expect_text(kind, grid, var="x"):
    def val(env):
        k, g = kind_data(env[var])
        if k != kind:
            return f"kind {k} != {kind}, data {g!r}"
        if g != grid:
            return f"data {g!r} != {grid!r}"
        return None
    return val


def expect_num(grid, var="x"):
    def val(env):
        v = env[var]
        if type(v) is not np.ndarray:
            return f"not numeric: {v!r}"
        got = v.tolist()
        if len(got) != len(grid) or any(
                len(a) != len(b) for a, b in zip(got, grid)):
            return f"shape {v.shape} data {got!r} != {grid!r}"
        for ra, rb in zip(got, grid):
            for a, b in zip(ra, rb):
                if isinstance(b, float) and np.isnan(b):
                    if not (isinstance(a, float)
                            and np.isnan(a)):
                        return f"data {got!r} != {grid!r}"
                elif a != b:
                    return f"data {got!r} != {grid!r}"
        return None
    return val


def q(s):
    return '"' + s.replace('"', '""') + '"'


def qc(s):
    return "'" + s.replace("'", "''") + "'"


def sarr(items, col=True):
    sep = ";" if col else ","
    return "[" + sep.join(
        "missing" if t is None else q(t) for t in items) + "]"


def carr(items, col=True):
    sep = ";" if col else ","
    return "{" + sep.join(qc(t) for t in items) + "}"


def scan_count(text, pats, ic=False):
    hay = text.lower() if ic else text
    needles = [p.lower() if ic else p for p in pats]
    n, i = 0, 0
    while i < len(hay):
        for p in needles:
            if p and hay.startswith(p, i):
                n += 1
                i += len(p)
                break
        else:
            i += 1
    return float(n)


def fuzz(seed):
    rng = random.Random(seed)
    W = lambda: rng.choice(WORDS)          # noqa: E731
    P = lambda: rng.choice(PATS)           # noqa: E731

    # 1. contains/startsWith/endsWith (240)
    for _ in range(240):
        texts = [W() for _ in range(rng.choice([1, 2, 3]))]
        if rng.random() < 0.15:
            texts[rng.randrange(len(texts))] = None
        pats = [P() for _ in range(rng.choice([1, 1, 2]))]
        fn = rng.choice(["contains", "startsWith", "endsWith"])
        ic = rng.random() < 0.3
        src = (f"x={fn}({sarr(texts)},{sarr(pats, col=False)}"
               + (",'IgnoreCase',true" if ic else "") + ");")
        def ref(t):
            if t is None:
                return False
            hay = t.lower() if ic else t
            nd = [p.lower() if ic else p for p in pats]
            return any(p in hay if fn == "contains" else
                       hay.startswith(p) if fn == "startsWith"
                       else hay.endswith(p) for p in nd)
        check("contains_family", src,
              expect_num([[ref(t)] for t in texts]))

    # 2. count, incl. multi-pattern scan semantics (200)
    for _ in range(200):
        t = W()
        pats = [P() for _ in range(rng.choice([1, 2, 2, 3]))]
        ic = rng.random() < 0.25
        miss = rng.random() < 0.1
        src = (f"x=count({'missing' if miss else q(t)},"
               f"{sarr(pats, col=False)}"
               + (",'IgnoreCase',true" if ic else "") + ");")
        exp = float("nan") if miss else scan_count(t, pats, ic)
        check("count", src, expect_num([[exp]]))

    # 3. erase/replace on string input (200)
    for _ in range(200):
        texts = [W() for _ in range(rng.choice([1, 2]))]
        if rng.random() < 0.1:
            texts[0] = None
        if rng.random() < 0.5:
            pats = [p for p in (P(), P()) if p] or ["a"]
            if len(pats) == 2 and (pats[0] in pats[1]
                                   or pats[1] in pats[0]):
                pats = pats[:1]
            ic = rng.random() < 0.25
            src = (f"x=erase({sarr(texts)},"
                   f"{sarr(pats, col=False)}"
                   + (",'IgnoreCase',true" if ic else "") + ");")
            def ref(t, pats=pats, ic=ic):
                if t is None:
                    return None
                # sequential single-pattern deletion; the
                # multi-pattern overlap order is only judged
                # through count (documented), so pats here
                # are applied one after another only when
                # they cannot overlap each other in t --
                # enforced by construction below.
                for p in pats:
                    if ic:
                        out, i = [], 0
                        while i < len(t):
                            if t[i:i+len(p)].lower() == p.lower():
                                i += len(p)
                            else:
                                out.append(t[i]); i += 1
                        t = "".join(out)
                    else:
                        t = t.replace(p, "")
                return t
            check("erase", src, expect_text(
                "string", [[ref(t)] for t in texts]))
        else:
            old, new = P() or "a", rng.choice(["X", "", "yy"])
            src = (f"x=replace({sarr(texts)},{q(old)},{q(new)});")
            check("replace", src, expect_text(
                "string",
                [[None if t is None else t.replace(old, new)]
                 for t in texts]))

    # 4. kind preservation char/cellstr (200)
    for _ in range(200):
        t, p = W(), P() or "a"
        which = rng.randrange(5)
        if which == 0:
            src = f"x=erase({qc(t)},{qc(p)});"
            exp = ("char", [[t.replace(p, "")]])
        elif which == 1:
            src = f"x=replace({carr([t, t])},{qc(p)},'X');"
            exp = ("cell", [[t.replace(p, "X")],
                            [t.replace(p, "X")]])
        elif which == 2:
            src = f"x=strip({qc('  ' + t + '  ')});"
            exp = ("char", [[t.strip()]])
        elif which == 3:
            src = f"x=split({qc(t + ',' + t)},',');"
            pieces = (t + "," + t).split(",")
            exp = ("cell", [[x] for x in pieces])
        else:
            src = f"x=join({carr([t, 'z'], col=False)},'-');"
            exp = ("cell", [[t + "-z"]])
        check("kind_preserve", src, expect_text(*exp))

    # 5. split scalar/column/dim/match/whitespace (220)
    for _ in range(220):
        mode = rng.randrange(5)
        if mode == 0:
            t = rng.choice(["a,b,c", "a,,b", ",a,", "x", ""])
            src = f"x=split({q(t)},',');"
            exp = [[x] for x in t.split(",")]
            check("split_scalar", src, expect_text("string", exp))
        elif mode == 1:
            rows = [rng.choice(["a,b", "c", "d,e,f", "g,h"])
                    for _ in range(2)]
            src = f"x=split({sarr(rows)},',');"
            pieces = [r.split(",") for r in rows]
            n = max(len(p) for p in pieces)
            exp = [[p[j] if j < len(p) else None
                    for j in range(n)] for p in pieces]
            check("split_column", src, expect_text("string", exp))
        elif mode == 2:
            rows = [rng.choice(["a,b", "c,d", "e,f"])
                    for _ in range(2)]
            dim = rng.choice([1, 2])
            src = f"x=split({sarr(rows)},',',{dim});"
            pieces = [r.split(",") for r in rows]
            if dim == 2:
                exp = pieces
            else:
                exp = [[pieces[0][j], pieces[1][j]]
                       for j in range(2)]
            check("split_dim", src, expect_text("string", exp))
        elif mode == 3:
            t = rng.choice(["a,b,c", "a;b", "x,y,z,w"])
            d = "," if "," in t else ";"
            src = f"[x,m]=split({q(t)},{q(d)});"
            pieces = t.split(d)
            def val(env, pieces=pieces, d=d):
                k, g = kind_data(env["x"])
                if k != "string" or g != [[p] for p in pieces]:
                    return f"x {k} {g!r}"
                k, g = kind_data(env["m"])
                if k != "string" or g != [[d]] * (len(pieces) - 1):
                    return f"m {k} {g!r} != {len(pieces)-1} x {d!r}"
                return None
            check("split_match", src, val)
        else:
            t = rng.choice(["a  b   c", "  a b  ", "one two"])
            src = f"x=split({q(t)});"
            exp = [[x] for x in t.split()]
            check("split_whitespace", src,
                  expect_text("string", exp))

    # 6. join default dim / dim / delimiter array (200)
    for _ in range(200):
        mode = rng.randrange(4)
        a, b, c, d = (rng.choice(["a", "bb", "ccc", None])
                      for _ in range(4))
        if mode == 0:      # matrix: default joins along dim 2
            src = (f"x=join([{sarr([a, b], col=False)[1:-1]};"
                   f"{sarr([c, d], col=False)[1:-1]}],'-');")
            exp = [[None if None in (a, b) else a + "-" + b],
                   [None if None in (c, d) else c + "-" + d]]
            check("join_matrix", src, expect_text("string", exp))
        elif mode == 1:    # explicit dim
            dim = rng.choice([1, 2])
            src = (f"x=join([{sarr([a, b], col=False)[1:-1]};"
                   f"{sarr([c, d], col=False)[1:-1]}],'-',{dim});")
            if dim == 2:
                exp = [[None if None in (a, b) else a + "-" + b],
                       [None if None in (c, d) else c + "-" + d]]
            else:
                exp = [[None if None in (a, c) else a + "-" + c,
                        None if None in (b, d) else b + "-" + d]]
            check("join_dim", src, expect_text("string", exp))
        elif mode == 2:    # delimiter array, N-1 along join dim
            items = [rng.choice(["a", "b", "c"])
                     for _ in range(3)]
            dels = [rng.choice(["-", "_", "+"])
                    for _ in range(2)]
            src = (f"x=join({sarr(items, col=False)},"
                   f"{sarr(dels, col=False)});")
            exp = [[items[0] + dels[0] + items[1]
                    + dels[1] + items[2]]]
            check("join_delim_array", src,
                  expect_text("string", exp))
        else:              # join(str, dim) form
            src = f"x=join({sarr([a, b])},1);"
            exp = [[None if None in (a, b) else a + " " + b]]
            check("join_dim_only", src, expect_text("string", exp))

    # 7. strip/pad/reverse/case/strtrim/deblank (220)
    for _ in range(220):
        mode = rng.randrange(6)
        t = rng.choice(["hi", "a", "hello", "x y", ""])
        if mode == 0:
            side = rng.choice(["left", "right", "both"])
            ch = rng.choice(["x", "ab", " "])
            s = ch + t + ch
            src = f"x=strip({q(s)},{q(side)},{q(ch)});"
            exp = (s.lstrip(ch) if side == "left" else
                   s.rstrip(ch) if side == "right"
                   else s.strip(ch))
            check("strip", src, expect_text("string", [[exp]]))
        elif mode == 1:    # pad forms
            form = rng.randrange(5)
            items = [t, t + "zz"]
            if form == 0:
                src = f"x=pad({sarr(items)});"
                exp = [[t + "  "], [t + "zz"]]
            elif form == 1:
                src = f"x=pad({sarr(items)},'left');"
                exp = [["  " + t], [t + "zz"]]
            elif form == 2:
                src = f"x=pad({q(t)},6,'0');"
                exp = [[t + "0" * max(0, 6 - len(t))]]
            elif form == 3:
                src = f"x=pad({q(t)},6,'left','0');"
                exp = [["0" * max(0, 6 - len(t)) + t]]
            else:
                src = f"x=pad({sarr([t, None])},5);"
                exp = [[t + " " * max(0, 5 - len(t))], [None]]
            check("pad_forms", src, expect_text("string", exp))
        elif mode == 2:
            src = f"x=reverse({sarr([t, None])});"
            check("reverse_missing", src, expect_text(
                "string", [[t[::-1]], [None]]))
        elif mode == 3:
            fn = rng.choice(["lower", "upper"])
            s = rng.choice(["AbC", "xYz", "Hello"])
            src = f"x={fn}({sarr([s, None])});"
            exp = s.lower() if fn == "lower" else s.upper()
            check("case", src,
                  expect_text("string", [[exp], [None]]))
        elif mode == 4:
            src = f"x=strtrim({q('  ' + t + '  ')});"
            check("strtrim", src,
                  expect_text("string", [[t.strip()]]))
        else:
            src = f"x=deblank({sarr([t + '  ', None])});"
            check("deblank", src, expect_text(
                "string", [[t.rstrip()], [None]]))

    # 8. strcmp/strncmp/strcat/strlength (160)
    for _ in range(160):
        mode = rng.randrange(4)
        a, b = W(), W()
        if mode == 0:
            fn = rng.choice(["strcmp", "strcmpi"])
            src = f"x={fn}({q(a)},{q(b)});"
            exp = a == b if fn == "strcmp" \
                else a.lower() == b.lower()
            check("strcmp", src, expect_num([[exp]]))
        elif mode == 1:
            fn = rng.choice(["strncmp", "strncmpi"])
            n = rng.randrange(0, 6)
            src = f"x={fn}({q(a)},{q(b)},{n});"
            x, y = a[:n], b[:n]
            exp = x == y if fn == "strncmp" \
                else x.lower() == y.lower()
            check("strncmp", src, expect_num([[exp]]))
        elif mode == 2:
            items = [a + " ", b]
            src = f"x=strcat({carr(items, col=False)}"
            src = (f"x=strcat({qc(a + ' ')},{qc(b + ' ')});")
            check("strcat_char", src, expect_text(
                "char", [[a.rstrip(" ") + b.rstrip(" ")]]))
            CLASS_N["strcat_char"] += 0
        else:
            texts = [a, None, b]
            src = f"x=strlength({sarr(texts)});"
            check("strlength", src, expect_num(
                [[float(len(a))], [float("nan")],
                 [float(len(b))]]))

    # 9. classic strfind/strrep/strtok/strsplit/strjoin (160)
    for _ in range(160):
        mode = rng.randrange(5)
        t, p = W(), P() or "a"
        if mode == 0:
            src = f"x=strfind({qc(t)},{qc(p)});"
            hits, i = [], 0
            while True:
                j = t.find(p, i)
                if j < 0:
                    break
                hits.append(float(j + 1)); i = j + 1
            check("strfind", src,
                  expect_num([hits] if hits else [[]]))
        elif mode == 1:
            src = f"x=strrep({qc(t)},{qc(p)},'X');"
            check("strrep", src,
                  expect_text("char", [[t.replace(p, "X")]]))
        elif mode == 2:
            s = rng.choice(["  hi there", "a,b,c", ",,x y",
                            "one", ""])
            d = rng.choice([None, ",", " "])
            src = (f"[x,r]=strtok({q(s)}"
                   + (f",{q(d)}" if d else "") + ");")
            delims = d or " \t\n\r\v\f"
            i = 0
            while i < len(s) and s[i] in delims:
                i += 1
            j = i
            while j < len(s) and s[j] not in delims:
                j += 1
            tok, rem = s[i:j], (s[j:] if j > i else "")
            def val(env, tok=tok, rem=rem):
                k, g = kind_data(env["x"])
                if g != [[tok]]:
                    return f"token {g!r} != {tok!r}"
                k, g = kind_data(env["r"])
                if g != [[rem]]:
                    return f"remain {g!r} != {rem!r}"
                return None
            check("strtok", src, val)
        elif mode == 3:
            s = rng.choice(["a,,b", "a,b,c", ",a,", "x"])
            collapse = rng.random() < 0.5
            src = (f"x=strsplit({qc(s)},','"
                   + ("" if collapse else
                      ",'CollapseDelimiters',false") + ");")
            pieces = s.split(",")
            if collapse:
                pieces = [x for x in pieces if x != ""] or [""]
                # leading/trailing delimiter under collapse:
                # MATLAB drops the empty pieces entirely
            check("strsplit", src,
                  expect_text("cell", [pieces]))
        else:
            items = [rng.choice(["a", "bb", "c"])
                     for _ in range(3)]
            if rng.random() < 0.5:
                src = f"x=strjoin({carr(items, col=False)},'-');"
                exp = ("char", [["-".join(items)]])
            else:
                dels = ["-", "_"]
                src = (f"x=strjoin({carr(items, col=False)},"
                       f"{carr(dels, col=False)});")
                exp = ("char", [[items[0] + "-" + items[1]
                                  + "_" + items[2]]])
            check("strjoin", src, expect_text(*exp))

    # 10. extract/insert, pattern + position + Boundaries (240)
    for _ in range(240):
        mode = rng.randrange(6)
        t = rng.choice(["hello", "aXbXc", "key=value", "abcdef"])
        if mode == 0:
            pos = rng.randrange(1, len(t) + 2)
            fn = rng.choice(["extractBefore", "extractAfter"])
            src = f"x={fn}({q(t)},{pos});"
            exp = t[:pos - 1] if fn == "extractBefore" \
                else t[pos:]
            check("extract_pos", src,
                  expect_text("string", [[exp]]))
        elif mode == 1:
            a = rng.randrange(1, len(t))
            b = rng.randrange(a, len(t) + 1)
            bounds = rng.choice([None, "inclusive", "exclusive"])
            src = (f"x=extractBetween({q(t)},{a},{b}"
                   + (f",'Boundaries',{q(bounds)}"
                      if bounds else "") + ");")
            exp = t[a:b - 1] if bounds == "exclusive" \
                else t[a - 1:b]
            check("extract_between_pos", src,
                  expect_text("string", [[exp]]))
        elif mode == 2:
            bounds = rng.choice(["inclusive", "exclusive"])
            src = (f"x=extractBetween({q(t)},'a','c',"
                   f"'Boundaries',{q(bounds)});"
                   if "a" in t and "c" in t and
                   t.index("a") < t.index("c") else
                   f"x=extractBetween({q('aXbXc')},'a','c',"
                   f"'Boundaries',{q(bounds)});")
            base = t if ("a" in t and "c" in t
                         and t.index("a") < t.index("c")) \
                else "aXbXc"
            i, j = base.index("a"), base.index("c")
            exp = base[i:j + 1] if bounds == "inclusive" \
                else base[i + 1:j]
            check("extract_between_bounds", src,
                  expect_text("string", [[exp]]))
        elif mode == 3:
            rows = ["hello", "world"]
            pats = ["l", "r"]
            fn = rng.choice(["extractBefore", "extractAfter"])
            src = f"x={fn}({sarr(rows)},{sarr(pats)});"
            exp = [[r[:r.index(p)] if fn == "extractBefore"
                    else r[r.index(p) + len(p):]]
                   for r, p in zip(rows, pats)]
            check("extract_pat_array", src,
                  expect_text("string", exp))
        elif mode == 4:
            pos = rng.randrange(1, len(t) + 1)
            fn = rng.choice(["insertBefore", "insertAfter"])
            src = f"x={fn}({q(t)},{pos},'Z');"
            at = pos - 1 if fn == "insertBefore" else pos
            exp = t[:at] + "Z" + t[at:]
            check("insert_pos", src,
                  expect_text("string", [[exp]]))
        else:
            src = f"x=extractBefore({sarr([t, None])},'l');"
            exp = [[t[:t.index("l")] if "l" in t else ""],
                   [None]]
            if "l" not in t:
                src = f"x=extractBefore({sarr(['hello', None])},'l');"
                exp = [["he"], [None]]
            check("extract_missing", src,
                  expect_text("string", exp))

    # 11. absent names: compose/strjust/matches/extract/
    #     replaceBetween (ext-fixable) (240)
    for _ in range(240):
        mode = rng.randrange(5)
        if mode == 0:
            form = rng.randrange(4)
            vals = [rng.randrange(0, 100) for _ in range(2)]
            if form == 0:
                src = f"x=compose(\"n=%d\",[{vals[0]};{vals[1]}]);"
                exp = ("string", [[f"n={vals[0]}"],
                                   [f"n={vals[1]}"]])
            elif form == 1:
                src = (f"x=compose('%d-%d',"
                       f"[{vals[0]} {vals[1]};{vals[1]} {vals[0]}]);")
                exp = ("cell", [[f"{vals[0]}-{vals[1]}"],
                                [f"{vals[1]}-{vals[0]}"]])
            elif form == 2:
                src = (f"x=compose(\"%s=%d\","
                       f"{sarr(['a', 'bb'])},[{vals[0]};{vals[1]}]);")
                exp = ("string", [[f"a={vals[0]}"],
                                   [f"bb={vals[1]}"]])
            else:
                src = f"x=compose(\"%.1f\",[{vals[0]}.25]);"
                exp = ("string", [[f"{vals[0]}.2"
                                    if False else
                                    format(vals[0] + 0.25, '.1f')]])
            check("compose", src, expect_text(*exp))
        elif mode == 1:
            side = rng.choice([None, "left", "right", "center"])
            s = rng.choice(["hi  ", "  hi", " hi ", "hi"])
            src = (f"x=strjust({q(s)}"
                   + (f",{q(side)}" if side else "") + ");")
            core = s.strip(" ")
            total = len(s) - len(core)
            sd = side or "right"
            if sd == "right":
                exp = " " * total + core
            elif sd == "left":
                exp = core + " " * total
            else:
                exp = (" " * (total // 2) + core
                       + " " * (total - total // 2)) \
                    if total % 2 == 0 else s
                if total % 2 == 1:
                    src = f"x=strjust(' hi ','center');"
                    exp = " hi "
            check("strjust", src, expect_text("string", [[exp]]))
        elif mode == 2:
            t, p = W(), P()
            ic = rng.random() < 0.3
            src = (f"x=matches({q(t)},{sarr([p, 'zzz'], col=False)}"
                   + (",'IgnoreCase',true" if ic else "") + ");")
            exp = (t.lower() in (p.lower(), "zzz")) if ic \
                else (t in (p, "zzz"))
            check("matches", src, expect_num([[exp]]))
        elif mode == 3:
            t = rng.choice(["a1b2c3", "hello", "aaa", "xaxbx"])
            p = rng.choice(["a", "l", "1"])
            src = f"x=extract({q(t)},{q(p)});"
            hits = [[p]] * t.count(p) if p in t else [[""]]
            if p not in t:
                src = 'x=extract("hello","l");'
                hits = [["l"], ["l"]]
            check("extract", src, expect_text("string", hits))
        else:
            bounds = rng.choice([None, "inclusive", "exclusive"])
            src = (f'x=replaceBetween("aXbXc","a","c","Y"'
                   + (f",'Boundaries',{q(bounds)}"
                      if bounds else "") + ");")
            exp = "Y" if bounds == "inclusive" else "aYc"
            check("replace_between", src,
                  expect_text("string", [[exp]]))

    # 12. error contract (60)
    bad = [
        'x=contains("abc","a","IgnoreCase","yes");',
        'x=contains("abc","a","Bogus",true);',
        'x=count(123,"a");',
        'x=pad("hi",-1);',
        'x=pad("hi",2.5);',
        'x=split("a,b",",",0);',
        'x=join(["a","b"],"-",0);',
        'x=extractBefore("abc",0);',
        'x=extractAfter("abc",-1);',
        'x=extractBetween("abc",1,9);',
        'x=strncmp("a","b",-1);',
        'x=pad("hi",5,"middle");',
        'x=strjust("hi","middle");',
        'x=compose("%d","abc");',
        'x=strjoin(["a";"b"],"-");',
    ]
    for i in range(60):
        expect_error("errors", bad[i % len(bad)])


def main():
    seeds = [int(s) for s in sys.argv[1:]] or [218218, 2718, 42]
    for seed in seeds:
        MISM.clear(); CLASS_N.clear()
        fuzz(seed)
        total = sum(CLASS_N.values())
        print(f"seed {seed}: {total} cases, "
              f"{len(MISM)} mismatches")
        by = Counter(c for c, _, _ in MISM)
        for cls in sorted(CLASS_N):
            print(f"  {cls}: {by.get(cls, 0)}/{CLASS_N[cls]}")
        seen = set()
        for cls, src, why in MISM:
            if cls not in seen:
                seen.add(cls)
                print(f"  first {cls}: {src} -> {why}")


if __name__ == "__main__":
    main()
