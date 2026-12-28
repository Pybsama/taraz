import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 438 System Identification core fuzz
(first pass).

fuzz438_sysid.py: 231 cases, 17,313 elements, three seeds
(438438, 2718, 42) vs the documented MathWorks contract
(arx/armax/oe/bj orders, ar approaches, cra/spa/etfe,
compare fit, forecast, pe/resid, delayest, arxstruc/
selstruc/struc, idfilt, misdata, iddata/idpoly) and
independent references (numpy lstsq, scipy least_squares
PEM, true-parameter recovery, scipy lfilter/butter,
Toeplitz Yule-Walker, direct covariance/spectral sums);
17,295 mismatched before (every element of the 21 missing
names; the detrend numeric regression surface already
passed), 0 after adding the 21 names in ext_fuzz438.py.
Catalogue D1-D4 in fuzz438-fa.md was pinned here as
expectedFailure; step 441 (ext_compat441.py,
test_compat441.py) closed the pinned forms, so the four
tests below now run as plain regressions. Honest remainders
(options objects, parameter covariance, real classes with
methods/indexing, per-channel MIMO orders) are catalogued
in ext_compat441.py.
"""
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


NAMES = ("iddata idpoly arx armax oe bj iv4 ar cra spa "
         "etfe pe resid compare forecast delayest "
         "arxstruc selstruc struc idfilt misdata").split()

DATA = ("u=sign(sin(0.7*(1:200)')+0.3*sin(2.3*(1:200)'));"
        "y=filter([0 1 0.5],[1 -1.5 0.7],u);"
        "z=iddata(y,u,0.25);")


class TestNewNames438(unittest.TestCase):
    def test_exist_all(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NAMES))
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(NAMES))],
            [5] * len(NAMES))

    def test_constructors(self):
        e = env(DATA + "m=idpoly([1 -1.5 0.7],[0 1 0.5],"
                "[1 -1 0.2],'Ts',0.25);"
                "x=[z.Ts m.Ts m.C m.D m.F];")
        np.testing.assert_allclose(
            e["x"], [[0.25, 0.25, 1, -1, 0.2, 1, 1]],
            atol=1e-12)

    def test_arx_iv4_recovery_noiseless(self):
        e = env(DATA + "a=arx(z,[2 2 1]);b=iv4(z,[2 2 1]);"
                "c=arx(u,y,[2 2 1]);")
        for k in "abc":
            m = e[k].data[0][0]
            np.testing.assert_allclose(m["A"],
                                       [[1, -1.5, 0.7]],
                                       atol=1e-9)
            np.testing.assert_allclose(m["B"],
                                       [[0, 1, 0.5]],
                                       atol=1e-9)

    def test_pem_recovery_noiseless(self):
        e = env(DATA + "a=oe(z,[2 2 1]);"
                "b=armax(z,[2 2 2 1]);c=bj(z,[2 2 1 2 1]);")
        ma, mb, mc = (e[k].data[0][0] for k in "abc")
        np.testing.assert_allclose(ma["F"], [[1, -1.5, 0.7]],
                                   atol=1e-6)
        np.testing.assert_allclose(mb["A"], [[1, -1.5, 0.7]],
                                   atol=1e-5)
        np.testing.assert_allclose(mc["F"], [[1, -1.5, 0.7]],
                                   atol=1e-6)

    def test_ar_methods_and_refl(self):
        e = env("y=filter(1,[1 -1.5 0.7],"
                "sin(0.9*(1:200)'));"
                "a=ar(y,2,'ls');[b,r]=ar(y,2,'burg');"
                "c=ar(y,2,'yw');d=ar(y,2);")
        for k in "abcd":
            self.assertEqual(e[k].data[0][0]["A"].shape,
                             (1, 3))
        self.assertEqual(e["r"].shape, (2, 2))
        with self.assertRaises(mr.EvalError):
            env("x=ar([1;2;3],2,'nope');")

    def test_nonparametric(self):
        e = env(DATA + "[ir,R,cl]=cra(z,10,0,0);"
                "g=etfe(z);s=spa(z,20);")
        self.assertEqual(e["ir"].shape, (11, 1))
        self.assertEqual(e["R"].shape, (21, 4))
        self.assertEqual(e["g"].data[0][0]["Frequency"].shape,
                         (101, 1))
        self.assertEqual(e["s"].data[0][0]["Frequency"].shape,
                         (128, 1))

    def test_pe_compare_forecast(self):
        e = env(DATA + "m=idpoly([1 -1.5 0.7],[0 1 0.5]);"
                "ee=pe(m,z);[yh,f]=compare(z,m);"
                "yf=forecast(m,z,5,ones(5,1));")
        np.testing.assert_allclose(e["ee"].data[0][0]["y"],
                                   np.zeros((200, 1)),
                                   atol=1e-9)
        self.assertAlmostEqual(e["f"][0, 0], 100.0, places=6)
        self.assertEqual(e["yf"].data[0][0]["y"].shape,
                         (5, 1))

    def test_structure_selection(self):
        e = env(DATA + "NN=struc(1:2,1:3,1:2);"
                "V=arxstruc(z,z,NN);a=selstruc(V,0);"
                "b=selstruc(V,'AIC');d=delayest(z);")
        self.assertEqual(e["NN"].shape, (12, 3))
        self.assertEqual(e["V"].shape, (4, 13))
        self.assertEqual(e["a"].shape, (1, 3))
        self.assertEqual(e["d"][0, 0], 1.0)

    def test_idfilt_misdata(self):
        e = env(DATA + "zf=idfilt(z,{[0.2 0.2],[1 -0.6]});"
                "zb=idfilt(z,2,0.3);"
                "ym=y;ym(10)=NaN;zm=iddata(ym,u);"
                "ze=misdata(zm,idpoly([1 -1.5 0.7],"
                "[0 1 0.5]));")
        self.assertEqual(e["zf"].data[0][0]["y"].shape,
                         (200, 1))
        self.assertEqual(e["zb"].data[0][0]["y"].shape,
                         (200, 1))
        np.testing.assert_allclose(
            e["ze"].data[0][0]["y"], e["y"], atol=1e-6)

    def test_invalid_inputs(self):
        for src in ("x=iddata([1;2],[1;2;3]);",
                    "x=arx(iddata([1;2;3],[1;1;1]),[2 2]);",
                    "x=oe(iddata([1;2;3],[1;1;1]),[2 2]);",
                    "x=selstruc([1 2;1 1;1 1;1 0],'BIC');",
                    "x=idfilt(iddata([1;2],[1;1]),2,1.5);",
                    "x=forecast(idpoly([1 -0.5]),"
                    "iddata([1;2],[]),0);"):
            with self.assertRaises(mr.EvalError):
                env(src)

    def test_d1_state_space_and_friends_missing(self):
        # D1: n4sid ssest tfest procest pem polyest idinput
        # impulseest spafdr ivx ivar getpvec setpvec idss
        # idtf idfrd are documented but absent.
        names = ("n4sid ssest tfest procest pem polyest "
                 "idinput impulseest spafdr ivx ivar "
                 "getpvec setpvec idss idtf idfrd").split()
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(names))
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(names))],
            [5] * len(names))

    def test_d2_predict_detrend_sysid_forms(self):
        # D2: predict(sys,data,k) and detrend(iddata) are
        # blocked by the pre-existing fitlm predict and
        # numeric detrend.
        e = env("z=iddata([1;2;3],[1;1;1]);"
                "m=idpoly([1 -0.5],[0 1]);"
                "a=predict(m,z,1);b=detrend(z);x=1;")
        self.assertEqual(e["x"][0, 0], 1.0)

    def test_d3_mimo_missing(self):
        # D3: multi-output estimation is rejected.
        e = env("z=iddata([1 2;3 4;5 6;7 8;9 10;11 12],"
                "[1;1;1;1;1;1]);m=arx(z,[1 1 1]);x=1;")
        self.assertEqual(e["x"][0, 0], 1.0)

    def test_d4_object_class_missing(self):
        # D4: objects are structs; class() is not 'iddata'.
        e = env("x=class(iddata([1;2],[1;1]));")
        self.assertEqual(e["x"], "iddata")


if __name__ == "__main__":
    unittest.main()
