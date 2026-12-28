#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 613: System Identification D1-D7 of step 610.

Overrides delegate the step-610 domain unchanged (its fuzz
stays 195 cases / 3,375 elements / 0 mismatches); new names
are the D5 remainder plus D3 network constructors (23
names added by this lane).  Witnesses are independent:
analytic step responses, exact parameter recovery, similarity
relations for compreal, and one-step fit against a known
nonlinear ARX.  Honest remainders are pinned expectedFailure.
"""
import os
import tempfile
import unittest

import numpy as np

import mr

NEW = ("idWaveletNetwork idSigmoidNetwork idGaussianProcess "
       "idTreePartition idCustomNetwork findstatesOptions "
       "compareOptions predictOptions residOptions simOptions "
       "armaxOptions ssregestOptions nlarxOptions idpar "
       "getinit setinit idnlarx nlarx ssregest absorbDelay "
       "compreal idplot identpref").split()


def env(src):
    return mr.run_source(src).env


def lit(x):
    x = np.asarray(x, dtype=float).ravel()
    return "[" + ";".join(repr(float(v)) for v in x) + "]"


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


class TestCompat613(unittest.TestCase):
    def test_new_names(self):
        self.assertEqual(len(NEW), 23)
        for n in NEW:
            self.assertIn(n, mr.BUILTINS, n)

    # D1: documented class names
    def test_d1_class_names(self):
        e = env(
            "a=idgrey(@(p) deal(p,1,1,0),0.5,'c');"
            " b=idnlgrey(@(t,x,u,p) deal(-p*x+u,x),[1 1 1],"
            "[0.5],[0],0);"
            " c=idnlhw([1 1 1],[],[]); d=ssestOptions;"
            " f=idnlarx([1 1 1]); g=idpar(1);"
            " s=[strcmp(class(a),'idgrey') "
            "strcmp(class(b),'idnlgrey') "
            "strcmp(class(c),'idnlhw') "
            "strcmp(class(d),'ssestOptions') "
            "strcmp(class(f),'idnlarx') "
            "strcmp(class(g),'idpar') "
            "strcmp(class(3),'double') "
            "strcmp(class(struct('a',1)),'struct')];")
        np.testing.assert_allclose(get(e).ravel(),
                                   np.ones(8), atol=0)

    # D1 remainder: Parameters is a scalar struct with a Value
    # vector, not a struct array of idpar objects
    @unittest.expectedFailure
    def test_d1_parameters_struct_array(self):
        e = env("m=idnlgrey(@(t,x,u,p,q) deal(-p*x+q*u,x),"
                "[1 1 1],[0.5;0.25],[0],0);"
                " s=[m.Parameters(1).Value "
                "m.Parameters(2).Value];")
        np.testing.assert_allclose(get(e).ravel(), [0.5, 0.25])

    # D2: model file by name, exact recovery; absent errors
    def test_d2_model_file(self):
        with tempfile.TemporaryDirectory() as td:
            with open(os.path.join(td, "grey_m.m"), "w") as fh:
                fh.write("function [A,B,C,D] = grey_m(p)\n"
                         "A = p; B = 1-p; C = 1; D = 0;\nend\n")
            cwd = os.getcwd()
            os.chdir(td)
            try:
                e = env("z=iddata([0;0.5;0.75;0.875],"
                        "ones(4,1),1);"
                        " m=greyest(z,idgrey('grey_m',0.4,"
                        "'d',{},1)); s=m.Parameters.Value;")
                with self.assertRaises(mr.EvalError):
                    env("m=nlgreyest(iddata([0;1],ones(2,1),1),"
                        "idnlgrey('no_such_model_m',[1 1 1],"
                        "[1],[0],1));")
            finally:
                os.chdir(cwd)
        self.assertAlmostEqual(get(e).ravel()[0], 0.5, places=6)

    # D2 remainder: FileName with a folder path is not resolved
    @unittest.expectedFailure
    def test_d2_model_path(self):
        with tempfile.TemporaryDirectory() as td:
            os.mkdir(os.path.join(td, "sub"))
            with open(os.path.join(td, "sub", "m_m.m"),
                      "w") as fh:
                fh.write("function [dx,y] = m_m(t,x,u,p)\n"
                         "dx = p*x+(1-p)*u; y = x;\nend\n")
            cwd = os.getcwd()
            os.chdir(td)
            try:
                e = env("z=iddata([0;0.5;0.75],ones(3,1),1);"
                        " m=nlgreyest(z,idnlgrey('sub/m_m',"
                        "[1 1 1],[0.4],[0],1));"
                        " s=m.Parameters.Value;")
            finally:
                os.chdir(cwd)
        self.assertAlmostEqual(get(e).ravel()[0], 0.5, places=6)

    # D3: sigmoid-network Hammerstein-Wiener estimation
    def test_d3_nlhw_sigmoid(self):
        rng = np.random.default_rng(0)
        u = rng.normal(scale=1.5, size=200)
        w = np.tanh(u)
        x = np.zeros(200)
        for k in range(1, 200):
            x[k] = 0.6 * x[k - 1] + 0.8 * w[k - 1]
        e = env(f"z=iddata({lit(x)},{lit(u)},1);"
                " m=nlhw(z,[1 1 1],'idSigmoidNetwork',[]);"
                " s=[m.F{1} m.NoiseVariance "
                "numel(m.InputNonlinearity.Weights)];")
        s = get(e).ravel()
        self.assertAlmostEqual(s[1], -0.6, places=3)
        self.assertLess(s[2], 1e-6)
        self.assertEqual(s[3], 10)

    def test_d3_network_constructors(self):
        e = env(
            "a=idWaveletNetwork('NumberOfUnits',7);"
            " b=idGaussianProcess; c=idTreePartition;"
            " d=idCustomNetwork(@(x) tanh(x));"
            " m=idnlhw([1 1 1],a,c);"
            " s=[a.NumberOfUnits strcmp(class(b),"
            "'idGaussianProcess') "
            "strcmp(m.InputNonlinearity.Type,"
            "'idWaveletNetwork') "
            "strcmp(m.OutputNonlinearity.Type,"
            "'idTreePartition')];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [7, 1, 1, 1], atol=0)
        with self.assertRaises(mr.EvalError):
            env("m=idnlhw([1 1 1],'idFooNetwork',[]);")

    # D3 remainder: MATLAB NonLinearParameters layout and
    # estimated dilations/translations are not reproduced
    @unittest.expectedFailure
    def test_d3_nonlinear_parameters(self):
        e = env("m=idnlhw([1 1 1],'idWaveletNetwork',[]);"
                " s=m.InputNonlinearity.NonLinearParameters;")
        self.assertTrue(np.all(np.isfinite(get(e))))

    # D4: merge weighting by inverse NoiseVariance
    def test_d4_merge_weighted(self):
        e = env("a=idtf([1],[1 -0.5],1);"
                " b=idtf([1],[1 -0.7],1); b.NoiseVariance=4;"
                " m=merge(a,b); s=m.Denominator(2);"
                " p=merge(idproc('P1','Kp',2,'Tp1',1),"
                "idproc('P1','Kp',4,'Tp1',3));"
                " t=[p.Kp p.Tp1];")
        self.assertAlmostEqual(get(e).ravel()[0], -0.54,
                               places=12)
        np.testing.assert_allclose(get(e, "t").ravel(), [3, 2])
        with self.assertRaises(mr.EvalError):
            env("m=merge(idtf([1],[1 -0.5],1),"
                "idproc('P1'));")

    # D4 remainder: parameter-covariance weighting (MATLAB
    # merge uses each model's parameter covariance)
    @unittest.expectedFailure
    def test_d4_merge_covariance(self):
        e = env("a=idtf([1],[1 -0.5],1);"
                " a.ParameterCovariance=0.01;"
                " b=idtf([1],[1 -0.7],1);"
                " b.ParameterCovariance=1;"
                " m=merge(a,b); s=m.Denominator(2);")
        self.assertAlmostEqual(get(e).ravel()[0],
                               -(0.5 / 0.01 + 0.7) / (100 + 1),
                               places=6)

    # D5: options, idpar, getinit/setinit
    def test_d5_options_idpar_init(self):
        e = env(
            "o=findstatesOptions('Display','on');"
            " c=compareOptions; p=predictOptions;"
            " r=residOptions('MaxLag',10);"
            " s1=simOptions('AddNoise',1);"
            " a=armaxOptions('Focus','simulation');"
            " p1=idpar([0.5;1],'Fixed',[1;0],"
            "'Minimum',[0;0]);"
            " m=idnlgrey(@(t,x,u,q) deal(-q*x+u,x),[1 1 1],"
            "[0.5],[0],0); m=setinit(m,[2]);"
            " s=[strcmp(o.Display,'on') r.MaxLag s1.AddNoise "
            "strcmp(a.Focus,'simulation') "
            "a.Regularization.Lambda p1.Value(2) p1.Fixed(1) "
            "getinit(m).Value];")
        np.testing.assert_allclose(
            get(e).ravel(), [1, 10, 1, 1, 0, 1, 1, 2], atol=0)
        with self.assertRaises(mr.EvalError):
            env("o=compareOptions('Foo',1);")
        with self.assertRaises(mr.EvalError):
            env("o=residOptions('Display','on');")

    # D5: nonlinear ARX one-step fit vs known system
    def test_d5_nlarx(self):
        rng = np.random.default_rng(3)
        u = rng.normal(size=300)
        y = np.zeros(300)
        for k in range(1, 300):
            y[k] = 0.5 * y[k - 1] + 0.8 * u[k - 1] \
                + 0.3 * np.tanh(2 * y[k - 1])
        e = env(f"z=iddata({lit(y)},{lit(u)},1);"
                " m=nlarx(z,[1 1 1]);"
                " s=[m.NoiseVariance m.Orders];")
        s = get(e).ravel()
        fit = 100 * (1 - np.sqrt(s[0] / np.var(y)))
        self.assertGreater(fit, 95.0)
        np.testing.assert_allclose(s[1:], [1, 1, 1], atol=0)

    # D5: ssregest recovers a known discrete system (fit)
    def test_d5_ssregest(self):
        rng = np.random.default_rng(5)
        u = rng.normal(size=400)
        A = np.array([[0.8, 0.3], [0.0, 0.5]])
        B = np.array([[1.0], [0.5]])
        C = np.array([[1.0, 0.5]])
        x = np.zeros(2)
        y = np.zeros(400)
        for k in range(400):
            y[k] = C @ x
            x = A @ x + B.ravel() * u[k]
        e = env(f"z=iddata({lit(y)},{lit(u)},1);"
                " m=ssregest(z,2); s=m.NoiseVariance;"
                " t=size(m.A);")
        fit = 100 * (1 - np.sqrt(get(e).ravel()[0]
                                 / np.var(y)))
        self.assertGreater(fit, 90.0)
        np.testing.assert_allclose(get(e, "t").ravel(), [2, 2])

    # D5: absorbDelay and compreal exact relations
    def test_d5_absorb_compreal(self):
        e = env(
            "m=idss(0.5,1,1,0); m.InputDelay=2;"
            " a=absorbDelay(m); s=[size(a.A,1) a.InputDelay];"
            "[c,T]=compreal(idss([0 1;-2 -3],[0;1],[1 0],0));"
            " t=c.A; u=[c.B' c.C];"
            "[o,To]=compreal(idss([0 1;-2 -3],[0;1],[1 0],0),"
            "'o'); v=o.A;")
        np.testing.assert_allclose(get(e).ravel(), [3, 0])
        np.testing.assert_allclose(get(e, "t"),
                                   [[0, -2], [1, -3]], atol=1e-12)
        np.testing.assert_allclose(get(e, "v"),
                                   [[0, 1], [-2, -3]], atol=1e-12)
        # similarity relations, checked independently
        A = np.array([[0.0, 1.0], [-2.0, -3.0]])
        B = np.array([[0.0], [1.0]])
        C = np.array([[1.0, 0.0]])
        e2 = env("[c,T]=compreal(idss([0 1;-2 -3],[0;1],"
                 "[1 0],0)); s=T; t=c.A; u=c.B; v=c.C;")
        T = get(e2)
        np.testing.assert_allclose(
            np.linalg.inv(T) @ A @ T, get(e2, "t"), atol=1e-10)
        np.testing.assert_allclose(
            np.linalg.inv(T) @ B, get(e2, "u"), atol=1e-10)
        np.testing.assert_allclose(C @ T, get(e2, "v"),
                                   atol=1e-10)

    def test_d5_idplot_identpref(self):
        e = env("h=idplot(iddata([1;2;3],[1;1;1],0.1));"
                " p=identpref('Display','on');"
                " q=identpref;"
                " s=[h.Ts numel(h.Time) "
                "strcmp(q.Display,'on')];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [0.1, 3, 1], atol=1e-12)
        env("p=identpref('Display','off');")

    # D5 remainder: MIMO nlarx/ssregest are SISO here
    @unittest.expectedFailure
    def test_d5_nlarx_mimo(self):
        e = env("z=iddata([1 2;2 1;3 3;4 2;5 5;6 3],"
                "[1;0;1;0;1;0],1);"
                " m=nlarx(z,[1 1 1]); s=m.Orders(1);")
        self.assertEqual(get(e).ravel()[0], 1.0)

    # D6: procest from idproc, exact recovery, fixed/bounds
    def test_d6_procest_init(self):
        ts = 0.05
        t = np.arange(80) * ts
        # P1D step response: Kp=2, Tp1=0.8, Td=0.3
        y = np.where(t > 0.3,
                     2 * (1 - np.exp(-(t - 0.3) / 0.8)), 0.0)
        u = np.ones(80)
        e = env(f"z=iddata({lit(y)},{lit(u)},{ts});"
                " m=procest(z,idproc('P1D','Kp',1,'Tp1',1,"
                "'Td',0.1)); s=[m.Kp m.Tp1 m.Td];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [2, 0.8, 0.3], atol=1e-3)
        # fixed Tp1 honored exactly; Kp still estimated
        y1 = 3 * (1 - np.exp(-t / 0.5))
        e = env(f"z=iddata({lit(y1)},{lit(u)},{ts});"
                " m0=idproc('P1','Kp',1,'Tp1',0.5);"
                " m0.Tp1Free=0; m=procest(z,m0);"
                " s=[m.Kp m.Tp1];")
        np.testing.assert_allclose(get(e).ravel(), [3, 0.5],
                                   atol=1e-6)
        # upper bound on Kp honored
        e = env(f"z=iddata({lit(y1)},{lit(u)},{ts});"
                " m0=idproc('P1','Kp',1,'Tp1',0.5);"
                " m0.KpMaximum=2; m=procest(z,m0); s=m.Kp;")
        self.assertLessEqual(get(e).ravel()[0], 2.0 + 1e-9)

    # D6 remainder: Structure.Tp1.Free nested assignment
    @unittest.expectedFailure
    def test_d6_structure_free(self):
        e = env("m0=idproc('P1','Kp',1,'Tp1',0.5);"
                " m0.Structure.Tp1.Free=0; s=m0.Structure.Tp1.Free;")
        self.assertEqual(get(e).ravel()[0], 0.0)

    # D7: fresh draws, reproducible under rng(seed)
    def test_d7_init_fresh(self):
        e = env("rng(42); a=init(idproc('P1','Kp',2,'Tp1',3));"
                " b=init(idproc('P1','Kp',2,'Tp1',3));"
                " rng(42); c=init(idproc('P1','Kp',2,'Tp1',3));"
                " s=[a.Kp b.Kp c.Kp];"
                " d=init(idproc('P1','Kp',2,'Tp1',3),0,[2 3]);"
                " t=[d.Kp d.Tp1];")
        s = get(e).ravel()
        self.assertNotAlmostEqual(s[0], s[1], places=9)
        self.assertAlmostEqual(s[0], s[2], places=12)
        np.testing.assert_allclose(get(e, "t").ravel(), [2, 3],
                                   atol=0)


if __name__ == "__main__":
    unittest.main()
