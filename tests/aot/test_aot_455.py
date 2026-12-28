#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for one-input pow2 in the AOT subset (step 455).

Every candidate named for this step was already
scalar-compiled -- hypot / atan2 / rem / mod in
_CALL2, fix / nextpow2 in _CALL1, sign through
taraz_sign, pow2(x, e) in _CALL2 since step 411
-- except the one-input form pow2(e) = 2.^e,
which step 411 left with the interpreter
because np.power(2, e) is a transcendental
whose last bit libm cannot promise, as log2's
could not before step 451 catalogued it. It now
compiles as libm exp2 direct in _CALL1 (scalar
and elementwise-array forms), as expm1 does,
with no fallback case: the domain is the whole
real line and there is no complex promotion.
The two-input scalar form stays taraz_pow2
(bit-exact ldexp, step 411) and its array form
stays with the interpreter, as do a logical or
complex one-input operand (pow2(true) = 2 and
pow2(1+1i) is complex there). Corners are
bit-exact: pow2(+-0) = 1, pow2(1) = 2,
pow2(-1) = 0.5, pow2(0.5) is sqrt(2) bit for
bit, pow2(Inf) = Inf, pow2(-Inf) = +0, NaN
stays NaN, every integer exponent from -1074
to 1023 answers its exact power of two
(pow2(-1074) = 5e-324, the smallest
subnormal), and both saturation boundaries
agree point for point: 1023.9999999999999
answers 1.7976931348621742e308 and pow2(1024)
is Inf, while pow2(-1075) is +0 (the exact
half of the smallest subnormal, ties to even)
and the next double up, -1074.9999999999998,
answers 5e-324. The general case is not
bit-exact, and cannot be through libm:
pow2(0.2) and pow2(-0.3) each differ by
exactly 1 ulp at run time (a literal call may
be constant-folded by cc onto either value;
the array form pins the runtime libm value).
Catalogued on this machine, libm exp2 against
NumPy np.power(2.0, x): differs on 166,296 of
the 600,001-point [-1, 1] grid, on 166,469 of
the 600,001-point [0, 1] grid, on 110,268 of
the 400,001-point [-10, 10] grid, on 110,434
of the 400,001-point [-100, 100] grid, on
161,817 of the 600,001-point [-1074, 1023]
grid, on 98,181 of the 400,001-point
[1000, 1024] grid and on 5,618 of the
600,001-point [-1075, -1022] grid, the
subnormal-result band, each by at most 1 ulp;
on 55,472 of 200,000 seeded (default_rng
45501) uniform [-1, 1] points, 55,481 of
200,000 seeded (45502) uniform [-1024, 1024]
points, 55,335 of 200,000 seeded (45503)
uniform [-10, 10] points, 54,057 of 200,000
seeded (45506) uniform [-1075, 1024] points,
8,620 of 50,000 seeded (45504) points within
1e-8 of 0 and 454 of 50,000 seeded (45507)
points in the subnormal band, each by at
most 1 ulp; and on none of the 2,098 integer
exponents -1074..1023, none of the 401
half-integers in [-100, 100] and none of
50,000 seeded (45505) tiny points -- the same
standing libm-versus-NumPy gap log2 already
carries, here never past 1 ulp. Wrong arity
(0 or 3 inputs), two requested outputs and a
string operand error identically in both
paths.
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

MAX_ULP = 1


def bits(x):
    return struct.pack(">d", float(x)).hex()


