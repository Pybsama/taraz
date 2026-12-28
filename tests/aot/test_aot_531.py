#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for asech and acsch (step 531).

MathWorks' inverse hyperbolic secant and
cosecant: asech(x) = acosh(1/x) and acsch(x) =
asinh(1/x), elementwise, real and complex inputs,
introduced before R2006a. The interpreter already
had both as np.arccosh(1.0/x) and np.arcsinh(1.0/x),
so this step adds no builtin and no ext_aot531.py;
the compiled forms are taraz_asech and taraz_acsch,
the same reciprocal over libm acosh and asinh, as
acoth (step 527) is over atanh. asech promotes to
complex wherever x < 0 or x > 1 (asech(-0.5) is
1.3169578969248166 + 3.141592653589793i, asech(2)
is 1.0471975511965976i, asech(Inf) is
1.5707963267948966i), so taraz_asech sits behind a
domain check falling back through
taraz_domain_fail and the interpreter's exact
complex value stands -- including an array where a
NaN element suppresses promotion and the
off-domain element stays a real NaN, since the
whole program falls back. On [0, 1] asech(0) = Inf
and asech(1) = +0, exact in both paths, NaN NaN.
acsch answers real for every real x, so
taraz_acsch needs no domain check: acsch(+-0) =
+-Inf, acsch(+-Inf) = +-0, NaN NaN, odd symmetry
bit-exact. Complex, logical, string and
wrong-arity forms stay with the interpreter and
its exact answers and errors.
Catalogued on this machine, seeded 53111, 301,045
points each (asech: 100,000 uniform (0, 1],
60,000 near 1 as 1 - log-uniform [1e-16, 1e-3],
60,000 log-uniform [1e-300, 1e-3] near 0, 40,000
uniform [0.5, 1], 40,000 log-uniform [1e-3, 1] and
1,045 nextafter neighbours; acsch: 100,000 signed
uniform magnitude [0, 10], 50,000 [0, 1000],
60,000 signed log-uniform [1e-300, 1e-3], 40,000
[1e3, 1e15], 30,000 [1e15, 1e300], 20,000 signed
uniform magnitude [0.5, 2] and 1,045 neighbours):
asech compiled against interpreter differing on
44,251 points by at most 2 ulp, no NaN, sign, Inf
or zero-sign mismatch; against mpmath at 60 digits
the shared reciprocal defects dominate both paths
alike -- near x = 1 forming 1/x first rounds the
acosh argument and its slope 1/sqrt(y^2-1)
amplifies that rounding without bound (band
(0.99, 1] reaches 1.87e15 ulp in both paths,
differing on 60,975 compiled and 60,980
interpreter of 62,047), and on 27 subnormal points
1/x overflows so both paths answer Inf where the
true asech is finite (asech(5e-324) is
745.1332191019412); outside those bands both are
within 28 ulp of mpmath. acsch compiled against
interpreter differing on 53,803 of 301,045 by at
most 2 ulp; against mpmath at most 2 ulp in both
paths (differing on 71,674 compiled and 46,027
interpreter: the compiled form is the slightly
less accurate of the two, recorded not hidden);
the odd symmetry is bit-exact on all 151,502
positive sweep points. The compiled forms in the
sweep were the libm reciprocal forms themselves,
built with cc -O2 -lm, not rewrites of them.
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
class TestAotAsechAcsch_531(unittest.TestCase):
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
                ("r=asech(0);", math.inf),
                ("r=asech(1);", 0.0),
                ("r=acsch(0);", math.inf),
                ("r=acsch(-0);", -math.inf),
                ("r=acsch(1/0);", 0.0),
                ("r=acsch(-1/0);", -0.0),
                ("r=acsch(1);", 0.881373587019543),
                ("r=acsch(-1);", -0.881373587019543),
                ("r=acsch(2);", 0.48121182505960347),
                ("r=acsch(-2);", -0.48121182505960347),
                ("r=asech(0.5);", 1.3169578969248168)):
            self.check(src, want)
        self.check("r=asech(0/0);")
        self.check("r=acsch(0/0);")

    def test_scalar_general(self):
        for x in ("0.9999999", "0.99", "0.9", "0.75",
                  "0.25", "0.1", "0.01", "1e-10",
                  "1e-100", "1e-300"):
            self.check_ulp(f"r=asech({x});")
        for x in ("0.001", "-0.001", "0.5", "-0.5",
                  "1.5", "-1.5", "3.7", "-3.7",
                  "10.25", "-10.75", "123.456",
                  "-123.456", "1e15", "-1e15",
                  "1e100", "-1e100", "1e-100",
                  "-1e-100"):
            self.check_ulp(f"r=acsch({x});")
        # Odd symmetry, bit-exact in the compiled
        # form (the reciprocal's and asinh's own).
        pos, _ = run_aot("r=acsch(3.7);", "r")
        neg, _ = run_aot("r=acsch(-3.7);", "r")
        self.assertEqual(bits(neg), bits(-pos))

    def test_array_elementwise(self):
        self.check("a=[0 1; 0.5 0.25]; b=asech(a);"
                   " r=b(1,1);", math.inf)
        self.check("a=[0 1; 0.5 0.25]; b=asech(a);"
                   " r=b(1,2);", 0.0)
        self.check_ulp("a=[0 1; 0.5 0.25]; b=asech(a);"
                       " r=b(2,1);")
        self.check("a=[1 -1; 2 -2]; b=acsch(a);"
                   " r=b(1,1);", 0.881373587019543)
        self.check("a=[1 -1; 2 -2]; b=acsch(a);"
                   " r=b(2,2);", -0.48121182505960347)
        self.check_ulp("a=[3.7 -3.7]; b=acsch(a);"
                       " r=b(2);")

    def test_fallbacks_and_errors(self):
        # x < 0 or x > 1 is complex in the
        # interpreter, so the whole program falls
        # back and its exact complex value stands.
        for src, want in (
                ("r=asech(-0.5);",
                 complex(1.3169578969248166,
                         3.141592653589793)),
                ("r=asech(2);",
                 complex(0.0, 1.0471975511965976)),
                ("r=asech(1/0);",
                 complex(0.0, 1.5707963267948966)),
                ("r=asech(1+1i);", None),
                ("r=acsch(1+1i);", None)):
            value, path = run_aot(src, "r")
            self.assertEqual(path, "interpreter", src)
            if want is not None:
                self.assertEqual(complex(value), want, src)
        # An off-domain element sends the whole
        # array program back, NaN neighbour or not.
        value, path = run_aot(
            "a=[0.5 2]; b=asech(a); r=b(2);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(
            complex(value),
            complex(0.0, 1.0471975511965976))
        self.check("r=asech(true);", 0.0,
                   path="interpreter")
        self.check("r=acsch(true);", 0.881373587019543,
                   path="interpreter")
        self.check("asech=[10 20 30]; r=asech(2);", 20.0)
        self.check("acsch=[10 20 30]; r=acsch(2);", 20.0)
        for src in ("r=asech('a');",
                    "r=acsch('a');",
                    "r=asech();",
                    "r=acsch();",
                    "r=asech(1,2);",
                    "r=acsch(1,2);",
                    "[x,y]=asech(0.5); r=x;",
                    "[x,y]=acsch(2); r=x;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-asech-acsch-531-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(asech(0)), disp(asech(1)),"
                " disp(acsch(0)), disp(acsch(-0)),"
                " disp(acsch(1/0)), disp(asech(0/0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["Inf", "0", "Inf", "-Inf", "0", "NaN"])
            # Off-domain standalone has no interpreter
            # to fall back to: it reports and exits 1.
            out2 = os.path.join(td, "prog2")
            build_standalone("disp(asech(2))", out2)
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
        for fn, expr in (("asech", "0.05+mod(s,901)/1000"),
                         ("acsch", "0.11+mod(s,1793)/100")):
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
        for fn, expr in (("asech", "0.11+mod(k,79)/100"),
                         ("acsch", "0.13+mod(k,179)/10")):
            src = (f"s=0; for k=1:30000,"
                   f" s=s+{fn}({expr});"
                   " end r=s;")
            interp_value = float(
                run_source(src).env["r"].ravel()[0])
            with tempfile.TemporaryDirectory(
                    prefix=f"taraz-aot-{fn}-531-") as td:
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
