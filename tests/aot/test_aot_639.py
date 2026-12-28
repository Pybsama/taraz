#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for ellipkinc (step 639).

MathWorks' ellipkinc(phi, m, tol) is
the incomplete elliptic integral of
the first kind F(phi | m), elementwise
for the parameter m in [0, 1], the tol
form accepted. Every candidate named
for this step (expint, psi, erfcx,
erfinv, gammaln, besseli, ellipke and
airy) was already in the compiled
subset by grep, so the step took
ellipkinc instead: documented in
DOCS-fa.md and FUNCTIONS-en.md,
present in the interpreter as
scipy.special.ellipkinc behind a
real-only phi check and an m domain
check, absent from aot.py by grep.
This step adds no builtin and no ext
file; the two-argument real scalar
call with one requested output
compiles, as taraz_ellipkinc through
_CALL2, and so does the assignment
array form d = ellipkinc(phi, m) with
an array variable in either operand,
scalar broadcast or arrays of one
shape. The tol form, a second
requested output, a complex or
logical operand, a string, a
row-against-column table, a nested
array expression and a wrong arity
stay with the interpreter and its
exact answers and errors. The
compiled domain is m in [0, 1] and
|phi| <= 1e6, plus the NaN and
infinite specials; m outside [0, 1]
and a larger |phi| exit with the
fallback code, so the interpreter's
domain error or answer stands for the
whole program; standalone reports and
exits 1. The value reduces
phi = n pi + r with |r| <= pi/2 in
double-double, so F(phi | m) is
2 n K(m) + F(r | m) with K the
long-double AGM of step 591 and
F(r | m) = sin r RF(cos^2 r,
cos^2 r + (1 - m) sin^2 r, 1) by
Carlson duplication in long double,
rounded once at the end; sin and cos
of r are sinl/cosl when n is 0 and a
double-double Taylor otherwise, where
a long-double r would lose the corner
r near pi/2 beside m near 1.
Specials as the interpreter: a NaN in
either argument is the canonical NaN,
an infinite phi is the signed Inf,
ellipkinc(phi, 0) is phi, and a zero
phi keeps its sign at m = 0 and m = 1
and answers +0 between. Sweep:
200,000 seeded points (seed 63911)
across central, near-pi/2 beside
m near 1, m near 0, multi-period,
large-phi, large-phi near an odd
pi/2 multiple beside m near 1, small
phi and m at 1 or 1 - 2^-53 regimes,
the shipped helper extracted from
aot.py and built with cc -O2 -lm;
20,000 of them (every tenth) checked
against mpmath ellipf/ellipk at 60
digits, max 1 ulp and none over, no
Inf mismatch; the remaining 180,000
were not individually mpmath-checked.
On the same 20,000 checked points the
interpreter differs on 11,560 by up
to 3,413,566 ulp (worst
phi = -241652.87771046284,
m = 0.9999999999999999, interpreter
-3039082.7656685114 against the true
-3039082.764078946). Two further
interpreter deviations stand
catalogued, the compiled form the
accurate side: at m = 1 it answers
Inf at the double pi/2 and at -pi/2,
where the true values are
38.025003373828866 and its negative
(the double pi/2 falls short of the
singularity), and +Inf for every phi
past -pi/2, where the signed value
is -Inf. The interpreter's behaviour
is unchanged.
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
class TestAotEllipkinc_639(unittest.TestCase):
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
        # (mpmath ellipf/ellipk at 80
        # digits on the exact double
        # arguments), ulp=1 where the
        # compiled form may sit 1 ulp off.
        for src, want, ulp in (
                ("r=ellipkinc(0,0.5);", 0.0, 0),
                ("r=ellipkinc(-0,0);", -0.0, 0),
                ("r=ellipkinc(-0,0.5);", 0.0, 0),
                ("r=ellipkinc(-0,1);", -0.0, 0),
                ("r=ellipkinc(1,0);", 1.0, 0),
                ("r=ellipkinc(pi/2,0);",
                 1.5707963267948966, 0),
                ("r=ellipkinc(5e-324,0.5);",
                 5e-324, 0),
                ("r=ellipkinc(1,0.5);",
                 1.0832167728451687, 1),
                ("r=ellipkinc(-1,0.5);",
                 -1.0832167728451687, 1),
                ("r=ellipkinc(0.5,0.25);",
                 0.5050887275786481, 1),
                ("r=ellipkinc(0.1,0.9);",
                 0.1001503081485352, 1),
                ("r=ellipkinc(pi/2,0.5);",
                 1.8540746773013719, 1),
                ("r=ellipkinc(1,1);",
                 1.2261911708835171, 1),
                ("r=ellipkinc(pi/2,1);",
                 38.025003373828866, 1),
                ("r=ellipkinc(-pi/2,1);",
                 -38.025003373828866, 1),
                ("r=ellipkinc(pi/2,1-2^-53);",
                 19.754694640147108, 1),
                ("r=ellipkinc(2,0.5);",
                 2.444382636061119, 1),
                ("r=ellipkinc(pi,0.5);",
                 3.7081493546027438, 1),
                ("r=ellipkinc(3*pi/2,0.5);",
                 5.562224031904115, 1),
                ("r=ellipkinc(2*pi,0.5);",
                 7.4162987092054875, 1),
                ("r=ellipkinc(100,0.5);",
                 118.11727467051986, 1),
                ("r=ellipkinc(1e6,0.5);",
                 1180340.6596790026, 1),
                ("r=ellipkinc(-1e6,0.5);",
                 -1180340.6596790026, 1),
                ("r=ellipkinc(2,1);", math.inf, 0),
                ("r=ellipkinc(-2,1);", -math.inf, 0),
                ("r=ellipkinc(1/0,0.5);",
                 math.inf, 0),
                ("r=ellipkinc(-1/0,1);",
                 -math.inf, 0)):
            self.check(src, want, ulp=ulp)
        self.check("r=ellipkinc(0/0,0.5);")
        self.check("r=ellipkinc(1,0/0);")

    def test_array_forms(self):
        # Array variable in either operand,
        # scalar broadcast, arrays of one
        # shape, in place, a matrix shape
        # preserved, an empty array.
        self.check("a=[0.5 1]; b=ellipkinc(a,0.5);"
                   " r=b(2);",
                   1.0832167728451687, ulp=1)
        self.check("a=[0.25 0.5]; b=ellipkinc(1,a);"
                   " r=b(2);",
                   1.0832167728451687, ulp=1)
        self.check("a=[1 0.5]; c=[0.5 0.25];"
                   " b=ellipkinc(a,c); r=b(1);",
                   1.0832167728451687, ulp=1)
        self.check("a=[0.2 0.3]; b=ellipkinc(a,0.5);"
                   " b=ellipkinc(b,0.5); r=b(1);",
                   path="compiled")
        self.check("a=[0.5 1;0.2 0.3];"
                   " b=ellipkinc(a,0.5); r=b(2,2);",
                   path="compiled")
        self.check("a=zeros(0,3); b=ellipkinc(a,0.5);"
                   " r=size(b,2);", 3.0)
        # A row-against-column table, a
        # nested array expression and a
        # literal array stay with the
        # interpreter.
        self.check("a=[0.5;1]; c=[0.2 0.3];"
                   " d=ellipkinc(a,c); r=d(2,2);",
                   path="interpreter")
        self.check("a=[0.5 1]; b=ellipkinc(a+1,0.5);"
                   " r=b(1);", path="interpreter")
        self.check("b=ellipkinc([0.5 1],0.5);"
                   " r=b(2);", path="interpreter")

    def test_fallbacks_and_errors(self):
        # The tol form, a complex or logical
        # operand and a phi past the cap
        # stay with the interpreter and its
        # exact answers.
        self.check("r=ellipkinc(1,0.5,1e-12);",
                   path="interpreter")
        self.check("r=ellipkinc(1+0i,0.5);",
                   path="interpreter")
        self.check("r=ellipkinc(true,0.5);",
                   path="interpreter")
        self.check("r=ellipkinc(1,true);",
                   path="interpreter")
        self.check("r=ellipkinc(1,false);", 1.0,
                   path="interpreter")
        self.check("a=[true false];"
                   " b=ellipkinc(a,0.5); r=b(1);",
                   path="interpreter")
        self.check("r=ellipkinc(1e7,0.5);",
                   path="interpreter")
        self.check("r=ellipkinc(-1e7,0.5);",
                   path="interpreter")
        for src in ("r=ellipkinc('a',0.5);",
                    "r=ellipkinc(1,'a');",
                    "r=ellipkinc();",
                    "r=ellipkinc(1);",
                    "r=ellipkinc(1,0.5,1e-12,2);",
                    "r=ellipkinc(1,0.5,0);",
                    "r=ellipkinc(1+1i,0.5);",
                    "r=ellipkinc(1,-0.1);",
                    "r=ellipkinc(1,1.1);",
                    "r=ellipkinc(1,1/0);",
                    "a=[0.5 1.1]; b=ellipkinc(1,a);"
                    " r=b(1);",
                    "[y,z]=ellipkinc(1,0.5); r=y;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("ellipkinc=[10 20 30];"
                   " r=ellipkinc(2);", 20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-ellipkinc-639-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(ellipkinc(1,0.5)),"
                " disp(ellipkinc(pi/2,0.5)),"
                " disp(ellipkinc(0,0.5))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["1.08322", "1.85407", "0"])
            build_standalone("disp(ellipkinc(1,1.1))",
                             out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 1)
            build_standalone(
                "a=[0.5 1]; b=ellipkinc(a,0.5);"
                " disp(b(2))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(run.stdout.strip(),
                             "1.08322")

    _FOLD = (" c=mod(floor(pow2(y+10,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases in each regime; the
        # fold quantizes to 1/1024, far above
        # the interpreter gap at these
        # arguments, so the fold agrees.
        for expr in ("x=0.11+mod(s,1793)/10000;"
                     " a=mod(s,997)/1000;"
                     " y=ellipkinc(x,a);",
                     "x=1.11+mod(s,1793)/1000;"
                     " a=mod(s,997)/1000;"
                     " y=ellipkinc(x,a);"):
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
               " s=s+ellipkinc(0.11+mod(k,179)/250,0.5);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-ellipkinc-639-") as td:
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
        print(f"ellipkinc hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
