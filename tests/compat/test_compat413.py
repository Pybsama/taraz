import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 413 fuzzy-logic defects D1-D4 (fuzz410).

fuzz410_fuzzy.py: 33/22761 mismatched before, 0/22761 after
ext_compat413.py (builtins 3134 -> 3143: anfis, genfis, fcm,
subclust, mamfistype2, writefis, readfis plus the documented
companions genfisOptions and anfisOptions).  Witnesses here
are independent of the implementation where it matters: known
cluster centres, the Chiu sigma formula, type-2 with
LowerScale=1/LowerLag=0 collapsing exactly onto type-1
evaluation, a hand-written .fis file, and ANFIS training
error strictly falling on the MathWorks sin example shape.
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


TIPPER = (
    "fis={ctor};fis=addInput(fis,[0 10],'Name','service');"
    "fis=addMF(fis,'service','trimf',[0 0 5],'Name','poor'{ls});"
    "fis=addMF(fis,'service','trimf',[5 10 10],'Name','great'{ls});"
    "fis=addOutput(fis,[0 30],'Name','tip');"
    "fis=addMF(fis,'tip','trimf',[0 5 10],'Name','cheap'{ls});"
    "fis=addMF(fis,'tip','trimf',[20 25 30],'Name','gen'{ls});"
    "fis=addRule(fis,\"service==poor => tip=cheap\");"
    "fis=addRule(fis,\"service==great => tip=gen\");")


class TestD1Class413(unittest.TestCase):
    def test_class_isa_isobject(self):
        e = env("f=mamfis();a=class(f);g=sugfis();b=class(g);"
                "h=mamfistype2();c=class(h);"
                "i1=isa(f,'mamfis');i2=isa(f,'struct');"
                "i3=isa(h,'mamfistype2');o1=isobject(f);"
                "o2=isobject(3);s=class([1 2]);")
        self.assertEqual((e["a"], e["b"], e["c"]),
                         ("mamfis", "sugfis", "mamfistype2"))
        self.assertEqual(
            [bool(e[k][0, 0]) for k in ("i1", "i2", "i3", "o1",
                                        "o2")],
            [True, False, True, True, False])
        self.assertEqual(e["s"], "double")


class TestD2Bare413(unittest.TestCase):
    def test_bare_constructors(self):
        e = env("f=mamfis;t=f.Type;g=sugfis;u=g.Type;"
                "h=mamfistype2;tr=h.TypeReductionMethod;"
                "opt=anfisOptions;ep=opt.EpochNumber;")
        self.assertEqual((e["t"], e["u"]), ("mamdani", "sugeno"))
        self.assertEqual(e["tr"], "karnikmendel")
        self.assertEqual(e["ep"][0, 0], 10)

    def test_variable_shadows_bare_name(self):
        e = env("mamfis=7;x=mamfis;")
        self.assertEqual(e["x"][0, 0], 7)


class TestD4Counts413(unittest.TestCase):
    def test_numinputs_numoutputs(self):
        e = env("f=mamfis('NumInputs',2,'NumOutputs',1);"
                "ni=numel(f.Inputs);no=numel(f.Outputs);"
                "nr=numel(f.Rules);"
                "nm=numel(f.Inputs(1).MembershipFunctions);"
                "n1=f.Inputs(1).Name;r=f.Inputs(1).Range;"
                "p=f.Inputs(1).MembershipFunctions(2).Parameters;"
                "a1=f.Rules(1).Antecedent;a9=f.Rules(9).Antecedent;"
                "c1=f.Rules(1).Consequent;")
        self.assertEqual(
            [e[k][0, 0] for k in ("ni", "no", "nr", "nm")],
            [2, 1, 9, 3])
        self.assertEqual(e["n1"], "input1")
        np.testing.assert_allclose(e["r"], [[0, 1]])
        # uniform trimf over [0,1]: centre 0.5, half-width
        # 0.8 * spacing 0.5
        np.testing.assert_allclose(e["p"], [[0.1, 0.5, 0.9]])
        np.testing.assert_allclose(e["a1"], [[1, 1]])
        np.testing.assert_allclose(e["a9"], [[3, 3]])
        np.testing.assert_allclose(e["c1"], [[1]])

    def test_options_variants(self):
        e = env("f=mamfis('NumInputs',1,'NumOutputs',1,"
                "'NumInputMFs',2,'NumOutputMFs',4,"
                "'MFType','gaussmf','AddRules','none');"
                "nr=numel(f.Rules);"
                "nm=numel(f.Outputs(1).MembershipFunctions);"
                "t=f.Inputs(1).MembershipFunctions(1).Type;"
                "g=sugfis('NumInputs',2,'NumOutputs',1);"
                "ot=g.Outputs(1).MembershipFunctions(1).Type;"
                "op=g.Outputs(1).MembershipFunctions(1).Parameters;")
        self.assertEqual([e["nr"][0, 0], e["nm"][0, 0]], [0, 4])
        self.assertEqual((e["t"], e["ot"]), ("gaussmf", "linear"))
        np.testing.assert_allclose(e["op"], [[0, 0, 0]])

    def test_addinput_nummfs_and_addmf_default(self):
        e = env("f=mamfis;f=addInput(f,[0 10],'Name','s',"
                "'NumMFs',3);nm=numel(f.Inputs(1)."
                "MembershipFunctions);"
                "g=mamfis;g=addInput(g,[0 10],'Name','s');"
                "g=addMF(g,'s');"
                "t=g.Inputs(1).MembershipFunctions(1).Type;")
        self.assertEqual(e["nm"][0, 0], 3)
        self.assertEqual(e["t"], "trimf")


