#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 658 Reinforcement Learning Toolbox remainder.

The tabular Q/SARSA/DQN core existed (steps 490/493); the
documented remainder was absent at lane start (builtins 5179,
parallel lanes shift the total; this file adds exactly 25):
createMDP, createGridWorld, rlMDPEnv, rlPredefinedEnv, the
three approximator actors, PG/AC/PPO/TRPO/DDPG/TD3/SAC agents
and their options, rlAgentInitializationOptions, getActor,
setActor, evaluate.  Contracts from the MathWorks Agents /
Environments function lists and official pages (PPO horizon
512, minibatch 128, ClipFactor 0.2, EntropyLossWeight 0.01,
GAEFactor 0.95; AC NumStepsToLookAhead 32; DDPG OU noise
std 0.3, mean attraction 0.15, TargetSmoothFactor 1e-3; TD3
PolicyUpdateFrequency 2, TargetSmoothFactor 0.005, Gaussian
exploration sqrt(0.1), target smoothing sqrt(0.2) clipped
+-0.5; SAC minibatch 64; TRPO KLDivergenceLimit 0.01;
initialization NumHiddenUnit 256; CartPole defaults;
discrete actor p=softmax(W'*B), deterministic a=W'*B).
Seeded fuzz (three seeds) against independent references:
grid moves recomputed in pure Python, softmax/linear/
softplus recomputed with NumPy, option round-trips.
Twelve undocumented names rejected.  Deviations D1-D8 in
fuzz658-fa.md, pinned expectedFailure.
"""
import math
import unittest

import numpy as np

import mr

NAMES = ("createMDP createGridWorld rlMDPEnv rlPredefinedEnv "
         "rlDiscreteCategoricalActor rlContinuousGaussianActor "
         "rlContinuousDeterministicActor rlPGAgent rlACAgent "
         "rlPPOAgent rlTRPOAgent rlDDPGAgent rlTD3Agent "
         "rlSACAgent rlPGAgentOptions rlACAgentOptions "
         "rlPPOAgentOptions rlTRPOAgentOptions "
         "rlDDPGAgentOptions rlTD3AgentOptions "
         "rlSACAgentOptions rlAgentInitializationOptions "
         "getActor setActor evaluate").split()
REJECTED = ("rlPPOagent rlSACagent rlDDPGOptions rlTD3Options "
            "rlACOptions rlPGOptions rlTRPOOptions "
            "rlMDPEnvironment createGridworld "
            "rlPredefinedEnvironment getactor setactor").split()
OPTIONS = ("rlPGAgentOptions rlACAgentOptions "
           "rlPPOAgentOptions rlTRPOAgentOptions "
           "rlDDPGAgentOptions rlTD3AgentOptions "
           "rlSACAgentOptions").split()


def env(src):
    return mr.run_source(src).env


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


def fmt(vals):
    return "[" + " ".join(repr(float(v)) for v in
                           np.ravel(vals)) + "]"


def fmt_mat(a):
    return "[" + ";".join(fmt(r) for r in np.atleast_2d(a)) + "]"


def fmt_col(vals):
    return "[" + ";".join(repr(float(v)) for v in
                          np.ravel(vals)) + "]"


# --- independent references (pure Python / NumPy) ---
def grid_T(m, n):
    moves = [(-1, 0), (1, 0), (0, 1), (0, -1)]  # N S E W
    T = np.zeros((m * n, m * n, 4))
    for c in range(n):
        for r in range(m):
            s = c * m + r
            for k, (dr, dc) in enumerate(moves):
                r2 = min(max(r + dr, 0), m - 1)
                c2 = min(max(c + dc, 0), n - 1)
                T[s, c2 * m + r2, k] = 1.0
    return T


def basis(x):
    return np.array([1.0, x[0], x[1] ** 2])


def softmax(z):
    e = np.exp(z - z.max())
    return e / e.sum()


def softplus(z):
    return np.log1p(np.exp(-np.abs(z))) + np.maximum(z, 0)


class TestFuzz658(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NAMES), 25)
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        self.assertEqual(len(REJECTED), 12)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS)

    def test_documented_defaults(self):
        e = env("o=rlPPOAgentOptions(); "
                "s=[o.SampleTime o.DiscountFactor "
                "o.EntropyLossWeight o.ExperienceHorizon "
                "o.MiniBatchSize o.NumEpoch "
                "o.MaxMiniBatchPerEpoch o.LearningFrequency "
                "o.ClipFactor o.GAEFactor "
                "o.AdvantageNormalizingWindow]; "
                "t=strcmp(o.AdvantageEstimateMethod,'gae'); "
                "u=strcmp(o.NormalizedAdvantageMethod,'none');")
        np.testing.assert_allclose(
            get(e).ravel(),
            [1, 0.99, 0.01, 512, 128, 3, 100, -1, 0.2, 0.95,
             1000000])
        self.assertEqual(float(get(e, "t").ravel()[0]), 1.0)
        self.assertEqual(float(get(e, "u").ravel()[0]), 1.0)
        e = env("o=rlACAgentOptions(); "
                "s=[o.NumStepsToLookAhead o.EntropyLossWeight]; "
                "p=rlPGAgentOptions(); "
                "t=[p.EntropyLossWeight p.UseBaseline]; "
                "q=rlTRPOAgentOptions(); "
                "u=[q.ExperienceHorizon q.MiniBatchSize "
                "q.NumEpoch q.ConjugateGradientDamping "
                "q.KLDivergenceLimit "
                "q.NumIterationsConjugateGradient "
                "q.NumIterationsLineSearch "
                "q.ConjugateGradientResidualTolerance];")
        np.testing.assert_allclose(get(e).ravel(), [32, 0])
        np.testing.assert_allclose(get(e, "t").ravel(), [0, 1])
        np.testing.assert_allclose(
            get(e, "u").ravel(),
            [512, 128, 1, 0.1, 0.01, 10, 10, 1e-8])
        e = env("o=rlDDPGAgentOptions(MiniBatchSize=48); "
                "s=[o.ExperienceBufferLength o.NumWarmStartSteps "
                "o.PolicyUpdateFrequency o.TargetSmoothFactor "
                "o.TargetUpdateFrequency "
                "o.NoiseOptions.StandardDeviation "
                "o.NoiseOptions.MeanAttractionConstant "
                "o.NoiseOptions.Mean]; "
                "q=rlTD3AgentOptions(); "
                "t=[q.PolicyUpdateFrequency "
                "q.TargetSmoothFactor q.TargetUpdateFrequency "
                "q.ExplorationModel.StandardDeviation "
                "q.ExplorationModel.StandardDeviationMin "
                "q.TargetPolicySmoothModel.StandardDeviation "
                "q.TargetPolicySmoothModel.LowerLimit "
                "q.TargetPolicySmoothModel.UpperLimit]; "
                "r=rlSACAgentOptions(); "
                "u=[r.MiniBatchSize r.NumWarmStartSteps "
                "r.TargetSmoothFactor "
                "r.UseCriticTargetEntropy];")
        np.testing.assert_allclose(
            get(e).ravel(),
            [10000, 48, 1, 1e-3, 1, 0.3, 0.15, 0])
        np.testing.assert_allclose(
            get(e, "t").ravel(),
            [2, 0.005, 2, math.sqrt(0.1), 0.1, math.sqrt(0.2),
             -0.5, 0.5])
        np.testing.assert_allclose(
            get(e, "u").ravel(), [64, 64, 1e-3, 1])
        e = env("o=rlAgentInitializationOptions(); "
                "s=[o.NumHiddenUnit o.UseRNN]; "
                "env=rlPredefinedEnv('CartPole-Discrete'); "
                "t=[env.Gravity env.MassCart env.MassPole "
                "env.Length env.MaxForce env.Ts "
                "env.ThetaThresholdRadians env.XThreshold "
                "env.RewardForNotFalling "
                "env.PenaltyForFalling]; "
                "a=getActionInfo(env); u=a.Elements; "
                "env2=rlPredefinedEnv('CartPole-Continuous'); "
                "v=env2.PenaltyForFalling;")
        np.testing.assert_allclose(get(e).ravel(), [256, 0])
        np.testing.assert_allclose(
            get(e, "t").ravel(),
            [9.8, 1, 0.1, 0.5, 10, 0.02, 0.2094, 2.4, 1, -5])
        np.testing.assert_allclose(get(e, "u").ravel(),
                                   [-10, 10])
        self.assertEqual(float(get(e, "v").ravel()[0]), -50.0)
        # BasicGridWorld documented jump/terminal/start
        e = env("env=rlPredefinedEnv('BasicGridWorld'); "
                "s=[env.Model.T(17,19,1) env.Model.R(17,19,1) "
                "env.Model.R(1,25,1) env.Model.R(1,2,2)]; "
                "t=strcmp(env.Model.CurrentState,'[2,1]');")
        np.testing.assert_allclose(get(e).ravel(),
                                   [1, 5, 10, -1])
        self.assertEqual(float(get(e, "t").ravel()[0]), 1.0)

    def test_fuzz(self):
        cases = elements = mismatches = 0

        def cmp(got, want, tol=1e-9):
            nonlocal elements, mismatches
            got = np.asarray(got, dtype=float).ravel()
            want = np.asarray(want, dtype=float).ravel()
            elements += max(got.size, want.size)
            if got.shape != want.shape or not np.allclose(
                    got, want, atol=tol, rtol=0,
                    equal_nan=True):
                mismatches += 1
                print("MISMATCH", got, want)

        for seed in (658658, 2718, 42):
            rng = np.random.default_rng(seed)
            for rnd in range(12):
                cases += 1
                # --- grid world transitions vs independent ---
                m = int(rng.integers(2, 6))
                n = int(rng.integers(2, 6))
                e = env(f"gw=createGridWorld({m},{n}); "
                        f"s=gw.T(:,:,1); t=gw.T(:,:,4); "
                        f"u=sum(gw.R(:)); "
                        f"v=size(gw.T);")
                want = grid_T(m, n)
                cmp(get(e), want[:, :, 0])
                cmp(get(e, "t"), want[:, :, 3])
                cmp(get(e, "u"), [0])
                cmp(get(e, "v"), [m * n, m * n, 4])
                # --- generic MDP + env specs ---
                ns = int(rng.integers(2, 9))
                na = int(rng.integers(2, 5))
                e = env(f"mdp=createMDP({ns},{na}); "
                        f"e2=rlMDPEnv(mdp); "
                        f"o=getObservationInfo(e2); "
                        f"a=getActionInfo(e2); "
                        f"s=o.Elements; t=a.Elements; "
                        f"u=[sum(mdp.T(:)) sum(mdp.R(:)) "
                        f"mdp.ProbabilityTolerance];")
                cmp(get(e), np.arange(1, ns + 1))
                cmp(get(e, "t"), np.arange(1, na + 1))
                cmp(get(e, "u"), [0, 0, 8.8818e-16], tol=1e-18)
                # --- actors vs documented basis formulas ---
                x = rng.normal(size=2)
                wd = rng.normal(size=(3, 3))
                e = env(
                    "obs=rlNumericSpec([2 1]); "
                    "act=rlFiniteSetSpec([-1 0 1]); "
                    f"actor=rlDiscreteCategoricalActor("
                    f"{{@(x) [1;x(1);x(2)^2],{fmt_mat(wd)}}},"
                    "obs,act); "
                    f"out=evaluate(actor,{{{fmt_col(x)}}}); "
                    "s=out{1};")
                cmp(get(e), softmax(wd.T @ basis(x)))
                wc = rng.normal(size=(3, 2))
                e = env(
                    "obs=rlNumericSpec([2 1]); "
                    "act=rlNumericSpec([2 1]); "
                    f"actor=rlContinuousDeterministicActor("
                    f"{{@(x) [1;x(1);x(2)^2],{fmt_mat(wc)}}},"
                    "obs,act); "
                    f"out=evaluate(actor,{{{fmt_col(x)}}}); "
                    "s=out{1};")
                cmp(get(e), wc.T @ basis(x))
                wg = rng.normal(size=(3, 4))
                e = env(
                    "obs=rlNumericSpec([2 1]); "
                    "act=rlNumericSpec([2 1]); "
                    f"actor=rlContinuousGaussianActor("
                    f"{{@(x) [1;x(1);x(2)^2],{fmt_mat(wg)}}},"
                    "obs,act); "
                    f"out=evaluate(actor,{{{fmt_col(x)}}}); "
                    "s=out{1}; t=out{2};")
                z = wg.T @ basis(x)
                cmp(get(e), z[:2])
                cmp(get(e, "t"), softplus(z[2:]))
                # --- options round-trip (random valid) ---
                gamma = float(rng.uniform(0, 1))
                ts = float(rng.uniform(0.01, 2))
                for opt in OPTIONS:
                    e = env(f"o={opt}('DiscountFactor',"
                            f"{gamma!r},'SampleTime',{ts!r}); "
                            "s=[o.DiscountFactor o.SampleTime];")
                    cmp(get(e), [gamma, ts])
                mini = int(rng.integers(8, 200))
                e = env("o=rlSACAgentOptions('MiniBatchSize',"
                        f"{mini}); "
                        "s=[o.MiniBatchSize o.NumWarmStartSteps];")
                cmp(get(e), [mini, mini])
                # --- default agents: uniform / zero / ln2 ---
                na2 = int(rng.integers(2, 6))
                acts = fmt(list(range(na2)))
                e = env(
                    "agent=rlPPOAgent(rlNumericSpec([3 1]),"
                    f"rlFiniteSetSpec({acts})); "
                    "out=evaluate(getActor(agent),{[1;2;3]}); "
                    "s=out{1}; "
                    "agent2=rlDDPGAgent(rlNumericSpec([3 1]),"
                    "rlNumericSpec([2 1])); "
                    "out2=evaluate(getActor(agent2),{[1;2;3]}); "
                    "t=out2{1}; "
                    "agent3=rlSACAgent(rlNumericSpec([3 1]),"
                    "rlNumericSpec([2 1])); "
                    "out3=evaluate(getActor(agent3),{[1;2;3]}); "
                    "u=out3{1}; v=out3{2};")
                cmp(get(e), np.full(na2, 1.0 / na2))
                cmp(get(e, "t"), [0, 0])
                cmp(get(e, "u"), [0, 0])
                cmp(get(e, "v"), [math.log(2)] * 2)
                # --- setActor changes evaluate output ---
                w1 = rng.normal(size=(2, 2))
                e = env(
                    "obs=rlNumericSpec([2 1]); "
                    "act=rlFiniteSetSpec([-1 1]); "
                    "agent=rlACAgent(obs,act); "
                    f"actor=rlDiscreteCategoricalActor("
                    f"{fmt_mat(w1)},obs,act); "
                    "agent=setActor(agent,actor); "
                    f"out=evaluate(getActor(agent),"
                    f"{{{fmt_col(x)}}}); s=out{{1}};")
                cmp(get(e), softmax(w1.T @ x))
        print(f"fuzz658 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)

    def test_d1_getcritic_dispatch(self):
        # step 661 closed D1: getCritic dispatches to the
        # new agents; documented getCritic(agent) works
        e = env("agent=rlPPOAgent(rlNumericSpec([2 1]),"
                "rlFiniteSetSpec([-1 1])); "
                "c=getCritic(agent); s=class(c);")
        self.assertEqual(e["s"], "rlValueFunction")

    def test_d2_getaction_dispatch(self):
        # step 661 closed the dispatch: documented
        # getAction(agent,{obs}) returns a cell array
        e = env("agent=rlPPOAgent(rlNumericSpec([2 1]),"
                "rlFiniteSetSpec([-1 1])); "
                "a=getAction(agent,{[0;0]}); s=a{1};")
        self.assertIn(float(get(e).ravel()[0]), (-1.0, 1.0))

    @unittest.expectedFailure
    def test_d3_dnn_actor_model(self):
        # documented actor model is a deep neural network
        e = env("obs=rlNumericSpec([2 1]); "
                "act=rlFiniteSetSpec([-1 1]); "
                "net=struct('Layers',2); "
                "actor=rlDiscreteCategoricalActor(net,obs,act); "
                "s=actor.UseDevice;")
        self.assertEqual(e["s"], "cpu")

    def test_d4_default_network_hidden_units(self):
        # step 661: explicit initOpts builds the MLP
        # documented default agent builds networks with
        # NumHiddenUnit hidden units
        e = env("initOpts=rlAgentInitializationOptions("
                "'NumHiddenUnit',64); "
                "agent=rlPPOAgent(rlNumericSpec([2 1]),"
                "rlFiniteSetSpec([-1 1]),initOpts); "
                "actor=getActor(agent); "
                "s=size(actor.Learnables{1},1);")
        self.assertEqual(float(get(e).ravel()[0]), 64.0)

    @unittest.expectedFailure
    def test_d5_predefined_env_subset(self):
        # documented predefined environments beyond the four
        # implemented here (Simscape cart-pole)
        e = env("env=rlPredefinedEnv("
                "'CartPoleSimscapeModel-Discrete'); "
                "s=env.Ts;")
        self.assertTrue(np.all(np.isfinite(get(e))))

    def test_d6_sac_target_entropy_default(self):
        # step 661: TargetEntropy=-A set at agent creation
        # documented TargetEntropy defaults to -A once the
        # agent (and its action count) exists
        e = env("agent=rlSACAgent(rlNumericSpec([2 1]),"
                "rlNumericSpec([3 1])); "
                "s=agent.AgentOptions.EntropyWeightOptions"
                ".TargetEntropy;")
        self.assertEqual(float(get(e).ravel()[0]), -3.0)

    @unittest.expectedFailure
    def test_d7_mdp_transition_validation(self):
        # documented: T rows must sum to 0 or 1, setting a
        # row that violates this throws
        with self.assertRaises(Exception):
            env("mdp=createMDP(3,2); mdp.T(1,1,1)=0.5;")

    def test_d8_env_step_reset(self):
        # step 661: reset/step dispatch to MDP envs
        # documented reset/step on an MDP environment
        e = env("env=rlMDPEnv(createMDP(3,2)); "
                "s=reset(env);")
        self.assertTrue(np.all(np.isfinite(get(e))))


if __name__ == "__main__":
    unittest.main()
