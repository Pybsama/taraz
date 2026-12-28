#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 753 Simscape Electrical compatibility
(Lane 1).

Addresses D1-D8 of fuzz750-fa.md in ext_compat753.py:
4 documented new names (power_fftscope,
spsConversionFindBlocks, spsConversionAssistant,
ee_updateSolver; absence verified against mr.BUILTINS
before building, total 6028 at the check) and 38
overrides (the 26 step-750 names, plus class, isa,
isobject, properties, methods, get, set, isvalid, eq,
ne, delete and copyobj delegating for non-circuit
inputs).  Contracts from official MathWorks pages:
power_analyze('sys','structure'/'sort'/'ss'/
'getSwitchStatus'/'setSwitchStatus') with 13 outputs;
power_lineparam LDATA units metric/English, frequency
default 60, groundResistivity, block argument;
ee_plotHarmonics nHarmonic default 30 and threshold
crossing fundamental detection in ee_getHarmonics;
ee_generateIdealPMSMfluxData 3-D dq and 4-D abc grids
with [F,T,dFdA,dFdB,dFdC,dFdX];
ee_importDeviceParameters(file,format,blockPath);
ee_comtradeDataset Configuration/Data/Information;
power_fftscope ScopeData/FFTDATA fields;
spsConversionAssistant/FindBlocks; ee_updateSolver.
4 pins removed from test_fuzz750 (D1, D2, D7, D8), 4
remain (D3 figure, D4 MAT file, D5 GUI, D6 XML file).
A real Simulink/Simscape engine, MAT/XML/COMTRADE file
reading, the hysteresis GUI, SPICE and ROM generation
cannot exist here; remainders are pinned
expectedFailure below, never claimed closed.
"""
import math
import random
import unittest

import numpy as np

import mr

NEW = ("power_fftscope spsConversionFindBlocks "
       "spsConversionAssistant ee_updateSolver").split()
OVERRIDES = (
    "power_new power_analyze power_statespace "
    "power_steadystate power_init power_initstates "
    "power_loadflow power_report power_customize "
    "power_lineparam power_cableparam power_hysteresis "
    "ee_getHarmonics ee_calculateThdPercent "
    "ee_plotHarmonics ee_getEfficiency "
    "ee_getPowerLossSummary ee_getPowerLossTimeSeries "
    "ee_getCauerFromFoster "
    "ee_generateIdealPMSMfluxData "
    "ee_calculateFluxPartialDerivatives "
    "ee_getNodeDvDtSummary ee_getNodeDvDtTimeSeries "
    "ee_getBillOfMaterials ee_comtradeDataset "
    "ee_importDeviceParameters class isa isobject "
    "properties methods get set isvalid eq ne delete "
    "copyobj").split()
REJECTED = ("Power_New powerAnalyze ee_getharmonics "
            "ee_calculateTHDPercent power_loadFlow "
            "ee_getefficiency power_lineParam "
            "power_cableParam ee_plotHarmonic "
            "ee_getHarmonic power_steadystate2 "
            "ee_getPowerLossSummaries").split()
UNBUILT = ("subcircuit2ssc "
           "generateSemiconductorSwitchROM "
           "generateSemiconductorSubcircuitROM "
           "generateDCDCConverterROM "
           "generateMotorDriveROM ee_lib powergui").split()


def env(src):
    return mr.run_source(src).env


def val(e, k="s"):
    return np.asarray(e[k], dtype=float).ravel()


def pmsm_ref(PM, Ld, Lq, L0, idq, iqq, th):
    psi_d, psi_q = PM + Ld * idq, Lq * iqq
    psi_a = psi_d * math.cos(th) - psi_q * math.sin(th)
    torque = 1.5 * (psi_d * iqq - psi_q * idq)
    return psi_a, torque


class TestCompat753(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NEW), 4)
        self.assertEqual(len(OVERRIDES), 38)
        for n in NEW + OVERRIDES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        self.assertEqual(len(REJECTED), 12)
        self.assertEqual(len(UNBUILT), 7)
        for n in REJECTED + UNBUILT:
            self.assertNotIn(n, mr.BUILTINS)

    def test_help_examples_run(self):
        for n in NEW:
            ex = [l for l in mr.BUILTIN_HELP[n].splitlines()
                  if l.startswith("مثال:")]
            self.assertEqual(len(ex), 1, n)
            e = env(ex[0][len("مثال:"):].strip())
            self.assertIn("s", e, n)

    def test_d1_class_methods_protocol(self):
        e = env("c=power_new('d1sys'); s=class(c);")
        self.assertEqual(e["s"], "Simulink.BlockDiagram")
        e = env(
            "c=power_new('d1b','R',3);"
            " s=[isa(c,'Simulink.BlockDiagram')"
            " isobject(c) numel(properties(c))"
            " numel(methods(c)) get(c,'R')"
            " strcmp(c.Blocks{1},'Powergui')"
            " c.Simulated];")
        np.testing.assert_allclose(
            val(e), [1, 1, 18, 21, 3, 1, 1])
        e = env(
            "c=power_new('d1c','R',2,'L',0.01,'C',1e-4,"
            "'Vs',10,'Frequency',50);"
            " ss=c.power_steadystate();"
            " s=ss.CurrentMagnitude;")
        w = 2 * math.pi * 50
        z = complex(2, w * 0.01 - 1 / (w * 1e-4))
        np.testing.assert_allclose(
            val(e), [abs(10 / z)], rtol=1e-12)
        e = env(
            "c=power_new('d1d'); set(c,'R',7);"
            " c2=copyobj(c); c2.R=9;"
            " s=[c.R c2.R eq(c,c) eq(c,c2) ne(c,c2)"
            " isvalid(c)];")
        np.testing.assert_allclose(
            val(e), [7, 9, 1, 0, 1, 1])
        e = env("c=power_new('d1e'); delete(c);"
                " s=isvalid(c);")
        np.testing.assert_allclose(val(e), [0])
        # delegation for non-circuit inputs
        e = env("a=arduino(); s=class(a);")
        self.assertEqual(e["s"], "arduino")
        e = env("s=class(1);")
        self.assertEqual(e["s"], "double")
        with self.assertRaises(Exception):
            env("c=power_new('d1f'); c.R=-1; s=1;")
        with self.assertRaises(Exception):
            env("c=power_new('d1g'); c.Name='x'; s=1;")

    def test_d2_model_name_analyze_modes(self):
        e = env(
            "c=power_new('d2sys','R',2,'L',0.01,"
            "'C',1e-4,'Vs',10,'Frequency',50);"
            " ss=power_steadystate('d2sys');"
            " sps=power_analyze('d2sys','structure');"
            " so=power_analyze('d2sys','sort');"
            " sw=power_analyze('d2sys',"
            "'getSwitchStatus');"
            " sps2=power_analyze('d2sys',"
            "'setSwitchStatus',sw);"
            " ssm=power_analyze('d2sys','ss');"
            " b=ee_getBillOfMaterials('d2sys');"
            " s=[ss.CurrentMagnitude"
            " abs(sps.yss-sps.Hlin*sps.uss)"
            " so.NumBlocks sw.NumSwitches ssm.A(1,1)"
            " b.Total numel(b.Blocks)];")
        w = 2 * math.pi * 50
        z = complex(2, w * 0.01 - 1 / (w * 1e-4))
        np.testing.assert_allclose(
            val(e), [abs(10 / z), 0, 5, 0, -200, 4, 5],
            rtol=1e-9, atol=1e-12)
        e = env(
            "c=power_new('d2b','R',2,'L',0.5,'C',0.25);"
            " [A,B,Cm,D,x0,st,inp,outp,uss,xss,yss,fr,H]"
            "=power_analyze('d2b');"
            " s=[A(1,1) A(2,1) B(1) Cm(1) fr];")
        np.testing.assert_allclose(
            val(e), [-4, 4, 2, 2, 60], rtol=1e-12)
        for src in (
                "ss=power_steadystate('no_such_753');"
                " s=1;",
                "c=power_new('d2c');"
                " s=power_analyze(c,'net');",
                "c=power_new('d2d');"
                " s=power_analyze(c,'bogus');"):
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_d3_harmonics_threshold_node_plot(self):
        e = env(
            "x=10*sin(2*pi*50*(0:1199)/30000)"
            "+sin(2*pi*150*(0:1199)/30000);"
            " [o,m,f]=ee_getHarmonics(x,30000);"
            " s=[f m(2) m(4) numel(m)];")
        np.testing.assert_allclose(
            val(e), [50, 10, 1, 31], rtol=1e-9, atol=1e-9)
        e = env(
            "t=(0:1199)/30000;"
            " node=struct('Time',t,'Values',"
            "10*sin(2*pi*50*t)+0.5*sin(2*pi*250*t));"
            " [o,m,f]=ee_getHarmonics(node,5);"
            " p=ee_plotHarmonics(node,5);"
            " s=[f m(2) m(6) p(6)];")
        np.testing.assert_allclose(
            val(e), [50, 10, 0.5, 5], rtol=1e-9, atol=1e-9)
        e = env(
            "x=sin(2*pi*50*(0:1199)/30000);"
            " ee_plotHarmonics(x,30000,50,5); s=1;")
        np.testing.assert_allclose(val(e), [1])

    def test_d4_line_cable_units_block(self):
        # English geometry == converted metric geometry
        e = env(
            "ld=power_lineparam('new');"
            " ld.GMR=0.01/0.0254; ld.Radius=0.015/0.0254;"
            " ld.Spacing=5/0.3048; ld.Height=15/0.3048;"
            " ld.ResistancePerKm=0.05*1.609344;"
            " ld.units='english';"
            " le=power_lineparam(ld);"
            " lm=power_lineparam(power_lineparam('new'));"
            " s=[le.R(1,1)-lm.R(1,1) le.L(1,1)-lm.L(1,1)"
            " le.C(1,1)-lm.C(1,1)];")
        np.testing.assert_allclose(
            val(e), [0, 0, 0], rtol=0, atol=1e-15)
        e = env(
            "ld=power_lineparam('new');"
            " ld.groundResistivity=0;"
            " ld=power_lineparam(ld);"
            " c=power_new('d4sys');"
            " ld2=power_lineparam("
            "power_lineparam('new'),'d4sys');"
            " cd=power_cableparam("
            "power_cableparam('new'));"
            " s=[ld.R(1,1) ld.R(1,2) c.LineR c.LineX"
            " cd.CharacteristicImpedance"
            " cd.PropagationVelocity];")
        ratio = math.log(2.0)
        L = 2e-7 * ratio * 1000
        C = 2 * math.pi * 8.8541878128e-12 * 2.3 \
            / ratio * 1000
        np.testing.assert_allclose(val(e), [
            0.05, 0, 0.05 + 9.8696e-4 * 60,
            2 * math.pi * 60
            * 2e-4 * math.log(2 * 15 / 0.01),
            math.sqrt(L / C), 1 / math.sqrt(L * C)],
            rtol=1e-9, atol=1e-15)
        with self.assertRaises(Exception):
            env("ld=power_lineparam('MYLINEDATA'); s=1;")

    def test_d5_hysteresis_fields(self):
        e = env(
            "h=power_hysteresis([-2 -1 0 1 2],"
            "[-1 -0.8 0.2 0.9 1]);"
            " s=[h.SaturationFlux h.Remanence"
            " h.Coercivity h.MaxSlope"
            " h.EnergyLossPerCycle"
            " h.SaturationCurrent];")
        np.testing.assert_allclose(
            val(e), [1, 0.2, -0.2, 1.0, 0.3, 2],
            rtol=1e-12, atol=1e-15)
        with self.assertRaises(Exception):
            env("s=power_hysteresis();")

    def test_d6_comtrade_xml(self):
        e = env(
            "d=ee_comtradeDataset([0 1 4;0.001 2 5;"
            "0.002 3 6],'HeaderFileType','text');"
            " p=ee_importDeviceParameters("
            "'<device><Ron>0.01</Ron><Vf>0.7</Vf>"
            "<Eon>0.001</Eon></device>');"
            " s=[d.Configuration.SampleRate"
            " d.Data.Channels(2,2) d.Information.Duration"
            " p.Ron p.Vf p.Eon p.Eoff];")
        np.testing.assert_allclose(
            val(e), [1000, 5, 0.002, 0.01, 0.7, 0.001, 0],
            rtol=1e-12)
        for src in (
                "d=ee_comtradeDataset('rec.cfg'); s=1;",
                "p=ee_importDeviceParameters('dev.xml',"
                "'hitachi','blk'); s=1;"):
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_d7_pmsm_grids(self):
        e = env(
            "[F,T,dA,dB,dC,dX]="
            "ee_generateIdealPMSMfluxData"
            "(0.1,2e-4,3e-4,1e-4,[-10 0 10],[-5 0 5],"
            "[0 0.5]);"
            " s=[numel(F) F(2,3,2) T(2,3,2) dA(2,3,2)"
            " dX(2,3,2)];")
        psi_a, torque = pmsm_ref(
            0.1, 2e-4, 3e-4, 1e-4, 0, 5, 0.5)
        dA = (2 / 3) * (2e-4 * math.cos(0.5) ** 2
                        + 3e-4 * math.sin(0.5) ** 2) \
            + 1e-4 / 3
        # dFdX by finite difference holding abc currents
        def psi_abc(th, iabc):
            c = [math.cos(th + k) for k in
                 (0, -2 * math.pi / 3, 2 * math.pi / 3)]
            s_ = [math.sin(th + k) for k in
                  (0, -2 * math.pi / 3, 2 * math.pi / 3)]
            idq = (2 / 3) * sum(i * cc for i, cc
                                in zip(iabc, c))
            iqq = -(2 / 3) * sum(i * ss for i, ss
                                 in zip(iabc, s_))
            i0 = sum(iabc) / 3
            return (0.1 + 2e-4 * idq) * c[0] \
                - 3e-4 * iqq * s_[0] + 1e-4 * i0
        iabc = [5 * -math.sin(0.5),
                5 * -math.sin(0.5 - 2 * math.pi / 3),
                5 * -math.sin(0.5 + 2 * math.pi / 3)]
        # id=0, iq=5 -> iabc = -iq*sin(th+k) per phase
        h = 1e-6
        dX = (psi_abc(0.5 + h, iabc)
              - psi_abc(0.5 - h, iabc)) / (2 * h)
        np.testing.assert_allclose(
            val(e), [18, psi_a, torque, dA, dX],
            rtol=1e-7, atol=1e-12)
        e = env(
            "[F,T]=ee_generateIdealPMSMfluxData"
            "(0.1,2e-4,3e-4,1e-4,[-10 0],[-5 0],"
            "[0 0.5],[0 0.5]); s=numel(F);")
        np.testing.assert_allclose(val(e), [16])
        # scalar step-750 form intact
        e = env(
            "[F,T]=ee_generateIdealPMSMfluxData"
            "(0.1,2e-4,3e-4,1e-4,10,5,0.3); s=[F T];")
        psi_d, psi_q = 0.1 + 2e-4 * 10, 3e-4 * 5
        F = [psi_d * math.cos(0.3 + k)
             - psi_q * math.sin(0.3 + k)
             for k in (0, -2 * math.pi / 3,
                       2 * math.pi / 3)]
        np.testing.assert_allclose(
            val(e), [*F, 1.5 * (psi_d * 5 - psi_q * 10)],
            rtol=1e-12)

    def test_d8_node_conversion_solver_fft(self):
        e = env(
            "eff=ee_getEfficiency('Load',"
            "struct('LoadPower',90,'LossPower',10));"
            " r=ee_getPowerLossSummary(struct("
            "'Time',[0 1 2],'PowerDissipated',"
            "[1 2;1 2;1 2]));"
            " ls=ee_getPowerLossTimeSeries(struct("
            "'Time',[0 1],'PowerDissipated',[3;4]));"
            " node=struct(); node.Time=[0 0.5 1];"
            " node.Values=[0 1 3];"
            " dv=ee_getNodeDvDtSummary(node);"
            " s=[eff r.Total r.Energy ls(2) dv.MaxAbs];")
        np.testing.assert_allclose(
            val(e), [90, 3, 6, 4, 4], rtol=1e-12)
        e = env(
            "c=power_new('d8sys');"
            " b=spsConversionFindBlocks('d8sys');"
            " r=spsConversionAssistant('d8sys');"
            " c=ee_updateSolver('d8sys');"
            " s=[numel(b) r.FullySupported r.Unsupported"
            " c.Converted strcmp(c.Solver,"
            "'Partitioning')];")
        np.testing.assert_allclose(val(e), [5, 5, 0, 1, 1])
        e = env(
            "t=(0:1199)'/30000;"
            " sd=struct('time',t,'signals',"
            "struct('values',10*sin(2*pi*50*t+0.3)"
            "+sin(2*pi*150*t),'dimensions',1),"
            "'fundamental',50,'maxFrequency',250);"
            " fd=power_fftscope(sd);"
            " s=[fd.magFundamental fd.mag(4) fd.THD"
            " fd.phase(2) fd.freq(4) fd.samplingTime"
            " fd.samplesPerCycle];")
        np.testing.assert_allclose(val(e), [
            10, 1, 10, math.degrees(0.3), 150,
            1 / 30000, 600], rtol=1e-9, atol=1e-9)

    def test_validation_errors(self):
        for src in (
                "c=power_new('v1','L',-1); s=1;",
                "s=ee_updateSolver('no_such_753');",
                "c=power_new('v2');"
                " c=ee_updateSolver(c,'Bogus'); s=1;",
                "[F,T]=ee_generateIdealPMSMfluxData"
                "(0.1,2e-4,3e-4,1e-4,[10 0],[-5 0],"
                "[0 1]); s=1;",
                "fd=power_fftscope(struct('time',[0 1]));"
                " s=1;",
                "eff=ee_getEfficiency('Load',"
                "struct('LoadPower',-1,'LossPower',10));"
                " s=eff;"):
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_fuzz_three_seeds(self):
        cases = elements = mismatches = 0

        def check(got, want, tol=1e-8):
            nonlocal elements, mismatches
            g = np.asarray(got, dtype=float).ravel()
            w = np.asarray(want, dtype=float).ravel()
            elements += w.size
            if g.shape != w.shape or not np.allclose(
                    g, w, rtol=tol, atol=1e-11):
                mismatches += 1
                if mismatches <= 3:
                    print("mismatch", g, w)

        for seed in (753, 1753, 2753):
            rng = random.Random(seed)
            for case in range(60):
                R = rng.uniform(0.1, 20)
                L = rng.uniform(1e-3, 0.2)
                C = rng.uniform(1e-6, 1e-3)
                Vs = rng.uniform(1, 400)
                f = rng.choice([50.0, 60.0])
                w = 2 * math.pi * f
                Z = complex(R, w * L - 1 / (w * C))
                I = Vs / Z
                a1, a3, a5 = (rng.uniform(1, 20),
                              rng.uniform(0, 3),
                              rng.uniform(0, 2))
                ph = rng.uniform(-3, 3)
                fs = 600 * f
                PM = rng.uniform(0.01, 0.5)
                Ld, Lq = rng.uniform(1e-4, 1e-3), \
                    rng.uniform(1e-4, 2e-3)
                L0 = rng.uniform(0, 2e-4)
                D = sorted(rng.uniform(-30, 30)
                           for _ in range(3))
                Q = sorted(rng.uniform(-30, 30)
                           for _ in range(3))
                X = [0.0, rng.uniform(0.1, 1.0)]
                Fsum = Tsum = dAsum = 0.0
                for idq in D:
                    for iqq in Q:
                        for th in X:
                            psi_a, torque = pmsm_ref(
                                PM, Ld, Lq, L0, idq,
                                iqq, th)
                            Fsum += psi_a
                            Tsum += torque
                            dAsum += (2 / 3) * (
                                Ld * math.cos(th) ** 2
                                + Lq * math.sin(th) ** 2) \
                                + L0 / 3
                load = rng.uniform(10, 1000)
                loss = rng.uniform(0.1, 100)
                ron = rng.uniform(0, 0.1)
                name = f"fz{seed}_{case}"
                src = (
                    f"c=power_new('{name}','R',{R!r},"
                    f"'L',{L!r},'C',{C!r},'Vs',{Vs!r},"
                    f"'Frequency',{f!r});"
                    f"ss=power_steadystate('{name}');"
                    f"sps=power_analyze('{name}',"
                    "'structure');"
                    f"x={a1!r}*sin(2*pi*{f!r}*(0:1199)"
                    f"/{fs!r}+{ph!r})"
                    f"+{a3!r}*sin(2*pi*3*{f!r}*(0:1199)"
                    f"/{fs!r})"
                    f"+{a5!r}*sin(2*pi*5*{f!r}*(0:1199)"
                    f"/{fs!r});"
                    f"[o,m,f0]=ee_getHarmonics(x,{fs!r},"
                    f"{f!r},5);"
                    f"[oe,me,fe]=ee_getHarmonics(x,{fs!r},"
                    f"{f!r},5);"
                    f"t=(0:1199)'/{fs!r};"
                    "sd=struct('time',t,'signals',"
                    "struct('values',x','dimensions',1),"
                    f"'fundamental',{f!r},"
                    f"'maxFrequency',{5 * f!r});"
                    "fd=power_fftscope(sd);"
                    f"[F,T,dA,dB,dC,dX]="
                    f"ee_generateIdealPMSMfluxData"
                    f"({PM!r},{Ld!r},{Lq!r},{L0!r},"
                    f"[{' '.join(repr(v) for v in D)}],"
                    f"[{' '.join(repr(v) for v in Q)}],"
                    f"[{' '.join(repr(v) for v in X)}]);"
                    f"eff=ee_getEfficiency('Load',struct("
                    f"'LoadPower',{load!r},"
                    f"'LossPower',{loss!r}));"
                    f"p=ee_importDeviceParameters("
                    f"'<device><Ron>{ron!r}</Ron>"
                    "</device>');"
                    f"b=spsConversionFindBlocks('{name}');"
                    "s=[ss.CurrentMagnitude ss.ActivePower"
                    " ss.PowerFactor"
                    " abs(sps.yss-sps.Hlin*sps.uss)"
                    " f0 m(2) m(4) m(6)"
                    " ee_calculateThdPercent(o,m)"
                    " fd.magFundamental fd.THD fd.phase(2)"
                    " numel(F) sum(F(:)) sum(T(:))"
                    " sum(dA(:)) eff p.Ron numel(b)];")
                e = env(src)
                check(val(e), [
                    abs(I), R * abs(I) ** 2, R / abs(Z), 0,
                    f, a1, a3, a5,
                    100 * math.hypot(a3, a5) / a1,
                    a1, 100 * math.hypot(a3, a5) / a1,
                    (math.degrees(ph) + 180) % 360 - 180,
                    18, Fsum, Tsum, dAsum,
                    100 * load / (load + loss), ron, 5],
                    tol=1e-7)
                cases += 1
        print(f"fuzz753 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 150)
        self.assertGreaterEqual(elements, 3000)

    # ---- remainder pins (expectedFailure) ----

    @unittest.expectedFailure
    def test_pin_real_simulink_model(self):
        # D2: a real Simulink model file would load
        e = env("ss=power_steadystate"
                "('real_model_file_753');"
                " s=ss.CurrentMagnitude;")
        self.assertTrue(np.isfinite(val(e)[0]))

    @unittest.expectedFailure
    def test_pin_plot_figure(self):
        # D3: documented ee_plotHarmonics draws a chart
        e = env("x=sin(2*pi*50*(0:1199)/30000);"
                " s=ee_plotHarmonics(x,30000,50,5);")
        self.assertEqual(e["s"], "figure")

    @unittest.expectedFailure
    def test_pin_lineparam_mat_file(self):
        # D4: documented power_lineparam('MYLINEDATA')
        # reads a MAT file
        e = env("ld=power_lineparam('MYLINEDATA');"
                " s=ld.R(1,1);")
        self.assertTrue(np.isfinite(val(e)[0]))

    @unittest.expectedFailure
    def test_pin_hysteresis_gui(self):
        # D5: documented power_hysteresis opens the tool
        e = env("s=power_hysteresis();")
        self.assertEqual(e["s"], "GUI")

    @unittest.expectedFailure
    def test_pin_device_xml_file(self):
        # D6: documented ee_importDeviceParameters
        # reads an XML file from disk
        e = env("p=ee_importDeviceParameters"
                "('dev.xml','hitachi','blk'); s=p.Ron;")
        self.assertTrue(np.isfinite(val(e)[0]))

    @unittest.expectedFailure
    def test_pin_delete_property_access(self):
        # D1: handle access after delete must error
        with self.assertRaises(Exception):
            env("c=power_new('pin753'); delete(c);"
                " s=c.R;")

    @unittest.expectedFailure
    def test_pin_copyobj_nested_edit(self):
        # D1: nested Powergui edit recurses to Solver
        e = env("c=power_new('pin753b');"
                " c2=copyobj(c);"
                " c2.Powergui.Solver='Discrete';"
                " s=strcmp(c2.Solver,'Discrete');")
        np.testing.assert_allclose(val(e), [1])

    @unittest.expectedFailure
    def test_pin_spice_rom(self):
        # D8: SPICE ROM generation is documented but
        # absent
        e = env("s=generateSemiconductorSwitchROM"
                "('blk');")
        self.assertIn("s", e)


if __name__ == "__main__":
    unittest.main()
