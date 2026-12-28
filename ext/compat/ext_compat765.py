# -*- coding: utf-8 -*-
"""گام ۷۶۵ — سازگاری External Interfaces متلب (لاین ۱):
نقص‌های D1 تا D8 گام ۷۶۲ (fuzz762-fa.md). ثبت با glob
خودکار ext_compat* پس از ext_fuzz762 و ext_compat761؛
mr.py دست نخورد و وابستگی تازه‌ای افزوده نشد. اشیای
شبیه‌سازی‌شدهٔ گام ۷۶۲ در رجیستری کناری این فایل با
IDهای بالای ۷۶۵۰۰۰۰۰۰ نگه داشته می‌شوند تا class و
هندل و نحو متدی و انتساب ویژگی و رجیستری کتابخانه و
مسیر کلاس Java و رویداد درجا و آدرس و PID شبیه‌سازی‌شده
عدد واقعی داشته باشند؛ هستهٔ عددی برش نوع C و تراز
ساختار و هش Java و توابع نمونه به پیاده‌سازی گام ۷۶۲
واگذار می‌شود تا سبد فازینگ آن نشکند.
۴ نام تازهٔ مستند رسمی MathWorks (غیبت هر ۴ پیش از
ساخت در برابر mr.BUILTINS با جمع کل ۶۱۴۹ راستی‌آزمایی
شد و جمع با لاین‌های موازی در حرکت است): actxcontrol
و actxcontrollist و propedit و setdatatype.
overrideها ۵۴ تاست: هر ۴۰ نام گام ۷۶۲، ۱۲ نام عمومی
class و isa و isobject و properties و methods و get و
set و isvalid و eq و ne و delete و copyobj، و getfield
و setfield با واگذاری به رفتار پیشین برای ورودی
غیر-External-Interfaces (از جمله اشیای VR گام ۷۶۱).
قراردادها از صفحه‌های رسمی MathWorks خوانده شد:
libisloaded(libname) کتابخانهٔ بارگذاری‌شده را با نام
می‌بیند و unloadlibrary(libname) آن را تخلیه می‌کند و
calllib(libname,funcname,...) و libfunctions(libname)
نام کتابخانهٔ بارگذاری‌شده را می‌پذیرند؛
setdatatype(p,datatype) و setdatatype(p,datatype,dims)
نوع اشاره‌گر libpointer را عوض می‌کند؛
javaaddpath(dpath,'-end') مسیر کلاس پویا را ماندگار
عوض می‌کند و javaclasspath('-dynamic') آن را می‌دهد و
javaclasspath(dpath) مسیر پویا را می‌نشاند و
javarmpath(dpath) حذف می‌کند؛ متدهای java.util.ArrayList
(add و remove و clear و isEmpty و contains و indexOf و
size و get) و java.lang.String (toUpperCase و
toLowerCase و trim و substring صفرمبنا و equals و
startsWith و endsWith و replace و length و charAt و
hashCode) و java.lang.Math (cbrt و log10 و atan2 و
toRadians و toDegrees و sinh و cosh و tanh و asin و
acos و atan)؛ registerevent(h,'Open',handler) شیء COM
را درجا عوض می‌کند و actxcontrol(progID,position) و
actxcontrollist و propedit(h)؛ pyrun با import math و
math.sqrt و مانند آن؛ mexhost میزبان MEX با فرایند
جدا می‌سازد و terminate(pe) فرایند Python را پایان
می‌دهد.
D1 نیمه‌بسته: class کتابخانه ExtLibrary و اشاره‌گر
ExtLibPointer و ساختار ExtLibStruct و شیء Java نام
کلاس Java و شیء COM به صورت COM.ProgID و بقیه نام
Type خود را می‌دهند و get و set و properties و
methods و isa و isobject و eq و ne و isvalid و
copyobj مستقل و delete و نحو متدی برقرار است و روی
ورودی دیگر به رفتار پیشین واگذار می‌شود؛ شیء بومی
کتابخانه/Java/COM نیست و سنجاق دارد.
D2 نیمه‌بسته: رجیستری کتابخانه ماندگار است و
libisloaded با نام و alias و calllib و libfunctions
با نام و unloadlibrary با نام کار می‌کند و تخلیه
درجا Loaded را صفر می‌کند؛ کتابخانهٔ C واقعی و هدر
خوانده نمی‌شود و خروجی نخست loadlibrary ساختار
کتابخانه ماند نه notfound مستند و هر دو سنجاق دارند.
D3 نیمه‌بسته: libpointer و libstruct آدرس
شبیه‌سازی‌شدهٔ ناصفر و یکتا می‌گیرند و انتساب Value
با برش نوع C و به‌روز اندازهٔ بایت درجا اثر می‌گذارد
و setdatatype نوع و ابعاد را عوض می‌کند و
addDoubleRef اشاره‌گر را درجا دوبرابر می‌کند؛ حافظهٔ
واقعی C نیست و سنجاق دارد.
D4 نیمه‌بسته: مسیر کلاس پویای Java در رجیستری
ماندگار است و javaaddpath و javarmpath و
javaclasspath('-dynamic'/'-static'/'-all') و نشاندن
با javaclasspath(dpath) برقرار است و متدهای
ArrayList درجا و String و Math گسترش یافت؛ JVM
واقعی نیست و کلاس ناشناخته خطا نمی‌دهد و EDT نخ جدا
نیست و usejava همیشه ۱ است و سنجاق دارد.
D5 نیمه‌بسته: registerevent و unregisterevent شیء
COM را درجا عوض می‌کنند و فراخوانی بی‌تخصیص اثر
دارد و actxcontrol و actxcontrollist و propedit و
actxGetRunningServer روی نمونهٔ در حال اجرا همان شیء
را می‌دهد؛ COM و .NET ویندوزی واقعی نیست و سنجاق
دارد.
D6 نیمه‌بسته: pyrun زیرمجموعهٔ امن گسترش‌یافته را
ارزیابی می‌کند (import math و from math import و
math.* و انتساب مرکب و مقایسه و فهرست عددی و sum و
min و max و len و round و int و float) و pyrunfile
فایل .py موجود را با همان زیرمجموعه واقعاً می‌خواند
و اجرا می‌کند و terminate درجا اثر می‌گذارد؛ مفسر
Python واقعی و importهای دیگر نیست و pyenv میان
فراخوانی‌ها ماندگار نیست و سنجاق دارد.
D7 نیمه‌بسته: mexhost PID شبیه‌سازی‌شدهٔ مثبت و یکتا
و وضعیت running می‌گیرد و delete آن را نامعتبر
می‌کند؛ mex کامپایل نمی‌کند و فرایند واقعی ساخته
نمی‌شود و mexext همیشه mexa64 است و سنجاق دارد.
D8 بسته نشد: NET.addAssembly و NET.unloadAssembly و
py.* و matlab.mex.MexHost و نحو نقطه‌دار کلاس
Java/COM و actxcontrolselect حذف‌شده نیست و
addassembly سادهٔ بی‌سند ساخته نشد و سنجاق ماند.
حدس‌های برچسب‌خورده در docstring فایل‌اند: نام کلاس
ExtLibrary و COM.ProgID، پایهٔ آدرس و PID
شبیه‌سازی‌شده، یکتایی مسیر کلاس تکراری، موقعیت
پیش‌فرض actxcontrol، فهرست actxcontrollist
شبیه‌سازی‌شده، وضعیت running میزبان MEX، خطای
calllib و libfunctions و unloadlibrary روی نام
بارگذاری‌نشده، و بازگشت شیء موجود در
actxGetRunningServer. هیچ معنای ساختگی تمام‌بسته
اعلام نشد.
"""
import ast
import copy
import math
import os

