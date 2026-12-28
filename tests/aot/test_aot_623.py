#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for gammaincinv (step 623).

MathWorks' gammaincinv(y, a, type) is
the inverse incomplete gamma: x such
that gammainc(x, a) = y, 'lower' the
default and 'upper' the integral from
x to infinity, the upper form existing
so a y close to 0 need not be
subtracted from 1. It was present in
the interpreter and absent from
aot.py, its absence shown by grep.
The interpreter already has it as
scipy.special.gammaincinv /
gammainccinv behind real-only checks
(y in [0, 1], a positive; a complex
operand with nonzero imaginary part
errors, 0.5+0i is accepted, a logical
operand converts), so this step adds
no builtin and no ext file; the
two-argument real scalar call with
one requested output compiles, as
taraz_gammaincinv, the exact
single-quoted 'lower' / 'upper'
three-argument form compiles
likewise, and so does the assignment
array form d = gammaincinv(y, a[,
'lower' / 'upper']) with an array
variable in either operand, scalar
broadcast or arrays of one shape. A
case variant or double-quoted type,
a second requested output, a complex
or logical operand, a string, a
row-against-column table, a nested
array expression and a wrong arity
stay with the interpreter and its
exact answers and errors. The
compiled domain is y in [0, 1] and a
in (0, 10000]; an operand outside it
exits with the fallback code, so the
interpreter's answer or error stands
for the whole program; standalone
reports and exits 1. The small tail
is solved directly, never formed by
a subtraction in double: T =
min(y, 1-y) is at most 0.5 (1-y exact
there) and the equation is P(a, x) =
T or Q(a, x) = T by the form and the
side. The unknown is u = log x, held
in long-double pairs so a tiny a
flattening the curve does not lose
the answer to the long-double spacing
of u; a bracketed Newton iteration
on log tail - log T with the pairs
residual (step 611's prefactor,
series and continued fraction, the
complement in pairs wherever the
tail it leaves is the small one),
from a Wilson-Hilferty guess in the
central regime and the power or
tail-exponential guess outside it.
Specials as the interpreter, its
domain checks first (a negative a or
a y outside [0, 1] errors even at an
endpoint or a NaN): the endpoints
are lower 0 / Inf and upper Inf / 0
at y = 0 / 1, a NaN in either
argument answers the canonical NaN
even at an endpoint, and an infinite
a at interior y is NaN. Sweep: 20,000 seeded compiled
points across central, log-tail,
tiny-a and large-a regimes; 3,162
unique nonzero points checked
against mpmath at 50 digits (Newton
on the small tail) with max 1 ulp
and none over, and all 4,668
zero-valued points verified to
round to zero (log P at 2^-1075
above log of the target P, smallest
margin 4e-4); the remaining 12,170
nonzero points were not individually
mpmath-checked. At tiny a the
interpreter's scipy value itself
sits far off (48,167 ulp at one
catalogued point where the compiled
value is exact against mpmath).
The interpreter's behaviour is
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
class TestAotGammaincinv_623(unittest.TestCase):
    def check(self, src, expected=None, path="compiled",
              ulp=0):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        if expected is not None:
            if ulp:
                self.assertLessEqual(
                    ulp_diff(value, expected), ulp, src)
            else:
                self.assertEqual(bits(value),
                                 bits(expected), src)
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
        # Correctly rounded reference values
        # (mpmath at 60 digits), ulp=1 where
        # the compiled form may sit 1 ulp off.
        for src, want, ulp in (
                ("r=gammaincinv(0,2);", 0.0, 0),
                ("r=gammaincinv(0,2,'upper');",
                 math.inf, 0),
                ("r=gammaincinv(1,2);", math.inf, 0),
                ("r=gammaincinv(1,2,'upper');", 0.0, 0),
                ("r=gammaincinv(-0,2);", 0.0, 0),
                ("r=gammaincinv(1-exp(-1),1);", 1.0, 1),
                ("r=gammaincinv(0.25,1);",
                 0.2876820724517809, 1),
                ("r=gammaincinv(0.75,1,'upper');",
                 0.2876820724517809, 1),
                ("r=gammaincinv(0.5,2);",
                 1.6783469900166605, 1),
                ("r=gammaincinv(0.5,2,'upper');",
                 1.6783469900166605, 1),
                ("r=gammaincinv(0.5,2,'lower');",
                 1.6783469900166605, 1),
                ("r=gammaincinv(0.3,2);",
                 1.0973492107034917, 1),
                ("r=gammaincinv(0.3,2,'upper');",
                 2.4392164832802044, 1),
                ("r=gammaincinv(0.9,10);",
                 14.205990292152817, 1),
                ("r=gammaincinv(0.1,2,'upper');",
                 3.889720169867429, 1),
                ("r=gammaincinv(0.5,100);",
                 99.66686491931549, 1),
                ("r=gammaincinv(0.5,10000);",
                 9999.666668642047, 1),
                ("r=gammaincinv(0.999999,2);",
                 16.68842079082944, 1),
                ("r=gammaincinv(1e-10,0.5);",
                 7.853981633974484e-21, 1),
                ("r=gammaincinv(0.5,0.001);",
                 5.244206408277979e-302, 1),
                ("r=gammaincinv(0.5,1e-10);", 0.0, 0)):
            self.check(src, want, ulp=ulp)
        self.check("r=gammaincinv(0,1/0);", 0.0)
        self.check("r=gammaincinv(1,1/0);", math.inf)
        self.check("r=gammaincinv(0.5,1/0);")
        self.check("r=gammaincinv(0,0/0);")
        self.check("r=gammaincinv(1,0/0);")
        self.check("r=gammaincinv(0/0,2);")
        self.check("r=gammaincinv(0.5,0/0);")

    def test_scalar_general(self):
        for src, want in (
                ("r=gammaincinv(0.37,2.5);",
                 1.7281831622648767),
                ("r=gammaincinv(0.37,2.5,'upper');",
                 2.6957055534960257)):
            self.check(src, want, ulp=1)

    def test_tiny_tail(self):
        # The upper form at tiny y and the
        # lower form at y = 1e-300, where
        # the answer itself is 1.41e-150;
        # and the same upper tail reached
        # from below, where 1-y in double
        # is 9.992e-14, not 1e-13, and the
        # compiled form answers for the y
        # it was given.
        self.check("r=gammaincinv(1e-13,2,'upper');",
                   33.4738059981561, ulp=1)
        self.check("r=gammaincinv(1e-300,2);",
                   1.4142135623730952e-150, ulp=1)
        self.check("r=gammaincinv(1e-300,2,'upper');",
                   697.3242113793526, ulp=1)
        self.check(
            "r=gammaincinv(0.9999999999999,2);",
            33.47348581349255, ulp=1)

    def test_array_forms(self):
        # Array variable in either operand,
        # scalar broadcast, arrays of one
        # shape, in place, a matrix shape
        # preserved, and the 'upper' form.
        self.check("a=[0.25 0.5];"
                   " b=gammaincinv(a,2);"
                   " r=b(2);", 1.6783469900166605,
                   ulp=1)
        self.check("a=[2 1]; b=gammaincinv(0.25,a);"
                   " r=b(2);", 0.2876820724517809,
                   ulp=1)
        self.check("a=[0.25 0.5]; c=[1 2];"
                   " b=gammaincinv(a,c); r=b(1);",
                   0.2876820724517809, ulp=1)
        self.check("a=[0.75 0.5];"
                   " b=gammaincinv(a,1,'upper');"
                   " r=b(1);", 0.2876820724517809,
                   ulp=1)
        self.check("a=[0.01 0.02]; b=gammaincinv(a,2);"
                   " b=gammaincinv(b,2); r=b(1);",
                   path="compiled")
        self.check("a=[0.2 0.5;0.7 0.9];"
                   " b=gammaincinv(a,2); r=b(2,2);",
                   path="compiled")
        self.check("a=zeros(0,3);"
                   " b=gammaincinv(a,2); r=size(b,2);",
                   3.0)
        # A row-against-column table, a
        # nested array expression and a
        # literal array stay with the
        # interpreter.
        self.check("a=[0.2;0.5]; c=[2 3];"
                   " d=gammaincinv(a,c); r=d(2,2);",
                   path="interpreter")
        self.check("a=[0.2 0.5];"
                   " b=gammaincinv(a+0.1,2); r=b(1);",
                   path="interpreter")
        self.check("b=gammaincinv([0.2 0.5],2);"
                   " r=b(2);", path="interpreter")
        # An element past the compiled cap
        # falls back whole.
        self.check("a=[2 10001];"
                   " b=gammaincinv(0.5,a); r=b(1);",
                   path="interpreter")

    def test_fallbacks_and_errors(self):
        # A case variant, a double-quoted
        # type, a complex or logical operand
        # and the cap exceeded stay with the
        # interpreter and its exact answers.
        self.check("r=gammaincinv(0.5,2,'UPPER');",
                   path="interpreter")
        self.check('r=gammaincinv(0.5,2,"upper");',
                   path="interpreter")
        self.check("r=gammaincinv(0.5+0i,2);",
                   path="interpreter")
        self.check("r=gammaincinv(0.5,2+0i);",
                   path="interpreter")
        self.check("r=gammaincinv(true,2);",
                   path="interpreter")
        self.check("r=gammaincinv(0.5,true);",
                   path="interpreter")
        self.check("a=[true false];"
                   " b=gammaincinv(a,2); r=b(1);",
                   path="interpreter")
        self.check("r=gammaincinv(0.5,10001);",
                   path="interpreter")
        self.check("r=gammaincinv(0.5,10001,'upper');",
                   path="interpreter")
        for src in ("r=gammaincinv(1i,2);",
                    "r=gammaincinv(0.5,1i);",
                    "r=gammaincinv('a',2);",
                    "r=gammaincinv(0.5,2,'bogus');",
                    "r=gammaincinv();",
                    "r=gammaincinv(0.5);",
                    "r=gammaincinv(0.5,2,'upper',4);",
                    "[y,z]=gammaincinv(0.5,2); r=y;",
                    "r=gammaincinv(1.5,2);",
                    "r=gammaincinv(-0.5,2);",
                    "r=gammaincinv(0.5,0);",
                    "r=gammaincinv(0.5,-1);",
                    "r=gammaincinv(1.5,0/0);",
                    "r=gammaincinv(0/0,-1);",
                    "a=[0.2 1.5]; b=gammaincinv(a,2);"
                    " r=b(1);"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("gammaincinv=[10 20 30];"
                   " r=gammaincinv(2);", 20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-gammaincinv-623-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(gammaincinv(0.25,1)),"
                " disp(gammaincinv(0.75,1,'upper')),"
                " disp(gammaincinv(0,2))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["0.287682", "0.287682", "0"])
            build_standalone(
                "disp(gammaincinv(0.5,10001))", out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 1)
            build_standalone("disp(gammaincinv(1.5,2))",
                             out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 1)
            build_standalone(
                "a=[0.75 0.5];"
                " b=gammaincinv(a,1,'upper');"
                " disp(b(1))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(run.stdout.strip(),
                             "0.287682")

    _FOLD = (" c=mod(floor(pow2(y,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases in each regime; the
        # fold quantizes to 1/1024, far above
        # the interpreter gap at these
        # arguments, so the fold agrees.
        for expr in ("x=0.11+mod(s,1793)/10000;"
                     " a=1.11+mod(s,1793)/10000;"
                     " y=gammaincinv(x,a);",
                     "x=0.11+mod(s,1793)/10000;"
                     " a=1.11+mod(s,1793)/1000;"
                     " y=gammaincinv(x,a,'upper');"):
            src = ("s=987654321; h=0;"
                   " for k=1:10000,"
                   " s=mod(s*1103515245+12345,2147483648);"
                   " " + expr + self._FOLD +
                   " end r=h;")
            value, path = run_aot(src, "r")
            self.assertEqual(path, "compiled")
            interp = float(
                run_source(src).env["r"].ravel()[0])
            self.assertEqual(value, interp, expr)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:30000,"
               " s=s+gammaincinv(0.11+mod(k,179)/250,"
               " 1.11+mod(k,179)/100);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-gammaincinv-623-") as td:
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
        print(f"gammaincinv hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
