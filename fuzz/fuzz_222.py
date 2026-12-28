#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 222 (Lane 2): logical / bitwise / integer-class
differential fuzz -- bitand/bitor/bitxor/bitshift/bitcmp/
bitget/bitset (with assumedtype), and/or/xor/not/logical/
true/false and the & | ~ operators, all/any (dim, 'all',
vecdim, empty, NaN), the integer/single class conversions
uint8..uint64/int8..int64/single/cast, intmin/intmax,
isnumeric/isinteger/isfloat, swapbytes/typecast, and
class/isa on typed values.

Reference: the documented MathWorks contract, implemented
independently in this harness with Python integers and
NumPy dtypes (pages read 2026-12-24): double input to the
bit functions is read as uint64 unless an assumedtype
('uint8'..'int64') fixes width and sign, bits past the
width drop on left shift, right shift is arithmetic for
signed assumed types and logical otherwise, bitcmp
complements within n bits (default the full width);
and/or/xor/not treat nonzero (incl. NaN) as true with
implicit expansion; all/any reduce along the first
non-singleton dimension, or dim, or every element for
'all', or the listed dimensions for a vecdim, with
all([])=true and any([])=false; integer conversion
rounds to nearest (ties away from zero), saturates at
the class range, maps NaN to 0 and Inf to the class
extreme, char converts by code point and logical by
0/1; single rounds to float32; cast(x,type) is the same
conversion named by text; intmin/intmax give the class
extremes (int32 when no class is named); isnumeric is
false for logical/char, isinteger true only for integer
classes, isfloat true for single/double; swapbytes
reverses the byte order within each element; typecast
reinterprets the little-endian byte stream (column-major
for vectors) in the new class and errors when the byte
count is not a multiple of the new element size;
class/isa name the actual class of a typed value.

