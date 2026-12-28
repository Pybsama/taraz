#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 346 guard: multivariate statistics & clustering.

Witness: fuzz346_scratch.py -- seeds 346346/2718/42 vs
scipy.cluster/scipy.spatial/scipy.stats, closed forms and the
documented MathWorks contract; 8627 mismatches / 64460 elements
before ext_fuzz346, 7203 / 64460 after (9 missing documented
names added there, 1424 elements).  The catalogued core defects
D1..D8 were closed in step 349 (ext_compat349.py); the former
expectedFailure pins below now assert the documented behaviour
directly.
"""
import os
import sys
import unittest

import numpy as np
from scipy.cluster.hierarchy import inconsistent as sp_inconsistent
from scipy.cluster.hierarchy import linkage as sp_linkage
from scipy.spatial.distance import pdist as sp_pdist

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import mr  # noqa: E402


def env(src):
    return mr.run_source(src).env


def val(src, var="x"):
    return np.asarray(env(src)[var], dtype=float)


def fmt(a):
    a = np.asarray(a, dtype=float)
    return "[" + ";".join(" ".join(repr(float(v)) for v in r)
                          for r in a) + "]"


class TestMultivarGreen346(unittest.TestCase):
    def test_ppca_barttest(self):
        rng = np.random.default_rng(7)
        X = rng.normal(size=(40, 4)) @ rng.normal(size=(4, 4))
        e = env(f"[a,b,c,d,f]=ppca({fmt(X)},2);")
        ev = np.linalg.eigvalsh(np.cov(X.T))[::-1]
        np.testing.assert_allclose(np.asarray(e["c"]).ravel(),
                                   ev[:2], rtol=1e-9)
        self.assertAlmostEqual(float(np.asarray(e["f"]).ravel()[0]),
                               float(ev[2:].mean()), places=9)
        np.testing.assert_allclose(np.asarray(e["d"]).ravel(),
                                   X.mean(axis=0), rtol=1e-9)
        e = env(f"[a,b]=barttest({fmt(X)},0.05);")
        self.assertTrue(0 <= float(np.asarray(e["a"]).ravel()[0]) <= 3)
        self.assertEqual(np.asarray(e["b"]).shape, (4, 1))
        with self.assertRaises(mr.EvalError):
            env("x=ppca([1 2;3 4;5 6],2);")
        with self.assertRaises(mr.EvalError):
            env("x=barttest([1 2;3 4],1.5);")

    def test_inconsistent_optimalleaforder(self):
        rng = np.random.default_rng(3)
        C = np.vstack([rng.normal(0, 0.4, (8, 2)),
                       rng.normal(6, 0.4, (8, 2))])
        Z = sp_linkage(C, "average")
        got = val(f"x=inconsistent(linkage({fmt(C)},'average'));")
        np.testing.assert_allclose(got, sp_inconsistent(Z, 2),
                                   rtol=1e-9, atol=1e-12)
        order = val(f"x=optimalleaforder(linkage({fmt(C)},'average'),"
                    f"pdist({fmt(C)}));").ravel()
        self.assertEqual(sorted(order.astype(int)),
                         list(range(1, 17)))
        from scipy.spatial.distance import squareform
        Dm = squareform(sp_pdist(C))
        adj = sum(Dm[int(order[i]) - 1, int(order[i + 1]) - 1]
                  for i in range(15))
        from scipy.cluster.hierarchy import leaves_list
        dl = leaves_list(Z)
        adj_def = sum(Dm[dl[i], dl[i + 1]] for i in range(15))
        self.assertLessEqual(adj, adj_def + 1e-9)

    def test_mdscale_gmdistribution(self):
        rng = np.random.default_rng(5)
        C = np.vstack([rng.normal(0, 0.4, (10, 3)),
                       rng.normal(6, 0.4, (10, 3))])
        e = env(f"[a,b]=mdscale(pdist({fmt(C)}),2);")
        self.assertEqual(np.asarray(e["a"]).shape, (20, 2))
        self.assertLess(float(np.asarray(e["b"]).ravel()[0]), 0.2)
        e = env("x=gmdistribution([0 0;5 5],"
                "cat(3,eye(2),2*eye(2)),[0.3 0.7]);")
        fields = e["x"].data[0][0]
        np.testing.assert_allclose(fields["Mu"],
                                   [[0, 0], [5, 5]])
        np.testing.assert_allclose(
            np.asarray(fields["ComponentProportion"]).ravel(),
            [0.3, 0.7])
        with self.assertRaises(mr.EvalError):
            env("x=gmdistribution([0 0],[1 0;0 -1],[1]);")

    def test_evalclusters_rangesearch(self):
        rng = np.random.default_rng(9)
        C = np.vstack([rng.normal(0, 0.4, (12, 2)),
                       rng.normal(6, 0.4, (12, 2)),
                       rng.normal(-6, 0.4, (12, 2))])
        for crit in ("silhouette", "CalinskiHarabasz",
                     "DaviesBouldin"):
            e = env(f"x=evalclusters({fmt(C)},'kmeans','{crit}',"
                    f"'KList',[2 3 4]);")
            fields = e["x"].data[0][0]
            self.assertEqual(
                float(np.asarray(fields["OptimalK"]).ravel()[0]), 3)
        e = env(f"ns=createns({fmt(C)});"
                f"[a,b]=rangesearch(ns,[0 0],1.0);")
        idx = np.asarray(e["a"].data[0][0], dtype=float).ravel()
        self.assertTrue(np.all((idx >= 1) & (idx <= 12)))
        with self.assertRaises(mr.EvalError):
            env(f"[a,b]=rangesearch({fmt(C)},[0 0],-1);")


class TestMultivarDefects346(unittest.TestCase):
    """D1..D8 in fuzz346-fa.md; asserts documented behaviour."""

    def test_d1_cluster_criterion(self):
        e = env("x=cluster(linkage([0;1;3;6]),'Cutoff',2,"
                "'Criterion','distance');")
        self.assertEqual(np.asarray(e["x"]).shape, (4, 1))

    def test_d2_cmdscale_y_columns(self):
        # Y is n-by-p, p = number of positive eigenvalues (2 here)
        e = env("[a,b]=cmdscale(pdist([0 0;1 0;0 1;1 1;2 2]));")
        self.assertEqual(np.asarray(e["a"]).shape, (5, 2))

    def test_d3_dendrogram(self):
        e = env("[a,b,c]=dendrogram(linkage([0;1;3;6]),0);")
        self.assertIsInstance(e["a"], np.ndarray)

    def test_d4_factoran_xtype(self):
        e = env("[a,b]=factoran(cov([1 2 3;2 1 4;3 5 2;4 4 6;"
                "5 7 3;6 5 8]),1,'Xtype','covariance','Nobs',6);")
        self.assertEqual(np.asarray(e["a"]).shape, (3, 1))

    def test_d5_fitgmdist_shared(self):
        e = env("x=fitgmdist([0;0.1;5;5.1;10;10.1],2,"
                "'SharedCovariance',true);")
        self.assertIsNotNone(e["x"])

    def test_d6_pca_options(self):
        e = env("[a,b,c]=pca([1 2;2 1;3 5;4 4;5 7],"
                "'VariableWeights',[1 2]);")
        self.assertEqual(np.asarray(e["a"]).shape, (2, 2))
        e = env("[a,b,c]=pca([1 2;2 NaN;3 5;4 4;5 7],"
                "'Rows','complete');")
        self.assertEqual(np.asarray(e["a"]).shape, (2, 2))

    def test_d7_procrustes_options(self):
        e = env("[a,b,c]=procrustes([0 0;1 0;0 1;1 1],"
                "[0 0;-1 0;0 1;-1 1],'Reflection',false);")
        self.assertGreater(float(np.asarray(e["a"]).ravel()[0]), 0)

    def test_d8_silhouette_distance(self):
        e = env("x=silhouette([0 0;0.1 0;5 5;5.1 5],[1;1;2;2],"
                "'cityblock');")
        self.assertEqual(np.asarray(e["x"]).shape, (4, 1))


if __name__ == "__main__":
    unittest.main()
