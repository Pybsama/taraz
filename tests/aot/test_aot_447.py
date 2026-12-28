#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for log1p / expm1 in the AOT subset
(step 447).

Neither was in aot.py. The interpreter is
np.log1p / np.expm1 with complex promotion off
the real domain (mr._el39_simple through
mr._el39_apply), so the compiled forms split by
domain: expm1, whose domain is the whole real
line (expm1(-Inf) = -1, expm1(Inf) = Inf, no
fallback case), is libm expm1 direct as asinh
(step 443) already is, while log1p (x < -1
promotes: log1p(-2) = 3.141592653589793i,
log1p(-1.5) = -0.6931471805599453 +
3.141592653589793i, log1p(-Inf) = Inf +
3.141592653589793i) goes through a domain-
checked helper falling back to the interpreter's
complex answer exactly as acosh does, an array
holding one off-domain element falling back
whole -- which also keeps the interpreter's
answer where a NaN element suppresses promotion
and the off-domain element stays a real NaN.
Corners are bit-exact: log1p(+-0) = +-0,
expm1(+-0) = +-0, log1p(-1) = -Inf, log1p(Inf)
= Inf, subnormal inputs pass through both
unchanged, NaN stays NaN in both, and the
expm1 overflow boundary agrees point for
point: 709.782712893384 is finite
(1.7976931348622732e+308) and the next double
up, 709.7827128933841, overflows to Inf in
both paths. The general case is not bit-exact,
and cannot be through libm: log1p(0.25) and
expm1(1) each differ by exactly 1 ulp at run
time (a literal call may be constant-folded by
cc onto either value; the array form pins the
runtime libm value). Catalogued on this
machine, libm against NumPy: log1p differs on
164,677 of the 600,001-point [-1, 1] grid and
94,033 of the 400,001-point [-1, 10] grid,
each by at most 2 ulp, on 55,039 of 200,000
seeded uniform [-1, 1] points by at most
2 ulp, on 40,991 of 200,000 seeded positive
log-spread points in [1e-16, 1e308] by at most
2 ulp, on 10,450 of 50,000 seeded points near
-1 by at most 1 ulp and on 29 of 50,000 seeded
tiny points by at most 1 ulp; expm1 differs on
87,971 of the 600,001-point [-1, 1] grid and
69,034 of the 400,001-point [-10, 10] grid,
each by at most 2 ulp, on 29,450 of 200,000
seeded uniform [-1, 1] points and 12,520 of
200,000 seeded signed log-spread points, each
by at most 2 ulp, on 10,965 of 200,000 seeded
uniform [-700, 700] points by at most 1 ulp,
on 2,768 of 50,000 seeded points in [-50, -30]
by at most 1 ulp and on none of 50,000 seeded
tiny points -- the same standing libm-versus-
NumPy gap sinh / cosh / tanh already carry.
Scalar and elementwise-array forms compile
(the _CALL1 route); a logical or complex
operand stays with the interpreter, and wrong
arity / a string operand error identically in
both paths.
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

MAX_ULP = 2


def bits(x):
    return struct.pack(">d", float(x)).hex()


