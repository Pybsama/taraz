#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 322 guard: signal-processing family.

Witness: fuzz322_scratch.py -- seeds 322322/2718/42 vs
scipy.signal references adapted to the documented MathWorks
contract; 8781 mismatches / 79521 elements before ext_fuzz322,
1881 / 79521 after (the eight missing documented names added
there: fftfilt, interp, intfilt, filtic, dst, idst,
parzenwin, taylorwin, 6900 elements).  Remaining mismatches
are the catalogued core defects D1-D5 in fuzz322-fa.md,
pinned below; closed in step 325 (ext_compat325).
"""
import os
import sys
import unittest

import numpy as np
from scipy import signal as sg

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import mr  # noqa: E402


def env(src):
    return mr.run_source(src).env


def val(src, var="x"):
    return np.asarray(env(src)[var], dtype=complex)


class TestSignalGreen322(unittest.TestCase):
    def test_new_fftfilt(self):
        # overlap-add FIR filtering = truncated convolution
        np.testing.assert_allclose(
            val("x=fftfilt([1 1 -0.5],[1;2;3;4;5]);"),
            [[1], [3], [4.5], [6], [7.5]], atol=1e-12)
        # block length does not change the result; row stays row
        np.testing.assert_allclose(
            val("x=fftfilt([1 1 -0.5],[1 2 3 4 5],2);"),
            [[1, 3, 4.5, 6, 7.5]], atol=1e-12)
        # matrix columns filtered separately
        np.testing.assert_allclose(
            val("x=fftfilt([1 1],[1 10;2 20;3 30]);"),
            [[1, 10], [3, 30], [5, 50]], atol=1e-12)
        for bad in ("x=fftfilt([],[1;2;3]);",
                    "x=fftfilt([1 1],[1;2;3],0);",
                    "x=fftfilt([1 1],[1;2;3],2.5);"):
            with self.assertRaises(Exception):
                env(bad)

    def test_new_interp_intfilt(self):
        # length r*N, DC exact, bandlimited sine tracked
        np.testing.assert_allclose(
            val("x=[length(interp(ones(20,1),3)) "
               "max(abs(interp(ones(20,1),3)-1))];"),
            [[60, 0]], atol=1e-9)
        got = val("t=(0:63)'; x=interp(sin(2*pi*0.05*t+0.3),2);")
        ref = np.sin(2*np.pi*0.05*np.arange(128)/2 + 0.3)
        self.assertLess(np.max(np.abs(got.ravel().real - ref)), 0.05)
        self.assertLess(
            np.max(np.abs(got.ravel().real[16:-16] - ref[16:-16])),
            1e-3)
        # intfilt: length 2*l*r+1, symmetric, DC gain r
        np.testing.assert_allclose(
            val("h=intfilt(3); x=[length(h) sum(h) "
               "max(abs(h-flipud(h)))];"),
            [[25, 3, 0]], atol=1e-9)
        np.testing.assert_allclose(
            val("h=intfilt(2,6,0.8); x=[length(h) sum(h)];"),
            [[25, 2]], atol=1e-9)
        for bad in ("x=interp([1;2;3],2.5);",
                    "x=interp([1;2;3],0);",
                    "x=intfilt(2,4,1.5);"):
            with self.assertRaises(Exception):
                env(bad)

    def test_new_filtic(self):
        # continuation with zi equals filtering the whole signal
        rng = np.random.default_rng(7)
        b = np.array([1.0, 0.5, -0.2]); a = np.array([1.0, -0.4, 0.1])
        xp = rng.standard_normal(10)
        yp = sg.lfilter(b, a, xp)
        xf = rng.standard_normal(15)
        ref = sg.lfilter(b, a, np.concatenate([xp, xf]))[10:]

        def ml(v):
            return "[" + " ".join(repr(float(t)) for t in v) + "]"
        got = val(f"zi=filtic({ml(b)},{ml(a)},{ml(yp[::-1])},"
                  f"{ml(xp[::-1])});"
                  f" x=filter({ml(b)},{ml(a)},{ml(xf)}',zi);")
        np.testing.assert_allclose(got.ravel().real, ref, atol=1e-10)
        # no past x: homogeneous response from past y
        np.testing.assert_allclose(
            val("zi=filtic([1 1],[1 -0.5],3);"
                " x=filter([1 1],[1 -0.5],zeros(3,1),zi);"),
            [[1.5], [0.75], [0.375]], atol=1e-12)
        with self.assertRaises(Exception):
            env("x=filtic([1 1],[0 1],[1;2]);")

    def test_new_dst_idst(self):
        # orthonormal DST-I matrix, own inverse
        k = np.arange(1, 6)
        mtx = np.sqrt(2/6)*np.sin(np.pi*np.outer(k, k)/6)
        x = np.array([1.0, -2, 3, 0.5, 2])
        np.testing.assert_allclose(
            val("x=dst([1;-2;3;0.5;2]);"), (mtx @ x).reshape(-1, 1),
            atol=1e-12)
        np.testing.assert_allclose(
            val("x=idst(dst([1;-2;3;0.5;2]));"), x.reshape(-1, 1),
            atol=1e-12)
        np.testing.assert_allclose(
            val("x=dst([1 -2 3 0.5 2]);"), (mtx @ x).reshape(1, -1),
            atol=1e-12)

    def test_new_windows(self):
        np.testing.assert_allclose(
            val("x=transpose(parzenwin(5));"),
            [sg.windows.parzen(5)], atol=1e-12)
        np.testing.assert_allclose(
            val("x=transpose(parzenwin(16));"),
            [sg.windows.parzen(16)], atol=1e-12)
        np.testing.assert_allclose(
            val("x=transpose(taylorwin(31));"),
            [sg.windows.taylor(31, nbar=4, sll=30, norm=True)],
            atol=1e-12)
        np.testing.assert_allclose(
            val("x=transpose(taylorwin(31,5,-40));"),
            [sg.windows.taylor(31, nbar=5, sll=40, norm=True)],
            atol=1e-12)
        for bad in ("x=parzenwin(0);", "x=taylorwin(10,4,30);"):
            with self.assertRaises(Exception):
                env(bad)

    def test_exact_existing_families(self):
        # butter, freqz, xcorr coeff, pwelch default segment,
        # findpeaks, fir1 odd-order highpass increment
        np.testing.assert_allclose(
            val("[b,a]=butter(2,0.5); x=[b a];"),
            [[0.29289322, 0.58578644, 0.29289322,
              1, 0, 0.17157288]], atol=1e-8)
        np.testing.assert_allclose(
            val("[h,w]=freqz([1 1],[1 -0.5],4); x=transpose(w);"),
            [[0, np.pi/4, np.pi/2, 3*np.pi/4]], atol=1e-12)
        np.testing.assert_allclose(
            val("x=xcorr([1 2 3],[1 1 1],'coeff');"),
            (sg.correlate([1, 2, 3], [1, 1, 1], mode="full")
             / np.sqrt(14*3)).reshape(1, -1), atol=1e-12)
        np.testing.assert_allclose(
            val("x=length(fir1(31,0.4,'high'));"), [[33]])
        np.testing.assert_allclose(
            val("[p,l]=findpeaks([0 1 0 2 0 1 0]); x=[p; l];"),
            [[1, 2, 1], [2, 4, 6]], atol=1e-12)


class TestCoreDefects322(unittest.TestCase):
    def test_d1_decimate_iir(self):
        # documented: Chebyshev Type I order 8, cutoff 0.8/r,
        # zero-phase (filtfilt) then downsample
        rng = np.random.default_rng(11)
        x = rng.standard_normal(96)
        ref = sg.decimate(x, 3, zero_phase=True)
        src = ("x=decimate([" + " ".join(repr(float(t)) for t in x)
               + "]',3);")
        np.testing.assert_allclose(
            val(src).ravel().real, ref, atol=1e-7)

    def test_d2_freqz_sos(self):
        # documented freqz(sos, n) second-order-sections form
        sos = sg.butter(4, 0.4, output="sos")
        _, h = sg.sosfreqz(sos, worN=8)
        src = ("h=freqz([" + "; ".join(
            " ".join(repr(float(t)) for t in row) for row in sos)
            + "],8); x=h;")
        np.testing.assert_allclose(val(src).ravel(), h, atol=1e-9)

    def test_d3_fir1_noscale(self):
        # documented 'noscale' option suppresses passband scaling
        np.testing.assert_allclose(
            val("x=fir1(10,0.4,'noscale');"),
            sg.firwin(11, 0.4, scale=False).reshape(1, -1),
            atol=1e-12)

    def test_d4_triang_even(self):
        # documented even-L triang: w(n)=(2n-1)/L for n<=L/2
        np.testing.assert_allclose(
            val("x=transpose(triang(16));"),
            [sg.windows.triang(16)], atol=1e-12)

    def test_d5_filtfilt_short_input(self):
        # documented: input must be longer than three times the
        # filter order; a length-2 input for order-1 b/a errors
        with self.assertRaises(Exception):
            env("x=filtfilt([1 1],[1 -0.5],[1;2]);")


if __name__ == "__main__":
    unittest.main()
