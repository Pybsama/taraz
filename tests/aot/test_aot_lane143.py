#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for any/all logical reduction in the AOT subset
(Plan-2 step 143, lane 3).

Before this step `a=[0 0 1]; r=any(a);` fell back ("call any"):
the elementwise abs/sign/floor/ceil/round array forms already
compiled (step 135), but no logical reduction did. Now the
vector form, the array assignments b = any(a,1) / any(a,2)
(all likewise), any(a,dim) in a scalar context when the
result is 1-by-1, and scalar any(x)/all(x) compile, mirroring
the sum/mean/prod/min/max reduction paths.

Semantics are the interpreter's, probed before implementation:
nonzero is true, NaN and +/-Inf included, -0 false; an empty
any is 0 and an empty all is 1, for an empty array of any
shape in the no-dimension form, and empty dimensions in the
assignment form keep their 1-by-c / r-by-1 identity shapes.
A matrix any(a) is a row vector and falls back at run time;
any(a,'all') stays with the interpreter (documented
form, implemented step 222); a non-literal or out-of-range
dimension, complex input, and type-observing uses of the
logical result (islogical) fall back whole-program. The
result is stored as double 0/1, which disp renders exactly
as the interpreter renders the logical.
"""
import shutil
import unittest

from aot import run_aot
from mr import EvalError, run_source

CC = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotAnyAll143(unittest.TestCase):
    def check(self, src, expected, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        # Exact equality: any/all select 0 or 1, they never
        # round, so agreement is bit-exact.
        self.assertEqual(value, expected, src)
        self.assertEqual(value, interp, src)

    def test_vector_forms(self):
        self.check("a=[0 0 1]; r=any(a);", 1.0)
        self.check("a=[0 0 0]; r=any(a);", 0.0)
        self.check("a=[1 2 3]; r=all(a);", 1.0)
        self.check("a=[1 0 3]; r=all(a);", 0.0)
        self.check("a=[0;0;5]; r=any(a);", 1.0)
        self.check("a=[1;1;0]; r=all(a);", 0.0)
        self.check("a=[5]; r=any(a);", 1.0)
        self.check("a=[0]; r=all(a);", 0.0)
        self.check("a=[-3 -1]; r=all(a);", 1.0)
        self.check("a=[0.5 0]; r=any(a);", 1.0)
        # Nested in a scalar expression, and any of all.
        self.check("a=[0 1]; b=[1 1]; r=any(a)*10+all(b);", 11.0)
        self.check("a=[0 0]; r=any(a)+all(a);", 0.0)
        self.check("a=[2 2]; r=any(a)+all(a);", 2.0)

    def test_nan_inf_signed_zero(self):
        # Nonzero is true, NaN included, as the interpreter.
        self.check("a=[0 0/0]; r=any(a);", 1.0)
        self.check("a=[1 0/0]; r=all(a);", 1.0)
        self.check("a=[0/0]; r=any(a);", 1.0)
        self.check("a=[0/0]; r=all(a);", 1.0)
        self.check("a=[0 0/0]; r=all(a);", 0.0)
        self.check("a=[1/0]; r=all(a);", 1.0)
        self.check("a=[-1/0 0]; r=all(a);", 0.0)
        self.check("a=[0 -1/0]; r=any(a);", 1.0)
        self.check("a=[0 -0]; r=any(a);", 0.0)
        self.check("a=[-0 -0]; r=all(a);", 0.0)

    def test_empty_forms(self):
        # No-dimension: scalar identity, any empty shape.
        self.check("a=zeros(1,0); r=any(a);", 0.0)
        self.check("a=zeros(1,0); r=all(a);", 1.0)
        self.check("a=zeros(0,1); r=any(a);", 0.0)
        # Step 222: documented empty-shape reduction --
        # any(zeros(0,3)) is 1-by-3 false, all(zeros(3,0))
        # is 1-by-0; both fall back to the interpreter.
        self.check("a=zeros(0,3); b=any(a);"
                   " r=size(b,1)*10+size(b,2);", 13.0,
                   path="interpreter")
        self.check("a=zeros(3,0); b=all(a);"
                   " r=size(b,1)*10+size(b,2);", 10.0,
                   path="interpreter")
        self.check("a=zeros(0,0); r=any(a);", 0.0)
        self.check("a=zeros(0,0); r=all(a);", 1.0)
        # Assignment form: 1-by-c / r-by-1 identity shapes.
        self.check("a=zeros(0,3); b=any(a,1);"
                   " r=size(b,1)*10+size(b,2);", 13.0)
        self.check("a=zeros(0,3); b=all(a,1);"
                   " r=b(1)*100+b(2)*10+b(3);", 111.0)
        self.check("a=zeros(3,0); b=any(a,2);"
                   " r=size(b,1)*10+size(b,2);", 31.0)
        self.check("a=zeros(3,0); b=all(a,2);"
                   " r=b(1)*100+b(2)*10+b(3);", 111.0)
        self.check("a=zeros(1,0); b=any(a,1);"
                   " r=size(b,1)*10+size(b,2);", 10.0)
        self.check("a=zeros(0,1); b=all(a,2);"
                   " r=size(b,1)*10+size(b,2);", 1.0)
        self.check("a=zeros(1,0); b=all(a,2); r=b(1);", 1.0)
        self.check("a=zeros(0,1); b=any(a,1); r=b(1);", 0.0)

    def test_dim_assignment_forms(self):
        self.check("a=[1 0;0 0]; b=any(a,1); r=b(1)*10+b(2);",
                   10.0)
        self.check("a=[1 0;0 0]; b=any(a,2); r=b(1)*10+b(2);",
                   10.0)
        self.check("a=[1 0;1 1]; b=all(a,1); r=b(1)*10+b(2);",
                   10.0)
        self.check("a=[1 0;1 1]; b=all(a,2); r=b(1)*10+b(2);",
                   1.0)
        self.check("a=[0 0/0;0 0]; b=any(a,1); r=b(1)*10+b(2);",
                   1.0)
        # In place: the source is read before it is replaced.
        self.check("a=[1 0;0 0]; a=any(a,1); r=a(1)*10+a(2);",
                   10.0)
        self.check("a=[1 1;1 0]; a=all(a,2); r=a(1)*10+a(2);",
                   10.0)
        # Reducing along the singleton dimension is the
        # elementwise nonzero test, shape preserved.
        self.check("a=[3 0 2]; b=any(a,1);"
                   " r=b(1)*100+b(2)*10+b(3);", 101.0)
        self.check("a=[3;0;2]; b=all(a,2);"
                   " r=b(1)*100+b(2)*10+b(3);", 101.0)
        self.check("a=[3 0 2]; b=all(a,2); r=b(1);", 0.0)
        self.check("a=[3;0;2]; b=any(a,1); r=b(1);", 1.0)

    def test_scalar_dim_and_scalar_forms(self):
        # any(a,dim) nested, 1-by-1 result only.
        self.check("a=[0 0]; r=any(a,2)+5;", 5.0)
        self.check("a=[1;1]; r=all(a,1)+5;", 6.0)
        self.check("a=[1;0]; r=all(a,1)+5;", 5.0)
        self.check("a=[0]; r=any(a,1)+any(a,2);", 0.0)
        # Scalar any(x)/all(x).
        self.check("s=0; r=any(s);", 0.0)
        self.check("s=-2; r=all(s);", 1.0)
        self.check("s=0/0; r=all(s);", 1.0)
        self.check("s=-0; r=any(s);", 0.0)
        self.check("r=any(0);", 0.0)
        self.check("r=all(3);", 1.0)

    def test_hot_loop(self):
        self.check(
            "a=ones(1,100); b=zeros(1,100); s=0;"
            " for k=1:50, a(1)=k; s=s+all(a)+any(b); end r=s;",
            50.0)
        self.check(
            "a=zeros(1,100); s=0;"
            " for k=1:50, a(100)=mod(k,2); s=s+any(a); end r=s;",
            25.0)

    def test_shadowing_keeps_interpreter_meaning(self):
        # A user function named any is the local function, in
        # both paths; an array named any is indexing.
        self.check("r=any(3);\nfunction y=any(x)\n y=x+10;\nend\n",
                   13.0)
        self.check("any=[7 8]; r=any(2);", 8.0)

    def test_fallbacks_stay_with_interpreter(self):
        # Matrix any(a)/all(a) is a row vector: runtime fallback.
        self.check("a=[1 0;0 0]; b=any(a); r=b(1)*10+b(2);",
                   10.0, path="interpreter")
        self.check("a=[1 0;1 1]; b=all(a); r=b(1)*10+b(2);",
                   10.0, path="interpreter")
        # Scalar-context dim form with an array result.
        self.check("a=[1 0]; r=any(a,1)+5;", 6.0,
                   path="interpreter")
        self.check("a=[1;0]; r=all(a,2)+5;", 6.0,
                   path="interpreter")
        # Out-of-range dimension is an identity logical copy;
        # a non-literal dimension is the interpreter's.
        self.check("a=[1 0]; b=any(a,3); r=b(1)*10+b(2);",
                   10.0, path="interpreter")
        self.check("a=[1 0]; d=1; b=any(a,d); r=b(1)*10+b(2);",
                   10.0, path="interpreter")
        self.check("a=[1 0]; b=all(a,0+1); r=b(1)*10+b(2);",
                   10.0, path="interpreter")
        # Scalar with a dimension argument.
        self.check("s=5; r=any(s,1);", 1.0, path="interpreter")
        # Complex input never enters the real subset.
        self.check("a=[1+2i 0]; r=any(a);", 1.0,
                   path="interpreter")
        self.check("a=[0 2i]; r=all(a);", 0.0,
                   path="interpreter")
        # Type-observing use of the logical result.
        self.check("a=[1 0]; r=islogical(any(a));", 1.0,
                   path="interpreter")
        self.check("a=[1 0;0 0]; b=any(a,1); r=islogical(b);",
                   1.0, path="interpreter")

    def test_all_flag_falls_back(self):
        # Step 222: the interpreter now implements the
        # documented 'all' form; the compiled path must
        # fall back and reproduce its answer exactly.
        self.check("a=[1 0]; r=any(a,'all');", 1.0,
                   path="interpreter")
        self.check("a=[1 0;0 0]; r=all(a,'all');", 0.0,
                   path="interpreter")
        self.check("a=[1 1]; b=all(a,'all'); r=b(1);", 1.0,
                   path="interpreter")

if __name__ == "__main__":
    unittest.main()
