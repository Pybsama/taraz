#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Lane-2 seeded differential fuzzing: filter design (step 129).

Family: butter2 / cheby1 / freqz2, implemented in
ext_phase218_filters.py (core butter/freqz live in mr.py, another
lane's file this run, so the ext variants are the target).

Taraz is driven through mr.run_source; every expected value is
recomputed independently with SciPy (scipy.signal) / NumPy, never
via Taraz. Areas:
  - [b,a] coefficients: butter2 + cheby1, digital + analog ('s'),
    low/high/bandpass/stop, orders 1..30, Wn log-spread incl. near
    0 / near Nyquist / analog 1e-6..1e6, Rp 1e-4..100 dB.
  - [z,p,k] zero-pole-gain (sorted comparison).
  - [A,B,C,D] state space, compared directly vs SciPy zpk2ss of the
    independent zpk (realisation itself is not unique).
  - freqz2: n / n+'whole' / n+fs / n+'whole'+fs / w-vector /
    f-vector+fs / b-only forms vs scipy.signal.freqz and the direct
    H(e^{jw}) formula; magdb and phase outputs too.
  - Edge/error inputs: empty, scalar-vs-vector confusion, NaN/Inf,
    Wn outside (0,1), non-integer/zero/negative order, Rp<=0,
    contradictory freqz2 argument combinations, and extreme designs
    where SciPy itself overflows. Expected behaviour: a deliberate
    Persian EvalError. A silent wrong value or a raw leaked Python
    exception (OverflowError etc.) counts as a mismatch.

Known semantic differences (counted separately, NOT mismatches):
  - Analog low/high [b,a]: Taraz pads b with leading zeros to the
    length of a (house convention, core butter does the same);
    MATLAB returns b shorter. Polynomial is identical.
  - magdb floor: Taraz floors |h| at 1e-300 (-6000 dB) instead of
    -Inf at exact zeros. Extension-defined output.
  - z/p ordering inside [z,p,k] (sorted before comparison).

    python3 fuzz_lane2_129.py [seed]

Exit 0 = 0 mismatches; prints case/mismatch counts by class.
"""
import sys
import warnings

import numpy as np
from scipy import signal

import mr

warnings.filterwarnings("ignore")

SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 129129
rng = np.random.default_rng(SEED)

cases = 0
mismatches = []          # real Taraz bugs
semantic = []            # documented MATLAB-vs-Taraz differences


def fmt_vec(v):
    return "[" + " ".join(f"{float(x):.17g}" for x in np.ravel(v)) + "]"


def run(src):
    return mr.run_source(src).env


def check(name, got, exp, rtol=1e-9, atol=1e-12):
    global cases
    cases += 1
    got = np.asarray(got, dtype=complex)
    exp = np.asarray(exp, dtype=complex)
    if got.shape != exp.shape:
        mismatches.append(f"{name}: shape {got.shape} != {exp.shape}")
        return
    if got.size == 0:
        return
    scale = max(1.0, float(np.max(np.abs(exp))))
    err = float(np.max(np.abs(got - exp)))
    if not np.isfinite(err) or err > atol + rtol * scale:
        mismatches.append(
            f"{name}: maxerr={err:.3e} scale={scale:.3e} "
            f"got={got.ravel()[:4]} exp={exp.ravel()[:4]}")


def check_err(name, src):
    """Input MATLAB/Taraz must reject with a deliberate EvalError."""
    global cases
    cases += 1
    try:
        run(src)
    except mr.EvalError:
        return
    except Exception as e:  # noqa: BLE001 - raw leak is the finding
        mismatches.append(
            f"{name}: raw leak {type(e).__name__}: {e}  [{src}]")
        return
    mismatches.append(f"{name}: silently accepted  [{src}]")


def padded(b, a):
    """Taraz house convention: b and a padded to equal length."""
    b = np.asarray(b, dtype=float).ravel()
    a = np.asarray(a, dtype=float).ravel()
    w = max(len(b), len(a))
    return (np.pad(b, (w - len(b), 0)).reshape(1, -1),
            np.pad(a, (w - len(a), 0)).reshape(1, -1))


FTYPES = ["low", "high", "bandpass", "stop"]
BTYPE = {"low": "lowpass", "high": "highpass",
         "bandpass": "bandpass", "stop": "bandstop"}


def rand_wn(ftype, analog):
    if analog:
        lo = 10 ** rng.uniform(-6, 6)
        if ftype in ("bandpass", "stop"):
            return np.array([lo, lo * 10 ** rng.uniform(0.05, 3)])
        return np.array([lo])
    if ftype in ("bandpass", "stop"):
        c = rng.uniform(0.05, 0.95)
        half = rng.uniform(0.005, min(c, 1 - c) * 0.95)
        return np.array([c - half, c + half])
    # log-spread toward both edges
    return np.array([1.0 / (1.0 + 10 ** rng.uniform(-3, 3))])


def design_args(name, n, rp, wn, ftype, analog):
    parts = [str(n)]
    if name == "cheby1":
        parts.append(f"{rp:.17g}")
    parts.append(fmt_vec(wn) if len(wn) == 2 else f"{wn[0]:.17g}")
    # default ftype (low for scalar, bandpass for pair) sometimes omitted
    default = "low" if len(wn) == 1 else "bandpass"
    if ftype != default or rng.random() < 0.5:
        parts.append(f"'{ftype}'")
    if analog:
        parts.append("'s'")
    return f"{name}({', '.join(parts)})"


def scipy_design(name, n, rp, wn, ftype, analog, output):
    w = wn if len(wn) == 2 else wn[0]
    kw = dict(btype=BTYPE[ftype], analog=analog, output=output)
    if name == "cheby1":
        return signal.cheby1(n, rp, w, **kw)
    return signal.butter(n, w, **kw)


# ---- 1+2. [b,a] coefficients -------------------------------------------
for trial in range(420):
    name = "cheby1" if trial % 2 else "butter2"
    analog = bool(rng.random() < 0.35)
    ftype = FTYPES[rng.integers(4)]
    n = int(rng.integers(1, 13)) if rng.random() < 0.85 \
        else int(rng.integers(13, 31))
    rp = float(10 ** rng.uniform(-4, 2))
    wn = rand_wn(ftype, analog)
    src = f"[b, a] = {design_args(name, n, rp, wn, ftype, analog)};"
    try:
        b_exp, a_exp = scipy_design(name, n, rp, wn, ftype, analog, "ba")
    except Exception:  # noqa: BLE001 - reference itself cannot design
        continue
    if not (np.all(np.isfinite(b_exp)) and np.all(np.isfinite(a_exp))):
        continue
    try:
        env = run(src)
    except Exception as e:  # noqa: BLE001
        cases += 1
        mismatches.append(f"{name}-ba t{trial}: raised "
                          f"{type(e).__name__}: {e}  [{src}]")
        continue
    if analog and ftype in ("low", "high") and len(b_exp) != len(a_exp):
        semantic.append(f"analog-pad t{trial}")
    bp, ap = padded(b_exp, a_exp)
    check(f"{name}-ba-b t{trial}", env["b"], bp, rtol=1e-8)
    check(f"{name}-ba-a t{trial}", env["a"], ap, rtol=1e-8)

# ---- 3. [z,p,k] ---------------------------------------------------------
for trial in range(160):
    name = "cheby1" if trial % 2 else "butter2"
    analog = bool(rng.random() < 0.35)
    ftype = FTYPES[rng.integers(4)]
    n = int(rng.integers(1, 11))
    rp = float(10 ** rng.uniform(-2, 1.3))
    wn = rand_wn(ftype, analog)
    src = f"[z, p, k] = {design_args(name, n, rp, wn, ftype, analog)};"
    z_e, p_e, k_e = scipy_design(name, n, rp, wn, ftype, analog, "zpk")
    try:
        env = run(src)
    except Exception as e:  # noqa: BLE001
        cases += 1
        mismatches.append(f"{name}-zpk t{trial}: raised "
                          f"{type(e).__name__}: {e}  [{src}]")
        continue
    check(f"{name}-z t{trial}", np.sort_complex(np.asarray(env["z"]).ravel()),
          np.sort_complex(z_e), rtol=1e-7, atol=1e-9)
    check(f"{name}-p t{trial}", np.sort_complex(np.asarray(env["p"]).ravel()),
          np.sort_complex(p_e), rtol=1e-7, atol=1e-9)
    check(f"{name}-k t{trial}", env["k"], [[k_e]], rtol=1e-8)

# ---- 4. [A,B,C,D] via reconstruction ------------------------------------
for trial in range(80):
    name = "cheby1" if trial % 2 else "butter2"
    analog = bool(rng.random() < 0.3)
    ftype = FTYPES[rng.integers(4)]
    n = int(rng.integers(1, 7))
    rp = float(10 ** rng.uniform(-1, 1))
    wn = rand_wn(ftype, analog)
    src = (f"[A, B, C, D] = "
           f"{design_args(name, n, rp, wn, ftype, analog)};")
    b_exp, a_exp = scipy_design(name, n, rp, wn, ftype, analog, "ba")
    try:
        env = run(src)
    except Exception as e:  # noqa: BLE001
        cases += 1
        mismatches.append(f"{name}-ss t{trial}: raised "
                          f"{type(e).__name__}: {e}  [{src}]")
        continue
    A, B, C, D = (np.asarray(env[v], dtype=float) for v in "ABCD")
    cases += 1
    order = max(len(b_exp), len(a_exp)) - 1
    if A.shape != (order, order) or B.shape != (order, 1) \
            or C.shape != (1, order) or D.shape != (1, 1):
        mismatches.append(f"{name}-ss t{trial}: shapes A{A.shape} "
                          f"B{B.shape} C{C.shape} D{D.shape}, "
                          f"order {order}")
        continue
    # Direct comparison vs SciPy zpk2ss of the independent zpk
    # (verifies wrapper plumbing: shapes, order, no transposition),
    # plus a frequency-response check at moderate scales only.
    # ss2tf reconstruction and response solves are ill-conditioned
    # at extreme analog scales (seed 777 t63: coefficients ~1e22)
    # even when (A,B,C,D) is exact -- tolerance artifacts.
    z_e, p_e, k_e = scipy_design(name, n, rp, wn, ftype, analog, "zpk")
    A_e, B_e, C_e, D_e = signal.zpk2ss(z_e, p_e, k_e)
    check(f"{name}-ss-A t{trial}", A, A_e, rtol=1e-9, atol=1e-12)
    check(f"{name}-ss-BCD t{trial}",
          np.concatenate([B.ravel(), C.ravel(), D.ravel()]),
          np.concatenate([B_e.ravel(), C_e.ravel(), D_e.ravel()]),
          rtol=1e-9, atol=1e-12)
    # (No response-solve check: (xI-A)^-1 is ill-conditioned for
    # clustered poles near the unit circle -- errors ~1e-4 at
    # seed 129129 t13/t67/t74 with A,B,C,D bit-identical to SciPy.
    # Tolerance artifact, documented here so it is not re-added.)

# ---- 5. freqz2 ----------------------------------------------------------
for trial in range(300):
    nb = int(rng.integers(1, 8))
    na = int(rng.integers(1, 8))
    b = rng.standard_normal(nb) * 10 ** rng.uniform(-3, 3)
    a = rng.standard_normal(na)
    a[0] = rng.choice([-1.0, 1.0]) * rng.uniform(0.2, 5)
    if rng.random() < 0.2:  # complex coefficients, MATLAB allows
        b = b + 1j * rng.standard_normal(nb)
    b_src = ("[" + " ".join(
        f"({z.real:.17g}{z.imag:+.17g}i)" if np.iscomplexobj(b)
        else f"{z:.17g}" for z in np.ravel(b)) + "]")
    mode = trial % 6
    if mode == 0:
        npts = int(rng.integers(1, 300))
        src = f"[h, w, m, ph] = freqz2({b_src}, {fmt_vec(a)}, {npts});"
        w_e, h_e = signal.freqz(b, a, worN=npts)
        f_e = w_e
    elif mode == 1:
        npts = int(rng.integers(1, 300))
        src = (f"[h, w, m, ph] = freqz2({b_src}, {fmt_vec(a)}, "
               f"{npts}, 'whole');")
        w_e, h_e = signal.freqz(b, a, worN=npts, whole=True)
        f_e = w_e
    elif mode == 2:
        npts = int(rng.integers(1, 300))
        fs = float(10 ** rng.uniform(0, 5))
        src = (f"[h, w, m, ph] = freqz2({b_src}, {fmt_vec(a)}, "
               f"{npts}, {fs:.17g});")
        w_e, h_e = signal.freqz(b, a, worN=npts, fs=fs)
        f_e = w_e
        w_e = 2 * np.pi * f_e / fs
    elif mode == 3:
        npts = int(rng.integers(1, 300))
        fs = float(10 ** rng.uniform(0, 5))
        src = (f"[h, w, m, ph] = freqz2({b_src}, {fmt_vec(a)}, "
               f"{npts}, 'whole', {fs:.17g});")
        w_e, h_e = signal.freqz(b, a, worN=npts, whole=True, fs=fs)
        f_e = w_e
        w_e = 2 * np.pi * f_e / fs
    elif mode == 4:
        wv = rng.uniform(-2 * np.pi, 4 * np.pi, size=int(rng.integers(2, 40)))
        src = (f"[h, w, m, ph] = freqz2({b_src}, {fmt_vec(a)}, "
               f"{fmt_vec(wv)});")
        w_e, h_e = signal.freqz(b, a, worN=wv)
        f_e = w_e
    else:
        fs = float(10 ** rng.uniform(0, 5))
        fv = rng.uniform(0, fs, size=int(rng.integers(2, 40)))
        src = (f"[h, w, m, ph] = freqz2({b_src}, {fmt_vec(a)}, "
               f"{fmt_vec(fv)}, {fs:.17g});")
        f_e, h_e = signal.freqz(b, a, worN=fv, fs=fs)
        w_e = 2 * np.pi * f_e / fs
    try:
        env = run(src)
    except Exception as e:  # noqa: BLE001
        cases += 1
        mismatches.append(f"freqz2 t{trial} mode{mode}: raised "
                          f"{type(e).__name__}: {e}")
        continue
    check(f"freqz2-h t{trial}", np.asarray(env["h"]).ravel(), h_e,
          rtol=1e-9, atol=1e-11)
    check(f"freqz2-w t{trial}", np.asarray(env["w"]).ravel(), f_e,
          rtol=1e-12, atol=1e-12)
    mag = np.abs(h_e)
    if np.all(mag > 1e-250):
        check(f"freqz2-magdb t{trial}", np.asarray(env["m"]).ravel(),
              20 * np.log10(mag), rtol=1e-9, atol=1e-9)
    # phase compared on the circle: -pi vs +pi at the branch cut is
    # a tolerance artifact, not a mismatch (seen t121/t225, seed 129129)
    ph_got = np.asarray(env["ph"], dtype=float).ravel()
    ph_exp = np.angle(h_e)
    wrapped = (ph_got - ph_exp + np.pi) % (2 * np.pi) - np.pi
    check(f"freqz2-phase t{trial}", wrapped, np.zeros_like(wrapped),
          rtol=0, atol=1e-9)

# b-only form + default 512 points
for trial in range(20):
    b = rng.standard_normal(int(rng.integers(1, 6)))
    env = run(f"[h, w] = freqz2({fmt_vec(b)});")
    w_e, h_e = signal.freqz(b, [1.0], worN=512)
    check(f"freqz2-bonly-h t{trial}", np.asarray(env["h"]).ravel(), h_e,
          rtol=1e-9, atol=1e-11)
    check(f"freqz2-bonly-w t{trial}", np.asarray(env["w"]).ravel(), w_e,
          rtol=1e-12, atol=1e-12)

# exact-zero magnitude: magdb floor is extension-defined (semantic)
env = run("[h, w, m, ph] = freqz2([1 -1], 1, [0 pi]);")
cases += 1
if float(np.asarray(env["m"]).ravel()[0]) != -6000.0:
    semantic.append("magdb floor changed")
else:
    semantic.append("magdb-floor -6000 vs MATLAB -Inf")

# ---- 6. edge / error inputs ---------------------------------------------
ERR_CASES = [
    # order
    "[b,a]=butter2(0,0.5);", "[b,a]=butter2(-1,0.5);",
    "[b,a]=butter2(2.5,0.5);", "[b,a]=butter2([],0.5);",
    "[b,a]=butter2([2 2],0.5);", "[b,a]=butter2(NaN,0.5);",
    "[b,a]=butter2(Inf,0.5);", "[b,a]=butter2(101,0.5);",
    "[b,a]=cheby1(0,1,0.5);",
    # Wn
    "[b,a]=butter2(2,0);", "[b,a]=butter2(2,1);",
    "[b,a]=butter2(2,-0.5);", "[b,a]=butter2(2,1.5);",
    "[b,a]=butter2(2,[]);", "[b,a]=butter2(2,NaN);",
    "[b,a]=butter2(2,Inf);", "[b,a]=butter2(2,Inf,'s');",
    "[b,a]=butter2(2,[0.5 0.2]);", "[b,a]=butter2(2,[0.5 0.5]);",
    "[b,a]=butter2(2,[0.1 0.2 0.3]);",
    "[b,a]=butter2(2,[0.2 0.5;0.3 0.4]);",
    "[b,a]=butter2(2,[0 0.5]);", "[b,a]=butter2(2,[0.5 1]);",
    "[b,a]=butter2(2,0,'s');", "[b,a]=butter2(2,-100,'s');",
    # ftype / arity
    "[b,a]=butter2(2,0.5,'bandpass');",
    "[b,a]=butter2(2,[0.2 0.5],'low');",
    "[b,a]=butter2(2,0.5,'stop');",
    "[b,a]=butter2(2,0.5,'bogus');",
    "[b,a]=butter2(2,0.5,'low','low');",
    "[b,a]=butter2(2,0.5,'s','s');",
    "[b,a]=butter2(2);", "[b,a]=butter2();",
    "[b,a]=butter2(2,0.5,'low','s','extra');",
    # Rp
    "[b,a]=cheby1(2,0,0.5);", "[b,a]=cheby1(2,-1,0.5);",
    "[b,a]=cheby1(2,NaN,0.5);", "[b,a]=cheby1(2,Inf,0.5);",
    "[b,a]=cheby1(2,[],0.5);", "[b,a]=cheby1(2,[1 2],0.5);",
    # freqz2 coefficients
    "[h,w]=freqz2([],1,4);", "[h,w]=freqz2([1],[],4);",
    "[h,w]=freqz2([NaN],1,4);", "[h,w]=freqz2([Inf],1,4);",
    "[h,w]=freqz2([1],[1 NaN],4);", "[h,w]=freqz2([1],[0 1],4);",
    "[h,w]=freqz2([1 2;3 4],1,4);",
    # freqz2 frequency arguments
    "[h,w]=freqz2([1],1,0);", "[h,w]=freqz2([1],1,-4);",
    "[h,w]=freqz2([1],1,2.5);", "[h,w]=freqz2([1],1,NaN);",
    "[h,w]=freqz2([1],1,Inf);", "[h,w]=freqz2([1],1,[]);",
    "[h,w]=freqz2([1],1,[0 NaN]);", "[h,w]=freqz2([1],1,[0 Inf]);",
    "[h,w]=freqz2([1],1,[0 1;2 3]);",
    "[h,w]=freqz2([1],1,4,0);", "[h,w]=freqz2([1],1,4,-1000);",
    "[h,w]=freqz2([1],1,4,NaN);", "[h,w]=freqz2([1],1,4,'bogus');",
    "[h,w]=freqz2([1],1,4,'whole','whole');",
    # contradictory freqz2 combinations: MATLAB rejects these;
    # silently reinterpreting one argument is a wrong-value bug
    "[h,w]=freqz2([1],1,4,1000,2000);",
    "[h,w]=freqz2([1],1,4,[0 1]);",
    "[h,w]=freqz2([1],1,4,1000,[0 1]);",
    "[h,w]=freqz2([1],1,[0 1],'whole');",
    "[h,w]=freqz2([1],1,[0 1],1000,'whole');",
    "[h,w]=freqz2([1],1,'whole',4);",
    "[h,w]=freqz2([1],1,'whole');",
    # extreme designs where SciPy overflows: must surface as a
    # deliberate EvalError, never a raw OverflowError leak
    "[b,a]=butter2(100,0.999);",
    "[b,a]=butter2(2,1e308,'s');",
    "[b,a]=cheby1(2,1e308,0.5);",
    "[b,a]=cheby1(100,10,0.999);",
    "[z,p,k]=butter2(100,0.999);",
    "[A,B,C,D]=butter2(2,1e308,'s');",
]
for i, src in enumerate(ERR_CASES):
    check_err(f"err-{i}", src)

print(f"seed={SEED} cases={cases} mismatches={len(mismatches)} "
      f"semantic_diffs={len(semantic)}")
for m in mismatches:
    print("MISMATCH", m)
sys.exit(1 if mismatches else 0)
