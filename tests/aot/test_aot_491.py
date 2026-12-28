#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for asecd/acscd in the AOT subset (step 491).

Neither was compiled before this step (asec/acsc,
step 487, already were). The scalar forms now compile
as taraz_asecd / taraz_acscd (acos(1.0/x) /
asin(1.0/x) times the step-415 hex constant 180/pi,
libm acos/asin as acosd/asind already use) and the
elementwise-array forms with them; the interpreter
is np.arccos(1/x) / np.arcsin(1/x) times (180/pi)
with complex promotion, so |x| < 1 (zero included)
is a complex result and the compiled form exits with
the domain fallback there, the interpreter's exact
complex value standing. Catalogued NOT bit-exact,
same standing as asec/acsc (<=2 ulp) and cot (<=4):
on the same 301,100 seeded (49111) points as step
487's distribution, asecd differs on 68,965 points
by at most 2 ulp and acscd on 35,883 by at most
4 ulp; no NaN mismatch. Exact corners (+-1, +-Inf,
NaN, asecd(+-1e300) = 90) are bit-exact:
asecd(1) = 0, asecd(-1) = 180, asecd(+-Inf) = 90,
acscd(1) = 90, acscd(-1) = -90, acscd(+Inf) = +0,
acscd(-Inf) = -0; asecd(2) compiles to
60.00000000000001 against the interpreter's
59.99999999999999. Complex/logical/string/arity
forms and the |x| < 1 complex domain stay with the
interpreter. acotd is deliberately NOT compiled:
the interpreter defect catalogued here (atan2d(1, 1/x),
acotd(0) = 0 and acotd(Inf) = 90 against the documented
90 and 0) was fixed by step 497 to atand(1/x), range
[-90, 90], per the MathWorks acotd page; compiling it
remains AOT-lane work (documented values pinned below).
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
class TestAotAsecdAcscd_491(unittest.TestCase):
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
        else:
            self.assertLessEqual(ulp_diff(value, interp),
                                 max_ulp, src)
        return value

    def test_exact_corners(self):
        self.check("r=asecd(1);", 0.0)
        self.check("r=asecd(-1);", 180.0)
        self.check("r=asecd(1/0);", 90.0)
        self.check("r=asecd(-1/0);", 90.0)
        self.check("r=asecd(0/0);")
        self.check("r=asecd(1e300);", 90.0)
        self.check("r=asecd(-1e300);", 90.0)
        self.check("r=acscd(1);", 90.0)
        self.check("r=acscd(-1);", -90.0)
        self.check("r=acscd(1/0);", 0.0)
        self.check("r=acscd(-1/0);", -0.0)
        self.check("r=acscd(0/0);")
        self.check_ulp("r=acscd(1e300);")
        self.check_ulp("r=acscd(-1e300);")
        # Catalogued ulp corners.
        self.check_ulp("r=asecd(2);")
        self.check_ulp("r=asecd(-2);")
        self.check_ulp("r=acscd(2);")
        self.check_ulp("r=acscd(-2);")
        self.check_ulp("r=asecd(3);")
        self.check_ulp("r=acscd(3);")
        # Interpreter defect fixed step 497 (still not
        # compiled): acotd(0) = 90 and acotd(Inf) = 0,
        # documented atand(1/x) on [-90, 90].
        self.assertEqual(
            float(run_source("r=acotd(0);").env["r"]
                  .ravel()[0]), 90.0)
        self.assertEqual(
            float(run_source("r=acotd(1/0);").env["r"]
                  .ravel()[0]), 0.0)

    def test_scalar_general(self):
        for name in ("asecd", "acscd"):
            for x in ("1.000001", "-1.000001", "1.1",
                      "-1.1", "1.23456789", "-2.3456789",
                      "4.5", "-4.5", "100.5", "-100.5",
                      "123456789.123", "1e15", "-1e15",
                      "1e300", "-1e300"):
                self.check_ulp(f"r={name}({x});")

    def test_array_elementwise(self):
        self.check("a=[1 -1; 2 -2]; b=asecd(a); r=b(1,2);",
                   180.0)
        self.check_ulp("a=[1 -1; 2 -2]; b=asecd(a); r=b(2,1);")
        self.check("a=[1 -1; 2 -2]; b=acscd(a); r=b(1,2);",
                   -90.0)
        self.check_ulp("a=[1 -1; 2 -2]; b=acscd(a); r=b(2,2);")
        self.check_ulp("a=[1.5 -1.5]; b=acscd(a); r=b(2);")
        value, path = run_aot(
            "a=[2 0.5]; b=asecd(a); r=b(2);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(value,
                         complex(0.0, -75.4561292902169))

    def test_fallbacks_and_errors(self):
        for src, expected in (
                ("r=asecd(0.5);",
                 complex(0.0, -75.4561292902169)),
                ("r=asecd(-0.5);",
                 complex(180.0, -75.4561292902169)),
                ("r=acscd(0.5);",
                 complex(90.0, 75.4561292902169)),
                ("r=acscd(-0.5);",
                 complex(-90.0, 75.4561292902169)),
                ("r=asecd(1+1i);",
                 complex(64.08635381350614,
                         30.40329097482186)),
                ("r=acscd(1+1i);",
                 complex(25.913646186493875,
                         -30.40329097482186))):
            value, path = run_aot(src, "r")
            self.assertEqual(path, "interpreter", src)
            self.assertEqual(complex(value), expected, src)
        # Zero: interpreter answers NaN -+ Inf*i; the
        # fallback must stand, whatever its exact form.
        for src in ("r=asecd(0);", "r=asecd(-0);",
                    "r=acscd(0);", "r=acscd(-0);",
                    "r=asecd(false);", "r=acscd(false);"):
            value, path = run_aot(src, "r")
            self.assertEqual(path, "interpreter", src)
            interp = run_source(src).env["r"].ravel()[0]
            self.assertEqual(complex(value).imag,
                             complex(interp).imag, src)
        self.check("r=asecd(true);", 0.0,
                   path="interpreter")
        self.check("r=acscd(true);", 90.0,
                   path="interpreter")
        self.check("asecd=[10 20 30]; r=asecd(2);", 20.0)
        self.check("acscd=[10 20 30]; r=acscd(3);", 30.0)
        for src in ("r=asecd('a');", "r=asecd();",
                    "r=asecd(1,2);", "[x,y]=asecd(2); r=x;",
                    "r=acscd('a');", "r=acscd();",
                    "r=acscd(1,2);", "[x,y]=acscd(2); r=x;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-asecd-acscd-491-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(asecd(1)), disp(asecd(-1)),"
                " disp(acscd(1)), disp(acscd(-1/0)),"
                " disp(asecd(0/0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["0", "180", "90", "0", "NaN"])
            out2 = os.path.join(td, "prog2")
            build_standalone("disp(asecd(0.5))", out2)
            run = subprocess.run([out2], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 1)
            self.assertIn("complex result", run.stderr)

    _FOLD = (" c=mod(floor(pow2(y,20)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 30,000 cases per function: x in [1.5, 3.5),
        # y quantized to 2^-20; a <=2 ulp gap cannot
        # flip the floor except on a boundary landing
        # within that distance, none in these batches.
        for name in ("asecd", "acscd"):
            src = ("s=987654321; h=0;"
                   " for k=1:30000,"
                   " s=mod(s*1103515245+12345,2147483648);"
                   " x=1.5+mod(s,200000)/100000;"
                   f" y={name}(x);" + self._FOLD +
                   " end r=h;")
            value, path = run_aot(src, "r")
            self.assertEqual(path, "compiled", name)
            interp = float(
                run_source(src).env["r"].ravel()[0])
            self.assertEqual(value, interp, name)

    def test_hot_loop_timing(self):
        for name in ("asecd", "acscd"):
            src = ("s=0; for k=1:30000,"
                   f" s=s+{name}(1.1+mod(k,179)/50);"
                   " end r=s;")
            interp_value = float(
                run_source(src).env["r"].ravel()[0])
            with tempfile.TemporaryDirectory(
                    prefix=f"taraz-aot-{name}-491-") as td:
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
            print(f"{name} hot loop: interpreter "
                  f"{interp_ms:.1f} ms, binary "
                  f"{binary_ms:.2f} ms, "
                  f"{interp_ms / binary_ms:.1f}x"
                  " (median of 5 interleaved)")
            self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
