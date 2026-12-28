#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for prod() in the AOT subset (Plan-2 step 127).

prod is the reduction beside sum/mean (step 123 backlogged it):
a vector prod and prod(a,'all') are scalars, b = prod(a,1) /
prod(a,2) is an array assignment. Before this step every form
fell back to the interpreter ("call prod" / "assigned name also
called: b"), so a hot loop multiplying a vector never compiled.

The interpreter's prod is not a plain product: _scaled_prod
(step 34) splits each factor by frexp into a mantissa in
[0.5, 1) and an integer exponent, multiplies mantissas in long
double in blocks of 512 (renormalised between blocks), adds
exponents as integers, and rounds once with ldexp. So
prod([1e200 1e200 1e-200]) is 1e200, not inf, and
prod([0 1e200 1e200]) is 0, not NaN; a truly overflowing
product is still inf. Non-finite input anywhere in the array
keeps the plain double product for every slice (0 * inf is
NaN). The compiled forms replicate that algorithm exactly, so
agreement with the interpreter is exact, not approximate.

A matrix prod(a) with no dimension is a row vector in MATLAB
(step 110), so it falls back at run time; 'omitnan', a
non-literal or out-of-range dimension, and an empty dimension
in the assignment form stay with the interpreter too, as for
sum/mean.
"""
import math
import shutil
import unittest

from aot import run_aot
from mr import run_source

CC = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotProd127(unittest.TestCase):
    def check(self, src, expected, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        if math.isnan(expected):
            self.assertTrue(math.isnan(value), src)
            self.assertTrue(math.isnan(interp), src)
        else:
            # Exact equality, not closeness: the compiled code
            # replicates the interpreter's scaled product.
            self.assertEqual(value, expected, src)
            self.assertEqual(value, interp, src)

    def check_exact(self, src):
        """Compiled path, bit-exact against the interpreter."""
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, "compiled", src)
        interp = float(run_source(src).env["r"].ravel()[0])
        if math.isnan(interp):
            self.assertTrue(math.isnan(value), src)
        else:
            self.assertEqual(value, interp, src)

    def test_vector_and_all_forms(self):
        self.check("a=[2 3 4]; r=prod(a);", 24.0)
        self.check("a=[2;3;4]; r=prod(a);", 24.0)
        self.check("a=[5]; r=prod(a);", 5.0)
        self.check("a=[-2 3 -4]; r=prod(a);", 24.0)
        self.check("a=[2 3;4 5]; r=prod(a,'all');", 120.0)
        self.check("a=[0.5 0.25 8]; r=prod(a);", 1.0)

    def test_dim_assignment_forms(self):
        self.check("a=[2 3;4 5]; b=prod(a,1); r=b(1)*1000+b(2);",
                   8015.0)
        self.check("a=[2 3;4 5]; b=prod(a,2); r=b(1)*1000+b(2);",
                   6020.0)
        # In place: the source is read before it is replaced.
        self.check("a=[2 3;4 5]; a=prod(a,1); r=a(1)*1000+a(2);",
                   8015.0)
        self.check("a=[1 2 3]; b=prod(a,1); r=b(1)*100+b(2)*10+b(3);",
                   123.0)
        self.check("a=[2;3;4]; b=prod(a,2); r=b(1)*100+b(2)*10+b(3);",
                   234.0)

    def test_edge_values(self):
        # Empty product is the identity 1, not 0 or NaN.
        self.check("a=zeros(1,0); r=prod(a);", 1.0)
        self.check("a=zeros(0,1); r=prod(a);", 1.0)
        # Scaled product: intermediate overflow/underflow in a
        # plain product must not lose the finite exact answer.
        self.check("a=[1e200 1e200 1e-200]; r=prod(a);", 1e200)
        self.check("a=[1e-200 1e-200 1e200]; r=prod(a);", 1e-200)
        self.check("a=[0 1e200 1e200]; r=prod(a);", 0.0)
        # Truly overflowing / underflowing products.
        self.check("a=[1e308 1e308]; r=prod(a);", math.inf)
        self.check("a=[-1e308 1e308]; r=prod(a);", -math.inf)
        self.check("a=[1e-308 1e-308]; r=prod(a);", 0.0)
        # Zero keeps its sign.
        self.check("a=[0 -1]; r=1/prod(a);", -math.inf)
        self.check("a=[-0]; r=1/prod(a);", -math.inf)
        # Subnormal factors split exactly too.
        self.check("a=[5e-324 2]; r=prod(a);", 1e-323)
        self.check_exact("a=[1e-320 1e308]; r=prod(a);")
        # Non-finite input: plain product.
        self.check("a=[2 0/0 3]; r=prod(a);", math.nan)
        self.check("a=[2 1/0]; r=prod(a);", math.inf)
        self.check("a=[-2 1/0]; r=prod(a);", -math.inf)
        self.check("a=[0 1/0]; r=prod(a);", math.nan)

    def test_exact_agreement_batch(self):
        # Deterministic awkward magnitudes/signs; exact equality
        # with the interpreter is the assertion, no hard-coded
        # rounding of my own.
        for src in (
            "a=[0.1 0.2 0.3 0.7 1.3 2.9]; r=prod(a);",
            "a=[1.1 2.2 3.3 4.4 5.5 6.6 7.7]; r=prod(a);",
            "a=[123.456 789.012 0.00123 4567.89]; r=prod(a);",
            "a=[1e150 1e150 1e-100 3 7]; r=prod(a);",
            "a=[9.87e-250 6.54e250 3.21e-10 1.5]; r=prod(a);",
            "a=[0.1 0.2;0.3 0.7]; r=prod(a,'all');",
            "a=[1.7 2.9;3.1 4.3]; b=prod(a,1); r=b(1)+b(2);",
            "a=[1.7 2.9;3.1 4.3]; b=prod(a,2); r=b(1)+b(2);",
            # Non-finite in one column makes every slice plain
            # in the interpreter: column 1 plain-overflows to
            # inf where the scaled product would give 1e200.
            "a=[1e200 1/0;1e200 2;1e-200 3]; b=prod(a,1); r=b(1);",
            "a=[1e200 1/0;1e200 2;1e-200 3]; b=prod(a,1); r=b(2);",
        ):
            self.check_exact(src)

    def test_hot_loop(self):
        self.check(
            "r=1; for k=1:20, a=[k k+1]; r=r*prod(a); end",
            float(math.prod(k * (k + 1) for k in range(1, 21))))

    def test_fallbacks_stay_with_interpreter(self):
        # Matrix prod(a) is a row vector: runtime fallback.
        self.check("a=[2 3;4 5]; b=prod(a); r=b(1)*1000+b(2);",
                   8015.0, path="interpreter")
        # 'omitnan' and dim 3 are not compiled.
        self.check("a=[2 0/0 3]; r=prod(a,'omitnan');", 6.0,
                   path="interpreter")
        self.check("a=[2 3;4 5]; b=prod(a,3); r=b(1,1);", 2.0,
                   path="interpreter")
        # Empty dimension in assignment form: identity row,
        # interpreter (as sum/mean).
        self.check("a=zeros(0,3); b=prod(a,1); r=b(1);", 1.0,
                   path="interpreter")
        self.check("a=zeros(3,0); b=prod(a,2); r=b(1);", 1.0,
                   path="interpreter")


if __name__ == "__main__":
    unittest.main()
