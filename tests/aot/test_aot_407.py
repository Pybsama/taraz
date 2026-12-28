#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for isprime(x) in the AOT subset (step 407).

sign/round/floor/ceil/rem/mod already compiled.
isprime is exact integer logic, so it can join
bit-exactly where a libm transcendental could not
be promised to: the interpreter answers logical by
the rule finite + integer-valued + prime as an
exact integer (trial division over the first twelve
primes, then Miller-Rabin with those twelve bases),
and the compiled form answers the exact 0/1 double,
as comparisons and any/all already do. A form that
observes the logical type -- class, islogical,
logical indexing -- is outside the subset and stays
with the interpreter, so the type is never silently
changed where a program can see it.

NaN, Inf of either sign, a fraction, zero of either
sign and every negative answer 0 in both paths,
never an error. An integer input up to 2^53 is
exact in uint64 and the twelve bases decide it
exactly (deterministic far past 2^53); mulmod is
exact in unsigned __int128 where the compiler has
it and by double-and-add where it does not. An
integer past 2^53 falls back at run time so the
interpreter's exact-integer test stands, its
pseudoprime behaviour past the deterministic bound
included; standalone reports and exits 1 there. A
complex operand (an interpreter error), a logical
operand, a 1-by-1 array operand and an empty
operand stay with the interpreter.
"""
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
class TestAotIsprime_407(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected), src)

    def test_scalar_forms(self):
        for p in (2, 3, 5, 7, 11, 13, 37, 97, 7919,
                  999999937, 2147483647, 4294967291):
            self.check(f"r=isprime({p});", 1.0)
        # Composites: small, Carmichael numbers
        # (561, 1105, 1729), the base-2 strong
        # pseudoprime 2047, the strong pseudoprime
        # 3215031751 to bases 2/3/5/7 (the later
        # bases catch it), 2^53-1 and 2^53 itself.
        for c in (0, 1, 4, 9, 38, 91, 561, 1105, 1729,
                  2047, 3215031751, 2147483646,
                  9007199254740991, 9007199254740992):
            self.check(f"r=isprime({c});", 0.0)
        # Never an error: fraction, negative, signed
        # zero, NaN and Inf of either sign answer 0.
        self.check("r=isprime(2.5);", 0.0)
        self.check("r=isprime(-7);", 0.0)
        self.check("r=isprime(-0);", 0.0)
        self.check("r=isprime(0/0);", 0.0)
        self.check("r=isprime(1/0);", 0.0)
        self.check("r=isprime(-1/0);", 0.0)
        self.check("x=97; r=isprime(x);", 1.0)
        self.check("r=isprime(97)*10+isprime(91);", 10.0)
        self.check("function y=f(x), y=isprime(x); end"
                   " r=f(97);", 1.0)
        # Prime counts against the published values
        # pi(100)=25, pi(1000)=168, pi(10000)=1229,
        # the last an exhaustive sweep of 0..10000.
        self.check("s=0; for k=0:100,"
                   " s=s+isprime(k); end r=s;", 25.0)
        self.check("s=0; for k=0:1000,"
                   " s=s+isprime(k); end r=s;", 168.0)
        self.check("s=0; for k=0:10000,"
                   " s=s+isprime(k); end r=s;", 1229.0)

    def test_array_forms(self):
        # Elementwise assignment, shape preserved.
        self.check("a=[2 3 4; 5 6 7]; b=isprime(a);"
                   " r=sum(sum(b));", 4.0)
        self.check("a=[2 4 5]; b=isprime(a);"
                   " r=b(1)*100+b(2)*10+b(3);", 101.0)
        self.check("a=zeros(0,3); b=isprime(a);"
                   " r=numel(b);", 0.0)
        # In place, and non-finite / fractional /
        # negative elements answer 0.
        self.check("a=[2 4]; a=isprime(a);"
                   " r=a(1)*10+a(2);", 10.0)
        self.check("a=[7 1/0 0/0 2.5 -7]; b=isprime(a);"
                   " r=sum(b);", 1.0)
        # pi(1000) through the elementwise form.
        self.check("a=zeros(1,1000);"
                   " for k=1:1000, a(k)=k; end"
                   " b=isprime(a); r=sum(b);", 168.0)

    def test_fallbacks_and_errors(self):
        # Past 2^53 the compiled form falls back at
        # run time and the interpreter's exact-integer
        # test answers (2^53+2 is even; a large prime
        # past the bound likewise stays exact there).
        self.check("r=isprime(9007199254740994);", 0.0,
                   path="interpreter")
        self.check("a=[9007199254740994 7];"
                   " b=isprime(a); r=b(1)*10+b(2);", 1.0,
                   path="interpreter")
        # Logical, 1-by-1 array and empty operands
        # stay with the interpreter, as does a form
        # that observes the logical type.
        self.check("r=isprime(true);", 0.0,
                   path="interpreter")
        self.check("r=isprime(false);", 0.0,
                   path="interpreter")
        self.check("a=[5]; r=isprime(a);", 1.0,
                   path="interpreter")
        self.check("r=isprime([5]);", 1.0,
                   path="interpreter")
        self.check("a=[]; b=isprime(a); r=numel(b);",
                   0.0, path="interpreter")
        self.check("r=islogical(isprime(7));", 1.0,
                   path="interpreter")
        self.check("a=[2 3]; b=isprime(a); x=[10 20];"
                   " y=x(b); r=sum(y);", 30.0,
                   path="interpreter")
        # Shadowing keeps the interpreter's meaning:
        # an array named isprime indexes, a local
        # function wins.
        self.check("isprime=[10 20 30]; r=isprime(2);",
                   20.0)
        self.check("function y=isprime(x), y=x+1; end"
                   " r=isprime(5);", 6.0)
        # A complex operand, wrong arity, a second
        # output and a string operand error
        # identically in both paths.
        for src in ("r=isprime(3+4i);",
                    "r=isprime(1,2);",
                    "r=isprime();",
                    "[a,b]=isprime(7); r=a;",
                    "r=isprime('a');"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-isprime-407-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(isprime(97)), disp(isprime(91)),"
                " disp(isprime(2.5)), disp(isprime(0/0)),"
                " disp(isprime(2147483647))", out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["1", "0", "0", "0", "1"])
            # Past 2^53 there is no interpreter to fall
            # back to: report and exit 1, never guess.
            build_standalone(
                "disp(isprime(9007199254740994))", out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 1)
            self.assertIn("isprime", run.stderr)

    def test_seeded_scalar_batch_bitwise(self):
        # 20,000 seeded cases: integers either side of
        # zero, a third of them made fractional, a
        # fifth negated; the hash folds each 0/1
        # answer in position order, exact in doubles.
        src = ("s=987654321; h=0;"
               " for t=1:20000,"
               " s=mod(s*48271,2147483647);"
               " x=mod(s,200001)-1000;"
               " if mod(s,3)==0, x=x+0.5; end"
               " if mod(s,5)==0, x=-x; end"
               " h=mod(h*1000003+isprime(x)*7919,"
               "2147483647);"
               " end r=h;")
        self.check(src)

    def test_seeded_large_batch_bitwise(self):
        # 20,000 seeded odd integers just below 2^53
        # (2^53-1 minus an even offset, exact in a
        # double), where Miller-Rabin, not trial
        # division, decides most cases.
        src = ("s=123456789; h=0;"
               " for t=1:20000,"
               " s=mod(s*48271,2147483647);"
               " x=9007199254740991-2*mod(s,1000000);"
               " h=mod(h*1000003+isprime(x)*7919,"
               "2147483647);"
               " end r=h;")
        self.check(src)

    def test_seeded_array_batch_bitwise(self):
        # 10,000 seeded elements through the
        # elementwise assignment form, hashed in
        # position order. With the two scalar batches
        # this is 50,000 seeded cases.
        src = ("s=555555557; a=zeros(1,10000);"
               " for t=1:10000,"
               " s=mod(s*48271,2147483647);"
               " a(t)=mod(s,1000000);"
               " end"
               " b=isprime(a); h=0;"
               " for t=1:10000,"
               " h=mod(h*1000003+b(t)*7919,"
               "2147483647);"
               " end r=h;")
        self.check(src)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:20000,"
               " s=s+isprime(mod(k*37,100003));"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-isprime-407-") as td:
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
        print(f"isprime hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
