#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for tand in the AOT subset (step 423).

tand was absent from aot.py entirely. The interpreter
reduces exactly modulo 360 (np.mod), answers the exact
table at the multiples of 30 and 45 degrees -- the
quotient of the exact sine and cosine there, so
tand(45) = 1, tand(30) is the once-rounded
0.5/(sqrt(3)/2), tand(90) = Inf and tand(270) = -Inf
by the sine's sign at the pole (step 393), exact zeros
at 0/180 answered +0 -- and otherwise takes tan of the
reduced angle times the once-rounded pi/180. The
compiled form mirrors each step -- taraz_mod (fmod is
exact at every magnitude, and its sign adjustment is
np.mod's single addition, so a tiny negative angle
reduces to exactly 360.0 in both), the same table with
the two quotients as exact hex doubles, the step-415
constant 0x1.1df46a2529d39p-6, and libm tan as the
compiled tan already uses. The exact table, poles,
signed zeros (tand(-0) and tand(-180) are +0 through
the table), subnormal, Inf (reduces to NaN) and NaN
answers are bit-exact. The general case is not, and
cannot be through libm: the interpreter's np.tan is
NumPy's SIMD tan, which differs from libm tan by
1 ulp on most differing inputs. Catalogued on this
machine (NumPy 1.26.4, AVX-512): on the dense
1/1024-degree grid of reduced angles, 147,041 of
368,640 differ, at most 3 ulp (143,083 by 1 ulp,
3,885 by 2, 80 by 3, table angles exact); in the
seeded batches below, 9,921 of 25,000 degrees cases
and 2,963 of 10,000 huge cases differ, at most 3 and
2 ulp, and 0 of 10,000 tiny cases differ. Against a
200-bit mpmath reference, libm is the correctly
rounded side on 21,124 of 21,200 sampled differences
-- the compiled answer is the more accurate one, the
same standing libm-versus-NumPy gap tan / exp / log
already carry in this subset (step 307 catalogued
the same for pow). No fallback case. Scalar and
elementwise-array forms compile (the _CALL1 route); a
logical or complex operand stays with the interpreter,
and wrong arity / a string operand error identically
in both paths.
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

SQ3 = math.sqrt(3.0) / 2.0
T30 = 0.5 / SQ3
T60 = SQ3 / 0.5


def bits(x):
    return struct.pack(">d", float(x)).hex()


