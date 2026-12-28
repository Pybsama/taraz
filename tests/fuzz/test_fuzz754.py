#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 754 Simulink Control Design (Lane 2).

Candidates: MATLAB Compiler, Simulink Compiler, Embedded
Coder and GPU Coder are dotted APIs (compiler.*, coder.*,
gpucoder.*); MATLAB Report Generator, Simulink Report
Generator, System Composer, AUTOSAR Blockset, Simulink
Design Optimization and Model-Based Calibration Toolbox
are dotted too (mlreportgen.*, rptgen.*,
systemcomposer.*, autosar.*, sdo.*, mbcmodel.*) with
fewer than twenty absent documented plain names; Simscape
Fluids, Simscape Driveline and Simscape Battery are
block/dotted APIs with fewer than twenty absent
documented plain names.  All eight groups were rejected
and Simulink Control Design was chosen, never fuzzed
before: 29 absent documented plain names, absence
verified against mr.BUILTINS before building (total 6028
at the check, moving with parallel lanes); this file
adds exactly 29.  Contracts from the official MathWorks
reference: opspec=operspec(mdl); op=findop(mdl,opspec);
opsim=findop(mdl,10); io(1)=linio('mdl/Controller',1,
'input'); sys=linearize(mdl,op,io);
sysest=frestimate(mdl,io,input); st=slTuner(mdl,
{'C1','C2'}); addPoint/addOpening/removeOpening on
slLinearizer; getstatestruct/getinputstruct with time 0;
fastRestartForLinearAnalysis(model,'on').  No real
Simulink engine: a simulated struct two-state nonlinear
plant (dx1=-a*x1-d*x1^3+b*u, dx2=-e*x2+f*x1,
y=g*x2+h*u) with Newton trim, RK4 snapshot, analytic
Jacobian, exact frequency response and loop sensitivity
peak.  Seeded fuzz (three seeds) compares against
independent references below (SciPy fsolve for trim,
solve_ivp for snapshot, closed forms elsewhere).
Deviations D1-D8 in fuzz754-fa.md, all pinned
expectedFailure at step 754; step 757
(ext_compat757.py) half-fixed D1-D5 and D8, so
those six pins were removed there and D6/D7
remain pinned below.
"""
import math
import random
import unittest

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import fsolve

import mr

NAMES = ("operspec operpoint findop findopOptions "
         "initopspec addoutputspec getStateIndex "
         "getInputIndex getOutputIndex getinputstruct "
         "getstatestruct linio getlinio linearize "
         "linearizeOptions slLinearizer addPoint "
         "addOpening removeOpening frestimate "
         "frestimateOptions fastRestartForLinearAnalysis "
         "slTuner addBlock removeBlock writeBlockValue "
         "evalGoal viewGoal ssInterpolant").split()
REJECTED = ("OperSpec findOp linearise sllinearizer "
            "frEstimate addpoint getLinIO operspecs "
            "findopoptions linIO sltuner evalgoal").split()


def env(src):
    return mr.run_source(src).env


def val(e, k="s"):
    return np.asarray(e[k], dtype=float).ravel()


class TestFuzz754(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NAMES), 29)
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
        # documented trim -> linio -> linearize flow;
        # default plant a=1,b=1,d=0.1,e=2,f=1,g=1,h=0,
        # u=2 gives x1 solving x1+0.1*x1^3=2
        x1 = fsolve(lambda x: x + 0.1 * x ** 3 - 2,
                    [1.0])[0]
        e = env("spec=operspec('watertank');"
                " spec.KnownU=1; spec.U=2;"
                " opOpts=findopOptions('DisplayReport',"
                "'off');"
                " op=findop('watertank',spec,opOpts);"
                " io1=linio('watertank/PID Controller',1,"
                "'input');"
                " io2=linio('watertank/Water-Tank System',"
                "1,'openoutput');"
                " sys=linearize('watertank',op,io1);"
                " xs=getstatestruct(op);"
                " us=getinputstruct(op);"
                " fr=frestimate('watertank',op,[0 1]);"
                " s=[op.X op.Y sys.A(1,1) sys.DCGain"
                " xs.time us.time us.values"
                " fr.Magnitude strcmp(io2.IOType,"
                "'openoutput')];")
        np.testing.assert_allclose(val(e), [
            x1, x1 / 2, x1 / 2, -(1 + 0.3 * x1 ** 2),
            1 / ((1 + 0.3 * x1 ** 2) * 2),
            0, 0, 2,
            1 / ((1 + 0.3 * x1 ** 2) * 2),
            abs(1 / ((1j + 1 + 0.3 * x1 ** 2)
                     * (1j + 2))), 1],
            rtol=1e-9, atol=1e-12)
        # snapshot at t=0 returns the initial state
        e = env("spec=operspec('plant');"
                " spec.X=[1 -1]; spec.U=0.5;"
                " op=findop(spec,0); s=[op.X op.U];")
        np.testing.assert_allclose(val(e), [1, -1, 0.5],
                                   rtol=1e-12)
        # validation errors
        for src in (
                "spec=operspec('plant','a',-1); s=1;",
                "io=linio('plant/C',1,'bogus'); s=io.Port;",
                "io=linio('plant/C',0,'input'); s=io.Port;",
                "o=findopOptions('DisplayReport','maybe');"
                " s=1;",
                "spec=operspec('plant'); spec.KnownU=1;"
                " spec.U=1; spec.KnownY=1; spec.Y=99;"
                " op=findop(spec); s=op.Y;",
                "fr=frestimate('plant',[-1 1]); s=1;",
                "s=ssInterpolant([0 0 1],[1 2 3],0.5);",
                "st=slTuner('plant',{'C1'});"
                " st=removeBlock(st,'C9'); s=1;",
                "sllin=slLinearizer('plant');"
                " sllin=removeOpening(sllin,'e'); s=1;",
                "[f,peak]=evalGoal(-1,"
                "slTuner('plant',{'C1'})); s=f;"):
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
                    g, w, rtol=tol, atol=1e-10):
                mismatches += 1
                if mismatches <= 3:
                    print("mismatch", g, w)

        for seed in (754, 1754, 2754):
            rng = random.Random(seed)
            for case in range(90):
                a = rng.uniform(0.2, 3)
                b = rng.uniform(0.2, 3) \
                    * rng.choice([-1, 1])
                d = rng.uniform(0, 1)
                e_ = rng.uniform(0.2, 4)
                f = rng.uniform(0.2, 3) \
                    * rng.choice([-1, 1])
                g = rng.uniform(0.2, 3) \
                    * rng.choice([-1, 1])
                # h sign aligned so the known-output trim
                # cubic is monotone (unique steady state)
                h = rng.uniform(0, 0.5) * (1 if b * f * g > 0
                                           else -1)
                u = rng.uniform(-3, 3)
                # trim reference: SciPy fsolve
                sol = fsolve(
                    lambda z: [a * z[0] + d * z[0] ** 3
                               - b * u,
                               e_ * z[1] - f * z[0]],
                    [0.0, 0.0])
                x1, x2 = sol
                y = g * x2 + h * u
                a11 = -(a + 3 * d * x1 ** 2)
                dc = g * f * b / ((a + 3 * d * x1 ** 2)
                                  * e_) + h
                freqs = [rng.uniform(0, 20)
                         for _ in range(5)]
                resp = [g * f * b / ((1j * w - a11)
                                     * (1j * w + e_)) + h
                        for w in freqs]
                # snapshot reference: SciPy solve_ivp
                x0 = [rng.uniform(-2, 2),
                      rng.uniform(-2, 2)]
                t_snap = rng.uniform(0.1, 1.5)

                def rhs(t, x):
                    return [-a * x[0] - d * x[0] ** 3
                            + b * u,
                            -e_ * x[1] + f * x[0]]

                snap = solve_ivp(rhs, [0, t_snap], x0,
                                 rtol=1e-11,
                                 atol=1e-13).y[:, -1]
                # sensitivity peak on the documented grid
                K = rng.uniform(0.1, 5) \
                    * rng.choice([-1, 1])
                bound = rng.uniform(0.5, 3)
                wgrid = np.logspace(-2, 2, 401)
                H = g * f * b / ((1j * wgrid - a11)
                                 * (1j * wgrid + e_)) + h
                peak = float(np.max(
                    np.abs(1.0 / (1.0 + K * H))))
                # ssInterpolant vs NumPy interp
                grid = np.cumsum(
                    [rng.uniform(0.1, 1) for _ in range(5)])
                vals = [rng.uniform(-5, 5)
                        for _ in range(5)]
                xq = [rng.uniform(grid[0] - 0.5,
                                  grid[-1] + 0.5)
                      for _ in range(3)]
                params = (f"'a',{a!r},'b',{b!r},'d',{d!r},"
                          f"'e',{e_!r},'f',{f!r},'g',{g!r},"
                          f"'h',{h!r}")
                src = (
                    f"spec=operspec('plant',{params});"
                    f"spec.KnownU=1; spec.U={u!r};"
                    "op=findop('plant',spec);"
                    "spec2=operspec('plant'," + params + ");"
                    f"spec2.KnownY=1; spec2.Y={y!r};"
                    "op2=findop(spec2);"
                    "sys=linearize('plant',op);"
                    f"fr=frestimate('plant',op,"
                    f"[{' '.join(repr(w) for w in freqs)}]);"
                    f"spec3=operspec('plant',{params});"
                    f"spec3.X=[{x0[0]!r} {x0[1]!r}];"
                    f"spec3.U={u!r};"
                    f"ops=findop(spec3,{t_snap!r});"
                    f"st=slTuner('plant',{{'C1'}},{params},"
                    f"'K',{K!r}); st.U={u!r};"
                    f"[gf,gpeak]=evalGoal({bound!r},st);"
                    "sllin=addPoint(slLinearizer('plant'),"
                    "{'y','u'});"
                    "sllin=addOpening(sllin,'e');"
                    "sllin=removeOpening(sllin,'e');"
                    "st2=addBlock(st,'C2');"
                    "st2=removeBlock(st2,'C2');"
                    f"iv=ssInterpolant("
                    f"[{' '.join(repr(z) for z in grid)}],"
                    f"[{' '.join(repr(z) for z in vals)}],"
                    f"[{' '.join(repr(z) for z in xq)}]);"
                    "s=[op.X op.Y op2.X op2.U"
                    " sys.A(1,1) sys.A(1,2) sys.A(2,1)"
                    " sys.A(2,2) sys.B(1) sys.C(2) sys.D"
                    " sys.Poles sys.DCGain"
                    " fr.Magnitude fr.Phase ops.X"
                    " gf gpeak sllin.NumPoints"
                    " sllin.NumOpenings st2.NumBlocks iv];")
                e = env(src)
                check(val(e), [
                    x1, x2, y, x1, x2, u,
                    a11, 0, f, -e_, b, g, h,
                    *sorted([a11, -e_]), dc,
                    *[abs(r) for r in resp],
                    *[math.atan2(r.imag, r.real)
                      for r in resp],
                    *snap, peak / bound, peak,
                    2, 0, 1,
                    *np.interp(xq, grid, vals)],
                    tol=1e-7)
                cases += 1
        print(f"fuzz754 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 250)
        self.assertGreaterEqual(elements, 3000)

    # ---- D1-D8 pins (expectedFailure) ----






    @unittest.expectedFailure
    def test_d6_viewgoal_figure(self):
        # documented viewGoal plots the tuning goal;
        # simulated core returns the goal value, no figure
        e = env("s=viewGoal(2,slTuner('plant',{'C1'}));"
                " s=class(s);")
        self.assertEqual(e["s"], "figure")

    @unittest.expectedFailure
    def test_d7_ssinterpolant_object(self):
        # documented ssInterpolant builds an LPV model
        # object from a model array; simulated core
        # evaluates a scalar interpolation directly
        e = env("v=ssInterpolant([0 1 2],[0 10 30],0.5);"
                " s=class(v);")
        self.assertEqual(e["s"], "ssInterpolant")



if __name__ == "__main__":
    unittest.main()
