#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for scalar nthroot in the AOT subset (step 459).

nthroot was not compiled at all before this step
(no entry in _CALL1/_CALL2, no C helper). The
scalar form now compiles as taraz_nthroot in
_CALL2, mirroring the interpreter exactly:
sign(x) * abs(x) ** (1 / n) through libm pow,
with its exact-integer-root snap -- integer n,
|n| <= 1024, rounded result |cand| <= 1e6,
cand ** n == x answers cand, nearbyint standing
for np.round's half-to-even -- so nthroot(27, 3)
is 3 and nthroot(-8, 3) is -2. The array form
stays with the interpreter, as do a logical or
complex operand (nthroot(true, 3) = 1 there, a
complex operand an error). The domain errors
exit the binary with the fallback code so the
interpreter's exact error stands, never a
printed NaN: n == 0 of either sign whatever x
is (NaN x included), and x < 0 with n not an
odd integer -- even, fractional, or NaN n; an
infinite n passes that check in both paths, so
nthroot(-8, Inf) = nthroot(-8, -Inf) = -1, and
a standalone binary reports the domain error
and exits 1. Corners are bit-exact where the
snap or the sign settles them: nthroot(16, 2)
= 4, nthroot(81, 4) = 3, nthroot(-32, 5) = -2,
nthroot(8, -3) = 0.5, nthroot(-0.125, -3) = -2,
nthroot(1e18, 3) = 1e6 at the snap bound,
nthroot(+-0, 3) = +0, nthroot(0, -3) is NaN
(the formula's 0 * Inf), nthroot(Inf, 3) = Inf,
nthroot(-Inf, -3) = -0, nthroot(8, Inf) =
nthroot(Inf, Inf) = 1, nthroot(0, +-Inf) = +0,
and a NaN x or (x >= 0) a NaN n stays NaN. The
general case is not bit-exact, and cannot be
through libm pow against NumPy's power:
nthroot(10, 3) and nthroot(0.5, 3) each differ
by exactly 1 ulp at run time. Catalogued on
this machine, the compiled formula against the
interpreter's: differs on 56,115 of 200,000
(0, 10] grid points at n = 2, 54,786 at n = 3,
58,279 at n = 4, 56,847 at n = 5, 53,753 at
n = 7, 54,460 at n = 10, 55,259 at n = -2,
54,718 at n = -3, 55,489 at n = 0.5, 54,907 at
n = 2.5, 15,970 at n = 100, 18,378 at n = 1024
and 18,183 at n = 1025; on 54,769 of 200,000
[-10, 0) points at n = 3, 56,799 at n = 5 and
54,341 at n = -3; on 54,455 of 200,000 seeded
(default_rng 45901) log-uniform x in
[e^-700, e^700] with n in [0.1, 20], on 53,648
of 200,000 seeded (45902) x in [-1000, 1000]
with odd n, and on 55,444 of 200,000 seeded
(45903) log-uniform x with integer n in
2..49 -- each by at most 1 ulp, the same
standing libm-versus-NumPy gap pow2 already
carries. The snap region can differ further,
because the two pows disagree on cand ** n
itself and one snap fires without the other:
at exact integer roots x = k^n for
k = 0..100000 the compiled form answers k
exactly at n = 2, 3, 4, where the interpreter's
snap misses on 5, 861 and 1,706 of them and its
unsnapped power sits up to 6 ulp from k
(nthroot(456533, 3) is 77 compiled and
76.99999999999997 interpreted, 2 ulp apart);
conversely nthroot(0.0001, -2) is exactly 100
compiled by the snap and 99.99999999999999
interpreted. Wrong arity (0, 1 or 3 inputs),
two requested outputs and a string operand
error identically in both paths.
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

MAX_ULP = 1


def bits(x):
    return struct.pack(">d", float(x)).hex()


def ulp_diff(a, b):
    ia = struct.unpack(">q", struct.pack(">d", float(a)))[0]
    ib = struct.unpack(">q", struct.pack(">d", float(b)))[0]
    ia = ia if ia >= 0 else -2 ** 63 - ia
    ib = ib if ib >= 0 else -2 ** 63 - ib
    return abs(ia - ib)


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotNthroot_459(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = run_source(src).env["r"].ravel()[0]
        if math.isnan(float(interp)):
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
        self.assertLessEqual(ulp_diff(value, interp),
                             max_ulp, src)
        return value

    def test_exact_corners(self):
        self.check("r=nthroot(-8,3);", -2.0)
        self.check("r=nthroot(27,3);", 3.0)
        self.check("r=nthroot(16,2);", 4.0)
        self.check("r=nthroot(81,4);", 3.0)
        self.check("r=nthroot(-32,5);", -2.0)
        self.check("r=nthroot(8,-3);", 0.5)
        self.check("r=nthroot(-8,-3);", -0.5)
        self.check("r=nthroot(0.125,-3);", 2.0)
        self.check("r=nthroot(-0.125,-3);", -2.0)
        self.check("r=nthroot(1e18,3);", 1000000.0)
        self.check("r=nthroot(2,0.5);", 4.0)
        self.check("r=nthroot(2,-0.5);", 0.25)
        self.check("r=nthroot(1,5);", 1.0)
        self.check("r=nthroot(-1,3);", -1.0)
        self.check("r=nthroot(2,3);", 1.2599210498948732)
        self.check("r=nthroot(1e308,2);", 1e154)
        self.check("r=nthroot(1e-308,2);", 1e-154)
        self.check("r=nthroot(5e-324,3);",
                   1.7031839360032837e-108)
        self.check("r=nthroot(2,1024);",
                   1.0006771306930664)
        self.check("r=nthroot(2,1025);",
                   1.0006764698543633)
        # Signed zero, Inf, NaN: the formula's own
        # answers, bit for bit.
        self.check("r=nthroot(0,3);", 0.0)
        self.check("r=nthroot(-0,3);", 0.0)
        self.check("r=1/nthroot(-0,3);", math.inf)
        self.check("r=nthroot(0,-3);")
        self.check("r=nthroot(-0,-3);")
        self.check("r=nthroot(0,-0.5);")
        self.check("r=nthroot(1/0,3);", math.inf)
        self.check("r=nthroot(-1/0,3);", -math.inf)
        self.check("r=nthroot(1/0,-3);", 0.0)
        self.check("r=1/nthroot(-1/0,-3);", -math.inf)
        self.check("r=nthroot(8,1/0);", 1.0)
        self.check("r=nthroot(8,-1/0);", 1.0)
        self.check("r=nthroot(-8,1/0);", -1.0)
        self.check("r=nthroot(-8,-1/0);", -1.0)
        self.check("r=nthroot(1/0,1/0);", 1.0)
        self.check("r=nthroot(0,1/0);", 0.0)
        self.check("r=nthroot(0,-1/0);", 0.0)
        self.check("r=nthroot(0/0,3);")
        self.check("r=nthroot(8,0/0);")

    def test_runtime_one_ulp_pins(self):
        # An array element load forces the runtime
        # libm value (a literal call may be constant-
        # folded by cc onto either value): exactly
        # 1 ulp from the interpreter.
        for src, expected in (
                ("a=[10 10]; r=nthroot(a(2),3);",
                 2.154434690031884),
                ("a=[0.5 0.5]; r=nthroot(a(2),3);",
                 0.7937005259840998)):
            value, path = run_aot(src, "r")
            self.assertEqual(path, "compiled", src)
            self.assertEqual(bits(value), bits(expected),
                             src)
            interp = float(
                run_source(src).env["r"].ravel()[0])
            self.assertEqual(ulp_diff(value, interp), 1,
                             src)

    def test_snap_region(self):
        # The compiled snap answers the exact root
        # where the interpreter's snap misses; the
        # gap is catalogued, never hidden.
        value = self.check_ulp("r=nthroot(456533,3);",
                               max_ulp=6)
        self.assertEqual(bits(value), bits(77.0))
        value = self.check_ulp("r=nthroot(0.0001,-2);")
        self.assertEqual(bits(value), bits(100.0))

    def test_scalar_general(self):
        for x, n in (("10", "3"), ("0.5", "3"),
                     ("123456789", "7"), ("100", "7"),
                     ("10", "2"), ("0.001", "3"),
                     ("7", "11"), ("5", "3"),
                     ("-123456789", "7"), ("2.5", "2.5"),
                     ("0.25", "-0.5"), ("1e300", "-3"),
                     ("1e-300", "-3"), ("3.3", "100")):
            self.check_ulp(f"r=nthroot({x},{n});")
        self.check("x=64; r=nthroot(x,3);", 4.0)
        self.check("x=-27; n=3; r=nthroot(x,n);", -3.0)
        self.check("function y=f(x), y=nthroot(x,3);"
                   " end r=f(-27);", -3.0)
        self.check("r=nthroot(nthroot(729,3),2);", 3.0)

    def test_fallbacks_and_errors(self):
        # Array, logical and complex forms stay with
        # the interpreter.
        self.check("a=[8 27]; b=nthroot(a,3); r=b(2);",
                   3.0, path="interpreter")
        self.check("a=[8 27]; b=nthroot(8,a); r=b(1);",
                   1.2968395546510096, path="interpreter")
        self.check("r=nthroot(true,3);", 1.0,
                   path="interpreter")
        self.check("r=nthroot(8,true);", 8.0,
                   path="interpreter")
        self.check("nthroot=[10 20 30]; r=nthroot(2);",
                   20.0)
        self.check("function y=nthroot(a,b), y=a+b; end"
                   " r=nthroot(5,6);", 11.0)
        # Domain errors: the binary falls back and
        # the interpreter's exact error stands.
        for src in ("r=nthroot(-16,2);",
                    "r=nthroot(-8,2.5);",
                    "r=nthroot(-8,-2);",
                    "r=nthroot(-1/0,2);",
                    "r=nthroot(-8,0/0);",
                    "r=nthroot(8,0);",
                    "r=nthroot(8,-0);",
                    "r=nthroot(0,0);",
                    "r=nthroot(0/0,0);",
                    "r=nthroot(1+1i,3);",
                    "r=nthroot(8,3+0i);",
                    "r=nthroot();",
                    "r=nthroot(8);",
                    "r=nthroot(8,3,2);",
                    "r=nthroot('a',3);",
                    "r=nthroot(8,'a');",
                    "[x,y]=nthroot(8,3); r=x;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-nthroot-459-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(nthroot(-8,3)), disp(nthroot(27,3)),"
                " disp(nthroot(0,-3)),"
                " disp(nthroot(8,1/0)),"
                " disp(nthroot(-8,1/0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            lines = run.stdout.strip().splitlines()
            self.assertEqual(
                lines, ["-2", "3", "NaN", "1", "-1"])
            # Domain errors report and exit 1; no NaN
            # is printed for them.
            for src in ("disp(nthroot(-16,2))",
                        "disp(nthroot(8,0))"):
                build_standalone(src, out)
                run = subprocess.run(
                    [out], capture_output=True, text=True)
                self.assertEqual(run.returncode, 1, src)
                self.assertEqual(run.stdout, "", src)
                self.assertIn("nthroot", run.stderr, src)
            # The array form is outside the standalone
            # subset and fails the build.
            with self.assertRaises(Exception):
                build_standalone(
                    "a=[8 27]; b=nthroot(a,3); disp(b(1))",
                    out)

    # Seeded batches fold y quantized to 2^-20 (the
    # step-451 pattern): a libm-versus-NumPy gap of
    # at most 1 ulp cannot flip the floor except on
    # a boundary landing within ~1e-15, none in
    # these batches, while any gross error moves
    # the hash.
    _FOLD = (" c=mod(floor(pow2(y,20)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def check_batch(self, src):
        h = self.check(src)
        self.assertTrue(math.isfinite(h), src)
        self.assertGreaterEqual(h, 0.0, src)
        self.assertLess(h, 2147483647.0, src)

    def test_seeded_batch(self):
        # 30,000 cases: x in [0, 8) in steps of
        # 1/1048576, n = 3, with 0, 1 and 27/8 forced
        # regularly; y in [0, 2].
        src = ("s=987654321; h=0;"
               " for t=1:30000,"
               " s=mod(s*48271,2147483647);"
               " x=mod(s,8388608)/1048576;"
               " if mod(t,97)==0, x=0; end"
               " if mod(t,89)==0, x=1; end"
               " if mod(t,83)==0, x=3.375; end"
               " y=nthroot(x,3);"
               + self._FOLD +
               " end r=h;")
        self.check_batch(src)

    def test_seeded_varying_n_batch(self):
        # 20,000 cases: x in [1, 2), n cycling
        # 2..9; y in [1, sqrt(2)].
        src = ("s=123456789; h=0;"
               " for t=1:20000,"
               " s=mod(s*48271,2147483647);"
               " x=1+mod(s,1048576)/1048576;"
               " n=2+mod(t,8);"
               " y=nthroot(x,n);"
               + self._FOLD +
               " end r=h;")
        self.check_batch(src)

    def test_seeded_negative_batch(self):
        # 20,000 cases: x in (-32, 0], n = 5, the
        # odd-root sign path; y + 2 in [0, 2] folds.
        src = ("s=555555557; h=0;"
               " for t=1:20000,"
               " s=mod(s*48271,2147483647);"
               " x=-mod(s,33554432)/1048576;"
               " y=nthroot(x,5)+2;"
               + self._FOLD +
               " end r=h;")
        self.check_batch(src)

    def check_timing(self, name, src):
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix=f"taraz-aot-{name}-459-") as td:
            bin_path = compile_binary(src, "r",
                                      workdir=td)
            out = subprocess.run([bin_path],
                                 capture_output=True,
                                 text=True)
            self.assertLessEqual(
                abs(float(out.stdout.strip())
                    - interp_value),
                max(1.0, abs(interp_value)) * 1e-12)
            run_source(src)
            subprocess.run([bin_path],
                           capture_output=True)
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
              " (median of 5 interleaved; raw interp "
              + ",".join(f"{t:.0f}"
                         for t in interp_times)
              + " ms, raw binary "
              + ",".join(f"{t:.2f}"
                         for t in binary_times)
              + " ms)")
        self.assertLess(binary_ms, interp_ms)

    def test_hot_loop_timing(self):
        self.check_timing(
            "nthroot",
            "s=0; for k=1:30000,"
            " s=s+nthroot(mod(k,179)+1,3);"
            " end r=s;")


if __name__ == "__main__":
    unittest.main()
