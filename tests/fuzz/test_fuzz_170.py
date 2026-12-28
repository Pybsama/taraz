#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 170 guard: seeded differential fuzz, corrcoef/cov family.

Witness: 5,958 seeded cases (seeds 170170 / 2718 / 42) against
NumPy (np.cov), SciPy (scipy.stats.pearsonr + Fisher-z bounds)
and the MathWorks corrcoef/cov contract (pages read 2026-12-24):
2,853 mismatches before any fix, attributed exactly:

  corr_mat        780/780  P diagonal 0 (or NaN) instead of 1
  corr_rows       660/660  same diagonal defect, off-diagonal clean
  corr_alpha_edge 360/360  180 diagonal-only + 180 Alpha 0/1 rejected
  corr_complex    420/420  complex R rejected (contract: supported;
                           only P/RL/RU are invalid when R is complex)
  cov_nanflag     441/660  'includenan' (220) and 'partialrows' (221)
                           rejected; 'omitrows' clean
  cov_complex_nan 162/162  nanflag rejected, and 'omitrows' silently
                           not applied to complex data
  edge_contract    18/42   cov([]), constant-vector corrcoef,
                           scalar-pair corrcoef (6 per seed)
  validation       12/36   A/B size mismatch accepted (cov+corrcoef),
                           duplicate name-value accepted, string
                           name-value rejected (4 per seed)
  clean: cov_mat 780, cov_pair 450, cov_vec 150, cov_complex 318,
         cov_extreme 360, corr_extreme 360, corr_complex_p_err 420.

