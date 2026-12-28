#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 493 RL compatibility closures (Lane 1).

Closes D1 (append dispatch on the replay buffer, circular
storage, allExperiences column, sample mini-batch, resize),
D2 (class/isa identity and in-place learn/append/train),
D3 (tabular rlDQNAgent with experience buffer and target
critic, rlDQNAgentOptions), D4 (rlFunctionEnv,
rlSimulationOptions, sim, train with documented stopping
criteria), D5 (Critic/RLType/RLKind storage fields removed,
full rlTrainingOptions property set, OptimizerParameters
'Not applicable' fields) and D6 (GradientThreshold clipping
of the tabular update) from fuzz490-fa.md, per the official
MathWorks pages read 2026-12-26.  D7/D8 pins contradict the
documentation (Elements is a column; epsilon decay
Epsilon=Epsilon*(1-EpsilonDecay) has no clamp) and stay
expectedFailure in test_fuzz490.py.  Honest remainders:
struct-backed objects with an RLClass marker field, no
network critic / continuous-observation deep agents, no
rlPredefinedEnv, no agent saving or training monitor, char
instead of string properties, undocumented learn interface,
L2 not applied to table values.
"""
import unittest

import numpy as np

import mr

BASE = ("obs=rlFiniteSetSpec(1:5);act=rlFiniteSetSpec([-1 1]);"
        "agent=rlQAgent(obs,act);")
# deterministic 1-D world: state in EnvData, reward 1 and done
# on reaching state 5
ENV = ("env=rlFunctionEnv(obs,act,"
       "@(a,d) deal(min(5,d+a),double(d+a>=5),double(d+a>=5),"
       "min(5,d+a)),@() deal(1,1));")
EXP = ("e=struct();e.Observation={1};e.Action={1};e.Reward=2;"
       "e.NextObservation={2};e.IsDone=0;")


def env(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=float)


class TestCompat493(unittest.TestCase):
    def test_d1_buffer_append_sample_resize(self):
        e = env(BASE + "b=rlReplayMemory(obs,act,3);"
                "for k=1:5;e=struct();e.Observation={1};"
                "e.Action={1};e.Reward=k;"
                "e.NextObservation={2};e.IsDone=0;"
                "append(b,e);end;"
                "ln=b.Length;all=allExperiences(b);"
                "sz=size(all);m=sample(b,4);rw=m.Reward;"
                "resize(b,2);ln2=b.Length;ml=b.MaxLength;"
                "batch=allExperiences(b,'ConcatenateMode',"
                "'batch');br=batch.Reward;")
        self.assertEqual(arr(e, "ln")[0, 0], 3.0)  # circular
        np.testing.assert_allclose(arr(e, "sz"), [[3, 1]])
        rewards = [row[0]["Reward"][0, 0]
                   for row in e["all"].data]
        self.assertEqual(rewards, [3.0, 4.0, 5.0])
        self.assertEqual(arr(e, "rw").shape, (1, 4))
        self.assertTrue(set(arr(e, "rw").ravel()) <= {3, 4, 5})
        self.assertEqual(arr(e, "ln2")[0, 0], 2.0)
        self.assertEqual(arr(e, "ml")[0, 0], 2.0)
        np.testing.assert_allclose(arr(e, "br"), [[4, 5]])
        # Control Toolbox append keeps its meaning
        e = env("sys=append(tf(1,[1 1]),tf(1,[1 2]));"
                "s=size(sys);")
        self.assertEqual(arr(e, "s").size, 2)
        with self.assertRaises(mr.EvalError):
            env(BASE + "b=rlReplayMemory(obs,act);" + EXP +
                "e.Observation={99};append(b,e);")

    def test_d2_class_isa_and_inplace_learn(self):
        e = env(BASE + ENV +
                "c1=class(agent);c2=class(getCritic(agent));"
                "c3=class(obs);c4=class(rlNumericSpec([3 1]));"
                "c5=class(rlReplayMemory(obs,act));"
                "c6=class(env);c7=class(rlTrainingOptions());"
                "c8=class(rlQAgentOptions());"
                "i1=isa(agent,'rlQAgent');"
                "i2=isa(agent,'rlSARSAAgent');"
                "agent.AgentOptions.CriticOptimizerOptions"
                ".LearnRate=1;" + EXP +
                "e.Reward=10;e.IsDone=1;learn(agent,e);"
                "q=getValue(getCritic(agent),{1},{1});")
        self.assertEqual(
            [e[k] for k in ("c1", "c2", "c3", "c4", "c5", "c6",
                            "c7", "c8")],
            ["rlQAgent", "rlQValueFunction", "rlFiniteSetSpec",
             "rlNumericSpec", "rlReplayMemory", "rlFunctionEnv",
             "rlTrainingOptions", "rlQAgentOptions"])
        self.assertTrue(bool(arr(e, "i1")[0, 0]))
        self.assertFalse(bool(arr(e, "i2")[0, 0]))
        # learn without assignment updated the agent in place
        self.assertAlmostEqual(arr(e, "q")[0, 0], 10.0)

    def test_d3_tabular_dqn(self):
        e = env(BASE + "o=rlDQNAgentOptions('MiniBatchSize',48);"
                "mb=o.MiniBatchSize;ws=o.NumWarmStartSteps;"
                "eb=o.ExperienceBufferLength;ud=o.UseDoubleDQN;"
                "ts=o.TargetSmoothFactor;"
                "dqn=rlDQNAgent(obs,act);c=class(dqn);"
                "bl=dqn.ExperienceBuffer.Length;"
                "dqn.AgentOptions.CriticOptimizerOptions"
                ".LearnRate=1;" + EXP +
                "e.Reward=4;e.IsDone=1;learn(dqn,e);"
                "bl2=dqn.ExperienceBuffer.Length;"
                "q=getValue(getCritic(dqn),{1},{1});"
                "a=getAction(dqn,{1});av=a{1};")
        self.assertEqual([arr(e, k)[0, 0] for k in
                          ("mb", "ws", "eb", "ud")],
                         [48.0, 48.0, 10000.0, 1.0])
        self.assertAlmostEqual(arr(e, "ts")[0, 0], 1e-3)
        self.assertEqual(e["c"], "rlDQNAgent")
        self.assertEqual(arr(e, "bl")[0, 0], 0.0)
        self.assertEqual(arr(e, "bl2")[0, 0], 1.0)
        self.assertAlmostEqual(arr(e, "q")[0, 0], 4.0)
        self.assertEqual(arr(e, "av")[0, 0], 1.0)
        # network critic / continuous observation stays unbuilt
        with self.assertRaises(mr.EvalError):
            env("a=rlDQNAgent(rlNumericSpec([2 1]),"
                "rlFiniteSetSpec([-1 1]));")
        e = env("x=exist('rlDDPGAgent');")
        # built in step 658 (was absent at step 493)
        self.assertEqual(arr(e, "x")[0, 0], 5.0)

    def test_d4_env_sim_train(self):
        # greedy table: always move right, reach 5 in 4 steps
        src = (BASE + ENV +
               "t=rlTable(obs,act);"
               "t.Table=[0 1;0 1;0 1;0 1;0 1];"
               "c=rlQValueFunction(t,obs,act);"
               "agent=rlQAgent(c);"
               "agent.AgentOptions.EpsilonGreedyExploration"
               ".Epsilon=0;"
               "x=sim(env,agent,rlSimulationOptions("
               "'MaxSteps',10));sr=x.Reward;so=x.Observation{1};"
               "s=train(agent,env,rlTrainingOptions("
               "'MaxEpisodes',3,'MaxStepsPerEpisode',10,"
               "'StopTrainingCriteria','None'));"
               "er=s.EpisodeReward;es=s.EpisodeSteps;"
               "ts=s.TotalAgentSteps;")
        e = env(src)
        np.testing.assert_allclose(arr(e, "sr"), [[0, 0, 0, 1]])
        np.testing.assert_allclose(arr(e, "so"), [[1, 2, 3, 4]])
        np.testing.assert_allclose(arr(e, "er"), [[1, 1, 1]])
        np.testing.assert_allclose(arr(e, "es"), [[4, 4, 4]])
        self.assertEqual(arr(e, "ts")[0, 0], 12.0)
        # stopping criterion and SARSA/DQN training run
        e = env(BASE + ENV +
                "t=rlTable(obs,act);t.Table=[0 1;0 1;0 1;0 1;0 1];"
                "sa=rlSARSAAgent(rlQValueFunction(t,obs,act));"
                "sa.AgentOptions.EpsilonGreedyExploration"
                ".Epsilon=0;"
                "s=train(sa,env,rlTrainingOptions("
                "'MaxEpisodes',50,'StopTrainingCriteria',"
                "'EpisodeReward','StopTrainingValue',1));"
                "n=numel(s.EpisodeReward);"
                "dqn=rlDQNAgent(rlQValueFunction(t,obs,act),"
                "rlDQNAgentOptions('MiniBatchSize',2,"
                "'NumWarmStartSteps',2));"
                "dqn.AgentOptions.EpsilonGreedyExploration"
                ".Epsilon=0;"
                "s2=train(dqn,env,rlTrainingOptions("
                "'MaxEpisodes',2,'StopTrainingCriteria',"
                "'None'));"
                "bl=dqn.ExperienceBuffer.Length;"
                "er2=s2.EpisodeReward;")
        self.assertEqual(arr(e, "n")[0, 0], 1.0)
        self.assertEqual(arr(e, "bl")[0, 0], 8.0)
        np.testing.assert_allclose(arr(e, "er2"), [[1, 1]])
        e = env("x=exist('rlPredefinedEnv');"
                "o=rlSimulationOptions();ms=o.MaxSteps;"
                "ns=o.NumSimulations;")
        # rlPredefinedEnv built in step 658 (was absent at 493)
        self.assertEqual(arr(e, "x")[0, 0], 5.0)
        self.assertEqual([arr(e, "ms")[0, 0],
                          arr(e, "ns")[0, 0]], [500.0, 1.0])

    def test_d5_properties(self):
        e = env(BASE + "f1=isfield(agent,'Critic');"
                "f2=isfield(agent,'RLType');"
                "f3=isfield(getCritic(agent),'RLKind');"
                "to=rlTrainingOptions();"
                "d1=to.StopOnError;d2=to.SaveAgentDirectory;"
                "d3=to.SaveAgentCriteria;d4=to.UseParallel;"
                "d5=to.ParallelizationOptions.Mode;"
                "oo=rlOptimizerOptions();"
                "m1=oo.OptimizerParameters.Momentum;"
                "g1=oo.OptimizerParameters.GradientDecayFactor;"
                "os=rlOptimizerOptions('Algorithm','sgdm');"
                "m2=os.OptimizerParameters.Momentum;"
                "e2=os.OptimizerParameters.Epsilon;")
        self.assertEqual([bool(arr(e, k)[0, 0])
                          for k in ("f1", "f2", "f3")],
                         [False, False, False])
        self.assertEqual([e[k] for k in ("d1", "d2", "d3", "d4",
                                         "d5")],
                         ["on", "savedAgents", "none", "off",
                          "sync"])
        self.assertEqual(e["m1"], "Not applicable")
        self.assertAlmostEqual(arr(e, "g1")[0, 0], 0.9)
        self.assertAlmostEqual(arr(e, "m2")[0, 0], 0.9)
        self.assertEqual(e["e2"], "Not applicable")

    def test_d6_gradient_clipping_and_d8_formula(self):
        e = env(BASE + "agent.AgentOptions"
                ".CriticOptimizerOptions.LearnRate=1;"
                "agent.AgentOptions.CriticOptimizerOptions"
                ".GradientThreshold=0.1;" + EXP +
                "e.Reward=10;e.IsDone=1;learn(agent,e);"
                "q=getValue(getCritic(agent),{1},{1});")
        self.assertAlmostEqual(arr(e, "q")[0, 0], 0.1, places=12)
        # D8: documented decay formula has no clamp at EpsilonMin
        e = env(BASE + "agent.AgentOptions"
                ".EpsilonGreedyExploration.Epsilon=0.011;"
                "agent.AgentOptions.EpsilonGreedyExploration"
                ".EpsilonDecay=0.5;" + EXP +
                "learn(agent,e);"
                "ep=agent.AgentOptions.EpsilonGreedyExploration"
                ".Epsilon;")
        self.assertAlmostEqual(arr(e, "ep")[0, 0], 0.0055,
                               places=12)
        # D7: Elements column is the documented orientation
        e = env(BASE + "sz=size(obs.Elements);")
        np.testing.assert_allclose(arr(e, "sz"), [[5, 1]])

    def test_help_examples_run(self):
        names = ("append class isa rlQAgent rlSARSAAgent "
                 "rlQValueFunction rlVectorQValueFunction "
                 "rlValueFunction rlQAgentOptions "
                 "rlSARSAAgentOptions rlOptimizerOptions "
                 "rlTrainingOptions rlReplayMemory "
                 "allExperiences sample resize getCritic "
                 "setCritic getAction getValue getMaxQValue "
                 "getModel learn rlDQNAgentOptions rlDQNAgent "
                 "rlFunctionEnv rlSimulationOptions sim "
                 "train").split()
        for name in names:
            help_text = mr.BUILTIN_HELP.get(name, "")
            self.assertIn("مثال:", help_text, name)
            example = help_text.split("مثال:", 1)[1].strip() \
                .splitlines()[0]
            mr.run_source(example)


if __name__ == "__main__":
    unittest.main()
