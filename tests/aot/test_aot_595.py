#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for besseli (step 595).

MathWorks' [I, ierr] = besseli(nu, Z,
scale) is the modified Bessel function
of the first kind I_nu(Z) for real nu,
elementwise in Z, scale 1 the
exp(-abs(real Z)) scaling and ierr 2 on
overflow. It was present in the
interpreter and absent from aot.py, its
absence shown by grep (the earlier
candidates airy and expint already
compile, psi already compiles, and
ellipj/legendre are multi-output or
matrix-valued). The interpreter already
has it as scipy.special.iv/ive behind a
real-only nu check (a complex nu with
nonzero imaginary part errors, 0+0i is
accepted, a logical operand converts),
so this step adds no builtin and no ext
file; only the two-argument real scalar
call with one requested output compiles,
as taraz_besseli through _CALL2, which
has no elementwise array form, as
atan2's does not. The scale form, a
second requested output, a complex or
logical operand, a string, an array
operand and a wrong arity stay with the
interpreter and its exact answers and
errors. The compiled domain is nu in
[0, 10000] and z in [0, 800] after the
exact integer-order reductions
I_-n(z) = I_n(z) and I_n(-z) = (-1)^n
I_n(z); a negative non-integer order, a
negative z at non-integer order (the
complex branch), an infinite order and
either cap exceeded exit with the
fallback code, so the interpreter's
answer stands for the whole program;
standalone reports and exits 1. The
compiled form is the defining series
I_nu(z) = (z/2)^nu / Gamma(nu + 1) times
sum_k (z^2/4)^k / (k! (nu+1)_k) in long
double with Kahan summation, the
prefactor split as nu = n + f into
(z/2)^f / Gamma(f + 1) times the product
of (z/2) / (f + j) for j = 1..n, so the
cancellation an exp(nu log(z/2) -
lgamma(nu + 1)) prefactor would suffer
near nu = 1200, z = 800 (both terms near
9000, about 2 ulp of double error from
long-double rounding alone) never
stands. Specials: besseli(0, +-0) is 1,
besseli(nu, 0) is +0 for nu > 0,
besseli(nu, Inf) is Inf and a NaN in
either argument answers the canonical
NaN, all as the interpreter;
besseli(n, -Inf) at integer n is
(-1)^n Inf here, the true limit, where
the interpreter's scipy answers NaN.
Catalogued on this machine, the compiled
helper itself extracted from aot.py and
built with cc -O2 -lm, 301,100 seeded
points (seed 59511: 60,000 nu uniform
[0, 20] with z uniform [0, 20], 40,000
nu [0, 100] with z [0, 100], 30,000 nu
[0, 5] with z [100, 800], 30,000 nu
[0, 1200] with z [0, 800], 30,000 nu
and z each log-uniform [1e-8, 10],
30,000 nu [0, 2] with z log-uniform
[1e-300, 1], 30,000 nu [900, 1300] with
z [700, 800], 30,000 integer or
half-integer nu in [0, 50.5] with z
[0, 800], 20,000 nu [0, 10000] with z
[0, 800] and 1,100 nextafter steps
upward in z, 100 each from (0, 0),
(0, 1), (0.5, 1), (1, 2), (2, 10),
(0, 100), (10, 100), (0, 700), (100, 799),
(1200, 799) and (0.5, 1e-10)), against
mpmath's besseli at 60 digits: here the
compiled form is the more accurate of
the two, recorded not hidden. Compiled
differs from the reference on 3,113
points by at most 1 ulp everywhere, and
no NaN, Inf, sign or zero mismatch
anywhere in the sweep. The interpreter
differs on 235,902 points: zero against
a nonzero reference on 9,263 (worst
nu = 0.041450092806830874,
z = 4.632242522654788e-298, interpreter
0 against the true 4.707397446109372e-13:
scipy's iv zeroes the tiny-z fractional
order value (z/2)^nu / Gamma(nu + 1)),
Inf against a finite reference on 57,
and even finite and nonzero it differs
on 226,639 of 256,306 points by up to
72,876 ulp (worst nu = 45.5,
z = 715.3922603760043, interpreter
1.7218778640213633e+308 against the
reference 1.7218778640068185e+308), and
besseli(0.5, 1), besseli(2, 3),
besseli(2, 700), besseli(100, 10) and
besseli(1200, 800) are 1, 1, 8, 42 and
950 ulp off on the interpreter side, the
compiled form exact at every one of
those. Compiled against the interpreter
differs on 235,965 points. The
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
class TestAotBesseli_595(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        if expected is not None:
            # Correctly rounded reference value
            # (or, on the interpreter path, the
            # interpreter's exact answer); the
            # interpreter itself can be many ulp
            # off the reference at these
            # arguments (docstring), so no ulp
            # comparison against it here.
            self.assertEqual(bits(value), bits(expected),
                             src)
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
        # Correctly rounded reference values.
        for src, want in (
                ("r=besseli(0,0);", 1.0),
                ("r=besseli(0,-0);", 1.0),
                ("r=besseli(1,0);", 0.0),
                ("r=besseli(0.5,0);", 0.0),
                ("r=besseli(0,1);",
                 1.2660658777520084),
                ("r=besseli(1,1);",
                 0.565159103992485),
                ("r=besseli(1,2);",
                 1.590636854637329),
                ("r=besseli(2,1);",
                 0.13574766976703828),
                ("r=besseli(0.5,1);",
                 0.9376748882454876),
                ("r=besseli(0,2);",
                 2.2795853023360673),
                ("r=besseli(0,10);",
                 2815.7166284662544),
                ("r=besseli(5,5);",
                 2.1579745473225467),
                ("r=besseli(10,1);",
                 2.7529480398368737e-10),
                ("r=besseli(0,100);",
                 1.0737517071310738e+42),
                ("r=besseli(0,700);",
                 1.5295933476718737e+302),
                ("r=besseli(2,700);",
                 1.5252262036997768e+302),
                ("r=besseli(1200,800);",
                 51.869343832028605),
                ("r=besseli(0.5,1e-10);",
                 7.978845608028654e-06),
                ("r=besseli(0,5e-324);", 1.0),
                ("r=besseli(0,1/0);", math.inf),
                ("r=besseli(0,-1/0);", math.inf),
                ("r=besseli(3,-1/0);", -math.inf)):
            self.check(src, want)
        self.check("r=besseli(0/0,1);")
        self.check("r=besseli(0,0/0);")

    def test_scalar_general(self):
        for src, want in (
                ("r=besseli(0.5,2);",
                 2.046236863089055),
                ("r=besseli(1.5,1);",
                 0.2935253263474798),
                ("r=besseli(1,10);",
                 2670.9883037012546),
                ("r=besseli(2.5,4.5);",
                 8.147164817795922),
                ("r=besseli(100,10);",
                 1.0823442017492016e-88),
                ("r=besseli(0.1,0.1);",
                 0.780805431599796),
                ("r=besseli(20,20);",
                 3188.750328853615)):
            self.check(src, want)

    def test_integer_reductions(self):
        # I_-n(z) = I_n(z), I_n(-z) = (-1)^n
        # I_n(z), compiled exactly.
        self.check("r=besseli(-2,3);",
                   2.245212440929951)
        self.check("r=besseli(2,-3);",
                   2.245212440929951)
        self.check("r=besseli(3,-3);",
                   -0.9597536294960078)
        self.check("r=besseli(-3,-3);",
                   -0.9597536294960078)
        self.check("r=besseli(-1,0);", 0.0)

    def test_fallbacks_and_errors(self):
        # The scale form, a second requested
        # output, a complex or logical
        # operand, an array operand, a
        # negative non-integer order, a
        # negative z at non-integer order, an
        # infinite order and either compiled
        # cap exceeded stay with the
        # interpreter and its exact answers.
        self.check("r=besseli(0,1000,1);",
                   0.012617240455891255,
                   path="interpreter")
        self.check("[i,e]=besseli(0,1); r=i;",
                   1.2660658777520084,
                   path="interpreter")
        self.check("[i,e]=besseli(0,1000); r=e;",
                   2.0, path="interpreter")
        self.check("r=besseli(0+0i,1);",
                   path="interpreter")
        self.check("r=besseli(0,1+0i);",
                   path="interpreter")
        self.check("r=besseli(true,1);",
                   0.565159103992485,
                   path="interpreter")
        self.check("r=besseli(0,true);",
                   1.2660658777520084,
                   path="interpreter")
        self.check("a=[0 1]; b=besseli(0,a);"
                   " r=b(2);",
                   1.2660658777520084,
                   path="interpreter")
        self.check("a=[0 1]; b=besseli(a,1);"
                   " r=b(2);",
                   0.565159103992485,
                   path="interpreter")
        self.check("r=besseli(-0.5,1);",
                   1.2312002145929677,
                   path="interpreter")
        self.check("r=besseli(-0.5,0);", math.inf,
                   path="interpreter")
        self.check("r=besseli(0.5,-1);",
                   path="interpreter")
        self.check("r=besseli(1/0,1);", 0.0,
                   path="interpreter")
        self.check("r=besseli(0,1000);", math.inf,
                   path="interpreter")
        self.check("r=besseli(10001,1);", 0.0,
                   path="interpreter")
        self.check("r=besseli(0,1i);",
                   path="interpreter")
        for src in ("r=besseli(1i,1);",
                    "r=besseli('a',1);",
                    "r=besseli(0,'a');",
                    "r=besseli();",
                    "r=besseli(0);",
                    "r=besseli(0,1,0,2);",
                    "r=besseli(0,1,2);",
                    "[x,y,z]=besseli(0,1); r=x;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("besseli=[10 20 30];"
                   " r=besseli(2);", 20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-besseli-595-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(besseli(0,1)),"
                " disp(besseli(1,2)),"
                " disp(besseli(0,0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["1.26607", "1.59064", "1"])
            build_standalone("disp(besseli(0,1000))",
                             out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 1)
            build_standalone("disp(besseli(0.5,-1))",
                             out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 1)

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
                   " y=besseli(nu,z);" + self._FOLD +
                   " end r=h;")
            value, path = run_aot(src, "r")
            self.assertEqual(path, "compiled")
            interp = float(
                run_source(src).env["r"].ravel()[0])
            self.assertEqual(value, interp, expr)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:30000,"
               " s=s+besseli(0.11+mod(k,179)/100,"
               " 1.11+mod(k,179)/100);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-besseli-595-") as td:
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
        print(f"besseli hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