METHODS = {
    "ExtLibrary": ("unloadlibrary", "libfunctions",
                   "libfunctionsview", "get", "set",
                   "delete", "isvalid", "properties",
                   "methods", "class", "isa", "isobject",
                   "copyobj", "eq", "ne"),
    "ExtLibPointer": ("setdatatype", "get", "set",
                      "delete", "isvalid", "properties",
                      "methods", "class", "isa",
                      "isobject", "copyobj", "eq", "ne"),
    "ExtLibStruct": ("get", "set", "delete", "isvalid",
                     "properties", "methods", "class",
                     "isa", "isobject", "copyobj", "eq",
                     "ne"),
    "ExtLibFunctions": ("get", "set", "delete",
                        "isvalid", "properties",
                        "methods", "class", "isa",
                        "isobject", "copyobj", "eq",
                        "ne"),
    "JavaObject": ("add", "remove", "clear", "size",
                   "isEmpty", "contains", "indexOf",
                   "get", "length", "hashCode",
                   "charAt", "toUpperCase",
                   "toLowerCase", "trim", "substring",
                   "equals", "startsWith", "endsWith",
                   "replace", "toString", "delete",
                   "isvalid", "properties", "methods",
                   "class", "isa", "isobject",
                   "copyobj", "eq", "ne"),
    "JavaArray": ("get", "set", "delete", "isvalid",
                  "properties", "methods", "class",
                  "isa", "isobject", "copyobj", "eq",
                  "ne"),
    "JavaClassPath": ("get", "set", "delete", "isvalid",
                      "properties", "methods", "class",
                      "isa", "isobject", "copyobj",
                      "eq", "ne"),
    "JavaCheck": ("get", "set", "delete", "isvalid",
                  "properties", "methods", "class",
                  "isa", "isobject", "copyobj", "eq",
                  "ne"),
    "JavaEnvironment": ("get", "set", "delete",
                        "isvalid", "properties",
                        "methods", "class", "isa",
                        "isobject", "copyobj", "eq",
                        "ne"),
    "COMObject": ("registerevent", "unregisterevent",
                  "eventlisteners", "propedit", "get",
                  "set", "delete", "isvalid",
                  "properties", "methods", "class",
                  "isa", "isobject", "copyobj", "eq",
                  "ne"),
    "COMEventListeners": ("get", "set", "delete",
                          "isvalid", "properties",
                          "methods", "class", "isa",
                          "isobject", "copyobj", "eq",
                          "ne"),
    "COMControlList": ("get", "set", "delete",
                       "isvalid", "properties",
                       "methods", "class", "isa",
                       "isobject", "copyobj", "eq",
                       "ne"),
    "COMPropertyInspector": ("get", "set", "delete",
                             "isvalid", "properties",
                             "methods", "class", "isa",
                             "isobject", "copyobj",
                             "eq", "ne"),
    "NETEnvironment": ("get", "set", "delete",
                       "isvalid", "properties",
                       "methods", "class", "isa",
                       "isobject", "copyobj", "eq",
                       "ne"),
    "PythonEnvironment": ("terminate", "get", "set",
                          "delete", "isvalid",
                          "properties", "methods",
                          "class", "isa", "isobject",
                          "copyobj", "eq", "ne"),
    "PyArgs": ("get", "set", "delete", "isvalid",
               "properties", "methods", "class", "isa",
               "isobject", "copyobj", "eq", "ne"),
    "PyRunFile": ("get", "set", "delete", "isvalid",
                  "properties", "methods", "class",
                  "isa", "isobject", "copyobj", "eq",
                  "ne"),
    "MexBuild": ("get", "set", "delete", "isvalid",
                 "properties", "methods", "class",
                 "isa", "isobject", "copyobj", "eq",
                 "ne"),
    "MexSetup": ("get", "set", "delete", "isvalid",
                 "properties", "methods", "class",
                 "isa", "isobject", "copyobj", "eq",
                 "ne"),
    "MexExtAll": ("get", "set", "delete", "isvalid",
                  "properties", "methods", "class",
                  "isa", "isobject", "copyobj", "eq",
                  "ne"),
    "MexHost": ("get", "set", "delete", "isvalid",
                "properties", "methods", "class",
                "isa", "isobject", "copyobj", "eq",
                "ne"),
}
# method-syntax injection: plain builtin name to call
INJECT = {
    "ExtLibrary": ("unloadlibrary", "libfunctions",
                   "libfunctionsview"),
    "ExtLibPointer": ("setdatatype",),
    "COMObject": ("registerevent", "unregisterevent",
                  "eventlisteners", "propedit"),
    "PythonEnvironment": ("terminate",),
}
JAVA_METHODS = ("add", "remove", "clear", "size",
                "isEmpty", "contains", "indexOf", "get",
                "length", "hashCode", "charAt",
                "toUpperCase", "toLowerCase", "trim",
                "substring", "equals", "startsWith",
                "endsWith", "replace", "toString")
