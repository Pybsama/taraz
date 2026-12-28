#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 498 differential fuzzer: Phased Array System Toolbox
core (steervec, cbfweights, mvdrweights, lcmvweights,
sensorcov, musicdoa, espritdoa, rootmusicdoa, aictest,
mdltest) plus phasedelay, which MathWorks documents as the
digital-filter phase delay (Signal Processing), not an array
function.  All 11 built names were absent at lane start
(3,818 builtins).

Three seeds (498498, 2718, 42).  The reference is independent
analytic NumPy written from the documented formulas, never
calling the implementation: steering vectors as explicit
per-element exp(+2j*pi*pos.u) loops (sign fixed by the
documented steervec example), CBF = steering/N, sensorcov =
A*scov*A^H + ncov, MVDR via a linear solve (implementation
inverts), LCMV via the KKT system, MUSIC spectrum via an SVD
noise subspace and explicit peak picking, ESPRIT/root-MUSIC
against exact-covariance true angles and an independently
coded TLS/polynomial reference, AIC/MDL Wax-Kailath costs
from SVD eigenvalues, phase delay as -unwrap(angle H)/w with
H summed tap by tap.  Invalid inputs pass only on EvalError
without an undefined marker.
"""
import numpy as np

import mr

SEEDS = (498498, 2718, 42)
stats = {}


def rec(section, n_cases, n_elem, bad):
    c, e, b = stats.get(section, (0, 0, 0))
    stats[section] = (c + n_cases, e + n_elem, b + bad)


def lit(a):
    a = np.asarray(a, dtype=float)
    if a.ndim == 0:
        a = a.reshape(1, 1)
    if a.ndim == 1:
        a = a.reshape(1, -1)
    return "[" + ";".join(" ".join("%.17g" % x for x in row)
                          for row in a) + "]"


def clit(a):
    a = np.asarray(a, dtype=complex)
    if a.ndim == 1:
        a = a.reshape(1, -1)
    return f"({lit(a.real)})+1i*({lit(a.imag)})"


def run(src):
    return mr.run_source(src).env


def cmp(section, got, want, n_cases=1, tol=1e-9):
    got = np.asarray(got, dtype=complex)
    want = np.asarray(want, dtype=complex)
    if got.shape != want.shape:
        rec(section, n_cases, want.size, want.size)
        return
    bad = int(np.sum(np.abs(got - want) >
                     tol * np.maximum(1.0, np.abs(want))))
    rec(section, n_cases, want.size, bad)


def invalid(section, src):
    try:
        run(src)
        rec(section, 1, 1, 1)
    except mr.EvalError as e:
        rec(section, 1, 1, 1 if "تعریف‌نشده" in str(e) else 0)


# ---------- independent reference ----------
def ref_pos3(pos):
    pos = np.atleast_2d(np.asarray(pos, dtype=float))
    out = np.zeros((3, pos.shape[1]))
    if pos.shape[0] == 1:
        out[1] = pos[0]
    elif pos.shape[0] == 2:
        out[1], out[2] = pos[0], pos[1]
    else:
        out[:] = pos
    return out


def ref_steer(pos, ang):
    """Explicit loop: sv[i,m] = exp(2j*pi * p_i . u_m)."""
    P = ref_pos3(pos)
    ang = np.atleast_2d(np.asarray(ang, dtype=float))
    az = ang[0]
    el = ang[1] if ang.shape[0] == 2 else np.zeros(len(az))
    sv = np.empty((P.shape[1], len(az)), dtype=complex)
    for m in range(len(az)):
        a, e = np.deg2rad(az[m]), np.deg2rad(el[m])
        u = np.array([np.cos(a) * np.cos(e),
                      np.sin(a) * np.cos(e), np.sin(e)])
        for i in range(P.shape[1]):
            sv[i, m] = np.exp(2j * np.pi * float(P[:, i] @ u))
    return sv


def ref_quant(w, bits):
    if bits == 0:
        return w
    step = 2 * np.pi / 2 ** bits
    ph = np.floor(np.angle(w) / step + 0.5) * step
    return np.abs(w) * np.exp(1j * ph)


def ref_cov_form(c, n):
    c = np.asarray(c, dtype=complex)
    if c.size == 1:
        return float(c.ravel()[0].real) * np.eye(n)
    if c.shape == (1, n):
        return np.diag(np.real(c).ravel().astype(complex))
    return c


def ref_sensorcov(pos, ang, ncov=0.0, scov=1.0):
    A = ref_steer(pos, ang)
    n, m = A.shape
    return A @ ref_cov_form(scov, m) @ A.conj().T \
        + ref_cov_form(ncov, n)


def ref_ula_R(n, d, angles, ncov):
    return ref_sensorcov(d * np.arange(n).reshape(1, -1),
                         np.atleast_1d(angles).reshape(1, -1),
                         ncov)


def ref_music(R, nsig, scan, d):
    n = R.shape[0]
    # noise subspace from SVD (implementation uses eigh)
    U, _, _ = np.linalg.svd((R + R.conj().T) / 2)
    En = U[:, nsig:]
    spec = np.empty(len(scan))
    for i, th in enumerate(scan):
        a = ref_steer(d * np.arange(n).reshape(1, -1),
                       np.array([[th]])).ravel()
        spec[i] = 1.0 / np.sum(np.abs(En.conj().T @ a) ** 2)
    peaks = []
    for i in range(len(scan)):
        left = spec[i - 1] if i > 0 else -np.inf
        right = spec[i + 1] if i < len(scan) - 1 else -np.inf
        if spec[i] >= left and spec[i] >= right:
            peaks.append(i)
    peaks.sort(key=lambda i: -spec[i])
    chosen = peaks[:nsig]
    if len(chosen) < nsig:
        rest = sorted((i for i in range(len(scan))
                       if i not in chosen),
                      key=lambda i: -spec[i])
        chosen += rest[:nsig - len(chosen)]
    return np.sort(scan[chosen]), spec


def ref_esprit(R, nsig, d):
    n = R.shape[0]
    U, _, _ = np.linalg.svd((R + R.conj().T) / 2)
    Us = U[:, :nsig]
    C = np.hstack([Us[:-1], Us[1:]])
    # TLS via eigendecomposition of C^H C (implementation
    # uses the SVD of C directly)
    w, V = np.linalg.eigh(C.conj().T @ C)
    V = V[:, np.argsort(w)]          # ascending
    V12 = V[:nsig, :nsig]
    V22 = V[nsig:, :nsig]
    Phi = -V12 @ np.linalg.inv(V22)
    ev = np.linalg.eigvals(Phi)
    ang = np.rad2deg(np.arcsin(np.clip(
        np.angle(ev) / (2 * np.pi * d), -1, 1)))
    return np.sort(ang)


def ref_rootmusic(R, nsig, d):
    n = R.shape[0]
    U, _, _ = np.linalg.svd((R + R.conj().T) / 2)
    En = U[:, nsig:]
    C = En @ En.conj().T
    coeff = np.zeros(2 * n - 1, dtype=complex)
    for i in range(n):
        for j in range(n):
            coeff[j - i + n - 1] += C[i, j]
    roots = np.roots(coeff[::-1])
    inside = sorted((r for r in roots if abs(r) <= 1),
                    key=lambda r: -abs(r))[:nsig]
    ang = np.rad2deg(np.arcsin(np.clip(
        np.angle(inside) / (2 * np.pi * d), -1, 1)))
    return np.sort(ang)


def ref_subspace(X, mdl, fb):
    K, n = X.shape
    if fb:
        S = X.conj().T @ X / K
        J = np.eye(n)[::-1]
        S = S + J @ np.conj(S) @ J
        ev = np.sort(np.linalg.eigvalsh(
            (S + S.conj().T) / 2))[::-1]
    else:
        s = np.linalg.svd(X, compute_uv=False)
        ev = np.sort(s ** 2 / K)[::-1]
        ev = np.pad(ev, (0, n - len(ev)))
    floor = np.finfo(float).eps * max(ev[0], 1.0)
    ev = np.maximum(np.real(ev), floor)
    costs = []
    for d in range(n):
        tail = ev[d:]
        log_ratio = np.log(np.mean(tail)) \
            - np.mean(np.log(tail))
        if mdl:
            costs.append(K * (n - d) * log_ratio
                         + 0.5 * d * (2 * n - d) * np.log(K))
        else:
            costs.append(2 * K * (n - d) * log_ratio
                         + 2 * d * (2 * n - d))
    return int(np.argmin(costs))


def ref_phasedelay(b, den, w):
    H = np.empty(len(w), dtype=complex)
    for i, wi in enumerate(w):
        num = sum(b[k] * np.exp(-1j * wi * k)
                  for k in range(len(b)))
        dnm = sum(den[k] * np.exp(-1j * wi * k)
                  for k in range(len(den)))
        H[i] = num / dnm
    phi = -np.unwrap(np.angle(H)) / w
    for i, wi in enumerate(w):
        if wi == 0:
            phi[i] = np.real(
                sum(k * b[k] for k in range(len(b)))
                / sum(b)
                - sum(k * den[k] for k in range(len(den)))
                / sum(den))
    return phi


# ---------- sections ----------
def rand_pos(rng):
    rows = rng.integers(1, 4)
    n = rng.integers(2, 9)
    return rng.uniform(-1.5, 1.5, (rows, n))


def rand_ang(rng):
    m = rng.integers(1, 6)
    if rng.random() < 0.5:
        return rng.uniform(-170, 170, (1, m))
    return np.vstack([rng.uniform(-170, 170, m),
                      rng.uniform(-80, 80, m)])


def sec_steer_cbf(rng):
    for _ in range(60):
        pos, ang = rand_pos(rng), rand_ang(rng)
        bits = int(rng.choice([0, 1, 2, 3, 5, 8]))
        e = run(f"sv=steervec({lit(pos)},{lit(ang)},{bits});"
                f"wt=cbfweights({lit(pos)},{lit(ang)},{bits});")
        want = ref_quant(ref_steer(pos, ang), bits)
        cmp("steervec", e["sv"], want)
        cmp("cbfweights", e["wt"], want / pos.shape[1])
    # no-quantization forms
    for _ in range(20):
        pos, ang = rand_pos(rng), rand_ang(rng)
        e = run(f"sv=steervec({lit(pos)},{lit(ang)});")
        cmp("steervec", e["sv"], ref_steer(pos, ang))


def sec_sensorcov(rng):
    for _ in range(50):
        pos, ang = rand_pos(rng), rand_ang(rng)
        n, m = pos.shape[1], ang.shape[1]
        form = rng.integers(0, 4)
        if form == 0:
            src = f"xc=sensorcov({lit(pos)},{lit(ang)});"
            want = ref_sensorcov(pos, ang)
        elif form == 1:
            ncov = float(rng.uniform(0, 2))
            src = (f"xc=sensorcov({lit(pos)},{lit(ang)},"
                   f"{ncov:.17g});")
            want = ref_sensorcov(pos, ang, ncov)
        elif form == 2:
            ncov = rng.uniform(0, 2, (1, n))
            scov = rng.uniform(0, 3, (1, m))
            src = (f"xc=sensorcov({lit(pos)},{lit(ang)},"
                   f"{lit(ncov)},{lit(scov)});")
            want = ref_sensorcov(pos, ang, ncov, scov)
        else:
            B = rng.standard_normal((n, n)) \
                + 1j * rng.standard_normal((n, n))
            ncov = B @ B.conj().T / n
            C = rng.standard_normal((m, m)) \
                + 1j * rng.standard_normal((m, m))
            scov = C @ C.conj().T / m
            src = (f"xc=sensorcov({lit(pos)},{lit(ang)},"
                   f"{clit(ncov)},{clit(scov)});")
            want = ref_sensorcov(pos, ang, ncov, scov)
        cmp("sensorcov", run(src)["xc"], want)


def rand_cov(rng, n):
    B = rng.standard_normal((n, n)) \
        + 1j * rng.standard_normal((n, n))
    return B @ B.conj().T / n + 0.3 * np.eye(n)


def sec_mvdr_lcmv(rng):
    for _ in range(50):
        pos, ang = rand_pos(rng), rand_ang(rng)
        n = pos.shape[1]
        cov = rand_cov(rng, n)
        bits = int(rng.choice([0, 3, 6]))
        e = run(f"w=mvdrweights({lit(pos)},{lit(ang)},"
                f"{clit(cov)},{bits});")
        V = ref_steer(pos, ang)
        X = np.linalg.solve(cov, V)
        want = ref_quant(X / np.sum(np.conj(V) * X, axis=0),
                         bits)
        cmp("mvdrweights", e["w"], want)
    for _ in range(50):
        n = int(rng.integers(3, 9))
        k = int(rng.integers(1, n + 1))
        C = rng.standard_normal((n, k)) \
            + 1j * rng.standard_normal((n, k))
        resp = rng.standard_normal((k, 1)) \
            + 1j * rng.standard_normal((k, 1))
        cov = rand_cov(rng, n)
        e = run(f"w=lcmvweights({clit(C)},{clit(resp)},"
                f"{clit(cov)});")
        # KKT reference: [cov -C; C^H 0] [w; mu] = [0; resp]
        KKT = np.block([[cov, -C],
                        [C.conj().T, np.zeros((k, k))]])
        sol = np.linalg.solve(
            KKT, np.vstack([np.zeros((n, 1)), resp]))
        cmp("lcmvweights", e["w"], sol[:n])


def separated_angles(rng, nsig):
    while True:
        ang = np.sort(rng.uniform(-70, 70, nsig))
        if nsig == 1 or np.min(np.diff(ang)) > 15:
            return ang


def sec_doa_exact(rng):
    for _ in range(40):
        n = int(rng.integers(6, 13))
        nsig = int(rng.integers(1, 4))
        d = float(rng.choice([0.4, 0.5, 0.5, 0.45]))
        ang = separated_angles(rng, nsig)
        ncov = float(10 ** rng.uniform(-1, 0.3))
        R = ref_ula_R(n, d, ang, ncov)
        opt = "" if d == 0.5 else f",'ElementSpacing',{d}"
        e = run(f"R={clit(R)};a1=espritdoa(R,{nsig}{opt});"
                f"a2=rootmusicdoa(R,{nsig}{opt});")
        cmp("espritdoa", e["a1"], ang.reshape(1, -1),
            tol=1e-7)
        cmp("rootmusicdoa", e["a2"], ang.reshape(1, -1),
            tol=1e-6)
    # MUSIC on-grid exact angles (default scan / spacing)
    for _ in range(25):
        n = int(rng.integers(8, 13))
        nsig = int(rng.integers(1, 4))
        ang = np.sort(rng.choice(
            np.arange(-75, 76, 5), size=nsig, replace=False)
            .astype(float))
        if nsig > 1 and np.min(np.diff(ang)) < 15:
            continue
        R = ref_ula_R(n, 0.5, ang, 0.3162)
        e = run(f"[doas,spec,sa]=musicdoa({clit(R)},{nsig});")
        cmp("musicdoa", e["doas"], ang.reshape(1, -1))
        cmp("musicdoa", e["sa"],
            np.arange(-90.0, 91.0).reshape(-1, 1))


def sec_music_sample(rng):
    for _ in range(25):
        n = int(rng.integers(6, 11))
        nsig = int(rng.integers(1, 4))
        d = float(rng.choice([0.4, 0.5]))
        ang = separated_angles(rng, nsig)
        K = 200
        A = ref_steer(d * np.arange(n).reshape(1, -1),
                      ang.reshape(1, -1))
        X = (rng.standard_normal((K, nsig))
             + 1j * rng.standard_normal((K, nsig))) @ A.T \
            + 0.5 * (rng.standard_normal((K, n))
                     + 1j * rng.standard_normal((K, n)))
        R = X.conj().T @ X / K
        scan = np.arange(-90.0, 90.1, 1.0)
        opt = (f",'ScanAngles',{lit(scan.reshape(1, -1))}"
               f",'ElementSpacing',{d}")
        e = run(f"[doas,spec,sa]=musicdoa({clit(R)},{nsig}"
                f"{opt});")
        want_doas, want_spec = ref_music(R, nsig, scan, d)
        cmp("musicdoa", e["doas"], want_doas.reshape(1, -1))
        # spectrum compared in log10 (peak heights are huge)
        cmp("musicdoa", np.log10(np.real(e["spec"])),
            np.log10(want_spec).reshape(-1, 1), tol=1e-7)
        # ESPRIT / root-MUSIC on the same sample covariance
        e2 = run(f"R={clit(R)};"
                 f"a1=espritdoa(R,{nsig},'ElementSpacing',{d});"
                 f"a2=rootmusicdoa(R,{nsig},"
                 f"'ElementSpacing',{d});")
        cmp("espritdoa", e2["a1"],
            ref_esprit(R, nsig, d).reshape(1, -1), tol=1e-7)
        cmp("rootmusicdoa", e2["a2"],
            ref_rootmusic(R, nsig, d).reshape(1, -1),
            tol=1e-6)


def sec_aic_mdl(rng):
    for _ in range(30):
        n = int(rng.integers(5, 9))
        nsig = int(rng.integers(0, 4))
        K = int(rng.choice([100, 200, 300]))
        ang = separated_angles(rng, max(nsig, 1))[:nsig]
        X = 0.4 * (rng.standard_normal((K, n))
                   + 1j * rng.standard_normal((K, n)))
        if nsig:
            A = ref_steer(0.5 * np.arange(n).reshape(1, -1),
                          ang.reshape(1, -1))
            X = X + (rng.standard_normal((K, nsig))
                     + 1j * rng.standard_normal((K, nsig))) \
                @ A.T
        e = run(f"X={clit(X)};a=aictest(X);m=mdltest(X);"
                f"af=aictest(X,'fb');mf=mdltest(X,'fb');")
        cmp("aictest", e["a"], [[ref_subspace(X, False,
                                              False)]])
        cmp("mdltest", e["m"], [[ref_subspace(X, True,
                                              False)]])
        cmp("aictest", e["af"], [[ref_subspace(X, False,
                                               True)]])
        cmp("mdltest", e["mf"], [[ref_subspace(X, True,
                                               True)]])


def sec_phasedelay(rng):
    for _ in range(50):
        nb = int(rng.integers(1, 7))
        na = int(rng.integers(1, 5))
        b = rng.uniform(0.1, 1.5, nb)
        den = np.concatenate([[1.0],
                              rng.uniform(-0.3, 0.3, na - 1)])
        form = rng.integers(0, 4)
        if form == 0:
            npts = int(rng.choice([8, 64, 512]))
            w = np.pi * np.arange(npts) / npts
            src = (f"[phi,fr]=phasedelay({lit(b)},{lit(den)},"
                   f"{npts});")
            want_fr = w
        elif form == 1:
            npts = int(rng.choice([16, 128]))
            w = 2 * np.pi * np.arange(npts) / npts
            src = (f"[phi,fr]=phasedelay({lit(b)},{lit(den)},"
                   f"{npts},'whole');")
            want_fr = w
        elif form == 2:
            w = np.sort(rng.uniform(0.01, 3.0, 20))
            src = (f"[phi,fr]=phasedelay({lit(b)},{lit(den)},"
                   f"{lit(w.reshape(1, -1))});")
            want_fr = w
        else:
            fs = float(rng.choice([1000.0, 48000.0]))
            npts = 64
            w = np.pi * np.arange(npts) / npts
            src = (f"[phi,fr]=phasedelay({lit(b)},{lit(den)},"
                   f"{npts},{fs:.17g});")
            want_fr = w / (2 * np.pi) * fs
        e = run(src)
        cmp("phasedelay", e["phi"],
            ref_phasedelay(b, den, w).reshape(-1, 1),
            tol=1e-9)
        cmp("phasedelay", e["fr"],
            want_fr.reshape(-1, 1), tol=1e-12)
    # SOS form and pure delay
    for _ in range(15):
        rows = int(rng.integers(2, 5))
        sos = np.zeros((rows, 6))
        sos[:, 0] = rng.uniform(0.5, 1.5, rows)
        sos[:, 1] = rng.uniform(-0.5, 0.5, rows)
        sos[:, 2] = rng.uniform(0.1, 0.8, rows)
        sos[:, 3] = 1.0
        sos[:, 4] = rng.uniform(-0.4, 0.4, rows)
        sos[:, 5] = rng.uniform(-0.2, 0.2, rows)
        b = np.array([1.0])
        den = np.array([1.0])
        for row in sos:
            b = np.convolve(b, row[:3])
            den = np.convolve(den, row[3:])
        w = np.pi * np.arange(64) / 64
        e = run(f"[phi,fr]=phasedelay({lit(sos)},64);")
        cmp("phasedelay", e["phi"],
            ref_phasedelay(b, den, w).reshape(-1, 1),
            tol=1e-9)
    for k in range(6):
        b = np.zeros(k + 1)
        b[k] = 1.0
        w = np.pi * np.arange(32) / 32
        e = run(f"[phi,fr]=phasedelay({lit(b)},1,32);")
        cmp("phasedelay", e["phi"],
            np.full((32, 1), float(k)), tol=1e-12)


def sec_invalid():
    for src in (
            "sv=steervec([0 0.5],[200]);",
            "sv=steervec([0 0.5],[30;100]);",
            "sv=steervec(ones(4,3),30);",
            "sv=steervec([0 0.5],30,-1);",
            "sv=steervec([0 0.5],30,1.5);",
            "wt=cbfweights([0 0.5]);",
            "xc=sensorcov([0 0.5 1],[30],-1);",
            "xc=sensorcov([0 0.5 1],[30 60],[1 2]);",
            "xc=sensorcov([0 0.5 1],[30 60],0,[1 2 3]);",
            "w=mvdrweights([0 0.5],30,eye(3));",
            "w=mvdrweights([0 0.5],30,zeros(2));",
            "w=lcmvweights(ones(2,3),ones(3,1),eye(2));",
            "w=lcmvweights(ones(3,2),ones(3,1),eye(3));",
            "a=musicdoa(eye(4),4);",
            "a=musicdoa(eye(4),0);",
            "a=musicdoa(eye(4),2,'ScanAngles',[10 -10]);",
            "a=musicdoa(eye(4),2,'ElementSpacing',-0.5);",
            "a=musicdoa(eye(4),2,'Bogus',1);",
            "a=espritdoa(eye(4),2,'RowWeighting',5);",
            "a=espritdoa(eye(4),2,'RowWeighting',0);",
            "a=rootmusicdoa(ones(3,4),1);",
            "a=aictest(ones(10,1));",
            "a=aictest(ones(10,4),'xx');",
            "a=mdltest(ones(10,4),1,2);",
            "[p,w]=phasedelay([1 1],[0 1],8);",
            "[p,w]=phasedelay([1 1],1,0);",
            "[p,w]=phasedelay([1 1],1,8,'half');",
            "[p,w]=phasedelay([1 1],1,[0.5]);",
    ):
        invalid("invalid", src)


def main():
    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        sec_steer_cbf(rng)
        sec_sensorcov(rng)
        sec_mvdr_lcmv(rng)
        sec_doa_exact(rng)
        sec_music_sample(rng)
        sec_aic_mdl(rng)
        sec_phasedelay(rng)
    sec_invalid()
    total_c = total_e = total_b = 0
    for section in sorted(stats):
        c, e, b = stats[section]
        total_c += c
        total_e += e
        total_b += b
        print(f"{section:14s} cases={c:5d} elements={e:7d} "
              f"mismatches={b}")
    print(f"{'TOTAL':14s} cases={total_c:5d} "
          f"elements={total_e:7d} mismatches={total_b}")
    return 1 if total_b else 0


if __name__ == "__main__":
    raise SystemExit(main())
