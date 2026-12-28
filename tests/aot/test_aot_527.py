#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for acoth (step 527).

MathWorks' inverse hyperbolic cotangent:
acoth(x) = atanh(1/x) = (1/2) ln((x+1)/(x-1)),
elementwise, real and complex inputs, introduced
before R2006a. The interpreter already had it as
np.arctanh(1.0/x) with complex promotion wherever
|x| < 1, zero included (acoth(0.5) is
0.5493061443340549 + 1.5707963267948966i,
acoth(+-0) is +-0 + 1.5707963267948966i), so this
step adds no builtin and no ext_aot527.py; the
compiled form is taraz_acoth, the same reciprocal
over libm atanh, as atanh itself already uses and
as asec (step 487) does over acos, behind a domain
check falling back through taraz_domain_fail
exactly as taraz_atanh does, and the interpreter's
exact complex value stands -- including an array
where a NaN element suppresses promotion and the
off-domain element stays a real NaN, since the
whole program falls back. On the real domain
|x| >= 1 the specials are exact in both paths:
acoth(+-1) = +-Inf, acoth(+-Inf) = +-0, NaN stays
NaN. Complex, logical, string and wrong-arity
forms stay with the interpreter and its exact
answers and errors.
Catalogued on this machine: compiled against
interpreter differing on 53,604 of 301,100 seeded
(52711) points, all unique -- 100,000 signed
uniform magnitude [1, 10], 50,000 signed uniform
magnitude [1, 1000], 60,000 signed 1 + log-uniform
[1e-16, 1e-3] near +-1, 50,000 signed log-uniform
[1e3, 1e15], 20,000 signed log-uniform
[1e15, 1e300], 20,000 signed uniform magnitude
[1, 2] and 1,100 nextafter neighbours (55 each)
of +-1 outward and +-1.5, +-2, +-10, +-100,
+-1e4, +-1e15, +-1e150, +-1e300 and
+-1.7976931348623157e308 inward -- by at most
2 ulp (NumPy arctanh against libm atanh on the
same rounded reciprocal), no NaN, sign, Inf or
zero-sign mismatch, so the guard allows 2 ulp
where it does not check bits; the odd symmetry
is bit-exact on the whole sweep. Against mpmath
at 60 digits the shared near-pole defect
dominates, in both paths alike: forming 1/x
first rounds the atanh argument and atanh's
slope 1/(1-y^2) amplifies that rounding without
bound as |x| approaches 1, so compiled and
interpreter alike stand up to 2,096,970 ulp from
the true acoth (worst at x = -1.0000000074499342),
differing on 130,067 and 123,899 points
respectively; by band |x|-1 < 1e-9 reaches
281,406 ulp, [1e-9, 1e-6) the 2,096,970 maximum,
[1e-6, 1e-3) 30,767, [1e-3, 0.01) 42,
[0.01, 0.1) 6, and past 0.1 both paths are
within 2 ulp (compiled differing on 67,560 of
237,879, interpreter on 61,381: here the compiled
form is the slightly less accurate of the two,
recorded not hidden). The log1p form
sign(x)*(1/2)*log1p(2/(|x|-1)) that would keep
the pole exact measured at most 1 ulp from
mpmath over the whole sweep (differing on 51,098
points) and was rejected: compiling must not
change a program's behaviour against the
interpreter, from which it stands the same
2,096,970 ulp. The far tail is near-exact in
both paths: of 20,386 points with |x| >= 1e15
the compiled form differs from mpmath on 14 and
the interpreter on 27, each by at most 1 ulp,
and on the 110 subnormal-result points beside
+-1.7976931348623157e308 both differ on 14 by at
most 1 subnormal ulp. The compiled form in the
sweep was taraz_acoth itself, extracted from
_C_HELPERS and built with cc -O2 -lm, not a
rewrite of it.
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
class TestAotAcoth_527(unittest.TestCase):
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
                ("r=acoth(1);", math.inf),
                ("r=acoth(-1);", -math.inf),
                ("r=acoth(1/0);", 0.0),
                ("r=acoth(-1/0);", -0.0),
                ("r=acoth(2);", 0.5493061443340549),
                ("r=acoth(-2);", -0.5493061443340549),
                ("r=acoth(10);", 0.10033534773107558),
                ("r=acoth(-10);", -0.10033534773107558),
                ("r=acoth(1e300);", 1e-300),
                ("r=acoth(-1e300);", -1e-300),
                ("r=acoth(1.7976931348623157e308);",
                 5.562684646268003e-309),
                ("r=acoth(-1.7976931348623157e308);",
                 -5.562684646268003e-309)):
            self.check(src, want)
        self.check("r=acoth(0/0);")

    def test_scalar_general(self):
        for x in ("1.0000001", "-1.0000001",
                  "1.01", "-1.01", "1.1", "-1.1",
                  "1.5", "-1.5", "2.5", "-2.5",
                  "3.7", "-3.7", "10.25", "-10.75",
                  "123.456", "-123.456",
                  "1e15", "-1e15",
                  "1e100", "-1e100"):
            self.check_ulp(f"r=acoth({x});")
        # Odd symmetry, bit-exact in the compiled
        # form (the reciprocal's and atanh's own).
        pos, _ = run_aot("r=acoth(3.7);", "r")
        neg, _ = run_aot("r=acoth(-3.7);", "r")
        self.assertEqual(bits(neg), bits(-pos))

    def test_array_elementwise(self):
        self.check("a=[1 2; -2 -1]; b=acoth(a);"
                   " r=b(1,1);", math.inf)
        self.check("a=[1 2; -2 -1]; b=acoth(a);"
                   " r=b(2,2);", -math.inf)
        self.check_ulp("a=[1 2; -2 -1]; b=acoth(a);"
                       " r=b(1,2);")
        self.check_ulp("a=[3.7 -3.7]; b=acoth(a);"
                       " r=b(2);")
        self.check("a=[10 -10]; b=acoth(a); r=b(1);",
                   0.10033534773107558)
        self.check("a=[10 -10]; b=acoth(a); r=b(2);",
                   -0.10033534773107558)

    def test_fallbacks_and_errors(self):
        # |x| < 1 is complex in the interpreter, so
        # the whole program falls back and its exact
        # complex value stands.
        for src, want in (
                ("r=acoth(0.5);",
                 complex(0.5493061443340549,
                         1.5707963267948966)),
                ("r=acoth(-0.5);",
                 complex(-0.5493061443340549,
                         1.5707963267948966)),
                ("r=acoth(1+1i);",
                 complex(0.40235947810852507,
                         -0.5535743588970452))):
            value, path = run_aot(src, "r")
            self.assertEqual(path, "interpreter", src)
            self.assertEqual(complex(value), want, src)
        value, path = run_aot("r=acoth(0);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(complex(value),
                         complex(0.0, 1.5707963267948966))
        self.assertEqual(math.copysign(1.0, value.real),
                         1.0)
        value, path = run_aot("r=acoth(-0);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(complex(value),
                         complex(0.0, 1.5707963267948966))
        self.assertEqual(math.copysign(1.0, value.real),
                         -1.0)
        # An off-domain element sends the whole
        # array program back, NaN neighbour or not.
        value, path = run_aot(
            "a=[2 0.5]; b=acoth(a); r=b(2);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(
            complex(value),
            complex(0.5493061443340549,
                    1.5707963267948966))
        self.check("r=acoth(true);", math.inf,
                   path="interpreter")
        value, path = run_aot("r=acoth(false);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(complex(value),
                         complex(0.0, 1.5707963267948966))
        self.check("acoth=[10 20 30]; r=acoth(2);", 20.0)
        for src in ("r=acoth('a');",
                    "r=acoth();",
                    "r=acoth(1,2);",
                    "[x,y]=acoth(2); r=x;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-acoth-527-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(acoth(1)), disp(acoth(-1)),"
                " disp(acoth(1/0)), disp(acoth(-1/0)),"
                " disp(acoth(0/0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                # disp prints -0 as 0; the corner
                # test above pins the sign bit itself.
                ["Inf", "-Inf", "0", "0", "NaN"])
            # Off-domain standalone has no interpreter
            # to fall back to: it reports and exits 1.
            out2 = os.path.join(td, "prog2")
            build_standalone("disp(acoth(0.5))", out2)
            run = subprocess.run([out2], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 1)
            self.assertIn("complex result", run.stderr)

    _FOLD = (" c=mod(floor(pow2(y,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases, x in [1.01, 18.93] (off the
        # pole); y = acoth(x) quantized to 2^-10; a
        # <=2 ulp gap cannot flip the floor except
        # on a boundary landing within that
        # distance, none here.
        src = ("s=987654321; h=0;"
               " for k=1:10000,"
               " s=mod(s*1103515245+12345,2147483648);"
               " x=1.01+mod(s,1793)/100;"
               " y=acoth(x);" + self._FOLD +
               " end r=h;")
        value, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertEqual(value, interp)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:30000,"
               " s=s+acoth(1.13+mod(k,179)/10);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-acoth-527-") as td:
            bin_path = compile_binary(src, "r", workdir=td)
            out = subprocess.run([bin_path],
                                 capture_output=True,
                                 text=True)
            self.assertLessEqual(
                abs(float(out.stdout.strip()) - interp_value),
                max(1.0, abs(interp_value)) * 1e-12)
            interp_times, binary_times = [], []
            for _ in range(5):
                start = time.perf_counter()
                run_source(src)
                interp_times.append(
                    (time.perf_counter() - start) * 1000.0)
                start = time.perf_counter()
                subprocess.run([bin_path],
                               capture_output=True)
                binary_times.append(
                    (time.perf_counter() - start) * 1000.0)
            interp_ms = statistics.median(interp_times)
            binary_ms = statistics.median(binary_times)
        print(f"acoth hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
