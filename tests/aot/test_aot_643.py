#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for ellipeinc (step 643).

MathWorks' ellipeinc(phi, m, tol) is
the incomplete elliptic integral of
the second kind E(phi | m),
elementwise for the parameter m in
[0, 1], the tol form accepted. It was
documented in DOCS-fa.md and
FUNCTIONS-en.md, present in the
interpreter as scipy.special.
ellipeinc behind a real-only phi
check and an m domain check, and
absent from aot.py by grep; the
step-639 sibling ellipkinc supplied
the shape. This step adds no builtin
and no ext file; the two-argument
real scalar call with one requested
output compiles, as taraz_ellipeinc
through _CALL2, and so does the
assignment array form
d = ellipeinc(phi, m) with an array
variable in either operand, scalar
broadcast or arrays of one shape. The
tol form, a second requested output,
a complex or logical operand, a
string, a row-against-column table,
a nested array expression and a
wrong arity stay with the interpreter
and its exact answers and errors. The
compiled domain is m in [0, 1] and
|phi| <= 1e6, plus the NaN and
infinite specials; m outside [0, 1]
and a larger |phi| exit with the
fallback code, so the interpreter's
domain error or answer stands for the
whole program; standalone reports and
exits 1. The value reduces
phi = n pi + r with |r| <= pi/2 in
double-double, so E(phi | m) is
2 n E(m) + E(r | m) with E(m) the
AGM series in long double (1 at
m = 1) and E(r | m) = sin r
RF(cos^2 r, cos^2 r + (1 - m)
sin^2 r, 1) - (m/3) sin^3 r
RD(cos^2 r, cos^2 r + (1 - m)
sin^2 r, 1) by Carlson duplication
in long double, rounded once at the
end; sin and cos of r are sinl/cosl
when n is 0 and the step-639
double-double Taylor otherwise. The
AGM series stops on the term just
added: its coefficient doubles each
step, so running to a long-double
ulp agreement of the means let ulp
noise grow into the sum (2.9e-9 at
m near 0.965 in the first sweep,
57 of 20,000 checked points over
1 ulp, before the guard). Specials
as the interpreter: a NaN in either
argument is the canonical NaN, an
infinite phi is the signed Inf,
ellipeinc(phi, 0) is phi, and a zero
phi keeps its sign only at m = 0 and
answers +0 otherwise. Sweep: 200,000
seeded points (seed 64311) across
central, near-pi/2 beside m near 1,
m near 0, multi-period, large-phi,
large-phi near an odd pi/2 multiple
beside m near 1, small phi and m at
1 or 1 - 2^-53 regimes, the shipped
helper extracted from aot.py and
built with cc -O2 -lm; 20,000 of
them (every tenth) checked against
mpmath ellipe at 60 digits, 19,969
exact and the rest 1 ulp, none over,
no Inf mismatch; the remaining
180,000 were not individually
mpmath-checked. On the same 20,000
checked points the interpreter
differs on 9,171 by up to 6 ulp
(worst phi = -0.24494366772880327,
m = 0.10632156245997426, interpreter
-0.24468611544252145 against the
true -0.24468611544252128); the
interpreter's behaviour is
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
class TestAotEllipeinc_643(unittest.TestCase):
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
        # (mpmath ellipe at 80 digits on
        # the exact double arguments),
        # ulp=1 where the compiled form may
        # sit 1 ulp off.
        for src, want, ulp in (
                ("r=ellipeinc(0,0.5);", 0.0, 0),
                ("r=ellipeinc(-0,0);", -0.0, 0),
                ("r=ellipeinc(-0,0.5);", 0.0, 0),
                ("r=ellipeinc(-0,1);", 0.0, 0),
                ("r=ellipeinc(1,0);", 1.0, 0),
                ("r=ellipeinc(pi/2,0);",
                 1.5707963267948966, 0),
                ("r=ellipeinc(5e-324,0.5);",
                 5e-324, 0),
                ("r=ellipeinc(1,0.5);",
                 0.92732988362444, 1),
                ("r=ellipeinc(-1,0.5);",
                 -0.92732988362444, 1),
                ("r=ellipeinc(0.5,0.25);",
                 0.4950017030164152, 1),
                ("r=ellipeinc(0.1,0.9);",
                 0.09985009752780247, 1),
                ("r=ellipeinc(pi/2,0.5);",
                 1.3506438810476755, 1),
                ("r=ellipeinc(1,1);",
                 0.8414709848078965, 1),
                ("r=ellipeinc(pi/2,1);", 1.0, 1),
                ("r=ellipeinc(-pi/2,1);", -1.0, 1),
                ("r=ellipeinc(pi/2,1-2^-53);",
                 1.000000000000001, 1),
                ("r=ellipeinc(2,0.5);",
                 1.6628951029536017, 1),
                ("r=ellipeinc(2,1);",
                 1.0907025731743183, 1),
                ("r=ellipeinc(-2,1);",
                 -1.0907025731743183, 1),
                ("r=ellipeinc(pi,0.5);",
                 2.701287762095351, 1),
                ("r=ellipeinc(3*pi/2,0.5);",
                 4.051931643143027, 1),
                ("r=ellipeinc(2*pi,0.5);",
                 5.402575524190702, 1),
                ("r=ellipeinc(100,0.5);",
                 85.9222749732531, 1),
                ("r=ellipeinc(1e6,0.5);",
                 859846.5537369298, 1),
                ("r=ellipeinc(-1e6,0.5);",
                 -859846.5537369298, 1),
                ("r=ellipeinc(1/0,0.5);",
                 math.inf, 0),
                ("r=ellipeinc(-1/0,1);",
                 -math.inf, 0)):
            self.check(src, want, ulp=ulp)
        self.check("r=ellipeinc(0/0,0.5);")
        self.check("r=ellipeinc(1,0/0);")

    def test_array_forms(self):
        # Array variable in either operand,
        # scalar broadcast, arrays of one
        # shape, in place, a matrix shape
        # preserved, an empty array.
        self.check("a=[0.5 1]; b=ellipeinc(a,0.5);"
                   " r=b(2);",
                   0.92732988362444, ulp=1)
        self.check("a=[0.25 0.5]; b=ellipeinc(1,a);"
                   " r=b(2);",
                   0.92732988362444, ulp=1)
        self.check("a=[1 0.5]; c=[0.5 0.25];"
                   " b=ellipeinc(a,c); r=b(1);",
                   0.92732988362444, ulp=1)
        self.check("a=[0.2 0.3]; b=ellipeinc(a,0.5);"
                   " b=ellipeinc(b,0.5); r=b(1);",
                   path="compiled")
        self.check("a=[0.5 1;0.2 0.3];"
                   " b=ellipeinc(a,0.5); r=b(2,2);",
                   path="compiled")
        self.check("a=zeros(0,3); b=ellipeinc(a,0.5);"
                   " r=size(b,2);", 3.0)
        # A row-against-column table, a
        # nested array expression and a
        # literal array stay with the
        # interpreter.
        self.check("a=[0.5;1]; c=[0.2 0.3];"
                   " d=ellipeinc(a,c); r=d(2,2);",
                   path="interpreter")
        self.check("a=[0.5 1]; b=ellipeinc(a+1,0.5);"
                   " r=b(1);", path="interpreter")
        self.check("b=ellipeinc([0.5 1],0.5);"
                   " r=b(2);", path="interpreter")

    def test_fallbacks_and_errors(self):
        # The tol form, a complex or logical
        # operand and a phi past the cap
        # stay with the interpreter and its
        # exact answers.
        self.check("r=ellipeinc(1,0.5,1e-12);",
                   path="interpreter")
        self.check("r=ellipeinc(1+0i,0.5);",
                   path="interpreter")
        self.check("r=ellipeinc(true,0.5);",
                   path="interpreter")
        self.check("r=ellipeinc(1,true);",
                   path="interpreter")
        self.check("r=ellipeinc(1,false);", 1.0,
                   path="interpreter")
        self.check("a=[true false];"
                   " b=ellipeinc(a,0.5); r=b(1);",
                   path="interpreter")
        self.check("r=ellipeinc(1e7,0.5);",
                   path="interpreter")
        self.check("r=ellipeinc(-1e7,0.5);",
                   path="interpreter")
        for src in ("r=ellipeinc('a',0.5);",
                    "r=ellipeinc(1,'a');",
                    "r=ellipeinc();",
                    "r=ellipeinc(1);",
                    "r=ellipeinc(1,0.5,1e-12,2);",
                    "r=ellipeinc(1,0.5,0);",
                    "r=ellipeinc(1+1i,0.5);",
                    "r=ellipeinc(1,-0.1);",
                    "r=ellipeinc(1,1.1);",
                    "r=ellipeinc(1,1/0);",
                    "a=[0.5 1.1]; b=ellipeinc(1,a);"
                    " r=b(1);",
                    "[y,z]=ellipeinc(1,0.5); r=y;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("ellipeinc=[10 20 30];"
                   " r=ellipeinc(2);", 20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-ellipeinc-643-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(ellipeinc(1,0.5)),"
                " disp(ellipeinc(pi/2,0.5)),"
                " disp(ellipeinc(0,0.5))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["0.92733", "1.35064", "0"])
            build_standalone("disp(ellipeinc(1,1.1))",
                             out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 1)
            build_standalone(
                "a=[0.5 1]; b=ellipeinc(a,0.5);"
                " disp(b(2))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(run.stdout.strip(),
                             "0.92733")

    _FOLD = (" c=mod(floor(pow2(y+10,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases in each regime; the
        # fold quantizes to 1/1024, far above
        # the interpreter gap at these
        # arguments, so the fold agrees.
        for expr in ("x=0.11+mod(s,1793)/10000;"
                     " a=mod(s,997)/1000;"
                     " y=ellipeinc(x,a);",
                     "x=1.11+mod(s,1793)/1000;"
                     " a=mod(s,997)/1000;"
                     " y=ellipeinc(x,a);"):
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
               " s=s+ellipeinc(0.11+mod(k,179)/250,0.5);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-ellipeinc-643-") as td:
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
        print(f"ellipeinc hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
