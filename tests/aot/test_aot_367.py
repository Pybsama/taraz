#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for nnz in the AOT subset (step 367).

nnz was not in aot.py before this step
(prod/mean/median/std/var, flip/fliplr/rot90,
tril/triu and circshift already compiled; dot,
cross, find, squeeze and permute are still
out). Now nnz(a) and the scalar-source form
nnz(x) compile.

Semantics are the interpreter's lambda,
probed before implementation: np.count_nonzero
over the whole array, so the count is one
exact integer for every shape, empty shapes
giving 0, and an element counts exactly when
it is != 0 -- NaN, +/-Inf and the subnormals
count, -0 does not. The scalar form is that
same test on the one value, so nnz(nnz(a)) and
nnz of a scalar expression compile. A
matrix-literal, string, logical, complex,
sparse or array-expression source, and a wrong
argument count (the interpreter ignores extra
arguments -- that quirk stays its own), stay
with the interpreter, as an array or user
function named nnz keeps its meaning. There is
no dim/vecdim/'all' or nan flag in MATLAB's
nnz, so none is compiled.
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
class TestAotNnz367(unittest.TestCase):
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

    def test_array_forms(self):
        # Every shape counts whole: row, column,
        # matrix, empty in each spelling.
        self.check("a=[0 1 0 2]; r=nnz(a);", 2.0)
        self.check("a=[0;1;0;2]; r=nnz(a);", 2.0)
        self.check("a=[0 1;2 0;0 3]; r=nnz(a);", 3.0)
        self.check("a=zeros(0,0); r=nnz(a);", 0.0)
        self.check("a=zeros(0,3); r=nnz(a);", 0.0)
        self.check("a=zeros(3,0); r=nnz(a);", 0.0)
        self.check("a=ones(4,5); r=nnz(a);", 20.0)
        self.check("a=eye(4); r=nnz(a);", 4.0)
        # The != 0 test itself: NaN, +/-Inf and
        # both subnormal signs count, -0 does not.
        self.check("a=[0 -0 1 0/0 1/0 -1/0"
                   " 5e-324 -5e-324]; r=nnz(a);", 6.0)
        self.check("a=[-0 -0;0 0]; r=nnz(a);", 0.0)
        self.check("a=[0/0 0/0]; r=nnz(a);", 2.0)
        # Assignment to a fresh scalar, repeated
        # use, a condition, a comparison, and a
        # bounds output as the source (any shape).
        self.check("a=[0 1 0]; b=nnz(a); r=b;", 1.0)
        self.check("a=[0 1]; r=nnz(a)+nnz(a)*10;",
                   11.0)
        self.check("a=[0 1];"
                   " if nnz(a)>0, r=7; else r=8; end",
                   7.0)
        self.check("a=[0 0]; r=nnz(a)==0;", 1.0)
        self.check("a=[3 1 4;0 5 2];"
                   " [lo,hi]=bounds(a);"
                   " r=nnz(lo)+nnz(hi)*10;", 32.0)
        self.check("a=[0 1]; t=zeros(1,3);"
                   " for k=1:3, t(k)=nnz(a); end"
                   " r=t(3);", 1.0)
        self.check("a=zeros(50,50); a(1)=1;"
                   " a(2500)=0/0; r=nnz(a);", 2.0)

    def test_scalar_forms(self):
        # The one value under the same != 0 test.
        self.check("x=5; r=nnz(x);", 1.0)
        self.check("x=0; r=nnz(x);", 0.0)
        self.check("x=-0; r=nnz(x);", 0.0)
        self.check("x=0/0; r=nnz(x);", 1.0)
        self.check("x=1/0; r=nnz(x);", 1.0)
        self.check("x=-1/0; r=nnz(x);", 1.0)
        self.check("x=5e-324; r=nnz(x);", 1.0)
        self.check("r=nnz(5);", 1.0)
        self.check("r=nnz(0);", 0.0)
        self.check("r=nnz(1+2);", 1.0)
        self.check("r=nnz(1-1);", 0.0)
        self.check("x=5; r=nnz(x+1);", 1.0)
        self.check("a=[0 1]; r=nnz(a(1));", 0.0)
        self.check("a=[0 1]; r=nnz(a(2));", 1.0)
        # Nested: the inner count is the outer
        # one's one value, 0 staying 0.
        self.check("a=[0 1]; r=nnz(nnz(a));", 1.0)
        self.check("a=[0 0]; r=nnz(nnz(a));", 0.0)
        # Inside a user function body.
        self.check("function y=f(x), y=nnz(x); end"
                   " r=f(0)+f(3)*10;", 10.0)
        # An array or a user function named nnz
        # keeps the interpreter's meaning.
        self.check("nnz=[10 20 30]; r=nnz(2);", 20.0)
        self.check("function y=nnz(x), y=x+100; end"
                   " r=nnz(5);", 105.0)

    def test_seeded_batch_bitwise(self):
        # 4000 seeded cases in one compiled
        # program: the form cycles eight spellings
        # (plain, nested, through a copy, compared,
        # the scalar test on the first element and
        # its kin, squared, in a condition, beside
        # literal scalar counts), source shapes
        # cycle through 0..4 rows and 0..4 columns,
        # and the values are v*2^e with v in -3..3
        # and e in -2..2, with -0, NaN, +/-Inf,
        # +/-1e308 and 5e-324 injected. Each case's
        # count, shape and element total fold into
        # two modular hashes, so a one-count or
        # one-shape difference anywhere changes
        # the hash.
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
            " v=0; t=0; e=0; d=0; n=0; x=0;"
            " a=zeros(1,1); b=zeros(1,1);"
            " for cc=1:4000"
            " d=mod(cc,8);"
            " a=zeros(mod(cc,5),mod(cc*3,5));"
            " for i=1:numel(a)"
            + (value % (("a(i)",) * 8)) +
            " end"
            " if d==0,"
            " n=nnz(a);"
            " elseif d==1,"
            " n=nnz(a)+nnz(nnz(a))*100;"
            " elseif d==2,"
            " b=a; n=nnz(b);"
            " elseif d==3,"
            " n=(nnz(a)==0)+(nnz(a)>2)*10"
            "+nnz(a)*100;"
            " elseif d==4,"
            " if numel(a)>0, x=a(1);"
            " else x=0/0; end"
            " n=nnz(x)+nnz(-x)*10+nnz(x-x)*100"
            "+nnz(a)*1000;"
            " elseif d==5,"
            " n=nnz(a)^2;"
            " elseif d==6,"
            " if nnz(a)>1, n=nnz(a)+10;"
            " else n=nnz(a); end"
            " else"
            " n=nnz(a)+nnz(5)*10+nnz(0)*100"
            "+nnz(0/0)*1000;"
            " end"
            " el=el+numel(a);"
            " h1=mod(h1*1000003+n*100"
            "+size(a,1)*10+size(a,2),2147483647);"
            " h2=mod(h2*999983+n*100"
            "+size(a,1)*10+size(a,2),1000000007);"
            " end"
            " r=h1+h2/1e9+el/1e15;"
            " disp(h1); disp(h2); disp(el);")
        value_aot, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        env = run_source(src).env
        interp = float(env["r"].ravel()[0])
        self.assertEqual(bits(value_aot), bits(interp))
        print(f"nnz seeded batch: 4000 cases, "
              f"{int(env['el'].ravel()[0])} source "
              f"elements counted")

    def test_fallbacks_stay_with_interpreter(self):
        # A matrix-literal, array-expression,
        # logical, complex, string and sparse
        # source, and the extra-argument quirk.
        self.check("r=nnz([0 1 2]);",
                   2.0, path="interpreter")
        self.check("a=[0 1;2 0]; r=nnz(a+1);",
                   4.0, path="interpreter")
        self.check("a=[0 1]; r=nnz(-a);",
                   1.0, path="interpreter")
        self.check("a=[0 1]; r=nnz(a');",
                   1.0, path="interpreter")
        self.check("a=[0 1 2]; r=nnz(a(2:3));",
                   2.0, path="interpreter")
        self.check("a=[1 2]; b=a>1; r=nnz(b);",
                   1.0, path="interpreter")
        self.check("a=[1+2i 0 3i]; r=nnz(a);",
                   2.0, path="interpreter")
        # No hard-coded count here: the char
        # count is the interpreter's to state,
        # this guard only pins the fallback and
        # the agreement.
        self.check("a='abc'; r=nnz(a);",
                   path="interpreter")
        self.check("a=sparse([0 1;2 0]); r=nnz(a);",
                   2.0, path="interpreter")
        self.check("a=[0 1]; r=nnz(a,1);",
                   1.0, path="interpreter")
        self.check("a=[0 1 2]; r=nnz(a,'x');",
                   2.0, path="interpreter")
        # In place and onto an array target: the
        # scalar result over an array name is the
        # interpreter's, as trace's is.
        self.check("a=[0 1 0]; a=nnz(a); r=a;",
                   1.0, path="interpreter")
        self.check("a=[0 1 0]; b=[9 9 9];"
                   " b=nnz(a);"
                   " r=b(1)+size(b,1)*10"
                   "+size(b,2)*100;",
                   111.0, path="interpreter")

    def test_errors_stand(self):
        for src in ("a=[0 1]; [r,s]=nnz(a);",
                    "r=nnz();"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing,
        # interpreter vs binary, same source; the
        # results agree bit for bit first. Before
        # step 367 this source fell back, so the
        # interpreter time is the pre-change time.
        # The interpreter's count is already
        # numpy's C count_nonzero, so the gain is
        # the loop and call overhead, not the scan.
        src = ("b=[1 0;0 1]; a=repmat(b,100,100);"
               " a(3)=0/0;"
               " t=0; for k=1:1000,"
               " t=t+nnz(a);"
               " end r=t;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-nnz367-") as td:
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
        print(f"nnz hot loop: "
              f"interpreter {interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
