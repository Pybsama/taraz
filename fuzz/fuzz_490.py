#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 490 differential fuzzer: Reinforcement Learning Toolbox
core (specs, table critics, tabular Q/SARSA agents, options,
replay memory shell).  The suggested Fuzzy Logic family was
already built at step 410, so this lane took RL, whose 25 names
were all absent at lane start.

Three seeds (490490, 2718, 42).  The reference is independent
manual NumPy: Q/SARSA updates Q += alpha*(target-Q) with target
R (terminal) or R+gamma*max_a Q(S',a) (Q) / R+gamma*Q(S',A')
(SARSA, NextAction given), epsilon decay eps*=1-decay while
eps>epsMin, greedy argmax with first-max tie break, and the
documented MathWorks defaults (DiscountFactor 0.99, Epsilon 1,
EpsilonMin 0.01, EpsilonDecay 0.005, LearnRate 0.01,
GradientThreshold Inf, L2 1e-4, MaxEpisodes/MaxSteps 500,
window 5, MaxLength 10000).  Invalid inputs pass only on
EvalError without an undefined marker.
"""
import numpy as np

import mr

SEEDS = (490490, 2718, 42)
stats = {}


def rec(section, n_cases, n_elem, bad):
    c, e, b = stats.get(section, (0, 0, 0))
    stats[section] = (c + n_cases, e + n_elem, b + bad)


def lit(a):
    a = np.asarray(a, dtype=float)
    if a.ndim == 0:
        a = a.reshape(1, 1)
    if a.ndim == 1:
        a = a.reshape(1, -1)
    return "[" + ";".join(" ".join("%.17g" % x for x in row)
                          for row in a) + "]"


def run(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=float)


def cmp(section, got, want, n_cases=1, tol=1e-9):
    got = np.asarray(got, dtype=float)
    want = np.asarray(want, dtype=float)
    if got.shape != want.shape:
        rec(section, n_cases, want.size, want.size)
        return
    bad = int(np.sum(np.abs(got - want) >
                     tol * np.maximum(1.0, np.abs(want))))
    rec(section, n_cases, want.size, bad)


def invalid(section, src):
    try:
        run(src)
        rec(section, 1, 1, 1)
    except mr.EvalError as e:
        rec(section, 1, 1, 1 if "تعریف‌نشده" in str(e) else 0)


def spec_src(obs_el, act_el):
    return (f"obs=rlFiniteSetSpec({lit(obs_el)});"
            f"act=rlFiniteSetSpec({lit(act_el)});")


def main():
    for seed in SEEDS:
        rng = np.random.default_rng(seed)

        # ---- specs ----
        for _ in range(60):
            dim = rng.integers(1, 5, size=int(rng.integers(1, 3)))
            lo = -rng.uniform(0.1, 10)
            hi = rng.uniform(0.1, 10)
            src = (f"s=rlNumericSpec({lit(dim)},'LowerLimit',{lo},"
                   f"'UpperLimit',{hi},'Name','ch');"
                   "d=s.Dimension;a=s.LowerLimit;b=s.UpperLimit;")
            e = run(src)
            want_dim = dim if dim.size > 1 else \
                np.array([dim[0], 1])
            cmp("specs", arr(e, "d"), want_dim.reshape(1, -1))
            cmp("specs", [[arr(e, "a")[0, 0], arr(e, "b")[0, 0]]],
                [[lo, hi]], n_cases=0)
            rec("specs", 0, 1, 0 if e["s"].data[0][0]["Name"]
                == "ch" else 1)
            no = int(rng.integers(2, 9))
            obs_el = np.sort(rng.choice(np.arange(-5, 15), no,
                                        replace=False)).astype(float)
            e = run(spec_src(obs_el, [-1, 1]) +
                    "el=obs.Elements;dm=obs.Dimension;")
            cmp("specs", arr(e, "el"), obs_el.reshape(-1, 1))
            cmp("specs", arr(e, "dm"), [[1, 1]], n_cases=0)

        # ---- table critics: getValue / getMaxQValue / vector /
        # value, batch observations ----
        for _ in range(80):
            no = int(rng.integers(2, 9))
            na = int(rng.integers(2, 6))
            obs_el = np.arange(1, no + 1, dtype=float) * \
                int(rng.integers(1, 4))
            act_el = np.sort(rng.choice(np.arange(-5, 6), na,
                                        replace=False)).astype(float)
            q = rng.normal(0, 3, (no, na))
            batch = rng.integers(0, no, size=7)
            abatch = rng.integers(0, na, size=7)
            src = spec_src(obs_el, act_el)
            src += (f"t=rlTable(obs,act);t.Table={lit(q)};"
                    "c=rlQValueFunction(t,obs,act);"
                    "cv=rlVectorQValueFunction(t,obs,act);"
                    f"ob={lit(obs_el[batch])};"
                    f"ab={lit(act_el[abatch])};"
                    "v=getValue(c,{ob},{ab});"
                    "[m,ix]=getMaxQValue(c,{ob});"
                    "vv=getValue(cv,{ob});"
                    f"vt=rlTable(obs);vt.Table={lit(q[:, :1])};"
                    "vc=rlValueFunction(vt,obs);"
                    "w=getValue(vc,{ob});"
                    "oi=getObservationInfo(c);ai=getActionInfo(c);"
                    "oe=oi.Elements;ae=ai.Elements;")
            e = run(src)
            cmp("critic", arr(e, "v"),
                q[batch, abatch].reshape(1, -1))
            cmp("critic", arr(e, "m"),
                np.max(q[batch], axis=1).reshape(1, -1),
                n_cases=0)
            cmp("critic", arr(e, "ix"),
                (np.argmax(q[batch], axis=1) + 1).reshape(1, -1),
                n_cases=0)
            cmp("critic", arr(e, "vv"), q[batch].T, n_cases=0)
            cmp("critic", arr(e, "w"),
                q[batch, 0].reshape(1, -1), n_cases=0)
            cmp("critic", arr(e, "oe"), obs_el.reshape(-1, 1),
                n_cases=0)
            cmp("critic", arr(e, "ae"), act_el.reshape(-1, 1),
                n_cases=0)

        # ---- tabular Q and SARSA learning vs manual reference --
        for kind in ("q", "sarsa"):
            for _ in range(70):
                no = int(rng.integers(2, 8))
                na = int(rng.integers(2, 5))
                obs_el = np.arange(1, no + 1, dtype=float)
                act_el = np.arange(na, dtype=float) - 1
                q = rng.normal(0, 1, (no, na))
                alpha = float(rng.uniform(0.01, 1.0))
                gamma = float(rng.uniform(0, 1.0))
                eps = float(rng.uniform(0.05, 1.0))
                eps_min = float(rng.uniform(0, 0.05))
                decay = float(rng.uniform(0, 0.2))
                steps = int(rng.integers(1, 25))
                agent_name = "rlQAgent" if kind == "q" \
                    else "rlSARSAAgent"
                src = spec_src(obs_el, act_el)
                src += (f"t=rlTable(obs,act);t.Table={lit(q)};"
                        "c=rlQValueFunction(t,obs,act);"
                        f"agent={agent_name}(c);"
                        f"agent.AgentOptions.DiscountFactor={gamma};"
                        "agent.AgentOptions.CriticOptimizerOptions"
                        f".LearnRate={alpha};"
                        "agent.AgentOptions.EpsilonGreedyExploration"
                        f".Epsilon={eps};"
                        "agent.AgentOptions.EpsilonGreedyExploration"
                        f".EpsilonMin={eps_min};"
                        "agent.AgentOptions.EpsilonGreedyExploration"
                        f".EpsilonDecay={decay};")
                ref = q.copy()
                ref_eps = eps
                for _s in range(steps):
                    i = int(rng.integers(0, no))
                    j = int(rng.integers(0, na))
                    i2 = int(rng.integers(0, no))
                    j2 = int(rng.integers(0, na))
                    r = float(rng.normal(0, 2))
                    done = int(rng.random() < 0.25)
                    src += ("e=struct();"
                            f"e.Observation={{{obs_el[i]}}};"
                            f"e.Action={{{act_el[j]}}};"
                            f"e.Reward={r};"
                            f"e.NextObservation={{{obs_el[i2]}}};"
                            f"e.IsDone={done};"
                            f"e.NextAction={{{act_el[j2]}}};"
                            "agent=learn(agent,e);")
                    if done:
                        target = r
                    elif kind == "q":
                        target = r + gamma * np.max(ref[i2])
                    else:
                        target = r + gamma * ref[i2, j2]
                    ref[i, j] += alpha * (target - ref[i, j])
                    if ref_eps > eps_min:
                        ref_eps *= (1 - decay)
                src += ("m=getModel(getCritic(agent));T=m.Table;"
                        "ep=agent.AgentOptions"
                        ".EpsilonGreedyExploration.Epsilon;")
                e = run(src)
                cmp(f"learn_{kind}", arr(e, "T"), ref)
                cmp(f"learn_{kind}", arr(e, "ep"), [[ref_eps]],
                    n_cases=0)

        # ---- greedy getAction (incl. exploration with eps=0) --
        for _ in range(60):
            no = int(rng.integers(2, 9))
            na = int(rng.integers(2, 6))
            obs_el = np.arange(1, no + 1, dtype=float)
            act_el = np.sort(rng.choice(np.arange(-5, 6), na,
                                        replace=False)).astype(float)
            q = rng.normal(0, 3, (no, na))
            batch = rng.integers(0, no, size=9)
            explore = int(rng.random() < 0.5)
            src = spec_src(obs_el, act_el)
            src += (f"t=rlTable(obs,act);t.Table={lit(q)};"
                    "c=rlQValueFunction(t,obs,act);"
                    "agent=rlQAgent(c);"
                    f"agent.UseExplorationPolicy={explore};"
                    "agent.AgentOptions.EpsilonGreedyExploration"
                    ".Epsilon=0;"
                    f"a=getAction(agent,{{{lit(obs_el[batch])}}});"
                    "av=a{1};")
            e = run(src)
            want = act_el[np.argmax(q[batch], axis=1)]
            cmp("getaction", arr(e, "av"), want.reshape(1, -1))

        # ---- options defaults and name-value ----
        for _ in range(40):
            gamma = float(rng.uniform(0, 1))
            lr = float(rng.uniform(0.001, 0.5))
            me = int(rng.integers(1, 2000))
            src = (f"o=rlQAgentOptions('DiscountFactor',{gamma});"
                   "d=o.DiscountFactor;st=o.SampleTime;"
                   "ep=o.EpsilonGreedyExploration.Epsilon;"
                   "em=o.EpsilonGreedyExploration.EpsilonMin;"
                   "ed=o.EpsilonGreedyExploration.EpsilonDecay;"
                   "cl=o.CriticOptimizerOptions.LearnRate;"
                   f"oo=rlOptimizerOptions('LearnRate',{lr});"
                   "ol=oo.LearnRate;gt=oo.GradientThreshold;"
                   "l2=oo.L2RegularizationFactor;"
                   f"to=rlTrainingOptions('MaxEpisodes',{me});"
                   "a1=to.MaxEpisodes;a2=to.MaxStepsPerEpisode;"
                   "a3=to.ScoreAveragingWindowLength;"
                   "a4=to.StopTrainingValue;")
            e = run(src)
            got = [arr(e, k)[0, 0] for k in
                   "d st ep em ed cl ol l2 a1 a2 a3 a4".split()]
            want = [gamma, 1, 1, 0.01, 0.005, 0.01, lr, 1e-4,
                    me, 500, 5, 500]
            cmp("options", [got], [want])
            rec("options", 0, 2,
                (0 if np.isinf(arr(e, "gt")[0, 0]) else 1) +
                (0 if e["oo"].data[0][0]["Algorithm"] == "adam"
                 else 1))

        # ---- replay memory shell + validateExperience ----
        for _ in range(40):
            maxlen = int(rng.integers(0, 20000))
            no = int(rng.integers(2, 8))
            src = (f"obs=rlFiniteSetSpec({lit(np.arange(1, no+1))});"
                   "act=rlFiniteSetSpec([-1 1]);"
                   f"b=rlReplayMemory(obs,act,{maxlen});"
                   "ml=b.MaxLength;ln=b.Length;"
                   f"e=struct();e.Observation={{{no}}};"
                   "e.Action={1};e.Reward=0.5;"
                   "e.NextObservation={1};e.IsDone=1;"
                   "validateExperience(b,e);"
                   "all=allExperiences(b);sz=size(all);")
            e = run(src)
            cmp("buffer", [[arr(e, "ml")[0, 0],
                           arr(e, "ln")[0, 0]]],
                [[maxlen, 0]])
            # empty struct array is 0x0 here, 0x1 in MATLAB (D7)
            cmp("buffer", arr(e, "sz"), [[0, 0]], n_cases=0)

    # ---- invalid inputs (once, seed-independent) ----
    base = ("obs=rlFiniteSetSpec(1:5);act=rlFiniteSetSpec([-1 1]);"
            "agent=rlQAgent(obs,act);")
    for src in (
            "s=rlNumericSpec([0 1]);",
            "s=rlNumericSpec([2 1],'LowerLimit',5,'UpperLimit',1);",
            "s=rlFiniteSetSpec([]);",
            "s=rlFiniteSetSpec([1 2;3 4]);",
            "t=rlTable(rlNumericSpec([2 1]));",
            base + "t=rlTable(obs,act);t.Table=zeros(3,2);"
                   "c=rlQValueFunction(t,obs,act);",
            base + "a=getAction(agent,{99});",
            base + "c=getCritic(agent);q=getValue(c,{1},{7});",
            "o=rlQAgentOptions('DiscountFactor',1.5);",
            "o=rlOptimizerOptions('LearnRate',-1);",
            "o=rlOptimizerOptions('Algorithm','bfgs');",
            "o=rlTrainingOptions('MaxEpisodes',0);",
            "o=rlTrainingOptions('StopTrainingCriteria','Nope');",
            base + "agent=rlQAgent(rlNumericSpec([2 1]),act);",
            base + "e=struct();e.Observation={1};"
                   "agent=learn(agent,e);",
            base + "b=rlReplayMemory(obs,act);x=sample(b,2);",
            base + "b=rlReplayMemory(obs,act);"
                   "e=struct();e.Observation={99};e.Action={1};"
                   "e.Reward=0;e.NextObservation={1};e.IsDone=0;"
                   "validateExperience(b,e);",
            "x=getAction(1,{1});",
    ):
        invalid("invalid", src)

    total_c = total_e = total_b = 0
    print("| section | cases | elements | mismatches |")
    print("|---|---:|---:|---:|")
    for section in sorted(stats):
        c, e, b = stats[section]
        total_c += c
        total_e += e
        total_b += b
        print(f"| {section} | {c} | {e} | {b} |")
    print(f"| **total** | **{total_c}** | **{total_e}** | "
          f"**{total_b}** |")


if __name__ == "__main__":
    main()
