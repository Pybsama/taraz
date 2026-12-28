#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for psi(4, x) polygamma (step 663).

MathWorks' psi(k, x) is the polygamma
function of order k, elementwise; the
k = 4 form is psi(4, x) =
-24 sum_{k>=0} 1 / (x + k)^5 for x > 0.
The digamma psi (step 551), the
trigamma psi(1, x) (step 651), the
order-2 psi(2, x) (step 655) and the
order-3 psi(3, x) (step 659) were
already compiled, so this order is the
next real scalar special in the family;
it was present in the interpreter as
scipy.special.polygamma(4, x) and
absent from aot.py by grep. This step
adds no builtin and no ext file; the
literal-order call psi(4, x) compiles
scalar, as taraz_psi4, and so does the
assignment array form b = psi(4, a)
with an array variable as the second
operand. psi(0, x) through psi(3, x)
keep their existing routes; psi(5, x)
compiles since step 667, psi(6, x)
and higher orders, a non-literal order
(a variable or an expression holding 4
included), a complex or logical
operand, a string, a nested array
expression, a literal array, a wrong
arity and a second requested output
stay with the interpreter and its exact
answers and errors; the one-argument
psi(4) is the digamma and still
compiles through _CALL1. The value is
the recurrence psi4(x) = psi4(x + 1)
- 24 / x^5 up to x >= 16 and the
Bernoulli asymptotic series through
x^-26 in long double for x > 0, and
the reflection psi4(x) = psi4(1 - x)
- 8 pi^5 cos(pi x) (2 + cos^2(pi x))
/ sin^5(pi x) for a negative
non-integer, the sine formed on
d = x - round(x), exact in long
double, and the cosine as
sin(pi (1/2 - |d|)), exact at
d = +-1/2 (the (-1)^round(x) signs of
cos(pi x) and sin^5(pi x) cancel in
the quotient), so the pole distance
beside a negative integer and the phase
at a large negative half-integer stay
exact, rounded once at the end, with
the overflow beside a pole clamped at
the exact midpoint past DBL_MAX on
both sides. Specials as the
interpreter: psi(4, +-0) is -Inf,
psi(4, x) at a negative integer is
-Inf, psi(4, Inf) is -0, psi(4, -Inf)
is -Inf, and a NaN input keeps its
sign. Sweep: 200,000 seeded points
(seed 66311) across central positive,
(0, 2), tiny positive with
subnormal-adjacent inputs, large
positive, negative central, near-pole,
large negative, negative half-integer,
near-zero and positive integer/half
regimes, the shipped helper extracted
from aot.py and built with cc -O2 -lm;
20,000 of them (every tenth) checked
against mpmath polygamma(4, x) at 60
digits (the exact reflection identity
with sin(pi d) and the cosine formed
as sin(pi (1/2 - |d|)) directly at 60
digits for x < -100, where mpmath's
polygamma is O(|x|) and where a plain
cos(pi d) at 60 digits would leave a
spurious ~6e-62 cosine at d = +-1/2
that swamps the true ~1e-47 value at a
large negative half-integer;
cross-checked against the direct form
on 200 points in (-100, 0) to 6.6e-61
relative), 19,990 exact and the rest
1 ulp, none over; the remaining
180,000 were not individually
mpmath-checked. On the 18,015 checked
points with x >= -2e6 the interpreter
(scipy) differs on 8,202, is over
1 ulp on 2,930 and at worst
163,998,170,683,607,033 ulp off
(x = -1818321.5, interpreter
-4.951035969752622e-14 against the
true -5.488682094668697e-25, the
compiled form exact there; the same
-4.951035969752622e-14 is what the
interpreter answers at -1000000.5 and
-10000000.5 alike, a constant plateau
where the true value falls as
-6 / x^4); the other 1,985 checked
points sit at x < -2e6, where scipy's
polygamma is O(|x|) and was not
called: measured on this machine
psi(4, -1000000.5) takes the
interpreter 0.024 s, psi(4,
-10000000.5) 0.358 s and scipy alone
3.46 s at -100000000.5, so a large
negative argument effectively hangs
the interpreter where the compiled
form answers at once. The
interpreter's behaviour is unchanged.
The step-659 guard's pin that
psi(4, 2) stays with the interpreter
is superseded by this step and updated
in place.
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
class TestAotPsi4_663(unittest.TestCase):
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
        # (mpmath polygamma(4, x) at 60 digits
        # on the exact double arguments),
        # ulp=1 where the compiled form may
        # sit 1 ulp off.
        for src, want, ulp in (
                ("r=psi(4,1);",
                 -24.88626612344088, 1),
                ("r=psi(4,2);",
                 -0.8862661234408782, 1),
                ("r=psi(4,0.5);",
                 -771.4742498266672, 1),
                ("r=psi(4,-0.5);",
                 -3.4742498266672253, 1),
                ("r=psi(4,0.1);",
                 -2400015.6072031953, 1),
                ("r=psi(4,-0.1);",
                 2399958.2275538268, 1),
                ("r=psi(4,3);",
                 -0.13626612344087824, 1),
                ("r=psi(4,-1.5);",
                 -0.3137559995067314, 1),
                ("r=psi(4,-2.5);",
                 -0.06799599950673137, 1),
                ("r=psi(4,10);",
                 -0.0007299311682352867, 1),
                ("r=psi(4,16);",
                 -0.00010359125360358783, 1),
                ("r=psi(4,15.5);",
                 -0.0001180819310106, 1),
                ("r=psi(4,100);",
                 -6.120999930011997e-08, 1),
                ("r=psi(4,0.001);",
                 -2.4000000000000024e+16, 1),
                ("r=psi(4,1e6);",
                 -6.00001200001e-24, 1),
                ("r=psi(4,-1000000.5);",
                 -5.999976000055e-24, 1),
                ("r=psi(4,1e-8);",
                 -2.3999999999999998e+41, 1),
                ("r=psi(4,-1e-8);",
                 2.3999999999999998e+41, 1),
                ("r=psi(4,123.456);",
                 -2.6249945599959745e-08, 1),
                ("r=psi(4,-3.7);",
                 -9738.778730383649, 1),
                ("r=psi(4,0.25);",
                 -24584.375388637935, 1),
                ("r=psi(4,-0.25);",
                 24473.199394184583, 1),
                ("r=psi(4,0);", -math.inf, 0),
                ("r=psi(4,-0);", -math.inf, 0),
                ("r=psi(4,-1);", -math.inf, 0),
                ("r=psi(4,-2);", -math.inf, 0),
                ("r=psi(4,5e-324);", -math.inf, 0),
                ("r=psi(4,-5e-324);", math.inf, 0),
                ("r=psi(4,1e-103);", -math.inf, 0),
                ("r=psi(4,-1e-103);", math.inf, 0)):
            self.check(src, want, ulp=ulp)
        self.check("r=psi(4,0/0);")
        self.check("r=psi(4,1/0);", -0.0)
        self.check("r=psi(4,-1/0);", -math.inf)
        # The one-argument psi(4) is the
        # digamma, still compiled.
        self.check("r=psi(4);", 1.2561176684318005,
                   ulp=1)

    def test_array_forms(self):
        # Array variable as the second
        # operand, in place, a matrix shape
        # preserved, an empty array.
        self.check("a=[1 2]; b=psi(4,a); r=b(2);",
                   -0.8862661234408782, ulp=1)
        self.check("a=[0.5;1]; b=psi(4,a); r=b(2);",
                   -24.88626612344088, ulp=1)
        self.check("a=[1 2;0.5 3]; b=psi(4,a);"
                   " r=b(2,2);", path="compiled")
        # In place twice; the expected value
        # is mpmath psi(4, psi(4, 0.5)) on the
        # exact first result, since beside the
        # pole at -25 (the [1 2] chain) the
        # interpreter itself sits thousands of
        # ulp off and cannot referee.
        self.check("a=[0.5 1]; b=psi(4,a);"
                   " b=psi(4,b); r=b(1);",
                   403.51003356567776, ulp=1)
        self.check("a=zeros(0,3); b=psi(4,a);"
                   " r=size(b,2);", 3.0)
        # The order-3, order-2, trigamma and
        # digamma array forms still compile.
        self.check("a=[1 2]; b=psi(3,a); r=b(1);",
                   path="compiled")
        self.check("a=[1 2]; b=psi(2,a); r=b(1);",
                   path="compiled")
        self.check("a=[1 2]; b=psi(1,a); r=b(1);",
                   path="compiled")
        self.check("a=[1 2]; b=psi(a); r=b(1);",
                   path="compiled")
        # A nested array expression, a
        # literal array and a logical array
        # stay with the interpreter.
        self.check("a=[1 2]; b=psi(4,a+1); r=b(1);",
                   path="interpreter")
        self.check("b=psi(4,[1 2]); r=b(2);",
                   path="interpreter")
        self.check("a=[true false]; b=psi(4,a);"
                   " r=b(1);", path="interpreter")

    def test_fallbacks_and_errors(self):
        # Other orders, a non-literal order, a
        # complex or logical operand stay with
        # the interpreter and its exact
        # answers.
        self.check("r=psi(0,2);", path="interpreter")
        self.check("r=psi(5,2);")
        self.check("r=psi(3,2);")  # compiled since step 659
        self.check("r=psi(2,2);")  # compiled since step 655
        self.check("r=psi(1,2);")  # compiled since step 651
        self.check("k=4; r=psi(k,2);",
                   path="interpreter")
        self.check("r=psi(2+2,2);",
                   path="interpreter")
        self.check("r=psi(+4,2);",
                   path="interpreter")
        self.check("r=psi(4,true);",
                   path="interpreter")
        self.check("r=psi(true,2);",
                   path="interpreter")
        self.check("r=psi(4,1+0i);",
                   path="interpreter")
        self.check("r=psi(4,1+1i);",
                   path="interpreter")
        for src in ("r=psi('a',2);",
                    "r=psi(4,'a');",
                    "r=psi();",
                    "r=psi(4,2,3);",
                    "r=psi(-1,2);",
                    "r=psi(1.5,2);",
                    "r=psi(4+0i,2);",
                    "a=[1 2]; b=psi(a,2); r=b(1);",
                    "[a,b]=psi(4,2); r=a;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("psi=[10 20 30]; r=psi(2);", 20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-psi4-663-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(psi(4,1)), disp(psi(4,2)),"
                " disp(psi(4,0.5)), disp(psi(4,0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["-24.8863", "-0.886266", "-771.474",
                 "-Inf"])
            build_standalone(
                "a=[1 2]; b=psi(4,a); disp(b(2))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(run.stdout.strip(),
                             "-0.886266")

    _FOLD = (" c=mod(floor(pow2(y+10,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases in each regime; the
        # fold quantizes to 1/1024, far above
        # the interpreter gap at these
        # arguments, so the fold agrees.
        for expr in ("x=2.11+mod(s,1793)/1000;"
                     " y=psi(4,x);",
                     "x=-2.41-mod(s,179)/1000;"
                     " y=psi(4,x);",
                     "x=10.11+mod(s,1793)/100;"
                     " y=psi(4,x);"):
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
               " s=s+psi(4,0.11+mod(k,179)/250);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-psi4-663-") as td:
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
        print(f"psi(4,x) hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
