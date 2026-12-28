#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 661 Reinforcement Learning compat.

D1-D8 of step 658 (fuzz658-fa.md) addressed in
ext_compat661.py: 37 overrides and 7 new documented names
(getLearnableParameters, setLearnableParameters, setModel,
state2idx, idx2state, action2idx, idx2action).  Witnesses:
documented MathWorks contracts (getCritic/setCritic for the
seven agents incl. twin critics and actor-only PG, cell-form
getAction with UseExplorationPolicy, SAC TargetEntropy=-A,
NumHiddenUnit MLP from initOpts, DoubleIntegrator-Discrete
and BasicGridWorld obstacles from the official examples,
whole-T row validation, MDP ResetFcn/step), independent
recomputation (MLP softmax forward, CartPole Euler step,
DoubleIntegrator reward), and seeded one-step bandits with
known optima for train (discrete reward=action, continuous
reward=-(a-0.5)^2).  One expectedFailure pin per defect for
the unverified remainder.  The step-658 fuzz basket still
reports mismatches=0 (test_fuzz658.py); its D1/D2/D4/D6/D8
pins were removed because the documented forms now pass,
D3/D5/D7 stay pinned there.
"""
import math
import unittest

import numpy as np

import mr

OVERRIDES = ("getCritic setCritic getActor setActor "
             "getAction train sim learn reset step evaluate "
             "getValue getMaxQValue getModel isobject isa "
             "rlDiscreteCategoricalActor "
             "rlContinuousGaussianActor "
             "rlContinuousDeterministicActor "
             "rlValueFunction rlQValueFunction "
             "rlVectorQValueFunction rlPGAgent rlACAgent "
             "rlPPOAgent rlTRPOAgent rlDDPGAgent "
             "rlTD3Agent rlSACAgent rlPGAgentOptions "
             "rlACAgentOptions rlPPOAgentOptions "
             "rlTRPOAgentOptions rlDDPGAgentOptions "
             "rlTD3AgentOptions rlSACAgentOptions "
             "rlPredefinedEnv").split()
NEW = ("getLearnableParameters setLearnableParameters "
       "setModel state2idx idx2state action2idx "
       "idx2action").split()


def env(src):
    return mr.run_source(src).env


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


DISCRETE_BANDIT = """
rng(661);
env=rlFunctionEnv(rlNumericSpec([1 1]), ...
    rlFiniteSetSpec([-1 1]), ...
    @(a,d) deal(1,a,1,d), @() deal(1,[]));
agent=%s(rlNumericSpec([1 1]),rlFiniteSetSpec([-1 1]));
agent.AgentOptions.ActorOptimizerOptions.LearnRate=0.2;
agent.AgentOptions.CriticOptimizerOptions.LearnRate=0.05;
opts=rlTrainingOptions('MaxEpisodes',60, ...
    'MaxStepsPerEpisode',1,'StopTrainingCriteria','None');
stats=train(agent,env,opts);
out=evaluate(getActor(agent),{1});
s=[out{1}(2); sum(stats.EpisodeReward); ...
   stats.TotalAgentSteps];
"""

CONTINUOUS_BANDIT = """
rng(661);
act=rlNumericSpec([1 1],'LowerLimit',-1,'UpperLimit',1);
env=rlFunctionEnv(rlNumericSpec([1 1]),act, ...
    @(a,d) deal(1,-(a-0.5)^2,1,d), @() deal(1,[]));
agent=%s(rlNumericSpec([1 1]),act);
agent.AgentOptions.MiniBatchSize=8;
agent.AgentOptions.NumWarmStartSteps=8;
agent.AgentOptions.ActorOptimizerOptions.LearnRate=0.05;
opts=rlTrainingOptions('MaxEpisodes',80, ...
    'MaxStepsPerEpisode',1,'StopTrainingCriteria','None');
stats=train(agent,env,opts);
a=getAction(agent,{1});
s=[a{1}; stats.TotalAgentSteps; ...
   agent.ExperienceBuffer.Length];
