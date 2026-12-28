#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 330 Lane 2 scratch: CONTROL SYSTEMS family fuzz.

Differential fuzzing, seeds 330330/2718/42, elementwise counts,
against scipy.signal references, closed-form formulas and the
documented MathWorks contracts (tf/ss/zpk/pid constructors and
data accessors, step/impulse/initial/lsim, bode/nyquist/nichols/
sigma/margin/allmargin, feedback/series/parallel/minreal,
c2d/d2c/d2d, place/acker/lqr/dlqr/care/dare/lyap, gram/hsvd,
stepinfo, gensig, pade, ...).  Shape error or exception counts
every reference element bad; invalid input is one element and
must raise EvalError, never a raw Python error.

Conventions respected, not counted as defects: pole/zero order
is a set (sorted before comparison), balreal/canon/ctrbf/obsvf
realisations are checked by invariant properties only (dcgain,
poles, gram diagonal), pidtune gains are algorithm-defined and
checked by contract properties only, default time/frequency
grids are checked by properties (spacing, monotonicity) since
MathWorks does not fix the grid.
"""
import math
from collections import defaultdict

import numpy as np
from scipy import signal
from scipy.linalg import (expm, solve_continuous_are,
                          solve_discrete_are, solve_discrete_lyapunov,
                          solve_lyapunov)
from scipy.optimize import brentq

import mr

SEEDS = [330330, 2718, 42]
stats = defaultdict(lambda: [0, 0])
examples = defaultdict(list)


class It:
    def __init__(self, nout=1, seed=330):
        self._nout_stack = [nout]
        self._rng = np.random.default_rng(seed)
        self._rng_seed = seed


def call(name, args, nout=1, seed=330):
    if name not in mr.BUILTINS:
        raise mr.EvalError(f"undefined function: {name}")
    return mr.BUILTINS[name](It(nout, seed), list(args))


def sc(x):
    return np.array([[float(x)]])


def record(section, n, bad, detail=""):
    stats[section][0] += n
    stats[section][1] += bad
    if bad and len(examples[section]) < 3:
        examples[section].append(detail)


def _bad_count(got, ref, tol):
    got = np.asarray(got, dtype=complex)
    ref = np.asarray(ref, dtype=complex)
    if got.shape != ref.shape:
        return max(ref.size, 1), f"shape {got.shape} ref {ref.shape}"
    bad = int(np.sum(~np.isclose(got, ref, rtol=0, atol=tol,
                                 equal_nan=True)))
    return bad, (f"got={got} ref={ref}" if bad else "")


def check(section, name, args, ref, nout=1, tol=1e-8):
    ref = np.asarray(ref, dtype=complex)
    n = max(ref.size, 1)
    try:
        got = call(name, args, nout)
        if nout > 1:
            got = got[0]
        bad, detail = _bad_count(got, ref, tol)
        record(section, n, bad, f"{name} {detail}" if bad else "")
    except Exception as e:  # noqa: BLE001
        record(section, n, n, f"{name} ERR {type(e).__name__}: {e}")


def check_multi(section, name, args, refs, tol=1e-8):
    refs = [np.asarray(r, dtype=complex) for r in refs]
    n = sum(max(r.size, 1) for r in refs)
    try:
        got = call(name, args, len(refs))
        if not isinstance(got, (list, tuple)):
            got = [got]
        bad, detail = 0, ""
        for g, r in zip(got, refs):
            b, d = _bad_count(g, r, tol)
            bad += b
            if b:
                detail = f"{name} {d}"
        if len(got) < len(refs):
            bad += sum(max(r.size, 1) for r in refs[len(got):])
        record(section, n, bad, detail)
    except Exception as e:  # noqa: BLE001
        record(section, n, n, f"{name} ERR {type(e).__name__}: {e}")


def check_invalid(section, name, args):
    try:
        call(name, args)
        record(section, 1, 1, f"{name} accepted invalid")
    except mr.EvalError:
        record(section, 1, 0)
    except Exception as e:  # noqa: BLE001
        record(section, 1, 1,
               f"{name} raw leak {type(e).__name__}: {e}")


def check_src(section, src, refs, tol=1e-8):
    """Public-interface check through run_source; refs = {var: ref}."""
    n = sum(max(np.asarray(r).size, 1) for r in refs.values())
    try:
        env = mr.run_source(src).env
        bad, detail = 0, ""
        for var, ref in refs.items():
            b, d = _bad_count(env[var], ref, tol)
            bad += b
            if b:
                detail = f"{src} {var} {d}"
        record(section, n, bad, detail)
    except Exception as e:  # noqa: BLE001
        record(section, n, n,
               f"{src} ERR {type(e).__name__}: {e}")


# ------------------------------------------------------------ systems
def mk_tf(num, den, ts=0.0):
    args = [np.asarray(num, float).reshape(1, -1),
            np.asarray(den, float).reshape(1, -1)]
    if ts:
        args.append(sc(ts))
    return call('tf', args)


def mk_ss(A, B, C, D, ts=0.0):
    args = [np.asarray(A, float), np.asarray(B, float),
            np.asarray(C, float), np.asarray(D, float)]
    if ts:
        args.append(sc(ts))
    return call('ss', args)


def mk_zpk(z, p, k, ts=0.0):
    args = [np.asarray(z, complex).reshape(-1, 1),
            np.asarray(p, complex).reshape(-1, 1), sc(k)]
    if ts:
        args.append(sc(ts))
    return call('zpk', args)


def field(sysobj, name):
    return sysobj.data[0][0][name]


def sys_numden(sysobj):
    num = np.asarray(field(sysobj, 'Numerator'), float).ravel()
    den = np.asarray(field(sysobj, 'Denominator'), float).ravel()
    return num, den


def _pad(v, n):
    v = np.asarray(v, float).ravel()
    return np.concatenate([np.zeros(max(n - v.size, 0)), v])


def check_numden(section, make, ref_num, ref_den, tol=1e-8):
    """make() -> sys struct; compare normalised num/den coeffs."""
    ref_den = np.asarray(ref_den, float).ravel()
    ref_num = np.asarray(ref_num, float).ravel()
    ref_num = ref_num / ref_den[0]
    ref_den = ref_den / ref_den[0]
    L = max(ref_num.size, ref_den.size)
    n = 2 * L
    try:
        num, den = sys_numden(make())
        num, den = num / den[0], den / den[0]
        got = np.concatenate([_pad(num, L), _pad(den, L)])
        ref = np.concatenate([_pad(ref_num, L), _pad(ref_den, L)])
        bad = int(np.sum(~np.isclose(got, ref, rtol=0, atol=tol)))
        record(section, n, bad,
               f"numden got={got} ref={ref}" if bad else "")
    except Exception as e:  # noqa: BLE001
        record(section, n, n, f"ERR {type(e).__name__}: {e}")


def rand_poles(rng, order, stable=True):
    poles = []
    while len(poles) < order:
        if order - len(poles) >= 2 and rng.random() < 0.5:
            re = -rng.uniform(0.2, 2.0) if stable else rng.uniform(0.2, 1)
            im = rng.uniform(0.3, 2.5)
            poles += [re + 1j * im, re - 1j * im]
        else:
            poles.append(complex(-rng.uniform(0.2, 3.0) if stable
                                 else rng.uniform(0.2, 2.0)))
    return np.array(poles[:order])


def rand_sys(rng, order=None, nzero=None, gain=None):
    order = order or int(rng.integers(1, 5))
    nzero = int(rng.integers(0, order)) if nzero is None else nzero
    p = rand_poles(rng, order)
    z = rand_poles(rng, nzero) if nzero else np.array([], complex)
    k = float(rng.uniform(0.3, 4.0) * rng.choice([1, 1, -1])) \
        if gain is None else gain
    num, den = signal.zpk2tf(z, p, k)
    return z, p, k, np.real(num), np.real(den)


def sort_c(v):
    v = np.asarray(v, complex).ravel()
    return v[np.lexsort((v.imag, v.real))].reshape(-1, 1)


def resp(num, den, w):
    s = 1j * np.asarray(w, float)
    return np.polyval(num, s) / np.polyval(den, s)


def phase_unwrapped(z, p, k, w):
    """Continuous phase from factor angles (degrees)."""
    ph = np.full(np.shape(w), np.angle(k), float)
    for zi in z:
        ph = ph + np.angle(1j * w - zi)
    for pi in p:
        ph = ph - np.angle(1j * w - pi)
    return np.degrees(ph)


# ------------------------------------------------------- constructors
def sec_construct(rng):
    for _ in range(14):
        z, p, k, num, den = rand_sys(rng)
        G = mk_tf(num, den)
        check_numden('tf_coeffs', lambda: G, num, den)
        check('tf_dcgain', 'dcgain', [G],
              [[np.polyval(num, 0) / np.polyval(den, 0)]])
        check('pole', 'pole', [G], sort_c(p), tol=1e-6)
        check('zero', 'zero', [G], sort_c(z), tol=1e-6)
        check('order', 'order', [G], [[len(p)]])
        check('isstable', 'isstable', [G], [[1.0]])
        check('isct_isdt', 'isct', [G], [[1.0]])
        check('isdt', 'isdt', [G], [[0.0]])
        check('isproper', 'isproper', [G], [[1.0]])
        check('issiso', 'issiso', [G], [[1.0]])
        check_multi('size_siso', 'size', [G], [[[1.0]], [[1.0]]])
        # tfdata 'v' and cell form
        check_multi('tfdata_v', 'tfdata', [G, 'v'],
                    [num.reshape(1, -1), den.reshape(1, -1)], tol=1e-9)
        try:
            cells = call('tfdata', [G], nout=3)
            got_num = np.asarray(cells[0].data[0][0], float)
            got_den = np.asarray(cells[1].data[0][0], float)
            got_ts = float(np.asarray(cells[2], float).ravel()[0])
            bad = int(not np.allclose(_pad(got_num, num.size),
                                      _pad(num, num.size), atol=1e-9))
            bad += int(not np.allclose(got_den, den, atol=1e-9))
            bad += int(got_ts != 0.0)
            record('tfdata_cell', 3, bad, f"cells {got_num} {got_den}")
        except Exception as e:  # noqa: BLE001
            record('tfdata_cell', 3, 3, f"ERR {e}")
        # zpk constructor + data
        Z = mk_zpk(z, p, k)
        check_numden('zpk_coeffs', lambda: Z, num, den, tol=1e-8)
        check('zpk_dcgain', 'dcgain', [Z],
              [[np.polyval(num, 0) / np.polyval(den, 0)]])
        try:
            zz, pp, kk = call('zpkdata', [Z, 'v'], nout=3)
            bad, _ = _bad_count(sort_c(zz), sort_c(z), 1e-8)
            b2, _ = _bad_count(sort_c(pp), sort_c(p), 1e-8)
            b3, _ = _bad_count(kk, [[k]], 1e-8)
            record('zpkdata_v', max(z.size, 1) + p.size + 1,
                   bad + b2 + b3, f"zpkdata {zz} {pp} {kk}")
        except Exception as e:  # noqa: BLE001
            record('zpkdata_v', max(z.size, 1) + p.size + 1,
                   max(z.size, 1) + p.size + 1, f"ERR {e}")
        # conversions tf<->ss<->zpk
        check_numden('tf_of_ss', lambda: call('tf', [call('ss', [G])]),
                     num, den, tol=1e-7)
        check_numden('zpk_of_tf', lambda: call('zpk', [G]),
                     num, den, tol=1e-7)
        check_numden('tf_of_zpk', lambda: call('tf', [Z]),
                     num, den, tol=1e-8)
        A, B, C, D = call('ssdata', [call('ss', [G])], nout=4)
        nref, dref = signal.ss2tf(np.asarray(A, float),
                                  np.asarray(B, float),
                                  np.asarray(C, float),
                                  np.asarray(D, float))
        check_numden('ss_of_tf_transfer', lambda: G,
                     np.real(nref.ravel()), np.real(dref), tol=1e-7)
    # ss constructor with known matrices
    for _ in range(10):
        n = int(rng.integers(1, 4))
        M = rng.normal(size=(n, n))
        A = M - (np.max(np.real(np.linalg.eigvals(M))) + 1.0) * np.eye(n)
        B = rng.normal(size=(n, 1))
        C = rng.normal(size=(1, n))
        D = np.array([[rng.normal()]])
        G = mk_ss(A, B, C, D)
        check_multi('ssdata', 'ssdata', [G], [A, B, C, D], tol=1e-12)
        num, den = signal.ss2tf(A, B, C, D)
        check('ss_dcgain', 'dcgain', [G],
              [[float(C @ np.linalg.solve(-A, B) + D)]])
        check('ss_pole', 'pole', [G], sort_c(np.linalg.eigvals(A)),
              tol=1e-6)
        check_numden('ss_coeffs', lambda: G, np.real(num.ravel()),
                     np.real(den), tol=1e-7)
        check('ss_order', 'order', [G], [[n]])
    # discrete constructors: dcgain at z=1, stability inside unit disc
    for _ in range(10):
        a = rng.uniform(-0.9, 0.9)
        b = rng.uniform(-2, 2)
        Ts = float(rng.choice([0.05, 0.1, 0.5]))
        G = mk_tf([b], [1, -a], Ts)
        check('dt_dcgain', 'dcgain', [G], [[b / (1 - a)]])
        check('dt_isdt', 'isdt', [G], [[1.0]])
        check('dt_isstable', 'isstable', [G], [[1.0]])
        check('dt_pole', 'pole', [G], [[a]])
    # integrator / differentiator / static gain / zero system
    check('dcgain_integrator', 'dcgain', [mk_tf([1], [1, 0])],
          [[np.inf]])
    check('dcgain_diff', 'dcgain', [mk_tf([1, 0], [1, 1])], [[0.0]])
    check('dcgain_static', 'dcgain', [mk_tf([2.5], [1])], [[2.5]])
    check('order_static', 'order', [mk_tf([2.5], [1])], [[0.0]])
    check('pole_static', 'pole', [mk_tf([2.5], [1])],
          np.zeros((0, 1)))
    check('dcgain_zero', 'dcgain', [mk_tf([0], [1, 1])], [[0.0]])
    check('isstable_unstable', 'isstable', [mk_tf([1], [1, -1])],
          [[0.0]])
    check('isstable_marginal', 'isstable', [mk_tf([1], [1, 0])],
          [[0.0]])
    check('isstable_dt_marginal', 'isstable',
          [mk_tf([1], [1, -1], 0.1)], [[0.0]])
    # frd constructor and data
    for _ in range(6):
        w = np.sort(rng.uniform(0.01, 20, 5))
        z, p, k, num, den = rand_sys(rng)
        r = resp(num, den, w)
        F = call('frd', [r.reshape(-1, 1), w.reshape(-1, 1)])
        check_multi('frdata', 'frdata', [F],
                    [r.reshape(-1, 1), w.reshape(-1, 1)], tol=1e-12)
        F2 = call('frd', [mk_tf(num, den), w.reshape(1, -1)])
        check_multi('frd_of_tf', 'frdata', [F2],
                    [r.reshape(-1, 1), w.reshape(-1, 1)], tol=1e-9)
        check('frd_dcgain', 'dcgain',
              [call('frd', [np.array([[2.0], [1.0]]),
                            np.array([[0.0], [1.0]])])], [[2.0]])
    # documented forms that must exist
    check_src('tf_s_form', "s=tf('s'); G=1/(s+1); x=dcgain(G);",
              {'x': [[1.0]]})
    check_src('tf_z_form', "z=tf('z',0.1); G=1/(z-0.5); x=dcgain(G);",
              {'x': [[2.0]]})
    check_src('zpk_s_form', "s=zpk('s'); G=1/(s+2); x=dcgain(G);",
              {'x': [[0.5]]})
    check_src('tf_namevalue_delay',
              "G=tf([1],[1 1],'InputDelay',2); x=totaldelay(G);"
              "y=hasdelay(G);",
              {'x': [[2.0]], 'y': [[1.0]]})
    check_src('tf_variable_zm1',
              "G=tf([1 2],[1 0.5],0.1,'Variable','z^-1');"
              "x=dcgain(G);",
              {'x': [[2.0]]})
    check_src('tf_improper',
              "G=tf([1 0 0],[1 1]); x=isproper(G); o=order(G);",
              {'x': [[0.0]], 'o': [[1.0]]})
    check_src('tf_ts_unspecified',
              "G=tf([1],[1 -0.5],-1); x=isdt(G); y=dcgain(G);",
              {'x': [[1.0]], 'y': [[2.0]]})
    check_src('ss_namevalue_delay',
              "G=ss(-1,1,1,0,'InputDelay',2); x=totaldelay(G);",
              {'x': [[2.0]]})
    # MIMO: ss 2x2 and tf cell form
    A = np.diag([-1.0, -2.0])
    Gm = mk_ss(A, np.eye(2), np.eye(2), np.zeros((2, 2)))
    check('mimo_ss_dcgain', 'dcgain', [Gm],
          np.diag([1.0, 0.5]))
    check_multi('mimo_ss_size', 'size', [Gm], [[[2.0]], [[2.0]]])
    check('mimo_ss_order', 'order', [Gm], [[2.0]])
    check_src('mimo_tf_cell',
              "G=tf({[1] [2];[3] [4]},{[1 1] [1 2];[1 3] [1 4]});"
              "x=dcgain(G);",
              {'x': [[1.0, 1.0], [1.0, 1.0]]})
    # operators on systems (documented algebra)
    ops = [
        ("G=tf([1],[1 1]); H=tf([2],[1 2]); T=G+H;"
         "[n,d]=tfdata(T,'v');", [1, 4, 3], [1, 3, 2]),
        ("G=tf([1],[1 1]); H=tf([2],[1 2]); T=G-H;"
         "[n,d]=tfdata(T,'v');", [-1, 0, -1], [1, 3, 2]),
        ("G=tf([1],[1 1]); H=tf([2],[1 2]); T=G*H;"
         "[n,d]=tfdata(T,'v');", [2], [1, 3, 2]),
        ("G=tf([1 2],[1 3]); T=inv(G); [n,d]=tfdata(T,'v');",
         [1, 3], [1, 2]),
        ("G=tf([1],[1 1]); T=G^2; [n,d]=tfdata(T,'v');",
         [1], [1, 2, 1]),
        ("G=tf([1],[1 1]); T=2*G; [n,d]=tfdata(T,'v');",
         [2], [1, 1]),
        ("G=tf([1],[1 1]); T=G+1; [n,d]=tfdata(T,'v');",
         [1, 2], [1, 1]),
        ("G=tf([1],[1 1]); T=-G; [n,d]=tfdata(T,'v');",
         [-1], [1, 1]),
        ("G=tf([1],[1 1]); H=tf([1],[1 2]); T=G/H;"
         "[n,d]=tfdata(T,'v');", [1, 2], [1, 1]),
    ]
    for src, rn, rd in ops:
        L = max(len(rn), len(rd))
        check_src('sys_operators', src,
                  {'n': _pad(rn, L).reshape(1, -1),
                   'd': _pad(rd, L).reshape(1, -1)})


def sec_pid(rng):
    for _ in range(10):
        kp, ki, kd = rng.uniform(-3, 3, 3)
        tf_ = float(rng.choice([0.0, 0.05, 0.2]))
        C = call('pid', [sc(kp), sc(ki), sc(kd), sc(tf_)])
        if tf_ == 0:
            num, den = [kd, kp, ki], [1, 0]
        else:
            num = [kp * tf_ + kd, kp + ki * tf_, ki]
            den = [tf_, 1, 0]
        # strip exact leading zeros of the reference like a tf would
        while len(num) > 1 and num[0] == 0:
            num = num[1:]
        while len(den) > 1 and den[0] == 0:
            den = den[1:]
        if ki == 0:
            pass
        check_numden('pid_coeffs', lambda: C, num, den, tol=1e-9)
        check_multi('piddata', 'piddata', [C],
                    [[[kp]], [[ki]], [[kd]], [[tf_]]], tol=1e-12)
    check_numden('pid_p_only', lambda: call('pid', [sc(2)]),
                 [2], [1])
    check_numden('pid_pi', lambda: call('pid', [sc(1), sc(2)]),
                 [1, 2], [1, 0])
    check_numden('pid_i_only', lambda: call('pid', [sc(0), sc(2)]),
                 [2], [1, 0])
    for _ in range(8):
        kp = rng.uniform(0.5, 3)
        ti = rng.uniform(0.2, 2)
        td = rng.uniform(0, 0.5)
        N = float(rng.choice([10.0, 20.0]))
        C = call('pidstd', [sc(kp), sc(ti), sc(td), sc(N)])
        # Kp*(1 + 1/(Ti s) + Td s/(Td/N s + 1))
        a = td / N
        num = kp * np.array([a + td, 1 + a / ti, 1 / ti]) \
            if td > 0 else kp * np.array([1, 1 / ti])
        den = [a, 1, 0] if td > 0 else [1, 0]
        check_numden('pidstd_coeffs', lambda: C, num, den, tol=1e-9)
        check_multi('pidstddata', 'pidstddata', [C],
                    [[[kp]], [[ti]], [[td]], [[N]]], tol=1e-12)
    check_numden('pidstd_p', lambda: call('pidstd', [sc(2),
                                                    sc(np.inf), sc(0)]),
                 [2], [1])
    # discrete pid: documented, Ts>0 with IFormula/DFormula
    check_src('pid_discrete',
              "C=pid(1,2,3,10,0.1,'IFormula','BackwardEuler',"
              "'DFormula','BackwardEuler'); x=C.Ts; y=dcgain(C);",
              {'x': [[0.1]], 'y': [[np.inf]]})
    check_src('pid_discrete_plain',
              "C=pid(1,2,0,0,0.1); x=C.Ts;",
              {'x': [[0.1]]})


def sec_interconnect(rng):
    for _ in range(12):
        z1, p1, k1, n1, d1 = rand_sys(rng, order=int(rng.integers(1, 3)))
        z2, p2, k2, n2, d2 = rand_sys(rng, order=int(rng.integers(1, 3)))
        G, H = mk_tf(n1, d1), mk_tf(n2, d2)
        check_numden('series', lambda: call('series', [G, H]),
                     np.convolve(n1, n2), np.convolve(d1, d2),
                     tol=1e-8)
        check_numden('parallel', lambda: call('parallel', [G, H]),
                     np.polyadd(np.convolve(n1, d2),
                                np.convolve(n2, d1)),
                     np.convolve(d1, d2), tol=1e-8)
        check_numden('feedback_neg', lambda: call('feedback', [G, H]),
                     np.convolve(n1, d2),
                     np.polyadd(np.convolve(d1, d2),
                                np.convolve(n1, n2)), tol=1e-8)
        check_numden('feedback_pos',
                     lambda: call('feedback', [G, H, sc(1)]),
                     np.convolve(n1, d2),
                     np.polyadd(np.convolve(d1, d2),
                                -np.convolve(n1, n2)), tol=1e-8)
        check_numden('feedback_unity',
                     lambda: call('feedback', [G, sc(1)]),
                     n1, np.polyadd(d1, n1), tol=1e-8)
        check_numden('series_scalar', lambda: call('series', [G, sc(3)]),
                     3 * n1, d1, tol=1e-9)
        check_numden('parallel_scalar',
                     lambda: call('parallel', [G, sc(3)]),
                     np.polyadd(n1, 3 * d1), d1, tol=1e-9)
    # minreal: exact cancellation and near cancellation with tol
    for _ in range(8):
        a = rng.uniform(0.5, 3)
        b = rng.uniform(0.5, 3)
        G = mk_tf(np.convolve([1, a], [2]), np.convolve([1, a], [1, b]))
        check_numden('minreal_exact', lambda: call('minreal', [G]),
                     [2], [1, b], tol=1e-8)
        check('minreal_order', 'order', [call('minreal', [G])], [[1.0]])
        G2 = mk_tf([1, a + 1e-4], np.convolve([1, a], [1, b]))
        check('minreal_tol_order', 'order',
              [call('minreal', [G2, sc(1e-2)])], [[1.0]])
    # append / blkdiag / stack of systems: block-diagonal dcgain
    G1, G2 = mk_tf([1], [1, 1]), mk_tf([2], [1, 2])
    check('append_dcgain', 'dcgain', [call('append', [G1, G2])],
          np.eye(2))
    check_multi('append_size', 'size', [call('append', [G1, G2])],
                [[[2.0]], [[2.0]]])
    check_src('blkdiag_sys',
              "G=tf([1],[1 1]); H=tf([2],[1 2]);"
              "T=blkdiag(G,H); x=dcgain(T);",
              {'x': np.eye(2)})
    check_src('stack_sys',
              "G=tf([1],[1 1]); H=tf([2],[1 2]);"
              "T=stack(1,G,H); x=dcgain(T);",
              {'x': [[1.0], [1.0]]})
    # delay handling in interconnection / response
    check_src('delay_totaldelay',
              "G=tf([1],[1 1]); G.InputDelay=2; x=totaldelay(G);"
              "y=hasdelay(G);",
              {'x': [[2.0]], 'y': [[1.0]]})
    check_src('pade_sys',
              "P=pade(tf([1],[1 1]),2); [n,d]=tfdata(P,'v');",
              {'n': [[1, -6, 12]], 'd': [[1, 6, 12]]})


def sec_time(rng):
    t = np.arange(0, 4.01, 0.25)
    for _ in range(12):
        z, p, k, num, den = rand_sys(rng)
        G = mk_tf(num, den)
        _, y = signal.step((num, den), T=t)
        check_multi('step_t', 'step', [G, t.reshape(1, -1)],
                    [y.reshape(-1, 1), t.reshape(-1, 1)], tol=1e-7)
        _, y = signal.impulse((num, den), T=t)
        check_multi('impulse_t', 'impulse', [G, t.reshape(1, -1)],
                    [y.reshape(-1, 1), t.reshape(-1, 1)], tol=1e-7)
        u = np.sin(1.3 * t) + 0.5 * np.cos(0.7 * t)
        _, y, _ = signal.lsim((num, den), U=u, T=t)
        check('lsim_t', 'lsim',
              [G, u.reshape(-1, 1), t.reshape(-1, 1)],
              y.reshape(-1, 1), tol=1e-7)
    # ss step/impulse/initial/lsim with state output
    for _ in range(8):
        n = int(rng.integers(1, 4))
        M = rng.normal(size=(n, n))
        A = M - (np.max(np.real(np.linalg.eigvals(M))) + 1.2) * np.eye(n)
        B = rng.normal(size=(n, 1))
        C = rng.normal(size=(1, n))
        D = np.zeros((1, 1))
        G = mk_ss(A, B, C, D)
        x0 = rng.normal(size=n)
        # exact ZOH-free propagation for initial response
        X = np.array([expm(A * tt) @ x0 for tt in t])
        y = X @ C.ravel()
        check_multi('initial_t', 'initial',
                    [G, x0.reshape(-1, 1), t.reshape(1, -1)],
                    [y.reshape(-1, 1), t.reshape(-1, 1), X], tol=1e-7)
        _, y = signal.step((A, B, C, D), T=t)
        check_multi('ss_step_t', 'step', [G, t.reshape(1, -1)],
                    [y.reshape(-1, 1), t.reshape(-1, 1)], tol=1e-7)
        u = np.ones_like(t)
        _, y, x = signal.lsim((A, B, C, D), U=u, T=t, X0=x0)
        check_multi('ss_lsim_x0', 'lsim',
                    [G, u.reshape(-1, 1), t.reshape(-1, 1),
                     x0.reshape(-1, 1)],
                    [np.asarray(y).reshape(-1, 1), t.reshape(-1, 1),
                     np.asarray(x).reshape(len(t), n)], tol=1e-7)
    # documented scalar Tfinal forms
    G = mk_tf([1], [1, 1])
    for name, ref_y in [('step', lambda tt: 1 - np.exp(-tt)),
                        ('impulse', lambda tt: np.exp(-tt))]:
        try:
            y, tt = call(name, [G, sc(2.0)], nout=2)
            tt = np.asarray(tt, float).ravel()
            y = np.asarray(y, float).ravel()
            ok = tt.size > 2 and abs(tt[-1] - 2.0) < 1e-9 \
                and np.allclose(y, ref_y(tt), atol=1e-6)
            record(f'{name}_tfinal', 3, 0 if ok else 3,
                   f"{name} Tfinal t={tt[:3]}..{tt[-1:]}")
        except Exception as e:  # noqa: BLE001
            record(f'{name}_tfinal', 3, 3, f"ERR {e}")
    try:
        y, tt, x = call('initial', [mk_ss([[-1]], [[1]], [[1]], [[0]]),
                                    sc(2.0), sc(2.0)], nout=3)
        tt = np.asarray(tt, float).ravel()
        y = np.asarray(y, float).ravel()
        ok = abs(tt[-1] - 2.0) < 1e-9 and \
            np.allclose(y, 2 * np.exp(-tt), atol=1e-6)
        record('initial_tfinal', 2, 0 if ok else 2, f"t end {tt[-1:]}")
    except Exception as e:  # noqa: BLE001
        record('initial_tfinal', 2, 2, f"ERR {e}")
    # third output of step/impulse is the state trajectory
    Gs = mk_ss([[-1]], [[1]], [[1]], [[0]])
    check_multi('step_state_out', 'step',
                [Gs, t.reshape(1, -1)],
                [(1 - np.exp(-t)).reshape(-1, 1),
                 t.reshape(-1, 1),
                 (1 - np.exp(-t)).reshape(-1, 1)], tol=1e-7)
    check_multi('impulse_state_out', 'impulse',
                [Gs, t.reshape(1, -1)],
                [np.exp(-t).reshape(-1, 1), t.reshape(-1, 1),
                 np.exp(-t).reshape(-1, 1)], tol=1e-7)
    check_multi('lsim_tf_state_out', 'lsim',
                [G, np.ones((len(t), 1)), t.reshape(-1, 1)],
                [(1 - np.exp(-t)).reshape(-1, 1), t.reshape(-1, 1),
                 (1 - np.exp(-t)).reshape(-1, 1)], tol=1e-7)
    # negative time: response is zero before t=0
    tn = np.arange(-1, 1.01, 0.5)
    check('step_negative_t', 'step', [G, tn.reshape(1, -1)],
          np.where(tn < 0, 0, 1 - np.exp(-np.maximum(tn, 0))
                   ).reshape(-1, 1), tol=1e-9)
    # discrete-time responses follow the difference equation
    for _ in range(10):
        a = rng.uniform(-0.9, 0.9)
        b = rng.uniform(-2, 2)
        Ts = float(rng.choice([0.1, 0.25, 0.5]))
        G = mk_tf([b], [1, -a], Ts)
        tt = np.arange(8) * Ts
        h = np.concatenate([[0.0], b * a ** np.arange(7)])
        y = np.cumsum(h)
        check_multi('dt_step', 'step', [G, tt.reshape(1, -1)],
                    [y.reshape(-1, 1), tt.reshape(-1, 1)], tol=1e-9)
        check_multi('dt_impulse', 'impulse', [G, tt.reshape(1, -1)],
                    [h.reshape(-1, 1), tt.reshape(-1, 1)], tol=1e-9)
        u = rng.normal(size=8)
        _, y = signal.dlsim(([b], [1, -a], Ts), u)
        check('dt_lsim', 'lsim',
              [G, u.reshape(-1, 1), tt.reshape(-1, 1)],
              y, tol=1e-9)
        Gs = mk_ss([[a]], [[1]], [[b]], [[0]], Ts)
        x0 = rng.normal()
        yref = b * x0 * a ** np.arange(8)
        check_multi('dt_initial', 'initial',
                    [Gs, sc(x0), tt.reshape(1, -1)],
                    [yref.reshape(-1, 1), tt.reshape(-1, 1),
                     (x0 * a ** np.arange(8)).reshape(-1, 1)],
                    tol=1e-9)
        # default discrete step samples at Ts
        try:
            y, tt2 = call('step', [G], nout=2)
            tt2 = np.asarray(tt2, float).ravel()
            ok = tt2.size > 2 and np.allclose(np.diff(tt2), Ts,
                                              atol=1e-9)
            record('dt_step_default_grid', 1, 0 if ok else 1,
                   f"dt default dt={np.diff(tt2)[:2]} Ts={Ts}")
        except Exception as e:  # noqa: BLE001
            record('dt_step_default_grid', 1, 1, f"ERR {e}")
    # gensig
    for typ in ['sin', 'square', 'pulse']:
        period, dur, ts_ = 4.0, 10.0, 0.3
        tt = np.arange(0, dur + 1e-9, ts_)
        if typ == 'sin':
            uref = np.sin(2 * np.pi * tt / period)
        elif typ == 'square':
            uref = np.where(np.mod(tt, period) < period / 2, 1.0, -1.0)
        else:
            uref = np.where(np.abs(np.mod(tt, period)) < 1e-9
                            , 1.0, 0.0)
            tt = np.arange(0, dur + 1e-9, 0.1)
            uref = np.where(np.abs(np.mod(tt, period)) < 1e-9,
                            1.0, 0.0)
            ts_ = 0.1
        check_multi(f'gensig_{typ}', 'gensig',
                    [typ, sc(period), sc(dur), sc(ts_)],
                    [uref.reshape(-1, 1), tt.reshape(-1, 1)], tol=1e-9)


def sec_stepinfo(rng):
    # analytic second-order underdamped + first-order references
    cases = [(1.0, 0.1), (1.0, 0.2), (2.0, 0.5), (0.5, 0.7),
             (1.5, 0.05)]
    for wn, zeta in cases:
        G = mk_tf([wn ** 2], [1, 2 * zeta * wn, wn ** 2])
        wd = wn * math.sqrt(1 - zeta ** 2)

        def y(tt):
            return 1 - np.exp(-zeta * wn * tt) / math.sqrt(1 - zeta ** 2) \
                * np.sin(wd * tt + math.acos(zeta))
        def first_cross(level):
            grid = np.linspace(0, 10 / wn, 20001)
            idx = np.where(y(grid) >= level)[0][0]
            return brentq(lambda s: y(s) - level,
                          grid[idx - 1], grid[idx])
        rise = first_cross(0.9) - first_cross(0.1)
        ts_grid = np.linspace(0, 30 / (zeta * wn), 300001)
        over = np.abs(y(ts_grid) - 1) > 0.02
        settling = ts_grid[np.where(over)[0][-1]]
        peak = 1 + math.exp(-math.pi * zeta / math.sqrt(1 - zeta ** 2))
        refs = {'RiseTime': rise, 'SettlingTime': settling,
                'Overshoot': 100 * (peak - 1), 'Undershoot': 0.0,
                'Peak': peak, 'PeakTime': math.pi / wd,
                'SteadyState': 1.0}
        tols = {'RiseTime': 0.02, 'SettlingTime': 0.05,
                'Overshoot': 0.05, 'Undershoot': 1e-6, 'Peak': 1e-3,
                'PeakTime': 0.05, 'SteadyState': 1e-9}
        try:
            s = call('stepinfo', [G])
            bad, detail = 0, ""
            for f, ref in refs.items():
                got = float(np.asarray(field(s, f), float).ravel()[0])
                if abs(got - ref) > tols[f]:
                    bad += 1
                    detail = f"{f} got {got} ref {ref}"
            record('stepinfo_2nd', len(refs), bad, detail)
        except Exception as e:  # noqa: BLE001
            record('stepinfo_2nd', len(refs), len(refs), f"ERR {e}")
    # first order: Peak = steady state, PeakTime = Inf (no peak)
    try:
        s = call('stepinfo', [mk_tf([1], [1, 1])])
        refs = {'RiseTime': math.log(9), 'SettlingTime': -math.log(0.02),
                'Overshoot': 0.0, 'Peak': 1.0, 'PeakTime': np.inf,
                'SteadyState': 1.0}
        bad, detail = 0, ""
        for f, ref in refs.items():
            got = float(np.asarray(field(s, f), float).ravel()[0])
            ok = (got == ref) if np.isinf(ref) else abs(got - ref) < 0.02
            if f == 'Peak':
                ok = abs(got - ref) < 1e-6
            if not ok:
                bad += 1
                detail = f"{f} got {got} ref {ref}"
        record('stepinfo_1st', len(refs), bad, detail)
    except Exception as e:  # noqa: BLE001
        record('stepinfo_1st', 6, 6, f"ERR {e}")
    # stepinfo(y,t,yfinal) documented three-argument form
    check_src('stepinfo_y_t_yfinal',
              "s=stepinfo([0 0.5 0.9 1],0:1:3,1); x=s.Peak;"
              "y=s.SteadyState;",
              {'x': [[1.0]], 'y': [[1.0]]})
    # lsiminfo fields on a known trace
    try:
        t = np.arange(0, 5.01, 0.5)
        y = 1 - np.exp(-t)
        s = call('lsiminfo', [y.reshape(-1, 1), t.reshape(-1, 1)])
        bad = 0
        bad += abs(float(np.asarray(field(s, 'Max'), float)
                         .ravel()[0]) - y.max()) > 1e-9
        bad += abs(float(np.asarray(field(s, 'Min'), float)
                         .ravel()[0]) - 0.0) > 1e-9
        record('lsiminfo', 2, int(bad), "")
    except Exception as e:  # noqa: BLE001
        record('lsiminfo', 2, 2, f"ERR {e}")


def margin_ref(num, den, z, p, k):
    """Gain/phase margins from factor formulas, dense scan + brent.

    Multiple crossovers: smallest gain margin and smallest phase
    margin win (documented margin behaviour).
    """
    w = np.logspace(-6, 6, 60001)
    mag = np.abs(resp(num, den, w))
    ph = phase_unwrapped(z, p, k, w)
    Gm, Wcg = np.inf, np.nan
    for m in range(0, 4):
        f = ph - (-180.0 - 360.0 * m)
        idx = np.where(np.diff(np.sign(f)) != 0)[0]
        for i in idx:
            wc = brentq(lambda s, m=m: phase_unwrapped(
                z, p, k, np.array([s]))[0] + 180 + 360 * m,
                w[i], w[i + 1], xtol=1e-12)
            gm = 1.0 / abs(resp(num, den, np.array([wc]))[0])
            if gm < Gm:
                Gm, Wcg = gm, wc
    Pm, Wcp = np.inf, np.nan
    g = np.log10(mag)
    idx = np.where(np.diff(np.sign(g)) != 0)[0]
    for i in idx:
        wc = brentq(lambda s: math.log10(
            abs(resp(num, den, np.array([s]))[0])),
            w[i], w[i + 1], xtol=1e-12)
        pm = 180 + phase_unwrapped(z, p, k, np.array([wc]))[0]
        if pm < Pm:
            Pm, Wcp = pm, wc
    return Gm, Pm, Wcg, Wcp


def sec_freq(rng):
    w = np.logspace(-2, 2, 25)
    for _ in range(12):
        z, p, k, num, den = rand_sys(
            rng, gain=float(rng.uniform(0.3, 4.0)))
        G = mk_tf(num, den)
        r = resp(num, den, w)
        check_multi('bode', 'bode', [G, w.reshape(1, -1)],
                    [np.abs(r).reshape(-1, 1),
                     phase_unwrapped(z, p, k, w).reshape(-1, 1),
                     w.reshape(-1, 1)], tol=1e-6)
        check_multi('nyquist', 'nyquist', [G, w.reshape(1, -1)],
                    [r.real.reshape(-1, 1), r.imag.reshape(-1, 1),
                     w.reshape(-1, 1)], tol=1e-9)
        check_multi('nichols', 'nichols', [G, w.reshape(1, -1)],
                    [(20 * np.log10(np.abs(r))).reshape(-1, 1),
                     phase_unwrapped(z, p, k, w).reshape(-1, 1),
                     w.reshape(-1, 1)], tol=1e-6)
        check_multi('sigma_siso', 'sigma', [G, w.reshape(1, -1)],
                    [np.abs(r).reshape(-1, 1), w.reshape(-1, 1)],
                    tol=1e-9)
        check('freqresp', 'freqresp', [G, w.reshape(1, -1)],
              r.reshape(-1, 1), tol=1e-9)
        s0 = complex(rng.normal(), rng.normal())
        check('evalfr', 'evalfr', [G, np.array([[s0]])],
              [[np.polyval(num, s0) / np.polyval(den, s0)]],
              tol=1e-9)
        # margins (skip no-crossover frequency conventions: compare
        # Gm/Pm always, Wcg/Wcp only when finite in the reference)
        Gm, Pm, Wcg, Wcp = margin_ref(num, den, z, p, k)
        try:
            gm, pm, wcg, wcp = [float(np.asarray(v, float).ravel()[0])
                                for v in call('margin', [G], nout=4)]
            bad, detail = 0, ""
            for got, ref, tol in [(gm, Gm, 1e-4), (pm, Pm, 0.01)]:
                ok = (got == ref) if np.isinf(ref) else \
                    abs(got - ref) < tol * max(1, abs(ref))
                bad += 0 if ok else 1
                if not ok:
                    detail = f"margin got {got} ref {ref}"
            n = 2
            for got, ref in [(wcg, Wcg), (wcp, Wcp)]:
                if np.isfinite(ref):
                    n += 1
                    if abs(got - ref) > 1e-4 * max(1, ref):
                        bad += 1
                        detail = f"margin w got {got} ref {ref}"
            record('margin', n, bad, detail)
        except Exception as e:  # noqa: BLE001
            record('margin', 2, 2, f"ERR {e}")
        # allmargin delay margin = Pm(rad)/Wcp at the worst crossover
        try:
            s = call('allmargin', [G])
            bad, detail, n = 0, "", 0
            if np.isfinite(Pm) and np.isfinite(Wcp) and 0 < Pm < 180:
                n += 1
                dm = float(np.asarray(field(s, 'DelayMargin'), float)
                           .ravel()[0])
                ref = math.radians(Pm) / Wcp
                if abs(dm - ref) > 1e-3 * max(1, abs(ref)):
                    bad += 1
                    detail = f"DelayMargin got {dm} ref {ref}"
            record('allmargin', max(n, 1), bad, detail)
        except Exception as e:  # noqa: BLE001
            record('allmargin', 1, 1, f"ERR {e}")
    # evalfr at infinity: strictly proper -> 0, biproper -> ratio
    check('evalfr_inf', 'evalfr', [mk_tf([1], [1, 1]),
                                   np.array([[np.inf]])], [[0.0]])
    check('evalfr_inf_biproper', 'evalfr',
          [mk_tf([2, 1], [1, 1]), np.array([[np.inf]])], [[2.0]])
    # getPeakGain / bandwidth analytic cases
    for zeta in [0.1, 0.3, 0.6]:
        wn = 1.7
        G = mk_tf([wn ** 2], [1, 2 * zeta * wn, wn ** 2])
        peak = 1 / (2 * zeta * math.sqrt(1 - zeta ** 2))
        wpeak = wn * math.sqrt(1 - 2 * zeta ** 2)
        check_multi('getPeakGain', 'getPeakGain', [G],
                    [[[peak]], [[wpeak]]], tol=1e-5)
        # bandwidth: |G(jw)| = dc/sqrt(2)
        f = lambda s: abs(resp([wn ** 2],
                               [1, 2 * zeta * wn, wn ** 2],
                               np.array([s]))[0]) - 1 / math.sqrt(2)
        bw = brentq(f, wpeak, 50)
        check('bandwidth', 'bandwidth', [G], [[bw]], tol=1e-4)
    check('bandwidth_1st', 'bandwidth', [mk_tf([3], [1, 2])],
          [[2.0]], tol=1e-6)
    # bandwidth with dB drop argument: -6 dB of 1/(s+1) at sqrt(3)
    check('bandwidth_db_arg', 'bandwidth',
          [mk_tf([1], [1, 1]), sc(-6)], [[math.sqrt(3)]], tol=1e-5)
    # getPeakGain restricted range excludes the dc peak of 1/(s+1)
    check_multi('getPeakGain_range', 'getPeakGain',
                [mk_tf([1], [1, 1]), np.array([[0.5, 10.0]])],
                [[[1 / math.sqrt(1.25)]], [[0.5]]], tol=1e-5)
    # discrete frequency response uses z = exp(jwTs)
    for _ in range(8):
        a = rng.uniform(-0.9, 0.9)
        b = rng.uniform(0.5, 2)
        Ts = float(rng.choice([0.1, 0.5]))
        G = mk_tf([b], [1, -a], Ts)
        zz = np.exp(1j * w * Ts)
        r = b / (zz - a)
        check_multi('dt_bode', 'bode', [G, w.reshape(1, -1)],
                    [np.abs(r).reshape(-1, 1),
                     np.degrees(np.angle(r)).reshape(-1, 1),
                     w.reshape(-1, 1)], tol=1e-6)
        check('dt_freqresp', 'freqresp', [G, w.reshape(1, -1)],
              r.reshape(-1, 1), tol=1e-9)
        # discrete bandwidth/getPeakGain stay finite and correct:
        # peak of b/(z-a) on unit circle at z=sign(a) side
        peak = abs(b) / (1 - abs(a)) if a >= 0 else abs(b) / (1 + a)
        # a<0: max at z=-1 gives |b|/| -1-a| = |b|/(1+a)... a in (-1,0)
        check('dt_getPeakGain', 'getPeakGain', [G], [[peak]],
              tol=1e-4)
        # discrete margin: gain crossover on z = exp(jwTs)
        if abs(b) > abs(1 - a) and b > 0:
            # |b/(e^{jth}-a)| = 1 -> cos(th) = (1+a^2-b^2)/(2a) if a!=0
            if abs(a) > 1e-6:
                cth = (1 + a * a - b * b) / (2 * a)
                if -1 < cth < 1:
                    th = math.acos(cth)
                    r_c = b / (np.exp(1j * th) - a)
                    pm_ref = 180 + math.degrees(np.angle(r_c))
                    check_multi('dt_margin', 'margin', [G],
                                [[[np.inf]], [[pm_ref]],
                                 [[np.nan]], [[th / Ts]]], tol=1e-4)
        # discrete bandwidth relative to dc gain
        dc = b / (1 - a)
        if a > 0 and b > 0:
            # |b/(e^{jth}-a)| = dc/sqrt(2)
            target = abs(dc) / math.sqrt(2)
            cth = (1 + a * a - (b / target) ** 2) / (2 * a)
            if -1 < cth < 1:
                check('dt_bandwidth', 'bandwidth', [G],
                      [[math.acos(cth) / Ts]], tol=1e-4)
    # rlocus at specified gains: roots of den + k*num
    for _ in range(8):
        z, p, k, num, den = rand_sys(rng, order=3)
        G = mk_tf(num, den)
        gains = np.array([0.0, 0.5, 2.0, 10.0])
        try:
            r, kk = call('rlocus', [G, gains.reshape(1, -1)], nout=2)
            r = np.asarray(r, complex)
            bad, detail = 0, ""
            if r.shape != (3, 4):
                bad, detail = 12, f"rlocus shape {r.shape}"
            else:
                for j, g in enumerate(gains):
                    ref = sort_c(np.roots(np.polyadd(
                        den, g * np.concatenate(
                            [np.zeros(len(den) - len(num)), num]))))
                    b, d = _bad_count(sort_c(r[:, j]), ref, 1e-6)
                    bad += b
                    detail = d if b else detail
            record('rlocus_k', 12, bad, detail)
        except Exception as e:  # noqa: BLE001
            record('rlocus_k', 12, 12, f"ERR {e}")
    # pzmap outputs
    for _ in range(6):
        z, p, k, num, den = rand_sys(rng)
        try:
            pp, zz = call('pzmap', [mk_tf(num, den)], nout=2)
            bad, _ = _bad_count(sort_c(pp), sort_c(p), 1e-6)
            b2, _ = _bad_count(sort_c(zz), sort_c(z), 1e-6)
            record('pzmap', p.size + max(z.size, 1), bad + b2, "")
        except Exception as e:  # noqa: BLE001
            record('pzmap', p.size + max(z.size, 1),
                   p.size + max(z.size, 1), f"ERR {e}")
    # MIMO sigma: singular values of diag system
    Gm = mk_ss(np.diag([-1.0, -2.0]), np.eye(2), np.eye(2),
               np.zeros((2, 2)))
    wv = np.array([0.1, 1.0, 10.0])
    sv = np.array([[1 / math.sqrt(1 + s ** 2),
                    1 / math.sqrt(4 + s ** 2)] for s in wv])
    check('sigma_mimo', 'sigma', [Gm, wv.reshape(1, -1)], sv,
          tol=1e-9)
    # sparse-frequency bode phase stays unwrapped (continuous
    # from low frequency), margin Pm is 180+phase_unwrapped
    for num, den in [([1], [1, 1, 1, 1, 1]), ([1], [1, 4, 6, 4, 1]),
                     ([1], [1, 3, 3, 1])]:
        pp = np.roots(den)
        wv = np.array([0.1, 1.0, 10.0, 100.0])
        try:
            mag, ph, _ = call('bode', [mk_tf(num, den),
                                       wv.reshape(1, -1)], nout=3)
            bad, detail = _bad_count(
                ph, phase_unwrapped([], pp, 1.0, wv).reshape(-1, 1),
                1e-6)
            record('bode_sparse_phase', 4, bad, detail)
        except Exception as e:  # noqa: BLE001
            record('bode_sparse_phase', 4, 4, f"ERR {e}")
    for num, den in [([1], [1, 1, 1, 1]), ([10], [1, 1, 1, 1]),
                     ([10], [1, 3, 3, 1])]:
        pp = np.roots(den)
        Gm, Pm, Wcg, Wcp = margin_ref(np.array(num, float),
                                      np.array(den, float),
                                      np.array([]), pp, num[0])
        try:
            gm, pm, wcg, wcp = [float(np.asarray(v, float).ravel()[0])
                                for v in call('margin',
                                              [mk_tf(num, den)],
                                              nout=4)]
            bad = int(abs(pm - Pm) > 0.01)
            bad += int(abs(wcp - Wcp) > 1e-4)
            record('margin_phase_wrap', 2, bad,
                   f"Pm got {pm} ref {Pm}")
        except Exception as e:  # noqa: BLE001
            record('margin_phase_wrap', 2, 2, f"ERR {e}")
    check('mag2db', 'mag2db', [np.array([[1.0, 10.0, 0.1]])],
          [[0.0, 20.0, -20.0]], tol=1e-12)
    check('db2mag', 'db2mag', [np.array([[0.0, 20.0, -20.0]])],
          [[1.0, 10.0, 0.1]], tol=1e-12)


def sec_discretize(rng):
    for _ in range(10):
        z, p, k, num, den = rand_sys(rng, order=int(rng.integers(1, 4)))
        G = mk_tf(num, den)
        Ts = float(rng.choice([0.05, 0.1, 0.2]))
        for method, smethod in [('zoh', 'zoh'), ('foh', 'foh'),
                                ('impulse', 'impulse'),
                                ('tustin', 'bilinear')]:
            nd, dd, _ = signal.cont2discrete((num, den), Ts,
                                             method=smethod)
            check_numden(f'c2d_{method}',
                         lambda m=method: call(
                             'c2d', [G, sc(Ts), m]),
                         nd.ravel(), dd, tol=1e-8)
        check_numden('c2d_default', lambda: call('c2d', [G, sc(Ts)]),
                     *signal.cont2discrete((num, den), Ts,
                                           method='zoh')[:2],
                     tol=1e-8)
        # matched pole-zero: poles/zeros map exp, dc gain matched
        zd = np.concatenate([np.exp(z * Ts),
                             -np.ones(len(p) - len(z))])
        pd = np.exp(p * Ts)
        nd0, dd0 = signal.zpk2tf(zd, pd, 1.0)
        kd = (np.polyval(num, 0) / np.polyval(den, 0)) / \
            (np.polyval(nd0, 1) / np.polyval(dd0, 1))
        check_numden('c2d_matched',
                     lambda: call('c2d', [G, sc(Ts), 'matched']),
                     kd * nd0, dd0, tol=1e-7)
        # prewarp at w0: s = c (z-1)/(z+1), c = w0/tan(w0 Ts/2)
        w0 = 1.3
        c = w0 / math.tan(w0 * Ts / 2)
        # substitute via polynomial composition
        def subst(poly, n):
            # poly(s) with s = c(z-1)/(z+1), times (z+1)^n
            poly = np.concatenate([np.zeros(n + 1 - len(poly)), poly])
            acc = np.zeros(n + 1)
            for i, coef in enumerate(poly):
                power = n - i
                term = np.poly1d([1, -1]) ** power * \
                    np.poly1d([1, 1]) ** i
                acc = np.polyadd(acc, coef * c ** power *
                                 term.coeffs)
            return acc
        check_numden('c2d_prewarp',
                     lambda: call('c2d', [G, sc(Ts), 'prewarp', sc(w0)]),
                     subst(num, len(den) - 1),
                     subst(den, len(den) - 1), tol=1e-7)
        # d2c tustin inverse and zoh inverse (poles log)
        Gd = call('c2d', [G, sc(Ts), 'tustin'])
        check_numden('d2c_tustin',
                     lambda: call('d2c', [Gd, 'tustin']),
                     num, den, tol=1e-6)
        Gz = call('c2d', [G, sc(Ts), 'zoh'])
        check_numden('d2c_zoh', lambda: call('d2c', [Gz, 'zoh']),
                     num, den, tol=1e-6)
        # d2d resample tustin round trip through continuous
        check_numden('d2d_tustin',
                     lambda: call('d2d', [Gd, sc(2 * Ts), 'tustin']),
                     *signal.cont2discrete((num, den), 2 * Ts,
                                           method='bilinear')[:2],
                     tol=1e-6)
    # c2d with options object (documented form)
    check_src('c2d_options_form',
              "G=tf([1],[1 1]);"
              "Gd=c2d(G,0.1,c2dOptions('Method','tustin'));"
              "[n,d]=tfdata(Gd,'v');",
              {'n': [[0.0476190476, 0.0476190476]],
               'd': [[1, -0.9047619048]]}, tol=1e-8)
    check_src('step_options_form',
              "G=tf([1],[1 1]);"
              "[y,t]=step(G,0:0.5:1,"
              "stepDataOptions('StepAmplitude',2));",
              {'y': [[0.0], [0.7869386806], [1.2642411177]]},
              tol=1e-8)


def sec_design(rng):
    for _ in range(10):
        n = int(rng.integers(2, 4))
        A = rng.normal(size=(n, n))
        B = rng.normal(size=(n, 1))
        poles = rand_poles(rng, n)
        # place / acker: SISO gain is unique
        Kref = signal.place_poles(A, B, poles).gain_matrix
        check('place', 'place',
              [A, B, poles.reshape(1, -1)], Kref, tol=1e-6)
        check('acker', 'acker',
              [A, B, poles.reshape(1, -1)], Kref, tol=1e-6)
        C = rng.normal(size=(1, n))
        check('ctrb', 'ctrb', [A, B],
              np.hstack([np.linalg.matrix_power(A, i) @ B
                         for i in range(n)]), tol=1e-9)
        check('obsv', 'obsv', [A, C],
              np.vstack([C @ np.linalg.matrix_power(A, i)
                         for i in range(n)]), tol=1e-9)
        # lqr / care
        Q = np.eye(n)
        R = np.array([[1.7]])
        S = solve_continuous_are(A, B, Q, R)
        K = np.linalg.solve(R, B.T @ S)
        e = sort_c(np.linalg.eigvals(A - B @ K))
        check_multi('lqr', 'lqr', [A, B, Q, R], [K, S], tol=1e-7)
        try:
            got_e = call('lqr', [A, B, Q, R], nout=3)[2]
            bad, _ = _bad_count(sort_c(got_e), e, 1e-7)
            record('lqr_eig', n, bad, "")
        except Exception as ex:  # noqa: BLE001
            record('lqr_eig', n, n, f"ERR {ex}")
        check('care', 'care', [A, B, Q, R], S, tol=1e-7)
        # lyap / Sylvester
        Qm = rng.normal(size=(n, n))
        Qm = Qm @ Qm.T + np.eye(n)
        As = A - (np.max(np.real(np.linalg.eigvals(A))) + 1) * np.eye(n)
        check('lyap', 'lyap', [As, Qm],
              solve_lyapunov(As, -Qm), tol=1e-8)
        check('lyap_sylvester', 'lyap', [As, As.T, Qm],
              solve_lyapunov(As, -Qm) if False else
              _sylvester(As, As.T, -Qm), tol=1e-8)
        # gram / hsvd
        G = mk_ss(As, B, C, np.zeros((1, 1)))
        Wc = solve_lyapunov(As, -B @ B.T)
        Wo = solve_lyapunov(As.T, -C.T @ C)
        check('gram_c', 'gram', [G, 'c'], Wc, tol=1e-8)
        check('gram_o', 'gram', [G, 'o'], Wo, tol=1e-8)
        hsv = np.sqrt(np.sort(np.real(np.linalg.eigvals(Wc @ Wo)))[::-1])
        check('hsvd', 'hsvd', [G], hsv.reshape(-1, 1), tol=1e-7)
        # balreal invariants: dcgain, poles, gram diagonal equal
        try:
            Gb = call('balreal', [G])
            Ab, Bb, Cb, Db = [np.asarray(v, float) for v in
                              call('ssdata', [Gb], nout=4)]
            Wcb = solve_lyapunov(Ab, -Bb @ Bb.T)
            Wob = solve_lyapunov(Ab.T, -Cb.T @ Cb)
            bad = int(not np.allclose(np.diag(Wcb), np.diag(Wob),
                                      atol=1e-6))
            bad += int(not np.allclose(
                sort_c(np.linalg.eigvals(Ab)),
                sort_c(np.linalg.eigvals(As)), atol=1e-6))
            record('balreal_invariant', 2, bad, "")
        except Exception as e:  # noqa: BLE001
            record('balreal_invariant', 2, 2, f"ERR {e}")
    # discrete design
    for _ in range(8):
        n = 2
        A = rng.normal(size=(n, n)) * 0.5
        B = rng.normal(size=(n, 1))
        Q, R = np.eye(n), np.array([[1.3]])
        S = solve_discrete_are(A, B, Q, R)
        K = np.linalg.solve(R + B.T @ S @ B, B.T @ S @ A)
        e = sort_c(np.linalg.eigvals(A - B @ K))
        check_multi('dlqr', 'dlqr', [A, B, Q, R], [K, S], tol=1e-7)
        try:
            got_e = call('dlqr', [A, B, Q, R], nout=3)[2]
            bad, _ = _bad_count(sort_c(got_e), e, 1e-7)
            record('dlqr_eig', n, bad, "")
        except Exception as ex:  # noqa: BLE001
            record('dlqr_eig', n, n, f"ERR {ex}")
        check('dare', 'dare', [A, B, Q, R], S, tol=1e-7)
        Qm = np.eye(n)
        check('dlyap', 'dlyap', [A, Qm],
              solve_discrete_lyapunov(A, Qm), tol=1e-8)
    # lqr(sys,Q,R) documented system form
    check_src('lqr_sys_form',
              "[K,S,e]=lqr(ss(-1,1,1,0),1,1);",
              {'K': [[math.sqrt(2) - 1]], 'S': [[math.sqrt(2) - 1]],
               'e': [[-math.sqrt(2)]]}, tol=1e-9)
    check_src('lqg_sys_form',
              "K=lqg(ss(-1,1,1,0),[1 0;0 1],[1 0;0 1]);"
              "x=dcgain(K);",
              {'x': [[-0.0938363214]]}, tol=1e-6)
    # kalman(sys,Qn,Rn) estimator: L from dual CARE, kest transfer
    # A=-1,B=C=1,Qn=Rn=1: P=sqrt2-1, L=P, kest: xhat' = -(1+L)xhat
    # + L y + u  ->  [u;y] -> xhat ; check L and P outputs
    check_src('kalman_sys_form',
              "[kest,L,P]=kalman(ss(-1,1,1,0),1,1);",
              {'L': [[math.sqrt(2) - 1]], 'P': [[math.sqrt(2) - 1]]},
              tol=1e-9)
    # estim(sys,L): estimator with inputs [u;y], output xhat
    check_src('estim_sys_form',
              "est=estim(ss(-1,1,1,0),0.5); [a,b,c,d]=ssdata(est);",
              {'a': [[-1.5]], 'b': [[1.0, 0.5]], 'c': [[1.0]],
               'd': [[0.0, 0.0]]}, tol=1e-9)
    # reg(sys,K,L): regulator u = -K xhat, input y
    check_src('reg_sys_form',
              "r=reg(ss(-1,1,1,0),0.4,0.5); [a,b,c,d]=ssdata(r);",
              {'a': [[-1.9]], 'b': [[0.5]], 'c': [[-0.4]],
               'd': [[0.0]]}, tol=1e-9)
    # augstate: outputs [y; x]
    check_src('augstate_form',
              "Ga=augstate(ss(-1,1,1,0)); [a,b,c,d]=ssdata(Ga);",
              {'c': [[1.0], [1.0]], 'd': [[0.0], [0.0]]}, tol=1e-12)
    # lqry / lqi / lqe scalar closed forms
    check_src('lqry_form', "[K,S,e]=lqry(ss(-1,1,1,0),1,1);",
              {'K': [[math.sqrt(2) - 1]]}, tol=1e-9)
    check_src('lqe_form', "[L,P,e]=lqe([-1],[1],[1],1,1);",
              {'L': [[math.sqrt(2) - 1]], 'P': [[math.sqrt(2) - 1]]},
              tol=1e-9)
    # damp / esort / dsort
    for _ in range(8):
        p = rand_poles(rng, 3)
        wn_ref = np.abs(p).reshape(-1, 1)
        zeta_ref = (-p.real / np.abs(p)).reshape(-1, 1)
        try:
            wn, zeta, pp = call('damp', [p.reshape(-1, 1)], nout=3)
            order = np.argsort(np.abs(p), kind='stable')
            bad, _ = _bad_count(wn, wn_ref[order], 1e-9)
            b2, _ = _bad_count(zeta, zeta_ref[order], 1e-9)
            record('damp_poles', 6, bad + b2, f"damp {wn} {zeta}")
        except Exception as e:  # noqa: BLE001
            record('damp_poles', 6, 6, f"ERR {e}")
        check('esort', 'esort', [p.reshape(-1, 1)],
              p[np.argsort(-p.real)].reshape(-1, 1), tol=1e-12)
        q = rng.uniform(-1, 1, 4) + 1j * rng.uniform(-1, 1, 4)
        check('dsort', 'dsort', [q.reshape(-1, 1)],
              q[np.argsort(-np.abs(q))].reshape(-1, 1), tol=1e-12)
    # pade coefficients closed form
    for N in [1, 2, 3]:
        T = 0.7
        # pade(T,N): num/den of exp(-Ts) approximant
        from math import factorial
        coef = [factorial(2 * N - j) * factorial(N) /
                (factorial(2 * N) * factorial(j) * factorial(N - j))
                * T ** j for j in range(N + 1)]
        den = coef[::-1]
        num = [c * (-1) ** (N - j) for j, c in enumerate(den)]
        # normalise leading den to 1 in reference comparison below
        check_multi(f'pade_{N}', 'pade', [sc(T), sc(N)],
                    [np.array(num).reshape(1, -1) / den[0],
                     np.array(den).reshape(1, -1) / den[0]], tol=1e-9)
    # hinfnorm / covar analytic
    for zeta in [0.1, 0.4, 0.8]:
        wn = 2.0
        G = mk_tf([wn ** 2], [1, 2 * zeta * wn, wn ** 2])
        peak = 1 / (2 * zeta * math.sqrt(1 - zeta ** 2)) \
            if zeta < 1 / math.sqrt(2) else 1.0
        check('hinfnorm', 'hinfnorm', [G], [[peak]], tol=1e-5)
    check('covar', 'covar', [mk_ss([[-1]], [[1]], [[1]], [[0]]),
                             sc(1)], [[0.5]], tol=1e-9)
    # tzero / stabsep / sminreal / xelim / freqsep invariants
    for _ in range(6):
        z, p, k, num, den = rand_sys(rng, order=3, nzero=1)
        G = mk_tf(num, den)
        check('tzero', 'tzero', [G], sort_c(z), tol=1e-6)
    check_src('stabsep_form',
              "[Gs,Gf]=stabsep(ss([-1 0;0 2],[1;1],[1 1],0));"
              "x=dcgain(Gs); y=pole(Gf);",
              {'x': [[1.0]], 'y': [[2.0]]}, tol=1e-9)
    check_src('sminreal_form',
              "G=sminreal(ss([-1 0;0 -2],[1;0],[1 0],0));"
              "o=order(G); x=dcgain(G);",
              {'o': [[1.0]], 'x': [[1.0]]}, tol=1e-9)
    check_src('freqsep_sum',
              "[G1,G2]=freqsep(tf([1],[1 3 2]),1.5);"
              "x=dcgain(G1)+dcgain(G2);",
              {'x': [[0.5]]}, tol=1e-9)
    # canon invariants
    for form in ['modal', 'companion']:
        try:
            Gc, T = call('canon', [mk_tf([1], [1, 3, 2]), form],
                         nout=2)
            bad = int(abs(float(np.asarray(
                call('dcgain', [Gc]), float).ravel()[0]) - 0.5) > 1e-9)
            record(f'canon_{form}', 1, bad, "")
        except Exception as e:  # noqa: BLE001
            record(f'canon_{form}', 1, 1, f"ERR {e}")
    # pidtune contract: returns a pid object; PID type has Kd ~= 0
    # only if the plant needs none -- here a double lag needs D
    try:
        C = call('pidtune', [mk_tf([1], [1, 2, 1]), 'PID'])
        kp, ki, kd, tf_ = [float(np.asarray(v, float).ravel()[0])
                           for v in call('piddata', [C], nout=4)]
        bad = int(not (np.isfinite([kp, ki, kd]).all() and kd != 0))
        record('pidtune_pid_object', 1, bad,
               f"pidtune kp={kp} ki={ki} kd={kd}")
    except Exception as e:  # noqa: BLE001
        record('pidtune_pid_object', 1, 1, f"ERR {e}")


def _sylvester(A, B, C):
    from scipy.linalg import solve_sylvester
    return solve_sylvester(A, B, C)


def sec_new_names(rng):
    """Documented names absent before ext_fuzz330."""
    # filt(num,den,Ts): coefficients in z^-1
    for _ in range(8):
        num = rng.normal(size=int(rng.integers(1, 4)))
        den = rng.normal(size=int(rng.integers(1, 4)))
        den[0] = 1.0
        Ts = float(rng.choice([0.1, 0.5]))
        L = max(num.size, den.size)
        ref_num = np.concatenate([num, np.zeros(L - num.size)])
        ref_den = np.concatenate([den, np.zeros(L - den.size)])
        check_numden('filt_coeffs',
                     lambda: call('filt',
                                  [num.reshape(1, -1),
                                   den.reshape(1, -1), sc(Ts)]),
                     ref_num, ref_den, tol=1e-12)
        check('filt_dcgain', 'dcgain',
              [call('filt', [num.reshape(1, -1), den.reshape(1, -1),
                             sc(Ts)])]
              if 'filt' in mr.BUILTINS else
              [mk_tf([1], [1])],
              [[num.sum() / den.sum()]], tol=1e-9) \
            if 'filt' in mr.BUILTINS else \
            record('filt_dcgain', 1, 1, "filt undefined")
    # getGainCrossover: frequencies where |G| = gain (default 1)
    for _ in range(8):
        z, p, k, num, den = rand_sys(rng, gain=float(
            rng.uniform(2, 8)))
        G = mk_tf(num, den)
        w = np.logspace(-6, 6, 60001)
        g = np.log10(np.abs(resp(num, den, w)))
        idx = np.where(np.diff(np.sign(g)) != 0)[0]
        refs = []
        for i in idx:
            refs.append(brentq(
                lambda s: math.log10(abs(resp(num, den,
                                              np.array([s]))[0])),
                w[i], w[i + 1], xtol=1e-12))
        check('getGainCrossover', 'getGainCrossover', [G],
              np.array(refs).reshape(-1, 1), tol=1e-5)
        gain = 0.5
        g2 = np.log10(np.abs(resp(num, den, w)) / gain)
        idx = np.where(np.diff(np.sign(g2)) != 0)[0]
        refs = [brentq(lambda s: math.log10(
            abs(resp(num, den, np.array([s]))[0]) / gain),
            w[i], w[i + 1], xtol=1e-12) for i in idx]
        check('getGainCrossover_gain', 'getGainCrossover',
              [G, sc(gain)], np.array(refs).reshape(-1, 1), tol=1e-5)
    # rss / drss: stable random ss of the requested shape
    for name, ts_ref in [('rss', 0.0), ('drss', 1.0)]:
        for n, p_, m_ in [(2, 1, 1), (3, 2, 1), (1, 1, 1)]:
            try:
                G = call(name, [sc(n), sc(p_), sc(m_)], seed=330)
                # contract checked on the struct itself: core
                # size/isstable on MIMO systems are catalogued
                # core defects counted in the mimo_* sections
                A = np.asarray(field(G, 'A'), float)
                B = np.asarray(field(G, 'B'), float)
                C = np.asarray(field(G, 'C'), float)
                D = np.asarray(field(G, 'D'), float)
                bad = 0
                bad += int(A.shape != (n, n) or B.shape != (n, m_)
                           or C.shape != (p_, n)
                           or D.shape != (p_, m_))
                ev = np.linalg.eigvals(A)
                bad += int(not (np.all(np.abs(ev) < 1) if name == 'drss'
                                else np.all(np.real(ev) < 0)))
                bad += int(float(np.asarray(call('order', [G]), float)
                                 .ravel()[0]) != n)
                bad += int(float(np.asarray(field(G, 'Ts'), float)
                                 .ravel()[0]) != ts_ref)
                record(name, 4, bad, f"{name} shape/stable/Ts")
            except Exception as e:  # noqa: BLE001
                record(name, 4, 4, f"ERR {e}")
    # prescale: same transfer, better conditioned A scaling
    for _ in range(6):
        A = np.diag([-100.0, -0.01]) + rng.normal(size=(2, 2)) * 0.1
        B = rng.normal(size=(2, 1))
        C = rng.normal(size=(1, 2))
        G = mk_ss(A, B, C, np.zeros((1, 1)))
        try:
            Gs = call('prescale', [G])
            bad = int(abs(float(np.asarray(call('dcgain', [Gs]),
                                           float).ravel()[0])
                          - float(np.asarray(call('dcgain', [G]),
                                             float).ravel()[0]))
                      > 1e-7)
            bad += int(not np.allclose(
                sort_c(call('pole', [Gs])), sort_c(call('pole', [G])),
                atol=1e-6))
            record('prescale', 2, bad, "")
        except Exception as e:  # noqa: BLE001
            record('prescale', 2, 2, f"ERR {e}")
    # normcov(sys,W): sqrt(trace(output covariance)), H2 norm
    for _ in range(6):
        n = 2
        M = rng.normal(size=(n, n))
        A = M - (np.max(np.real(np.linalg.eigvals(M))) + 1) * np.eye(n)
        B = rng.normal(size=(n, 1))
        C = rng.normal(size=(1, n))
        D = np.array([[rng.normal()]])
        W = np.array([[rng.uniform(0.5, 2)]])
        G = mk_ss(A, B, C, D)
        X = solve_lyapunov(A, -B @ W @ B.T)
        P = C @ X @ C.T + D @ W @ D.T
        h2 = math.sqrt(max(float(C @ X @ C.T), 0))
        check_multi('normcov', 'normcov', [G, W],
                    [[[math.sqrt(float(P))]], [[h2]]], tol=1e-8)
    # options objects: documented fields and defaults
    check_src('c2dOptions_fields',
              "o=c2dOptions('Method','tustin',"
              "'PrewarpFrequency',2); x=o.PrewarpFrequency;",
              {'x': [[2.0]]})
    check_src('stepDataOptions_fields',
              "o=stepDataOptions('StepAmplitude',2,'InputOffset',1);"
              "x=o.StepAmplitude; y=o.InputOffset;",
              {'x': [[2.0]], 'y': [[1.0]]})
    check_src('impulseDataOptions_fields',
              "o=impulseDataOptions('InputOffset',1);"
              "x=o.InputOffset;",
              {'x': [[1.0]]})


def sec_invalid(rng):
    G = mk_tf([1], [1, 1])
    cases = [
        ('tf', [np.array([[1.0]]), np.array([[0.0, 0.0]])]),
        ('tf', [np.array([[1.0, 2, 3]]), np.array([[1.0, 1]])]),  # improper is legal in MATLAB: placeholder removed below
        ('ss', [np.eye(2), np.ones((3, 1)), np.ones((1, 2)),
                np.zeros((1, 1))]),
        ('zpk', [np.array([[1.0]]), np.array([[-1.0]]), sc(np.inf)]),
        ('pid', [sc(1), sc(1), sc(1), sc(-1)]),
        ('step', [G, np.array([[2.0, 1.0, 0.0]])]),
        ('c2d', [G, sc(-0.1)]),
        ('c2d', [G, sc(0.1), 'nosuch']),
        ('d2c', [G, 'zoh']),                # G is continuous
        ('bode', [G, np.array([[-1.0, 1.0]])]),
        ('gensig', ['nosuch', sc(4), sc(10), sc(0.1)]),
        ('gensig', ['sin', sc(-4), sc(10), sc(0.1)]),
        ('minreal', [G, sc(-1)]),
        ('feedback', [G, mk_tf([1], [1, 1], 0.1)]),
        ('series', [G, mk_tf([1], [1, 1], 0.1)]),
        ('place', [np.diag([-1.0, -2.0]), np.zeros((2, 1)),
                   np.array([[-3.0, -4.0]])]),
        ('lqr', [np.array([[-1.0]]), np.array([[1.0]]),
                 np.array([[1.0]]), np.array([[-1.0]])]),
        ('margin', [np.array([[1.0]])]),
        ('dcgain', [np.array([[1.0]])]),
        ('pole', [np.array([[1.0]])]),
        ('lsim', [G, np.ones((3, 1)), np.arange(5.0).reshape(-1, 1)]),
        ('initial', [mk_ss([[-1]], [[1]], [[1]], [[0]]),
                     np.array([[1.0], [2.0]])]),
        ('pade', [sc(-1), sc(2)]),
        ('pade', [sc(1), sc(0)]),
        ('filt', [np.array([[1.0]]), np.array([[1.0]]), sc(-0.1)]),
        ('getGainCrossover', [G, sc(-1)]),
        ('rss', [sc(0)]),
        ('c2dOptions', ['Method', 'nosuch']),
        ('stepDataOptions', ['Nosuch', sc(1)]),
        ('normcov', [G, np.array([[-1.0]])]),
    ]
    # improper tf is documented-legal; drop that placeholder case
    cases = [c for i, c in enumerate(cases) if i != 1]
    for name, args in cases:
        check_invalid('invalid', name, args)


def main():
    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        sec_construct(rng)
        sec_pid(rng)
        sec_interconnect(rng)
        sec_time(rng)
        sec_stepinfo(rng)
        sec_freq(rng)
        sec_discretize(rng)
        sec_design(rng)
        sec_new_names(rng)
        sec_invalid(rng)
    tot = sum(v[0] for v in stats.values())
    bad = sum(v[1] for v in stats.values())
    for section in sorted(stats):
        n, b = stats[section]
        mark = '' if b == 0 else '  <--'
        print(f"{section:34s} {b:7d} / {n:7d}{mark}")
        for ex in examples[section]:
            if b:
                print(f"    {ex[:220]}")
    print(f"TOTAL {bad} / {tot}")
    print(f"builtins {len(mr.BUILTINS)}")


if __name__ == '__main__':
    main()
