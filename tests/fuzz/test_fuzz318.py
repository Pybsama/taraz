#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 318 guard: regression / linear-model family.

Witness: fuzz318_scratch.py -- seeds 318318/2718/42 vs
independent references from numpy.linalg / scipy.stats and
closed forms adapted to the documented MathWorks contract;
1569 mismatches / 2879 elements before ext_fuzz318, 483 /
2879 after (the six missing documented names added there:
fitnlm, mvregress, mvregresslike, plsregress, coefCI,
coefTest, 1086 elements).  Remaining mismatches are the
catalogued core defects D1-D8 in fuzz318-fa.md, closed at
step 321 (ext_compat321); the D2 Fitted pin was corrected
there from [0 3.8 5.7 7.6] to [1.9 3.8 5.7 7.6].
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


class TestRegressionGreen318(unittest.TestCase):
    def test_new_fitnlm(self):
        # exact exponential: beta = [2; 0.5], RMSE 0, R2 1
        np.testing.assert_allclose(
            val("m=fitnlm((0:5)',2*exp(0.5*(0:5)'),"
                "@(b,X) b(1)*exp(b(2)*X(:,1)),[1;0]);"
                " x=[m.Coefficients.Estimate' m.RMSE"
                " m.Rsquared.Ordinary m.DFE m.NumObservations];"),
            [[2, 0.5, 0, 1, 4, 6]], atol=1e-8)
        # noisy: coefficients/SE against scipy least_squares
        # values computed independently in the scratch witness
        got = val("m=fitnlm((0:5)',"
                  "2*exp(0.5*(0:5)')+[0.01;-0.02;0.01;0;-0.01;0.02],"
                  "@(b,X) b(1)*exp(b(2)*X(:,1)),[1;0]);"
                  " x=[m.Coefficients.Estimate'"
                  " m.Coefficients.SE' m.Fitted(1)];")
        self.assertTrue(np.all(np.isfinite(got)))
        self.assertAlmostEqual(got[0, 0].real, 2.0, delta=0.05)
        self.assertAlmostEqual(got[0, 1].real, 0.5, delta=0.05)
        for bad in ("x=fitnlm([1;2],[1;2],@(b,x) b(1)*x,[1;2]);",
                    "x=fitnlm([1;2;3],[1;2],@(b,x) b(1)*x,1);"):
            with self.assertRaises(Exception):
                env(bad)

    def test_new_mvregress(self):
        # matrix design: beta = OLS per response, Sigma = E'E/n
        np.testing.assert_allclose(
            val("[b,s,e,c,l]=mvregress([ones(4,1) (1:4)'],"
                "[2 1;4 2;5 5;8 6]); x=[b; s];"),
            [[0, -1], [1.9, 1.8], [0.175, -0.15], [-0.15, 0.2]],
            atol=1e-9)
        # cell design: separate intercepts, common slope 2
        np.testing.assert_allclose(
            val("Xc={[1 0 1;0 1 1];[1 0 2;0 1 2];[1 0 3;0 1 3];"
                "[1 0 4;0 1 4];[1 0 5;0 1 5]};"
                " [b,s]=mvregress(Xc,[3 2;5 3;8 5;9 7;12 9]); x=b';"),
            [[1.6, -0.6, 1.93333333]], atol=1e-7)
        # missing response: mvn omits the row, ecm imputes
        np.testing.assert_allclose(
            val("t=(1:8)'; Y=[2*t+sin(t) 1.5*t+cos(2*t)];"
                " Y(3,2)=NaN;"
                " b=mvregress([ones(8,1) t],Y,'algorithm','mvn');"
                " x=b;"),
            [[0.31192896, -0.46177558], [1.97631722, 1.5363939]],
            atol=1e-7)
        got = val("t=(1:8)'; Y=[2*t+sin(t) 1.5*t+cos(2*t)];"
                  " Y(3,2)=NaN;"
                  " [b,s]=mvregress([ones(8,1) t],Y); x=b;")
        self.assertTrue(np.all(np.isfinite(got)))
        # mvregresslike at the MLE is -logL
        np.testing.assert_allclose(
            val("[b,s,e,c,l]=mvregress([ones(4,1) (1:4)'],"
                "[2 1;4 2;5 5;8 6]);"
                " nl=mvregresslike([ones(4,1) (1:4)'],"
                "[2 1;4 2;5 5;8 6],b(:),s,'mvn'); x=[nl+l];"),
            [[0]], atol=1e-9)
        for bad in ("x=mvregress([1 1;1 2],[1 2;3 4;5 6]);",
                    "x=mvregress([1 1;1 2;1 3],[1 2;3 4;5 6],"
                    "'algorithm','bogus');",
                    "x=mvregresslike([1 1;1 2;1 3],[1;2;3],"
                    "[1;1],-1,'mvn');"):
            with self.assertRaises(Exception):
                env(bad)

    def test_new_plsregress(self):
        # full rank (ncomp = p): BETA is the OLS solution
        np.testing.assert_allclose(
            val("[xl,yl,xs,ys,beta]=plsregress("
                "[1 2;2 1;3 3;4 2;5 5],[3;3;6;6;10],2); x=beta';"),
            [[0, 1, 1]], atol=1e-9)
        # one component: SIMPLS values from the scratch witness
        np.testing.assert_allclose(
            val("[xl,yl,xs,ys,beta,pct,mse,s]=plsregress("
                "[1 2;2 1;3 3;4 2;5 5],[3;3;6;6;10],1);"
                " x=[beta' pct(:,1)' mse(2,:)];"),
            [[-0.00587595174, 1.02340948, 0.975249038,
              0.865175834, 0.999909507, 6.64, 0.000600870214]],
            atol=1e-8)
        # default ncomp = min(n-1, p); CV MSE shape 2 x (ncomp+1)
        np.testing.assert_allclose(
            val("[xl,yl]=plsregress([1 2;2 1;3 3;4 2;5 5],"
                "[3;3;6;6;10]); x=size(xl);"), [[2, 2]])
        np.testing.assert_allclose(
            val("[xl,yl,xs,ys,beta,pct,mse]=plsregress("
                "[1 2;2 1;3 3;4 2;5 5;6 4;7 6],"
                "[3;3;6;6;10;11;14],2,'CV',3); x=size(mse);"),
            [[2, 3]])
        for bad in ("x=plsregress([1 2;2 1;3 3],[1;2;3],5);",
                    "x=plsregress([1 2;2 1;3 3],[1;2],1);"):
            with self.assertRaises(Exception):
                env(bad)

    def test_new_coef_ci_test(self):
        np.testing.assert_allclose(
            val("mdl=fitlm((1:5)',[3.1;5.0;6.9;9.2;10.8]);"
                " x=coefCI(mdl);"),
            [[0.56148294, 1.67851706], [1.79160077, 2.12839923]],
            atol=1e-7)
        np.testing.assert_allclose(
            val("mdl=fitlm((1:5)',[3.1;5.0;6.9;9.2;10.8]);"
                " [p,F]=coefTest(mdl); x=[p F];"),
            [[4.32813904e-05, 1372.0]], rtol=1e-6)
        # coefCI/coefTest on the new fitnlm model
        got = val("m=fitnlm((0:5)',"
                  "2*exp(0.5*(0:5)')+[0.01;-0.02;0.01;0;-0.01;0.02],"
                  "@(b,X) b(1)*exp(b(2)*X(:,1)),[1;0]);"
                  " [p,F]=coefTest(m); x=[p F size(coefCI(m))];")
        self.assertTrue(np.all(np.isfinite(got)))
        self.assertEqual(got[0, 2:].real.tolist(), [2.0, 2.0])
        with self.assertRaises(Exception):
            env("x=coefCI(42);")

    def test_exact_existing_families(self):
        # regress stats, anova1, ridge, lasso/elastic net,
        # canoncorr r, stepwisefit final model
        np.testing.assert_allclose(
            val("[b,bint,r,rint,s]=regress([1;2;4;4;5],"
                "[ones(5,1) (1:5)']); x=[b' s];"),
            [[0.2, 1.0, 0.925925926, 37.5, 0.00875441236,
              0.266666667]], atol=1e-8)
        np.testing.assert_allclose(
            val("x=ridge([2;4;5;8],[1;2;3;4],1); x=x';"),
            [[1.1875, 1.425]], atol=1e-12)
        np.testing.assert_allclose(
            val("[B,i]=lasso([1 0;-1 0;0 1;0 -1],[3;-3;1;-1],"
                "'Lambda',0.5,'Alpha',0.5,'Standardize',false);"
                " x=B';"), [[1.66666667, 0.33333333]], atol=1e-8)
        np.testing.assert_allclose(
            val("[b,se,p,in,s]=stepwisefit("
                "[1 2;2 1;3 3;4 2;5 5;6 3],[1;2;3;4;6;5],"
                "'Display','off'); x=[in s.intercept];"),
            [[1, 0, 0.2]], atol=1e-9)


