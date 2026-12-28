#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 674 Fixed-Point Designer core (Lane 2).

Candidates measured first: Simulink simulation had sim present
and only dotted SimulationInput/SimulationOutput absent;
MATLAB Coder, Simulink Test, Requirements Toolbox and System
Composer are almost all dotted names (coder.typeof,
sltest.harness.create, slreq.new, systemcomposer.createModel)
and dotted calls do not reach BUILTINS in this engine; HDL
Coder had 15 simple documented names; Fixed-Point Designer
had 24 simple documented names absent and was taken (builtins
5291 at lane start, parallel lanes shift the total; this file
adds exactly 24).  Contracts from the official MathWorks
Fixed-Point Designer function list and each name's page:
accumpos/accumneg in the type of a, b cast to it, default
Floor/Wrap, RoundingMethod/OverflowAction forms; bitconcat
unsigned with summed WordLength and FractionLength 0;
cast64BitFiToInt/castFiToInt only for fraction-length-0 fi of
integer-equivalent length, otherwise the input unchanged;
castIntToFi same sign/length, FractionLength 0; ceilDiv/
fixDiv/floorDiv/nearestDiv quotient rounded to an integer in
the named direction; divide(T,a,b) element-wise with output
numerictype T; mpy/sub fimath operations, output without
local fimath; fixdt signed/word-length forms incl. slope-bias
and name strings; fixptbestexp/fixptbestprec best exponent /
maximum precision; isdouble; ispropequal on fi properties;
reinterpretcast(a,T) same WordLength, underlying data
unchanged; cordicsigmoid in [0,1], fi output signed, same
WordLength, FractionLength WordLength-2; copyobj independent
quantizer copy; denormalmax/denormalmin of a float quantizer.
Seeded fuzz (three seeds) against an independent pure-Python
stored-integer reference.  Twelve undocumented wrong-case
names rejected.  Deviations D1-D8 in fuzz674-fa.md; step 677
removed the D2/D4/D6 pins (documented contract now passes),
adjusted D5/D7 pins to the documented contract, and left
D1/D3 pinned expectedFailure.  Basket unchanged.
"""
import math
import unittest

import numpy as np

import mr

NAMES = ("accumpos accumneg bitconcat bitreplicate "
         "cast64BitFiToInt castFiToInt castIntToFi ceilDiv "
         "fixDiv floorDiv nearestDiv divide mpy sub fixdt "
         "fixptbestexp fixptbestprec isdouble ispropequal "
         "reinterpretcast cordicsigmoid copyobj denormalmax "
         "denormalmin").split()
REJECTED = ("accumPos accumNeg bitConcat bitReplicate "
            "ceildiv fixdiv floordiv nearestdiv isDouble "
            "isPropEqual reinterpretCast cordicSigmoid").split()


def env(src):
    return mr.run_source(src).env


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


def mat(a):
    a = np.asarray(a, dtype=float)
    if a.ndim == 1:
        a = a.reshape(1, -1)
    return "[" + ";".join(
        " ".join(repr(float(x)) for x in row)
        for row in a) + "]"


# ---- independent stored-integer reference ----
def ref_round(x, mode):
    if mode == "Floor":
        return math.floor(x)
    if mode == "Ceiling":
        return math.ceil(x)
    if mode == "Zero":
        return math.trunc(x)
    if mode == "Nearest":
        return math.floor(x + 0.5)
    if mode == "Round":
        return math.copysign(math.floor(abs(x) + 0.5), x)
    if mode == "Convergent":
        return round(x)
    raise AssertionError(mode)


def ref_quantize(v, signed, wl, fl, rounding="Nearest",
                 overflow="Saturate"):
    q = ref_round(v / 2.0 ** (-fl), rounding)
    lo = -(2 ** (wl - 1)) if signed else 0
    hi = (2 ** (wl - 1) - 1) if signed else (2 ** wl - 1)
    if overflow == "Wrap":
        q = (q - lo) % (2 ** wl) + lo
    else:
        q = min(max(q, lo), hi)
    return q * 2.0 ** (-fl)


def ref_best_fl(vmax, vmin, signed, wl):
    for fl in range(256, -257, -1):
        step = 2.0 ** (-fl)
        if signed:
            hi = 2 ** (wl - 1) * step - step
            lo = -(2 ** (wl - 1)) * step
        else:
            hi = 2 ** wl * step - step
            lo = 0.0
        if vmin >= lo and vmax <= hi:
            return fl
    raise AssertionError("no fit")


class TestFuzz674(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NAMES), 24)
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        self.assertEqual(len(REJECTED), 12)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS)

    def test_help_examples_run(self):
        for n in NAMES:
            ex = [l for l in mr.BUILTIN_HELP[n].splitlines()
                  if l.startswith("مثال:")]
            self.assertEqual(len(ex), 1, n)
            e = env(ex[0][len("مثال:"):].strip())
            self.assertIn("s", e, n)

    def test_documented_examples(self):
        # official reinterpretcast example: [-1 pi/4] -> [128 101]
        e = env("a=fi([-1 pi/4],1,8,7); "
                "T=numerictype(0,8,0); "
                "c=reinterpretcast(a,T); s=double(c);")
        np.testing.assert_allclose(get(e).ravel(), [128, 101])
        # official bitconcat example: 0101 ++ 1010 = 90
        e = env("a=fi(5,0,4,0); b=fi(10,0,4,0); "
                "y=bitconcat(a,b); s=[double(y) y.WordLength "
                "y.FractionLength y.Signed];")
        np.testing.assert_allclose(get(e).ravel(), [90, 8, 0, 0])
        # official castFiToInt example: fi(25,1,16,0) -> int16
        e = env("u=fi(25,1,16,0); "
                "s=[double(castFiToInt(u)) "
                "strcmp(class(castFiToInt(u)),'int16')];")
        np.testing.assert_allclose(get(e).ravel(), [25, 1])
        # fraction length nonzero: input unchanged
        e = env("u=fi(25,1,16,2); y=castFiToInt(u); "
                "s=strcmp(class(y),'fi');")
        np.testing.assert_allclose(get(e).ravel(), [1])
        # accumpos default Floor/Wrap wraps past the top
        e = env("a=fi(7,1,8,4); b=fi(2,1,8,4); "
                "c=accumpos(a,b); s=double(c);")
        np.testing.assert_allclose(get(e).ravel(), [-7])
        # accumpos Saturate form
        e = env("a=fi(7,1,8,4); b=fi(2,1,8,4); "
                "c=accumpos(a,b,'Nearest','Saturate'); "
                "s=double(c);")
        np.testing.assert_allclose(get(e).ravel(), [7.9375])
        # fixdt forms: binary point, slope-bias, name string
        e = env("t=fixdt(1,16,2); s=[t.Signed t.WordLength "
                "t.FractionLength];")
        np.testing.assert_allclose(get(e).ravel(), [1, 16, 2])
        e = env("t=fixdt(1,16,0.25,4); s=[t.Slope t.Bias];")
        np.testing.assert_allclose(get(e).ravel(), [0.25, 4])
        e = env("t=fixdt('ufix8_en3'); s=[t.Signed "
                "t.WordLength t.FractionLength];")
        np.testing.assert_allclose(get(e).ravel(), [0, 8, 3])
        # denormal bounds of an [8 3] float quantizer
        e = env("q=quantizer('float',[8 3]); "
                "s=[denormalmin(q) denormalmax(q)];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [0.015625, 0.234375])
        # best exponent/precision for pi in 16 bits
        e = env("s=[fixptbestexp(3.14159,1,16) "
                "fixptbestprec(3.14159,1,16)];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [-13, 2.0 ** -13])
        # mpy/sub SpecifyPrecision word/fraction lengths
        e = env("F=fimath('ProductMode','SpecifyPrecision',"
                "'ProductWordLength',12,"
                "'ProductFractionLength',8); "
                "c=mpy(F,fi(1.5,1,8,4),fi(2,1,8,4)); "
                "s=[double(c) c.WordLength c.FractionLength];")
        np.testing.assert_allclose(get(e).ravel(), [3, 12, 8])
        e = env("F=fimath('SumMode','SpecifyPrecision',"
                "'SumWordLength',10,'SumFractionLength',6); "
                "c=sub(F,fi(1.5,1,8,4),fi(0.5,1,8,4)); "
                "s=[double(c) c.WordLength c.FractionLength];")
        np.testing.assert_allclose(get(e).ravel(), [1, 10, 6])
        # cordicsigmoid fi output type
        e = env("x=fi(1,1,8,6); y=cordicsigmoid(x); "
                "s=[y.WordLength y.FractionLength y.Signed];")
        np.testing.assert_allclose(get(e).ravel(), [8, 6, 1])

    def test_fuzz_three_seeds(self):
        cases = elements = mismatches = 0

        def check(got, want):
            nonlocal elements, mismatches
            got = np.asarray(got, dtype=float).ravel()
            want = np.asarray(want, dtype=float).ravel()
            elements += want.size
            if got.shape != want.shape or not np.allclose(
                    got, want, rtol=0, atol=1e-12):
                mismatches += 1

        for seed in (674, 1674, 2674):
            rng = np.random.default_rng(seed)
            for _ in range(14):
                cases += 1
                signed = int(rng.integers(0, 2))
                wl = int(rng.choice([8, 12, 16]))
                fl = int(rng.integers(0, wl))
                lo = -(2 ** (wl - 1)) if signed else 0
                hi = (2 ** (wl - 1) - 1) if signed \
                    else (2 ** wl - 1)
                qa = rng.integers(lo, hi + 1, size=(3, 4))
                qb = rng.integers(lo, hi + 1, size=(3, 4))
                av = qa * 2.0 ** (-fl)
                bv = qb * 2.0 ** (-fl)
                sign = 1 if rng.random() < 0.5 else -1
                name = "accumpos" if sign > 0 else "accumneg"
                e = env(
                    f"a=fi({mat(av)},{signed},{wl},{fl}); "
                    f"b=fi({mat(bv)},{signed},{wl},{fl}); "
                    f"c={name}(a,b); s=double(c);")
                want = [ref_quantize(v, signed, wl, fl,
                                     "Floor", "Wrap")
                        for v in (av + sign * bv).ravel()]
                check(get(e), want)
            for _ in range(10):
                cases += 1
                w1, w2 = (int(rng.integers(2, 17))
                          for _ in range(2))
                q1 = int(rng.integers(0, 2 ** w1))
                q2 = int(rng.integers(0, 2 ** w2))
                n = int(rng.integers(1, 4))
                e = env(
                    f"a=fi({q1},0,{w1},0); b=fi({q2},0,{w2},0); "
                    "y=bitconcat(a,b); z=bitreplicate(a,"
                    f"{n}); s=[double(y) double(z) "
                    "y.WordLength z.WordLength];")
                rep = 0
                for _i in range(n):
                    rep = rep * 2 ** w1 + q1
                check(get(e), [q1 * 2 ** w2 + q2, rep,
                               w1 + w2, w1 * n])
            for _ in range(12):
                cases += 1
                a = rng.integers(-500, 501, size=8)
                b = rng.choice([-7, -3, -2, 2, 3, 7, 11],
                               size=8)
                e = env(
                    f"a={mat(a)}; b={mat(b)}; "
                    "s=[ceilDiv(a,b); fixDiv(a,b); "
                    "floorDiv(a,b); nearestDiv(a,b)];")
                want = []
                for mode in ("Ceiling", "Zero", "Floor",
                             "Nearest"):
                    want += [ref_round(x / y, mode)
                             for x, y in zip(a, b)]
                check(get(e), want)
            for _ in range(10):
                cases += 1
                twl = int(rng.choice([12, 16, 24]))
                tfl = int(rng.integers(0, twl))
                av = rng.integers(-64, 65, size=(2, 3)) / 8.0
                bv = rng.choice([-4, -2, -1, 1, 2, 4],
                                size=(2, 3)) / 2.0
                e = env(
                    f"T=numerictype(1,{twl},{tfl}); "
                    f"c=divide(T,{mat(av)},{mat(bv)}); "
                    "s=double(c);")
                want = [ref_quantize(v, 1, twl, tfl)
                        for v in (av / bv).ravel()]
                check(get(e), want)
            for _ in range(12):
                cases += 1
                wl = int(rng.choice([8, 12]))
                fl = int(rng.integers(1, wl))
                qa = rng.integers(-(2 ** (wl - 2)),
                                  2 ** (wl - 2), size=(2, 3))
                qb = rng.integers(-(2 ** (wl - 2)),
                                  2 ** (wl - 2), size=(2, 3))
                av = qa * 2.0 ** (-fl)
                bv = qb * 2.0 ** (-fl)
                e = env(
                    "F=fimath(); "
                    f"a=fi({mat(av)},1,{wl},{fl}); "
                    f"b=fi({mat(bv)},1,{wl},{fl}); "
                    "p=mpy(F,a,b); d=sub(F,a,b); "
                    "pv=double(p); dv=double(d); "
                    "s=[pv(:)' dv(:)' p.WordLength "
                    "p.FractionLength d.WordLength "
                    "d.FractionLength];")
                prod = [ref_quantize(v, 1, 2 * wl, 2 * fl)
                        for v in (av * bv).T.ravel()]
                diff_wl = wl + 1
                diff = [ref_quantize(v, 1, diff_wl, fl)
                        for v in (av - bv).T.ravel()]
                check(get(e), prod + diff +
                      [2 * wl, 2 * fl, diff_wl, fl])
            for _ in range(10):
                cases += 1
                wl = int(rng.choice([8, 16]))
                fl = int(rng.integers(0, wl))
                q = rng.integers(-(2 ** (wl - 1)),
                                 2 ** (wl - 1), size=6)
                av = q * 2.0 ** (-fl)
                e = env(
                    f"a=fi({mat(av)},1,{wl},{fl}); "
                    f"T=numerictype(0,{wl},0); "
                    "c=reinterpretcast(a,T); s=double(c);")
                check(get(e), np.mod(q, 2 ** wl))
            for _ in range(10):
                cases += 1
                x = rng.uniform(-8, 8, size=8)
                e = env(f"s=cordicsigmoid({mat(x)});")
                check(get(e), 1.0 / (1.0 + np.exp(-x)))
                wl = int(rng.choice([8, 12, 16]))
                q = rng.integers(-(2 ** (wl - 3)),
                                 2 ** (wl - 3), size=6)
                xv = q * 2.0 ** (-(wl - 2))
                e = env(
                    f"x=fi({mat(xv)},1,{wl},{wl - 2}); "
                    "y=cordicsigmoid(x); s=double(y);")
                want = [ref_quantize(
                    1.0 / (1.0 + math.exp(-v)), 1, wl, wl - 2)
                    for v in xv]
                check(get(e), want)
            for _ in range(10):
                cases += 1
                v = float(rng.uniform(-100, 100))
                if v == 0:
                    v = 1.0
                wl = int(rng.choice([8, 16, 24, 32]))
                e = env(
                    f"s=[fixptbestexp({v!r},1,{wl}) "
                    f"fixptbestprec({v!r},1,{wl})];")
                fl = ref_best_fl(v, v, 1, wl)
                check(get(e), [-fl, 2.0 ** (-fl)])
            for _ in range(8):
                cases += 1
                wl = int(rng.choice([8, 16, 32]))
                exp_len = int(rng.integers(2, wl - 1))
                e = env(
                    f"q=quantizer('float',[{wl} {exp_len}]); "
                    "s=[denormalmin(q) denormalmax(q)];")
                frac = wl - 1 - exp_len
                emin = 1 - (2 ** (exp_len - 1) - 1)
                check(get(e), [2.0 ** (emin - frac),
                               (1 - 2.0 ** (-frac))
                               * 2.0 ** emin])
            for _ in range(8):
                cases += 1
                v = int(rng.integers(-30000, 30001))
                e = env(
                    f"y=castIntToFi(int16({v})); "
                    "s=[double(y) "
                    "double(castFiToInt(y)) y.WordLength "
                    "strcmp(class(castFiToInt(y)),'int16') "
                    "isdouble(y) ispropequal(y,y)];")
                check(get(e), [v, v, 16, 1, 0, 1])
        print(f"fuzz674 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)

    # D1: CORDIC table approximation is not bit-exact here;
    # the exact sigmoid is quantized instead.
    @unittest.expectedFailure
    def test_d1_cordic_bit_exact(self):
        e = env("s=cordicsigmoid(1);")
        exact = 1.0 / (1.0 + math.exp(-1.0))
        self.assertNotEqual(float(get(e).ravel()[0]), exact)

    # D2 closed at step 677: documented (value,TotalBits,
    # IsSigned) and (value,FixPtDataType) forms; pin removed.
    def test_d2_bestexp_other_forms(self):
        e = env("T=numerictype(1,16,13); "
                "s=fixptbestexp(3.14159,T);")
        self.assertEqual(float(get(e).ravel()[0]), -13)

    # D3: *Div output type for fi input is a guess (fi with
    # FractionLength 0); documented pages read did not pin it.
    @unittest.expectedFailure
    def test_d3_div_output_type(self):
        e = env("a=fi(7,1,8,4); b=fi(2,1,8,4); "
                "y=ceilDiv(a,b); s=strcmp(class(y),'double');")
        self.assertEqual(float(get(e).ravel()[0]), 1)

    # D4 half-closed at step 677: bitconcat/bitreplicate to
    # WordLength 128 exact; pin removed (mpy/sub still refuse).
    def test_d4_wordlength_over_64(self):
        e = env("a=fi(1,0,40,0); b=fi(2,0,40,0); "
                "y=bitconcat(a,b); s=y.WordLength;")
        self.assertEqual(float(get(e).ravel()[0]), 80)

    # D5 half-closed at step 677: second output returned;
    # pin adjusted to the documented contract (ufix8 -> 0,
    # scaled-double name -> 1; 'double' is not scaled double).
    def test_d5_fixdt_second_output(self):
        e = env("[t,isd]=fixdt('ufix8'); s=isd;")
        self.assertEqual(float(get(e).ravel()[0]), 0)
        e = env("[t,isd]=fixdt('flts16_En14'); s=isd;")
        self.assertEqual(float(get(e).ravel()[0]), 1)

    # D6 half-closed at step 677: fixed quantizer errors;
    # pin removed.
    def test_d6_denormal_fixed(self):
        with self.assertRaises(Exception):
            env("q=quantizer('fixed',[8 4]); "
                "s=denormalmin(q);")

    # D7 half-closed at step 677: fimath-object form is not
    # documented syntax; pin adjusted to the documented
    # string form plus explicit rejection of the guess form.
    def test_d7_accum_fimath_form(self):
        e = env("a=fi(1.25,1,8,4); b=fi(0.5,1,8,4); "
                "c=accumpos(a,b,'Floor','Wrap'); "
                "s=double(c);")
        self.assertEqual(float(get(e).ravel()[0]), 1.75)
        with self.assertRaises(Exception):
            env("a=fi(1.25,1,8,4); b=fi(0.5,1,8,4); "
                "c=accumpos(a,b,fimath()); s=double(c);")


if __name__ == "__main__":
    unittest.main(verbosity=2)
