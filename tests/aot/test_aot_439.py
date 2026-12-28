#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for tanh in the AOT subset (step 439).

tanh was not in aot.py. The interpreter is np.tanh
with no exact table and no complex promotion on the
real line -- the answer stays in [-1, 1] -- so the
compiled form is libm tanh direct, as sinh / cosh
(step 435) already are, with no fallback case.
Corners are bit-exact: tanh(0) = 0, tanh(-0) = -0,
tanh(+-Inf) = +-1, subnormal inputs pass through
unchanged, NaN stays NaN, tanh(+-20) = +-1 and
tanh(+-1e308) = +-1. The saturation boundary does
not agree point for point: the interpreter first
answers exactly 1 at x = 18.990341103219276 where
libm still answers 0.9999999999999999, and libm
first answers 1 at x = 19.061547465398498, so
between the two thresholds (tanh(19) included)
the paths differ by exactly 1 ulp. The general
case is not bit-exact, and cannot be through
libm: the interpreter's np.tanh is NumPy's SIMD
form. Catalogued on this machine: on the
400,001-point [-20, 20] grid tanh differs on
78,554 points by at most 2 ulp; on the
600,001-point [-3, 3] grid it differs on 180,502
points by at most 3 ulp (2 points at 3); on
200,000 seeded uniform [-1, 1] points it differs
on 94,320 by at most 3 ulp; on 200,000 seeded
log-spread points it differs on 3,178 by at most
2 ulp; on 50,000 seeded tiny points it differs
on 9,373 by at most 1 ulp -- the same standing
libm-versus-NumPy gap sinh / cosh already carry.
Scalar and elementwise-array forms compile (the
_CALL1 route); a logical or complex operand stays
with the interpreter, and wrong arity / a string
operand error identically in both paths.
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

MAX_ULP = 3


def bits(x):
    return struct.pack(">d", float(x)).hex()


