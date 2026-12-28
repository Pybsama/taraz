import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 142 guard: seeded differential fuzz, interpolation family.

Target switch (recorded): interp1 lives in mr.py, which lane 1 owned
this run, and ext_*.py modules cannot override a core builtin
(_load_extensions raises on a name collision). The interp1 fuzz was
still run as a diagnostic -- 2800 cases, two seeds, vs SciPy
(PchipInterpolator / CubicSpline not-a-knot) plus the MathWorks
documented contract -- and found 824 mismatches in mr.py, reported
to the coordinator for lane 1, NOT fixed here:
  * unsorted distinct x errors (377) -- MATLAB sorts distinct
    sample points (doc: "values in x must be distinct"; code
    generation notes indices are not reordered there, implying
    they are in MATLAB proper);
  * 'cubic' treated as 'pchip' (281) -- since R2020b 'cubic' is
    cubic convolution on uniform data, spline fallback otherwise;
  * pchip/spline/makima do not extrapolate by default (135) --
    MathWorks: default behaviour for those three is 'extrap';
  * NaN in v with a fill value: outside points stay NaN (31)
    instead of taking the fill value;
  * probes: interp1(v,xq,method) and interp1(x,v,method,'pp')
    error, 'v5cubic' is rejected, matrix v with matrix xq returns
    [numel(xq) cols] instead of [size(xq) cols].
The correct interp1 subset is pinned below so it cannot regress.

Fixable target fuzzed and fixed instead: fillmissing
(ext_phase576_fillmissing.py), the pchip/spline/linear gap-filling
helper. Witness: SciPy PchipInterpolator / CubicSpline(not-a-knot)
for the cubic methods, and the MathWorks fillmissing contract
(EndValues default 'extrap', MaxGap as a SamplePoints distance,
even moving window centred on current+previous, nearest tie to
next) including its worked examples, reproduced exactly below.
Before the fix: 1734/2068 seeded cases mismatched (makima/dim/
window-vector/EndValues-method/MaxGap-float all errored; default
EndValues, MaxGap count-vs-distance, natural-vs-not-a-knot spline,
pchip endpoints, nearest tie and even-window width diverged).
After: 0/2068.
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
FM = mr.BUILTINS["fillmissing"]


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


def _interp(method, xk, yk, xq):
    if len(xk) == 1:
        return np.full(len(xq), yk[0])
    if method == "linear" or (len(xk) == 2
                              and method in ("spline", "makima")):
        out = np.interp(xq, xk, yk)
        sl = (yk[1] - yk[0]) / (xk[1] - xk[0])
        sr = (yk[-1] - yk[-2]) / (xk[-1] - xk[-2])
        out = np.where(xq < xk[0], yk[0] + sl * (xq - xk[0]), out)
        return np.where(xq > xk[-1], yk[-1] + sr * (xq - xk[-1]),
                        out)
    if method == "pchip":
        return PchipInterpolator(xk, yk, extrapolate=True)(xq)
    if method == "spline":
        return CubicSpline(xk, yk, bc_type="not-a-knot",
                           extrapolate=True)(xq)
    return _makima(xk, yk, xq)


