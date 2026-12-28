#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 302 guard: FFT/spectral family.

Witness: fuzz302_scratch.py -- seeds 302302/2718/42 vs
NumPy/SciPy adapted to the documented MathWorks contract;
222 mismatches / 6,884 elements before ext_fuzz302, 201 /
6,884 after (the one documented core name added there:
fftw).  The catalogued defects D1-D3 in fuzz302-fa.md were
closed in step 305 (ext_compat305.py); the scratch then
reads 0 / 6,884 and the former expectedFailure pins below
are plain tests.
"""
import os
import sys
import unittest

import numpy as np
from scipy.fft import dct as sp_dct
from scipy.signal import hilbert as sp_hilbert

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import mr  # noqa: E402


def env(src):
    return mr.run_source(src).env


def val(src, var="x"):
    return np.asarray(env(src)[var], dtype=complex)


class TestFftGreen302(unittest.TestCase):
    def test_fftw_new_name(self):
        # planner: default, set returns previous, restore
        self.assertEqual(env("x=fftw('planner');")["x"], "estimate")
        self.assertEqual(
            env("x=fftw('planner','measure');")["x"], "estimate")
        self.assertEqual(env("x=fftw('planner');")["x"], "measure")
        self.assertEqual(
            env("x=fftw('planner','estimate');")["x"], "measure")
        # wisdom: empty until set, set/clear return previous
        env("fftw('dwisdom',[]); fftw('swisdom',[]);")
        self.assertEqual(env("x=fftw('dwisdom');")["x"], "")
        self.assertEqual(env("x=fftw('dwisdom','abc');")["x"], "")
        self.assertEqual(env("x=fftw('dwisdom');")["x"], "abc")
        self.assertEqual(env("x=fftw('dwisdom',[]);")["x"], "abc")
        self.assertEqual(env("x=fftw('swisdom','s1');")["x"], "")
        self.assertEqual(env("x=fftw('swisdom',[]);")["x"], "s1")
        for bad in ("x=fftw('bogus');", "x=fftw('planner','bogus');",
                    "x=fftw('dwisdom',5);", "x=fftw();"):
            with self.assertRaises(Exception):
                env(bad)

    def test_exact_existing_families(self):
        # fft/ifft: pad, truncate, dim, symmetric half spectrum
        np.testing.assert_allclose(
            val("x=fft([1 2 3],5);"), np.fft.fft([1, 2, 3], 5)[None])
        np.testing.assert_allclose(
            val("x=fft([1 2;3 4],[],2);"),
            np.fft.fft([[1, 2], [3, 4]], axis=1))
        np.testing.assert_allclose(
            val("x=ifft([10 -2+2i -2 0],'symmetric');"),
            [[1, 2, 3, 4]], atol=1e-12)
        np.testing.assert_allclose(
            val("x=isreal(ifft([10 -2+2i -2 -2-2i],'symmetric'));"),
            [[1]])
        np.testing.assert_allclose(
            val("x=fft2([1 2;3 4],3,5);"),
            np.fft.fft2([[1, 2], [3, 4]], s=(3, 5)))
        np.testing.assert_allclose(
            val("x=fftn([1 2;3 4],[2 2 3]);"),
            np.fft.fftn(np.array([[1., 2], [3, 4]])[:, :, None],
                        s=(2, 2, 3)))
        np.testing.assert_allclose(
            val("x=fftshift([1 2 3 4 5]);"), [[4, 5, 1, 2, 3]])
        np.testing.assert_allclose(
            val("x=ifftshift([1 2 3 4 5]);"), [[3, 4, 5, 1, 2]])
        # dct types vs SciPy unitary
        for typ in (1, 2, 3, 4):
            np.testing.assert_allclose(
                val(f"x=dct([1 2 3],'Type',{typ});"),
                sp_dct([1., 2, 3], type=typ, norm="ortho")[None])
        np.testing.assert_allclose(
            val("x=czt([1 2 3]);"), np.fft.fft([1, 2, 3])[None])
        np.testing.assert_allclose(
            val("x=goertzel([1 2 3 4],[1 3]);"), [[10, -2]])
        np.testing.assert_allclose(
            val("x=hilbert([1 2 3 4]);"),
            sp_hilbert([1., 2, 3, 4])[None])
        np.testing.assert_allclose(
            val("x=nextpow2([0 0.3 3 1000]);"), [[0, -1, 2, 10]])
        with self.assertRaises(Exception):
            env("x=fft([1 2 3],-1);")
        with self.assertRaises(Exception):
            env("x=fftn([1 2;3 4],[3]);")


class TestCoreDefects302(unittest.TestCase):
    def test_d1_dct_empty_placeholders_with_type(self):
        # documented [] placeholders for n and dim with 'Type'
        np.testing.assert_allclose(
            val("x=dct([1 2 3],[],[],'Type',3);"),
            sp_dct([1., 2, 3], type=3, norm="ortho")[None])
        np.testing.assert_allclose(
            val("x=dct([1 2 3],5,[],'Type',4);"),
            sp_dct([1., 2, 3], type=4, n=5, norm="ortho")[None])

    def test_d2_hilbert_row_with_n_orientation(self):
        # row input with n keeps row orientation
        got = val("x=hilbert([1 2 3 4],6);")
        self.assertEqual(got.shape, (1, 6))
        np.testing.assert_allclose(
            got, sp_hilbert([1., 2, 3, 4], 6)[None])

    def test_d3_goertzel_noninteger_index(self):
        # indices must be integers from 1 to N
        with self.assertRaises(Exception):
            env("x=goertzel([1 2 3],1.5);")


if __name__ == "__main__":
    unittest.main()
