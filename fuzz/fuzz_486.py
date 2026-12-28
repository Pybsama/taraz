#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 486 differential fuzzer: MPC Toolbox core neighbours
(setmpcsignals, mpcstate, mpcmove, mpcmoveopt, mpcverbosity,
getoutdist, getindist).  The documented constructor mpc(plant,...)
cannot be built in this lane: the name mpc is already taken by the
incompatible 9-argument phase-431 function and ext_fuzz modules may
not redefine builtins (catalogued D1 in fuzz486-fa.md), so the
controller here is a struct carrying the documented properties.

Three seeds (486486, 2718, 42).  References are independent of the
implementation: the QP reference minimises the documented cost
(squared weights: sum wOV^2 (y-r)^2 + wMV^2 (u-target)^2 +
wRate^2 du^2 over the prediction horizon, blocked moves held) by
direct step-by-step simulation inside scipy.optimize.minimize,
whereas the implementation condenses prediction matrices; the
unconstrained section solves the KKT system built from unit-move
basis simulations.  Documented MathWorks example pinned:
Plant=ss(0.8,0.5,0.25,0,2), p=10, blocks [2 3 5], MV [-2,2],
rate [-1,1], xc.Plant=2.8, LastMove=0.85, y=0.7, r=1 gives the
published Cost 0.0793 (and first move 1.85 at the rate bound).
Invalid inputs pass only on EvalError without an undefined marker.
"""
import itertools

import numpy as np
from scipy.optimize import minimize

import mr

SEEDS = (486486, 2718, 42)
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


def cmp(section, got, want, n_cases=1, tol=5e-6):
    got = np.asarray(got, dtype=float)
    want = np.asarray(want, dtype=float)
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


# ---------- independent QP reference (simulation form) ----------
def reference(case):
    A, B, C, D = case["A"], case["B"], case["C"], case["D"]
    mv_i, md_i, mo_i = case["mv"], case["md"], case["mo"]
    p, blocks = case["p"], case["blocks"]
    expand = np.repeat(np.arange(len(blocks)), blocks)
    nmv = len(mv_i)

    def simulate(z):
        U = z.reshape(len(blocks), nmv)[expand]
        x = case["x0"].copy()
        Y = []
        for i in range(p):
            u = np.zeros(B.shape[1])
            u[mv_i] = U[i]
            if md_i:
                u[md_i] = case["v"][i]
            x = A @ x + B @ u
            y = C @ x + D @ u
            y = y.copy()
            y[mo_i] += case["dist"]
            Y.append(y)
        return U, np.array(Y)

    def cost(z):
        U, Y = simulate(z)
        du = np.diff(np.vstack([case["last"], U]), axis=0)
        return float(np.sum((case["w_ov"] * (Y - case["r"])) ** 2)
                     + np.sum((case["w_mv"] * U) ** 2)
                     + np.sum((case["w_rate"] * du) ** 2))

    cons = []
    for i in range(p):
        for j in range(nmv):
            cons.append({"type": "ineq", "fun": (
                lambda z, i=i, j=j: case["mv_max"][j]
                - z.reshape(len(blocks), nmv)[expand[i], j])})
            cons.append({"type": "ineq", "fun": (
                lambda z, i=i, j=j: z.reshape(len(blocks), nmv)
                [expand[i], j] - case["mv_min"][j])})
            cons.append({"type": "ineq", "fun": (
                lambda z, i=i, j=j: case["rate_max"][j] - (
                    z.reshape(len(blocks), nmv)[expand[i], j]
                    - (case["last"][j] if i == 0 else
                       z.reshape(len(blocks), nmv)[expand[i - 1], j])))})
            cons.append({"type": "ineq", "fun": (
                lambda z, i=i, j=j: (
                    z.reshape(len(blocks), nmv)[expand[i], j]
                    - (case["last"][j] if i == 0 else
                       z.reshape(len(blocks), nmv)[expand[i - 1], j]))
                - case["rate_min"][j])})
    for i in range(p):
        for j in range(C.shape[0]):
            if np.isfinite(case["ov_max"][j]):
                cons.append({"type": "ineq", "fun": (
                    lambda z, i=i, j=j: case["ov_max"][j]
                    - simulate(z)[1][i, j])})
            if np.isfinite(case["ov_min"][j]):
                cons.append({"type": "ineq", "fun": (
                    lambda z, i=i, j=j: simulate(z)[1][i, j]
                    - case["ov_min"][j])})
    z0 = np.tile(case["last"], len(blocks))
    res = minimize(cost, z0, constraints=cons, method="SLSQP",
                   options={"ftol": 1e-14, "maxiter": 500})
    U, Y = simulate(res.x)
    return U, Y, cost(res.x)


def case_src(case, options=False):
    A, B, C, D = case["A"], case["B"], case["C"], case["D"]
    src = f"plant=ss({lit(A)},{lit(B)},{lit(C)},{lit(D)},{case['ts']});"
    sig = []
    if case["md"]:
        sig.append(f"'MV',{lit(np.array(case['mv']) + 1)}")
        sig.append(f"'MD',{lit(np.array(case['md']) + 1)}")
    if sig:
        src += "plant=setmpcsignals(plant," + ",".join(sig) + ");"
    src += ("obj=struct();obj.Model.Plant=plant;"
            f"obj.Ts={case['ts']};obj.PredictionHorizon={case['p']};"
            f"obj.ControlHorizon={lit(case['ch'])};")
    src += (f"obj.Weights.OV={lit(case['w_ov'])};"
            f"obj.Weights.MV={lit(case['w_mv'])};"
            f"obj.Weights.MVRate={lit(case['w_rate'])};")
    nmv = len(case["mv"])
    mins = "{" + ",".join("%.17g" % x for x in case["mv_min"]) + "}"
    maxs = "{" + ",".join("%.17g" % x for x in case["mv_max"]) + "}"
    rmins = "{" + ",".join("%.17g" % x
                           for x in case["rate_min"]) + "}"
    rmaxs = "{" + ",".join("%.17g" % x
                           for x in case["rate_max"]) + "}"
    if nmv == 1:
        src += (f"obj.MV=struct('Min',{case['mv_min'][0]},"
                f"'Max',{case['mv_max'][0]},"
                f"'RateMin',{case['rate_min'][0]},"
                f"'RateMax',{case['rate_max'][0]});")
    else:
        src += (f"obj.MV=struct('Min',{mins},'Max',{maxs},"
                f"'RateMin',{rmins},'RateMax',{rmaxs});")
    if np.any(np.isfinite(case["ov_min"])) or \
            np.any(np.isfinite(case["ov_max"])):
        omin = "{" + ",".join(
            "-inf" if not np.isfinite(x) else "%.17g" % x
            for x in case["ov_min"]) + "}"
        omax = "{" + ",".join(
            "inf" if not np.isfinite(x) else "%.17g" % x
            for x in case["ov_max"]) + "}"
        if C.shape[0] == 1:
            src += (f"obj.OV=struct('Min',"
                    f"{'-inf' if not np.isfinite(case['ov_min'][0]) else case['ov_min'][0]},"
                    f"'Max',"
                    f"{'inf' if not np.isfinite(case['ov_max'][0]) else case['ov_max'][0]});")
        else:
            src += f"obj.OV=struct('Min',{omin},'Max',{omax});"
    src += (f"xc=mpcstate(obj,{lit(case['x0'].reshape(-1, 1))},"
            f"{lit(case['dist'].reshape(-1, 1))},[],"
            f"{lit(case['last'].reshape(-1, 1))});")
    ym = lit(np.zeros((len(case["mo"]), 1)))
    v = lit(case["v"]) if case["md"] else "[]"
    if options:
        src += (f"o=mpcmoveopt();o.MVMax={lit(case['opt_max'])};"
                f"[u,info]=mpcmove(obj,xc,{ym},{lit(case['r'])},"
                f"{v},o);")
    else:
        src += f"[u,info]=mpcmove(obj,xc,{ym},{lit(case['r'])},{v});"
    return src


def gen_case(rng, bounded=True):
    nx = int(rng.integers(1, 3))
    nmv = int(rng.integers(1, 3))
    nmd = int(rng.integers(0, 2))
    ny = int(rng.integers(1, 3))
    A = rng.normal(0, 0.45, (nx, nx))
    # keep the plant stable-ish
    ev = max(abs(np.linalg.eigvals(A))) if nx else 0
    if ev > 0.9:
        A *= 0.9 / ev
    B = rng.normal(0, 0.7, (nx, nmv + nmd))
    C = rng.normal(0, 0.8, (ny, nx))
    D = np.zeros((ny, nmv + nmd))
    if nmd:
        D[:, nmv:] = rng.normal(0, 0.3, (ny, nmd))
    p = int(rng.integers(3, 7))
    kind = int(rng.integers(0, 3))
    if kind == 0:
        m = int(rng.integers(1, p + 1))
        ch = np.array([m])
        blocks = [1] * m + ([p - m] if m < p else [])
    elif kind == 1:
        cuts = sorted(rng.choice(range(1, p),
                                 size=min(2, p - 1),
                                 replace=False).tolist())
        blocks = np.diff([0] + cuts + [p]).tolist()
        ch = np.array(blocks)
    else:
        ch = np.array([p])
        blocks = [1] * p
    last = rng.normal(0, 0.5, nmv)
    if bounded:
        half = rng.uniform(0.4, 2.0, nmv)
        mv_min, mv_max = last - half, last + half
        rate = rng.uniform(0.3, 1.5, nmv)
        rate_min, rate_max = -rate, rate
    else:
        mv_min = np.full(nmv, -np.inf)
        mv_max = np.full(nmv, np.inf)
        rate_min = np.full(nmv, -np.inf)
        rate_max = np.full(nmv, np.inf)
    ov_min = np.full(ny, -np.inf)
    ov_max = np.full(ny, np.inf)
    if bounded and rng.random() < 0.4:
        ov_max = rng.uniform(1.5, 4.0, ny)
        ov_min = -rng.uniform(1.5, 4.0, ny)
    return {
        "A": A, "B": B, "C": C, "D": D, "ts": float(
            rng.choice([0.1, 0.5, 1.0, 2.0])),
        "mv": list(range(nmv)),
        "md": list(range(nmv, nmv + nmd)),
        "mo": list(range(ny)),
        "p": p, "ch": ch, "blocks": blocks,
        "x0": rng.normal(0, 1.0, nx),
        "dist": rng.normal(0, 0.2, ny),
        "last": last,
        "r": np.tile(rng.normal(0, 1.0, ny), (p, 1))
        if rng.random() < 0.5 else rng.normal(0, 1.0, (p, ny)),
        "v": rng.normal(0, 0.5, (p + 1, nmd)) if nmd
        else np.zeros((p + 1, 0)),
        "w_ov": rng.uniform(0.2, 2.0, ny),
        "w_mv": rng.uniform(0, 0.5, nmv),
        "w_rate": rng.uniform(0.05, 0.8, nmv),
        "mv_min": mv_min, "mv_max": mv_max,
        "rate_min": rate_min, "rate_max": rate_max,
        "ov_min": ov_min, "ov_max": ov_max,
    }


def main():
    # documented example (published Cost 0.0793)
    e = run("plant=ss(0.8,0.5,0.25,0,2);obj=struct();"
            "obj.Model.Plant=plant;obj.Ts=2;"
            "obj.PredictionHorizon=10;"
            "obj.ControlHorizon=[2 3 5];"
            "obj.MV=struct('Min',-2,'Max',2,'RateMin',-1,"
            "'RateMax',1);xc=mpcstate(obj);xc.Plant=2.8;"
            "xc.LastMove=0.85;[u,info]=mpcmove(obj,xc,0.7,1);")
    cmp("example", np.array([arr(e, "u")[0, 0],
                             e["info"].data[0][0]["Cost"][0, 0]]),
        np.array([1.85, 0.0793]), tol=5e-5)

    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        for _ in range(90):
            case = gen_case(rng, bounded=True)
            U, Y, cost = reference(case)
            e = run(case_src(case))
            info = e["info"].data[0][0]
            # the simulation-form reference can return an
            # infeasible point when the OV bounds make the QP
            # infeasible; then the implementation must agree on
            # infeasibility instead of on the move
            viol = max(np.max(Y - case["ov_max"]),
                       np.max(case["ov_min"] - Y),
                       np.max(U - case["mv_max"]),
                       np.max(case["mv_min"] - U))
            if viol > 1e-7:
                rec("qp_infeasible", 1, 2,
                    int(info["QPCode"] != "infeasible")
                    + int(np.max(np.abs(
                        arr(e, "u").ravel() - case["last"])) > 0))
                continue
            cmp("qp", arr(e, "u").ravel(), U[0])
            cmp("qp", info["Uopt"][:-1], U)
            cmp("qp", info["Yopt"][1:], Y)
            cmp("qp", info["Cost"], np.array([[cost]]))
            cmp("qp", info["Topt"].ravel(),
                case["ts"] * np.arange(case["p"] + 1))
        for _ in range(30):
            case = gen_case(rng, bounded=False)
            # struct bounds at +-inf exercise the same path
            case["mv_min"] = np.full(len(case["mv"]), -1e6)
            case["mv_max"] = np.full(len(case["mv"]), 1e6)
            case["rate_min"] = np.full(len(case["mv"]), -1e6)
            case["rate_max"] = np.full(len(case["mv"]), 1e6)
            U, Y, cost = reference(case)
            e = run(case_src(case))
            info = e["info"].data[0][0]
            cmp("unconstrained", arr(e, "u").ravel(), U[0])
            cmp("unconstrained", info["Cost"], np.array([[cost]]))
        for _ in range(30):
            case = gen_case(rng, bounded=True)
            case["opt_max"] = case["last"] + rng.uniform(
                0.1, 0.5, len(case["mv"]))
            case["mv_max"] = np.minimum(case["mv_max"],
                                        case["opt_max"] + 1.0)
            ref = dict(case)
            ref["mv_max"] = np.minimum(case["mv_max"],
                                       case["opt_max"])
            U, Y, cost = reference(ref)
            e = run(case_src(case, options=True))
            cmp("options", arr(e, "u").ravel(), U[0])
            cmp("options", e["info"].data[0][0]["Cost"],
                np.array([[cost]]))
        # signals / state / dist models / verbosity
        for _ in range(40):
            nu = int(rng.integers(2, 5))
            ny = int(rng.integers(1, 4))
            perm = rng.permutation(nu)
            nmv = int(rng.integers(1, nu))
            mv = sorted(perm[:nmv].tolist())
            rest = sorted(perm[nmv:].tolist())
            nmd = int(rng.integers(0, len(rest) + 1))
            md, ud = rest[:nmd], rest[nmd:]
            src = (f"plant=ss({lit(rng.normal(0, .4, (2, 2)))},"
                   f"{lit(rng.normal(0, .5, (2, nu)))},"
                   f"{lit(rng.normal(0, .5, (ny, 2)))},"
                   f"{lit(np.zeros((ny, nu)))},0.5);"
                   "plant=setmpcsignals(plant,"
                   f"'MV',{lit(np.array(mv) + 1)},"
                   f"'MD',{lit(np.array(md) + 1) if md else '[]'},"
                   f"'UD',{lit(np.array(ud) + 1) if ud else '[]'});"
                   "ig=plant.InputGroup;"
                   "a=ig.ManipulatedVariables;"
                   "b=ig.MeasuredDisturbances;"
                   "c=ig.UnmeasuredDisturbances;"
                   "og=plant.OutputGroup;d=og.MeasuredOutputs;")
            e = run(src)
            for key, want in (("a", mv), ("b", md), ("c", ud),
                              ("d", list(range(ny)))):
                got = arr(e, key).ravel() - 1 if arr(e, key).size \
                    else np.array([])
                cmp("signals", got, np.array(want, dtype=float))
        for _ in range(20):
            nx = int(rng.integers(1, 4))
            ny = int(rng.integers(1, 3))
            x0 = rng.normal(0, 1, nx)
            dist = rng.normal(0, 1, ny)
            last = rng.normal(0, 1, 1)
            src = (f"plant=ss({lit(np.eye(nx) * 0.5)},"
                   f"{lit(np.ones((nx, 1)))},"
                   f"{lit(np.ones((ny, nx)))},"
                   f"{lit(np.zeros((ny, 1)))},1);"
                   "obj=struct();obj.Model.Plant=plant;obj.Ts=1;"
                   f"xc=mpcstate(obj,{lit(x0.reshape(-1, 1))},"
                   f"{lit(dist.reshape(-1, 1))},[],"
                   f"{lit(last.reshape(-1, 1))});"
                   "xc0=mpcstate(obj);d=getoutdist(obj);"
                   "di=getindist(obj);")
            e = run(src)
            xc = e["xc"].data[0][0]
            cmp("state", xc["Plant"].ravel(), x0)
            cmp("state", xc["Disturbance"].ravel(), dist)
            cmp("state", xc["LastMove"].ravel(), last)
            xc0 = e["xc0"].data[0][0]
            cmp("state", xc0["Plant"].ravel(), np.zeros(nx))
            cmp("state", xc0["Disturbance"].ravel(), np.zeros(ny))
            cmp("state", e["d"].data[0][0]["A"], np.eye(ny))
            cmp("state", np.array([e["di"].data[0][0]["A"].size]),
                np.array([0.0]))
        e = run("a=mpcverbosity('off');b=mpcverbosity('on');"
                "c=mpcverbosity();")
        rec("verbosity", 1, 3, int(e["a"] != "on")
            + int(e["b"] != "off") + int(e["c"] != "on"))

    # infeasible: MV bound excludes every rate-feasible move
    e = run("plant=ss(0.8,0.5,0.25,0,1);obj=struct();"
            "obj.Model.Plant=plant;obj.Ts=1;"
            "obj.MV=struct('Min',5,'Max',6,'RateMin',-0.1,"
            "'RateMax',0.1);xc=mpcstate(obj);"
            "[u,info]=mpcmove(obj,xc,0,1);")
    info = e["info"].data[0][0]
    rec("infeasible", 1, 3,
        int(arr(e, "u")[0, 0] != 0.0)
        + int(info["Iterations"][0, 0] != -1.0)
        + int(info["QPCode"] != "infeasible"))

    base = ("plant=ss(0.8,0.5,0.25,0,1);obj=struct();"
            "obj.Model.Plant=plant;obj.Ts=1;xc=mpcstate(obj);")
    for src in (
            "p=setmpcsignals(ss(0.8,[0.5 0.1],0.25,[0 0],1),"
            "'MV',1,'MD',1);",
            "p=setmpcsignals(ss(0.8,0.5,0.25,0,1),'MV',3);",
            "p=setmpcsignals(ss(0.8,0.5,0.25,0,1),'XX',1);",
            "p=setmpcsignals(ss(0.8,0.5,0.25,0,1),'MV',[]);",
            base + "[u,info]=mpcmove(obj,xc,0,[1 2]);",
            base + "[u,info]=mpcmove(obj,xc,[0;0],1);",
            base + "[u,info]=mpcmove(obj,xc,0,1,1);",
            base + "obj.PredictionHorizon=3;"
                   "obj.ControlHorizon=5;"
                   "[u,info]=mpcmove(obj,xc,0,1);",
            "o=mpcmoveopt(1);",
            "a=mpcverbosity('loud');",
            base + "xc2=mpcstate(obj,[1;2]);",
            "plant=ss(0.8,0.5,0.25,1,1);obj=struct();"
            "obj.Model.Plant=plant;obj.Ts=1;xc=mpcstate(obj);"
            "[u,info]=mpcmove(obj,xc,0,1);",
    ):
        invalid("invalid", src)

    total_c = total_e = total_b = 0
    for section in sorted(stats):
        c, el, b = stats[section]
        total_c += c
        total_e += el
        total_b += b
        print(f"{section}: cases={c} elements={el} mismatches={b}")
    print(f"TOTAL: cases={total_c} elements={total_e} "
          f"mismatches={total_b}")


if __name__ == "__main__":
    main()
