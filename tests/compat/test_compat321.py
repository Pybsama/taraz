#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 321 guard (Lane 1): regression defects D1-D8 from
fuzz318-fa.md, closed in ext_compat321.py.

Witnesses are the documented MathWorks contracts catalogued
there, checked against independent analytic / numpy / scipy
computations in this file (normal equations, WLS, soft
thresholding, Pearson-residual dispersion, hat-matrix
studentization, t-interval prediction).  Every test method
below was red before ext_compat321 (verified by moving the
module away).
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
    return np.asarray(env(src)[var], dtype=float)


X4 = np.array([1., 2., 3., 4.])
Y4 = np.array([2., 4., 5., 8.])
D4 = np.column_stack([np.ones(4), X4])
B4 = np.linalg.lstsq(D4, Y4, rcond=None)[0]          # [0, 1.9]
R4 = Y4 - D4 @ B4                                    # SSE 0.7
COV4 = 0.35 * np.linalg.inv(D4.T @ D4)


class TestD1Regress(unittest.TestCase):
    def test_nan_rows_removed(self):
        np.testing.assert_allclose(
            val("b=regress([1;2;NaN;4;5],[ones(5,1) (1:5)']);"
                " x=b';"), [[0, 1]], atol=1e-9)
        got = val("[b,bi,r,ri,s]=regress([1;2;NaN;4;5],"
                  "[ones(5,1) (1:5)']); x=[r' s];")
        self.assertTrue(np.isnan(got[0, 2]))       # removed row
        np.testing.assert_allclose(got[0, [0, 1, 3, 4]],
                                   [0, 0, 0, 0], atol=1e-9)
        np.testing.assert_allclose(got[0, 5], 1.0, atol=1e-9)

    def test_rank_deficient_basic_solution(self):
        np.testing.assert_allclose(
            val("b=regress([1;2;3;4],[ones(4,1) (1:4)' (1:4)']);"
                " x=b';"), [[0, 1, 0]], atol=1e-9)
        got = val("[b,bi,r,ri,s]=regress([2;4;5;8],"
                  "[ones(4,1) (1:4)' (1:4)']);"
                  " x=[bi(3,:) s];")
        np.testing.assert_allclose(got[0, :2], [0, 0], atol=1e-12)
        # R2 / F / p / s2 of the rank-2 fit, dfe = 2
        f = (18.05 / 1) / 0.35
        np.testing.assert_allclose(
            got[0, 2:], [18.05 / 18.75, f, st.f.sf(f, 1, 2), 0.35],
            atol=1e-9)


class TestD2Fitlm(unittest.TestCase):
    def test_documented_properties(self):
        ll = -2 * (np.log(2 * np.pi * 0.7 / 4) + 1)
        np.testing.assert_allclose(
            val("m=fitlm([1;2;3;4],[2;4;5;8]);"
                " x=[m.MSE m.SSE m.SSR m.SST m.NumCoefficients"
                " m.NumEstimatedCoefficients m.LogLikelihood"
                " m.ModelCriterion.AIC m.ModelCriterion.BIC];"),
            [[0.35, 0.7, 18.05, 18.75, 2, 2, ll,
              -2 * ll + 2 * 3, -2 * ll + np.log(4) * 3]],
            atol=1e-9)
        np.testing.assert_allclose(
            val("m=fitlm([1;2;3;4],[2;4;5;8]);"
                " x=[m.Fitted m.Residuals.Raw];"),
            np.column_stack([D4 @ B4, R4]), atol=1e-9)
        np.testing.assert_allclose(
            val("m=fitlm([1;2;3;4],[2;4;5;8]);"
                " x=m.CoefficientCovariance;"), COV4, atol=1e-12)

    def test_weights_robust_and_modelspec(self):
        w = np.array([1., 1., 2., 1.])
        bw = np.linalg.lstsq(D4 * np.sqrt(w)[:, None],
                             Y4 * np.sqrt(w), rcond=None)[0]
        np.testing.assert_allclose(
            val("m=fitlm([1;2;3;4],[2;4;5;8],'Weights',"
                "[1;1;2;1]); x=m.Coefficients.Estimate';"),
            [bw], atol=1e-9)
        # bisquare robust fit ignores the gross outlier exactly
        np.testing.assert_allclose(
            val("m=fitlm((1:10)',[3;5;7;9;11;13;15;17;19;100],"
                "'RobustOpts','on'); x=m.Beta';"),
            [[1, 2]], atol=1e-6)
        # quadratic / interactions / formula modelspecs, exact data
        np.testing.assert_allclose(
            val("x=(0:4)'; m=fitlm(x,1+2*x+3*x.^2,'quadratic');"
                " x=[m.Beta' predict(m,5)];"),
            [[1, 2, 3, 1 + 10 + 75]], atol=1e-8)
        np.testing.assert_allclose(
            val("X=[0 0;1 0;0 1;1 1;2 1;1 2];"
                " y=1+2*X(:,1)+3*X(:,2)+4*X(:,1).*X(:,2);"
                " m=fitlm(X,y,'interactions');"
                " x=[m.Beta' predict(m,[2 3])];"),
            [[1, 2, 3, 4, 1 + 4 + 9 + 24]], atol=1e-8)
        np.testing.assert_allclose(
            val("m=fitlm([1;2;3;4],[2;4;5;8],'y ~ x1');"
                " x=m.Beta';"), [[0, 1.9]], atol=1e-9)


