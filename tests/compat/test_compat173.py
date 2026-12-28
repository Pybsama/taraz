#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for histcounts bin indices + Normalization/BinLimits/
BinMethod/NumBins (Plan-2 step 173, Lane 1).

MathWorks contract (histcounts page):
- [N,edges,bin]: bin has the same size as X; bin(k) is the bin
  index of X(k), 0 when X(k) belongs to no bin (NaN, outside the
  edges/limits).  nnz(bin==k) == N(k) under 'count'.
- 'Normalization': count c_i; probability c_i/N; percentage
  100*c_i/N; countdensity c_i/w_i; pdf c_i/(N*w_i); cumcount
  cumsum(c); cdf cumsum(c)/N, where N = numel(X) INCLUDING NaN
  and out-of-bin values, w_i = bin width.
- 'BinLimits',[lo hi]: only values in [lo,hi] are binned; with
  nbins the edges span [lo,hi]; with 'BinWidth' they start at lo.
- 'BinMethod': 'sturges' ceil(1+log2(numel(X))) bins, 'sqrt'
  ceil(sqrt(numel(X))) bins, 'integers' unit-width bins centred
  on integers (edges halfway between integers), 'scott' width
  3.5*std(X)*numel(X)^(-1/3), 'fd' width
  2*iqr(X)*numel(X)^(-1/3).  MATLAB then nudges edges to nice
  numbers, so scott/fd are checked against the documented width
  formula and an independent NumPy digitize, not exact edges.
- 'NumBins' is the name-value form of the nbins argument.

