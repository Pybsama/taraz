#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 182 guard: the mov* family (movmean, movsum,
movmedian, movstd, movvar, movmin, movmax, movprod).

Witness: fuzz_182.py, seeded differential fuzz against the
MathWorks contract implemented independently in the harness --
4570 cases per seed, 523/526/513 mismatches on seeds
182182/2718/42 (1562/13710).  The ordinary contract is exact
(core 7707/7707, complex 1350/1350, logical 360/360, scalar
406/406, errors 480/480); every mismatch is a core mr.py
defect an ext module cannot override (the loader raises on a
name collision), classified in ext_fuzz182.py.

TestMovFamilyGreen pins the correct behaviour.
TestCoreDefects182 encodes the correct MATLAB behaviour for
each defect class; all fixed in mr.py by the coordinator in
the same run (fuzz re-run 1,562 -> 0 mismatches, 3 seeds):
  1. dim beyond ndims materialises trailing singletons, and
     a very large dim errors (732 fuzz cases).
  2. empty input ignores 'discard' (71).
  3. movmean/movmedian/movstd overflow or underflow at
     extreme scale although the statistic is finite (34).
  4. a complex 'Endpoints' fill value loses its imaginary
     part (149).
  5. 'omitnan' with 'includenan' is accepted (96).
  6. 'SamplePoints' is rejected (144).
  7. datetime/duration input is rejected (48).
  8. [s,mu] = movstd(...) / [v,mu] = movvar(...) missing
     (288).
