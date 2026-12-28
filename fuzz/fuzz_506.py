#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 506 differential fuzzer: Wavelet Toolbox remainder
(Lane 2).  dwt/idwt/wavedec/waverec/cwt/icwt/modwt and kin
already existed; the 30 documented absent names built here
are swt/iswt/swt2/iswt2, waveinfo/scal2frq/centfrq,
wthcoef/wthcoef2, upwlev/upwlev2, wnoisest/wdcbm2/
wdenoise2, wavefun2, wrev/wshift/wkeep, wcoherence,
wsst/iwsst, cwtft/icwtft, modwpt/imodwpt/modwptdetails
and gauswavf/cmorwavf/morlet/mexhhat (3,885 builtins at
lane start; all 30 absent).

Three seeds (506506, 2718, 42).  Witness: analytic
identities only (no PyWavelets): perfect reconstruction
and per-level energy doubling of the stationary transform,
Parseval energy of MODWT packets, Fa=Fc/(a*delta) with
analytic centre frequencies (morl 5/2pi, mexh sqrt2/2pi,
gaus1 1/2pi), documented Birge-Massart keep counts,
MAD/0.6745 noise estimates, unit coherence of identical
signals, synchrosqueezed peak at the sine frequency and
iwsst correlation.  Invalid inputs pass only on EvalError
without an undefined marker.
"""
import math

import numpy as np

import mr

SEEDS = (506506, 2718, 42)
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


def run(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=float)


def check(section, ok, n_elem, n_cases=1):
    rec(section, n_cases, n_elem, 0 if ok else n_elem)


for seed in SEEDS:
    rng = np.random.default_rng(seed)

    # ---- swt / iswt: Haar analytic + PR + energy ----
    for trial in range(25):
        n = int(2 ** rng.integers(3, 8))
        lev = int(rng.integers(1, 4))
        if n % (2 ** lev):
            lev = 1
        x = rng.standard_normal(n)
        wname = ["haar", "db2", "db4", "sym4", "coif1"][trial % 5]
        e = run(f"x={lit(x)};[swa,swd]=swt(x,{lev},'{wname}');"
                f"xr=iswt(swa,swd,'{wname}');"
                f"swc=swt(x,{lev},'{wname}');"
                f"xr2=iswt(swc,'{wname}');")
        swa, swd = arr(e, "swa"), arr(e, "swd")
        ok = swa.shape == (lev, n) and swd.shape == (lev, n) \
            and np.allclose(arr(e, "xr").ravel(), x, atol=1e-10) \
            and np.allclose(arr(e, "xr2").ravel(), x, atol=1e-10)
        prev = x
        for j in range(lev):
            ok = ok and abs(np.sum(swa[j] ** 2)
                            + np.sum(swd[j] ** 2)
                            - 2 * np.sum(prev ** 2)) \
                < 1e-8 * max(1.0, np.sum(prev ** 2))
            prev = swa[j]
        if wname == "haar":
            a_ref = (np.roll(x, -1) + x) / math.sqrt(2)
            d_ref = (x - np.roll(x, -1)) / math.sqrt(2)
            ok = ok and np.allclose(swa[0], a_ref) \
                and np.allclose(swd[0], d_ref)
        check("swt", ok, swa.size + swd.size)
        check("iswt", ok, 2 * n)

    # ---- swt2 / iswt2 ----
    for trial in range(15):
        m = int(2 ** rng.integers(3, 6))
        lev = int(rng.integers(1, 3))
        X = rng.standard_normal((m, m))
        wname = ["haar", "db2", "sym4"][trial % 3]
        e = run(f"X={lit(X)};[A,H,V,D]=swt2(X,{lev},'{wname}');"
                f"Xr=iswt2(A,H,V,D,'{wname}');"
                f"SWC=swt2(X,{lev},'{wname}');")
        A, Hm = arr(e, "A"), arr(e, "H")
        ok = A.shape == (m, m, lev) \
            and np.allclose(arr(e, "Xr"), X, atol=1e-9) \
            and arr(e, "SWC").shape == ((3 * lev + 1) * m, m)
        e1 = sum(np.sum(arr(e, k)[:, :, 0] ** 2)
                 for k in ("A", "H", "V", "D"))
        ok = ok and abs(e1 - 4 * np.sum(X ** 2)) \
            < 1e-8 * max(1.0, np.sum(X ** 2))
        check("swt2", ok, 4 * m * m * lev)
        check("iswt2", ok, m * m)

    # ---- waveinfo / centfrq / scal2frq ----
    for fam, full in (("db", "Daubechies"), ("haar", "Haar"),
                      ("morl", "Morlet"), ("sym", "Symlets"),
                      ("coif", "Coiflets"), ("mexh", "Mexican")):
        e = run(f"s=waveinfo('{fam}');")
        check("waveinfo", full in e["s"], 1)
    analytic_fc = {"morl": 5 / (2 * math.pi),
                   "mexh": math.sqrt(2) / (2 * math.pi),
                   "gaus1": 1 / (2 * math.pi),
                   "gaus2": math.sqrt(2) / (2 * math.pi)}
    for wname, fc in analytic_fc.items():
        e = run(f"fc=centfrq('{wname}');")
        check("centfrq",
              abs(float(arr(e, "fc")[0, 0]) - fc) < 0.01, 1)
    for wname in ("haar", "db2", "db4", "sym4", "coif1"):
        e = run(f"fc=centfrq('{wname}');")
        v = float(arr(e, "fc")[0, 0])
        check("centfrq", 0.5 < v < 1.1, 1)
    for trial in range(10):
        scales = np.sort(rng.random(6) * 20 + 0.5)
        delta = float(rng.random() + 0.01)
        e = run(f"f=scal2frq({lit(scales)},'morl',{delta});"
                f"f1=scal2frq({lit(scales)},'morl');")
        f = arr(e, "f").ravel()
        ref = analytic_fc["morl"] / (scales * delta)
        ok = np.allclose(f, ref, rtol=0.01) \
            and np.allclose(arr(e, "f1").ravel(), f * delta,
                            rtol=1e-12)
        check("scal2frq", ok, 2 * len(scales))

    # ---- wthcoef / upwlev / wnoisest on wavedec structures --
    for trial in range(25):
        n = int(rng.integers(16, 129))
        lev = int(rng.integers(1, 4))
        x = rng.standard_normal(n)
        wname = ["haar", "db2", "sym4"][trial % 3]
        thr = float(rng.random() * 2)
        xr_src = "xr=nc;" if lev == 1 else \
            f"xr=waverec(nc,nl,'{wname}');"
        e = run(
            f"x={lit(x)};[C,L]=wavedec(x,{lev},'{wname}');"
            f"NC=wthcoef('t',C,L,1,{thr},'s');"
            f"NCa=wthcoef('a',C,L);"
            f"NCd=wthcoef('d',C,L,1);"
            f"[nc,nl,ca]=upwlev(C,L,'{wname}');{xr_src}"
            f"stdc=wnoisest(C,L,1:{lev});")
        C, L = arr(e, "C").ravel(), [int(v) for v in
                                    arr(e, "L").ravel()]
        # independent parse: D1 is the last segment
        d1 = C[-L[-2]:]
        ref = C.copy()
        ref[-L[-2]:] = np.sign(d1) * np.maximum(
            np.abs(d1) - thr, 0)
        ok = np.allclose(arr(e, "NC").ravel(), ref)
        refa = C.copy(); refa[:L[0]] = 0
        ok = ok and np.allclose(arr(e, "NCa").ravel(), refa)
        refd = C.copy(); refd[-L[-2]:] = 0
        ok = ok and np.allclose(arr(e, "NCd").ravel(), refd)
        check("wthcoef", ok, 3 * len(C))
        nl = [int(v) for v in arr(e, "nl").ravel()]
        ok = np.allclose(arr(e, "xr").ravel(), x, atol=1e-9) \
            and np.allclose(arr(e, "ca").ravel(), C[:L[0]]) \
            and len(nl) == (len(L) - 1 if lev > 1 else 1)
        check("upwlev", ok, arr(e, "nc").size + L[0])
        # MAD reference per level from the C/L parse
        offs, pos = [], 0
        for ln in L[:-1]:
            offs.append(pos); pos += ln
        ref_std = []
        for j in range(1, lev + 1):
            o = offs[lev - j + 1]
            d = C[o:o + L[lev - j + 1]]
            ref_std.append(np.median(np.abs(d)) / 0.6745)
        check("wnoisest",
              np.allclose(arr(e, "stdc").ravel(), ref_std),
              lev)

    # ---- wthcoef2 / upwlev2 / wdcbm2 ----
    for trial in range(15):
        m = int(rng.integers(8, 33))
        lev = int(rng.integers(1, 3))
        X = rng.standard_normal((m, m))
        thr = float(rng.random() * 2)
        alpha = float(rng.random() * 2 + 0.5)
        xr_src = "Xr=reshape(nc,size(X));" if lev == 1 \
            else "Xr=waverec2(nc,ns,'haar');"
        e = run(
            f"X={lit(X)};[C,S]=wavedec2(X,{lev},'haar');"
            f"NC=wthcoef2('t',C,S,1,{thr},'h');"
            f"NCv=wthcoef2('v',C,S,1);"
            f"[nc,ns,ca]=upwlev2(C,S,'haar');{xr_src}"
            f"[thr2,nkeep]=wdcbm2(C,S,{alpha});")
        C = arr(e, "C").ravel()
        S = [(int(r), int(c)) for r, c in arr(e, "S")]
        # finest details are the last 3 blocks
        cnt = S[-2][0] * S[-2][1]
        ref = C.copy()
        seg = C[-3 * cnt:]
        ref[-3 * cnt:] = np.where(np.abs(seg) > thr, seg, 0)
        ok = np.allclose(arr(e, "NC").ravel(), ref)
        refv = C.copy()
        refv[-2 * cnt:-cnt] = 0
        ok = ok and np.allclose(arr(e, "NCv").ravel(), refv)
        check("wthcoef2", ok, 2 * len(C))
        ok = np.allclose(arr(e, "Xr"), X, atol=1e-9) \
            and arr(e, "ca").shape == S[0]
        check("upwlev2", ok, arr(e, "nc").size
              + S[0][0] * S[0][1])
        # Birge-Massart reference
        M = S[0][0] * S[0][1]
        pos = S[0][0] * S[0][1]
        details = {}
        for j in range(lev, 0, -1):
            shp = S[lev - j + 1]
            c = shp[0] * shp[1]
            details[j] = C[pos:pos + 3 * c]
            pos += 3 * c
        ref_thr, ref_keep = [], []
        for j in range(1, lev + 1):
            ni = int(math.floor(M / (lev + 2 - j) ** alpha))
            ni = max(0, min(ni, len(details[j])))
            ref_keep.append(ni)
            if ni <= 0:
                ref_thr.append(np.max(np.abs(details[j])))
            elif ni >= len(details[j]):
                ref_thr.append(0.0)
            else:
                ref_thr.append(
                    np.sort(np.abs(details[j]))[-ni])
        ok = np.allclose(arr(e, "nkeep").ravel(), ref_keep) \
            and np.allclose(arr(e, "thr2").ravel(),
                            ref_thr * 3)
        check("wdcbm2", ok, 3 * lev + lev)

    # ---- wdenoise2 ----
    for trial in range(8):
        m = 32
        clean = np.outer(np.sin(np.linspace(0, 3, m)),
                         np.cos(np.linspace(0, 2, m)))
        noisy = clean + 0.3 * rng.standard_normal((m, m))
        const = np.full((16, 16), 2.5)
        e = run(f"IM={lit(noisy)};im=wdenoise2(IM,3);"
                f"imc=wdenoise2({lit(const)},2);")
        im = arr(e, "im")
        ok = im.shape == (m, m) \
            and np.mean((im - clean) ** 2) \
            < np.mean((noisy - clean) ** 2) \
            and np.allclose(arr(e, "imc"), const, atol=1e-9)
        check("wdenoise2", ok, m * m + 256)

    # ---- wavefun2 ----
    for wname in ("haar", "db2", "db4", "sym4"):
        e = run(f"[s,w1,w2,w3,xy]=wavefun2('{wname}',5,0);")
        s, w1, w2, w3 = (arr(e, k) for k in ("s", "w1", "w2",
                                             "w3"))
        xy = arr(e, "xy").ravel()
        dx = xy[1] - xy[0]
        ok = s.shape == w3.shape == (len(xy), len(xy)) \
            and abs(np.sum(s) * dx * dx - 1) < 0.02 \
            and abs(np.sum(w3) * dx * dx) < 0.02 \
            and np.allclose(w1, w2.T, atol=1e-12)
        check("wavefun2", ok, s.size + w3.size)

    # ---- wrev / wshift / wkeep ----
    for trial in range(20):
        n = int(rng.integers(2, 30))
        x = rng.standard_normal(n)
        s = int(rng.integers(-5, 6))
        keep = int(rng.integers(1, n + 1))
        X = rng.standard_normal((6, 7))
        e = run(f"x={lit(x)};y1=wrev(x);"
                f"y2=wshift('1d',x,{s});"
                f"y3=wkeep(x,{keep});y4=wkeep(x,{keep},'l');"
                f"X={lit(X)};Y=wkeep(X,[3 4]);"
                f"Y2=wshift('2d',X,[1 -2]);")
        start = (n - keep) // 2
        ok = np.allclose(arr(e, "y1").ravel(), x[::-1]) \
            and np.allclose(arr(e, "y2").ravel(), np.roll(x, s)) \
            and np.allclose(arr(e, "y3").ravel(),
                            x[start:start + keep]) \
            and np.allclose(arr(e, "y4").ravel(), x[:keep]) \
            and np.allclose(arr(e, "Y"), X[1:4, 1:5]) \
            and np.allclose(arr(e, "Y2"),
                            np.roll(X, (1, -2), axis=(0, 1)))
        check("wrev", ok, n)
        check("wshift", ok, n + 42)
        check("wkeep", ok, 2 * keep + 12)

    # ---- wsst / iwsst / wcoherence / cwtft / icwtft ----
    for trial in range(4):
        fs = 20.0
        t = np.arange(0, 20, 1 / fs)
        f0 = float(rng.integers(1, 6))
        sig = np.sin(2 * math.pi * f0 * t)
        other = rng.standard_normal(len(t))
        e = run(
            f"sig={lit(sig)};oth={lit(other)};"
            f"[sst,fq]=wsst(sig,{fs});xr=iwsst(sst,fq);"
            f"[wcoh,wcs,fq2,coi]=wcoherence(sig,sig,{fs});"
            f"[wcoh2]=wcoherence(sig,oth,{fs});"
            f"cs=cwtft({{sig,{1 / fs}}},'wavelet','morl');"
            f"xr2=icwtft(cs);cfs=cs.cfs;fr=cs.freq;")
        sst = np.asarray(e["sst"], dtype=complex)
        fq = arr(e, "fq").ravel()
        peak = fq[int(np.argmax(np.sum(np.abs(sst), axis=1)))]
        xr = arr(e, "xr").ravel()
        corr = np.corrcoef(sig, xr)[0, 1]
        ok = abs(math.log2(peak / f0)) < 0.15 \
            and corr > 0.99 \
            and 0.85 < np.std(xr) / np.std(sig) < 1.15 \
            and np.all(np.isfinite(sst))
        check("wsst", ok, sst.size)
        check("iwsst", ok, len(sig))
        wcoh, wcoh2 = arr(e, "wcoh"), arr(e, "wcoh2")
        ok = np.all(wcoh > 0.999) and np.all(wcoh <= 1.0) \
            and np.mean(wcoh2) < np.mean(wcoh) \
            and np.all((wcoh2 >= 0) & (wcoh2 <= 1))
        check("wcoherence", ok, wcoh.size + wcoh2.size)
        cfs = np.asarray(e["cfs"], dtype=complex)
        fr = arr(e, "fr").ravel()
        xr2 = arr(e, "xr2").ravel()
        corr2 = np.corrcoef(sig, xr2)[0, 1]
        ok = cfs.shape[1] == len(sig) \
            and np.all(np.diff(fr) < 0) and corr2 > 0.95
        check("cwtft", ok, cfs.size)
        check("icwtft", ok, len(sig))

    # ---- modwpt / imodwpt / modwptdetails ----
    for trial in range(20):
        n = int(rng.integers(16, 129))
        lev = int(rng.integers(1, 5))
        x = rng.standard_normal(n)
        wname = ["haar", "db2", "sym4", "coif1"][trial % 4]
        e = run(
            f"x={lit(x)};[w,levs,cf,en]=modwpt(x,'{wname}',"
            f"{lev});xr=imodwpt(w,'{wname}');"
            f"wd=modwptdetails(x,'{wname}',{lev});"
            f"[wf,levsf]=modwpt(x,'{wname}',{lev},"
            f"'FullTree',true);")
        W = arr(e, "w")
        ok = W.shape == (2 ** lev, n) \
            and np.allclose(arr(e, "xr").ravel(), x, atol=1e-9) \
            and abs(np.sum(arr(e, "en")) - np.sum(x ** 2)) \
            < 1e-8 * max(1.0, np.sum(x ** 2)) \
            and np.allclose(np.sort(arr(e, "cf").ravel()),
                            (np.arange(2 ** lev) + 0.5)
                            / 2 ** (lev + 1)) \
            and arr(e, "wf").shape[0] == 2 ** (lev + 1) - 2
        check("modwpt", ok, W.size)
        check("imodwpt", ok, n)
        wd = arr(e, "wd")
        ok = wd.shape == W.shape and np.allclose(
            np.sum(wd, axis=0), x, atol=1e-9)
        check("modwptdetails", ok, wd.size)

    # ---- analytic wavelet grids ----
    for p in range(1, 9):
        e = run(f"[psi,x]=gauswavf(-6,6,4001,{p});")
        psi, gx = arr(e, "psi").ravel(), arr(e, "x").ravel()
        norm = math.sqrt(np.trapz(psi ** 2, gx))
        check("gauswavf", abs(norm - 1) < 0.01, len(gx))
    for trial in range(6):
        T = float(rng.random() * 2 + 0.5)
        fc = float(rng.random() * 2 + 0.5)
        e = run(f"[psi,x]=cmorwavf(-8,8,501,{T},{fc});"
                f"[pm,xm]=morlet(-8,8,501);"
                f"[ph,xh]=mexhhat(-8,8,501);")
        gx = arr(e, "x").ravel()
        ref = (math.pi * T) ** -0.5 \
            * np.exp(2j * math.pi * fc * gx) \
            * np.exp(-gx ** 2 / T)
        check("cmorwavf",
              np.allclose(np.asarray(e["psi"]).ravel(), ref),
              len(gx))
        check("morlet",
              np.allclose(arr(e, "pm").ravel(),
                          np.exp(-gx ** 2 / 2)
                          * np.cos(5 * gx)), len(gx))
        check("mexhhat",
              np.allclose(arr(e, "ph").ravel(),
                          2 / (math.sqrt(3) * math.pi ** 0.25)
                          * (1 - gx ** 2)
                          * np.exp(-gx ** 2 / 2)), len(gx))

# ---- invalid inputs ----
INVALID = (
    "swc=swt([1 2 3],1,'haar');",
    "swc=swt([1 2 3 4],0,'haar');",
    "x=iswt([1 2 3 4],'haar');",
    "[A,H,V,D]=swt2(magic(6),2,'haar');",
    "s=waveinfo('nosuch');",
    "fc=centfrq('nosuch');",
    "f=scal2frq([-1 2],'morl');",
    "f=scal2frq([1 2],'morl',0);",
    "[C,L]=wavedec([1 2 3 4],1,'haar');NC=wthcoef('x',C,L);",
    "[C,L]=wavedec([1 2 3 4],1,'haar');"
    "NC=wthcoef('t',C,L,5,1,'s');",
    "[C,S]=wavedec2(magic(4),1,'haar');"
    "NC=wthcoef2('q',C,S,1,1,'s');",
    "[nc,nl]=upwlev([1 2],[2 2 4],'haar');",
    "stdc=wnoisest([1 2 3],[2 2 4],3);",
    "[C,S]=wavedec2(magic(4),1,'haar');[t,k]=wdcbm2(C,S,0);",
    "im=wdenoise2(magic(4),5);",
    "[s,w1]=wavefun2('bior3.5',4,0);",
    "y=wshift('9d',[1 2 3],1);",
    "y=wkeep([1 2 3],5);",
    "[sst,f]=wsst([1 2 3],20);",
    "[sst,f]=wsst(sin(0:0.1:10),20,'bump');",
    "[wcoh]=wcoherence([1 2 3 4],[1 2 3],20);",
    "cs=cwtft(sin(0:0.1:10),'wavelet','nosuch');",
    "x=icwtft([1 2 3]);",
    "[w]=modwpt([1],'haar',2);",
    "x=imodwpt([1 2 3;4 5 6;7 8 9],'haar');",
    "[psi,x]=gauswavf(-5,5,100,9);",
    "[psi,x]=cmorwavf(-8,8,100,-1,1);",
    "[psi,x]=morlet(8,-8,100);",
)
bad = 0
for src in INVALID:
    try:
        run(src)
        bad += 1
    except mr.EvalError as ex:
        if "تعریف" in str(ex) or "undefined" in str(ex).lower():
            bad += 1
rec("invalid", len(INVALID), len(INVALID), bad)

print("\n| بخش | کیس | عنصر | ناهمخوان پیش | ناهمخوان پس |")
print("|---|---:|---:|---:|---:|")
tc = te = tb = 0
for section in sorted(stats):
    c, el, b = stats[section]
    tc += c
    te += el
    tb += b
    print(f"| {section} | {c} | {el} | {el} | {b} |")
print(f"| **جمع** | **{tc}** | **{te}** | **{te}** | **{tb}** |")
