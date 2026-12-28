#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for betaincinv (step 619).

MathWorks' betaincinv(y, a, b, tail) is
the inverse incomplete beta: x such that
betainc(x, a, b) = y, 'lower' the default
and 'upper' the integral from x to 1, the
upper form existing so a y close to 0
need not be subtracted from 1. It was
present in the interpreter and absent
from aot.py, its absence shown by grep.
The interpreter already has it as
scipy.special.betaincinv behind real-only
checks (y in [0, 1], a and b positive; a
complex operand with nonzero imaginary
part errors, 0.5+0i is accepted, a
logical operand converts, and the upper
form is computed as betaincinv(a, b,
1-y) in double), so this step adds no
builtin and no ext file; the
three-argument real scalar call with one
requested output compiles, as
taraz_betaincinv, the exact single-quoted
'lower' / 'upper' four-argument form
compiles likewise, and so does the
assignment array form
d = betaincinv(y, a, b[, 'lower' /
'upper']) with an array variable in any
of the three operands, scalar broadcast
or arrays of one shape. A case variant
or double-quoted type, a second
requested output, a complex or logical
operand, a string, a row-against-column
table, a nested array expression and a
wrong arity stay with the interpreter
and its exact answers and errors. The
compiled domain is y in [0, 1] and a, b
in (0, 10000]; an operand outside it
exits with the fallback code, so the
interpreter's answer or error stands for
the whole program; standalone reports
and exits 1. The small tail is solved
directly, never formed by a subtraction
in double: with T = min(y, 1-y) at most
0.5 the equation is I_z(A, B) = T for
(A, B) = (a, b) or (b, a) by the form
and the side, and the answer is z or
1-z. The unknown is the logit
s = log(z / (1-z)), where dI/ds = bt =
z^A (1-z)^B / B(A, B) and z and 1-z both
stay accurate from s at either end; a
bracketed Newton iteration on
log I_z - log T with the Halley
correction, the direct side by the
step-615 switch and its pairs tail
wherever the direct upper side passes
0.5 (the complement series where
(1-z)(A+1) < 0.5, else the pairs
fraction or the small-parameter
expansion), from a logit-normal guess
(psi and trigamma of A and B) in the
central regime and the better of the
two power guesses and the mean logit
outside it. Where the long-double
residual would amplify past a few ulp
in the
answer (a tiny parameter flattening the
curve), the last steps are taken with
the residual and bt in long-double
pairs. Specials as the interpreter:
betaincinv(0, a, b) is lower +0 and
upper 1, betaincinv(1, a, b) is lower 1
and upper +0, both even for infinite or
NaN parameters (its domain checks run
first, so a negative parameter still
errors), a NaN in any argument
otherwise answers the canonical NaN,
and an infinite parameter at interior y
is NaN. Coordinator sweep: 20,000 seeded compiled points across log-tail/central regimes; on the 1,157 mpmath-50-digit-checked points in the moderate regime (a, b in [0.01, 100], y in [1e-12, 1-1e-12]) max 1 ulp, none over; the extreme regime is unverified by that sweep because mpmath's own betainc underflows to 0 there (catalogued in aot619-fa.md). The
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
class TestAotBetaincinv_619(unittest.TestCase):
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
                ("r=betaincinv(0,2,3);", 0.0, 0),
                ("r=betaincinv(0,2,3,'upper');", 1.0, 0),
                ("r=betaincinv(1,2,3);", 1.0, 0),
                ("r=betaincinv(1,2,3,'upper');", 0.0, 0),
                ("r=betaincinv(-0,2,3);", 0.0, 0),
                ("r=betaincinv(0.6875,2,3);", 0.5, 0),
                ("r=betaincinv(0.3125,2,3,'upper');",
                 0.5, 0),
                ("r=betaincinv(0.6875,2,3,'lower');",
                 0.5, 0),
                ("r=betaincinv(0.5,2,3);",
                 0.38572756813238956, 1),
                ("r=betaincinv(0.3,2,5);",
                 0.18180347131894917, 1),
                ("r=betaincinv(0.3,2,5,'upper');",
                 0.36035769038002025, 1),
                ("r=betaincinv(0.9,10,2);",
                 0.9505481528297315, 1),
                ("r=betaincinv(0.1,2,10);",
                 0.04945184717026847, 1),
                ("r=betaincinv(0.5,100,100);", 0.5, 1),
                ("r=betaincinv(0.51,100,100);",
                 0.5008874276399601, 1),
                ("r=betaincinv(0.5,10000,10000);",
                 0.5, 1),
                ("r=betaincinv(0.999999,2,3);",
                 0.9936904263297945, 1),
                ("r=betaincinv(1e-10,0.5,2);",
                 4.4444444444444446e-21, 1),
                ("r=betaincinv(0.5,1e-10,2);", 0.0, 0),
                ("r=betaincinv(0.5,2,1e-10);", 1.0, 0)):
            self.check(src, want, ulp=ulp)
        self.check("r=betaincinv(0,1/0,3);", 0.0)
        self.check("r=betaincinv(1,1/0,3);", 1.0)
        self.check("r=betaincinv(0,0/0,3);", 0.0)
        self.check("r=betaincinv(1,2,0/0);", 1.0)
        self.check("r=betaincinv(0.5,1/0,3);")
        self.check("r=betaincinv(0.5,2,1/0);")
        self.check("r=betaincinv(0/0,2,3);")
        self.check("r=betaincinv(0.5,0/0,3);")
        self.check("r=betaincinv(0.5,2,0/0);")

    def test_scalar_general(self):
        for src, want in (
                ("r=betaincinv(0.37,2.5,3.5);",
                 0.3391329788358152),
                ("r=betaincinv(0.37,2.5,3.5,'upper');",
                 0.47707687913418234)):
            self.check(src, want, ulp=1)

    def test_tiny_tail(self):
        # The upper form at tiny y, where the
        # interpreter's 1-y in double rounds
        # the tail away: compiled exact, the
        # interpreter off by INTERP_ULP ulp
        # at the pinned point. And the lower
        # form at y = 1e-300, where the answer
        # itself is 4.08e-151.
        value = self.check(
            "r=betaincinv(1e-13,2,2,'upper');",
            0.999999817425803, ulp=1)
        interp = float(run_source(
            "r=betaincinv(1e-13,2,2,'upper');"
        ).env["r"].ravel()[0])
        self.assertGreater(ulp_diff(interp, value),
                           1000)
        self.check("r=betaincinv(1e-300,2,3);",
                   4.08248290463863e-151, ulp=1)
        # The same tail reached from below:
        # y = 0.9999999999999 in double has
        # 1-y = 9.992e-14, not 1e-13, and the
        # compiled form answers for the y it
        # was given.
        self.check(
            "r=betaincinv(0.9999999999999,2,2);",
            0.9999998173974199, ulp=1)

    def test_array_forms(self):
        # Array variable in any operand,
        # scalar broadcast, arrays of one
        # shape, in place, a matrix shape
        # preserved, and the 'upper' form.
        self.check("a=[0.2 0.6875];"
                   " b=betaincinv(a,2,3);"
                   " r=b(2);", 0.5, ulp=1)
        self.check("a=[2 3]; b=betaincinv(0.5,a,3);"
                   " r=b(2);", 0.5, ulp=1)
        self.check("a=[3 2]; b=betaincinv(0.5,2,a);"
                   " r=b(2);", 0.5, ulp=1)
        self.check("a=[0.2 0.6875]; c=[2 2];"
                   " b=betaincinv(a,c,3); r=b(2);",
                   0.5, ulp=1)
        self.check("a=[0.2 0.3125];"
                   " b=betaincinv(a,2,3,'upper');"
                   " r=b(2);", 0.5, ulp=1)
        self.check("a=[0.2 0.5]; b=betaincinv(a,2,3);"
                   " b=betaincinv(b,2,3); r=b(1);",
                   path="compiled")
        self.check("a=[0.2 0.5;0.7 0.9];"
                   " b=betaincinv(a,2,3); r=b(2,2);",
                   path="compiled")
        self.check("a=zeros(0,3);"
                   " b=betaincinv(a,2,3); r=size(b,2);",
                   3.0)
        # A row-against-column table, a
        # nested array expression and a
        # literal array stay with the
        # interpreter.
        self.check("a=[0.2;0.5]; c=[2 3];"
                   " d=betaincinv(a,c,3); r=d(2,2);",
                   path="interpreter")
        self.check("a=[0.2 0.5];"
                   " b=betaincinv(a+0.1,2,3); r=b(1);",
                   path="interpreter")
        self.check("b=betaincinv([0.2 0.5],2,3);"
                   " r=b(2);", path="interpreter")
        # An element past the compiled cap
        # falls back whole.
        self.check("a=[2 10001];"
                   " b=betaincinv(0.5,a,3); r=b(1);",
                   path="interpreter")

    def test_fallbacks_and_errors(self):
        # A case variant, a double-quoted
        # type, a complex or logical operand
        # and either cap exceeded stay with
        # the interpreter and its exact
        # answers.
        self.check("r=betaincinv(0.5,2,3,'UPPER');",
                   path="interpreter")
        self.check('r=betaincinv(0.5,2,3,"upper");',
                   path="interpreter")
        self.check("r=betaincinv(0.5+0i,2,3);",
                   path="interpreter")
        self.check("r=betaincinv(0.5,2+0i,3);",
                   path="interpreter")
        self.check("r=betaincinv(true,2,3);",
                   path="interpreter")
        self.check("r=betaincinv(0.5,true,3);",
                   path="interpreter")
        self.check("a=[true false];"
                   " b=betaincinv(a,2,3); r=b(1);",
                   path="interpreter")
        self.check("r=betaincinv(0.5,10001,3);",
                   path="interpreter")
        self.check("r=betaincinv(0.5,2,10001);",
                   path="interpreter")
        self.check("r=betaincinv(0.5,10001,3,"
                   "'upper');", path="interpreter")
        for src in ("r=betaincinv(1i,2,3);",
                    "r=betaincinv(0.5,1i,3);",
                    "r=betaincinv('a',2,3);",
                    "r=betaincinv(0.5,2,3,'bogus');",
                    "r=betaincinv();",
                    "r=betaincinv(0.5,2);",
                    "r=betaincinv(0.5,2,3,'upper',4);",
                    "[y,z]=betaincinv(0.5,2,3); r=y;",
                    "r=betaincinv(1.5,2,3);",
                    "r=betaincinv(-0.5,2,3);",
                    "r=betaincinv(0.5,0,3);",
                    "r=betaincinv(0.5,2,0);",
                    "r=betaincinv(0.5,-1,3);",
                    "r=betaincinv(1.5,0/0,3);",
                    "r=betaincinv(0/0,-1,3);",
                    "a=[0.2 1.5]; b=betaincinv(a,2,3);"
                    " r=b(1);"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("betaincinv=[10 20 30];"
                   " r=betaincinv(2);", 20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-betaincinv-619-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(betaincinv(0.6875,2,3)),"
                " disp(betaincinv(0.3125,2,3,'upper')),"
                " disp(betaincinv(0,2,3))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["0.5", "0.5", "0"])
            build_standalone(
                "disp(betaincinv(0.5,10001,3))", out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 1)
            build_standalone("disp(betaincinv(1.5,2,3))",
                             out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 1)
            build_standalone(
                "a=[0.2 0.3125];"
                " b=betaincinv(a,2,3,'upper');"
                " disp(b(2))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(run.stdout.strip(), "0.5")

    _FOLD = (" c=mod(floor(pow2(y,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases in each regime; the
        # fold quantizes to 1/1024, far above
        # the interpreter gap at these
        # arguments, so the fold agrees.
        for expr in ("x=0.11+mod(s,1793)/10000;"
                     " a=1.11+mod(s,1793)/10000;"
                     " y=betaincinv(x,a,2.5);",
                     "x=0.11+mod(s,1793)/10000;"
                     " b=1.11+mod(s,1793)/1000;"
                     " y=betaincinv(x,2.5,b,'upper');"):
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
               " s=s+betaincinv(0.11+mod(k,179)/200,"
               " 1.11+mod(k,179)/100,"
               " 2.11+mod(k,179)/100);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-betaincinv-619-") as td:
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
        print(f"betaincinv hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
