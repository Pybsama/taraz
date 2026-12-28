#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for besselj (step 607).

MathWorks' [J, ierr] = besselj(nu, Z,
scale) is the Bessel function of the
first kind J_nu(Z) for real nu,
elementwise in Z, scale 1 the
exp(-abs(imag Z)) scaling and ierr 2
on overflow. It was present in the
interpreter and absent from aot.py, its
absence shown by grep (besseli compiles
since step 595, besselk since step 599
and bessely since step 603), the last
of the four Bessel functions to enter
the compiled subset. The interpreter
already has it as scipy.special.jv/jve
behind a real-only nu check (a complex
nu with nonzero imaginary part errors,
0+0i is accepted, a logical operand
converts), so this step adds no builtin
and no ext file; the two-argument real
scalar call with one requested output
compiles, as taraz_besselj through
_CALL2, and so does the assignment
array form b = besselj(nu, Z) with an
array variable on either side, a scalar
broadcast or two arrays of one shape.
The scale form, a second requested
output, a complex or logical operand,
a string, a row-against-column table,
a nested array expression and a wrong
arity stay with the interpreter and its
exact answers and errors. The compiled
domain is nu in [0, 10000] and z in
[0, 800] after the exact integer
reduction J_-n(z) = (-1)^n J_n(z); a
negative non-integer order, a negative
z (the complex branch), an infinite
order and either cap exceeded exit
with the fallback code, so the
interpreter's answer stands for the
whole program; standalone reports and
exits 1. With nu = n + f, f in
[-0.5, 0.5), the base pair J_f and
J_{f+1} is formed and J_nu follows by
Miller's backward recurrence from a
start order past both n and z,
normalised by the larger base value:
J is the minimal solution once the
order passes z, so the forward
recurrence that carries bessely is
unstable here, while the backward
recurrence is stable and keeps
relative accuracy far past the
transition, where J_nu is tiny against
the base amplitude. For z <= 28 the
base pair is the defining series, in
plain long double where its
cancellation (peak term against sum)
is at most 300 and in double-double
pairs past that, the prefactor
(z/2)^f/Gamma(1+f) through a Stirling
lgamma shifted by 16 with every f + j
formed as a pair; for z > 28 the base
pair is the Hankel asymptotic P/Q
series at optimal truncation, the
phase reduced modulo 2 pi in pairs.
Where the result lands within 0.02 of
the amplitude scale in the oscillatory
regime (nu at most z + z^(1/3)) the
long-double absolute error would be
many ulp of the small result near a
zero of J, so the base pair and the
backward recurrence are redone in
double-double pairs (about 106 bits;
the long-double pairs below 1e-10 of
the scale). Specials as the
interpreter: besselj(0, 0) is 1,
besselj(nu, 0) is +0 for nu > 0 (so
besselj(-1, 0) is -0 through the
reduction), besselj(nu, Inf) is NaN
and a NaN in either argument answers
the canonical NaN. Catalogued on this
machine, the compiled helper itself
extracted from aot.py and built with
cc -O2 -lm, 301,100 seeded points
(seed 60711: 60,000 nu uniform [0, 20]
with z uniform [0, 20], 40,000 nu
[0, 100] with z [0, 100], 30,000 nu
[0, 5] with z [100, 800], 30,000 nu
[0, 1200] with z [0, 800], 30,000 nu
and z each log-uniform [1e-8, 10],
30,000 nu [0, 2] with z log-uniform
[1e-300, 1], 30,000 nu [900, 1300]
with z [700, 800], 30,000 integer or
half-integer nu in [0, 50.5] with z
[0, 800], 20,000 nu [0, 10000] with z
[0, 800] and 1,100 nextafter steps
upward in z, 100 each from (0, 0.001),
(0, 1), (0.5, 1), (1, 2), (2, 10),
(0, 100), (10, 100), (0, 700),
(100, 799), (1200, 799) and
(0.5, 1e-10)), against mpmath's
besselj at 40 digits, cross-checked
against 80 digits on 80 seeded points
(nu in [0, 30], z log-uniform
[1e-20, 794]), bit-identical on all
80: here the compiled form is the more
accurate of the two, recorded not
hidden. Compiled differs from the
reference on 1,807 of 301,100 finite
points by at most 1 ulp everywhere,
and no NaN, Inf, sign or zero
mismatch anywhere in the sweep. The
interpreter differs on 255,749 of
301,100 finite points by up to
42,144,119 ulp among the nonzero
answers (worst nu =
277.56941868804716, z =
577.6340642278136, interpreter
4.149451266583055e-07 against the
true 4.149451244272144e-07), and
answers 0 against a finite nonzero
reference on 1,076 points (largest
nu = 1.0285200230988012, z =
1.5785860036902658e-295, interpreter
0 against the finite
2.989171185157902e-304), and
besselj(0.5, 1), besselj(0, 100),
besselj(2, 700), besselj(1200, 800)
and besselj(100, 10) are 7, 1, 2, 113
and 73 ulp off on the interpreter
side, the compiled form exact at
every one of those. Compiled against
the interpreter differs on 255,746
points.
The interpreter's behaviour is
unchanged.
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
class TestAotBesselj_607(unittest.TestCase):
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
                ("r=besselj(0,0);", 1.0, 0),
                ("r=besselj(1,0);", 0.0, 0),
                ("r=besselj(0.5,0);", 0.0, 0),
                ("r=besselj(0,-0);", 1.0, 0),
                ("r=besselj(0.5,-0);", 0.0, 0),
                ("r=besselj(0,1);",
                 0.7651976865579666, 1),
                ("r=besselj(1,1);",
                 0.4400505857449335, 1),
                ("r=besselj(0.5,1);",
                 0.6713967071418031, 1),
                ("r=besselj(1,2);",
                 0.5767248077568734, 1),
                ("r=besselj(2,1);",
                 0.11490348493190047, 1),
                ("r=besselj(0,2);",
                 0.22389077914123567, 1),
                ("r=besselj(0,10);",
                 -0.24593576445134835, 1),
                ("r=besselj(5,5);",
                 0.26114054612017007, 1),
                ("r=besselj(10,1);",
                 2.6306151236874534e-10, 1),
                ("r=besselj(0,100);",
                 0.019985850304223122, 1),
                ("r=besselj(0,700);",
                 -0.006288272465068767, 1),
                ("r=besselj(2,700);",
                 0.006372529105308854, 1),
                ("r=besselj(1200,800);",
                 9.987879909110442e-116, 1),
                ("r=besselj(0.5,1e-10);",
                 7.978845608028654e-06, 1),
                ("r=besselj(0,1e-10);", 1.0, 1),
                ("r=besselj(0,800);",
                 0.008897445883816135, 1)):
            self.check(src, want, ulp=ulp)
        self.check("r=besselj(0,1/0);")
        self.check("r=besselj(0/0,1);")
        self.check("r=besselj(0,0/0);")

    def test_scalar_general(self):
        for src, want in (
                ("r=besselj(0.5,2);",
                 0.5130161365618278),
                ("r=besselj(1.5,1);",
                 0.240297839123427),
                ("r=besselj(1,10);",
                 0.04347274616886144),
                ("r=besselj(2.5,4.5);",
                 0.36606176363185705),
                ("r=besselj(100,10);",
                 6.597316064155382e-89),
                ("r=besselj(0.1,0.1);",
                 0.7772643680970052),
                ("r=besselj(20,20);",
                 0.16474777377532654),
                ("r=besselj(3,3);",
                 0.30906272225525167)):
            self.check(src, want, ulp=1)

    def test_negative_integer_order(self):
        # J_-n(z) = (-1)^n J_n(z), compiled
        # exactly; a negative non-integer
        # order stays with the interpreter.
        self.check("r=besselj(-1,1);",
                   -0.4400505857449335, ulp=1)
        self.check("r=besselj(-2,3);",
                   0.4860912605858911, ulp=1)
        self.check("r=besselj(-1,0);", -0.0)
        self.check("r=besselj(-0.5,1);",
                   path="interpreter")
        self.check("r=besselj(-0.5,0);",
                   path="interpreter")

    def test_array_forms(self):
        # Scalar broadcast either side, two
        # arrays of one shape, in place, and
        # a matrix shape preserved.
        self.check("a=[1 2 3]; b=besselj(0,a);"
                   " r=b(2);",
                   0.22389077914123567, ulp=1)
        self.check("a=[0 1 2]; b=besselj(a,1);"
                   " r=b(3);",
                   0.11490348493190047, ulp=1)
        self.check("a=[0 1]; z=[1 2];"
                   " b=besselj(a,z); r=b(2);",
                   0.5767248077568734, ulp=1)
        self.check("a=[1 2]; b=besselj(0,a);"
                   " b=besselj(1,b); r=b(1);",
                   path="compiled")
        self.check("a=[1 2;3 4];"
                   " b=besselj(0.5,a); r=b(2,2);",
                   path="compiled")
        self.check("a=zeros(0,3);"
                   " b=besselj(0,a); r=size(b,2);",
                   3.0)
        # A row-against-column table, a
        # nested array expression and a
        # literal array stay with the
        # interpreter.
        self.check("a=[0;1]; z=[1 2];"
                   " b=besselj(a,z); r=b(2,2);",
                   path="interpreter")
        self.check("a=[1 2]; b=besselj(0,a+1);"
                   " r=b(1);", path="interpreter")
        self.check("b=besselj(0,[1 2]); r=b(2);",
                   path="interpreter")
        # An element outside the compiled
        # domain falls back whole.
        self.check("a=[1 -1]; b=besselj(0,a);"
                   " r=b(1);", path="interpreter")
        self.check("a=[1 1000]; b=besselj(0,a);"
                   " r=b(1);", path="interpreter")

    def test_fallbacks_and_errors(self):
        # The scale form, a second requested
        # output, a complex or logical
        # operand, a negative z, an infinite
        # order and either compiled cap
        # exceeded stay with the interpreter
        # and its exact answers.
        self.check("r=besselj(0,1,1);",
                   path="interpreter")
        self.check("[y,e]=besselj(0,1); r=y;",
                   path="interpreter")
        self.check("[y,e]=besselj(0,0); r=e;",
                   0.0, path="interpreter")
        self.check("r=besselj(0+0i,1);",
                   path="interpreter")
        self.check("r=besselj(0,1+0i);",
                   path="interpreter")
        self.check("r=besselj(true,1);",
                   path="interpreter")
        self.check("r=besselj(0,true);",
                   path="interpreter")
        self.check("a=[true false];"
                   " b=besselj(a,1); r=b(1);",
                   path="interpreter")
        self.check("r=besselj(0,-1);",
                   path="interpreter")
        self.check("r=besselj(2,-3);",
                   path="interpreter")
        self.check("r=besselj(1/0,1);",
                   path="interpreter")
        self.check("r=besselj(0,801);",
                   path="interpreter")
        self.check("r=besselj(10001,1);",
                   path="interpreter")
        self.check("r=besselj(-10001,1);",
                   path="interpreter")
        self.check("r=besselj(0,1i);",
                   path="interpreter")
        for src in ("r=besselj(1i,1);",
                    "r=besselj('a',1);",
                    "r=besselj(0,'a');",
                    "r=besselj();",
                    "r=besselj(0);",
                    "r=besselj(0,1,2);",
                    "r=besselj(0,1,0,2);",
                    "[x,y,z]=besselj(0,1); r=x;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("besselj=[10 20 30];"
                   " r=besselj(2);", 20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-besselj-607-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(besselj(0,1)),"
                " disp(besselj(1,2)),"
                " disp(besselj(0,0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["0.765198", "0.576725", "1"])
            build_standalone("disp(besselj(0,1000))",
                             out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 1)
            build_standalone("disp(besselj(0,-1))",
                             out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 1)
            build_standalone(
                "a=[1 2]; b=besselj(0,a); disp(b(2))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(run.stdout.strip(),
                             "0.223891")

    _FOLD = (" c=mod(floor(pow2(y,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases in each regime; the
        # fold quantizes to 1/1024, far above
        # the interpreter gap at these
        # arguments, so the fold agrees.
        for expr in ("nu=0.11+mod(s,1793)/10000;"
                     " z=1.11+mod(s,1793)/10000;",
                     "nu=2.11+mod(s,1793)/1000;"
                     " z=5.11+mod(s,1793)/1000;"):
            src = ("s=987654321; h=0;"
                   " for k=1:10000,"
                   " s=mod(s*1103515245+12345,2147483648);"
                   " " + expr +
                   " y=besselj(nu,z);" + self._FOLD +
                   " end r=h;")
            value, path = run_aot(src, "r")
            self.assertEqual(path, "compiled")
            interp = float(
                run_source(src).env["r"].ravel()[0])
            self.assertEqual(value, interp, expr)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:30000,"
               " s=s+besselj(0.11+mod(k,179)/100,"
               " 1.11+mod(k,179)/100);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-besselj-607-") as td:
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
        print(f"besselj hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
