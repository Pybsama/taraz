import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 410 Fuzzy Logic Toolbox fuzz (first pass).

fuzz410_fuzzy.py: 987 cases, 22,761 elements, three seeds
(410410, 2718, 42) vs the documented MathWorks contract encoded
independently in the fuzzer (MF closed forms, fine-grid Mamdani
integration, exact Sugeno weighted average); 22,659 mismatched
before, 33 after adding the 33 missing documented names in
ext_fuzz410.py (builtins 3101 -> 3134).  Catalogue D1-D4 was
closed in step 413 (ext_compat413.py, builtins 3134 -> 3143);
the former expectedFailure pins below now pass as plain tests
and the fuzzer reads 0/22761.
"""
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


def val(src):
    return env(src)["x"]


NAMES = ("trimf trapmf gaussmf gauss2mf gbellmf sigmf dsigmf "
         "psigmf pimf smf zmf mamfis sugfis addInput addOutput "
         "addMF addRule rmInput rmOutput rmMF rmRule addvar "
         "addmf addrule evalfis evalmf defuzz showrule showfis "
         "getfis setfis plotmf gensurf").split()


class TestNewNames410(unittest.TestCase):
    def test_exist_all(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NAMES))
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(NAMES))],
            [5] * len(NAMES))

    def test_mf_spot(self):
        np.testing.assert_allclose(
            val("x=trimf([0 2.5 5],[0 0 5]);"), [[1, 0.5, 0]])
        np.testing.assert_allclose(
            val("x=sigmf([-1 0 1],[2 0]);"),
            [[1 / (1 + np.exp(2)), 0.5, 1 / (1 + np.exp(-2))]])
        np.testing.assert_allclose(
            val("x=smf([0 5 10],[0 10]);"), [[0, 0.5, 1]])
        np.testing.assert_allclose(
            val("x=evalmf([0 2.5 5],[0 0 5],'trimf');"),
            [[1, 0.5, 0]])

    def test_defaults(self):
        e = env("f=mamfis();a=f.AndMethod;d=f.DefuzzificationMethod;"
                "g=sugfis();b=g.AndMethod;e=g.DefuzzificationMethod;")
        self.assertEqual((e["a"], e["d"]), ("min", "centroid"))
        self.assertEqual((e["b"], e["e"]), ("prod", "wtaver"))

    def test_sugeno_exact(self):
        # firing at x=2.5: poor=0.5, great=0 -> constant 5
        # at x=7.5: poor=0, great=0.5 -> linear 2*7.5+1=16
        # at x=5: both 0 -> NaN; use gauss for a mixed point
        src = ("f=sugfis();f=addInput(f,[0 10],'Name','s');"
               "f=addMF(f,'s','trimf',[0 0 5],'Name','poor');"
               "f=addMF(f,'s','trimf',[5 10 10],'Name','great');"
               "f=addOutput(f,[0 30],'Name','tip');"
               "f=addMF(f,'tip','constant',[5],'Name','cheap');"
               "f=addMF(f,'tip','linear',[2 1],'Name','gen');"
               "f=addRule(f,\"s==poor => tip=cheap\");"
               "f=addRule(f,\"s==great => tip=gen\");"
               "x=evalfis(f,[2.5;7.5]);")
        np.testing.assert_allclose(val(src), [[5], [16]],
                                   atol=1e-12)

    def test_mamdani_symmetric_and_string_rule(self):
        src = ("f=mamfis();f=addInput(f,[0 10],'Name','s');"
               "f=addMF(f,'s','trimf',[0 5 10],'Name','mid');"
               "f=addOutput(f,[0 10],'Name','o');"
               "f=addMF(f,'o','trimf',[2 5 8],'Name','mid');"
               "f=addRule(f,\"s==mid => o=mid\");"
               "x=evalfis(f,5);")
        self.assertAlmostEqual(val(src)[0, 0], 5.0, places=9)

    def test_legacy_and_defuzz(self):
        src = ("f=mamfis();f=addvar(f,'input','s',[0 10]);"
               "f=addmf(f,'input',1,'poor','trimf',[0 0 5]);"
               "f=addvar(f,'output','tip',[0 30]);"
               "f=addmf(f,'output',1,'cheap','trimf',[0 5 10]);"
               "f=addrule(f,[1 1 1 1]);x=evalfis(f,0);")
        self.assertAlmostEqual(val(src)[0, 0], 5.0, places=3)
        self.assertAlmostEqual(
            val("x=defuzz([0 1 2],[0 1 0],'centroid');")[0, 0],
            1.0, places=12)

    def test_invalid(self):
        for src in ("y=trimf([1 2],[0 1]);",
                    "f=mamfis('AndMethod','nosuch');",
                    "f=mamfis();f=addInput(f,[10 0],'Name','a');",
                    "x=defuzz([0 1 2],[0 1 0],'nosuch');"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestDefects410(unittest.TestCase):
    def test_d1_class_is_fis_type(self):
        e = env("f=mamfis();a=class(f);g=sugfis();b=class(g);")
        self.assertEqual((e["a"], e["b"]), ("mamfis", "sugfis"))

    def test_d2_bare_constructor(self):
        e = env("f=mamfis;t=f.Type;")
        self.assertEqual(e["t"], "mamdani")

    def test_d3_unbuilt_documented_names(self):
        for name in ("anfis", "genfis", "fcm", "subclust",
                     "mamfistype2", "writefis", "readfis"):
            self.assertEqual(
                val(f"x=exist('{name}');")[0, 0], 5, name)

    def test_d4_numinputs_creation_form(self):
        e = env("f=mamfis('NumInputs',2,'NumOutputs',1);"
                "x=numel(f.Inputs);")
        self.assertEqual(e["x"][0, 0], 2)


if __name__ == "__main__":
    unittest.main()
