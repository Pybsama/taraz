#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for erfc and gammaln (step 539).

MathWorks' complementary error function
erfc(x) = 1 - erf(x) and gammaln(x), the natural
logarithm of the absolute value of gamma(x) for
real x: both elementwise, introduced before
R2006a. The interpreter already had both as
scipy.special.erfc and scipy.special.gammaln,
complex included, so this step adds no builtin
and no ext_aot539.py; the compiled forms are
libm erfc direct in _CALL1, as erf is since step
463, and taraz_gammaln, libm lgamma behind one
guard -- lgamma(-Inf) is +Inf in libm where the
interpreter answers -Inf, so the helper returns
-Inf there. No other fallback case on the real
line; complex, logical, string and wrong-arity
forms stay with the interpreter and its exact
answers and errors. Corners bit-exact in both
paths: erfc(+-0) = 1, erfc(Inf) = +0,
erfc(-Inf) = 2, gammaln(+-0) = Inf, gammaln at
the negative-integer poles Inf, gammaln(1) =
gammaln(2) = +0, gammaln(Inf) = Inf,
gammaln(-Inf) = -Inf, NaN NaN. Catalogued on
this machine, seeded 53911, 301,100 points each
(erfc: 80,000 uniform [-6, 6], 60,000 uniform
[-2, 2], 50,000 signed uniform magnitude
[2, 10], 40,000 signed uniform magnitude
[10, 28], 40,000 uniform [-0.1, 0.1], 30,000
signed log-uniform [1e-16, 1] and 1,100
nextafter neighbours; gammaln: 80,000 uniform
(0, 10], 60,000 uniform [-10, 10], 50,000
log-uniform [1e-8, 1e3], 40,000 uniform
[10, 1000], 40,000 uniform [-1000, 0], 15,000
each near 1 and near 2 as 1/2 +- log-uniform
[1e-13, 1e-3] and 1,100 neighbours): here the
compiled form is the more accurate of the two
in both functions, recorded not hidden. erfc
compiled differs from the interpreter on 99,041
points, by at most 11 ulp on |x| < 2, 33 on
[2, 6), 67 on [6, 10), 251 on [10, 20) and 508
on [20, 26) -- the interpreter's tail losing
relative accuracy as erfc decays -- while
against mpmath at 60 digits compiled differs on
45,785 points by at most 3 ulp and the
interpreter on 101,212; in the
subnormal-result band (821 points) compiled
equals the correctly rounded reference on 806
and stands at most 1 subnormal ulp from it,
where the interpreter answers 0 on 722 and
equals the reference on 7 (erfc(27): compiled
5.2370464393526292e-319, interpreter 0); no NaN,
sign, Inf or zero-sign mismatch. gammaln
compiled differs from the interpreter on
128,573 both-finite points, by at most 2 ulp
for x > 10 and x < -10 and 898 ulp on
[-10, 0); against mpmath log|gamma| at 60
digits on 301,093 finite-reference points (7
pole points excluded, Inf in both paths)
compiled differs on 90,485 by at most 5 ulp
and the interpreter on 135,510. Three
interpreter defects catalogued: near the zero
crossings x = 1 and x = 2 it carries about
4e-16 absolute error (3,995 points with
|reference| < 1e-12: compiled equals the
reference on 3,526, the interpreter on 648, one
sign mismatch between the paths, at most
3.91e-16 apart); on all 54 subnormal-x points
it answers Inf where the true gammaln is finite
(about 741) and compiled equals the reference
on every one; gammaln(-Inf) is -Inf there,
kept by the helper's guard. No NaN or
zero-sign mismatch. The compiled forms in the
sweep were libm erfc and the taraz_gammaln
helper themselves, built with cc -O2 -lm, not
rewrites of them.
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
class TestAotErfcGammaln_539(unittest.TestCase):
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
                ("r=erfc(0);", 1.0),
                ("r=erfc(-0);", 1.0),
                ("r=erfc(1/0);", 0.0),
                ("r=erfc(-1/0);", 2.0),
                ("r=erfc(0.5);", 0.4795001221869535),
                ("r=gammaln(0);", math.inf),
                ("r=gammaln(-0);", math.inf),
                ("r=gammaln(-1);", math.inf),
                ("r=gammaln(-2);", math.inf),
                ("r=gammaln(1);", 0.0),
                ("r=gammaln(2);", 0.0),
                ("r=gammaln(5);", 3.1780538303479458),
                ("r=gammaln(1/0);", math.inf),
                ("r=gammaln(-1/0);", -math.inf)):
            self.check(src, want)
        self.check("r=erfc(0/0);")
        self.check("r=gammaln(0/0);")
        # Catalogued interpreter defects, compiled
        # the accurate side: the subnormal erfc tail,
        # gammaln at subnormal x, and the sign at the
        # x = 2 zero crossing.
        value, path = run_aot("r=erfc(27);", "r")
        self.assertEqual(path, "compiled")
        self.assertEqual(bits(value),
                         bits(5.2370464393526292e-319))
        self.assertEqual(
            float(run_source("r=erfc(27);").env["r"]
                  .ravel()[0]), 0.0)
        value, path = run_aot("r=gammaln(5e-324);", "r")
        self.assertEqual(path, "compiled")
        self.assertEqual(bits(value),
                         bits(744.4400719213812))
        self.assertTrue(math.isinf(
            float(run_source("r=gammaln(5e-324);")
                  .env["r"].ravel()[0])))
        value, path = run_aot(
            "r=gammaln(1.9999999999999998);", "r")
        self.assertEqual(path, "compiled")
        self.assertEqual(bits(value),
                         bits(-9.387698065543117e-17))

    def test_scalar_general(self):
        # erfc on |x| < 2 stands at most 11 ulp from
        # the interpreter over the whole sweep band.
        for x in ("0.001", "0.1", "0.5", "1", "1.5",
                  "-0.5", "-1", "-1.9"):
            self.check_ulp(f"r=erfc({x});", 11)
        for x in ("2", "3.7", "5.9", "-3.7"):
            self.check_ulp(f"r=erfc({x});", 33)
        # gammaln away from the crossings and poles.
        for x in ("0.1", "0.5", "1.5", "3.7", "5",
                  "10.25", "123.456", "171",
                  "-0.5", "-1.5", "-3.7"):
            self.check_ulp(f"r=gammaln({x});", 8)

    def test_array_elementwise(self):
        self.check("a=[0 1; 2 3]; b=erfc(a);"
                   " r=b(1,1);", 1.0)
        self.check_ulp("a=[0 1; 2 3]; b=erfc(a);"
                       " r=b(2,1);", 11)
        self.check("a=[1 2; 3 5]; b=gammaln(a);"
                   " r=b(1,2);", 0.0)
        self.check("a=[1 2; 3 5]; b=gammaln(a);"
                   " r=b(2,2);", 3.1780538303479458)
        self.check_ulp("a=[0.5 1.5]; b=gammaln(a);"
                       " r=b(2);", 8)

    def test_fallbacks_and_errors(self):
        # Complex and logical operands stay with the
        # interpreter and its exact answers.
        self.check("r=erfc(1+1i);", path="interpreter")
        self.check("r=gammaln(1+1i);", path="interpreter")
        self.check("r=erfc(true);",
                   0.15729920705028516,
                   path="interpreter")
        self.check("r=gammaln(true);", 0.0,
                   path="interpreter")
        for src in ("r=erfc('a');",
                    "r=gammaln('a');",
                    "r=erfc();",
                    "r=gammaln();",
                    "r=erfc(1,2);",
                    "r=gammaln(1,2);",
                    "[x,y]=erfc(1); r=x;",
                    "[x,y]=gammaln(5); r=x;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("erfc=[10 20 30]; r=erfc(2);", 20.0)
        self.check("gammaln=[10 20 30];"
                   " r=gammaln(2);", 20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-erfc-gammaln-"
                       "539-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(erfc(0)), disp(gammaln(1)),"
                " disp(erfc(-1/0)), disp(gammaln(0)),"
                " disp(erfc(1/0)),"
                " disp(gammaln(-1/0)),"
                " disp(erfc(0/0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["1", "0", "2", "Inf", "0", "-Inf",
                 "NaN"])

    _FOLD = (" c=mod(floor(pow2(y,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases each; y quantized to 2^-10; a
        # few-ulp gap cannot flip the floor except on
        # a boundary landing within that distance,
        # none here. The gammaln band stays clear of
        # the x = 1 and x = 2 zero crossings, where
        # the interpreter's absolute error stands.
        for fn, expr in (("erfc", "0.11+mod(s,1793)/1000"),
                         ("gammaln",
                          "2.11+mod(s,1793)/100")):
            src = ("s=987654321; h=0;"
                   " for k=1:10000,"
                   " s=mod(s*1103515245+12345,2147483648);"
                   f" x={expr};"
                   f" y={fn}(x);" + self._FOLD +
                   " end r=h;")
            value, path = run_aot(src, "r")
            self.assertEqual(path, "compiled", fn)
            interp = float(
                run_source(src).env["r"].ravel()[0])
            self.assertEqual(value, interp, fn)

    def test_hot_loop_timing(self):
        for fn, expr in (("erfc", "0.11+mod(k,179)/100"),
                         ("gammaln",
                          "2.11+mod(k,179)/100")):
            src = (f"s=0; for k=1:30000,"
                   f" s=s+{fn}({expr});"
                   " end r=s;")
            interp_value = float(
                run_source(src).env["r"].ravel()[0])
            with tempfile.TemporaryDirectory(
                    prefix=f"taraz-aot-{fn}-539-") as td:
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
