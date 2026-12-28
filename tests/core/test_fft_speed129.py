#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard: Plan-2 step 129 fft-family speed path.

The 1e6-point fft measured 0.161s against Octave's 0.029s and raw
NumPy's 0.063s (BENCHMARK-fa.md, 2026-12-23). Profiling showed the
gap was the engine, not the interpreter: _numeric_arg is free,
_snap_tiny cost ~5ms of a ~55-70ms transform, and numpy's pocketfft
itself is the slow part. The fft/ifft/fft2/ifft2/fftn/ifftn
builtins now run on scipy.fft (a declared dependency, imported
lazily, np.fft fallback) and _snap_tiny works in place on the
fresh transform output with one mask over the interleaved
real/imag float view instead of a copy plus two strided masks.
Paired interleaved medians on the same machine: fft 1e6 about
2.0x faster, fft2 1000x1000 about 2.0x faster.

Behaviour pinned here: exact hand-computed values, the snap-to-zero
of numerically-zero parts (display and isreal), +0.0 (never -0.0)
zero parts for all-zero and Inf inputs, shape/dtype for padding,
truncation, dim and empty cases, symmetric ifft returning real,
and agreement with the independent np.fft reference to ulp
tolerance on larger inputs (engines may differ in the last ulps,
as MATLAB's FFTW differs from both; the zero pattern may not).
No wall-clock assertions: timing lives in the step report.
"""
import unittest

import numpy as np

from mr import run_source


def val(src, var="Y"):
    return run_source(src).env[var]


class FftExactValues(unittest.TestCase):
    def test_impulse_and_delayed(self):
        np.testing.assert_array_equal(
            val("Y = fft([1 0 0 0]);"), [[1, 1, 1, 1]])
        np.testing.assert_array_equal(
            val("Y = fft([0 1 0 0]);"), [[1, -1j, -1, 1j]])

    def test_constant_dc_only_and_complex_typed(self):
        e = run_source("Y = fft([1 1 1 1]); r = isreal(Y);").env
        np.testing.assert_array_equal(e["Y"], [[4, 0, 0, 0]])
        self.assertEqual(e["r"][0, 0], 0)

    def test_cosine_snap_exact_zeros(self):
        y = val("t = 0:7; Y = fft(cos(2*pi*2*t/8));")
        # Snapped parts are exact +0.0, peaks exact 4.
        self.assertTrue(np.all(y.imag == 0.0))
        self.assertFalse(np.any(np.signbit(y.imag)))
        self.assertEqual(y[0, 2], 4)
        self.assertEqual(y[0, 6], 4)

    def test_matrix_columns_and_dim(self):
        np.testing.assert_array_equal(
            val("Y = fft([1 2; 3 4]);"), [[4, 6], [-2, -2]])
        np.testing.assert_array_equal(
            val("Y = fft([1 2; 3 4], [], 2);"), [[3, -1], [7, -1]])

    def test_pad_and_truncate(self):
        np.testing.assert_array_equal(
            val("Y = fft([1 1], 4);"), [[2, 1 - 1j, 0, 1 + 1j]])
        np.testing.assert_array_equal(
            val("Y = fft([1 2 3 4], 2);"), [[3, -1]])

    def test_fft2_fftn_exact(self):
        np.testing.assert_array_equal(
            val("Y = fft2([1 2; 3 4]);"), [[10, -2], [-4, 0]])
        y = val("A = reshape(1:8, 2, 2, 2); Y = fftn(A);")
        self.assertEqual(y.shape, (2, 2, 2))
        self.assertEqual(y[0, 0, 0], 36)

    def test_empty_and_scalar(self):
        self.assertEqual(val("Y = fft([]);").shape, (0, 0))
        y = val("Y = fft([], 4);")
        self.assertEqual(y.shape, (4, 0))
        np.testing.assert_array_equal(val("Y = fft(5);"), [[5]])

    def test_all_zero_positive_zeros(self):
        y = val("Y = fft(zeros(1, 8));")
        np.testing.assert_array_equal(y, np.zeros((1, 8), complex))
        self.assertFalse(np.any(np.signbit(y.view(float))))

    def test_inf_pattern_and_zero_signs(self):
        y = val("Y = fft([1 Inf 0 0]);")
        self.assertTrue(np.isinf(y[0, 0].real))
        self.assertTrue(np.isinf(y[0, 1].imag))
        self.assertFalse(np.any(np.signbit(y.view(float)[y.view(float) == 0])))

    def test_nan_pattern(self):
        y = val("Y = fft([1 NaN 0 0]);")
        self.assertTrue(np.isnan(y[0, 0].real))
        self.assertTrue(np.isnan(y[0, 1].imag))

    def test_symmetric_ifft_real(self):
        e = run_source(
            "Y = ifft(fft([1 2 3]), [], [], 'symmetric');"
            " r = isreal(Y);").env
        np.testing.assert_allclose(e["Y"], [[1, 2, 3]], atol=1e-12)
        self.assertEqual(e["r"][0, 0], 1)


class FftReferenceAgreement(unittest.TestCase):
    """Ulp agreement with np.fft + the documented snap rule,
    computed independently here; zero pattern must match exactly."""

    @staticmethod
    def reference(z):
        z = np.array(z, dtype=complex)
        if z.size == 0:
            return z
        scale = float(np.max(np.abs(z)))
        if scale == 0 or not np.isfinite(scale):
            return z
        tol = 1e-12 * scale
        z.real[np.abs(z.real) <= tol] = 0.0
        z.imag[np.abs(z.imag) <= tol] = 0.0
        return z

    def agree(self, taraz_y, ref_z):
        ref = self.reference(ref_z)
        self.assertEqual(taraz_y.shape, ref.shape)
        np.testing.assert_array_equal(taraz_y == 0, ref == 0)
        scale = np.max(np.abs(ref)) if ref.size else 0.0
        np.testing.assert_allclose(
            taraz_y, ref, rtol=0, atol=1e-13 * max(scale, 1.0))

    def test_large_random_row(self):
        y = val("rng(7); x = randn(1, 100000); Y = fft(x);")
        x = val("rng(7); x = randn(1, 100000);", "x")
        self.agree(y, np.fft.fft(x, axis=1))

    def test_prime_length(self):
        y = val("rng(7); x = randn(1, 10007); Y = fft(x);")
        x = val("rng(7); x = randn(1, 10007);", "x")
        self.agree(y, np.fft.fft(x, axis=1))

    def test_matrix_and_fft2(self):
        y = val("rng(7); x = randn(200, 300); Y = fft(x);")
        x = val("rng(7); x = randn(200, 300);", "x")
        self.agree(y, np.fft.fft(x, axis=0))
        y2 = val("rng(7); x = randn(128, 256); Y = fft2(x);")
        x2 = val("rng(7); x = randn(128, 256);", "x")
        self.agree(y2, np.fft.fft2(x2))

    def test_round_trips(self):
        np.testing.assert_allclose(
            val("Y = ifft(fft([1 2 3 4]));"), [[1, 2, 3, 4]],
            atol=1e-12)
        np.testing.assert_allclose(
            val("A = reshape(1:24, 2, 3, 4); Y = ifftn(fftn(A));"),
            val("A = reshape(1:24, 2, 3, 4); Y = A;"), atol=1e-12)


if __name__ == "__main__":
    unittest.main()
