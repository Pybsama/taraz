#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for csch (step 519).

MathWorks' hyperbolic cosecant: csch(x) =
1/sinh(x) = 2/(e^x - e^-x), elementwise, real
and complex inputs, introduced before R2006a.
The interpreter already had it as 1 / np.sinh(x)
(complex included), so this step adds no builtin
and no ext_aot519.py; the compiled form is
taraz_csch, the same division over libm sinh,
as sech (step 515) does over cosh. Specials are
exact in both paths: csch(+-0) = +-Inf,
csch(+-Inf) = +-0, NaN stays NaN, subnormal
inputs answer +-Inf. Complex, logical, string
and wrong-arity forms stay with the interpreter
and its exact answers and errors.
Catalogued on this machine: compiled against
interpreter differing on 71,858 of 301,100
seeded (51911) points -- 100,000 uniform
[-10, 10], 50,000 uniform [-100, 100], 60,000
signed log-uniform [1e-16, 1], 50,000 signed
uniform [100, 760], 20,000 signed log-uniform
[1e3, 1e300], 20,000 signed log-uniform
[1e-300, 1e-1] and 1,100 nextafter neighbours
(55 each) of +-1e-16, +-0.5, +-1, +-20, +-100
and the pole-overflow, subnormal-result,
sinh-overflow and underflow thresholds near
5.562684646268003e-309, 709.090, 710.476,
745.133 and 745.826 -- by at most 4 ulp (NumPy
sinh against libm sinh), no NaN, sign or Inf
mismatch, so the guard allows 4 ulp where it
does not check bits. Against mpmath at 60
digits, outside one shared tail the compiled
form differs on 74,269 points by at most 2 ulp
and the interpreter on 90,932 by at most 3.
The shared tail: sinh overflows past |x| about
710.476, so on 2,944 sweep points with |x| in
[710.476, 745.826] both paths answer +-0 while
the true csch is still a nonzero subnormal (at
most 1,125,899,906,842,585 subnormal ulp from
the reference). The expm1 form
sign(x)*2e^-|x|/(-expm1(-2|x|)) that would
keep that tail measured at most 3 ulp from
mpmath over the whole sweep and was rejected:
compiling must not change a program's
behaviour against the interpreter. The other
tails are exact in both paths: 56 pole-overflow
points answer signed Inf as the reference does,
21,115 points with |x| past 745.826 answer the
correctly rounded signed zero, and in the
subnormal-result band 709.090 < |x| <= 710.476
(202 points) both paths stand at most 1
subnormal ulp from the reference.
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
MAX_ULP = 4


def bits(x):
    return struct.pack(">d", float(x)).hex()


def ulp_diff(a, b):
    ia = struct.unpack(">q", struct.pack(">d", float(a)))[0]
    ib = struct.unpack(">q", struct.pack(">d", float(b)))[0]
    ia = ia if ia >= 0 else -2 ** 63 - ia
    ib = ib if ib >= 0 else -2 ** 63 - ib
    return abs(ia - ib)


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotCsch_519(unittest.TestCase):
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
                ("r=csch(0);", math.inf),
                ("r=csch(-0);", -math.inf),
                ("r=csch(1/0);", 0.0),
                ("r=csch(-1/0);", -0.0),
                ("r=csch(5e-324);", math.inf),
                ("r=csch(-5e-324);", -math.inf),
                # Shared tail: sinh overflows, both
                # paths answer +-0 (catalogued above).
                ("r=csch(720);", 0.0),
                ("r=csch(-720);", -0.0),
                ("r=csch(745);", 0.0),
                ("r=csch(-745);", -0.0),
                ("r=csch(1e300);", 0.0),
                ("r=csch(-1e300);", -0.0)):
            self.check(src, want)
        self.check("r=csch(0/0);")

    def test_scalar_general(self):
        for x in ("0.1", "-0.1", "0.5", "-0.5",
                  "1", "-1", "2", "-2",
                  "3.7", "-3.7", "10.25", "-10.75",
                  "20", "-20", "100", "-100",
                  "350", "-350", "700", "-700",
                  "710", "-710", "0.333333333",
                  "-0.777777777", "123.456",
                  "-123.456", "1e-16", "-1e-16",
                  "1e-300", "-1e-300"):
            self.check_ulp(f"r=csch({x});")
        # Odd symmetry, bit-exact in the compiled
        # form (sinh's own).
        pos, _ = run_aot("r=csch(3.7);", "r")
        neg, _ = run_aot("r=csch(-3.7);", "r")
        self.assertEqual(bits(neg), bits(-pos))

    def test_array_elementwise(self):
        self.check("a=[0 1; 2 3]; b=csch(a);"
                   " r=b(1,1);", math.inf)
        self.check_ulp("a=[0 1; 2 3]; b=csch(a);"
                       " r=b(2,2);")
        self.check_ulp("a=[3.7 -3.7]; b=csch(a);"
                       " r=b(2);")
        self.check("a=[720 -720]; b=csch(a); r=b(1);",
                   0.0)
        self.check("a=[720 -720]; b=csch(a); r=b(2);",
                   -0.0)

    def test_fallbacks_and_errors(self):
        value, path = run_aot("r=csch(1+1i);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(
            complex(value),
            complex(0.30393100162842646,
                    -0.6215180171704284))
        value, path = run_aot("r=csch(0+1i);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(complex(value),
                         complex(0.0,
                                 -1.1883951057781212))
        self.check("r=csch(false);", math.inf,
                   path="interpreter")
        value, path = run_aot("r=csch(true);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(
            bits(value), bits(0.8509181282393216))
        self.check("csch=[10 20 30]; r=csch(2);", 20.0)
        for src in ("r=csch('a');",
                    "r=csch();",
                    "r=csch(1,2);",
                    "[x,y]=csch(1); r=x;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-csch-519-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(csch(0)), disp(csch(-0)),"
                " disp(csch(1/0)), disp(csch(-1/0)),"
                " disp(csch(720)), disp(csch(-720)),"
                " disp(csch(0/0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            # disp prints -0 as 0 in the standalone
            # binary (generic formatting); the signed
            # zero bits themselves are checked in
            # test_exact_corners.
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["Inf", "-Inf", "0", "0", "0", "0",
                 "NaN"])

    _FOLD = (" c=mod(floor(pow2(y,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases, x in [0.01, 17.93] (off the
        # pole); y = csch(x) quantized to 2^-10; a
        # <=4 ulp gap cannot flip the floor except
        # on a boundary landing within that
        # distance, none here.
        src = ("s=987654321; h=0;"
               " for k=1:10000,"
               " s=mod(s*1103515245+12345,2147483648);"
               " x=0.01+mod(s,1793)/100;"
               " y=csch(x);" + self._FOLD +
               " end r=h;")
        value, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertEqual(value, interp)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:10000,"
               " s=s+csch(0.13+mod(k,179)/10);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-csch-519-") as td:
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
        print(f"csch hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
