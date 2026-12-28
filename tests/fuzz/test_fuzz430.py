import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 430 RF Toolbox network-parameter fuzz
(first pass).

fuzz430_rf.py: 1,848 cases, 21,591 elements, three seeds
(430430, 2718, 42) vs the documented MathWorks contract
(function list, worked examples, port restrictions, z0
default/vector, Kconn ordering, snp2smp termination forms,
mixed-mode option pairings) and independent references
(explicit textbook formulas from a canonical Z, Z-domain
cascade/termination, known-DUT de-embedding, per-pair
mixed-mode formulas); 21,591 mismatched before, 108 after
adding the 34 missing documented names in ext_fuzz430.py
(builtins 3256 -> 3290).  Catalogue D1-D2 in fuzz430-fa.md
was pinned here as expectedFailure and closed in step 433
(D1 singular Inf/NaN matrix in ext_fuzz430.py, D2 object
family in ext_compat433.py; guard test_compat433.py).
"""
import math
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


def val(src):
    return env(src)["x"]


NAMES = ("s2abcd s2h s2s s2t s2y s2z abcd2s abcd2h "
         "abcd2y abcd2z z2abcd z2h z2s z2y y2abcd y2s "
         "y2z y2h h2g h2s h2y h2z h2abcd g2h t2s "
         "cascadesparams deembedsparams snp2smp s2sdd "
         "s2scd s2sdc s2scc s2smm smm2s").split()

S_DOC = ("[0.61*exp(1i*165/180*pi) 0.05*exp(1i*42/180*pi);"
         "3.72*exp(1i*59/180*pi) 0.45*exp(1i*(-48/180)*pi)]")


class TestNewNames430(unittest.TestCase):
    def test_exist_all(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NAMES))
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(NAMES))],
            [5] * len(NAMES))

    def test_documented_examples(self):
        e = env(f"a=s2y({S_DOC},50);b=s2abcd({S_DOC},50);"
                f"c=s2h({S_DOC},50);d=s2t({S_DOC});"
                f"f=s2s({S_DOC},50,40);")
        np.testing.assert_allclose(
            e["a"], [[0.0647 - 0.0059j, -0.0019 - 0.0025j],
                     [-0.0826 - 0.2200j, 0.0037 + 0.0145j]],
            atol=1e-4)
        np.testing.assert_allclose(
            e["b"], [[0.0633 + 0.0069j, 1.4958 - 3.9839j],
                     [0.0022 - 0.0024j, 0.0732 - 0.2664j]],
            atol=1e-4)
        np.testing.assert_allclose(
            e["c"], [[15.3381 + 1.4019j, 0.0260 + 0.0411j],
                     [-0.9585 - 3.4902j, 0.0106 + 0.0054j]],
            atol=1e-4)
        np.testing.assert_allclose(
            e["d"], [[0.1385 - 0.2304j, 0.0354 + 0.1157j],
                     [-0.0452 + 0.1576j, -0.0019 - 0.0291j]],
            atol=1e-4)
        np.testing.assert_allclose(
            e["f"], [[-0.5039 + 0.1563j, 0.0373 + 0.0349j],
                     [1.8929 + 3.2940j, 0.4150 - 0.3286j]],
            atol=1e-4)

    def test_documented_abcd_h_examples(self):
        abcd = ("[0.999884396265344+0.000129274757618717i "
                "0.314079483671772+2.51935878310427i;"
                "-6.56176712108866e-07+6.67455405306704e-06i "
                "0.999806365547959+0.000247230611054075i]")
        h = ("[0.314441556185771+2.51960941000598i "
             "0.999823389146385-0.000246785162909241i;"
             "-1.000115600382660-0.000129304649930592i "
             "-6.55389515512306e-07+6.67541048071651e-06i]")
        e = env(f"a=abcd2s({abcd});b=abcd2h({abcd});"
                f"c=h2s({h});d=h2g({h});")
        np.testing.assert_allclose(
            e["a"], [[0.0038 + 0.0248j, 0.9961 - 0.0250j],
                     [0.9964 - 0.0254j, 0.0037 + 0.0249j]],
            atol=1e-4)
        np.testing.assert_allclose(
            e["b"], [[0.3148 + 2.5198j, 0.9999 + 0.0001j],
                     [-1.0002 + 0.0002j, 0.0]], atol=1e-4)
        np.testing.assert_allclose(
            e["c"], [[0.0037 + 0.0248j, 0.9961 - 0.0254j],
                     [0.9964 - 0.0250j, 0.0038 + 0.0249j]],
            atol=1e-4)
        np.testing.assert_allclose(
            e["d"], [[0.0, -0.9999 + 0.0001j],
                     [1.0002 + 0.0002j, 0.3142 + 2.5198j]],
            atol=1e-4)

    def test_roundtrips_and_defaults(self):
        e = env("z=[60+10i 10-5i;10-5i 55+20i];"
                "a=y2z(z2y(z));"
                "b=s2z(z2s(z));"
                "s75=z2s(z,75);c=t2s(s2t(s75));"
                "h=z2h(z);d=g2h(h2g(h));"
                "f=abcd2z(z2abcd(z));")
        for k in "abf":
            np.testing.assert_allclose(e[k], e["z"], atol=1e-9)
        np.testing.assert_allclose(e["c"], e["s75"], atol=1e-9)
        np.testing.assert_allclose(e["d"], e["h"], atol=1e-9)

    def test_stack_and_z0_vector(self):
        e = env("s=cat(3,[0.1 0.2;0.8 0.1],[0.2 0.1;0.7 0.2]);"
                "a=s2y(s,[50 75]);b=s2y(s(:,:,1),50);"
                "c=s2y(s(:,:,2),75);")
        self.assertEqual(e["a"].shape, (2, 2, 2))
        np.testing.assert_allclose(e["a"][:, :, 0], e["b"])
        np.testing.assert_allclose(e["a"][:, :, 1], e["c"])

    def test_cascade_deembed(self):
        e = env("s1=[0.1 0.2;0.8 0.1];s2=[-0.2 0.3;0.6 0.15];"
                "s3=[0.05 0.25;0.9 -0.1];"
                "m=cascadesparams(s1,s2,s3);"
                "d=deembedsparams(m,s1,s3);"
                "k=cascadesparams(eye(3)*0.1+0.2,eye(2)*0.1"
                "+0.3,1);")
        np.testing.assert_allclose(e["d"], e["s2"], atol=1e-9)
        self.assertEqual(e["k"].shape, (3, 3))

    def test_snp2smp_termination(self):
        # port 3 terminated in Z0: reduced S equals the
        # Z-domain Schur complement computed by hand here
        S = np.array([[0.1, 0.2, 0.3], [0.4, 0.1, 0.2],
                      [0.3, 0.2, 0.1]], dtype=complex)
        Z = 50 * (np.eye(3) + S) @ np.linalg.inv(np.eye(3) - S)
        Zr = Z[:2, :2] - Z[:2, 2:] @ np.linalg.inv(
            Z[2:, 2:] + 50 * np.eye(1)) @ Z[2:, :2]
        exp = (Zr - 50 * np.eye(2)) @ np.linalg.inv(
            Zr + 50 * np.eye(2))
        x = val("x=snp2smp([0.1 0.2 0.3;0.4 0.1 0.2;"
                "0.3 0.2 0.1]);")
        np.testing.assert_allclose(x, exp, atol=1e-12)
        e = env("a=snp2smp([0.1 0.2 0.3;0.4 0.1 0.2;"
                "0.3 0.2 0.1],50,[2 3 1]);")
        np.testing.assert_allclose(
            e["a"], S[np.ix_([1, 2, 0], [1, 2, 0])],
            atol=1e-12)

    def test_mixed_mode(self):
        e = env("s=[0.1 0.2 0.3 0.4;0.5 0.1 0.2 0.3;"
                "0.3 0.4 0.1 0.2;0.2 0.3 0.5 0.1];"
                "[dd,dc,cd,cc]=s2smm(s);"
                "b=smm2s(dd,dc,cd,cc);"
                "d1=s2sdd(s);d2=s2sdd(s,2);")
        np.testing.assert_allclose(e["b"], e["s"], atol=1e-12)
        np.testing.assert_allclose(e["d1"], e["dd"])
        # option 2 pairs (1,2),(3,4): dd11 by scalar formula
        s = e["s"]
        self.assertAlmostEqual(
            e["d2"][0, 0],
            (s[0, 0] - s[0, 1] - s[1, 0] + s[1, 1]) / 2)

    def test_invalid(self):
        for src in ("x=s2y([1 2 3;4 5 6]);",
                    "x=s2y([0.1 0.2;0.3 0.4],-50);",
                    "x=s2h(eye(3));",
                    "x=s2abcd(eye(3));",
                    "x=s2s([0.1 0.2;0.3 0.4],50,[40 60]);",
                    "x=y2z(eye(2),50);",
                    "x=cascadesparams(eye(3),eye(3));",
                    "x=cascadesparams(eye(2),eye(2),3);",
                    "x=deembedsparams(eye(2),eye(4),eye(2));",
                    "x=snp2smp(eye(3),50,[1 1]);",
                    "x=s2sdd(eye(4),4);",
                    "x=smm2s(eye(2),eye(2),eye(2));"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestCatalogue430(unittest.TestCase):
    # D1/D2 closed in step 433 (were expectedFailure pins)
    def test_d1_singular_s2abcd_inf(self):
        x = val("x=s2abcd([0.1 0.2;0 0.3],50);")
        self.assertEqual(x.shape, (2, 2))
        self.assertTrue(np.all(~np.isfinite(x)))

    def test_d1_singular_abcd2z_series(self):
        x = val("x=abcd2z([1 50;0 1]);")
        self.assertTrue(np.all(~np.isfinite(x)))

    def test_d2_sparameters_object(self):
        e = env("a=exist('sparameters');")
        self.assertEqual(e["a"][0, 0], 5)


if __name__ == "__main__":
    unittest.main()