class TestD3Fitglm(unittest.TestCase):
    def test_documented_forms_and_properties(self):
        np.testing.assert_allclose(
            val("m=fitglm([1;2;3;4],[2;4;5;8]);"
                " x=m.Coefficients.Estimate';"),
            [[0, 1.9]], atol=1e-9)
        np.testing.assert_allclose(
            val("m=fitglm([1;2;3;4],[2;4;5;8],'linear',"
                "'Distribution','normal'); x=m.Beta';"),
            [[0, 1.9]], atol=1e-9)
        self.assertEqual(
            env("m=fitglm([0;0;1;1],[0;1;1;1],"
                "'Distribution','binomial');"
                " x=m.Distribution.Name;")["x"], "binomial")
        # group probabilities 0.2 / 0.8, fitted and predict agree
        src = ("X=[zeros(10,1);ones(10,1)];"
               " y=[1;1;0;0;0;0;0;0;0;0;1;1;1;1;1;1;1;1;0;0];"
               " m=fitglm(X,y,'binomial');")
        np.testing.assert_allclose(
            val(src + " x=[m.Fitted(1) m.Fitted(end)"
                      " predict(m,[0;1])'];"),
            [[0.2, 0.8, 0.2, 0.8]], atol=1e-9)
        np.testing.assert_allclose(
            val("m=fitglm([1;2;3;4],[2;4;5;8]);"
                " x=m.CoefficientCovariance;"), COV4, atol=1e-12)


class TestD4GlmfitStats(unittest.TestCase):
    def test_sfit_s_estdisp(self):
        # binomial: theoretical dispersion, estdisp flag 0, s 1
        np.testing.assert_allclose(
            val("[b,d,s]=glmfit([0;0;1;1],[0;1;1;1],'binomial');"
                " x=[s.estdisp s.s];"), [[0, 1]], atol=1e-12)
        # normal: estimated, sfit = MSE = 0.35, s = sqrt(sfit)
        np.testing.assert_allclose(
            val("[b,d,s]=glmfit([1;2;3;4],[2;4;5;8],'normal');"
                " x=[s.estdisp s.sfit s.s];"),
            [[1, 0.35, np.sqrt(0.35)]], atol=1e-12)
        # gamma log link, group means 2 and 12.1/3: Pearson
        # residuals (y-mu)/mu, sfit = sum(rp^2)/dfe
        y = np.array([1.9, 2.1, 2.0, 3.9, 4.2, 4.0])
        mu = np.array([2., 2., 2., 12.1 / 3, 12.1 / 3, 12.1 / 3])
        sfit = np.sum(((y - mu) / mu) ** 2) / 4
        np.testing.assert_allclose(
            val("[b,d,s]=glmfit([0;0;0;1;1;1],"
                "[1.9;2.1;2.0;3.9;4.2;4.0],'gamma','log');"
                " x=[s.estdisp s.sfit s.s];"),
            [[1, sfit, np.sqrt(sfit)]], atol=1e-9)


class TestD5RobustfitStats(unittest.TestCase):
    def test_documented_stats_fields(self):
        x = np.arange(1., 11.)
        y = 1 + 2 * x
        y[-1] = 100.
        D = np.column_stack([np.ones(10), x])
        bols = np.linalg.lstsq(D, y, rcond=None)[0]
        ols_s = np.sqrt(np.sum((y - D @ bols) ** 2) / 8)
        h10 = 0.1 + (10 - 5.5) ** 2 / np.sum((x - 5.5) ** 2)
        robust_s = np.sqrt(79.0 ** 2 / 10)   # MAD is 0 here
        np.testing.assert_allclose(
            val("[b,s]=robustfit((1:10)',"
                "[3;5;7;9;11;13;15;17;19;100]);"
                " x=[s.ols_s s.mad_s s.robust_s s.rstud(end)];"),
            [[ols_s, 0, robust_s,
              79.0 / (robust_s * np.sqrt(1 - h10))]], atol=1e-9)
        # mad_s identity on noisy data: median|r-med(r)|/0.6745
        e = env("[b,s]=robustfit([1;2;3;4;5;6],"
                "[2.1;3.9;6.2;7.8;10.1;12.2]); x=s.mad_s;")
        r = np.asarray(e["s"].data[0][0]["resid"], dtype=float)
        self.assertAlmostEqual(
            float(np.asarray(e["x"])[0, 0]),
            float(np.median(np.abs(r - np.median(r))) / 0.6745),
            places=12)


