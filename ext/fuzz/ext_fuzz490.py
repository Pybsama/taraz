"""گام ۴۹۰ — هستهٔ Reinforcement Learning Toolbox (لاین ۲).

خانوادهٔ فازیِ پیشنهادی از پیش در گام ۴۱۰ ساخته شده بود؛ پس این
لاین هستهٔ RL را می‌سازد: مشخصه‌ها (rlNumericSpec و
rlFiniteSetSpec)، جدول و منتقدهای جدولی (rlTable و
rlQValueFunction و rlValueFunction و rlVectorQValueFunction)،
عامل‌های جدولی Q و SARSA با گزینه‌هایشان، rlOptimizerOptions و
rlTrainingOptions و rlReplayMemory، و توابع getObservationInfo و
getActionInfo و getAction و getValue و getMaxQValue و getCritic و
setCritic و getModel و learn و validateExperience و
allExperiences و sample. سند هر نام پیش از ساخت از صفحه‌های رسمی
MathWorks خوانده شد؛ پیش‌فرض‌ها و فرمول به‌روزرسانی Q/SARSA و
زوال epsilon در fuzz490-fa.md آمده است. نام ``append`` از پیش
مال Control Toolbox است و بازتعریف نمی‌شود (D1)؛ منتقد شبکه‌ای،
train و محیط‌ها ساخته نشده‌اند (D3 و D4). شاهد fuzz_490.py است.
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

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def struct(d):
        return StructArray(list(d.keys()), [[dict(d)]])

    def sdict(name, v, what):
        if not isinstance(v, StructArray) or v.shape != (1, 1):
            err(name, f"{what} ساختار اسکالر است")
        return v.data[0][0]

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

    def num(x):
        return np.array([[float(x)]])

    # ---------- specifications ----------
    def is_spec(v):
        return isinstance(v, StructArray) and v.shape == (1, 1) and \
            ("Elements" in v.data[0][0] or
             "LowerLimit" in v.data[0][0])

    def is_finite(v):
        return is_spec(v) and "Elements" in v.data[0][0]

    def elements_of(name, spec):
        """List of element arrays of a finite-set spec."""
        el = spec.data[0][0]["Elements"]
        if isinstance(el, CellArray):
            return [np.asarray(as_array(c), dtype=float)
                    for row in el.data for c in row]
        a = mat(name, el, "Elements")
        return [np.array([[x]]) for x in a.ravel()]

    def b_numeric_spec(it, a):
        name = "rlNumericSpec"
        if not a:
            err(name, "rlNumericSpec(dimension) بُعد می‌خواهد")
        dim = mat(name, a[0], "dimension").ravel()
        if dim.size == 0 or np.any(dim < 1) or \
                np.any(dim != np.round(dim)):
            err(name, "dimension بردار عدد صحیح مثبت است")
        dim = dim.astype(int)
        if dim.size == 1:
            dim = np.array([dim[0], 1])
        opts = name_value(name, a[1:], ["LowerLimit", "UpperLimit",
                                        "Name", "Description"])
        lo = opts.get("LowerLimit", -np.inf)
        hi = opts.get("UpperLimit", np.inf)
        lo = mat(name, lo, "LowerLimit") if not np.isscalar(lo) \
            else num(lo)
        hi = mat(name, hi, "UpperLimit") if not np.isscalar(hi) \
            else num(hi)
        for w, v in (("LowerLimit", lo), ("UpperLimit", hi)):
            if v.size != 1 and tuple(v.shape) != tuple(dim):
                err(name, f"{w} اسکالر یا هم‌اندازهٔ dimension است")
        if np.any(lo > hi):
            err(name, "LowerLimit از UpperLimit بزرگ‌تر نیست")
        return struct({
            "LowerLimit": lo, "UpperLimit": hi,
            "Name": text(name, opts["Name"], "Name")
            if "Name" in opts else "",
            "Description": text(name, opts["Description"],
                                "Description")
            if "Description" in opts else "",
            "Dimension": dim.reshape(1, -1).astype(float),
            "DataType": "double"})

    def b_finite_spec(it, a):
        name = "rlFiniteSetSpec"
        if not a:
            err(name, "rlFiniteSetSpec(elements) عناصر می‌خواهد")
        opts = name_value(name, a[1:], ["Name", "Description"])
        if isinstance(a[0], CellArray):
            cells = [c for row in a[0].data for c in row]
            if not cells:
                err(name, "elements ناتهی است")
            arrs = [mat(name, c, "elements") for c in cells]
            if any(x.shape != arrs[0].shape for x in arrs):
                err(name, "همهٔ عناصر سلولی هم‌اندازه‌اند")
            elements = CellArray([[x] for x in arrs])
            dimension = np.array([arrs[0].shape], dtype=float)
        else:
            v = mat(name, a[0], "elements")
            if v.size == 0 or min(v.shape) != 1:
                err(name, "elements بردار ناتهی یا آرایهٔ سلولی است")
            if not np.all(np.isfinite(v)):
                err(name, "elements متناهی است")
            elements = v.ravel().reshape(-1, 1).copy()
            dimension = np.array([[1.0, 1.0]])
        return struct({
            "Elements": elements,
            "Name": text(name, opts["Name"], "Name")
            if "Name" in opts else "",
            "Description": text(name, opts["Description"],
                                "Description")
            if "Description" in opts else "",
            "Dimension": dimension, "DataType": "double"})

    # ---------- table and critics ----------
    def b_table(it, a):
        name = "rlTable"
        if len(a) not in (1, 2) or not is_finite(a[0]):
            err(name, "rlTable(obsInfo[,actInfo]) مشخصهٔ متناهی "
                      "مشاهده می‌خواهد")
        no = len(elements_of(name, a[0]))
        if len(a) == 2:
            if not is_finite(a[1]):
                err(name, "actInfo مشخصهٔ متناهی است")
            na = len(elements_of(name, a[1]))
            return struct({"Table": np.zeros((no, na))})
        return struct({"Table": np.zeros((no, 1))})

    def table_of(name, v):
        d = sdict(name, v, "table")
        if "Table" not in d:
            err(name, "مدل جدولی rlTable لازم است؛ مدل شبکه‌ای "
                      "در این گام نیست")
        return mat(name, d["Table"], "Table")

    def make_critic(name, a, kind):
        if kind == "value":
            if len(a) != 2:
                err(name, f"{name}(table,observationInfo) دو "
                          "ورودی می‌خواهد")
            t = table_of(name, a[0])
            if not is_finite(a[1]):
                err(name, "مشاهدهٔ جدولی مشخصهٔ متناهی است")
            if t.shape != (len(elements_of(name, a[1])), 1):
                err(name, "جدول مقدار ستونی به شمار مشاهده‌هاست")
            return struct({"Model": a[0],
                           "ObservationInfo": a[1],
                           "RLKind": "value"})
        if len(a) != 3:
            err(name, f"{name}(table,observationInfo,actionInfo) "
                      "سه ورودی می‌خواهد")
        t = table_of(name, a[0])
        if not is_finite(a[1]) or not is_finite(a[2]):
            err(name, "منتقد جدولی مشخصه‌های متناهی می‌خواهد")
        want = (len(elements_of(name, a[1])),
                len(elements_of(name, a[2])))
        if t.shape != want:
            err(name, f"جدول Q اندازهٔ {want} می‌خواهد")
        return struct({"Model": a[0], "ObservationInfo": a[1],
                       "ActionInfo": a[2], "RLKind": kind})

    def critic_parts(name, v):
        d = sdict(name, v, "critic")
        if "Model" not in d or "ObservationInfo" not in d:
            err(name, "منتقد rlQValueFunction یا rlValueFunction "
                      "لازم است")
        return d

    # ---------- options ----------
    def optimizer_options(name, opts):
        d = {"LearnRate": num(0.01),
             "GradientThreshold": num(np.inf),
             "GradientThresholdMethod": "l2norm",
             "L2RegularizationFactor": num(1e-4),
             "Algorithm": "adam",
             "OptimizerParameters": struct({
                 "Momentum": num(0.9), "Epsilon": num(1e-8),
                 "GradientDecayFactor": num(0.9),
                 "SquaredGradientDecayFactor": num(0.999)})}
        for k, v in opts.items():
            if k in ("LearnRate", "GradientThreshold",
                     "L2RegularizationFactor"):
                x = scalar(name, v, k)
                if k == "LearnRate" and x <= 0:
                    err(name, "LearnRate مثبت است")
                if k == "GradientThreshold" and x <= 0:
                    err(name, "GradientThreshold مثبت یا Inf است")
                if k == "L2RegularizationFactor" and x < 0:
                    err(name, "L2RegularizationFactor نامنفی است")
                d[k] = num(x)
            elif k == "GradientThresholdMethod":
                t = text(name, v, k)
                if t not in ("l2norm", "global-l2norm",
                             "absolute-value"):
                    err(name, "GradientThresholdMethod یکی از "
                              "l2norm و global-l2norm و "
                              "absolute-value است")
                d[k] = t
            elif k == "Algorithm":
                t = text(name, v, k)
                if t not in ("adam", "sgdm", "rmsprop"):
                    err(name, "Algorithm یکی از adam و sgdm و "
                              "rmsprop است")
                d[k] = t
        return struct(d)

    def b_optimizer_options(it, a):
        name = "rlOptimizerOptions"
        opts = name_value(name, a, ["LearnRate",
                                    "GradientThreshold",
                                    "GradientThresholdMethod",
                                    "L2RegularizationFactor",
                                    "Algorithm"])
        return optimizer_options(name, opts)

    def agent_options(name, opts):
        d = {"SampleTime": num(1.0), "DiscountFactor": num(0.99),
             "EpsilonGreedyExploration": struct({
                 "Epsilon": num(1.0), "EpsilonMin": num(0.01),
                 "EpsilonDecay": num(0.005)}),
             "CriticOptimizerOptions":
                 optimizer_options(name, {})}
        for k, v in opts.items():
            if k == "SampleTime":
                x = scalar(name, v, k)
                if x != -1 and x <= 0:
                    err(name, "SampleTime مثبت یا ‎-1 است")
                d[k] = num(x)
            elif k == "DiscountFactor":
                x = scalar(name, v, k)
                if not 0 <= x <= 1:
                    err(name, "DiscountFactor میان ۰ و ۱ است")
                d[k] = num(x)
            elif k == "CriticOptimizerOptions":
                od = sdict(name, v, k)
                if "LearnRate" not in od:
                    err(name, "CriticOptimizerOptions از "
                              "rlOptimizerOptions است")
                d[k] = v
        return struct(d)

    def make_agent_options(name):
        def fn(it, a):
            opts = name_value(name, a, ["SampleTime",
                                        "DiscountFactor",
                                        "CriticOptimizerOptions"])
            return agent_options(name, opts)
        return fn

    def b_training_options(it, a):
        name = "rlTrainingOptions"
        opts = name_value(name, a, [
            "MaxEpisodes", "MaxStepsPerEpisode",
            "ScoreAveragingWindowLength", "StopTrainingCriteria",
            "StopTrainingValue", "SaveAgentCriteria",
            "SaveAgentValue", "Verbose", "Plots", "StopOnError"])
        d = {"MaxEpisodes": num(500),
             "MaxStepsPerEpisode": num(500),
             "ScoreAveragingWindowLength": num(5),
             "StopTrainingCriteria": "AverageSteps",
             "StopTrainingValue": num(500)}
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
                d[k] = num(scalar(name, v, k))
            elif k in ("StopTrainingCriteria",
                       "SaveAgentCriteria"):
                t = text(name, v, k)
                allowed = crit + (("EpisodeFrequency",)
                                  if k == "SaveAgentCriteria"
                                  else ())
                if t not in allowed:
                    err(name, f"{k} معتبر نیست")
                d[k] = t
            elif k == "Verbose":
                d[k] = num(scalar(name, v, k))
            else:
                d[k] = text(name, v, k)
        return struct(d)

    # ---------- agents ----------
    def make_agent(name, kind):
        def fn(it, a):
            if len(a) == 2 and is_spec(a[0]) and is_spec(a[1]) or \
                    len(a) == 3 and is_spec(a[0]):
                obs, act = a[0], a[1]
                if not is_finite(act):
                    err(name, "فضای عمل عامل Q/SARSA گسسته است")
                if not is_finite(obs):
                    err(name, "منتقد پیش‌فرض مشاهدهٔ پیوسته "
                              "شبکه‌ای است و در این گام نیست")
                table = struct({"Table": np.zeros(
                    (len(elements_of(name, obs)),
                     len(elements_of(name, act))))})
                critic = struct({"Model": table,
                                 "ObservationInfo": obs,
                                 "ActionInfo": act,
                                 "RLKind": "q"})
                options = agent_options(name, {})
            elif len(a) in (1, 2):
                critic = a[0]
                cd = critic_parts(name, critic)
                if "ActionInfo" not in cd:
                    err(name, "منتقد عامل Q/SARSA تابع Q است")
                obs, act = cd["ObservationInfo"], cd["ActionInfo"]
                options = a[1] if len(a) == 2 else \
                    agent_options(name, {})
                od = sdict(name, options, "agentOptions")
                if "DiscountFactor" not in od:
                    err(name, "agentOptions از rlQAgentOptions یا "
                              "rlSARSAAgentOptions است")
            else:
                err(name, f"{name}(observationInfo,actionInfo) یا "
                          f"{name}(critic,agentOptions)")
            od = options.data[0][0]
            return struct({
                "AgentOptions": options,
                "UseExplorationPolicy": num(0.0),
                "ObservationInfo": obs, "ActionInfo": act,
                "SampleTime": od.get("SampleTime", num(1.0)),
                "Critic": critic, "RLType": kind})
        return fn

    def agent_parts(name, v):
        d = sdict(name, v, "agent")
        if "Critic" not in d or "AgentOptions" not in d:
            err(name, "عامل rlQAgent یا rlSARSAAgent لازم است")
        return d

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

    # ---------- observation / action values ----------
    def unwrap(name, v, what):
        """Cell-wrapped channel value -> array (batch in columns
        for scalar channels, as documented)."""
        if isinstance(v, CellArray):
            cells = [c for row in v.data for c in row]
            if len(cells) != 1:
                err(name, f"{what} سلول یک‌کاناله است؛ چندکاناله "
                          "در این گام نیست")
            v = cells[0]
        return mat(name, v, what)

    def index_of(name, spec, values, what):
        """Indices of each column of values in the finite set."""
        els = elements_of(name, spec)
        if values.shape[0] != els[0].size and \
                not (els[0].size == 1 and values.shape[0] == 1):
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

    def q_table(name, critic_d):
        return table_of(name, critic_d["Model"])

    def b_get_action(it, a):
        name = "getAction"
        if len(a) != 2:
            err(name, "getAction(agent,observation) دو ورودی "
                      "می‌خواهد")
        d = agent_parts(name, a[0])
        cd = critic_parts(name, d["Critic"])
        obs = unwrap(name, a[1], "observation")
        oi = index_of(name, cd["ObservationInfo"], obs,
                      "observation")
        q = q_table(name, cd)
        acts = elements_of(name, cd["ActionInfo"])
        explore = scalar(name, d.get("UseExplorationPolicy",
                                     num(0)), "UseExplorationPolicy")
        eps = opt_scalar(name, d, "AgentOptions",
                         "EpsilonGreedyExploration", "Epsilon",
                         default=1.0)
        if not 0 <= eps <= 1:
            err(name, "Epsilon میان ۰ و ۱ است")
        chosen = []
        for i in oi:
            if explore and np.random.random() < eps:
                j = int(np.random.randint(len(acts)))
            else:
                j = int(np.argmax(q[i]))
            chosen.append(acts[j].ravel()[0])
        return CellArray([[np.array([chosen], dtype=float)]])

    def b_get_value(it, a):
        name = "getValue"
        if len(a) not in (2, 3):
            err(name, "getValue(critic,observation[,action])")
        cd = critic_parts(name, a[0])
        obs = unwrap(name, a[1], "observation")
        oi = index_of(name, cd["ObservationInfo"], obs,
                      "observation")
        q = q_table(name, cd)
        kind = cd.get("RLKind", "q")
        if kind == "value":
            if len(a) != 2:
                err(name, "getValue منتقد مقدار عمل نمی‌گیرد")
            return np.array([[q[i, 0] for i in oi]], dtype=float)
        if kind == "vector":
            if len(a) != 2:
                err(name, "getValue منتقد برداری عمل نمی‌گیرد")
            return q[oi].T.copy()
        if len(a) != 3:
            err(name, "getValue منتقد Q عمل می‌خواهد")
        act = unwrap(name, a[2], "action")
        ai = index_of(name, cd["ActionInfo"], act, "action")
        if len(ai) == 1 and len(oi) > 1:
            ai = ai * len(oi)
        if len(ai) != len(oi):
            err(name, "شمار مشاهده و عمل نمی‌خواند")
        return np.array([[q[i, j] for i, j in zip(oi, ai)]],
                        dtype=float)

    def b_get_max_q(it, a):
        name = "getMaxQValue"
        if len(a) != 2:
            err(name, "getMaxQValue(critic,observation) دو ورودی "
                      "می‌خواهد")
        cd = critic_parts(name, a[0])
        if "ActionInfo" not in cd:
            err(name, "getMaxQValue منتقد Q می‌خواهد")
        obs = unwrap(name, a[1], "observation")
        oi = index_of(name, cd["ObservationInfo"], obs,
                      "observation")
        q = q_table(name, cd)
        maxq = np.array([[np.max(q[i]) for i in oi]], dtype=float)
        idx = np.array([[np.argmax(q[i]) + 1 for i in oi]],
                       dtype=float)
        return multi_out(it, [maxq, idx])

    def b_learn(it, a):
        name = "learn"
        if len(a) != 2:
            err(name, "learn(agent,experience) دو ورودی می‌خواهد")
        agent = copy.deepcopy(a[0])
        d = agent_parts(name, agent)
        cd = critic_parts(name, d["Critic"])
        exp = sdict(name, a[1], "experience")
        for f in ("Observation", "Action", "Reward",
                  "NextObservation", "IsDone"):
            if f not in exp:
                err(name, f"تجربه فیلد {f} می‌خواهد")
        obs = unwrap(name, exp["Observation"], "Observation")
        act = unwrap(name, exp["Action"], "Action")
        nxt = unwrap(name, exp["NextObservation"],
                     "NextObservation")
        if obs.shape[1] != 1 or act.shape[1] != 1 or \
                nxt.shape[1] != 1:
            err(name, "learn این گام تجربهٔ تکی می‌گیرد")
        i = index_of(name, cd["ObservationInfo"], obs,
                     "Observation")[0]
        j = index_of(name, cd["ActionInfo"], act, "Action")[0]
        i2 = index_of(name, cd["ObservationInfo"], nxt,
                      "NextObservation")[0]
        reward = scalar(name, exp["Reward"], "Reward")
        done = scalar(name, exp["IsDone"], "IsDone")
        gamma = opt_scalar(name, d, "AgentOptions",
                           "DiscountFactor")
        if not 0 <= gamma <= 1:
            err(name, "DiscountFactor میان ۰ و ۱ است")
        alpha = opt_scalar(name, d, "AgentOptions",
                           "CriticOptimizerOptions", "LearnRate")
        if alpha <= 0:
            err(name, "LearnRate مثبت است")
        table_d = sdict(name, cd["Model"], "Model")
        q = mat(name, table_d["Table"], "Table").copy()
        if done:
            target = reward
        elif d.get("RLType") == "sarsa":
            if "NextAction" in exp:
                na = unwrap(name, exp["NextAction"], "NextAction")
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
        else:
            target = reward + gamma * np.max(q[i2])
        q[i, j] += alpha * (target - q[i, j])
        table_d["Table"] = q
        # documented epsilon decay, once per interaction
        try:
            eg = d["AgentOptions"].data[0][0][
                "EpsilonGreedyExploration"].data[0][0]
            eps = scalar(name, eg["Epsilon"], "Epsilon")
            eps_min = scalar(name, eg["EpsilonMin"], "EpsilonMin")
            decay = scalar(name, eg["EpsilonDecay"],
                           "EpsilonDecay")
            if eps > eps_min:
                eg["Epsilon"] = num(eps * (1 - decay))
        except EvalError:
            raise
        except Exception:
            pass
        return agent

    # ---------- info / critic accessors ----------
    def info_of(name, v, field):
        d = sdict(name, v, "object")
        if field in d:
            return d[field]
        if "Critic" in d:
            cd = critic_parts(name, d["Critic"])
            if field in cd:
                return cd[field]
        err(name, f"{field} در این شیء نیست")

    def b_get_obs_info(it, a):
        if len(a) != 1:
            err("getObservationInfo", "یک ورودی می‌خواهد")
        return info_of("getObservationInfo", a[0],
                       "ObservationInfo")

    def b_get_act_info(it, a):
        if len(a) != 1:
            err("getActionInfo", "یک ورودی می‌خواهد")
        return info_of("getActionInfo", a[0], "ActionInfo")

    def b_get_critic(it, a):
        if len(a) != 1:
            err("getCritic", "getCritic(agent) یک ورودی می‌خواهد")
        return agent_parts("getCritic", a[0])["Critic"]

    def b_set_critic(it, a):
        name = "setCritic"
        if len(a) != 2:
            err(name, "setCritic(agent,critic) دو ورودی می‌خواهد")
        agent = copy.deepcopy(a[0])
        d = agent_parts(name, agent)
        cd = critic_parts(name, a[1])
        if "ActionInfo" not in cd:
            err(name, "منتقد عامل Q/SARSA تابع Q است")
        d["Critic"] = a[1]
        d["ObservationInfo"] = cd["ObservationInfo"]
        d["ActionInfo"] = cd["ActionInfo"]
        return agent

    def b_get_model(it, a):
        if len(a) != 1:
            err("getModel", "getModel(critic) یک ورودی می‌خواهد")
        return critic_parts("getModel", a[0])["Model"]

    # ---------- replay memory ----------
    def b_replay(it, a):
        name = "rlReplayMemory"
        if len(a) not in (2, 3) or not is_spec(a[0]) or \
                not is_spec(a[1]):
            err(name, "rlReplayMemory(obsInfo,actInfo[,maxLength])")
        maxlen = 10000
        if len(a) == 3:
            x = scalar(name, a[2], "maxLength")
            if x < 0 or x != round(x):
                err(name, "maxLength عدد صحیح نامنفی است")
            maxlen = int(x)
        return struct({"MaxLength": num(maxlen),
                       "Length": num(0),
                       "ObservationInfo": a[0],
                       "ActionInfo": a[1]})

    def buffer_parts(name, v):
        d = sdict(name, v, "buffer")
        if "MaxLength" not in d or "ObservationInfo" not in d:
            err(name, "بافر rlReplayMemory لازم است")
        return d

    def b_validate_exp(it, a):
        name = "validateExperience"
        if len(a) != 2:
            err(name, "validateExperience(buffer,experience)")
        d = buffer_parts(name, a[0])
        exp = sdict(name, a[1], "experience")
        for f in ("Observation", "Action", "Reward",
                  "NextObservation", "IsDone"):
            if f not in exp:
                err(name, f"تجربه فیلد {f} می‌خواهد")
        for f, spec in (("Observation", d["ObservationInfo"]),
                        ("NextObservation", d["ObservationInfo"]),
                        ("Action", d["ActionInfo"])):
            v = unwrap(name, exp[f], f)
            if is_finite(spec):
                index_of(name, spec, v, f)
            else:
                dim = mat(name, spec.data[0][0]["Dimension"],
                          "Dimension").ravel().astype(int)
                if v.size != int(np.prod(dim)):
                    err(name, f"{f} با بُعد مشخصه نمی‌خواند")
        scalar(name, exp["Reward"], "Reward")
        scalar(name, exp["IsDone"], "IsDone")
        return np.zeros((0, 0))

    def b_all_exp(it, a):
        name = "allExperiences"
        if len(a) != 1:
            err(name, "allExperiences(buffer) یک ورودی می‌خواهد")
        buffer_parts(name, a[0])
        # append is occupied by the Control Toolbox name (D1), so
        # no experience can ever be stored in this step.
        return StructArray(
            ["Observation", "Action", "NextObservation",
             "Reward", "IsDone"], [])

    def b_sample(it, a):
        name = "sample"
        if len(a) != 2:
            err(name, "sample(buffer,batchSize) دو ورودی می‌خواهد")
        buffer_parts(name, a[0])
        x = scalar(name, a[1], "batchSize")
        if x < 1 or x != round(x):
            err(name, "batchSize عدد صحیح مثبت است")
        err(name, "بافر خالی است؛ append در این گام نیست (D1)")

    S = {}

    def add(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    add("rlNumericSpec", b_numeric_spec,
        "spec = rlNumericSpec(dimension,'LowerLimit',lo,"
        "'UpperLimit',hi,'Name',name)\nمشخصهٔ کانال پیوستهٔ مشاهده "
        "یا عمل؛ پیش‌فرض کران‌ها ‎-Inf و Inf است.\n"
        "مثال: spec = rlNumericSpec([3 1])", (-1, 1))
    add("rlFiniteSetSpec", b_finite_spec,
        "spec = rlFiniteSetSpec(elements,'Name',name)\nمشخصهٔ "
        "کانال مجموعهٔ متناهی؛ Elements ستونی و Dimension برابر "
        "[1 1] است.\nمثال: spec = rlFiniteSetSpec([-1 0 1])",
        (-1, 1))
    add("rlTable", b_table,
        "T = rlTable(obsInfo,actInfo)\nجدول Q صفر با NO سطر و NA "
        "ستون؛ بی‌عمل جدول مقدار NO×1 است.\n"
        "مثال: T = rlTable(rlFiniteSetSpec(1:5),"
        "rlFiniteSetSpec([-1 1]))", (-1, 1))
    add("rlQValueFunction",
        lambda it, a: make_critic("rlQValueFunction", a, "q"),
        "critic = rlQValueFunction(table,obsInfo,actInfo)\n"
        "منتقد تابع Q جدولی.\n"
        "مثال: c = rlQValueFunction(rlTable(rlFiniteSetSpec(1:5),"
        "rlFiniteSetSpec([-1 1])),rlFiniteSetSpec(1:5),"
        "rlFiniteSetSpec([-1 1]))", (3, 1))
    add("rlVectorQValueFunction",
        lambda it, a: make_critic("rlVectorQValueFunction", a,
                                  "vector"),
        "critic = rlVectorQValueFunction(table,obsInfo,actInfo)\n"
        "منتقد برداری Q جدولی؛ getValue بردار عمل‌ها را می‌دهد.\n"
        "مثال: c = rlVectorQValueFunction(rlTable("
        "rlFiniteSetSpec(1:5),rlFiniteSetSpec([-1 1])),"
        "rlFiniteSetSpec(1:5),rlFiniteSetSpec([-1 1]))", (3, 1))
    add("rlValueFunction",
        lambda it, a: make_critic("rlValueFunction", a, "value"),
        "critic = rlValueFunction(table,obsInfo)\nمنتقد تابع "
        "مقدار جدولی.\n"
        "مثال: c = rlValueFunction(rlTable(rlFiniteSetSpec(1:5)),"
        "rlFiniteSetSpec(1:5))", (2, 1))
    add("rlQAgent", make_agent("rlQAgent", "q"),
        "agent = rlQAgent(obsInfo,actInfo) یا "
        "rlQAgent(critic,agentOptions)\nعامل Q-learning جدولی؛ "
        "مشاهدهٔ متناهی جدول صفر می‌گیرد.\n"
        "مثال: agent = rlQAgent(rlFiniteSetSpec(1:5),"
        "rlFiniteSetSpec([-1 1]))", (-1, 1))
    add("rlSARSAAgent", make_agent("rlSARSAAgent", "sarsa"),
        "agent = rlSARSAAgent(obsInfo,actInfo) یا "
        "rlSARSAAgent(critic,agentOptions)\nعامل SARSA جدولی.\n"
        "مثال: agent = rlSARSAAgent(rlFiniteSetSpec(1:5),"
        "rlFiniteSetSpec([-1 1]))", (-1, 1))
    add("rlQAgentOptions", make_agent_options("rlQAgentOptions"),
        "opt = rlQAgentOptions('DiscountFactor',0.9)\nگزینه‌های "
        "عامل Q؛ پیش‌فرض SampleTime=1 و DiscountFactor=0.99 و "
        "Epsilon=1 و EpsilonMin=0.01 و EpsilonDecay=0.005.\n"
        "مثال: opt = rlQAgentOptions()", (-1, 1))
    add("rlSARSAAgentOptions",
        make_agent_options("rlSARSAAgentOptions"),
        "opt = rlSARSAAgentOptions('DiscountFactor',0.9)\n"
        "گزینه‌های عامل SARSA با همان پیش‌فرض‌های Q.\n"
        "مثال: opt = rlSARSAAgentOptions()", (-1, 1))
    add("rlOptimizerOptions", b_optimizer_options,
        "opt = rlOptimizerOptions('LearnRate',0.01)\nگزینه‌های "
        "بهینه‌ساز منتقد؛ پیش‌فرض LearnRate=0.01 و "
        "GradientThreshold=Inf و Algorithm='adam'.\n"
        "مثال: opt = rlOptimizerOptions()", (-1, 1))
    add("rlTrainingOptions", b_training_options,
        "opt = rlTrainingOptions('MaxEpisodes',1000)\nگزینه‌های "
        "آموزش؛ پیش‌فرض MaxEpisodes=500 و MaxStepsPerEpisode=500 "
        "و ScoreAveragingWindowLength=5.\n"
        "مثال: opt = rlTrainingOptions()", (-1, 1))
    add("rlReplayMemory", b_replay,
        "buffer = rlReplayMemory(obsInfo,actInfo,maxLength)\n"
        "بافر تجربه؛ MaxLength پیش‌فرض 10000 و Length صفر است "
        "(append در این گام نیست).\n"
        "مثال: b = rlReplayMemory(rlNumericSpec([3 1]),"
        "rlFiniteSetSpec([-1 1]))", (-1, 1))
    add("getObservationInfo", b_get_obs_info,
        "obsInfo = getObservationInfo(agent)\nمشخصهٔ مشاهدهٔ "
        "عامل یا منتقد یا بافر.\n"
        "مثال: o = getObservationInfo(rlQAgent("
        "rlFiniteSetSpec(1:5),rlFiniteSetSpec([-1 1])))", (1, 1))
    add("getActionInfo", b_get_act_info,
        "actInfo = getActionInfo(agent)\nمشخصهٔ عمل عامل یا "
        "منتقد یا بافر.\n"
        "مثال: o = getActionInfo(rlQAgent(rlFiniteSetSpec(1:5),"
        "rlFiniteSetSpec([-1 1])))", (1, 1))
    add("getAction", b_get_action,
        "action = getAction(agent,{observation})\nعمل حریصانهٔ "
        "بیشینهٔ Q در سلول؛ با UseExplorationPolicy کاوش "
        "epsilon-greedy.\n"
        "مثال: a = getAction(rlQAgent(rlFiniteSetSpec(1:5),"
        "rlFiniteSetSpec([-1 1])),{3})", (2, 1))
    add("getValue", b_get_value,
        "q = getValue(critic,{observation},{action})\nمقدار "
        "منتقد جدولی؛ منتقد مقدار و برداری عمل نمی‌گیرند.\n"
        "مثال: c=rlQValueFunction(rlTable(rlFiniteSetSpec(1:5),"
        "rlFiniteSetSpec([-1 1])),rlFiniteSetSpec(1:5),"
        "rlFiniteSetSpec([-1 1])); q=getValue(c,{3},{1})",
        (-1, 1))
    add("getMaxQValue", b_get_max_q,
        "[maxQ,idx] = getMaxQValue(critic,{observation})\n"
        "بیشینهٔ Q روی عمل‌ها و اندیس آن.\n"
        "مثال: c=rlQValueFunction(rlTable(rlFiniteSetSpec(1:5),"
        "rlFiniteSetSpec([-1 1])),rlFiniteSetSpec(1:5),"
        "rlFiniteSetSpec([-1 1])); [m,i]=getMaxQValue(c,{3})",
        (2, 2))
    add("getCritic", b_get_critic,
        "critic = getCritic(agent)\nمنتقد عامل را بیرون می‌کشد.\n"
        "مثال: c = getCritic(rlQAgent(rlFiniteSetSpec(1:5),"
        "rlFiniteSetSpec([-1 1])))", (1, 1))
    add("setCritic", b_set_critic,
        "agent = setCritic(agent,critic)\nمنتقد عامل را "
        "می‌نشاند.\n"
        "مثال: a=rlQAgent(rlFiniteSetSpec(1:5),"
        "rlFiniteSetSpec([-1 1])); a=setCritic(a,getCritic(a))",
        (2, 1))
    add("getModel", b_get_model,
        "model = getModel(critic)\nمدل منتقد (اینجا rlTable) را "
        "بیرون می‌کشد.\n"
        "مثال: m = getModel(getCritic(rlQAgent("
        "rlFiniteSetSpec(1:5),rlFiniteSetSpec([-1 1]))))", (1, 1))
    add("learn", b_learn,
        "agent = learn(agent,experience)\nیک به‌روزرسانی Q یا "
        "SARSA از تجربهٔ ساختاری و زوال epsilon؛ experience "
        "فیلدهای Observation و Action و Reward و "
        "NextObservation و IsDone دارد.\n"
        "مثال: a=rlQAgent(rlFiniteSetSpec(1:5),"
        "rlFiniteSetSpec([-1 1])); e=struct('Observation',{{3}},"
        "'Action',{{1}},'Reward',1,'NextObservation',{{4}},"
        "'IsDone',0); a=learn(a,e)", (2, 1))
    add("validateExperience", b_validate_exp,
        "validateExperience(buffer,experience)\nسازگاری تجربه با "
        "مشخصه‌های بافر را وارسی می‌کند.\n"
        "مثال: b=rlReplayMemory(rlFiniteSetSpec(1:5),"
        "rlFiniteSetSpec([-1 1])); e=struct('Observation',{{3}},"
        "'Action',{{1}},'Reward',1,'NextObservation',{{4}},"
        "'IsDone',0); validateExperience(b,e)", (2, 1))
    add("allExperiences", b_all_exp,
        "exp = allExperiences(buffer)\nهمهٔ تجربه‌های بافر؛ در "
        "این گام بافر همیشه خالی است (append نیست).\n"
        "مثال: e = allExperiences(rlReplayMemory("
        "rlFiniteSetSpec(1:5),rlFiniteSetSpec([-1 1])))", (1, 1))
    add("sample", b_sample,
        "exp = sample(buffer,batchSize)\nنمونهٔ مینی‌بچ از بافر؛ "
        "بافر این گام خالی است و خطا می‌دهد.\n"
        "مثال: b=rlReplayMemory(rlFiniteSetSpec(1:5),"
        "rlFiniteSetSpec([-1 1])); e=allExperiences(b)", (2, 1))
    return S
