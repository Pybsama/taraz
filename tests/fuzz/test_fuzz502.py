#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 502 Global Optimization Toolbox operator
core (Lane 2).  The main solvers (ga, particleswarm,
simulannealbnd, patternsearch, surrogateopt, gamultiobj,
paretosearch) already existed; all 30 built names (GA
creation/fitness-scaling/selection/mutation/crossover
operators plus SA temperature/annealing/acceptance) were
absent from mr.BUILTINS at lane start (3,847 builtins).
Differential fuzz (three seeds 502502, 2718, 42) vs
independent NumPy references/properties in fuzz_502.py:
3,677 cases, 130,339 elements, 130,339 mismatches before
(absence) to 0 after; analytic optima of sphere/Rosenbrock/
Rastrigin/Ackley reproduced through the pre-existing solvers.
Twelve undocumented candidate names were rejected.  Exact
fitscalingprop/selectionuniform forms, adaptfeasible
adaptation, power/Laplace/positivebasis parameters and SA
bound redraw are catalogued D1-D8 in fuzz502-fa.md and
pinned here as expectedFailure; step 505 half-closed D3
(documented linear Gaussian shrink), D6 (linprog boundary
dispersion) and D8 (documented siblings built), so those
pins now pass and D4's pin checks adaptation directly
(sahonorbounds now exists).
"""
import unittest

import numpy as np

import mr

NAMES = ("gacreationuniform gacreationlinearfeasible "
         "gacreationuniformint fitscalingrank fitscalingprop "
         "fitscalingtop fitscalingshiftlinear "
         "selectionstochunif selectionremainder "
         "selectionuniform selectionroulette "
         "selectiontournament mutationgaussian "
         "mutationuniform mutationadaptfeasible mutationpower "
         "mutationpositivebasis crossoverscattered "
         "crossoversinglepoint crossovertwopoint "
         "crossoverintermediate crossoverarithmetic "
         "crossoverheuristic crossoverlaplace "
         "temperatureexp temperaturefast temperatureboltz "
         "annealingfast annealingboltz acceptancesa").split()
REJECTED = ("gacrossoverarithmetic gamutationuniform "
            "gaselectiontournament creationUniform "
            "crossoverUniform mutationAdaptive "
            "selectionStochUnif fitScalingRank "
            "temperatureExponential annealingBoltzmann "
            "acceptanceSA gaCreationUniform").split()


def env(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=float)


class TestGlobalOpt502(unittest.TestCase):
    def test_exist_built_and_rejected(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NAMES))
        src += "".join(f"b{i}=exist('{n}');"
                       for i, n in enumerate(REJECTED))
        e = env(src)
        self.assertEqual([e[f"a{i}"][0, 0]
                          for i in range(len(NAMES))],
                         [5] * len(NAMES))
        self.assertEqual(
            [e[f"b{i}"][0, 0] for i in range(len(REJECTED))],
            [0] * len(REJECTED))

    def test_documented_scaling_and_temperature(self):
        # rank: 1/sqrt(rank) normalised to nParents;
        # temperature formulas from the SA options page
        e = env("a=fitscalingrank([3;1;2],6);"
                "b=fitscalingtop([3;1;2;4;5],10);"
                "ov=struct('k',[1 2 10]);"
                "o=struct('InitialTemperature',100);"
                "t1=temperatureexp(ov,o);"
                "t2=temperaturefast(ov,o);"
                "t3=temperatureboltz(ov,o);")
        w = 1 / np.sqrt([3, 1, 2])
        np.testing.assert_allclose(arr(e, "a").ravel(),
                                   6 * w / w.sum())
        np.testing.assert_allclose(arr(e, "b").ravel(),
                                   [0, 5, 5, 0, 0])
        np.testing.assert_allclose(
            arr(e, "t1"), [[95, 90.25, 100 * 0.95 ** 10]])
        np.testing.assert_allclose(arr(e, "t2"),
                                   [[100, 50, 10]])
        self.assertTrue(np.isinf(arr(e, "t3")[0, 0]))
        np.testing.assert_allclose(
            arr(e, "t3")[0, 1:],
            [100 / np.log(2), 100 / np.log(10)])

    def test_documented_crossover_examples(self):
        # scattered/single/two-point gene examples and the
        # heuristic formula child=worse+1.2*(better-worse)
        e = env("rng(42);"
                "pop=[1 2 3 4 5 6 7 8;10 20 30 40 50 60 70 80];"
                "a=crossoverscattered([1 2],[],8,[],[0;1],pop);"
                "b=crossoversinglepoint([1 2],[],8,[],[0;1],"
                "pop);"
                "c=crossovertwopoint([1 2],[],8,[],[0;1],pop);"
                "d=crossoverheuristic([1 2],[],2,[],[0;1],"
                "[1 1;0 0]);"
                "f=crossoverintermediate([1 2],[],2,[],[0;1],"
                "[0 0;2 2],0);")
        p1, p2 = np.arange(1, 9), np.arange(10, 90, 10)
        for k in ("a", "b", "c"):
            kid = arr(e, k).ravel()
            self.assertTrue(np.all((kid == p1) | (kid == p2)))
        np.testing.assert_allclose(arr(e, "d"), [[1.2, 1.2]])
        np.testing.assert_allclose(arr(e, "f"), [[0, 0]])

    def test_creation_and_mutation_feasibility(self):
        e = env("rng(42);"
                "p=struct('Aineq',[1 1],'bineq',1,"
                "'lb',[-1 -1],'ub',[1 1]);"
                "o=struct('PopulationSize',30);"
                "pop=gacreationlinearfeasible(2,p,o);"
                "k=mutationadaptfeasible(1:30,[],2,p,[],[],pop);"
                "u=mutationuniform(1,[],2,p,[],[],pop,0);"
                "g=mutationgaussian(1,[],2,[],[],[],pop,0,1);")
        pop = arr(e, "pop")
        self.assertEqual(pop.shape, (30, 2))
        self.assertTrue(np.all(pop.sum(axis=1) <= 1 + 1e-9))
        kids = arr(e, "k")
        self.assertTrue(np.all(kids.sum(axis=1) <= 1 + 1e-9))
        np.testing.assert_allclose(arr(e, "u"), pop[:1])
        np.testing.assert_allclose(arr(e, "g"), pop[:1])

    def test_solver_witness_optima(self):
        # analytic optima through the pre-existing solvers
        e = env("rng(42);[x,f]=ga(@(x) sum(x.^2),3,[],[],[],"
                "[],[-5 -5 -5],[5 5 5]);"
                "rng(42);[x2,f2]=patternsearch(@(x) "
                "100*(x(2)-x(1)^2)^2+(1-x(1))^2,[0 0]);")
        self.assertLess(float(arr(e, "f")[0, 0]), 1e-5)
        np.testing.assert_allclose(arr(e, "x2"), [[1, 1]],
                                   atol=1e-6)
        self.assertLess(float(arr(e, "f2")[0, 0]), 1e-8)

    def test_invalid(self):
        for src in (
                "pop=gacreationuniform(0,[],[]);",
                "e=fitscalingrank([],3);",
                "e=fitscalingtop([1;2],2,3);",
                "p=selectiontournament([1;2],2,[],1);",
                "p=selectionroulette([0;0],2,[]);",
                "k=mutationuniform(1,[],2,[],[],[],[0 0],2);",
                "k=crossoverheuristic([1],[],2,[],[0],[0 0]);",
                "T=temperatureexp(struct('k',-1),[]);",
                "a=acceptancesa(struct('temperature',1),"
                "[0 0],1);"):
            with self.assertRaises(mr.EvalError):
                env(src)

    # D1: fitscalingprop exact form is a guess
    # (1/(1+score-min)); MathWorks documents only
    # proportionality to raw fitness
    @unittest.expectedFailure
    def test_d1_fitscalingprop_form(self):
        e = env("a=fitscalingprop([1;2;4],6);")
        # pinned as proportional to 1/(1+score) unshifted
        w = 1 / (1 + np.array([1, 2, 4.0]))
        np.testing.assert_allclose(arr(e, "a").ravel(),
                                   6 * w / w.sum())

    # D2: selectionuniform is uniform over the population
    # here; MathWorks documents only that it uses expectation
    # and nParents
    @unittest.expectedFailure
    def test_d2_selectionuniform(self):
        e = env("rng(42);p=selectionuniform([100;0;0],20,[]);")
        self.assertTrue(np.all(arr(e, "p") == 1))

    # D3 half-closed step 505: MathWorks documents linear
    # shrink to (1-shrink) of the initial sigma at the last
    # generation; generation indexing stays unverified
    def test_d3_gaussian_shrink_path(self):
        e = env("rng(42);o=struct('MaxGenerations',100,"
                "'InitialPopulationRange',[-1;1]);"
                "s=struct('Generation',50);"
                "k=mutationgaussian(ones(1,2000),o,1,[],s,[],"
                "zeros(1,1),1,1);v=var(k);")
        self.assertAlmostEqual(float(arr(e, "v")[0, 0]),
                               (2 * (1 - 50 / 99)) ** 2,
                               delta=0.15)

    # D4: mutationadaptfeasible adaptation to the last
    # successful/unsuccessful generation is not reproduced;
    # step is a uniform fraction of the feasible chord
    @unittest.expectedFailure
    def test_d4_adaptfeasible_adaptation(self):
        # adaptation to the last successful/unsuccessful
        # generation must change the step law; with the same
        # seed, improving vs worsening state.Best must differ
        e = env("p=struct('lb',[-1 -1],'ub',[1 1]);"
                "rng(42);a=mutationadaptfeasible(1,[],2,p,"
                "struct('Best',[10 0]),[],[0 0]);"
                "rng(42);b=mutationadaptfeasible(1,[],2,p,"
                "struct('Best',[0 10]),[],[0 0]);")
        self.assertFalse(np.allclose(arr(e, "a"), arr(e, "b")))

    # D5: power-mutation distribution (U^2 here), Laplace
    # location/scale (0,1 here) and positivebasis mesh
    # (0.1*span here) are guesses
    @unittest.expectedFailure
    def test_d5_power_laplace_mesh(self):
        e = env("rng(42);p=struct('lb',[-1 -1],'ub',[1 1]);"
                "k=mutationpositivebasis(1,[],2,p,[],[],[0 0]);")
        # true MADS mesh is unknown; pinned as a unit step
        self.assertAlmostEqual(
            float(np.linalg.norm(arr(e, "k"))), 1.0)

    # D6 half-closed step 505: linprog optima plus
    # feasible-chord endpoint steps put many individuals on
    # the boundary as documented; exact shares are guesses
    def test_d6_linearfeasible_dispersion(self):
        e = env("rng(42);p=struct('Aineq',[1 1],'bineq',1,"
                "'lb',[-1 -1],'ub',[1 1]);"
                "o=struct('PopulationSize',50);"
                "pop=gacreationlinearfeasible(2,p,o);"
                "frac=mean(abs(pop(:,1)+pop(:,2)-1)<1e-9);")
        self.assertGreater(float(arr(e, "frac")[0, 0]), 0.2)

    # D7: annealing bound handling redraws the violated
    # component uniformly between bound and current point
    # (sahonorbounds guess); step direction law for vector
    # temperature is componentwise scaling of a unit vector
    @unittest.expectedFailure
    def test_d7_annealing_bounds(self):
        e = env("rng(42);ov=struct('x',[0 0],"
                "'temperature',[10 10]);"
                "p=struct('lb',[-1 -1],'ub',[1 1]);"
                "y=annealingfast(ov,p);")
        # pinned as clipping to the bound instead of redraw
        self.assertTrue(np.any(np.abs(arr(e, "y")) == 1))

    # D8 half-closed step 505: documented siblings built
    # (gacreationsobol, gacreationnonlinearfeasible,
    # distancecrowding, CustomStartPointSet,
    # RandomStartPointSet, GlobalOptimSolution, list,
    # sahonorbounds, gaplot*, saplot*)
    def test_d8_siblings(self):
        e = env("x=exist('gacreationsobol');")
        self.assertEqual(arr(e, "x")[0, 0], 5)


if __name__ == "__main__":
    unittest.main()
