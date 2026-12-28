#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for atand / atan2d in the AOT subset (step 431).

Neither was in aot.py; this completes degree inverse
trig beside asind / acosd (step 427). The interpreter
is np.arctan(z) * (180 / pi) for atand and
np.degrees(np.arctan2(y, x)) for atan2d -- np.degrees
is the same once-rounded 180/pi multiplication, 0 ulp
from it on 200,000 seeded pairs -- with no exact
table and no complex promotion: the whole real line
is the domain. The compiled form is libm atan / atan2
times the step-415 hex constant 0x1.ca5dc1a63c1f8p+5,
no fallback case. Corners are bit-exact: atand(+-Inf)
= +-90, atand(-0) = -0, atand(1) = 45, atan2d(0,-1)
= 180, atan2d(-0,-1) = -180, atan2d(+-1,0) = +-90,
atan2d(1,-1) = 135, atan2d(Inf,Inf) = 45, signed
zeros keep their signs, NaN stays NaN. The general
case is not bit-exact, and cannot be through libm:
the interpreter's np.arctan / np.arctan2 are NumPy's
SIMD forms. Catalogued on this machine: atand differs
on 49,594 of 200,001 points of the [-10, 10] grid by
at most 2 ulp and on 35,387 of 200,000 seeded
log-spread points by at most 4 ulp; atan2d differs on
55,382 of 200,000 seeded pairs by at most 2 ulp -- the
same standing libm-versus-NumPy gap asind / acosd
already carry. atand scalar and elementwise-array forms
compile (the _CALL1 route); atan2d compiles scalar
(the _CALL2 route) and its array forms fall back
exactly as the compiled atan2's do; a logical or complex operand
stays with the interpreter, and wrong arity / a
string operand error identically in both paths.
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

MAX_ULP = {"atand": 4, "atan2d": 2}


def bits(x):
    return struct.pack(">d", float(x)).hex()


