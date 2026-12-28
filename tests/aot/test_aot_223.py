#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for polyval in the AOT subset
(Plan-2 step 223).

Before this step `p=[1 0 -1]; x=[0 1 2];
b=polyval(p,x);` fell back to the interpreter:
interp1 compiled in step 219, gradient/del2 in
step 215, but polynomial evaluation did not. Now
b = polyval(p, x), b = polyval(p, x, []) and
b = polyval(p, x, [], mu) compile; p, x and mu
are array variables, or scalar variables /
numeric literals as 1-by-1 values.

Semantics are the interpreter's _polyval_builtin
over np.polyval, probed before implementation and
replicated exactly in double operations: p a
nonempty coefficient vector, row or column, x
any shape kept exactly (empty included), mu a
two-element [centre; scale] in either
orientation with xs = (x-mu(1))/mu(2) before
Horner. y starts at +0 and each coefficient in
order applies y = y*xs + pv, so a lone -0
coefficient is +0 and an Inf or NaN x is
NaN whatever p, the seed step being 0*x + p(1). In place computes aside; polyval in a
scalar context compiles only for a 1-by-1 x. The
S-struct form and its delta output, a
non-literal [] third argument, a matrix-literal,
nested or expression data argument and complex
input stay with the interpreter, as do at run
time an empty or matrix p and a mu without
exactly two elements, its errors standing.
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
class TestAotPolyval223(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected), src)

    def test_plain_forms(self):
        self.check("p=[1 0 -1]; x=[0 1 2];"
                   " b=polyval(p,x);"
                   " r=b(1)*100+b(2)*10+b(3);", -97.0)
        # Column coefficients, column x.
        self.check("p=[1;0;-1]; x=[0;1;2];"
                   " b=polyval(p,x);"
                   " r=size(b,1)*10+b(3);", 33.0)
        # Matrix x keeps its shape, read column-major.
        self.check("p=[1 2]; x=[1 2;3 4];"
                   " b=polyval(p,x);"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);",
                   3546.0)
        # Scalar p as variable and as literal; the
        # constant polynomial is p at every x.
        self.check("p=5; x=[0 1 2]; b=polyval(p,x);"
                   " r=b(3);", 5.0)
        self.check("x=[0 1]; b=polyval(-3,x); r=b(2);",
                   -3.0)
        # Scalar x as variable and as literal.
        self.check("p=[2 0 1]; x=3; b=polyval(p,x);"
                   " r=b(1);", 19.0)
        self.check("p=[2 0 1]; b=polyval(p,-2.5);"
                   " r=b(1);", 13.5)
        # The literal [] third argument, no mu.
        self.check("p=[1 0]; x=[10 12];"
                   " b=polyval(p,x,[]); r=b(2);", 12.0)
        # In place: target is x, then p.
        self.check("p=[1 2]; x=[3 4]; x=polyval(p,x);"
                   " r=x(2);", 6.0)
        self.check("p=[1 2]; x=3; p=polyval(p,x);"
                   " r=p(1)*10+size(p,2);", 51.0)

    def test_mu_forms(self):
        self.check("p=[1 0]; x=[10 12]; mu=[10;2];"
                   " b=polyval(p,x,[],mu);"
                   " r=b(1)*10+b(2);", 1.0)
        # Row mu reads centre then scale, as column.
        self.check("p=[1 0]; x=[10 12]; mu=[10 2];"
                   " b=polyval(p,x,[],mu); r=b(2);", 1.0)
        # Quadratic in the centred variable.
        self.check("p=[1 0 0]; x=[3 5]; mu=[3;2];"
                   " b=polyval(p,x,[],mu); r=b(2);", 1.0)
        # In place: target is mu, then x under mu.
        self.check("p=[1 0]; x=[10 12]; mu=[10;2];"
                   " mu=polyval(p,x,[],mu); r=mu(2);", 1.0)
        self.check("p=[1 0]; x=[10 12]; mu=[10;2];"
                   " x=polyval(p,x,[],mu); r=x(2);", 1.0)
        # A zero or signed-zero scale divides as the
        # interpreter divides: Inf / -Inf xs, and
        # the +0 seed makes any Inf xs NaN.
        self.check("p=[1 0]; x=[1]; mu=[0;0];"
                   " b=polyval(p,x,[],mu); r=b(1);")
        self.check("p=[1 0]; x=[1]; mu=[0;-0];"
                   " b=polyval(p,x,[],mu); r=b(1);")
        self.check("p=[1 0]; x=[0]; mu=[0;0];"
                   " b=polyval(p,x,[],mu); r=b(1);")

    def test_scalar_context_and_empty(self):
        self.check("p=[1 2]; r=polyval(p,3)+0;", 5.0)
        self.check("p=[1 0]; mu=[10;2];"
                   " r=polyval(p,12,[],mu)+0;", 1.0)
        self.check("p=[1 2]; x=[3 4];"
                   " r=polyval(p,x)+0;", 5.0,
                   path="interpreter")
        # Empty x: shape kept exactly, p and mu
        # still validated.
        self.check("p=[1 2]; x=zeros(0,0); b=polyval(p,x);"
                   " r=size(b,1)*10+size(b,2);", 0.0)
        self.check("p=[1 2]; x=zeros(0,3);"
                   " b=polyval(p,x);"
                   " r=size(b,1)*10+size(b,2);", 3.0)
        self.check("p=[1 2]; x=zeros(3,0); mu=[1;2];"
                   " b=polyval(p,x,[],mu);"
                   " r=size(b,1)*10+size(b,2);", 30.0)

    def test_nan_inf_and_signed_zero(self):
        # The zeros_like seed: a lone -0 coefficient
        # is +0, a lone 0 at Inf or NaN is NaN.
        self.check("b=polyval(-0,2); r=1/b(1);",
                   math.inf)
        self.check("p=[0]; x=[1/0]; b=polyval(p,x);"
                   " r=b(1);")
        # (The sign of a NaN created by 0/0 itself
        # already differs between compiled code and
        # interpreter, pre-existing as step 219
        # records; the result is NaN either way, and
        # the seeded batch folds NaN by class, not
        # sign.)
        value, path = run_aot(
            "p=[0]; x=[0/0]; b=polyval(p,x); r=b(1);",
            "r")
        self.assertEqual(path, "compiled")
        self.assertTrue(math.isnan(value))
        self.check("p=[1 1/0]; x=[0]; b=polyval(p,x);"
                   " r=b(1);", math.inf)
        self.check("p=[1/0 1]; x=[0]; b=polyval(p,x);"
                   " r=b(1);")
        self.check("p=[1 2]; x=[1/0 -1/0];"
                   " b=polyval(p,x); r=b(1)+b(2);")
        # Any Inf x is NaN, whatever p: the seed
        # step is 0*Inf + p(1).
        self.check("p=[1 2]; x=[-1/0]; b=polyval(p,x);"
                   " r=b(1);")
        # Signed zeros through Horner: -0 + 0 is +0.
        self.check("p=[-1 0]; x=[0]; b=polyval(p,x);"
                   " r=1/b(1);", math.inf)
        self.check("p=[1 -0]; x=[-0]; b=polyval(p,x);"
                   " r=1/b(1);", -math.inf)
        # Extreme scale: the exact double Horner,
        # overflow and subnormal included.
        self.check("p=[1e308 1e308]; x=[1];"
                   " b=polyval(p,x); r=b(1);", math.inf)
        self.check("p=[1 0]; x=[5e-324];"
                   " b=polyval(p,x); r=b(1);", 5e-324)
        self.check("p=[1 -2 1]; x=[100000001];"
                   " b=polyval(p,x); r=b(1);")

    def test_seeded_batch_bitwise(self):
        # 4000 seeded cases in one compiled program,
        # forms cycling plain / [] / mu column / mu
        # row / in-place x / in-place p / scalar p /
        # in-place mu; p a row or column of 1..7
        # coefficients, x a small matrix, Inf/-Inf/
        # NaN/-NaN/-0/subnormal injected into p, x,
        # centre and scale (a zero scale included).
        # Every result element is folded into two
        # modular hashes by exact sign/exponent/
        # significand code (as test_aot_219); equal
        # hashes and disp output against the
        # interpreter.
        src = (
            "s=987654321; h1=0; h2=0;"
            " for c=1:4000"
            " nc=1+mod(c,7);"
            " if mod(c,2)==0, p=zeros(1,nc);"
            " else p=zeros(nc,1); end"
            " for k=1:nc"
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
            " p(k)=val; end"
            " qr=1+mod(c,3); qc=1+mod(c*7,4);"
            " x=zeros(qr,qc);"
            " for k=1:qr*qc"
            " s=mod(s*48271,2147483647);"
            " t=mod(s,97);"
            " qv=-2.5+mod(s,1000)/160;"
            " if t==0, qv=1/0; elseif t==1, qv=-1/0;"
            " elseif t==2, qv=0/0;"
            " elseif t==3, qv=-0;"
            " elseif t==4, qv=5e-324; end"
            " x(k)=qv; end"
            " s=mod(s*48271,2147483647);"
            " cen=mod(s,41)-20;"
            " sc=0.25+mod(s,16)/8;"
            " if mod(c,11)==0, sc=0;"
            " elseif mod(c,11)==1, sc=-sc; end"
            " ps=mod(c,9)-4.5;"
            " d=mod(c,8);"
            " if d==0, b=polyval(p,x);"
            " elseif d==1, b=polyval(p,x,[]);"
            " elseif d==2, mu=[cen;sc];"
            " b=polyval(p,x,[],mu);"
            " elseif d==3, mu=[cen sc];"
            " b=polyval(p,x,[],mu);"
            " elseif d==4, x=polyval(p,x); b=x;"
            " elseif d==5, p=polyval(p,x); b=p;"
            " elseif d==6, b=polyval(ps,x);"
            " else mu=[cen;sc];"
            " mu=polyval(p,x,[],mu); b=mu; end"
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
        self.check("b=polyval([1 2],3); r=b(1);", 5.0,
                   path="interpreter")
        self.check("p=[1 2]; x=[3]; b=polyval(p,x+0);"
                   " r=b(1);", 5.0, path="interpreter")
        self.check("p=[1 2]; x=3; e=[];"
                   " b=polyval(p,x,e); r=b(1);", 5.0,
                   path="interpreter")
        # The S-struct form and its delta output.
        self.check("x=[0 1 2]; y=[1 3 7];"
                   " [p,S]=polyfit(x,y,2);"
                   " b=polyval(p,1,S); r=b(1);", 3.0,
                   path="interpreter")
        self.check("x=[0 1 2]; y=[1 3 7];"
                   " [p,S]=polyfit(x,y,2);"
                   " [b,d]=polyval(p,1,S); r=b(1);", 3.0,
                   path="interpreter")
        self.check("function y=polyval(a,b)\n"
                   " y=a+b;\nend\n"
                   "p=1; x=2; b=polyval(p,x);"
                   " r=b(1);", 3.0, path="interpreter")
        self.check("polyval=[10 20 30]; r=polyval(2);",
                   20.0)
        value, path = run_aot(
            "p=[1+1i 2]; x=3; b=polyval(p,x); r=b(1);",
            "r")
        self.assertEqual(path, "interpreter")

    def test_errors_stand(self):
        for src in ("p=[]; x=1; b=polyval(p,x); r=b(1);",
                    "p=zeros(0,3); x=1; b=polyval(p,x);"
                    " r=b(1);",
                    "p=[1 2;3 4]; x=1; b=polyval(p,x);"
                    " r=b(1);",
                    "p=[1 0]; x=10; mu=[1];"
                    " b=polyval(p,x,[],mu); r=b(1);",
                    "p=[1 0]; x=10; mu=[1;2;3];"
                    " b=polyval(p,x,[],mu); r=b(1);",
                    "p=[1 0]; x=10; m=2;"
                    " b=polyval(p,x,[],m); r=b(1);",
                    "p=[1 0]; x=10; b=polyval(p,x,5);"
                    " r=b(1);",
                    "p=[1 2]; b=polyval(p); r=b(1);",
                    "b=polyval(); r=1;",
                    "p=[1 2]; x=3;"
                    " b=polyval(p,x,[],[0;1],9); r=b(1);"):
            with self.assertRaises(EvalError, msg=src):
                run_aot(src, "r")
            with self.assertRaises(EvalError, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing; before
        # this step the source fell back, so the
        # interpreter time is the pre-change time.
        src = ("p=zeros(1,41); x=zeros(1,2000);"
               " for i=1:41, p(i)=mod(i*37,11)/100-0.05;"
               " end"
               " for i=1:2000, x(i)=-1+i/1000; end"
               " s=0; for k=1:30, p(1)=0.01+k/10000;"
               " b=polyval(p,x);"
               " s=s+b(2000)+b(1000); end r=s;")
        interp_value = float(run_source(src)
                             .env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-polyval223-") as td:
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
        print(f"polyval hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
