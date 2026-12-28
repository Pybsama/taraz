#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for [b,i] = sort(...) in the AOT subset
(Plan-2 step 251).

Single-output sort compiled since step 175; the
two-output index form stayed with the interpreter.
Now [b,i] = sort(a[, dim][, 'ascend'/'descend'])
compiles with the same literal form rules: i keeps
the source shape and holds the stable original
positions along the sort dimension, all ones for a
literal dim >= 3 (identity copy), '~' discards
either output, a repeated target keeps the later
output, in-place either side, scalar source gives
b = x, i = 1. Semantics probed against the
interpreter before implementation. Non-literal dim,
'MissingPlacement'/'ComparisonMethod' pairs,
matrix-literal/nested source and complex input stay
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
class TestAotSortIdx251(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        if math.isnan(interp):
            self.assertTrue(math.isnan(value), src)
            return
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected), src)

    def test_forms(self):
        self.check("a=[3 1 2]; [b,i]=sort(a);"
                   " r=b(1)*10000+b(3)*1000+i(1)*100"
                   "+i(2)*10+i(3);", 13231.0)
        self.check("a=[3;1;2]; [b,i]=sort(a);"
                   " r=i(1)*100+i(2)*10+i(3);", 231.0)
        self.check("a=[3 1;2 4]; [b,i]=sort(a);"
                   " r=b(1)*1000+b(2)*100+i(1)*10+i(3);",
                   2321.0)
        self.check("a=[3 1;2 4]; [b,i]=sort(a,2);"
                   " r=b(1)*1000+b(4)*100+i(1)*10+i(4);",
                   1422.0)
        self.check("a=[3 1 2]; [b,i]=sort(a,'descend');"
                   " r=b(1)*100+i(1)*10+i(3);", 312.0)
        self.check("a=[3 1;2 4]; [b,i]=sort(a,3);"
                   " r=b(1)*10+i(4);", 31.0)
        # Ties keep original order (stable), both ways.
        self.check("a=[2 1 2 1]; [b,i]=sort(a);"
                   " r=i(1)*1000+i(2)*100+i(3)*10+i(4);",
                   2413.0)
        self.check("a=[2 1 2 1]; [b,i]=sort(a,'descend');"
                   " r=i(1)*1000+i(2)*100+i(3)*10+i(4);",
                   1324.0)
        # NaN last ascending, first descending.
        self.check("a=[2 0/0 1]; [b,i]=sort(a);"
                   " r=i(1)*100+i(2)*10+i(3);", 312.0)
        self.check("a=[2 0/0 1]; [b,i]=sort(a,'descend');"
                   " r=i(1)*100+i(2)*10+i(3);", 213.0)
        # Signed zeros tie in input order, bits kept.
        self.check("a=[0 -0]; [b,i]=sort(a);"
                   " r=i(1)*10+i(2)+ (1/b(2)<0);", 13.0)
        self.check("a=[-0 0]; [b,i]=sort(a);"
                   " r=i(1)*10+i(2)+ (1/b(1)<0);", 13.0)
        # Discards, repeated target, in place both sides.
        self.check("a=[3 1 2]; [~,i]=sort(a); r=i(1);", 2.0)
        self.check("a=[3 1 2]; [b,~]=sort(a); r=b(3);", 3.0)
        self.check("a=[3 1 2]; [b,b]=sort(a);"
                   " r=b(1)*10+b(3);", 21.0)
        self.check("a=[2 1]; [a,i]=sort(a);"
                   " r=a(1)*10+i(2);", 11.0)
        self.check("a=[2 1]; [b,a]=sort(a);"
                   " r=b(1)*10+a(2);", 11.0)
        self.check("a=[2 1]; [a,a]=sort(a);"
                   " r=a(1)*10+a(2);", 21.0)
        # Scalar source and single-target massign.
        self.check("x=5; [b,i]=sort(x); r=b(1)*10+i(1);",
                   51.0)
        self.check("x=-0; [b,i]=sort(x); r=1/b(1)+i(1);",
                   -math.inf)
        self.check("a=[3 1 2]; [b]=sort(a); r=b(1);", 1.0)
        # Source never modified; hot loop reuse.
        self.check("a=[3 1 2]; [b,i]=sort(a); r=a(1);", 3.0)
        self.check("a=[3 1 2]; s=0; for k=1:50,"
                   " [b,i]=sort(a); s=s+i(1);"
                   " a=circshift(b,1); end r=s;")

    def test_empty_shapes(self):
        for shape in ("zeros(0,3)", "zeros(3,0)",
                      "zeros(0,0)", "zeros(1,0)",
                      "zeros(0,1)"):
            for form in ("sort(a)", "sort(a,1)",
                         "sort(a,2)", "sort(a,3)",
                         "sort(a,'descend')"):
                src = (f"a={shape}; [b,i]={form};"
                       " r=numel(b)+numel(i)"
                       "+size(b,1)*10+size(i,2);")
                self.check(src)

    def test_seeded_batch_bitwise(self):
        # 4000 seeded cases in one compiled program,
        # hashing every b element (exact code) and
        # every i element; equal hashes and disp
        # against the interpreter.
        src = (
            "s=987654321; h1=0; h2=0;"
            " for c=1:4000"
            " nr=1+mod(c,5); nc=1+mod(c*7,6);"
            " a=zeros(nr,nc);"
            " for k=1:nr*nc"
            " s=mod(s*48271,2147483647);"
            " v=mod(s,5)-2; t=mod(s,89);"
            " e=mod(s,7)-3;"
            " x=v*2^e;"
            " if t==0, x=1/0; elseif t==1, x=-1/0;"
            " elseif t==2, x=0/0; elseif t==3, x=-(0/0);"
            " elseif t==4, x=-0; elseif t==5, x=0; end"
            " a(k)=x; end"
            " d=mod(c,8);"
            " if d==0, [b,i]=sort(a);"
            " elseif d==1, [b,i]=sort(a,1);"
            " elseif d==2, [b,i]=sort(a,2);"
            " elseif d==3, [b,i]=sort(a,'descend');"
            " elseif d==4, [b,i]=sort(a,2,'descend');"
            " elseif d==5, [b,i]=sort(a,3);"
            " elseif d==6, [b,i]=sort(a,'ascend');"
            " else [b,i]=sort(a,1,'descend'); end"
            " h1=mod(h1*1000003+size(b,1)*100+size(b,2),"
            "2147483647);"
            " h2=mod(h2*999983+size(i,1)*100+size(i,2),"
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
            "+sg*7+ex+2000+i(k)*31,2147483647);"
            " h2=mod(h2*999983+mod(code,1000000007)"
            "+sg*13+ex+2000+i(k)*17,1000000007);"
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

    def test_fallbacks_and_errors(self):
        self.check("a=[3 1 2]; d=1; [b,i]=sort(a,d);"
                   " r=i(1);", 1.0, path="interpreter")
        self.check("a=[3 0/0 1]; [b,i]=sort(a,"
                   "'MissingPlacement','first'); r=i(1);",
                   path="interpreter")
        self.check("[b,i]=sort([3 1 2]); r=i(1);", 2.0,
                   path="interpreter")
        value, path = run_aot(
            "a=[3+4i 0]; [b,i]=sort(a); r=i(1);", "r")
        self.assertEqual(path, "interpreter")
        for src in ("a=[3 1 2]; [b,i]=sort(a,0); r=i(1);",
                    "a=[3 1 2]; [b,i]=sort(a,1.5); r=i(1);",
                    "a=[3 1 2]; [b,i,j]=sort(a); r=i(1);"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        src = ("a=zeros(1,600);"
               " for i=1:600, a(i)=mod(i*7919,1000)/1000;"
               " end"
               " s=0; for k=1:10000, a(1)=k/10000;"
               " [b,ix]=sort(a);"
               " s=s+b(1)+ix(600); end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-sort251-") as td:
            binary = compile_binary(src, "r", workdir=td)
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
            print(f"\n[sort-idx hot loop] interpreter "
                  f"{med_i*1000:.1f}ms binary "
                  f"{med_b*1000:.2f}ms ratio "
                  f"{med_i/med_b:.1f}x value {interp_value}")
            self.assertLess(med_b, med_i)


if __name__ == "__main__":
    unittest.main()
