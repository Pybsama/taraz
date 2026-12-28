#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 490 Reinforcement Learning Toolbox core
(Lane 2).  The suggested Fuzzy Logic family was already built at
step 410 (mamfis/sugfis/addInput/addOutput/addRule/evalfis), so
this lane took RL instead.  Differential fuzz (three seeds
490490, 2718, 42) vs an independent manual NumPy Q/SARSA
reference in fuzz_490.py: 1,458 cases, 26,814 elements, 26,814
mismatches before (all 25 built names absent) to 0 after.
Eleven undocumented candidate names were rejected.  Defects
D1-D8 are catalogued in fuzz490-fa.md; step 493
(ext_compat493.py) closed D1-D6 as far as the official
MathWorks documentation supports (append dispatch, class/isa
and in-place learn, tabular rlDQNAgent, rlFunctionEnv/sim/train,
property cleanup, gradient-threshold clipping), so those pins
are plain tests now.  D7 (Elements is a documented column) and
D8 (documented epsilon decay has no clamp) contradict the
documentation and stay expectedFailure.
"""
import unittest

import numpy as np

import mr

NAMES = ("rlNumericSpec rlFiniteSetSpec rlTable "
         "rlQValueFunction rlVectorQValueFunction "
         "rlValueFunction rlQAgent rlSARSAAgent rlQAgentOptions "
         "rlSARSAAgentOptions rlOptimizerOptions "
         "rlTrainingOptions rlReplayMemory getObservationInfo "
         "getActionInfo getAction getValue getMaxQValue "
         "getCritic setCritic getModel learn validateExperience "
         "allExperiences sample").split()
REJECTED = ("rlQagent rlSarsaAgent rlNumericSpecification "
            "rlFiniteSpec rlQTable rlValueTable getaction "
            "getvalue getmaxqvalue rlTrainingOption "
            "rlReplayBuffer").split()
BASE = ("obs=rlFiniteSetSpec(1:5);act=rlFiniteSetSpec([-1 1]);"
        "agent=rlQAgent(obs,act);")


def env(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=float)


class TestRl490(unittest.TestCase):
    def test_exist_built_and_rejected(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NAMES))
        src += "".join(f"b{i}=exist('{n}');"
                       for i, n in enumerate(REJECTED))
        e = env(src)
        self.assertEqual([e[f"a{i}"][0, 0] for i in range(len(NAMES))],
                         [5] * len(NAMES))
        self.assertEqual(
            [e[f"b{i}"][0, 0] for i in range(len(REJECTED))],
            [0] * len(REJECTED))

    def test_documented_defaults(self):
        e = env("o=rlQAgentOptions();d=o.DiscountFactor;"
                "ep=o.EpsilonGreedyExploration.Epsilon;"
                "em=o.EpsilonGreedyExploration.EpsilonMin;"
                "ed=o.EpsilonGreedyExploration.EpsilonDecay;"
                "oo=rlOptimizerOptions();lr=oo.LearnRate;"
                "to=rlTrainingOptions();me=to.MaxEpisodes;"
                "ms=to.MaxStepsPerEpisode;"
                "n=rlNumericSpec([3 1]);lo=n.LowerLimit;"
                "hi=n.UpperLimit;")
        got = [arr(e, k)[0, 0] for k in
               "d ep em ed lr me ms".split()]
        self.assertEqual(got, [0.99, 1.0, 0.01, 0.005, 0.01,
                               500.0, 500.0])
        self.assertTrue(np.isinf(arr(e, "lo")[0, 0]))
        self.assertTrue(np.isinf(arr(e, "hi")[0, 0]))

    def test_q_update_and_action(self):
        # Q(3,1) += 0.5*(2 + 0.9*max Q(4,:) - 0) = 1, eps decays
        e = env(BASE + "agent.AgentOptions.DiscountFactor=0.9;"
                "agent.AgentOptions.CriticOptimizerOptions"
                ".LearnRate=0.5;"
                "x=struct();x.Observation={3};x.Action={1};"
                "x.Reward=2;x.NextObservation={4};x.IsDone=0;"
                "agent=learn(agent,x);"
                "c=getCritic(agent);q=getValue(c,{3},{1});"
                "[m,ix]=getMaxQValue(c,{3});"
                "a=getAction(agent,{3});av=a{1};"
                "ep=agent.AgentOptions.EpsilonGreedyExploration"
                ".Epsilon;")
        self.assertAlmostEqual(arr(e, "q")[0, 0], 1.0, places=12)
        self.assertAlmostEqual(arr(e, "m")[0, 0], 1.0, places=12)
        self.assertEqual(arr(e, "ix")[0, 0], 2.0)
        self.assertEqual(arr(e, "av")[0, 0], 1.0)
        self.assertAlmostEqual(arr(e, "ep")[0, 0], 0.995,
                               places=12)

    def test_sarsa_terminal_and_buffer(self):
        e = env("obs=rlFiniteSetSpec(1:5);"
                "act=rlFiniteSetSpec([-1 1]);"
                "agent=rlSARSAAgent(obs,act);"
                "agent.AgentOptions.CriticOptimizerOptions"
                ".LearnRate=1;"
                "x=struct();x.Observation={2};x.Action={-1};"
                "x.Reward=-3;x.NextObservation={5};x.IsDone=1;"
                "x.NextAction={1};agent=learn(agent,x);"
                "q=getValue(getCritic(agent),{2},{-1});"
                "b=rlReplayMemory(obs,act,100);"
                "validateExperience(b,x);ml=b.MaxLength;"
                "ln=b.Length;")
        self.assertAlmostEqual(arr(e, "q")[0, 0], -3.0, places=12)
        self.assertEqual(arr(e, "ml")[0, 0], 100.0)
        self.assertEqual(arr(e, "ln")[0, 0], 0.0)

    def test_invalid(self):
        for src in (
                "s=rlNumericSpec([0 1]);",
                "s=rlFiniteSetSpec([]);",
                "o=rlQAgentOptions('DiscountFactor',1.5);",
                "o=rlOptimizerOptions('LearnRate',-1);",
                BASE + "a=getAction(agent,{99});",
                BASE + "agent=rlQAgent(rlNumericSpec([2 1]),act);"):
            with self.assertRaises(mr.EvalError):
                env(src)

    # D1 closed step 493: append dispatches on the RL buffer
    def test_d1_append(self):
        e = env(BASE + "b=rlReplayMemory(obs,act);"
                "x=struct();x.Observation={1};x.Action={1};"
                "x.Reward=0;x.NextObservation={2};x.IsDone=0;"
                "append(b,x);ln=b.Length;")
        self.assertEqual(arr(e, "ln")[0, 0], 1.0)

    # D2 closed step 493: class identity (struct-backed remainder
    # in compat493-fa.md)
    def test_d2_handle(self):
        e = env(BASE + "x=class(agent);")
        self.assertEqual(e["x"], "rlQAgent")

    # D3 closed step 493: tabular rlDQNAgent (network critic
    # remainder in compat493-fa.md)
    def test_d3_network(self):
        e = env("x=exist('rlDQNAgent');")
        self.assertEqual(arr(e, "x")[0, 0], 5.0)

    # D4 closed step 493: train/sim/rlFunctionEnv
    # (rlPredefinedEnv remainder in compat493-fa.md)
    def test_d4_train(self):
        e = env("x=exist('train');")
        self.assertEqual(arr(e, "x")[0, 0], 5.0)

    # D5 closed step 493: Critic/RLType fields removed,
    # rlTrainingOptions completed (char Name remainder)
    def test_d5_properties(self):
        e = env(BASE + "x=isfield(agent,'Critic');")
        self.assertFalse(bool(arr(e, "x")[0, 0]))

    # D6 closed step 493: GradientThreshold clipping applies
    # (learn interface itself remains undocumented)
    def test_d6_clipping(self):
        e = env(BASE + "agent.AgentOptions"
                ".CriticOptimizerOptions.LearnRate=1;"
                "agent.AgentOptions.CriticOptimizerOptions"
                ".GradientThreshold=0.1;"
                "x=struct();x.Observation={1};x.Action={1};"
                "x.Reward=10;x.NextObservation={2};x.IsDone=1;"
                "agent=learn(agent,x);"
                "q=getValue(getCritic(agent),{1},{1});")
        self.assertLessEqual(arr(e, "q")[0, 0], 0.1)

    # D7: orientation guesses (Elements column here, empty
    # struct array 0x0, getValue row batch)
    @unittest.expectedFailure
    def test_d7_orientation(self):
        e = env(BASE + "x=size(obs.Elements);")
        np.testing.assert_allclose(arr(e, "x"), [[1, 5]])

    # D8: epsilon decay is not clamped at EpsilonMin (guess)
    @unittest.expectedFailure
    def test_d8_epsilon_clamp(self):
        e = env(BASE + "agent.AgentOptions"
                ".EpsilonGreedyExploration.Epsilon=0.011;"
                "agent.AgentOptions.EpsilonGreedyExploration"
                ".EpsilonDecay=0.5;"
                "x=struct();x.Observation={1};x.Action={1};"
                "x.Reward=0;x.NextObservation={2};x.IsDone=0;"
                "agent=learn(agent,x);"
                "ep=agent.AgentOptions.EpsilonGreedyExploration"
                ".Epsilon;")
        self.assertAlmostEqual(arr(e, "ep")[0, 0], 0.01,
                               places=12)


if __name__ == "__main__":
    unittest.main()
