#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for sinh / cosh in the AOT subset (step 435).

Neither was in aot.py. The interpreter is np.sinh /
np.cosh with no exact table and no complex promotion
on the real line -- overflow answers signed Inf,
never NaN -- so the compiled form is libm sinh /
cosh direct, as sin / exp already are, with no
fallback case. Corners are bit-exact: sinh(0) = 0,
sinh(-0) = -0, cosh(+-0) = 1, sinh(+-Inf) = +-Inf,
cosh(+-Inf) = Inf, subnormal inputs pass through
sinh unchanged and cosh answers 1, NaN stays NaN,
and the overflow boundary agrees point for point:
the largest finite answer sits at
x = 710.4758600739439 and the next double up,
710.475860073944, overflows to Inf in both paths,
either sign. The general case is not bit-exact, and
cannot be through libm: the interpreter's np.sinh /
np.cosh are NumPy's SIMD forms. Catalogued on this
machine: on the 200,001-point [-10, 10] grid sinh
differs on 83,388 points and cosh on 88,486, each
by at most 2 ulp; on the 400,001-point [-20, 20]
grid sinh differs on 165,250 points by at most
3 ulp and cosh on 172,332 by at most 2 ulp; on
200,000 seeded log-spread points sinh differs on
61,818 and cosh on 29,933, at most 2 ulp each; on
200,000 seeded uniform [-710, 710] points sinh
differs on 71,629 and cosh on 67,577, at most
2 ulp each; on 50,000 seeded tiny points neither
differs at all -- the same standing libm-versus-
NumPy gap sin / exp already carry. Scalar and
elementwise-array forms compile (the _CALL1 route);
a logical or complex operand stays with the
interpreter, and wrong arity / a string operand
error identically in both paths.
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

MAX_ULP = {"sinh": 3, "cosh": 2}


def bits(x):
    return struct.pack(">d", float(x)).hex()


