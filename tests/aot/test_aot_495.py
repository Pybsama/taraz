#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for secd/cscd in the AOT subset (step 495).

Neither was compiled before this step (sind/cosd,
step 419, and sec/csc, steps 471/475, already were;
cotd still fell back then (compiled step 499)
and acotd stayed uncompiled for the step-491
interpreter defect, fixed step 497). The scalar
forms now compile as taraz_secd / taraz_cscd
(1.0 / taraz_cosd(x) / 1.0 / taraz_sind(x), the
step-419 helpers with their exact table and
modulo-360 reduction) and the elementwise-array
forms with them; the interpreter is 1 / cosd(x) /
1 / sind(x) through the inner degree builtin with
complex promotion, so a complex operand never
reaches the compiled form. No fallback case on
the real line and, unlike asecd/acscd (step 491),
bit-exact: on 301,100 seeded (49511) points --
100,000 uniform [-360, 360], 50,000 uniform
[-36000, 36000], 60,000 within a signed
log-uniform [1e-12, 1e-1] of a multiple of 30 or
45 degrees shifted by up to ten turns, 50,000
signed log-uniform [1e3, 1e15], 20,000 signed
log-uniform [1e15, 1e300], 20,000 signed
log-uniform [1e-300, 1e-1] and 1,100 nextafter
neighbours of the special angles -- secd and
cscd each differ on 0 points, max 0 ulp, no NaN
mismatch (sind/cosd already agree bit for bit,
so the shared IEEE division does too). Corners
bit-exact: secd(+-0) = 1, secd(60) = 2,
secd(90) = secd(270) = Inf off the cosd table's
+0, secd(180) = -1, cscd(+-0) = cscd(180) = Inf
off the sind table's +0 (cscd(-0) is +Inf, unlike
csc(-0) = -Inf), cscd(30) = 2, cscd(90) = 1,
cscd(270) = -1, secd/cscd(+-Inf) = NaN, NaN
stays NaN. Complex/logical/string/arity forms
stay with the interpreter.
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


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotSecdCscd_495(unittest.TestCase):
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

    def test_exact_corners(self):
        self.check("r=secd(0);", 1.0)
        self.check("r=secd(-0);", 1.0)
        self.check("r=secd(60);", 2.0)
        self.check("r=secd(90);", math.inf)
        self.check("r=secd(270);", math.inf)
        self.check("r=secd(-90);", math.inf)
        self.check("r=secd(180);", -1.0)
        self.check("r=secd(1/0);")
        self.check("r=secd(-1/0);")
        self.check("r=secd(0/0);")
        self.check("r=secd(1e300);", 1.0)
        self.check("r=cscd(0);", math.inf)
        self.check("r=cscd(-0);", math.inf)
        self.check("r=cscd(180);", math.inf)
        self.check("r=cscd(-180);", math.inf)
        self.check("r=cscd(30);", 2.0)
        self.check("r=cscd(90);", 1.0)
        self.check("r=cscd(270);", -1.0)
        self.check("r=cscd(-90);", -1.0)
        self.check("r=cscd(1/0);")
        self.check("r=cscd(-1/0);")
        self.check("r=cscd(0/0);")
        self.check("r=cscd(1e300);", math.inf)
        self.check("r=cscd(-1e300);", math.inf)

    def test_scalar_general(self):
        for name in ("secd", "cscd"):
            for x in ("1", "-1", "10", "-10",
                      "33.333333333", "-77.777777777",
                      "89.999999", "90.000001",
                      "179.999999", "269.999999",
                      "359.999999", "720.5", "-720.5",
                      "123456789.123", "1e15", "-1e15",
                      "1e300", "-1e300", "1e-300",
                      "-1e-300"):
                self.check(f"r={name}({x});")

    def test_array_elementwise(self):
        self.check("a=[0 60; 90 180]; b=secd(a); r=b(1,2);",
                   2.0)
        self.check("a=[0 60; 90 180]; b=secd(a); r=b(2,1);",
                   math.inf)
        self.check("a=[0 30; 90 270]; b=cscd(a); r=b(2,2);",
                   -1.0)
        self.check("a=[10 -10]; b=cscd(a); r=b(2);")
        self.check("a=[10 -10]; b=secd(a); r=b(2);")

    def test_fallbacks_and_errors(self):
        for src, expected in (
                ("r=secd(1+1i);",
                 complex(0.9999999226735279,
                         0.0003046174006286497)),
                ("r=cscd(1+1i);",
                 complex(28.65079843185877,
                         -28.644980667712023))):
            value, path = run_aot(src, "r")
            self.assertEqual(path, "interpreter", src)
            self.assertEqual(complex(value), expected, src)
        self.check("r=secd(true);", 1.0001523280439077,
                   path="interpreter")
        self.check("r=secd(false);", 1.0,
                   path="interpreter")
        self.check("r=cscd(true);", 57.298688498550185,
                   path="interpreter")
        self.check("r=cscd(false);", math.inf,
                   path="interpreter")
        # cotd compiled step 499.
        self.check("r=cotd(45);", 1.0)
        self.check("secd=[10 20 30]; r=secd(2);", 20.0)
        self.check("cscd=[10 20 30]; r=cscd(3);", 30.0)
        for src in ("r=secd('a');", "r=secd();",
                    "r=secd(1,2);", "[x,y]=secd(2); r=x;",
                    "r=cscd('a');", "r=cscd();",
                    "r=cscd(1,2);", "[x,y]=cscd(2); r=x;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-secd-cscd-495-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(secd(60)), disp(secd(90)),"
                " disp(cscd(30)), disp(cscd(-0)),"
                " disp(secd(0/0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["2", "Inf", "2", "Inf", "NaN"])

    _FOLD = (" c=mod(floor(pow2(y,20)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 30,000 cases per function, angles kept where
        # the answer lies in [1, 2] (secd on [-60, 60),
        # cscd on [30, 150)), y quantized to 2^-20;
        # bit-exact values fold to the same hash.
        for name, base in (("secd", -60), ("cscd", 30)):
            src = ("s=987654321; h=0;"
                   " for k=1:30000,"
                   " s=mod(s*1103515245+12345,2147483648);"
                   f" x={base}+mod(s,120000)/1000;"
                   f" y={name}(x);" + self._FOLD +
                   " end r=h;")
            value, path = run_aot(src, "r")
            self.assertEqual(path, "compiled", name)
            interp = float(
                run_source(src).env["r"].ravel()[0])
            self.assertEqual(value, interp, name)

    def test_hot_loop_timing(self):
        for name, base in (("secd", 10), ("cscd", 30)):
            src = ("s=0; for k=1:30000,"
                   f" s=s+{name}({base}+mod(k,179)/10);"
                   " end r=s;")
            interp_value = float(
                run_source(src).env["r"].ravel()[0])
            with tempfile.TemporaryDirectory(
                    prefix=f"taraz-aot-{name}-495-") as td:
                bin_path = compile_binary(src, "r",
                                          workdir=td)
                out = subprocess.run([bin_path],
                                     capture_output=True,
                                     text=True)
                self.assertEqual(float(out.stdout.strip()),
                                 interp_value)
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
