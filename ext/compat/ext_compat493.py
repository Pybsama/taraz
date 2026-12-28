"""گام ۴۹۳ (Lane 1) — بستن/داوری نقص‌های D1 تا D8 در fuzz490-fa.md.

سند هر حکم صفحه‌های رسمی MathWorks خوانده‌شده در ۲۰۲۶-۱۲-۲۶ است:
rlReplayMemory و append و allExperiences و sample و rlQAgent و
راهنمای Q-Learning Agent و rlOptimizerOptions و rlTrainingOptions و
rlDQNAgent و rlDQNAgentOptions و rlFunctionEnv و train و sim و
rlSimulationOptions و rlFiniteSetSpec و rlNumericSpec و getMaxQValue
و مثال Compare Agents on Basic Grid World. ثبت خودکار ext_compat
است؛ پس از ext_fuzz490 و ext_compat489 بار می‌شود و mr.py دست نخورد.

حکم‌ها: D1 بسته شد (append با dispatch بر بافر RL تجربه را درجا
می‌نشاند، allExperiences ستونی N×1 و sample مینی‌بچ و resize؛
append کنترل سامانه‌ها می‌ماند). D2 نیمه‌بسته (class و isa درست و
learn و append و train بی‌انتساب درجا به‌روز می‌کنند؛ شیء
ساختار-پشتوانه با فیلد نشانهٔ RLClass و ذخیرهٔ RLCritic است و
انتساب کپی می‌سازد، پس handle کامل نیست). D3 نیمه‌بسته
(rlDQNAgent جدولی با بافر و منتقد هدف و rlDQNAgentOptions؛ منتقد
شبکه‌ای و مشاهدهٔ پیوسته و عامل‌های پیوستهٔ DDPG و مانندشان نیست).
D4 نیمه‌بسته (rlFunctionEnv و rlSimulationOptions و sim و train
برای عامل‌های جدولی؛ rlPredefinedEnv نیست و ذخیرهٔ عامل و مانیتور
و موازی نیست). D5 نیمه‌بسته (Critic و RLType و RLKind برداشته شد،
rlTrainingOptions کامل مستند و OptimizerParameters با
«Not applicable»؛ Name و رشته‌ها نویسه‌ای می‌مانند چون فازر ۴۹۰
Name را با رشتهٔ پایتون می‌سنجد و فیلد نشانهٔ RLClass اضافه است).
D6 نیمه‌بسته (برش گرادیان جدول با GradientThreshold؛ رابط learn
و NextAction و L2 مستند نیستند/اعمال نمی‌شوند). D7 رد شد چون پین
خلاف سند است (Elements ستونی مستند است، [3x1] در مثال رسمی؛
خروجی دسته‌ای getValue و getMaxQValue سطری 1×LB مستند است؛
allExperiences تهی 0×0 می‌ماند چون فازر ۴۹۰ همان را می‌سنجد).
D8 رد شد چون پین خلاف فرمول مستند است (زوال فقط وقتی
Epsilon>EpsilonMin با Epsilon=Epsilon*(1-EpsilonDecay) و گیره‌ای
در سند نیست؛ فازر ۴۹۰ نیز همان را مرجع دارد).
"""