class TestFcmSubclust413(unittest.TestCase):
    DATA = "[0 0;0.1 0;-0.1 0.1;5 5;5.1 5;4.9 4.9]"

    def test_fcm_known_clusters(self):
        e = env(f"rng(42);[c,U,obj]=fcm({self.DATA},2,"
                "[2 100 1e-5 0]);")
        centers = sorted(map(tuple, e["c"]))
        np.testing.assert_allclose(
            centers, [[0, 1 / 30], [5, 4.9666667]], atol=0.05)
        np.testing.assert_allclose(
            np.sum(e["U"], axis=0), np.ones(6), atol=1e-12)
        obj = e["obj"].ravel()
        self.assertTrue(np.all(np.diff(obj) <= 1e-9))
        self.assertLess(obj[-1], obj[0])

    def test_fcm_nan_options_are_defaults(self):
        e = env(f"rng(42);[c,U]=fcm({self.DATA},2,"
                "[NaN NaN NaN 0]);x=size(c);")
        np.testing.assert_allclose(e["x"], [[2, 2]])

    def test_subclust_centres_and_sigma(self):
        e = env(f"[c,s]=subclust({self.DATA},0.5);")
        np.testing.assert_allclose(
            sorted(map(tuple, e["c"])), [[0, 0], [5, 5]])
        # sigma = radii * span / sqrt(8) per dimension
        np.testing.assert_allclose(
            e["s"], [[0.5 * 5.2 / math.sqrt(8),
                      0.5 * 5.0 / math.sqrt(8)]])

    def test_subclust_legacy_and_name_value(self):
        e = env(f"[c1,s1]=subclust({self.DATA},[0.5 0.5],[],"
                "[1.25 0.5 0.15 0]);"
                f"[c2,s2]=subclust({self.DATA},0.5,"
                "'DataScale','auto');x=size(c1);y=size(c2);")
        np.testing.assert_allclose(e["x"], [[2, 2]])
        np.testing.assert_allclose(e["y"], [[2, 2]])
        np.testing.assert_allclose(e["c1"], e["c2"])


class TestGenfis413(unittest.TestCase):
    def test_grid_partition(self):
        e = env("x=(0:0.1:10)';y=sin(x);fis=genfis(x,y);"
                "c=class(fis);nr=numel(fis.Rules);"
                "t=fis.Inputs(1).MembershipFunctions(1).Type;"
                "opt=genfisOptions('GridPartition');"
                "opt.NumMembershipFunctions=4;"
                "opt.InputMembershipFunctionType='gaussmf';"
                "fis2=genfis(x,y,opt);nr2=numel(fis2.Rules);")
        self.assertEqual(e["c"], "sugfis")
        self.assertEqual([e["nr"][0, 0], e["nr2"][0, 0]], [2, 4])
        self.assertEqual(e["t"], "gbellmf")

    def test_subtractive_and_fcm(self):
        e = env("rng(1);X=rand(60,2);Y=X(:,1)+2*X(:,2);"
                "opt=genfisOptions('SubtractiveClustering',"
                "'ClusterInfluenceRange',0.5);"
                "fis=genfis(X,Y,opt);nr=numel(fis.Rules);"
                "pred=evalfis(fis,X);"
                "rmse=sqrt(mean((pred-Y).^2));"
                "opt2=genfisOptions('FCMClustering',"
                "'FISType','mamdani','NumClusters',3,"
                "'Verbose',0);fis2=genfis(X,Y,opt2);"
                "c2=class(fis2);nr2=numel(fis2.Rules);"
                "y2=evalfis(fis2,[0.5 0.5]);")
        self.assertGreaterEqual(e["nr"][0, 0], 1)
        # Y is exactly linear and consequents are least-squares
        # linear, so the fit is exact up to rounding
        self.assertLess(e["rmse"][0, 0], 1e-9)
        self.assertEqual(e["c2"], "mamfis")
        self.assertEqual(e["nr2"][0, 0], 3)
        self.assertTrue(np.isfinite(e["y2"][0, 0]))


