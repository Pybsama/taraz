#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for asind / acosd in the AOT subset (step 427).

Neither was in aot.py. The interpreter is np.arcsin /
np.arccos times the once-rounded 180/pi, with no exact
table -- asind(0.5) is 30.000000000000004, not 30 --
and complex promotion off the real domain: asind(2)
is 90 + 75.456...i and asind(Inf) is NaN + Inf*i. The
compiled form mirrors each step: libm asin / acos
times the step-415 hex constant 0x1.ca5dc1a63c1f8p+5,
falling back through taraz_domain_fail wherever
|x| > 1, Inf included, exactly as the compiled
asin / acos already do, so the interpreter's complex
answer stands, for a scalar and for an array with an
off-domain element alike. NaN stays NaN, asind(-0)
is -0, and the endpoints asind(+-1) = +-90,
acosd(1) = +0, acosd(-1) = 180, acosd(+-0) = 90 are
bit-exact, as are asind(0.5) and the subnormal
answers. The general case is not bit-exact, and
cannot be through libm: the interpreter's np.arcsin /
np.arccos are NumPy's SIMD forms. Catalogued on this
machine (NumPy 1.26.4): on the dense x = k/2^20 grid
of [-1, 1], 2,097,153 points, asind differs on
478,210 points by at most 4 ulp and acosd on 497,894
by at most 2 ulp (acosd(0.5) itself differs by
2 ulp); in seeded batches of 200,000 uniform and
200,000 near-endpoint points the maxima are the same
4 and 2 ulp. Against a 60-digit mpmath reference on
40,000 seeded points each, the libm side is the
closer one on 4,825 of 9,555 asind differences (the
NumPy side on 4,016) and on 4,730 of 10,115 acosd
differences (NumPy on 4,516) -- neither side is the
correctly rounded degrees value in general, both
rounding twice through radians, the same standing
libm-versus-NumPy gap tan / tand already carry in
this subset. Scalar and elementwise-array forms
compile (the _CALL1 route); a logical or complex
operand stays with the interpreter, and wrong arity
/ a string operand error identically in both paths.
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

MAX_ULP = {"asind": 4, "acosd": 2}


def bits(x):
    return struct.pack(">d", float(x)).hex()


