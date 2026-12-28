#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 313 guard (Lane 1): stats-test defects D1-D8 from
fuzz310-fa.md (93 mismatches / 1,418 elements after
ext_fuzz310), closed in ext_compat313.py.

References are independent of the implementation: SciPy
(bartlett, levene, ttest_1samp, chi2, f), hand-derived
formulas (anova2 sums of squares, Friedman with replicates
ranked within blocks), brute-force enumeration of all
labelings for the exact two-sample KS p-value, residual
regression for partialcorr, and the published MATLAB/Octave
popcorn example friedman(popcorn, 3): Columns SS 99.75,
Interaction SS 0.0833, Error SS 16.1667, Total SS 116,
Chi-sq 13.7586, p 0.0010289.
"""
import itertools
import os
import sys
import unittest

import numpy as np
from scipy import stats as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import mr  # noqa: E402


def env(src):
    return mr.run_source(src).env


def val(src, var="x"):
    return np.asarray(env(src)[var], dtype=complex)


class TestD1D2Anova2(unittest.TestCase):
    M = np.array([[1, 4], [2, 6], [3, 5]], float)

    def ref_p(self):
        M = self.M
        gm = M.mean()
        ss_c = 3 * ((M.mean(0) - gm) ** 2).sum()
        ss_r = 2 * ((M.mean(1) - gm) ** 2).sum()
        ss_e = ((M - gm) ** 2).sum() - ss_c - ss_r
        return [st.f.sf((ss_c / 1) / (ss_e / 2), 1, 2),
                st.f.sf((ss_r / 2) / (ss_e / 2), 2, 2)]

    def test_d1_reps1_p_two_elements(self):
        got = val("[p,t,s]=anova2([1 4;2 6;3 5]); x=p;")
        self.assertEqual(got.shape, (1, 2))
        np.testing.assert_allclose(got, [self.ref_p()],
                                   atol=1e-10)
        # explicit reps=1 same
        got = val("[p,t]=anova2([1 4;2 6;3 5],1); x=p;")
        np.testing.assert_allclose(got, [self.ref_p()],
                                   atol=1e-10)

    def test_d2_displayopt(self):
        for opt in ("'off'", "'on'"):
            got = val(f"[p,t]=anova2([1 4;2 6;3 5],1,{opt});"
                      " x=p;")
            np.testing.assert_allclose(got, [self.ref_p()],
                                       atol=1e-10)
        with self.assertRaises(Exception):
            env("[p,t]=anova2([1 4;2 6;3 5],1,'maybe');")

    def test_reps2_unchanged_three_elements(self):
        got = val("[p,t,s]=anova2([1 4;2 6;3 5;2 5;4 7;5 6],2);"
                  " x=p;")
        self.assertEqual(got.shape, (1, 3))
        np.testing.assert_allclose(
            got, [[0.0013107319180393207, 0.01834465498274218,
                   0.4640327615722869]], atol=1e-12)


def friedman_reps_ref(X, reps):
    """Rank within each block of reps rows; Q from rank sums
    with the standard tie correction."""
    X = np.asarray(X, float)
    rows, c = X.shape
    b = rows // reps
    R = np.zeros(c)
    tie = 0.0
    for j in range(b):
        blk = X[j * reps:(j + 1) * reps]
        R += st.rankdata(blk.ravel()).reshape(reps, c).sum(0)
        _, counts = np.unique(blk, return_counts=True)
        tie += float((counts ** 3 - counts).sum())
    E = b * reps * (reps * c + 1) / 2
    q = 12 * ((R - E) ** 2).sum() / (b * reps ** 2 * c
                                     * (reps * c + 1))
    q /= 1 - tie / (b * ((reps * c) ** 3 - reps * c))
    return st.chi2.sf(q, c - 1), q, R / (b * reps)


class TestD3FriedmanReps(unittest.TestCase):
    def test_reps2(self):
        X = [[1, 2], [3, 4], [5, 6], [2, 1]]
        p, q, mr_ = friedman_reps_ref(X, 2)
        got = val("[p,t,s]=friedman([1 2;3 4;5 6;2 1],2,'off');"
                  " x=[p s.meanranks s.n];")
        np.testing.assert_allclose(got, [[p, *mr_, 2]],
                                   atol=1e-10)

    def test_popcorn_published(self):
        # MATLAB/Octave popcorn example, reps=3
        src = ("[p,t,s]=friedman([5.5 4.5 3.5;5.5 4.5 4;"
               "6 4 3;6.5 5 4;7 5.5 5;7 5 4.5],3,'off');")
        got = val(src + " x=[p t{2,2} t{3,2} t{4,2} t{5,2}"
                        " t{2,5} s.meanranks];")
        np.testing.assert_allclose(
            got, [[0.0010289, 99.75, 0.0833333, 16.16667, 116,
                   13.7586, 8.0, 4.75, 2.25]],
            atol=1e-4)

    def test_reps1_unchanged_and_invalid(self):
        M = np.array([[1, 2, 3], [3, 4, 2], [5, 6, 4],
                      [2, 1, 3]], float)
        r = st.friedmanchisquare(M[:, 0], M[:, 1], M[:, 2])
        got = val("[p,t,s]=friedman([1 2 3;3 4 2;5 6 4;2 1 3],"
                  "1,'off'); x=p;")
        np.testing.assert_allclose(got, [[r.pvalue]],
                                   atol=1e-10)
        for bad in ("[p,t]=friedman([1 2;3 4;5 6],2,'off');",
                    "[p,t]=friedman([1 2;3 4],0,'off');",
                    "[p,t]=friedman([1 2;3 4],1.5,'off');",
                    "[p,t]=friedman([1 2;3 4;5 6;2 1],2,'maybe');"):
            with self.assertRaises(Exception, msg=bad):
                env(bad)


def ks_exact_enum(a, b, tail):
    a, b = list(a), list(b)
    vals = sorted(a + b)
    n, m = len(a), len(b)

    def dplus_dminus(idxa):
        sa = [vals[i] for i in idxa]
        sb = [vals[i] for i in range(n + m) if i not in idxa]
        fa = np.array([np.mean(np.array(sa) <= v) for v in vals])
        fb = np.array([np.mean(np.array(sb) <= v) for v in vals])
        return np.max(fa - fb), np.max(fb - fa)

    # observed: a occupies its positions in the pooled order
    pooled = sorted([(v, 0) for v in a] + [(v, 1) for v in b])
    obs_idx = {i for i, (_, g) in enumerate(pooled) if g == 0}
    dp_o, dm_o = dplus_dminus(obs_idx)
    cnt = tot = 0
    for idxa in itertools.combinations(range(n + m), n):
        dp, dm = dplus_dminus(set(idxa))
        tot += 1
        if tail == "unequal":
            cnt += max(dp, dm) >= max(dp_o, dm_o) - 1e-12
        elif tail == "larger":
            cnt += dp >= dp_o - 1e-12
        else:
            cnt += dm >= dm_o - 1e-12
    return cnt / tot


class TestD4Kstest2Exact(unittest.TestCase):
    def test_exact_off_is_asymptotic(self):
        a = val("[h,p,k]=kstest2([1 2 3 9],[4 5 6 7]);"
                " x=[h p k];")
        b = val("[h,p,k]=kstest2([1 2 3 9],[4 5 6 7],"
                "'Exact','off'); x=[h p k];")
        np.testing.assert_allclose(a, b, atol=1e-12)

    def test_exact_on_vs_enumeration(self):
        x, y = [1, 2, 3, 9], [4, 5, 6, 7]
        for tail in ("unequal", "larger", "smaller"):
            ref = ks_exact_enum(x, y, tail)
            got = val(f"[h,p,k]=kstest2([1 2 3 9],[4 5 6 7],"
                      f"'Tail','{tail}','Exact','on');"
                      " x=[h p];")
            np.testing.assert_allclose(
                got, [[ref < 0.05, ref]], atol=1e-10,
                err_msg=tail)

    def test_exact_invalid(self):
        with self.assertRaises(Exception):
            env("[h,p,k]=kstest2([1 2 3],[4 5 6],"
                "'Exact','maybe');")


class TestD5LillietestForms(unittest.TestCase):
    X = "[1 2 3 4 5 6 7 8]"

    def test_positional(self):
        ref = val(f"[h,p,k,c]=lillietest({self.X},'Alpha',0.01,"
                  "'Distribution','norm'); x=[h p k c];")
        got = val(f"[h,p,k,c]=lillietest({self.X},0.01,'norm');"
                  " x=[h p k c];")
        np.testing.assert_allclose(got, ref, atol=1e-12)
        got = val(f"[h,p,k,c]=lillietest({self.X},0.01,'norm',"
                  "0.001); x=[h p k c];")
        np.testing.assert_allclose(got, ref, atol=1e-12)
        got = val(f"[h,p,k,c]=lillietest({self.X},0.01);"
                  " x=[h p k c];")
        np.testing.assert_allclose(got, ref, atol=1e-12)

    def test_long_distribution_names(self):
        for long, short in (("normal", "norm"),
                            ("exponential", "exp"),
                            ("extreme value", "ev")):
            ref = val(f"[h,p,k,c]=lillietest({self.X},"
                      f"'Distribution','{short}');"
                      " x=[h p k c];")
            got = val(f"[h,p,k,c]=lillietest({self.X},"
                      f"'Distribution','{long}');"
                      " x=[h p k c];")
            np.testing.assert_allclose(got, ref, atol=1e-12,
                                       err_msg=long)
            got = val(f"[h,p,k,c]=lillietest({self.X},0.05,"
                      f"'{long}'); x=[h p k c];")
            np.testing.assert_allclose(got, ref, atol=1e-12,
                                       err_msg=long)

    def test_invalid(self):
        for bad in (f"[h,p]=lillietest({self.X},0.01,'bogus');",
                    f"[h,p]=lillietest({self.X},1.5,'norm');",
                    f"[h,p]=lillietest({self.X},'Distribution',"
                    "'bogus');"):
            with self.assertRaises(Exception, msg=bad):
                env(bad)


def pcorr_resid(A, Z):
    Za = np.column_stack([np.ones(len(A)), Z]) if Z.size \
        else np.ones((len(A), 1))
    res = A - Za @ np.linalg.lstsq(Za, A, rcond=None)[0]
    return np.corrcoef(res.T)


class TestD6Partialcorr(unittest.TestCase):
    X = np.array([[1, 2], [2, 3], [3, 5], [4, 4], [5, 6]],
                 float)
    Z = np.array([[1], [2], [1], [2], [1]], float)

    def test_xz_form_and_pval(self):
        ref = pcorr_resid(self.X, self.Z)
        got = val("x=partialcorr([1 2;2 3;3 5;4 4;5 6],"
                  "[1;2;1;2;1]);")
        np.testing.assert_allclose(got, ref, atol=1e-10)
        r = ref[0, 1]
        df = 5 - 1 - 2
        pv = 2 * st.t.sf(abs(r * np.sqrt(df / (1 - r ** 2))), df)
        got = val("[rho,p]=partialcorr([1 2;2 3;3 5;4 4;5 6],"
                  "[1;2;1;2;1]); x=p;")
        np.testing.assert_allclose(got[0, 1], pv, atol=1e-10)

    def test_options(self):
        Xs = np.apply_along_axis(st.rankdata, 0, self.X)
        Zs = np.apply_along_axis(st.rankdata, 0, self.Z)
        got = val("x=partialcorr([1 2;2 3;3 5;4 4;5 6],"
                  "[1;2;1;2;1],'Type','Spearman');")
        np.testing.assert_allclose(got, pcorr_resid(Xs, Zs),
                                   atol=1e-10)
        # Rows complete drops the NaN row; Tail right halves p
        X2 = np.vstack([self.X, [np.nan, 7]])
        Z2 = np.vstack([self.Z, [2]])
        got = val("x=partialcorr([1 2;2 3;3 5;4 4;5 6;NaN 7],"
                  "[1;2;1;2;1;2],'Rows','complete');")
        np.testing.assert_allclose(got, pcorr_resid(self.X,
                                                    self.Z),
                                   atol=1e-10)
        r = pcorr_resid(self.X, self.Z)[0, 1]
        df = 2
        pr = st.t.sf(r * np.sqrt(df / (1 - r ** 2)), df)
        got = val("[rho,p]=partialcorr([1 2;2 3;3 5;4 4;5 6],"
                  "[1;2;1;2;1],'Tail','right'); x=p;")
        np.testing.assert_allclose(got[0, 1], pr, atol=1e-10)

    def test_x_form_pval_and_xyz_matrix(self):
        M = np.array([[1, 2, 3], [2, 3, 1], [3, 5, 2],
                      [4, 4, 3], [5, 6, 2], [6, 5, 4]], float)
        C = np.corrcoef(M.T)
        Pi = np.linalg.inv(C)
        d = np.sqrt(np.diag(Pi))
        ref = -Pi / np.outer(d, d) + 2 * np.eye(3)
        got = val("[rho,p]=partialcorr([1 2 3;2 3 1;3 5 2;"
                  "4 4 3;5 6 2;6 5 4]); x=rho;")
        np.testing.assert_allclose(got, ref, atol=1e-10)
        # (x, y, Z) with matrix x: rho is cols(x)-by-cols(y)
        got = val("[rho,p]=partialcorr([1 2;2 3;3 5;4 4;5 6],"
                  "[2;3;5;4;6],[1;2;1;2;1]); x=rho;")
        self.assertEqual(got.shape, (2, 1))
        A = np.column_stack([self.X, [2, 3, 5, 4, 6]])
        refm = pcorr_resid(A, self.Z)
        np.testing.assert_allclose(got.ravel(),
                                   [refm[0, 2], refm[1, 2]],
                                   atol=1e-10)

    def test_row_vector_inputs(self):
        # core accepted row-vector x/y in the (x, y, Z) form
        got = val("[r,p]=partialcorr([1 2 3 4 5],"
                  "[2 3 5 4 6],[1;2;1;2;1]); x=r;")
        np.testing.assert_allclose(got, [[0.9400193421607682]],
                                   atol=1e-10)

    def test_invalid(self):
        for bad in ("x=partialcorr([1;2;3],[1;2;3],[1;2]);",
                    "x=partialcorr([1 2;2 3;3 5],[1;2;1],"
                    "'Type','Kendall');",
                    "x=partialcorr([1 2;2 3;3 5],[1;2;1],"
                    "'Rows','some');"):
            with self.assertRaises(Exception, msg=bad):
                env(bad)


class TestD7Dim2Orientation(unittest.TestCase):
    def test_ttest_dim2(self):
        M = np.array([[1, 2, 3], [4, 5, 6]], float)
        hp = [st.ttest_1samp(M[j], 0).pvalue for j in range(2)]
        got = val("[h,p,ci,s]=ttest([1 2 3;4 5 6],0,'Dim',2);"
                  " x=[size(h); size(p); size(ci);"
                  " size(s.tstat)];")
        np.testing.assert_allclose(
            got, [[2, 1], [2, 1], [2, 2], [2, 1]])
        got = val("[h,p]=ttest([1 2 3;4 5 6],0,'Dim',2); x=p;")
        np.testing.assert_allclose(got.ravel(), hp, atol=1e-10)
        # ci rows are [lo hi] per row-test
        got = val("[h,p,ci]=ttest([1 2 3;4 5 6],0,'Dim',2);"
                  " x=ci;")
        lo = [M[j].mean() - st.t.ppf(0.975, 2)
              * M[j].std(ddof=1) / np.sqrt(3) for j in range(2)]
        hi = [M[j].mean() + st.t.ppf(0.975, 2)
              * M[j].std(ddof=1) / np.sqrt(3) for j in range(2)]
        np.testing.assert_allclose(got, np.column_stack([lo, hi]),
                                   atol=1e-10)

    def test_siblings_dim2(self):
        for src in ("[h,p,ci,s]=ttest2([1 2 3;4 5 6],"
                    "[2 3 4;5 6 7],'Dim',2);",
                    "[h,p,ci,z]=ztest([1 2 3;4 5 6],0,1,"
                    "'Dim',2);",
                    "[h,p,ci,s]=vartest([1 2 3;4 5 6],1,"
                    "'Dim',2);",
                    "[h,p,ci,s]=vartest2([1 2 3;4 5 6],"
                    "[2 3 4;5 6 7],'Dim',2);"):
            got = val(src + " x=[size(h); size(p); size(ci)];")
            np.testing.assert_allclose(
                got, [[2, 1], [2, 1], [2, 2]], err_msg=src)

    def test_dim1_unchanged(self):
        got = val("[h,p,ci,s]=ttest([1 4;2 5;3 6],0);"
                  " x=[size(h); size(ci)];")
        np.testing.assert_allclose(got, [[1, 2], [2, 2]])


class TestD8VartestnBartlett(unittest.TestCase):
    G = [[1, 2, 3, 4], [1, 3, 5, 9]]

    def test_bartlett_explicit_and_default(self):
        ref = st.bartlett(*self.G)
        for src in ("[p,s]=vartestn([1 1;2 3;3 5;4 9],"
                    "'TestType','Bartlett','Display','off');",
                    "[p,s]=vartestn([1 1;2 3;3 5;4 9],"
                    "'Display','off');",
                    "[p,s]=vartestn([1 2 3 4 1 3 5 9],"
                    "[1 1 1 1 2 2 2 2],'Display','off');"):
            got = val(src + " x=[p s.chisqstat s.df];")
            np.testing.assert_allclose(
                got, [[ref.pvalue, ref.statistic, 1]],
                atol=1e-10, err_msg=src)

    def test_levene_explicit_unchanged(self):
        ref = st.levene(*self.G, center="mean")
        got = val("[p,s]=vartestn([1 1;2 3;3 5;4 9],"
                  "'TestType','LeveneAbsolute',"
                  "'Display','off'); x=[p s.fstat s.df1 s.df2];")
        np.testing.assert_allclose(
            got, [[ref.pvalue, ref.statistic, 1, 6]], atol=1e-10)

    def test_invalid(self):
        with self.assertRaises(Exception):
            env("[p,s]=vartestn([1 4;2 5],'TestType','Bogus');")


if __name__ == "__main__":
    unittest.main()
