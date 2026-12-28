#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for conv in the AOT subset
(Plan-2 step 227).

Before this step `u=[1 2 3]; v=[10 20];
b=conv(u,v);` fell back to the interpreter:
polyval compiled in step 223, interp1 in
step 219, but convolution did not. Now
b = conv(u, v) and b = conv(u, v,
'full'|'same'|'valid') compile; u and v are
array variables, or scalar variables /
numeric literals as 1-by-1 values.

Semantics are the interpreter's _conv_builtin
over np.convolve, probed before implementation
and replicated exactly in double operations:
u and v vectors, row or column, empty
included; full length m+n-1, same the central
length-m part from floor(n/2), valid the
length max(m-n+1,0) part from n-1, the result
a column only when both inputs are columns
and not both 1-by-1, else a row. An empty
input gives zeros of u's shape under 'same'
and under 'valid' with an empty v, else
0-by-0. Products scatter into a +0-seeded
full result, outer loop over u when m >= n
and over v when n > m, the order np.convolve
accumulates in (probed bitwise, sizes to
1000), so a lone -0 product is +0. In place
computes aside; conv in a scalar context
compiles only for a 1-by-1 result. Case/space
shape variants, a matrix-literal (the literal
[] included), nested or expression data
argument and complex input stay with the
interpreter, as do at run time nonempty
matrix u or v, its errors standing.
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

CC = shutil.which("cc") or shutil.which("gcc") \
    or shutil.which("clang")


