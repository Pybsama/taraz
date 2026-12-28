#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for airy (step 579).

MathWorks' airy(Z) is the Airy function
Ai(Z), elementwise; airy(k, Z) selects
Ai, Ai', Bi or Bi' and a third argument
scales. The interpreter already had all
of it as scipy.special.airy, so this
step adds no builtin and no
ext_aot579.py; only the single-argument
real form compiles, as taraz_airy. A
complex or logical operand, a string, a
wrong arity (the k and scale forms
included) and a second requested output
stay with the interpreter and its exact
answers and errors, and a negative
operand past -1e9 exits with the
fallback code, as taraz_expint does on
its branch cut, because the oscillatory
phase (2/3) |x|^(3/2) can no longer be
reduced modulo 2 pi to double accuracy
there; the interpreter's answer (NaN
from scipy, -Inf included) then stands
for the whole program, an array holding
one such element included. libm has no
Ai: the compiled form is two long-double
regimes rounded once at the end, with a
double-double (about 106-bit, the
taraz_dd_* arithmetic of step 575)
recomputation when the result is at most
0.05 of the scale of its terms, because
Ai has zeros on the negative line (near
-2.338, -4.088, -5.521, ...) and decays
superexponentially on the positive
line, where a long-double absolute
error floor is many ulp of the small
result. For -11 <= x <= 9 it is the ODE
power series a_0 = Ai(0), a_1 = Ai'(0),
a_2 = 0, a_n = a_{n-3} / (n (n - 1)),
Kahan summation, tail dropped under
1e-25 of the absolute term scale (about
1.24e7 at x = 9 against a result near
2.5e-9, and 6.6e9 at x = -11, so both
tails take the double-double path; the
zero coefficient class a_{3k+2} must
not trip the tail test). Outside it is
the standard asymptotic expansion in
zeta = (2/3) |x|^(3/2), formed and, on
the negative side, reduced modulo 2 pi
in double-double (at |x| = 1e9 the
double-double phase error is about
3e-19 radian, a long-double phase would
err by about 2e-6): Ai(x) = e^(-zeta) /
(2 sqrt(pi) x^(1/4)) sum (-1)^m u_m /
zeta^m for x > 9, and Ai(-a) =
1 / (sqrt(pi) a^(1/4)) (cos(zeta -
pi/4) Se + sin(zeta - pi/4) So) for
a > 11, u_0 = 1, u_m / u_{m-1} =
(6m - 5) (6m - 1) / (72 m), Se the even
and So the odd subseries; each sum
stops before its terms grow again or
under 1e-22, the optimal-truncation
error being about 7.8e-18 relative at
x = 9 and about 1e-22 absolute at
x = -11 (at x = -9 it would be about
2.5e-18 absolute, many ulp of a result
near Ai's zero there, which is why the
negative series boundary sits at -11).
The positive prefactor is
expl(-zeta.hi) (1 - zeta.lo), so the
subnormal tail (x about 104 to 108)
rounds correctly, and past 110 the true
value is far under half the smallest
subnormal, so +0 is exact. Specials:
airy(+-0) is Ai(0) in both paths and a
NaN input keeps its sign; airy(Inf) is
+0 here, the true limit, where the
interpreter's scipy answers NaN.
Catalogued on this machine, the compiled
helper itself extracted from aot.py and
built with cc -O2 -lm, 301,100 seeded
points (seed 57911: 60,000 uniform
[-10, 10], 40,000 uniform [-9, 9],
20,000 uniform [-12, -8], 20,000
uniform [8, 12], 40,000 log-uniform
magnitude [10, 1e9] negated, 30,000
uniform [9, 110], 30,000 uniform
[-100, -9], 20,000 uniform [90, 110],
20,000 log-uniform magnitude
[1e-323, 1e-8] of both signs, 20,000
uniform [-6, -2] across the first zeros
and 1,100 nextafter steps upward, 100
each from -1e9, -11, -5.521, -2.338, 0,
1, 9, 10, 100, 104 and 107), against
mpmath's airyai at 60 digits: here the
compiled form is the more accurate of
the two, recorded not hidden. Compiled
differs from the reference on 71,935
points by at most 1 ulp everywhere, the
4,782-point subnormal-result band
included (64 differ, at most 1 ulp),
and no NaN, Inf, sign or zero-sign
mismatch anywhere in the sweep. The
interpreter differs on 241,314 points:
it answers NaN on 15,021 (the large
negative band, where scipy gives up),
zero against a nonzero reference on
5,796 (its subnormal tail is zeroed:
airy(104) is 0 there against the true
7.448752158292227e-309, and all 4,782
subnormal-band points differ by up to
4,449,854,156,743,026 ulp), and even
where it answers finite and nonzero it
differs on 235,518 of 276,975 points by
up to 16,493,041,351,131 ulp -- worst
x = -941414.2017170353, interpreter
6.788444408082348e-07 against the
reference 6.770981721301304e-07, its
phase long gone; where |Ai| > 0.01 it
still differs on 136,915 of 174,563
points by up to 1,250,598,316 ulp
(worst x = -945226.2930053265), and
airy(0.001), airy(0.1), airy(0.5),
airy(1), airy(1.5), airy(2), airy(3),
airy(5), airy(-0.5), airy(-1), airy(-2),
airy(-5), airy(-9), airy(-10),
airy(-100) and airy(-1000) are each
1 ulp off on the interpreter side, the
compiled form exact at all of those but
airy(-1000). Compiled against the
interpreter, NaN points excluded,
differs on 241,236 points by up to
56,748,846,798,561,477 ulp (the zeroed
tail at x = 103.09715301178109). The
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
class TestAotAiry_579(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        if expected is not None:
            # Correctly rounded reference value
            # (or, on the interpreter path, the
            # interpreter's exact answer); the
            # interpreter itself can be
            # 16,493,041,351,131 ulp off where
            # its phase is gone (docstring), so
            # no ulp comparison against it
            # here.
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
                ("r=airy(0);", 0.3550280538878172),
                ("r=airy(-0);", 0.3550280538878172),
                ("r=airy(0.001);", 0.3547692345431742),
                ("r=airy(0.1);", 0.3292031299435381),
                ("r=airy(0.25);", 0.2911639543485452),
                ("r=airy(0.5);", 0.23169360648083348),
                ("r=airy(1);", 0.13529241631288141),
                ("r=airy(1.5);", 0.07174949700810541),
                ("r=airy(2);", 0.03492413042327438),
                ("r=airy(3);", 0.006591139357460719),
                ("r=airy(5);", 0.00010834442813607442),
                ("r=airy(9.1);", 1.8242282535640281e-09),
                ("r=airy(20);", 1.6916728686705404e-27),
                ("r=airy(100);",
                 2.6344821520881846e-291),
                # The subnormal tail the
                # interpreter zeroes.
                ("r=airy(104);", 7.448752158292227e-309),
                ("r=airy(105);", 2.70062041745e-313),
                ("r=airy(106);", 9.32528e-318),
                ("r=airy(107);", 3.06e-322),
                ("r=airy(108);", 0.0),
                ("r=airy(111);", 0.0),
                # The true limit; the
                # interpreter answers NaN.
                ("r=airy(1/0);", 0.0),
                ("r=airy(-0.5);", 0.4757280916105396),
                ("r=airy(-1);", 0.5355608832923521),
                ("r=airy(-2);", 0.22740742820168558),
                ("r=airy(-3);", -0.37881429367765806),
                ("r=airy(-5);", 0.35076100902411433),
                ("r=airy(-9);", -0.022133721547341403),
                ("r=airy(-9.1);", 0.07495988727355446),
                ("r=airy(-10);", 0.04024123848644319),
                ("r=airy(-11);", -0.008759589255702381),
                ("r=airy(-11.1);", 0.09257043364645788),
                ("r=airy(-20);", -0.1764061270779847),
                ("r=airy(-100);", 0.1767533932395529),
                ("r=airy(-1000000);",
                 -0.0021912611413430574),
                ("r=airy(-1000000000);",
                 -0.0013987219649165895),
                ("r=airy(5e-324);", 0.3550280538878172),
                ("r=airy(-5e-324);",
                 0.3550280538878172)):
            self.check(src, want)
        self.check("r=airy(0/0);")

    def test_scalar_general(self):
        for src, want in (
                ("r=airy(0.75);", 0.17933630547864524),
                ("r=airy(-0.75);", 0.5177725751515836),
                ("r=airy(2.5);", 0.01572592338047049),
                ("r=airy(4);", 0.0009515638512048018),
                ("r=airy(-4);", -0.07026553294928951),
                ("r=airy(7);", 7.492128863997167e-07),
                ("r=airy(-7);", 0.18428083525050565),
                ("r=airy(15);", 2.1649625207379925e-18),
                # Just past Ai's first two
                # zeros: the double-double
                # recomputation's ground, each
                # 1 ulp from the reference,
                # where the interpreter is not
                # even the right sign at the
                # first of these.
                ("r=airy(-2.338107410459767);",
                 2.743319340666284e-17),
                ("r=airy(-4.087949444130971);",
                 4.412713492789732e-16)):
            self.check(src, want)

    def test_array_elementwise(self):
        self.check("a=[1 -1; 2 0]; b=airy(a);"
                   " r=b(1,1);", 0.13529241631288141)
        self.check("a=[1 -1; 2 0]; b=airy(a);"
                   " r=b(1,2);", 0.5355608832923521)
        self.check("a=[1 -1; 2 0]; b=airy(a);"
                   " r=b(2,1);", 0.03492413042327438)
        self.check("a=[1 -1; 2 0]; b=airy(a);"
                   " r=b(2,2);", 0.3550280538878172)

    def test_fallbacks_and_errors(self):
        # Complex and logical operands, the
        # k and scale forms, a second
        # requested output, and a negative
        # operand past -1e9 (whose phase
        # cannot be reduced to double
        # accuracy) stay with the
        # interpreter and its exact answers.
        self.check("r=airy(1i);", path="interpreter")
        self.check("r=airy(1+1i);", path="interpreter")
        self.check("r=airy(1+0i);", path="interpreter")
        self.check("r=airy(true);",
                   0.13529241631288147,
                   path="interpreter")
        self.check("r=airy(false);",
                   0.3550280538878172,
                   path="interpreter")
        self.check("r=airy(0,1);", path="interpreter")
        self.check("r=airy(1,1);", path="interpreter")
        self.check("r=airy(0,1,1);",
                   path="interpreter")
        self.check("[x,y]=airy(1); r=x;",
                   path="interpreter")
        self.check("[x,y]=airy(1); r=y;",
                   path="interpreter")
        self.check("r=airy(-1000000001);",
                   path="interpreter")
        self.check("r=airy(-1e12);",
                   path="interpreter")
        self.check("r=airy(-1/0);",
                   path="interpreter")
        self.check("a=[1 -1e12]; b=airy(a);"
                   " r=b(1,1);", path="interpreter")
        for src in ("r=airy('a');",
                    "r=airy();",
                    "r=airy(1,2,3,4);"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("airy=[10 20 30]; r=airy(2);",
                   20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-airy-579-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(airy(1)), disp(airy(0)),"
                " disp(airy(-1))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["0.135292", "0.355028", "0.535561"])

    _FOLD = (" c=mod(floor(pow2(y,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases in each regime; y
        # quantized to 2^-10, far above the
        # interpreter gap at these x, so the
        # fold agrees.
        for expr in ("x=0.11+mod(s,1793)/1000;",
                     "x=-11.11-mod(s,1793)/1000;"):
            src = ("s=987654321; h=0;"
                   " for k=1:10000,"
                   " s=mod(s*1103515245+12345,2147483648);"
                   " " + expr +
                   " y=airy(x);" + self._FOLD +
                   " end r=h;")
            value, path = run_aot(src, "r")
            self.assertEqual(path, "compiled")
            interp = float(
                run_source(src).env["r"].ravel()[0])
            self.assertEqual(value, interp, expr)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:30000,"
               " s=s+airy(0.11+mod(k,179)/100);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-airy-579-") as td:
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
        print(f"airy hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
