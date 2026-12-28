#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 346 Lane 2 scratch: multivariate statistics & clustering.

Reference: scipy.cluster/scipy.spatial/scipy.stats + closed forms +
documented MathWorks contract. 3 seeds, element-counted; a shape
error or EvalError on a valid call counts every reference element
as mismatch; a structurally invalid call is 1 element and must
raise EvalError. Sign/permutation-invariant quantities are compared
invariantly (PCA/canoncorr signs, cluster labels as partitions,
kmeans/gmm component order by matching).
"""
import os
import sys

import numpy as np
from scipy import stats as st
from scipy.cluster.hierarchy import linkage as sp_linkage
from scipy.cluster.hierarchy import inconsistent as sp_inconsistent
from scipy.cluster.hierarchy import cophenet as sp_cophenet
from scipy.cluster.hierarchy import fcluster
from scipy.spatial.distance import pdist as sp_pdist
from scipy.spatial.distance import squareform as sp_squareform
from scipy.spatial.distance import cdist

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import mr  # noqa: E402

SEEDS = [346346, 2718, 42]
results = {}


def sec(name, elems, mism):
    e, m = results.get(name, (0, 0))
    results[name] = (e + elems, m + mism)


def fmt(a):
    a = np.asarray(a, dtype=float)
    if a.ndim == 0:
        return repr(float(a))
    if a.ndim == 1:
        return "[" + " ".join(repr(float(v)) for v in a) + "]"
    return "[" + ";".join(" ".join(repr(float(v)) for v in r)
                          for r in a) + "]"


def run(src):
    return mr.run_source(src).env


def cmp(name, src, ref, var="x", rtol=1e-7, atol=1e-9):
    ref = np.asarray(ref, dtype=float)
    if ref.ndim == 1:
        ref = ref.reshape(1, -1)
    try:
        got = np.asarray(run(src)[var], dtype=float)
    except Exception:
        sec(name, ref.size, ref.size)
        return None
    if got.shape != ref.shape:
        sec(name, ref.size, ref.size)
        return got
    bad = ~np.isclose(got, ref, rtol=rtol, atol=atol, equal_nan=True)
    bad |= np.isinf(ref) & (got != ref)
    sec(name, ref.size, int(bad.sum()))
    return got


def cmp_abs(name, src, ref, var="x"):
    ref = np.abs(np.asarray(ref, dtype=float))
    try:
        got = np.abs(np.asarray(run(src)[var], dtype=float))
    except Exception:
        sec(name, ref.size, ref.size)
        return
    if got.shape != ref.shape:
        sec(name, ref.size, ref.size)
        return
    sec(name, ref.size,
        int((~np.isclose(got, ref, rtol=1e-7, atol=1e-9)).sum()))


def partition_cmp(name, src, ref_labels, var="x"):
    """Labels compared as a partition (co-membership matrix)."""
    ref = np.asarray(ref_labels).ravel()
    co = (ref[:, None] == ref[None, :]).astype(float)
    try:
        got = np.asarray(run(src)[var], dtype=float).ravel()
    except Exception:
        sec(name, co.size, co.size)
        return
    if got.shape != ref.shape:
        sec(name, co.size, co.size)
        return
    gco = (got[:, None] == got[None, :]).astype(float)
    sec(name, co.size, int((gco != co).sum()))


def expect_err(name, src):
    try:
        run(src)
        sec(name, 1, 1)
    except mr.EvalError:
        sec(name, 1, 0)
    except Exception:
        sec(name, 1, 1)


def struct_field(env, var, field):
    return env[var].data[0][0][field]


for seed in SEEDS:
    rng = np.random.default_rng(seed)
    n, p = 36, 4
    A = rng.normal(size=(p, p))
    X = rng.normal(size=(n, p)) @ A + rng.normal(size=p) * 3
    Y = X @ rng.normal(size=(p, 3)) + 0.3 * rng.normal(size=(n, 3))
    # well-separated clusters
    C = np.vstack([rng.normal(0, 0.4, (15, 3)),
                   rng.normal(6, 0.4, (15, 3)),
                   rng.normal(-6, 0.4, (15, 3)) + [0, 6, 0]])
    clab = np.repeat([1, 2, 3], 15)
    Xs, Cs, Ys = fmt(X), fmt(C), fmt(Y)

    # ---------------- pca family
    Xc = X - X.mean(0)
    cov = np.cov(X.T)
    evals, evecs = np.linalg.eigh(cov)
    order = np.argsort(evals)[::-1]
    evals, evecs = evals[order], evecs[:, order]
    score = Xc @ evecs
    src = f"[a,b,c,d,e,f]=pca({Xs});"
    cmp_abs("pca", src, evecs, "a")
    cmp_abs("pca", src, score, "b")
    cmp("pca", src, evals.reshape(-1, 1), "c")
    cmp("pca", src, np.sum(score ** 2 / evals, axis=1).reshape(-1, 1),
        "d")  # tsquared
    cmp("pca", src, (100 * evals / evals.sum()).reshape(-1, 1), "e")
    cmp("pca", src, X.mean(0).reshape(1, -1), "f")
    cmp_abs("pca-numcomp", f"[a,b,c]=pca({Xs},'NumComponents',2);",
            evecs[:, :2], "a")
    cmp("pca-numcomp", f"[a,b,c]=pca({Xs},'NumComponents',2);",
        evals[:2].reshape(-1, 1), "c")
    # Centered false: eig of X'X/(n-1)
    ev2 = np.linalg.eigvalsh(X.T @ X / (n - 1))[::-1]
    cmp("pca-centered", f"[a,b,c]=pca({Xs},'Centered',false);",
        ev2.reshape(-1, 1), "c")
    cmp("pca-eig", f"[a,b,c]=pca({Xs},'Algorithm','eig');",
        evals.reshape(-1, 1), "c")
    # documented options that may be missing (defect candidates)
    w = rng.uniform(0.5, 2, p)
    cmp("pca-variableweights",
        f"[a,b,c]=pca({Xs},'VariableWeights',{fmt(w)});",
        np.linalg.eigvalsh(np.diag(np.sqrt(w)) @ cov
                           @ np.diag(np.sqrt(w)))[::-1].reshape(-1, 1),
        "c")
    Xn = X.copy(); Xn[0, 0] = np.nan; Xn[1, 1] = np.nan
    cmp("pca-rows",
        f"[a,b,c]=pca({fmt(Xn)},'Rows','complete');",
        np.linalg.eigvalsh(np.cov(X[2:].T))[::-1].reshape(-1, 1), "c")
    # pcacov / pcares
    cmp_abs("pcacov", f"[a,b,c]=pcacov({fmt(cov)});", evecs, "a")
    cmp("pcacov", f"[a,b,c]=pcacov({fmt(cov)});",
        evals.reshape(-1, 1), "b")
    resid = Xc - score[:, :2] @ evecs[:, :2].T
    cmp_abs("pcares", f"x=pcares({Xs},2);", resid)
    # ppca (missing name): pcvar = latent of first q, mu, v = mean
    # of remaining latent (ML residual variance, Tipping-Bishop)
    q = 2
    cmp("ppca", f"[a,b,c,d,e]=ppca({Xs},{q});",
        evals[:q].reshape(-1, 1), "c")
    cmp("ppca", f"[a,b,c,d,e]=ppca({Xs},{q});",
        X.mean(0).reshape(1, -1), "d")
    cmp("ppca", f"[a,b,c,d,e]=ppca({Xs},{q});",
        np.array([[evals[q:].mean()]]), "e")
    cmp_abs("ppca", f"[a,b,c,d,e]=ppca({Xs},{q});", evecs[:, :q], "a")

    # ---------------- canoncorr
    # reference via SVD of whitened cross-covariance
    def canon_ref(X1, X2):
        n1 = len(X1)
        c11 = np.cov(X1.T); c22 = np.cov(X2.T)
        c12 = np.cov(X1.T, X2.T)[:X1.shape[1], X1.shape[1]:]
        w1 = np.linalg.inv(np.linalg.cholesky(c11)).T
        w2 = np.linalg.inv(np.linalg.cholesky(c22)).T
        U, s, Vt = np.linalg.svd(w1.T @ c12 @ w2)
        Acoef = w1 @ U; Bcoef = w2 @ Vt.T
        d=min(X1.shape[1],X2.shape[1]); return s[:d], Acoef[:,:d], Bcoef[:,:d]
    r_ref, A_ref, B_ref = canon_ref(X, Y)
    src = f"[a,b,c,d,e,f]=canoncorr({Xs},{Ys});"
    cmp("canoncorr", src, r_ref.reshape(1, -1), "c")
    cmp_abs("canoncorr", src, A_ref, "a")
    cmp_abs("canoncorr", src, B_ref, "b")
    cmp_abs("canoncorr", src, (X - X.mean(0)) @ A_ref, "d")
    cmp_abs("canoncorr", src, (Y - Y.mean(0)) @ B_ref, "e")
    # stats: wilks lambda for remaining dims, Bartlett chisq
    try:
        env = run(src)
        wilks = np.asarray(struct_field(env, "f", "wilks"),
                           dtype=float).ravel()
        ref_w = np.array([np.prod(1 - r_ref[i:] ** 2)
                          for i in range(len(r_ref))])
        sec("canoncorr-stats", len(ref_w),
            int((~np.isclose(wilks, ref_w, rtol=1e-7)).sum())
            if wilks.shape == ref_w.shape else len(ref_w))
    except Exception:
        sec("canoncorr-stats", len(r_ref), len(r_ref))

    # ---------------- manova1: Wilks lambda + Rao F approx
    grp = np.repeat([1, 2, 3], 12)
    def manova_ref(Xd, g):
        groups = np.unique(g); k = len(groups); nn, pp = Xd.shape
        W = sum((Xd[g == c] - Xd[g == c].mean(0)).T
                @ (Xd[g == c] - Xd[g == c].mean(0)) for c in groups)
        T = (Xd - Xd.mean(0)).T @ (Xd - Xd.mean(0))
        ev = np.sort(np.linalg.eigvals(
            np.linalg.solve(W, T - W)).real)[::-1]
        ev = np.maximum(ev[:min(pp, k - 1)], 0)
        ps = []
        for i in range(len(ev)):
            lam = np.prod(1.0 / (1.0 + ev[i:]))
            chi = -(nn - 1 - (pp + (k - 1) + 1) / 2) * np.log(lam)
            ps.append(float(st.chi2.sf(chi, (pp - i) * (k - 1 - i))))
        return np.array(ps)
    p_ref = manova_ref(X, grp)
    cmp("manova1", f"[a,b]=manova1({Xs},{fmt(grp.reshape(-1,1))});",
        p_ref.reshape(-1, 1), "b", rtol=1e-6, atol=1e-9)
    try:
        dval = float(np.asarray(run(
            f"[a,b]=manova1({Xs},{fmt(grp.reshape(-1,1))});")["a"]
        ).ravel()[0])
        sec("manova1", 1, 0 if 0 <= dval <= min(p, 2) else 1)
    except Exception:
        sec("manova1", 1, 1)
    g2 = np.repeat([1, 2], 18)
    cmp("manova1-2grp", f"[a,b]=manova1({Xs},{fmt(g2.reshape(-1,1))});",
        manova_ref(X, g2).reshape(-1, 1), "b", rtol=1e-6, atol=1e-9)

    # ---------------- barttest (missing): Bartlett dimensionality
    # ndim = smallest d s.t. remaining eigenvalues equal (alpha)
    def bart_ref(Xd, alpha):
        nn, pp = Xd.shape
        ev = np.linalg.eigvalsh(np.cov(Xd.T))[::-1]
        ps = []
        for d in range(pp):
            rem = ev[d:]
            # Bartlett statistic for equality of remaining roots
            # Bartlett (nFactors/Bentler-Yuan): -[n-k-(2q^2+q+2)/(6q)]
            # log Vk, n=N-1, q=p-k, Vk=prod(rem/mean(rem))
            qq = pp - d
            stat_ = ((nn - 1) - d - (2 * qq ** 2 + qq + 2) / (6 * qq)) * (
                qq * np.log(rem.mean()) - np.log(rem).sum())
            df = (pp - d + 2) * (pp - d - 1) / 2
            ps.append(float(st.chi2.sf(stat_, df)) if df > 0 else 1.0)
        nd = next((d for d, pv in enumerate(ps) if pv > alpha), pp - 1)
        return nd, np.array(ps)
    nd_ref, bp_ref = bart_ref(X, 0.05)
    cmp("barttest", f"[a,b]=barttest({Xs},0.05);",
        np.array([[float(nd_ref)]]), "a")
    cmp("barttest", f"[a,b]=barttest({Xs},0.05);",
        bp_ref.reshape(-1, 1), "b", rtol=1e-5, atol=1e-8)

    # ---------------- factoran invariants
    # 1-factor model on C-like data with strong common factor
    f1 = rng.normal(size=(60, 1))
    Xf = f1 @ np.array([[0.9, 0.8, 0.7, 0.6]]) \
        + 0.5 * rng.normal(size=(60, 4))
    try:
        env = run(f"[a,b,c,d]=factoran({fmt(Xf)},1);")
        lam_f = np.asarray(env["a"], dtype=float)
        psi = np.asarray(env["b"], dtype=float).ravel()
        # psi in [0,1] (unique variances of correlation metric)
        sec("factoran", len(psi),
            int(((psi < -1e-9)
                 | (psi > np.var(Xf, axis=0, ddof=1) + 1e-9)).sum()))
        # implied corr close to sample corr off-diagonal
        R = np.cov(Xf.T)
        implied = lam_f @ lam_f.T
        off = ~np.eye(4, dtype=bool)
        sec("factoran", int(off.sum()),
            int((np.abs(implied[off] - R[off]) > 0.25).sum()))
        # loadings sign pattern all same (true model)
        sec("factoran", 4,
            int((np.sign(lam_f.ravel())
                 != np.sign(lam_f.ravel()[0])).sum()))
    except Exception:
        sec("factoran", 4 + 12 + 4, 4 + 12 + 4)
    cmp("factoran-xtype",
        f"[a,b]=factoran({fmt(np.corrcoef(Xf.T))},1,"
        f"'Xtype','covariance','Nobs',60);",
        np.zeros((4, 1)), "b", rtol=1e9, atol=1e9)  # shape only

    # ---------------- linkage / cluster / cophenet / inconsistent
    D = sp_pdist(C)
    for meth in ["single", "complete", "average", "ward",
                 "centroid", "median", "weighted"]:
        Z = sp_linkage(C, meth)
        cmp(f"linkage-{meth}",
            f"z=linkage({Cs},'{meth}'); x=z(:,3);",
            Z[:, 2].reshape(-1, 1), rtol=1e-7)
        # merge pairs as unordered sets per row
        try:
            got = np.asarray(run(f"x=linkage({Cs},'{meth}');")["x"],
                             dtype=float)
            ok = got.shape == (len(Z), 3) and all(
                sorted(got[i, :2]) == sorted(Z[i, :2] + 1)
                for i in range(len(Z)))
            sec(f"linkage-{meth}", 2 * len(Z),
                0 if ok else 2 * len(Z))
        except Exception:
            sec(f"linkage-{meth}", 2 * len(Z), 2 * len(Z))
    Z = sp_linkage(C, "average")
    cmp("cophenet", f"x=cophenet(linkage({Cs},'average'),"
        f"pdist({Cs}));",
        np.array([[sp_cophenet(Z, D)[0]]]), rtol=1e-9)
    partition_cmp("cluster-maxclust",
                  f"x=cluster(linkage({Cs},'average'),'MaxClust',3);",
                  fcluster(Z, 3, criterion="maxclust"))
    partition_cmp("cluster-cutoff",
                  f"x=cluster(linkage({Cs},'average'),'Cutoff',1.5);",
                  fcluster(Z, 1.5, criterion="distance"))
    partition_cmp("cluster-criterion",
                  f"x=cluster(linkage({Cs},'average'),'Cutoff',1.5,"
                  f"'Criterion','distance');",
                  fcluster(Z, 1.5, criterion="distance"))
    partition_cmp("clusterdata",
                  f"x=clusterdata({Cs},'Linkage','average',"
                  f"'MaxClust',3);",
                  fcluster(Z, 3, criterion="maxclust"))
    partition_cmp("clusterdata-cutoff",
                  f"x=clusterdata({Cs},'Linkage','average',"
                  f"'Cutoff',1.5);",
                  fcluster(Z, 1.5, criterion="distance"))
    # inconsistent (missing): scipy columns mean/std/count/coeff
    inc = sp_inconsistent(Z, 2)
    cmp("inconsistent", f"x=inconsistent(linkage({Cs},'average'));",
        inc, rtol=1e-7, atol=1e-9)
    inc3 = sp_inconsistent(Z, 3)
    cmp("inconsistent-depth",
        f"x=inconsistent(linkage({Cs},'average'),3);", inc3,
        rtol=1e-7, atol=1e-9)
    # optimalleaforder (missing): permutation, adjacent sum <=
    # dendrogram default order adjacent sum
    try:
        got = np.asarray(run(
            f"x=optimalleaforder(linkage({Cs},'average'),"
            f"pdist({Cs}));")["x"], dtype=float).ravel()
        Dm = sp_squareform(D)
        perm_ok = sorted(got.astype(int)) == list(range(1, 46))
        adj = sum(Dm[int(got[i]) - 1, int(got[i + 1]) - 1]
                  for i in range(44))
        from scipy.cluster.hierarchy import leaves_list
        dl = leaves_list(Z)
        adj_def = sum(Dm[dl[i], dl[i + 1]] for i in range(44))
        sec("optimalleaforder", 45,
            0 if perm_ok and adj <= adj_def + 1e-9 else 45)
    except Exception:
        sec("optimalleaforder", 45, 45)
    # dendrogram T/P: permutation of 1..n; H handles (1 elem)
    try:
        env = run(f"[a,b,c]=dendrogram(linkage({Cs},'average'));")
        T = np.asarray(env["b"], dtype=float).ravel()
        P = np.asarray(env["c"], dtype=float).ravel()
        sec("dendrogram", 90,
            int(sorted(T.astype(int)) != list(range(1, 46))) * 45
            + int(sorted(P.astype(int)) != list(range(1, 46))) * 45)
        sec("dendrogram-H", 1,
            0 if isinstance(env["a"], np.ndarray) else 1)
    except Exception:
        sec("dendrogram", 90, 90)
        sec("dendrogram-H", 1, 1)
    cmp("dendrogram-p0",
        f"[a,b,c]=dendrogram(linkage({Cs},'average'),0);",
        np.zeros((45, 1)), "b", rtol=1e9, atol=1e9)

    # ---------------- kmeans deterministic Start
    starts = np.array([[0.1, 0.2, 0.1], [6, 6, 6], [-6, 0.1, -6]])
    def lloyd(Xd, cents, dist="sqeuclidean"):
        for _ in range(100):
            if dist == "sqeuclidean":
                Dm = cdist(Xd, cents, "sqeuclidean")
            elif dist == "cityblock":
                Dm = cdist(Xd, cents, "cityblock")
            elif dist == "cosine":
                Dm = cdist(Xd, cents, "cosine")
            idx = np.argmin(Dm, axis=1)
            new = cents.copy()
            for k in range(len(cents)):
                if np.any(idx == k):
                    if dist == "cityblock":
                        new[k] = np.median(Xd[idx == k], axis=0)
                    elif dist == "cosine":
                        m_ = Xd[idx == k].mean(0)
                        new[k] = m_ / np.linalg.norm(m_)
                    else:
                        new[k] = Xd[idx == k].mean(0)
            if np.allclose(new, cents):
                cents = new
                break
            cents = new
        if dist == "sqeuclidean":
            Dm = cdist(Xd, cents, "sqeuclidean")
        elif dist == "cityblock":
            Dm = cdist(Xd, cents, "cityblock")
        else:
            Dm = cdist(Xd, cents, "cosine")
        idx = np.argmin(Dm, axis=1)
        sumd = np.array([Dm[idx == k, k].sum()
                         for k in range(len(cents))])
        return idx + 1, cents, sumd, Dm
    for dist in ["sqeuclidean", "cityblock", "cosine"]:
        idx_r, cents_r, sumd_r, Dm_r = lloyd(C, starts.copy(), dist)
        src = (f"[a,b,c,d]=kmeans({Cs},3,'Distance','{dist}',"
               f"'Start',{fmt(starts)});")
        partition_cmp(f"kmeans-{dist}", src, idx_r, "a")
        cmp(f"kmeans-{dist}", src, cents_r, "b", rtol=1e-7)
        cmp(f"kmeans-{dist}", src, sumd_r.reshape(-1, 1), "c",
            rtol=1e-7)
        cmp(f"kmeans-{dist}", src, Dm_r, "d", rtol=1e-7)
    # kmedoids partition on separated clusters
    partition_cmp("kmedoids", f"[a,b]=kmedoids({Cs},3);", clab, "a")

    # ---------------- silhouette
    def sil_ref(Xd, lab, metric="euclidean"):
        Dm = cdist(Xd, Xd, metric)
        out = np.zeros(len(Xd))
        for i in range(len(Xd)):
            same = (lab == lab[i]); same[i] = False
            if not same.any():
                out[i] = 0.0
                continue
            a_ = Dm[i, same].mean()
            b_ = min(Dm[i, lab == c].mean()
                     for c in np.unique(lab) if c != lab[i])
            out[i] = (b_ - a_) / max(a_, b_)
        return out
    cmp("silhouette", f"x=silhouette({Cs},{fmt(clab.reshape(-1,1))});",
        sil_ref(C, clab).reshape(-1, 1), rtol=1e-9)
    cmp("silhouette-dist",
        f"x=silhouette({Cs},{fmt(clab.reshape(-1,1))},'cityblock');",
        sil_ref(C, clab, "cityblock").reshape(-1, 1), rtol=1e-9)
    lab1 = clab.copy(); lab1[0] = 4  # singleton
    cmp("silhouette-singleton",
        f"x=silhouette({Cs},{fmt(lab1.reshape(-1,1))});",
        sil_ref(C, lab1).reshape(-1, 1), rtol=1e-9)

    # ---------------- mahal / cmdscale / procrustes / mdscale
    inv = np.linalg.inv(cov)
    d_ref = np.sum((X[:5] - X.mean(0)) @ inv * (X[:5] - X.mean(0)),
                   axis=1)
    cmp("mahal", f"x=mahal({fmt(X[:5])},{Xs});",
        d_ref.reshape(-1, 1), rtol=1e-9)
    # cmdscale on Euclidean D of C (3-D): Y n x 3 (positive eigs),
    # e eigenvalues of double-centred -D^2/2
    Dc = sp_pdist(C)
    Dm = sp_squareform(Dc)
    nC = len(C)
    Hm = np.eye(nC) - np.ones((nC, nC)) / nC
    Bm = -0.5 * Hm @ (Dm ** 2) @ Hm
    ev_c = np.linalg.eigvalsh(Bm)[::-1]
    cmp("cmdscale-eig", f"[a,b]=cmdscale(pdist({Cs}));",
        ev_c.reshape(-1, 1), "b", rtol=1e-7, atol=1e-7)
    # Y shape + pairwise distances reproduce D
    try:
        Yg = np.asarray(run(f"[a,b]=cmdscale(pdist({Cs}));")["a"],
                        dtype=float)
        if Yg.shape != (nC, 3):
            sec("cmdscale-Y", nC * 3, nC * 3)
        else:
            sec("cmdscale-Y", nC * 3,
                int((np.abs(sp_pdist(Yg) - Dc) > 1e-6).sum()))
    except Exception:
        sec("cmdscale-Y", nC * 3, nC * 3)
    # procrustes: Y = rotated/scaled/translated X
    th = 0.7
    R = np.array([[np.cos(th), -np.sin(th), 0],
                  [np.sin(th), np.cos(th), 0], [0, 0, 1]])
    Yp = 2.5 * (C @ R.T) + np.array([3., -2, 5])
    cmp("procrustes", f"[a,b]=procrustes({Cs},{fmt(Yp)});",
        np.array([[0.0]]), "a", atol=1e-10)
    cmp("procrustes", f"[a,b]=procrustes({Cs},{fmt(Yp)});", C, "b",
        rtol=1e-7, atol=1e-7)
    # Reflection=false on reflected Y: d>0 closed form via SVD
    Yr = C * np.array([-1., 1, 1])
    def proc_d(Xd, Yd, reflection=True, scaling=True):
        X0 = Xd - Xd.mean(0); Y0 = Yd - Yd.mean(0)
        U, s, Vt = np.linalg.svd(Y0.T @ X0)
        T = U @ Vt
        if not reflection and np.linalg.det(T) < 0:
            U[:, -1] *= -1; s[-1] *= -1; T = U @ Vt
        b_ = s.sum() / np.sum(Y0 ** 2) if scaling else 1.0
        Z = b_ * (Y0 @ T) + Xd.mean(0)
        d_ = np.sum((Xd - Z) ** 2) / np.sum(X0 ** 2)
        return d_, Z
    d_r, Z_r = proc_d(C, Yr, reflection=False)
    cmp("procrustes-noreflect",
        f"[a,b,c]=procrustes({Cs},{fmt(Yr)},'Reflection',false);",
        np.array([[d_r]]), "a", rtol=1e-7)
    cmp("procrustes-noreflect",
        f"[a,b,c]=procrustes({Cs},{fmt(Yr)},'Reflection',false);",
        Z_r, "b", rtol=1e-7, atol=1e-8)
    d_s, Z_s = proc_d(C, Yp, scaling=False)
    cmp("procrustes-noscale",
        f"[a,b,c]=procrustes({Cs},{fmt(Yp)},'Scaling',false);",
        np.array([[d_s]]), "a", rtol=1e-7)
    # mdscale (missing): stress small, distances monotone-fit;
    # check stress value range + Y shape + distance correlation
    try:
        env = run(f"[a,b]=mdscale(pdist({Cs}),2);")
        Ym = np.asarray(env["a"], dtype=float)
        stress = float(np.asarray(env["b"]).ravel()[0])
        corr_d = np.corrcoef(sp_pdist(Ym), Dc)[0, 1]
        sec("mdscale", 3,
            int(Ym.shape != (nC, 2)) + int(not (0 <= stress < 0.2))
            + int(corr_d < 0.95))
    except Exception:
        sec("mdscale", 3, 3)

    # ---------------- gmdistribution / fitgmdist / evalclusters
    mu_g = np.array([[0., 0, 0], [6, 6, 6]])
    sig1 = np.eye(3) * 0.5; sig2 = np.eye(3) * 2.0
    # sigma as 3-D array via cat(3,...)
    src_g = (f"x=gmdistribution({fmt(mu_g)},"
             f"cat(3,{fmt(sig1)},{fmt(sig2)}),[0.3 0.7]);")
    try:
        env = run(src_g)
        mu_got = np.asarray(struct_field(env, "x", "Mu"), dtype=float)
        pp_got = np.asarray(struct_field(env, "x",
                                         "ComponentProportion"),
                            dtype=float).ravel()
        sec("gmdistribution", mu_g.size + 2,
            int((~np.isclose(mu_got, mu_g)).sum())
            if mu_got.shape == mu_g.shape else mu_g.size)
        sec("gmdistribution", 0,
            int((~np.isclose(pp_got, [0.3, 0.7])).sum())
            if pp_got.shape == (2,) else 2)
    except Exception:
        sec("gmdistribution", mu_g.size + 2, mu_g.size + 2)
    # diagonal sigma form: mu k x p, sigma p x 1 x k
    try:
        env = run("x=gmdistribution([0 0;5 5],"
                  "cat(3,[1;2],[3;4]),[0.5 0.5]);")
        sec("gmdistribution-diag", 1, 0)
    except Exception:
        sec("gmdistribution-diag", 1, 1)
    # fitgmdist recovery + NLL/AIC/BIC internal consistency
    try:
        env = run(f"x=fitgmdist({Cs},3);")
        mu_f = np.asarray(struct_field(env, "x", "Mu"), dtype=float)
        props = np.asarray(struct_field(env, "x",
                                        "ComponentProportion"),
                           dtype=float).ravel()
        sig_cell = struct_field(env, "x", "Sigma")
        covs = [np.asarray(sig_cell.data[i][0], dtype=float)
                for i in range(3)]
        true_mu = np.array([[0., 0, 0], [6, 6, 6], [-6, 0, -6]])
        # match components greedily
        used = set(); bad_mu = 0
        for tm in true_mu:
            dists = [np.linalg.norm(mu_f[i] - tm) if i not in used
                     else 1e9 for i in range(3)]
            j = int(np.argmin(dists)); used.add(j)
            bad_mu += int(dists[j] > 0.5)
        sec("fitgmdist", 3, bad_mu)
        # NLL from parameters
        ll = np.zeros(len(C))
        for k in range(3):
            ll += props[k] * st.multivariate_normal.pdf(
                C, mu_f[k], covs[k])
        nll_ref = -np.log(ll).sum()
        nll_got = float(np.asarray(struct_field(
            env, "x", "NegativeLogLikelihood")).ravel()[0])
        sec("fitgmdist-nll", 1,
            int(abs(nll_got - nll_ref) > 1e-4 * (1 + abs(nll_ref))))
        npar = 3 * 3 + 2 + 3 * 6
        aic_got = float(np.asarray(struct_field(env, "x", "AIC"))
                        .ravel()[0])
        bic_got = float(np.asarray(struct_field(env, "x", "BIC"))
                        .ravel()[0])
        sec("fitgmdist-aicbic", 2,
            int(abs(aic_got - (2 * nll_ref + 2 * npar)) > 1e-3)
            + int(abs(bic_got - (2 * nll_ref
                                 + npar * np.log(len(C)))) > 1e-3))
    except Exception:
        sec("fitgmdist", 3, 3); sec("fitgmdist-nll", 1, 1)
        sec("fitgmdist-aicbic", 2, 2)
    cmp("fitgmdist-shared",
        f"x=fitgmdist({Cs},3,'SharedCovariance',true);",
        np.zeros((1, 1)), "x", rtol=1e9, atol=1e9) \
        if False else None
    try:
        run(f"x=fitgmdist({Cs},3,'SharedCovariance',true);")
        sec("fitgmdist-shared", 1, 0)
    except Exception:
        sec("fitgmdist-shared", 1, 1)
    # evalclusters (missing): silhouette + CalinskiHarabasz +
    # DaviesBouldin over KList; OptimalK=3 on separated data
    for crit in ["silhouette", "CalinskiHarabasz", "DaviesBouldin"]:
        try:
            env = run(f"x=evalclusters({Cs},'kmeans','{crit}',"
                      f"'KList',[2 3 4]);")
            ok = float(np.asarray(struct_field(env, "x", "OptimalK"))
                       .ravel()[0])
            vals = np.asarray(struct_field(env, "x",
                                           "CriterionValues"),
                              dtype=float).ravel()
            sec(f"evalclusters-{crit}", 4,
                int(ok != 3) + int(vals.shape != (3,))
                + int(not np.all(np.isfinite(vals))) * 2)
        except Exception:
            sec(f"evalclusters-{crit}", 4, 4)

    # ---------------- rangesearch / createns (missing)
    Yq = C[:4] + 0.1
    Dm_q = cdist(Yq, C)
    tot_q = max(sum(int((Dm_q[i] <= 1.0).sum()) for i in range(4)), 1)
    try:
        env = run(f"[a,b]=rangesearch({Cs},{fmt(Yq)},1.0);")
        idx_cell = env["a"]; dist_cell = env["b"]
        bad = 0; tot = 0
        for i in range(4):
            ref_idx = np.where(Dm_q[i] <= 1.0)[0] + 1
            got_idx = np.asarray(idx_cell.data[i][0],
                                 dtype=float).ravel()
            tot += len(ref_idx)
            bad += int(sorted(got_idx.astype(int))
                       != sorted(ref_idx.astype(int))) \
                * max(len(ref_idx), 1)
        sec("rangesearch", tot_q, bad)
    except Exception:
        sec("rangesearch", tot_q, tot_q)
    try:
        env = run(f"ns=createns({Cs});[a,b]=rangesearch(ns,"
                  f"{fmt(Yq)},1.0);")
        sec("createns", 1, 0)
    except Exception:
        sec("createns", 1, 1)

    # ---------------- invalid inputs must EvalError
    for src in [
            "x=pca([1 2;3 4],'NumComponents',5);",
            f"x=kmeans({Cs},0);",
            f"x=linkage({Cs},'bogus');",
            f"x=cluster(linkage({Cs}),'MaxClust',99);",
            f"x=silhouette({Cs},ones(45,1));",
            f"x=mahal([1 2],{Cs});",
            "x=canoncorr([1 2;3 4],[1;2;3]);",
            f"x=manova1({Cs},ones(45,1));",
            "x=ppca([1 2;3 4;5 6],2);",
            "x=inconsistent([1 2]);",
            "x=mdscale([1 2],2);",
            "x=gmdistribution([0 0],[1 0;0 -1],[1]);",
            "x=barttest([1 2;3 4],1.5);",
            f"x=evalclusters({Cs},'kmeans','bogus','KList',[2 3]);",
            f"[a,b]=rangesearch({Cs},[0 0 0],-1);",
            "x=optimalleaforder([1 2 1],[1 2 3]);",
    ]:
        expect_err("invalid", src)

tot_e = sum(e for e, _ in results.values())
tot_m = sum(m for _, m in results.values())
for name in sorted(results):
    e, m = results[name]
    print(f"{name:28s} {e:7d} {m:7d}")
print(f"{'TOTAL':28s} {tot_e:7d} {tot_m:7d}")
