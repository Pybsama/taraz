"""گام ۶۵۸ — ماندهٔ هستهٔ Reinforcement Learning Toolbox (لاین ۲).

نامزد نخست فهرست لاین همین جعبه بود و مانده‌اش دست‌کم ۲۰ نام
مستند غایب داشت: هستهٔ جدولی Q/SARSA/DQN و مشخصه‌ها و بافر و
rlFunctionEnv و train/sim در گام‌های ۴۹۰ و ۴۹۳ ساخته شده بود،
اما عامل‌های PG/AC/PPO/TRPO/DDPG/TD3/SAC و گزینه‌هایشان و
بازیگرهای تقریب‌گر و محیط‌های MDP و پیش‌تعریف‌شده نبود. هر ۲۵
نام زیر پیش از ساخت با مفسر غایب راستی‌آزمایی شد (builtin در
آغاز لاین ۵۱۷۹؛ لاین‌های موازی شمار کل را جابه‌جا می‌کنند و
افزودهٔ این فایل دقیقاً ۲۵ است):
createMDP و createGridWorld و rlMDPEnv و rlPredefinedEnv و
rlDiscreteCategoricalActor و rlContinuousGaussianActor و
rlContinuousDeterministicActor و rlPGAgent و rlACAgent و
rlPPOAgent و rlTRPOAgent و rlDDPGAgent و rlTD3Agent و
rlSACAgent و هفت گزینهٔ هم‌نامشان و
rlAgentInitializationOptions و getActor و setActor و evaluate.
قراردادها از فهرست Agents و Environments و صفحه‌های رسمی هر
نام در MathWorks خوانده شد؛ پیش‌فرض‌های گزینه‌ها از نمایش
مثال رسمی هر صفحه است (PPO: افق ۵۱۲ و مینی‌بچ ۱۲۸ و ClipFactor
برابر 0.2 و EntropyLossWeight برابر 0.01 و GAEFactor برابر
0.95؛ AC: NumStepsToLookAhead برابر 32؛ DDPG: نویز OU با
StandardDeviation برابر 0.3 و MeanAttractionConstant برابر
0.15 و TargetSmoothFactor برابر 1e-3؛ TD3: PolicyUpdateFrequency
برابر 2 و TargetSmoothFactor برابر 0.005 و نویز گاوسی کاوش
sqrt(0.1) و هموارسازی هدف sqrt(0.2) با کران ±0.5؛ SAC:
مینی‌بچ ۶۴ و TargetSmoothFactor برابر 1e-3؛ TRPO:
KLDivergenceLimit برابر 0.01 و ConjugateGradientDamping برابر
0.1؛ مقداردهی: NumHiddenUnit برابر 256 و UseRNN برابر false؛
CartPole: Gravity برابر 9.8 و MassCart برابر 1 و MassPole
برابر 0.1 و Length برابر 0.5 و MaxForce برابر 10 و Ts برابر
0.02 و ThetaThresholdRadians برابر 0.2094 و XThreshold برابر
2.4 و پاداش ۱ و جریمهٔ ‎-5 گسسته و ‎-50 پیوسته).
بازیگر پایه‌ای طبق سند: گسسته p=softmax(W'*B) و قطعی a=W'*B.
انحراف‌ها D1 تا D8 در fuzz658-fa.md. ثبت با glob خودکار
ext_*.py؛ mr.py دست نخورد و هیچ نام موجودی override نمی‌شود.
"""

