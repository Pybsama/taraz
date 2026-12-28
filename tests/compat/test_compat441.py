import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 441 (Lane 1): closing System Identification
defects D1-D4 catalogued in fuzz438-fa.md.

Witnesses are independent of the implementation: documented
MathWorks contracts (idinput types/band/levels, ivx/ivar,
polyest/pem orders [na nb nc nd nf nk], impulseest FIR idtf,
spafdr, n4sid/ssest/tfest/procest forms, idss/idtf/idfrd
constructors, getpvec/setpvec, detrend(iddata),
predict(sys,data,k)), closed-form numpy references computed
here (IV solve, MIMO arx lstsq, detrend least squares,
k-step predictor recursion), and noise-free true-parameter
recovery on independently generated data (polyest/pem, ivar,
impulseest, n4sid/ssest poles, tfest, procest).
"""
import unittest

import numpy as np
from scipy import signal

import mr


def env(src):
    return mr.run_source(src).env


def lit(a):
    a = np.asarray(a, dtype=float)
    if a.ndim == 1:
        a = a.reshape(-1, 1)
    return "[" + ";".join(
        " ".join(repr(float(v)) for v in row) for row in a) + "]"


NAMES = ("n4sid ssest tfest procest pem polyest idinput "
         "impulseest spafdr ivx ivar getpvec setpvec idss "
         "idtf idfrd").split()

# deterministic excitation + noise-free ARX plant (fuzz438)
DATA = ("u=sign(sin(0.7*(1:300)')+0.3*sin(2.3*(1:300)'));"
        "y=filter([0 1 0.5],[1 -1.5 0.7],u);"
        "z=iddata(y,u,0.25);")
U = np.sign(np.sin(0.7 * np.arange(1, 301))
            + 0.3 * np.sin(2.3 * np.arange(1, 301)))
Y = signal.lfilter([0, 1, 0.5], [1, -1.5, 0.7], U)


class TestExist441(unittest.TestCase):
    def test_exist_all_d1(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NAMES))
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(NAMES))],
            [5] * len(NAMES))


class TestConstructors441(unittest.TestCase):
    def test_idss_idtf_idfrd_and_conversions(self):
        e = env(
            "s=idss([0.5 0.1;0 0.2],[1;0.5],[1 2],0.3);"
            "t=idtf([0 1 0.5],[1 -1.5 0.7],0.25);"
            "f=idfrd([1+1i;2-1i],[0.1;0.2],0.25);"
            "p=idpoly([1 -1.5 0.7],[0 1 0.5]);"
            "sp=idss(p);tp=idtf(p);ts=idtf(s);"
            "fm=idfrd(t,[0;pi]);x=1;")
        s = e["s"].data[0][0]
        np.testing.assert_allclose(s["A"], [[0.5, 0.1],
                                            [0, 0.2]])
        np.testing.assert_allclose(s["K"], [[0.0], [0.0]])
        t = e["t"].data[0][0]
        np.testing.assert_allclose(t["Numerator"],
                                   [[0, 1, 0.5]])
        np.testing.assert_allclose(t["Ts"], [[0.25]])
        f = e["f"].data[0][0]
        np.testing.assert_allclose(f["ResponseData"].ravel(),
                                   [1 + 1j, 2 - 1j])
        # idpoly -> idss: poles are roots of A
        sp = e["sp"].data[0][0]
        np.testing.assert_allclose(
            sorted(np.linalg.eigvals(sp["A"]).real),
            sorted(np.roots([1, -1.5, 0.7]).real), atol=1e-9)
        tp = e["tp"].data[0][0]
        np.testing.assert_allclose(tp["Denominator"],
                                   [[1, -1.5, 0.7]], atol=1e-12)
        # idss -> idtf denominator = char poly of A
        ts = e["ts"].data[0][0]
        np.testing.assert_allclose(
            ts["Denominator"].ravel(),
            np.poly([[0.5, 0.1], [0, 0.2]]), atol=1e-9)
        # idfrd(model): DC gain of t is 1.5/0.2 = 7.5
        fm = e["fm"].data[0][0]
        self.assertAlmostEqual(fm["ResponseData"].ravel()[0].real,
                               7.5, places=9)

    def test_class_isa_isobject_d4(self):
        e = env("a=class(iddata([1;2],[1;1]));"
                "b=class(idpoly([1 -0.5],[0 1]));"
                "c=class(idss(0.5,1,1,0));"
                "d=class(1);f=class(struct('q',1));"
                "g=isa(iddata([1;2],[1;1]),'iddata');"
                "h=isa(idpoly([1 -0.5],[0 1]),'idmodel');"
                "i=isobject(idtf([1],[1 1]));"
                "j=isobject(3);")
        self.assertEqual([e[k] for k in "abcdf"],
                         ["iddata", "idpoly", "idss",
                          "double", "struct"])
        self.assertEqual([bool(e[k][0, 0]) for k in "ghi"],
                         [True, True, True])
        self.assertFalse(bool(e["j"][0, 0]))

    def test_getpvec_setpvec_roundtrip(self):
        e = env("p=idpoly([1 -1.5 0.7],[0 1 0.5],[1 -1 0.2]);"
                "v=getpvec(p);p2=setpvec(p,v+[0;0;0;0;1;0]);"
                "s=idss([0.5 0.1;0 0.2],[1;0.5],[1 2],0.3);"
                "w=getpvec(s);s2=setpvec(s,w);"
                "t=idtf([0 1 0.5],[1 -1.5 0.7],0.25);"
                "q=getpvec(t);t2=setpvec(t,q);")
        # idpoly free params: a1 a2 b1 b2 c1 c2 (delay zero
        # of B is not free)
        np.testing.assert_allclose(
            e["v"].ravel(), [-1.5, 0.7, 1, 0.5, -1, 0.2],
            atol=1e-12)
        np.testing.assert_allclose(
            e["p2"].data[0][0]["C"], [[1, 0, 0.2]], atol=1e-12)
        np.testing.assert_allclose(
            e["s2"].data[0][0]["A"], [[0.5, 0.1], [0, 0.2]],
            atol=1e-12)
        np.testing.assert_allclose(
            e["t2"].data[0][0]["Denominator"],
            [[1, -1.5, 0.7]], atol=1e-12)
        with self.assertRaises(mr.EvalError):
            env("p=idpoly([1 -0.5],[0 1]);"
                "x=setpvec(p,[1;2;3;4]);")


class TestIdinput441(unittest.TestCase):
    def test_types_levels_band_sine_prbs(self):
        e = env("rng(42);a=idinput(200,'rbs',[0 1],[-2 3]);"
                "rng(42);b=idinput(200,'rbs',[0 1],[-2 3]);"
                "rng(7);g=idinput(4000,'rgs',[0 1],[0 2]);"
                "rng(3);p=idinput(100,'prbs',[0 1],[1 3]);"
                "rng(5);[s,fr]=idinput(256,'sine',[0 0.5],"
                "[-1 1],[6 5 1]);"
                "rng(9);d=idinput(100);")
        a, b = e["a"].ravel(), e["b"].ravel()
        self.assertEqual(a.shape, (200,))
        np.testing.assert_array_equal(a, b)  # rng reproducible
        self.assertEqual(set(np.unique(a)), {-2.0, 3.0})
        g = e["g"].ravel()  # levels = mean -/+ 1 std
        self.assertAlmostEqual(g.mean(), 1.0, delta=0.1)
        self.assertAlmostEqual(g.std(), 1.0, delta=0.1)
        p = e["p"].ravel()
        self.assertEqual(set(np.unique(p)), {1.0, 3.0})
        s, fr = e["s"].ravel(), e["fr"].ravel()
        self.assertLessEqual(np.max(np.abs(s)), 1.0 + 1e-9)
        self.assertEqual(len(fr), 6)
        # FFT energy concentrated at the returned frequencies
        spec = np.abs(np.fft.rfft(s)) ** 2
        bins = np.round(fr * 256 / (2 * np.pi)).astype(int)
        self.assertGreater(spec[bins].sum() / spec.sum(), 0.99)
        self.assertEqual(set(np.unique(e["d"].ravel())),
                         {-1.0, 1.0})  # default rbs [-1 1]
        with self.assertRaises(mr.EvalError):
            env("x=idinput(10,'chirp');")
        with self.assertRaises(mr.EvalError):
            env("x=idinput(10,'rbs',[0 2]);")


class TestIV441(unittest.TestCase):
    def test_ivx_closed_form(self):
        # instruments: x delayed na=2, plus u delays (documented)
        x = np.roll(Y, 3)
        e = env(DATA + f"x={lit(x)};m=ivx(z,[2 2 1],x);")
        na, nb, nk = 2, 2, 1
        start = max(na, nk + nb - 1)
        phi, zz, rhs = [], [], []
        for t in range(start, len(Y)):
            phi.append([-Y[t - 1], -Y[t - 2], U[t - 1], U[t - 2]])
            zz.append([x[t - 1], x[t - 2], U[t - 1], U[t - 2]])
            rhs.append(Y[t])
        phi, zz, rhs = map(np.array, (phi, zz, rhs))
        theta = np.linalg.solve(zz.T @ phi, zz.T @ rhs)
        m = e["m"].data[0][0]
        np.testing.assert_allclose(m["A"].ravel(),
                                   [1, theta[0], theta[1]],
                                   atol=1e-9)
        np.testing.assert_allclose(m["B"].ravel(),
                                   [0, theta[2], theta[3]],
                                   atol=1e-9)

    def test_ivar_noise_free_ar_recovery(self):
        # deterministic AR recursion: equations hold exactly,
        # so any valid instrument set recovers A exactly
        y = np.zeros(80)
        y[0], y[1] = 1.0, 0.9
        for t in range(2, 80):
            y[t] = 1.2 * y[t - 1] - 0.35 * y[t - 2]
        e = env(f"z=iddata({lit(y)},[]);m=ivar(z,2);")
        np.testing.assert_allclose(e["m"].data[0][0]["A"],
                                   [[1, -1.2, 0.35]], atol=1e-8)


class TestPolyestPem441(unittest.TestCase):
    def test_polyest_pem_recovery(self):
        e = env(DATA + "a=polyest(z,[2 2 0 0 0 1]);"
                "b=pem(z,[0 2 0 0 2 1]);"
                "c=pem(z,idpoly([1 -1 0.3],[0 0.5 0.2]));"
                "d=polyest(z,[2 2 2 0 0 1]);")
        ma = e["a"].data[0][0]
        np.testing.assert_allclose(ma["A"], [[1, -1.5, 0.7]],
                                   atol=1e-6)
        mb = e["b"].data[0][0]  # OE form: F carries dynamics
        np.testing.assert_allclose(mb["F"], [[1, -1.5, 0.7]],
                                   atol=1e-5)
        np.testing.assert_allclose(mb["B"], [[0, 1, 0.5]],
                                   atol=1e-5)
        mc = e["c"].data[0][0]  # refine from initial model
        np.testing.assert_allclose(mc["A"], [[1, -1.5, 0.7]],
                                   atol=1e-5)
        md = e["d"].data[0][0]  # ARMAX form, noise-free
        np.testing.assert_allclose(md["A"], [[1, -1.5, 0.7]],
                                   atol=1e-5)


class TestNonparametric441(unittest.TestCase):
    def test_impulseest_fir_exact(self):
        rng = np.random.default_rng(4)
        u = rng.standard_normal(500)
        h = np.array([0.0, 0.8, -0.4, 0.2, 0.1])
        y = np.convolve(u, h)[:500]
        e = env(f"z=iddata({lit(y)},{lit(u)});"
                "m=impulseest(z,5,0);")
        m = e["m"].data[0][0]
        self.assertEqual(m["Type"], "idtf")
        np.testing.assert_allclose(m["Numerator"].ravel(), h,
                                   atol=1e-8)
        np.testing.assert_allclose(m["Denominator"], [[1.0]])

    def test_spafdr_approx_true_response(self):
        rng = np.random.default_rng(6)
        u = rng.standard_normal(8000)
        y = signal.lfilter([0, 1, 0.5], [1, -1.5, 0.7], u)
        e = env(f"z=iddata({lit(y)},{lit(u)},0.25);"
                "g=spafdr(z,20);")
        g = e["g"].data[0][0]
        w = g["Frequency"].ravel()
        resp = g["ResponseData"].ravel()
        self.assertGreater(len(w), 10)
        z = np.exp(1j * w * 0.25)
        true = (z ** -1 + 0.5 * z ** -2) / \
            (1 - 1.5 * z ** -1 + 0.7 * z ** -2)
        mid = (w > 0.5) & (w < 8)
        rel = np.abs(resp[mid] - true[mid]) / np.abs(true[mid])
        self.assertLess(np.median(rel), 0.25)


class TestStateSpace441(unittest.TestCase):
    def _ss_data(self, n=400, ts=0.1):
        rng = np.random.default_rng(8)
        u = np.sign(rng.standard_normal(n))
        A = np.array([[0.8, 0.2], [0.0, 0.5]])
        B = np.array([[1.0], [0.5]])
        C = np.array([[1.0, 0.5]])
        x = np.zeros(2)
        y = np.zeros(n)
        for t in range(n):
            y[t] = (C @ x)[0]
            x = A @ x + B.ravel() * u[t]
        return u, y, A

    def test_n4sid_poles_and_simulation(self):
        u, y, A = self._ss_data()
        e = env(f"z=iddata({lit(y)},{lit(u)},0.1);"
                "m=n4sid(z,2);yp=predict(m,z,Inf);")
        m = e["m"].data[0][0]
        self.assertEqual(m["Type"], "idss")
        np.testing.assert_allclose(
            sorted(np.linalg.eigvals(m["A"]).real),
            sorted(np.linalg.eigvals(A).real), atol=1e-6)
        np.testing.assert_allclose(
            e["yp"].data[0][0]["y"].ravel(), y, atol=1e-5)

    def test_ssest_discrete_and_continuous(self):
        u, y, A = self._ss_data()
        e = env(f"z=iddata({lit(y)},{lit(u)},0.1);"
                "md=ssest(z,2,'Ts',0.1);mc=ssest(z,2);")
        md = e["md"].data[0][0]
        np.testing.assert_allclose(
            sorted(np.linalg.eigvals(md["A"]).real),
            [0.5, 0.8], atol=1e-4)
        mc = e["mc"].data[0][0]  # continuous-time default
        self.assertEqual(float(mc["Ts"][0, 0]), 0.0)
        np.testing.assert_allclose(
            sorted(np.linalg.eigvals(mc["A"]).real),
            sorted(np.log([0.5, 0.8]) / 0.1), atol=1e-3)


class TestTfProc441(unittest.TestCase):
    def test_tfest_continuous_and_discrete(self):
        # CT plant 2/(3s+1), ZOH sampled Ts=0.2
        ts, kp, tp = 0.2, 2.0, 3.0
        a = np.exp(-ts / tp)
        rng = np.random.default_rng(2)
        u = np.sign(rng.standard_normal(400))
        y = signal.lfilter([0, kp * (1 - a)], [1, -a], u)
        e = env(f"z=iddata({lit(y)},{lit(u)},{ts});"
                "mc=tfest(z,1,0);md=tfest(z,1,1,'Ts',0.2);")
        mc = e["mc"].data[0][0]
        self.assertEqual(float(mc["Ts"][0, 0]), 0.0)
        num, den = mc["Numerator"].ravel(), \
            mc["Denominator"].ravel()
        self.assertAlmostEqual(num[-1] / den[-1], kp, delta=0.05)
        self.assertAlmostEqual(den[0] / den[-1], tp, delta=0.1)
        md = e["md"].data[0][0]
        np.testing.assert_allclose(
            md["Denominator"].ravel(), [1, -a], atol=1e-4)
        np.testing.assert_allclose(
            md["Numerator"].ravel(), [0, kp * (1 - a)],
            atol=1e-4)

    def test_procest_p1d_recovery(self):
        ts, kp, tp, td = 0.5, 2.5, 4.0, 1.0
        a = np.exp(-ts / tp)
        rng = np.random.default_rng(3)
        u = np.sign(rng.standard_normal(600))
        y = signal.lfilter([0, 0, 0, kp * (1 - a)], [1, -a], u)
        e = env(f"z=iddata({lit(y)},{lit(u)},{ts});"
                "m=procest(z,'P1D');")
        m = e["m"].data[0][0]
        self.assertEqual(m["Type"], "idproc")
        self.assertAlmostEqual(float(m["Kp"][0, 0]), kp,
                               delta=0.05)
        self.assertAlmostEqual(float(m["Tp1"][0, 0]), tp,
                               delta=0.15)
        self.assertAlmostEqual(float(m["Td"][0, 0]), td,
                               delta=0.15)


class TestDetrendPredict441(unittest.TestCase):
    def test_detrend_iddata(self):
        t = np.arange(50.0)
        y = 3 + 0.2 * t + np.sin(t)
        u = -1 + 0.05 * t + np.cos(t)
        e = env(f"z=iddata({lit(y)},{lit(u)});"
                "a=detrend(z);b=detrend(z,1);"
                "c=detrend([1;3;5;7]);")
        za = e["a"].data[0][0]
        np.testing.assert_allclose(za["y"].ravel(),
                                   y - y.mean(), atol=1e-12)
        np.testing.assert_allclose(za["u"].ravel(),
                                   u - u.mean(), atol=1e-12)
        # linear trend removal vs independent lstsq
        design = np.column_stack([np.ones(50), t])
        ref = y - design @ np.linalg.lstsq(design, y,
                                           rcond=None)[0]
        np.testing.assert_allclose(
            e["b"].data[0][0]["y"].ravel(), ref, atol=1e-9)
        np.testing.assert_allclose(e["c"].ravel(), np.zeros(4),
                                   atol=1e-12)  # numeric form

    def test_predict_sysid_and_fitlm_regression(self):
        e = env(DATA + "m=idpoly([1 -1.5 0.7],[0 1 0.5],"
                "[1 -1 0.2]);yp=predict(m,z,1);"
                "ys=predict(m,z,Inf);"
                "mdl=fitlm([1;2;3;4],[2;4;6;8]);"
                "yf=predict(mdl,5);")
        # noise-free data: 1-step and simulation both exact
        np.testing.assert_allclose(
            e["yp"].data[0][0]["y"].ravel(), Y, atol=1e-8)
        np.testing.assert_allclose(
            e["ys"].data[0][0]["y"].ravel(), Y, atol=1e-8)
        self.assertAlmostEqual(float(e["yf"][0, 0]), 10.0,
                               places=9)
        with self.assertRaises(mr.EvalError):
            env(DATA + "m=idpoly([1 -0.5],[0 1]);"
                "x=predict(m,z,0);")


class TestMimoArx441(unittest.TestCase):
    def test_mimo_arx_vs_lstsq(self):
        rng = np.random.default_rng(12)
        n = 300
        u = rng.standard_normal((n, 1))
        y = np.zeros((n, 2))
        A1 = np.array([[0.6, 0.1], [-0.2, 0.4]])
        B0 = np.array([[1.0], [0.5]])
        for t in range(1, n):
            y[t] = A1 @ y[t - 1] + B0.ravel() * u[t - 1]
        e = env(f"z=iddata({lit(y)},{lit(u)});"
                "m=arx(z,[1 1 1]);")
        m = e["m"].data[0][0]
        # independent multi-output lstsq reference
        phi = np.column_stack([-y[:-1], u[:-1]])
        theta = np.linalg.lstsq(phi, y[1:], rcond=None)[0]
        A = np.asarray(m["A"], dtype=float)   # ny x ny x (na+1)
        B = np.asarray(m["B"], dtype=float)   # ny x nu x (nk+nb)
        np.testing.assert_allclose(A[:, :, 0], np.eye(2),
                                   atol=1e-12)
        np.testing.assert_allclose(A[:, :, 1], theta[:2].T,
                                   atol=1e-9)
        np.testing.assert_allclose(B[:, :, 1], theta[2:].T,
                                   atol=1e-9)
        np.testing.assert_allclose(-A[:, :, 1], A1, atol=1e-8)

    def test_arx_integrate_noise_and_siso_regression(self):
        # A*diff(Y) = B*diff(U) holds exactly for the
        # noise-free ARX plant, so differenced estimation
        # recovers A
        e = env(f"z=iddata({lit(Y)},{lit(U)});"
                "m=arx(z,[2 2 1],'IntegrateNoise',true);"
                + DATA + "s=arx(z,[2 2 1]);")
        m = e["m"].data[0][0]
        np.testing.assert_allclose(m["A"], [[1, -1.5, 0.7]],
                                   atol=1e-6)
        np.testing.assert_allclose(
            e["s"].data[0][0]["A"], [[1, -1.5, 0.7]],
            atol=1e-9)

    def test_invalid_inputs(self):
        for src in ("x=idss([1 2],[1;1],[1 1],0);",
                    "x=idtf([1],[0 1]);",
                    "x=idfrd([1;2],[0.1]);",
                    "x=n4sid(iddata([1;2;3],[1;1;1]),5);",
                    "x=procest(iddata([1;2;3],[1;1;1]),'Q9');",
                    "x=impulseest(iddata([1;2],[1;1]),50);"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


if __name__ == "__main__":
    unittest.main()
