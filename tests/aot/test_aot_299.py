#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for meshgrid in the AOT subset (step 299).

diff/gradient/cumsum/linspace already compile;
meshgrid was the common grid-construction fallback
left: `x=linspace(0,1,5); y=linspace(0,2,3);
[X,Y]=meshgrid(x,y);` and its kin all fell back to
the interpreter. Now [X,Y]=meshgrid(x,y), the
square [X,Y]=meshgrid(x), the single-output
X=meshgrid(x[,y]) (and [X] / [~,Y] kin, '~'
discarding an output) compile, each operand an
array variable or a scalar variable / numeric
literal as kron's data arguments have it, and
meshgrid(x[,y]) in a scalar context compiles only
when the grid is 1-by-1.

Semantics are the interpreter's, probed before
implementation and replicated exactly: both grids
are length(y)-by-length(x), every row of X equal
to x and every column of Y equal to y, row and
column inputs alike, a scalar operand length 1,
an empty operand of any empty shape (0-by-0,
0-by-n, n-by-0) length 0 so the grids are 0-by-n,
n-by-0 or 0-by-0, and every element a bit copy,
signed zero, Inf and NaN (sign included) alike.
A target that is also an operand, or named twice,
keeps the interpreter's result, the later output
standing. A non-vector operand falls back at run
time so the interpreter's error stands, as do the
three-input / three-output forms (3-D grids,
outside the 2-D subset), a matrix-literal,
nested, string or expression operand, a wrong
argument count, and complex or logical input.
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
from mr import run_source

CC = shutil.which("cc") or shutil.which("gcc") \
    or shutil.which("clang")


