#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for cumsum/cumprod in the AOT subset (step 271).

cumsum (step 163), cumprod (step 167) and 'omitnan'
(step 187) already compiled for array sources; the one
remaining gap, found by probing against the sibling
families (sort/diff/diag/cummin all compile it), was the
scalar-source assignment: `x=5; b=cumsum(x); r=b(1);`
and `x=5; b=cumprod(x,2); r=b(1);` fell back to the
interpreter. Now b = cumsum(x[, dim][, flags]) and the
cumprod kin compile as the 1-by-1 case: the element
itself, -0 and Inf included, a NaN under 'omitnan' the
canonical positive NaN, exactly the interpreter's
_cum_builtin. A non-literal or dim>=3 dimension, a
doubled dimension, cumsum(x,[]), a case/space flag
variant and complex input stay with the interpreter,
whose errors stand.

The array forms are re-pinned here as one family:
vector and matrix, dim literal 1/2 and the default
first non-singleton dimension, 'reverse'/'forward'/
'omitnan'/'includenan', in place, and the scalar
context (compiled only when the result is 1-by-1).
Semantics are the interpreter's, replicated exactly:
cumsum accumulates in long double seeded with the
slice's first element and rounds to double at every
position (cumsum([1e16 1 1 -1e16]) ends at 2, the
middle of cumsum([1e308 1e308 -1e308]) rounds to Inf
while the running value stays finite); cumprod carries
its exponent separately in blocks of 512
(cumprod([1e200 1e200 1e-200]) is [1e200 Inf 1e200]),
any non-finite element anywhere switching every slice
to the plain double product. A cumprod zero extent
along the operating dimension is the interpreter's
reshape error and falls back so the error stands.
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
from mr import run_source

CC = shutil.which("cc") or shutil.which("gcc") \
    or shutil.which("clang")


