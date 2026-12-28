#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for fresnelc/fresnels (step 571).

MathWorks' Fresnel integrals
fresnelc(x) = C(x) = integral_0^x
cos(pi t^2/2) dt and fresnels(x) = S(x) =
integral_0^x sin(pi t^2/2) dt are
elementwise and odd on the real line, 0.5
at +Inf. The interpreter already had them
as scipy.special.fresnel's two outputs,
complex included, so this step adds no
builtin and no ext_aot571.py; only the
single-argument real forms compile, as
taraz_fresnelc/taraz_fresnels over one
shared taraz_fresnel. A complex or logical
operand, a string, a wrong arity and a
second requested output stay with the
interpreter and its exact answers and
errors. libm has no Fresnel integral: the
compiled form is two long-double regimes
rounded once at the end -- for |x| <= 2
the Taylor series (C: sum (-1)^k
(pi/2)^(2k) x^(4k+1) / ((2k)! (4k+1));
S: sum (-1)^k (pi/2)^(2k+1) x^(4k+3) /
((2k+1)! (4k+3))) with Kahan summation,
tail dropped under 1e-25, its terms
cancelling about 100-fold at |x| = 2;
past 2 the incomplete-gamma continued
fraction at w = -i pi x^2/2 -- C + iS =
(1+i)/2 (1 - erfc(z)), z = sqrt(pi) x
(1-i)/2, erfc(z) = Gamma(1/2, w)/
sqrt(pi) -- run as a complex modified
Lentz in long double, about 40 factors at
|x| = 2 and fewer past it. The phase
exp(i pi x^2/2) is formed from x^2
reduced modulo 4 exactly (Dekker split
of the double x, each product exact in
long double, fmodl by 4 exact), never
from the raw square; past |x| = 1e17 the
correction, under 2/(pi |x|) < 6.4e-18,
cannot move the correctly rounded 0.5.
Specials exact in both paths: C(+-0) and
S(+-0) are +0 (the interpreter's
sign-of-zero answer kept, -0 mapping to
+0 as scipy's fresnel does), C(+-Inf) and
S(+-Inf) are +-0.5, C(+-5e-324) is
+-5e-324, S(+-5e-324) is +-0, and a NaN
input keeps its sign, as scipy's does.
Catalogued on this machine, the compiled
helper itself extracted from aot.py and
built with cc -O2 -lm, 301,100 seeded
points (seed 57111: 80,000 uniform
[-3, 3], 60,000 uniform [-10, 10], 40,000
signed uniform [1.5, 4], 40,000 signed
log-uniform [1e-8, 1e8], 30,000 signed
log-uniform [1e-323.3, 1e-8], 30,000
signed log-uniform [1e8, 10^308.2],
20,000 signed uniform [1.9, 2.1] across
the regime boundary and 1,100 nextafter
neighbours of 0, -0, 5e-324, -5e-324,
0.5, 1, 2, 5, 10, 100 and 1e308), against
mpmath at 60 digits (fresnelc/fresnels to
|x| = 30, the asymptotic tail series in
mpmath past it, validated against the
direct form at 30, 50 and 100, and the
exact 0.5 past 1e17): compiled C differs
from the reference on 163 points and
compiled S on 212, by at most 1 ulp
everywhere, the subnormal-result bands
included (1,822 C points, 0 differ; 516 S
points, 1 differs by 1 ulp), while the
interpreter differs on 138,794 C points
by up to 87,158,977 ulp and on 148,310 S
points by up to 91,847,732 ulp, and
answers NaN on 15,650 points where the
reference and the compiled form are
+-0.5. Three interpreter defects stand
catalogued, the compiled form exact:
scipy's fresnel returns NaN past |x|
about 7.56e153 (fresnelc(1e308) is NaN in
the interpreter, 0.5 compiled); its phase
is formed from the raw square, so
large-|x| accuracy collapses
(fresnelc(1e6) = 0.4999999999570739
against the reference 0.5, fresnelc(1e8)
= 0.49999999741215284 against 0.5,
fresnels(1e8) = 0.50000000185342 against
0.49999999681690116); and even on
|x| <= 10 it differs on 120,719 of
253,398 C points by up to 19 ulp and
130,361 S points by up to 18 ulp
(fresnelc(0.1), fresnelc(1), fresnelc(3),
fresnels(0.1), fresnels(0.5), fresnels(1),
fresnels(3) and fresnels(5) each 1 ulp
off on the interpreter side, exact
compiled). No reference-Inf point arises;
no NaN, Inf, sign or zero-sign mismatch
anywhere in the compiled sweep. Compiled
against the interpreter, NaN points
excluded, differs on 138,802 C points by
up to 87,158,977 ulp and 148,328 S points
by up to 91,847,732 ulp. Here the
compiled form is the more accurate of the
two, recorded not hidden. The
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
class TestAotFresnel_571(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        if expected is not None:
            # Correctly rounded reference value
            # (or, on the interpreter path, the
            # interpreter's exact answer); the
            # interpreter itself can be far off
            # at large |x| (docstring), so no
            # ulp comparison against it here.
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
                ulp_diff(value, float(interp)), 8, src)
        return value

    def test_exact_corners(self):
        # Correctly rounded reference values.
        for src, want in (
                ("r=fresnelc(0.1);", 0.09999753262708508),
                ("r=fresnels(0.1);", 0.0005235895476122107),
                ("r=fresnelc(0.5);", 0.4923442258714464),
                ("r=fresnels(0.5);", 0.06473243285999927),
                ("r=fresnelc(1);", 0.7798934003768229),
                ("r=fresnels(1);", 0.43825914739035476),
                ("r=fresnelc(-1);", -0.7798934003768229),
                ("r=fresnels(-1);", -0.43825914739035476),
                ("r=fresnelc(2);", 0.48825340607534073),
                ("r=fresnels(2);", 0.34341567836369824),
                ("r=fresnelc(2.5);", 0.45741300964177706),
                ("r=fresnels(2.5);", 0.6191817558195929),
                ("r=fresnelc(3);", 0.6057207892976856),
                ("r=fresnels(3);", 0.496312998967375),
                ("r=fresnelc(5);", 0.5636311887040122),
                ("r=fresnels(5);", 0.49919138191711687),
                ("r=fresnelc(10);", 0.49989869420551575),
                ("r=fresnels(10);", 0.46816997858488224),
                ("r=fresnelc(100);", 0.4999998986788179),
                ("r=fresnels(100);", 0.49681690114783755),
                ("r=fresnelc(1000);", 0.4999999998986788),
                ("r=fresnels(1000);", 0.4996816901138163),
                ("r=fresnelc(1e6);", 0.5),
                ("r=fresnels(1e6);", 0.49999968169011383),
                ("r=fresnelc(1e8);", 0.5),
                ("r=fresnels(1e8);", 0.49999999681690116),
                ("r=fresnelc(1e16);", 0.5),
                ("r=fresnels(1e16);", 0.49999999999999994),
                ("r=fresnelc(1e308);", 0.5),
                ("r=fresnels(-1e308);", -0.5),
                ("r=fresnelc(5e-324);", 5e-324),
                ("r=fresnelc(-5e-324);", -5e-324),
                ("r=fresnels(5e-324);", 0.0),
                ("r=fresnels(-5e-324);", -0.0),
                ("r=fresnelc(0);", 0.0),
                ("r=fresnels(0);", 0.0),
                # The interpreter maps -0 to +0;
                # the compiled form keeps that.
                ("r=fresnelc(-0);", 0.0),
                ("r=fresnels(-0);", 0.0),
                ("r=fresnelc(1/0);", 0.5),
                ("r=fresnelc(-1/0);", -0.5),
                ("r=fresnels(1/0);", 0.5),
                ("r=fresnels(-1/0);", -0.5)):
            self.check(src, want)
        self.check("r=fresnelc(0/0);")
        self.check("r=fresnels(0/0);")

    def test_scalar_general(self):
        for src, want in (
                ("r=fresnelc(0.001);", 0.0009999999999997533),
                ("r=fresnels(0.001);", 5.235987755982066e-10),
                ("r=fresnelc(0.25);", 0.2497591503565432),
                ("r=fresnels(0.25);", 0.008175600235777757),
                ("r=fresnelc(1.5);", 0.4452611760398215),
                ("r=fresnels(1.5);", 0.6975049600820931),
                ("r=fresnelc(4);", 0.4984260330381776),
                ("r=fresnels(4);", 0.42051575424692844),
                ("r=fresnelc(15);", 0.5212205316743734),
                ("r=fresnels(15);", 0.49996997980970276),
                ("r=fresnelc(-3);", -0.6057207892976856),
                ("r=fresnels(-20);", -0.4840845359259539)):
            self.check(src, want)

    def test_array_elementwise(self):
        self.check("a=[1 -0.5; 2 0]; b=fresnelc(a);"
                   " r=b(1,1);", 0.7798934003768229)
        self.check("a=[1 -0.5; 2 0]; b=fresnelc(a);"
                   " r=b(1,2);", -0.4923442258714464)
        self.check("a=[1 -0.5; 2 0]; b=fresnels(a);"
                   " r=b(2,1);", 0.34341567836369824)
        self.check("a=[1 -0.5; 2 0]; b=fresnels(a);"
                   " r=b(2,2);", 0.0)

    def test_fallbacks_and_errors(self):
        # Complex and logical operands stay with
        # the interpreter and its exact answers.
        self.check("r=fresnelc(1i);", path="interpreter")
        self.check("r=fresnels(1+1i);", path="interpreter")
        self.check("r=fresnelc(1+0i);", path="interpreter")
        self.check("r=fresnelc(true);", 0.779893400376823,
                   path="interpreter")
        self.check("r=fresnels(true);", 0.4382591473903547,
                   path="interpreter")
        self.check("r=fresnelc(false);", 0.0,
                   path="interpreter")
        self.check("r=fresnels(false);", 0.0,
                   path="interpreter")
        for src in ("r=fresnelc('a');",
                    "r=fresnels('a');",
                    "r=fresnelc();",
                    "r=fresnels();",
                    "r=fresnelc(1,2);",
                    "r=fresnels(1,2);",
                    "[x,y]=fresnelc(1); r=x;",
                    "[x,y]=fresnels(1); r=x;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("fresnelc=[10 20 30]; r=fresnelc(2);",
                   20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-fresnel-571-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(fresnelc(0)), disp(fresnelc(1)),"
                " disp(fresnels(1)), disp(fresnelc(-1))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["0", "0.779893", "0.438259", "-0.779893"])

    _FOLD = (" c=mod(floor(pow2(y,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases each side of zero for
        # each function; y quantized to 2^-10,
        # far above the interpreter gap at
        # these |x|, so the fold agrees.
        for fn in ("fresnelc", "fresnels"):
            for expr in ("x=0.11+mod(s,1793)/1000;",
                         "x=-0.11-mod(s,1793)/1000;"):
                src = ("s=987654321; h=0;"
                       " for k=1:10000,"
                       " s=mod(s*1103515245+12345,2147483648);"
                       " " + expr +
                       f" y={fn}(x);" + self._FOLD +
                       " end r=h;")
                value, path = run_aot(src, "r")
                self.assertEqual(path, "compiled")
                interp = float(
                    run_source(src).env["r"].ravel()[0])
                self.assertEqual(value, interp,
                                 fn + " " + expr)

    def test_hot_loop_timing(self):
        for fn in ("fresnelc", "fresnels"):
            src = ("s=0; for k=1:30000,"
                   f" s=s+{fn}(0.11+mod(k,179)/100);"
                   " end r=s;")
            interp_value = float(
                run_source(src).env["r"].ravel()[0])
            with tempfile.TemporaryDirectory(
                    prefix="taraz-aot-fresnel-571-") as td:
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