def bits(x):
    return struct.pack(">d", float(x)).hex()


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotMeshgrid299(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        # Bitwise; a NaN result checks as NaN unless
        # expected pins it, in which case both paths
        # must carry exactly those bits (the NaN
        # cases below feed meshgrid a NaN of known
        # sign, 0*(1/0), so its own copying is what
        # is pinned).
        if math.isnan(interp):
            self.assertTrue(math.isnan(value), src)
            if expected is not None \
                    and math.isnan(expected):
                self.assertEqual(bits(value),
                                 bits(expected), src)
                self.assertEqual(bits(interp),
                                 bits(expected), src)
            return
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected),
                             src)

    def test_assignment_forms(self):
        self.check("x=[1 2 3]; y=[10 20];"
                   " [X,Y]=meshgrid(x,y);"
                   " r=X(2,3)*100+Y(2,3);", 320.0)
        # Column inputs read in linear order, same
        # grids as the row spelling.
        self.check("x=[1;2;3]; y=[10;20];"
                   " [X,Y]=meshgrid(x,y);"
                   " r=X(2,3)*100+Y(2,3)"
                   "+size(X,1)*10+size(X,2);", 343.0)
        self.check("x=[1;2]; y=[10 20 30];"
                   " [X,Y]=meshgrid(x,y);"
                   " r=X(3,2)*100+Y(3,2)"
                   "+size(Y,1)*10+size(Y,2);", 262.0)
        # The square form: y is x.
        self.check("x=[1 2 3]; [X,Y]=meshgrid(x);"
                   " r=X(3,2)*10+Y(3,2);", 23.0)
        self.check("x=[1;2;3]; [X,Y]=meshgrid(x);"
                   " r=X(3,2)*10+Y(3,2);", 23.0)
        # Single output, both spellings.
        self.check("x=[1 2 3]; y=[10 20];"
                   " X=meshgrid(x,y);"
                   " r=X(1,2)+size(X,1);", 4.0)
        self.check("x=[1 2]; [X]=meshgrid(x);"
                   " r=X(2,1)+size(X,2);", 3.0)
        self.check("x=[1 2]; y=[10 20];"
                   " [X]=meshgrid(x,y); r=X(2,2);", 2.0)
        # '~' discards an output; both discarded
        # still validates the operands (the matrix
        # case is in test_errors_stand).
        self.check("x=[1 2]; y=[10 20];"
                   " [~,Y]=meshgrid(x,y); r=Y(2,1);",
                   20.0)
        self.check("x=[1 2]; y=[10 20];"
                   " [X,~]=meshgrid(x,y); r=X(2,2);",
                   2.0)
        self.check("x=[1 2]; y=[10 20];"
                   " [~,~]=meshgrid(x,y); r=1;", 1.0)
        # Scalar operands: literal, variable, pi,
        # and the square scalar.
        self.check("[X,Y]=meshgrid(5,7);"
                   " r=X(1,1)*10+Y(1,1);", 57.0)
        self.check("[X,Y]=meshgrid(-5,-7);"
                   " r=X(1,1)*10+Y(1,1);", -57.0)
        self.check("s=5; t=7; [X,Y]=meshgrid(s,t);"
                   " r=X(1,1)*10+Y(1,1);", 57.0)
        self.check("s=5; [X,Y]=meshgrid(s);"
                   " r=X(1,1)+Y(1,1);", 10.0)
        self.check("y=[3 4]; [X,Y]=meshgrid(pi,y);"
                   " r=X(1,1);", math.pi)
        self.check("x=[1 2 3]; [X,Y]=meshgrid(x,9);"
                   " r=size(X,1)*10+size(X,2)+Y(1,3);",
                   22.0)
        # The result feeds other compiled forms.
        self.check("a=linspace(0,1,5);"
                   " b=linspace(0,2,3);"
                   " [X,Y]=meshgrid(a,b);"
                   " r=X(3,5)+Y(3,5);", 3.0)
        self.check("x=[1 2]; y=[3 4];"
                   " [X,Y]=meshgrid(x,y); Z=X+Y;"
                   " r=Z(2,2);", 6.0)
        self.check("x=[1 2]; y=[3 4];"
                   " [X,Y]=meshgrid(x,y);"
                   " r=sum(sum(X))+sum(sum(Y));", 20.0)
        # disp of both grids.
        src = ("x=[1 2 3]; y=[10 20];"
               " [X,Y]=meshgrid(x,y);"
               " disp(X); disp(Y); r=1;")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            value, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        self.assertEqual(bits(value), bits(1.0))
        self.assertEqual(out.getvalue().splitlines(),
                         "\n".join(run_source(src).output)
                         .splitlines())

    def test_empty_shapes(self):
        # An empty operand of any empty shape is
        # length 0: 0-by-n, n-by-0 and 0-by-0 grids.
        self.check("x=zeros(0,3); y=[1 2];"
                   " [X,Y]=meshgrid(x,y);"
                   " r=size(X,1)*10+size(X,2)"
                   "+size(Y,1)*10+size(Y,2);", 40.0)
        self.check("x=zeros(3,0); y=[1 2];"
                   " [X,Y]=meshgrid(x,y);"
                   " r=size(X,1)*10+size(X,2);", 20.0)
        self.check("x=[1 2]; y=zeros(3,0);"
                   " [X,Y]=meshgrid(x,y);"
                   " r=size(X,1)*10+size(X,2);", 2.0)
        self.check("x=linspace(0,1,0); y=[1 2];"
                   " [X,Y]=meshgrid(x,y);"
                   " r=size(X,1)*10+size(X,2);", 20.0)
        self.check("x=zeros(0,0); y=zeros(0,0);"
                   " [X,Y]=meshgrid(x,y);"
                   " r=size(X,1)*10+size(X,2)+numel(Y);",
                   0.0)
        self.check("x=zeros(0,3); [X,Y]=meshgrid(x);"
                   " r=size(X,1)*10+size(X,2);", 0.0)
        self.check("x=zeros(0,3); y=[1 2];"
                   " [X,Y]=meshgrid(x,y); disp(X); r=1;",
                   1.0)

    def test_nan_inf_signed_zero(self):
        # Every element is a bit copy: a -0 keeps
        # its sign in both grids, Inf propagates,
        # and a NaN of known sign keeps it.
        self.check("x=[-0 1]; y=[2 3];"
                   " [X,Y]=meshgrid(x,y); r=1/X(2,1);",
                   -math.inf)
        self.check("x=[1 2]; y=[-0 3];"
                   " [X,Y]=meshgrid(x,y); r=1/Y(1,2);",
                   -math.inf)
        self.check("x=[1/0 -1/0]; y=[0 1];"
                   " [X,Y]=meshgrid(x,y);"
                   " r=X(1,1)+X(2,2);", -math.nan)
        self.check("x=[1 2]; y=[1/0 -1/0];"
                   " [X,Y]=meshgrid(x,y); r=Y(2,1);",
                   -math.inf)
        self.check("n=0*(1/0); x=[n 1]; y=[2 3];"
                   " [X,Y]=meshgrid(x,y); r=X(2,1);",
                   -math.nan)
        self.check("n=0*(1/0); x=[1 2]; y=[-n 3];"
                   " [X,Y]=meshgrid(x,y); r=Y(1,2);",
                   math.nan)
        self.check("x=[5e-324 1e308]; y=[1];"
                   " [X,Y]=meshgrid(x,y); r=X(1,1);",
                   5e-324)

    def test_scalar_context(self):
        # Only a 1-by-1 grid compiles, its one
        # element x(1) itself.
        self.check("r=meshgrid(5,7)+1;", 6.0)
        self.check("x=[5]; y=[7]; r=meshgrid(x,y)+1;",
                   6.0)
        self.check("s=5; r=meshgrid(s)+1;", 6.0)
        self.check("x=[-0]; y=[7];"
                   " r=1/meshgrid(x,y);", -math.inf)
        # A wider or empty grid is an array result
        # and stays with the interpreter.
        self.check("x=[1 2]; y=[3 4];"
                   " r=meshgrid(x,y)+0;", 1.0,
                   path="interpreter")
        self.check("x=[1 2]; r=meshgrid(x)+0;", 1.0,
                   path="interpreter")

    def test_in_place_and_reassignment(self):
        # A target that is also an operand reads the
        # old value whole before its buffer is freed.
        self.check("x=[1 2]; y=[10 20];"
                   " [x,Y]=meshgrid(x,y);"
                   " r=x(1,2)*100+Y(2,2);", 220.0)
        self.check("x=[1 2]; y=[10 20];"
                   " [X,y]=meshgrid(x,y);"
                   " r=X(2,2)*100+y(2,1);", 220.0)
        self.check("x=[1 2]; y=[10 20];"
                   " [y,x]=meshgrid(x,y);"
                   " r=y(1,2)*100+x(2,1);", 220.0)
        self.check("x=[1 2]; y=[10 20];"
                   " x=meshgrid(x,y); r=x(2,2);", 2.0)
        # A target named twice keeps the later
        # output, operand or not.
        self.check("x=[1 2]; y=[10 20];"
                   " [X,X]=meshgrid(x,y); r=X(2,1);",
                   20.0)
        self.check("x=[1 2]; y=[10 20];"
                   " [x,x]=meshgrid(x,y); r=x(2,1);",
                   20.0)
        # Reassignment in a hot loop, shapes moving
        # through empty and back.
        self.check("s=0; x=[1 2 3];"
                   " for k=1:50,"
                   " y=zeros(1,mod(k,4));"
                   " [X,Y]=meshgrid(x,y);"
                   " s=s+numel(X)+numel(Y);"
                   " if numel(X)>0, s=s+X(1,3); end"
                   " end r=s;")
        self.check("s=0; x=[1 2 3];"
                   " for k=1:50, y=[k k+1];"
                   " [X,Y]=meshgrid(x,y);"
                   " s=s+X(2,3)+Y(2,1); end r=s;",
                   1475.0)
        # A scalar target retyped as the grid stays
        # with the interpreter, as zeros has it.
        self.check("x=5; x=meshgrid(7,9); r=x(1,1);",
                   7.0, path="interpreter")

    def test_seeded_batch_bitwise(self):
        # 3000 seeded cases in one compiled program:
        # operand lengths cycle 0..7 and 0..6 (empty
        # included), the form cycles five spellings
        # ([X,Y]=meshgrid(a,b), the square form,
        # [~,Y] plus the single output, column
        # inputs, and the scalar context), and the
        # elements are v*2^e with v in -3..3 and e
        # in -2..2, with Inf/-Inf, both NaN signs,
        # -0, +/-1e308 and 5e-324 injected. The
        # shape and every element of both grids are
        # folded into two modular hashes by an exact
        # code: sign, exponent and the 53-bit
        # significand extracted by exact
        # power-of-two scaling, so a one-position or
        # one-bit difference anywhere in the 3000
        # case pairs changes the hash. Equal hashes,
        # equal element count and equal disp output
        # against the interpreter. (The NaN code is
        # sign-blind; meshgrid's NaN signs are
        # pinned bitwise above.)
        def fold(var):
            return (
                f" h1=mod(h1*1000003+size({var},1)*100"
                f"+size({var},2),2147483647);"
                f" h2=mod(h2*999983+size({var},1)*100"
                f"+size({var},2),1000000007);"
                f" for k=1:numel({var})"
                f" x={var}(k);"
                " if x~=x, code=4000001; sg=0; ex=0;"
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
            " if t==0, %s=1/0; elseif t==1, %s=-1/0;"
            " elseif t==2, %s=0*(1/0);"
            " elseif t==3, %s=-(0*(1/0));"
            " elseif t==4, %s=-0;"
            " elseif t==5, %s=1e308;"
            " elseif t==6, %s=-1e308;"
            " elseif t==7, %s=5e-324; end")
        gen = (" %s=zeros(1,%s);"
               " for i=1:%s" + (value % (("val",) * 9))
               + " %s(i)=val; end")
        src = (
            "s=987654321; h1=0; h2=0; el=0;"
            " code=0; sg=0; ex=0; mant=0; x=0; mm=0;"
            " val=0; v=0; t=0; e=0; nx=0; ny=0;"
            " sx=0; sy=0;"
            " a=zeros(1,1); b=zeros(1,1);"
            " ac=zeros(1,1); bc=zeros(1,1);"
            " X=zeros(1,1); Y=zeros(1,1);"
            " for c=1:3000"
            " nx=mod(c,8); ny=mod(c*3+1,7);"
            + (gen % ("a", "nx", "nx", "a"))
            + (gen % ("b", "ny", "ny", "b"))
            + (value % (("sx",) * 9))
            + (value % (("sy",) * 9))
            + " d=mod(c,5);"
              " if d==0, [X,Y]=meshgrid(a,b);"
              " elseif d==1, [X,Y]=meshgrid(a);"
              " elseif d==2, [~,Y]=meshgrid(a,b);"
              " X=meshgrid(a,b);"
              " elseif d==3, ac=a'; bc=b';"
              " [X,Y]=meshgrid(ac,bc);"
              " else mm=meshgrid(sx,sy)+0;"
              " X=zeros(1,1); X(1)=mm;"
              " Y=zeros(1,1); Y(1)=sy; end"
              " el=el+numel(X)+numel(Y);"
            + fold("X") + fold("Y")
            + " end"
              " disp(h1); disp(h2); disp(el); r=h1;")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            value_out, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        interp = run_source(src)
        self.assertEqual(bits(value_out),
                         bits(interp.env["r"].ravel()[0]))
        self.assertEqual(out.getvalue().splitlines(),
                         interp.output)
        elements = int(float(interp.output[2]))
        print(f"meshgrid seeded batch: 3000 cases, "
              f"{elements} grid elements folded, "
              f"hashes equal")
        self.assertGreater(elements, 30000)

    def test_shadowing_keeps_interpreter_meaning(self):
        # A user function named meshgrid is the
        # local function, in both paths; an array
        # named meshgrid is indexing.
        self.check("r=meshgrid(3);\n"
                   "function y=meshgrid(v)\n"
                   " y=v+10;\nend\n", 13.0)
        self.check("meshgrid=[7 8]; r=meshgrid(2);",
                   8.0)
        # Inside a user function, on local arrays.
        self.check("r=f(3);\nfunction y=f(v)\n"
                   " a=[v v+1]; b=[10 20];"
                   " [X,Y]=meshgrid(a,b);"
                   " y=X(2,2)+Y(2,2);\nend\n", 24.0)

    def test_fallbacks_stay_with_interpreter(self):
        # A matrix-literal, nested or expression
        # operand is not a data operand here.
        self.check("[X,Y]=meshgrid([1 2],[3 4]);"
                   " r=X(1,2);", 2.0,
                   path="interpreter")
        self.check("y=[3 4];"
                   " [X,Y]=meshgrid(linspace(0,1,3),y);"
                   " r=X(2,3);", 1.0,
                   path="interpreter")
        self.check("x=[1 2]; y=[3 4];"
                   " [X,Y]=meshgrid(x+1,y); r=X(1,2);",
                   3.0, path="interpreter")
        # The three-input form is a 3-D grid,
        # outside the 2-D subset, however many
        # outputs are taken.
        self.check("x=[1 2]; y=[3 4]; z=[5 6];"
                   " [X,Y,Z]=meshgrid(x,y,z);"
                   " r=X(1,1,2)+Z(1,1,2);", 7.0,
                   path="interpreter")
        self.check("x=[1 2]; y=[3 4]; z=[5];"
                   " [X,Y]=meshgrid(x,y,z);"
                   " r=size(X,3);", 1.0,
                   path="interpreter")
        # A nested meshgrid is not a data operand,
        # and a bare wider grid echoes.
        self.check("r=sum(meshgrid(5,7));", 5.0,
                   path="interpreter")
        self.check("x=[1 2]; y=[3 4];"
                   " disp(meshgrid(x,y)); r=1;", 1.0,
                   path="interpreter")
        self.check("x=[1 2]; meshgrid(x,x); r=1;",
                   1.0, path="interpreter")
        # Logical input: the interpreter takes true
        # as 1; the real subset does not. (Complex
        # input is its error, in test_errors_stand.)
        self.check("x=[1 2]; [X,Y]=meshgrid(x,true);"
                   " r=Y(1,1)+size(Y,1);", 2.0,
                   path="interpreter")
        # A non-finite literal operand is the
        # interpreter's Inf, not a C name.
        self.check("[X,Y]=meshgrid(1e999,7);"
                   " r=X(1,1);", math.inf,
                   path="interpreter")
        self.check("[X,Y]=meshgrid(inf,7);"
                   " r=X(1,1);", math.inf,
                   path="interpreter")

    def test_errors_stand(self):
        # A wrong argument count, a matrix operand
        # (discarded output included), a string
        # operand and an undefined operand are
        # interpreter errors; the compiled path must
        # fall back and reproduce them, never answer
        # silently.
        for src in ("[X,Y]=meshgrid(); r=1;",
                    "x=[1]; y=[2]; z=[3]; w=[4];"
                    " [X,Y]=meshgrid(x,y,z,w); r=1;",
                    "x=[1 2]; y=[3 4];"
                    " [X,Y,Z]=meshgrid(x,y); r=1;",
                    "x=[1 2;3 4]; y=[5 6];"
                    " [X,Y]=meshgrid(x,y); r=1;",
                    "x=[1 2]; y=[3 4;5 6];"
                    " [X,Y]=meshgrid(x,y); r=1;",
                    "x=[1 2;3 4]; y=[5 6];"
                    " [~,Y]=meshgrid(x,y); r=1;",
                    "x=[1 2]; y=[3 4];"
                    " X=meshgrid(x,y);"
                    " X=meshgrid(X,y); r=1;",
                    "y=[3 4]; [X,Y]=meshgrid('ab',y);"
                    " r=1;",
                    "x=[1+2i 3]; y=[1 2];"
                    " [X,Y]=meshgrid(x,y); r=1;",
                    "y=[3 4]; [X,Y]=meshgrid(q,y); r=1;",
                    "if 0, x=[1 2]; end y=[3 4];"
                    " [X,Y]=meshgrid(x,y); r=1;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing,
        # interpreter vs binary, same source; exact
        # agreement first. Before step 299 this
        # source fell back, so the interpreter time
        # is the pre-change time.
        src = ("x=linspace(0,1,100);"
               " y=linspace(0,2,100); s=0;"
               " for k=1:2000,"
               " [X,Y]=meshgrid(x,y);"
               " s=s+X(37,73)+Y(37,73);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-meshgrid299-") as td:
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
        print(f"meshgrid hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
