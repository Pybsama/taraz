#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 366 Lane 2: differential fuzz of the STRING/TEXT family.

Reference: Python str/re semantics + the documented MathWorks
contract; where they differ MathWorks wins, namely: 1-based
strfind/regexp indices; strcmp trailing spaces significant;
strcat strips trailing spaces of char inputs; strsplit collapses
consecutive delimiters by default but a leading/trailing delimiter
still yields an empty end piece (documented example); sprintf
%d of a char is its code and %s of a number is the character;
%u/%x of a negative wraps to unsigned 32-bit; num2str(pi) is
'3.1416' (documented, about 4 digits); str2num evaluates its
input and returns [] on failure while str2double returns NaN;
regexp '.' does not match newline; regexprep replacement uses
$1..$n and $$ for a literal dollar.  An element is one compared
token: a character of a text result, a cell/string entry, a
numeric/logical entry, or a shape/type token.  Invalid inputs
are one element and must raise EvalError.
"""
import math
import random
import re
import string as _string
import sys

import numpy as np

import mr

SEEDS = [366366, 2718, 42]
CASES = []


def case(section, src, expect=None, invalid=False):
    CASES.append(dict(section=section, src=src,
                      expect=expect or {}, invalid=invalid))


# ---------------- canonical forms ----------------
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
    if isinstance(v, np.ndarray):
        kind = "logical" if v.dtype == bool else "double"
        out = [("shape",) + tuple(v.shape), ("kind", kind)]
        for x in v.ravel(order="C"):
            if kind == "logical":
                out.append(("bool", bool(x)))
            else:
                x = float(x)
                out.append(("num", "nan" if math.isnan(x)
                            else round(x, 9)))
        return out
    return [("other", type(v).__name__, str(v)[:40])]


def E_char(s):
    return canon(s)


def E_str(s):
    return canon(mr.StringArray([[s]]))


def E_strcol(items):
    return canon(mr.StringArray([[s] for s in items]))


def E_cell(items):
    return canon(mr.CellArray([list(items)]))


def E_num(mat):
    return canon(np.asarray(mat, dtype=float))


def E_bool(mat):
    return canon(np.asarray(mat, dtype=bool))


def q(s):
    """MATLAB char literal."""
    return "'" + s.replace("'", "''") + "'"


def dq(s):
    return '"' + s.replace('"', '""') + '"'


def cell_lit(items):
    return "{" + ",".join(q(s) for s in items) + "}"


# ---------------- independent references ----------------
def ref_strsplit(s, delims, collapse=True):
    parts, matches, i = [], [], 0
    while True:
        best = None
        for d in delims:
            j = s.find(d, i)
            if j >= 0 and (best is None or j < best[0]):
                best = (j, d)
        if best is None:
            parts.append(s[i:])
            break
        j, d = best
        parts.append(s[i:j])
        matches.append(d)
        i = j + len(d)
    if collapse:
        p2, m2 = [parts[0]], []
        for m, p in zip(matches, parts[1:]):
            if p == "" and m2 and p2[-1] == "" and False:
                pass
            m2.append(m)
            p2.append(p)
        # merge consecutive delimiters: an empty piece between two
        # delimiters disappears, end pieces stay
        parts, matches = p2, m2
        changed = True
        while changed:
            changed = False
            for k in range(1, len(parts) - 1):
                if parts[k] == "":
                    parts.pop(k)
                    matches[k] = matches[k - 1] + matches[k]
                    matches.pop(k - 1)
                    changed = True
                    break
    return parts, matches


def ref_strtok(s, delims):
    i = 0
    while i < len(s) and s[i] in delims:
        i += 1
    j = i
    while j < len(s) and s[j] not in delims:
        j += 1
    return s[i:j], s[j:]


PROP = {
    "alpha": _string.ascii_letters,
    "alphanum": _string.ascii_letters + _string.digits,
    "digit": _string.digits,
    "lower": _string.ascii_lowercase,
    "upper": _string.ascii_uppercase,
    "punct": _string.punctuation,
    "wspace": " \t\n\v\f\r",
    "xdigit": _string.hexdigits,
    "cntrl": "".join(chr(c) for c in range(32)) + chr(127),
    "graphic": "".join(chr(c) for c in range(33, 127)),
    "print": "".join(chr(c) for c in range(32, 127)),
}


def build():
    for seed in SEEDS:
        rng = random.Random(seed)

        def word(alpha="abcXYZ019", lo=0, hi=8):
            return "".join(rng.choice(alpha)
                           for _ in range(rng.randint(lo, hi)))

        def text():
            return " ".join(word(lo=1, hi=5)
                            for _ in range(rng.randint(1, 4)))

        # ---- strcmp family
        for k in range(26):
            a, b = word(), word()
            if k % 3 == 0:
                b = a
            if k % 5 == 0:
                b = a.upper()
            if k % 7 == 0:
                b = a + " "
            case("strcmp", "x=strcmp(%s,%s);" % (q(a), q(b)),
                 {"x": E_bool([[a == b]])})
            case("strcmpi", "x=strcmpi(%s,%s);" % (q(a), q(b)),
                 {"x": E_bool([[a.lower() == b.lower()]])})
            n = rng.randint(0, 6)
            case("strncmp",
                 "x=strncmp(%s,%s,%d);" % (q(a), q(b), n),
                 {"x": E_bool([[a[:n] == b[:n]
                                 and len(a) >= min(n, len(a))
                                 and (n == 0 or
                                      (len(a) >= n and len(b) >= n
                                       or a == b))]])})
            case("strncmpi",
                 "x=strncmpi(%s,%s,%d);" % (q(a), q(b), n),
                 {"x": E_bool([[a[:n].lower() == b[:n].lower()
                                 and (n == 0 or
                                      (len(a) >= n and len(b) >= n
                                       or a.lower() == b.lower()))]])})
        for k in range(8):
            items = [word(lo=1) for _ in range(3)]
            t = rng.choice(items + [word(lo=1)])
            case("strcmp-cell",
                 "x=strcmp(%s,%s);" % (cell_lit(items), q(t)),
                 {"x": E_bool([[s == t for s in items]])})
            case("strcmpi-cell",
                 "x=strcmpi(%s,%s);" % (cell_lit(items), q(t.upper())),
                 {"x": E_bool([[s.lower() == t.lower()
                                 for s in items]])})

        # ---- strfind / strrep (overlap alphabet)
        for k in range(22):
            s = word("ab", 0, 12)
            p = word("ab", 1, 3)
            idx, i = [], s.find(p)
            while i >= 0:
                idx.append(float(i + 1))
                i = s.find(p, i + 1)
            case("strfind", "x=strfind(%s,%s);" % (q(s), q(p)),
                 {"x": E_num([idx] if idx else np.zeros((0, 0)))})
            new = word("xy", 0, 2)
            case("strrep",
                 "x=strrep(%s,%s,%s);" % (q(s), q(p), q(new)),
                 {"x": E_char(s.replace(p, new))})
        for k in range(6):
            items = [word("ab", 1, 8) for _ in range(3)]
            p = word("ab", 1, 2)
            case("strfind-cell",
                 "x=strfind(%s,%s);" % (cell_lit(items), q(p)),
                 {"x": canon(mr.CellArray([[
                     np.array([[float(i + 1) for i in
                                range(len(s)) if s.startswith(p, i)]])
                     if p in s else np.zeros((0, 0))
                     for s in items]]))})

        # ---- strsplit / strjoin
        for k in range(20):
            pieces = [word(lo=1, hi=4) for _ in range(rng.randint(1, 4))]
            d = rng.choice([",", ";", "-", ",,"])
            s = d.join(pieces)
            if k % 4 == 0:
                s = rng.choice([",", ";"]) + s
            if k % 5 == 0:
                s = s + rng.choice([",", ";"])
            parts, matches = ref_strsplit(s, [",", ";", "-"]
                                          if d == ",," else [d])
            if d == ",,":
                parts, matches = ref_strsplit(s, [","])
            case("strsplit",
                 "x=strsplit(%s,%s);" % (q(s), q("," if d == ",," else d)),
                 {"x": E_cell(parts)})
            parts_f, _ = ref_strsplit(
                s, ["," if d == ",," else d], collapse=False)
            case("strsplit-nocollapse",
                 "x=strsplit(%s,%s,'CollapseDelimiters',false);"
                 % (q(s), q("," if d == ",," else d)),
                 {"x": E_cell(parts_f)})
            case("strsplit-matches",
                 "[x,m]=strsplit(%s,%s);"
                 % (q(s), q("," if d == ",," else d)),
                 {"x": E_cell(parts), "m": E_cell(matches)})
        for k in range(10):
            pieces = [word(lo=1, hi=4) for _ in range(rng.randint(2, 4))]
            s = (" " * rng.randint(1, 3)).join(pieces)
            if k % 3 == 0:
                s = " " + s
            if k % 4 == 0:
                s = s + " "
            parts, _ = ref_strsplit(s, [" "])
            case("strsplit-ws", "x=strsplit(%s);" % q(s),
                 {"x": E_cell(parts)})
            d = rng.choice(["-", ", ", "", " | "])
            case("strjoin",
                 "x=strjoin(%s,%s);" % (cell_lit(pieces), q(d)),
                 {"x": E_char(d.join(pieces))})
        case("strjoin-default",
             "x=strjoin({'a','b','c'});", {"x": E_char("a b c")})

        # ---- strtrim / strcat / strtok / deblank / blanks / strjust
        for k in range(16):
            core = text()
            s = " " * rng.randint(0, 3) + core + " " * rng.randint(0, 3)
            case("strtrim", "x=strtrim(%s);" % q(s),
                 {"x": E_char(s.strip())})
            case("deblank", "x=deblank(%s);" % q(s),
                 {"x": E_char(s.rstrip(" "))})
            a, b = word(lo=1), word(lo=1)
            case("strcat",
                 "x=strcat(%s,%s,%s);" % (q(a + "  "), q(b), q("c ")),
                 {"x": E_char(a + b + "c")})
            tok, rest = ref_strtok(s, " ")
            case("strtok", "[x,r]=strtok(%s);" % q(s),
                 {"x": E_char(tok), "r": E_char(rest)})
            s2 = ",".join(word(lo=1, hi=4)
                          for _ in range(rng.randint(1, 3)))
            if k % 3 == 0:
                s2 = ",," + s2
            tok, rest = ref_strtok(s2, ",;")
            case("strtok-delim",
                 "[x,r]=strtok(%s,',;');" % q(s2),
                 {"x": E_char(tok), "r": E_char(rest)})
        for n in (0, 1, 5):
            case("blanks", "x=blanks(%d);" % n,
                 {"x": E_char(" " * n)})

        # ---- upper/lower/isstrprop/isletter/isspace
        for k in range(14):
            s = word("aBcXyZ019 .,!-_", 0, 14)
            case("upper", "x=upper(%s);" % q(s),
                 {"x": E_char(s.upper())})
            case("lower", "x=lower(%s);" % q(s),
                 {"x": E_char(s.lower())})
            prop = rng.choice(sorted(PROP))
            case("isstrprop",
                 "x=isstrprop(%s,%s);" % (q(s), q(prop)),
                 {"x": E_bool([[ch in PROP[prop] for ch in s]]
                              if s else np.zeros((0, 0), dtype=bool))})
            case("isletter", "x=isletter(%s);" % q(s),
                 {"x": E_bool([[ch.isalpha() and ch.isascii()
                                 for ch in s]]
                              if s else np.zeros((0, 0), dtype=bool))})
            case("isspace", "x=isspace(%s);" % q(s),
                 {"x": E_bool([[ch == " " for ch in s]]
                              if s else np.zeros((0, 0), dtype=bool))})

        # ---- num2str / int2str / mat2str
        for k in range(16):
            v = rng.choice([rng.randint(-9999, 9999),
                            round(rng.uniform(-99, 99), rng.randint(1, 6)),
                            rng.randint(0, 10 ** 6)])
            case("int2str", "x=int2str(%r);" % float(v),
                 {"x": E_char(str(int(round(v))))})
            prec = rng.randint(1, 8)
            case("num2str-prec",
                 "x=num2str(%r,%d);" % (float(v), prec),
                 {"x": E_char("%.*g" % (prec, float(v)))})
            fmt = rng.choice(["%.2f", "%8.3f", "%e", "%.4g", "%d"])
            case("num2str-fmt",
                 "x=num2str(%r,%s);" % (float(v), q(fmt)),
                 {"x": E_char(fmt % (int(v) if fmt == "%d"
                                     else float(v)))})
        for src, want in [("x=num2str(pi);", "3.1416"),
                          ("x=num2str(eps);", "2.2204e-16"),
                          ("x=num2str(100);", "100"),
                          ("x=num2str(-2.5);", "-2.5"),
                          ("x=num2str(0);", "0"),
                          ("x=mat2str([1 2;3 4]);", "[1 2;3 4]"),
                          ("x=mat2str([1.5 2]);", "[1.5 2]")]:
            case("num2str-doc", src, {"x": E_char(want)})

        # ---- str2double / str2num
        for k in range(18):
            v = round(rng.uniform(-1e4, 1e4), rng.randint(0, 5))
            s = rng.choice([repr(v), " %r " % v, "%e" % v,
                            "+%r" % abs(v)])
            case("str2double", "x=str2double(%s);" % q(s),
                 {"x": E_num([[float(s)]])})
            bad = rng.choice(["abc", "1,000", "", "1 2", "--3",
                              "3.4.5", "0x10"])
            case("str2double-nan", "x=str2double(%s);" % q(bad),
                 {"x": E_num([[float("nan")]])})
            a, b = rng.randint(-50, 50), rng.randint(1, 50)
            expr = rng.choice(["%d+%d" % (a, b), "%d*%d" % (a, b),
                               "[%d %d]" % (a, b), "%d;%d" % (a, b),
                               "[%d %d;%d %d]" % (a, b, b, a)])
            want = {"%d+%d" % (a, b): [[a + b]],
                    "%d*%d" % (a, b): [[a * b]],
                    "[%d %d]" % (a, b): [[a, b]],
                    "%d;%d" % (a, b): [[a], [b]],
                    "[%d %d;%d %d]" % (a, b, b, a): [[a, b], [b, a]]}
            case("str2num", "x=str2num(%s);" % q(expr),
                 {"x": E_num(want[expr])})
            case("str2num-bad", "x=str2num('qqq');",
                 {"x": E_num(np.zeros((0, 0)))})
        case("str2double-cell",
             "x=str2double({'1.5','x','-2'});",
             {"x": E_num([[1.5, float("nan"), -2.0]])})
        for s, want in [("inf", math.inf), ("-Inf", -math.inf),
                        ("NaN", math.nan)]:
            case("str2double-special", "x=str2double(%s);" % q(s),
                 {"x": E_num([[want]])})

        # ---- sprintf formats
        for k in range(30):
            iv = rng.randint(-100000, 100000)
            fv = rng.uniform(-1000, 1000)
            fmt, arg, want = rng.choice([
                ("%d", iv, "%d" % iv),
                ("%5d|", iv, "%5d|" % iv),
                ("%-5d|", iv, "%-5d|" % iv),
                ("%+d", iv, "%+d" % iv),
                ("%05d", iv % 1000, "%05d" % (iv % 1000)),
                ("%.2f", fv, "%.2f" % fv),
                ("%8.3f|", fv, "%8.3f|" % fv),
                ("%e", fv, "%e" % fv),
                ("%.3e", fv, "%.3e" % fv),
                ("%g", fv, "%g" % fv),
                ("%.4g", fv, "%.4g" % fv),
                ("%x", abs(iv), "%x" % abs(iv)),
                ("%X", abs(iv), "%X" % abs(iv)),
                ("%#x", abs(iv) + 1, "%#x" % (abs(iv) + 1)),
                ("%o", abs(iv), "%o" % abs(iv)),
                ("%u", abs(iv), "%u" % abs(iv)),
                ("%c", rng.randint(33, 126), None),
                ("%.1f%%", fv, "%.1f%%" % fv),
            ])
            if fmt == "%c":
                want = chr(arg)
            case("sprintf",
                 "x=sprintf(%s,%r);" % (q(fmt), float(arg)),
                 {"x": E_char(want)})
            s = word(lo=1, hi=6)
            fmt2 = rng.choice(["%s", "%10s|", "%-10s|", "%.3s"])
            case("sprintf-s",
                 "x=sprintf(%s,%s);" % (q(fmt2), q(s)),
                 {"x": E_char(fmt2 % s)})
        for src, want in [
                ("x=sprintf('%d','a');", "97"),
                ("x=sprintf('%s',65);", "A"),
                ("x=sprintf('%u',-1);", "4294967295"),
                ("x=sprintf('%x',-1);", "ffffffff"),
                ("x=sprintf('%d %d %d',[1 2 3]);", "1 2 3"),
                ("x=sprintf('%d,',[1 2 3]);", "1,2,3,"),
                ("x=sprintf('%2$s %1$s','a','b');", "b a"),
                ("x=sprintf('a\\nb');", "a\nb"),
                ("x=sprintf('a\\tb');", "a\tb"),
                ("x=sprintf('%c%c',72,105);", "Hi")]:
            case("sprintf-doc", src, {"x": E_char(want)})

        # ---- regexp / regexpi / regexprep
        pats = [r"\d+", r"[a-z]+", r"\w+", r"a.c", r"ab|cd",
                r"a{2,3}", r"^ab", r"xy$", r"\s", r"[^0-9]+",
                r"(ab)+", r"a?b"]
        for k in range(24):
            s = word("abcdxy019 ", 3, 14)
            pat = rng.choice(pats)
            ms = list(re.finditer(pat, s))
            case("regexp-start",
                 "x=regexp(%s,%s);" % (q(s), q(pat)),
                 {"x": E_num([[float(m.start() + 1) for m in ms]]
                             if ms else np.zeros((0, 0)))})
            case("regexp-match",
                 "x=regexp(%s,%s,'match');" % (q(s), q(pat)),
                 {"x": E_cell([m.group(0) for m in ms])})
            case("regexp-end",
                 "x=regexp(%s,%s,'end');" % (q(s), q(pat)),
                 {"x": E_num([[float(m.end()) for m in ms]]
                             if ms else np.zeros((0, 0)))})
            case("regexp-once",
                 "x=regexp(%s,%s,'once');" % (q(s), q(pat)),
                 {"x": E_num([[float(ms[0].start() + 1)]]
                             if ms else np.zeros((0, 0)))})
            rep = rng.choice(["<$0>", "X", "[$&]"])
            # only $n/$$ are documented MATLAB replacement tokens;
            # use a group pattern for the token cases below instead
            case("regexprep",
                 "x=regexprep(%s,%s,'X');" % (q(s), q(pat)),
                 {"x": E_char(re.sub(pat, "X", s))})
        for k in range(10):
            s = "%s%d%s%d" % (word("abc", 1, 3), rng.randint(0, 99),
                               word("xyz", 1, 3), rng.randint(0, 99))
            case("regexprep-group",
                 "x=regexprep(%s,'(\\d+)','<$1>');" % q(s),
                 {"x": E_char(re.sub(r"(\d+)", r"<\1>", s))})
            case("regexprep-dollar",
                 "x=regexprep(%s,'\\d','$$');" % q(s),
                 {"x": E_char(re.sub(r"\d", "$", s))})
            case("regexp-tokens",
                 "x=regexp(%s,'([a-z]+)(\\d+)','tokens');" % q(s),
                 {"x": canon(mr.CellArray([[
                     mr.CellArray([[g for g in m.groups()]])
                     for m in re.finditer(r"([a-z]+)(\d+)", s)]]))})
            case("regexpi",
                 "x=regexpi(%s,'ABC');" % q(s.upper()),
                 {"x": E_num([[float(m.start() + 1) for m in
                               re.finditer("ABC", s.upper(),
                                           re.IGNORECASE)]]
                             if "abc" in s.lower()
                             else np.zeros((0, 0)))})
        case("regexp-dot-newline",
             "x=regexp(sprintf('a\\nb'),'a.b');",
             {"x": E_num(np.zeros((0, 0)))})

        # ---- modern string family
        for k in range(18):
            s = text()
            p = rng.choice(s.split(" ") + [word(lo=2)])
            case("contains", "x=contains(%s,%s);" % (dq(s), dq(p)),
                 {"x": E_bool([[p in s]])})
            case("startsWith",
                 "x=startsWith(%s,%s);" % (dq(s), dq(p)),
                 {"x": E_bool([[s.startswith(p)]])})
            case("endsWith", "x=endsWith(%s,%s);" % (dq(s), dq(p)),
                 {"x": E_bool([[s.endswith(p)]])})
            case("count", "x=count(%s,%s);" % (dq(s), dq(p)),
                 {"x": E_num([[float(s.count(p))]])})
            case("replace",
                 "x=replace(%s,%s,%s);" % (dq(s), dq(p), dq("ZZ")),
                 {"x": E_str(s.replace(p, "ZZ"))})
            case("erase", "x=erase(%s,%s);" % (dq(s), dq(p)),
                 {"x": E_str(s.replace(p, ""))})
            case("strlength", "x=strlength(%s);" % dq(s),
                 {"x": E_num([[float(len(s))]])})
            case("reverse", "x=reverse(%s);" % dq(s),
                 {"x": E_str(s[::-1])})
            case("strip", "x=strip(%s);" % dq("  " + s + "  "),
                 {"x": E_str(s)})
            w = len(s) + rng.randint(0, 4)
            case("pad", "x=pad(%s,%d);" % (dq(s), w),
                 {"x": E_str(s.ljust(w))})
            case("extractBefore",
                 "x=extractBefore(%s,%s);" % (dq(s), dq(p)),
                 {"x": E_str(s.split(p)[0] if p in s else "")})
            case("extractAfter",
                 "x=extractAfter(%s,%s);" % (dq(s), dq(p)),
                 {"x": E_str(s.split(p, 1)[1] if p in s else "")})
        for k in range(8):
            pieces = [word(lo=1, hi=4) for _ in range(3)]
            s = ",".join(pieces)
            case("split", "x=split(%s,%s);" % (dq(s), dq(",")),
                 {"x": E_strcol(pieces)})
            case("join",
                 "x=join([%s],%s);"
                 % (",".join(dq(p) for p in pieces), dq("-")),
                 {"x": E_str("-".join(pieces))})
            case("extractBetween",
                 "x=extractBetween(%s,'<','>');" % dq("<" + pieces[0]
                                                      + ">"),
                 {"x": E_str(pieces[0])})

        # ---- missing documented names (existence + contract)
        for name in ("strvcat", "formattedDisplayText", "evalc"):
            case("exist-" + name, "x=exist(%s);" % q(name),
                 {"x": E_num([[5.0]])})
        case("strvcat-rows", "x=strvcat('ab','c');",
             {"x": [("charmatrix", 2, 2), ("c", "a"), ("c", "b"),
                    ("c", "c"), ("c", " ")]})
        case("formattedDisplayText-type",
             "t=formattedDisplayText(3.14); x=[isstring(t) "
             "contains(t,\"3.14\")];",
             {"x": E_bool([[True, True]])})
        case("evalc-capture",
             "x=evalc('disp(42)'); y=contains(x,'42');",
             {"y": E_bool([[True]])})
        case("evalc-output", "[r,x]=evalc('1+2');",
             {"x": E_num([[3.0]])})

        # ---- invalid inputs
        for src in ["x=strcmp(1,'a');", "x=strncmp('a','b',-1);",
                    "x=strfind(1,'a');", "x=isstrprop('a','bogus');",
                    "x=regexp('a','([');", "x=strsplit(1,',');",
                    "x=strjoin(1);", "x=sprintf('%q',1);",
                    "x=upper(1);", "x=strtok(1);"]:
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
    print("text fuzz366: %d/%d elements mismatched, %d cases"
          % (bad, total, len(CASES)))
    for s in sorted(by_section):
        print("  %-22s %6d  e.g. %s" % (s, by_section[s],
                                        examples[s][:220]))
    return bad, total


if __name__ == "__main__":
    sys.exit(0 if run()[0] == 0 else 1)
