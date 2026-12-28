#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 625 PDE Toolbox compatibility (D1-D8 of
step 622).  Four new documented names (csgdel, pdejmps,
pdeadworst, pdeadgsc), all absent at lane start (builtin
4980); the rest are overrides in ext_compat625.py.
Independent witnesses: analytic circle/ellipse/boolean
areas, mesh area invariants, reduced/stiff-spring/matrix
assempde identities against the direct solve, eigenmode
and series references for coefficient forms, exact
quadratic polynomial for the P2 solve, exponential-integral
decay ratio for time-dependent parabolic coefficients, a
SciPy ODE reference for hyperbol, and exact-zero /
refinement-decay error indicator for adaptmesh.
Remainders pinned expectedFailure: decsg minimal-region
border segments, initmesh geometry functions, boundary
function handles, adaptmesh geometry/boundary files.
"""
import math
import unittest

import numpy as np

import mr

NEW = "csgdel pdejmps pdeadworst pdeadgsc".split()
REJECTED = ("pdeSolve2 meshPDE createPDEModel "
            "solveEllipticPDE refineMesh2 initMeshRect "
            "triQuality assemblePDE gradPDE interpPDE "
            "boundaryConditionPDE geometryEdges2").split()

RECT = "dl=decsg([3;4;0;1;1;0;0;0;1;1]); "
BDIR = "[1 1 1 1;1 1 1 1;1 1 1 1;0 0 0 0]"


def env(src):
    return mr.run_source(src).env


def get(e, key="s"):
    v = e[key]
    if type(v).__name__ == "SparseArray":
        v = v.full()
    return np.asarray(v, dtype=float)


def dl_area(dl):
    # signed area from oriented boundary segments
    return 0.5 * float(np.sum(dl[1] * dl[4]
                              - dl[3] * dl[2]))


def mesh_area(p, t):
    idx = t[:3].astype(int) - 1
    return float(np.sum(0.5 * np.abs(
        (p[0][idx[1]] - p[0][idx[0]])
        * (p[1][idx[2]] - p[1][idx[0]])
        - (p[0][idx[2]] - p[0][idx[0]])
        * (p[1][idx[1]] - p[1][idx[0]]))))


def poisson_centre(cx=1.0, cy=1.0):
    total = 0.0
    for m in range(1, 400, 2):
        for n in range(1, 400, 2):
            total += (16 / (math.pi ** 2 * m * n)
                      / (math.pi ** 2 * (cx * m * m
                                         + cy * n * n))
                      * math.sin(m * math.pi / 2)
                      * math.sin(n * math.pi / 2))
    return total


class TestCompat625(unittest.TestCase):
    def test_names_and_rejected(self):
        for n in NEW:
            self.assertIn(n, mr.BUILTINS, n)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS, n)

    def test_d1_decsg_arcs(self):
        # circle: 4 arc segments type 1, rows 8-10 centre/r
        e = env("dl=decsg([1;0;0;1]);"
                " s=[dl(1,1) size(dl,1) size(dl,2)]; pp=dl;")
        np.testing.assert_allclose(get(e).ravel(),
                                   [1, 10, 4], atol=0)
        dl = get(e, "pp")
        np.testing.assert_allclose(dl[7], 0, atol=1e-12)
        np.testing.assert_allclose(dl[9], 1, atol=1e-12)
        # endpoints on the unit circle, quarter arcs
        r_start = np.hypot(dl[1], dl[2])
        r_end = np.hypot(dl[3], dl[4])
        np.testing.assert_allclose(r_start, 1, atol=1e-12)
        np.testing.assert_allclose(r_end, 1, atol=1e-12)
        # ellipse: type 4, 12 rows, semiaxes in rows 10-11
        e = env("dl=decsg([4;0;0;2;1;0]);"
                " s=[dl(1,1) size(dl,1) dl(10,1) dl(11,1)];"
                " pp=dl;")
        np.testing.assert_allclose(get(e).ravel(),
                                   [4, 12, 2, 1], atol=0)
        dl = get(e, "pp")
        np.testing.assert_allclose(
            (dl[1] / 2) ** 2 + dl[2] ** 2, 1, atol=1e-12)
        # rectangle line segments are type 2
        e = env(RECT + "s=dl(1,1);")
        np.testing.assert_allclose(get(e).ravel(), [2],
                                   atol=0)

    def test_d1_decsg_set_formula_and_csgdel(self):
        # rectangle minus circle: area 1 - pi r^2
        e = env("gd=[[3;4;0;1;1;0;0;0;1;1],"
                "[1;0.5;0.5;0.25;0;0;0;0;0;0]];"
                " [dl,bt]=decsg(gd,'R1-C1',{'R1','C1'});"
                " s=size(bt,2); pp=dl;")
        self.assertAlmostEqual(dl_area(get(e, "pp")),
                               1 - math.pi * 0.0625,
                               delta=1e-3)
        # union and intersection of square and unit circle
        gd = ("gd=[[3;4;0;1;1;0;0;0;1;1],"
              "[1;0;0;1;0;0;0;0;0;0]]; ")
        e = env(gd + "dl=decsg(gd,'R1+C1',{'R1','C1'});"
                " s=1; pp=dl;")
        self.assertAlmostEqual(dl_area(get(e, "pp")),
                               math.pi + 1 - math.pi / 4,
                               delta=1e-3)
        e = env(gd + "dl=decsg(gd,'R1*C1',{'R1','C1'});"
                " s=1; pp=dl;")
        self.assertAlmostEqual(dl_area(get(e, "pp")),
                               math.pi / 4, delta=1e-3)
        # precedence: - binds tighter than + (MathWorks):
        # R1+R2-R3 = R1+(R2-R3); R2-R3 is empty, so the
        # area is R1 alone = 2, not (R1+R2)-R3 = 1
        e = env("gd=[[3;4;0;2;2;0;0;0;1;1],"
                "[3;4;2;3;3;2;0;0;1;1],"
                "[3;4;1;3;3;1;0;0;1;1]];"
                " dl=decsg(gd,'R1+R2-R3',{'R1','R2','R3'});"
                " s=1; pp=dl;")
        self.assertAlmostEqual(dl_area(get(e, "pp")), 2.0,
                               delta=1e-9)
        # csgdel removes the border between two squares
        e = env("dl=[2 2 2 2 2 2 2;0 1 2 2 1 0 1;"
                "0 0 0 1 1 1 0;1 2 2 1 0 0 1;"
                "0 0 1 1 1 0 1;1 1 1 2 2 1 1;"
                "0 0 0 0 0 0 2]; bt=[1 0;0 1];"
                " [dl1,bt1]=csgdel(dl,bt);"
                " s=[size(dl1,2) size(bt1,1) bt1(1,1)"
                " bt1(1,2)]; pp=dl1;")
        np.testing.assert_allclose(get(e).ravel(),
                                   [6, 1, 1, 1], atol=0)
        self.assertAlmostEqual(dl_area(get(e, "pp")), 2.0,
                               delta=1e-12)

    def test_d2_initmesh_unstructured(self):
        # unit disk mesh: area approaches pi, quality sane
        e = env("dl=decsg([1;0;0;1]);"
                " [p,e,t]=initmesh(dl,'Hmax',0.125);"
                " s=[min(pdetriq(p,t)) max(sqrt(p(1,:).^2"
                "+p(2,:).^2))]; pp=p; tt=t;")
        s = get(e).ravel()
        self.assertGreater(s[0], 0.3)
        self.assertLessEqual(s[1], 1 + 1e-9)
        self.assertAlmostEqual(mesh_area(get(e, "pp"),
                                         get(e, "tt")),
                               math.pi, delta=0.01)
        # L-shaped polygon: exact area 3
        e = env("dl=decsg([2;6;0;2;2;1;1;0;0;0;1;1;2;2]);"
                " [p,e,t]=initmesh(dl,'Hmax',0.25);"
                " s=size(t,2); pp=p; tt=t;")
        self.assertAlmostEqual(mesh_area(get(e, "pp"),
                                         get(e, "tt")),
                               3.0, delta=1e-9)
        # Hgrad: graded mesh, exact area, finer at boundary
        e = env(RECT + "[p,e,t]=initmesh(dl,'Hmax',0.5,"
                "'Hgrad',1.1); s=size(p,2); pp=p; tt=t;")
        self.assertNotEqual(get(e).ravel()[0], 9)
        p, t = get(e, "pp"), get(e, "tt")
        self.assertAlmostEqual(mesh_area(p, t), 1.0,
                               delta=1e-9)
        idx = t[:3].astype(int) - 1
        area = 0.5 * np.abs(
            (p[0][idx[1]] - p[0][idx[0]])
            * (p[1][idx[2]] - p[1][idx[0]])
            - (p[0][idx[2]] - p[0][idx[0]])
            * (p[1][idx[1]] - p[1][idx[0]]))
        cent = np.array([p[0][idx].mean(axis=0),
                         p[1][idx].mean(axis=0)])
        dist = np.minimum(np.minimum(cent[0], 1 - cent[0]),
                          np.minimum(cent[1], 1 - cent[1]))
        self.assertLess(area[dist < 0.15].mean(),
                        area[dist >= 0.15].mean())

    def test_d3_assempde_forms(self):
        e = env(RECT + "[p,e,t]=initmesh(dl,'Hmax',0.25);"
                f" u=assempde({BDIR},p,e,t,1,0,1);"
                f" [Kc,Fc,Bm,ud]=assempde({BDIR},p,e,t,1,0,1);"
                " ur=Bm*(Kc\\Fc)+ud;"
                f" [Ks,Fs]=assempde({BDIR},p,e,t,1,0,1);"
                " us=Ks\\Fs;"
                f" [K,M,F,Q,G,H,R]=assempde({BDIR},p,e,t,"
                "1,0,1); u3=assempde(K,M,F,Q,G,H,R);"
                " s=[max(abs(ur-u)) max(abs(u3-u))"
                " max(abs(us-u)) sum(F) size(Kc,2)];")
        s = get(e).ravel()
        self.assertLess(s[0], 1e-10)
        self.assertLess(s[1], 1e-10)
        self.assertLess(s[2], 1e-4)
        self.assertAlmostEqual(s[3], 1.0, delta=1e-10)
        # reduced system: 25 nodes - 16 Dirichlet = 9
        self.assertEqual(s[4], 9)
        # model form
        e = env("model=createpde();"
                " geometryFromEdges(model,"
                "decsg([3;4;0;1;1;0;0;0;1;1]));"
                " generateMesh(model,'Hmax',0.25,"
                "'GeometricOrder','linear');"
                " specifyBoundaryCondition(model,"
                "'dirichlet','Edge',1:4,'u',0);"
                " u=assempde(model,1,0,1); s=max(u);")
        self.assertAlmostEqual(get(e).ravel()[0],
                               poisson_centre(), delta=0.005)

    def test_d4_coefficient_forms(self):
        # (location,state) eigenmode, convergence in h
        errs = []
        for h in (0.25, 0.125):
            e = env(RECT + f"[p,e,t]=initmesh(dl,'Hmax',{h});"
                    f" u=elliptic({BDIR},p,e,t,1,0,"
                    "@(location,state) 2*pi^2*"
                    "sin(pi*location.x).*sin(pi*location.y));"
                    " s=max(u);")
            errs.append(abs(get(e).ravel()[0] - 1))
        self.assertLess(errs[1], errs[0] / 3)
        # legacy (p,t,u,time) form, same value
        e = env(RECT + "[p,e,t]=initmesh(dl,'Hmax',0.125);"
                f" u=elliptic({BDIR},p,e,t,1,0,"
                "@(p,t,u,time) 2*pi^2*"
                "sin(pi*(p(1,t(1,:))+p(1,t(2,:))"
                "+p(1,t(3,:)))/3).*"
                "sin(pi*(p(2,t(1,:))+p(2,t(2,:))"
                "+p(2,t(3,:)))/3)); s=max(u);")
        self.assertAlmostEqual(get(e).ravel()[0], 1.0,
                               delta=0.03)
        # tensor c = diag(2,1) against series reference
        e = env(RECT + "[p,e,t]=initmesh(dl,'Hmax',0.0625);"
                f" u=elliptic({BDIR},p,e,t,[2 0;0 1],0,1);"
                " s=max(u);")
        self.assertAlmostEqual(get(e).ravel()[0],
                               poisson_centre(2, 1),
                               delta=0.002)
        # text expression coefficient
        e = env(RECT + "[p,e,t]=initmesh(dl,'Hmax',0.125);"
                f" u=elliptic({BDIR},p,e,t,1,0,"
                "'2*pi^2*sin(pi*x).*sin(pi*y)'); s=max(u);")
        self.assertAlmostEqual(get(e).ravel()[0], 1.0,
                               delta=0.03)
        # house @(x,y) form still works (fuzz622 contract)
        e = env(RECT + "[p,e,t]=initmesh(dl,'Hmax',0.125);"
                f" u=elliptic({BDIR},p,e,t,1,0,"
                "@(x,y) 2*pi^2*sin(pi*x).*sin(pi*y));"
                " s=max(u);")
        self.assertAlmostEqual(get(e).ravel()[0], 1.0,
                               delta=0.03)

    def test_d5_handle_semantics(self):
        # no assignment anywhere after createpde
        e = env("model=createpde();"
                " geometryFromEdges(model,"
                "decsg([3;4;0;1;1;0;0;0;1;1]));"
                " generateMesh(model,'Hmax',0.25,"
                "'GeometricOrder','linear');"
                " specifyCoefficients(model,'m',0,'d',0,"
                "'c',1,'a',0,'f',1);"
                " specifyBoundaryCondition(model,"
                "'dirichlet','Edge',1:4,'u',0);"
                " results=solvepde(model);"
                " s=[max(results.NodalSolution)"
                " model.Geometry.NumEdges"
                " size(model.Mesh.Nodes,2)];")
        s = get(e).ravel()
        self.assertAlmostEqual(s[0], poisson_centre(),
                               delta=0.005)
        self.assertEqual(s[1], 4)
        self.assertEqual(s[2], 25)
        # mesh snapshot survives a later generateMesh
        e = env("model=createpde();"
                " geometryFromEdges(model,"
                "decsg([3;4;0;1;1;0;0;0;1;1]));"
                " mesh=generateMesh(model,'Hmax',0.5);"
                " generateMesh(model,'Hmax',0.5,"
                "'GeometricOrder','linear');"
                " s=[size(mesh.Elements,1)"
                " size(model.Mesh.Elements,1)];")
        np.testing.assert_allclose(get(e).ravel(), [6, 3],
                                   atol=0)
        # boundary conditions accumulate per edge:
        # Dirichlet left/right, Neumann top/bottom with
        # u = x(1-x) exact for -lap u = 2
        e = env("model=createpde();"
                " geometryFromEdges(model,"
                "decsg([3;4;0;1;1;0;0;0;1;1]));"
                " generateMesh(model,'Hmax',0.25,"
                "'GeometricOrder','linear');"
                " specifyCoefficients(model,'m',0,'d',0,"
                "'c',1,'a',0,'f',2);"
                " specifyBoundaryCondition(model,"
                "'dirichlet','Edge',[2 4],'u',0);"
                " specifyBoundaryCondition(model,"
                "'neumann','Edge',[1 3],'q',0,'g',0);"
                " results=solvepde(model);"
                " s=interpolateSolution(results,0.5,0.5);")
        self.assertAlmostEqual(get(e).ravel()[0], 0.25,
                               delta=0.01)

    def test_d6_quadratic_solve(self):
        # exact quadratic solution u = x(1-x), -lap u = 2,
        # Dirichlet handle on all edges: P2 is exact
        e = env("model=createpde();"
                " geometryFromEdges(model,"
                "decsg([3;4;0;1;1;0;0;0;1;1]));"
                " generateMesh(model,'Hmax',0.5);"
                " specifyCoefficients(model,'m',0,'d',0,"
                "'c',1,'a',0,'f',2);"
                " specifyBoundaryCondition(model,"
                "'dirichlet','Edge',1:4,'u',"
                "@(location,state) "
                "location.x.*(1-location.x));"
                " results=solvepde(model);"
                " [gx,gy]=evaluateGradient(results,0.3,0.7);"
                " s=[length(results.NodalSolution)"
                " size(results.Mesh.Nodes,2)"
                " max(abs(results.NodalSolution"
                "-results.Mesh.Nodes(1,:)'"
                ".*(1-results.Mesh.Nodes(1,:)')))"
                " interpolateSolution(results,0.3,0.7) gx gy];")
        s = get(e).ravel()
        self.assertEqual(s[0], s[1])
        self.assertLess(s[2], 1e-12)
        self.assertAlmostEqual(s[3], 0.21, delta=1e-12)
        self.assertAlmostEqual(s[4], 0.4, delta=1e-12)
        self.assertAlmostEqual(s[5], 0.0, delta=1e-12)
        # Poisson centre: quadratic beats linear at h=0.5
        exact = poisson_centre()
        vals = {}
        for order in ("linear", "quadratic"):
            e = env("model=createpde();"
                    " geometryFromEdges(model,"
                    "decsg([3;4;0;1;1;0;0;0;1;1]));"
                    f" generateMesh(model,'Hmax',0.5,"
                    f"'GeometricOrder','{order}');"
                    " specifyCoefficients(model,'m',0,'d',0,"
                    "'c',1,'a',0,'f',1);"
                    " specifyBoundaryCondition(model,"
                    "'dirichlet','Edge',1:4,'u',0);"
                    " results=solvepde(model);"
                    " s=max(results.NodalSolution);")
            vals[order] = abs(get(e).ravel()[0] - exact)
        self.assertLess(vals["quadratic"],
                        vals["linear"] / 4)
        # disk: -lap u = 1, u = (1-r^2)/4, centre 0.25
        e = env("model=createpde();"
                " geometryFromEdges(model,decsg([1;0;0;1]));"
                " generateMesh(model,'Hmax',0.25);"
                " specifyCoefficients(model,'m',0,'d',0,"
                "'c',1,'a',0,'f',1);"
                " specifyBoundaryCondition(model,"
                "'dirichlet','Edge',1:4,'u',0);"
                " results=solvepde(model);"
                " s=interpolateSolution(results,0,0);")
        self.assertAlmostEqual(get(e).ravel()[0], 0.25,
                               delta=0.005)

    def test_d7_time_dependent_coefficients(self):
        # parabolic eigenmode, c(t)=1+t: amplitude ratio
        # against c=1 cancels the spatial eigenvalue error;
        # analytic ratio exp(-2 pi^2 t^2 / 2)
        amps = {}
        for label, cexpr in (
                ("const", "1"),
                ("time", "@(location,state) 1+state.time")):
            e = env(RECT + "[p,e,t]=initmesh(dl,'Hmax',"
                    "0.125);"
                    " u0=sin(pi*p(1,:)).*sin(pi*p(2,:));"
                    f" u=parabolic(u0',[0 0.05],{BDIR},p,e,t,"
                    f"{cexpr},0,0,1); s=max(u(:,2));")
            amps[label] = get(e).ravel()[0]
        ratio = amps["time"] / amps["const"]
        self.assertAlmostEqual(
            ratio, math.exp(-2 * math.pi ** 2 * 0.05 ** 2 / 2),
            delta=0.01)
        self.assertAlmostEqual(
            amps["const"], math.exp(-2 * math.pi ** 2 * 0.05),
            delta=0.03)
        # hyperbol eigenmode, c(t)=1+t, against an
        # independent SciPy ODE reference
        from scipy.integrate import solve_ivp
        sol = solve_ivp(
            lambda tt, y: [y[1],
                           -2 * math.pi ** 2 * (1 + tt) * y[0]],
            [0, 0.05], [1.0, 0.0], rtol=1e-12, atol=1e-14)
        e = env(RECT + "[p,e,t]=initmesh(dl,'Hmax',0.125);"
                " u0=sin(pi*p(1,:)).*sin(pi*p(2,:));"
                f" u=hyperbol(u0',zeros(size(u0')),[0 0.05],"
                f"{BDIR},p,e,t,"
                "@(location,state) 1+state.time,0,0,1);"
                " s=max(u(:,2));")
        self.assertAlmostEqual(get(e).ravel()[0],
                               sol.y[0, -1], delta=0.01)
        # legacy (p,t,u,time) coefficient in parabolic
        e = env(RECT + "[p,e,t]=initmesh(dl,'Hmax',0.5);"
                " u=parabolic(ones(size(p,2),1),[0 0.1],"
                f"{BDIR},p,e,t,"
                "@(p,t,u,time) (1+time)*ones(1,size(t,2)),"
                "0,0,1); s=u(5,2);")
        self.assertTrue(np.isfinite(get(e).ravel()[0]))
        # transient model solve reaches discrete steady state
        e = env("model=createpde();"
                " geometryFromEdges(model,"
                "decsg([3;4;0;1;1;0;0;0;1;1]));"
                " generateMesh(model,'Hmax',0.25,"
                "'GeometricOrder','linear');"
                " specifyCoefficients(model,'m',0,'d',1,"
                "'c',1,'a',0,'f',1);"
                " specifyBoundaryCondition(model,"
                "'dirichlet','Edge',1:4,'u',0);"
                " results=solvepde(model,[0 1]);"
                " s=max(results.NodalSolution(:,2));")
        self.assertAlmostEqual(get(e).ravel()[0],
                               poisson_centre(), delta=0.005)

    def test_d8_estimator_and_selection(self):
        # exact linear field: zero indicator
        e = env(RECT + "[p,e,t]=initmesh(dl,'Hmax',0.5);"
                " u=p(1,:)'+2*p(2,:)';"
                " errf=pdejmps(p,t,1,0,0,u,0.15,0.15,1);"
                " s=max(abs(errf));")
        self.assertLess(get(e).ravel()[0], 1e-24)
        # indicator decays under uniform refinement
        e = env(RECT + "[p,e,t]=initmesh(dl,'Hmax',0.25);"
                f" u=elliptic({BDIR},p,e,t,1,0,1);"
                " err1=max(pdejmps(p,t,1,0,1,u,0.15,0.15,1));"
                " [p,e,t]=initmesh(dl,'Hmax',0.125);"
                f" u=elliptic({BDIR},p,e,t,1,0,1);"
                " err2=max(pdejmps(p,t,1,0,1,u,0.15,0.15,1));"
                " s=err2/err1;")
        self.assertLess(get(e).ravel()[0], 0.3)
        # selection functions on a known indicator
        e = env("s=pdeadworst([0 1 0;0 0 1],[1;2;3;1],"
                "1,0,1,[0;0;0],[0.1 0.9 0.4],0.5);")
        np.testing.assert_allclose(get(e).ravel(), [2],
                                   atol=0)
        e = env("s=pdeadgsc([0 1 0;0 0 1],[1;2;3;1],"
                "1,0,1,[0;0;0],[0.1 0.9 0.4],1.5);")
        np.testing.assert_allclose(get(e).ravel(), [2],
                                   atol=0)

    def test_d8_adaptmesh_selective(self):
        exact = poisson_centre()
        # documented order [u,p,e,t], selective refinement
        e = env(RECT + f"[u,p,e,t]=adaptmesh(dl,{BDIR},"
                "1,0,1,'Ngen',3);"
                " s=[size(t,2) max(u) min(pdetriq(p,t))];")
        s = get(e).ravel()
        self.assertNotEqual(int(s[0]) % 128, 0)
        self.assertAlmostEqual(s[1], exact, delta=0.005)
        self.assertGreater(s[2], 0.3)
        # regular refinement method and gsc selection
        e = env(RECT + f"[u,p,e,t]=adaptmesh(dl,{BDIR},"
                "1,0,1,'Ngen',3,'Rmethod','regular');"
                " s=[size(t,2) max(u)];")
        self.assertAlmostEqual(get(e).ravel()[1], exact,
                               delta=0.005)
        e = env(RECT + f"[u,p,e,t]=adaptmesh(dl,{BDIR},"
                "1,0,1,'Maxt',400,'Tripick','pdeadgsc',"
                "'Par',2); s=[size(t,2) max(u)];")
        s = get(e).ravel()
        self.assertGreater(s[0], 128)
        self.assertAlmostEqual(s[1], exact, delta=0.005)
        # house options keep house order and uniform counts
        e = env(RECT + f"[p,e,t,u]=adaptmesh(dl,{BDIR},"
                "1,0,1,'Maxiter',2,'Hmax',0.5);"
                " s=[size(t,2) max(u)];")
        s = get(e).ravel()
        self.assertEqual(s[0], 128)
        self.assertAlmostEqual(s[1], exact, delta=0.005)

    # ---- remainders, pinned expectedFailure ----
    @unittest.expectedFailure
    def test_d1_border_segments_remainder(self):
        # decsg minimal-region border segments (left and
        # right labels both nonzero) not reproduced
        e = env("gd=[[3;4;0;1;1;0;0;0;1;1],"
                "[3;4;0.5;1.5;1.5;0.5;0;0;1;1]];"
                " dl=decsg(gd,'R1+R2',{'R1','R2'});"
                " s=sum((dl(6,:)>0).*(dl(7,:)>0));")
        self.assertGreater(get(e).ravel()[0], 0)

    @unittest.expectedFailure
    def test_d2_geometry_function_remainder(self):
        # initmesh with a geometry function handle
        e = env("[p,e,t]=initmesh(@(s) s,'Hmax',0.5);"
                " s=size(p,2);")
        self.assertGreater(get(e).ravel()[0], 0)

    @unittest.expectedFailure
    def test_d3_boundary_function_remainder(self):
        # assempde with a boundary function handle
        e = env(RECT + "[p,e,t]=initmesh(dl,'Hmax',0.5);"
                " u=assempde(@(p,e,u,time) deal(0,0,1,0),"
                "p,e,t,1,0,1); s=max(u);")
        self.assertGreater(get(e).ravel()[0], 0)

    @unittest.expectedFailure
    def test_d8_geometry_file_remainder(self):
        # adaptmesh with geometry/boundary file names
        e = env("[u,p,e,t]=adaptmesh('cirsg','cirsb',"
                "1,0,0); s=size(t,2);")
        self.assertGreater(get(e).ravel()[0], 0)


if __name__ == "__main__":
    unittest.main()