WRITABLE = {
    "ExtLibPointer": {"Value"},
    "COMObject": {"Position"},
    "MexHost": {"Name"},
    "PythonEnvironment": {"ExecutionMode"},
}
# C types for setdatatype / Value assignment recasting
CTYPES = {
    "char": (1, "s"), "int8": (1, "s"),
    "uint8": (1, "u"), "byte": (1, "u"),
    "short": (2, "s"), "int16": (2, "s"),
    "uint16": (2, "u"), "int": (4, "s"),
    "int32": (4, "s"), "uint32": (4, "u"),
    "float": (4, "f"), "single": (4, "f"),
    "long": (8, "s"), "int64": (8, "s"),
    "uint64": (8, "u"), "double": (8, "f"),
    "voidPtr": (8, "p"), "doublePtr": (8, "p"),
    "int32Ptr": (8, "p"), "charPtr": (8, "p"),
}
CONTROLS = [
    ("Excel.Application", "Microsoft Excel"),
    ("Word.Application", "Microsoft Word"),
    ("PowerPoint.Application", "Microsoft PowerPoint"),
    ("Outlook.Application", "Microsoft Outlook"),
    ("MSFlexGridLib.MSFlexGrid", "Microsoft FlexGrid"),
    ("Shell.Explorer.2", "Microsoft Web Browser"),
]


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "ExternalInterfaces"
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

    S = {"objs": {}, "libs": {}, "classpath": [],
         "next": 765000001, "addr_seq": 0, "pid_seq": 0}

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
        return float(np.asarray(d[k], dtype=float)
                     .ravel()[0])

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

    def cast_c(name, t, values):
        if t not in CTYPES:
            err(name, f"نوع C ناشناخته: {t}")
        size, kind = CTYPES[t]
        v = np.asarray(values, dtype=float).ravel()
        if kind == "f":
            if size == 4:
                return v.astype(np.float32).astype(float)
            return v.copy()
        if kind == "p":
            return v.copy()
        bits = size * 8
        wrapped = np.mod(np.trunc(v), float(2 ** bits))
        if kind == "s":
            wrapped = np.where(wrapped >= 2 ** (bits - 1),
                               wrapped - 2 ** bits, wrapped)
        return wrapped

    def java_hash(s):
        h = 0
        for c in s:
            h = (31 * h + ord(c)) & 0xFFFFFFFF
        return h - 2 ** 32 if h >= 2 ** 31 else h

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

    def alloc_addr():
        S["addr_seq"] += 1
        # simulated address, exact in double (< 2**53)
        return 140000000000.0 + S["addr_seq"] * 4096.0

    def alloc_pid():
        S["pid_seq"] += 1
        return 765000.0 + S["pid_seq"]

    def inject(obj, kind):
        names = list(INJECT.get(kind, ()))
        if kind == "JavaObject":
            for m in JAVA_METHODS:
                if m not in obj.fields:
                    obj.fields.append(m)
                if isinstance(obj.data[0][0].get(m),
                              _mr.FunctionHandle):
                    continue
                body = ("call", "javaMethod",
                        [("str", m), ("var", "self765"),
                         ("cellindex",
                          ("var", "varargin"),
                          [("colon",)])])
                obj.data[0][0][m] = _mr.FunctionHandle(
                    params=["varargin"], body=body,
                    captured={"self765": obj})
        for m in names:
            if m not in obj.fields:
                obj.fields.append(m)
            if isinstance(obj.data[0][0].get(m),
                          _mr.FunctionHandle):
                continue
            body = ("call", m,
                    [("var", "self765"),
                     ("cellindex", ("var", "varargin"),
                      [("colon",)])])
            obj.data[0][0][m] = _mr.FunctionHandle(
                params=["varargin"], body=body,
                captured={"self765": obj})
        return obj

    def refresh(rec):
        d = rec["dict"]
        kind = rec["kind"]
        if kind == "ExtLibrary":
            fns = cell_texts(d.get("Functions")) or []
            d["NumFunctions"] = sc(len(fns))
        elif kind == "ExtLibPointer":
            vals = np.asarray(d.get("Value", empty()),
                              dtype=float)
            size = CTYPES.get(d.get("DataType", "double"),
                              (8, "f"))[0]
            d["NumElements"] = sc(vals.size)
            d["ByteSize"] = sc(vals.size * size)
            d["Alignment"] = sc(size)
            d["IsNull"] = sc(1 if vals.size == 0 else 0)
            if vals.size == 0:
                d["Address"] = sc(0)
            elif num(d, "Address") == 0:
                d["Address"] = sc(alloc_addr())
        elif kind == "JavaObject":
            elems = np.asarray(d.get("Elements", empty()),
                               dtype=float).ravel()
            d["Size"] = sc(elems.size)
            d["ArgSum"] = sc(float(np.sum(elems))
                             if elems.size else 0.0)
            txt = d.get("Text", "")
            d["Length"] = sc(len(txt))
            d["HashCode"] = sc(java_hash(
                txt if txt else d.get("ClassName", "")))
        elif kind == "COMObject":
            events = cell_texts(d.get("EventNames")) or []
            d["NumEvents"] = sc(len(events))
        elif kind == "JavaClassPath":
            entries = cell_texts(d.get("Entries")) or []
            d["NumEntries"] = sc(len(entries))
            d["TotalLength"] = sc(sum(
                len(e) for e in entries))
        elif kind == "PythonEnvironment":
            if num(d, "Terminated"):
                d["Status"] = "terminated"
        elif kind == "MexHost":
            if num(d, "ProcessId") == 0 \
                    and not rec["deleted"]:
                d["ProcessId"] = sc(alloc_pid())
                d["Status"] = "running"
        for k in d:
            if k not in rec["obj"].fields:
                rec["obj"].fields.append(k)
        return rec

    def wrap(obj):
        """Register a step-762 struct as a handle object
        in place; non-External structs pass through."""
        if not is_struct(obj):
            return obj
        d = obj.data[0][0]
        kind = text_of(d.get("Type", ""))
        if kind not in METHODS:
            return obj
        rec = rec_of(obj)
        if rec is not None:
            refresh(rec)
            return rec["obj"]
        rid = S["next"]
        S["next"] += 1
        d["Id"] = sc(float(rid))
        d["Simulated"] = sc(1.0)
        if kind in ("ExtLibPointer", "ExtLibStruct") \
                and num(d, "Address") == 0:
            vals = np.asarray(d.get("Value", d.get(
                "Values", empty())), dtype=float)
            if kind == "ExtLibStruct" or vals.size:
                d["Address"] = sc(alloc_addr())
        if kind == "MexHost" and num(d, "ProcessId") == 0:
            d["ProcessId"] = sc(alloc_pid())
            d["Status"] = "running"
        for k in d:
            if k not in obj.fields:
                obj.fields.append(k)
        inject(obj, kind)
        rec = {"id": rid, "kind": kind, "deleted": False,
               "obj": obj, "dict": obj.data[0][0]}
        S["objs"][rid] = rec
        refresh(rec)
        return obj

    def wrap_result(it, result):
        if isinstance(result, tuple):
            if not result:
                return result
            first = wrap(result[0])
            return multi_out(it, [first, *result[1:]])
        return wrap(result)

    def make(kind, d):
        d = dict(d)
        d["Type"] = kind
        return wrap(struct(d))

    def class_name(rec):
        d = rec["dict"]
        if rec["kind"] == "JavaObject":
            return d.get("ClassName", "JavaObject")
        if rec["kind"] == "COMObject":
            return "COM." + d.get("ProgID", "").replace(
                ".", "_")
        return rec["kind"]

    def prop_names(rec):
        return [k for k in rec["dict"]
                if not isinstance(rec["dict"][k],
                                  _mr.FunctionHandle)]

    def canon_prop(rec, prop):
        for p in prop_names(rec):
            if p.lower() == prop.lower():
                return p
        return prop

    def apply_prop(name, obj, prop, val):
        rec = rec_of(obj)
        d = rec["dict"]
        if prop == "Value" \
                and rec["kind"] == "ExtLibPointer":
            if text_of(val) is not None \
                    and d["DataType"] == "char":
                vals = np.array(
                    [ord(c) for c in val], dtype=float)
            else:
                try:
                    vals = np.asarray(as_array(val),
                                      dtype=float).ravel()
                except Exception:
                    err(name, "Value عددی لازم است")
                if vals.size and not np.all(
                        np.isfinite(vals)):
                    err(name, "Value متناهی باشد")
            d["Value"] = row(cast_c(name, d["DataType"],
                                    vals)) \
                if vals.size else empty()
        elif prop == "Position" \
                and rec["kind"] == "COMObject":
            v = vec(name, val, "Position")
            if v.size != 4:
                err(name, "Position چهارعنصری باشد")
            d["Position"] = row(v)
        elif prop == "Name" and rec["kind"] == "MexHost":
            d["Name"] = text_arg(name, val, "Name",
                                 allow_empty=True)
        elif prop == "ExecutionMode" and rec["kind"] \
                == "PythonEnvironment":
            t = text_arg(name, val, "ExecutionMode")
            if t not in ("InProcess", "OutOfProcess"):
                err(name, "ExecutionMode نامعتبر است")
            d["ExecutionMode"] = t
        else:
            err(name, f"ویژگی '{prop}' فقط‌خواندنی است")
        refresh(rec)
        return rec["obj"]

    # ---------- C shared library registry (D2) ----------
    def lib_key(raw):
        base = raw.replace("\\", "/").rstrip("/") \
            .split("/")[-1]
        for ext in (".dll", ".so", ".dylib"):
            if base.lower().endswith(ext):
                base = base[:-len(ext)]
        if base.startswith("lib") and len(base) > 3 \
                and raw.replace("\\", "/").split("/")[-1] \
                .lower().endswith((".so", ".dylib")):
            base = base[3:]
        return base

    def find_lib(raw):
        rid = S["libs"].get(lib_key(raw)) \
            or S["libs"].get(raw)
        if rid is None:
            return None
        rec = S["objs"].get(rid)
        if rec is None or rec["deleted"] \
                or not num(rec["dict"], "Loaded"):
            return None
        return rec

    def register_lib(rec):
        d = rec["dict"]
        S["libs"][d["LibraryName"]] = rec["id"]
        if d.get("Alias"):
            S["libs"][d["Alias"]] = rec["id"]

    def unregister_lib(rec):
        for k in [k for k, v in S["libs"].items()
                  if v == rec["id"]]:
            del S["libs"][k]

    def loadlibrary(it, a):
        result = delegate("loadlibrary", it, a)
        wrapped = wrap_result(it, result)
        obj = wrapped[0] if isinstance(wrapped, tuple) \
            else wrapped
        rec = rec_of(obj)
        if rec is not None:
            register_lib(rec)
        return wrapped

    def unloadlibrary(it, a):
        if len(a) != 1:
            err("unloadlibrary", "یک ورودی لازم است")
        rec = rec_of(a[0])
        if rec is None and text_of(a[0]) is not None:
            rec = find_lib(a[0])
            if rec is None:
                err("unloadlibrary",
                    "کتابخانه بارگذاری نشده است")
        if rec is None or rec["kind"] != "ExtLibrary":
            return wrap_result(
                it, delegate("unloadlibrary", it, a))
        rec["dict"]["Loaded"] = sc(0)
        rec["dict"]["Unloaded"] = sc(1)
        unregister_lib(rec)
        refresh(rec)
        return rec["obj"]

    def libisloaded(it, a):
        if len(a) != 1:
            err("libisloaded", "یک ورودی لازم است")
        if text_of(a[0]) is not None:
            return sc(1 if find_lib(a[0]) else 0)
        return delegate("libisloaded", it, a)

    def lib_arg(name, v):
        rec = rec_of(v)
        if rec is not None and rec["kind"] == "ExtLibrary":
            return rec["obj"]
        if text_of(v) is not None:
            rec = find_lib(v)
            if rec is None:
                err(name, "کتابخانه بارگذاری نشده است")
            return rec["obj"]
        return v

    def calllib(it, a):
        if len(a) < 2:
            err("calllib", "libname و funcname لازم است")
        lib = lib_arg("calllib", a[0])
        fn = text_of(a[1])
        if fn == "addDoubleRef" and len(a) == 3:
            prec = rec_of(a[2])
            if prec is not None and prec["kind"] \
                    == "ExtLibPointer":
                vals = np.asarray(
                    prec["dict"]["Value"],
                    dtype=float).ravel()
                if vals.size != 1:
                    err("calllib",
                        "اشاره‌گر اسکالر لازم است")
                new = cast_c("calllib",
                             prec["dict"]["DataType"],
                             [2.0 * vals[0]])
                prec["dict"]["Value"] = row(new)
                refresh(prec)
                return sc(new[0])
        return delegate("calllib", it, [lib, *a[1:]])

    def libfunctions(name):
        def fn(it, a):
            if not a:
                err(name, "libname لازم است")
            lib = lib_arg(name, a[0])
            return wrap_result(
                it, delegate(name, it, [lib, *a[1:]]))
        return fn

    def setdatatype(it, a):
        if len(a) < 2:
            err("setdatatype",
                "libpointer و datatype لازم است")
        rec = rec_of(a[0])
        if rec is None or rec["kind"] != "ExtLibPointer":
            err("setdatatype", "libpointer لازم است")
        t = text_arg("setdatatype", a[1], "datatype")
        if t not in CTYPES:
            err("setdatatype", f"نوع C ناشناخته: {t}")
        d = rec["dict"]
        vals = np.asarray(d.get("Value", empty()),
                          dtype=float).ravel()
        d["DataType"] = t
        d["Value"] = row(cast_c("setdatatype", t, vals)) \
            if vals.size else empty()
        if len(a) > 2:
            dims = vec("setdatatype", a[2], "dims")
            if np.any(dims < 0) or np.any(
                    dims != np.rint(dims)):
                err("setdatatype", "dims نامنفی صحیح باشد")
            dims = tuple(int(x) for x in dims)
            if int(np.prod(dims)) != vals.size:
                err("setdatatype",
                    "dims هم‌شمار مقدارها باشد")
            d["Value"] = np.asarray(
                d["Value"], dtype=float).ravel().reshape(
                    dims, order="F")
            d["Dims"] = row(dims)
        refresh(rec)
        return rec["obj"]

    # ---------- Java classpath + methods (D4) ----------
    def classpath_struct(entries, **extra):
        d = {"Entries": cell_of(entries),
             "NumEntries": sc(len(entries)),
             "TotalLength": sc(sum(len(e)
                                   for e in entries)),
             "Dynamic": sc(1), "Static": sc(0)}
        d.update(extra)
        return make("JavaClassPath", d)

    def javaclasspath(it, a):
        if not a:
            return classpath_struct(
                list(S["classpath"]), Static=sc(1))
        t = text_of(a[0])
        if t in ("-dynamic", "-static", "-all"):
            if len(a) != 1:
                err("javaclasspath", "یک ورودی لازم است")
            entries = [] if t == "-static" \
                else list(S["classpath"])
            return classpath_struct(
                entries,
                Dynamic=sc(0 if t == "-static" else 1),
                Static=sc(1 if t in ("-static", "-all")
                          else 0))
        if len(a) != 1:
            err("javaclasspath", "یک ورودی لازم است")
        entries = cell_texts(a[0])
        if entries is None:
            err("javaclasspath",
                "مسیر متن یا سلول متن باشد")
        seen = []
        for e in entries:
            if e not in seen:
                seen.append(e)
        S["classpath"] = list(seen)
        return classpath_struct(seen)

    def javaaddpath(it, a):
        if not a:
            err("javaaddpath", "dpath لازم است")
        entries = cell_texts(a[0])
        if entries is None:
            err("javaaddpath",
                "مسیر متن یا سلول متن باشد")
        at_end = 0
        for extra in a[1:]:
            t = text_arg("javaaddpath", extra, "گزینه")
            if t == "-end":
                at_end = 1
            else:
                err("javaaddpath", f"گزینهٔ ناشناخته: {t}")
        fresh = [e for e in entries
                 if e not in S["classpath"]]
        if at_end:
            S["classpath"].extend(fresh)
        else:
            S["classpath"] = fresh + S["classpath"]
        return classpath_struct(
            entries, Added=sc(1), Removed=sc(0),
            AtEnd=sc(at_end),
            DynamicNumEntries=sc(len(S["classpath"])))

    def javarmpath(it, a):
        if len(a) != 1:
            err("javarmpath", "dpath لازم است")
        entries = cell_texts(a[0])
        if entries is None:
            err("javarmpath",
                "مسیر متن یا سلول متن باشد")
        removed = 0
        for e in entries:
            if e in S["classpath"]:
                S["classpath"].remove(e)
                removed += 1
        return classpath_struct(
            list(S["classpath"]), Added=sc(0),
            Removed=sc(removed), AtEnd=sc(0),
            DynamicNumEntries=sc(len(S["classpath"])))

    JAVA_MATH_NEW = {
        "cbrt": (1, lambda x: math.copysign(
            abs(x[0]) ** (1.0 / 3.0), x[0])),
        "log10": (1, lambda x: math.log10(x[0])),
        "atan2": (2, lambda x: math.atan2(x[0], x[1])),
        "toRadians": (1, lambda x: math.radians(x[0])),
        "toDegrees": (1, lambda x: math.degrees(x[0])),
        "sinh": (1, lambda x: math.sinh(x[0])),
        "cosh": (1, lambda x: math.cosh(x[0])),
        "tanh": (1, lambda x: math.tanh(x[0])),
        "asin": (1, lambda x: math.asin(x[0])),
        "acos": (1, lambda x: math.acos(x[0])),
        "atan": (1, lambda x: math.atan(x[0])),
    }

    def java_method(it, a, edt=False):
        nm = "javaMethodEDT" if edt else "javaMethod"
        if len(a) < 2:
            err(nm, "methodname و classname/object لازم است")
        method = text_arg(nm, a[0], "methodname")
        args = list(a[2:])
        rec = rec_of(a[1])
        if rec is not None and rec["kind"] == "JavaObject":
            d = rec["dict"]
            elems = list(np.asarray(
                d.get("Elements", empty()),
                dtype=float).ravel())
            txt = d.get("Text", "")
            if method == "add":
                if len(args) != 1:
                    err(nm, "add یک ورودی می‌خواهد")
                elems.append(scalar(nm, args[0]))
                d["Elements"] = row(elems)
                refresh(rec)
                return lg(True)
            if method == "remove":
                if len(args) != 1:
                    err(nm, "remove شاخص می‌خواهد")
                idx = int(scalar(nm, args[0], "index"))
                if idx < 0 or idx >= len(elems):
                    err(nm, "شاخص Java صفرمبنا بیرون بازه است")
                gone = elems.pop(idx)
                d["Elements"] = row(elems) if elems \
                    else empty()
                refresh(rec)
                return sc(gone)
            if method == "clear":
                d["Elements"] = empty()
                refresh(rec)
                return rec["obj"]
            if method == "isEmpty":
                return lg(len(elems) == 0)
            if method == "contains":
                if len(args) != 1:
                    err(nm, "contains یک ورودی می‌خواهد")
                return lg(scalar(nm, args[0]) in elems)
            if method == "indexOf" and text_of(
                    args[0] if args else None) is None:
                if len(args) != 1:
                    err(nm, "indexOf یک ورودی می‌خواهد")
                v = scalar(nm, args[0])
                return sc(elems.index(v)
                          if v in elems else -1)
            if method == "toUpperCase":
                return txt.upper()
            if method == "toLowerCase":
                return txt.lower()
            if method == "trim":
                return txt.strip()
            if method == "substring":
                if len(args) not in (1, 2):
                    err(nm, "substring شاخص می‌خواهد")
                begin = int(scalar(nm, args[0], "begin"))
                end = int(scalar(nm, args[1], "end")) \
                    if len(args) == 2 else len(txt)
                if begin < 0 or end < begin \
                        or end > len(txt):
                    err(nm, "شاخص substring بیرون بازه است")
                return txt[begin:end]
            if method == "equals":
                if len(args) != 1:
                    err(nm, "equals یک ورودی می‌خواهد")
                return lg(txt == text_arg(nm, args[0]))
            if method == "startsWith":
                return lg(txt.startswith(
                    text_arg(nm, args[0])))
            if method == "endsWith":
                return lg(txt.endswith(
                    text_arg(nm, args[0])))
            if method == "replace":
                if len(args) != 2:
                    err(nm, "replace دو ورودی می‌خواهد")
                return txt.replace(text_arg(nm, args[0]),
                                   text_arg(nm, args[1]))
            if method == "indexOf":
                return sc(txt.find(text_arg(nm, args[0])))
            if method == "toString":
                return txt if txt else d.get(
                    "ClassName", "")
            if method == "intValue":
                if len(elems) != 1:
                    err(nm, "intValue مقدار اسکالر می‌خواهد")
                return sc(math.trunc(elems[0]))
            # size/get/length/hashCode/charAt/doubleValue
            return delegate(nm, it, a)
        cls = text_of(a[1])
        if cls == "java.lang.Math" \
                and method in JAVA_MATH_NEW:
            need, fn = JAVA_MATH_NEW[method]
            xs = [scalar(nm, v) for v in args]
            if len(xs) != need:
                err(nm, f"Math.{method} {need} ورودی می‌خواهد")
            try:
                return sc(fn(xs))
            except (ValueError, OverflowError):
                err(nm, f"Math.{method} بیرون دامنه است")
        return delegate(nm, it, a)

    # ---------- COM in place + new names (D5) ----------
    def actxserver(it, a, running=False):
        if running and a and text_of(a[0]) is not None:
            for rec in S["objs"].values():
                if rec["kind"] == "COMObject" \
                        and not rec["deleted"] \
                        and rec["dict"].get("ProgID") == a[0] \
                        and num(rec["dict"], "Running"):
                    rec["dict"]["Attached"] = sc(1)
                    refresh(rec)
                    return rec["obj"]
        return wrap_result(it, delegate(
            "actxGetRunningServer" if running
            else "actxserver", it, a))

    def actxcontrol(it, a):
        if not a or len(a) > 3:
            err("actxcontrol", "progID لازم است")
        progid = text_arg("actxcontrol", a[0], "progID")
        if "." not in progid:
            err("actxcontrol", "progID نقطه‌دار باشد")
        position = np.array([[20.0, 20.0, 60.0, 60.0]])
        if len(a) > 1:
            v = vec("actxcontrol", a[1], "position")
            if v.size != 4:
                err("actxcontrol",
                    "position چهارعنصری باشد")
            position = row(v)
        return make("COMObject", {
            "ProgID": progid, "Running": sc(1),
            "Attached": sc(0), "IsExe": sc(0),
            "IsControl": sc(1), "Position": position,
            "NumInterfaces": sc(1), "IsInterface": sc(1),
            "NumEvents": sc(0),
            "EventNames": cell_of([])})

    def actxcontrollist(it, a):
        if a:
            err("actxcontrollist", "ورودی نمی‌گیرد")
        return make("COMControlList", {
            "NumControls": sc(len(CONTROLS)),
            "ProgIDs": cell_of([c[0] for c in CONTROLS]),
            "Names": cell_of([c[1] for c in CONTROLS])})

    def propedit(it, a):
        if len(a) != 1:
            err("propedit", "شیء COM لازم است")
        rec = rec_of(a[0])
        if rec is None or rec["kind"] != "COMObject":
            err("propedit", "شیء COM لازم است")
        return make("COMPropertyInspector", {
            "ProgID": rec["dict"].get("ProgID", ""),
            "Opened": sc(1)})

    def registerevent(it, a, adding=True):
        nm = "registerevent" if adding \
            else "unregisterevent"
        if len(a) < 2:
            err(nm, "object و event لازم است")
        rec = rec_of(a[0])
        if rec is None or rec["kind"] != "COMObject":
            return wrap_result(it, delegate(nm, it, a))
        d = rec["dict"]
        events = cell_texts(d.get("EventNames")) or []
        if isinstance(a[1], CellArray):
            flat = cell_texts(a[1])
            if flat is None or len(flat) % 2:
                err(nm, "سلول جفت رویداد-هندلر لازم است")
            names = flat[::2]
        else:
            names = [text_arg(nm, a[1], "event")]
            if adding and len(a) > 2:
                text_arg(nm, a[2], "handler")
        for event in names:
            if adding:
                if event not in events:
                    events.append(event)
            else:
                if event not in events:
                    err(nm, f"رویداد ثبت‌نشده: {event}")
                events.remove(event)
        d["EventNames"] = cell_of(events)
        refresh(rec)
        return rec["obj"]

    # ---------- Python expanded subset (D6) ----------
    MATH_FUNCS = {
        "sqrt": math.sqrt, "exp": math.exp,
        "log": math.log, "log10": math.log10,
        "log2": math.log2, "sin": math.sin,
        "cos": math.cos, "tan": math.tan,
        "asin": math.asin, "acos": math.acos,
        "atan": math.atan, "atan2": math.atan2,
        "sinh": math.sinh, "cosh": math.cosh,
        "tanh": math.tanh, "floor": math.floor,
        "ceil": math.ceil, "fabs": math.fabs,
        "hypot": math.hypot, "pow": math.pow,
        "gcd": math.gcd, "factorial": math.factorial,
        "degrees": math.degrees,
        "radians": math.radians,
        "copysign": math.copysign,
        "trunc": math.trunc,
    }
    MATH_CONSTS = {"pi": math.pi, "e": math.e,
                   "tau": math.tau, "inf": math.inf,
                   "nan": math.nan}

    def py_eval(name, node, env, modules):
        if isinstance(node, ast.Expression):
            return py_eval(name, node.body, env, modules)
        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool):
                return float(node.value)
            if isinstance(node.value, (int, float)):
                return float(node.value)
            err(name, "ثابت پشتیبانی نمی‌شود")
        if isinstance(node, ast.Name):
            if node.id in env:
                return env[node.id]
            err(name, f"نام ناشناخته: {node.id}")
        if isinstance(node, ast.Attribute) \
                and isinstance(node.value, ast.Name) \
                and node.value.id in modules:
            if node.attr in MATH_CONSTS:
                return MATH_CONSTS[node.attr]
            err(name, f"math.{node.attr} پشتیبانی نمی‌شود")
        if isinstance(node, (ast.List, ast.Tuple)):
            return [py_eval(name, e, env, modules)
                    for e in node.elts]
        if isinstance(node, ast.Subscript):
            seq = py_eval(name, node.value, env, modules)
            idx = py_eval(name, node.slice, env, modules)
            if not isinstance(seq, list):
                err(name, "شاخص فقط روی فهرست عددی است")
            try:
                return seq[int(idx)]
            except IndexError:
                err(name, "شاخص بیرون بازه است")
        if isinstance(node, ast.UnaryOp) and isinstance(
                node.op, (ast.UAdd, ast.USub, ast.Not)):
            v = py_eval(name, node.operand, env, modules)
            if isinstance(node.op, ast.Not):
                return float(not v)
            return v if isinstance(node.op, ast.UAdd) \
                else -v
        if isinstance(node, ast.BoolOp):
            vals = [py_eval(name, v, env, modules)
                    for v in node.values]
            return float(all(vals)
                         if isinstance(node.op, ast.And)
                         else any(vals))
        if isinstance(node, ast.Compare) \
                and len(node.ops) == 1:
            x = py_eval(name, node.left, env, modules)
            y = py_eval(name, node.comparators[0],
                        env, modules)
            ops = {ast.Lt: x < y, ast.LtE: x <= y,
                   ast.Gt: x > y, ast.GtE: x >= y,
                   ast.Eq: x == y, ast.NotEq: x != y}
            if type(node.ops[0]) not in ops:
                err(name, "مقایسه پشتیبانی نمی‌شود")
            return float(ops[type(node.ops[0])])
        if isinstance(node, ast.IfExp):
            branch = node.body if py_eval(
                name, node.test, env, modules) \
                else node.orelse
            return py_eval(name, branch, env, modules)
        if isinstance(node, ast.BinOp):
            x = py_eval(name, node.left, env, modules)
            y = py_eval(name, node.right, env, modules)
            ops = {ast.Add: lambda: x + y,
                   ast.Sub: lambda: x - y,
                   ast.Mult: lambda: x * y,
                   ast.Div: lambda: x / y,
                   ast.FloorDiv: lambda: x // y,
                   ast.Mod: lambda: x % y,
                   ast.Pow: lambda: x ** y}
            fn = ops.get(type(node.op))
            if fn is None:
                err(name, "عملگر پشتیبانی نمی‌شود")
            try:
                return float(fn())
            except (ZeroDivisionError, OverflowError,
                    ValueError, TypeError):
                err(name, "ارزیابی حسابی نامعتبر است")
        if isinstance(node, ast.Call) and not node.keywords:
            args = [py_eval(name, v, env, modules)
                    for v in node.args]
            fn = None
            if isinstance(node.func, ast.Attribute) \
                    and isinstance(node.func.value,
                                   ast.Name) \
                    and node.func.value.id in modules:
                fn = MATH_FUNCS.get(node.func.attr)
                if fn is None:
                    err(name, "math."
                        f"{node.func.attr} پشتیبانی نمی‌شود")
            elif isinstance(node.func, ast.Name):
                nm2 = node.func.id
                if nm2 in MATH_FUNCS and nm2 in env \
                        and env[nm2] == "mathfunc":
                    fn = MATH_FUNCS[nm2]
                elif nm2 in ("sqrt", "exp", "log", "sin",
                             "cos", "abs", "floor",
                             "ceil"):
                    fn = {"abs": abs}.get(
                        nm2, MATH_FUNCS.get(nm2))
                elif nm2 == "sum":
                    fn = lambda v: float(sum(v))
                elif nm2 == "min":
                    fn = lambda *v: float(min(
                        v[0] if len(v) == 1
                        and isinstance(v[0], list) else v))
                elif nm2 == "max":
                    fn = lambda *v: float(max(
                        v[0] if len(v) == 1
                        and isinstance(v[0], list) else v))
                elif nm2 == "len":
                    fn = lambda v: float(len(v))
                elif nm2 == "round":
                    fn = lambda v, nd=0: float(
                        round(v, int(nd)))
                elif nm2 == "int":
                    fn = lambda v: float(math.trunc(v))
                elif nm2 == "float":
                    fn = lambda v: float(v)
            if fn is None:
                err(name, "فقط زیرمجموعهٔ حسابی امن "
                    "پشتیبانی می‌شود")
            try:
                return float(fn(*args))
            except (ValueError, OverflowError,
                    ZeroDivisionError, TypeError):
                err(name, "تابع بیرون دامنه است")
        err(name, "فقط زیرمجموعهٔ حسابی امن پشتیبانی می‌شود")

    def py_exec(name, code, env):
        try:
            tree = ast.parse(code)
        except SyntaxError:
            err(name, "code نامعتبر است")
        if not tree.body:
            err(name, "code ناتهی باشد")
        modules = set()
        assigned = {}
        for stmt in tree.body:
            if isinstance(stmt, ast.Import):
                for alias in stmt.names:
                    if alias.name != "math":
                        err(name, "فقط import math "
                            "پشتیبانی می‌شود")
                    modules.add(alias.asname or "math")
                continue
            if isinstance(stmt, ast.ImportFrom):
                if stmt.module != "math":
                    err(name, "فقط from math import "
                        "پشتیبانی می‌شود")
                for alias in stmt.names:
                    if alias.name in MATH_CONSTS:
                        env[alias.asname or alias.name] = \
                            MATH_CONSTS[alias.name]
                    elif alias.name in MATH_FUNCS:
                        env[alias.asname or alias.name] = \
                            "mathfunc"
                        # call dispatch keys on the
                        # original name via env marker;
                        # aliased imports keep the name
                        if alias.asname and alias.asname \
                                != alias.name:
                            MATH_FUNCS[alias.asname] = \
                                MATH_FUNCS[alias.name]
                    else:
                        err(name, f"math.{alias.name} "
                            "پشتیبانی نمی‌شود")
                continue
            if isinstance(stmt, ast.Assign) \
                    and len(stmt.targets) == 1 \
                    and isinstance(stmt.targets[0],
                                   ast.Name):
                val = py_eval(name, stmt.value, env,
                              modules)
                env[stmt.targets[0].id] = val
                assigned[stmt.targets[0].id] = val
                continue
            if isinstance(stmt, ast.AugAssign) \
                    and isinstance(stmt.target, ast.Name):
                cur = py_eval(name, stmt.target, env,
                              modules)
                rhs = py_eval(name, stmt.value, env,
                              modules)
                node = ast.BinOp(
                    left=ast.Constant(value=cur),
                    op=stmt.op,
                    right=ast.Constant(value=rhs))
                val = py_eval(name, node, env, modules)
                env[stmt.target.id] = val
                assigned[stmt.target.id] = val
                continue
            if isinstance(stmt, ast.Expr):
                py_eval(name, stmt.value, env, modules)
                continue
            err(name, "فقط انتساب حسابی امن پشتیبانی می‌شود")
        return assigned

    def pyrun_args(name, a):
        rest = list(a[1:])
        outputs = []
        if rest and all(text_of(v) is not None
                        for v in rest):
            outputs = [text_arg(name, v, "output")
                       for v in rest]
            rest = []
        while rest and text_of(rest[0]) is not None:
            if len(rest) >= 2 \
                    and text_of(rest[1]) is None \
                    and len(rest) % 2 == 0:
                break
            outputs.append(text_arg(name, rest.pop(0),
                                    "output"))
        env = {}
        for k, v in pairs(name, rest).items():
            env[k] = scalar(name, v, k)
        return outputs, env

    def pyrun(it, a):
        if not a:
            err("pyrun", "code لازم است")
        code = text_arg("pyrun", a[0], "code")
        outputs, env = pyrun_args("pyrun", a)
        assigned = py_exec("pyrun", code, env)
        keys = outputs or list(assigned)
        out = {}
        for k in keys:
            if k not in env or env[k] == "mathfunc":
                err("pyrun", f"خروجی ناموجود: {k}")
            v = env[k]
            out[k] = row(v) if isinstance(v, list) \
                else sc(v)
        return struct(out)

    def pyrunfile(it, a):
        if not a:
            err("pyrunfile", "filename لازم است")
        fn = text_arg("pyrunfile", a[0], "filename")
        if not fn.lower().endswith(".py"):
            err("pyrunfile", "فایل .py لازم است")
        outputs = [text_arg("pyrunfile", v, "output")
                   for v in a[1:]]
        if not os.path.isfile(fn):
            return wrap_result(
                it, delegate("pyrunfile", it, a))
        with open(fn, encoding="utf-8") as fh:
            code = fh.read()
        env = {}
        assigned = py_exec("pyrunfile", code, env)
        d = {"FileName": fn,
             "NumOutputs": sc(len(outputs)),
             "Outputs": cell_of(outputs),
             "Executed": sc(1)}
        for k in outputs or list(assigned):
            if k not in env or env[k] == "mathfunc":
                err("pyrunfile", f"خروجی ناموجود: {k}")
            v = env[k]
            d[k] = row(v) if isinstance(v, list) else sc(v)
        return make("PyRunFile", d)

    def terminate(it, a):
        if len(a) != 1:
            err("terminate", "PythonEnvironment لازم است")
        rec = rec_of(a[0])
        if rec is None or rec["kind"] \
                != "PythonEnvironment":
            return wrap_result(
                it, delegate("terminate", it, a))
        rec["dict"]["Status"] = "terminated"
        rec["dict"]["Terminated"] = sc(1)
        refresh(rec)
        return rec["obj"]

    # ---------- generic object protocol ----------
    def class765(it, a):
        if len(a) == 1 and kind_of(a[0]):
            return class_name(rec_of(a[0]))
        return delegate("class", it, a)

    def isa765(it, a):
        if len(a) == 2 and kind_of(a[0]):
            t = text_of(a[1])
            if t is not None:
                rec = rec_of(a[0])
                names = {class_name(rec), rec["kind"],
                         "handle"}
                if rec["kind"] == "JavaObject":
                    names.add(rec["dict"].get(
                        "ClassName", ""))
                if rec["kind"] == "COMObject":
                    names.add(rec["dict"].get(
                        "ProgID", ""))
                return lg(t in names)
        return delegate("isa", it, a)

    def isobject765(it, a):
        if len(a) == 1 and kind_of(a[0]):
            return lg(True)
        return delegate("isobject", it, a)

    def properties765(it, a):
        if len(a) == 1 and kind_of(a[0]):
            rec = rec_of(a[0])
            refresh(rec)
            return CellArray([[n]
                              for n in prop_names(rec)])
        return delegate("properties", it, a)

    def methods765(it, a):
        if a and kind_of(a[0]):
            return CellArray(
                [[n] for n in METHODS[kind_of(a[0])]])
        return delegate("methods", it, a)

    def get765(it, a):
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
            if t not in d or t in METHODS[rec["kind"]]:
                err("get", f"ویژگی ناشناخته: {t}")
            return d[t]
        return delegate("get", it, a)

    def set765(it, a):
        if a and kind_of(a[0]):
            rec = rec_of(a[0])
            if rec["deleted"]:
                err("set", "شیء حذف شده است")
            if len(a) == 1:
                return CellArray([[n] for n in sorted(
                    WRITABLE.get(rec["kind"], set()))])
            for k, v in pairs("set", a[1:]).items():
                apply_prop("set", rec["obj"],
                           canon_prop(rec, k), v)
            return rec["obj"]
        return delegate("set", it, a)

    def isvalid765(it, a):
        if len(a) == 1 and kind_of(a[0]):
            return lg(not rec_of(a[0])["deleted"])
        return delegate("isvalid", it, a)

    def eq765(it, a):
        if len(a) == 2 and (kind_of(a[0])
                            or kind_of(a[1])):
            return lg(bool(kind_of(a[0]))
                      and bool(kind_of(a[1]))
                      and id_of(a[0]) == id_of(a[1]))
        return delegate("eq", it, a)

    def ne765(it, a):
        if len(a) == 2 and (kind_of(a[0])
                            or kind_of(a[1])):
            return lg(not (bool(kind_of(a[0]))
                           and bool(kind_of(a[1]))
                           and id_of(a[0])
                           == id_of(a[1])))
        return delegate("ne", it, a)

    def delete765(it, a):
        if len(a) == 1 and kind_of(a[0]):
            rec = rec_of(a[0])
            rec["deleted"] = True
            if rec["kind"] == "ExtLibrary":
                rec["dict"]["Loaded"] = sc(0)
                unregister_lib(rec)
            if rec["kind"] == "COMObject":
                rec["dict"]["Running"] = sc(0)
            if rec["kind"] == "MexHost":
                rec["dict"]["Status"] = "terminated"
            return empty()
        return delegate("delete", it, a)

    def copyobj765(it, a):
        if len(a) == 1 and kind_of(a[0]):
            rec = rec_of(a[0])
            d = copy.deepcopy(
                {k: v for k, v in rec["dict"].items()
                 if k not in METHODS[rec["kind"]]
                 and k not in ("Id", "Simulated",
                               "Address", "ProcessId",
                               "Type")})
            if rec["kind"] in ("ExtLibPointer",
                               "ExtLibStruct"):
                d["Address"] = sc(0)
            if rec["kind"] == "MexHost":
                d["ProcessId"] = sc(0)
                d["Status"] = "notloaded"
            return make(rec["kind"], d)
        return delegate("copyobj", it, a)

    def getfield765(it, a):
        if a and kind_of(a[0]) and len(a) >= 2:
            rec = rec_of(a[0])
            if rec["deleted"]:
                err("getfield", "شیء حذف شده است")
            refresh(rec)
            t = text_arg("getfield", a[1], "fieldname")
            d = rec["dict"]
            canon = canon_prop(rec, t)
            if canon in d and canon not in \
                    METHODS[rec["kind"]]:
                return d[canon]
            err("getfield", f"میدان ناشناخته: {t}")
        return delegate("getfield", it, a)

    def setfield765(it, a):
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
            err("extObject", "شیء حذف شده است")
        if prop in METHODS[rec["kind"]]:
            err("extObject",
                f"روش '{prop}' فقط‌خواندنی است")
        canon = canon_prop(rec, prop)
        if canon in WRITABLE.get(rec["kind"], set()):
            apply_prop("extObject", rec["obj"], canon,
                       val)
            return rec["obj"]
        if canon in prop_names(rec) or prop in (
                "Type", "Id"):
            err("extObject",
                f"ویژگی '{prop}' فقط‌خواندنی است")
        err("extObject", f"ویژگی ناشناخته: {prop}")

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
    def wrapped(name):
        def fn(it, a):
            return wrap_result(it, delegate(name, it, a))
        return fn

    NEW = {
        "actxcontrol": actxcontrol,
        "actxcontrollist": actxcontrollist,
        "propedit": propedit,
        "setdatatype": setdatatype,
    }
    HELP_NEW = {
        "actxcontrol": (
            "c = actxcontrol(progID, position)\n"
            "کنترل ActiveX شبیه‌سازی‌شده در پنجرهٔ شکل؛ "
            "کنترل ویندوزی واقعی ساخته نمی‌شود.\n"
            "مثال: c=actxcontrol('MSFlexGridLib."
            "MSFlexGrid',[0 0 200 100]);"
            " s=c.Position(3);"),
        "actxcontrollist": (
            "list = actxcontrollist\n"
            "فهرست کنترل‌های ActiveX شبیه‌سازی‌شده.\n"
            "مثال: l=actxcontrollist();"
            " s=l.NumControls;"),
        "propedit": (
            "propedit(h)\n"
            "بازرس ویژگی COM شبیه‌سازی‌شده؛ پنجره‌ای "
            "باز نمی‌شود.\n"
            "مثال: h=actxserver('Excel.Application');"
            " p=propedit(h); s=p.Opened;"),
        "setdatatype": (
            "setdatatype(p, datatype)\n"
            "تغییر نوع اشاره‌گر libpointer با برش نوع C.\n"
            "مثال: p=libpointer('double',[40000 2]);"
            " setdatatype(p,'int16'); s=p.Value(1);"),
    }
    OVERRIDES = {
        "loadlibrary": loadlibrary,
        "unloadlibrary": unloadlibrary,
        "calllib": calllib,
        "libfunctions": libfunctions("libfunctions"),
        "libfunctionsview": libfunctions(
            "libfunctionsview"),
        "libisloaded": libisloaded,
        "libpointer": wrapped("libpointer"),
        "libstruct": wrapped("libstruct"),
        "isjava": wrapped("isjava"),
        "javaaddpath": javaaddpath,
        "javaArray": wrapped("javaArray"),
        "javachk": wrapped("javachk"),
        "javaclasspath": javaclasspath,
        "javaMethod": lambda it, a: java_method(it, a),
        "javaMethodEDT": lambda it, a: java_method(
            it, a, edt=True),
        "javaObject": wrapped("javaObject"),
        "javaObjectEDT": wrapped("javaObjectEDT"),
        "javarmpath": javarmpath,
        "usejava": wrapped("usejava"),
        "jenv": wrapped("jenv"),
        "JavaEnvironment": wrapped("JavaEnvironment"),
        "actxserver": lambda it, a: actxserver(it, a),
        "actxGetRunningServer": lambda it, a: actxserver(
            it, a, running=True),
        "eventlisteners": wrapped("eventlisteners"),
        "registerevent": lambda it, a: registerevent(
            it, a, True),
        "unregisterevent": lambda it, a: registerevent(
            it, a, False),
        "iscom": wrapped("iscom"),
        "isevent": wrapped("isevent"),
        "isinterface": wrapped("isinterface"),
        "dotnetenv": wrapped("dotnetenv"),
        "NETEnvironment": wrapped("NETEnvironment"),
        "pyenv": wrapped("pyenv"),
        "pyrun": pyrun,
        "pyrunfile": pyrunfile,
        "pyargs": wrapped("pyargs"),
        "PythonEnvironment": wrapped("PythonEnvironment"),
        "terminate": terminate,
        "mex": wrapped("mex"),
        "mexext": wrapped("mexext"),
        "mexhost": wrapped("mexhost"),
        "class": class765, "isa": isa765,
        "isobject": isobject765,
        "properties": properties765,
        "methods": methods765, "get": get765,
        "set": set765, "isvalid": isvalid765,
        "eq": eq765, "ne": ne765, "delete": delete765,
        "copyobj": copyobj765,
        "getfield": getfield765,
        "setfield": setfield765,
    }
    out = {}
    for nm, fn in OVERRIDES.items():
        out[nm] = (fn, ORIG_HELP[nm], ORIG_ARITY[nm],
                   ORIG_CAT.get(nm, cat))
    for nm, fn in NEW.items():
        out[nm] = (fn, HELP_NEW[nm], (-1, 1), cat)
    return out
