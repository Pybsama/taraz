#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for discretize in the AOT subset
(step 343).

The name was not in aot.py before this step
(histcounts entered at 339). Now
b = discretize(a, edges | nbins[, values]
[, 'IncludedEdge', 'left' | 'right']) and
[b, edges] = discretize(...) and the
scalar-source forms compile, and the name in
a scalar context compiles only for a
one-element source.

Semantics are the interpreter's, probed before
implementation: bins keeps the source's exact
shape and edges is the 1-by-(nb+1) row, bins
[edge_i, edge_i+1) with the last bin closed
under 'left' (the default) and
(edge_i, edge_i+1] with the first bin closed
under 'right', NaN for a NaN or out-of-range
value, +Inf in the last bin only beside an
Inf last edge and -Inf in the first only
beside a -Inf first edge. The values form
reads values(bin) bit for bit, -0, Inf and
NaN included, NaN outside. Explicit edges are
an operand of any shape or a signed numeric
literal, both read in the interpreter's ravel
(row-major) order and copied bit for bit, -0
and Inf ends included; a one-element
positional operand reads as nbins. An integer
literal nbins builds its edges over the finite
minimum and maximum, a constant sample widened
by half a unit each side, by the interpreter's
np.linspace double formula, the finite
extremes taken in ravel order with the later
of two equal zeros standing, so a -0 minimum
gives a +0 first edge and the last edge keeps
the later zero's sign. 'IncludedEdge' repeats
with the later reading standing and case /
space variants normalise. In place and
repeated targets compute aside in scratch
first. An empty, repeated or descending edges
operand, a values count that is not the bin
count, an nbins form with no finite element,
and built edges that are not strictly
increasing fall back at run time so the
interpreter's own answer or error stands, as
do the 'categorical' form, a fractional, zero,
negative, non-literal or over-large nbins, a
matrix-literal, nested, string or expression
source, an edges or values literal with an
expression element, an unknown option, and
complex or logical input.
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
class TestAotDiscretize343(unittest.TestCase):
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
        # Explicit literal edges, 'left': bins are
        # [edge_i, edge_i+1), the last closed, NaN
        # outside.
        self.check("a=[0 0.5 1 2 3 9];"
                   " [b,e]=discretize(a,[0 1 2 3]);"
                   " r=b(1)*1000+b(3)*100+b(5)*10"
                   "+(b(6)~=b(6));", 1231.0)
        # 'right': (edge_i, edge_i+1], the first
        # bin closed.
        self.check("a=[0 0.5 1 2 3 9];"
                   " [b,e]=discretize(a,[0 1 2 3],"
                   "'IncludedEdge','right');"
                   " r=b(1)*1000+b(3)*100+b(4)*10"
                   "+b(5);", 1123.0)
        # An edges operand, row, column or matrix,
        # read in ravel order; the edges output
        # is a row.
        self.check("a=[1;2;3]; e=[0 2 4];"
                   " [b,ee]=discretize(a,e);"
                   " r=b(1)*100+b(3)*10+size(ee,2);",
                   123.0)
        self.check("a=[1 3]; e=[0;2;4];"
                   " [b,ee]=discretize(a,e);"
                   " r=b(1)*10+b(2);", 12.0)
        self.check("a=[1 5]; e=[0 2;4 6];"
                   " [b,ee]=discretize(a,e);"
                   " r=b(2)*10+ee(3);", 34.0)
        # A one-element positional operand is
        # nbins, a scalar variable included.
        self.check("a=[1 2 3]; e=[2];"
                   " [b,ee]=discretize(a,e);"
                   " r=b(1)*10+b(3);", 12.0)
        self.check("a=[1 2 3]; k=2;"
                   " [b,e]=discretize(a,k);"
                   " r=b(1)*10+b(3);", 12.0)
        self.check("a=[1 2 3]; [b,e]=discretize(a,[2]);"
                   " r=b(1)*10+b(3);", 12.0)
        # Literal nbins over the finite range;
        # NaN / Inf never widen it and bin NaN.
        self.check("a=[0 1.9 2 9.9 10];"
                   " [b,e]=discretize(a,5);"
                   " r=b(2)*100+b(3)*10+b(5);", 125.0)
        self.check("a=[0/0 1/0 -1/0 1 2];"
                   " [b,e]=discretize(a,2);"
                   " r=(b(1)~=b(1))*100+(b(2)~=b(2))*10"
                   "+b(5);", 112.0)
        # A constant sample widens by half a unit
        # each side; a -0 minimum gives a +0 first
        # edge (1/e(1) reads the sign), and the
        # last edge keeps the later zero's sign.
        self.check("a=[5 5]; [b,e]=discretize(a,4);"
                   " r=b(1)*10+e(1);", 34.5)
        self.check("a=[-0 1]; [b,e]=discretize(a,2);"
                   " r=1/e(1);", float("inf"))
        self.check("a=[-1 -0 0]; [b,e]=discretize(a,2);"
                   " r=1/e(3);", float("inf"))
        self.check("a=[-1 0 -0]; [b,e]=discretize(a,2);"
                   " r=1/e(3);", float("-inf"))
        self.check("a=[-1 -0;0 -2];"
                   " [b,e]=discretize(a,2); r=1/e(3);",
                   float("inf"))
        self.check("a=[-0 1]; [b,e]=discretize(a,[-0 1]);"
                   " r=1/e(1);", float("-inf"))
        # NaN and out-of-bin values bin NaN; Inf
        # counts only beside an Inf edge, either
        # side.
        self.check("a=[0/0 1/0 -1/0 5 -5];"
                   " [b,e]=discretize(a,[0 10]);"
                   " r=(b(1)~=b(1))*1000+(b(2)~=b(2))*100"
                   "+b(4)*10+(b(5)~=b(5));", 1111.0)
        self.check("a=[-1/0 0 1/0]; e=[-1/0 0 1/0];"
                   " [b,ee]=discretize(a,e);"
                   " r=b(1)*100+b(2)*10+b(3);", 122.0)
        self.check("a=[-1/0 0 1/0]; e=[-1/0 0 1/0];"
                   " [b,ee]=discretize(a,e,"
                   "'IncludedEdge','right');"
                   " r=b(1)*100+b(2)*10+b(3);", 112.0)
        # The values form: an operand, a literal,
        # a scalar literal and a matrix operand
        # read in ravel order; -0 and Inf values
        # keep their bits, NaN outside.
        self.check("a=[0.5 1.5 9]; v=[10 20];"
                   " [b,e]=discretize(a,[0 1 2],v);"
                   " r=b(1)*100+b(2)+(b(3)~=b(3));",
                   1021.0)
        self.check("a=[0.5 1.5];"
                   " [b,e]=discretize(a,[0 1 2],"
                   "[10 -0]); r=1/b(2);",
                   float("-inf"))
        self.check("a=[1 2]; [b,e]=discretize(a,[0 3],10);"
                   " r=b(1)*10+b(2);", 110.0)
        self.check("a=[1 5]; v=[10 20;30 40];"
                   " [b,e]=discretize(a,[0 2 4 6 8],v);"
                   " r=b(2);", 30.0)
        self.check("a=[1 2]; v=10;"
                   " [b,e]=discretize(a,[0 3],v);"
                   " r=b(2);", 10.0)
        # Values beside nbins and 'right'.
        self.check("a=[1 2];"
                   " [b,e]=discretize(a,2,[10 20],"
                   "'IncludedEdge','right');"
                   " r=b(1)*10+b(2)/10;", 102.0)
        # 'IncludedEdge' case / space variants
        # normalise and a repeat's later reading
        # stands, as the interpreter reads them.
        self.check("a=[0.5 1.5];"
                   " [b,e]=discretize(a,[0 1 2],"
                   "' IncludedEdge ',' RIGHT ');"
                   " r=b(1)*10+b(2);", 12.0)
        self.check("a=[0.5 1.5];"
                   " [b,e]=discretize(a,[0 1 2],"
                   "'IncludedEdge','right',"
                   "'IncludedEdge','left');"
                   " r=b(1)*10+b(2);", 12.0)
        # A scalar source.
        self.check("x=5; [b,e]=discretize(x,[0 10]);"
                   " r=b(1)*10+e(2);", 20.0)
        self.check("x=5; [b,e]=discretize(x,2);"
                   " r=b(1)*100+e(1)*10+e(3);", 250.5)

    def test_multi_output_and_empty(self):
        self.check("a=[0.5 1.5;2.5 9];"
                   " [b,e]=discretize(a,[0 1 2 3]);"
                   " r=b(1,1)*1000+b(2,1)*100"
                   "+b(1,2)*10+(b(2,2)~=b(2,2));",
                   1321.0)
        self.check("a=[1 2]; [~,e]=discretize(a,[0 2]);"
                   " r=e(2);", 2.0)
        self.check("a=[1 2]; [b,~]=discretize(a,[0 2]);"
                   " r=b(2);", 1.0)
        # A repeated target keeps the later output.
        self.check("a=[1 2]; [b,b]=discretize(a,[0 2 4]);"
                   " r=size(b,2)*10+b(3);", 34.0)
        # Empty source shapes keep their shape in
        # bins; the edges row still stands, the
        # values form included.
        self.check("a=zeros(0,3);"
                   " [b,e]=discretize(a,[0 1 2]);"
                   " r=size(b,1)*100+size(b,2)*10"
                   "+numel(e);", 33.0)
        self.check("a=zeros(3,0); v=[10 20];"
                   " [b,e]=discretize(a,[0 1 2],v);"
                   " r=size(b,1)*10+size(b,2);", 30.0)
        self.check("a=zeros(0,0);"
                   " [b,e]=discretize(a,[0 1]);"
                   " r=size(b,1)*10+numel(e);", 2.0)

    def test_scalar_context(self):
        # Only a one-element source compiles in a
        # scalar context.
        self.check("x=5; r=discretize(x,[0 10])+1;", 2.0)
        self.check("x=99; r=1/discretize(x,[0 10]);")
        self.check("x=1.5; r=discretize(x,[0 1 2],"
                   "[10 20],'IncludedEdge','right')+0;",
                   20.0)
        # A wider source is an array: the whole
        # program falls back.
        self.check("a=[1 2]; r=discretize(a,[0 3]);",
                   1.0, path="interpreter")
        self.check("a=[1;2]; r=discretize(a,2);", 1.0,
                   path="interpreter")

    def test_in_place(self):
        self.check("a=[0.5 1.5]; [a,e]=discretize(a,[0 1 2]);"
                   " r=a(1)*10+a(2);", 12.0)
        self.check("a=[0.5 1.5]; e=[0 1 2];"
                   " [b,e]=discretize(a,e);"
                   " r=b(2)*10+e(3);", 22.0)
        self.check("a=[0.5 1.5]; v=[10 20];"
                   " [v,e]=discretize(a,[0 1 2],v);"
                   " r=v(1)*10+v(2);", 120.0)
        self.check("a=[1 2 3]; a=discretize(a,2);"
                   " r=a(1)*10+a(3);", 12.0)

    def test_seeded_batch_bitwise(self):
        # 4000 seeded cases in one compiled
        # program: the form cycles eight spellings
        # (edges operand, literal edges 'right',
        # literal nbins, edges operand with a
        # values operand 'right', literal edges
        # with literal values, nbins with literal
        # values and a case-variant 'right', in
        # place, matrix edges operand with literal
        # values), source shapes cycle through
        # 0..4 rows and 1..4 columns, and the
        # values are v*2^e with v in -3..3 and e
        # in -2..2, with -0, NaN, +/-Inf,
        # +/-1e308 and 5e-324 injected. The nbins
        # forms clamp the extremes and pin a
        # finite pair, so their built edges are
        # strictly increasing and the program
        # stays compiled; the degenerate
        # built-edge cases fall back and are
        # checked apart. Both outputs are folded
        # into two modular hashes by the exact
        # code of step 319, so a one-position or
        # one-bit difference anywhere changes the
        # hash. Equal hashes and equal element
        # count against the interpreter.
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
            " ee=zeros(1,1);"
            " ev=zeros(1,5); vv=[10 -0 0/0 -1/0];"
            " em=[-2 0;2 12];"
            " for cc=1:4000"
            " d=mod(cc,8);"
            " a=zeros(mod(cc,5),1+mod(cc*3,4));"
            " for i=1:numel(a)"
            + (value % (("a(i)",) * 8)) +
            " end"
            " for i=1:numel(ev)"
            " ev(i)=i-3+mod(cc,3)*0.25; end"
            " if d==2 || d==5,"
            " if numel(a)==0, a=[1 2 3]; end"
            " for i=1:numel(a)"
            " if a(i)>100, a(i)=100;"
            " elseif a(i)<-100, a(i)=-100; end"
            " end"
            " a(1)=0.5;"
            " if numel(a)>1, a(2)=-0.5; end"
            " end"
            " if d==0, [out,ee]=discretize(a,ev);"
            " elseif d==1,"
            " [out,ee]=discretize(a,[-2 0 2 12],"
            "'IncludedEdge','right');"
            " elseif d==2, [out,ee]=discretize(a,3);"
            " elseif d==3,"
            " [out,ee]=discretize(a,ev,vv,"
            "'IncludedEdge','right');"
            " elseif d==4,"
            " [out,ee]=discretize(a,[-2 0 2 12],"
            "[10 -0 -5]);"
            " elseif d==5,"
            " [out,ee]=discretize(a,4,[7 8 9 10],"
            "' includededge ',' RIGHT ');"
            " elseif d==6,"
            " [a,ee]=discretize(a,ev); out=a;"
            " else [out,ee]=discretize(a,em,"
            "[10 -0 -5]);"
            " end"
            " el=el+numel(out)+numel(ee);"
            + fold("out") + fold("ee") +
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
        # (13, not the builtin's NaN); it compiles
        # as a user function.
        self.check("r=discretize(3);\n"
                   "function y=discretize(x)\n"
                   " y=x+10;\nend\n", 13.0)
        self.check("discretize=[7 8];"
                   " r=discretize(2);", 8.0)
        # Inside a user function, on local arrays.
        self.check("r=f(2);\nfunction y=f(x)\n"
                   " a=[x 1 x+1];"
                   " [b,e]=discretize(a,[0 2 4]);"
                   " y=b(1)*10+b(2);\nend\n", 21.0)

    def test_fallbacks_stay_with_interpreter(self):
        # A nested call, a bare statement and disp
        # of a wide result are not the assignment
        # form.
        self.check("a=[1 2];"
                   " r=sum(discretize(a,[0 1 2]));",
                   4.0, path="interpreter")
        self.check("a=[1 2]; disp(discretize(a,[0 1 2]));"
                   " r=1;", 1.0, path="interpreter")
        self.check("a=[1 2]; discretize(a,[0 1 2]); r=1;",
                   1.0, path="interpreter")
        # The 'categorical' form, with and without
        # names and beside 'IncludedEdge', is a
        # categorical result outside the real
        # subset.
        self.check("a=[0.5 1.5 9];"
                   " [b,e]=discretize(a,[0 1 2],"
                   "'categorical'); r=e(3);",
                   2.0, path="interpreter")
        self.check("a=[0.5 1.5];"
                   " [b,e]=discretize(a,[0 1 2],"
                   "'categorical',{'lo','hi'},"
                   "'IncludedEdge','right'); r=e(3);",
                   2.0, path="interpreter")
        self.check("a=[0.5 1.5];"
                   " [b,e]=discretize(a,[0 1 2],"
                   "'IncludedEdge','right',"
                   "'categorical'); r=e(3);",
                   2.0, path="interpreter")
        # A matrix-literal source, an edges literal
        # with an expression element and a
        # non-literal nbins stay with the
        # interpreter.
        self.check("[b,e]=discretize([1 2 3],[0 2 4]);"
                   " r=b(1)*10+b(3);",
                   12.0, path="interpreter")
        self.check("a=[1 2];"
                   " [b,e]=discretize(a,[-1/0 0 1/0]);"
                   " r=b(1)*10+b(2);",
                   22.0, path="interpreter")
        self.check("a=[1 2]; [b,e]=discretize(a,1+1);"
                   " r=b(1)*10+b(2);",
                   12.0, path="interpreter")
        # Built edges that are not strictly
        # increasing fall back at run time; the
        # interpreter's answer stands.
        self.check("a=[1e308 -1e308];"
                   " [b,e]=discretize(a,2); r=b(1);",
                   2.0, path="interpreter")
        self.check("a=[0 5e-324];"
                   " [b,e]=discretize(a,2); r=b(2);",
                   2.0, path="interpreter")
        self.check("a=[1e308 1e308];"
                   " [b,e]=discretize(a,2); r=b(1);",
                   2.0, path="interpreter")
        # Logical input never enters the real
        # subset.
        self.check("a=[true false true];"
                   " [b,e]=discretize(a,[0 1 2]);"
                   " r=b(1);", 2.0, path="interpreter")

    def test_errors_stand(self):
        for src in ("b=discretize(); r=1;",
                    "a=[1 2]; b=discretize(a); r=1;",
                    "a=[1 2]; [b,e]=discretize(a,0);"
                    " r=1;",
                    "a=[1 2]; [b,e]=discretize(a,-1);"
                    " r=1;",
                    "a=[1 2]; [b,e]=discretize(a,2.5);"
                    " r=1;",
                    "a=[1 2]; e=[2 0];"
                    " [b,ee]=discretize(a,e); r=1;",
                    "a=[1 2]; e=[0 0 1];"
                    " [b,ee]=discretize(a,e); r=1;",
                    "a=[1 2]; e=[0 2;1 3];"
                    " [b,ee]=discretize(a,e); r=1;",
                    "a=[1 2]; [b,e]=discretize(a,[2 0]);"
                    " r=1;",
                    "a=[1 2];"
                    " [b,e]=discretize(a,[0 0/0 2]);"
                    " r=1;",
                    "a=[1 2]; [b,e]=discretize(a,[]);"
                    " r=1;",
                    "a=[1 2]; v=[10 20 30];"
                    " [b,e]=discretize(a,[0 1 2],v);"
                    " r=1;",
                    "a=[1 2];"
                    " [b,e]=discretize(a,[0 1 2],"
                    "[10 20 30]); r=1;",
                    "a=[1 2];"
                    " [b,e]=discretize(a,[0 1 2],"
                    "'IncludedEdge','right',[10 20]);"
                    " r=1;",
                    "a=[1 2];"
                    " [b,e]=discretize(a,[0 1 2],"
                    "[10 20],'categorical'); r=1;",
                    "a=[1 2];"
                    " [b,e]=discretize(a,[0 1 2],"
                    "'Bogus',1); r=1;",
                    "a=[1 2];"
                    " [b,e]=discretize(a,[0 1 2],"
                    "'IncludedEdge'); r=1;",
                    "a=[1 2];"
                    " [b,e]=discretize(a,[0 1 2],"
                    "'IncludedEdge','middle'); r=1;",
                    "a=zeros(0,0); [b,e]=discretize(a,2);"
                    " r=1;",
                    "a=[0/0 1/0]; [b,e]=discretize(a,2);"
                    " r=1;",
                    "a=[1 2]; [b,e,c]=discretize(a,[0 2]);"
                    " r=1;",
                    "a=[1+2i 2];"
                    " [b,e]=discretize(a,[0 3]); r=1;",
                    "[b,e]=discretize('ba',[90 99]);"
                    " r=1;",
                    "[b,e]=discretize(y,[0 1]); r=1;",
                    "a=[1 2]; [b,e]=discretize(a,ee);"
                    " r=1;",
                    "a=[1 2];"
                    " [b,e]=discretize(a,[0 1 2],vv);"
                    " r=1;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing,
        # interpreter vs binary, same source; the
        # results agree bit for bit first. Before
        # step 343 this source fell back, so the
        # interpreter time is the pre-change time.
        src = ("a=zeros(1,500); s=12345;"
               " for i=1:numel(a)"
               " s=mod(s*48271,2147483647);"
               " a(i)=mod(s,1000)/10; end"
               " e=zeros(1,21);"
               " for i=1:numel(e), e(i)=(i-1)*5; end"
               " t=0; for k=1:1000,"
               " [b,ee]=discretize(a,e);"
               " t=t+b(1)+b(500)+ee(21);"
               " end r=t;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-discretize343-") as td:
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
        print(f"discretize hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
