# -*- coding: utf-8 -*-
"""گام ۶۶۵ — سازگاری SimEvents: نقص‌های D1 تا D8 گام ۶۶۲.

D1 نیمه‌بسته: صورت مستند obj.method روی نمونهٔ زیرکلاس
matlab.DiscreteEventSystem برای هر ۲۴ متد خدمتی و کنش پیش‌فرض
کار می‌کند و صورت تابعی entry(obj,...) نیز dispatch می‌شود؛
step/stepImpl و درگاه‌های سیگنال matlab.System نیست و سنجاق
است. دسترسی متدهای خدمتی از بیرون کلاس وارسی نشده است.
D2 نیمه‌بسته: simevents بی‌خروجی است و درخواست خروجی طبق سند
خطاست؛ پنجرهٔ گرافیکی کتابخانه باز نمی‌شود و سنجاق است.
D3 نیمه‌بسته: datatype باید شناسهٔ معتبر باشد و نوع‌های داخلی
شناخته می‌شوند؛ نام باس مانند mybus مثال رسمی پذیرفته می‌شود
چون وارسی باس در کامپایل مدل است، پس نام بیگانه هنگام ساخت
هنوز پذیرفته می‌شود و سنجاق است.
D4 نیمه‌بسته: مدل برنامه‌نویسی سیمولینک با new_system و
add_block و add_line و set_param و get_param و close_system و
sim برای هشت بلاک Entity Generator و Queue و Entity Server و
Entity Terminator و Resource Pool و Resource Acquirer و
Resource Releaser و MATLAB Discrete-Event System ساخته شد؛
بلاک‌های دیگر و ذخیرهٔ مدل و GUI نیست و سنجاق است. مسیر
کتابخانهٔ رسمی sldelib است و simevents نیز به‌عنوان نام مستعار
پذیرفته می‌شود.
D5 نیمه‌بسته: dimensions برابر ‎-1 (بعد ارثی قرارداد سیمولینک)
و بردار آمیختهٔ [2 -1] پذیرفته و نگه داشته می‌شود؛ سند
entityType خود ‎-1 را نمی‌گوید و حل آن به اندازهٔ درگاه در
موتور انجام نمی‌شود و سنجاق است.
D6 نیمه‌بسته: خود کلاس matlab.DiscreteEventSystem با ابرکلاس
matlab.System و ارث‌بری classdef و isa و superclasses و
methods هست و handle است؛ API کامل matlab.System و ویژگی
Nontunable مثال رسمی نیست و سنجاق است.
D7 نیمه‌بسته: کنش‌های entry و exit و generate و iterate و
timer و destroy و blocked و testEntry و modified و
resourceAcquired و resourceReleased و setupEvents را موتور
با حرکت موجودیت صدا می‌زند، از جمله صورت نام‌دار نوع موجودیت
مانند CarEntry؛ درگاه سیگنال و فراخوانی تابع سیمولینک نیست و
سنجاق است.
D8 نیمه‌بسته: موتور رویداد گسستهٔ واقعی هست: تقویم رویداد بر
(time,priority)، ذخیره‌های FIFO/LIFO/Priority/SysPriority با
ظرفیت و انسداد، تولید و فرستادن و نابودی و تایمر و پیمایش و
بازآزمایی ورود، گرفتن و رهاکردن منبع از استخر، و لغوها.
فیلد مستند location به رویداد افزوده شد و locationType و
locationIndex گام ۶۶۲ برای سازگاری ماند؛ capacity طبق سند
double مثبت یا Inf است و موتور کف آن را می‌گیرد؛ اولویت
پیش‌فرض eventIterate دوآرگومانی هنوز در سند نیست و تهی ماند؛
فیلدهای آماری خروجی sim و نام‌های پارامتر منبع حدس‌اند؛ تولید
کد نیست و سنجاق است.
mr.py و ext_fuzz662.py دست نخورد؛ ۲۶ override و ۶ نام تازه.
"""
import heapq
import math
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
    CAT = "رویداد گسسته"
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
                         + "\nگام ۶۶۵: " + note
                         + "\nمثال: "
                         + (example or old_example))
        else:
            help_text = (help_text + "\nگام ۶۶۵: " + note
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

    def struct(d):
        return StructArray(list(d.keys()), [[dict(d)]])

    def struct_row(dicts):
        fields = list(dicts[0].keys())
        return StructArray(fields, [[dict(d) for d in dicts]])

    def text_arg(name, v, what, allow_empty=False):
        t = text_of(v)
        if t is None:
            err(name, f"{what} رشته است")
        t = t.strip() if not allow_empty else t
        if not allow_empty and not t:
            err(name, f"{what} تهی نیست")
        return t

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

    def pos_int(name, v, what):
        x = scalar(name, v, what)
        if x < 1 or x != round(x) or not np.isfinite(x):
            err(name, f"{what} صحیح مثبت است")
        return x

    def delay_arg(name, v):
        x = scalar(name, v, "delay")
        if x < 0 or not np.isfinite(x):
            err(name, "delay نامنفی و متناهی است")
        return x

    def tag_arg(name, v):
        return text_arg(name, v, "tag", allow_empty=True)

    def is_struct(v):
        return isinstance(v, StructArray) and v.shape == (1, 1)

    def sdict(v):
        return v.data[0][0] if is_struct(v) else {}

    def se_class(v):
        c = sdict(v).get("SEClass")
        return c if isinstance(c, str) else None

    def entity_name(name, v):
        if se_class(v) == "entityType":
            return sdict(v)["name"]
        return text_arg(name, v, "entityType")

    def text_list(name, v, what):
        if isinstance(v, StringArray):
            return [str(x) for row in v.data for x in row]
        if isinstance(v, CellArray):
            return [text_arg(name, c, what)
                    for row in v.data for c in row]
        return [text_arg(name, v, what)]

    def nout_of(it):
        stack = getattr(it, "_nout_stack", None)
        return stack[-1] if stack else 1

    # ---------- simevents / entityType (D2/D3/D5) ----------
    def b_simevents(it, a):
        if a:
            err("simevents", "simevents() آرگومان نمی‌گیرد")
        if nout_of(it) > 0:
            err("simevents",
                "simevents خروجی ندارد؛ کتابخانه را باز "
                "می‌کند و چیزی برنمی‌گرداند (سند MathWorks)")
        return None

    BUILTIN_TYPES = {
        "double", "single", "int8", "int16", "int32", "int64",
        "uint8", "uint16", "uint32", "uint64", "logical",
        "char", "string", "struct", "cell", "function_handle",
        "half", "fi",
    }
    IDENT = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")

    def b_entity_type(it, a):
        name = "entityType"
        if not 1 <= len(a) <= 4:
            err(name, "entityType(name,datatype,dimensions,"
                      "complexity)")
        d = {"name": text_arg(name, a[0], "name"),
             "dataType": "", "size": np.zeros((0, 0)),
             "complexity": np.zeros((0, 0)),
             "SEClass": "entityType"}
        if not IDENT.match(d["name"]):
            err(name, "name شناسهٔ معتبر متلب است")
        if len(a) >= 2:
            dt = text_arg(name, a[1], "datatype")
            # documented: built-in type or bus object; a bus
            # name (official example 'mybus') is resolved at
            # model compile, so here only the identifier form
            # is checked (D3 remainder)
            if not IDENT.match(dt):
                err(name, "datatype نوع داخلی یا نام شیء باس "
                          "(شناسهٔ معتبر) است")
            d["dataType"] = dt
            d["size"] = np.array([[1.0, 1.0]])
            d["complexity"] = one(0)
        if len(a) >= 3:
            dims = num_mat(name, a[2], "dimensions").ravel()
            ok = dims.size > 0 and np.all(np.isfinite(dims)) \
                and np.all((dims >= 1)
                           & (dims == np.round(dims))
                           | (dims == -1))
            if not ok:
                err(name, "dimensions بردار صحیح مثبت یا ‎-1 "
                          "(بعد ارثی) است")
            d["size"] = dims.reshape(1, -1)
        if len(a) >= 4:
            x = scalar(name, a[3], "complexity")
            if x < 0 or not np.isfinite(x):
                err(name, "complexity منطقی یا نامنفی است")
            d["complexity"] = one(1 if x > 0 else 0)
        return struct(d)

    # ---------- storage / resources ----------
    def capacity_arg(name, v):
        # documented as a double: positive or Inf (D8)
        x = scalar(name, v, "capacity")
        if np.isinf(x) and x > 0:
            return x
        if x <= 0 or np.isnan(x):
            err(name, "capacity عدد مثبت یا Inf است")
        return x

    def order_arg(name, v):
        t = text_arg(name, v, "order").lower()
        if t not in ("ascending", "descending"):
            err(name, "order یکی از ascending/descending است")
        return t

    def storage_struct(name, entity, capacity, kind, key="",
                       order=""):
        return struct({
            "entityType": entity_name(name, entity),
            "capacity": one(capacity), "type": kind,
            "key": key, "order": order,
            "SEClass": "storage"})

    def make_queue(kind):
        def fn(it, a):
            name = "queue" + kind
            want = {"FIFO": 2, "LIFO": 2, "Priority": 4,
                    "SysPriority": 3}[kind]
            if len(a) != want:
                err(name, f"{name} {want} آرگومان می‌گیرد")
            cap = capacity_arg(name, a[1])
            if kind == "Priority":
                return storage_struct(
                    name, a[0], cap, kind,
                    text_arg(name, a[2], "key"),
                    order_arg(name, a[3]))
            if kind == "SysPriority":
                return storage_struct(
                    name, a[0], cap, kind, "",
                    order_arg(name, a[2]))
            return storage_struct(name, a[0], cap, kind)
        return fn

    RES_FIELDS = ["resource", "amount", "SEClass"]

    def b_resource_spec(it, a):
        name = "resourceSpecification"
        if len(a) != 2:
            err(name, "resourceSpecification(resource,amount)")
        resources = text_list(name, a[0], "resource")
        amounts = num_mat(name, a[1], "amount").ravel()
        if amounts.size == 1 and len(resources) > 1:
            amounts = np.full(len(resources), amounts[0])
        if amounts.size != len(resources):
            err(name, "amount با شمار منابع می‌خواند")
        dicts = []
        for r, amt in zip(resources, amounts):
            if amt < 1 or amt != round(amt) or \
                    not np.isfinite(amt):
                err(name, "amount صحیح مثبت است")
            dicts.append({"resource": r, "amount": one(amt),
                          "SEClass": "resourceSpecification"})
        return struct_row(dicts)

    def b_resource_type(it, a):
        name = "resourceType"
        if len(a) != 2:
            err(name, "resourceType(entityType,resourceNames)")
        names = text_list(name, a[1], "resourceNames")
        if not names:
            err(name, "resourceNames تهی نیست")
        return struct({
            "entityType": entity_name(name, a[0]),
            "resourceNames": CellArray([names]),
            "SEClass": "resourceType"})

    def b_init_resource_array(it, a):
        if a:
            err("initResourceArray",
                "initResourceArray() آرگومان نمی‌گیرد")
        return StructArray(RES_FIELDS, [[]])

    def check_resource_spec(name, v):
        if not isinstance(v, StructArray) or \
                list(v.fields) != RES_FIELDS:
            err(name, "resourceSpec از resourceSpecification "
                      "یا initResourceArray است")
        for row in v.data:
            for d in row:
                if d.get("SEClass") != "resourceSpecification":
                    err(name, "resourceSpec از "
                              "resourceSpecification است")
        return v

    # ---------- events (documented location field, D8) ----------
    EVENT_FIELDS = ["type", "delay", "priority", "Storage",
                    "tag", "location", "locationType",
                    "locationIndex", "resourceSpec", "SEClass"]

    def event_struct(kind, delay=0.0, priority=None,
                     storage_id=None, tag="",
                     location_type="", location_index=None,
                     resource_spec=None):
        return struct({
            "type": kind, "delay": one(delay),
            "priority": (one(priority) if priority is not None
                         else np.zeros((0, 0))),
            "Storage": (one(storage_id)
                        if storage_id is not None
                        else np.zeros((0, 0))),
            "tag": tag,
            "location": struct({
                "type": location_type,
                "index": (one(location_index)
                          if location_index is not None
                          else np.zeros((0, 0)))}),
            "locationType": location_type,
            "locationIndex": (one(location_index)
                              if location_index is not None
                              else np.zeros((0, 0))),
            "resourceSpec": (CellArray([[resource_spec]])
                             if resource_spec is not None
                             else np.zeros((0, 0))),
            "SEClass": "event"})

    def empty_events():
        return StructArray(EVENT_FIELDS, [[]])

    def b_init_event_array(it, a):
        if a:
            err("initEventArray",
                "initEventArray() آرگومان نمی‌گیرد")
        return empty_events()

    def b_event_generate(it, a):
        name = "eventGenerate"
        if len(a) != 4:
            err(name, "eventGenerate(storageID,tag,delay,"
                      "priority)")
        return event_struct(
            "generate", delay_arg(name, a[2]),
            pos_int(name, a[3], "priority"),
            pos_int(name, a[0], "storageID"),
            tag_arg(name, a[1]))

    def b_event_iterate(it, a):
        name = "eventIterate"
        if not 2 <= len(a) <= 3:
            err(name, "eventIterate(storageID,tag,priority)")
        priority = (pos_int(name, a[2], "priority")
                    if len(a) == 3 else None)
        return event_struct(
            "iterate", 0.0, priority,
            pos_int(name, a[0], "storageID"),
            tag_arg(name, a[1]))

    def b_event_timer(it, a):
        name = "eventTimer"
        if len(a) != 2:
            err(name, "eventTimer(tag,delay)")
        return event_struct("timer", delay_arg(name, a[1]),
                            tag=tag_arg(name, a[0]))

    def location_args(name, a):
        kind = text_arg(name, a[0], "locationType").lower()
        if kind not in ("storage", "output"):
            err(name, "locationType یکی از storage/output است")
        return kind, pos_int(name, a[1], "locationIndex")

    def b_event_forward(it, a):
        name = "eventForward"
        if len(a) != 3:
            err(name, "eventForward(locationType,"
                      "locationIndex,delay)")
        kind, idx = location_args(name, a)
        return event_struct("forward", delay_arg(name, a[2]),
                            location_type=kind,
                            location_index=idx)

    def b_event_destroy(it, a):
        if a:
            err("eventDestroy", "eventDestroy() آرگومان نمی‌گیرد")
        return event_struct("destroy")

    def b_event_test_entry(it, a):
        name = "eventTestEntry"
        if len(a) != 1:
            err(name, "eventTestEntry(storageId)")
        return event_struct(
            "testEntry",
            storage_id=pos_int(name, a[0], "storageId"))

    def make_resource_event(kind):
        def fn(it, a):
            name = "event" + kind
            if len(a) != 2:
                err(name, f"{name}(resourceSpec,tag)")
            spec = check_resource_spec(name, a[0])
            return event_struct(
                kind[0].lower() + kind[1:],
                tag=tag_arg(name, a[1]), resource_spec=spec)
        return fn

    def b_event_release_all(it, a):
        name = "eventReleaseAllResources"
        if len(a) != 1:
            err(name, "eventReleaseAllResources(tag)")
        return event_struct("releaseAllResources",
                            tag=tag_arg(name, a[0]))

    def b_cancel_destroy(it, a):
        if a:
            err("cancelDestroy",
                "cancelDestroy() آرگومان نمی‌گیرد")
        return event_struct("cancelDestroy")

    def b_cancel_forward(it, a):
        name = "cancelForward"
        if len(a) != 2:
            err(name, "cancelForward(destinationType,"
                      "destinationID)")
        kind, idx = location_args(name, a)
        return event_struct("cancelForward",
                            location_type=kind,
                            location_index=idx)

    def make_cancel_storage(kind):
        def fn(it, a):
            name = "cancel" + kind
            if len(a) != 2:
                err(name, f"{name}(storageID,tag)")
            return event_struct(
                name,
                storage_id=pos_int(name, a[0], "storageID"),
                tag=tag_arg(name, a[1]))
        return fn

    def make_cancel_tag(kind):
        def fn(it, a):
            name = "cancel" + kind
            if len(a) != 1:
                err(name, f"{name}(tag)")
            return event_struct(name, tag=tag_arg(name, a[0]))
        return fn

    SERVICE = {
        "entityType": b_entity_type,
        "queueFIFO": make_queue("FIFO"),
        "queueLIFO": make_queue("LIFO"),
        "queuePriority": make_queue("Priority"),
        "queueSysPriority": make_queue("SysPriority"),
        "eventGenerate": b_event_generate,
        "eventIterate": b_event_iterate,
        "eventTimer": b_event_timer,
        "eventForward": b_event_forward,
        "eventDestroy": b_event_destroy,
        "eventTestEntry": b_event_test_entry,
        "eventAcquireResource":
            make_resource_event("AcquireResource"),
        "eventReleaseResource":
            make_resource_event("ReleaseResource"),
        "eventReleaseAllResources": b_event_release_all,
        "cancelDestroy": b_cancel_destroy,
        "cancelForward": b_cancel_forward,
        "cancelGenerate": make_cancel_storage("Generate"),
        "cancelIterate": make_cancel_storage("Iterate"),
        "cancelTimer": make_cancel_tag("Timer"),
        "cancelAcquireResource":
            make_cancel_tag("AcquireResource"),
        "resourceType": b_resource_type,
        "resourceSpecification": b_resource_spec,
        "initResourceArray": b_init_resource_array,
        "initEventArray": b_init_event_array,
    }

    # ---------- matlab.DiscreteEventSystem class (D1/D6/D7) --
    DES_QUAL = "matlab.DiscreteEventSystem"
    SYS_QUAL = "matlab.System"
    # documented event actions: name -> (params after obj,
    # outputs); entry/exit/... return [entity,events]
    ACTIONS = {
        "entry": (("storage", "entity", "source"),
                  ("entity", "events")),
        "exit": (("storage", "entity", "dst"),
                 ("entity", "events")),
        "generate": (("storage", "entity", "tag"),
                     ("entity", "events")),
        "destroy": (("storage", "entity", "tag"),
                    ("entity", "events")),
        "blocked": (("storage", "entity", "dst"),
                    ("entity", "events")),
        "modified": (("storage", "entity", "tag"),
                     ("entity", "events")),
        "timer": (("storage", "entity", "tag"),
                  ("entity", "events")),
        "resourceAcquired":
            (("storage", "entity", "resources", "tag"),
             ("entity", "events")),
        "resourceReleased":
            (("storage", "entity", "resources", "tag"),
             ("entity", "events")),
        "iterate": (("storage", "entity", "tag", "cur"),
                    ("entity", "events", "next")),
        "testEntry": (("storage", "entity", "source"),
                      ("accept",)),
        "setupEvents": ((), ("events",)),
    }
    IMPL = {
        "getEntityTypesImpl": (("entityTypes",)),
        "getEntityPortsImpl": (("inputTypes", "outputTypes")),
        "getEntityStorageImpl": (("storageSpecs", "I", "O")),
        "getResourceNamesImpl": (("resNames",)),
    }
    # engine clock per interpreter id, for getCurrentTime
    CLOCK = {}

    def _des_def(it):
        cls = it.classes.get(DES_QUAL)
        if cls is not None:
            return cls
        sys_cls = it.classes.get(SYS_QUAL)
        if sys_cls is None:
            sys_cls = _mr.ClassDef("System", None, None, True)
            sys_cls.qualified_name = SYS_QUAL
            sys_cls.package = "matlab"
            for mname, params, outputs in (
                    ("getCurrentTime", ("obj",), ("t",)),
                    ("isLocked", ("obj",), ("tf",))):
                sys_cls.methods[mname] = _mr.MethodDef(
                    mname, params, outputs, [], False,
                    "public", False, sys_cls)
            it.classes[SYS_QUAL] = sys_cls
        cls = _mr.ClassDef("DiscreteEventSystem", SYS_QUAL,
                           sys_cls, True)
        cls.qualified_name = DES_QUAL
        cls.package = "matlab"
        cls.methods.update(sys_cls.methods)
        for mname in SERVICE:
            cls.methods[mname] = _mr.MethodDef(
                mname, ("obj", "varargin"), ("out",), [],
                False, "public", False, cls)
        for mname, (params, outputs) in ACTIONS.items():
            cls.methods[mname] = _mr.MethodDef(
                mname, ("obj",) + params, outputs, [],
                False, "public", False, cls)
        for mname, outputs in IMPL.items():
            cls.methods[mname] = _mr.MethodDef(
                mname, ("obj",), outputs, [], False,
                "protected", False, cls)
        it.classes[DES_QUAL] = cls
        return cls

    def _des_dispatch(it, obj, name, args, requested):
        if name in SERVICE:
            return SERVICE[name](it, list(args))
        if name == "getCurrentTime":
            return one(CLOCK.get(id(it), 0.0))
        if name == "isLocked":
            return np.array([[id(it) in CLOCK]])
        if name in IMPL:
            err(name, f"{name} را زیرکلاس باید پیاده کند؛ "
                      "کلاس پایه پیاده‌سازی پیش‌فرض ندارد")
        if name == "setupEvents":
            return empty_events()
        if name == "testEntry":
            return np.array([[True]])
        # default event action: entity unchanged, no events
        params, outputs = ACTIONS[name]
        entity = args[1] if len(args) > 1 else struct({})
        outs = [entity, empty_events()]
        if name == "iterate":
            outs.append(np.array([[True]]))
        if requested <= 1:
            return outs[0]
        return _mr.MultiOut(outs[:requested])

    if not getattr(_mr, "_SE665_PATCHED", False):
        _mr._SE665_PATCHED = True
        _orig_ensure = _mr.Interpreter._ensure_qualified
        _orig_call_method = _mr.Interpreter.call_method

        def _ensure_qualified(self, qualified):
            if qualified in (DES_QUAL, SYS_QUAL):
                _des_def(self)
                return True
            return _orig_ensure(self, qualified)

        def _call_method(self, obj, name, args, requested=1,
                         internal=False):
            method = obj.cls.methods.get(name) \
                if isinstance(obj, _mr.ClassObject) else None
            if method is not None and method.origin is not None \
                    and method.origin.qualified_name in (
                        DES_QUAL, SYS_QUAL) \
                    and (name in SERVICE or name in ACTIONS
                         or name in IMPL
                         or name in ("getCurrentTime",
                                     "isLocked")):
                if not internal:
                    self._check_handle_alive(
                        obj, f"متد {obj.cls.name}.{name}")
                    self._check_access(
                        method.access, method.origin,
                        f"متد {obj.cls.name}.{name}")
                return _des_dispatch(self, obj, name, args,
                                     requested)
            return _orig_call_method(self, obj, name, args,
                                     requested, internal)

        _mr.Interpreter._ensure_qualified = _ensure_qualified
        _mr.Interpreter.call_method = _call_method

    def is_des_obj(v):
        return isinstance(v, _mr.ClassObject) and \
            v.cls.is_subclass_of(DES_QUAL)

    # ---------- Simulink model registry (D4) ----------
    MODELS = {}
    HANDLES = {}
    _next_handle = [1000.0]

    def new_handle(kind, model, block=None):
        _next_handle[0] += 1.0
        h = _next_handle[0]
        HANDLES[h] = (kind, model, block)
        return one(h)

    BLOCK_TYPES = {
        "Entity Generator": "EntityGenerator",
        "Queue": "Queue",
        "Entity Queue": "Queue",
        "Entity Server": "EntityServer",
        "Entity Terminator": "EntityTerminator",
        "Resource Pool": "ResourcePool",
        "Resource Acquirer": "ResourceAcquirer",
        "Resource Releaser": "ResourceReleaser",
        "MATLAB Discrete-Event System":
            "MATLABDiscreteEventSystem",
    }
    # documented defaults where the official block page states
    # them; resource amount/name parameter names are labelled
    # guesses in the step note (D8)
    BLOCK_DEFAULTS = {
        "EntityGenerator": {
            "GenerationMethod": "Time-based",
            "TimeSource": "Dialog", "Period": "1",
            "IntergenerationTimeAction": "dt = rand(1,1);",
            "GenerateEntityAtSimulationStart": "on",
            "EntityType": "Structured",
            "EntityTypeName": "Entity",
            "EntityPriority": "300",
            "DataInitialValue": "0",
            "AttributeName": "", "AttributeInitialValue": "",
            "GenerateAction": "", "ExitAction": ""},
        "Queue": {
            "Capacity": "25", "QueueType": "FIFO",
            "QueueOverwriting": "off",
            "EntryAction": "", "ExitAction": "",
            "BlockedAction": ""},
        "EntityServer": {
            "Capacity": "1", "ServiceTimeSource": "Dialog",
            "ServiceTimeValue": "1.0",
            "ServiceTimeAttributeName": "ServiceTime",
            "ServiceTimeAction": "dt = 1;",
            "EntryAction": "", "ServiceCompleteAction": "",
            "ExitAction": "", "BlockedAction": ""},
        "EntityTerminator": {"EntryAction": ""},
        "ResourcePool": {
            "ResourceAmount": "1", "ResourceName": ""},
        "ResourceAcquirer": {
            "ResourceName": "", "ResourceAmount": "1",
            "NumberWaitingEntities": "Inf",
            "EntryAction": "", "ExitAction": "",
            "BlockedAction": ""},
        "ResourceReleaser": {
            "ResourceToRelease": "All", "ResourceName": "",
            "ResourceAmount": "1",
            "EntryAction": "", "ExitAction": "",
            "BlockedAction": ""},
        "MATLABDiscreteEventSystem": {
            "System": "", "SimulateUsing": "Code generation"},
    }
    PARAM_ALIASES = {
        "resourceamount": "ResourceAmount",
        "amount": "ResourceAmount",
        "resourcename": "ResourceName",
        "servicetime": "ServiceTimeValue",
        "entitytypename": "EntityTypeName",
    }

    def param_value_text(name, v):
        t = text_of(v)
        if t is not None:
            return t
        a = num_mat(name, v, "مقدار پارامتر").ravel()
        if a.size == 1:
            x = a[0]
            return "Inf" if np.isinf(x) else repr(float(x))
        return "[" + " ".join(repr(float(x)) for x in a) + "]"

    def resolve_target(name, v):
        """-> (model_dict, block_dict or None)"""
        t = text_of(v)
        if t is not None:
            t = t.strip()
            if t in MODELS:
                return MODELS[t], None
            if "/" in t:
                mname, bname = t.split("/", 1)
                model = MODELS.get(mname)
                if model is not None and \
                        bname in model["blocks"]:
                    return model, model["blocks"][bname]
            err(name, f"مدل یا بلاک {t} نیست؛ نخست "
                      "new_system و add_block")
        a = num_mat(name, v, "هدف").ravel()
        if a.size == 1 and float(a[0]) in HANDLES:
            _kind, model, block = HANDLES[float(a[0])]
            return model, block
        err(name, "هدف نام مدل، مسیر بلاک یا handle است")

    def set_block_param(name, model, block, param, value):
        if block is None:
            if param not in ("StopTime", "StartTime", "Name"):
                err(name, f"پارامتر مدل {param} در این گام "
                          "نیست؛ StopTime و StartTime هست")
            if param == "Name":
                err(name, "نام مدل با set_param عوض نمی‌شود")
            model["params"][param] = param_value_text(
                name, value)
            return
        canon = PARAM_ALIASES.get(param.lower(), param)
        if canon == "Position":
            block["params"]["Position"] = param_value_text(
                name, value)
            return
        if canon not in BLOCK_DEFAULTS[block["type"]]:
            err(name, f"بلاک {block['name']} پارامتر {param} "
                      "ندارد")
        block["params"][canon] = param_value_text(name, value)

    def b_new_system(it, a):
        name = "new_system"
        if len(a) > 1:
            err(name, "new_system(model)")
        mname = text_arg(name, a[0], "model") if a \
            else "untitled"
        if not IDENT.match(mname):
            err(name, "نام مدل شناسهٔ معتبر است")
        if mname in MODELS:
            err(name, f"مدل {mname} از پیش هست؛ "
                      "close_system نخست")
        model = {"name": mname, "blocks": {}, "order": [],
                 "lines": [],
                 "params": {"StopTime": "10",
                            "StartTime": "0"}}
        MODELS[mname] = model
        model["handle"] = new_handle("model", model)
        return model["handle"]

    def b_close_system(it, a):
        name = "close_system"
        if len(a) != 1:
            err(name, "close_system(model)")
        model, block = resolve_target(name, a[0])
        if block is not None:
            err(name, "close_system مدل می‌گیرد نه بلاک")
        MODELS.pop(model["name"], None)
        for h in [h for h, v in HANDLES.items()
                  if v[1] is model]:
            HANDLES.pop(h, None)
        return None

    def b_add_block(it, a):
        name = "add_block"
        if len(a) < 2 or len(a) % 2:
            err(name, "add_block(source,destination,"
                      "Name,Value,...)")
        src = text_arg(name, a[0], "source")
        dst = text_arg(name, a[1], "destination")
        lib, _, btype = src.partition("/")
        if lib not in ("sldelib", "simevents", "built-in"):
            err(name, f"کتابخانهٔ {lib} در این گام نیست؛ "
                      "sldelib هست (D4)")
        if btype not in BLOCK_TYPES:
            err(name, f"بلاک {btype} در این گام ساخته نشده "
                      "است (D4)؛ بلاک‌های هست: "
                      + " و ".join(sorted(BLOCK_TYPES)))
        if "/" not in dst:
            err(name, "destination مسیر model/block است")
        mname, bname = dst.split("/", 1)
        model = MODELS.get(mname)
        if model is None:
            err(name, f"مدل {mname} نیست؛ نخست new_system")
        if not bname or bname in model["blocks"]:
            err(name, f"نام بلاک {bname} تکراری یا تهی است")
        typ = BLOCK_TYPES[btype]
        block = {"name": bname, "type": typ,
                 "params": dict(BLOCK_DEFAULTS[typ])}
        if typ == "ResourcePool":
            block["params"]["ResourceName"] = bname
        model["blocks"][bname] = block
        model["order"].append(bname)
        block["handle"] = new_handle("block", model, block)
        for i in range(2, len(a), 2):
            set_block_param(name, model, block,
                            text_arg(name, a[i], "پارامتر"),
                            a[i + 1])
        return block["handle"]

    def b_add_line(it, a):
        name = "add_line"
        if len(a) != 3:
            err(name, "add_line(model,'src/port','dst/port')")
        model, block = resolve_target(name, a[0])
        if block is not None:
            err(name, "add_line مدل می‌گیرد")

        def port(v, what):
            t = text_arg(name, v, what)
            bname, sep, p = t.rpartition("/")
            if not sep or bname not in model["blocks"] \
                    or not p.isdigit() or int(p) < 1:
                err(name, f"{what} صورت block/port است و "
                          "بلاک باید در مدل باشد")
            return bname, int(p)

        src = port(a[1], "مبدأ")
        dst = port(a[2], "مقصد")
        model["lines"].append((src, dst))
        return new_handle("line", model)

    def b_set_param(it, a):
        name = "set_param"
        if len(a) < 3 or len(a) % 2 == 0:
            err(name, "set_param(target,Name,Value,...)")
        model, block = resolve_target(name, a[0])
        for i in range(1, len(a), 2):
            set_block_param(name, model, block,
                            text_arg(name, a[i], "پارامتر"),
                            a[i + 1])
        return None

    def b_get_param(it, a):
        name = "get_param"
        if len(a) != 2:
            err(name, "get_param(target,Name)")
        model, block = resolve_target(name, a[0])
        param = text_arg(name, a[1], "پارامتر")
        if block is None:
            if param == "Name":
                return model["name"]
            if param in model["params"]:
                return model["params"][param]
            err(name, f"مدل پارامتر {param} ندارد")
        if param == "Name":
            return block["name"]
        if param == "BlockType":
            return block["type"]
        if param == "Parent":
            return model["name"]
        canon = PARAM_ALIASES.get(param.lower(), param)
        if canon in block["params"]:
            return block["params"][canon]
        err(name, f"بلاک {block['name']} پارامتر {param} ندارد")

    # ---------- discrete-event engine (D4/D7/D8) ----------
    def param_float(block, param, default):
        t = block["params"].get(param, "")
        try:
            return float(t)
        except (TypeError, ValueError):
            return default

    def run_model(it, model, stop_time):
        blocks = model["blocks"]
        lines = {}
        for (sb, sp), (db, dp) in model["lines"]:
            lines.setdefault((sb, sp), (db, dp))
        pools = {}
        for bname in model["order"]:
            b = blocks[bname]
            if b["type"] == "ResourcePool":
                rname = b["params"].get("ResourceName") or bname
                amt = param_float(b, "ResourceAmount", 1.0)
                pools[rname] = {"available": amt, "total": amt,
                                "block": bname}

        def make_storage(kind, capacity, key="", order="",
                         entity_type=""):
            return {"kind": kind, "capacity": capacity,
                    "key": key, "order": order,
                    "entity_type": entity_type, "entities": []}

        rt = {}
        for bname in model["order"]:
            b = blocks[bname]
            r = {"block": b, "name": bname, "type": b["type"],
                 "storages": [], "des": None, "types": {},
                 "I": [1], "O": [1], "pending_gen": [],
                 "stats": {"arrived": 0, "departed": 0,
                           "destroyed": 0, "max_occ": 0}}
            rt[bname] = r
            if b["type"] == "EntityGenerator":
                r["storages"] = [make_storage("FIFO", 1.0)]
            elif b["type"] == "Queue":
                r["storages"] = [make_storage(
                    b["params"].get("QueueType", "FIFO"),
                    param_float(b, "Capacity", 25.0))]
            elif b["type"] == "EntityServer":
                r["storages"] = [make_storage(
                    "FIFO", param_float(b, "Capacity", 1.0))]
            elif b["type"] == "ResourceAcquirer":
                r["storages"] = [make_storage(
                    "FIFO", param_float(
                        b, "NumberWaitingEntities", np.inf))]
            elif b["type"] == "ResourceReleaser":
                r["storages"] = [make_storage("FIFO", np.inf)]
        state = {"now": 0.0, "seq": 0, "next_id": 1,
                 "calendar": [], "events": 0}
        CLOCK[id(it)] = 0.0


        # -- entity helpers --
        def new_entity(type_name, data, priority):
            ent = {"id": state["next_id"], "type": type_name,
                   "data": data, "priority": float(priority),
                   "resources": {}, "loc": None, "ready": None,
                   "service_done": False, "acquired": False,
                   "acquire_wait": None, "arrival": 0}
            state["next_id"] += 1
            return ent

        def entity_struct(ent):
            return struct({
                "sys": struct({"id": one(ent["id"]),
                               "priority": one(ent["priority"])}),
                "data": ent["data"]})

        def update_entity(ent, value):
            if is_struct(value) and "data" in sdict(value):
                d = sdict(value)
                ent["data"] = d["data"]
                sysd = sdict(d.get("sys"))
                if isinstance(sysd.get("priority"),
                              np.ndarray) and \
                        sysd["priority"].size == 1:
                    ent["priority"] = float(
                        sysd["priority"].ravel()[0])
            elif value is not None:
                ent["data"] = value

        def sort_storage(st):
            kind = st["kind"]
            ents = st["entities"]
            if kind == "LIFO":
                ents.sort(key=lambda e: -e["arrival"])
            elif kind == "Priority":
                def keyval(e):
                    d = e["data"]
                    if is_struct(d) and st["key"] in sdict(d):
                        v = sdict(d)[st["key"]]
                        a = np.asarray(as_array(v),
                                       dtype=float).ravel()
                        return float(a[0]) if a.size else 0.0
                    a = np.asarray(as_array(d),
                                   dtype=float).ravel() \
                        if not isinstance(
                            d, (StructArray, CellArray)) \
                        else np.zeros(0)
                    return float(a[0]) if a.size else 0.0
                sign = -1.0 if st["order"] == "descending" \
                    else 1.0
                ents.sort(key=lambda e: (sign * keyval(e),
                                         e["arrival"]))
            elif kind == "SysPriority":
                sign = -1.0 if st["order"] == "descending" \
                    else 1.0
                ents.sort(key=lambda e: (
                    sign * e["priority"], e["arrival"]))
            else:
                ents.sort(key=lambda e: e["arrival"])

        def capacity_of(st):
            cap = st["capacity"]
            return np.inf if np.isinf(cap) else math.floor(cap)

        def occupancy(r):
            return sum(len(s["entities"]) for s in r["storages"])

        def touch_stats(r):
            r["stats"]["max_occ"] = max(r["stats"]["max_occ"],
                                        occupancy(r))

        # -- MATLAB action code on plain blocks --
        def run_code(code, ent=None, want_dt=False):
            saved = it.env
            it.env = dict(saved)
            if ent is not None:
                it.env["entity"] = ent["data"]
            try:
                it.run(_mr.parse_source(code))
                out_entity = it.env.get("entity")
                dt = it.env.get("dt")
            finally:
                it.env = saved
            if ent is not None and out_entity is not None:
                ent["data"] = out_entity
            if want_dt:
                if dt is None:
                    err("sim", "کد اکشن dt را مقدار نداد")
                return scalar("sim", dt, "dt")
            return None

        def block_action(r, param, ent):
            code = r["block"]["params"].get(param, "").strip()
            if code:
                run_code(code, ent)

        # -- resources --
        def try_acquire(ent, spec):
            for rname, amt in spec:
                if rname not in pools:
                    err("sim", f"استخر منبع {rname} در مدل "
                               "نیست؛ Resource Pool بگذار")
                if pools[rname]["available"] < amt:
                    return False
            for rname, amt in spec:
                pools[rname]["available"] -= amt
                ent["resources"][rname] = \
                    ent["resources"].get(rname, 0.0) + amt
            return True

        def release(ent, spec):
            # spec None = all; releasing more than acquired
            # releases all of it (documented)
            items = list(ent["resources"].items()) \
                if spec is None else spec
            for rname, amt in items:
                held = ent["resources"].get(rname, 0.0)
                rel = min(held, amt)
                if rel > 0:
                    ent["resources"][rname] = held - rel
                    if rname in pools:
                        pools[rname]["available"] += rel

        # -- DES action dispatch --
        def des_method(r, action, ent):
            obj = r["des"]
            if obj is None:
                return None, None
            if ent is not None and ent["type"]:
                named = ent["type"] + action[0].upper() \
                    + action[1:]
                m = obj.cls.methods.get(named)
                if m is not None and m.origin is not None and \
                        m.origin.qualified_name != DES_QUAL:
                    return named, m
            m = obj.cls.methods.get(action)
            return action, m

        def call_des(r, action, ent, args):
            """Returns (entity_value, events, extra) with
            defaults when the action is not overridden."""
            obj = r["des"]
            mname, m = des_method(r, action, ent)
            if m is None or m.origin is None or \
                    m.origin.qualified_name == DES_QUAL:
                if action == "testEntry":
                    return None, None, True
                if action == "iterate":
                    return None, None, True
                return None, None, None
            params = list(m.params)
            if params and params[-1] == "varargin":
                call_args = list(args)
            else:
                call_args = list(args[:max(len(params) - 1, 0)])
            n_out = max(len(m.outputs), 1)
            result = it.call_method(obj, mname, call_args,
                                    n_out, internal=True)
            outs = list(result) if isinstance(
                result, _mr.MultiOut) else [result]
            if action == "testEntry":
                a = np.asarray(as_array(outs[0]),
                               dtype=float).ravel()
                return None, None, bool(a.size and a[0])
            if action == "setupEvents":
                return None, outs[0] if outs else None, None
            # entry-like: [entity,events] or events-only or
            # entity-only, by declared output names
            out_names = [o.lower() for o in m.outputs]
            entity_v = events = extra = None
            for i, oname in enumerate(out_names):
                if i >= len(outs):
                    break
                if oname in ("events", "event"):
                    events = outs[i]
                elif oname == "next":
                    a = np.asarray(as_array(outs[i]),
                                   dtype=float).ravel()
                    extra = bool(a.size and a[0])
                elif oname == "entity":
                    entity_v = outs[i]
            if entity_v is None and events is None and outs:
                entity_v = outs[0]
                if len(outs) > 1:
                    events = outs[1]
            if action == "iterate" and extra is None:
                extra = True
            return entity_v, events, extra

        def schedule(when, priority, ev):
            state["seq"] += 1
            ev["cancelled"] = False
            heapq.heappush(state["calendar"],
                           (when, float(priority),
                            state["seq"], ev))

        def parse_events(value):
            out = []
            if value is None:
                return out
            if isinstance(value, np.ndarray) and value.size == 0:
                return out
            if not isinstance(value, StructArray):
                err("sim", "کنش رویداد باید آرایهٔ رویداد "
                           "برگرداند")
            for row in value.data:
                for d in row:
                    if d.get("SEClass") != "event":
                        err("sim", "کنش رویداد باید رویدادهای "
                                   "ساختهٔ متدهای کلاس را "
                                   "برگرداند")
                    spec = []
                    rs = d.get("resourceSpec")
                    if isinstance(rs, CellArray):
                        for crow in rs.data:
                            for cell in crow:
                                if isinstance(cell, StructArray):
                                    for srow in cell.data:
                                        for sd in srow:
                                            spec.append((
                                                sd["resource"],
                                                float(np.asarray(
                                                    sd["amount"])
                                                    .ravel()[0])))
                    def num(field):
                        v = d.get(field)
                        if isinstance(v, np.ndarray) \
                                and v.size == 1:
                            return float(v.ravel()[0])
                        return None
                    loc = sdict(d.get("location"))
                    out.append({
                        "type": d["type"],
                        "delay": num("delay") or 0.0,
                        "priority": num("priority"),
                        "storage": num("Storage"),
                        "tag": d.get("tag", ""),
                        "loc_type": loc.get("type", "")
                        or d.get("locationType", ""),
                        "loc_index": num("locationIndex"),
                        "spec": spec})
            return out

        def cancel_events(r, ent, ev):
            kind = ev["type"]
            for _t, _p, _s, other in state["calendar"]:
                if other.get("kind") != "des" or \
                        other["block"] != r["name"]:
                    continue
                o = other["ev"]
                match = False
                if kind == "cancelGenerate":
                    match = o["type"] == "generate" and \
                        o["storage"] == ev["storage"] and \
                        o["tag"] == ev["tag"]
                elif kind == "cancelIterate":
                    match = o["type"] == "iterate" and \
                        o["storage"] == ev["storage"] and \
                        o["tag"] == ev["tag"]
                elif kind == "cancelTimer":
                    match = o["type"] == "timer" and \
                        o["tag"] == ev["tag"] and \
                        other["ent"] is ent
                elif kind == "cancelDestroy":
                    match = o["type"] == "destroy" and \
                        other["ent"] is ent
                elif kind == "cancelForward":
                    match = o["type"] == "forward" and \
                        o["loc_type"] == ev["loc_type"] and \
                        o["loc_index"] == ev["loc_index"] and \
                        other["ent"] is ent
                elif kind == "cancelAcquireResource":
                    match = o["type"] == "acquireResource" and \
                        o["tag"] == ev["tag"] and \
                        other["ent"] is ent
                if match:
                    other["cancelled"] = True
            if kind == "cancelAcquireResource" and \
                    ent is not None and ent["acquire_wait"] \
                    and ent["acquire_wait"][1] == ev["tag"]:
                ent["acquire_wait"] = None

        def schedule_des_events(r, value, ent):
            for ev in parse_events(value):
                if ev["type"].startswith("cancel"):
                    cancel_events(r, ent, ev)
                    continue
                prio = ev["priority"]
                if prio is None:
                    prio = ent["priority"] if ent else 300.0
                schedule(state["now"] + ev["delay"], prio,
                         {"kind": "des", "block": r["name"],
                          "ent": ent, "ev": ev})

        # -- movement --
        def downstream(r, port=1):
            return lines.get((r["name"], port))

        def des_storage_for_port(r, port):
            idxs = [i for i in r["I"] if i]
            if 1 <= port <= len(r["I"]) and r["I"][port - 1]:
                return int(r["I"][port - 1]) - 1
            if 1 <= port <= len(idxs):
                return int(idxs[port - 1]) - 1
            return 0

        def target_storage(r, port):
            if r["type"] == "MATLABDiscreteEventSystem":
                return des_storage_for_port(r, port)
            return 0

        def accepts(r, sidx, ent, source):
            if r["type"] == "EntityTerminator":
                return True
            if r["type"] == "ResourcePool":
                return False
            st = r["storages"][sidx]
            if r["type"] == "MATLABDiscreteEventSystem" and \
                    st["entity_type"] and ent["type"] and \
                    st["entity_type"] != ent["type"]:
                err("sim", f"نوع موجودیت {ent['type']} با "
                           f"ذخیرهٔ {st['entity_type']} "
                           "نمی‌خواند")
            if len(st["entities"]) >= capacity_of(st):
                return False
            if r["type"] == "MATLABDiscreteEventSystem":
                _e, _ev, ok = call_des(
                    r, "testEntry", ent,
                    [one(sidx + 1), entity_struct(ent), source])
                return bool(ok)
            return True

        def insert(r, sidx, ent, source):
            st = r["storages"][sidx]
            state["seq"] += 1
            ent["arrival"] = state["seq"]
            ent["loc"] = (r["name"], sidx)
            ent["ready"] = None
            ent["service_done"] = False
            ent["acquired"] = False
            st["entities"].append(ent)
            sort_storage(st)
            r["stats"]["arrived"] += 1
            touch_stats(r)
            enter_behavior(r, sidx, ent, source)

        def enter_behavior(r, sidx, ent, source):
            typ = r["type"]
            if typ == "Queue":
                block_action(r, "EntryAction", ent)
                ent["ready"] = downstream(r)
            elif typ == "EntityServer":
                block_action(r, "EntryAction", ent)
                svc = service_time(r, ent)
                schedule(state["now"] + svc, ent["priority"],
                         {"kind": "service", "block": r["name"],
                          "ent": ent})
            elif typ == "ResourceAcquirer":
                block_action(r, "EntryAction", ent)
            elif typ == "ResourceReleaser":
                block_action(r, "EntryAction", ent)
                p = r["block"]["params"]
                if p.get("ResourceToRelease", "All") == "All":
                    release(ent, None)
                else:
                    release(ent, [(
                        p.get("ResourceName", ""),
                        param_float(r["block"],
                                    "ResourceAmount", 1.0))])
                ent["ready"] = downstream(r)
            elif typ == "MATLABDiscreteEventSystem":
                ev, events, _x = call_des(
                    r, "entry", ent,
                    [one(sidx + 1), entity_struct(ent), source])
                if ev is not None:
                    update_entity(ent, ev)
                    sort_storage(r["storages"][sidx])
                schedule_des_events(r, events, ent)

        def service_time(r, ent):
            p = r["block"]["params"]
            src = p.get("ServiceTimeSource", "Dialog")
            if src == "MATLAB action":
                return run_code(p.get("ServiceTimeAction",
                                      "dt = 1;"), ent,
                                want_dt=True)
            if src == "Attribute":
                d = ent["data"]
                attr = p.get("ServiceTimeAttributeName",
                             "ServiceTime")
                if is_struct(d) and attr in sdict(d):
                    return scalar("sim", sdict(d)[attr],
                                  "ServiceTime")
                err("sim", f"ویژگی {attr} روی موجودیت نیست")
            return param_float(r["block"], "ServiceTimeValue",
                               1.0)

        def leave(r, sidx, ent, dest_desc):
            st = r["storages"][sidx]
            if ent in st["entities"]:
                st["entities"].remove(ent)
            ent["loc"] = None
            ent["ready"] = None
            r["stats"]["departed"] += 1
            if r["type"] == "MATLABDiscreteEventSystem":
                ev, events, _x = call_des(
                    r, "exit", ent,
                    [one(sidx + 1), entity_struct(ent),
                     dest_desc])
                if ev is not None:
                    update_entity(ent, ev)
                schedule_des_events(r, events, ent)
            elif r["type"] in ("Queue", "EntityServer",
                               "ResourceAcquirer",
                               "ResourceReleaser",
                               "EntityGenerator"):
                block_action(r, "ExitAction", ent)
            if r["type"] == "EntityGenerator":
                schedule_next_generation(r)

        def try_move(ent, dest):
            """dest: (block,port) external, or
            ('__storage__', idx) inside the same DES block."""
            src_name, sidx = ent["loc"]
            r = rt[src_name]
            if dest is None:
                # unconnected output: entity leaves the model
                leave(r, sidx, ent, struct(
                    {"type": "output", "index": one(1)}))
                release(ent, None)
                return True
            if dest[0] == "__storage__":
                didx = dest[1]
                source = struct({"type": "storage",
                                 "index": one(sidx + 1)})
                if not accepts(r, didx, ent, source):
                    return False
                leave(r, sidx, ent, struct(
                    {"type": "storage", "index": one(didx + 1)}))
                insert(r, didx, ent, source)
                return True
            dname, dport = dest
            dr = rt[dname]
            if dr["type"] == "EntityTerminator":
                block_action(dr, "EntryAction", ent)
                leave(r, sidx, ent, struct(
                    {"type": "output", "index": one(1)}))
                dr["stats"]["arrived"] += 1
                dr["stats"]["destroyed"] += 1
                release(ent, None)
                return True
            didx = target_storage(dr, dport)
            source = struct({"type": "input",
                             "index": one(dport)})
            if not accepts(dr, didx, ent, source):
                return False
            leave(r, sidx, ent, struct(
                {"type": "output", "index": one(1)}))
            insert(dr, didx, ent, source)
            return True

        def destroy_entity(r, sidx, ent):
            st = r["storages"][sidx]
            if ent in st["entities"]:
                st["entities"].remove(ent)
            ent["loc"] = None
            r["stats"]["destroyed"] += 1
            release(ent, None)

        # -- generator --
        def generation_period(r, ent=None):
            p = r["block"]["params"]
            if p.get("TimeSource") == "MATLAB action":
                return run_code(
                    p.get("IntergenerationTimeAction",
                          "dt = rand(1,1);"), ent, want_dt=True)
            return param_float(r["block"], "Period", 1.0)

        def schedule_next_generation(r):
            dt = generation_period(r)
            if np.isfinite(dt):
                schedule(state["now"] + dt, 300.0,
                         {"kind": "gen", "block": r["name"],
                          "ent": None})

        def generate_block_entity(r):
            p = r["block"]["params"]
            if p.get("EntityType") == "Anonymous":
                try:
                    data = one(float(
                        p.get("DataInitialValue", "0")))
                except ValueError:
                    data = one(0.0)
            else:
                attrs = {}
                names = [x for x in p.get(
                    "AttributeName", "").split("|") if x]
                vals = p.get("AttributeInitialValue",
                             "").split("|")
                for i, aname in enumerate(names):
                    try:
                        attrs[aname] = one(float(vals[i]))
                    except (IndexError, ValueError):
                        attrs[aname] = one(0.0)
                data = struct(attrs)
            ent = new_entity(p.get("EntityTypeName", "Entity"),
                             data,
                             param_float(r["block"],
                                         "EntityPriority",
                                         300.0))
            block_action(r, "GenerateAction", ent)
            st = r["storages"][0]
            state["seq"] += 1
            ent["arrival"] = state["seq"]
            ent["loc"] = (r["name"], 0)
            st["entities"].append(ent)
            r["stats"]["arrived"] += 1
            touch_stats(r)
            ent["ready"] = downstream(r)

        # -- DES block init --
        def init_des(r):
            b = r["block"]
            cname = b["params"].get("System", "").strip()
            if not cname:
                err("sim", f"بلاک {r['name']} پارامتر System "
                           "(نام کلاس) می‌خواهد")
            if cname not in it.classes:
                it._ensure_qualified(cname)
            cls = it.classes.get(cname)
            if cls is None or not cls.is_subclass_of(DES_QUAL):
                err("sim", f"کلاس {cname} زیرکلاس "
                           "matlab.DiscreteEventSystem نیست")
            obj = it.construct(cls, [], 1)
            r["des"] = obj
            # held by the engine, not by a workspace variable:
            # register as an external root so the handle
            # destructor does not delete it mid-simulation
            it._external_roots.append(obj)
            state.setdefault("des_objects", []).append(obj)

            def impl(mname, n_out):
                m = cls.methods.get(mname)
                if m is None or m.origin is None or \
                        m.origin.qualified_name == DES_QUAL:
                    return None
                result = it.call_method(obj, mname, [], n_out,
                                        internal=True)
                return list(result) if isinstance(
                    result, _mr.MultiOut) else [result]

            types = impl("getEntityTypesImpl", 1)
            if types and isinstance(types[0], StructArray):
                for row in types[0].data:
                    for d in row:
                        r["types"][d.get("name", "")] = d
            ports = impl("getEntityPortsImpl", 2)
            storage = impl("getEntityStorageImpl", 3)
            if storage is None:
                r["storages"] = [make_storage("FIFO", np.inf)]
                r["I"] = [1]
                r["O"] = [1]
            else:
                specs = storage[0]
                r["storages"] = []
                if isinstance(specs, StructArray):
                    for row in specs.data:
                        for d in row:
                            r["storages"].append(make_storage(
                                d.get("type", "FIFO"),
                                float(np.asarray(
                                    d["capacity"]).ravel()[0]),
                                d.get("key", ""),
                                d.get("order", ""),
                                d.get("entityType", "")))
                if not r["storages"]:
                    r["storages"] = [make_storage("FIFO",
                                                  np.inf)]
                def idx_list(v, default):
                    if v is None:
                        return default
                    a = np.asarray(as_array(v),
                                   dtype=float).ravel()
                    return [int(x) for x in a] or default
                r["I"] = idx_list(
                    storage[1] if len(storage) > 1 else None,
                    [1])
                r["O"] = idx_list(
                    storage[2] if len(storage) > 2 else None,
                    [1])
            impl("getResourceNamesImpl", 1)
            m = cls.methods.get("resetImpl")
            if m is not None and m.origin is not None and \
                    m.origin.qualified_name != DES_QUAL:
                it.call_method(obj, "resetImpl", [], 0,
                               internal=True)
            _e, events, _x = call_des(r, "setupEvents", None,
                                      [])
            schedule_des_events(r, events, None)

        for bname in model["order"]:
            if rt[bname]["type"] == \
                    "MATLABDiscreteEventSystem":
                init_des(rt[bname])
        for bname in model["order"]:
            r = rt[bname]
            if r["type"] == "EntityGenerator":
                p = r["block"]["params"]
                if p.get("GenerateEntityAtSimulationStart",
                         "on") == "on":
                    schedule(0.0, 300.0,
                             {"kind": "gen", "block": bname,
                              "ent": None})
                else:
                    schedule_next_generation(r)

        # -- settle: moves/acquires that need no clock --
        def settle():
            for _ in range(100000):
                progress = False
                for bname in model["order"]:
                    r = rt[bname]
                    # pending DES generations
                    while r["pending_gen"]:
                        sidx, tag, prio = r["pending_gen"][0]
                        st = r["storages"][sidx]
                        if len(st["entities"]) >= \
                                capacity_of(st):
                            break
                        r["pending_gen"].pop(0)
                        des_generate(r, sidx, tag)
                        progress = True
                    for sidx, st in enumerate(r["storages"]):
                        if not st["entities"]:
                            continue
                        if r["type"] == "ResourceAcquirer":
                            ent = st["entities"][0]
                            if not ent["acquired"]:
                                p = r["block"]["params"]
                                spec = [(
                                    p.get("ResourceName", ""),
                                    param_float(
                                        r["block"],
                                        "ResourceAmount", 1.0))]
                                if try_acquire(ent, spec):
                                    ent["acquired"] = True
                                    ent["ready"] = \
                                        downstream(r)
                                    progress = True
                        # DES pending resource acquires
                        for ent in list(st["entities"]):
                            if ent["acquire_wait"]:
                                spec, tag = ent["acquire_wait"]
                                if try_acquire(ent, spec):
                                    ent["acquire_wait"] = None
                                    ev, events, _x = call_des(
                                        r, "resourceAcquired",
                                        ent,
                                        [one(sidx + 1),
                                         entity_struct(ent),
                                         spec_struct(spec),
                                         tag])
                                    if ev is not None:
                                        update_entity(ent, ev)
                                    schedule_des_events(
                                        r, events, ent)
                                    progress = True
                        # ready moves: queue/generator/
                        # acquirer/releaser only the front;
                        # server/DES any ready entity
                        if r["type"] in ("Queue",
                                         "EntityGenerator",
                                         "ResourceAcquirer",
                                         "ResourceReleaser"):
                            cand = st["entities"][:1]
                        else:
                            cand = list(st["entities"])
                        for ent in cand:
                            if ent["ready"] is None and \
                                    not (r["type"] ==
                                         "EntityServer"
                                         and ent[
                                             "service_done"]):
                                continue
                            if r["type"] == "EntityServer" and \
                                    not ent["service_done"]:
                                continue
                            dest = ent["ready"]
                            if r["type"] == "EntityServer" and \
                                    dest is None:
                                dest = downstream(r)
                            if try_move(ent, dest):
                                progress = True
                if not progress:
                    return
            err("sim", "چرخهٔ بی‌زمان در مدل؛ حرکت‌ها تمام "
                       "نمی‌شود")

        def spec_struct(spec):
            return struct_row([
                {"resource": rn, "amount": one(amt),
                 "SEClass": "resourceSpecification"}
                for rn, amt in spec]) if spec else \
                StructArray(RES_FIELDS, [[]])

        def des_generate(r, sidx, tag):
            st = r["storages"][sidx]
            tname = st["entity_type"]
            spec = r["types"].get(tname, {})
            size = spec.get("size")
            if isinstance(size, np.ndarray) and size.size \
                    and spec.get("dataType") in BUILTIN_TYPES:
                dims = [max(int(x), 1) for x in
                        np.asarray(size, dtype=float).ravel()]
                data = np.zeros(tuple(dims)) if len(dims) > 1 \
                    else np.zeros((1, dims[0]))
            else:
                data = struct({})
            ent = new_entity(tname, data, 300.0)
            state["seq"] += 1
            ent["arrival"] = state["seq"]
            ent["loc"] = (r["name"], sidx)
            st["entities"].append(ent)
            sort_storage(st)
            r["stats"]["arrived"] += 1
            touch_stats(r)
            ev, events, _x = call_des(
                r, "generate", ent,
                [one(sidx + 1), entity_struct(ent), tag])
            if ev is not None:
                update_entity(ent, ev)
                sort_storage(st)
            schedule_des_events(r, events, ent)
            return ent

        def des_event(r, ent, ev):
            typ = ev["type"]
            if typ == "generate":
                sidx = int(ev["storage"]) - 1
                st = r["storages"][sidx]
                if len(st["entities"]) >= capacity_of(st):
                    r["pending_gen"].append(
                        (sidx, ev["tag"], ev["priority"]))
                else:
                    des_generate(r, sidx, ev["tag"])
                return
            if typ == "iterate":
                sidx = int(ev["storage"]) - 1
                st = r["storages"][sidx]
                snapshot = list(st["entities"])
                for pos, e in enumerate(snapshot):
                    if e["loc"] != (r["name"], sidx):
                        continue
                    cur = struct({
                        "size": one(len(st["entities"])),
                        "position": one(pos + 1)})
                    evv, events, nxt = call_des(
                        r, "iterate", e,
                        [one(sidx + 1), entity_struct(e),
                         ev["tag"], cur])
                    if evv is not None:
                        update_entity(e, evv)
                    schedule_des_events(r, events, e)
                    if not nxt:
                        break
                sort_storage(st)
                return
            if typ == "testEntry":
                return  # settle() retries pending entries
            if ent is None or ent["loc"] is None or \
                    ent["loc"][0] != r["name"]:
                return
            sidx = ent["loc"][1]
            if typ == "forward":
                if ev["loc_type"] == "storage":
                    dest = ("__storage__",
                            int(ev["loc_index"]) - 1)
                else:
                    dest = downstream(r, int(ev["loc_index"]))
                if not try_move(ent, dest):
                    ent["ready"] = dest
                    dst = struct({
                        "type": ev["loc_type"],
                        "index": one(ev["loc_index"])})
                    evv, events, _x = call_des(
                        r, "blocked", ent,
                        [one(sidx + 1), entity_struct(ent),
                         dst])
                    if evv is not None:
                        update_entity(ent, evv)
                    schedule_des_events(r, events, ent)
            elif typ == "destroy":
                evv, events, _x = call_des(
                    r, "destroy", ent,
                    [one(sidx + 1), entity_struct(ent),
                     ev["tag"]])
                destroy_entity(r, sidx, ent)
                schedule_des_events(r, events, ent)
            elif typ == "timer":
                evv, events, _x = call_des(
                    r, "timer", ent,
                    [one(sidx + 1), entity_struct(ent),
                     ev["tag"]])
                if evv is not None:
                    update_entity(ent, evv)
                    sort_storage(r["storages"][sidx])
                schedule_des_events(r, events, ent)
            elif typ == "acquireResource":
                if try_acquire(ent, ev["spec"]):
                    evv, events, _x = call_des(
                        r, "resourceAcquired", ent,
                        [one(sidx + 1), entity_struct(ent),
                         spec_struct(ev["spec"]), ev["tag"]])
                    if evv is not None:
                        update_entity(ent, evv)
                    schedule_des_events(r, events, ent)
                else:
                    ent["acquire_wait"] = (ev["spec"],
                                           ev["tag"])
            elif typ in ("releaseResource",
                         "releaseAllResources"):
                release(ent, ev["spec"]
                        if typ == "releaseResource" else None)
                evv, events, _x = call_des(
                    r, "resourceReleased", ent,
                    [one(sidx + 1), entity_struct(ent),
                     spec_struct(ev["spec"]), ev["tag"]])
                if evv is not None:
                    update_entity(ent, evv)
                schedule_des_events(r, events, ent)

        try:
            settle()
            while state["calendar"]:
                when, _prio, _seq, ev = heapq.heappop(
                    state["calendar"])
                if ev.get("cancelled"):
                    continue
                if when > stop_time:
                    break
                state["now"] = when
                CLOCK[id(it)] = when
                state["events"] += 1
                if state["events"] > 200000:
                    err("sim", "شمار رویدادها از سقف گذشت")
                r = rt[ev["block"]]
                if ev["kind"] == "gen":
                    if not r["storages"][0]["entities"]:
                        generate_block_entity(r)
                elif ev["kind"] == "service":
                    ent = ev["ent"]
                    if ent["loc"] == (r["name"], 0):
                        block_action(
                            r, "ServiceCompleteAction", ent)
                        ent["service_done"] = True
                        ent["ready"] = downstream(r)
                elif ev["kind"] == "des":
                    des_event(r, ev["ent"], ev["ev"])
                settle()
        finally:
            CLOCK.pop(id(it), None)
            for _obj in state.get("des_objects", []):
                if _obj in it._external_roots:
                    it._external_roots.remove(_obj)

        stats = []
        for bname in model["order"]:
            r = rt[bname]
            avail = np.zeros((0, 0))
            if r["type"] == "ResourcePool":
                rname = r["block"]["params"].get(
                    "ResourceName") or bname
                avail = one(pools[rname]["available"])
            stats.append({
                "Block": bname, "Type": r["type"],
                "Arrived": one(r["stats"]["arrived"]),
                "Departed": one(r["stats"]["departed"]),
                "Destroyed": one(r["stats"]["destroyed"]),
                "MaxOccupancy": one(r["stats"]["max_occ"]),
                "FinalOccupancy": one(occupancy(r)),
                "ResourceAvailable": avail,
                "SEClass": "blockStats"})
        return struct({
            "Name": model["name"],
            "tout": np.array([[0.0], [stop_time]]),
            "StopTime": one(stop_time),
            "BlockStats": struct_row(stats)
            if stats else StructArray(
                ["Block", "Type", "Arrived", "Departed",
                 "Destroyed", "MaxOccupancy",
                 "FinalOccupancy", "ResourceAvailable",
                 "SEClass"], [[]]),
            "SEClass": "simulationOutput"})

    def b_sim(it, a):
        name = "sim"
        if a:
            t = text_of(a[0])
            model = MODELS.get(t.strip()) if t else None
            if model is None and t is None:
                try:
                    _m, _b = resolve_target(name, a[0])
                    model = _m if _b is None else None
                except EvalError:
                    model = None
            if model is not None:
                stop = float(model["params"].get(
                    "StopTime", "10"))
                rest = a[1:]
                if len(rest) % 2:
                    err(name, "sim(model,Name,Value,...)")
                for i in range(0, len(rest), 2):
                    pname = text_arg(name, rest[i], "پارامتر")
                    if pname != "StopTime":
                        err(name, f"پارامتر {pname} در sim "
                                  "این گام نیست")
                    stop = scalar(name, rest[i + 1],
                                  "StopTime")
                return run_model(it, model, stop)
        return ORIG[name](it, list(a))

    # ---------- registration ----------
    override("simevents", b_simevents,
             "بی‌خروجی طبق سند؛ درخواست خروجی خطاست و پنجرهٔ "
             "گرافیکی باز نمی‌شود (D2).",
             example="s=0; try; lib=simevents(); catch; "
                     "s=1; end",
             arity=(0, 0))
    override("entityType", b_entity_type,
             "datatype شناسهٔ نوع داخلی یا باس است و dimensions "
             "‎-1 بعد ارثی را می‌پذیرد (D3 و D5).",
             example="t=entityType('Car','double',[2 -1],"
                     "true); s=t.size")
    for kind in ("FIFO", "LIFO", "Priority", "SysPriority"):
        override("queue" + kind, SERVICE["queue" + kind],
                 "capacity طبق سند double مثبت یا Inf است و "
                 "ذخیره در موتور رویداد گسسته به کار می‌رود "
                 "(D8).")
    override("eventForward", b_event_forward,
             "فیلد مستند location با type و index افزوده شد "
             "(D8).",
             example="e=eventForward('output',1,0.8); "
                     "s=e.location.index")
    override("eventIterate", b_event_iterate,
             "صورت دوآرگومانی مثال رسمی هست و اولویت پیش‌فرض "
             "آن در سند نیست و تهی ماند (D8).",
             example="e=eventIterate(1,''); "
                     "s=isempty(e.priority)")
    for mname in ("eventGenerate", "eventTimer",
                  "eventDestroy", "eventTestEntry",
                  "eventAcquireResource",
                  "eventReleaseResource",
                  "eventReleaseAllResources", "cancelDestroy",
                  "cancelForward", "cancelGenerate",
                  "cancelIterate", "cancelTimer",
                  "cancelAcquireResource", "resourceType",
                  "resourceSpecification", "initResourceArray",
                  "initEventArray"):
        override(mname, SERVICE[mname],
                 "صورت obj.method روی زیرکلاس "
                 "matlab.DiscreteEventSystem نیز هست و موتور "
                 "رویداد را اجرا می‌کند (D1 و D7 و D8).")
    override("sim", b_sim,
             "مدل SimEvents ساخته‌شده با new_system و "
             "add_block را با موتور رویداد گسسته اجرا می‌کند؛ "
             "صورت‌های دیگر به نسخهٔ اصلی می‌رود (D4 و D8).")
    new_name("new_system", b_new_system,
             "h = new_system(model)\nمدل سیمولینک تازه در "
             "حافظه می‌سازد و handle برمی‌گرداند.\n"
             "مثال: new_system('m665a'); "
             "s=strcmp(get_param('m665a','Name'),'m665a'); "
             "close_system('m665a')", (-1, 1))
    new_name("add_block", b_add_block,
             "h = add_block(source,destination,Name,Value,...)"
             "\nبلاک SimEvents از sldelib به مدل می‌افزاید؛ "
             "هشت بلاک این گام هست (D4).\n"
             "مثال: new_system('m665b'); "
             "h=add_block('sldelib/Entity Generator',"
             "'m665b/gen','Period','2'); "
             "s=strcmp(get_param('m665b/gen','Period'),'2'); "
             "close_system('m665b')", (-1, 1))
    new_name("add_line", b_add_line,
             "h = add_line(model,'src/port','dst/port')\n"
             "درگاه خروجی بلاکی را به درگاه ورودی بلاک دیگر "
             "وصل می‌کند.\n"
             "مثال: new_system('m665c'); "
             "add_block('sldelib/Entity Generator','m665c/gen'); "
             "add_block('sldelib/Entity Terminator','m665c/term'); "
             "h=add_line('m665c','gen/1','term/1'); s=h>0; "
             "close_system('m665c')", (-1, 1))
    new_name("set_param", b_set_param,
             "set_param(target,Name,Value,...)\nپارامتر مدل "
             "یا بلاک را می‌نشاند؛ مقدارها رشته‌اند.\n"
             "مثال: new_system('m665d'); "
             "set_param('m665d','StopTime','5'); "
             "s=strcmp(get_param('m665d','StopTime'),'5'); "
             "close_system('m665d')", (-1, 0))
    new_name("get_param", b_get_param,
             "v = get_param(target,Name)\nپارامتر مدل یا بلاک "
             "را برمی‌گرداند.\n"
             "مثال: new_system('m665e'); "
             "add_block('sldelib/Queue','m665e/q'); "
             "s=strcmp(get_param('m665e/q','Capacity'),'25'); "
             "close_system('m665e')", (2, 1))
    new_name("close_system", b_close_system,
             "close_system(model)\nمدل را می‌بندد و از حافظه "
             "برمی‌دارد.\n"
             "مثال: new_system('m665f'); "
             "close_system('m665f'); s=1", (-1, 0))
    return S