"""


class TestCompat661(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(OVERRIDES), 37)
        self.assertEqual(len(NEW), 7)
        for n in OVERRIDES + NEW:
            self.assertIn(n, mr.BUILTINS, n)

    def test_help_examples_run(self):
        for n in OVERRIDES + NEW:
            help_text = mr.BUILTIN_HELP[n]
            self.assertIn("مثال:", help_text, n)
            example = help_text.split("مثال:", 1)[1].strip()
            mr.run_source(example)

    # ----- D1: critic accessors -----
    def test_d1_get_set_critic(self):
        e = env("""
agents={rlPGAgent(rlNumericSpec([2 1]),rlFiniteSetSpec([-1 1])), ...
  rlACAgent(rlNumericSpec([2 1]),rlFiniteSetSpec([-1 1])), ...
  rlPPOAgent(rlNumericSpec([2 1]),rlFiniteSetSpec([-1 1])), ...
  rlTRPOAgent(rlNumericSpec([2 1]),rlFiniteSetSpec([-1 1])), ...
  rlDDPGAgent(rlNumericSpec([2 1]),rlNumericSpec([1 1])), ...
  rlTD3Agent(rlNumericSpec([2 1]),rlNumericSpec([1 1])), ...
  rlSACAgent(rlNumericSpec([2 1]),rlNumericSpec([1 1]))};
s=zeros(7,1);
for i=1:7
  c=getCritic(agents{i});
  agents{i}=setCritic(agents{i},c);
  s(i)=size(getCritic(agents{i}),2);
end
""")
        # twin critics for TD3/SAC, single elsewhere
        self.assertEqual(get(e).ravel().tolist(),
                         [1, 1, 1, 1, 1, 2, 2])

    def test_d1_pg_actor_only(self):
        e = env("""
actor=rlDiscreteCategoricalActor({@(x)[1;x(1)],zeros(2,2)}, ...
  rlNumericSpec([2 1]),rlFiniteSetSpec([-1 1]));
agent=rlPGAgent(actor);
s=[isempty(getCritic(agent)); ...
   agent.AgentOptions.UseBaseline];
""")
        self.assertEqual(get(e).ravel().tolist(), [1, 0])

    @unittest.expectedFailure
    def test_d1_pin_getnormalizer(self):
        # documented getNormalizer(actor) is still absent
        env("actor=rlDiscreteCategoricalActor("
            "{@(x)[1;x(1)],zeros(2,2)},rlNumericSpec([2 1]),"
            "rlFiniteSetSpec([-1 1])); "
            "s=getNormalizer(actor);")

    # ----- D2: action / sim / learn / train -----
    def test_d2_discrete_bandit_train(self):
        for cls in ("rlPGAgent", "rlACAgent", "rlPPOAgent",
                    "rlTRPOAgent"):
            e = env(DISCRETE_BANDIT % cls)
            prob, reward, steps = get(e).ravel()
            # optimum is action +1; initial prob is 0.5
            self.assertGreater(prob, 0.6, cls)
            self.assertEqual(steps, 60, cls)
            self.assertGreater(reward, 0, cls)

    def test_d2_continuous_bandit_train(self):
        for cls in ("rlDDPGAgent", "rlTD3Agent",
                    "rlSACAgent"):
            e = env(CONTINUOUS_BANDIT % cls)
            action, steps, length = get(e).ravel()
            # optimum a=0.5; initial greedy action is 0
            self.assertGreater(action, 0.1, cls)
            self.assertEqual(steps, 80, cls)
            self.assertEqual(length, 80, cls)

    def test_d2_sim_learn_getaction(self):
        e = env("""
rng(661);
env=rlPredefinedEnv('BasicGridWorld');
agent=rlPPOAgent(rlFiniteSetSpec(1:25),rlFiniteSetSpec(1:4));
exp=sim(env,agent,rlSimulationOptions('MaxSteps',20));
a=getAction(agent,{2});
actor=getActor(agent);
before=actor.Learnables{1};
e1=struct('Observation',{{2}},'Action',{{4}}, ...
  'NextObservation',{{7}},'Reward',10,'IsDone',0);