Excluded as unverified: bit-function output class under
assumedtype (values only judged), uint64/int64 magnitudes
past 2^53 (not exact in a double literal), complex input
to integer conversion, cast 'like', bitcmp n wider than
the assumedtype, sparse/table/datetime inputs, option
case variants.
"""
import random
import struct
import sys
from collections import Counter

import numpy as np

import mr

MISM = []
CLASS_N = Counter()
TYPES = {  # name: (width, signed, lo, hi)
    "uint8": (8, False, 0, 255),
    "uint16": (16, False, 0, 65535),
    "uint32": (32, False, 0, 4294967295),
    "uint64": (64, False, 0, 18446744073709551615),
    "int8": (8, True, -128, 127),
    "int16": (16, True, -32768, 32767),
    "int32": (32, True, -2147483648, 2147483647),
    "int64": (64, True, -9223372036854775808,
              9223372036854775807),
}
NP_DTYPE = {"single": "float32", "double": "float64"}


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


def fmt(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float):
        if np.isnan(v):
            return "NaN"
        if np.isinf(v):
            return "Inf" if v > 0 else "-Inf"
        return repr(v)
    return str(v)


def mat(grid):
    return "[" + ";".join(" ".join(fmt(v) for v in row)
                           for row in grid) + "]"


def expect_grid(grid, var="x", dtype=None, shape=None):
    """grid: list of rows; shape and values (and dtype)."""
    if shape is None:
        shape = (len(grid), len(grid[0]) if grid else 0)

    def val(env):
        v = env[var]
        if type(v) is not np.ndarray:
            return f"not numeric: {v!r}"
        if v.shape != shape:
            return f"shape {v.shape} != {shape}, {v.tolist()!r}"
        if dtype is not None and v.dtype.name != dtype:
            return (f"dtype {v.dtype.name} != {dtype}, "
                    f"{v.tolist()!r} != {grid!r}")
        got = v.tolist()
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


def expect_text(text, var="x"):
    def val(env):
        v = env[var]
        got = v.data[0][0] if isinstance(v, mr.StringArray) \
            and v.size == 1 else v
        return None if got == text else f"{got!r} != {text!r}"
    return val


def signed_of(bits, width, signed):
    bits &= (1 << width) - 1
    if signed and bits >= (1 << (width - 1)):
        bits -= 1 << width
    return float(bits)


def rand_grid(rng, shape, lo, hi):
    return [[rng.randint(lo, hi) for _ in range(shape[1])]
            for _ in range(shape[0])]


def bcast_pair(rng, lo, hi):
    shapes = [((1, 1), (2, 3)), ((2, 3), (1, 1)),
              ((1, 3), (2, 3)), ((2, 1), (2, 3)),
              ((2, 3), (2, 3)), ((1, 1), (1, 1)),
              ((3, 1), (1, 4)), ((1, 4), (3, 1))]
    sa, sb = rng.choice(shapes)
    return rand_grid(rng, sa, lo, hi), rand_grid(rng, sb, lo, hi)


def bcast_apply(a, b, fn):
    A = np.array(a, dtype=object)
    B = np.array(b, dtype=object)
    A, B = np.broadcast_arrays(A, B)
    return [[fn(int(A[i, j]), int(B[i, j]))
             for j in range(A.shape[1])]
            for i in range(A.shape[0])]


def fuzz(seed):
    rng = random.Random(seed)

    # 1. bitand/bitor/bitxor, assumedtype + broadcast (260)
    for _ in range(260):
        fn = rng.choice(["bitand", "bitor", "bitxor"])
        op = {"bitand": lambda x, y: x & y,
              "bitor": lambda x, y: x | y,
              "bitxor": lambda x, y: x ^ y}[fn]
        if rng.random() < 0.5:
            a, b = bcast_pair(rng, 0, 2 ** 31)
            src = f"x={fn}({mat(a)},{mat(b)});"
            exp = bcast_apply(a, b, op)
        else:
            tname = rng.choice(list(TYPES))
            width, signed, lo, hi = TYPES[tname]
            lo = max(lo, -100000)
            hi = min(hi, 100000)
            a, b = bcast_pair(rng, lo, hi)
            src = f"x={fn}({mat(a)},{mat(b)},'{tname}');"
            mask = (1 << width) - 1
            exp = bcast_apply(
                a, b, lambda x, y: signed_of(
                    op(x & mask, y & mask), width, signed))
        check("bit_pair", src, expect_grid(exp))

    # 2. bitshift (200)
    for _ in range(200):
        if rng.random() < 0.5:
            a = rand_grid(rng, rng.choice([(1, 1), (1, 3),
                                           (2, 2)]), 0, 100000)
            k = rng.randint(-20, 20)
            src = f"x=bitshift({mat(a)},{k});"
            exp = [[float((v << k) & (2 ** 64 - 1))
                    if k >= 0 else float(v >> -k)
                    for v in row] for row in a]
            # keep float-exact: left shifts of big values
            # past 2^53 are judged through the same float
            # rounding the reference applies above
        else:
            tname = rng.choice(list(TYPES))
            width, signed, lo, hi = TYPES[tname]
            a = rand_grid(rng, (1, 3), max(lo, -1000),
                          min(hi, 1000))
            k = rng.randint(-width - 2, width + 2)
            src = f"x=bitshift({mat(a)},{k},'{tname}');"
            mask = (1 << width) - 1
            exp = []
            for row in a:
                erow = []
                for v in row:
                    bits = v & mask
                    if k >= 0:
                        bits = (bits << k) & mask \
                            if k < width else 0
                    elif signed:
                        bits = (v >> -k) & mask
                    else:
                        bits = bits >> -k if -k < width else 0
                    erow.append(signed_of(bits, width, signed))
                exp.append(erow)
        check("bitshift", src, expect_grid(exp))

    # 3. bitcmp forms (160)
    for _ in range(160):
        form = rng.randrange(4)
        if form == 0:
            v = rng.randint(0, 100000)
            src = f"x=bitcmp({v});"
            exp = [[float((~v) & (2 ** 64 - 1))]]
        elif form == 1:
            v = rng.randint(0, 255)
            n = rng.randint(1, 16)
            src = f"x=bitcmp({v},{n});"
            exp = [[float((~v) & ((1 << n) - 1))]]
        elif form == 2:
            tname = rng.choice(list(TYPES))
            width, signed, lo, hi = TYPES[tname]
            v = rng.randint(max(lo, -1000), min(hi, 1000))
            src = f"x=bitcmp({v},'{tname}');"
            exp = [[signed_of(~(v & ((1 << width) - 1)),
                              width, signed)]]
        else:
            tname = rng.choice(["uint8", "int16", "uint32"])
            width, signed, lo, hi = TYPES[tname]
            v = rng.randint(max(lo, 0), min(hi, 255))
            n = rng.randint(1, width)
            src = f"x=bitcmp({v},{n},'{tname}');"
            exp = [[signed_of((~v) & ((1 << n) - 1),
                              width, signed)]]
        check("bitcmp", src, expect_grid(exp))

    # 4. bitget/bitset (220)
    for _ in range(220):
        tname = rng.choice([None] + list(TYPES))
        width, signed, lo, hi = TYPES[tname] if tname \
            else (64, False, 0, 2 ** 31)
        a = rand_grid(rng, rng.choice([(1, 1), (1, 3), (2, 2)]),
                      max(lo, -100000), min(hi, 100000))
        pos = rng.randint(1, width)
        tail = f",'{tname}'" if tname else ""
        mask = (1 << width) - 1
        if rng.random() < 0.5:
            src = f"x=bitget({mat(a)},{pos}{tail});"
            exp = [[float(((v & mask) >> (pos - 1)) & 1)
                    for v in row] for row in a]
        else:
            val = rng.choice([0, 1, None])
            src = (f"x=bitset({mat(a)},{pos}"
                   + (f",{val}" if val is not None else "")
                   + f"{tail});")
            vv = 1 if val is None else val
            exp = [[signed_of(
                ((v & mask) | (1 << (pos - 1))) if vv
                else ((v & mask) & ~(1 << (pos - 1))),
                width, signed) for v in row] for row in a]
        check("bitget_set", src, expect_grid(exp))

    # 5. logical family + operators (200)
    for _ in range(200):
        mode = rng.randrange(5)
        vals = [0, 1, 2, -1, 0.5, float("nan"), float("inf")]
        if mode == 0:
            fn = rng.choice(["and", "or", "xor"])
            a, b = bcast_pair(rng, 0, 2)
            a = [[rng.choice(vals) for _ in row] for row in a]
            b = [[rng.choice(vals) for _ in row] for row in b]
            src = f"x={fn}({mat(a)},{mat(b)});"
            op = {"and": lambda x, y: x and y,
                  "or": lambda x, y: x or y,
                  "xor": lambda x, y: x != y}[fn]
            exp = bcast_apply(
                [[1 if v != 0 else 0 for v in row] for row in a],
                [[1 if v != 0 else 0 for v in row] for row in b],
                lambda x, y: bool(op(bool(x), bool(y))))
            check("logical_pair", src, expect_grid(exp))
        elif mode == 1:
            a = [[rng.choice(vals) for _ in range(3)]]
            form = rng.choice(["not({})", "~{}"])
            src = "x=" + form.format(mat(a)) + ";"
            check("logical_not", src,
                  expect_grid([[v == 0 for v in a[0]]]))
        elif mode == 2:
            a = [[rng.choice([0, 1, 2, -3, 0.5,
                              float("inf")]) for _ in range(3)],
                 [rng.choice([0, 1]) for _ in range(3)]]
            src = f"x=logical({mat(a)});"
            check("logical_conv", src, expect_grid(
                [[v != 0 for v in row] for row in a]))
        elif mode == 3:
            fn = rng.choice(["true", "false"])
            form = rng.randrange(3)
            shape = None
            if form == 0:
                m, n = rng.randint(0, 3), rng.randint(0, 3)
                src = f"x={fn}({m},{n});"
                exp = [[fn == "true"] * n for _ in range(m)]
                shape = (m, n)
            elif form == 1:
                m, n = rng.randint(1, 3), rng.randint(1, 3)
                src = f"x={fn}([{m} {n}]);"
                exp = [[fn == "true"] * n for _ in range(m)]
            else:
                src = f"x={fn};"
                exp = [[fn == "true"]]
            check("true_false", src,
                  expect_grid(exp, shape=shape))
        else:
            a = [rng.choice([0, 1, 2]) for _ in range(3)]
            b = [rng.choice([0, 1, 2]) for _ in range(3)]
            op = rng.choice(["&", "|"])
            src = f"x={mat([a])}{op}{mat([b])};"
            exp = [[bool(x != 0 and y != 0) if op == "&"
                    else bool(x != 0 or y != 0)
                    for x, y in zip(a, b)]]
            check("logical_ops", src, expect_grid(exp))

    # 6. all/any (240)
    for _ in range(240):
        fn = rng.choice(["all", "any"])
        red = np.all if fn == "all" else np.any
        mode = rng.randrange(6)
        if mode == 0:      # default dim, matrix/vector/scalar
            shape = rng.choice([(1, 1), (1, 4), (4, 1), (2, 3),
                                (3, 2)])
            a = [[rng.choice([0, 1, 2, float("nan")])
                  for _ in range(shape[1])]
                 for _ in range(shape[0])]
            src = f"x={fn}({mat(a)});"
            arr = np.array(a, dtype=float) != 0
            axis = next((k for k, d in enumerate(shape)
                         if d > 1), None)
            exp = [[bool(red(arr))]] if axis is None else \
                red(arr, axis=axis, keepdims=True).tolist()
            check("all_any_default", src, expect_grid(exp))
        elif mode == 1:    # explicit dim incl. past ndims
            a = rand_grid(rng, (2, 3), 0, 1)
            dim = rng.choice([1, 2, 3])
            src = f"x={fn}({mat(a)},{dim});"
            arr = np.array(a) != 0
            exp = arr.tolist() if dim > 2 else \
                red(arr, axis=dim - 1, keepdims=True).tolist()
            check("all_any_dim", src, expect_grid(exp))
        elif mode == 2:    # 'all'
            a = rand_grid(rng, (2, 3), 0, 1)
            src = f"x={fn}({mat(a)},'all');"
            check("all_any_all", src, expect_grid(
                [[bool(red(np.array(a) != 0))]]))
        elif mode == 3:    # vecdim
            a = rand_grid(rng, (2, 3), 0, 1)
            src = f"x={fn}({mat(a)},[1 2]);"
            check("all_any_vecdim", src, expect_grid(
                [[bool(red(np.array(a) != 0))]]))
        elif mode == 4:    # empty shapes
            form = rng.choice(["[]", "zeros(0,3)", "zeros(3,0)",
                               "zeros(0,0)"])
            src = f"x={fn}({form});"
            empty_val = fn == "all"
            exp = {"[]": [[empty_val]],
                   "zeros(0,3)": [[empty_val] * 3],
                   "zeros(3,0)": [[]],
                   "zeros(0,0)": [[empty_val]]}[form]
            check("all_any_empty", src, expect_grid(exp))
        else:              # 3-D default + dim
            a = np.random.RandomState(rng.randrange(10 ** 6)) \
                .randint(0, 2, size=(2, 2, 2))
            lit = "cat(3," + mat(a[:, :, 0].tolist()) + "," \
                + mat(a[:, :, 1].tolist()) + ")"
            dim = rng.choice([None, 1, 2, 3])
            src = f"x={fn}({lit}" + (f",{dim}" if dim else "") \
                + ");"
            axis = 0 if dim is None else dim - 1
            exp3 = red(a != 0, axis=axis, keepdims=True)
            # judge through a reshape to a row in the source;
            # MATLAB reshape flattens column-major
            src = (f"y={fn}({lit}"
                   + (f",{dim}" if dim else "")
                   + "); x=reshape(y,1,numel(y));")
            check("all_any_3d", src, expect_grid(
                [exp3.ravel(order="F").tolist()]))

    # 7. integer/single class conversions + predicates (300)
    for _ in range(300):
        mode = rng.randrange(6)
        if mode in (0, 1):     # direct class conversion
            tname = rng.choice(list(TYPES) + ["single"])
            vals = [rng.choice([0, 1, -1, 2.5, -2.5, 3.4, 3.6,
                                127.5, 255.5, 300, -300, 70000,
                                float("nan"), float("inf"),
                                float("-inf"), 0.1, -0.4])
                    for _ in range(3)]
            src = f"x={tname}({mat([vals])});"
            if tname == "single":
                exp = [[float(np.float32(v)) for v in vals]]
                dt = "float32"
            else:
                width, signed, lo, hi = TYPES[tname]
                exp = [[0 if np.isnan(v) else
                        min(hi, max(lo, int(
                            np.sign(v) *
                            np.floor(abs(v) + 0.5))
                            if np.isfinite(v)
                            else (hi if v > 0 else lo)))
                        for v in vals]]
                dt = tname
            check("int_cast", src, expect_grid(exp, dtype=dt))
        elif mode == 2:        # cast(x, type)
            tname = rng.choice(list(TYPES) + ["single",
                                              "double",
                                              "logical"])
            vals = [rng.choice([0, 1, 2.5, 300, -5, 0.1])
                    for _ in range(2)]
            src = f"x=cast({mat([vals])},'{tname}');"
            if tname == "logical":
                exp, dt = [[v != 0 for v in vals]], "bool"
            elif tname in NP_DTYPE:
                dt = NP_DTYPE[tname]
                exp = [[float(np.dtype(dt).type(v))
                        for v in vals]]
            else:
                width, signed, lo, hi = TYPES[tname]
                exp = [[min(hi, max(
                    lo, int(np.sign(v)
                            * np.floor(abs(v) + 0.5))))
                    for v in vals]]
                dt = tname
            check("cast", src, expect_grid(exp, dtype=dt))
        elif mode == 3:        # char/logical input, intmin/max
            form = rng.randrange(3)
            if form == 0:
                tname = rng.choice(list(TYPES))
                ch = rng.choice(["A", "a", "0", "z"])
                src = f"x={tname}('{ch}');"
                width, signed, lo, hi = TYPES[tname]
                exp = [[float(min(hi, max(lo, ord(ch))))]]
                check("int_cast_char", src,
                      expect_grid(exp, dtype=tname))
            elif form == 1:
                tname = rng.choice(list(TYPES))
                src = f"x={tname}(true);"
                check("int_cast_char", src,
                      expect_grid([[1.0]], dtype=tname))
            else:
                fn = rng.choice(["intmin", "intmax"])
                if rng.random() < 0.3:
                    src = f"x={fn};"
                    exp = [[float(TYPES["int32"][2]
                                   if fn == "intmin"
                                   else TYPES["int32"][3])]]
                else:
                    tname = rng.choice(list(TYPES))
                    src = f"x={fn}('{tname}');"
                    # exact int, not float: int64/uint64
                    # extremes pass 2^53 and float() would
                    # judge the correct typed value wrong
                    exp = [[TYPES[tname][2]
                            if fn == "intmin"
                            else TYPES[tname][3]]]
                check("intmin_max", src, expect_grid(exp))
        elif mode == 4:        # isnumeric/isinteger/isfloat
            fn = rng.choice(["isnumeric", "isinteger",
                             "isfloat"])
            arg, kind = rng.choice([
                ("1", "double"), ("[1 2]", "double"),
                ("true", "logical"), ("'a'", "char"),
                ("uint8(1)", "uint8"), ("int16(1)", "int16"),
                ("single(1)", "single"), ('"a"', "string"),
                ("{1}", "cell")])
            src = f"x={fn}({arg});"
            exp = {"isnumeric": kind in TYPES or kind in
                   ("double", "single"),
                   "isinteger": kind in TYPES,
                   "isfloat": kind in ("double", "single")}[fn]
            check("class_predicates", src,
                  expect_grid([[exp]]))
        else:                  # swapbytes / typecast
            if rng.random() < 0.5:
                tname = rng.choice(["uint16", "uint32",
                                    "int16", "int32", "uint8"])
                width, signed, lo, hi = TYPES[tname]
                v = rng.randint(max(lo, 0), min(hi, 100000))
                src = f"x=swapbytes({tname}({v}));"
                raw = v.to_bytes(width // 8, "little",
                                 signed=signed)
                exp = [[float(int.from_bytes(
                    raw[::-1], "little", signed=signed))]]
                check("swapbytes", src,
                      expect_grid(exp, dtype=tname))
            else:
                form = rng.randrange(3)
                if form == 0:
                    bs = [rng.randint(0, 255) for _ in range(4)]
                    src = (f"x=typecast(uint8({mat([bs])}),"
                           f"'uint32');")
                    exp = [[float(int.from_bytes(
                        bytes(bs), "little"))]]
                    dt = "uint32"
                elif form == 1:
                    v = rng.choice([1, 2, 0.5, -1.5])
                    src = f"x=typecast({fmt(float(v))},'uint8');"
                    exp = [[float(b) for b in
                            struct.pack("<d", float(v))]]
                    dt = "uint8"
                else:
                    bs = [rng.randint(0, 255) for _ in range(8)]
                    src = (f"x=typecast(uint8({mat([bs])}),"
                           f"'double');")
                    exp = [[struct.unpack("<d", bytes(bs))[0]]]
                    dt = "float64"
                check("typecast", src, expect_grid(exp, dtype=dt))

    # 8. class/isa on typed values (80)
    for _ in range(80):
        tname = rng.choice(list(TYPES) + ["single", "double",
                                          "logical"])
        arg = {"double": "1", "logical": "true"}.get(
            tname, f"{tname}(1)")
        if rng.random() < 0.5:
            check("class_isa", f"x=class({arg});",
                  expect_text(tname))
        else:
            other = rng.choice(list(TYPES) + ["single",
                                              "double",
                                              "logical",
                                              "numeric"])
            exp = other == tname or (other == "numeric"
                                     and tname != "logical")
            check("class_isa", f"x=isa({arg},'{other}');",
                  expect_grid([[exp]]))

    # 9. error contract (120)
    bad = [
        "x=bitand(6.5,3);",
        "x=bitand(NaN,3);",
        "x=bitand(256,1,'uint8');",
        "x=bitand(-1,1,'uint8');",
        "x=bitand(1,2,'bogus');",
        "x=bitget(6,0);",
        "x=bitget(6,9,'uint8');",
        "x=bitset(5,2,2);",
        "x=bitcmp(5,0);",
        "x=bitcmp(5,65);",
        "x=bitshift(1,1.5);",
        "x=all([1 2],0);",
        "x=all([1 2],'bogus');",
        "x=any([1 2],-1);",
        "x=logical(NaN);",
        "x=and([1 2],[1 2 3]);",
        "x=uint8(1,2);",
        "x=cast(1,'bogus');",
        "x=intmin('bogus');",
        "x=intmax('bogus');",
        "x=swapbytes('a');",
        "x=typecast(uint8([1 2 3]),'uint16');",
        "x=typecast(1,'bogus');",
        "x=isnumeric();",
    ]
    for i in range(120):
        expect_error("errors", bad[i % len(bad)])


def main():
    seeds = [int(s) for s in sys.argv[1:]] or [222222, 2718, 42]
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
