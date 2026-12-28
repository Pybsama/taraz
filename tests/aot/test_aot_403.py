#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for eps(x) in the AOT subset (step 403).

fix/floor/ceil/round already compiled, and hypot
(step 379). isfinite/isinf/isnan answer logical,
intmax/intmin/bitcmp/bitshift answer integer types,
and realmax/realmin/flintmax are zero-input constants
-- none is a double-valued function of a double.
eps(x) is: the interpreter answers np.spacing(abs(x))
for a double x, with eps(0) the smallest denormal
2^-1074 (spacing(0) itself), not 2^-52 -- that is
eps() with no input. spacing of a positive finite a
is its upward ulp: with a = f * 2^e, f in [0.5, 1),
the binade [2^(e-1), 2^e) has ulp 2^(e-53), an exact
power of two, so taraz_eps (frexp, then ldexp(1,
e-53), via _CALL1, scalar and elementwise array
assignment like nextpow2) is bit-exact by
construction. Below the smallest normal 2^-1022
every subnormal has ulp 2^-1074, zero of either sign
included. Two ends ride on np.spacing itself and
are reproduced exactly: spacing(Inf) is NaN, so eps
of Inf of either sign is the canonical NaN, as at
NaN; spacing(realmax) overflows to +Inf, so eps of
realmax of either sign is +Inf, while one ulp below
realmax eps is 2^971. eps() with no input, bare eps,
eps('single')/eps('double'), a complex operand (an
error in the interpreter), a 1-by-1 array operand
and a logical operand stay with the interpreter.

