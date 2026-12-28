#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for median reduction in the AOT subset (Plan-2 step 151).

Before this step `a=[3 1 2]; r=median(a);` fell back ("call
median"): sum/mean/prod/min/max/any/all/std/var reductions
compiled, the order statistic did not. Now median(a) on a
vector, median(a,'all'), the array assignments
b = median(a,1) / median(a,2), median(a,dim) in a scalar
context when the result is 1-by-1, and scalar median(x) /
median(x,dim) / median(x,'all') compile, mirroring the
std/var paths of step 147.

Semantics are the interpreter's _quantile1 at p=0.5, probed
before implementation and replicated exactly: any NaN in
the slice is NaN (the default includenan; 'omitnan' drops
NaNs and stays with the interpreter), an empty slice is
NaN, an odd count is the middle element itself, and an
even count is lo + 0.5*(hi-lo) when that difference is
finite and 0.5*lo + 0.5*hi when it is not, so
median([-1e308 1e308]) is 0, median([1 Inf]) is Inf,
median([Inf Inf]) is Inf and median([-Inf Inf]) is NaN.
Agreement is therefore bit-exact, signed zeros included --
with one guard: np.sort leaves equal +0/-0 elements in an
input-dependent order (median([0 -0 1]) is -0,
median([-1 0 -0]) is +0), so an odd count whose middle
element lands in a zero block holding both signs falls
back to the interpreter instead of guessing that order.
Selection is introselect on a scratch copy; the source
array is never reordered. A matrix median(a) is a row
vector and falls back at run time; 'omitnan'/'includenan',
vecdim, dim 3, median(a,[]), a non-literal dimension, an
empty dimension in the assignment form, and complex input
(which the interpreter rejects for median) stay with the
interpreter.
"""
import contextlib
import io
import math
import shutil
import statistics
import struct
import subprocess
import tempfile
import time
import unittest

from aot import compile_binary, run_aot
from mr import EvalError, run_source

CC = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")


def bits(x):
    return struct.pack(">d", float(x)).hex()


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotMedian151(unittest.TestCase):
    def check(self, src, expected, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        # Bitwise, not closeness: the compiled helper
        # replicates the interpreter's _quantile1 exactly,
        # and a fallback must reproduce it untouched.
        self.assertEqual(bits(value), bits(interp), src)
        if math.isnan(expected):
            self.assertTrue(math.isnan(value), src)
        else:
            self.assertEqual(bits(value), bits(expected), src)

    def test_vector_forms(self):
        self.check("a=[3 1 2]; r=median(a);", 2.0)
        self.check("a=[1 2 3 4]; r=median(a);", 2.5)
        self.check("a=[4;1;3;2]; r=median(a);", 2.5)
        self.check("a=[5]; r=median(a);", 5.0)
        self.check("a=[7 7 7]; r=median(a);", 7.0)
        self.check("a=[-3 -1 -2]; r=median(a);", -2.0)
        self.check("a=[10 1 10 1 10]; r=median(a);", 10.0)
        # Nested in a scalar expression.
        self.check("a=[1 2 9]; r=median(a)*10+1;", 21.0)
        # The source array is never reordered by selection.
        self.check("a=[5 1 4 2 3]; m=median(a);"
                   " r=m*100+a(1)*10+a(2);", 351.0)
        # Already sorted and reverse sorted, both parities.
        self.check("a=[1 2 3 4 5 6 7]; r=median(a);", 4.0)
        self.check("a=[7 6 5 4 3 2 1]; r=median(a);", 4.0)
        self.check("a=[8 7 6 5 4 3 2 1]; r=median(a);", 4.5)

    def test_all_forms(self):
        self.check("a=[1 2;3 4]; r=median(a,'all');", 2.5)
        self.check("a=[9 1;5 3]; r=median(a,'all');", 4.0)
        self.check("a=[1 2 3;4 5 6]; r=median(a,'all');", 3.5)

    def test_dim_assignment_forms(self):
        self.check("a=[1 2;3 4]; b=median(a,1);"
                   " r=b(1)*10+b(2);", 23.0)
        self.check("a=[1 2;3 4]; b=median(a,2);"
                   " r=b(1)*10+b(2);", 18.5)
        self.check("a=[5 1 4;2 8 3;9 6 7]; b=median(a,1);"
                   " r=b(1)*100+b(2)*10+b(3);", 564.0)
        self.check("a=[5 1 4;2 8 3;9 6 7]; b=median(a,2);"
                   " r=b(1)*100+b(2)*10+b(3);", 437.0)
        # In place: the source is read before it is replaced.
        self.check("a=[1 2;3 4]; a=median(a,1);"
                   " r=a(1)*10+a(2);", 23.0)
        self.check("a=[1 2;3 4]; a=median(a,2);"
                   " r=a(1)*10+a(2);", 18.5)
        # Reducing along the singleton dimension is the
        # identity, shape kept.
        self.check("a=[3 1 2]; b=median(a,1);"
                   " r=b(1)*100+b(2)*10+b(3);", 312.0)
        self.check("a=[3;1;2]; b=median(a,2);"
                   " r=b(1)*100+b(2)*10+b(3);", 312.0)
        self.check("a=[3 1 2]; b=median(a,2); r=b(1);", 2.0)
        self.check("a=[3;1;2]; b=median(a,1); r=b(1);", 2.0)
        # A NaN slice is NaN, its neighbour untouched.
        self.check("a=[1 0/0;3 4]; b=median(a,1); r=b(1);", 2.0)
        self.check("a=[1 0/0;3 4]; b=median(a,1); r=b(2);",
                   math.nan)
        # Hot assignment loop.
        self.check("a=[1 2;3 4]; s=0;"
                   " for k=1:50, b=median(a,1); s=s+b(1); end"
                   " r=s;", 100.0)

    def test_scalar_dim_and_scalar_forms(self):
        # median(a,dim) nested, 1-by-1 result only.
        self.check("a=[3;1;2]; r=median(a,1)+5;", 7.0)
        self.check("a=[3 1 2]; r=median(a,2)+5;", 7.0)
        self.check("a=[5]; r=median(a,1)+median(a,2);", 10.0)
        # Scalar median(x): the element itself, -0 kept,
        # NaN canonicalised as the interpreter returns it.
        self.check("r=median(5);", 5.0)
        self.check("x=-0; r=1/median(x);", -math.inf)
        self.check("r=median(0/0);", math.nan)
        self.check("r=median(1/0);", math.inf)
        self.check("s=3; r=median(s,2);", 3.0)
        self.check("s=-7; r=median(s,'all');", -7.0)

    def test_nan_inf_empty(self):
        # Default propagates NaN (interpreter and MATLAB).
        self.check("a=[1 0/0 3]; r=median(a);", math.nan)
        self.check("a=[0/0]; r=median(a);", math.nan)
        self.check("a=[1 2 0/0 4]; r=median(a);", math.nan)
        # Inf is an ordinary end of the order.
        self.check("a=[1 1/0]; r=median(a);", math.inf)
        self.check("a=[-1/0 1]; r=median(a);", -math.inf)
        self.check("a=[1/0 1/0]; r=median(a);", math.inf)
        self.check("a=[-1/0 -1/0]; r=median(a);", -math.inf)
        self.check("a=[-1/0 1/0]; r=median(a);", math.nan)
        self.check("a=[-1/0 5 1/0]; r=median(a);", 5.0)
        self.check("a=[1/0 1 2]; r=median(a);", 2.0)
        # Empty reduction keeps the collapsed shape (step
        # 190): 1-by-0 median is scalar NaN, 0-by-3 is 1-by-3
        # NaN, 3-by-0 is 1-by-0 (numel 0).
        self.check("a=zeros(1,0); r=median(a);", math.nan)
        self.check("a=zeros(0,3); b=median(a); r=numel(b);",
                   3.0, path="interpreter")
        self.check("a=zeros(3,0); b=median(a); r=numel(b);",
                   0.0, path="interpreter")
        self.check("a=zeros(0,0); r=median(a,'all');", math.nan)

    def test_extreme_scale_and_signed_zero(self):
        # The even-count convex form: no overflow at
        # opposite-sign extremes, exact at equal extremes.
        self.check("a=[-1e308 1e308]; r=median(a);", 0.0)
        self.check("a=[1e308 1e308]; r=median(a);", 1e308)
        self.check("a=[-1e308 -1e308]; r=median(a);", -1e308)
        self.check("a=[1e308 1.5e308]; r=median(a);", 1.25e308)
        # Close values keep the accurate difference form:
        # the midpoint of neighbours at 1e16 is exact.
        self.check("a=[1e16 1e16+2]; r=median(a);", 1e16 + 1)
        self.check("a=[0 5e-324]; r=median(a);", 0.0)
        # Signed zeros, compiled where the bits cannot
        # depend on np.sort's tie order: a lone -0, an even
        # pair (always +0), one sign only.
        self.check("a=[-0]; r=1/median(a);", -math.inf)
        self.check("a=[0 -0]; r=1/median(a);", math.inf)
        self.check("a=[-0 0]; r=1/median(a);", math.inf)
        self.check("a=[-0 -0]; r=1/median(a);", math.inf)
        self.check("a=[-1 -0 1]; r=1/median(a);", -math.inf)
        self.check("a=[-1 0 1]; r=1/median(a);", math.inf)
        self.check("a=[0 -0 1 2]; r=median(a);", 0.5)
        # Odd count, middle in a both-signs zero block:
        # np.sort's tie order is the interpreter's, so the
        # binary falls back and its answer stands bitwise.
        self.check("a=[0 -0 1]; r=1/median(a);", -math.inf,
                   path="interpreter")
        self.check("a=[-1 0 -0]; r=1/median(a);", math.inf,
                   path="interpreter")
        self.check("a=[0 0 -0 5 6]; r=1/median(a);",
                   -math.inf, path="interpreter")

    def test_seeded_batch_bitwise(self):
        # 1500 seeded cases in one compiled program: lengths
        # cycle 1..17 (both parities), values are integers
        # in [-1000, 1000] with Inf/-Inf/NaN injected, each
        # median encoded as an exact integer code and folded
        # into two independent modular hashes. Equal hashes
        # and equal disp output against the interpreter over
        # the whole sequence; the individual checks above
        # pin the bits form by form.
        src = (
            "s=12345; h1=0; h2=0;"
            " for c=1:1500"
            " n=1+mod(c,17); a=zeros(1,n);"
            " for i=1:n"
            " s=mod(s*48271,2147483647);"
            " v=mod(s,2001)-1000; t=mod(s,97);"
            " if t==0, v=1/0; elseif t==1, v=-1/0;"
            " elseif t==2, v=0/0; end"
            " a(i)=v; end"
            " m=median(a);"
            " if m~=m, code=4002;"
            " elseif m==1/0, code=4003;"
            " elseif m==-1/0, code=4004;"
            " else code=(m+1000)*2; end"
            " h1=mod(h1*4005+code+1,2147483647);"
            " h2=mod(h2*4005+code+1,1000000007);"
            " end disp(h1); disp(h2); r=h1;")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            value, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        interp = run_source(src)
        self.assertEqual(bits(value),
                         bits(interp.env["r"].ravel()[0]))
        self.assertEqual(out.getvalue().splitlines(),
                         interp.output)

    def test_shadowing_keeps_interpreter_meaning(self):
        # A user function named median is the local
        # function, in both paths; an array named median is
        # indexing.
        self.check("r=median(3);\nfunction y=median(x)\n"
                   " y=x+10;\nend\n", 13.0)
        self.check("median=[7 8]; r=median(2);", 8.0)

    def test_fallbacks_stay_with_interpreter(self):
        # Matrix median(a) is a row vector: runtime fallback.
        self.check("a=[1 2;3 4]; b=median(a); r=b(1);", 2.0,
                   path="interpreter")
        self.check("a=[1 2;3 4]; b=median(a);"
                   " r=b(1)*10+b(2);", 23.0, path="interpreter")
        # Scalar-context dim form with an array result.
        self.check("a=[1 2;3 4]; r=median(a,1)+5;", 7.0,
                   path="interpreter")
        # Explicit NaN flags fall back, as sum/mean flags
        # do; 'omitnan' is the one whose answer differs.
        self.check("a=[1 0/0 3]; r=median(a,'omitnan');", 2.0,
                   path="interpreter")
        self.check("a=[1 0/0 3]; r=median(a,'includenan');",
                   math.nan, path="interpreter")
        self.check("a=[1 0/0;3 4]; b=median(a,1,'omitnan');"
                   " r=b(2);", 4.0, path="interpreter")
        self.check("x=5; r=median(x,'omitnan');", 5.0,
                   path="interpreter")
        # Vecdim and dim 3 are the interpreter's.
        self.check("a=[1 2;3 4]; r=median(a,[1 2]);", 2.5,
                   path="interpreter")
        self.check("a=[1 2;3 4]; b=median(a,3);"
                   " r=b(1,2);", 2.0, path="interpreter")
        # Non-literal dimension, and median(a,[]) (the
        # interpreter's no-dimension form).
        self.check("a=[1 2 3]; d=2; r=median(a,d);", 2.0,
                   path="interpreter")
        self.check("a=[1 2;3 4]; d=1; b=median(a,d); r=b(1);",
                   2.0, path="interpreter")
        self.check("a=[1 2;3 4]; b=median(a,[]); r=b(2);",
                   3.0, path="interpreter")
        # Case/space variants of 'all' are the
        # interpreter's to normalise.
        self.check("a=[1 2;3 4]; r=median(a,'ALL');", 2.5,
                   path="interpreter")
        # A matrix literal argument is not an array
        # variable; it stays with the interpreter.
        self.check("r=median([3 1 2]);", 2.0,
                   path="interpreter")
        # Empty dimension in the assignment form: the
        # interpreter's shapes (and errors, below) stand.
        self.check("a=zeros(0,3); b=median(a,2);"
                   " r=numel(b);", 0.0, path="interpreter")
        self.check("a=zeros(3,0); b=median(a,1);"
                   " r=numel(b);", 0.0, path="interpreter")

    def test_errors_stand(self):
        # Bad dimensions, a bad flag, no argument and a
        # doubled dimension are interpreter errors; the
        # compiled path must fall back and reproduce them,
        # never answer silently.  (Complex median is valid
        # since step 190 and empty-shape reductions yield
        # NaN slices; both fall back and answer.)
        for src in ("a=[1 2 3]; r=median(a,0);",
                    "a=[1 2 3]; r=median(a,'bogus');",
                    "r=median();",
                    "a=[1 2;3 4]; r=median(a,1,2);"):
            with self.assertRaises(EvalError, msg=src):
                run_aot(src, "r")
            with self.assertRaises(EvalError, msg=src):
                run_source(src)
        # Empty-shape NaN slices (step 190) fall back and
        # answer; complex median answers in the interpreter
        # (magnitude/phase sort, middle pair averaged).
        self.check("a=zeros(0,3); b=median(a,1); r=b(1);",
                   math.nan, path="interpreter")
        self.check("a=zeros(3,0); b=median(a,2); r=b(1);",
                   math.nan, path="interpreter")
        value, got = run_aot("a=[1+2i 3+4i]; r=median(a);", "r")
        self.assertEqual(got, "interpreter")
        self.assertEqual(complex(value), 2 + 3j)

    def test_hot_loop_timing(self):
        # Paired median timing, interpreter vs binary, same
        # source; exact agreement first, then the medians.
        # Before this step the source fell back, so the
        # interpreter time is the pre-change time.
        src = ("a=zeros(1,1000);"
               " for i=1:1000, a(i)=mod(i*37,997)-498; end"
               " s=0; for k=1:500, a(1)=k;"
               " s=s+median(a); end r=s;")
        interp_value = float(run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-median151-") as td:
            bin_path = compile_binary(src, "r", workdir=td)
            out = subprocess.run([bin_path], capture_output=True,
                                 text=True)
            self.assertEqual(bits(float(out.stdout.strip())),
                             bits(interp_value))

            def median_ms(fn, repeats=5):
                fn()
                times = []
                for _ in range(repeats):
                    start = time.perf_counter()
                    fn()
                    times.append(
                        (time.perf_counter() - start) * 1000.0)
                return statistics.median(times)

            interp_ms = median_ms(lambda: run_source(src))
            binary_ms = median_ms(
                lambda: subprocess.run([bin_path],
                                       capture_output=True))
        print(f"median hot loop: interpreter {interp_ms:.1f} ms,"
              f" binary {binary_ms:.2f} ms,"
              f" {interp_ms / binary_ms:.1f}x (median of 5)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
