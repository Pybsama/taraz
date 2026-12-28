"""گام ۶۷۰ — هستهٔ سیمولینک: ویرایش برنامه‌ای مدل (لاین ۲).

نامزدها سنجیده شدند: Wavelet فقط ۱ نام غایب داشت، Curve
Fitting پانزده، Global Optimization دو، Robotics سیزده و
Vehicle/UAV شش؛ هستهٔ سیمولینک ۴۱ نام غایب داشت و برداشته شد.
در آغاز لاین شمار builtinها ۵۲۶۴ بود و هر ۲۵ نام زیر پیش از
ساخت غایب راستی‌آزمایی شد؛ افزودهٔ این فایل دقیقاً ۲۵ است:
simulink و start_simulink و isSimulinkStarted و load_system و
open_system و save_system و bdclose و bdroot و gcs و gcb و
gcbh و getfullname و getSimulinkBlockHandle و find_system و
delete_block و delete_line و add_param و delete_param و
hilite_system و bdIsLoaded و bdIsDirty و bdIsLibrary و
bdIsSubsystem و addterms و replace_block. قراردادها از صفحهٔ
رسمی Programmatic Model Editing و صفحهٔ هر نام در MathWorks
خوانده شد: simulink صفحهٔ آغاز و start_simulink بی‌پنجره آغاز
می‌کند و isSimulinkStarted از R2020b هست؛ load_system مدل را
در حافظه می‌نشاند و handle برمی‌گرداند و bdIsLoaded آن را ۱
نشان می‌دهد؛ open_system مدل/کتابخانه/زیرسیستم/دیالوگ بلاک را
باز می‌کند و صورت loadonly معادل load_system است؛
save_system و save_system(sys) و save_system(sys,newSys) نام
فایل برمی‌گرداند و bdIsDirty پس از ذخیره ۰ است؛ bdclose و
bdclose(sys) و bdclose('all') بی‌ذخیره می‌بندد؛ bdroot مدل
سطح‌بالای سیستم جاری یا عناصر داده‌شده است و gcs مسیر سیستم
جاری و gcb مسیر بلاک جاری و gcbh handle آن است و بارگذاری
دوم مدل آن را سیستم جاری نمی‌کند؛ getfullname(handle) مسیر
بلاک/خط و getSimulinkBlockHandle(path) handle یا ‎-1 است؛
find_system و find_system(Model) و find_system(Model,Name=Value)
با Type و BlockType و Name و SearchDepth و FindAll و Regexp و
CaseSensitive جست‌وجو می‌کند و با handle ورودی یا FindAll=on
handle برمی‌گرداند؛ delete_block بلاک‌ها و delete_line(sys,
'src/port','dst/port') خط را حذف می‌کند؛ add_param(sys,
param=val) پارامتر مدل می‌افزاید و delete_param فقط همان را
حذف می‌کند؛ hilite_system برجسته می‌کند و 'none' برمی‌دارد؛
addterms برای درگاه‌های بی‌اتصال Terminator و Ground می‌نشاند؛
replace_block(sys,current,new,'noprompt') بلاک‌های هم‌نوع را
بی‌پرسش جایگزین می‌کند و مسیرهای جایگزین‌شده را برمی‌گرداند.
مدل‌ها همان رجیستری new_system/add_block گام ۶۶۵‌اند تا
find_system و delete_block روی مدل ساخته‌شده با آن‌ها کار
کنند (دسترسی از closure، D8). انحراف‌ها D1 تا D8 در
fuzz670-fa.md. ثبت با glob خودکار ext_*.py؛ mr.py دست نخورد و
هیچ نام موجودی override نمی‌شود.
"""
import re


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    CellArray = H["CellArray"]
    StructArray = H["StructArray"]
    StringArray = H["StringArray"]
    cat = "سیمولینک"

    # side state (current system/block, dirty, added params)
    STARTED = [False]
    CURRENT = []          # stack of model names, last = current
    CURBLOCK = {}         # model -> block name
    DIRTY = set()
    OPEN = set()
    ADDED = {}            # model -> set of add_param names
    HIGHLIGHT = {}        # path -> mode
    OWN_MODELS, OWN_HANDLES = {}, {}
    OWN_NEXT = [9000.0]

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def one(x):
        return np.array([[float(x)]])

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
        """List of strings for char/string/cell input, else None."""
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

    # ---------- shared model registry (step 665, D8) ----------
    def _closure(fn_name, key):
        try:
            import mr as _mr
            fn = _mr.BUILTINS.get(fn_name)
            if fn is None or not fn.__closure__:
                return None
            cells = dict(zip(fn.__code__.co_freevars,
                             [c.cell_contents
                              for c in fn.__closure__]))
            return cells.get(key)
        except Exception:
            return None

    def models():
        m = _closure("new_system", "MODELS")
        return m if isinstance(m, dict) else OWN_MODELS

    def handles():
        h = _closure("close_system", "HANDLES")
        return h if isinstance(h, dict) else OWN_HANDLES

    def new_handle(kind, model, block=None):
        fn = _closure("new_system", "new_handle")
        if callable(fn):
            return fn(kind, model, block)
        OWN_NEXT[0] += 1.0
        OWN_HANDLES[OWN_NEXT[0]] = (kind, model, block)
        return one(OWN_NEXT[0])

    def block_types():
        bt = _closure("add_block", "BLOCK_TYPES")
        return bt if isinstance(bt, dict) else {}

    def block_defaults():
        bd = _closure("add_block", "BLOCK_DEFAULTS")
        return bd if isinstance(bd, dict) else {}

    def handle_val(h):
        return float(np.asarray(h, dtype=float).ravel()[0])

    def started():
        return STARTED[0] or bool(models())

    def prune_current():
        ms = models()
        while CURRENT and CURRENT[-1] not in ms:
            CURRENT.pop()

    def current_model():
        prune_current()
        return CURRENT[-1] if CURRENT else None

    def set_current(mname):
        prune_current()
        if mname in CURRENT:
            CURRENT.remove(mname)
        CURRENT.append(mname)

    def resolve(name, v, want_model=False):
        """-> (model_dict, block_dict or None)"""
        ms = models()
        t = text_of(v)
        if t is not None:
            t = t.strip()
            if t in ms:
                return ms[t], None
            if "/" in t:
                mname, bname = t.split("/", 1)
                model = ms.get(mname)
                if model is not None and \
                        bname in model["blocks"]:
                    if want_model:
                        err(name, f"{t} بلاک است نه مدل")
                    return model, model["blocks"][bname]
            err(name, f"مدل یا بلاک {t} بارگذاری نشده است؛ "
                      "نخست new_system")
        a = num_mat(name, v, "هدف").ravel()
        if a.size == 1 and float(a[0]) in handles():
            _kind, model, block = handles()[float(a[0])]
            if want_model and block is not None:
                err(name, "هدف بلاک است نه مدل")
            return model, block
        err(name, "هدف نام مدل، مسیر بلاک یا handle است")

    def path_of(model, block=None):
        if block is None:
            return model["name"]
        return model["name"] + "/" + block["name"]

    def mark_dirty(model):
        DIRTY.add(model["name"])

    # ---------- start ----------
    def make_start(kind, title):
        def fn(it, a):
            if a:
                err(kind, f"{kind}() آرگومان نمی‌گیرد")
            STARTED[0] = True
            return struct({"Name": title, "Started": one(1),
                           "SLClass": kind})
        return fn

    def b_is_started(it, a):
        if a:
            err("isSimulinkStarted",
                "isSimulinkStarted() آرگومان نمی‌گیرد")
        return one(1 if started() else 0)

    # ---------- load / open / save / close ----------
    def b_load_system(it, a):
        name = "load_system"
        if len(a) != 1:
            err(name, "h = load_system(sys)")
        names = texts_of(a[0])
        if names is None:
            model, _b = resolve(name, a[0], want_model=True)
            names = [model["name"]]
        out = []
        for t in names:
            base = re.sub(r"\.(slx|mdl)$", "", t)
            if base not in models():
                err(name, f"مدل {t} یافت نشد؛ بارگذاری از "
                          "فایل در این گام نیست (D1)")
            model = models()[base]
            # documented: loading a second time does not make
            # it the current system again
            if base not in OPEN and base not in CURRENT:
                set_current(base)
            STARTED[0] = True
            out.append(handle_val(model["handle"]))
        return np.array([out]) if len(out) > 1 else one(out[0])

    OPEN_MODES = ("loadonly window tab mask force parameter "
                  "openfcn activechoice").split()

    def b_open_system(it, a):
        name = "open_system"
        if not 1 <= len(a) <= 3:
            err(name, "open_system(obj[,mode])")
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
            model, block = resolve(name, a[0])
            targets = [path_of(model, block)]
        last = ""
        for t in targets:
            model, block = resolve(name, t)
            STARTED[0] = True
            OPEN.add(model["name"])
            set_current(model["name"])
            if block is not None:
                CURBLOCK[model["name"]] = block["name"]
            last = path_of(model, block)
        return struct({"Name": last,
                       "Mode": modes[0] if modes else "",
                       "IsOpen": one(0 if "loadonly" in modes
                                     else 1),
                       "SLClass": "openSystem"})

    def b_save_system(it, a):
        name = "save_system"
        if len(a) > 2:
            err(name, "filename = save_system(sys[,newSys])")
        if not a:
            cur = current_model()
            if cur is None:
                err(name, "مدل جاری نیست")
            targets = [cur]
        else:
            targets = texts_of(a[0])
            if targets is None:
                model, _b = resolve(name, a[0], want_model=True)
                targets = [model["name"]]
        new_name = (text_arg(name, a[1], "newSys")
                    if len(a) == 2 else None)
        if new_name is not None and len(targets) != 1:
            err(name, "newSys فقط با یک مدل است")
        files = []
        for t in targets:
            model, _b = resolve(name, t, want_model=True)
            fname = new_name or model["name"]
            if not re.search(r"\.(slx|mdl|xml)$", fname):
                fname += ".slx"
            DIRTY.discard(model["name"])
            files.append(fname)
        if len(files) == 1:
            return files[0]
        return CellArray([[f] for f in files])

    def close_one(mname):
        ms, hs = models(), handles()
        model = ms.pop(mname, None)
        if model is None:
            return 0
        for h in [h for h, v in hs.items() if v[1] is model]:
            hs.pop(h, None)
        DIRTY.discard(mname)
        OPEN.discard(mname)
        CURBLOCK.pop(mname, None)
        ADDED.pop(mname, None)
        while mname in CURRENT:
            CURRENT.remove(mname)
        return 1

    def b_bdclose(it, a):
        name = "bdclose"
        if len(a) > 1:
            err(name, "bdclose | bdclose(sys) | bdclose('all')")
        if not a:
            cur = current_model()
            if cur is None:
                err(name, "مدل جاری نیست")
            return one(close_one(cur))
        targets = texts_of(a[0])
        if targets is None:
            model, _b = resolve(name, a[0], want_model=True)
            targets = [model["name"]]
        if targets == ["all"]:
            targets = list(models().keys())
        n = 0
        for t in targets:
            base = re.sub(r"\.(slx|mdl)$", "", t)
            if base not in models():
                err(name, f"مدل {t} بارگذاری نشده است")
            n += close_one(base)
        return one(n)

    # ---------- current system / block ----------
    def b_bdroot(it, a):
        name = "bdroot"
        if len(a) > 1:
            err(name, "model = bdroot | bdroot(elements)")
        if not a:
            cur = current_model()
            return cur if cur is not None else ""
        texts = texts_of(a[0])
        if texts is not None:
            roots = [t.split("/", 1)[0] for t in texts]
            for r in roots:
                if r not in models():
                    err(name, f"عنصر {r} بارگذاری نشده است")
            return roots[0] if len(roots) == 1 else \
                CellArray([[r] for r in roots])
        hs = num_mat(name, a[0], "elements").ravel()
        out = []
        for h in hs:
            if float(h) not in handles():
                err(name, f"handle {h} نیست")
            _k, model, _b = handles()[float(h)]
            out.append(handle_val(model["handle"]))
        return one(out[0]) if len(out) == 1 else \
            np.array([out])

    def b_gcs(it, a):
        if a:
            err("gcs", "sys = gcs")
        cur = current_model()
        return cur if cur is not None else ""

    def cur_block_path(sys_name=None):
        mname = sys_name or current_model()
        if mname is None or mname not in models():
            return "", None, None
        bname = CURBLOCK.get(mname)
        model = models()[mname]
        if bname is None or bname not in model["blocks"]:
            # documented fallback: last block loaded
            if model["order"]:
                bname = model["order"][-1]
            else:
                return "", model, None
        return mname + "/" + bname, model, \
            model["blocks"][bname]

    def b_gcb(it, a):
        name = "gcb"
        if len(a) > 1:
            err(name, "blockPath = gcb | gcb(sys)")
        sys_name = None
        if a:
            model, _b = resolve(name, a[0], want_model=True)
            sys_name = model["name"]
        return cur_block_path(sys_name)[0]

    def b_gcbh(it, a):
        name = "gcbh"
        if len(a) > 1:
            err(name, "handle = gcbh | gcbh(sys)")
        sys_name = None
        if a:
            model, _b = resolve(name, a[0], want_model=True)
            sys_name = model["name"]
        _p, _m, block = cur_block_path(sys_name)
        return one(handle_val(block["handle"])
                   if block is not None else -1)

    def b_getfullname(it, a):
        name = "getfullname"
        if len(a) != 1:
            err(name, "elemPath = getfullname(handle)")
        hs = num_mat(name, a[0], "handle").ravel()
        paths = []
        for h in hs:
            if float(h) not in handles():
                err(name, f"handle {h} نیست")
            kind, model, block = handles()[float(h)]
            if kind == "line":
                err(name, "مسیر خط از handle در این گام نیست "
                          "(D4)")
            paths.append(path_of(model, block))
        return paths[0] if len(paths) == 1 else \
            CellArray([[p] for p in paths])

    def b_block_handle(it, a):
        name = "getSimulinkBlockHandle"
        if not 1 <= len(a) <= 2:
            err(name, "handle = getSimulinkBlockHandle(path"
                      "[,true])")
        if len(a) == 2:
            v = num_mat(name, a[1], "loadFlag").ravel()
            if v.size != 1 or v[0] not in (0.0, 1.0):
                err(name, "loadFlag منطقی است")
        paths = texts_of(a[0])
        if paths is None:
            err(name, "path رشته یا سلول رشته است")
        out = []
        for p in paths:
            model = block = None
            if "/" in p:
                mname, bname = p.split("/", 1)
                model = models().get(mname)
                if model is not None:
                    block = model["blocks"].get(bname)
            out.append(handle_val(block["handle"])
                       if block is not None else -1.0)
        return one(out[0]) if len(out) == 1 else \
            np.array([out])

    # ---------- find_system ----------
    CONSTRAINTS = ("type blocktype name searchdepth findall "
                   "regexp casesensitive")
    UNSUPPORTED = ("searchundermasks searchinsidelibrarylinks "
                   "followlinks matchfilter lookundermasks "
                   "variants").split()

    def b_find_system(it, a):
        name = "find_system"
        args = list(a)
        sys_models, sys_is_handle = None, False
        if args:
            t = text_of(args[0])
            if t is not None and \
                    t.strip().lower() not in CONSTRAINTS.split() \
                    and t.strip().lower() not in UNSUPPORTED:
                model, block = resolve(name, args[0])
                sys_models = [model]
                args = args[1:]
            elif t is None and not isinstance(
                    args[0], (CellArray, StringArray)):
                model, _b = resolve(name, args[0],
                                    want_model=True)
                sys_models = [model]
                sys_is_handle = True
                args = args[1:]
        if sys_models is None:
            sys_models = list(models().values())
        if len(args) % 2:
            err(name, "find_system(Model,Name,Value,...) جفتی "
                      "است")
        crit = {}
        for i in range(0, len(args), 2):
            key = text_arg(name, args[i], "Name")
            if key.lower() in UNSUPPORTED:
                err(name, f"قید {key} در این گام نیست (D5)")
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
        depth = None
        if "searchdepth" in crit:
            v = num_mat(name, crit["searchdepth"],
                        "SearchDepth").ravel()
            if v.size != 1 or v[0] < 0 or v[0] != round(v[0]):
                err(name, "SearchDepth صحیح نامنفی است")
            depth = int(v[0])
        param_crit = {k: text_arg(name, v, k)
                      for k, v in crit.items()
                      if k not in CONSTRAINTS.split()}
        flags = 0 if case == "on" else re.IGNORECASE

        def name_ok(bname):
            if name_pat is None:
                return True
            if regexp == "on":
                return re.search(name_pat, bname, flags) \
                    is not None
            return (bname == name_pat if case == "on"
                    else bname.lower() == name_pat.lower())

        paths, hs_out = [], []
        for model in sys_models:
            if typ in (None, "block_diagram") and \
                    block_type is None and not param_crit and \
                    name_ok(model["name"]):
                paths.append(model["name"])
                hs_out.append(handle_val(model["handle"]))
            if typ in ("block_diagram", "port", "annotation"):
                continue
            if depth == 0:
                continue
            if typ in (None, "block"):
                for bname in model["order"]:
                    block = model["blocks"][bname]
                    if block_type is not None and \
                            block["type"] != block_type:
                        continue
                    if not name_ok(bname):
                        continue
                    if any(block["params"].get(k) != v
                           for k, v in param_crit.items()):
                        continue
                    paths.append(path_of(model, block))
                    hs_out.append(handle_val(block["handle"]))
            if typ == "line" and find_all == "on":
                for h, (kind, m2, _b) in handles().items():
                    if kind == "line" and m2 is model:
                        hs_out.append(float(h))
                        paths.append(model["name"])
        if sys_is_handle or find_all == "on":
            return np.array(hs_out, dtype=float).reshape(-1, 1) \
                if hs_out else np.zeros((0, 0))
        return CellArray([[p] for p in paths]) if paths \
            else CellArray([[]])

    # ---------- delete block / line ----------
    def delete_block_one(model, block):
        bname = block["name"]
        model["blocks"].pop(bname, None)
        if bname in model["order"]:
            model["order"].remove(bname)
        model["lines"] = [
            ln for ln in model["lines"]
            if ln[0][0] != bname and ln[1][0] != bname]
        hs = handles()
        for h in [h for h, v in hs.items()
                  if v[1] is model and v[2] is block]:
            hs.pop(h, None)
        if CURBLOCK.get(model["name"]) == bname:
            CURBLOCK.pop(model["name"], None)
        mark_dirty(model)

    def b_delete_block(it, a):
        name = "delete_block"
        if len(a) != 1:
            err(name, "delete_block(blockArg)")
        targets = texts_of(a[0])
        n = 0
        if targets is not None:
            for t in targets:
                model, block = resolve(name, t)
                if block is None:
                    err(name, f"{t} بلاک نیست")
                delete_block_one(model, block)
                n += 1
            return one(n)
        for h in num_mat(name, a[0], "blockArg").ravel():
            if float(h) not in handles():
                err(name, f"handle {h} نیست")
            _k, model, block = handles()[float(h)]
            if block is None:
                err(name, "handle بلاک نیست")
            delete_block_one(model, block)
            n += 1
        return one(n)

    def port_of(name, model, v, what):
        t = text_arg(name, v, what)
        bname, sep, p = t.rpartition("/")
        if not sep or bname not in model["blocks"] or \
                not p.isdigit() or int(p) < 1:
            err(name, f"{what} صورت block/port است")
        return bname, int(p)

    def b_delete_line(it, a):
        name = "delete_line"
        if len(a) == 1:
            hs = num_mat(name, a[0], "lineHandle").ravel()
            n = 0
            for h in hs:
                if float(h) not in handles() or \
                        handles()[float(h)][0] != "line":
                    err(name, f"handle خط {h} نیست")
                _k, model, _b = handles().pop(float(h))
                if model["lines"]:
                    model["lines"].pop(0)
                mark_dirty(model)
                n += 1
            return one(n)
        if len(a) != 3:
            err(name, "delete_line(sys,'src/port','dst/port')")
        model, _b = resolve(name, a[0], want_model=True)
        src = port_of(name, model, a[1], "مبدأ")
        dst = port_of(name, model, a[2], "مقصد")
        if (src, dst) not in model["lines"]:
            err(name, "چنین خطی نیست")
        model["lines"].remove((src, dst))
        hs = handles()
        for h, (kind, m2, _bb) in list(hs.items()):
            if kind == "line" and m2 is model:
                hs.pop(h, None)
                break
        mark_dirty(model)
        return one(1)

    # ---------- add / delete param ----------
    def param_text(name, v):
        t = text_of(v)
        if t is not None:
            return t
        arr = num_mat(name, v, "مقدار پارامتر").ravel()
        if arr.size == 1:
            x = arr[0]
            return "Inf" if np.isinf(x) else repr(float(x))
        return "[" + " ".join(repr(float(x)) for x in arr) + "]"

    def b_add_param(it, a):
        name = "add_param"
        if len(a) < 3 or len(a) % 2 == 0:
            err(name, "add_param(sys,param=val,...)")
        model, _b = resolve(name, a[0], want_model=True)
        added = ADDED.setdefault(model["name"], set())
        n = 0
        for i in range(1, len(a), 2):
            param = text_arg(name, a[i], "param")
            if not re.fullmatch(r"[A-Za-z]\w*", param):
                err(name, f"نام پارامتر {param} شناسه نیست")
            if param in model["params"]:
                err(name, f"پارامتر {param} از پیش هست")
            model["params"][param] = param_text(name, a[i + 1])
            added.add(param)
            n += 1
        mark_dirty(model)
        return one(n)

    def b_delete_param(it, a):
        name = "delete_param"
        if len(a) < 2:
            err(name, "delete_param(sys,param,...)")
        model, _b = resolve(name, a[0], want_model=True)
        added = ADDED.setdefault(model["name"], set())
        n = 0
        for v in a[1:]:
            param = text_arg(name, v, "param")
            if param not in added:
                err(name, f"پارامتر {param} با add_param "
                          "افزوده نشده است")
            model["params"].pop(param, None)
            added.discard(param)
            n += 1
        mark_dirty(model)
        return one(n)

    # ---------- hilite ----------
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
                model, block = resolve(name, t)
                paths.append(path_of(model, block))
                if block is not None:
                    CURBLOCK[model["name"]] = block["name"]
                    set_current(model["name"])
        else:
            for h in num_mat(name, a[0], "obj").ravel():
                if float(h) not in handles():
                    err(name, f"handle {h} نیست")
                kind, model, block = handles()[float(h)]
                paths.append(path_of(model, block)
                             if kind != "line"
                             else model["name"])
                if block is not None:
                    CURBLOCK[model["name"]] = block["name"]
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

    # ---------- bdIs* ----------
    def bd_is(name, a, pred):
        if len(a) != 1:
            err(name, f"{name}(sys)")
        targets = texts_of(a[0])
        if targets is None:
            model, _b = resolve(name, a[0], want_model=True)
            targets = [model["name"]]
        out = [1.0 if pred(t) else 0.0 for t in targets]
        return one(out[0]) if len(out) == 1 else np.array([out])

    def b_bd_is_loaded(it, a):
        return bd_is("bdIsLoaded", a,
                     lambda t: re.sub(r"\.(slx|mdl)$", "", t)
                     in models())

    def b_bd_is_dirty(it, a):
        def pred(t):
            base = re.sub(r"\.(slx|mdl)$", "", t)
            if base not in models():
                err("bdIsDirty",
                    f"مدل {t} بارگذاری نشده است")
            return base in DIRTY
        return bd_is("bdIsDirty", a, pred)

    def b_bd_is_library(it, a):
        # no library creation path yet (D4): always 0 for
        # loaded models, error for unloaded names
        def pred(t):
            base = re.sub(r"\.(slx|mdl)$", "", t)
            if base not in models():
                err("bdIsLibrary",
                    f"مدل {t} بارگذاری نشده است")
            return False
        return bd_is("bdIsLibrary", a, pred)

    def b_bd_is_subsystem(it, a):
        def pred(t):
            base = re.sub(r"\.(slx|mdl)$", "", t)
            if base not in models():
                err("bdIsSubsystem",
                    f"مدل {t} بارگذاری نشده است")
            return False
        return bd_is("bdIsSubsystem", a, pred)

    # ---------- addterms ----------
    NO_IN = {"EntityGenerator", "Ground"}
    NO_OUT = {"EntityTerminator", "Terminator"}

    def b_addterms(it, a):
        name = "addterms"
        if len(a) != 1:
            err(name, "addterms(sys)")
        model, _b = resolve(name, a[0], want_model=True)
        srcs = {ln[0][0] for ln in model["lines"]}
        dsts = {ln[1][0] for ln in model["lines"]}
        added = 0
        for bname in list(model["order"]):
            block = model["blocks"][bname]
            jobs = []
            if block["type"] not in NO_OUT and \
                    bname not in srcs:
                jobs.append(("Terminator", True))
            if block["type"] not in NO_IN and \
                    bname not in dsts:
                jobs.append(("Ground", False))
            for typ, is_out in jobs:
                tname, k = typ, 0
                while tname in model["blocks"]:
                    k += 1
                    tname = f"{typ}{k}"
                tblock = {"name": tname, "type": typ,
                          "params": {}}
                model["blocks"][tname] = tblock
                model["order"].append(tname)
                tblock["handle"] = new_handle("block", model,
                                              tblock)
                if is_out:
                    model["lines"].append(
                        ((bname, 1), (tname, 1)))
                else:
                    model["lines"].append(
                        ((tname, 1), (bname, 1)))
                added += 1
        if added:
            mark_dirty(model)
        return one(added)

    # ---------- replace_block ----------
    def b_replace_block(it, a):
        name = "replace_block"
        if len(a) < 3:
            err(name, "replace_block(sys,current,new,"
                      "'noprompt')")
        model, _b = resolve(name, a[0], want_model=True)
        rest = [text_arg(name, v, "آرگومان") for v in a[1:]]
        if not rest or rest[-1].lower() != "noprompt":
            err(name, "بی 'noprompt' دیالوگ انتخاب می‌خواهد "
                      "و در این گام نیست (D7)")
        rest = rest[:-1]
        if len(rest) != 2:
            err(name, "replace_block(sys,current,new,"
                      "'noprompt')")
        current, new = rest
        types, defaults = block_types(), block_defaults()
        new_type = None
        cand = new.rsplit("/", 1)[-1]
        if cand in types:
            new_type = types[cand]
        elif cand in types.values() or \
                cand in ("Terminator", "Ground"):
            new_type = cand
        if new_type is None:
            err(name, f"بلاک جایگزین {new} در این گام ساخته "
                      "نشده است (D7)")
        replaced = []
        for bname in model["order"]:
            block = model["blocks"][bname]
            if block["type"] == current:
                block["type"] = new_type
                block["params"] = dict(
                    defaults.get(new_type, {}))
                replaced.append(path_of(model, block))
        if replaced:
            mark_dirty(model)
        return CellArray([[p] for p in replaced]) \
            if replaced else CellArray([[]])

    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("simulink", make_start("simulink", "Simulink"),
        "simulink\nصفحهٔ آغاز سیمولینک را باز می‌کند (اینجا "
        "ساختار توصیفی برمی‌گردد، D2).\n"
        "مثال: simulink(); s=isSimulinkStarted()", (0, 1))
    reg("start_simulink",
        make_start("start_simulink", "Simulink"),
        "start_simulink\nسیمولینک را بی‌پنجره آغاز می‌کند.\n"
        "مثال: start_simulink(); s=isSimulinkStarted()",
        (0, 1))
    reg("isSimulinkStarted", b_is_started,
        "tf = isSimulinkStarted\nآیا سیمولینک آغاز شده است.\n"
        "مثال: start_simulink(); s=isSimulinkStarted()",
        (0, 1))
    reg("load_system", b_load_system,
        "h = load_system(sys)\nمدل را در حافظه می‌نشاند و "
        "handle برمی‌گرداند.\n"
        "مثال: new_system('m670load'); "
        "h=load_system('m670load'); "
        "s=bdIsLoaded('m670load'); bdclose('m670load')",
        (1, 1))
    reg("open_system", b_open_system,
        "open_system(obj[,mode])\nمدل یا بلاک را باز می‌کند؛ "
        "mode از loadonly/window/tab/mask/force/parameter/"
        "OpenFcn است.\n"
        "مثال: new_system('m670open'); "
        "open_system('m670open'); "
        "s=strcmp(gcs(),'m670open'); bdclose('m670open')",
        (-1, 1))
    reg("save_system", b_save_system,
        "filename = save_system(sys[,newSys])\nمدل را ذخیره "
        "می‌کند و نام فایل برمی‌گرداند (فایلی نوشته نمی‌شود، "
        "D3).\n"
        "مثال: new_system('m670save'); "
        "f=save_system('m670save'); "
        "s=strcmp(f,'m670save.slx'); bdclose('m670save')",
        (-1, 1))
    reg("bdclose", b_bdclose,
        "bdclose | bdclose(sys) | bdclose('all')\nمدل را "
        "بی‌ذخیره می‌بندد.\n"
        "مثال: new_system('m670close'); "
        "bdclose('m670close'); s=bdIsLoaded('m670close')",
        (-1, 1))
    reg("bdroot", b_bdroot,
        "model = bdroot | bdroot(elements)\nمدل سطح‌بالای "
        "سیستم جاری یا عناصر داده‌شده.\n"
        "مثال: new_system('m670root'); "
        "s=strcmp(bdroot('m670root'),'m670root'); "
        "bdclose('m670root')", (-1, 1))
    reg("gcs", b_gcs,
        "sys = gcs\nمسیر سیستم جاری.\n"
        "مثال: new_system('m670gcs'); load_system('m670gcs'); "
        "s=strcmp(gcs(),'m670gcs'); bdclose('m670gcs')",
        (0, 1))
    reg("gcb", b_gcb,
        "blockPath = gcb | gcb(sys)\nمسیر بلاک جاری.\n"
        "مثال: new_system('m670gcb'); "
        "add_block('sldelib/Queue','m670gcb/q'); "
        "open_system('m670gcb/q'); "
        "s=strcmp(gcb(),'m670gcb/q'); bdclose('m670gcb')",
        (-1, 1))
    reg("gcbh", b_gcbh,
        "handle = gcbh | gcbh(sys)\nhandle بلاک جاری.\n"
        "مثال: new_system('m670gcbh'); "
        "add_block('sldelib/Queue','m670gcbh/q'); "
        "open_system('m670gcbh/q'); s=gcbh()>0; "
        "bdclose('m670gcbh')", (-1, 1))
    reg("getfullname", b_getfullname,
        "elemPath = getfullname(handle)\nمسیر بلاک از handle.\n"
        "مثال: new_system('m670full'); "
        "h=add_block('sldelib/Queue','m670full/q'); "
        "s=strcmp(getfullname(h),'m670full/q'); "
        "bdclose('m670full')", (1, 1))
    reg("getSimulinkBlockHandle", b_block_handle,
        "handle = getSimulinkBlockHandle(path[,true])\n"
        "handle بلاک از مسیر؛ نیافت ‎-1 است.\n"
        "مثال: new_system('m670hdl'); "
        "add_block('sldelib/Queue','m670hdl/q'); "
        "s=getSimulinkBlockHandle('m670hdl/q')>0; "
        "bdclose('m670hdl')", (-1, 1))
    reg("find_system", b_find_system,
        "Objects = find_system(Model,Name,Value,...)\nمدل و "
        "بلاک‌ها را با Type و BlockType و Name و SearchDepth "
        "و FindAll می‌یابد.\n"
        "مثال: new_system('m670find'); "
        "add_block('sldelib/Queue','m670find/q'); "
        "p=find_system('m670find','Type','block'); "
        "s=numel(p); bdclose('m670find')", (-1, 1))
    reg("delete_block", b_delete_block,
        "delete_block(blockArg)\nبلاک‌های داده‌شده را حذف "
        "می‌کند.\n"
        "مثال: new_system('m670delb'); "
        "add_block('sldelib/Queue','m670delb/q'); "
        "delete_block('m670delb/q'); "
        "s=numel(find_system('m670delb','Type','block')); "
        "bdclose('m670delb')", (1, 1))
    reg("delete_line", b_delete_line,
        "delete_line(sys,'src/port','dst/port')\nخط میان دو "
        "درگاه را حذف می‌کند.\n"
        "مثال: new_system('m670dell'); "
        "add_block('sldelib/Queue','m670dell/a'); "
        "add_block('sldelib/Queue','m670dell/b'); "
        "add_line('m670dell','a/1','b/1'); "
        "s=delete_line('m670dell','a/1','b/1'); "
        "bdclose('m670dell')", (-1, 1))
    reg("add_param", b_add_param,
        "add_param(sys,param=val,...)\nپارامتر تازه به مدل "
        "می‌افزاید.\n"
        "مثال: new_system('m670addp'); "
        "add_param('m670addp','MyParam','7'); "
        "s=strcmp(get_param('m670addp','MyParam'),'7'); "
        "bdclose('m670addp')", (-1, 1))
    reg("delete_param", b_delete_param,
        "delete_param(sys,param,...)\nپارامتر افزوده‌شده با "
        "add_param را حذف می‌کند.\n"
        "مثال: new_system('m670delp'); "
        "add_param('m670delp','MyParam','7'); "
        "s=delete_param('m670delp','MyParam'); "
        "bdclose('m670delp')", (-1, 1))
    reg("hilite_system", b_hilite_system,
        "hilite_system(obj[,'none'])\nبلاک یا خط را برجسته "
        "می‌کند؛ 'none' برجستگی را برمی‌دارد.\n"
        "مثال: new_system('m670hil'); "
        "add_block('sldelib/Queue','m670hil/q'); "
        "h=hilite_system('m670hil/q'); s=h.Count; "
        "bdclose('m670hil')", (-1, 1))
    reg("bdIsLoaded", b_bd_is_loaded,
        "tf = bdIsLoaded(sys)\nآیا مدل بارگذاری شده است.\n"
        "مثال: new_system('m670loaded'); "
        "s=bdIsLoaded('m670loaded'); bdclose('m670loaded')",
        (1, 1))
    reg("bdIsDirty", b_bd_is_dirty,
        "tf = bdIsDirty(sys)\nآیا مدل تغییر ذخیره‌نشده دارد.\n"
        "مثال: new_system('m670dirty'); "
        "add_param('m670dirty','P','1'); "
        "s=bdIsDirty('m670dirty'); bdclose('m670dirty')",
        (1, 1))
    reg("bdIsLibrary", b_bd_is_library,
        "tf = bdIsLibrary(sys)\nآیا مدل کتابخانه است.\n"
        "مثال: new_system('m670lib'); "
        "s=bdIsLibrary('m670lib'); bdclose('m670lib')",
        (1, 1))
    reg("bdIsSubsystem", b_bd_is_subsystem,
        "tf = bdIsSubsystem(sys)\nآیا مدل زیرسیستم است.\n"
        "مثال: new_system('m670sub'); "
        "s=bdIsSubsystem('m670sub'); bdclose('m670sub')",
        (1, 1))
    reg("addterms", b_addterms,
        "addterms(sys)\nبرای درگاه‌های بی‌اتصال Terminator و "
        "Ground می‌نشاند.\n"
        "مثال: new_system('m670terms'); "
        "add_block('sldelib/Queue','m670terms/q'); "
        "s=addterms('m670terms'); bdclose('m670terms')",
        (1, 1))
    reg("replace_block", b_replace_block,
        "replBlks = replace_block(sys,current,new,'noprompt')"
        "\nبلاک‌های هم‌نوع را بی‌پرسش جایگزین می‌کند.\n"
        "مثال: new_system('m670repl'); "
        "add_block('sldelib/Queue','m670repl/q'); "
        "r=replace_block('m670repl','Queue','EntityServer',"
        "'noprompt'); s=numel(r); bdclose('m670repl')",
        (-1, 1))
    return S
