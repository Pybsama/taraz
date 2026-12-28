# -*- coding: utf-8 -*-
"""گام ۶۶۹ — سازگاری Stateflow: نقص‌های D1 تا D8 گام ۶۶۶.

D1 نیمه‌بسته: سازنده‌های فضای‌نامی Stateflow برای شانزده کلاس
مستند (State و Box و Transition و Junction و Function و
EMFunction و SLFunction و TruthTable و Annotation و AtomicBox و
AtomicSubchart و SimulinkBasedState و Port و Data و Event و
Message) با آرگومان parent و وارسی نوع parent مستند هر دسته،
درخت اشیا با getParent و getChildren و find با معیار ‎-isa و
جفت ویژگی و ‎-and، و delete با پالایش فرزندان حذف‌شده کار
می‌کند؛ نمودار شیء Stateflow.Chart و جدول گذار
Stateflow.StateTransitionTableChart و ریشه Simulink.Root است.
مجموعهٔ کامل ویژگی‌ها و هندسه و Machine و Editor نیست و سنجاق
است.
D2 نیمه‌بسته: sflib و stateflow و sfhelp و sfdebugger و
sfexplr طبق سند بی‌آرگومان و بی‌خروجی‌اند و درخواست خروجی
خطاست؛ پنجره‌ای باز نمی‌شود و سنجاق است.
D3 نیمه‌بسته: sfnew پرچم‌های مستند ‎-MATLAB و ‎-M و ‎-C و
‎-Mealy و ‎-Moore و ‎-STT و ‎-TT را می‌گیرد و StateMachineType
از Classic و Mealy و Moore است و زبان پیش‌فرض از sfpref
می‌آید؛ مدل‌ها در رجیستری نشست می‌نشینند و find(sfroot,...)
آن‌ها را می‌یابد و sfclose صورت‌های بی‌آرگومان و all و نام و
sfsave صورت‌های نام و نام و نام تازه را دارد. مدل سیمولینک و
فایل واقعی نیست و sfnew هنوز شیء برمی‌گرداند و سنجاق است.
D4 نیمه‌بسته: صورت شیئی obj.method برای convertToSTT و
convertToChart و exportAsStruct و getParent و getChildren و
find و view کار می‌کند و صورت تابعی نیز می‌ماند؛ تبدیل بلوکی
در مدل سیمولینک ساخته نمی‌شود و سنجاق است.
D5 نیمه‌بسته: پیشوند Stateflow. در exportToVersion و
exportAsClass و disableInstrumentation حل می‌شود و
disableInstrumentation(true/false) مستند است؛ فایل صادرشده
نوشته نمی‌شود و نوع خروجی exportToVersion هنوز ساختار است و
سنجاق است.
D6 نیمه‌بسته و اصلاح سند: برخلاف کاتالوگ گام ۶۶۶، sfpref
بی‌آرگومان طبق صفحهٔ رسمی ساختار همهٔ ترجیح‌ها را برمی‌گرداند
و چهار ترجیح مستند دارد (ActionLanguage و
EnableLabelAutoCorrectionForMAL و PatternWizardCustomDir با
پیش‌فرض تهی و ShowTransitionLabelOwner با پیش‌فرض ۰) و صورت
نشاندن مقدار نشسته را برمی‌گرداند؛ ماندگاری میان نشست‌ها نیست
و سنجاق است.
D7 بسته نشد: معنای اجرای نمودار و عملگرهای زمانی و کنشی
(after و tick و in و send) نیست و سنجاق ماند.
D8 نیمه‌بسته: rowText خروجی exportAsStruct سلول تودرتوی مثال
رسمی است ({نام {سلول ستون‌ها} {سلول ستون‌ها}}) و sfprint
فرمت‌های مستند کنونی jpg و pdf و png و svg و tiff و bitmap و
meta را افزون بر صورت‌های قدیمی می‌پذیرد؛ نام فیلدهای جدول
گذار (States و Depths و Transitions) و مقدارهای
sfObjectInfo و aslInfo و decompositionInfo و تولید کد هنوز
حدس یا غایب‌اند و سنجاق است.
mr.py و ext_fuzz666.py دست نخورد؛ ۲۰ override و ۲ نام تازهٔ
مستند getParent و getChildren.
"""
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
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    ORIG_CAT = {}
    for _t, _ns in _mr._HELP_CATEGORIES:
        for _n in _ns:
            ORIG_CAT[_n] = _t
    CAT = "ماشین حالت"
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
                         + "\nگام ۶۶۹: " + note
                         + "\nمثال: "
                         + (example or old_example))
        else:
            help_text = (help_text + "\nگام ۶۶۹: " + note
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
        return a.reshape(1, 1) if a.ndim == 0 else a

    def nout_of(it):
        stack = getattr(it, "_nout_stack", None)
        return stack[-1] if stack else 1

    def no_output(it, name):
        if nout_of(it) > 0:
            err(name, f"{name} خروجی ندارد (سند MathWorks)")

    # ---------- Stateflow API classes (D1) ----------
    CHART = "Stateflow.Chart"
    STT = "Stateflow.StateTransitionTableChart"
    TTC = "Stateflow.TruthTableChart"
    ROOT = "Simulink.Root"
    CLIP = "Stateflow.Clipboard"
    # parent-constructor classes: qualified -> allowed parents
    _CSB = (CHART, "Stateflow.State", "Stateflow.Box")
    _CSBF = _CSB + ("Stateflow.Function",)
    CTORS = {
        "Stateflow.State": _CSB,
        "Stateflow.AtomicSubchart": _CSB,
        "Stateflow.Box": _CSBF,
        "Stateflow.AtomicBox": _CSBF,
        "Stateflow.Annotation": _CSBF,
        "Stateflow.EMFunction": _CSBF,
        "Stateflow.Function": _CSBF,
        "Stateflow.Junction": _CSBF,
        "Stateflow.SimulinkBasedState": _CSBF,
        "Stateflow.SLFunction": _CSBF,
        "Stateflow.Transition": _CSBF,
        "Stateflow.TruthTable": _CSBF,
        "Stateflow.Data": _CSBF,
        "Stateflow.Event": _CSBF,
        "Stateflow.Message": _CSBF,
        "Stateflow.Port": ("Stateflow.State",
                           "Stateflow.AtomicSubchart"),
    }
    CHART_CLASSES = (CHART, STT, TTC)
    SF_CLASSES = CHART_CLASSES + (ROOT, CLIP) + tuple(CTORS)
    METHODS = ("getParent", "getChildren", "find", "view",
               "convertToSTT", "convertToChart",
               "exportAsStruct", "copy")
    CHART_PROPS = ["Name", "ChartType", "ActionLanguage",
                   "StateMachineType", "Path", "Decomposition",
                   "States", "Depths", "Transitions",
                   "IsOpen", "IsSaved", "Instrumentation"]
    OBJ_PROPS = ["Name", "LabelString", "Path", "Decomposition"]

    def _props_for(qual):
        if qual in CHART_CLASSES:
            return CHART_PROPS
        if qual == ROOT:
            return ["Name"]
        if qual == CLIP:
            return ["Contents"]
        props = list(OBJ_PROPS)
        if qual == "Stateflow.Transition":
            props += ["Source", "Destination"]
        if qual in ("Stateflow.Data", "Stateflow.Event",
                    "Stateflow.Message"):
            props += ["Scope"]
        return props

    def _sf_def(it, qual):
        cls = it.classes.get(qual)
        if cls is not None:
            return cls
        short = qual.split(".")[-1]
        cls = _mr.ClassDef(short, None, None, True)
        cls.qualified_name = qual
        cls.package = qual.rsplit(".", 1)[0]
        for pname in _props_for(qual) + ["SFParent",
                                         "SFChildren"]:
            cls.props[pname] = _mr.PropDef(
                pname, None, "public", "public", False, False,
                pname.startswith("SF"), None, None, cls)
        for mname in METHODS:
            cls.methods[mname] = _mr.MethodDef(
                mname, ("obj", "varargin"), ("out",), [],
                False, "public", False, cls)
        it.classes[qual] = cls
        return cls

    def make_obj(it, qual, values=None):
        cls = _sf_def(it, qual)
        elem = {p: np.zeros((0, 0))
                for p in cls.props}
        elem["SFParent"] = np.zeros((0, 0))
        elem["SFChildren"] = CellArray([[]])
        if values:
            elem.update(values)
        return _mr.ClassObject(cls, [[elem]])

    def is_sf(v, quals=None):
        return isinstance(v, _mr.ClassObject) and \
            v.cls.qualified_name in (quals or SF_CLASSES)

    def elem_of(v):
        return v.data[0][0]

    def children_of(v):
        cell = elem_of(v).get("SFChildren")
        if isinstance(cell, CellArray):
            return [c for row in cell.data for c in row]
        return []

    def set_children(v, kids):
        elem_of(v)["SFChildren"] = CellArray([list(kids)])

    def add_child(parent, child):
        kids = children_of(parent)
        kids.append(child)
        set_children(parent, kids)
        elem_of(child)["SFParent"] = parent

    def parent_of(v):
        p = elem_of(v).get("SFParent")
        return p if isinstance(p, _mr.ClassObject) else None

    def alive(it, v):
        return not (isinstance(v, _mr.ClassObject)
                    and it._handle_deleted(v))

    # ---------- preferences (D6) ----------
    prefs = {"ActionLanguage": "MATLAB",
             "EnableLabelAutoCorrectionForMAL": 1.0,
             "PatternWizardCustomDir": "",
             "ShowTransitionLabelOwner": 0.0}
    INSTRUMENTATION = [True]

    # ---------- model registry (D3) ----------
    MODELS = []          # chart objects, creation order

    def register_model(chart):
        if not any(m is chart for m in MODELS):
            MODELS.append(chart)
        return chart

    def find_model(name):
        for m in reversed(MODELS):
            if elem_of(m).get("Name") == name:
                return m
        return None

    def chart_values(name, chart_type, lang, machine="Classic",
                     states=None, depths=None, transitions=None,
                     is_open=1, is_saved=0, instr=1):
        block = {"Chart": "Chart",
                 "StateTransitionTable":
                     "State Transition Table",
                 "TruthTable": "Truth Table"}[chart_type]
        return {
            "Name": name, "ChartType": chart_type,
            "ActionLanguage": lang,
            "StateMachineType": machine,
            "Path": f"{name}/{block}",
            "Decomposition": "OR",
            "States": (states if states is not None
                       else CellArray([[]])),
            "Depths": (depths if depths is not None
                       else np.zeros((0, 0))),
            "Transitions": (transitions
                            if transitions is not None
                            else np.zeros((0, 0))),
            "IsOpen": one(is_open), "IsSaved": one(is_saved),
            "Instrumentation": one(instr)}

    def make_chart(it, name="untitled", chart_type="Chart",
                   lang=None, machine="Classic", **kw):
        qual = {"Chart": CHART,
                "StateTransitionTable": STT,
                "TruthTable": TTC}[chart_type]
        chart = make_obj(it, qual, chart_values(
            name, chart_type,
            lang or prefs["ActionLanguage"], machine, **kw))
        return register_model(chart)

    def is_struct(v):
        return isinstance(v, StructArray) and v.shape == (1, 1)

    def as_chart(it, name, v, default_name="untitled"):
        """Chart object from a chart, a legacy model struct
        (step 666), or a model name (registry lookup)."""
        if is_sf(v, CHART_CLASSES):
            return v
        if is_struct(v) and v.data[0][0].get("SFClass") == "model":
            d = v.data[0][0]

            def num(key, fallback):
                a = np.asarray(d.get(key, fallback), dtype=float)
                return float(a.ravel()[0]) if a.size else fallback
            return make_chart(
                it, d.get("Name", default_name),
                d.get("ChartType", "Chart"),
                d.get("ActionLanguage", "MATLAB"),
                states=d.get("States"), depths=d.get("Depths"),
                transitions=d.get("Transitions"),
                is_open=num("IsOpen", 1),
                is_saved=num("IsSaved", 0),
                instr=num("Instrumentation", 1))
        mname = text_arg(name, v, "model")
        found = find_model(mname)
        return found if found is not None else make_chart(
            it, mname)

    def rebuild_chart(it, chart, chart_type=None, **changes):
        d = elem_of(chart)
        new_type = chart_type or d["ChartType"]
        values = chart_values(
            d["Name"], new_type, d["ActionLanguage"],
            d.get("StateMachineType", "Classic"),
            states=d["States"], depths=d["Depths"],
            transitions=d["Transitions"],
            is_open=float(np.asarray(d["IsOpen"]).ravel()[0]),
            is_saved=float(np.asarray(d["IsSaved"]).ravel()[0]),
            instr=float(np.asarray(
                d["Instrumentation"]).ravel()[0]))
        values.update(changes)
        qual = {"Chart": CHART,
                "StateTransitionTable": STT,
                "TruthTable": TTC}[new_type]
        new = make_obj(it, qual, values)
        kids = children_of(chart)
        set_children(new, kids)
        for kid in kids:
            elem_of(kid)["SFParent"] = new
        for i, m in enumerate(MODELS):
            if m is chart:
                MODELS[i] = new
                break
        else:
            register_model(new)
        return new

    # ---------- hierarchy: getParent/getChildren/find ----------
    def obj_array(objs):
        if not objs:
            return np.zeros((0, 0))
        if len({o.cls.qualified_name for o in objs}) == 1:
            return _mr.ClassObject(
                objs[0].cls,
                [[elem_of(o) for o in objs]])
        return CellArray([[o for o in objs]])

    def descendants(it, root, include_self=True):
        out = []
        stack = [root] if include_self else \
            list(reversed(children_of(root)))
        seen = set()
        while stack:
            cur = stack.pop()
            if id(elem_of(cur)) in seen or not alive(it, cur):
                continue
            seen.add(id(elem_of(cur)))
            out.append(cur)
            stack.extend(reversed(children_of(cur)))
        return out

    def do_get_parent(it, obj):
        if not is_sf(obj):
            err("getParent", "getParent(object) شیء Stateflow "
                             "می‌خواهد")
        parent = parent_of(obj)
        return parent if parent is not None else np.zeros((0, 0))

    def do_get_children(it, obj):
        if not is_sf(obj):
            err("getChildren", "getChildren(object) شیء "
                               "Stateflow می‌خواهد")
        kids = [k for k in children_of(obj) if alive(it, k)]
        return obj_array(kids)

    def do_find(it, root, args):
        name = "find"
        if not is_sf(root):
            err(name, "find(location,...) شیء Stateflow یا "
                      "Simulink.Root می‌خواهد")
        criteria = []
        i = 0
        while i < len(args):
            t = text_of(args[i])
            if t is not None and t.strip() == "-and":
                i += 1
                continue
            if t is not None and t.strip() == "-isa":
                if i + 1 >= len(args):
                    err(name, "find(...,'-isa',class)")
                criteria.append(
                    ("isa", text_arg(name, args[i + 1], "class")))
                i += 2
                continue
            if t is not None and t.strip().startswith("-"):
                err(name, f"معیار پشتیبانی‌نشده {t.strip()}")
            if i + 1 >= len(args):
                err(name, "find(location,property,value)")
            criteria.append(
                ("prop", text_arg(name, args[i], "property"),
                 args[i + 1]))
            i += 2
        if root.cls.qualified_name == ROOT:
            pool = []
            for m in MODELS:
                pool.extend(descendants(it, m))
        else:
            pool = descendants(it, root)
        out = []
        for obj in pool:
            ok = True
            for crit in criteria:
                if crit[0] == "isa":
                    if obj.cls.qualified_name != crit[1]:
                        ok = False
                        break
                else:
                    _, prop, want = crit
                    got = elem_of(obj).get(prop)
                    want_t = text_of(want)
                    if want_t is not None:
                        if got != want_t.strip():
                            ok = False
                            break
                    else:
                        a = np.asarray(got, dtype=float) \
                            if not isinstance(
                                got, (str, CellArray,
                                      _mr.ClassObject)) \
                            else np.zeros((0, 0))
                        w = num_mat(name, want, prop)
                        if a.shape != w.shape or \
                                not np.allclose(a, w):
                            ok = False
                            break
            if ok:
                out.append(obj)
        return obj_array(out)

    # ---------- convert / exportAsStruct (D4/D8) ----------
    def do_convert(it, kind, obj):
        want, gives = (("StateTransitionTable", "Chart")
                       if kind == "convertToChart"
                       else ("Chart", "StateTransitionTable"))
        chart = as_chart(it, kind, obj)
        if elem_of(chart)["ChartType"] != want:
            err(kind, f"{kind} فقط روی {want} است")
        return rebuild_chart(it, chart, chart_type=gives)

    ROW_FIELDS = ["rowText", "depth", "rowType",
                  "isDefaultTransitionOwner", "isWhenState",
                  "hasHistory", "isExpanded",
                  "outlinedTransitionIdxs", "sfObjectInfo",
                  "aslInfo", "decompositionInfo"]

    def do_export_as_struct(it, obj):
        name = "exportAsStruct"
        chart = as_chart(it, name, obj)
        d = elem_of(chart)
        if d["ChartType"] != "StateTransitionTable":
            err(name, "exportAsStruct فقط روی جدول گذار حالت "
                      "است؛ نخست convertToSTT")
        st = d.get("States")
        if isinstance(st, (CellArray, StringArray)):
            names = [str(x) for row in st.data for x in row]
        else:
            names = []
        depths = np.asarray(d.get("Depths"), dtype=float).ravel()
        trans = np.asarray(d.get("Transitions"), dtype=float)
        ncols = trans.shape[1] if trans.ndim == 2 else 0
        empty = StructArray([], [[]])
        rows = []
        for i, sname in enumerate(names):
            depth = (float(depths[i]) if i < depths.size
                     else 1.0)
            # official example: rowText is a 1x3 cell
            # {stateText {ncols x 1 cell} {ncols x 1 cell}}
            cond = CellArray([[""] for _ in range(ncols)] or [[]])
            act = CellArray([[""] for _ in range(ncols)] or [[]])
            rows.append({
                "rowText": CellArray([[sname, cond, act]]),
                "depth": one(depth), "rowType": one(0),
                "isDefaultTransitionOwner": one(
                    1 if depth == 1 and i == 0 else 0),
                "isWhenState": one(0), "hasHistory": one(0),
                "isExpanded": one(1 if depth == 1 else 0),
                "outlinedTransitionIdxs":
                    np.zeros((1, max(ncols, 0))),
                "sfObjectInfo": empty, "aslInfo": empty,
                "decompositionInfo": empty})
        if not rows:
            return StructArray(ROW_FIELDS, [[]])
        return StructArray(ROW_FIELDS, [rows])

    def sf_method(it, obj, name, args, requested):
        qual = obj.cls.qualified_name
        if name == "getParent":
            if args:
                err(name, "getParent(object)")
            return do_get_parent(it, obj)
        if name == "getChildren":
            if args:
                err(name, "getChildren(object)")
            return do_get_children(it, obj)
        if name == "find":
            return do_find(it, obj, args)
        if name == "view":
            if args:
                err(name, "view(object)")
            no_output(it, name)
            return None
        if name == "convertToSTT":
            if qual != CHART or args:
                err(name, "convertToSTT روی Stateflow.Chart است")
            return do_convert(it, name, obj)
        if name == "convertToChart":
            if qual != STT or args:
                err(name, "convertToChart روی "
                          "Stateflow.StateTransitionTableChart "
                          "است")
            return do_convert(it, name, obj)
        if name == "exportAsStruct":
            if qual != STT or args:
                err(name, "exportAsStruct روی "
                          "Stateflow.StateTransitionTableChart "
                          "است")
            return do_export_as_struct(it, obj)
        if name == "copy":
            if qual != CLIP or len(args) != 1:
                err(name, "copy(clipboard,objArray)")
            objs = args[0]
            if isinstance(objs, _mr.ClassObject):
                items = [_mr.ClassObject(objs.cls, [[d]])
                         for d in objs.flat_column_major()]
            elif isinstance(objs, CellArray):
                items = [c for row in objs.data for c in row]
            else:
                items = [objs]
            elem_of(obj)["Contents"] = CellArray([items])
            no_output(it, name)
            return None
        err(name, f"کلاس {qual} متد {name} ندارد")

    # ---------- namespace functions (D5) ----------
    def do_export_to_version(it, a):
        name = "exportToVersion"
        if len(a) != 3:
            err(name, "Stateflow.exportToVersion(source,"
                      "file_name,version)")
        source = text_arg(name, a[0], "source")
        fname = text_arg(name, a[1], "file_name")
        version = text_arg(name, a[2], "version")
        if source == fname:
            err(name, "file_name نباید هم‌نام source باشد "
                      "(سند MathWorks)")
        mt = re.fullmatch(r"R(\d{4})([ab])", version)
        if not mt:
            err(name, "version صورت R2019a دارد و به "
                      "بزرگی حروف حساس است")
        if (int(mt.group(1)), mt.group(2)) < (2019, "a"):
            err(name, "فقط R2019a و پس از آن پذیرفته است")
        return struct({"Source": source, "FileName": fname,
                       "Version": version,
                       "SFClass": "exportedChart"})

    def do_export_as_class(it, a):
        name = "exportAsClass"
        if not 1 <= len(a) <= 2:
            err(name, "Stateflow.exportAsClass(source,"
                      "destination)")
        source = text_arg(name, a[0], "source")
        dest = (text_arg(name, a[1], "destination")
                if len(a) == 2 else "")
        base = re.split(r"[/\\]", source)[-1]
        base = re.sub(r"\.sfx$", "", base)
        return struct({"Source": source,
                       "ClassFile": base + ".m",
                       "Destination": dest,
                       "SFClass": "exportedClass"})

    def do_disable_instrumentation(it, a):
        name = "disableInstrumentation"
        if len(a) == 1:
            t = text_of(a[0])
            if t is None and not is_sf(a[0]) \
                    and not is_struct(a[0]):
                # documented: Stateflow.disableInstrumentation(
                # true/false) for the current instance
                x = num_mat(name, a[0], "disable").ravel()
                if x.size != 1 or x[0] not in (0.0, 1.0):
                    err(name, "disableInstrumentation(true/false)")
                INSTRUMENTATION[0] = not bool(x[0])
                no_output(it, name)
                return None
        if len(a) > 1:
            err(name, "disableInstrumentation(true/false)")
        chart = as_chart(it, name, a[0]) if a else \
            (MODELS[-1] if MODELS else make_chart(it))
        elem_of(chart)["Instrumentation"] = one(0)
        return chart

    NS_FUNCS = {
        "Stateflow.exportToVersion": do_export_to_version,
        "Stateflow.exportAsClass": do_export_as_class,
        "Stateflow.disableInstrumentation":
            do_disable_instrumentation,
    }

    # ---------- interpreter patches (D1/D4/D5) ----------
    if not getattr(_mr, "_SF669_PATCHED", False):
        _mr._SF669_PATCHED = True
        _orig_ensure = _mr.Interpreter._ensure_qualified
        _orig_construct = _mr.Interpreter.construct
        _orig_call_method = _mr.Interpreter.call_method
        _orig_call_qualified = _mr.Interpreter._call_qualified

        def _ensure_qualified(self, qualified):
            if qualified in SF_CLASSES:
                _sf_def(self, qualified)
                return True
            if qualified in NS_FUNCS:
                return True
            return _orig_ensure(self, qualified)

        def _construct(self, cls, args, requested=1):
            qual = cls.qualified_name
            if qual not in SF_CLASSES:
                return _orig_construct(self, cls, args, requested)
            if requested > 1:
                err(qual, f"سازندهٔ {qual} یک خروجی دارد")
            if qual in CHART_CLASSES:
                err(qual, f"{qual} مستقیم ساخته نمی‌شود؛ "
                          "sfnew بساز و با find(sfroot,...) "
                          "بیاب (سند MathWorks)")
            if qual == ROOT:
                err(qual, "Simulink.Root با sfroot گرفته می‌شود")
            if qual == CLIP:
                err(qual, "Stateflow.Clipboard با sfclipboard "
                          "گرفته می‌شود")
            if len(args) != 1:
                err(qual, f"{qual}(parent) یک parent می‌گیرد")
            parent = args[0]
            if is_struct(parent) and \
                    parent.data[0][0].get("SFClass") == "model":
                parent = as_chart(self, qual, parent)
            if not is_sf(parent) or \
                    parent.cls.qualified_name not in CTORS[qual]:
                err(qual, f"parent ‏{qual} یکی از "
                          + " و ".join(CTORS[qual]) + " است")
            obj = make_obj(self, qual, {
                "Name": "", "LabelString": "",
                "Path": elem_of(parent).get("Path", ""),
                "Decomposition": "OR"})
            if qual == "Stateflow.Transition":
                elem_of(obj)["Source"] = np.zeros((0, 0))
                elem_of(obj)["Destination"] = np.zeros((0, 0))
            if "Scope" in elem_of(obj):
                elem_of(obj)["Scope"] = ""
            add_child(parent, obj)
            return obj

        def _call_method(self, obj, name, args, requested=1,
                         internal=False):
            if is_sf(obj) and name in METHODS:
                if not internal:
                    self._check_handle_alive(
                        obj, f"متد {obj.cls.name}.{name}")
                return sf_method(self, obj, name, list(args),
                                 requested)
            return _orig_call_method(self, obj, name, args,
                                     requested, internal)

        def _call_qualified(self, qualified, args, requested=1):
            if qualified in NS_FUNCS:
                return NS_FUNCS[qualified](self, list(args))
            return _orig_call_qualified(self, qualified, args,
                                        requested)

        _mr.Interpreter._ensure_qualified = _ensure_qualified
        _mr.Interpreter.construct = _construct
        _mr.Interpreter.call_method = _call_method
        _mr.Interpreter._call_qualified = _call_qualified

    # ---------- openers (D2: no arguments, no output) ----------
    def make_opener(kind):
        def fn(it, a):
            if a:
                err(kind, f"{kind} آرگومان نمی‌گیرد "
                          "(سند MathWorks)")
            no_output(it, kind)
            return None
        return fn

    # ---------- sfnew / sfopen / sfclose / sfsave (D3) ----------
    def b_sfnew(it, a):
        name = "sfnew"
        chart_type, lang, machine = "Chart", None, "Classic"
        mname = "untitled"
        for v in a:
            t = text_arg(name, v, "آرگومان")
            low = t.lower()
            if low == "-c":
                lang = "C"
            elif low in ("-matlab", "-m"):
                lang = "MATLAB"
            elif low == "-mealy":
                machine = "Mealy"
            elif low == "-moore":
                machine = "Moore"
            elif low == "-stt":
                chart_type = "StateTransitionTable"
            elif low == "-tt":
                chart_type = "TruthTable"
            elif t.startswith("-"):
                err(name, f"پرچم ناشناخته {t}؛ یکی از ‎-MATLAB "
                          "و ‎-M و ‎-C و ‎-Mealy و ‎-Moore و "
                          "‎-STT و ‎-TT")
            else:
                mname = t
        return make_chart(it, mname, chart_type, lang, machine)

    def b_sfopen(it, a):
        if len(a) > 1:
            err("sfopen", "sfopen(model)")
        if not a:
            chart = MODELS[-1] if MODELS else make_chart(it)
        else:
            chart = as_chart(it, "sfopen", a[0])
        elem_of(chart)["IsOpen"] = one(1)
        return chart

    def b_sfclose(it, a):
        name = "sfclose"
        if len(a) > 1:
            err(name, "sfclose | sfclose all | sfclose chartName")
        if not a:
            chart = MODELS[-1] if MODELS else make_chart(it)
            elem_of(chart)["IsOpen"] = one(0)
            return chart
        t = text_of(a[0])
        if t is not None and t.strip() == "all":
            last = None
            for m in MODELS:
                elem_of(m)["IsOpen"] = one(0)
                last = m
            return last if last is not None else make_chart(
                it, is_open=0)
        chart = as_chart(it, name, a[0])
        elem_of(chart)["IsOpen"] = one(0)
        return chart

    def b_sfsave(it, a):
        name = "sfsave"
        if len(a) > 2:
            err(name, "sfsave | sfsave modelName | "
                      "sfsave modelName newModelName")
        if not a:
            chart = MODELS[-1] if MODELS else make_chart(it)
            elem_of(chart)["IsSaved"] = one(1)
            return chart
        if len(a) == 1:
            t = text_of(a[0])
            if t is not None and t.strip() == "defaults":
                return struct({"Name": "defaults",
                               "IsSaved": one(1),
                               "SFClass": "defaults"})
            chart = as_chart(it, name, a[0])
            elem_of(chart)["IsSaved"] = one(1)
            return chart
        new_name = text_arg(name, a[1], "newModelName")
        if text_of(a[0]) is not None or is_sf(a[0]) \
                or is_struct(a[0]):
            chart = as_chart(it, name, a[0])
        else:
            ids = num_mat(name, a[0], "machineId").ravel()
            if ids.size != 1 or ids[0] < 1 or \
                    ids[0] != round(ids[0]):
                err(name, "machineId صحیح مثبت است")
            chart = MODELS[-1] if MODELS else make_chart(it)
        elem_of(chart)["Name"] = new_name
        elem_of(chart)["IsSaved"] = one(1)
        return chart

    # ---------- sfprint (D8 formats) ----------
    FORMATS = ("default ps psc eps epsc tif tiff jpg png pdf "
               "svg meta bitmap").split()

    def b_sfprint(it, a):
        name = "sfprint"
        if len(a) > 4:
            err(name, "sfprint(source,format,destination,"
                      "wholeChart)")
        if not a:
            chart = MODELS[-1] if MODELS else make_chart(it)
            source = elem_of(chart)["Name"]
        elif isinstance(a[0], CellArray):
            parts = [text_arg(name, c, "source")
                     for row in a[0].data for c in row]
            source = parts[0] if parts else ""
        elif is_sf(a[0]) or is_struct(a[0]):
            source = elem_of(as_chart(it, name, a[0]))["Name"]
        else:
            source = text_arg(name, a[0], "source")
        fmt = (text_arg(name, a[1], "format").lower()
               if len(a) >= 2 else "ps")
        if fmt not in FORMATS:
            err(name, "format یکی از " + "/".join(FORMATS)
                + " است")
        output = (text_arg(name, a[2], "destination")
                  if len(a) >= 3 else "")
        entire = 1.0
        if len(a) >= 4:
            v = num_mat(name, a[3], "wholeChart").ravel()
            if v.size != 1 or v[0] not in (0.0, 1.0):
                err(name, "wholeChart منطقی است")
            entire = float(v[0])
        return struct({
            "Name": source, "Format": fmt,
            "OutputOption": output,
            "PrintEntireChart": one(entire),
            "SFClass": "printJob"})

    # ---------- sfpref (D6) ----------
    def pref_value(name, key, v):
        if key == "ActionLanguage":
            t = text_arg(name, v, key)
            if t not in ("MATLAB", "C"):
                err(name, "ActionLanguage یکی از MATLAB/C است")
            return t
        if key in ("EnableLabelAutoCorrectionForMAL",
                   "ShowTransitionLabelOwner"):
            x = num_mat(name, v, key).ravel()
            if x.size != 1 or x[0] not in (0.0, 1.0):
                err(name, f"{key} منطقی یا ۰/۱ است")
            return float(x[0])
        t = text_of(v)
        if t is None:
            err(name, f"{key} رشته است")
        return t

    def prefs_struct():
        return struct({
            "ActionLanguage": prefs["ActionLanguage"],
            "EnableLabelAutoCorrectionForMAL": one(
                prefs["EnableLabelAutoCorrectionForMAL"]),
            "PatternWizardCustomDir":
                prefs["PatternWizardCustomDir"],
            "ShowTransitionLabelOwner": one(
                prefs["ShowTransitionLabelOwner"])})

    def pref_out(key):
        v = prefs[key]
        return one(v) if isinstance(v, float) else v

    def b_sfpref(it, a):
        name = "sfpref"
        if not a:
            # documented: allSettings = sfpref
            return prefs_struct()
        if len(a) % 2:
            if len(a) == 1:
                key = text_arg(name, a[0], "preference")
                if key not in prefs:
                    err(name, f"ترجیح ناشناخته {key}")
                return pref_out(key)
            err(name, "sfpref(name,value,...) جفتی است")
        last = None
        for i in range(0, len(a), 2):
            key = text_arg(name, a[i], "preference")
            if key not in prefs:
                err(name, f"ترجیح ناشناخته {key}")
            prefs[key] = pref_value(name, key, a[i + 1])
            last = key
        # documented set form returns the setting
        return pref_out(last)

    # ---------- root / clipboard / selection ----------
    def b_sfroot(it, a):
        if a:
            err("sfroot", "sfroot() آرگومان نمی‌گیرد")
        return make_obj(it, ROOT, {"Name": "Simulink.Root"})

    def b_sfclipboard(it, a):
        if a:
            err("sfclipboard", "sfclipboard() آرگومان نمی‌گیرد")
        return make_obj(it, CLIP, {"Contents": CellArray([[]])})

    def b_sfgco(it, a):
        if a:
            err("sfgco", "sfgco() آرگومان نمی‌گیرد")
        # documented: empty matrix when nothing is selected
        return np.zeros((0, 0))

    def b_get_parent(it, a):
        if len(a) != 1:
            err("getParent", "parent = getParent(object)")
        return do_get_parent(it, a[0])

    def b_get_children(it, a):
        if len(a) != 1:
            err("getChildren", "children = getChildren(object)")
        return do_get_children(it, a[0])

    # ---------- registration ----------
    override("stateflow", make_opener("stateflow"),
             "بی‌آرگومان و بی‌خروجی است (D2).",
             example="stateflow(); s=1", arity=(0, 0))
    override("sflib", make_opener("sflib"),
             "بی‌آرگومان و بی‌خروجی است (D2).",
             example="sflib(); s=1", arity=(0, 0))
    override("sfnew", b_sfnew,
             "پرچم‌های ‎-M و ‎-Mealy و ‎-Moore و ‎-TT و شیء "
             "Stateflow.Chart و رجیستری مدل افزوده شد (D1/D3).",
             example="m=sfnew('-STT','myModel'); "
                     "s=strcmp(m.ChartType,"
                     "'StateTransitionTable')")
    override("sfopen", b_sfopen,
             "مدل رجیستری را باز می‌کند (D3).",
             example="m=sfopen('myModel'); s=m.IsOpen")
    override("sfclose", b_sfclose,
             "صورت‌های بی‌آرگومان و all و نام مستند است (D3).",
             example="m=sfclose('myModel'); s=m.IsOpen")
    override("sfsave", b_sfsave,
             "صورت نام و نام تازهٔ مستند افزوده شد (D3).",
             example="m=sfsave('myModel','myNewModel'); "
                     "s=m.IsSaved")
    override("sfprint", b_sfprint,
             "فرمت‌های svg و tiff و pdf مستند کنونی افزوده "
             "شد (D8).",
             example="j=sfprint('myModel','png'); "
                     "s=j.PrintEntireChart")
    override("sfpref", b_sfpref,
             "چهار ترجیح مستند و ساختار همهٔ ترجیح‌ها و "
             "بازگشت مقدار نشسته (D6).",
             example="sfpref('ActionLanguage','C'); "
                     "s=strcmp(sfpref('ActionLanguage'),'C'); "
                     "sfpref('ActionLanguage','MATLAB')")
    override("sfhelp", make_opener("sfhelp"),
             "بی‌آرگومان و بی‌خروجی است (D2).",
             example="sfhelp(); s=1", arity=(0, 0))
    override("sfdebugger", make_opener("sfdebugger"),
             "بی‌آرگومان و بی‌خروجی است (D2).",
             example="sfdebugger(); s=1", arity=(0, 0))
    override("sfexplr", make_opener("sfexplr"),
             "بی‌آرگومان و بی‌خروجی است (D2).",
             example="sfexplr(); s=1", arity=(0, 0))
    override("sfroot", b_sfroot,
             "شیء Simulink.Root برمی‌گرداند و find روی آن "
             "مدل‌های رجیستری را می‌یابد (D1/D3).",
             example="rt=sfroot(); "
                     "s=isa(rt,'Simulink.Root')")
    override("sfclipboard", b_sfclipboard,
             "شیء Stateflow.Clipboard برمی‌گرداند (D1).",
             example="cb=sfclipboard(); s=numel(cb.Contents)")
    override("sfgco", b_sfgco,
             "بی‌گزینش ماتریس تهی است.",
             example="o=sfgco(); s=isempty(o)")
    override("convertToChart",
             lambda it, a: do_convert(
                 it, "convertToChart", a[0])
             if len(a) == 1 else err(
                 "convertToChart", "convertToChart(table)"),
             "صورت شیئی table.convertToChart() نیز هست (D4).",
             example="m=convertToChart(sfnew('-STT','m')); "
                     "s=strcmp(m.ChartType,'Chart')")
    override("convertToSTT",
             lambda it, a: do_convert(it, "convertToSTT", a[0])
             if len(a) == 1 else err(
                 "convertToSTT", "convertToSTT(chart)"),
             "صورت شیئی chart.convertToSTT() نیز هست (D4).",
             example="m=convertToSTT(sfnew('m')); "
                     "s=strcmp(m.ChartType,"
                     "'StateTransitionTable')")
    override("exportAsStruct",
             lambda it, a: do_export_as_struct(it, a[0])
             if len(a) == 1 else err(
                 "exportAsStruct", "exportAsStruct(table)"),
             "rowText سلول تودرتوی مثال رسمی است و صورت "
             "شیئی نیز هست (D4/D8).",
             example="t=sfnew('-STT','m'); "
                     "t.States={'Normal'}; "
                     "st=exportAsStruct(t); s=st(1).depth")
    override("disableInstrumentation",
             do_disable_instrumentation,
             "صورت مستند Stateflow.disableInstrumentation"
             "(true/false) افزوده شد (D5).",
             example="m=disableInstrumentation('myModel'); "
                     "s=m.Instrumentation")
    override("exportToVersion", do_export_to_version,
             "صورت مستند Stateflow.exportToVersion نیز حل "
             "می‌شود (D5).",
             example="e=exportToVersion('chart','chart_19a',"
                     "'R2019a'); s=strcmp(e.Version,'R2019a')")
    override("exportAsClass", do_export_as_class,
             "صورت مستند Stateflow.exportAsClass نیز حل "
             "می‌شود (D5).",
             example="e=exportAsClass('chart.sfx'); "
                     "s=strcmp(e.ClassFile,'chart.m')")
    new_name("getParent", b_get_parent,
             "getParent(object)\nوالد شیء Stateflow را "
             "برمی‌گرداند.\n"
             "مثال: ch=sfnew('m669'); "
             "st=Stateflow.State(ch); "
             "s=isa(getParent(st),'Stateflow.Chart')",
             (1, 1))
    new_name("getChildren", b_get_children,
             "getChildren(object)\nفرزندان مستقیم شیء "
             "Stateflow را برمی‌گرداند.\n"
             "مثال: ch=sfnew('m669'); "
             "st=Stateflow.State(ch); "
             "s=numel(getChildren(ch))",
             (1, 1))
    return S
