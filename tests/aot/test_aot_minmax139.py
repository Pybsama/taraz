#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for min/max reduction in the AOT subset (Plan-2 step 139).

Before this step `a=[3 1 2]; x=min(a);` fell back ("call min"):
scalar min(a,b) compiled, the reduction did not. Now the vector
form, min(a,'all') / min(a,[],'all'), and the array assignments
b = min(a,[],1) / min(a,[],2) compile (max likewise), mirroring
the sum/mean/prod reduction paths (step 127 prod is the model).

Semantics are the interpreter's, probed before implementation:
the default omits NaN, as MATLAB's min/max do -- min([1 NaN])
is 1, not NaN; 'includenan' is the form that returns NaN. An
all-NaN slice is NaN, +/-Inf are ordinary values, and a
signed-zero tie keeps the first element folded (storage order
for 'all', probed: min([1 0; -0 2],'all') is the -0). A matrix
min(a) is a row vector and an empty min is [], so both fall
back at run time; the explicit 'omitnan'/'includenan' flags,
elementwise min(a,b) on arrays, min(a,dim) without the []
placeholder, a non-literal or out-of-range dimension, an empty
dimension in the assignment form, and the two-output
[m,i] = min(a) index form stay with the interpreter.
"""
import math
import shutil
import unittest

from aot import run_aot
from mr import run_source

CC = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotMinMax139(unittest.TestCase):
    def check(self, src, expected, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        if math.isnan(expected):
            self.assertTrue(math.isnan(value), src)
            self.assertTrue(math.isnan(interp), src)
        else:
            # Exact equality: min/max select an element, they
            # never round, so agreement is bit-exact (the
            # signed-zero cases go through 1/x to expose sign).
            self.assertEqual(value, expected, src)
            self.assertEqual(value, interp, src)

    def test_vector_forms(self):
        self.check("a=[3 1 2]; r=min(a);", 1.0)
        self.check("a=[3 1 2]; r=max(a);", 3.0)
        self.check("a=[3;1;2]; r=min(a);", 1.0)
        self.check("a=[3;1;2]; r=max(a);", 3.0)
        self.check("a=[5]; r=min(a);", 5.0)
        self.check("a=[5]; r=max(a);", 5.0)
        self.check("a=[-3 -1 -2]; r=min(a);", -3.0)
        self.check("a=[-3 -1 -2]; r=max(a);", -1.0)
        self.check("a=[0 0 0]; r=min(a);", 0.0)
        self.check("a=[2 2 2]; r=max(a);", 2.0)
        self.check("a=[1e308 -1e308 5]; r=min(a);", -1e308)
        self.check("a=[1e308 -1e308 5]; r=max(a);", 1e308)
        self.check("a=[0.1 0.2 0.05]; r=min(a);", 0.05)
        # Nested in a scalar expression, and min of max.
        self.check("a=[3 1 2]; r=min(a)*10+max(a);", 13.0)
        self.check("a=[3 1 2]; b=[9 4]; r=min(a)+max(b);", 10.0)

    def test_all_forms(self):
        self.check("a=[3 1;2 4]; r=min(a,'all');", 1.0)
        self.check("a=[3 1;2 4]; r=max(a,'all');", 4.0)
        self.check("a=[3 1;2 4]; r=min(a,[],'all');", 1.0)
        self.check("a=[3 1;2 4]; r=max(a,[],'all');", 4.0)
        self.check("a=[3 1 2]; r=min(a,'all');", 1.0)

    def test_dim_assignment_forms(self):
        self.check("a=[3 1;2 4]; b=min(a,[],1); r=b(1)*10+b(2);",
                   21.0)
        self.check("a=[3 1;2 4]; b=max(a,[],1); r=b(1)*10+b(2);",
                   34.0)
        self.check("a=[3 1;2 4]; b=min(a,[],2); r=b(1)*10+b(2);",
                   12.0)
        self.check("a=[3 1;2 4]; b=max(a,[],2); r=b(1)*10+b(2);",
                   34.0)
        # In place: the source is read before it is replaced.
        self.check("a=[3 1;2 4]; a=min(a,[],1); r=a(1)*10+a(2);",
                   21.0)
        self.check("a=[3 1;2 4]; a=max(a,[],2); r=a(1)*10+a(2);",
                   34.0)
        # Reducing along the singleton dimension is identity.
        self.check("a=[3 1 2]; b=min(a,[],1);"
                   " r=b(1)*100+b(2)*10+b(3);", 312.0)
        self.check("a=[3;1;2]; b=max(a,[],2);"
                   " r=b(1)*100+b(2)*10+b(3);", 312.0)
        self.check("a=[3 1 2]; b=min(a,[],2); r=b(1);", 1.0)
        self.check("a=[3;1;2]; b=max(a,[],1); r=b(1);", 3.0)

    def test_nan_and_inf(self):
        # Default omits NaN (interpreter and MATLAB alike).
        self.check("a=[1 0/0]; r=min(a);", 1.0)
        self.check("a=[0/0 1]; r=min(a);", 1.0)
        self.check("a=[1 0/0]; r=max(a);", 1.0)
        self.check("a=[0/0 0/0]; r=min(a);", math.nan)
        self.check("a=[0/0]; r=max(a);", math.nan)
        self.check("a=[3 0/0;2 4]; b=min(a,[],1);"
                   " r=b(1)*10+b(2);", 24.0)
        self.check("a=[0/0 5;0/0 6]; b=min(a,[],1); r=b(1);",
                   math.nan)
        self.check("a=[0/0 5;0/0 6]; b=max(a,[],1); r=b(2);",
                   6.0)
        self.check("a=[1 1/0]; r=min(a);", 1.0)
        self.check("a=[1 1/0]; r=max(a);", math.inf)
        self.check("a=[1 -1/0]; r=min(a);", -math.inf)
        self.check("a=[1 -1/0]; r=max(a);", 1.0)
        self.check("a=[-1/0 1/0]; r=min(a,'all');", -math.inf)

    def test_signed_zero_ties(self):
        # First element folded wins the tie, as the scalar
        # taraz_min/taraz_max do; 1/x exposes the sign.
        self.check("a=[0 -0]; r=1/min(a);", math.inf)
        self.check("a=[-0 0]; r=1/min(a);", -math.inf)
        self.check("a=[0 -0]; r=1/max(a);", math.inf)
        self.check("a=[-0 0]; r=1/max(a);", -math.inf)
        # 'all' folds in column-major storage order.
        self.check("a=[1 0;-0 2]; r=1/min(a,'all');", -math.inf)
        self.check("a=[-1 0;-0 -2]; r=1/max(a,'all');", -math.inf)
        # Dim slices fold along the slice.
        self.check("a=[1 0;-0 2]; b=min(a,[],1); r=1/b(1);",
                   -math.inf)
        self.check("a=[1 0;-0 2]; b=min(a,[],2); r=1/b(1);",
                   math.inf)

    def test_hot_loop(self):
        self.check(
            "a=ones(1,100); a(50)=-3; s=0;"
            " for k=1:50, a(1)=k; s=s+min(a)+max(a); end r=s;",
            sum(-3 + k for k in range(1, 51)))

    def test_scalar_min_max_untouched(self):
        self.check("r=min(3,1);", 1.0)
        self.check("r=max(3,1);", 3.0)
        self.check("r=min(0/0,1);", 1.0)

    def test_fallbacks_stay_with_interpreter(self):
        # Matrix min(a) is a row vector: runtime fallback.
        self.check("a=[3 1;2 4]; b=min(a); r=b(1)*10+b(2);",
                   21.0, path="interpreter")
        self.check("a=[3 1;2 4]; b=max(a); r=b(1)*10+b(2);",
                   34.0, path="interpreter")
        # Empty min/max is [], not a scalar.
        self.check("a=zeros(1,0); b=min(a); r=length(b);", 0.0,
                   path="interpreter")
        self.check("a=zeros(0,1); b=max(a); r=length(b);", 0.0,
                   path="interpreter")
        self.check("a=zeros(0,3); b=min(a,'all'); r=size(b,2);",
                   3.0, path="interpreter")
        # Explicit flags fall back, as sum/mean/prod flags do;
        # 'includenan' is the one whose answer differs.
        self.check("a=[1 0/0]; r=min(a,'omitnan');", 1.0,
                   path="interpreter")
        self.check("a=[1 0/0]; r=min(a,'includenan');", math.nan,
                   path="interpreter")
        self.check("a=[3 1;2 4]; b=min(a,[],1,'omitnan');"
                   " r=b(1)*10+b(2);", 21.0, path="interpreter")
        # Elementwise forms are not reductions.
        self.check("a=[3 1 2]; b=min(a,2);"
                   " r=b(1)*100+b(2)*10+b(3);", 212.0,
                   path="interpreter")
        self.check("a=[3 1;2 4]; b=[0 5;5 0]; c=min(a,b);"
                   " r=c(1,1)*1000+c(1,2)*100+c(2,1)*10+c(2,2);",
                   120.0, path="interpreter")
        # min(a,dim) without [] is elementwise against dim.
        self.check("a=[3 1;2 4]; b=min(a,1); r=b(1,1);", 1.0,
                   path="interpreter")
        # Two-output index form stays with the interpreter.
        self.check("a=[3 1 2]; [m,i]=min(a); r=m*10+i;", 12.0,
                   path="interpreter")
        self.check("a=[3 1 2]; [m,i]=max(a); r=m*10+i;", 31.0,
                   path="interpreter")
        # Out-of-range / empty dimension in assignment form.
        self.check("a=[3 1;2 4]; b=min(a,[],3); r=b(1,1);", 3.0,
                   path="interpreter")
        self.check("a=zeros(0,3); b=min(a,[],1); r=size(b,1);",
                   0.0, path="interpreter")
        self.check("a=zeros(3,0); b=max(a,[],2); r=size(b,2);",
                   0.0, path="interpreter")


if __name__ == "__main__":
    unittest.main()
