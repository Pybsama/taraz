#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 714 Curve Fitting spline remainder (Lane 2).

fit/fittype core was built in steps 446/449 and step 298
explicitly left csapi/fnint/fnplt/spapi uncounted; "Curve
Fitting" in PHASES-fa.md appears only in those steps.
Absence of all 24 names below verified against mr.BUILTINS
before building (total 5628 at first check, moving with
parallel lanes); this file adds exactly 24.  Contracts
from the official MathWorks Curve Fitting Toolbox lists
and reference pages: spmak(knots,coefs) with
order=length(knots)-number and documented spmak(1:10,3:8);
ppmak(breaks,coefs); spapi(knots,x,y) with
k=length(knots)-length(x), spapi(k,x,y) equivalent to
spapi(aptknt(x,k),x,y), repeated sites as derivative
conditions (documented osculatory example); spap2
least-squares with weights and spap2(l,k,x,y) l pieces;
spaps(x,y,tol) cubic smoothing with weighted SSE = tol;
csapi not-a-knot cubic ppform; cscvn parametric cubic
curve; augknt exact end multiplicity k and documented
augknt([1 2 3 3 3],2)=[1 1 2 3 3]; aveknt Greville
averages; brk2knt/knt2brk/knt2mlt; aptknt =
augknt([tau(1),aveknt(tau,k),tau(end)],k); fnbrk, fn2fm,
fncmb (incl. fncmb(f,-1)), fnint, fnmin with
[minval,minsite], fnzeros, fnjmp, fnrfn, fnxtr; spcol
collocation with derivative rows at repeated sites; spcrv
control-polygon curve points.  Univariate (vector dim in
coefs); gridded multivariate and core fnval B-form
dispatch are explicit boundaries.  Seeded fuzz (three
seeds) against SciPy BSpline/CubicSpline/make_smoothing_spline
and closed forms.  Undocumented/wrong-case names rejected
and pinned.  Deviations D1-D8 in fuzz714-fa.md, all pinned
expectedFailure.
"""
import math
import random
import unittest

import numpy as np
from scipy.interpolate import (BSpline, CubicSpline,
                               make_smoothing_spline)

import mr

NAMES = ("spmak ppmak spapi spap2 spaps csapi cscvn "
         "augknt aveknt brk2knt knt2brk knt2mlt aptknt "
         "fnbrk fn2fm fncmb fnint fnmin fnzeros fnjmp "
         "fnrfn fnxtr spcol spcrv").split()
REJECTED = ("fm2fn fnmax spval splinefit cftool sftool "
            "splinetool SPAPI Spmak csApi augKnt fnBRK "
            "spCol cscVn ppMak fnInt fnMin fnZeros "
            "aptKnt aveKnt brk2Knt knt2Brk spap3 csap2 "
            "fncmb2").split()


def env(src):
    return mr.run_source(src).env


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


def lit(a):
    a = np.asarray(a, dtype=float)
    if a.size == 0:
        return "[]"
    rows = []
    for row in np.atleast_2d(a):
        rows.append(" ".join(repr(float(v)) for v in row))
    return "[" + ";".join(rows) + "]"


def augknt_ref(breaks, k, mult=1):
    breaks = np.asarray(breaks, float)
    out = [breaks[0]] * k
    for b in breaks[1:-1]:
        out += [b] * mult
    out += [breaks[-1]] * k
    return np.array(out)


def aptknt_ref(tau, k):
    tau = np.asarray(tau, float)
    k = min(k, len(tau))
    if len(tau) > k:
        inner = np.array([np.mean(tau[i + 1:i + k])
                          for i in range(len(tau) - k)])
    else:
        inner = np.zeros(0)
    return augknt_ref(
        np.concatenate([[tau[0]], inner, [tau[-1]]]), k)


class TestFuzz714(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NAMES), 24)
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        self.assertEqual(len(REJECTED), 25)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS)

    def test_help_examples_run(self):
        for n in NAMES:
            ex = [l for l in mr.BUILTIN_HELP[n].splitlines()
                  if l.startswith("مثال:")]
            self.assertEqual(len(ex), 1, n)
            e = env(ex[0][len("مثال:"):].strip())
            self.assertIn("s", e, n)

    def test_documented_examples(self):
        # spmak(1:10,3:8): order 4, number 6
        e = env("o=spmak(1:10,3:8); "
                "s=[o.order o.number o.dim];")
        np.testing.assert_allclose(get(e).ravel(), [4, 6, 1])
        # augknt documented example
        e = env("s=augknt([1 2 3 3 3],2);")
        np.testing.assert_allclose(
            get(e).ravel(), [1, 1, 2, 3, 3])
        e = env("s=augknt([3 2 3 1 3],2);")
        np.testing.assert_allclose(
            get(e).ravel(), [1, 1, 2, 3, 3])
        # spapi documented osculatory example:
        # f(0)=2, f(1)=0, f'(1)=1, f''(1)=2, f(2)=-1
        e = env("o=spapi([0 0 0 0 1 2 2 2 2],"
                "[0 1 1 1 2],[2 0 1 2 -1]); "
                "p=fn2fm(o,'pp'); s=fnval(p,[0 1 2]);")
        np.testing.assert_allclose(
            get(e).ravel(), [2, 0, -1], atol=1e-10)
        # fncmb(f,-1) documented negation form
        e = env("o=fncmb(csapi([0 1 2],[0 1 0]),-1); "
                "s=fnval(o,[0 1 2]);")
        np.testing.assert_allclose(
            get(e).ravel(), [0, -1, 0], atol=1e-12)
        # fnmin returns [minval,minsite]
        e = env("[v,x]=fnmin(ppmak([0 2],[1 -2 1])); "
                "s=[v x];")
        np.testing.assert_allclose(get(e).ravel(), [0, 1])
        # aptknt equally spaced cubic = not-a-knot knots
        e = env("s=aptknt([0 1 2 3 4],4);")
        np.testing.assert_allclose(
            get(e).ravel(), aptknt_ref([0, 1, 2, 3, 4], 4))
        # spaps tolerance: weighted SSE equals tol
        e = env("[o,vals,rho]=spaps([0 1 2 3 4],"
                "[0 1 0 1 0],0.5); "
                "s=sum(([0 1 0 1 0]-vals).^2);")
        np.testing.assert_allclose(
            get(e).ravel(), [0.5], atol=1e-8)
        # fnjmp / fnzeros / fnint closed forms
        e = env("s=[fnjmp(ppmak([0 1 2],[0 0;0 1]),1) "
                "fnzeros(ppmak([0 2],[1 -1]))(1) "
                "fnval(fnint(ppmak([0 1],[1 0])),1)];")
        np.testing.assert_allclose(get(e).ravel(), [1, 1, 0.5])
        # validation errors
        for src in (
                "o=spmak([0 1],[1 2 3]); s=1;",
                "o=ppmak([0 0],[0 1]); s=1;",
                "o=spapi(4,[0 1],[0 1 2]); s=1;",
                "o=csapi([0 0],[1 2]); s=1;",
                "o=fn2fm(csapi([0 1],[0 1]),'st'); s=1;",
                "o=fncmb(csapi([0 1],[0 1]),'%',2); s=1;",
                "s=spcol([1 0],2,[0.5]);",
                "o=cscvn([0 0;0 0]); s=1;"):
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_fuzz_three_seeds(self):
        cases = elements = mismatches = 0
        for seed in (714, 1714, 2714):
            rng = random.Random(seed)
            for _case in range(120):
                n = rng.randint(6, 9)
                x = np.sort(np.array(
                    [0.0] + [rng.uniform(0.2, 2.8)
                             for _ in range(n - 2)] + [3.0]))
                y = np.array([rng.uniform(-2, 2)
                              for _ in range(n)])
                k = rng.randint(2, 5)
                q = np.linspace(0.05, 2.95, 7)
                # spapi reference
                knots_api = aptknt_ref(x, k)
                A = BSpline.design_matrix(
                    x, knots_api, k - 1).toarray()
                c_api = np.linalg.solve(A, y)
                want_api = BSpline(
                    knots_api, c_api, k - 1)(q)
                # csapi reference
                cs = CubicSpline(x, y, bc_type="not-a-knot")
                want_cs = cs(q)
                # spap2 reference (knots given)
                breaks2 = np.array([0.0, 1.0, 2.0, 3.0])
                knots2 = augknt_ref(breaks2, 4)
                A2 = BSpline.design_matrix(
                    x, knots2, 3).toarray()
                w = np.array([rng.uniform(0.5, 2)
                              for _ in range(n)])
                c2, *_ = np.linalg.lstsq(
                    A2 * np.sqrt(w)[:, None],
                    y * np.sqrt(w), rcond=None)
                want_ap2 = BSpline(knots2, c2, 3)(q)
                # spaps reference: make_smoothing_spline
                # with lambda bisected so SSE = tol
                tol = rng.uniform(0.05, 1.5)
                Xl = np.vstack([x, np.ones(len(x))]).T
                coef_l, *_ = np.linalg.lstsq(Xl, y,
                                             rcond=None)
                sse_lin = float(np.sum((y - Xl @ coef_l) ** 2))
                lo_l, hi_l = 0.0, 1.0
                while tol < sse_lin and np.sum(
                        (y - make_smoothing_spline(
                            x, y, lam=hi_l)(x)) ** 2) < tol:
                    hi_l *= 10
                for _ in range(80):
                    mid = math.sqrt(max(lo_l, 1e-300) * hi_l) \
                        if lo_l > 0 else hi_l / 2
                    sse_mid = np.sum((y - make_smoothing_spline(
                        x, y, lam=mid)(x)) ** 2)
                    if sse_mid < tol:
                        lo_l = mid
                    else:
                        hi_l = mid
                if tol >= sse_lin:
                    want_aps = coef_l[0] * q + coef_l[1]
                    sse_aps = sse_lin
                else:
                    us = make_smoothing_spline(
                        x, y, lam=0.5 * (lo_l + hi_l))
                    want_aps = us(q)
                    sse_aps = tol
                # spmak / fn2fm / fnint reference
                coefs_m = np.array(
                    [rng.uniform(-2, 2) for _ in range(6)])
                knots_m = augknt_ref(
                    np.array([0.0, 1.0, 2.0, 3.0]), 4)
                bs_m = BSpline(knots_m, coefs_m, 3)
                want_m = bs_m(q)
                anti = bs_m.antiderivative()
                want_int = anti(q) - anti(0.0) + 0.7
                # knot utilities closed forms
                want_aug = augknt_ref(
                    np.array([0.0, 1.0, 2.0, 3.0]), 4)
                want_ave = np.array([
                    np.mean(knots_m[i + 1:i + 4])
                    for i in range(6)])
                want_apt = aptknt_ref(x, 4)
                # fncmb arithmetic on csapi
                want_cmb = 2 * cs(q) + 0.5
                want_mul = cs(q) * cs(q)
                # fnrfn / fnxtr preserve polynomial values
                qx = np.array([-0.5, 0.5, 3.5])
                want_xtr = cs(qx)
                # spcol reference incl derivative row
                tau = np.array([0.5, 1.5, 1.5, 2.5])
                cols = []
                for j in range(len(knots2) - 4):
                    cj = np.zeros(len(knots2) - 4)
                    cj[j] = 1.0
                    bj = BSpline(knots2, cj, 3)
                    cols.append([
                        bj(tau[0]), bj(tau[1]),
                        bj.derivative(1)(tau[2]), bj(tau[3])])
                want_col = np.array(cols).T.ravel(order="F")
                # cscvn reference (chord parameter)
                pts = np.array([[0.0, 1.0, 2.0, 3.0],
                                [rng.uniform(-1, 1)
                                 for _ in range(4)]])
                seg = np.linalg.norm(
                    np.diff(pts, axis=1), axis=0)
                tpar = np.concatenate([[0], np.cumsum(seg)])
                want_cvn = np.array([
                    CubicSpline(tpar, pts[d],
                                bc_type="not-a-knot")(tpar)
                    for d in range(2)]).ravel(order="F")
                # spcrv reference
                ctrl = np.array(
                    [[0.0, 1.0, 2.0, 3.0],
                     [rng.uniform(-1, 1) for _ in range(4)]])
                knots_crv = augknt_ref(
                    np.linspace(0, 1, 3), 3)
                m_crv = max(10 * (4 - 3 + 1), 20)
                x_crv = np.linspace(0, 1, m_crv)
                A_crv = BSpline.design_matrix(
                    x_crv, knots_crv, 2).toarray()
                want_crv = (ctrl @ A_crv.T).ravel(order="F")
                # fnmin / fnzeros quadratic closed form
                a_q = rng.uniform(0.5, 2)
                b_q = rng.uniform(0.5, 2.5)
                # a*(x-b)^2 - 1 on [0,3]: min -1 at b,
                # roots b +- 1/sqrt(a) (may leave [0,3])
                c_q = np.array([a_q, -2 * a_q * b_q,
                                a_q * b_q * b_q - 1])
                roots_q = sorted(
                    r for r in (b_q - 1 / math.sqrt(a_q),
                                b_q + 1 / math.sqrt(a_q))
                    if 0 <= r <= 3)
                src = (
                    f"x={lit(x)}; y={lit(y)}; q={lit(q)}; "
                    f"o1=spapi({k},x,y); "
                    "p1=fn2fm(o1,'pp'); "
                    f"o2=csapi(x,y); "
                    f"o3=spap2({lit(knots2)},4,x,y,{lit(w)}); "
                    "p3=fn2fm(o3,'pp'); "
                    f"[o4,vals4,rho4]=spaps(x,y,{tol!r}); "
                    "p4=fn2fm(o4,'pp'); "
                    f"o5=spmak({lit(knots_m)},{lit(coefs_m)}); "
                    "p5=fn2fm(o5,'pp'); "
                    "i5=fnint(o5,0.7); p5i=fn2fm(i5,'pp'); "
                    f"o6=fncmb(fncmb(o2,'*',2),'+',0.5); "
                    "o7=fncmb(o2,'*',o2); "
                    "o8=fnrfn(o2,[0.7 1.9]); "
                    "o9=fnxtr(o2,[-1 4]); "
                    f"[brk,mlt]=knt2brk({lit(knots_m)}); "
                    f"quad=ppmak([0 3],{lit(c_q)}); "
                    "[vmin,xmin]=fnmin(quad); "
                    "z=fnzeros(quad); "
                    f"cvn=cscvn({lit(pts)}); "
                    f"crv=spcrv({lit(ctrl)},3); "
                    "s=[fnval(p1,q) fnval(o2,q) fnval(p3,q) "
                    "fnval(p4,q) sum((y-vals4).^2) "
                    "fnval(p5,q) fnval(p5i,q) "
                    f"augknt([0 1 2 3],4) aveknt({lit(knots_m)},4) "
                    "aptknt(x,4) brk mlt "
                    f"brk2knt([0 1 2],[2 1 2]) "
                    f"knt2mlt({lit(knots_m)}) "
                    "fnval(o6,q) fnval(o7,q) fnval(o8,q) "
                    f"fnval(o9,{lit(qx)}) "
                    f"reshape(spcol({lit(knots2)},4,{lit(tau)}),1,[]) "
                    f"reshape(fnval(cvn,{lit(tpar)}),1,[]) "
                    "reshape(crv,1,[]) "
                    "vmin xmin reshape(z,1,[]) "
                    "fnbrk(o5,'order') fnbrk(o2,'pieces') "
                    "fnjmp(ppmak([0 1 2],[0 0;0 1]),1)];")
                e = env(src)
                got = get(e).ravel()
                want = np.concatenate([
                    want_api, want_cs, want_ap2, want_aps,
                    [sse_aps], want_m, want_int,
                    want_aug, want_ave, want_apt,
                    [0, 1, 2, 3], [4, 1, 1, 4],
                    [0, 0, 1, 2, 2],
                    [4, 4, 4, 4, 1, 1, 4, 4, 4, 4],
                    want_cmb, want_mul, want_cs, want_xtr,
                    want_col, want_cvn, want_crv,
                    [-1, b_q],
                    np.array([roots_q, roots_q]).ravel(order="F")
                    if roots_q else np.zeros(0),
                    [4, n - 1, 1]])
                cases += 1
                elements += len(want)
                ok = got.size == want.size and np.allclose(
                    got, want, rtol=1e-6, atol=2e-6)
                if not ok:
                    mismatches += 1
                    if mismatches <= 3:
                        print("mismatch", seed, _case, tol, x, y,
                              got.size, want.size,
                              np.max(np.abs(got - want))
                              if got.size == want.size
                              else "",
                              np.where(np.abs(got - want)
                                       > 1e-6)[0][:20]
                              if got.size == want.size
                              else "")
        print(f"fuzz714 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 300)
        self.assertGreaterEqual(elements, 3000)

    # ---- D7 pin remains; D1-D6 and D8 pins removed in step 717 ----






    @unittest.expectedFailure
    def test_d7_spcrv_subdivision_count(self):
        # MATLAB spcrv subdivision point count differs
        # from our sampling count
        e = env("o=spcrv([0 1 2 3;0 1 0 1],3); "
                "s=size(o,2);")
        self.assertNotEqual(get(e).ravel()[0], 20)



if __name__ == "__main__":
    unittest.main()
