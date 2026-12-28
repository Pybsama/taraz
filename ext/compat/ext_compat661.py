# -*- coding: utf-8 -*-
"""گام ۶۶۱ — سازگاری Reinforcement Learning Toolbox: D1 تا D8 گام ۶۵۸.

D1 بسته شد: getCritic و setCritic عامل‌های PG/AC/PPO/TRPO/DDPG/
TD3/SAC را می‌شناسند (منتقد دوقلو TD3/SAC آرایهٔ 1×2 است و PG
بازیگرتنها منتقد تهی دارد)؛ getNormalizer مستند هنوز نیست و سنجاق
است. هفت نام مستند غایب افزوده شد: getLearnableParameters و
setLearnableParameters و setModel و state2idx و idx2state و
action2idx و idx2action.
D2 نیمه‌بسته: getAction روی عامل و بازیگر (حریصانه/کاوش طبق
UseExplorationPolicy، خروجی سلولی مستند)، sim و train و learn
روی محیط‌های MDP و پیش‌تعریف‌شده و rlFunctionEnv واقعاً اجرا
می‌شوند: PG بازگشت مونت‌کارلو با خط مبنا، AC بازگشت n-گامی،
PPO برش ClipFactor با GAE، TRPO گرادیان طبیعی با حل CG و
جست‌وجوی خطی زیر سقف KL، و DDPG/TD3/SAC برون‌خط با بافر تجربه و
منتقد هدف و نویز کاوش مستند و به‌روزرسانی نرم. آموزش موازی و
ذخیرهٔ عامل روی دیسک و افق PPO گذرنده از اپیزود نیست؛ سنجاق است.
D3 نیمه‌بسته: مدل شبکهٔ عمیق بازیگر و منتقد (آرایهٔ لایه یا
dlnetwork ترتیبی FeatureInput/FullyConnected/ReLU/Tanh/Sigmoid/
Softmax) پذیرفته و با پس‌انتشار آموزش داده می‌شود؛ مدل پایه‌ای
منتقد {basisFcn,W0} نیز هست. LSTM و شبکهٔ چندورودی/دوخروجی
گاوسی نیست؛ سنجاق است و سر انحراف گاوسی نیمهٔ دوم خروجی با
softplus است.
D4 نیمه‌بسته: initOpts صریح شبکهٔ MLP با NumHiddenUnit واحد
پنهان برای بازیگر و منتقد می‌سازد و Normalization روی مشخصهٔ
کران‌دار اعمال می‌شود؛ UseRNN برای PG/TRPO طبق سند خطاست و برای
بقیه LSTM ساخته نشده است. عامل پیش‌فرض بی-initOpts همچنان بازیگر
خطی صفر-وزن گام ۶۵۸ است (یکنواخت/صفر/ln2 فازر)؛ سنجاق است.
D5 نیمه‌بسته: DoubleIntegrator-Discrete افزوده شد، موانع
BasicGridWorld ([3,3] و [3,4] و [3,5] و [4,3] از مثال رسمی
createGridWorld) با گذارِ ماندن ساخته شد و Q انتگرال‌گیر دوگانه
[10 0;0 1] مستند شد؛ کران مشاهدهٔ CartPole طبق سند نامتناهی
است. آبشار و سیم‌اسکیپ و آونگ تصویری نیست؛ سنجاق است.
D6 نیمه‌بسته: TargetEntropy عامل SAC هنگام ساخت ‎-A مستند شد،
OptimizerParameters گزینهٔ آنتروپی و شکل منطقی InfoToSave آمد و
DiscountFactor برابر 0.99 برای DDPG/TD3 از نمایش مثال رسمی
تأیید شد. سازندهٔ rl.option.EntropyWeightOptions و چند پیش‌فرض
دیگر (MiniBatchSize عامل‌های DDPG/TD3 و EntropyWeight و
LearnRate آنتروپی) هنوز از متن رسمی تأیید نشده؛ سنجاق است.
D7 نیمه‌بسته: انتساب کامل mdp.T و mdp.R وارسی می‌شود (جمع سطر
صفر یا یک در ProbabilityTolerance) و انتساب ObstacleStates و
TerminalStates گذار و پاداش را طبق سند خودکار به‌روز می‌کند و
CurrentState وارسی می‌شود. انتساب اندیسی mdp.T(1,1,1) و
فیلدهای نشانهٔ RLClass/RLActor/RLCritic/RLWeights ماند؛ سنجاق
است. نام‌های پیش‌فرض حالت s1.. از مثال رسمی تأیید شد.
D8 نیمه‌بسته: reset و step محیط MDP (با ResetFcn) و CartPole
(معادلات حرکت و اویلر قالب رسمی، زاویهٔ آغازین یکنواخت
‎[-0.05,0.05]) و DoubleIntegrator (پاداش ‎-Ts(x'Qx+u'Ru) و
آغاز یکنواخت ‎[-4,4]) و rlFunctionEnv اجرا می‌شود و reset
عامل بافر و نویز را پاک می‌کند. گسسته‌سازی دقیق پاداش و مسیر
CartPole با متلب سنجیده نشده و محیط آونگ تصویری نیست؛ سنجاق
است.
mr.py و ext_fuzz658.py دست نخورد؛ صورت‌های استاندارد تا حد
امکان به نسخهٔ اصلی سپرده می‌شوند.
"""
import copy
import math


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    CellArray = H["CellArray"]
    StructArray = H["StructArray"]
    StringArray = H["StringArray"]
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    ORIG_CAT = {}
    for _t, _ns in _mr._HELP_CATEGORIES:
        for _n in _ns:
            ORIG_CAT[_n] = _t
    CAT = "یادگیری تقویتی"
    S = {}

    def override(name, fn, note, arity=None):
        help_text = ORIG_HELP.get(name, name)
        if "مثال:" in help_text:
            head, tail = help_text.split("مثال:", 1)
            lines = tail.strip().split("\n")
            example = lines[0]
            notes = "\n".join(lines[1:])
            help_text = (head.rstrip()
                         + ("\n" + notes if notes else "")
                         + "\nگام ۶۶۱: " + note
                         + "\nمثال: " + example)
        else:
            help_text = help_text + "\nگام ۶۶۱: " + note
        S[name] = (fn, help_text,
                   ORIG_ARITY.get(name, (-1, 1))
                   if arity is None else arity,
                   ORIG_CAT.get(name, CAT))

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def one(x):
        return np.array([[float(x)]])

    def struct(d):
        return StructArray(list(d.keys()), [[dict(d)]])

    def is_struct(v):
        return isinstance(v, StructArray) and v.shape == (1, 1)

    def sdict(v):
        return v.data[0][0] if is_struct(v) else {}

    def rl_class(v):
        c = sdict(v).get("RLClass")
        return c if isinstance(c, str) else None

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
        if a.ndim == 1:
            a = a.reshape(1, -1)
        return a

    def num_vec(name, v, what="ورودی"):
        return num_mat(name, v, what).ravel()

    def scalar(name, v, what="ورودی"):
        a = num_vec(name, v, what)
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

    def call_orig(name, it, args, nout=1):
        it._nout_stack.append(nout)
        try:
            return ORIG[name](it, list(args))
        finally:
            it._nout_stack.pop()

    def nout_of(it):
        stack = getattr(it, "_nout_stack", None)
        return stack[-1] if stack else 1

    # ---------- RL object taxonomy ----------
    ACTORS = {
        "rlDiscreteCategoricalActor": "discrete",
        "rlContinuousGaussianActor": "gaussian",
        "rlContinuousDeterministicActor": "deterministic",
    }
    CRITICS = ("rlValueFunction", "rlQValueFunction",
               "rlVectorQValueFunction")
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
    TWIN = ("rlTD3Agent", "rlSACAgent")
    OFFPOLICY = ("rlDDPGAgent", "rlTD3Agent", "rlSACAgent")
    OLD_AGENTS = ("rlQAgent", "rlSARSAAgent", "rlDQNAgent")

    def is_new_agent(v):
        return rl_class(v) in AGENTS

    def is_actor(v):
        return rl_class(v) in ACTORS

    def is_critic(v):
        return rl_class(v) in CRITICS

    def critic_list(v):
        """Critic or twin-critic array -> list of critics."""
        if is_critic(v):
            return [v]
        if isinstance(v, StructArray) and v.size > 1:
            out = [StructArray(v.fields,
                               [[v.data[i][j]]])
                   for i in range(v.shape[0])
                   for j in range(v.shape[1])]
            if all(is_critic(c) for c in out):
                return out
        return []

    def twin_struct(critics):
        if len(critics) == 1:
            return critics[0]
        fields = list(critics[0].fields)
        for c in critics[1:]:
            for f in c.fields:
                if f not in fields:
                    fields.append(f)
        rows = []
        for c in critics:
            d = dict(c.data[0][0])
            for f in fields:
                d.setdefault(f, np.zeros((0, 0)))
            rows.append(d)
        return StructArray(fields, [rows])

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

    def spec_dim(v):
        d = sdict(v)
        dim = np.asarray(as_array(d["Dimension"]),
                         dtype=float).ravel()
        return int(np.prod(dim)) if dim.size else 1

    def finite_elements(v):
        el = sdict(v)["Elements"]
        if isinstance(el, CellArray):
            return [np.asarray(as_array(c), dtype=float)
                    for row in el.data for c in row]
        return [np.array([[float(x)]]) for x in
                np.asarray(as_array(el), dtype=float).ravel()]

    def spec_limits(v):
        d = sdict(v)
        lo = np.asarray(as_array(d.get(
            "LowerLimit", np.array([[-np.inf]]))),
            dtype=float).ravel()
        hi = np.asarray(as_array(d.get(
            "UpperLimit", np.array([[np.inf]]))),
            dtype=float).ravel()
        n = spec_dim(v)
        if lo.size == 1:
            lo = np.full(n, lo[0])
        if hi.size == 1:
            hi = np.full(n, hi[0])
        return lo, hi

    def obs_dim_of(spec):
        return 1 if spec_kind(spec) == "finite" \
            else spec_dim(spec)

    def act_dim_of(spec):
        return len(finite_elements(spec)) \
            if spec_kind(spec) == "finite" else spec_dim(spec)

    def unwrap_cell(name, v, what):
        if isinstance(v, CellArray):
            cells = [c for row in v.data for c in row]
            if len(cells) != 1:
                err(name, f"{what} سلول یک‌کاناله است")
            return cells[0]
        return v

    def obs_vec(name, v):
        v = unwrap_cell(name, v, "observation")
        return num_mat(name, v, "observation").ravel()

    def action_vec(name, v):
        v = unwrap_cell(name, v, "action")
        return num_mat(name, v, "action").ravel()

    def normalize_obs(actor_d, obs):
        mode = actor_d.get("Normalization", "none")
        if mode in (None, "none"):
            return obs
        spec = actor_d.get("ObservationInfo")
        if spec_kind(spec) != "numeric":
            return obs
        lo, hi = spec_limits(spec)
        if obs.size != lo.size or not (
                np.all(np.isfinite(lo))
                and np.all(np.isfinite(hi))):
            return obs
        span = np.where(hi > lo, hi - lo, 1.0)
        if mode == "rescale-zero-one":
            return (obs - lo) / span
        if mode == "rescale-symmetric":
            return 2.0 * (obs - lo) / span - 1.0
        return obs

    # ---------- approximator parameters ----------
    # An approximator is an actor or critic struct.  Three
    # model forms: linear/basis (RLWeights + RLBasisFcn),
    # sequential MLP (RLNetLayers cell of layer structs,
    # Learnables = {W1,b1,...}), tabular critic
    # (Model.Table, plus RLParamsExtra for the quadratic
    # numeric-Q form).  params_of/set_params expose one flat
    # vector so every training rule shares the same code.
    def learnables_cell(mats):
        return CellArray([[m] for m in mats])

    def cell_mats(name, v):
        if not isinstance(v, CellArray):
            err(name, "پارامترها سلول‌آرایه است")
        return [num_mat(name, c, "parameter")
                for row in v.data for c in row]

    def is_mlp(d):
        return isinstance(d.get("RLNetLayers"), CellArray)

    def mlp_layers(d):
        return [c for row in d["RLNetLayers"].data
                for c in row]

    def sync_learnables(obj):
        d = obj.data[0][0]
        if is_mlp(d):
            mats = []
            for layer in mlp_layers(d):
                ld = layer.data[0][0]
                if ld.get("Type") == "Fully Connected":
                    mats.append(np.asarray(
                        as_array(ld["Weights"]), dtype=float))
                    mats.append(np.asarray(
                        as_array(ld["Bias"]), dtype=float))
            d["Learnables"] = learnables_cell(mats)
        elif "RLWeights" in d:
            d["Learnables"] = learnables_cell(
                [np.asarray(as_array(d["RLWeights"]),
                            dtype=float)])
        elif is_critic(obj):
            model = d.get("Model")
            md = sdict(model)
            if "Table" in md:
                d["Learnables"] = learnables_cell(
                    [np.asarray(as_array(md["Table"]),
                                dtype=float)])
        return obj

    def param_mats(obj):
        """List of (getter-array) parameter matrices."""
        d = obj.data[0][0]
        if is_mlp(d):
            mats = []
            for layer in mlp_layers(d):
                ld = layer.data[0][0]
                if ld.get("Type") == "Fully Connected":
                    mats.append(np.asarray(
                        as_array(ld["Weights"]), dtype=float))
                    mats.append(np.asarray(
                        as_array(ld["Bias"]), dtype=float))
            return mats
        if "RLWeights" in d:
            return [np.asarray(as_array(d["RLWeights"]),
                               dtype=float)]
        model = d.get("Model")
        md = sdict(model)
        if "Table" in md:
            mats = [np.asarray(as_array(md["Table"]),
                               dtype=float)]
            extra = d.get("RLParamsExtra")
            if isinstance(extra, np.ndarray) \
                    and extra.size:
                mats.append(np.asarray(extra, dtype=float))
            return mats
        return []

    def params_of(obj):
        mats = param_mats(obj)
        if not mats:
            return np.zeros(0)
        return np.concatenate([m.ravel() for m in mats])

    def set_params(obj, theta):
        d = obj.data[0][0]
        mats = param_mats(obj)
        shapes = [m.shape for m in mats]
        sizes = [m.size for m in mats]
        if sum(sizes) != theta.size:
            err("setLearnableParameters",
                "شمار پارامترها نمی‌خواند")
        parts = []
        pos = 0
        for shape, size in zip(shapes, sizes):
            parts.append(theta[pos:pos + size].reshape(shape))
            pos += size
        if is_mlp(d):
            k = 0
            for layer in mlp_layers(d):
                ld = layer.data[0][0]
                if ld.get("Type") == "Fully Connected":
                    ld["Weights"] = parts[k]
                    ld["Bias"] = parts[k + 1]
                    k += 2
        elif "RLWeights" in d:
            d["RLWeights"] = parts[0]
        else:
            model = d.get("Model")
            md = model.data[0][0]
            md["Table"] = parts[0]
            if len(parts) > 1:
                d["RLParamsExtra"] = parts[1]
        sync_learnables(obj)
        return obj

    def basis_vec(it, name, d, x):
        basis = d.get("RLBasisFcn")
        if basis is None or (isinstance(basis, np.ndarray)
                             and basis.size == 0):
            return np.asarray(x, dtype=float).ravel()
        obs = np.asarray(x, dtype=float).reshape(-1, 1)
        if isinstance(basis, str):
            out = it.call_named(basis, [obs], 1)
        else:
            out = it.call_handle(basis, [obs], 1)
        return num_mat(name, out, "basis").ravel()

    ACTIVATIONS = {
        "ReLU": (lambda z: np.maximum(z, 0.0),
                 lambda z: (z > 0).astype(float)),
        "Tanh": (np.tanh,
                 lambda z: 1.0 - np.tanh(z) ** 2),
        "Sigmoid": (lambda z: 1.0 / (1.0 + np.exp(-z)),
                    lambda z: (lambda s: s * (1.0 - s))(
                        1.0 / (1.0 + np.exp(-z)))),
    }

    def mlp_forward(d, x):
        """Returns (out, cache) for Jacobian backprop."""
        a = np.asarray(x, dtype=float).ravel()
        cache = []
        for layer in mlp_layers(d):
            ld = layer.data[0][0]
            typ = ld.get("Type")
            if typ in ("Feature Input", "Image Input",
                       "Sequence Input"):
                cache.append((typ, a, None))
            elif typ == "Fully Connected":
                w = np.asarray(as_array(ld["Weights"]),
                               dtype=float)
                b = np.asarray(as_array(ld["Bias"]),
                               dtype=float).ravel()
                z = w @ a + b
                cache.append((typ, a, z))
                a = z
            elif typ in ACTIVATIONS:
                cache.append((typ, a, a))
                a = ACTIVATIONS[typ][0](a)
            elif typ == "Softmax":
                e = np.exp(a - np.max(a))
                p = e / e.sum()
                cache.append((typ, a, p))
                a = p
            elif typ in ("Regression Output",
                         "Classification Output"):
                cache.append((typ, a, None))
            else:
                err("evaluate", f"لایهٔ {typ} در این گام نیست")
        return a, cache

    def mlp_jacobian(d, x, out, cache):
        """Jacobian of out wrt flat params (W1,b1,W2,b2...)."""
        layers = mlp_layers(d)
        fc = [i for i, layer in enumerate(layers)
              if layer.data[0][0].get("Type")
              == "Fully Connected"]
        sizes = []
        for i in fc:
            ld = layers[i].data[0][0]
            w = np.asarray(as_array(ld["Weights"]),
                           dtype=float)
            sizes.append(w.size)
            sizes.append(w.shape[0])
        total = sum(sizes)
        jac = np.zeros((out.size, total))
        offsets = {}
        pos = 0
        for k, i in enumerate(fc):
            offsets[i] = pos
            pos += sizes[2 * k] + sizes[2 * k + 1]
        for oi in range(out.size):
            delta = np.zeros(out.size)
            delta[oi] = 1.0
            grads = {}
            for i in range(len(layers) - 1, -1, -1):
                typ, a_in, z = cache[i]
                if typ in ("Feature Input", "Image Input",
                           "Sequence Input",
                           "Regression Output",
                           "Classification Output"):
                    continue
                if typ == "Softmax":
                    p = z
                    delta = p * (delta - np.dot(delta, p))
                elif typ in ACTIVATIONS:
                    delta = delta * ACTIVATIONS[typ][1](z)
                elif typ == "Fully Connected":
                    ld = layers[i].data[0][0]
                    w = np.asarray(as_array(ld["Weights"]),
                                   dtype=float)
                    grads[i] = (np.outer(delta, a_in),
                                delta.copy())
                    delta = w.T @ delta
            for i, (gw, gb) in grads.items():
                off = offsets[i]
                jac[oi, off:off + gw.size] = gw.ravel()
                jac[oi, off + gw.size:
                    off + gw.size + gb.size] = gb
        return jac

    def approx_forward(it, name, obj, x):
        """(out vector, Jacobian wrt params) for actor/critic
        approximator forms except tabular critics."""
        d = obj.data[0][0]
        x = np.asarray(x, dtype=float).ravel()
        if is_mlp(d):
            out, cache = mlp_forward(d, x)
            return out, mlp_jacobian(d, x, out, cache)
        phi = basis_vec(it, name, d, x)
        w = np.asarray(as_array(d["RLWeights"]), dtype=float)
        if phi.size != w.shape[0]:
            err(name, "بُعد پایه با سطرهای W نمی‌خواند")
        out = w.T @ phi
        jac = np.zeros((w.shape[1], w.size))
        for j in range(w.shape[1]):
            block = np.zeros_like(w)
            block[:, j] = phi
            jac[j] = block.ravel()
        return out, jac

    # ---------- model construction (D3/D4) ----------
    def layer_dicts(model):
        """Layer array / dlnetwork -> list of layer dicts,
        or None if model is not a network."""
        if is_struct(model) and \
                sdict(model).get("DlKind") == "dlnetwork":
            layers = sdict(model).get("Layers")
            if isinstance(layers, CellArray):
                return [dict(c.data[0][0])
                        for row in layers.data for c in row
                        if is_struct(c)]
            return []
        if isinstance(model, StructArray) and model.size >= 1:
            dicts = [model.data[i][j]
                     for i in range(model.shape[0])
                     for j in range(model.shape[1])]
            if dicts and all(isinstance(d, dict)
                             and "Type" in d for d in dicts):
                return [dict(d) for d in dicts]
        return None

    def build_mlp(name, model, in_dim, out_dim):
        dicts = layer_dicts(model)
        if dicts is None:
            err(name, "مدل شبکه آرایهٔ لایه یا dlnetwork است")
        layers = []
        cur = None
        for ld in dicts:
            typ = ld.get("Type")
            if typ in ("Feature Input", "Image Input",
                       "Sequence Input"):
                size = ld.get("InputSize")
                if isinstance(size, np.ndarray) \
                        and size.size:
                    cur = int(np.prod(
                        np.asarray(size, dtype=float)))
                layers.append(struct(dict(ld)))
            elif typ == "Fully Connected":
                out_n = ld.get("OutputSize")
                out_n = int(scalar(name, out_n,
                                   "OutputSize")) \
                    if out_n is not None else None
                if cur is None:
                    cur = in_dim
                w = ld.get("Weights")
                w = np.asarray(as_array(w), dtype=float) \
                    if isinstance(w, np.ndarray) \
                    and w.size else None
                if w is None:
                    if out_n is None:
                        err(name, "OutputSize لایهٔ Fully "
                                  "Connected لازم است")
                    scale = math.sqrt(2.0 / max(cur, 1))
                    w = np.random.randn(out_n, cur) * scale
                else:
                    if w.ndim == 1:
                        w = w.reshape(1, -1)
                    out_n = w.shape[0]
                    if w.shape[1] != cur:
                        err(name, "ستون‌های Weights لایه با "
                                  "ورودی نمی‌خواند")
                b = ld.get("Bias")
                b = np.asarray(as_array(b), dtype=float) \
                    .reshape(-1, 1) if isinstance(
                        b, np.ndarray) and b.size \
                    else np.zeros((out_n, 1))
                if b.size != out_n:
                    err(name, "Bias لایه با OutputSize "
                              "نمی‌خواند")
                nd = dict(ld)
                nd["Weights"] = w
                nd["Bias"] = b
                nd["OutputSize"] = one(out_n)
                layers.append(struct(nd))
                cur = out_n
            elif typ in ACTIVATIONS or typ == "Softmax" \
                    or typ in ("Regression Output",
                               "Classification Output"):
                layers.append(struct(dict(ld)))
            else:
                err(name, f"لایهٔ {typ} در این گام نیست؛ "
                          "شبکهٔ ترتیبی FeatureInput و "
                          "FullyConnected و ReLU/Tanh/Sigmoid/"
                          "Softmax هست (D3)")
        if cur != out_dim:
            err(name, f"خروجی شبکه {cur} است و {out_dim} "
                      "لازم است")
        return CellArray([[layer] for layer in layers])

    def default_mlp(in_dim, hidden, out_dim):
        def layer(typ, **kw):
            d = {"Name": "", "Type": typ, "Weights":
                 np.zeros((0, 0)), "Bias": np.zeros((0, 0)),
                 "InputSize": np.zeros((0, 0)),
                 "OutputSize": np.zeros((0, 0))}
            d.update(kw)
            return d
        dicts = [
            layer("Feature Input", InputSize=one(in_dim)),
            layer("Fully Connected",
                  OutputSize=one(hidden)),
            layer("ReLU"),
            layer("Fully Connected",
                  OutputSize=one(hidden)),
            layer("ReLU"),
            layer("Fully Connected",
                  OutputSize=one(out_dim)),
        ]
        fields = list(dicts[0].keys())
        model = StructArray(fields, [[d] for d in dicts])
        return build_mlp("rlAgentInitializationOptions",
                         model, in_dim, out_dim)

    def make_actor_obj(cls, obs_info, act_info, use_device,
                       normalization="none", weights=None,
                       basis=None, net_layers=None):
        d = {"ObservationInfo": obs_info,
             "ActionInfo": act_info,
             "Normalization": normalization,
             "UseDevice": use_device,
             "Learnables": CellArray([[]]),
             "State": CellArray([[]])}
        if net_layers is not None:
            d["RLWeights"] = np.zeros((0, 0))
            d["RLBasisFcn"] = np.zeros((0, 0))
            d["RLNetLayers"] = net_layers
        else:
            d["RLWeights"] = weights
            d["RLBasisFcn"] = basis if basis is not None \
                else np.zeros((0, 0))
        d["RLClass"] = cls
        return sync_learnables(struct(d))

    def make_critic_obj(cls, obs_info, act_info=None,
                        weights=None, basis=None,
                        net_layers=None, table=None):
        d = {}
        if table is not None:
            d["Model"] = struct({"Table": table})
        else:
            d["Model"] = struct({"Table": np.zeros((0, 0))})
            d["RLWeights"] = weights \
                if weights is not None else np.zeros((0, 0))
            d["RLBasisFcn"] = basis if basis is not None \
                else np.zeros((0, 0))
            if net_layers is not None:
                d["RLNetLayers"] = net_layers
        d["ObservationInfo"] = obs_info
        if act_info is not None:
            d["ActionInfo"] = act_info
        d["Normalization"] = "none"
        d["UseDevice"] = "cpu"
        d["Learnables"] = CellArray([[]])
        d["State"] = CellArray([[]])
        d["RLClass"] = cls
        return sync_learnables(struct(d))

    def actor_ctor(cls):
        kind = ACTORS[cls]

        def fn(it, a):
            name = cls
            if len(a) < 3:
                err(name, f"{cls}(model,observationInfo,"
                          "actionInfo)")
            model, obs_info, act_info = a[0], a[1], a[2]
            if layer_dicts(model) is None:
                return call_orig(name, it, a)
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
                    pass
                else:
                    err(name, f"گزینهٔ ناشناخته: {k}")
            na = act_dim_of(act_info)
            out_dim = 2 * na if kind == "gaussian" else na
            net = build_mlp(name, model,
                            obs_dim_of(obs_info), out_dim)
            return make_actor_obj(cls, obs_info, act_info,
                                  use_device, net_layers=net)
        return fn

    def critic_ctor(cls):
        def fn(it, a):
            name = cls
            want = 2 if cls == "rlValueFunction" else 3
            if len(a) != want:
                err(name, f"{cls}(model,observationInfo"
                          + (")" if want == 2
                             else ",actionInfo)"))
            model, obs_info = a[0], a[1]
            act_info = a[2] if want == 3 else None
            if spec_kind(obs_info) is None:
                err(name, "observationInfo مشخصهٔ RL است")
            na = act_dim_of(act_info) if act_info is not None \
                else 1
            out_dim = na if cls == "rlVectorQValueFunction" \
                else 1
            in_dim = obs_dim_of(obs_info) + (
                act_dim_of(act_info)
                if cls == "rlQValueFunction"
                and spec_kind(act_info) == "numeric" else 0)
            if layer_dicts(model) is not None:
                net = build_mlp(name, model, in_dim, out_dim)
                return make_critic_obj(
                    cls, obs_info, act_info, net_layers=net)
            if isinstance(model, CellArray):
                cells = [c for row in model.data for c in row]
                if len(cells) != 2:
                    err(name, "مدل پایه‌ای {basisFcn,W0} است")
                basis, weights = cells
                weights = num_mat(name, weights, "W0")
                if weights.shape[1] != out_dim:
                    err(name, f"W0 باید {out_dim} ستون "
                              "داشته باشد")
                return make_critic_obj(
                    cls, obs_info, act_info, weights=weights,
                    basis=basis)
            # tabular form: original constructor, then add
            # the documented Learnables/State properties
            critic = call_orig(name, it, a)
            d = critic.data[0][0]
            if "Normalization" not in d:
                fields = list(critic.fields) + [
                    "Normalization", "UseDevice",
                    "Learnables", "State"]
                nd = dict(d)
                nd["Normalization"] = "none"
                nd["UseDevice"] = "cpu"
                nd["Learnables"] = CellArray([[]])
                nd["State"] = CellArray([[]])
                # keep RLClass last for readability
                cls_v = nd.pop("RLClass", cls)
                nd["RLClass"] = cls_v
                fields = list(nd.keys())
                critic = StructArray(fields, [[nd]])
            return sync_learnables(critic)
        return fn

    # ---------- actor output / action ----------
    def softplus(z):
        return np.log1p(np.exp(-np.abs(z))) + np.maximum(z, 0)

    def actor_raw(it, name, actor, obs):
        """Raw network/basis output + Jacobian wrt params."""
        d = actor.data[0][0]
        x = normalize_obs(d, np.asarray(obs, dtype=float)
                          .ravel())
        return approx_forward(it, name, actor, x)

    def actor_dist(it, name, actor, obs):
        """discrete: probs; gaussian: (mean,std);
        deterministic: action.  Also raw + Jacobian."""
        kind = ACTORS[rl_class(actor)]
        raw, jac = actor_raw(it, name, actor, obs)
        if kind == "discrete":
            layers = mlp_layers(actor.data[0][0]) \
                if is_mlp(actor.data[0][0]) else []
            if layers and layers[-1].data[0][0].get(
                    "Type") == "Softmax":
                probs = raw / raw.sum()
            else:
                e = np.exp(raw - np.max(raw))
                probs = e / e.sum()
            return probs, raw, jac
        if kind == "deterministic":
            return raw, raw, jac
        na = raw.size // 2
        return (raw[:na], softplus(raw[na:])), raw, jac

    def clip_action(actor, action):
        spec = actor.data[0][0]["ActionInfo"]
        if spec_kind(spec) != "numeric":
            return action
        lo, hi = spec_limits(spec)
        return np.clip(action, lo, hi)

    def greedy_action(it, name, actor, obs):
        kind = ACTORS[rl_class(actor)]
        dist, _raw, _jac = actor_dist(it, name, actor, obs)
        if kind == "discrete":
            els = finite_elements(
                actor.data[0][0]["ActionInfo"])
            return els[int(np.argmax(dist))].ravel(), \
                int(np.argmax(dist))
        if kind == "gaussian":
            return clip_action(actor, dist[0]), None
        return clip_action(actor, dist), None

    def sample_action(it, name, actor, obs):
        kind = ACTORS[rl_class(actor)]
        dist, _raw, _jac = actor_dist(it, name, actor, obs)
        if kind == "discrete":
            idx = int(np.random.choice(
                len(dist), p=dist / dist.sum()))
            els = finite_elements(
                actor.data[0][0]["ActionInfo"])
            return els[idx].ravel(), idx
        if kind == "gaussian":
            mean, std = dist
            return clip_action(
                actor, mean + std * np.random.randn(
                    mean.size)), None
        return clip_action(actor, dist), None

    def logp_and_grad(it, name, actor, obs, action, idx):
        """log pi(action|obs) and gradient wrt actor params
        (discrete and gaussian actors)."""
        kind = ACTORS[rl_class(actor)]
        dist, raw, jac = actor_dist(it, name, actor, obs)
        if kind == "discrete":
            probs = dist
            layers = mlp_layers(actor.data[0][0]) \
                if is_mlp(actor.data[0][0]) else []
            if layers and layers[-1].data[0][0].get(
                    "Type") == "Softmax":
                # jac is d probs / d theta
                grad = jac[idx] / max(probs[idx], 1e-300)
            else:
                # jac is d logits / d theta
                grad = jac[idx] - probs @ jac
            return math.log(max(probs[idx], 1e-300)), grad
        if kind == "gaussian":
            mean, std = dist
            na = mean.size
            z = (action - mean) / std
            logp = float(np.sum(
                -0.5 * z ** 2 - np.log(std)
                - 0.5 * math.log(2 * math.pi)))
            # d logp / d raw: mean part z/std, std part
            # (z^2-1)/std * sigmoid(raw_std)
            sig = 1.0 / (1.0 + np.exp(-raw[na:]))
            draw = np.concatenate([
                z / std, (z ** 2 - 1.0) / std * sig])
            return logp, draw @ jac
        err(name, "logp برای بازیگر قطعی نیست")

    def entropy_and_grad(it, name, actor, obs):
        kind = ACTORS[rl_class(actor)]
        dist, raw, jac = actor_dist(it, name, actor, obs)
        if kind == "discrete":
            probs = dist
            ent = float(-np.sum(
                probs * np.log(np.maximum(probs, 1e-300))))
            layers = mlp_layers(actor.data[0][0]) \
                if is_mlp(actor.data[0][0]) else []
            if layers and layers[-1].data[0][0].get(
                    "Type") == "Softmax":
                grad = -(np.log(np.maximum(probs, 1e-300))
                         + 1.0) @ jac
            else:
                grad = -(probs * (np.log(
                    np.maximum(probs, 1e-300)) + 1.0)) @ jac \
                    + ent * (probs @ jac)
            return ent, grad
        if kind == "gaussian":
            mean, std = dist
            na = mean.size
            ent = float(np.sum(np.log(std)
                               + 0.5 * math.log(
                                   2 * math.pi * math.e)))
            sig = 1.0 / (1.0 + np.exp(-raw[na:]))
            draw = np.concatenate(
                [np.zeros(na), sig / std])
            return ent, draw @ jac
        return 0.0, np.zeros(jac.shape[1])

    # ---------- critic value / Q ----------
    def critic_table(critic):
        md = sdict(critic.data[0][0].get("Model"))
        table = md.get("Table")
        if isinstance(table, np.ndarray) and table.size:
            return np.asarray(table, dtype=float)
        return None

    def ensure_q_extra(critic):
        """Quadratic numeric-Q extra parameters, created on
        first use: [lin_s, lin_a, quad_s, quad_a, bias]."""
        d = critic.data[0][0]
        extra = d.get("RLParamsExtra")
        if isinstance(extra, np.ndarray) and extra.size:
            return np.asarray(extra, dtype=float).ravel()
        obs_spec = d["ObservationInfo"]
        act_spec = d.get("ActionInfo")
        ds = obs_dim_of(obs_spec)
        da = act_dim_of(act_spec) if act_spec is not None \
            else 0
        if rl_class(critic) == "rlVectorQValueFunction":
            n = da
        elif rl_class(critic) == "rlQValueFunction":
            n = 2 * ds + 2 * da + 1
        else:
            n = 0
        extra = np.zeros((n, 1))
        if n:
            if "RLParamsExtra" not in d:
                fields = list(critic.fields)
                # insert before RLClass
                pos = fields.index("RLClass") \
                    if "RLClass" in fields else len(fields)
                fields.insert(pos, "RLParamsExtra")
                critic.fields = fields
            d["RLParamsExtra"] = extra
        return extra.ravel()

    def state_index(name, spec, obs):
        els = finite_elements(spec)
        for i, e in enumerate(els):
            if e.size == obs.size and np.allclose(
                    e.ravel(), obs, atol=1e-12, rtol=0):
                return i
        err(name, "مشاهده در مجموعهٔ متناهی مشخصه نیست")

    def action_index(name, spec, action):
        els = finite_elements(spec)
        for i, e in enumerate(els):
            if e.size == action.size and np.allclose(
                    e.ravel(), action, atol=1e-12, rtol=0):
                return i
        err(name, "عمل در مجموعهٔ متناهی مشخصه نیست")

    def critic_value(it, name, critic, obs):
        """(V, grad wrt critic params) for rlValueFunction."""
        d = critic.data[0][0]
        table = critic_table(critic)
        if table is not None:
            spec = d["ObservationInfo"]
            grad = np.zeros(params_of(critic).size)
            if spec_kind(spec) == "finite":
                i = state_index(name, spec, obs)
                grad[i] = 1.0
                return float(table.ravel()[i]), grad
            w = table.ravel()
            if obs.size != w.size:
                err(name, "بُعد مشاهده با جدول منتقد "
                          "نمی‌خواند")
            grad[:w.size] = obs
            return float(w @ obs), grad
        x = normalize_obs(d, obs)
        out, jac = approx_forward(it, name, critic, x)
        return float(out[0]), jac[0]

    def critic_q(it, name, critic, obs, action):
        """(Q, grad wrt params, grad wrt action)."""
        d = critic.data[0][0]
        cls = rl_class(critic)
        table = critic_table(critic)
        if cls == "rlVectorQValueFunction":
            qvec, jac = critic_qvec(it, name, critic, obs)
            idx = action_index(name, d["ActionInfo"], action)
            return float(qvec[idx]), jac[idx], \
                np.zeros(action.size)
        if table is not None:
            obs_spec = d["ObservationInfo"]
            act_spec = d["ActionInfo"]
            if spec_kind(obs_spec) == "finite" and \
                    spec_kind(act_spec) == "finite":
                i = state_index(name, obs_spec, obs)
                j = action_index(name, act_spec, action)
                grad = np.zeros(params_of(critic).size)
                grad[i * table.shape[1] + j] = 1.0
                return float(table[i, j]), grad, \
                    np.zeros(action.size)
            extra = ensure_q_extra(critic)
            ds, da = obs.size, action.size
            lin_s = extra[:ds]
            lin_a = extra[ds:ds + da]
            quad_s = extra[ds + da:2 * ds + da]
            quad_a = extra[2 * ds + da:2 * ds + 2 * da]
            bias = extra[-1]
            w = table
            if w.shape != (ds, da):
                err(name, "شکل جدول Q با مشاهده و عمل "
                          "نمی‌خواند")
            q = float(obs @ w @ action + lin_s @ obs
                      + lin_a @ action
                      + quad_s @ (obs ** 2)
                      + quad_a @ (action ** 2) + bias)
            grad = np.zeros(params_of(critic).size)
            grad[:w.size] = np.outer(obs, action).ravel()
            base = w.size
            grad[base:base + ds] = obs
            grad[base + ds:base + ds + da] = action
            grad[base + ds + da:base + 2 * ds + da] = \
                obs ** 2
            grad[base + 2 * ds + da:
                 base + 2 * ds + 2 * da] = action ** 2
            grad[base + 2 * ds + 2 * da] = 1.0
            dqda = w.T @ obs + lin_a + 2 * quad_a * action
            return q, grad, dqda
        x = np.concatenate([normalize_obs(d, obs), action])
        out, jac = approx_forward(it, name, critic, x)
        # dQ/da by finite difference on the action block
        dqda = np.zeros(action.size)
        eps = 1e-6
        for k in range(action.size):
            xp = x.copy()
            xp[obs.size + k] += eps
            outp, _ = approx_forward(it, name, critic, xp)
            dqda[k] = (outp[0] - out[0]) / eps
        return float(out[0]), jac[0], dqda

    def critic_qvec(it, name, critic, obs):
        """(Q for every discrete action, Jacobian)."""
        d = critic.data[0][0]
        table = critic_table(critic)
        if table is not None:
            spec = d["ObservationInfo"]
            na = table.shape[1]
            jac = np.zeros((na, params_of(critic).size))
            if spec_kind(spec) == "finite":
                i = state_index(name, spec, obs)
                for j in range(na):
                    jac[j, i * na + j] = 1.0
                return table[i].copy(), jac
            extra = ensure_q_extra(critic)
            qvec = table.T @ obs + extra[:na]
            for j in range(na):
                block = np.zeros_like(table)
                block[:, j] = obs
                jac[j, :table.size] = block.ravel()
                jac[j, table.size + j] = 1.0
            return qvec, jac
        x = normalize_obs(d, obs)
        return approx_forward(it, name, critic, x)

    # ---------- options / agents (D1, D4, D6) ----------
    def boolify_info_save(opts):
        d = opts.data[0][0]
        info = d.get("InfoToSave")
        if is_struct(info):
            idict = info.data[0][0]
            for k, v in list(idict.items()):
                if isinstance(v, np.ndarray) and v.size == 1:
                    idict[k] = np.array(
                        [[bool(v.ravel()[0])]])
        return opts

    def options_ctor(cls):
        def fn(it, a):
            opts = call_orig(cls, it, a)
            d = opts.data[0][0]
            if cls == "rlSACAgentOptions":
                ent = d.get("EntropyWeightOptions")
                if is_struct(ent) and "OptimizerParameters" \
                        not in ent.data[0][0]:
                    ed = ent.data[0][0]
                    ed["OptimizerParameters"] = struct({
                        "Momentum": "Not applicable",
                        "Epsilon": one(1e-8),
                        "GradientDecayFactor": one(0.9),
                        "SquaredGradientDecayFactor":
                            one(0.999)})
                    ent.fields = list(ed.keys())
            return boolify_info_save(opts)
        return fn

    def agent_options_of(agent):
        return agent.data[0][0]["AgentOptions"]

    def opt_scalar(opts, field, default):
        v = sdict(opts).get(field)
        if isinstance(v, np.ndarray) and v.size == 1:
            return float(v.ravel()[0])
        return default

    def opt_text(opts, field, default):
        v = sdict(opts).get(field)
        return v if isinstance(v, str) else default

    def optimizer_sub(opts, field):
        sub = sdict(opts).get(field)
        if isinstance(sub, StructArray) and sub.size >= 1:
            return StructArray(sub.fields,
                               [[sub.data[0][0]]])
        return sub

    def optimizer_lr(opts, field, default=0.01):
        sub = optimizer_sub(opts, field)
        if is_struct(sub):
            return opt_scalar(sub, "LearnRate", default)
        return default

    def optimizer_clip(opts, field):
        sub = optimizer_sub(opts, field)
        if is_struct(sub):
            return opt_scalar(sub, "GradientThreshold",
                              np.inf)
        return np.inf

    def optimizer_l2(opts, field):
        sub = optimizer_sub(opts, field)
        if is_struct(sub):
            return opt_scalar(sub, "L2RegularizationFactor",
                              0.0)
        return 0.0

    def add_agent_fields(agent, cls):
        d = agent.data[0][0]
        if cls in OFFPOLICY and "ExperienceBuffer" not in d:
            obs_info = d["ObservationInfo"]
            act_info = d["ActionInfo"]
            length = int(opt_scalar(
                d["AgentOptions"], "ExperienceBufferLength",
                10000))
            buffer = call_orig(
                "rlReplayMemory", _current_it[0],
                [obs_info, act_info, one(length)])
            fields = list(agent.fields)
            pos = fields.index("RLActor") \
                if "RLActor" in fields else len(fields)
            fields.insert(pos, "ExperienceBuffer")
            agent.fields = fields
            d["ExperienceBuffer"] = buffer
        boolify_info_save(d["AgentOptions"])
        if cls == "rlSACAgent":
            ent = sdict(d["AgentOptions"]).get(
                "EntropyWeightOptions")
            if is_struct(ent):
                ed = ent.data[0][0]
                target = ed.get("TargetEntropy")
                if isinstance(target, np.ndarray) \
                        and target.size == 0:
                    act_info = d["ActionInfo"]
                    ed["TargetEntropy"] = one(
                        -act_dim_of(act_info))
                if "OptimizerParameters" not in ed:
                    ed["OptimizerParameters"] = struct({
                        "Momentum": "Not applicable",
                        "Epsilon": one(1e-8),
                        "GradientDecayFactor": one(0.9),
                        "SquaredGradientDecayFactor":
                            one(0.999)})
                    ent.fields = list(ed.keys())
        return agent

    _current_it = [None]

    def init_opts_of(a):
        for v in a:
            if rl_class(v) == "rlAgentInitializationOptions":
                return v
        return None

    def build_init_agent(it, cls, obs_info, act_info,
                         init_opts, options):
        """Agent with MLP actor/critic from initOpts (D4)."""
        name = cls
        idict = init_opts.data[0][0]
        hidden = int(opt_scalar(init_opts, "NumHiddenUnit",
                                256))
        use_rnn = bool(opt_scalar(init_opts, "UseRNN", 0))
        if use_rnn:
            if cls in ("rlPGAgent", "rlTRPOAgent"):
                err(name, "این عامل از شبکهٔ بازگشتی "
                          "پشتیبانی نمی‌کند (سند متلب)")
            err(name, "UseRNN و LSTM در این گام ساخته نشده "
                      "است (D4)")
        normalization = idict.get("Normalization", "none")
        if not isinstance(normalization, str):
            normalization = "none"
        akind = spec_kind(act_info)
        okind = spec_kind(obs_info)
        if okind is None or akind is None:
            err(name, "مشخصهٔ مشاهده و عمل RL است")
        actor_kind = AGENTS[cls][2][0]
        if cls == "rlSACAgent" and akind == "finite":
            actor_kind = "discrete"
        if actor_kind == "discrete" and akind != "finite":
            err(name, "این عامل عمل گسسته می‌خواهد")
        if actor_kind != "discrete" and akind != "numeric":
            err(name, "این عامل عمل پیوسته می‌خواهد")
        actor_cls = {"discrete":
                     "rlDiscreteCategoricalActor",
                     "gaussian":
                     "rlContinuousGaussianActor",
                     "deterministic":
                     "rlContinuousDeterministicActor"}[
                         actor_kind]
        na = act_dim_of(act_info)
        out_dim = 2 * na if actor_kind == "gaussian" else na
        actor = make_actor_obj(
            actor_cls, obs_info, act_info, "cpu",
            normalization=normalization,
            net_layers=default_mlp(
                obs_dim_of(obs_info), hidden, out_dim))
        critic_kind = AGENTS[cls][1]
        if critic_kind == "value":
            critic = make_critic_obj(
                "rlValueFunction", obs_info,
                net_layers=default_mlp(
                    obs_dim_of(obs_info), hidden, 1))
            critics = [critic]
        elif akind == "finite":
            critic = make_critic_obj(
                "rlVectorQValueFunction", obs_info, act_info,
                net_layers=default_mlp(
                    obs_dim_of(obs_info), hidden, na))
            critics = [critic, copy.deepcopy(critic)] \
                if cls in TWIN else [critic]
        else:
            critic = make_critic_obj(
                "rlQValueFunction", obs_info, act_info,
                net_layers=default_mlp(
                    obs_dim_of(obs_info) + na, hidden, 1))
            critics = [critic, copy.deepcopy(critic)] \
                if cls in TWIN else [critic]
        if options is None:
            options = call_orig(AGENTS[cls][0], it, [])
        d = {"AgentOptions": options,
             "UseExplorationPolicy": one(0),
             "SampleTime": one(opt_scalar(
                 options, "SampleTime", 1)),
             "ObservationInfo": obs_info,
             "ActionInfo": act_info}
        if cls in OFFPOLICY:
            d["ExperienceBuffer"] = call_orig(
                "rlReplayMemory", it,
                [obs_info, act_info,
                 one(int(opt_scalar(
                     options, "ExperienceBufferLength",
                     10000)))])
        d["RLActor"] = actor
        d["RLCritic"] = twin_struct(critics)
        d["RLClass"] = cls
        return add_agent_fields(struct(d), cls)

    def agent_ctor(cls):
        def fn(it, a):
            name = cls
            _current_it[0] = it
            init_opts = init_opts_of(a)
            # PG actor-only form (documented, D1/D2)
            if cls == "rlPGAgent" and len(a) >= 1 \
                    and is_actor(a[0]) and (
                        len(a) == 1
                        or rl_class(a[1])
                        == "rlPGAgentOptions"):
                actor = a[0]
                if len(a) == 2:
                    options = a[1]
                else:
                    options = call_orig(
                        "rlPGAgentOptions", it, [])
                    od = options.data[0][0]
                    if "UseBaseline" in od:
                        od["UseBaseline"] = np.array([[False]])
                d = {"AgentOptions": options,
                     "UseExplorationPolicy": one(0),
                     "SampleTime": one(opt_scalar(
                         options, "SampleTime", 1)),
                     "ObservationInfo":
                         actor.data[0][0]["ObservationInfo"],
                     "ActionInfo":
                         actor.data[0][0]["ActionInfo"],
                     "RLActor": actor,
                     "RLCritic": np.zeros((0, 0)),
                     "RLClass": cls}
                return add_agent_fields(struct(d), cls)
            if init_opts is not None:
                specs = [v for v in a
                         if spec_kind(v) is not None]
                options = None
                for v in a:
                    if rl_class(v) == AGENTS[cls][0]:
                        options = v
                if len(specs) == 2:
                    return build_init_agent(
                        it, cls, specs[0], specs[1],
                        init_opts, options)
                err(name, "initOpts با فرم مشخصه‌ای عامل "
                          "است")
            agent = call_orig(name, it, a)
            return add_agent_fields(agent, cls)
        return fn

    # ---------- predefined environments (D5) ----------
    def predefined_env(it, a):
        name = "rlPredefinedEnv"
        if len(a) != 1:
            err(name, "rlPredefinedEnv(name)")
        env_name = text_arg(name, a[0], "name")
        if env_name in ("WaterFallGridWorld-Deterministic",
                        "WaterFallGridWorld-Stochastic",
                        "SimplePendulumWithImage-Discrete",
                        "SimplePendulumWithImage-Continuous",
                        "SimplePendulumModel-Discrete",
                        "SimplePendulumModel-Continuous",
                        "CartPoleSimscapeModel-Discrete",
                        "CartPoleSimscapeModel-Continuous"):
            err(name, f"محیط {env_name} در این گام نیست: "
                      "شدت آبشار هر ستون در شکل سند است و "
                      "محیط سیمولینک/تصویری مدل دولایهٔ "
                      "مشاهده می‌خواهد (D5)")
        if env_name == "DoubleIntegrator-Discrete":
            obs_info = call_orig(
                "rlNumericSpec", it,
                [np.array([[2.0], [1.0]])])
            act_info = call_orig(
                "rlFiniteSetSpec", it,
                [np.array([[-2.0, 0.0, 2.0]])])
            d = {"ObservationInfo": obs_info,
                 "ActionInfo": act_info,
                 "Gain": one(1), "Ts": one(0.1),
                 "MaxDistance": one(5),
                 "GoalThreshold": one(0.01),
                 "Q": np.array([[10.0, 0.0], [0.0, 1.0]]),
                 "R": one(0.01), "MaxForce": one(2),
                 "State": np.zeros((2, 1)),
                 "RLClass": "DoubleIntegratorDiscreteAction"}
            return struct(d)
        env = call_orig(name, it, a)
        d = env.data[0][0]
        cls = rl_class(env)
        if cls and cls.startswith("DoubleIntegrator"):
            d["Q"] = np.array([[10.0, 0.0], [0.0, 1.0]])
        if env_name == "BasicGridWorld":
            model = d.get("Model")
            if is_struct(model):
                apply_obstacles(
                    model,
                    ["[3,3]", "[3,4]", "[3,5]", "[4,3]"])
                apply_terminals(model, ["[5,5]"])
        return env

    # ---------- MDP model helpers (D7) ----------
    def model_names(model, field):
        v = model.data[0][0].get(field)
        if isinstance(v, StringArray):
            return [str(x) for row in v.data for x in row]
        if isinstance(v, CellArray):
            return [text_of(c) for row in v.data for c in row]
        if isinstance(v, str):
            return [v]
        return []

    def name_index(names, wanted):
        for i, n in enumerate(names):
            if n == wanted:
                return i
        return None

    def string_col(names):
        return StringArray([[n] for n in names])

    def validate_transitions(name, model, trans):
        d = model.data[0][0]
        states = model_names(model, "States")
        actions = model_names(model, "Actions")
        ns, na = len(states), len(actions)
        t = np.asarray(trans, dtype=float)
        if t.ndim == 2:
            t = t[:, :, None]
        if t.shape != (ns, ns, na):
            err(name, f"T باید {ns}x{ns}x{na} باشد")
        if not np.all(np.isfinite(t)) or np.any(t < 0):
            err(name, "احتمال گذار نامنفی و متناهی است")
        tol = opt_scalar(model, "ProbabilityTolerance",
                         8.8818e-16)
        tol = max(tol, 1e-12)
        sums = t.sum(axis=1)
        bad = (np.abs(sums) > tol) & (np.abs(sums - 1) > tol)
        if np.any(bad):
            err(name, "جمع هر سطر T(:,:,a) صفر یا یک است "
                      "(سند createGridWorld)")
        return t

    def apply_obstacles(model, obstacle_names):
        d = model.data[0][0]
        states = model_names(model, "States")
        actions = model_names(model, "Actions")
        idx = []
        for n in obstacle_names:
            i = name_index(states, n)
            if i is None:
                err("ObstacleStates",
                    f"حالت {n} در States نیست")
            idx.append(i)
        trans = np.asarray(as_array(d["T"]), dtype=float)
        if trans.ndim == 2:
            trans = trans[:, :, None]
        trans = trans.copy()
        for i in range(len(states)):
            for a in range(len(actions)):
                moved = sum(trans[i, j, a] for j in idx)
                if moved:
                    for j in idx:
                        trans[i, j, a] = 0.0
                    trans[i, i, a] += moved
        d["T"] = trans
        if "ObstacleStates" not in d:
            fields = list(model.fields)
            pos = fields.index("RLClass") \
                if "RLClass" in fields else len(fields)
            fields.insert(pos, "ObstacleStates")
            model.fields = fields
        d["ObstacleStates"] = string_col(obstacle_names)
        return model

    def apply_terminals(model, terminal_names):
        d = model.data[0][0]
        states = model_names(model, "States")
        idx = []
        for n in terminal_names:
            i = name_index(states, n)
            if i is None:
                err("TerminalStates",
                    f"حالت {n} در States نیست")
            idx.append(i)
        trans = np.asarray(as_array(d["T"]), dtype=float)
        if trans.ndim == 2:
            trans = trans[:, :, None]
        trans = trans.copy()
        reward = np.asarray(as_array(d["R"]), dtype=float)
        if reward.ndim == 2:
            reward = reward[:, :, None]
        reward = reward.copy()
        for i in idx:
            trans[i, :, :] = 0.0
            reward[i, :, :] = 0.0
        d["T"] = trans
        d["R"] = reward
        if "TerminalStates" not in d:
            fields = list(model.fields)
            pos = fields.index("RLClass") \
                if "RLClass" in fields else len(fields)
            fields.insert(pos, "TerminalStates")
            model.fields = fields
        d["TerminalStates"] = string_col(terminal_names)
        return model

    _prev_assign = getattr(_mr, "_HANDLE_STRUCT_ASSIGN_HOOK",
                           None)

    def assign_hook(obj, field, value):
        if is_struct(obj) and rl_class(obj) in (
                "rl.env.GridWorld", "rl.env.GenericMDP"):
            d = obj.data[0][0]
            if field == "T":
                d["T"] = validate_transitions(
                    "T", obj, num_mat("T", value, "T")
                    if not isinstance(value, np.ndarray)
                    else value)
                return obj
            if field == "R":
                reward = np.asarray(as_array(value),
                                    dtype=float)
                trans = np.asarray(as_array(d["T"]),
                                   dtype=float)
                if reward.ndim == 2:
                    reward = reward[:, :, None]
                if reward.shape != trans.shape:
                    err("R", "R هم‌شکل T است")
                d["R"] = reward
                return obj
            if field == "ObstacleStates":
                names = []
                if isinstance(value, StringArray):
                    names = [str(x) for row in value.data
                             for x in row]
                elif isinstance(value, CellArray):
                    names = [text_of(c) for row in value.data
                             for c in row]
                elif text_of(value) is not None:
                    names = [text_of(value)]
                else:
                    err("ObstacleStates",
                        "ObstacleStates رشته‌آرایه است")
                return apply_obstacles(obj, names)
            if field == "TerminalStates":
                names = []
                if isinstance(value, StringArray):
                    names = [str(x) for row in value.data
                             for x in row]
                elif isinstance(value, CellArray):
                    names = [text_of(c) for row in value.data
                             for c in row]
                elif text_of(value) is not None:
                    names = [text_of(value)]
                else:
                    err("TerminalStates",
                        "TerminalStates رشته‌آرایه است")
                return apply_terminals(obj, names)
            if field == "CurrentState":
                wanted = text_of(value)
                if wanted is None or name_index(
                        model_names(obj, "States"),
                        wanted) is None:
                    err("CurrentState",
                        "CurrentState یکی از States است")
                d["CurrentState"] = wanted
                return obj
            if field in ("GridSize", "States", "Actions") \
                    and rl_class(obj) == "rl.env.GridWorld":
                err(field, f"{field} در GridWorld "
                           "خواندنی‌تنهاست (سند)")
        if _prev_assign is not None:
            return _prev_assign(obj, field, value)
        return None

    _mr._HANDLE_STRUCT_ASSIGN_HOOK = assign_hook

    def model_index_fn(field, label):
        def fn(it, a):
            name = label
            if len(a) != 2:
                err(name, f"{label}(model,name)")
            model = a[0]
            if rl_class(model) not in (
                    "rl.env.GridWorld",
                    "rl.env.GenericMDP"):
                err(name, "model مدل MDP است")
            names = model_names(model, field)
            wanted = text_of(a[1])
            if wanted is None:
                err(name, "نام رشته است")
            i = name_index(names, wanted)
            if i is None:
                err(name, f"{wanted} در {field} نیست")
            return one(i + 1)
        return fn

    def model_name_fn(field, label):
        def fn(it, a):
            name = label
            if len(a) != 2:
                err(name, f"{label}(model,index)")
            model = a[0]
            if rl_class(model) not in (
                    "rl.env.GridWorld",
                    "rl.env.GenericMDP"):
                err(name, "model مدل MDP است")
            names = model_names(model, field)
            i = int(scalar(name, a[1], "index"))
            if i < 1 or i > len(names):
                err(name, "index بیرون بازه است")
            return StringArray([[names[i - 1]]])
        return fn

    # ---------- environment dynamics (D8) ----------
    ENV_CLASSES = ("rlMDPEnv", "CartPoleDiscreteAction",
                   "CartPoleContinuousAction",
                   "DoubleIntegratorContinuousAction",
                   "DoubleIntegratorDiscreteAction",
                   "rlFunctionEnv")

    def env_kind(env):
        cls = rl_class(env)
        if cls == "rlMDPEnv":
            return "mdp"
        if cls and cls.startswith("CartPole"):
            return "cartpole"
        if cls and cls.startswith("DoubleIntegrator"):
            return "doubleintegrator"
        if cls == "rlFunctionEnv":
            return "function"
        return None

    def env_reset(it, env):
        kind = env_kind(env)
        d = env.data[0][0]
        if kind == "mdp":
            model = d["Model"]
            states = model_names(model, "States")
            reset_fcn = d.get("ResetFcn")
            idx = None
            if reset_fcn is not None and not (
                    isinstance(reset_fcn, np.ndarray)
                    and reset_fcn.size == 0):
                if isinstance(reset_fcn, str):
                    out = it.call_named(reset_fcn, [], 1)
                else:
                    out = it.call_handle(reset_fcn, [], 1)
                wanted = text_of(out)
                if wanted is not None:
                    idx = name_index(states, wanted)
                    if idx is None:
                        err("reset", "ResetFcn حالت نامعتبر "
                                     "برگرداند")
                else:
                    idx = int(scalar("reset", out,
                                     "ResetFcn")) - 1
                    if idx < 0 or idx >= len(states):
                        err("reset", "ResetFcn شاخص نامعتبر "
                                     "برگرداند")
            if idx is None:
                initial = d.get("RLInitialState")
                if isinstance(initial, str):
                    idx = name_index(states, initial)
                if idx is None:
                    current = model.data[0][0].get(
                        "CurrentState")
                    idx = name_index(states, current) \
                        if isinstance(current, str) else None
                    if idx is None:
                        idx = 0
                    if "RLInitialState" not in d:
                        fields = list(env.fields)
                        pos = fields.index("RLClass") \
                            if "RLClass" in fields \
                            else len(fields)
                        fields.insert(pos, "RLInitialState")
                        env.fields = fields
                    d["RLInitialState"] = states[idx]
            model.data[0][0]["CurrentState"] = states[idx]
            return one(idx + 1)
        if kind == "cartpole":
            theta = 2 * 0.05 * np.random.rand() - 0.05
            state = np.array([[0.0], [0.0], [theta], [0.0]])
            d["State"] = state
            return state.copy()
        if kind == "doubleintegrator":
            x0 = -4.0 + 8.0 * np.random.rand()
            state = np.array([[x0], [0.0]])
            d["State"] = state
            return state.copy()
        if kind == "function":
            reset_fcn = d["ResetFcn"]
            if isinstance(reset_fcn, str):
                out = it.call_named(reset_fcn, [], 2)
            else:
                out = it.call_handle(reset_fcn, [], 2)
            obs, env_data = out if isinstance(out, tuple) \
                else (out, np.zeros((0, 0)))
            d["EnvData"] = env_data
            return obs
        err("reset", "محیط RL شناخته‌شده نیست")

    def env_step(it, env, action):
        """(nextObs, reward, isDone, info) with numeric obs
        matrix / scalar reward / bool done."""
        kind = env_kind(env)
        d = env.data[0][0]
        if kind == "mdp":
            model = d["Model"]
            md = model.data[0][0]
            states = model_names(model, "States")
            actions = model_names(model, "Actions")
            current = name_index(states,
                                 md.get("CurrentState"))
            if current is None:
                current = 0
            wanted = text_of(action)
            if wanted is not None:
                a_idx = name_index(actions, wanted)
                if a_idx is None:
                    err("step", "عمل در Actions مدل نیست")
            else:
                a_vec = action_vec("step", action)
                a_idx = int(round(a_vec[0])) - 1
                if a_idx < 0 or a_idx >= len(actions):
                    err("step", "شاخص عمل بیرون بازه است")
            trans = np.asarray(as_array(md["T"]), dtype=float)
            if trans.ndim == 2:
                trans = trans[:, :, None]
            reward_m = np.asarray(as_array(md["R"]),
                                  dtype=float)
            if reward_m.ndim == 2:
                reward_m = reward_m[:, :, None]
            row = trans[current, :, a_idx]
            total = row.sum()
            if total <= 0:
                nxt = current
                reward = 0.0
                done = True
            else:
                nxt = int(np.random.choice(
                    len(states), p=row / total))
                reward = float(reward_m[current, nxt, a_idx])
                terminals = model_names(model,
                                        "TerminalStates")
                done = states[nxt] in terminals
            md["CurrentState"] = states[nxt]
            return one(nxt + 1), reward, done, \
                struct({"CurrentState": states[nxt]})
        if kind == "cartpole":
            state = np.asarray(as_array(d["State"]),
                               dtype=float).ravel()
            force = float(action_vec("step", action)[0])
            max_force = opt_scalar(env, "MaxForce", 10)
            force = float(np.clip(force, -max_force,
                                  max_force))
            gravity = opt_scalar(env, "Gravity", 9.8)
            mass_cart = opt_scalar(env, "MassCart", 1)
            mass_pole = opt_scalar(env, "MassPole", 0.1)
            half_len = opt_scalar(env, "Length", 0.5)
            ts = opt_scalar(env, "Ts", 0.02)
            x, xdot, theta, thetadot = state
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
            nxt = state + ts * np.array(
                [xdot, x_ddot, thetadot, theta_ddot])
            d["State"] = nxt.reshape(-1, 1)
            done = abs(nxt[0]) > opt_scalar(
                env, "XThreshold", 2.4) or abs(nxt[2]) \
                > opt_scalar(env, "ThetaThresholdRadians",
                             0.2094)
            reward = opt_scalar(env, "PenaltyForFalling", -5) \
                if done else opt_scalar(
                    env, "RewardForNotFalling", 1)
            return nxt.reshape(-1, 1), float(reward), \
                bool(done), struct({})
        if kind == "doubleintegrator":
            state = np.asarray(as_array(d["State"]),
                               dtype=float).ravel()
            force = float(action_vec("step", action)[0])
            max_force = opt_scalar(env, "MaxForce", np.inf)
            if np.isfinite(max_force):
                force = float(np.clip(force, -max_force,
                                      max_force))
            gain = opt_scalar(env, "Gain", 1)
            ts = opt_scalar(env, "Ts", 0.1)
            vel = state[1] + ts * gain * force
            pos = state[0] + ts * vel
            nxt = np.array([pos, vel])
            d["State"] = nxt.reshape(-1, 1)
            q = np.asarray(as_array(d.get(
                "Q", np.array([[10.0, 0.0],
                               [0.0, 1.0]]))), dtype=float)
            r = opt_scalar(env, "R", 0.01)
            reward = -ts * float(nxt @ q @ nxt
                                 + r * force ** 2)
            done = abs(pos) > opt_scalar(
                env, "MaxDistance", 5) or np.linalg.norm(
                    nxt) < opt_scalar(env, "GoalThreshold",
                                      0.01)
            return nxt.reshape(-1, 1), reward, bool(done), \
                struct({})
        if kind == "function":
            step_fcn = d["StepFcn"]
            env_data = d.get("EnvData", np.zeros((0, 0)))
            if isinstance(step_fcn, str):
                out = it.call_named(
                    step_fcn, [action, env_data], 4)
            else:
                out = it.call_handle(
                    step_fcn, [action, env_data], 4)
            obs, reward, done, env_data = out
            d["EnvData"] = env_data
            return obs, float(scalar("step", reward,
                                     "Reward")), \
                bool(scalar("step", done, "IsDone")), \
                struct({})
        err("step", "محیط RL شناخته‌شده نیست")

    def b_reset(it, a):
        name = "reset"
        if a and env_kind(a[0]) is not None:
            if len(a) != 1:
                err(name, "reset(env)")
            return env_reset(it, a[0])
        if a and is_new_agent(a[0]):
            agent = a[0]
            d = agent.data[0][0]
            buffer = d.get("ExperienceBuffer")
            if is_struct(buffer):
                bd = buffer.data[0][0]
                bd["Experiences"] = CellArray([[]])
                bd["Length"] = one(0)
            d.pop("RLNoiseState", None)
            actor = d.get("RLActor")
            if is_actor(actor):
                actor.data[0][0]["State"] = CellArray([[]])
            for critic in critic_list(d.get("RLCritic")):
                if "State" in critic.data[0][0]:
                    critic.data[0][0]["State"] = \
                        CellArray([[]])
            return agent
        if a and rl_class(a[0]) == "rlReplayMemory":
            bd = a[0].data[0][0]
            bd["Experiences"] = CellArray([[]])
            bd["Length"] = one(0)
            return a[0]
        return call_orig(name, it, a, nout=nout_of(it))

    def b_step(it, a):
        name = "step"
        if a and env_kind(a[0]) is not None:
            if len(a) != 2:
                err(name, "step(env,action)")
            obs, reward, done, info = env_step(it, a[0], a[1])
            outs = [obs, one(reward),
                    np.array([[bool(done)]]), info]
            return multi_out(it, outs[:max(nout_of(it), 1)])
        return call_orig(name, it, a, nout=nout_of(it))

    # ---------- actor/critic accessors (D1) ----------
    def b_get_actor(it, a):
        if a and is_new_agent(a[0]):
            return a[0].data[0][0]["RLActor"]
        return call_orig("getActor", it, a)

    def b_set_actor(it, a):
        if a and is_new_agent(a[0]):
            if len(a) != 2 or not is_actor(a[1]):
                err("setActor", "setActor(agent,actor)")
            cls = rl_class(a[0])
            kind = ACTORS[rl_class(a[1])]
            if kind not in AGENTS[cls][2]:
                err("setActor", "گونهٔ بازیگر با عامل "
                                "نمی‌خواند")
            d = a[0].data[0][0]
            d["RLActor"] = a[1]
            d["ObservationInfo"] = \
                a[1].data[0][0]["ObservationInfo"]
            d["ActionInfo"] = a[1].data[0][0]["ActionInfo"]
            return a[0]
        return call_orig("setActor", it, a)

    def b_get_critic(it, a):
        if a and is_new_agent(a[0]):
            return a[0].data[0][0].get(
                "RLCritic", np.zeros((0, 0)))
        return call_orig("getCritic", it, a)

    def b_set_critic(it, a):
        name = "setCritic"
        if a and is_new_agent(a[0]):
            if len(a) != 2:
                err(name, "setCritic(agent,critic)")
            cls = rl_class(a[0])
            critics = critic_list(a[1])
            if not critics:
                err(name, "critic منتقد RL است")
            want = AGENTS[cls][1]
            for critic in critics:
                ccls = rl_class(critic)
                if want == "value" and \
                        ccls != "rlValueFunction":
                    err(name, "این عامل rlValueFunction "
                              "می‌خواهد")
                if want == "q" and ccls not in (
                        "rlQValueFunction",
                        "rlVectorQValueFunction"):
                    err(name, "این عامل منتقد Q می‌خواهد")
            if cls in TWIN and len(critics) == 1:
                critics = [critics[0],
                           copy.deepcopy(critics[0])]
            if cls in TWIN and len(critics) != 2:
                err(name, "این عامل دو منتقد دوقلو می‌خواهد")
            if cls not in TWIN and len(critics) != 1:
                err(name, "این عامل یک منتقد می‌خواهد")
            d = a[0].data[0][0]
            d["RLCritic"] = twin_struct(critics)
            return a[0]
        return call_orig(name, it, a)

    def b_get_learnable(it, a):
        name = "getLearnableParameters"
        if len(a) != 1:
            err(name, f"{name}(fcnAppx)")
        obj = a[0]
        if is_actor(obj) or is_critic(obj):
            sync_learnables(obj)
            return obj.data[0][0]["Learnables"]
        if is_new_agent(obj):
            actor = obj.data[0][0]["RLActor"]
            critics = critic_list(
                obj.data[0][0].get("RLCritic"))
            d = {"Actor": b_get_learnable(it, [actor])}
            if critics:
                d["Critic"] = CellArray(
                    [[b_get_learnable(it, [c])]
                     for c in critics])
            return struct(d)
        err(name, "ورودی بازیگر یا منتقد یا عامل RL است")

    def b_set_learnable(it, a):
        name = "setLearnableParameters"
        if len(a) != 2:
            err(name, f"{name}(fcnAppx,params)")
        obj, params = a
        if is_actor(obj) or is_critic(obj):
            mats = cell_mats(name, params)
            theta = np.concatenate([m.ravel()
                                    for m in mats]) \
                if mats else np.zeros(0)
            current = param_mats(obj)
            # tabular critic extra params are not in
            # Learnables; keep them when only the table
            # is supplied
            if theta.size < params_of(obj).size and \
                    len(mats) == len(current) - 1:
                theta = np.concatenate(
                    [theta, params_of(obj)[theta.size:]])
            return set_params(obj, theta)
        if is_new_agent(obj):
            d = obj.data[0][0]
            if is_struct(params):
                pd = params.data[0][0]
                if "Actor" in pd:
                    b_set_learnable(
                        it, [d["RLActor"], pd["Actor"]])
                if "Critic" in pd:
                    critics = critic_list(d.get("RLCritic"))
                    cells = [c for row in
                             pd["Critic"].data for c in row] \
                        if isinstance(pd["Critic"],
                                      CellArray) else \
                        [pd["Critic"]]
                    for critic, cell in zip(critics, cells):
                        b_set_learnable(it, [critic, cell])
                return obj
            err(name, "پارامترهای عامل ساختار Actor/Critic "
                      "است (شکل مستند آن وارسی نشده)")
        err(name, "ورودی بازیگر یا منتقد یا عامل RL است")

    def b_get_model(it, a):
        name = "getModel"
        if a and (is_actor(a[0]) or is_critic(a[0])):
            obj = a[0]
            d = obj.data[0][0]
            if is_mlp(d):
                layers = mlp_layers(obj.data[0][0])
                fields = []
                for layer in layers:
                    for f in layer.fields:
                        if f not in fields:
                            fields.append(f)
                rows = []
                for layer in layers:
                    ld = dict(layer.data[0][0])
                    for f in fields:
                        ld.setdefault(f, np.zeros((0, 0)))
                    rows.append([ld])
                return StructArray(fields, rows)
            if "RLWeights" in d and isinstance(
                    d.get("RLBasisFcn"), np.ndarray) \
                    and d["RLBasisFcn"].size == 0:
                return np.asarray(as_array(d["RLWeights"]),
                                  dtype=float)
            if "RLWeights" in d:
                return CellArray([[d["RLBasisFcn"],
                                   np.asarray(
                                       as_array(
                                           d["RLWeights"]),
                                       dtype=float)]])
            model = d.get("Model")
            if is_struct(model):
                return model
            err(name, "مدل این تقریب‌زن نیست")
        return call_orig(name, it, a)

    def b_set_model(it, a):
        name = "setModel"
        if len(a) != 2:
            err(name, "setModel(fcnAppx,model)")
        obj, model = a
        if is_actor(obj):
            cls = rl_class(obj)
            d = obj.data[0][0]
            fresh = actor_ctor(cls)(
                it, [model, d["ObservationInfo"],
                     d["ActionInfo"]])
            d.clear()
            d.update(fresh.data[0][0])
            obj.fields = list(fresh.fields)
            return obj
        if is_critic(obj):
            cls = rl_class(obj)
            d = obj.data[0][0]
            args = [model, d["ObservationInfo"]]
            if cls != "rlValueFunction":
                args.append(d["ActionInfo"])
            fresh = critic_ctor(cls)(it, args)
            d.clear()
            d.update(fresh.data[0][0])
            obj.fields = list(fresh.fields)
            return obj
        err(name, "ورودی بازیگر یا منتقد RL است")

    def b_evaluate(it, a):
        name = "evaluate"
        if a and is_actor(a[0]):
            if len(a) != 2:
                err(name, "evaluate(actor,{observation})")
            obs = obs_vec(name, a[1])
            kind = ACTORS[rl_class(a[0])]
            dist, _raw, _jac = actor_dist(it, name, a[0], obs)
            if kind == "discrete":
                return CellArray([[dist.reshape(-1, 1)]])
            if kind == "deterministic":
                return CellArray([[dist.reshape(-1, 1)]])
            mean, std = dist
            return CellArray([[mean.reshape(-1, 1),
                               std.reshape(-1, 1)]])
        return call_orig(name, it, a, nout=nout_of(it))

    def b_get_value(it, a):
        name = "getValue"
        if a and is_critic(a[0]) and critic_table(a[0]) \
                is not None and spec_kind(
                    a[0].data[0][0]["ObservationInfo"]) \
                == "finite":
            # tabular finite-spec form keeps the numeric
            # return of the original implementation
            return call_orig(name, it, a, nout=nout_of(it))
        if a and is_critic(a[0]):
            critic = a[0]
            if rl_class(critic) == "rlValueFunction":
                if len(a) != 2:
                    err(name, "getValue(critic,{observation})")
                obs = obs_vec(name, a[1])
                value, _grad = critic_value(
                    it, name, critic, obs)
                return CellArray([[one(value)]])
            if len(a) != 3:
                err(name, "getValue(critic,{observation},"
                          "{action})")
            obs = obs_vec(name, a[1])
            action = action_vec(name, a[2])
            value, _grad, _dqda = critic_q(
                it, name, critic, obs, action)
            return CellArray([[one(value)]])
        return call_orig(name, it, a, nout=nout_of(it))

    def b_get_max_q(it, a):
        name = "getMaxQValue"
        if a and is_critic(a[0]) and rl_class(a[0]) == \
                "rlVectorQValueFunction" and not (
                    critic_table(a[0]) is not None
                    and spec_kind(a[0].data[0][0][
                        "ObservationInfo"]) == "finite"):
            if len(a) != 2:
                err(name, "getMaxQValue(critic,"
                          "{observation})")
            obs = obs_vec(name, a[1])
            qvec, _jac = critic_qvec(it, name, a[0], obs)
            idx = int(np.argmax(qvec))
            els = finite_elements(
                a[0].data[0][0]["ActionInfo"])
            outs = [one(qvec[idx]), els[idx]]
            return multi_out(it, outs[:max(nout_of(it), 1)])
        return call_orig(name, it, a, nout=nout_of(it))

    def exploration_action(it, name, agent, actor, obs):
        cls = rl_class(agent)
        kind = ACTORS[rl_class(actor)]
        if kind in ("discrete", "gaussian"):
            return sample_action(it, name, actor, obs)
        action, _idx = greedy_action(it, name, actor, obs)
        opts = agent_options_of(agent)
        d = agent.data[0][0]
        if cls == "rlDDPGAgent":
            noise = sdict(opts).get("ExplorationModel")
            nd = sdict(noise) if is_struct(noise) else {}
            variance = float(np.asarray(as_array(
                nd.get("Variance", one(0.4))),
                dtype=float).ravel()[0]) \
                if isinstance(nd.get("Variance"),
                              np.ndarray) else 0.4
            decay = float(np.asarray(as_array(
                nd.get("VarianceDecayRate", one(1e-5))),
                dtype=float).ravel()[0]) \
                if isinstance(nd.get("VarianceDecayRate"),
                              np.ndarray) else 1e-5
            state = d.get("RLNoiseState")
            if not isinstance(state, np.ndarray) \
                    or state.size != action.size:
                state = np.zeros(action.size)
            state = state + 0.15 * (0.0 - state) \
                + math.sqrt(max(variance, 0.0)) \
                * np.random.randn(action.size)
            d["RLNoiseState"] = state
            return clip_action(actor, action + state), None
        # TD3 gaussian exploration noise
        noise = sdict(opts).get("ExplorationModel")
        nd = sdict(noise) if is_struct(noise) else {}
        std = float(np.asarray(as_array(
            nd.get("StandardDeviation", one(0.1))),
            dtype=float).ravel()[0]) \
            if isinstance(nd.get("StandardDeviation"),
                          np.ndarray) else 0.1
        return clip_action(
            actor, action + std * np.random.randn(
                action.size)), None

    def b_get_action(it, a):
        name = "getAction"
        if a and is_actor(a[0]):
            if len(a) != 2:
                err(name, "getAction(actor,{observation})")
            obs = obs_vec(name, a[1])
            action, _idx = sample_action(it, name, a[0], obs)
            return CellArray([[action.reshape(-1, 1)]])
        if a and is_new_agent(a[0]):
            if len(a) != 2:
                err(name, "getAction(agent,{observation})")
            agent = a[0]
            actor = agent.data[0][0]["RLActor"]
            obs = obs_vec(name, a[1])
            use_explore = opt_scalar(
                agent, "UseExplorationPolicy", 0)
            if use_explore:
                action, _idx = exploration_action(
                    it, name, agent, actor, obs)
            else:
                action, _idx = greedy_action(
                    it, name, actor, obs)
            return CellArray([[action.reshape(-1, 1)]])
        return call_orig(name, it, a, nout=nout_of(it))

    def b_isobject(it, a):
        if a and (is_new_agent(a[0]) or is_actor(a[0])
                  or is_critic(a[0])
                  or env_kind(a[0]) is not None
                  or rl_class(a[0]) in (
                      "rlReplayMemory",
                      "rlAgentInitializationOptions",
                      "rl.env.GridWorld",
                      "rl.env.GenericMDP")
                  or (rl_class(a[0]) or "").endswith(
                      "AgentOptions")):
            return np.array([[True]])
        return call_orig("isobject", it, a, nout=nout_of(it))

    SUPERCLASSES = {
        "rlDiscreteCategoricalActor":
            ("rlStochasticActor", "rlFunctionApproximator"),
        "rlContinuousGaussianActor":
            ("rlStochasticActor", "rlFunctionApproximator"),
        "rlContinuousDeterministicActor":
            ("rlDeterministicActor",
             "rlFunctionApproximator"),
        "rlValueFunction": ("rlFunctionApproximator",),
        "rlQValueFunction": ("rlFunctionApproximator",),
        "rlVectorQValueFunction":
            ("rlFunctionApproximator",),
    }

    def b_isa(it, a):
        if len(a) == 2 and (is_new_agent(a[0])
                            or is_actor(a[0])
                            or is_critic(a[0])):
            cls = rl_class(a[0])
            wanted = text_of(a[1])
            if wanted is None:
                return call_orig("isa", it, a,
                                 nout=nout_of(it))
            supers = SUPERCLASSES.get(cls, ())
            if cls in AGENTS:
                supers = ("rlAgent",)
            return np.array(
                [[wanted == cls or wanted in supers]])
        return call_orig("isa", it, a, nout=nout_of(it))

    # ---------- training (D2) ----------
    def clip_grad(grad, threshold):
        norm = np.linalg.norm(grad)
        if np.isfinite(threshold) and norm > threshold \
                and norm > 0:
            return grad * (threshold / norm)
        return grad

    def apply_grad(obj, grad, lr, threshold, l2=0.0):
        theta = params_of(obj)
        if theta.size == 0 or lr == 0:
            return
        g = clip_grad(np.asarray(grad, dtype=float),
                      threshold)
        if l2:
            g = g + l2 * theta
        set_params(obj, theta - lr * g)

    def agent_action(it, agent, obs, explore):
        actor = agent.data[0][0]["RLActor"]
        if explore:
            return exploration_action(
                it, "train", agent, actor, obs)
        return greedy_action(it, "train", actor, obs)

    def collect_episode(it, env, agent, max_steps,
                        explore=True):
        obs = obs_vec("train", env_reset(it, env))
        transitions = []
        total = 0.0
        for _step in range(max_steps):
            action, idx = agent_action(it, agent, obs,
                                       explore)
            actor = agent.data[0][0]["RLActor"]
            kind = ACTORS[rl_class(actor)]
            if env_kind(env) == "mdp":
                env_action = one(idx + 1) if idx is not None \
                    else one(action[0])
            elif kind == "discrete":
                env_action = action.reshape(-1, 1)
            else:
                env_action = action.reshape(-1, 1)
            next_obs_raw, reward, done, _info = env_step(
                it, env, env_action)
            next_obs = obs_vec("train", next_obs_raw)
            logp = None
            if kind in ("discrete", "gaussian"):
                logp, _g = logp_and_grad(
                    it, "train", actor, obs, action, idx)
            transitions.append({
                "obs": obs, "action": action, "idx": idx,
                "reward": float(reward),
                "next_obs": next_obs, "done": bool(done),
                "logp": logp})
            total += float(reward)
            obs = next_obs
            if done:
                break
        return transitions, total

    def discounted_returns(transitions, gamma,
                           bootstrap=0.0):
        out = np.zeros(len(transitions))
        running = bootstrap
        for i in range(len(transitions) - 1, -1, -1):
            t = transitions[i]
            running = t["reward"] + gamma * running \
                * (0.0 if t["done"] else 1.0)
            out[i] = running
        return out

    def nstep_returns(it, agent, transitions, gamma, nstep):
        critic = critic_list(
            agent.data[0][0].get("RLCritic"))
        out = np.zeros(len(transitions))
        for i, t in enumerate(transitions):
            total = 0.0
            discount = 1.0
            last = t
            for k in range(nstep):
                if i + k >= len(transitions):
                    break
                last = transitions[i + k]
                total += discount * last["reward"]
                discount *= gamma
                if last["done"]:
                    break
            if not last["done"] and critic:
                value, _g = critic_value(
                    it, "train", critic[0],
                    last["next_obs"])
                total += discount * value
            out[i] = total
        return out

    def gae_advantages(it, agent, transitions, gamma, lam):
        critic = critic_list(
            agent.data[0][0].get("RLCritic"))
        values = np.zeros(len(transitions))
        if critic:
            for i, t in enumerate(transitions):
                values[i], _g = critic_value(
                    it, "train", critic[0], t["obs"])
        adv = np.zeros(len(transitions))
        running = 0.0
        for i in range(len(transitions) - 1, -1, -1):
            t = transitions[i]
            next_value = 0.0 if t["done"] else (
                values[i + 1] if i + 1 < len(transitions)
                else (critic_value(it, "train", critic[0],
                                   t["next_obs"])[0]
                      if critic else 0.0))
            delta = t["reward"] + gamma * next_value \
                - values[i]
            running = delta + gamma * lam * running \
                * (0.0 if t["done"] else 1.0)
            adv[i] = running
        return adv, adv + values

    def onpolicy_update(it, agent, transitions):
        cls = rl_class(agent)
        d = agent.data[0][0]
        actor = d["RLActor"]
        opts = d["AgentOptions"]
        gamma = opt_scalar(opts, "DiscountFactor", 0.99)
        actor_lr = optimizer_lr(opts, "ActorOptimizerOptions")
        critic_lr = optimizer_lr(
            opts, "CriticOptimizerOptions")
        actor_clip = optimizer_clip(
            opts, "ActorOptimizerOptions")
        critic_clip = optimizer_clip(
            opts, "CriticOptimizerOptions")
        actor_l2 = optimizer_l2(opts, "ActorOptimizerOptions")
        critic_l2 = optimizer_l2(
            opts, "CriticOptimizerOptions")
        critics = critic_list(d.get("RLCritic"))
        if cls == "rlPGAgent":
            returns = discounted_returns(transitions, gamma)
            use_baseline = bool(opt_scalar(
                opts, "UseBaseline", 1 if critics else 0))
            advantages = returns.copy()
            if use_baseline and critics:
                for i, t in enumerate(transitions):
                    value, _g = critic_value(
                        it, "train", critics[0], t["obs"])
                    advantages[i] -= value
            entropy_w = opt_scalar(opts, "EntropyLossWeight",
                                   0.0)
            grad = np.zeros(params_of(actor).size)
            for t, adv in zip(transitions, advantages):
                _lp, g = logp_and_grad(
                    it, "train", actor, t["obs"],
                    t["action"], t["idx"])
                grad -= adv * g
                if entropy_w:
                    _e, ge = entropy_and_grad(
                        it, "train", actor, t["obs"])
                    grad -= entropy_w * ge
            apply_grad(actor, grad / max(len(transitions), 1),
                       actor_lr, actor_clip, actor_l2)
            if use_baseline and critics:
                cgrad = np.zeros(params_of(critics[0]).size)
                for t, ret in zip(transitions, returns):
                    value, g = critic_value(
                        it, "train", critics[0], t["obs"])
                    cgrad += 2.0 * (value - ret) * g
                apply_grad(
                    critics[0],
                    cgrad / max(len(transitions), 1),
                    critic_lr, critic_clip, critic_l2)
            return
        if cls == "rlACAgent":
            nstep = int(opt_scalar(opts, "NumStepsToLookAhead",
                                   32))
            returns = nstep_returns(it, agent, transitions,
                                    gamma, nstep)
            entropy_w = opt_scalar(opts, "EntropyLossWeight",
                                   0.0)
            grad = np.zeros(params_of(actor).size)
            cgrad = np.zeros(params_of(critics[0]).size) \
                if critics else None
            for t, ret in zip(transitions, returns):
                value, cg = critic_value(
                    it, "train", critics[0], t["obs"]) \
                    if critics else (0.0, None)
                adv = ret - value
                _lp, g = logp_and_grad(
                    it, "train", actor, t["obs"],
                    t["action"], t["idx"])
                grad -= adv * g
                if entropy_w:
                    _e, ge = entropy_and_grad(
                        it, "train", actor, t["obs"])
                    grad -= entropy_w * ge
                if cgrad is not None:
                    cgrad += 2.0 * (value - ret) * cg
            n = max(len(transitions), 1)
            apply_grad(actor, grad / n, actor_lr,
                       actor_clip, actor_l2)
            if cgrad is not None:
                apply_grad(critics[0], cgrad / n, critic_lr,
                           critic_clip, critic_l2)
            return
        if cls == "rlPPOAgent":
            method = opt_text(opts, "AdvantageEstimateMethod",
                              "gae").lower()
            if method == "gae":
                lam = opt_scalar(opts, "GAEFactor", 0.95)
                advantages, returns = gae_advantages(
                    it, agent, transitions, gamma, lam)
            else:
                returns = discounted_returns(
                    transitions, gamma)
                advantages = returns.copy()
                if critics:
                    for i, t in enumerate(transitions):
                        value, _g = critic_value(
                            it, "train", critics[0], t["obs"])
                        advantages[i] -= value
            clip = opt_scalar(opts, "ClipFactor", 0.2)
            entropy_w = opt_scalar(opts, "EntropyLossWeight",
                                   0.01)
            epochs = int(opt_scalar(opts, "NumEpoch", 3))
            minibatch = int(opt_scalar(opts, "MiniBatchSize",
                                       64))
            max_mb = int(opt_scalar(
                opts, "MaxMiniBatchPerEpoch", np.inf)) \
                if np.isfinite(opt_scalar(
                    opts, "MaxMiniBatchPerEpoch", np.inf)) \
                else len(transitions)
            old_logps = np.array([t["logp"]
                                  for t in transitions])
            order = np.arange(len(transitions))
            for _epoch in range(max(epochs, 1)):
                np.random.shuffle(order)
                batches = 0
                for start in range(0, len(order),
                                   max(minibatch, 1)):
                    if batches >= max_mb:
                        break
                    batches += 1
                    batch = order[start:start + minibatch]
                    grad = np.zeros(params_of(actor).size)
                    for i in batch:
                        t = transitions[i]
                        logp, g = logp_and_grad(
                            it, "train", actor, t["obs"],
                            t["action"], t["idx"])
                        ratio = math.exp(logp - old_logps[i])
                        adv = advantages[i]
                        clipped = np.clip(ratio, 1 - clip,
                                          1 + clip)
                        if ratio * adv <= clipped * adv:
                            grad -= adv * ratio * g
                        if entropy_w:
                            _e, ge = entropy_and_grad(
                                it, "train", actor, t["obs"])
                            grad -= entropy_w * ge
                    apply_grad(actor, grad / len(batch),
                               actor_lr, actor_clip, actor_l2)
            if critics:
                cgrad = np.zeros(params_of(critics[0]).size)
                for t, ret in zip(transitions, returns):
                    value, g = critic_value(
                        it, "train", critics[0], t["obs"])
                    cgrad += 2.0 * (value - ret) * g
                apply_grad(
                    critics[0],
                    cgrad / max(len(transitions), 1),
                    critic_lr, critic_clip, critic_l2)
            return
        if cls == "rlTRPOAgent":
            lam = opt_scalar(opts, "GAEFactor", 0.95)
            advantages, returns = gae_advantages(
                it, agent, transitions, gamma, lam)
            theta0 = params_of(actor)
            grads = []
            for t in transitions:
                _lp, g = logp_and_grad(
                    it, "train", actor, t["obs"],
                    t["action"], t["idx"])
                grads.append(g)
            grads = np.array(grads)
            policy_grad = (advantages[:, None] * grads).mean(
                axis=0)
            damping = opt_scalar(opts, "DampingFactor", 0.1)
            cg_iters = int(opt_scalar(
                opts, "ConjugateGradientIterations", 10))
            kl_limit = opt_scalar(opts, "KLDivergenceLimit",
                                  0.01)

            def fisher_vec(v):
                return (grads.T @ (grads @ v)) \
                    / max(len(transitions), 1) \
                    + damping * v

            # conjugate gradient solve F x = policy_grad
            x = np.zeros_like(policy_grad)
            r = policy_grad - fisher_vec(x)
            p = r.copy()
            rs = r @ r
            for _i in range(max(cg_iters, 1)):
                fp = fisher_vec(p)
                denom = p @ fp
                if denom <= 0:
                    break
                alpha = rs / denom
                x = x + alpha * p
                r = r - alpha * fp
                rs_new = r @ r
                if rs_new < 1e-12:
                    break
                p = r + (rs_new / rs) * p
                rs = rs_new
            fisher_norm = x @ fisher_vec(x)
            if fisher_norm > 0:
                step = math.sqrt(2 * kl_limit
                                 / fisher_norm) * x
                old_logps = np.array([t["logp"]
                                      for t in transitions])
                for back in range(10):
                    candidate = theta0 + step * (0.5 ** back)
                    set_params(actor, candidate)
                    new_logps = []
                    for t in transitions:
                        lp, _g = logp_and_grad(
                            it, "train", actor, t["obs"],
                            t["action"], t["idx"])
                        new_logps.append(lp)
                    kl = float(np.mean(
                        old_logps - np.array(new_logps)))
                    surrogate = float(np.mean(
                        np.exp(np.array(new_logps)
                               - old_logps) * advantages))
                    if kl <= kl_limit and surrogate >= float(
                            np.mean(advantages)):
                        break
                else:
                    set_params(actor, theta0)
            if critics:
                cgrad = np.zeros(params_of(critics[0]).size)
                for t, ret in zip(transitions, returns):
                    value, g = critic_value(
                        it, "train", critics[0], t["obs"])
                    cgrad += 2.0 * (value - ret) * g
                apply_grad(
                    critics[0],
                    cgrad / max(len(transitions), 1),
                    critic_lr, critic_clip, critic_l2)
            return
        err("train", f"عامل {cls} در این گام نیست")

    def buffer_append(it, agent, transition):
        d = agent.data[0][0]
        buffer = d.get("ExperienceBuffer")
        if not is_struct(buffer):
            return
        exp = struct({
            "Observation": CellArray(
                [[transition["obs"].reshape(-1, 1)]]),
            "Action": CellArray(
                [[transition["action"].reshape(-1, 1)]]),
            "NextObservation": CellArray(
                [[transition["next_obs"].reshape(-1, 1)]]),
            "Reward": one(transition["reward"]),
            "IsDone": np.array([[bool(transition["done"])]])})
        try:
            call_orig("append", it, [buffer, exp])
        except Exception:
            bd = buffer.data[0][0]
            length = int(opt_scalar(buffer, "Length", 0))
            bd["Length"] = one(length + 1)

    def buffer_transitions(agent):
        buffer = agent.data[0][0].get("ExperienceBuffer")
        if not is_struct(buffer):
            return []
        exps = buffer.data[0][0].get("Experiences")
        out = []
        if isinstance(exps, CellArray):
            items = [c for row in exps.data for c in row]
        elif isinstance(exps, StructArray):
            items = [StructArray(exps.fields,
                                 [[exps.data[i][j]]])
                     for i in range(exps.shape[0])
                     for j in range(exps.shape[1])]
        else:
            items = []
        for exp in items:
            if not is_struct(exp):
                continue
            ed = exp.data[0][0]
            try:
                out.append({
                    "obs": obs_vec("train",
                                   ed["Observation"]),
                    "action": action_vec("train",
                                         ed["Action"]),
                    "next_obs": obs_vec(
                        "train", ed["NextObservation"]),
                    "reward": float(scalar(
                        "train", ed["Reward"], "Reward")),
                    "done": bool(scalar(
                        "train", ed["IsDone"], "IsDone")),
                    "idx": None, "logp": None})
            except Exception:
                continue
        return out

    def soft_update(target, source, tau):
        ensure_q_extra(target)
        ensure_q_extra(source)
        set_params(target, tau * params_of(source)
                   + (1 - tau) * params_of(target))

    def offpolicy_update(it, agent, batch, step_count):
        cls = rl_class(agent)
        d = agent.data[0][0]
        actor = d["RLActor"]
        critics = critic_list(d.get("RLCritic"))
        opts = d["AgentOptions"]
        gamma = opt_scalar(opts, "DiscountFactor", 0.99)
        actor_lr = optimizer_lr(opts, "ActorOptimizerOptions")
        critic_lr = optimizer_lr(
            opts, "CriticOptimizerOptions")
        actor_clip = optimizer_clip(
            opts, "ActorOptimizerOptions")
        critic_clip = optimizer_clip(
            opts, "CriticOptimizerOptions")
        for _critic in critics:
            ensure_q_extra(_critic)
        tau = opt_scalar(opts, "TargetSmoothFactor", 1e-3)
        target_freq = int(opt_scalar(
            opts, "TargetUpdateFrequency", 1))
        if "RLTargetActor" not in d:
            d["RLTargetActor"] = copy.deepcopy(actor)
            d["RLTargetCritics"] = twin_struct(
                [copy.deepcopy(c) for c in critics])
            fields = list(agent.fields)
            for f in ("RLTargetActor", "RLTargetCritics"):
                if f not in fields:
                    pos = fields.index("RLClass") \
                        if "RLClass" in fields else len(fields)
                    fields.insert(pos, f)
            agent.fields = fields
        target_actor = d["RLTargetActor"]
        target_critics = critic_list(d["RLTargetCritics"])
        kind = ACTORS[rl_class(actor)]
        for _critic in critics:
            ensure_q_extra(_critic)
        entropy = sdict(opts).get("EntropyWeightOptions")
        alpha = opt_scalar(entropy, "EntropyWeight", 1.0) \
            if cls == "rlSACAgent" and is_struct(entropy) \
            else 0.0
        # critic update
        for ci, critic in enumerate(critics):
            grad = np.zeros(params_of(critic).size)
            for t in batch:
                if kind == "discrete":
                    qvec, jac = critic_qvec(
                        it, "train", critic, t["obs"])
                    idx = action_index(
                        "train",
                        critic.data[0][0]["ActionInfo"],
                        t["action"])
                    q = qvec[idx]
                    g = jac[idx]
                else:
                    q, g, _dqda = critic_q(
                        it, "train", critic, t["obs"],
                        t["action"])
                if t["done"]:
                    target = t["reward"]
                else:
                    if cls == "rlSACAgent" \
                            and kind == "discrete":
                        probs, _r, _j = actor_dist(
                            it, "train", actor,
                            t["next_obs"])
                        q_next = [critic_qvec(
                            it, "train", tc, t["next_obs"])[0]
                            for tc in target_critics]
                        q_min = np.min(q_next, axis=0)
                        use_entropy = bool(opt_scalar(
                            entropy, "UseCriticTargetEntropy",
                            1)) if is_struct(entropy) else True
                        value = float(np.sum(probs * (
                            q_min - (alpha * np.log(
                                np.maximum(probs, 1e-300))
                                if use_entropy else 0.0))))
                        target = t["reward"] + gamma * value
                    elif cls == "rlSACAgent":
                        dist, _r, _j = actor_dist(
                            it, "train", actor,
                            t["next_obs"])
                        mean, std = dist
                        next_action = clip_action(
                            actor, mean + std
                            * np.random.randn(mean.size))
                        logp, _g = logp_and_grad(
                            it, "train", actor,
                            t["next_obs"], next_action, None)
                        q_next = min(
                            critic_q(it, "train", tc,
                                     t["next_obs"],
                                     next_action)[0]
                            for tc in target_critics)
                        use_entropy = bool(opt_scalar(
                            entropy, "UseCriticTargetEntropy",
                            1)) if is_struct(entropy) else True
                        target = t["reward"] + gamma * (
                            q_next - (alpha * logp
                                      if use_entropy else 0.0))
                    elif cls == "rlTD3Agent":
                        next_action, _i = greedy_action(
                            it, "train", target_actor,
                            t["next_obs"])
                        noise = sdict(opts).get(
                            "TargetPolicyNoiseModel")
                        nd = sdict(noise) \
                            if is_struct(noise) else {}
                        std = float(np.asarray(as_array(
                            nd.get("StandardDeviation",
                                   one(0.2))),
                            dtype=float).ravel()[0]) \
                            if isinstance(
                                nd.get("StandardDeviation"),
                                np.ndarray) else 0.2
                        clip = float(np.asarray(as_array(
                            nd.get("NoiseClipRange",
                                   one(0.5))),
                            dtype=float).ravel()[0]) \
                            if isinstance(
                                nd.get("NoiseClipRange"),
                                np.ndarray) else 0.5
                        next_action = clip_action(
                            actor, next_action + np.clip(
                                std * np.random.randn(
                                    next_action.size),
                                -clip, clip))
                        q_next = min(
                            critic_q(it, "train", tc,
                                     t["next_obs"],
                                     next_action)[0]
                            for tc in target_critics)
                        target = t["reward"] + gamma * q_next
                    else:
                        next_action, _i = greedy_action(
                            it, "train", target_actor,
                            t["next_obs"])
                        q_next = critic_q(
                            it, "train", target_critics[0],
                            t["next_obs"], next_action)[0]
                        target = t["reward"] + gamma * q_next
                grad += 2.0 * (q - target) * g
            apply_grad(critic, grad / max(len(batch), 1),
                       critic_lr, critic_clip,
                       optimizer_l2(
                           opts, "CriticOptimizerOptions"))
        # actor update
        policy_freq = int(opt_scalar(
            opts, "PolicyUpdateFrequency", 1)) \
            if cls == "rlTD3Agent" else 1
        if step_count % max(policy_freq, 1) == 0:
            grad = np.zeros(params_of(actor).size)
            for t in batch:
                if kind == "discrete":
                    probs, _raw, jac = actor_dist(
                        it, "train", actor, t["obs"])
                    qvec = np.min(
                        [critic_qvec(it, "train", c,
                                     t["obs"])[0]
                         for c in critics], axis=0)
                    # loss = sum pi (alpha log pi - Q)
                    layers = mlp_layers(actor.data[0][0]) \
                        if is_mlp(actor.data[0][0]) else []
                    if layers and layers[-1].data[0][0].get(
                            "Type") == "Softmax":
                        dloss_dprobs = alpha * (
                            np.log(np.maximum(probs, 1e-300))
                            + 1.0) - qvec
                        grad += dloss_dprobs @ jac
                    else:
                        dloss_dlogits = probs * (
                            alpha * np.log(
                                np.maximum(probs, 1e-300))
                            - qvec - np.sum(probs * (
                                alpha * np.log(
                                    np.maximum(probs,
                                               1e-300))
                                - qvec)))
                        grad += dloss_dlogits @ jac
                elif kind == "gaussian":
                    dist, raw, jac = actor_dist(
                        it, "train", actor, t["obs"])
                    mean, std = dist
                    eps = np.random.randn(mean.size)
                    action = clip_action(
                        actor, mean + std * eps)
                    logp, g_logp = logp_and_grad(
                        it, "train", actor, t["obs"],
                        action, None)
                    q_vals = [critic_q(it, "train", c,
                                       t["obs"], action)
                              for c in critics]
                    q_min = min(q[0] for q in q_vals)
                    dqda = q_vals[int(np.argmin(
                        [q[0] for q in q_vals]))][2]
                    # reparameterised gradient through
                    # mean/std raw outputs
                    na = mean.size
                    sig = 1.0 / (1.0 + np.exp(-raw[na:]))
                    draw = np.concatenate([
                        -dqda,
                        -dqda * eps * sig])
                    grad += alpha * g_logp + draw @ jac
                else:
                    action, _idx = greedy_action(
                        it, "train", actor, t["obs"])
                    _q, _g, dqda = critic_q(
                        it, "train", critics[0], t["obs"],
                        action)
                    _raw, jac = actor_raw(
                        it, "train", actor, t["obs"])
                    grad -= dqda @ jac
            apply_grad(actor, grad / max(len(batch), 1),
                       actor_lr, actor_clip,
                       optimizer_l2(
                           opts, "ActorOptimizerOptions"))
        # entropy weight adaptation (SAC)
        if cls == "rlSACAgent" and is_struct(entropy):
            ed = entropy.data[0][0]
            learn_rate = opt_scalar(entropy, "LearnRate", 0.0)
            target_entropy = opt_scalar(
                entropy, "TargetEntropy", np.nan)
            if learn_rate > 0 and np.isfinite(
                    target_entropy):
                entropies = []
                for t in batch:
                    ent, _g = entropy_and_grad(
                        it, "train", actor, t["obs"])
                    entropies.append(ent)
                mean_ent = float(np.mean(entropies))
                log_alpha = math.log(max(alpha, 1e-12))
                log_alpha -= learn_rate * (
                    mean_ent - target_entropy)
                ed["EntropyWeight"] = one(
                    float(np.exp(np.clip(log_alpha,
                                         -10, 10))))
        if step_count % max(target_freq, 1) == 0:
            soft_update(target_actor, actor, tau)
            for tc, c in zip(target_critics, critics):
                soft_update(tc, c, tau)

    def experience_transition(name, exp):
        if not is_struct(exp):
            err(name, "experience ساختار است")
        ed = exp.data[0][0]
        return {
            "obs": obs_vec(name, ed["Observation"]),
            "action": action_vec(name, ed["Action"]),
            "next_obs": obs_vec(name,
                                ed["NextObservation"]),
            "reward": float(scalar(name, ed["Reward"],
                                   "Reward")),
            "done": bool(scalar(name, ed["IsDone"],
                                "IsDone")),
            "idx": None, "logp": None}

    def b_learn(it, a):
        name = "learn"
        if a and is_new_agent(a[0]):
            if len(a) != 2:
                err(name, "learn(agent,experience)")
            agent = a[0]
            cls = rl_class(agent)
            actor = agent.data[0][0]["RLActor"]
            kind = ACTORS[rl_class(actor)]
            if rl_class(a[1]) == "rlReplayMemory":
                if cls not in OFFPOLICY:
                    err(name, "learn با بافر برای عامل "
                              "برون‌خط است")
                # sample a minibatch from the given buffer
                holder = {"ExperienceBuffer": a[1]}
                transitions = buffer_transitions(
                    struct(holder))
                if not transitions:
                    return agent
                opts = agent_options_of(agent)
                minibatch = int(opt_scalar(
                    opts, "MiniBatchSize", 64))
                idx = np.random.choice(
                    len(transitions),
                    size=min(minibatch, len(transitions)),
                    replace=False)
                batch = [transitions[i] for i in idx]
                for t in batch:
                    if kind == "discrete":
                        t["idx"] = action_index(
                            name,
                            actor.data[0][0]["ActionInfo"],
                            t["action"])
                offpolicy_update(it, agent, batch, 1)
                return agent
            transition = experience_transition(name, a[1])
            if kind == "discrete":
                transition["idx"] = action_index(
                    name, actor.data[0][0]["ActionInfo"],
                    transition["action"])
            if kind in ("discrete", "gaussian"):
                transition["logp"], _g = logp_and_grad(
                    it, name, actor, transition["obs"],
                    transition["action"], transition["idx"])
            if cls in OFFPOLICY:
                buffer_append(it, agent, transition)
                transitions = buffer_transitions(agent)
                opts = agent_options_of(agent)
                minibatch = int(opt_scalar(
                    opts, "MiniBatchSize", 64))
                if len(transitions) >= minibatch:
                    idx = np.random.choice(
                        len(transitions), size=minibatch,
                        replace=False)
                    batch = [transitions[i] for i in idx]
                    for t in batch:
                        if kind == "discrete":
                            t["idx"] = action_index(
                                name,
                                actor.data[0][0][
                                    "ActionInfo"],
                                t["action"])
                    offpolicy_update(it, agent, batch, 1)
                return agent
            onpolicy_update(it, agent, [transition])
            return agent
        return call_orig(name, it, a, nout=nout_of(it))

    def batched_experience(transitions):
        if not transitions:
            return struct({
                "Observation": CellArray([[np.zeros((0, 0))]]),
                "Action": CellArray([[np.zeros((0, 0))]]),
                "NextObservation":
                    CellArray([[np.zeros((0, 0))]]),
                "Reward": np.zeros((1, 0)),
                "IsDone": np.zeros((1, 0))})
        obs = np.column_stack([t["obs"]
                               for t in transitions])
        act = np.column_stack([t["action"]
                               for t in transitions])
        nxt = np.column_stack([t["next_obs"]
                               for t in transitions])
        return struct({
            "Observation": CellArray([[obs]]),
            "Action": CellArray([[act]]),
            "NextObservation": CellArray([[nxt]]),
            "Reward": np.array(
                [[t["reward"] for t in transitions]]),
            "IsDone": np.array(
                [[float(t["done"]) for t in transitions]])})

    def b_sim(it, a):
        name = "sim"
        if len(a) >= 2 and env_kind(a[0]) is not None \
                and is_new_agent(a[1]):
            env, agent = a[0], a[1]
            max_steps = 500
            num_sims = 1
            if len(a) >= 3 and is_struct(a[2]):
                opts = a[2]
                max_steps = int(opt_scalar(
                    opts, "MaxSteps", 500))
                num_sims = int(opt_scalar(
                    opts, "NumSimulations", 1))
                parallel = sdict(opts).get("UseParallel")
                if parallel == "on" or (
                        isinstance(parallel, np.ndarray)
                        and parallel.size
                        and bool(parallel.ravel()[0])):
                    err(name, "UseParallel در این گام نیست "
                              "(D2)")
            use_explore = bool(opt_scalar(
                agent, "UseExplorationPolicy", 0))
            results = []
            for _s in range(num_sims):
                transitions, _total = collect_episode(
                    it, env, agent, max_steps,
                    explore=use_explore)
                results.append(batched_experience(
                    transitions))
            if num_sims == 1:
                return results[0]
            fields = list(results[0].fields)
            return StructArray(
                fields,
                [[r.data[0][0] for r in results]])
        return call_orig(name, it, a, nout=nout_of(it))

    def b_train(it, a):
        name = "train"
        if len(a) >= 2 and is_new_agent(a[0]) \
                and env_kind(a[1]) is not None:
            agent, env = a[0], a[1]
            cls = rl_class(agent)
            opts = a[2] if len(a) >= 3 else None
            if opts is not None and not is_struct(opts):
                err(name, "trainingOptions ساختار است")
            if opts is not None:
                parallel = sdict(opts).get("UseParallel")
                if parallel == "on" or (
                        isinstance(parallel, np.ndarray)
                        and parallel.size
                        and bool(parallel.ravel()[0])):
                    err(name, "UseParallel در این گام نیست "
                              "(D2)")
                save_crit = opt_text(opts, "SaveAgentCriteria",
                                     "None")
                if save_crit.lower() != "none":
                    err(name, "SaveAgentCriteria و ذخیرهٔ "
                              "عامل روی دیسک در این گام "
                              "نیست (D2)")
            max_episodes = int(opt_scalar(
                opts, "MaxEpisodes", 1000)) \
                if opts is not None else 1000
            max_steps = int(opt_scalar(
                opts, "MaxStepsPerEpisode", 500)) \
                if opts is not None else 500
            stop_crit = opt_text(opts, "StopTrainingCriteria",
                                 "None") \
                if opts is not None else "None"
            stop_value = opt_scalar(opts, "StopTrainingValue",
                                    np.inf) \
                if opts is not None else np.inf
            window = int(opt_scalar(
                opts, "ScoreAveragingWindowLength", 10)) \
                if opts is not None else 10
            agent_opts = agent_options_of(agent)
            if cls in OFFPOLICY and bool(opt_scalar(
                    agent_opts,
                    "ResetExperienceBufferBeforeTraining", 1)):
                b_reset(it, [agent])
            horizon = int(opt_scalar(
                agent_opts, "ExperienceHorizon", 512)) \
                if cls in ("rlPPOAgent", "rlTRPOAgent") \
                else max_steps
            minibatch = int(opt_scalar(
                agent_opts, "MiniBatchSize", 64))
            warm_start = int(opt_scalar(
                agent_opts, "NumWarmStartSteps", 0)) \
                if cls in OFFPOLICY else 0
            episode_rewards = []
            episode_steps = []
            total_steps = 0
            update_count = 0
            actor = agent.data[0][0]["RLActor"]
            kind = ACTORS[rl_class(actor)]
            for episode in range(max_episodes):
                if cls in OFFPOLICY:
                    transitions, total = collect_episode(
                        it, env, agent, max_steps,
                        explore=True)
                    for t in transitions:
                        total_steps += 1
                        if total_steps <= warm_start:
                            # warm-start random action was
                            # already explored; record only
                            buffer_append(it, agent, t)
                            continue
                        buffer_append(it, agent, t)
                        stored = buffer_transitions(agent)
                        if len(stored) >= minibatch:
                            idx = np.random.choice(
                                len(stored), size=minibatch,
                                replace=False)
                            batch = [stored[i] for i in idx]
                            for bt in batch:
                                if kind == "discrete":
                                    bt["idx"] = action_index(
                                        name,
                                        actor.data[0][0][
                                            "ActionInfo"],
                                        bt["action"])
                            update_count += 1
                            offpolicy_update(
                                it, agent, batch,
                                update_count)
                else:
                    transitions, total = collect_episode(
                        it, env, agent, max_steps,
                        explore=True)
                    total_steps += len(transitions)
                    for start in range(
                            0, len(transitions),
                            max(horizon, 1)):
                        onpolicy_update(
                            it, agent,
                            transitions[start:start
                                        + horizon])
                episode_rewards.append(total)
                episode_steps.append(len(transitions))
                recent_r = episode_rewards[-window:]
                recent_s = episode_steps[-window:]
                crit = stop_crit.lower()
                if crit == "averagereward" and \
                        np.mean(recent_r) >= stop_value:
                    break
                if crit == "averagesteps" and \
                        np.mean(recent_s) >= stop_value:
                    break
                if crit == "episodereward" and \
                        total >= stop_value:
                    break
                if crit == "globalstepcount" and \
                        total_steps >= stop_value:
                    break
                if crit == "episodecount" and \
                        episode + 1 >= stop_value:
                    break
            n = len(episode_rewards)
            stats = {
                "EpisodeIndex": np.arange(
                    1, n + 1, dtype=float).reshape(-1, 1),
                "EpisodeReward": np.array(
                    episode_rewards, dtype=float
                ).reshape(-1, 1),
                "EpisodeSteps": np.array(
                    episode_steps, dtype=float
                ).reshape(-1, 1),
                "AverageReward": np.array([
                    [float(np.mean(
                        episode_rewards[max(0, i - window
                                            + 1):i + 1]))]
                    for i in range(n)]),
                "TotalAgentSteps": one(total_steps),
                "EpisodeQ0": np.zeros((n, 1)),
                "SimulationInfo": struct({}),
                "EvaluationStatistics": struct({}),
                "TrainingOptions": opts
                    if opts is not None else struct({}),
                "RLClass": "rlTrainingResult"}
            return struct(stats)
        return call_orig(name, it, a, nout=nout_of(it))

    # ---------- registration ----------
    override("getCritic", b_get_critic,
             "منتقد عامل‌های PG/AC/PPO/TRPO/DDPG/TD3/SAC "
             "برمی‌گردد؛ PG بازیگرتنها منتقد تهی دارد (D1).")
    override("setCritic", b_set_critic,
             "منتقد عامل جدید با وارسی گونه و دوقلوی "
             "TD3/SAC نشانده می‌شود (D1).")
    override("getActor", b_get_actor,
             "بازیگر عامل جدید برمی‌گردد (D1).")
    override("setActor", b_set_actor,
             "بازیگر عامل جدید با وارسی گونه نشانده "
             "می‌شود (D1).")
    override("getAction", b_get_action,
             "عمل عامل و بازیگر سلولی است؛ عامل با "
             "UseExplorationPolicy حریصانه یا کاوشگرانه "
             "عمل می‌کند (D2).")
    override("train", b_train,
             "عامل‌های PG/AC/PPO/TRPO/DDPG/TD3/SAC روی "
             "محیط MDP و پیش‌تعریف‌شده و تابعی واقعاً "
             "آموزش می‌بینند (D2).")
    override("sim", b_sim,
             "عامل جدید در محیط MDP و پیش‌تعریف‌شده و "
             "تابعی شبیه‌سازی می‌شود (D2).")
    override("learn", b_learn,
             "یک گام یادگیری عامل جدید از تجربه یا بافر "
             "انجام می‌شود (D2).")
    override("reset", b_reset,
             "محیط MDP و CartPole و DoubleIntegrator و "
             "تابعی و عامل و بافر بازنشانی می‌شود (D8).")
    override("step", b_step,
             "گام محیط MDP و CartPole و DoubleIntegrator "
             "و تابعی اجرا می‌شود (D8).")
    override("evaluate", b_evaluate,
             "بازیگر شبکهٔ عمیق ترتیبی نیز ارزیابی "
             "می‌شود (D3).")
    override("getValue", b_get_value,
             "منتقد شبکه‌ای و پایه‌ای و جدولی عددی نیز "
             "ارزیابی می‌شود (D3).")
    override("getMaxQValue", b_get_max_q,
             "منتقد برداری شبکه‌ای و جدولی عددی نیز "
             "بیشینهٔ Q می‌دهد (D3).")
    override("getModel", b_get_model,
             "مدل بازیگر و منتقد شبکه‌ای و پایه‌ای و "
             "جدولی برمی‌گردد (D3).")
    override("isobject", b_isobject,
             "عامل و بازیگر و منتقد و محیط RL شیء است "
             "(D7).")
    override("isa", b_isa,
             "ردهٔ عامل و بازیگر و منتقد RL و ابررده‌های "
             "مستند آن شناخته می‌شود (D7).")
    for _cls in ACTORS:
        override(_cls, actor_ctor(_cls),
                 "مدل شبکهٔ عمیق ترتیبی (آرایهٔ لایه یا "
                 "dlnetwork) پذیرفته می‌شود (D3).")
    for _cls in CRITICS:
        override(_cls, critic_ctor(_cls),
                 "مدل شبکهٔ عمیق ترتیبی و پایه‌ای "
                 "{basisFcn,W0} پذیرفته می‌شود (D3).")
    for _cls in AGENTS:
        override(_cls, agent_ctor(_cls),
                 "initOpts صریح شبکهٔ MLP با NumHiddenUnit "
                 "می‌سازد و بافر تجربه و TargetEntropy "
                 "مستند SAC نشانده می‌شود (D4 و D6).")
    for _cls in ("rlPGAgentOptions", "rlACAgentOptions",
                 "rlPPOAgentOptions", "rlTRPOAgentOptions",
                 "rlDDPGAgentOptions", "rlTD3AgentOptions",
                 "rlSACAgentOptions"):
        override(_cls, options_ctor(_cls),
                 "InfoToSave منطقی است و گزینهٔ آنتروپی "
                 "SAC دارای OptimizerParameters مستند "
                 "است (D6).")
    override("rlPredefinedEnv", predefined_env,
             "DoubleIntegrator-Discrete افزوده شد و موانع "
             "BasicGridWorld و Q مستند انتگرال‌گیر "
             "دوگانه آمد (D5).")

    S["getLearnableParameters"] = (
        b_get_learnable,
        "پارامترهای یادگرفتنی بازیگر یا منتقد یا عامل RL "
        "را سلولی برمی‌گرداند؛ برای تقریب‌زن همان "
        "Learnables مستند است.\n"
        "مثال: actor=rlDiscreteCategoricalActor("
        "{@(x) [1;x(1)],zeros(2,2)},rlNumericSpec([2 1]),"
        "rlFiniteSetSpec([-1 1])); "
        "p=getLearnableParameters(actor); s=size(p{1},1)",
        (1, 1), CAT)
    S["setLearnableParameters"] = (
        b_set_learnable,
        "پارامترهای یادگرفتنی بازیگر یا منتقد یا عامل RL "
        "را می‌نشاند و همان تقریب‌زن را برمی‌گرداند.\n"
        "مثال: actor=rlDiscreteCategoricalActor("
        "{@(x) [1;x(1)],zeros(2,2)},rlNumericSpec([2 1]),"
        "rlFiniteSetSpec([-1 1])); "
        "actor=setLearnableParameters(actor,{ones(2,2)}); "
        "p=getLearnableParameters(actor); s=p{1}(1,1)",
        (2, 1), CAT)
    S["setModel"] = (
        b_set_model,
        "مدل شبکهٔ عمیق یا پایه‌ای تازه را در بازیگر یا "
        "منتقد می‌نشاند.\n"
        "مثال: actor=rlDiscreteCategoricalActor("
        "{@(x) [1;x(1)],zeros(2,2)},rlNumericSpec([2 1]),"
        "rlFiniteSetSpec([-1 1])); "
        "actor=setModel(actor,{@(x) [1;x(1)],ones(2,2)}); "
        "out=evaluate(actor,{[0;0]}); s=sum(out{1})",
        (2, 1), CAT)
    S["state2idx"] = (
        model_index_fn("States", "state2idx"),
        "شاخص حالت نام‌برده در مدل MDP را برمی‌گرداند.\n"
        "مثال: mdp=createMDP(3,2); s=state2idx(mdp,'s2')",
        (2, 1), CAT)
    S["idx2state"] = (
        model_name_fn("States", "idx2state"),
        "نام حالت شاخص‌برده در مدل MDP را برمی‌گرداند.\n"
        "مثال: mdp=createMDP(3,2); s=idx2state(mdp,2)",
        (2, 1), CAT)
    S["action2idx"] = (
        model_index_fn("Actions", "action2idx"),
        "شاخص عمل نام‌برده در مدل MDP را برمی‌گرداند.\n"
        "مثال: gw=createGridWorld(3,3); "
        "s=action2idx(gw,'N')",
        (2, 1), CAT)
    S["idx2action"] = (
        model_name_fn("Actions", "idx2action"),
        "نام عمل شاخص‌برده در مدل MDP را برمی‌گرداند.\n"
        "مثال: gw=createGridWorld(3,3); "
        "s=idx2action(gw,1)",
        (2, 1), CAT)
    return S