corrcoef and cov are core builtins in mr.py and ext_*.py
modules cannot override a core builtin (_load_extensions
raises RuntimeError on a name collision; same wall as steps
142/166), so no ext_fuzz170.py was created -- registering
either name would break import for every user.  The fix was
applied in mr.py (_cov_builtin / _corrcoef_builtin /
_corr_pair / _name_value) in the coordinator follow-up and
the defect tests below assert the corrected behaviour.
Fix recipe, defect by defect:

  1. P/RL/RU diagonal is all ones (MathWorks: "The diagonal
     entries are all ones"), even for a constant/NaN column
     whose R row/column is NaN.  Currently P diag is 0 or NaN
     and RL/RU diag is NaN for a constant column.
     [R,P] = corrcoef([1 2;3 5;4 4;6 8])  P(1,1): 0 -> 1
  2. cov nanflag accepts 'includenan' (default) and
     'partialrows' (pairwise row omission per column pair,
     diagonal from that column's non-NaN rows), in the forms
     cov(A,flag), cov(A,w,flag), cov(A,B,flag), cov(A,B,w,flag).
     cov([1 2;3 NaN;4 4],'partialrows')  error -> [7/3 3; 3 2]
  3. cov 'omitrows' applies to complex data too (the
     `not np.iscomplexobj(mat)` guard drops it silently).
  4. corrcoef accepts complex A/B and returns complex R =
     C ./ sqrt(diag(C)*diag(C)') from the Hermitian cov;
     requesting P/RL/RU when R has complex elements is an
     error.  Rows modes apply on NaN rows as for real data.
  5. 'Alpha' accepts the endpoints 0 and 1 (documented range
     0 through 1): Alpha=0 gives RL=-1, RU=1 off-diagonal
     (RL=RU=r when |r|=1); Alpha=1 gives RL=RU=R.
  6. cov([]) returns NaN (scalar), not a 0-by-0 empty.
  7. corrcoef of a vector returns 1 even when constant or
     holding NaN; corrcoef(a,b) for scalars returns ones(2)
     when a ~= b and NaN(2) when a == b.
     corrcoef([2 2 2])  NaN -> 1 ; corrcoef(1,2)  NaN(2) -> ones(2)
  8. cov(A,B)/corrcoef(A,B) require A and B the same size
     (vectors of equal length in either orientation are the
     documented pair form); a matrix against a reshaped
     vector of equal numel is an error, not a silent ravel.
     Note the intentional Taraz weighted-cov extension
     cov(A,wvec) (test_mr.py) is untouched by this: it only
     fires where B is a vector of length size(A,1) and A is a
     matrix, a form MATLAB rejects either way.
  9. Duplicate name-value pairs are an error, and string
     scalars ("Rows","complete") are accepted as name/value
     like char vectors (mean(...,\"omitnan\") already does).
"""
import math
import unittest
import warnings

import numpy as np
from scipy import stats as st

import mr


def run(src):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return mr.run_source(src).env


def lit(A):
    A = np.asarray(A)
    rows = []
    for row in np.atleast_2d(A):
        cells = []
        for v in row:
            if np.iscomplexobj(A):
                cells.append(f"({float(v.real)!r}+{float(v.imag)!r}i)")
            elif np.isnan(v):
                cells.append("NaN")
            else:
                cells.append(repr(float(v)))
        rows.append(" ".join(cells))
    return "[" + ";".join(rows) + "]"


def vals(src, *names):
    e = run(src)
    return [np.asarray(e[n]) for n in names]


class TestCorrCovPassing(unittest.TestCase):
    """Seeded replay of the categories that already match the
    independent reference (off-diagonal P/CI included)."""

    def test_cov_matrix_vs_numpy(self):
        rng = np.random.default_rng(170170)
        for _ in range(60):
            n = int(rng.integers(2, 31)); p = int(rng.integers(1, 7))
            A = rng.normal(size=(n, p)) * 10 ** rng.uniform(-6, 6)
            if p > 1:
                A[:, 1:] += A[:, [0]]
            w = int(rng.integers(0, 2))
            (c,) = vals(f"c=cov({lit(A)},{w});", "c")
            ref = np.cov(A, rowvar=False, ddof=1 - w)
            np.testing.assert_allclose(c, np.atleast_2d(ref),
                                       rtol=1e-8, atol=1e-12)

    def test_cov_omitrows_and_complex(self):
        rng = np.random.default_rng(2718)
        for _ in range(40):
            A = rng.normal(size=(12, 3))
            A[rng.random(A.shape) < 0.25] = np.nan
            (c,) = vals(f"c=cov({lit(A)},'omitrows');", "c")
            sub = A[~np.any(np.isnan(A), axis=1)]
            ref = np.cov(sub, rowvar=False) if len(sub) > 1 \
                else np.zeros((3, 3)) if len(sub) == 1 \
                else np.full((3, 3), np.nan)
            np.testing.assert_allclose(c, ref, rtol=1e-9,
                                       atol=1e-12, equal_nan=True)
            Z = rng.normal(size=(9, 2)) + 1j * rng.normal(size=(9, 2))
            (c,) = vals(f"c=cov({lit(Z)});", "c")
            # MATLAB: C = (Z-mean)'*(Z-mean)/(n-1), conjugate
            # transpose -- np.cov conjugates the other factor and
            # returns the transpose, so it is not the reference here.
            zc = Z - Z.mean(axis=0)
            np.testing.assert_allclose(c, zc.conj().T @ zc / 8,
                                       rtol=1e-9, atol=1e-12)

    def test_corrcoef_offdiag_vs_scipy(self):
        rng = np.random.default_rng(42)
        for _ in range(60):
            n = int(rng.integers(4, 31))
            A = rng.normal(size=(n, 3))
            A[:, 1] += A[:, 0]
            r, p, rl, ru = vals(
                f"[r,p,rl,ru]=corrcoef({lit(A)},'Alpha',0.01);",
                "r", "p", "rl", "ru")
            for i in range(3):
                self.assertEqual(r[i, i], 1.0)
                for j in range(3):
                    if i == j:
                        continue
                    rr, pp = st.pearsonr(A[:, i], A[:, j])
                    half = st.norm.ppf(0.995) / math.sqrt(n - 3)
                    self.assertAlmostEqual(r[i, j], rr, places=10)
                    self.assertAlmostEqual(p[i, j], pp, places=10)
                    self.assertAlmostEqual(
                        rl[i, j], np.tanh(np.arctanh(rr) - half),
                        places=10)
                    self.assertAlmostEqual(
                        ru[i, j], np.tanh(np.arctanh(rr) + half),
                        places=10)

    def test_corrcoef_rows_modes(self):
        rng = np.random.default_rng(170170)
        for _ in range(40):
            A = rng.normal(size=(14, 3))
            A[rng.random(A.shape) < 0.25] = np.nan
            for rows in ("all", "complete", "pairwise"):
                (r,) = vals(
                    f"r=corrcoef({lit(A)},'Rows','{rows}');", "r")
                M = A[~np.any(np.isnan(A), axis=1)] \
                    if rows == "complete" else A
                for i in range(3):
                    for j in range(3):
                        if i == j:
                            continue
                        if rows == "pairwise":
                            ok = ~np.isnan(A[:, i]) & ~np.isnan(A[:, j])
                            x, y = A[ok, i], A[ok, j]
                        else:
                            x, y = M[:, i], M[:, j]
                        if len(x) < 2 or np.any(np.isnan(x)) \
                                or np.any(np.isnan(y)) \
                                or np.std(x) == 0 or np.std(y) == 0:
                            self.assertTrue(np.isnan(r[i, j]))
                        else:
                            self.assertAlmostEqual(
                                r[i, j], st.pearsonr(x, y)[0],
                                places=10)

    def test_extreme_scale_and_p_complex_error(self):
        for s in ("1e150", "1e-150", "1e200", "1e-200"):
            (r,) = vals(f"r=corrcoef([{s} 2;3*{s} 5;4*{s} 4]);", "r")
            self.assertAlmostEqual(r[0, 1], 0.7857142857142858,
                                   places=12)
        with self.assertRaises(Exception):
            run("[r,p]=corrcoef([1+1i;2+2i;3+1i],[1;2;4]);")


class TestCorrCovDefects170(unittest.TestCase):
    """Correct MATLAB behaviour after the mr.py fix (see the
    module docstring for the pre-fix mismatch counts)."""

    def test_p_rl_ru_diagonal_ones(self):
        r, p, rl, ru = vals(
            "[r,p,rl,ru]=corrcoef([1 2;3 5;4 4;6 8]);",
            "r", "p", "rl", "ru")
        np.testing.assert_array_equal(np.diag(p), [1.0, 1.0])
        r, p, rl, ru = vals(
            "[r,p,rl,ru]=corrcoef([1 1;2 1;3 1;4 1]);",
            "r", "p", "rl", "ru")
        np.testing.assert_array_equal(np.diag(p), [1.0, 1.0])
        np.testing.assert_array_equal(np.diag(rl), [1.0, 1.0])
        np.testing.assert_array_equal(np.diag(ru), [1.0, 1.0])

    def test_cov_includenan_partialrows(self):
        (c,) = vals("c=cov([1 2;3 NaN;4 4],'partialrows');", "c")
        np.testing.assert_allclose(c, [[7 / 3, 3.0], [3.0, 2.0]])
        (c,) = vals("c=cov([1 2;3 NaN;4 4],'includenan');", "c")
        self.assertTrue(np.isnan(c[0, 1]))
        (c,) = vals("c=cov([1 2;3 NaN;4 4],1,'partialrows');", "c")
        np.testing.assert_allclose(c, [[14 / 9, 1.5], [1.5, 1.0]])

    def test_cov_complex_omitrows(self):
        (c,) = vals("c=cov([1+1i NaN;2+2i 3;3+1i 4],'omitrows');",
                    "c")
        Z = np.array([[2 + 2j, 3], [3 + 1j, 4]])
        zc = Z - Z.mean(axis=0)
        ref = zc.conj().T @ zc
        np.testing.assert_allclose(c, ref)

    def test_corrcoef_complex_r(self):
        (r,) = vals("r=corrcoef([1+1i;2+2i;3+1i],[1;2;4]);", "r")
        Z = np.column_stack([[1 + 1j, 2 + 2j, 3 + 1j], [1, 2, 4]])
        zc = Z - Z.mean(axis=0)
        C = zc.conj().T @ zc / 2
        ref = C / np.sqrt(np.outer(np.diag(C), np.diag(C)))
        np.testing.assert_allclose(r, ref)

    def test_alpha_endpoints(self):
        r, p, rl, ru = vals(
            "[r,p,rl,ru]=corrcoef([1 2;3 5;4 4;6 8],'Alpha',0);",
            "r", "p", "rl", "ru")
        self.assertEqual((rl[0, 1], ru[0, 1]), (-1.0, 1.0))
        r, p, rl, ru = vals(
            "[r,p,rl,ru]=corrcoef([1 2;3 5;4 4;6 8],'Alpha',1);",
            "r", "p", "rl", "ru")
        self.assertEqual((rl[0, 1], ru[0, 1]), (r[0, 1], r[0, 1]))

    def test_cov_empty_nan(self):
        (c,) = vals("c=cov([]);", "c")
        self.assertEqual(c.shape, (1, 1))
        self.assertTrue(np.isnan(c[0, 0]))

    def test_corrcoef_vector_and_scalars(self):
        for src, want in (("r=corrcoef([2 2 2]);", [[1.0]]),
                          ("r=corrcoef([1 NaN 3]);", [[1.0]]),
                          ("r=corrcoef(1,2);", [[1.0, 1.0],
                                                [1.0, 1.0]])):
            (r,) = vals(src, "r")
            np.testing.assert_array_equal(r, want)
        (r,) = vals("r=corrcoef(2,2);", "r")
        self.assertTrue(np.all(np.isnan(r)))

    def test_ab_same_size(self):
        with self.assertRaises(Exception):
            run("c=cov([1 2;3 4],[5 6 7 8]);")
        with self.assertRaises(Exception):
            run("r=corrcoef([1 2;3 4],[5 6 7 8]);")

    def test_name_value_duplicate_and_string(self):
        with self.assertRaises(Exception):
            run("r=corrcoef([1 2;3 5],'Rows','complete',"
                "'Rows','all');")
        (r,) = vals('r=corrcoef([1 2;3 5;4 4],"Rows","complete");',
                    "r")
        self.assertAlmostEqual(r[0, 1], 0.7857142857142858,
                               places=12)


if __name__ == "__main__":
    unittest.main()