class TestD6Lasso(unittest.TestCase):
    def test_lambda_ascending_default_and_given(self):
        np.testing.assert_allclose(
            val("[B,i]=lasso([1 0;-1 0;0 1;0 -1],[3;-3;1;-1],"
                "'Lambda',[0.5 0.1],'Standardize',false);"
                " x=[i.Lambda; B];"),
            [[0.1, 0.5], [2.8, 2.0], [0.8, 0.0]], atol=1e-9)
        got = val("[B,i]=lasso([1;2;3;4],[2;4;5;8]);"
                  " x=[size(B) i.Lambda(1) i.Lambda(end)];")
        self.assertEqual(got[0, :2].tolist(), [1.0, 100.0])
        self.assertTrue(0 < got[0, 2] < got[0, 3])

    def test_intercept_off_and_cv(self):
        # no intercept, unstandardized orthogonal design:
        # rho = [1.5, 0.5], denom 1/2, lambda 1/2 -> b = [2, 0]
        np.testing.assert_allclose(
            val("[B,i]=lasso([1 0;-1 0;0 1;0 -1],[13;7;11;9],"
                "'Lambda',0.5,'Standardize',false,"
                "'Intercept',false); x=[B' i.Intercept];"),
            [[2, 0, 0]], atol=1e-9)
        got = val("[B,i]=lasso([1 0;-1 0;0 1;0 -1;1 1;-1 -1;"
                  "1 -1;-1 1],[3;-3;1;-1;4;-4;2;-2],"
                  "'Lambda',[0.02 0.1 0.5],'CV',4);"
                  " x=[i.IndexMinMSE i.Index1SE i.MSE i.SE];")
        self.assertTrue(1 <= got[0, 0] <= 3)
        self.assertTrue(got[0, 0] <= got[0, 1] <= 3)
        self.assertTrue(np.all(got[0, 2:5] >= 0)
                        and np.all(got[0, 5:] >= 0))


class TestD7StatsetNlinfit(unittest.TestCase):
    def test_statset_statget(self):
        np.testing.assert_allclose(
            val("o=statset('nlinfit');"
                " x=[o.TolFun o.TolX o.MaxIter o.Tune];"),
            [[1e-8, 1e-8, 100, 4.685]], atol=1e-15)
        self.assertEqual(
            env("o=statset('nlinfit'); x=o.Display;")["x"], "off")
        self.assertEqual(
            env("o=statset('nlinfit'); x=o.Robust;")["x"], "off")
        np.testing.assert_allclose(
            val("o=statset(statset('nlinfit'),'TolFun',1e-6);"
                " x=[statget(o,'TolFun') statget(o,'MaxIter')];"),
            [[1e-6, 100]], atol=1e-15)
        with self.assertRaises(Exception):
            env("x=statget(statset('nlinfit'),'NoSuchOption');")
        with self.assertRaises(Exception):
            env("o=statset('nlinfit','NoSuchOption',1);")

    def test_nlinfit_options_argument(self):
        np.testing.assert_allclose(
            val("b=nlinfit((0:5)',2*exp(0.5*(0:5)'),"
                "@(b,X) b(1)*exp(b(2)*X(:,1)),[1;0],"
                "struct('TolFun',1e-12,'MaxIter',100)); x=b';"),
            [[2, 0.5]], atol=1e-8)
        np.testing.assert_allclose(
            val("o=statset('nlinfit','TolFun',1e-12);"
                " [b,R,J,C,M]=nlinfit((0:5)',2*exp(0.5*(0:5)'),"
                "@(b,X) b(1)*exp(b(2)*X(:,1)),[1;0],o);"
                " x=[b' M];"), [[2, 0.5, 0]], atol=1e-8)


class TestD8Predict(unittest.TestCase):
    def test_fitnlm_predict_feval(self):
        src = ("m=fitnlm((0:5)',2*exp(0.5*(0:5)'),"
               "@(b,X) b(1)*exp(b(2)*X(:,1)),[1;0]);")
        np.testing.assert_allclose(
            val(src + " x=predict(m,[0;1])';"),
            [[2, 2 * np.exp(0.5)]], atol=1e-8)
        np.testing.assert_allclose(
            val(src + " x=feval(m,[0;1])';"),
            [[2, 2 * np.exp(0.5)]], atol=1e-8)

    def test_predict_interval_fitlm(self):
        dnew = np.array([1., 5.])
        se = np.sqrt(dnew @ COV4 @ dnew)
        half = st.t.ppf(0.975, 2) * se
        np.testing.assert_allclose(
            val("[y,ci]=predict(fitlm([1;2;3;4],[2;4;5;8]),5);"
                " x=[y ci];"),
            [[9.5, 9.5 - half, 9.5 + half]], atol=1e-9)


if __name__ == "__main__":
    unittest.main()
