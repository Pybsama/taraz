# -*- coding: utf-8 -*-
"""گام ۵۲۹ — بستن کاتالوگ D1 تا D8 هستهٔ Deep Learning گام ۵۲۶.

قرارداد هر نام تازه پیش از ساخت از صفحه‌های رسمی MathWorks
خوانده شد (فهرست در compat529-fa.md). نمایش زیرین شیءها
struct نشانگردار با فیلد DlKind است، به الگوی گام‌های ۵۱۳ تا
۵۲۵؛ mr.py دست نخورده و ثبت با glob خودکار ext_*.py است و
این ماژول چون ext_compat است پس از ext_fuzz526 بار می‌شود.

D1 نیمه‌بسته: dlarray قالب‌دار و بی‌قالب با extractdata و
dims و stripdims و finddim و isdlarray و class/isa/isobject؛
عملیات گام ۵۲۶ و عملگرهای حسابی و sum/mean و چند تابع
عنصری روی dlarray کار می‌کنند و خروجی dlarray می‌دهند.
مانده: داده فقط دوبعدی است (هستهٔ خانه ماتریسی است) و
فیلدهای Data/Format/Node در نمایش struct دیده می‌شوند.
D2 نیمه‌بسته: dlfeval و dlgradient با نوار مشتق معکوس
مرتبهٔ نخست روی عملگرها و فعال‌سازی‌ها و زیان‌ها و
fullyconnect و batchnorm و sum/mean و اندیس‌گذاری عددی؛
EnableHigherDerivatives=true خطای صریح می‌گیرد.
D3 نیمه‌بسته: هر هشت نام مانده ساخته شد و forward و لایه‌های
featureInput و fullyConnected و classification و regression
برای گردش‌کار کامل افزوده شد؛ trainNetwork شبکهٔ سری
ویژگی‌محور را واقعاً آموزش می‌دهد و معماری بیرون از این
زیرمجموعه خطای صریح می‌گیرد.
D4 نیمه‌بسته: قالب dlarray هنگام ساخت به ترتیب متعارف
SCBTU permute می‌شود، چنان‌که سند می‌گوید؛ transpose قالب
را می‌اندازد و اندیس‌گذاری با کولون در هسته نیست.
D5 بسته: پارامتر جدولی Layer/Parameter/Value (و جدول
سلولی عام) در هر سه بهینه‌ساز.
D6 بسته: WeightsFormat با نگاشت برچسبی وزن به محورهای Y.
D7 بسته: TargetCategories مستند ('exclusive' پیش‌فرض و
'independent')؛ صورت عددی پین گام ۵۲۶ نامستند بود و اصلاح شد.
D8 نیمه‌بسته: mask-included با ماسک اجباری و تقسیم بر شمار
ماسک هر مشاهده فازینگ شد؛ جای epsilon و برش لگاریتم همان
تفسیر برچسب‌خوردهٔ گام ۵۲۶ ماند.
"""
import copy
import math


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    TableArray = H["TableArray"]
    cat = "یادگیری عمیق"
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    ORIG_CAT = {}
    for _title, _names in _mr._HELP_CATEGORIES:
        for _n in _names:
            ORIG_CAT[_n] = _title
    PREV_BINOP = getattr(_mr, "_SYS_BINOP_HOOK", None)
    PREV_UNOP = getattr(_mr, "_SYS_UNOP_HOOK", None)
    PREV_TRANSPOSE = getattr(_mr, "_FIXED_TRANSPOSE_HOOK", None)
    PREV_STRUCT_CALL = getattr(_mr, "_STRUCT_CALL_HOOK", None)

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def num(x):
        return np.array([[float(x)]])

    # ---------- object marker ----------
    def kind_of(v):
        if isinstance(v, StructArray) and v.shape == (1, 1):
            return v.data[0][0].get("DlKind")
        return None

    def make_obj(kind, fields):
        fields = dict(fields)
        fields["DlKind"] = kind
        return StructArray(list(fields), [[fields]])

    def fields_of(v):
        return v.data[0][0]

    # ---------- dlarray core ----------
    RANK = {"S": 0, "C": 1, "B": 2, "T": 3, "U": 4}

    def valid_fmt(name, fmt):
        fmt = fmt.strip().upper()
        if any(c not in "SCTBU" for c in fmt):
            err(name, "قالب فقط برچسب‌های S و C و B و T و U "
                "دارد")
        for c in "CBT":
            if fmt.count(c) > 1:
                err(name, f"برچسب {c} حداکثر یک بار می‌آید")
        return fmt

    def is_dl(v):
        return kind_of(v) == "dlarray"

    def dl_data(v):
        return np.asarray(fields_of(v)["Data"], dtype=float)

    def dl_fmt(v):
        f = fields_of(v).get("Format", "")
        return f if isinstance(f, str) else ""

    def dl_node(v):
        n = fields_of(v).get("Node", 0)
        if isinstance(n, np.ndarray):
            return int(n.ravel()[0]) if n.size else 0
        return int(n or 0)

    def make_dl(data, fmt="", node=0):
        data = np.asarray(data, dtype=float)
        if data.ndim == 0:
            data = data.reshape(1, 1)
        if data.ndim != 2:
            err("dlarray", "دادهٔ این گام دوبعدی است؛ "
                "آرایهٔ چندبعدی ماندهٔ برچسب‌خوردهٔ D1 است")
        if fmt:
            fmt = valid_fmt("dlarray", fmt)
            if len(fmt) != 2:
                err("dlarray", "قالب این گام دو برچسب دارد؛ "
                    "قالب بلندتر ماندهٔ برچسب‌خوردهٔ D1 است")
            # canonical SCBTU order: permute data with labels
            order = sorted(range(2), key=lambda i: RANK[fmt[i]])
            if order != [0, 1]:
                data = np.ascontiguousarray(
                    data.transpose(order))
                fmt = "".join(fmt[i] for i in order)
        return make_obj("dlarray", {
            "Data": np.array(data, dtype=float),
            "Format": fmt, "Node": num(node)})

    # ---------- reverse-mode tape (D2) ----------
    # Shared on the mr module: alphacheck re-registers
    # every ext module in-process, and the chained hooks
    # from the first registration must see the same tape
    # as the second registration's dlfeval/dlgradient,
    # else y reads untracked after an alphacheck run
    # (coordinator fix, step 529 integration).
    TRACE = getattr(_mr, "_COMPAT529_TRACE", None)
    if TRACE is None:
        TRACE = {"active": False, "nodes": {}, "next": 1,
                 "consumed": set()}
        _mr._COMPAT529_TRACE = TRACE

    def new_node(parents):
        """parents: list of (node_id, vjp) with node_id > 0."""
        parents = [(i, f) for i, f in parents if i]
        if not TRACE["active"] or not parents:
            return 0
        nid = TRACE["next"]
        TRACE["next"] += 1
        TRACE["nodes"][nid] = parents
        return nid

    def leaf_node():
        nid = TRACE["next"]
        TRACE["next"] += 1
        TRACE["nodes"][nid] = []
        return nid

    def wrap_dl(data, fmt, parents):
        return make_dl(data, fmt, new_node(parents))

    def parent(v, vjp):
        return (dl_node(v), vjp) if is_dl(v) else (0, vjp)

    def adjoints(loss_node):
        adj = {loss_node: np.array([[1.0]])}
        for nid in sorted(TRACE["nodes"], reverse=True):
            if nid not in adj:
                continue
            g = adj[nid]
            for pid, vjp in TRACE["nodes"][nid]:
                contrib = np.asarray(vjp(g), dtype=float)
                if pid in adj:
                    adj[pid] = adj[pid] + contrib
                else:
                    adj[pid] = contrib
        return adj

    def unbroadcast(g, shape):
        g = np.asarray(g, dtype=float)
        if g.shape == shape:
            return g
        if shape == (1, 1):
            return np.array([[g.sum()]])
        out = g
        for axis in range(2):
            if shape[axis] == 1 and out.shape[axis] != 1:
                out = out.sum(axis=axis, keepdims=True)
        return np.broadcast_to(out, shape).copy()

    # ---------- generic input helpers ----------
    def matrix_of(name, v, what="ورودی"):
        if is_dl(v):
            return dl_data(v)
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

    def scalar_of(name, v, what):
        a = matrix_of(name, v, what)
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

    def text_opt(name, opts, key, allowed, default):
        if key not in opts:
            return default
        t = text_of(opts[key])
        if t is None or t.strip().lower() not in allowed:
            err(name, f"{key} یکی از {allowed} باشد")
        return t.strip().lower()

    def bool_opt(name, opts, key, default=False):
        if key not in opts:
            return default
        v = opts[key]
        t = text_of(v)
        if t is not None:
            if t.strip().lower() in ("true", "on"):
                return True
            if t.strip().lower() in ("false", "off"):
                return False
            err(name, f"{key} منطقی باشد")
        return scalar_of(name, v, key) != 0

    def fmt_opt(name, opts):
        if "DataFormat" not in opts:
            return None
        t = text_of(opts["DataFormat"])
        if t is None:
            err(name, "DataFormat رشته باشد")
        return valid_fmt(name, t)

    def resolve_fmt(name, v, opts, default="CB"):
        """Format of Y: formatted dlarray wins; DataFormat is
        for unformatted data (documented)."""
        given = fmt_opt(name, opts)
        if is_dl(v) and dl_fmt(v):
            if given is not None and given != dl_fmt(v):
                err(name, "DataFormat با قالب dlarray "
                    "نمی‌خواند")
            return dl_fmt(v)
        return given or default

    # ---------- dlarray constructor and accessors (D1/D4) ----------
    def dlarray_fn(it, a):
        name = "dlarray"
        if len(a) not in (1, 2):
            err(name, "dlX = dlarray(X) یا dlarray(X,fmt) "
                "می‌خواهد")
        if is_dl(a[0]) and len(a) == 1:
            return make_dl(dl_data(a[0]), dl_fmt(a[0]))
        data = matrix_of(name, a[0], "X")
        if len(a) == 1:
            return make_dl(data, "")
        t = text_of(a[1])
        if t is None:
            err(name, "fmt رشته باشد")
        fmt = t.strip().upper()
        if fmt == "":
            # documented: "" does not remove an existing format
            if is_dl(a[0]):
                return make_dl(data, dl_fmt(a[0]))
            return make_dl(data, "")
        fmt = valid_fmt(name, fmt)
        if len(fmt) == 1:
            # documented dlarray(v,dim): column vector, dim+'U'
            if min(data.shape) != 1:
                err(name, "dlarray(v,dim) بردار می‌خواهد")
            return make_dl(data.reshape(-1, 1), fmt + "U")
        if len(fmt) != 2:
            err(name, "قالب این گام دو برچسب دارد؛ قالب "
                "بلندتر ماندهٔ برچسب‌خوردهٔ D1 است")
        return make_dl(data, fmt)

    def extractdata_fn(it, a):
        if len(a) != 1 or not is_dl(a[0]):
            err("extractdata", "extractdata(dlX) می‌خواهد")
        if TRACE["active"] and dl_node(a[0]):
            err("extractdata", "extractdata روی آرگومان "
                "ردیابی‌شده ردیابی را می‌شکند (سند)")
        return np.array(dl_data(a[0]))

    def dims_fn(it, a):
        if len(a) != 1 or not is_dl(a[0]):
            err("dims", "dims(dlX) می‌خواهد")
        return dl_fmt(a[0])

    def stripdims_fn(it, a):
        if len(a) != 1 or not is_dl(a[0]):
            err("stripdims", "stripdims(dlX) می‌خواهد")
        return make_dl(dl_data(a[0]), "", dl_node(a[0]))

    def finddim_fn(it, a):
        if len(a) != 2 or not is_dl(a[0]):
            err("finddim", "finddim(dlX,label) می‌خواهد")
        t = text_of(a[1])
        if t is None or len(t.strip()) != 1:
            err("finddim", "label یک حرف باشد")
        fmt = dl_fmt(a[0])
        label = t.strip().upper()
        if label in fmt:
            return num(fmt.index(label) + 1)
        return np.zeros((0, 0))

    def isdlarray_fn(it, a):
        if len(a) != 1:
            err("isdlarray", "isdlarray(X) می‌خواهد")
        return np.array([[is_dl(a[0])]])

    # ---------- identity (D1/D3) ----------
    CLASS_OF = {
        "dlarray": "dlarray",
        "reluLayer": "nnet.cnn.layer.ReLULayer",
        "softmaxLayer": "nnet.cnn.layer.SoftmaxLayer",
        "fullyConnectedLayer":
            "nnet.cnn.layer.FullyConnectedLayer",
        "featureInputLayer":
            "nnet.cnn.layer.FeatureInputLayer",
        "classificationLayer":
            "nnet.cnn.layer.ClassificationOutputLayer",
        "regressionLayer":
            "nnet.cnn.layer.RegressionOutputLayer",
        "layerGraph": "nnet.cnn.LayerGraph",
        "dlnetwork": "dlnetwork",
        "trainingOptionsSGDM": "nnet.cnn.TrainingOptionsSGDM",
        "trainingOptionsAdam": "nnet.cnn.TrainingOptionsAdam",
        "trainingOptionsRMSProp":
            "nnet.cnn.TrainingOptionsRMSProp",
    }
    LAYER_KINDS = {"reluLayer", "softmaxLayer",
                   "fullyConnectedLayer", "featureInputLayer",
                   "classificationLayer", "regressionLayer"}

    def class529(it, a):
        k = kind_of(a[0]) if a else None
        if k in CLASS_OF:
            return CLASS_OF[k]
        return ORIG["class"](it, a)

    def isa529(it, a):
        k = kind_of(a[0]) if a else None
        if k in CLASS_OF and len(a) == 2:
            t = text_of(a[1])
            if t is not None:
                supers = {CLASS_OF[k]}
                if k in LAYER_KINDS:
                    supers |= {"nnet.cnn.layer.Layer",
                               "nnet.layer.Layer"}
                if k.startswith("trainingOptions"):
                    supers.add("nnet.cnn.TrainingOptions")
                return np.array([[t.strip() in supers]])
        return ORIG["isa"](it, a)

    def isobject529(it, a):
        if a and kind_of(a[0]) in CLASS_OF:
            return np.array([[True]])
        return ORIG["isobject"](it, a)

    def fieldnames529(it, a):
        if a and kind_of(a[0]) in CLASS_OF:
            names = [f for f in a[0].fields if f != "DlKind"]
            return CellArray([[n] for n in names])
        return ORIG["fieldnames"](it, a)

    def size529(it, a):
        if a and is_dl(a[0]):
            shape = dl_data(a[0]).shape
            if len(a) == 1:
                return np.array([[shape[0], shape[1]]],
                                dtype=float)
            d = int(scalar_of("size", a[1], "dim"))
            return num(shape[d - 1] if d in (1, 2) else 1)
        return ORIG["size"](it, a)

    def numel529(it, a):
        if a and is_dl(a[0]):
            return num(dl_data(a[0]).size)
        return ORIG["numel"](it, a)

    def ndims529(it, a):
        if a and is_dl(a[0]):
            return num(len(dl_fmt(a[0])) or 2)
        return ORIG["ndims"](it, a)

    def length529(it, a):
        if a and is_dl(a[0]):
            return num(max(dl_data(a[0]).shape))
        return ORIG["length"](it, a)

    def isempty529(it, a):
        if a and is_dl(a[0]):
            return np.array([[dl_data(a[0]).size == 0]])
        return ORIG["isempty"](it, a)

    # ---------- activations on dlarray ----------
    def act_core(name, v, fn, deriv, fmt=None):
        x = dl_data(v) if is_dl(v) else matrix_of(name, v, "X")
        y = fn(x)
        d = deriv(x, y)
        out_fmt = fmt if fmt is not None else (
            dl_fmt(v) if is_dl(v) else "")
        return wrap_dl(y, out_fmt,
                       [parent(v, lambda g, d=d: g * d)])

    def relu529(it, a):
        if not a or not is_dl(a[0]):
            return ORIG["relu"](it, a)
        if len(a) != 1:
            err("relu", "Y = relu(X) می‌خواهد")
        return act_core("relu", a[0],
                        lambda x: np.maximum(x, 0.0),
                        lambda x, y: (x > 0).astype(float))

    def leakyrelu529(it, a):
        if not a or not is_dl(a[0]):
            return ORIG["leakyrelu"](it, a)
        if len(a) not in (1, 2):
            err("leakyrelu", "leakyrelu(X[,scale]) می‌خواهد")
        scale = scalar_of("leakyrelu", a[1], "scale") \
            if len(a) == 2 else 0.01
        return act_core(
            "leakyrelu", a[0],
            lambda x: np.where(x >= 0, x, scale * x),
            lambda x, y: np.where(x >= 0, 1.0, scale))

    def gelu529(it, a):
        if not a or not is_dl(a[0]):
            return ORIG["gelu"](it, a)
        opts = nv_pairs("gelu", a[1:], ["Approximation"])
        approx = text_opt("gelu", opts, "Approximation",
                          ("none", "tanh"), "none")
        if approx == "tanh":
            c = math.sqrt(2 / math.pi)

            def fn(x):
                return 0.5 * x * (1 + np.tanh(
                    c * (x + 0.044715 * x ** 3)))

            def deriv(x, y):
                u = c * (x + 0.044715 * x ** 3)
                th = np.tanh(u)
                return 0.5 * (1 + th) + 0.5 * x * (
                    1 - th ** 2) * c * (
                    1 + 3 * 0.044715 * x ** 2)
        else:
            erf = np.vectorize(math.erf)

            def fn(x):
                return 0.5 * x * (1 + erf(x / math.sqrt(2)))

            def deriv(x, y):
                phi = np.exp(-0.5 * x ** 2) / math.sqrt(
                    2 * math.pi)
                return 0.5 * (1 + erf(x / math.sqrt(2))) \
                    + x * phi
        return act_core("gelu", a[0], fn, deriv)

    def sigmoid529(it, a):
        if not a or not is_dl(a[0]):
            return ORIG["sigmoid"](it, a)
        if len(a) != 1:
            err("sigmoid", "Y = sigmoid(X) می‌خواهد")

        def fn(x):
            out = np.empty_like(x)
            pos = x >= 0
            out[pos] = 1 / (1 + np.exp(-x[pos]))
            e = np.exp(x[~pos])
            out[~pos] = e / (1 + e)
            return out
        return act_core("sigmoid", a[0], fn,
                        lambda x, y: y * (1 - y))

    def softmax_core(v, fmt):
        x = dl_data(v) if is_dl(v) else matrix_of(
            "softmax", v, "X")
        if "C" not in fmt:
            err("softmax", "قالب بعد کانال C ندارد")
        axis = fmt.index("C")
        z = x - np.max(x, axis=axis, keepdims=True)
        e = np.exp(z)
        y = e / np.sum(e, axis=axis, keepdims=True)

        def vjp(g, y=y, axis=axis):
            return y * (g - np.sum(g * y, axis=axis,
                                   keepdims=True))
        out_fmt = dl_fmt(v) if is_dl(v) and dl_fmt(v) else ""
        return wrap_dl(y, out_fmt, [parent(v, vjp)])

    def softmax529(it, a):
        if not a or not is_dl(a[0]):
            return ORIG["softmax"](it, a)
        opts = nv_pairs("softmax", a[1:], ["DataFormat"])
        fmt = resolve_fmt("softmax", a[0], opts)
        return softmax_core(a[0], fmt)

    # ---------- elementwise functions and reductions ----------
    def elem_fn529(name, fn, deriv):
        def wrapped(it, a):
            if not a or not is_dl(a[0]) or len(a) != 1:
                return ORIG[name](it, a)
            return act_core(name, a[0], fn, deriv)
        return wrapped

    def reduce529(name):
        def wrapped(it, a):
            if not a or not is_dl(a[0]):
                return ORIG[name](it, a)
            x = dl_data(a[0])
            if len(a) == 1:
                axes = (0,) if x.shape[0] != 1 else (1,)
                keep = True
            elif text_of(a[1]) is not None:
                if text_of(a[1]).strip().lower() != "all":
                    err(name, f"{name}(X,'all') یا "
                        f"{name}(X,dim) می‌خواهد")
                axes, keep = (0, 1), False
            else:
                dims = matrix_of(name, a[1], "dim").ravel()
                axes = tuple(int(d) - 1 for d in dims)
                if any(d not in (0, 1) for d in axes):
                    err(name, "dim این گام 1 یا 2 است")
                keep = True
            if name == "sum":
                y = x.sum(axis=axes, keepdims=keep)
                scale = 1.0
            else:
                n = 1
                for ax in axes:
                    n *= x.shape[ax]
                y = x.mean(axis=axes, keepdims=keep)
                scale = 1.0 / n
            if not keep:
                y = np.atleast_2d(y)

            def vjp(g, shape=x.shape, axes=axes, keep=keep,
                    scale=scale):
                gg = np.asarray(g, dtype=float)
                if not keep:
                    gg = gg.reshape(
                        [1 if ax in axes else shape[ax]
                         for ax in range(2)])
                return np.broadcast_to(
                    gg * scale, shape).copy()
            fmt = dl_fmt(a[0]) if keep else ""
            return wrap_dl(np.atleast_2d(y), fmt,
                           [parent(a[0], vjp)])
        return wrapped

    # ---------- losses (D6/D7/D8) ----------
    def map_weights(name, w, wf, yshape, fmt):
        if wf is None:
            if w.size == 1:
                return np.full(yshape, w.ravel()[0])
            if w.shape == (yshape[0], 1) or \
                    w.shape == (1, yshape[1]):
                return np.broadcast_to(w, yshape).copy()
            if w.shape == yshape:
                return w
            err(name, "weights اسکالر یا هم‌اندازهٔ Y یا "
                "بردار کانال/دسته باشد")
        wf = valid_fmt(name, wf)
        if len(wf) == 1:
            # single label: the nonsingleton dimension carries it
            axis = 0 if w.shape[0] != 1 else 1
            labels = ["U", "U"]
            labels[axis] = wf
            wf = "".join(labels)
        if len(wf) != 2:
            err(name, "WeightsFormat این گام دو برچسب دارد")
        # assign each weights axis to a Y axis by label; 'U'
        # axes take the remaining Y axes in order
        assign = [None, None]  # weights axis -> Y axis
        used = set()
        for wax, label in enumerate(wf):
            if label != "U":
                if label not in fmt:
                    err(name, f"برچسب {label} در قالب Y نیست")
                assign[wax] = fmt.index(label)
                used.add(assign[wax])
        rest = [ax for ax in range(2) if ax not in used]
        for wax in range(2):
            if assign[wax] is None:
                if not rest:
                    err(name, "WeightsFormat با Y نمی‌خواند")
                assign[wax] = rest.pop(0)
        for wax in range(2):
            yax = assign[wax]
            if w.shape[wax] not in (1, yshape[yax]):
                err(name, "اندازهٔ weights با بعد متناظر Y "
                    "نمی‌خواند")
        # transpose weights into Y axis order, then broadcast
        perm = [assign.index(0), assign.index(1)]
        return np.broadcast_to(
            w.transpose(perm), yshape).copy()

    def loss529(name, elem_fn):
        def wrapped(it, a):
            if len(a) < 2:
                err(name, f"loss = {name}(Y,targets) می‌خواهد")
            yv, tv = a[0], a[1]
            y = matrix_of(name, yv, "Y")
            t = matrix_of(name, tv, "targets")
            if y.shape != t.shape or y.size == 0:
                err(name, "Y و targets هم‌اندازه و ناتهی باشند")
            rest = list(a[2:])
            weights = None
            if rest and text_of(rest[0]) is None:
                weights = matrix_of(name, rest[0], "weights")
                rest = rest[1:]
            extra = ["ClassificationMode", "TargetCategories"] \
                if name == "crossentropy" else (
                    ["TransitionPoint"] if name == "huber"
                    else [])
            opts = nv_pairs(name, rest,
                            ["Reduction",
                             "NormalizationFactor", "Mask",
                             "DataFormat", "WeightsFormat"]
                            + extra)
            fmt = resolve_fmt(name, yv, opts)
            if len(fmt) != 2:
                err(name, "قالب این گام دو برچسب دارد")
            wf = None
            if "WeightsFormat" in opts:
                wf = text_of(opts["WeightsFormat"])
                if wf is None:
                    err(name, "WeightsFormat رشته باشد")
                if weights is None:
                    err(name, "WeightsFormat بی‌weights معنا "
                        "ندارد")
            w = np.ones(y.shape) if weights is None else \
                map_weights(name, weights, wf, y.shape, fmt)
            mask = np.ones(y.shape)
            if "Mask" in opts:
                mask = matrix_of(name, opts["Mask"], "Mask")
                if mask.shape != y.shape:
                    err(name, "Mask هم‌اندازهٔ Y باشد")
                mask = (mask != 0).astype(float)
            reduction = text_opt(name, opts, "Reduction",
                                 ("sum", "none"), "sum")
            norm = "batch-size"
            if "NormalizationFactor" in opts:
                v = opts["NormalizationFactor"]
                tv_ = text_of(v)
                if tv_ is not None:
                    if tv_.strip().lower() not in (
                            "batch-size", "all-elements",
                            "mask-included", "none"):
                        err(name, "NormalizationFactor "
                            "مستند نیست")
                    norm = tv_.strip().lower()
                else:
                    norm = scalar_of(
                        name, v, "NormalizationFactor")
                    if norm <= 0:
                        err(name, "NormalizationFactor مثبت "
                            "باشد")
            elem, deriv = elem_fn(name, y, t, opts)
            weighted = mask * w * elem
            if reduction == "none":
                out = weighted
                factor = mask * w
            else:
                if isinstance(norm, float):
                    denom = norm
                    factor = mask * w / denom
                    out = np.array([[weighted.sum() / denom]])
                elif norm == "none":
                    factor = mask * w
                    out = np.array([[weighted.sum()]])
                elif norm == "all-elements":
                    factor = mask * w / y.size
                    out = np.array(
                        [[weighted.sum() / y.size]])
                elif norm == "mask-included":
                    if "Mask" not in opts:
                        err(name, "NormalizationFactor="
                            "'mask-included' ماسک می‌خواهد "
                            "(سند)")
                    if "B" not in fmt:
                        err(name, "mask-included بعد B "
                            "می‌خواهد")
                    baxis = fmt.index("B")
                    counts = mask.sum(axis=1 - baxis)
                    per = weighted.sum(axis=1 - baxis)
                    total = np.sum(np.where(
                        counts > 0,
                        per / np.maximum(counts, 1), 0.0))
                    out = np.array([[total]])
                    inv = np.where(
                        counts > 0,
                        1.0 / np.maximum(counts, 1), 0.0)
                    shape = [1, 1]
                    shape[baxis] = len(inv)
                    factor = mask * w * inv.reshape(shape)
                else:  # batch-size
                    if "B" not in fmt:
                        err(name, "NormalizationFactor="
                            "'batch-size' بعد B می‌خواهد")
                    batch = y.shape[fmt.index("B")]
                    factor = mask * w / batch
                    out = np.array(
                        [[weighted.sum() / batch]])
            if not is_dl(yv):
                return out
            if is_dl(tv) and dl_node(tv):
                err(name, "مشتق نسبت به targets در این گام "
                    "نیست (ماندهٔ D2)")
            grad_elem = factor * deriv
            return wrap_dl(
                out, "",
                [parent(yv, lambda g, ge=grad_elem:
                        np.broadcast_to(g, ge.shape) * ge
                        if g.size == 1 else g * ge)])
        return wrapped

    def elem_l1(name, y, t, opts):
        return np.abs(y - t), np.sign(y - t)

    def elem_l2(name, y, t, opts):
        return (y - t) ** 2, 2 * (y - t)

    def elem_huber(name, y, t, opts):
        delta = 1.0
        if "TransitionPoint" in opts:
            delta = scalar_of(name, opts["TransitionPoint"],
                              "TransitionPoint")
            if delta <= 0:
                err(name, "TransitionPoint مثبت باشد")
        d = y - t
        ad = np.abs(d)
        elem = np.where(ad <= delta, 0.5 * d ** 2,
                        delta * (ad - 0.5 * delta))
        deriv = np.where(ad <= delta, d,
                         delta * np.sign(d))
        return elem, deriv

    def elem_crossentropy(name, y, t, opts):
        mode = None
        if "ClassificationMode" in opts:
            mode = text_opt(name, opts, "ClassificationMode",
                            ("single-label", "multilabel",
                             "multi-label"), "single-label")
            mode = "multilabel" if "multi" in mode \
                else "single-label"
        if "TargetCategories" in opts:
            tc = text_of(opts["TargetCategories"])
            if tc is None or tc.strip().lower() not in (
                    "exclusive", "independent"):
                err(name, "TargetCategories برابر "
                    "'exclusive' (پیش‌فرض) یا 'independent' "
                    "است (سند)؛ صورت عددی مستند نیست")
            tc_mode = "single-label" \
                if tc.strip().lower() == "exclusive" \
                else "multilabel"
            if mode is not None and mode != tc_mode:
                err(name, "ClassificationMode و "
                    "TargetCategories ناسازگارند")
            mode = tc_mode
        if mode is None:
            mode = "single-label"
        if np.any(y < 0) or np.any(y > 1):
            err(name, "پیش‌بینی crossentropy در [0,1] باشد")
        with np.errstate(divide="ignore", invalid="ignore"):
            pos = np.where(t == 0, 0.0, -t * np.log(y))
            dpos = np.where(t == 0, 0.0, -t / y)
            if mode == "single-label":
                return pos, dpos
            neg = np.where(t == 1, 0.0,
                           -(1 - t) * np.log(1 - y))
            dneg = np.where(t == 1, 0.0,
                            (1 - t) / (1 - y))
            return pos + neg, dpos + dneg

    # ---------- optimizers with table params (D5) ----------
    def is_empty_state(v):
        return v is None or (isinstance(v, np.ndarray)
                             and v.size == 0)

    def table_leaves(name, tbl):
        """Return (kind, leaves) where leaves is a list of rows;
        each row a list of leaf values.  Documented form is
        Layer/Parameter/Value; a generic table of cell
        variables is the container form."""
        names = list(tbl.names)
        if set(names) == {"Layer", "Parameter", "Value"}:
            vi = names.index("Value")
            col = tbl.cols[vi]
            if not isinstance(col, CellArray):
                err(name, "متغیر Value جدول سلولی باشد")
            return "lpv", [[row[0]] for row in col.data]
        leaves = []
        for i in range(tbl.height):
            row = []
            for col in tbl.cols:
                if not isinstance(col, CellArray):
                    err(name, "جدول پارامتر متغیرهای سلولی "
                        "یا Layer/Parameter/Value می‌خواهد")
                row.append(col.data[i][0])
            leaves.append(row)
        return "generic", leaves

    def table_rebuild(tbl, kind, leaves):
        names = list(tbl.names)
        try:
            out = tbl.copy()
        except Exception:
            out = TableArray(names, list(tbl.cols),
                             getattr(tbl, "rownames", None))
        if kind == "lpv":
            vi = names.index("Value")
            out.cols[vi] = CellArray(
                [[row[0]] for row in leaves])
        else:
            for j in range(len(names)):
                out.cols[j] = CellArray(
                    [[leaves[i][j]]
                     for i in range(len(leaves))])
        return out

    def table_text_col(tbl, var):
        col = tbl.cols[list(tbl.names).index(var)]
        if isinstance(col, CellArray):
            return [text_of(row[0]) for row in col.data]
        return [None] * tbl.height

    def opt_tree(name, params, grads, states, leaf):
        if isinstance(params, TableArray):
            if not isinstance(grads, TableArray) or \
                    list(grads.names) != list(params.names) or \
                    grads.height != params.height:
                err(name, "grad جدولی هم‌متغیر و هم‌ارتفاع "
                    "params باشد")
            kind, pleaves = table_leaves(name, params)
            _, gleaves = table_leaves(name, grads)
            if kind == "lpv":
                for var in ("Layer", "Parameter"):
                    if table_text_col(params, var) != \
                            table_text_col(grads, var):
                        err(name, f"ستون {var} grad با params "
                            "نمی‌خواند")
            state_leaves = []
            for s in states:
                if is_empty_state(s):
                    state_leaves.append(None)
                elif isinstance(s, TableArray):
                    if list(s.names) != list(params.names) \
                            or s.height != params.height:
                        err(name, "حالت جدولی هم‌ساختار "
                            "params یا [] باشد")
                    state_leaves.append(
                        table_leaves(name, s)[1])
                else:
                    err(name, "حالت هم‌ساختار params یا [] "
                        "باشد")
            new_leaves = []
            new_states = [[[] for _ in row]
                          for row in pleaves]
            state_out = [[] for _ in states]
            for i, row in enumerate(pleaves):
                nrow = []
                srows = [[] for _ in states]
                for j, p in enumerate(row):
                    ss = [None if sl is None else sl[i][j]
                          for sl in state_leaves]
                    np_, ns = opt_tree(name, p,
                                       gleaves[i][j], ss,
                                       leaf)
                    nrow.append(np_)
                    for k in range(len(states)):
                        srows[k].append(ns[k])
                new_leaves.append(nrow)
                for k in range(len(states)):
                    state_out[k].append(srows[k])
            return table_rebuild(params, kind, new_leaves), \
                tuple(table_rebuild(params, kind, so)
                      for so in state_out)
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
                elif is_empty_state(s):
                    state_rows.append(None)
                else:
                    err(name, "حالت هم‌ساختار params یا [] "
                        "باشد")
            new_rows, new_states = [], [[] for _ in states]
            for i, prow in enumerate(params.data):
                nrow, srows = [], [[] for _ in states]
                for j, p in enumerate(prow):
                    ss = [None if sr is None else sr[i][j]
                          for sr in state_rows]
                    np_, ns = opt_tree(name, p,
                                       grads.data[i][j], ss,
                                       leaf)
                    nrow.append(np_)
                    for k in range(len(states)):
                        srows[k].append(ns[k])
                new_rows.append(nrow)
                for k in range(len(states)):
                    new_states[k].append(srows[k])
            return CellArray(new_rows), tuple(
                CellArray(r) for r in new_states)
        if isinstance(params, StructArray) and not is_dl(params):
            if not isinstance(grads, StructArray) or \
                    grads.fields != params.fields or \
                    grads.size != params.size:
                err(name, "grad هم‌ساختار params باشد")
            state_data = []
            for s in states:
                if isinstance(s, StructArray):
                    state_data.append(s.data)
                elif is_empty_state(s):
                    state_data.append(None)
                else:
                    err(name, "حالت هم‌ساختار params یا [] "
                        "باشد")
            new_data, new_states = [], [[] for _ in states]
            for i, prow in enumerate(params.data):
                nrow, srows = [], [[] for _ in states]
                for j, p in enumerate(prow):
                    g = grads.data[i][j]
                    nfields = {}
                    sfields = [{} for _ in states]
                    for f in params.fields:
                        ss = [None if sd is None
                              else sd[i][j][f]
                              for sd in state_data]
                        np_, ns = opt_tree(name, p[f], g[f],
                                           ss, leaf)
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
        p = matrix_of(name, params, "params")
        g = matrix_of(name, grads, "grad")
        if p.shape != g.shape:
            err(name, "grad هم‌اندازهٔ params باشد")
        ss = []
        for s in states:
            if s is None or is_empty_state(s):
                ss.append(np.zeros(p.shape))
            else:
                sa = matrix_of(name, s, "حالت بهینه‌ساز")
                if sa.shape != p.shape:
                    err(name, "حالت هم‌اندازهٔ params یا [] "
                        "باشد")
                ss.append(sa)
        new_p, new_ss = leaf(p, g, ss)
        if is_dl(params):
            fmt = dl_fmt(params)
            return make_dl(new_p, fmt), tuple(
                make_dl(s, fmt) for s in new_ss)
        return new_p, tuple(new_ss)

    def opt_scalars(name, args, defaults, checks):
        if len(args) > len(defaults):
            err(name, "آرگومان اضافی است")
        vals = list(defaults)
        for i, v in enumerate(args):
            vals[i] = scalar_of(name, v, checks[i][0])
            lo, hi = checks[i][1], checks[i][2]
            if not lo < vals[i] < hi:
                err(name, f"{checks[i][0]} در بازهٔ مستند "
                    "باشد")
        return vals

    def adamupdate529(it, a):
        name = "adamupdate"
        if len(a) < 5:
            err(name, "[params,averageGrad,averageSqGrad] "
                "= adamupdate(params,grad,averageGrad,"
                "averageSqGrad,iteration) می‌خواهد")
        iteration = scalar_of(name, a[4], "iteration")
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
        new_p, (m, v) = opt_tree(name, a[0], a[1],
                                 [a[2], a[3]], leaf)
        return multi_out(it, [new_p, m, v])

    def rmspropupdate529(it, a):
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
        new_p, (v,) = opt_tree(name, a[0], a[1], [a[2]],
                               leaf)
        return multi_out(it, [new_p, v])

    def sgdmupdate529(it, a):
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
        new_p, (vel,) = opt_tree(name, a[0], a[1], [a[2]],
                                 leaf)
        return multi_out(it, [new_p, vel])

    # ---------- fullyconnect / batchnorm (D3) ----------
    def fullyconnect_core(xv, wv, bv, fmt):
        x = matrix_of("fullyconnect", xv, "X")
        w = matrix_of("fullyconnect", wv, "weights")
        b = matrix_of("fullyconnect", bv, "bias").ravel()
        if fmt == "BC":
            # observations x features -> observations x outputs
            if w.shape[1] != x.shape[1] or \
                    b.size != w.shape[0]:
                err("fullyconnect", "weights برابر "
                    "outputSize-by-inputSize و bias برابر "
                    "outputSize باشد")
            y = x @ w.T + b
            parents = [
                parent(xv, lambda g, w=w: g @ w),
                parent(wv, lambda g, x=x: g.T @ x),
                parent(bv, lambda g: g.sum(axis=0)
                       .reshape(-1, 1)),
            ]
            return wrap_dl(y, "", parents)
        if fmt != "CB":
            err("fullyconnect", "قالب این گام 'CB' یا 'BC' "
                "است؛ قالب‌های فضایی ماندهٔ D3 است")
        if w.shape[1] != x.shape[0] or b.size != w.shape[0]:
            err("fullyconnect", "weights برابر "
                "outputSize-by-inputSize و bias برابر "
                "outputSize باشد")
        y = w @ x + b.reshape(-1, 1)
        parents = [
            parent(xv, lambda g, w=w: w.T @ g),
            parent(wv, lambda g, x=x: g @ x.T),
            parent(bv, lambda g: g.sum(axis=1)
                   .reshape(-1, 1)),
        ]
        out_fmt = "CB" if is_dl(xv) and dl_fmt(xv) else ""
        return wrap_dl(y, out_fmt, parents)

    def fullyconnect_fn(it, a):
        name = "fullyconnect"
        if len(a) < 3:
            err(name, "Y = fullyconnect(X,weights,bias) "
                "می‌خواهد")
        opts = nv_pairs(name, a[3:], ["DataFormat"])
        fmt = resolve_fmt(name, a[0], opts)
        return fullyconnect_core(a[0], a[1], a[2], fmt)

    def batchnorm_fn(it, a):
        name = "batchnorm"
        if len(a) < 3:
            err(name, "Y = batchnorm(X,offset,scaleFactor) "
                "می‌خواهد")
        # positional stats are numeric/dlarray; options start
        # at the first text argument
        first_text = next(
            (i for i in range(3, len(a))
             if text_of(a[i]) is not None), len(a))
        positional = list(a[:first_text])
        opts = nv_pairs(name, a[first_text:],
                        ["DataFormat", "Epsilon", "MeanDecay",
                         "VarianceDecay"])
        if len(positional) not in (3, 5):
            err(name, "batchnorm سه یا پنج ورودی موقعیتی "
                "می‌خواهد")
        xv, ov, sv = positional[0], positional[1], \
            positional[2]
        x = matrix_of(name, xv, "X")
        fmt = resolve_fmt(name, xv, opts)
        if "C" not in fmt:
            err(name, "X بعد کانال C می‌خواهد")
        caxis = fmt.index("C")
        baxis = 1 - caxis
        offset = matrix_of(name, ov, "offset").ravel()
        scale = matrix_of(name, sv, "scaleFactor").ravel()
        nchan = x.shape[caxis]
        if offset.size != nchan or scale.size != nchan:
            err(name, "offset و scaleFactor به شمار کانال "
                "باشند")
        eps = scalar_of(name, opts["Epsilon"], "Epsilon") \
            if "Epsilon" in opts else 1e-5
        if eps <= 0:
            err(name, "Epsilon مثبت باشد")
        mean_decay = scalar_of(
            name, opts["MeanDecay"], "MeanDecay") \
            if "MeanDecay" in opts else 0.1
        var_decay = scalar_of(
            name, opts["VarianceDecay"], "VarianceDecay") \
            if "VarianceDecay" in opts else 0.1
        for nm, dv in (("MeanDecay", mean_decay),
                       ("VarianceDecay", var_decay)):
            if not 0 <= dv <= 1:
                err(name, f"{nm} میان 0 و 1 باشد")
        # work in CB orientation internally
        xc = x if caxis == 0 else x.T
        batch_mu = xc.mean(axis=1)
        batch_var = xc.var(axis=1)  # population variance
        requested = it._nout_stack[-1] if hasattr(
            it, "_nout_stack") and it._nout_stack else 1
        if len(positional) == 5:
            given_mu = matrix_of(
                name, positional[3], "mu").ravel()
            given_var = matrix_of(
                name, positional[4], "sigmaSq").ravel()
            if given_mu.size != nchan or \
                    given_var.size != nchan:
                err(name, "mu و sigmaSq به شمار کانال باشند")
            if requested > 1:
                # running statistics: normalize with the
                # mini-batch statistics, update the moving
                # values (documented syntax)
                mu, var = batch_mu, batch_var
                out_mu = (1 - mean_decay) * given_mu \
                    + mean_decay * batch_mu
                out_var = (1 - var_decay) * given_var \
                    + var_decay * batch_var
                trained = False
            else:
                # trained statistics for prediction
                mu, var = given_mu, given_var
                out_mu, out_var = given_mu, given_var
                trained = True
        else:
            mu, var = batch_mu, batch_var
            out_mu, out_var = batch_mu, batch_var
            trained = False
        inv = 1.0 / np.sqrt(var + eps)
        xhat = (xc - mu.reshape(-1, 1)) * inv.reshape(-1, 1)
        yc = scale.reshape(-1, 1) * xhat \
            + offset.reshape(-1, 1)
        y = yc if caxis == 0 else yc.T

        def to_x_orientation(g):
            return g if caxis == 0 else g.T

        def vjp_x(g):
            gc = g if caxis == 0 else g.T
            dxhat = gc * scale.reshape(-1, 1)
            if trained:
                dxc = dxhat * inv.reshape(-1, 1)
            else:
                n = xc.shape[1]
                dxc = inv.reshape(-1, 1) / n * (
                    n * dxhat
                    - dxhat.sum(axis=1, keepdims=True)
                    - xhat * (dxhat * xhat).sum(
                        axis=1, keepdims=True))
            return to_x_orientation(dxc)

        def vjp_offset(g):
            gc = g if caxis == 0 else g.T
            return gc.sum(axis=1).reshape(-1, 1)

        def vjp_scale(g):
            gc = g if caxis == 0 else g.T
            return (gc * xhat).sum(axis=1).reshape(-1, 1)

        out_fmt = dl_fmt(xv) if is_dl(xv) and dl_fmt(xv) \
            else ""
        y_dl = wrap_dl(y, out_fmt, [
            parent(xv, vjp_x), parent(ov, vjp_offset),
            parent(sv, vjp_scale)])
        return multi_out(it, [y_dl,
                              out_mu.reshape(-1, 1),
                              out_var.reshape(-1, 1)])

    # ---------- operators on dlarray (D1/D2) ----------
    def operand_data(v):
        if is_dl(v):
            return dl_data(v)
        a = as_array(v)
        if isinstance(a, np.ndarray) and a.ndim == 2 and \
                not np.iscomplexobj(a):
            return a.astype(float)
        return None

    def dl_binop(op, lv, rv):
        if not is_dl(lv) and not is_dl(rv):
            return None
        la, ra = operand_data(lv), operand_data(rv)
        if la is None or ra is None:
            err("dlarray", f"عملگر {op} روی این ورودی در "
                "این گام نیست")
        fmt = ""
        for v in (lv, rv):
            if is_dl(v) and dl_fmt(v):
                fmt = dl_fmt(v)
                break
        if op in ("==", "~=", "<", ">", "<=", ">=", "&", "|"):
            out = {
                "==": la == ra, "~=": la != ra,
                "<": la < ra, ">": la > ra,
                "<=": la <= ra, ">=": la >= ra,
                "&": (la != 0) & (ra != 0),
                "|": (la != 0) | (ra != 0)}[op]
            return np.asarray(out, dtype=bool)
        if op == "*":
            if la.size == 1 or ra.size == 1:
                y = la * ra
                parents = [
                    parent(lv, lambda g, ra=ra, s=la.shape:
                           unbroadcast(g * ra, s)),
                    parent(rv, lambda g, la=la, s=ra.shape:
                           unbroadcast(g * la, s))]
            else:
                if la.shape[1] != ra.shape[0]:
                    err("dlarray", "ابعاد ضرب ماتریسی "
                        "نمی‌خواند")
                y = la @ ra
                fmt = ""
                parents = [
                    parent(lv, lambda g, ra=ra: g @ ra.T),
                    parent(rv, lambda g, la=la: la.T @ g)]
            return wrap_dl(y, fmt if y.shape in
                           (la.shape, ra.shape) else "",
                           parents)
        if op == "/":
            if ra.size != 1:
                err("dlarray", "تقسیم ماتریسی dlarray در "
                    "این گام نیست (ماندهٔ D2)")
            y = la / ra
            parents = [
                parent(lv, lambda g, ra=ra, s=la.shape:
                       unbroadcast(g / ra, s)),
                parent(rv, lambda g, la=la, ra=ra:
                       np.array([[np.sum(
                           g * -la / ra ** 2)]]))]
            return wrap_dl(y, fmt, parents)
        if op == "\\":
            if la.size != 1:
                err("dlarray", "تقسیم چپ ماتریسی dlarray "
                    "در این گام نیست (ماندهٔ D2)")
            y = ra / la
            parents = [
                parent(lv, lambda g, la=la, ra=ra:
                       np.array([[np.sum(
                           g * -ra / la ** 2)]])),
                parent(rv, lambda g, la=la, s=ra.shape:
                       unbroadcast(g / la, s))]
            return wrap_dl(y, fmt, parents)
        if op in ("+", "-", ".*", "./", ".^", "^"):
            if op == "^" and la.size != 1 and ra.size != 1:
                err("dlarray", "توان ماتریسی dlarray در "
                    "این گام نیست (ماندهٔ D2)")
            with np.errstate(divide="ignore",
                             invalid="ignore"):
                if op == "+":
                    y = la + ra
                    dl_ = lambda g: g
                    dr_ = lambda g: g
                elif op == "-":
                    y = la - ra
                    dl_ = lambda g: g
                    dr_ = lambda g: -g
                elif op == ".*":
                    y = la * ra
                    dl_ = lambda g, ra=ra: g * ra
                    dr_ = lambda g, la=la: g * la
                elif op == "./":
                    y = la / ra
                    dl_ = lambda g, ra=ra: g / ra
                    dr_ = lambda g, la=la, ra=ra: \
                        -g * la / ra ** 2
                else:  # .^ or scalar ^
                    y = la ** ra
                    dl_ = lambda g, la=la, ra=ra: \
                        g * ra * la ** (ra - 1)
                    dr_ = lambda g, la=la, y=y: \
                        g * y * np.log(la)
            parents = [
                parent(lv, lambda g, f=dl_, s=la.shape:
                       unbroadcast(f(g), s)),
                parent(rv, lambda g, f=dr_, s=ra.shape:
                       unbroadcast(f(g), s))]
            return wrap_dl(y, fmt, parents)
        err("dlarray", f"عملگر {op} روی dlarray در این "
            "گام نیست")

    def binop_hook(op, lv, rv):
        out = dl_binop(op, lv, rv)
        if out is not None:
            return out
        if PREV_BINOP is not None:
            return PREV_BINOP(op, lv, rv)
        return None

    def unop_hook(op, v):
        if is_dl(v):
            x = dl_data(v)
            if op == "-":
                return wrap_dl(-x, dl_fmt(v),
                               [parent(v, lambda g: -g)])
            if op == "+":
                return wrap_dl(x, dl_fmt(v),
                               [parent(v, lambda g: g)])
            if op == "~":
                return x == 0
            return None
        if PREV_UNOP is not None:
            return PREV_UNOP(op, v)
        return None

    def transpose_hook(v, conjugate):
        if is_dl(v):
            x = dl_data(v)
            # value-correct transpose; format dropped
            # (labelled remainder of D4)
            return wrap_dl(x.T.copy(), "",
                           [parent(v, lambda g: g.T.copy())])
        if PREV_TRANSPOSE is not None:
            return PREV_TRANSPOSE(v, conjugate)
        return None

    def dl_index(v, args):
        x = dl_data(v)
        if len(args) == 1:
            idx = matrix_of("dlarray", args[0], "اندیس")
            flat = idx.astype(int).ravel()
            if np.any(flat < 1) or np.any(flat > x.size):
                err("dlarray", "اندیس بیرون از بازه است")
            y = x.ravel(order="F")[flat - 1].reshape(
                idx.shape)
            shape, fmt = x.shape, ""

            def vjp(g, flat=flat, shape=shape):
                out = np.zeros(shape)
                np.add.at(out.ravel(order="F"), flat - 1,
                          np.asarray(g).ravel())
                return out
            return wrap_dl(y, fmt, [parent(v, vjp)])
        if len(args) == 2:
            rows = matrix_of(
                "dlarray", args[0], "اندیس سطر").astype(
                int).ravel()
            cols = matrix_of(
                "dlarray", args[1], "اندیس ستون").astype(
                int).ravel()
            if np.any(rows < 1) or np.any(
                    rows > x.shape[0]) or np.any(cols < 1) \
                    or np.any(cols > x.shape[1]):
                err("dlarray", "اندیس بیرون از بازه است")
            y = x[np.ix_(rows - 1, cols - 1)]
            shape = x.shape

            def vjp(g, rows=rows, cols=cols, shape=shape):
                out = np.zeros(shape)
                for i, r in enumerate(rows):
                    for j, c in enumerate(cols):
                        out[r - 1, c - 1] += g[i, j]
                return out
            return wrap_dl(y, dl_fmt(v), [parent(v, vjp)])
        err("dlarray", "اندیس‌گذاری dlarray این گام یک یا "
            "دو اندیس عددی می‌خواهد؛ کولون در هسته نیست "
            "(ماندهٔ D4)")

    def struct_call_hook(it, obj):
        if is_dl(obj):
            return lambda args: dl_index(obj, list(args))
        if PREV_STRUCT_CALL is not None:
            return PREV_STRUCT_CALL(it, obj)
        return None

    _mr._SYS_BINOP_HOOK = binop_hook
    _mr._SYS_UNOP_HOOK = unop_hook
    _mr._FIXED_TRANSPOSE_HOOK = transpose_hook
    _mr._STRUCT_CALL_HOOK = struct_call_hook

    # ---------- dlfeval / dlgradient (D2) ----------
    def deep_map(v, dl_fn):
        if is_dl(v):
            return dl_fn(v)
        if isinstance(v, CellArray):
            return CellArray([[deep_map(c, dl_fn)
                               for c in row]
                              for row in v.data])
        if isinstance(v, TableArray):
            try:
                out = v.copy()
            except Exception:
                out = TableArray(list(v.names), list(v.cols),
                                 getattr(v, "rownames", None))
            out.cols = [deep_map(c, dl_fn) for c in v.cols]
            return out
        if isinstance(v, StructArray):
            data = []
            for row in v.data:
                nrow = []
                for cell in row:
                    nrow.append({f: deep_map(cell[f], dl_fn)
                                 for f in v.fields})
                data.append(nrow)
            return StructArray(list(v.fields), data)
        return v

    def dlfeval_fn(it, a):
        name = "dlfeval"
        if not a or type(a[0]).__name__ != "FunctionHandle":
            err(name, "[...] = dlfeval(fun,args...) "
                "می‌خواهد")
        if TRACE["active"]:
            err(name, "dlfeval تودرتو پشتیبانی نمی‌شود (سند)")
        TRACE["active"] = True
        TRACE["nodes"] = {}
        TRACE["consumed"] = set()
        TRACE["next"] = 1
        try:
            traced = [deep_map(
                v, lambda dl: make_dl(dl_data(dl),
                                       dl_fmt(dl),
                                       leaf_node()))
                for v in a[1:]]
            requested = it._nout_stack[-1] \
                if getattr(it, "_nout_stack", None) else 1
            out = it.call_handle(a[0], traced,
                                 max(requested, 1))
            outs = list(out) if type(out).__name__ == \
                "MultiOut" else [out]
            stripped = [deep_map(
                o, lambda dl: make_dl(dl_data(dl),
                                       dl_fmt(dl), 0))
                for o in outs]
            return multi_out(it, stripped)
        finally:
            TRACE["active"] = False
            TRACE["nodes"] = {}
            TRACE["consumed"] = set()

    def grad_container(name, v, adj):
        if is_dl(v):
            nid = dl_node(v)
            if not nid:
                err(name, "ورودی dlgradient ردیابی نشده "
                    "است؛ dlgradient درون dlfeval و روی "
                    "dlarray ردیابی‌شده کار می‌کند (سند)")
            g = adj.get(nid)
            if g is None:
                g = np.zeros(dl_data(v).shape)
            return make_dl(np.asarray(g, dtype=float)
                           .reshape(dl_data(v).shape),
                           dl_fmt(v), 0)
        if isinstance(v, CellArray):
            return CellArray([[grad_container(name, c, adj)
                               for c in row]
                              for row in v.data])
        if isinstance(v, TableArray):
            try:
                out = v.copy()
            except Exception:
                out = TableArray(list(v.names), list(v.cols),
                                 getattr(v, "rownames", None))
            kind, leaves = table_leaves(name, v)
            gleaves = [[grad_container(name, leaf, adj)
                        for leaf in row] for row in leaves]
            return table_rebuild(out, kind, gleaves)
        if isinstance(v, StructArray):
            data = []
            for row in v.data:
                nrow = []
                for cell in row:
                    nrow.append({
                        f: grad_container(name, cell[f], adj)
                        if is_dl(cell[f]) or isinstance(
                            cell[f], (CellArray, TableArray,
                                      StructArray))
                        else cell[f]
                        for f in v.fields})
                data.append(nrow)
            return StructArray(list(v.fields), data)
        err(name, "متغیر dlgradient باید dlarray یا سلول یا "
            "struct یا جدولِ dlarray باشد (سند)")

    def dlgradient_fn(it, a):
        name = "dlgradient"
        if len(a) < 2:
            err(name, "grad = dlgradient(y,x) می‌خواهد")
        # trailing name-value options
        var_end = len(a)
        opts = {}
        i = 2
        while i < len(a):
            t = text_of(a[i])
            if t is not None and t.strip().lower() in (
                    "retaindata", "enablehigherderivatives",
                    "enablehigherorderderivatives"):
                if i + 1 >= len(a):
                    err(name, "گزینه مقدار می‌خواهد")
                key = "RetainData" if t.strip().lower() == \
                    "retaindata" else "EnableHigherDerivatives"
                opts[key] = a[i + 1]
                var_end = min(var_end, i)
                i += 2
            else:
                i += 1
        if bool_opt(name, opts, "EnableHigherDerivatives"):
            err(name, "مشتق مرتبهٔ بالاتر "
                "(EnableHigherDerivatives=true) در این گام "
                "ساخته نشده است (ماندهٔ D2)")
        y = a[0]
        if not is_dl(y) or dl_data(y).size != 1:
            err(name, "y باید dlarray اسکالر باشد (سند)")
        nid = dl_node(y)
        if not TRACE["active"] or not nid or \
                nid not in TRACE["nodes"]:
            err(name, "y ردیابی نشده است؛ dlgradient درون "
                "تابعی که dlfeval ارزیابی می‌کند کار "
                "می‌کند (سند)")
        if nid in TRACE["consumed"]:
            err(name, "ردیابی این y پس از dlgradient پیشین "
                "دور ریخته شده است؛ RetainData=true "
                "بگذار (سند)")
        adj = adjoints(nid)
        grads = [grad_container(name, v, adj)
                 for v in a[1:var_end]]
        if not bool_opt(name, opts, "RetainData"):
            TRACE["consumed"].add(nid)
        return multi_out(it, grads)

    # ---------- layers, layerGraph, dlnetwork (D3) ----------
    EMPTY = np.zeros((0, 0))

    def cellstr(vals):
        return CellArray([[v] for v in vals])

    LAYER_FIELDS = (
        "Name", "Description", "NumInputs", "NumOutputs",
        "InputNames", "OutputNames", "Type", "InputSize",
        "OutputSize", "Weights", "Bias",
        "WeightsInitializer", "BiasInitializer",
        "WeightLearnRateFactor", "BiasLearnRateFactor",
        "WeightL2Factor", "BiasL2Factor", "Normalization",
        "NormalizationDimension", "Mean",
        "StandardDeviation", "Min", "Max", "Classes")

    def layer_obj(kind, fields):
        # one shared field set for every layer kind, so the
        # canonical vertical layer array [l1;l2] concatenates
        # as a struct array in this core (labelled: fields of
        # other layer kinds are visible, empty)
        base = {f: EMPTY for f in LAYER_FIELDS}
        base.update({
            "Name": "", "Description": "",
            "NumInputs": num(1), "NumOutputs": num(1),
            "InputNames": cellstr(["in"]),
            "OutputNames": cellstr(["out"]), "Type": ""})
        base.update(fields)
        # Name first for display order
        ordered = {"Name": base.pop("Name")}
        ordered.update(base)
        return make_obj(kind, ordered)

    def name_opt(name, opts):
        if "Name" not in opts:
            return ""
        t = text_of(opts["Name"])
        if t is None:
            err(name, "Name رشته باشد")
        return t

    def relu_layer_fn(it, a):
        opts = nv_pairs("reluLayer", a, ["Name"])
        return layer_obj("reluLayer", {
            "Name": name_opt("reluLayer", opts),
            "Type": "ReLU"})

    def softmax_layer_fn(it, a):
        opts = nv_pairs("softmaxLayer", a, ["Name"])
        return layer_obj("softmaxLayer", {
            "Name": name_opt("softmaxLayer", opts),
            "Type": "Softmax"})

    def classification_layer_fn(it, a):
        opts = nv_pairs("classificationLayer", a,
                        ["Name", "Classes"])
        classes = opts.get("Classes", EMPTY)
        return layer_obj("classificationLayer", {
            "Name": name_opt("classificationLayer", opts),
            "Type": "Classification Output",
            "Classes": classes})

    def regression_layer_fn(it, a):
        opts = nv_pairs("regressionLayer", a, ["Name"])
        return layer_obj("regressionLayer", {
            "Name": name_opt("regressionLayer", opts),
            "Type": "Regression Output"})

    def feature_input_layer_fn(it, a):
        name = "featureInputLayer"
        if not a:
            err(name, "layer = featureInputLayer("
                "numFeatures) می‌خواهد")
        nfeat = scalar_of(name, a[0], "numFeatures")
        if nfeat != int(nfeat) or nfeat < 1:
            err(name, "numFeatures صحیح مثبت باشد")
        opts = nv_pairs(name, a[1:],
                        ["Name", "Normalization",
                         "NormalizationDimension", "Mean",
                         "StandardDeviation", "Min", "Max"])
        norm = text_opt(name, opts, "Normalization",
                        ("none", "zerocenter", "zscore",
                         "rescale-symmetric",
                         "rescale-zero-one"), "none")
        return layer_obj("featureInputLayer", {
            "Name": name_opt(name, opts),
            "Type": "Feature Input",
            "InputSize": num(nfeat),
            "Normalization": norm,
            "NormalizationDimension": "auto",
            "Mean": opts.get("Mean", EMPTY),
            "StandardDeviation": opts.get(
                "StandardDeviation", EMPTY),
            "Min": opts.get("Min", EMPTY),
            "Max": opts.get("Max", EMPTY)})

    def fc_layer_fn(it, a):
        name = "fullyConnectedLayer"
        if not a:
            err(name, "layer = fullyConnectedLayer("
                "outputSize) می‌خواهد")
        out_size = scalar_of(name, a[0], "outputSize")
        if out_size != int(out_size) or out_size < 1:
            err(name, "outputSize صحیح مثبت باشد")
        opts = nv_pairs(name, a[1:],
                        ["Name", "Weights", "Bias",
                         "WeightsInitializer",
                         "BiasInitializer", "InputSize",
                         "WeightLearnRateFactor",
                         "BiasLearnRateFactor",
                         "WeightL2Factor", "BiasL2Factor"])
        winit = text_opt(name, opts, "WeightsInitializer",
                         ("glorot", "he", "orthogonal",
                          "narrow-normal", "zeros", "ones"),
                         "glorot")
        binit = text_opt(name, opts, "BiasInitializer",
                         ("zeros", "narrow-normal", "ones"),
                         "zeros")
        return layer_obj("fullyConnectedLayer", {
            "Name": name_opt(name, opts),
            "Type": "Fully Connected",
            "InputSize": opts.get("InputSize", "auto"),
            "OutputSize": num(out_size),
            "Weights": opts.get("Weights", EMPTY),
            "Bias": opts.get("Bias", EMPTY),
            "WeightsInitializer": winit,
            "BiasInitializer": binit,
            "WeightLearnRateFactor": opts.get(
                "WeightLearnRateFactor", num(1)),
            "BiasLearnRateFactor": opts.get(
                "BiasLearnRateFactor", num(1)),
            "WeightL2Factor": opts.get("WeightL2Factor",
                                       num(1)),
            "BiasL2Factor": opts.get("BiasL2Factor",
                                     num(1))})

    def layers_of(name, v):
        if kind_of(v) == "layerGraph":
            cell = fields_of(v)["Layers"]
            return [row[0] for row in cell.data]
        if kind_of(v) in LAYER_KINDS:
            return [v]
        if isinstance(v, CellArray):
            layers = [c for row in v.data for c in row]
        elif isinstance(v, StructArray):
            layers = []
            for row in v.data:
                for cell in row:
                    layers.append(StructArray(
                        list(v.fields), [[dict(cell)]]))
        else:
            err(name, "لایه‌ها آرایهٔ لایه یا سلول لایه یا "
                "layerGraph باشند")
        for layer in layers:
            if kind_of(layer) not in LAYER_KINDS:
                err(name, "هر عضو لایهٔ مستند این گام باشد؛ "
                    "لایه‌های دیگر ماندهٔ D3 است")
        return layers

    DEFAULT_LAYER_NAME = {
        "reluLayer": "relu", "softmaxLayer": "softmax",
        "fullyConnectedLayer": "fc",
        "featureInputLayer": "input",
        "classificationLayer": "classification",
        "regressionLayer": "regression"}

    def named_layers(layers):
        out, seen = [], {}
        for layer in layers:
            fields = dict(fields_of(layer))
            nm = fields.get("Name", "")
            if not nm:
                base = DEFAULT_LAYER_NAME[kind_of(layer)]
                count = seen.get(base, 0)
                nm = base if count == 0 else f"{base}_{count}"
                fields["Name"] = nm
            seen[nm] = seen.get(nm, 0) + 1
            if seen[nm] > 1 and fields.get("Name") == nm:
                pass  # duplicate explicit names: labelled
            out.append(make_obj(kind_of(layer), {
                k: v for k, v in fields.items()
                if k != "DlKind"}))
        return out

    def connections_table(layers):
        src, dst = [], []
        for prev, nxt in zip(layers, layers[1:]):
            src.append(fields_of(prev)["Name"])
            dst.append(fields_of(nxt)["Name"])
        return TableArray(
            ["Source", "Destination"],
            [cellstr(src), cellstr(dst)])

    def lpv_table(rows):
        return TableArray(
            ["Layer", "Parameter", "Value"],
            [cellstr([r[0] for r in rows]),
             cellstr([r[1] for r in rows]),
             CellArray([[r[2]] for r in rows])])

    def layer_graph_fn(it, a):
        if len(a) != 1:
            err("layerGraph", "lgraph = layerGraph(layers) "
                "می‌خواهد")
        layers = named_layers(layers_of("layerGraph", a[0]))
        return make_obj("layerGraph", {
            "Layers": CellArray([[l] for l in layers]),
            "Connections": connections_table(layers)})

    def rng_of(it):
        rng = getattr(it, "_rng", None)
        return rng if rng is not None else \
            np.random.default_rng()

    def init_weights(rng, initializer, out_size, in_size):
        shape = (out_size, in_size)
        if initializer == "zeros":
            return np.zeros(shape)
        if initializer == "ones":
            return np.ones(shape)
        if initializer == "he":
            return rng.standard_normal(shape) * math.sqrt(
                2.0 / in_size)
        if initializer == "narrow-normal":
            return rng.standard_normal(shape) * 0.01
        if initializer == "orthogonal":
            m = rng.standard_normal(
                (max(shape), max(shape)))
            q, _ = np.linalg.qr(m)
            return q[:out_size, :in_size]
        bound = math.sqrt(6.0 / (in_size + out_size))
        return rng.uniform(-bound, bound, shape)

    def init_bias(rng, initializer, out_size):
        if initializer == "ones":
            return np.ones((out_size, 1))
        if initializer == "narrow-normal":
            return rng.standard_normal((out_size, 1)) * 0.01
        return np.zeros((out_size, 1))

    def build_dlnetwork(it, layers):
        layers = named_layers(layers)
        rng = rng_of(it)
        current = None
        rows = []
        initialized = True
        for layer in layers:
            k, f = kind_of(layer), fields_of(layer)
            if k == "featureInputLayer":
                current = int(f["InputSize"].ravel()[0])
            elif k == "fullyConnectedLayer":
                out_size = int(f["OutputSize"].ravel()[0])
                w, b = f["Weights"], f["Bias"]
                w = matrix_of("dlnetwork", w, "Weights") \
                    if isinstance(w, np.ndarray) \
                    and w.size else None
                b = matrix_of("dlnetwork", b, "Bias") \
                    if isinstance(b, np.ndarray) \
                    and b.size else None
                if w is None:
                    if current is None:
                        initialized = False
                        w = EMPTY
                    else:
                        w = init_weights(
                            rng, f["WeightsInitializer"],
                            out_size, current)
                if b is None:
                    b = init_bias(rng, f["BiasInitializer"],
                                  out_size) \
                        if current is not None else EMPTY
                rows.append((f["Name"], "Weights",
                             make_dl(w, "") if isinstance(
                                 w, np.ndarray) and w.size
                             else EMPTY))
                rows.append((f["Name"], "Bias",
                             make_dl(b, "") if isinstance(
                                 b, np.ndarray) and b.size
                             else EMPTY))
                current = out_size
        return make_obj("dlnetwork", {
            "Layers": CellArray([[l] for l in layers]),
            "Connections": connections_table(layers),
            "Learnables": lpv_table(rows),
            "State": lpv_table([]),
            "InputNames": cellstr(
                [fields_of(layers[0])["Name"]]
                if layers else []),
            "OutputNames": cellstr(
                [fields_of(layers[-1])["Name"]]
                if layers else []),
            "Initialized": np.array([[initialized]])})

    def dlnetwork_fn(it, a):
        if len(a) == 0:
            return build_dlnetwork(it, [])
        if len(a) != 1:
            err("dlnetwork", "net = dlnetwork(layers) یا "
                "dlnetwork(layerGraph) می‌خواهد")
        return build_dlnetwork(
            it, layers_of("dlnetwork", a[0]))

    def learnable_map(net_fields):
        tbl = net_fields.get("Learnables")
        out = {}
        if isinstance(tbl, TableArray):
            kind, leaves = table_leaves("forward", tbl)
            if kind == "lpv":
                layers = table_text_col(tbl, "Layer")
                params = table_text_col(tbl, "Parameter")
                for i, row in enumerate(leaves):
                    out[(layers[i], params[i])] = row[0]
        return out

    def forward_core(net, xv):
        f = fields_of(net)
        layers = [row[0] for row in f["Layers"].data]
        params = learnable_map(f)
        x = xv if is_dl(xv) else make_dl(
            matrix_of("forward", xv, "X"), "CB")
        for layer in layers:
            k, lf = kind_of(layer), fields_of(layer)
            if k == "featureInputLayer":
                norm = lf.get("Normalization", "none")
                data = dl_data(x)
                if norm in ("zerocenter", "zscore"):
                    mean = lf.get("Mean", EMPTY)
                    if isinstance(mean, np.ndarray) \
                            and mean.size:
                        data = data - np.asarray(
                            mean, dtype=float).reshape(-1, 1)
                    if norm == "zscore":
                        std = lf.get("StandardDeviation",
                                     EMPTY)
                        if isinstance(std, np.ndarray) \
                                and std.size:
                            data = data / np.asarray(
                                std, dtype=float).reshape(
                                -1, 1)
                    x = wrap_dl(data, dl_fmt(x) or "CB",
                                [parent(x, lambda g: g)])
            elif k == "fullyConnectedLayer":
                w = params.get((lf["Name"], "Weights"),
                               lf["Weights"])
                b = params.get((lf["Name"], "Bias"),
                               lf["Bias"])
                if isinstance(w, np.ndarray) and not w.size:
                    err("forward", "شبکه مقداردهی نشده است؛ "
                        "اندازهٔ ورودی معلوم نیست")
                x = fullyconnect_core(x, w, b, "CB")
            elif k == "reluLayer":
                x = act_core("relu", x,
                             lambda v: np.maximum(v, 0.0),
                             lambda v, y: (v > 0).astype(
                                 float))
            elif k == "softmaxLayer":
                x = softmax_core(x, dl_fmt(x) or "CB")
            elif k in ("classificationLayer",
                       "regressionLayer"):
                pass
            else:
                err("forward", f"لایهٔ {k} در این گام نیست")
        return x

    def forward_fn(it, a):
        if len(a) != 2 or kind_of(a[0]) != "dlnetwork":
            err("forward", "Y = forward(net,X) می‌خواهد")
        y = forward_core(a[0], a[1])
        state = fields_of(a[0]).get("State", lpv_table([]))
        return multi_out(it, [y, state])

    def predict529(it, a):
        if a and kind_of(a[0]) == "dlnetwork":
            if len(a) != 2:
                err("predict", "Y = predict(net,X) می‌خواهد")
            return forward_core(a[0], a[1])
        return ORIG["predict"](it, a)

    # ---------- trainingOptions / trainNetwork (D3) ----------
    def training_options_fn(it, a):
        name = "trainingOptions"
        if not a:
            err(name, "options = trainingOptions(solverName) "
                "می‌خواهد")
        solver = text_of(a[0])
        if solver is None or solver.strip().lower() not in (
                "sgdm", "adam", "rmsprop"):
            err(name, "solverName برابر 'sgdm' یا 'adam' یا "
                "'rmsprop' باشد؛ حل‌کننده‌های دیگر ماندهٔ "
                "D3 است")
        solver = solver.strip().lower()
        allowed = ["InitialLearnRate", "MaxEpochs",
                   "MiniBatchSize", "Shuffle",
                   "LearnRateSchedule", "LearnRateDropFactor",
                   "LearnRateDropPeriod", "L2Regularization",
                   "GradientThreshold",
                   "GradientThresholdMethod", "Verbose",
                   "VerboseFrequency", "Plots",
                   "ValidationData", "ValidationFrequency",
                   "ExecutionEnvironment", "OutputNetwork"]
        if solver == "sgdm":
            allowed.append("Momentum")
        if solver in ("adam", "rmsprop"):
            allowed += ["SquaredGradientDecayFactor",
                        "Epsilon"]
        if solver == "adam":
            allowed.append("GradientDecayFactor")
        opts = nv_pairs(name, a[1:], allowed)
        fields = {
            "SolverName": solver,
            "InitialLearnRate": num(
                {"sgdm": 0.01}.get(solver, 0.001)),
            "MaxEpochs": num(30),
            "MiniBatchSize": num(128),
            "Shuffle": "once",
            "LearnRateSchedule": "none",
            "LearnRateDropFactor": num(0.1),
            "LearnRateDropPeriod": num(10),
            "L2Regularization": num(0.0001),
            "GradientThreshold": num(math.inf),
            "GradientThresholdMethod": "l2norm",
            "Verbose": np.array([[True]]),
            "VerboseFrequency": num(50),
            "Plots": "none",
            "ValidationData": EMPTY,
            "ValidationFrequency": num(50),
            "ExecutionEnvironment": "auto",
            "OutputNetwork": "last-iteration",
        }
        if solver == "sgdm":
            fields["Momentum"] = num(0.9)
        if solver == "adam":
            fields["GradientDecayFactor"] = num(0.9)
            fields["SquaredGradientDecayFactor"] = num(0.999)
            fields["Epsilon"] = num(1e-8)
        if solver == "rmsprop":
            fields["SquaredGradientDecayFactor"] = num(0.9)
            fields["Epsilon"] = num(1e-8)
        for key, value in opts.items():
            if key in ("Shuffle", "LearnRateSchedule",
                       "GradientThresholdMethod", "Plots",
                       "ExecutionEnvironment",
                       "OutputNetwork"):
                t = text_of(value)
                if t is None:
                    err(name, f"{key} رشته باشد")
                fields[key] = t.strip().lower()
            elif key == "Verbose":
                fields[key] = np.array(
                    [[bool_opt(name, opts, key, True)]])
            elif key == "ValidationData":
                fields[key] = value
            else:
                fields[key] = num(scalar_of(name, value, key)
                                  if key !=
                                  "GradientThreshold"
                                  else matrix_of(
                                      name, value, key
                                  ).ravel()[0])
        def field_num(key):
            return float(fields[key].ravel()[0])
        if field_num("InitialLearnRate") <= 0:
            err(name, "InitialLearnRate مثبت باشد")
        for key in ("MaxEpochs", "MiniBatchSize",
                    "LearnRateDropPeriod",
                    "VerboseFrequency",
                    "ValidationFrequency"):
            v = field_num(key)
            if v != int(v) or v < 1:
                err(name, f"{key} صحیح مثبت باشد")
        for key in ("Momentum", "GradientDecayFactor",
                    "SquaredGradientDecayFactor",
                    "LearnRateDropFactor"):
            if key in fields and not 0 <= field_num(key) <= 1:
                err(name, f"{key} میان 0 و 1 باشد")
        if "Epsilon" in fields and field_num("Epsilon") <= 0:
            err(name, "Epsilon مثبت باشد")
        if field_num("L2Regularization") < 0:
            err(name, "L2Regularization نامنفی باشد")
        if fields["Shuffle"] not in ("once", "every-epoch",
                                     "never"):
            err(name, "Shuffle برابر 'once' یا "
                "'every-epoch' یا 'never' باشد")
        if fields["LearnRateSchedule"] not in ("none",
                                               "piecewise"):
            err(name, "LearnRateSchedule برابر 'none' یا "
                "'piecewise' باشد")
        kind = {"sgdm": "trainingOptionsSGDM",
                "adam": "trainingOptionsAdam",
                "rmsprop": "trainingOptionsRMSProp"}[solver]
        return make_obj(kind, fields)

    def train_network_fn(it, a):
        name = "trainNetwork"
        if len(a) != 4:
            err(name, "net = trainNetwork(X,Y,layers,"
                "options) می‌خواهد؛ صورت datastore ماندهٔ "
                "D3 است")
        x_obs = matrix_of(name, a[0], "X")
        layers = named_layers(layers_of(name, a[2]))
        options = a[3]
        if not str(kind_of(options)).startswith(
                "trainingOptions"):
            err(name, "options از trainingOptions باشد")
        of = fields_of(options)
        kinds = [kind_of(l) for l in layers]
        if "fullyConnectedLayer" not in kinds:
            err(name, "معماری این گام دست‌کم یک "
                "fullyConnectedLayer می‌خواهد؛ معماری‌های "
                "دیگر ماندهٔ D3 است")
        task = "classification" if \
            "classificationLayer" in kinds else (
                "regression" if "regressionLayer" in kinds
                else None)
        # responses
        classes = None
        if hasattr(a[1], "data") and hasattr(a[1], "cats"):
            labels = [row[0] for row in a[1].data]
            classes = list(a[1].cats) or sorted(set(labels))
            y_onehot = np.zeros((len(labels), len(classes)))
            for i, lab in enumerate(labels):
                y_onehot[i, classes.index(lab)] = 1
            task = task or "classification"
        else:
            y_mat = matrix_of(name, a[1], "Y")
            if task is None:
                task = "classification" if y_mat.shape[1] == 1 \
                    and np.all(y_mat == np.floor(y_mat)) \
                    else "regression"
            if task == "classification":
                if y_mat.shape[1] == 1:
                    label_vals = sorted(set(
                        y_mat.ravel().tolist()))
                    classes = label_vals
                    y_onehot = np.zeros(
                        (y_mat.shape[0], len(classes)))
                    for i, v in enumerate(y_mat.ravel()):
                        y_onehot[i, classes.index(v)] = 1
                else:
                    y_onehot = y_mat
                    classes = list(range(1, y_mat.shape[1] + 1))
            else:
                y_onehot = y_mat
        if x_obs.shape[0] != y_onehot.shape[0]:
            err(name, "شمار مشاهده‌های X و Y یکی باشد")
        n_obs, n_feat = x_obs.shape
        # feature normalization statistics
        layers = [make_obj(kind_of(l), {
            k: v for k, v in fields_of(l).items()
            if k != "DlKind"}) for l in layers]
        for layer in layers:
            lf = fields_of(layer)
            if kind_of(layer) == "featureInputLayer":
                if int(lf["InputSize"].ravel()[0]) != n_feat:
                    err(name, "InputSize لایهٔ ورودی با شمار "
                        "ویژگی X نمی‌خواند")
                if lf["Normalization"] in ("zerocenter",
                                           "zscore"):
                    mean = lf.get("Mean", EMPTY)
                    if not (isinstance(mean, np.ndarray)
                            and mean.size):
                        lf["Mean"] = x_obs.mean(
                            axis=0).reshape(-1, 1)
                    if lf["Normalization"] == "zscore":
                        std = lf.get("StandardDeviation",
                                     EMPTY)
                        if not (isinstance(std, np.ndarray)
                                and std.size):
                            lf["StandardDeviation"] = (
                                x_obs.std(axis=0, ddof=1)
                                if n_obs > 1 else
                                np.ones(n_feat)).reshape(-1, 1)
        rng = rng_of(it)
        # parameters per fully connected layer
        params = {}
        current = n_feat
        for li, layer in enumerate(layers):
            lf = fields_of(layer)
            if kind_of(layer) == "fullyConnectedLayer":
                out_size = int(lf["OutputSize"].ravel()[0])
                w = lf["Weights"]
                w = matrix_of(name, w, "Weights") \
                    if isinstance(w, np.ndarray) \
                    and w.size else init_weights(
                        rng, lf["WeightsInitializer"],
                        out_size, current)
                b = lf["Bias"]
                b = matrix_of(name, b, "Bias") \
                    if isinstance(b, np.ndarray) \
                    and b.size else init_bias(
                        rng, lf["BiasInitializer"], out_size)
                if w.shape != (out_size, current):
                    err(name, "Weights لایه با اندازهٔ ورودی "
                        "نمی‌خواند")
                params[li] = {"W": np.array(w, dtype=float),
                              "b": np.array(b, dtype=float)
                              .reshape(out_size, 1)}
                current = out_size
        solver = of["SolverName"]
        lr0 = float(of["InitialLearnRate"].ravel()[0])
        max_epochs = int(of["MaxEpochs"].ravel()[0])
        mini = int(of["MiniBatchSize"].ravel()[0])
        l2 = float(of["L2Regularization"].ravel()[0])
        threshold = float(of["GradientThreshold"].ravel()[0])
        state = {li: {"mW": np.zeros_like(p["W"]),
                      "vW": np.zeros_like(p["W"]),
                      "mb": np.zeros_like(p["b"]),
                      "vb": np.zeros_like(p["b"]),
                      "velW": np.zeros_like(p["W"]),
                      "velb": np.zeros_like(p["b"])}
                 for li, p in params.items()}
        order = np.arange(n_obs)
        if of["Shuffle"] == "once":
            order = rng.permutation(n_obs)
        iteration = 0
        epoch_loss, epoch_acc = [], []

        def forward_params(x_batch, traced_params=None):
            x = make_dl(x_batch.T.copy(), "CB")
            for li, layer in enumerate(layers):
                lf = fields_of(layer)
                k = kind_of(layer)
                if k == "featureInputLayer":
                    data = dl_data(x)
                    if lf["Normalization"] in (
                            "zerocenter", "zscore"):
                        data = data - np.asarray(
                            lf["Mean"], dtype=float)
                        if lf["Normalization"] == "zscore":
                            data = data / np.asarray(
                                lf["StandardDeviation"],
                                dtype=float)
                    x = wrap_dl(data, "CB",
                                [parent(x, lambda g: g)])
                elif k == "fullyConnectedLayer":
                    if traced_params is not None:
                        wv, bv = traced_params[li]
                    else:
                        wv = params[li]["W"]
                        bv = params[li]["b"]
                    x = fullyconnect_core(x, wv, bv, "CB")
                elif k == "reluLayer":
                    x = act_core(
                        "relu", x,
                        lambda v: np.maximum(v, 0.0),
                        lambda v, y: (v > 0).astype(float))
                elif k == "softmaxLayer":
                    x = softmax_core(x, "CB")
            return x

        def batch_loss(x_batch, y_batch, traced_params=None):
            out = forward_params(x_batch, traced_params)
            if task == "classification":
                if kinds[-1] != "softmaxLayer" and \
                        "softmaxLayer" not in kinds:
                    out = softmax_core(out, "CB")
                loss = loss529("crossentropy",
                               elem_crossentropy)(
                    it, [out, y_batch.T.copy()])
            else:
                loss = loss529("l2loss", elem_l2)(
                    it, [out, y_batch.T.copy()])
            return out, loss

        for epoch in range(1, max_epochs + 1):
            if of["Shuffle"] == "every-epoch":
                order = rng.permutation(n_obs)
            lr = lr0
            if of["LearnRateSchedule"] == "piecewise":
                period = int(of["LearnRateDropPeriod"]
                             .ravel()[0])
                factor = float(of["LearnRateDropFactor"]
                               .ravel()[0])
                lr = lr0 * factor ** ((epoch - 1) // period)
            for start in range(0, n_obs, mini):
                idx = order[start:start + mini]
                iteration += 1
                TRACE["active"] = True
                TRACE["nodes"] = {}
                TRACE["consumed"] = set()
                TRACE["next"] = 1
                try:
                    traced = {
                        li: (make_dl(p["W"], "",
                                     leaf_node()),
                             make_dl(p["b"], "",
                                     leaf_node()))
                        for li, p in params.items()}
                    _, loss = batch_loss(
                        x_obs[idx], y_onehot[idx], traced)
                    adj = adjoints(dl_node(loss))
                    grads = {}
                    for li, (wv, bv) in traced.items():
                        lf = fields_of(layers[li])
                        gw = adj.get(dl_node(wv), np.zeros_like(
                            params[li]["W"])) + l2 * float(
                            lf["WeightL2Factor"].ravel()[0]) \
                            * params[li]["W"]
                        gb = adj.get(dl_node(bv), np.zeros_like(
                            params[li]["b"]))
                        grads[li] = (gw, gb)
                finally:
                    TRACE["active"] = False
                    TRACE["nodes"] = {}
                if math.isfinite(threshold):
                    norm = math.sqrt(sum(
                        float(np.sum(g ** 2))
                        for pair in grads.values()
                        for g in pair))
                    if norm > threshold and norm > 0:
                        scale = threshold / norm
                        grads = {li: (gw * scale, gb * scale)
                                 for li, (gw, gb)
                                 in grads.items()}
                for li, p in params.items():
                    lf = fields_of(layers[li])
                    gw, gb = grads[li]
                    st = state[li]
                    for key, grad, factor_key in (
                            ("W", gw, "WeightLearnRateFactor"),
                            ("b", gb, "BiasLearnRateFactor")):
                        rate = lr * float(
                            lf[factor_key].ravel()[0])
                        if solver == "sgdm":
                            mom = float(of["Momentum"]
                                        .ravel()[0])
                            vel = mom * st["vel" + key] \
                                - rate * grad
                            st["vel" + key] = vel
                            p[key] = p[key] + vel
                        elif solver == "adam":
                            b1 = float(of[
                                "GradientDecayFactor"]
                                .ravel()[0])
                            b2 = float(of[
                                "SquaredGradientDecayFactor"]
                                .ravel()[0])
                            eps = float(of["Epsilon"]
                                        .ravel()[0])
                            m = b1 * st["m" + key] \
                                + (1 - b1) * grad
                            v = b2 * st["v" + key] \
                                + (1 - b2) * grad ** 2
                            st["m" + key], st["v" + key] = m, v
                            p[key] = p[key] - rate * (
                                m / (1 - b1 ** iteration)) / (
                                np.sqrt(v / (1 - b2
                                               ** iteration))
                                + eps)
                        else:  # rmsprop
                            decay = float(of[
                                "SquaredGradientDecayFactor"]
                                .ravel()[0])
                            eps = float(of["Epsilon"]
                                        .ravel()[0])
                            v = decay * st["v" + key] \
                                + (1 - decay) * grad ** 2
                            st["v" + key] = v
                            p[key] = p[key] - rate * grad / (
                                np.sqrt(v) + eps)
            out, loss = batch_loss(x_obs, y_onehot)
            epoch_loss.append(float(dl_data(loss).ravel()[0]))
            if task == "classification":
                pred = np.argmax(dl_data(out), axis=0)
                true = np.argmax(y_onehot, axis=1)
                epoch_acc.append(float(np.mean(pred == true)))
        for li, p in params.items():
            lf = fields_of(layers[li])
            lf["Weights"] = p["W"]
            lf["Bias"] = p["b"]
        net = build_dlnetwork(it, layers)
        if task == "classification":
            fields_of(net)["Classes"] = cellstr(
                [str(c) for c in classes])
            net = make_obj("dlnetwork", {
                k: v for k, v in fields_of(net).items()
                if k != "DlKind"})
        info = StructArray(
            ["TrainingLoss", "TrainingAccuracy",
             "ValidationLoss", "ValidationAccuracy"],
            [[{"TrainingLoss": np.array(
                epoch_loss).reshape(-1, 1),
              "TrainingAccuracy": np.array(
                  epoch_acc).reshape(-1, 1)
              if epoch_acc else EMPTY,
              "ValidationLoss": EMPTY,
              "ValidationAccuracy": EMPTY}]])
        return multi_out(it, [net, info])

    # ---------- registration ----------
    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    def override(name, fn, note):
        S[name] = (fn, ORIG_HELP.get(name, name) + note,
                   ORIG_ARITY.get(name, (-1, 1)),
                   ORIG_CAT.get(name, cat))

    note = "\nگام ۵۲۹: صورت dlarray و جدول پارامتر و " \
        "WeightsFormat و TargetCategories نیز هست " \
        "(compat529-fa.md)."
    for nm, fn in (
            ("relu", relu529), ("leakyrelu", leakyrelu529),
            ("gelu", gelu529), ("sigmoid", sigmoid529),
            ("softmax", softmax529),
            ("crossentropy",
             loss529("crossentropy", elem_crossentropy)),
            ("l1loss", loss529("l1loss", elem_l1)),
            ("l2loss", loss529("l2loss", elem_l2)),
            ("huber", loss529("huber", elem_huber)),
            ("adamupdate", adamupdate529),
            ("rmspropupdate", rmspropupdate529),
            ("sgdmupdate", sgdmupdate529),
            ("class", class529), ("isa", isa529),
            ("isobject", isobject529),
            ("fieldnames", fieldnames529),
            ("size", size529), ("numel", numel529),
            ("ndims", ndims529), ("length", length529),
            ("isempty", isempty529), ("predict", predict529)):
        override(nm, fn, note)
    override("sum", reduce529("sum"), note)
    override("mean", reduce529("mean"), note)
    for nm, fn, deriv in (
            ("exp", np.exp, lambda x, y: y),
            ("log", np.log, lambda x, y: 1.0 / x),
            ("sqrt", np.sqrt, lambda x, y: 0.5 / y),
            ("abs", np.abs, lambda x, y: np.sign(x)),
            ("tanh", np.tanh, lambda x, y: 1 - y ** 2),
            ("sin", np.sin, lambda x, y: np.cos(x)),
            ("cos", np.cos, lambda x, y: -np.sin(x))):
        override(nm, elem_fn529(nm, fn, deriv), note)

    reg("dlarray", dlarray_fn,
        "dlX = dlarray(X) یا dlarray(X,fmt)\nآرایهٔ یادگیری "
        "عمیق با برچسب بعد S/C/B/T/U؛ قالب به ترتیب متعارف "
        "SCBTU permute می‌شود و dlarray(v,dim) بردار ستونی "
        "با قالب dimU می‌دهد.\n"
        "مثال: x = dlarray([1 2;3 4],'BC'); "
        "s = extractdata(x); s = s(1,2)")
    reg("extractdata", extractdata_fn,
        "X = extractdata(dlX)\nدادهٔ عددی زیرین dlarray.\n"
        "مثال: x = dlarray([1 2]); s = extractdata(x); "
        "s = s(2)")
    reg("dims", dims_fn,
        "fmt = dims(dlX)\nبرچسب بعدهای dlarray قالب‌دار.\n"
        "مثال: x = dlarray([1 2;3 4],'BC'); s = dims(x)")
    reg("stripdims", stripdims_fn,
        "dlY = stripdims(dlX)\nحذف قالب از dlarray.\n"
        "مثال: x = stripdims(dlarray([1 2],'CB')); "
        "s = dims(x)")
    reg("finddim", finddim_fn,
        "idx = finddim(dlX,label)\nجای برچسب بعد در قالب؛ "
        "نبودنش [] است.\n"
        "مثال: s = finddim(dlarray([1 2;3 4],'CB'),'B')")
    reg("isdlarray", isdlarray_fn,
        "tf = isdlarray(X)\nآیا X از نوع dlarray است.\n"
        "مثال: s = isdlarray(dlarray(1))")
    reg("dlgradient", dlgradient_fn,
        "grad = dlgradient(y,x)\nمشتق خودکار مرتبهٔ نخست؛ "
        "درون تابعی که dlfeval ارزیابی می‌کند و روی "
        "dlarray ردیابی‌شده؛ گزینه‌های RetainData و "
        "EnableHigherDerivatives (دومی در این گام خطای "
        "صریح می‌گیرد).\n"
        "مثال: [f,g] = dlfeval(@(x) deal(sum(x.^2,'all'),"
        "dlgradient(sum(x.^2,'all'),x)),dlarray([3 4])); "
        "s = extractdata(g); s = s(1)", (-1, 16))
    reg("dlfeval", dlfeval_fn,
        "[...] = dlfeval(fun,args...)\nارزیابی تابع با "
        "ردیابی مشتق روی dlarrayهای ورودی.\n"
        "مثال: [f,g] = dlfeval(@(x) deal(sum(x.^2,'all'),"
        "dlgradient(sum(x.^2,'all'),x)),dlarray([3 4])); "
        "s = extractdata(f)", (-1, 16))
    reg("fullyconnect", fullyconnect_fn,
        "Y = fullyconnect(X,weights,bias)\nضرب وزن و افزودن "
        "بایاس؛ X قالب 'CB' یا با DataFormat برابر 'BC'.\n"
        "مثال: y = fullyconnect(dlarray([1;2],'CB'),"
        "[1 1],0); s = extractdata(y)")
    reg("batchnorm", batchnorm_fn,
        "[Y,mu,sigmaSq] = batchnorm(X,offset,scaleFactor)\n"
        "نرمال‌سازی دسته‌ای هر کانال؛ پیش‌فرض Epsilon=1e-5 "
        "و MeanDecay=VarianceDecay=0.1؛ صورت پنج‌ورودی با "
        "دو خروجی آمار متحرک را به‌روز می‌کند و با یک "
        "خروجی آمار آموزش‌دیده را به کار می‌برد.\n"
        "مثال: [y,mu,v] = batchnorm(dlarray([1 3],'CB'),"
        "0,1); s = mu(1)", (-1, 3))
    reg("reluLayer", relu_layer_fn,
        "layer = reluLayer یا reluLayer('Name',name)\n"
        "لایهٔ ReLU.\n"
        "مثال: l = reluLayer('Name','r1'); s = l.Name", (0, 1))
    reg("softmaxLayer", softmax_layer_fn,
        "layer = softmaxLayer یا softmaxLayer('Name',name)\n"
        "لایهٔ softmax روی بعد کانال.\n"
        "مثال: l = softmaxLayer('Name','sm'); s = l.Name", (0, 1))
    reg("featureInputLayer", feature_input_layer_fn,
        "layer = featureInputLayer(numFeatures)\nلایهٔ "
        "ورودی ویژگی؛ Normalization پیش‌فرض 'none' و "
        "'zscore' و 'zerocenter' مستند است.\n"
        "مثال: l = featureInputLayer(4); s = l.InputSize")
    reg("fullyConnectedLayer", fc_layer_fn,
        "layer = fullyConnectedLayer(outputSize)\nلایهٔ "
        "تمام‌متصل؛ Weights و Bias پیش‌فرض [] و "
        "WeightsInitializer پیش‌فرض 'glorot' و "
        "BiasInitializer پیش‌فرض 'zeros'.\n"
        "مثال: l = fullyConnectedLayer(3); "
        "s = l.OutputSize")
    reg("classificationLayer", classification_layer_fn,
        "layer = classificationLayer\nلایهٔ خروجی طبقه‌بندی.\n"
        "مثال: l = classificationLayer('Name','out'); "
        "s = l.Name", (0, 1))
    reg("regressionLayer", regression_layer_fn,
        "layer = regressionLayer\nلایهٔ خروجی رگرسیون.\n"
        "مثال: l = regressionLayer('Name','out'); "
        "s = l.Name", (0, 1))
    reg("layerGraph", layer_graph_fn,
        "lgraph = layerGraph(layers)\nگراف لایه‌های سری با "
        "جدول Connections.\n"
        "مثال: g = layerGraph([reluLayer;softmaxLayer]); "
        "s = height(g.Connections)")
    reg("dlnetwork", dlnetwork_fn,
        "net = dlnetwork(layers) یا dlnetwork(layerGraph)\n"
        "شبکهٔ یادگیری عمیق با جدول‌های Learnables و State "
        "و InputNames و OutputNames.\n"
        "مثال: net = dlnetwork([featureInputLayer(2);"
        "fullyConnectedLayer(3)]); "
        "s = height(net.Learnables)", (0, 1))
    reg("forward", forward_fn,
        "[Y,state] = forward(net,X)\nگذر پیش‌رو شبکهٔ "
        "dlnetwork در آموزش.\n"
        "مثال: net = dlnetwork([reluLayer;softmaxLayer]); "
        "y = forward(net,dlarray([1;-1],'CB')); "
        "s = extractdata(y); s = s(1)", (-1, 2))
    reg("trainingOptions", training_options_fn,
        "options = trainingOptions(solverName)\nگزینه‌های "
        "آموزش برای 'sgdm' و 'adam' و 'rmsprop' با "
        "پیش‌فرض‌های مستند (MaxEpochs=30 و "
        "MiniBatchSize=128 و Shuffle='once').\n"
        "مثال: o = trainingOptions('sgdm'); "
        "s = o.InitialLearnRate")
    reg("trainNetwork", train_network_fn,
        "[net,info] = trainNetwork(X,Y,layers,options)\n"
        "آموزش شبکهٔ سری ویژگی‌محور (X مشاهده‌در‌ویژگی)؛ "
        "معماری بیرون از زیرمجموعهٔ این گام خطای صریح "
        "می‌گیرد.\n"
        "مثال: rng(1); X = [0 0;0 1;1 0;1 1]; "
        "Y = [1;2;2;1]; layers = [featureInputLayer(2);"
        "fullyConnectedLayer(8);reluLayer;"
        "fullyConnectedLayer(2);softmaxLayer;"
        "classificationLayer]; [net,info] = "
        "trainNetwork(X,Y,layers,trainingOptions('adam',"
        "'MaxEpochs',5,'MiniBatchSize',4,'Verbose',false)); "
        "s = info.TrainingLoss(end)", (-1, 2))
    return S