def ulp_diff(a, b):
    ia = struct.unpack(">q", struct.pack(">d", float(a)))[0]
    ib = struct.unpack(">q", struct.pack(">d", float(b)))[0]
    ia = ia if ia >= 0 else -2 ** 63 - ia
    ib = ib if ib >= 0 else -2 ** 63 - ib
    return abs(ia - ib)


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotLog1pExpm1_447(unittest.TestCase):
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

    def test_log1p_exact_corners(self):
        self.check("r=log1p(0);", 0.0)
        self.check("r=log1p(-0);", -0.0)
        self.check("r=1/log1p(-0);", -math.inf)
        self.check("r=log1p(1);", 0.6931471805599453)
        self.check("r=log1p(-0.5);", -0.6931471805599453)
        self.check("r=log1p(10);", 2.3978952727983707)
        self.check("r=log1p(1e-16);", 1e-16)
        self.check("r=log1p(-1e-16);", -1e-16)
        self.check("r=log1p(-1);", -math.inf)
        self.check("r=log1p(1/0);", math.inf)
        self.check("r=log1p(5e-324);", 5e-324)
        self.check("r=log1p(-5e-324);", -5e-324)
        self.check("r=log1p(0/0);")
        self.check("r=log1p(1e308);", 709.1962086421661)
        # Largest double below the -1 endpoint
        # from above: 1 + x is 2^-53 exactly.
        self.check("r=log1p(-0.9999999999999999);",
                   -36.7368005696771)

    def test_expm1_exact_corners(self):
        self.check("r=expm1(0);", 0.0)
        self.check("r=expm1(-0);", -0.0)
        self.check("r=1/expm1(-0);", -math.inf)
        self.check("r=expm1(-1);", -0.6321205588285577)
        self.check("r=expm1(0.5);", 0.6487212707001282)
        self.check("r=expm1(2);", 6.38905609893065)
        self.check("r=expm1(-10);", -0.9999546000702375)
        self.check("r=expm1(1e-16);", 1e-16)
        self.check("r=expm1(-1e-16);", -1e-16)
        self.check("r=expm1(-1/0);", -1.0)
        self.check("r=expm1(1/0);", math.inf)
        self.check("r=expm1(5e-324);", 5e-324)
        self.check("r=expm1(-5e-324);", -5e-324)
        self.check("r=expm1(0/0);")
        self.check("r=expm1(700);", 1.0142320547350045e+304)
        self.check("r=expm1(-36);", -0.9999999999999998)
        self.check("r=expm1(-100);", -1.0)
        # Overflow boundary, point for point.
        self.check("r=expm1(709.782712893384);",
                   1.7976931348622732e+308)
        self.check("r=expm1(709.7827128933841);", math.inf)

    def test_runtime_one_ulp_pins(self):
        # The array form forces the runtime libm
        # value (a literal call may be constant-
        # folded by cc onto either value): exactly
        # 1 ulp from the interpreter.
        for src, expected in (
                ("a=[0.25 0.25]; b=log1p(a); r=b(2);",
                 0.22314355131420976),
                ("a=[1 1]; b=expm1(a); r=b(2);",
                 1.718281828459045)):
            value, path = run_aot(src, "r")
            self.assertEqual(path, "compiled", src)
            self.assertEqual(bits(value), bits(expected),
                             src)
            interp = float(
                run_source(src).env["r"].ravel()[0])
            self.assertEqual(ulp_diff(value, interp), 1,
                             src)

    def test_domain_fallbacks(self):
        # Below -1 the interpreter's complex
        # answer stands, whole program.
        self.check("r=log1p(-2);",
                   3.141592653589793j, path="interpreter")
        self.check("r=log1p(-1.5);",
                   -0.6931471805599453 + 3.141592653589793j,
                   path="interpreter")
        self.check("r=log1p(-10);",
                   2.1972245773362196 + 3.141592653589793j,
                   path="interpreter")
        self.check("r=log1p(-1/0);",
                   complex(math.inf, 3.141592653589793),
                   path="interpreter")
        # One off-domain array element falls back
        # whole, even reading an on-domain element.
        self.check("a=[0 -2]; b=log1p(a); r=b(1);",
                   0.0j, path="interpreter")
        self.check("a=[-2 0]; b=log1p(a); r=b(2);",
                   0.0j, path="interpreter")
        # A NaN element suppresses promotion in
        # the interpreter, so the off-domain
        # element stays a real NaN there; the
        # whole-program fallback keeps that answer
        # rather than the complex one.
        value, path = run_aot(
            "a=[-2 0/0]; b=log1p(a); r=b(1);", "r")
        self.assertEqual(path, "interpreter")
        self.assertTrue(math.isnan(value))

    def test_scalar_general(self):
        for x in ("0.3", "-0.3", "0.7", "-0.7", "1.5",
                  "3", "100", "1e8", "1e-8", "-1e-8",
                  "-0.999", "-0.99", "0.123456789",
                  "-0.123456789"):
            self.check_ulp(f"r=log1p({x});")
        for x in ("0.3", "-0.3", "0.7", "-0.7", "1.5",
                  "-1.5", "3", "-3", "100", "-100",
                  "1e-8", "-1e-8", "0.123456789",
                  "-0.123456789"):
            self.check_ulp(f"r=expm1({x});")
        self.check("x=0; r=log1p(x);", 0.0)
        self.check("x=0; r=expm1(x);", 0.0)
        self.check("function y=f(x), y=log1p(x);"
                   " end r=f(0);", 0.0)
        self.check("function y=f(x), y=expm1(x);"
                   " end r=f(0);", 0.0)

    def test_array_forms(self):
        self.check("a=[0 -0;1/0 -1]; b=log1p(a);"
                   " r=1/b(1,2);", -math.inf)
        self.check("a=[0 1]; b=log1p(a); r=b(2);",
                   0.6931471805599453)
        self.check("a=[0 -0;-1/0 1/0]; b=expm1(a);"
                   " r=1/b(1,2);", -math.inf)
        self.check("a=[0 0.5]; b=expm1(a); r=b(2);",
                   0.6487212707001282)
        # In place.
        self.check("a=[0 1]; a=log1p(a); r=a(1);", 0.0)
        self.check("a=[-1 0]; a=log1p(a); r=a(1);",
                   -math.inf)
        self.check("a=[0 2]; a=expm1(a); r=a(2);",
                   6.38905609893065)

    def test_fallbacks_and_errors(self):
        self.check("r=log1p(true);", 0.6931471805599453,
                   path="interpreter")
        self.check("r=log1p(false);", 0.0,
                   path="interpreter")
        self.check("r=expm1(true);", 1.7182818284590453,
                   path="interpreter")
        for src in ("r=log1p(1+2i);", "r=expm1(1+2i);"):
            value, path = run_aot(src, "r")
            self.assertEqual(path, "interpreter", src)
        self.check("log1p=[10 20 30]; r=log1p(2);", 20.0)
        self.check("function y=expm1(a), y=a+1; end"
                   " r=expm1(5);", 6.0)
        for src in ("r=log1p(1,2);",
                    "r=expm1();",
                    "r=expm1(1,2);",
                    "[a,b]=log1p(1); r=a;",
                    "r=log1p('a');",
                    "r=expm1('a');"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-log1pexpm1-447-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(log1p(0)), disp(expm1(0)),"
                " disp(log1p(-1)), disp(expm1(-1/0)),"
                " disp(log1p(0/0)), disp(expm1(1/0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            lines = run.stdout.strip().splitlines()
            self.assertEqual(
                lines, ["0", "0", "-Inf", "-1", "NaN",
                        "Inf"])
            # Off-domain standalone: no interpreter
            # to fall back to, so it reports and
            # exits 1 rather than printing NaN.
            build_standalone("disp(log1p(-2))", out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 1)
            self.assertNotIn("NaN", run.stdout)

    # Seeded batches fold y quantized to 2^-20 (the
    # step-435 pattern): a libm-versus-NumPy gap of
    # at most 2 ulp cannot flip the floor except on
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

    def test_seeded_log1p_batch(self):
        # 30,000 cases: x in (-1, 6] in steps of
        # 1/131072 above -1, with 0 forced
        # regularly; the endpoint -1 (-Inf) stays
        # out of the fold and is pinned above.
        src = ("s=987654321; h=0;"
               " for t=1:30000,"
               " s=mod(s*48271,2147483647);"
               " x=-1+(1+mod(s,917504))/131072;"
               " if mod(t,97)==0, x=0; end"
               " y=log1p(x);"
               + self._FOLD +
               " end r=h;")
        self.check_batch(src)

    def test_seeded_expm1_batch(self):
        # 30,000 cases: x in [-8, 8) in steps of
        # 1/131072, with 0 forced regularly.
        src = ("s=123456789; h=0;"
               " for t=1:30000,"
               " s=mod(s*48271,2147483647);"
               " x=mod(s,2097152)/131072-8;"
               " if mod(t,97)==0, x=0; end"
               " y=expm1(x);"
               + self._FOLD +
               " end r=h;")
        self.check_batch(src)

    def test_seeded_tiny_batches(self):
        # 20,000 tiny/subnormal arguments each for
        # log1p / expm1; the answers fold scaled
        # back by the same power of two.
        for fn, seed in (("log1p", 777777773),
                         ("expm1", 333333331)):
            src = (f"s={seed}; h=0;"
                   " for t=1:20000,"
                   " s=mod(s*48271,2147483647);"
                   " x=(1048576+mod(s,1048576))/1048576;"
                   " if mod(s,2)==0, x=-x; end"
                   " e=-1070+mod(t,4)*300;"
                   f" y={fn}(pow2(x,e));"
                   " c=mod(floor(pow2(y,20-e)),"
                   "2147483647);"
                   " h=mod(h*1000003+c,2147483647);"
                   " end r=h;")
            self.check_batch(src)

    def test_seeded_log1p_near_minus_one_batch(self):
        # 20,000 cases with 1 + x within 2^-20
        # above 0, where log1p(x) ~ log(1 + x)
        # down to about -27.7; the fold keeps the
        # 2^-20 quantization.
        src = ("s=999999937; h=0;"
               " for t=1:20000,"
               " s=mod(s*48271,2147483647);"
               " x=-1+pow2((1+mod(s,1048576))"
               "/1048576,-20);"
               " y=log1p(x);"
               + self._FOLD +
               " end r=h;")
        self.check_batch(src)

    def test_seeded_expm1_negative_batch(self):
        # 20,000 cases in [-20, -10), where
        # expm1(x) + 1 = exp(x) is between about
        # 2.1e-9 and 4.6e-5; the fold scales that
        # by 2^30 to keep the quantization fine.
        src = ("s=555555557; h=0;"
               " for t=1:20000,"
               " s=mod(s*48271,2147483647);"
               " x=-20+mod(s,1310720)/131072;"
               " y=expm1(x);"
               " c=mod(floor(pow2(y+1,30)),"
               "2147483647);"
               " h=mod(h*1000003+c,2147483647);"
               " end r=h;")
        self.check_batch(src)

    def check_timing(self, name, src):
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix=f"taraz-aot-{name}-447-") as td:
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
            "log1p",
            "s=0; for k=1:30000,"
            " s=s+log1p(mod(k,179)/90-0.99);"
            " end r=s;")
        self.check_timing(
            "expm1",
            "s=0; for k=1:30000,"
            " s=s+expm1(mod(k,179)/90-0.99);"
            " end r=s;")


if __name__ == "__main__":
    unittest.main()
