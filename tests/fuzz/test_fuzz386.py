import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 386 optimization-solver fuzz (third pass).

fuzz386_optim.py: 1,308 cases, 5,898 elements, three seeds
(386386, 2718, 42) vs SciPy/exact/analytic references and the
MathWorks contract; 661 mismatched before, 631 after adding the
one missing documented name optimizableVariable (builtins
3050 -> 3051). Remaining catalogue D1-D4 in fuzz386-fa.md is
pinned here; closed step 389 (ext_compat389), pins removed.
"""
import unittest

import mr


def env(src):
    return mr.run_source(src).env


def val(src):
    return env(src)["x"]


class TestOptimizableVariable386(unittest.TestCase):
    def test_real(self):
        e = env("v=optimizableVariable('alpha',[0 5]);"
                "nm=v.Name; rg=v.Range; tp=v.Type; tr=v.Transform;"
                "op=v.Optimize;")
        self.assertEqual(e["nm"], "alpha")
        self.assertEqual(e["rg"].tolist(), [[0.0, 5.0]])
        self.assertEqual(e["tp"], "real")
        self.assertEqual(e["tr"], "none")
        self.assertTrue(bool(e["op"][0, 0]))
        self.assertEqual(val("x=exist('optimizableVariable');")[0, 0],
                         5)

    def test_integer_categorical(self):
        e = env("v=optimizableVariable('n',[1 10],'Type',"
                "'integer'); tp=v.Type;")
        self.assertEqual(e["tp"], "integer")
        e = env("v=optimizableVariable('c',{'red','blue'},'Type',"
                "'categorical'); tp=v.Type;")
        self.assertEqual(e["tp"], "categorical")

    def test_invalid(self):
        for src in ("v=optimizableVariable('x',[0 5],'Type',"
                    "'bogus');",
                    "v=optimizableVariable('x',[5 0]);"):
            with self.assertRaises(mr.EvalError):
                env(src)

    def test_solvers_spot(self):
        self.assertAlmostEqual(
            val("[x,f,ef]=linprog([-1;-1],[1 1],1,[],[],[0;0],"
                "[inf;inf]); f2=f; x=f2;")[0, 0], -1.0)
        self.assertAlmostEqual(
            val("[x,f,ef]=fminbnd(@(x)(x-2)^2,0,5);")[0, 0], 2.0,
            places=3)


class TestDefects386(unittest.TestCase):
    def test_d1_lsqnonneg_residual_sign(self):
        # MathWorks: residual = d - C*x = [-1; 0.75; -0.75]
        e = env("[x,rn,res]=lsqnonneg([1 0;0 1;1 1],"
                "[-1;2;0.5]);")
        for got, want in zip(e["res"].ravel().tolist(),
                             [-1.0, 0.75, -0.75]):
            self.assertAlmostEqual(got, want, places=12)

    def test_d2_intlinprog_fractional_ub_empty_a(self):
        e = env("[x,f,ef]=intlinprog([-1],1,[],[],[],[],[0],"
                "[2.5]);")
        self.assertEqual(e["x"][0, 0], 2.0)
        self.assertEqual(e["f"][0, 0], -2.0)

    def test_d3_optimoptions_global_solvers(self):
        env("o=optimoptions('surrogateopt');")

    def test_d4_bayesopt_vars_form(self):
        env("v=optimizableVariable('x',[0 5]);"
            "r=bayesopt(@(t)(t.x-2)^2,v,"
            "'MaxObjectiveEvaluations',10,'Verbose',0,"
            "'PlotFcn',[]);")


if __name__ == "__main__":
    unittest.main()
