# -*- coding: utf-8 -*-
"""گام ۷۶۹ — سازگاری GUIDE و دیالوگ‌های رابط کاربری متلب
(لاین ۱): نقص‌های D1 تا D8 گام ۷۶۶ (fuzz766-fa.md). ثبت با
glob خودکار ext_compat* پس از ext_fuzz766 و ext_compat765؛
mr.py دست نخورد و وابستگی تازه‌ای افزوده نشد. اشیای
شبیه‌سازی‌شدهٔ گام ۷۶۶ در رجیستری کناری این فایل با IDهای
بالای ۷۶۹۰۰۰۰۰۰ نگه داشته می‌شوند تا class و هویت هندل و
guidata درجا و والد/فرزند و get/set و انتساب ویژگی و
findobj عدد واقعی داشته باشند؛ هستهٔ عددی انتخاب پیش‌فرض و
تجزیهٔ فیلتر و برش کسر به پیاده‌سازی گام ۷۶۶ واگذار
می‌شود تا سبد فازینگ آن نشکند.
۳۴ نام تازهٔ مستند رسمی MathWorks (غیبت هر ۳۴ پیش از ساخت
در برابر mr.BUILTINS با جمع کل ۶۱۸۵ راستی‌آزمایی شد و جمع
با لاین‌های موازی در حرکت است): printdlg و pagesetupdlg و
exportsetupdlg و uiaxes و uitable و uitree و uiradiobutton
و uispinner و uigauge و uilamp و uiknob و uiswitch و uitab
و uitabgroup و uigridlayout و ishandle و ishghandle و
findobj و gcbf و gcbo و gco و cla و movegui و inspect و
uisave و uiload و addpref و getpref و setpref و rmpref و
ispref و uiwait و uiresume و shg.
overrideها ۴۷ تاست: هر ۳۲ نام گام ۷۶۶، ۱۴ نام عمومی class
و isa و isobject و properties و methods و get و set و
isvalid و eq و ne و delete و copyobj و getfield و
setfield، و close با واگذاری به رفتار پیشین برای ورودی
غیر-GUI (از جمله اشیای External Interfaces گام ۷۶۵).
قراردادها از صفحه‌های رسمی MathWorks خوانده شد:
class(msgbox) شکل matlab.ui.Figure و class(uicontrol)
‏matlab.ui.control.UIControl و class(uipanel)
‏matlab.ui.container.Panel و class(uiprogressdlg)
‏matlab.ui.dialog.ProgressDialog است؛ guidata(fig,data)
داده را درجا به شکل می‌چسباند و guidata(fig) آن را
برمی‌گرداند؛ guihandles(fig) ساختاری با میدان هر Tag
فرزند است؛ uicontrol ویژگی‌های مستند KeyPressFcn و
ButtonDownFcn و CreateFcn و DeleteFcn و SliderStep و
ListboxTop و HorizontalAlignment و UserData را می‌پذیرد و
String سلولی listbox/popupmenu را نگه می‌دارد؛
questdlg(...,options) با options.Default و
inputdlg(...,options) با Resize/WindowStyle/Interpreter و
numlines به صورت [rows cols]؛ uigetfile با
'MultiSelect','on' سلول نام فایل برمی‌گرداند و فیلتر
'*.m;*.mat' چندالگویی است؛ waitbar(x,h,msg) همان هندل را
درجا به‌روز می‌کند؛ addpref/getpref/setpref/rmpref/ispref
ترجیح را نگه می‌دارد و uigetpref انتخاب را در همان
رجیستری می‌نشاند؛ ishandle/ishghandle/findobj با جفت
ویژگی-مقدار و gcbf/gcbo بی‌کال‌بک [] و cla و movegui و
uiwait/uiresume و shg و inspect و printdlg و
pagesetupdlg و exportsetupdlg و uisave و uiload و
کامپوننت‌های uiaxes و uitable و uitree و uitab و
uitabgroup و uigridlayout و uiradiobutton و uispinner و
uigauge و uilamp و uiknob و uiswitch.
D1 نیمه‌بسته: class و isa و isobject و properties و
methods و get و set و isvalid و eq و ne و delete و close
و copyobj مستقل و ishandle و findobj و والد/فرزند و
انتساب ویژگی درجا برقرار است و روی ورودی دیگر به رفتار
پیشین واگذار می‌شود؛ هندل گرافیکی بومی و رندر نیست و
سنجاق دارد.
D2 نیمه‌بسته: options مستند questdlg/inputdlg و رجیستری
ترجیح uigetpref/getpref برقرار است؛ کاربر واقعی نیست و
questdlg همیشه پیش‌فرض را برمی‌گرداند و بستن با '' نیست
و سنجاق ماند.
D3 نیمه‌بسته: MultiSelect سلولی و فیلتر چندالگویی و
پوشهٔ پیش‌فرض و uisave/uiload با FileExists واقعی برقرار
است؛ فایل‌دیالوگ فایل‌سیستم را نمی‌بیند و لغو با ۰ نیست
و سنجاق ماند.
D4 نیمه‌بسته: guidata روی هندل GUI و هندل عددی شکل درجا
اثر می‌گذارد و فراخوانی بی‌تخصیص داده را نگه می‌دارد و
guihandles فرزندان برچسب‌دار را میدان می‌کند؛ روی ساختار
ساده به رفتار پیشین واگذار می‌شود و هندل بومی نیست و
سنجاق دارد.
D5 نیمه‌بسته: guide FileExists واقعی و EditorOpen=0
صادقانه دارد و هندل شکل می‌دهد؛ ویرایشگر GUIDE باز
نمی‌شود و فایل .fig خوانده نمی‌شود و سنجاق ماند.
D6 نیمه‌بسته: مجموعهٔ ویژگی مستند uicontrol و همتایان
گسترش یافت (KeyPressFcn و مانند آن) و get/set و انتساب
درجا با به‌روز Area و NormalizedValue برقرار است؛ رندر و
اجرای callback نیست و سنجاق دارد.
D7 نیمه‌بسته: waitbar(x,h,msg) درجا به‌روز می‌شود و
RawFraction مقدار داده‌شده را نگه می‌دارد و Fraction
بریدهٔ نمایشی است و uiprogressdlg RawValue دارد؛
پویانمایی نیست و Fraction همچنان بریده است و سنجاق ماند.
D8 نیمه‌بسته: printdlg و pagesetupdlg و exportsetupdlg و
uiaxes و uitable و uitree و کامپوننت‌های برنامهٔ مستند
ساخته شد؛ نحو نقطه‌دار matlab.ui.* نیست و سنجاق ماند.
حدس‌های برچسب‌خورده در docstring فایل‌اند: نام کلاس
guide و uialert به صورت matlab.ui.Figure، بازگشت ساختار
شبیه‌سازی‌شده از printdlg/pagesetupdlg/exportsetupdlg/
inspect/uiload، سلول هندل از findobj، ishandle عددی،
gco آخرین کامپوننت ساخته‌شده، پیش‌فرض‌های uispinner و
uigauge و uiknob و uilamp و uiswitch و uiaxes، نام
پیش‌فرض uisave، خطای getpref/setpref/rmpref روی ترجیح
نبوده، و میدان‌های شبیه‌سازی Id و Simulated و
ChildrenIds و RawFraction و EditorOpen و FileExists.
هیچ معنای ساختگی تمام‌بسته اعلام نشد.
"""
import copy
import os