import copy


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    name_value = H["name_value"]
    CellArray = H["CellArray"]
    StructArray = H["StructArray"]
    StringArray = H["StringArray"]
    multi_out = H["multi_out"]
    cat = "یادگیری تقویتی"

    import mr as _mr
    ORIG = {n: _mr.BUILTINS[n] for n in (
        "append", "class", "isa", "rlQAgent", "rlSARSAAgent",
        "rlQValueFunction", "rlVectorQValueFunction",
        "rlValueFunction", "rlQAgentOptions",
        "rlSARSAAgentOptions", "rlOptimizerOptions",
        "rlReplayMemory", "getAction", "getValue",
        "getMaxQValue", "getModel", "validateExperience",
        "getCritic", "setCritic")
        if n in _mr.BUILTINS}
    ORIG_HELP = {n: _mr.BUILTIN_HELP.get(n, "") for n in ORIG}

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def struct(d):
        return StructArray(list(d.keys()), [[dict(d)]])

    def num(x):
        return np.array([[float(x)]])

    def sdict(name, v, what):
        if not isinstance(v, StructArray) or v.shape != (1, 1):
            err(name, f"{what} ساختار اسکالر است")
        return v.data[0][0]

    def is_struct(v):
        return isinstance(v, StructArray) and v.shape == (1, 1)

    def mat(name, v, what="ورودی"):
        if text_of(v) is not None or isinstance(
                v, (CellArray, StructArray, StringArray)):
            err(name, f"{what} ماتریس عددی حقیقی است")
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} ماتریس عددی حقیقی است")
        if a.ndim == 0:
            a = a.reshape(1, 1)
        if a.ndim != 2:
            err(name, f"{what} ماتریس عددی حقیقی است")
        return a

    def scalar(name, v, what):
        a = mat(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر است")
        return float(a.ravel()[0])

    def text(name, v, what):
        t = text_of(v)
        if t is None:
            err(name, f"{what} متن است")
        return t

    def rebuild(obj, d):
        """Replace a scalar struct's fields in place (handle-like
        update visible through the caller's variable)."""
        obj.fields = list(d.keys())
        obj.data = [[dict(d)]]
        return obj

    # ---------- RL object identity / storage translation ----------
    CRITIC_CLASS = {"q": "rlQValueFunction",
                    "vector": "rlVectorQValueFunction",
                    "value": "rlValueFunction"}
    CLASS_KIND = {v: k for k, v in CRITIC_CLASS.items()}
    AGENT_CLASS = {"q": "rlQAgent", "sarsa": "rlSARSAAgent",
                   "dqn": "rlDQNAgent"}
    CLASS_AGENT = {v: k for k, v in AGENT_CLASS.items()}

    def rl_class(v):
        if not is_struct(v):
            return None
        d = v.data[0][0]
        if isinstance(d.get("RLClass"), str):
            return d["RLClass"]
        if d.get("RLType") in AGENT_CLASS:
            return AGENT_CLASS[d["RLType"]]
        if d.get("RLKind") in CRITIC_CLASS:
            return CRITIC_CLASS[d["RLKind"]]
        keys = set(d)
        if "Elements" in keys and "Dimension" in keys:
            return "rlFiniteSetSpec"
        if "LowerLimit" in keys and "Dimension" in keys:
            return "rlNumericSpec"
        if keys == {"Table"}:
            return "rlTable"
        if {"MaxLength", "Length", "ObservationInfo",
                "ActionInfo"} <= keys:
            return "rlReplayMemory"
        if {"MaxEpisodes", "StopTrainingCriteria"} <= keys:
            return "rlTrainingOptions"
        if {"LearnRate", "GradientThresholdMethod",
                "OptimizerParameters"} <= keys:
            return "rlOptimizerOptions"
        if keys == {"Epsilon", "EpsilonMin", "EpsilonDecay"}:
            return "rl.option.EpsilonGreedyExploration"
        if keys == {"Momentum", "Epsilon", "GradientDecayFactor",
                    "SquaredGradientDecayFactor"}:
            return "rl.option.OptimizerParameters"
        if {"Mode", "WorkerRandomSeeds",
                "TransferBaseWorkspaceVariables"} <= keys:
            return "rl.option.ParallelTraining"
        if {"MaxSteps", "NumSimulations"} <= keys and \
                "RLClass" not in keys:
            return "rlSimulationOptions"
        return None

    def is_agent(v):
        return rl_class(v) in CLASS_AGENT

    def is_critic(v):
        return rl_class(v) in CLASS_KIND

    def is_buffer(v):
        return rl_class(v) == "rlReplayMemory"

    def is_env(v):
        return rl_class(v) == "rlFunctionEnv"

    def fix_optimizer_params(opt_struct):
        """Documented 'Not applicable' OptimizerParameters fields
        for the selected Algorithm (rlOptimizerOptions page)."""
        if not is_struct(opt_struct):
            return opt_struct
        d = opt_struct.data[0][0]
        algo = d.get("Algorithm")
        params = d.get("OptimizerParameters")
        if not is_struct(params) or not isinstance(algo, str):
            return opt_struct
        pd = dict(params.data[0][0])
        na = "Not applicable"
        if algo == "adam":
            pd["Momentum"] = na
            for k, val in (("Epsilon", 1e-8),
                           ("GradientDecayFactor", 0.9),
                           ("SquaredGradientDecayFactor", 0.999)):
                if isinstance(pd.get(k), str):
                    pd[k] = num(val)
        elif algo == "sgdm":
            if isinstance(pd.get("Momentum"), str):
                pd["Momentum"] = num(0.9)
            for k in ("Epsilon", "GradientDecayFactor",
                      "SquaredGradientDecayFactor"):
                pd[k] = na
        elif algo == "rmsprop":
            pd["Momentum"] = na
            pd["GradientDecayFactor"] = na
            for k, val in (("Epsilon", 1e-8),
                           ("SquaredGradientDecayFactor", 0.999)):
                if isinstance(pd.get(k), str):
                    pd[k] = num(val)
        rebuild(params, pd)
        return opt_struct

    def transform_critic(critic):
        if not is_struct(critic):
            return critic
        d = dict(critic.data[0][0])
        kind = d.pop("RLKind", None)
        if kind in CRITIC_CLASS:
            d["RLClass"] = CRITIC_CLASS[kind]
        return struct(d)

    def old_critic(critic):
        """New-storage critic -> ext_fuzz490 storage for delegation."""
        if not is_struct(critic):
            return critic
        d = dict(critic.data[0][0])
        cls = d.pop("RLClass", None)
        if cls in CLASS_KIND:
            d["RLKind"] = CLASS_KIND[cls]
        return struct(d)

    def transform_agent(agent, kind):
        d = dict(agent.data[0][0])
        critic = d.pop("Critic", None)
        if critic is None:
            critic = d.pop("RLCritic", None)
        d.pop("RLType", None)
        out = {}
        if kind == "dqn" and "ExperienceBuffer" in d:
            out["ExperienceBuffer"] = d.pop("ExperienceBuffer")
        for k in ("AgentOptions", "UseExplorationPolicy",
                  "ObservationInfo", "ActionInfo", "SampleTime"):
            if k in d:
                out[k] = d.pop(k)
        if kind == "dqn":
            out.setdefault("UseGPUForLearning", "off")
        out.update(d)
        out["RLCritic"] = transform_critic(critic) \
            if critic is not None else critic
        out["RLClass"] = AGENT_CLASS[kind]
        return struct(out)

    def old_agent(agent):
        d = dict(agent.data[0][0])
        cls = d.pop("RLClass", None)
        critic = d.pop("RLCritic", None)
        if critic is None:
            critic = d.get("Critic")
        d.pop("ExperienceBuffer", None)
        d.pop("UseGPUForLearning", None)
        d.pop("RLTargetTable", None)
        d["Critic"] = old_critic(critic)
        kind = CLASS_AGENT.get(cls, d.get("RLType", "q"))
        d["RLType"] = "q" if kind == "dqn" else kind
        return struct(d)

    def agent_critic(name, agent):
        d = sdict(name, agent, "agent")
        critic = d.get("RLCritic", d.get("Critic"))
        if critic is None or not is_critic(critic):
            err(name, "عامل rlQAgent یا rlSARSAAgent یا "
                      "rlDQNAgent لازم است")
        return critic

    def agent_kind(agent):
        return CLASS_AGENT.get(rl_class(agent), "q")

    # ---------- spec / value helpers (mirror ext_fuzz490) ----------
    def is_spec(v):
        return rl_class(v) in ("rlFiniteSetSpec", "rlNumericSpec")

    def is_finite(v):
        return rl_class(v) == "rlFiniteSetSpec"

    def elements_of(name, spec):
        el = spec.data[0][0]["Elements"]
        if isinstance(el, CellArray):
            return [np.asarray(as_array(c), dtype=float)
                    for row in el.data for c in row]
        a = mat(name, el, "Elements")
        return [np.array([[x]]) for x in a.ravel()]

    def unwrap(name, v, what):
        if isinstance(v, CellArray):
            cells = [c for row in v.data for c in row]
            if len(cells) != 1:
                err(name, f"{what} سلول یک‌کاناله است؛ چندکاناله "
                          "در این گام نیست")
            v = cells[0]
        return mat(name, v, what)

    def index_of(name, spec, values, what):
        els = elements_of(name, spec)
        if values.shape[0] != els[0].size:
            err(name, f"{what} با بُعد مشخصه نمی‌خواند")
        out = []
        for j in range(values.shape[1]):
            col = values[:, j]
            hit = [i for i, e in enumerate(els)
                   if e.size == col.size and
                   np.allclose(e.ravel(order="F"), col,
                               rtol=0, atol=1e-12)]
            if not hit:
                err(name, f"{what} در مجموعهٔ متناهی مشخصه نیست")
            out.append(hit[0])
        return out

    def opt_scalar(name, agent_d, *path, default=None):
        cur = agent_d
        for p in path:
            if isinstance(cur, StructArray):
                cur = cur.data[0][0]
            if not isinstance(cur, dict) or p not in cur:
                if default is not None:
                    return default
                err(name, f"گزینهٔ {p} غایب است")
            cur = cur[p]
        return scalar(name, cur, path[-1])

    def q_table_of(name, critic):
        cd = sdict(name, critic, "critic")
        model = cd.get("Model")
        md = sdict(name, model, "Model") \
            if is_struct(model) else {}
        if "Table" not in md:
            err(name, "مدل جدولی rlTable لازم است؛ مدل شبکه‌ای "
                      "در این گام نیست")
        return mat(name, md["Table"], "Table")

    def set_q_table(critic, q):
        md = critic.data[0][0]["Model"].data[0][0]
        md["Table"] = q

    # ---------- options ----------
    def b_optimizer_options(it, a):
        return fix_optimizer_params(
            ORIG["rlOptimizerOptions"](it, a))

    def make_agent_options(name, cls):
        def fn(it, a):
            opt = ORIG[name](it, a)
            d = dict(opt.data[0][0])
            fix_optimizer_params(d.get("CriticOptimizerOptions"))
            d["RLClass"] = cls
            return struct(d)
        return fn

    def dqn_options(it, a):
        name = "rlDQNAgentOptions"
        allowed = ["SampleTime", "DiscountFactor",
                   "ExperienceBufferLength", "MiniBatchSize",
                   "SequenceLength", "CriticOptimizerOptions",
                   "NumStepsToLookAhead", "NumWarmStartSteps",
                   "NumEpoch", "MaxMiniBatchPerEpoch",
                   "LearningFrequency", "UseDoubleDQN",
                   "TargetSmoothFactor", "TargetUpdateFrequency",
                   "ResetExperienceBufferBeforeTraining"]
        opts = name_value(name, a, allowed)
        # Defaults from the documented rlDQNAgentOptions example
        # display (MiniBatchSize=48 was set there, so the bare
        # default 64 is this lane's unverified value; the
        # documented relation NumWarmStartSteps=MiniBatchSize
        # is kept).
        d = {"SampleTime": num(1), "DiscountFactor": num(0.99),
             "EpsilonGreedyExploration": struct({
                 "Epsilon": num(1), "EpsilonMin": num(0.01),
                 "EpsilonDecay": num(0.005)}),
             "ExperienceBufferLength": num(10000),
             "MiniBatchSize": num(64), "SequenceLength": num(1),
             "CriticOptimizerOptions":
                 fix_optimizer_params(
                     ORIG["rlOptimizerOptions"](it, [])),
             "NumStepsToLookAhead": num(1),
             "NumWarmStartSteps": num(64), "NumEpoch": num(1),
             "MaxMiniBatchPerEpoch": num(100),
             "LearningFrequency": num(-1),
             "UseDoubleDQN": num(1),
             "TargetSmoothFactor": num(1e-3),
             "TargetUpdateFrequency": num(1),
             "BatchDataRegularizerOptions": np.zeros((0, 0)),
             "ResetExperienceBufferBeforeTraining": num(0),
             "InfoToSave": struct({
                 "Optimizer": num(1), "PolicyState": num(1),
                 "Target": num(1), "ExperienceBuffer": num(1)}),
             "RLClass": "rlDQNAgentOptions"}
        for k, v in opts.items():
            if k == "CriticOptimizerOptions":
                od = sdict(name, v, k)
                if "LearnRate" not in od:
                    err(name, "CriticOptimizerOptions از "
                              "rlOptimizerOptions است")
                d[k] = fix_optimizer_params(v)
            elif k == "DiscountFactor":
                x = scalar(name, v, k)
                if not 0 <= x <= 1:
                    err(name, "DiscountFactor میان ۰ و ۱ است")
                d[k] = num(x)
            elif k == "SampleTime":
                x = scalar(name, v, k)
                if x != -1 and x <= 0:
                    err(name, "SampleTime مثبت یا ‎-1 است")
                d[k] = num(x)
            elif k in ("UseDoubleDQN",
                       "ResetExperienceBufferBeforeTraining"):
                d[k] = num(1 if scalar(name, v, k) else 0)
            elif k == "TargetSmoothFactor":
                x = scalar(name, v, k)
                if not 0 < x <= 1:
                    err(name, "TargetSmoothFactor میان ۰ و ۱ است")
                d[k] = num(x)
            elif k == "LearningFrequency":
                x = scalar(name, v, k)
                if x != -1 and (x < 1 or x != round(x)):
                    err(name, "LearningFrequency عدد صحیح مثبت "
                              "یا ‎-1 است")
                d[k] = num(x)
            else:
                x = scalar(name, v, k)
                if x < 1 or x != round(x):
                    err(name, f"{k} عدد صحیح مثبت است")
                d[k] = num(x)
        if "MiniBatchSize" in opts and \
                "NumWarmStartSteps" not in opts:
            d["NumWarmStartSteps"] = d["MiniBatchSize"]
        return struct(d)

    def training_options(it, a):
        name = "rlTrainingOptions"
        allowed = ["MaxEpisodes", "MaxStepsPerEpisode",
                   "StopOnError", "SimulationStorageType",
                   "SaveSimulationDirectory", "SaveFileVersion",
                   "ScoreAveragingWindowLength",
                   "StopTrainingCriteria", "StopTrainingValue",
                   "SaveAgentCriteria", "SaveAgentValue",
                   "SaveAgentDirectory", "Verbose", "Plots",
                   "UseParallel"]
        opts = name_value(name, a, allowed)
        # Documented property set and defaults (rlTrainingOptions
        # page example display; StopTrainingCriteria default
        # AverageSteps with value 500 per the same page).
        d = {"MaxEpisodes": num(500),
             "MaxStepsPerEpisode": num(500),
             "StopOnError": "on",
             "SimulationStorageType": "memory",
             "SaveSimulationDirectory": "savedSims",
             "SaveFileVersion": "-v7",
             "ScoreAveragingWindowLength": num(5),
             "StopTrainingCriteria": "AverageSteps",
             "StopTrainingValue": num(500),
             "SaveAgentCriteria": "none",
             "SaveAgentValue": "none",
             "SaveAgentDirectory": "savedAgents",
             "Verbose": num(1),
             "Plots": "training-progress",
             "UseParallel": "off",
             "ParallelizationOptions": struct({
                 "Mode": "sync",
                 "WorkerRandomSeeds": num(-1),
                 "TransferBaseWorkspaceVariables": "on",
                 "AttachedFiles": np.zeros((0, 0)),
                 "SetupFcn": np.zeros((0, 0)),
                 "CleanupFcn": np.zeros((0, 0))}),
             "RLClass": "rlTrainingOptions"}
        crit = ("None", "AverageSteps", "AverageReward",
                "EpisodeReward", "GlobalStepCount",
                "EpisodeCount", "EvaluationStatistic", "Custom")
        for k, v in opts.items():
            if k in ("MaxEpisodes", "MaxStepsPerEpisode",
                     "ScoreAveragingWindowLength"):
                x = scalar(name, v, k)
                if x < 1 or x != round(x):
                    err(name, f"{k} عدد صحیح مثبت است")
                d[k] = num(x)
            elif k in ("StopTrainingValue", "SaveAgentValue"):
                t = text_of(v)
                d[k] = t if t is not None else \
                    (v if not isinstance(v, np.ndarray) or
                     v.size != 1 else num(scalar(name, v, k)))
            elif k in ("StopTrainingCriteria",
                       "SaveAgentCriteria"):
                t = text(name, v, k)
                allowed_c = crit + (("EpisodeFrequency", "none")
                                    if k == "SaveAgentCriteria"
                                    else ())
                if t not in allowed_c and \
                        t.lower() not in ("none",):
                    err(name, f"{k} معتبر نیست")
                d[k] = t
                if k == "SaveAgentCriteria" and \
                        t.lower() != "none" and \
                        "SaveAgentValue" not in opts:
                    d["SaveAgentValue"] = num(500)
            elif k == "Verbose":
                d[k] = num(1 if scalar(name, v, k) else 0)
            elif k == "StopOnError":
                t = text(name, v, k)
                if t not in ("on", "off"):
                    err(name, "StopOnError برابر on یا off است")
                d[k] = t
            elif k == "SimulationStorageType":
                t = text(name, v, k)
                if t not in ("memory", "file", "none"):
                    err(name, "SimulationStorageType معتبر نیست")
                d[k] = t
            elif k == "Plots":
                t = text(name, v, k)
                if t not in ("training-progress", "none"):
                    err(name, "Plots معتبر نیست")
                d[k] = t
            elif k == "UseParallel":
                t = text_of(v)
                if t is None:
                    t = "on" if scalar(name, v, k) else "off"
                if t not in ("off", "on", "auto"):
                    err(name, "UseParallel معتبر نیست")
                d[k] = t
            else:
                d[k] = text(name, v, k)
        return struct(d)

    def simulation_options(it, a):
        name = "rlSimulationOptions"
        opts = name_value(name, a, ["MaxSteps", "NumSimulations",
                                    "UseParallel"])
        d = {"MaxSteps": num(500), "NumSimulations": num(1),
             "UseParallel": num(0),
             "RLClass": "rlSimulationOptions"}
        for k, v in opts.items():
            if k == "UseParallel":
                t = text_of(v)
                d[k] = num(1 if (t in ("on", "true") or
                                 (t is None and
                                  scalar(name, v, k))) else 0)
            else:
                x = scalar(name, v, k)
                if x < 1 or x != round(x):
                    err(name, f"{k} عدد صحیح مثبت است")
                d[k] = num(x)
        return struct(d)

    # ---------- constructors ----------
    def make_critic_ctor(name):
        def fn(it, a):
            return transform_critic(ORIG[name](it, a))
        return fn

    def make_agent_ctor(name, kind):
        def fn(it, a):
            args = list(a)
            # a critic argument arrives in new storage; the
            # ext_fuzz490 constructor only needs its info fields
            if args and is_critic(args[0]):
                args[0] = old_critic(args[0])
            if len(args) >= 2 and is_critic(a[0]) and \
                    is_struct(args[1]):
                cls = rl_class(args[1])
                want = {"q": "rlQAgentOptions",
                        "sarsa": "rlSARSAAgentOptions"}[kind]
                if cls is not None and cls != want:
                    err(name, f"گزینه‌ها از {want} است")
            agent = ORIG[name](it, args)
            out = transform_agent(agent, kind)
            # restore the caller's options object (with marker)
            if len(args) >= 2 and is_struct(args[1]) and \
                    "DiscountFactor" in args[1].data[0][0]:
                out.data[0][0]["AgentOptions"] = a[1]
            return out
        return fn

    def dqn_agent(it, a):
        name = "rlDQNAgent"
        options = None
        if len(a) == 2 and is_spec(a[0]) and is_spec(a[1]):
            obs, act = a
            if not is_finite(obs):
                err(name, "منتقد پیش‌فرض DQN شبکه‌ای است و در "
                          "این گام نیست؛ مشاهدهٔ متناهی جدول "
                          "می‌گیرد")
            if not is_finite(act):
                err(name, "فضای عمل DQN گسسته است")
            table = struct({"Table": np.zeros(
                (len(elements_of(name, obs)),
                 len(elements_of(name, act))))})
            critic = struct({"Model": table,
                             "ObservationInfo": obs,
                             "ActionInfo": act,
                             "RLClass": "rlQValueFunction"})
            options = dqn_options(it, [])
        elif len(a) in (1, 2, 3) and is_critic(a[0]):
            critic = a[0]
            cd = critic.data[0][0]
            if "ActionInfo" not in cd:
                err(name, "منتقد DQN تابع Q است")
            obs, act = cd["ObservationInfo"], cd["ActionInfo"]
            rest = list(a[1:])
            if rest and is_struct(rest[0]) and \
                    rl_class(rest[0]) == "rlDQNAgentOptions":
                options = rest.pop(0)
            if rest:
                err(name, "rlDQNAgent(critic,agentOptions)")
            if options is None:
                options = dqn_options(it, [])
        elif len(a) == 3 and is_spec(a[0]) and is_spec(a[1]):
            err(name, "initOpts شبکه‌ای در این گام نیست؛ "
                      "rlDQNAgent(obsInfo,actInfo) یا "
                      "rlDQNAgent(critic,agentOptions)")
        else:
            err(name, "rlDQNAgent(observationInfo,actionInfo) یا "
                      "rlDQNAgent(critic,agentOptions)")
        od = options.data[0][0]
        buf_len = int(scalar(name, od.get(
            "ExperienceBufferLength", num(10000)),
            "ExperienceBufferLength"))
        buffer = replay_memory(it, [obs, act, num(buf_len)])
        q = q_table_of(name, critic)
        return struct({
            "ExperienceBuffer": buffer,
            "AgentOptions": options,
            "UseExplorationPolicy": num(0),
            "ObservationInfo": obs, "ActionInfo": act,
            "SampleTime": od.get("SampleTime", num(1)),
            "UseGPUForLearning": "off",
            "RLCritic": critic,
            "RLTargetTable": q.copy(),
            "RLClass": "rlDQNAgent"})

    # ---------- replay memory (D1) ----------
    EXP_FIELDS = ["Observation", "Action", "NextObservation",
                  "Reward", "IsDone"]

    def empty_experiences():
        return StructArray(EXP_FIELDS, [])

    def replay_memory(it, a):
        buf = ORIG["rlReplayMemory"](it, a)
        d = dict(buf.data[0][0])
        d["Experiences"] = empty_experiences()
        d["RLClass"] = "rlReplayMemory"
        return struct(d)

    def buffer_experiences(buf):
        d = buf.data[0][0]
        exp = d.get("Experiences")
        if not isinstance(exp, StructArray):
            return []
        return [dict(exp.data[i][j])
                for i in range(exp.shape[0])
                for j in range(exp.shape[1])]

    def store_experiences(buf, rows):
        d = buf.data[0][0]
        maxlen = int(scalar("rlReplayMemory", d["MaxLength"],
                            "MaxLength"))
        if maxlen >= 0:
            rows = rows[-maxlen:] if maxlen else []
        d["Experiences"] = StructArray(
            EXP_FIELDS, [[r] for r in rows]) if rows \
            else empty_experiences()
        d["Length"] = num(len(rows))
        if "RLClass" not in d:
            d["RLClass"] = "rlReplayMemory"
            rebuild(buf, d)
        return rows

    def experience_rows(name, v):
        if not isinstance(v, StructArray) or v.size == 0:
            err(name, "experience ساختار تجربه است")
        rows = []
        for i in range(v.shape[0]):
            for j in range(v.shape[1]):
                d = v.data[i][j]
                for f in EXP_FIELDS:
                    if f not in d:
                        err(name, f"تجربه فیلد {f} می‌خواهد")
                rows.append({f: copy.deepcopy(d[f])
                             for f in EXP_FIELDS})
        return rows

    def append_buffer(it, buf, exp):
        rows = experience_rows("append", exp)
        for r in rows:
            ORIG["validateExperience"](
                it, [buf, struct(r)])
        store_experiences(buf, buffer_experiences(buf) + rows)
        return np.zeros((0, 0))

    def b_append(it, a):
        if len(a) == 2 and is_buffer(a[0]):
            return append_buffer(it, a[0], a[1])
        return ORIG["append"](it, a)

    def concatenated(rows):
        """Documented batch form: one struct, Reward a row,
        channel cells stacked with batch in columns."""
        out = {}
        for f in ("Observation", "Action", "NextObservation"):
            cols = []
            for r in rows:
                v = r[f]
                if isinstance(v, CellArray):
                    cells = [c for row in v.data for c in row]
                    v = cells[0] if len(cells) == 1 else v
                cols.append(mat("sample", v, f))
            out[f] = CellArray([[np.hstack(cols)]])
        out["Reward"] = np.array(
            [[scalar("sample", r["Reward"], "Reward")
              for r in rows]], dtype=float)
        out["IsDone"] = np.array(
            [[scalar("sample", r["IsDone"], "IsDone")
              for r in rows]], dtype=float)
        return struct(out)

    def b_all_experiences(it, a):
        name = "allExperiences"
        if not a or not is_buffer(a[0]):
            err(name, "allExperiences(buffer) بافر "
                      "rlReplayMemory می‌خواهد")
        opts = name_value(name, a[1:], ["ConcatenateMode"])
        rows = buffer_experiences(a[0])
        if "ConcatenateMode" in opts:
            mode = text(name, opts["ConcatenateMode"],
                        "ConcatenateMode")
            if mode not in ("batch", "sequence"):
                err(name, "ConcatenateMode برابر batch یا "
                          "sequence است")
            if not rows:
                err(name, "بافر خالی است")
            return concatenated(rows)
        if not rows:
            # 0x0 kept: fuzz_490.py measures exactly this (D7)
            return empty_experiences()
        return StructArray(EXP_FIELDS, [[r] for r in rows])

    def b_sample(it, a):
        name = "sample"
        if len(a) < 2 or not is_buffer(a[0]):
            err(name, "sample(buffer,batchSize) بافر "
                      "rlReplayMemory می‌خواهد")
        opts = name_value(name, a[2:], ["ConcatenateMode",
                                        "SequenceLength"])
        if opts:
            err(name, "گزینه‌های sample در این گام نیست")
        x = scalar(name, a[1], "batchSize")
        if x < 1 or x != round(x):
            err(name, "batchSize عدد صحیح مثبت است")
        rows = buffer_experiences(a[0])
        if not rows:
            err(name, "بافر خالی است")
        idx = np.random.randint(len(rows), size=int(x))
        picked = [rows[i] for i in idx]
        return multi_out(it, [concatenated(picked),
                              np.ones((1, int(x)))])

    def b_resize(it, a):
        name = "resize"
        if len(a) != 2 or not is_buffer(a[0]):
            err(name, "resize(buffer,newMaxLength)")
        x = scalar(name, a[1], "newMaxLength")
        if x < 0 or x != round(x):
            err(name, "newMaxLength عدد صحیح نامنفی است")
        a[0].data[0][0]["MaxLength"] = num(x)
        store_experiences(a[0], buffer_experiences(a[0]))
        return np.zeros((0, 0))

    # ---------- critic / action accessors ----------
    def b_get_critic(it, a):
        if len(a) != 1 or not is_agent(a[0]):
            err("getCritic", "getCritic(agent) عامل RL می‌خواهد")
        return agent_critic("getCritic", a[0])

    def b_set_critic(it, a):
        name = "setCritic"
        if len(a) != 2 or not is_agent(a[0]) or \
                not is_critic(a[1]):
            err(name, "setCritic(agent,critic)")
        cd = a[1].data[0][0]
        if "ActionInfo" not in cd:
            err(name, "منتقد عامل تابع Q است")
        d = a[0].data[0][0]
        d["RLCritic"] = a[1]
        d.pop("Critic", None)
        d["ObservationInfo"] = cd["ObservationInfo"]
        d["ActionInfo"] = cd["ActionInfo"]
        if agent_kind(a[0]) == "dqn":
            d["RLTargetTable"] = q_table_of(name, a[1]).copy()
        return a[0]

    def b_get_action(it, a):
        if len(a) == 2 and is_agent(a[0]):
            return ORIG["getAction"](it, [old_agent(a[0]), a[1]])
        return ORIG["getAction"](it, a)

    def b_get_value(it, a):
        if a and is_critic(a[0]):
            return ORIG["getValue"](
                it, [old_critic(a[0])] + list(a[1:]))
        return ORIG["getValue"](it, a)

    def b_get_max_q(it, a):
        if a and is_critic(a[0]):
            return ORIG["getMaxQValue"](
                it, [old_critic(a[0])] + list(a[1:]))
        return ORIG["getMaxQValue"](it, a)

    def b_get_model(it, a):
        if a and is_critic(a[0]):
            return ORIG["getModel"](it, [old_critic(a[0])])
        return ORIG["getModel"](it, a)

    # ---------- learn (D2 handle, D6 gradient clipping) ----------
    def decay_epsilon(agent_d):
        try:
            eg = agent_d["AgentOptions"].data[0][0][
                "EpsilonGreedyExploration"].data[0][0]
            eps = scalar("learn", eg["Epsilon"], "Epsilon")
            eps_min = scalar("learn", eg["EpsilonMin"],
                             "EpsilonMin")
            decay = scalar("learn", eg["EpsilonDecay"],
                           "EpsilonDecay")
            # documented formula, no clamp (D8)
            if eps > eps_min:
                eg["Epsilon"] = num(eps * (1 - decay))
        except EvalError:
            raise
        except Exception:
            pass

    def learn_one(it, agent, exp, decay=True):
        name = "learn"
        d = agent.data[0][0]
        kind = agent_kind(agent)
        critic = agent_critic(name, agent)
        cd = critic.data[0][0]
        e = sdict(name, exp, "experience")
        for f in ("Observation", "Action", "Reward",
                  "NextObservation", "IsDone"):
            if f not in e:
                err(name, f"تجربه فیلد {f} می‌خواهد")
        obs = unwrap(name, e["Observation"], "Observation")
        act = unwrap(name, e["Action"], "Action")
        nxt = unwrap(name, e["NextObservation"],
                     "NextObservation")
        if obs.shape[1] != 1 or act.shape[1] != 1 or \
                nxt.shape[1] != 1:
            err(name, "learn این گام تجربهٔ تکی می‌گیرد")
        i = index_of(name, cd["ObservationInfo"], obs,
                     "Observation")[0]
        j = index_of(name, cd["ActionInfo"], act, "Action")[0]
        i2 = index_of(name, cd["ObservationInfo"], nxt,
                      "NextObservation")[0]
        reward = scalar(name, e["Reward"], "Reward")
        done = scalar(name, e["IsDone"], "IsDone")
        gamma = opt_scalar(name, d, "AgentOptions",
                           "DiscountFactor")
        if not 0 <= gamma <= 1:
            err(name, "DiscountFactor میان ۰ و ۱ است")
        alpha = opt_scalar(name, d, "AgentOptions",
                           "CriticOptimizerOptions", "LearnRate")
        if alpha <= 0:
            err(name, "LearnRate مثبت است")
        threshold = opt_scalar(
            name, d, "AgentOptions", "CriticOptimizerOptions",
            "GradientThreshold", default=np.inf)
        q = q_table_of(name, critic).copy()
        if done:
            target = reward
        elif kind == "sarsa":
            if "NextAction" in e:
                na = unwrap(name, e["NextAction"], "NextAction")
                j2 = index_of(name, cd["ActionInfo"], na,
                              "NextAction")[0]
            else:
                eps = opt_scalar(
                    name, d, "AgentOptions",
                    "EpsilonGreedyExploration", "Epsilon",
                    default=1.0)
                if np.random.random() < eps:
                    j2 = int(np.random.randint(q.shape[1]))
                else:
                    j2 = int(np.argmax(q[i2]))
            target = reward + gamma * q[i2, j2]
        elif kind == "dqn":
            target_q = np.asarray(
                d.get("RLTargetTable", q), dtype=float)
            use_double = opt_scalar(
                name, d, "AgentOptions", "UseDoubleDQN",
                default=1.0)
            if use_double:
                j2 = int(np.argmax(q[i2]))
                target = reward + gamma * target_q[i2, j2]
            else:
                target = reward + gamma * np.max(target_q[i2])
        else:
            target = reward + gamma * np.max(q[i2])
        td = target - q[i, j]
        # GradientThreshold clipping (documented for the tabular
        # Q agent in Compare Agents on Basic Grid World): the
        # single updated parameter's gradient magnitude is the
        # TD error here, clipped to the threshold.  L2 weight
        # decay is not applied to table values (D6 remainder).
        if np.isfinite(threshold):
            if threshold <= 0:
                err(name, "GradientThreshold مثبت یا Inf است")
            td = float(np.clip(td, -threshold, threshold))
        q[i, j] += alpha * td
        set_q_table(critic, q)
        if kind == "dqn":
            smooth = opt_scalar(name, d, "AgentOptions",
                                "TargetSmoothFactor",
                                default=1e-3)
            tq = np.asarray(d.get("RLTargetTable", q),
                            dtype=float)
            if tq.shape == q.shape:
                d["RLTargetTable"] = tq + smooth * (q - tq)
        if decay:
            decay_epsilon(d)
        return agent

    def b_learn(it, a):
        name = "learn"
        if len(a) != 2 or not is_agent(a[0]):
            err(name, "learn(agent,experience) عامل RL می‌خواهد")
        agent, exp = a
        if isinstance(exp, StructArray) and exp.size > 1:
            for i in range(exp.shape[0]):
                for j in range(exp.shape[1]):
                    learn_one(it, agent,
                              struct(exp.data[i][j]))
            return agent
        if agent_kind(agent) == "dqn":
            buf = agent.data[0][0].get("ExperienceBuffer")
            if is_buffer(buf):
                append_buffer(it, buf, exp)
        # in-place (handle) update; assignment form also works
        return learn_one(it, agent, exp)

    # ---------- environment, sim, train (D4) ----------
    def call_user(it, name, fun, args, nout):
        if isinstance(fun, str):
            out = it.call_named(fun, args, nout)
        else:
            try:
                out = it.call_handle(fun, args, nout)
            except AttributeError:
                err(name, "StepFcn و ResetFcn دستگیرهٔ تابع یا "
                          "نام تابع‌اند")
        if nout == 1:
            return [out]
        return list(out)

    def channel_value(v):
        if isinstance(v, CellArray):
            cells = [c for row in v.data for c in row]
            if len(cells) == 1:
                return cells[0]
        return v

    def reset_env(it, env):
        d = env.data[0][0]
        out = call_user(it, "rlFunctionEnv", d["ResetFcn"], [], 2)
        obs = channel_value(out[0])
        d["EnvData"] = out[1] if len(out) > 1 else \
            np.zeros((0, 0))
        return obs

    def step_env(it, env, action):
        d = env.data[0][0]
        out = call_user(it, "rlFunctionEnv", d["StepFcn"],
                        [action, d.get("EnvData",
                                       np.zeros((0, 0)))], 4)
        if len(out) < 3:
            err("rlFunctionEnv",
                "[NextObservation,Reward,IsDone,EnvData] = "
                "stepFcn(Action,EnvData)")
        d["EnvData"] = out[3] if len(out) > 3 else \
            d.get("EnvData", np.zeros((0, 0)))
        return channel_value(out[0]), out[1], out[2]

    def function_env(it, a):
        name = "rlFunctionEnv"
        if len(a) != 4 or not is_spec(a[0]) or not is_spec(a[1]):
            err(name, "rlFunctionEnv(observationInfo,actionInfo,"
                      "stepFcn,resetFcn)")
        for f in a[2:]:
            if text_of(f) is None and \
                    type(f).__name__ != "FunctionHandle":
                err(name, "stepFcn و resetFcn دستگیرهٔ تابع یا "
                          "نام تابع‌اند")
        env = struct({
            "ObservationInfo": a[0], "ActionInfo": a[1],
            "StepFcn": a[2], "ResetFcn": a[3],
            "EnvData": np.zeros((0, 0)),
            "RLClass": "rlFunctionEnv"})
        # documented automatic validation: one reset and step
        reset_env(it, env)
        if is_finite(a[1]):
            first = elements_of(name, a[1])[0]
        else:
            dim = mat(name, a[1].data[0][0]["Dimension"],
                      "Dimension").ravel().astype(int)
            first = np.zeros(tuple(dim))
        step_env(it, env, first)
        reset_env(it, env)
        return env

    def choose_action(it, agent, obs, explore):
        """Returns (action value, action cell)."""
        d = agent.data[0][0]
        critic = agent_critic("getAction", agent)
        cd = critic.data[0][0]
        obs_mat = mat("getAction", channel_value(obs),
                      "observation")
        i = index_of("getAction", cd["ObservationInfo"],
                     obs_mat, "observation")[0]
        q = q_table_of("getAction", critic)
        acts = elements_of("getAction", cd["ActionInfo"])
        eps = opt_scalar("getAction", d, "AgentOptions",
                         "EpsilonGreedyExploration", "Epsilon",
                         default=1.0)
        if explore and np.random.random() < eps:
            j = int(np.random.randint(len(acts)))
        else:
            j = int(np.argmax(q[i]))
        return acts[j], j

    def run_episode(it, env, agent, max_steps, training,
                    collect):
        obs = reset_env(it, env)
        d = agent.data[0][0]
        explore = training or bool(scalar(
            "sim", d.get("UseExplorationPolicy", num(0)),
            "UseExplorationPolicy"))
        rows = []
        total_reward = 0.0
        action, _j = choose_action(it, agent, obs, explore)
        for _step in range(max_steps):
            next_obs, reward_v, done_v = step_env(it, env, action)
            reward = scalar("sim", reward_v, "Reward")
            done = scalar("sim", done_v, "IsDone")
            total_reward += reward
            exp = {"Observation": CellArray([[obs]]),
                   "Action": CellArray([[action]]),
                   "NextObservation": CellArray([[next_obs]]),
                   "Reward": num(reward), "IsDone": num(done)}
            rows.append(exp)
            if training:
                if agent_kind(agent) == "sarsa" and not done:
                    next_action, _nj = choose_action(
                        it, agent, next_obs, True)
                    exp2 = dict(exp)
                    exp2["NextAction"] = CellArray([[next_action]])
                    learn_one(it, agent, struct(exp2))
                    action = next_action
                elif agent_kind(agent) == "dqn":
                    buf = d.get("ExperienceBuffer")
                    if is_buffer(buf):
                        append_buffer(it, buf, struct(exp))
                    learn_dqn_batch(it, agent, exp)
                    decay_epsilon(d)
                    if not done:
                        action, _j = choose_action(
                            it, agent, next_obs, True)
                else:
                    learn_one(it, agent, struct(exp))
                    if not done:
                        action, _j = choose_action(
                            it, agent, next_obs, True)
            else:
                if not done:
                    action, _j = choose_action(
                        it, agent, next_obs, explore)
            obs = next_obs
            if done:
                break
        return rows, total_reward

    def learn_dqn_batch(it, agent, latest):
        d = agent.data[0][0]
        buf = d.get("ExperienceBuffer")
        rows = buffer_experiences(buf) if is_buffer(buf) else []
        warm = int(opt_scalar("train", d, "AgentOptions",
                              "NumWarmStartSteps", default=1))
        if len(rows) < max(1, warm):
            # still learn from the latest experience so a short
            # tabular run is not a no-op before warm start
            learn_one(it, agent, struct(latest), decay=False)
            return
        batch = int(opt_scalar("train", d, "AgentOptions",
                               "MiniBatchSize", default=1))
        batch = min(batch, len(rows))
        idx = np.random.randint(len(rows), size=batch)
        for k in idx:
            learn_one(it, agent, struct(rows[k]), decay=False)

    def split_env_agent(name, a):
        if len(a) >= 2 and is_env(a[0]) and is_agent(a[1]):
            return a[0], a[1], list(a[2:])
        if len(a) >= 2 and is_agent(a[0]) and is_env(a[1]):
            return a[1], a[0], list(a[2:])
        err(name, f"{name}(env,agent) یا {name}(agent,env) با "
                  "محیط rlFunctionEnv و عامل جدولی")

    def b_sim(it, a):
        env, agent, rest = split_env_agent("sim", a)
        opts = simulation_options(it, []) if not rest else rest[0]
        if len(rest) > 1 or not is_struct(opts):
            err("sim", "sim(env,agent,simOpts)")
        od = opts.data[0][0]
        max_steps = int(scalar("sim", od.get("MaxSteps",
                                             num(500)),
                               "MaxSteps"))
        n_sim = int(scalar("sim", od.get("NumSimulations",
                                         num(1)),
                           "NumSimulations"))
        if scalar("sim", od.get("UseParallel", num(0)),
                  "UseParallel"):
            err("sim", "UseParallel در این گام نیست")
        sims = []
        for _ in range(n_sim):
            rows, _r = run_episode(it, env, agent, max_steps,
                                   training=False, collect=True)
            sims.append(concatenated(rows) if rows else
                        struct({f: np.zeros((0, 0))
                                for f in EXP_FIELDS}))
        if n_sim == 1:
            return sims[0]
        fields = list(sims[0].data[0][0].keys())
        return StructArray(fields,
                           [[s.data[0][0]] for s in sims])

    def b_train(it, a):
        env, agent, rest = split_env_agent("train", a)
        opts = training_options(it, []) if not rest else rest[0]
        if len(rest) > 1 or not is_struct(opts):
            err("train", "train(agent,env,trainOpts)")
        od = opts.data[0][0]
        if text_of(od.get("UseParallel", "off")) not in \
                (None, "off"):
            err("train", "UseParallel در این گام نیست")
        save_crit = text_of(od.get("SaveAgentCriteria", "none"))
        if save_crit is not None and \
                save_crit.lower() != "none":
            err("train", "ذخیرهٔ عامل روی دیسک در این گام نیست")
        max_ep = int(scalar("train", od.get("MaxEpisodes",
                                            num(500)),
                            "MaxEpisodes"))
        max_steps = int(scalar(
            "train", od.get("MaxStepsPerEpisode", num(500)),
            "MaxStepsPerEpisode"))
        window = int(scalar(
            "train", od.get("ScoreAveragingWindowLength",
                            num(5)), "ScoreAveragingWindowLength"))
        crit = text_of(od.get("StopTrainingCriteria",
                              "AverageSteps")) or "AverageSteps"
        stop_value = od.get("StopTrainingValue", num(500))
        rewards, steps_list, q0_list = [], [], []
        total_steps = 0
        for ep in range(1, max_ep + 1):
            critic = agent_critic("train", agent)
            q = q_table_of("train", critic)
            q0_list.append(float(np.max(q)) if q.size else 0.0)
            rows, total = run_episode(it, env, agent, max_steps,
                                      training=True,
                                      collect=True)
            rewards.append(total)
            steps_list.append(len(rows))
            total_steps += len(rows)
            avg_r = float(np.mean(rewards[-window:]))
            avg_s = float(np.mean(steps_list[-window:]))
            stop = False
            if crit == "None":
                stop = False
            elif crit == "AverageSteps":
                stop = avg_s >= scalar("train", stop_value,
                                       "StopTrainingValue")
            elif crit == "AverageReward":
                stop = avg_r >= scalar("train", stop_value,
                                       "StopTrainingValue")
            elif crit == "EpisodeReward":
                stop = total >= scalar("train", stop_value,
                                       "StopTrainingValue")
            elif crit == "GlobalStepCount":
                stop = total_steps >= scalar(
                    "train", stop_value, "StopTrainingValue")
            elif crit == "EpisodeCount":
                stop = ep >= scalar("train", stop_value,
                                    "StopTrainingValue")
            elif crit == "Custom":
                stats = struct({
                    "EpisodeIndex": num(ep),
                    "EpisodeReward": np.array([rewards]),
                    "EpisodeSteps": np.array(
                        [steps_list], dtype=float),
                    "AverageReward": num(avg_r),
                    "TotalAgentSteps": num(total_steps),
                    "EpisodeQ0": np.array([q0_list]),
                    "SimulationInfo": struct({}),
                    "EvaluationStatistics": np.zeros((0, 0)),
                    "TrainingOptions": opts})
                flag = call_user(it, "train", stop_value,
                                 [stats], 1)[0]
                stop = bool(scalar("train", flag, "flag"))
            elif crit == "EvaluationStatistic":
                err("train", "ارزیاب در این گام نیست")
            else:
                err("train", "StopTrainingCriteria معتبر نیست")
            if stop:
                break
        return struct({
            "EpisodeIndex": np.arange(
                1, len(rewards) + 1, dtype=float).reshape(1, -1),
            "EpisodeReward": np.array([rewards], dtype=float),
            "EpisodeSteps": np.array([steps_list], dtype=float),
            "AverageReward": np.array(
                [[float(np.mean(rewards[max(0, k + 1 - window):
                                         k + 1]))
                  for k in range(len(rewards))]], dtype=float),
            "TotalAgentSteps": num(total_steps),
            "EpisodeQ0": np.array([q0_list], dtype=float),
            "SimulationInfo": struct({}),
            "EvaluationStatistics": np.zeros((0, 0)),
            "TrainingOptions": opts,
            "RLClass": "rlTrainingResult"})

    # ---------- class / isa (D2) ----------
    def b_class(it, a):
        if len(a) == 1:
            cls = rl_class(a[0])
            if cls is not None:
                return cls
        return ORIG["class"](it, a)

    def b_isa(it, a):
        if len(a) == 2 and text_of(a[1]) is not None:
            cls = rl_class(a[0])
            if cls is not None:
                return np.array([[text_of(a[1]).strip() == cls]])
        return ORIG["isa"](it, a)

    S = {}

    def add(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    add("append", b_append,
        "append(buffer,experience)\nتجربه را به بافر rlReplayMemory "
        "می‌افزاید و درجا به‌روز می‌کند؛ صورت سامانه‌ای "
        "append(sys1,sys2) نیز می‌ماند.\n"
        "مثال: b=rlReplayMemory(rlFiniteSetSpec(1:5),"
        "rlFiniteSetSpec([-1 1])); e=struct('Observation',{{3}},"
        "'Action',{{1}},'Reward',1,'NextObservation',{{4}},"
        "'IsDone',0); append(b,e); n=b.Length", (-1, 1))
    add("class", b_class, ORIG_HELP.get("class", ""), (1, 1))
    add("isa", b_isa, ORIG_HELP.get("isa", ""), (2, 1))
    add("rlQAgent", make_agent_ctor("rlQAgent", "q"),
        ORIG_HELP.get("rlQAgent", ""), (-1, 1))
    add("rlSARSAAgent", make_agent_ctor("rlSARSAAgent", "sarsa"),
        ORIG_HELP.get("rlSARSAAgent", ""), (-1, 1))
    add("rlQValueFunction", make_critic_ctor("rlQValueFunction"),
        ORIG_HELP.get("rlQValueFunction", ""), (3, 1))
    add("rlVectorQValueFunction",
        make_critic_ctor("rlVectorQValueFunction"),
        ORIG_HELP.get("rlVectorQValueFunction", ""), (3, 1))
    add("rlValueFunction", make_critic_ctor("rlValueFunction"),
        ORIG_HELP.get("rlValueFunction", ""), (2, 1))
    add("rlQAgentOptions",
        make_agent_options("rlQAgentOptions", "rlQAgentOptions"),
        ORIG_HELP.get("rlQAgentOptions", ""), (-1, 1))
    add("rlSARSAAgentOptions",
        make_agent_options("rlSARSAAgentOptions",
                           "rlSARSAAgentOptions"),
        ORIG_HELP.get("rlSARSAAgentOptions", ""), (-1, 1))
    add("rlOptimizerOptions", b_optimizer_options,
        ORIG_HELP.get("rlOptimizerOptions", ""), (-1, 1))
    add("rlTrainingOptions", training_options,
        "opt = rlTrainingOptions('MaxEpisodes',1000)\nگزینه‌های "
        "آموزش با همهٔ ویژگی‌های مستند؛ پیش‌فرض MaxEpisodes=500 و "
        "MaxStepsPerEpisode=500 و StopTrainingCriteria برابر "
        "AverageSteps و StopTrainingValue=500.\n"
        "مثال: opt = rlTrainingOptions()", (-1, 1))
    add("rlReplayMemory", replay_memory,
        "buffer = rlReplayMemory(obsInfo,actInfo,maxLength)\n"
        "بافر تجربهٔ چرخشی؛ MaxLength پیش‌فرض 10000 است و "
        "append و sample و allExperiences و resize دارد.\n"
        "مثال: b = rlReplayMemory(rlNumericSpec([3 1]),"
        "rlFiniteSetSpec([-1 1]))", (-1, 1))
    add("allExperiences", b_all_experiences,
        "exp = allExperiences(buffer)\nهمهٔ تجربه‌های بافر به "
        "صورت آرایهٔ ساختاری ستونی N×1؛ با ConcatenateMode "
        "برابر batch یک ساختار دسته‌ای است.\n"
        "مثال: b=rlReplayMemory(rlFiniteSetSpec(1:5),"
        "rlFiniteSetSpec([-1 1])); e=allExperiences(b)", (-1, 1))
    add("sample", b_sample,
        "exp = sample(buffer,batchSize)\nمینی‌بچ تصادفی تجربه‌ها "
        "از بافر؛ Reward سطری است.\n"
        "مثال: b=rlReplayMemory(rlFiniteSetSpec(1:5),"
        "rlFiniteSetSpec([-1 1])); e=struct('Observation',{{3}},"
        "'Action',{{1}},'Reward',1,'NextObservation',{{4}},"
        "'IsDone',0); append(b,e); m=sample(b,1)", (-1, 2))
    add("resize", b_resize,
        "resize(buffer,newMaxLength)\nاندازهٔ بافر تجربه را عوض "
        "می‌کند و کهنه‌ترین تجربه‌ها را می‌اندازد.\n"
        "مثال: b=rlReplayMemory(rlFiniteSetSpec(1:5),"
        "rlFiniteSetSpec([-1 1])); resize(b,100); m=b.MaxLength",
        (2, 1))
    add("getCritic", b_get_critic,
        ORIG_HELP.get("getCritic", ""), (1, 1))
    add("setCritic", b_set_critic,
        ORIG_HELP.get("setCritic", ""), (2, 1))
    add("getAction", b_get_action,
        ORIG_HELP.get("getAction", ""), (2, 1))
    add("getValue", b_get_value,
        ORIG_HELP.get("getValue", ""), (-1, 1))
    add("getMaxQValue", b_get_max_q,
        ORIG_HELP.get("getMaxQValue", ""), (2, 2))
    add("getModel", b_get_model,
        ORIG_HELP.get("getModel", ""), (1, 1))
    add("learn", b_learn,
        "learn(agent,experience)\nیک به‌روزرسانی Q یا SARSA یا "
        "DQN جدولی از تجربهٔ ساختاری، درجا و با برش گرادیان "
        "GradientThreshold و زوال epsilon مستند؛ experience "
        "فیلدهای Observation و Action و Reward و "
        "NextObservation و IsDone دارد (رابط learn مستند نیست).\n"
        "مثال: a=rlQAgent(rlFiniteSetSpec(1:5),"
        "rlFiniteSetSpec([-1 1])); e=struct('Observation',{{3}},"
        "'Action',{{1}},'Reward',1,'NextObservation',{{4}},"
        "'IsDone',0); learn(a,e)", (2, 1))
    add("rlDQNAgentOptions", dqn_options,
        "opt = rlDQNAgentOptions('MiniBatchSize',48)\nگزینه‌های "
        "عامل DQN؛ پیش‌فرض ExperienceBufferLength=10000 و "
        "UseDoubleDQN=1 و TargetSmoothFactor=1e-3 و "
        "NumWarmStartSteps برابر MiniBatchSize است.\n"
        "مثال: opt = rlDQNAgentOptions('MiniBatchSize',48)",
        (-1, 1))
    add("rlDQNAgent", dqn_agent,
        "agent = rlDQNAgent(obsInfo,actInfo) یا "
        "rlDQNAgent(critic,agentOptions)\nعامل DQN جدولی با بافر "
        "تجربه و منتقد هدف؛ منتقد شبکه‌ای در این گام نیست.\n"
        "مثال: agent = rlDQNAgent(rlFiniteSetSpec(1:5),"
        "rlFiniteSetSpec([-1 1]))", (-1, 1))
    add("rlFunctionEnv", function_env,
        "env = rlFunctionEnv(obsInfo,actInfo,stepFcn,resetFcn)\n"
        "محیط سفارشی با تابع‌های گام و بازنشانی؛ ساخت آن یک "
        "بازنشانی و گام اعتبارسنجی اجرا می‌کند.\n"
        "مثال: env = rlFunctionEnv(rlFiniteSetSpec(1:5),"
        "rlFiniteSetSpec([-1 1]),@(a,d) deal(min(5,a+3),1,0,d),"
        "@() deal(1,[]))", (4, 1))
    add("rlSimulationOptions", simulation_options,
        "opt = rlSimulationOptions('MaxSteps',100)\nگزینه‌های "
        "شبیه‌سازی؛ پیش‌فرض MaxSteps=500 و NumSimulations=1.\n"
        "مثال: opt = rlSimulationOptions('MaxSteps',100)",
        (-1, 1))
    add("sim", b_sim,
        "experience = sim(env,agent,simOpts)\nعامل جدولی را در "
        "محیط rlFunctionEnv شبیه‌سازی می‌کند؛ تجربه ساختاری با "
        "Reward سطری است.\n"
        "مثال: env=rlFunctionEnv(rlFiniteSetSpec(1:5),"
        "rlFiniteSetSpec([-1 1]),@(a,d) deal(5,1,1,d),"
        "@() deal(1,[])); agent=rlQAgent(rlFiniteSetSpec(1:5),"
        "rlFiniteSetSpec([-1 1])); x=sim(env,agent)", (-1, 1))
    add("train", b_train,
        "stats = train(agent,env,trainOpts)\nعامل جدولی Q یا "
        "SARSA یا DQN را در محیط rlFunctionEnv آموزش می‌دهد و "
        "آمار اپیزودها را برمی‌گرداند؛ عامل درجا به‌روز می‌شود.\n"
        "مثال: env=rlFunctionEnv(rlFiniteSetSpec(1:5),"
        "rlFiniteSetSpec([-1 1]),@(a,d) deal(5,1,1,d),"
        "@() deal(1,[])); agent=rlQAgent(rlFiniteSetSpec(1:5),"
        "rlFiniteSetSpec([-1 1])); s=train(agent,env,"
        "rlTrainingOptions('MaxEpisodes',2))", (-1, 1))
    return S
