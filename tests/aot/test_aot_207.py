#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for movprod in the AOT subset
(Plan-2 step 207).

Before this step `a=[1 2 3]; b=movprod(a,3);`
fell back to the interpreter: movmean/movsum
compiled in step 191, movstd/movvar in step 195,
movmin/movmax in step 199 and movmedian/movmad
in step 203, but the product form -- the last
mov* the interpreter defines -- did not. Now
movprod with a literal fixed window -- scalar k
or [kb kf] -- an optional literal dim 1 or 2 and
an exact 'omitnan'/'includenan' flag in any order
after the window compiles, assignment and scalar
forms alike. There is no weight: movprod(a,k,1)
is dim 1 and movprod(a,k,2) is dim 2, as the
interpreter's _mov_builtin has it.

Semantics are the interpreter's _mov_stat with
shrink endpoints, probed before implementation
and replicated exactly: the window product is
its _scaled_prod over the full fixed-width
window with uncounted positions (shrunk-away
padding, an omitted NaN) filled with 1 -- frexp
mantissas multiplied in long double in blocks of
512 over the width, exponents added as integers,
one ldexp rounding -- so
movprod([1e200 1e200 1e-200],3) is 1e200 at the
centre and Inf at the first position, where the
window truly overflows, and a zero factor keeps
its sign, flipping with each later negative
factor. NaN is INCLUDED by default and poisons
every window holding one with the canonical
positive NaN whatever the NaN's sign, 'omitnan'
drops it (a repeated flag is its no-op), and an
all-NaN omitted window is 1. A counted Inf
anywhere in any slice's window at a position --
_scaled_prod's whole-window-matrix non-finite
check, other slices included -- switches every
slice at that position to the plain double
product in window order, so 0 * Inf is the
negative NaN and a neighbouring slice's
[1e200 1e200 1e-200] window is Inf beside an Inf
in the other slice and 1e200 without one. A
scalar movprod(x,k,...) is x itself, -0 and Inf
included, except a NaN x is the canonical NaN,
or 1 under 'omitnan'. 'Endpoints',
'SamplePoints', 'omitmissing', case variants,
dim >= 3, a non-literal window/dimension, a
window wider than 1000001, a matrix-literal or
nested argument and complex input stay with the
interpreter; mixed 'omitnan' + 'includenan' and
a doubled dimension keep their errors.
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
class TestAotMovprod207(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        # Bitwise, NaN sign included: the canonical
        # poison NaN, the negative NaN of 0 * Inf and
        # the signed zeros are part of the semantics
        # pinned here.
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected), src)

    def test_movprod_forms(self):
        self.check("a=[1 2 3 4]; b=movprod(a,3);"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);",
                   2852.0)
        # Even k centres on the element and its
        # predecessor; shrink ends are one-element
        # windows.
        self.check("a=[1 2 3 4]; b=movprod(a,2);"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);",
                   1272.0)
        # [kb kf] pair, [k] one-element, [0 0] identity
        # window, column pair.
        self.check("a=[1 2 3 4]; b=movprod(a,[0 2]);"
                   " r=b(1)*10+b(4);", 64.0)
        self.check("a=[1 2 3 4]; b=movprod(a,[3]);"
                   " r=b(2);", 6.0)
        self.check("a=[1 2 3 4]; b=movprod(a,[0 0]);"
                   " r=b(3);", 3.0)
        self.check("a=[1 2 3 4]; b=movprod(a,[0;2]);"
                   " r=b(1);", 6.0)
        # Matrix: default dim 1, dim 2, flag before dim.
        self.check("a=[1 4;3 2]; b=movprod(a,3);"
                   " r=b(2)*10+b(4);", 38.0)
        self.check("a=[1 4;3 2]; b=movprod(a,3,2);"
                   " r=b(3)*10+b(4);", 46.0)
        self.check("a=[1 0/0;3 4];"
                   " b=movprod(a,3,'omitnan',2); r=b(3);",
                   1.0)
        self.check("a=[1 0/0;3 4]; b=movprod(a,3,2);"
                   " r=b(3);", math.nan)
        # No weight: 1 is dim 1, 2 is dim 2.
        self.check("a=[1 4;3 2]; b=movprod(a,3,1);"
                   " r=b(2);", 3.0)
        # Window wider than the slice shrinks to it.
        self.check("a=[1 4;3 2]; b=movprod(a,100);"
                   " r=b(2);", 3.0)
        self.check("a=[2 3 5]; b=movprod(a,1000001);"
                   " r=b(2);", 30.0)
        # In place: windows read the original series.
        self.check("a=[5 1 4 2 3]; a=movprod(a,3);"
                   " r=a(2)*10+a(4);", 224.0)
        self.check("a=[1 4;3 2]; a=movprod(a,3,2);"
                   " r=a(3)*10+a(4);", 46.0)

    def test_nan_inf_and_signed_zero(self):
        # Included by default, either NaN sign: the
        # canonical positive NaN.
        self.check("a=[2 -(0/0) 3]; b=movprod(a,3);"
                   " r=b(2);", math.nan)
        self.check("a=[2 0/0 3]; b=movprod(a,3); r=b(1);",
                   math.nan)
        # 'omitnan' drops it; repeated flag is a no-op.
        self.check("a=[2 0/0 3];"
                   " b=movprod(a,3,'omitnan','omitnan');"
                   " r=b(2);", 6.0)
        # 'includenan' said outright, same poison.
        self.check("a=[2 -(0/0) 3];"
                   " b=movprod(a,3,'includenan'); r=b(3);",
                   math.nan)
        # All-NaN window under 'omitnan': 1, the
        # product identity.
        self.check("a=[-(0/0) -(0/0)];"
                   " b=movprod(a,3,'omitnan'); r=b(1);",
                   1.0)
        # Scaled product: exponents cancel, a truly
        # overflowing window is Inf, an underflowing
        # one recovers.
        self.check("a=[1e200 1e200 1e-200];"
                   " b=movprod(a,3); r=b(2);", 1e200)
        self.check("a=[1e200 1e200 1e-200];"
                   " b=movprod(a,3); r=b(1);", math.inf)
        self.check("a=[1e-200 1e-200 1e200];"
                   " b=movprod(a,3); r=b(2);", 1e-200)
        self.check("a=[1e-200 1e-200 1e200];"
                   " b=movprod(a,3); r=b(1);", 0.0)
        # A counted Inf switches the window to the
        # plain product: 0 * Inf is the negative NaN
        # (bits pinned against the interpreter), and
        # the poison of an included NaN beside Inf
        # stays canonical, where 'omitnan' leaves the
        # plain negative NaN standing.
        self.check("a=[0 1/0 2]; b=movprod(a,3); r=b(2);")
        self.check("a=[1/0 0 -1]; b=movprod(a,3); r=b(2);")
        self.check("a=[-0 1/0]; b=movprod(a,2); r=b(2);")
        self.check("a=[0/0 1/0 0]; b=movprod(a,3);"
                   " r=b(2);", math.nan)
        self.check("a=[0/0 1/0 0];"
                   " b=movprod(a,3,'omitnan'); r=b(2);")
        self.check("a=[1/0 -2 3]; b=movprod(a,3); r=b(2);",
                   -math.inf)
        self.check("a=[1/0 -1/0]; b=movprod(a,2); r=b(2);",
                   -math.inf)
        # The plain switch is whole-matrix per
        # position: an Inf in the other row's window
        # makes this row's [1e200 1e200 1e-200] window
        # Inf; without it, or with the Inf outside
        # the position's windows, it is 1e200.
        self.check("a=[1/0 1 1;1e200 1e200 1e-200];"
                   " b=movprod(a,3,2); r=b(4);", math.inf)
        self.check("a=[1 1 1;1e200 1e200 1e-200];"
                   " b=movprod(a,3,2); r=b(4);", 1e200)
        self.check("a=[1 1 1 1 1/0;"
                   "1e200 1e200 1e-200 1 1];"
                   " b=movprod(a,3,2); r=b(4);", 1e200)
        self.check("a=[1/0 1e200;1 1e200;1 1e-200];"
                   " b=movprod(a,3,1); r=b(5);", math.inf)
        self.check("a=[1 1e200;1 1e200;1 1e-200];"
                   " b=movprod(a,3,1); r=b(5);", 1e200)
        # Signed zeros: a zero factor keeps its sign
        # and flips it with each later negative
        # factor. 1/r reads it back.
        self.check("a=[-0 2]; b=movprod(a,2); r=1/b(2);",
                   -math.inf)
        self.check("a=[-0 -2]; b=movprod(a,2); r=1/b(2);",
                   math.inf)
        self.check("a=[0 -2]; b=movprod(a,2); r=1/b(2);",
                   -math.inf)
        self.check("a=[-0 -2 -3]; b=movprod(a,3);"
                   " r=1/b(2);", -math.inf)
        # Subnormals scale exactly.
        self.check("a=[5e-324 2]; b=movprod(a,2); r=b(2);",
                   1e-323)
        self.check("a=[5e-324 0.5]; b=movprod(a,2);"
                   " r=b(2);", 0.0)

    def test_scalar_forms(self):
        # Assignment from a scalar: x itself, -0 and
        # Inf included; a NaN the canonical NaN, or 1
        # under 'omitnan'.
        self.check("x=5; b=movprod(x,3); r=b(1);", 5.0)
        self.check("x=-0; b=movprod(x,3); r=1/b(1);",
                   -math.inf)
        self.check("x=1/0; b=movprod(x,3); r=b(1);",
                   math.inf)
        self.check("x=-1/0; b=movprod(x,3); r=b(1);",
                   -math.inf)
        self.check("x=-(0/0); b=movprod(x,3); r=b(1);",
                   math.nan)
        self.check("x=-(0/0); b=movprod(x,3,'omitnan');"
                   " r=b(1);", 1.0)
        # Scalar context: 1-by-1 array, and a scalar
        # inside an expression.
        self.check("a=[5]; r=movprod(a,3)+1;", 6.0)
        self.check("a=[-(0/0)];"
                   " r=movprod(a,3,'omitnan')+0;", 1.0)
        self.check("x=-0; r=1/movprod(x,3);", -math.inf)
        self.check("x=5; r=movprod(x,3)+1;", 6.0)
        self.check("x=-1/0; r=movprod(x,3)+0;", -math.inf)

    def test_empty_shapes(self):
        for shape in ("zeros(0,3)", "zeros(3,0)",
                      "zeros(0,0)", "zeros(1,0)",
                      "zeros(0,1)"):
            for form in ("movprod(a,3)",
                         "movprod(a,3,2,'omitnan')",
                         "movprod(a,[2 1],1)"):
                src = (f"a={shape}; b={form};"
                       " r=numel(b)+size(b,1)*10+size(b,2);")
                expected = float(run_source(src)
                                 .env["r"].ravel()[0])
                self.check(src, expected)

    def test_seeded_batch_bitwise(self):
        # 4000 seeded cases in one compiled program,
        # forms cycling windows 1/2/3/5/9/21/[2 0]/
        # [0 3]/[0 0]/[4 4] x dims default/1/2 x
        # default-include/omitnan/includenan, in
        # place included; Inf/-Inf/NaN/-(NaN)/-0/+0/
        # subnormal injected, so the plain-product
        # switch (cross-slice included) and the
        # poison both fire. Every result element
        # folded into two modular hashes by exact
        # sign/exponent/significand code (as
        # test_aot_203, the zero sign folded in);
        # equal hashes and disp output against the
        # interpreter. NaN code is sign-blind here;
        # NaN signs pinned above.
        src = (
            "s=987654321; h1=0; h2=0;"
            " for c=1:4000"
            " nr=1+mod(c,5); nc=1+mod(c*7,6);"
            " a=zeros(nr,nc);"
            " for k=1:nr*nc"
            " s=mod(s*48271,2147483647);"
            " v=mod(s,8)-4; if v>=0, v=v+1; end"
            " t=mod(s,89);"
            " e=mod(s,61)-30;"
            " x=v*2^e;"
            " if t==0, x=1/0; elseif t==1, x=-1/0;"
            " elseif t==2, x=0/0; elseif t==3, x=-(0/0);"
            " elseif t==4, x=-0; elseif t==5, x=5e-324;"
            " elseif t==6, x=0; end"
            " a(k)=x; end"
            " d=mod(c,16);"
            " if d==0, b=movprod(a,3);"
            " elseif d==1, b=movprod(a,2,1);"
            " elseif d==2, b=movprod(a,9,2,'omitnan');"
            " elseif d==3, b=movprod(a,3,2);"
            " elseif d==4, b=movprod(a,[2 0],2);"
            " elseif d==5, b=movprod(a,[0 3],1,'omitnan');"
            " elseif d==6, b=movprod(a,21);"
            " elseif d==7, b=movprod(a,1);"
            " elseif d==8, b=movprod(a,[4 4],2,'omitnan');"
            " elseif d==9, b=movprod(a,9,1);"
            " elseif d==10, b=movprod(a,5,'omitnan',2);"
            " elseif d==11, b=movprod(a,5,'includenan');"
            " elseif d==12, a=movprod(a,3); b=a;"
            " elseif d==13, a=movprod(a,3,2,'omitnan');"
            " b=a;"
            " elseif d==14, b=movprod(a,[0 0]);"
            " else b=movprod(a,2,1,'omitnan'); end"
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
        # Windows wider than the data, long reaches
        # in each direction, widths past the 512
        # block boundary of the scaled product, and
        # a matrix with a planted Inf/NaN so the
        # cross-slice plain switch fires at width:
        # the shrink, block and coupling witness.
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
            " v=mod(s,16)-8; if v>=0, v=v+1; end"
            " a(k)=v*2^(mod(s,21)-10); end"
            " a(7)=0/0; a(150)=-(0/0); a(299)=-0;"
            " a(151)=5e-324; a(200)=1/0;"
            " b=movprod(a,128);" + fold +
            " b=movprod(a,129,'omitnan');" + fold +
            " b=movprod(a,200,'omitnan');" + fold +
            " b=movprod(a,[0 150]);" + fold +
            " b=movprod(a,[150 0],2);" + fold +
            " b=movprod(a,1000,'omitnan');" + fold +
            " w=zeros(1,600);"
            " for k=1:600, w(k)=1.0000000001; end"
            " b=movprod(w,600);" + fold +
            " w(1)=1e200; w(600)=1e-200;"
            " b=movprod(w,601);" + fold +
            " m=zeros(40,40);"
            " for k=1:1600"
            " s=mod(s*48271,2147483647);"
            " v=mod(s,12)-6; if v>=0, v=v+1; end"
            " m(k)=v*2^(mod(s,21)-10); end"
            " m(1)=1/0; m(800)=0/0;"
            " b=movprod(m,37,1);" + fold +
            " b=movprod(m,37,2,'omitnan');" + fold +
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
        # non-literal window/dimension, a window over
        # the cap, matrix-literal and nested arguments.
        self.check("a=[1 2 3];"
                   " b=movprod(a,3,'Endpoints','discard');"
                   " r=numel(b);", 1.0, path="interpreter")
        # 'fill' pads with NaN, which the default
        # includenan then poisons.
        self.check("a=[1 2 3];"
                   " b=movprod(a,3,'Endpoints','fill');"
                   " r=b(1);", math.nan, path="interpreter")
        self.check("a=[1 2 3];"
                   " b=movprod(a,3,'Endpoints',0);"
                   " r=b(1);", 0.0, path="interpreter")
        self.check("a=[1 2 3];"
                   " b=movprod(a,3,'SamplePoints',[1 2 3]);"
                   " r=b(2);", 6.0, path="interpreter")
        self.check("a=[1 0/0 3];"
                   " b=movprod(a,3,'omitmissing'); r=b(2);",
                   3.0, path="interpreter")
        self.check("a=[1 0/0 3];"
                   " b=movprod(a,3,'OMITNAN'); r=b(2);",
                   3.0, path="interpreter")
        # dim 3 is a per-element window: the element
        # itself, a NaN element poisoned canonical.
        self.check("a=[1 2 3]; b=movprod(a,3,3); r=b(2);",
                   2.0, path="interpreter")
        self.check("a=[1 -(0/0) 3]; b=movprod(a,3,3);"
                   " r=b(2);", path="interpreter")
        self.check("a=[1 2 3]; k=3; b=movprod(a,k);"
                   " r=b(2);", 6.0, path="interpreter")
        self.check("a=[1 2;3 4]; d=2;"
                   " b=movprod(a,3,d); r=b(3);",
                   path="interpreter")
        self.check("a=[1 2 3]; b=movprod(a,1000002);"
                   " r=b(2);", 6.0, path="interpreter")
        self.check("b=movprod([1 2 3],3); r=b(2);", 6.0,
                   path="interpreter")
        self.check("a=[1 2 3];"
                   " b=movprod(movprod(a,3),3); r=b(2);",
                   path="interpreter")
        # Scalar context with an array result.
        self.check("a=[1 2 3]; r=movprod(a,3)+1;",
                   path="interpreter")
        # A user function of the same name keeps the
        # interpreter's meaning.
        self.check("function y=movprod(x,k)\n y=x+k;\nend\n"
                   "a=[1 2]; b=movprod(a,3); r=b(1);", 4.0,
                   path="interpreter")
        # An array of the same name indexes, compiled
        # as any array indexing is.
        self.check("movprod=[10 20 30]; r=movprod(2);",
                   20.0)
        # Complex data never enters the real subset.
        value, path = run_aot(
            "a=[2+1i 4]; b=movprod(a,3); r=b(1);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(
            value,
            run_source("a=[2+1i 4]; b=movprod(a,3);"
                       " r=b(1);").env["r"].ravel()[0])

    def test_errors_stand(self):
        for src in ("a=[1 2 3]; b=movprod(a,0); r=b(1);",
                    "a=[1 2 3]; b=movprod(a,2.5); r=b(1);",
                    "a=[1 2 3]; b=movprod(a,[-1 0]); r=b(1);",
                    "a=[1 2 3]; b=movprod(a); r=b(1);",
                    # No weight: 0 is the dim error, and
                    # 1 then 2 is a doubled dimension.
                    "a=[1 2 3]; b=movprod(a,3,0); r=b(1);",
                    "a=[1 2 3]; b=movprod(a,3,1,2); r=b(1);",
                    "a=[1 2 3]; b=movprod(a,3,[]);"
                    " r=b(1);",
                    "a=[1 2 3];"
                    " b=movprod(a,3,'omitnan','includenan');"
                    " r=b(1);",
                    "a=[1 2 3]; b=movprod(a,3,'x'); r=b(1);"):
            with self.assertRaises(EvalError, msg=src):
                run_aot(src, "r")
            with self.assertRaises(EvalError, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing; before this
        # step the source fell back, so the interpreter
        # time is the pre-change time.
        src = ("a=zeros(1,500);"
               " for i=1:500, a(i)=0.9+mod(i*7919,500)/5000;"
               " end"
               " s=0; for k=1:20, a(1)=0.9+k/10000;"
               " b=movprod(a,21);"
               " s=s+b(250)+b(500); end r=s;")
        interp_value = float(run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-movprod207-") as td:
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
        print(f"movprod hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary {binary_ms:.2f} ms,"
              f" {interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
