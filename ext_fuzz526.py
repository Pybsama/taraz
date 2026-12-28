"""گام ۵۲۶ — هستهٔ Deep Learning Toolbox (لاین ۲).

خانوادهٔ برگزیده، هستهٔ حلقهٔ آموزش سفارشی Deep Learning،
در لاین فازینگ دست نخورده بود: هیچ گزارش fuzz406 تا fuzz522
آن را ندارد و دوازده نام relu و leakyrelu و gelu و sigmoid
و softmax و crossentropy و l1loss و l2loss و huber و
adamupdate و rmspropupdate و sgdmupdate هیچ‌یک builtin
نبودند. قرارداد و پیش‌فرض هر نام پیش از ساخت از صفحه‌های
رسمی MathWorks خوانده شد: leakyrelu با scale پیش‌فرض 0.01؛
gelu با Approximation پیش‌فرض 'none' (فرم erf) و 'tanh'؛
softmax روی بعد کانال؛ زیان‌ها با Reduction پیش‌فرض 'sum' و
NormalizationFactor پیش‌فرض 'batch-size' و huber با
TransitionPoint پیش‌فرض 1 و crossentropy با
ClassificationMode پیش‌فرض 'single-label'؛ adamupdate با
learnRate=0.001 و gradDecay=0.9 و sqGradDecay=0.999 و
epsilon=1e-8 و تصحیح بایاس با iteration؛ rmspropupdate با
0.001 و 0.9 و 1e-8؛ sgdmupdate با learnRate=0.01 و
momentum=0.9. ورودی عددی و سلولی و struct برای بهینه‌سازها
پشتیبانی می‌شود و حالت تهی [] صفر گرفته می‌شود، چنان‌که سند
می‌گوید. شاهد فازینگ بذردار در test_fuzz526.py و گزارش
fuzz526-fa.md است؛ ثبت با glob خودکار ext_*.py است و
mr.py دست نخورده است و هیچ نام موجودی override نمی‌شود.
"""