def ulp_diff(a, b):
    ia = struct.unpack(">q", struct.pack(">d", float(a)))[0]
    ib = struct.unpack(">q", struct.pack(">d", float(b)))[0]
    ia = ia if ia >= 0 else -2 ** 63 - ia
    ib = ib if ib >= 0 else -2 ** 63 - ib
    return abs(ia - ib)


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotSinhCosh_435(unittest.TestCase):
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

    def check_ulp(self, fn, src):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, "compiled", src)
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertLessEqual(ulp_diff(value, interp),
                             MAX_ULP[fn], src)
        return value

    def test_scalar_exact_corners(self):
        self.check("r=sinh(0);", 0.0)
        self.check("r=sinh(-0);", -0.0)
        self.check("r=1/sinh(-0);", -math.inf)
        self.check("r=cosh(0);", 1.0)
        self.check("r=cosh(-0);", 1.0)
        self.check("r=sinh(1);", 1.1752011936438014)
        self.check("r=sinh(-1);", -1.1752011936438014)
        self.check("r=cosh(1);", 1.5430806348152437)
        self.check("r=cosh(-1);", 1.5430806348152437)
        self.check("r=sinh(1/0);", math.inf)
        self.check("r=sinh(-1/0);", -math.inf)
        self.check("r=cosh(1/0);", math.inf)
        self.check("r=cosh(-1/0);", math.inf)
        self.check("r=sinh(5e-324);", 5e-324)
        self.check("r=sinh(-5e-324);", -5e-324)
        self.check("r=cosh(5e-324);", 1.0)
        self.check("r=cosh(-5e-324);", 1.0)
        self.check("r=sinh(0/0);")
        self.check("r=cosh(0/0);")
        # Overflow: far past the boundary both paths
        # answer signed Inf, never NaN.
        self.check("r=sinh(711);", math.inf)
        self.check("r=sinh(-711);", -math.inf)
        self.check("r=cosh(711);", math.inf)
        self.check("r=cosh(-711);", math.inf)
        self.check("r=sinh(1e308);", math.inf)
        self.check("r=sinh(-1e308);", -math.inf)
        self.check("r=cosh(-1e308);", math.inf)
        # The boundary itself, point for point: the
        # largest finite answer and the next double
        # up overflowing, either sign, both functions.
        self.check("r=sinh(710.4758600739439);",
                   1.7976931348621744e308)
        self.check("r=sinh(-710.4758600739439);",
                   -1.7976931348621744e308)
        self.check("r=cosh(710.4758600739439);",
                   1.7976931348621744e308)
        self.check("r=cosh(-710.4758600739439);",
                   1.7976931348621744e308)
        self.check("r=sinh(710.475860073944);", math.inf)
        self.check("r=sinh(-710.475860073944);", -math.inf)
        self.check("r=cosh(710.475860073944);", math.inf)
        self.check("r=cosh(-710.475860073944);", math.inf)

    def test_scalar_general(self):
        for fn in ("sinh", "cosh"):
            for x in ("0.3", "-0.3", "2", "-2", "10",
                      "-10", "100", "-100", "700",
                      "-700", "710", "-710", "1e-8",
                      "-1e-8", "0.123456789",
                      "-0.123456789"):
                self.check_ulp(fn, f"r={fn}({x});")
        self.check("x=0; r=sinh(x)+cosh(x);", 1.0)
        self.check("function y=f(x), y=sinh(x)+cosh(x);"
                   " end r=f(0);", 1.0)

    def test_array_forms(self):
        self.check("a=[0 -0;1/0 -1/0]; b=sinh(a);"
                   " r=1/b(1,2);", -math.inf)
        self.check("a=[0 -0;1/0 -1/0]; b=cosh(a);"
                   " r=b(1,1)+b(1,2);", 2.0)
        self.check("a=[0 1]; b=sinh(a); r=b(1);", 0.0)
        self.check("a=[0 1]; b=cosh(a); r=b(1);", 1.0)
        # In place.
        self.check("a=[0 1]; a=sinh(a); r=a(1);", 0.0)
        self.check("a=[0 1]; a=cosh(a); r=a(1);", 1.0)

    def test_fallbacks_and_errors(self):
        self.check("r=sinh(true);", 1.1752011936438014,
                   path="interpreter")
        self.check("r=cosh(true);", 1.5430806348152437,
                   path="interpreter")
        for src in ("r=sinh(1+2i);", "r=cosh(1+2i);"):
            value, path = run_aot(src, "r")
            self.assertEqual(path, "interpreter")
        self.check("sinh=[10 20 30]; r=sinh(2);", 20.0)
        self.check("function y=cosh(a), y=a+1; end"
                   " r=cosh(5);", 6.0)
        for src in ("r=sinh(1,2);",
                    "r=cosh(1,2);",
                    "r=sinh();",
                    "r=cosh();",
                    "[a,b]=sinh(1); r=a;",
                    "[a,b]=cosh(1); r=a;",
                    "r=sinh('a');",
                    "r=cosh('a');"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-sinhcosh-435-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(sinh(0)), disp(cosh(0)),"
                " disp(sinh(1/0)), disp(sinh(-1/0)),"
                " disp(cosh(-1/0)), disp(sinh(0/0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            lines = run.stdout.strip().splitlines()
            self.assertEqual(
                lines, ["0", "1", "Inf", "-Inf", "Inf",
                        "NaN"])

    # Seeded batches fold y quantized to 2^-20 (the
    # step-427 pattern): a libm-versus-NumPy gap of
    # at most 3 ulp cannot flip the floor except on
    # a boundary landing within ~1e-6, none in these
    # batches, while any gross error moves the hash.
    _FOLD = (" c=mod(floor(pow2(y,20)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def check_batch(self, src):
        h = self.check(src)
        self.assertTrue(math.isfinite(h), src)
        self.assertGreaterEqual(h, 0.0, src)
        self.assertLess(h, 2147483647.0, src)

    def test_seeded_sinh_batch(self):
        # x in [-8, 8) in steps of 1/131072, with
        # 0 / +-1 forced regularly.
        src = ("s=987654321; h=0;"
               " for t=1:25000,"
               " s=mod(s*48271,2147483647);"
               " x=mod(s,2097152)/131072-8;"
               " if mod(t,97)==0,"
               " x=mod(s,3)-1; end"
               " y=sinh(x);"
               + self._FOLD +
               " end r=h;")
        self.check_batch(src)

    def test_seeded_cosh_batch(self):
        src = ("s=123456789; h=0;"
               " for t=1:25000,"
               " s=mod(s*48271,2147483647);"
               " x=mod(s,2097152)/131072-8;"
               " if mod(t,97)==0,"
               " x=mod(s,3)-1; end"
               " y=cosh(x);"
               + self._FOLD +
               " end r=h;")
        self.check_batch(src)

    def test_seeded_tiny_large_batches(self):
        # Tiny/subnormal sinh arguments; the answers
        # fold scaled back by the same power of two.
        src = ("s=555555557; h=0;"
               " for t=1:10000,"
               " s=mod(s*48271,2147483647);"
               " x=(1048576+mod(s,1048576))/1048576;"
               " if mod(s,2)==0, x=-x; end"
               " e=-1070+mod(t,4)*300;"
               " y=sinh(pow2(x,e));"
               " c=mod(floor(pow2(y,20-e)),2147483647);"
               " h=mod(h*1000003+c,2147483647);"
               " end r=h;")
        self.check_batch(src)
        # Large arguments up to the overflow boundary:
        # y itself is far past any fixed quantization,
        # so log(|y|) folds instead -- a few-ulp gap
        # in y moves log(|y|) by ~1e-15, far under
        # the 2^-20 quantum.
        for fn in ("sinh", "cosh"):
            src = ("s=777777773; h=0;"
                   " for t=1:10000,"
                   " s=mod(s*48271,2147483647);"
                   " x=1+mod(s,709000)/1000;"
                   " if mod(s,2)==0, x=-x; end"
                   f" y={fn}(x);"
                   " if y<0, y=-y; end"
                   " y=log(y);"
                   + self._FOLD +
                   " end r=h;")
            self.check_batch(src)

    def test_hot_loop_timing(self):
        cases = (
            ("sinh",
             "s=0; for k=1:30000,"
             " s=s+sinh(mod(k,179)/90-0.99);"
             " end r=s;"),
            ("cosh",
             "s=0; for k=1:30000,"
             " s=s+cosh(mod(k,179)/90-0.99);"
             " end r=s;"),
        )
        for fn, src in cases:
            interp_value = float(
                run_source(src).env["r"].ravel()[0])
            with tempfile.TemporaryDirectory(
                    prefix=f"taraz-aot-{fn}-435-") as td:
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
            print(f"{fn} hot loop: interpreter "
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
