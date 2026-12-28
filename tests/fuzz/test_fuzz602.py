#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 602 Robust Control Toolbox remainder.

All 19 names were absent at lane start (4,784 builtins; the
step-330 control core and hinfsyn/musyn already existed and
are untouched): makeweight, loopsens, diskmargin, getDGM,
getDPM, dm2gm, gm2dm, augw, h2syn, ncfmargin, lft, lncf,
rncf, ltrsyn, mktito, fitmagfrd, ncfmr, h2synOptions,
hinfsynOptions.

Contracts from official MathWorks pages: makeweight gain
constraints (dc, mag at freq or crossover wc, hf, order N
Butterworth, discrete Ts); loopsens eight sensitivity
functions plus Poles/Stable under negative feedback; disk
model F=(1+alpha(1-sigma)/2 delta)/(1-alpha(1+sigma)/2
delta) behind diskmargin/getDGM/getDPM/dm2gm/gm2dm with
tight/balanced getDGM; augw z=[W1 e; W2 u; W3 G u],
e=w-Gu, input/output groups U1/U2 and Y1/Y2; h2syn H2
optimal controller with info.X/info.Y; ncfmargin in [0,1]
with peak frequency and 0/NaN for unstable loops; lft
Redheffer star product with optional nu/ny; lncf/rncf
normalized coprime factorizations; ltrsyn INPUT/OUTPUT
loop recovery; mktito grouping; fitmagfrd stable
minimum-phase magnitude fit with below/above flag; ncfmr
reduction from normalized coprime factorization; option
sets.  Seeded fuzz (three seeds) against independent
references written separately here (disk geometry, frequency
response algebra, scipy Riccati/Lyapunov, dense frequency
sweeps).  Twelve undocumented names rejected.  Deviations
D1-D8 in fuzz602-fa.md; D1-D7 pins removed at step 605 (see compat605-fa.md), D8
recorded without a pin.
"""
import math
import unittest

import numpy as np
from scipy.linalg import (solve_continuous_are as care,
                          solve_continuous_lyapunov as lyap)
from scipy.optimize import minimize_scalar

import mr

NAMES = ("makeweight loopsens diskmargin getDGM getDPM "
         "dm2gm gm2dm augw h2syn ncfmargin lft lncf rncf "
         "ltrsyn mktito fitmagfrd ncfmr h2synOptions "
         "hinfsynOptions").split()
REJECTED = ("gangof4 sensitivityFunction diskMargin "
            "makeWeight loopSens ncfMargin robustMargin "
            "weightFunction coprimeFactor gapMetric "
            "augWeight ltrSyn").split()


def env(src):
    return mr.run_source(src).env


def lit(x):
    x = np.atleast_2d(np.asarray(x, dtype=float))
    return "[" + ";".join(
        " ".join(repr(float(v)) for v in row)
        for row in x) + "]"


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


def sys_tuple(v):
    row = v.data[0][0]
    return tuple(np.asarray(row[k], float)
                 for k in ("A", "B", "C", "D"))


def freq(s, w):
    A, B, C, D = s
    if A.shape[0] == 0:
        return D.astype(complex)
    return C @ np.linalg.solve(1j * w * np.eye(A.shape[0])
                               - A, B) + D


def stable_a(rng, n):
    q, _ = np.linalg.qr(rng.normal(size=(n, n)))
    A = q @ np.diag(-np.exp(rng.normal(0, 0.7, n))) @ q.T
    skew = rng.normal(size=(n, n))
    return A + 0.3 * (skew - skew.T)


def disk_pm(gmin, gmax):
    return math.degrees(math.acos(
        (1 + gmin * gmax) / (gmin + gmax)))


class TestFuzz602(unittest.TestCase):
    def test_names_and_rejected(self):
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS, n)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS, n)
            e = env(f"s=exist('{n}');")
            self.assertEqual(float(get(e).ravel()[0]), 0.0, n)

    def test_documented_examples(self):
        # dm2gm MathWorks examples
        e = env("[GM,PM]=dm2gm(0.5); s=[GM PM];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [1.6667, 28.0725], atol=5e-5)
        e = env("[DGM,DPM]=dm2gm(0.6,0.75); s=[DGM DPM];")
        np.testing.assert_allclose(
            get(e).ravel(),
            [0.6066, 2.2632, -34.2267, 34.2267], atol=5e-5)
        e = env("[DGM,DPM]=dm2gm(0.75,[-0.5;0;0.5]);"
                " s=[DGM DPM];")
        np.testing.assert_allclose(
            get(e),
            [[0.3684, 1.9231, -41.7908, 41.7908],
             [0.4545, 2.2000, -41.1121, 41.1121],
             [0.5200, 2.7143, -41.7908, 41.7908]], atol=5e-5)
        # getDGM MathWorks examples
        e = env("s=getDGM(db2mag(6),40,'tight');")
        np.testing.assert_allclose(get(e).ravel(),
                                   [0.4299, 1.9953], atol=5e-5)
        e = env("s=getDGM(db2mag(5),30,'balanced');")
        np.testing.assert_allclose(get(e).ravel(),
                                   [0.5623, 1.7783], atol=5e-5)
        e = env("s=getDGM([0.9,1.6],[-15,15],'tight');")
        np.testing.assert_allclose(get(e).ravel(),
                                   [0.8603, 1.6000], atol=5e-5)
        e = env("s=getDGM([0.9,1.6],[-15,15],'balanced');")
        np.testing.assert_allclose(get(e).ravel(),
                                   [0.6250, 1.6000], atol=5e-5)
        e = env("s=getDGM(db2mag([4;6;12]),30,'balanced');")
        np.testing.assert_allclose(
            get(e),
            [[0.5774, 1.7321], [0.5012, 1.9953],
             [0.2512, 3.9811]], atol=5e-5)
        # getDPM: [0.5,2] disk phase from disk geometry
        e = env("s=getDPM([0.5 2]);")
        np.testing.assert_allclose(
            get(e).ravel(), [-36.86989765, 36.86989765],
            atol=1e-8)
        # makeweight documented constraints
        e = env("W=makeweight(100,[1,3.16],0.1);"
                " s=[dcgain(W) abs(evalfr(W,1i))];")
        np.testing.assert_allclose(get(e).ravel(), [100, 3.16],
                                   atol=1e-9)
        e = env("W=makeweight(0.316,10,100);"
                " s=[dcgain(W) abs(evalfr(W,10i))];")
        np.testing.assert_allclose(get(e).ravel(), [0.316, 1],
                                   atol=1e-9)
        # ncfmargin: P=1/(s+1), C=0.5 gives b=0.8944
        e = env("s=ncfmargin(tf(1,[1 1]),0.5);")
        np.testing.assert_allclose(get(e).ravel(), [0.89442719],
                                   atol=1e-6)

    def test_fuzz(self):
        cases = 0
        elements = 0
        mismatches = []

        def check(cond, label):
            if not cond:
                mismatches.append(label)

        def close(got, want, label, tol=1e-7):
            nonlocal elements
            got = np.asarray(got, dtype=float)
            want = np.asarray(want, dtype=float)
            elements += want.size
            scale = np.maximum(1.0, np.abs(want))
            check(got.shape == want.shape
                  and np.all(np.abs(got - want)
                             <= tol * scale),
                  f"{label}: got {got} want {want}")

        def close_c(got, want, label, tol=1e-7):
            nonlocal elements
            got = np.asarray(got, dtype=complex)
            want = np.asarray(want, dtype=complex)
            elements += want.size
            scale = np.maximum(1.0, np.abs(want))
            check(got.shape == want.shape
                  and np.all(np.abs(got - want)
                             <= tol * scale),
                  f"{label}: got {got} want {want}")

        for seed in (602602, 2718, 42):
            rng = np.random.default_rng(seed)

            # ---- disk geometry ----
            for trial in range(6):
                cases += 1
                alpha = rng.uniform(0.01, 0.95, 4)
                sigma = rng.uniform(-0.9, 0.9, 4)
                e = env("[DGM,DPM]=dm2gm(" + lit(alpha.reshape(-1, 1))
                        + "," + lit(sigma.reshape(-1, 1))
                        + "); s=[DGM DPM];")
                want = np.empty((4, 4))
                for i in range(4):
                    u = alpha[i] * (1 - sigma[i]) / 2
                    v = alpha[i] * (1 + sigma[i]) / 2
                    gmin = (1 - u) / (1 + v)
                    gmax = (1 + u) / (1 - v)
                    p = disk_pm(gmin, gmax)
                    want[i] = [gmin, gmax, -p, p]
                close(get(e), want, f"dm2gm {seed}", tol=1e-10)
                e = env("[a2,s2]=gm2dm(" + lit(want[:, :2])
                        + "); s=[a2 s2];")
                close(get(e), np.column_stack([alpha, sigma]),
                      f"gm2dm {seed}", tol=1e-9)
                e = env("s=getDPM(" + lit(want[:, :2]) + ");")
                close(get(e), want[:, 2:], f"getDPM {seed}",
                      tol=1e-10)
                gm = rng.uniform(1.05, 4, 3)
                pm = rng.uniform(5, 80, 3)
                for mode in ("tight", "balanced"):
                    src = ";".join(
                        f"D{i}=getDGM({gm[i]!r},{pm[i]!r},"
                        f"'{mode}')" for i in range(3))
                    e = env(src + "; s=[D0;D1;D2];")
                    got = get(e)
                    for i in range(3):
                        gmin, gmax = got[i]
                        elements += 2
                        check(gmin <= 1 / gm[i] + 1e-12
                              and gmax >= gm[i] - 1e-12
                              and disk_pm(gmin, gmax)
                              >= pm[i] - 1e-9,
                              f"getDGM {mode} capture {seed}")
                        if mode == "balanced":
                            check(abs(gmin * gmax - 1) < 1e-12,
                                  f"getDGM balanced {seed}")

            # ---- makeweight ----
            for trial in range(5):
                cases += 1
                dc = float(np.exp(rng.uniform(-2, 4)))
                hf = float(np.exp(rng.uniform(-4, 2)))
                if abs(np.log(dc / hf)) < 0.5:
                    hf = dc / 20
                lo, hi = min(dc, hf), max(dc, hf)
                mag = float(np.exp(rng.uniform(
                    np.log(lo) + 0.1, np.log(hi) - 0.1)))
                fr = float(np.exp(rng.uniform(-2, 2)))
                order = int(rng.integers(1, 4))
                ts = [0.0, 0.0, 0.05][trial % 3]
                if ts > 0 and fr * ts >= math.pi:
                    fr = 1.0
                e = env(f"W=makeweight({dc!r},[{fr!r},{mag!r}],"
                        f"{hf!r},{ts!r},{order}); s=W.A;")
                W = sys_tuple(e["W"])
                ts_out = float(np.asarray(
                    e["W"].data[0][0]["Ts"]).ravel()[0])
                close(np.array([ts_out]), np.array([ts]),
                      f"makeweight Ts {seed}")

                def wfreq(w):
                    if ts > 0:
                        z = np.exp(1j * w * ts)
                        A, B, C, D = W
                        return (C @ np.linalg.solve(
                            z * np.eye(A.shape[0]) - A, B)
                            + D)[0, 0]
                    return freq(W, w)[0, 0]

                close(np.array([abs(wfreq(0.0))]),
                      np.array([dc]), f"makeweight dc {seed}",
                      tol=1e-8)
                close(np.array([abs(wfreq(fr))]),
                      np.array([mag]), f"makeweight mag {seed}",
                      tol=1e-8)
                w_hf = math.pi / ts if ts > 0 else 1e7
                close(np.array([abs(wfreq(w_hf))]),
                      np.array([hf]), f"makeweight hf {seed}",
                      tol=1e-5)

            # ---- loopsens / augw / lft / coprime / margin ----
            for trial in range(4):
                cases += 1
                n = 2
                Ap = stable_a(rng, n)
                Bp = rng.normal(size=(n, 2))
                Cp = rng.normal(size=(2, n))
                Dp = 0.1 * rng.normal(size=(2, 2))
                Ac = stable_a(rng, n)
                Bc = rng.normal(size=(n, 2))
                Cc = rng.normal(size=(2, n))
                Dc = 0.1 * rng.normal(size=(2, 2))
                src = (f"P=ss({lit(Ap)},{lit(Bp)},{lit(Cp)},"
                       f"{lit(Dp)});"
                       f"C=ss({lit(Ac)},{lit(Bc)},{lit(Cc)},"
                       f"{lit(Dc)}); L=loopsens(P,C); s=1;")
                e = env(src)
                loops = e["L"].data[0][0]
                P = (Ap, Bp, Cp, Dp)
                C = (Ac, Bc, Cc, Dc)
                for w in rng.uniform(0.05, 20, 3):
                    p = freq(P, w)
                    c = freq(C, w)
                    Si = np.linalg.inv(np.eye(2) + c @ p)
                    So = np.linalg.inv(np.eye(2) + p @ c)
                    want = {"Si": Si, "Ti": np.eye(2) - Si,
                            "Li": c @ p, "So": So,
                            "To": np.eye(2) - So,
                            "Lo": p @ c, "PSi": p @ Si,
                            "CSo": c @ So}
                    for key, val in want.items():
                        got = freq(sys_tuple(loops[key]), w)
                        close_c(got, val,
                                f"loopsens {key} {seed}",
                                tol=1e-8)
                # augw with SISO weights on MIMO plant
                e = env(f"P=ss({lit(Ap)},{lit(Bp)},{lit(Cp)},"
                        f"{lit(Dp)});"
                        "W1=tf(2,[1 3]); W2=tf(1,[1 5]);"
                        "Pa=augw(P,W1,W2,[]); s=1;")
                Pa = sys_tuple(e["Pa"])
                for w in rng.uniform(0.05, 20, 2):
                    p = freq(P, w)
                    w1 = 2 / (1j * w + 3)
                    w2 = 1 / (1j * w + 5)
                    # inputs [w(2); u(2)], outputs [z1;z2;e]
                    want = np.block([
                        [w1 * np.eye(2), -w1 * p],
                        [np.zeros((2, 2)), w2 * np.eye(2)],
                        [np.eye(2), -p]])
                    close_c(freq(Pa, w), want,
                            f"augw {seed}", tol=1e-8)
                # lncf / rncf normalization + reconstruction
                for fn, left in (("lncf", True),
                                 ("rncf", False)):
                    e = env(f"P=ss({lit(Ap)},{lit(Bp)},"
                            f"{lit(Cp)},{lit(Dp)});"
                            f"[f,M,N]={fn}(P); s=1;")
                    M = sys_tuple(e["M"])
                    N = sys_tuple(e["N"])
                    fact = sys_tuple(e["f"])
                    for w in rng.uniform(0.05, 20, 2):
                        m = freq(M, w)
                        nn = freq(N, w)
                        p = freq(P, w)
                        if left:
                            close_c(np.linalg.solve(m, nn), p,
                                    f"lncf recon {seed}",
                                    tol=1e-8)
                            gram = m @ m.conj().T \
                                + nn @ nn.conj().T
                        else:
                            close_c(nn @ np.linalg.inv(m), p,
                                    f"rncf recon {seed}",
                                    tol=1e-8)
                            gram = m.conj().T @ m \
                                + nn.conj().T @ nn
                        close_c(gram, np.eye(2),
                                f"{fn} normalized {seed}",
                                tol=1e-8)
                        fv = freq(fact, w)
                        gram_f = fv @ fv.conj().T if left \
                            else fv.conj().T @ fv
                        close_c(gram_f, np.eye(2),
                                f"{fn} fact {seed}", tol=1e-8)
                # ncfmargin vs dense sweep (SISO slice)
                e = env(f"P=ss({lit(Ap)},{lit(Bp[:, :1])},"
                        f"{lit(Cp[:1])},{lit(Dp[:1, :1])});"
                        "C=tf(0.7,[1 2]);"
                        "[marg,fr]=ncfmargin(P,C); s=[marg fr];")
                got_marg = float(get(e).ravel()[0])
                Ps = (Ap, Bp[:, :1], Cp[:1], Dp[:1, :1])
                # closed-loop stability (negative feedback)
                Ac_, Bc_, Cc_ = -2.0, 1.0, 0.7
                Acl = np.block([
                    [Ap, -Bp[:, :1] * Cc_],
                    [Bc_ * Cp[:1],
                     np.array([[Ac_ - Bc_ * Dp[0, 0]
                                * Cc_]])]])
                stable = np.all(
                    np.linalg.eigvals(Acl).real < 0)

                def t_peak(lw):
                    w = math.exp(lw)
                    p = freq(Ps, w)[0, 0]
                    c = 0.7 / (1j * w + 2)
                    T = np.array([[p], [1.0]]) \
                        @ np.array([[c, 1.0]]) / (1 + c * p)
                    return np.linalg.svd(
                        T, compute_uv=False)[0]

                grid = np.linspace(-12, 12, 8001)
                vals = np.array([t_peak(x) for x in grid])
                i = int(np.argmax(vals))
                peak = vals[i]
                res = minimize_scalar(
                    lambda x: -t_peak(x),
                    bounds=(grid[max(i - 1, 0)],
                            grid[min(i + 1, len(grid) - 1)]),
                    method="bounded")
                peak = max(peak, -res.fun, t_peak(-30),
                           t_peak(30))
                want_marg = 1 / peak if stable else 0.0
                close(np.array([got_marg]),
                      np.array([want_marg]),
                      f"ncfmargin {seed}", tol=3e-3)

            # ---- diskmargin ----
            for trial in range(4):
                cases += 1
                # L = k / (s (s+a)) style loop, stable closed
                k = float(rng.uniform(0.5, 5))
                a1 = float(rng.uniform(0.5, 3))
                sigma = float(rng.uniform(-0.8, 0.8))
                e = env(f"L=tf({k!r},[1 {a1!r} 0]);"
                        f"DM=diskmargin(L,{sigma!r});"
                        "s=[DM.DiskMargin DM.GainMargin "
                        "DM.PhaseMargin DM.Frequency];")
                got = get(e).ravel()

                def alpha_at(lw):
                    w = math.exp(lw)
                    val = k / (1j * w * (1j * w + a1))
                    return 2 * abs(val + 1) / abs(
                        (1 - sigma) * val - (1 + sigma))

                grid = np.linspace(-8, 8, 4001)
                vals = [alpha_at(x) for x in grid]
                i = int(np.argmin(vals))
                res = minimize_scalar(
                    alpha_at,
                    bounds=(grid[max(i - 1, 0)],
                            grid[min(i + 1, len(grid) - 1)]),
                    method="bounded")
                alpha = min(vals[i], res.fun)
                u = alpha * (1 - sigma) / 2
                v = alpha * (1 + sigma) / 2
                gmin = (1 - u) / (1 + v)
                gmax = (1 + u) / (1 - v)
                pm = disk_pm(gmin, gmax)
                close(got[:5],
                      np.array([alpha, gmin, gmax, -pm, pm]),
                      f"diskmargin {seed}", tol=1e-6)
                elements += 1
                if got[5] > 0:
                    alpha_got = alpha_at(math.log(got[5]))
                else:
                    alpha_got = 2 / abs(1 - sigma)
                check(abs(alpha_got - alpha) < 1e-6,
                      f"diskmargin freq {seed}")

            # ---- lft ----
            for trial in range(3):
                cases += 1
                A = stable_a(rng, 2)
                B = rng.normal(size=(2, 2))
                C = rng.normal(size=(2, 2))
                D = 0.2 * rng.normal(size=(2, 2))
                Ak = stable_a(rng, 1)
                Bk = rng.normal(size=(1, 1))
                Ck = rng.normal(size=(1, 1))
                Dk = 0.2 * rng.normal(size=(1, 1))
                e = env(f"P=ss({lit(A)},{lit(B)},{lit(C)},"
                        f"{lit(D)});"
                        f"K=ss({lit(Ak)},{lit(Bk)},{lit(Ck)},"
                        f"{lit(Dk)}); CL=lft(P,K,1,1); s=1;")
                CL = sys_tuple(e["CL"])
                for w in rng.uniform(0.05, 20, 2):
                    p = freq((A, B, C, D), w)
                    kk = freq((Ak, Bk, Ck, Dk), w)[0, 0]
                    want = p[0, 0] + p[0, 1] * kk \
                        / (1 - p[1, 1] * kk) * p[1, 0]
                    close_c(freq(CL, w),
                            np.array([[want]]),
                            f"lft {seed}", tol=1e-8)

            # ---- h2syn ----
            for trial in range(3):
                cases += 1
                A = stable_a(rng, 2) + 0.5 * np.eye(2)
                B1 = rng.normal(size=(2, 2))
                B2 = rng.normal(size=(2, 1))
                C1 = rng.normal(size=(2, 2))
                C2 = rng.normal(size=(1, 2))
                D12 = np.array([[0.0], [1.0]])
                D21 = np.array([[0.0, 1.0]])
                B = np.hstack([B1, B2])
                C = np.vstack([C1, C2])
                D = np.zeros((3, 3))
                D[:2, 2:] = D12
                D[2:, :2] = D21
                e = env(f"P=ss({lit(A)},{lit(B)},{lit(C)},"
                        f"{lit(D)});"
                        "[K,CL,g,info]=h2syn(P,1,1); s=g;")
                gamma = float(get(e).ravel()[0])
                CL = sys_tuple(e["CL"])
                # independent LQG Riccati reference
                X = care(A, B2, C1.T @ C1, D12.T @ D12,
                         s=C1.T @ D12)
                F = -np.linalg.solve(
                    D12.T @ D12, B2.T @ X + D12.T @ C1)
                Y = care(A.T, C2.T, B1 @ B1.T, D21 @ D21.T,
                         s=B1 @ D21.T)
                Hm = -(Y @ C2.T + B1 @ D21.T) \
                    / float((D21 @ D21.T)[0, 0])
                Ak = A + B2 @ F + Hm @ C2
                # closed-loop H2 norm of reference controller
                Acl = np.block([[A, B2 @ F],
                                [-Hm @ C2, Ak]])
                Bcl = np.vstack([B1, -Hm @ D21])
                Ccl = np.block([[C1, D12 @ F]])
                Q = lyap(Acl, -Bcl @ Bcl.T)
                gamma_ref = math.sqrt(
                    np.trace(Ccl @ Q @ Ccl.T))
                close(np.array([gamma]),
                      np.array([gamma_ref]),
                      f"h2syn gamma {seed}", tol=1e-7)
                # extracted CL: stable, same H2 norm
                Q2 = lyap(CL[0], -CL[1] @ CL[1].T)
                gamma_cl = math.sqrt(np.trace(
                    CL[2] @ Q2 @ CL[2].T))
                close(np.array([gamma_cl]),
                      np.array([gamma_ref]),
                      f"h2syn CL norm {seed}", tol=1e-7)
                elements += 1
                check(np.all(np.linalg.eigvals(CL[0]).real < 0),
                      f"h2syn stable {seed}")
                info = e["info"].data[0][0]
                close(np.asarray(info["X"], float), X,
                      f"h2syn info.X {seed}", tol=1e-7)
                close(np.asarray(info["Y"], float), Y,
                      f"h2syn info.Y {seed}", tol=1e-7)

            # ---- ltrsyn recovery ----
            for trial in range(2):
                cases += 1
                # minimum-phase plant (s+z)/((s+a)(s+b)):
                # loop recovery is exact only then
                a_, b_, z_ = np.exp(rng.uniform(-0.5, 1.0, 3))
                if abs(a_ - b_) < 0.2:
                    b_ = a_ + 0.5
                A = np.diag([-a_, -b_])
                B = np.ones((2, 1))
                C = np.array([[(z_ - a_) / (b_ - a_),
                               (b_ - z_) / (b_ - a_)]])
                X = care(A, B, np.eye(2), np.eye(1))
                F = B.T @ X
                errs = []
                for rho in (1.0, 100000.0):
                    e = env(f"G=ss({lit(A)},{lit(B)},{lit(C)},"
                            f"0); [K,SVL,W1]=ltrsyn(G,{lit(F)},"
                            f"eye(2),1,{rho!r}); s=1;")
                    K = sys_tuple(e["K"])
                    err_max = 0.0
                    for w in np.logspace(-1, 1.5, 25):
                        loop = freq(K, w) @ freq(
                            (A, B, C, np.zeros((1, 1))), w)
                        target = F @ np.linalg.solve(
                            1j * w * np.eye(2) - A, B)
                        err_max = max(err_max,
                                      abs(loop[0, 0]
                                          - target[0, 0]))
                    errs.append(err_max)
                elements += 2
                check(errs[1] < errs[0],
                      f"ltrsyn recovery {seed}: {errs}")
                check(errs[1] < 0.25 * errs[0],
                      f"ltrsyn recovery size {seed}: {errs}")

            # ---- fitmagfrd / ncfmr / mktito / options ----
            for trial in range(3):
                cases += 1
                poles = -np.exp(rng.uniform(-1, 1.5, 2))
                zero = -float(np.exp(rng.uniform(-1, 1.5)))
                gain = float(np.exp(rng.uniform(-1, 1)))
                num = gain * np.poly([zero])
                den = np.poly(poles)
                e = env(f"G=tf({lit(num)},{lit(den)});"
                        "F=frd(G,logspace(-2,2,60));"
                        "sys=fitmagfrd(F,2); s=1;")
                sys_fit = sys_tuple(e["sys"])
                ws = np.logspace(-2, 2, 60)
                want_mag = np.abs(np.polyval(num, 1j * ws)
                                  / np.polyval(den, 1j * ws))
                got_mag = np.array([abs(freq(sys_fit, w)[0, 0])
                                    for w in ws])
                elements += len(ws)
                rel = np.max(np.abs(np.log(got_mag / want_mag)))
                check(rel < 0.02,
                      f"fitmagfrd mag {seed}: {rel}")
                check(np.all(np.linalg.eigvals(
                    sys_fit[0]).real < 0),
                      f"fitmagfrd stable {seed}")
                # flag below data
                e = env(f"G=tf({lit(num)},{lit(den)});"
                        "F=frd(G,logspace(-2,2,60));"
                        "sys=fitmagfrd(F,2,[],[],-1); s=1;")
                sys_b = sys_tuple(e["sys"])
                got_b = np.array([abs(freq(sys_b, w)[0, 0])
                                  for w in ws])
                elements += len(ws)
                check(np.all(got_b <= want_mag * (1 + 1e-9)),
                      f"fitmagfrd below {seed}")
                # ncfmr
                A3 = np.diag(-np.array([0.5, 2.0, 8.0])
                             * float(np.exp(
                                 rng.uniform(-0.3, 0.3))))
                B3 = np.ones((3, 1))
                C3 = np.ones((1, 3))
                e = env(f"G=ss({lit(A3)},{lit(B3)},{lit(C3)},"
                        "0); [Gr,info]=ncfmr(G,1); s=1;")
                Gr = sys_tuple(e["Gr"])
                elements += 3
                check(Gr[0].shape[0] == 1,
                      f"ncfmr order {seed}")
                check(np.all(np.linalg.eigvals(Gr[0]).real < 0),
                      f"ncfmr stable {seed}")
                dc_want = float((-C3 @ np.linalg.inv(A3)
                                 @ B3)[0, 0])
                dc_got = float(freq(Gr, 0.0)[0, 0].real)
                check(abs(dc_got - dc_want)
                      < 0.5 * max(1.0, abs(dc_want)),
                      f"ncfmr dc {seed}: {dc_got} {dc_want}")
                # mktito + h2syn via groups
                e = env("P=mktito(ss(-1,[1 0 1],[1;0;1],"
                        "[0 0 0;0 0 1;0 1 0]),1,1);"
                        "s=[P.InputGroup.U1 P.InputGroup.U2 "
                        "P.OutputGroup.Y2];")
                close(get(e), np.array([[1, 2, 3, 3]]),
                      f"mktito {seed}", tol=0)
                e = env("o=hinfsynOptions('Method','lmi',"
                        "'RelTol',0.01); s=o.RelTol;")
                close(get(e), np.array([[0.01]]),
                      f"hinfsynOptions {seed}", tol=0)
                e = env("o=h2synOptions('Regularize','off');"
                        "s=1;")
                check(e["o"].data[0][0]["Regularize"] == "off",
                      f"h2synOptions {seed}")
                elements += 1

        print(f"fuzz602: {cases} cases, {elements} elements, "
              f"{len(mismatches)} mismatches")
        for m in mismatches:
            print("MISMATCH", m)
        self.assertEqual(mismatches, [])

    def test_invalid_inputs(self):
        bad = [
            "s=makeweight(1,[1,20],10);",
            "s=makeweight(100,[1,3.16],0.1,-2);",
            "s=makeweight(100,[100,3.16],0.1,0.1);",
            "L=loopsens(tf(1,[1 1]),ss(-1,[1 1],[1;1],"
            "[0 0;0 0])); s=1;",
            "s=diskmargin(tf(1,[1 1]),'x');",
            "s=getDGM(2,40,'bogus');",
            "s=getDGM(0.5,40,'tight');",
            "s=getDPM([2 0.5]);",
            "s=dm2gm(-0.5);",
            "s=gm2dm([0.5 0.8]);",
            "P=augw(tf(1,[1 1]),ss(-1,[1 1],[1;1],"
            "[0 0;0 0])); s=1;",
            # D11 nonzero is regularized since step 605;
            # with Regularize off it is an explicit error.
            "[K,CL,g]=h2syn(ss(-1,[1 1],[1;1],[1 0;0 1]),"
            "1,1,h2synOptions('Regularize','off')); s=g;",
            "s=ncfmargin(tf(1,[1 1]),0.5,2);",
            "CL=lft(tf(1,[1 1]),1,5,1); s=1;",
            "[f,M,N]=rncf(frd(tf(1,[1 1]),[1 10])); s=1;",
            "[K,SVL,W1]=ltrsyn(ss(-1,1,1,1),0.5,1,1,10); s=1;",
            "P=mktito(tf(1,[1 1]),2,1); s=1;",
            "sys=fitmagfrd(tf(1,[1 1]),1); s=1;",
            "[Gr,info]=ncfmr(tf(1,[1 1]),-1); s=1;",
            "o=hinfsynOptions('Bogus',1); s=1;",
            "o=h2synOptions('Method','ric'); s=1;",
        ]
        for src in bad:
            with self.assertRaises(Exception, msg=src) as cm:
                env(src)
            self.assertNotIn("undefined", str(cm.exception),
                             src)

    def test_help_examples(self):
        for n in NAMES:
            example = mr.BUILTIN_HELP[n].split("مثال:")[-1] \
                .strip()
            e = env(example)
            self.assertIn("s", e, n)

    # ---------- deviation pins ----------
    def test_d1_mixsyn(self):
        # MATLAB mixsyn mixed-sensitivity synthesis exists.
        self.assertIn("mixsyn", mr.BUILTINS)

    def test_d2_ncfsyn_loopsyn(self):
        # MATLAB ncfsyn / loopsyn loop shaping exists.
        self.assertIn("ncfsyn", mr.BUILTINS)
        self.assertIn("loopsyn", mr.BUILTINS)

    def test_d3_diskmargin_mimo(self):
        # MATLAB diskmargin computes MIMO multiloop margins.
        e = env("P=ss(-eye(2),eye(2),eye(2),zeros(2));"
                "[DM,MM]=diskmargin(P); s=MM.DiskMargin;")
        self.assertTrue(np.isfinite(float(get(e).ravel()[0])))

    def test_d4_uncertain_algebra(self):
        # MATLAB uncertain models and robstab/wcgain exist.
        self.assertIn("ultidyn", mr.BUILTINS)
        self.assertIn("robstab", mr.BUILTINS)
        self.assertIn("wcgain", mr.BUILTINS)

    def test_d5_h2syn_regularization(self):
        # MATLAB h2syn regularizes plants with D11 nonzero,
        # e.g. augw with a static sensitivity weight.
        e = env("P=augw(tf(1,[1 1]),1,1,[]);"
                "[K,CL,g]=h2syn(P,1,1); s=g;")
        self.assertTrue(np.isfinite(float(get(e).ravel()[0])))

    def test_d6_gapmetric(self):
        # MATLAB gapmetric / nu-gap exists.
        self.assertIn("gapmetric", mr.BUILTINS)

    def test_d7_systune(self):
        # MATLAB systune / looptune fixed-structure tuning.
        self.assertIn("systune", mr.BUILTINS)
        self.assertIn("looptune", mr.BUILTINS)


if __name__ == "__main__":
    unittest.main()