agent=learn(agent,e1);
after=getActor(agent).Learnables{1};
s=[numel(exp.Reward); exp.Observation{1}(1); a{1}; ...
   sum(abs(after(:)-before(:)))];
""")
        steps, first_obs, action, change = get(e).ravel()
        self.assertEqual(steps, 20)
        self.assertEqual(first_obs, 2)  # [2,1] column-major
        self.assertIn(action, (1, 2, 3, 4))
        self.assertGreater(change, 0)

    @unittest.expectedFailure
    def test_d2_pin_parallel_train(self):
        # documented UseParallel training is not implemented
        env("""
env=rlFunctionEnv(rlNumericSpec([1 1]), ...
  rlFiniteSetSpec([-1 1]),@(a,d) deal(1,a,1,d), ...
  @() deal(1,[]));
agent=rlPPOAgent(rlNumericSpec([1 1]), ...
  rlFiniteSetSpec([-1 1]));
opts=rlTrainingOptions('MaxEpisodes',2, ...
  'UseParallel',true);
stats=train(agent,env,opts);
s=stats.TotalAgentSteps;
""")

    # ----- D3: deep-network models -----
    def test_d3_mlp_actor_forward(self):
        e = env("""
net=[featureInputLayer(2); fullyConnectedLayer(3); ...
  reluLayer; fullyConnectedLayer(2)];
actor=rlDiscreteCategoricalActor(net, ...
  rlNumericSpec([2 1]),rlFiniteSetSpec([-1 1]));
actor=setLearnableParameters(actor, ...
  {[1 0;0 1;1 1];[0;0;0];[1 0 -1;0 1 1];[0.5;-0.5]});
out=evaluate(actor,{[1;-1]});
s=out{1};
""")
        # hidden relu([1;-1;0])=[1;0;0], logits [1.5;-0.5]
        p2 = 1.0 / (1.0 + math.exp(2.0))
        np.testing.assert_allclose(
            get(e).ravel(), [1 - p2, p2], atol=1e-12)

    def test_d3_mlp_critic_and_model_roundtrip(self):
        e = env("""
net=[featureInputLayer(2); fullyConnectedLayer(3); ...
  reluLayer; fullyConnectedLayer(1)];
critic=rlValueFunction(net,rlNumericSpec([2 1]));
critic=setLearnableParameters(critic, ...
  {[1 0;0 1;1 1];[0;0;0];[1 2 -1];0.25});
v=getValue(critic,{[1;2]});
model=getModel(critic);
critic2=rlValueFunction(model,rlNumericSpec([2 1]));
v2=getValue(critic2,{[1;2]});
critic=setModel(critic,{@(x)[1;x(1)],ones(2,1)});
v3=getValue(critic,{[3;0]});
s=[v{1}; v2{1}; v3{1}];
""")
        # relu([1;2;3]) -> 1+4-3+0.25 = 2.25; basis [1;3]
        np.testing.assert_allclose(
            get(e).ravel(), [2.25, 2.25, 4.0], atol=1e-12)

    @unittest.expectedFailure
    def test_d3_pin_lstm_actor(self):
        # documented recurrent actor networks are not built
        env("""
net=[sequenceInputLayer(2); lstmLayer(8); ...
  fullyConnectedLayer(2)];
actor=rlDiscreteCategoricalActor(net, ...
  rlNumericSpec([2 1]),rlFiniteSetSpec([-1 1]));
s=actor.UseDevice;
""")

    # ----- D4: initialization options -----
    def test_d4_init_options_mlp(self):
        e = env("""
initOpts=rlAgentInitializationOptions( ...
  'NumHiddenUnit',64,'Normalization','rescale-symmetric');
obs=rlNumericSpec([2 1],'LowerLimit',[0;0], ...
  'UpperLimit',[1;1]);
