#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for gammainc (step 611).

MathWorks' gammainc(x, a, type) is the
regularized incomplete gamma P(a, x) in
that argument order, 'lower' the default,
'upper' its complement Q(a, x) and the
scaled forms carrying Gamma(a + 1)
exp(x) / x^a. It was present in the
interpreter and absent from aot.py, its
absence shown by grep. The interpreter
already has it as scipy.special
gammainc/gammaincc behind real-only
checks (a complex operand with nonzero
imaginary part errors, 0+0i is accepted,
a logical operand converts, a = 0 is
answered lower 1 and upper 0), so this
step adds no builtin and no ext file; the
two-argument real scalar call with one
requested output compiles, as
taraz_gammainc through _CALL2, the exact
single-quoted 'lower' / 'upper'
three-argument form compiles likewise,
and so does the assignment array form
b = gammainc(x, a[, 'lower' / 'upper'])
with an array variable on either side, a
scalar broadcast or two arrays of one
shape. The scaled forms, a case variant
or double-quoted type, a second
requested output, a complex or logical
operand, a string, a row-against-column
table, a nested array expression and a
wrong arity stay with the interpreter
and its exact answers and errors. The
compiled domain is x and a in
[0, 10000]; a negative operand (the
interpreter errors) and either cap
exceeded exit with the fallback code, so
the interpreter's answer or error stands
for the whole program; standalone
reports and exits 1. For x < a + 1 the
lower value is the all-positive series
P = F sum x^n / (a + 1)_n with
F = exp(-x) x^a / Gamma(a + 1); for
x >= a + 1 the upper value is the
continued fraction Q = F a h, modified
Lentz; both in long double, the series
Kahan-summed. The prefactor exponent is
plain long double below a = 16 while it
stays above -100, long-double pairs
below that, and from a = 16 the Stirling
rearrangement -(x - a) + a ln(x / a)
+ 0.5 ln a - 0.5 ln(2 pi) - mu(a) in
pairs, since the direct exponent cancels
about a ln a against itself near x = a.
The complement is taken only where the
computed side stays at most about 0.87,
except upper at a < 1 in the series
region, where P sits near 1: there P is
rebuilt in long-double pairs and
Q = 1 - P keeps about 128 bits, and
below a = 1e-11 the answer is the
direct a-expansion a (E1(x) + a G(x))
/ Gamma(a + 1) with G the log-moment
integral, no cancellation at all: the
pairs rebuild alone was 17,018 ulp off
at a = 1.14e-25, x = 0.806, its
absolute error near P = 1 about 1e-37
against a 3.5e-26 tail (sweep below).
Specials as the interpreter:
gammainc(x, 0) is lower 1 and upper 0,
gammainc(0, a) is lower +0 and upper 1
for a > 0, gammainc(Inf, a) is lower 1
and upper +0 for finite a, gammainc(x,
Inf) is lower +0 and upper 1 for finite
x, both infinite is NaN, and a NaN in
either argument answers the canonical
NaN. Catalogued on this machine, the
compiled helpers themselves extracted
from aot.py and built with cc -O2 -lm,
241,100 seeded points in both forms
(seed 61111: 60,000 x and a uniform
[0, 20], 40,000 uniform [0, 100],
30,000 a uniform [0, 10000] with x
within 5 percent of a, 20,000 x and a
each log-uniform [1e-12, 10], 20,000
x uniform [0, 5] with a log-uniform
[1e-30, 1], 20,000 x log-uniform
[1e-300, 1] with a uniform [0, 2],
20,000 x and a uniform [9000, 10000],
20,000 a integer or half-integer in
[0, 50.5] with x uniform [0, 100],
10,000 x and a uniform [0, 10000] and
1,100 nextafter steps upward in x, 100
each from (1, 1), (2, 2), (0.5, 0.5),
(2, 1), (11, 10), (101, 100),
(1000, 999), (0.5, 1e-10), (1e-10, 0.5),
(9999, 9999) and (100, 100)), against
mpmath's gammainc at 40 digits, both
regularized forms, cross-checked
against 80 digits on 80 seeded points
(a in [0.001, 30], x log-uniform
[1e-20, 7943]), bit-identical on all
80 in both forms: here the compiled
form is the more accurate of the two,
recorded not hidden. Compiled lower
differs from the reference on 1,381 of
241,100 points and upper on 1,533, by
at most 1 ulp everywhere in both
forms, and no NaN, Inf, sign or zero
mismatch anywhere in the sweep. The
interpreter differs on 134,335 lower
and 135,445 upper points, by up to
81,171 ulp lower and 118,714 ulp upper
among the nonzero answers, and answers
0 against a finite nonzero reference
on 324 lower points (largest
4.742167946742304e-309 at
x = 1.0575630018435999e-295,
a = 1.0452231905727714) and 37 upper
points (largest 9.93446557226e-313 at
x = 5026.504281256883,
a = 2598.362315881315). The
interpreter's behaviour is unchanged.
"""
import math
import os
import shutil
import statistics
import struct
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from aot import build_standalone, compile_binary, run_aot  # noqa: E402
from mr import run_source  # noqa: E402

CC = shutil.which("cc") or shutil.which("gcc") \
    or shutil.which("clang")


def bits(x):
    return struct.pack(">d", float(x)).hex()


def ulp_diff(a, b):
    ia = struct.unpack(">q", struct.pack(">d", float(a)))[0]
    ib = struct.unpack(">q", struct.pack(">d", float(b)))[0]
    ia = ia if ia >= 0 else -2 ** 63 - ia
    ib = ib if ib >= 0 else -2 ** 63 - ib
    return abs(ia - ib)


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotGammainc_611(unittest.TestCase):
    def check(self, src, expected=None, path="compiled",
              ulp=0):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        if expected is not None:
            if ulp:
                self.assertLessEqual(
                    ulp_diff(value, expected), ulp, src)
            else:
                self.assertEqual(bits(value),
                                 bits(expected), src)
            return value
        interp = run_source(src).env["r"].ravel()[0]
        if isinstance(interp, complex) or \
                isinstance(value, complex):
            cv, ci = complex(value), complex(interp)
            for part_v, part_i in ((cv.real, ci.real),
                                   (cv.imag, ci.imag)):
                if math.isnan(part_i):
                    self.assertTrue(math.isnan(part_v),
                                    src)
                else:
                    self.assertEqual(bits(part_v),
                                     bits(part_i), src)
        elif math.isnan(float(interp)):
            self.assertTrue(math.isnan(value), src)
        elif path == "interpreter":
            self.assertEqual(bits(value),
                             bits(float(interp)), src)
        else:
            self.assertLessEqual(
                ulp_diff(value, float(interp)), 64, src)
        return value

    def test_exact_corners(self):
        # Correctly rounded reference values
        # (mpmath at 60 digits), ulp=1 where
        # the compiled form may sit 1 ulp off.
        for src, want, ulp in (
                ("r=gammainc(0,0);", 1.0, 0),
                ("r=gammainc(0,0,'upper');", 0.0, 0),
                ("r=gammainc(5,0);", 1.0, 0),
                ("r=gammainc(5,0,'upper');", 0.0, 0),
                ("r=gammainc(0,2);", 0.0, 0),
                ("r=gammainc(0,2,'upper');", 1.0, 0),
                ("r=gammainc(-0,1);", 0.0, 0),
                ("r=gammainc(1,-0);", 1.0, 0),
                ("r=gammainc(1,1);",
                 0.6321205588285577, 1),
                ("r=gammainc(1,1,'upper');",
                 0.36787944117144233, 1),
                ("r=gammainc(1,1,'lower');",
                 0.6321205588285577, 1),
                ("r=gammainc(2,2);",
                 0.5939941502901619, 1),
                ("r=gammainc(2,2,'upper');",
                 0.40600584970983805, 1),
                ("r=gammainc(0.5,0.5);",
                 0.6826894921370859, 1),
                ("r=gammainc(0.5,0.5,'upper');",
                 0.3173105078629141, 1),
                ("r=gammainc(1,0.5);",
                 0.8427007929497149, 1),
                ("r=gammainc(3,1);",
                 0.950212931632136, 1),
                ("r=gammainc(3,1,'upper');",
                 0.049787068367863944, 1),
                ("r=gammainc(1,3);",
                 0.08030139707139419, 1),
                ("r=gammainc(10,5);",
                 0.970747311923039, 1),
                ("r=gammainc(5,10,'upper');",
                 0.9681719426937951, 1),
                ("r=gammainc(100,100);",
                 0.5132987982791487, 1),
                ("r=gammainc(100,100,'upper');",
                 0.48670120172085135, 1),
                ("r=gammainc(700,700);",
                 0.5050262400556824, 1),
                ("r=gammainc(9999,9999);",
                 0.5013298748354332, 1),
                ("r=gammainc(9999,9999,'upper');",
                 0.49867012516456677, 1),
                ("r=gammainc(1e-10,0.5);",
                 1.1283791670579e-05, 1),
                ("r=gammainc(1,100);",
                 3.9812808189568546e-159, 1),
                ("r=gammainc(100,1,'upper');",
                 3.720075976020836e-44, 1)):
            self.check(src, want, ulp=ulp)
        self.check("r=gammainc(1/0,1);", 1.0)
        self.check("r=gammainc(1/0,1,'upper');", 0.0)
        self.check("r=gammainc(1,1/0);", 0.0)
        self.check("r=gammainc(1,1/0,'upper');", 1.0)
        self.check("r=gammainc(1/0,1/0);")
        self.check("r=gammainc(0/0,1);")
        self.check("r=gammainc(1,0/0);")

    def test_scalar_general(self):
        for src, want in (
                ("r=gammainc(2.5,4.5);",
                 0.16569173980659244),
                ("r=gammainc(2.5,4.5,'upper');",
                 0.8343082601934075),
                ("r=gammainc(0.1,0.1);",
                 0.8275517595858506),
                ("r=gammainc(20,20);",
                 0.52974273316076),
                ("r=gammainc(20,20,'upper');",
                 0.47025726683923996),
                ("r=gammainc(1000,999);",
                 0.516819855528937),
                ("r=gammainc(1000,999,'upper');",
                 0.483180144471063)):
            self.check(src, want, ulp=1)

    def test_upper_small_a(self):
        # The tiny upper tail at a < 1 in the
        # series region, where 1 - P in plain
        # long double would lose it: the
        # pairs rebuild, and below a = 1e-11
        # the direct a (E1(x) + a G(x)) /
        # Gamma(a + 1) form. The sweep's
        # worst point under the pairs-only
        # form (17,018 ulp) is pinned here.
        self.check("r=gammainc(0.8062390099521882,"
                   "1.1449008161196721e-25,'upper');",
                   3.5161829173329415e-26, ulp=1)
        self.check("r=gammainc(0.5,1e-10,'upper');",
                   5.597735948054988e-11, ulp=1)
        self.check("r=gammainc(0.5,1e-10);",
                   0.9999999999440227, ulp=1)
        self.check("r=gammainc(0.5,1e-26,'upper');",
                   path="compiled")
        self.check("r=gammainc(1e-10,1e-26,'upper');",
                   path="compiled")
        value = self.check(
            "r=gammainc(0.5,1e-26,'upper');",
            path="compiled")
        self.assertGreater(value, 0.0)
        self.assertLess(value, 1e-25)

    def test_array_forms(self):
        # Scalar broadcast either side, two
        # arrays of one shape, in place, a
        # matrix shape preserved, and the
        # 'upper' array form.
        self.check("a=[1 2 3]; b=gammainc(a,1);"
                   " r=b(2);",
                   0.8646647167633873, ulp=1)
        self.check("a=[1 2]; b=gammainc(2,a);"
                   " r=b(2);",
                   0.5939941502901619, ulp=1)
        self.check("a=[1 2]; b=gammainc(a,a);"
                   " r=b(2);",
                   0.5939941502901619, ulp=1)
        self.check("a=[1 2];"
                   " b=gammainc(a,1,'upper');"
                   " r=b(1);",
                   0.36787944117144233, ulp=1)
        self.check("a=[1 2]; b=gammainc(2,a,"
                   "'upper'); r=b(2);",
                   0.40600584970983805, ulp=1)
        self.check("a=[1 2]; b=gammainc(a,1);"
                   " b=gammainc(b,2); r=b(1);",
                   path="compiled")
        self.check("a=[1 2;3 4];"
                   " b=gammainc(a,2); r=b(2,2);",
                   path="compiled")
        self.check("a=zeros(0,3);"
                   " b=gammainc(a,1); r=size(b,2);",
                   3.0)
        # A row-against-column table, a
        # nested array expression and a
        # literal array stay with the
        # interpreter.
        self.check("a=[1;2]; b=[1 2];"
                   " c=gammainc(a,b); r=c(2,2);",
                   path="interpreter")
        self.check("a=[1 2]; b=gammainc(a+1,1);"
                   " r=b(1);", path="interpreter")
        self.check("b=gammainc([1 2],1); r=b(2);",
                   path="interpreter")
        # An element past either compiled cap
        # falls back whole.
        self.check("a=[1 10001]; b=gammainc(a,1);"
                   " r=b(1);", path="interpreter")
        self.check("a=[1 10001]; b=gammainc(1,a);"
                   " r=b(1);", path="interpreter")

    def test_fallbacks_and_errors(self):
        # The scaled forms, a case variant, a
        # double-quoted type, a complex or
        # logical operand and either compiled
        # cap exceeded stay with the
        # interpreter and its exact answers.
        self.check("r=gammainc(1,1,'scaledlower');",
                   path="interpreter")
        self.check("r=gammainc(1,1,'scaledupper');",
                   path="interpreter")
        self.check("r=gammainc(1,1,'UPPER');",
                   path="interpreter")
        self.check('r=gammainc(1,1,"upper");',
                   path="interpreter")
        self.check("r=gammainc(1+0i,1);",
                   path="interpreter")
        self.check("r=gammainc(1,1+0i);",
                   path="interpreter")
        self.check("r=gammainc(true,1);",
                   path="interpreter")
        self.check("r=gammainc(1,true);",
                   path="interpreter")
        self.check("a=[true false];"
                   " b=gammainc(a,1); r=b(1);",
                   path="interpreter")
        self.check("r=gammainc(10001,1);",
                   path="interpreter")
        self.check("r=gammainc(1,10001);",
                   path="interpreter")
        self.check("r=gammainc(10001,1,'upper');",
                   path="interpreter")
        for src in ("r=gammainc(1i,1);",
                    "r=gammainc(1,1i);",
                    "r=gammainc('a',1);",
                    "r=gammainc(1,'a');",
                    "r=gammainc(1,1,'bogus');",
                    "r=gammainc();",
                    "r=gammainc(1);",
                    "r=gammainc(1,1,'upper',2);",
                    "[y,z]=gammainc(1,1); r=y;",
                    "r=gammainc(-1,1);",
                    "r=gammainc(1,-1);",
                    "a=[1 -1]; b=gammainc(a,1);"
                    " r=b(1);"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("gammainc=[10 20 30];"
                   " r=gammainc(2);", 20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-gammainc-611-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(gammainc(1,1)),"
                " disp(gammainc(2,2,'upper')),"
                " disp(gammainc(0,0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["0.632121", "0.406006", "1"])
            build_standalone("disp(gammainc(10001,1))",
                             out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 1)
            build_standalone("disp(gammainc(-1,1))",
                             out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 1)
            build_standalone(
                "a=[1 2]; b=gammainc(a,1,'upper');"
                " disp(b(2))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(run.stdout.strip(),
                             "0.135335")

    _FOLD = (" c=mod(floor(pow2(y,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases in each regime; the
        # fold quantizes to 1/1024, far above
        # the interpreter gap at these
        # arguments, so the fold agrees.
        for expr in ("x=0.11+mod(s,1793)/10000;"
                     " a=1.11+mod(s,1793)/10000;"
                     " y=gammainc(x,a);",
                     "x=2.11+mod(s,1793)/1000;"
                     " a=5.11+mod(s,1793)/1000;"
                     " y=gammainc(x,a,'upper');"):
            src = ("s=987654321; h=0;"
                   " for k=1:10000,"
                   " s=mod(s*1103515245+12345,2147483648);"
                   " " + expr + self._FOLD +
                   " end r=h;")
            value, path = run_aot(src, "r")
            self.assertEqual(path, "compiled")
            interp = float(
                run_source(src).env["r"].ravel()[0])
            self.assertEqual(value, interp, expr)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:30000,"
               " s=s+gammainc(1.11+mod(k,179)/100,"
               " 0.11+mod(k,179)/100);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-gammainc-611-") as td:
            bin_path = compile_binary(src, "r",
                                      workdir=td)
            out = subprocess.run([bin_path],
                                 capture_output=True,
                                 text=True)
            self.assertLessEqual(
                abs(float(out.stdout.strip())
                    - interp_value),
                max(1.0, abs(interp_value)) * 1e-12)
            interp_times, binary_times = [], []
            for _ in range(5):
                start = time.perf_counter()
                run_source(src)
                interp_times.append(
                    (time.perf_counter() - start)
                    * 1000.0)
                start = time.perf_counter()
                subprocess.run([bin_path],
                               capture_output=True)
                binary_times.append(
                    (time.perf_counter() - start)
                    * 1000.0)
            interp_ms = statistics.median(interp_times)
            binary_ms = statistics.median(binary_times)
        print(f"gammainc hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