KIND_CLASS = {
    "msgbox": "matlab.ui.Figure",
    "errordlg": "matlab.ui.Figure",
    "warndlg": "matlab.ui.Figure",
    "helpdlg": "matlab.ui.Figure",
    "dialog": "matlab.ui.Figure",
    "GUIDE": "matlab.ui.Figure",
    "waitbar": "matlab.ui.Figure",
    "uialert": "matlab.ui.Figure",
    "uiprogressdlg": "matlab.ui.dialog.ProgressDialog",
    "uicontrol": "matlab.ui.control.UIControl",
    "uipanel": "matlab.ui.container.Panel",
    "uibuttongroup": "matlab.ui.container.ButtonGroup",
    "uimenu": "matlab.ui.container.Menu",
    "uicontextmenu": "matlab.ui.container.ContextMenu",
    "uitoolbar": "matlab.ui.container.Toolbar",
    "uipushtool": "matlab.ui.container.toolbar.PushTool",
    "uitoggletool": "matlab.ui.container.toolbar.ToggleTool",
    "uisplittool": "matlab.ui.container.toolbar.SplitTool",
    "uiaxes": "matlab.ui.control.UIAxes",
    "uitable": "matlab.ui.control.Table",
    "uitree": "matlab.ui.container.Tree",
    "uitab": "matlab.ui.container.Tab",
    "uitabgroup": "matlab.ui.container.TabGroup",
    "uigridlayout": "matlab.ui.container.GridLayout",
    "uiradiobutton": "matlab.ui.control.RadioButton",
    "uispinner": "matlab.ui.control.Spinner",
    "uigauge": "matlab.ui.control.Gauge",
    "uilamp": "matlab.ui.control.Lamp",
    "uiknob": "matlab.ui.control.Knob",
    "uiswitch": "matlab.ui.control.Switch",
}
FIGURE_KINDS = {k for k, v in KIND_CLASS.items()
                if v == "matlab.ui.Figure"}
BASE_METHODS = ("delete", "isvalid", "properties",
                "methods", "class", "isa", "isobject",
                "copyobj", "eq", "ne", "get", "set")
TEXT_PROPS = {
    "Tag", "Visible", "Enable", "Units", "TooltipString",
    "Callback", "KeyPressFcn", "ButtonDownFcn",
    "CreateFcn", "DeleteFcn", "HandleVisibility",
    "HitTest", "Interruptible", "BusyAction",
    "SelectionHighlight", "FontName", "FontWeight",
    "FontAngle", "FontUnits", "HorizontalAlignment",
    "VerticalAlignment", "Title", "Name", "Label",
    "Text", "Style", "WindowStyle", "Checked", "State",
    "Accelerator", "ClickedCallback", "OnCallback",
    "OffCallback", "SelectionChangedFcn", "ValueChangedFcn",
    "CellEditCallback", "CellSelectionCallback",
    "Multiselect", "Scrollable", "Resize", "Icon",
    "Indeterminate", "Message", "FileName", "CreateCancelBtn",
}
NUM_PROPS = {
    "FontSize", "Min", "Max", "SelectedIndex",
    "ListboxTop", "Step", "Rotation", "Order", "Index",
    "Fraction", "RawFraction", "Value", "Percent",
    "Modal", "NumButtons", "MessageLength", "TitleLength",
    "IsFig", "Opened", "EditorOpen", "FileExists",
    "HasData", "Area", "NormalizedValue", "NumChildren",
    "NumItems", "NumNodes", "NumRows", "NumColumns",
    "Cleared", "Closed", "Waiting", "HasCancelButton",
    "RawValue", "Cancelled",
}
VEC_PROPS = {
    "Position", "BackgroundColor", "ForegroundColor",
    "Color", "SelectedColor", "XLim", "YLim", "Limits",
    "SliderStep", "Extent", "ChildrenIds", "Order",
}
ANY_PROPS = {
    "UserData", "Data", "ColumnName", "RowName",
    "Items", "CData", "Nodes", "RowHeight",
    "ColumnWidth", "ColumnEditable", "String",
    "Buttons", "Tags", "SelectedTab",
}
READONLY = {"Type", "Id", "Simulated", "Parent",
            "ParentId", "ChildrenIds"}


