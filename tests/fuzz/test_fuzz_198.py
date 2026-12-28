#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 198 guard: FFT family.

Witness: fuzz_198.py, seeded differential fuzz, NumPy values +
documented MathWorks contract -- 1,700 cases per seed
(198198/2718/42), mismatches 632/645/621 (1,898/5,100).  Core
values, pad/truncate, orientation, complex, NaN/Inf and
non-logical fftshift are exact; every mismatch is a core mr.py
defect an ext module cannot override (the loader raises on a
name collision), classified in ext_fuzz198.py.

TestFftGreen pins the correct behaviour.  TestCoreDefects198
encodes the correct MATLAB behaviour per defect class (red
until the coordinator applies the mr.py patches):
  1. n=0 returns an empty matrix.
  2. ifft/ifft2/ifftn real output on conjugate-symmetric input.
  3. 'symmetric' ignores the second half (and DC/Nyquist imag).
  4. ifft2/ifftn symflag.
  5. dim > ndims with n=[] returns X itself.
  6. trailing singleton dimensions trimmed.
  7. empty input default dim (0 size is non-singleton).
  8. fftshift/ifftshift preserve logical.
  9. fftn short sz / [] is an error.
 10. error contract: Inf/complex crashes, [] dim accepted.
"""
import unittest

import numpy as np

import mr


def val(src, name="x"):
    return mr.run_source(src).env[name]


class TestFftGreen(unittest.TestCase):
    def test_core_values(self):
        x = val("x = fft([1 2 3 4]);")
        self.assertTrue(np.allclose(x, [[10, -2 + 2j, -2, -2 - 2j]]))
        self.assertTrue(np.iscomplexobj(x))
        x = val("x = fft([1;2;3], 5);")  # pad
        self.assertEqual(x.shape, (5, 1))
        self.assertTrue(np.allclose(
            x.ravel(), np.fft.fft([1, 2, 3], n=5)))
        x = val("x = fft([1 2 3 4], 2);")  # truncate
        self.assertTrue(np.allclose(x, [[3, -1]]))
        x = val("x = fft([1 2;3 4], [], 2);")  # rows
        self.assertTrue(np.allclose(x, [[3, -1], [7, -1]]))
        x = val("x = fft2([1 2;3 4], 3, 3);")
        self.assertTrue(np.allclose(
            x, np.fft.fft2([[1, 2], [3, 4]], s=(3, 3))))
        x = val("x = fftn(reshape(1:8, 2, 2, 2));")
        self.assertTrue(np.allclose(
            x, np.fft.fftn(np.arange(1, 9).reshape(2, 2, 2,
                                                   order="F"))))
        x = val("x = fftshift([1 2 3 4 5]);")
        self.assertTrue(np.array_equal(x, [[4, 5, 1, 2, 3]]))
        x = val("x = ifftshift([4 5 1 2 3]);")
        self.assertTrue(np.array_equal(x, [[1, 2, 3, 4, 5]]))
        x = val("x = fft([1 NaN]);")
        self.assertTrue(np.all(np.isnan(x)))
        x = val("x = ifft([1 2 3], 'nonsymmetric');")
        self.assertTrue(np.iscomplexobj(x))
        # symmetric flag on an exactly symmetric input
        x = val("x = ifft(fft([1 2 3]), 'symmetric');")
        self.assertFalse(np.iscomplexobj(x))
        self.assertTrue(np.allclose(x, [[1, 2, 3]]))


class TestCoreDefects198(unittest.TestCase):
    def test_1_zero_length(self):
        self.assertEqual(val("x = fft([1 2 3], 0);").shape, (1, 0))
        self.assertEqual(val("x = fft([1;2], 0);").shape, (0, 1))
        self.assertEqual(val("x = fft([1 2;3 4], 0, 2);").shape,
                         (2, 0))
        self.assertEqual(val("x = ifft([1 2], 0);").shape, (1, 0))

    def test_2_ifft_autoreal(self):
        x = val("x = ifft(fft([1 2 3]));")
        self.assertFalse(np.iscomplexobj(x))
        self.assertTrue(np.allclose(x, [[1, 2, 3]]))
        x = val("x = ifft([4 0 0]);")
        self.assertFalse(np.iscomplexobj(x))
        x = val("x = ifft(5);")
        self.assertFalse(np.iscomplexobj(x))
        self.assertEqual(x[0, 0], 5)
        x = val("x = ifft2(fft2([1 2;3 4]));")
        self.assertFalse(np.iscomplexobj(x))
        self.assertTrue(np.allclose(x, [[1, 2], [3, 4]]))
        x = val("x = ifftn(fftn([1 2;3 4]));")
        self.assertFalse(np.iscomplexobj(x))

    def test_3_symmetric_ignores_second_half(self):
        x = val("x = ifft([1 10 2 99], 'symmetric');")
        self.assertTrue(np.allclose(x, [[5.75, -0.25, -4.25,
                                         -0.25]]))
        x = val("x = ifft([1+5i 10 2+7i 99], 'symmetric');")
        self.assertTrue(np.allclose(x, [[5.75, -0.25, -4.25,
                                         -0.25]]))

    def test_4_ifft2_ifftn_symflag(self):
        x = val("x = ifft2(fft2([1 2;3 4]), 'symmetric');")
        self.assertFalse(np.iscomplexobj(x))
        self.assertTrue(np.allclose(x, [[1, 2], [3, 4]]))
        x = val("x = ifftn(fftn([1 2;3 4]), 'nonsymmetric');")
        self.assertTrue(np.iscomplexobj(x))
        x = val("x = ifft2(fft2([1 2;3 4]), 2, 2, 'symmetric');")
        self.assertFalse(np.iscomplexobj(x))

    def test_5_dim_beyond_returns_x(self):
        x = val("x = fft([1 2], [], 3);")
        self.assertEqual(x.shape, (1, 2))
        self.assertFalse(np.iscomplexobj(x))
        self.assertTrue(np.array_equal(x, [[1, 2]]))
        x = val("x = fft([true false], [], 3);")
        self.assertEqual(x.dtype, bool)

    def test_6_trailing_singleton(self):
        self.assertEqual(val("x = fft([1 2], 1, 3);").shape, (1, 2))
        self.assertEqual(val("x = fftn([1 2;3 4], [2 2 1]);").shape,
                         (2, 2))

    def test_7_empty_default_dim(self):
        self.assertEqual(val("x = fft(zeros(1,0), 2);").shape,
                         (1, 2))
        self.assertEqual(
            val("x = fft(reshape([], 1, 0, 2), 4);").shape,
            (1, 4, 2))

    def test_8_logical_shift(self):
        x = val("x = fftshift([true false true]);")
        self.assertEqual(x.dtype, bool)
        self.assertTrue(np.array_equal(x, [[True, True, False]]))
        x = val("x = ifftshift([true false true false]);")
        self.assertEqual(x.dtype, bool)

    def test_9_fftn_short_sz(self):
        for src in ("x = fftn([1 2;3 4], [2]);",
                    "x = fftn([1 2;3 4], []);",
                    "x = ifftn([1 2;3 4], [2]);"):
            with self.assertRaises(mr.EvalError, msg=src):
                val(src)

    def test_10_error_contract(self):
        for src in ("x = fft([1 2], Inf);",
                    "x = fft([1 2], 2, Inf);",
                    "x = fft([1 2], 2, 1+1i);",
                    "x = fftshift([1 2], Inf);",
                    "x = fft2([1 2], Inf, 2);",
                    "x = fftn([1 2], [Inf 2]);"):
            with self.assertRaises(mr.EvalError, msg=src):
                val(src)


if __name__ == "__main__":
    unittest.main()