def ulp_diff(a, b):
    ia = struct.unpack(">q", struct.pack(">d", float(a)))[0]
    ib = struct.unpack(">q", struct.pack(">d", float(b)))[0]
    ia = ia if ia >= 0 else -2 ** 63 - ia
    ib = ib if ib >= 0 else -2 ** 63 - ib
    return abs(ia - ib)


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotTanDeg_423(unittest.TestCase):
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

    def check_ulp(self, src, max_ulp=3):
        # General-angle agreement: libm tan against the
        # interpreter's NumPy SIMD tan, at most 3 ulp
        # on the dense grid (see the module docstring).
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, "compiled", src)
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertLessEqual(ulp_diff(value, interp),
                             max_ulp, src)
        return value

    def test_scalar_exact_table(self):
        # Every row of the exact table, poles included.
        for ang, tv in (
                (0, 0.0), (30, T30), (45, 1.0), (60, T60),
                (90, math.inf), (120, -T60), (135, -1.0),
                (150, -T30), (180, 0.0), (210, T30),
                (225, 1.0), (240, T60), (270, -math.inf),
                (300, -T60), (315, -1.0), (330, -T30)):
            self.check(f"r=tand({ang});", tv)
        # Negative and whole-turn equivalents reduce
        # exactly, pole signs and signed zeros included:
        # tand(-90) is -Inf and tand(-270) is Inf, as the
        # reduced 270 / 90 rows answer.
        self.check("r=tand(-0);", 0.0)
        self.check("r=tand(-180);", 0.0)
        self.check("r=tand(-30);", -T30)
        self.check("r=tand(-45);", -1.0)
        self.check("r=tand(-90);", -math.inf)
        self.check("r=tand(-270);", math.inf)
        self.check("r=tand(360);", 0.0)
        self.check("r=tand(-360);", 0.0)
        self.check("r=tand(450);", math.inf)
        self.check("r=tand(630);", -math.inf)
        self.check("r=tand(360000045);", 1.0)
        self.check("r=tand(-360000090);", -math.inf)
        self.check_ulp("r=tand(9007199254740992);")
        self.check_ulp("r=tand(-1152921504606846976);")
        # The exact zeros are +0, never -0.
        self.check("r=1/tand(0);", math.inf)
        self.check("r=1/tand(180);", math.inf)
        self.check("r=1/tand(-180);", math.inf)

    def test_scalar_general_and_edges(self):
        self.check_ulp("r=tand(33.3);")
        self.check_ulp("r=tand(-12345.678);")
        self.check_ulp("r=tand(12345.678);")
        # Just off a special angle is not the table, and
        # just off the pole is huge finite, either sign.
        self.check_ulp("r=tand(30.000000000000004);")
        self.check_ulp("r=tand(44.99999999999999);")
        self.check_ulp("r=tand(89.99999999999999);")
        self.check_ulp("r=tand(90.00000000000001);")
        self.check_ulp("r=tand(269.99999999999994);")
        self.check_ulp("r=tand(270.00000000000006);")
        self.check_ulp("r=tand(180.00000000000003);")
        # Huge finite arguments reduce exactly.
        self.check_ulp("r=tand(1e308);")
        self.check_ulp("r=tand(-1e308);")
        self.check_ulp("r=tand(1.7976931348623157e308);")
        self.check_ulp("r=tand(-1.7976931348623157e308);")
        # Inf reduces to NaN; NaN stays NaN.
        self.check("r=tand(1/0);")
        self.check("r=tand(-1/0);")
        self.check("r=tand(0/0);")
        self.check("r=tand(-(0/0));")
        # Subnormal boundary: a positive smallest
        # subnormal underflows to +0; a negative one
        # reduces to exactly 360 and answers
        # tan(2*pi) of the rounded constant, not -0.
        self.check("r=tand(5e-324);", 0.0)
        self.check("r=tand(-5e-324);",
                   -2.4492935982947064e-16)
        self.check_ulp("r=tand(1e-300);")
        self.check("r=tand(-1e-300);",
                   -2.4492935982947064e-16)
        # In expressions and user functions.
        self.check("x=45; r=tand(x)^2+tand(30);", 1.0 + T30)
        self.check("function y=f(x), y=tand(x)+1; end"
                   " r=f(45);", 2.0)

    def test_array_forms(self):
        self.check("a=[0 30;45 60]; b=tand(a);"
                   " r=sum(sum(b));", T30 + 1.0 + T60)
        self.check("a=[90 270]; b=tand(a); r=b(1);",
                   math.inf)
        self.check("a=[90 270]; b=tand(a); r=b(2);",
                   -math.inf)
        # In place.
        self.check("a=[45 90]; a=tand(a); r=a(1);", 1.0)
        self.check("a=[270 45]; a=tand(a); r=a(1);",
                   -math.inf)

    def test_fallbacks_and_errors(self):
        # Logical and complex operands stay with the
        # interpreter.
        self.check("r=tand(true);", path="interpreter")
        value, path = run_aot("r=tand(1+2i);", "r")
        self.assertEqual(path, "interpreter")
        # Shadowing keeps the interpreter's meaning.
        self.check("tand=[10 20 30]; r=tand(2);", 20.0)
        self.check("function y=tand(x), y=x+1; end"
                   " r=tand(5);", 6.0)
        # Wrong arity and a string operand error
        # identically in both paths.
        for src in ("r=tand(1,2);",
                    "r=tand();",
                    "[a,b]=tand(1); r=a;",
                    "r=tand('a');"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-tand-423-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(tand(45)), disp(tand(90)),"
                " disp(tand(270)), disp(tand(1/0)),"
                " disp(tand(180))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            lines = run.stdout.strip().splitlines()
            self.assertEqual(
                lines, ["1", "Inf", "-Inf", "NaN", "0"])

    # The seeded degrees and huge batches fold y
    # quantized to about 2^-20 relative, with the two
    # infinities coded apart: y is first scaled by a
    # power of two into roughly [1, 1024] (exact), then
    # floor(z * 2^20) is folded modulo a prime. A
    # libm-versus-NumPy difference of at most 3 ulp
    # moves z * 2^20 by at most about 7e-7, so it
    # cannot flip the floor except on a boundary
    # landing within that distance -- none occurs in
    # these seeded batches (verified against both
    # implementations) -- while any gross error (wrong
    # constant, wrong reduction, wrong table) moves
    # the hash. Exact ulp counts for these batches are
    # catalogued in the module docstring. The hash
    # update is exact integer work in doubles
    # (h * 1000003 stays below 2^53). 25,000 + 10,000
    # + 10,000 iterations: 45,000 cases. Each batch
    # also asserts its hash is a finite residue, so a
    # NaN hash can never pass vacuously.
    _FOLD = (" if y==1/0, c=123456789;"
             " elseif y==-1/0, c=987654321;"
             " else"
             " if abs(y)>=1024, z=pow2(y,-10);"
             " elseif abs(y)>=1, z=y;"
             " elseif abs(y)>=0.001, z=pow2(y,10);"
             " else z=pow2(y,20); end"
             " c=mod(floor(pow2(z,20)),2147483647);"
             " end"
             " h=mod(h*1000003+c,2147483647);")

    def check_batch(self, src):
        h = self.check(src)
        self.assertTrue(math.isfinite(h), src)
        self.assertGreaterEqual(h, 0.0, src)
        self.assertLess(h, 2147483647.0, src)

    def test_seeded_degrees_batch(self):
        # x in [-1024, 1024) degrees in steps of 1/1024,
        # with exact special angles forced regularly --
        # the poles among them, so the Inf codes fold.
        src = ("s=987654321; h=0;"
               " for t=1:25000,"
               " s=mod(s*48271,2147483647);"
               " x=mod(s,2097152)/1024-1024;"
               " if mod(t,97)==0,"
               " x=mod(s,25)*30-360; end"
               " if mod(t,89)==0, x=x+45; end"
               " y=tand(x);"
               + self._FOLD +
               " end r=h;")
        self.check_batch(src)

    def test_seeded_huge_batch(self):
        # Huge arguments: up to about 2^71, every third
        # about 2^171, every fifth a whole number of
        # turns plus a fraction, either sign -- the
        # exact modulo-360 reduction is what is on
        # trial here.
        src = ("s=123456789; h=0;"
               " for t=1:10000,"
               " s=mod(s*48271,2147483647);"
               " x=(mod(s,2147483647)-1073741823)"
               "*1099511627776;"
               " if mod(t,3)==0,"
               " x=x*1.2676506002282294e30; end"
               " if mod(t,5)==0,"
               " x=mod(s,1000000007)*360"
               "+mod(s,36000)/100; end"
               " if mod(t,7)==0, x=-x; end"
               " y=tand(x);"
               + self._FOLD +
               " end r=h;")
        self.check_batch(src)

    def test_seeded_tiny_batch_bitwise(self):
        # Tiny and subnormal arguments, either sign. A
        # positive one answers a tiny positive y, folded
        # by pow2(y, 1074) so every subnormal bit
        # counts; a negative one reduces to exactly 360
        # and answers tan(2*pi) of the rounded constant
        # (about -2.4e-16), folded by the usual scaling.
        src = ("s=555555557; h=0;"
               " for t=1:10000,"
               " s=mod(s*48271,2147483647);"
               " x=(1048576+mod(s,1048576))/1048576;"
               " if mod(s,2)==0, x=-x; end"
               " e=-1070+mod(t,4)*300;"
               " y=tand(pow2(x,e));"
               " if y<0,"
               " c=mod(floor(pow2(y,90)),2147483647);"
               " else"
               " c=mod(floor(pow2(y,1074)),2147483647);"
               " end"
               " h=mod(h*1000003+c,2147483647);"
               " end r=h;")
        self.check_batch(src)

    def test_hot_loop_timing(self):
        # Angles 1..89 degrees: the special angles are
        # in the loop, the pole at 90 is not, so the
        # sum stays finite.
        src = ("s=0; for k=1:50000,"
               " s=s+tand(mod(k,89)+1);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-tand-423-") as td:
            bin_path = compile_binary(src, "r", workdir=td)
            out = subprocess.run([bin_path],
                                 capture_output=True, text=True)
            # The sum agrees to libm-versus-NumPy ulp
            # noise accumulated over 50,000 terms.
            self.assertLessEqual(
                abs(float(out.stdout.strip()) - interp_value),
                abs(interp_value) * 1e-12)
            run_source(src)
            subprocess.run([bin_path], capture_output=True)
            interp_times, binary_times = [], []
            for _ in range(5):
                start = time.perf_counter()
                run_source(src)
                interp_times.append(
                    (time.perf_counter() - start) * 1000.0)
                start = time.perf_counter()
                subprocess.run([bin_path],
                               capture_output=True)
                binary_times.append(
                    (time.perf_counter() - start) * 1000.0)
            interp_ms = statistics.median(interp_times)
            binary_ms = statistics.median(binary_times)
        print(f"tand hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