def _fill_one(y, xs, method, const, window, endv, maxgap):
    y = y.astype(float).copy()
    n = len(y)
    miss = np.isnan(y)
    known = np.where(~miss)[0]
    if not miss.any():
        return y
    if len(known) == 0:
        if method == "constant":
            y[:] = const
        elif isinstance(endv, float):
            y[:] = endv
        return y
    runs, i = [], 0
    while i < n:
        if miss[i]:
            j = i
            while j < n and miss[j]:
                j += 1
            runs.append((i, j))
            i = j
        else:
            i += 1
    for s, e in runs:
        if maxgap is not None:
            if s == 0:
                gap = 0.0 if e - s == 1 else xs[known[0]] - xs[0]
            elif e == n:
                gap = 0.0 if e - s == 1 else xs[-1] - xs[known[-1]]
            else:
                gap = xs[e] - xs[s - 1]
            if gap > maxgap:
                continue
        idx = np.arange(s, e)
        m = method
        if s == 0 or e == n:
            if endv == "none":
                continue
            if isinstance(endv, float):
                y[idx] = endv
                continue
            if endv != "extrap":
                m = endv
        if m == "constant":
            y[idx] = const
        elif m == "previous":
            if s > 0:
                y[idx] = y[s - 1]
        elif m == "next":
            if e < n:
                y[idx] = y[e]
        elif m == "nearest":
            for k in idx:
                left = known[known < k]
                right = known[known > k]
                if len(left) and len(right):
                    y[k] = y[left[-1]] if xs[k] - xs[left[-1]] \
                        < xs[right[0]] - xs[k] else y[right[0]]
                elif len(left):
                    y[k] = y[left[-1]]
                else:
                    y[k] = y[right[0]]
        elif m in ("linear", "spline", "pchip", "makima"):
            y[idx] = _interp(m, xs[known], y[known], xs[idx])
        else:
            orig = np.where(miss, np.nan, y)
            for k in idx:
                if np.isscalar(window):
                    sel = (xs >= xs[k] - window / 2) \
                        & (xs < xs[k] + window / 2)
                else:
                    sel = (xs >= xs[k] - window[0]) \
                        & (xs <= xs[k] + window[1])
                seg = orig[sel]
                seg = seg[np.isfinite(seg)]
                if seg.size:
                    y[k] = seg.mean() if m == "movmean" \
                        else np.median(seg)
    return y


def _reference(A, method, const, window, endv, maxgap, xs, dim):
    if dim == 1:
        return np.column_stack([
            _fill_one(A[:, c], xs, method, const, window, endv,
                      maxgap) for c in range(A.shape[1])])
    return np.row_stack([
        _fill_one(A[r, :], xs, method, const, window, endv, maxgap)
        for r in range(A.shape[0])])


class TestFillmissingDocumented(unittest.TestCase):
    """MathWorks worked examples, reproduced exactly."""

    def test_previous_example(self):
        y = val("y = fillmissing([1 3 NaN 4 NaN NaN 5],"
                " 'previous');")
        self.assertEqual(y.tolist(), [[1., 3, 3, 4, 4, 4, 5]])

    def test_constant_vector_example(self):
        y = val("y = fillmissing([1 NaN; NaN 2], 'constant',"
                " [100 1000]);")
        self.assertEqual(y.tolist(), [[1., 1000], [100, 2]])

    def test_dim2_endvalues_nearest_example(self):
        y = val("y = fillmissing([NaN NaN 5 3 NaN 5 7 NaN 9 NaN;"
                " 8 9 NaN 1 4 5 NaN 5 NaN 5;"
                " NaN 4 9 8 7 2 4 1 1 NaN], 'linear', 2,"
                " 'EndValues', 'nearest');")
        self.assertEqual(y.tolist(),
                         [[5., 5, 5, 3, 4, 5, 7, 8, 9, 9],
                          [8, 9, 5, 1, 4, 5, 5, 5, 5, 5],
                          [4, 4, 9, 8, 7, 2, 4, 1, 1, 1]])

    def test_maxgap_samplepoints_example(self):
        # MathWorks: 25.7944 50.9435 62.1210, second gap unfilled
        y = val("y = fillmissing([1 3 23 NaN NaN NaN 100 NaN 233],"
                " 'linear', 'SamplePoints',"
                " [2 4 8 17 98 134 256 311 1001], 'MaxGap', 250);")
        want = [1, 3, 23, 25.7944, 50.9435, 62.1210, 100,
                float("nan"), 233]
        got = y.ravel()
        self.assertTrue(np.isnan(got[7]))
        self.assertTrue(np.allclose(
            np.delete(got, 7), np.delete(want, 7), atol=5e-5),
            y.tolist())

    def test_maxgap_distance_not_count(self):
        # gap size 4-1=3: MaxGap 2 leaves, 3 fills (MathWorks text)
        y = val("y = fillmissing([25 NaN NaN 100], 'linear',"
                " 'MaxGap', 2);").ravel()
        self.assertTrue(np.isnan(y[1]) and np.isnan(y[2]))
        y = val("y = fillmissing([25 NaN NaN 100], 'linear',"
                " 'MaxGap', 3);")
        self.assertEqual(y.tolist(), [[25., 50, 75, 100]])


