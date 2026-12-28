#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 606 Model Predictive Control Toolbox remainder.

Core MPC was built in step 486 and the constructor/estimator in
step 489; this step builds the documented-but-absent remainder
(24 names, all absent at lane start with 4,807 builtins):
mpcActiveSetSolver, mpcInteriorPointSolver,
mpcActiveSetOptions, mpcInteriorPointOptions, mpcqpsolver,
mpcqpsolverOptions, setCustomSolver, mpcmoveAdaptive,
mpcmoveMultiple, mpcmoveExplicit, generateExplicitRange,
generateExplicitOptions, generateExplicitMPC,
getCodeGenerationData, mpcmoveCodeGeneration,
nlmpcmoveCodeGeneration, nlmpc, nlmpcMultistage, nlmpcmove,
nlmpcmoveopt, validateFcns, getSimulationData, cloffset,
review.  Contracts from official MathWorks pages (QP forms
Ax<=b vs legacy Ax>=b with Linv, option defaults 200/50,
adaptive plant/nominal swap, explicit range structure,
code-generation data structures, nlmpc defaults p=10/m=2 and
squared-weight standard cost, cloffset zero with integrator
disturbance model).  Seeded fuzz (three seeds) against
independent references written separately here: brute-force
active-set enumeration for QP, analytic condensed prediction
matrices for linear moves, direct simulation + scipy for
nonlinear moves.  Twelve undocumented names rejected.
Deviations D1-D8 in fuzz606-fa.md; D1-D7 were pinned
expectedFailure here and closed in step 609
(ext_compat609.py, guard test_compat609.py), so the pins
below now pass as written -- except D6, whose pin
expectation was mathematically wrong for a static
disturbance model (exact closed-loop DC gain is 1, proved
by simulation in the step-609 guard) and is corrected
below.  D8 recorded without a pin.
"""
import itertools
import unittest

import numpy as np
from scipy.optimize import minimize

import mr

NAMES = ("mpcActiveSetSolver mpcInteriorPointSolver "
         "mpcActiveSetOptions mpcInteriorPointOptions "
         "mpcqpsolver mpcqpsolverOptions setCustomSolver "
         "mpcmoveAdaptive mpcmoveMultiple mpcmoveExplicit "
         "generateExplicitRange generateExplicitOptions "
         "generateExplicitMPC getCodeGenerationData "
         "mpcmoveCodeGeneration nlmpcmoveCodeGeneration "
         "nlmpc nlmpcMultistage nlmpcmove nlmpcmoveopt "
         "validateFcns getSimulationData cloffset review").split()
REJECTED = ("setmpc getmpc mpcblock createExplicitMPC "
            "mpcCustomSolver setnominal simoptions explicitMPC "
            "nlmpcOptions mpcMoveAdaptive mpcMoveExplicit "
            "validateFunction").split()


def env(src):
    return mr.run_source(src).env


def lit(x):
    x = np.atleast_2d(np.asarray(x, dtype=float))
    if x.size == 0:
        return "[]"
    return "[" + ";".join(
        " ".join(repr(float(v)) for v in row) for row in x) + "]"


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


def qp_reference(H, f, A, b, Aeq, beq):
    """Brute-force active-set enumeration (independent)."""
    n, m = len(f), A.shape[0]
    best = None
    for r in range(m + 1):
        for act in itertools.combinations(range(m), r):
            rows = [A[i] for i in act] + list(Aeq)
            rhs = [b[i] for i in act] + list(beq)
            if rows:
                M = np.array(rows)
                KKT = np.block([[H, M.T],
                                [M, np.zeros((len(rows),
                                              len(rows)))]])
                try:
                    sol = np.linalg.solve(KKT, np.r_[-f, rhs])
                except np.linalg.LinAlgError:
                    continue
                x, lam = sol[:n], sol[n:]
            else:
                x = np.linalg.solve(H, -f)
                lam = np.zeros(0)
            if m and np.max(A @ x - b) > 1e-8:
                continue
            if Aeq.shape[0] and np.max(
                    np.abs(Aeq @ x - beq)) > 1e-8:
                continue
            if len(act) and np.min(lam[:len(act)]) < -1e-8:
                continue
            cost = 0.5 * x @ H @ x + f @ x
            if best is None or cost < best[0] - 1e-12:
                lam_i = np.zeros(m)
                if act:
                    lam_i[list(act)] = lam[:len(act)]
                best = (cost, x, act, lam_i,
                        lam[len(act):] if Aeq.shape[0]
                        else np.zeros(0))
    return best


def linear_reference(a, b_, c, x0, uprev, ref, p, blocks,
                     wy, wu, wdu, umin, umax, dumin, dumax):
    """Condensed prediction by basis simulation (independent)."""
    nb = len(blocks)

    def unpack(z):
        U = np.zeros(p)
        s = 0
        for i, bb in enumerate(blocks):
            U[s:s + bb] = z[i]
            s += bb
        return U

    def sim(U):
        x, ys = x0, []
        for u in U:
            x = a * x + b_ * u
            ys.append(c * x)
        return np.array(ys)

    base = sim(np.zeros(p))
    S = np.zeros((p, nb))
    for j in range(nb):
        z = np.zeros(nb)
        z[j] = 1.0
        S[:, j] = sim(unpack(z)) - base

    def cost(z):
        U = unpack(z)
        du = np.diff(np.r_[uprev, U])
        return float(np.sum((wy * (base + S @ z - ref)) ** 2)
                     + np.sum((wu * U) ** 2)
                     + np.sum((wdu * du) ** 2))

    cons = []
    rows, rhs = [], []
    for i in range(nb):
        for sign, lim in ((1, dumax), (-1, -dumin)):
            if not np.isfinite(lim):
                continue
            row = np.zeros(nb)
            row[i] = sign
            cc = lim
            if i == 0:
                cc = lim + sign * uprev
            else:
                row[i - 1] = -sign
            rows.append(row)
            rhs.append(cc)
    if rows:
        Rm, rv = np.array(rows), np.array(rhs)
        cons.append({"type": "ineq",
                     "fun": lambda z: rv - Rm @ z,
                     "jac": lambda z: -Rm})
    res = minimize(cost, np.zeros(nb), method="SLSQP",
                   bounds=[(umin, umax)] * nb,
                   constraints=cons,
                   options={"maxiter": 500, "ftol": 1e-14})
    return res.x[0], cost(res.x)


class TestFuzz606(unittest.TestCase):
    def test_names_and_rejected(self):
        self.assertEqual(len(NAMES), 24)
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS, n)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS, n)
            e = env(f"s=exist('{n}');")
            self.assertEqual(float(get(e).ravel()[0]), 0.0, n)

    def test_documented_examples(self):
        # MathWorks mpcActiveSetSolver example: active 3,4
        e = env("[x,flag,iA,lam]=mpcActiveSetSolver("
                "[1 -1;-1 2],[-2;-6],"
                "[-1 0;0 -1;1 1;-1 2;2 1],[0;0;2;2;3],"
                "zeros(0,2),zeros(0,1),false(5,1),"
                "mpcActiveSetOptions); s=[x;flag]; t=iA;")
        np.testing.assert_allclose(
            get(e).ravel(), [2 / 3, 4 / 3, 1], atol=1e-9)
        np.testing.assert_allclose(
            get(e, "t").ravel(), [0, 0, 1, 1, 0], atol=0)
        # option defaults
        e = env("a=mpcActiveSetOptions; b=mpcInteriorPointOptions;"
                " c=mpcqpsolverOptions;"
                " s=[a.MaxIterations a.ConstraintTolerance "
                "b.MaxIterations b.OptimalityTolerance "
                "b.ComplementarityTolerance c.MaxIter "
                "c.FeasibilityTol];")
        np.testing.assert_allclose(
            get(e).ravel(),
            [200, 1e-6, 50, 1e-6, 1e-8, 200, 1e-6], atol=0)
        # cloffset documented zero; review stable
        e = env("s=cloffset(mpc(ss(exp(-0.2),1-exp(-0.2),1,0,0.2),0.2));"
                " r=review(mpc(ss(0.8,0.5,0.25,0,1)));"
                " t=[r.Stable r.MaxPoleMagnitude];")
        np.testing.assert_allclose(get(e).ravel(), [0], atol=1e-9)
        np.testing.assert_allclose(get(e, "t").ravel(),
                                   [1, 0.8], atol=1e-9)
        # nlmpc defaults and multistage simdata
        e = env("nl=nlmpc(4,2,1); ms=nlmpcMultistage(7,1,1);"
                " d=getSimulationData(ms);"
                " s=[nl.PredictionHorizon nl.ControlHorizon "
                "nl.Dimensions.States nl.Dimensions.Outputs "
                "ms.PredictionHorizon];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [10, 2, 4, 2, 7], atol=0)
        # explicit range dimensions: states nx+nmo=2
        e = env("obj=mpc(ss(0.8,0.5,0.25,0,1));"
                " r=generateExplicitRange(obj);"
                " s=[length(r.State.Min) length(r.Reference.Min) "
                "length(r.ManipulatedVariable.Min)];")
        np.testing.assert_allclose(get(e).ravel(), [2, 1, 1],
                                   atol=0)

    def test_fuzz(self):
        cases = 0
        elements = 0
        mismatches = []

        def check(cond, label):
            if not cond:
                mismatches.append(label)

        def close(got, want, label, tol=1e-6):
            nonlocal elements
            got = np.asarray(got, dtype=float)
            want = np.asarray(want, dtype=float)
            elements += want.size
            scale = np.maximum(1.0, np.abs(want))
            check(got.shape == want.shape
                  and np.all(np.abs(got - want) <= tol * scale),
                  f"{label}: got {got} want {want}")

        for seed in (606606, 2718, 42):
            rng = np.random.default_rng(seed)

            # ---- QP solvers vs enumeration ----
            for trial in range(40):
                cases += 1
                n = int(rng.integers(1, 5))
                m = int(rng.integers(0, 8))
                R = rng.normal(size=(n, n))
                H = R.T @ R + n * np.eye(n)
                f = rng.normal(size=n)
                A = rng.normal(size=(m, n)) if m \
                    else np.zeros((0, n))
                x_feas = rng.normal(size=n)
                b = A @ x_feas + rng.uniform(0, 1.5, m) \
                    if m else np.zeros(0)
                neq = int(rng.integers(0, 2)) if n > 1 else 0
                Aeq = rng.normal(size=(neq, n)) if neq \
                    else np.zeros((0, n))
                beq = Aeq @ x_feas if neq else np.zeros(0)
                ref = qp_reference(H, f, A, b, Aeq, beq)
                solver = ("mpcActiveSetSolver" if trial % 2 == 0
                          else "mpcInteriorPointSolver")
                opts = ("mpcActiveSetOptions"
                        if trial % 2 == 0
                        else "mpcInteriorPointOptions")
                warm = (f"false({m},1)" if trial % 2 == 0
                        else lit(np.zeros((n, 1))))
                e = env(f"[x,flag,third,lam]={solver}("
                        f"{lit(H)},{lit(f.reshape(-1,1))},"
                        f"{lit(A) if m else f'zeros(0,{n})'},"
                        f"{lit(b.reshape(-1,1)) if m else 'zeros(0,1)'},"
                        f"{lit(Aeq) if neq else f'zeros(0,{n})'},"
                        f"{lit(beq.reshape(-1,1)) if neq else 'zeros(0,1)'},"
                        f"{warm},{opts}); s=x; t=flag;"
                        f" u=lam.ineqlin;")
                close(get(e).ravel(), ref[1], f"qp{seed}-{trial}")
                close(get(e, "t").ravel(), [1.0],
                      f"qpflag{seed}-{trial}")
                close(get(e, "u").ravel(), ref[3],
                      f"qplam{seed}-{trial}", tol=1e-5)
                if trial % 2 == 0:
                    ia = np.zeros(m)
                    if ref[2]:
                        ia[list(ref[2])] = 1.0
                    # degenerate actives may add tight rows;
                    # compare only that reference actives are on
                    got_ia = np.asarray(
                        e["third"], dtype=float).ravel()
                    elements += m
                    check(np.all(got_ia[ia > 0] > 0),
                          f"qpia{seed}-{trial}")

            # infeasible QP
            for trial in range(3):
                cases += 1
                e = env("[x,flag]=mpcActiveSetSolver(2,0,"
                        "[1;-1],[-1;-1],zeros(0,1),zeros(0,1),"
                        "false(2,1),mpcActiveSetOptions); s=flag;")
                close(get(e).ravel(), [-2.0], f"qpinf{seed}")

            # ---- legacy mpcqpsolver (Ax>=b, Linv) ----
            for trial in range(16):
                cases += 1
                n = int(rng.integers(1, 4))
                m = int(rng.integers(1, 6))
                R = rng.normal(size=(n, n))
                H = R.T @ R + n * np.eye(n)
                f = rng.normal(size=n)
                A = rng.normal(size=(m, n))
                x_feas = rng.normal(size=n)
                b = A @ x_feas + rng.uniform(0, 1.5, m)
                ref = qp_reference(H, f, A, b,
                                   np.zeros((0, n)), np.zeros(0))
                L = np.linalg.cholesky(H)
                Linv = np.linalg.inv(L)
                e = env(f"[x,flag]=mpcqpsolver({lit(Linv)},"
                        f"{lit(f.reshape(-1,1))},{lit(-A)},"
                        f"{lit((-b).reshape(-1,1))},[],[],"
                        f"false({m},1),mpcqpsolverOptions); s=x;")
                close(get(e).ravel(), ref[1],
                      f"legacy{seed}-{trial}")

            # ---- linear moves: adaptive/multiple/explicit/
            # codegen vs condensed reference ----
            for trial in range(12):
                cases += 1
                a = float(rng.uniform(-0.9, 0.95))
                b_ = float(rng.uniform(0.2, 1.2)) \
                    * rng.choice([-1, 1])
                c = float(rng.uniform(0.2, 1.5))
                p = int(rng.integers(3, 7))
                mlen = int(rng.integers(1, p))
                blocks = [1] * mlen + [p - mlen]
                x0 = float(rng.normal())
                uprev = float(rng.normal(0, 0.5))
                refv = float(rng.normal())
                wy = float(rng.uniform(0.3, 3))
                wu = float(rng.uniform(0, 0.5))
                wdu = float(rng.uniform(0.01, 0.6))
                umin, umax = -float(rng.uniform(0.5, 3)), \
                    float(rng.uniform(0.5, 3))
                dumin, dumax = -float(rng.uniform(0.3, 2)), \
                    float(rng.uniform(0.3, 2))
                want_u, _ = linear_reference(
                    a, b_, c, x0, uprev, refv, p, blocks,
                    wy, wu, wdu, umin, umax, dumin, dumax)
                plant = f"ss({a!r},{b_!r},{c!r},0,1)"
                base = (f"plant={plant};"
                        f" obj=mpc(plant,1,{p},{mlen});"
                        f" obj.MV=struct('Min',{umin!r},"
                        f"'Max',{umax!r},'RateMin',{dumin!r},"
                        f"'RateMax',{dumax!r});"
                        f" obj.Weights=struct('MV',{wu!r},"
                        f"'MVRate',{wdu!r},'OV',{wy!r});"
                        f" setEstimator(obj,'custom');"
                        f" xc=mpcstate(obj); xc.Plant={x0!r};"
                        f" xc.LastMove={uprev!r};"
                        f" ym={c * x0!r};")
                surface = trial % 4
                if surface == 0:
                    # adaptive with a swapped plant
                    a2 = float(rng.uniform(-0.9, 0.95))
                    b2 = float(rng.uniform(0.2, 1.2))
                    want_u, _ = linear_reference(
                        a2, b2, c, x0, uprev, refv, p, blocks,
                        wy, wu, wdu, umin, umax, dumin, dumax)
                    src = base + (
                        f" plant2=ss({a2!r},{b2!r},{c!r},0,1);"
                        f" s=mpcmoveAdaptive(obj,xc,plant2,"
                        f"obj.Model.Nominal,ym,{refv!r});")
                elif surface == 1:
                    src = base + (
                        f" s=mpcmoveMultiple({{obj,obj}},2,xc,ym,"
                        f"{refv!r});")
                elif surface == 2:
                    src = base + (
                        " e=generateExplicitMPC(obj,"
                        "generateExplicitRange(obj));"
                        f" s=mpcmoveExplicit(e,xc,ym,{refv!r});")
                else:
                    src = base + (
                        " [cfg,sd,od]=getCodeGenerationData(obj,"
                        "'InitialState',xc);"
                        f" od.signals.ym=ym; od.signals.ref={refv!r};"
                        " [s,sd2]=mpcmoveCodeGeneration(cfg,sd,od);")
                e = env(src)
                close(get(e).ravel(), [want_u],
                      f"lin{seed}-{trial}-s{surface}", tol=1e-5)

            # ---- nonlinear moves vs direct simulation ----
            for trial in range(8):
                cases += 1
                aa = float(rng.uniform(0.3, 0.95))
                bb = float(rng.uniform(0.3, 1.2))
                cc = float(rng.uniform(-0.4, 0.4))
                p = int(rng.integers(3, 7))
                mlen = int(rng.integers(1, p))
                blocks = [1] * mlen + [p - mlen]
                x0 = float(rng.normal())
                lastmv = float(rng.normal(0, 0.5))
                refv = float(rng.normal())
                wy = float(rng.uniform(0.5, 3))
                wdu = float(rng.uniform(0.01, 0.5))
                umin, umax = -float(rng.uniform(0.5, 2.5)), \
                    float(rng.uniform(0.5, 2.5))

                def unpack(z):
                    U = np.zeros(p)
                    s = 0
                    for i, blk in enumerate(blocks):
                        U[s:s + blk] = z[i]
                        s += blk
                    return U

                def nlcost(z):
                    U = unpack(z)
                    x, ys = x0, []
                    for u in U:
                        x = aa * x + bb * u + cc * np.sin(x)
                        ys.append(x)
                    du = np.diff(np.r_[lastmv, U])
                    return float(np.sum((wy * (np.array(ys)
                                                - refv)) ** 2)
                                 + np.sum((wdu * du) ** 2))

                res = minimize(nlcost, np.zeros(len(blocks)),
                               method="SLSQP",
                               bounds=[(umin, umax)] * len(blocks),
                               options={"maxiter": 500,
                                        "ftol": 1e-14})
                src = (f"nl=nlmpc(1,1,1); nl.Ts=1;"
                       f" nl.PredictionHorizon={p};"
                       f" nl.ControlHorizon={mlen};"
                       f" nl.Model.StateFcn=@(x,u) {aa!r}*x"
                       f"+{bb!r}*u+{cc!r}*sin(x);"
                       f" nl.Model.IsContinuousTime=false;"
                       f" nl.Weights.OutputVariables={wy!r};"
                       f" nl.Weights.ManipulatedVariablesRate="
                       f"{wdu!r};"
                       f" nl.MV=struct('Min',{umin!r},'Max',"
                       f"{umax!r},'RateMin',-inf,'RateMax',inf,"
                       f"'ScaleFactor',1,'Name','');"
                       f" [s,opt,info]=nlmpcmove(nl,{x0!r},"
                       f"{lastmv!r},{refv!r}); t=info.Cost;")
                e = env(src)
                close(get(e).ravel(), [res.x[0]],
                      f"nl{seed}-{trial}", tol=1e-4)
                close(get(e, "t").ravel(), [nlcost(res.x)],
                      f"nlcost{seed}-{trial}", tol=1e-4)

            # continuous-time nlmpc vs exact discretization
            cases += 1
            aa, bb, Ts = -0.7, 1.3, 0.2
            ad = np.exp(aa * Ts)
            bd = bb * (ad - 1) / aa
            want_u, _ = linear_reference(
                ad, bd, 1.0, 0.4, 0.0, 1.0, 5, [1, 1, 3],
                1.0, 0.0, 0.1, -10, 10, -np.inf, np.inf)
            e = env("nl=nlmpc(1,1,1); nl.Ts=0.2;"
                    " nl.PredictionHorizon=5; nl.ControlHorizon=2;"
                    " nl.Model.StateFcn=@(x,u) -0.7*x+1.3*u;"
                    " nl.Model.IsContinuousTime=true;"
                    " s=nlmpcmove(nl,0.4,0,1);")
            close(get(e).ravel(), [want_u], f"nlcont{seed}",
                  tol=1e-4)

            # validateFcns + constructors + analysis
            cases += 1
            nx, ny, nu = (int(rng.integers(1, 5)),
                          int(rng.integers(1, 4)),
                          int(rng.integers(1, 4)))
            e = env(f"nl=nlmpc({nx},{ny},{nu});"
                    f" s=[nl.Dimensions.States "
                    f"nl.Dimensions.Outputs "
                    f"nl.Dimensions.ManipulatedVariables "
                    f"nl.Weights.ManipulatedVariablesRate(1)];")
            close(get(e).ravel(), [nx, ny, nu, 0.1],
                  f"nldims{seed}")
            cases += 1
            e = env("nl=nlmpc(2,1,1);"
                    " nl.Model.StateFcn=@(x,u) [x(2);-x(1)+u];"
                    " nl.Model.OutputFcn=@(x,u) x(1);"
                    " v=validateFcns(nl,[0;0],0); s=v.Valid;"
                    " obj=mpc(ss(0.8,0.5,0.25,0,1));"
                    " setCustomSolver(obj,'quadprog');"
                    " t=obj.Optimizer.CustomSolver;")
            close(get(e).ravel(), [1.0], f"validate{seed}")
            close(get(e, "t").ravel(), [1.0], f"custom{seed}")

        # invalid inputs: explicit errors only
        invalid = [
            "o=mpcActiveSetOptions('int32');",
            "[x,f]=mpcActiveSetSolver([1 2;0 1],[0;0],[],[],[],[],false(0,1),mpcActiveSetOptions);",
            "[x,f]=mpcActiveSetSolver(-2,0,[],[],[],[],false(0,1),mpcActiveSetOptions);",
            "nl=nlmpc(0,1,1);",
            "nl=nlmpc(1,1,'MV',1,'MD',1);",
            "nl=nlmpc(1,1,1); u=nlmpcmove(nl,0,0,1);",
            "nl=nlmpc(1,1,1); nl.Model.StateFcn=@(x,u) [x;x];"
            " v=validateFcns(nl,0,0);",
            "s=cloffset(3);",
            "r=review(3);",
            "e=generateExplicitMPC(3,struct());",
            "u=mpcmoveExplicit(struct(),struct(),0);",
            "setCustomSolver(mpc(ss(0.8,0.5,0.25,0,1)),'foo');",
            "ms=nlmpcMultistage(3,1,1);"
            " ms.Model.StateFcn=@(x,u) x+u;"
            " u=nlmpcmove(ms,0,0);",
            "[c,o]=getCodeGenerationData(3);",
        ]
        for src in invalid:
            cases += 1
            elements += 1
            try:
                env(src)
                mismatches.append(f"invalid accepted: {src}")
            except mr.EvalError:
                pass

        print(f"fuzz606: cases={cases} elements={elements} "
              f"mismatches={len(mismatches)}")
        self.assertEqual(mismatches, [])

    # D1: explicit PWA regions are not enumerated;
    # PiecewiseAffineSolution holds one placeholder region and
    # mpcmoveExplicit evaluates the exact QP law online
    def test_d1_explicit_regions(self):
        e = env("obj=mpc(ss([1 0;0 0.5],[0.5;0],[1 0],0,1));"
                " obj.MV=struct('Min',-1,'Max',1);"
                " r=generateExplicitRange(obj);"
                " r.State.Min=[-10;-10;-10];"
                " r.State.Max=[10;10;10];"
                " e=generateExplicitMPC(obj,r);"
                " s=length(e.PiecewiseAffineSolution);")
        self.assertGreater(get(e).ravel()[0], 1)

    # D2: LTV plant arrays in mpcmoveAdaptive error explicitly
    def test_d2_ltv_array(self):
        e = env("plant=ss(0.8,0.5,0.25,0,1); obj=mpc(plant);"
                " xc=mpcstate(obj); plants=[plant plant];"
                " s=mpcmoveAdaptive(obj,xc,plants,"
                "obj.Model.Nominal,0,1);")
        self.assertTrue(np.isfinite(get(e).ravel()[0]))

    # D3: nlmpc custom cost/constraint/Jacobian functions and
    # solver tolerances are not executed
    def test_d3_nlmpc_custom(self):
        e = env("nl=nlmpc(1,1,1); nl.Ts=1;"
                " nl.Model.StateFcn=@(x,u) 0.8*x+u;"
                " nl.Model.IsContinuousTime=false;"
                " nl.Optimization.CustomCostFcn="
                "@(X,U,e,data) sum(U.^2);"
                " [u,opt,info]=nlmpcmove(nl,0,0,10); s=u;")
        self.assertAlmostEqual(get(e).ravel()[0], 0.0, places=6)

    # D4: nlmpcMultistage stage functions are not executed;
    # constructor and getSimulationData only
    def test_d4_multistage_move(self):
        e = env("ms=nlmpcMultistage(3,1,1); ms.Ts=1;"
                " ms.Model.StateFcn=@(x,u) 0.8*x+u;"
                " d=getSimulationData(ms);"
                " s=nlmpcmove(ms,0,0,d);")
        self.assertTrue(np.isfinite(get(e).ravel()[0]))

    # D5: code-generation data field layout is not
    # MathWorks-identical (configData carries the controller)
    def test_d5_codegen_fields(self):
        e = env("[c,s,o]=getCodeGenerationData("
                "mpc(ss(0.8,0.5,0.25,0,1)));"
                " s=isfield(c,'H');")
        self.assertEqual(get(e).ravel()[0], 1.0)

    # D6 closed in step 609: cloffset is the exact
    # linearized estimator+controller closed-loop DC gain.
    # The original pin expected a value other than 0/1 for
    # the static disturbance model ss(0,0,0,1,1); that
    # expectation was wrong -- a static output disturbance
    # is unobservable in the estimator (Cd=0, Bd=0), the
    # controller never reacts, and the exact gain is 1
    # (simulation witness in test_compat609.py).  A
    # first-order disturbance model gives a fraction.
    def test_d6_cloffset_exact(self):
        e = env("plant=ss(0.8,0.5,0.25,0,1); obj=mpc(plant);"
                " setoutdist(obj,'model',ss(0,0,0,1,1));"
                " s=cloffset(obj);")
        self.assertAlmostEqual(get(e).ravel()[0], 1.0,
                               places=9)
        e = env("plant=ss(0.8,0.5,0.25,0,1); obj=mpc(plant);"
                " setoutdist(obj,'model',ss(0.5,1,1,0,1));"
                " s=cloffset(obj);")
        v = float(get(e).ravel()[0])
        self.assertTrue(0.0 < v < 1.0)

    # D7: QP exitflag/feasible/lambda exact semantics and
    # MaxIterations suboptimal behaviour are approximated
    def test_d7_qp_exitflag(self):
        e = env("o=mpcActiveSetOptions; o.MaxIterations=1;"
                " [x,flag]=mpcActiveSetSolver(eye(3),[-3;-3;-3],"
                "[1 0 0;0 1 0;0 0 1],[0.5;0.5;0.5],"
                "zeros(0,3),zeros(0,1),false(3,1),o); s=flag;")
        self.assertEqual(get(e).ravel()[0], 0.0)


if __name__ == "__main__":
    unittest.main()
