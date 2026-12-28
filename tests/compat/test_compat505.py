#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 505 Global Optimization defect closures
(Lane 1, D1-D8 of step 502).

Half-closes D3 (Gaussian shrink is documented linear to
(1-shrink) of the initial sigma at the last generation; the
generation indexing of the recursive formula stays
unverified), D6 (gacreationlinearfeasible now mixes linprog
random-objective optima and feasible-chord endpoint steps,
so many individuals lie on constraint boundaries as
documented; exact shares are guesses) and D8 (29 documented
siblings built: gacreationsobol,
gacreationnonlinearfeasible, distancecrowding,
CustomStartPointSet, RandomStartPointSet,
GlobalOptimSolution, list, sahonorbounds, 15 gaplot* and
6 saplot* ASCII plot functions; exact Sobol scramble,
crowding formula, GlobalOptimSolution constructor and
MultiStart run integration stay unverified).  D1
(fitscalingprop form), D2 (selectionuniform law), D4
(mutationadaptfeasible adaptation), D5 (power/Laplace/
positivebasis parameters) and D7 (annealing bound redraw)
stay pinned in test_fuzz502.py: no documented rule exists.
"""
import unittest

import numpy as np

import mr

NEW = ("gacreationsobol gacreationnonlinearfeasible "
       "distancecrowding CustomStartPointSet "
       "RandomStartPointSet GlobalOptimSolution list "
       "sahonorbounds gaplotbestf gaplotbestindiv "
       "gaplotdistance gaplotexpectation gaplotgenealogy "
       "gaplotmaxconstr gaplotpareto gaplotparetodistance "
       "gaplotrange gaplotrankhist gaplotscorediversity "
       "gaplotscores gaplotselection gaplotspread "
       "gaplotstopping saplotbestf saplotbestx saplotf "
       "saplotstopping saplottemperature saplotx").split()
OVERRIDDEN = "gacreationlinearfeasible class isa".split()


def env(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=float)


class TestCompat505(unittest.TestCase):
    def test_exist_new_and_overridden(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NEW + OVERRIDDEN))
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0]
             for i in range(len(NEW + OVERRIDDEN))],
            [5] * len(NEW + OVERRIDDEN))
        self.assertEqual(len(NEW), 29)

    def test_d3_gaussian_shrink_linear(self):
        # documented: sigma decreases linearly to
        # (1-shrink) of initial at the last generation;
        # InitialPopulationRange [-1;1] gives sigma0 = 2
        e = env("rng(42);o=struct('MaxGenerations',100,"
                "'InitialPopulationRange',[-1;1]);"
                "s=struct('Generation',50);"
                "k=mutationgaussian(ones(1,2000),o,1,[],s,[],"
                "zeros(1,1),1,1);v=var(k);"
                "s0=struct('Generation',0);"
                "k0=mutationgaussian(ones(1,2000),o,1,[],s0,[],"
                "zeros(1,1),1,1);v0=var(k0);")
        self.assertAlmostEqual(
            float(arr(e, "v")[0, 0]),
            (2 * (1 - 50 / 99)) ** 2, delta=0.15)
        self.assertAlmostEqual(
            float(arr(e, "v0")[0, 0]), 4.0, delta=0.6)

    def test_d6_linearfeasible_boundary(self):
        e = env("rng(42);p=struct('Aineq',[1 1],'bineq',1,"
                "'lb',[-1 -1],'ub',[1 1]);"
                "o=struct('PopulationSize',50);"
                "pop=gacreationlinearfeasible(2,p,o);"
                "frac=mean(abs(pop(:,1)+pop(:,2)-1)<1e-9);")
        pop = arr(e, "pop")
        self.assertEqual(pop.shape, (50, 2))
        self.assertTrue(np.all(pop.sum(axis=1) <= 1 + 1e-9))
        self.assertTrue(np.all(np.abs(pop) <= 1 + 1e-9))
        # documented: many individuals on the boundary
        self.assertGreater(float(arr(e, "frac")[0, 0]), 0.2)
        # well-dispersed: not a handful of repeated vertices
        self.assertGreater(
            len(np.unique(np.round(pop, 9), axis=0)), 25)

    def test_d8_sobol_creation(self):
        e = env("pop=gacreationsobol(2,struct('lb',[0 0],"
                "'ub',[1 1],'intcon',1),"
                "struct('PopulationSize',16));"
                "pop2=gacreationsobol(2,struct('Aineq',[1 1],"
                "'bineq',1,'lb',[0 0],'ub',[1 1]),"
                "struct('PopulationSize',10));")
        pop = arr(e, "pop")
        self.assertEqual(pop.shape, (16, 2))
        self.assertTrue(np.all(pop[:, 0]
                               == np.round(pop[:, 0])))
        self.assertTrue(np.all((pop >= 0) & (pop <= 1)))
        pop2 = arr(e, "pop2")
        self.assertEqual(pop2.shape, (10, 2))
        self.assertTrue(np.all(pop2.sum(axis=1) <= 1 + 1e-9))

    def test_d8_nonlinearfeasible_creation(self):
        e = env("rng(1);p=struct('lb',[-2 -2],'ub',[2 2],"
                "'nonlcon',@(x) deal(x(1)^2+x(2)^2-1,[]));"
                "pop=gacreationnonlinearfeasible(2,p,"
                "struct('PopulationSize',5),'NumStartPts',5);")
        pop = arr(e, "pop")
        self.assertEqual(pop.shape, (5, 2))
        self.assertTrue(np.all(np.sum(pop ** 2, axis=1)
                               <= 1 + 1e-6))

    def test_d8_distancecrowding(self):
        e = env("d=distancecrowding([0;1;2;3],"
                "[0 3;1 1;2 0.5;3 0],[]);"
                "g=distancecrowding([0;1;3],[9;9;9],[],"
                "'genotype');")
        d = arr(e, "d").ravel()
        self.assertTrue(np.isinf(d[0]) and np.isinf(d[3]))
        np.testing.assert_allclose(d[1:3], [1.5, 1.0])
        g = arr(e, "g").ravel()
        self.assertTrue(np.isinf(g[0]) and np.isinf(g[2]))
        np.testing.assert_allclose(g[1], 1.0)

    def test_d8_start_point_sets(self):
        e = env("t=CustomStartPointSet([0 0;1 1;2 2]);"
                "pts=list(t);n=t.NumStartPoints;"
                "dim=t.StartPointsDimension;c=class(t);"
                "i=isa(t,'CustomStartPointSet');"
                "rng(3);r=RandomStartPointSet("
                "'NumStartPoints',5,'ArtificialBound',2);"
                "rp=list(r,struct('x0',[0 0 0],"
                "'lb',[-1 -1 -1]));cr=class(r);"
                "r2=RandomStartPointSet();"
                "n2=r2.NumStartPoints;ab=r2.ArtificialBound;")
        np.testing.assert_allclose(
            arr(e, "pts"), [[0, 0], [1, 1], [2, 2]])
        self.assertEqual(arr(e, "n")[0, 0], 3)
        self.assertEqual(arr(e, "dim")[0, 0], 2)
        self.assertEqual(e["c"], "CustomStartPointSet")
        self.assertTrue(bool(np.asarray(e["i"]).ravel()[0]))
        rp = arr(e, "rp")
        self.assertEqual(rp.shape, (5, 3))
        # lb given, no ub: upper bound lb + 2*ArtificialBound
        self.assertTrue(np.all(rp >= -1))
        self.assertTrue(np.all(rp <= 3))
        self.assertEqual(e["cr"], "RandomStartPointSet")
        # documented defaults
        self.assertEqual(arr(e, "n2")[0, 0], 10)
        self.assertEqual(arr(e, "ab")[0, 0], 1000)

    def test_d8_global_optim_solution(self):
        e = env("s=GlobalOptimSolution([0 0],0,1,"
                "struct('funcCount',3),[1 1]);"
                "c=class(s);i=isa(s,'GlobalOptimSolution');"
                "f=s.Fval;x=s.X;x0=s.X0;")
        self.assertEqual(e["c"], "GlobalOptimSolution")
        self.assertTrue(bool(np.asarray(e["i"]).ravel()[0]))
        self.assertEqual(arr(e, "f")[0, 0], 0)
        np.testing.assert_allclose(arr(e, "x"), [[0, 0]])
        np.testing.assert_allclose(arr(e, "x0"), [[1, 1]])

    def test_d7_sahonorbounds(self):
        e = env("rng(3);y=sahonorbounds([2 -2],"
                "struct('x',[0 0]),"
                "struct('lb',[-1 -1],'ub',[1 1]));"
                "z=sahonorbounds([0.5 -0.5],"
                "struct('x',[0 0]),"
                "struct('lb',[-1 -1],'ub',[1 1]));")
        self.assertTrue(np.all(np.abs(arr(e, "y")) <= 1))
        np.testing.assert_allclose(arr(e, "z"), [[0.5, -0.5]])

    def test_d8_plot_functions(self):
        ga = [n for n in NEW if n.startswith("gaplot")]
        sa = [n for n in NEW if n.startswith("saplot")]
        self.assertEqual((len(ga), len(sa)), (15, 6))
        src = ("st=struct('Score',[0 1;1 0],'Population',"
               "[0 0;1 1],'Best',[2 1],'Selection',[1 2 1],"
               "'Expectation',[1.5;0.5],'Distance',[0.1;0.2],"
               "'Rank',[1;2],'Spread',[0.3 0.2],"
               "'NonlinIneq',[0.1;0],'Generation',1);")
        src += "".join(f"s{i}={n}([],st,'iter');"
                       for i, n in enumerate(ga))
        src += ("ov=struct('x',[0 0],'fval',1,'bestx',[0 0],"
                "'bestfval',1,'temperature',[1 1]);")
        src += "".join(f"t{i}={n}([],ov,'iter');"
                       for i, n in enumerate(sa))
        e = env(src)
        for i in range(len(ga)):
            self.assertEqual(e[f"s{i}"].data[0][0]
                             ["Generation"][0, 0], 1)
        for i in range(len(sa)):
            self.assertFalse(
                bool(np.asarray(e[f"t{i}"]).ravel()[0]))

    def test_invalid(self):
        for src in (
                "pop=gacreationsobol(0,[],[]);",
                "pop=gacreationnonlinearfeasible(2,[],[],"
                "'NumStartPts',0);",
                "d=distancecrowding([0;1],[0],[]);",
                "d=distancecrowding([0;1],[0;1],[],'bogus');",
                "t=CustomStartPointSet([]);",
                "r=RandomStartPointSet('NumStartPoints',0);",
                "r=RandomStartPointSet('ArtificialBound',-1);",
                "pts=list(3);",
                "y=sahonorbounds([2],struct('x',[0 0]),[]);"):
            with self.assertRaises(mr.EvalError):
                env(src)

    def test_help_examples(self):
        for name in NEW + OVERRIDDEN:
            help_text = mr.BUILTIN_HELP.get(name, "")
            examples = [line.split("مثال:", 1)[1].strip()
                        for line in help_text.splitlines()
                        if "مثال:" in line]
            self.assertTrue(examples, name)
            for ex in examples:
                mr.run_source(ex + ";")


if __name__ == "__main__":
    unittest.main()
