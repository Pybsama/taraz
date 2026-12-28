#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for besselk (step 599).

MathWorks' [K, ierr] = besselk(nu, Z,
scale) is the modified Bessel function
of the second kind K_nu(Z) for real nu,
elementwise in Z, scale 1 the exp(Z)
scaling and ierr 2 on overflow. It was
present in the interpreter and absent
from aot.py, its absence shown by grep
(the earlier candidate besseli compiles
since step 595, and ellipj/legendre are
multi-output or matrix-valued). The
interpreter already has it as
scipy.special.kv/kve behind a real-only
nu check (a complex nu with nonzero
imaginary part errors, 0+0i is
accepted, a logical operand converts),
so this step adds no builtin and no ext
file; only the two-argument real scalar
call with one requested output compiles,
as taraz_besselk through _CALL2, which
has no elementwise array form, as
atan2's does not. The scale form, a
second requested output, a complex or
logical operand, a string, an array
operand and a wrong arity stay with the
interpreter and its exact answers and
errors. The compiled domain is
|nu| <= 10000 and z in [0, 800] after
the exact reduction K_-nu(z) = K_nu(z),
which holds for every real order; a
negative z (the complex branch), an
infinite order and either cap exceeded
exit with the fallback code, so the
interpreter's answer stands for the
whole program; standalone reports and
exits 1. With |nu| = n + f, f in
[0, 1), K_f and K_{f+1} come from the
integral K_mu(z) = int_0^inf
exp(-z cosh t) cosh(mu t) dt by the
trapezoid rule at step
0.12/sqrt(1+z), spectrally accurate
for this entire integrand, both orders
in one pass sharing the exponential,
the tail dropped once a decreasing
term falls under 1e-26 of the peak
term; K_{n+f} then follows by the
forward recurrence K_{mu+1} =
K_{mu-1} + (2 mu/z) K_mu, stable
because K is the dominant solution and
every coefficient is positive. For
z >= 0.01 the terms are formed in
double with the exp(-z) factor taken
out and cosh t - 1 written as
2 sinh^2(t/2), so no cancellation
stands in the exponent at large z, and
summed in long double with Kahan
compensation; below z = 1 the whole
pass is long double, where the double
terms' rounding otherwise reaches
3 ulp and, for tiny z, cosh((f+1) t)
outgrows double before the
exponential decays. Specials exact
in both paths: besselk(nu, 0) is Inf
for finite nu, besselk(nu, Inf) is +0
and a NaN in either argument answers
the canonical NaN. Catalogued on this
machine, the compiled helper itself
extracted from aot.py and built with
cc -O2 -lm, 301,100 seeded points
(seed 59911: 60,000 nu uniform [0, 20]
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
besselk at 60 digits: Here the compiled form is the more
accurate of the two, recorded not
hidden. The reference is Arb
(python-flint) at 220-bit precision,
about 66 digits, with its rigorous
error radius checked per point: the
26,363 points whose relative accuracy
fell under 180 bits (integer order at
large z, where Arb's own cancellation
bites) were recomputed at 1600 bits.
Arb was cross-validated against
mpmath's besselk at 60 digits on 80
seeded points (nu in [0, 30], z
log-uniform [1e-20, 794]), bit-
identical on all 80; mpmath direct is
infeasible as the sweep reference
near nu = z, measured 15.3 s for the
single point (1000, 750) against
Arb's 1.2 ms, because the defining
difference of I_-nu and I_nu cancels
some 650 digits there. Compiled
differs from the reference on 28,708
points by at most 1 ulp everywhere,
and no NaN, Inf, sign or zero
mismatch anywhere in the sweep. The
interpreter differs on 235,055
points: zero against a nonzero
reference on 4,164 (worst nu = 22.5,
z = 698.24544209, interpreter 0
against the true 3.8828280755011464
e-305: scipy's kv underflows to zero
well above the subnormal floor), Inf
against a finite reference on 246
(worst nu = 1.51277114,
z = 2.08723719e-204, interpreter Inf
against the finite
1.674996233191735e+308), and even
finite and nonzero it differs on
230,645 of 263,086 points by up to
7,853 ulp (worst nu = 1145.93742778,
z = 785.46410705), and besselk(0.5,
1), besselk(0, 100), besselk(100, 10)
and besselk(1200, 800) are 1, 1, 40
and 2,624 ulp off on the interpreter
side and besselk(2, 700) is zero
there against the true
4.6831281768188284e-306, the compiled
form exact at every one of those
except besselk(100, 10), where it is
1 ulp off. Compiled against the
interpreter differs on 235,217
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
class TestAotBesselk_599(unittest.TestCase):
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
        # Correctly rounded reference values;
        # ulp=1 where the compiled form is
        # catalogued 1 ulp off the reference.
        for src, want, ulp in (
                ("r=besselk(0,0);", math.inf, 0),
                ("r=besselk(1,0);", math.inf, 0),
                ("r=besselk(0.5,0);", math.inf, 0),
                ("r=besselk(0,-0);", math.inf, 0),
                ("r=besselk(0,1);",
                 0.42102443824070834, 0),
                ("r=besselk(1,1);",
                 0.6019072301972346, 0),
                ("r=besselk(0.5,1);",
                 0.46106850444789454, 0),
                ("r=besselk(1,2);",
                 0.13986588181652243, 0),
                ("r=besselk(2,1);",
                 1.6248388986351774, 1),
                ("r=besselk(0,2);",
                 0.11389387274953344, 1),
                ("r=besselk(0,10);",
                 1.778006231616765e-05, 1),
                ("r=besselk(5,5);",
                 0.03270627371203186, 0),
                ("r=besselk(10,1);",
                 180713289.90102947, 0),
                ("r=besselk(0,100);",
                 4.656628229175902e-45, 0),
                ("r=besselk(0,700);",
                 4.669776431685377e-306, 1),
                ("r=besselk(2,700);",
                 4.6831281768188284e-306, 0),
                ("r=besselk(1200,800);",
                 6.683863362209216e-06, 0),
                ("r=besselk(0.5,1e-10);",
                 125331.41371901688, 0),
                ("r=besselk(0,1e-10);",
                 23.14178244559887, 1),
                ("r=besselk(0,800);", 0.0, 0),
                ("r=besselk(0,1/0);", 0.0, 0),
                ("r=besselk(3,1/0);", 0.0, 0)):
            self.check(src, want, ulp=ulp)
        self.check("r=besselk(0/0,1);")
        self.check("r=besselk(0,0/0);")

    def test_scalar_general(self):
        for src, want, ulp in (
                ("r=besselk(0.5,2);",
                 0.11993777196806145, 1),
                ("r=besselk(1.5,1);",
                 0.9221370088957891, 1),
                ("r=besselk(1,10);",
                 1.8648773453825585e-05, 1),
                ("r=besselk(2.5,4.5);",
                 0.011911345691373797, 1),
                ("r=besselk(100,10);",
                 4.596674084269528e+85, 1),
                ("r=besselk(0.1,0.1);",
                 2.4670534102276833, 1),
                ("r=besselk(20,20);",
                 5.543111636125816e-06, 0),
                ("r=besselk(3,3);",
                 0.12217037575718356, 1)):
            self.check(src, want, ulp=ulp)

    def test_negative_order(self):
        # K_-nu(z) = K_nu(z) for every real
        # order, compiled exactly.
        self.check("r=besselk(-2,3);",
                   0.06151045847174204)
        self.check("r=besselk(-0.5,1);",
                   0.46106850444789454)
        self.check("r=besselk(-1,0);", math.inf)
        self.check("r=besselk(-1200,800);",
                   6.683863362209216e-06)

    def test_fallbacks_and_errors(self):
        # The scale form, a second requested
        # output, a complex or logical
        # operand, an array operand, a
        # negative z, an infinite order and
        # either compiled cap exceeded stay
        # with the interpreter and its exact
        # answers.
        self.check("r=besselk(0,1000,1);",
                   0.03962832160075421,
                   path="interpreter")
        self.check("r=besselk(0,1,1);",
                   1.1444630798068949,
                   path="interpreter")
        self.check("[i,e]=besselk(0,1); r=i;",
                   0.42102443824070834,
                   path="interpreter")
        self.check("[i,e]=besselk(0,1e-320); r=e;",
                   2.0, path="interpreter")
        self.check("r=besselk(0+0i,1);",
                   path="interpreter")
        self.check("r=besselk(0,1+0i);",
                   path="interpreter")
        self.check("r=besselk(true,1);",
                   0.6019072301972346,
                   path="interpreter")
        self.check("r=besselk(0,true);",
                   0.42102443824070834,
                   path="interpreter")
        self.check("a=[1 2]; b=besselk(0,a);"
                   " r=b(2);",
                   0.11389387274953341,
                   path="interpreter")
        self.check("a=[0 1]; b=besselk(a,1);"
                   " r=b(2);",
                   0.6019072301972346,
                   path="interpreter")
        self.check("r=besselk(0,-1);",
                   path="interpreter")
        self.check("r=besselk(2,-1);",
                   path="interpreter")
        self.check("r=besselk(1/0,1);",
                   path="interpreter")
        self.check("r=besselk(-1/0,1);",
                   path="interpreter")
        self.check("r=besselk(1/0,1/0);",
                   path="interpreter")
        self.check("r=besselk(0,1000);", 0.0,
                   path="interpreter")
        self.check("r=besselk(0,801);", 0.0,
                   path="interpreter")
        self.check("r=besselk(10001,1);", math.inf,
                   path="interpreter")
        self.check("r=besselk(-10001,1);", math.inf,
                   path="interpreter")
        self.check("r=besselk(0,1i);",
                   path="interpreter")
        for src in ("r=besselk(1i,1);",
                    "r=besselk('a',1);",
                    "r=besselk(0,'a');",
                    "r=besselk();",
                    "r=besselk(0);",
                    "r=besselk(0,1,2);",
                    "r=besselk(0,1,0,2);",
                    "[x,y,z]=besselk(0,1); r=x;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("besselk=[10 20 30];"
                   " r=besselk(2);", 20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-besselk-599-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(besselk(0,1)),"
                " disp(besselk(1,2)),"
                " disp(besselk(0,0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["0.421024", "0.139866", "Inf"])
            build_standalone("disp(besselk(0,1000))",
                             out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 1)
            build_standalone("disp(besselk(0,-1))",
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
                   " y=besselk(nu,z);" + self._FOLD +
                   " end r=h;")
            value, path = run_aot(src, "r")
            self.assertEqual(path, "compiled")
            interp = float(
                run_source(src).env["r"].ravel()[0])
            self.assertEqual(value, interp, expr)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:30000,"
               " s=s+besselk(0.11+mod(k,179)/100,"
               " 1.11+mod(k,179)/100);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-besselk-599-") as td:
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
        print(f"besselk hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
