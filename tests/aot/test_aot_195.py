#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for movstd/movvar in the AOT subset
(Plan-2 step 195).

Before this step `a=[1 2 3]; b=movstd(a,3);`
fell back to the interpreter (probed: path
"interpreter", r=1; movvar likewise): movmean/movsum
compiled in step 191 but no dispersion form did.
Now movstd/movvar with a literal fixed window --
scalar k or [kb kf] -- an optional literal weight
w 0 or 1 immediately after the window, an optional
literal dim 1 or 2 and an exact
'omitnan'/'includenan' flag compile, assignment and
scalar forms alike. The weight is positional as the
interpreter's _mov_builtin has it: movstd(a,k,1) is
w=1, not dim 1; movstd(a,k,0,2) is w=0, dim 2;
movstd(a,k,2) is its w error, not dim 2; a flag
first means w=0 and a following 1/2 is the dim.

Semantics are the interpreter's _mov_stat with
shrink endpoints, probed before implementation and
replicated exactly: the window mean is the pairwise
long-double sum over the full fixed-width window
with uncounted positions (shrunk-away padding, an
omitted NaN) filled with +0, divided by the counted
number; each counted deviation's absolute square
(uncounted positions +0) accumulates in the same
pairwise long-double order over the full width; the
ratio divides by cnt under w=1 and by max(cnt-1,1)
under w=0; movstd takes sqrtl of the ratio before
the single double rounding. So
movstd([1e200 2e200],2) is finite while its movvar
is Inf, movstd([1e-200 2e-200],2) is nonzero, a
one-element window is +0, an all-NaN 'omitnan'
window and any Inf window are the canonical
positive NaN (the interpreter's abs of the
deviation; -O2 rewrites fabsl(d)*fabsl(d) as d*d
and flips that NaN's sign, probed, so the kernel
names the canonical NaN outright), and NaN included
by default poisons its window with that same
canonical NaN. 'Endpoints', 'SamplePoints',
'omitmissing', case variants, dim >= 3, a
non-literal window/weight/dimension, a matrix
weight ([0]/[1], which the interpreter accepts), a
window wider than 1000001, a matrix-literal or
nested argument, the two-output [s,mu] form and
complex input stay with the interpreter; mixed
'omitnan' + 'includenan' and w=2 keep their errors.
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
class TestAotMov195(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        # Bitwise, NaN sign included: the canonical
        # poison/Inf NaN is part of the semantics
        # pinned here.
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected), src)

    def test_movstd_forms(self):
        self.check("a=[1 2 3]; b=movstd(a,3); r=b(2);", 1.0)
        # w=1 divides by cnt, not cnt-1.
        self.check("a=[1 2 3]; b=movstd(a,3,1); r=b(2);",
                   math.sqrt(2.0 / 3.0))
        # Even k centres on the element and its
        # predecessor; shrink ends are one-element
        # windows, hence +0.
        self.check("a=[1 2 3 4]; b=movstd(a,2);"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);")
        self.check("a=[1 2 3 4]; b=movstd(a,2); r=1/b(1);",
                   math.inf)
        # [kb kf] pair, [k] one-element, [0 0] identity
        # window (one counted element: +0), column pair.
        self.check("a=[1 2 3 4]; b=movstd(a,[0 2],1);"
                   " r=b(1);")
        self.check("a=[1 2 3 4]; b=movstd(a,[3]); r=b(2);",
                   1.0)
        self.check("a=[1 2 3 4]; b=movstd(a,[0 0]);"
                   " r=1/b(3);", math.inf)
        self.check("a=[1 2 3 4]; b=movstd(a,[0;2]);"
                   " r=b(1);", 1.0)
        # Matrix: default dim 1, w then dim 2, flag
        # before dim (w defaults to 0).
        self.check("a=[1 2;3 4]; b=movstd(a,3);"
                   " r=b(2)*10+b(4);")
        self.check("a=[1 2;3 4]; b=movstd(a,3,0,2);"
                   " r=b(3)*10+b(4);")
        # b(3) is row 1, column 2: its dim-2 window
        # [1 NaN] omits to one element, hence +0.
        self.check("a=[1 0/0;3 4];"
                   " b=movstd(a,3,'omitnan',2); r=b(3);",
                   0.0)
        self.check("a=[1 2;3 4];"
                   " b=movstd(a,3,1,2,'omitnan'); r=b(3);",
                   0.5)
        # Window wider than the slice shrinks to it.
        self.check("a=[1 2;3 4]; b=movstd(a,100); r=b(2);")
        self.check("a=[1 2 3]; b=movstd(a,1000001);"
                   " r=b(2);", 1.0)
        # sqrtl before the double rounding: std finite
        # where var overflows, nonzero where the
        # squared deviations underflow double.
        self.check("a=[1e200 2e200]; b=movstd(a,2); r=b(2);")
        self.check("a=[1e-200 2e-200]; b=movstd(a,2);"
                   " r=b(2);")
        # In place: windows read the original series.
        self.check("a=[1 2 3 4 5]; a=movstd(a,3);"
                   " r=a(2)*10+a(4);", 11.0)
        self.check("a=[1 2;3 4]; a=movstd(a,3,0,2);"
                   " r=a(3)*10+a(4);")

    def test_movvar_forms(self):
        self.check("a=[1 2 3]; b=movvar(a,3); r=b(2);", 1.0)
        self.check("a=[1 2 3]; b=movvar(a,3,1); r=b(2);",
                   2.0 / 3.0)
        self.check("a=[1 2 3 4]; b=movvar(a,[1 0]); r=b(4);",
                   0.5)
        self.check("a=[1 2;3 4]; b=movvar(a,3,0,1);"
                   " r=b(2)*10+b(4);")
        # The true variance overflows double: Inf.
        self.check("a=[1e200 2e200]; b=movvar(a,2); r=b(2);",
                   math.inf)
        self.check("a=[1 2 3 4 5]; a=movvar(a,3); r=a(3);",
                   1.0)

    def test_nan_inf_and_signed_zero(self):
        # Included by default: canonical positive NaN
        # poisons every window holding the NaN,
        # whatever its own sign.
        self.check("a=[1 -(0/0) 3]; b=movstd(a,3); r=b(2);",
                   math.nan)
        self.check("a=[1 -(0/0) 3]; b=movvar(a,3); r=b(1);",
                   math.nan)
        self.check("a=[1 0/0 3 4 5]; b=movstd(a,3); r=b(5);",
                   math.sqrt(0.5))
        # 'omitnan' drops it; repeated flag is a no-op.
        self.check("a=[1 -(0/0) 3];"
                   " b=movstd(a,3,'omitnan'); r=b(2);",
                   math.sqrt(2.0))
        self.check("a=[1 0/0 3];"
                   " b=movvar(a,3,0,'omitnan','omitnan');"
                   " r=b(2);", 2.0)
        self.check("a=[1 0/0 3];"
                   " b=movstd(a,3,'includenan'); r=b(2);",
                   math.nan)
        # All-NaN window under 'omitnan': canonical NaN
        # for both (no identity element, unlike movsum).
        self.check("a=[-(0/0) -(0/0)];"
                   " b=movstd(a,3,'omitnan'); r=b(1);",
                   math.nan)
        self.check("a=[0/0 0/0];"
                   " b=movvar(a,3,'omitnan'); r=b(1);",
                   math.nan)
        # Any Inf window is the canonical positive NaN,
        # bits pinned by check(): the deviation is NaN
        # and the interpreter's abs makes it positive.
        self.check("a=[1/0 1]; b=movstd(a,2); r=b(2);",
                   math.nan)
        self.check("a=[1/0 -1/0]; b=movvar(a,2); r=b(2);",
                   math.nan)
        self.check("a=[-1/0 1]; b=movstd(a,3); r=b(1);",
                   math.nan)
        self.check("a=[1/0 1/0 1]; b=movstd(a,3); r=b(2);",
                   math.nan)
        # A constant window is +0, signed zeros included.
        self.check("a=[5 5 5]; b=movstd(a,3); r=1/b(2);",
                   math.inf)
        self.check("a=[-0 -0]; b=movvar(a,3); r=1/b(1);",
                   math.inf)
        self.check("a=[-0 0]; b=movstd(a,2); r=1/b(2);",
                   math.inf)

    def test_scalar_forms(self):
        # Assignment from a scalar: +0 finite, canonical
        # NaN for NaN/Inf, either weight.
        self.check("x=5; b=movstd(x,3); r=b(1);", 0.0)
        self.check("x=5; b=movvar(x,3,1); r=1/b(1);",
                   math.inf)
        self.check("x=-(0/0); b=movstd(x,3); r=b(1);",
                   math.nan)
        self.check("x=0/0; b=movvar(x,3,'omitnan'); r=b(1);",
                   math.nan)
        self.check("x=1/0; b=movstd(x,3); r=b(1);", math.nan)
        self.check("x=-0; b=movvar(x,3); r=1/b(1);", math.inf)
        # Scalar context: 1-by-1 array, and a scalar
        # inside an expression.
        self.check("a=[5]; r=movstd(a,3)+1;", 1.0)
        self.check("a=[-(0/0)]; r=movstd(a,3)+0;", math.nan)
        self.check("x=-0; r=1/movvar(x,3);", math.inf)
        self.check("x=1/0; r=movstd(x,3,1)+0;", math.nan)

    def test_empty_shapes(self):
        for shape in ("zeros(0,3)", "zeros(3,0)",
                      "zeros(0,0)", "zeros(1,0)",
                      "zeros(0,1)"):
            for form in ("movstd(a,3)",
                         "movstd(a,3,1,2,'omitnan')",
                         "movvar(a,[2 1],0,1)",
                         "movvar(a,2)"):
                src = (f"a={shape}; b={form};"
                       " r=numel(b)+size(b,1)*10+size(b,2);")
                expected = float(run_source(src)
                                 .env["r"].ravel()[0])
                self.check(src, expected)

    def test_seeded_batch_bitwise(self):
        # 4000 seeded cases in one compiled program,
        # forms cycling movstd/movvar x windows
        # 1/2/3/9/21/[2 0]/[0 3]/[0 0] x weights
        # default/0/1 x dims default/1/2 x
        # omitnan/includenan/default, in place included;
        # Inf/-Inf/NaN/-(NaN)/-0/0 injected, exponents
        # spread so both pairwise groupings (mean sum
        # and squared-deviation sum) are exercised.
        # Every result element folded into two modular
        # hashes by exact sign/exponent/significand code
        # (as test_aot_191); equal hashes and disp output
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
            " if d==0, b=movstd(a,3);"
            " elseif d==1, b=movstd(a,2,1,1);"
            " elseif d==2, b=movstd(a,9,1,2,'omitnan');"
            " elseif d==3, b=movvar(a,3);"
            " elseif d==4, b=movvar(a,[2 0],1,2);"
            " elseif d==5, b=movvar(a,[0 3],0,1,'omitnan');"
            " elseif d==6, b=movstd(a,21,1,'omitnan');"
            " elseif d==7, b=movvar(a,1);"
            " elseif d==8, b=movstd(a,[4 4],0,2);"
            " elseif d==9, b=movvar(a,9,0,1,'includenan');"
            " elseif d==10, b=movstd(a,5,'omitnan',2);"
            " elseif d==11, b=movvar(a,5,1,'omitnan');"
            " elseif d==12, a=movstd(a,3); b=a;"
            " elseif d==13, a=movvar(a,3,1,2,'omitnan'); b=a;"
            " elseif d==14, b=movstd(a,[0 0]);"
            " else b=movvar(a,2,0,1); end"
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
        # data, both functions, weights and dimensions:
        # the grouping witness a sequential sum of
        # either pass would fail.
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
            " b=movstd(a,128);" + fold +
            " b=movvar(a,129,1,'omitnan');" + fold +
            " b=movstd(a,200,0,'omitnan');" + fold +
            " b=movvar(a,[0 150],1);" + fold +
            " b=movstd(a,[150 0],1,2,'omitnan');" + fold +
            " m=zeros(40,40);"
            " for k=1:1600"
            " s=mod(s*48271,2147483647);"
            " m(k)=(mod(s,13)-6)*2^(mod(s,121)-60); end"
            " b=movstd(m,37,0,1);" + fold +
            " b=movvar(m,37,1,2);" + fold +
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
        # Endpoints in every form, SamplePoints,
        # omitmissing, case variants, dim >= 3,
        # non-literal window/weight/dimension, a matrix
        # or signed-zero weight the interpreter accepts,
        # a window over the cap, matrix-literal and
        # nested arguments, the two-output form.
        self.check("a=[1 2 3];"
                   " b=movstd(a,3,0,'Endpoints','discard');"
                   " r=numel(b);", 1.0, path="interpreter")
        self.check("a=[1 2 3];"
                   " b=movstd(a,3,'Endpoints','fill');"
                   " r=b(2);", 1.0, path="interpreter")
        self.check("a=[1 2 3];"
                   " b=movvar(a,3,0,'Endpoints',0); r=b(1);",
                   path="interpreter")
        self.check("a=[1 2 3];"
                   " b=movstd(a,3,'SamplePoints',[1 2 3]);"
                   " r=b(2);", 1.0, path="interpreter")
        self.check("a=[1 0/0 3];"
                   " b=movstd(a,3,'omitmissing'); r=b(2);",
                   math.sqrt(2.0), path="interpreter")
        self.check("a=[1 0/0 3]; b=movstd(a,3,'OMITNAN');"
                   " r=b(2);", math.sqrt(2.0),
                   path="interpreter")
        # dim 3 is a per-element window: std +0.
        self.check("a=[1 2 3]; b=movstd(a,3,0,3); r=b(2);",
                   0.0, path="interpreter")
        self.check("a=[1 2 3]; k=3; b=movstd(a,k);"
                   " r=b(2);", 1.0, path="interpreter")
        self.check("a=[1 2 3]; w=1; b=movstd(a,3,w);"
                   " r=b(2);", path="interpreter")
        self.check("a=[1 2;3 4]; d=2;"
                   " b=movvar(a,3,0,d); r=b(3);",
                   path="interpreter")
        self.check("a=[1 2 3]; b=movstd(a,3,[0]); r=b(2);",
                   1.0, path="interpreter")
        self.check("a=[1 2 3]; b=movstd(a,3,-0); r=b(2);",
                   1.0, path="interpreter")
        self.check("a=[1 2 3]; b=movstd(a,1000002);"
                   " r=b(2);", 1.0, path="interpreter")
        self.check("b=movstd([1 2 3],3); r=b(2);", 1.0,
                   path="interpreter")
        self.check("a=[1 2 3];"
                   " b=movstd(movstd(a,3),3); r=b(2);",
                   path="interpreter")
        # Scalar context with an array result.
        self.check("a=[1 2 3]; r=movstd(a,3)+1;",
                   path="interpreter")
        # The documented second output stays with the
        # interpreter.
        self.check("a=[1 2 3]; [s,mu]=movstd(a,3);"
                   " r=s(2)+mu(2);", 3.0, path="interpreter")
        # A user function of the same name keeps the
        # interpreter's meaning.
        self.check("function y=movstd(x,k)\n y=x+k;\nend\n"
                   "a=[1 2]; b=movstd(a,3); r=b(1);", 4.0,
                   path="interpreter")
        # An array of the same name indexes, compiled
        # as any array indexing is.
        self.check("movstd=[10 20 30]; r=movstd(2);",
                   20.0)
        # Complex data never enters the real subset.
        value, path = run_aot(
            "a=[2+1i 4]; b=movstd(a,3); r=b(1);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(
            value,
            float(run_source("a=[2+1i 4]; b=movstd(a,3);"
                             " r=b(1);").env["r"].ravel()[0]))

    def test_errors_stand(self):
        for src in ("a=[1 2 3]; b=movstd(a,0); r=b(1);",
                    "a=[1 2 3]; b=movstd(a,2.5); r=b(1);",
                    "a=[1 2 3]; b=movstd(a,[-1 0]); r=b(1);",
                    "a=[1 2 3]; b=movstd(a); r=b(1);",
                    # w=2 is the weight error, not dim 2.
                    "a=[1 2 3]; b=movstd(a,3,2); r=b(1);",
                    "a=[1 2 3]; b=movvar(a,3,0.5); r=b(1);",
                    "a=[1 2 3]; b=movstd(a,3,[]); r=b(1);",
                    "a=[1 2 3]; b=movstd(a,3,0,1,2); r=b(1);",
                    "a=[1 2 3];"
                    " b=movstd(a,3,'omitnan','includenan');"
                    " r=b(1);",
                    "a=[1 2 3]; b=movvar(a,3,'x'); r=b(1);",
                    "a=[1 2 3]; b=movstd(a,3,0,0); r=b(1);"):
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
               " b=movstd(a,21);"
               " s=s+b(250)+b(500); end r=s;")
        interp_value = float(run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-mov195-") as td:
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
        print(f"movstd hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary {binary_ms:.2f} ms,"
              f" {interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
