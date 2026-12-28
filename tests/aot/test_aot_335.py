#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for sortrows in the AOT subset
(step 335).

The name was not in aot.py before this step
(circshift, tril / triu and diag already
compiled since steps 247/263/267; padarray
entered at 331). Now b = sortrows(a[, column]
[, direction][, options]), [b, idx] =
sortrows(...) and the scalar-source forms
compile, and the name in a scalar context
compiles only when the result is 1-by-1.

Semantics are the interpreter's, probed before
implementation: rows sort lexicographically by
the listed columns, a signed literal column
list read in its ravel order with a negative
column descending, an empty column list the
identity, no column list every column in
order, a plain 'ascend' / 'descend' direction
broadcasting over the sorted columns and a
direction cell holding one entry per sorted
column, the later reading of each option kind
standing. The sort is stable, +0 and -0 tie,
NaN ties with NaN and falls to the next
column and otherwise sits last ascending and
first descending under 'MissingPlacement'
'auto', pinned first or last otherwise;
'ComparisonMethod' 'abs' orders by magnitude
then angle (a negative or -0 element's angle
pi). Every element of b is a bit copy, NaN
payload, signed zero and Inf included, idx
the original row positions as a column, empty
shapes included. In place and repeated
targets compute aside in scratch first. A
column past the source width and a direction
cell of the wrong length beside no column
list fall back at run time so the
interpreter's error stands, as do a zero,
fractional, non-literal or second column
list, a negative column beside an explicit
direction, a direction cell of the wrong
length beside a column list, a matrix-literal,
nested, string or expression source, an
unknown or case-variant flag, and complex or
logical input.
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
class TestAotSortrows335(unittest.TestCase):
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
        # Default: every column, ascending,
        # lexicographic and stable.
        self.check("a=[2 5;1 9;2 3]; b=sortrows(a);"
                   " r=b(1,1)*100+b(2,2)*10+b(3,2);",
                   135.0)
        # A signed column list, read in ravel
        # order; a negative column descends.
        self.check("a=[2 5;1 9;2 3];"
                   " b=sortrows(a,[2 -1]);"
                   " r=b(1,1)*10+b(3,1);", 21.0)
        self.check("a=[2 5;1 9;2 3];"
                   " b=sortrows(a,[2;1]);"
                   " r=b(1,2)*10+b(3,2);", 39.0)
        self.check("a=[2 5;1 9;2 3];"
                   " b=sortrows(a,-2);"
                   " r=b(1,2)*10+b(3,2);", 93.0)
        # An empty column list is the identity.
        self.check("a=[2 5;1 9]; b=sortrows(a,[]);"
                   " r=b(1,1)*10+b(2,1);", 21.0)
        # A plain direction broadcasts, before or
        # after the column list; the later reading
        # stands.
        self.check("a=[2 5;1 9;2 3];"
                   " b=sortrows(a,'descend');"
                   " r=b(1,2)*10+b(3,2);", 59.0)
        self.check("a=[2 5;1 9;2 3];"
                   " b=sortrows(a,'descend',1);"
                   " r=b(1,2)*10+b(3,2);", 59.0)
        self.check("a=[2 5;1 9];"
                   " b=sortrows(a,'ascend','descend');"
                   " r=b(1,1);", 2.0)
        # A direction cell, one entry per sorted
        # column, with and without a column list.
        self.check("a=[2 5;1 9;2 3];"
                   " b=sortrows(a,{'descend','ascend'});"
                   " r=b(1,2)*10+b(2,2);", 35.0)
        self.check("a=[2 5;1 9;2 3];"
                   " b=sortrows(a,[1 2],"
                   "{'descend','ascend'});"
                   " r=b(1,2)*10+b(2,2);", 35.0)
        self.check("a=[2 5;1 9;2 3];"
                   " b=sortrows(a,{'descend';'ascend'});"
                   " r=b(1,2)*10+b(2,2);", 35.0)
        # NaN last ascending, first descending;
        # NaN ties with NaN and the next column
        # decides.
        self.check("a=[0/0 1;1 2;-1/0 3;1/0 4];"
                   " [b,idx]=sortrows(a);"
                   " r=idx(1)*1000+idx(2)*100"
                   "+idx(3)*10+idx(4);", 3241.0)
        self.check("a=[0/0 1;1 2;-1/0 3;1/0 4];"
                   " [b,idx]=sortrows(a,'descend');"
                   " r=idx(1)*1000+idx(2)*100"
                   "+idx(3)*10+idx(4);", 1423.0)
        self.check("a=[0/0 2;0/0 1;1 0];"
                   " [b,idx]=sortrows(a);"
                   " r=idx(1)*100+idx(2)*10+idx(3);",
                   321.0)
        # MissingPlacement pins NaN either way.
        self.check("a=[0/0 1;1 2];"
                   " [b,idx]=sortrows(a,"
                   "'MissingPlacement','first');"
                   " r=idx(1)*10+idx(2);", 12.0)
        self.check("a=[0/0 1;1 2];"
                   " [b,idx]=sortrows(a,'descend',"
                   "'MissingPlacement','last');"
                   " r=idx(1)*10+idx(2);", 21.0)
        # ComparisonMethod 'abs': magnitude, then
        # angle, so +0 precedes -0 ascending.
        self.check("a=[-2 1;1 2;-0 3;0 4];"
                   " [b,idx]=sortrows(a,"
                   "'ComparisonMethod','abs');"
                   " r=idx(1)*1000+idx(2)*100"
                   "+idx(3)*10+idx(4);", 4321.0)
        self.check("a=[-2 1;2 2;-1 3;1 4];"
                   " [b,idx]=sortrows(a,'descend',"
                   "'ComparisonMethod','abs');"
                   " r=idx(1)*1000+idx(2)*100"
                   "+idx(3)*10+idx(4);", 1234.0)
        # Signed zero is a bit copy and ties with
        # +0 stably (1/x reads the sign).
        self.check("a=[-0 1;0 2;0 3;-0 4];"
                   " b=sortrows(a); r=1/b(1,1);",
                   float("-inf"))
        self.check("a=[0 1;-0 2]; b=sortrows(a);"
                   " r=1/b(1,1);", float("inf"))
        # A scalar source and a row source.
        self.check("x=5; [b,idx]=sortrows(x,-1);"
                   " r=b(1,1)*10+idx(1);", 51.0)
        self.check("a=[3 1 2]; [b,idx]=sortrows(a);"
                   " r=b(1,1)*10+idx(1);", 31.0)

    def test_multi_output_and_empty(self):
        self.check("a=[2 5;1 9;2 3];"
                   " [b,idx]=sortrows(a);"
                   " r=idx(1)*100+idx(2)*10+idx(3);",
                   231.0)
        self.check("a=[2 5;1 9]; [~,idx]=sortrows(a,-1);"
                   " r=idx(1)*10+idx(2);", 12.0)
        self.check("a=[2 5;1 9]; [b,~]=sortrows(a);"
                   " r=b(1,1)*10+b(2,1);", 12.0)
        # A repeated target keeps the later output.
        self.check("a=[2 5;1 9]; [a,a]=sortrows(a);"
                   " r=size(a,1)*10+size(a,2)+a(2);",
                   22.0)
        self.check("a=[2 5;1 9]; [b,b]=sortrows(a);"
                   " r=size(b,1)*10+size(b,2)+b(2);",
                   22.0)
        # Empty shapes keep their shape; idx is
        # rows-by-1.
        self.check("a=zeros(0,3); [b,idx]=sortrows(a,3);"
                   " r=size(b,1)*100+size(b,2)*10"
                   "+size(idx,1);", 30.0)
        self.check("a=zeros(3,0); [b,idx]=sortrows(a);"
                   " r=size(b,1)*10+idx(3);", 33.0)
        self.check("a=zeros(3,0);"
                   " [b,idx]=sortrows(a,{});"
                   " r=size(b,2)*10+idx(2);", 2.0)
        self.check("a=zeros(0,0); [b,idx]=sortrows(a);"
                   " r=size(b,1)*10+size(idx,1);", 0.0)
        self.check("a=zeros(1,0); [b,idx]=sortrows(a);"
                   " r=idx(1);", 1.0)

    def test_scalar_context(self):
        # Only a 1-by-1 result compiles in a
        # scalar context.
        self.check("x=5; r=sortrows(x)+1;", 6.0)
        self.check("a=[5]; r=sortrows(a,-1)+1;", 6.0)
        # A wider result is an array: the whole
        # program falls back.
        self.check("a=[2 5;1 9]; r=sortrows(a);", 1.0,
                   path="interpreter")
        self.check("a=[5 6]; r=sortrows(a);", 5.0,
                   path="interpreter")

    def test_in_place(self):
        self.check("a=[2 5;1 9;2 3]; a=sortrows(a);"
                   " r=a(1,1)*100+a(2,2)*10+a(3,2);",
                   135.0)
        self.check("a=[2 5;1 9;2 3];"
                   " [a,idx]=sortrows(a,-2);"
                   " r=a(1,2)*10+idx(1);", 92.0)
        self.check("a=[3;1;2]; a=sortrows(a,'descend');"
                   " r=a(1)*100+a(3);", 301.0)

    def test_seeded_batch_bitwise(self):
        # 4000 seeded cases in one compiled
        # program: the form cycles eight spellings
        # (default, 'descend', a negative column,
        # an empty column list, MissingPlacement
        # 'first' descending, ComparisonMethod
        # 'abs', a column with a plain direction,
        # in place), source shapes cycle through
        # 0..4 rows and 1..4 columns, and the
        # values are v*2^e with v in -3..3 and e
        # in -2..2, with -0, NaN, +/-Inf, +/-1e308
        # and 5e-324 injected. Both outputs are
        # folded into two modular hashes by the
        # exact code of step 319, so a one-position
        # or one-bit difference anywhere changes
        # the hash. Equal hashes and equal element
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
            " idx=zeros(1,1);"
            " for cc=1:4000"
            " d=mod(cc,8);"
            " a=zeros(mod(cc,5),1+mod(cc*3,4));"
            " for i=1:numel(a)"
            + (value % (("a(i)",) * 8)) +
            " end"
            " if d==0, [out,idx]=sortrows(a);"
            " elseif d==1, [out,idx]=sortrows(a,'descend');"
            " elseif d==2, [out,idx]=sortrows(a,-1);"
            " elseif d==3, [out,idx]=sortrows(a,[]);"
            " elseif d==4, [out,idx]=sortrows(a,'descend',"
            "'MissingPlacement','first');"
            " elseif d==5, [out,idx]=sortrows(a,"
            "'ComparisonMethod','abs');"
            " elseif d==6, [out,idx]=sortrows(a,[1 1],"
            "'descend');"
            " else a=sortrows(a,[1]); out=a;"
            " idx=zeros(size(a,1),1); end"
            " el=el+numel(out)+numel(idx);"
            + fold("out") + fold("idx") +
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
        # (13, not the builtin's 3); it compiles
        # as a user function.
        self.check("r=sortrows(3);\n"
                   "function y=sortrows(x)\n"
                   " y=x+10;\nend\n", 13.0)
        self.check("sortrows=[7 8];"
                   " r=sortrows(2);", 8.0)
        # Inside a user function, on local arrays.
        self.check("r=f(2);\nfunction y=f(x)\n"
                   " a=[x 1;x-1 9];"
                   " [b,idx]=sortrows(a);"
                   " y=b(1,1)*10+idx(1);\nend\n", 12.0)

    def test_fallbacks_stay_with_interpreter(self):
        # A nested call, a bare statement and disp
        # of a wide result are not the assignment
        # form.
        self.check("a=[2 5;1 9];"
                   " r=sum(sum(sortrows(a)));",
                   17.0, path="interpreter")
        self.check("a=[2 5;1 9]; disp(sortrows(a)); r=1;",
                   1.0, path="interpreter")
        self.check("a=[2 5;1 9]; sortrows(a); r=1;", 1.0,
                   path="interpreter")
        # A matrix-literal source, a variable
        # column list and case / space flag
        # variants stay with the interpreter.
        self.check("b=sortrows([2 5;1 9]); r=b(1,1);",
                   1.0, path="interpreter")
        self.check("a=[2 5;1 9]; c=[2 -1];"
                   " b=sortrows(a,c); r=b(1,1);",
                   2.0, path="interpreter")
        self.check("a=[2 5;1 9];"
                   " b=sortrows(a,'DESCEND'); r=b(1,1);",
                   2.0, path="interpreter")
        self.check("a=[2 5;1 9];"
                   " b=sortrows(a,' descend '); r=b(1,1);",
                   2.0, path="interpreter")
        self.check("a=[2 5;1 9];"
                   " b=sortrows(a,\"descend\"); r=b(1,1);",
                   2.0, path="interpreter")
        # A char source sorts its rows in the
        # interpreter and stays there.
        self.check("b=sortrows('ba'); r=double(b(1));",
                   98.0, path="interpreter")
        # Logical and complex input never enter
        # the real subset.
        self.check("a=[true false;false true];"
                   " b=sortrows(a); r=b(1,2);",
                   1.0, path="interpreter")
        self.check("a=[1+2i 1;1 2]; b=sortrows(a);"
                   " r=real(b(1,1));",
                   1.0, path="interpreter")

    def test_errors_stand(self):
        for src in ("b=sortrows(); r=1;",
                    "a=[2 5;1 9]; b=sortrows(a,3); r=1;",
                    "a=[2 5;1 9]; b=sortrows(a,0); r=1;",
                    "a=[2 5;1 9]; b=sortrows(a,1.5); r=1;",
                    "a=[2 5;1 9];"
                    " b=sortrows(a,-1,'descend'); r=1;",
                    "a=[2 5;1 9]; b=sortrows(a,1,2); r=1;",
                    "a=[2 5;1 9];"
                    " b=sortrows(a,'bogus'); r=1;",
                    "a=[2 5;1 9];"
                    " b=sortrows(a,{'descend'}); r=1;",
                    "a=[2 5;1 9];"
                    " b=sortrows(a,[1 2],{'descend'});"
                    " r=1;",
                    "a=[2 5;1 9];"
                    " b=sortrows(a,'MissingPlacement',"
                    "'bogus'); r=1;",
                    "a=[2 5;1 9];"
                    " b=sortrows(a,'MissingPlacement');"
                    " r=1;",
                    "a=zeros(3,0); b=sortrows(a,1); r=1;",
                    "b=sortrows({1}); r=1;",
                    "b=sortrows(y); r=1;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing,
        # interpreter vs binary, same source; the
        # results agree bit for bit first. Before
        # step 335 this source fell back, so the
        # interpreter time is the pre-change time.
        src = ("a=zeros(100,4); s=12345;"
               " for i=1:numel(a)"
               " s=mod(s*48271,2147483647);"
               " a(i)=mod(s,1000); end"
               " t=0; for k=1:2000,"
               " [b,idx]=sortrows(a,[2 -1]);"
               " t=t+b(1,1)+b(100,4)+idx(50);"
               " end r=t;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-sortrows335-") as td:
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
        print(f"sortrows hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