"""
import unittest
import warnings

import numpy as np

import mr

warnings.filterwarnings("ignore")


def run(src):
    return mr.run_source(src).env


def arr(src, name="y"):
    return np.asarray(run(src)[name], dtype=complex)


class TestMovFamilyGreen(unittest.TestCase):
    def test_mathworks_anchor_odd_even(self):
        y = arr("y=movmean([4 8 6 -1 -2 -3 -1 3 4 5],3);").real
        np.testing.assert_allclose(
            y, [[6, 6, 13 / 3, 1, -2, -2, -1 / 3, 2, 4, 4.5]],
            rtol=1e-12)
        y = arr("y=movmean([4 8 6 -1 -2 -3 -1 3 4 5],2);").real
        np.testing.assert_allclose(
            y, [[4, 6, 7, 2.5, -1.5, -2.5, -2, 1, 3.5, 4.5]],
            rtol=1e-12)

    def test_kb_kf_and_endpoints(self):
        y = arr("y=movsum([1 2 3 4],[2 0]);").real
        np.testing.assert_allclose(y, [[1, 3, 6, 9]])
        y = arr("y=movmean([1 2 3 4],3,'Endpoints','discard');")
        np.testing.assert_allclose(y.real, [[2, 3]])
        y = arr("y=movmean([1 2 3],3,'Endpoints','fill');").real
        self.assertTrue(np.isnan(y[0, 0]) and np.isnan(y[0, 2]))
        self.assertEqual(y[0, 1], 2)
        y = arr("y=movmean([1 2 3],3,'Endpoints',0);").real
        np.testing.assert_allclose(y, [[1, 2, 5 / 3]])
        y = arr("y=movmin([1 2 3],3,'Endpoints','fill');").real
        np.testing.assert_allclose(y, [[1, 1, 2]])

    def test_nanflag_defaults_and_identities(self):
        # movmin/movmax omit NaN by default, the rest include it
        y = arr("y=movmin([4 8 NaN -1],3);").real
        np.testing.assert_allclose(y, [[4, 4, -1, -1]])
        y = arr("y=movmean([1 NaN 3],3);").real
        self.assertTrue(np.isnan(y).all())
        y = arr("y=movmean([1 NaN 3],3,'omitnan');").real
        np.testing.assert_allclose(y, [[1, 2, 3]])
        self.assertEqual(arr("y=movsum([NaN NaN],3,'omitnan');")
                         .real[0, 0], 0)
        self.assertEqual(arr("y=movprod([NaN NaN],3,'omitnan');")
                         .real[0, 0], 1)
        self.assertTrue(np.isnan(
            arr("y=movmedian([NaN NaN],3,'omitnan');").real).all())
        # movmin 'fill' window of all-NaN real elements holds
        # only the +Inf fill
        y = arr("y=movmin([NaN],3,'Endpoints','fill');").real
        self.assertEqual(y[0, 0], np.inf)

    def test_dim_orientation_and_weight(self):
        y = arr("y=movmean([1 2;3 4],3);").real
        np.testing.assert_allclose(y, [[2, 3], [2, 3]])
        y = arr("y=movmean([1 2;3 4],3,2);").real
        np.testing.assert_allclose(y, [[1.5, 1.5], [3.5, 3.5]])
        y = arr("y=movmean([1;2;3],2);").real
        self.assertEqual(y.shape, (3, 1))
        np.testing.assert_allclose(y, [[1], [1.5], [2.5]])
        y = arr("y=movstd([1 2 3],3,1);").real
        np.testing.assert_allclose(
            y, [[0.5, np.sqrt(2 / 3), 0.5]], rtol=1e-12)
        y = arr("y=movvar([1 2 3],3,0);").real
        np.testing.assert_allclose(y, [[0.5, 1, 0.5]])

    def test_complex_ordering(self):
        y = arr("y=movmin([1+10i 2 3],3);")
        np.testing.assert_allclose(y, [[2, 2, 2]])
        y = arr("y=movmedian([1+10i 2 3],3);")
        np.testing.assert_allclose(y, [[1.5 + 5j, 3, 2.5]])

    def test_errors(self):
        for src in ["y=movmean([1 2 3],0);",
                    "y=movmean([1 2 3],2.5);",
                    "y=movmean([1 2 3],[1 1 1]);",
                    "y=movmean([1 2 3],3,0);",
                    "y=movmean([1 2 3],3,'bogus');",
                    "y=movmean([1 2 3],3,'Endpoints','bogus');",
                    "y=movstd([1 2 3],3,2);",
                    "y=movmean('abc',3);"]:
            with self.assertRaises(mr.EvalError, msg=src):
                run(src)


class TestCoreDefects182(unittest.TestCase):
    """One test per defect class (see module docstring)."""

    def test_dim_beyond_ndims(self):
        y = arr("y=movmean([1 2;3 4],3,3);").real
        self.assertEqual(y.shape, (2, 2))
        np.testing.assert_allclose(y, [[1, 2], [3, 4]])
        y = arr("y=movmean([1 2;3 4],3,50);").real
        self.assertEqual(y.shape, (2, 2))
        np.testing.assert_allclose(y, [[1, 2], [3, 4]])
        y = arr("y=movstd([1 2;3 4],3,0,3);").real
        self.assertEqual(y.shape, (2, 2))
        np.testing.assert_allclose(y, 0)
        y = arr("y=movmean([1 2;3 4],1,3,'Endpoints','discard');")
        self.assertEqual(y.shape, (2, 2))

    def test_empty_discard(self):
        y = arr("y=movmean(zeros(0,3),3,2,'Endpoints','discard');")
        self.assertEqual(y.shape, (0, 1))
        y = arr("y=movmean(zeros(3,0),3,'Endpoints','discard');")
        self.assertEqual(y.shape, (1, 0))

    def test_extreme_movmean_movmedian(self):
        y = arr("y=movmean([1e308 1e308],2);").real
        np.testing.assert_allclose(y, [[1e308, 1e308]], rtol=1e-12)
        y = arr("y=movmedian([1.2e308 8e307],2);").real
        np.testing.assert_allclose(y, [[1.2e308, 1e308]],
                                   rtol=1e-12)

    def test_extreme_movstd(self):
        y = arr("y=movstd([1e200 2e200],2);").real
        np.testing.assert_allclose(
            y, [[0, 5e199 * np.sqrt(2)]], rtol=1e-12)
        y = arr("y=movstd([1e-200 2e-200],2);").real
        np.testing.assert_allclose(
            y, [[0, 5e-201 * np.sqrt(2)]], rtol=1e-12)

    def test_complex_fill_value(self):
        y = arr("y=movmean([1 2 3],3,'Endpoints',1+2i);")
        np.testing.assert_allclose(
            y, [[4 / 3 + 2j / 3, 2, 2 + 2j / 3]], rtol=1e-12)

    def test_conflicting_nanflag(self):
        for src in ["y=movmean([1 NaN 3],3,'omitnan','includenan');",
                    "y=movmin([1 NaN 3],3,'includenan','omitnan');"]:
            with self.assertRaises(mr.EvalError, msg=src):
                run(src)

    def test_samplepoints(self):
        y = arr("y=movmean([1 2 3 4],2,'SamplePoints',[0 1 3 6]);")
        np.testing.assert_allclose(y.real, [[1.5, 2, 3, 4]])
        y = arr("y=movsum([1 2 3 4],[1 2],'SamplePoints',"
                "[0 1 3 6]);")
        np.testing.assert_allclose(y.real, [[3, 6, 3, 4]])

    def test_duration_input(self):
        y = arr("y=seconds(movmean(seconds([1 2 4 8]),3));").real
        np.testing.assert_allclose(y, [[1.5, 7 / 3, 14 / 3, 6]])

    def test_datetime_input(self):
        y = arr("y=datenum(movmean(datetime(2024,1,[1 2 4 8]),3));")
        base = 739252.0  # datenum(2024,1,1)
        np.testing.assert_allclose(
            y.real, base + np.array([[0.5, 4 / 3, 11 / 3, 5]]),
            rtol=0, atol=1e-9)

    def test_movstd_movvar_second_output(self):
        env = run("[s,mu]=movstd([1 2 3],3);")
        np.testing.assert_allclose(
            np.asarray(env["s"], dtype=float),
            [[np.sqrt(0.5), 1, np.sqrt(0.5)]], rtol=1e-12)
        np.testing.assert_allclose(
            np.asarray(env["mu"], dtype=float), [[1.5, 2, 2.5]])
        env = run("[v,mu]=movvar([1 NaN 3],3,'omitnan');")
        np.testing.assert_allclose(
            np.asarray(env["mu"], dtype=float), [[1, 2, 3]])


if __name__ == "__main__":
    unittest.main()
