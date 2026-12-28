#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 250 guard: signal family.

Witness: fuzz250_scratch.py -- 9,129 seeded cases
(seeds 250250/2718/42) vs independent Welch/hilbert/
lstsq/moving-window references + documented MathWorks
contract, 3,156 mismatches, all catalogued D1-D9 in
ext_fuzz250.py (no name was undefined and ext_fuzz250
cannot override existing names, so counts before/after
are identical; coordinator closes via ext_compat250 or
mr.py/ext_phase304/ext_phase306).
TestSignalGreen pins exact behaviour;
TestCoreDefects250 encodes the documented behaviour per
defect class; all closed by ext_compat250 (coordinator).
Note: D7 Nyquist value corrected to 0.25 -- the lane's
0.5 contradicted its own welch_ref (folded DFT bin 2 is
-4, |.|^2/(8*8)=0.25, Nyquist bin not doubled)."""
import unittest

import numpy as np
from scipy import signal

import mr


def val(src, var="x"):
    return np.asarray(mr.run_source(src).env[var])


class TestSignalGreen(unittest.TestCase):
    def test_periodogram_pwelch_basic(self):
        # rect window, fs=4: |DFT([1 1 1 1])|^2/(4*4), DC only
        np.testing.assert_allclose(
            val("[p,f]=periodogram([1;1;1;1],[],4,4);x=[p f];"),
            [[1, 0], [0, 1], [0, 2]], atol=1e-12)
        # power scale 1/sum(w)^2
        np.testing.assert_allclose(
            val("[p,f]=periodogram([1;1;1;1],[],4,4,'power');"
                "x=p;"), [[1], [0], [0]], atol=1e-12)
        x = np.random.default_rng(7).normal(size=256)
        lit = "[" + ";".join(f"{v:.17g}" for v in x) + "]"
        win = 0.54 - 0.46 * np.cos(2 * np.pi * np.arange(64) / 64)
        spec = np.array([np.fft.fft(x[i:i + 64] * win, n=128)
                         for i in range(0, 193, 32)]).T
        p = (np.abs(spec[:65]) ** 2
             / (100 * np.sum(win ** 2))).mean(axis=1)
        p[1:-1] *= 2
        np.testing.assert_allclose(
            val(f"[p,f]=pwelch({lit},64,32,128,100);x=p;")
            .ravel(), p, rtol=1e-10, atol=1e-12)

    def test_hilbert_detrend_smooth_outlier(self):
        z = signal.hilbert([1.0, 2, 3, 4])
        np.testing.assert_allclose(
            val("x=hilbert([1;2;3;4]);").ravel(), z, atol=1e-12)
        np.testing.assert_allclose(
            val("x=detrend([1;3;5;7]);").ravel(),
            [0, 0, 0, 0], atol=1e-12)
        np.testing.assert_allclose(
            val("x=smoothdata([4 8 6 -1 -2 -3 -1 3 4 5],"
                "'movmean',3);").ravel(),
            [6, 6, 13 / 3, 1, -2, -2, -1 / 3, 2, 4, 4.5],
            atol=1e-12)
        np.testing.assert_allclose(
            val("x=double(isoutlier([57 59 60 100 59 58 57 58 "
                "300 61 62 60 62 58 57]));").ravel(),
            [0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0],
            atol=0)
        np.testing.assert_allclose(
            val("x=filloutliers([57 59 60 100 59 58 57 58 300 "
                "61 62 60 62 58 57],'linear');").ravel(),
            [57, 59, 60, 59.5, 59, 58, 57, 58, 59.5, 61, 62,
             60, 62, 58, 57], atol=1e-12)


class TestCoreDefects250(unittest.TestCase):
    def test_d1_cpsd_hamming_no_detrend(self):
        # ones: DC = sum(hamming64)^2/(100*sum(hamming64.^2))
        ham = 0.54 - 0.46 * np.cos(2 * np.pi * np.arange(64) / 64)
        exp = ham.sum() ** 2 / (100 * np.sum(ham ** 2))
        got = val("[p,f]=cpsd(ones(256,1),ones(256,1),64,32,"
                  "128,100);x=p(1);")
        self.assertAlmostEqual(float(np.real(got.ravel()[0])),
                               exp, places=10)

    def test_d2_cpsd_mscohere_defaults(self):
        got = val("[p,f]=cpsd(ones(256,1),ones(256,1));"
                  "x=f(end);")
        self.assertAlmostEqual(float(got.ravel()[0]), np.pi,
                               places=10)
        got = val("[c,f]=mscohere(ones(256,1),ones(256,1));"
                  "x=c(1);")
        self.assertAlmostEqual(float(got.ravel()[0]), 1.0,
                               places=10)

    def test_d3_cpsd_forms(self):
        val("[p,f]=cpsd(ones(256,1),ones(256,1),[],[],[],100);"
            "x=p;")
        got = val("[p,f]=cpsd(ones(256,1),ones(256,1),64,32,"
                  "128,100,'twosided');x=length(p);")
        self.assertEqual(float(got.ravel()[0]), 128)

    def test_d4_envelope_documented(self):
        xx = np.array([11.0, 12, 13, 14])
        exp = 12.5 + np.abs(signal.hilbert(xx - 12.5))
        np.testing.assert_allclose(
            val("x=envelope([1;2;3;4]+10);").ravel(), exp,
            atol=1e-10)
        val("[up,lo]=envelope([1;2;3;4],40,'rms');x=up;")

    def test_d5_hilbert_forms(self):
        np.testing.assert_allclose(
            val("x=hilbert([1;2;3;4],8);").ravel(),
            signal.hilbert([1.0, 2, 3, 4], N=8), atol=1e-10)
        np.testing.assert_allclose(
            val("x=hilbert([1 2;3 4]);"),
            signal.hilbert(np.array([[1.0, 2], [3, 4]]), axis=0),
            atol=1e-10)

    def test_d6_frequency_vector(self):
        # two-sided at f=[0 1], fs=4, rect window:
        # |sum x|^2/(4*4)=100/16; |1-2i-3+4i|^2/16=8/16
        np.testing.assert_allclose(
            val("[p,f]=periodogram([1;2;3;4],[],[0 1],4);"
                "x=p';").ravel(), [6.25, 0.5], atol=1e-10)

    def test_d7_nfft_wrap(self):
        np.testing.assert_allclose(
            val("[p,f]=periodogram([1;2;3;4;5;6;7;8],[],4,8);"
                "x=p';").ravel(), [20.25, 1.0, 0.25], atol=1e-10)

    def test_d8_reassigned_and_ci(self):
        val("[p,f]=periodogram([1;2;3;4],[],256,4,"
            "'reassigned');x=p;")
        val("[p,f,c]=pwelch(ones(256,1),64,32,128,100);x=c;")

    def test_d9_detrend_degree0_breakpoints(self):
        np.testing.assert_allclose(
            val("x=detrend([0;0;10;10],0,3);").ravel(),
            [-5, -5, 5, 5], atol=1e-10)


if __name__ == "__main__":
    unittest.main()
