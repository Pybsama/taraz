#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 750 Simscape Electrical (Lane 2).

Candidates: MATLAB Coder, Simulink Test, Requirements
Toolbox and SoC Blockset are dotted APIs (coder.*,
sltest.*, slreq.*, soc.*) with fewer than twenty absent
documented plain names; Simulink Design Verifier,
Polyspace, Simscape Multibody, Mixed-Signal Blockset,
Signal Integrity Toolbox, Wireless HDL Toolbox, Vehicle
Dynamics Blockset and Simulink Real-Time give fewer than
twenty absent documented plain names.  All eight were
rejected and Simscape Electrical was chosen, never fuzzed
before: 26 absent documented plain names, absence
verified against mr.BUILTINS before building (total 5984
at the check, moving with parallel lanes); this file
adds exactly 26.  Contracts from the official MathWorks
reference: power_analyze('sys','structure') returns sps
with circuit/states/A/Hlin and yss=Hlin*uss;
power_lineparam('new') returns default geometry and
power_lineparam(LDATA) adds R/L/C per km, units default
metric; [harmonicOrder,harmonicMagnitude,
fundamentalFrequency]=ee_getHarmonics(node);
thdPercent=ee_calculateThdPercent(harmonicOrder,
harmonicMagnitude); [F,T,...]=
ee_generateIdealPMSMfluxData(PM,Ld,Lq,L0,D,Q,X).  No
real Simscape/Simulink engine: a simulated struct series
RLC circuit with an analytic core (exact state space,
steady phasor, two-bus Newton load flow, image-method /
Carson line RLC, coaxial cable RLC, Goertzel harmonics
and THD, Foster-to-Cauer continued fraction, ideal PMSM
inverse-Park flux).  Seeded fuzz (three seeds) compares
against independent references below (SciPy fsolve for
load flow, closed forms elsewhere).  Deviations D1-D8
in fuzz750-fa.md; step 753 removed the D1, D2, D7
and D8 pins, and the D3, D4, D5 and D6 pins remain
expectedFailure.
"""
import math
import random
import unittest

import numpy as np
from scipy.optimize import fsolve

import mr

NAMES = ("power_new power_analyze power_statespace "
         "power_steadystate power_init power_initstates "
         "power_loadflow power_report power_customize "
         "power_lineparam power_cableparam "
         "power_hysteresis ee_getHarmonics "
         "ee_calculateThdPercent ee_plotHarmonics "
         "ee_getEfficiency ee_getPowerLossSummary "
         "ee_getPowerLossTimeSeries ee_getCauerFromFoster "
         "ee_generateIdealPMSMfluxData "
         "ee_calculateFluxPartialDerivatives "
         "ee_getNodeDvDtSummary ee_getNodeDvDtTimeSeries "
         "ee_getBillOfMaterials ee_comtradeDataset "
         "ee_importDeviceParameters").split()
REJECTED = ("Power_New powerAnalyze ee_getharmonics "
            "ee_calculateTHDPercent power_loadFlow "
            "ee_getefficiency power_lineParam "
            "power_cableParam ee_plotHarmonic "
            "ee_getHarmonic power_steadystate2 "
            "ee_getPowerLossSummaries").split()
EPS0 = 8.8541878128e-12


def env(src):
    return mr.run_source(src).env


def val(e, k="s"):
    return np.asarray(e[k], dtype=float).ravel()


class TestFuzz750(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NAMES), 26)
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
        # documented sps structure fields and Hlin relation
        e = env("c=power_new('sys','R',2,'L',0.01,"
                "'C',1e-4,'Vs',10,'Frequency',50);"
                " sps=power_analyze(c,'structure');"
                " ss=power_steadystate(c);"
                " ld=power_lineparam('new');"
                " s=[strcmp(sps.circuit,'sys')"
                " strcmp(sps.states{1},'Il_L')"
                " abs(sps.yss-sps.Hlin*sps.uss)"
                " ss.ResonantFrequency"
                " strcmp(ld.units,'metric')"
                " ld.frequency ld.groundResistivity];")
        np.testing.assert_allclose(val(e), [
            1, 1, 0, 1 / (2 * math.pi * math.sqrt(1e-6)),
            1, 60, 100], rtol=1e-9, atol=1e-12)
        # documented harmonic/THD flow on a known signal
        e = env("t=(0:599)/30000;"
                " x=10*sin(2*pi*50*t)+sin(2*pi*150*t)"
                "+0.5*sin(2*pi*250*t);"
                " [o,m,f]=ee_getHarmonics(x,30000,50,5);"
                " s=[m ee_calculateThdPercent(o,m) f];")
        np.testing.assert_allclose(val(e), [
            0, 10, 0, 1, 0, 0.5,
            100 * math.sqrt(1.25) / 10, 50],
            rtol=1e-9, atol=1e-9)
        # hysteresis remanence/coercivity interpolation
        e = env("h=power_hysteresis([-2 -1 0 1 2],"
                "[-1 -0.8 0.2 0.9 1]);"
                " s=[h.SaturationFlux h.Remanence"
                " h.Coercivity];")
        np.testing.assert_allclose(
            val(e), [1, 0.2, -0.2], rtol=1e-12)
        # validation errors
        for src in (
                "c=power_new('sys','L',-1); s=1;",
                "c=power_new(); s=power_analyze(c,'bogus');",
                "s=ee_calculateThdPercent([3 5],[1 1]);",
                "s=ee_getEfficiency(-1,10);",
                "[Rc,Cc]=ee_getCauerFromFoster([1 -2],"
                "[0.1 0.2]); s=1;",
                "ld=power_lineparam('new'); ld.Spacing=100;"
                " ld=power_lineparam(ld); s=1;",
                "s=ee_importDeviceParameters('dev.xml');",
                "d=ee_comtradeDataset('rec.cfg'); s=1;",
                "c=power_new(); c.LoadP=50;"
                " lf=power_loadflow(c); s=1;",
                "[F,T]=ee_generateIdealPMSMfluxData"
                "(0.1,-1,3e-4,1e-4,10,5,0.3); s=T;"):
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

        for seed in (750, 1750, 2750):
            rng = random.Random(seed)
            for case in range(90):
                R = rng.uniform(0.1, 20)
                L = rng.uniform(1e-3, 0.2)
                C = rng.uniform(1e-6, 1e-3)
                Vs = rng.uniform(1, 400)
                f = rng.choice([50.0, 60.0])
                w = 2 * math.pi * f
                Z = complex(R, w * L - 1 / (w * C))
                I = Vs / Z
                Vc = I / (1j * w * C)
                # two-bus load flow, SciPy reference
                V1 = rng.uniform(0.95, 1.05)
                lr, lx = rng.uniform(0.001, 0.03), \
                    rng.uniform(0.01, 0.08)
                P, Q = rng.uniform(0.05, 0.8), \
                    rng.uniform(-0.2, 0.4)
                Zl, S = complex(lr, lx), complex(P, Q)

                def resid(x):
                    V2 = complex(x[0], x[1])
                    p = V2 * np.conj((V1 - V2) / Zl) - S
                    return [p.real, p.imag]

                sol = fsolve(resid, [V1, 0.0],
                             full_output=False)
                V2 = complex(sol[0], sol[1])
                Il = (V1 - V2) / Zl
                # line geometry
                r_km = rng.uniform(0.01, 0.2)
                gmr = rng.uniform(0.005, 0.02)
                rad = gmr * rng.uniform(1.1, 1.6)
                sp = rng.uniform(3, 9)
                h = rng.uniform(12, 30)
                r_earth = 9.8696e-4 * f
                Pmat = np.full(
                    (3, 3), math.log(2 * h / sp)
                    / (2 * math.pi * EPS0))
                np.fill_diagonal(
                    Pmat, math.log(2 * h / rad)
                    / (2 * math.pi * EPS0))
                Cline = np.linalg.inv(Pmat) * 1000
                # cable
                rc = rng.uniform(0.005, 0.03)
                ri = rc * rng.uniform(1.5, 4)
                rho, er = 1.68e-8, rng.uniform(2, 4)
                ratio = math.log(ri / rc)
                # harmonics: fundamental + 3rd + 5th
                a1, a3, a5 = (rng.uniform(1, 20),
                              rng.uniform(0, 3),
                              rng.uniform(0, 2))
                ph = rng.uniform(-3, 3)
                fs = 600 * f
                thd = 100 * math.hypot(a3, a5) / a1
                # losses / efficiency
                losses = [rng.uniform(0, 5)
                          for _ in range(4)]
                dt = rng.uniform(0.01, 1)
                pout = rng.uniform(10, 1000)
                ploss = rng.uniform(0.1, 100)
                # Foster thermal, 3 stages
                Rf = [rng.uniform(0.2, 3) for _ in range(3)]
                Cf = [rng.uniform(0.01, 1)
                      for _ in range(3)]
                # PMSM
                PM = rng.uniform(0.01, 0.5)
                Ld, Lq = rng.uniform(1e-4, 1e-3), \
                    rng.uniform(1e-4, 2e-3)
                idq = rng.uniform(-20, 20)
                iqq = rng.uniform(-20, 20)
                th = rng.uniform(-3, 3)
                psi_d, psi_q = PM + Ld * idq, Lq * iqq
                F = [psi_d * math.cos(th + k)
                     - psi_q * math.sin(th + k)
                     for k in (0, -2 * math.pi / 3,
                               2 * math.pi / 3)]
                T = 1.5 * (psi_d * iqq - psi_q * idq)
                # dv/dt
                v = [rng.uniform(-10, 10) for _ in range(5)]
                dv = np.diff(v) / dt
                src = (
                    f"c=power_new('sys','R',{R!r},'L',{L!r},"
                    f"'C',{C!r},'Vs',{Vs!r},"
                    f"'Frequency',{f!r});"
                    f"c.SlackVoltage={V1!r};"
                    f"c.LineR={lr!r}; c.LineX={lx!r};"
                    f"c.LoadP={P!r}; c.LoadQ={Q!r};"
                    "[A,B,Cm,D]=power_statespace(c);"
                    "ss=power_steadystate(c);"
                    "x0=power_initstates(c);"
                    "lf=power_loadflow(c);"
                    "ld=power_lineparam('new');"
                    f"ld.ResistancePerKm={r_km!r};"
                    f"ld.GMR={gmr!r}; ld.Radius={rad!r};"
                    f"ld.Spacing={sp!r}; ld.Height={h!r};"
                    f"ld.frequency={f!r};"
                    "ld=power_lineparam(ld);"
                    "cd=power_cableparam('new');"
                    f"cd.ConductorRadius={rc!r};"
                    f"cd.InsulationRadius={ri!r};"
                    f"cd.RelativePermittivity={er!r};"
                    "cd=power_cableparam(cd);"
                    f"t=(0:599)/{fs!r};"
                    f"x={a1!r}*sin(2*pi*{f!r}*t+{ph!r})"
                    f"+{a3!r}*sin(2*pi*3*{f!r}*t)"
                    f"+{a5!r}*sin(2*pi*5*{f!r}*t);"
                    f"[o,m,f0]=ee_getHarmonics(x,{fs!r},"
                    f"{f!r},5);"
                    f"losses=[{' '.join(repr(z) for z in losses)}];"
                    f"ls=ee_getPowerLossSummary(losses,"
                    f"{dt!r});"
                    f"[Rc,Cc]=ee_getCauerFromFoster("
                    f"[{' '.join(repr(z) for z in Rf)}],"
                    f"[{' '.join(repr(z) for z in Cf)}]);"
                    f"[F,T]=ee_generateIdealPMSMfluxData("
                    f"{PM!r},{Ld!r},{Lq!r},1e-4,{idq!r},"
                    f"{iqq!r},{th!r});"
                    f"dv=ee_getNodeDvDtTimeSeries("
                    f"[{' '.join(repr(z) for z in v)}],"
                    f"{dt!r});"
                    "s=[A(1,1) A(1,2) A(2,1) B(1) Cm(1)"
                    " ss.ResonantFrequency ss.QualityFactor"
                    " ss.CurrentMagnitude ss.ActivePower"
                    " ss.PowerFactor x0 lf.VoltageMagnitude"
                    " lf.VoltageAngle lf.ActiveLoss"
                    " ld.R(1,1) ld.R(1,2) ld.L(1,1)"
                    " ld.L(1,2) ld.C(1,1) ld.C(1,2)"
                    " cd.R cd.L cd.C m"
                    " ee_calculateThdPercent(o,m)"
                    f" ee_getEfficiency({pout!r},{ploss!r})"
                    " ls.Energy ls.Max sum(Rc) F T dv];")
                e = env(src)
                check(val(e), [
                    -R / L, -1 / L, 1 / C, 1 / L, R,
                    1 / (2 * math.pi * math.sqrt(L * C)),
                    math.sqrt(L / C) / R, abs(I),
                    R * abs(I) ** 2, R / abs(Z),
                    I.real, Vc.real, abs(V2),
                    math.atan2(V2.imag, V2.real),
                    lr * abs(Il) ** 2,
                    r_km + r_earth, r_earth,
                    2e-4 * math.log(2 * h / gmr),
                    2e-4 * math.log(2 * h / sp),
                    Cline[0, 0], Cline[0, 1],
                    rho / (math.pi * rc ** 2) * 1000,
                    2e-7 * ratio * 1000,
                    2 * math.pi * EPS0 * er / ratio * 1000,
                    0, a1, 0, a3, 0, a5, thd,
                    100 * pout / (pout + ploss),
                    sum(losses) * dt, max(losses),
                    sum(Rf), *F, T, *dv])
                # Cauer impedance == Foster impedance
                Rc = val(e, "Rc")
                Cc = val(e, "Cc")
                for wtest in (0.3, 3.0, 30.0):
                    s_ = 1j * wtest
                    zf = sum(r / (1 + s_ * r * c)
                             for r, c in zip(Rf, Cf))
                    zc = 0j
                    for r, c in zip(Rc[::-1], Cc[::-1]):
                        zc = 1 / (s_ * c + 1 / (r + zc))
                    check([zc.real, zc.imag],
                          [zf.real, zf.imag], tol=1e-7)
                cases += 1
        print(f"fuzz750 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 250)
        self.assertGreaterEqual(elements, 3000)

    # ---- D1-D8 pins (expectedFailure) ----

    def test_d1_model_class(self):
        # documented power_new creates a Simulink model
        e = env("c=power_new('sys'); s=class(c);")
        self.assertEqual(e["s"], "Simulink.BlockDiagram")

    def test_d2_model_name(self):
        # documented power_steadystate('sys') reads a model;
        # simulated core needs the circuit struct
        e = env("ss=power_steadystate('sys');"
                " s=ss.CurrentMagnitude;")
        self.assertTrue(np.isfinite(val(e)[0]))

    @unittest.expectedFailure
    def test_d3_plot_figure(self):
        # documented ee_plotHarmonics draws a bar chart
        e = env("x=sin(2*pi*50*(0:599)/30000);"
                " s=ee_plotHarmonics(x,30000,50,5);")
        self.assertEqual(e["s"], "figure")

    @unittest.expectedFailure
    def test_d4_lineparam_file(self):
        # documented power_lineparam('MYLINEDATA') reads a
        # MAT file; simulated core rejects file names
        e = env("ld=power_lineparam('MYLINEDATA');"
                " s=ld.R(1,1);")
        self.assertTrue(np.isfinite(val(e)[0]))

    @unittest.expectedFailure
    def test_d5_hysteresis_gui(self):
        # documented power_hysteresis opens the design tool
        e = env("s=power_hysteresis();")
        self.assertEqual(e["s"], "GUI")

    @unittest.expectedFailure
    def test_d6_device_xml(self):
        # documented ee_importDeviceParameters reads an
        # XML data sheet; simulated core rejects files
        e = env("p=ee_importDeviceParameters('dev.xml');"
                " s=p.Ron;")
        self.assertTrue(np.isfinite(val(e)[0]))

    def test_d7_pmsm_grid(self):
        # documented ee_generateIdealPMSMfluxData takes
        # current/angle grids and returns 3-D/4-D data;
        # simulated core is scalar dq only
        e = env("[F,T]=ee_generateIdealPMSMfluxData"
                "(0.1,2e-4,3e-4,1e-4,[-10 0 10],"
                "[-5 0 5],[0 1]); s=numel(F);")
        self.assertGreater(val(e)[0], 3)

    def test_d8_bom_model_name(self):
        # documented ee_getBillOfMaterials reads a model;
        # simulated core needs the circuit struct
        e = env("b=ee_getBillOfMaterials('sys');"
                " s=b.Total;")
        self.assertTrue(np.isfinite(val(e)[0]))


if __name__ == "__main__":
    unittest.main()
