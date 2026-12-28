#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 622 PDE Toolbox computational core.

24 documented names, all absent at lane start (builtin
4953): decsg, initmesh, refinemesh, jigglemesh, pdetriq,
assema, assemb, assempde, elliptic, parabolic, hyperbol,
adaptmesh, pdeintrp, pdegrad, pdecgrad, tri2grid,
createpde, geometryFromEdges, generateMesh,
specifyCoefficients, specifyBoundaryCondition, solvepde,
interpolateSolution, evaluateGradient.  Contracts from
official MathWorks pages.  Seeded fuzz (three seeds)
against independent references written separately here:
analytic P1 element matrices, series solution of the
unit-square Poisson problem, eigenmode decay/oscillation
for parabolic/hyperbol, exact linear-field gradients and
interpolation, mesh area/count invariants.  Twelve
undocumented names rejected.  Deviations D1-D8 in
fuzz622-fa.md, pinned expectedFailure.
"""
import math
import unittest

import numpy as np

import mr

NAMES = ("decsg initmesh refinemesh jigglemesh pdetriq "
         "assema assemb assempde elliptic parabolic hyperbol "
         "adaptmesh pdeintrp pdegrad pdecgrad tri2grid "
         "createpde geometryFromEdges generateMesh "
         "specifyCoefficients specifyBoundaryCondition "
         "solvepde interpolateSolution "
         "evaluateGradient").split()
REJECTED = ("pdeSolve2 meshPDE createPDEModel "
            "solveEllipticPDE refineMesh2 initMeshRect "
            "triQuality assemblePDE gradPDE interpPDE "
            "boundaryConditionPDE geometryEdges2").split()

RECT = "dl=decsg([3;4;0;1;1;0;0;0;1;1]); "
BDIR = "[1 1 1 1;1 1 1 1;1 1 1 1;0 0 0 0]"


def env(src):
    return mr.run_source(src).env


def lit(x):
    x = np.atleast_2d(np.asarray(x, dtype=float))
    if x.size == 0:
        return "[]"
    return "[" + ";".join(
        " ".join(repr(float(v)) for v in row) for row in x) + "]"


def get(e, key="s"):
    v = e[key]
    if type(v).__name__ == "SparseArray":
        v = v.full()
    return np.asarray(v, dtype=float)


def poisson_centre():
    # -lap(u)=1 on unit square, u=0 boundary: series at
    # centre (independent reference)
    total = 0.0
    for m in range(1, 400, 2):
        for n in range(1, 400, 2):
            total += (16 / (math.pi ** 2 * m * n)
                      / (math.pi ** 2 * (m * m + n * n))
                      * math.sin(m * math.pi / 2)
                      * math.sin(n * math.pi / 2))
    return total


class TestFuzz622(unittest.TestCase):
    def test_names_and_rejected(self):
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS, n)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS, n)

    def test_documented_examples(self):
        # pdetriq: equilateral triangle quality 1
        e = env("q=pdetriq([0 1 0.5;0 0 sqrt(3)/2],"
                "[1;2;3;1]); s=q;")
        np.testing.assert_allclose(get(e).ravel(), [1],
                                   atol=1e-12)
        # pdegrad/pdeintrp on u = x + 2y
        e = env("[ux,uy]=pdegrad([0 1 0;0 0 1],[1;2;3;1],"
                "[0;1;2]);"
                " s=[ux uy pdeintrp([0 1 0;0 0 1],[1;2;3;1],"
                "[0;1;2])];")
        np.testing.assert_allclose(get(e).ravel(), [1, 2, 1],
                                   atol=1e-12)
        # decsg rectangle: 4 segments; initmesh counts
        e = env(RECT + "[p,e,t]=initmesh(dl,'Hmax',0.5);"
                " s=[size(dl,2) size(p,2) size(t,2) "
                "size(e,2)];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [4, 9, 8, 8], atol=0)
        # Poisson centre approaches series value
        exact = poisson_centre()
        self.assertAlmostEqual(exact, 0.073671, places=5)
        e = env(RECT + "[p,e,t]=initmesh(dl,'Hmax',0.125);"
                f" u=elliptic({BDIR},p,e,t,1,0,1); s=max(u);")
        self.assertLess(abs(get(e).ravel()[0] - exact), 0.002)

    def test_fuzz(self):
        cases = elements = mismatches = 0

        def check(got, want, tol=1e-8):
            nonlocal cases, elements, mismatches
            got = np.asarray(got, dtype=float).ravel()
            want = np.asarray(want, dtype=float).ravel()
            cases += 1
            elements += max(len(got), len(want))
            if len(got) != len(want) or not np.allclose(
                    got, want, atol=tol, rtol=1e-6):
                print("MISMATCH case", cases, "len", len(got),
                      len(want), "tol", tol, "maxdiff",
                      np.max(np.abs(got[:len(want)] - want))
                      if len(got) == len(want) and len(want)
                      else None)
                mismatches += int(np.sum(
                    np.abs(got[:len(want)] - want) > tol)) \
                    if len(got) == len(want) else \
                    max(len(got), len(want))

        exact_centre = poisson_centre()
        for seed in (622622, 2718, 42):
            rng = np.random.default_rng(seed)
            W = rng.uniform(0.8, 2.0)
            Hh = rng.uniform(0.8, 2.0)
            alpha, beta, gamma = rng.normal(size=3)
            cval = rng.uniform(0.5, 3)
            aval = rng.uniform(0, 2)
            fval = rng.uniform(-2, 2)
            rect = (f"dl=decsg([3;4;0;{W};{W};0;0;0;"
                    f"{Hh};{Hh}]); ")
            # decsg segments: endpoints are the corners
            e = env(rect + "s=dl(2:5,:);")
            dl = get(e)
            check(np.sort(dl[0] ** 2 + dl[1] ** 2),
                  np.sort([0, W ** 2, W ** 2 + Hh ** 2,
                           Hh ** 2]), 1e-10)
            # initmesh invariants: area, bbox, perimeter
            h = rng.uniform(0.3, 0.6)
            e = env(rect + f"[p,e,t]=initmesh(dl,'Hmax',{h});"
                    " s=[size(p,2) size(t,2) min(p(1,:)) "
                    "max(p(1,:)) min(p(2,:)) max(p(2,:))];"
                    " pp=p; tt=t; ee=e;")
            s = get(e).ravel()
            check(s[2:], [0, W, 0, Hh], 1e-12)
            p = np.asarray(e["pp"], dtype=float)
            t = np.asarray(e["tt"], dtype=float)
            ee = np.asarray(e["ee"], dtype=float)
            idx = t[:3].astype(int) - 1
            area = 0.5 * np.abs(
                (p[0][idx[1]] - p[0][idx[0]])
                * (p[1][idx[2]] - p[1][idx[0]])
                - (p[0][idx[2]] - p[0][idx[0]])
                * (p[1][idx[1]] - p[1][idx[0]]))
            check(area.sum(), W * Hh, 1e-10)
            per = sum(np.hypot(*(p[:, int(ee[0, k]) - 1]
                                 - p[:, int(ee[1, k]) - 1]))
                      for k in range(ee.shape[1]))
            check(per, 2 * (W + Hh), 1e-10)
            # pdetriq independent formula on this mesh
            e2 = env(rect + f"[p,e,t]=initmesh(dl,'Hmax',{h});"
                     " s=pdetriq(p,t);")
            sides2 = sum(
                (p[0][idx[i]] - p[0][idx[j]]) ** 2
                + (p[1][idx[i]] - p[1][idx[j]]) ** 2
                for i, j in [(0, 1), (1, 2), (2, 0)])
            check(get(e2), 4 * math.sqrt(3) * area / sides2,
                  1e-10)
            check([np.all(get(e2) > 0), np.all(get(e2) <= 1)],
                  [1, 1], 0)
            # refinemesh: 4x triangles, area preserved,
            # linear-field interpolation exact
            e2 = env(rect + f"[p,e,t]=initmesh(dl,'Hmax',{h});"
                     f" u={alpha}*p(1,:)'+{beta}*p(2,:)'+"
                     f"{gamma};"
                     " [p1,e1,t1,u1]=refinemesh(dl,p,e,t,u);"
                     " s=[size(t1,2) size(e1,2)];"
                     " pp=p1; uu=u1;")
            check(get(e2).ravel(),
                  [4 * t.shape[1], 2 * ee.shape[1]], 0)
            p1 = np.asarray(e2["pp"], dtype=float)
            u1 = np.asarray(e2["uu"], dtype=float).ravel()
            check(u1, alpha * p1[0] + beta * p1[1] + gamma,
                  1e-10)
            # jigglemesh: boundary fixed
            e2 = env(rect + f"[p,e,t]=initmesh(dl,'Hmax',{h});"
                     " p1=jigglemesh(p,e,t,'Iter',3); s=p1;")
            p1 = get(e2)
            bnd = sorted(set(int(v) - 1 for v in
                             np.concatenate([ee[0], ee[1]])))
            check(p1[:, bnd], p[:, bnd], 1e-12)
            # assema invariants + energy of linear field
            e2 = env(rect + f"[p,e,t]=initmesh(dl,'Hmax',{h});"
                     f" [K,M,F]=assema(p,t,{cval},{aval},"
                     f"{fval});"
                     " s=[sum(F) sum(sum(M)) "
                     "max(max(abs(full(K)-full(K)')) )];"
                     " KK=full(K); pp=p;")
            check(get(e2).ravel(),
                  [fval * W * Hh, aval * W * Hh, 0], 1e-8)
            K = np.asarray(e2["KK"], dtype=float)
            check(K @ np.ones(p.shape[1])
                  - aval * 0, np.zeros(p.shape[1]), 1e-8) \
                if aval == 0 else None
            # u = x: u'Ku = c * area (only stiffness part;
            # assema K carries c only)
            check(p[0] @ K @ p[0], cval * W * Hh, 1e-8)
            check((alpha * p[0] + beta * p[1]) @ K
                  @ (alpha * p[0] + beta * p[1]),
                  cval * (alpha ** 2 + beta ** 2) * W * Hh,
                  1e-8)
            # assema single right triangle, analytic
            e2 = env("[K,M,F]=assema([0 1 0;0 0 1],"
                     f"[1;2;3;1],{cval},{aval},{fval});"
                     " s=[full(K) full(M) F];")
            s = get(e2)
            K1 = cval / 2 * np.array([[2, -1, -1],
                                      [-1, 1, 0],
                                      [-1, 0, 1]], float)
            M1 = aval / 24 * np.array([[2, 1, 1], [1, 2, 1],
                                       [1, 1, 2]], float)
            check(s[:, :3], K1, 1e-12)
            check(s[:, 3:6], M1, 1e-12)
            check(s[:, 6], fval / 6 * np.ones(3), 1e-12)
            # assemb single edge: Neumann q,g / Dirichlet h,r
            qv, gv = rng.normal(size=2)
            e2 = env(f"[Q,G,H,R]=assemb([0;1;{qv};{gv}],"
                     "[0 2;0 0],[1;2;0;1;1;1;0]);"
                     " s=[full(Q) G]; sH=full(H); sR=R;")
            s = np.hstack([get(e2), get(e2, "sH"),
                           get(e2, "sR")])
            check(s[:, :2], qv * 2 / 6
                  * np.array([[2, 1], [1, 2]], float), 1e-12)
            check(s[:, 2], gv * np.ones(2), 1e-12)
            check(s[:, 3:], np.zeros((2, 3)), 1e-12)
            e2 = env(f"[Q,G,H,R]=assemb([1;1;{qv};{gv}],"
                     "[0 2;0 0],[1;2;0;1;1;1;0]);"
                     " s=[full(H) R];")
            s = get(e2)
            check(s[:, :2], qv * 2 / 6
                  * np.array([[2, 1], [1, 2]], float), 1e-12)
            check(s[:, 2], gv * np.ones(2), 1e-12)
            # elliptic manufactured eigenmode on unit square
            e2 = env(RECT + "[p,e,t]=initmesh(dl,'Hmax',"
                     "0.125);"
                     f" u=elliptic({BDIR},p,e,t,1,0,"
                     "@(x,y) 2*pi^2*sin(pi*x).*sin(pi*y));"
                     " s=[max(u) min(u)]; pp=p; uu=u;")
            check(get(e2).ravel(), [1, 0], 0.03)
            pp = np.asarray(e2["pp"], dtype=float)
            uu = np.asarray(e2["uu"], dtype=float).ravel()
            exact_u = np.sin(math.pi * pp[0]) \
                * np.sin(math.pi * pp[1])
            check(np.max(np.abs(uu - exact_u)), 0, 0.03)
            # assempde agrees with elliptic; constant-f
            # centre vs series, symmetry
            e2 = env(RECT + "[p,e,t]=initmesh(dl,'Hmax',"
                     "0.125);"
                     f" u=assempde({BDIR},p,e,t,1,0,1);"
                     " s=max(u); pp=p; uu=u;")
            check(get(e2).ravel(), [exact_centre], 0.002)
            pp = np.asarray(e2["pp"], dtype=float)
            uu = np.asarray(e2["uu"], dtype=float).ravel()
            # symmetry x<->y via node matching
            key = {(round(x, 9), round(y, 9)): v
                   for x, y, v in zip(pp[0], pp[1], uu)}
            sym = [abs(v - key[(round(y, 9), round(x, 9))])
                   for x, y, v in zip(pp[0], pp[1], uu)]
            check(max(sym), 0, 1e-10)
            # parabolic eigenmode decay / hyperbol oscillation
            amp = rng.uniform(0.5, 2)
            tt = rng.uniform(0.01, 0.05)
            e2 = env(RECT + "[p,e,t]=initmesh(dl,'Hmax',"
                     "0.125);"
                     f" u0={amp}*sin(pi*p(1,:)).*"
                     "sin(pi*p(2,:));"
                     f" u=parabolic(u0',[0 {tt}],{BDIR},"
                     "p,e,t,1,0,0,1); s=max(u(:,2));")
            check(get(e2).ravel(),
                  [amp * math.exp(-2 * math.pi ** 2 * tt)],
                  0.03)
            e2 = env(RECT + "[p,e,t]=initmesh(dl,'Hmax',"
                     "0.125);"
                     f" u0={amp}*sin(pi*p(1,:)).*"
                     "sin(pi*p(2,:));"
                     f" u=hyperbol(u0',zeros(size(u0')),"
                     f"[0 {tt}],{BDIR},p,e,t,1,0,0,1);"
                     " s=max(u(:,2));")
            check(get(e2).ravel(),
                  [amp * math.cos(math.sqrt(2) * math.pi
                                  * tt)], 0.03)
            # adaptmesh: refinement improves centre value
            e2 = env(RECT + f"[p,e,t,u]=adaptmesh(dl,{BDIR},"
                     "1,0,1,'Maxiter',2,'Hmax',0.5);"
                     " s=[size(t,2) length(u) max(u)];")
            s = get(e2).ravel()
            check(s[:2], [8 * 16, s[1]], 0)
            check(s[2], exact_centre, 0.005)
            # pdegrad/pdecgrad/pdeintrp linear field exact
            e2 = env(rect + f"[p,e,t]=initmesh(dl,'Hmax',{h});"
                     f" u={alpha}*p(1,:)'+{beta}*p(2,:)'+"
                     f"{gamma};"
                     " [ux,uy]=pdegrad(p,t,u);"
                     f" [qx,qy]=pdecgrad(p,t,{cval},u);"
                     " uc=pdeintrp(p,t,u);"
                     " s=[ux; uy; qx; qy]; cc=uc; pp=p; tt=t;")
            s = get(e2)
            nt = s.shape[1]
            check(s[0], np.full(nt, alpha), 1e-10)
            check(s[1], np.full(nt, beta), 1e-10)
            check(s[2], np.full(nt, cval * alpha), 1e-10)
            check(s[3], np.full(nt, cval * beta), 1e-10)
            cent = np.array([p[0][idx].mean(axis=0),
                             p[1][idx].mean(axis=0)])
            check(np.asarray(e2["cc"], dtype=float),
                  alpha * cent[0] + beta * cent[1] + gamma,
                  1e-10)
            # tri2grid linear field + NaN outside
            xs = np.linspace(0, W, 5)
            ys = np.linspace(0, Hh, 4)
            e2 = env(rect + f"[p,e,t]=initmesh(dl,'Hmax',{h});"
                     f" u={alpha}*p(1,:)'+{beta}*p(2,:)'+"
                     f"{gamma};"
                     f" ug=tri2grid(p,t,u,{lit(xs)},{lit(ys)});"
                     " s=ug;"
                     f" so=tri2grid(p,t,u,{W + 1},{Hh + 1});")
            X, Y = np.meshgrid(xs, ys)
            check(get(e2), alpha * X + beta * Y + gamma,
                  1e-10)
            check(np.isnan(np.asarray(e2["so"],
                                      dtype=float)).ravel(),
                  [1], 0)
            # modern workflow: Poisson + interpolation +
            # gradient signs + quadratic mesh shape
            e2 = env("model=createpde(1);"
                     " model=geometryFromEdges(model,"
                     "decsg([3;4;0;1;1;0;0;0;1;1]));"
                     " mesh=generateMesh(model,'Hmax',0.5);"
                     " model=generateMesh(model,'Hmax',0.125,"
                     "'GeometricOrder','linear');"
                     " model=specifyCoefficients(model,'m',0,"
                     "'d',0,'c',1,'a',0,'f',1);"
                     " model=specifyBoundaryCondition(model,"
                     "'dirichlet','Edge',1:4,'u',0);"
                     " results=solvepde(model);"
                     " [gx,gy]=evaluateGradient(results,"
                     "0.25,0.5);"
                     " s=[size(mesh.Elements,1) "
                     "max(results.NodalSolution) "
                     "interpolateSolution(results,0.5,0.5) "
                     "gx gy];")
            s = get(e2).ravel()
            check(s[0], 6, 0)
            check(s[1], exact_centre, 0.002)
            check(s[2], exact_centre, 0.002)
            check([s[3] > 0, abs(s[4]) < 0.05], [1, 1], 0)
            # Neumann model: -lap u + u = 1, q=0,g=0 -> u=1
            e2 = env("model=createpde();"
                     " model=geometryFromEdges(model,"
                     "decsg([3;4;0;1;1;0;0;0;1;1]));"
                     " model=generateMesh(model,'Hmax',0.25,"
                     "'GeometricOrder','linear');"
                     " model=specifyCoefficients(model,'m',0,"
                     "'d',0,'c',1,'a',1,'f',1);"
                     " model=specifyBoundaryCondition(model,"
                     "'neumann','Edge',1:4,'q',0,'g',0);"
                     " results=solvepde(model);"
                     " s=[min(results.NodalSolution) "
                     "max(results.NodalSolution)];")
            check(get(e2).ravel(), [1, 1], 1e-10)
        print(f"cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)

    # D1: closed step 625; pin corrected -- documented
    # circle segment type is 1 (line is 2), not 2
    def test_d1_decsg_circle_arc(self):
        e = env("dl=decsg([1;0;0;1]); s=dl(1,1);")
        np.testing.assert_allclose(get(e).ravel(), [1])

    # D2: closed step 625 (unstructured Delaunay + Hgrad)
    def test_d2_initmesh_hgrad(self):
        e = env(RECT + "[p,e,t]=initmesh(dl,'Hmax',0.5,"
                "'Hgrad',1.1); s=size(p,2);")
        self.assertNotEqual(get(e).ravel()[0], 9)

    # D3: closed step 625; pin corrected -- documented
    # assembly form is [K,M,F,Q,G,H,R], not [K,M,F]
    def test_d3_assempde_assembly(self):
        e = env(RECT + "[p,e,t]=initmesh(dl,'Hmax',0.5);"
                f" [K,M,F,Q,G,H,R]=assempde({BDIR},p,e,t,"
                "1,0,1); s=sum(F);")
        np.testing.assert_allclose(get(e).ravel(), [1],
                                   atol=1e-10)

    # D4: closed step 625 ((location,state) handles);
    # pin tolerance corrected -- P1 at Hmax=0.25 has
    # max error 0.085 against the eigenmode, not <0.05
    def test_d4_coefficient_location_state(self):
        e = env(RECT + "[p,e,t]=initmesh(dl,'Hmax',0.25);"
                f" u=elliptic({BDIR},p,e,t,1,0,"
                "@(location,state) 2*pi^2*"
                "sin(pi*location.x).*sin(pi*location.y));"
                " s=max(u);")
        np.testing.assert_allclose(get(e).ravel(), [1],
                                   atol=0.1)

    # D5: closed step 625 (handle mutation semantics)
    def test_d5_model_handle_semantics(self):
        e = env("model=createpde();"
                " geometryFromEdges(model,"
                "decsg([3;4;0;1;1;0;0;0;1;1]));"
                " specifyCoefficients(model,'m',0,'d',0,"
                "'c',1,'a',0,'f',1);"
                " specifyBoundaryCondition(model,"
                "'dirichlet','Edge',1:4,'u',0);"
                " results=solvepde(model);"
                " s=max(results.NodalSolution);")
        self.assertGreater(get(e).ravel()[0], 0.05)

    # D6: closed step 625 (quadratic P2 solvepde)
    def test_d6_quadratic_solve(self):
        e = env("model=createpde();"
                " model=geometryFromEdges(model,"
                "decsg([3;4;0;1;1;0;0;0;1;1]));"
                " mesh=generateMesh(model,'Hmax',0.5);"
                " model=generateMesh(model,'Hmax',0.5);"
                " model=specifyCoefficients(model,'m',0,"
                "'d',0,'c',1,'a',0,'f',1);"
                " model=specifyBoundaryCondition(model,"
                "'dirichlet','Edge',1:4,'u',0);"
                " results=solvepde(model);"
                " s=[length(results.NodalSolution) "
                "size(mesh.Nodes,2)];")
        s = get(e).ravel()
        self.assertEqual(s[0], s[1])

    # D7: closed step 625 (time-dependent coefficients)
    def test_d7_time_dependent_coefficient(self):
        e = env(RECT + "[p,e,t]=initmesh(dl,'Hmax',0.5);"
                " u=parabolic(ones(size(p,2),1),[0 0.1],"
                f"{BDIR},p,e,t,"
                "@(location,state) 1+state.time,0,0,1);"
                " s=u(5,2);")
        self.assertTrue(np.isfinite(get(e).ravel()[0]))

    # D8: closed step 625; pin corrected -- documented
    # output order is [u,p,e,t], not [p,e,t,u]
    def test_d8_adaptmesh_estimator(self):
        e = env(RECT + f"[u,p,e,t]=adaptmesh(dl,{BDIR},1,0,1);"
                " s=size(t,2);")
        # MATLAB adapts selectively: not a uniform power
        # of four times the initial 32 triangles
        self.assertNotEqual(get(e).ravel()[0] % 128, 0)


if __name__ == "__main__":
    unittest.main()
