#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard tests from the seeded xcorr/conv2 differential fuzz (lane 2).

Fuzz: /tmp/fuzz_xcorr133.py, seeds 133 and 20261224, 2539 + 2532
cases against scipy.signal.correlate/convolve2d plus the MATLAB
contract (MathWorks xcorr/conv2 docs). Before the fix: 1028 and
1025 mismatches; after: 0 and 0. Each assertion below is a
minimised case from one mismatch class:

- conv2 'same' with an even-sized kernel: MATLAB's central crop
  starts at floor(size(B)/2) (A 3x3, B 4x4 -> Cfull(3:5,3:5)),
  one later than SciPy's mode='same'.
- conv2 'valid' with B larger than A returns an empty result
  (0 in the exceeded dimension), not an error.
- xcorr scale other than 'none' requires equal lengths.
- xcorr 'normalized' is an alias of 'coeff'.
- xcorr of a matrix returns every column pair, c_ij in column
  (i-1)*N+j.
"""
import numpy as np

from mr import run_source, EvalError


def expect_error(src):
    try:
        run_source(src)
    except EvalError:
        return
    raise AssertionError(f"expected EvalError: {src}")


# conv2 'same', even kernel: full is [[1,2,0],[3,3,-2],[0,-3,-4]],
# MATLAB same = full(2:3,2:3).
it = run_source("C = conv2([1 2; 3 4], [1 0; 0 -1], 'same');")
assert np.allclose(it.env["C"], [[3, -2], [-3, -4]]), it.env["C"]
# Separable form, even hrow: full [1 3 5 7 4], same drops the head.
it = run_source("C = conv2([1], [1 1], [1 2 3 4], 'same');")
assert np.allclose(it.env["C"], [[3, 5, 7, 4]]), it.env["C"]
# Odd kernel unchanged: identity kernel returns A.
it = run_source("C = conv2([1 2; 3 4], [0 0 0; 0 1 0; 0 0 0], 'same');")
assert np.allclose(it.env["C"], [[1, 2], [3, 4]])

# conv2 'valid' oversize kernel: empty, dimension-wise.
it = run_source("C = conv2(ones(2), ones(3), 'valid'); s = size(C);")
assert np.allclose(it.env["s"].ravel(), [0, 0]), it.env["s"]
it = run_source("C = conv2([1; 2], [1 1], 'valid'); s = size(C);")
assert np.allclose(it.env["s"].ravel(), [2, 0]), it.env["s"]
it = run_source("C = conv2([1 2], [1; 1], 'valid'); s = size(C);")
assert np.allclose(it.env["s"].ravel(), [0, 2]), it.env["s"]

# xcorr scaling requires equal lengths (only 'none' allows unequal).
for scale in ("biased", "unbiased", "coeff", "normalized"):
    expect_error(f"[c, l] = xcorr([1; 2; 3], [1; 2], '{scale}');")
it = run_source("[c, l] = xcorr([1; 2; 3], [1; 2], 'none');")
assert np.allclose(it.env["l"].ravel(), [-2, -1, 0, 1, 2])

# 'normalized' == 'coeff'.
it = run_source("[a, l] = xcorr([1; 2; 3], 'normalized');"
                "[b, m] = xcorr([1; 2; 3], 'coeff');")
assert np.allclose(it.env["a"], it.env["b"])
assert np.allclose(it.env["a"].ravel(), [3 / 14, 8 / 14, 1, 8 / 14, 3 / 14])

# Matrix xcorr: columns c11, c12, c21, c22 for X = [e1, e2] (3 rows).
it = run_source("[c, lags] = xcorr([1 0; 0 1; 0 0]);")
assert np.allclose(it.env["lags"].ravel(), [-2, -1, 0, 1, 2])
assert np.allclose(it.env["c"], [[0, 0, 0, 0],
                                 [0, 1, 0, 0],
                                 [1, 0, 0, 1],
                                 [0, 0, 1, 0],
                                 [0, 0, 0, 0]]), it.env["c"]
# Matrix with maxlag and scale.
it = run_source("[c, lags] = xcorr([1 0; 0 1; 0 0], 0, 'coeff');")
assert np.allclose(it.env["c"], [[1, 0, 0, 1]])
assert np.allclose(it.env["lags"].ravel(), [0])
expect_error("[c, l] = xcorr([1 2; 3 4], [1; 2]);")

# Duplicate / complex maxlag are errors, not silently taken.
expect_error("[c, l] = xcorr([1; 2], 1, 2);")
expect_error("[c, l] = xcorr([1; 2], 'biased', 'coeff');")
expect_error("[c, l] = xcorr([1; 2], 1i);")

print("fuzz xcorr133 guard: all tests passed")