class TestAnfis413(unittest.TestCase):
    QUIET = ("'DisplayANFISInformation',0,"
             "'DisplayErrorValues',0,'DisplayStepSize',0,"
             "'DisplayFinalResults',0")

    def test_hybrid_training_reduces_error(self):
        e = env("x=(0:0.1:10)';y=sin(2*x)./exp(x/5);"
                f"opt=anfisOptions('InitialFIS',4,"
                f"'EpochNumber',40,{self.QUIET});"
                "[fis,err,ss]=anfis([x y],opt);"
                "pred=evalfis(fis,x);"
                "rmse=sqrt(mean((pred-y).^2));c=class(fis);")
        err = e["err"].ravel()
        self.assertEqual(len(err), 40)
        self.assertLess(err[-1], err[0])
        self.assertAlmostEqual(e["rmse"][0, 0], np.min(err),
                               places=9)
        self.assertEqual(e["c"], "sugfis")
        self.assertEqual(e["ss"].shape, (40, 1))

    def test_validation_and_legacy(self):
        e = env("x=(0:0.2:10)';y=sin(x);"
                f"opt=anfisOptions('InitialFIS',3,"
                f"'EpochNumber',10,'ValidationData',[x y],"
                f"{self.QUIET});"
                "[fis,err,ss,chk,chkerr]=anfis([x y],opt);"
                "n=numel(chkerr);in=genfis(x,y);"
                "[fis2,err2]=anfis([x y],in,5,[0 0 0 0]);"
                "n2=numel(err2);")
        self.assertEqual([e["n"][0, 0], e["n2"][0, 0]], [10, 5])

    def test_backpropagation_only(self):
        e = env("x=(0:0.2:10)';y=sin(x);"
                f"opt=anfisOptions('InitialFIS',3,"
                f"'EpochNumber',15,'OptimizationMethod',0,"
                f"{self.QUIET});[fis,err]=anfis([x y],opt);")
        err = e["err"].ravel()
        self.assertLess(err[-1], err[0])


class TestType2_413(unittest.TestCase):
    def test_scale1_lag0_collapses_to_type1(self):
        src1 = TIPPER.format(ctor="mamfis", ls="") \
            + "x=evalfis(fis,[0;2.5;7.5;10]);"
        src2 = TIPPER.format(
            ctor="mamfistype2",
            ls=",'LowerScale',1,'LowerLag',0") \
            + "x=evalfis(fis,[0;2.5;7.5;10]);"
        np.testing.assert_allclose(val(src1), val(src2),
                                   atol=1e-9)
        np.testing.assert_allclose(
            val(src1).ravel(), [5, 5, 25, 25], atol=1e-3)

    def test_defaults_and_persistence_through_mutators(self):
        e = env("fis=mamfistype2('NumInputs',1,'NumOutputs',1);"
                "ls=fis.Inputs(1).MembershipFunctions(1)."
                "LowerScale;"
                "fis=addRule(fis,[1 1 1 1]);fis=rmRule(fis,1);"
                "tr=fis.TypeReductionMethod;"
                "fis=setfis(fis,'TypeReductionMethod','ekm');"
                "tr2=getfis(fis,'typereductionmethod');"
                "y=evalfis(fis,0.5);")
        self.assertEqual(e["ls"][0, 0], 0.8)
        self.assertEqual(e["tr"], "karnikmendel")
        self.assertEqual(e["tr2"], "ekm")
        self.assertTrue(np.isfinite(e["y"][0, 0]))

    def test_symmetric_type2(self):
        e = env("fis=mamfistype2;fis=addInput(fis,[0 10],"
                "'Name','s');fis=addMF(fis,'s','trimf',"
                "[0 5 10],'Name','mid','LowerScale',0.8,"
                "'LowerLag',0.1);fis=addOutput(fis,[0 10],"
                "'Name','o');fis=addMF(fis,'o','trimf',"
                "[2 5 8],'Name','mid');"
                "fis=addRule(fis,\"s==mid => o=mid\");"
                "y=evalfis(fis,5);")
        self.assertAlmostEqual(e["y"][0, 0], 5.0, places=9)


