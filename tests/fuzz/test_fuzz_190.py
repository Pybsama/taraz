#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 190 guard: the descriptive-statistics family (cov,
corrcoef, std, var, skewness, kurtosis, mad, iqr, quantile,
prctile, mode, median, mean, geomean, harmmean, trimmean,
rms).

Witness: fuzz_190.py, seeded differential fuzz against
NumPy/SciPy adjusted to the MathWorks documented contract --
6,607/6,593/6,569 cases on seeds 190190/2718/42 (19,769),
mismatches 1,355/1,351/1,306 (4,012).  The ordinary contract
is exact (corrcoef and the error contract 100% per seed);
every mismatch is a core mr.py defect an ext module cannot
override (the loader raises on a name collision), classified
in ext_fuzz190.py.

TestDescriptiveGreen pins the correct behaviour.
TestCoreDefects190 encodes the correct MATLAB behaviour for
each defect class (red until the coordinator applies the
mr.py patches in ext_fuzz190.py):
  1. var/std reject a weight vector (450 per seed).
  2. skewness/kurtosis/trimmean keep NaN by default
     (282/263/238 per seed).
  3. mode has no [M,F,C] third output (232/229/223) and
     mode/median reject complex data (~110 per seed).
  4. empty-shape reductions collapse or crash (94 per seed).
  5. quantile/prctile crash on ND singleton-dimension input
     (22/32/24).
  6. cov reads a scalar w as the pair operand (31/41/41).
  7. skewness along a singleton dim returns 0, not NaN
     (56/56/62).
  8. std/var of one NaN/Inf observation with w=0 return 0;
     var's complex mean output poisons the imaginary part.
  9. rms keeps trailing singleton dimensions.
