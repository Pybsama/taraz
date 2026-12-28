#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for normalize (Plan-2 step 181, Lane 1).

MathWorks contract (normalize page, R2023a), scope implemented:
- N = normalize(A): vectorwise z-score (mean 0, sample std 1);
  vector whole, matrix per column, ND first nonsingleton dim.
- normalize(A,dim): operate along dim (any positive integer).
- Methods: 'zscore' (type 'std' default | 'robust' = median /
  unscaled MAD), 'norm' (type p positive scalar, default 2, or
  Inf; scale by p-norm along dim), 'scale' (type 'std' default
  | 'mad' | 'first' | 'iqr' | numeric array), 'range' (type
  [a b], default [0 1]; constant slice -> lower bound a),
  'center' (type 'mean' default | 'median' | numeric array),
  'medianiqr' (median / MATLAB IQR).
- 'center' and 'scale' together, either order, types optional;
  numeric center/scale arrays reuse a previous [N,C,S].
- [N,C,S]: C,S arrays with N = (A - C) ./ S, size of A with the
  operating dimension reduced to 1.  [N,C] second output is C.
- NaN ignored in statistics, NaN stays NaN.  Complex supported
  where the formula extends (zscore std, norm, scale std/first/
  numeric, center mean/numeric); median/MAD/IQR/range complex
  rejected by name.  'DataVariables'/'ReplaceValues' are
  table-only and rejected by name; table input rejected by name.
- Taraz legacy extensions kept: 'robust' (median / 1.4826*MAD),
  'minmax', 'maxabs', 'l1', 'l2', 'iqr' (NumPy-percentile IQR),
  'mad', 'softmax' (single output only), 'Dim'/'Range' pairs.

Reference values below are computed with plain NumPy from the
documented formulas (MATLAB IQR via plotting positions
pos = clip(p*n - 0.5, 0, n-1), as prctile), never Taraz-vs-Taraz,
except the C,S reuse identity which is the documented contract.