def ulp_diff(a, b):
    ia = struct.unpack(">q", struct.pack(">d", float(a)))[0]
    ib = struct.unpack(">q", struct.pack(">d", float(b)))[0]
    ia = ia if ia >= 0 else -2 ** 63 - ia
    ib = ib if ib >= 0 else -2 ** 63 - ib
    return abs(ia - ib)


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotInvDeg_427(unittest.TestCase):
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
        # General agreement: libm asin/acos against the
        # interpreter's NumPy SIMD forms, at most the
        # catalogued ulp cap on the dense grid (see the
        # module docstring).
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, "compiled", src)
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertLessEqual(ulp_diff(value, interp),
                             MAX_ULP[fn], src)
        return value

    def test_scalar_exact_endpoints_and_zeros(self):
        self.check("r=asind(0);", 0.0)
        self.check("r=asind(-0);", -0.0)
        self.check("r=1/asind(-0);", -math.inf)
        self.check("r=asind(1);", 90.0)
        self.check("r=asind(-1);", -90.0)
        self.check("r=acosd(1);", 0.0)
        self.check("r=1/acosd(1);", math.inf)
        self.check("r=acosd(-1);", 180.0)
        self.check("r=acosd(0);", 90.0)
        self.check("r=acosd(-0);", 90.0)
        # No exact table in the interpreter, so none in
        # the compiled form either: these agree bit for
        # bit, rounded values and all.
        self.check("r=asind(0.5);", 30.000000000000004)
        self.check("r=asind(-0.5);", -30.000000000000004)
        self.check("r=acosd(-0.5);", 120.00000000000001)
        self.check("r=acosd(0.7071067811865476);", 45.0)
        self.check("r=asind(0.8660254037844386);",
                   59.99999999999999)
        # Subnormal and tiny arguments.
        self.check("r=asind(5e-324);", 2.8e-322)
        self.check("r=asind(-5e-324);", -2.8e-322)
        self.check("r=acosd(5e-324);", 90.0)
        self.check("r=acosd(-5e-324);", 90.0)
        self.check("r=asind(1e-300);",
                   5.729577951308232e-299)
        # NaN stays NaN, compiled.
        self.check("r=asind(0/0);")
        self.check("r=acosd(0/0);")
        self.check("r=asind(-(0/0));")

    def test_scalar_general(self):
        for fn in ("asind", "acosd"):
            for x in ("0.3", "-0.3", "0.7071067811865476",
                      "0.9999999999999999",
                      "-0.9999999999999999",
                      "0.999999", "-0.999999",
                      "1e-8", "-1e-8", "0.123456789"):
                self.check_ulp(fn, f"r={fn}({x});")
        # acosd(0.5) is the catalogued 2-ulp case.
        self.check_ulp("acosd", "r=acosd(0.5);")
        # In expressions and user functions.
        self.check("x=1; r=asind(x)^2+acosd(x);", 8100.0)
        self.check("function y=f(x), y=acosd(x)+1; end"
                   " r=f(1);", 1.0)

    def test_domain_fallback(self):
        # |x| > 1, Inf included: the interpreter's
        # complex promotion stands, scalar and array.
        for src in ("r=asind(2);", "r=acosd(-2);",
                    "r=asind(1/0);", "r=acosd(-1/0);",
                    "r=asind(1.0000000000000002);",
                    "a=[0.5 2]; b=acosd(a); r=b(1);",
                    "a=[0 0.5;2 -1]; b=asind(a); r=b(2,1);"):
            value, path = run_aot(src, "r")
            self.assertEqual(path, "interpreter", src)
            interp = complex(
                run_source(src).env["r"].ravel()[0])
            got = complex(value)
            for g, e in ((got.real, interp.real),
                         (got.imag, interp.imag)):
                if math.isnan(e):
                    self.assertTrue(math.isnan(g), src)
                else:
                    self.assertEqual(bits(g), bits(e), src)

    def test_array_forms(self):
        self.check("a=[0 1;-1 0.5]; b=asind(a);"
                   " r=b(2,2);", 30.000000000000004)
        self.check("a=[0 1;-1 0.5]; b=asind(a);"
                   " r=b(1,2)+b(2,1);", 0.0)
        self.check("a=[1 -1]; b=acosd(a); r=b(2);", 180.0)
        self.check("a=[1 0]; b=acosd(a); r=b(1);", 0.0)
        # In place.
        self.check("a=[1 0]; a=asind(a); r=a(1);", 90.0)
        self.check("a=[-1 1]; a=acosd(a); r=a(1);", 180.0)

    def test_fallbacks_and_errors(self):
        # Logical and complex operands stay with the
        # interpreter.
        self.check("r=asind(true);", 90.0,
                   path="interpreter")
        value, path = run_aot("r=acosd(1+2i);", "r")
        self.assertEqual(path, "interpreter")
        # Shadowing keeps the interpreter's meaning.
        self.check("asind=[10 20 30]; r=asind(2);", 20.0)
        self.check("function y=acosd(x), y=x+1; end"
                   " r=acosd(5);", 6.0)
        # Wrong arity and a string operand error
        # identically in both paths.
        for src in ("r=asind(1,2);",
                    "r=acosd();",
                    "[a,b]=asind(1); r=a;",
                    "r=acosd('a');"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-invdeg-427-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(asind(1)), disp(acosd(-1)),"
                " disp(acosd(1)), disp(asind(0/0)),"
                " disp(acosd(0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            lines = run.stdout.strip().splitlines()
            self.assertEqual(
                lines, ["90", "180", "0", "NaN", "90"])
            # Off-domain standalone has no interpreter
            # to promote to complex: it reports the
            # limit and exits nonzero, as asin does.
            out2 = os.path.join(td, "prog2")
            build_standalone("disp(asind(2))", out2)
            run2 = subprocess.run([out2],
                                  capture_output=True,
                                  text=True)
            self.assertNotEqual(run2.returncode, 0)

    # The seeded batches fold y quantized to 2^-20
    # degrees: floor(y * 2^20) modulo a prime. A
    # libm-versus-NumPy difference of at most 4 ulp
    # moves y * 2^20 by at most about 5e-8, so it
    # cannot flip the floor except on a boundary
    # landing within that distance -- none occurs in
    # these seeded batches (verified against both
    # implementations) -- while any gross error
    # (wrong constant, wrong function, a fabricated
    # exact table) moves the hash. Exact ulp counts
    # are catalogued in the module docstring. The
    # hash update is exact integer work in doubles
    # (h * 1000003 stays below 2^53). Each batch also
    # asserts its hash is a finite residue, so a NaN
    # hash can never pass vacuously.
    _FOLD = (" c=mod(floor(pow2(y,20)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def check_batch(self, src):
        h = self.check(src)
        self.assertTrue(math.isfinite(h), src)
        self.assertGreaterEqual(h, 0.0, src)
        self.assertLess(h, 2147483647.0, src)

    def test_seeded_domain_batches(self):
        # x in [-1, 1) in steps of 1/1048576, with the
        # endpoints -1 / 0 / 1 forced regularly.
        for fn in ("asind", "acosd"):
            src = ("s=987654321; h=0;"
                   " for t=1:25000,"
                   " s=mod(s*48271,2147483647);"
                   " x=mod(s,2097152)/1048576-1;"
                   " if mod(t,97)==0,"
                   " x=mod(s,3)-1; end"
                   f" y={fn}(x);"
                   + self._FOLD +
                   " end r=h;")
            self.check_batch(src)

    def test_seeded_near_endpoint_batches(self):
        # x within 2^-20 of +-1, either sign -- where
        # the derivative blows up and the ulp gap is
        # widest.
        for fn in ("asind", "acosd"):
            src = ("s=123456789; h=0;"
                   " for t=1:10000,"
                   " s=mod(s*48271,2147483647);"
                   " x=1-pow2(mod(s,1048576)+1,-40);"
                   " if mod(t,2)==0, x=-x; end"
                   f" y={fn}(x);"
                   + self._FOLD +
                   " end r=h;")
            self.check_batch(src)

    def test_seeded_tiny_batches(self):
        # Tiny and subnormal arguments, either sign.
        # asind answers a tiny y, folded scaled back
        # by the same power of two (pow2(y, 20-e), so
        # the subnormal bits count at every scale);
        # acosd answers near 90, folded by the usual
        # quantization.
        src = ("s=555555557; h=0;"
               " for t=1:10000,"
               " s=mod(s*48271,2147483647);"
               " x=(1048576+mod(s,1048576))/1048576;"
               " if mod(s,2)==0, x=-x; end"
               " e=-1070+mod(t,4)*300;"
               " y=asind(pow2(x,e));"
               " c=mod(floor(pow2(y,20-e)),2147483647);"
               " h=mod(h*1000003+c,2147483647);"
               " end r=h;")
        self.check_batch(src)
        src = ("s=555555557; h=0;"
               " for t=1:10000,"
               " s=mod(s*48271,2147483647);"
               " x=(1048576+mod(s,1048576))/1048576;"
               " if mod(s,2)==0, x=-x; end"
               " e=-60+mod(t,4)*15;"
               " y=acosd(pow2(x,e));"
               + self._FOLD +
               " end r=h;")
        self.check_batch(src)

    def test_hot_loop_timing(self):
        for fn in ("asind", "acosd"):
            src = (f"s=0; for k=1:30000,"
                   f" s=s+{fn}(mod(k,179)/90-0.99);"
                   " end r=s;")
            interp_value = float(
                run_source(src).env["r"].ravel()[0])
            with tempfile.TemporaryDirectory(
                    prefix=f"taraz-aot-{fn}-427-") as td:
                bin_path = compile_binary(src, "r",
                                          workdir=td)
                out = subprocess.run([bin_path],
                                     capture_output=True,
                                     text=True)
                # The sum agrees to libm-versus-NumPy
                # ulp noise accumulated over 30,000
                # terms.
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