"""
import unittest
import warnings

import numpy as np

import mr

warnings.filterwarnings("ignore")


def run(src):
    return mr.run_source(src).env


def arr(src, name="c"):
    return np.asarray(run(src)[name])


class TestDescriptiveGreen(unittest.TestCase):
    def test_reduce_dims_and_nanflags(self):
        A = "[1 2 3;4 5 6]"
        np.testing.assert_allclose(arr(f"c=mean({A});"),
                                   [[2.5, 3.5, 4.5]])
        np.testing.assert_allclose(arr(f"c=mean({A},2);"),
                                   [[2.], [5.]])
        np.testing.assert_allclose(arr(f"c=mean({A},'all');"),
                                   [[3.5]])
        np.testing.assert_allclose(arr(f"c=median({A});"),
                                   [[2.5, 3.5, 4.5]])
        np.testing.assert_allclose(
            arr("c=mean([1 NaN 3],'omitnan');"), [[2.]])
        self.assertTrue(np.isnan(arr("c=mean([1 NaN 3]);")[0, 0]))
        np.testing.assert_allclose(arr("c=std([1 2 3]);"), [[1.]])
        np.testing.assert_allclose(arr("c=std([1 2 3],1);"),
                                   [[np.sqrt(2 / 3)]])
        env = run("[c,m]=var([1 2 3]);")
        np.testing.assert_allclose(env["c"], [[1.]])
        np.testing.assert_allclose(env["m"], [[2.]])
        np.testing.assert_allclose(arr("c=var([5],0);"), [[0.]])
        np.testing.assert_allclose(
            arr("c=var([1 NaN 3],0,'omitnan');"), [[2.]])

    def test_mode_iqr_mad_quantile(self):
        env = run("[c,f]=mode([2 2 1 1 3]);")
        np.testing.assert_allclose(env["c"], [[1.]])
        np.testing.assert_allclose(env["f"], [[2.]])
        # NaN is missing for mode/mad/iqr/quantile by default
        np.testing.assert_allclose(arr("c=mode([NaN NaN 1]);"),
                                   [[1.]])
        np.testing.assert_allclose(arr("c=mad([1 NaN 3]);"),
                                   [[1.]])
        np.testing.assert_allclose(arr("c=mad([1 2 3 10],1);"),
                                   [[1.]])
        np.testing.assert_allclose(arr("c=iqr([1 2 3 4]);"),
                                   [[2.]])
        np.testing.assert_allclose(
            arr("c=quantile([1 2 3 4],[0.25 0.75]);"),
            [[1.5, 3.5]])
        np.testing.assert_allclose(
            arr("c=prctile([1 2;3 4],[25 75],2);"),
            [[1., 2.], [3., 4.]])
        np.testing.assert_allclose(arr("c=quantile([1 2 3],2);"),
                                   [[1.5, 2.5]])

    def test_skew_kurt_trim_geo_harm_rms(self):
        x = "[1 2 3 4 10]"
        self.assertAlmostEqual(
            arr(f"c=skewness({x});")[0, 0], 1.1384199576606167)
        self.assertAlmostEqual(
            arr(f"c=skewness({x},0);")[0, 0], 1.697056274847714)
        self.assertAlmostEqual(
            arr(f"c=kurtosis({x});")[0, 0], 2.788)
        np.testing.assert_allclose(
            arr("c=trimmean([1 2 3 100],50);"), [[2.5]])
        np.testing.assert_allclose(arr("c=geomean([1 4]);"),
                                   [[2.]])
        np.testing.assert_allclose(arr("c=harmmean([1 3]);"),
                                   [[1.5]])
        np.testing.assert_allclose(arr("c=rms([3 4]);"),
                                   [[np.sqrt(12.5)]])
        np.testing.assert_allclose(arr("c=rms([3+4i]);"), [[5.]])

    def test_cov_corrcoef(self):
        np.testing.assert_allclose(
            arr("c=cov([1 2;2 4;3 5]);"),
            [[1., 1.5], [1.5, 7 / 3]])
        np.testing.assert_allclose(arr("c=cov([1 2 3]);"), [[1.]])
        np.testing.assert_allclose(arr("c=cov(5,6);"),
                                   [[0., 0.], [0., 0.]])
        np.testing.assert_allclose(
            arr("c=cov([1 2;3 NaN;5 6],'omitrows');"),
            [[8., 8.], [8., 8.]])
        env = run("[c,p,rl,ru]=corrcoef([1 2;2 4;3 5;4 4]);")
        self.assertAlmostEqual(env["c"][0, 1], 0.7181848464596079)
        np.testing.assert_allclose(np.diag(env["p"]), [1., 1.])
        np.testing.assert_allclose(np.diag(env["rl"]), [1., 1.])
        self.assertLess(env["rl"][0, 1], env["c"][0, 1])
        self.assertGreater(env["ru"][0, 1], env["c"][0, 1])
        np.testing.assert_allclose(
            arr("c=corrcoef([1 1;1 1;1 1]);"),
            [[np.nan, np.nan], [np.nan, np.nan]], equal_nan=True)

    def test_errors(self):
        for src in ["c=std([1 2],2);", "c=var([1 2 3],[1 -1 1]);",
                    "c=skewness([1 2 3],2);",
                    "c=quantile([1 2],1.5);",
                    "c=trimmean([1 2],101);",
                    "c=cov([1 2],[1 2 3]);",
                    "c=corrcoef([1 2;3 4],'Rows','bogus');",
                    "c=mean([1 2],'bogus');"]:
            with self.assertRaises(mr.EvalError, msg=src):
                run(src)


class TestCoreDefects190(unittest.TestCase):
    """One test per defect class (see module docstring)."""

    def test_weighted_var_std(self):
        env = run("[c,m]=var([5 -4 6;2 3 9;-1 1 2],"
                  "[0.5 0.25 0.25]);")
        np.testing.assert_allclose(env["c"],
                                   [[6.1875, 9.5, 6.1875]])
        np.testing.assert_allclose(env["m"], [[2.75, -1., 5.75]])
        np.testing.assert_allclose(
            arr("c=std([1 2 3],[1 1 2],2);"),
            [[np.sqrt(0.6875)]])
        np.testing.assert_allclose(
            arr("c=var([1 NaN 3],[1 10 1],'omitnan');"), [[1.]])

    def test_nan_removed_by_default(self):
        np.testing.assert_allclose(arr("c=skewness([1 NaN 3]);"),
                                   [[0.]])
        np.testing.assert_allclose(arr("c=kurtosis([1 NaN 3]);"),
                                   [[1.]])
        np.testing.assert_allclose(
            arr("c=trimmean([1 2 NaN 100],50);"), [[2.]])

    def test_mode_third_and_complex(self):
        env = run("[c,f,cc]=mode([1 1 2 2 3]);")
        np.testing.assert_allclose(env["c"], [[1.]])
        np.testing.assert_allclose(env["f"], [[2.]])
        self.assertEqual(env["cc"].shape, (1, 1))
        np.testing.assert_allclose(env["cc"].data[0][0],
                                   [[1.], [2.]])
        env = run("[c,f]=mode([1i 1i 2]);")
        np.testing.assert_allclose(env["c"], [[1j]])
        np.testing.assert_allclose(env["f"], [[2.]])
        np.testing.assert_allclose(arr("c=median([1+10i 2 3]);"),
                                   [[3 + 0j]])
        np.testing.assert_allclose(arr("c=median([1i 2]);"),
                                   [[1 + 0.5j]])

    def test_empty_shapes(self):
        c = arr("c=std(zeros(0,3));")
        self.assertEqual(c.shape, (1, 3))
        self.assertTrue(np.isnan(c).all())
        c = arr("c=median(zeros(3,0),2);")
        self.assertEqual(c.shape, (3, 1))
        self.assertTrue(np.isnan(c).all())
        self.assertEqual(arr("c=std([],0,1);").shape, (1, 0))
        self.assertEqual(
            arr("c=quantile(zeros(0,3),[0.25 0.5]);").shape,
            (2, 3))
        self.assertEqual(
            arr("c=quantile(zeros(3,0),[0.25 0.5]);").shape,
            (2, 0))
        c = arr("c=rms([]);")
        self.assertEqual(c.shape, (1, 1))
        self.assertTrue(np.isnan(c[0, 0]))
        env = run("[c,f]=mode(zeros(0,3));")
        self.assertEqual(env["f"].shape, (1, 3))
        np.testing.assert_allclose(env["f"], [[0., 0., 0.]])

    def test_quantile_nd_singleton(self):
        c = arr("c=quantile(reshape([1 2 3 10 20 30],3,1,2),"
                "0.5);")
        self.assertEqual(c.shape, (1, 1, 2))
        np.testing.assert_allclose(c.ravel(), [2., 20.])

    def test_cov_scalar_w(self):
        np.testing.assert_allclose(arr("c=cov(10,0);"), [[0.]])
        np.testing.assert_allclose(
            arr("c=cov([10],1,'omitrows');"), [[0.]])

    def test_skewness_dim_singleton(self):
        c = arr("c=skewness([1;2],1,2);")
        self.assertEqual(c.shape, (2, 1))
        self.assertTrue(np.isnan(c).all())
        c = arr("c=skewness([1 2],1,3);")
        self.assertEqual(c.shape, (1, 2))
        self.assertTrue(np.isnan(c).all())

    def test_single_nonfinite_and_complex_mean(self):
        self.assertTrue(np.isnan(arr("c=std([NaN],0);")[0, 0]))
        self.assertTrue(np.isnan(arr("c=var([Inf],0);")[0, 0]))
        env = run("[c,m]=var([Inf+1i 2-2i]);")
        self.assertEqual(env["m"][0, 0], complex(np.inf, -0.5))

    def test_rms_trailing_singleton(self):
        c = arr("c=rms(reshape([3 4 0 0],2,1,2),[2 3]);")
        self.assertEqual(c.shape, (2, 1))
        np.testing.assert_allclose(
            c, [[np.sqrt(4.5)], [np.sqrt(8.)]])
        c = arr("c=rms(reshape([3 4],1,1,2),'all');")
        self.assertEqual(c.shape, (1, 1))


if __name__ == "__main__":
    unittest.main()
