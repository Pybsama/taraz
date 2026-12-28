#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for movmean/movsum in the AOT subset
(Plan-2 step 191).

Before this step `a=[1 2 3 4]; b=movmean(a,3);`
fell back to the interpreter (probed: path
"interpreter", r=2; movsum likewise, r=6): the
cumulative family compiled in steps 163-187
(cumsum/cumprod/diff/sort/cummin/cummax, omitnan
included) but no moving-window form did. Now
movmean/movsum with a literal fixed window --
scalar k or [kb kf] -- an optional literal dim
1 or 2 and an exact 'omitnan'/'includenan' flag
compile, assignment and scalar forms alike.

Semantics are the interpreter's _mov_builtin with
shrink endpoints, probed before implementation and
replicated exactly: odd k centres on the element,
even k on it and its predecessor, [kb kf] reaches
kb back and kf forward; the window sum is
_accurate_sum over the full fixed-width window with
uncounted positions (shrunk-away padding, an
omitted NaN) filled with +0, in NumPy's pairwise
long-double order (probed: a sequential long-double
sum differs in the last double bit for wide windows
of spread exponents, the pairwise order does not),
movmean dividing by the counted number in long
double before rounding. So movmean([1e308 1e308],
2) is 1e308 at both positions, a -0 window sums to
+0, NaN included by default poisons its window
with the canonical positive NaN, 'omitnan' drops
it (all-NaN window: NaN for movmean, +0 for
movsum), and Inf + -Inf in a window is the
hardware negative NaN. 'Endpoints', 'SamplePoints',
'omitmissing', case/space variants, dim >= 3, a
non-literal window/dimension, a window wider than
1000001, a matrix-literal or nested argument and
complex input stay with the interpreter; mixed
'omitnan' + 'includenan' keeps its error.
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
class TestAotMov191(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        # Bitwise, NaN sign included: the canonical
        # poison NaN and the hardware Inf-Inf NaN are
        # part of the semantics pinned here.
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected), src)

    def test_movmean_forms(self):
        # MathWorks' example series, shrink endpoints.
        self.check("a=[4 8 6 -1 -2 -3 -1 3 4 5];"
                   " b=movmean(a,3); r=b(1);", 6.0)
        self.check("a=[4 8 6 -1 -2 -3 -1 3 4 5];"
                   " b=movmean(a,3); r=b(10);", 4.5)
        # Even k centres on the element and its
        # predecessor: [1 1.5 2.5 3.5].
        self.check("a=[1 2 3 4]; b=movmean(a,2);"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);",
                   1178.5)
        # [kb kf] pair, [k] one-element, [0 0] identity
        # window, column pair.
        self.check("a=[1 2 3 4]; b=movmean(a,[0 2]);"
                   " r=b(1);", 2.0)
        self.check("a=[1 2 3 4]; b=movmean(a,[3]);"
                   " r=b(2);", 2.0)
        self.check("a=[1 2 3 4]; b=movmean(a,[0 0]);"
                   " r=b(3);", 3.0)
        self.check("a=[1 2 3 4]; b=movmean(a,[0;2]);"
                   " r=b(1);", 2.0)
        # Matrix: default dim 1, explicit dim 2, flag
        # before dim.
        self.check("a=[1 2;3 4]; b=movmean(a,3);"
                   " r=b(2)*10+b(4);", 23.0)
        self.check("a=[1 2;3 4]; b=movmean(a,3,2);"
                   " r=b(3)*10+b(4);", 18.5)
        self.check("a=[1 0/0;3 4];"
                   " b=movmean(a,3,'omitnan',2); r=b(3);",
                   1.0)
        # Window wider than the slice shrinks to it.
        self.check("a=[1 2;3 4]; b=movmean(a,100);"
                   " r=b(2);", 2.0)
        self.check("a=[1 2 3]; b=movmean(a,1000001);"
                   " r=b(2);", 2.0)
        # Long-double divide before rounding.
        self.check("a=[1e308 1e308]; b=movmean(a,2);"
                   " r=b(2);", 1e308)
        self.check("a=[1e308 1e308]; b=movmean(a,2);"
                   " r=b(1);", 1e308)
        # In place: windows read the original series,
        # not the smoothed one.
        self.check("a=[1 2 3 4 5]; a=movmean(a,3);"
                   " r=a(2)*10+a(4);", 24.0)
        self.check("a=[1 2;3 4]; a=movmean(a,3,2);"
                   " r=a(3)*10+a(4);", 18.5)

    def test_movsum_forms(self):
        self.check("a=[1 2 3 4]; b=movsum(a,3);"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);",
                   3697.0)
        self.check("a=[1 2 3 4]; b=movsum(a,[1 0]);"
                   " r=b(4);", 7.0)
        self.check("a=[1 2;3 4]; b=movsum(a,3,1);"
                   " r=b(2)*10+b(4);", 46.0)
        # Overflow rounds to Inf; cancellation in long
        # double keeps the 1.
        self.check("a=[1e308 1e308]; b=movsum(a,2);"
                   " r=b(2);", math.inf)
        self.check("a=[1e308 -1e308 1]; b=movsum(a,3);"
                   " r=b(2);", 1.0)
        self.check("a=[1 2 3 4 5]; a=movsum(a,3);"
                   " r=a(3);", 9.0)

    def test_nan_inf_and_signed_zero(self):
        # Included by default: canonical positive NaN
        # poisons every window holding the NaN,
        # whatever its own sign.
        self.check("a=[1 -(0/0) 3]; b=movmean(a,3);"
                   " r=b(2);", math.nan)
        self.check("a=[1 -(0/0) 3]; b=movsum(a,3);"
                   " r=b(1);", math.nan)
        self.check("a=[1 0/0 3 4 5]; b=movmean(a,3);"
                   " r=b(5);", 4.5)
        # 'omitnan' drops it; repeated flag is a no-op.
        self.check("a=[1 -(0/0) 3];"
                   " b=movmean(a,3,'omitnan'); r=b(2);", 2.0)
        self.check("a=[1 0/0 3];"
                   " b=movmean(a,3,'omitnan','omitnan');"
                   " r=b(2);", 2.0)
        self.check("a=[1 0/0 3];"
                   " b=movsum(a,3,'includenan'); r=b(2);",
                   math.nan)
        # All-NaN window under 'omitnan'.
        self.check("a=[-(0/0) -(0/0)];"
                   " b=movmean(a,3,'omitnan'); r=b(1);",
                   math.nan)
        self.check("a=[0/0 0/0];"
                   " b=movsum(a,3,'omitnan'); r=b(1);", 0.0)
        # Inf stands; Inf + -Inf is the hardware
        # negative NaN (bits pinned by check()).
        self.check("a=[1/0 1]; b=movmean(a,3); r=b(1);",
                   math.inf)
        self.check("a=[1/0 -1/0]; b=movsum(a,2); r=b(2);")
        self.check("a=[1/0 -1/0]; b=movmean(a,2); r=b(2);")
        # A -0 window sums to +0: padding and the
        # pairwise seed are +0, as the interpreter's
        # filled window.
        self.check("a=[-0 -0]; b=movsum(a,1); r=1/b(1);",
                   math.inf)
        self.check("a=[-0 -0]; b=movsum(a,3); r=1/b(1);",
                   math.inf)
        self.check("a=[-0]; b=movmean(a,3); r=1/b(1);",
                   math.inf)
        self.check("a=[-0 -0 -0 -0 -0 -0 -0 -0 -0];"
                   " b=movsum(a,9); r=1/b(5);", math.inf)

    def test_scalar_forms(self):
        # Assignment from a scalar: the 1-by-1 case.
        self.check("x=5; b=movmean(x,3); r=b(1);", 5.0)
        self.check("x=-(0/0); b=movmean(x,3); r=b(1);",
                   math.nan)
        self.check("x=-(0/0); b=movsum(x,3,'omitnan');"
                   " r=b(1);", 0.0)
        self.check("x=-0; b=movsum(x,3); r=1/b(1);",
                   math.inf)
        # Scalar context: 1-by-1 array, and a scalar
        # inside an expression.
        self.check("a=[5]; r=movmean(a,3)+1;", 6.0)
        self.check("a=[-(0/0)]; r=movmean(a,3)+0;",
                   math.nan)
        self.check("x=-0; r=1/movmean(x,3);", math.inf)
        self.check("x=-(0/0); r=movsum(x,3,'omitnan')+0;",
                   0.0)

    def test_empty_shapes(self):
        for shape in ("zeros(0,3)", "zeros(3,0)",
                      "zeros(0,0)", "zeros(1,0)",
                      "zeros(0,1)"):
            for form in ("movmean(a,3)",
                         "movmean(a,3,2,'omitnan')",
                         "movsum(a,[2 1],1)",
                         "movsum(a,2)"):
                src = (f"a={shape}; b={form};"
                       " r=numel(b)+size(b,1)*10+size(b,2);")
                expected = float(run_source(src)
                                 .env["r"].ravel()[0])
                self.check(src, expected)

    def test_seeded_batch_bitwise(self):
        # 4000 seeded cases in one compiled program,
        # forms cycling movmean/movsum x windows
        # 1/2/3/9/21/[2 0]/[0 3] x dims default/1/2 x
        # omitnan/includenan/default; Inf/-Inf/NaN/
        # -(NaN)/-0/0 injected, exponents spread so
        # the pairwise grouping is exercised. Every
        # result element folded into two modular hashes
        # by exact sign/exponent/significand code (as
        # test_aot_187); equal hashes and disp output
        # against the interpreter. NaN code is
        # sign-blind here; NaN signs pinned above.
        src = (
            "s=987654321; h1=0; h2=0;"
            " for c=1:4000"
            " nr=1+mod(c,5); nc=1+mod(c*7,6);"
            " a=zeros(nr,nc);"
            " for k=1:nr*nc"
            " s=mod(s*48271,2147483647);"
            " v=mod(s,9)-4; t=mod(s,89);"
            " e=mod(s,61)-30;"
            " x=v*2^e;"
            " if t==0, x=1/0; elseif t==1, x=-1/0;"
            " elseif t==2, x=0/0; elseif t==3, x=-(0/0);"
            " elseif t==4, x=-0; elseif t==5, x=0; end"
            " a(k)=x; end"
            " d=mod(c,16);"
            " if d==0, b=movmean(a,3);"
            " elseif d==1, b=movmean(a,2,1);"
            " elseif d==2, b=movmean(a,9,2,'omitnan');"
            " elseif d==3, b=movsum(a,3);"
            " elseif d==4, b=movsum(a,[2 0],2);"
            " elseif d==5, b=movsum(a,[0 3],1,'omitnan');"
            " elseif d==6, b=movmean(a,21,'omitnan');"
            " elseif d==7, b=movsum(a,1);"
            " elseif d==8, b=movmean(a,[4 4],2);"
            " elseif d==9, b=movsum(a,9,1,'includenan');"
            " elseif d==10, b=movmean(a,5,2);"
            " elseif d==11, b=movsum(a,5,'omitnan');"
            " elseif d==12, a=movmean(a,3); b=a;"
            " elseif d==13, a=movsum(a,3,2,'omitnan'); b=a;"
            " elseif d==14, b=movmean(a,[0 0]);"
            " else b=movsum(a,2,1); end"
            " h1=mod(h1*1000003+size(b,1)*100+size(b,2),"
            "2147483647);"
            " h2=mod(h2*999983+size(b,1)*100+size(b,2),"
            "1000000007);"
            " for k=1:numel(b)"
            " x=b(k);"
            " if x~=x, code=4000001; sg=0; ex=0;"
            " elseif x==1/0, code=4000002; sg=0; ex=0;"
            " elseif x==-1/0, code=4000003; sg=0; ex=0;"
            " elseif x==0, code=4000004; sg=(1/x<0); ex=0;"
            " else sg=(x<0); ex=floor(log(abs(x))/log(2));"
            " mant=abs(x)/2^ex;"
            " while mant>=2, mant=mant/2; ex=ex+1; end"
            " while mant<1, mant=mant*2; ex=ex-1; end"
            " code=round(mant*4503599627370496); end"
            " h1=mod(h1*1000003+mod(code,2147483647)"
            "+sg*7+ex+2000,2147483647);"
            " h2=mod(h2*999983+mod(code,1000000007)"
            "+sg*13+ex+2000,1000000007);"
            " end end"
            " disp(h1); disp(h2); r=h1;")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            value, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        interp = run_source(src)
        self.assertEqual(bits(value),
                         bits(interp.env["r"].ravel()[0]))
        self.assertEqual(out.getvalue().splitlines(),
                         interp.output)

    def test_seeded_wide_windows_bitwise(self):
        # Wide windows across the pairwise boundaries
        # (128 block, halving above) on spread-exponent
        # data, both functions and dimensions: the
        # grouping witness a sequential sum would fail.
        fold = (
            " for k=1:numel(b)"
            " x=b(k);"
            " if x~=x, code=4000001; sg=0; ex=0;"
            " elseif x==1/0, code=4000002; sg=0; ex=0;"
            " elseif x==-1/0, code=4000003; sg=0; ex=0;"
            " elseif x==0, code=4000004; sg=(1/x<0); ex=0;"
            " else sg=(x<0); ex=floor(log(abs(x))/log(2));"
            " mant=abs(x)/2^ex;"
            " while mant>=2, mant=mant/2; ex=ex+1; end"
            " while mant<1, mant=mant*2; ex=ex-1; end"
            " code=round(mant*4503599627370496); end"
            " h1=mod(h1*1000003+mod(code,2147483647)"
            "+sg*7+ex+2000,2147483647);"
            " h2=mod(h2*999983+mod(code,1000000007)"
            "+sg*13+ex+2000,1000000007);"
            " end")
        src = (
            "s=123456789; h1=0; h2=0;"
            " a=zeros(1,300);"
            " for k=1:300"
            " s=mod(s*48271,2147483647);"
            " a(k)=(mod(s,17)-8)*2^(mod(s,161)-80); end"
            " a(7)=0/0; a(150)=-(0/0); a(299)=-0;"
            " b=movsum(a,128);" + fold +
            " b=movsum(a,129,'omitnan');" + fold +
            " b=movmean(a,200,'omitnan');" + fold +
            " b=movmean(a,[0 150]);" + fold +
            " b=movsum(a,[150 0],2,'omitnan');" + fold +
            " m=zeros(40,40);"
            " for k=1:1600"
            " s=mod(s*48271,2147483647);"
            " m(k)=(mod(s,13)-6)*2^(mod(s,121)-60); end"
            " b=movmean(m,37,1);" + fold +
            " b=movsum(m,37,2);" + fold +
            " disp(h1); disp(h2); r=h1;")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            value, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        interp = run_source(src)
        self.assertEqual(bits(value),
                         bits(interp.env["r"].ravel()[0]))
        self.assertEqual(out.getvalue().splitlines(),
                         interp.output)

    def test_fallbacks_stay_with_interpreter(self):
        # SamplePoints (Endpoints compiled since step 351),
        # omitmissing, case variants, dim >= 3,
        # non-literal window/dimension, a window over
        # the cap, matrix-literal and nested arguments.
        self.check("a=[1 2 3];"
                   " b=movmean(a,3,'Endpoints','discard');"
                   " r=numel(b);", 1.0, path="compiled")
        self.check("a=[1 2 3];"
                   " b=movmean(a,3,'Endpoints','fill');"
                   " r=b(2);", 2.0, path="compiled")
        self.check("a=[1 2 3];"
                   " b=movmean(a,3,'Endpoints',0); r=b(1);",
                   1.0, path="compiled")
        self.check("a=[1 2 3];"
                   " b=movmean(a,3,'SamplePoints',[1 2 3]);"
                   " r=b(2);", 2.0, path="interpreter")
        self.check("a=[1 0/0 3];"
                   " b=movmean(a,3,'omitmissing'); r=b(2);",
                   2.0, path="interpreter")
        self.check("a=[1 0/0 3]; b=movmean(a,3,'OMITNAN');"
                   " r=b(2);", 2.0, path="interpreter")
        self.check("a=[1 2 3]; b=movmean(a,3,3); r=b(2);",
                   2.0, path="interpreter")
        self.check("a=[1 2 3]; k=3; b=movmean(a,k);"
                   " r=b(2);", 2.0, path="interpreter")
        self.check("a=[1 2;3 4]; d=2;"
                   " b=movsum(a,3,d); r=b(3);", 3.0,
                   path="interpreter")
        self.check("a=[1 2 3]; b=movmean(a,1000002);"
                   " r=b(2);", 2.0, path="interpreter")
        self.check("b=movmean([1 2 3],3); r=b(2);", 2.0,
                   path="interpreter")
        self.check("a=[1 2 3];"
                   " b=movmean(movmean(a,3),3); r=b(2);",
                   2.0, path="interpreter")
        # Scalar context with an array result.
        self.check("a=[1 2 3]; r=movmean(a,3)+1;", 2.5,
                   path="interpreter")
        # A user function of the same name keeps the
        # interpreter's meaning.
        self.check("function y=movmean(x,k)\n y=x+k;\nend\n"
                   "a=[1 2]; b=movmean(a,3); r=b(1);", 4.0,
                   path="interpreter")
        # An array of the same name indexes, compiled
        # as any array indexing is.
        self.check("movmean=[10 20 30]; r=movmean(2);",
                   20.0)
        # Complex data never enters the real subset.
        value, path = run_aot(
            "a=[2+1i 4]; b=movmean(a,3); r=b(1);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(value, 3 + 0.5j)

    def test_errors_stand(self):
        for src in ("a=[1 2 3]; b=movmean(a,0); r=b(1);",
                    "a=[1 2 3]; b=movmean(a,2.5); r=b(1);",
                    "a=[1 2 3]; b=movmean(a,[-1 0]); r=b(1);",
                    "a=[1 2 3]; b=movmean(a); r=b(1);",
                    "a=[1 2 3]; b=movmean(a,3,1,2); r=b(1);",
                    "a=[1 2 3];"
                    " b=movmean(a,3,'omitnan','includenan');"
                    " r=b(1);",
                    "a=[1 2 3]; b=movsum(a,3,'x'); r=b(1);",
                    "a=[1 2 3]; b=movmean(a,3,0); r=b(1);"):
            with self.assertRaises(EvalError, msg=src):
                run_aot(src, "r")
            with self.assertRaises(EvalError, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing; before this
        # step the source fell back, so the interpreter
        # time is the pre-change time.
        src = ("a=zeros(1,500);"
               " for i=1:500, a(i)=mod(i*7919,500)/500; end"
               " s=0; for k=1:20, a(1)=k/10000;"
               " b=movmean(a,21);"
               " s=s+b(250)+b(500); end r=s;")
        interp_value = float(run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-mov191-") as td:
            bin_path = compile_binary(src, "r", workdir=td)
            out = subprocess.run([bin_path], capture_output=True,
                                 text=True)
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
                subprocess.run([bin_path], capture_output=True)
                binary_times.append(
                    (time.perf_counter() - start) * 1000.0)
            interp_ms = statistics.median(interp_times)
            binary_ms = statistics.median(binary_times)
        print(f"movmean hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary {binary_ms:.2f} ms,"
              f" {interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