The seeded batches hash nextpow2(eps(x)): eps of a
finite nonzero x is an exact power of two, so its
nextpow2 is its exact exponent and determines its
bits; the Inf/NaN ends are bit-compared directly in
the scalar forms.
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
class TestAotEps_403(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected), src)

    def test_scalar_forms(self):
        self.check("r=eps(1);", 2.0 ** -52)
        self.check("r=eps(2);", 2.0 ** -51)
        self.check("r=eps(3);", 2.0 ** -51)
        self.check("r=eps(4);", 2.0 ** -50)
        self.check("r=eps(0.5);", 2.0 ** -53)
        self.check("r=eps(0.75);", 2.0 ** -53)
        self.check("r=eps(1.5);", 2.0 ** -52)
        self.check("r=eps(1000);", 2.0 ** -43)
        self.check("r=eps(-1);", 2.0 ** -52)
        self.check("r=eps(-1000);", 2.0 ** -43)
        # Just either side of a power of two: below 1
        # the ulp halves, at and above 1 it does not.
        self.check("r=eps(0.9999999999999999);", 2.0 ** -53)
        self.check("r=eps(1.0000000000000002);", 2.0 ** -52)
        self.check("r=eps(0.5000000000000001);", 2.0 ** -53)
        # Zero of either sign gives the smallest
        # denormal, not 2^-52 (that is eps()).
        self.check("r=eps(0);", 5e-324)
        self.check("r=eps(-0);", 5e-324)
        # Inf of either sign gives the canonical NaN
        # (spacing(Inf) is NaN), as NaN itself does;
        # bit-compared in check().
        self.check("r=eps(1/0);")
        self.check("r=eps(-1/0);")
        self.check("r=eps(0/0);")
        # Domain ends: smallest subnormal, realmin,
        # eps itself, largest finite and one ulp below
        # it (spacing(realmax) overflows to +Inf).
        self.check("r=eps(5e-324);", 5e-324)
        self.check("r=eps(-5e-324);", 5e-324)
        self.check("r=eps(1e-320);", 5e-324)
        self.check("r=eps(2.2250738585072014e-308);",
                   5e-324)
        self.check("r=eps(2.220446049250313e-16);",
                   2.0 ** -104)
        self.check("r=eps(1.7976931348623157e308);",
                   math.inf)
        self.check("r=eps(-1.7976931348623157e308);",
                   math.inf)
        self.check("r=eps(1.7976931348623155e308);",
                   2.0 ** 971)
        self.check("x=1000; r=eps(x);", 2.0 ** -43)
        self.check("r=eps(eps(1));", 2.0 ** -104)
        self.check("r=eps(1)*2^52;", 1.0)
        self.check("function y=f(x), y=eps(x); end"
                   " r=f(1000);", 2.0 ** -43)

    def test_array_forms(self):
        # Elementwise assignment, shape preserved.
        self.check("a=[0.5 1 1.5; -8 0 1025];"
                   " b=eps(a);"
                   " r=nextpow2(b(1,1))"
                   "+nextpow2(b(1,3))*10"
                   "+nextpow2(b(2,1))*100"
                   "+nextpow2(b(2,3))*1000;", -53.0 - 520.0
                   - 4900.0 - 42000.0)
        self.check("a=[1 5; 0 8]; b=eps(a);"
                   " r=nextpow2(b(1,2))*10"
                   "+nextpow2(b(2,2));", -549.0)
        self.check("a=zeros(0,3); b=eps(a);"
                   " r=numel(b);", 0.0)
        # In place, and Inf/NaN elements: eps(Inf) and
        # eps(NaN) are the canonical NaN.
        self.check("a=[5 1/0 0/0 -0]; a=eps(a);"
                   " r=nextpow2(a(1));", -50.0)
        self.check("a=[5 1/0]; b=eps(a); r=b(2);")
        self.check("a=[5 0/0]; b=eps(a); r=b(2);")
        self.check("a=[5 -0]; b=eps(a); r=b(2);", 5e-324)

    def test_exponent_sweep(self):
        # Every exact power of two in the double range,
        # 2^-1074 .. 2^1023: eps is 2^(e-52) from the
        # smallest normal up and the smallest denormal
        # below it; 1.5 times each power shares its
        # binade (from 2^-1073 up, below that x/2
        # underflows to 0). The count of disagreements
        # with the closed form must be zero in both
        # paths.
        self.check("bad=0; for e=-1074:1023,"
                   " want=-1074;"
                   " if e>=-1022, want=e-52; end,"
                   " if nextpow2(eps(2^e))~=want,"
                   " bad=bad+1; end,"
                   " end r=bad;", 0.0)
        self.check("bad=0; for e=-1073:1023,"
                   " x=2^e;"
                   " want=-1074;"
                   " if e>=-1022, want=e-52; end,"
                   " if nextpow2(eps(x+x/2))~=want,"
                   " bad=bad+1; end, end r=bad;", 0.0)

    def test_fallbacks_and_errors(self):
        # No input, bare name, class name, logical,
        # 1-by-1 array and empty operands stay with
        # the interpreter.
        self.check("r=eps();", 2.0 ** -52,
                   path="interpreter")
        self.check("r=eps;", 2.0 ** -52,
                   path="interpreter")
        self.check("r=eps('double');", 2.0 ** -52,
                   path="interpreter")
        self.check("r=eps('single');", 2.0 ** -23,
                   path="interpreter")
        self.check("r=eps(true);", 2.0 ** -52,
                   path="interpreter")
        self.check("r=eps(false);", 5e-324,
                   path="interpreter")
        self.check("a=[5]; r=eps(a);", 2.0 ** -50,
                   path="interpreter")
        self.check("r=eps([5]);", 2.0 ** -50,
                   path="interpreter")
        self.check("a=[]; b=eps(a); r=numel(b);",
                   0.0, path="interpreter")
        # Shadowing keeps the interpreter's meaning: an
        # array named eps indexes, a local function
        # wins.
        self.check("eps=[10 20 30]; r=eps(2);", 20.0)
        self.check("function y=eps(x), y=x+1; end"
                   " r=eps(5);", 6.0)
        # A complex operand, wrong arity, a second
        # output and a bad class name error identically
        # in both paths.
        for src in ("r=eps(3+4i);",
                    "r=eps(1,2);",
                    "[a,b]=eps(1); r=a;",
                    "r=eps('a');"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-eps-403-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(eps(1)), disp(eps(0)),"
                " disp(eps(0.5)), disp(eps(1/0)),"
                " disp(eps(1.7976931348623157e308))", out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["2.22045e-16", "4.94066e-324",
                 "1.11022e-16", "NaN", "Inf"])

    def test_seeded_scalar_batch_bitwise(self):
        # 20,000 seeded fractional cases either side of
        # zero; the hash folds each result's exact
        # exponent (shifted positive) mod a prime,
        # exact in doubles.
        src = ("s=987654321; h=0;"
               " for t=1:20000,"
               " s=mod(s*48271,2147483647);"
               " x=(mod(s,2000001)-1000000)/997;"
               " h=mod(h*1000003+nextpow2(eps(x))+2000,"
               "2147483647);"
               " end r=h;")
        self.check(src)

    def test_seeded_scaled_batch_bitwise(self):
        # 20,000 seeded cases with a 31-bit mantissa
        # scaled by exact powers of 2^53 (multiplication
        # and division by 2^53 are exact, no overflow
        # or underflow in this range), exponents from
        # about 2^-1007 to 2^985, either sign; eps
        # exponents from -1059 (a subnormal power of
        # two) to 933.
        src = ("s=123456789; h=0;"
               " for t=1:20000,"
               " s=mod(s*48271,2147483647);"
               " x=mod(s,2147483647)+1;"
               " s=mod(s*48271,2147483647);"
               " q=mod(s,38)-19;"
               " if q>0,"
               " for j=1:q, x=x*9007199254740992; end"
               " elseif q<0,"
               " for j=1:-q, x=x/9007199254740992; end"
               " end"
               " if mod(s,2)==0, x=-x; end"
               " h=mod(h*1000003+nextpow2(eps(x))+2000,"
               "2147483647);"
               " end r=h;")
        self.check(src)

    def test_seeded_array_batch_bitwise(self):
        # 10,000 seeded elements through the elementwise
        # assignment form, hashed in position order.
        src = ("s=555555557; a=zeros(1,10000);"
               " for t=1:10000,"
               " s=mod(s*48271,2147483647);"
               " a(t)=(mod(s,2000001)-1000000)/997;"
               " end"
               " b=eps(a); h=0;"
               " for t=1:10000,"
               " h=mod(h*1000003+nextpow2(b(t))+2000,"
               "2147483647);"
               " end r=h;")
        self.check(src)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:20000,"
               " s=s+eps(mod(k*37,100003)+0.5)"
               "*4503599627370496;"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-eps-403-") as td:
            bin_path = compile_binary(src, "r", workdir=td)
            out = subprocess.run([bin_path],
                                 capture_output=True, text=True)
            self.assertEqual(bits(float(out.stdout.strip())),
                             bits(interp_value))
            run_source(src)
            subprocess.run([bin_path], capture_output=True)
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
        print(f"eps hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
