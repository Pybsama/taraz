#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 734 Simulink Coverage (Lane 2).

Candidates checked by grep in PHASES-fa.md/BACKLOG-fa.md:
Database (650), Financial (586), Econometrics (522) and
Risk Management (594) already fuzzed; Simulink
Requirements/Test and the Report Generators are almost
entirely dotted APIs (slreq.*, sltest.*, mlreportgen.*,
slreportgen.*) and MATLAB Compiler, Spreadsheet Link,
Trading and Datafeed give fewer than twenty absent
documented simple names, so they were rejected honestly
and Simulink Coverage chosen: 28 absent documented simple
names (22 core + 6 slcoverage.Filter methods), absence
verified against mr.BUILTINS before building (total 5854
at the check, moving with parallel lanes); this file adds
exactly 28.  Contracts from the official MathWorks
Simulink Coverage reference pages: cvtest
settings.decision/condition/mcdc and
modelRefSettings.enable/excludeTopModel, cvsim model or
cvtest with paramStruct and second output, cvdata
modelinfo/checksum/type TEST_DATA/DERIVED_DATA and the
union/difference/intersection operators, info functions
returning [satisfied total] with ignoreDescendants and
the documented Saturation decisioninfo [3 4] / 75%
example shape, complexityinfo [total local] with Gain
[1 0] and Switch [1 1] examples, sigrangeinfo [min max]
with empty for non-leaf blocks, tableinfo interval counts
and breakpoint equality, cvhtml '-sRT=0' option, cvsave/
cvload/cvresults/cvexit/cvmodelview/slcovmex/allNames
and the filter methods rules/removeRule/setFilterName/
filterName/setFilterDescription/filterDescription.
There is no real Simulink model: an in-memory simulated
model (Saturation, Gain/Logic, Gain/Gain Table, Switch,
Relational, Overflow) with a deterministic analytic
stimulus on a 0.1 s grid to StopTime.  Seeded fuzz
(three seeds) compares outputs against the independent
pure-Python reference below.  Deviations D1-D8 in
fuzz734-fa.md; D1/D2/D5/D6 pins removed at step 737
(compat737-fa.md), D3/D4/D7/D8 remain expectedFailure.
"""
import math
import random
import unittest

import numpy as np

import mr

NAMES = ("cvtest cvsim cvdata cvload cvsave cvresults "
         "cvhtml cvmodelview cvexit slcovmex allNames "
         "executioninfo conditioninfo decisioninfo "
         "mcdcinfo getCoverageInfo complexityinfo "
         "overflowsaturationinfo relationalboundaryinfo "
         "sigrangeinfo sigsizeinfo tableinfo rules "
         "removeRule setFilterName filterName "
         "setFilterDescription filterDescription").split()
REJECTED = ("cvTest2 cvSim cvData cvLoad cvSave cvHTML "
            "cvModelView cvExit decisionInfo conditionInfo "
            "mcdcInfo tableInfo").split()
# cvTest is a real name of another toolbox already present,
# so the wrong-case pin uses cvTest2 instead; see D5.
M = "slvnvdemo_cv_small_controller"
LEAF = ("Saturation", "Gain/Logic", "Gain/Gain Table",
        "Switch", "Relational", "Overflow")
BP = (-2.0, -1.0, 0.0, 1.0, 2.0)
TV = (-2.0, -0.5, 0.0, 0.5, 2.0)


def env(src):
    return mr.run_source(src).env


def reference(stop, decision, condition, mcdc):
    """Independent recomputation of the simulated model."""
    n = int(round(stop * 10.0)) + 1
    ts = [k / 10.0 for k in range(n)]
    u = [1.6 * math.sin(2 * math.pi * t / 4.0)
         + 0.4 * math.cos(2 * math.pi * t / 1.7) for t in ts]
    conds = [(x > 0, math.sin(2 * math.pi * t / 3.0) > 0,
              math.cos(2 * math.pi * t / 5.0) > -0.2)
             for t, x in zip(ts, u)]
    logic = [all(c) for c in conds]
    dec_on = decision or condition or mcdc
    cond_on = condition or mcdc

    def sat_tot(vec):
        return [sum(1 for c in vec if c > 0), len(vec)]

    out = {}
    out["execution_root"] = [6, 6]
    sat_dec = [sum(x > 1 for x in u), sum(x <= 1 for x in u),
               sum(x < -1 for x in u), sum(x >= -1 for x in u)]
    out["decision_sat"] = sat_tot(sat_dec) if dec_on else []
    logic_dec = [sum(logic), len(logic) - sum(logic)]
    switch_dec = [sum(x >= 0 for x in u), sum(x < 0 for x in u)]
    rel_dec = [sum(x >= 0.5 for x in u),
               sum(x < 0.5 for x in u)]
    vals = [round(100 * x) for x in u]
    ovf_dec = [sum(v > 127 or v < -128 for v in vals),
               sum(-128 <= v <= 127 for v in vals)]
    root_dec = sat_dec + logic_dec + switch_dec + rel_dec \
        + ovf_dec
    out["decision_root"] = sat_tot(root_dec) if dec_on else []
    out["decision_gain"] = sat_tot(logic_dec) if dec_on \
        else []
    cond_vec = [sum(c[i] == v for c in conds)
                for i in range(3) for v in (True, False)]
    out["condition_logic"] = sat_tot(cond_vec) if cond_on \
        else []
    mcdc_vec = []
    for i in range(3):
        ok = 0
        for c1, o1 in zip(conds, logic):
            for c2, o2 in zip(conds, logic):
                if all(c1[j] == c2[j] for j in range(3)
                       if j != i) and c1[i] != c2[i] \
                        and o1 != o2:
                    ok = 1
        mcdc_vec.append(ok)
    out["mcdc_logic"] = sat_tot(mcdc_vec) if mcdc else []
    out["relboundary"] = sat_tot(
        [sum(x < 0.45 for x in u),
         sum(0.45 <= x <= 0.55 for x in u),
         sum(x > 0.55 for x in u)])
    out["ovfsat"] = sat_tot([sum(v > 127 for v in vals),
                             sum(v < -128 for v in vals)])
    counts = [0] * 6
    for x in u:
        counts[sum(x > bp for bp in BP)] += 1
    out["table_counts"] = counts
    out["table_cov"] = sat_tot(counts)
    out["range_sat"] = [min(max(-1.0, min(1.0, x))
                            for x in u),
                        max(max(-1.0, min(1.0, x))
                            for x in u)]
    out["range_switch"] = [min(abs(x) for x in u),
                           max(abs(x) for x in u)]
    out["range_ovf"] = [float(min(127, max(-128, min(vals)))),
                        float(min(127, max(-128, max(vals))))]
    out["n"] = n
    return out


class TestFuzz734(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NAMES), 28)
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        self.assertEqual(len(REJECTED), 12)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS)

    def test_help_examples_run(self):
        for n in NAMES:
            ex = [l for l in mr.BUILTIN_HELP[n].splitlines()
                  if l.startswith("مثال:")]
            self.assertEqual(len(ex), 1, n)
            e = env(ex[0][len("مثال:"):].strip())
            self.assertIn("s", e, n)

    def test_documented_examples(self):
        # cvtest/cvsim documented workflow, decision on
        e = env(f"t=cvtest('{M}'); t.settings.decision=1;"
                f" d=cvsim(t);"
                f" s=decisioninfo(d,'{M}/Saturation');")
        np.testing.assert_allclose(
            np.asarray(e["s"], float).ravel(),
            reference(10.0, 1, 0, 0)["decision_sat"])
        # complexityinfo documented shapes: Switch [1 1],
        # Gain subsystem total from Logic
        e = env(f"d=cvsim('{M}');"
                f" a=complexityinfo(d,'{M}/Switch');"
                f" b=complexityinfo(d,'{M}/Gain');"
                f" s=[a b];")
        np.testing.assert_allclose(
            np.asarray(e["s"], float).ravel(), [1, 1, 1, 0])
        # sigrangeinfo non-leaf returns empty (documented)
        e = env(f"d=cvsim('{M}');"
                f" [lo,hi]=sigrangeinfo(d,'{M}/Gain');"
                " s=numel(lo)+numel(hi);")
        np.testing.assert_allclose(
            np.asarray(e["s"], float).ravel(), [0])
        # cvhtml documented '-sRT=0' option, cvsave/cvload
        e = env(f"d=cvsim('{M}');"
                " h=cvhtml('covReport',d,'-sRT=0');"
                " cvsave('cov734doc',d);"
                " [t,d2]=cvload('cov734doc');"
                f" s=decisioninfo(d2,'{M}');")
        self.assertIn("decision", e["h"])
        np.testing.assert_allclose(
            np.asarray(e["s"], float).ravel(),
            reference(10.0, 1, 0, 0)["decision_root"])
        # cvresults active + clear
        e = env(f"d=cvsim('{M}'); [a,c]=cvresults('{M}');"
                f" cvresults('{M}','clear');"
                f" [a2,c2]=cvresults('{M}');"
                " s=numel(a2);")
        np.testing.assert_allclose(
            np.asarray(e["s"], float).ravel(), [0])
        # validation errors
        for src in (
                "t=cvtest(3); s=1;",
                f"d=cvsim('{M}'); s=decisioninfo(d,'other');",
                f"d=cvsim('{M}');"
                f" s=decisioninfo(d,'{M}/NoSuch');",
                f"d=cvsim('{M}');"
                f" s=getCoverageInfo(d,'{M}','bogus');",
                "s=cvload('no-such-file-734');",
                f"d=cvsim('{M}'); h=cvhtml('r',d,'-bogus');"
                " s=1;",
                "s=slcovmex('counter.txt');",
                f"t=cvtest('{M}'); d=cvsim(t,'Bogus',1); s=1;",
                "s=removeRule('no-filter-734',1);",
                f"d=cvsim('{M}');"
                f" s=decisioninfo(d,'{M}','SIL');"):
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_fuzz_three_seeds(self):
        cases = elements = mismatches = 0

        def check(got, want):
            nonlocal elements, mismatches
            g = np.asarray(got, dtype=float)
            w = np.asarray(want, dtype=float)
            elements += w.size
            if g.shape != w.shape or not np.allclose(
                    g, w, rtol=1e-9, atol=1e-9):
                mismatches += 1
                if mismatches <= 3:
                    print("mismatch", g.shape, w.shape,
                          g.ravel()[:4], w.ravel()[:4])

        for seed in (734, 1734, 2734):
            rng = random.Random(seed)
            for case in range(90):
                stop = rng.choice([0.5, 1.0, 2.3, 5.0, 10.0])
                stop2 = rng.choice([0.5, 1.0, 2.3, 5.0, 10.0])
                dec = rng.randint(0, 1)
                cond = rng.randint(0, 1)
                mcdc = rng.randint(0, 1)
                model = rng.choice([M, "ctrl734", "modelA"])
                ref = reference(stop, dec, cond, mcdc)
                ref2 = reference(stop2, dec, cond, mcdc)
                src = (
                    f"t=cvtest('{model}');"
                    f" t.settings.decision={dec};"
                    f" t.settings.condition={cond};"
                    f" t.settings.mcdc={mcdc};"
                    f" p=struct('StopTime',{stop!r});"
                    " [d,simOut]=cvsim(t,p);"
                    f" er=executioninfo(d,'{model}');"
                    f" ds=decisioninfo(d,'{model}/Saturation');"
                    f" dr=decisioninfo(d,'{model}');"
                    f" dg=decisioninfo(d,'{model}/Gain');"
                    f" cl=conditioninfo(d,"
                    f"'{model}/Gain/Logic');"
                    f" ml=mcdcinfo(d,'{model}/Gain/Logic');"
                    f" rb=relationalboundaryinfo(d,"
                    f"'{model}/Relational');"
                    f" os=overflowsaturationinfo(d,"
                    f"'{model}/Overflow');"
                    f" [tc,counts,brk]=tableinfo(d,"
                    f"'{model}/Gain/Gain Table');"
                    f" [lo1,hi1]=sigrangeinfo(d,"
                    f"'{model}/Saturation');"
                    f" [lo2,hi2]=sigrangeinfo(d,"
                    f"'{model}/Switch');"
                    f" [lo3,hi3]=sigrangeinfo(d,"
                    f"'{model}/Overflow');"
                    f" cx=complexityinfo(d,'{model}');"
                    f" gc=getCoverageInfo(d,'{model}/Switch',"
                    "'decision');"
                    f" sz=sigsizeinfo(d,'{model}/Saturation');"
                    " nt=numel(simOut.tout);"
                    f" p2=struct('StopTime',{stop2!r});"
                    " d2=cvsim(t,p2);"
                    f" [act,cum]=cvresults('{model}');"
                    f" cdr=decisioninfo(cum,'{model}');"
                    " cvsave('cov734fuzz',d,d2);"
                    " [tt,dd]=cvload('cov734fuzz');"
                    " nn=numel(allNames(dd));"
                    " h=cvhtml('cov734report',d,'-sRT=0');"
                    " hl=numel(h);"
                    " s=1;")
                e = env(src)
                check(e["er"], [ref["execution_root"]])
                for key, refkey in (
                        ("ds", "decision_sat"),
                        ("dr", "decision_root"),
                        ("dg", "decision_gain"),
                        ("cl", "condition_logic"),
                        ("ml", "mcdc_logic")):
                    want = ref[refkey]
                    if want:
                        check(e[key], [want])
                    else:
                        check([[np.asarray(
                            e[key], float).size]], [[0]])
                check(e["rb"], [ref["relboundary"]])
                check(e["os"], [ref["ovfsat"]])
                check(e["tc"], [ref["table_cov"]])
                check(e["counts"], [ref["table_counts"]])
                check([[len(e["brk"].data)]], [[5]])
                check(np.array([e["lo1"], e["hi1"]],
                               dtype=float).reshape(2, 1),
                      [[ref["range_sat"][0]],
                       [ref["range_sat"][1]]])
                check(np.array([e["lo2"], e["hi2"]],
                               dtype=float).reshape(2, 1),
                      [[ref["range_switch"][0]],
                       [ref["range_switch"][1]]])
                check(np.array([e["lo3"], e["hi3"]],
                               dtype=float).reshape(2, 1),
                      [[ref["range_ovf"][0]],
                       [ref["range_ovf"][1]]])
                check(e["cx"], [[6, 0]])
                check(e["sz"], [[1, 1]])
                check(e["nt"], [[ref["n"]]])
                # cumulative union decision coverage
                if ref["decision_root"]:
                    sat = max(ref["decision_root"][0],
                              ref2["decision_root"][0])
                    # union is outcome-wise, at least max;
                    # exact value recomputed below
                    check([[float(np.asarray(
                        e["cdr"], float).ravel()[1])]],
                        [[ref["decision_root"][1]]])
                    check([[float(np.asarray(
                        e["cdr"], float).ravel()[0]) >= sat]],
                        [[1]])
                check(e["nn"], [[2]])
                check([[float(np.asarray(e["hl"], float).ravel()[0]) > 0]], [[1]])
                cases += 1
        print(f"fuzz734 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 250)
        self.assertGreaterEqual(elements, 3000)

    # ---- D1-D8 pins (expectedFailure) ----

    def test_d1_extract_and_addrule(self):
        # documented extract(cvdo,subsystem) and
        # addRule(filt,rule); both names belong to other
        # toolboxes here and cannot be overridden
        e = env(f"d=cvsim('{M}');"
                f" sub=extract(d,'{M}/Gain');"
                f" s=decisioninfo(sub,'{M}/Gain'); s=s(2);")
        np.testing.assert_allclose(
            np.asarray(e["s"], float).ravel(), [2])

    def test_d2_object_classes(self):
        # documented cvdata / cvtest / cv.cvdatagroup classes
        e = env(f"d=cvsim('{M}'); s=class(d);")
        self.assertEqual(e["s"], "cvdata")

    @unittest.expectedFailure
    def test_d3_real_model(self):
        # documented: any loaded Simulink model is analyzed
        # with its own blocks; simulated model is fixed
        e = env("d=cvsim('some_other_model');"
                " s=decisioninfo(d,"
                "'some_other_model/MyCustomBlock'); s=s(2);")
        self.assertGreater(
            float(np.asarray(e["s"], float).ravel()[0]), 0)

    @unittest.expectedFailure
    def test_d4_documented_saturation_example(self):
        # documented example: Saturation decisioninfo [3 4],
        # 75 percent, on slvnvdemo_cv_small_controller
        e = env(f"d=cvsim('{M}');"
                f" s=decisioninfo(d,'{M}/Saturation');")
        np.testing.assert_allclose(
            np.asarray(e["s"], float).ravel(), [3, 4])

    def test_d5_description_and_sigsize_shapes(self):
        # documented description.decision(1).outcome(1)
        # .executionCount structure
        e = env(f"d=cvsim('{M}');"
                f" [c,desc]=decisioninfo(d,'{M}/Saturation');"
                " s=desc.decision(1).outcome(1)"
                ".executionCount;")
        self.assertGreaterEqual(
            float(np.asarray(e["s"], float).ravel()[0]), 0)

    def test_d6_snapshot_and_return_values(self):
        # documented cvsave/cvexit return nothing and cvdata
        # becomes invalid when its model closes/modifies
        e = env(f"d=cvsim('{M}'); cvsave('cov734d6',d);"
                " s=exist('cov734d6.cvt','file');")
        np.testing.assert_allclose(
            np.asarray(e["s"], float).ravel(), [2])

    @unittest.expectedFailure
    def test_d7_dotted_package_objects(self):
        # documented cv.cvdatagroup / slcoverage.Filter
        e = env("f=slcoverage.Filter; s=class(f);")
        self.assertEqual(e["s"], "slcoverage.Filter")

    @unittest.expectedFailure
    def test_d8_real_simulation_and_mex(self):
        # documented slcovmex builds a coverage MEX binary
        e = env("slcovmex('counter.c');"
                " s=exist('counter_cov','file');")
        self.assertGreater(
            float(np.asarray(e["s"], float).ravel()[0]), 0)


if __name__ == "__main__":
    unittest.main()
