#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for elementwise whitelisted math in the AOT subset (step 133).

b = sqrt(a) / abs(a) / exp(a) / sign(a) and kin -- the whitelisted
scalar math applied to a whole array as one assignment, beside the
elementwise binops of step 20. Before this step every such program
fell back to the interpreter ("array a used as scalar", or
"assigned name also called: b" once b was indexed), so a hot loop
transforming a vector never compiled.

Shape is preserved exactly, empty included, and in place
(a = sqrt(a)) is allowed. The domain-checked helpers
(sqrt/log/log10/asin/acos) exit with the fallback code on an
element whose MATLAB result would be complex, even mid-array and
in place, so the interpreter produces the complex value; a nested
form (sqrt(a) + 1, floor(a/2)), a user function of the same name,
and an array of the same name (indexing) stay with the interpreter.
"""
import math
import shutil
import unittest

from aot import run_aot
from mr import run_source

CC = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotExpand133(unittest.TestCase):
    def check(self, src, expected, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        if math.isnan(expected):
            self.assertTrue(math.isnan(value), src)
            self.assertTrue(math.isnan(interp), src)
        else:
            self.assertEqual(value, expected, src)
            self.assertEqual(value, interp, src)

    def test_matrix_and_vector_forms(self):
        self.check("a=[1 4 9;16 25 36]; b=sqrt(a); r=sum(b,'all');",
                   21.0)
        self.check("a=[-1 2;-3 4]; b=abs(a); r=sum(b,'all');", 10.0)
        self.check("a=[1;4;9]; b=sqrt(a); r=b(1)*100+b(2)*10+b(3);",
                   123.0)
        # Shape preserved, not flattened or transposed.
        self.check("a=[1 4 9;16 25 36]; b=sqrt(a);"
                   " r=size(b,1)*10+size(b,2);", 23.0)
        self.check("a=[1 4 9]; b=exp(a); r=b(1);", math.exp(1.0))

    def test_every_whitelisted_name(self):
        # One compiled elementwise assignment per whitelisted
        # scalar name. Exact against the interpreter where the
        # operation is exact; the transcendentals go through
        # libm in the binary and Python's math in the
        # interpreter, which can differ by 1 ulp (log(2.5)
        # does), as on the scalar path since step 16.
        cases = [
            ("sqrt", "[4 9]"), ("exp", "[0 1]"), ("log", "[1 2.5]"),
            ("log10", "[10 100]"), ("sin", "[0 0.5]"),
            ("cos", "[0 0.5]"), ("tan", "[0 0.5]"),
            ("asin", "[0 0.5]"), ("acos", "[1 0.5]"),
            ("atan", "[0 1]"), ("abs", "[-3 2]"),
            ("floor", "[1.7 -1.7]"), ("ceil", "[1.2 -1.2]"),
            ("round", "[0.5 -0.5]"), ("sign", "[-7 3]"),
        ]
        for name, lit in cases:
            src = f"a={lit}; b={name}(a); r=b(1)*1000+b(2);"
            value, path = run_aot(src, "r")
            self.assertEqual(path, "compiled", src)
            interp = float(run_source(src).env["r"].ravel()[0])
            self.assertTrue(
                math.isclose(value, interp, rel_tol=1e-15), src)

    def test_edge_values(self):
        # Empty keeps its shape; the loop body runs zero times.
        self.check("a=zeros(0,3); b=sqrt(a); r=numel(b);", 0.0)
        self.check("a=zeros(0,3); b=sqrt(a);"
                   " r=size(b,1)*10+size(b,2);", 3.0)
        self.check("a=[1 0]; b=log(a); r=b(2);", -math.inf)
        self.check("a=[1e308 -1e308]; b=exp(a); r=b(1);", math.inf)
        self.check("a=[1e308 -1e308]; b=exp(a); r=b(2);", 0.0)
        # sign(NaN) is NaN, round(-0) is +0: the scalar helpers'
        # MATLAB semantics carry over elementwise.
        self.check("a=[0/0 1]; b=sign(a); r=b(1);", math.nan)
        self.check("a=[-0 0]; b=round(a); r=1/b(1);", math.inf)
        self.check("a=[0.5 -0.5 1.5 -1.5]; b=round(a);"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);", 918.0)
        self.check("a=[-1 0 2]; b=sign(a);"
                   " r=b(1)*100+b(2)*10+b(3);", -99.0)

    def test_in_place_and_reuse(self):
        self.check("a=[1 4 9]; a=sqrt(a); r=sum(a);", 6.0)
        # Buffer reuse across iterations at the same size.
        self.check("s=0; a=[1 4 9]; for k=1:10\n b=sqrt(a);"
                   " s=s+b(3);\nend\nr=s;", 30.0)
        # A later assignment of a different shape still works.
        self.check("a=[1 4]; b=sqrt(a); a=[1 4 9 16]; b=sqrt(a);"
                   " r=sum(b);", 10.0)

    def test_complex_domain_falls_back(self):
        # MATLAB's result is complex: the binary exits with the
        # fallback code mid-array and the interpreter decides.
        self.check("a=[-4 9]; b=sqrt(a); r=imag(b(1));", 2.0,
                   path="interpreter")
        self.check("a=[9 -4]; b=sqrt(a); r=imag(b(2));", 2.0,
                   path="interpreter")
        # In place too: the half-written buffer is never seen.
        self.check("a=[-4 9]; a=sqrt(a); r=imag(a(1));", 2.0,
                   path="interpreter")
        self.check("a=[2 0.5]; b=asin(a); r=imag(b(1));",
                   1.3169578969248166, path="interpreter")
        self.check("a=[-1 1]; b=log(a); r=imag(b(1));", math.pi,
                   path="interpreter")

    def test_unsupported_forms_still_fall_back(self):
        # Nested forms are not the single-assignment shape.
        self.check("a=[1 4]; b=sqrt(a)+1; r=sum(b);", 5.0,
                   path="interpreter")
        self.check("a=[3 1 2]; b=floor(a/2); r=sum(b);", 2.0,
                   path="interpreter")
        # A user function of the same name takes precedence.
        self.check("function y=sqrt(x)\n y=x+100;\nend\n"
                   "a=[1 4]; b=sqrt(a); r=sum(b);", 205.0,
                   path="interpreter")
        # An array of the same name means indexing; its exact
        # interpreter error stands.
        src = "sqrt=[10 20 30]; a=[1 4]; b=sqrt(a); r=sum(b);"
        with self.assertRaises(Exception):
            run_source(src)
        with self.assertRaises(Exception):
            run_aot(src, "r")
        # A maybe-assigned source is the interpreter's
        # undefined-variable error, not an empty array.
        src = "if 0\n a=[1 4];\nend\nb=sqrt(a); r=sum(b);"
        with self.assertRaises(Exception):
            run_source(src)
        with self.assertRaises(Exception):
            run_aot(src, "r")


if __name__ == "__main__":
    unittest.main()
