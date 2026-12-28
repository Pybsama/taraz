#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 166 guard: seeded differential fuzz, quantile family
(prctile / quantile / iqr / mad; pctile is not a MATLAB function
and is absent, correctly).

Witness: 27,432 seeded cases (seeds 166166 / 2718 / 42) against
the MathWorks contract, cross-checked with NumPy
method='hazen' (reference == hazen on 200 finite cross-checks):
sorted sample mapped to (k-0.5)/n ("midpoint", pre-R2025a
"exact"), linear interpolation, min/max clamped outside; NaN
treated as missing and REMOVED by default in all four functions
(quantile/prctile/iqr/mad docs); quantile(A,n) for integer n>1
gives the n evenly spaced probabilities k/(n+1); 'Method'
midpoint/exact/inclusive ((k-1)/(n-1)) / exclusive (k/(n+1))
since R2025a.  Cover: vector/matrix, dim 1/2/'all'/vecdim,
p edges 0/100 and knots, p vectors, NaN, empty, scalar,
constant, ties, integer data, unsorted, scales 1e-300..1e300.

Result: 19,221 / 27,432 mismatches before the fix; the
coordinator applied the fix recipe below in mr.py in the same
run (step 166) and every defect test now passes un-marked.
Originally NOT fixed in this lane:
all four names are core builtins in mr.py and ext_*.py modules
cannot override a core builtin (_load_extensions raises on a
name collision; same wall as step 142).  No ext_fuzz166.py was
created -- registering any of these names would break import.
Defect classes, minimal repros (Taraz -> MATLAB):

  1. Wrong plotting position (type-7 / Excel instead of
     Hazen): _quantile1 uses pos = p*(n-1); MATLAB uses
     pos = p*n - 0.5 clamped to [0, n-1].
     prctile([1 2 3 4],25)      1.75 -> 1.5
     quantile([1 2 3 4],0.75)   3.25 -> 3.5
     iqr([1 2 3 4])             1.5  -> 2
     iqr(reshape(1:24,3,4,2),'all') 11.5 -> 12 (doc example)
     Counts: prctile_vec 800/1260, quantile_vec values
     787/1260, iqr_vec 709/1260, prctile_mat values
     4823/6300, iqr_mat 2945/3780 (incl. NaN class below).
     p = 0 / 50 / 100, median and mad(flag=1) are unaffected
     (the two rules coincide at p=0.5 and at the clamps).
  2. NaN not removed by default (all four return NaN;
     MATLAB removes NaN -- there is no nanflag in the
     contract, Taraz's 'omitnan'/'includenan' are extras):
     prctile([1 NaN 3],50)  NaN -> 2
     iqr([1 NaN 3 4])       NaN -> 2.25
     mad([1 NaN 3])         NaN -> 1 ; mad([1 NaN 3],1) NaN -> 1
     Counts: nan_prctile/nan_quantile/nan_iqr 1187/1197 each,
     nan_mad 2320/2394, mad_mat 1205/3780 (NaN matrices only;
     mad0_vec and mad1_vec are 0/1260 without NaN).
  3. quantile(A,n), integer n>1, rejected:
     quantile([1 2 3 4],3)  error -> [1.5 2.5 3.5]
     Count: 1260/1260.
  4. 'Method' name-value rejected (midpoint/exact/inclusive/
     exclusive): quantile([6 3 2 10 1],0.4,'Method',
     'inclusive') error -> 2.6 (doc example; midpoint 2.5,
     exclusive 2.4).  Count: 8/8 probes.
  5. Output orientation follows A, not p (vector A: y is the
     same size as p), and 'all' with a p vector returns a row
     where MATLAB returns a column:
     prctile([1 2 3 4],[25;75])        1x2 -> 2x1
     quantile([1;2;3;4],[0.25 0.75])   2x1 -> 1x2
     prctile([1 2;3 4],[25 75],'all')  1x2 -> 2x1 (doc: 2x1)
  6. mad flag 0 at opposite-sign extremes:
     mad([-1e308 1e308])  NaN (+RuntimeWarning) -> 1e308
     (iqr([-1e308 1e308]) 1e308 -> Inf follows from class 1:
     Hazen quartiles are the two data values themselves.)

Fix recipe for the mr.py owner (one place, then re-run this
file -- the expectedFailure tests below flip to unexpected
success and must be un-marked):
  * _quantile1: pos = clip(p*n - 0.5, 0, n-1).  Callers to
    re-check: median (p=0.5, unchanged), iqr, prctile/quantile,
    mad flag 1 (p=0.5, unchanged), qqplot quartiles (MATLAB
    boxplot/qqplot quartiles follow the prctile definition),
    and the two later callers at the distribution-object and
    boxplot sites.
  * NaN removal must be per-function (prctile/quantile/iqr/
    mad default omit), NOT inside _quantile1: median's MATLAB
    default is includenan.
  * quantile: scalar integer n>1 -> probs k/(n+1); 'Method'
    name-value for quantile and prctile; orientation/'all'
    shape per class 5; mad flag 0 scaled deviations (the
    _accurate_dev shift overflows for opposite-sign extremes).

This guard pins the correct subset (mad both flags without
NaN, prctile/quantile at p=0/50/100, constant/scalar/empty/
all-NaN, invalid-p errors) plus a seeded replay, and each
former defect class as a plain regression test.
"""
import unittest
import warnings

import numpy as np

import mr


def val(src):
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        return np.asarray(mr.run_source(src + ";").env["y"], float)


def ref_q(x, probs):
    x = np.asarray(x, float).ravel()
    x = x[~np.isnan(x)]
    probs = np.atleast_1d(np.asarray(probs, float))
    if x.size == 0:
        return np.full(probs.shape, np.nan)
    xs = np.sort(x)
    n = xs.size
    pos = np.clip(probs * n - 0.5, 0, n - 1)
    lo = np.floor(pos).astype(int)
    hi = np.minimum(lo + 1, n - 1)
    f = pos - lo
    with np.errstate(all="ignore"):
        diff = xs[hi] - xs[lo]
        out = np.where(np.isfinite(diff), xs[lo] + f * diff,
                       (1 - f) * xs[lo] + f * xs[hi])
    return np.where(f == 0, xs[lo], out)


def ref_mad(x, flag):
    x = np.asarray(x, float).ravel()
    x = x[~np.isnan(x)]
    if x.size == 0:
        return np.nan
    if flag == 1:
        med = ref_q(x, [0.5])[0]
        return ref_q(np.abs(x - med), [0.5])[0]
    xl = x.astype(np.longdouble)
    return float(np.sum(np.abs(xl - np.sum(xl) / xl.size))
                 / xl.size)


def lit(v):
    return "[" + " ".join(repr(float(t)) for t in np.ravel(v)) + "]"


class CorrectSubset(unittest.TestCase):
    def test_prctile_edges_and_median(self):
        # p=0/50/100 coincide under both plotting positions
        for src, exp in [
                ("y=prctile([4 1 3 2],[0 50 100])", [[1, 2.5, 4]]),
                ("y=quantile([4 1 3 2],[0 0.5 1])", [[1, 2.5, 4]]),
                ("y=prctile([5],[0 50 100])", [[5, 5, 5]]),
                ("y=prctile([7 7 7],[25 75])", [[7, 7]]),
                ("y=iqr([7 7 7])", [[0]]),
                ("y=iqr(5)", [[0]]),
                ("y=mad([1 2 3 4])", [[1]]),
                ("y=mad([1 2 3 4],1)", [[1]]),
                ("y=mad(5,1)", [[0]])]:
            np.testing.assert_allclose(val(src), exp, rtol=1e-12)

    def test_empty_and_all_nan(self):
        for src in ("y=prctile([],50)", "y=quantile([],0.5)",
                    "y=iqr([])", "y=mad([])",
                    "y=prctile([NaN NaN],50)", "y=iqr([NaN NaN])",
                    "y=mad([NaN NaN],1)"):
            self.assertTrue(np.isnan(val(src)).all(), src)

    def test_invalid_p_errors(self):
        for src in ("y=prctile([1 2],101)", "y=prctile([1 2],-1)",
                    "y=quantile([1 2],1.5)",
                    "y=quantile([1 2],-0.1)",
                    "y=mad([1 2],2)"):
            with self.assertRaises(Exception, msg=src):
                val(src)

    def test_seeded_mad_and_median_replay(self):
        # mad (both flags, no NaN) and the p=0.5 knot were
        # 0-mismatch classes in the 27,432-case fuzz
        for seed in (166166, 2718, 42):
            rng = np.random.default_rng(seed)
            for trial in range(60):
                n = int(rng.integers(1, 41))
                kind = trial % 4
                if kind == 0:
                    x = rng.normal(0, 3, n)
                elif kind == 1:
                    x = rng.integers(-3, 4, n).astype(float)
                elif kind == 2:
                    x = rng.normal(size=n) * 1e150
                else:
                    x = rng.normal(size=n) * 1e-300
                rng.shuffle(x)
                for flag in (0, 1):
                    got = val(f"y=mad({lit(x)},{flag})")[0, 0]
                    exp = ref_mad(x, flag)
                    self.assertAlmostEqual(
                        got / exp if exp else got, 1.0 if exp else 0.0,
                        places=9)
                got = val(f"y=prctile({lit(x)},[0 50 100])")
                exp = ref_q(x, [0, 0.5, 1]).reshape(1, -1)
                np.testing.assert_allclose(
                    got, exp, rtol=1e-9, atol=1e-290)


class Defects166(unittest.TestCase):
    """Each test states the MATLAB result for one former
    defect class in the module docstring."""

    def test_hazen_plotting_position(self):
        np.testing.assert_allclose(
            val("y=prctile([1 2 3 4],[25 75])"), [[1.5, 3.5]])
        np.testing.assert_allclose(
            val("y=quantile([1 2 3 4],0.25)"), [[1.5]])
        np.testing.assert_allclose(val("y=iqr([1 2 3 4])"), [[2]])

    def test_nan_removed_by_default(self):
        np.testing.assert_allclose(
            val("y=prctile([1 NaN 3],50)"), [[2]])
        np.testing.assert_allclose(
            val("y=quantile([1 NaN 3],0.5)"), [[2]])
        # cleaned sample [1 3 4]: Hazen quartiles 1.5 / 3.75
        # (NumPy method='hazen' agrees); lane hand value 2.5
        # was corrected by the coordinator against that check
        np.testing.assert_allclose(val("y=iqr([1 NaN 3 4])"),
                                   [[2.25]])
        np.testing.assert_allclose(val("y=mad([1 NaN 3])"), [[1]])
        np.testing.assert_allclose(val("y=mad([1 NaN 3],1)"),
                                   [[1]])

    def test_quantile_integer_n(self):
        np.testing.assert_allclose(
            val("y=quantile([1 2 3 4],3)"), [[1.5, 2.5, 3.5]])

    def test_method_name_value(self):
        # MathWorks doc example, x = [6 3 2 10 1], p = 0.4
        for method, exp in (("midpoint", 2.5), ("exact", 2.5),
                            ("inclusive", 2.6), ("exclusive", 2.4)):
            np.testing.assert_allclose(
                val(f"y=quantile([6 3 2 10 1],0.4,"
                    f"'Method','{method}')"), [[exp]])

    def test_orientation_and_all_shape(self):
        self.assertEqual(
            val("y=prctile([1 2 3 4],[25;75])").shape, (2, 1))
        self.assertEqual(
            val("y=quantile([1;2;3;4],[0.25 0.75])").shape,
            (1, 2))
        self.assertEqual(
            val("y=prctile([1 2;3 4],[25 75],'all')").shape,
            (2, 1))

    def test_mad0_opposite_extremes(self):
        np.testing.assert_allclose(
            val("y=mad([-1e308 1e308])"), [[1e308]], rtol=1e-12)


if __name__ == "__main__":
    unittest.main()
