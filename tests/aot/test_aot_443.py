#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for asinh / acosh / atanh in the AOT subset
(step 443).

None of the three was in aot.py. The interpreter is
np.arcsinh / np.arccosh / np.arctanh with complex
promotion off the real domain (mr._el39_apply), so
the compiled forms split by domain: asinh, whose
domain is the whole real line, is libm asinh direct
as tanh (step 439) already is, with no fallback
case; acosh (x < 1 promotes: acosh(0) =
1.5707963267948966i, acosh(-2) =
1.3169578969248166 + 3.141592653589793i,
acosh(-Inf) = Inf + 3.141592653589793i) and atanh
(|x| > 1 promotes: atanh(2) = 0.5493061443340549 +
1.5707963267948966i, atanh(+-Inf) = +-0 +
1.5707963267948966i) go through domain-checked
helpers falling back to the interpreter's complex
answer exactly as asin / acos do, an array holding
one off-domain element falling back whole. Corners
are bit-exact: asinh(+-0) = +-0, atanh(+-0) = +-0,
acosh(1) = +0, atanh(+-1) = +-Inf, asinh(+-Inf) =
+-Inf, acosh(Inf) = Inf, subnormal inputs pass
through asinh / atanh unchanged, NaN stays NaN in
all three. The general case is not bit-exact, and
cannot be through libm: acosh(2) and atanh(0.5)
each differ by exactly 1 ulp at run time (a
literal call may be constant-folded by cc onto the
interpreter's value; the array form pins the
runtime libm value). Catalogued on this machine,
libm against NumPy: asinh differs on 142,995 of
the 600,001-point [-1, 1] grid and 52,505 of the
400,001-point [-10, 10] grid, each by at most
2 ulp, on 47,746 of 200,000 seeded uniform
[-1, 1] points by at most 2 ulp, on 19,953 of
200,000 seeded log-spread points by at most 1 ulp
and on none of 50,000 seeded tiny points; acosh
differs on 133,367 of the 600,001-point [1, 2]
grid and 50,533 of the 400,001-point [1, 10] grid,
each by at most 2 ulp, on 44,558 of 200,000 seeded
uniform [1, 2] points and 36,952 of 200,000 seeded
log-spread points in [1, 1e308], each by at most
2 ulp, and on 23 of 50,000 seeded points within
1e-8 of 1 by at most 1 ulp; atanh differs on
109,948 of the 600,001-point [-1, 1] grid and
73,700 of the 400,001-point [-0.99, 0.99] grid,
each by at most 2 ulp, on 36,592 of 200,000 seeded
uniform [-1, 1] points by at most 2 ulp, on 947
of 50,000 seeded near-endpoint points by at most
1 ulp and on none of 50,000 seeded tiny points --
the same standing libm-versus-NumPy gap
sinh / cosh / tanh already carry. Scalar and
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
class TestAotInvHyp_443(unittest.TestCase):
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

    def test_asinh_exact_corners(self):
        self.check("r=asinh(0);", 0.0)
        self.check("r=asinh(-0);", -0.0)
        self.check("r=1/asinh(-0);", -math.inf)
        self.check("r=asinh(1);", 0.881373587019543)
        self.check("r=asinh(-1);", -0.881373587019543)
        self.check("r=asinh(0.5);", 0.48121182505960347)
        self.check("r=asinh(2);", 1.4436354751788103)
        self.check("r=asinh(10);", 2.99822295029797)
        self.check("r=asinh(1/0);", math.inf)
        self.check("r=asinh(-1/0);", -math.inf)
        self.check("r=asinh(5e-324);", 5e-324)
        self.check("r=asinh(-5e-324);", -5e-324)
        self.check("r=asinh(0/0);")
        self.check("r=asinh(1e308);", 709.889355822726)
        self.check("r=asinh(-1e308);", -709.889355822726)

    def test_acosh_exact_corners(self):
        self.check("r=acosh(1);", 0.0)
        self.check("r=1/acosh(1);", math.inf)
        self.check("r=acosh(1.5);", 0.9624236501192069)
        self.check("r=acosh(3);", 1.762747174039086)
        self.check("r=acosh(10);", 2.993222846126381)
        self.check("r=acosh(1/0);", math.inf)
        self.check("r=acosh(0/0);")
        self.check("r=acosh(1e308);", 709.889355822726)
        # First double above 1, through the array
        # form: a literal call is constant-folded
        # by cc to 2.1073424255447014e-08, 1 ulp
        # below both runtime libm and the
        # interpreter, which agree exactly here.
        self.check("a=[1.0000000000000002"
                   " 1.0000000000000002];"
                   " b=acosh(a); r=b(2);",
                   2.1073424255447017e-08)

    def test_atanh_exact_corners(self):
        self.check("r=atanh(0);", 0.0)
        self.check("r=atanh(-0);", -0.0)
        self.check("r=1/atanh(-0);", -math.inf)
        self.check("r=atanh(0.25);", 0.25541281188299536)
        self.check("r=atanh(-0.25);", -0.25541281188299536)
        self.check("r=atanh(0.75);", 0.9729550745276566)
        self.check("r=atanh(0.99);", 2.6466524123622457)
        self.check("r=atanh(1);", math.inf)
        self.check("r=atanh(-1);", -math.inf)
        self.check("r=atanh(5e-324);", 5e-324)
        self.check("r=atanh(-5e-324);", -5e-324)
        self.check("r=atanh(0/0);")
        # Largest double below 1.
        self.check("r=atanh(0.9999999999999999);",
                   18.714973875118524)

    def test_runtime_one_ulp_pins(self):
        # The array form forces the runtime libm
        # value (a literal call may be constant-
        # folded by cc onto the interpreter value):
        # exactly 1 ulp from the interpreter.
        for src, expected in (
                ("a=[2 2]; b=acosh(a); r=b(2);",
                 1.3169578969248166),
                ("a=[0.5 0.5]; b=atanh(a); r=b(2);",
                 0.5493061443340548),
                ("a=[1.5 1.5]; b=asinh(a); r=b(2);",
                 1.1947632172871094)):
            value, path = run_aot(src, "r")
            self.assertEqual(path, "compiled", src)
            self.assertEqual(bits(value), bits(expected),
                             src)
            interp = float(
                run_source(src).env["r"].ravel()[0])
            self.assertEqual(ulp_diff(value, interp), 1,
                             src)

    def test_domain_fallbacks(self):
        # Off the real domain the interpreter's
        # complex answer stands, whole program.
        self.check("r=acosh(0);",
                   1.5707963267948966j, path="interpreter")
        self.check("r=acosh(-0);",
                   1.5707963267948966j, path="interpreter")
        self.check("r=acosh(0.5);",
                   1.0471975511965976j, path="interpreter")
        self.check("r=acosh(-1);",
                   3.141592653589793j, path="interpreter")
        self.check("r=acosh(-2);",
                   1.3169578969248166 + 3.141592653589793j,
                   path="interpreter")
        self.check("r=acosh(-1/0);",
                   complex(math.inf, 3.141592653589793),
                   path="interpreter")
        self.check("r=atanh(2);",
                   0.5493061443340549 + 1.5707963267948966j,
                   path="interpreter")
        self.check("r=atanh(-2);",
                   -0.5493061443340549 + 1.5707963267948966j,
                   path="interpreter")
        self.check("r=atanh(1/0);",
                   1.5707963267948966j, path="interpreter")
        value, path = run_aot("r=atanh(-1/0);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(complex(value),
                         complex(-0.0, 1.5707963267948966))
        self.assertEqual(
            math.copysign(1.0, complex(value).real), -1.0)
        # One off-domain array element falls back
        # whole, even reading an on-domain element.
        self.check("a=[1 0.5]; b=acosh(a); r=b(2);",
                   1.0471975511965976j, path="interpreter")
        self.check("a=[0.5 2]; b=atanh(a); r=b(2);",
                   0.5493061443340549 + 1.5707963267948966j,
                   path="interpreter")

    def test_scalar_general(self):
        for x in ("0.3", "-0.3", "0.7", "-0.7", "1.5",
                  "-1.5", "3", "-3", "100", "-100",
                  "1e8", "-1e8", "1e-8", "-1e-8",
                  "0.123456789", "-0.123456789"):
            self.check_ulp(f"r=asinh({x});")
        for x in ("1.001", "1.1", "1.5", "2", "5", "100",
                  "1e8", "1.00000001", "123.456"):
            self.check_ulp(f"r=acosh({x});")
        for x in ("0.1", "-0.1", "0.5", "-0.5", "0.9",
                  "-0.9", "0.999", "-0.999", "1e-8",
                  "-1e-8", "0.123456789"):
            self.check_ulp(f"r=atanh({x});")
        self.check("x=0; r=asinh(x);", 0.0)
        self.check("x=1; r=acosh(x);", 0.0)
        self.check("function y=f(x), y=atanh(x);"
                   " end r=f(0);", 0.0)

    def test_array_forms(self):
        self.check("a=[0 -0;1/0 -1/0]; b=asinh(a);"
                   " r=1/b(1,2);", -math.inf)
        self.check("a=[0 1]; b=asinh(a); r=b(2);",
                   0.881373587019543)
        self.check("a=[1 1.5]; b=acosh(a); r=b(1);", 0.0)
        self.check("a=[1 1.5]; b=acosh(a); r=b(2);",
                   0.9624236501192069)
        self.check("a=[0 -0;1 -1]; b=atanh(a);"
                   " r=1/b(1,2);", -math.inf)
        self.check("a=[0 0.25]; b=atanh(a); r=b(2);",
                   0.25541281188299536)
        # In place.
        self.check("a=[0 1]; a=asinh(a); r=a(1);", 0.0)
        self.check("a=[1 2]; a=acosh(a); r=a(1);", 0.0)

    def test_fallbacks_and_errors(self):
        self.check("r=asinh(true);", 0.881373587019543,
                   path="interpreter")
        self.check("r=acosh(true);", 0.0,
                   path="interpreter")
        self.check("r=atanh(true);", math.inf,
                   path="interpreter")
        for src in ("r=asinh(1+2i);", "r=acosh(1+2i);",
                    "r=atanh(1+2i);"):
            value, path = run_aot(src, "r")
            self.assertEqual(path, "interpreter", src)
        self.check("asinh=[10 20 30]; r=asinh(2);", 20.0)
        self.check("function y=acosh(a), y=a+1; end"
                   " r=acosh(5);", 6.0)
        for src in ("r=asinh(1,2);",
                    "r=acosh();",
                    "r=atanh(1,2);",
                    "[a,b]=asinh(1); r=a;",
                    "r=atanh('a');",
                    "r=acosh('a');"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-invhyp-443-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(asinh(0)), disp(acosh(1)),"
                " disp(atanh(1)), disp(atanh(-1)),"
                " disp(asinh(0/0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            lines = run.stdout.strip().splitlines()
            self.assertEqual(
                lines, ["0", "0", "Inf", "-Inf", "NaN"])
            # Off-domain standalone: no interpreter
            # to fall back to, so it reports and
            # exits 1 rather than printing NaN.
            build_standalone("disp(acosh(0))", out)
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

    def test_seeded_asinh_batch(self):
        # 30,000 cases: x in [-8, 8) in steps of
        # 1/131072, with 0 / +-1 forced regularly.
        src = ("s=987654321; h=0;"
               " for t=1:30000,"
               " s=mod(s*48271,2147483647);"
               " x=mod(s,2097152)/131072-8;"
               " if mod(t,97)==0,"
               " x=mod(s,3)-1; end"
               " y=asinh(x);"
               + self._FOLD +
               " end r=h;")
        self.check_batch(src)

    def test_seeded_acosh_batch(self):
        # 30,000 cases: x in [1, 8) in steps of
        # 1/131072, with x = 1 forced regularly.
        src = ("s=123456789; h=0;"
               " for t=1:30000,"
               " s=mod(s*48271,2147483647);"
               " x=1+mod(s,917504)/131072;"
               " if mod(t,97)==0, x=1; end"
               " y=acosh(x);"
               + self._FOLD +
               " end r=h;")
        self.check_batch(src)

    def test_seeded_atanh_batch(self):
        # 30,000 cases: x in [-0.9999995, 0.9999985]
        # in steps of 1/1000000, with 0 forced
        # regularly; the endpoints +-1 (Inf) stay
        # out of the fold and are pinned above.
        src = ("s=555555557; h=0;"
               " for t=1:30000,"
               " s=mod(s*48271,2147483647);"
               " x=mod(s,1999999)/1000000-0.9999995;"
               " if mod(t,97)==0, x=0; end"
               " y=atanh(x);"
               + self._FOLD +
               " end r=h;")
        self.check_batch(src)

    def test_seeded_tiny_batches(self):
        # 20,000 tiny/subnormal arguments each for
        # asinh / atanh; the answers fold scaled
        # back by the same power of two.
        for fn, seed in (("asinh", 777777773),
                         ("atanh", 333333331)):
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

    def test_seeded_acosh_near_one_batch(self):
        # 20,000 cases within 2^-20 above 1, where
        # acosh(x) ~ sqrt(2(x-1)); the fold scales
        # y by 2^30 to keep the quantization fine.
        src = ("s=999999937; h=0;"
               " for t=1:20000,"
               " s=mod(s*48271,2147483647);"
               " x=1+pow2(mod(s,1048576)/1048576,-20);"
               " y=acosh(x);"
               " c=mod(floor(pow2(y,30)),2147483647);"
               " h=mod(h*1000003+c,2147483647);"
               " end r=h;")
        self.check_batch(src)

    def check_timing(self, name, src):
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix=f"taraz-aot-{name}-443-") as td:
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
            "asinh",
            "s=0; for k=1:30000,"
            " s=s+asinh(mod(k,179)/90-0.99);"
            " end r=s;")
        self.check_timing(
            "acosh",
            "s=0; for k=1:30000,"
            " s=s+acosh(1+mod(k,179)/90);"
            " end r=s;")
        self.check_timing(
            "atanh",
            "s=0; for k=1:30000,"
            " s=s+atanh(mod(k,179)/200-0.445);"
            " end r=s;")


if __name__ == "__main__":
    unittest.main()
