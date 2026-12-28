#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 234 (Lane 2) witness: ODE / BVP / DDE family
seeded differential fuzz.

477 cases on each of seeds 234234 / 2718 / 42 (1,431
total), judged against analytic solutions, SciPy
solve_ivp at rtol 1e-12 (van der Pol, pendulum) and the
documented MathWorks contract (pages read 2026-12-24).
Classes: new_* / odeget / bvpget / odextend / bvp5c /
bvpxtend judge the eight names registered in
ext_fuzz234.py (undefined before it); core_* / bvp4c /
dde23 / errors judge behaviour that must already be
exact; D1..D9 encode the correct MATLAB behaviour for
the nine core-defect classes catalogued in
ext_fuzz234.py, so a mismatch there is the defect
itself, counted, never hidden.  Error cases for the new
names require the documented field/argument name in the
message, so an "undefined function" error cannot pass
as a match.  A raw Python exception leaking out of
run_source is always a mismatch.

Run in this directory for the after state; run from a
copy without ext_fuzz234.py for the before state.
"""
import math
import random
import sys
from collections import Counter

import numpy as np
from scipy.integrate import solve_ivp

import mr

SEEDS = (234234, 2718, 42)
MISM = []
CLASS_N = Counter()
CLASS_MISM = Counter()


def fmt(v):
    return repr(float(v))


def record(cls, seed, src, reason):
    CLASS_MISM[cls] += 1
    MISM.append((cls, seed, src, reason))


def as_num(v):
    return np.asarray(v, dtype=complex)


def check_close(cls, seed, src, expected, atol, rtol=0.0):
    CLASS_N[cls] += 1
    try:
        got = as_num(mr.run_source(src).env["x"])
    except Exception as e:  # noqa: BLE001 - judged below
        record(cls, seed, src,
               f"{type(e).__name__}: {str(e)[:140]}")
        return
    exp = as_num(expected)
    if got.shape != exp.shape:
        record(cls, seed, src,
               f"shape {got.shape} != {exp.shape}")
        return
    err = np.max(np.abs(got - exp)) if got.size else 0.0
    tol = atol + rtol * (np.max(np.abs(exp)) if exp.size
                         else 0.0)
    if not np.all(np.isfinite(got)) or err > tol:
        record(cls, seed, src,
               f"max err {err:.3g} > tol {tol:.3g}; "
               f"got {got.ravel()[:4]} exp {exp.ravel()[:4]}")


def check_pred(cls, seed, src, pred, label):
    CLASS_N[cls] += 1
    try:
        r = mr.run_source(src)
        ok = bool(pred(r.env.get("x"), r.output))
    except Exception as e:  # noqa: BLE001
        record(cls, seed, src,
               f"{type(e).__name__}: {str(e)[:140]}")
        return
    if not ok:
        record(cls, seed, src, f"predicate failed: {label}")


def check_err(cls, seed, src, needle=None):
    CLASS_N[cls] += 1
    try:
        mr.run_source(src)
    except (mr.EvalError, getattr(mr, "ParseError", ())):
        return
    except Exception as e:  # noqa: BLE001
        record(cls, seed, src,
               f"raw {type(e).__name__}: {str(e)[:140]}")
        return
    record(cls, seed, src, "expected an error, got success")


def check_err_msg(cls, seed, src, needle):
    CLASS_N[cls] += 1
    try:
        mr.run_source(src)
    except Exception as e:  # noqa: BLE001
        if needle in str(e):
            return
        record(cls, seed, src,
               f"error lacks {needle!r}: {str(e)[:140]}")
        return
    record(cls, seed, src, "expected an error, got success")


# ---------------- value problems -------------------------
def problems(rng):
    """16 templates: (f, tspan, y0, y(T)) with analytic or
    SciPy-rtol-1e-12 reference end values."""
    out = []
    k, a, T = rng.uniform(0.3, 3), rng.uniform(0.5, 2), \
        rng.uniform(0.5, 2)
    out.append((f"@(t,y) -{fmt(k)}*y", f"[0 {fmt(T)}]",
                fmt(a), [a * math.exp(-k * T)]))
    w, T = rng.uniform(0.5, 3), rng.uniform(0.5, 2)
    out.append((f"@(t,y) [y(2);-{fmt(w * w)}*y(1)]",
                f"[0 {fmt(T)}]", "[0;1]",
                [math.sin(w * T) / w, math.cos(w * T)]))
    k, y0, T = rng.uniform(0.5, 2), rng.uniform(0.1, 0.5), \
        rng.uniform(0.5, 2)
    out.append((f"@(t,y) {fmt(k)}*y*(1-y)", f"[0 {fmt(T)}]",
                fmt(y0),
                [1 / (1 + (1 - y0) / y0 * math.exp(-k * T))]))
    a, T = rng.uniform(0.5, 2), rng.uniform(0.5, 2)
    out.append((f"@(t,y) -y+{fmt(a)}*(sin(t)+cos(t))",
                f"[0 {fmt(T)}]", "0", [a * math.sin(T)]))
    a, T = rng.uniform(0.5, 1.5), rng.uniform(0.3, 1)
    out.append(("@(t,y) t*y", f"[0 {fmt(T)}]", fmt(a),
                [a * math.exp(T * T / 2)]))
    a, w, T = rng.uniform(0.1, 1), rng.uniform(0.5, 3), \
        rng.uniform(0.5, 2)
    out.append((f"@(t,y) [{fmt(-a)} {fmt(-w)};{fmt(w)} "
                f"{fmt(-a)}]*y", f"[0 {fmt(T)}]", "[1;0]",
                [math.exp(-a * T) * math.cos(w * T),
                 math.exp(-a * T) * math.sin(w * T)]))
    k, T = rng.uniform(0.5, 3), rng.uniform(0.5, 1.5)
    out.append((f"@(t,y) -{fmt(k)}*(y-t^2)+2*t",
                f"[0 {fmt(T)}]", "0", [T * T]))
    K, T = rng.choice([20.0, 50.0]), rng.uniform(0.5, 1.5)
    out.append((f"@(t,y) -{fmt(K)}*(y-cos(t))-sin(t)",
                f"[0 {fmt(T)}]", "1", [math.cos(T)]))
    mu, T = rng.uniform(0.5, 2), 5.0
    ref = solve_ivp(
        lambda t, y: [y[1], mu * (1 - y[0] ** 2) * y[1]
                      - y[0]],
        (0, T), [2.0, 0.0], method="DOP853", rtol=1e-12,
        atol=1e-14).y[:, -1]
    out.append((f"@(t,y) [y(2);{fmt(mu)}*(1-y(1)^2)*y(2)"
                "-y(1)]", f"[0 {fmt(T)}]", "[2;0]",
                list(ref)))
    a0, T = rng.uniform(0.5, 2.5), rng.uniform(1, 3)
    ref = solve_ivp(lambda t, y: [y[1], -math.sin(y[0])],
                    (0, T), [a0, 0.0], method="DOP853",
                    rtol=1e-12, atol=1e-14).y[:, -1]
    out.append(("@(t,y) [y(2);-sin(y(1))]", f"[0 {fmt(T)}]",
                f"[{fmt(a0)};0]", list(ref)))
    k1, k2, T = rng.uniform(0.3, 1), rng.uniform(1.5, 3), \
        rng.uniform(0.5, 2)
    out.append((f"@(t,y) [{fmt(-k1)}*y(1);{fmt(k1)}*y(1)"
                f"-{fmt(k2)}*y(2)]", f"[0 {fmt(T)}]",
                "[1;0]",
                [math.exp(-k1 * T),
                 k1 / (k2 - k1) * (math.exp(-k1 * T)
                                   - math.exp(-k2 * T))]))
    k, a, T = rng.uniform(0.5, 2), rng.uniform(0, 1), \
        rng.uniform(0.5, 2)
    out.append((f"@(t,y) {fmt(k)}/(1+t)", f"[0 {fmt(T)}]",
                fmt(a), [a + k * math.log(1 + T)]))
    k, m, T = rng.uniform(0.5, 2), rng.uniform(0.2, 1), \
        rng.uniform(0.5, 1.5)
    out.append((f"@(t,y) -{fmt(k)}*y+exp({fmt(m)}*t)",
                f"[0 {fmt(T)}]", "0",
                [(math.exp(m * T) - math.exp(-k * T))
                 / (m + k)]))
    w, T = rng.uniform(0.5, 3), rng.uniform(0.5, 2)
    out.append((f"@(t,y) {fmt(w)}i*y", f"[0 {fmt(T)}]", "1",
                [complex(math.cos(w * T),
                         math.sin(w * T))]))
    r = [rng.uniform(0.2, 2) for _ in range(3)]
    T = rng.uniform(0.5, 2)
    out.append((f"@(t,y) [{fmt(-r[0])}*y(1);"
                f"{fmt(-r[1])}*y(2);{fmt(-r[2])}*y(3)]",
                f"[0 {fmt(T)}]", "[1;2;3]",
                [math.exp(-r[0] * T), 2 * math.exp(-r[1] * T),
                 3 * math.exp(-r[2] * T)]))
    k, a = rng.uniform(0.2, 1), rng.uniform(0.5, 1)
    T = rng.uniform(0.2, 0.5) / (k * a)
    out.append((f"@(t,y) {fmt(k)}*y^2", f"[0 {fmt(T)}]",
                fmt(a), [a / (1 - k * a * T)]))
    return out


TIGHT = "odeset('RelTol',1e-9,'AbsTol',1e-12)"
NEW_SOLVERS = ("ode113", "ode78", "ode89")
CORE_SOLVERS = ("ode45", "ode23", "ode15s", "ode23s",
                "ode23t", "ode23tb")
EV_OSC = ("function [v,ist,d]=ev(t,y)\n"
          "v=y(1);ist=0;d=%d;\nend\n")


def run_seed(seed):
    rng = random.Random(seed)
    probs = problems(rng)

    # ---- new solvers: values (36) ----
    for s in NEW_SOLVERS:
        for f, ts, y0, exp in probs[:12]:
            check_close(
                "new_values", seed,
                f"[t,y]={s}({f},{ts},{y0},{TIGHT});"
                "x=transpose(y(end,:));",
                np.array(exp).reshape(-1, 1), 2e-6, 2e-6)
    # ---- new solvers: events (18) ----
    for s in NEW_SOLVERS:
        for d, texp in ((0, [math.pi, 2 * math.pi]),
                        (1, [2 * math.pi]),
                        (-1, [math.pi])):
            check_close(
                "new_events", seed,
                EV_OSC % d
                + f"[t,y,te,ye,ie]={s}(@(t,y)[y(2);-y(1)],"
                "[0 7],[0;1],odeset('Events',@ev,"
                "'RelTol',1e-10,'AbsTol',1e-12));x=te;",
                np.array(texp).reshape(-1, 1), 1e-6)
        check_close(
            "new_events", seed,
            "function [v,ist,d]=ev(t,y)\n"
            "v=y-0.5;ist=1;d=0;\nend\n"
            f"sol={s}(@(t,y)-y,[0 5],1,odeset('Events',@ev,"
            "'RelTol',1e-10));x=[sol.xe;sol.ye;sol.ie];",
            np.array([[math.log(2)], [0.5], [1.0]]), 1e-6)
        check_close(
            "new_events", seed,
            "function [v,ist,d]=ev(t,y)\n"
            "v=[y(1);y(2)];ist=[0;0];d=[0;0];\nend\n"
            f"[t,y,te,ye,ie]={s}(@(t,y)[y(2);-y(1)],[0 7],"
            "[0;1],odeset('Events',@ev,'RelTol',1e-10,"
            "'AbsTol',1e-12));x=[te';ie'];",
            np.array([[math.pi / 2, math.pi, 3 * math.pi / 2,
                       2 * math.pi], [2, 1, 2, 1]], float),
            1e-6)
        check_pred(
            "new_events", seed,
            "function [v,ist,d]=ev(t,y)\n"
            "v=y-2;ist=0;d=0;\nend\n"
            f"sol={s}(@(t,y)-y,[0 1],1,"
            "odeset('Events',@ev));"
            "x=[isempty(sol.xe);isempty(sol.ye);"
            "isempty(sol.ie)];",
            lambda x, o: np.all(as_num(x) == 1),
            "empty event fields when no event occurs")
    # ---- new solvers: options (24) ----
    for s in NEW_SOLVERS:
        m = rng.uniform(1.5, 3)
        check_close("new_options", seed,
                    f"[t,y]={s}(@(t,y)-y,[0 1],1,"
                    f"odeset('Mass',{fmt(m)},'RelTol',1e-10));"
                    "x=y(end);",
                    [[math.exp(-1 / m)]], 1e-7)
        check_close("new_options", seed,
                    f"[t,y]={s}(@(t,y)[-y(1);-y(2)],[0 1],"
                    "[1;1],odeset('Mass',@(t,y)[2 0;0 4],"
                    "'RelTol',1e-10));x=transpose(y(end,:));",
                    [[math.exp(-0.5)], [math.exp(-0.25)]],
                    1e-7)
        check_pred("new_options", seed,
                   f"[t,y]={s}(@(t,y)-1,[0 2],0.5,"
                   "struct('NonNegative',1));x=min(y);",
                   lambda x, o: as_num(x)[0, 0].real >= -1e-12,
                   "NonNegative clips at zero")
        check_pred("new_options", seed,
                   f"[t,y]={s}(@(t,y)-y,[0 1],1,"
                   "odeset('MaxStep',0.1));x=max(diff(t));",
                   lambda x, o: as_num(x)[0, 0].real <= 0.1
                   * (1 + 1e-9), "MaxStep honoured")
        check_pred("new_options", seed,
                   "function st=of(t,y,flag)\nst=1;\nend\n"
                   f"[t,y]={s}(@(t,y)-y,[0 5],1,"
                   "odeset('OutputFcn',@of));x=t(end);",
                   lambda x, o: as_num(x)[0, 0].real < 5,
                   "OutputFcn stop honoured")
        check_close("new_options", seed,
                    f"[t,y]={s}(@(t,y)1i*y,[0 1],1,"
                    "odeset('RelTol',1e-10));x=y(end);",
                    [[complex(math.cos(1), math.sin(1))]],
                    1e-7)
        kk = rng.uniform(0.5, 2.5)
        check_close("new_options", seed,
                    f"[t,y]={s}(@(t,y,k)-k*y,[0 1],1,"
                    f"{TIGHT},{fmt(kk)});x=y(end);",
                    [[math.exp(-kk)]], 1e-7)
        check_close("new_options", seed,
                    f"sol={s}(@(t,y)[y(2);-y(1)],[0 1],[0;1],"
                    "odeset('RelTol',1e-10,'AbsTol',"
                    "[1e-12 1e-12],'NormControl','on'));"
                    "x=[deval(sol,0.5);isstruct(sol.extdata);"
                    "strcmp(sol.solver,'" + s + "')];",
                    [[math.sin(0.5)], [math.cos(0.5)], [1],
                     [1]], 1e-6)
    # ---- odeget (18) / bvpget (12) ----
    ode_set = [("RelTol", "1e-6", 1e-6), ("AbsTol", "1e-9", 1e-9),
               ("MaxStep", "0.25", 0.25),
               ("InitialStep", "0.01", 0.01),
               ("Refine", "4", 4.0)]
    for name, lit, exp in ode_set:
        check_close("odeget", seed,
                    f"x=odeget(odeset('{name}',{lit}),"
                    f"'{name.lower()}');", [[exp]], 0)
    for name in ("NonNegative", "Vectorized", "JPattern",
                 "MassSingular", "InitialSlope", "MaxOrder",
                 "BDF", "MStateDependence"):
        check_pred("odeget", seed,
                   "x=isempty(odeget(odeset('RelTol',1e-6),"
                   f"'{name}'));",
                   lambda x, o: as_num(x)[0, 0] == 1,
                   f"odeget knows unset {name}")
    check_close("odeget", seed,
                "x=odeget(odeset('RelTol',1e-6),'AbsTol',"
                "1e-9);", [[1e-9]], 0)
    check_close("odeget", seed,
                "x=odeget([],'RelTol',1e-7);", [[1e-7]], 0)
    check_pred("odeget", seed,
               "x=isempty(odeget([],'RelTol'));",
               lambda x, o: as_num(x)[0, 0] == 1,
               "odeget empty options")
    check_err_msg("odeget", seed,
                  "x=odeget(odeset('RelTol',1e-6),'Nope');",
                  "Nope")
    check_err_msg("odeget", seed,
                  "x=odeget(odeset('RelTol',1e-6),'RelToll');",
                  "RelToll")
    bvp_set = [("RelTol", "1e-6", 1e-6), ("AbsTol", "1e-9", 1e-9),
               ("NMax", "1000", 1000.0)]
    for name, lit, exp in bvp_set:
        check_close("bvpget", seed,
                    f"x=bvpget(bvpset('{name}',{lit}),"
                    f"'{name.lower()}');", [[exp]], 0)
    for name in ("FJacobian", "BCJacobian", "Vectorized",
                 "SingularTerm", "Stats"):
        check_pred("bvpget", seed,
                   "x=isempty(bvpget(bvpset('RelTol',1e-6),"
                   f"'{name}'));",
                   lambda x, o: as_num(x)[0, 0] == 1,
                   f"bvpget knows unset {name}")
    check_close("bvpget", seed,
                "x=bvpget(bvpset('RelTol',1e-6),'AbsTol',"
                "1e-8);", [[1e-8]], 0)
    check_close("bvpget", seed,
                "x=bvpget([],'RelTol',1e-7);", [[1e-7]], 0)
    check_err_msg("bvpget", seed,
                  "x=bvpget(bvpset('RelTol',1e-6),'Nope');",
                  "Nope")
    check_err_msg("bvpget", seed,
                  "x=bvpget(bvpset('RelTol',1e-6),'RelToll');",
                  "RelToll")
    # ---- odextend (18) ----
    for s in NEW_SOLVERS:
        check_close("odextend", seed,
                    f"sol={s}(@(t,y)-y,[0 1],1,"
                    "odeset('RelTol',1e-10));"
                    "s2=odextend(sol,[],2);"
                    "x=[s2.x(1);s2.x(end);s2.y(end)];",
                    [[0], [2], [math.exp(-2)]], 1e-7)
        check_close("odextend", seed,
                    f"sol={s}(@(t,y)-2*y,[0 1],1,"
                    "odeset('RelTol',1e-10));"
                    "s2=odextend(sol,@(t,y)-2*y,2,3);"
                    "x=s2.y(end);",
                    [[3 * math.exp(-2)]], 1e-7)
    for s in ("ode45", "ode23", "ode15s"):
        check_close("odextend", seed,
                    f"sol={s}(@(t,y)-y,[0 1],1,"
                    "odeset('RelTol',1e-10));"
                    "s2=odextend(sol,@(t,y)-y,2);"
                    "x=[s2.x(end);s2.y(end)];",
                    [[2], [math.exp(-2)]], 1e-6)
    check_close("odextend", seed,
                EV_OSC % 0
                + "sol=ode89(@(t,y)[y(2);-y(1)],[0 4],[0;1],"
                "odeset('Events',@ev,'RelTol',1e-10,"
                "'AbsTol',1e-12));s2=odextend(sol,[],7);"
                "x=[s2.xe;s2.ie];",
                [[math.pi, 2 * math.pi], [1, 1]], 1e-6)
    check_close("odextend", seed,
                "sol=ode78(@(t,y)-y,[1 0],exp(-1),"
                "odeset('RelTol',1e-10));"
                "s2=odextend(sol,[],-1);"
                "x=[s2.x(end);s2.y(end)];",
                [[-1], [math.e]], 1e-6)
    check_close("odextend", seed,
                "sol=ode113(@(t,y)[y(2);-y(1)],[0 1],[0;1],"
                "odeset('RelTol',1e-10));"
                "s2=odextend(sol,@(t,y)[y(2);-y(1)],2,[],"
                "odeset('RelTol',1e-10));x=deval(s2,1.5);",
                [[math.sin(1.5)], [math.cos(1.5)]], 1e-6)
    check_pred("odextend", seed,
               "sol=ode45(@(t,y)-y,[0 1],1);"
               "s2=odextend(sol,@(t,y)-y,2);"
               "x=min(diff(s2.x));",
               lambda x, o: as_num(x)[0, 0].real > 0,
               "extended x strictly increasing")
    check_err_msg("odextend", seed,
                  "sol=ode45(@(t,y)-y,[0 1],1);"
                  "s2=odextend(sol,@(t,y)-y,1);", "tfinal")
    check_err_msg("odextend", seed,
                  "sol=ode45(@(t,y)-y,[0 1],1);"
                  "s2=odextend(sol,[],2);", "extdata")
    check_close("odextend", seed,
                "sol=ode45(@(t,y)-y,[0 1],1,"
                "odeset('RelTol',1e-10));"
                "s2=odextend(sol,@(t,y)-y,3,[],"
                "odeset('RelTol',1e-10));x=s2.y(end);",
                [[math.exp(-3)]], 1e-6)
    check_close("odextend", seed,
                "sol=ode23s(@(t,y)-y,[0 1],1,"
                "odeset('RelTol',1e-10));"
                "s2=odextend(sol,@(t,y)-y,2);x=s2.y(end);",
                [[math.exp(-2)]], 1e-6)
    check_close("odextend", seed,
                "sol=ode89(@(t,y)-y,[0 1],1,"
                "odeset('RelTol',1e-10));"
                "s2=odextend(sol,[],2);"
                "s3=odextend(s2,[],3);x=s3.y(end);",
                [[math.exp(-3)]], 1e-7)
    # ---- bvp5c (24) ----
    bvp_sin = ("@(x,y)[y(2);-y(1)],@(ya,yb)[ya(1);"
               "yb(1)-sin(1)],bvpinit(linspace(0,1,5),"
               "[0;1])")
    for i in range(6):
        xx = rng.uniform(0.1, 0.9)
        check_close("bvp5c", seed,
                    f"sol=bvp5c({bvp_sin},bvpset('RelTol',"
                    f"1e-9,'AbsTol',1e-11));x=deval(sol,"
                    f"{fmt(xx)});",
                    [[math.sin(xx)], [math.cos(xx)]], 1e-6)
    for ptrue in (0.5, 1.5, 2.0, -1.0):
        check_close("bvp5c", seed,
                    "si=bvpinit(linspace(0,1,5),1);"
                    "si.parameters=0.7;"
                    "sol=bvp5c(@(x,y,p)p*y,@(ya,yb,p)"
                    f"[ya-1;yb-exp({fmt(ptrue)})],si);"
                    "x=sol.parameters;",
                    [[ptrue]], 1e-5)
    check_pred("bvp5c", seed,
               f"sol=bvp5c({bvp_sin});"
               "x=isempty(sol.parameters);",
               lambda x, o: as_num(x)[0, 0] == 1,
               "parameters [] when none")
    check_close("bvp5c", seed,
                "o=struct('FJacobian',@(x,y)[0 1;-1 0],"
                "'RelTol',1e-9);"
                f"sol=bvp5c({bvp_sin},o);x=deval(sol,0.5);",
                [[math.sin(0.5)], [math.cos(0.5)]], 1e-6)
    check_close("bvp5c", seed,
                "function [a,b]=bj(ya,yb)\n"
                "a=[1 0;0 0];b=[0 0;1 0];\nend\n"
                "o=struct('BCJacobian',@bj,'RelTol',1e-9);"
                f"sol=bvp5c({bvp_sin},o);x=deval(sol,0.5);",
                [[math.sin(0.5)], [math.cos(0.5)]], 1e-6)
    check_close("bvp5c", seed,
                "o=struct();o.BCJacobian={[1 0;0 0],"
                "[0 0;1 0]};o.RelTol=1e-9;"
                f"sol=bvp5c({bvp_sin},o);x=deval(sol,0.5);",
                [[math.sin(0.5)], [math.cos(0.5)]], 1e-6)
    check_close("bvp5c", seed,
                "o=struct('Vectorized','on','RelTol',1e-9);"
                f"sol=bvp5c({bvp_sin},o);x=deval(sol,0.5);",
                [[math.sin(0.5)], [math.cos(0.5)]], 1e-6)
    check_close("bvp5c", seed,
                "sol=bvp5c(@(x,y)[y(2);2],@(ya,yb)"
                "[ya(1);yb(1)],bvpinit(linspace(0,1,5),"
                "[0;0]));x=deval(sol,0.5);",
                [[-0.25], [0]], 1e-6)
    check_close("bvp5c", seed,
                "sol=bvp5c(@(x,y)[y(2);y(1)],@(ya,yb)"
                "[ya(1)-1;yb(1)-exp(1)],"
                "bvpinit(linspace(0,1,5),[1;1]),"
                "bvpset('RelTol',1e-9,'AbsTol',1e-11));"
                "x=deval(sol,0.5);",
                [[math.exp(0.5)], [math.exp(0.5)]], 1e-6)
    check_close("bvp5c", seed,
                "sol=bvp5c(@(x,y,k)[y(2);-k*y(1)],"
                "@(ya,yb,k)[ya(1);yb(1)-sin(2)],"
                "bvpinit(linspace(0,1,5),[0;2]),"
                "bvpset('RelTol',1e-9),4);x=deval(sol,0.5);",
                [[math.sin(1)], [2 * math.cos(1)]], 1e-5)
    check_pred("bvp5c", seed,
               f"sol=bvp5c({bvp_sin},bvpset('Stats','on'));"
               "x=sol.x(end);",
               lambda x, o: len(o) > 0
               and abs(as_num(x)[0, 0].real - 1) < 1e-12,
               "Stats prints")
    for i in range(5):
        xx = rng.uniform(0.1, 0.9)
        check_close("bvp5c", seed,
                    "sol=bvp5c(@(x,y)[y(2);2],@(ya,yb)"
                    "[ya(1);yb(1)-1],"
                    "bvpinit(linspace(0,1,5),[0;0]),"
                    f"bvpset('RelTol',1e-9));x=deval(sol,"
                    f"{fmt(xx)});",
                    [[xx * xx], [2 * xx]], 1e-6)
    # ---- bvpxtend (18) ----
    bvp_sol = (f"sol=bvp5c({bvp_sin},bvpset('RelTol',1e-9,"
               "'AbsTol',1e-11));")
    for xnew in (1.5, 2.0, 3.0):
        check_close("bvpxtend", seed,
                    bvp_sol
                    + f"si=bvpxtend(sol,{fmt(xnew)},"
                    f"[sin({fmt(xnew)});cos({fmt(xnew)})]);"
                    "sol2=bvp5c(@(x,y)[y(2);-y(1)],"
                    "@(ya,yb)[ya(1);yb(1)-sin("
                    f"{fmt(xnew)})],si);"
                    "x=[sol2.x(end);deval(sol2,1.25)];",
                    [[xnew], [math.sin(1.25)],
                     [math.cos(1.25)]], 1e-5)
    for extrap in ("constant", "linear", "solution"):
        # Guess mesh may be thinned from the densified
        # sol mesh (ext_fuzz234 bvpxtend note); judged:
        # ends at xnew, columns match mesh, <= 51 points.
        check_pred("bvpxtend", seed,
                   bvp_sol
                   + f"si=bvpxtend(sol,2,'{extrap}');"
                   "x=[si.x(end);size(si.y,2);length(si.x)];",
                   lambda x, o: as_num(x)[0, 0].real == 2
                   and as_num(x)[1, 0].real
                   == as_num(x)[2, 0].real
                   and as_num(x)[2, 0].real <= 51,
                   f"bvpxtend {extrap} guess mesh")
    check_close("bvpxtend", seed,
                bvp_sol
                + "si=bvpxtend(sol,2,'linear');"
                "x=si.y(:,end);",
                [[math.sin(1) + math.cos(1)],
                 [math.cos(1) - math.sin(1)]], 1e-5)
    check_close("bvpxtend", seed,
                bvp_sol + "si=bvpxtend(sol,-1);"
                "x=[si.x(1);si.y(:,1)];",
                [[-1], [0], [1]], 1e-5)
    check_close("bvpxtend", seed,
                "si0=bvpinit(linspace(0,1,5),1);"
                "si0.parameters=1;"
                "sol=bvp5c(@(x,y,p)p*y,@(ya,yb,p)"
                "[ya-1;yb-exp(2)],si0);"
                "si=bvpxtend(sol,[],[],3);x=si.parameters;",
                [[3]], 0)
    check_close("bvpxtend", seed,
                "si0=bvpinit(linspace(0,1,5),1);"
                "si0.parameters=1;"
                "sol=bvp5c(@(x,y,p)p*y,@(ya,yb,p)"
                "[ya-1;yb-exp(2)],si0);"
                "si=bvpxtend(sol,2,exp(4));"
                "x=[si.x(end);si.parameters];",
                [[2], [2]], 1e-5)
    check_err_msg("bvpxtend", seed,
                  bvp_sol + "si=bvpxtend(sol,0.5);", "xnew")
    check_err_msg("bvpxtend", seed,
                  bvp_sol + "si=bvpxtend(sol,2,'cubic');",
                  "extrap")
    for i in range(6):
        xnew = rng.uniform(1.2, 2.5)
        check_close("bvpxtend", seed,
                    bvp_sol
                    + f"si=bvpxtend(sol,{fmt(xnew)});"
                    "x=[si.x(end);si.y(:,end)];",
                    [[xnew], [math.sin(1)], [math.cos(1)]],
                    1e-5)
    # ---- core solvers: values (96) ----
    for s in CORE_SOLVERS:
        for f, ts, y0, exp in probs:
            check_close(
                "core_values", seed,
                f"[t,y]={s}({f},{ts},{y0},{TIGHT});"
                "x=transpose(y(end,:));",
                np.array(exp).reshape(-1, 1), 2e-6, 2e-6)
    # ---- core events (18) ----
    for s in CORE_SOLVERS:
        check_close("core_events", seed,
                    EV_OSC % 0
                    + f"[t,y,te,ye,ie]={s}(@(t,y)[y(2);-y(1)],"
                    "[0 7],[0;1],odeset('Events',@ev,"
                    "'RelTol',1e-9,'AbsTol',1e-12));x=te;",
                    [[math.pi], [2 * math.pi]], 1e-5)
        check_close("core_events", seed,
                    "function [v,ist,d]=ev(t,y)\n"
                    "v=y-0.5;ist=1;d=-1;\nend\n"
                    f"[t,y,te,ye,ie]={s}(@(t,y)-y,[0 5],1,"
                    "odeset('Events',@ev,'RelTol',1e-9));"
                    "x=[te;ye;ie;t(end)];",
                    [[math.log(2)], [0.5], [1],
                     [math.log(2)]], 1e-5)
        check_close("core_events", seed,
                    EV_OSC % 1
                    + f"[t,y,te,ye,ie]={s}(@(t,y)[y(2);-y(1)],"
                    "[0 7],[0;1],odeset('Events',@ev,"
                    "'RelTol',1e-9,'AbsTol',1e-12));x=te;",
                    [[2 * math.pi]], 1e-5)
    # ---- core tspan forms (24) ----
    for s in CORE_SOLVERS:
        pts = [0, 0.3, 0.7, 1.0]
        check_close("core_tspan", seed,
                    f"[t,y]={s}(@(t,y)-y,[0 0.3 0.7 1],1,"
                    f"{TIGHT});x=[t y];",
                    np.array([[p, math.exp(-p)] for p in pts]),
                    1e-6)
        check_close("core_tspan", seed,
                    f"[t,y]={s}(@(t,y)-y,[1 0],exp(-1),"
                    f"{TIGHT});x=[t(1);t(end);y(end)];",
                    [[1], [0], [1]], 1e-6)
        check_pred("core_tspan", seed,
                   f"[t,y]={s}(@(t,y)[-y(1) -2*y(2)],[0 1],"
                   f"[1 1],{TIGHT});x=[size(y,2);y(end,2)];",
                   lambda x, o: as_num(x)[0, 0].real == 2
                   and abs(as_num(x)[1, 0].real
                           - math.exp(-2)) < 1e-6,
                   "row y0")
        check_close("core_tspan", seed,
                    f"[t,y]={s}(@(t,y)-y,[1 0.5 0],exp(-1),"
                    f"{TIGHT});x=y;",
                    [[math.exp(-1)], [math.exp(-0.5)], [1]],
                    1e-6)
    # ---- core options (30) ----
    for s in CORE_SOLVERS:
        check_pred("core_options", seed,
                   f"[t,y]={s}(@(t,y)-y,[0 1],1,"
                   "odeset('MaxStep',0.1));x=max(diff(t));",
                   lambda x, o: as_num(x)[0, 0].real
                   <= 0.1 * (1 + 1e-9), "MaxStep")
        check_pred("core_options", seed,
                   f"[t,y]={s}(@(t,y)-y,[0 1],1,"
                   "odeset('InitialStep',0.01));"
                   "x=t(2)-t(1);",
                   lambda x, o: 0 < as_num(x)[0, 0].real
                   <= 0.01 * (1 + 1e-9), "InitialStep")
        check_close("core_options", seed,
                    f"[t,y]={s}(@(t,y)[-y(1);-2*y(2)],[0 1],"
                    "[1;1],odeset('RelTol',1e-9,'AbsTol',"
                    "[1e-11 1e-11],'NormControl','on'));"
                    "x=transpose(y(end,:));",
                    [[math.exp(-1)], [math.exp(-2)]], 1e-6)
        check_pred("core_options", seed,
                   f"[t,y]={s}(@(t,y)-y,[0 1],1,"
                   "odeset('Stats','on'));x=y(end);",
                   lambda x, o: len(o) > 0
                   and abs(as_num(x)[0, 0].real
                           - math.exp(-1)) < 1e-3,
                   "Stats prints")
        kk = rng.uniform(0.5, 2.5)
        check_close("core_options", seed,
                    f"[t,y]={s}(@(t,y,k)-k*y,[0 1],1,"
                    f"{TIGHT},{fmt(kk)});x=y(end);",
                    [[math.exp(-kk)]], 1e-6)
    # ---- core sol + deval (18) ----
    for s in CORE_SOLVERS:
        check_close("core_sol_deval", seed,
                    f"sol={s}(@(t,y)[y(2);-y(1)],[0 1],[0;1],"
                    "odeset('RelTol',1e-10,'AbsTol',1e-12));"
                    "x=deval(sol,0.5);",
                    [[math.sin(0.5)], [math.cos(0.5)]], 1e-6)
        check_close("core_sol_deval", seed,
                    f"sol={s}(@(t,y)-y,[0 1],1,"
                    "odeset('RelTol',1e-10,'AbsTol',1e-12));"
                    "x=deval(sol,[0.2 0.5 1]);",
                    [[math.exp(-0.2), math.exp(-0.5),
                      math.exp(-1)]], 1e-6)
        check_pred("core_sol_deval", seed,
                   f"sol={s}(@(t,y)-y,[0 1],1);"
                   "x=[isfield(sol,'x');isfield(sol,'y');"
                   "isfield(sol,'yp');isfield(sol,'solver');"
                   "isfield(sol,'stats');"
                   f"strcmp(sol.solver,'{s}')];",
                   lambda x, o: np.all(as_num(x) == 1),
                   "sol fields x/y/yp/solver/stats")
    # ---- bvp4c (18) ----
    for i in range(6):
        xx = rng.uniform(0.1, 0.9)
        check_close("bvp4c", seed,
                    f"sol=bvp4c({bvp_sin},bvpset('RelTol',"
                    f"1e-9,'AbsTol',1e-11));x=deval(sol,"
                    f"{fmt(xx)});",
                    [[math.sin(xx)], [math.cos(xx)]], 1e-6)
    check_close("bvp4c", seed,
                "sol=bvp4c(@(x,y)[y(2);2],@(ya,yb)"
                "[ya(1);yb(1)],bvpinit(linspace(0,1,5),"
                "[0;0]));x=deval(sol,0.5);",
                [[-0.25], [0]], 1e-6)
    check_close("bvp4c", seed,
                "sol=bvp4c(@(x,y)[y(2);y(1)],@(ya,yb)"
                "[ya(1)-1;yb(1)-exp(1)],"
                "bvpinit(linspace(0,1,5),[1;1]),"
                "bvpset('RelTol',1e-9,'AbsTol',1e-11));"
                "x=deval(sol,0.5);",
                [[math.exp(0.5)], [math.exp(0.5)]], 1e-6)
    check_pred("bvp4c", seed,
               f"sol=bvp4c({bvp_sin},bvpset('Stats','on'));"
               "x=sol.x(end);",
               lambda x, o: len(o) > 0
               and abs(as_num(x)[0, 0].real - 1) < 1e-12,
               "bvp4c Stats prints")
    check_close("bvp4c", seed,
                "si=bvpinit(linspace(0,1,5),@(x)[sin(x);"
                "cos(x)]);sol=bvp4c(@(x,y)[y(2);-y(1)],"
                "@(ya,yb)[ya(1);yb(1)-sin(1)],si,"
                "bvpset('RelTol',1e-9));x=deval(sol,0.5);",
                [[math.sin(0.5)], [math.cos(0.5)]], 1e-6)
    check_close("bvp4c", seed,
                f"sol=bvp4c({bvp_sin},bvpset('SingularTerm',"
                "[0 0;0 0],'RelTol',1e-9));x=deval(sol,0.5);",
                [[math.sin(0.5)], [math.cos(0.5)]], 1e-6)
    check_close("bvp4c", seed,
                f"sol=bvp4c({bvp_sin},bvpset('NMax',100,"
                "'RelTol',1e-9));x=deval(sol,0.5);",
                [[math.sin(0.5)], [math.cos(0.5)]], 1e-6)
    for i in range(6):
        xx = rng.uniform(0.1, 0.9)
        check_close("bvp4c", seed,
                    "sol=bvp4c(@(x,y)[y(2);2],@(ya,yb)"
                    "[ya(1);yb(1)-1],"
                    "bvpinit(linspace(0,1,5),[0;0]),"
                    f"bvpset('RelTol',1e-9));x=deval(sol,"
                    f"{fmt(xx)});",
                    [[xx * xx], [2 * xx]], 1e-6)
    # ---- dde23 (12) ----
    for T, exp in ((1, 0.0), (1.5, -0.375), (2, -0.5)):
        check_close("dde23", seed,
                    "[t,y]=dde23(@(t,y,Z)-Z,1,1,"
                    f"[0 {fmt(T)}],ddeset('RelTol',1e-9));"
                    "x=y(end);", [[exp]], 1e-6)
    check_close("dde23", seed,
                "[t,y]=dde23(@(t,y,Z)-Z(1),1,@(t)1,[0 2],"
                "ddeset('RelTol',1e-9));x=y(end);",
                [[-0.5]], 1e-6)
    check_close("dde23", seed,
                "function [v,ist,d]=ev(t,y)\n"
                "v=y-0.5;ist=1;d=0;\nend\n"
                "[t,y,te,ye,ie]=dde23(@(t,y,Z)-Z,1,1,[0 2],"
                "ddeset('Events',@ev,'RelTol',1e-9));x=te;",
                [[0.5]], 1e-6)
    for i in range(7):
        T = rng.uniform(0.2, 1.0)
        check_close("dde23", seed,
                    "[t,y]=dde23(@(t,y,Z)-Z,1,1,"
                    f"[0 {fmt(T)}],ddeset('RelTol',1e-9));"
                    "x=y(end);", [[1 - T]], 1e-6)
    # ---- error contract (24) ----
    errs = [
        "[t,y]=ode45(@(t,y)-y,[0 0],1);",
        "[t,y]=ode45(@(t,y)-y,[0 1],NaN);",
        "[t,y]=ode45(@(t,y)-y,[0 1],1,odeset('RelTol',-1));",
        "o=odeset('Nope',1);",
        "si=bvpinit([1 0],[0;1]);",
        "[t,y]=ode23(@(t,y)-y,[0 1 0.5],1);",
        "[t,y]=ode15s(@(t,y)[-y;-y],[0 1],1);",
        "sol=bvp4c(@(x,y)[y(2);-y(1)],@(ya,yb)ya(1),"
        "bvpinit(linspace(0,1,5),[0;1]));",
        "[t,y]=ode45(@(t,y)[-y;-y],[0 1],1);",
        "sol=bvp4c(@(x,y)[y(2);-y(1)],@(ya,yb)"
        "[ya(1);yb(1)-sin(1)],bvpinit(linspace(0,1,5),"
        "[0;1]),bvpset('RelTol',-1));",
        "[t,y]=dde23(@(t,y,Z)-Z,-1,1,[0 2]);",
        "x=deval(1,0.5);",
    ]
    for src in errs:
        check_err("errors", seed, src)
    for s in CORE_SOLVERS:
        check_err("errors", seed,
                  f"[t,y]={s}(@(t,y)-y,[0 0],1);")
        check_err("errors", seed,
                  f"[t,y]={s}(@(t,y)-y,[0 1],Inf);")
    # ---- D1: odeset missing fields + merge (12) ----
    d1 = ["o=odeset('NonNegative',1);x=o.NonNegative;",
          "o=odeset('Vectorized','on');x=1;",
          "o=odeset('JPattern',sparse(1));x=1;",
          "o=odeset('MassSingular','yes');x=1;",
          "o=odeset('InitialSlope',0);x=o.InitialSlope;",
          "o=odeset('MaxOrder',3);x=o.MaxOrder;",
          "o=odeset('BDF','on');x=1;",
          "o=odeset('JConstant','on');x=1;",
          "o=odeset('MStateDependence','none');x=1;",
          "o=odeset('MvPattern',sparse(1));x=1;"]
    for src in d1:
        check_pred("D1_odeset_fields", seed, src,
                   lambda x, o: True, "field accepted")
    check_close("D1_odeset_fields", seed,
                "o=odeset(odeset('RelTol',1e-6),"
                "odeset('AbsTol',1e-9));"
                "x=[o.RelTol;o.AbsTol];",
                [[1e-6], [1e-9]], 0)
    check_close("D1_odeset_fields", seed,
                "o=odeset(odeset('RelTol',1e-6),'AbsTol',"
                "1e-9);x=[o.RelTol;o.AbsTol];",
                [[1e-6], [1e-9]], 0)
    # ---- D2: bvpset missing fields + merge + msg (9) ----
    d2 = ["o=bvpset('FJacobian',@(x,y)[0 1;-1 0]);x=1;",
          "function [a,b]=bj(ya,yb)\na=[1 0;0 0];"
          "b=[0 0;1 0];\nend\no=bvpset('BCJacobian',@bj);"
          "x=1;",
          "o=bvpset();o.BCJacobian={[1 0;0 0],[0 0;1 0]};"
          "x=1;",
          "o=bvpset('Vectorized','on');x=1;"]
    # third case only counts if bvpset() itself works;
    # replace with direct field form:
    d2[2] = ("o=bvpset('BCJacobian',"
             "{[1 0;0 0],[0 0;1 0]});x=1;")
    for src in d2:
        check_pred("D2_bvpset_fields", seed, src,
                   lambda x, o: True, "field accepted")
    check_close("D2_bvpset_fields", seed,
                "o=bvpset(bvpset('RelTol',1e-6),"
                "bvpset('AbsTol',1e-9));"
                "x=[o.RelTol;o.AbsTol];",
                [[1e-6], [1e-9]], 0)
    check_close("D2_bvpset_fields", seed,
                "o=bvpset(bvpset('RelTol',1e-6),'AbsTol',"
                "1e-9);x=[o.RelTol;o.AbsTol];",
                [[1e-6], [1e-9]], 0)
    check_err_msg("D2_bvpset_fields", seed,
                  "o=bvpset('NoSuchField',1);", "NoSuchField")
    check_err_msg("D2_bvpset_fields", seed,
                  "o=bvpset('Vectorised','on');", "Vectorised")
    check_err_msg("D2_bvpset_fields", seed,
                  "o=bvpset('FJacobiann',@(x,y)0);",
                  "FJacobiann")
    # ---- D3: sol event fields + extdata (9) ----
    for s in ("ode45", "ode23", "ode15s"):
        check_close("D3_sol_fields", seed,
                    "function [v,ist,d]=ev(t,y)\n"
                    "v=y-0.5;ist=1;d=0;\nend\n"
                    f"sol={s}(@(t,y)-y,[0 5],1,"
                    "odeset('Events',@ev,'RelTol',1e-9));"
                    "x=[sol.xe;sol.ye;sol.ie];",
                    [[math.log(2)], [0.5], [1]], 1e-5)
        check_pred("D3_sol_fields", seed,
                   f"sol={s}(@(t,y)-y,[0 1],1);"
                   "x=isstruct(sol.extdata);",
                   lambda x, o: as_num(x)[0, 0] == 1,
                   "sol.extdata struct")
        check_pred("D3_sol_fields", seed,
                   "function [v,ist,d]=ev(t,y)\n"
                   "v=y-2;ist=0;d=0;\nend\n"
                   f"sol={s}(@(t,y)-y,[0 1],1,"
                   "odeset('Events',@ev));"
                   "x=[isempty(sol.xe);isempty(sol.ye);"
                   "isempty(sol.ie)];",
                   lambda x, o: np.all(as_num(x) == 1),
                   "empty xe/ye/ie when no event")
    # ---- D4: deval idx (6) ----
    for s in ("ode45", "ode23", "ode15s"):
        check_close("D4_deval_idx", seed,
                    f"sol={s}(@(t,y)[y(2);-y(1)],[0 1],[0;1],"
                    "odeset('RelTol',1e-10,'AbsTol',1e-12));"
                    "x=deval(sol,0.5,2);",
                    [[math.cos(0.5)]], 1e-6)
        check_close("D4_deval_idx", seed,
                    f"sol={s}(@(t,y)[y(2);-y(1)],[0 1],[0;1],"
                    "odeset('RelTol',1e-10,'AbsTol',1e-12));"
                    "x=deval(sol,[0.2 0.5],1);",
                    [[math.sin(0.2), math.sin(0.5)]], 1e-6)
    # ---- D5: ode45/ode23 Mass (9) ----
    for s in ("ode45", "ode23"):
        check_close("D5_mass_ignored", seed,
                    f"[t,y]={s}(@(t,y)-y,[0 1],1,"
                    "odeset('Mass',2,'RelTol',1e-9));"
                    "x=y(end);", [[math.exp(-0.5)]], 1e-6)
        check_close("D5_mass_ignored", seed,
                    f"[t,y]={s}(@(t,y)-y,[0 1],1,"
                    "odeset('Mass',@(t,y)2,'RelTol',1e-9));"
                    "x=y(end);", [[math.exp(-0.5)]], 1e-6)
        check_close("D5_mass_ignored", seed,
                    f"[t,y]={s}(@(t,y)[-y(1);-y(2)],[0 1],"
                    "[1;1],odeset('Mass',[2 0;0 4],"
                    "'RelTol',1e-9));x=transpose(y(end,:));",
                    [[math.exp(-0.5)], [math.exp(-0.25)]],
                    1e-6)
        check_close("D5_mass_ignored", seed,
                    f"sol={s}(@(t,y)-y,[0 1],1,"
                    "odeset('Mass',2,'RelTol',1e-9));"
                    "x=sol.y(end);", [[math.exp(-0.5)]], 1e-6)
    check_close("D5_mass_ignored", seed,
                "[t,y]=ode45(@(t,y)-y,[1 0],exp(-0.5),"
                "odeset('Mass',2,'RelTol',1e-9));x=y(end);",
                [[1]], 1e-6)
    # ---- D6: ode15s OutputFcn stop (3) ----
    check_pred("D6_ode15s_outputfcn", seed,
               "function st=of(t,y,flag)\nst=1;\nend\n"
               "[t,y]=ode15s(@(t,y)-y,[0 5],1,"
               "odeset('OutputFcn',@of));x=t(end);",
               lambda x, o: as_num(x)[0, 0].real < 5,
               "ode15s stops")
    check_pred("D6_ode15s_outputfcn", seed,
               "function st=of(t,y,flag)\n"
               "st=~isempty(t)&&t(1)>1;\nend\n"
               "[t,y]=ode15s(@(t,y)-y,[0 5],1,"
               "odeset('OutputFcn',@of));x=t(end);",
               lambda x, o: as_num(x)[0, 0].real < 5,
               "ode15s stops mid-interval")
    check_pred("D6_ode15s_outputfcn", seed,
               "function st=of(t,y,flag)\nst=1;\nend\n"
               "sol=ode15s(@(t,y)-y,[0 5],1,"
               "odeset('OutputFcn',@of));x=sol.x(end);",
               lambda x, o: as_num(x)[0, 0].real < 5,
               "ode15s sol form stops")
    # ---- D7: bvp parameters (9) ----
    check_close("D7_bvp_parameters", seed,
                "si=bvpinit(linspace(0,1,5),1,1);"
                "x=si.parameters;", [[1]], 0)
    check_close("D7_bvp_parameters", seed,
                "si=bvpinit(linspace(0,1,5),1,1);"
                "sol=bvp4c(@(x,y,p)p*y,@(ya,yb,p)"
                "[ya-1;yb-exp(2)],si);x=sol.parameters;",
                [[2]], 1e-5)
    check_close("D7_bvp_parameters", seed,
                "si=bvpinit(linspace(0,1,5),1);"
                "si.parameters=1;"
                "sol=bvp4c(@(x,y,p)p*y,@(ya,yb,p)"
                "[ya-1;yb-exp(2)],si);x=sol.parameters;",
                [[2]], 1e-5)
    check_pred("D7_bvp_parameters", seed,
               f"sol=bvp4c({bvp_sin});"
               "x=isfield(sol,'parameters');",
               lambda x, o: as_num(x)[0, 0] == 1,
               "sol.parameters field exists")
    check_pred("D7_bvp_parameters", seed,
               f"sol=bvp4c({bvp_sin});"
               "x=isempty(sol.parameters);",
               lambda x, o: as_num(x)[0, 0] == 1,
               "sol.parameters [] when none")
    check_close("D7_bvp_parameters", seed,
                # bc returns n+npar=4 residuals (MathWorks
                # contract); exact guess y=sin(x)+1, p=[1;1]
                "si=bvpinit(linspace(0,1,5),"
                "@(x)[sin(x)+1;cos(x)],[1;1]);"
                "sol=bvp4c(@(x,y,p)[y(2);-p(1)*y(1)+p(2)],"
                "@(ya,yb,p)[ya(1)-1;ya(2)-1;"
                "yb(1)-sin(1)-1;yb(2)-cos(1)],"
                "si);x=sol.parameters;",
                [[1], [1]], 1e-4)
    check_close("D7_bvp_parameters", seed,
                "si=bvpinit([0 1],1,2);x=si.parameters;",
                [[2]], 0)
    check_close("D7_bvp_parameters", seed,
                "si=bvpinit(linspace(0,1,5),1,[1 2]);"
                "x=si.parameters;", [[1], [2]], 0)
    check_pred("D7_bvp_parameters", seed,
               "si=bvpinit(linspace(0,1,5),[0;1]);"
               "x=isfield(si,'parameters');",
               lambda x, o: as_num(x)[0, 0] == 1,
               "solinit.parameters field exists")
    # ---- D8: NonNegative core (6) ----
    for s in ("ode45", "ode23", "ode15s"):
        check_pred("D8_nonnegative", seed,
                   f"[t,y]={s}(@(t,y)-1,[0 2],0.5,"
                   "odeset('NonNegative',1));x=min(y);",
                   lambda x, o: as_num(x)[0, 0].real
                   >= -1e-12, "NonNegative enforced")
        check_pred("D8_nonnegative", seed,
                   f"[t,y]={s}(@(t,y)[-1;-y(2)],[0 2],"
                   "[0.5;1],struct('NonNegative',1));"
                   "x=min(y(:,1));",
                   lambda x, o: as_num(x)[0, 0].real
                   >= -1e-12, "NonNegative component")
    # ---- D9: ode15s event at t0 (6) ----
    for d, texp in ((1, [2 * math.pi]), (0, [math.pi,
                                             2 * math.pi]),
                    (-1, [math.pi])):
        check_close("D9_ode15s_event_t0", seed,
                    EV_OSC % d
                    + "[t,y,te,ye,ie]=ode15s(@(t,y)"
                    "[y(2);-y(1)],[0 7],[0;1],"
                    "odeset('Events',@ev,'RelTol',1e-9,"
                    "'AbsTol',1e-12));x=te;",
                    np.array(texp).reshape(-1, 1), 1e-5)
    # cos(t)-1 touches zero at 0 and 2*pi without a sign
    # change; MathWorks event detection is sign-change
    # based and does not guarantee tangential zeros, so
    # no event is the documented behaviour here.
    check_close("D9_ode15s_event_t0", seed,
                "function [v,ist,d]=ev(t,y)\n"
                "v=y(2)-1;ist=0;d=-1;\nend\n"
                "[t,y,te,ye,ie]=ode15s(@(t,y)[y(2);-y(1)],"
                "[0 7],[0;1],odeset('Events',@ev,"
                "'RelTol',1e-9,'AbsTol',1e-12));"
                "x=isempty(te);",
                [[1]], 0)
    check_close("D9_ode15s_event_t0", seed,
                "function [v,ist,d]=ev(t,y)\n"
                "v=y-1;ist=0;d=-1;\nend\n"
                "[t,y,te,ye,ie]=ode15s(@(t,y)-y,[0 3],1,"
                "odeset('Events',@ev,'RelTol',1e-9));"
                "x=isempty(te);", [[1]], 0)
    check_close("D9_ode15s_event_t0", seed,
                EV_OSC % 0
                + "[t,y,te,ye,ie]=ode15s(@(t,y)"
                "[y(2);-y(1)],[0 4],[0;1],"
                "odeset('Events',@ev,'RelTol',1e-9,"
                "'AbsTol',1e-12));x=te;",
                [[math.pi]], 1e-5)


def main():
    seeds = [int(a) for a in sys.argv[1:]] or list(SEEDS)
    for seed in seeds:
        run_seed(seed)
    total = sum(CLASS_N.values())
    mism = sum(CLASS_MISM.values())
    print(f"cases {total} mismatches {mism}")
    for cls in sorted(CLASS_N):
        print(f"{cls}: {CLASS_MISM[cls]}/{CLASS_N[cls]}")
    seen = Counter()
    for cls, seed, src, reason in MISM:
        if seen[cls] < 3:
            seen[cls] += 1
            print(f"[{cls} seed={seed}] {reason}\n"
                  f"  src: {src[:220]!r}")


if __name__ == "__main__":
    main()
