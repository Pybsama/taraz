#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for [r, c] / [r, c, v] = find(...) in the
AOT subset (Plan-2 step 259).

find stayed with the interpreter in every form.
Now the two/three-output form compiles:
[r, c] = find(a) and [r, c, v] = find(a) with an
optional literal count n >= 1 and an exact
'first' / 'last' flag in any order, a repeated
flag's later reading standing. Hits run
column-major, a hit is x != 0 (NaN and +/-Inf
count, -0 does not), every output is a column
(0-by-1 when nothing hits, whatever the source
shape, empty sources included), v copies the
hit elements bit for bit, n keeps the first n
hits or, under 'last', the last n in
column-major order, '~' discards any output, a
repeated target keeps the later output, in
place either side, and a scalar source gives
r = c = 1, v = x for a hit and 0-by-1 outputs
otherwise. The single-output k = find(a) /
[k] = find(a) linear-index form, a non-literal,
zero, negative, fractional or doubled count,
case/space flag variants, an unknown flag, a
matrix-literal source and complex input stay
with the interpreter.
"""
import io
import contextlib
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
class TestAotFind259(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "s")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["s"].ravel()[0])
        if math.isnan(interp):
            self.assertTrue(math.isnan(value), src)
            return
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected), src)

    def test_basic_forms(self):
        # Column-major hits: (2,1)=3 before (1,2)=2.
        self.check("a=[0 2;3 0]; [r,c]=find(a);"
                   " s=r(1)*1000+r(2)*100+c(1)*10+c(2)"
                   "+numel(r)*10000+size(r,2);",
                   22113.0)
        self.check("a=[0 2;3 0]; [r,c,v]=find(a);"
                   " s=v(1)*10+v(2);", 32.0)
        self.check("a=[1;0;2]; [r,c,v]=find(a);"
                   " s=r(1)*1000+r(2)*100+c(2)*10+v(2);",
                   1312.0)
        self.check("a=[0 5 0 7]; [r,c]=find(a);"
                   " s=r(1)*1000+r(2)*100+c(1)*10+c(2);",
                   1124.0)
        # Source never modified; hot-loop reuse.
        self.check("a=[0 2;3 0]; [r,c,v]=find(a);"
                   " s=a(2)+a(3);", 5.0)
        self.check("a=[1 0 3]; s=0; for k=1:50,"
                   " [r,c,v]=find(a); s=s+numel(r)+v(1);"
                   " a=circshift(a,1); end")
        # A copy of an output indexes as an array.
        self.check("a=[1;0;2]; [r,c]=find(a); d=r;"
                   " s=d(2)*10+numel(d);", 32.0)

    def test_count_and_flags(self):
        self.check("a=[1 2 3 4]; [r,c,v]=find(a,2);"
                   " s=c(1)*100+c(2)*10+numel(c);", 122.0)
        self.check("a=[1 2 3 4]; [r,c,v]=find(a,2,"
                   "'last'); s=c(1)*100+c(2)*10+v(1);",
                   343.0)
        self.check("a=[1 2 3 4]; [r,c]=find(a,'last',2);"
                   " s=c(1)*10+c(2);", 34.0)
        self.check("a=[1 2 3 4]; [r,c]=find(a,1,'first');"
                   " s=c(1)+numel(c)*10;", 11.0)
        # 'last' without a count keeps every hit.
        self.check("a=[1 0 3]; [r,c]=find(a,'last');"
                   " s=c(1)*10+c(2)+numel(c)*100;", 213.0)
        # A repeated flag: the later reading stands.
        self.check("a=[1 2 3 4]; [r,c]=find(a,'last',"
                   "'first',2); s=c(1)*10+c(2);", 12.0)
        self.check("a=[1 2 3 4]; [r,c]=find(a,'first',"
                   "'last',2); s=c(1)*10+c(2);", 34.0)
        # A count past the hit total keeps all hits.
        self.check("a=[1 2;3 4]; [r,c,v]=find(a,99,"
                   "'last'); s=numel(r)*1000+sum(r)*100"
                   "+sum(c)*10+sum(v);", 4670.0)
        self.check("a=[1 2 3 4]; [r,c]=find(a,+2,"
                   "'last'); s=c(1)*10+c(2);", 34.0)

    def test_nan_inf_zero(self):
        # NaN and +/-Inf are hits, -0 and +0 are not.
        self.check("a=[0 0/0 1/0 -1/0 -0 5];"
                   " [r,c,v]=find(a);"
                   " s=numel(r)*1000+c(1)*100+c(4)*10"
                   "+(v(1)~=v(1))+(v(2)==1/0)*2"
                   "+(v(3)==-1/0)*4;", 4267.0)
        # v keeps the hit element itself, sign included.
        self.check("a=[0 -5]; [r,c,v]=find(a);"
                   " s=v(1);", -5.0)
        self.check("a=[1e-300 0]; [r,c,v]=find(a);"
                   " s=v(1)/1e-300;", 1.0)

    def test_empty_shapes(self):
        for shape in ("zeros(0,3)", "zeros(3,0)",
                      "zeros(0,0)", "zeros(1,0)",
                      "zeros(0,1)", "zeros(2,2)"):
            for form in ("find(a)", "find(a,2,'last')",
                         "find(a,'first')"):
                src = (f"a={shape}; [r,c,v]={form};"
                       " s=numel(r)+numel(c)+numel(v)"
                       "+size(r,1)*10+size(c,2)*100"
                       "+size(v,1)*1000;")
                self.check(src, 100.0)

    def test_discards_inplace_scalar(self):
        self.check("a=[1 0 3]; [~,c,~]=find(a);"
                   " s=c(1)*10+c(2);", 13.0)
        self.check("a=[1 0 3]; [r,~]=find(a);"
                   " s=numel(r);", 2.0)
        self.check("a=[1 0 3]; [~,~]=find(a); s=7;", 7.0)
        # Repeated target keeps the later output.
        self.check("a=[1 0 3;0 5 0]; [r,r,v]=find(a);"
                   " s=r(1)*100+r(2)*10+r(3);", 123.0)
        self.check("a=[1 0 3;0 5 0]; [r,c,r]=find(a);"
                   " s=r(1)*100+r(2)*10+r(3);", 153.0)
        # In place, either side.
        self.check("a=[1 0 3;0 5 0]; [a,c,v]=find(a);"
                   " s=a(1)*100+a(2)*10+a(3)"
                   "+size(a,2)*1000;", 1121.0)
        self.check("a=[1 0 3]; [r,c,a]=find(a);"
                   " s=a(1)*10+a(2);", 13.0)
        # Scalar source, hit and miss.
        self.check("x=5; [r,c,v]=find(x);"
                   " s=r(1)*100+c(1)*10+v(1);", 115.0)
        self.check("x=0; [r,c,v]=find(x);"
                   " s=numel(r)+size(r,2)*10;", 10.0)
        self.check("x=-0; [r,c,v]=find(x);"
                   " s=numel(r)+size(v,2)*10;", 10.0)
        self.check("x=0/0; [r,c,v]=find(x,1,'last');"
                   " s=r(1)+(v(1)~=v(1));", 2.0)
        self.check("x=-3; [r,c]=find(x);"
                   " s=r(1)*10+c(1);", 11.0)

    def test_seeded_batch_bitwise(self):
        # 4000 seeded cases in one compiled program,
        # hashing every r/c element and every v
        # element (exact code) with the shapes;
        # equal hashes and disp against the
        # interpreter. Sorted and reverse-sorted
        # sources are folded in by pattern.
        src = (
            "s=987654321; h1=0; h2=0;"
            " for c=1:4000"
            " nr=1+mod(c,5); nc=1+mod(c*7,6);"
            " a=zeros(nr,nc);"
            " for k=1:nr*nc"
            " s=mod(s*48271,2147483647);"
            " vv=mod(s,5)-2; t=mod(s,89);"
            " e=mod(s,7)-3;"
            " x=vv*2^e;"
            " if t==0, x=1/0; elseif t==1, x=-1/0;"
            " elseif t==2, x=0/0; elseif t==3, x=-(0/0);"
            " elseif t==4, x=-0; elseif t==5, x=0; end"
            " a(k)=x; end"
            " p=mod(c,11);"
            " if p==0"
            " for k=1:nr*nc, a(k)=k-2; end"
            " elseif p==1"
            " for k=1:nr*nc, a(k)=nr*nc-k-1; end"
            " end"
            " d=mod(c,8);"
            " if d==0, [r,cc,v]=find(a);"
            " elseif d==1, [r,cc,v]=find(a,1);"
            " elseif d==2, [r,cc,v]=find(a,2,'last');"
            " elseif d==3, [r,cc]=find(a); v=r;"
            " elseif d==4, [r,cc,v]=find(a,'last');"
            " elseif d==5, [r,cc,v]=find(a,3,'first');"
            " elseif d==6, [r,cc]=find(a,2,'last');"
            " v=cc;"
            " else [r,cc,v]=find(a,'first',1); end"
            " h1=mod(h1*1000003+size(r,1)*100+size(r,2)"
            "+size(cc,1)*7+size(v,2)*13,2147483647);"
            " h2=mod(h2*999983+numel(r)*100+numel(v),"
            "1000000007);"
            " for k=1:numel(r)"
            " x=v(k);"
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
            "+sg*7+ex+2000+r(k)*31+cc(k)*37,"
            "2147483647);"
            " h2=mod(h2*999983+mod(code,1000000007)"
            "+sg*13+ex+2000+r(k)*17+cc(k)*19,"
            "1000000007);"
            " end end"
            " disp(h1); disp(h2); s=h1;")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            value, path = run_aot(src, "s")
        self.assertEqual(path, "compiled")
        interp = run_source(src)
        self.assertEqual(bits(value),
                         bits(interp.env["s"].ravel()[0]))
        self.assertEqual(out.getvalue().splitlines(),
                         interp.output)

    def test_fallbacks(self):
        # The single-output linear-index form stays
        # with the interpreter, both spellings.
        self.check("a=[0 2;3 0]; k=find(a);"
                   " s=k(1)*10+k(2);", 23.0,
                   path="interpreter")
        self.check("a=[0 2;3 0]; [k]=find(a);"
                   " s=k(1)*10+k(2);", 23.0,
                   path="interpreter")
        self.check("[r,c]=find([0 2;3 0]); s=r(1);", 2.0,
                   path="interpreter")
        self.check("a=[1 2 3 4]; n=2; [r,c]=find(a,n,"
                   "'last'); s=c(1)*10+c(2);", 34.0,
                   path="interpreter")
        self.check("a=[1 2 3 4]; [r,c]=find(a,' LAST ',"
                   "2); s=c(1)*10+c(2);", 34.0,
                   path="interpreter")
        self.check("a=[1 2 3 4]; [r,c]=find(a,1/0,"
                   "'last'); s=numel(c);", 4.0,
                   path="interpreter")
        self.check("a=[1 2 3]; [r,c]=find(a,[2]);"
                   " s=numel(c);", 2.0, path="interpreter")
        value, path = run_aot(
            "a=[3+4i 0]; [r,c,v]=find(a); s=r(1);", "s")
        self.assertEqual(path, "interpreter")

    def test_errors(self):
        # find(X,0) returns empty by the step-262 contract
        # (ext_compat262 D2/D13); it is not an error.
        for src in ("a=[1 2 3]; [r,c,v,w]=find(a); s=1;",
                    "a=[1 2 3]; [r,c]=find(a,-1); s=1;",
                    "a=[1 2 3]; [r,c]=find(a,1.5); s=1;",
                    "a=[1 2 3]; [r,c]=find(a,2,3); s=1;",
                    "a=[1 2 3]; [r,c]=find(a,'middle');"
                    " s=1;",
                    "a=[1 2 3]; [r,c]=find(); s=1;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "s")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Every a(i) is nonzero (mod(i*7919,1000) is
        # a permutation step, never 0 for i <= 600),
        # so each find returns all 600 hits.
        src = ("a=zeros(1,600);"
               " for i=1:600, a(i)=mod(i*7919,1000)/1000;"
               " end"
               " s=0; for k=1:2000, a(1)=k/2000;"
               " [r,c,v]=find(a);"
               " s=s+numel(r)+c(600)+v(600); end")
        interp_value = float(
            run_source(src).env["s"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-find259-") as td:
            binary = compile_binary(src, "s", workdir=td)
            def run_bin():
                t0 = time.perf_counter()
                out = subprocess.run(
                    [binary], capture_output=True,
                    text=True, timeout=120)
                return time.perf_counter() - t0, out

            _, out = run_bin()
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertEqual(
                bits(float(out.stdout.strip())),
                bits(interp_value))
            bin_times, interp_times = [], []
            for _ in range(5):
                t0 = time.perf_counter()
                run_source(src)
                interp_times.append(
                    time.perf_counter() - t0)
                dt, _ = run_bin()
                bin_times.append(dt)
            med_i = statistics.median(interp_times)
            med_b = statistics.median(bin_times)
            print(f"\n[find hot loop] interpreter "
                  f"{med_i*1000:.1f}ms binary "
                  f"{med_b*1000:.2f}ms ratio "
                  f"{med_i/med_b:.1f}x value {interp_value}")
            self.assertLess(med_b, med_i)


if __name__ == "__main__":
    unittest.main()