def bits(x):
    return struct.pack(">d", float(x)).hex()


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotConv227(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected), src)

    def test_plain_forms(self):
        self.check("u=[1 2 3]; v=[10 20]; b=conv(u,v);"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);",
                   14760.0)
        # Both columns: column result.
        self.check("u=[1;2;3]; v=[10;20]; b=conv(u,v);"
                   " r=size(b,1)*10+size(b,2)*100+b(4);",
                   200.0)
        # Mixed orientation: row result either way.
        self.check("u=[1;2;3]; v=[10 20]; b=conv(u,v);"
                   " r=size(b,1)*10+size(b,2)+b(2);", 54.0)
        self.check("u=[1 2 3]; v=[10;20]; b=conv(u,v);"
                   " r=size(b,1)*10+size(b,2)+b(2);", 54.0)
        # Scalar u / v as variable and as literal; a
        # scalar against a column keeps the column.
        self.check("u=5; v=[1;2]; b=conv(u,v);"
                   " r=size(b,1)*10+b(2);", 30.0)
        self.check("u=[1;2]; v=5; b=conv(u,v);"
                   " r=size(b,1)*10+b(2);", 30.0)
        self.check("v=[1 2]; b=conv(-3,v); r=b(2);", -6.0)
        self.check("u=[1 2]; b=conv(u,-3); r=b(2);", -6.0)
        self.check("b=conv(3,4); r=b(1)*10+size(b,1)"
                   "+size(b,2);", 122.0)
        # In place: target is u, then v.
        self.check("u=[1 2]; v=[3 4]; u=conv(u,v);"
                   " r=u(2)*10+size(u,2);", 103.0)
        self.check("u=[1 2]; v=[3 4]; v=conv(u,v);"
                   " r=v(3);", 8.0)

    def test_shape_forms(self):
        self.check("u=[1 2 3]; v=[10 20];"
                   " b=conv(u,v,'full'); r=b(4);", 60.0)
        # 'same' from floor(n/2): even and odd n, and
        # n longer than m.
        self.check("u=[1 2 3 4]; v=[10 20];"
                   " b=conv(u,v,'same');"
                   " r=b(1)*1000000+b(2)*10000+b(3)*100+b(4);",
                   40710080.0)
        self.check("u=[1 2 3 4]; v=[10 20 30];"
                   " b=conv(u,v,'same'); r=b(4);", 170.0)
        self.check("u=[1 2 3]; v=[10 20 30 40];"
                   " b=conv(u,v,'same');"
                   " r=size(b,2)*100000+b(1)*100+b(3);",
                   310170.0)
        self.check("u=[1;2;3]; v=[10;20];"
                   " b=conv(u,v,'same');"
                   " r=size(b,1)*1000+b(3);", 3060.0)
        # 'valid' from n-1; a longer v is empty, its
        # orientation still following both-columns.
        self.check("u=[1 2 3 4]; v=[10 20];"
                   " b=conv(u,v,'valid');"
                   " r=size(b,2)*10000+b(1)*10+b(3);",
                   30500.0)
        self.check("u=[1 2]; v=[10 20 30];"
                   " b=conv(u,v,'valid');"
                   " r=size(b,1)*10+size(b,2);", 10.0)
        self.check("u=[1;2]; v=[10;20;30];"
                   " b=conv(u,v,'valid');"
                   " r=size(b,1)*10+size(b,2);", 1.0)
        self.check("u=[1 2 3]; v=[10 20 30];"
                   " b=conv(u,v,'valid'); r=b(1);", 100.0)
        # In place under a shape.
        self.check("u=[1 2 3]; v=[10 20];"
                   " u=conv(u,v,'same'); r=u(2);", 70.0)

    def test_scalar_context_and_empty(self):
        self.check("r=conv(3,4)+0;", 12.0)
        self.check("u=[1 2 3]; v=[10 20 30];"
                   " r=conv(u,v,'valid')+0;", 100.0)
        self.check("u=5; v=[1 2]; r=conv(u,v,'same')+0;",
                   10.0)
        self.check("u=[1 2]; v=[3 4]; r=conv(u,v)+0;",
                   3.0, path="interpreter")
        # Empty inputs: 'same' keeps u's shape exactly,
        # 'valid' with an empty v likewise (zeros),
        # every other empty form is 0-by-0.
        self.check("u=zeros(0,3); v=[1 2];"
                   " b=conv(u,v,'same');"
                   " r=size(b,1)*10+size(b,2);", 3.0)
        self.check("u=zeros(3,0); v=[1;2];"
                   " b=conv(u,v,'same');"
                   " r=size(b,1)*10+size(b,2);", 30.0)
        self.check("u=[1 2]; v=zeros(0,0);"
                   " b=conv(u,v,'same');"
                   " r=size(b,2)*10+b(1)+b(2);", 20.0)
        self.check("u=[1;2]; v=zeros(0,3);"
                   " b=conv(u,v,'valid');"
                   " r=size(b,1)*10+size(b,2)+b(1);", 21.0)
        self.check("u=zeros(0,3); v=zeros(0,0);"
                   " b=conv(u,v,'valid');"
                   " r=size(b,1)*10+size(b,2);", 3.0)
        self.check("u=zeros(0,0); v=[1 2]; b=conv(u,v);"
                   " r=size(b,1)*10+size(b,2);", 0.0)
        self.check("u=[1 2]; v=zeros(0,0); b=conv(u,v);"
                   " r=size(b,1)*10+size(b,2);", 0.0)
        self.check("u=zeros(0,0); v=[1 2];"
                   " b=conv(u,v,'valid');"
                   " r=size(b,1)*10+size(b,2);", 0.0)

    def test_nan_inf_and_signed_zero(self):
        # The +0 seed: a lone -0 product is +0.
        self.check("u=[-0]; v=[1]; b=conv(u,v);"
                   " r=1/b(1);", math.inf)
        self.check("u=[-0]; v=[-1]; b=conv(u,v);"
                   " r=1/b(1);", math.inf)
        self.check("u=[1 -1]; v=[1 1]; b=conv(u,v);"
                   " r=1/b(2);", math.inf)
        self.check("u=[1/0]; v=[0]; b=conv(u,v); r=b(1);")
        self.check("u=[1 1/0]; v=[1 -1]; b=conv(u,v);"
                   " r=b(2);")
        # (The sign of a NaN input itself already
        # differs between compiled code and
        # interpreter, pre-existing as step 223
        # records; the result is NaN either way, and
        # the seeded batch folds NaN by class, not
        # sign.)
        value, path = run_aot(
            "u=[0/0]; v=[1]; b=conv(u,v); r=b(1);", "r")
        self.assertEqual(path, "compiled")
        self.assertTrue(math.isnan(value))
        # Extreme scale: the exact double scatter,
        # overflow and subnormal included.
        self.check("u=[1e308 1e308]; v=[1 1];"
                   " b=conv(u,v); r=b(2);", math.inf)
        self.check("u=[5e-324]; v=[1]; b=conv(u,v);"
                   " r=b(1);", 5e-324)
        self.check("u=[1e200 1]; v=[1e-200 1];"
                   " b=conv(u,v); r=b(2);")

    def test_seeded_batch_bitwise(self):
        # 4000 seeded cases in one compiled program,
        # forms cycling full / 'full' / 'same' /
        # 'valid' / in-place u / in-place v / scalar
        # u / scalar v; m 0..8 and n 0..9 in either
        # orientation (empty vectors included, a
        # 0-by-3 / 3-by-0 u every 37th case), so
        # both accumulation orders (m >= n, n > m)
        # and every empty shape run; Inf/-Inf/NaN/
        # -NaN/-0/subnormal injected into u and v.
        # Every result element is folded into two
        # modular hashes by exact sign/exponent/
        # significand code (as test_aot_223); equal
        # hashes and disp output against the
        # interpreter.
        src = (
            "s=987654321; h1=0; h2=0;"
            " for c=1:4000"
            " m=mod(c,9); n=mod(c*7,10);"
            " if mod(c,37)==0, u=zeros(0,3);"
            " elseif mod(c,37)==1, u=zeros(3,0);"
            " elseif mod(c,2)==0, u=zeros(1,m);"
            " else u=zeros(m,1); end"
            " for k=1:numel(u)"
            " s=mod(s*48271,2147483647);"
            " w=mod(s,8)-4; if w>=0, w=w+1; end"
            " t=mod(s,89); e=mod(s,61)-30;"
            " val=w*2^e;"
            " if t==0, val=1/0; elseif t==1, val=-1/0;"
            " elseif t==2, val=0/0;"
            " elseif t==3, val=-(0/0);"
            " elseif t==4, val=-0;"
            " elseif t==5, val=5e-324;"
            " elseif t==6, val=0; end"
            " u(k)=val; end"
            " if mod(c,3)==0, v=zeros(n,1);"
            " else v=zeros(1,n); end"
            " for k=1:numel(v)"
            " s=mod(s*48271,2147483647);"
            " w=mod(s,8)-4; if w>=0, w=w+1; end"
            " t=mod(s,97); e=mod(s,61)-30;"
            " val=w*2^e;"
            " if t==0, val=1/0; elseif t==1, val=-1/0;"
            " elseif t==2, val=0/0;"
            " elseif t==3, val=-(0/0);"
            " elseif t==4, val=-0;"
            " elseif t==5, val=5e-324;"
            " elseif t==6, val=0; end"
            " v(k)=val; end"
            " ps=mod(c,9)-4.5;"
            " d=mod(c,8);"
            " if d==0, b=conv(u,v);"
            " elseif d==1, b=conv(u,v,'full');"
            " elseif d==2, b=conv(u,v,'same');"
            " elseif d==3, b=conv(u,v,'valid');"
            " elseif d==4, u=conv(u,v,'same'); b=u;"
            " elseif d==5, v=conv(u,v); b=v;"
            " elseif d==6, b=conv(ps,v);"
            " else b=conv(u,ps,'valid'); end"
            " h1=mod(h1*1000003+size(b,1)*100+size(b,2),"
            "2147483647);"
            " h2=mod(h2*999983+size(b,1)*100+size(b,2),"
            "1000000007);"
            " for k=1:numel(b)"
            " val=b(k);"
            " if val~=val, code=4000001; sg=0; ex=0;"
            " elseif val==1/0, code=4000002; sg=0; ex=0;"
            " elseif val==-1/0, code=4000003; sg=0; ex=0;"
            " elseif val==0, code=4000004;"
            " sg=(1/val<0); ex=0;"
            " else sg=(val<0);"
            " ex=floor(log(abs(val))/log(2));"
            " mant=abs(val)/2^ex;"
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

    def test_fallbacks_stay_with_interpreter(self):
        self.check("b=conv([1 2],[3 4]); r=b(1);", 3.0,
                   path="interpreter")
        self.check("u=[1 2]; v=[3 4]; b=conv(u+0,v);"
                   " r=b(1);", 3.0, path="interpreter")
        self.check("u=[1 2]; b=conv(u,[]);"
                   " r=size(b,1)*10+size(b,2);", 0.0,
                   path="interpreter")
        # Case/space shape variants the interpreter
        # normalises itself.
        self.check("u=[1 2]; v=[3 4];"
                   " b=conv(u,v,' SAME '); r=b(1);", 10.0,
                   path="interpreter")
        self.check("function y=conv(a,b)\n"
                   " y=a+b;\nend\n"
                   "u=1; v=2; b=conv(u,v);"
                   " r=b(1);", 3.0, path="interpreter")
        self.check("conv=[10 20 30]; r=conv(2);", 20.0)
        value, path = run_aot(
            "u=[1+1i 2]; v=[3]; b=conv(u,v); r=b(1);",
            "r")
        self.assertEqual(path, "interpreter")

    def test_errors_stand(self):
        for src in ("u=[1 2;3 4]; v=[1]; b=conv(u,v);"
                    " r=b(1);",
                    "u=[1]; v=[1 2;3 4]; b=conv(u,v);"
                    " r=b(1);",
                    "u=[1 2;3 4]; v=[1];"
                    " b=conv(u,v,'same'); r=b(1);",
                    "u=[1]; b=conv(u); r=b(1);",
                    "b=conv(); r=1;",
                    "u=[1]; v=[2]; b=conv(u,v,'full',9);"
                    " r=b(1);",
                    "u=[1]; v=[2]; b=conv(u,v,5); r=b(1);",
                    "u=[1]; v=[2]; b=conv(u,v,'bogus');"
                    " r=b(1);"):
            with self.assertRaises(EvalError, msg=src):
                run_aot(src, "r")
            with self.assertRaises(EvalError, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing; before
        # this step the source fell back, so the
        # interpreter time is the pre-change time.
        src = ("u=zeros(1,5000); v=zeros(1,41);"
               " for i=1:5000, u(i)=mod(i*37,11)/10-0.5;"
               " end"
               " for i=1:41, v(i)=mod(i*13,7)/10-0.3; end"
               " s=0; for k=1:50, u(1)=0.01+k/10000;"
               " b=conv(u,v,'same');"
               " s=s+b(5000)+b(2500); end r=s;")
        interp_value = float(run_source(src)
                             .env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-conv227-") as td:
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
        print(f"conv hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
