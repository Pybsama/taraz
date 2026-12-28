#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for histcounts in the AOT subset
(step 339).

The name was not in aot.py before this step
(cumsum / cumprod / diff / flip and min / max
with index already compiled; sortrows entered
at 335). Now c = histcounts(a),
histcounts(a, edges), histcounts(a, nbins),
[c, edges] / [c, edges, bin] = histcounts(...)
with exact 'BinEdges' / 'NumBins' /
'Normalization' pairs, and the scalar-source
forms compile, and the name in a scalar
context compiles only for a one-bin result.

Semantics are the interpreter's, probed before
implementation: counts is the 1-by-nb row,
edges the 1-by-(nb+1) row and bin the
source's exact shape, bins [edge_i, edge_i+1)
with the last bin closed on both sides, bin 0
for NaN and for a value outside the edges,
+Inf counting in the last bin only beside an
Inf last edge and -Inf in the first only
beside a -Inf first edge. Explicit edges are
a vector operand read in linear order or a
signed numeric literal vector, copied bit for
bit, -0 and Inf ends included; a one-element
positional operand reads as nbins. An integer
literal nbins and the auto form
(ceil(log2(finite count)) + 1 bins) build
their edges over the finite minimum and
maximum, a constant sample widened by half a
unit each side, by the interpreter's
np.linspace double formula, so a -0 minimum
gives a +0 first edge. 'Normalization'
probability / percentage / countdensity /
pdf / cumcount / cdf divides by numel(a), NaN
and out-of-bin values included. In place and
repeated targets compute aside in scratch
first. A non-vector, empty, repeated or
descending edges operand, an auto / nbins
form with no finite element, and built edges
that are not strictly increasing fall back at
run time so the interpreter's own answer or
error stands, as do 'BinWidth' / 'BinLimits'
/ 'BinMethod', a repeated or conflicting
option, a fractional, zero, negative,
non-literal or over-large nbins, a
matrix-literal, nested, string or expression
source, an edges literal with an expression
element, an unknown or case / space-variant
option, and complex or logical input.
"""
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
class TestAotHistcounts339(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        if math.isnan(interp):
            self.assertTrue(math.isnan(value), src)
            return
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value),
                             bits(expected), src)

    def test_assignment_forms(self):
        # Explicit literal edges: bins are
        # [edge_i, edge_i+1), the last closed.
        self.check("a=[1 2 2 3 10];"
                   " [c,e,b]=histcounts(a,[0 2 3 11]);"
                   " r=c(1)*10000+c(2)*1000+c(3)*100"
                   "+b(5)*10+e(4);", 12241.0)
        self.check("a=[0 1 2]; c=histcounts(a,[0 1 2]);"
                   " r=c(1)*10+c(2);", 12.0)
        # An edges operand, row or column, read in
        # linear order; the edges output is a row.
        self.check("a=[1;2;3]; e=[0 2 4];"
                   " [c,ee,b]=histcounts(a,e);"
                   " r=c(1)*1000+c(2)*100+b(3)*10"
                   "+size(ee,2);", 1223.0)
        self.check("a=[1 2]; e=[0;2;4];"
                   " [c,ee,b]=histcounts(a,e);"
                   " r=c(1)*10+c(2);", 11.0)
        # A one-element positional operand is
        # nbins, a scalar variable included.
        self.check("a=[1 2 3]; e=[2];"
                   " [c,ee,b]=histcounts(a,e);"
                   " r=c(1)*10+c(2);", 12.0)
        self.check("a=[1 2 3]; k=2;"
                   " [c,e,b]=histcounts(a,k);"
                   " r=c(1)*10+c(2);", 12.0)
        self.check("a=[1 2 3]; [c,e,b]=histcounts(a,[2]);"
                   " r=c(1)*10+c(2);", 12.0)
        # Auto bins: ceil(log2(finite count)) + 1
        # over the finite range; NaN / Inf never
        # widen it and bin 0.
        self.check("a=[1 2 3]; [c,e,b]=histcounts(a);"
                   " r=c(1)*100+c(2)*10+c(3);", 111.0)
        self.check("a=[1 2 3 4 5]; [c,e,b]=histcounts(a);"
                   " r=numel(c)*10+c(4);", 42.0)
        self.check("a=[0/0 1 2 3 4];"
                   " [c,e,b]=histcounts(a);"
                   " r=numel(c)*100+b(1)*10+c(3);",
                   302.0)
        self.check("a=[1/0 1 2]; [c,e,b]=histcounts(a,2);"
                   " r=b(1)*100+c(1)*10+c(2);", 11.0)
        # A constant sample widens by half a unit
        # each side; a -0 minimum gives a +0 first
        # edge (1/e(1) reads the sign).
        self.check("a=[5 5 5]; [c,e,b]=histcounts(a);"
                   " r=c(2)*10+e(1);", 34.5)
        self.check("a=[-0 1]; [c,e,b]=histcounts(a,2);"
                   " r=1/e(1);", float("inf"))
        self.check("a=[-0 0 1]; [c,e,b]=histcounts(a,[-0 1]);"
                   " r=1/e(1);", float("-inf"))
        # NaN and out-of-bin values bin 0; Inf
        # counts only beside an Inf edge.
        self.check("a=[0/0 1/0 -1/0 5 -5];"
                   " [c,e,b]=histcounts(a,[0 10]);"
                   " r=c(1)*10000+b(1)*1000+b(2)*100"
                   "+b(4)*10+b(5);", 10010.0)
        self.check("a=[0/0 1/0 -1/0 5];"
                   " e=[-1/0 0 1/0];"
                   " [c,ee,b]=histcounts(a,e);"
                   " r=c(1)*100+c(2)*10+b(2);", 122.0)
        # 'BinEdges' and 'NumBins' name-value
        # forms, literal and operand alike.
        self.check("a=[1 2 3];"
                   " [c,e,b]=histcounts(a,'BinEdges',"
                   "[0 2 4]); r=c(1)*10+c(2);", 12.0)
        self.check("a=[1 2 3]; e=[0 2 4];"
                   " [c,ee,b]=histcounts(a,'BinEdges',e);"
                   " r=c(1)*10+c(2);", 12.0)
        self.check("a=[1 2 3];"
                   " [c,e,b]=histcounts(a,'NumBins',2);"
                   " r=c(1)*10+c(2);", 12.0)
        # Every normalization, dividing by numel
        # with out-of-bin values included.
        self.check("a=[1 2 3 10];"
                   " c=histcounts(a,[0 2 4],"
                   "'Normalization','probability');"
                   " r=c(1)*100+c(2)*10;", 30.0)
        self.check("a=[1 2 3 10];"
                   " c=histcounts(a,[0 2 4],"
                   "'Normalization','percentage');"
                   " r=c(1)*10+c(2);", 300.0)
        self.check("a=[1 2 3 10];"
                   " c=histcounts(a,[0 2 4],"
                   "'Normalization','countdensity');"
                   " r=c(1)*10+c(2);", 6.0)
        self.check("a=[1 2 3 10];"
                   " c=histcounts(a,[0 2 4],"
                   "'Normalization','pdf');"
                   " r=c(1)*100+c(2)*10;", 15.0)
        self.check("a=[1 2 3];"
                   " c=histcounts(a,[0 2 4],"
                   "'Normalization','cumcount');"
                   " r=c(1)*10+c(2);", 13.0)
        self.check("a=[1 2 3 10];"
                   " c=histcounts(a,[0 2 4],"
                   "'Normalization','cdf');"
                   " r=c(1)*100+c(2)*10;", 32.5)
        # An Inf width makes countdensity +0.
        self.check("a=[1 2]; e=[-1/0 0 1/0];"
                   " c=histcounts(a,e,'Normalization',"
                   "'countdensity');"
                   " r=c(1)*10+c(2)+1/c(2);",
                   float("inf"))
        # A scalar source.
        self.check("x=5; [c,e,b]=histcounts(x);"
                   " r=c(1)*100+e(1)*10+b(1);", 146.0)
        self.check("x=5; [c,e,b]=histcounts(x,[0 10]);"
                   " r=c(1)*10+b(1);", 11.0)

    def test_multi_output_and_empty(self):
        self.check("a=[1 2;3 4]; e=[0 2.5 5];"
                   " [c,ee,b]=histcounts(a,e);"
                   " r=b(1,1)*1000+b(2,1)*100"
                   "+b(1,2)*10+b(2,2);", 1212.0)
        self.check("a=[1 2]; [~,e,~]=histcounts(a,[0 2]);"
                   " r=e(2);", 2.0)
        self.check("a=[1 2]; [c,~,b]=histcounts(a,[0 2]);"
                   " r=c(1)*10+b(2);", 21.0)
        # A repeated target keeps the later output.
        self.check("a=[1 2]; [c,c,b]=histcounts(a,[0 2 4]);"
                   " r=size(c,2)*10+c(3);", 34.0)
        # Empty source shapes keep their shape in
        # bin; counts are zeros under explicit
        # edges, probability included.
        self.check("a=zeros(0,3);"
                   " [c,e,b]=histcounts(a,[0 1 2]);"
                   " r=size(b,1)*100+size(b,2)*10"
                   "+numel(c);", 32.0)
        self.check("a=zeros(3,0);"
                   " [c,e,b]=histcounts(a,[0 1 2],"
                   "'Normalization','probability');"
                   " r=size(b,1)*10+c(1);", 30.0)
        self.check("a=zeros(0,0);"
                   " [c,e,b]=histcounts(a,[0 1]);"
                   " r=size(b,1)*10+numel(c);", 1.0)

    def test_scalar_context(self):
        # Only a one-bin result compiles in a
        # scalar context.
        self.check("x=5; r=histcounts(x)+1;", 2.0)
        self.check("a=[1 2]; r=histcounts(a,[0 10])+1;",
                   3.0)
        self.check("a=[1 2];"
                   " r=histcounts(a,1,'Normalization',"
                   "'cdf')+0;", 1.0)
        # A wider result is an array: the whole
        # program falls back.
        self.check("a=[1 2]; r=histcounts(a,[0 1 2]);",
                   0.0, path="interpreter")
        self.check("a=[1 2 3]; r=histcounts(a);", 1.0,
                   path="interpreter")

    def test_in_place(self):
        self.check("a=[1 2]; [a,e,b]=histcounts(a,[0 2]);"
                   " r=a(1)*10+b(2);", 21.0)
        self.check("a=[1 2]; e=[0 2];"
                   " [c,e,b]=histcounts(a,e);"
                   " r=c(1)*10+e(2);", 22.0)
        self.check("a=[1 2 3]; a=histcounts(a,2);"
                   " r=a(1)*10+a(2);", 12.0)

    def test_seeded_batch_bitwise(self):
        # 4000 seeded cases in one compiled
        # program: the form cycles eight spellings
        # (edges operand, literal edges, auto,
        # literal nbins, 'BinEdges' operand,
        # literal edges with 'probability', nbins
        # with 'cdf', in place), source shapes
        # cycle through 0..4 rows and 1..4
        # columns, and the values are v*2^e with v
        # in -3..3 and e in -2..2, with -0, NaN,
        # +/-Inf, +/-1e308 and 5e-324 injected.
        # The auto / nbins forms clamp the
        # extremes and pin a finite pair, so their
        # built edges are strictly increasing and
        # the program stays compiled; the
        # degenerate built-edge cases fall back
        # and are checked apart. All three outputs
        # are folded into two modular hashes by
        # the exact code of step 319, so a
        # one-position or one-bit difference
        # anywhere changes the hash. Equal hashes
        # and equal element count against the
        # interpreter.
        def fold(var):
            return (
                f" h1=mod(h1*1000003+size({var},1)*100"
                f"+size({var},2),2147483647);"
                f" h2=mod(h2*999983+size({var},1)*100"
                f"+size({var},2),1000000007);"
                f" for k=1:numel({var})"
                f" x={var}(k);"
                " if x~=x, code=4000001;"
                " sg=(1/x<0); ex=0;"
                " elseif x==1/0, code=4000002; sg=0; ex=0;"
                " elseif x==-1/0, code=4000003; sg=0; ex=0;"
                " elseif x==0, code=4000004;"
                " sg=(1/x<0); ex=0;"
                " else sg=(x<0);"
                " ex=floor(log(abs(x))/log(2));"
                " mant=abs(x)/2^ex;"
                " while mant>=2, mant=mant/2; ex=ex+1; end"
                " while mant<1, mant=mant*2; ex=ex-1; end"
                " code=round(mant*4503599627370496); end"
                " h1=mod(h1*1000003+mod(code,2147483647)"
                "+sg*7+ex+2000,2147483647);"
                " h2=mod(h2*999983+mod(code,1000000007)"
                "+sg*13+ex+2000,1000000007);"
                " end")
        value = (
            " s=mod(s*48271,2147483647);"
            " v=mod(s,7)-3; t=mod(s,89);"
            " e=mod(s,5)-2;"
            " %s=v*2^e;"
            " if t==4, %s=-0;"
            " elseif t==5, %s=0/0;"
            " elseif t==6, %s=1/0;"
            " elseif t==7, %s=-1/0;"
            " elseif t==8, %s=1e308;"
            " elseif t==9, %s=-1e308;"
            " elseif t==10, %s=5e-324; end")
        src = (
            "s=987654321; h1=0; h2=0; el=0;"
            " code=0; sg=0; ex=0; mant=0; x=0;"
            " v=0; t=0; e=0; d=0;"
            " a=zeros(1,1); out=zeros(1,1);"
            " ee=zeros(1,1); b=zeros(1,1);"
            " ev=zeros(1,5);"
            " for cc=1:4000"
            " d=mod(cc,8);"
            " a=zeros(mod(cc,5),1+mod(cc*3,4));"
            " for i=1:numel(a)"
            + (value % (("a(i)",) * 8)) +
            " end"
            " for i=1:numel(ev)"
            " ev(i)=i-3+mod(cc,3)*0.25; end"
            " if d==2 || d==3 || d==6,"
            " if numel(a)==0, a=[1 2 3]; end"
            " for i=1:numel(a)"
            " if a(i)>100, a(i)=100;"
            " elseif a(i)<-100, a(i)=-100; end"
            " end"
            " a(1)=0.5;"
            " if numel(a)>1, a(2)=-0.5; end"
            " end"
            " if d==0, [out,ee,b]=histcounts(a,ev);"
            " elseif d==1,"
            " [out,ee,b]=histcounts(a,[-2 0 2 12]);"
            " elseif d==2, [out,ee,b]=histcounts(a);"
            " elseif d==3, [out,ee,b]=histcounts(a,3);"
            " elseif d==4,"
            " [out,ee,b]=histcounts(a,'BinEdges',ev);"
            " elseif d==5,"
            " [out,ee,b]=histcounts(a,[-2 0 2 12],"
            "'Normalization','probability');"
            " elseif d==6,"
            " [out,ee,b]=histcounts(a,4,"
            "'Normalization','cdf');"
            " else [a,ee,b]=histcounts(a,ev); out=a;"
            " end"
            " el=el+numel(out)+numel(ee)+numel(b);"
            + fold("out") + fold("ee") + fold("b") +
            " end"
            " r=h1+h2/1e9+el/1e15;"
            " disp(h1); disp(h2); disp(el);")
        value_aot, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        interp = float(run_source(src).env["r"]
                       .ravel()[0])
        self.assertEqual(bits(value_aot), bits(interp))

    def test_shadowing_keeps_interpreter_meaning(self):
        # The user function keeps its meaning
        # (13, not the builtin's 1); it compiles
        # as a user function.
        self.check("r=histcounts(3);\n"
                   "function y=histcounts(x)\n"
                   " y=x+10;\nend\n", 13.0)
        self.check("histcounts=[7 8];"
                   " r=histcounts(2);", 8.0)
        # Inside a user function, on local arrays.
        self.check("r=f(2);\nfunction y=f(x)\n"
                   " a=[x 1 x+1];"
                   " [c,e,b]=histcounts(a,[0 2 4]);"
                   " y=c(1)*10+c(2);\nend\n", 12.0)

    def test_fallbacks_stay_with_interpreter(self):
        # A nested call, a bare statement and disp
        # of a wide result are not the assignment
        # form.
        self.check("a=[1 2];"
                   " r=sum(histcounts(a,[0 1 2]));",
                   2.0, path="interpreter")
        self.check("a=[1 2]; disp(histcounts(a,[0 1 2]));"
                   " r=1;", 1.0, path="interpreter")
        self.check("a=[1 2]; histcounts(a,[0 1 2]); r=1;",
                   1.0, path="interpreter")
        # A matrix-literal source, an edges literal
        # with an expression element and a
        # variable 'NumBins' stay with the
        # interpreter.
        self.check("[c,e,b]=histcounts([1 2 3],[0 2 4]);"
                   " r=c(1)*10+c(2);",
                   12.0, path="interpreter")
        self.check("a=[1 2];"
                   " [c,e,b]=histcounts(a,[-1/0 0 1/0]);"
                   " r=c(1)*10+c(2);",
                   2.0, path="interpreter")
        self.check("a=[1 2 3]; k=2;"
                   " [c,e,b]=histcounts(a,'NumBins',k);"
                   " r=c(1)*10+c(2);",
                   12.0, path="interpreter")
        # The other bin options and case / space
        # variants stay with the interpreter.
        self.check("a=[1 2 3];"
                   " [c,e,b]=histcounts(a,'BinWidth',1);"
                   " r=c(1);", 1.0, path="interpreter")
        self.check("a=[1 2 3];"
                   " [c,e,b]=histcounts(a,'BinLimits',"
                   "[0 4]); r=c(1);",
                   1.0, path="interpreter")
        self.check("a=[1 2 3];"
                   " [c,e,b]=histcounts(a,'BinMethod',"
                   "'sqrt'); r=c(1);",
                   1.0, path="interpreter")
        self.check("a=[1 2 3];"
                   " [c,e,b]=histcounts(a,"
                   "'normalization','count'); r=c(1);",
                   1.0, path="interpreter")
        self.check("a=[1 2 3];"
                   " [c,e,b]=histcounts(a,"
                   "'Normalization',' count '); r=c(1);",
                   1.0, path="interpreter")
        # Built edges that are not strictly
        # increasing fall back at run time; the
        # interpreter's answer stands.
        self.check("a=[1e308 -1e308];"
                   " [c,e,b]=histcounts(a,2); r=c(2);",
                   1.0, path="interpreter")
        self.check("a=[0 5e-324];"
                   " [c,e,b]=histcounts(a,2); r=c(2);",
                   2.0, path="interpreter")
        self.check("a=[1e308 1e308];"
                   " [c,e,b]=histcounts(a); r=c(2);",
                   2.0, path="interpreter")
        # Logical input never enters the real
        # subset.
        self.check("a=[true false true];"
                   " [c,e,b]=histcounts(a,[0 1 2]);"
                   " r=c(2);", 2.0, path="interpreter")

    def test_errors_stand(self):
        for src in ("c=histcounts(); r=1;",
                    "a=[1 2]; [c,e,b]=histcounts(a,0);"
                    " r=1;",
                    "a=[1 2]; [c,e,b]=histcounts(a,-1);"
                    " r=1;",
                    "a=[1 2]; [c,e,b]=histcounts(a,2.5);"
                    " r=1;",
                    "a=[1 2]; e=[2 0];"
                    " [c,ee,b]=histcounts(a,e); r=1;",
                    "a=[1 2]; e=[0 0 1];"
                    " [c,ee,b]=histcounts(a,e); r=1;",
                    "a=[1 2]; e=[0 1;2 3];"
                    " [c,ee,b]=histcounts(a,e); r=1;",
                    "a=[1 2];"
                    " [c,e,b]=histcounts(a,[0 2],"
                    "'BinEdges',[0 2]); r=1;",
                    "a=[1 2];"
                    " [c,e,b]=histcounts(a,2,'NumBins',3);"
                    " r=1;",
                    "a=[1 2];"
                    " [c,e,b]=histcounts(a,"
                    "'Normalization','count',"
                    "'Normalization','cdf'); r=1;",
                    "a=[1 2];"
                    " [c,e,b]=histcounts(a,"
                    "'Normalization','bogus'); r=1;",
                    "a=[1 2];"
                    " [c,e,b]=histcounts(a,'Bogus',1);"
                    " r=1;",
                    "a=[1 2];"
                    " [c,e,b]=histcounts(a,'BinEdges',[2]);"
                    " r=1;",
                    "a=zeros(0,0); [c,e,b]=histcounts(a);"
                    " r=1;",
                    "a=[0/0 1/0]; [c,e,b]=histcounts(a,2);"
                    " r=1;",
                    "a=[1 2]; [c,e,b,d]=histcounts(a);"
                    " r=1;",
                    "a=[1+2i 2];"
                    " [c,e,b]=histcounts(a,[0 3]); r=1;",
                    "[c,e,b]=histcounts('ba',[90 99]);"
                    " r=1;",
                    "[c,e,b]=histcounts(y); r=1;",
                    "a=[1 2]; [c,e,b]=histcounts(a,ee);"
                    " r=1;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing,
        # interpreter vs binary, same source; the
        # results agree bit for bit first. Before
        # step 339 this source fell back, so the
        # interpreter time is the pre-change time.
        src = ("a=zeros(1,2000); s=12345;"
               " for i=1:numel(a)"
               " s=mod(s*48271,2147483647);"
               " a(i)=mod(s,1000)/10; end"
               " e=zeros(1,21);"
               " for i=1:numel(e), e(i)=(i-1)*5; end"
               " t=0; for k=1:2000,"
               " [c,ee,b]=histcounts(a,e);"
               " t=t+c(1)+c(20)+b(1000);"
               " end r=t;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-histcounts339-") as td:
            bin_path = compile_binary(src, "r", workdir=td)
            out = subprocess.run([bin_path],
                                 capture_output=True,
                                 text=True)
            self.assertEqual(
                bits(float(out.stdout.strip())),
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
        print(f"histcounts hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
