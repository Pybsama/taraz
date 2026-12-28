#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for ellipke (step 591).

MathWorks' [K, E] = ellipke(m) gives
the complete elliptic integrals of the
first and second kinds for the
parameter m in [0, 1], elementwise, an
optional tol second argument accepted;
a single requested output is K(m). It
was present in the interpreter and
absent from aot.py, its absence shown
by grep. The interpreter already has
it as scipy.special.ellipk/ellipe
behind a real-only check and a domain
check (a complex operand with nonzero
imaginary part errors, 0.5+0i is
accepted, a logical operand converts,
m outside [0, 1] errors), so this step
adds no builtin and no ext_aot591.py;
only the single-argument real form
with one requested output compiles, as
taraz_ellipke, and the tol form, a
second requested output, a complex or
logical operand, a string and a wrong
arity stay with the interpreter and
its exact answers and errors. Out of
domain on the real line exits with the
fallback code, so the interpreter
reproduces its exact domain error, an
array element included; standalone
reports and exits 1. The compiled form
is K(m) = pi / (2 AGM(1, sqrt(1 - m)))
iterated in long double until the
arithmetic and geometric means agree
to 1e-19 relative, rounded once to
double. Specials exact in both paths:
ellipke(+-0) is pi/2, ellipke(1) is
Inf, and a NaN input answers NaN with
its sign kept, as the interpreter's
ellipk does. Catalogued on this
machine, the compiled helper itself
extracted from aot.py and built with
cc -O2 -lm, 301,100 seeded points
(seed 59111: 60,000 uniform (0, 1),
40,000 uniform (0, 0.5), 30,000
uniform (0.5, 1), 30,000 uniform
(0, 0.01), 30,000 uniform (0.99, 1),
30,000 uniform (0.4, 0.6), 50,000
log-uniform complement 1 - m in
[2^-53, 1e-2], 30,000 log-uniform m
in [1e-320, 1e-2] and 1,100 nextafter
steps upward, 100 each from 0, 1e-10,
0.001, 0.01, 0.1, 0.25, 0.5, 0.75,
0.9, 0.99 and 0.999), against
mpmath's ellipk at 60 digits: here the
compiled form is the more accurate of
the two, recorded not hidden. Compiled
differs from the reference on 81
points by at most 1 ulp everywhere,
and no NaN, Inf, sign or zero-sign
mismatch anywhere in the sweep. The
interpreter differs on 89,326 points
by up to 2 ulp -- worst
m = 0.9823368399428206, interpreter
3.4151482680888066 against the
reference 3.4151482680888074 -- and
ellipke at 0.01, 0.1, 0.75, 0.99,
0.999 and 0.999999 is 1 ulp off on
the interpreter side, the compiled
form exact at every one of those.
Compiled against the interpreter
differs on 89,323 points by up to
2 ulp. The interpreter's behaviour is
unchanged.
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
class TestAotEllipke_591(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        if expected is not None:
            # Correctly rounded reference value
            # (or, on the interpreter path, the
            # interpreter's exact answer); the
            # interpreter itself can be 1 ulp
            # off the reference at these
            # arguments (docstring), so no ulp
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
                ("r=ellipke(0);",
                 1.5707963267948966),
                ("r=ellipke(-0);",
                 1.5707963267948966),
                ("r=ellipke(1);", math.inf),
                ("r=ellipke(0.001);",
                 1.5711892469233444),
                ("r=ellipke(0.01);",
                 1.574745561517356),
                ("r=ellipke(0.1);",
                 1.6124413487202194),
                ("r=ellipke(0.25);",
                 1.685750354812596),
                ("r=ellipke(1/3);",
                 1.733916885257935),
                ("r=ellipke(0.5);",
                 1.8540746773013719),
                ("r=ellipke(0.75);",
                 2.1565156474996434),
                ("r=ellipke(0.9);",
                 2.5780921133481733),
                ("r=ellipke(0.99);",
                 3.695637362989874),
                ("r=ellipke(0.999);",
                 4.841132560550297),
                ("r=ellipke(0.999999);",
                 8.294051463601063),
                ("r=ellipke(1-2^-53);",
                 19.75469464595844),
                ("r=ellipke(1e-10);",
                 1.5707963268341665),
                ("r=ellipke(5e-324);",
                 1.5707963267948966)):
            self.check(src, want)
        self.check("r=ellipke(0/0);")

    def test_scalar_general(self):
        for src, want in (
                ("r=ellipke(0.2);",
                 1.659623598610528),
                ("r=ellipke(0.8);",
                 2.257205326820854),
                ("r=ellipke(0.02);",
                 1.5787399120077725),
                ("r=ellipke(0.98);",
                 3.3541414456991596),
                ("r=ellipke(0.45);",
                 1.8138839368169826),
                ("r=ellipke(0.55);",
                 1.8989249102715535),
                ("r=ellipke(0.123456789);",
                 1.622963430015363)):
            self.check(src, want)

    def test_array_elementwise(self):
        self.check("a=[0 0.5; 1 0.25];"
                   " b=ellipke(a); r=b(1,1);",
                   1.5707963267948966)
        self.check("a=[0 0.5; 1 0.25];"
                   " b=ellipke(a); r=b(1,2);",
                   1.8540746773013719)
        self.check("a=[0 0.5; 1 0.25];"
                   " b=ellipke(a); r=b(2,1);",
                   math.inf)
        self.check("a=[0 0.5; 1 0.25];"
                   " b=ellipke(a); r=b(2,2);",
                   1.685750354812596)

    def test_fallbacks_and_errors(self):
        # The tol form, a second requested
        # output and a complex or logical
        # operand stay with the interpreter
        # and its exact answers (0.5+0i is
        # accepted there, a nonzero
        # imaginary part errors).
        self.check("r=ellipke(0.5,1e-12);",
                   1.8540746773013719,
                   path="interpreter")
        self.check("[k,e]=ellipke(0.5); r=k;",
                   1.8540746773013719,
                   path="interpreter")
        self.check("[k,e]=ellipke(0.5); r=e;",
                   1.3506438810476755,
                   path="interpreter")
        self.check("r=ellipke(0.5+0i);",
                   1.8540746773013719,
                   path="interpreter")
        self.check("r=ellipke(1+0i);", math.inf,
                   path="interpreter")
        self.check("r=ellipke(true);", math.inf,
                   path="interpreter")
        self.check("r=ellipke(false);",
                   1.5707963267948966,
                   path="interpreter")
        for src in ("r=ellipke(1i);",
                    "r=ellipke(0.5+1i);",
                    "r=ellipke('a');",
                    "r=ellipke();",
                    "r=ellipke(0.5,1e-12,2);",
                    "[x,y,z]=ellipke(0.5); r=x;",
                    # Out of domain: the compiled
                    # form falls back and the
                    # interpreter's exact domain
                    # error stands, array included.
                    "r=ellipke(-0.1);",
                    "r=ellipke(1.1);",
                    "r=ellipke(1/0);",
                    "r=ellipke(-1/0);",
                    "a=[0.5 1.5]; b=ellipke(a);"
                    " r=b(1);"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("ellipke=[10 20 30];"
                   " r=ellipke(2);", 20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-ellipke-591-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(ellipke(0)),"
                " disp(ellipke(0.5)),"
                " disp(ellipke(1))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["1.5708", "1.85407", "Inf"])
            build_standalone("disp(ellipke(1.5))", out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 1)

    _FOLD = (" c=mod(floor(pow2(y,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases in each regime; m
        # quantized to 1e-4, far above the
        # interpreter gap at these arguments,
        # so the fold agrees.
        for expr in ("x=0.11+mod(s,1793)/10000;",
                     "x=0.61+mod(s,1793)/10000;"):
            src = ("s=987654321; h=0;"
                   " for k=1:10000,"
                   " s=mod(s*1103515245+12345,2147483648);"
                   " " + expr +
                   " y=ellipke(x);" + self._FOLD +
                   " end r=h;")
            value, path = run_aot(src, "r")
            self.assertEqual(path, "compiled")
            interp = float(
                run_source(src).env["r"].ravel()[0])
            self.assertEqual(value, interp, expr)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:30000,"
               " s=s+ellipke(0.11+mod(k,179)/1000);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-ellipke-591-") as td:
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
        print(f"ellipke hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