def ulp_diff(a, b):
    ia = struct.unpack(">q", struct.pack(">d", float(a)))[0]
    ib = struct.unpack(">q", struct.pack(">d", float(b)))[0]
    ia = ia if ia >= 0 else -2 ** 63 - ia
    ib = ib if ib >= 0 else -2 ** 63 - ib
    return abs(ia - ib)


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotAtanDeg_431(unittest.TestCase):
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
        self.check("r=atand(0);", 0.0)
        self.check("r=atand(-0);", -0.0)
        self.check("r=1/atand(-0);", -math.inf)
        self.check("r=atand(1);", 45.0)
        self.check("r=atand(-1);", -45.0)
        self.check("r=atand(1/0);", 90.0)
        self.check("r=atand(-1/0);", -90.0)
        self.check("r=atand(5e-324);", 2.8e-322)
        self.check("r=atand(0/0);")
        self.check("r=atan2d(0,1);", 0.0)
        self.check("r=atan2d(-0,1);", -0.0)
        self.check("r=atan2d(0,-1);", 180.0)
        self.check("r=atan2d(-0,-1);", -180.0)
        self.check("r=atan2d(1,0);", 90.0)
        self.check("r=atan2d(-1,0);", -90.0)
        self.check("r=atan2d(1,-1);", 135.0)
        self.check("r=atan2d(-1,-1);", -135.0)
        self.check("r=atan2d(0,0);", 0.0)
        self.check("r=atan2d(-0,0);", -0.0)
        self.check("r=atan2d(1/0,1/0);", 45.0)
        self.check("r=atan2d(1/0,-1/0);", 135.0)
        self.check("r=atan2d(0/0,1);")
        self.check("r=atan2d(1,0/0);")

    def test_scalar_general(self):
        for x in ("0.3", "-0.3", "0.5773502691896258",
                  "1.7320508075688772", "1e8", "-1e8",
                  "1e-8", "-1e-8", "0.123456789",
                  "123456.789"):
            self.check_ulp("atand", f"r=atand({x});")
        for y, x in (("0.3", "0.7"), ("-0.3", "0.7"),
                     ("0.3", "-0.7"), ("-0.3", "-0.7"),
                     ("1e8", "1"), ("1", "1e8"),
                     ("0.123456789", "0.987654321")):
            self.check_ulp("atan2d", f"r=atan2d({y},{x});")
        self.check("x=1; r=atand(x)+atan2d(x,-x);", 180.0)
        self.check("function y=f(x), y=atand(x)+1; end"
                   " r=f(1);", 46.0)

    def test_array_forms(self):
        self.check("a=[0 1;-1 1/0]; b=atand(a);"
                   " r=b(1,2)+b(2,2);", 135.0)
        self.check("a=[0 1]; b=atand(a); r=b(2);", 45.0)
        # atan2d array forms fall back, exactly as the
        # compiled atan2's do (no _CALL2 elementwise
        # assignment route exists); the interpreter's
        # broadcast answer stands.
        self.check("y=[0 1]; x=[-1 -1]; b=atan2d(y,x);"
                   " r=b(1)+b(2);", 315.0,
                   path="interpreter")
        self.check("x=[1 -1]; b=atan2d(1,x);"
                   " r=b(1)+b(2);", 180.0,
                   path="interpreter")
        # In place.
        self.check("a=[1 0]; a=atand(a); r=a(1);", 45.0)

    def test_fallbacks_and_errors(self):
        self.check("r=atand(true);", 45.0,
                   path="interpreter")
        value, path = run_aot("r=atand(1+2i);", "r")
        self.assertEqual(path, "interpreter")
        # Complex atan2d errors in the interpreter;
        # the fallback keeps that error standing.
        with self.assertRaises(Exception):
            run_aot("r=atan2d(1+2i,1);", "r")
        with self.assertRaises(Exception):
            run_source("r=atan2d(1+2i,1);")
        self.check("atand=[10 20 30]; r=atand(2);", 20.0)
        self.check("function y=atan2d(a,b), y=a+b; end"
                   " r=atan2d(5,6);", 11.0)
        for src in ("r=atand(1,2);",
                    "r=atan2d(1);",
                    "r=atand();",
                    "[a,b]=atand(1); r=a;",
                    "r=atand('a');",
                    "r=atan2d('a',1);"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-atandeg-431-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(atand(1)), disp(atand(1/0)),"
                " disp(atan2d(0,-1)), disp(atan2d(-0,-1)),"
                " disp(atand(0/0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            lines = run.stdout.strip().splitlines()
            self.assertEqual(
                lines, ["45", "90", "180", "-180", "NaN"])

    # Seeded batches fold y quantized to 2^-20 degrees
    # (the step-427 pattern): a libm-versus-NumPy gap
    # of at most 4 ulp cannot flip the floor except on
    # a boundary landing within ~5e-8, none in these
    # batches, while any gross error moves the hash.
    _FOLD = (" c=mod(floor(pow2(y,20)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def check_batch(self, src):
        h = self.check(src)
        self.assertTrue(math.isfinite(h), src)
        self.assertGreaterEqual(h, 0.0, src)
        self.assertLess(h, 2147483647.0, src)

    def test_seeded_atand_batch(self):
        # x in [-8, 8) in steps of 1/131072, with
        # 0 / +-1 / +-Inf forced regularly.
        src = ("s=987654321; h=0;"
               " for t=1:25000,"
               " s=mod(s*48271,2147483647);"
               " x=mod(s,2097152)/131072-8;"
               " if mod(t,97)==0,"
               " x=mod(s,3)-1; end"
               " if mod(t,997)==0, x=1/0; end"
               " y=atand(x);"
               + self._FOLD +
               " end r=h;")
        self.check_batch(src)

    def test_seeded_atan2d_batch(self):
        # y, x in [-2, 2) independently seeded, all
        # four quadrants and the axes forced regularly.
        src = ("s=123456789; h=0;"
               " for t=1:25000,"
               " s=mod(s*48271,2147483647);"
               " y=mod(s,1048576)/262144-2;"
               " s=mod(s*48271,2147483647);"
               " x=mod(s,1048576)/262144-2;"
               " if mod(t,89)==0, x=0; end"
               " if mod(t,97)==0, y=0; end"
               " y=atan2d(y,x);"
               + self._FOLD +
               " end r=h;")
        self.check_batch(src)

    def test_seeded_tiny_huge_batches(self):
        # Tiny/subnormal and huge atand arguments; the
        # tiny answers fold scaled back by the same
        # power of two, the huge ones near +-90 by the
        # usual quantization.
        src = ("s=555555557; h=0;"
               " for t=1:10000,"
               " s=mod(s*48271,2147483647);"
               " x=(1048576+mod(s,1048576))/1048576;"
               " if mod(s,2)==0, x=-x; end"
               " e=-1070+mod(t,4)*300;"
               " y=atand(pow2(x,e));"
               " c=mod(floor(pow2(y,20-e)),2147483647);"
               " h=mod(h*1000003+c,2147483647);"
               " end r=h;")
        self.check_batch(src)
        src = ("s=555555557; h=0;"
               " for t=1:10000,"
               " s=mod(s*48271,2147483647);"
               " x=(1048576+mod(s,1048576))/1048576;"
               " if mod(s,2)==0, x=-x; end"
               " e=60+mod(t,4)*300;"
               " y=atand(pow2(x,e));"
               + self._FOLD +
               " end r=h;")
        self.check_batch(src)

    def test_hot_loop_timing(self):
        cases = (
            ("atand",
             "s=0; for k=1:30000,"
             " s=s+atand(mod(k,179)/90-0.99);"
             " end r=s;"),
            ("atan2d",
             "s=0; for k=1:30000,"
             " s=s+atan2d(mod(k,179)/90-0.99,"
             " mod(k,167)/80-1.04);"
             " end r=s;"),
        )
        for fn, src in cases:
            interp_value = float(
                run_source(src).env["r"].ravel()[0])
            with tempfile.TemporaryDirectory(
                    prefix=f"taraz-aot-{fn}-431-") as td:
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
