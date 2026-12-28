#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for log2 in the AOT subset (step 451).

log2 was not in aot.py. The single-output
interpreter form is np.log2 with complex
promotion off the real domain
(mr._elementary_builtin through
mr._log2_builtin), so the compiled form is
libm log2 behind a domain check falling back
to the interpreter's complex answer exactly
as log / log10 do: log2(-1) =
4.532360141827193i, log2(-8) =
2.9999999999999996 + 4.532360141827193i,
log2(-Inf) = Inf + 4.532360141827193i. An
array holding one negative element falls back
whole -- which also keeps the interpreter's
answer where a NaN element suppresses
promotion and the negative element stays a
real NaN. The two-output [F, E] = log2(x)
dissection (x = F .* 2.^E with
0.5 <= abs(F) < 1, F = E = 0 at zero, Inf/NaN
through F with E = 0, real only) is a
different form and stays with the interpreter
whole; a second input is an error in both
paths, as are three requested outputs and a
complex two-output operand. Corners are
bit-exact: log2(+-0) = -Inf, log2(1) = +0,
log2(Inf) = Inf, NaN stays NaN, every exact
power of two from 2^-1074 (the smallest
subnormal, log2(5e-324) = -1074) to 2^1023
answers its exponent exactly, and
log2(realmax) = 1024. The general case is not
bit-exact, and cannot be through libm:
log2(26) and log2(0.3) each differ by exactly
1 ulp at run time (a literal call may be
constant-folded by cc onto either value; the
array form pins the runtime libm value).
Catalogued on this machine, libm against
NumPy: log2 differs on 133,131 of the
600,001-point [1, 2] grid, on 88,552 of the
600,001-point [0, 1] grid, on 31,641 of the
400,001-point [0, 10] grid and on 134,761 of
the 600,001-point [0.5, 2] grid, each by at
most 2 ulp; on 29,722 of 200,000 seeded
(default_rng 45101) uniform (0, 1] points and
15,823 of 200,000 seeded (45102) uniform
(0, 10] points, each by at most 2 ulp; on
340 of 200,000 seeded (45103) log-spread
points in [1e-16, 1e308] and 239 of 200,000
seeded (45104) points spread over the full
exponent range [-1074, 1024), each by at
most 2 ulp; on 13,388 of 50,000 seeded
(45105) points within 1e-8 of 1 by at most
1 ulp; on 5 of 50,000 seeded (45106) tiny
points below 2.3e-308 and 7 of 50,000 seeded
(45107) subnormal points, each by at most
1 ulp; on 981 of the integers 1..100,000 by
at most 1 ulp; and on none of the 2,098 exact
powers of two -- the same standing
libm-versus-NumPy gap log1p / expm1 already
carry. Scalar and elementwise-array
single-output forms compile (the _CALL1
route); a logical or complex operand stays
with the interpreter, and wrong arity / a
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
class TestAotLog2_451(unittest.TestCase):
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
        self.check("r=log2(0);", -math.inf)
        self.check("r=log2(-0);", -math.inf)
        self.check("r=log2(1);", 0.0)
        self.check("r=1/log2(1);", math.inf)
        self.check("r=log2(2);", 1.0)
        self.check("r=log2(0.5);", -1.0)
        self.check("r=log2(8);", 3.0)
        self.check("r=log2(1024);", 10.0)
        self.check("r=log2(1/1024);", -10.0)
        self.check("r=log2(0.25);", -2.0)
        self.check("r=log2(3);", 1.584962500721156)
        self.check("r=log2(10);", 3.321928094887362)
        self.check("r=log2(0.1);", -3.321928094887362)
        self.check("r=log2(1.5);", 0.5849625007211562)
        self.check("r=log2(1/0);", math.inf)
        self.check("r=log2(0/0);")
        # Subnormals and the exponent extremes:
        # exact powers of two answer exactly.
        self.check("r=log2(5e-324);", -1074.0)
        self.check("r=log2(2*5e-324);", -1073.0)
        self.check("r=log2(1e-320);",
                   -1063.0170064253057)
        self.check("r=log2(2.2250738585072014e-308);",
                   -1022.0)
        self.check("r=log2(1.7976931348623157e308);",
                   1024.0)
        # One double either side of 1.
        self.check("r=log2(0.9999999999999999);",
                   -1.6017132519074588e-16)
        self.check("r=log2(1.0000000000000002);",
                   3.203426503814917e-16)

    def test_runtime_one_ulp_pins(self):
        # The array form forces the runtime libm
        # value (a literal call may be constant-
        # folded by cc onto either value): exactly
        # 1 ulp from the interpreter.
        for src, expected in (
                ("a=[26 26]; b=log2(a); r=b(2);",
                 4.700439718141092),
                ("a=[0.3 0.3]; b=log2(a); r=b(2);",
                 -1.7369655941662063)):
            value, path = run_aot(src, "r")
            self.assertEqual(path, "compiled", src)
            self.assertEqual(bits(value), bits(expected),
                             src)
            interp = float(
                run_source(src).env["r"].ravel()[0])
            self.assertEqual(ulp_diff(value, interp), 1,
                             src)

    def test_domain_fallbacks(self):
        # Below zero the interpreter's complex
        # answer stands, whole program.
        self.check("r=log2(-1);",
                   4.532360141827193j, path="interpreter")
        self.check("r=log2(-8);",
                   2.9999999999999996 + 4.532360141827193j,
                   path="interpreter")
        self.check("r=log2(-0.5);",
                   -1.0 + 4.532360141827193j,
                   path="interpreter")
        self.check("r=log2(-1/0);",
                   complex(math.inf, 4.532360141827193),
                   path="interpreter")
        # One negative array element falls back
        # whole, even reading a positive element.
        self.check("a=[1 -2]; b=log2(a); r=b(1);",
                   0.0j, path="interpreter")
        self.check("a=[-2 1]; b=log2(a); r=b(2);",
                   0.0j, path="interpreter")
        # A NaN element suppresses promotion in
        # the interpreter, so the negative element
        # stays a real NaN there; the whole-program
        # fallback keeps that answer rather than
        # the complex one.
        value, path = run_aot(
            "a=[-2 0/0]; b=log2(a); r=b(1);", "r")
        self.assertEqual(path, "interpreter")
        self.assertTrue(math.isnan(value))

    def test_two_output_fallback(self):
        # [F, E] = log2(x) dissects x = F .* 2.^E;
        # it is not the compiled single-output
        # form and stays with the interpreter.
        self.check("[f,e]=log2(12); r=f;", 0.75,
                   path="interpreter")
        self.check("[f,e]=log2(12); r=e;", 4.0,
                   path="interpreter")
        self.check("[f,e]=log2(-12); r=f;", -0.75,
                   path="interpreter")
        self.check("[f,e]=log2(-12); r=e;", 4.0,
                   path="interpreter")
        self.check("[f,e]=log2(0); r=f+e;", 0.0,
                   path="interpreter")
        self.check("[f,e]=log2(1/0); r=f;", math.inf,
                   path="interpreter")
        self.check("[f,e]=log2(1/0); r=e;", 0.0,
                   path="interpreter")
        self.check("[f,e]=log2(0/0); r=e;", 0.0,
                   path="interpreter")
        self.check("[f,e]=log2(5e-324); r=f;", 0.5,
                   path="interpreter")
        self.check("[f,e]=log2(5e-324); r=e;", -1073.0,
                   path="interpreter")
        self.check("[f,e]=log2([12 0;-8 1]); r=f(2,1);",
                   -0.5, path="interpreter")

    def test_scalar_general(self):
        for x in ("0.3", "0.7", "1.5", "3", "26", "100",
                  "1e8", "1e-8", "0.999", "0.123456789",
                  "123456789", "6.02214076e23",
                  "1e-300", "1e300"):
            self.check_ulp(f"r=log2({x});")
        self.check("x=8; r=log2(x);", 3.0)
        self.check("x=0; r=log2(x);", -math.inf)
        self.check("function y=f(x), y=log2(x);"
                   " end r=f(8);", 3.0)

    def test_array_forms(self):
        self.check("a=[0 1;1/0 8]; b=log2(a);"
                   " r=b(2,2);", 3.0)
        self.check("a=[0 1;1/0 8]; b=log2(a);"
                   " r=b(1,1);", -math.inf)
        self.check("a=[1 2 4 8]; b=log2(a); r=b(3);",
                   2.0)
        # In place.
        self.check("a=[1 8]; a=log2(a); r=a(1);", 0.0)
        self.check("a=[0 8]; a=log2(a); r=a(1);",
                   -math.inf)
        self.check("a=[0.5 2]; a=log2(a); r=a(2);", 1.0)

    def test_fallbacks_and_errors(self):
        self.check("r=log2(true);", 0.0,
                   path="interpreter")
        self.check("r=log2(false);", -math.inf,
                   path="interpreter")
        value, path = run_aot("r=log2(1+2i);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(
            complex(value),
            1.1609640474436813 + 1.5972779646881086j)
        self.check("log2=[10 20 30]; r=log2(2);", 20.0)
        self.check("function y=log2(a), y=a+1; end"
                   " r=log2(5);", 6.0)
        for src in ("r=log2(8,2);",
                    "r=log2();",
                    "r=log2('a');",
                    "[f,e,g]=log2(12); r=f;",
                    "[f,e]=log2(1+2i); r=f;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-log2-451-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(log2(8)), disp(log2(0)),"
                " disp(log2(1)), disp(log2(1/0)),"
                " disp(log2(0/0)), disp(log2(0.5))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            lines = run.stdout.strip().splitlines()
            self.assertEqual(
                lines, ["3", "-Inf", "0", "Inf", "NaN",
                        "-1"])
            # Off-domain standalone: no interpreter
            # to fall back to, so it reports and
            # exits 1 rather than printing NaN.
            build_standalone("disp(log2(-8))", out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 1)
            self.assertNotIn("NaN", run.stdout)
            # The two-output form is outside the
            # standalone subset and fails the build.
            with self.assertRaises(Exception):
                build_standalone("[f,e]=log2(12); disp(f)",
                                 out)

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

    def test_seeded_batch(self):
        # 30,000 cases: x in (0, 8] in steps of
        # 1/131072, with 1 and 8 forced regularly;
        # the endpoint 0 (-Inf) stays out of the
        # fold and is pinned above.
        src = ("s=987654321; h=0;"
               " for t=1:30000,"
               " s=mod(s*48271,2147483647);"
               " x=(1+mod(s,1048576))/131072;"
               " if mod(t,97)==0, x=1; end"
               " if mod(t,89)==0, x=8; end"
               " y=log2(x);"
               + self._FOLD +
               " end r=h;")
        self.check_batch(src)

    def test_seeded_exponent_batch(self):
        # 20,000 cases over the full exponent
        # range: mantissa in [1, 2), exponent
        # cycling -1070 (subnormal) to 995 in
        # steps of 295; the fold quantizes
        # y - e, the mantissa's own log2 in [0, 1).
        src = ("s=123456789; h=0;"
               " for t=1:20000,"
               " s=mod(s*48271,2147483647);"
               " x=(1048576+mod(s,1048576))/1048576;"
               " e=-1070+mod(t,8)*295;"
               " y=log2(pow2(x,e))-e;"
               + self._FOLD +
               " end r=h;")
        self.check_batch(src)

    def test_seeded_near_one_batch(self):
        # 20,000 cases within 1/1024 of 1 on both
        # sides, where log2(x) crosses zero and
        # the ulp gap is at its densest relative
        # to the answer.
        src = ("s=555555557; h=0;"
               " for t=1:20000,"
               " s=mod(s*48271,2147483647);"
               " x=1+(mod(s,2097152)-1048576)"
               "/1073741824;"
               " y=log2(x);"
               + self._FOLD +
               " end r=h;")
        self.check_batch(src)

    def check_timing(self, name, src):
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix=f"taraz-aot-{name}-451-") as td:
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
            "log2",
            "s=0; for k=1:30000,"
            " s=s+log2(mod(k,179)/90+0.01);"
            " end r=s;")


if __name__ == "__main__":
    unittest.main()
