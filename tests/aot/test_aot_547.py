#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for erfinv/erfcinv (step 547).

MathWorks' inverse error function and inverse
complementary error function, elementwise,
introduced before R2006a: erfinv is NaN
outside [-1, 1] with erfinv(+-1) = +-Inf,
erfcinv is NaN outside [0, 2] with
erfcinv(0) = Inf and erfcinv(2) = -Inf. The
interpreter already had both as
scipy.special.erfinv/erfcinv behind a
real-only check (a complex operand with
nonzero imaginary part errors, zero
imaginary part answers on the real part), so
this step adds no builtin and no
ext_aot547.py; the compiled forms are
taraz_erfinv/taraz_erfcinv. libm has neither,
so each is a Winitzki closed-form first guess
-- in the form depending only on ln(1 - a^2),
fed log((1 - a)(1 + a)) for erfinv and
log(t (2 - t)) for erfcinv so the tail
argument is never rounded away -- refined by
four Halley steps in long double over libm
erfl/erfcl. The equation splits at 0.5:
erf(y) = a below it, erfc(y) = 1 - a (or t)
above, because past 0.5 erfl(y) sits within
2^-53 of 1 where long-double spacing just
below 1 is 2^-64 and the erf residual
quantises to a y error of order 1e-5 at the
tail (measured 2.3e-6 at a = 1 - 2^-53 with
the erf equation used all the way), while
erfcl keeps full relative accuracy down to
t = 5e-324. Four steps, not three: three
leave the erfcinv small tail up to 6 ulp
out. No domain fallback: out of domain is a
real NaN in both paths, an array element
included; a complex or logical operand, a
string, a wrong arity and a second requested
output stay with the interpreter and its
exact answers and errors. Corners bit-exact
in both paths: erfinv(+-0) = +0 (the
interpreter loses the zero sign and the
compiled form keeps its answer),
erfinv(+-1) = +-Inf, erfcinv(+-0) = Inf,
erfcinv(1) = -0 (the interpreter's zero
sign, kept), erfcinv(2) = -Inf, out of
domain and +-Inf answer +NaN, a NaN input
flips sign through erfinv and keeps it
through erfcinv, as scipy's do. One
interpreter defect stands catalogued, the
compiled form the accurate side:
erfcinv(5e-324) is Inf in the interpreter
(its x / 2 underflows) where the true value
is 27.21329321081295, which the compiled
form answers; the next subnormal up already
answers finite in both. Catalogued on this
machine, the compiled helpers themselves
built with cc -O2 -lm, 301,100 seeded points
each. erfinv (seed 54711: 80,000 uniform
[-1, 1], 60,000 uniform [-0.5, 0.5], 50,000
signed tail 1 - 10^U(-16, -0.3), 40,000
uniform [-0.1, 0.1], 40,000 signed
log-uniform magnitude [1e-16, 0.5], 30,000
signed log-uniform magnitude [5e-324, 1e-16]
and 1,100 nextafter neighbours of 0, +-0.5,
+-1): compiled differs from the interpreter
on 59 points by at most 1 ulp, from mpmath
at 60 digits on 86 by at most 1 ulp, the
interpreter from mpmath on 95 by at most 1;
no NaN, Inf, sign or zero-sign mismatch; in
the subnormal-result band (1,767 points)
both equal the correctly rounded reference
on 1,758. erfcinv (seed 54712: 80,000
uniform [0, 2], 60,000 uniform [0.5, 1.5],
50,000 log-uniform [5e-324, 0.5], 40,000
2 - 10^U(-16, -0.3), 40,000 within
10^U(-16, -6) of 1, 30,000 log-uniform
[1e-16, 2] and 1,100 nextafter neighbours of
0, 0.5, 1, 1.5, 2): here the compiled form
is the more accurate of the two, recorded
not hidden -- against mpmath at 60 digits
(erfinv(1 - x), and for x < 1e-30 Newton on
mpmath erfc with the residual witnessed
under 1e-45 relative) compiled differs on
61 points by at most 1 ulp, while the
interpreter differs on 199,791, by at most
6 ulp on x >= 1e-300 and without bound in
the subnormal tail (worst x = 1.5e-323:
compiled 27.19311412620397, equal to the
reference, interpreter 27.187827569944027),
plus 26 points at x = 5e-324 where the
interpreter answers Inf against the finite
compiled value. Compiled against the
interpreter differs on the same 199,791
points; no NaN, sign or zero-sign mismatch,
and the only Inf mismatch is those 26
defect points.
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
class TestAotErfinvErfcinv_547(unittest.TestCase):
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
                ("r=erfinv(0);", 0.0),
                ("r=erfinv(-0);", 0.0),
                ("r=erfinv(1);", math.inf),
                ("r=erfinv(-1);", -math.inf),
                ("r=erfinv(0.5);", 0.4769362762044699),
                ("r=erfinv(-0.5);", -0.4769362762044699),
                ("r=erfinv(5e-324);", 5e-324),
                ("r=erfinv(-5e-324);", -5e-324),
                ("r=erfcinv(0);", math.inf),
                ("r=erfcinv(-0);", math.inf),
                ("r=erfcinv(1);", -0.0),
                ("r=erfcinv(2);", -math.inf),
                ("r=erfcinv(0.5);", 0.4769362762044699),
                ("r=erfcinv(1.5);", -0.4769362762044699)):
            self.check(src, want)
        for src in ("r=erfinv(2);", "r=erfinv(-2);",
                    "r=erfinv(1/0);", "r=erfinv(-1/0);",
                    "r=erfinv(0/0);",
                    "r=erfcinv(-1);", "r=erfcinv(3);",
                    "r=erfcinv(1/0);", "r=erfcinv(-1/0);",
                    "r=erfcinv(0/0);"):
            self.check(src)
        # Catalogued interpreter defect, compiled
        # the accurate side: the smallest
        # subnormal, whose x / 2 underflows in
        # the interpreter.
        value, path = run_aot("r=erfcinv(5e-324);", "r")
        self.assertEqual(path, "compiled")
        self.assertEqual(bits(value),
                         bits(27.21329321081295))
        self.assertTrue(math.isinf(float(
            run_source("r=erfcinv(5e-324);")
            .env["r"].ravel()[0])))
        self.check_ulp("r=erfcinv(1e-323);", 8)

    def test_scalar_general(self):
        # Band maxima from the 301,100-point sweeps.
        for x in ("0.001", "0.1", "0.5", "0.9",
                  "-0.5", "-0.99", "0.9999999999999999",
                  "-0.9999999999999999"):
            self.check_ulp(f"r=erfinv({x});", 1)
        for x in ("0.001", "0.1", "0.5", "0.9", "1.1",
                  "1.5", "1.99", "1e-100", "1e-300"):
            self.check_ulp(f"r=erfcinv({x});", 8)

    def test_array_elementwise(self):
        self.check("a=[0 0.5; 1 2]; b=erfinv(a);"
                   " r=b(1,1);", 0.0)
        self.check("a=[0 0.5; 1 2]; b=erfinv(a);"
                   " r=b(1,2);", 0.4769362762044699)
        self.check("a=[0 0.5; 1 2]; b=erfinv(a);"
                   " r=b(2,1);", math.inf)
        self.check("a=[0 0.5; 1 2]; b=erfinv(a);"
                   " r=b(2,2);")
        self.check("a=[0 0.5; 2 3]; b=erfcinv(a);"
                   " r=b(1,1);", math.inf)
        self.check("a=[0 0.5; 2 3]; b=erfcinv(a);"
                   " r=b(1,2);", 0.4769362762044699)
        self.check("a=[0 0.5; 2 3]; b=erfcinv(a);"
                   " r=b(2,1);", -math.inf)
        self.check("a=[0 0.5; 2 3]; b=erfcinv(a);"
                   " r=b(2,2);")
        self.check_ulp("a=[0.5 1.5]; b=erfcinv(a);"
                       " r=b(2);", 8)

    def test_fallbacks_and_errors(self):
        # Complex and logical operands stay with the
        # interpreter and its exact answers.
        self.check("r=erfinv(0.5+0i);",
                   0.4769362762044699,
                   path="interpreter")
        self.check("r=erfcinv(0.5+0i);",
                   0.4769362762044699,
                   path="interpreter")
        self.check("r=erfinv(true);", math.inf,
                   path="interpreter")
        self.check("r=erfinv(false);", 0.0,
                   path="interpreter")
        self.check("r=erfcinv(true);", -0.0,
                   path="interpreter")
        self.check("r=erfcinv(false);", math.inf,
                   path="interpreter")
        for src in ("r=erfinv(0.5+1i);",
                    "r=erfcinv(0.5-1i);",
                    "r=erfinv('a');",
                    "r=erfcinv('a');",
                    "r=erfinv();",
                    "r=erfcinv();",
                    "r=erfinv(1,2);",
                    "r=erfcinv(1,2);",
                    "[x,y]=erfinv(0.5); r=x;",
                    "[x,y]=erfcinv(0.5); r=x;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("erfinv=[10 20 30]; r=erfinv(2);", 20.0)
        self.check("erfcinv=[10 20 30]; r=erfcinv(3);", 30.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-erfinv-547-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(erfinv(0)), disp(erfinv(1)),"
                " disp(erfinv(2)), disp(erfcinv(0)),"
                " disp(erfcinv(2)), disp(erfcinv(3))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["0", "Inf", "NaN", "Inf", "-Inf", "NaN"])

    _FOLD = (" c=mod(floor(pow2(y,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases each; y quantized to 2^-10;
        # the few-ulp gap on these bands cannot
        # flip the floor except on a boundary
        # landing within that distance, none here.
        for fn, expr in (
                ("erfinv", "x=-0.89+mod(s,1793)/1000;"),
                ("erfcinv", "x=0.11+mod(s,1793)/1000;")):
            src = ("s=987654321; h=0;"
                   " for k=1:10000,"
                   " s=mod(s*1103515245+12345,2147483648);"
                   " " + expr +
                   f" y={fn}(x);" + self._FOLD +
                   " end r=h;")
            value, path = run_aot(src, "r")
            self.assertEqual(path, "compiled")
            interp = float(run_source(src).env["r"].ravel()[0])
            self.assertEqual(value, interp, fn)

    def test_hot_loop_timing(self):
        for fn, span in (("erfinv", 79),
                         ("erfcinv", 179)):
            src = ("s=0; for k=1:30000,"
                   f" s=s+{fn}(0.11+mod(k,{span})/100);"
                   " end r=s;")
            interp_value = float(
                run_source(src).env["r"].ravel()[0])
            with tempfile.TemporaryDirectory(
                    prefix=f"taraz-aot-{fn}-547-") as td:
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
            print(f"{fn} hot loop: interpreter "
                  f"{interp_ms:.1f} ms, binary "
                  f"{binary_ms:.2f} ms, "
                  f"{interp_ms / binary_ms:.1f}x"
                  " (median of 5 interleaved)")
            self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
