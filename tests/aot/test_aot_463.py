#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for erf in the AOT subset (step 463).

erf was not compiled at all before this step
(no entry in _CALL1/_CALL2, no C helper). The
scalar form now compiles as libm erf direct in
_CALL1, as expm1 is, and the elementwise-array
assignment form b = erf(a) compiles with it, as
every _CALL1 form does. The interpreter is
scipy.special.erf, with complex promotion on a
complex operand (erf(1+1i) =
1.3161512816979477 + 0.19045346923783463i,
erf(1i) = 1.6504257587975428i), so a complex
operand never reaches the compiled form; a
logical operand (erf(true) =
0.8427007929497148 there), a logical or complex
array, an empty array, a string, a wrong arity
(0 or 2 inputs) and two requested outputs all
stay with the interpreter and its exact answers
and errors. There is no domain error to stand:
erf is defined for every real x, saturating to
+-1, so no real input falls back and no NaN is
printed in place of an error. Corners are
bit-exact: erf(+-0) = +-0 (the sign kept,
1/erf(-0) = -Inf), erf(+-Inf) = +-1,
erf(+-6) = erf(+-10) = +-1, erf(5.9) =
0.9999999999999999, erf(0.5) =
0.5204998778130465, erf(2) =
0.9953222650189527, erf(+-5e-324) = +-5e-324,
and NaN stays NaN. The saturation boundary
disagrees by one input double: libm first
answers 1 at x = 5.921587195794507 where the
interpreter still answers 0.9999999999999999
(1 ulp apart), and both answer 1 from the
next double up, 5.921587195794508, mirrored
at -x; the double below the boundary,
5.9215871957945065, answers
0.9999999999999999 in both. The general case
is not bit-exact through libm: erf(1) differs
by exactly 1 ulp at run time
(0.8427007929497149 compiled against
0.8427007929497148 interpreted) and
erf(0.9561333333333333) by exactly 3 ulp
(0.8236812132666103 against
0.8236812132666099); a subnormal input can
differ too (erf(2e-323) is 2e-323 compiled
and 2.5e-323 interpreted, 1 ulp). Catalogued
on this machine, libm erf against the SciPy
form: differs on 266,755 of 600,001 dense-grid
points in [-1, 1], on 52,523 of 600,001 in
[-6, 6], on 52,063 of 600,001 in [0, 6] and
on 21,085 of 400,001 in [-10, 10], each by at
most 3 ulp; on 17,504 of 200,000 seeded
(default_rng 46301) uniform [-6, 6] points,
88,778 of 200,000 seeded (46302) uniform
[-1, 1] points and 39,378 of 200,000 seeded
(46303) standard-normal points scaled by 2,
each by at most 3 ulp; on 78,146 of 200,000
seeded (46304) signed log-uniform points with
|x| in [e^-700, e^2] by at most 2 ulp; and on
310 of the 10,001 subnormal multiples
k*5e-324, k = 0..10000, by at most 1 ulp --
the same standing libm-versus-SciPy gap
log1p / expm1 already carry, here never past
3 ulp.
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
class TestAotErf_463(unittest.TestCase):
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

    def check_ulp(self, src, max_ulp=MAX_ULP):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, "compiled", src)
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertLessEqual(ulp_diff(value, interp),
                             max_ulp, src)
        return value

    def test_exact_corners(self):
        self.check("r=erf(0);", 0.0)
        self.check("r=erf(-0);", -0.0)
        self.check("r=1/erf(-0);", -math.inf)
        self.check("r=1/erf(0);", math.inf)
        self.check("r=erf(0.5);", 0.5204998778130465)
        self.check("r=erf(-0.5);", -0.5204998778130465)
        self.check("r=erf(0.1);", 0.1124629160182849)
        # erf(0.25) is constant-folded by cc 1 ulp
        # from both runtime values (which agree);
        # its pin is below.
        self.check("r=erf(1.5);", 0.9661051464753108)
        self.check("r=erf(2);", 0.9953222650189527)
        self.check("r=erf(-2);", -0.9953222650189527)
        self.check("r=erf(3);", 0.9999779095030014)
        self.check("r=erf(3.5);", 0.9999992569016276)
        self.check("r=erf(5);", 0.9999999999984626)
        self.check("r=erf(5.9);", 0.9999999999999999)
        self.check("r=erf(-5.9);", -0.9999999999999999)
        self.check("r=erf(6);", 1.0)
        self.check("r=erf(-6);", -1.0)
        self.check("r=erf(10);", 1.0)
        self.check("r=erf(-10);", -1.0)
        self.check("r=erf(1/0);", 1.0)
        self.check("r=erf(-1/0);", -1.0)
        self.check("r=erf(0/0);")
        self.check("r=erf(5e-324);", 5e-324)
        self.check("r=erf(-5e-324);", -5e-324)
        self.check("r=erf(1e-320);", 1.1284e-320)
        self.check("x=0.5; r=erf(x);", 0.5204998778130465)
        self.check("function y=f(x), y=erf(x); end"
                   " r=f(0.5);", 0.5204998778130465)
        self.check_ulp("r=erf(erf(0.5));")

    def test_runtime_ulp_pins(self):
        # An array element load forces the runtime
        # libm value (a literal call may be constant-
        # folded by cc onto either value).
        for src, expected, ulp in (
                ("a=[1 1]; r=erf(a(2));",
                 0.8427007929497149, 1),
                ("a=[-1 -1]; r=erf(a(2));",
                 -0.8427007929497149, 1),
                ("a=[0.9561333333333333"
                 " 0.9561333333333333]; r=erf(a(2));",
                 0.8236812132666103, 3),
                ("a=[2e-323 2e-323]; r=erf(a(2));",
                 2e-323, 1),
                # cc folds this one even through the
                # array literal, 1 ulp above the
                # runtime libm and SciPy value
                # 0.2763263901682369, which agree.
                ("a=[0.25 0.25]; r=erf(a(2));",
                 0.27632639016823696, 1),
                # The saturation boundary: libm is
                # already 1 where the interpreter is
                # still one ulp below it.
                ("a=[5.921587195794507"
                 " 5.921587195794507]; r=erf(a(2));",
                 1.0, 1),
                ("a=[-5.921587195794507"
                 " -5.921587195794507]; r=erf(a(2));",
                 -1.0, 1)):
            value, path = run_aot(src, "r")
            self.assertEqual(path, "compiled", src)
            self.assertEqual(bits(value), bits(expected),
                             src)
            interp = float(
                run_source(src).env["r"].ravel()[0])
            self.assertEqual(ulp_diff(value, interp), ulp,
                             src)
        # One double either side of the boundary the
        # two paths agree bit for bit.
        self.check("a=[5.9215871957945065"
                   " 5.9215871957945065]; r=erf(a(2));",
                   0.9999999999999999)
        self.check("a=[5.921587195794508"
                   " 5.921587195794508]; r=erf(a(2));",
                   1.0)
        self.check("a=[-5.921587195794508"
                   " -5.921587195794508]; r=erf(a(2));",
                   -1.0)

    def test_scalar_general(self):
        for x in ("1", "-1", "0.25", "0.3", "-0.7", "0.9",
                  "1.23456789", "-2.3456789", "4.5",
                  "0.001", "-0.001", "1e-10", "-1e-10",
                  "1e-100", "2.75", "-3.25"):
            self.check_ulp(f"r=erf({x});")

    def test_array_elementwise(self):
        # b = erf(a) compiles elementwise; exact
        # elements bit for bit, the general element
        # within the catalogued ulp bound.
        self.check("a=[0 0.5; -0.5 2]; b=erf(a);"
                   " r=b(1,2);", 0.5204998778130465)
        self.check("a=[0 0.5; -0.5 2]; b=erf(a);"
                   " r=b(2,1);", -0.5204998778130465)
        self.check("a=[0 0.5; -0.5 2]; b=erf(a);"
                   " r=b(2,2);", 0.9953222650189527)
        self.check("a=[0 1]; b=erf(a); r=b(1);", 0.0)
        self.check_ulp("a=[0 1]; b=erf(a); r=b(2);",
                       max_ulp=1)
        self.check("a=[1/0 -1/0]; b=erf(a); r=b(2);",
                   -1.0)
        self.check("a=[0/0 0]; b=erf(a); r=b(1);")

    def test_fallbacks_and_errors(self):
        # Logical and complex forms stay with the
        # interpreter, complex promotion included.
        self.check("r=erf(true);", 0.8427007929497148,
                   path="interpreter")
        self.check("r=erf(false);", 0.0,
                   path="interpreter")
        self.check("a=[true false]; b=erf(a); r=b(1);",
                   0.8427007929497148, path="interpreter")
        self.check("a=[]; b=erf(a); r=numel(b);", 0.0,
                   path="interpreter")
        value, path = run_aot("r=erf(1+1i);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(
            value,
            complex(1.3161512816979477,
                    0.19045346923783463))
        value, path = run_aot("r=erf(1i);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(value,
                         complex(0.0, 1.6504257587975428))
        self.check("a=[1+1i 2]; b=erf(a); r=b(1);",
                   path="interpreter")
        # Shadowing keeps the interpreter's meaning.
        self.check("erf=[10 20 30]; r=erf(2);", 20.0)
        self.check("function y=erf(x), y=x+1; end"
                   " r=erf(5);", 6.0)
        # String, arity and output-count errors are
        # the interpreter's exact errors in both
        # paths; no NaN is printed for them.
        for src in ("r=erf('a');",
                    "r=erf();",
                    "r=erf(1,2);",
                    "[x,y]=erf(1); r=x;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-erf-463-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(erf(0)), disp(erf(0.5)),"
                " disp(erf(1/0)), disp(erf(-1/0)),"
                " disp(erf(0/0)),"
                " a=[0 1]; b=erf(a); disp(b(2))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            lines = run.stdout.strip().splitlines()
            self.assertEqual(
                lines, ["0", "0.5205", "1", "-1",
                        "NaN", "0.842701"])
            # Outside the standalone subset the build
            # fails; nothing is printed for them.
            for src in ("disp(erf('a'))",
                        "disp(erf(1+1i))",
                        "disp(erf(1,2))"):
                with self.assertRaises(Exception, msg=src):
                    build_standalone(src, out)

    # Seeded batches fold y quantized to 2^-20 (the
    # step-451 pattern): a libm-versus-SciPy gap of
    # at most 3 ulp (~3.3e-16 at y near 1) cannot
    # flip the floor except on a boundary landing
    # within that distance, none in these batches,
    # while any gross error moves the hash.
    _FOLD = (" c=mod(floor(pow2(y,20)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def check_batch(self, src):
        h = self.check(src)
        self.assertTrue(math.isfinite(h), src)
        self.assertGreaterEqual(h, 0.0, src)
        self.assertLess(h, 2147483647.0, src)

    def test_seeded_batch(self):
        # 30,000 cases: x in [0, 4) in steps of
        # 1/1048576, with 0, 1 and 2 forced
        # regularly; y in [0, 1].
        src = ("s=987654321; h=0;"
               " for t=1:30000,"
               " s=mod(s*48271,2147483647);"
               " x=mod(s,4194304)/1048576;"
               " if mod(t,97)==0, x=0; end"
               " if mod(t,89)==0, x=1; end"
               " if mod(t,83)==0, x=2; end"
               " y=erf(x);"
               + self._FOLD +
               " end r=h;")
        self.check_batch(src)

    def test_seeded_negative_batch(self):
        # 20,000 cases: x in (-4, 0], the odd sign
        # path; y + 1 in [0, 1] folds.
        src = ("s=555555557; h=0;"
               " for t=1:20000,"
               " s=mod(s*48271,2147483647);"
               " x=-mod(s,4194304)/1048576;"
               " y=erf(x)+1;"
               + self._FOLD +
               " end r=h;")
        self.check_batch(src)

    def test_seeded_small_batch(self):
        # 20,000 cases: x in [0, 1), where the
        # libm-versus-SciPy gap is densest;
        # y in [0, 0.843].
        src = ("s=123456789; h=0;"
               " for t=1:20000,"
               " s=mod(s*48271,2147483647);"
               " x=mod(s,1048576)/1048576;"
               " y=erf(x);"
               + self._FOLD +
               " end r=h;")
        self.check_batch(src)

    def check_timing(self, name, src):
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix=f"taraz-aot-{name}-463-") as td:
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
            "erf",
            "s=0; for k=1:30000,"
            " s=s+erf(mod(k,179)/50);"
            " end r=s;")


if __name__ == "__main__":
    unittest.main()
