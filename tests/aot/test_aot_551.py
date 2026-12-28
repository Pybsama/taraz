#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for psi (step 551).

MathWorks' digamma function psi(x),
elementwise, with psi(k, x) the polygamma of
order k. The interpreter already had both as
scipy.special.digamma / polygamma, complex
included, so this step adds no builtin and no
ext_aot551.py; only the single-argument real
form compiles, as taraz_psi. psi(k, x) (the
k = 0 digamma form included), a complex or
logical operand, a string, a wrong arity and
a second requested output stay with the
interpreter and its exact answers and errors.
libm has no digamma: for x > 0 the compiled
form is the recurrence psi(x) = psi(x + 1)
- 1 / x in long double up to x >= 16, then
the asymptotic series ln x - 1 / (2x)
- sum B(2k) / (2k x^(2k)) through the x^-16
term (first dropped term about 6.5e-22 at
x = 16); for a negative non-integer, which
the interpreter answers real, the reflection
psi(x) = psi(1 - x) - pi cot(pi x), with the
cotangent formed on d = x - round(x), exact
in long double, never on pi x itself.
Specials exact in both paths: psi(+0) is
-Inf and psi(-0) is +Inf (the interpreter's
sign-of-zero pole, kept), psi at a negative
integer is +NaN, psi(Inf) is Inf, psi(-Inf)
is +NaN, a NaN input keeps its sign, and the
overflow beside a pole (psi(+-5e-324) is
-+Inf) rounds at the exact midpoint past
DBL_MAX. Catalogued on this machine, the
compiled helper itself built with cc -O2
-lm, 301,100 seeded points (seed 55111:
80,000 uniform [-10, 10], 60,000 uniform
[0, 2], 50,000 signed log-uniform magnitude
[1e-8, 1e6], 40,000 uniform [-100, 0],
30,000 log-uniform [1e-308, 1e308], 20,000
signed log-uniform magnitude [5e-324, 1e-8],
20,000 near-pole -n +- 10^U(-15, -1) for
n = 0..20 and 1,100 nextafter neighbours of
0, 1, 0.5, -0.5, -1, -2, 2, 16, -10.5, 100
and 1e16), against mpmath at 60 digits:
compiled differs from the reference on 813
points -- by at most 1 ulp where
|reference| >= 0.01 (299,128 points), and in
the near-zero band |reference| < 0.01 (842
points, the root crossings, where ulp is
not the measure) by at most 198 ulp and
1.734723475976807e-18 absolute -- while the
interpreter differs on 127,221. The 1,054
reference-Inf and 76 reference-NaN points
match in both paths; no NaN, Inf, sign or
zero-sign mismatch anywhere. Here the
compiled form is the more accurate of the
two, recorded not hidden: one interpreter
defect stands catalogued, the compiled form
exact. Just right of a negative integer
pole the interpreter loses the pole
distance (its reflection forms cot(pi x) on
the rounded product): at the first double
right of -1, x = -0.9999999999999999, the
compiled form and the reference are
-9007199254740992.0 and the interpreter
answers -5545090608933970.0, 38.4% off, the
sweep's largest interpreter error at
3462108645807022 ulp; the left side of the
same poles is exact in both paths, and in
the near-zero band the interpreter reaches
403,058 ulp and 2.61336091655906e-15
absolute. At the half-integers the compiled
form is the correctly rounded side:
psi(-0.5) = 0.03648997397857652 against the
interpreter 1 ulp below, psi(-1.5) =
0.7031566406452432 against 2 ulp above. One
corner runs the other way and is catalogued
with it: at the double nearest the positive
root, x = 1.4616321449683622, the true
value is -9.241265521729427e-17, which the
interpreter answers exactly, while the
compiled recurrence cancels to
-9.269528881079077e-17 -- sign right,
2.83e-19 absolute from the reference, the
near-zero band's measure. Compiled against
the interpreter differs on 127,350 points.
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
class TestAotPsi_551(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = run_source(src).env["r"].ravel()[0]
        if isinstance(interp, complex) or \
                isinstance(value, complex):
            self.assertEqual(complex(value),
                             complex(interp), src)
        elif math.isnan(float(interp)):
            self.assertTrue(math.isnan(value), src)
        else:
            self.assertEqual(bits(value),
                             bits(float(interp)), src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected),
                             src)
        return value

    def check_ulp(self, src, max_ulp):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, "compiled", src)
        interp = float(run_source(src).env["r"].ravel()[0])
        if math.isnan(interp):
            self.assertTrue(math.isnan(value), src)
        elif math.isinf(interp):
            self.assertEqual(bits(value), bits(interp), src)
        else:
            self.assertLessEqual(ulp_diff(value, interp),
                                 max_ulp, src)
        return value

    def test_exact_corners(self):
        for src, want in (
                ("r=psi(1);", -0.5772156649015329),
                ("r=psi(0.5);", -1.9635100260214235),
                ("r=psi(2);", 0.42278433509846713),
                ("r=psi(0);", -math.inf),
                ("r=psi(-0);", math.inf),
                ("r=psi(1/0);", math.inf),
                ("r=psi(5e-324);", -math.inf),
                ("r=psi(-5e-324);", math.inf),
                ("r=psi(1e308);", 709.1962086421661)):
            self.check(src, want)
        for src in ("r=psi(-1);", "r=psi(-2);",
                    "r=psi(-100);", "r=psi(-1e308);",
                    "r=psi(-1/0);", "r=psi(0/0);"):
            self.check(src)
        # Catalogued interpreter defect, compiled
        # exact: just right of a negative integer
        # pole the interpreter loses the pole
        # distance.
        value, path = run_aot(
            "r=psi(-0.9999999999999999);", "r")
        self.assertEqual(path, "compiled")
        self.assertEqual(bits(value),
                         bits(-9007199254740992.0))
        self.assertEqual(
            bits(float(run_source(
                "r=psi(-0.9999999999999999);")
                .env["r"].ravel()[0])),
            bits(-5545090608933970.0))
        # Half-integers: compiled correctly
        # rounded, the interpreter 1-2 ulp off.
        for src, want, gap in (
                ("r=psi(-0.5);", 0.03648997397857652, 1),
                ("r=psi(-1.5);", 0.7031566406452432, 2)):
            value, path = run_aot(src, "r")
            self.assertEqual(path, "compiled")
            self.assertEqual(bits(value), bits(want), src)
            interp = float(
                run_source(src).env["r"].ravel()[0])
            self.assertEqual(ulp_diff(value, interp),
                             gap, src)
        # The root corner, catalogued the other
        # way: sign right, absolute distance
        # under 1e-18 from the interpreter's
        # exact answer.
        value, path = run_aot(
            "r=psi(1.4616321449683622);", "r")
        self.assertEqual(path, "compiled")
        interp = float(run_source(
            "r=psi(1.4616321449683622);")
            .env["r"].ravel()[0])
        self.assertLess(value, 0.0)
        self.assertLessEqual(abs(value - interp), 1e-18)

    def test_scalar_general(self):
        # Band maxima from the 301,100-point
        # sweep: compiled within 1 ulp of the
        # reference where |reference| >= 0.01;
        # the interpreter's own gap is the wider
        # side on the negative half-line.
        for x in ("0.001", "0.1", "0.25", "1.5",
                  "3", "10", "100", "1e6", "1e100"):
            self.check_ulp(f"r=psi({x});", 3)
        for x in ("-0.1", "-2.5", "-10.5", "-100.5"):
            self.check_ulp(f"r=psi({x});", 3)
        self.check_ulp("r=psi(-0.9);", 8)

    def test_array_elementwise(self):
        self.check("a=[1 0.5; 2 0]; b=psi(a);"
                   " r=b(1,1);", -0.5772156649015329)
        self.check("a=[1 0.5; 2 0]; b=psi(a);"
                   " r=b(1,2);", -1.9635100260214235)
        self.check("a=[1 0.5; 2 0]; b=psi(a);"
                   " r=b(2,1);", 0.42278433509846713)
        self.check("a=[1 0.5; 2 0]; b=psi(a);"
                   " r=b(2,2);", -math.inf)
        self.check("a=[-1 -0.5]; b=psi(a); r=b(1);")
        self.check_ulp("a=[-1 -0.5]; b=psi(a);"
                       " r=b(2);", 3)

    def test_fallbacks_and_errors(self):
        # Complex and logical operands and the
        # two-argument polygamma form (k = 0
        # included) stay with the interpreter and
        # its exact answers.
        self.check("r=psi(1+1i);", path="interpreter")
        self.check("r=psi(1+0i);", path="interpreter")
        self.check("r=psi(true);", -0.5772156649015329,
                   path="interpreter")
        self.check("r=psi(false);", -math.inf,
                   path="interpreter")
        self.check("r=psi(0,1);", -0.5772156649015329,
                   path="interpreter")
        self.check_ulp("r=psi(1,1);", 1)  # compiled since step 651
        self.check_ulp("r=psi(2,0.5);", 1)  # compiled since step 655
        for src in ("r=psi('a');",
                    "r=psi();",
                    "r=psi(1,2,3);",
                    "[x,y]=psi(1); r=x;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("psi=[10 20 30]; r=psi(2);", 20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-psi-551-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(psi(0)), disp(psi(-0)),"
                " disp(psi(-1))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["-Inf", "Inf", "NaN"])

    _FOLD = (" c=mod(floor(pow2(y,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases each side; y quantized to
        # 2^-10; the few-ulp gap on these bands
        # cannot flip the floor except on a
        # boundary landing within that distance,
        # none here.
        for expr in ("x=0.11+mod(s,1793)/1000;",
                     "x=-2.11-mod(s,1793)/997;"):
            src = ("s=987654321; h=0;"
                   " for k=1:10000,"
                   " s=mod(s*1103515245+12345,2147483648);"
                   " " + expr +
                   " y=psi(x);" + self._FOLD +
                   " end r=h;")
            value, path = run_aot(src, "r")
            self.assertEqual(path, "compiled")
            interp = float(run_source(src).env["r"].ravel()[0])
            self.assertEqual(value, interp, expr)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:30000,"
               " s=s+psi(0.11+mod(k,179)/100);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-psi-551-") as td:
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
        print(f"psi hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
