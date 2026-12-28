#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 610 System Identification Toolbox remainder.

Core SysID was built in step 438 and its D1-D4 closed in step
441; this step builds the documented-but-absent remainder
(24 names, all absent at lane start with 4,855 builtins):
idproc, idgrey, idnlgrey, idnlhw, greyest, nlgreyest, nlhw,
init, getpar, setpar, findstates, data2state, merge, getexp,
idresamp, arxOptions, n4sidOptions, ssestOptions,
tfestOptions, procestOptions, greyestOptions,
nlgreyestOptions, nlhwOptions, idresampOptions.  Contracts
from official MathWorks pages (idproc NaN defaults and
'P1D' example values, idgrey odefun returning [A,B,C,D],
idnlgrey Order [ny nu nx], idnlhw Orders [nb nf nk] with
cell B/F, merge/getexp multiexperiment data, idresamp
[P Q] rate and R Ts factor, options Focus/Display/
SearchMethod).  Seeded fuzz (three seeds) against
independent references written separately here: exact ZOH
discretization and analytic simulation for grey-box
recovery, direct nonlinear simulation, Hammerstein-Wiener
simulation, scipy resample_poly, and linear least squares
for initial states.  Twelve undocumented names rejected.
Deviations D1-D8 in fuzz610-fa.md; D1-D7 closed or
half-closed in step 613 (compat613-fa.md), D8
recorded without a pin.
"""
import unittest

import numpy as np
from scipy.linalg import expm
from scipy.signal import resample_poly

import mr

NAMES = ("idproc idgrey idnlgrey idnlhw greyest nlgreyest "
         "nlhw init getpar setpar findstates data2state "
         "merge getexp idresamp arxOptions n4sidOptions "
         "ssestOptions tfestOptions procestOptions "
         "greyestOptions nlgreyestOptions nlhwOptions "
         "idresampOptions").split()
REJECTED = ("nlhwest idhw greyModel nlgrey procModel "
            "idresample mergeData getExperiment findStates "
            "data2states arxOption nlhwOption").split()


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


def sim_ss(A, B, C, D, u, x0):
    x = np.asarray(x0, float).copy()
    ys = []
    for uk in u:
        ys.append(C @ x + D @ uk)
        x = A @ x + B @ uk
    return np.array(ys), x


class TestFuzz610(unittest.TestCase):
    def test_names_and_rejected(self):
        self.assertEqual(len(NAMES), 24)
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS, n)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS, n)
            e = env(f"s=exist('{n}');")
            self.assertEqual(float(get(e).ravel()[0]), 0.0, n)

    def test_documented_examples(self):
        # idproc: NaN defaults; documented P1D example values
        e = env("m=idproc('P1'); s=[isnan(m.Kp) isnan(m.Tp1)];"
                " m2=idproc('p1d','Kp',0.2,'Tp1',2,'Td',1.57);"
                " t=[m2.Kp m2.Tp1 m2.Td];")
        np.testing.assert_allclose(get(e).ravel(), [1, 1],
                                   atol=0)
        np.testing.assert_allclose(get(e, "t").ravel(),
                                   [0.2, 2, 1.57], atol=0)
        # idgrey motor example: A=[0 1;0 -1/tau], B=[0;G/tau]
        e = env("m=idgrey(@(tau) deal([0 1;0 -1/tau],"
                "[0;3/tau],eye(2),zeros(2,1)),2,'c');"
                " s=[m.A(2,2) m.B(2) m.Order];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [-0.5, 1.5, 2, 1, 2],
                                   atol=1e-12)
        # idnlgrey DC-motor example shape
        e = env("m=idnlgrey('dcmotor_m',[2 1 2],[1;0.28],"
                "[0;0],0,'Name','DC-motor');"
                " s=[m.Order m.Parameters.Value' m.Ts];")
        np.testing.assert_allclose(
            get(e).ravel(), [2, 1, 2, 1, 0.28, 0], atol=0)
        # idnlhw documented B/F cell assignment form
        e = env("m=idnlhw([2,2,0],[],'idSaturation',"
                "'B',{[0.8,1]},'F',{[1,-1.2,0.5]});"
                " s=[m.B{1} m.F{1}];")
        np.testing.assert_allclose(
            get(e).ravel(), [0.8, 1, 1, -1.2, 0.5], atol=0)
        # merge/getexp documented pattern
        e = env("d1=iddata([1;2],[1;1],0.1);"
                " d2=iddata([3;4;5],[1;1;1],0.1);"
                " d3=iddata([6],[1],0.1);"
                " dall=merge(d1,d2,d3); s=getexp(dall,2).y;")
        np.testing.assert_allclose(get(e).ravel(), [3, 4, 5],
                                   atol=0)
        # options documented Focus/Display example
        e = env("o=procestOptions('Focus','simulation',"
                "'Display','on');"
                " s=[strcmp(o.Focus,'simulation') "
                "strcmp(o.Display,'on') "
                "o.SearchOptions.AutoInitThreshold];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [1, 1, 1.05], atol=0)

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

        for seed in (610610, 2718, 42):
            rng = np.random.default_rng(seed)

            # ---- idproc + getpar/setpar/init ----
            for trial in range(10):
                cases += 1
                structure, names = [
                    ("P1", ["Kp", "Tp1"]),
                    ("P1D", ["Kp", "Tp1", "Td"]),
                    ("P2Z", ["Kp", "Tp1", "Tp2", "Tz"]),
                    ("P2U", ["Kp", "Tw", "Zeta"]),
                    ("P0I", ["Kp"]),
                ][trial % 5]
                vals = rng.uniform(0.2, 3.0, len(names))
                nv = ",".join(f"'{n}',{v!r}"
                              for n, v in zip(names, vals))
                e = env(f"m=idproc('{structure}',{nv});"
                        f" s=getpar(m,'Value');"
                        f" m2=setpar(m,{lit(vals * 2)});"
                        f" t=getpar(m2,'Value');"
                        f" m3=init(m,0,{lit(vals)});"
                        f" u=getpar(m3,'Value');")
                close(get(e).ravel(), vals, f"proc{seed}-{trial}")
                close(get(e, "t").ravel(), vals * 2,
                      f"procset{seed}-{trial}")
                close(get(e, "u").ravel(), vals,
                      f"procinit{seed}-{trial}")

            # ---- greyest: continuous 2-param, exact ZOH ----
            for trial in range(6):
                cases += 1
                a_true = float(rng.uniform(-2.0, -0.2))
                b_true = float(rng.uniform(0.3, 2.0))
                ts = float(rng.choice([0.05, 0.1, 0.2]))
                n = 80
                u = rng.normal(size=(n, 1))
                Ad = np.exp(a_true * ts)
                Bd = b_true * (Ad - 1) / a_true
                y, _ = sim_ss(np.array([[Ad]]), np.array([[Bd]]),
                              np.ones((1, 1)), np.zeros((1, 1)),
                              u, np.zeros(1))
                e = env(f"z=iddata({lit(y)},{lit(u)},{ts!r});"
                        f" m0=idgrey(@(a,b) deal(a,b,1,0),"
                        f"[{a_true * 0.7!r};{b_true * 1.3!r}],'c');"
                        f" m=greyest(z,m0,greyestOptions);"
                        f" s=m.Parameters.Value; t=[m.A m.B];")
                close(get(e).ravel(), [a_true, b_true],
                      f"grey{seed}-{trial}", tol=1e-5)
                close(get(e, "t").ravel(), [a_true, b_true],
                      f"greyAB{seed}-{trial}", tol=1e-5)

            # ---- nlgreyest: discrete nonlinear ----
            for trial in range(6):
                cases += 1
                a_t = float(rng.uniform(0.3, 0.8))
                b_t = float(rng.uniform(0.3, 1.0))
                c_t = float(rng.uniform(-0.3, 0.3))
                n = 90
                u = rng.normal(size=n)
                x, ys = 0.0, []
                for uk in u:
                    ys.append(x)
                    x = a_t * x + b_t * uk + c_t * np.sin(x)
                y = np.array(ys).reshape(-1, 1)
                e = env(
                    f"z=iddata({lit(y)},{lit(u.reshape(-1, 1))},1);"
                    f" m0=idnlgrey(@(t,x,u,a,b,c) deal("
                    f"a*x+b*u+c*sin(x),x),[1 1 1],"
                    f"[{a_t + 0.1!r};{b_t - 0.1!r};0],[0],1);"
                    f" m=nlgreyest(z,m0,nlgreyestOptions);"
                    f" s=m.Parameters.Value;")
                close(get(e).ravel(), [a_t, b_t, c_t],
                      f"nlgrey{seed}-{trial}", tol=1e-5)

            # ---- nlgreyest: continuous, exact ZOH data ----
            for trial in range(3):
                cases += 1
                p_t = float(rng.uniform(0.4, 2.0))
                ts = 0.1
                n = 70
                u = rng.normal(size=n)
                Ad = np.exp(-p_t * ts)
                Bd = (1 - Ad) / p_t
                x, ys = 0.0, []
                for uk in u:
                    ys.append(x)
                    x = Ad * x + Bd * uk
                y = np.array(ys).reshape(-1, 1)
                e = env(
                    f"z=iddata({lit(y)},{lit(u.reshape(-1, 1))},"
                    f"{ts!r});"
                    f" m0=idnlgrey(@(t,x,u,p) deal(-p*x+u,x),"
                    f"[1 1 1],[{p_t * 1.4!r}],[0],0);"
                    f" m=nlgreyest(z,m0); s=m.Parameters.Value;")
                close(get(e).ravel(), [p_t],
                      f"nlgreyc{seed}-{trial}", tol=1e-3)

            # ---- nlhw: saturation input + OE linear ----
            for trial in range(6):
                cases += 1
                lo_t = -float(rng.uniform(0.5, 1.2))
                hi_t = float(rng.uniform(0.5, 1.2))
                b_t = float(rng.uniform(0.4, 1.2))
                f_t = float(rng.uniform(-0.85, -0.2))
                n = 160
                u = rng.normal(scale=1.6, size=n)
                w = np.clip(u, lo_t, hi_t)
                x, ys = 0.0, []
                for k in range(n):
                    ys.append(x)
                    x = -f_t * x + b_t * w[k]
                # nk=1: y[k] = b*w[k-1] - f*y[k-1]
                y = np.array(ys).reshape(-1, 1)
                e = env(
                    f"z=iddata({lit(y)},{lit(u.reshape(-1, 1))},1);"
                    f" m=nlhw(z,[1 1 1],'idSaturation',[],"
                    f"nlhwOptions);"
                    f" s=[m.B{{1}} m.F{{1}} "
                    f"m.InputNonlinearity.LinearInterval];")
                close(get(e).ravel(),
                      [b_t, 1.0, f_t, lo_t, hi_t],
                      f"nlhw{seed}-{trial}", tol=1e-4)

            # ---- merge / getexp ----
            for trial in range(8):
                cases += 1
                ts = float(rng.choice([0.05, 0.1, 0.5]))
                exps = []
                srcs = []
                for j in range(3):
                    nj = int(rng.integers(3, 9))
                    yj = rng.normal(size=(nj, 1))
                    uj = rng.normal(size=(nj, 1))
                    exps.append((yj, uj))
                    srcs.append(f"d{j}=iddata({lit(yj)},"
                                f"{lit(uj)},{ts!r});")
                pick = int(rng.integers(1, 4))
                e = env("".join(srcs)
                        + f" dall=merge(d0,d1,d2);"
                        f" s=getexp(dall,{pick}).y;"
                        f" t=getexp(dall,{pick}).u;")
                close(get(e).ravel(), exps[pick - 1][0].ravel(),
                      f"merge{seed}-{trial}")
                close(get(e, "t").ravel(),
                      exps[pick - 1][1].ravel(),
                      f"mergeu{seed}-{trial}")

            # ---- idresamp vs scipy resample_poly ----
            for trial in range(10):
                cases += 1
                n = int(rng.integers(20, 60))
                y = rng.normal(size=(n, 1))
                u = rng.normal(size=(n, 1))
                ts = float(rng.choice([0.05, 0.1, 0.2]))
                P, Q = [(1, 2), (2, 1), (2, 3), (3, 2),
                        (1, 3)][trial % 5]
                yr = resample_poly(y, P, Q, axis=0)
                ur = resample_poly(u, P, Q, axis=0)
                nn = min(len(yr), len(ur))
                e = env(f"[z,r]=idresamp(iddata({lit(y)},"
                        f"{lit(u)},{ts!r}),[{P} {Q}],"
                        f"idresampOptions);"
                        f" s=z.y; t=z.u; v=[z.Ts r];")
                close(get(e).ravel(), yr[:nn].ravel(),
                      f"resamp{seed}-{trial}", tol=1e-9)
                close(get(e, "t").ravel(), ur[:nn].ravel(),
                      f"resampu{seed}-{trial}", tol=1e-9)
                close(get(e, "v").ravel(), [ts * Q / P, Q / P],
                      f"resampts{seed}-{trial}")

            # ---- findstates / data2state ----
            for trial in range(8):
                cases += 1
                M = rng.normal(size=(2, 2))
                A = M * (0.7 / max(abs(np.linalg.eigvals(M))))
                B = rng.normal(size=(2, 1))
                C = rng.normal(size=(1, 2))
                D = np.zeros((1, 1))
                x0 = rng.normal(size=2)
                n = 40
                u = rng.normal(size=(n, 1))
                y, x_end = sim_ss(A, B, C, D, u, x0)
                base = (f"sys=idss({lit(A)},{lit(B)},{lit(C)},0);"
                        f" z=iddata({lit(y)},{lit(u)},1);")
                e = env(base + " s=findstates(sys,z,inf);"
                        " t=data2state(sys,z);")
                close(get(e).ravel(), x0,
                      f"findst{seed}-{trial}", tol=1e-8)
                close(get(e, "t").ravel(), x_end,
                      f"data2st{seed}-{trial}", tol=1e-8)

            # ---- options objects ----
            cases += 1
            e = env(
                "a=arxOptions('Regularization',"
                "struct('Lambda',0.25,'R',eye(2)));"
                " b=n4sidOptions('Focus','simulation');"
                " c=ssestOptions; d=tfestOptions;"
                " f=greyestOptions('Display','on');"
                " g=nlgreyestOptions; h=nlhwOptions;"
                " i=idresampOptions;"
                " s=[a.Regularization.Lambda "
                "strcmp(b.Focus,'simulation') "
                "strcmp(c.Focus,'prediction') "
                "strcmp(d.InitializeMethod,'all') "
                "strcmp(f.Display,'on') "
                "strcmp(g.SearchMethod,'auto') "
                "c.SearchOptions.MaxIterations "
                "strcmp(i.InputInterSample,'zoh')];")
            close(get(e).ravel(),
                  [0.25, 1, 1, 1, 1, 1, 20, 1],
                  f"options{seed}")

            # ---- init randomization shape (R>0) ----
            cases += 1
            e = env("m=init(idproc('P1','Kp',2,'Tp1',3),"
                    "[0.01 0.01],[2 3]); s=getpar(m,'Value');")
            elements += 2
            check(np.all(np.isfinite(get(e)))
                  and not np.allclose(get(e).ravel(), [2, 3]),
                  f"initrand{seed}: {get(e).ravel()}")

        # invalid inputs: explicit errors only
        invalid = [
            "m=idproc('P9');",
            "m=idproc('P1U');",
            "m=idproc('P0Z');",
            "m=idproc('P1','Foo',1);",
            "m=idgrey(@(a) deal(a,1,1,0),[1;2],'x');",
            "m=idnlgrey(@(t,x,u,p) deal(x,x),[1 1],[1],[0],0);",
            "m=idnlgrey(@(t,x,u,p) deal(x,x),[1 1 1],[1],[0;0],0);",
            "m=idnlhw([0 1 1],[],[]);",
            "m=idnlhw([1 1 1],'idFooNetwork',[]);",
            "z=iddata([1;2],[1;1],0.1); m=greyest(z,3);",
            "z=iddata([1;2],[1;1],0.1);"
            " m=nlgreyest(z,idnlgrey('dcmotor_m',[1 1 1],[1],[0],0));",
            "z=merge(iddata([1;2],[1;1],0.1),"
            "iddata([1;2],[1;1],0.2));",
            "z=merge(iddata([1;2],[1;1],0.1),"
            "iddata([1;2],[1;1],0.1)); s=getexp(z,3);",
            "[z,r]=idresamp(iddata([1;2;3],[1;1;1],0.1),[0 2]);",
            "o=ssestOptions('Focus','banana');",
            "o=arxOptions('Foo',1);",
            "x0=findstates(3,iddata([1;2],[1;1],1));",
            "m=setpar(idproc('P1'),[1 2 3]);",
        ]
        for src in invalid:
            cases += 1
            elements += 1
            try:
                env(src)
                mismatches.append(f"invalid accepted: {src}")
            except mr.EvalError:
                pass

        print(f"fuzz610: cases={cases} elements={elements} "
              f"mismatches={len(mismatches)}")
        self.assertEqual(mismatches, [])

    # D1: class() names the documented SysID class and
    # Parameters(1).Value reads the parameter (step 613)
    def test_d1_object_class(self):
        e = env("m=idnlgrey(@(t,x,u,p) deal(-p*x+u,x),"
                "[1 1 1],[0.5],[0],0);"
                " s=[strcmp(class(m),'idnlgrey') "
                "m.Parameters(1).Value];")
        np.testing.assert_allclose(get(e).ravel(), [1, 0.5])

    # D2: idnlgrey model files by name execute (step 613
    # resolves FileName on the search path; the pin as
    # written named a file that does not exist, which still
    # errors explicitly -- see the invalid list)
    def test_d2_nlgrey_file(self):
        import os
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            with open(os.path.join(td, "dcmotor_m.m"),
                      "w") as fh:
                fh.write("function [dx,y] = "
                         "dcmotor_m(t,x,u,p)\n"
                         "dx = p*x + (1-p)*u;\ny = x;\nend\n")
            cwd = os.getcwd()
            os.chdir(td)
            try:
                e = env("z=iddata([0;0.5;0.75],ones(3,1),1);"
                        " m=nlgreyest(z,idnlgrey('dcmotor_m',"
                        "[1 1 1],[1],[0],1));"
                        " s=m.Parameters.Value;")
            finally:
                os.chdir(cwd)
        self.assertAlmostEqual(get(e).ravel()[0], 0.5,
                               places=6)

    # D3: wavelet network nonlinearity constructs (613)
    def test_d3_nlhw_wavelet(self):
        e = env("m=idnlhw([2 2 0],[],'idWaveletNetwork');"
                " s=m.Orders(1);")
        self.assertEqual(get(e).ravel()[0], 2.0)

    # D4: merge of estimated models is the weighted
    # parameter mean (step 613)
    def test_d4_merge_models(self):
        e = env("m=merge(idtf([1],[1 -0.5],1),"
                "idtf([1],[1 -0.7],1)); s=m.Denominator(2);")
        self.assertAlmostEqual(get(e).ravel()[0], -0.6, places=6)

    # D5: findstatesOptions / idpar / setinit exist (613)
    def test_d5_remainder_names(self):
        e = env("s=[exist('findstatesOptions') "
                "exist('idpar') exist('setinit')];")
        np.testing.assert_allclose(get(e).ravel(), [5, 5, 5])

    # D6: procest takes an idproc initial parameterization
    # (step 613)
    def test_d6_procest_init(self):
        e = env("z=iddata([0;0.4;0.64;0.784],ones(4,1),0.1);"
                " m=procest(z,idproc('P1','Kp',1,'Tp1',1));"
                " s=m.Kp;")
        self.assertTrue(np.isfinite(get(e).ravel()[0]))

    # D7: init randomization draws fresh values from the
    # interpreter rng stream (step 613)
    def test_d7_init_fresh_random(self):
        e = env("a=init(idproc('P1','Kp',2,'Tp1',3));"
                " b=init(idproc('P1','Kp',2,'Tp1',3));"
                " s=[a.Kp b.Kp];")
        self.assertNotAlmostEqual(get(e).ravel()[0],
                                  get(e).ravel()[1], places=9)


if __name__ == "__main__":
    unittest.main()