def methods_of(kind):
    out = list(BASE_METHODS)
    if kind in FIGURE_KINDS:
        out += ["guidata", "guihandles", "close",
                "movegui", "inspect", "uiwait",
                "uiresume", "shg"]
    if kind == "uiaxes":
        out.append("cla")
    return tuple(out)


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "GUIDEDialogs"
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    ORIG_CAT = {}
    for _t, _n in _mr._HELP_CATEGORIES:
        for _x in _n:
            ORIG_CAT.setdefault(_x, _t)
    PREV_ASSIGN = getattr(
        _mr, "_HANDLE_STRUCT_ASSIGN_HOOK", None)
    PREV_BINOP = getattr(_mr, "_SYS_BINOP_HOOK", None)

    S = {"objs": {}, "prefs": {}, "figdata": {},
         "next": 769000001, "last": None,
         "last_fig": None}

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def sc(x):
        return np.array([[float(x)]])

    def lg(x):
        return np.array([[bool(x)]])

    def empty():
        return np.empty((0, 0))

    def struct(d):
        return StructArray(list(d), [[d]])

    def row(v):
        return np.asarray(v, dtype=float).reshape(1, -1)

    def is_struct(v):
        return isinstance(v, StructArray) and v.size == 1

    def fields(v):
        return v.data[0][0] if is_struct(v) else {}

    def num(d, k, default=0.0):
        if k not in d:
            return float(default)
        try:
            return float(np.asarray(d[k], dtype=float)
                         .ravel()[0])
        except Exception:
            return float(default)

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

    def cell_of(items):
        return CellArray([[x for x in items]])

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

    def text_arg(name, v, what="متن", allow_empty=False):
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

    def delegate(name, it, a):
        return ORIG[name](it, a)

    def clamp01(x):
        return min(1.0, max(0.0, float(x)))

    # ---------- registry / object protocol ----------
    def id_of(v):
        if is_struct(v) and "Id" in v.fields:
            try:
                return int(np.asarray(
                    v.data[0][0]["Id"], dtype=float)
                    .ravel()[0])
            except Exception:
                return None
        return None

    def rec_of(v):
        rid = id_of(v)
        if rid is None:
            return None
        rec = S["objs"].get(rid)
        if rec is None:
            return None
        if text_of(fields(v).get("Type", "")) \
                != rec["kind"]:
            return None
        if v is not rec["obj"]:
            v.fields = list(rec["obj"].fields)
            v.data[0][0].clear()
            v.data[0][0].update(rec["dict"])
        return rec

    def kind_of(v):
        rec = rec_of(v)
        return rec["kind"] if rec else None

    def refresh(rec):
        d = rec["dict"]
        pos = d.get("Position")
        if pos is not None:
            try:
                p = np.asarray(pos, dtype=float).ravel()
            except Exception:
                p = np.array([])
            if p.size == 4:
                d["Area"] = sc(p[2] * p[3])
        if all(k in d for k in ("Min", "Max")):
            lo, hi = num(d, "Min"), num(d, "Max")
            if hi > lo and "Value" in d:
                try:
                    val = float(np.asarray(
                        d["Value"], dtype=float).ravel()[0])
                    d["NormalizedValue"] = sc(clamp01(
                        (val - lo) / (hi - lo)))
                except Exception:
                    pass
        if "Limits" in d and "Value" in d:
            try:
                lim = np.asarray(d["Limits"],
                                 dtype=float).ravel()
                val = float(np.asarray(
                    d["Value"], dtype=float).ravel()[0])
                if lim.size == 2 and lim[1] > lim[0]:
                    d["NormalizedValue"] = sc(clamp01(
                        (val - lim[0]) / (lim[1] - lim[0])))
            except Exception:
                pass
        if rec["kind"] == "waitbar" and "Fraction" in d:
            d["Percent"] = sc(round(
                100 * clamp01(num(d, "Fraction"))))
        if rec["kind"] == "uiprogressdlg" \
                and "Value" in d:
            d["Percent"] = sc(round(
                100 * clamp01(num(d, "Value"))))
        for src, dst in (("Message", "MessageLength"),
                         ("Title", "TitleLength")):
            if isinstance(d.get(src), str) and dst in d:
                d[dst] = sc(len(d[src]))
        kids = [i for i in rec["children"]
                if i in S["objs"]
                and not S["objs"][i]["deleted"]]
        rec["children"] = kids
        d["ChildrenIds"] = row(kids) if kids else empty()
        d["NumChildren"] = sc(len(kids))
        if isinstance(d.get("String"), CellArray):
            d["NumItems"] = sc(d["String"].size)
        elif isinstance(d.get("Items"), CellArray):
            d["NumItems"] = sc(d["Items"].size)
        for k in d:
            if k not in rec["obj"].fields:
                rec["obj"].fields.append(k)
        return rec

    def wrap(obj, parent_rec=None):
        if not is_struct(obj):
            return obj
        d = obj.data[0][0]
        kind = text_of(d.get("Type", ""))
        if kind not in KIND_CLASS:
            return obj
        rec = rec_of(obj)
        if rec is not None:
            refresh(rec)
            return rec["obj"]
        rid = S["next"]
        S["next"] += 1
        d["Id"] = sc(float(rid))
        d["Simulated"] = sc(1.0)
        d.setdefault("ChildrenIds", empty())
        d.setdefault("NumChildren", sc(0))
        d.setdefault("Tag", "")
        d.setdefault("UserData", empty())
        if parent_rec is not None:
            d["ParentId"] = sc(float(parent_rec["id"]))
            if rid not in parent_rec["children"]:
                parent_rec["children"].append(rid)
        for k in d:
            if k not in obj.fields:
                obj.fields.append(k)
        # method-syntax injection: h.delete()
        if "delete" not in obj.fields:
            obj.fields.append("delete")
        d["delete"] = _mr.FunctionHandle(
            params=["varargin"],
            body=("call", "delete",
                  [("var", "self769")]),
            captured={"self769": obj})
        rec = {"id": rid, "kind": kind, "deleted": False,
               "obj": obj, "dict": obj.data[0][0],
               "children": []}
        S["objs"][rid] = rec
        S["last"] = rid
        if kind in FIGURE_KINDS:
            S["last_fig"] = rid
        if parent_rec is not None:
            refresh(parent_rec)
        refresh(rec)
        return obj

    def wrap_result(it, result, parent_rec=None):
        if isinstance(result, tuple):
            if not result:
                return result
            first = wrap(result[0], parent_rec)
            return multi_out(it, [first, *result[1:]])
        return wrap(result, parent_rec)

    def make(kind, d, parent_rec=None):
        d = dict(d)
        d["Type"] = kind
        return wrap(struct(d), parent_rec)

    def prop_names(rec):
        return [k for k in rec["dict"]
                if not isinstance(rec["dict"][k],
                                  _mr.FunctionHandle)]

    def canon_prop(rec, prop):
        for p in prop_names(rec):
            if p.lower() == prop.lower():
                return p
        return prop

    def coerce(name, kind, prop, val):
        if prop == "Position" and kind != "uimenu":
            v = vec(name, val, prop)
            if v.size != 4 or v[2] < 0 or v[3] < 0:
                err(name, "Position چهارتایی نامنفی باشد")
            return row(v)
        if prop in ("BackgroundColor", "ForegroundColor",
                    "Color", "SelectedColor"):
            v = vec(name, val, prop)
            if v.size != 3 or np.any(v < 0) \
                    or np.any(v > 1):
                err(name, f"{prop} سه مؤلفه در [0,1] باشد")
            return row(v)
        if prop in ("XLim", "YLim", "Limits"):
            v = vec(name, val, prop)
            if v.size != 2 or v[1] <= v[0]:
                err(name, f"{prop} بازهٔ صعودی باشد")
            return row(v)
        if prop in TEXT_PROPS:
            if isinstance(val, _mr.FunctionHandle) \
                    and (prop.endswith("Fcn")
                         or "Callback" in prop):
                return val
            return text_arg(name, val, prop,
                            allow_empty=True)
        if prop in VEC_PROPS:
            return row(vec(name, val, prop))
        if prop in NUM_PROPS or prop == "Value":
            return sc(scalar(name, val, prop))
        return val

    def apply_prop(name, obj, prop, val):
        rec = rec_of(obj)
        d = rec["dict"]
        kind = rec["kind"]
        if prop in READONLY:
            err(name, f"ویژگی '{prop}' فقط‌خواندنی است")
        if prop == "Value" and kind == "uiswitch":
            t = text_arg(name, val, prop)
            items = cell_texts(d.get("Items")) or []
            if items and t not in items:
                err(name, "Value باید یکی از Items باشد")
            d[prop] = t
        elif prop == "String" and kind == "uicontrol" \
                and isinstance(val, CellArray):
            if cell_texts(val) is None:
                err(name, "String سلول متن باشد")
            d[prop] = val
        elif prop == "Fraction" and kind == "waitbar":
            x = scalar(name, val, prop)
            d["RawFraction"] = sc(x)
            d[prop] = sc(clamp01(x))
        elif prop == "Value" and kind in (
                "uispinner", "uigauge", "uiknob",
                "uiprogressdlg"):
            x = scalar(name, val, prop)
            if kind == "uiprogressdlg":
                d["RawValue"] = sc(x)
                d[prop] = sc(clamp01(x))
            else:
                lim = np.asarray(d.get("Limits", [0, 100]),
                                 dtype=float).ravel()
                if lim.size == 2 and not lim[0] <= x <= lim[1]:
                    err(name, "Value بیرون Limits است")
                d[prop] = sc(x)
        elif prop == "Style" and kind == "uicontrol":
            t = text_arg(name, val, prop)
            if t not in ("pushbutton", "togglebutton",
                         "radiobutton", "checkbox",
                         "edit", "text", "slider",
                         "frame", "listbox", "popupmenu"):
                err(name, f"Style ناشناخته: {t}")
            d[prop] = t
        elif prop in TEXT_PROPS or prop in NUM_PROPS \
                or prop in VEC_PROPS or prop in ANY_PROPS \
                or prop in d:
            d[prop] = coerce(name, kind, prop, val)
        else:
            err(name, f"ویژگی ناشناخته: {prop}")
        if prop == "Visible" and d[prop] not in ("on",
                                                 "off"):
            err(name, "Visible on/off باشد")
        if prop == "Enable" and d[prop] not in (
                "on", "off", "inactive"):
            err(name, "Enable نامعتبر است")
        refresh(rec)
        return rec["obj"]

    def writable_names(rec):
        return sorted((TEXT_PROPS | NUM_PROPS | VEC_PROPS
                       | ANY_PROPS) - READONLY)

    # ---------- components (D6/D8) ----------
    def split_parent(name, a):
        rest = list(a)
        parent_rec = None
        parent_label = ""
        if rest and rec_of(rest[0]) is not None:
            parent_rec = rec_of(rest.pop(0))
            parent_label = parent_rec["kind"]
        elif rest and is_struct(rest[0]):
            parent_label = str(fields(rest.pop(0)).get(
                "Type", ""))
        elif rest and text_of(rest[0]) is None:
            try:
                v = np.asarray(as_array(rest[0]),
                               dtype=float)
            except Exception:
                v = None
            if v is not None and v.size == 1:
                parent_label = ""
                rest.pop(0)
        return rest, parent_rec, parent_label

    def component(kind, defaults):
        def fn(it, a):
            rest, parent_rec, parent_label = split_parent(
                kind, a)
            d = dict(defaults)
            d["Type"] = kind
            d["Parent"] = parent_label
            extra = {}
            if kind == "uigridlayout" and rest and \
                    text_of(rest[0]) is None:
                size = vec(kind, rest.pop(0), "gridsize")
                if size.size != 2 or np.any(size < 1):
                    err(kind, "اندازهٔ شبکه دو مقدار مثبت باشد")
                extra["NumRows"] = sc(size[0])
                extra["NumColumns"] = sc(size[1])
            d.update(extra)
            for k, v in pairs(kind, rest).items():
                if k not in TEXT_PROPS and k not in \
                        NUM_PROPS and k not in VEC_PROPS \
                        and k not in ANY_PROPS:
                    err(kind, f"ویژگی ناشناخته: {k}")
                d[k] = v
            obj = make(kind, d, parent_rec)
            rec = rec_of(obj)
            # coerce through apply_prop for validation,
            # keeping defaults already in place
            for k, v in list(d.items()):
                if k in ("Type", "Parent"):
                    continue
                if k in READONLY:
                    continue
                try:
                    rec["dict"][k] = coerce(
                        kind, kind, k, v) \
                        if not (k == "Value" and
                                kind == "uiswitch") \
                        and not (k == "String" and
                                 isinstance(v, CellArray)) \
                        else v
                except EvalError:
                    raise
            if kind in ("uispinner", "uigauge", "uiknob"):
                lim = np.asarray(rec["dict"].get(
                    "Limits", [0, 100]), dtype=float).ravel()
                val = num(rec["dict"], "Value")
                if lim.size == 2 and not \
                        lim[0] <= val <= lim[1]:
                    err(kind, "Value بیرون Limits است")
            if kind == "uiswitch":
                items = cell_texts(
                    rec["dict"].get("Items")) or []
                if items and rec["dict"].get("Value") \
                        not in items:
                    err(kind, "Value باید یکی از Items باشد")
            rec["dict"].setdefault("Order", row([1]))
            rec["dict"].setdefault("Index", sc(1))
            refresh(rec)
            return rec["obj"]
        return fn

    def uicontrol(it, a):
        rest, parent_rec, parent_label = split_parent(
            "uicontrol", a)
        d = {"Type": "uicontrol", "Parent": parent_label,
             "Style": "pushbutton", "String": "",
             "Value": sc(0), "Min": sc(0), "Max": sc(1),
             "Position": row([20, 20, 60, 20]),
             "Enable": "on", "Visible": "on",
             "FontSize": sc(10)}
        given = pairs("uicontrol", rest)
        for k in given:
            if k not in TEXT_PROPS and k not in NUM_PROPS \
                    and k not in VEC_PROPS and k not in \
                    ANY_PROPS:
                err("uicontrol", f"ویژگی ناشناخته: {k}")
        d.update(given)
        obj = make("uicontrol", d, parent_rec)
        rec = rec_of(obj)
        for k, v in given.items():
            apply_prop("uicontrol", rec["obj"], k, v)
        dd = rec["dict"]
        if dd["Style"] not in (
                "pushbutton", "togglebutton",
                "radiobutton", "checkbox", "edit",
                "text", "slider", "frame", "listbox",
                "popupmenu"):
            err("uicontrol",
                f"Style ناشناخته: {dd['Style']}")
        if num(dd, "Max") <= num(dd, "Min"):
            err("uicontrol",
                "Max باید از Min بزرگ‌تر باشد")
        dd["Order"] = row([1])
        dd["Index"] = sc(1)
        refresh(rec)
        return rec["obj"]

    COMP_DEFAULTS = {
        "dialog": {"Name": "",
                   "Position": row([0, 0, 250, 150]),
                   "WindowStyle": "modal",
                   "Visible": "on"},
        "uipanel": {"Title": "",
                    "Position": row([0, 0, 1, 1]),
                    "FontSize": sc(10), "Visible": "on"},
        "uibuttongroup": {"Title": "",
                          "Position": row([0, 0, 1, 1]),
                          "SelectedIndex": sc(0),
                          "Visible": "on"},
        "uimenu": {"Label": "", "Accelerator": "",
                   "Checked": "off", "Enable": "on",
                   "Position": sc(1)},
        "uicontextmenu": {"Visible": "on"},
        "uitoolbar": {"Visible": "on"},
        "uipushtool": {"TooltipString": "",
                       "Enable": "on", "Visible": "on"},
        "uitoggletool": {"TooltipString": "",
                         "State": "off", "Enable": "on",
                         "Visible": "on"},
        "uisplittool": {"TooltipString": "",
                        "State": "off", "Enable": "on",
                        "Visible": "on"},
        "uiaxes": {"Position": row([0.13, 0.11, 0.775,
                                    0.815]),
                   "XLim": row([0, 1]), "YLim": row([0, 1]),
                   "Title": "", "Visible": "on",
                   "Cleared": sc(0)},
        "uitable": {"Data": empty(),
                    "Position": row([0, 0, 1, 1]),
                    "Visible": "on"},
        "uitree": {"Position": row([0, 0, 1, 1]),
                   "Multiselect": "off",
                   "NumNodes": sc(0), "Visible": "on"},
        "uitab": {"Title": "", "Visible": "on"},
        "uitabgroup": {"Position": row([0, 0, 1, 1]),
                       "SelectedIndex": sc(1),
                       "Visible": "on"},
        "uigridlayout": {"Position": row([0, 0, 1, 1]),
                         "NumRows": sc(1),
                         "NumColumns": sc(1),
                         "Visible": "on"},
        "uiradiobutton": {"Text": "", "Value": sc(0),
                          "Enable": "on",
                          "Visible": "on"},
        "uispinner": {"Value": sc(0),
                      "Limits": row([0, 100]),
                      "Step": sc(1), "Enable": "on",
                      "Visible": "on"},
        "uigauge": {"Value": sc(0),
                    "Limits": row([0, 100]),
                    "Visible": "on"},
        "uilamp": {"Color": row([0.8, 0.8, 0.8]),
                   "Visible": "on"},
        "uiknob": {"Value": sc(0),
                   "Limits": row([0, 100]),
                   "Visible": "on"},
        "uiswitch": {"Items": cell_of(["Off", "On"]),
                     "Value": "Off", "Visible": "on"},
    }

    # ---------- dialog enhancements (D2/D3/D5/D7) ----------
    def wrapped_delegate(name):
        def fn(it, a):
            return wrap_result(it, delegate(name, it, a))
        return fn

    def questdlg(it, a):
        args = list(a)
        if args and is_struct(args[-1]):
            opts = fields(args.pop())
            for k in opts:
                if k not in ("Default", "Interpreter"):
                    err("questdlg",
                        f"options ناشناخته: {k}")
            if "Interpreter" in opts:
                interp = text_arg("questdlg",
                                  opts["Interpreter"],
                                  "Interpreter")
                if interp not in ("none", "tex",
                                  "latex"):
                    err("questdlg",
                        "Interpreter نامعتبر است")
            if "Default" in opts:
                args.append(opts["Default"])
        return delegate("questdlg", it, args)

    def inputdlg(it, a):
        args = list(a)
        if args and is_struct(args[-1]):
            opts = fields(args.pop())
            for k in opts:
                if k not in ("Resize", "WindowStyle",
                             "Interpreter"):
                    err("inputdlg",
                        f"options ناشناخته: {k}")
        if len(args) >= 3:
            try:
                nl = np.asarray(as_array(args[2]),
                                dtype=float)
            except Exception:
                nl = None
            if nl is not None and nl.size == 2:
                # documented [rows cols] for one prompt,
                # or Mx2 collapsed by the core check
                args[2] = row([nl.ravel()[0]])
        return delegate("inputdlg", it, args)

    def file_dialog(name):
        def fn(it, a):
            args = list(a)
            multi = False
            for i in range(len(args) - 1):
                if text_of(args[i]) == "MultiSelect":
                    multi = text_arg(
                        name, args[i + 1],
                        "MultiSelect") == "on"
            patterns = ["*.*"]
            if args and text_of(args[0]) is not None \
                    and ";" in text_of(args[0]):
                patterns = [p for p in
                            text_of(args[0]).split(";")
                            if p]
                args[0] = cell_of(patterns)
            elif args and text_of(args[0]) is not None:
                patterns = [text_of(args[0])]
            # defaultname that is a directory only
            text_idx = [i for i, x in enumerate(args)
                        if text_of(x) is not None]
            if len(text_idx) >= 3:
                di = text_idx[2]
                default = text_of(args[di])
                if default.endswith(("/", "\\")):
                    ext = patterns[0][1:]
                    args[di] = default + "untitled" + \
                        ("" if ext == ".*" else ext)
            result = delegate(name, it, args)
            if multi and isinstance(result, tuple) \
                    and result:
                first = result[0]
                if text_of(first) is not None:
                    return multi_out(
                        it, [cell_of([first]),
                             *result[1:]])
            return result
        return fn

    def uigetpref(it, a):
        result = delegate("uigetpref", it, a)
        if len(a) >= 2 and text_of(a[0]) is not None \
                and text_of(a[1]) is not None:
            S["prefs"][(a[0], a[1])] = result
        return result

    def uisetcolor(it, a):
        if a and rec_of(a[0]) is not None:
            rec = rec_of(a[0])
            if len(a) > 1:
                c = vec("uisetcolor", a[1], "color")
                if c.size != 3 or np.any(c < 0) \
                        or np.any(c > 1):
                    err("uisetcolor",
                        "رنگ سه مؤلفه در [0,1] باشد")
                rec["dict"]["Color"] = row(c)
                rec["dict"]["SelectedColor"] = row(c)
                refresh(rec)
            return rec["obj"]
        return delegate("uisetcolor", it, a)

    def uisetfont(it, a):
        if a and rec_of(a[0]) is not None:
            d = rec_of(a[0])["dict"]
            return struct({
                "Type": "Font",
                "FontName": d.get("FontName", "default"),
                "FontSize": sc(num(d, "FontSize", 10)),
                "FontWeight": d.get("FontWeight",
                                    "normal"),
                "FontAngle": d.get("FontAngle",
                                   "normal"),
                "FontUnits": d.get("FontUnits",
                                   "points")})
        return delegate("uisetfont", it, a)

    def guide(it, a):
        result = delegate("guide", it, a)
        if is_struct(result):
            d = result.data[0][0]
            fname = d.get("FileName", "")
            d["EditorOpen"] = sc(0)
            d["FileExists"] = sc(
                1 if fname and os.path.exists(fname)
                else 0)
            for k in d:
                if k not in result.fields:
                    result.fields.append(k)
        return wrap(result)

    def guidata(it, a):
        if not a:
            err("guidata", "هندل لازم است")
        rec = rec_of(a[0])
        if rec is not None:
            if len(a) == 1:
                return rec["dict"].get("Data", empty())
            if len(a) > 2:
                err("guidata", "ورودی اضافه")
            rec["dict"]["Data"] = a[1]
            rec["dict"]["HasData"] = sc(1)
            refresh(rec)
            return rec["obj"]
        # numeric figure handle (figure()/gcf())
        try:
            v = np.asarray(as_array(a[0]), dtype=float)
        except Exception:
            v = None
        if v is not None and v.size == 1 \
                and text_of(a[0]) is None:
            key = float(v.ravel()[0])
            if len(a) == 1:
                return S["figdata"].get(key, empty())
            if len(a) > 2:
                err("guidata", "ورودی اضافه")
            S["figdata"][key] = a[1]
            return a[0]
        return delegate("guidata", it, a)

    def guihandles(it, a):
        if len(a) == 1 and rec_of(a[0]) is not None:
            rec = rec_of(a[0])
            refresh(rec)
            tags = []
            d = {}
            for cid in rec["children"]:
                child = S["objs"][cid]
                tag = child["dict"].get("Tag", "")
                tags.append(tag)
                if tag and tag.isidentifier() \
                        and tag not in d:
                    d[tag] = child["obj"]
            d["Type"] = "GuiHandles"
            d["NumHandles"] = sc(len(tags))
            d["Tags"] = cell_of(tags)
            return struct(d)
        if len(a) == 1 and text_of(a[0]) is None:
            try:
                v = np.asarray(as_array(a[0]),
                               dtype=float)
            except Exception:
                v = None
            if v is not None and v.size == 1:
                return struct({
                    "Type": "GuiHandles",
                    "NumHandles": sc(0),
                    "Tags": cell_of([])})
        return delegate("guihandles", it, a)

    def uistack(it, a):
        rec = rec_of(a[0]) if a else None
        result = delegate("uistack", it, a)
        if rec is not None and is_struct(result):
            rd = result.data[0][0]
            rec["dict"]["Order"] = rd.get(
                "Order", row([1]))
            rec["dict"]["Index"] = rd.get(
                "Index", sc(1))
            refresh(rec)
            return rec["obj"]
        return wrap(result)

    def waitbar(it, a):
        rec = rec_of(a[1]) if len(a) > 1 else None
        result = delegate("waitbar", it, a)
        if is_struct(result):
            d = result.data[0][0]
            x = scalar("waitbar", a[0], "x") if a else 0
            d["RawFraction"] = sc(x)
            d["DisplayFraction"] = sc(clamp01(x))
            d.setdefault("Cancelled", sc(0))
            d["HasCancelButton"] = sc(
                1 if any(text_of(x) == "CreateCancelBtn"
                         for x in a) else 0)
            for k in d:
                if k not in result.fields:
                    result.fields.append(k)
            if rec is not None \
                    and rec["kind"] == "waitbar":
                for k, v in d.items():
                    if k not in ("Id", "Simulated",
                                 "ChildrenIds",
                                 "NumChildren", "Tag",
                                 "UserData", "delete"):
                        rec["dict"][k] = v
                refresh(rec)
                return rec["obj"]
        return wrap(result)

    def uiprogressdlg(it, a):
        result = delegate("uiprogressdlg", it, a)
        if is_struct(result):
            d = result.data[0][0]
            raw = num(d, "Value")
            for i in range(len(a) - 1):
                if text_of(a[i]) == "Value":
                    raw = scalar("uiprogressdlg",
                                 a[i + 1], "Value")
            d["RawValue"] = sc(raw)
            d.setdefault("Cancelled", sc(0))
            for k in d:
                if k not in result.fields:
                    result.fields.append(k)
        return wrap(result)

    # ---------- new documented names (D8 etc.) ----------
    def dialog_struct(kind):
        def fn(it, a):
            target = ""
            for x in a:
                rec = rec_of(x)
                if rec is not None:
                    target = rec["kind"]
                elif text_of(x) is not None:
                    t = text_of(x)
                    if t not in ("-crossplatform",):
                        err(kind, f"گزینهٔ ناشناخته: {t}")
                elif is_struct(x):
                    target = str(fields(x).get("Type", ""))
            return struct({
                "Type": kind, "TargetType": target,
                "Opened": sc(0), "Simulated": sc(1)})
        return fn

    def ishandle_fn(name):
        def fn(it, a):
            if len(a) != 1:
                err(name, "یک ورودی لازم است")
            rec = rec_of(a[0])
            if rec is not None:
                return lg(not rec["deleted"])
            if is_struct(a[0]):
                return lg(False)
            try:
                v = np.asarray(as_array(a[0]),
                               dtype=float)
            except Exception:
                return lg(False)
            if v.size == 1 and text_of(a[0]) is None:
                x = float(v.ravel()[0])
                return lg(x >= 0 and x == int(x))
            return lg(False)
        return fn

    def findobj(it, a):
        args = list(a)
        pool = [r for r in S["objs"].values()
                if not r["deleted"]]
        if args and rec_of(args[0]) is not None:
            parent = rec_of(args.pop(0))
            pool = [S["objs"][i]
                    for i in parent["children"]
                    if i in S["objs"]
                    and not S["objs"][i]["deleted"]]
        criteria = []
        i = 0
        while i < len(args):
            k = text_of(args[i])
            if k is None:
                err("findobj", "جفت ویژگی-مقدار لازم است")
            if k == "-property":
                if i + 1 >= len(args):
                    err("findobj", "-property نام می‌خواهد")
                criteria.append(
                    ("-property",
                     text_arg("findobj", args[i + 1],
                              "property")))
                i += 2
            elif k in ("-flat", "-depth"):
                i += 2 if k == "-depth" else 1
            else:
                if i + 1 >= len(args):
                    err("findobj", "جفت ویژگی-مقدار لازم است")
                criteria.append((k, args[i + 1]))
                i += 2

        def matches(rec):
            d = rec["dict"]
            for k, v in criteria:
                if k == "-property":
                    if v not in d:
                        return False
                    continue
                if k == "Type":
                    t = text_of(v)
                    cls = KIND_CLASS[rec["kind"]]
                    if t not in (rec["kind"], cls) and \
                            not cls.endswith("." + str(t)) \
                            and not (t == "figure" and
                                     cls ==
                                     "matlab.ui.Figure"):
                        return False
                    continue
                canon = canon_prop(rec, k)
                if canon not in d:
                    return False
                cur = d[canon]
                if text_of(v) is not None:
                    if text_of(cur) != text_of(v):
                        return False
                else:
                    try:
                        if not np.allclose(
                                np.asarray(cur,
                                           dtype=float),
                                np.asarray(as_array(v),
                                           dtype=float)):
                            return False
                    except Exception:
                        return False
            return True

        return cell_of([r["obj"] for r in pool
                        if matches(r)])

    def gcbf(it, a):
        return empty()

    def gcbo(it, a):
        return empty()

    def gco(it, a):
        rid = S["last"]
        if rid in S["objs"] \
                and not S["objs"][rid]["deleted"]:
            return S["objs"][rid]["obj"]
        return empty()

    def cla(it, a):
        args = list(a)
        rec = rec_of(args[0]) if args else None
        if rec is not None:
            rec["dict"]["Cleared"] = sc(1)
            for cid in list(rec["children"]):
                if cid in S["objs"]:
                    S["objs"][cid]["deleted"] = True
            rec["children"] = []
            refresh(rec)
            return rec["obj"]
        if args and text_of(args[0]) == "reset":
            return empty()
        if args:
            err("cla", "هندل محور لازم است")
        return empty()

    def movegui(it, a):
        if not a or rec_of(a[0]) is None:
            err("movegui", "هندل شکل لازم است")
        rec = rec_of(a[0])
        pos = "center"
        if len(a) > 1:
            if text_of(a[1]) is not None:
                pos = text_arg("movegui", a[1],
                               "position")
                if pos not in ("north", "south",
                               "east", "west",
                               "northeast", "northwest",
                               "southeast", "southwest",
                               "center", "onscreen"):
                    err("movegui",
                        f"position ناشناخته: {pos}")
            else:
                v = vec("movegui", a[1], "position")
                if v.size != 2:
                    err("movegui", "position دوتایی باشد")
                pos = "custom"
                rec["dict"]["MoveguiXY"] = row(v)
        rec["dict"]["MoveguiPosition"] = pos
        refresh(rec)
        return rec["obj"]

    def inspect(it, a):
        target = ""
        if a and rec_of(a[0]) is not None:
            target = rec_of(a[0])["kind"]
        elif a and is_struct(a[0]):
            target = str(fields(a[0]).get("Type", ""))
        return struct({
            "Type": "inspect", "TargetType": target,
            "Opened": sc(0), "Simulated": sc(1)})

    def uisave(it, a):
        fname = "matlab.mat"
        for x in a:
            if text_of(x) is not None:
                fname = text_arg("uisave", x, "filename")
            elif isinstance(x, CellArray):
                if cell_texts(x) is None:
                    err("uisave",
                        "variables سلول متن باشد")
            else:
                err("uisave", "variables یا filename لازم است")
        return fname

    def uiload(it, a):
        fname = ""
        if a:
            fname = text_arg("uiload", a[0], "filename",
                             allow_empty=True)
        if len(a) > 1:
            err("uiload", "ورودی اضافه")
        return struct({
            "Type": "uiload", "FileName": fname,
            "FileExists": sc(
                1 if fname and os.path.exists(fname)
                else 0),
            "Loaded": sc(0), "Simulated": sc(1)})

    def pref_key(name, a, n=2):
        if len(a) < n:
            err(name, "group و pref لازم است")
        return (text_arg(name, a[0], "group"),
                text_arg(name, a[1], "pref"))

    def addpref(it, a):
        key = pref_key("addpref", a)
        if len(a) != 3:
            err("addpref", "group و pref و value لازم است")
        S["prefs"][key] = a[2]
        return sc(1)

    def getpref(it, a):
        key = pref_key("getpref", a)
        if key in S["prefs"]:
            return S["prefs"][key]
        if len(a) > 2:
            return a[2]
        err("getpref", "ترجیح وجود ندارد")

    def setpref(it, a):
        key = pref_key("setpref", a)
        if len(a) != 3:
            err("setpref", "group و pref و value لازم است")
        if key not in S["prefs"]:
            err("setpref", "ترجیح وجود ندارد")
        S["prefs"][key] = a[2]
        return sc(1)

    def rmpref(it, a):
        key = pref_key("rmpref", a)
        if key not in S["prefs"]:
            err("rmpref", "ترجیح وجود ندارد")
        del S["prefs"][key]
        return sc(1)

    def ispref(it, a):
        return lg(pref_key("ispref", a) in S["prefs"])

    def uiwait_fn(name):
        def fn(it, a):
            if a and rec_of(a[0]) is not None:
                rec = rec_of(a[0])
                rec["dict"]["Waiting"] = sc(
                    1 if name == "uiwait" else 0)
                refresh(rec)
                return rec["obj"]
            return empty()
        return fn

    def shg(it, a):
        rid = S["last_fig"]
        if rid in S["objs"] \
                and not S["objs"][rid]["deleted"]:
            rec = S["objs"][rid]
            rec["dict"]["Visible"] = "on"
            refresh(rec)
            return rec["obj"]
        return empty()

    # ---------- generic object protocol ----------
    def class769(it, a):
        if len(a) == 1 and kind_of(a[0]):
            return KIND_CLASS[kind_of(a[0])]
        return delegate("class", it, a)

    def isa769(it, a):
        if len(a) == 2 and kind_of(a[0]):
            t = text_of(a[1])
            if t is not None:
                kind = kind_of(a[0])
                names = {KIND_CLASS[kind], kind,
                         "handle",
                         "matlab.graphics.Graphics"}
                if kind in FIGURE_KINDS:
                    names.add("figure")
                return lg(t in names)
        return delegate("isa", it, a)

    def isobject769(it, a):
        if len(a) == 1 and kind_of(a[0]):
            return lg(True)
        return delegate("isobject", it, a)

    def properties769(it, a):
        if len(a) == 1 and kind_of(a[0]):
            rec = rec_of(a[0])
            refresh(rec)
            return CellArray([[n]
                              for n in prop_names(rec)])
        return delegate("properties", it, a)

    def methods769(it, a):
        if a and kind_of(a[0]):
            return CellArray(
                [[n] for n in methods_of(kind_of(a[0]))])
        return delegate("methods", it, a)

    def get769(it, a):
        if a and kind_of(a[0]):
            rec = rec_of(a[0])
            if rec["deleted"]:
                err("get", "شیء حذف شده است")
            refresh(rec)
            d = rec["dict"]
            if len(a) == 1:
                keys = prop_names(rec)
                return StructArray(
                    keys, [[{k: d[k] for k in keys}]])
            t = canon_prop(rec, text_arg(
                "get", a[1], "نام ویژگی"))
            if t not in d:
                err("get", f"ویژگی ناشناخته: {t}")
            return d[t]
        return delegate("get", it, a)

    def set769(it, a):
        if a and kind_of(a[0]):
            rec = rec_of(a[0])
            if rec["deleted"]:
                err("set", "شیء حذف شده است")
            if len(a) == 1:
                return CellArray([[n] for n in
                                  writable_names(rec)])
            for k, v in pairs("set", a[1:]).items():
                apply_prop("set", rec["obj"],
                           canon_prop(rec, k), v)
            return rec["obj"]
        return delegate("set", it, a)

    def isvalid769(it, a):
        if len(a) == 1 and kind_of(a[0]):
            return lg(not rec_of(a[0])["deleted"])
        return delegate("isvalid", it, a)

    def eq769(it, a):
        if len(a) == 2 and (kind_of(a[0])
                            or kind_of(a[1])):
            return lg(bool(kind_of(a[0]))
                      and bool(kind_of(a[1]))
                      and id_of(a[0]) == id_of(a[1]))
        return delegate("eq", it, a)

    def ne769(it, a):
        if len(a) == 2 and (kind_of(a[0])
                            or kind_of(a[1])):
            return lg(not (bool(kind_of(a[0]))
                           and bool(kind_of(a[1]))
                           and id_of(a[0])
                           == id_of(a[1])))
        return delegate("ne", it, a)

    def mark_deleted(rec):
        rec["deleted"] = True
        rec["dict"]["Visible"] = "off"
        rec["dict"]["Closed"] = sc(1)
        refresh(rec)

    def delete769(it, a):
        if len(a) == 1 and kind_of(a[0]):
            mark_deleted(rec_of(a[0]))
            return empty()
        return delegate("delete", it, a)

    def close769(it, a):
        if len(a) == 1 and kind_of(a[0]):
            mark_deleted(rec_of(a[0]))
            return empty()
        if len(a) == 1 and text_of(a[0]) == "all":
            for rec in list(S["objs"].values()):
                if rec["kind"] in FIGURE_KINDS \
                        and not rec["deleted"]:
                    mark_deleted(rec)
            delegate("close", it, a)
            return empty()
        return delegate("close", it, a)

    def copyobj769(it, a):
        if len(a) >= 1 and kind_of(a[0]):
            rec = rec_of(a[0])
            d = copy.deepcopy(
                {k: v for k, v in rec["dict"].items()
                 if k not in ("Id", "Simulated",
                              "ChildrenIds", "NumChildren",
                              "ParentId", "Type",
                              "delete")})
            parent_rec = rec_of(a[1]) if len(a) > 1 \
                else None
            return make(rec["kind"], d, parent_rec)
        return delegate("copyobj", it, a)

    def getfield769(it, a):
        if a and kind_of(a[0]) and len(a) >= 2:
            rec = rec_of(a[0])
            if rec["deleted"]:
                err("getfield", "شیء حذف شده است")
            refresh(rec)
            t = text_arg("getfield", a[1], "fieldname")
            canon = canon_prop(rec, t)
            if canon in rec["dict"]:
                return rec["dict"][canon]
            err("getfield", f"میدان ناشناخته: {t}")
        return delegate("getfield", it, a)

    def setfield769(it, a):
        if a and kind_of(a[0]) and len(a) >= 3:
            rec = rec_of(a[0])
            if rec["deleted"]:
                err("setfield", "شیء حذف شده است")
            t = text_arg("setfield", a[1], "fieldname")
            apply_prop("setfield", rec["obj"],
                       canon_prop(rec, t), a[2])
            return rec["obj"]
        return delegate("setfield", it, a)

    # ---------- hooks ----------
    def assign_hook(value, prop, val):
        rec = rec_of(value)
        if rec is None:
            if PREV_ASSIGN is not None:
                return PREV_ASSIGN(value, prop, val)
            return None
        if rec["deleted"]:
            err("guiObject", "شیء حذف شده است")
        if prop == "delete":
            err("guiObject", "روش 'delete' فقط‌خواندنی است")
        apply_prop("guiObject", rec["obj"],
                   canon_prop(rec, prop), val)
        return rec["obj"]

    _mr._HANDLE_STRUCT_ASSIGN_HOOK = assign_hook

    def binop_hook(op, x, y):
        rx, ry = rec_of(x), rec_of(y)
        if op in ("==", "~=") and rx is not None \
                and ry is not None:
            same = id_of(x) == id_of(y)
            return lg(same if op == "==" else not same)
        if PREV_BINOP is not None:
            return PREV_BINOP(op, x, y)
        return None

    _mr._SYS_BINOP_HOOK = binop_hook

    # ---------- registration ----------
    NEW = {
        "printdlg": dialog_struct("printdlg"),
        "pagesetupdlg": dialog_struct("pagesetupdlg"),
        "exportsetupdlg": dialog_struct("exportsetupdlg"),
        "uiaxes": component("uiaxes",
                            COMP_DEFAULTS["uiaxes"]),
        "uitable": component("uitable",
                             COMP_DEFAULTS["uitable"]),
        "uitree": component("uitree",
                            COMP_DEFAULTS["uitree"]),
        "uiradiobutton": component(
            "uiradiobutton", COMP_DEFAULTS["uiradiobutton"]),
        "uispinner": component("uispinner",
                               COMP_DEFAULTS["uispinner"]),
        "uigauge": component("uigauge",
                             COMP_DEFAULTS["uigauge"]),
        "uilamp": component("uilamp",
                            COMP_DEFAULTS["uilamp"]),
        "uiknob": component("uiknob",
                            COMP_DEFAULTS["uiknob"]),
        "uiswitch": component("uiswitch",
                              COMP_DEFAULTS["uiswitch"]),
        "uitab": component("uitab", COMP_DEFAULTS["uitab"]),
        "uitabgroup": component(
            "uitabgroup", COMP_DEFAULTS["uitabgroup"]),
        "uigridlayout": component(
            "uigridlayout", COMP_DEFAULTS["uigridlayout"]),
        "ishandle": ishandle_fn("ishandle"),
        "ishghandle": ishandle_fn("ishghandle"),
        "findobj": findobj,
        "gcbf": gcbf, "gcbo": gcbo, "gco": gco,
        "cla": cla, "movegui": movegui,
        "inspect": inspect, "uisave": uisave,
        "uiload": uiload, "addpref": addpref,
        "getpref": getpref, "setpref": setpref,
        "rmpref": rmpref, "ispref": ispref,
        "uiwait": uiwait_fn("uiwait"),
        "uiresume": uiwait_fn("uiresume"),
        "shg": shg,
    }
    HELP_NEW = {
        "printdlg": (
            "printdlg(fig)\n"
            "دیالوگ چاپ شبیه‌سازی‌شده؛ چاپگری باز نمی‌شود.\n"
            "مثال: p=printdlg(dialog()); s=p.Opened;"),
        "pagesetupdlg": (
            "pagesetupdlg(fig)\n"
            "دیالوگ تنظیم صفحهٔ شبیه‌سازی‌شده.\n"
            "مثال: p=pagesetupdlg(dialog()); s=p.Opened;"),
        "exportsetupdlg": (
            "exportsetupdlg(fig)\n"
            "دیالوگ تنظیم خروجی شبیه‌سازی‌شده.\n"
            "مثال: p=exportsetupdlg(dialog());"
            " s=p.Opened;"),
        "uiaxes": (
            "ax = uiaxes(parent)\n"
            "محور برنامهٔ شبیه‌سازی‌شده؛ رندری نیست.\n"
            "مثال: ax=uiaxes(); s=ax.XLim(2);"),
        "uitable": (
            "uit = uitable(parent)\n"
            "جدول برنامهٔ شبیه‌سازی‌شده.\n"
            "مثال: t=uitable('Data',[1 2;3 4]);"
            " s=t.Data(2,2);"),
        "uitree": (
            "tr = uitree(parent)\n"
            "درخت برنامهٔ شبیه‌سازی‌شده.\n"
            "مثال: t=uitree(); s=t.NumNodes;"),
        "uiradiobutton": (
            "rb = uiradiobutton(parent)\n"
            "دکمهٔ رادیویی برنامهٔ شبیه‌سازی‌شده.\n"
            "مثال: r=uiradiobutton('Text','A','Value',1);"
            " s=r.Value;"),
        "uispinner": (
            "sp = uispinner(parent)\n"
            "چرخانندهٔ برنامهٔ شبیه‌سازی‌شده.\n"
            "مثال: p=uispinner('Value',25);"
            " s=p.NormalizedValue;"),
        "uigauge": (
            "g = uigauge(parent)\n"
            "گیج برنامهٔ شبیه‌سازی‌شده.\n"
            "مثال: g=uigauge('Value',50);"
            " s=g.NormalizedValue;"),
        "uilamp": (
            "lmp = uilamp(parent)\n"
            "چراغ برنامهٔ شبیه‌سازی‌شده.\n"
            "مثال: l=uilamp('Color',[1 0 0]); s=l.Color(1);"),
        "uiknob": (
            "kb = uiknob(parent)\n"
            "دکمهٔ چرخان برنامهٔ شبیه‌سازی‌شده.\n"
            "مثال: k=uiknob('Value',10); s=k.Value;"),
        "uiswitch": (
            "sw = uiswitch(parent)\n"
            "کلید برنامهٔ شبیه‌سازی‌شده.\n"
            "مثال: w=uiswitch('Value','On');"
            " s=strcmp(w.Value,'On');"),
        "uitab": (
            "t = uitab(parent)\n"
            "زبانهٔ برنامهٔ شبیه‌سازی‌شده.\n"
            "مثال: t=uitab('Title','Main');"
            " s=strcmp(t.Title,'Main');"),
        "uitabgroup": (
            "tg = uitabgroup(parent)\n"
            "گروه زبانهٔ برنامهٔ شبیه‌سازی‌شده.\n"
            "مثال: g=uitabgroup(); s=g.SelectedIndex;"),
        "uigridlayout": (
            "g = uigridlayout(parent,[m n])\n"
            "چیدمان شبکه‌ای برنامهٔ شبیه‌سازی‌شده.\n"
            "مثال: g=uigridlayout([2 3]); s=g.NumColumns;"),
        "ishandle": (
            "tf = ishandle(h)\n"
            "هندل گرافیکی بودن شبیه‌سازی‌شده.\n"
            "مثال: s=ishandle(dialog());"),
        "ishghandle": (
            "tf = ishghandle(h)\n"
            "هندل Handle Graphics بودن شبیه‌سازی‌شده.\n"
            "مثال: s=ishghandle(uicontrol());"),
        "findobj": (
            "h = findobj('Tag',tag)\n"
            "یافتن اشیای گرافیکی شبیه‌سازی‌شده.\n"
            "مثال: c=uicontrol('Tag','findme769');"
            " h=findobj('Tag','findme769'); s=length(h);"),
        "gcbf": (
            "fig = gcbf\n"
            "شکل کال‌بک در حال اجرا؛ بی‌کال‌بک خالی است.\n"
            "مثال: s=isempty(gcbf());"),
        "gcbo": (
            "obj = gcbo\n"
            "شیء کال‌بک در حال اجرا؛ بی‌کال‌بک خالی است.\n"
            "مثال: s=isempty(gcbo());"),
        "gco": (
            "obj = gco\n"
            "شیء جاری شبیه‌سازی‌شده.\n"
            "مثال: c=uicontrol(); s=eq(gco(),c);"),
        "cla": (
            "cla(ax)\n"
            "پاک کردن محور شبیه‌سازی‌شده.\n"
            "مثال: ax=uiaxes(); cla(ax); s=ax.Cleared;"),
        "movegui": (
            "movegui(fig,position)\n"
            "جابه‌جایی شکل شبیه‌سازی‌شده.\n"
            "مثال: h=dialog(); movegui(h,'center');"
            " s=strcmp(h.MoveguiPosition,'center');"),
        "inspect": (
            "inspect(h)\n"
            "بازرس ویژگی شبیه‌سازی‌شده؛ پنجره‌ای باز نمی‌شود.\n"
            "مثال: p=inspect(dialog()); s=p.Opened;"),
        "uisave": (
            "uisave(variables,filename)\n"
            "دیالوگ ذخیرهٔ شبیه‌سازی‌شده؛ فایلی نوشته نمی‌شود.\n"
            "مثال: f=uisave({'x'},'out.mat');"
            " s=strcmp(f,'out.mat');"),
        "uiload": (
            "uiload(filename)\n"
            "دیالوگ بارگذاری شبیه‌سازی‌شده؛ چیزی بار نمی‌شود.\n"
            "مثال: p=uiload('nope769.mat'); s=p.Loaded;"),
        "addpref": (
            "addpref(group,pref,value)\n"
            "افزودن ترجیح در رجیستری شبیه‌سازی‌شده.\n"
            "مثال: addpref('g769','p',7);"
            " s=getpref('g769','p');"),
        "getpref": (
            "value = getpref(group,pref)\n"
            "خواندن ترجیح از رجیستری شبیه‌سازی‌شده.\n"
            "مثال: addpref('g769b','p',8);"
            " s=getpref('g769b','p');"),
        "setpref": (
            "setpref(group,pref,value)\n"
            "نشاندن ترجیح موجود در رجیستری شبیه‌سازی‌شده.\n"
            "مثال: addpref('g769c','p',1);"
            " setpref('g769c','p',9);"
            " s=getpref('g769c','p');"),
        "rmpref": (
            "rmpref(group,pref)\n"
            "حذف ترجیح از رجیستری شبیه‌سازی‌شده.\n"
            "مثال: addpref('g769d','p',1);"
            " rmpref('g769d','p');"
            " s=ispref('g769d','p');"),
        "ispref": (
            "tf = ispref(group,pref)\n"
            "بودن ترجیح در رجیستری شبیه‌سازی‌شده.\n"
            "مثال: addpref('g769e','p',1);"
            " s=ispref('g769e','p');"),
        "uiwait": (
            "uiwait(fig)\n"
            "انتظار شبیه‌سازی‌شده؛ مسدود نمی‌کند.\n"
            "مثال: h=dialog(); uiwait(h); s=h.Waiting;"),
        "uiresume": (
            "uiresume(fig)\n"
            "ادامهٔ شبیه‌سازی‌شده پس از uiwait.\n"
            "مثال: h=dialog(); uiwait(h); uiresume(h);"
            " s=h.Waiting;"),
        "shg": (
            "shg\n"
            "نمایش شکل جاری شبیه‌سازی‌شده.\n"
            "مثال: h=dialog(); s=eq(shg(),h);"),
    }
    OVERRIDES = {
        "guide": guide, "guidata": guidata,
        "guihandles": guihandles,
        "uigetfile": file_dialog("uigetfile"),
        "uiputfile": file_dialog("uiputfile"),
        "uigetdir": wrapped_delegate("uigetdir"),
        "uigetpref": uigetpref,
        "uigetcolor": wrapped_delegate("uigetcolor"),
        "uisetcolor": uisetcolor,
        "uisetfont": uisetfont,
        "msgbox": wrapped_delegate("msgbox"),
        "errordlg": wrapped_delegate("errordlg"),
        "warndlg": wrapped_delegate("warndlg"),
        "helpdlg": wrapped_delegate("helpdlg"),
        "questdlg": questdlg, "inputdlg": inputdlg,
        "listdlg": wrapped_delegate("listdlg"),
        "dialog": component("dialog",
                            COMP_DEFAULTS["dialog"]),
        "uicontrol": uicontrol,
        "uipanel": component("uipanel",
                             COMP_DEFAULTS["uipanel"]),
        "uibuttongroup": component(
            "uibuttongroup", COMP_DEFAULTS["uibuttongroup"]),
        "uimenu": component("uimenu",
                            COMP_DEFAULTS["uimenu"]),
        "uicontextmenu": component(
            "uicontextmenu", COMP_DEFAULTS["uicontextmenu"]),
        "uitoolbar": component(
            "uitoolbar", COMP_DEFAULTS["uitoolbar"]),
        "uipushtool": component(
            "uipushtool", COMP_DEFAULTS["uipushtool"]),
        "uitoggletool": component(
            "uitoggletool", COMP_DEFAULTS["uitoggletool"]),
        "uisplittool": component(
            "uisplittool", COMP_DEFAULTS["uisplittool"]),
        "uistack": uistack, "waitbar": waitbar,
        "uialert": wrapped_delegate("uialert"),
        "uiconfirm": wrapped_delegate("uiconfirm"),
        "uiprogressdlg": uiprogressdlg,
        "class": class769, "isa": isa769,
        "isobject": isobject769,
        "properties": properties769,
        "methods": methods769, "get": get769,
        "set": set769, "isvalid": isvalid769,
        "eq": eq769, "ne": ne769, "delete": delete769,
        "copyobj": copyobj769,
        "getfield": getfield769,
        "setfield": setfield769,
        "close": close769,
    }
    out = {}
    for nm, fn in OVERRIDES.items():
        out[nm] = (fn, ORIG_HELP[nm], ORIG_ARITY[nm],
                   ORIG_CAT.get(nm, cat))
    for nm, fn in NEW.items():
        out[nm] = (fn, HELP_NEW[nm], (-1, 1), cat)
    return out
