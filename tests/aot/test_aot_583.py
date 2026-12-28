#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for qfunc (step 583).

MathWorks' qfunc(x) is the Q function,
the tail probability of the standard
normal, elementwise for real x;
qfuncinv is its inverse. The named
candidates gammaln (step 539), gamma
(step 467) and erf (step 463) were
already compiled, so this is the next
single-argument special present in the
interpreter and absent from aot.py, its
absence shown by grep. The interpreter
already has it as scipy.special.ndtr(-x)
behind a real-only check (a complex
operand with nonzero imaginary part
errors, 1+0i is accepted, a logical
operand converts), so this step adds no
builtin and no ext_aot583.py; only the
single-argument real form compiles, as
taraz_qfunc, and a complex or logical
operand, a string, a wrong arity and a
second requested output stay with the
interpreter and its exact answers and
errors. The compiled form is
0.5 * erfcl(x / sqrtl(2)) in long
double, rounded once at the end, with
no fallback case on the real line:
qfunc(+-0) is 0.5, qfunc(Inf) is +0,
qfunc(-Inf) is 1, qfunc(+-5e-324) is
0.5 and NaN stays NaN, all as the
interpreter, while the subnormal tail
the interpreter zeroes (qfunc(38) is 0
there against the true
2.88542835e-316) rounds correctly
here, and past about 38.5 the true
value is under half the smallest
subnormal, so +0 is exact. Catalogued
on this machine, the compiled helper
itself extracted from aot.py and built
with cc -O2 -lm, 301,100 seeded points
(seed 58311: 60,000 uniform [-10, 10],
40,000 uniform [-4, 4], 40,000 uniform
[4, 12], 40,000 uniform [12, 25],
40,000 uniform [25, 40], 30,000
uniform [35, 40], 30,000 uniform
[-12, -4], 20,000 log-uniform
magnitude [1e-320, 1e-6] of both signs
and 1,100 nextafter steps upward, 100
each from -10, -8.3, -1, 0, 1, 2, 5,
10, 20, 37 and 38), against mpmath's
0.5 * erfc(x / sqrt(2)) at 60 digits:
here the compiled form is the more
accurate of the two, recorded not
hidden. Compiled differs from the
reference on 13,268 points by at most
1 ulp everywhere, the 8,569-point
subnormal-result band included (80
differ, at most 1 ulp), and no NaN,
Inf, sign or zero-sign mismatch
anywhere in the sweep. The interpreter
differs on 181,953 points: zero
against a nonzero reference on 7,186
(its subnormal tail is zeroed, 8,532
of the 8,569 subnormal-band points
differing by up to
11,897,710,072,129 ulp), and even
where it answers finite and nonzero it
differs on 174,767 of 280,785 points
by up to 2,067 ulp -- worst
x = 35.89706712748896, interpreter
1.6970872180158071e-282 against the
reference 1.6970872180162022e-282 --
while where the reference exceeds
0.01 it still differs on 15,105 of
119,358 points by up to 10 ulp, and
qfunc(1), qfunc(2), qfunc(3),
qfunc(5), qfunc(10), qfunc(20),
qfunc(30) and qfunc(37) are 1, 4, 6,
12, 38, 224, 376 and 981 ulp off on
the interpreter side, the compiled
form exact at every one of those
(qfunc(37.5) is 1 ulp off compiled,
as it is in the interpreter). Compiled
against the interpreter differs on
181,956 points by up to
11,897,710,072,129 ulp (the zeroed
tail at x = 37.677155125414345). The
interpreter's behaviour is unchanged.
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


def bits(x):
    return struct.pack(">d", float(x)).hex()