agent=rlPPOAgent(obs,rlFiniteSetSpec([-1 1]),initOpts);
actor=getActor(agent);
out=evaluate(actor,{[1;1]});
s=[size(actor.Learnables{1},1); sum(out{1}); ...
   strcmp(actor.Normalization,'rescale-symmetric')];
""")
        hidden, total, norm = get(e).ravel()
        self.assertEqual(hidden, 64)
        self.assertAlmostEqual(total, 1.0, places=12)
        self.assertEqual(norm, 1)

    def test_d4_rnn_rejected_pg_trpo(self):
        for cls in ("rlPGAgent", "rlTRPOAgent"):
            with self.assertRaises(Exception, msg=cls):
                env(f"""
initOpts=rlAgentInitializationOptions('UseRNN',true);
agent={cls}(rlNumericSpec([2 1]), ...
  rlFiniteSetSpec([-1 1]),initOpts);
""")

    @unittest.expectedFailure
    def test_d4_pin_default_network(self):
        # documented default agent (no initOpts) builds a
        # deep network with NumHiddenUnit=256 hidden units
        e = env("""
agent=rlPPOAgent(rlNumericSpec([2 1]), ...
  rlFiniteSetSpec([-1 1]));
actor=getActor(agent);
s=size(actor.Learnables{1},1);
""")
        self.assertEqual(float(get(e).ravel()[0]), 256.0)

    # ----- D5: predefined environments -----
    def test_d5_double_integrator_discrete(self):
        e = env("""
env=rlPredefinedEnv('DoubleIntegrator-Discrete');
s=[env.ActionInfo.Elements; env.MaxForce; env.Ts; ...
   env.Q(1,1); env.Q(2,2); env.R];
""")
        np.testing.assert_allclose(
            get(e).ravel(),
            [-2, 0, 2, 2, 0.1, 10, 1, 0.01], atol=1e-12)

    def test_d5_basic_gridworld_obstacles(self):
        e = env("""
env=rlPredefinedEnv('BasicGridWorld');
model=env.Model;
east=action2idx(model,'E');
% [3,2] is state 8, obstacle [3,3] is state 13
s=[model.T(8,8,east); model.T(8,13,east); ...
   numel(model.ObstacleStates)];
""")
        np.testing.assert_allclose(
            get(e).ravel(), [1, 0, 4], atol=1e-12)

    @unittest.expectedFailure
    def test_d5_pin_waterfall(self):
        # documented WaterFall grid worlds are not built
        env("env=rlPredefinedEnv("
            "'WaterFallGridWorld-Deterministic'); "
            "s=env.Ts;")

    # ----- D6: option defaults -----
    def test_d6_sac_target_entropy(self):
        e = env("""
agent=rlSACAgent(rlNumericSpec([2 1]), ...
  rlNumericSpec([3 1]));
agent2=rlSACAgent(rlNumericSpec([2 1]), ...
  rlFiniteSetSpec([-1 1]));
opts=rlSACAgentOptions();
s=[agent.AgentOptions.EntropyWeightOptions ...
     .TargetEntropy; ...
   agent2.AgentOptions.EntropyWeightOptions ...
     .TargetEntropy; ...
   opts.EntropyWeightOptions.OptimizerParameters ...
     .GradientDecayFactor; ...
   islogical(opts.InfoToSave.Optimizer)];
""")
        np.testing.assert_allclose(
            get(e).ravel(), [-3, -2, 0.9, 1], atol=1e-12)

    @unittest.expectedFailure
    def test_d6_pin_entropy_options_ctor(self):
        # documented rl.option.EntropyWeightOptions
        # constructor is still absent
        env("e=rl.option.EntropyWeightOptions(); "
            "s=e.EntropyWeight;")

    # ----- D7: MDP model validation -----
    def test_d7_whole_t_validation(self):
        with self.assertRaises(Exception):
            env("""
mdp=createMDP(3,2);
T=mdp.T; T(1,:,1)=[0.5 0.2 0]; mdp.T=T;
""")
        e = env("""
