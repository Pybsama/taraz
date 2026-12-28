#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for betainc (step 615).

MathWorks' betainc(x, a, b, type) is the
regularized incomplete beta I_x(a, b),
'lower' the default and 'upper' its
complement. It was present in the
interpreter and absent from aot.py, its
absence shown by grep. The interpreter
already has it as scipy.special.betainc
behind real-only checks (x in [0, 1], a
and b positive; a complex operand with
nonzero imaginary part errors, 0+0i is
accepted, a logical operand converts, and
the upper form is computed as
betainc(b, a, 1-x) in double), so this
step adds no builtin and no ext file; the
three-argument real scalar call with one
requested output compiles, as
taraz_betainc, the exact single-quoted
'lower' / 'upper' four-argument form
compiles likewise, and so does the
assignment array form
d = betainc(x, a, b[, 'lower' / 'upper'])
with an array variable in any of the
three operands, scalar broadcast or
arrays of one shape. A case variant or
double-quoted type, a second requested
output, a complex or logical operand, a
string, a row-against-column table, a
nested array expression and a wrong
arity stay with the interpreter and its
exact answers and errors. The compiled
domain is x in [0, 1] and a, b in
(0, 10000]; an operand outside it exits
with the fallback code, so the
interpreter's answer or error stands for
the whole program; standalone reports
and exits 1. The direct side by the
switch x < (a + 1) / (a + b + 2) is
bt * betacf / parameter, betacf the
modified-Lentz continued fraction and
bt = x^a (1-x)^b / B(a, b): bt in plain
long double for a, b < 16 while its
exponent stays above -100, else in
long-double pairs (lgamma by Stirling
shifted to 32 with mu through z^-17 in
pairs, by the lgamma1pf shift below 16,
and lgamma(a + b) with the sum itself a
pair, so a tiny parameter is not rounded
away against the other); the fraction in
long double, in pairs past parameter 64
where its rounding accumulates. The
complement is taken in long double only
where the direct side stays at most 0.9;
past that the tail is computed directly:
the continued fraction in pairs at tail
argument at most 0.9999, the
small-parameter expansion
b [G0 + b c1 + b^2 c2 + b^3 c3] (Gk the
log-moment integrals, psi and polygamma
of the other parameter) at argument
above 0.9999 with the small parameter
tiny, else the pairs complement series
bt / (b x^a) * 2F1(b, 1-a; b+1; 1-x).
Specials as the interpreter:
betainc(0, a, b) is lower +0 and upper
1, betainc(1, a, b) is lower 1 and upper
+0, both even for infinite or NaN
parameters (its domain checks run
first, so a negative parameter still
errors), a NaN in any argument otherwise
answers the canonical NaN, and an
infinite parameter at interior x is NaN.
Catalogued on this machine, the compiled
helpers themselves extracted from aot.py
and built with cc -O2 -lm, 241,100
seeded points in both forms (seed
61511: 60,000 x uniform [0, 1] with a, b
uniform [0, 20], 40,000 a, b log-uniform
[1e-8, 100], 30,000 a, b uniform
[0, 10000] with x within 5 percent of
the mean a / (a + b), 20,000 x
log-uniform [1e-300, 1] or its mirror
with a, b uniform [0, 5], 20,000 one
parameter log-uniform [1e-30, 1] against
the other uniform [0, 20], 20,000 a, b
uniform [9000, 10000] with x uniform
[0.45, 0.55], 20,000 a, b integer or
half-integer in [0.5, 50.5], 20,000 x
within 1e-16..1 of an endpoint with
a, b log-uniform [1e-4, 1000], 10,000
a, b uniform [0, 10000] and 1,100
nextafter steps upward in x, 100 each
from eleven bases), against a
__float128 continued-fraction reference
(lgammaq prefactor, tol 1e-33),
cross-checked against mpmath's betainc
at 50 digits on 400 seeded points
(a, b <= 1000): bit-identical except
two tiny-tail points where the quad
complement floors near 1e-28 and the
compiled form matches mpmath. Every
point where the compiled form differed
from the quad reference by more than
1 ulp (512 lower, 549 upper, all tiny
tails at the quad floor) was recomputed
with mpmath at 60 digits: the compiled
form was exact at every one. Here the
compiled form is the more accurate of
the two, recorded not hidden. Compiled
lower differs from the quad reference on
1,079 of 241,100 points and upper on
1,092, by at most 1 ulp everywhere the
reference itself is sound, and no NaN,
Inf, sign or zero mismatch anywhere in
the sweep. The interpreter differs on
166,931 lower and 165,424 upper points,
by up to 1,101,590,326,947,758 ulp
lower (x = 0.9999989876000136,
a = 210.79468739308595,
b = 0.0001206348602959914, interpreter
0.0008304477991535004 against the true
0.0009498824617202949) and
37,671,906,698,602,819 ulp upper
(x = 1.0824496760805436e-96,
a = 1.4601604330644058e-05,
b = 4.238403456546448, interpreter 1
against the true 0.0031936647662790967:
its upper form rounds 1-x to 1 in
double). The interpreter's behaviour is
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
class TestAotBetainc_615(unittest.TestCase):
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
                ("r=betainc(0,2,3);", 0.0, 0),
                ("r=betainc(0,2,3,'upper');", 1.0, 0),
                ("r=betainc(1,2,3);", 1.0, 0),
                ("r=betainc(1,2,3,'upper');", 0.0, 0),
                ("r=betainc(-0,2,3);", 0.0, 0),
                ("r=betainc(0.5,2,3);", 0.6875, 0),
                ("r=betainc(0.5,2,3,'upper');",
                 0.3125, 0),
                ("r=betainc(0.5,2,3,'lower');",
                 0.6875, 0),
                ("r=betainc(0.25,2,5);",
                 0.466064453125, 1),
                ("r=betainc(0.75,2,5,'upper');",
                 0.004638671875, 1),
                ("r=betainc(0.3,0.5,0.5);",
                 0.36901011956554536, 1),
                ("r=betainc(0.9,10,2);",
                 0.6973568802000001, 1),
                ("r=betainc(0.1,2,10);",
                 0.3026431198, 1),
                ("r=betainc(0.5,100,100);", 0.5, 1),
                ("r=betainc(0.51,100,100);",
                 0.6112266919332537, 1),
                ("r=betainc(0.5,10000,10000);",
                 0.5, 1),
                ("r=betainc(0.999999,500,500);",
                 1.0, 0),
                ("r=betainc(0.999999,500,500,"
                 "'upper');", 0.0, 0),
                ("r=betainc(1e-10,0.5,2);",
                 1.49999999995e-05, 1),
                ("r=betainc(0.5,1e-10,2,'upper');",
                 1.9314718057058003e-11, 1),
                ("r=betainc(0.5,2,1e-10);",
                 1.9314718057058003e-11, 1)):
            self.check(src, want, ulp=ulp)
        self.check("r=betainc(0,1/0,3);", 0.0)
        self.check("r=betainc(1,1/0,3);", 1.0)
        self.check("r=betainc(0,0/0,3);", 0.0)
        self.check("r=betainc(1,2,0/0);", 1.0)
        self.check("r=betainc(0.5,1/0,3);")
        self.check("r=betainc(0.5,2,1/0);")
        self.check("r=betainc(0/0,2,3);")
        self.check("r=betainc(0.5,0/0,3);")
        self.check("r=betainc(0.5,2,0/0);")

    def test_scalar_general(self):
        for src, want in (
                ("r=betainc(0.37,2.5,3.5);",
                 0.4292013828873493),
                ("r=betainc(0.37,2.5,3.5,'upper');",
                 0.5707986171126507),
                ("r=betainc(0.005228713669437298,"
                 "48.28656842433276,"
                 "9434.803072535316,'upper');",
                 0.40783643537132547)):
            self.check(src, want, ulp=1)

    def test_tiny_tail(self):
        # The tail beside a direct side of
        # 1 - tail, where a complement in
        # long double would destroy it: the
        # direct pairs fraction, and the
        # small-parameter expansion at tail
        # argument above 0.9999. The sweep's
        # worst interpreter points are
        # pinned here, compiled exact.
        self.check("r=betainc(0.9645847929490389,"
                   "10.467577133554386,"
                   "2.3927723582622733e-30);",
                   1.8549175313918845e-30, ulp=1)
        self.check("r=betainc(0.9999989876000136,"
                   "210.79468739308595,"
                   "0.0001206348602959914);",
                   0.0009498824617202949, ulp=1)
        self.check("r=betainc(1.0824496760805436e-96,"
                   "1.4601604330644058e-05,"
                   "4.238403456546448,'upper');",
                   0.0031936647662790967, ulp=1)
        value = self.check(
            "r=betainc(0.999999999999,2,1e-20);",
            2.663104323789436e-19, ulp=1)
        self.assertGreater(value, 0.0)
        self.assertLess(value, 1e-18)

    def test_array_forms(self):
        # Array variable in any operand,
        # scalar broadcast, arrays of one
        # shape, in place, a matrix shape
        # preserved, and the 'upper' form.
        self.check("a=[0.2 0.5]; b=betainc(a,2,3);"
                   " r=b(2);", 0.6875, ulp=1)
        self.check("a=[2 3]; b=betainc(0.5,a,3);"
                   " r=b(2);", 0.5, ulp=1)
        self.check("a=[3 2]; b=betainc(0.5,2,a);"
                   " r=b(2);", 0.5, ulp=1)
        self.check("a=[0.2 0.5]; c=[2 2];"
                   " b=betainc(a,c,3); r=b(2);",
                   0.6875, ulp=1)
        self.check("a=[0.2 0.5];"
                   " b=betainc(a,2,3,'upper');"
                   " r=b(2);", 0.3125, ulp=1)
        self.check("a=[0.2 0.5]; b=betainc(a,2,3);"
                   " b=betainc(b,2,3); r=b(1);",
                   path="compiled")
        self.check("a=[0.2 0.5;0.7 0.9];"
                   " b=betainc(a,2,3); r=b(2,2);",
                   path="compiled")
        self.check("a=zeros(0,3);"
                   " b=betainc(a,2,3); r=size(b,2);",
                   3.0)
        # A row-against-column table, a
        # nested array expression and a
        # literal array stay with the
        # interpreter.
        self.check("a=[0.2;0.5]; c=[2 3];"
                   " d=betainc(a,c,3); r=d(2,2);",
                   path="interpreter")
        self.check("a=[0.2 0.5];"
                   " b=betainc(a+0.1,2,3); r=b(1);",
                   path="interpreter")
        self.check("b=betainc([0.2 0.5],2,3);"
                   " r=b(2);", path="interpreter")
        # An element past the compiled cap
        # falls back whole.
        self.check("a=[2 10001];"
                   " b=betainc(0.5,a,3); r=b(1);",
                   path="interpreter")

    def test_fallbacks_and_errors(self):
        # A case variant, a double-quoted
        # type, a complex or logical operand
        # and either cap exceeded stay with
        # the interpreter and its exact
        # answers.
        self.check("r=betainc(0.5,2,3,'UPPER');",
                   path="interpreter")
        self.check('r=betainc(0.5,2,3,"upper");',
                   path="interpreter")
        self.check("r=betainc(0.5+0i,2,3);",
                   path="interpreter")
        self.check("r=betainc(0.5,2+0i,3);",
                   path="interpreter")
        self.check("r=betainc(true,2,3);",
                   path="interpreter")
        self.check("r=betainc(0.5,true,3);",
                   path="interpreter")
        self.check("a=[true false];"
                   " b=betainc(a,2,3); r=b(1);",
                   path="interpreter")
        self.check("r=betainc(0.5,10001,3);",
                   path="interpreter")
        self.check("r=betainc(0.5,2,10001);",
                   path="interpreter")
        self.check("r=betainc(0.5,10001,3,"
                   "'upper');", path="interpreter")
        for src in ("r=betainc(1i,2,3);",
                    "r=betainc(0.5,1i,3);",
                    "r=betainc('a',2,3);",
                    "r=betainc(0.5,2,3,'bogus');",
                    "r=betainc();",
                    "r=betainc(0.5,2);",
                    "r=betainc(0.5,2,3,'upper',4);",
                    "[y,z]=betainc(0.5,2,3); r=y;",
                    "r=betainc(1.5,2,3);",
                    "r=betainc(-0.5,2,3);",
                    "r=betainc(0.5,0,3);",
                    "r=betainc(0.5,2,0);",
                    "r=betainc(0.5,-1,3);",
                    "r=betainc(1.5,0/0,3);",
                    "r=betainc(0/0,-1,3);",
                    "a=[0.2 1.5]; b=betainc(a,2,3);"
                    " r=b(1);"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("betainc=[10 20 30];"
                   " r=betainc(2);", 20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-betainc-615-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(betainc(0.5,2,3)),"
                " disp(betainc(0.5,2,3,'upper')),"
                " disp(betainc(0,2,3))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["0.6875", "0.3125", "0"])
            build_standalone("disp(betainc(0.5,10001,3))",
                             out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 1)
            build_standalone("disp(betainc(1.5,2,3))",
                             out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 1)
            build_standalone(
                "a=[0.2 0.5];"
                " b=betainc(a,2,3,'upper');"
                " disp(b(2))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(run.stdout.strip(),
                             "0.3125")

    _FOLD = (" c=mod(floor(pow2(y,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases in each regime; the
        # fold quantizes to 1/1024, far above
        # the interpreter gap at these
        # arguments, so the fold agrees.
        for expr in ("x=0.11+mod(s,1793)/10000;"
                     " a=1.11+mod(s,1793)/10000;"
                     " y=betainc(x,a,2.5);",
                     "x=0.11+mod(s,1793)/10000;"
                     " b=1.11+mod(s,1793)/1000;"
                     " y=betainc(x,2.5,b,'upper');"):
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
               " s=s+betainc(0.11+mod(k,179)/200,"
               " 1.11+mod(k,179)/100,"
               " 2.11+mod(k,179)/100);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-betainc-615-") as td:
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
        print(f"betainc hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
