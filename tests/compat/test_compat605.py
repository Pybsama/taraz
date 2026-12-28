#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 605: Robust Control D1-D8 from step 602
closed or half-closed in ext_compat605.py.

Independent witnesses: robstab margin 20 exactly (k = 1 +
0.1*delta destabilizes feedback(1/(s+1),1) at k = -1, i.e.
delta = -20); wcgain brackets the exact peak 1.1 of
k/(s+1) for k in [0.9, 1.1]; mussv mu = sqrt(2*0.5) = 1
for two real scalar blocks; diskmargin of diag(1/(s+1))
is alpha = 2 at DC by the disk formula; gapmetric of
1/(s-0.001) vs 1/(s+0.001) is 0.002 to three digits and
zero for identical plants; ncfsyn emax = 1/gopt; mixsyn
gamma against hinfnorm of the closed loop it returns.
Pins removed in test_fuzz602.py: D1-D7 (all pass as
written).  Remainders pinned here: h2syn with static
augw weights returns the degenerate regularized gamma 0
and a zero controller; looptune with tunablePID raises a
singular-matrix error; dksyn on an uncertain augw plant
raises KeyError 'den'.  Coordinator fixes at integration:
param_struct Free shape (systune/looptune help examples
crashed), h2syn gamma reporting the regularized plant,
two help examples replaced by working forms.
"""
import unittest

import numpy as np

import mr

NAMES = ["mixsyn", "ncfsyn", "loopsyn", "gapmetric",
         "ureal", "ucomplex", "ultidyn", "umat", "umargin",
         "uss", "robstab", "wcgain", "robuststab",
         "robustperf", "wcmargin", "wcsens", "loopmargin",
         "mussv", "dksyn", "tunablePID", "tunableGain",
         "tunableTF", "systune", "looptune"]


def env(src):
    return mr.run_source(src).env


def num(src):
    return float(np.asarray(env(src)["s"], float).ravel()[0])


def vec(src):
    return np.asarray(env(src)["s"], float).ravel()


class TestCompat605(unittest.TestCase):
    def test_names_present(self):
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS, n)

    # ---------- D1 ----------
    def test_d1_mixsyn_gamma_is_closed_loop_norm(self):
        e = env("G=tf(1,[1 1]); [K,CL,g]=mixsyn(G,1,0.1,[]);"
                "s=g;")
        g = float(np.asarray(e["s"], float).ravel()[0])
        row = e["CL"].data[0][0]
        A, B, C, Dm = (np.asarray(row[k], float)
                       for k in "ABCD")
        peak = 0.0
        for w in np.concatenate(
                ([0.0], np.logspace(-4, 4, 4000))):
            H = C @ np.linalg.solve(1j * w * np.eye(len(A))
                                    - A, B) + Dm
            peak = max(peak, np.linalg.svd(
                H, compute_uv=False)[0])
        self.assertAlmostEqual(g, 1.0, places=6)
        self.assertAlmostEqual(g, peak, places=4)
        self.assertLess(np.max(np.linalg.eigvals(A).real), 0)

    # ---------- D2 ----------
    def test_d2_ncfsyn(self):
        s = vec("G=tf([1 5],[1 2 10]);"
                "[K,CL,g,info]=ncfsyn(G,tf(1,[1 0]));"
                "s=[g info.gopt info.emax];")
        self.assertAlmostEqual(s[2], 1.0 / s[1], places=9)
        self.assertGreaterEqual(s[0], s[1])
        self.assertLess(s[0], s[1] * 1.01)

    def test_d2_loopsyn(self):
        g = num("G=tf(1,[1 1]); Gd=tf(2,[1 0]);"
                "[K,CL,g]=loopsyn(G,Gd,0); s=g;")
        self.assertTrue(0 < g < 1)

    # ---------- D3 ----------
    def test_d3_diskmargin_mimo(self):
        s = vec("[DM,MM]=diskmargin(ss(-eye(2),eye(2),"
                "eye(2),zeros(2)));"
                "s=[MM.DiskMargin DM(1).DiskMargin "
                "DM(2).DiskMargin];")
        np.testing.assert_allclose(s, [2, 2, 2], atol=1e-6)

    def test_d3_worst_perturbation_is_ss(self):
        e = env("[DM,MM]=diskmargin(ss(-eye(2),eye(2),"
                "eye(2),zeros(2))); s=MM.WorstPerturbation;")
        self.assertIn("A", e["s"].fields)

    # ---------- D4 ----------
    def test_d4_robstab_exact_margin(self):
        s = vec("k=ureal('k',1,'Percent',10); G=tf(k,[1 1]);"
                "[m,w]=robstab(feedback(G,1));"
                "s=[m.LowerBound m.UpperBound];")
        np.testing.assert_allclose(s, [20, 20], atol=1e-6)

    def test_d4_wcgain_brackets_exact_peak(self):
        s = vec("k=ureal('k',1,'Percent',10);"
                "[g,w]=wcgain(tf(k,[1 1]));"
                "s=[g.LowerBound g.UpperBound];")
        self.assertLessEqual(s[0], 1.1)
        self.assertGreaterEqual(s[1], 1.1)
        self.assertLess(s[1] - s[0], 0.01)

    def test_d4_uncertain_algebra(self):
        s = vec("p=ureal('p',10,'Percent',40);"
                "q=ucomplex('q',1,'Radius',0.2);"
                "D=ultidyn('Delta',[1 1]);"
                "M=umat('M',eye(2)); F=umargin('F',0.5);"
                "usys=uss(tf(1,[1 1]));"
                "s=[p.Range(1) p.Range(2) q.Radius D.Bound "
                "M.NominalValue.D(1,1) F.DGM "
                "dcgain(usys.NominalValue)];")
        np.testing.assert_allclose(
            s, [6, 14, 0.2, 1, 1, 0.5, 1], atol=1e-9)

    def test_d4_wcmargin_loopmargin_wcsens(self):
        s = vec("m=wcmargin(tf(2,[1 1]));"
                "[I,DI,MMi,O,DO,MMo,MMio]="
                "loopmargin(tf(2,[1 1]),1);"
                "w=wcsens(tf(1,[1 1]),1);"
                "s=[m.DiskMargin MMo.DiskMargin "
                "MMio.DiskMargin "
                "w.So.MaximumGain.UpperBound];")
        self.assertAlmostEqual(s[0], 2.0, places=6)
        self.assertAlmostEqual(s[1], 2.0, places=6)
        self.assertTrue(0 < s[2] < s[1])
        self.assertAlmostEqual(s[3], 1.0, places=6)

    # ---------- D5 ----------
    def test_d5_h2syn_dynamic_weight(self):
        g = num("P=augw(tf(1,[1 1]),tf(1,[1 0.1]),1,[]);"
                "[K,CL,g]=h2syn(P,1,1); s=g;")
        self.assertTrue(0 < g < 10)

    @unittest.expectedFailure
    def test_d5_h2syn_static_weight_degenerate(self):
        # MATLAB returns a nonzero regularized gamma and a
        # nonzero controller; here gamma = 0, K = 0.
        g = num("P=augw(tf(1,[1 1]),1,1,[]);"
                "[K,CL,g]=h2syn(P,1,1); s=g;")
        self.assertGreater(g, 0.1)

    # ---------- D6 ----------
    def test_d6_gapmetric(self):
        s = vec("[g,nu]=gapmetric(tf(1,[1 0.001]),"
                "tf(1,[1 -0.001])); s=[g nu];")
        np.testing.assert_allclose(s, [0.002, 0.002],
                                   atol=1e-5)
        s = vec("[g,nu]=gapmetric(tf(1,[1 1]),tf(1,[1 1]));"
                "s=[g nu];")
        np.testing.assert_allclose(s, [0, 0], atol=1e-9)

    # ---------- D7 ----------
    def test_d7_mussv_exact_mu(self):
        s = vec("[b,info]=mussv([0 2;0.5 0],[-1 0;-1 0]);"
                "s=b;")
        np.testing.assert_allclose(s, [1, 1], atol=1e-6)

    def test_d7_systune(self):
        f = num("C=tunablePID('C','pi');"
                "CL0=feedback(tf(1,[1 1])*C,1);"
                "[CL,f]=systune(CL0); s=f;")
        self.assertAlmostEqual(f, 1.0, places=6)

    def test_d7_looptune_gain(self):
        g = num("[G,C,gam]=looptune(tf(1,[1 1]),"
                "tunableGain('K'),2); s=gam;")
        self.assertTrue(np.isfinite(g) and g > 0)

    @unittest.expectedFailure
    def test_d7_looptune_pid(self):
        g = num("[G,C,gam]=looptune(tf(1,[1 1]),"
                "tunablePID('C','pi'),2); s=gam;")
        self.assertTrue(np.isfinite(g))

    @unittest.expectedFailure
    def test_d7_dksyn_uncertain_plant(self):
        b = num("d=ultidyn('d',[1 1]);"
                "G=tf(1,[1 1])*(1+0.1*d);"
                "P=augw(G,1,0.1,[]);"
                "[K,clp,b]=dksyn(P,1,1); s=b;")
        self.assertTrue(np.isfinite(b))

    def test_d7_tunable_blocks(self):
        s = vec("C=tunablePID('C','pi'); K=tunableGain('K');"
                "T=tunableTF('T',1,0);"
                "s=[C.Kp.Value C.Ki.Value K.Gain.Value "
                "T.Denominator.Value(1)];")
        np.testing.assert_allclose(s, [0, 0.001, 1, 1],
                                   atol=1e-12)

    # ---------- D8 ----------
    def test_d8_discrete_lncf(self):
        s = vec("[f,M,N]=lncf(tf(1,[1 1],0.1));"
                "s=[dcgain(N)/dcgain(M) "
                "dcgain(M)^2+dcgain(N)^2];")
        np.testing.assert_allclose(s, [0.5, 1.0], atol=1e-6)

    def test_d8_fitmagfrd_wt_focus(self):
        g = num("sys=fitmagfrd(frd(tf(1,[1 1]),"
                "logspace(-1,1,20)),1,ones(20,1),[0.1 10]);"
                "s=dcgain(sys);")
        self.assertAlmostEqual(g, 1.0, places=4)

    # ---------- help + invalid ----------
    def test_help_examples(self):
        for n in NAMES:
            example = mr.BUILTIN_HELP[n].split("مثال:")[-1] \
                .strip()
            e = env(example)
            self.assertIn("s", e, n)

    def test_invalid_inputs(self):
        bad = ["p=ureal('p',1,'Percent',-5); s=1;",
               "C=tunablePID('C','xyz'); s=1;",
               "[g,nu]=gapmetric(tf(1,[1 1])); s=1;",
               "D=ultidyn('d',[0 1]); s=1;"]
        for src in bad:
            with self.assertRaises(Exception, msg=src) as cm:
                env(src)
            self.assertNotIn("undefined", str(cm.exception),
                             src)


if __name__ == "__main__":
    unittest.main()
