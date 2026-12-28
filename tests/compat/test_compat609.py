#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 609: MPC D1-D7 from step 606 closed or
half-closed in ext_compat609.py (13 overrides, no new
names).

Independent witnesses: explicit region law against
mpcmove on a theta grid (7 regions for the step-606 pin
case); LTV adaptive move against a basis-simulation
condensed reference written here; nlmpc custom cost
u=0 exactly, custom constraint U<=0.3 binding at 0.3,
analytic Jacobian matching the finite-difference move,
stiff continuous plant against exact discretization
(ad=e^-50, bd=0.02); multistage equality case with exact
optimum u=[2/3,1/3]; code-generation H/F/A/w0 QP solved
here reproducing mpcmove; cloffset against closed-loop
simulation with constant output disturbance (static
model exactly 1, pole-0.5 model 0.5036, integrator 0);
QP solvers against brute-force enumeration, MathWorks
example lambda=[0,0,28/9,4/9,0], MaxIterations=1
exitflag 0 for both solvers, warm start iA0 optimal in
zero iterations.  Pins removed in test_fuzz606.py:
D1-D5 and D7 as written; D6 corrected (its expectation
was mathematically wrong for a static disturbance
model).  Remainders pinned here: explicit enumeration
above the size cap, configData still carrying the
controller object (layout not MathWorks-identical,
buildMEX absent), cloffset with custom estimator,
single-precision QP arithmetic.
"""
import itertools
import unittest

import numpy as np
from scipy.optimize import minimize

import mr

OVERRIDES = ["mpcActiveSetSolver", "mpcInteriorPointSolver",
             "mpcqpsolver", "generateExplicitMPC",
             "mpcmoveExplicit", "mpcmoveAdaptive", "nlmpcmove",
             "nlmpcMultistage", "getSimulationData",
             "getCodeGenerationData", "mpcmoveCodeGeneration",
             "mpcmove", "cloffset"]


def env(src):
    return mr.run_source(src).env


def vec(src, key="s"):
    return np.asarray(env(src)[key], float).ravel()


def num(src):
    return float(vec(src)[0])


class TestCompat609(unittest.TestCase):
    def test_overrides_present(self):
        for n in OVERRIDES:
            self.assertIn(n, mr.BUILTINS, n)

    # ---------- D1 ----------
    def test_d1_regions_match_mpcmove_on_grid(self):
        base = ("obj=mpc(ss([1 0;0 0.5],[0.5;0],[1 0],0,1));"
                " obj.MV=struct('Min',-1,'Max',1);"
                " r=generateExplicitRange(obj);"
                " r.State.Min=[-10;-10;-10];"
                " r.State.Max=[10;10;10];"
                " e=generateExplicitMPC(obj,r);")
        n = num(base + " s=length(e.PiecewiseAffineSolution);")
        self.assertEqual(n, 7)
        regions = set()
        for x1 in (-8, -3, -0.5, 0.2, 1.5, 6):
            for ref in (-0.8, 0.0, 0.9):
                s = vec(base + " xc=mpcstate(obj);"
                        f" xc.Plant=[{x1};0.3];"
                        f" [u,i1,reg]=mpcmoveExplicit(e,xc,{x1},"
                        f"{ref});"
                        " xc2=mpcstate(obj);"
                        f" xc2.Plant=[{x1};0.3];"
                        f" [u2,i2]=mpcmove(obj,xc2,{x1},{ref});"
                        " s=[u u2 reg];")
                self.assertAlmostEqual(s[0], s[1], places=7)
                self.assertTrue(1 <= s[2] <= 7)
                regions.add(int(s[2]))
        self.assertGreater(len(regions), 1)

    def test_d1_outside_range_region_zero(self):
        s = vec("obj=mpc(ss([1 0;0 0.5],[0.5;0],[1 0],0,1));"
                " obj.MV=struct('Min',-1,'Max',1);"
                " e=generateExplicitMPC(obj,"
                "generateExplicitRange(obj));"
                " xc=mpcstate(obj); xc.Plant=[50;0];"
                " [u,i,reg]=mpcmoveExplicit(e,xc,50,0);"
                " s=[u reg];")
        np.testing.assert_allclose(s, [-1, 0], atol=1e-9)

    @unittest.expectedFailure
    def test_d1_large_explicit_placeholder(self):
        # nz=11 exceeds the enumeration cap: one placeholder
        # region, exact QP law online (step-606 behaviour)
        n = num("obj=mpc(ss(0.8,0.5,0.25,0,1),1,20,10);"
                " e=generateExplicitMPC(obj,"
                "generateExplicitRange(obj));"
                " s=length(e.PiecewiseAffineSolution);")
        self.assertGreater(n, 1)

    # ---------- D2 ----------
    def test_d2_ltv_against_basis_reference(self):
        # time-varying scalar plant, basis-simulation
        # condensed reference (independent, as in fuzz606)
        plants = [(0.8, 0.5), (0.5, 1.0), (0.9, 0.3),
                  (0.2, 0.8), (0.7, 0.6)]
        c_ = 0.25
        p, blocks = 5, [1, 1, 3]
        x0, uprev, ref = 0.7, 0.1, 1.0
        wy, wu, wdu = 1.0, 0.0, 0.1
        umin, umax = -2.0, 2.0

        def unpack(z):
            U = np.zeros(p)
            s = 0
            for i, bb in enumerate(blocks):
                U[s:s + bb] = z[i]
                s += bb
            return U

        def sim(U):
            x, ys = x0, []
            for i, u in enumerate(U):
                a, b = plants[i]
                x = a * x + b * u
                ys.append(c_ * x)
            return np.array(ys)

        base = sim(np.zeros(p))
        S = np.zeros((p, len(blocks)))
        for j in range(len(blocks)):
            z = np.zeros(len(blocks))
            z[j] = 1.0
            S[:, j] = sim(unpack(z)) - base

        def cost(z):
            U = unpack(z)
            du = np.diff(np.r_[uprev, U])
            return float(np.sum((wy * (base + S @ z - ref)) ** 2)
                         + np.sum((wu * U) ** 2)
                         + np.sum((wdu * du) ** 2))

        res = minimize(cost, np.zeros(len(blocks)),
                       method="SLSQP",
                       bounds=[(umin, umax)] * len(blocks),
                       options={"maxiter": 500, "ftol": 1e-14})
        plant_lit = "[" + " ".join(
            f"ss({a},{b},{c_},0,1)" for a, b in plants) + "]"
        s = vec(f"plant=ss(0.8,0.5,{c_},0,1);"
                " obj=mpc(plant,1,5,2);"
                " obj.MV=struct('Min',-2,'Max',2);"
                " setEstimator(obj,'custom');"
                " xc=mpcstate(obj); xc.Plant=0.7;"
                " xc.LastMove=0.1;"
                f" s=mpcmoveAdaptive(obj,xc,{plant_lit},"
                "obj.Model.Nominal,0.175,1);")
        self.assertAlmostEqual(s[0], res.x[0], places=6)

    def test_d2_ltv_same_plants_equal_mpcmove(self):
        s = vec("plant=ss(0.8,0.5,0.25,0,1); obj=mpc(plant);"
                " setEstimator(obj,'custom');"
                " xc=mpcstate(obj); xc.Plant=0.7;"
                " xc.LastMove=0.1;"
                " u1=mpcmoveAdaptive(obj,xc,"
                "[plant plant plant],obj.Model.Nominal,"
                "0.175,1);"
                " xc2=mpcstate(obj); xc2.Plant=0.7;"
                " xc2.LastMove=0.1;"
                " u2=mpcmove(obj,xc2,0.175,1); s=[u1 u2];")
        self.assertAlmostEqual(s[0], s[1], places=7)

    # ---------- D3 ----------
    def test_d3_custom_cost_exact_zero(self):
        u = num("nl=nlmpc(1,1,1); nl.Ts=1;"
                " nl.Model.StateFcn=@(x,u) 0.8*x+u;"
                " nl.Model.IsContinuousTime=false;"
                " nl.Optimization.CustomCostFcn="
                "@(X,U,e,data) sum(U.^2);"
                " s=nlmpcmove(nl,0,0,10);")
        self.assertAlmostEqual(u, 0.0, places=8)

    def test_d3_custom_constraint_binding(self):
        s = vec("nl=nlmpc(1,1,1); nl.Ts=1;"
                " nl.PredictionHorizon=3; nl.ControlHorizon=3;"
                " nl.Model.StateFcn=@(x,u) 0.8*x+u;"
                " nl.Model.IsContinuousTime=false;"
                " nl.Optimization.CustomConstraintFcn="
                "@(X,U,e,data) U-0.3;"
                " [u,o,i]=nlmpcmove(nl,0,0,10);"
                " s=[u max(i.MVopt)];")
        np.testing.assert_allclose(s, [0.3, 0.3], atol=1e-6)

    def test_d3_jacobian_matches_finite_difference(self):
        base = ("nl=nlmpc(1,1,1); nl.Ts=1;"
                " nl.PredictionHorizon=3; nl.ControlHorizon=2;"
                " nl.Model.StateFcn=@(x,u) 0.8*x+u+0.1*sin(x);"
                " nl.Model.IsContinuousTime=false;")
        s1 = vec(base + " [u,o,i]=nlmpcmove(nl,0.5,0,1);"
                 " s=[u i.Cost];")
        s2 = vec(base + " nl.Jacobian.StateFcn="
                 "@(x,u) deal(0.8+0.1*cos(x),1);"
                 " nl.Jacobian.OutputFcn=@(x,u) deal(1,0);"
                 " [u,o,i]=nlmpcmove(nl,0.5,0,1);"
                 " s=[u i.Cost];")
        np.testing.assert_allclose(s2, s1, atol=1e-6)

    def test_d3_stiff_continuous_exact_discretization(self):
        # dx=-50x+u, Ts=1: ad=e^-50~0, bd=(1-e^-50)/50=0.02;
        # fixed-step RK4 (step 606) is unstable here
        ad, bd = np.exp(-50.0), (1 - np.exp(-50.0)) / 50.0
        p, blocks = 5, [1, 1, 3]

        def unpack(z):
            U = np.zeros(p)
            s = 0
            for i, bb in enumerate(blocks):
                U[s:s + bb] = z[i]
                s += bb
            return U

        def cost(z):
            U = unpack(z)
            x, ys = 0.4, []
            for u in U:
                x = ad * x + bd * u
                ys.append(x)
            du = np.diff(np.r_[0.0, U])
            return float(np.sum((np.array(ys) - 1) ** 2)
                         + np.sum((0.1 * du) ** 2))

        res = minimize(cost, np.zeros(3), method="SLSQP",
                       options={"maxiter": 500, "ftol": 1e-14})
        s = vec("nl=nlmpc(1,1,1); nl.Ts=1;"
                " nl.PredictionHorizon=5; nl.ControlHorizon=2;"
                " nl.Model.StateFcn=@(x,u) -50*x+u;"
                " nl.Model.IsContinuousTime=true;"
                " [u,o,i]=nlmpcmove(nl,0.4,0,1);"
                " s=[u i.Cost];")
        self.assertAlmostEqual(s[0], res.x[0], places=4)
        self.assertAlmostEqual(s[1], cost(res.x), places=4)

    def test_d3_solver_max_iterations(self):
        s = vec("nl=nlmpc(1,1,1); nl.Ts=1;"
                " nl.Model.StateFcn=@(x,u) 0.8*x+u+0.1*sin(x);"
                " nl.Model.IsContinuousTime=false;"
                " nl.Optimization.SolverOptions="
                "struct('MaxIterations',2);"
                " [u,o,i]=nlmpcmove(nl,0.5,0,1);"
                " s=i.Iterations;")
        self.assertLessEqual(s[0], 2)

    # ---------- D4 ----------
    def test_d4_multistage_exact_equality_optimum(self):
        # min u1^2+2*u2^2 (terminal stage sees u2) s.t.
        # u1+u2=1  ->  u=[2/3, 1/3] exactly
        s = vec("ms=nlmpcMultistage(2,1,1); ms.Ts=1;"
                " ms.Model.StateFcn=@(x,u) x+u;"
                " ms.Model.IsContinuousTime=false;"
                " for k=1:3,"
                " ms.Stages(k).CostFcn="
                "@(stage,x,u,md,params) u^2; end;"
                " ms.Stages(3).EqualityConFcn="
                "@(stage,x,u,md,params) x-1;"
                " d=getSimulationData(ms);"
                " [u,d2,i]=nlmpcmove(ms,0,0,d);"
                " s=[i.MVopt' i.Xopt(end)];")
        np.testing.assert_allclose(s, [2 / 3, 1 / 3, 1],
                                   atol=1e-6)

    def test_d4_multistage_inequality_binding(self):
        s = vec("ms=nlmpcMultistage(3,1,1); ms.Ts=1;"
                " ms.Model.StateFcn=@(x,u) 0.8*x+u;"
                " ms.Model.IsContinuousTime=false;"
                " for k=1:4,"
                " ms.Stages(k).CostFcn="
                "@(stage,x,u,md,params) (x-1)^2;"
                " ms.Stages(k).InequalityConFcn="
                "@(stage,x,u,md,params) u-0.2; end;"
                " d=getSimulationData(ms);"
                " [u,d2,i]=nlmpcmove(ms,0,0,d);"
                " s=[u max(i.MVopt)];")
        np.testing.assert_allclose(s, [0.2, 0.2], atol=1e-6)

    def test_d4_simdata_and_default_cost(self):
        s = vec("ms=nlmpcMultistage(3,1,1); ms.Ts=1;"
                " ms.Model.StateFcn=@(x,u) 0.8*x+u;"
                " ms.Model.IsContinuousTime=false;"
                " d=getSimulationData(ms);"
                " s=[size(d.InitialGuess.U) "
                "length(ms.Stages)];"
                " u=nlmpcmove(ms,0,0,d); t=u;")
        np.testing.assert_allclose(s, [3, 1, 4], atol=0)

    # ---------- D5 ----------
    def test_d5_config_qp_reproduces_mpcmove(self):
        e = env("obj=mpc(ss(0.8,0.5,0.25,0,1));"
                " obj.MV=struct('Min',-1,'Max',1);"
                " [c,sd,o]=getCodeGenerationData(obj);"
                " xc=mpcstate(obj); xc.Plant=0.7;"
                " xc.LastMove=0.1;"
                " [u,i]=mpcmove(obj,xc,0.175,1); s=u;")
        cfg = e["c"].data[0][0]
        H = np.asarray(cfg["H"], float)
        F = np.asarray(cfg["F"], float)
        f0 = np.asarray(cfg["f0"], float).ravel()
        A = np.asarray(cfg["A"], float)
        W = np.asarray(cfg["W"], float)
        w0 = np.asarray(cfg["w0"], float).ravel()
        self.assertTrue(np.allclose(H, H.T))
        self.assertGreater(np.min(np.linalg.eigvalsh(H)), 0)
        theta = np.array([0.7, 0.0, 1.0, 0.1])  # x,dist,r,last
        f = F @ theta + f0
        h = W @ theta + w0
        best = None
        nz, m = len(f), A.shape[0]
        for r in range(min(nz, m) + 1):
            for act in itertools.combinations(range(m), r):
                rows = A[list(act)] if act else np.zeros((0, nz))
                KKT = np.block(
                    [[H, rows.T],
                     [rows, np.zeros((r, r))]])
                try:
                    sol = np.linalg.solve(
                        KKT, np.r_[-f, h[list(act)]
                                   if act else np.zeros(0)])
                except np.linalg.LinAlgError:
                    continue
                z, lam = sol[:nz], sol[nz:]
                if m and np.max(A @ z - h) > 1e-8:
                    continue
                if act and np.min(lam) < -1e-8:
                    continue
                cost = 0.5 * z @ H @ z + f @ z
                if best is None or cost < best[0]:
                    best = (cost, z)
        self.assertAlmostEqual(best[1][0],
                               float(np.asarray(e["s"]).ravel()[0]),
                               places=7)

    def test_d5_online_weights_act(self):
        s = vec("obj=mpc(ss(0.8,0.5,0.25,0,1));"
                " [c,sd,o]=getCodeGenerationData(obj);"
                " o.signals.ref=1;"
                " [u1,sd]=mpcmoveCodeGeneration(c,sd,o);"
                " o.weights.ywt=0; o.weights.duwt=10;"
                " sd.Plant=0; sd.LastMove=0;"
                " [u2,sd]=mpcmoveCodeGeneration(c,sd,o);"
                " s=[u1 u2];")
        self.assertGreater(s[0], 1.0)
        self.assertAlmostEqual(s[1], 0.0, places=9)

    @unittest.expectedFailure
    def test_d5_layout_not_mathworks(self):
        # configData still carries the controller object and
        # buildMEX does not exist: layout is ours, not
        # MathWorks-identical
        s = vec("[c,sd,o]=getCodeGenerationData("
                "mpc(ss(0.8,0.5,0.25,0,1)));"
                " s=[isfield(c,'Controller') exist('buildMEX')];")
        np.testing.assert_allclose(s, [0, 5], atol=0)

    # ---------- D6 ----------
    def _cloffset_sim(self, model_lit, d=1.0, steps=300):
        # closed loop: plant x'=0.8x+0.5u, ym=0.25x+d,
        # mpcmove with the given disturbance model, r=0
        e = env("plant=ss(0.8,0.5,0.25,0,1); obj=mpc(plant);"
                f" setoutdist(obj,'model',{model_lit});"
                " xc=mpcstate(obj); x=0;"
                f" for k=1:{steps}, ym=0.25*x+{d};"
                " [u,i]=mpcmove(obj,xc,ym,0);"
                " x=0.8*x+0.5*u; end;"
                f" s=0.25*x+{d};")
        return float(np.asarray(e["s"]).ravel()[0])

    def test_d6_cloffset_static_exact_one(self):
        v = num("plant=ss(0.8,0.5,0.25,0,1); obj=mpc(plant);"
                " setoutdist(obj,'model',ss(0,0,0,1,1));"
                " s=cloffset(obj);")
        self.assertAlmostEqual(v, 1.0, places=9)
        self.assertAlmostEqual(
            self._cloffset_sim("ss(0,0,0,1,1)"), 1.0, places=6)

    def test_d6_cloffset_fraction_matches_simulation(self):
        v = num("plant=ss(0.8,0.5,0.25,0,1); obj=mpc(plant);"
                " setoutdist(obj,'model',ss(0.5,1,1,0,1));"
                " s=cloffset(obj);")
        self.assertTrue(0.0 < v < 1.0)
        self.assertAlmostEqual(
            self._cloffset_sim("ss(0.5,1,1,0,1)"), v, places=4)

    def test_d6_cloffset_integrator_zero(self):
        v = num("s=cloffset(mpc(ss(0.8,0.5,0.25,0,1)));")
        self.assertAlmostEqual(v, 0.0, places=9)

    @unittest.expectedFailure
    def test_d6_cloffset_custom_estimator(self):
        # custom estimation: delegates to the step-606
        # steady-target sensitivity (0 here), not the exact
        # closed loop (1 for a static disturbance model)
        v = num("plant=ss(0.8,0.5,0.25,0,1); obj=mpc(plant);"
                " setEstimator(obj,'custom');"
                " setoutdist(obj,'model',ss(0,0,0,1,1));"
                " s=cloffset(obj);")
        self.assertAlmostEqual(v, 1.0, places=9)

    # ---------- D7 ----------
    def test_d7_mathworks_example_lambda(self):
        # KKT: Hx+f=[-8/3,-4], active rows 3,4 ->
        # lambda3=28/9, lambda4=4/9 exactly
        for solver, warm, opts in (
                ("mpcActiveSetSolver", "false(5,1)",
                 "mpcActiveSetOptions"),
                ("mpcInteriorPointSolver", "[0;0]",
                 "mpcInteriorPointOptions")):
            s = vec(f"[x,f,t,lam]={solver}([1 -1;-1 2],"
                    "[-2;-6],[-1 0;0 -1;1 1;-1 2;2 1],"
                    "[0;0;2;2;3],zeros(0,2),zeros(0,1),"
                    f"{warm},{opts});"
                    " s=[x' f lam.ineqlin'];")
            np.testing.assert_allclose(
                s, [2 / 3, 4 / 3, 1, 0, 0, 28 / 9, 4 / 9, 0],
                atol=1e-7)

    def test_d7_max_iterations_both_solvers(self):
        s = vec("o=mpcActiveSetOptions; o.MaxIterations=1;"
                " [x,f]=mpcActiveSetSolver(eye(3),[-3;-3;-3],"
                "[1 0 0;0 1 0;0 0 1],[0.5;0.5;0.5],"
                "zeros(0,3),zeros(0,1),false(3,1),o); s=f;")
        self.assertEqual(s[0], 0.0)
        s = vec("o=mpcInteriorPointOptions; o.MaxIterations=1;"
                " [x,f]=mpcInteriorPointSolver(eye(3),"
                "[-3;-3;-3],[1 0 0;0 1 0;0 0 1],"
                "[0.5;0.5;0.5],zeros(0,3),zeros(0,1),"
                "[0;0;0],o); s=[x' f];")
        self.assertEqual(s[3], 0.0)
        self.assertTrue(np.all(s[:3] < 0.5))

    def test_d7_warm_start_zero_iterations(self):
        s = vec("o=mpcActiveSetOptions; o.MaxIterations=0;"
                " [x,f,iA]=mpcActiveSetSolver(eye(3),"
                "[-3;-3;-3],[1 0 0;0 1 0;0 0 1],"
                "[0.5;0.5;0.5],zeros(0,3),zeros(0,1),"
                "[true;true;true],o); s=[x' f];")
        np.testing.assert_allclose(s, [0.5, 0.5, 0.5, 1],
                                   atol=1e-9)

    def test_d7_infeasible_and_integrity(self):
        s = vec("[x,f]=mpcInteriorPointSolver(2,0,[1;-1],"
                "[-1;-1],zeros(0,1),zeros(0,1),0,"
                "mpcInteriorPointOptions); s=f;")
        self.assertEqual(s[0], -2.0)
        # IntegrityChecks=false: asymmetric H symmetrized,
        # min .5x'[2 .5;.5 2]x -2x1-2x2 -> x=[0.8,0.8]
        s = vec("o=mpcActiveSetOptions;"
                " o.IntegrityChecks=false;"
                " [x,f]=mpcActiveSetSolver([2 1;0 2],[-2;-2],"
                "[],[],[],[],false(0,1),o); s=[x' f];")
        np.testing.assert_allclose(s, [0.8, 0.8, 1], atol=1e-9)

    @unittest.expectedFailure
    def test_d7_single_precision_arithmetic(self):
        # DataType 'single' is accepted but arithmetic is
        # double: x=1/3 is not float32-rounded
        x = num("o=mpcActiveSetOptions('single');"
                " [x,f]=mpcActiveSetSolver(3,-1,[],[],[],[],"
                "false(0,1),o); s=x;")
        self.assertEqual(x, float(np.float32(1 / 3)))

    # ---------- help + invalid ----------
    def test_help_examples(self):
        for n in OVERRIDES:
            example = mr.BUILTIN_HELP[n].split("مثال:")[-1] \
                .strip()
            e = env(example)
            self.assertTrue(len(e) > 0, n)

    def test_invalid_inputs(self):
        bad = ["[x,f]=mpcActiveSetSolver(-2,0,[],[],[],[],"
               "false(0,1),mpcActiveSetOptions); s=1;",
               "ms=nlmpcMultistage(3,1,1);"
               " ms.Model.StateFcn=@(x,u) x+u;"
               " u=nlmpcmove(ms,0,0); s=1;",
               "nl=nlmpc(1,1,1); nl.Ts=1;"
               " nl.Model.StateFcn=@(x,u) 0.8*x+u;"
               " nl.Model.IsContinuousTime=false;"
               " nl.Optimization.CustomCostFcn="
               "@(X,U,e,data) [1;2];"
               " u=nlmpcmove(nl,0,0,1); s=1;",
               "s=cloffset(3);"]
        for src in bad:
            with self.assertRaises(Exception, msg=src):
                env(src)


if __name__ == "__main__":
    unittest.main()