Before this step the third output was the bin CENTRES row (the
step-169 future flag), and Normalization/BinLimits/BinMethod/
NumBins were all rejected as unknown options.
"""
import math
import unittest

import numpy as np

from mr import EvalError, run_source


def env(src):
    return run_source(src).env


class TestHistcounts173(unittest.TestCase):
    def test_bin_indices_explicit_edges(self):
        e = env("[n, ed, b] = histcounts([1 2 3 10 NaN -1],"
                " [0 2 4]);")
        self.assertTrue(np.allclose(e["n"], [[1, 2]]))
        self.assertTrue(np.allclose(e["b"], [[1, 2, 2, 0, 0, 0]]))
        # independent reference: numpy digitize, right-open bins
        x = np.array([1., 2, 3, 10, np.nan, -1])
        ref = np.digitize(x, [0, 2, 4])  # 4 == past last edge
        ref = np.where((ref >= 1) & (ref <= 2), ref, 0)
        ref[2] = 2
        self.assertTrue(np.allclose(e["b"][0], ref))

    def test_bin_same_shape_as_matrix_input(self):
        e = env("[n, ed, b] = histcounts([1 10; 3 4], [0 2 4]);")
        self.assertEqual(e["b"].shape, (2, 2))
        self.assertTrue(np.allclose(e["b"], [[1, 0], [2, 2]]))
        self.assertTrue(np.allclose(e["n"], [[1, 2]]))

    def test_bin_right_edge_and_inf_edges(self):
        e = env("[n, ed, b] = histcounts([4 inf -inf 0],"
                " [-inf 0 4 inf]);")
        self.assertTrue(np.allclose(e["b"], [[3, 3, 1, 2]]))
        self.assertTrue(np.allclose(e["n"], [[1, 1, 2]]))
        # without Inf edges, Inf belongs to no bin
        e = env("[n, ed, b] = histcounts([1 inf], [0 2]);")
        self.assertTrue(np.allclose(e["b"], [[1, 0]]))

    def test_bin_with_nbins_and_binwidth(self):
        e = env("[n, ed, b] = histcounts([1 2 3 4], 2);")
        self.assertTrue(np.allclose(e["b"], [[1, 1, 2, 2]]))
        e = env("[n, ed, b] = histcounts([0.5 1.5 2.5],"
                " 'BinWidth', 1);")
        self.assertTrue(np.allclose(e["ed"], [[0, 1, 2, 3]]))
        self.assertTrue(np.allclose(e["b"], [[1, 2, 3]]))

    def test_normalization_family(self):
        # counts [1 2] over widths [2 2], N = 5 incl NaN/outside
        x = "[1 2 3 10 NaN]"
        cases = {
            "count": [1, 2],
            "probability": [1 / 5, 2 / 5],
            "percentage": [20, 40],
            "countdensity": [1 / 2, 2 / 2],
            "pdf": [1 / (5 * 2), 2 / (5 * 2)],
            "cumcount": [1, 3],
            "cdf": [1 / 5, 3 / 5],
        }
        for mode, want in cases.items():
            e = env(f"n = histcounts({x}, [0 2 4],"
                    f" 'Normalization', '{mode}');")
            self.assertTrue(np.allclose(e["n"], [want]), mode)

    def test_normalization_unequal_widths_pdf_area(self):
        e = env("n = histcounts([0.5 1.5 2.5 3.5], [0 1 4],"
                " 'Normalization', 'pdf');")
        # counts [1 3], widths [1 3], N=4
        self.assertTrue(np.allclose(e["n"], [[1 / 4, 3 / 12]]))
        self.assertAlmostEqual(float(np.sum(e["n"] * [1, 3])), 1.0)

    def test_binlimits_with_nbins(self):
        e = env("[n, ed, b] = histcounts([0 1 2 3 4], 2,"
                " 'BinLimits', [1 3]);")
        self.assertTrue(np.allclose(e["ed"], [[1, 2, 3]]))
        self.assertTrue(np.allclose(e["n"], [[1, 2]]))
        self.assertTrue(np.allclose(e["b"], [[0, 1, 2, 2, 0]]))

    def test_binlimits_with_binwidth(self):
        e = env("[n, ed, b] = histcounts([0.5 1.5 2.5 3.5],"
                " 'BinWidth', 1, 'BinLimits', [1 3]);")
        self.assertTrue(np.allclose(e["ed"], [[1, 2, 3]]))
        self.assertTrue(np.allclose(e["n"], [[1, 1]]))
        self.assertTrue(np.allclose(e["b"], [[0, 1, 2, 0]]))

    def test_binmethod_integers(self):
        e = env("[n, ed, b] = histcounts([-2 -1 -1 0 2],"
                " 'BinMethod', 'integers');")
        self.assertTrue(np.allclose(
            e["ed"], [[-2.5, -1.5, -0.5, 0.5, 1.5, 2.5]]))
        self.assertTrue(np.allclose(e["n"], [[1, 2, 1, 0, 1]]))
        self.assertTrue(np.allclose(e["b"], [[1, 2, 2, 3, 5]]))

    def test_binmethod_sturges_and_sqrt_counts(self):
        x = " ".join(str(i) for i in range(1, 101))  # numel 100
        e = env(f"[n, ed] = histcounts([{x}],"
                " 'BinMethod', 'sturges');")
        self.assertEqual(e["n"].shape[1],
                         math.ceil(1 + math.log2(100)))  # 8
        e = env(f"[n, ed] = histcounts([{x}],"
                " 'BinMethod', 'sqrt');")
        self.assertEqual(e["n"].shape[1], 10)
        self.assertEqual(float(np.sum(e["n"])), 100.0)

    def test_binmethod_scott_fd_widths(self):
        rng = np.random.default_rng(173)
        x = rng.normal(0, 2, 500)
        vec = "[" + " ".join(repr(float(v)) for v in x) + "]"
        for method, width in (
                ("scott", 3.5 * np.std(x, ddof=1) * 500 ** (-1 / 3)),
                ("fd", 2 * (np.quantile(x, .75, method="hazen")
                            - np.quantile(x, .25, method="hazen"))
                 * 500 ** (-1 / 3))):
            e = env(f"[n, ed, b] = histcounts({vec},"
                    f" 'BinMethod', '{method}');")
            widths = np.diff(e["ed"][0])
            self.assertTrue(np.allclose(widths, width), method)
            # counts agree with independent digitize on the edges
            ref, _ = np.histogram(x, bins=e["ed"][0])
            self.assertTrue(np.allclose(e["n"][0], ref), method)
            self.assertEqual(float(np.sum(e["n"])), 500.0)

    def test_numbins_name_value(self):
        e = env("[n, ed, b] = histcounts([1 2 3 4],"
                " 'NumBins', 2);")
        self.assertTrue(np.allclose(e["n"], [[2, 2]]))
        self.assertTrue(np.allclose(e["b"], [[1, 1, 2, 2]]))

    def test_invalid_options_error(self):
        for src in (
                "n = histcounts([1 2], 'Normalization', 'bogus');",
                "n = histcounts([1 2], 'BinMethod', 'bogus');",
                "n = histcounts([1 2], 'BinLimits', [3 1]);",
                "n = histcounts([1 2], 'BinLimits', [1 1]);",
                "n = histcounts([1 2], 2, 'NumBins', 3);",
                "n = histcounts([1 2], 'NumBins', 0);"):
            with self.assertRaises(EvalError, msg=src):
                env(src)

    def test_histogram_text_form_keeps_centres(self):
        # Taraz's text histogram is not a MATLAB Histogram
        # object; its third output stays the centres row.
        e = env("[n, ed, c] = histogram([1 2 3], 2);")
        self.assertTrue(np.allclose(e["c"], [[1.5, 2.5]]))


if __name__ == "__main__":
    unittest.main()
