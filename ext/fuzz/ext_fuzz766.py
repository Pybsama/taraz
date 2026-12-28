"""گام ۷۶۶ — هستهٔ GUIDE و دیالوگ‌های رابط کاربری متلب (لاین ۲).

نامزدهای دستور سنجیده شدند: MATLAB Report Generator هفت
نام سادهٔ مستند غایب داشت و Simulink Real-Time یازده و
MATLAB Web App Server چهار و GPU Coder دو و Simulink Test
سه و Requirements Toolbox سه و System Composer دو و
Mixed-Signal Blockset دو؛ API اصلی آن‌ها نقطه‌دار است
(mlreportgen.* و sltest.* و slreq.* و systemcomposer.* و
coder.gpu.*) و هر هشت گروه به کمتر از بیست نام رد شدند.
Database و Text Analytics و Audio و Sensor Fusion و
Navigation و UAV و Robotics و Automated Driving و Lidar و
Radar و Phased Array و Antenna و SerDes و Parallel
Computing و Fixed-Point و HDL Coder در فازهای پیشین بسته
بودند. GUIDE و دیالوگ‌های UI که گام ۷۶۲ واجد شرایط و
برای بعد گذاشته بود برگزیده شد: ۳۲ نام سادهٔ مستند غایب
پیش از ساخت در برابر mr.BUILTINS راستی‌آزمایی شد (جمع کل
هنگام بررسی ۶۱۴۹ بود و با لاین‌های موازی در حرکت است؛
افزودهٔ این فایل دقیقاً ۳۲ است). قراردادها از صفحه‌های
رسمی MathWorks خوانده شد: msgbox و errordlg و warndlg و
helpdlg با عنوان‌های پیش‌فرض، questdlg با دکمهٔ پیش‌فرض،
inputdlg با پاسخ پیش‌فرض، listdlg با ListString و
InitialValue و SelectionMode، uigetfile و uiputfile با
فیلتر و نام پیش‌فرض و خروجی سه‌تایی، uigetdir و uigetpref
و uigetcolor و uisetcolor و uisetfont، guide و guidata و
guihandles، uicontrol با Style پیش‌فرض pushbutton و
uipanel و uibuttongroup و uimenu و uicontextmenu و
uitoolbar و uipushtool و uitoggletool و uisplittool و
dialog و uistack و waitbar و uialert و uiconfirm با
Options و DefaultOption و uiprogressdlg با Value.
پنجرهٔ واقعی نیست: هیچ دیالوگ و فایل‌دیالوگ و رندر و
کاربری در کار نیست؛ هستهٔ تحلیلی درحافظه است (ساختار
ویژگی‌ها، انتخاب پیش‌فرض مستند، تجزیهٔ فیلتر و نام فایل،
برش کسر waitbar و نرمال‌سازی Value کنترل، جایگشت
uistack) و این مرز در D1 تا D8 ثبت است و هیچ عددی ساخته
نشد. سیم‌کشی با glob خودکار ext_*.py در mr.py است؛
mr.py دست نخورد و وابستگی تازه‌ای افزوده نشد.
"""

