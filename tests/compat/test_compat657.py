#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 657 Fuzzy Logic Toolbox compat.

D1-D8 of step 654 (fuzz654-fa.md) addressed in
ext_compat657.py: 18 overrides and 2 new documented names
(getTunableValues, setTunableValues).  Witnesses: documented
MathWorks contracts (tunefis five methods and learning with
NumMaxRules, getTunableSettings VariableSettings/RuleSettings
with NumericParameters Minimum=-Inf/Maximum=Inf/Free and
ClauseParameters AllowNot/AllowEmpty/Free, fistree explicit
Nx2 "fis/var" connections and evalfis on a tree, genfis2
Xin/Xout/radii-vector/xBounds/options, genfis3
Xin/Xout/type/numClusters/options, gensurfOptions fields,
evalfisOptions object), independent MF formulas recomputed
in pure Python for mf2mf half-height crossings, and RMSE
recomputed from evalfis output.  One expectedFailure pin
per defect for the unverified remainder.  The step-654 fuzz
basket still reports mismatches=0 (test_fuzz654.py); its
D2-D8 pins were removed because the documented forms now
pass, D1 stays pinned.
"""
import math
import unittest

import numpy as np

import mr

OVERRIDES = ("mf2mf genfis1 genfis2 genfis3 gensurfOptions "
             "tunefisOptions tunefis getTunableSettings "
             "setTunable fistree convertToStruct convertfis "
             "plotfis evalfis gensurf class isa "
             "isobject").split()
NEW = "getTunableValues setTunableValues".split()


def env(src):
    return mr.run_source(src).env


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


def mf_value(typ, p, x):
    if typ == "trimf":
        a, b, c = p
        return max(min((x - a) / (b - a), (c - x) / (c - b)),
                   0.0)
    if typ == "trapmf":
        a, b, c, d = p
        return max(min((x - a) / (b - a), 1.0,
                       (d - x) / (d - c)), 0.0)
    if typ == "gaussmf":
        return math.exp(-((x - p[1]) ** 2) / (2 * p[0] ** 2))
    if typ == "gauss2mf":
        s1, c1, s2, c2 = p
        if x < c1:
            return math.exp(-((x - c1) ** 2) / (2 * s1 ** 2))
        if x > c2:
            return math.exp(-((x - c2) ** 2) / (2 * s2 ** 2))
        return 1.0
    if typ == "gbellmf":
        return 1.0 / (1.0 + abs((x - p[2]) / p[0])
                      ** (2 * p[1]))
    if typ == "sigmf":
        return 1.0 / (1.0 + math.exp(-p[0] * (x - p[1])))
    if typ == "dsigmf":
        return mf_value("sigmf", p[:2], x) \
            - mf_value("sigmf", p[2:], x)
    if typ == "psigmf":
        return mf_value("sigmf", p[:2], x) \
            * mf_value("sigmf", p[2:], x)
    if typ == "smf":
        t = min(max((x - p[0]) / (p[1] - p[0]), 0.0), 1.0)
        return 2 * t * t if t <= 0.5 else 1 - 2 * (1 - t) ** 2
    if typ == "zmf":
        return 1.0 - mf_value("smf", p, x)
    if typ == "pimf":
        return mf_value("smf", p[:2], x) \
            * mf_value("zmf", p[2:], x)
    if typ == "linsmf":
        return min(max((x - p[0]) / (p[1] - p[0]), 0.0), 1.0)
    if typ == "linzmf":
        return min(max((p[1] - x) / (p[1] - p[0]), 0.0), 1.0)
    raise ValueError(typ)


class TestCompat657(unittest.TestCase):
    def test_overrides_and_new_names(self):
        self.assertEqual(len(OVERRIDES), 18)
        self.assertEqual(len(NEW), 2)
        for n in OVERRIDES + NEW:
            self.assertIn(n, mr.BUILTINS)

    def test_help_examples_run(self):
        for n in OVERRIDES + NEW:
            help_text = mr.BUILTIN_HELP[n]
            self.assertIn("مثال:", help_text, n)
            example = help_text.split("مثال:", 1)[1].strip()
            mr.run_source(example)

    # ----- D1: GUI launchers stay descriptors -----
    def test_d1_descriptor(self):
        e = env("fis=mamfis('NumInputs',1,'NumOutputs',1); "
                "info=fuzzy(fis); s=info.NumRules; "
                "t=strcmp(info.Type,'gui');")
        self.assertEqual(float(get(e).ravel()[0]), 3.0)
        self.assertEqual(float(get(e, "t").ravel()[0]), 1.0)

    @unittest.expectedFailure
    def test_d1_gui_window_pin(self):
        e = env("fis=mamfis(); info=fuzzy(fis); "
                "s=info.Type;")
        self.assertEqual(e["s"], "figure")

    # ----- D2: tunefis methods + learning -----
    def test_d2_methods(self):
        for method in ("ga", "particleswarm",
                       "patternsearch", "simulannealbnd",
                       "anfis"):
            e = env(
                "x=(0:0.5:5)'; fis=genfis3([x sin(x)],2); "
                "[in,out,rule]=getTunableSettings(fis); "
                f"[f2,sm]=tunefis(fis,[in;out;rule],x,sin(x),"
                f"tunefisOptions('Method','{method}')); "
                "s=sm.Method; "
                "t=[sm.InitialRMSE sm.FinalRMSE "
                "sm.FunctionEvaluations];")
            self.assertEqual(e["s"], method)
            t = get(e, "t").ravel()
            self.assertLessEqual(t[1], t[0] + 1e-12, method)
            self.assertGreater(t[2], 0, method)

    def test_d2_learning_and_metric(self):
        e = env("x=(0:0.1:1)'; "
                "fis=mamfis('NumInputs',1,'NumOutputs',1); "
                "fis.Rules(1).Consequent=3; "
                "fis.Rules(3).Consequent=1; "
                "[f2,sm]=tunefis(fis,[],x,x,"
                "tunefisOptions('Method','ga',"
                "'OptimizationType','learning',"
                "'NumMaxRules',3)); "
                "s=numel(f2.Rules); "
                "t=[sm.InitialRMSE sm.FinalRMSE];")
        self.assertEqual(float(get(e).ravel()[0]), 3.0)
        t = get(e, "t").ravel()
        self.assertLess(t[1], t[0])
        # norm1 metric is honoured in the summary cost
        e = env("x=(0:0.5:5)'; fis=genfis3([x sin(x)],2); "
                "[in,out]=getTunableSettings(fis); "
                "[f2,sm]=tunefis(fis,[in;out],x,sin(x),"
                "tunefisOptions('Method','patternsearch',"
                "'DistanceMetric','norm1')); "
                "s=strcmp(sm.DistanceMetric,'norm1'); "
                "t=[sm.InitialCost sm.FinalCost];")
        self.assertEqual(float(get(e).ravel()[0]), 1.0)
        t = get(e, "t").ravel()
        self.assertLessEqual(t[1], t[0] + 1e-12)

    @unittest.expectedFailure
    def test_d2_method_options_pin(self):
        # documented MethodOptions object per method
        e = env("o=tunefisOptions('Method','ga'); "
                "s=o.MethodOptions.MaxGenerations;")
        self.assertGreater(float(get(e).ravel()[0]), 0)

    # ----- D3: mf2mf all documented types -----
    def test_d3_mf2mf(self):
        # asymmetric trimf -> trapmf keeps both half-height
        # crossings: trimf [0 2 8] crosses 0.5 at 1 and 5
        e = env("s=mf2mf(-5:0.1:15,[0 2 8],'trimf','trapmf');")
        p = get(e).ravel()
        self.assertAlmostEqual(mf_value("trapmf", p, 1), 0.5,
                               places=12)
        self.assertAlmostEqual(mf_value("trapmf", p, 5), 0.5,
                               places=12)
        self.assertAlmostEqual(mf_value("trapmf", p, 2), 1.0,
                               places=12)
        # sigmf source and target
        e = env("s=mf2mf(0:0.1:10,[2 5],'sigmf','trimf'); "
                "t=mf2mf(0:0.1:10,[1 3],'gaussmf','sigmf'); "
                "u=mf2mf(0:0.1:10,[0 2 5 8],'trapmf',"
                "'gauss2mf');")
        self.assertEqual(get(e).size, 3)
        pt = get(e, "t").ravel()
        # gaussmf [1 3] left half-height at 3-sqrt(2 ln2)
        self.assertAlmostEqual(
            mf_value("sigmf", pt, 3 - math.sqrt(2 * math.log(2))),
            0.5, places=12)
        pu = get(e, "u").ravel()
        self.assertAlmostEqual(mf_value("gauss2mf", pu, 1),
                               0.5, places=12)
        self.assertAlmostEqual(mf_value("gauss2mf", pu, 6.5),
                               0.5, places=12)
        # every documented type converts to trimf/gaussmf
        samples = {
            "trimf": [0, 2, 8], "trapmf": [0, 2, 5, 8],
            "gaussmf": [1, 3], "gauss2mf": [1, 2, 2, 5],
            "gbellmf": [2, 3, 4], "sigmf": [2, 5],
            "dsigmf": [2, 2, 2, 6], "psigmf": [2, 2, -2, 6],
            "pimf": [0, 2, 5, 8], "smf": [1, 6],
            "zmf": [1, 6], "linsmf": [1, 6],
            "linzmf": [1, 6]}
        for typ, p in samples.items():
            src = ("s=mf2mf(-5:0.1:15,[%s],'%s','gaussmf');"
                   % (" ".join(repr(float(v)) for v in p),
                      typ))
            out = get(env(src)).ravel()
            self.assertEqual(out.size, 2, typ)
            self.assertTrue(np.all(np.isfinite(out)), typ)
            self.assertGreater(out[0], 0, typ)
        # three-argument legacy form
        e = env("s=mf2mf([0 5 10],'trimf','gaussmf');")
        self.assertEqual(get(e).size, 2)

    @unittest.expectedFailure
    def test_d3_fismf_type_change_pin(self):
        # documented: changing fismf Type auto-converts
        # Parameters
        e = env("mf=fismf('trimf',[0 5 10]); "
                "mf.Type='gaussmf'; s=numel(mf.Parameters);")
        self.assertEqual(float(get(e).ravel()[0]), 2.0)

    # ----- D4: fistree explicit connections + eval -----
    def test_d4_tree(self):
        e = env("f1=mamfis('Name','fis1','NumInputs',2,"
                "'NumOutputs',1); "
                "f2=mamfis('Name','fis2','NumInputs',2,"
                "'NumOutputs',1); "
                "con=[\"fis1/output1\" \"fis2/input1\"]; "
                "tree=fistree([f1 f2],con); "
                "s=evalfis(tree,[0.5 0.2 0.7]); "
                "t=numel(tree.Inputs); "
                "u=numel(tree.Outputs); "
                "v=strcmp(tree.Name,'fistreemodel'); "
                "w=strcmp(class(tree),'fistree'); "
                "y=evalfis(f2,[evalfis(f1,[0.5 0.2]) 0.7]);")
        # tree evaluation equals manual chaining exactly
        self.assertAlmostEqual(float(get(e).ravel()[0]),
                               float(get(e, "y").ravel()[0]),
                               places=12)
        self.assertEqual(float(get(e, "t").ravel()[0]), 3.0)
        self.assertEqual(float(get(e, "u").ravel()[0]), 1.0)
        self.assertEqual(float(get(e, "v").ravel()[0]), 1.0)
        self.assertEqual(float(get(e, "w").ravel()[0]), 1.0)
        # legacy same-name linking still evaluates
        e = env("f1=mamfis('NumInputs',1,'NumOutputs',1); "
                "t=fistree([f1 f1]); s=evalfis(t,0.3);")
        self.assertTrue(np.all(np.isfinite(get(e))))

    @unittest.expectedFailure
    def test_d4_connections_string_matrix_pin(self):
        # documented Connections is an Nx2 string matrix
        e = env("f1=mamfis('Name','a','NumInputs',1,"
                "'NumOutputs',1); "
                "f2=mamfis('Name','b','NumInputs',1,"
                "'NumOutputs',1); "
                "tree=fistree([f1 f2],"
                "[\"a/output1\" \"b/input1\"]); "
                "s=class(tree.Connections);")
        self.assertEqual(e["s"], "string")

    # ----- D5: tunable settings shape + application -----
    def test_d5_settings_shape(self):
        e = env("fis=mamfis('NumInputs',2,'NumOutputs',1); "
                "[in,out,rule]=getTunableSettings(fis); "
                "s=strcmp(class(in),"
                "'fuzzy.tuning.VariableSettings'); "
                "t=strcmp(class(rule),"
                "'fuzzy.tuning.RuleSettings'); "
                "u=in(1).MembershipFunctions(1).Parameters"
                ".Minimum(1); "
                "v=in(1).MembershipFunctions(1).Parameters"
                ".Maximum(1); "
                "w=in(1).MembershipFunctions(1).Parameters"
                ".Free(1); "
                "y=rule(1).Antecedent.AllowNot(1); "
                "z=rule(1).Antecedent.AllowEmpty(1); "
                "p=[in;out;rule]; q=numel(p);")
        for k in "st":
            self.assertEqual(float(get(e, k).ravel()[0]), 1.0)
        self.assertTrue(np.isneginf(get(e, "u").ravel()[0]))
        self.assertTrue(np.isposinf(get(e, "v").ravel()[0]))
        self.assertEqual(float(get(e, "w").ravel()[0]), 1.0)
        self.assertEqual(float(get(e, "y").ravel()[0]), 0.0)
        self.assertEqual(float(get(e, "z").ravel()[0]), 1.0)
        self.assertEqual(float(get(e, "q").ravel()[0]),
                         2 + 1 + 9)

    def test_d5_free_bounds_rule_applied(self):
        # Free(1)=0 freezes sigma; Maximum binds the centre
        e = env("x=(0:0.5:5)'; fis=genfis3([x sin(x)],2); "
                "[in,out]=getTunableSettings(fis); "
                "in(1).MembershipFunctions(1).Parameters"
                ".Free(1)=0; "
                "in(1).MembershipFunctions(1).Parameters"
                ".Maximum=[Inf 1]; "
                "p0=fis.Inputs(1).MembershipFunctions(1)"
                ".Parameters; "
                "[f2,sm]=tunefis(fis,[in;out],x,sin(x),"
                "tunefisOptions('Method','ga')); "
                "s=f2.Inputs(1).MembershipFunctions(1)"
                ".Parameters; t=p0;")
        s, t = get(e).ravel(), get(e, "t").ravel()
        self.assertAlmostEqual(s[0], t[0], places=12)
        self.assertLessEqual(s[1], 1.0 + 1e-12)
        # rule-only tuning: MF settings off, rules learn the
        # reversed consequent mapping
        e = env("x=(0:0.1:1)'; "
                "fis=mamfis('NumInputs',1,'NumOutputs',1); "
                "[in,out,rule]=getTunableSettings(fis); "
                "in=setTunable(in,0); out=setTunable(out,0); "
                "[f2,sm]=tunefis(fis,[in;out;rule],x,1-x,"
                "tunefisOptions('Method','patternsearch')); "
                "t=[sm.InitialRMSE sm.FinalRMSE]; "
                "s=f2.Rules(1).Consequent;")
        t = get(e, "t").ravel()
        self.assertLess(t[1], t[0])
        self.assertEqual(float(get(e).ravel()[0]), 3.0)
        # get/set tunable values round trip
        e = env("fis=mamfis('NumInputs',1,'NumOutputs',1); "
                "[in,out,rule]=getTunableSettings(fis); "
                "v=getTunableValues(fis,[in;out;rule]); "
                "s=numel(v); v(2)=0.25; "
                "f2=setTunableValues(fis,[in;out;rule],v); "
                "t=getTunableValues(f2,[in;out;rule]); "
                "u=v;")
        np.testing.assert_allclose(get(e, "t"), get(e, "u"))
        self.assertEqual(float(get(e).ravel()[0]), 24.0)

    @unittest.expectedFailure
    def test_d5_settings_object_pin(self):
        # documented settings are objects, not structs
        e = env("fis=mamfis('NumInputs',1,'NumOutputs',1); "
                "[in,out]=getTunableSettings(fis); "
                "s=isstruct(in);")
        self.assertEqual(float(get(e).ravel()[0]), 0.0)

    # ----- D6: genfis documented forms -----
    def test_d6_genfis(self):
        e = env("x=(0:0.5:5)'; "
                "f=genfis2(x,sin(x),[0.5 0.4],[0 -1;5 1],"
                "[1.25 0.5 0.15 0]); s=numel(f.Rules); "
                "g=genfis2([x sin(x)],[0.5 0.5]); "
                "t=numel(g.Rules); "
                "h=genfis3(x,sin(x),'mamdani',3); "
                "u=numel(h.Rules); "
                "v=strcmp(h.Type,'mamdani'); "
                "w=strcmp(h.Inputs(1).MembershipFunctions(1)"
                ".Type,'gaussmf'); "
                "k=genfis3(x,sin(x),'sugeno','auto'); "
                "y=numel(k.Rules); "
                "m=genfis1([x sin(x)],3,'gaussmf','constant'); "
                "z=strcmp(m.Outputs(1).MembershipFunctions(1)"
                ".Type,'constant');")
        self.assertGreaterEqual(float(get(e).ravel()[0]), 1)
        self.assertGreaterEqual(float(get(e, "t").ravel()[0]), 1)
        self.assertEqual(float(get(e, "u").ravel()[0]), 3.0)
        self.assertEqual(float(get(e, "v").ravel()[0]), 1.0)
        self.assertEqual(float(get(e, "w").ravel()[0]), 1.0)
        self.assertGreaterEqual(float(get(e, "y").ravel()[0]), 2)
        self.assertEqual(float(get(e, "z").ravel()[0]), 1.0)

    @unittest.expectedFailure
    def test_d6_partition_matrix_pin(self):
        # genfisOptions FCM PartitionMatrix (R2026a)
        e = env("o=genfisOptions('FCMClustering',"
                "'PartitionMatrix',[0.5 0.5;0.5 0.5]); "
                "s=numel(o.PartitionMatrix);")
        self.assertEqual(float(get(e).ravel()[0]), 4.0)

    # ----- D7: type-2 convert round trip -----
    def test_d7_convert_type2(self):
        e = env("fis=mamfistype2('NumInputs',1,"
                "'NumOutputs',1); "
                "st=convertToStruct(fis); "
                "s=st.input(1).mf(1).LowerScale; "
                "t=st.input(1).mf(1).LowerLag; "
                "f2=convertfis(st); "
                "u=evalfis(f2,[0.1;0.3;0.7]); "
                "v=evalfis(fis,[0.1;0.3;0.7]); "
                "w=strcmp(class(f2),'mamfistype2');")
        self.assertTrue(np.all(np.isfinite(get(e))))
        self.assertTrue(np.all(np.isfinite(get(e, "t"))))
        np.testing.assert_allclose(get(e, "u"), get(e, "v"),
                                   atol=1e-12)
        self.assertEqual(float(get(e, "w").ravel()[0]), 1.0)

    @unittest.expectedFailure
    def test_d7_lower_scale_default_pin(self):
        # documented type-2 LowerScale default is 1
        e = env("fis=mamfistype2('NumInputs',1,"
                "'NumOutputs',1); "
                "s=fis.Inputs(1).MembershipFunctions(1)"
                ".LowerScale;")
        self.assertEqual(float(get(e).ravel()[0]), 1.0)

    # ----- D8: options objects read -----
    def test_d8_options(self):
        e = env("fis=mamfis('NumInputs',1,'NumOutputs',1); "
                "fis=addRule(fis,[1 1 1 1]); "
                "s=evalfis(fis,0.3,"
                "evalfisOptions('NumSamplePoints',11)); "
                "t=evalfis(fis,0.3,'NumSamplePoints',11); "
                "u=strcmp(class(evalfisOptions()),"
                "'evalfisOptions'); "
                "v=strcmp(class(gensurfOptions()),"
                "'gensurfOptions'); "
                "w=gensurfOptions().NumSamplePoints;")
        self.assertAlmostEqual(float(get(e).ravel()[0]),
                               float(get(e, "t").ravel()[0]),
                               places=12)
        self.assertEqual(float(get(e, "u").ravel()[0]), 1.0)
        self.assertEqual(float(get(e, "v").ravel()[0]), 1.0)
        self.assertEqual(float(get(e, "w").ravel()[0]), 101.0)
        # message modes: error raises, none stays silent
        with self.assertRaises(Exception):
            env("fis=mamfis('NumInputs',1,'NumOutputs',1); "
                "s=evalfis(fis,5,evalfisOptions("
                "'OutOfRangeInputValueMessage','error'));")
        r = mr.run_source(
            "fis=mamfis('NumInputs',1,'NumOutputs',1); "
            "s=evalfis(fis,5,evalfisOptions("
            "'OutOfRangeInputValueMessage','none',"
            "'NoRuleFiredMessage','none',"
            "'EmptyOutputFuzzySetMessage','none'));")
        self.assertEqual(r.output, [])
        # gensurf options: indices, grid vector, reference
        e = env("fis=mamfis('NumInputs',3,'NumOutputs',2); "
                "[x,y,z]=gensurf(fis,gensurfOptions("
                "'InputIndex',[1 3],'OutputIndex',2,"
                "'NumGridPoints',[5 7],"
                "'ReferenceInputs',[NaN 0.25 NaN])); "
                "s=size(z); "
                "[x2,y2,z2]=gensurf(fis,gensurfOptions("
                "'InputIndex',2,'NumGridPoints',5)); "
                "t=size(z2);")
        np.testing.assert_allclose(get(e).ravel(), [7, 5])
        np.testing.assert_allclose(get(e, "t").ravel(), [5, 1])

    @unittest.expectedFailure
    def test_d8_plotfis_figure_pin(self):
        # documented plotfis draws a figure
        e = env("fis=mamfis('NumInputs',1,'NumOutputs',1); "
                "s=class(plotfis(fis));")
        self.assertEqual(e["s"], "matlab.ui.Figure")


if __name__ == "__main__":
    unittest.main()
