#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 462 differential fuzzer: Sensor Fusion and Tracking core.

Three seeds (462462, 2718, 42).  References are independent
implementations of the documented MathWorks contracts (constvel /
constacc / constturn state layouts and documented examples,
cvmeas/cameas/ctmeas rectangular [x;y;z] and spherical
[az;el;r;rr] in degrees with the documented numeric examples,
trackingKF/EKF/UKF/CKF correct/residual/likelihood via the
standard Kalman / EKF / unscented-transform equations, and
init* detection initialisation with unmeasured covariance 100).
Jacobian references are central finite differences of the
reference transition/measurement functions.  Nothing here calls
the Taraz implementation; the Taraz side is driven only through
mr.run_source.
"""
import math
import sys

import numpy as np

import mr

SEEDS = (462462, 2718, 42)


# ---------- independent references ----------
def cv_ref(s, dt=1.0, w=None):
    s = np.asarray(s, float).copy()
    out = s.copy()
    out[0::2] += dt * s[1::2]
    if w is not None:
        w = np.asarray(w, float)
        out[0::2] += 0.5 * dt ** 2 * w
        out[1::2] += dt * w
    return out


def ca_ref(s, dt=1.0, w=None):
    s = np.asarray(s, float).copy()
    out = s.copy()
    out[0::3] += dt * s[1::3] + 0.5 * dt ** 2 * s[2::3]
    out[1::3] += dt * s[2::3]
    if w is not None:
        w = np.asarray(w, float)
        out[0::3] += dt ** 3 / 6 * w
        out[1::3] += 0.5 * dt ** 2 * w
        out[2::3] += dt * w
    return out


def ct_ref(s, dt=1.0, w=None):
    s = np.asarray(s, float).copy()
    out = s.copy()
    om = math.radians(s[4, 0])
    vx, vy = s[1, 0], s[3, 0]
    if abs(om) < 1e-14:
        out[0, 0] += dt * vx
        out[2, 0] += dt * vy
    else:
        out[0, 0] += (math.sin(om * dt) * vx
                      - (1 - math.cos(om * dt)) * vy) / om
        out[2, 0] += ((1 - math.cos(om * dt)) * vx
                      + math.sin(om * dt) * vy) / om
        out[1, 0] = math.cos(om * dt) * vx - math.sin(om * dt) * vy
        out[3, 0] = math.sin(om * dt) * vx + math.cos(om * dt) * vy
    if s.shape[0] == 7:
        out[5, 0] += dt * s[6, 0]
    if w is not None:
        w = np.asarray(w, float).ravel()
        out[0, 0] += 0.5 * dt ** 2 * w[0]
        out[1, 0] += dt * w[0]
        out[2, 0] += 0.5 * dt ** 2 * w[1]
        out[3, 0] += dt * w[1]
        out[4, 0] += dt * w[2]
        if s.shape[0] == 7:
            out[5, 0] += 0.5 * dt ** 2 * w[3]
            out[6, 0] += dt * w[3]
    return out


def pos_vel_ref(kind, s):
    s = np.asarray(s, float)
    p, v = np.zeros(3), np.zeros(3)
    if kind == "cv":
        d = s.shape[0] // 2
        p[:d], v[:d] = s[0::2, 0], s[1::2, 0]
    elif kind == "ca":
        d = s.shape[0] // 3
        p[:d], v[:d] = s[0::3, 0], s[1::3, 0]
    else:
        p[0], v[0], p[1], v[1] = s[0, 0], s[1, 0], s[2, 0], s[3, 0]
        if s.shape[0] == 7:
            p[2], v[2] = s[5, 0], s[6, 0]
    return p, v


def meas_ref(kind, s, frame="rectangular", origin=None,
             ovel=None, laxes=None, keep=None, hasvel=False,
             structured=False):
    p, v = pos_vel_ref(kind, s)
    origin = np.zeros(3) if origin is None else origin
    ovel = np.zeros(3) if ovel is None else ovel
    R = np.eye(3) if laxes is None else np.asarray(laxes).T
    pl, vl = R @ (p - origin), R @ (v - ovel)
    if frame == "rectangular":
        if structured and hasvel:
            return np.concatenate([pl, vl]).reshape(-1, 1)
        return pl.reshape(-1, 1)
    x, y, z = pl
    r = math.sqrt(x * x + y * y + z * z)
    az = math.degrees(math.atan2(y, x))
    el = math.degrees(math.asin(z / r)) if r else 0.0
    rr = float(pl @ vl) / r if r else 0.0
    full = np.array([az, el, r, rr])
    if keep is not None:
        full = full[keep]
    return full.reshape(-1, 1)


def fd_jac(fun, s):
    s = np.asarray(s, float)
    base = fun(s)
    J = np.zeros((base.size, s.shape[0]))
    for j in range(s.shape[0]):
        h = 1e-6 * max(1.0, abs(s[j, 0]))
        sp, sm = s.copy(), s.copy()
        sp[j, 0] += h
        sm[j, 0] -= h
        J[:, j] = (fun(sp).ravel() - fun(sm).ravel()) / (2 * h)
    return J


def correct_linear_ref(x, P, H, R, z):
    S = H @ P @ H.T + R
    K = P @ H.T @ np.linalg.inv(S)
    res = z - H @ x
    xn = x + K @ res
    I = np.eye(x.size)
    Pn = (I - K @ H) @ P @ (I - K @ H).T + K @ R @ K.T
    return xn, (Pn + Pn.T) / 2, res, S


def likelihood_ref(res, S):
    sign, logdet = np.linalg.slogdet(S)
    d2 = float(res @ np.linalg.solve(S, res))
    return math.exp(-0.5 * (d2 + logdet
                            + res.size * math.log(2 * math.pi)))


def ukf_correct_ref(x, P, meas_fun, R, z, alpha, beta, kappa):
    n = x.size
    lam = alpha ** 2 * (n + kappa) - n
    c = n + lam
    L = np.linalg.cholesky(c * P)
    sig = [x] + [x + L[:, j] for j in range(n)] + \
        [x - L[:, j] for j in range(n)]
    wm = np.full(2 * n + 1, 1.0 / (2 * c))
    wc = wm.copy()
    wm[0] = lam / c
    wc[0] = lam / c + (1 - alpha ** 2 + beta)
    Z = np.array([meas_fun(s.reshape(-1, 1)).ravel()
                  for s in sig]).T
    zp = Z @ wm
    dz = Z - zp[:, None]
    dx = np.array(sig).T - x[:, None]
    S = (dz * wc) @ dz.T + R
    Pxz = (dx * wc) @ dz.T
    K = Pxz @ np.linalg.inv(S)
    res = z - zp
    xn = x + K @ res
    Pn = P - K @ S @ K.T
    return xn, (Pn + Pn.T) / 2, res, S


def init_ref(meas, R, kind):
    meas = np.asarray(meas, float).ravel()
    d = meas.size
    if kind == "ct":
        state = np.array([meas[0], 0, meas[1], 0, 0], float)
        P = np.diag([R[0, 0], 100., R[1, 1], 100., 100.])
        P[0, 2] = P[2, 0] = R[0, 1]
        return state, P
    step = 2 if kind == "cv" else 3
    state, P = np.zeros(step * d), np.zeros((step * d,) * 2)
    for i in range(d):
        state[step * i] = meas[i]
        P[step * i + 1, step * i + 1] = 100.
        if kind == "ca":
            P[step * i + 2, step * i + 2] = 100.
        for j in range(d):
            P[step * i, step * j] = R[i, j]
    return state, P


class Runner:
    def __init__(self):
        self.sections = {}
        self.shown = 0

    def add(self, section, src, expected, tol=1e-8, atol=1e-9):
        st = self.sections.setdefault(section, [0, 0, 0])
        st[0] += 1
        if expected == "error":
            st[1] += 1
            try:
                mr.run_source(src)
                st[2] += 1
                if self.shown < 8:
                    self.shown += 1
                    print("NOERROR", src[:160])
            except mr.EvalError as e:
                if "تعریف‌نشده" in str(e):
                    st[2] += 1
                    if self.shown < 8:
                        self.shown += 1
                        print("UNDEF", src[:160], e)
            except Exception as e:
                st[2] += 1
                if self.shown < 8:
                    self.shown += 1
                    print("WRONGEXC", src[:160], e)
            return
        elems = sum(int(np.asarray(e).size) for e in expected)
        st[1] += elems
        try:
            env = mr.run_source(src).env
        except Exception as e:
            st[2] += elems
            if self.shown < 8:
                self.shown += 1
                print("ERROR", section, src[:200], e)
            return
        for i, exp in enumerate(expected):
            exp = np.asarray(exp, dtype=float)
            got = env.get(f"o{i + 1}")
            if got is None:
                st[2] += exp.size
                continue
            got = np.asarray(got, dtype=float)
            if got.shape != exp.shape:
                if self.shown < 8:
                    self.shown += 1
                    print("SHAPE", section, i + 1, got.shape,
                          exp.shape, src[:200])
                st[2] += exp.size
                continue
            bad = ~np.isclose(got, exp, rtol=tol, atol=atol,
                              equal_nan=True)
            if bad.any() and self.shown < 8:
                self.shown += 1
                idx = np.argwhere(bad)[:4]
                print("MISMATCH", section, i + 1,
                      [(tuple(j), float(got[tuple(j)]),
                        float(exp[tuple(j)])) for j in idx],
                      src[:240])
            st[2] += int(bad.sum())

    def report(self):
        tot = [0, 0, 0]
        for name in sorted(self.sections):
            c, e, m = self.sections[name]
            print(f"{name:16s} cases={c:4d} elems={e:6d} "
                  f"mismatch={m:6d}")
            tot[0] += c
            tot[1] += e
            tot[2] += m
        print(f"{'TOTAL':16s} cases={tot[0]:4d} "
              f"elems={tot[1]:6d} mismatch={tot[2]:6d}")
        return tot


def msrc(A):
    A = np.asarray(A, float)
    if A.ndim == 1:
        A = A.reshape(-1, 1)
    return "[" + ";".join(
        " ".join(repr(float(x)) for x in row) for row in A) + "]"


def spd(rng, n, scale=1.0):
    A = rng.normal(size=(n, n)) * scale
    return A @ A.T + np.eye(n) * 0.5


def run():
    R = Runner()
    # documented examples, once
    R.add("motion", "o1=constvel([1;1;2;1]);"
          "o2=constvel([1;1;2;1],1.5);",
          [np.array([[2.], [1.], [3.], [1.]]),
           np.array([[2.5], [1.], [3.5], [1.]])])
    R.add("meas", "o1=cvmeas([1;10;2;20]);"
          "o2=cvmeas([1;10;2;20],'spherical');"
          "o3=cvmeas([1;10;2;20],'spherical',[20;40;0]);"
          "o4=cvmeas([1;10;2;20],'spherical',[20;40;0],"
          "[0;5;0],eye(3));",
          [meas_ref("cv", np.array([[1.], [10.], [2.], [20.]])),
           meas_ref("cv", np.array([[1.], [10.], [2.], [20.]]),
                    "spherical"),
           meas_ref("cv", np.array([[1.], [10.], [2.], [20.]]),
                    "spherical", origin=np.array([20., 40, 0])),
           meas_ref("cv", np.array([[1.], [10.], [2.], [20.]]),
                    "spherical", origin=np.array([20., 40, 0]),
                    ovel=np.array([0., 5, 0]))],
          tol=1e-9, atol=1e-10)
    R.add("meas",
          "mp=struct('Frame','Spherical','HasAzimuth',true,"
          "'HasElevation',false,'HasRange',true,"
          "'HasVelocity',false);"
          "[o1,o2]=cvmeas([10;1;10;1],mp);",
          [np.array([[45.], [math.sqrt(200)]]),
           np.array([[-180., 180.], [-np.inf, np.inf]])],
          tol=1e-9, atol=1e-10)
    R.add("motion", "o1=constturn([500;0;0;100;12]);"
          "o2=constturn([500;0;0;100;12],0.1);",
          [ct_ref(np.array([[500.], [0.], [0.], [100.], [12.]])),
           ct_ref(np.array([[500.], [0.], [0.], [100.], [12.]]),
                  0.1)], tol=1e-9, atol=1e-10)

    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        # ---- motion ----
        for rows, kind, fn, ref in (
                (2, "cv", "constvel", cv_ref),
                (4, "cv", "constvel", cv_ref),
                (6, "cv", "constvel", cv_ref),
                (3, "ca", "constacc", ca_ref),
                (6, "ca", "constacc", ca_ref),
                (9, "ca", "constacc", ca_ref)):
            s = rng.normal(scale=5, size=(rows, 3))
            dt = float(rng.uniform(0.05, 2))
            d = rows // (2 if kind == "cv" else 3)
            w = rng.normal(size=(d, 3))
            R.add("motion",
                  f"o1={fn}({msrc(s)});"
                  f"o2={fn}({msrc(s)},{dt!r});"
                  f"o3={fn}({msrc(s)},{msrc(w)},{dt!r});",
                  [ref(s), ref(s, dt), ref(s, dt, w)],
                  tol=1e-9, atol=1e-10)
        for rows in (5, 7):
            s = rng.normal(scale=5, size=(rows, 1))
            s[4, 0] = rng.uniform(-30, 30)
            dt = float(rng.uniform(0.05, 2))
            nw = 3 if rows == 5 else 4
            w = rng.normal(size=(nw, 1))
            R.add("motion",
                  f"o1=constturn({msrc(s)});"
                  f"o2=constturn({msrc(s)},{dt!r});"
                  f"o3=constturn({msrc(s)},{msrc(w)},{dt!r});",
                  [ct_ref(s), ct_ref(s, dt), ct_ref(s, dt, w)],
                  tol=1e-9, atol=1e-10)
        # omega = 0 limit
        s = np.array([[1.], [2.], [3.], [4.], [0.]])
        R.add("motion", f"o1=constturn({msrc(s)},0.7);",
              [ct_ref(s, 0.7)], tol=1e-9, atol=1e-10)

        # ---- measurement ----
        for kind, fn, rows in (("cv", "cvmeas", 4),
                               ("cv", "cvmeas", 6),
                               ("ca", "cameas", 6),
                               ("ca", "cameas", 9),
                               ("ct", "ctmeas", 5),
                               ("ct", "ctmeas", 7)):
            s = rng.normal(scale=8, size=(rows, 1))
            if kind == "ct":
                s[4, 0] = rng.uniform(-20, 20)
            origin = rng.normal(scale=3, size=3)
            ovel = rng.normal(scale=2, size=3)
            th = rng.uniform(-1, 1)
            lax = np.array([[math.cos(th), -math.sin(th), 0],
                            [math.sin(th), math.cos(th), 0],
                            [0, 0, 1.]])
            R.add("meas",
                  f"[o1,o2]={fn}({msrc(s)});"
                  f"[o3,o4]={fn}({msrc(s)},'spherical');"
                  f"o5={fn}({msrc(s)},'spherical',"
                  f"{msrc(origin)},{msrc(ovel)},{msrc(lax)});"
                  f"o6={fn}({msrc(s)},'rectangular',"
                  f"{msrc(origin)},{msrc(ovel)},{msrc(lax)});",
                  [meas_ref(kind, s),
                   np.tile([[-np.inf, np.inf]], (3, 1)),
                   meas_ref(kind, s, "spherical"),
                   np.array([[-180., 180.], [-90., 90.],
                             [-np.inf, np.inf],
                             [-np.inf, np.inf]]),
                   meas_ref(kind, s, "spherical", origin, ovel,
                            lax),
                   meas_ref(kind, s, "rectangular", origin,
                            ovel, lax)],
                  tol=1e-8, atol=1e-9)
            # structured selection
            R.add("meas",
                  f"mp=struct('Frame','spherical',"
                  f"'OriginPosition',{msrc(origin.T)},"
                  f"'HasElevation',false,'HasVelocity',true);"
                  f"[o1,o2]={fn}({msrc(s)},mp);"
                  f"mp2=struct('Frame','rectangular',"
                  f"'HasVelocity',true);o3={fn}({msrc(s)},mp2);",
                  [meas_ref(kind, s, "spherical", origin,
                            keep=[0, 2, 3]),
                   np.array([[-180., 180.], [-np.inf, np.inf],
                             [-np.inf, np.inf]]),
                   meas_ref(kind, s, "rectangular",
                            structured=True, hasvel=True)],
                  tol=1e-8, atol=1e-9)

        # ---- jacobians (finite-diff reference) ----
        for kind, tfn, mfn, rows in (
                ("cv", "constvel", "cvmeas", 4),
                ("ca", "constacc", "cameas", 6),
                ("ct", "constturn", "ctmeas", 5),
                ("ct", "constturn", "ctmeas", 7)):
            s = rng.normal(scale=6, size=(rows, 1))
            if kind == "ct":
                s[4, 0] = rng.uniform(-25, 25)
            dt = float(rng.uniform(0.1, 1.5))
            tref = {"cv": cv_ref, "ca": ca_ref,
                    "ct": ct_ref}[kind]
            nw = (rows // 2 if kind == "cv" else
                  rows // 3 if kind == "ca" else
                  3 if rows == 5 else 4)
            Jw = fd_jac(lambda ww: tref(s, dt, ww),
                        np.zeros((nw, 1)))
            R.add("jac",
                  f"[o1,o2]={tfn}jac({msrc(s)},{dt!r});"
                  f"o3={mfn}jac({msrc(s)});"
                  f"o4={mfn}jac({msrc(s)},'spherical');",
                  [fd_jac(lambda ss: tref(ss, dt), s), Jw,
                   fd_jac(lambda ss: meas_ref(kind, ss), s),
                   fd_jac(lambda ss: meas_ref(
                       kind, ss, "spherical"), s)],
                  tol=1e-5, atol=1e-6)

        # ---- trackingKF correct/residual/likelihood ----
        for model, d, kind in (
                ("1D Constant Velocity", 1, "cv"),
                ("2D Constant Velocity", 2, "cv"),
                ("3D Constant Velocity", 3, "cv"),
                ("2D Constant Acceleration", 2, "ca"),
                ("3D Constant Acceleration", 3, "ca")):
            step = 2 if kind == "cv" else 3
            n = step * d
            x = rng.normal(scale=5, size=n)
            P = spd(rng, n)
            H = np.zeros((d, n))
            for i in range(d):
                H[i, step * i] = 1
            Rm = spd(rng, d, 0.7)
            z = H @ x + rng.normal(scale=1, size=d)
            xn, Pn, res, S = correct_linear_ref(x, P, H, Rm, z)
            R.add("kf",
                  f"f=trackingKF('MotionModel','{model}',"
                  f"'State',{msrc(x)},'StateCovariance',"
                  f"{msrc(P)},'MeasurementNoise',{msrc(Rm)});"
                  f"[o3,o4]=residual(f,{msrc(z)});"
                  f"o5=likelihood(f,{msrc(z)});"
                  f"[o1,o2]=correct(f,{msrc(z)});"
                  f"o6=f.MeasurementModel;o7=f.State;",
                  [xn.reshape(-1, 1), Pn, res.reshape(-1, 1), S,
                   np.array([[likelihood_ref(res, S)]]), H,
                   xn.reshape(-1, 1)], tol=1e-8, atol=1e-10)
        # custom KF
        n, m = 3, 2
        x = rng.normal(size=n)
        P, Rm = spd(rng, n), spd(rng, m, 0.5)
        A = rng.normal(size=(n, n))
        H = rng.normal(size=(m, n))
        z = rng.normal(size=m)
        xn, Pn, res, S = correct_linear_ref(x, P, H, Rm, z)
        R.add("kf",
              f"f=trackingKF('MotionModel','Custom','State',"
              f"{msrc(x)},'StateCovariance',{msrc(P)},"
              f"'StateTransitionModel',{msrc(A)},"
              f"'MeasurementModel',{msrc(H)},"
              f"'MeasurementNoise',{msrc(Rm)});"
              f"o3=likelihood(f,{msrc(z)});"
              f"[o1,o2]=correct(f,{msrc(z)});"
              f"o4=f.StateTransitionModel;",
              [xn.reshape(-1, 1), Pn,
               np.array([[likelihood_ref(res, S)]]), A],
              tol=1e-8, atol=1e-10)

        # ---- EKF ----
        for trans, meas, kind, rows in (
                ("constvel", "cvmeas", "cv", 4),
                ("constvel", "cvmeas", "cv", 6),
                ("constacc", "cameas", "ca", 6),
                ("constturn", "ctmeas", "ct", 5)):
            x = rng.normal(scale=6, size=rows)
            if kind == "ct":
                x[4] = rng.uniform(-15, 15)
            P = spd(rng, rows, 0.6)
            for frame in ("rectangular", "spherical"):
                # measurement fcn with frame via anonymous
                zp = meas_ref(kind, x.reshape(-1, 1), frame)
                m = zp.size
                Rm = spd(rng, m, 0.4)
                z = zp.ravel() + rng.normal(scale=0.5, size=m)
                H = fd_jac(lambda ss: meas_ref(kind, ss, frame),
                           x.reshape(-1, 1))
                # reference with analytic-equivalent H: use
                # linear correct around zp
                S = H @ P @ H.T + Rm
                K = P @ H.T @ np.linalg.inv(S)
                res = z - zp.ravel()
                xn = x + K @ res
                I = np.eye(rows)
                Pn = (I - K @ H) @ P @ (I - K @ H).T + \
                    K @ Rm @ K.T
                Pn = (Pn + Pn.T) / 2
                R.add("ekf",
                      f"f=trackingEKF(@{trans},"
                      f"@(s) {meas}(s,'{frame}'),{msrc(x)},"
                      f"'StateCovariance',{msrc(P)},"
                      f"'MeasurementNoise',{msrc(Rm)});"
                      f"[o3,o4]=residual(f,{msrc(z)});"
                      f"o5=likelihood(f,{msrc(z)});"
                      f"[o1,o2]=correct(f,{msrc(z)});",
                      [xn.reshape(-1, 1), Pn,
                       res.reshape(-1, 1), S,
                       np.array([[likelihood_ref(res, S)]])],
                      tol=1e-6, atol=1e-8)
        # EKF documented default form
        x = np.zeros(4)
        P, Rm = np.eye(4), np.eye(3)
        H = np.zeros((3, 4))
        H[0, 0] = H[1, 2] = 1
        xn, Pn, res, S = correct_linear_ref(
            x, P, H, Rm, np.array([1., 1, 0]))
        R.add("ekf",
              "f=trackingEKF(@constvel,@cvmeas,[0;0;0;0]);"
              "[o1,o2]=correct(f,[1;1;0]);o3=f.State;",
              [xn.reshape(-1, 1), Pn, xn.reshape(-1, 1)],
              tol=1e-9, atol=1e-11)

        # ---- UKF / CKF ----
        for cls, alpha, beta, kappa in (
                ("trackingUKF", 1e-3, 2.0, 0.0),
                ("trackingUKF", 0.5, 2.0, 1.0),
                ("trackingUKF", 1.0, 0.0, 0.0),
                ("trackingCKF", 1.0, 0.0, 0.0)):
            rows, kind = 4, "cv"
            x = rng.normal(scale=5, size=rows)
            P = spd(rng, rows, 0.5)
            for frame in ("rectangular", "spherical"):
                zp = meas_ref(kind, x.reshape(-1, 1), frame)
                m = zp.size
                Rm = spd(rng, m, 0.4)
                z = zp.ravel() + rng.normal(scale=0.5, size=m)
                xn, Pn, res, S = ukf_correct_ref(
                    x, P,
                    lambda ss: meas_ref(kind, ss, frame),
                    Rm, z, alpha, beta, kappa)
                extra = (f",'Alpha',{alpha!r},'Beta',{beta!r},"
                         f"'Kappa',{kappa!r}"
                         if cls == "trackingUKF" else "")
                R.add("ukf_ckf",
                      f"f={cls}(@constvel,"
                      f"@(s) cvmeas(s,'{frame}'),{msrc(x)},"
                      f"'StateCovariance',{msrc(P)},"
                      f"'MeasurementNoise',{msrc(Rm)}{extra});"
                      f"[o3,o4]=residual(f,{msrc(z)});"
                      f"o5=likelihood(f,{msrc(z)});"
                      f"[o1,o2]=correct(f,{msrc(z)});",
                      [xn.reshape(-1, 1), Pn,
                       res.reshape(-1, 1), S,
                       np.array([[likelihood_ref(res, S)]])],
                      tol=1e-7, atol=1e-9)

        # ---- detection + init ----
        for name, kind in (("initcvkf", "cv"),
                           ("initcakf", "ca"),
                           ("initcvekf", "cv"),
                           ("initcaekf", "ca"),
                           ("initctekf", "ct"),
                           ("initcvukf", "cv"),
                           ("initcaukf", "ca"),
                           ("initctukf", "ct")):
            d = 2 if kind == "ct" else int(rng.integers(1, 4))
            meas = rng.normal(scale=10, size=d)
            Rm = spd(rng, d, 0.8)
            state, P = init_ref(meas, Rm, kind)
            R.add("init_detect",
                  f"det=objectDetection(1.5,{msrc(meas)},"
                  f"'MeasurementNoise',{msrc(Rm)},"
                  f"'SensorIndex',3);"
                  f"f={name}(det);o1=f.State;"
                  f"o2=f.StateCovariance;o3=f.MeasurementNoise;"
                  f"o4=[det.Time det.SensorIndex "
                  f"det.ObjectClassID];o5=det.Measurement;",
                  [state.reshape(-1, 1), P, Rm,
                   np.array([[1.5, 3, 0]]),
                   meas.reshape(-1, 1)],
                  tol=1e-9, atol=1e-11)
        # documented initcvkf example
        state, P = init_ref(np.array([10., 20]),
                            np.array([[1, .2], [.2, 2.]]), "cv")
        R.add("init_detect",
              "det=objectDetection(0,[10;20],"
              "'MeasurementNoise',[1 0.2;0.2 2]);"
              "f=initcvkf(det);o1=f.State;"
              "o2=f.StateTransitionModel;o3=f.MeasurementModel;",
              [state.reshape(-1, 1),
               np.array([[1, 1, 0, 0], [0, 1, 0, 0],
                         [0, 0, 1, 1], [0, 0, 0, 1]], float),
               np.array([[1, 0, 0, 0], [0, 0, 1, 0]], float)],
              tol=1e-9, atol=1e-11)

        # ---- invalid ----
        bad = [
            "o1=constvel([1;2;3]);",
            "o1=constvel([1;2],-1);",
            "o1=constvel([1;2;3;4],[1;2;3],1);",
            "o1=constacc([1;2;3;4]);",
            "o1=constturn([1;2;3;4]);",
            "o1=constturn([1;2;3;4;5;6]);",
            "o1=cvmeas([1;2;3;4],'bogus');",
            "o1=cvmeas([1;2;3;4],'spherical',[1;2]);",
            "o1=cvmeasjac([0;1;0;1],'spherical');",
            "o1=trackingKF('MotionModel','bogus');",
            "o1=trackingKF('MotionModel','Custom');",
            "o1=trackingKF('State',[1;2;3]);",
            "o1=trackingKF('StateCovariance',[1 2;0 1]);",
            "o1=trackingEKF(@constvel,@cvmeas,[0;0;0;0],"
            "'Bogus',1);",
            "o1=trackingUKF(@constvel,@cvmeas,[0;0;0;0],"
            "'Alpha',2);",
            "o1=trackingUKF(@constvel,@cvmeas,[0;0;0;0],"
            "'Alpha',0);",
            "o1=trackingUKF(@constvel,@cvmeas,[0;0;0;0],"
            "'Kappa',4);",
            "f=trackingKF();o1=correct(f,[1;2;3]);",
            "f=trackingKF();o1=correct(f,[1;2],'x');",
            "o1=correct(42,[1;2]);",
            "o1=likelihood(trackingKF(),[1;2;3]);",
            "o1=objectDetection(-1,[1;2]);",
            "o1=objectDetection(0,[1 2;3 4]);",
            "o1=objectDetection(0,[1;2],'SensorIndex',0);",
            "o1=initcvkf(objectDetection(0,[1;2;3;4]));",
            "o1=initctekf(objectDetection(0,[1;2;3]));",
            "o1=constvel('hi');",
            "o1=residual(42,[1;2]);",
        ]
        for src_bad in bad:
            R.add("invalid", src_bad, "error")

    return R.report()


if __name__ == "__main__":
    tot = run()
    sys.exit(0 if tot[2] == 0 else 1)