mdp=createMDP(3,2);
T=mdp.T; T(1,:,1)=[0.5 0.5 0]; mdp.T=T;
s=mdp.T(1,2,1);
""")
        self.assertEqual(float(get(e).ravel()[0]), 0.5)

    def test_d7_obstacle_terminal_assign(self):
        e = env("""
gw=createGridWorld(3,3);
east=action2idx(gw,'E');
gw.ObstacleStates="[2,2]";
% [2,1] is state 2, obstacle [2,2] is state 5
stay=gw.T(2,2,east);
blocked=gw.T(2,5,east);
gw.TerminalStates="[3,3]";
s=[stay; blocked; sum(gw.T(9,:,east)); ...
   state2idx(gw,'[2,2]'); action2idx(gw,'N')];
""")
        np.testing.assert_allclose(
            get(e).ravel(), [1, 0, 0, 5, 1], atol=1e-12)

    @unittest.expectedFailure
    def test_d7_pin_indexed_t_assign(self):
        # documented: a T row not summing to 0 or 1 throws,
        # also for indexed assignment mdp.T(1,1,1)=0.5
        with self.assertRaises(Exception):
            env("mdp=createMDP(3,2); mdp.T(1,1,1)=0.5;")

    # ----- D8: environment reset/step -----
    def test_d8_mdp_reset_step(self):
        e = env("""
mdp=createMDP(3,2);
T=zeros(3,3,2);
T(1,2,1)=1; T(2,3,1)=1; T(3,3,1)=1; T(:,:,2)=eye(3);
mdp.T=T;
R=zeros(3,3,2); R(2,3,1)=5; mdp.R=R;
mdp.TerminalStates="s3";
env=rlMDPEnv(mdp);
env.ResetFcn=@() 2;
o=reset(env);
[o2,r,d]=step(env,1);
s=[o; o2; r; double(d)];
""")
        np.testing.assert_allclose(
            get(e).ravel(), [2, 3, 5, 1], atol=1e-12)

    def test_d8_cartpole_step(self):
        e = env("""
env=rlPredefinedEnv('CartPole-Discrete');
env.State=[0;0;0.1;0];
[o2,r,d]=step(env,10);
s=[o2; r; double(d)];
""")
        # independent Euler step, documented equations
        x, xdot, theta, thetadot = 0.0, 0.0, 0.1, 0.0
        force, gravity = 10.0, 9.8
        mass_cart, mass_pole, half_len = 1.0, 0.1, 0.5
        system_mass = mass_cart + mass_pole
        temp = (force + mass_pole * half_len
                * thetadot ** 2 * math.sin(theta)) \
            / system_mass
        theta_ddot = (gravity * math.sin(theta)
                      - math.cos(theta) * temp) / (
            half_len * (4.0 / 3.0 - mass_pole
                        * math.cos(theta) ** 2
                        / system_mass))
        x_ddot = temp - mass_pole * half_len \
            * theta_ddot * math.cos(theta) / system_mass
        expected = [x + 0.02 * xdot, xdot + 0.02 * x_ddot,
                    theta + 0.02 * thetadot,
                    thetadot + 0.02 * theta_ddot, 1, 0]
        np.testing.assert_allclose(
            get(e).ravel(), expected, atol=1e-12)

    def test_d8_double_integrator_step(self):
        e = env("""
env=rlPredefinedEnv('DoubleIntegrator-Continuous');
env.State=[1;0];
[o2,r,d]=step(env,1);
s=[o2; r; double(d)];
""")
        # v=0.1, x=1.01, r=-Ts*(10*x^2+v^2+0.01*u^2)
        expected = [1.01, 0.1,
                    -0.1 * (10 * 1.01 ** 2 + 0.01 + 0.01),
                    0]
        np.testing.assert_allclose(
            get(e).ravel(), expected, atol=1e-12)

    @unittest.expectedFailure
    def test_d8_pin_pendulum_image(self):
        # documented pendulum-with-image env reset/step
        env("env=rlPredefinedEnv("
            "'SimplePendulumWithImage-Discrete'); "
            "s=reset(env);")


if __name__ == "__main__":
    unittest.main()
