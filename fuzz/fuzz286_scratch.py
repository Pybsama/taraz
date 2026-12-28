#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 286 Lane 2: TEXT/STRING family differential fuzz.

References: Python str/re semantics adapted to the documented
MathWorks contract (contains/startsWith/endsWith/matches/count
IgnoreCase + pattern arrays; strcat trailing-space trim for
char/cellstr but not string; split keeps empties, strsplit
collapses by default; extractBefore/After/Between return
<missing> for string input when the pattern is absent and
extractBetween returns every match; insertBefore/After act on
every occurrence; join default dim = first non-singleton;
compose returns a string array; num2str(A,precision) is
significant digits; str2double parses complex; sprintf %u/%x
convert negative to uint32, %#o is leading 0, %s/%d accept
numeric/char codes; regexprep $& $` $' tokens; append is the
string append).  Uncertain contract points are NOT counted
(see fuzz286-fa.md): num2str default non-integer precision,
sprintf %d of non-integers and incomplete recycling, empty
pattern count, splitlines trailing newline, upper/lower of
non-ASCII, ${n} in regexprep, empty-result shapes, prepend
(not a documented name we can confirm).
Counts are per compared element (one string/number/logical
element); a wrong kind or shape counts every element of the
reference output as mismatched.  Empty reference outputs count
as one element.
"""
import math
import random
import re

import numpy as np

import mr

SEEDS = [286286, 2718, 42]
counts = {}
fails = []


def norm(v):
    if isinstance(v, str):
        return ("char", [[v]])
    t = type(v).__name__
    if t == "StringArray":
        return ("string", [list(r) for r in v.data])
    if t == "CellArray":
        return ("cell", [[norm(c) if not isinstance(c, str) else c
                           for c in r] for r in v.data])
    a = np.asarray(v)
    if a.dtype == object:
        return ("object", [[repr(a)]])
    return ("num", a.tolist() if a.ndim == 2 else
            [a.tolist()] if a.ndim == 1 else [[a.tolist()]])


def elems(rows):
    return max(1, sum(len(r) for r in rows))


def bump(section, n, bad, detail=""):
    c = counts.setdefault(section, [0, 0])
    c[0] += n
    c[1] += bad
    if bad and detail and len(fails) < 5000:
        fails.append((section, detail))


def eq_val(g, r):
    if isinstance(r, (int, float, complex)) and not isinstance(r, bool):
        if isinstance(g, bool) or not isinstance(g, (int, float, complex)):
            return False
        if isinstance(r, complex) or isinstance(g, complex):
            return abs(complex(g) - complex(r)) <= 1e-9 * max(1, abs(r))
        if math.isnan(r):
            return isinstance(g, float) and math.isnan(g)
        if math.isinf(r):
            return g == r
        return abs(g - r) <= 1e-9 * max(1, abs(r))
    if isinstance(r, bool):
        return g is r or (isinstance(g, (bool, np.bool_)) and bool(g) == r)
    return g == r


def check(section, src, ref):
    """ref = (kind, rows)."""
    kind, rows = ref
    n = elems(rows)
    try:
        got = norm(mr.run_source(src).env["x"])
    except Exception as e:  # noqa: BLE001
        bump(section, n, n, f"{src[:120]} -> ERR {type(e).__name__}: {e}"[:200])
        return
    gkind, grows = got
    if gkind != kind or [len(r) for r in grows] != [len(r) for r in rows] \
            or len(grows) != len(rows):
        bump(section, n, n,
             f"{src[:110]} kind/shape {gkind}{[len(r) for r in grows]}"
             f" != {kind}{[len(r) for r in rows]} got={str(grows)[:80]}")
        return
    bad = sum(0 if eq_val(g, r) else 1
              for gr, rr in zip(grows, rows) for g, r in zip(gr, rr))
    bump(section, n, bad,
         f"{src[:110]} got={str(grows)[:90]} ref={str(rows)[:90]}" if bad else "")


def check_err(section, src):
    try:
        v = mr.run_source(src).env["x"]
        bump(section, 1, 1, f"{src} -> {norm(v)} expected error")
    except Exception as e:  # noqa: BLE001
        raw = any(s in str(e) for s in
                  ("cannot", "ZeroDivision", "Overflow", "Traceback",
                   "list index", "sprintf: قالب باید"))
        bump(section, 1, 1 if raw else 0,
             f"{src} -> raw leak {e}" if raw else "")


def q(s):
    return "'" + s.replace("'", "''") + "'"


def dq(s):
    return '"' + s.replace('"', '""') + '"'


def cell_lit(items):
    return "{" + ",".join(q(s) for s in items) + "}"


def str_lit(items):
    return "[" + " ".join(dq(s) for s in items) + "]"


WORDS = ["hello", "Hello", "world", "abc", "aab", "xyz", "foo bar",
         "test123", "aaa", "", "a", "AB", "hello world", "x,y,z",
         "  pad  ", "MiXeD", "banana", "oo", "data-2026", "q"]
PATS = ["ell", "a", "aa", "o", "x", "HELLO", "ab", " ", "123", "z",
        "hello", "", "ba", "na"]


def rand_str(rng):
    return rng.choice(WORDS) + rng.choice(["", "!", "s", "  ", "-x"])


def occ(s, p, overlap=True):
    if not p:
        return []
    out, i = [], s.find(p)
    while i >= 0:
        out.append(i)
        i = s.find(p, i + (1 if overlap else len(p)))
    return out


for seed in SEEDS:
    rng = random.Random(seed)

    # --- predicates + count, array elementwise ---
    for it in range(14):
        strs = [rand_str(rng) for _ in range(24)]
        pat = rng.choice(PATS)
        ic = rng.random() < 0.3
        suffix = ",'IgnoreCase',true" if ic else ""
        def fold(s):
            return s.lower() if ic else s
        refs = {
            "contains": [fold(pat) in fold(s) for s in strs],
            "startsWith": [fold(s).startswith(fold(pat)) for s in strs],
            "endsWith": [fold(s).endswith(fold(pat)) for s in strs],
            "matches": [fold(s) == fold(pat) for s in strs],
            "count": [len(occ(fold(s), fold(pat), overlap=False))
                      if pat else 0 for s in strs],
        }
        for fn, ref in refs.items():
            if fn == "count" and not pat:
                continue  # uncertain: count of empty pattern
            if it % 2:
                src = f"x={fn}({str_lit(strs)},{dq(pat)}{suffix});"
            else:
                src = f"x={fn}({cell_lit(strs)},{q(pat)}{suffix});"
            check(fn, src, ("num", [ref]))
        # pattern-array (any) form, scalar char
        s, pats = rand_str(rng), [rng.choice(PATS) for _ in range(3)]
        check("contains-patarray",
              f"x=contains({q(s)},{cell_lit(pats)});",
              ("num", [[any(p in s for p in pats)]]))
        check("matches-patarray",
              f"x=matches({q(s)},{cell_lit(pats)});",
              ("num", [[any(s == p for p in pats)]]))

    # --- strcmp family ---
    for it in range(10):
        a = [rand_str(rng) for _ in range(24)]
        b = [rng.choice(a + WORDS) for _ in range(24)]
        n = rng.randint(0, 6)
        check("strcmp", f"x=strcmp({cell_lit(a)},{cell_lit(b)});",
              ("num", [[x == y for x, y in zip(a, b)]]))
        check("strcmpi", f"x=strcmpi({cell_lit(a)},{cell_lit(b)});",
              ("num", [[x.lower() == y.lower() for x, y in zip(a, b)]]))
        check("strncmp", f"x=strncmp({cell_lit(a)},{cell_lit(b)},{n});",
              ("num", [[x[:n] == y[:n] and (len(x) >= n or len(x) == len(y)
                        or x[:n] != y[:n]) and
                        (x[:n] == y[:n]) and
                        not (len(x) != len(y) and min(len(x), len(y)) < n
                             and x[:min(len(x), len(y))] ==
                             y[:min(len(x), len(y))])
                        for x, y in zip(a, b)]]))
        check("strncmpi", f"x=strncmpi({q(a[0])},{q(b[0])},{n});",
              ("num", [[a[0][:n].lower() == b[0][:n].lower() and
                        not (len(a[0]) != len(b[0])
                             and min(len(a[0]), len(b[0])) < n
                             and a[0].lower() == b[0].lower())]]))

    # --- case / trim / strip / reverse / deblank ---
    for it in range(8):
        strs = [rng.choice(WORDS) for _ in range(24)]
        check("lower", f"x=lower({str_lit(strs)});",
              ("string", [[s.lower() for s in strs]]))
        check("upper", f"x=upper({cell_lit(strs)});",
              ("cell", [[s.upper() for s in strs]]))
        padded = ["  " + s + "\t " for s in strs]
        # tab in char literal is literal tab; MATLAB accepts
        check("strtrim", f"x=strtrim({cell_lit(padded)});",
              ("cell", [[s.strip() for s in padded]]))
        check("reverse", f"x=reverse({str_lit(strs)});",
              ("string", [[s[::-1] for s in strs]]))
        check("deblank", f"x=deblank({cell_lit(padded)});",
              ("cell", [[s.rstrip(" \t") for s in padded]]))
        side = rng.choice(["left", "right", "both"])
        ch = rng.choice(["x", " ", "ab"])
        def strip_ref(s, side=side, ch=ch):
            if side in ("left", "both"):
                s = s.lstrip(ch)
            if side in ("right", "both"):
                s = s.rstrip(ch)
            return s
        wrapped = [ch + s + ch for s in strs[:12]]
        check("strip", f"x=strip({str_lit(wrapped)},{q(side)},{q(ch)});",
              ("string", [[strip_ref(s) for s in wrapped]]))
    # strip with pattern array (documented)
    for _ in range(12):
        s = rng.choice(["ab", "ba", "aab"]) + "hi" + rng.choice(["ab", "ba"])
        check("strip-patarray",
              f"x=strip({q(s)},'both',{{'a','b'}});",
              ("char", [[s.strip("ab")]]))

    # --- strfind / strrep / replace / erase ---
    for _ in range(70):
        s, p = rand_str(rng) + rand_str(rng), rng.choice(PATS[1:])
        idx = [i + 1 for i in occ(s, p)]
        check("strfind", f"x=strfind({q(s)},{q(p)});",
              ("num", [idx] if idx else [[]]))
        new = rng.choice(["X", "", "longer", p])
        rep = s if p == "" else s.replace(p, new)
        check("strrep", f"x=strrep({q(s)},{q(p)},{q(new)});",
              ("char", [[rep]]))
        check("replace", f"x=replace({dq(s)},{dq(p)},{dq(new)});",
              ("string", [[rep]]))
        check("erase", f"x=erase({q(s)},{q(p)});",
              ("char", [[s.replace(p, "")]]))
    for _ in range(20):
        s = rand_str(rng)
        olds, news = ["a", "l"], ["A", "L"]
        ref = s
        for o, nw in zip(olds, news):
            ref = ref.replace(o, nw)
        check("replace-multi",
              f"x=replace({q(s)},{cell_lit(olds)},{cell_lit(news)});",
              ("char", [[ref]]))

    # --- split / strsplit / join / strjoin / strcat / append ---
    for _ in range(50):
        parts = [rng.choice(["a", "bb", "", "ccc", "d"]) for _ in range(4)]
        delim = rng.choice([",", ";", "-", " "])
        s = delim.join(parts)
        if delim == " ":
            ref = [p for p in s.split(" ") if p != ""] or [""]
            # split with explicit space keeps empties in MATLAB
            ref = s.split(" ")
        else:
            ref = s.split(delim)
        check("split", f"x=split({dq(s)},{dq(delim)});",
              ("string", [[p] for p in ref]))
        check("split-dim2", f"x=split({dq(s)},{dq(delim)},2);",
              ("string", [ref]))
        collapsed = [p for p in re.split(re.escape(delim) + "+", s)
                     if p != ""]
        check("strsplit", f"x=strsplit({q(s)},{q(delim)});",
              ("cell", [collapsed if collapsed else [""]]))
        check("strsplit-nocollapse",
              f"x=strsplit({q(s)},{q(delim)},'CollapseDelimiters',false);",
              ("cell", [s.split(delim)]))
        items = [rng.choice(WORDS[3:12]) for _ in range(4)]
        jd = rng.choice(["-", " ", ", "])
        check("join", f"x=join({str_lit(items)},{dq(jd)});",
              ("string", [[jd.join(items)]]))
        check("strjoin", f"x=strjoin({cell_lit(items)},{q(jd)});",
              ("char", [[jd.join(items)]]))
        check("join-col", f"x=join([{';'.join(dq(i) for i in items)}],{dq(jd)});",
              ("string", [[jd.join(items)]]))
    for _ in range(20):  # join matrix default dim = first non-singleton (1)
        m = [[rng.choice(["a", "b", "c"]) for _ in range(3)] for _ in range(2)]
        lit = "[" + ";".join(" ".join(dq(c) for c in r) for r in m) + "]"
        check("join-matrix", f"x=join({lit},\"-\");",
              ("string", [[m[0][j] + "-" + m[1][j] for j in range(3)]]))
        check("join-matrix-dim2", f"x=join({lit},\"-\",2);",
              ("string", [["-".join(r)] for r in m]))
    for _ in range(40):
        a = rng.choice(WORDS) + rng.choice(["", " ", "  "])
        b = rng.choice(WORDS)
        check("strcat-char", f"x=strcat({q(a)},{q(b)});",
              ("char", [[a.rstrip() + b.rstrip()]]))
        check("strcat-string", f"x=strcat({dq(a)},{dq(b)});",
              ("string", [[a + b]]))  # string: trailing spaces kept
        items = [rng.choice(WORDS) + " " for _ in range(3)]
        check("strcat-cell", f"x=strcat({cell_lit(items)},{q(b)});",
              ("cell", [[i.rstrip() + b.rstrip() for i in items]]))
        check("append", f"x=append({dq(a)},{dq(b)});",
              ("string", [[a + b]]))
    for _ in range(15):  # split whitespace, no delim
        words = [rng.choice(["aa", "b", "ccc"]) for _ in range(3)]
        s = "  ".join(words)
        check("split-ws", f"x=split({dq(s)});",
              ("string", [[w] for w in words]))

    # --- extract / insert ---
    for _ in range(60):
        s = rng.choice(["hello world hello", "a[b]c[d]e", "foo-bar-baz",
                        "hello", "xoxoxo"])
        pat = rng.choice(["hello", "o", "-", "[", "z", "bar"])
        i = s.find(pat)
        check("extractBefore-pat", f"x=extractBefore({dq(s)},{dq(pat)});",
              ("string", [[s[:i] if i >= 0 else None]]))
        check("extractAfter-pat", f"x=extractAfter({dq(s)},{dq(pat)});",
              ("string", [[s[i + len(pat):] if i >= 0 else None]]))
        pos = rng.randint(1, len(s) + 1)
        check("extractBefore-pos", f"x=extractBefore({q(s)},{pos});",
              ("char", [[s[:pos - 1]]]))
        check("extractAfter-pos", f"x=extractAfter({q(s)},{pos});",
              ("char", [[s[pos:]]]))
        new = "X"
        check("insertBefore-pat", f"x=insertBefore({q(s)},{q(pat)},{q(new)});",
              ("char", [[s.replace(pat, new + pat) if pat else s]]))
        check("insertAfter-pat", f"x=insertAfter({q(s)},{q(pat)},{q(new)});",
              ("char", [[s.replace(pat, pat + new) if pat else s]]))
        check("insertBefore-pos", f"x=insertBefore({q(s)},{pos},{q(new)});",
              ("char", [[s[:pos - 1] + new + s[pos - 1:]]]))
    for _ in range(40):
        s = rng.choice(["a[b]c[d]e", "[x][yy]", "no brackets", "a(b)c"])
        st, en = rng.choice([("[", "]"), ("(", ")")])
        found = re.findall(re.escape(st) + "(.*?)" + re.escape(en), s)
        ref = [[f] for f in found] if found else [[None]]
        check("extractBetween", f"x=extractBetween({dq(s)},{dq(st)},{dq(en)});",
              ("string", ref))
        incl = re.findall(re.escape(st) + ".*?" + re.escape(en), s)
        refi = [[f] for f in incl] if incl else [[None]]
        check("extractBetween-incl",
              f"x=extractBetween({dq(s)},{dq(st)},{dq(en)},"
              f"'Boundaries','inclusive');", ("string", refi))
        check("eraseBetween", f"x=eraseBetween({q(s)},{q(st)},{q(en)});",
              ("char", [[re.sub(re.escape(st) + ".*?" + re.escape(en),
                                 st + en, s)]]))
        check("replaceBetween",
              f"x=replaceBetween({q(s)},{q(st)},{q(en)},'X');",
              ("char", [[re.sub(re.escape(st) + ".*?" + re.escape(en),
                                 st + "X" + en, s)]]))

    # --- regexp family ---
    templates = [(r"[0-9]+", "abc123def45"), (r"[a-z]+", "123abc456"),
                 (r"l+", "hello"), (r"([a-z])([0-9])", "a1b2c3"),
                 (r"\w+", "hi there you"), (r"^a", "abc"),
                 (r"c$", "abc"), (r"a.c", "axc ayc"),
                 (r"[aeiou]", "hello world"), (r"\d", "a1b2")]
    for _ in range(60):
        pat, s = rng.choice(templates)
        ms = list(re.finditer(pat, s))
        check("regexp-start", f"x=regexp({q(s)},{q(pat)});",
              ("num", [[m.start() + 1 for m in ms]]))
        check("regexp-end", f"x=regexp({q(s)},{q(pat)},'end');",
              ("num", [[m.end() for m in ms]]))
        check("regexp-match", f"x=regexp({q(s)},{q(pat)},'match');",
              ("cell", [[m.group() for m in ms]]))
        if ms:
            check("regexp-once", f"x=regexp({q(s)},{q(pat)},'match','once');",
                  ("char", [[ms[0].group()]]))
        check("regexprep", f"x=regexprep({q(s)},{q(pat)},'X');",
              ("char", [[re.sub(pat, "X", s)]]))
        check("regexpi", f"x=regexpi({q(s.upper())},{q(pat)});",
              ("num", [[m.start() + 1 for m in
                        re.finditer(pat, s.upper(), re.I)]]))
    for _ in range(25):
        s = rng.choice(["a1b2", "x9y8z7", "hello123"])
        check("regexp-tokens",
              f"x=regexp({q(s)},'([a-z])([0-9])','tokens');",
              ("cell", [[("cell", [[g for g in m.groups()]])
                         for m in re.finditer(r"([a-z])([0-9])", s)]]))
        # tokenExtents: 1xN cell, each Mx2 [start end] per token
        ms = list(re.finditer(r"([a-z])([0-9])", s))
        ref = ("cell", [[("num", [[m.start(1) + 1, m.end(1)],
                                   [m.start(2) + 1, m.end(2)]])
                         for m in ms]])
        check("regexp-tokenExtents",
              f"x=regexp({q(s)},'([a-z])([0-9])','tokenExtents');", ref)
        check("regexprep-dollar",
              f"x=regexprep({q(s)},'([a-z])([0-9])','$2$1');",
              ("char", [[re.sub(r"([a-z])([0-9])", r"\2\1", s)]]))
        check("regexprep-amp",
              f"x=regexprep({q(s)},'[0-9]','<$&>');",
              ("char", [[re.sub(r"[0-9]", lambda m: "<" + m.group() + ">", s)]]))
        check("regexp-split", f"x=regexp({q(s)},'[0-9]','split');",
              ("cell", [re.split(r"[0-9]", s)]))

    # --- sprintf / sscanf ---
    for _ in range(70):
        kind = rng.choice(["d", "f", "g", "e", "x", "s", "c", "mix"])
        if kind == "d":
            v = rng.randint(-9999, 9999)
            fmt = rng.choice(["%d", "%5d", "%-5d|", "%+d", "%05d", "%i"])
            check("sprintf", f"x=sprintf({q(fmt)},{v});",
                  ("char", [[fmt.replace("%i", "%d") % v]]))
        elif kind == "f":
            v = rng.uniform(-100, 100)
            fmt = rng.choice(["%f", "%.2f", "%8.3f", "%-8.1f|"])
            check("sprintf", f"x=sprintf({q(fmt)},{v!r});",
                  ("char", [[fmt % v]]))
        elif kind in ("g", "e"):
            v = rng.choice([rng.uniform(-1000, 1000), rng.uniform(0, 1e-4),
                            rng.uniform(1e5, 1e7)])
            fmt = "%" + kind
            ref = fmt % v
            check("sprintf", f"x=sprintf({q(fmt)},{v!r});",
                  ("char", [[ref]]))
        elif kind == "x":
            v = rng.randint(0, 65535)
            fmt = rng.choice(["%x", "%X", "%#x", "%o", "%#o"])
            ref = ("0" if v == 0 else "0" + format(v, "o")) \
                if fmt == "%#o" else fmt % v
            check("sprintf", f"x=sprintf({q(fmt)},{v});",
                  ("char", [[ref]]))
        elif kind == "s":
            w = rng.choice(WORDS[3:10])
            fmt = rng.choice(["%s", "%8s", "%-8s|", "%.2s"])
            check("sprintf", f"x=sprintf({q(fmt)},{q(w)});",
                  ("char", [[fmt % w]]))
        elif kind == "c":
            v = rng.randint(33, 126)
            check("sprintf", f"x=sprintf('%c',{v});",
                  ("char", [[chr(v)]]))
        else:
            a, b = rng.randint(0, 99), rng.choice(WORDS[3:8])
            check("sprintf", f"x=sprintf('%d-%s',{a},{q(b)});",
                  ("char", [[f"{a}-{b}"]]))
    for _ in range(15):  # recycling, complete cycles
        vs = [rng.randint(0, 99) for _ in range(6)]
        check("sprintf-recycle",
              f"x=sprintf('%d %d\\n',[{ ' '.join(map(str, vs))}]);",
              ("char", [["".join(f"{vs[i]} {vs[i+1]}\n"
                                  for i in range(0, 6, 2))]]))
    for _ in range(12):  # %u/%x negative -> uint32; %s numeric; %d char
        v = -rng.randint(1, 1000)
        check("sprintf-unsigned", f"x=sprintf('%u',{v});",
              ("char", [[str(v % 2**32)]]))
        check("sprintf-unsigned", f"x=sprintf('%x',{v});",
              ("char", [[format(v % 2**32, "x")]]))
        code = rng.randint(65, 90)
        check("sprintf-code", f"x=sprintf('%s',{code});",
              ("char", [[chr(code)]]))
        check("sprintf-code", f"x=sprintf('%d',{q(chr(code))});",
              ("char", [[str(code)]]))
    for _ in range(12):  # %#o is a leading 0, never Python 0o
        v = rng.randint(1, 100000)
        check("sprintf-altform", f"x=sprintf('%#o',{v});",
              ("char", [["0" + format(v, "o")]]))
    for _ in range(50):
        kind = rng.choice(["d", "f", "mix", "s", "size"])
        if kind == "d":
            vs = [rng.randint(-99, 99) for _ in range(4)]
            s = " ".join(map(str, vs))
            check("sscanf", f"x=sscanf({q(s)},'%d');",
                  ("num", [[v] for v in vs]))
        elif kind == "f":
            vs = [round(rng.uniform(-10, 10), 3) for _ in range(3)]
            s = " ".join(map(str, vs))
            check("sscanf", f"x=sscanf({q(s)},'%f');",
                  ("num", [[v] for v in vs]))
        elif kind == "mix":
            a, b = rng.randint(0, 99), rng.randint(0, 99)
            s = f"{a},{b}"
            check("sscanf", f"x=sscanf({q(s)},'%d,%d');",
                  ("num", [[a], [b]]))
        elif kind == "s":
            w = rng.choice(["foo", "bar", "abc", "xyz"])
            # %s recycles: every token is read and concatenated
            check("sscanf", f"x=sscanf({q(w + ' rest')},'%s');",
                  ("char", [[w + "rest"]]))
        else:
            vs = [rng.randint(0, 99) for _ in range(4)]
            s = " ".join(map(str, vs))
            check("sscanf-size", f"x=sscanf({q(s)},'%d',[2 2]);",
                  ("num", [[vs[0], vs[2]], [vs[1], vs[3]]]))

    # --- num2str / str2double / compose ---
    for _ in range(50):
        v = rng.choice([rng.randint(-10**6, 10**6), rng.uniform(-100, 100)])
        prec = rng.choice([3, 5, 8, 10])
        check("num2str-prec", f"x=num2str({v!r},{prec});",
              ("char", [[f"%.{prec}g" % v]]))
        check("num2str-fmt", f"x=num2str({v!r},'%.2f');",
              ("char", [["%.2f" % v]]))
        iv = rng.randint(-10**7, 10**7)
        check("num2str-int", f"x=num2str({iv});", ("char", [[str(iv)]]))
        txt = rng.choice([str(rng.uniform(-100, 100)), "1e3", ".5",
                          " Inf ", "-inf", "nan", "abc", "", "1,000",
                          "3+4i", "4i", "-2.5e-2", "+7"])
        try:
            t = txt.strip().lower()
            if t in ("inf", "+inf"):
                ref = float("inf")
                raise StopIteration
            if t == "-inf":
                ref = float("-inf")
                raise StopIteration
            ref = complex(txt.strip().replace("i", "j"))
            if ref.imag == 0:
                ref = ref.real
        except ValueError:
            ref = float("nan")
        except StopIteration:
            pass
        check("str2double", f"x=str2double({q(txt)});", ("num", [[ref]]))
    for _ in range(25):
        vs = [rng.randint(0, 99) for _ in range(4)]
        lit = "[" + " ".join(map(str, vs)) + "]"
        check("compose-string", f"x=compose(\"v=%d\",{lit});",
              ("string", [[f"v={v}" for v in vs]]))
        check("compose-char", f"x=compose('v=%d',{lit});",
              ("string", [[f"v={v}" for v in vs]]))

    # --- pad / blanks / strjust / strtok ---
    for _ in range(50):
        s = rng.choice(["hi", "a", "hello", ""])
        w = rng.randint(0, 9)
        side = rng.choice(["left", "right", "both"])
        pc = rng.choice([" ", "*"])
        if len(s) >= w:
            ref = s
        elif side == "right":
            ref = s + pc * (w - len(s))
        elif side == "left":
            ref = pc * (w - len(s)) + s
        else:
            extra = w - len(s)
            ref = pc * (extra // 2) + s + pc * (extra - extra // 2)
        check("pad", f"x=pad({q(s)},{w},{q(side)},{q(pc)});",
              ("char", [[ref]]))
        n = rng.randint(0, 8)
        check("blanks", f"x=blanks({n});", ("char", [[" " * n]]))
        words = [rng.choice(["a", "bb", "ccc"]) for _ in range(3)]
        width = max(len(x) for x in words)
        just = rng.choice(["left", "right", "center"])
        def just_ref(x, just=just, width=width):
            if just == "left":
                return x.ljust(width)
            if just == "right":
                return x.rjust(width)
            extra = width - len(x)
            return " " * (extra // 2) + x + " " * (extra - extra // 2)
        check("strjust", f"x=strjust({cell_lit(words)},{q(just)});",
              ("cell", [[just_ref(x) for x in words]]))
        s2 = rng.choice(["hello world", "a,b,c", "  lead trail", "one"])
        delim = rng.choice([" ", ","])
        stripped = s2.lstrip(delim) if delim == " " else s2
        # strtok skips leading delimiters (whitespace set for ' ')
        body = s2.lstrip(" \t") if delim == " " else s2.lstrip(",")
        m = re.match(r"[^ \t]+" if delim == " " else r"[^,]+", body)
        tok = m.group() if m else ""
        rest = body[len(tok):] if tok else ""
        # remainder in MATLAB includes the delimiter after token,
        # relative to original after leading-delim skip
        check("strtok", f"[x,y]=strtok({q(s2)},{q(delim)});",
              ("char", [[tok]]))
        check("strtok-rest", f"[a,x]=strtok({q(s2)},{q(delim)});",
              ("char", [[rest]]))

    # --- splitlines / newline (documented, missing before ext) ---
    for _ in range(30):
        lines = [rng.choice(["aa", "b", "ccc", ""]) for _ in range(3)]
        sep = rng.choice(["\\n", "\\r\\n", "\\r"])
        src_txt = sep.join(lines)
        # build via sprintf so escapes are real
        check("splitlines",
              f"x=splitlines(string(sprintf({q(src_txt)})));",
              ("string", [[ln] for ln in lines]))
        check("splitlines-char",
              f"x=splitlines(sprintf({q(src_txt)}));",
              ("cell", [[ln] for ln in lines]))
    check("newline", "x=newline;", ("char", [["\n"]]))
    check("newline-call", "x=newline();", ("char", [["\n"]]))

    # --- conversions / type predicates ---
    for _ in range(30):
        items = [rng.choice(["a", "bb", "ccc"]) for _ in range(3)]
        check("cellstr-string", f"x=cellstr({str_lit(items)});",
              ("cell", [items]))
        check("string-cell", f"x=string({cell_lit(items)});",
              ("string", [items]))
        width = max(len(i) for i in items)
        # char of string/cell array: char matrix, rows padded
        check("char-array", f"x=char({str_lit(items)});",
              ("charmatrix", [[i.ljust(width)] for i in items]))
        v = rng.randint(0, 999)
        check("string-num", f"x=string({v});", ("string", [[str(v)]]))
        check("isstring", f"x=isstring({dq(items[0])});", ("num", [[True]]))
        check("isstring", f"x=isstring({q(items[0])});", ("num", [[False]]))
        check("ischar", f"x=ischar({q(items[0])});", ("num", [[True]]))
        check("ischar", f"x=ischar({dq(items[0])});", ("num", [[False]]))
        check("char-code", f"x=char({rng.randint(65,90)});",
              ("char", [[chr(rng.randint(65, 90))]])) if False else None
        code = rng.randint(65, 90)
        check("char-code", f"x=char({code});", ("char", [[chr(code)]]))

    # --- invalid inputs: clean error expected ---
    for src in ["x=contains('hello',5);", "x=lower(5);",
                "x=split('a,b',5);", "x=pad('hi',-1);",
                "x=pad('hi',2.5);", "x=blanks(-1);", "x=blanks(2.5);",
                "x=strncmp('abc','abd',-1);",
                "x=extractBefore('hello',0);",
                "x=extractBefore('hello',7);",
                "x=insertAfter('hello',0,'X');",
                "x=replace('abc','b',5);", "x=count('hello');",
                "x=contains('hello','ell','IgnoreCase','yes');",
                "x=sprintf('%q',1);", "x=strip('hi','middle');",
]:
        check_err("invalid", src)

total = sum(c[0] for c in counts.values())
bad = sum(c[1] for c in counts.values())
print(f"TOTAL {bad} / {total} mismatched elements, seeds={SEEDS}")
for name in sorted(counts):
    n, b = counts[name]
    print(f"{name:24s} {b:6d} / {n:6d}")
print("\n--- sample failures ---")
seen = set()
for section, detail in fails:
    if section in ("invalid", "sprintf"):
        print(section, "|", detail)
        continue
    if section in seen:
        continue
    seen.add(section)
    print(section, "|", detail)