import math
import re


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "GUIDEDialogs"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def sc(x):
        return np.array([[float(x)]])

    def struct(d):
        return StructArray(list(d), [[d]])

    def row(v):
        return np.asarray(v, dtype=float).reshape(1, -1)

    def scalar(name, v, what="مقدار"):
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} عددی لازم است")
        if a.size != 1 or not np.isfinite(a.ravel()[0]):
            err(name, f"{what} اسکالر متناهی باشد")
        return float(a.ravel()[0])

    def vec(name, v, what="بردار"):
        try:
            a = np.asarray(as_array(v), dtype=float).ravel()
        except Exception:
            err(name, f"{what} عددی لازم است")
        if a.size == 0 or not np.all(np.isfinite(a)):
            err(name, f"{what} متناهی و ناتهی باشد")
        return a

    def text(name, v, what="متن", allow_empty=False):
        t = text_of(v)
        if t is None or (not t and not allow_empty):
            err(name, f"{what} متن لازم است")
        return t

    def pairs(name, a):
        if len(a) % 2:
            err(name, "جفت نام-مقدار لازم است")
        out = {}
        for i in range(0, len(a), 2):
            k = text_of(a[i])
            if k is None:
                err(name, "جفت نام-مقدار لازم است")
            out[k] = a[i + 1]
        return out

    def cell_texts(v):
        if isinstance(v, CellArray):
            out = []
            for c in v.flat_column_major():
                t = text_of(c)
                if t is None:
                    return None
                out.append(t)
            return out
        t = text_of(v)
        return [t] if t is not None else None

    def cell_of(texts):
        return CellArray([[t for t in texts]])

    def is_struct(v):
        return isinstance(v, StructArray) and v.size == 1

    def fields_of(name, v):
        if not is_struct(v):
            err(name, "ساختار لازم است")
        return v.data[0][0]

    def clamp01(x):
        return min(1.0, max(0.0, float(x)))

    # ---------- message dialogs ----------
    def message_dialog(kind, default_title, icon):
        def fn(it, a):
            if not a:
                err(kind, "message لازم است")
            msg = text(kind, a[0], "message", allow_empty=True)
            title, ic, mode = default_title, icon, "nonmodal"
            rest = list(a[1:])
            if rest and text_of(rest[0]) is not None and \
                    text_of(rest[0]) not in ("modal",
                                            "nonmodal",
                                            "replace"):
                title = text(kind, rest.pop(0), "title",
                             allow_empty=True)
            if kind == "msgbox" and rest and \
                    text_of(rest[0]) in ("none", "error",
                                         "help", "warn",
                                         "custom"):
                ic = text(kind, rest.pop(0), "icon")
            if rest:
                mode = text(kind, rest.pop(0), "createmode")
                if mode not in ("modal", "nonmodal",
                                "replace"):
                    err(kind, f"createmode ناشناخته: {mode}")
            if rest:
                err(kind, "ورودی اضافه")
            return struct({
                "Type": kind, "Message": msg,
                "Title": title, "Icon": ic,
                "CreateMode": mode,
                "Modal": sc(1 if mode == "modal" else 0),
                "NumButtons": sc(1),
                "Buttons": cell_of(["OK"]),
                "MessageLength": sc(len(msg)),
                "TitleLength": sc(len(title)),
                "Order": row([1]), "Index": sc(1)})
        return fn

    def questdlg(it, a):
        if not a:
            err("questdlg", "quest لازم است")
        quest = text("questdlg", a[0], "quest",
                     allow_empty=True)
        title, buttons, default = "", ["Yes", "No", "Cancel"], \
            "Yes"
        rest = list(a[1:])
        if rest:
            title = text("questdlg", rest.pop(0), "title",
                         allow_empty=True)
        if len(rest) == 1:
            default = text("questdlg", rest[0], "default")
        elif len(rest) >= 2:
            buttons = [text("questdlg", x, "button")
                       for x in rest[:-1]]
            default = text("questdlg", rest[-1], "default")
            if not 2 <= len(buttons) <= 3:
                err("questdlg", "دو یا سه دکمه لازم است")
        if default not in buttons:
            err("questdlg", "default باید یکی از دکمه‌ها باشد")
        return default

    def inputdlg(it, a):
        if not a:
            err("inputdlg", "prompt لازم است")
        prompts = cell_texts(a[0])
        if not prompts:
            err("inputdlg", "prompt متن یا سلول متن باشد")
        title, defaults = "", [""] * len(prompts)
        rest = list(a[1:])
        if rest:
            title = text("inputdlg", rest.pop(0), "title",
                         allow_empty=True)
        if rest:
            nl = rest.pop(0)
            try:
                nlv = np.asarray(as_array(nl), dtype=float)
            except Exception:
                err("inputdlg", "numlines عددی باشد")
            if nlv.size not in (1, len(prompts)) or \
                    np.any(nlv < 1):
                err("inputdlg", "numlines نامعتبر است")
        if rest:
            defaults = cell_texts(rest.pop(0))
            if defaults is None or \
                    len(defaults) != len(prompts):
                err("inputdlg",
                    "defaultanswer هم‌شمار prompt باشد")
        if rest:
            pairs("inputdlg", rest)  # options struct-ish
        return cell_of(defaults)

    def listdlg(it, a):
        opts = pairs("listdlg", list(a))
        allowed = {"ListString", "SelectionMode",
                   "InitialValue", "ListSize", "Name",
                   "PromptString", "OKString",
                   "CancelString"}
        for k in opts:
            if k not in allowed:
                err("listdlg", f"گزینهٔ ناشناخته: {k}")
        if "ListString" not in opts:
            err("listdlg", "ListString لازم است")
        items = cell_texts(opts["ListString"])
        if not items:
            err("listdlg", "ListString سلول متن باشد")
        mode = text("listdlg", opts.get("SelectionMode",
                                        "single"),
                    "SelectionMode")
        if mode not in ("single", "multiple"):
            err("listdlg", f"SelectionMode ناشناخته: {mode}")
        sel = [1.0]
        if "InitialValue" in opts:
            sel = list(vec("listdlg", opts["InitialValue"],
                           "InitialValue"))
        if mode == "single" and len(sel) != 1:
            err("listdlg",
                "در حالت single یک انتخاب لازم است")
        for s in sel:
            if s != int(s) or not 1 <= s <= len(items):
                err("listdlg", "InitialValue بیرون بازه است")
        size = [160.0, 300.0]
        if "ListSize" in opts:
            size = list(vec("listdlg", opts["ListSize"],
                            "ListSize"))
            if len(size) != 2 or min(size) <= 0:
                err("listdlg", "ListSize دو مقدار مثبت باشد")
        return multi_out(it, [row(sel), sc(1)])

    # ---------- file / preference / color dialogs ----------
    def split_name(raw):
        raw = raw.replace("\\", "/")
        if "/" in raw:
            d, b = raw.rsplit("/", 1)
            return b, d + "/"
        return raw, ""

    def file_dialog(kind):
        def fn(it, a):
            patterns, title, default = ["*.*"], "", ""
            rest = list(a)
            if rest and text_of(rest[0]) is not None or \
                    rest and isinstance(rest[0], CellArray):
                f = rest.pop(0)
                if isinstance(f, CellArray):
                    texts = cell_texts(f)
                    if not texts:
                        err(kind, "filter سلول متن باشد")
                    patterns = [t for t in texts
                                if t.startswith("*")]
                    if not patterns:
                        err(kind, "filter الگوی * لازم دارد")
                else:
                    patterns = [text(kind, f, "filter")]
            if rest and text_of(rest[0]) is not None and \
                    text_of(rest[0]) != "MultiSelect":
                title = text(kind, rest.pop(0), "title",
                             allow_empty=True)
            if rest and text_of(rest[0]) is not None and \
                    text_of(rest[0]) != "MultiSelect":
                default = text(kind, rest.pop(0),
                               "defaultname", allow_empty=True)
            for k, v in pairs(kind, rest).items():
                if k != "MultiSelect":
                    err(kind, f"گزینهٔ ناشناخته: {k}")
                if text(kind, v, k) not in ("on", "off"):
                    err(kind, "MultiSelect on/off باشد")
            for p in patterns:
                if not p.startswith("*"):
                    err(kind, f"filter نامعتبر: {p}")
            if default:
                fname, path = split_name(default)
            else:
                ext = patterns[0][1:]  # '*.m' -> '.m'
                fname = "untitled" + ("" if ext == ".*"
                                      else ext)
                path = ""
            index = 1
            for i, p in enumerate(patterns):
                ext = p[1:]
                if ext != ".*" and fname.lower().endswith(
                        ext.lower()):
                    index = i + 1
                    break
            return multi_out(it, [fname, path, sc(index)])
        return fn

    def uigetdir(it, a):
        start, title = ".", ""
        if a:
            start = text("uigetdir", a[0], "startpath",
                         allow_empty=True) or "."
        if len(a) > 1:
            title = text("uigetdir", a[1], "title",
                         allow_empty=True)
        if len(a) > 2:
            err("uigetdir", "ورودی اضافه")
        return start

    def uigetpref(it, a):
        if len(a) < 5:
            err("uigetpref",
                "group و pref و title و question و "
                "buttontexts لازم است")
        for i, what in enumerate(("group", "pref", "title",
                                  "question")):
            text("uigetpref", a[i], what, allow_empty=True)
        buttons = cell_texts(a[4])
        if not buttons:
            err("uigetpref", "buttontexts سلول متن باشد")
        for k, v in pairs("uigetpref", list(a[5:])).items():
            if k not in ("CheckboxString", "HelpString",
                         "HelpFcn", "ExtraOptions"):
                err("uigetpref", f"گزینهٔ ناشناخته: {k}")
        return buttons[0]

    def color_vec(name, v):
        c = vec(name, v, "color")
        if len(c) != 3 or np.any(c < 0) or np.any(c > 1):
            err(name, "رنگ سه مؤلفه در [0,1] باشد")
        return c

    def uigetcolor(it, a):
        c = np.array([0.0, 0.0, 0.0])
        for x in a:
            if text_of(x) is not None:
                text("uigetcolor", x, "title",
                     allow_empty=True)
            else:
                c = color_vec("uigetcolor", x)
        if len(a) > 2:
            err("uigetcolor", "ورودی اضافه")
        return row(c)

    def uisetcolor(it, a):
        if not a:
            return row([0.0, 0.0, 0.0])
        if is_struct(a[0]):
            d = dict(fields_of("uisetcolor", a[0]))
            c = color_vec("uisetcolor", a[1]) \
                if len(a) > 1 else np.zeros(3)
            d["Color"] = row(c)
            d["SelectedColor"] = row(c)
            return struct(d)
        c = color_vec("uisetcolor", a[0])
        return row(c)

    def uisetfont(it, a):
        d = {"Type": "Font", "FontName": "default",
             "FontSize": sc(10), "FontWeight": "normal",
             "FontAngle": "normal", "FontUnits": "points"}
        if a and is_struct(a[0]):
            src = fields_of("uisetfont", a[0])
            for k in d:
                if k in src:
                    d[k] = src[k]
            if "FontSize" in src:
                size = scalar("uisetfont", src["FontSize"],
                              "FontSize")
                if size <= 0:
                    err("uisetfont", "FontSize مثبت باشد")
                d["FontSize"] = sc(size)
        elif a and text_of(a[0]) is not None:
            pass  # title only
        elif a:
            err("uisetfont", "ساختار فونت یا عنوان لازم است")
        return struct(d)

    # ---------- GUIDE ----------
    def guide(it, a):
        fname = ""
        if a:
            if is_struct(a[0]):
                fname = str(fields_of("guide", a[0]).get(
                    "FileName", ""))
            else:
                fname = text("guide", a[0], "filename",
                             allow_empty=True)
            if fname and not fname.lower().endswith(
                    (".fig", ".m")):
                err("guide", "فایل .fig یا .m لازم است")
        if len(a) > 1:
            err("guide", "ورودی اضافه")
        return struct({
            "Type": "GUIDE", "FileName": fname,
            "Opened": sc(1), "IsFig": sc(
                1 if fname.lower().endswith(".fig") else 0),
            "Order": row([1]), "Index": sc(1)})

    def guidata(it, a):
        if not a or not is_struct(a[0]):
            err("guidata", "هندل ساختاری لازم است")
        d = dict(fields_of("guidata", a[0]))
        if len(a) == 1:
            return d.get("Data", np.zeros((0, 0)))
        if len(a) > 2:
            err("guidata", "ورودی اضافه")
        d["Data"] = a[1]
        d["HasData"] = sc(1)
        return struct(d)

    def guihandles(it, a):
        if len(a) != 1 or not is_struct(a[0]):
            err("guihandles", "هندل ساختاری لازم است")
        d = fields_of("guihandles", a[0])
        tags = cell_texts(d["ChildrenTags"]) \
            if "ChildrenTags" in d else list(d)
        if tags is None:
            err("guihandles", "ChildrenTags سلول متن باشد")
        return struct({
            "Type": "GuiHandles",
            "NumHandles": sc(len(tags)),
            "Tags": cell_of(tags)})

    # ---------- components ----------
    def component(kind, defaults, text_keys, num_keys,
                  vec_keys=("Position",)):
        def fn(it, a):
            rest = list(a)
            parent = ""
            if rest and is_struct(rest[0]):
                parent = str(fields_of(kind, rest.pop(0))
                             .get("Type", ""))
            d = dict(defaults)
            d["Type"] = kind
            d["Parent"] = parent
            for k, v in pairs(kind, rest).items():
                if k in text_keys:
                    d[k] = text(kind, v, k, allow_empty=True)
                elif k in num_keys:
                    d[k] = sc(scalar(kind, v, k))
                elif k in vec_keys:
                    d[k] = row(vec(kind, v, k))
                else:
                    err(kind, f"ویژگی ناشناخته: {k}")
            pos = np.asarray(d.get("Position", [0, 0, 1, 1]),
                             dtype=float).ravel()
            if len(pos) == 4:
                if pos[2] < 0 or pos[3] < 0:
                    err(kind, "پهنا و بلندی Position منفی نباشد")
                d["Area"] = sc(pos[2] * pos[3])
            d.setdefault("Order", row([1]))
            d.setdefault("Index", sc(1))
            return struct(d)
        return fn

    def uicontrol(it, a):
        rest = list(a)
        parent = ""
        if rest and is_struct(rest[0]):
            parent = str(fields_of("uicontrol", rest.pop(0))
                         .get("Type", ""))
        styles = ("pushbutton", "togglebutton",
                  "radiobutton", "checkbox", "edit", "text",
                  "slider", "frame", "listbox", "popupmenu")
        d = {"Type": "uicontrol", "Parent": parent,
             "Style": "pushbutton", "String": "",
             "Value": sc(0), "Min": sc(0), "Max": sc(1),
             "Position": row([20, 20, 60, 20]),
             "Enable": "on", "Visible": "on",
             "FontSize": sc(10)}
        for k, v in pairs("uicontrol", rest).items():
            if k in ("Style", "String", "Enable", "Visible",
                     "Tag", "Units", "Callback",
                     "TooltipString"):
                d[k] = text("uicontrol", v, k,
                            allow_empty=True)
            elif k in ("Value", "Min", "Max", "FontSize"):
                d[k] = sc(scalar("uicontrol", v, k))
            elif k in ("Position", "BackgroundColor",
                       "ForegroundColor"):
                d[k] = row(vec("uicontrol", v, k))
            else:
                err("uicontrol", f"ویژگی ناشناخته: {k}")
        if d["Style"] not in styles:
            err("uicontrol", f"Style ناشناخته: {d['Style']}")
        if d["Enable"] not in ("on", "off", "inactive"):
            err("uicontrol", "Enable نامعتبر است")
        lo = float(np.asarray(d["Min"]).ravel()[0])
        hi = float(np.asarray(d["Max"]).ravel()[0])
        val = float(np.asarray(d["Value"]).ravel()[0])
        if hi <= lo:
            err("uicontrol", "Max باید از Min بزرگ‌تر باشد")
        d["NormalizedValue"] = sc(clamp01(
            (val - lo) / (hi - lo)))
        pos = np.asarray(d["Position"], dtype=float).ravel()
        if len(pos) != 4 or pos[2] < 0 or pos[3] < 0:
            err("uicontrol", "Position چهارتایی نامنفی باشد")
        d["Area"] = sc(pos[2] * pos[3])
        d["Order"] = row([1])
        d["Index"] = sc(1)
        return struct(d)

    def uistack(it, a):
        if len(a) < 2 or not is_struct(a[0]):
            err("uistack", "هندل و stackopt لازم است")
        d = dict(fields_of("uistack", a[0]))
        opt = text("uistack", a[1], "stackopt")
        if opt not in ("up", "down", "top", "bottom"):
            err("uistack", f"stackopt ناشناخته: {opt}")
        step = int(scalar("uistack", a[2], "step")) \
            if len(a) > 2 else 1
        if step < 1:
            err("uistack", "step مثبت باشد")
        order = list(vec("uistack", d.get("Order", [1]),
                         "Order"))
        index = int(float(np.asarray(
            d.get("Index", [[1]]), dtype=float).ravel()[0]))
        if not 1 <= index <= len(order):
            err("uistack", "Index بیرون بازه است")
        item = order.pop(index - 1)
        if opt == "top":
            new = 0
        elif opt == "bottom":
            new = len(order)
        elif opt == "up":
            new = max(0, index - 1 - step)
        else:
            new = min(len(order), index - 1 + step)
        order.insert(new, item)
        d["Order"] = row(order)
        d["Index"] = sc(new + 1)
        return struct(d)

    def waitbar(it, a):
        if not a:
            err("waitbar", "x لازم است")
        x = scalar("waitbar", a[0], "x")
        msg, name = "", ""
        rest = list(a[1:])
        if rest and is_struct(rest[0]):
            old = fields_of("waitbar", rest.pop(0))
            msg = str(old.get("Message", ""))
            name = str(old.get("Name", ""))
        if rest and text_of(rest[0]) is not None and \
                text_of(rest[0]) not in ("Name", "CreateCancelBtn"):
            msg = text("waitbar", rest.pop(0), "msg",
                       allow_empty=True)
        for k, v in pairs("waitbar", rest).items():
            if k == "Name":
                name = text("waitbar", v, k, allow_empty=True)
            elif k == "CreateCancelBtn":
                text("waitbar", v, k, allow_empty=True)
            else:
                err("waitbar", f"گزینهٔ ناشناخته: {k}")
        frac = clamp01(x)
        return struct({
            "Type": "waitbar", "Fraction": sc(frac),
            "Percent": sc(round(100 * frac)),
            "Message": msg, "Name": name,
            "Order": row([1]), "Index": sc(1)})

    # ---------- app dialogs ----------
    def fig_and_texts(kind, a, need_title=True):
        rest = list(a)
        if rest and (is_struct(rest[0]) or
                     text_of(rest[0]) is None):
            rest.pop(0)  # figure handle (simulated)
        if not rest:
            err(kind, "message لازم است")
        msg = text(kind, rest.pop(0), "message",
                   allow_empty=True)
        title = ""
        if rest and text_of(rest[0]) is not None and \
                (len(rest) == 1 or
                 text_of(rest[1]) is not None):
            # title is next only if a pair follows or alone
            if len(rest) % 2 == 1:
                title = text(kind, rest.pop(0), "title",
                             allow_empty=True)
        return msg, title, rest

    def uialert(it, a):
        msg, title, rest = fig_and_texts("uialert", a)
        icon, modal = "error", 1
        for k, v in pairs("uialert", rest).items():
            if k == "Icon":
                icon = text("uialert", v, k)
                if icon not in ("error", "warning", "info",
                                "success", "none"):
                    err("uialert", f"Icon ناشناخته: {icon}")
            elif k == "Modal":
                modal = scalar("uialert", v, k)
            elif k == "CloseFcn":
                text("uialert", v, k, allow_empty=True)
            else:
                err("uialert", f"گزینهٔ ناشناخته: {k}")
        return struct({
            "Type": "uialert", "Message": msg,
            "Title": title, "Icon": icon,
            "Modal": sc(1 if modal else 0),
            "MessageLength": sc(len(msg)),
            "Order": row([1]), "Index": sc(1)})

    def uiconfirm(it, a):
        msg, title, rest = fig_and_texts("uiconfirm", a)
        options, default = ["OK", "Cancel"], 1
        for k, v in pairs("uiconfirm", rest).items():
            if k == "Options":
                options = cell_texts(v)
                if not options:
                    err("uiconfirm", "Options سلول متن باشد")
            elif k == "DefaultOption":
                if text_of(v) is not None:
                    t = text("uiconfirm", v, k)
                    if t not in options:
                        err("uiconfirm",
                            "DefaultOption در Options نیست")
                    default = options.index(t) + 1
                else:
                    default = int(scalar("uiconfirm", v, k))
            elif k in ("CancelOption", "Icon", "Modal",
                       "CloseFcn"):
                if text_of(v) is None:
                    scalar("uiconfirm", v, k)
                else:
                    text("uiconfirm", v, k, allow_empty=True)
            else:
                err("uiconfirm", f"گزینهٔ ناشناخته: {k}")
        if not 1 <= default <= len(options):
            err("uiconfirm", "DefaultOption بیرون بازه است")
        return options[default - 1]

    def uiprogressdlg(it, a):
        rest = list(a)
        if rest and (is_struct(rest[0]) or
                     text_of(rest[0]) is None):
            rest.pop(0)
        title, msg, value, indet = "", "", 0.0, "off"
        for k, v in pairs("uiprogressdlg", rest).items():
            if k == "Title":
                title = text("uiprogressdlg", v, k,
                             allow_empty=True)
            elif k == "Message":
                msg = text("uiprogressdlg", v, k,
                           allow_empty=True)
            elif k == "Value":
                value = clamp01(scalar("uiprogressdlg", v, k))
            elif k == "Indeterminate":
                indet = text("uiprogressdlg", v, k)
                if indet not in ("on", "off"):
                    err("uiprogressdlg",
                        "Indeterminate on/off باشد")
            elif k in ("Cancelable", "CancelText",
                       "Icon", "ShowPercentage"):
                if text_of(v) is None:
                    scalar("uiprogressdlg", v, k)
                else:
                    text("uiprogressdlg", v, k,
                         allow_empty=True)
            else:
                err("uiprogressdlg", f"گزینهٔ ناشناخته: {k}")
        return struct({
            "Type": "uiprogressdlg", "Title": title,
            "Message": msg, "Value": sc(value),
            "Percent": sc(round(100 * value)),
            "Indeterminate": indet,
            "Order": row([1]), "Index": sc(1)})

    DESC = {}
    EX = {}

    def reg(name, fn, desc, ex, arity=(-1, 1)):
        DESC[name] = desc
        EX[name] = ex
        return fn, arity

    FNS = {}
    FNS["guide"] = reg(
        "guide", guide,
        "باز کردن GUIDE شبیه‌سازی‌شده؛ پنجره‌ای نیست.",
        "g=guide('app.fig'); s=g.IsFig;")
    FNS["guidata"] = reg(
        "guidata", guidata,
        "دادهٔ همراه شکل شبیه‌سازی‌شده؛ ساختار تازه.",
        "h=dialog(); h=guidata(h,42); s=guidata(h);")
    FNS["guihandles"] = reg(
        "guihandles", guihandles,
        "شمار هندل‌های برچسب‌دار شبیه‌سازی‌شده.",
        "h=struct('a',1,'b',2); g=guihandles(h);"
        " s=g.NumHandles;", (1, 1))
    FNS["uigetfile"] = reg(
        "uigetfile", file_dialog("uigetfile"),
        "دیالوگ گزینش فایل شبیه‌سازی‌شده؛ فایل‌سیستم نیست.",
        "[f,p,i]=uigetfile('*.m','Pick','data/test.m');"
        " s=i;", (-1, 3))
    FNS["uiputfile"] = reg(
        "uiputfile", file_dialog("uiputfile"),
        "دیالوگ ذخیرهٔ فایل شبیه‌سازی‌شده؛ فایل‌سیستم نیست.",
        "[f,p,i]=uiputfile('*.mat','Save');"
        " s=strcmp(f,'untitled.mat');", (-1, 3))
    FNS["uigetdir"] = reg(
        "uigetdir", uigetdir,
        "دیالوگ گزینش پوشه شبیه‌سازی‌شده.",
        "d=uigetdir('data','Pick'); s=strcmp(d,'data');")
    FNS["uigetpref"] = reg(
        "uigetpref", uigetpref,
        "دیالوگ ترجیح شبیه‌سازی‌شده؛ دکمهٔ نخست برمی‌گردد.",
        "b=uigetpref('g','p','T','Q?',{'Yes','No'});"
        " s=strcmp(b,'Yes');")
    FNS["uigetcolor"] = reg(
        "uigetcolor", uigetcolor,
        "دیالوگ رنگ شبیه‌سازی‌شده؛ رنگ ورودی برمی‌گردد.",
        "c=uigetcolor([1 0 0]); s=c(1);")
    FNS["uisetcolor"] = reg(
        "uisetcolor", uisetcolor,
        "نشاندن رنگ شبیه‌سازی‌شده.",
        "c=uisetcolor([0 1 0]); s=c(2);")
    FNS["uisetfont"] = reg(
        "uisetfont", uisetfont,
        "دیالوگ فونت شبیه‌سازی‌شده.",
        "f=uisetfont(struct('FontSize',12)); s=f.FontSize;")
    FNS["msgbox"] = reg(
        "msgbox",
        message_dialog("msgbox", "", "none"),
        "جعبهٔ پیام شبیه‌سازی‌شده؛ پنجره‌ای نیست.",
        "h=msgbox('Done','Info'); s=h.MessageLength;")
    FNS["errordlg"] = reg(
        "errordlg",
        message_dialog("errordlg", "Error Dialog", "error"),
        "دیالوگ خطای شبیه‌سازی‌شده.",
        "h=errordlg('Bad'); s=strcmp(h.Title,"
        "'Error Dialog');")
    FNS["warndlg"] = reg(
        "warndlg",
        message_dialog("warndlg", "Warning Dialog", "warn"),
        "دیالوگ هشدار شبیه‌سازی‌شده.",
        "h=warndlg('Careful'); s=h.NumButtons;")
    FNS["helpdlg"] = reg(
        "helpdlg",
        message_dialog("helpdlg", "Help Dialog", "help"),
        "دیالوگ راهنمای شبیه‌سازی‌شده.",
        "h=helpdlg('Use it'); s=strcmp(h.Icon,'help');")
    FNS["questdlg"] = reg(
        "questdlg", questdlg,
        "دیالوگ پرسش شبیه‌سازی‌شده؛ دکمهٔ پیش‌فرض برمی‌گردد.",
        "b=questdlg('Go?','Q','Yes','No','No');"
        " s=strcmp(b,'No');")
    FNS["inputdlg"] = reg(
        "inputdlg", inputdlg,
        "دیالوگ ورودی شبیه‌سازی‌شده؛ پاسخ پیش‌فرض برمی‌گردد.",
        "a=inputdlg('Name','T',1,{'vafa'});"
        " s=strcmp(a{1},'vafa');")
    FNS["listdlg"] = reg(
        "listdlg", listdlg,
        "دیالوگ فهرست شبیه‌سازی‌شده؛ InitialValue برمی‌گردد.",
        "[sel,ok]=listdlg('ListString',{'a','b'},"
        "'InitialValue',2); s=sel;", (-1, 2))
    FNS["dialog"] = reg(
        "dialog",
        component("dialog",
                  {"Name": "", "Position": row([0, 0, 250, 150]),
                   "WindowStyle": "modal", "Visible": "on"},
                  ("Name", "WindowStyle", "Visible", "Tag"),
                  ("FontSize",)),
        "پنجرهٔ دیالوگ شبیه‌سازی‌شده.",
        "h=dialog('Name','D'); s=h.Area;")
    FNS["uicontrol"] = reg(
        "uicontrol", uicontrol,
        "کنترل رابط کاربری شبیه‌سازی‌شده.",
        "h=uicontrol('Style','slider','Value',0.25);"
        " s=h.NormalizedValue;")
    FNS["uipanel"] = reg(
        "uipanel",
        component("uipanel",
                  {"Title": "", "Position": row([0, 0, 1, 1]),
                   "FontSize": sc(10), "Visible": "on"},
                  ("Title", "Visible", "Tag", "Units"),
                  ("FontSize",)),
        "پنل شبیه‌سازی‌شده.",
        "h=uipanel('Title','P'); s=h.Area;")
    FNS["uibuttongroup"] = reg(
        "uibuttongroup",
        component("uibuttongroup",
                  {"Title": "", "Position": row([0, 0, 1, 1]),
                   "SelectedIndex": sc(0), "Visible": "on"},
                  ("Title", "Visible", "Tag", "Units"),
                  ("SelectedIndex", "FontSize")),
        "گروه دکمهٔ شبیه‌سازی‌شده.",
        "h=uibuttongroup('Title','G'); s=h.SelectedIndex;")
    FNS["uimenu"] = reg(
        "uimenu",
        component("uimenu",
                  {"Label": "", "Accelerator": "",
                   "Checked": "off", "Enable": "on",
                   "Position": sc(1)},
                  ("Label", "Accelerator", "Checked",
                   "Enable", "Tag", "Callback"),
                  ("Position",), vec_keys=()),
        "منوی شبیه‌سازی‌شده.",
        "h=uimenu('Label','File','Position',2);"
        " s=h.Position;")
    FNS["uicontextmenu"] = reg(
        "uicontextmenu",
        component("uicontextmenu",
                  {"Visible": "on", "NumChildren": sc(0)},
                  ("Visible", "Tag"), ("NumChildren",),
                  vec_keys=()),
        "منوی زمینهٔ شبیه‌سازی‌شده.",
        "h=uicontextmenu(); s=h.NumChildren;")
    FNS["uitoolbar"] = reg(
        "uitoolbar",
        component("uitoolbar",
                  {"Visible": "on", "NumChildren": sc(0)},
                  ("Visible", "Tag"), ("NumChildren",),
                  vec_keys=()),
        "نوار ابزار شبیه‌سازی‌شده.",
        "h=uitoolbar(); s=h.NumChildren;")
    FNS["uipushtool"] = reg(
        "uipushtool",
        component("uipushtool",
                  {"TooltipString": "", "Enable": "on",
                   "Visible": "on"},
                  ("TooltipString", "Enable", "Visible",
                   "Tag", "ClickedCallback"), (),
                  vec_keys=()),
        "ابزار فشاری شبیه‌سازی‌شده.",
        "h=uipushtool('TooltipString','Save');"
        " s=strcmp(h.Enable,'on');")
    FNS["uitoggletool"] = reg(
        "uitoggletool",
        component("uitoggletool",
                  {"TooltipString": "", "State": "off",
                   "Enable": "on", "Visible": "on"},
                  ("TooltipString", "State", "Enable",
                   "Visible", "Tag", "ClickedCallback"),
                  (), vec_keys=()),
        "ابزار کلیدی شبیه‌سازی‌شده.",
        "h=uitoggletool('State','on');"
        " s=strcmp(h.State,'on');")
    FNS["uisplittool"] = reg(
        "uisplittool",
        component("uisplittool",
                  {"TooltipString": "", "State": "off",
                   "Enable": "on", "Visible": "on"},
                  ("TooltipString", "State", "Enable",
                   "Visible", "Tag", "ClickedCallback",
                   "OnCallback", "OffCallback"), (),
                  vec_keys=()),
        "ابزار دوشاخهٔ شبیه‌سازی‌شده.",
        "h=uisplittool(); s=strcmp(h.State,'off');")
    FNS["uistack"] = reg(
        "uistack", uistack,
        "جابه‌جایی ترتیب انباشت شبیه‌سازی‌شده.",
        "h=dialog(); h.Order=[1 2 3]; h.Index=3;"
        " h=uistack(h,'top'); s=h.Index;")
    FNS["waitbar"] = reg(
        "waitbar", waitbar,
        "نوار پیشرفت شبیه‌سازی‌شده؛ کسر بریده می‌شود.",
        "h=waitbar(0.4,'Working'); s=h.Percent;")
    FNS["uialert"] = reg(
        "uialert", uialert,
        "هشدار برنامهٔ شبیه‌سازی‌شده.",
        "h=uialert(0,'Bad','Error','Icon','warning');"
        " s=strcmp(h.Icon,'warning');")
    FNS["uiconfirm"] = reg(
        "uiconfirm", uiconfirm,
        "تأیید برنامهٔ شبیه‌سازی‌شده؛ گزینهٔ پیش‌فرض.",
        "b=uiconfirm(0,'Go?','Q','Options',{'Yes','No'},"
        "'DefaultOption',2); s=strcmp(b,'No');")
    FNS["uiprogressdlg"] = reg(
        "uiprogressdlg", uiprogressdlg,
        "دیالوگ پیشرفت برنامهٔ شبیه‌سازی‌شده.",
        "h=uiprogressdlg(0,'Title','T','Value',0.5);"
        " s=h.Percent;")

    out = {}
    for nm, (fn, arity) in FNS.items():
        help_text = f"{nm}\n{DESC[nm]}\nمثال: {EX[nm]}"
        out[nm] = (fn, help_text, arity, cat)
    return out