def register(H):
    import math

    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "یادگیری عمیق"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def arr_of(name, v, what="ورودی"):
        if text_of(v) is not None:
            err(name, f"{what} عددی باشد، نه رشته")
        a = as_array(v)
        if not isinstance(a, np.ndarray) or a.ndim != 2:
            err(name, f"{what} ماتریس عددی باشد")
        if np.iscomplexobj(a):
            if np.any(a.imag != 0):
                err(name, f"{what} حقیقی باشد")
            a = a.real
        return a.astype(float)

    def scalar(name, v, what):
        a = arr_of(name, v, what)
        if a.size != 1 or not math.isfinite(a.ravel()[0]):
            err(name, f"{what} اسکالر متناهی باشد")
        return float(a.ravel()[0])

    def nv_pairs(name, args, allowed):
        if len(args) % 2:
            err(name, "آرگومان‌ها جفت نام-مقدار باشند")
        out = {}
        for i in range(0, len(args), 2):
            key = text_of(args[i])
            if key is None:
                err(name, "نام گزینه رشته باشد")
            match = next((f for f in allowed
                          if f.lower() == key.strip().lower()),
                         None)
            if match is None:
                err(name, f"گزینهٔ '{key}' مستند نیست؛ "
                    f"گزینه‌ها: {', '.join(allowed)}")
            out[match] = args[i + 1]
        return out

    def fmt_of(name, opts, ndim=2):
        if "DataFormat" not in opts:
            return None
        t = text_of(opts["DataFormat"])
        if t is None:
            err(name, "DataFormat رشته باشد")
        fmt = t.strip().upper()
        if len(fmt) != ndim or any(c not in "SCTBU"
                                   for c in fmt):
            err(name, "DataFormat برچسب هر بعد از S و C و B "
                "و T و U باشد")
        for c in "CBT":
            if fmt.count(c) > 1:
                err(name, f"برچسب {c} حداکثر یک بار بیاید")
        return fmt

    # ---------- activations ----------
    def relu(it, a):
        name = "relu"
        if len(a) != 1:
            err(name, "Y = relu(X) می‌خواهد")
        return np.maximum(arr_of(name, a[0], "X"), 0.0)

    def leakyrelu(it, a):
        name = "leakyrelu"
        if len(a) not in (1, 2):
            err(name, "Y = leakyrelu(X) یا "
                "leakyrelu(X,scale) می‌خواهد")
        x = arr_of(name, a[0], "X")
        scale = scalar(name, a[1], "scale") \
            if len(a) == 2 else 0.01
        return np.where(x >= 0, x, scale * x)

    def gelu(it, a):
        name = "gelu"
        if not a:
            err(name, "Y = gelu(X) می‌خواهد")
        x = arr_of(name, a[0], "X")
        opts = nv_pairs(name, a[1:], ["Approximation"])
        approx = "none"
        if "Approximation" in opts:
            t = text_of(opts["Approximation"])
            if t is None or t.strip().lower() not in \
                    ("none", "tanh"):
                err(name, "Approximation برابر 'none' یا "
                    "'tanh' باشد")
            approx = t.strip().lower()
        if approx == "tanh":
            return 0.5 * x * (1 + np.tanh(
                math.sqrt(2 / math.pi)
                * (x + 0.044715 * x ** 3)))
        erf = np.vectorize(math.erf)
        return 0.5 * x * (1 + erf(x / math.sqrt(2)))

    def sigmoid(it, a):
        name = "sigmoid"
        if len(a) != 1:
            err(name, "Y = sigmoid(X) می‌خواهد")
        x = arr_of(name, a[0], "X")
        out = np.empty_like(x)
        pos = x >= 0
        out[pos] = 1 / (1 + np.exp(-x[pos]))
        e = np.exp(x[~pos])
        out[~pos] = e / (1 + e)
        return out

    def softmax(it, a):
        name = "softmax"
        if not a:
            err(name, "Y = softmax(X) می‌خواهد")
        x = arr_of(name, a[0], "X")
        opts = nv_pairs(name, a[1:], ["DataFormat"])
        fmt = fmt_of(name, opts)
        if fmt is None:
            axis = 0  # channel-first convention (CB)
        elif "C" in fmt:
            axis = fmt.index("C")
        else:
            err(name, "DataFormat بعد کانال C ندارد")
        z = x - np.max(x, axis=axis, keepdims=True)
        e = np.exp(z)
        return e / np.sum(e, axis=axis, keepdims=True)

    # ---------- losses ----------
    def loss_common(name, a, extra_opts):
        if len(a) < 2:
            err(name, f"loss = {name}(Y,targets) می‌خواهد")
        y = arr_of(name, a[0], "Y")
        t = arr_of(name, a[1], "targets")
        if y.shape != t.shape or y.size == 0:
            err(name, "Y و targets هم‌اندازه و ناتهی باشند")
        rest = list(a[2:])
        weights = None
        if rest and text_of(rest[0]) is None:
            weights = arr_of(name, rest[0], "weights")
            rest = rest[1:]
            if weights.size == 1:
                weights = np.full(y.shape,
                                  weights.ravel()[0])
            elif weights.shape == (y.shape[0], 1) or \
                    weights.shape == (1, y.shape[1]):
                weights = np.broadcast_to(
                    weights, y.shape).copy()
            elif weights.shape != y.shape:
                err(name, "weights اسکالر یا هم‌اندازهٔ Y "
                    "یا بردار کانال/دسته باشد")
        allowed = ["Reduction", "NormalizationFactor",
                   "Mask", "DataFormat", "WeightsFormat"] \
            + extra_opts
        opts = nv_pairs(name, rest, allowed)
        fmt = fmt_of(name, opts) or "CB"
        if "WeightsFormat" in opts:
            wf = text_of(opts["WeightsFormat"])
            if wf is None or any(c not in "SCTBU"
                                 for c in wf.strip().upper()):
                err(name, "WeightsFormat برچسب‌های S و C و "
                    "B و T و U باشد")
        mask = np.ones(y.shape)
        if "Mask" in opts:
            mask = arr_of(name, opts["Mask"], "Mask")
            if mask.shape != y.shape:
                err(name, "Mask هم‌اندازهٔ Y باشد")
            mask = (mask != 0).astype(float)
        reduction = "sum"
        if "Reduction" in opts:
            t_ = text_of(opts["Reduction"])
            if t_ is None or t_.strip().lower() not in \
                    ("sum", "none"):
                err(name, "Reduction برابر 'sum' یا 'none' "
                    "باشد")
            reduction = t_.strip().lower()
        norm = "batch-size"
        if "NormalizationFactor" in opts:
            v = opts["NormalizationFactor"]
            t_ = text_of(v)
            if t_ is not None:
                if t_.strip().lower() not in (
                        "batch-size", "all-elements",
                        "mask-included", "none"):
                    err(name, "NormalizationFactor مستند "
                        "نیست")
                norm = t_.strip().lower()
            else:
                norm = scalar(name, v,
                              "NormalizationFactor")
                if norm <= 0:
                    err(name, "NormalizationFactor مثبت "
                        "باشد")
        return y, t, weights, mask, reduction, norm, fmt, opts

    def reduce_loss(name, elem, weights, mask, reduction,
                    norm, fmt):
        w = np.ones(elem.shape) if weights is None \
            else weights
        weighted = mask * w * elem
        if reduction == "none":
            return weighted
        if isinstance(norm, float):
            return np.array([[weighted.sum() / norm]])
        if norm == "none":
            return np.array([[weighted.sum()]])
        if norm == "all-elements":
            return np.array([[weighted.sum() / elem.size]])
        if norm == "mask-included":
            if "B" in fmt:
                axis = fmt.index("B")
                counts = mask.sum(axis=1 - axis)
                per = weighted.sum(axis=1 - axis)
                total = np.sum(np.where(
                    counts > 0,
                    per / np.maximum(counts, 1), 0.0))
            else:
                total = weighted.sum() / max(mask.sum(), 1)
            return np.array([[total]])
        # batch-size
        if "B" not in fmt:
            err(name, "NormalizationFactor='batch-size' "
                "بعد B می‌خواهد")
        batch = elem.shape[fmt.index("B")]
        return np.array([[weighted.sum() / batch]])

    def make_loss(name, elem_fn, extra_opts=()):
        def fn(it, a):
            y, t, w, mask, red, norm, fmt, opts = \
                loss_common(name, a, list(extra_opts))
            elem = elem_fn(name, y, t, opts)
            return reduce_loss(name, elem, w, mask, red,
                               norm, fmt)
        return fn

    def elem_l1(name, y, t, opts):
        return np.abs(y - t)

    def elem_l2(name, y, t, opts):
        return (y - t) ** 2

    def elem_huber(name, y, t, opts):
        delta = 1.0
        if "TransitionPoint" in opts:
            delta = scalar(name, opts["TransitionPoint"],
                           "TransitionPoint")
            if delta <= 0:
                err(name, "TransitionPoint مثبت باشد")
        d = np.abs(y - t)
        return np.where(d <= delta, 0.5 * d ** 2,
                        delta * (d - 0.5 * delta))

    def elem_crossentropy(name, y, t, opts):
        mode = "single-label"
        if "ClassificationMode" in opts:
            v = text_of(opts["ClassificationMode"])
            if v is None or v.strip().lower() not in (
                    "single-label", "multilabel",
                    "multi-label"):
                err(name, "ClassificationMode برابر "
                    "'single-label' یا 'multilabel' باشد")
            mode = v.strip().lower()
        if np.any(y < 0) or np.any(y > 1):
            err(name, "پیش‌بینی crossentropy در [0,1] باشد")
        with np.errstate(divide="ignore", invalid="ignore"):
            pos = np.where(t == 0, 0.0, -t * np.log(y))
            if mode == "single-label":
                return pos
            neg = np.where(t == 1, 0.0,
                           -(1 - t) * np.log(1 - y))
            return pos + neg

    # ---------- optimizers ----------
    def tree_map(name, params, grads, states, leaf):
        """Apply leaf(p, g, *states) over numeric/cell/struct
        trees of identical shape; empty state [] means zeros.
        Returns (new_params, new_state_tuple)."""
        if isinstance(params, CellArray):
            if not isinstance(grads, CellArray) or \
                    len(grads.data) != len(params.data) or \
                    any(len(gr) != len(pr) for pr, gr in
                        zip(params.data, grads.data)):
                err(name, "grad هم‌ساختار params باشد")
            state_rows = []
            for s in states:
                if isinstance(s, CellArray):
                    state_rows.append(s.data)
                elif isinstance(s, np.ndarray) \
                        and s.size == 0:
                    state_rows.append(None)
                else:
                    err(name, "حالت هم‌ساختار params یا [] "
                        "باشد")
            new_rows, new_states = [], [[] for _ in states]
            for i, prow in enumerate(params.data):
                nrow = []
                srows = [[] for _ in states]
                for j, p in enumerate(prow):
                    g = grads.data[i][j]
                    ss = [None if sr is None else sr[i][j]
                          for sr in state_rows]
                    np_, ns = tree_map(name, p, g, ss, leaf)
                    nrow.append(np_)
                    for k in range(len(states)):
                        srows[k].append(ns[k])
                new_rows.append(nrow)
                for k in range(len(states)):
                    new_states[k].append(srows[k])
            return CellArray(new_rows), tuple(
                CellArray(r) for r in new_states)
        if isinstance(params, StructArray):
            if not isinstance(grads, StructArray) or \
                    grads.fields != params.fields or \
                    grads.size != params.size:
                err(name, "grad هم‌ساختار params باشد")
            state_data = []
            for s in states:
                if isinstance(s, StructArray):
                    state_data.append(s.data)
                elif isinstance(s, np.ndarray) \
                        and s.size == 0:
                    state_data.append(None)
                else:
                    err(name, "حالت هم‌ساختار params یا [] "
                        "باشد")
            new_data, new_states = [], \
                [[] for _ in states]
            for i, prow in enumerate(params.data):
                nrow = []
                srows = [[] for _ in states]
                for j, p in enumerate(prow):
                    g = grads.data[i][j]
                    nfields = {}
                    sfields = [{} for _ in states]
                    for f in params.fields:
                        ss = [None if sd is None
                              else sd[i][j][f]
                              for sd in state_data]
                        np_, ns = tree_map(
                            name, p[f], g[f], ss, leaf)
                        nfields[f] = np_
                        for k in range(len(states)):
                            sfields[k][f] = ns[k]
                    nrow.append(nfields)
                    for k in range(len(states)):
                        srows[k].append(sfields[k])
                new_data.append(nrow)
                for k in range(len(states)):
                    new_states[k].append(srows[k])
            return StructArray(params.fields, new_data), \
                tuple(StructArray(params.fields, r)
                      for r in new_states)
        p = arr_of(name, params, "params")
        g = arr_of(name, grads, "grad")
        if p.shape != g.shape:
            err(name, "grad هم‌اندازهٔ params باشد")
        ss = []
        for s in states:
            if s is None or (isinstance(s, np.ndarray)
                             and s.size == 0):
                ss.append(np.zeros(p.shape))
            else:
                sa = arr_of(name, s, "حالت بهینه‌ساز")
                if sa.shape != p.shape:
                    err(name, "حالت هم‌اندازهٔ params یا [] "
                        "باشد")
                ss.append(sa)
        return leaf(p, g, ss)

    def opt_scalars(name, args, defaults, checks):
        if len(args) > len(defaults):
            err(name, "آرگومان اضافی است")
        vals = list(defaults)
        for i, v in enumerate(args):
            vals[i] = scalar(name, v, checks[i][0])
            lo, hi = checks[i][1], checks[i][2]
            if not lo < vals[i] < hi:
                err(name, f"{checks[i][0]} در بازهٔ مستند "
                    "باشد")
        return vals

    def adamupdate(it, a):
        name = "adamupdate"
        if len(a) < 5:
            err(name, "[params,averageGrad,averageSqGrad] "
                "= adamupdate(params,grad,averageGrad,"
                "averageSqGrad,iteration) می‌خواهد")
        iteration = scalar(name, a[4], "iteration")
        if iteration != int(iteration) or iteration < 1:
            err(name, "iteration صحیح مثبت باشد")
        lr, b1, b2, eps = opt_scalars(
            name, a[5:], [0.001, 0.9, 0.999, 1e-8],
            [("learnRate", 0, math.inf),
             ("gradDecay", 0, 1), ("sqGradDecay", 0, 1),
             ("epsilon", 0, math.inf)])

        def leaf(p, g, ss):
            m = b1 * ss[0] + (1 - b1) * g
            v = b2 * ss[1] + (1 - b2) * g ** 2
            mhat = m / (1 - b1 ** iteration)
            vhat = v / (1 - b2 ** iteration)
            return p - lr * mhat / (np.sqrt(vhat) + eps), \
                (m, v)

        new_p, (m, v) = tree_map(name, a[0], a[1],
                                 [a[2], a[3]], leaf)
        return multi_out(it, [new_p, m, v])

    def rmspropupdate(it, a):
        name = "rmspropupdate"
        if len(a) < 3:
            err(name, "[params,averageSqGrad] = "
                "rmspropupdate(params,grad,averageSqGrad) "
                "می‌خواهد")
        lr, decay, eps = opt_scalars(
            name, a[3:], [0.001, 0.9, 1e-8],
            [("learnRate", 0, math.inf),
             ("sqGradDecay", 0, 1),
             ("epsilon", 0, math.inf)])

        def leaf(p, g, ss):
            v = decay * ss[0] + (1 - decay) * g ** 2
            return p - lr * g / (np.sqrt(v) + eps), (v,)

        new_p, (v,) = tree_map(name, a[0], a[1], [a[2]],
                               leaf)
        return multi_out(it, [new_p, v])

    def sgdmupdate(it, a):
        name = "sgdmupdate"
        if len(a) < 3:
            err(name, "[params,vel] = sgdmupdate(params,"
                "grad,vel) می‌خواهد")
        lr, momentum = opt_scalars(
            name, a[3:], [0.01, 0.9],
            [("learnRate", 0, math.inf),
             ("momentum", 0, 1)])

        def leaf(p, g, ss):
            vel = momentum * ss[0] - lr * g
            return p + vel, (vel,)

        new_p, (vel,) = tree_map(name, a[0], a[1], [a[2]],
                                 leaf)
        return multi_out(it, [new_p, vel])

    S = {}

    def add(name, fn, help_text, arity):
        S[name] = (fn, help_text, arity, cat)

    add("relu", relu,
        "Y = relu(X)\nفعال‌سازی ReLU: منفی‌ها صفر می‌شوند.\n"
        "مثال: y = relu([-1 2]); s = y(2)", (1, 1))
    add("leakyrelu", leakyrelu,
        "Y = leakyrelu(X)\nفعال‌سازی leaky ReLU با scale "
        "پیش‌فرض 0.01 برای منفی‌ها؛ leakyrelu(X,scale) نیز "
        "مستند است.\n"
        "مثال: y = leakyrelu([-100 2]); s = y(1)", (-1, 1))
    add("gelu", gelu,
        "Y = gelu(X)\nفعال‌سازی GELU با فرم دقیق erf و "
        "Approximation پیش‌فرض 'none'؛ 'tanh' تقریب مستند "
        "است.\n"
        "مثال: y = gelu([0 1]); s = y(2)", (-1, 1))
    add("sigmoid", sigmoid,
        "Y = sigmoid(X)\nفعال‌سازی sigmoid عنصری.\n"
        "مثال: y = sigmoid(0); s = y(1)", (1, 1))
    add("softmax", softmax,
        "Y = softmax(X)\nsoftmax روی بعد کانال (پیش‌فرض "
        "ستون‌ها کانال‌اند؛ DataFormat جای C را می‌گوید).\n"
        "مثال: y = softmax([0;0]); s = y(1)", (-1, 1))
    add("crossentropy",
        make_loss("crossentropy", elem_crossentropy,
                  ["ClassificationMode"]),
        "loss = crossentropy(Y,targets)\nزیان آنتروپی "
        "متقاطع؛ پیش‌فرض ClassificationMode='single-label' "
        "و Reduction='sum' و NormalizationFactor="
        "'batch-size'؛ 'multilabel' و weights و Mask مستندند.\n"
        "مثال: l = crossentropy([0.8;0.2],[1;0])", (-1, 1))
    add("l1loss", make_loss("l1loss", elem_l1),
        "loss = l1loss(Y,targets)\nزیان L1؛ پیش‌فرض "
        "Reduction='sum' و NormalizationFactor="
        "'batch-size' (MAE)؛ weights و Mask مستندند.\n"
        "مثال: l = l1loss([1 2],[1 4])", (-1, 1))
    add("l2loss", make_loss("l2loss", elem_l2),
        "loss = l2loss(Y,targets)\nزیان L2؛ پیش‌فرض "
        "Reduction='sum' و NormalizationFactor="
        "'batch-size' (MSE)؛ weights و Mask مستندند.\n"
        "مثال: l = l2loss([1 2],[1 4])", (-1, 1))
    add("huber",
        make_loss("huber", elem_huber, ["TransitionPoint"]),
        "loss = huber(Y,targets)\nزیان Huber با "
        "TransitionPoint پیش‌فرض 1 و Reduction='sum' و "
        "NormalizationFactor='batch-size'.\n"
        "مثال: l = huber([0 3],[0 0])", (-1, 1))
    add("adamupdate", adamupdate,
        "[params,averageGrad,averageSqGrad] = "
        "adamupdate(params,grad,averageGrad,averageSqGrad,"
        "iteration)\nبه‌روزرسانی Adam با پیش‌فرض learnRate="
        "0.001 و gradDecay=0.9 و sqGradDecay=0.999 و "
        "epsilon=1e-8؛ حالت تهی [] صفر است.\n"
        "مثال: [p,m,v] = adamupdate(1,0.5,[],[],1); "
        "s = p(1)", (-1, 3))
    add("rmspropupdate", rmspropupdate,
        "[params,averageSqGrad] = rmspropupdate(params,"
        "grad,averageSqGrad)\nبه‌روزرسانی RMSProp با "
        "پیش‌فرض learnRate=0.001 و sqGradDecay=0.9 و "
        "epsilon=1e-8؛ حالت تهی [] صفر است.\n"
        "مثال: [p,v] = rmspropupdate(1,0.5,[]); s = p(1)",
        (-1, 2))
    add("sgdmupdate", sgdmupdate,
        "[params,vel] = sgdmupdate(params,grad,vel)\n"
        "به‌روزرسانی SGDM با پیش‌فرض learnRate=0.01 و "
        "momentum=0.9؛ سرعت تهی [] صفر است.\n"
        "مثال: [p,v] = sgdmupdate(1,0.5,[]); s = p(1)",
        (-1, 2))
    return S
