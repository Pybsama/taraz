#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for [m,i] = min/max(...) in the AOT subset
(Plan-2 step 255).

Single-output min/max compiled since step 139; the
two-output index form stayed with the interpreter.
Now [m,i] = min(a[, [], dim | 'all']
[, 'omitnan'/'includenan']) and max kin compile with
literal dim 1, 2 or >= 3 (identity copy, i all
ones), the default first non-singleton dimension,
i the first extremum's position along the operating
dimension (the linear index for 'all'), '~'
discarding either output, a repeated target keeping
the later output, in-place either side, a scalar
source giving m = x, i = 1, and an empty source
keeping its shape in both outputs. NaN is omitted
by default (an all-NaN slice is its first element),
'includenan' takes the first NaN, and a tie (signed
zeros included) keeps the first element in slice
order. A dimension without the [] placeholder
(elementwise), a non-literal/vecdim/doubled
dimension, 'ComparisonMethod', case/space flag
variants, a matrix-literal source and complex input
stay with the interpreter.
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
class TestAotMinMaxIdx255(unittest.TestCase):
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

    def test_min_forms(self):
        self.check("a=[3 1 2]; [m,i]=min(a);"
                   " r=m*10+i;", 12.0)
        self.check("a=[3;1;2]; [m,i]=min(a);"
                   " r=m*10+i;", 12.0)
        # Matrix default: column-wise, 1-by-2 outputs.
        self.check("a=[3 1;2 4]; [m,i]=min(a);"
                   " r=m(1)*1000+m(2)*100+i(1)*10+i(2)"
                   "+size(m,1)*10000+size(i,2);",
                   12123.0)
        self.check("a=[3 1;2 4]; [m,i]=min(a,[],1);"
                   " r=m(1)*1000+m(2)*100+i(1)*10+i(2);",
                   2121.0)
        self.check("a=[3 1;2 4]; [m,i]=min(a,[],2);"
                   " r=m(1)*1000+m(2)*100+i(1)*10+i(2)"
                   "+size(m,1)*10000+size(m,2);",
                   21222.0)
        self.check("a=[3 1 2]; [m,i]=min(a,[],'omitnan');"
                   " r=m*10+i;", 12.0)
        self.check("a=[3 1 2]; [m,i]=min(a,'omitnan');"
                   " r=m*10+i;", 12.0)
        # Source never modified; hot-loop reuse.
        self.check("a=[3 1 2]; [m,i]=min(a); r=a(1);", 3.0)
        self.check("a=[3 1 2]; s=0; for k=1:50,"
                   " [m,i]=min(a); s=s+i;"
                   " a=circshift(a,1); end r=s;")

    def test_max_forms(self):
        self.check("a=[3 1 2]; [m,i]=max(a);"
                   " r=m*10+i;", 31.0)
        self.check("a=[3;1;2]; [m,i]=max(a);"
                   " r=m*10+i;", 31.0)
        self.check("a=[3 1;2 4]; [m,i]=max(a);"
                   " r=m(1)*100+m(2)*10+i(2);", 342.0)
        self.check("a=[3 1;2 4]; [m,i]=max(a,[],2);"
                   " r=m(1)*1000+m(2)*100+i(1)*10+i(2);",
                   3412.0)
        self.check("a=[3 1 2]; [m,i]=max(a,[],2,"
                   "'includenan'); r=m*10+i;", 31.0)

    def test_all_and_dim3(self):
        # 'all': i is the column-major linear index.
        self.check("a=[3 1;2 4]; [m,i]=min(a,'all');"
                   " r=m*10+i;", 13.0)
        self.check("a=[3 1;2 4]; [m,i]=max(a,[],'all');"
                   " r=m*10+i;", 44.0)
        self.check("a=[3 1;2 4]; [m,i]=min(a,'all',"
                   "'includenan'); r=m*10+i;", 13.0)
        # Literal dim >= 3: identity copy, i all ones.
        self.check("a=[3 1;2 4]; [m,i]=min(a,[],3);"
                   " r=m(2)*10+i(4)+size(m,1)*100;", 221.0)
        self.check("a=[3 1 2]; [m,i]=max(a,[],99);"
                   " r=m(3)*10+i(1);", 21.0)

    def test_nan_inf_zero_ties(self):
        # NaN omitted by default, either position.
        self.check("a=[2 0/0 1]; [m,i]=min(a);"
                   " r=m*10+i;", 13.0)
        self.check("a=[0/0 2 1]; [m,i]=max(a);"
                   " r=m*10+i;", 22.0)
        # 'includenan' takes the first NaN.
        self.check("a=[2 0/0 1]; [m,i]=min(a,"
                   "'includenan'); r=i+(m~=m);", 3.0)
        self.check("a=[2 1 0/0 0/0]; [m,i]=max(a,[],2,"
                   "'includenan'); r=i+(m~=m);", 4.0)
        # All-NaN slice: its first element, index 1.
        self.check("a=[0/0 -(0/0)]; [m,i]=min(a);"
                   " r=i+(m~=m);", 2.0)
        self.check("a=[0/0;0/0]; [m,i]=max(a);"
                   " r=i+(m~=m);", 2.0)
        # Inf is an ordinary value.
        self.check("a=[1/0 5]; [m,i]=min(a);"
                   " r=m*10+i;", 52.0)
        self.check("a=[1/0 5]; [m,i]=max(a);"
                   " r=i+(m==1/0);", 2.0)
        self.check("a=[-1/0 5]; [m,i]=min(a);"
                   " r=i+(m==-1/0);", 2.0)
        # Ties keep the first element, signed zeros
        # included, bits kept.
        self.check("a=[2 1 1 2]; [m,i]=min(a); r=i;", 2.0)
        self.check("a=[2 1 1 2]; [m,i]=max(a); r=i;", 1.0)
        self.check("a=[0 -0]; [m,i]=min(a);"
                   " r=i+(1/m>0);", 2.0)
        self.check("a=[-0 0]; [m,i]=min(a);"
                   " r=i+(1/m<0);", 2.0)
        self.check("a=[0 -0]; [m,i]=max(a);"
                   " r=i+(1/m>0);", 2.0)
        self.check("a=[-0 0]; [m,i]=max(a);"
                   " r=i+(1/m<0);", 2.0)

    def test_empty_shapes(self):
        for shape in ("zeros(0,3)", "zeros(3,0)",
                      "zeros(0,0)", "zeros(1,0)",
                      "zeros(0,1)"):
            for form in ("min(a)", "max(a,[],1)",
                         "min(a,[],2)", "max(a,'all')",
                         "min(a,[],3)",
                         "max(a,'includenan')"):
                src = (f"a={shape}; [m,i]={form};"
                       " r=numel(m)+numel(i)"
                       "+size(m,1)*10+size(i,2);")
                self.check(src)

    def test_discards_inplace_scalar(self):
        self.check("a=[3 1 2]; [~,i]=min(a); r=i;", 2.0)
        self.check("a=[3 1 2]; [m,~]=max(a); r=m;", 3.0)
        self.check("a=[3 1 2]; [~,~]=min(a); r=7;", 7.0)
        self.check("a=[3 1 2]; [m]=min(a); r=m;", 1.0)
        # Repeated target keeps the later output.
        self.check("a=[3 1;2 4]; [m,m]=min(a);"
                   " r=m(1)*10+m(2);", 21.0)
        # In place, either side and both.
        self.check("a=[3 1;2 4]; [a,i]=min(a);"
                   " r=a(1)*100+a(2)*10+i(1)"
                   "+size(a,1)*1000+size(a,2);", 1214.0)
        self.check("a=[3 1;2 4]; [m,a]=max(a,[],2);"
                   " r=m(2)*10+a(2);", 42.0)
        self.check("a=[3 1;2 4]; [a,a]=min(a);"
                   " r=a(1)*10+a(2);", 21.0)
        self.check("a=[3 1 2]; [a,i]=max(a,'all');"
                   " r=a(1)*10+i;", 31.0)
        # Scalar source and single-target massign.
        self.check("x=5; [m,i]=max(x,[],3);"
                   " r=m*10+i;", 51.0)
        self.check("x=-0; [m,i]=min(x); r=1/m+i;",
                   -math.inf)
        self.check("x=0/0; [m,i]=min(x,'includenan');"
                   " r=i+(m~=m);", 2.0)

    def test_seeded_batch_bitwise(self):
        # 4000 seeded cases in one compiled program,
        # hashing every m element (exact code) and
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
            " d=mod(c,10);"
            " if d==0, [m,i]=min(a);"
            " elseif d==1, [m,i]=max(a);"
            " elseif d==2, [m,i]=min(a,[],1);"
            " elseif d==3, [m,i]=max(a,[],2);"
            " elseif d==4, [m,i]=min(a,'all');"
            " elseif d==5, [m,i]=max(a,[],'all');"
            " elseif d==6, [m,i]=min(a,[],3);"
            " elseif d==7, [m,i]=max(a,'includenan');"
            " elseif d==8, [m,i]=min(a,[],2,"
            "'includenan');"
            " else [m,i]=max(a,[],1,'omitnan'); end"
            " h1=mod(h1*1000003+size(m,1)*100+size(m,2),"
            "2147483647);"
            " h2=mod(h2*999983+size(i,1)*100+size(i,2),"
            "1000000007);"
            " for k=1:numel(m)"
            " x=m(k);"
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

    def test_fallbacks(self):
        # dim 1 on a row vector is the identity:
        # i = [1 1 1], so r(1) = 1 (interpreter truth,
        # coordinator-corrected expectation).
        self.check("a=[3 1 2]; d=1; [m,i]=min(a,[],d);"
                   " r=i;", 1.0, path="interpreter")
        self.check("[m,i]=min([3 1 2]); r=i;", 2.0,
                   path="interpreter")
        self.check("a=[3 1;2 4]; [m,i]=min(a,[],[1 2]);"
                   " r=m*10+i;", 13.0, path="interpreter")
        self.check("a=[3 1 2]; [m,i]=min(a,[],1,"
                   "'ComparisonMethod','abs'); r=i;",
                   1.0, path="interpreter")
        self.check("a=[2 0/0 1]; [m,i]=min(a,"
                   "'IncludeNaN'); r=i;", 2.0,
                   path="interpreter")
        value, path = run_aot(
            "a=[3+4i 0]; [m,i]=min(a); r=i;", "r")
        self.assertEqual(path, "interpreter")

    def test_errors(self):
        for src in ("a=[3 1 2]; [m,i,j]=min(a); r=i;",
                    "a=[3 1 2]; [m,i]=min(a,[],0); r=i;",
                    "a=[3 1 2]; [m,i]=min(a,[],1.5); r=i;",
                    "a=[3 1 2]; [m,i]=min(a,1); r=i;",
                    "a=[3 1 2]; [m,i]=min(a,'all','all');"
                    " r=i;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        src = ("a=zeros(1,600);"
               " for i=1:600, a(i)=mod(i*7919,1000)/1000;"
               " end"
               " s=0; for k=1:20000, a(1)=k/20000;"
               " [m,ix]=max(a);"
               " s=s+m+ix; end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-minmax255-") as td:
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
            print(f"\n[minmax-idx hot loop] interpreter "
                  f"{med_i*1000:.1f}ms binary "
                  f"{med_b*1000:.2f}ms ratio "
                  f"{med_i/med_b:.1f}x value {interp_value}")
            self.assertLess(med_b, med_i)


if __name__ == "__main__":
    unittest.main()
