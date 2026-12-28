#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for beta (step 635).

MathWorks' beta(a, b) is
Gamma(a) Gamma(b) / Gamma(a + b),
elementwise. Every candidate named for
this step (erfcx step 543, psi 551,
expm1 and log1p 447, hypot in the
early whitelist) was already in the
compiled subset by grep, so the step
took beta instead: documented in
DOCS-fa.md and FUNCTIONS-en.md,
present in the interpreter as
scipy.special.beta (complex included),
absent from aot.py by grep. This step
adds no builtin and no ext file; the
two-argument real scalar call with one
requested output compiles, as
taraz_beta through _CALL2, and so does
the assignment array form
d = beta(a, b) with an array variable
in either operand, scalar broadcast or
arrays of one shape. A second
requested output, a complex or logical
operand, a string, a row-against-column
table, a nested array expression and a
wrong arity stay with the interpreter
and its exact answers and errors. The
compiled domain is a, b positive and
finite, plus the NaN and infinite
specials; a non-positive operand exits
with the fallback code, so the
interpreter's signed and pole values
stand for the whole program;
standalone reports and exits 1. The
value is exp of betaln formed as a
long-double pair (step 627's machinery,
extracted as taraz_betaln_big_pair at
big >= 32, the step-615 pair lgamma
difference below 32 beside a tiny
operand under 0.01, and the plain
long-double lgamma difference
otherwise below 32, where the pair
form measured slower than the
interpreter), then expl in long double
rounded once to double, so overflow
answers Inf and underflow the
subnormal or +0 the true value rounds
to. beta(1, b) and beta(a, 1) are the
exact reciprocal of the other operand.
Specials as the interpreter: a NaN in
either argument is the canonical NaN,
beta(Inf, Inf) is NaN, and an infinite
operand beside a positive one is +0.
Sweep: 200,000 seeded compiled points
(seed 63511) across central, tiny,
underflow-edge, extreme-ratio, near-32,
near-1 and huge-both regimes; 20,000
of them (every tenth) checked against
mpmath exp(loggamma) at 60 digits plus
the decimal digits of the larger
operand's lgamma, max 1 ulp and none
over (438 points off by 1, no Inf
mismatch); the remaining 180,000 were
not individually mpmath-checked. On
the 18,870 checked points with a
finite nonzero reference the
interpreter differs on 14,771 by up to
25,851,930 ulp (worst a =
1.008805324666711, b =
959299.3748390815, interpreter
9.187408575762838e-07 against the true
9.187408603134634e-07), and answers a
non-finite value on 597 checked points
whose true value is finite (its
beta(5e-324, 5e-324) and
beta(1e308, 1e308) are NaN, where the
compiled form gives the true Inf and
+0); that is the interpreter's
deviation, not the compiled form's.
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
class TestAotBeta_635(unittest.TestCase):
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
        # (mpmath exp(loggamma) at 80
        # digits), ulp=1 where the compiled
        # form may sit 1 ulp off.
        for src, want, ulp in (
                ("r=beta(1,1);", 1.0, 0),
                ("r=beta(1,7);",
                 0.14285714285714285, 0),
                ("r=beta(7,1);",
                 0.14285714285714285, 0),
                ("r=beta(2,3);",
                 0.08333333333333333, 1),
                ("r=beta(3,2);",
                 0.08333333333333333, 1),
                ("r=beta(0.5,0.5);",
                 3.141592653589793, 1),
                ("r=beta(3,3);",
                 0.03333333333333333, 1),
                ("r=beta(2.5,3.5);",
                 0.03681553890925539, 1),
                ("r=beta(0.1,0.2);",
                 14.59937149276483, 1),
                ("r=beta(100,200);",
                 3.607285449794666e-84, 1),
                ("r=beta(171,171);",
                 3.0280694105736875e-104, 1),
                ("r=beta(31.9,31.9);",
                 3.923716116491342e-20, 1),
                ("r=beta(32,32);",
                 3.410410165602959e-20, 1),
                ("r=beta(0.001,0.001);",
                 1999.996714935228, 1),
                ("r=beta(1000,2);",
                 9.99000999000999e-07, 1),
                ("r=beta(5e-324,5e-324);",
                 math.inf, 0),
                ("r=beta(1e308,1e308);", 0.0, 0),
                ("r=beta(1/0,2);", 0.0, 0),
                ("r=beta(2,1/0);", 0.0, 0)):
            self.check(src, want, ulp=ulp)
        self.check("r=beta(1/0,1/0);")
        self.check("r=beta(0/0,2);")
        self.check("r=beta(2,0/0);")

    def test_array_forms(self):
        # Array variable in either operand,
        # scalar broadcast, arrays of one
        # shape, in place, a matrix shape
        # preserved, an empty array.
        self.check("a=[2 3]; b=beta(a,3); r=b(2);",
                   0.03333333333333333, ulp=1)
        self.check("a=[3 2]; b=beta(3,a); r=b(2);",
                   0.08333333333333333, ulp=1)
        self.check("a=[2 3]; c=[3 3];"
                   " b=beta(a,c); r=b(1);",
                   0.08333333333333333, ulp=1)
        self.check("a=[0.2 0.3]; b=beta(a,0.5);"
                   " b=beta(b,0.5); r=b(1);",
                   path="compiled")
        self.check("a=[2 3;4 5]; b=beta(a,3);"
                   " r=b(2,2);", path="compiled")
        self.check("a=zeros(0,3); b=beta(a,3);"
                   " r=size(b,2);", 3.0)
        # A row-against-column table, a
        # nested array expression and a
        # literal array stay with the
        # interpreter.
        self.check("a=[2;3]; c=[3 4];"
                   " d=beta(a,c); r=d(2,2);",
                   path="interpreter")
        self.check("a=[2 3]; b=beta(a+1,3);"
                   " r=b(1);", path="interpreter")
        self.check("b=beta([2 3],3); r=b(2);",
                   path="interpreter")
        # A non-positive element falls back
        # whole.
        self.check("a=[2 0]; b=beta(a,3); r=b(1);",
                   path="interpreter")

    def test_fallbacks_and_errors(self):
        # A complex or logical operand and a
        # non-positive operand stay with the
        # interpreter and its exact answers.
        self.check("r=beta(1+0i,2);",
                   path="interpreter")
        self.check("r=beta(1+1i,2);",
                   path="interpreter")
        self.check("r=beta(true,2);", 0.5,
                   path="interpreter")
        self.check("r=beta(2,true);", 0.5,
                   path="interpreter")
        self.check("a=[true false];"
                   " b=beta(a,2); r=b(1);",
                   path="interpreter")
        self.check("r=beta(0,1);", math.inf,
                   path="interpreter")
        self.check("r=beta(1,0);", math.inf,
                   path="interpreter")
        self.check("r=beta(-0.5,0.5);", -0.0,
                   path="interpreter")
        self.check("r=beta(2,-3);",
                   0.16666666666666666,
                   path="interpreter")
        self.check("r=beta(1/0,0);", math.inf,
                   path="interpreter")
        for src in ("r=beta('a',2);",
                    "r=beta(2,'a');",
                    "r=beta();",
                    "r=beta(2);",
                    "r=beta(2,3,4);",
                    "[y,z]=beta(2,3); r=y;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("beta=[10 20 30];"
                   " r=beta(2);", 20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-beta-635-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(beta(2,3)),"
                " disp(beta(0.5,0.5)),"
                " disp(beta(1,1))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["0.0833333", "3.14159", "1"])
            build_standalone("disp(beta(0,1))", out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 1)
            build_standalone(
                "a=[2 3]; b=beta(a,3); disp(b(2))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(run.stdout.strip(),
                             "0.0333333")

    _FOLD = (" c=mod(floor(pow2(y+10,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases in each regime; the
        # fold quantizes to 1/1024, far above
        # the interpreter gap at these
        # arguments, so the fold agrees.
        for expr in ("x=0.11+mod(s,1793)/10000;"
                     " a=1.11+mod(s,1793)/10000;"
                     " y=beta(x,a);",
                     "x=1.11+mod(s,1793)/1000;"
                     " a=2.11+mod(s,1793)/10000;"
                     " y=beta(x,a);"):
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
               " s=s+beta(0.11+mod(k,179)/250,2.3);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-beta-635-") as td:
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
        print(f"beta hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