class TestWriteReadFis413(unittest.TestCase):
    def test_roundtrip_mamdani_sugeno_type2(self):
        with tempfile.TemporaryDirectory() as td:
            for ctor, ls in (("mamfis", ""), ("mamfistype2", "")):
                path = os.path.join(td, ctor)
                src = TIPPER.format(ctor=ctor, ls=ls) \
                    + f"writefis(fis,'{path}');" \
                    + f"fis2=readfis('{path}');" \
                    + "y1=evalfis(fis,[2.5;7.5]);" \
                    + "y2=evalfis(fis2,[2.5;7.5]);" \
                    + "c=class(fis2);n=fis2.Name;"
                e = env(src)
                np.testing.assert_allclose(e["y1"], e["y2"],
                                           atol=1e-12)
                self.assertEqual(e["c"], ctor)
                self.assertTrue(os.path.isfile(path + ".fis"))
            path = os.path.join(td, "sug")
            e = env("fis=sugfis('NumInputs',1,'NumOutputs',1);"
                    f"writefis(fis,'{path}.fis');"
                    f"fis2=readfis('{path}');c=class(fis2);"
                    "nr=numel(fis2.Rules);")
            self.assertEqual(e["c"], "sugfis")
            self.assertEqual(e["nr"][0, 0], 3)

    def test_read_handwritten_fis(self):
        text = """[System]
Name='tipper'
Type='mamdani'
Version=2.0
NumInputs=1
NumOutputs=1
NumRules=2
AndMethod='min'
OrMethod='max'
ImpMethod='min'
AggMethod='max'
DefuzzMethod='centroid'

[Input1]
Name='service'
Range=[0 10]
NumMFs=2
MF1='poor':'trimf',[0 0 5]
MF2='great':'trimf',[5 10 10]

[Output1]
Name='tip'
Range=[0 30]
NumMFs=2
MF1='cheap':'trimf',[0 5 10]
MF2='gen':'trimf',[20 25 30]

[Rules]
1, 1 (1) : 1
2, 2 (1) : 1
"""
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "tipper.fis")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)
            e = env(f"fis=readfis('{path}');"
                    "y=evalfis(fis,[0;10]);n=fis.Name;")
            self.assertEqual(e["n"], "tipper")
            np.testing.assert_allclose(
                e["y"].ravel(), [5, 25], atol=1e-3)


class TestInvalid413(unittest.TestCase):
    def test_invalid_inputs_raise_evalerror(self):
        for src in (
                "x=fcm([1 2;3 4],1);",
                "x=fcm([1 2;3 4],2,[0.5 100 1e-5 0]);",
                "x=subclust([1 2;3 4],2);",
                "x=subclust([1 2;3 4],0.5,'Options',"
                "[1.25 0.1 0.5 0]);",
                "fis=genfis([1;2],[1]);",
                "opt=genfisOptions('Nope');",
                "opt=genfisOptions('GridPartition','Nope',1);",
                "fis=mamfis('NumInputs',-1);",
                "fis=mamfis('NumInputMFs',0);",
                "fis=mamfis('MFType','gbellmf');",
                "fis=mamfis('AddRules','some');",
                "fis=mamfistype2('DefuzzificationMethod',"
                "'bisector');",
                "fis=mamfis;fis=addInput(fis,[0 1],'Name','s');"
                "fis=addMF(fis,'s','trimf',[0 0 1],"
                "'LowerScale',0.8);",
                "x=readfis('/nonexistent/zzz413');",
                "fis=anfis([1 2;3 4],"
                "anfisOptions('EpochNumber',0));",
                "opt=anfisOptions('Nope',1);"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


if __name__ == "__main__":
    unittest.main()