def bits(x):
    return struct.pack(">d", float(x)).hex()


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotCum271(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        # Bitwise, as steps 163/167/187: one pre-existing
        # exception is a NaN created by 0/0 itself, whose
        # sign already differs between compiled code and
        # interpreter; a NaN result therefore checks as
        # NaN unless expected pins its sign (the
        # 'omitnan' canonical positive NaN, and the
        # Inf + -Inf negative NaN, agree in both paths).
        if math.isnan(interp):
            self.assertTrue(math.isnan(value), src)
            if expected is not None and math.isnan(expected):
                self.assertEqual(bits(value), bits(expected),
                                 src)
            return
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected), src)

    def test_scalar_source_assignment(self):
        # The step-271 form itself, both functions, every
        # literal dim and flag spelling the subset allows.
        for fn in ("cumsum", "cumprod"):
            for tail in ("", ",1", ",2", ",'reverse'",
                         ",'forward'", ",'omitnan'",
                         ",'includenan'", ",1,'reverse'",
                         ",2,'omitnan','reverse'"):
                self.check(
                    f"x=5; b={fn}(x{tail});"
                    " r=b(1)+size(b,1)*10+size(b,2);", 16.0)
        # The element itself, bit for bit.
        self.check("x=-0; b=cumsum(x); r=1/b(1);", -math.inf)
        self.check("x=-0; b=cumprod(x,2,'reverse');"
                   " r=1/b(1);", -math.inf)
        self.check("x=1/0; b=cumsum(x); r=b(1);", math.inf)
        self.check("x=-1/0; b=cumprod(x); r=b(1);", -math.inf)
        self.check("x=5e-324; b=cumprod(x); r=b(1)/5e-324;",
                   1.0)
        # 'omitnan' on a scalar NaN: canonical positive.
        self.check("x=0/0; b=cumsum(x,'omitnan'); r=b(1);",
                   math.nan)
        self.check("x=0/0; b=cumprod(x,1,'omitnan'); r=b(1);",
                   math.nan)
        # Without it the NaN stands (sign is the 0/0
        # creation difference, not this step's).
        self.check("x=0/0; b=cumsum(x); r=b(1);")
        # The source scalar is unmodified; the result is
        # a real 1-by-1 array other forms can consume.
        self.check("x=5; b=cumsum(x); c=cumprod(b);"
                   " r=c(1)*10+x;", 55.0)
        self.check("x=5; b=cumsum(x); r=sum(b)+b(1);", 10.0)
        # A target never indexed keeps the scalar
        # assignment compiled since step 163 (no
        # regression); in place on a scalar stays with
        # the interpreter, as sort(x) in place does.
        self.check("x=5; r=cumsum(x);", 5.0)
        self.check("x=5; b=cumprod(x); r=b+1;", 6.0)
        self.check("x=5; x=cumsum(x); r=x(1);", 5.0,
                   path="interpreter")

    def test_vector_and_matrix_forms(self):
        self.check("a=[1 2 3 4]; b=cumsum(a);"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);",
                   1370.0)
        self.check("a=[1;2;3]; b=cumprod(a);"
                   " r=b(1)*100+b(2)*10+b(3);", 126.0)
        self.check("a=[1 2;3 4]; b=cumsum(a);"
                   " r=b(1,1)*1000+b(2,1)*100+b(1,2)*10"
                   "+b(2,2);", 1426.0)
        self.check("a=[1 2;3 4]; b=cumsum(a,2);"
                   " r=b(1,1)*1000+b(2,1)*100+b(1,2)*10"
                   "+b(2,2);", 1337.0)
        self.check("a=[1 2;3 4]; b=cumprod(a,1);"
                   " r=b(1,1)*1000+b(2,1)*100+b(1,2)*10"
                   "+b(2,2);", 1328.0)
        self.check("a=[1 2;3 4]; b=cumprod(a,2);"
                   " r=b(1,1)*1000+b(2,1)*100+b(1,2)*10"
                   "+b(2,2);", 1332.0)
        # Reverse and omitnan, both functions.
        self.check("a=[1 2 3]; b=cumsum(a,'reverse');"
                   " r=b(1)*100+b(2)*10+b(3);", 653.0)
        self.check("a=[2 3 4]; b=cumprod(a,2,'reverse');"
                   " r=b(1)*100+b(2)*10+b(3);", 2524.0)
        self.check("a=[1 0/0 3]; b=cumsum(a,'omitnan');"
                   " r=b(3);", 4.0)
        self.check("a=[2 0/0 3]; b=cumprod(a,'omitnan');"
                   " r=b(3);", 6.0)
        # In place, both dimensions.
        self.check("a=[1 2;3 4]; a=cumsum(a,1);"
                   " r=a(2,1)*10+a(2,2);", 46.0)
        self.check("a=[1 2;3 4]; a=cumprod(a,2);"
                   " r=a(1,2)*10+a(2,2);", 32.0)
        # Scalar context: only a 1-by-1 result compiles.
        self.check("x=5; r=cumsum(x,2)+1;", 6.0)
        self.check("a=[5]; r=cumprod(a)+1;", 6.0)
        self.check("a=[1 2;3 4]; r=cumsum(a)+0;", 1.0,
                   path="interpreter")

    def test_exact_accumulation(self):
        # Long-double cumsum: a double accumulate ends
        # at 0 here, the interpreter (and compiled) at 2.
        self.check("a=[1e16 1 1 -1e16]; b=cumsum(a); r=b(4);",
                   2.0)
        self.check("a=[1e308 1e308 -1e308]; b=cumsum(a);"
                   " r=b(2);", math.inf)
        self.check("a=[1e308 1e308 -1e308]; b=cumsum(a);"
                   " r=b(3)/1e308;", 1.0)
        self.check("a=[-0 -0]; b=cumsum(a); r=1/b(2);",
                   -math.inf)
        # Scaled cumprod: overflow and underflow recover.
        self.check("a=[1e200 1e200 1e-200]; b=cumprod(a);"
                   " r=b(2);", math.inf)
        self.check("a=[1e200 1e200 1e-200]; b=cumprod(a);"
                   " r=b(3)/1e200;", 1.0)
        self.check("a=[1e-200 1e-200 1e200]; b=cumprod(a);"
                   " r=b(3)/1e-200;", 1.0)
        # Signed zero factor flips with later negatives.
        self.check("a=[-0 -1 -1]; b=cumprod(a); r=1/b(3);",
                   -math.inf)
        # Non-finite anywhere: plain double product, so
        # 0 * Inf is NaN (negative in both paths).
        self.check("a=[0 1/0]; b=cumprod(a); r=b(2);",
                   -math.nan)
        self.check("a=[1/0 -1/0]; b=cumsum(a); r=b(2);",
                   -math.nan)

    def test_empty_shapes(self):
        for shape in ("zeros(0,3)", "zeros(3,0)",
                      "zeros(0,0)", "zeros(1,0)",
                      "zeros(0,1)"):
            for form in ("cumsum(a)", "cumsum(a,1)",
                         "cumsum(a,2,'omitnan')"):
                nr, nc = shape[6:-1].split(",")
                self.check(
                    f"a={shape}; b={form};"
                    " r=size(b,1)*10+size(b,2);",
                    float(nr) * 10 + float(nc))
        # cumprod empty with a nonzero operating extent
        # keeps its shape; a zero operating extent is the
        # interpreter's reshape error (test_errors_stand).
        self.check("a=zeros(0,3); b=cumprod(a,2);"
                   " r=size(b,1)*10+size(b,2);", 3.0)
        self.check("a=zeros(3,0); b=cumprod(a,1);"
                   " r=size(b,1)*10+size(b,2);", 30.0)
        self.check("a=zeros(0,3); b=cumprod(a);"
                   " r=size(b,1)*10+size(b,2);", 3.0)

    def test_seeded_batch_bitwise(self):
        # 4000 seeded array cases in one compiled
        # program, the step-263/267 exact-hash method:
        # shapes cycle extents 0..5 by 0..6 (empty,
        # vector, matrix, 1-by-1), twelve forms cycle
        # both functions over default/dim 1/dim 2/
        # reverse/omitnan (a cumprod zero operating
        # extent is rerouted to a form the interpreter
        # answers; that error is pinned separately).
        # Inf/-Inf/NaN/-(NaN)/-0/0 and 1e150/1e-150/1e16
        # scales injected, so overflow, underflow
        # recovery and the plain-product switch all
        # occur. Result shape and every element folded
        # into two modular hashes by an exact code;
        # equal hashes and disp output against the
        # interpreter. (NaN code sign-blind, as 267:
        # the 0/0 creation sign differs pre-existing.)
        # Then 1000 seeded scalar-source cases (the
        # step-271 form) hashed the same way.
        src = (
            "s=987654321; h1=0; h2=0;"
            " for c=1:4000"
            " nr=mod(c,6); nc=mod(c*7,7);"
            " a=zeros(nr,nc);"
            " for k=1:nr*nc"
            " s=mod(s*48271,2147483647);"
            " v=mod(s,9)-4; t=mod(s,89);"
            " e=mod(s,7)-3;"
            " x=v*2^e;"
            " if t==0, x=1/0; elseif t==1, x=-1/0;"
            " elseif t==2, x=0/0; elseif t==3, x=-(0/0);"
            " elseif t==4, x=-0; elseif t==5, x=0;"
            " elseif t==6, x=v*1e150;"
            " elseif t==7, x=v*1e-150;"
            " elseif t==8, x=v*1e16; end"
            " a(k)=x; end"
            " f=mod(c,12);"
            " if nr==0 && nc==0, b=cumsum(a);"
            " elseif nr==0 && f>=6, b=cumprod(a,2);"
            " elseif nc==0 && f>=6, b=cumprod(a,1);"
            " elseif f==0, b=cumsum(a);"
            " elseif f==1, b=cumsum(a,1);"
            " elseif f==2, b=cumsum(a,2);"
            " elseif f==3, b=cumsum(a,'reverse');"
            " elseif f==4, b=cumsum(a,'omitnan');"
            " elseif f==5, b=cumsum(a,2,'reverse',"
            "'omitnan');"
            " elseif f==6, b=cumprod(a);"
            " elseif f==7, b=cumprod(a,1);"
            " elseif f==8, b=cumprod(a,2);"
            " elseif f==9, b=cumprod(a,'reverse');"
            " elseif f==10, b=cumprod(a,'omitnan');"
            " else b=cumprod(a,1,'reverse','omitnan');"
            " end"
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
            " for c=1:1000"
            " s=mod(s*48271,2147483647);"
            " v=mod(s,9)-4; t=mod(s,89);"
            " x=v*2^(mod(s,7)-3);"
            " if t==0, x=1/0; elseif t==1, x=-1/0;"
            " elseif t==2, x=0/0; elseif t==3, x=-(0/0);"
            " elseif t==4, x=-0; elseif t==5, x=0;"
            " elseif t==6, x=v*1e150;"
            " elseif t==7, x=v*1e-150; end"
            " f=mod(c,8);"
            " if f==0, b=cumsum(x);"
            " elseif f==1, b=cumsum(x,1);"
            " elseif f==2, b=cumsum(x,2,'reverse');"
            " elseif f==3, b=cumsum(x,'omitnan');"
            " elseif f==4, b=cumprod(x);"
            " elseif f==5, b=cumprod(x,2);"
            " elseif f==6, b=cumprod(x,1,'reverse');"
            " else b=cumprod(x,'omitnan'); end"
            " y=b(1);"
            " if y~=y, code=4000001; sg=0; ex=0;"
            " elseif y==1/0, code=4000002; sg=0; ex=0;"
            " elseif y==-1/0, code=4000003; sg=0; ex=0;"
            " elseif y==0, code=4000004; sg=(1/y<0); ex=0;"
            " else sg=(y<0); ex=floor(log(abs(y))/log(2));"
            " mant=abs(y)/2^ex;"
            " while mant>=2, mant=mant/2; ex=ex+1; end"
            " while mant<1, mant=mant*2; ex=ex-1; end"
            " code=round(mant*4503599627370496); end"
            " h1=mod(h1*1000003+mod(code,2147483647)"
            "+sg*7+ex+2000,2147483647);"
            " h2=mod(h2*999983+mod(code,1000000007)"
            "+sg*13+ex+2000,1000000007);"
            " end"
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

    def test_shadowing_keeps_interpreter_meaning(self):
        self.check("r=cumsum(3);\nfunction y=cumsum(x)\n"
                   " y=x+10;\nend\n", 13.0)
        self.check("cumsum=[7 8]; r=cumsum(2);", 8.0)
        self.check("r=f(3);\nfunction y=f(x)\n"
                   " b=cumsum(x); y=b(1)+1;\nend\n", 4.0)

    def test_fallbacks_stay_with_interpreter(self):
        # Non-literal dim, dim >= 3 (identity copy),
        # cumsum(a,[]), doubled dim, matrix-literal or
        # nested argument, case/space flag variant.
        self.check("a=[1 2;3 4]; d=1; b=cumsum(a,d);"
                   " r=b(2,1);", 4.0, path="interpreter")
        self.check("x=5; d=2; b=cumprod(x,d); r=b(1);",
                   5.0, path="interpreter")
        self.check("a=[1 2;3 4]; b=cumsum(a,3); r=b(2,2);",
                   4.0, path="interpreter")
        self.check("x=5; b=cumsum(x,3); r=b(1);", 5.0,
                   path="interpreter")
        self.check("b=cumsum([1 2 3]); r=b(3);", 6.0,
                   path="interpreter")
        self.check("a=[1 2 3]; b=cumsum(cumsum(a)); r=b(3);",
                   10.0, path="interpreter")
        self.check("a=[1 2;3 4]; b=cumsum(a'); r=b(2,2);",
                   7.0, path="interpreter")
        self.check("a=[1 2 3]; b=cumsum(a,'Reverse');"
                   " r=b(1);", 6.0, path="interpreter")
        # Complex data never enters the real subset.
        value, path = run_aot(
            "a=[3+4i 0]; b=cumsum(a); r=real(b(1));", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(value, 3.0)
        value, path = run_aot(
            "x=3+4i; b=cumprod(x); r=real(b(1));", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(value, 3.0)

    def test_errors_stand(self):
        for src in ("b=cumsum(); r=1;",
                    "b=cumprod(); r=1;",
                    "a=[1 2]; b=cumsum(a,0); r=b(1);",
                    "a=[1 2]; b=cumsum(a,1.5); r=b(1);",
                    "a=[1 2]; b=cumsum(a,'bogus'); r=b(1);",
                    "a=[1 2]; b=cumsum(a,[]); r=b(1);",
                    "a=[1 2]; b=cumsum(a,1,2); r=b(1);",
                    "a=zeros(0,3); b=cumprod(a,1); r=1;",
                    "a=zeros(3,0); b=cumprod(a,2); r=1;",
                    "a=zeros(0,0); b=cumprod(a); r=1;",
                    "b=cumsum(y); r=b(1);"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing, interpreter
        # vs binary, same source; exact agreement first.
        # Before steps 163/167 this source fell back, so
        # the interpreter time is the pre-change time.
        src = ("a=zeros(20,20);"
               " for i=1:400,"
               " a(i)=1+(mod(i*7919,1000)-500)/1000000; end"
               " s=0; for k=1:2000, a(1)=1+k/10000000;"
               " b=cumsum(a,1); c=cumprod(a,2);"
               " s=s+b(20,20)+c(20,20); end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-cum271-") as td:
            bin_path = compile_binary(src, "r", workdir=td)
            out = subprocess.run([bin_path],
                                 capture_output=True,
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
                subprocess.run([bin_path],
                               capture_output=True)
                binary_times.append(
                    (time.perf_counter() - start) * 1000.0)
            interp_ms = statistics.median(interp_times)
            binary_ms = statistics.median(binary_times)
        print(f"cumsum+cumprod hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
