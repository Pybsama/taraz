#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 310 guard: hypothesis-test + descriptive family.

Witness: fuzz310_scratch.py -- seeds 310310/2718/42 vs SciPy
and analytic references adapted to the documented MathWorks
contract; 147 mismatches / 1,418 elements before ext_fuzz310,
93 / 1,418 after (the one missing documented name added
there: partialcorri, 54 elements).  Remaining mismatches were the catalogued core defects
D1-D8 in fuzz310-fa.md; closed step 313 in
ext_compat313.py, pins removed (fuzz scratch residue
78/1418 is scratch-shape artefacts, see PHASES step 313).
"""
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


class TestStatsGreen310(unittest.TestCase):
    def test_new_partialcorri(self):
        y = np.array([[1.0], [2], [3], [4], [5], [6]])
        x = np.array([[2, 1], [1, 3], [4, 2], [3, 5], [6, 4],
                      [5, 7]], float)
        # residualise y and each x column on the other x column
        ref = []
        for j in range(2):
            Za = np.column_stack([np.ones(6), x[:, 1 - j]])
            ry = y[:, 0] - Za @ np.linalg.lstsq(Za, y[:, 0],
                                                rcond=None)[0]
            rx = x[:, j] - Za @ np.linalg.lstsq(Za, x[:, j],
                                                rcond=None)[0]
            ref.append(np.corrcoef(ry, rx)[0, 1])
        got = val("x=partialcorri([1;2;3;4;5;6],"
                  "[2 1;1 3;4 2;3 5;6 4;5 7]);")
        np.testing.assert_allclose(got, [ref], atol=1e-10)
        got = val("[r,p]=partialcorri([1;2;3;4;5;6],"
                  "[2 1;1 3;4 2;3 5;6 4;5 7],"
                  "'Type','Spearman','Rows','complete'); x=r;")
        self.assertEqual(got.shape, (1, 2))
        for bad in ("x=partialcorri([1;2;3]);",
                    "x=partialcorri([1;2;3],[1 2;3 4]);",
                    "x=partialcorri([1;2;3],[1;2;3],'Type','X');"):
            with self.assertRaises(Exception):
                env(bad)

    def test_exact_existing_families(self):
        x = [2.1, 2.5, 1.9, 2.8, 2.2, 2.4]
        r = st.ttest_1samp(x, 2)
        np.testing.assert_allclose(
            val("[h,p]=ttest([2.1 2.5 1.9 2.8 2.2 2.4],2); x=[h p];"),
            [[r.pvalue < 0.05, r.pvalue]], atol=1e-10)
        r = st.mannwhitneyu([1, 2, 3], [4, 5, 6], method="exact")
        np.testing.assert_allclose(
            val("[p,h,s]=ranksum([1 2 3],[4 5 6]);"
                " x=[p h s.ranksum];"),
            [[r.pvalue, 0, 6]], atol=1e-10)
        np.testing.assert_allclose(
            val("x=quantile([1 2],0.25);"), [[1.0]])  # Hazen
        np.testing.assert_allclose(
            val("x=prctile([1 2 3 4],[25 50 75]);"),
            [[1.5, 2.5, 3.5]])
        np.testing.assert_allclose(
            val("[p,tbl,s]=kruskalwallis([1 4;2 5;3 6],'off');"
                " x=[p s.meanranks];"),
            [[st.kruskal([1, 2, 3], [4, 5, 6]).pvalue, 2, 5]],
            atol=1e-10)
        np.testing.assert_allclose(
            val("[p,s]=vartestn([1 4;2 5;3 6;4 8],"
                "'TestType','BrownForsythe','Display','off');"
                " x=p;"),
            [[st.levene([1, 2, 3, 4], [4, 5, 6, 8],
                        center="median").pvalue]], atol=1e-10)


class TestCoreDefects310(unittest.TestCase):
    def test_d1_anova2_reps1_p_shape(self):
        # documented p is [p_column p_row] when reps == 1
        np.testing.assert_allclose(
            val("[p,t]=anova2([1 4;2 6;3 5]); x=p;"),
            [[0.035098718645984656, 0.25]], atol=1e-10)

    def test_d2_anova2_displayopt(self):
        # documented anova2(y, reps, displayopt)
        np.testing.assert_allclose(
            val("[p,t]=anova2([1 4;2 6;3 5],1,'off'); x=p;"),
            [[0.035098718645984656, 0.25]], atol=1e-10)

    def test_d3_friedman_reps(self):
        # documented friedman(x, reps, displayopt), reps > 1
        got = val("[p,t,s]=friedman([1 2;3 4;5 6;2 1],2,'off');"
                  " x=p;")
        self.assertTrue(0 <= got.ravel()[0].real <= 1)

    def test_d4_kstest2_exact_option(self):
        # documented 'Exact' 'on'/'off' name-value
        got = val("[h,p,k]=kstest2([1 2 3],[4 5 6],"
                  "'Exact','off'); x=[h p k];")
        np.testing.assert_allclose(got[0, 2], 1.0)

    def test_d5_lillietest_forms(self):
        # documented positional (x, alpha, distr, mctol) and
        # 'Distribution' long names 'normal'/'exponential'/
        # 'extreme value'
        a = val("[h,p,k]=lillietest([1 2 3 4 5 6 7 8],0.01,"
                "'norm'); x=k;")
        b = val("[h,p,k]=lillietest([1 2 3 4 5 6 7 8],"
                "'Distribution','normal','Alpha',0.01); x=k;")
        np.testing.assert_allclose(a, b)

    def test_d6_partialcorr_xz_and_options(self):
        # documented partialcorr(X, Z) and Type/Rows/Tail
        np.testing.assert_allclose(
            val("x=partialcorr([1 2;2 3;3 5;4 4;5 6],"
                "[1;2;1;2;1]);"),
            [[1.0, 0.94001934], [0.94001934, 1.0]], atol=1e-7)
        val("x=partialcorr([1 2;2 3;3 5;4 4;5 6],[1;2;1;2;1],"
            "'Type','Spearman','Rows','complete');")

    def test_d7_ttest_dim2_orientation(self):
        # Dim=2 reduces rows: h and p are column vectors
        np.testing.assert_allclose(
            val("[h,p]=ttest([1 2 3;4 5 6],0,'Dim',2);"
                " x=size(h);"), [[2, 1]])

    def test_d8_vartestn_bartlett_default(self):
        # documented default TestType is 'Bartlett'
        ref = st.bartlett([1, 2, 3, 4], [1, 3, 5, 9]).pvalue
        np.testing.assert_allclose(
            val("[p,s]=vartestn([1 1;2 3;3 5;4 9],"
                "'TestType','Bartlett','Display','off'); x=p;"),
            [[ref]], atol=1e-10)
        np.testing.assert_allclose(
            val("[p,s]=vartestn([1 1;2 3;3 5;4 9],"
                "'Display','off'); x=p;"), [[ref]], atol=1e-10)


if __name__ == "__main__":
    unittest.main()
