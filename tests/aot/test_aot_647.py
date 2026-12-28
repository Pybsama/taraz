#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for ellipj (step 647).

MathWorks' [sn, cn, dn] = ellipj(u, m,
tol) is the Jacobi elliptic functions
elementwise for the parameter m in
[0, 1], the tol form accepted; with one
requested output it is sn(u | m) alone.
legendre is matrix-valued and besselh
complex-valued, so neither fits the
real scalar subset; ellipj was
documented in DOCS-fa.md and
FUNCTIONS-en.md, present in the
interpreter as scipy.special.ellipj
behind a real-only u check and an m
domain check, and absent from aot.py
by grep; the step-643 sibling
ellipeinc supplied the shape. This
step adds no builtin and no ext file;
the two-argument real scalar call with
one requested output compiles, as
taraz_ellipj through _CALL2, and so
does the assignment array form
d = ellipj(u, m) with an array
variable in either operand, scalar
broadcast or arrays of one shape. The
tol form, the cn and dn outputs (every
multi-output call), a complex or
logical operand, a string, a
row-against-column table, a nested
array expression and a wrong arity
stay with the interpreter and its
exact answers and errors. The compiled
domain is m in [0, 1] and |u| <= 1e6
(m = 1 tanh at any finite u), plus the
NaN and infinite specials; m outside
[0, 1] and a larger |u| exit with the
fallback code, so the interpreter's
domain error or answer stands for the
whole program; standalone reports and
exits 1. The value reduces u by the
period 4 K(m) and the fold
sn(2K - r) = sn(r) in double-double,
K(m) itself by the double-double AGM
(the pair gap must close to
double-double rounding: a 1e-17 gap
left K wrong by about 2e-18 at m near
0.67), rerunning the reduction in
__float128 when the reduced r is tiny
beside |u|, where double-double
cancellation leaves an absolute floor
near |u| 2^-105 in r (57 ulp of a
1.5e-16 result at u near -195 in the
first sweep); then the descending AGM
in long double, phi_N = 2^N a_N r and
backward phi_{i-1} = (phi_i +
asin((c_i/a_i) sin phi_i)) / 2, sn =
sin phi_0, rounded once at the end.
Specials as the interpreter: a NaN in
either argument is the canonical NaN
(m outside [0, 1] still errors first,
even for a NaN u), an infinite u is
NaN at every m, ellipj(u, 0) is sin u,
ellipj(u, 1) is tanh u, and a zero u
keeps its sign. Sweep: 200,000 seeded
points (seed 64711) across central,
m near 1 beside K multiples, m near 0,
multi-period and large-u, near zero
crossings, small u, m extremes and u
near +-K regimes, the shipped helper
extracted from aot.py and built with
cc -O2 -lm; 20,000 of them (every
tenth) checked against mpmath ellipfun
sn at 60 digits, 19,989 exact and the
rest 1 ulp, none over; the remaining
180,000 were not individually
mpmath-checked. On the same 20,000
checked points the interpreter
(scipy) differs on 10,942, is over
1 ulp on 7,454, answers |sn| > 1 on
788 and the wrong sign on 413 (worst
u = -38.86861851780979,
m = 0.9999999999112217, interpreter
-1.0000000000221947 against the true
0.9999999999999974); the interpreter's
behaviour is unchanged.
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
class TestAotEllipj_647(unittest.TestCase):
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
        # (mpmath ellipfun sn at 60 digits on
        # the exact double arguments), ulp=1
        # where the compiled form may sit
        # 1 ulp off.
        for src, want, ulp in (
                ("r=ellipj(0,0.5);", 0.0, 0),
                ("r=ellipj(-0,0.5);", -0.0, 0),
                ("r=ellipj(-0,1);", -0.0, 0),
                ("r=ellipj(1,0);",
                 0.8414709848078965, 1),
                ("r=ellipj(1,1);",
                 0.7615941559557649, 1),
                ("r=ellipj(1,0.5);",
                 0.8030018248956439, 1),
                ("r=ellipj(-1,0.5);",
                 -0.8030018248956439, 1),
                ("r=ellipj(0.5,0.25);",
                 0.4750829360285365, 1),
                ("r=ellipj(0.1,0.9);",
                 0.09968452956968082, 1),
                ("r=ellipj(2,0.5);",
                 0.9946623253580177, 1),
                ("r=ellipj(10,0.5);",
                 0.8588125059527787, 1),
                ("r=ellipj(100,0.5);",
                 0.11960192815774341, 1),
                ("r=ellipj(1e6,0.5);",
                 0.8547923424610302, 1),
                ("r=ellipj(-1e6,0.5);",
                 -0.8547923424610302, 1),
                ("r=ellipj(1,1-2^-53);",
                 0.7615941559557649, 1),
                ("r=ellipj(3,0.999999);",
                 0.9950549950479006, 1),
                ("r=ellipj(0.001,0.5);",
                 0.0009999997500000687, 1),
                ("r=ellipj(5e-324,0.5);", 5e-324, 0)):
            self.check(src, want, ulp=ulp)
        self.check("r=ellipj(0/0,0.5);")
        self.check("r=ellipj(1,0/0);")
        self.check("r=ellipj(1/0,0.5);")
        self.check("r=ellipj(-1/0,1);")
        self.check("r=ellipj(1/0,0);")

    def test_array_forms(self):
        # Array variable in either operand,
        # scalar broadcast, arrays of one
        # shape, in place, a matrix shape
        # preserved, an empty array.
        self.check("a=[0.5 1]; b=ellipj(a,0.5);"
                   " r=b(2);",
                   0.8030018248956439, ulp=1)
        self.check("a=[0.25 0.5]; b=ellipj(1,a);"
                   " r=b(2);",
                   0.8030018248956439, ulp=1)
        self.check("a=[1 0.5]; c=[0.5 0.25];"
                   " b=ellipj(a,c); r=b(1);",
                   0.8030018248956439, ulp=1)
        self.check("a=[0.2 0.3]; b=ellipj(a,0.5);"
                   " b=ellipj(b,0.5); r=b(1);",
                   path="compiled")
        self.check("a=[0.5 1;0.2 0.3];"
                   " b=ellipj(a,0.5); r=b(2,2);",
                   path="compiled")
        self.check("a=zeros(0,3); b=ellipj(a,0.5);"
                   " r=size(b,2);", 3.0)
        # A row-against-column table, a
        # nested array expression and a
        # literal array stay with the
        # interpreter.
        self.check("a=[0.5;1]; c=[0.2 0.3];"
                   " d=ellipj(a,c); r=d(2,2);",
                   path="interpreter")
        self.check("a=[0.5 1]; b=ellipj(a+1,0.5);"
                   " r=b(1);", path="interpreter")
        self.check("b=ellipj([0.5 1],0.5);"
                   " r=b(2);", path="interpreter")

    def test_fallbacks_and_errors(self):
        # The tol form, the cn and dn
        # outputs, a complex or logical
        # operand and a u past the cap stay
        # with the interpreter and its exact
        # answers.
        self.check("r=ellipj(1,0.5,1e-12);",
                   path="interpreter")
        self.check("[a,b,c]=ellipj(1,0.5); r=b;",
                   path="interpreter")
        self.check("[a,b,c]=ellipj(1,0.5); r=c;",
                   path="interpreter")
        self.check("[a,b]=ellipj(1,0.5); r=b;",
                   path="interpreter")
        self.check("r=ellipj(1+0i,0.5);",
                   path="interpreter")
        self.check("r=ellipj(true,0.5);",
                   path="interpreter")
        self.check("r=ellipj(1,true);",
                   path="interpreter")
        self.check("r=ellipj(1,false);",
                   path="interpreter")
        self.check("a=[true false];"
                   " b=ellipj(a,0.5); r=b(1);",
                   path="interpreter")
        self.check("r=ellipj(1e7,0.5);",
                   path="interpreter")
        self.check("r=ellipj(-1e7,0.5);",
                   path="interpreter")
        for src in ("r=ellipj('a',0.5);",
                    "r=ellipj(1,'a');",
                    "r=ellipj();",
                    "r=ellipj(1);",
                    "r=ellipj(1,0.5,1e-12,2);",
                    "r=ellipj(1,0.5,0);",
                    "r=ellipj(1+1i,0.5);",
                    "r=ellipj(1,-0.1);",
                    "r=ellipj(1,1.1);",
                    "r=ellipj(1,1/0);",
                    "r=ellipj(0/0,2);",
                    "a=[0.5 1.1]; b=ellipj(1,a);"
                    " r=b(1);",
                    "[a,b,c,d]=ellipj(1,0.5);"
                    " r=a;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("ellipj=[10 20 30];"
                   " r=ellipj(2);", 20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-ellipj-647-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(ellipj(1,0.5)),"
                " disp(ellipj(2,0.5)),"
                " disp(ellipj(0,0.5))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["0.803002", "0.994662", "0"])
            build_standalone("disp(ellipj(1,1.1))",
                             out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 1)
            build_standalone(
                "a=[0.5 1]; b=ellipj(a,0.5);"
                " disp(b(2))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(run.stdout.strip(),
                             "0.803002")

    _FOLD = (" c=mod(floor(pow2(y+10,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases in each regime; the
        # fold quantizes to 1/1024, far above
        # the interpreter gap at these
        # arguments, so the fold agrees.
        for expr in ("x=0.11+mod(s,1793)/10000;"
                     " a=mod(s,997)/1000;"
                     " y=ellipj(x,a);",
                     "x=1.11+mod(s,1793)/1000;"
                     " a=mod(s,997)/1000;"
                     " y=ellipj(x,a);"):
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
               " s=s+ellipj(0.11+mod(k,179)/250,0.5);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-ellipj-647-") as td:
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
        print(f"ellipj hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