def ulp_diff(a, b):
    ia = struct.unpack(">q", struct.pack(">d", float(a)))[0]
    ib = struct.unpack(">q", struct.pack(">d", float(b)))[0]
    ia = ia if ia >= 0 else -2 ** 63 - ia
    ib = ib if ib >= 0 else -2 ** 63 - ib
    return abs(ia - ib)


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotTanh_439(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        if math.isnan(interp):
            self.assertTrue(math.isnan(value), src)
        else:
            self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected), src)
        return value

    def check_ulp(self, src):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, "compiled", src)
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertLessEqual(ulp_diff(value, interp),
                             MAX_ULP, src)
        return value

    def test_scalar_exact_corners(self):
        self.check("r=tanh(0);", 0.0)
        self.check("r=tanh(-0);", -0.0)
        self.check("r=1/tanh(-0);", -math.inf)
        self.check("r=tanh(1);", 0.7615941559557649)
        self.check("r=tanh(-1);", -0.7615941559557649)
        self.check("r=tanh(0.5);", 0.46211715726000974)
        self.check("r=tanh(2);", 0.9640275800758169)
        self.check("r=tanh(10);", 0.9999999958776927)
        self.check("r=tanh(1/0);", 1.0)
        self.check("r=tanh(-1/0);", -1.0)
        self.check("r=tanh(5e-324);", 5e-324)
        self.check("r=tanh(-5e-324);", -5e-324)
        self.check("r=tanh(0/0);")
        # Saturation far past both thresholds, and
        # the libm threshold itself, agree exactly.
        self.check("r=tanh(20);", 1.0)
        self.check("r=tanh(-20);", -1.0)
        self.check("r=tanh(1e308);", 1.0)
        self.check("r=tanh(-1e308);", -1.0)
        self.check("r=tanh(19.061547465398498);", 1.0)
        self.check("r=tanh(-19.061547465398498);", -1.0)

    def test_saturation_gap(self):
        # Between the interpreter threshold
        # (18.990341103219276) and the libm one
        # (19.061547465398498) the compiled answer
        # is exactly 1 ulp short of saturation.
        for src, expected in (
                ("r=tanh(19);", 0.9999999999999999),
                ("r=tanh(-19);", -0.9999999999999999),
                ("r=tanh(18.990341103219276);",
                 0.9999999999999999),
                ("r=tanh(-18.990341103219276);",
                 -0.9999999999999999)):
            value, path = run_aot(src, "r")
            self.assertEqual(path, "compiled", src)
            self.assertEqual(bits(value), bits(expected),
                             src)
            interp = float(
                run_source(src).env["r"].ravel()[0])
            self.assertEqual(ulp_diff(value, interp), 1,
                             src)

    def test_scalar_general(self):
        for x in ("0.3", "-0.3", "0.7", "-0.7", "1.5",
                  "-1.5", "3", "-3", "5", "-5", "15",
                  "-15", "18", "-18", "19.5", "-19.5",
                  "1e-8", "-1e-8", "0.123456789",
                  "-0.123456789"):
            self.check_ulp(f"r=tanh({x});")
        self.check("x=0; r=tanh(x);", 0.0)
        self.check("function y=f(x), y=tanh(x);"
                   " end r=f(0);", 0.0)

    def test_array_forms(self):
        self.check("a=[0 -0;1/0 -1/0]; b=tanh(a);"
                   " r=1/b(1,2);", -math.inf)
        self.check("a=[0 -0;1/0 -1/0]; b=tanh(a);"
                   " r=b(2,1)+b(2,2);", 0.0)
        self.check("a=[0 1]; b=tanh(a); r=b(1);", 0.0)
        self.check("a=[0 1]; b=tanh(a); r=b(2);",
                   0.7615941559557649)
        # In place.
        self.check("a=[0 1]; a=tanh(a); r=a(1);", 0.0)

    def test_fallbacks_and_errors(self):
        self.check("r=tanh(true);", 0.7615941559557649,
                   path="interpreter")
        value, path = run_aot("r=tanh(1+2i);", "r")
        self.assertEqual(path, "interpreter")
        self.check("tanh=[10 20 30]; r=tanh(2);", 20.0)
        self.check("function y=tanh(a), y=a+1; end"
                   " r=tanh(5);", 6.0)
        for src in ("r=tanh(1,2);",
                    "r=tanh();",
                    "[a,b]=tanh(1); r=a;",
                    "r=tanh('a');"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-tanh-439-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(tanh(0)), disp(tanh(1/0)),"
                " disp(tanh(-1/0)), disp(tanh(0/0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            lines = run.stdout.strip().splitlines()
            self.assertEqual(
                lines, ["0", "1", "-1", "NaN"])

    # Seeded batches fold y quantized to 2^-20 (the
    # step-435 pattern): a libm-versus-NumPy gap of
    # at most 3 ulp cannot flip the floor except on
    # a boundary landing within ~1e-15, none in
    # these batches, while any gross error moves
    # the hash.
    _FOLD = (" c=mod(floor(pow2(y,20)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def check_batch(self, src):
        h = self.check(src)
        self.assertTrue(math.isfinite(h), src)
        self.assertGreaterEqual(h, 0.0, src)
        self.assertLess(h, 2147483647.0, src)

    def test_seeded_batch(self):
        # 30,000 cases: x in [-8, 8) in steps of
        # 1/131072, with 0 / +-1 forced regularly.
        src = ("s=987654321; h=0;"
               " for t=1:30000,"
               " s=mod(s*48271,2147483647);"
               " x=mod(s,2097152)/131072-8;"
               " if mod(t,97)==0,"
               " x=mod(s,3)-1; end"
               " y=tanh(x);"
               + self._FOLD +
               " end r=h;")
        self.check_batch(src)

    def test_seeded_tiny_batch(self):
        # 20,000 tiny/subnormal arguments; the
        # answers fold scaled back by the same
        # power of two.
        src = ("s=555555557; h=0;"
               " for t=1:20000,"
               " s=mod(s*48271,2147483647);"
               " x=(1048576+mod(s,1048576))/1048576;"
               " if mod(s,2)==0, x=-x; end"
               " e=-1070+mod(t,4)*300;"
               " y=tanh(pow2(x,e));"
               " c=mod(floor(pow2(y,20-e)),2147483647);"
               " h=mod(h*1000003+c,2147483647);"
               " end r=h;")
        self.check_batch(src)

    def test_seeded_saturation_batch(self):
        # 20,000 large arguments across both
        # saturation thresholds: x in [15, 25) in
        # steps of 1/1000, either sign. The 1-ulp
        # saturation gap would move a value fold
        # where x sits between the thresholds, so
        # agreement is checked on the count of
        # saturated answers outside the gap
        # interval, which the count excludes.
        src = ("s=777777773; h=0;"
               " for t=1:20000,"
               " s=mod(s*48271,2147483647);"
               " x=15+mod(s,10000)/1000;"
               " if mod(s,2)==0, x=-x; end"
               " y=tanh(x);"
               " if y<0, y=-y; end"
               " if x<0, x=-x; end"
               " if x<18.99 || x>19.07,"
               " if y==1, h=h+1; end"
               " end"
               " end r=h;")
        self.check_batch(src)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:30000,"
               " s=s+tanh(mod(k,179)/90-0.99);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-tanh-439-") as td:
            bin_path = compile_binary(src, "r",
                                      workdir=td)
            out = subprocess.run([bin_path],
                                 capture_output=True,
                                 text=True)
            self.assertLessEqual(
                abs(float(out.stdout.strip())
                    - interp_value),
                max(1.0, abs(interp_value)) * 1e-12)
            run_source(src)
            subprocess.run([bin_path],
                           capture_output=True)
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
        print(f"tanh hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved; raw interp "
              + ",".join(f"{t:.0f}"
                         for t in interp_times)
              + " ms, raw binary "
              + ",".join(f"{t:.2f}"
                         for t in binary_times)
              + " ms)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