Before this step: dim argument, 'range' bounds, method types
and the third output all errored (arity was (-1, 2) and the
second output was a Taraz-only info struct).
"""
import unittest

import numpy as np

from mr import EvalError, run_source


def env(src):
    return run_source(src).env


def val(src):
    return env(src)["y"]


def matlab_iqr(v):
    xs = np.sort(np.asarray(v, float))
    n = xs.size

    def q(p):
        pos = min(max(p * n - 0.5, 0.0), n - 1)
        lo = int(np.floor(pos))
        hi = min(lo + 1, n - 1)
        return xs[lo] + (pos - lo) * (xs[hi] - xs[lo])

    return q(0.75) - q(0.25)


class TestNormalize181(unittest.TestCase):
    def test_default_zscore_vector_and_matrix(self):
        y = val("y = normalize(1:5);")
        x = np.arange(1.0, 6.0)
        self.assertTrue(np.allclose(
            y, [(x - x.mean()) / x.std(ddof=1)]))
        # MathWorks example values
        self.assertTrue(np.allclose(
            y, [[-1.2649, -0.6325, 0, 0.6325, 1.2649]], atol=1e-4))
        B = np.array([[8, 1, 6], [3, 5, 7], [4, 9, 2]], float)
        y = val("y = normalize([8 1 6; 3 5 7; 4 9 2]);")
        ref = (B - B.mean(0)) / B.std(0, ddof=1)
        self.assertTrue(np.allclose(y, ref))

    def test_dim_argument(self):
        B = np.array([[8, 1, 6], [3, 5, 7], [4, 9, 2]], float)
        y = val("y = normalize([8 1 6; 3 5 7; 4 9 2], 2);")
        ref = (B - B.mean(1, keepdims=True)) \
            / B.std(1, ddof=1, keepdims=True)
        self.assertTrue(np.allclose(y, ref))
        # dim past ndims: singleton slices, std 0 -> NaN, C = A
        e = env("[n, c, s] = normalize([1 2; 3 4], 3);")
        self.assertTrue(np.all(np.isnan(e["n"])))
        self.assertTrue(np.allclose(
            np.asarray(e["c"]).ravel(), [1, 2, 3, 4]))
        self.assertTrue(np.allclose(
            np.asarray(e["s"]).ravel(), [0, 0, 0, 0]))

    def test_range_bounds_and_constant(self):
        y = val("y = normalize([2; 4; 6], 'range');")
        self.assertTrue(np.allclose(y, [[0], [0.5], [1]]))
        y = val("y = normalize([2; 4; 6], 'range', [-1 1]);")
        self.assertTrue(np.allclose(y, [[-1], [0], [1]]))
        y = val("y = normalize([1 10; 2 20; 3 30], 2,"
                " 'range', [10 20]);")
        self.assertTrue(np.allclose(
            y, [[10, 20], [10, 20], [10, 20]]))
        # constant slice -> lower bound (MathWorks rescaling)
        y = val("y = normalize([5; 5; 5], 'range', [-1 1]);")
        self.assertTrue(np.allclose(y, [[-1], [-1], [-1]]))
        e = env("[n, c, s] = normalize([2; 4; 6], 'range',"
                " [-1 1]);")
        # S = (6-2)/(1-(-1)) = 2, C = 2 - (-1)*2 = 4
        self.assertTrue(np.allclose(e["c"], [[4]]))
        self.assertTrue(np.allclose(e["s"], [[2]]))
        A = np.array([[2.0], [4.0], [6.0]])
        self.assertTrue(np.allclose(
            e["n"], (A - e["c"]) / e["s"]))

    def test_norm_method_and_types(self):
        y = val("y = normalize([3; -4], 'norm');")
        self.assertTrue(np.allclose(y, [[0.6], [-0.8]]))
        self.assertAlmostEqual(float(np.linalg.norm(y)), 1.0)
        y = val("y = normalize(1:5, 'norm', 1);")
        self.assertTrue(np.allclose(
            y, [np.arange(1.0, 6.0) / 15.0]))
        y = val("y = normalize([3 -4; 6 8], 2, 'norm', Inf);")
        self.assertTrue(np.allclose(
            y, [[0.75, -1], [0.75, 1]]))
        x = np.array([1.0, -2.0, 3.0])
        y = val("y = normalize([1 -2 3], 'norm', 3);")
        self.assertTrue(np.allclose(
            y, [x / np.sum(np.abs(x) ** 3) ** (1 / 3)]))
        # complex, MathWorks Inf-norm example shape: max |N| = 1
        y = val("y = normalize(complex([1;2;3;4],"
                " [2;-2;7;-7]), 'norm', Inf);")
        z = np.array([1 + 2j, 2 - 2j, 3 + 7j, 4 - 7j])
        self.assertTrue(np.allclose(y.ravel(),
                                    z / np.max(np.abs(z))))

    def test_scale_types(self):
        x = np.array([1.0, 2.0, 3.0, 4.0, 100.0])
        y = val("y = normalize([1;2;3;4;100], 'scale');")
        self.assertTrue(np.allclose(
            y.ravel(), x / x.std(ddof=1)))
        med = np.median(x)
        mad = np.median(np.abs(x - med))
        y = val("y = normalize([1;2;3;4;100], 'scale', 'mad');")
        self.assertTrue(np.allclose(y.ravel(), x / mad))
        y = val("y = normalize([2; 4; 6], 'scale', 'first');")
        self.assertTrue(np.allclose(y, [[1], [2], [3]]))
        v = np.array([1.0, 2.0, 3.0, 4.0])
        y = val("y = normalize([1;2;3;4], 'scale', 'iqr');")
        self.assertTrue(np.allclose(
            y.ravel(), v / matlab_iqr(v)))   # MATLAB IQR = 2
        y = val("y = normalize([2; 4], 'scale', 2);")
        self.assertTrue(np.allclose(y, [[1], [2]]))
        y = val("y = normalize([1 10; 2 20], 'scale', [1 10]);")
        self.assertTrue(np.allclose(y, [[1, 1], [2, 2]]))

    def test_center_types_and_combined(self):
        y = val("y = normalize(1:5, 'center', 'mean');")
        self.assertTrue(np.allclose(y, [[-2, -1, 0, 1, 2]]))
        y = val("y = normalize([1; 2; 100], 'center', 'median');")
        self.assertTrue(np.allclose(y, [[-1], [0], [98]]))
        y = val("y = normalize([1; 2; 3], 'center', 10);")
        self.assertTrue(np.allclose(y, [[-9], [-8], [-7]]))
        x = np.array([1.0, 2.0, 3.0, 4.0, 100.0])
        med = np.median(x)
        mad = np.median(np.abs(x - med))
        y = val("y = normalize([1;2;3;4;100], 'center',"
                " 'median', 'scale', 'mad');")
        self.assertTrue(np.allclose(y.ravel(), (x - med) / mad))
        # reversed order, and omitted types default mean/std
        y = val("y = normalize([1;2;3;4;100], 'scale', 'mad',"
                " 'center', 'median');")
        self.assertTrue(np.allclose(y.ravel(), (x - med) / mad))
        y = val("y = normalize([1;2;3], 'center', 'scale');")
        self.assertTrue(np.allclose(y, [[-1], [0], [1]]))

    def test_zscore_robust_and_medianiqr(self):
        x = np.array([1.0, 2.0, 3.0, 4.0, 100.0])
        med = np.median(x)
        mad = np.median(np.abs(x - med))      # unscaled
        y = val("y = normalize([1;2;3;4;100], 'zscore',"
                " 'robust');")
        self.assertTrue(np.allclose(y.ravel(), (x - med) / mad))
        v = np.array([1.0, 2.0, 3.0, 4.0])
        y = val("y = normalize([1;2;3;4], 'medianiqr');")
        self.assertTrue(np.allclose(
            y.ravel(),
            (v - np.median(v)) / matlab_iqr(v)))
        y = val("y = normalize([1;2;3], 'zscore', 'std');")
        self.assertTrue(np.allclose(y, [[-1], [0], [1]]))

    def test_outputs_c_s_shapes_identity_reuse(self):
        A = np.array([[1.0, 10.0], [2.0, 20.0], [3.0, 30.0]])
        e = env("[n, c, s] = normalize([1 10; 2 20; 3 30]);")
        self.assertEqual(e["c"].shape, (1, 2))
        self.assertEqual(e["s"].shape, (1, 2))
        self.assertTrue(np.allclose(e["c"], [[2, 20]]))
        self.assertTrue(np.allclose(e["s"], [[1, 10]]))
        self.assertTrue(np.allclose(
            e["n"], (A - e["c"]) / e["s"]))
        e = env("[n, c, s] = normalize([1 10; 2 20; 3 30], 2);")
        self.assertEqual(e["c"].shape, (3, 1))
        self.assertTrue(np.allclose(
            e["n"], (A - e["c"]) / e["s"]))
        # [N, C]: second output is the numeric C, not a struct
        e = env("[n, c] = normalize([1; 2; 3]);")
        self.assertTrue(np.allclose(e["c"], [[2]]))
        # reuse on new data (documented contract)
        e = env("[n1, c, s] = normalize([1 10; 2 20; 3 30]);"
                "n2 = normalize([4 40; 5 50], 'center', c,"
                " 'scale', s);")
        self.assertTrue(np.allclose(
            e["n2"], [[2, 2], [3, 3]]))

    def test_nan_ignored_and_preserved(self):
        y = val("y = normalize([1; NaN; 3]);")
        ref = np.array([1.0, np.nan, 3.0])
        want = (ref - 2.0) / np.sqrt(2.0)
        self.assertTrue(np.allclose(y.ravel(), want,
                                    equal_nan=True))
        e = env("[n, c, s] = normalize([NaN 1; NaN 2; NaN 3]);")
        self.assertTrue(np.all(np.isnan(e["n"][:, 0])))
        self.assertTrue(np.isnan(e["c"][0, 0]))
        self.assertTrue(np.allclose(e["n"][:, 1], [-1, 0, 1]))

    def test_constant_and_empty(self):
        # documented formula: (x - mean) / std with std 0
        y = val("y = normalize([5; 5; 5]);")
        self.assertTrue(np.all(np.isnan(y)))
        y = val("y = normalize([]);")
        self.assertEqual(y.size, 0)

    def test_legacy_extensions_kept(self):
        x = np.array([1.0, 2.0, 3.0, 4.0, 100.0])
        y = val("y = normalize([1;2;3;4;100], 'robust');")
        self.assertTrue(np.allclose(
            y.ravel(), (x - 3.0) / (1.4826 * 1.0)))
        y = val("y = normalize([1; 1; 1], 'softmax');")
        self.assertTrue(np.allclose(y.ravel(), [1 / 3] * 3))
        y = val("y = normalize([1 2 3; 10 20 30], 'zscore',"
                " 'Dim', 2);")
        self.assertTrue(np.allclose(
            y, [[-1, 0, 1], [-1, 0, 1]]))
        y = val("y = normalize([2; 4; 6], 'range', 'Range',"
                " [-1 1]);")
        self.assertTrue(np.allclose(y, [[-1], [0], [1]]))
        y = val("y = normalize([3; -4], 'maxabs');")
        self.assertTrue(np.allclose(y, [[0.75], [-1]]))
        y = val("y = normalize([3; -4], 'l1');")
        self.assertTrue(np.allclose(y, [[3 / 7], [-4 / 7]]))

    def test_errors(self):
        bad = [
            "y = normalize([1; 2], 'bogus');",
            "y = normalize([1; 2], 'zscore', 'bogus');",
            "y = normalize([1; 2], 'scale', 'bogus');",
            "y = normalize([1; 2], 'center', 'bogus');",
            "y = normalize([1; 2], 'range', [1 0]);",
            "y = normalize([1; 2], 'range', [0 1 2]);",
            "y = normalize([1; 2], 'range', [0 Inf]);",
            "y = normalize([1; 2], 'norm', 0);",
            "y = normalize([1; 2], 'norm', -2);",
            "y = normalize([1; 2], 0);",
            "y = normalize([1; 2], 1.5);",
            "y = normalize([1; 2], [1 2]);",
            "y = normalize([1; 2], 'norm', 'center');",
            "y = normalize([1; 2], 'center', 'mean',"
            " 'center', 'median');",
            "y = normalize([1; 2], 'DataVariables', 1);",
            "y = normalize([1; 2], 'ReplaceValues', false);",
            "y = normalize([1; 2], 'bogus', 1);",
            "[n, c, s] = normalize([1; 2], 'softmax');",
            "y = normalize(complex([1;2],[1;1]), 'range');",
            "y = normalize('abc');",
            "y = normalize();",
        ]
        for src in bad:
            with self.assertRaises(EvalError, msg=src):
                env(src)


if __name__ == "__main__":
    unittest.main()
