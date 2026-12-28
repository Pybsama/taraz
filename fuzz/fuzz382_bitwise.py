#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 382 Lane 2: differential fuzz of the BITWISE + BASE-CONVERSION
family (bitand/bitor/bitxor/bitcmp/bitshift/bitget/bitset/bitmax,
dec2bin/bin2dec/dec2hex/hex2dec/dec2base/base2dec).  No earlier fuzz
report covers this family (checked fuzz274..fuzz378 titles).

Reference: Python big-int semantics under the documented MathWorks
contract: double input is read as uint64 unless an assumedtype
('uint8'..'int64') fixes width/sign; results keep the input class
(integer input -> same integer class, logical -> logical); bitshift
right is arithmetic only for signed types; bitcmp(A,n[,type]) needs
1<=n<=width; dec2bin/dec2hex/dec2base pad to the widest entry or n
(Taraz returns a column cellstr instead of a char matrix for several
values -- documented deviation, accepted here); bin2dec/hex2dec/
base2dec accept char/cellstr/string, digits case-insensitive.
An element is one canonical token (shape/kind or one entry).
Invalid inputs are one element and must raise EvalError.
"""
import math
import random
import sys

import numpy as np

import mr

SEEDS = [382382, 2718, 42]
CASES = []
TYPES = {"uint8": (8, False), "uint16": (16, False),
         "uint32": (32, False), "uint64": (64, False),
         "int8": (8, True), "int16": (16, True),
         "int32": (32, True), "int64": (64, True)}


def case(section, src, expect=None, invalid=False):
    CASES.append(dict(section=section, src=src,
                      expect=expect or {}, invalid=invalid))


# ---------------- canonical forms ----------------
def mshape(shape):
    shape = list(shape)
    while len(shape) < 2:
        shape.append(1)
    while len(shape) > 2 and shape[-1] == 1:
        shape.pop()
    return tuple(shape)


def canon(v):
    if isinstance(v, str):
        return [("char", len(v))] + [("c", ch) for ch in v]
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
                out += [("missing",)] if x is None else canon(x)
        return out
    if isinstance(v, np.ndarray):
        kind = "logical" if v.dtype == bool else str(v.dtype)
        out = [("shape",) + mshape(v.shape), ("kind", kind)]
        for x in np.asarray(v).ravel(order="F"):
            out.append(("v", float(x)))
        return out
    return [("other", type(v).__name__, str(v)[:40])]


def E(mat, dtype=float):
    return canon(np.asarray(mat, dtype=dtype))


def Ecell(texts):
    return canon(mr.CellArray([[t] for t in texts]))


def lit(A):
    return "[" + ";".join(" ".join(str(int(x)) for x in row)
                           for row in A) + "]"


def q(s):
    return "'" + s + "'"


# ---------------- reference semantics ----------------
def wrap(v, width, signed):
    v &= (1 << width) - 1
    if signed and v >= (1 << (width - 1)):
        v -= 1 << width
    return v


def bcast(A, B):
    a, b = np.broadcast_arrays(np.asarray(A, dtype=object),
                               np.asarray(B, dtype=object))
    return [[int(a[i, j]) for j in range(a.shape[1])]
            for i in range(a.shape[0])], \
           [[int(b[i, j]) for j in range(b.shape[1])]
            for i in range(b.shape[0])]


def ref_pair(op, A, B, tname):
    width, signed = TYPES[tname] if tname else (64, False)
    A, B = bcast(A, B)
    f = {"bitand": lambda x, y: x & y, "bitor": lambda x, y: x | y,
         "bitxor": lambda x, y: x ^ y}[op]
    return [[float(wrap(f(x & ((1 << width) - 1),
                           y & ((1 << width) - 1)), width, signed))
             for x, y in zip(ra, rb)] for ra, rb in zip(A, B)]


def rand_vals(rng, width, signed, n):
    lo = -(1 << (width - 1)) if signed else 0
    hi = (1 << (width - 1)) - 1 if signed else (1 << width) - 1
    # keep |v| < 2^53 so the double literal is exact
    lo, hi = max(lo, -(2 ** 53) + 1), min(hi, 2 ** 53 - 1)
    pool = [lo, hi, 0, 1, -1 if signed else 2, hi - 1, lo + 1]
    return [rng.choice(pool) if rng.random() < 0.35
            else rng.randint(lo, hi) for _ in range(n)]


def shape_of(rng):
    return rng.choice([(1, 1), (1, 3), (3, 1), (2, 2), (2, 3), (1, 1)])


def grid(rng, width, signed, shape):
    vals = rand_vals(rng, width, signed, shape[0] * shape[1])
    return [vals[i * shape[1]:(i + 1) * shape[1]]
            for i in range(shape[0])]


DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def ref_dec2base(vals, base, minw):
    texts = []
    for v in vals:
        t = "0" if v == 0 else ""
        while v:
            t = DIGITS[v % base] + t
            v //= base
        texts.append(t)
    w = max([minw] + [len(t) for t in texts])
    return [t.rjust(w, "0") for t in texts]


def build():
    for seed in SEEDS:
        rng = random.Random(seed)
        # ---- pair ops, double + assumedtype ----
        for _ in range(90):
            op = rng.choice(["bitand", "bitor", "bitxor"])
            tname = rng.choice([None] + list(TYPES))
            width, signed = TYPES[tname] if tname else (64, False)
            sh = shape_of(rng)
            A = grid(rng, width, signed, sh)
            Bsh = rng.choice([sh, (1, 1), (1, sh[1]), (sh[0], 1)])
            B = grid(rng, width, signed, Bsh)
            src = "x=%s(%s,%s%s);" % (op, lit(A), lit(B),
                                      ",%s" % q(tname) if tname else "")
            case("pair", src, {"x": E(ref_pair(op, A, B, tname))})
        # ---- bitshift ----
        for _ in range(70):
            tname = rng.choice([None] + list(TYPES))
            width, signed = TYPES[tname] if tname else (64, False)
            sh = shape_of(rng)
            A = grid(rng, width, signed, sh)
            ksh = rng.choice([sh, (1, 1), (1, sh[1])])
            K = [[rng.choice([-70, -width, -width + 1, -1, 0, 1, 2,
                               width - 1, width, 70,
                               rng.randint(-70, 70)])
                  for _ in range(ksh[1])] for _ in range(ksh[0])]
            A2, K2 = bcast(A, K)
            out = []
            for ra, rk in zip(A2, K2):
                row = []
                for v, k in zip(ra, rk):
                    bits = v & ((1 << width) - 1)
                    if k >= 0:
                        r = (bits << k) & ((1 << width) - 1) \
                            if k < width else 0
                    elif signed:
                        r = (v >> -k) & ((1 << width) - 1)
                    else:
                        r = bits >> -k if -k < width else 0
                    row.append(float(wrap(r, width, signed)))
                out.append(row)
            src = "x=bitshift(%s,%s%s);" % (
                lit(A), lit(K), ",%s" % q(tname) if tname else "")
            case("bitshift", src, {"x": E(out)})
        # ---- bitcmp ----
        for _ in range(50):
            form = rng.choice(["plain", "n", "type", "ntype"])
            tname = rng.choice(list(TYPES)) \
                if form in ("type", "ntype") else None
            width, signed = TYPES[tname] if tname else (64, False)
            A = grid(rng, width, signed, shape_of(rng))
            if form == "plain":
                n, tname2 = 64, None
                src = "x=bitcmp(%s);" % lit(A)
            elif form == "n":
                n = rng.randint(1, 64)
                tname2 = None
                src = "x=bitcmp(%s,%d);" % (lit(A), n)
            elif form == "type":
                n, tname2 = width, tname
                src = "x=bitcmp(%s,%s);" % (lit(A), q(tname))
            else:
                n = rng.randint(1, width)
                tname2 = tname
                src = "x=bitcmp(%s,%d,%s);" % (lit(A), n, q(tname))
            w2, s2 = TYPES[tname2] if tname2 else (64, False)
            out = [[float(wrap((~v) & ((1 << n) - 1), w2, s2))
                    for v in row] for row in A]
            case("bitcmp", src, {"x": E(out)})
        # ---- bitget / bitset ----
        for _ in range(60):
            tname = rng.choice([None] + list(TYPES))
            width, signed = TYPES[tname] if tname else (64, False)
            A = grid(rng, width, signed, shape_of(rng))
            pos = rng.randint(1, width)
            if rng.random() < 0.5:
                out = [[float(((v & ((1 << width) - 1)) >> (pos - 1))
                              & 1) for v in row] for row in A]
                src = "x=bitget(%s,%d%s);" % (
                    lit(A), pos, ",%s" % q(tname) if tname else "")
                case("bitget", src, {"x": E(out)})
            else:
                val = rng.choice([0, 1])
                out = []
                for row in A:
                    r = []
                    for v in row:
                        bits = v & ((1 << width) - 1)
                        bits = bits | (1 << (pos - 1)) if val else \
                            bits & ~(1 << (pos - 1))
                        r.append(float(wrap(bits, width, signed)))
                    out.append(r)
                src = "x=bitset(%s,%d,%d%s);" % (
                    lit(A), pos, val, ",%s" % q(tname) if tname else "")
                case("bitset", src, {"x": E(out)})
        # ---- dec2bin/hex/base + inverse ----
        for _ in range(70):
            base = rng.choice([2, 8, 10, 16, 36, rng.randint(2, 36)])
            nv = rng.choice([1, 1, 2, 3, 4])
            vals = [rng.choice([0, 1, base - 1, base, 255, 4095,
                                rng.randint(0, 10 ** 6),
                                rng.randint(0, 2 ** 53 - 1)])
                    for _ in range(nv)]
            minw = rng.choice([1, 1, 4, 8, 16])
            texts = ref_dec2base(vals, base, minw)
            if base == 2:
                src = "x=dec2bin(%s,%d);" % (lit([vals]), minw)
            elif base == 16:
                src = "x=dec2hex(%s,%d);" % (lit([vals]), minw)
            else:
                src = "x=dec2base(%s,%d,%d);" % (lit([vals]), base, minw)
            want = canon(texts[0]) if nv == 1 else Ecell(texts)
            case("dec2base", src, {"x": want})
            # inverse: char / cellstr / string forms, mixed case
            shown = [t.lower() if rng.random() < 0.5 else t
                     for t in texts]
            if base == 2:
                inv = "bin2dec"
            elif base == 16:
                inv = "hex2dec"
            else:
                inv = None
            if nv == 1:
                src = ("x=%s(%s);" % (inv, q(shown[0]))) if inv else \
                    "x=base2dec(%s,%d);" % (q(shown[0]), base)
                case("base2dec", src, {"x": E([[float(vals[0])]])})
            else:
                cell = "{" + ";".join(q(t) for t in shown) + "}"
                src = ("x=%s(%s);" % (inv, cell)) if inv else \
                    "x=base2dec(%s,%d);" % (cell, base)
                case("base2dec", src,
                     {"x": E([[float(v)] for v in vals])})
        # ---- integer-typed inputs keep class/width (MATLAB) ----
        for _ in range(40):
            tname = rng.choice(list(TYPES))
            width, signed = TYPES[tname]
            A = grid(rng, width, signed, shape_of(rng))
            B = grid(rng, width, signed, (len(A), len(A[0])))
            op = rng.choice(["bitand", "bitor", "bitxor", "bitcmp",
                             "bitshift"])
            if op == "bitcmp":
                src = "x=bitcmp(%s(%s));" % (tname, lit(A))
                out = [[wrap(~v, width, signed) for v in row]
                       for row in A]
            elif op == "bitshift":
                k = rng.choice([-9, -1, 1, 3, width, width + 2])
                src = "x=bitshift(%s(%s),%d);" % (tname, lit(A), k)
                out = []
                for row in A:
                    r = []
                    for v in row:
                        bits = v & ((1 << width) - 1)
                        if k >= 0:
                            b = (bits << k) & ((1 << width) - 1) \
                                if k < width else 0
                        elif signed:
                            b = (v >> -k) & ((1 << width) - 1)
                        else:
                            b = bits >> -k if -k < width else 0
                        r.append(wrap(b, width, signed))
                    out.append(r)
            else:
                src = "x=%s(%s(%s),%s(%s));" % (op, tname, lit(A),
                                                tname, lit(B))
                out = [[int(v) for v in row]
                       for row in ref_pair(op, A, B, tname)]
            case("typed", src, {"x": E(out, dtype=np.dtype(tname))})
        # ---- logical inputs keep logical class ----
        for _ in range(15):
            A = [[rng.choice([0, 1]) for _ in range(3)]]
            B = [[rng.choice([0, 1]) for _ in range(3)]]
            op = rng.choice(["bitand", "bitor", "bitxor"])
            f = {"bitand": lambda x, y: x & y,
                 "bitor": lambda x, y: x | y,
                 "bitxor": lambda x, y: x ^ y}[op]
            la = "[" + " ".join("true" if v else "false" for v in A[0]) \
                + "]"
            lb = "[" + " ".join("true" if v else "false" for v in B[0]) \
                + "]"
            out = [[bool(f(x, y)) for x, y in zip(A[0], B[0])]]
            case("logical", "x=%s(%s,%s);" % (op, la, lb),
                 {"x": E(out, dtype=bool)})

    # ---- fixed probes: bitmax, precision boundary, arg forms ----
    case("bitmax", "x=bitmax;", {"x": E([[float(2 ** 53)]])})
    for tname, (width, signed) in TYPES.items():
        hi = (1 << (width - 1)) - 1 if signed else (1 << width) - 1
        case("bitmax", "x=bitmax(%s);" % q(tname),
             {"x": E([[hi]], dtype=np.dtype(tname))})
    case("precision", "x=dec2bin(2^64);",
         {"x": canon("1" + "0" * 64)})
    case("precision", "x=bitand(2^64,1);", {"x": E([[0.0]])})
    case("precision", "x=bitcmp(2^64);", {"x": E([[float(2 ** 64)]])})

    # ---- invalid inputs must raise EvalError ----
    for src in [
            "x=bitand(-5,3);", "x=bitand(256,1,'uint8');",
            "x=bitand(-129,1,'int8');", "x=bitand(1.5,1);",
            "x=bitand(NaN,1);", "x=bitand(Inf,1);",
            "x=bitand(5,3,'double');", "x=bitand(5,3,'uint7');",
            "x=bitand(5);", "x=bitand(5,3,4);",
            "x=bitand('a','b');", "x=bitand({5},3);",
            "x=bitand(ones(2,3),ones(3,2));",
            "x=bitshift(8,-1.5);", "x=bitshift(8,NaN);",
            "x=bitshift(-8,-1);", "x=bitshift(8,1,'int7');",
            "x=bitcmp(5,0);", "x=bitcmp(5,65);", "x=bitcmp(5,-1);",
            "x=bitcmp(5,2.5);", "x=bitcmp(5,16,'uint8');",
            "x=bitcmp(5,4,8);", "x=bitcmp(5,'uint8',4);",
            "x=bitcmp(-1);", "x=bitcmp(5,'bogus');",
            "x=bitget(5,0);", "x=bitget(5,65);", "x=bitget(5,9,'uint8');",
            "x=bitget(5,1.5);", "x=bitset(5,0);", "x=bitset(5,65);",
            "x=bitset(5,2,2);", "x=bitset(5,2,-1);",
            "x=bitset(5,2,0.5);",
            "x=dec2bin(-1);", "x=dec2bin(5.5);", "x=dec2bin(NaN);",
            "x=dec2bin(5,0);", "x=dec2bin(5,-1);", "x=dec2bin(5,2.5);",
            "x=dec2hex(-255);", "x=dec2base(10,1);",
            "x=dec2base(10,37);", "x=dec2base(10,2.5);",
            "x=bin2dec('102');", "x=bin2dec('');", "x=bin2dec(101);",
            "x=hex2dec('FG');", "x=hex2dec('');",
            "x=base2dec('10',1);", "x=base2dec('10',37);",
            "x=base2dec('2',2);", "x=base2dec('',10);",
            "x=bitmax('double');", "x=bitmax('bogus');",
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
    print("bitwise fuzz382: %d/%d elements mismatched, %d cases"
          % (bad, total, len(CASES)))
    for s in sorted(by_section):
        print("  %-22s %6d  e.g. %s" % (s, by_section[s],
                                        examples[s][:220]))
    return bad, total


if __name__ == "__main__":
    sys.exit(0 if run()[0] == 0 else 1)
