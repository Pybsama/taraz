#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 297 guard: fuzz294 D1/D2, CLI backslash, empty append.

Witnesses: fuzz294_scratch.py recorded 8 mismatches / 6,234
elements, exactly D1 (polyarea self-intersecting, 2) and D2
(legendre empty shape, 6) in fuzz294-fa.md.  The CLI defect
(BACKLOG step 293): under `python3 mr.py` a singular A\\b
silently returned the least-norm solution because extensions
captured originals from a second `mr` module instance; mr.py
now aliases sys.modules['mr'] to __main__ before loading
extensions, so the subprocess tests below are the witness --
import mode never showed the defect.  The empty-append gap
(step 296, samples/ie-course/eoqdisc.m): cand=[]; [cand x]
raised a dimension error; the 0x0 [] now contributes nothing
to bracket concatenation, as in MATLAB.
"""
import os
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from scipy import special as sp

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import mr  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def val(src, var="x"):
    return np.asarray(mr.run_source(src).env[var], dtype=float)


def cli(code):
    return subprocess.run(
        [sys.executable, os.path.join(HERE, "mr.py"), "-e", code],
        capture_output=True, text=True, cwd=HERE, timeout=120)


class TestD1Polyarea297(unittest.TestCase):
    def test_self_intersecting_shoelace(self):
        # Bowtie: the two lobes cancel in the signed sum.
        self.assertEqual(val("x=polyarea([0 1 1 0],[0 1 0 1]);"),
                         [[0.0]])
        self.assertEqual(
            val("x=polyarea([0;1;1;0],[0;1;0;1]);"), [[0.0]])
        # A self-intersecting hexagon vs the numpy shoelace.
        pts = np.array([[0.0, 0.0], [2.0, 1.0], [1.0, 2.0],
                        [3.0, 3.0], [0.0, 2.0], [2.0, -1.0]])
        xx, yy = pts[:, 0], pts[:, 1]
        ref = abs(np.sum(xx * np.roll(yy, -1)
                         - np.roll(xx, -1) * yy)) / 2.0
        lit = lambda v: "[" + " ".join(repr(float(t)) for t in v) + "]"  # noqa: E731
        self.assertAlmostEqual(
            val(f"x=polyarea({lit(xx)},{lit(yy)});")[0, 0], ref)

    def test_delegated_forms_unchanged(self):
        self.assertEqual(val("x=polyarea([0 3 0],[0 0 4]);"),
                         [[6.0]])
        self.assertEqual(val("x=polyarea([0 1],[0 1]);"), [[0.0]])
        # NaN-separated hole (step 269) and matrix columns
        # (step 266) and polyshape operand keep their paths.
        self.assertEqual(
            val("x=polyarea([0 4 4 0 nan 1 2 2 1],"
                "[0 0 4 4 nan 1 1 2 2]);"), [[15.0]])
        np.testing.assert_allclose(
            val("x=polyarea([0 0;1 2;1 2;0 0],"
                "[0 0;0 0;1 1;1 1]);"), [[1.0, 2.0]])
        self.assertEqual(
            val("x=polyarea(polyshape([0 2 2 0],[0 0 1 1]));"),
            [[2.0]])
        with self.assertRaises(Exception):
            val("x=polyarea([0 1 2],[0 1]);")


class TestD2LegendreEmpty297(unittest.TestCase):
    def test_empty_shapes(self):
        self.assertEqual(val("x=size(legendre(2,[]));").tolist(),
                         [[3, 0]])
        self.assertEqual(val("x=size(legendre(0,[]));").tolist(),
                         [[1, 0]])
        self.assertEqual(
            val("x=size(legendre(2,zeros(0,1)));").tolist(),
            [[3, 0]])
        self.assertEqual(
            val("x=ndims(legendre(2,zeros(0,1)));").tolist(),
            [[2]])
        self.assertEqual(
            val("x=size(legendre(2,zeros(1,0)));").tolist(),
            [[3, 0]])
        # Matrix empty keeps (n+1)-by-size(X).
        self.assertEqual(
            val("x=size(legendre(2,zeros(0,3)));").tolist(),
            [[3, 0, 3]])

    def test_values_and_validation_unchanged(self):
        np.testing.assert_allclose(
            val("x=legendre(2,0.5);").ravel(),
            [sp.lpmv(m, 2, 0.5) for m in range(3)], atol=1e-12)
        with self.assertRaises(Exception):
            val("x=legendre(-1,[]);")
        with self.assertRaises(Exception):
            val("x=legendre(2,[],'foo');")
        with self.assertRaises(Exception):
            val("x=legendre(2,2);")


class TestCliBackslash297(unittest.TestCase):
    def test_cli_singular_backslash_warns_nonfinite(self):
        proc = cli("A=[1 2;2 4]; x=A\\[1;1]; disp(x);")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("-Inf", proc.stdout)
        self.assertIn("Inf", proc.stdout)
        self.assertNotIn("0.12", proc.stdout)
        self.assertIn("Warning:", proc.stdout)
        self.assertNotIn("کمترین نرم", proc.stdout)

    def test_cli_singular_script_file_and_mrdivide(self):
        with tempfile.NamedTemporaryFile(
                "w", suffix=".m", dir=HERE, delete=False) as f:
            f.write("A=[1 2;2 4];\nx=[1 1]/A;\ndisp(x);\n"
                    "y=mldivide(A,[1;1]);\ndisp(y);\n")
            path = f.name
        try:
            proc = subprocess.run(
                [sys.executable, os.path.join(HERE, "mr.py"), path],
                capture_output=True, text=True, cwd=HERE,
                timeout=120)
        finally:
            os.unlink(path)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("-Inf", proc.stdout)
        self.assertNotIn("کمترین نرم", proc.stdout)

    def test_cli_nonsingular_and_sort_unchanged(self):
        proc = cli("x=[2 0;0 2]\\[2;4]; disp(x);"
                   "[s,i]=sort([3 1 2],'descend'); disp(i);")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("1", proc.stdout)
        self.assertIn("2", proc.stdout)
        self.assertIn("1  3  2", proc.stdout)
        self.assertNotIn("Warning:", proc.stdout)


class TestEmptyAppend297(unittest.TestCase):
    def test_append_to_empty(self):
        np.testing.assert_allclose(
            val("cand=[]; for k=1:3, cand=[cand k*k]; end; x=cand;"),
            [[1, 4, 9]])
        np.testing.assert_allclose(
            val("cand=[]; cand=[cand;5]; cand=[cand;6]; x=cand;"),
            [[5], [6]])
        np.testing.assert_allclose(
            val("x=[[] [1 2;3 4]];"), [[1, 2], [3, 4]])
        np.testing.assert_allclose(val("x=[[1 2];[]];"), [[1, 2]])
        self.assertEqual(val("x=size([[] []]);").tolist(),
                         [[0, 0]])
        self.assertEqual(val("x=size([[];[]]);").tolist(),
                         [[0, 0]])

    def test_other_empties_and_errors_unchanged(self):
        np.testing.assert_allclose(
            val("x=[zeros(0,3); ones(1,3)];"), [[1, 1, 1]])
        self.assertEqual(val("x=size(zeros(0,3));").tolist(),
                         [[0, 3]])
        with self.assertRaises(Exception):
            val("x=[zeros(0,3) ones(2,2)];")
        with self.assertRaises(Exception):
            val("x=[1 2;3];")


if __name__ == "__main__":
    unittest.main()
