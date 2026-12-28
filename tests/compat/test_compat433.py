import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 433 (Lane 1): RF defects D1/D2 of
fuzz430-fa.md.

D1: singular network-parameter conversions return the
Inf/NaN matrix of the documented explicit forms instead of
raising (fuzz430_rf.py singular section, 108/21,591 elements
before).  D2: network-parameter object constructors
sparameters/yparameters/zparameters/abcdparameters/
hparameters/gparameters/tparameters, rfparam, Touchstone
reading, object forms of cascadesparams/deembedsparams/
snp2smp, and the two-port analysis functions gammain,
gammaout, gammams, gammaml, powergain, stabilityk,
stabilitymu.

Analysis expectations are hand-computed closed forms
(Pozar, Microwave Engineering, two-port gain/stability
chapter; Edwards-Sinsky mu) evaluated in Python here, not
through the builtins under test.  Touchstone expectations
are the exact values written to the files (RI/MA/DB
formats, GHz/MHz units, R line, 2-port order
11/21/12/22, normalized Y in a .y2p file, noise block
ignored).
"""
import math
import os
import tempfile
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


def val(src):
    return env(src)["x"]


NAMES = ("sparameters yparameters zparameters "
         "abcdparameters hparameters gparameters "
         "tparameters rfparam gammain gammaout gammams "
         "gammaml powergain stabilityk stabilitymu").split()

S_LIT = "[0.1 0.05;2 0.2]"
S_MAT = np.array([[0.1, 0.05], [2.0, 0.2]], dtype=complex)


class TestD1Singular433(unittest.TestCase):
    def test_singular_probes_nonfinite(self):
        for src in ("x=s2abcd([0.1 0.2;0 0.3],50);",
                    "x=t2s([0 0.5;0.5 0]);",
                    "x=abcd2z([1 50;0 1]);",
                    "x=y2z([0.02 -0.02;-0.02 0.02]);",
                    "x=z2y([50 50;50 50]);",
                    "x=h2g([50 1;1 0.02]);"):
            x = val(src)
            self.assertEqual(x.shape, (2, 2), src)
            self.assertTrue(np.all(~np.isfinite(x)), src)

    def test_singular_stack_page(self):
        # one singular page, one regular page: only the
        # singular page is non-finite
        e = env("s=cat(3,[0.1 0.2;0 0.3],[0.1 0.2;0.8 0.1]);"
                "x=s2abcd(s,50);y=s2abcd(s(:,:,2),50);")
        self.assertTrue(np.all(~np.isfinite(e["x"][:, :, 0])))
        np.testing.assert_allclose(e["x"][:, :, 1], e["y"])

    def test_invalid_still_errors(self):
        for src in ("x=s2abcd(eye(3));",
                    "x=s2abcd([0.1 0.2;0 0.3],-50);",
                    "x=s2y([1 2 3;4 5 6]);",
                    "x=y2z(eye(2),50);",
                    "x=h2g(eye(4));"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestConstructors433(unittest.TestCase):
    def test_exist_all(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NAMES))
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(NAMES))],
            [5] * len(NAMES))

    def test_sparameters_data(self):
        e = env(f"s=sparameters({S_LIT},1e9);"
                "n=s.NumPorts;f=s.Frequencies;"
                "p=s.Parameters;z=s.Impedance;"
                "s2=sparameters(cat(3,[0.1 0.2;0.8 0.1],"
                "[0.2 0.1;0.7 0.2]),[1e9 2e9],75);"
                "p2=s2.Parameters;f2=s2.Frequencies;"
                "z2=s2.Impedance;")
        self.assertEqual(e["n"][0, 0], 2)
        np.testing.assert_allclose(e["f"], [[1e9]])
        np.testing.assert_allclose(e["p"], S_MAT)
        self.assertEqual(e["z"][0, 0], 50)
        self.assertEqual(e["p2"].shape, (2, 2, 2))
        np.testing.assert_allclose(e["f2"], [[1e9], [2e9]])
        self.assertEqual(e["z2"][0, 0], 75)

    def test_other_constructors_data(self):
        e = env("y=yparameters([0.02 -0.005;-0.005 0.02],1e9);"
                "z=zparameters([60 10;10 60],1e9);"
                "a=abcdparameters([1 10;0.001 1],1e9);"
                "h=hparameters([50 0.01;-0.9 0.01],1e9);"
                "g=gparameters([0.02 -0.01;0.9 50],1e9);"
                "t=tparameters([1.2 0.1;0.1 0.8],1e9,75);"
                "yp=y.Parameters;zp=z.Parameters;"
                "ap=a.Parameters;hp=h.Parameters;"
                "gp=g.Parameters;tp=t.Parameters;"
                "tz=t.Impedance;tn=t.NumPorts;")
        np.testing.assert_allclose(
            e["yp"], [[0.02, -0.005], [-0.005, 0.02]])
        np.testing.assert_allclose(e["zp"], [[60, 10], [10, 60]])
        np.testing.assert_allclose(
            e["ap"], [[1, 10], [0.001, 1]])
        np.testing.assert_allclose(
            e["hp"], [[50, 0.01], [-0.9, 0.01]])
        np.testing.assert_allclose(
            e["gp"], [[0.02, -0.01], [0.9, 50]])
        np.testing.assert_allclose(
            e["tp"], [[1.2, 0.1], [0.1, 0.8]])
        self.assertEqual(e["tz"][0, 0], 75)
        self.assertEqual(e["tn"][0, 0], 2)

    def test_object_conversion(self):
        # Z = [60 10;10 60] at z0=50 by hand:
        # S = (Z-50I)/(Z+50I) (commuting here)
        Z = np.array([[60, 10], [10, 60]], dtype=complex)
        exp_s = (Z - 50 * np.eye(2)) @ np.linalg.inv(
            Z + 50 * np.eye(2))
        e = env("z=zparameters([60 10;10 60],1e9);"
                "s=sparameters(z);p=s.Parameters;"
                "s75=sparameters(s,75);p75=s75.Parameters;"
                "zz=zparameters(s);pz=zz.Parameters;"
                "y=yparameters(s);py=y.Parameters;"
                "a=abcdparameters(s);pa=a.Parameters;"
                "t=tparameters(s);pt=t.Parameters;"
                "h=hparameters(s);g=gparameters(h);"
                "pg=g.Parameters;ph=h.Parameters;"
                "arr=s2abcd(p,50);arrt=s2t(p);"
                "arr75=s2s(p,50,75);")
        np.testing.assert_allclose(e["p"], exp_s, atol=1e-12)
        np.testing.assert_allclose(e["pz"], Z, atol=1e-9)
        np.testing.assert_allclose(
            e["py"], np.linalg.inv(Z), atol=1e-12)
        np.testing.assert_allclose(e["pa"], e["arr"], atol=1e-12)
        np.testing.assert_allclose(e["pt"], e["arrt"], atol=1e-12)
        np.testing.assert_allclose(e["p75"], e["arr75"],
                                   atol=1e-12)
        # g is the inverse of h
        np.testing.assert_allclose(
            e["pg"] @ e["ph"], np.eye(2), atol=1e-9)

    def test_rfparam(self):
        e = env("s=sparameters(cat(3,[0.1 0.2;0.8 0.1],"
                "[0.2 0.1;0.7 0.2]),[1e9 2e9]);"
                "a=rfparam(s,2,1);b=rfparam(s,1,2);")
        np.testing.assert_allclose(e["a"], [[0.8], [0.7]])
        np.testing.assert_allclose(e["b"], [[0.2], [0.1]])
        for src in ("s=sparameters([0.1 0.2;0.8 0.1],1e9);"
                    "x=rfparam(s,3,1);",
                    "s=sparameters([0.1 0.2;0.8 0.1],1e9);"
                    "x=rfparam(s,1);",
                    "x=rfparam([0.1 0.2;0.8 0.1],1,1);"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)

    def test_constructor_invalid(self):
        for src in (
                "x=sparameters([0.1 0.2;0.8 0.1]);",
                "x=sparameters([0.1 0.2;0.8 0.1],[1e9 2e9]);",
                "x=sparameters(cat(3,eye(2),eye(2)),1e9);",
                "x=sparameters([0.1 0.2;0.8 0.1],-1e9);",
                "x=sparameters(cat(3,eye(2),eye(2)),"
                "[2e9 1e9]);",
                "x=sparameters([0.1 0.2;0.8 0.1],1e9,-50);",
                "x=sparameters([0.1 0.2;0.8 0.1],1e9,[50 75]);",
                "x=hparameters(eye(4),1e9);",
                "x=gparameters(eye(3),1e9);",
                "x=tparameters(eye(4),1e9);",
                "x=abcdparameters(eye(3),1e9);",
                "x=yparameters([1 2 3;4 5 6],1e9);",
                "x=sparameters('no_such_file_433.s2p',50);",
                "x=sparameters('no_such_file_433.s2p');"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestObjectOps433(unittest.TestCase):
    def test_cascade_object(self):
        e = env("s1=sparameters([0.1 0.2;0.8 0.1],1e9);"
                "s2=sparameters([-0.2 0.3;0.6 0.15],1e9);"
                "c=cascadesparams(s1,s2);p=c.Parameters;"
                "f=c.Frequencies;z=c.Impedance;n=c.NumPorts;"
                "arr=cascadesparams([0.1 0.2;0.8 0.1],"
                "[-0.2 0.3;0.6 0.15]);"
                "s3=sparameters(eye(3)*0.1+0.2,1e9);"
                "k=cascadesparams(s3,s2,1);kp=k.Parameters;"
                "karr=cascadesparams(eye(3)*0.1+0.2,"
                "[-0.2 0.3;0.6 0.15],1);")
        np.testing.assert_allclose(e["p"], e["arr"], atol=1e-12)
        np.testing.assert_allclose(e["f"], [[1e9]])
        self.assertEqual(e["z"][0, 0], 50)
        self.assertEqual(e["n"][0, 0], 2)
        np.testing.assert_allclose(e["kp"], e["karr"], atol=1e-12)

    def test_cascade_object_invalid(self):
        for src in (
                "a=sparameters(eye(2)*0.1,1e9);"
                "b=sparameters(eye(2)*0.1,2e9);"
                "x=cascadesparams(a,b);",
                "a=sparameters(eye(2)*0.1,1e9,50);"
                "b=sparameters(eye(2)*0.1,1e9,75);"
                "x=cascadesparams(a,b);",
                "a=sparameters(eye(2)*0.1,1e9);"
                "x=cascadesparams(a,eye(2));",
                "a=yparameters(eye(2)*0.01,1e9);"
                "b=yparameters(eye(2)*0.01,1e9);"
                "x=cascadesparams(a,b);"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)

    def test_deembed_object(self):
        e = env("s1=sparameters([0.1 0.2;0.8 0.1],1e9);"
                "dut=sparameters([-0.2 0.3;0.6 0.15],1e9);"
                "s3=sparameters([0.05 0.25;0.9 -0.1],1e9);"
                "m=cascadesparams(s1,dut,s3);"
                "d=deembedsparams(m,s1,s3);p=d.Parameters;"
                "f=d.Frequencies;")
        np.testing.assert_allclose(
            e["p"], [[-0.2, 0.3], [0.6, 0.15]], atol=1e-9)
        np.testing.assert_allclose(e["f"], [[1e9]])

    def test_snp2smp_object(self):
        e = env("s=sparameters([0.1 0.2 0.3;0.4 0.1 0.2;"
                "0.3 0.2 0.1],1e9);"
                "a=snp2smp(s);pa=a.Parameters;na=a.NumPorts;"
                "b=snp2smp(s,[3 1],100);pb=b.Parameters;"
                "arr=snp2smp([0.1 0.2 0.3;0.4 0.1 0.2;"
                "0.3 0.2 0.1],50,[3 1],100);"
                "arrd=snp2smp([0.1 0.2 0.3;0.4 0.1 0.2;"
                "0.3 0.2 0.1]);")
        np.testing.assert_allclose(e["pa"], e["arrd"], atol=1e-12)
        self.assertEqual(e["na"][0, 0], 2)
        np.testing.assert_allclose(e["pb"], e["arr"], atol=1e-12)


class TestTouchstone433(unittest.TestCase):
    def write(self, name, text):
        path = os.path.join(self.dir, name)
        with open(path, "w") as fh:
            fh.write(text)
        return path

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="taraz433_")

    def test_ri_ghz_r75(self):
        # order in file: S11 S21 S12 S22 (asymmetric on
        # purpose, so a transposed read fails)
        path = self.write(
            "dut.s2p",
            "! comment line\n"
            "# GHz S RI R 75\n"
            "1.0 0.1 0.01 0.8 -0.02 0.2 0.03 0.3 -0.04\n"
            "2.0 -0.1 0.05 0.7 0.06 0.15 -0.07 0.25 0.08\n")
        e = env(f"s=sparameters('{path}');"
                "p=s.Parameters;f=s.Frequencies;"
                "z=s.Impedance;n=s.NumPorts;"
                "a=rfparam(s,2,1);")
        self.assertEqual(e["p"].shape, (2, 2, 2))
        np.testing.assert_allclose(
            e["p"][:, :, 0],
            [[0.1 + 0.01j, 0.2 + 0.03j],
             [0.8 - 0.02j, 0.3 - 0.04j]])
        np.testing.assert_allclose(
            e["p"][:, :, 1],
            [[-0.1 + 0.05j, 0.15 - 0.07j],
             [0.7 + 0.06j, 0.25 + 0.08j]])
        np.testing.assert_allclose(e["f"], [[1e9], [2e9]])
        self.assertEqual(e["z"][0, 0], 75)
        self.assertEqual(e["n"][0, 0], 2)
        np.testing.assert_allclose(
            e["a"], [[0.8 - 0.02j], [0.7 + 0.06j]])

    def test_ma_db_units_and_noise(self):
        # MA, MHz: |S11|=0.5 angle 90 -> 0.5i; S21=2 angle 0;
        # S12=0.25 angle 180 -> -0.25; S22=0.1 angle -90
        path = self.write(
            "ma.s2p",
            "# MHz S MA R 50\n"
            "1000 0.5 90 2 0 0.25 180 0.1 -90\n"
            "500 3 0.5 30 0.2\n")  # noise block, ignored
        e = env(f"s=sparameters('{path}');"
                "p=s.Parameters;f=s.Frequencies;")
        np.testing.assert_allclose(e["f"], [[1e9]])
        np.testing.assert_allclose(
            e["p"],
            [[0.5j, -0.25], [2.0, -0.1j]], atol=1e-12)
        # DB: -6.020599913279624 dB = 0.5 magnitude
        path = self.write(
            "db.s1p",
            "# GHz S DB R 50\n"
            "1 -6.020599913279624 90\n")
        e = env(f"s=sparameters('{path}');"
                "p=s.Parameters;n=s.NumPorts;")
        self.assertEqual(e["n"][0, 0], 1)
        np.testing.assert_allclose(
            e["p"].ravel(), [0.5j], atol=1e-12)

    def test_y_file_normalized_and_convert(self):
        # .y2p data are normalized: y = Y*R, R=50, so the
        # stored 1.0 is Y=0.02 S; order 11 21 12 22
        path = self.write(
            "dut.y2p",
            "# GHz Y RI R 50\n"
            "1 1.0 0 -0.25 0 -0.25 0 1.0 0\n")
        e = env(f"y=yparameters('{path}');p=y.Parameters;"
                f"s=sparameters('{path}');ps=s.Parameters;"
                "z=s.Impedance;")
        np.testing.assert_allclose(
            e["p"],
            [[0.02, -0.005], [-0.005, 0.02]])
        # S from Y by hand
        Y = np.array([[0.02, -0.005], [-0.005, 0.02]])
        Z = np.linalg.inv(Y)
        exp_s = (Z - 50 * np.eye(2)) @ np.linalg.inv(
            Z + 50 * np.eye(2))
        np.testing.assert_allclose(
            e["ps"], exp_s, atol=1e-12)
        self.assertEqual(e["z"][0, 0], 50)

    def test_touchstone_invalid(self):
        bad = self.write(
            "bad.s2p", "# GHz S RI R 50\n1 0.1 0 0.8\n")
        v2 = self.write(
            "v2.s2p",
            "[Version] 2.0\n# GHz S RI R 50\n"
            "1 0.1 0 0.8 0 0.2 0 0.3 0\n")
        for src in (f"x=sparameters('{bad}');",
                    f"x=sparameters('{v2}');",
                    "x=sparameters('no_such_433.s2p');"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestAnalysis433(unittest.TestCase):
    # S = [0.1 0.05; 2 0.2], z0 = 50, ZL = 100 (GammaL=1/3),
    # ZS = 25 (GammaS=-1/3); all expectations by hand.
    def setUp(self):
        self.e = env(
            f"s=sparameters({S_LIT},1e9);"
            "gi=gammain(s,100);go=gammaout(s,25);"
            "gms=gammams(s);gml=gammaml(s);"
            "k=stabilityk(s);mu=stabilitymu(s);"
            "gt=powergain(s,25,100,'Gt');"
            "ga=powergain(s,25,100,'Ga');"
            "gp=powergain(s,25,100,'Gp');"
            "gmag=powergain(s,25,100,'Gmag');"
            "gmsg=powergain(s,25,100,'Gmsg');"
            "gdef=powergain(s,25,100);")

    def test_gamma_in_out(self):
        # GammaIn = 0.1 + (0.05*2/3)/(1-0.2/3) = 0.1+1/28
        self.assertAlmostEqual(
            self.e["gi"][0, 0], 0.1 + 1 / 28, places=12)
        # GammaOut = 0.2 + (0.05*2*(-1/3))/(1+0.1/3)
        #          = 0.2 - 1/31
        self.assertAlmostEqual(
            self.e["go"][0, 0], 0.2 - 1 / 31, places=12)

    def test_stability(self):
        # Delta = 0.02-0.1 = -0.08
        # K = (1-0.01-0.04+0.0064)/(2*0.1) = 4.782
        self.assertAlmostEqual(
            self.e["k"][0, 0], 4.782, places=12)
        # mu = 0.99/(|0.2+0.008|+0.1) = 0.99/0.308
        self.assertAlmostEqual(
            self.e["mu"][0, 0], 0.99 / 0.308, places=12)

    def test_gamma_ms_ml(self):
        b1, c1 = 0.9636, 0.116
        exp_ms = (b1 - math.sqrt(b1 * b1 - 4 * c1 * c1)) \
            / (2 * c1)
        b2, c2 = 1.0236, 0.208
        exp_ml = (b2 - math.sqrt(b2 * b2 - 4 * c2 * c2)) \
            / (2 * c2)
        self.assertAlmostEqual(
            self.e["gms"][0, 0], exp_ms, places=12)
        self.assertAlmostEqual(
            self.e["gml"][0, 0], exp_ml, places=12)
        # simultaneous conjugate match: GammaIn(GammaML)
        # is conj(GammaMS) (real here)
        gin = 0.1 + 0.1 * exp_ml / (1 - 0.2 * exp_ml)
        self.assertAlmostEqual(gin, exp_ms, places=12)

    def test_powergain(self):
        gs, gl = -1 / 3, 1 / 3
        gin = 0.1 + 1 / 28
        gout = 0.2 - 1 / 31
        exp_gt = 4 * (1 - gs ** 2) * (1 - gl ** 2) / abs(
            (1 - 0.1 * gs) * (1 - 0.2 * gl)
            - 0.1 * gs * gl) ** 2
        exp_ga = 4 * (1 - gs ** 2) / (
            abs(1 - 0.1 * gs) ** 2 * (1 - gout ** 2))
        exp_gp = 4 * (1 - gl ** 2) / (
            abs(1 - 0.2 * gl) ** 2 * (1 - gin ** 2))
        k = 4.782
        exp_gmag = 40 * (k - math.sqrt(k * k - 1))
        self.assertAlmostEqual(
            self.e["gt"][0, 0], exp_gt, places=12)
        self.assertAlmostEqual(
            self.e["gdef"][0, 0], exp_gt, places=12)
        self.assertAlmostEqual(
            self.e["ga"][0, 0], exp_ga, places=12)
        self.assertAlmostEqual(
            self.e["gp"][0, 0], exp_gp, places=12)
        self.assertAlmostEqual(
            self.e["gmag"][0, 0], exp_gmag, places=12)
        self.assertAlmostEqual(
            self.e["gmsg"][0, 0], 40.0, places=12)

    def test_multifreq_and_vectors(self):
        e = env("s=sparameters(cat(3,[0.1 0.05;2 0.2],"
                "[0.1 0.05;2 0.2]),[1e9 2e9]);"
                "gi=gammain(s,[100;50]);k=stabilityk(s);"
                "gt=powergain(s,[25;50],[100;50],'Gt');")
        self.assertEqual(e["gi"].shape, (2, 1))
        self.assertAlmostEqual(e["gi"][0, 0], 0.1 + 1 / 28)
        # ZL = z0: GammaL = 0, GammaIn = s11
        self.assertAlmostEqual(e["gi"][1, 0], 0.1)
        self.assertEqual(e["k"].shape, (2, 1))
        # matched source and load: Gt = |s21|^2 = 4
        self.assertAlmostEqual(e["gt"][1, 0], 4.0)

    def test_conditionally_stable_nan(self):
        # K = (1-0.81-0.81+0.3136)/0.5 = -0.6128 < 1
        e = env("s=sparameters([0.9 0.5;0.5 0.9],1e9);"
                "k=stabilityk(s);gms=gammams(s);"
                "gml=gammaml(s);"
                "gmag=powergain(s,50,50,'Gmag');"
                "gmsg=powergain(s,50,50,'Gmsg');")
        self.assertAlmostEqual(e["k"][0, 0], -0.6128)
        self.assertTrue(np.isnan(e["gms"][0, 0]))
        self.assertTrue(np.isnan(e["gml"][0, 0]))
        self.assertTrue(np.isnan(e["gmag"][0, 0]))
        self.assertAlmostEqual(e["gmsg"][0, 0], 1.0)

    def test_analysis_invalid(self):
        for src in (
                "y=yparameters([0.02 0;0 0.02],1e9);"
                "x=gammain(y,50);",
                "s=sparameters(eye(4)*0.1,1e9);"
                "x=stabilityk(s);",
                f"s=sparameters({S_LIT},1e9);"
                "x=powergain(s,50,50,'Gx');",
                f"s=sparameters({S_LIT},1e9);x=gammain(s);",
                f"s=sparameters({S_LIT},1e9);"
                "x=gammams(s,50);",
                "x=stabilitymu([0.1 0.05;2 0.2]);"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


if __name__ == "__main__":
    unittest.main()
