#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 349 guard: D1-D8 of fuzz346-fa.md (multivariate /
clustering argument contract), verified against the MathWorks
documented contract, scipy and closed forms.

Kept Taraz conventions pinned here so they are explicit, not
silent: cluster plain 'Cutoff' cuts by distance (MathWorks
default criterion 'inconsistent'), silhouette default metric
'euclidean' with singleton 0 (MathWorks 'sqEuclidean', 1),
dendrogram without p shows all leaves (MathWorks p = 30).
"""
import os
import sys
import unittest

import numpy as np
from scipy.cluster.hierarchy import fcluster, inconsistent
from scipy.cluster.hierarchy import linkage as sp_linkage
from scipy.cluster.hierarchy import maxinconsts
from scipy.spatial.distance import cdist, pdist, squareform
from scipy import stats as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import mr  # noqa: E402


def env(src):
    return mr.run_source(src).env


def val(src, var="x"):
    return np.asarray(env(src)[var], dtype=float)


def fmt(a):
    a = np.asarray(a, dtype=float)
    if a.ndim == 1:
        return "[" + " ".join(repr(float(v)) for v in a) + "]"
    return "[" + ";".join(" ".join(repr(float(v)) for v in r)
                          for r in a) + "]"


def same_partition(got, ref):
    got = np.asarray(got).ravel()
    ref = np.asarray(ref).ravel()
    return np.array_equal(got[:, None] == got[None, :],
                          ref[:, None] == ref[None, :])


RNG = np.random.default_rng(349)
C = np.vstack([RNG.normal(0, 0.4, (12, 3)),
               RNG.normal(6, 0.4, (12, 3)),
               RNG.normal(-6, 0.4, (12, 3)) + [0, 6, 0]])
CS = fmt(C)


class TestCluster349(unittest.TestCase):
    def test_criterion_distance_and_inconsistent(self):
        Z = sp_linkage(C, "average")
        for crit, t in (("distance", 1.5), ("inconsistent", 1.5),
                        ("inconsistent", 3.0)):
            got = val(f"x=cluster(linkage({CS},'average'),"
                      f"'Cutoff',{t},'Criterion','{crit}');")
            ref = fcluster(Z, t, criterion=crit, depth=2)
            self.assertTrue(same_partition(got, ref), crit)
        # Depth reaches the inconsistency calculation
        got = val(f"x=cluster(linkage({CS},'average'),"
                  f"'Cutoff',1.5,'Criterion','inconsistent',"
                  f"'Depth',4);")
        ref = fcluster(Z, 1.5, criterion="inconsistent", depth=4)
        self.assertTrue(same_partition(got, ref))

    def test_maxclust_inconsistent_and_vector(self):
        Z = sp_linkage(C, "average")
        got = val(f"x=cluster(linkage({CS},'average'),"
                  f"'MaxClust',3,'Criterion','inconsistent');")
        ref = fcluster(Z, 3, criterion="maxclust_monocrit",
                       monocrit=maxinconsts(Z, inconsistent(Z, 2)))
        self.assertTrue(same_partition(got, ref))
        got = val(f"x=cluster(linkage({CS},'average'),"
                  f"'Cutoff',[1.5 3],'Criterion','distance');")
        self.assertEqual(got.shape, (len(C), 2))
        for j, t in enumerate((1.5, 3.0)):
            self.assertTrue(same_partition(
                got[:, j], fcluster(Z, t, criterion="distance")))

    def test_plain_cutoff_is_distance_convention(self):
        got = val("x=cluster(linkage([0;1;4;9]),'Cutoff',2);")
        self.assertEqual(len(set(got.ravel())), 3)
        got = val("x=cluster(linkage([0;1;4;9]),'Cutoff',0.5,"
                  "'Criterion','inconsistent');")
        self.assertTrue(same_partition(got, [1, 1, 2, 3]))

    def test_errors(self):
        for src in ("x=cluster(linkage([0;1;3]),'Cutoff',1,"
                    "'Criterion','bogus');",
                    "x=cluster(linkage([0;1;3]),'Cutoff',1,"
                    "'MaxClust',2);",
                    "x=cluster(linkage([0;1;3]),'Criterion',"
                    "'distance');",
                    "x=cluster([1 2 -1],'Cutoff',1);"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestCmdscale349(unittest.TestCase):
    def test_y_columns_positive_eigenvalues(self):
        X = np.array([[0., 0], [1, 0], [0, 1], [1, 1], [2, 2]])
        e = env(f"[a,b]=cmdscale(pdist({fmt(X)}));")
        self.assertEqual(e["a"].shape, (5, 2))
        np.testing.assert_allclose(pdist(e["a"]), pdist(X),
                                   atol=1e-9)
        self.assertEqual(e["b"].shape, (5, 1))
        # 1-D data: one positive eigenvalue
        e = env("[a,b]=cmdscale(pdist([0;1;3;6]));")
        self.assertEqual(e["a"].shape, (4, 1))
        np.testing.assert_allclose(pdist(e["a"]),
                                   pdist(np.array([[0.], [1], [3],
                                                   [6]])),
                                   atol=1e-9)
        # non-Euclidean D: negative eigenvalues give no columns
        D = np.array([[0., 1, 1], [1, 0, 10], [1, 10, 0]])
        H = np.eye(3) - np.ones((3, 3)) / 3
        ev = np.linalg.eigvalsh(-0.5 * H @ D ** 2 @ H)[::-1]
        e = env(f"[a,b]=cmdscale({fmt(D)});")
        np.testing.assert_allclose(e["b"].ravel(), ev, atol=1e-9)
        self.assertEqual(e["a"].shape,
                         (3, int(np.sum(ev > 1e-9))))


class TestDendrogram349(unittest.TestCase):
    def test_handles_t_perm_full(self):
        e = env(f"[a,b,c]=dendrogram(linkage({CS},'average'),0);")
        self.assertEqual(e["a"].shape, (len(C) - 1, 1))
        perm = e["c"].ravel().astype(int)
        self.assertEqual(sorted(perm), list(range(1, len(C) + 1)))
        # T(i) is the displayed position of observation i
        T = e["b"].ravel().astype(int)
        for pos, leaf in enumerate(perm):
            self.assertEqual(T[leaf - 1], pos + 1)

    def test_p_collapses(self):
        e = env("[a,b,c]=dendrogram(linkage([0;1;3;6]),2);")
        self.assertEqual(e["a"].shape, (1, 1))
        self.assertEqual(e["c"].shape, (2, 1))
        # displayed leaves: {6} and {0,1,3} in some order
        self.assertTrue(same_partition(e["b"].ravel(),
                                       [1, 1, 1, 2]))
        e = env(f"[a,b,c]=dendrogram(linkage({CS},'average'),3);")
        self.assertEqual(e["a"].shape, (2, 1))
        self.assertEqual(len(set(e["b"].ravel())), 3)
        self.assertTrue(same_partition(
            e["b"].ravel(), np.repeat([1, 2, 3], 12)))

    def test_reorder_and_errors(self):
        e = env("[a,b,c]=dendrogram(linkage([0;1;3;6]),0,"
                "'Reorder',[4 3 2 1]);")
        np.testing.assert_array_equal(e["c"].ravel(), [4, 3, 2, 1])
        np.testing.assert_array_equal(e["b"].ravel(), [4, 3, 2, 1])
        for src in ("[a,b,c]=dendrogram(linkage([0;1;3]),-1);",
                    "[a,b,c]=dendrogram(linkage([0;1;3]),0,"
                    "'Reorder',[1 1 2]);",
                    "[a,b,c]=dendrogram(linkage([0;1;3]),0,"
                    "'Orientation','diagonal');"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestFactoran349(unittest.TestCase):
    def test_covariance_input(self):
        rng = np.random.default_rng(11)
        f = rng.normal(size=(80, 1))
        X = f @ np.array([[0.9, 0.8, 0.7, 0.6]]) \
            + 0.5 * rng.normal(size=(80, 4))
        cov_mle = (X - X.mean(0)).T @ (X - X.mean(0)) / len(X)
        e = env(f"[a,b,c,d,f]=factoran({fmt(cov_mle)},1,"
                f"'Xtype','covariance','Nobs',80);")
        lam, psi = e["a"], e["b"].ravel()
        implied = lam @ lam.T + np.diag(psi)
        np.testing.assert_allclose(np.diag(implied),
                                   np.diag(cov_mle), atol=0.05)
        off = ~np.eye(4, dtype=bool)
        self.assertLess(np.max(np.abs(implied[off]
                                      - cov_mle[off])), 0.1)
        self.assertEqual(np.asarray(e["f"]).size, 0)
        stats = e["d"].data[0][0]
        self.assertTrue(np.isfinite(
            float(np.asarray(stats["chisq"]).ravel()[0])))
        p = float(np.asarray(stats["p"]).ravel()[0])
        self.assertTrue(0 <= p <= 1)
        # same fit as the data form on the same covariance
        e2 = env(f"[a,b]=factoran({fmt(X)},1);")
        np.testing.assert_allclose(np.abs(lam), np.abs(e2["a"]),
                                   atol=1e-6)
        np.testing.assert_allclose(psi, e2["b"].ravel(), atol=1e-6)

    def test_covariance_without_nobs_and_data_xtype(self):
        e = env("[a,b,c,d]=factoran([1 0.5 0.2;0.5 1 0.3;"
                "0.2 0.3 1],1,'Xtype','covariance');")
        stats = e["d"].data[0][0]
        self.assertTrue(np.isnan(
            float(np.asarray(stats["chisq"]).ravel()[0])))
        e = env("[a,b]=factoran([1 2 3;2 1 4;3 5 2;4 4 6;"
                "5 7 3;6 5 8],1,'Xtype','data','Nobs',99);")
        self.assertEqual(e["a"].shape, (3, 1))

    def test_errors(self):
        for src in ("[a,b]=factoran([1 2;0 1],1,'Xtype',"
                    "'covariance','Nobs',10);",
                    "[a,b]=factoran([1 0;0 -1],1,'Xtype',"
                    "'covariance');",
                    "[a,b]=factoran(eye(3),1,'Xtype','bogus');"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestFitgmdist349(unittest.TestCase):
    def _sigmas(self, e):
        cell = e["x"].data[0][0]["Sigma"]
        return [np.asarray(cell.data[i][0], dtype=float)
                for i in range(len(cell.data))]

    def test_shared_true_false(self):
        e = env(f"x=fitgmdist({CS},3,'SharedCovariance',true);")
        sig = self._sigmas(e)
        for s in sig[1:]:
            np.testing.assert_allclose(s, sig[0], rtol=1e-9)
        self.assertTrue(bool(np.asarray(
            e["x"].data[0][0]["SharedCovariance"]).ravel()[0]))
        e = env(f"x=fitgmdist({CS},3,'SharedCovariance',false);")
        self.assertFalse(bool(np.asarray(
            e["x"].data[0][0]["SharedCovariance"]).ravel()[0]))
        mu = np.asarray(e["x"].data[0][0]["Mu"], dtype=float)
        for tm in ([0, 0, 0], [6, 6, 6], [-6, 0, -6]):
            self.assertLess(np.min(np.linalg.norm(mu - tm,
                                                  axis=1)), 0.5)

    def test_shared_diagonal_nll_aic(self):
        e = env(f"x=fitgmdist({CS},3,'SharedCovariance',true,"
                f"'CovarianceType','diagonal');")
        d = e["x"].data[0][0]
        sig = self._sigmas(e)
        for s in sig:
            np.testing.assert_allclose(s, np.diag(np.diag(s)),
                                       atol=1e-12)
            np.testing.assert_allclose(s, sig[0], rtol=1e-9)
        mu = np.asarray(d["Mu"], dtype=float)
        props = np.asarray(d["ComponentProportion"],
                           dtype=float).ravel()
        ll = np.zeros(len(C))
        for k in range(3):
            ll += props[k] * st.multivariate_normal.pdf(
                C, mu[k], sig[k])
        nll = -np.log(ll).sum()
        got = float(np.asarray(d["NegativeLogLikelihood"])
                    .ravel()[0])
        self.assertAlmostEqual(got, nll, places=6)
        npar = 3 * 3 + 2 + 3
        self.assertAlmostEqual(
            float(np.asarray(d["AIC"]).ravel()[0]),
            2 * nll + 2 * npar, places=6)
        self.assertAlmostEqual(
            float(np.asarray(d["BIC"]).ravel()[0]),
            2 * nll + npar * np.log(len(C)), places=6)

    def test_contradiction_error(self):
        with self.assertRaises(mr.EvalError):
            env(f"x=fitgmdist({CS},2,'SharedCovariance',false,"
                f"'CovarianceType','shared');")


class TestPca349(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(5)
        self.X = rng.normal(size=(40, 4)) @ rng.normal(size=(4, 4))
        self.Xs = fmt(self.X)

    def test_variable_weights(self):
        w = np.array([0.5, 1.0, 2.0, 3.0])
        e = env(f"[a,b,c]=pca({self.Xs},'VariableWeights',"
                f"{fmt(w)});")
        cov = np.cov(self.X.T)
        ref = np.linalg.eigvalsh(
            np.diag(np.sqrt(w)) @ cov @ np.diag(np.sqrt(w)))[::-1]
        np.testing.assert_allclose(e["c"].ravel(), ref, rtol=1e-9)
        orth = np.diag(np.sqrt(w)) @ e["a"]
        np.testing.assert_allclose(orth.T @ orth, np.eye(4),
                                   atol=1e-9)
        np.testing.assert_allclose(np.cov(e["b"].T),
                                   np.diag(ref), atol=1e-8)

    def test_variable_weights_variance_is_correlation(self):
        e = env(f"[a,b,c]=pca({self.Xs},'VariableWeights',"
                f"'variance');")
        ref = np.linalg.eigvalsh(
            np.corrcoef(self.X.T))[::-1]
        np.testing.assert_allclose(e["c"].ravel(), ref, rtol=1e-9)

    def test_rows_complete_default_and_pairwise(self):
        Xn = self.X.copy()
        Xn[0, 0] = np.nan
        Xn[1, 1] = np.nan
        for extra in ("'Rows','complete'", ""):
            src = f"[a,b,c,d,e,f]=pca({fmt(Xn)}" \
                + (f",{extra}" if extra else "") + ");"
            e = env(src)
            ref = np.linalg.eigvalsh(np.cov(self.X[2:].T))[::-1]
            np.testing.assert_allclose(e["c"].ravel(), ref,
                                       rtol=1e-9)
            self.assertTrue(np.all(np.isnan(e["b"][:2])))
            self.assertTrue(np.all(np.isnan(e["d"][:2].ravel())))
            np.testing.assert_allclose(e["f"].ravel(),
                                       self.X[2:].mean(0),
                                       rtol=1e-9)
        e = env(f"[a,b,c]=pca({fmt(Xn)},'Rows','pairwise');")
        cov = np.zeros((4, 4))
        for i in range(4):
            for j in range(4):
                ok = ~np.isnan(Xn[:, i]) & ~np.isnan(Xn[:, j])
                cov[i, j] = np.cov(Xn[ok, i], Xn[ok, j])[0, 1]
        ref = np.linalg.eigvalsh(cov)[::-1]
        np.testing.assert_allclose(e["c"].ravel(), ref, rtol=1e-9)

    def test_errors(self):
        for src in (f"[a,b]=pca({self.Xs},'VariableWeights',"
                    f"[1 -1 1 1]);",
                    f"[a,b]=pca({self.Xs},'VariableWeights',"
                    f"[1 2]);",
                    "[a,b]=pca([1 NaN;2 3;4 5],'Rows','all');",
                    f"[a,b]=pca({self.Xs},'Rows','bogus');"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestProcrustes349(unittest.TestCase):
    def _ref(self, X, Y, reflection=True, scaling=True):
        X0, Y0 = X - X.mean(0), Y - Y.mean(0)
        U, s, Vt = np.linalg.svd(Y0.T @ X0)
        if not reflection and np.linalg.det(U @ Vt) < 0:
            U[:, -1] *= -1
            s[-1] *= -1
        T = U @ Vt
        b = s.sum() / np.sum(Y0 ** 2) if scaling else 1.0
        Z = b * (Y0 @ T) + X.mean(0)
        return np.sum((X - Z) ** 2) / np.sum(X0 ** 2), Z, T, b

    def test_reflection_scaling_options(self):
        Yr = C * np.array([-1., 1, 1])
        for opts, kw in (("'Reflection',false",
                          dict(reflection=False)),
                         ("'Scaling',false", dict(scaling=False)),
                         ("'Reflection',false,'Scaling',false",
                          dict(reflection=False, scaling=False)),
                         ("'Reflection',true,'Scaling',true",
                          dict())):
            Y = Yr if "Reflection" in opts else C * 2.5 + 3
            e = env(f"[a,b,c]=procrustes({CS},{fmt(Y)},{opts});")
            d, Z, T, b = self._ref(C, Y, **kw)
            self.assertAlmostEqual(float(e["a"].ravel()[0]), d,
                                   places=9, msg=opts)
            np.testing.assert_allclose(e["b"], Z, atol=1e-8)
            tr = e["c"].data[0][0]
            self.assertAlmostEqual(float(np.asarray(tr["b"])
                                         .ravel()[0]), b, places=9)
            if not kw.get("reflection", True):
                self.assertAlmostEqual(
                    np.linalg.det(np.asarray(tr["T"], float)), 1.0,
                    places=9)
            # Z = b*Y*T + c exactly
            np.testing.assert_allclose(
                b * (Y @ np.asarray(tr["T"], float))
                + np.asarray(tr["c"], float), e["b"], atol=1e-9)

    def test_y_fewer_columns_and_errors(self):
        e = env(f"[a,b,c]=procrustes({CS},{fmt(C[:, :2])});")
        self.assertEqual(e["b"].shape, C.shape)
        tr = e["c"].data[0][0]
        self.assertEqual(np.asarray(tr["T"]).shape, (2, 3))
        with self.assertRaises(mr.EvalError):
            env(f"[a,b]=procrustes({CS},{CS},'Reflection',"
                f"'bogus');")


class TestSilhouette349(unittest.TestCase):
    def _ref(self, D, lab):
        out = np.zeros(len(lab))
        for i in range(len(lab)):
            same = lab == lab[i]
            same[i] = False
            if not same.any():
                out[i] = 0.0
                continue
            a_ = D[i, same].mean()
            b_ = min(D[i, lab == u].mean()
                     for u in np.unique(lab) if u != lab[i])
            out[i] = (b_ - a_) / max(a_, b_)
        return out

    def test_documented_metrics(self):
        lab = np.repeat([1, 2, 3], 12)
        for metric in ("euclidean", "sqeuclidean", "cityblock",
                       "cosine", "correlation", "hamming",
                       "jaccard"):
            got = val(f"x=silhouette({CS},"
                      f"{fmt(lab.reshape(-1, 1))},'{metric}');")
            ref = self._ref(cdist(C, C, metric), lab)
            np.testing.assert_allclose(got.ravel(), ref,
                                       rtol=1e-9, atol=1e-12,
                                       err_msg=metric)

    def test_vector_handle_labels_missing(self):
        lab = np.repeat([1, 2, 3], 12)
        got = val(f"x=silhouette([],{fmt(lab.reshape(-1, 1))},"
                  f"pdist({CS},'cityblock'));")
        ref = self._ref(squareform(pdist(C, "cityblock")), lab)
        np.testing.assert_allclose(got.ravel(), ref, rtol=1e-9)
        got = val(f"x=silhouette({CS},{fmt(lab.reshape(-1, 1))},"
                  f"@(x,Z,w) sqrt(((x-Z).^2)*w),[1;1;1]);")
        ref = self._ref(cdist(C, C, "euclidean"), lab)
        np.testing.assert_allclose(got.ravel(), ref, rtol=1e-9)
        e = env("x=silhouette([0;0.1;5;5.1;9],"
                "{'a';'a';'b';'b';'b'},'cityblock');")
        self.assertEqual(e["x"].shape, (5, 1))
        e = env("x=silhouette([0;0.1;5;5.1;9],[1;1;2;2;NaN]);")
        self.assertTrue(np.isnan(e["x"][4, 0]))
        # default metric convention: euclidean
        a = val(f"x=silhouette({CS},{fmt(lab.reshape(-1, 1))});")
        b = val(f"x=silhouette({CS},{fmt(lab.reshape(-1, 1))},"
                f"'euclidean');")
        np.testing.assert_allclose(a, b, rtol=1e-12)

    def test_errors(self):
        for src in (f"x=silhouette({CS},ones(36,1),'cityblock');",
                    "x=silhouette([0 0;1 1],[1;2],'bogus');",
                    "x=silhouette([0 0;0 0;1 1],[1;1;2],'cosine');",
                    "x=silhouette([],[1;2;3],[1 2]);"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


if __name__ == "__main__":
    unittest.main()