class TestFillmissingRegressions(unittest.TestCase):
    """One minimal reproduction per fixed class."""

    def test_endvalues_default_extrap(self):
        self.assertEqual(
            val("y = fillmissing([NaN 2 4 NaN], 'linear');")
            .tolist(), [[0., 2, 4, 6]])
        y = val("y = fillmissing([NaN 1 3], 'previous');").ravel()
        self.assertTrue(math.isnan(y[0]))
        y = val("y = fillmissing([1 3 NaN], 'next');").ravel()
        self.assertTrue(math.isnan(y[2]))

    def test_endvalues_method_names(self):
        y = val("y = fillmissing([NaN 2 4 NaN], 'linear',"
                " 'EndValues', 'previous');").ravel()
        self.assertTrue(math.isnan(y[0]) and y[3] == 4)
        y = val("y = fillmissing([NaN 2 4 NaN], 'linear',"
                " 'EndValues', 'next');").ravel()
        self.assertTrue(y[0] == 2 and math.isnan(y[3]))

    def test_nearest_tie_goes_next(self):
        self.assertEqual(
            val("y = fillmissing([1 NaN 3], 'nearest');").tolist(),
            [[1., 3, 3]])

    def test_spline_not_a_knot(self):
        y = val("y = fillmissing([0;NaN;1;0], 'spline',"
                " 'SamplePoints', [0;0.5;1;2]);").ravel()
        self.assertAlmostEqual(y[1], 0.75, places=12)

    def test_makima_method(self):
        y = val("y = fillmissing([0 NaN 1 1], 'makima');").ravel()
        self.assertTrue(0 < y[1] < 1)

    def test_even_window_width(self):
        # window 4 at index 3 (1-based 4): points 2..5, mean of
        # non-missing 10,30,40 -> 80/3; old code used 5 points
        y = val("y = fillmissing([100 10 30 NaN 40 1000],"
                " 'movmean', 4);").ravel()
        self.assertAlmostEqual(y[3], 80 / 3, places=12)

    def test_window_vector(self):
        y = val("y = fillmissing([10 20 NaN 40 50], 'movmean',"
                " [1 0]);").ravel()
        self.assertAlmostEqual(y[2], 20.0, places=12)

    def test_maxgap_float_and_end_single(self):
        y = val("y = fillmissing([0 NaN 10 NaN], 'linear',"
                " 'MaxGap', 2.5);").ravel()
        self.assertEqual(y[1], 5.0)       # interior gap size 2
        self.assertEqual(y[3], 15.0)      # single end gap size 0

    def test_missing_locations(self):
        y = val("y = fillmissing([1 999 3], 'linear',"
                " 'MissingLocations', [false true false]);")
        self.assertEqual(y.tolist(), [[1., 2, 3]])
        with self.assertRaises(EvalError):
            run_source("y = fillmissing([1 NaN 3], 'linear',"
                       " 'MissingLocations', [0 1 0],"
                       " 'MaxGap', 2);")


