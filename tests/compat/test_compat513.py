#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 513 (Lane 1): Fuzzy Logic defects D1-D6 of
fuzz510-fa.md.  Contracts from the official MathWorks pages
(fismf, fisvar, fisrule, evalmf, addMF, sugfistype2,
fismftype2, convertToType1, convertToType2, writeFIS; URLs in
compat513-fa.md).  D1-D5 closed, D6 half: writeFIS is the
documented capitalised spelling, readFIS is not documented
(only readfis) and stays absent, pinned below.  Six new names:
fisrule, sugfistype2, fismftype2, convertToType1,
convertToType2, writeFIS (builtins 3,975 at lane start, +6
from this lane)."""
import os
import tempfile
import unittest

import numpy as np

import mr

NAMES = ("fisrule sugfistype2 fismftype2 convertToType1 "
         "convertToType2 writeFIS").split()


def env(src):
    return mr.run_source(src).env


class TestCompat513(unittest.TestCase):
    def test_exist_new_and_rejected(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NAMES))
        src += "b=exist('readFIS');"
        e = env(src)
        self.assertEqual([e[f"a{i}"][0, 0]
                          for i in range(len(NAMES))],
                         [5] * len(NAMES))
        self.assertEqual(e["b"][0, 0], 0)

    def test_d1_class_isa_isobject(self):
        e = env("a=class(fismf());b=class(fisvar([0 1]));"
                "c=class(fisrule());d=class(fismftype2());"
                "g=class(sugfistype2());"
                "h=isa(fismf(),'fismf');i=isobject(fisvar());"
                "j=isa(fisvar(),'fismf');")
        self.assertEqual(
            (e["a"], e["b"], e["c"], e["d"], e["g"]),
            ("fismf", "fisvar", "fisrule", "fismftype2",
             "sugfistype2"))
        self.assertTrue(e["h"][0, 0])
        self.assertTrue(e["i"][0, 0])
        self.assertFalse(e["j"][0, 0])

    def test_d1_fisvar_defaults_and_bare_forms(self):
        # documented: fisvar Name "var", Range [0 1]; bare
        # constructor forms fismf/fisvar/fisrule/fismftype2/
        # sugfistype2
        e = env("v=fisvar;n=v.Name;r=v.Range;"
                "m=fismf;t=m.Type;p=m.Parameters;"
                "rule=fisrule;mf2=fismftype2;fis=sugfistype2;")
        self.assertEqual(e["n"], "var")
        np.testing.assert_allclose(e["r"].ravel(), [0, 1])
        self.assertEqual(e["t"], "trimf")
        np.testing.assert_allclose(e["p"].ravel(), [0, 0.5, 1])

    def test_d2_evalmf_object_form(self):
        e = env("x=[0 0.25 0.5 0.75 1];"
                "y=evalmf(fismf(),x);"
                "z=evalmf(x,[0 0.5 1],'trimf');"
                "w=evalmf([fismf('gaussmf',[0.9 2.5]);"
                "fismf('gaussmf',[0.9 5])],[2.5 5]);")
        np.testing.assert_allclose(e["y"], e["z"], atol=1e-12)
        np.testing.assert_allclose(
            e["y"].ravel(), [0, 0.5, 1, 0.5, 0], atol=1e-12)
        # documented M-by-N for a vector of MFs
        self.assertEqual(e["w"].shape, (2, 2))
        self.assertAlmostEqual(e["w"][0, 0], 1.0, places=12)
        self.assertAlmostEqual(e["w"][1, 1], 1.0, places=12)

    def test_d2_evalmf_type2_bounds(self):
        # documented example mf; LowerScale is the lower maximum
        # and LowerLag where the lower MF leaves zero
        e = env("[u,l]=evalmf(fismftype2('trimf',[5 7 9],"
                "'LowerLag',0.3,'LowerScale',0.8),"
                "[5 6 7 8 9]);"
                "[u2,l2]=evalmf(fismftype2('trimf',[0 0.5 1],"
                "'LowerLag',0,'LowerScale',1),[0 0.25 0.5 1]);")
        np.testing.assert_allclose(
            e["u"].ravel(), [0, 0.5, 1, 0.5, 0], atol=1e-12)
        np.testing.assert_allclose(
            e["l"].ravel(),
            [0, 0.8 * 0.2 / 0.7, 0.8, 0.8 * 0.2 / 0.7, 0],
            atol=1e-12)
        np.testing.assert_allclose(e["u2"], e["l2"], atol=1e-12)

    def test_d3_addmf_variable_form(self):
        # documented fisvar example
        e = env("var=fisvar([0 1]);"
                "var=addMF(var,'trapmf',[-0.5 0 0.2 0.4]);"
                "var=addMF(var,'trapmf',[0.6 0.8 1 1.5],"
                "'Name','large');"
                "n1=var.MembershipFunctions(1).Name;"
                "n2=var.MembershipFunctions(2).Name;"
                "c=class(var.MembershipFunctions);"
                "v2=addMF(fisvar([0 10]));"
                "t=v2.MembershipFunctions(1).Type;"
                "p=v2.MembershipFunctions(1).Parameters;")
        self.assertEqual((e["n1"], e["n2"], e["c"]),
                         ("mf1", "large", "fismf"))
        self.assertEqual(e["t"], "trimf")
        np.testing.assert_allclose(e["p"].ravel(), [0, 0.5, 1])

    def test_d3_addmf_variable_type2(self):
        # documented: LowerScale on an empty variable makes
        # type-2 MFs, defaults LowerScale 1, LowerLag [0.2 0.2]
        e = env("var=fisvar([0 9]);"
                "var=addMF(var,'trimf',[0 3 6],'LowerScale',1);"
                "var=addMF(var,'trimf',[3 6 9]);"
                "c=class(var.MembershipFunctions);"
                "ls=var.MembershipFunctions(2).LowerScale;"
                "ll=var.MembershipFunctions(2).LowerLag;"
                "var=removeMF(var,'var','mf1');"
                "c2=class(var.MembershipFunctions);"
                "n=numel(var.MembershipFunctions);")
        self.assertEqual(e["c"], "fismftype2")
        self.assertEqual(e["ls"][0, 0], 1.0)
        np.testing.assert_allclose(e["ll"].ravel(), [0.2, 0.2])
        self.assertEqual((e["c2"], e["n"][0, 0]),
                         ("fismftype2", 1))

    def test_d3_variable_type_shared_name(self):
        # documented addMF example: input and output both named
        # "throttle", VariableType selects the output
        e = env("fis=mamfis();"
                "fis=addInput(fis,[0 80],'Name','throttle');"
                "fis=addOutput(fis,[0 100],'Name','throttle');"
                "fis=addMF(fis,'throttle','trimf',[0 20 40],"
                "'VariableType','output');"
                "ni=numel(fis.Inputs(1).MembershipFunctions);"
                "no=numel(fis.Outputs(1).MembershipFunctions);")
        self.assertEqual((e["ni"][0, 0], e["no"][0, 0]), (0, 1))

    def test_d4_fisrule_forms(self):
        # documented default, text, verbose and numeric examples
        e = env("r=fisrule();d=r.Description;a=r.Antecedent;"
                "c=r.Consequent;w=r.Weight;k=r.Connection;"
                "r2=fisrule('service==poor & "
                "food==delicious => tip=average');"
                "d2=r2.Description;a2=r2.Antecedent;"
                "r3=fisrule('if service is poor or food is "
                "rancid then tip is cheap (0.5)');"
                "d3=r3.Description;k3=r3.Connection;w3=r3.Weight;"
                "r4=fisrule([1 2 2 0.5 1],2);d4=r4.Description;"
                "a4=r4.Antecedent;c4=r4.Consequent;")
        self.assertEqual(e["d"],
                         "input1==mf1 => output1=mf1 (1)")
        self.assertEqual((e["a"][0, 0], e["c"][0, 0],
                          e["w"][0, 0], e["k"][0, 0]),
                         (1, 1, 1, 1))
        self.assertEqual(
            e["d2"],
            "service==poor & food==delicious => tip=average (1)")
        self.assertEqual(e["a2"].size, 0)
        self.assertEqual(
            e["d3"],
            "service==poor | food==rancid => tip=cheap (0.5)")
        self.assertEqual((e["k3"][0, 0], e["w3"][0, 0]), (2, 0.5))
        self.assertEqual(
            e["d4"],
            "input1==mf1 & input2==mf2 => output1=mf2 (0.5)")
        np.testing.assert_allclose(e["a4"].ravel(), [1, 2])
        self.assertEqual(e["c4"][0, 0], 2)

    def test_d4_addrule_fisrule_object(self):
        e = env("fis=mamfis('NumInputs',2,'NumOutputs',1,"
                "'AddRules','none');"
                "fis=addRule(fis,fisrule([1 2 2 0.5 1],2));"
                "fis=addRule(fis,fisrule("
                "'input1==mf2 => output1=mf3 (0.5)'));"
                "nr=numel(fis.Rules);w=fis.Rules(1).Weight;"
                "a=fis.Rules(2).Antecedent;"
                "c=class(fis.Rules);")
        self.assertEqual(e["nr"][0, 0], 2)
        self.assertEqual(e["w"][0, 0], 0.5)
        self.assertEqual(e["a"].ravel()[0], 2)
        self.assertEqual(e["c"], "fisrule")

    def test_d5_sugfistype2_defaults(self):
        # documented example: 3 inputs, 1 output, 27 rules;
        # output MFs constant uniformly over the range
        e = env("fis=sugfistype2('NumInputs',3,'NumOutputs',1);"
                "nr=numel(fis.Rules);"
                "t=fis.Outputs(1).MembershipFunctions(1).Type;"
                "p1=fis.Outputs(1).MembershipFunctions(1)"
                ".Parameters;"
                "p2=fis.Outputs(1).MembershipFunctions(2)"
                ".Parameters;"
                "p3=fis.Outputs(1).MembershipFunctions(3)"
                ".Parameters;"
                "ic=class(fis.Inputs(1).MembershipFunctions);"
                "oc=class(fis.Outputs(1).MembershipFunctions);"
                "tr=fis.TypeReductionMethod;dm=fis.AndMethod;")
        self.assertEqual(e["nr"][0, 0], 27)
        self.assertEqual(e["t"], "constant")
        self.assertEqual((e["p1"][0, 0], e["p2"][0, 0],
                          e["p3"][0, 0]), (0.0, 0.5, 1.0))
        self.assertEqual((e["ic"], e["oc"]),
                         ("fismftype2", "fismf"))
        self.assertEqual((e["tr"], e["dm"]),
                         ("karnikmendel", "prod"))

    def test_d5_fismftype2_defaults(self):
        # documented trapmf example values
        e = env("mf=fismftype2('trapmf',[3 4 6 7]);"
                "ls=mf.LowerScale;ll=mf.LowerLag;n=mf.Name;"
                "up=mf.UpperParameters;")
        self.assertEqual(e["ls"][0, 0], 1.0)
        np.testing.assert_allclose(e["ll"].ravel(), [0.2, 0.2])
        self.assertEqual(e["n"], "mf")
        np.testing.assert_allclose(e["up"].ravel(), [3, 4, 6, 7])

    def test_d5_convert_round_trip(self):
        e = env("f=mamfis('NumInputs',1,'NumOutputs',1);"
                "p0=f.Inputs(1).MembershipFunctions(2).Parameters;"
                "f2=convertToType2(f);c2=class(f2);"
                "ls=f2.Inputs(1).MembershipFunctions(1)"
                ".LowerScale;"
                "f1=convertToType1(f2);c1=class(f1);"
                "p1=f1.Inputs(1).MembershipFunctions(2).Parameters;"
                "s=sugfis('NumInputs',1,'NumOutputs',1);"
                "s2=convertToType2(s);cs=class(s2);"
                "oc=class(s2.Outputs(1).MembershipFunctions);"
                "ic=class(s2.Inputs(1).MembershipFunctions);"
                "m2=convertToSugeno(mamfistype2('NumInputs',1,"
                "'NumOutputs',1));cm=class(m2);")
        self.assertEqual((e["c2"], e["c1"], e["cs"], e["cm"]),
                         ("mamfistype2", "mamfis", "sugfistype2",
                          "sugfistype2"))
        self.assertEqual(e["ls"][0, 0], 1.0)
        np.testing.assert_allclose(e["p0"], e["p1"], atol=1e-12)
        self.assertEqual((e["ic"], e["oc"]),
                         ("fismftype2", "fismf"))

    def test_d5_evalfis_karnik_mendel(self):
        # hand-computed KM midpoint at x=0.25 (see
        # compat513-fa.md): firing intervals [0.6875,0.75] and
        # [0.0625,0.25], outputs 0 and 10
        src = ("f=sugfis();f=addInput(f,[0 1],'Name','x');"
               "f=addMF(f,'x','trimf',[0 0 1],'Name','lo');"
               "f=addMF(f,'x','trimf',[0 1 1],'Name','hi');"
               "f=addOutput(f,[0 10],'Name','y');"
               "f=addMF(f,'y','constant',0,'Name','a');"
               "f=addMF(f,'y','constant',10,'Name','b');"
               "f=addRule(f,[1 1 1 1;2 2 1 1]);"
               "y1=evalfis(f,0.25);"
               "f2=convertToType2(f);y2=evalfis(f2,0.25);"
               "y3=evalfis(f2,0.5);")
        e = env(src)
        self.assertAlmostEqual(e["y1"][0, 0], 2.5, places=12)
        y_left = 10 * 0.0625 / 0.8125
        y_right = 10 * 0.25 / 0.9375
        self.assertAlmostEqual(e["y2"][0, 0],
                               0.5 * (y_left + y_right),
                               places=10)
        self.assertAlmostEqual(e["y3"][0, 0], 5.0, places=10)

    def test_d6_writefis_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            cwd = os.getcwd()
            os.chdir(tmp)
            try:
                e = env(
                    "f=mamfis('NumInputs',1,'NumOutputs',1);"
                    "writeFIS(f,'mymam');g=readfis('mymam');"
                    "c=class(g);n=g.Name;"
                    "s=sugfistype2('NumInputs',1,'NumOutputs',1);"
                    "writeFIS(s,'mysug');h=readfis('mysug');"
                    "c2=class(h);n2=h.Name;nr=numel(h.Rules);")
                self.assertTrue(os.path.isfile("mymam.fis"))
                self.assertTrue(os.path.isfile("mysug.fis"))
            finally:
                os.chdir(cwd)
        self.assertEqual((e["c"], e["n"]), ("mamfis", "mymam"))
        self.assertEqual((e["c2"], e["n2"], e["nr"][0, 0]),
                         ("sugfistype2", "mysug", 3))

    def test_invalid_inputs_error(self):
        for src in ("r=fisrule([0 1 1 1],1);",
                    "r=fisrule([1 1 2 1],1);",
                    "r=fisrule([1 1 1 3],1);",
                    "f=convertToType1(mamfis());",
                    "f=convertToType2(mamfistype2());",
                    "mf=fismftype2('gaussmf',[1 0],'LowerLag',"
                    "[0.1 0.2]);",
                    "v=addMF(addMF(fisvar([0 1]),'trimf',"
                    "[0 0 1]),'trimf',[0 1 1],'LowerScale',0.5);",
                    "writeFIS(mamfis());",
                    "f=sugfistype2('MFType','trapmf');"):
            with self.assertRaises(Exception, msg=src):
                env(src)

    @unittest.expectedFailure
    def test_pin_readfis_capitalised(self):
        # D6 remainder: readFIS is not in the MathWorks
        # documentation (only readfis), so it is not built
        e = env("a=exist('readFIS');")
        self.assertEqual(e["a"][0, 0], 5)

    @unittest.expectedFailure
    def test_pin_mamfistype2_lower_defaults(self):
        # pre-existing remainder from step 413: mamfistype2
        # input MFs carry LowerScale 0.8 / LowerLag 0.1, not
        # the documented fismftype2 defaults 1 / 0.2
        e = env("f=mamfistype2('NumInputs',1,'NumOutputs',1);"
                "ls=f.Inputs(1).MembershipFunctions(1)"
                ".LowerScale;")
        self.assertEqual(e["ls"][0, 0], 1.0)


if __name__ == "__main__":
    unittest.main()
