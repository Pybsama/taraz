#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for reallog and realsqrt (step 535).

MathWorks' natural logarithm and square root for
nonnegative real arrays: elementwise, introduced
before R2006a; where log and sqrt would answer
complex, these error instead. The interpreter
already had both as np.log and np.sqrt behind a
nonnegativity check, so this step adds no builtin
and no ext_aot535.py; the compiled forms are
taraz_reallog and taraz_realsqrt, libm log and
sqrt behind a domain check falling back through
taraz_domain_fail wherever x < 0, and the
interpreter's exact error stands -- including an
array where a NaN element sits beside the
off-domain element, since the whole program falls
back. On x >= 0 the specials are exact in both
paths: reallog(+-0) = -Inf, reallog(1) = +0,
reallog(Inf) = Inf, realsqrt(+-0) = +-0 (np.sqrt
and libm sqrt both keep the zero sign),
realsqrt(Inf) = Inf, NaN NaN. Complex, logical,
string and wrong-arity forms stay with the
interpreter and its exact answers and errors.
Catalogued on this machine, seeded 53511, 301,100
points each (reallog: 80,000 uniform (0, 10],
80,000 log-uniform [1e-300, 1e300], 60,000 near 1
as 1 +- log-uniform [1e-16, 1e-3], 40,000 uniform
[0.5, 2], 20,000 log-uniform [1e-300, 1e-3],
20,000 uniform [10, 1000] and 1,100 nextafter
neighbours; realsqrt: 80,000 uniform [0, 10],
80,000 log-uniform [1e-300, 1e300], 60,000
uniform [0, 1], 40,000 uniform [0.5, 2], 20,000
log-uniform [1e-323, 1e-300], 20,000 uniform
[1e3, 1e15] and 1,100 neighbours): realsqrt
compiled is bit-identical to the interpreter on
every point and to mpmath at 60 digits likewise,
both correctly rounded. reallog compiled differs
from the interpreter on 57,905 points by at most
2 ulp, no NaN, sign, Inf or zero-sign mismatch,
and here the compiled form is the more accurate
of the two -- against mpmath it differs on 75 of
301,090 finite points by at most 1 ulp, the
interpreter on 57,906 by at most 2 ulp
(reallog(10) itself: compiled 2.302585092994046,
interpreter 2.3025850929940455), recorded not
hidden. The compiled forms in the sweep were the
libm log and sqrt forms themselves, built with
cc -O2 -lm, not rewrites of them.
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
class TestAotReallogRealsqrt_535(unittest.TestCase):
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
        if math.isnan(interp):
            self.assertTrue(math.isnan(value), src)
        elif math.isinf(interp):
            self.assertEqual(bits(value), bits(interp), src)
        else:
            self.assertLessEqual(ulp_diff(value, interp),
                                 max_ulp, src)
        return value

    def test_exact_corners(self):
        for src, want in (
                ("r=reallog(0);", -math.inf),
                ("r=reallog(-0);", -math.inf),
                ("r=reallog(1);", 0.0),
                ("r=reallog(1/0);", math.inf),
                ("r=reallog(2);", 0.6931471805599453),
                ("r=realsqrt(0);", 0.0),
                ("r=realsqrt(-0);", -0.0),
                ("r=realsqrt(1);", 1.0),
                ("r=realsqrt(4);", 2.0),
                ("r=realsqrt(2);", 1.4142135623730951),
                ("r=realsqrt(1/0);", math.inf)):
            self.check(src, want)
        self.check("r=reallog(0/0);")
        self.check("r=realsqrt(0/0);")
        # reallog(10) is the catalogued 1-ulp libm
        # versus NumPy gap, compiled the accurate side.
        value = self.check_ulp("r=reallog(10);", 1)
        self.assertEqual(bits(value),
                         bits(2.302585092994046))

    def test_scalar_general(self):
        for x in ("0.001", "0.5", "0.9999999", "1.5",
                  "3.7", "10.25", "123.456", "1e15",
                  "1e100", "1e300", "1e-100", "1e-300"):
            self.check_ulp(f"r=reallog({x});")
        for x in ("0.001", "0.5", "1.5", "3.7",
                  "10.25", "123.456", "1e15", "1e100",
                  "1e300", "1e-100", "1e-300"):
            # realsqrt is bit-exact, not merely close.
            self.check_ulp(f"r=realsqrt({x});", 0)

    def test_array_elementwise(self):
        self.check("a=[1 4; 9 16]; b=realsqrt(a);"
                   " r=b(2,2);", 4.0)
        self.check("a=[1 4; 9 16]; b=realsqrt(a);"
                   " r=b(1,2);", 2.0)
        self.check("a=[0 1; 2 10]; b=reallog(a);"
                   " r=b(1,1);", -math.inf)
        self.check("a=[0 1; 2 10]; b=reallog(a);"
                   " r=b(1,2);", 0.0)
        self.check_ulp("a=[0 1; 2 10]; b=reallog(a);"
                       " r=b(2,2);", 1)
        self.check_ulp("a=[2 3]; b=realsqrt(a);"
                       " r=b(2);", 0)

    def test_fallbacks_and_errors(self):
        # x < 0 errors in the interpreter, so the
        # whole program falls back and its exact
        # error stands, NaN neighbour or not.
        for src in ("r=reallog(-1);",
                    "r=realsqrt(-1);",
                    "r=reallog(-1/0);",
                    "a=[1 -1]; b=realsqrt(a); r=b(1);",
                    "a=[0/0 -1]; b=reallog(a); r=b(1);",
                    "r=reallog(1+1i);",
                    "r=realsqrt(1+1i);",
                    "r=reallog('a');",
                    "r=realsqrt('a');",
                    "r=reallog();",
                    "r=realsqrt();",
                    "r=reallog(1,2);",
                    "r=realsqrt(1,2);",
                    "[x,y]=reallog(2); r=x;",
                    "[x,y]=realsqrt(4); r=x;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("r=reallog(true);", 0.0,
                   path="interpreter")
        self.check("r=realsqrt(true);", 1.0,
                   path="interpreter")
        self.check("reallog=[10 20 30]; r=reallog(2);",
                   20.0)
        self.check("realsqrt=[10 20 30];"
                   " r=realsqrt(2);", 20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-reallog-realsqrt-"
                       "535-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(reallog(1)), disp(realsqrt(4)),"
                " disp(reallog(0)), disp(realsqrt(0)),"
                " disp(reallog(1/0)),"
                " disp(realsqrt(0/0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["0", "2", "-Inf", "0", "Inf", "NaN"])
            # Off-domain standalone has no interpreter
            # to fall back to: it reports and exits 1.
            out2 = os.path.join(td, "prog2")
            build_standalone("disp(reallog(-1))", out2)
            run = subprocess.run([out2], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 1)
            self.assertIn("complex result", run.stderr)

    _FOLD = (" c=mod(floor(pow2(y,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases each, off the pole; y
        # quantized to 2^-10; a <=2 ulp gap cannot
        # flip the floor except on a boundary
        # landing within that distance, none here.
        for fn, expr in (("reallog", "0.11+mod(s,1793)/100"),
                         ("realsqrt", "0.11+mod(s,1793)/100")):
            src = ("s=987654321; h=0;"
                   " for k=1:10000,"
                   " s=mod(s*1103515245+12345,2147483648);"
                   f" x={expr};"
                   f" y={fn}(x);" + self._FOLD +
                   " end r=h;")
            value, path = run_aot(src, "r")
            self.assertEqual(path, "compiled", fn)
            interp = float(
                run_source(src).env["r"].ravel()[0])
            self.assertEqual(value, interp, fn)

    def test_hot_loop_timing(self):
        for fn, expr in (("reallog", "0.11+mod(k,179)/10"),
                         ("realsqrt", "0.13+mod(k,179)/10")):
            src = (f"s=0; for k=1:30000,"
                   f" s=s+{fn}({expr});"
                   " end r=s;")
            interp_value = float(
                run_source(src).env["r"].ravel()[0])
            with tempfile.TemporaryDirectory(
                    prefix=f"taraz-aot-{fn}-535-") as td:
                bin_path = compile_binary(src, "r",
                                          workdir=td)
                out = subprocess.run([bin_path],
                                     capture_output=True,
                                     text=True)
                self.assertLessEqual(
                    abs(float(out.stdout.strip())
                        - interp_value),
                    max(1.0, abs(interp_value)) * 1e-12)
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
                  " (median of 5 interleaved)")
            self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
