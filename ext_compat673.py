# -*- coding: utf-8 -*-
"""گام ۶۷۳ — سازگاری سیمولینک: نقص‌های D1 تا D8 گام ۶۷۰.

D1 نیمه‌بسته: save_system فایل واقعی روی دیسک می‌نویسد و
load_system و open_system و getSimulinkBlockHandle(path,true)
مدل را از همان فایل پس از bdclose بازمی‌خوانند (بلاک و خط و
پارامتر و پارامتر افزوده و نوع مدل و مجموعهٔ پیکربندی)؛ قالب
فایل JSON تراز است نه SLX زیپ/XML متلب و کتابخانهٔ simulink
روی مسیر نیست و سنجاق است.
D2 نیمه‌بسته: simulink و start_simulink و open_system و
bdclose و delete_block و add_param و delete_param طبق سند
بی‌خروجی‌اند و درخواست خروجی خطاست؛ پنجره‌ای باز نمی‌شود و
delete_line و addterms و hilite_system هنوز شمار/ساختار
برمی‌گردانند چون فازینگ ۶۷۰ آن‌ها را می‌خواهد و سنجاق است.
D3 نیمه‌بسته: گزینه‌های مستند save_system و close_system
(AllowPrompt و BreakAllLinks و ErrorIfShadowed و
SaveDirtyReferencedModels و SaveModelWorkspace و
OverwriteIfChangedOnDisk و closeReferencedModels) و صورت
newsys=[] و close_system(sys,saveflag) و
close_system(sys,newsys) کار می‌کند؛ ExportToXML خطای صادقانه
می‌دهد و قالب فایل متلب نیست و سنجاق است.
D4 نیمه‌بسته: new_system(name,'Library'/'Subsystem'/'Model')
و bdIsLibrary و bdIsSubsystem واقعی است و بلاک SubSystem
فرزند می‌گیرد و مسیر تودرتوی model/sub/block در add_block و
add_line و get_param و set_param و find_system و
getfullname و getSimulinkBlockHandle و delete_block و
open_system و gcb حل می‌شود و getfullname(handle خط) مسیر
سیستم دربرگیرنده را می‌دهد؛ پیوند کتابخانه و ماسک و قالب
دقیق مسیر خط نیست و سنجاق است.
D5 نیمه‌بسته: set_param روی پارامتر افزوده‌شده با add_param
کار می‌کند و قیدهای find_system چون SearchUnderMasks و
LookUnderMasks و FollowLinks و SearchInsideLibraryLinks و
MatchFilter (دستهٔ تابع کاربر) پذیرفته و اعمال می‌شود؛
Simulink.match.* و درگاه و حاشیه در find_system نیست و
سنجاق است.
D6 نیمه‌بسته: new_system و add_block سیستم و بلاک جاری را
می‌نشانند و get_param(0,'CurrentSystem') و
set_param(0,'CurrentSystem',sys) هست؛ گزینش ویرایشگر نیست و
سنجاق است.
D7 نیمه‌بسته: replace_block صورت پارامتر-مقدار و قید
find_system را دارد و نوع‌های داخلی Gain و Integrator و
Constant و Sum و Product و TransferFcn و Math و Sin و
Inport و Outport و Scope و SubSystem و Terminator و Ground
با add_block('built-in/...') ساخته و جایگزین می‌شوند؛ بی
'noprompt' دیالوگ نیست و سنجاق است.
D8 نیمه‌بسته: bdIsDirty پس از نخستین بارگذاری/بازکردن/ذخیره
تغییر add_block و add_line و set_param را می‌بیند و خروجی‌های
bdIs* و isSimulinkStarted منطقی‌اند و مجموعهٔ پیکربندی با
شش نام تازهٔ مستند getActiveConfigSet و getConfigSet و
getConfigSets و attachConfigSet و detachConfigSet و
setActiveConfigSet و شیء Simulink.ConfigSet هست؛ آلودگی
مرحلهٔ ساخت پیش از نخستین بارگذاری و مجموعهٔ کامل پارامترهای
پیکربندی و موتور شبیه‌سازی نیست و سنجاق است.
mr.py و ext_fuzz670.py و ext_compat665.py دست نخورد؛
۲۹ override و ۶ نام تازه.
"""
import json
import os
import re


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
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
    CAT = "سیمولینک"
    S = {}

    def override(name, fn, note, example=None, arity=None):
        help_text = ORIG_HELP.get(name, name)
        if "مثال:" in help_text:
            head, tail = help_text.split("مثال:", 1)
            lines = tail.strip().split("\n")
            old_example = lines[0]
            notes = "\n".join(lines[1:])
            help_text = (head.rstrip()
                         + ("\n" + notes if notes else "")
                         + "\nگام ۶۷۳: " + note
                         + "\nمثال: "
                         + (example or old_example))
        else:
            help_text = (help_text + "\nگام ۶۷۳: " + note
                         + "\nمثال: " + (example or "s=1"))
        S[name] = (fn, help_text,
                   ORIG_ARITY.get(name, (-1, 1))
                   if arity is None else arity,
                   ORIG_CAT.get(name, CAT))

    def new_name(name, fn, help_text, arity):
        S[name] = (fn, help_text, arity, CAT)

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def one(x):
        return np.array([[float(x)]])

    def logical(vals):
        return np.array([[bool(v) for v in vals]], dtype=bool)

    def struct(d):
        return StructArray(list(d.keys()), [[dict(d)]])

    def text_arg(name, v, what):
        t = text_of(v)
        if t is None or not t.strip():
            err(name, f"{what} رشتهٔ ناتهی است")
        return t.strip()

    def num_mat(name, v, what="ورودی"):
        if isinstance(v, (CellArray, StructArray,
                          StringArray)) or text_of(v) is not None:
            err(name, f"{what} ماتریس عددی است")
        a = np.asarray(as_array(v), dtype=float)
        return a.reshape(1, 1) if a.ndim == 0 else a

    def texts_of(v):
        t = text_of(v)
        if t is not None:
            return [t.strip()]
        if isinstance(v, (CellArray, StringArray)):
            out = []
            for row in v.data:
                for x in row:
                    tx = text_of(x)
                    if tx is None:
                        return None
                    out.append(tx.strip())
            return out
        return None

    def nout_of(it):
        stack = getattr(it, "_nout_stack", None)
        return stack[-1] if stack else 1

    def no_output(it, name):
        if nout_of(it) > 0:
            err(name, f"{name} خروجی ندارد (سند MathWorks)")

    def param_text(name, v):
        t = text_of(v)
        if t is not None:
            return t
        arr = num_mat(name, v, "مقدار پارامتر").ravel()
        if arr.size == 1:
            x = arr[0]
            return "Inf" if np.isinf(x) else repr(float(x))
        return "[" + " ".join(repr(float(x)) for x in arr) + "]"

    def on_off(name, v, what):
        t = text_of(v)
        if t is not None:
            low = t.strip().lower()
            if low in ("on", "true"):
                return True
            if low in ("off", "false"):
                return False
            err(name, f"{what} یکی از on/off است")
        a = num_mat(name, v, what).ravel()
        if a.size != 1 or a[0] not in (0.0, 1.0):
            err(name, f"{what} منطقی یا on/off است")
        return bool(a[0])

    # ---------- shared registries (steps 665/670, D8) ----------
    def closure_of(fname):
        fn = ORIG.get(fname)
        if fn is None or not getattr(fn, "__closure__", None):
            return {}
        return dict(zip(fn.__code__.co_freevars,
                        [c.cell_contents
                         for c in fn.__closure__]))

    _c665 = closure_of("new_system")
    MODELS = _c665.get("MODELS") if isinstance(
        _c665.get("MODELS"), dict) else {}
    HANDLES = closure_of("close_system").get("HANDLES")
    if not isinstance(HANDLES, dict):
        HANDLES = {}
    _new_handle = _c665.get("new_handle")
    BLOCK_TYPES = closure_of("add_block").get("BLOCK_TYPES")
    if not isinstance(BLOCK_TYPES, dict):
        BLOCK_TYPES = {}
    BLOCK_DEFAULTS = closure_of("add_block").get(
        "BLOCK_DEFAULTS")
    if not isinstance(BLOCK_DEFAULTS, dict):
        BLOCK_DEFAULTS = {}
    CURRENT = closure_of("load_system").get("CURRENT")
    if not isinstance(CURRENT, list):
        CURRENT = []
    OPEN = closure_of("load_system").get("OPEN")
    if not isinstance(OPEN, set):
        OPEN = set()
    STARTED = closure_of("load_system").get("STARTED")
    if not isinstance(STARTED, list):
        STARTED = [False]
    DIRTY = closure_of("bdIsDirty").get("DIRTY")
    if not isinstance(DIRTY, set):
        DIRTY = set()
    ADDED = closure_of("add_param").get("ADDED")
    if not isinstance(ADDED, dict):
        ADDED = {}
    CURBLOCK = closure_of("open_system").get("CURBLOCK")
    if not isinstance(CURBLOCK, dict):
        CURBLOCK = {}
    HIGHLIGHT = closure_of("hilite_system").get("HIGHLIGHT")
    if not isinstance(HIGHLIGHT, dict):
        HIGHLIGHT = {}
    _own_next = [7000.0]

    def new_handle(kind, model, block=None):
        if callable(_new_handle):
            return _new_handle(kind, model, block)
        _own_next[0] += 1.0
        HANDLES[_own_next[0]] = (kind, model, block)
        return one(_own_next[0])

    def handle_val(h):
        return float(np.asarray(h, dtype=float).ravel()[0])

    # models that have been loaded/opened/saved once: edits
    # after that dirty the model (D8); construction before
    # the first load does not (fuzz670 basket semantics)
    LOADED_ONCE = set()

    def mark_dirty(model, always=False):
        if always or model["name"] in LOADED_ONCE:
            DIRTY.add(model["name"])

    def prune_current():
        while CURRENT and CURRENT[-1] not in MODELS:
            CURRENT.pop()

    def current_model():
        prune_current()
        return CURRENT[-1] if CURRENT else None

    def set_current(mname):
        prune_current()
        while mname in CURRENT:
            CURRENT.remove(mname)
        CURRENT.append(mname)

    # ---------- built-in block types (D7) ----------
    # documented defaults: Gain '1', Integrator
    # InitialCondition '0', Constant Value '1', Sum Inputs
    # '++', Product Inputs '**', TransferFcn [1]/[1 1],
    # Math Operator 'sqrt', Sin Amplitude/Bias/Frequency/
    # Phase '1'/'0'/'1'/'0', Inport/Outport Port '1'
    BUILTIN_TYPES = {
        "Gain": {"Gain": "1",
                 "Multiplication": "Element-wise(K.*u)",
                 "SampleTime": "-1"},
        "Integrator": {"InitialCondition": "0",
                       "ExternalReset": "none",
                       "InitialConditionSource": "internal"},
        "Constant": {"Value": "1"},
        "Sum": {"Inputs": "++"},
        "Product": {"Inputs": "**"},
        "TransferFcn": {"Numerator": "[1]",
                        "Denominator": "[1 1]"},
        "Math": {"Operator": "sqrt"},
        "Sin": {"Amplitude": "1", "Bias": "0",
                "Frequency": "1", "Phase": "0",
                "SampleTime": "0"},
        "Inport": {"Port": "1"},
        "Outport": {"Port": "1"},
        "Scope": {},
        "SubSystem": {},
        "Terminator": {},
        "Ground": {},
    }
    for _t, _d in BUILTIN_TYPES.items():
        BLOCK_DEFAULTS.setdefault(_t, dict(_d))
    NO_IN = {"EntityGenerator", "Ground", "Constant",
             "Inport"}
    NO_OUT = {"EntityTerminator", "Terminator", "Outport",
              "Scope"}

    def type_defaults(typ):
        if typ in BUILTIN_TYPES:
            return dict(BUILTIN_TYPES[typ])
        return dict(BLOCK_DEFAULTS.get(typ, {}))

    def known_type(cand):
        """Block type from a type name or library path."""
        leaf = cand.rsplit("/", 1)[-1].strip()
        if leaf in BLOCK_TYPES:
            return BLOCK_TYPES[leaf]
        if leaf in BUILTIN_TYPES:
            return leaf
        if leaf in BLOCK_DEFAULTS:
            return leaf
        return None

    # ---------- hierarchy resolution (D4) ----------
    def rel_path(block):
        parent = block.get("parent_path", "")
        return (parent + "/" + block["name"]) if parent \
            else block["name"]

    def full_path(model, block=None):
        if block is None:
            return model["name"]
        return model["name"] + "/" + rel_path(block)

    def walk(model, segments):
        """-> (container, block|None); container holds the
        block (model dict or SubSystem block dict)."""
        container = model
        block = None
        for seg in segments:
            blocks = container.get("blocks", {})
            if seg not in blocks:
                return container, None
            block = blocks[seg]
            container = block
        # container of the last block is its parent
        parent = model
        for seg in segments[:-1]:
            parent = parent["blocks"][seg]
        return parent, block

    def resolve(name, v, want_model=False):
        """-> (model, block|None, container)"""
        t = text_of(v)
        if t is not None:
            t = t.strip()
            if t in MODELS:
                return MODELS[t], None, MODELS[t]
            if "/" in t:
                mname, rest = t.split("/", 1)
                model = MODELS.get(mname)
                if model is not None:
                    container, block = walk(
                        model, rest.split("/"))
                    if block is not None:
                        if want_model:
                            err(name, f"{t} بلاک است نه مدل")
                        return model, block, container
            err(name, f"مدل یا بلاک {t} بارگذاری نشده است؛ "
                      "نخست new_system یا load_system")
        a = num_mat(name, v, "هدف").ravel()
        if a.size == 1 and float(a[0]) in HANDLES:
            kind, model, block = HANDLES[float(a[0])]
            if kind == "line":
                err(name, "هدف خط است نه مدل یا بلاک")
            if want_model and block is not None:
                err(name, "هدف بلاک است نه مدل")
            if block is None:
                return model, None, model
            container, found = walk(
                model, rel_path(block).split("/"))
            return model, block, container
        err(name, "هدف نام مدل، مسیر بلاک یا handle است")

    def resolve_container(name, v):
        """Model or SubSystem block as editing container.
        -> (model, container, container_rel_path)"""
        model, block, _c = resolve(name, v)
        if block is None:
            return model, model, ""
        if block["type"] != "SubSystem":
            err(name, f"{full_path(model, block)} زیرسیستم "
                      "نیست")
        return model, block, rel_path(block)

    def ensure_children(block):
        block.setdefault("blocks", {})
        block.setdefault("order", [])
        block.setdefault("lines", [])
        return block

    def all_blocks(model):
        """(block, depth) depth 1 = top level, pre-order."""
        out = []

        def rec(container, depth):
            for bname in container.get("order", []):
                block = container["blocks"][bname]
                out.append((block, depth))
                if block["type"] == "SubSystem":
                    rec(ensure_children(block), depth + 1)
        rec(model, 1)
        return out

    def close_model(mname):
        model = MODELS.pop(mname, None)
        if model is None:
            return 0
        for h in [h for h, v in HANDLES.items()
                  if v[1] is model]:
            HANDLES.pop(h, None)
        DIRTY.discard(mname)
        OPEN.discard(mname)
        CURBLOCK.pop(mname, None)
        ADDED.pop(mname, None)
        LOADED_ONCE.discard(mname)
        while mname in CURRENT:
            CURRENT.remove(mname)
        for p in [p for p in HIGHLIGHT
                  if p == mname or p.startswith(mname + "/")]:
            HIGHLIGHT.pop(p, None)
        return 1

    # ---------- configuration sets (D8) ----------
    CONFIG_PARAMS = ("Name Description StopTime StartTime "
                     "SolverType Solver").split()

    def default_config(model):
        return {"name": "Configuration", "model": model["name"],
                "params": {
                    "Name": "Configuration",
                    "Description": "",
                    "StopTime": model["params"].get(
                        "StopTime", "10"),
                    "StartTime": model["params"].get(
                        "StartTime", "0"),
                    "SolverType": "Variable-step",
                    "Solver": "ode45"}}

    def ensure_configs(model):
        if "configs" not in model:
            cfg = default_config(model)
            model["configs"] = [cfg]
            model["active_config"] = cfg["name"]
        return model["configs"]

    def find_config(model, cname):
        for cfg in ensure_configs(model):
            if cfg["name"] == cname:
                return cfg
        return None

    def sync_active_config(model):
        cfg = find_config(model, model.get("active_config"))
        if cfg is not None:
            for key in ("StopTime", "StartTime"):
                if key in cfg["params"]:
                    model["params"][key] = cfg["params"][key]

    CS_QUAL = "Simulink.ConfigSet"

    def _cs_def(it):
        cls = it.classes.get(CS_QUAL)
        if cls is not None:
            return cls
        cls = _mr.ClassDef("ConfigSet", None, None, True)
        cls.qualified_name = CS_QUAL
        cls.package = "Simulink"
        cls.copyable = True
        for pname in ("Name", "Description", "ConfigData"):
            cls.props[pname] = _mr.PropDef(
                pname, None, "public", "public", False, False,
                pname == "ConfigData", None, None, cls)
        for mname in ("copy",):
            cls.methods[mname] = _mr.MethodDef(
                mname, ("obj", "varargin"), ("out",), [],
                False, "public", False, cls)
        it.classes[CS_QUAL] = cls
        return cls

    def make_config_obj(it, cfg):
        cls = _cs_def(it)
        elem = {"Name": cfg["name"],
                "Description": cfg["params"].get(
                    "Description", ""),
                "ConfigData": cfg}
        return _mr.ClassObject(cls, [[elem]])

    def is_config(v):
        return isinstance(v, _mr.ClassObject) and \
            v.cls.qualified_name == CS_QUAL

    def config_of(v):
        return v.data[0][0]["ConfigData"]

    def copy_config(cfg):
        return {"name": cfg["name"], "model": None,
                "params": dict(cfg["params"])}

    if not getattr(_mr, "_SL673_PATCHED", False):
        _mr._SL673_PATCHED = True
        _orig_ensure = _mr.Interpreter._ensure_qualified
        _orig_construct = _mr.Interpreter.construct
        _orig_call_method = _mr.Interpreter.call_method

        def _ensure_qualified(self, qualified):
            if qualified == CS_QUAL:
                _cs_def(self)
                return True
            return _orig_ensure(self, qualified)

        def _construct(self, cls, args, requested=1):
            if cls.qualified_name != CS_QUAL:
                return _orig_construct(self, cls, args,
                                       requested)
            if args:
                err(CS_QUAL, "Simulink.ConfigSet() آرگومان "
                             "نمی‌گیرد")
            cfg = {"name": "Configuration", "model": None,
                   "params": {"Name": "Configuration",
                              "Description": "",
                              "StopTime": "10",
                              "StartTime": "0",
                              "SolverType": "Variable-step",
                              "Solver": "ode45"}}
            return make_config_obj(self, cfg)

        def _call_method(self, obj, name, args, requested=1,
                         internal=False):
            if is_config(obj) and name == "copy":
                if args:
                    err("copy", "copy(configSet)")
                return make_config_obj(
                    self, copy_config(config_of(obj)))
            return _orig_call_method(self, obj, name, args,
                                     requested, internal)

        _mr.Interpreter._ensure_qualified = _ensure_qualified
        _mr.Interpreter.construct = _construct
        _mr.Interpreter.call_method = _call_method

    # ---------- file save / load (D1/D3) ----------
    def block_to_json(block):
        out = {"name": block["name"], "type": block["type"],
               "params": dict(block["params"])}
        if block["type"] == "SubSystem":
            ensure_children(block)
            out["blocks"] = [block_to_json(block["blocks"][b])
                             for b in block["order"]]
            out["lines"] = [[list(s), list(d)]
                            for s, d in block["lines"]]
        return out

    def model_to_json(model):
        ensure_configs(model)
        return {
            "taraz_model": 1, "name": model["name"],
            "kind": model.get("kind", "model"),
            "params": dict(model["params"]),
            "added": sorted(ADDED.get(model["name"], set())),
            "blocks": [block_to_json(model["blocks"][b])
                       for b in model["order"]],
            "lines": [[list(s), list(d)]
                      for s, d in model["lines"]],
            "configs": [{"name": c["name"],
                         "params": dict(c["params"])}
                        for c in model["configs"]],
            "active_config": model.get("active_config")}

    def block_from_json(model, data, parent_path):
        block = {"name": data["name"], "type": data["type"],
                 "params": dict(data.get("params", {})),
                 "parent_path": parent_path}
        block["handle"] = new_handle("block", model, block)
        if block["type"] == "SubSystem":
            ensure_children(block)
            rel = (parent_path + "/" + block["name"]
                   if parent_path else block["name"])
            for child in data.get("blocks", []):
                cb = block_from_json(model, child, rel)
                block["blocks"][cb["name"]] = cb
                block["order"].append(cb["name"])
            block["lines"] = [
                ((s[0], int(s[1])), (d[0], int(d[1])))
                for s, d in data.get("lines", [])]
            for s, d in block["lines"]:
                info = {"src": s, "dst": d, "parent": rel}
                new_handle("line", model, info)
        return block

    def model_from_json(data):
        model = {"name": data["name"],
                 "kind": data.get("kind", "model"),
                 "blocks": {}, "order": [], "lines": [],
                 "params": dict(data.get(
                     "params",
                     {"StopTime": "10", "StartTime": "0"}))}
        MODELS[model["name"]] = model
        model["handle"] = new_handle("model", model)
        for bdata in data.get("blocks", []):
            block = block_from_json(model, bdata, "")
            model["blocks"][block["name"]] = block
            model["order"].append(block["name"])
        model["lines"] = [
            ((s[0], int(s[1])), (d[0], int(d[1])))
            for s, d in data.get("lines", [])]
        for s, d in model["lines"]:
            new_handle("line", model,
                       {"src": s, "dst": d, "parent": ""})
        ADDED[model["name"]] = set(data.get("added", []))
        configs = data.get("configs") or []
        if configs:
            model["configs"] = [
                {"name": c["name"], "model": model["name"],
                 "params": dict(c["params"])}
                for c in configs]
            model["active_config"] = data.get(
                "active_config", configs[0]["name"])
        else:
            ensure_configs(model)
        return model

    def write_model_file(name, model, filename):
        payload = json.dumps(model_to_json(model),
                             ensure_ascii=False, indent=1)
        try:
            with open(filename, "w", encoding="utf-8") as fh:
                fh.write(payload)
        except OSError as exc:
            err(name, f"نوشتن {filename} نشد: {exc}")
        model["file"] = filename

    def read_model_file(name, filename):
        try:
            with open(filename, encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            err(name, f"{filename} فایل مدل تراز نیست؛ قالب "
                      "SLX/MDL متلب خوانده نمی‌شود (D1)")
        if not isinstance(data, dict) or \
                data.get("taraz_model") != 1:
            err(name, f"{filename} فایل مدل تراز نیست؛ قالب "
                      "SLX/MDL متلب خوانده نمی‌شود (D1)")
        return data

    def find_model_file(target):
        """Existing file for a load target, or None."""
        if os.path.isfile(target):
            return target
        base = re.sub(r"\.(slx|mdl)$", "", target)
        for ext in (".slx", ".mdl"):
            cand = base + ext
            if os.path.isfile(cand):
                return cand
        return None

    def load_from_file(name, target):
        filename = find_model_file(target)
        if filename is None:
            return None
        data = read_model_file(name, filename)
        if data["name"] in MODELS:
            return MODELS[data["name"]]
        model = model_from_json(data)
        model["file"] = filename
        return model

    SAVE_OPTIONS = ("allowprompt breakalllinks "
                    "errorifshadowed exporttoxml "
                    "savedirtyreferencedmodels "
                    "savemodelworkspace "
                    "overwriteifchangedondisk").split()
    CLOSE_OPTIONS = SAVE_OPTIONS + ["closereferencedmodels"]

    def parse_options(name, args, allowed):
        if len(args) % 2:
            err(name, "گزینه‌ها جفت نام-مقدارند")
        opts = {}
        for i in range(0, len(args), 2):
            key = text_arg(name, args[i], "گزینه")
            if key.lower() not in allowed:
                err(name, f"گزینهٔ ناشناخته {key}")
            opts[key.lower()] = on_off(name, args[i + 1], key)
        if opts.get("exporttoxml"):
            err(name, "ExportToXML در این گام نیست (D3)")
        return opts

    def shadow_check(name, model, newsys, opts):
        if not opts.get("errorifshadowed") or not newsys:
            return
        base = re.sub(r"\.(slx|mdl|xml)$", "",
                      os.path.basename(newsys))
        if base != model["name"] and \
                (base in MODELS or base in ORIG):
            err(name, f"نام {base} از پیش هست "
                      "(ErrorIfShadowed)")

    def save_one(name, model, newsys, opts):
        shadow_check(name, model, newsys, opts)
        fname = newsys or model.get("file") or model["name"]
        if not re.search(r"\.(slx|mdl)$", fname):
            fname += ".slx"
        write_model_file(name, model, fname)
        DIRTY.discard(model["name"])
        LOADED_ONCE.add(model["name"])
        return fname

    # ---------- start / load / open / save / close ----------
    def make_start(kind):
        def fn(it, a):
            if a:
                err(kind, f"{kind}() آرگومان نمی‌گیرد")
            no_output(it, kind)
            STARTED[0] = True
            return None
        return fn

    def b_is_started(it, a):
        if a:
            err("isSimulinkStarted",
                "isSimulinkStarted() آرگومان نمی‌گیرد")
        return logical([STARTED[0] or bool(MODELS)])

    def b_load_system(it, a):
        name = "load_system"
        if len(a) != 1:
            err(name, "h = load_system(sys)")
        targets = texts_of(a[0])
        if targets is None:
            model, _b, _c = resolve(name, a[0], want_model=True)
            targets = [model["name"]]
        out = []
        for t in targets:
            base = re.sub(r"\.(slx|mdl)$", "", t)
            base = os.path.basename(base)
            model = MODELS.get(base)
            if model is None:
                model = load_from_file(name, t)
            if model is None:
                err(name, f"مدل {t} یافت نشد؛ نه در حافظه "
                          "است نه فایلش روی مسیر (D1)")
            # documented: loading a second time does not
            # make the model current again
            if model["name"] not in OPEN:
                set_current(model["name"])
            OPEN.add(model["name"])
            LOADED_ONCE.add(model["name"])
            STARTED[0] = True
            out.append(handle_val(model["handle"]))
        return np.array([out]) if len(out) > 1 else one(out[0])

    OPEN_MODES = ("loadonly window tab mask force parameter "
                  "openfcn activechoice").split()

    def b_open_system(it, a):
        name = "open_system"
        if not 1 <= len(a) <= 3:
            err(name, "open_system(obj[,mode])")
        no_output(it, name)
        modes = [text_arg(name, v, "mode").lower()
                 for v in a[1:]]
        for m in modes:
            if m not in OPEN_MODES:
                err(name, f"mode ناشناخته {m}")
        if "loadonly" in modes and len(modes) > 1:
            err(name, "loadonly با mode دیگر نمی‌آید")
        if "window" in modes and "tab" in modes:
            err(name, "window و tab با هم نمی‌آیند")
        targets = texts_of(a[0])
        if targets is None:
            model, block, _c = resolve(name, a[0])
            targets = [full_path(model, block)]
        for t in targets:
            base = os.path.basename(
                re.sub(r"\.(slx|mdl)$", "", t.split("/")[0]))
            if base not in MODELS:
                load_from_file(name, t.split("/")[0])
            model, block, _c = resolve(name, t)
            STARTED[0] = True
            OPEN.add(model["name"])
            LOADED_ONCE.add(model["name"])
            set_current(model["name"])
            if block is not None:
                CURBLOCK[model["name"]] = rel_path(block)
        return None

    def b_save_system(it, a):
        name = "save_system"
        if not a:
            cur = current_model()
            if cur is None:
                err(name, "مدل جاری نیست")
            return save_one(name, MODELS[cur], None, {})
        targets = texts_of(a[0])
        if targets is None:
            hs = num_mat(name, a[0], "sys").ravel()
            targets = []
            for h in hs:
                if float(h) not in HANDLES:
                    err(name, f"handle {h} نیست")
                _k, model, block = HANDLES[float(h)]
                if block is not None and \
                        not isinstance(block, dict):
                    err(name, "sys مدل است نه بلاک")
                targets.append(model["name"])
        rest = list(a[1:])
        newsys = None
        if rest and text_of(rest[0]) is not None and \
                text_of(rest[0]).strip().lower() not in \
                SAVE_OPTIONS:
            newsys = text_arg(name, rest[0], "newSys")
            rest = rest[1:]
        elif rest and text_of(rest[0]) is None:
            arr = num_mat(name, rest[0], "newSys")
            if arr.size:
                err(name, "newSys نام فایل یا [] است")
            rest = rest[1:]      # documented [] form
        opts = parse_options(name, rest, SAVE_OPTIONS)
        if newsys is not None and len(targets) != 1:
            err(name, "newSys فقط با یک مدل است")
        files = []
        for t in targets:
            model, _b, _c = resolve(name, t, want_model=True)
            files.append(save_one(name, model, newsys, opts))
        return files[0] if len(files) == 1 else \
            CellArray([[f] for f in files])

    def b_bdclose(it, a):
        name = "bdclose"
        if len(a) > 1:
            err(name, "bdclose | bdclose(sys) | bdclose('all')")
        no_output(it, name)
        if not a:
            cur = current_model()
            if cur is None:
                err(name, "مدل جاری نیست")
            close_model(cur)
            return None
        targets = texts_of(a[0])
        if targets is None:
            model, _b, _c = resolve(name, a[0], want_model=True)
            targets = [model["name"]]
        if targets == ["all"]:
            targets = list(MODELS.keys())
        for t in targets:
            base = os.path.basename(
                re.sub(r"\.(slx|mdl)$", "", t))
            if base not in MODELS:
                err(name, f"مدل {t} بارگذاری نشده است")
            close_model(base)
        return None

    def b_close_system(it, a):
        name = "close_system"
        no_output(it, name)
        if not a:
            cur = current_model()
            if cur is None:
                err(name, "مدل جاری نیست")
            if cur in DIRTY:
                # documented: modified top-level model
                # errors without a save flag
                err(name, f"مدل {cur} تغییر ذخیره‌نشده دارد؛ "
                          "close_system(sys,0) یا (sys,1)")
            close_model(cur)
            return None
        targets = texts_of(a[0])
        if targets is None:
            hs = num_mat(name, a[0], "sys").ravel()
            targets = []
            for h in hs:
                if float(h) not in HANDLES:
                    err(name, f"handle {h} نیست")
                kind, model, block = HANDLES[float(h)]
                targets.append(
                    full_path(model, block)
                    if kind == "block" else model["name"])
        rest = list(a[1:])
        saveflag, newsys = 0, None
        if rest and text_of(rest[0]) is not None and \
                text_of(rest[0]).strip().lower() not in \
                CLOSE_OPTIONS:
            newsys = text_arg(name, rest[0], "newSys")
            rest = rest[1:]
        elif rest and text_of(rest[0]) is None:
            v = num_mat(name, rest[0], "saveflag").ravel()
            if v.size != 1 or v[0] not in (0.0, 1.0):
                err(name, "saveflag یکی از ۰/۱ است")
            saveflag = int(v[0])
            rest = rest[1:]
        opts = parse_options(name, rest, CLOSE_OPTIONS)
        for t in targets:
            model, block, _c = resolve(name, t)
            if block is not None:
                continue    # closes the dialog/window only
            if newsys is not None:
                save_one(name, model, newsys, opts)
            elif saveflag:
                save_one(name, model, None, opts)
            close_model(model["name"])
        return None

    # ---------- new_system / add_block / add_line ----------
    IDENT = re.compile(r"^[A-Za-z]\w*$")

    def fresh_model(mname, kind="model"):
        model = {"name": mname, "kind": kind, "blocks": {},
                 "order": [], "lines": [],
                 "params": {"StopTime": "10",
                            "StartTime": "0"}}
        MODELS[mname] = model
        model["handle"] = new_handle("model", model)
        ensure_configs(model)
        return model

    def copy_block_into(model, src, parent_path):
        block = {"name": src["name"], "type": src["type"],
                 "params": dict(src["params"]),
                 "parent_path": parent_path}
        block["handle"] = new_handle("block", model, block)
        if block["type"] == "SubSystem":
            ensure_children(block)
            ensure_children(src)
            rel = (parent_path + "/" + block["name"]
                   if parent_path else block["name"])
            for bname in src["order"]:
                cb = copy_block_into(
                    model, src["blocks"][bname], rel)
                block["blocks"][cb["name"]] = cb
                block["order"].append(cb["name"])
            block["lines"] = list(src["lines"])
            for s, d in block["lines"]:
                new_handle("line", model,
                           {"src": s, "dst": d, "parent": rel})
        return block

    def b_new_system(it, a):
        name = "new_system"
        mname, kind, subsys, from_file = None, "model", None, \
            None
        rest = list(a)
        if rest and text_of(rest[0]) is not None and \
                text_of(rest[0]).strip().lower() not in (
                    "fromfile", "fromtemplate"):
            mname = text_of(rest[0]).strip()
            rest = rest[1:]
        while rest:
            key = text_arg(name, rest[0], "آرگومان")
            low = key.lower()
            if low in ("model", "library", "subsystem"):
                kind = low
                rest = rest[1:]
                if low == "model" and rest and \
                        text_of(rest[0]) is not None and \
                        text_of(rest[0]).strip().lower() \
                        not in ("fromfile", "fromtemplate"):
                    subsys = text_arg(name, rest[0], "subsys")
                    rest = rest[1:]
            elif low == "fromfile":
                if len(rest) < 2:
                    err(name, "new_system(name,'FromFile',file)")
                from_file = text_arg(name, rest[1], "file")
                rest = rest[2:]
            elif low == "fromtemplate":
                err(name, "FromTemplate در این گام نیست (D4)")
            else:
                err(name, f"آرگومان ناشناخته {key}؛ 'Model' و "
                          "'Library' و 'Subsystem' هست")
        if not mname:
            k = 0
            mname = "untitled"
            while mname in MODELS:
                k += 1
                mname = f"untitled{k}"
        if not IDENT.match(mname):
            err(name, "نام مدل شناسهٔ معتبر است")
        if mname == "simulink":
            err(name, "نام مدل simulink نمی‌شود (سند MathWorks)")
        if mname in MODELS:
            err(name, f"مدل {mname} از پیش هست؛ "
                      "close_system نخست")
        if from_file is not None:
            filename = find_model_file(from_file)
            if filename is None:
                err(name, f"فایل {from_file} نیست (D1)")
            data = read_model_file(name, filename)
            data["name"] = mname
            model = model_from_json(data)
            model["kind"] = kind
        else:
            model = fresh_model(mname, kind)
            if subsys is not None:
                _m, block, _c = resolve(name, subsys)
                if block is None or \
                        block["type"] != "SubSystem":
                    err(name, f"{subsys} زیرسیستم نیست")
                ensure_children(block)
                for bname in block["order"]:
                    cb = copy_block_into(
                        model, block["blocks"][bname], "")
                    model["blocks"][cb["name"]] = cb
                    model["order"].append(cb["name"])
                model["lines"] = list(block["lines"])
                for s, d in model["lines"]:
                    new_handle("line", model,
                               {"src": s, "dst": d,
                                "parent": ""})
        STARTED[0] = True
        set_current(mname)
        return model["handle"]

    def set_block_param(name, model, block, param, value):
        if param == "Position":
            block["params"]["Position"] = param_text(name, value)
            return
        defaults = type_defaults(block["type"])
        aliases = {"resourceamount": "ResourceAmount",
                   "amount": "ResourceAmount",
                   "resourcename": "ResourceName",
                   "servicetime": "ServiceTimeValue",
                   "entitytypename": "EntityTypeName"}
        canon = aliases.get(param.lower(), param)
        if canon not in defaults and \
                canon not in block["params"]:
            err(name, f"بلاک {block['name']} پارامتر {param} "
                      "ندارد")
        block["params"][canon] = param_text(name, value)

    def b_add_block(it, a):
        name = "add_block"
        if len(a) < 2 or len(a) % 2:
            err(name, "add_block(source,destination,"
                      "Name,Value,...)")
        src = text_arg(name, a[0], "source")
        dst = text_arg(name, a[1], "destination")
        lib = src.split("/", 1)[0]
        if lib not in ("sldelib", "simevents", "built-in",
                       "simulink"):
            err(name, f"کتابخانهٔ {lib} در این گام نیست؛ "
                      "sldelib و built-in هست (D7)")
        typ = known_type(src)
        if typ is None:
            err(name, f"بلاک {src} در این گام ساخته نشده "
                      "است (D7)")
        if "/" not in dst:
            err(name, "destination مسیر model/block است")
        parent_path, _, bname = dst.rpartition("/")
        model, container, rel = resolve_container(
            name, parent_path)
        if not bname or bname in container["blocks"]:
            err(name, f"نام بلاک {bname} تکراری یا تهی است")
        block = {"name": bname, "type": typ,
                 "params": type_defaults(typ),
                 "parent_path": rel}
        if typ == "SubSystem":
            ensure_children(block)
        if typ == "ResourcePool":
            block["params"]["ResourceName"] = bname
        container["blocks"][bname] = block
        container["order"].append(bname)
        block["handle"] = new_handle("block", model, block)
        for i in range(2, len(a), 2):
            set_block_param(name, model, block,
                            text_arg(name, a[i], "پارامتر"),
                            a[i + 1])
        set_current(model["name"])
        CURBLOCK[model["name"]] = rel_path(block)
        mark_dirty(model)
        return block["handle"]

    def port_of(name, container, v, what):
        t = text_arg(name, v, what)
        bname, sep, p = t.rpartition("/")
        if not sep or bname not in container["blocks"] or \
                not p.isdigit() or int(p) < 1:
            err(name, f"{what} صورت block/port است و بلاک "
                      "باید در سیستم باشد")
        return bname, int(p)

    def b_add_line(it, a):
        name = "add_line"
        if len(a) != 3:
            err(name, "add_line(model,'src/port','dst/port')")
        model, container, rel = resolve_container(name, a[0])
        src = port_of(name, container, a[1], "مبدأ")
        dst = port_of(name, container, a[2], "مقصد")
        container["lines"].append((src, dst))
        handle = new_handle("line", model,
                            {"src": src, "dst": dst,
                             "parent": rel})
        set_current(model["name"])
        mark_dirty(model)
        return handle

    # ---------- set_param / get_param (D5/D6/D8) ----------
    def is_root(v):
        if text_of(v) is not None or isinstance(
                v, (CellArray, StructArray, StringArray)):
            return False
        try:
            arr = np.asarray(as_array(v), dtype=float).ravel()
        except Exception:
            return False
        return arr.size == 1 and arr[0] == 0.0

    def b_set_param(it, a):
        name = "set_param"
        if len(a) < 3 or len(a) % 2 == 0:
            err(name, "set_param(target,Name,Value,...)")
        no_output(it, name)
        pairs = [(text_arg(name, a[i], "پارامتر"), a[i + 1])
                 for i in range(1, len(a), 2)]
        if is_root(a[0]):
            for param, value in pairs:
                if param == "CurrentSystem":
                    sysname = text_arg(name, value, param)
                    model, block, _c = resolve(name, sysname)
                    if block is not None:
                        set_current(model["name"])
                        CURBLOCK[model["name"]] = \
                            rel_path(block)
                    else:
                        set_current(model["name"])
                else:
                    err(name, f"پارامتر ریشهٔ {param} در این "
                              "گام نیست؛ CurrentSystem هست")
            return None
        if is_config(a[0]):
            cfg = config_of(a[0])
            for param, value in pairs:
                if param not in CONFIG_PARAMS:
                    err(name, f"پارامتر پیکربندی {param} در "
                              "این گام نیست (D8)")
                cfg["params"][param] = param_text(name, value)
                if param == "Name":
                    cfg["name"] = cfg["params"][param]
                    a[0].data[0][0]["Name"] = cfg["name"]
                if param == "Description":
                    a[0].data[0][0]["Description"] = \
                        cfg["params"][param]
            if cfg.get("model") in MODELS:
                model = MODELS[cfg["model"]]
                if model.get("active_config") == cfg["name"]:
                    sync_active_config(model)
                mark_dirty(model)
            return None
        model, block, _c = resolve(name, a[0])
        for param, value in pairs:
            if block is not None:
                set_block_param(name, model, block, param,
                                value)
            elif param in ("StopTime", "StartTime"):
                model["params"][param] = param_text(name, value)
                cfg = find_config(
                    model, model.get("active_config"))
                if cfg is not None:
                    cfg["params"][param] = model["params"][param]
            elif param in ADDED.get(model["name"], set()):
                # documented: add_param parameters work with
                # set_param (D5)
                model["params"][param] = param_text(name, value)
            elif param == "Name":
                err(name, "نام مدل با set_param عوض نمی‌شود")
            elif param == "Dirty":
                err(name, "Dirty خواندنی است")
            else:
                err(name, f"پارامتر مدل {param} در این گام "
                          "نیست؛ StopTime و StartTime و "
                          "پارامتر افزوده هست")
        mark_dirty(model)
        return None

    def b_get_param(it, a):
        name = "get_param"
        if len(a) != 2:
            err(name, "get_param(target,Name)")
        param = text_arg(name, a[1], "پارامتر")
        if is_root(a[0]):
            if param == "CurrentSystem":
                return current_model() or ""
            if param == "ObjectParameters":
                return struct({
                    "CurrentSystem": struct(
                        {"Type": "string"})})
            err(name, f"پارامتر ریشهٔ {param} در این گام "
                      "نیست؛ CurrentSystem هست")
        if is_config(a[0]):
            cfg = config_of(a[0])
            if param in cfg["params"]:
                return cfg["params"][param]
            err(name, f"پارامتر پیکربندی {param} در این گام "
                      "نیست (D8)")
        model, block, container = resolve(name, a[0])
        if block is None:
            if param == "Name":
                return model["name"]
            if param == "Dirty":
                return "on" if model["name"] in DIRTY else "off"
            if param == "FileName":
                return model.get("file", "")
            if param == "ObjectParameters":
                fields = {}
                for key in list(model["params"]) + \
                        ["Dirty", "FileName", "Name"]:
                    fields[key] = struct({"Type": "string"})
                return struct(fields)
            if param in model["params"]:
                return model["params"][param]
            err(name, f"مدل پارامتر {param} ندارد")
        if param == "Name":
            return block["name"]
        if param == "BlockType":
            return block["type"]
        if param == "Parent":
            parent = block.get("parent_path", "")
            return (model["name"] + "/" + parent) if parent \
                else model["name"]
        if param == "ObjectParameters":
            fields = {}
            for key in list(block["params"]) + \
                    ["Name", "BlockType", "Parent"]:
                fields[key] = struct({"Type": "string"})
            return struct(fields)
        aliases = {"resourceamount": "ResourceAmount",
                   "amount": "ResourceAmount",
                   "resourcename": "ResourceName",
                   "servicetime": "ServiceTimeValue",
                   "entitytypename": "EntityTypeName"}
        canon = aliases.get(param.lower(), param)
        if canon in block["params"]:
            return block["params"][canon]
        err(name, f"بلاک {block['name']} پارامتر {param} ندارد")

    # ---------- delete / hilite ----------
    def delete_block_one(model, container, block):
        bname = block["name"]
        container["blocks"].pop(bname, None)
        if bname in container["order"]:
            container["order"].remove(bname)
        container["lines"] = [
            ln for ln in container["lines"]
            if ln[0][0] != bname and ln[1][0] != bname]
        doomed = {id(block)}
        if block["type"] == "SubSystem":
            ensure_children(block)
            stack = [block]
            while stack:
                cur = stack.pop()
                for child in cur.get("blocks", {}).values():
                    doomed.add(id(child))
                    if child["type"] == "SubSystem":
                        ensure_children(child)
                        stack.append(child)
        for h in [h for h, v in HANDLES.items()
                  if v[1] is model and isinstance(v[2], dict)
                  and id(v[2]) in doomed]:
            HANDLES.pop(h, None)
        if CURBLOCK.get(model["name"]) == rel_path(block):
            CURBLOCK.pop(model["name"], None)
        DIRTY.add(model["name"])

    def b_delete_block(it, a):
        name = "delete_block"
        if len(a) != 1:
            err(name, "delete_block(blockArg)")
        no_output(it, name)
        targets = texts_of(a[0])
        if targets is not None:
            for t in targets:
                model, block, container = resolve(name, t)
                if block is None:
                    err(name, f"{t} بلاک نیست")
                delete_block_one(model, container, block)
            return None
        for h in num_mat(name, a[0], "blockArg").ravel():
            if float(h) not in HANDLES:
                err(name, f"handle {h} نیست")
            kind, model, block = HANDLES[float(h)]
            if kind != "block" or block is None:
                err(name, "handle بلاک نیست")
            _m, _b, container = resolve(
                name, full_path(model, block))
            delete_block_one(model, container, block)
        return None

    def b_delete_line(it, a):
        name = "delete_line"
        if len(a) == 1:
            n = 0
            for h in num_mat(name, a[0], "lineHandle").ravel():
                if float(h) not in HANDLES or \
                        HANDLES[float(h)][0] != "line":
                    err(name, f"handle خط {h} نیست")
                _k, model, info = HANDLES.pop(float(h))
                if isinstance(info, dict) and "src" in info:
                    _m, container, _r = resolve_container(
                        name, model["name"] + (
                            "/" + info["parent"]
                            if info["parent"] else ""))
                    pair = (info["src"], info["dst"])
                    if pair in container["lines"]:
                        container["lines"].remove(pair)
                elif model["lines"]:
                    model["lines"].pop(0)
                DIRTY.add(model["name"])
                n += 1
            return one(n)
        if len(a) != 3:
            err(name, "delete_line(sys,'src/port','dst/port')")
        model, container, rel = resolve_container(name, a[0])
        src = port_of(name, container, a[1], "مبدأ")
        dst = port_of(name, container, a[2], "مقصد")
        if (src, dst) not in container["lines"]:
            err(name, "چنین خطی نیست")
        container["lines"].remove((src, dst))
        for h, (kind, m2, info) in list(HANDLES.items()):
            if kind == "line" and m2 is model and \
                    isinstance(info, dict) and \
                    info.get("src") == src and \
                    info.get("dst") == dst and \
                    info.get("parent", "") == rel:
                HANDLES.pop(h, None)
                break
        DIRTY.add(model["name"])
        return one(1)

    def make_no_output_wrap(orig_name):
        orig = ORIG[orig_name]

        def fn(it, a):
            no_output(it, orig_name)
            orig(it, a)
            return None
        return fn

    HILITE_MODES = ("none find error different default user1 "
                    "user2 user3 user4 user5").split()

    def b_hilite_system(it, a):
        name = "hilite_system"
        if not 1 <= len(a) <= 2:
            err(name, "hilite_system(obj[,'none'])")
        mode = (text_arg(name, a[1], "mode").lower()
                if len(a) == 2 else "find")
        if mode not in HILITE_MODES:
            err(name, f"mode ناشناخته {mode}")
        targets = texts_of(a[0])
        paths = []
        if targets is not None:
            for t in targets:
                model, block, _c = resolve(name, t)
                paths.append(full_path(model, block))
                if block is not None:
                    CURBLOCK[model["name"]] = rel_path(block)
                    set_current(model["name"])
        else:
            for h in num_mat(name, a[0], "obj").ravel():
                if float(h) not in HANDLES:
                    err(name, f"handle {h} نیست")
                kind, model, block = HANDLES[float(h)]
                if kind == "line":
                    parent = block.get("parent", "") \
                        if isinstance(block, dict) else ""
                    paths.append(model["name"] + (
                        "/" + parent if parent else ""))
                else:
                    paths.append(full_path(model, block))
                    if block is not None:
                        CURBLOCK[model["name"]] = \
                            rel_path(block)
                        set_current(model["name"])
        for p in paths:
            if mode == "none":
                HIGHLIGHT.pop(p, None)
            else:
                HIGHLIGHT[p] = mode
        return struct({"Name": paths[0] if paths else "",
                       "Mode": mode,
                       "Count": one(len(paths)),
                       "SLClass": "hilite"})

    # ---------- find_system (D5) ----------
    CONSTRAINTS = ("type blocktype name searchdepth findall "
                   "regexp casesensitive searchundermasks "
                   "lookundermasks followlinks "
                   "searchinsidelibrarylinks matchfilter "
                   "variants").split()

    def b_find_system(it, a):
        name = "find_system"
        args = list(a)
        sys_models, sys_is_handle = None, False
        sys_root = None      # (model, container, rel, depth0)
        if args:
            t = text_of(args[0])
            if t is not None and \
                    t.strip().lower() not in CONSTRAINTS:
                model, block, _c = resolve(name, args[0])
                sys_models = [model]
                if block is not None:
                    if block["type"] != "SubSystem":
                        err(name, "sys مدل یا زیرسیستم است")
                    sys_root = (model, block, rel_path(block))
                args = args[1:]
            elif t is None and not isinstance(
                    args[0], (CellArray, StringArray)):
                model, block, _c = resolve(name, args[0])
                sys_models = [model]
                sys_is_handle = True
                if block is not None:
                    if block["type"] != "SubSystem":
                        err(name, "sys مدل یا زیرسیستم است")
                    sys_root = (model, block, rel_path(block))
                args = args[1:]
        if sys_models is None:
            sys_models = list(MODELS.values())
        if len(args) % 2:
            err(name, "find_system(Model,Name,Value,...) "
                      "جفتی است")
        crit = {}
        for i in range(0, len(args), 2):
            key = text_arg(name, args[i], "Name")
            crit[key.lower()] = args[i + 1]

        def crit_text(key, default=None):
            if key not in crit:
                return default
            return text_arg(name, crit[key], key)

        typ = crit_text("type")
        typ = typ.lower() if typ else None
        if typ is not None and typ not in (
                "block_diagram", "block", "line", "port",
                "annotation"):
            err(name, f"Type ناشناخته {typ}")
        block_type = crit_text("blocktype")
        name_pat = crit_text("name")
        regexp = (crit_text("regexp", "off") or "off").lower()
        case = (crit_text("casesensitive", "on")
                or "on").lower()
        find_all = (crit_text("findall", "off")
                    or "off").lower()
        for label, v in (("Regexp", regexp),
                         ("CaseSensitive", case),
                         ("FindAll", find_all)):
            if v not in ("on", "off"):
                err(name, f"{label} یکی از on/off است")
        for key in ("searchundermasks", "lookundermasks"):
            v = crit_text(key)
            if v is not None and v.lower() not in (
                    "none", "graphical", "functional", "all"):
                err(name, f"{key} یکی از none/graphical/"
                          "functional/all است")
        for key in ("followlinks",
                    "searchinsidelibrarylinks"):
            v = crit_text(key)
            if v is not None and v.lower() not in ("on", "off"):
                err(name, f"{key} یکی از on/off است")
        variants = crit_text("variants")
        if variants is not None and variants not in (
                "ActiveVariants", "AllVariants",
                "ActivePlusCodeVariants"):
            err(name, f"Variants ناشناخته {variants}")
        match_filter = crit.get("matchfilter")
        if match_filter is not None and \
                type(match_filter).__name__ != "FunctionHandle":
            err(name, "MatchFilter دستهٔ تابع است؛ "
                      "Simulink.match.* در این گام نیست (D5)")
        depth = None
        if "searchdepth" in crit:
            v = num_mat(name, crit["searchdepth"],
                        "SearchDepth").ravel()
            if v.size != 1 or v[0] < 0 or v[0] != round(v[0]):
                err(name, "SearchDepth صحیح نامنفی است")
            depth = int(v[0])
        param_crit = {k: text_arg(name, v, k)
                      for k, v in crit.items()
                      if k not in CONSTRAINTS}
        flags = 0 if case == "on" else re.IGNORECASE

        def name_ok(bname):
            if name_pat is None:
                return True
            if regexp == "on":
                return re.search(name_pat, bname, flags) \
                    is not None
            return (bname == name_pat if case == "on"
                    else bname.lower() == name_pat.lower())

        def filter_ok(block):
            if match_filter is None:
                return True, True
            out = it.call_handle(
                match_filter,
                [one(handle_val(block["handle"]))], 2)
            if isinstance(out, (list, tuple)):
                match = out[0] if out else 0
                recurse = out[1] if len(out) > 1 else True
            else:
                match, recurse = out, True
            m = np.asarray(as_array(match),
                           dtype=float).ravel()
            r = np.asarray(as_array(recurse),
                           dtype=float).ravel() \
                if not isinstance(recurse, bool) else \
                np.array([1.0 if recurse else 0.0])
            return bool(m.size and m[0]), \
                bool(r.size and r[0])

        paths, hs_out = [], []
        for model in sys_models:
            root_container, root_rel, base_depth = \
                (model, "", 0)
            if sys_root is not None and sys_root[0] is model:
                _m, root_container, root_rel = sys_root
                base_depth = root_rel.count("/") + 1
                ensure_children(root_container)
            root_name = model["name"] + (
                "/" + root_rel if root_rel else "")
            if typ in (None, "block_diagram") and \
                    block_type is None and not param_crit and \
                    name_ok(root_name.rsplit("/", 1)[-1]):
                paths.append(root_name)
                hs_out.append(handle_val(
                    root_container["handle"]
                    if root_rel else model["handle"]))
            if typ in ("block_diagram", "port", "annotation"):
                continue
            if depth == 0:
                continue
            if typ in (None, "block"):
                def rec(container, lvl):
                    for bname in container.get("order", []):
                        block = container["blocks"][bname]
                        match, recurse = filter_ok(block)
                        if match and \
                                (block_type is None or
                                 block["type"] == block_type) \
                                and name_ok(bname) and \
                                not any(
                                    block["params"].get(k) != v
                                    for k, v in
                                    param_crit.items()):
                            paths.append(
                                full_path(model, block))
                            hs_out.append(handle_val(
                                block["handle"]))
                        if block["type"] == "SubSystem" and \
                                recurse and \
                                (depth is None or
                                 lvl < depth):
                            rec(ensure_children(block),
                                lvl + 1)
                rec(root_container, 1)
            if typ == "line" and find_all == "on":
                for h, (kind, m2, info) in HANDLES.items():
                    if kind == "line" and m2 is model:
                        hs_out.append(float(h))
                        paths.append(model["name"])
        if sys_is_handle or find_all == "on":
            return np.array(hs_out, dtype=float).reshape(-1, 1) \
                if hs_out else np.zeros((0, 0))
        return CellArray([[p] for p in paths]) if paths \
            else CellArray([[]])

    # ---------- addterms / replace_block (D7) ----------
    def b_addterms(it, a):
        name = "addterms"
        if len(a) != 1:
            err(name, "addterms(sys)")
        model, container, rel = resolve_container(name, a[0])
        srcs = {ln[0][0] for ln in container["lines"]}
        dsts = {ln[1][0] for ln in container["lines"]}
        added = 0
        for bname in list(container["order"]):
            block = container["blocks"][bname]
            jobs = []
            if block["type"] not in NO_OUT and \
                    bname not in srcs:
                jobs.append(("Terminator", True))
            if block["type"] not in NO_IN and \
                    bname not in dsts:
                jobs.append(("Ground", False))
            for typ, is_out in jobs:
                tname, k = typ, 0
                while tname in container["blocks"]:
                    k += 1
                    tname = f"{typ}{k}"
                tblock = {"name": tname, "type": typ,
                          "params": {}, "parent_path": rel}
                container["blocks"][tname] = tblock
                container["order"].append(tname)
                tblock["handle"] = new_handle(
                    "block", model, tblock)
                pair = ((bname, 1), (tname, 1)) if is_out \
                    else ((tname, 1), (bname, 1))
                container["lines"].append(pair)
                new_handle("line", model,
                           {"src": pair[0], "dst": pair[1],
                            "parent": rel})
                added += 1
        if added:
            DIRTY.add(model["name"])
        return one(added)

    def b_replace_block(it, a):
        name = "replace_block"
        if len(a) < 3:
            err(name, "replace_block(sys,current,new,"
                      "'noprompt')")
        model, container, rel = resolve_container(name, a[0])
        rest = [text_arg(name, v, "آرگومان") for v in a[1:]]
        if not rest or rest[-1].lower() != "noprompt":
            err(name, "بی 'noprompt' دیالوگ انتخاب می‌خواهد "
                      "و در این گام نیست (D7)")
        rest = rest[:-1]
        if len(rest) < 2:
            err(name, "replace_block(sys,current,new,"
                      "'noprompt')")
        new = rest[-1]
        criteria = rest[:-1]
        new_type = known_type(new)
        if new_type is None:
            err(name, f"بلاک جایگزین {new} در این گام ساخته "
                      "نشده است (D7)")
        block_type, param_crit, depth = None, {}, None
        if len(criteria) == 1:
            block_type = criteria[0]
        elif len(criteria) % 2 == 0:
            for i in range(0, len(criteria), 2):
                key, value = criteria[i], criteria[i + 1]
                low = key.lower()
                if low == "blocktype":
                    block_type = value
                elif low == "searchdepth":
                    if not value.isdigit():
                        err(name, "SearchDepth صحیح است")
                    depth = int(value)
                elif low in CONSTRAINTS:
                    if low in ("searchundermasks",
                               "lookundermasks") and \
                            value.lower() not in (
                                "none", "graphical",
                                "functional", "all"):
                        err(name, f"{key} ناشناخته {value}")
                else:
                    param_crit[key] = value
        else:
            err(name, "replace_block(sys,Name,Value,...,new,"
                      "'noprompt')")
        replaced = []

        def rec(cont, lvl):
            for bname in list(cont.get("order", [])):
                block = cont["blocks"][bname]
                if (block_type is None or
                        block["type"] == block_type) and \
                        not any(block["params"].get(k) != v
                                for k, v in param_crit.items()):
                    block["type"] = new_type
                    block["params"] = type_defaults(new_type)
                    if new_type == "SubSystem":
                        ensure_children(block)
                    replaced.append(full_path(model, block))
                if block["type"] == "SubSystem" and \
                        (depth is None or lvl < depth):
                    rec(ensure_children(block), lvl + 1)
        if depth != 0:
            rec(container, 1)
        if replaced:
            DIRTY.add(model["name"])
        return CellArray([[p] for p in replaced]) \
            if replaced else CellArray([[]])

    # ---------- fullname / block handle / bdIs / gcb ----------
    def b_getfullname(it, a):
        name = "getfullname"
        if len(a) != 1:
            err(name, "elemPath = getfullname(handle)")
        paths = []
        for h in num_mat(name, a[0], "handle").ravel():
            if float(h) not in HANDLES:
                err(name, f"handle {h} نیست")
            kind, model, block = HANDLES[float(h)]
            if kind == "line":
                parent = block.get("parent", "") \
                    if isinstance(block, dict) else ""
                paths.append(model["name"] + (
                    "/" + parent if parent else ""))
            else:
                paths.append(full_path(model, block))
        return paths[0] if len(paths) == 1 else \
            CellArray([[p] for p in paths])

    def b_block_handle(it, a):
        name = "getSimulinkBlockHandle"
        if not 1 <= len(a) <= 2:
            err(name, "handle = getSimulinkBlockHandle(path"
                      "[,true])")
        load_flag = False
        if len(a) == 2:
            load_flag = on_off(name, a[1], "loadFlag")
        paths = texts_of(a[0])
        if paths is None:
            err(name, "path رشته یا سلول رشته است")
        out = []
        for p in paths:
            block = None
            if "/" in p:
                mname, rest = p.split("/", 1)
                model = MODELS.get(mname)
                if model is None and load_flag:
                    model = load_from_file(name, mname)
                if model is not None:
                    _c, block = walk(model, rest.split("/"))
            out.append(handle_val(block["handle"])
                       if block is not None else -1.0)
        return one(out[0]) if len(out) == 1 else \
            np.array([out])

    def bd_is(name, a, pred):
        if len(a) != 1:
            err(name, f"{name}(sys)")
        targets = texts_of(a[0])
        if targets is None:
            model, _b, _c = resolve(name, a[0],
                                     want_model=True)
            targets = [model["name"]]
        return logical([pred(t) for t in targets])

    def loaded_model(name, t):
        base = os.path.basename(
            re.sub(r"\.(slx|mdl)$", "", t))
        if base not in MODELS:
            err(name, f"مدل {t} بارگذاری نشده است")
        return MODELS[base]

    def b_bd_is_loaded(it, a):
        return bd_is("bdIsLoaded", a, lambda t:
                     os.path.basename(re.sub(
                         r"\.(slx|mdl)$", "", t)) in MODELS)

    def b_bd_is_dirty(it, a):
        return bd_is("bdIsDirty", a, lambda t:
                     loaded_model("bdIsDirty", t)["name"]
                     in DIRTY)

    def b_bd_is_library(it, a):
        return bd_is("bdIsLibrary", a, lambda t:
                     loaded_model("bdIsLibrary", t).get(
                         "kind") == "library")

    def b_bd_is_subsystem(it, a):
        return bd_is("bdIsSubsystem", a, lambda t:
                     loaded_model("bdIsSubsystem", t).get(
                         "kind") == "subsystem")

    def cur_block(model):
        rel = CURBLOCK.get(model["name"])
        if rel:
            _c, block = walk(model, rel.split("/"))
            if block is not None:
                return block
        if model["order"]:
            return model["blocks"][model["order"][-1]]
        return None

    def cur_model_arg(name, a):
        if len(a) > 1:
            err(name, f"{name} | {name}(sys)")
        if a:
            model, _b, _c = resolve(name, a[0],
                                     want_model=True)
            return model
        cur = current_model()
        return MODELS[cur] if cur else None

    def b_gcb(it, a):
        model = cur_model_arg("gcb", a)
        if model is None:
            return ""
        block = cur_block(model)
        return full_path(model, block) if block else ""

    def b_gcbh(it, a):
        model = cur_model_arg("gcbh", a)
        if model is None:
            return one(-1)
        block = cur_block(model)
        return one(handle_val(block["handle"])
                   if block is not None else -1)

    # ---------- configuration set names (D8) ----------
    def config_model(name, v):
        model, block, _c = resolve(name, v)
        if block is not None:
            err(name, "model نام مدل است")
        return model

    def b_get_active_config(it, a):
        if len(a) != 1:
            err("getActiveConfigSet",
                "cs = getActiveConfigSet(model)")
        model = config_model("getActiveConfigSet", a[0])
        cfg = find_config(model, model.get("active_config"))
        return make_config_obj(it, cfg)

    def b_get_config_set(it, a):
        name = "getConfigSet"
        if len(a) != 2:
            err(name, "cs = getConfigSet(model,name)")
        model = config_model(name, a[0])
        cfg = find_config(model, text_arg(name, a[1], "name"))
        if cfg is None:
            err(name, f"مجموعهٔ پیکربندی {a[1]} نیست")
        return make_config_obj(it, cfg)

    def b_get_config_sets(it, a):
        if len(a) != 1:
            err("getConfigSets",
                "names = getConfigSets(model)")
        model = config_model("getConfigSets", a[0])
        return CellArray([[c["name"]]
                          for c in ensure_configs(model)])

    def b_attach_config(it, a):
        name = "attachConfigSet"
        if not 2 <= len(a) <= 3:
            err(name, "attachConfigSet(model,configObj"
                      "[,allowRename])")
        no_output(it, name)
        model = config_model(name, a[0])
        if not is_config(a[1]):
            err(name, "configObj شیء Simulink.ConfigSet است")
        allow = on_off(name, a[2], "allowRename") \
            if len(a) == 3 else False
        cfg = copy_config(config_of(a[1]))
        cfg["model"] = model["name"]
        if find_config(model, cfg["name"]) is not None:
            if not allow:
                err(name, f"مجموعهٔ {cfg['name']} از پیش "
                          "پیوست است؛ allowRename=true")
            base, k = cfg["name"], 1
            while find_config(model, cfg["name"]) is not None:
                k += 1
                cfg["name"] = f"{base}{k}"
            cfg["params"]["Name"] = cfg["name"]
        ensure_configs(model).append(cfg)
        mark_dirty(model)
        return None

    def b_detach_config(it, a):
        name = "detachConfigSet"
        if len(a) != 2:
            err(name, "detachConfigSet(model,name)")
        no_output(it, name)
        model = config_model(name, a[0])
        cname = text_arg(name, a[1], "name")
        cfg = find_config(model, cname)
        if cfg is None:
            err(name, f"مجموعهٔ پیکربندی {cname} نیست")
        if model.get("active_config") == cname:
            err(name, "مجموعهٔ فعال جدا نمی‌شود (سند "
                      "MathWorks)")
        model["configs"].remove(cfg)
        mark_dirty(model)
        return None

    def b_set_active_config(it, a):
        name = "setActiveConfigSet"
        if len(a) != 2:
            err(name, "setActiveConfigSet(model,name)")
        no_output(it, name)
        model = config_model(name, a[0])
        cname = text_arg(name, a[1], "name")
        if find_config(model, cname) is None:
            err(name, f"مجموعهٔ {cname} پیوست نیست؛ نخست "
                      "attachConfigSet")
        model["active_config"] = cname
        sync_active_config(model)
        mark_dirty(model)
        return None

    # ---------- registration ----------
    override("simulink", make_start("simulink"),
             "بی‌خروجی است (D2).",
             example="simulink(); s=isSimulinkStarted()",
             arity=(0, 0))
    override("start_simulink", make_start("start_simulink"),
             "بی‌خروجی است (D2).",
             example="start_simulink(); "
                     "s=isSimulinkStarted()", arity=(0, 0))
    override("isSimulinkStarted", b_is_started,
             "خروجی منطقی است (D8).",
             example="start_simulink(); "
                     "s=islogical(isSimulinkStarted())")
    override("load_system", b_load_system,
             "مدل را از فایل ذخیره‌شده نیز می‌خواند (D1).",
             example="new_system('m673load'); "
                     "save_system('m673load'); "
                     "bdclose('m673load'); "
                     "h=load_system('m673load'); "
                     "s=bdIsLoaded('m673load'); "
                     "bdclose('m673load')")
    override("open_system", b_open_system,
             "بی‌خروجی است و از فایل و مسیر تودرتو باز "
             "می‌کند (D2/D4).",
             example="new_system('m673open'); "
                     "open_system('m673open'); "
                     "s=strcmp(gcs(),'m673open'); "
                     "bdclose('m673open')", arity=(-1, 0))
    override("save_system", b_save_system,
             "فایل واقعی می‌نویسد و گزینه‌های مستند و "
             "newsys=[] دارد (D1/D3).",
             example="new_system('m673save'); "
                     "f=save_system('m673save',[],"
                     "'ErrorIfShadowed',false); "
                     "s=strcmp(f,'m673save.slx'); "
                     "bdclose('m673save')")
    override("bdclose", b_bdclose,
             "بی‌خروجی است (D2).",
             example="new_system('m673close'); "
                     "bdclose('m673close'); "
                     "s=~bdIsLoaded('m673close')",
             arity=(-1, 0))
    override("close_system", b_close_system,
             "صورت saveflag و newsys و گزینه‌های مستند "
             "دارد (D3).",
             example="new_system('m673cs'); "
                     "close_system('m673cs',0); "
                     "s=~bdIsLoaded('m673cs')", arity=(-1, 0))
    override("new_system", b_new_system,
             "صورت Library و Subsystem و Model و untitled "
             "شماره‌دار و سیستم جاری (D4/D6).",
             example="h=new_system('m673lib','Library'); "
                     "s=bdIsLibrary('m673lib'); "
                     "bdclose('m673lib')")
    override("add_block", b_add_block,
             "نوع‌های داخلی built-in و مقصد تودرتو و بلاک "
             "جاری (D4/D6/D7).",
             example="new_system('m673add'); "
                     "h=add_block('built-in/Gain','m673add/g'); "
                     "s=strcmp(get_param('m673add/g','Gain'),"
                     "'1'); bdclose('m673add')")
    override("add_line", b_add_line,
             "خط در زیرسیستم و handle با دو سر خط (D4).",
             example="new_system('m673line'); "
                     "add_block('built-in/Constant',"
                     "'m673line/c'); "
                     "add_block('built-in/Gain','m673line/g'); "
                     "l=add_line('m673line','c/1','g/1'); "
                     "s=strcmp(getfullname(l),'m673line'); "
                     "bdclose('m673line')")
    override("set_param", b_set_param,
             "پارامتر افزوده و ریشهٔ CurrentSystem و "
             "مجموعهٔ پیکربندی (D5/D6/D8).",
             example="new_system('m673set'); "
                     "add_param('m673set','P','1'); "
                     "set_param('m673set','P','9'); "
                     "s=strcmp(get_param('m673set','P'),'9'); "
                     "bdclose('m673set')", arity=(-1, 0))
    override("get_param", b_get_param,
             "ریشهٔ CurrentSystem و Dirty و FileName و "
             "مجموعهٔ پیکربندی (D5/D6/D8).",
             example="new_system('m673get'); "
                     "s=strcmp(get_param(0,'CurrentSystem'),"
                     "'m673get'); bdclose('m673get')")
    override("delete_block", b_delete_block,
             "بی‌خروجی و مسیر تودرتو (D2/D4).",
             example="new_system('m673delb'); "
                     "add_block('built-in/Gain','m673delb/g'); "
                     "delete_block('m673delb/g'); "
                     "s=numel(find_system('m673delb','Type',"
                     "'block')); bdclose('m673delb')",
             arity=(1, 0))
    override("delete_line", b_delete_line,
             "حذف دقیق خط با handle و در زیرسیستم (D4).",
             example="new_system('m673dell'); "
                     "add_block('built-in/Constant',"
                     "'m673dell/c'); "
                     "add_block('built-in/Gain','m673dell/g'); "
                     "l=add_line('m673dell','c/1','g/1'); "
                     "s=delete_line(l); bdclose('m673dell')")
    override("add_param", make_no_output_wrap("add_param"),
             "بی‌خروجی است (D2).",
             example="new_system('m673addp'); "
                     "add_param('m673addp','MyParam','7'); "
                     "s=strcmp(get_param('m673addp',"
                     "'MyParam'),'7'); bdclose('m673addp')",
             arity=(-1, 0))
    override("delete_param",
             make_no_output_wrap("delete_param"),
             "بی‌خروجی است (D2).",
             example="new_system('m673delp'); "
                     "add_param('m673delp','MyParam','7'); "
                     "delete_param('m673delp','MyParam'); "
                     "s=bdIsDirty('m673delp'); "
                     "bdclose('m673delp')", arity=(-1, 0))
    override("hilite_system", b_hilite_system,
             "مسیر تودرتو را برجسته می‌کند (D4).",
             example="new_system('m673hil'); "
                     "add_block('built-in/Gain','m673hil/g'); "
                     "h=hilite_system('m673hil/g'); "
                     "s=h.Count; bdclose('m673hil')")
    override("find_system", b_find_system,
             "قیدهای SearchUnderMasks و FollowLinks و "
             "MatchFilter و جست‌وجوی تودرتو (D4/D5).",
             example="new_system('m673find'); "
                     "add_block('built-in/SubSystem',"
                     "'m673find/sub'); "
                     "add_block('built-in/Gain',"
                     "'m673find/sub/g'); "
                     "p=find_system('m673find','BlockType',"
                     "'Gain','SearchUnderMasks','all'); "
                     "s=numel(p); bdclose('m673find')")
    override("addterms", b_addterms,
             "شمار درگاه نوع‌های داخلی و زیرسیستم (D7).",
             example="new_system('m673terms'); "
                     "add_block('built-in/Gain','m673terms/g'); "
                     "s=addterms('m673terms'); "
                     "bdclose('m673terms')")
    override("replace_block", b_replace_block,
             "صورت پارامتر-مقدار و نوع‌های داخلی (D7).",
             example="new_system('m673repl'); "
                     "add_block('built-in/Integrator',"
                     "'m673repl/i'); "
                     "r=replace_block('m673repl','Integrator',"
                     "'Gain','noprompt'); s=numel(r); "
                     "bdclose('m673repl')")
    override("getfullname", b_getfullname,
             "مسیر بلاک تودرتو و خط از handle (D4).",
             example="new_system('m673full'); "
                     "h=add_block('built-in/Gain','m673full/g'); "
                     "s=strcmp(getfullname(h),'m673full/g'); "
                     "bdclose('m673full')")
    override("getSimulinkBlockHandle", b_block_handle,
             "مسیر تودرتو و بارگذاری با پرچم true (D1/D4).",
             example="new_system('m673hdl'); "
                     "add_block('built-in/SubSystem',"
                     "'m673hdl/sub'); "
                     "add_block('built-in/Gain',"
                     "'m673hdl/sub/g'); "
                     "s=getSimulinkBlockHandle("
                     "'m673hdl/sub/g')>0; bdclose('m673hdl')")
    override("bdIsLoaded", b_bd_is_loaded,
             "خروجی منطقی است (D8).",
             example="new_system('m673loaded'); "
                     "s=islogical(bdIsLoaded('m673loaded')); "
                     "bdclose('m673loaded')")
    override("bdIsDirty", b_bd_is_dirty,
             "خروجی منطقی و تغییر پس از بارگذاری (D8).",
             example="new_system('m673dirty'); "
                     "load_system('m673dirty'); "
                     "add_block('built-in/Gain',"
                     "'m673dirty/g'); "
                     "s=bdIsDirty('m673dirty'); "
                     "bdclose('m673dirty')")
    override("bdIsLibrary", b_bd_is_library,
             "کتابخانهٔ ساخته‌شده با new_system را می‌شناسد "
             "(D4).",
             example="new_system('m673islb','Library'); "
                     "s=bdIsLibrary('m673islb'); "
                     "bdclose('m673islb')")
    override("bdIsSubsystem", b_bd_is_subsystem,
             "زیرسیستم ساخته‌شده با new_system را می‌شناسد "
             "(D4).",
             example="new_system('m673issb','Subsystem'); "
                     "s=bdIsSubsystem('m673issb'); "
                     "bdclose('m673issb')")
    override("gcb", b_gcb,
             "مسیر تودرتوی بلاک جاری (D4/D6).",
             example="new_system('m673gcb'); "
                     "add_block('built-in/Gain','m673gcb/g'); "
                     "s=strcmp(gcb(),'m673gcb/g'); "
                     "bdclose('m673gcb')")
    override("gcbh", b_gcbh,
             "handle بلاک جاری تودرتو (D4/D6).",
             example="new_system('m673gcbh'); "
                     "add_block('built-in/Gain','m673gcbh/g'); "
                     "s=gcbh()>0; bdclose('m673gcbh')")
    new_name("getActiveConfigSet", b_get_active_config,
             "cs = getActiveConfigSet(model)\n"
             "مجموعهٔ پیکربندی فعال مدل را برمی‌گرداند.\n"
             "مثال: new_system('m673cfg'); "
             "cs=getActiveConfigSet('m673cfg'); "
             "s=strcmp(get_param(cs,'Name'),'Configuration'); "
             "bdclose('m673cfg')", (1, 1))
    new_name("getConfigSet", b_get_config_set,
             "cs = getConfigSet(model,name)\n"
             "مجموعهٔ پیکربندی نام‌بردهٔ مدل را برمی‌گرداند.\n"
             "مثال: new_system('m673cfg2'); "
             "cs=getConfigSet('m673cfg2','Configuration'); "
             "s=isa(cs,'Simulink.ConfigSet'); "
             "bdclose('m673cfg2')", (2, 1))
    new_name("getConfigSets", b_get_config_sets,
             "names = getConfigSets(model)\n"
             "نام همهٔ مجموعه‌های پیکربندی مدل را برمی‌گرداند.\n"
             "مثال: new_system('m673cfg3'); "
             "n=getConfigSets('m673cfg3'); s=numel(n); "
             "bdclose('m673cfg3')", (1, 1))
    new_name("attachConfigSet", b_attach_config,
             "attachConfigSet(model,configObj[,allowRename])\n"
             "مجموعهٔ پیکربندی را به مدل می‌پیوندد.\n"
             "مثال: new_system('m673cfg4'); "
             "cs=Simulink.ConfigSet(); "
             "set_param(cs,'Name','Config1'); "
             "attachConfigSet('m673cfg4',cs); "
             "s=numel(getConfigSets('m673cfg4')); "
             "bdclose('m673cfg4')", (-1, 0))
    new_name("detachConfigSet", b_detach_config,
             "detachConfigSet(model,name)\n"
             "مجموعهٔ پیکربندی غیرفعال را از مدل جدا می‌کند.\n"
             "مثال: new_system('m673cfg5'); "
             "cs=Simulink.ConfigSet(); "
             "set_param(cs,'Name','Config1'); "
             "attachConfigSet('m673cfg5',cs); "
             "detachConfigSet('m673cfg5','Config1'); "
             "s=numel(getConfigSets('m673cfg5')); "
             "bdclose('m673cfg5')", (2, 0))
    new_name("setActiveConfigSet", b_set_active_config,
             "setActiveConfigSet(model,name)\n"
             "مجموعهٔ پیکربندی پیوست را فعال می‌کند.\n"
             "مثال: new_system('m673cfg6'); "
             "cs=copy(getActiveConfigSet('m673cfg6')); "
             "set_param(cs,'Name','ConfigCopy'); "
             "attachConfigSet('m673cfg6',cs); "
             "setActiveConfigSet('m673cfg6','ConfigCopy'); "
             "s=strcmp(get_param(getActiveConfigSet("
             "'m673cfg6'),'Name'),'ConfigCopy'); "
             "bdclose('m673cfg6')", (2, 0))
    return S
