#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 174 guard: randsample / datasample (ext_fuzz174.py).

Both names were absent from Taraz before this step.  Witness:
fuzz_174.py, 2884 seeded cases per seed against the MathWorks
contract and probability theory -- 2845 mismatches before
(functions undefined), 0 after on seeds 174174 / 2718 / 42.
This guard pins the contract classes deterministically:
shapes/orientations, uniqueness without replacement, idx
consistency, zero-weight exclusion, forced single-positive-
weight draws, permutation oracle, 5-sigma frequency checks,
rng reproducibility, and the error contract.
"""
import unittest
import warnings

import numpy as np

import mr

warnings.filterwarnings("ignore")


def run(src):
    return mr.run_source(src).env


class TestRandsample(unittest.TestCase):
    def test_n_without_replacement(self):
        y = np.asarray(run("rng(7); y=randsample(10,4);")["y"],
                       dtype=float)
        self.assertEqual(y.shape, (4, 1))
        self.assertEqual(len(np.unique(y)), 4)
        self.assertTrue(np.all((y >= 1) & (y <= 10)))

    def test_n_full_is_permutation(self):
        y = np.asarray(run("rng(7); y=randsample(20,20);")["y"],
                       dtype=float).ravel()
        self.assertEqual(sorted(y), list(range(1, 21)))

    def test_population_values_column(self):
        y = np.asarray(
            run("rng(3); y=randsample([10 20 30 40],3);")["y"],
            dtype=float)
        self.assertEqual(y.shape, (3, 1))
        self.assertTrue(set(y.ravel()) <= {10, 20, 30, 40})
        self.assertEqual(len(np.unique(y)), 3)

    def test_char_population_row(self):
        y = run("rng(3); y=randsample('ACGT',48,true,"
                "[0.15 0.35 0.35 0.15]);")["y"]
        self.assertIsInstance(y, str)
        self.assertEqual(len(y), 48)
        self.assertTrue(set(y) <= set("ACGT"))

    def test_weighted_zero_never_and_forced(self):
        y = np.asarray(run(
            "rng(1); y=randsample(5,500,true,[0 0 3 0 0]);")["y"],
            dtype=float)
        self.assertTrue(np.all(y == 3))

    def test_weighted_frequency(self):
        w = np.array([0.1, 0.2, 0.3, 0.4])
        y = np.asarray(run(
            "rng(174); y=randsample(4,40000,true,"
            "[0.1 0.2 0.3 0.4]);")["y"], dtype=float).ravel()
        counts = np.bincount(y.astype(int) - 1, minlength=4)
        sd = np.sqrt(40000 * w * (1 - w))
        self.assertTrue(np.all(np.abs(counts - 40000 * w)
                               <= 5 * sd + 1))

    def test_rng_reproducible(self):
        e = run("rng(99); a=randsample(50,10); rng(99); "
                "b=randsample(50,10);")
        self.assertTrue(np.array_equal(np.asarray(e["a"]),
                                       np.asarray(e["b"])))


class TestDatasample(unittest.TestCase):
    def test_vector_orientation_and_idx(self):
        e = run("rng(7); [y,idx]=datasample([10 20 30 40],2,"
                "'Replace',false);")
        y = np.asarray(e["y"], dtype=float)
        idx = np.asarray(e["idx"], dtype=float).ravel().astype(int)
        self.assertEqual(y.shape, (1, 2))
        self.assertEqual(np.asarray(e["idx"]).shape, (2, 1))
        self.assertTrue(np.allclose(
            y.ravel(), np.array([10, 20, 30, 40])[idx - 1]))
        self.assertEqual(len(np.unique(idx)), 2)

    def test_matrix_rows_default_and_columns_dim2(self):
        e = run("rng(7); A=[1 2;3 4;5 6]; [y,idx]=datasample(A,2,"
                "'Replace',false); [z,j]=datasample(A,2,2,"
                "'Replace',false);")
        A = np.array([[1, 2], [3, 4], [5, 6]], dtype=float)
        idx = np.asarray(e["idx"]).ravel().astype(int)
        j = np.asarray(e["j"]).ravel().astype(int)
        self.assertTrue(np.allclose(np.asarray(e["y"], dtype=float),
                                    A[idx - 1, :]))
        self.assertTrue(np.allclose(np.asarray(e["z"], dtype=float),
                                    A[:, j - 1]))

    def test_weighted_without_replacement(self):
        e = run("rng(5); [y,idx]=datasample(1:6,3,'Replace',false,"
                "'Weights',[0 1 2 0 3 4]);")
        idx = np.asarray(e["idx"]).ravel().astype(int)
        self.assertEqual(len(np.unique(idx)), 3)
        self.assertTrue(set(idx) <= {2, 3, 5, 6})

    def test_weighted_forced(self):
        e = run("rng(5); [y,idx]=datasample(1:6,50,"
                "'Weights',[0 0 0 1 0 0]);")
        self.assertTrue(np.all(np.asarray(e["idx"]) == 4))
        self.assertTrue(np.all(np.asarray(e["y"]) == 4))

    def test_table_rows(self):
        e = run("rng(5); T=table([1;2;3],[4;5;6],"
                "'VariableNames',{'a','b'}); "
                "[y,idx]=datasample(T,2,'Replace',false);")
        idx = np.asarray(e["idx"]).ravel().astype(int)
        self.assertEqual(e["y"].shape, (2, 2))
        self.assertTrue(np.allclose(
            np.asarray(e["y"].cols[0]).ravel(),
            np.array([1, 2, 3])[idx - 1]))

    def test_char_and_nan_sampled(self):
        y = run("rng(5); y=datasample('ACGT',20);")["y"]
        self.assertEqual(len(y), 20)
        self.assertTrue(set(y) <= set("ACGT"))
        e = run("rng(5); [y,idx]=datasample([NaN 6 14],3,"
                "'Replace',false);")
        self.assertEqual(sorted(
            np.asarray(e["idx"]).ravel().astype(int)), [1, 2, 3])

    def test_uniform_frequency(self):
        e = run("rng(174); [y,idx]=datasample(1:5,40000);")
        idx = np.asarray(e["idx"]).ravel().astype(int)
        counts = np.bincount(idx - 1, minlength=5)
        sd = np.sqrt(40000 * 0.2 * 0.8)
        self.assertTrue(np.all(np.abs(counts - 8000) <= 5 * sd + 1))


class TestErrors(unittest.TestCase):
    def test_error_contract(self):
        bad = [
            "y=randsample(10,0);", "y=randsample(10,11);",
            "y=randsample(0,1);", "y=randsample([1 2;3 4],2);",
            "y=randsample(10,2,false,ones(1,10));",
            "y=randsample(10,2,true,[1 -1 1 1 1 1 1 1 1 1]);",
            "y=randsample(10,2,true,zeros(1,10));",
            "y=datasample([1 2 3],4,'Replace',false);",
            "y=datasample([1 2 3],2,'Replace',1);",
            "y=datasample([1 2 3],2,'Bogus',true);",
            "y=datasample([1 2 3],2,'Weights',[1 1]);",
            "y=datasample([1 2 3],2,'Replace',false,"
            "'Weights',[1 0 0]);",
            "y=datasample([],1);",
        ]
        for src in bad:
            with self.assertRaises(mr.EvalError, msg=src):
                run("rng(1); " + src)


if __name__ == "__main__":
    unittest.main()
