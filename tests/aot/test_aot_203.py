#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for movmedian/movmad in the AOT subset
(Plan-2 step 203).

Before this step `a=[1 2 3]; b=movmedian(a,3);`
fell back to the interpreter: movmean/movsum
compiled in step 191, movstd/movvar in step 195
and movmin/movmax in step 199, but no median form
did. Now movmedian/movmad with a literal fixed
window -- scalar k or [kb kf] -- an optional
literal dim 1 or 2 and an exact
'omitnan'/'includenan' flag in any order after the
window compile, assignment and scalar forms alike.
There is no weight: movmedian(a,k,1) is dim 1 and
movmedian(a,k,2) is dim 2, as the interpreter's
_mov_builtin has it. movmad came with the same
machinery: it is the same median taken over the
absolute deviations from the window median.

Semantics are the interpreter's _mov_stat with
shrink endpoints, probed before implementation and
replicated exactly: NaN is INCLUDED by default
(unlike movmin/movmax) and poisons every window
holding one with the canonical positive NaN
whatever the NaN's sign, 'omitnan' drops it (a
repeated flag is its no-op), and an all-NaN
omitted window is that same canonical NaN. An odd
counted window is its middle element itself; an
even one is the long-double mean of the two
middle elements rounded once, so
movmedian([1e308 1e308],2) is 1e308, an Inf/-Inf
pair is the negative NaN and a -0/-0 pair is -0.
movmad sorts the double absolute deviations from
that median (NaN deviations last, as np.sort has
them) and takes the same median of them; its NaN
-- an Inf window whose median is Inf or NaN --
carries np.sort's payload 0x7ff8000000000001 in
the interpreter for a counted window of two or
more and the canonical NaN for one element. The
payload cannot be observed through run_aot (the
binary prints NaN and the value is parsed back
canonical, as in step 199), so those cases pin
compiled path plus NaN-ness here; the compiled
kernel still produces the payload internally. An
odd movmedian window whose middle lands in a zero
block holding both +0 and -0 falls back to the
interpreter at run time, as median does in step
151 (np.sort leaves the equal zeros in
input-dependent order); movmad needs no such
guard, its deviations being sign-blind to the
median's zero, and compiles there. A scalar
movmedian(x,k,...) is x itself, -0 and Inf
included, except a NaN x is the canonical NaN; a
scalar movmad(x,k,...) is +0 for finite x and the
canonical NaN for NaN or Inf x. 'Endpoints',
'SamplePoints', 'omitmissing', case variants,
dim >= 3, a non-literal window/dimension, a
window wider than 1000001, a matrix-literal or
nested argument and complex input stay with the
interpreter; mixed 'omitnan' + 'includenan' and a
doubled dimension keep their errors.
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
class TestAotMov203(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        # Bitwise, NaN sign included: the canonical
        # poison/all-NaN NaN, the negative NaN of an
        # Inf/-Inf pair and the signed zeros are part
        # of the semantics pinned here.
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected), src)

    def check_nan(self, src):
        # movmad's Inf-window NaN: compiled path and
        # NaN on both sides; the interpreter's
        # np.sort payload cannot cross the binary's
        # printed output (see module docstring).
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, "compiled", src)
        self.assertTrue(math.isnan(value), src)
        self.assertTrue(math.isnan(
            float(run_source(src).env["r"].ravel()[0])), src)

    def test_movmedian_forms(self):
        self.check("a=[4 8 6 -1 -2 -3 3]; b=movmedian(a,3);"
                   " r=b(2)*100+b(5)*10+b(7);", 580.0)
        # Even k centres on the element and its
        # predecessor; shrink ends are one-element
        # windows, the even interior the mean of the
        # two middle elements.
        self.check("a=[3 1 4 2]; b=movmedian(a,2);"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);",
                   3228.0)
        # [kb kf] pair, [k] one-element, [0 0] identity
        # window, column pair.
        self.check("a=[3 1 4 2]; b=movmedian(a,[0 2]);"
                   " r=b(1)*10+b(4);", 32.0)
        self.check("a=[3 1 4 2]; b=movmedian(a,[3]);"
                   " r=b(2);", 3.0)
        self.check("a=[3 1 4 2]; b=movmedian(a,[0 0]);"
                   " r=b(3);", 4.0)
        self.check("a=[3 1 4 2]; b=movmedian(a,[0;2]);"
                   " r=b(1);", 3.0)
        # Matrix: default dim 1, dim 2, flag before dim.
        self.check("a=[1 4;3 2]; b=movmedian(a,3);"
                   " r=b(2)*10+b(4);", 23.0)
        self.check("a=[1 4;3 2]; b=movmedian(a,3,2);"
                   " r=b(3)*10+b(4);", 27.5)
        # b(3) is row 1, column 2: its dim-2 window
        # [1 NaN] poisons by default (NaN included,
        # unlike movmin) and omits under 'omitnan'.
        self.check("a=[1 0/0;3 4];"
                   " b=movmedian(a,3,'omitnan',2); r=b(3);",
                   1.0)
        self.check("a=[1 0/0;3 4]; b=movmedian(a,3,2);"
                   " r=b(3);", math.nan)
        # Window wider than the slice shrinks to it.
        self.check("a=[1 4;3 2]; b=movmedian(a,100);"
                   " r=b(2);", 2.0)
        self.check("a=[3 1 2]; b=movmedian(a,1000001);"
                   " r=b(2);", 2.0)
        # In place: windows read the original series.
        self.check("a=[5 1 4 2 3]; a=movmedian(a,3);"
                   " r=a(2)*10+a(4);", 43.0)
        self.check("a=[1 4;3 2]; a=movmedian(a,3,2);"
                   " r=a(3)*10+a(4);", 27.5)

    def test_movmad_forms(self):
        self.check("a=[1 2 3 4]; b=movmad(a,3);"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);",
                   610.5)
        self.check("a=[1 2 3 4]; b=movmad(a,2);"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);",
                   55.5)
        self.check("a=[1 4;3 2]; b=movmad(a,3);"
                   " r=b(2)*10+b(4);", 11.0)
        self.check("a=[1 4;3 2]; b=movmad(a,3,2);"
                   " r=b(3)*10+b(4);", 15.5)
        self.check("a=[5 1 4 2 3]; a=movmad(a,3);"
                   " r=a(2)*10+a(4);", 11.0)
        self.check("a=[3 1 4 2]; b=movmad(a,[0 0]);"
                   " r=b(3);", 0.0)

    def test_nan_inf_and_signed_zero(self):
        # Included by default, either NaN sign, both
        # functions: the canonical positive NaN.
        self.check("a=[4 -(0/0) 6]; b=movmedian(a,3);"
                   " r=b(2);", math.nan)
        self.check("a=[4 0/0 6]; b=movmad(a,3); r=b(2);",
                   math.nan)
        # 'omitnan' drops it; repeated flag is a no-op.
        self.check("a=[4 0/0 6];"
                   " b=movmedian(a,3,'omitnan','omitnan');"
                   " r=b(2);", 5.0)
        self.check("a=[4 0/0 6];"
                   " b=movmad(a,3,'omitnan'); r=b(2);", 1.0)
        # 'includenan' said outright, same poison.
        self.check("a=[4 -(0/0) 6];"
                   " b=movmedian(a,3,'includenan'); r=b(1);",
                   math.nan)
        self.check("a=[4 0/0 6 7 8];"
                   " b=movmedian(a,3,'includenan'); r=b(5);",
                   7.5)
        # All-NaN window under 'omitnan': canonical
        # positive NaN for both.
        self.check("a=[-(0/0) -(0/0)];"
                   " b=movmedian(a,3,'omitnan'); r=b(1);",
                   math.nan)
        self.check("a=[0/0 0/0];"
                   " b=movmad(a,3,'omitnan'); r=b(1);",
                   math.nan)
        # Inf is an ordinary end; the even mean is
        # long-double, rounded once.
        self.check("a=[1/0 1]; b=movmedian(a,2); r=b(2);",
                   math.inf)
        self.check("a=[1e308 1e308]; b=movmedian(a,2);"
                   " r=b(2);", 1e308)
        self.check("a=[0.1 0.2]; b=movmedian(a,2); r=b(2);")
        self.check("a=[1/0 -1/0 5]; b=movmedian(a,3);"
                   " r=b(2);", 5.0)
        # An Inf/-Inf pair: the negative NaN, bits
        # pinned against the interpreter by check().
        self.check("a=[1/0 -1/0]; b=movmedian(a,2);"
                   " r=b(2);")
        self.check("a=[-1/0 1/0]; b=movmedian(a,2);"
                   " r=b(2);")
        # A subnormal pair averages in long double:
        # 5e-324 with 0 is +0, with itself is itself.
        self.check("a=[5e-324 0]; b=movmedian(a,2);"
                   " r=1/b(2);", math.inf)
        self.check("a=[5e-324 5e-324]; b=movmedian(a,2);"
                   " r=b(2);", 5e-324)
        # Signed zeros: an even pair keeps -0 only
        # when both are -0; an odd single-sign zero
        # block keeps that sign. 1/r reads it back.
        self.check("a=[-0 -0]; b=movmedian(a,2);"
                   " r=1/b(2);", -math.inf)
        self.check("a=[-0 0]; b=movmedian(a,2);"
                   " r=1/b(2);", math.inf)
        self.check("a=[0 -0]; b=movmedian(a,2);"
                   " r=1/b(2);", math.inf)
        self.check("a=[-0 -0 5]; b=movmedian(a,3);"
                   " r=1/b(2);", -math.inf)
        self.check("a=[0 0 5]; b=movmedian(a,3);"
                   " r=1/b(2);", math.inf)
        self.check("a=[-5 -0 -0]; b=movmedian(a,3);"
                   " r=1/b(2);", -math.inf)
        # An odd middle in a both-sign zero block
        # falls back, as median does (step 151); the
        # interpreter's value stands either order.
        self.check("a=[-0 0 5]; b=movmedian(a,3);"
                   " r=1/b(2);", math.inf,
                   path="interpreter")
        self.check("a=[0 -0 5]; b=movmedian(a,3);"
                   " r=1/b(2);", -math.inf,
                   path="interpreter")
        # movmad is sign-blind there and compiles.
        self.check("a=[-0 0 5]; b=movmad(a,3); r=b(2);",
                   0.0)
        self.check("a=[-0 0]; b=movmad(a,2); r=1/b(2);",
                   math.inf)
        # movmad of an Inf window whose median is
        # Inf or NaN is NaN; a finite median beside
        # Inf is an ordinary deviation.
        self.check_nan("a=[1/0 1]; b=movmad(a,2); r=b(2);")
        self.check_nan("a=[1/0 1/0 1/0]; b=movmad(a,3);"
                       " r=b(2);")
        self.check_nan("a=[1/0 -1/0]; b=movmad(a,2);"
                       " r=b(2);")
        self.check("a=[1/0 2 3]; b=movmad(a,3); r=b(2);",
                   1.0)
        self.check("a=[1/0 -1/0 1]; b=movmad(a,3);"
                   " r=b(2);", math.inf)

    def test_scalar_forms(self):
        # Assignment from a scalar: movmedian is x
        # itself, -0 and Inf included, a NaN the
        # canonical NaN under either flag; movmad is
        # +0 finite, canonical NaN for NaN/Inf.
        self.check("x=5; b=movmedian(x,3); r=b(1);", 5.0)
        self.check("x=-0; b=movmedian(x,3); r=1/b(1);",
                   -math.inf)
        self.check("x=1/0; b=movmedian(x,3); r=b(1);",
                   math.inf)
        self.check("x=-(0/0); b=movmedian(x,3,'omitnan');"
                   " r=b(1);", math.nan)
        self.check("x=5; b=movmad(x,3); r=b(1);", 0.0)
        self.check("x=-0; b=movmad(x,3); r=1/b(1);",
                   math.inf)
        self.check("x=1/0; b=movmad(x,3); r=b(1);",
                   math.nan)
        self.check("x=-(0/0); b=movmad(x,3,'omitnan');"
                   " r=b(1);", math.nan)
        # Scalar context: 1-by-1 array, and a scalar
        # inside an expression.
        self.check("a=[5]; r=movmedian(a,3)+1;", 6.0)
        self.check("a=[-(0/0)]; r=movmad(a,3)+0;", math.nan)
        self.check("x=-0; r=1/movmedian(x,3);", -math.inf)
        self.check("x=5; r=movmad(x,3)+1;", 1.0)
        self.check("x=-1/0; r=movmedian(x,3)+0;", -math.inf)

    def test_empty_shapes(self):
        for shape in ("zeros(0,3)", "zeros(3,0)",
                      "zeros(0,0)", "zeros(1,0)",
                      "zeros(0,1)"):
            for form in ("movmedian(a,3)",
                         "movmedian(a,3,2,'omitnan')",
                         "movmad(a,[2 1],1)",
                         "movmad(a,2)"):
                src = (f"a={shape}; b={form};"
                       " r=numel(b)+size(b,1)*10+size(b,2);")
                expected = float(run_source(src)
                                 .env["r"].ravel()[0])
                self.check(src, expected)

    def test_seeded_batch_bitwise(self):
        # 4000 seeded cases in one compiled program,
        # forms cycling movmedian/movmad x windows
        # 1/2/3/5/9/21/[2 0]/[0 3]/[0 0]/[4 4] x dims
        # default/1/2 x default-include/omitnan/
        # includenan, in place included; Inf/-Inf/
        # NaN/-(NaN)/-0/subnormal injected and the
        # small value range makes ties frequent. No
        # +0 is generated (the base values are
        # nonzero), so no odd window lands in a
        # both-sign zero block and the batch stays
        # compiled; that case is pinned above as a
        # fallback. Every result element folded into
        # two modular hashes by exact sign/exponent/
        # significand code (as test_aot_199, the zero
        # sign folded in); equal hashes and disp
        # output against the interpreter. NaN code
        # is sign-blind here; NaN signs pinned above.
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
            " elseif t==4, x=-0; elseif t==5, x=5e-324; end"
            " a(k)=x; end"
            " d=mod(c,16);"
            " if d==0, b=movmedian(a,3);"
            " elseif d==1, b=movmad(a,2,1);"
            " elseif d==2, b=movmedian(a,9,2,'omitnan');"
            " elseif d==3, b=movmad(a,3);"
            " elseif d==4, b=movmedian(a,[2 0],2);"
            " elseif d==5, b=movmad(a,[0 3],1,'omitnan');"
            " elseif d==6, b=movmedian(a,21);"
            " elseif d==7, b=movmad(a,1);"
            " elseif d==8, b=movmedian(a,[4 4],2,'omitnan');"
            " elseif d==9, b=movmad(a,9,1);"
            " elseif d==10, b=movmedian(a,5,'omitnan',2);"
            " elseif d==11, b=movmad(a,5,'includenan');"
            " elseif d==12, a=movmedian(a,3); b=a;"
            " elseif d==13, a=movmad(a,3,2,'omitnan');"
            " b=a;"
            " elseif d==14, b=movmedian(a,[0 0]);"
            " else b=movmad(a,2,1,'omitnan'); end"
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
        # Windows wider than the data and long reaches
        # in each direction, both functions, flags and
        # dimensions, NaN/-0 planted (no +0 generated,
        # as in the batch above): the shrink and
        # selection witness at width.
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
            " a(k)=v*2^(mod(s,161)-80); end"
            " a(7)=0/0; a(150)=-(0/0); a(299)=-0;"
            " a(151)=5e-324;"
            " b=movmedian(a,128);" + fold +
            " b=movmad(a,129,'omitnan');" + fold +
            " b=movmedian(a,200,'omitnan');" + fold +
            " b=movmad(a,[0 150]);" + fold +
            " b=movmedian(a,[150 0],2);" + fold +
            " b=movmad(a,1000,'omitnan');" + fold +
            " m=zeros(40,40);"
            " for k=1:1600"
            " s=mod(s*48271,2147483647);"
            " v=mod(s,12)-6; if v>=0, v=v+1; end"
            " m(k)=v*2^(mod(s,121)-60); end"
            " b=movmedian(m,37,1);" + fold +
            " b=movmad(m,37,2,'omitnan');" + fold +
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
                   " b=movmedian(a,3,'Endpoints','discard');"
                   " r=numel(b);", 1.0, path="interpreter")
        # 'fill' pads with NaN, which the default
        # includenan then poisons.
        self.check("a=[1 2 3];"
                   " b=movmedian(a,3,'Endpoints','fill');"
                   " r=b(1);", math.nan, path="interpreter")
        self.check("a=[1 2 3];"
                   " b=movmad(a,3,'Endpoints','fill');"
                   " r=b(1);", math.nan, path="interpreter")
        self.check("a=[1 2 3];"
                   " b=movmedian(a,3,'Endpoints',0);"
                   " r=b(1);", 1.0, path="interpreter")
        self.check("a=[1 2 3];"
                   " b=movmedian(a,3,'SamplePoints',[1 2 3]);"
                   " r=b(2);", 2.0, path="interpreter")
        self.check("a=[1 0/0 3];"
                   " b=movmedian(a,3,'omitmissing'); r=b(2);",
                   2.0, path="interpreter")
        self.check("a=[1 0/0 3];"
                   " b=movmad(a,3,'OMITNAN'); r=b(2);",
                   1.0, path="interpreter")
        # dim 3 is a per-element window: the element
        # itself for movmedian, +0 for movmad, a NaN
        # element poisoned canonical either way.
        self.check("a=[1 2 3]; b=movmedian(a,3,3); r=b(2);",
                   2.0, path="interpreter")
        self.check("a=[1 -(0/0) 3]; b=movmedian(a,3,3);"
                   " r=b(2);", path="interpreter")
        self.check("a=[1 2 3]; b=movmad(a,3,3); r=b(2);",
                   0.0, path="interpreter")
        self.check("a=[1 2 3]; k=3; b=movmedian(a,k);"
                   " r=b(2);", 2.0, path="interpreter")
        self.check("a=[1 2;3 4]; d=2;"
                   " b=movmad(a,3,d); r=b(3);",
                   path="interpreter")
        self.check("a=[1 2 3]; b=movmedian(a,1000002);"
                   " r=b(2);", 2.0, path="interpreter")
        self.check("b=movmedian([1 2 3],3); r=b(2);", 2.0,
                   path="interpreter")
        self.check("a=[1 2 3];"
                   " b=movmedian(movmad(a,3),3); r=b(2);",
                   path="interpreter")
        # Scalar context with an array result.
        self.check("a=[1 2 3]; r=movmedian(a,3)+1;",
                   path="interpreter")
        # A user function of the same name keeps the
        # interpreter's meaning.
        self.check("function y=movmedian(x,k)\n y=x+k;\nend\n"
                   "a=[1 2]; b=movmedian(a,3); r=b(1);", 4.0,
                   path="interpreter")
        # An array of the same name indexes, compiled
        # as any array indexing is.
        self.check("movmedian=[10 20 30]; r=movmedian(2);",
                   20.0)
        # Complex data never enters the real subset.
        value, path = run_aot(
            "a=[2+1i 4]; b=movmedian(a,3); r=b(1);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(
            value,
            run_source("a=[2+1i 4]; b=movmedian(a,3);"
                       " r=b(1);").env["r"].ravel()[0])

    def test_errors_stand(self):
        for src in ("a=[1 2 3]; b=movmedian(a,0); r=b(1);",
                    "a=[1 2 3]; b=movmedian(a,2.5); r=b(1);",
                    "a=[1 2 3]; b=movmad(a,[-1 0]); r=b(1);",
                    "a=[1 2 3]; b=movmedian(a); r=b(1);",
                    # No weight: 0 is the dim error, and
                    # 1 then 2 is a doubled dimension.
                    "a=[1 2 3]; b=movmedian(a,3,0); r=b(1);",
                    "a=[1 2 3]; b=movmad(a,3,1,2); r=b(1);",
                    "a=[1 2 3]; b=movmedian(a,3,[]);"
                    " r=b(1);",
                    "a=[1 2 3];"
                    " b=movmedian(a,3,'omitnan','includenan');"
                    " r=b(1);",
                    "a=[1 2 3]; b=movmad(a,3,'x'); r=b(1);"):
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
               " b=movmedian(a,21);"
               " s=s+b(250)+b(500); end r=s;")
        interp_value = float(run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-mov203-") as td:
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
        print(f"movmedian hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary {binary_ms:.2f} ms,"
              f" {interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