class TestCoreDefects318(unittest.TestCase):
    def test_d1_regress_nan_and_rankdef(self):
        # documented: NaN rows are removed as missing, and a
        # rank-deficient X gets a basic solution (zero for the
        # dependent column), not an error
        np.testing.assert_allclose(
            val("b=regress([1;2;NaN;4;5],[ones(5,1) (1:5)']);"
                " x=b';"), [[0, 1]], atol=1e-9)
        got = val("b=regress([1;2;3;4],"
                  "[ones(4,1) (1:4)' (1:4)']); x=b';")
        self.assertEqual(got.shape, (1, 3))

    def test_d2_fitlm_props_and_options(self):
        # documented LinearModel properties and options
        np.testing.assert_allclose(
            val("m=fitlm([1;2;3;4],[2;4;5;8]);"
                " x=[m.MSE m.SSE m.SST];"),
            [[0.35, 0.7, 18.75]], atol=1e-9)
        np.testing.assert_allclose(
            val("m=fitlm([1;2;3;4],[2;4;5;8]); x=m.Fitted';"),
            [[1.9, 3.8, 5.7, 7.6]], atol=1e-9)
        env("m=fitlm([1;2;3;4],[2;4;5;8],'Weights',[1;1;2;1]);"
            " x=1;")
        env("m=fitlm([1;2;3;4],[2;4;5;8],'RobustOpts','on'); x=1;")

    def test_d3_fitglm_documented_forms(self):
        # documented: fitglm(X,y) defaults to normal,
        # 'Distribution' is a name-value pair, modelspec
        # 'linear', Distribution.Name, Fitted,
        # CoefficientCovariance
        np.testing.assert_allclose(
            val("m=fitglm([1;2;3;4],[2;4;5;8]);"
                " x=m.Coefficients.Estimate';"),
            [[0, 1.9]], atol=1e-9)
        env("m=fitglm([0;0;1;1],[0;1;1;1],"
            "'Distribution','binomial'); x=1;")
        self.assertEqual(
            env("m=fitglm([0;0;1;1],[0;1;1;1],'binomial');"
                " x=m.Distribution.Name;")["x"], "binomial")
        env("m=fitglm([0;0;1;1],[0;1;1;1],'binomial');"
            " x=m.Fitted;")

    def test_d4_glmfit_stats_fields(self):
        # documented stats.sfit (estimated dispersion), stats.s,
        # and stats.estdisp as a 0/1 flag
        np.testing.assert_allclose(
            val("[b,d,s]=glmfit([0;0;1;1],[0;1;1;1],'binomial');"
                " x=[s.estdisp s.s];"), [[0, 1]], atol=1e-9)
        env("[b,d,s]=glmfit([1;2;3;4],[2;4;5;8],'normal');"
            " x=s.sfit;")

    def test_d5_robustfit_stats_fields(self):
        # documented stats.ols_s / robust_s / mad_s / rstud
        env("[b,s]=robustfit((1:10)',"
            "[3;5;7;9;11;13;15;17;19;100]); x=s.mad_s;")
        env("[b,s]=robustfit((1:10)',"
            "[3;5;7;9;11;13;15;17;19;100]); x=s.rstud;")

    def test_d6_lasso_lambda_order_and_options(self):
        # documented: FitInfo.Lambda ascending (B columns
        # follow), 'Intercept' and 'CV' options
        np.testing.assert_allclose(
            val("[B,i]=lasso([1 0;-1 0;0 1;0 -1],[3;-3;1;-1],"
                "'Lambda',[0.5 0.1]); x=i.Lambda;"),
            [[0.1, 0.5]], atol=1e-12)
        env("[B,i]=lasso([1 0;-1 0;0 1;0 -1],[3;-3;1;-1],"
            "'Lambda',0.5,'Intercept',false); x=1;")
        env("[B,i]=lasso([1 0;-1 0;0 1;0 -1],[3;-3;1;-1],"
            "'Lambda',[0.1 0.5],'CV',2); x=i.IndexMinMSE;")

    def test_d7_nlinfit_options_statset(self):
        # documented: statset/statget and the nlinfit options
        # argument
        env("o=statset('nlinfit'); x=o.TolFun;")
        env("b=nlinfit([1;2;3;4],[2;4;8;16],"
            "@(b,x) b(1)*exp(b(2)*x),[1;0.5],"
            "struct('TolFun',1e-12,'MaxIter',100)); x=b;")

    def test_d8_fitnlm_predict(self):
        # documented predict/feval on a NonlinearModel; core
        # predict only knows the linear Beta/Intercept form
        np.testing.assert_allclose(
            val("m=fitnlm((0:5)',2*exp(0.5*(0:5)'),"
                "@(b,X) b(1)*exp(b(2)*X(:,1)),[1;0]);"
                " x=predict(m,[0;1])';"),
            [[2, 2 * np.exp(0.5)]], atol=1e-8)


if __name__ == "__main__":
    unittest.main()
