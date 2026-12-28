#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 305 guard (Lane 1): FFT-family defects D1-D3 from
fuzz302-fa.md, closed in ext_compat305.py.

Witness: fuzz302_scratch.py (seeds 302302/2718/42 vs
NumPy/SciPy adapted to the documented MathWorks contract)
read 201 mismatches / 6,884 elements before ext_compat305
(D1 87 + D2 111 + D3 3) and 0 / 6,884 after.  References
here are independent: SciPy dct/idct (norm='ortho') and
scipy.signal.hilbert, and the closed-form DFT bin
sum_k x(k) exp(-2i pi (i-1)(k-1)/N) for goertzel.
"""
import os
import sys
import unittest

import numpy as np
from scipy.fft import dct as sp_dct, idct as sp_idct
from scipy.signal import hilbert as sp_hilbert

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import mr  # noqa: E402


def env(src):
    return mr.run_source(src).env


def val(src, var="x"):
    return np.asarray(env(src)[var], dtype=complex)


class TestD1DctEmptyPlaceholders(unittest.TestCase):
    def test_both_empty_with_type(self):
        for typ in (1, 2, 3, 4):
            np.testing.assert_allclose(
                val(f"x=dct([1 2 3],[],[],'Type',{typ});"),
                sp_dct([1., 2, 3], type=typ, norm="ortho")[None])
            np.testing.assert_allclose(
                val(f"x=idct([1 2 3],[],[],'Type',{typ});"),
                sp_idct([1., 2, 3], type=typ, norm="ortho")[None])

    def test_n_given_dim_empty_with_type(self):
        # pad (n > length) and truncate (n < length)
        np.testing.assert_allclose(
            val("x=dct([1 2 3],5,[],'Type',4);"),
            sp_dct([1., 2, 3], type=4, n=5, norm="ortho")[None])
        np.testing.assert_allclose(
            val("x=dct([1 2 3 4],2,[],'Type',1);"),
            sp_dct([1., 2, 3, 4], type=1, n=2, norm="ortho")[None])
        np.testing.assert_allclose(
            val("x=idct([1 2 3],6,[],'Type',3);"),
            sp_idct([1., 2, 3], type=3, n=6, norm="ortho")[None])

    def test_empty_placeholders_without_type(self):
        np.testing.assert_allclose(
            val("x=dct([1 2 3],[],[]);"),
            sp_dct([1., 2, 3], type=2, norm="ortho")[None])
        np.testing.assert_allclose(
            val("x=dct([1 2 3],5,[]);"),
            sp_dct([1., 2, 3], type=2, n=5, norm="ortho")[None])
        np.testing.assert_allclose(
            val("x=idct([1;2;3],[],[]);"),
            sp_idct([1., 2, 3], type=2, norm="ortho")[:, None])

    def test_matrix_default_dim_with_placeholders(self):
        # default dim is the first nonsingleton: columns here
        a = np.array([[1., 2], [3, 4], [5, 6]])
        np.testing.assert_allclose(
            val("x=dct([1 2;3 4;5 6],[],[],'Type',3);"),
            sp_dct(a, type=3, norm="ortho", axis=0))
        np.testing.assert_allclose(
            val("x=dct([1 2;3 4;5 6],4,[],'Type',2);"),
            sp_dct(a, type=2, n=4, norm="ortho", axis=0))

    def test_n_empty_dim_given_still_works(self):
        a = np.array([[1., 2], [3, 4], [5, 6]])
        np.testing.assert_allclose(
            val("x=dct([1 2;3 4;5 6],[],2,'Type',3);"),
            sp_dct(a, type=3, norm="ortho", axis=1))

    def test_bad_option_still_errors(self):
        for bad in ("x=dct([1 2 3],[],[],'Bogus',3);",
                    "x=dct([1 2 3],[],[],'Type',5);",
                    "x=dct([1 2 3],0,[],'Type',3);",
                    "x=idct([1 2 3],[],[],'Type');"):
            with self.assertRaises(Exception):
                env(bad)


class TestD2HilbertOrientation(unittest.TestCase):
    def test_row_with_n_pad_and_truncate(self):
        got = val("x=hilbert([1 2 3 4],6);")
        self.assertEqual(got.shape, (1, 6))
        np.testing.assert_allclose(
            got, sp_hilbert([1., 2, 3, 4], 6)[None])
        got = val("x=hilbert([1 2 3 4],3);")
        self.assertEqual(got.shape, (1, 3))
        np.testing.assert_allclose(
            got, sp_hilbert([1., 2, 3, 4], 3)[None])

    def test_row_without_n_and_column_with_n(self):
        got = val("x=hilbert([1 2 3 4]);")
        self.assertEqual(got.shape, (1, 4))
        np.testing.assert_allclose(
            got, sp_hilbert([1., 2, 3, 4])[None])
        got = val("x=hilbert([1;2;3;4],6);")
        self.assertEqual(got.shape, (6, 1))
        np.testing.assert_allclose(
            got, sp_hilbert([1., 2, 3, 4], 6)[:, None])

    def test_matrix_with_n_columns(self):
        a = np.array([[1., 2], [3, 4], [5, 6], [7, 8]])
        got = val("x=hilbert([1 2;3 4;5 6;7 8],6);")
        self.assertEqual(got.shape, (6, 2))
        np.testing.assert_allclose(got, sp_hilbert(a, 6, axis=0))

    def test_bad_n_still_errors(self):
        for bad in ("x=hilbert([1 2 3 4],0);",
                    "x=hilbert([1 2 3 4],2.5);",
                    "x=hilbert([1 2 3 4],-2);"):
            with self.assertRaises(Exception):
                env(bad)


class TestD3GoertzelIndex(unittest.TestCase):
    @staticmethod
    def bin_ref(x, i):
        x = np.asarray(x, dtype=complex)
        n = len(x)
        return np.sum(x * np.exp(-2j * np.pi * (i - 1)
                                 * np.arange(n) / n))

    def test_valid_bins(self):
        x = [1., 2, 3, 4]
        for i in (1, 2, 3, 4):
            np.testing.assert_allclose(
                val(f"x=goertzel([1 2 3 4],{i});"),
                [[self.bin_ref(x, i)]], atol=1e-12)
        np.testing.assert_allclose(
            val("x=goertzel([1 2 3 4],[1 3]);"),
            [[self.bin_ref(x, 1), self.bin_ref(x, 3)]],
            atol=1e-12)

    def test_fractional_index_errors(self):
        for bad in ("x=goertzel([1 2 3],1.5);",
                    "x=goertzel([1 2 3],[1 2.5]);",
                    "x=goertzel([1 2;3 4],1.5,2);"):
            with self.assertRaises(mr.EvalError):
                env(bad)

    def test_zero_and_out_of_range_still_error(self):
        for bad in ("x=goertzel([1 2 3],0);",
                    "x=goertzel([1 2 3],4);",
                    "x=goertzel([1 2 3],-1);"):
            with self.assertRaises(Exception):
                env(bad)


if __name__ == "__main__":
    unittest.main()
