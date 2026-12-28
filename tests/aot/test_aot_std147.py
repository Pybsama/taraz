#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for std/var reduction in the AOT subset (Plan-2 step 147).

Before this step `a=[1 2 3 4]; r=std(a);` fell back ("call
std"), var likewise, and the assignment form fell back as
"assigned name also called: b": sum/mean/prod/min/max/any/all
reductions compiled, the dispersion pair did not. Now the
vector form, the w forms std(a,0) / std(a,1) / std(a,[])
(var likewise), std(a,'all') / std(a,w,'all'), the array
assignments b = std(a,w,1) / std(a,w,2), std(a,w,dim) in a
scalar context when the result is 1-by-1, and scalar
std(x)/var(x) compile, mirroring the mean/min/max paths.

Semantics are the interpreter's _var1, probed before
implementation and replicated operation for operation: shift
by the first element, exact fsum of the shifted values and
of the scaled squared deviations (Shewchuk partials, as
math.fsum), deviations scaled by their largest magnitude.
Agreement is therefore bit-exact, not approximate, extreme
scale included: std([1e200 2e200]) is sqrt(1/2)*1e200 while
var of it is Inf, and std([1e16 1e16+2 1e16+4]) is 2.
Default NaN behaviour propagates (std([1 NaN 3]) is NaN;
'omitnan' is the form that drops it and stays with the
interpreter), Inf propagates to NaN, a lone element is 0
under w=0 even when NaN or Inf and NaN under w=1, and an
empty reduction is NaN. A matrix std(a) is a row vector and
falls back at run time; 'omitnan'/'includenan', a weight
vector, vecdim, dim 3, a non-literal w or dimension, an
empty dimension in the assignment form, a slice over
200000 elements (the interpreter switches accumulation
there), an fsum intermediate overflow (its OverflowError
stands), complex input, and the two-output [v,m] = var(a)
form stay with the interpreter.
"""
import math
import shutil
import statistics
import subprocess
import tempfile
import time
import unittest

from aot import compile_binary, run_aot
from mr import EvalError, run_source

CC = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
SQRT2 = 1.4142135623730951


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotStdVar147(unittest.TestCase):
    def check(self, src, expected, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        if math.isnan(expected):
            self.assertTrue(math.isnan(value), src)
            self.assertTrue(math.isnan(interp), src)
        else:
            # Exact equality, not closeness: the compiled
            # helper replicates the interpreter's _var1
            # operation for operation, exact fsum included.
            self.assertEqual(value, expected, src)
            self.assertEqual(value, interp, src)

    def test_vector_and_w_forms(self):
        self.check("a=[1 2 3 4]; r=std(a);", 1.2909944487358058)
        self.check("a=[1 2 3 4]; r=var(a);", 1.6666666666666667)
        self.check("a=[1;2;3;4]; r=std(a);", 1.2909944487358058)
        self.check("a=[1 2 3 4]; r=std(a,0);", 1.2909944487358058)
        self.check("a=[1 2 3 4]; r=std(a,1);", 1.118033988749895)
        self.check("a=[1 2 3 4]; r=var(a,1);", 1.25)
        self.check("a=[1 2 3 4]; r=var(a,[]);", 1.6666666666666667)
        self.check("a=[3 1 2]; r=std(a);", 1.0)
        self.check("a=[3 1 2]; r=var(a);", 1.0)
        self.check("a=[5]; r=std(a);", 0.0)
        self.check("a=[5]; r=var(a,1);", 0.0)
        self.check("a=[7 7 7]; r=std(a);", 0.0)
        self.check("a=[-0 0]; r=std(a);", 0.0)
        self.check("a=[-0 -0]; r=1/var(a);", math.inf)
        # Nested in a scalar expression, std beside var.
        self.check("a=[1 2 3]; r=std(a)*10+var(a);", 11.0)
        self.check("a=[1 2 3 4]; r=var(a,1)+std(a,1);",
                   1.25 + 1.118033988749895)

    def test_all_forms(self):
        self.check("a=[1 2;3 4]; r=std(a,'all');",
                   1.2909944487358058)
        self.check("a=[1 2;3 4]; r=var(a,'all');",
                   1.6666666666666667)
        self.check("a=[1 2;3 4]; r=std(a,1,'all');",
                   1.118033988749895)
        self.check("a=[1 2;3 4]; r=var(a,[],'all');",
                   1.6666666666666667)
        self.check("a=[1 2 3 4]; r=std(a,0,'all');",
                   1.2909944487358058)

    def test_dim_assignment_forms(self):
        self.check("a=[1 2;3 4]; b=std(a,0,1); r=b(1)*10+b(2);",
                   15.556349186104047)
        self.check("a=[1 2;3 4]; b=std(a,0,2); r=b(1)*10+b(2);",
                   7.778174593052023)
        self.check("a=[1 2;3 4]; b=var(a,1,2); r=b(1)*100+b(2);",
                   25.25)
        self.check("a=[1 2;3 4]; b=var(a,[],1); r=b(1)*10+b(2);",
                   22.0)
        self.check("a=[1 2;3 4]; b=std(a,1,1); r=b(1)*10+b(2);",
                   11.0)
        # In place: the source is read before it is replaced.
        self.check("a=[1 2;3 4]; a=std(a,0,1); r=a(1)*10+a(2);",
                   15.556349186104047)
        self.check("a=[1 2;3 4]; a=var(a,1,2); r=a(1)*100+a(2);",
                   25.25)
        # Reducing along the singleton dimension: each slice
        # has one element, so the result is zeros, shape kept.
        self.check("a=[3 1 2]; b=std(a,0,1);"
                   " r=b(1)*100+b(2)*10+b(3);", 0.0)
        self.check("a=[3;1;2]; b=var(a,1,2);"
                   " r=b(1)*100+b(2)*10+b(3);", 0.0)
        self.check("a=[3 1 2]; b=std(a,0,2); r=b(1);", 1.0)
        self.check("a=[3;1;2]; b=var(a,0,1); r=b(1);", 1.0)
        # A NaN slice is NaN, its neighbour untouched.
        self.check("a=[1 0/0;3 4]; b=std(a,0,1); r=b(1);", SQRT2)
        self.check("a=[1 0/0;3 4]; b=std(a,0,1); r=b(2);",
                   math.nan)

    def test_scalar_dim_and_scalar_forms(self):
        # std(a,w,dim) nested, 1-by-1 result only.
        self.check("a=[1;2;3]; r=std(a,0,1)+5;", 6.0)
        self.check("a=[1 2 3]; r=var(a,0,2)+5;", 6.0)
        self.check("a=[1 2 3]; r=std(a,[],2)+5;", 6.0)
        self.check("a=[5]; r=std(a,0,1)+std(a,1,2);", 0.0)
        # Scalar std(x)/var(x): 0 finite, NaN otherwise under
        # either w (step 190: missing stays missing).
        self.check("r=std(5);", 0.0)
        self.check("r=std(0/0);", math.nan)
        self.check("r=var(1/0);", math.nan)
        self.check("r=std(5,1);", 0.0)
        self.check("r=var(0/0,1);", math.nan)
        self.check("r=std(1/0,1);", math.nan)
        self.check("s=3; r=std(s,0,2);", 0.0)
        self.check("s=0/0; r=var(s,1,'all');", math.nan)

    def test_nan_inf_empty(self):
        # Default propagates NaN (interpreter and MATLAB).
        self.check("a=[1 0/0 3]; r=std(a);", math.nan)
        self.check("a=[1 0/0 3]; r=var(a,1);", math.nan)
        self.check("a=[0/0 0/0]; r=std(a);", math.nan)
        self.check("a=[1 1/0]; r=std(a);", math.nan)
        self.check("a=[1/0 1/0]; r=var(a);", math.nan)
        self.check("a=[1/0 -1/0]; r=std(a,1);", math.nan)
        # A lone element: 0 finite, NaN when not finite,
        # under either w (step 190).
        self.check("a=[0/0]; r=std(a);", math.nan)
        self.check("a=[1/0]; r=var(a);", math.nan)
        self.check("a=[0/0]; r=std(a,1);", math.nan)
        self.check("a=[1/0]; r=var(a,1);", math.nan)
        # Empty reduction keeps the collapsed shape (step
        # 190): 1-by-0 std is scalar NaN, 0-by-3 is 1-by-3
        # NaN, 3-by-0 var is 1-by-0 (numel 0).
        self.check("a=zeros(1,0); r=std(a);", math.nan)
        self.check("a=zeros(0,3); b=std(a); r=numel(b);", 3.0,
                   path="interpreter")
        self.check("a=zeros(3,0); b=var(a,1); r=numel(b);",
                   0.0, path="interpreter")
        self.check("a=zeros(0,0); r=std(a,'all');", math.nan)
        self.check("a=zeros(0,3); r=var(a,0,'all');", math.nan)

    def test_extreme_scale_and_cancellation(self):
        # Scaled deviations: std finite at extreme scale,
        # var overflows only when the true variance does.
        self.check("a=[1e200 2e200]; r=std(a);",
                   7.071067811865475e+199)
        self.check("a=[1e200 2e200]; r=var(a);", math.inf)
        self.check("a=[1e-200 2e-200]; r=std(a);",
                   7.071067811865475e-201)
        self.check("a=[1e-200 2e-200]; r=var(a);", 0.0)
        # Shift by the first element: leading digits cancel
        # exactly, where a naive x-mean(x) loses them.
        self.check("a=[1e16 1e16+2 1e16+4]; r=std(a);", 2.0)
        self.check("a=[1e16 1e16+2 1e16+4]; r=var(a);", 4.0)
        # Opposite-sign extremes: the shifted value overflows
        # and the interpreter's answer is NaN, not Inf.
        self.check("a=[-1e308 1e308]; r=std(a);", math.nan)
        self.check("a=[1e308 -1e308]; r=var(a);", math.nan)
        # Subnormal spread survives in std, underflows in var.
        self.check("a=[0 5e-324]; r=std(a);", 5e-324)
        self.check("a=[0 5e-324]; r=var(a);", 0.0)

    def test_hot_loop(self):
        self.check(
            "s=0; for k=1:50, a=[k k+2]; s=s+var(a,1); end r=s;",
            50.0)
        total = 0.0
        for _ in range(50):
            total += SQRT2
        self.check(
            "a=[1 2;3 4]; s=0;"
            " for k=1:50, b=std(a,0,1); s=s+b(1); end r=s;",
            total)

    def test_shadowing_keeps_interpreter_meaning(self):
        # A user function named std is the local function, in
        # both paths; an array named std is indexing.
        self.check("r=std(3);\nfunction y=std(x)\n y=x+10;\nend\n",
                   13.0)
        self.check("std=[7 8]; r=std(2);", 8.0)

    def test_fallbacks_stay_with_interpreter(self):
        # Matrix std(a)/std(a,w) is a row vector: runtime
        # fallback.
        self.check("a=[1 2;3 4]; b=std(a); r=b(1);", SQRT2,
                   path="interpreter")
        self.check("a=[1 2;3 4]; b=std(a,1); r=b(1)*10+b(2);",
                   11.0, path="interpreter")
        # Scalar-context dim form with an array result.
        self.check("a=[1 2;3 4]; r=std(a,0,1)+5;",
                   5.0 + SQRT2, path="interpreter")
        # Explicit NaN flags fall back, as sum/mean flags do;
        # 'omitnan' is the one whose answer differs.
        self.check("a=[1 0/0 3]; r=std(a,'omitnan');", SQRT2,
                   path="interpreter")
        self.check("a=[1 0/0 3]; r=std(a,0,'omitnan');", SQRT2,
                   path="interpreter")
        self.check("a=[1 0/0 3]; r=std(a,'includenan');",
                   math.nan, path="interpreter")
        self.check("a=[1 2;3 4]; b=std(a,0,1,'omitnan');"
                   " r=b(1);", SQRT2, path="interpreter")
        # Vecdim and dim 3 are the interpreter's.
        self.check("a=[1 2;3 4]; r=std(a,0,[1 2]);",
                   1.2909944487358058, path="interpreter")
        self.check("a=[1 2;3 4]; b=std(a,0,3);"
                   " r=size(b,1)*10+size(b,2);", 22.0,
                   path="interpreter")
        # Non-literal w or dimension.
        self.check("a=[1 2 3 4]; d=1; r=std(a,d);",
                   1.118033988749895, path="interpreter")
        self.check("a=[1 2;3 4]; d=1; b=std(a,0,d); r=b(1);",
                   SQRT2, path="interpreter")
        # Empty dimension in the assignment form: the
        # interpreter's shapes (and errors, below) stand.
        self.check("a=zeros(3,0); b=std(a,0,1);"
                   " r=size(b,1)*10+size(b,2);", 10.0,
                   path="interpreter")
        self.check("a=zeros(0,3); b=std(a,0,2);"
                   " r=size(b,1)*10+size(b,2);", 1.0,
                   path="interpreter")
        # Complex input never enters the real subset; the
        # interpreter's std of complex data is real.
        self.check("a=[1+2i 3+4i]; r=std(a);",
                   2.0000000000000004, path="interpreter")
        # Two-output var form stays with the interpreter.
        self.check("a=[1 2 3]; [v,m]=var(a); r=v*10+m;", 12.0,
                   path="interpreter")

    def test_errors_stand(self):
        # w=2 is an interpreter error; the compiled path must
        # fall back and reproduce it.  (A weight vector is
        # valid since step 190 and empty-shape reductions
        # yield NaN slices; both fall back and answer.)
        for src in ("a=[1 2 3]; r=std(a,2);",):
            with self.assertRaises(EvalError, msg=src):
                run_aot(src, "r")
            with self.assertRaises(EvalError, msg=src):
                run_source(src)
        # Weighted std (step 190) and empty-shape NaN slices
        # fall back and answer exactly as the interpreter:
        # weighted mean 2, weighted var (1+0+1)/4 = 0.5.
        self.check("a=[1 2 3]; r=std(a,[1 2 1]);",
                   0.7071067811865476, path="interpreter")
        self.check("a=zeros(0,3); b=std(a,0,1); r=b(1);",
                   math.nan, path="interpreter")
        self.check("a=zeros(3,0); b=var(a,0,2); r=b(1);",
                   math.nan, path="interpreter")
        # fsum intermediate overflow: the interpreter raises
        # OverflowError, so the binary must fall back to it,
        # never silently answer Inf.
        src = "a=[0 1e308 1e308]; r=std(a);"
        with self.assertRaises(OverflowError, msg=src):
            run_aot(src, "r")
        with self.assertRaises(OverflowError, msg=src):
            run_source(src)

    def test_hot_loop_timing(self):
        # Paired median timing, interpreter vs binary, same
        # source; exact agreement first, then the medians.
        src = ("a=zeros(1,1000);"
               " for i=1:1000, a(i)=mod(i,97); end"
               " s=0; for k=1:500, a(1)=k;"
               " s=s+std(a)+var(a,1); end r=s;")
        interp_value = float(run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-std147-") as td:
            bin_path = compile_binary(src, "r", workdir=td)
            out = subprocess.run([bin_path], capture_output=True,
                                 text=True)
            self.assertEqual(float(out.stdout.strip()),
                             interp_value)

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
        print(f"std/var hot loop: interpreter {interp_ms:.1f} ms,"
              f" binary {binary_ms:.2f} ms,"
              f" {interp_ms / binary_ms:.1f}x (median of 5)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
