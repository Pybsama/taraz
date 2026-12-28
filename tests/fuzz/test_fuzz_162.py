#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for Lane-2 ksdensity fuzz (step 162).

Witness: seeded differential fuzzing of ksdensity (ext_fuzz162.py,
new -- the function was absent from Taraz) against SciPy
(gaussian_kde for the normal kernel, scipy.stats mixture CDFs for
normal/box/triangle kernels) and the MathWorks contract
(epanechnikov unit-sd kernel, log/reflection boundary correction
with the documented reflection cdf formula, Kaplan-Meier weights
for 'Censoring', normal-reference default bandwidth with MAD
scale).  760 cases per seed (seeds 162162 / 2718 / 42) + 40
validation cases = 2320.  Before: 2320 mismatches (undefined
function).  After: 0, and no RuntimeWarning leaks.

This guard replays a seeded subset of every category plus the
contract properties (density integrates to one, cdf inverts
icdf, survivor + cdf = 1, uncensored censoring is a no-op).
"""
import math
import unittest
import warnings

import numpy as np
from scipy import stats as st
from scipy.optimize import brentq

import mr

SQ3, SQ5, SQ6 = math.sqrt(3), math.sqrt(5), math.sqrt(6)
KERNELS = ["normal", "box", "triangle", "epanechnikov"]


def kpdf(kernel, u):
    u = np.asarray(u, float)
    if kernel == "normal":
        return st.norm.pdf(u)
    if kernel == "box":
        return st.uniform.pdf(u, -SQ3, 2 * SQ3)
    if kernel == "triangle":
        return st.triang.pdf(u, 0.5, -SQ6, 2 * SQ6)
    return np.where(np.abs(u) <= SQ5,
                    3 / (4 * SQ5) * (1 - u ** 2 / 5), 0.0)


def kcdf(kernel, u):
    u = np.asarray(u, float)
    if kernel == "normal":
        return st.norm.cdf(u)
    if kernel == "box":
        return st.uniform.cdf(u, -SQ3, 2 * SQ3)
    if kernel == "triangle":
        return st.triang.cdf(u, 0.5, -SQ6, 2 * SQ6)
    uc = np.clip(u, -SQ5, SQ5)
    return 0.5 + 3 * uc / (4 * SQ5) - uc ** 3 / (4 * SQ5 ** 3)


def mix(kernel, x, w, pts, bw, cdf=False):
    u = (np.asarray(pts)[:, None] - np.asarray(x)[None, :]) / bw
    out = (kcdf if cdf else kpdf)(kernel, u) @ w
    return out if cdf else out / bw


def run(src):
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        return mr.run_source(src).env


def lit(v):
    return "[" + ";".join(repr(float(t)) for t in np.ravel(v)) + "]"


def litrow(v):
    return "[" + " ".join(repr(float(t)) for t in np.ravel(v)) + "]"


def call(src):
    e = run("[f,xi,bw] = " + src + ";")
    return (np.asarray(e["f"], float), np.asarray(e["xi"], float),
            np.asarray(e["bw"], float))


class TestSeededAgreement(unittest.TestCase):
    def test_unbounded_vs_scipy(self):
        rng = np.random.default_rng(162162)
        for i in range(48):
            kernel = KERNELS[i % 4]
            fun = ["pdf", "cdf", "survivor", "cumhazard"][i % 4]
            n = int(rng.choice([5, 30, 120]))
            x = [rng.normal(2, 3, n), rng.exponential(2, n),
                 rng.standard_t(4, n),
                 np.round(rng.normal(0, 2, n), 1)][i % 4]
            bw = float(rng.uniform(0.15, 2.5))
            pts = rng.normal(0, 4, 9)
            if fun == "cumhazard":
                pts = np.minimum(pts, np.quantile(x, 0.9))
            w = np.full(n, 1 / n)
            if kernel == "normal" and fun == "pdf":
                ref = st.gaussian_kde(
                    x, bw_method=bw / np.std(x, ddof=1)).pdf(pts)
            elif fun == "pdf":
                ref = mix(kernel, x, w, pts, bw)
            else:
                F = mix(kernel, x, w, pts, bw, cdf=True)
                with np.errstate(divide="ignore"):
                    ref = {"cdf": F, "survivor": 1 - F,
                           "cumhazard": -np.log(1 - F)}[fun]
            f, xi, bw_out = call(
                f"ksdensity({lit(x)}, {litrow(pts)}, 'Kernel', "
                f"'{kernel}', 'Bandwidth', {bw!r}, "
                f"'Function', '{fun}')")
            np.testing.assert_allclose(f.ravel(), ref, rtol=2e-9,
                                       atol=2e-9)
            np.testing.assert_allclose(xi.ravel(), pts)
            self.assertAlmostEqual(bw_out[0, 0], bw)

    def test_weights_and_nan(self):
        rng = np.random.default_rng(2718)
        for i in range(16):
            kernel = KERNELS[i % 4]
            n = 60
            x = rng.normal(0, 2, n)
            wraw = rng.uniform(0, 3, n)
            wraw[::7] = 0
            xh = x.copy()
            xh[[1, 4]] = np.nan
            keep = ~np.isnan(xh)
            pts = rng.normal(0, 3, 7)
            ref = mix(kernel, x[keep], wraw[keep] / wraw[keep].sum(),
                      pts, 0.7)
            f, _, _ = call(
                f"ksdensity({lit(xh)}, {lit(pts)}, 'Kernel', "
                f"'{kernel}', 'Bandwidth', 0.7, 'Weights', "
                f"{lit(wraw)})")
            np.testing.assert_allclose(f.ravel(), ref, rtol=2e-9,
                                       atol=2e-9)

    def test_support_boundary_correction(self):
        rng = np.random.default_rng(42)
        for i in range(32):
            kernel = KERNELS[i % 4]
            bc = ["log", "reflection"][i % 2]
            fun = ["pdf", "cdf"][i % 2]
            n = 80
            pos = np.abs(rng.normal(0, 2, n)) + 0.05
            if i % 4 < 2:
                data, sup, pts = pos, "'positive'", \
                    rng.uniform(-1, 8, 9)
                L, U = 0.0, np.inf
            else:
                L, U = -1.0, 9.0
                data = L + (U - L) / (1 + np.exp(-pos / 3))
                sup, pts = f"[{L} {U}]", rng.uniform(L - 1, U + 1, 9)
            bw = 0.8 if bc == "reflection" else 0.27
            w = np.full(n, 1 / n)
            if bc == "log":
                if np.isinf(U):
                    y, t = np.log(data), np.log(
                        np.where(pts > 0, pts, np.nan))
                    jac = 1 / np.where(pts > 0, pts, np.nan)
                    inside = pts > 0
                else:
                    y = np.log((data - L) / (U - data))
                    inside = (pts > L) & (pts < U)
                    safe = np.where(inside, pts, L + 1)
                    t = np.log((safe - L) / (U - safe))
                    jac = (U - L) / ((safe - L) * (U - safe))
                if fun == "pdf":
                    ref = np.zeros_like(pts)
                    ref[inside] = mix(kernel, y, w, t[inside],
                                      bw) * jac[inside]
                else:
                    ref = np.where(pts <= L, 0.0, 1.0)
                    ref[inside] = mix(kernel, y, w, t[inside], bw,
                                      cdf=True)
            else:
                copies = [data, 2 * L - data] + \
                    ([] if np.isinf(U) else [2 * U - data])
                if fun == "pdf":
                    ref = sum(mix(kernel, c, w, pts, bw)
                              for c in copies)
                    ref = np.where((pts >= L) & (pts <= U), ref, 0.0)
                else:
                    ref = sum(mix(kernel, c, w, pts, bw, cdf=True)
                              for c in copies) - sum(
                        mix(kernel, c, w, [L], bw, cdf=True)[0]
                        for c in copies)
                    ref = np.where(pts < L, 0.0, ref)
                    if np.isfinite(U):
                        FU = sum(mix(kernel, c, w, [U], bw,
                                     cdf=True)[0] for c in copies) \
                            - sum(mix(kernel, c, w, [L], bw,
                                      cdf=True)[0] for c in copies)
                        ref = np.where(pts > U, FU, ref)
            f, _, _ = call(
                f"ksdensity({lit(data)}, {litrow(pts)}, 'Kernel', "
                f"'{kernel}', 'Bandwidth', {bw}, 'Function', "
                f"'{fun}', 'Support', {sup}, "
                f"'BoundaryCorrection', '{bc}')")
            np.testing.assert_allclose(f.ravel(), ref, rtol=2e-9,
                                       atol=2e-9)

    def test_icdf_inverts_reference_cdf(self):
        rng = np.random.default_rng(7)
        for i in range(16):
            kernel = KERNELS[i % 4]
            x = rng.normal(1, 2, 50)
            bw, p = 0.9, rng.uniform(0.02, 0.98, 6)
            w = np.full(50, 1 / 50)
            ref = np.array([brentq(
                lambda t: mix(kernel, x, w, [t], bw, cdf=True)[0] - q,
                x.min() - 12 * bw, x.max() + 12 * bw, xtol=1e-13)
                for q in p])
            f, xi, _ = call(
                f"ksdensity({lit(x)}, {litrow(p)}, 'Kernel', "
                f"'{kernel}', 'Bandwidth', {bw}, "
                f"'Function', 'icdf')")
            np.testing.assert_allclose(f.ravel(), ref, rtol=1e-7,
                                       atol=1e-7)
            np.testing.assert_allclose(xi.ravel(), p)

    def test_default_bandwidth_and_grid(self):
        rng = np.random.default_rng(11)
        for i in range(12):
            kernel = KERNELS[i % 4]
            x = rng.normal(0, 3, 90) if i % 2 else \
                rng.exponential(2, 90)
            sig = np.median(np.abs(x - np.median(x))) \
                / 0.6744897501960817
            rbw = sig * (4 / (3 * len(x))) ** 0.2
            f, xi, bw = call(f"ksdensity({lit(x)}, 'Kernel', "
                             f"'{kernel}')")
            self.assertEqual(xi.shape, (100, 1))
            self.assertAlmostEqual(bw[0, 0], rbw, places=12)
            np.testing.assert_allclose(
                xi.ravel(), np.linspace(x.min() - 3 * rbw,
                                        x.max() + 3 * rbw, 100))
            np.testing.assert_allclose(
                f.ravel(), mix(kernel, x, np.full(len(x), 1 / len(x)),
                               xi.ravel(), rbw),
                rtol=2e-9, atol=2e-9)

    def test_bivariate_vs_scipy(self):
        rng = np.random.default_rng(13)
        for i in range(16):
            kernel = KERNELS[i % 4]
            fun = ["pdf", "cdf"][i % 2]
            n = 70
            x1 = rng.normal(0, 2, n)
            X = np.c_[x1, 0.6 * x1 + rng.normal(0, 2, n)]
            P = np.c_[rng.normal(0, 3, 8), rng.normal(0, 3, 8)]
            bwv = np.array([0.7, 1.19])
            if kernel == "normal" and fun == "pdf":
                kde = st.gaussian_kde(X.T)
                kde.covariance = np.diag(bwv ** 2)
                kde.cho_cov = np.linalg.cholesky(kde.covariance)
                kde.log_det = np.log(np.linalg.det(kde.covariance))
                ref = kde.pdf(P.T)
            else:
                g = kcdf if fun == "cdf" else kpdf
                prod = None
                for d in range(2):
                    u = (P[:, d][:, None] - X[:, d][None, :]) / bwv[d]
                    part = g(kernel, u)
                    prod = part if prod is None else prod * part
                ref = prod.mean(axis=1)
                if fun == "pdf":
                    ref = ref / np.prod(bwv)
            xlit = "[" + ";".join(f"{a!r} {b!r}" for a, b in X) + "]"
            plit = "[" + ";".join(f"{a!r} {b!r}" for a, b in P) + "]"
            f, xi, bw = call(
                f"ksdensity({xlit}, {plit}, 'Kernel', '{kernel}', "
                f"'Bandwidth', [{bwv[0]} {bwv[1]}], "
                f"'Function', '{fun}')")
            np.testing.assert_allclose(f.ravel(), ref, rtol=2e-9,
                                       atol=2e-9)
            np.testing.assert_allclose(xi, P)
            np.testing.assert_allclose(bw.ravel(), bwv)

    def test_censoring_km_weights(self):
        rng = np.random.default_rng(17)
        for i in range(8):
            kernel = KERNELS[i % 4]
            n = 60
            x = np.abs(rng.normal(0, 2, n)) + 0.1
            cens = rng.random(n) < 0.35
            cens[:3] = False
            w = np.zeros(n)
            surv = 1.0
            for t in np.unique(x[~cens]):
                at_risk = np.sum(x >= t)
                events = np.sum((x == t) & ~cens)
                w[(x == t) & ~cens] = surv / at_risk
                surv *= 1 - events / at_risk
            w /= w.sum()
            pts = rng.uniform(0, 8, 7)
            ref = mix(kernel, x, w, pts, 0.8)
            censlit = "[" + ";".join("true" if c else "false"
                                     for c in cens) + "]"
            f, _, _ = call(
                f"ksdensity({lit(x)}, {litrow(pts)}, 'Kernel', "
                f"'{kernel}', 'Bandwidth', 0.8, 'Censoring', "
                f"{censlit})")
            np.testing.assert_allclose(f.ravel(), ref, rtol=2e-9,
                                       atol=2e-9)
            # no censoring is a no-op
            f2, _, _ = call(
                f"ksdensity({lit(x)}, {litrow(pts)}, 'Kernel', "
                f"'{kernel}', 'Bandwidth', 0.8, 'Censoring', "
                f"false({n}, 1))")
            f3, _, _ = call(
                f"ksdensity({lit(x)}, {litrow(pts)}, 'Kernel', "
                f"'{kernel}', 'Bandwidth', 0.8)")
            np.testing.assert_allclose(f2, f3, rtol=1e-12, atol=1e-15)

    def test_custom_kernel_and_aliases(self):
        rng = np.random.default_rng(19)
        x = rng.normal(0, 2, 50)
        pts = rng.normal(0, 3, 8)
        s = math.sqrt(3) / math.pi
        u = (pts[:, None] - x[None, :]) / 0.9
        ref = (st.logistic.pdf(u / s) / s).mean(axis=1) / 0.9
        f, _, _ = call(
            f"ksdensity({lit(x)}, {litrow(pts)}, 'Kernel', "
            f"@(u) exp(-u./{s!r}) ./ ({s!r} .* "
            f"(1 + exp(-u./{s!r})).^2), 'width', 0.9)")
        np.testing.assert_allclose(f.ravel(), ref, rtol=2e-9,
                                   atol=2e-9)
        # named kernel 'normpdf' equals the normal kernel;
        # legacy 'epanechinikov' spelling and 'npoints' alias work
        f1, _, _ = call(f"ksdensity({lit(x)}, {litrow(pts)}, "
                        f"'Kernel', 'normpdf', 'Bandwidth', 0.9)")
        f2, _, _ = call(f"ksdensity({lit(x)}, {litrow(pts)}, "
                        f"'Kernel', 'normal', 'Bandwidth', 0.9)")
        np.testing.assert_allclose(f1, f2, rtol=1e-12, atol=1e-12)
        f3, xi3, _ = call(f"ksdensity({lit(x)}, 'Kernel', "
                          f"'epanechinikov', 'npoints', 40)")
        self.assertEqual(xi3.shape, (40, 1))

    def test_properties(self):
        rng = np.random.default_rng(23)
        x = np.abs(rng.normal(0, 2, 200)) + 0.05
        for sup, bc in [("'unbounded'", "log"),
                        ("'positive'", "log"),
                        ("'positive'", "reflection"),
                        ("[0 12]", "reflection")]:
            grid = np.linspace(-6 if sup == "'unbounded'" else 0,
                               12, 6001)
            f, _, _ = call(
                f"ksdensity({lit(x)}, {litrow(grid)}, 'Bandwidth', "
                f"0.5, 'Support', {sup}, 'BoundaryCorrection', "
                f"'{bc}')")
            area = np.trapz(f.ravel(), grid)
            self.assertAlmostEqual(area, 1.0, delta=0.02,
                                   msg=f"{sup} {bc} area={area}")
        # cdf(icdf(p)) == p and survivor + cdf == 1
        p = np.linspace(0.05, 0.95, 10)
        q, _, _ = call(f"ksdensity({lit(x)}, {litrow(p)}, "
                       f"'Bandwidth', 0.5, 'Function', 'icdf')")
        F, _, _ = call(f"ksdensity({lit(x)}, {litrow(q.ravel())}, "
                       f"'Bandwidth', 0.5, 'Function', 'cdf')")
        np.testing.assert_allclose(F.ravel(), p, atol=1e-8)
        S, _, _ = call(f"ksdensity({lit(x)}, {litrow(q.ravel())}, "
                       f"'Bandwidth', 0.5, 'Function', 'survivor')")
        np.testing.assert_allclose(F.ravel() + S.ravel(), 1.0,
                                   atol=1e-12)
        # bivariate default grid is 900 points
        X = np.c_[x, x * 0.5 + rng.normal(0, 1, len(x))]
        xlit = "[" + ";".join(f"{a!r} {b!r}" for a, b in X) + "]"
        f, xi, bw = call(f"ksdensity({xlit})")
        self.assertEqual((f.shape, xi.shape), ((900, 1), (900, 2)))
        self.assertEqual(bw.shape, (1, 2))

    def test_extreme_scale_and_singleton(self):
        rng = np.random.default_rng(29)
        x = rng.normal(0, 2, 40)
        pts = rng.normal(0, 3, 6)
        base, _, _ = call(f"ksdensity({lit(x)}, {litrow(pts)}, "
                          f"'Bandwidth', 0.8)")
        for k in (-150, 150):
            f, _, _ = call(
                f"ksdensity({lit(x)} * 1e{k}, {litrow(pts)} * 1e{k}, "
                f"'Bandwidth', 0.8e{k})")
            np.testing.assert_allclose(f.ravel() * 10.0 ** k,
                                       base.ravel(), rtol=1e-9,
                                       atol=1e-12)
        f, _, _ = call("ksdensity([2.5], [2.5], 'Bandwidth', 0.5)")
        self.assertAlmostEqual(f[0, 0],
                               st.norm.pdf(0) / 0.5, places=12)


class TestValidation(unittest.TestCase):
    def test_deliberate_errors(self):
        x = lit(np.linspace(-2, 2, 20))
        X2 = "[" + ";".join(f"{v!r} {v!r}"
                            for v in np.linspace(-2, 2, 20)) + "]"
        bad = [
            "ksdensity([])",
            f"ksdensity({x}, 'Bandwidth', 0)",
            f"ksdensity({x}, 'Bandwidth', -1)",
            f"ksdensity({x}, 'Bandwidth', NaN)",
            f"ksdensity({x}, 'Bandwidth', [1 2])",
            f"ksdensity({x}, 'Kernel', 'cauchy')",
            f"ksdensity({x}, 'Function', 'hazard')",
            f"ksdensity({x}, 'Support', 'negative')",
            f"ksdensity({x}, 'Support', [5 5])",
            f"ksdensity({x}, 'Support', 'positive')",
            f"ksdensity({x}, 'BoundaryCorrection', 'mirror')",
            f"ksdensity({x}, 'NumPoints', 0)",
            f"ksdensity({x}, 'NumPoints', 2.5)",
            f"ksdensity({x}, [0 1], 'NumPoints', 10)",
            f"ksdensity({x}, 'Weights', ones(3, 1))",
            f"ksdensity({x}, 'Weights', -ones(20, 1))",
            f"ksdensity({x}, 'Weights', zeros(20, 1))",
            f"ksdensity({x}, 'Censoring', ones(3, 1))",
            f"ksdensity({x}, 'Censoring', true(20, 1))",
            f"ksdensity({x}, 'Bandwidth', 1, 'width', 2)",
            f"ksdensity({x}, 'Bogus', 1)",
            f"ksdensity({x}, 'Bandwidth')",
            "ksdensity('hello')",
            "ksdensity([1+2i; 2; 3; 4])",
            "ksdensity([1; 2; Inf; 4])",
            "ksdensity(ones(5, 3))",
            f"ksdensity({x}, [-0.1 0.5], 'Function', 'icdf')",
            f"ksdensity({x}, [0.5], 'Function', 'icdf', "
            f"'Kernel', @(u) exp(-u.^2))",
            "ksdensity(ones(10, 1))",
            "ksdensity([3])",
            f"ksdensity({X2}, 'Function', 'icdf')",
            f"ksdensity({X2}, 'NumPoints', 10)",
            f"ksdensity({X2}, 'Censoring', false(20, 1))",
            f"ksdensity({X2}, [0 1 2])",
            f"ksdensity({x}, 'Kernel', 3)",
            f"ksdensity({x}, 'Function', 3)",
            f"ksdensity({x}, 'Support', 3)",
        ]
        for src in bad:
            with self.assertRaises(mr.EvalError, msg=src) as cm:
                run("[f,xi,bw] = " + src + ";")
            self.assertIn("ksdensity:", str(cm.exception), msg=src)


if __name__ == "__main__":
    unittest.main(verbosity=2)
