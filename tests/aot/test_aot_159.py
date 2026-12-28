#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for norm reduction in the AOT subset (Plan-2 step 159).

prod already compiled since step 127, so norm is the new
reduction: norm(a) / norm(a,1) / norm(a,2) / norm(a,inf) /
norm(a,-inf) on a vector, norm(a,'fro') on any shape, and
scalar norm(x) / norm(x,p) / norm(x,'fro') for those literal
p compile; before this step every one fell back ("call
norm").

Semantics are the interpreter's _scaled_pnorm, probed before
implementation and replicated exactly: magnitudes scaled by
their largest before the exact fsum of unit squares (p=2,
'fro') or units (p=1), so norm([3e307 4e307]) is 5e307 and
norm([3e-200 4e-200]) is 5e-200; any NaN is NaN even beside
Inf (NaN is checked first there); an infinite magnitude is
Inf for p>0 and the smallest magnitude for p=-inf; an empty
norm is 0 for every empty shape; a scalar norm is |x|. fsum
is exact, so column-major storage order cannot change the
bits against the interpreter's row-major ravel. A matrix
norm(a) / norm(a,1) / norm(a,inf) is the spectral /
column-sum / row-sum norm and falls back at run time;
norm(a,-inf) on a matrix keeps the interpreter's error; a
non-literal or other p (3, 0.5, 0, a variable, a shadowed
inf), case/space variants of 'fro', slices over 200000
elements for p=1/2/'fro' (the interpreter's fsum-to-pairwise
switch), and complex input stay with the interpreter. The
inf orders are exact at any size and stay compiled past
200000.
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
class TestAotNorm159(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        # Bitwise, not closeness: the compiled helper
        # replicates _scaled_pnorm exactly, and a fallback
        # must reproduce it untouched.
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            if math.isnan(expected):
                self.assertTrue(math.isnan(value), src)
            else:
                self.assertEqual(bits(value), bits(expected), src)

    def test_vector_forms(self):
        self.check("a=[3 4]; r=norm(a);", 5.0)
        self.check("a=[3 4]; r=norm(a,2);", 5.0)
        self.check("a=[3 4]; r=norm(a,1);", 7.0)
        self.check("a=[-3 4]; r=norm(a,1);", 7.0)
        self.check("a=[3 4]; r=norm(a,inf);", 4.0)
        self.check("a=[3 -4]; r=norm(a,Inf);", 4.0)
        self.check("a=[3 4]; r=norm(a,-inf);", 3.0)
        self.check("a=[3 -4]; r=norm(a,-Inf);", 3.0)
        self.check("a=[3;4]; r=norm(a);", 5.0)
        self.check("a=[1 2 2]; r=norm(a);", 3.0)
        self.check("a=[5]; r=norm(a);", 5.0)
        self.check("a=[-5]; r=norm(a,1);", 5.0)
        # Nested in a scalar expression, source untouched.
        self.check("a=[3 4]; r=norm(a)*10+a(1);", 53.0)
        self.check("a=[6 8]; r=norm(a,1)+norm(a,inf)"
                   "+norm(a,-inf);", 28.0)
        # Irrational results: bitwise against interpreter.
        self.check("a=[1 2 3 4 5]; r=norm(a);")
        self.check("a=[0.1 0.2 0.3]; r=norm(a);")
        self.check("a=[0.1 0.2 0.3]; r=norm(a,1);")
        self.check("a=[1e10 1 1e-10]; r=norm(a);")

    def test_fro_forms(self):
        self.check("a=[1 2;3 4]; r=norm(a,'fro');")
        self.check("a=[3 4]; r=norm(a,'fro');", 5.0)
        self.check("a=[3;4]; r=norm(a,'fro');", 5.0)
        self.check("a=[1 2 2;2 1 2;2 2 1]; r=norm(a,'fro');",
                   math.sqrt(27.0))
        self.check("a=[3e307 4e307;0 0]; r=norm(a,'fro');",
                   5e307)

    def test_scalar_forms(self):
        self.check("r=norm(-5);", 5.0)
        self.check("x=-5; r=norm(x,1);", 5.0)
        self.check("x=-5; r=norm(x,inf);", 5.0)
        self.check("x=-5; r=norm(x,-inf);", 5.0)
        self.check("x=-5; r=norm(x,'fro');", 5.0)
        self.check("r=norm(0/0);", math.nan)
        self.check("r=norm(1/0);", math.inf)
        self.check("r=norm(-1/0,-inf);", math.inf)
        self.check("r=1/norm(-0);", math.inf)

    def test_nan_inf_empty_zero(self):
        # NaN wins over Inf, every compiled order.
        for p in ("", ",1", ",2", ",inf", ",-inf", ",'fro'"):
            self.check(f"a=[1 0/0 1/0]; r=norm(a{p});",
                       math.nan)
        self.check("a=[1 1/0]; r=norm(a);", math.inf)
        self.check("a=[1 1/0]; r=norm(a,1);", math.inf)
        self.check("a=[1 1/0]; r=norm(a,inf);", math.inf)
        self.check("a=[1 1/0]; r=norm(a,-inf);", 1.0)
        self.check("a=[1/0 1/0]; r=norm(a,-inf);", math.inf)
        self.check("a=[0 1/0]; r=norm(a,-inf);", 0.0)
        # Empty is 0, every empty shape and order.
        for shape in ("zeros(0,0)", "zeros(1,0)", "zeros(0,3)",
                      "zeros(3,0)"):
            self.check(f"a={shape}; r=norm(a);", 0.0)
            self.check(f"a={shape}; r=norm(a,'fro');", 0.0)
        self.check("a=zeros(1,0); r=norm(a,-inf);", 0.0)
        # Signed zeros give +0.
        self.check("a=[-0 -0]; r=1/norm(a);", math.inf)
        self.check("a=[0 -0]; r=norm(a,1);", 0.0)

    def test_extreme_scale(self):
        # Scaling by the largest magnitude: no overflow,
        # no underflow, exactly as the interpreter.
        self.check("a=[3e307 4e307]; r=norm(a);", 5e307)
        self.check("a=[3e-200 4e-200]; r=norm(a);", 5e-200)
        self.check("a=[1e308 1e308]; r=norm(a);")
        self.check("a=[1e308 1e308]; r=norm(a,1);", math.inf)
        self.check("a=[5e-324 0]; r=norm(a);", 5e-324)
        self.check("a=[5e-324 5e-324]; r=norm(a,1);",
                   2 * 5e-324)
        self.check("a=[1e-308 1e308]; r=norm(a,-inf);",
                   1e-308)

    def test_size_boundary(self):
        # 200000 compiles (fsum side); 200001 falls back
        # for p=2 (pairwise side) but the exact inf order
        # stays compiled.
        self.check("a=ones(1,200000); r=norm(a);",
                   math.sqrt(200000.0))
        self.check("a=ones(1,200001); r=norm(a);",
                   math.sqrt(200001.0), path="interpreter")
        self.check("a=ones(1,200001); r=norm(a,inf);", 1.0)

    def test_seeded_batch_bitwise(self):
        # 3000 vector cases (row and column, lengths 1..17,
        # all five forms cycling, Inf/-Inf/NaN/zero injected)
        # plus 500 matrix 'fro' cases in one compiled
        # program. Each norm is encoded by its exact
        # mantissa integer (scale into [1,2) by powers of
        # two, (x-1)*2^52) and exponent, folded into two
        # modular hashes: a one-ulp difference anywhere
        # changes the mantissa code and both hashes. Equal
        # hashes and disp output against the interpreter
        # over the whole sequence; the checks above pin the
        # bits form by form.
        src = (
            "s=987654321; h1=0; h2=0;"
            " for c=1:3000"
            " n=1+mod(c,17);"
            " if mod(c,2)==0, a=zeros(n,1);"
            " else a=zeros(1,n); end"
            " for i=1:n"
            " s=mod(s*48271,2147483647);"
            " v=(mod(s,2001)-1000)/8; t=mod(s,89);"
            " if t==0, v=1/0; elseif t==1, v=-1/0;"
            " elseif t==2, v=0/0; elseif t==3, v=0; end"
            " a(i)=v; end"
            " f=mod(c,5);"
            " if f==0, m=norm(a); elseif f==1, m=norm(a,1);"
            " elseif f==2, m=norm(a,inf);"
            " elseif f==3, m=norm(a,-inf);"
            " else m=norm(a,'fro'); end"
            " if m~=m, code=7001;"
            " elseif m==1/0, code=7002;"
            " elseif m==0, code=7003;"
            " else x=m; e=0;"
            " while x>=2, x=x/2; e=e+1; end"
            " while x<1, x=x*2; e=e-1; end"
            " code=mod(round((x-1)*4503599627370496),"
            "1000000007)+(e+2000)*1009; end"
            " h1=mod(h1*1000003+code,2147483647);"
            " h2=mod(h2*1000003+code,1000000007);"
            " end"
            " for c=1:500"
            " a=zeros(3,4);"
            " for i=1:12"
            " s=mod(s*48271,2147483647);"
            " a(i)=(mod(s,2001)-1000)/8; end"
            " m=norm(a,'fro'); x=m; e=0;"
            " while x>=2, x=x/2; e=e+1; end"
            " while x<1, x=x*2; e=e-1; end"
            " code=mod(round((x-1)*4503599627370496),"
            "1000000007)+(e+2000)*1009;"
            " h1=mod(h1*1000003+code,2147483647);"
            " h2=mod(h2*1000003+code,1000000007);"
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
        # A user function named norm is the local function,
        # in both paths; an array named norm is indexing; a
        # shadowed inf is the variable's p, not the literal.
        self.check("r=norm(3);\nfunction y=norm(x)\n"
                   " y=x+10;\nend\n", 13.0)
        self.check("norm=[7 8]; r=norm(2);", 8.0)
        self.check("inf=3; a=[3 4]; r=norm(a,inf);",
                   path="interpreter")

    def test_fallbacks_stay_with_interpreter(self):
        # Matrix norms: spectral, column-sum, row-sum.
        self.check("a=[1 2;3 4]; r=norm(a);",
                   path="interpreter")
        self.check("a=[1 2;3 4]; r=norm(a,2);",
                   path="interpreter")
        self.check("a=[1 2;3 4]; r=norm(a,1);", 6.0,
                   path="interpreter")
        self.check("a=[1 2;3 4]; r=norm(a,inf);", 7.0,
                   path="interpreter")
        # Other and non-literal p.
        self.check("a=[3 4]; r=norm(a,3);", path="interpreter")
        self.check("a=[3 4]; r=norm(a,0.5);",
                   path="interpreter")
        self.check("a=[3 4]; p=1; r=norm(a,p);", 7.0,
                   path="interpreter")
        self.check("a=[3 4]; r=norm(a,1/0);", 4.0,
                   path="interpreter")
        # Empty with an invalid p is still 0 there.
        self.check("a=zeros(1,0); r=norm(a,0);", 0.0,
                   path="interpreter")
        # Case/space variants of 'fro' are normalised there.
        self.check("a=[3 4]; r=norm(a,'FRO');", 5.0,
                   path="interpreter")
        self.check("a=[3 4]; r=norm(a,' fro ');", 5.0,
                   path="interpreter")
        # A matrix literal argument is not an array variable.
        self.check("r=norm([3 4]);", 5.0, path="interpreter")
        # Complex data: the interpreter answers sqrt(30);
        # the compiled path must fall back, not error.
        self.check("a=[1+2i 3+4i]; r=norm(a);",
                   path="interpreter")

    def test_errors_stand(self):
        # Matrix -inf, invalid p, a bad flag, no argument and
        # a third argument are interpreter errors; the
        # compiled path must fall back and reproduce them,
        # never answer silently. (Complex data is NOT an
        # error: the interpreter answers it, see fallbacks.)
        for src in ("a=[1 2;3 4]; r=norm(a,-inf);",
                    "a=[3 4]; r=norm(a,0);",
                    "a=[3 4]; r=norm(a,-1);",
                    "a=[3 4]; r=norm(a,'bogus');",
                    "r=norm();",
                    "a=[3 4]; r=norm(a,1,2);"):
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
               " s=s+norm(a); end r=s;")
        interp_value = float(run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-norm159-") as td:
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
        print(f"norm hot loop: interpreter {interp_ms:.1f} ms,"
              f" binary {binary_ms:.2f} ms,"
              f" {interp_ms / binary_ms:.1f}x (median of 5)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
