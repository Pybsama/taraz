#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 757 Simulink Control Design
compatibility (Lane 1).

Addresses D1-D8 of fuzz754-fa.md in ext_compat757.py:
9 documented new names (getOpenings, removePoint,
removeAllPoints, removeAllOpenings, getBlockParam,
setBlockParam, getTunedValue, setTunedValue,
systuneOptions; absence verified against mr.BUILTINS
before building, total 6061 at the check) and 53
overrides (the 29 step-754 names, 12 generic object
names, and getPoints, getBlockValue, setBlockValue,
systune, getSensitivity, getCompSensitivity,
getIOTransfer, getLoopTransfer, showTunable, sample,
get_param, set_param delegating for non-SCD inputs).
Contracts from official MathWorks pages:
opspec.Inputs(1).Known/.u, States(i).x/.Known/
.SteadyState, Outputs(1).Known/.y, Min/Max,
dxMin/dxMax, Period/PeriodicTolerance;
[op,opreport]=findop; [sys,op,info]=linearize;
[sysest,simout]=frestimate with frest.Sinestream
input returning frd; addPoint(s,blk,port), getPoints,
getOpenings, removePoint, removeAllPoints,
removeAllOpenings; getIOTransfer, getLoopTransfer,
getSensitivity, getCompSensitivity on slLinearizer;
setBlockParam(st,blk,mdl), getBlockParam,
getTunedValue, setTunedValue, writeBlockValue;
systune(st,req,opt) with systuneOptions; evalGoal and
viewGoal on TuningGoal.Sensitivity; ssInterpolant
building an LPV (lpvss) model and sample of it.
6 pins removed from test_fuzz754 (D1-D5, D8), 2 remain
(D6 viewGoal figure, D7 ssInterpolant class).  A real
Simulink engine, dotted frest.*/TuningGoal.*
constructors and figure plotting cannot exist here;
remainders are pinned expectedFailure below, never
claimed closed.
"""
import math
import random
import unittest

import numpy as np
from scipy.optimize import fsolve

import mr

NEW = ("getOpenings removePoint removeAllPoints "
       "removeAllOpenings getBlockParam setBlockParam "
       "getTunedValue setTunedValue "
       "systuneOptions").split()
OVERRIDES = (
    "operspec operpoint findop findopOptions "
    "initopspec addoutputspec getStateIndex "
    "getInputIndex getOutputIndex getinputstruct "
    "getstatestruct linio getlinio linearize "
    "linearizeOptions slLinearizer addPoint addOpening "
    "removeOpening frestimate frestimateOptions "
    "fastRestartForLinearAnalysis slTuner addBlock "
    "removeBlock writeBlockValue evalGoal viewGoal "
    "ssInterpolant class isa isobject properties "
    "methods get set isvalid eq ne delete copyobj "
    "getPoints getBlockValue setBlockValue systune "
    "getSensitivity getCompSensitivity getIOTransfer "
    "getLoopTransfer showTunable sample get_param "
    "set_param").split()
REJECTED = ("getopenings removeallpoints "
            "removeallopenings getblockparam "
            "setblockparam gettunedvalue settunedvalue "
            "systuneoptions remove_point getOpening "
            "addpoints sltuner2").split()


def env(src):
    return mr.run_source(src).env


def val(e, k="s"):
    return np.asarray(e[k], dtype=float).ravel()


class TestCompat757(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NEW), 9)
        self.assertEqual(len(OVERRIDES), 53)
        for n in NEW + OVERRIDES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        self.assertEqual(len(REJECTED), 12)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS)

    def test_help_examples_run(self):
        for n in NEW:
            ex = [l for l in mr.BUILTIN_HELP[n].splitlines()
                  if l.startswith("مثال:")]
            self.assertEqual(len(ex), 1, n)
            e = env(ex[0][len("مثال:"):].strip())
            self.assertIn("s", e, n)

    def test_d1_class_methods_protocol(self):
        e = env("spec=operspec('plant'); s=class(spec);")
        self.assertEqual(e["s"], "OperatingSpec")
        e = env(
            "spec=operspec('d1');"
            " s=[isa(spec,'OperatingSpec')"
            " isa(spec,'handle') isobject(spec)"
            " numel(properties(spec))"
            " numel(methods(spec))"
            " strcmp(get(spec,'Model'),'d1')"
            " spec.Simulated];")
        np.testing.assert_allclose(
            val(e), [1, 1, 1, 11, 15, 1, 1])
        e = env(
            "st=slTuner('d1b',{'C1'},'K',2);"
            " st2=copyobj(st); setTunedValue(st2,'C1',5);"
            " s=[st.K st2.K eq(st,st) eq(st,st2)"
            " ne(st,st2) isvalid(st)];")
        np.testing.assert_allclose(
            val(e), [2, 5, 1, 0, 1, 1])
        e = env("sllin=slLinearizer('d1c');"
                " delete(sllin); s=isvalid(sllin);")
        np.testing.assert_allclose(val(e), [0])
        # method syntax
        e = env("spec=operspec('d1d');"
                " spec.KnownU=1; spec.U=1;"
                " op=spec.findop(); s=op.U;")
        np.testing.assert_allclose(val(e), [1])
        # delegation for non-SCD inputs
        e = env("a=arduino(); s=class(a);")
        self.assertEqual(e["s"], "arduino")
        e = env("c=power_new('d1e'); s=class(c);")
        self.assertEqual(e["s"], "Simulink.BlockDiagram")
        with self.assertRaises(Exception):
            env("spec=operspec('d1f'); spec.Model='x';"
                " s=1;")

    def test_d2_linearize_ss_transfers(self):
        e = env("sys=linearize('plant'); s=class(sys);")
        self.assertEqual(e["s"], "ss")
        e = env(
            "[sys,op,info]=linearize('plant');"
            " s=[sys.A(1,1) sys.A(2,2) sys.B(1) sys.C(2)"
            " sys.D sys.Ts sys.DCGain sys.Numerator"
            " sys.Denominator op.U info.Offsets.u"
            " isa(sys,'ss')];")
        np.testing.assert_allclose(val(e), [
            -1, -2, 1, 1, 0, 0, 0.5, 0, 0, 1, 1, 3, 2,
            0, 0, 1], rtol=1e-12)
        # sensitivity / comp / loop / io transfers:
        # plant P=1/((s+1)(s+2)), K=2 (default trim)
        e = env(
            "st=slTuner('d2',{'C1'},'K',2);"
            " addPoint(st,{'u','y'});"
            " S=getSensitivity(st,'y');"
            " T=getCompSensitivity(st,'y');"
            " L=getLoopTransfer(st,'y',-1);"
            " H=getIOTransfer(st,'u','y');"
            " s=[S.A(1,1) S.A(2,1) S.B(1) S.C(2) S.D"
            " T.B(1) T.D L.C(2) H.DCGain];")
        # Acl=A-BKC, Bcl_s=-BK, Ccl=C, Dcl_s=1,
        # Bcl_t=BK, Dcl_t=0, L=-K*P so C_L=-2
        np.testing.assert_allclose(val(e), [
            -1, 1, -2, 1, 1, 2, 0, -2, 0.5],
            rtol=1e-12)
        with self.assertRaises(Exception):
            env("sllin=slLinearizer('d2b');"
                " addPoint(sllin,'y');"
                " S=getSensitivity(sllin,'zzz'); s=1;")

    def test_d3_nested_spec_bounds_known_state(self):
        x1 = fsolve(lambda x: x + 0.1 * x ** 3 - 2,
                    [1.0])[0]
        e = env(
            "spec=operspec('d3');"
            " spec.States(1).x=1;"
            " spec.Inputs(1).Known=true;"
            " spec.Inputs(1).u=2;"
            " spec.Outputs(1).Min=-10;"
            " spec.Outputs(1).Max=10;"
            " [op,rep]=findop(spec);"
            " s=[op.X op.U op.Y rep.Success"
            " rep.Inputs(1).u rep.States(1).x"
            " spec.Inputs(1).Min];")
        np.testing.assert_allclose(val(e), [
            x1, x1 / 2, 2, x1 / 2, 1, 2, x1, -math.inf],
            rtol=1e-9)
        # known state determines the input: x1=1 gives
        # u = 1 + 0.1 = 1.1, x2 = 0.5
        e = env(
            "spec=operspec('d3b');"
            " spec.States(1).Known=1;"
            " spec.States(1).x=1;"
            " op=findop(spec); s=[op.X op.U op.Y];")
        np.testing.assert_allclose(
            val(e), [1, 0.5, 1.1, 0.5], rtol=1e-12)
        # flat fields still sync into the nested spec
        e = env(
            "spec=operspec('d3c'); spec.KnownU=1;"
            " spec.U=3; s=[spec.Inputs(1).u"
            " spec.Inputs(1).Known];")
        np.testing.assert_allclose(val(e), [3, 1])
        for src in (
                "spec=operspec('d3d');"
                " spec.Inputs(1).Known=1;"
                " spec.Inputs(1).u=5;"
                " spec.Inputs(1).Max=2;"
                " op=findop(spec); s=op.U;",
                "spec=operspec('d3e');"
                " spec.States(1).Known=1;"
                " spec.States(1).x=1;"
                " spec.Inputs(1).Known=1;"
                " spec.Inputs(1).u=9;"
                " op=findop(spec); s=op.U;",
                "spec=operspec('d3f');"
                " spec.States(1).dxMin=1;"
                " op=findop(spec); s=op.U;"):
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_d4_frestimate_frd_input(self):
        e = env("fr=frestimate('plant',[0.1 1 10]);"
                " s=class(fr);")
        self.assertEqual(e["s"], "frd")
        e = env(
            "in=struct('Type','frest.Sinestream',"
            "'Frequency',[0 1 2],'Amplitude',1e-3);"
            " io=linio('d4/Plant',1,'openoutput');"
            " [fr,simout]=frestimate('d4',io,in,"
            "frestimateOptions('UseParallel','off'));"
            " s=[fr.Magnitude abs(fr.ResponseData(2))"
            " fr.Frequency(3) fr.Ts simout.Simulated];")
        mag = [abs(1 / ((1j * w + 1) * (1j * w + 2)))
               for w in (0, 1, 2)]
        np.testing.assert_allclose(
            val(e), [*mag, mag[1], 2, 0, 1], rtol=1e-12)

    def test_d5_handle_mutation(self):
        e = env(
            "sllin=slLinearizer('d5');"
            " addPoint(sllin,'y');"
            " addPoint(sllin,'d5/Plant',1);"
            " addOpening(sllin,'e');"
            " n1=sllin.NumPoints;"
            " removePoint(sllin,'y');"
            " o=getOpenings(sllin);"
            " p=getPoints(sllin);"
            " removeAllOpenings(sllin);"
            " removeAllPoints(sllin);"
            " s=[n1 sllin.NumPoints sllin.NumOpenings"
            " numel(o) numel(p)];")
        np.testing.assert_allclose(
            val(e), [2, 0, 0, 1, 1])
        e = env(
            "st=slTuner('d5b',{'C1'});"
            " addBlock(st,'C2');"
            " setTunedValue(st,'C1',3);"
            " setBlockValue(st,'C2',2);"
            " n=st.NumBlocks;"
            " removeBlock(st,'C2');"
            " s=[n st.NumBlocks st.K"
            " getTunedValue(st,'C1')];")
        np.testing.assert_allclose(val(e), [2, 1, 3, 3])
        with self.assertRaises(Exception):
            env("sllin=slLinearizer('d5c');"
                " removePoint(sllin,'y'); s=1;")

    def test_d6_goal_struct_systune(self):
        e = env(
            "goal=struct('Type',"
            "'TuningGoal.Sensitivity','Location','y',"
            "'MaxSensitivity',2);"
            " st=slTuner('d6',{'C1'},'K',1);"
            " [f,peak]=evalGoal(goal,st);"
            " s=[f peak viewGoal(goal,st)];")
        w = np.logspace(-2, 2, 401)
        peak = float(np.max(np.abs(
            1 / (1 + 1 / ((1j * w + 1)
                          * (1j * w + 2))))))
        np.testing.assert_allclose(
            val(e), [peak / 2, peak, peak / 2],
            rtol=1e-9)
        e = env(
            "st=slTuner('d6b',{'C1'},'K',0.1);"
            " [f0,p0]=evalGoal(2,st);"
            " [st2,f,g,info]=systune(st,2,"
            "systuneOptions('RandomStart',0,"
            "'Display','off'));"
            " s=[f0 f st.K st2.K info.f"
            " info.Iterations];")
        v = val(e)
        self.assertLessEqual(v[1], v[0] + 1e-12)
        self.assertAlmostEqual(v[2], 0.1)
        self.assertGreaterEqual(v[3], 0)
        self.assertLessEqual(abs(v[3]), 1000)
        self.assertAlmostEqual(v[4], v[1])
        self.assertGreater(v[5], 100)
        with self.assertRaises(Exception):
            env("o=systuneOptions('Bogus',1); s=1;")

    def test_d7_ssinterpolant_lpv_sample(self):
        e = env(
            "a=ss(-1,1,1,0); b=ss(-3,2,4,0.5);"
            " lpv=ssInterpolant([0 2],{a,b});"
            " m=sample(lpv,[],1);"
            " s=[m.A m.B m.C m.D lpv.Grid(2)];")
        np.testing.assert_allclose(
            val(e), [-2, 1.5, 2.5, 0.25, 2], rtol=1e-12)
        e = env(
            "a=ss(-1,1,1,0); b=ss(-3,1,1,0);"
            " lpv=ssInterpolant([0 2],{a,b});"
            " s=class(lpv);")
        self.assertEqual(e["s"], "lpvss")
        # step-754 scalar form intact
        e = env("s=ssInterpolant([0 1 2],[0 10 30],"
                "[0.5 1.5]);")
        np.testing.assert_allclose(val(e), [5, 20])

    def test_d8_block_param_tuned_write(self):
        e = env(
            "st=slTuner('d8',{'C1','C2'},'K',6);"
            " setBlockParam(st,'C1',"
            "struct('Type','realp','Value',3));"
            " m=getBlockParam(st,'C1');"
            " m2=getBlockParam(st,'C2');"
            " vals=getTunedValue(st);"
            " writeBlockValue(st);"
            " s=[m.Value m2.Value vals.C1 vals.C2"
            " get_param('d8/C1','Gain')"
            " get_param('d8/C2','Gain') st.Written];")
        np.testing.assert_allclose(
            val(e), [3, 1, 6, 1, 6, 1, 1])
        e = env(
            "st=slTuner('d8b',{'C1'},'K',2);"
            " writeBlockValue(st);"
            " set_param('d8b/C1','Gain',4);"
            " s=[get_param('d8b/C1','Gain') st.K];")
        np.testing.assert_allclose(val(e), [4, 4])
        with self.assertRaises(Exception):
            env("st=slTuner('d8c',{'C1'});"
                " s=getTunedValue(st,'C9');")

    def test_validation_errors(self):
        for src in (
                "st=slTuner('v1',{'C1'});"
                " setTunedValue(st,'C9',1); s=1;",
                "o=systuneOptions('RandomStart',-1);"
                " s=1;",
                "lpv=ssInterpolant([0 0],"
                "{ss(-1,1,1,0),ss(-2,1,1,0)}); s=1;",
                "in=struct('Type','frest.Sinestream');"
                " fr=frestimate('v2',in); s=1;",
                "spec=operspec('v3'); spec.U='x'; s=1;",
                "[st2,f]=systune(slTuner('v4',{'C1'}),"
                "-1); s=f;"):
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_fuzz_three_seeds(self):
        cases = elements = mismatches = 0

        def check(got, want, tol=1e-7):
            nonlocal elements, mismatches
            g = np.asarray(got, dtype=float).ravel()
            w = np.asarray(want, dtype=float).ravel()
            elements += w.size
            if g.shape != w.shape or not np.allclose(
                    g, w, rtol=tol, atol=1e-10):
                mismatches += 1
                if mismatches <= 3:
                    print("mismatch", g, w)

        for seed in (757, 1757, 2757):
            rng = random.Random(seed)
            for case in range(60):
                a = rng.uniform(0.2, 3)
                b = rng.uniform(0.2, 3) \
                    * rng.choice([-1, 1])
                d = rng.uniform(0, 1)
                e_ = rng.uniform(0.2, 4)
                f = rng.uniform(0.2, 3) \
                    * rng.choice([-1, 1])
                g = rng.uniform(0.2, 3) \
                    * rng.choice([-1, 1])
                h = rng.uniform(0, 0.5) * (
                    1 if b * f * g > 0 else -1)
                u = rng.uniform(-3, 3)
                sol = fsolve(
                    lambda z: [a * z[0] + d * z[0] ** 3
                               - b * u,
                               e_ * z[1] - f * z[0]],
                    [0.0, 0.0])
                x1, x2 = sol
                y = g * x2 + h * u
                alpha = a + 3 * d * x1 ** 2
                a11 = -alpha
                dc = g * f * b / (alpha * e_) + h
                den = [1.0, alpha + e_, alpha * e_]
                numc = [h * den[0], h * den[1],
                        h * den[2] + g * f * b]
                freqs = [rng.uniform(0, 20)
                         for _ in range(3)]
                resp = [g * f * b / ((1j * w + alpha)
                                     * (1j * w + e_)) + h
                        for w in freqs]
                K = rng.uniform(0.1, 3)
                # sensitivity realization (closed form)
                denom = 1 + K * h
                Acl = [[a11 - b * K * 0 / denom,
                        -b * K * g / denom],
                       [f, -e_]]
                # A - B K C/denom, B=[b;0], C=[0 g]
                Acl[0][0] = a11
                Bcl = [-b * K / denom, 0.0]
                Ccl = [0.0, g / denom]
                Dcl = 1.0 / denom
                bound = rng.uniform(0.5, 3)
                params = (f"'a',{a!r},'b',{b!r},"
                          f"'d',{d!r},'e',{e_!r},"
                          f"'f',{f!r},'g',{g!r},"
                          f"'h',{h!r}")
                src = (
                    f"spec=operspec('plant',{params});"
                    "spec.Inputs(1).Known=1;"
                    f"spec.Inputs(1).u={u!r};"
                    "op=findop(spec);"
                    f"spec2=operspec('plant',{params});"
                    "spec2.States(1).Known=1;"
                    f"spec2.States(1).x={x1!r};"
                    "op2=findop(spec2);"
                    "sys=linearize('plant',op);"
                    "in=struct('Type',"
                    "'frest.Sinestream','Frequency',"
                    f"[{' '.join(repr(w) for w in freqs)}]);"
                    "fr=frestimate('plant',op,in);"
                    f"st=slTuner('plant',{{'C1','C2'}},"
                    f"{params},'K',{K!r}); st.U={u!r};"
                    "addPoint(st,'y');"
                    "addOpening(st,'e');"
                    "S=getSensitivity(st,'y');"
                    "setTunedValue(st,'C2',2);"
                    f"[st2,ftune]=systune(st,{bound!r});"
                    f"m1=ss({a11!r},{b!r},{g!r},{h!r});"
                    f"m2=ss({-e_!r},{b!r},{g!r},{h!r});"
                    "lpv=ssInterpolant([0 1],{m1,m2});"
                    "ms=sample(lpv,[],0.25);"
                    "s=[op.X op.Y op2.U sys.A(1,1)"
                    " sys.DCGain sys.Numerator"
                    " sys.Denominator fr.Magnitude"
                    " S.A(1,1) S.A(1,2) S.A(2,1) S.A(2,2)"
                    " S.B(1) S.C(2) S.D st.K"
                    " st.NumPoints st.NumOpenings"
                    " ftune st2.K ms.A];")
                e = env(src)
                got = val(e)
                # systune: f must match the independent
                # peak at the returned gain and not
                # exceed the initial goal value
                k_tuned = got[-2]
                wgrid = np.logspace(-2, 2, 401)
                H = g * f * b / ((1j * wgrid + alpha)
                                 * (1j * wgrid + e_)) + h
                peak_tuned = float(np.max(np.abs(
                    1 / (1 + k_tuned * H))))
                peak_init = float(np.max(np.abs(
                    1 / (1 + 2 * K * H))))
                check(got, [
                    x1, x2, y, u, a11, dc, *numc, *den,
                    *[abs(r) for r in resp],
                    Acl[0][0], Acl[0][1], Acl[1][0],
                    Acl[1][1], Bcl[0], Ccl[1], Dcl,
                    2 * K, 1, 1,
                    peak_tuned / bound, k_tuned,
                    0.75 * a11 + 0.25 * (-e_)],
                    tol=1e-6)
                elements += 1
                if got[-3] > peak_init / bound + 1e-9:
                    mismatches += 1
                    print("systune worse", got[-3],
                          peak_init / bound)
                cases += 1
        print(f"fuzz757 cases={cases} "
              f"elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 150)
        self.assertGreaterEqual(elements, 3000)

    # ---- remainder pins (expectedFailure) ----

    @unittest.expectedFailure
    def test_pin_real_simulink_model(self):
        # D1/D8: a real Simulink model file would load
        with self.assertRaises(Exception):
            env("spec=operspec('real_model_757.slx');"
                " s=spec.Model;")

    @unittest.expectedFailure
    def test_pin_frest_dotted(self):
        # D4: documented frest.Sinestream constructor
        e = env("in=frest.Sinestream('Frequency',"
                "[0.1 1]); s=class(in);")
        self.assertEqual(e["s"], "frest.Sinestream")

    @unittest.expectedFailure
    def test_pin_tuninggoal_dotted(self):
        # D6: documented TuningGoal.Sensitivity
        e = env("r=TuningGoal.Sensitivity('y',2);"
                " s=class(r);")
        self.assertEqual(e["s"],
                         "TuningGoal.Sensitivity")

    @unittest.expectedFailure
    def test_pin_viewgoal_figure(self):
        # D6: documented viewGoal plots the goal
        e = env("s=viewGoal(2,slTuner('plant',"
                "{'C1'})); s=class(s);")
        self.assertEqual(e["s"], "figure")

    @unittest.expectedFailure
    def test_pin_ssinterpolant_class(self):
        # D7: scalar form stays numeric (step-754
        # contract); documented object form is lpvss
        e = env("v=ssInterpolant([0 1 2],[0 10 30],"
                "0.5); s=class(v);")
        self.assertEqual(e["s"], "ssInterpolant")

    @unittest.expectedFailure
    def test_pin_flat_read_stale(self):
        # D3: flat U read after nested write is stale
        e = env("spec=operspec('plant');"
                " spec.Inputs(1).u=7; s=spec.U;")
        np.testing.assert_allclose(val(e), [7])

    @unittest.expectedFailure
    def test_pin_ss_copy_alias(self):
        # D2: ss is a value object; copy must not alias
        e = env("sys=linearize('plant'); sys2=sys;"
                " sys2.A=[-9 0;0 -9]; s=sys.A(1,1);")
        np.testing.assert_allclose(val(e), [-1])

    @unittest.expectedFailure
    def test_pin_nested_method_stale(self):
        # D1/D3: nested edit then method syntax reads
        # the captured self, not the edited variable
        e = env("spec=operspec('pin757b');"
                " spec.Inputs(1).Known=1;"
                " spec.Inputs(1).u=1;"
                " op=spec.findop(); s=op.U;")
        np.testing.assert_allclose(val(e), [1])

    @unittest.expectedFailure
    def test_pin_delete_property_access(self):
        # D1: handle access after delete must error
        with self.assertRaises(Exception):
            env("sllin=slLinearizer('pin757');"
                " delete(sllin); s=sllin.NumPoints;")


if __name__ == "__main__":
    unittest.main()
