#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for range reduction in the AOT subset (Plan-2 step 155).

Before this step `a=[3 1 2]; r=range(a);` fell back ("call
range"): sum/mean/prod/min/max/any/all/std/var/median
reductions compiled, the spread did not. Now range(a) on a
vector, range(a,'all'), the array assignments
b = range(a,1) / range(a,2), range(a,dim) in a scalar
context when the result is 1-by-1, and scalar range(x) /
range(x,dim) / range(x,'all') compile, mirroring the
median paths of step 151.

Semantics are the interpreter's _ds44_slice, probed before
implementation and replicated exactly: any NaN in the
slice is NaN (the default includenan; 'omitnan' drops
NaNs and stays with the interpreter), an empty slice is
NaN, else the plain double max-min, so
range([-1e308 1e308]) is Inf (the subtraction overflows,
as np.max-np.min does there), range([Inf 1]) is Inf,
range([Inf Inf]) is NaN, and a scalar range is x-x: +0
for finite x, NaN for +/-Inf. Agreement is therefore
bit-exact, signed zeros included: a signed-zero extreme
beside a nonzero one subtracts to the same value either
way, and an all-zero slice is +0 for every zero order in
the interpreter (probed) and under the helper's
first-wins extremes. A matrix range(a) is a row vector
and falls back at run time; 'omitnan'/'includenan',
vecdim, dim 3, range(a,[]), a non-literal dimension, an
empty dimension in the assignment form, and complex
input (which the interpreter rejects for range) stay
with the interpreter.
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
class TestAotRange155(unittest.TestCase):
    def check(self, src, expected, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        # Bitwise, not closeness: the compiled helper
        # replicates the interpreter's _ds44_slice exactly,
        # and a fallback must reproduce it untouched.
        self.assertEqual(bits(value), bits(interp), src)
        if math.isnan(expected):
            self.assertTrue(math.isnan(value), src)
        else:
            self.assertEqual(bits(value), bits(expected), src)

    def test_vector_forms(self):
        self.check("a=[3 1 2]; r=range(a);", 2.0)
        self.check("a=[1 2 3 4]; r=range(a);", 3.0)
        self.check("a=[4;1;3;2]; r=range(a);", 3.0)
        self.check("a=[5]; r=range(a);", 0.0)
        self.check("a=[7 7 7]; r=range(a);", 0.0)
        self.check("a=[-3 -1 -2]; r=range(a);", 2.0)
        self.check("a=[-2.5 0.5]; r=range(a);", 3.0)
        # Nested in a scalar expression.
        self.check("a=[1 2 9]; r=range(a)*10+1;", 81.0)
        # The source array is never reordered.
        self.check("a=[5 1 4 2 3]; m=range(a);"
                   " r=m*100+a(1)*10+a(2);", 451.0)
        # Extremes at the ends and in the middle.
        self.check("a=[9 1 2 3]; r=range(a);", 8.0)
        self.check("a=[2 9 1 3]; r=range(a);", 8.0)
        self.check("a=[2 3 9 1]; r=range(a);", 8.0)

    def test_all_forms(self):
        self.check("a=[1 2;3 10]; r=range(a,'all');", 9.0)
        self.check("a=[9 1;5 3]; r=range(a,'all');", 8.0)
        self.check("a=[1 2 3;4 5 6]; r=range(a,'all');", 5.0)

    def test_dim_assignment_forms(self):
        self.check("a=[1 2;3 10]; b=range(a,1);"
                   " r=b(1)*10+b(2);", 28.0)
        self.check("a=[1 2;3 10]; b=range(a,2);"
                   " r=b(1)*10+b(2);", 17.0)
        self.check("a=[5 1 4;2 8 3;9 6 7]; b=range(a,1);"
                   " r=b(1)*100+b(2)*10+b(3);", 774.0)
        self.check("a=[5 1 4;2 8 3;9 6 7]; b=range(a,2);"
                   " r=b(1)*100+b(2)*10+b(3);", 463.0)
        # In place: the source is read before it is replaced.
        self.check("a=[1 2;3 10]; a=range(a,1);"
                   " r=a(1)*10+a(2);", 28.0)
        self.check("a=[1 2;3 10]; a=range(a,2);"
                   " r=a(1)*10+a(2);", 17.0)
        # Reducing along the singleton dimension is zero,
        # shape kept.
        self.check("a=[3 1 2]; b=range(a,1);"
                   " r=b(1)*100+b(2)*10+b(3);", 0.0)
        self.check("a=[3;1;2]; b=range(a,2);"
                   " r=b(1)*100+b(2)*10+b(3);", 0.0)
        self.check("a=[3 1 2]; b=range(a,2); r=b(1);", 2.0)
        self.check("a=[3;1;2]; b=range(a,1); r=b(1);", 2.0)
        # A NaN slice is NaN, its neighbour untouched.
        self.check("a=[1 0/0;3 4]; b=range(a,1); r=b(1);", 2.0)
        self.check("a=[1 0/0;3 4]; b=range(a,1); r=b(2);",
                   math.nan)
        # Hot assignment loop.
        self.check("a=[1 2;3 10]; s=0;"
                   " for k=1:50, b=range(a,1); s=s+b(1); end"
                   " r=s;", 100.0)

    def test_scalar_dim_and_scalar_forms(self):
        # range(a,dim) nested, 1-by-1 result only.
        self.check("a=[3;1;2]; r=range(a,1)+5;", 7.0)
        self.check("a=[3 1 2]; r=range(a,2)+5;", 7.0)
        self.check("a=[5]; r=range(a,1)+range(a,2);", 0.0)
        # Scalar range(x): x-x, +0 even for -0, NaN for
        # Inf and for NaN (canonical, as the interpreter).
        self.check("r=range(5);", 0.0)
        self.check("x=-0; r=1/range(x);", math.inf)
        self.check("r=range(0/0);", math.nan)
        self.check("r=range(1/0);", math.nan)
        self.check("r=range(-1/0);", math.nan)
        self.check("s=3; r=range(s,2);", 0.0)
        self.check("s=-7; r=range(s,'all');", 0.0)

    def test_nan_inf_empty(self):
        # Default propagates NaN (interpreter and MATLAB).
        self.check("a=[1 0/0 3]; r=range(a);", math.nan)
        self.check("a=[0/0]; r=range(a);", math.nan)
        self.check("a=[1 2 0/0 4]; r=range(a);", math.nan)
        # Inf is an ordinary end of the order; equal
        # infinities subtract to NaN.
        self.check("a=[1 1/0]; r=range(a);", math.inf)
        self.check("a=[-1/0 1]; r=range(a);", math.inf)
        self.check("a=[1/0 1/0]; r=range(a);", math.nan)
        self.check("a=[-1/0 -1/0]; r=range(a);", math.nan)
        self.check("a=[-1/0 1/0]; r=range(a);", math.inf)
        self.check("a=[-1/0 5 1/0]; r=range(a);", math.inf)
        # Empty reduction is NaN, any empty shape.
        self.check("a=zeros(1,0); r=range(a);", math.nan)
        # Step 190 corrected empty reductions to documented
        # shape semantics: range(zeros(0,3)) is 1x3 NaN along
        # dim 1, range(zeros(3,0)) is 1x0 empty (no columns).
        r = run_source("a=zeros(0,3); r=range(a);").env["r"]
        self.assertEqual(r.shape, (1, 3))
        self.assertTrue(all(math.isnan(v) for v in r.ravel()))
        r = run_source("a=zeros(3,0); r=range(a);").env["r"]
        self.assertEqual(r.shape, (1, 0))
        self.check("a=zeros(0,0); r=range(a,'all');", math.nan)

    def test_extreme_scale_and_signed_zero(self):
        # The plain subtraction overflows at opposite-sign
        # extremes, exactly as np.max-np.min does there.
        self.check("a=[-1e308 1e308]; r=range(a);", math.inf)
        self.check("a=[1e308 1.5e308]; r=range(a);", 5e307)
        self.check("a=[-1.5e308 -1e308]; r=range(a);", 5e307)
        self.check("a=[0 5e-324]; r=range(a);", 5e-324)
        self.check("a=[1e16 1e16+2]; r=range(a);", 2.0)
        # Signed zeros: an all-zero slice is +0 for every
        # order, a zero extreme beside a nonzero value is
        # exact either way -- no fallback needed.
        self.check("a=[-0]; r=1/range(a);", math.inf)
        self.check("a=[0 -0]; r=1/range(a);", math.inf)
        self.check("a=[-0 0]; r=1/range(a);", math.inf)
        self.check("a=[-0 -0]; r=1/range(a);", math.inf)
        self.check("a=[0 -0 5]; r=range(a);", 5.0)
        self.check("a=[-5 0 -0]; r=range(a);", 5.0)

    def test_seeded_batch_bitwise(self):
        # 2000 seeded cases in one compiled program: lengths
        # cycle 1..17, values are integers in [-1000, 1000]
        # with Inf/-Inf/NaN injected, each range encoded as
        # an exact integer code (the spread itself, or a
        # NaN/Inf code) and folded into two independent
        # modular hashes. Equal hashes and equal disp
        # output against the interpreter over the whole
        # sequence; the individual checks above pin the
        # bits form by form.
        src = (
            "s=12345; h1=0; h2=0;"
            " for c=1:2000"
            " n=1+mod(c,17); a=zeros(1,n);"
            " for i=1:n"
            " s=mod(s*48271,2147483647);"
            " v=mod(s,2001)-1000; t=mod(s,97);"
            " if t==0, v=1/0; elseif t==1, v=-1/0;"
            " elseif t==2, v=0/0; end"
            " a(i)=v; end"
            " m=range(a);"
            " if m~=m, code=4002;"
            " elseif m==1/0, code=4003;"
            " else code=m; end"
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
        # A user function named range is the local
        # function, in both paths; an array named range is
        # indexing.
        self.check("r=range(3);\nfunction y=range(x)\n"
                   " y=x+10;\nend\n", 13.0)
        self.check("range=[7 8]; r=range(2);", 8.0)

    def test_fallbacks_stay_with_interpreter(self):
        # Matrix range(a) is a row vector: runtime fallback.
        self.check("a=[1 2;3 10]; b=range(a); r=b(1);", 2.0,
                   path="interpreter")
        self.check("a=[1 2;3 10]; b=range(a);"
                   " r=b(1)*10+b(2);", 28.0, path="interpreter")
        # Scalar-context dim form with an array result.
        self.check("a=[1 2;3 10]; r=range(a,1)+5;", 7.0,
                   path="interpreter")
        # Explicit NaN flags fall back, as sum/mean flags
        # do; 'omitnan' is the one whose answer differs.
        self.check("a=[1 0/0 3]; r=range(a,'omitnan');", 2.0,
                   path="interpreter")
        self.check("a=[1 0/0 3]; r=range(a,'includenan');",
                   math.nan, path="interpreter")
        self.check("a=[1 0/0;3 4]; b=range(a,1,'omitnan');"
                   " r=b(2);", 0.0, path="interpreter")
        self.check("x=5; r=range(x,'omitnan');", 0.0,
                   path="interpreter")
        # Vecdim and dim 3 are the interpreter's.
        self.check("a=[1 2;3 10]; r=range(a,[1 2]);", 9.0,
                   path="interpreter")
        self.check("a=[1 2;3 10]; b=range(a,3);"
                   " r=b(1,2);", 0.0, path="interpreter")
        # Non-literal dimension, and range(a,[]) (the
        # interpreter's no-dimension form).
        self.check("a=[1 2 3]; d=2; r=range(a,d);", 2.0,
                   path="interpreter")
        self.check("a=[1 2;3 10]; d=1; b=range(a,d); r=b(1);",
                   2.0, path="interpreter")
        self.check("a=[1 2;3 10]; b=range(a,[]); r=b(2);",
                   8.0, path="interpreter")
        # Case/space variants of 'all' are the
        # interpreter's to normalise.
        self.check("a=[1 2;3 10]; r=range(a,'ALL');", 9.0,
                   path="interpreter")
        # A matrix literal argument is not an array
        # variable; it stays with the interpreter.
        self.check("r=range([3 1 2]);", 2.0,
                   path="interpreter")
        # Empty dimension in the assignment form: the
        # interpreter's shapes (and errors, below) stand.
        self.check("a=zeros(0,3); b=range(a,2);"
                   " r=numel(b);", 0.0, path="interpreter")
        self.check("a=zeros(3,0); b=range(a,1);"
                   " r=numel(b);", 0.0, path="interpreter")

    def test_errors_stand(self):
        # Bad dimensions, a bad flag, no argument, a doubled
        # dimension and complex data are interpreter errors;
        # the compiled path must fall back and reproduce
        # them, never answer silently.
        for src in ("a=[1 2 3]; r=range(a,0);",
                    "a=[1 2 3]; r=range(a,'bogus');",
                    "r=range();",
                    "a=[1 2;3 10]; r=range(a,1,2);",
                    "a=[1+2i 3+4i]; r=range(a);"):
            with self.assertRaises(EvalError, msg=src):
                run_aot(src, "r")
            with self.assertRaises(EvalError, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired median timing, interpreter vs binary, same
        # source; exact agreement first, then the medians.
        # Before this step the source fell back, so the
        # interpreter time is the pre-change time.
        src = ("a=zeros(1,1000);"
               " for i=1:1000, a(i)=mod(i*37,997)-498; end"
               " s=0; for k=1:500, a(1)=k;"
               " s=s+range(a); end r=s;")
        interp_value = float(run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-range155-") as td:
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
        print(f"range hot loop: interpreter {interp_ms:.1f} ms,"
              f" binary {binary_ms:.2f} ms,"
              f" {interp_ms / binary_ms:.1f}x (median of 5)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
