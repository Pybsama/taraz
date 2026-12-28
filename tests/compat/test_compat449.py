#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 449 (Lane 1): closing Curve Fitting D1-D6
catalogued in fuzz446-fa.md.

D1 callable fit object + feval (cfit/sfit/fittype forms),
D2 surface interpolants naturalinterp / biharmonicinterp /
thinplateinterp, D3 ConstraintPoints (n-by-2 curve, n-by-3
surface, at most numcoeffs points, Interior-Point for
nonlinear), D4 fittype(anonymousFunction) with coefficients /
problem / independent order, D5 bare fitoptions, D6 cfit /
sfit constructors, numargs, quad2d(sfit,...) and plot(fit,...)
dispatch.  References are independent: closed-form polynomial
and exponential values, linear-function reproduction and
symmetry for natural neighbour, scipy RBFInterpolator
thin_plate_spline for biharmonic/thin-plate, KKT-free closed
forms for constrained lines/planes, and exact integrals.
"""
import unittest

import numpy as np
from scipy.interpolate import RBFInterpolator

import mr


def env(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=float)


class TestD1CallableAndFeval(unittest.TestCase):
    def test_cfit_call_and_feval(self):
        e = env("x=(1:5)';y=2*x+1;f=fit(x,y,'poly1');"
                "a=f(3);b=feval(f,3);c=f([0;2.5]);"
                "d=feval(f,[0;2.5]);")
        np.testing.assert_allclose(arr(e, "a"), [[7]], atol=1e-12)
        np.testing.assert_allclose(arr(e, "b"), [[7]], atol=1e-12)
        np.testing.assert_allclose(arr(e, "c"), [[1], [6]],
                                   atol=1e-12)
        np.testing.assert_allclose(arr(e, "d"), [[1], [6]],
                                   atol=1e-12)

    def test_sfit_call_forms(self):
        e = env("[X,Y]=meshgrid(0:2,0:2);"
                "sf=fit([X(:) Y(:)],1+2*X(:)+3*Y(:),"
                "'poly11');"
                "a=sf(1,2);b=sf([1 2]);c=feval(sf,[1 2]);"
                "d=feval(sf,[0;1],[1;1]);"
                "g=sf([0;1],[1;1]);")
        np.testing.assert_allclose(arr(e, "a"), [[9]], atol=1e-10)
        np.testing.assert_allclose(arr(e, "b"), [[9]], atol=1e-10)
        np.testing.assert_allclose(arr(e, "c"), [[9]], atol=1e-10)
        np.testing.assert_allclose(arr(e, "d"), [[4], [6]],
                                   atol=1e-10)
        np.testing.assert_allclose(arr(e, "g"), [[4], [6]],
                                   atol=1e-10)

    def test_fittype_feval_and_call(self):
        # documented example: f=fittype('a*x^2+b*exp(n*x)');
        # feval(f,1,10.3,-1e2,X), f(1,10.3,-1e2,X)
        e = env("f=fittype('a*x^2+b*exp(n*x)');"
                "a=feval(f,1,10.3,-100,2);"
                "b=f(1,10.3,-100,2);")
        want = 4 + 10.3 * np.exp(-200)
        np.testing.assert_allclose(arr(e, "a"), [[want]],
                                   atol=1e-12)
        np.testing.assert_allclose(arr(e, "b"), [[want]],
                                   atol=1e-12)

    def test_interp_and_normalize_call(self):
        e = env("f=fit([0;1;2;3],[0;1;1;2],'linearinterp');"
                "a=f(0.5);b=feval(f,2.5);"
                "g=fit((1:4)',2*(1:4)'+1,'poly1',"
                "'Normalize','on');c=g(10);d=feval(g,0);")
        np.testing.assert_allclose(
            [arr(e, k)[0, 0] for k in "abcd"],
            [0.5, 1.5, 21, 1], atol=1e-10)

    def test_struct_indexing_unchanged(self):
        e = env("s=struct('a',{1,2});t=s(2);v=t.a;"
                "u=s(end);w=u.a;")
        np.testing.assert_allclose(arr(e, "v"), [[2]])
        np.testing.assert_allclose(arr(e, "w"), [[2]])


class TestD2SurfaceInterpolants(unittest.TestCase):
    PTS = "[0 0;1 0;0 1;1 1;0.5 0.5]"
    Z = "[0;1;1;2;1]"

    def test_all_three_interpolate(self):
        for model in ("naturalinterp", "biharmonicinterp",
                      "thinplateinterp"):
            e = env(f"f=fit({self.PTS},{self.Z},'{model}');"
                    "rs=f.residuals;a=f(0.5,0.5);"
                    "b=feval(f,[0 0;1 1]);nc=numcoeffs(f);"
                    "ct=category(f);")
            np.testing.assert_allclose(
                arr(e, "rs"), np.zeros((5, 1)), atol=1e-9,
                err_msg=model)
            np.testing.assert_allclose(arr(e, "a"), [[1]],
                                       atol=1e-9, err_msg=model)
            np.testing.assert_allclose(arr(e, "b"), [[0], [2]],
                                       atol=1e-9, err_msg=model)
            np.testing.assert_allclose(arr(e, "nc"), [[0]])
            self.assertEqual(e["ct"], "interpolant")

    def test_natural_reproduces_plane_and_symmetry(self):
        # Sibson weights sum to 1 with weighted centroid equal
        # to the query, so a plane is reproduced exactly,
        # including linear extrapolation outside the hull.
        e = env("X=[0 0;2 0;0 3;2 3;1 1;0.4 2.2];"
                "z=1+2*X(:,1)+3*X(:,2);"
                "f=fit(X,z,'naturalinterp');"
                "q=[0.7 1.1;1.9 0.2;3 4;-1 0.5];"
                "v=feval(f,q);")
        q = np.array([[0.7, 1.1], [1.9, 0.2], [3, 4],
                      [-1, 0.5]])
        np.testing.assert_allclose(
            arr(e, "v"), (1 + 2 * q[:, 0] + 3 * q[:, 1])
            .reshape(-1, 1), atol=1e-9)

    def test_biharmonic_thinplate_vs_scipy_rbf(self):
        pts = np.array([[0., 0.], [1., 0.], [0., 1.],
                        [1., 1.], [0.5, 0.5], [0.2, 0.8]])
        z = np.sin(pts[:, 0] * 2) + pts[:, 1] ** 2
        q = np.array([[0.3, 0.4], [0.9, 0.1], [1.5, -0.5]])
        want = RBFInterpolator(
            pts, z, kernel="thin_plate_spline")(q)
        src_pts = "[" + ";".join(f"{a} {b}" for a, b in pts) \
            + "]"
        src_z = "[" + ";".join(repr(v) for v in z) + "]"
        src_q = "[" + ";".join(f"{a} {b}" for a, b in q) + "]"
        for model in ("biharmonicinterp", "thinplateinterp"):
            e = env(f"f=fit({src_pts},{src_z},'{model}');"
                    f"v=feval(f,{src_q});")
            np.testing.assert_allclose(
                arr(e, "v"), want.reshape(-1, 1), atol=1e-9,
                err_msg=model)

    def test_surface_xyz_form_and_fittype(self):
        e = env("ft=fittype('naturalinterp');"
                "in=indepnames(ft);"
                "f=fit([0;1;0;1],[0;0;1;1],[0;1;1;2],"
                "'thinplateinterp');a=f(0.5,0.5);"
                "[dzx,dzy]=differentiate(f,[0.5],[0.5]);")
        self.assertEqual([c[0] for c in e["in"].data],
                         ["x", "y"])
        np.testing.assert_allclose(arr(e, "a"), [[1]], atol=1e-9)
        # z=x+y plane: thin-plate derivative is (1,1)
        np.testing.assert_allclose(arr(e, "dzx"), [[1]],
                                   atol=1e-6)
        np.testing.assert_allclose(arr(e, "dzy"), [[1]],
                                   atol=1e-6)

    def test_curve_form_rejected(self):
        with self.assertRaises(mr.EvalError):
            env("f=fit([1;2;3],[1;2;3],'naturalinterp');")


class TestD3ConstraintPoints(unittest.TestCase):
    def test_line_through_origin_point(self):
        # forcing (0,1) on poly1 with data (1,3),(2,5),(3,9):
        # slope=sum x(y-1)/sum x^2=(2+8+24)/14=34/14
        e = env("f=fit([1;2;3],[3;5;9],'poly1',"
                "'ConstraintPoints',[0 1]);"
                "cv=coeffvalues(f);a=f(0);")
        np.testing.assert_allclose(arr(e, "cv"),
                                   [[34 / 14, 1]], atol=1e-10)
        np.testing.assert_allclose(arr(e, "a"), [[1]],
                                   atol=1e-12)

    def test_two_points_determine_line(self):
        e = env("x=(1:5)';y=2*x+1;"
                "f=fit(x,y,'poly1','ConstraintPoints',"
                "[0 1;10 21]);cv=coeffvalues(f);")
        np.testing.assert_allclose(arr(e, "cv"), [[2, 1]],
                                   atol=1e-10)

    def test_options_object_and_tolcon(self):
        e = env("o=fitoptions('poly1','ConstraintPoints',"
                "[0 0],'TolCon',1e-9);"
                "f=fit([1;2;3],[1;2;4],'poly1',o);"
                "cv=coeffvalues(f);cp=o.ConstraintPoints;")
        # slope through origin: (1+4+12)/(1+4+9)=17/14
        np.testing.assert_allclose(arr(e, "cv"),
                                   [[17 / 14, 0]], atol=1e-10)
        np.testing.assert_allclose(arr(e, "cp"), [[0, 0]])

    def test_surface_constraint(self):
        e = env("[X,Y]=meshgrid(0:2,0:2);"
                "z=1+X(:)+2*Y(:);"
                "f=fit([X(:) Y(:)],z,'poly11',"
                "'ConstraintPoints',[0 0 5]);"
                "a=f(0,0);cv=coeffvalues(f);")
        np.testing.assert_allclose(arr(e, "a"), [[5]],
                                   atol=1e-9)
        self.assertEqual(arr(e, "cv").shape, (1, 3))

    def test_nonlinear_interior_point(self):
        e = env("x=(0:0.5:3)';y=2*exp(0.5*x);"
                "f=fit(x,y,'exp1','ConstraintPoints',[0 2],"
                "'Algorithm','Interior-Point');"
                "cv=coeffvalues(f);a=f(0);")
        np.testing.assert_allclose(arr(e, "cv"), [[2, 0.5]],
                                   atol=1e-7)
        np.testing.assert_allclose(arr(e, "a"), [[2]],
                                   atol=1e-9)

    def test_constraint_validation(self):
        for src in (
                # more points than coefficients (poly1: 2)
                "f=fit([1;2;3],[1;2;3],'poly1',"
                "'ConstraintPoints',[0 0;1 1;2 2]);",
                # wrong width for a curve
                "f=fit([1;2;3],[1;2;3],'poly1',"
                "'ConstraintPoints',[0 0 0]);",
                # nonparametric fits do not accept them
                "f=fit([1;2;3],[1;2;3],'linearinterp',"
                "'ConstraintPoints',[0 0]);",
                # infeasible: same x, two y, on a line
                "f=fit([1;2;3],[1;2;3],'poly1',"
                "'ConstraintPoints',[0 0;0 1]);"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestD4FittypeHandle(unittest.TestCase):
    def test_basic_handle(self):
        e = env("ft=fittype(@(a,b,x) a*x+b);"
                "cn=coeffnames(ft);v=[numcoeffs(ft) "
                "numargs(ft) islinear(ft)];"
                "in=indepnames(ft);an=argnames(ft);")
        self.assertEqual([c[0] for c in e["cn"].data],
                         ["a", "b"])
        np.testing.assert_allclose(arr(e, "v"), [[2, 3, 1]])
        self.assertEqual([c[0] for c in e["in"].data], ["x"])
        self.assertEqual([c[0] for c in e["an"].data],
                         ["a", "b", "x"])

    def test_handle_fit_and_call(self):
        e = env("x=(1:5)';y=2*x+1;"
                "f=fit(x,y,fittype(@(a,b,x) a*x+b));"
                "cv=coeffvalues(f);z=f(3);w=feval(f,0);")
        np.testing.assert_allclose(arr(e, "cv"), [[2, 1]],
                                   atol=1e-10)
        np.testing.assert_allclose(arr(e, "z"), [[7]],
                                   atol=1e-10)
        np.testing.assert_allclose(arr(e, "w"), [[1]],
                                   atol=1e-10)

    def test_handle_nonlinear_captured(self):
        e = env("c=10;x=(0:0.25:2)';"
                "y=3*exp(0.4*x)+c;"
                "ft=fittype(@(a,b,x) a*exp(b*x)+c);"
                "f=fit(x,y,ft,'StartPoint',[2 0.2]);"
                "cv=coeffvalues(f);z=f(0);")
        np.testing.assert_allclose(arr(e, "cv"), [[3, 0.4]],
                                   atol=1e-7)
        np.testing.assert_allclose(arr(e, "z"), [[13]],
                                   atol=1e-7)

    def test_handle_problem_and_surface(self):
        e = env("g=fittype(@(a,b,c,d,x,y) "
                "a*x.^2+b*x+c*exp(-(y-d).^2),"
                "'problem',{'c','d'},'independent',"
                "{'x','y'},'dependent','z');"
                "cn=coeffnames(g);pn=probnames(g);"
                "v=numargs(g);"
                "[X,Y]=meshgrid(0:2,0:2);"
                "z=2*X(:).^2+3*X(:)+5*exp(-(Y(:)-1).^2);"
                "f=fit([X(:) Y(:)],z,g,'problem',{5,1});"
                "cv=coeffvalues(f);pv=probvalues(f);"
                "w=f(1,1);")
        self.assertEqual([c[0] for c in e["cn"].data],
                         ["a", "b"])
        self.assertEqual([c[0] for c in e["pn"].data],
                         ["c", "d"])
        np.testing.assert_allclose(arr(e, "v"), [[6]])
        np.testing.assert_allclose(arr(e, "cv"), [[2, 3]],
                                   atol=1e-8)
        np.testing.assert_allclose(arr(e, "pv"), [[5, 1]])
        np.testing.assert_allclose(arr(e, "w"), [[10]],
                                   atol=1e-8)

    def test_handle_direct_in_fit(self):
        e = env("x=(0:0.5:3)';y=1.5*x.^2;"
                "f=fit(x,y,@(a,x) a*x.^2);"
                "cv=coeffvalues(f);")
        np.testing.assert_allclose(arr(e, "cv"), [[1.5]],
                                   atol=1e-9)

    def test_handle_validation(self):
        for src in (
                "ft=fittype(@(x) x+1);",
                "ft=fittype(@(a,b,x) a*x+b,"
                "'independent',{'y'});",
                "ft=fittype(@sin);"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestD5BareFitoptions(unittest.TestCase):
    def test_bare(self):
        e = env("o=fitoptions;v=strcmp(o.Method,'None');"
                "w=strcmp(o.Normalize,'off');")
        np.testing.assert_allclose(arr(e, "v"), [[1]])
        np.testing.assert_allclose(arr(e, "w"), [[1]])

    def test_bare_then_fit(self):
        e = env("o=fitoptions;o.Normalize='on';"
                "f=fit((1:4)',2*(1:4)'+1,'poly1',o);"
                "z=f(10);")
        np.testing.assert_allclose(arr(e, "z"), [[21]],
                                   atol=1e-10)


class TestD6ConstructorsDispatch(unittest.TestCase):
    def test_exist_and_numargs(self):
        e = env("v=[exist('cfit') exist('sfit') "
                "exist('numargs')];"
                "f=fittype('a*x^2+b*exp(n*x)');"
                "n=numargs(f);")
        np.testing.assert_allclose(arr(e, "v"), [[5, 5, 5]])
        np.testing.assert_allclose(arr(e, "n"), [[4]])

    def test_cfit_constructor(self):
        e = env("f=fittype('a*x^2+b*exp(n*x)');"
                "c=cfit(f,1,10.3,-100);"
                "cv=coeffvalues(c);z=c(2);w=feval(c,0);"
                "n=numargs(c);")
        np.testing.assert_allclose(arr(e, "cv"),
                                   [[1, 10.3, -100]])
        np.testing.assert_allclose(arr(e, "z"), [[4]],
                                   atol=1e-12)
        np.testing.assert_allclose(arr(e, "w"), [[10.3]],
                                   atol=1e-12)
        np.testing.assert_allclose(arr(e, "n"), [[4]])

    def test_sfit_constructor_and_problem(self):
        e = env("ft=fittype('a*(x-b)^n','problem','n');"
                "c=cfit(ft,1.8,0.7,2);z=c(1.7);"
                "pv=probvalues(c);"
                "sf=sfit(fittype('poly11'),1,2,3);"
                "w=sf(1,1);cv=coeffvalues(sf);")
        np.testing.assert_allclose(arr(e, "z"), [[1.8]],
                                   atol=1e-12)
        np.testing.assert_allclose(arr(e, "pv"), [[2]])
        # poly11 terms p00 p10 p01 (total degree 1)
        np.testing.assert_allclose(arr(e, "w"), [[6]],
                                   atol=1e-12)
        np.testing.assert_allclose(arr(e, "cv"),
                                   [[1, 2, 3]])

    def test_constructor_validation(self):
        for src in (
                "c=cfit(fittype('poly1'),1);",
                "c=cfit(fittype('poly11'),1,2,3);",
                "sf=sfit(fittype('poly1'),1,2);",
                "n=numargs(42);"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)

    def test_quad2d_sfit(self):
        e = env("[X,Y]=meshgrid(0:2,0:2);"
                "sf=fit([X(:) Y(:)],1+X(:)+2*Y(:),"
                "'poly11');q=quad2d(sf,0,1,0,1);"
                "[q2,eb]=quad2d(sf,0,1,0,@(x) 1-x);")
        # int_0^1 int_0^1 (1+x+2y) dy dx = 1+1/2+1
        np.testing.assert_allclose(arr(e, "q"), [[2.5]],
                                   atol=1e-9)
        # triangle: int_0^1 [(1+x)(1-x)+(1-x)^2] dx
        # = int (2-2x) dx = 1
        np.testing.assert_allclose(arr(e, "q2"), [[1]],
                                   atol=1e-8)
        self.assertGreaterEqual(arr(e, "eb")[0, 0], 0)

    def test_plot_dispatch(self):
        r = mr.run_source(
            "x=(1:5)';y=2*x+1;f=fit(x,y,'poly1');"
            "plot(f,x,y);")
        self.assertTrue(r.output)
        r = mr.run_source(
            "x=(1:5)';y=2*x+1;f=fit(x,y,'poly1');"
            "plot(f,'r-',x,y,'o','residuals');")
        self.assertTrue(r.output)
        r = mr.run_source(
            "[X,Y]=meshgrid(0:2,0:2);"
            "sf=fit([X(:) Y(:)],X(:)+Y(:),'poly11');"
            "plot(sf,[X(:) Y(:)],X(:)+Y(:));")
        self.assertTrue(r.output)


if __name__ == "__main__":
    unittest.main()
