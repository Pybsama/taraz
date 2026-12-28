#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for cosint (step 575).

MathWorks' cosine integral cosint(x) is
Ci(x) = gamma + ln x + integral_0^x
(cos(t) - 1) / t dt, elementwise, with a
branch cut on the negative real axis.
The interpreter already had it as
scipy.special.sici's second output with
the cut answered Ci(-x) + i pi for
x > 0, complex included, so this step
adds no builtin and no ext_aot575.py;
only the single-argument real form
compiles, as taraz_cosint. A complex or
logical operand, a string, a wrong arity
and a second requested output stay with
the interpreter and its exact answers
and errors, and a negative real operand
-- the branch cut, whose answer is
complex -- exits with the fallback code,
as taraz_expint does, so the
interpreter's complex answer stands for
the whole program, an array holding one
negative element included. libm has no
Ci: the compiled form is two long-double
regimes rounded once at the end, with a
double-double (about 106-bit)
recomputation when the result is at most
0.05 of the scale of its terms, because
Ci has zeros near 0.616, 3.384, 6.427
and on, where a long-double absolute
error floor of about 1e-20 is many ulp
of the small result. For 0 < x <= 6 the
series Ci(x) = gamma + ln x + sum
(-1)^k x^(2k) / (2k (2k)!), Kahan
summation, tail dropped under 1e-25, its
terms cancelling about 600-fold at
x = 6; past 6 the exponential-integral
continued fraction at z = i x --
E1(i x) = -Ci(x) + i (Si(x) - pi/2), so
Ci(x) is minus its real part -- run as a
complex modified Lentz in long double,
the same fraction taraz_sinint runs,
about 39 factors at x = 6 and fewer past
it, its stopping tolerance 4e-19 set
above one long-double ulp of 1
(1.08e-19) so the loop cannot multiply a
one-ulp del in thousands of times at
large x. The double-double recomputation
covers the series regime and
6 < x <= 1e6 in the fraction regime (log
by atanh, sin and cos by reduction
modulo 2 pi and Taylor, all
double-double); past 1e6 the long-double
form's relative error, about 1e-18, is
already far inside an ulp of a result of
size about 1/x, the subnormal tail past
x about 4.5e307 included. Specials exact
in both paths: cosint(+-0) is -Inf, the
interpreter's sign-of-zero answer kept
(-0 is not on the cut), cosint(Inf) is
+0, and a NaN input keeps its sign, as
scipy's does. Catalogued on this
machine, the compiled helper itself
extracted from aot.py and built with
cc -O2 -lm, 301,100 seeded points (seed
57511: 80,000 uniform [0, 10], 60,000
uniform [0, 6], 40,000 uniform [5, 9],
40,000 log-uniform [1e-8, 1e8], 30,000
log-uniform [1e-323.3, 1e-8], 30,000
log-uniform [1e8, 10^308.2], 20,000
uniform [5.9, 6.1] across the regime
boundary and 1,100 nextafter steps
upward, 100 each from 0, 5e-324, 1e-8,
0.5, 1, 2, 5, 6, 10, 100 and 1e308),
against mpmath's ci at 60 digits: here
the compiled form is the more accurate
of the two, recorded not hidden.
Compiled differs from the reference on
476 points by at most 1 ulp everywhere,
the 196-point subnormal-result band
included (29 differ, at most 1 ulp),
while the interpreter differs on
181,714 by up to 91,752 ulp -- worst
x = 3.384235121791094, just past Ci's
zero near 3.384, interpreter
-1.568971785270712e-05 against the
reference -1.5689717853017987e-05, an
absolute error of 3.1e-16 in scipy's
sici that the small result magnifies.
Two interpreter defects stand catalogued,
the compiled form exact: that
near-zero magnification, and a general
few-to-hundreds-of-ulp inaccuracy even
away from the zeros -- where |Ci| > 0.01
the interpreter still differs on 156,263
of 249,523 points by up to 407 ulp,
cosint(3) is 25 ulp off on the
interpreter side, and cosint(0.25),
cosint(0.5), cosint(1.5), cosint(5),
cosint(100), cosint(1000) and
cosint(5e-324) are each 1 ulp off. No
reference-Inf point arises in the sweep,
and no NaN, Inf, sign or zero-sign
mismatch anywhere in it; separately
probed, cosint(+-0) is -Inf and a NaN
input keeps its sign in both paths.
Compiled against the interpreter differs
on 181,669 points by up to 91,752 ulp.
The interpreter's behaviour is unchanged.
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
class TestAotCosint_575(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        if expected is not None:
            # Correctly rounded reference value
            # (or, on the interpreter path, the
            # interpreter's exact answer); the
            # interpreter itself can be 91,752
            # ulp off near Ci's zeros
            # (docstring), so no ulp comparison
            # against it here.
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
                ("r=cosint(0.001);", -6.330539864080594),
                ("r=cosint(0.1);", -1.7278683866572966),
                ("r=cosint(0.25);", -0.8246630625809457),
                ("r=cosint(0.5);", -0.1777840788066129),
                ("r=cosint(1);", 0.33740392290096816),
                ("r=cosint(1.5);", 0.4703563171953999),
                ("r=cosint(2);", 0.422980828774865),
                ("r=cosint(3);", 0.11962978600800032),
                ("r=cosint(4);", -0.1409816978869304),
                ("r=cosint(5);", -0.19002974965664388),
                ("r=cosint(5.9);", -0.08393267411855644),
                ("r=cosint(6);", -0.06805724389324713),
                ("r=cosint(6.1);", -0.05198252898002203),
                ("r=cosint(10);", -0.04545643300445537),
                ("r=cosint(100);", -0.005148825142610492),
                ("r=cosint(1000);", 0.0008263155110906822),
                ("r=cosint(1e6);", -3.499944389227205e-07),
                ("r=cosint(1e8);", 9.316390307435767e-09),
                ("r=cosint(1e16);", 7.796880066069789e-17),
                ("r=cosint(1e100);",
                 -3.806377310050287e-101),
                ("r=cosint(1e308);", 4.53396490501649e-309),
                ("r=cosint(5e-324);", -743.8628562564797),
                ("r=cosint(0);", -math.inf),
                # The interpreter keeps -0 off the
                # cut; the compiled form keeps that.
                ("r=cosint(-0);", -math.inf),
                ("r=cosint(1/0);", 0.0)):
            self.check(src, want)
        self.check("r=cosint(0/0);")

    def test_scalar_general(self):
        for src, want in (
                ("r=cosint(0.01);", -4.027979520982392),
                ("r=cosint(0.75);", 0.15216360098033024),
                ("r=cosint(2.5);", 0.2858711963653835),
                ("r=cosint(7);", 0.07669527848218452),
                ("r=cosint(8);", 0.12243388253200956),
                ("r=cosint(15);", 0.04627867767436044),
                ("r=cosint(20);", 0.044419820845353314),
                ("r=cosint(30);", -0.033032417282071146),
                # Just past Ci's zeros near 3.384
                # and 6.427: the double-double
                # recomputation's ground, where
                # the interpreter is 91,752 ulp
                # off at the first of these.
                ("r=cosint(3.384235121791094);",
                 -1.5689717853017987e-05),
                ("r=cosint(6.4272630038640335);",
                 3.314573331622124e-05)):
            self.check(src, want)

    def test_array_elementwise(self):
        self.check("a=[1 0.5; 2 0]; b=cosint(a);"
                   " r=b(1,1);", 0.33740392290096816)
        self.check("a=[1 0.5; 2 0]; b=cosint(a);"
                   " r=b(1,2);", -0.1777840788066129)
        self.check("a=[1 0.5; 2 0]; b=cosint(a);"
                   " r=b(2,1);", 0.422980828774865)
        self.check("a=[1 0.5; 2 0]; b=cosint(a);"
                   " r=b(2,2);", -math.inf)

    def test_fallbacks_and_errors(self):
        # Complex and logical operands, and
        # the negative-real branch cut, stay
        # with the interpreter and its exact
        # answers.
        self.check("r=cosint(1i);", path="interpreter")
        self.check("r=cosint(1+1i);", path="interpreter")
        self.check("r=cosint(1+0i);", path="interpreter")
        self.check("r=cosint(true);", 0.33740392290096816,
                   path="interpreter")
        self.check("r=cosint(false);", -math.inf,
                   path="interpreter")
        self.check("r=cosint(-1);", path="interpreter")
        self.check("r=cosint(-5e-324);",
                   path="interpreter")
        self.check("r=cosint(-1/0);", path="interpreter")
        self.check("a=[1 -1]; b=cosint(a); r=b(1,2);",
                   path="interpreter")
        for src in ("r=cosint('a');",
                    "r=cosint();",
                    "r=cosint(1,2);",
                    "[x,y]=cosint(1); r=x;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("cosint=[10 20 30]; r=cosint(2);",
                   20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-cosint-575-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(cosint(1)), disp(cosint(0.5)),"
                " disp(cosint(10))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["0.337404", "-0.177784", "-0.0454564"])

    _FOLD = (" c=mod(floor(pow2(y,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases in each regime; y
        # quantized to 2^-10, far above the
        # interpreter gap at these x, so the
        # fold agrees.
        for expr in ("x=0.11+mod(s,1793)/1000;",
                     "x=6.11+mod(s,1793)/1000;"):
            src = ("s=987654321; h=0;"
                   " for k=1:10000,"
                   " s=mod(s*1103515245+12345,2147483648);"
                   " " + expr +
                   " y=cosint(x);" + self._FOLD +
                   " end r=h;")
            value, path = run_aot(src, "r")
            self.assertEqual(path, "compiled")
            interp = float(
                run_source(src).env["r"].ravel()[0])
            self.assertEqual(value, interp, expr)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:30000,"
               " s=s+cosint(0.11+mod(k,179)/100);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-cosint-575-") as td:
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
        print(f"cosint hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
