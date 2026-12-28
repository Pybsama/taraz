#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 289 guard: sort-family contract, CLI multi-output defect.

Witness: step 288 recorded "[s, idx] = sort(rho, 'descend')
errors" in samples/ie-course/jackson.m.  Reproduced only via
the CLI (python3 mr.py file.m / -e): ext_compat262 overrides
sort (and find) and delegates to the original captured from
`import mr`; when mr.py runs as __main__ that import is a
second module instance, so the delegated MultiOut is the
second instance's class and the massign isinstance check in
__main__ rejects it ("not enough outputs").  Import-mode
run_source never showed it.  ext_compat289 rewraps the
delegated outputs with the registering instance's multi_out.

The remaining tests pin the documented MathWorks sort
contract audited this step (direction, dim, MissingPlacement
auto/first/last, complex magnitude-then-angle, stable ties,
sortrows signed column spec, issorted/issortedrows).
"""
import os
import subprocess
import sys
import unittest

import numpy as np

import mr

HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def val(src, var="x"):
    return np.asarray(mr.run_source(src).env[var], dtype=float)


def cli(code):
    proc = subprocess.run(
        [sys.executable, os.path.join(HERE, "mr.py"), "-e", code],
        capture_output=True, text=True, cwd=HERE, timeout=120)
    return proc


class TestSortCli289(unittest.TestCase):
    def test_cli_sort_descend_multi(self):
        proc = cli("rho=[0.5;0.8;0.6];"
                   "[s,idx]=sort(rho,'descend');"
                   "fprintf('%g %g %g\\n',idx);"
                   "fprintf('%g %g %g\\n',s);")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("2 3 1", proc.stdout)
        self.assertIn("0.8 0.6 0.5", proc.stdout)

    def test_cli_sort_forms_multi(self):
        proc = cli("[s,i]=sort([3 1 2]);fprintf('%g %g %g\\n',i);"
                   "[s,i]=sort({'b','a','c'},'descend');"
                   "fprintf('%g %g %g\\n',i);"
                   "[s,i]=sort(sparse([3 1 2]),'descend');"
                   "fprintf('%g %g %g\\n',i);"
                   "fprintf('%d\\n',issparse(s));"
                   "[s,i]=sort(datetime(2024,1,[3 1 2]),'descend');"
                   "fprintf('%g %g %g\\n',i);"
                   "[s,i]=sort([\"b\",\"a\",\"c\"],'descend');"
                   "fprintf('%g %g %g\\n',i);"
                   "[s,i]=sort(categorical({'b','a','c'}),"
                   "'descend');fprintf('%g %g %g\\n',i);"
                   "s=sort({'b','a','c'});fprintf('%s\\n',s{1});")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        lines = proc.stdout.strip().splitlines()
        self.assertEqual(lines, ["2 3 1", "3 1 2", "1 3 2", "1",
                                 "1 3 2", "3 1 2", "3 1 2", "a"])

    def test_cli_find_multi_same_class(self):
        proc = cli("[r,c]=find([0 1;1 0]);"
                   "fprintf('%g %g %g %g\\n',[r;c]);"
                   "[r,c,v]=find([0 5;7 0]);"
                   "fprintf('%g %g\\n',v);")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        lines = proc.stdout.strip().splitlines()
        self.assertEqual(lines, ["2 1 1 2", "7 5"])


class TestSortContract289(unittest.TestCase):
    def test_descend_dim_index(self):
        np.testing.assert_array_equal(
            val("[s,i]=sort([1 3;2 4],2,'descend');x=i;"),
            [[2, 1], [2, 1]])
        np.testing.assert_array_equal(
            val("x=sort([1 3;2 4],1,'descend');"), [[2, 4], [1, 3]])

    def test_missing_placement(self):
        got = val("x=sort([3 NaN 1],'descend',"
                  "'MissingPlacement','last');")
        np.testing.assert_array_equal(got[0, :2], [3, 1])
        self.assertTrue(np.isnan(got[0, 2]))
        got = val("x=sort([3 NaN 1],'MissingPlacement','first');")
        self.assertTrue(np.isnan(got[0, 0]))
        np.testing.assert_array_equal(got[0, 1:], [1, 3])
        # auto: ascend last, descend first
        self.assertTrue(np.isnan(
            val("x=sort([3 NaN 1],'MissingPlacement','auto');")[0, 2]))
        self.assertTrue(np.isnan(
            val("x=sort([3 NaN 1],'descend',"
                "'MissingPlacement','auto');")[0, 0]))

    def test_complex_and_ties(self):
        np.testing.assert_array_equal(
            val("x=abs(sort([3+4i 1 0+2i]));"), [[1, 2, 5]])
        np.testing.assert_array_equal(
            val("[s,i]=sort([2 1 2 1],'descend');x=i;"),
            [[1, 3, 2, 4]])
        np.testing.assert_array_equal(
            val("[s,i]=sort([2 NaN 2 NaN 1]);x=i;"),
            [[5, 1, 3, 2, 4]])

    def test_sortrows_signed_spec(self):
        np.testing.assert_array_equal(
            val("x=sortrows([3 1;1 2;3 0],[1 -2]);"),
            [[1, 2], [3, 1], [3, 0]])
        np.testing.assert_array_equal(
            val("[s,i]=sortrows([3 1;1 2;3 0],-2);x=i;"),
            [[2], [1], [3]])
        got = val("x=sortrows([NaN 1;1 2;3 0],"
                  "'MissingPlacement','first');")
        self.assertTrue(np.isnan(got[0, 0]))

    def test_issorted_family(self):
        self.assertEqual(val("x=issorted([1 3 NaN]);")[0, 0], 1)
        self.assertEqual(
            val("x=issorted([NaN 3 1],'descend');")[0, 0], 1)
        self.assertEqual(
            val("x=issortedrows([1 2;1 3;2 1]);")[0, 0], 1)
        self.assertEqual(
            val("x=issortedrows([3 1;2 2],-1);")[0, 0], 1)


if __name__ == "__main__":
    unittest.main()
