#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for bessely (step 603).

MathWorks' [Y, ierr] = bessely(nu, Z,
scale) is the Bessel function of the
second kind Y_nu(Z) for real nu,
elementwise in Z, scale 1 the
exp(-abs(imag Z)) scaling and ierr 2
on overflow. It was present in the
interpreter and absent from aot.py, its
absence shown by grep (besseli compiles
since step 595 and besselk since step
599). The interpreter already has it as
scipy.special.yv/yve behind a real-only
nu check (a complex nu with nonzero
imaginary part errors, 0+0i is
accepted, a logical operand converts),
so this step adds no builtin and no ext
file; the two-argument real scalar call
with one requested output compiles, as
taraz_bessely through _CALL2, and so
does the assignment array form
b = bessely(nu, Z) with an array
variable on either side, a scalar
broadcast or two arrays of one shape.
The scale form, a second requested
output, a complex or logical operand,
a string, a row-against-column table,
a nested array expression and a wrong
arity stay with the interpreter and its
exact answers and errors. The compiled
domain is nu in [0, 10000] and z in
[0, 800] after the exact integer
reduction Y_-n(z) = (-1)^n Y_n(z); a
negative non-integer order, a negative
z (the complex branch), an infinite
order and either cap exceeded exit
with the fallback code, so the
interpreter's answer stands for the
whole program; standalone reports and
exits 1. With nu = n + f, f in
[-0.5, 0.5), the base pair Y_f and
Y_{f+1} is formed and Y_nu follows by
the forward recurrence, stable because
Y is the dominant solution once the
order passes z. For z <= 28 the base
pair comes from Y_mu = (cos(mu pi)
J_mu - J_-mu)/sin(mu pi) with the
defining J series, the cancellation
e^z/2 of that series against
1/|sin(pi f)| at near-integer order
carried in double-long-double
arithmetic (pairs of long doubles,
about 128 bits, Dekker splitting), the
prefactor through a Stirling lgamma
shifted by 16 with every f + j formed
as a pair; where the amplification
e^z/(2|sin(pi f)|) is at most 300 the
same form runs in plain long double,
where |f| < 1e-9 at z > 8 the integer
base pair plus f times a central
difference of the pair form at
delta = 1e-4 stands, and f = 0 is the
logarithmic Y_0/Y_1 series in pairs.
For z > 28 the base pair is the Hankel
asymptotic P/Q series at optimal
truncation, the phase reduced modulo
2 pi in pairs. Where the result lands
within 0.02 of the amplitude scale
the long-double absolute error would
be many ulp of the small result near
a zero of Y, so the base pair and the
recurrence are redone in
double-double pairs (about 106 bits;
the long-double pairs below 1e-10 of
the scale). Specials as the
interpreter: bessely(nu, 0) is -Inf
for nu >= 0, bessely(-1, 0) is +Inf
through the reduction, bessely(nu,
Inf) is NaN and a NaN in either
argument answers the canonical NaN.
Catalogued on this machine, the
compiled helper itself extracted from
aot.py and built with cc -O2 -lm,
301,100 seeded points (seed 60311:
60,000 nu uniform [0, 20] with z
uniform [0, 20], 40,000 nu [0, 100]
with z [0, 100], 30,000 nu [0, 5]
with z [100, 800], 30,000 nu
[0, 1200] with z [0, 800], 30,000 nu
and z each log-uniform [1e-8, 10],
30,000 nu [0, 2] with z log-uniform
[1e-300, 1], 30,000 nu [900, 1300]
with z [700, 800], 30,000 integer or
half-integer nu in [0, 50.5] with z
[0, 800], 20,000 nu [0, 10000] with z
[0, 800] and 1,100 nextafter steps
upward in z, 100 each from
(0, 0.001), (0, 1), (0.5, 1), (1, 2),
(2, 10), (0, 100), (10, 100),
(0, 700), (100, 799), (1200, 799) and
(0.5, 1e-10)), against mpmath's
bessely at 40 digits, cross-checked
against 80 digits on 80 seeded points
(nu in [0, 30], z log-uniform
[1e-20, 794]), bit-identical on all
80: here the compiled form is the
more accurate of the two, recorded
not hidden. Compiled differs from
the reference on 949 of 272,260
finite points by at most 1 ulp
everywhere, and no NaN, Inf, sign or
zero mismatch anywhere in the sweep.
The interpreter differs on 248,162 of
272,020 finite points by up to
1,812,585 ulp (worst nu =
80.14747064414225, z =
84.2249448330407, interpreter
2.1551096650460067e-05 against the
true 2.155109664431879e-05, near the
order-equals-argument transition),
and answers -Inf against a finite
reference on 240 points (worst nu =
807.6815063250745, z =
251.83474773103381, interpreter -Inf
against the finite
-1.7544774455128585e+308), and
bessely(0, 1), bessely(0.5, 1),
bessely(0, 100), bessely(2, 700),
bessely(1200, 800) and
bessely(100, 10) are 3, 1, 1, 2, 83
and 157 ulp off on the interpreter
side, the compiled form exact at
every one of those. Compiled against
the interpreter differs on 248,397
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
class TestAotBessely_603(unittest.TestCase):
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
                ("r=bessely(0,0);", -math.inf, 0),
                ("r=bessely(1,0);", -math.inf, 0),
                ("r=bessely(0.5,0);", -math.inf, 0),
                ("r=bessely(0,-0);", -math.inf, 0),
                ("r=bessely(0,1);",
                 0.08825696421567696, 1),
                ("r=bessely(1,1);",
                 -0.7812128213002887, 1),
                ("r=bessely(0.5,1);",
                 -0.4310988680183761, 1),
                ("r=bessely(1,2);",
                 -0.10703243154093754, 1),
                ("r=bessely(2,1);",
                 -1.6506826068162543, 1),
                ("r=bessely(0,2);",
                 0.5103756726497451, 1),
                ("r=bessely(0,10);",
                 0.055671167283599395, 1),
                ("r=bessely(5,5);",
                 -0.4536948224911019, 1),
                ("r=bessely(10,1);",
                 -121618014.27868919, 1),
                ("r=bessely(0,100);",
                 -0.07724431336508315, 1),
                ("r=bessely(0,700);",
                 0.02949430818089382, 1),
                ("r=bessely(2,700);",
                 -0.02947628149111824, 1),
                ("r=bessely(1200,800);",
                 -3.563134827780733e+111, 1),
                ("r=bessely(0.5,1e-10);",
                 -79788.45608028653, 1),
                ("r=bessely(0,1e-10);",
                 -14.732516272697241, 1),
                ("r=bessely(0,800);",
                 0.026769572592398646, 1)):
            self.check(src, want, ulp=ulp)
        self.check("r=bessely(0,1/0);")
        self.check("r=bessely(0/0,1);")
        self.check("r=bessely(0,0/0);")

    def test_scalar_general(self):
        for src, want in (
                ("r=bessely(0.5,2);",
                 0.23478571040624846),
                ("r=bessely(1.5,1);",
                 -1.1024955751601793),
                ("r=bessely(1,10);",
                 0.24901542420695388),
                ("r=bessely(2.5,4.5);",
                 0.17757677311265982),
                ("r=bessely(100,10);",
                 -4.849148271180607e+85),
                ("r=bessely(0.1,0.1);",
                 -1.6824409186997127),
                ("r=bessely(20,20);",
                 -0.28548945860020347),
                ("r=bessely(3,3);",
                 -0.5385416161050316)):
            self.check(src, want, ulp=1)

    def test_negative_integer_order(self):
        # Y_-n(z) = (-1)^n Y_n(z), compiled
        # exactly; a negative non-integer
        # order stays with the interpreter.
        self.check("r=bessely(-1,1);",
                   0.7812128213002887, ulp=1)
        self.check("r=bessely(-2,3);",
                   -0.16040039348492374, ulp=1)
        self.check("r=bessely(-1,0);", math.inf)
        self.check("r=bessely(-0.5,1);",
                   path="interpreter")
        self.check("r=bessely(-0.5,0);",
                   path="interpreter")

    def test_array_forms(self):
        # Scalar broadcast either side, two
        # arrays of one shape, in place, and
        # a matrix shape preserved.
        self.check("a=[1 2 3]; b=bessely(0,a);"
                   " r=b(2);",
                   0.5103756726497451, ulp=1)
        self.check("a=[0 1 2]; b=bessely(a,1);"
                   " r=b(3);",
                   -1.6506826068162543, ulp=1)
        self.check("a=[0 1]; z=[1 2];"
                   " b=bessely(a,z); r=b(2);",
                   -0.10703243154093754, ulp=1)
        self.check("a=[1 2]; b=bessely(0,a);"
                   " b=bessely(1,b); r=b(1);",
                   path="compiled")
        self.check("a=[1 2;3 4];"
                   " b=bessely(0.5,a); r=b(2,2);",
                   path="compiled")
        self.check("a=zeros(0,3);"
                   " b=bessely(0,a); r=size(b,2);",
                   3.0)
        # A row-against-column table, a
        # nested array expression and a
        # literal array stay with the
        # interpreter.
        self.check("a=[0;1]; z=[1 2];"
                   " b=bessely(a,z); r=b(2,2);",
                   path="interpreter")
        self.check("a=[1 2]; b=bessely(0,a+1);"
                   " r=b(1);", path="interpreter")
        self.check("b=bessely(0,[1 2]); r=b(2);",
                   path="interpreter")
        # An element outside the compiled
        # domain falls back whole.
        self.check("a=[1 -1]; b=bessely(0,a);"
                   " r=b(1);", path="interpreter")
        self.check("a=[1 1000]; b=bessely(0,a);"
                   " r=b(1);", path="interpreter")

    def test_fallbacks_and_errors(self):
        # The scale form, a second requested
        # output, a complex or logical
        # operand, a negative z, an infinite
        # order and either compiled cap
        # exceeded stay with the interpreter
        # and its exact answers.
        self.check("r=bessely(0,1,1);",
                   path="interpreter")
        self.check("[y,e]=bessely(0,1); r=y;",
                   path="interpreter")
        self.check("[y,e]=bessely(0,0); r=e;",
                   2.0, path="interpreter")
        self.check("r=bessely(0+0i,1);",
                   path="interpreter")
        self.check("r=bessely(0,1+0i);",
                   path="interpreter")
        self.check("r=bessely(true,1);",
                   path="interpreter")
        self.check("r=bessely(0,true);",
                   path="interpreter")
        self.check("a=[true false];"
                   " b=bessely(a,1); r=b(1);",
                   path="interpreter")
        self.check("r=bessely(0,-1);",
                   path="interpreter")
        self.check("r=bessely(2,-3);",
                   path="interpreter")
        self.check("r=bessely(1/0,1);",
                   path="interpreter")
        self.check("r=bessely(0,801);",
                   path="interpreter")
        self.check("r=bessely(10001,1);",
                   path="interpreter")
        self.check("r=bessely(-10001,1);",
                   path="interpreter")
        self.check("r=bessely(0,1i);",
                   path="interpreter")
        for src in ("r=bessely(1i,1);",
                    "r=bessely('a',1);",
                    "r=bessely(0,'a');",
                    "r=bessely();",
                    "r=bessely(0);",
                    "r=bessely(0,1,2);",
                    "r=bessely(0,1,0,2);",
                    "[x,y,z]=bessely(0,1); r=x;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("bessely=[10 20 30];"
                   " r=bessely(2);", 20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-bessely-603-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(bessely(0,1)),"
                " disp(bessely(1,2)),"
                " disp(bessely(0,0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["0.088257", "-0.107032", "-Inf"])
            build_standalone("disp(bessely(0,1000))",
                             out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 1)
            build_standalone("disp(bessely(0,-1))",
                             out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 1)
            build_standalone(
                "a=[1 2]; b=bessely(0,a); disp(b(2))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(run.stdout.strip(),
                             "0.510376")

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
                   " y=bessely(nu,z);" + self._FOLD +
                   " end r=h;")
            value, path = run_aot(src, "r")
            self.assertEqual(path, "compiled")
            interp = float(
                run_source(src).env["r"].ravel()[0])
            self.assertEqual(value, interp, expr)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:30000,"
               " s=s+bessely(0.11+mod(k,179)/100,"
               " 1.11+mod(k,179)/100);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-bessely-603-") as td:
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
        print(f"bessely hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