def ulp_diff(a, b):
    ia = struct.unpack(">q", struct.pack(">d", float(a)))[0]
    ib = struct.unpack(">q", struct.pack(">d", float(b)))[0]
    ia = ia if ia >= 0 else -2 ** 63 - ia
    ib = ib if ib >= 0 else -2 ** 63 - ib
    return abs(ia - ib)


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotQfunc_583(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        if expected is not None:
            # Correctly rounded reference value
            # (or, on the interpreter path, the
            # interpreter's exact answer); the
            # interpreter itself can be
            # 11,897,710,072,129 ulp off in
            # its zeroed subnormal tail
            # (docstring), so no ulp
            # comparison against it here.
            self.assertEqual(bits(value), bits(expected),
                             src)
            return value
        interp = run_source(src).env["r"].ravel()[0]
        if isinstance(interp, complex) or \
                isinstance(value, complex):
            cv, ci = complex(value), complex(interp)
            for part_v, part_i in ((cv.real, ci.real),
                                   (cv.imag, ci.imag)):
                if math.isnan(part_i):
                    self.assertTrue(math.isnan(part_v),
                                    src)
                else:
                    self.assertEqual(bits(part_v),
                                     bits(part_i), src)
        elif math.isnan(float(interp)):
            self.assertTrue(math.isnan(value), src)
        elif path == "interpreter":
            self.assertEqual(bits(value),
                             bits(float(interp)), src)
        else:
            self.assertLessEqual(
                ulp_diff(value, float(interp)), 64, src)
        return value

    def test_exact_corners(self):
        # Correctly rounded reference values.
        for src, want in (
                ("r=qfunc(0);", 0.5),
                ("r=qfunc(-0);", 0.5),
                ("r=qfunc(0.001);",
                 0.49960105778608893),
                ("r=qfunc(0.1);", 0.460172162722971),
                ("r=qfunc(0.25);",
                 0.4012936743170763),
                ("r=qfunc(0.5);",
                 0.3085375387259869),
                ("r=qfunc(1);", 0.15865525393145705),
                ("r=qfunc(1.5);",
                 0.06680720126885807),
                ("r=qfunc(2);", 0.02275013194817921),
                ("r=qfunc(3);",
                 0.0013498980316300946),
                ("r=qfunc(5);",
                 2.866515718791939e-07),
                ("r=qfunc(7);",
                 1.279812543885835e-12),
                ("r=qfunc(10);",
                 7.619853024160525e-24),
                ("r=qfunc(20);",
                 2.7536241186062337e-89),
                ("r=qfunc(30);",
                 4.906713927148187e-198),
                ("r=qfunc(37);",
                 5.725571222524577e-300),
                # 1 ulp from the reference, as
                # in the interpreter.
                ("r=qfunc(37.5);",
                 4.605353009581954e-308),
                # The subnormal tail the
                # interpreter zeroes.
                ("r=qfunc(38);", 2.88542835e-316),
                ("r=qfunc(38.5);", 0.0),
                ("r=qfunc(39);", 0.0),
                ("r=qfunc(1/0);", 0.0),
                ("r=qfunc(-0.5);",
                 0.6914624612740131),
                ("r=qfunc(-1);", 0.8413447460685429),
                ("r=qfunc(-2);", 0.9772498680518208),
                ("r=qfunc(-5);",
                 0.9999997133484281),
                ("r=qfunc(-8);",
                 0.9999999999999993),
                ("r=qfunc(-8.3);", 1.0),
                ("r=qfunc(-10);", 1.0),
                ("r=qfunc(-1/0);", 1.0),
                ("r=qfunc(5e-324);", 0.5),
                ("r=qfunc(-5e-324);", 0.5)):
            self.check(src, want)
        self.check("r=qfunc(0/0);")

    def test_scalar_general(self):
        for src, want in (
                ("r=qfunc(0.75);",
                 0.2266273523768682),
                ("r=qfunc(-0.75);",
                 0.7733726476231318),
                ("r=qfunc(2.5);",
                 0.006209665325776135),
                ("r=qfunc(-2.5);",
                 0.9937903346742238),
                ("r=qfunc(4);",
                 3.1671241833119924e-05),
                ("r=qfunc(15);",
                 3.670966199312751e-51)):
            self.check(src, want)

    def test_array_elementwise(self):
        self.check("a=[0 1; 2 -1]; b=qfunc(a);"
                   " r=b(1,1);", 0.5)
        self.check("a=[0 1; 2 -1]; b=qfunc(a);"
                   " r=b(1,2);", 0.15865525393145705)
        self.check("a=[0 1; 2 -1]; b=qfunc(a);"
                   " r=b(2,1);", 0.02275013194817921)
        self.check("a=[0 1; 2 -1]; b=qfunc(a);"
                   " r=b(2,2);", 0.8413447460685429)

    def test_fallbacks_and_errors(self):
        # A complex or logical operand stays
        # with the interpreter and its exact
        # answers (1+0i is accepted there,
        # a nonzero imaginary part errors).
        self.check("r=qfunc(1+0i);",
                   0.15865525393145707,
                   path="interpreter")
        self.check("r=qfunc(true);",
                   0.15865525393145707,
                   path="interpreter")
        self.check("r=qfunc(false);", 0.5,
                   path="interpreter")
        for src in ("r=qfunc(1i);",
                    "r=qfunc(1+1i);",
                    "r=qfunc('a');",
                    "r=qfunc();",
                    "r=qfunc(1,2);",
                    "[x,y]=qfunc(1); r=x;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("qfunc=[10 20 30]; r=qfunc(2);",
                   20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-qfunc-583-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(qfunc(0)), disp(qfunc(1)),"
                " disp(qfunc(-1))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["0.5", "0.158655", "0.841345"])

    _FOLD = (" c=mod(floor(pow2(y,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases in each regime; y
        # quantized to 2^-10, far above the
        # interpreter gap at these x, so the
        # fold agrees.
        for expr in ("x=0.11+mod(s,1793)/1000;",
                     "x=-0.11-mod(s,1793)/1000;"):
            src = ("s=987654321; h=0;"
                   " for k=1:10000,"
                   " s=mod(s*1103515245+12345,2147483648);"
                   " " + expr +
                   " y=qfunc(x);" + self._FOLD +
                   " end r=h;")
            value, path = run_aot(src, "r")
            self.assertEqual(path, "compiled")
            interp = float(
                run_source(src).env["r"].ravel()[0])
            self.assertEqual(value, interp, expr)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:30000,"
               " s=s+qfunc(0.11+mod(k,179)/100);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-qfunc-583-") as td:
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
        print(f"qfunc hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