import copy
import math


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    CellArray = H["CellArray"]
    StructArray = H["StructArray"]
    StringArray = H["StringArray"]
    cat = "یادگیری تقویتی"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def one(x):
        return np.array([[float(x)]])

    def struct(d):
        return StructArray(list(d.keys()), [[dict(d)]])

    def struct_row(dicts):
        fields = list(dicts[0].keys())
        return StructArray(fields, [[dict(d) for d in dicts]])

    def text_arg(name, v, what):
        t = text_of(v)
        if t is None:
            err(name, f"{what} رشته است")
        return t.strip()

    def num_mat(name, v, what="ورودی"):
        if isinstance(v, (CellArray, StructArray,
                          StringArray)) or text_of(v) is not None:
            err(name, f"{what} ماتریس عددی است")
        a = np.asarray(as_array(v), dtype=float)
        if a.ndim == 0:
            a = a.reshape(1, 1)
        return a

    def scalar(name, v, what="ورودی"):
        a = num_mat(name, v, what).ravel()
        if a.size != 1:
            err(name, f"{what} اسکالر است")
        return float(a[0])

    def nv_pairs(name, args):
        if len(args) % 2:
            err(name, "جفت نام-مقدار ناقص است")
        out = {}
        for i in range(0, len(args), 2):
            out[text_arg(name, args[i],
                         "نام گزینه").lower()] = args[i + 1]
        return out

    def is_struct(v):
        return isinstance(v, StructArray) and v.shape == (1, 1)

    def sdict(v):
        return v.data[0][0] if is_struct(v) else {}

    def rl_class(v):
        c = sdict(v).get("RLClass")
        return c if isinstance(c, str) else None

    # ---------- specs ----------
    def spec_kind(v):
        if not is_struct(v):
            return None
        d = sdict(v)
        if "Elements" in d and "Dimension" in d:
            return "finite"
        if "LowerLimit" in d and "Dimension" in d:
            return "numeric"
        return None

    def spec_dim(name, v, what):
        d = sdict(v)
        dim = np.asarray(as_array(d["Dimension"]),
                         dtype=float).ravel()
        return int(np.prod(dim)) if dim.size else 1

    def finite_elements(v):
        el = sdict(v)["Elements"]
        if isinstance(el, CellArray):
            return [c for row in el.data for c in row]
        return [float(x) for x in
                np.asarray(as_array(el), dtype=float).ravel()]

    def make_finite(it, elements):
        return _mr.BUILTINS["rlFiniteSetSpec"](
            it, [np.array([elements], dtype=float)])

    def make_numeric(it, dim, lo=None, hi=None):
        args = [np.array([[float(dim), 1.0]])]
        if lo is not None:
            args += ["LowerLimit",
                     np.asarray(lo, dtype=float).reshape(-1, 1),
                     "UpperLimit",
                     np.asarray(hi, dtype=float).reshape(-1, 1)]
        return _mr.BUILTINS["rlNumericSpec"](it, args)

    def optimizer(it):
        return _mr.BUILTINS["rlOptimizerOptions"](it, [])

    # ---------- options ----------
    def noise_ou():
        return struct({
            "InitialAction": one(0), "Mean": one(0),
            "MeanAttractionConstant": one(0.15),
            "StandardDeviationDecayRate": one(0),
            "StandardDeviation": one(0.3),
            "StandardDeviationMin": one(0),
            "RLClass": "rl.option.OrnsteinUhlenbeckActionNoise"})

    def noise_gauss(target):
        return struct({
            "Mean": one(0),
            "StandardDeviationDecayRate": one(0),
            "StandardDeviation": one(
                math.sqrt(0.2 if target else 0.1)),
            "StandardDeviationMin": one(0.1),
            "LowerLimit": one(-0.5 if target else -np.inf),
            "UpperLimit": one(0.5 if target else np.inf),
            "RLClass": "rl.option.GaussianActionNoise"})

    def entropy_weight():
        # D6: EntropyWeight/LearnRate defaults are not shown
        # in the official example display; 1 and 3e-4 are the
        # values used in the documented EntropyWeightOptions
        # construction example.
        return struct({
            "EntropyWeight": one(1), "LearnRate": one(3e-4),
            "TargetEntropy": np.zeros((0, 0)),
            "Algorithm": "adam",
            "GradientThreshold": one(np.inf),
            "RLClass": "rl.option.EntropyWeightOptions"})

    def info_to_save(fields):
        return struct({f: one(1) for f in fields})

    INFO_FULL = ["Optimizer", "PolicyState", "Target",
                 "ExperienceBuffer"]

    # kind tags: sample/discount/entropy01/posint/int01/
    # learnfreq/pos/pos01/clip/bool/text:allowed/optimizer/
    # optimizer2/noiseOU/noiseGaussE/noiseGaussT/entropyW/
    # empty/info:FIELD+FIELD
    OPTIONS = {
        "rlPGAgentOptions": [
            ("SampleTime", "sample", 1),
            ("DiscountFactor", "discount", 0.99),
            ("EntropyLossWeight", "entropy01", 0),
            ("UseBaseline", "bool", 1),
            ("ActorOptimizerOptions", "optimizer", None),
            ("CriticOptimizerOptions", "optimizer", None),
            ("InfoToSave", "info:Optimizer", None)],
        "rlACAgentOptions": [
            ("SampleTime", "sample", 1),
            ("DiscountFactor", "discount", 0.99),
            ("EntropyLossWeight", "entropy01", 0),
            ("ActorOptimizerOptions", "optimizer", None),
            ("CriticOptimizerOptions", "optimizer", None),
            ("NumStepsToLookAhead", "posint", 32),
            ("InfoToSave", "info:Optimizer", None)],
        "rlPPOAgentOptions": [
            ("SampleTime", "sample", 1),
            ("DiscountFactor", "discount", 0.99),
            ("EntropyLossWeight", "entropy01", 0.01),
            ("ExperienceHorizon", "posint", 512),
            ("MiniBatchSize", "posint", 128),
            ("NumEpoch", "posint", 3),
            ("MaxMiniBatchPerEpoch", "posint", 100),
            ("LearningFrequency", "learnfreq", -1),
            ("ActorOptimizerOptions", "optimizer", None),
            ("CriticOptimizerOptions", "optimizer", None),
            ("ClipFactor", "clip", 0.2),
            ("AdvantageEstimateMethod",
             "text:gae,finite-horizon", "gae"),
            ("GAEFactor", "entropy01", 0.95),
            ("NormalizedAdvantageMethod",
             "text:none,current,moving", "none"),
            ("AdvantageNormalizingWindow", "posint", 1000000),
            ("InfoToSave", "info:Optimizer+PolicyState", None)],
        "rlTRPOAgentOptions": [
            ("SampleTime", "sample", 1),
            ("DiscountFactor", "discount", 0.99),
            ("EntropyLossWeight", "entropy01", 0.01),
            ("ExperienceHorizon", "posint", 512),
            ("MiniBatchSize", "posint", 128),
            ("NumEpoch", "posint", 1),
            ("MaxMiniBatchPerEpoch", "posint", 100),
            ("LearningFrequency", "learnfreq", -1),
            ("CriticOptimizerOptions", "optimizer", None),
            ("ConjugateGradientDamping", "nonneg", 0.1),
            ("KLDivergenceLimit", "pos", 0.01),
            ("NumIterationsConjugateGradient", "posint", 10),
            ("NumIterationsLineSearch", "posint", 10),
            ("ConjugateGradientResidualTolerance", "pos", 1e-8),
            ("AdvantageEstimateMethod",
             "text:gae,finite-horizon", "gae"),
            ("GAEFactor", "entropy01", 0.95),
            ("NormalizedAdvantageMethod",
             "text:none,current,moving", "none"),
            ("AdvantageNormalizingWindow", "posint", 1000000),
            ("InfoToSave", "info:Optimizer+PolicyState", None)],
        "rlDDPGAgentOptions": [
            ("SampleTime", "sample", 1),
            ("DiscountFactor", "discount", 0.99),
            ("NoiseOptions", "noiseOU", None),
            ("ExperienceBufferLength", "posint", 10000),
            ("MiniBatchSize", "posint", 64),
            ("SequenceLength", "posint", 1),
            ("ActorOptimizerOptions", "optimizer", None),
            ("CriticOptimizerOptions", "optimizer", None),
            ("NumStepsToLookAhead", "posint", 1),
            ("NumWarmStartSteps", "posint", 64),
            ("NumEpoch", "posint", 1),
            ("MaxMiniBatchPerEpoch", "posint", 100),
            ("LearningFrequency", "learnfreq", -1),
            ("PolicyUpdateFrequency", "posint", 1),
            ("TargetSmoothFactor", "pos01", 1e-3),
            ("TargetUpdateFrequency", "posint", 1),
            ("BatchDataRegularizerOptions", "empty", None),
            ("ResetExperienceBufferBeforeTraining", "bool", 0),
            ("InfoToSave",
             "info:" + "+".join(INFO_FULL), None)],
        "rlTD3AgentOptions": [
            ("SampleTime", "sample", 1),
            ("DiscountFactor", "discount", 0.99),
            ("ExplorationModel", "noiseGaussE", None),
            ("ExperienceBufferLength", "posint", 10000),
            ("MiniBatchSize", "posint", 64),
            ("SequenceLength", "posint", 1),
            ("ActorOptimizerOptions", "optimizer", None),
            ("CriticOptimizerOptions", "optimizer2", None),
            ("NumStepsToLookAhead", "posint", 1),
            ("NumWarmStartSteps", "posint", 64),
            ("NumEpoch", "posint", 1),
            ("MaxMiniBatchPerEpoch", "posint", 100),
            ("LearningFrequency", "learnfreq", -1),
            ("PolicyUpdateFrequency", "posint", 2),
            ("TargetPolicySmoothModel", "noiseGaussT", None),
            ("TargetSmoothFactor", "pos01", 0.005),
            ("TargetUpdateFrequency", "posint", 2),
            ("BatchDataRegularizerOptions", "empty", None),
            ("ResetExperienceBufferBeforeTraining", "bool", 0),
            ("InfoToSave",
             "info:" + "+".join(INFO_FULL), None)],
        "rlSACAgentOptions": [
            ("SampleTime", "sample", 1),
            ("DiscountFactor", "discount", 0.99),
            ("EntropyWeightOptions", "entropyW", None),
            ("ExperienceBufferLength", "posint", 10000),
            ("MiniBatchSize", "posint", 64),
            ("SequenceLength", "posint", 1),
            ("ActorOptimizerOptions", "optimizer", None),
            ("CriticOptimizerOptions", "optimizer2", None),
            ("NumStepsToLookAhead", "posint", 1),
            ("NumWarmStartSteps", "posint", 64),
            ("NumEpoch", "posint", 1),
            ("MaxMiniBatchPerEpoch", "posint", 100),
            ("LearningFrequency", "learnfreq", -1),
            ("PolicyUpdateFrequency", "posint", 1),
            ("TargetUpdateFrequency", "posint", 1),
            ("TargetSmoothFactor", "pos01", 1e-3),
            ("UseCriticTargetEntropy", "bool", 1),
            ("BatchDataRegularizerOptions", "empty", None),
            ("ResetExperienceBufferBeforeTraining", "bool", 0),
            ("InfoToSave",
             "info:" + "+".join(INFO_FULL), None)],
    }

    def default_value(it, kind, default):
        if kind == "optimizer":
            return optimizer(it)
        if kind == "optimizer2":
            o = optimizer(it)
            d = dict(o.data[0][0])
            return StructArray(o.fields, [[d, dict(d)]])
        if kind == "noiseOU":
            return noise_ou()
        if kind == "noiseGaussE":
            return noise_gauss(False)
        if kind == "noiseGaussT":
            return noise_gauss(True)
        if kind == "entropyW":
            return entropy_weight()
        if kind == "empty":
            return np.zeros((0, 0))
        if kind.startswith("info:"):
            return info_to_save(kind[5:].split("+"))
        if isinstance(default, str):
            return default
        return one(default)

    def validate_option(name, field, kind, v):
        if kind in ("optimizer", "optimizer2", "noiseOU",
                    "noiseGaussE", "noiseGaussT", "entropyW",
                    "empty") or kind.startswith("info:"):
            if kind.startswith("optimizer") and not (
                    is_struct(v) and "LearnRate" in sdict(v)):
                err(name, f"{field} از rlOptimizerOptions است")
            return v
        if kind.startswith("text:"):
            t = text_arg(name, v, field).lower()
            if t not in kind[5:].split(","):
                err(name, f"{field} نامعتبر است: {t}")
            return t
        x = scalar(name, v, field)
        if kind == "sample" and x != -1 and x <= 0:
            err(name, "SampleTime مثبت یا ‎-1 است")
        elif kind == "discount" and not 0 <= x <= 1:
            err(name, "DiscountFactor میان ۰ و ۱ است")
        elif kind == "entropy01" and not 0 <= x <= 1:
            err(name, f"{field} میان ۰ و ۱ است")
        elif kind == "posint" and (x < 1 or x != round(x)):
            err(name, f"{field} صحیح مثبت است")
        elif kind == "learnfreq" and x != -1 and (
                x < 1 or x != round(x)):
            err(name, "LearningFrequency صحیح مثبت یا ‎-1 است")
        elif kind == "pos" and x <= 0:
            err(name, f"{field} مثبت است")
        elif kind == "nonneg" and x < 0:
            err(name, f"{field} نامنفی است")
        elif kind == "pos01" and not 0 < x <= 1:
            err(name, f"{field} در (0,1] است")
        elif kind == "clip" and not 0 < x < 1:
            err(name, "ClipFactor در (0,1) است")
        elif kind == "bool":
            return one(1 if x else 0)
        return one(x)

    def make_options(cls):
        def fn(it, a):
            name = cls
            pairs = nv_pairs(name, a)
            hybrid = False
            if "usehybridaction" in pairs:
                if cls not in ("rlPPOAgentOptions",
                               "rlSACAgentOptions"):
                    err(name, "UseHybridAction برای این گزینه‌ها "
                              "نیست")
                hybrid = bool(scalar(
                    name, pairs.pop("usehybridaction"),
                    "UseHybridAction"))
            d = {}
            kinds = {}
            for field, kind, default in OPTIONS[cls]:
                kinds[field.lower()] = (field, kind)
                d[field] = default_value(it, kind, default)
            if hybrid and cls == "rlPPOAgentOptions":
                d["EntropyLossWeight"] = np.array([[0.01, 0.01]])
            if hybrid and cls == "rlSACAgentOptions":
                ew = entropy_weight()
                d["EntropyWeightOptions"] = StructArray(
                    ew.fields,
                    [[dict(ew.data[0][0]),
                      dict(ew.data[0][0])]])
            for k, v in pairs.items():
                if k not in kinds:
                    err(name, f"گزینهٔ ناشناخته: {k}")
                field, kind = kinds[k]
                if field == "EntropyLossWeight" and hybrid:
                    vec = num_mat(name, v, field).ravel()
                    if vec.size != 2 or np.any(
                            (vec < 0) | (vec > 1)):
                        err(name, "EntropyLossWeight ترکیبی "
                                  "بردار دوتایی در [0,1] است")
                    d[field] = vec.reshape(1, -1)
                else:
                    d[field] = validate_option(
                        name, field, kind, v)
            # documented relation: default NumWarmStartSteps
            # equals MiniBatchSize
            if "NumWarmStartSteps" in d and \
                    "minibatchsize" in pairs and \
                    "numwarmstartsteps" not in pairs:
                d["NumWarmStartSteps"] = d["MiniBatchSize"]
            if "ExperienceHorizon" in d and \
                    scalar(name, d["MiniBatchSize"],
                           "MiniBatchSize") > scalar(
                        name, d["ExperienceHorizon"],
                        "ExperienceHorizon"):
                err(name, "MiniBatchSize از ExperienceHorizon "
                          "بزرگ‌تر نیست")
            d["RLClass"] = cls
            return struct(d)
        return fn

    def b_init_options(it, a):
        name = "rlAgentInitializationOptions"
        d = {"NumHiddenUnit": one(256), "UseRNN": one(0),
             "Normalization": "none",
             "RLClass": name}
        for k, v in nv_pairs(name, a).items():
            if k == "numhiddenunit":
                x = scalar(name, v, "NumHiddenUnit")
                if x < 1 or x != round(x):
                    err(name, "NumHiddenUnit صحیح مثبت است")
                d["NumHiddenUnit"] = one(x)
            elif k == "usernn":
                d["UseRNN"] = one(1 if scalar(
                    name, v, "UseRNN") else 0)
            elif k == "normalization":
                t = text_arg(name, v, "Normalization").lower()
                if t not in ("none", "rescale-zero-one",
                             "rescale-symmetric"):
                    err(name, "Normalization نامعتبر است")
                d["Normalization"] = t
            else:
                err(name, f"گزینهٔ ناشناخته: {k}")
        return struct(d)

    # ---------- MDP / grid world ----------
    def names_arg(name, v, what, prefix):
        if isinstance(v, StringArray):
            return [str(x) for row in v.data for x in row]
        if isinstance(v, CellArray):
            out = []
            for row in v.data:
                for c in row:
                    t = text_of(c)
                    if t is None:
                        err(name, f"{what} نام‌های رشته‌ای است")
                    out.append(t)
            return out
        t = text_of(v)
        if t is not None:
            return [t]
        x = scalar(name, v, what)
        if x < 1 or x != round(x):
            err(name, f"{what} صحیح مثبت یا نام‌هاست")
        return [f"{prefix}{i + 1}" for i in range(int(x))]

    def string_col(vals):
        return StringArray([[v] for v in vals])

    def b_create_mdp(it, a):
        name = "createMDP"
        if len(a) != 2:
            err(name, "createMDP(states,actions)")
        states = names_arg(name, a[0], "states", "s")
        actions = names_arg(name, a[1], "actions", "a")
        ns, na = len(states), len(actions)
        return struct({
            "CurrentState": states[0],
            "States": string_col(states),
            "Actions": string_col(actions),
            "T": np.zeros((ns, ns, na)),
            "R": np.zeros((ns, ns, na)),
            "TerminalStates": StringArray([]),
            "ProbabilityTolerance": one(8.8818e-16),
            "RLClass": "rl.env.GenericMDP"})

    MOVES = {
        "standard": [("N", -1, 0), ("S", 1, 0),
                     ("E", 0, 1), ("W", 0, -1)],
        "kings": [("N", -1, 0), ("S", 1, 0), ("E", 0, 1),
                  ("W", 0, -1), ("NE", -1, 1), ("NW", -1, -1),
                  ("SE", 1, 1), ("SW", 1, -1)],
    }

    def grid_model(m, n, moves="standard"):
        mv = MOVES[moves]
        # state numbering: down the first column, then the
        # next (documented for BasicGridWorld)
        states = [f"[{r + 1},{c + 1}]"
                  for c in range(n) for r in range(m)]
        ns, na = m * n, len(mv)
        T = np.zeros((ns, ns, na))
        for c in range(n):
            for r in range(m):
                s = c * m + r
                for k, (_nm, dr, dc) in enumerate(mv):
                    r2 = min(max(r + dr, 0), m - 1)
                    c2 = min(max(c + dc, 0), n - 1)
                    T[s, c2 * m + r2, k] = 1.0
        return {
            "GridSize": np.array([[float(m), float(n)]]),
            "CurrentState": "[1,1]",
            "States": string_col(states),
            "Actions": string_col([x[0] for x in mv]),
            "T": T, "R": np.zeros((ns, ns, na)),
            "ObstacleStates": StringArray([]),
            "TerminalStates": StringArray([]),
            "ProbabilityTolerance": one(8.8818e-16),
            "RLClass": "rl.env.GridWorld"}

    def b_create_grid_world(it, a):
        name = "createGridWorld"
        if not 2 <= len(a) <= 3:
            err(name, "createGridWorld(m,n,moves)")
        m = scalar(name, a[0], "m")
        n = scalar(name, a[1], "n")
        if m < 1 or n < 1 or m != round(m) or n != round(n):
            err(name, "m و n صحیح مثبت‌اند")
        moves = (text_arg(name, a[2], "moves").lower()
                 if len(a) > 2 else "standard")
        if moves not in MOVES:
            err(name, "moves یکی از Standard/Kings است")
        return struct(grid_model(int(m), int(n), moves))

    def model_dims(name, model):
        d = sdict(model)
        if rl_class(model) not in ("rl.env.GenericMDP",
                                   "rl.env.GridWorld"):
            err(name, "مدل از createMDP یا createGridWorld است")
        T = np.asarray(as_array(d["T"]), dtype=float)
        if T.ndim != 3 or T.shape[0] != T.shape[1]:
            err(name, "T آرایهٔ ns×ns×na است")
        return d, T

    def b_mdp_env(it, a):
        name = "rlMDPEnv"
        if len(a) != 1:
            err(name, "rlMDPEnv(MDP)")
        d, T = model_dims(name, a[0])
        tol = scalar(name, d.get("ProbabilityTolerance",
                                 one(8.8818e-16)),
                     "ProbabilityTolerance")
        rows = T.sum(axis=1)
        if np.any((np.abs(rows) > max(tol, 1e-12)) &
                  (np.abs(rows - 1) > max(tol, 1e-12))):
            err(name, "جمع هر سطر T صفر یا یک است")
        ns, na = T.shape[0], T.shape[2]
        return struct({
            "Model": a[0], "ResetFcn": np.zeros((0, 0)),
            "ObservationInfo": make_finite(
                it, list(range(1, ns + 1))),
            "ActionInfo": make_finite(
                it, list(range(1, na + 1))),
            "RLClass": "rlMDPEnv"})

    def basic_grid_world(it):
        d = grid_model(5, 5)
        T, R = d["T"], np.full_like(d["T"], -1.0)
        # jump [2,4] -> [4,4] with +5, terminal [5,5] +10;
        # state index (col-1)*5+row, 1-based
        def idx(r, c):
            return (c - 1) * 5 + (r - 1)
        for k in range(4):
            T[idx(2, 4), :, k] = 0.0
            T[idx(2, 4), idx(4, 4), k] = 1.0
            R[idx(2, 4), idx(4, 4), k] = 5.0
            R[:, idx(5, 5), k] = 10.0
        d["T"], d["R"] = T, R
        d["CurrentState"] = "[2,1]"
        d["TerminalStates"] = string_col(["[5,5]"])
        return struct({
            "Model": struct(d), "ResetFcn": np.zeros((0, 0)),
            "ObservationInfo": make_finite(it, list(range(1, 26))),
            "ActionInfo": make_finite(it, [1, 2, 3, 4]),
            "RLClass": "rlMDPEnv"})

    def cart_pole(it, discrete):
        return struct({
            "Gravity": one(9.8), "MassCart": one(1),
            "MassPole": one(0.1), "Length": one(0.5),
            "MaxForce": one(10), "Ts": one(0.02),
            "ThetaThresholdRadians": one(0.2094),
            "XThreshold": one(2.4),
            "RewardForNotFalling": one(1),
            "PenaltyForFalling": one(-5 if discrete else -50),
            "State": np.zeros((4, 1)),
            "ObservationInfo": make_numeric(it, 4),
            "ActionInfo": (make_finite(it, [-10, 10])
                           if discrete else
                           make_numeric(it, 1, [-10], [10])),
            "RLClass": ("CartPoleDiscreteAction" if discrete
                        else "CartPoleContinuousAction")})

    def double_integrator(it):
        return struct({
            "Gain": one(1), "Ts": one(0.1),
            "MaxDistance": one(5), "GoalThreshold": one(0.01),
            "Q": np.eye(2), "R": one(0.01),
            "MaxForce": one(np.inf),
            "State": np.zeros((2, 1)),
            "ObservationInfo": make_numeric(it, 2),
            "ActionInfo": make_numeric(it, 1),
            "RLClass": "DoubleIntegratorContinuousAction"})

    def b_predefined_env(it, a):
        name = "rlPredefinedEnv"
        if len(a) != 1:
            err(name, "rlPredefinedEnv(name)")
        env_name = text_arg(name, a[0], "name")
        key = env_name.lower()
        if key == "basicgridworld":
            return basic_grid_world(it)
        if key == "cartpole-discrete":
            return cart_pole(it, True)
        if key == "cartpole-continuous":
            return cart_pole(it, False)
        if key == "doubleintegrator-continuous":
            return double_integrator(it)
        err(name, "محیط پیش‌تعریف‌شدهٔ پشتیبانی‌شده: "
                  "BasicGridWorld و CartPole-Discrete و "
                  "CartPole-Continuous و "
                  "DoubleIntegrator-Continuous (D5)")

    # ---------- actors ----------
    ACTORS = {
        "rlDiscreteCategoricalActor": "discrete",
        "rlContinuousGaussianActor": "gaussian",
        "rlContinuousDeterministicActor": "deterministic",
    }

    def make_actor(cls, basis, weights, obs_info, act_info,
                   use_device="cpu"):
        return struct({
            "ObservationInfo": obs_info,
            "ActionInfo": act_info,
            "Normalization": "none",
            "UseDevice": use_device,
            "Learnables": CellArray([[weights]]),
            "State": CellArray([[]]),
            "RLWeights": weights,
            "RLBasisFcn": (basis if basis is not None
                           else np.zeros((0, 0))),
            "RLClass": cls})

    def actor_ctor(cls):
        kind = ACTORS[cls]

        def fn(it, a):
            name = cls
            if len(a) < 3:
                err(name, f"{cls}(model,observationInfo,"
                          "actionInfo)")
            model, obs_info, act_info = a[0], a[1], a[2]
            if spec_kind(obs_info) is None:
                err(name, "observationInfo مشخصهٔ RL است")
            akind = spec_kind(act_info)
            if kind == "discrete" and akind != "finite":
                err(name, "actionInfo برای بازیگر گسسته "
                          "rlFiniteSetSpec است")
            if kind != "discrete" and akind != "numeric":
                err(name, "actionInfo برای بازیگر پیوسته "
                          "rlNumericSpec است")
            use_device = "cpu"
            for k, v in nv_pairs(name, a[3:]).items():
                if k == "usedevice":
                    use_device = text_arg(
                        name, v, "UseDevice").lower()
                    if use_device not in ("cpu", "gpu"):
                        err(name, "UseDevice یکی از cpu/gpu است")
                elif k in ("observationinputnames",
                           "actionmeanoutputnames",
                           "actionstandarddeviationoutputnames"):
                    pass  # network layer names; no DNN here (D3)
                else:
                    err(name, f"گزینهٔ ناشناخته: {k}")
            basis = None
            if isinstance(model, CellArray):
                cells = [c for row in model.data for c in row]
                if len(cells) != 2:
                    err(name, "مدل پایه‌ای {basisFcn,W0} است")
                basis, weights = cells
                if text_of(basis) is None and \
                        type(basis).__name__ != "FunctionHandle":
                    err(name, "basisFcn دستگیرهٔ تابع است")
                weights = num_mat(name, weights, "W0")
            elif isinstance(model, StructArray):
                err(name, "مدل شبکهٔ عمیق در این گام نیست؛ "
                          "مدل پایه‌ای {basisFcn,W0} یا ماتریس "
                          "وزن خطی بده (D3)")
            else:
                weights = num_mat(name, model, "W")
            na = (len(finite_elements(act_info))
                  if kind == "discrete"
                  else spec_dim(name, act_info, "actionInfo"))
            want_cols = 2 * na if kind == "gaussian" else na
            if weights.ndim != 2 or \
                    weights.shape[1] != want_cols:
                err(name, f"W باید {want_cols} ستون داشته باشد")
            if not np.all(np.isfinite(weights)):
                err(name, "W متناهی است")
            return make_actor(cls, basis, weights, obs_info,
                              act_info, use_device)
        return fn

    def actor_output(it, name, actor, obs):
        """Documented basis formulas; Gaussian mean/std from
        the two halves of W (D3: documented model is a DNN)."""
        d = sdict(actor)
        cls = rl_class(actor)
        if cls not in ACTORS:
            err(name, "بازیگر RL لازم است")
        weights = np.asarray(as_array(d["RLWeights"]),
                             dtype=float)
        basis = d.get("RLBasisFcn")
        if basis is not None and not (
                isinstance(basis, np.ndarray)
                and basis.size == 0):
            if isinstance(basis, str):
                out = it.call_named(basis, [obs], 1)
            else:
                out = it.call_handle(basis, [obs], 1)
            bvec = np.asarray(as_array(out), dtype=float)
        else:
            bvec = np.asarray(obs, dtype=float)
        bvec = bvec.reshape(-1, 1)
        if bvec.shape[0] != weights.shape[0]:
            err(name, "بُعد پایه با سطرهای W نمی‌خواند")
        z = (weights.T @ bvec).ravel()
        kind = ACTORS[cls]
        if kind == "discrete":
            e = np.exp(z - np.max(z))
            return (e / e.sum()).reshape(-1, 1)
        if kind == "deterministic":
            return z.reshape(-1, 1)
        na = len(z) // 2
        mean = z[:na]
        std = np.log1p(np.exp(-np.abs(z[na:]))) + \
            np.maximum(z[na:], 0)  # softplus
        return mean.reshape(-1, 1), std.reshape(-1, 1)

    def b_evaluate(it, a):
        name = "evaluate"
        if len(a) != 2:
            err(name, "evaluate(fcnAppx,inData)")
        fcn, in_data = a
        if isinstance(in_data, CellArray):
            cells = [c for row in in_data.data for c in row]
            if not cells:
                err(name, "inData سلول مشاهده است")
            obs = num_mat(name, cells[0], "observation")
            rest = cells[1:]
        else:
            obs = num_mat(name, in_data, "observation")
            rest = []
        if rl_class(fcn) in ACTORS:
            out = actor_output(it, name, fcn, obs)
            if isinstance(out, tuple):
                return CellArray([[out[0], out[1]]])
            return CellArray([[out]])
        if rl_class(fcn) in ("rlValueFunction",
                             "rlQValueFunction",
                             "rlVectorQValueFunction"):
            args = [fcn, CellArray([[obs]])]
            if rest:
                args.append(CellArray([[rest[0]]]))
            return CellArray([[
                _mr.BUILTINS["getValue"](it, args)]])
        err(name, "evaluate بازیگر یا منتقد RL می‌خواهد")

    # ---------- agents ----------
    AGENTS = {
        "rlPGAgent": ("rlPGAgentOptions", "value",
                      ("discrete", "gaussian")),
        "rlACAgent": ("rlACAgentOptions", "value",
                      ("discrete", "gaussian")),
        "rlPPOAgent": ("rlPPOAgentOptions", "value",
                       ("discrete", "gaussian")),
        "rlTRPOAgent": ("rlTRPOAgentOptions", "value",
                        ("discrete", "gaussian")),
        "rlDDPGAgent": ("rlDDPGAgentOptions", "q",
                        ("deterministic",)),
        "rlTD3Agent": ("rlTD3AgentOptions", "q",
                       ("deterministic",)),
        "rlSACAgent": ("rlSACAgentOptions", "q",
                       ("discrete", "gaussian")),
    }
    TWIN_CRITIC = ("rlTD3Agent", "rlSACAgent")

    def default_actor(it, cls, obs_info, act_info):
        akind = spec_kind(act_info)
        if cls in ("rlDDPGAgent", "rlTD3Agent"):
            actor_cls = "rlContinuousDeterministicActor"
        elif akind == "finite":
            actor_cls = "rlDiscreteCategoricalActor"
        else:
            actor_cls = "rlContinuousGaussianActor"
        d_obs = (1 if spec_kind(obs_info) == "finite"
                 else spec_dim(cls, obs_info, "observationInfo"))
        na = (len(finite_elements(act_info))
              if akind == "finite"
              else spec_dim(cls, act_info, "actionInfo"))
        cols = 2 * na if actor_cls == \
            "rlContinuousGaussianActor" else na
        # D4: documented default actor is a deep network;
        # here a zero-weight linear actor (uniform/zero).
        return make_actor(actor_cls, None,
                          np.zeros((d_obs, cols)),
                          obs_info, act_info)

    def default_critic(it, cls, obs_info, act_info):
        _opt, ckind, _kinds = AGENTS[cls]
        if ckind == "value":
            ns = (len(finite_elements(obs_info))
                  if spec_kind(obs_info) == "finite"
                  else spec_dim(cls, obs_info,
                                "observationInfo"))
            return struct({
                "Model": struct({"Table": np.zeros((ns, 1))}),
                "ObservationInfo": obs_info,
                "RLClass": "rlValueFunction"})
        ns = (len(finite_elements(obs_info))
              if spec_kind(obs_info) == "finite"
              else spec_dim(cls, obs_info, "observationInfo"))
        na = (len(finite_elements(act_info))
              if spec_kind(act_info) == "finite"
              else spec_dim(cls, act_info, "actionInfo"))
        return struct({
            "Model": struct({"Table": np.zeros((ns, na))}),
            "ObservationInfo": obs_info,
            "ActionInfo": act_info,
            "RLClass": "rlQValueFunction"})

    def agent_struct(cls, actor, critic, options):
        ad = sdict(actor)
        sample = sdict(options).get("SampleTime", one(1))
        return struct({
            "AgentOptions": options,
            "UseExplorationPolicy": one(0),
            "SampleTime": sample,
            "ObservationInfo": ad["ObservationInfo"],
            "ActionInfo": ad["ActionInfo"],
            "RLActor": actor,
            "RLCritic": critic,
            "RLClass": cls})

    def agent_ctor(cls):
        opt_cls, ckind, actor_kinds = AGENTS[cls]

        def fn(it, a):
            name = cls
            if not 2 <= len(a) <= 4:
                err(name, f"{cls}(actor,critic,agentOptions) یا "
                          f"{cls}(observationInfo,actionInfo)")
            rest = list(a[2:])
            options = None
            if rest and rl_class(rest[-1]) == opt_cls:
                options = rest.pop()
            if options is None:
                options = make_options(opt_cls)(it, [])
            if spec_kind(a[0]) is not None and \
                    spec_kind(a[1]) is not None:
                # default agent from specifications
                if rest and rl_class(rest[0]) != \
                        "rlAgentInitializationOptions":
                    err(name, "initOpts از "
                              "rlAgentInitializationOptions است")
                actor = default_actor(it, cls, a[0], a[1])
                critic = default_critic(it, cls, a[0], a[1])
                if cls in TWIN_CRITIC:
                    critic = struct_row(
                        [dict(critic.data[0][0]),
                         dict(critic.data[0][0])])
                return agent_struct(cls, actor, critic, options)
            actor, critic = a[0], a[1]
            if rest:
                err(name, f"{cls}(actor,critic,agentOptions)")
            if rl_class(actor) not in ACTORS or \
                    ACTORS[rl_class(actor)] not in actor_kinds:
                err(name, f"بازیگر {cls} یکی از "
                          f"{actor_kinds} است")
            critics = ([struct(dict(critic.data[0][j]))
                        for j in range(critic.shape[1])]
                       if isinstance(critic, StructArray)
                       and critic.size > 1 else [critic])
            want = ("rlValueFunction",) if ckind == "value" \
                else ("rlQValueFunction",
                      "rlVectorQValueFunction")
            for c in critics:
                if rl_class(c) not in want:
                    err(name, f"منتقد {cls} از {want} است")
            return agent_struct(cls, actor, critic, options)
        return fn

    def is_new_agent(v):
        return rl_class(v) in AGENTS

    def b_get_actor(it, a):
        name = "getActor"
        if len(a) != 1 or not is_new_agent(a[0]):
            err(name, "getActor(agent) عامل RL می‌خواهد")
        return sdict(a[0])["RLActor"]

    def b_set_actor(it, a):
        name = "setActor"
        if len(a) != 2 or not is_new_agent(a[0]) or \
                rl_class(a[1]) not in ACTORS:
            err(name, "setActor(agent,actor)")
        cls = rl_class(a[0])
        if ACTORS[rl_class(a[1])] not in AGENTS[cls][2]:
            err(name, f"بازیگر {cls} سازگار نیست")
        d = a[0].data[0][0]
        d["RLActor"] = a[1]
        d["ObservationInfo"] = sdict(a[1])["ObservationInfo"]
        d["ActionInfo"] = sdict(a[1])["ActionInfo"]
        return a[0]

    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("createMDP", b_create_mdp,
        "MDP = createMDP(states,actions)\nمدل MDP با T و R "
        "صفر و ProbabilityTolerance برابر 8.8818e-16.\n"
        "مثال: mdp=createMDP(8,[\"up\";\"down\"]); "
        "s=size(mdp.T,1)", (2, 1))
    reg("createGridWorld", b_create_grid_world,
        "GW = createGridWorld(m,n,moves)\nجهان شبکه‌ای با "
        "عمل‌های N/S/E/W و گذار قطعی و دیوارِ ماندن.\n"
        "مثال: gw=createGridWorld(5,5); s=size(gw.T,1)", (3, 1))
    reg("rlMDPEnv", b_mdp_env,
        "env = rlMDPEnv(MDP)\nمحیط RL از مدل createMDP یا "
        "createGridWorld؛ جمع سطرهای T صفر یا یک.\n"
        "مثال: env=rlMDPEnv(createMDP(3,2)); "
        "s=numel(getActionInfo(env).Elements)", (1, 1))
    reg("rlPredefinedEnv", b_predefined_env,
        "env = rlPredefinedEnv(name)\nمحیط پیش‌تعریف‌شده: "
        "BasicGridWorld و CartPole-Discrete و "
        "CartPole-Continuous و DoubleIntegrator-Continuous.\n"
        "مثال: env=rlPredefinedEnv('CartPole-Discrete'); "
        "s=env.Gravity", (1, 1))
    for actor_cls, fa in (
            ("rlDiscreteCategoricalActor",
             "بازیگر تصادفی گسسته؛ p=softmax(W'*B)"),
            ("rlContinuousGaussianActor",
             "بازیگر گاوسی پیوسته؛ میانگین و انحراف از W"),
            ("rlContinuousDeterministicActor",
             "بازیگر قطعی پیوسته؛ a=W'*B")):
        if actor_cls == "rlDiscreteCategoricalActor":
            ex = ("a=rlFiniteSetSpec([-1 1]); actor=" + actor_cls
                  + "({@(x) [1;x(1)],zeros(2,2)},o,a); ")
        elif actor_cls == "rlContinuousGaussianActor":
            ex = ("a=rlNumericSpec([1 1]); actor=" + actor_cls
                  + "({@(x) [1;x(1)],zeros(2,2)},o,a); ")
        else:
            ex = ("a=rlNumericSpec([1 1]); actor=" + actor_cls
                  + "({@(x) [1;x(1)],zeros(2,1)},o,a); ")
        reg(actor_cls, actor_ctor(actor_cls),
            f"actor = {actor_cls}({{basisFcn,W0}},"
            "observationInfo,actionInfo)\n" + fa + ".\n"
            "مثال: o=rlNumericSpec([2 1]); " + ex
            + "s=actor.UseDevice", (-1, 1))
    for agent_cls in AGENTS:
        opt_cls = AGENTS[agent_cls][0]
        reg(agent_cls, agent_ctor(agent_cls),
            f"agent = {agent_cls}(observationInfo,actionInfo) "
            f"یا {agent_cls}(actor,critic,agentOptions)\n"
            f"عامل {agent_cls[2:-5]} با گزینهٔ {opt_cls}.\n"
            "مثال: agent="
            + (f"{agent_cls}(rlNumericSpec([2 1]),"
               "rlNumericSpec([1 1])); "
               if agent_cls in ("rlDDPGAgent", "rlTD3Agent",
                                "rlSACAgent")
               else f"{agent_cls}(rlNumericSpec([2 1]),"
               "rlFiniteSetSpec([-1 1])); ")
            + "s=agent.AgentOptions.DiscountFactor", (-1, 1))
        reg(opt_cls, make_options(opt_cls),
            f"opt = {opt_cls}(Name,Value)\nگزینه‌های "
            f"{agent_cls} با پیش‌فرض‌های مستند MathWorks.\n"
            f"مثال: opt={opt_cls}(); s=opt.DiscountFactor",
            (-1, 1))
    reg("rlAgentInitializationOptions", b_init_options,
        "initOpts = rlAgentInitializationOptions(Name,Value)\n"
        "پیش‌فرض NumHiddenUnit برابر 256 و UseRNN برابر false.\n"
        "مثال: o=rlAgentInitializationOptions(); "
        "s=o.NumHiddenUnit", (-1, 1))
    reg("getActor", b_get_actor,
        "actor = getActor(agent)\nبازیگر عامل را برمی‌گرداند.\n"
        "مثال: agent=rlPPOAgent(rlNumericSpec([2 1]),"
        "rlFiniteSetSpec([-1 1])); actor=getActor(agent); "
        "s=actor.UseDevice", (1, 1))
    reg("setActor", b_set_actor,
        "agent = setActor(agent,actor)\nبازیگر عامل را "
        "می‌نشاند و درجا به‌روز می‌کند.\n"
        "مثال: agent=rlPPOAgent(rlNumericSpec([2 1]),"
        "rlFiniteSetSpec([-1 1])); "
        "agent=setActor(agent,getActor(agent)); "
        "s=agent.UseExplorationPolicy", (2, 1))
    reg("evaluate", b_evaluate,
        "outData = evaluate(fcnAppx,inData)\nبازیگر گسسته "
        "احتمال عمل‌ها، قطعی خود عمل، گاوسی میانگین و "
        "انحراف معیار را در سلول می‌دهد.\n"
        "مثال: agent=rlPPOAgent(rlNumericSpec([2 1]),"
        "rlFiniteSetSpec([-1 1])); "
        "out=evaluate(getActor(agent),{[0;0]}); s=sum(out{1})",
        (2, 1))
    return S