def ulp_diff(a, b):
    ia = struct.unpack(">q", struct.pack(">d", float(a)))[0]
    ib = struct.unpack(">q", struct.pack(">d", float(b)))[0]
    ia = ia if ia >= 0 else -2 ** 63 - ia
    ib = ib if ib >= 0 else -2 ** 63 - ib
    return abs(ia - ib)


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotPow2OneInput_455(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = run_source(src).env["r"].ravel()[0]
        if isinstance(interp, complex) or \
                getattr(interp, "imag", 0) != 0 or \
                str(getattr(interp, "dtype", "")) \
                .startswith("complex"):
            self.assertEqual(complex(value),
                             complex(interp), src)
        elif math.isnan(float(interp)):
            self.assertTrue(math.isnan(value), src)
        else:
            self.assertEqual(bits(value),
                             bits(float(interp)), src)
        if expected is not None:
            if isinstance(expected, complex):
                self.assertEqual(complex(value), expected,
                                 src)
            else:
                self.assertEqual(bits(value), bits(expected),
                                 src)
        return value

    def check_ulp(self, src):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, "compiled", src)
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertLessEqual(ulp_diff(value, interp),
                             MAX_ULP, src)
        return value

    def test_exact_corners(self):
        self.check("r=pow2(0);", 1.0)
        self.check("r=pow2(-0);", 1.0)
        self.check("r=pow2(1);", 2.0)
        self.check("r=pow2(-1);", 0.5)
        self.check("r=pow2(0.5);", 1.4142135623730951)
        self.check("r=pow2(-0.5);", 0.7071067811865476)
        self.check("r=pow2(2.5);", 5.656854249492381)
        self.check("r=pow2(-2.5);", 0.1767766952966369)
        self.check("r=pow2(10);", 1024.0)
        self.check("r=pow2(-10);", 0.0009765625)
        self.check("r=pow2(100);", 1.2676506002282294e30)
        self.check("r=pow2(-100);", 7.888609052210118e-31)
        self.check("r=pow2(1/0);", math.inf)
        self.check("r=pow2(-1/0);", 0.0)
        self.check("r=1/pow2(-1/0);", math.inf)
        self.check("r=pow2(0/0);")
        # Exponent extremes and both saturation
        # boundaries, point for point.
        self.check("r=pow2(1023);", 8.98846567431158e307)
        self.check("r=pow2(1023.9999999999999);",
                   1.7976931348621742e308)
        self.check("r=pow2(1024);", math.inf)
        self.check("r=pow2(-1022);",
                   2.2250738585072014e-308)
        self.check("r=pow2(-1074);", 5e-324)
        self.check("r=pow2(-1074.9999999999998);", 5e-324)
        self.check("r=pow2(-1075);", 0.0)
        self.check("r=1/pow2(-1075);", math.inf)
        self.check("r=pow2(-2000);", 0.0)
        self.check("r=pow2(2000);", math.inf)

    def test_runtime_one_ulp_pins(self):
        # The array form forces the runtime libm
        # value (a literal call may be constant-
        # folded by cc onto either value): exactly
        # 1 ulp from the interpreter.
        for src, expected in (
                ("a=[0.2 0.2]; b=pow2(a); r=b(2);",
                 1.148698354997035),
                ("a=[-0.3 -0.3]; b=pow2(a); r=b(2);",
                 0.8122523963562356)):
            value, path = run_aot(src, "r")
            self.assertEqual(path, "compiled", src)
            self.assertEqual(bits(value), bits(expected),
                             src)
            interp = float(
                run_source(src).env["r"].ravel()[0])
            self.assertEqual(ulp_diff(value, interp), 1,
                             src)

    def test_two_input_form_unchanged(self):
        # Step 411's scalar ldexp form still
        # compiles bit-exact; its array form still
        # stays with the interpreter.
        self.check("r=pow2(3,2);", 12.0)
        self.check("r=pow2(1.5,10);", 1536.0)
        self.check("r=pow2(3,-2);", 0.75)
        self.check("a=[1 2]; b=pow2(a,1); r=b(2);", 4.0,
                   path="interpreter")
        self.check("a=[1 2]; b=pow2(1,a); r=b(2);", 4.0,
                   path="interpreter")

    def test_scalar_general(self):
        for x in ("0.2", "-0.3", "0.7", "1.5", "3.3",
                  "-7.7", "26.26", "100.5", "-100.5",
                  "0.001", "-0.001", "123.456",
                  "-999.5", "999.5"):
            self.check_ulp(f"r=pow2({x});")
        self.check("x=8; r=pow2(x);", 256.0)
        self.check("x=0; r=pow2(x);", 1.0)
        self.check("function y=f(x), y=pow2(x);"
                   " end r=f(8);", 256.0)
        self.check("r=pow2(pow2(2));", 16.0)

    def test_array_forms(self):
        self.check("a=[0 1;-1 0.5]; b=pow2(a);"
                   " r=b(2,2);", 1.4142135623730951)
        self.check("a=[0 1;-1 0.5]; b=pow2(a);"
                   " r=b(1,1);", 1.0)
        self.check("a=[-2 -1 0 1 2]; b=pow2(a); r=b(4);",
                   2.0)
        # In place.
        self.check("a=[0 3]; a=pow2(a); r=a(1);", 1.0)
        self.check("a=[0 3]; a=pow2(a); r=a(2);", 8.0)
        self.check("a=[-1 1]; a=pow2(a); r=a(1);", 0.5)

    def test_fallbacks_and_errors(self):
        self.check("r=pow2(true);", 2.0,
                   path="interpreter")
        self.check("r=pow2(false);", 1.0,
                   path="interpreter")
        value, path = run_aot("r=pow2(1+1i);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(
            complex(value),
            1.5384778027279442 + 1.2779225526272695j)
        self.check("pow2=[10 20 30]; r=pow2(2);", 20.0)
        self.check("function y=pow2(a), y=a+1; end"
                   " r=pow2(5);", 6.0)
        for src in ("r=pow2();",
                    "r=pow2(1,2,3);",
                    "r=pow2('a');",
                    "[x,y]=pow2(3); r=x;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-pow2-455-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(pow2(3)), disp(pow2(0)),"
                " disp(pow2(-1)), disp(pow2(1024)),"
                " disp(pow2(-1075)), disp(pow2(0/0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            lines = run.stdout.strip().splitlines()
            self.assertEqual(
                lines, ["8", "1", "0.5", "Inf", "0",
                        "NaN"])
            # The two-input array form is outside
            # the standalone subset and fails the
            # build, as it did before this step.
            with self.assertRaises(Exception):
                build_standalone(
                    "a=[1 2]; b=pow2(a,1); disp(b(1))",
                    out)

    # Seeded batches fold y quantized to 2^-20 (the
    # step-451 pattern): a libm-versus-NumPy gap of
    # at most 1 ulp cannot flip the floor except on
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
        # 30,000 cases: x in [-1, 1) in steps of
        # 1/1048576, with 0, 0.5 and 1 forced
        # regularly; y in [0.5, 2].
        src = ("s=987654321; h=0;"
               " for t=1:30000,"
               " s=mod(s*48271,2147483647);"
               " x=(mod(s,2097152)-1048576)/1048576;"
               " if mod(t,97)==0, x=0; end"
               " if mod(t,89)==0, x=0.5; end"
               " if mod(t,83)==0, x=1; end"
               " y=pow2(x);"
               + self._FOLD +
               " end r=h;")
        self.check_batch(src)

    def test_seeded_exponent_batch(self):
        # 20,000 cases over the exponent range:
        # fraction in [0, 1), exponent cycling
        # -1000, -500, 0, 500, 1000; the fold
        # quantizes y / 2^e, the fraction's own
        # pow2 in [1, 2), the division by a power
        # of two being exact scaling.
        src = ("s=123456789; h=0;"
               " for t=1:20000,"
               " s=mod(s*48271,2147483647);"
               " x=mod(s,1048576)/1048576;"
               " e=-1000+mod(t,5)*500;"
               " y=pow2(x+e)/pow2(e);"
               + self._FOLD +
               " end r=h;")
        self.check_batch(src)

    def test_seeded_near_zero_batch(self):
        # 20,000 cases within 1/1024 of 0 on both
        # sides, where pow2(x) crosses 1 and the
        # ulp gap is at its densest relative to
        # the answer.
        src = ("s=555555557; h=0;"
               " for t=1:20000,"
               " s=mod(s*48271,2147483647);"
               " x=(mod(s,2097152)-1048576)"
               "/1073741824;"
               " y=pow2(x);"
               + self._FOLD +
               " end r=h;")
        self.check_batch(src)

    def check_timing(self, name, src):
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix=f"taraz-aot-{name}-455-") as td:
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
        print(f"{name} hot loop: interpreter "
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

    def test_hot_loop_timing(self):
        self.check_timing(
            "pow2",
            "s=0; for k=1:30000,"
            " s=s+pow2(mod(k,179)/90-1);"
            " end r=s;")


if __name__ == "__main__":
    unittest.main()
