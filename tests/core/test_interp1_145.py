import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 145 guard: interp1 fixes from the step-142 diagnosis.

Witness: the MathWorks interp1 contract (current docs, read
2026-12-24) plus SciPy for pchip / not-a-knot spline:
  * sample points x need only be distinct -- unsorted distinct x
    is sorted and the rows of v permuted with it (duplicates error);
  * 'cubic' since R2020b is cubic convolution (Keys kernel,
    a = -1/2, i.e. Catmull-Rom Hermite with centred-difference
    slopes and second-order one-sided end slopes) on uniformly
    spaced x, falling back to 'spline' for irregular spacing;
    'v5cubic' has the same behaviour (not a distinct legacy mode);
  * 'pchip', 'spline' and 'makima' extrapolate by default, every
    other method returns NaN outside by default;
  * a scalar extrapolation fill value applies outside the domain
    even when v contains NaN (the spline family is poisoned
    inside, but the fill still lands outside).
Before the fix the seeded fuzz below mismatched on every one of
those classes (unsorted x errored, 'cubic' was 'pchip', the three
methods returned NaN outside, NaN in v swallowed the fill value,
'v5cubic' was rejected).  After: 0 mismatches.
"""
import math
import unittest

import numpy as np
from scipy.interpolate import CubicHermiteSpline, CubicSpline, \
    PchipInterpolator

import mr
from mr import EvalError, run_source


class _It:
    _nout_stack = [1]


IT = _It()
I1 = mr.BUILTINS["interp1"]


def val(src, var="y"):
    return run_source(src).env[var]


def close(a, b):
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    return a.shape == b.shape and bool(np.all(
        (np.isnan(a) & np.isnan(b))
        | (np.abs(a - b) <= 1e-9 * np.maximum(1, np.abs(b)))))


# --- independent reference (SciPy + documented contract) -----------
def _makima(x, y, xq):
    m = np.diff(y) / np.diff(x)
    if len(m) > 1:
        me = np.concatenate(([3 * m[0] - 2 * m[1], 2 * m[0] - m[1]],
                             m, [2 * m[-1] - m[-2],
                                 3 * m[-1] - 2 * m[-2]]))
    else:
        me = np.concatenate(([m[0], m[0]], m, [m[0], m[0]]))
    w1 = np.abs(me[3:] - me[2:-1]) + np.abs(me[3:] + me[2:-1]) / 2
    w2 = np.abs(me[1:-2] - me[:-3]) + np.abs(me[1:-2] + me[:-3]) / 2
    den = w1 + w2
    d = np.where(den == 0, (me[1:-2] + me[2:-1]) / 2,
                 (w1 * me[1:-2] + w2 * me[2:-1])
                 / np.where(den == 0, 1, den))
    return CubicHermiteSpline(x, y, d, extrapolate=True)(xq)


def _cubic_conv(x, y, xq):
    """Keys a=-1/2 cubic convolution on uniform x; spline fallback
    for irregular spacing (MathWorks contract)."""
    d = np.diff(x)
    h = d[0]
    if len(x) < 3 or not np.allclose(d, h, rtol=1e-9,
                                     atol=1e-12 * max(1.0,
                                                       np.max(np.abs(x)))):
        return CubicSpline(x, y, bc_type="not-a-knot",
                           extrapolate=True)(xq)
    # centred slopes inside, second-order one-sided at the ends
    deriv = np.empty_like(y)
    deriv[1:-1] = (y[2:] - y[:-2]) / (2 * h)
    deriv[0] = (-3 * y[0] + 4 * y[1] - y[2]) / (2 * h)
    deriv[-1] = (3 * y[-1] - 4 * y[-2] + y[-3]) / (2 * h)
    return CubicHermiteSpline(x, y, deriv, extrapolate=True)(xq)


def _reference(x, v, xq, method, extrap):
    """extrap: None (method default), 'extrap', or a fill scalar."""
    order = np.argsort(x)
    x, v = x[order], v[order]
    out = np.full(xq.shape, np.nan)
    inside = (xq >= x[0]) & (xq <= x[-1])
    if extrap is None:
        extrap = "extrap" if method in ("pchip", "spline",
                                        "makima") else None
    if method in ("linear", "nearest", "next", "previous"):
        idx = np.searchsorted(x, xq, side="left")
        if method == "linear":
            ic = np.clip(idx, 1, len(x) - 1)
            t = (xq - x[ic - 1]) / (x[ic] - x[ic - 1])
            vals = v[ic - 1] * (1 - t) + v[ic] * t
            knot = np.isfinite(xq) & (idx < len(x)) \
                & (x[np.clip(idx, 0, len(x) - 1)] == xq)
            vals = np.where(knot, v[np.clip(idx, 0, len(x) - 1)],
                            vals)
        elif method == "nearest":
            left = np.clip(idx - 1, 0, len(x) - 1)
            right = np.clip(idx, 0, len(x) - 1)
            pick = np.where(xq - x[left] < x[right] - xq, left,
                            right)
            vals = v[pick]
        elif method == "next":
            vals = v[np.clip(idx, 0, len(x) - 1)]
        else:
            vals = v[np.clip(
                np.searchsorted(x, xq, side="right") - 1,
                0, len(x) - 1)]
        out[inside] = vals[inside]
        if extrap == "extrap":
            if method == "linear":
                out[np.isfinite(xq)] = vals[np.isfinite(xq)]
            else:
                out[np.isfinite(xq) & (xq < x[0])] = v[0]
                out[np.isfinite(xq) & (xq > x[-1])] = v[-1]
    else:
        if np.any(~np.isfinite(v)):
            vals = np.full(xq.shape, np.nan)
        elif method == "pchip":
            vals = PchipInterpolator(x, v, extrapolate=True)(
                np.where(np.isfinite(xq), xq, x[0]))
        elif method == "spline":
            vals = CubicSpline(x, v, bc_type="not-a-knot",
                               extrapolate=True)(
                np.where(np.isfinite(xq), xq, x[0]))
        elif method == "makima":
            vals = _makima(x, v,
                           np.where(np.isfinite(xq), xq, x[0]))
        else:  # cubic / v5cubic
            vals = _cubic_conv(x, v,
                               np.where(np.isfinite(xq), xq, x[0]))
        out[inside] = vals[inside]
        if extrap == "extrap":
            out[np.isfinite(xq)] = vals[np.isfinite(xq)]
    if extrap is not None and extrap != "extrap":
        out[np.isfinite(xq) & ~inside] = extrap
    return out


class TestUnsortedX(unittest.TestCase):
    def test_unsorted_distinct_sorted(self):
        self.assertEqual(
            val("y = interp1([2 0 1], [4 0 1], 0.5);").tolist(),
            [[0.5]])
        self.assertEqual(
            val("y = interp1([0 2 1], [1 3 2], [0.5 1.5]);")
            .tolist(), [[1.5, 2.5]])

    def test_unsorted_matrix_v_rows_permuted(self):
        # rows follow their x: (2,[4 40]) (0,[0 0]) (1,[1 10])
        self.assertEqual(
            val("y = interp1([2 0 1], [4 40; 0 0; 1 10], 0.5);")
            .tolist(), [[0.5, 5.0]])

    def test_duplicate_x_still_errors(self):
        with self.assertRaises(EvalError):
            run_source("y = interp1([0 2 2 1], [0 4 9 1], 0.5);")


class TestCubicConvolution(unittest.TestCase):
    def test_cubic_is_convolution_not_pchip(self):
        # x^3 on 0:3, Catmull-Rom slopes -2,4,13,28; Hermite
        # midpoint (1+8)/2 + (4-13)/8 = 3.375, pchip gives 3.4399
        y = val("y = interp1([0 1 2 3], [0 1 8 27], 1.5,"
                " 'cubic');")[0, 0]
        self.assertAlmostEqual(y, 3.375, places=12)
        p = val("y = interp1([0 1 2 3], [0 1 8 27], 1.5,"
                " 'pchip');")[0, 0]
        self.assertGreater(abs(y - p), 0.01)

    def test_cubic_end_interval_and_v5cubic_same(self):
        # first interval Hermite (0,-2)-(1,4) midpoint
        # (0+1)/2 + (-2-4)/8 = -0.25
        for method in ("cubic", "v5cubic"):
            y = val(f"y = interp1([0 1 2 3], [0 1 8 27], 0.5,"
                    f" '{method}');")[0, 0]
            self.assertAlmostEqual(y, -0.25, places=12, msg=method)

    def test_cubic_irregular_falls_back_to_spline(self):
        x = [0., 1, 3, 4]
        v = [0., 1, 2, 10]
        xq = np.array([0.5, 2.0, 3.5])
        want = CubicSpline(x, v, bc_type="not-a-knot")(xq)
        y = val("y = interp1([0 1 3 4], [0 1 2 10],"
                " [0.5 2 3.5], 'cubic');").ravel()
        self.assertTrue(close(y, want), (y, want))

    def test_cubic_default_nan_outside_extrap_extends(self):
        y = val("y = interp1([0 1 2 3], [0 1 8 27], [-1 4],"
                " 'cubic');").ravel()
        self.assertTrue(np.all(np.isnan(y)), y)
        y = val("y = interp1([0 1 2 3], [0 1 8 27], [-1 4],"
                " 'cubic', 'extrap');").ravel()
        self.assertTrue(close(y, _cubic_conv(
            np.array([0., 1, 2, 3]), np.array([0., 1, 8, 27]),
            np.array([-1., 4]))), y)


class TestDefaultExtrapolation(unittest.TestCase):
    def test_pchip_mathworks_example(self):
        # MathWorks worked example: pchip extrapolates by default
        y = val("y = interp1([1 2 3 4 5], [12 16 31 10 6],"
                " [0 0.5 1.5 5.5 6], 'pchip');").ravel()
        self.assertTrue(np.allclose(
            y, [19.3684, 13.6316, 13.2105, 7.4800, 12.5600],
            atol=5e-5), y)
        y = val("y = interp1([1 2 3 4 5], [12 16 31 10 6],"
                " [0 0.5 1.5 5.5 6], 'linear');").ravel()
        self.assertTrue(np.isnan(y[0]) and y[2] == 14
                        and np.isnan(y[4]), y)

    def test_spline_makima_extrapolate_by_default(self):
        for method in ("spline", "makima"):
            y = val(f"y = interp1([0 1 2 3], [0 1 8 27],"
                    f" [-1 4], '{method}');").ravel()
            want = _reference(np.array([0., 1, 2, 3]),
                              np.array([0., 1, 8, 27]),
                              np.array([-1., 4]), method, None)
            self.assertTrue(close(y, want), (method, y, want))
            self.assertTrue(np.all(np.isfinite(y)), (method, y))

    def test_fill_value_overrides_default_extrap(self):
        # MathWorks worked example
        y = val("y = interp1([-3 -2 -1 0 1 2 3],"
                " [27 12 3 0 3 12 27], [-4 -2.5 -0.5 0.5 2.5 4],"
                " 'pchip', 27);").ravel()
        self.assertTrue(np.allclose(
            y, [27, 18.6562, 0.9375, 0.9375, 18.6562, 27],
            atol=5e-5), y)


class TestNanInVWithFill(unittest.TestCase):
    def test_fill_lands_outside_despite_nan_v(self):
        for method in ("pchip", "spline", "makima", "cubic",
                       "linear", "nearest"):
            y = val(f"y = interp1([0 1 2 3], [0 NaN 8 27],"
                    f" [-1 0.5 4], '{method}', -99);").ravel()
            self.assertEqual(y[0], -99.0, method)
            self.assertEqual(y[2], -99.0, method)
            self.assertTrue(math.isnan(y[1]), (method, y))

    def test_nan_v_default_extrap_stays_nan(self):
        y = val("y = interp1([0 1 2 3], [0 NaN 8 27], [-1 4],"
                " 'pchip');").ravel()
        self.assertTrue(np.all(np.isnan(y)), y)


class TestInterp1Fuzz(unittest.TestCase):
    def test_seeded_differential_fuzz(self):
        total = mismatches = 0
        by_method = {}
        methods = ["linear", "nearest", "next", "previous",
                   "pchip", "cubic", "v5cubic", "spline", "makima"]
        for seed in (145101, 145102):
            rng = np.random.default_rng(seed)
            for _trial in range(1400):
                method = methods[int(rng.integers(0, len(methods)))]
                n = int(rng.integers(4, 10))
                kind = int(rng.integers(0, 4))
                if kind == 0:      # uniform ascending
                    x = np.arange(n) * rng.uniform(0.3, 3.0) \
                        + rng.normal(0, 2)
                elif kind == 1:    # irregular ascending
                    x = np.cumsum(rng.uniform(0.2, 2.5, n)) \
                        + rng.normal(0, 2)
                elif kind == 2:    # shuffled distinct
                    x = np.cumsum(rng.uniform(0.2, 2.5, n))
                    rng.shuffle(x)
                else:              # decreasing
                    x = np.cumsum(rng.uniform(0.2, 2.5, n))[::-1] \
                        .copy()
                v = rng.normal(0, 3, n)
                if rng.random() < 0.12:
                    v[int(rng.integers(0, n))] = np.nan
                lo, hi = x.min(), x.max()
                xq = rng.uniform(lo - 1.5, hi + 1.5,
                                 int(rng.integers(1, 7)))
                if rng.random() < 0.15:
                    xq[0] = x[int(rng.integers(0, n))]
                if rng.random() < 0.05:
                    xq[-1] = np.nan
                ekind = int(rng.integers(0, 3))
                extrap = None if ekind == 0 else \
                    "extrap" if ekind == 1 else \
                    float(rng.normal(0, 5))
                args = [x.reshape(1, -1), v.reshape(1, -1),
                        xq.reshape(1, -1), method]
                if extrap == "extrap":
                    args.append("extrap")
                elif extrap is not None:
                    args.append(np.array([[extrap]]))
                total += 1
                want = _reference(x, v, xq, method, extrap)
                try:
                    got = np.asarray(I1(IT, args), float).ravel()
                    ok = close(got, want)
                except EvalError:
                    ok = False
                if not ok:
                    mismatches += 1
                    by_method[method] = by_method.get(method, 0) + 1
        self.assertEqual(total, 2800)
        self.assertEqual(mismatches, 0,
                         f"{mismatches}/{total} mismatches "
                         f"by method {by_method}")


if __name__ == "__main__":
    unittest.main()