class TestInterp1CorrectSubset(unittest.TestCase):
    """Pin what interp1 already gets right (defects in header)."""

    def test_linear_extrap_and_fill(self):
        self.assertEqual(
            val("y = interp1([0 1 2], [0 1 4], [-1 0.5 3],"
                " 'linear', 'extrap');").tolist(),
            [[-1., 0.5, 7]])
        y = val("y = interp1([0 1 2], [0 1 4], [-1 0.5 3],"
                " 'linear', -99);").tolist()
        self.assertEqual(y, [[-99., 0.5, -99]])

    def test_pchip_spline_inside_match_scipy(self):
        x = [0., 1, 2, 4]
        v = [0., 1, 1, 3]
        xq = np.array([0.5, 1.5, 3.0])
        for method, ref in (
                ("pchip", PchipInterpolator(x, v)(xq)),
                ("spline", CubicSpline(x, v,
                                       bc_type="not-a-knot")(xq))):
            y = val(f"y = interp1([0 1 2 4], [0 1 1 3],"
                    f" [0.5 1.5 3], '{method}');").ravel()
            self.assertTrue(close(y, ref), (method, y, ref))

    def test_decreasing_x_and_matrix_v(self):
        self.assertEqual(
            val("y = interp1([2 1 0], [4 1 0], 0.5);").tolist(),
            [[0.5]])
        self.assertEqual(
            val("y = interp1([0 1], [0 1; 10 11], [0.5 0.25]);")
            .tolist(), [[5., 6], [2.5, 3.5]])

    def test_duplicate_x_errors_and_nan_query(self):
        with self.assertRaises(EvalError):
            run_source("y = interp1([0 1 1 2], [0 1 9 4], 0.5);")
        y = val("y = interp1([0 1], [0 2], [NaN 0.5]);").ravel()
        self.assertTrue(math.isnan(y[0]) and y[1] == 1.0)


class TestFillmissingFuzz(unittest.TestCase):
    def test_seeded_differential_fuzz(self):
        total = mismatches = 0
        methods = ["constant", "previous", "next", "nearest",
                   "linear", "spline", "pchip", "makima",
                   "movmean", "movmedian"]
        for seed in (142101, 142102):
            rng = np.random.default_rng(seed)
            for _trial in range(1300):
                method = methods[int(rng.integers(0, 10))]
                kind = int(rng.integers(0, 3))
                n = int(rng.integers(3, 14))
                if kind == 0:
                    A = rng.normal(0, 3, (1, n))
                    dim_default = 2
                elif kind == 1:
                    A = rng.normal(0, 3, (n, 1))
                    dim_default = 1
                else:
                    A = rng.normal(0, 3,
                                   (n, int(rng.integers(2, 4))))
                    dim_default = 1
                dim = dim_default
                if rng.random() < 0.25:
                    dim = 1 if dim_default == 2 else 2
                L = A.shape[0] if dim == 1 else A.shape[1]
                if L < 3:
                    continue
                A = A.copy()
                A[rng.random(A.shape) < 0.35] = np.nan
                xs = np.cumsum(rng.uniform(0.3, 2.5, L)) \
                    if rng.random() < 0.5 \
                    else np.arange(1, L + 1, dtype=float)
                use_xs = not np.array_equal(
                    xs, np.arange(1, L + 1, dtype=float))
                const = float(rng.normal(0, 2))
                window = int(rng.integers(1, 7))
                if rng.random() < 0.2:
                    window = (int(rng.integers(0, 4)),
                              int(rng.integers(0, 4)))
                endv = ["extrap", "none", "nearest", "previous",
                        "next", "linear", 7.5][
                            int(rng.integers(0, 7))]
                maxgap = None if rng.random() < 0.6 \
                    else float(rng.uniform(0, 6))
                args = [A.copy(), method]
                if method == "constant":
                    args.append(np.array([[const]]))
                if method in ("movmean", "movmedian"):
                    args.append(np.array([[float(window)]])
                                if np.isscalar(window)
                                else np.array([window], float))
                if dim != dim_default:
                    args.append(np.array([[float(dim)]]))
                if use_xs:
                    args += ["SamplePoints", xs.reshape(1, -1)]
                if endv != "extrap" or rng.random() < 0.5:
                    args += ["EndValues",
                             np.array([[endv]])
                             if isinstance(endv, float) else endv]
                if maxgap is not None:
                    args += ["MaxGap", np.array([[maxgap]])]
                total += 1
                got = np.asarray(FM(IT, args), float)
                want = _reference(A, method, const, window, endv,
                                  maxgap, xs, dim)
                if not close(got, want):
                    mismatches += 1
        self.assertEqual(total, 2068)
        self.assertEqual(mismatches, 0)


if __name__ == "__main__":
    unittest.main()
