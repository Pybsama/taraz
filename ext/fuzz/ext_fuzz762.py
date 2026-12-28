"""گام ۷۶۲ — هستهٔ External Interfaces متلب (لاین ۲).

نامزدها سنجیده شدند: Debug/Profile ده نام سادهٔ مستند
غایب داشت و Simulink core remainder پنج و Tall/Datastore
هشت و Trading Toolbox پنج و Filter Design legacy هشت و
MATLAB Mobile Sensors هفت و Simulink Desktop Real-Time
سه و Simscape base پنج و Model Advisor یک و Simulink
PLC Coder یک و Polyspace یک و Statistics/ML remainder
چهارده و Optimization problem-based پنج و Deep Learning
remainder شش و Unit Test دو نام سادهٔ مستند غایب داشتند
و APIهای NET.addAssembly و py.* و matlab.unittest.* و
Advisor.* نقطه‌دارند؛ هر پانزده گروه رد شدند. GUIDE/UI
dialogs با ۲۶ و Preferences/Environment با ۲۴ نام غایب
نیز واجد شرایط‌اند و برای گام‌های بعد می‌مانند؛ External
Interfaces (رابط‌های بیرونی هستهٔ متلب: C و Java و COM و
.NET و Python و MEX) برگزیده شد که در هیچ فاز پیشین
فازینگ نشده بود: ۴۰ نام سادهٔ مستند غایب پیش از ساخت در
برابر mr.BUILTINS راستی‌آزمایی شد (جمع کل هنگام بررسی
۶۱۰۲ بود و با لاین‌های موازی در حرکت است؛ افزودهٔ این
فایل دقیقاً ۴۰ است). قراردادها از صفحه‌های رسمی
MathWorks خوانده شد: loadlibrary(libname,hfile) و
[notfound,warnings]=loadlibrary(...) و calllib(lib,
func,args) و libisloaded('shrlibsample') و
libpointer/libstruct و فهرست Call Java from MATLAB
(isjava تا jenv) و javaObject('java.util.ArrayList') و
javaMethod('now','java.time.Instant') و
javaaddpath(dpath,'-end') و فهرست Use COM Objects
(actxserver تا isinterface) و h=actxserver(
'Excel.Application') و actxGetRunningServer و
dotnetenv("core") و pyenv/pyrun/pyrunfile/pyargs و
PythonEnvironment و terminate و mex/mexext (mexa64
لینوکس) و mexhost. موتور واقعی نیست: هیچ کتابخانهٔ C و
JVM و COM و .NET و مفسر Python و کامپایلر MEX در کار
نیست؛ هستهٔ تحلیلی درحافظه است (برش و پیچش نوع‌های C و
تراز و پدینگ ساختار C، هش رشتهٔ Java با h=31h+c و
توابع Math و ArrayList، شمار رویدادهای COM، ارزیابی
امن زیرمجموعهٔ حسابی pyrun، نام‌گذاری خروجی MEX) و این
مرز در D1 تا D8 ثبت است و هیچ عددی ساخته نشد. سیم‌کشی
با glob خودکار ext_*.py در mr.py است؛ mr.py دست نخورد
و وابستگی تازه‌ای افزوده نشد.
"""

import ast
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
    cat = "ExternalInterfaces"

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

    def fields_of(name, v, types=None):
        if not (isinstance(v, StructArray) and v.size == 1
                and "Type" in v.fields):
            err(name, "شیء External Interfaces لازم است")
        d = v.data[0][0]
        if types and d["Type"] not in types:
            err(name, f"نوع {d['Type']} اینجا مجاز نیست")
        return d

    def num(d, k, default=0.0):
        if k not in d:
            return default
        return float(np.asarray(d[k], dtype=float).ravel()[0])

    def type_of(v):
        if isinstance(v, StructArray) and v.size == 1 \
                and "Type" in v.fields:
            return v.data[0][0]["Type"]
        return None

    # ---------- C type marshalling core ----------
    # name -> (bytes, kind) kind: s signed, u unsigned,
    # f float, p pointer
    CTYPES = {
        "char": (1, "s"), "int8": (1, "s"),
        "uint8": (1, "u"), "byte": (1, "u"),
        "short": (2, "s"), "int16": (2, "s"),
        "uint16": (2, "u"),
        "int": (4, "s"), "int32": (4, "s"),
        "uint32": (4, "u"), "float": (4, "f"),
        "single": (4, "f"),
        "long": (8, "s"), "int64": (8, "s"),
        "uint64": (8, "u"), "double": (8, "f"),
        "voidPtr": (8, "p"), "doublePtr": (8, "p"),
        "int32Ptr": (8, "p"), "charPtr": (8, "p"),
    }

    def ctype(name, t):
        if t not in CTYPES:
            err(name, f"نوع C ناشناخته: {t}")
        return CTYPES[t]

    def cast_c(name, t, values):
        size, kind = ctype(name, t)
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

    def align_up(x, a):
        return int(math.ceil(x / a) * a) if a else int(x)

    SAMPLE_FNS = ["addDouble", "multiplyShort",
                  "scaleArray", "dotProduct", "normArray",
                  "addStructFields", "stringToUpper",
                  "addDoubleRef"]

    def lib_name(raw):
        base = raw.replace("\\", "/").rstrip("/").split("/")[-1]
        for ext in (".dll", ".so", ".dylib"):
            if base.lower().endswith(ext):
                base = base[:-len(ext)]
        if base.startswith("lib") and len(base) > 3 \
                and raw.replace("\\", "/").split("/")[-1] \
                .lower().endswith((".so", ".dylib")):
            base = base[3:]
        return base

    def library_dict(name, alias, header, functions,
                     loaded=1):
        return {"Type": "ExtLibrary",
                "LibraryName": name,
                "Alias": alias or name,
                "Header": header,
                "Loaded": sc(loaded),
                "NumFunctions": sc(len(functions)),
                "Functions": cell_of(functions)}

    def as_library(name, v):
        if isinstance(v, StructArray):
            return fields_of(name, v, ("ExtLibrary",))
        t = text(name, v, "نام کتابخانه")
        return library_dict(lib_name(t), "", t + ".h",
                            list(SAMPLE_FNS), loaded=0)

    # ---------- C shared library ----------
    def loadlibrary(it, a):
        if not a:
            err("loadlibrary", "libname لازم است")
        raw = text("loadlibrary", a[0], "libname")
        name = lib_name(raw)
        if not name:
            err("loadlibrary", "libname ناتهی باشد")
        header = name + ".h"
        rest = list(a[1:])
        if rest and text_of(rest[0]) is not None \
                and rest[0] not in ("alias", "Functions",
                                    "addheader", "includepath",
                                    "mfilename", "thunkfilename",
                                    "prototype"):
            header = text("loadlibrary", rest.pop(0), "hfile")
        alias, functions = "", list(SAMPLE_FNS)
        for k, v in pairs("loadlibrary", rest).items():
            if k == "alias":
                alias = text("loadlibrary", v, "alias")
            elif k == "Functions":
                functions = cell_texts(v)
                if not functions:
                    err("loadlibrary",
                        "Functions فهرست متن باشد")
            elif k in ("addheader", "includepath",
                       "mfilename", "thunkfilename",
                       "prototype"):
                text("loadlibrary", v, k)
            else:
                err("loadlibrary", f"گزینهٔ ناشناخته: {k}")
        lib = struct(library_dict(name, alias, header,
                                  functions))
        return multi_out(it, [lib, cell_of([]),
                              cell_of([])])

    def unloadlibrary(it, a):
        if len(a) != 1:
            err("unloadlibrary", "یک ورودی لازم است")
        d = as_library("unloadlibrary", a[0])
        out = dict(d)
        out["Loaded"] = sc(0)
        out["Unloaded"] = sc(1)
        return struct(out)

    def libisloaded(it, a):
        if len(a) != 1:
            err("libisloaded", "یک ورودی لازم است")
        if isinstance(a[0], StructArray):
            d = fields_of("libisloaded", a[0],
                          ("ExtLibrary",))
            return sc(num(d, "Loaded"))
        text("libisloaded", a[0], "libname")
        # stateless simulation: no registry (D2)
        return sc(0)

    def libfunctions(it, a, view=False):
        nm = "libfunctionsview" if view else "libfunctions"
        if not a:
            err(nm, "libname لازم است")
        d = as_library(nm, a[0])
        full = 0
        for extra in a[1:]:
            t = text(nm, extra, "گزینه")
            if t == "-full":
                full = 1
            else:
                err(nm, f"گزینهٔ ناشناخته: {t}")
        fns = cell_texts(d["Functions"]) or []
        return struct({"Type": "ExtLibFunctions",
                       "LibraryName": d["LibraryName"],
                       "NumFunctions": sc(len(fns)),
                       "Functions": cell_of(fns),
                       "Full": sc(full),
                       "Opened": sc(1 if view else 0)})

    def libpointer(it, a):
        if not a:
            err("libpointer", "datatype لازم است")
        t = text("libpointer", a[0], "datatype")
        size, _ = ctype("libpointer", t)
        if len(a) == 1:
            return struct({"Type": "ExtLibPointer",
                           "DataType": t,
                           "Value": np.empty((0, 0)),
                           "NumElements": sc(0),
                           "ByteSize": sc(0),
                           "Alignment": sc(size),
                           "IsNull": sc(1),
                           "Address": sc(0)})
        if len(a) != 2:
            err("libpointer", "datatype و value لازم است")
        if text_of(a[1]) is not None and t == "char":
            vals = np.array([ord(c) for c in a[1]],
                            dtype=float)
        else:
            vals = vec("libpointer", a[1], "value")
        cast = cast_c("libpointer", t, vals)
        return struct({"Type": "ExtLibPointer",
                       "DataType": t,
                       "Value": row(cast),
                       "NumElements": sc(len(cast)),
                       "ByteSize": sc(len(cast) * size),
                       "Alignment": sc(size),
                       "IsNull": sc(0),
                       "Address": sc(0)})

    def libstruct(it, a):
        if len(a) < 2:
            err("libstruct",
                "structtype و mlstruct لازم است")
        stype = text("libstruct", a[0], "structtype")
        if not (isinstance(a[1], StructArray)
                and a[1].size == 1):
            err("libstruct", "mlstruct ساختار اسکالر باشد")
        src = a[1].data[0][0]
        fields = list(a[1].fields)
        types = ["double"] * len(fields)
        for k, v in pairs("libstruct", list(a[2:])).items():
            if k == "Types":
                types = cell_texts(v)
                if not types or len(types) != len(fields):
                    err("libstruct",
                        "Types هم‌شمار فیلدها باشد")
            else:
                err("libstruct", f"گزینهٔ ناشناخته: {k}")
        offsets, sizes, values = [], [], []
        offset, max_align, raw = 0, 1, 0
        for f, t in zip(fields, types):
            size, _ = ctype("libstruct", t)
            vals = vec("libstruct", src[f], f)
            align = min(size, 8)
            max_align = max(max_align, align)
            offset = align_up(offset, align)
            offsets.append(offset)
            sizes.append(len(vals) * size)
            raw += len(vals) * size
            offset += len(vals) * size
            values.extend(cast_c("libstruct", t, vals))
        total = align_up(offset, max_align)
        return struct({"Type": "ExtLibStruct",
                       "StructType": stype,
                       "NumFields": sc(len(fields)),
                       "FieldNames": cell_of(fields),
                       "FieldTypes": cell_of(types),
                       "FieldOffsets": row(offsets),
                       "FieldSizes": row(sizes),
                       "Values": row(values),
                       "ByteSize": sc(total),
                       "PaddingBytes": sc(total - raw),
                       "Alignment": sc(max_align),
                       "IsNull": sc(0),
                       "Address": sc(0)})

    def calllib(it, a):
        if len(a) < 2:
            err("calllib", "libname و funcname لازم است")
        d = as_library("calllib", a[0])
        fn = text("calllib", a[1], "funcname")
        args = list(a[2:])
        known = cell_texts(d["Functions"]) or []
        if fn not in known and fn not in SAMPLE_FNS:
            err("calllib", f"تابع ناشناخته: {fn}")
        if fn == "addDouble":
            if len(args) != 2:
                err("calllib", "addDouble دو ورودی می‌خواهد")
            return sc(scalar("calllib", args[0])
                      + scalar("calllib", args[1]))
        if fn == "multiplyShort":
            if len(args) != 2:
                err("calllib",
                    "multiplyShort دو ورودی می‌خواهد")
            prod = scalar("calllib", args[0]) \
                * scalar("calllib", args[1])
            return sc(cast_c("calllib", "int16", [prod])[0])
        if fn == "scaleArray":
            if len(args) != 2:
                err("calllib", "scaleArray دو ورودی می‌خواهد")
            return row(vec("calllib", args[0])
                       * scalar("calllib", args[1]))
        if fn == "dotProduct":
            if len(args) != 2:
                err("calllib", "dotProduct دو ورودی می‌خواهد")
            x = vec("calllib", args[0])
            y = vec("calllib", args[1])
            if x.size != y.size:
                err("calllib", "بردارها هم‌اندازه باشند")
            return sc(float(np.dot(x, y)))
        if fn == "normArray":
            if len(args) != 1:
                err("calllib", "normArray یک ورودی می‌خواهد")
            return sc(float(np.linalg.norm(
                vec("calllib", args[0]))))
        if fn == "addStructFields":
            if len(args) != 1:
                err("calllib",
                    "addStructFields یک ورودی می‌خواهد")
            sd = fields_of("calllib", args[0],
                           ("ExtLibStruct",))
            return sc(float(np.sum(np.asarray(
                sd["Values"], dtype=float))))
        if fn == "addDoubleRef":
            if len(args) != 1:
                err("calllib", "addDoubleRef یک ورودی می‌خواهد")
            pd = fields_of("calllib", args[0],
                           ("ExtLibPointer",))
            vals = np.asarray(pd["Value"], dtype=float)
            if vals.size != 1:
                err("calllib", "اشاره‌گر اسکالر لازم است")
            return sc(2.0 * float(vals.ravel()[0]))
        if fn == "stringToUpper":
            if len(args) != 1:
                err("calllib", "stringToUpper یک ورودی می‌خواهد")
            return text("calllib", args[0]).upper()
        err("calllib", f"تابع شبیه‌سازی‌نشده: {fn}")

    # ---------- Java core ----------
    def java_hash(s):
        h = 0
        for c in s:
            h = (31 * h + ord(c)) & 0xFFFFFFFF
        return h - 2 ** 32 if h >= 2 ** 31 else h

    def java_object(it, a, edt=False):
        nm = "javaObjectEDT" if edt else "javaObject"
        if not a:
            err(nm, "classname لازم است")
        cls = text(nm, a[0], "classname")
        args = list(a[1:])
        nums, txt = [], ""
        for v in args:
            t = text_of(v)
            if t is not None:
                txt = t
            else:
                nums.extend(vec(nm, v, "آرگومان"))
        d = {"Type": "JavaObject",
             "ClassName": cls,
             "NumArgs": sc(len(args)),
             "Elements": row(nums),
             "Size": sc(len(nums)),
             "ArgSum": sc(sum(nums)),
             "Text": txt,
             "Length": sc(len(txt)),
             "HashCode": sc(java_hash(txt if txt else cls)),
             "OnEDT": sc(1 if edt else 0)}
        if cls == "java.lang.String" and not txt and args:
            err(nm, "java.lang.String متن می‌خواهد")
        return struct(d)

    JAVA_MATH = {
        "sqrt": lambda x: math.sqrt(x[0]),
        "pow": lambda x: x[0] ** x[1],
        "max": lambda x: max(x),
        "min": lambda x: min(x),
        "abs": lambda x: abs(x[0]),
        "sin": lambda x: math.sin(x[0]),
        "cos": lambda x: math.cos(x[0]),
        "exp": lambda x: math.exp(x[0]),
        "log": lambda x: math.log(x[0]),
        "floor": lambda x: math.floor(x[0]),
        "ceil": lambda x: math.ceil(x[0]),
        "round": lambda x: math.floor(x[0] + 0.5),
        "signum": lambda x: float(np.sign(x[0])),
        "hypot": lambda x: math.hypot(x[0], x[1]),
    }

    def java_method(it, a, edt=False):
        nm = "javaMethodEDT" if edt else "javaMethod"
        if len(a) < 2:
            err(nm, "methodname و classname/object لازم است")
        method = text(nm, a[0], "methodname")
        args = list(a[2:])
        if isinstance(a[1], StructArray):
            d = fields_of(nm, a[1], ("JavaObject",))
            elems = np.asarray(d["Elements"],
                               dtype=float).ravel()
            if method == "size":
                return sc(num(d, "Size"))
            if method == "get":
                if len(args) != 1:
                    err(nm, "get شاخص می‌خواهد")
                idx = int(scalar(nm, args[0], "index"))
                if idx < 0 or idx >= len(elems):
                    err(nm, "شاخص Java صفرمبنا بیرون بازه است")
                return sc(elems[idx])
            if method == "length":
                return sc(num(d, "Length"))
            if method == "hashCode":
                return sc(num(d, "HashCode"))
            if method == "charAt":
                if len(args) != 1:
                    err(nm, "charAt شاخص می‌خواهد")
                idx = int(scalar(nm, args[0], "index"))
                txt = d["Text"]
                if idx < 0 or idx >= len(txt):
                    err(nm, "شاخص Java صفرمبنا بیرون بازه است")
                return sc(ord(txt[idx]))
            if method == "doubleValue":
                if len(elems) != 1:
                    err(nm, "doubleValue مقدار اسکالر می‌خواهد")
                return sc(elems[0])
            err(nm, f"متد شبیه‌سازی‌نشده: {method}")
        cls = text(nm, a[1], "classname")
        if cls == "java.lang.Math":
            if method not in JAVA_MATH:
                err(nm, f"Math.{method} شبیه‌سازی نشده است")
            xs = [scalar(nm, v) for v in args]
            need = 2 if method in ("pow", "hypot") else 1
            if method in ("max", "min"):
                need = 2
            if len(xs) != need:
                err(nm, f"Math.{method} {need} ورودی می‌خواهد")
            try:
                return sc(JAVA_MATH[method](xs))
            except (ValueError, OverflowError):
                err(nm, f"Math.{method} بیرون دامنه است")
        if cls == "java.lang.String" \
                and method == "valueOf":
            if len(args) != 1:
                err(nm, "valueOf یک ورودی می‌خواهد")
            return repr(scalar(nm, args[0]))
        err(nm, f"کلاس شبیه‌سازی‌نشده: {cls}")

    JAVA_TYPES = {"boolean": 1, "byte": 1, "char": 2,
                  "short": 2, "int": 4, "float": 4,
                  "long": 8, "double": 8}

    def java_array(it, a):
        if len(a) < 2:
            err("javaArray", "classname و dims لازم است")
        cls = text("javaArray", a[0], "classname")
        short = cls.rsplit(".", 1)[-1]
        if len(a) == 2:
            dims = vec("javaArray", a[1], "dims")
        else:
            dims = np.array([scalar("javaArray", v)
                             for v in a[1:]])
        if np.any(dims < 0) or np.any(dims != np.rint(dims)):
            err("javaArray", "dims نامنفی صحیح باشد")
        count = int(np.prod(dims)) if dims.size else 0
        elem = JAVA_TYPES.get(short, 8)
        data = np.zeros((int(dims[0]), int(dims[1]))) \
            if dims.size == 2 else row(np.zeros(count))
        return struct({"Type": "JavaArray",
                       "ClassName": cls,
                       "Dims": row(dims),
                       "NumElements": sc(count),
                       "ElementBytes": sc(elem),
                       "ByteSize": sc(count * elem),
                       "Data": data})

    def path_entries(name, v):
        entries = cell_texts(v)
        if entries is None:
            err(name, "مسیر متن یا سلول متن باشد")
        return entries

    def javaclasspath(it, a):
        entries, dynamic, static = [], 0, 0
        if a:
            t = text_of(a[0])
            if t in ("-dynamic", "-static", "-all"):
                dynamic = 1 if t in ("-dynamic", "-all") else 0
                static = 1 if t in ("-static", "-all") else 0
                if len(a) != 1:
                    err("javaclasspath", "یک ورودی لازم است")
            else:
                if len(a) != 1:
                    err("javaclasspath", "یک ورودی لازم است")
                entries = path_entries("javaclasspath", a[0])
                dynamic = 1
        return struct({"Type": "JavaClassPath",
                       "Entries": cell_of(entries),
                       "NumEntries": sc(len(entries)),
                       "TotalLength": sc(sum(
                           len(e) for e in entries)),
                       "Dynamic": sc(dynamic),
                       "Static": sc(static)})

    def java_path_change(name, a, adding):
        if not a:
            err(name, "dpath لازم است")
        entries = path_entries(name, a[0])
        at_end = 0
        for extra in a[1:]:
            t = text(name, extra, "گزینه")
            if adding and t == "-end":
                at_end = 1
            else:
                err(name, f"گزینهٔ ناشناخته: {t}")
        return struct({"Type": "JavaClassPath",
                       "Entries": cell_of(entries),
                       "NumEntries": sc(len(entries)),
                       "TotalLength": sc(sum(
                           len(e) for e in entries)),
                       "Added": sc(1 if adding else 0),
                       "Removed": sc(0 if adding else 1),
                       "AtEnd": sc(at_end),
                       "Dynamic": sc(1),
                       "Static": sc(0)})

    JAVA_FEATURES = ("jvm", "awt", "swing", "desktop",
                     "mwt")

    def usejava(it, a):
        if len(a) != 1:
            err("usejava", "یک ویژگی لازم است")
        f = text("usejava", a[0], "feature")
        if f not in JAVA_FEATURES:
            err("usejava", f"ویژگی ناشناخته: {f}")
        return sc(1)

    def javachk(it, a):
        if len(a) != 1:
            err("javachk", "یک ویژگی لازم است")
        f = text("javachk", a[0], "feature")
        if f not in JAVA_FEATURES:
            err("javachk", f"ویژگی ناشناخته: {f}")
        return struct({"Type": "JavaCheck",
                       "Feature": f,
                       "Supported": sc(1),
                       "Message": ""})

    def jenv(it, a):
        version, config = "", "factory"
        if a:
            if len(a) != 1:
                err("jenv", "یک ورودی لازم است")
            t = text("jenv", a[0], "version")
            if t == "factory":
                config = "factory"
            else:
                version, config = t, "custom"
        return struct({"Type": "JavaEnvironment",
                       "Version": version,
                       "Home": "",
                       "Status": "notloaded",
                       "Configuration": config})

    # ---------- COM / .NET core ----------
    def com_dict(progid, running=1, attached=0, exe=0,
                 events=None):
        events = list(events or [])
        return {"Type": "COMObject",
                "ProgID": progid,
                "Running": sc(running),
                "Attached": sc(attached),
                "IsExe": sc(exe),
                "NumInterfaces": sc(1),
                "IsInterface": sc(1),
                "NumEvents": sc(len(events)),
                "EventNames": cell_of(events)}

    def actxserver(it, a, running=False):
        nm = "actxGetRunningServer" if running \
            else "actxserver"
        if not a or len(a) > 2:
            err(nm, "ProgID لازم است")
        progid = text(nm, a[0], "ProgID")
        if "." not in progid:
            err(nm, "ProgID نقطه‌دار باشد")
        exe = 1 if progid.endswith(".Application") else 0
        if len(a) == 2:
            text(nm, a[1], "sysname")
            exe = 1
        return struct(com_dict(progid, attached=running,
                               exe=exe))

    def registerevent(it, a, adding=True):
        nm = "registerevent" if adding \
            else "unregisterevent"
        if len(a) < 2:
            err(nm, "object و event لازم است")
        d = fields_of(nm, a[0], ("COMObject",))
        event = text(nm, a[1], "event")
        if adding and len(a) > 2:
            text(nm, a[2], "handler")
        events = cell_texts(d["EventNames"]) or []
        if adding:
            if event not in events:
                events.append(event)
        else:
            if event not in events:
                err(nm, f"رویداد ثبت‌نشده: {event}")
            events.remove(event)
        out = dict(d)
        out["NumEvents"] = sc(len(events))
        out["EventNames"] = cell_of(events)
        return struct(out)

    def eventlisteners(it, a):
        if len(a) != 1:
            err("eventlisteners", "object لازم است")
        d = fields_of("eventlisteners", a[0],
                      ("COMObject",))
        events = cell_texts(d["EventNames"]) or []
        return struct({"Type": "COMEventListeners",
                       "ProgID": d["ProgID"],
                       "NumEvents": sc(len(events)),
                       "EventNames": cell_of(events)})

    def dotnetenv(it, a):
        runtime, version = "core", ""
        rest = list(a)
        if rest and text_of(rest[0]) in ("core",
                                         "framework"):
            runtime = rest.pop(0)
        for k, v in pairs("dotnetenv", rest).items():
            if k == "Version":
                version = text("dotnetenv", v, "Version")
            elif k == "Frameworks":
                cell_texts(v)
            else:
                err("dotnetenv", f"گزینهٔ ناشناخته: {k}")
        return struct({"Type": "NETEnvironment",
                       "Runtime": runtime,
                       "Version": version,
                       "Status": "notloaded"})

    # ---------- Python core ----------
    def pyenv(it, a):
        version, mode = "", "InProcess"
        for k, v in pairs("pyenv", list(a)).items():
            if k == "Version":
                version = text("pyenv", v, "Version")
            elif k == "ExecutionMode":
                mode = text("pyenv", v, "ExecutionMode")
                if mode not in ("InProcess",
                                "OutOfProcess"):
                    err("pyenv",
                        "ExecutionMode نامعتبر است")
            else:
                err("pyenv", f"گزینهٔ ناشناخته: {k}")
        return struct({"Type": "PythonEnvironment",
                       "Version": version,
                       "ExecutionMode": mode,
                       "Status": "notloaded",
                       "ProcessName": "",
                       "Terminated": sc(0)})

    def terminate(it, a):
        if len(a) != 1:
            err("terminate", "PythonEnvironment لازم است")
        d = fields_of("terminate", a[0],
                      ("PythonEnvironment",))
        out = dict(d)
        out["Status"] = "terminated"
        out["Terminated"] = sc(1)
        return struct(out)

    def pyargs(it, a):
        kv = pairs("pyargs", list(a))
        keys = list(kv)
        values = [scalar("pyargs", kv[k], k) for k in keys]
        return struct({"Type": "PyArgs",
                       "NumKwargs": sc(len(keys)),
                       "Keys": cell_of(keys),
                       "Values": row(values)})

    PY_FUNCS = {"sqrt": math.sqrt, "exp": math.exp,
                "log": math.log, "sin": math.sin,
                "cos": math.cos, "abs": abs,
                "floor": math.floor, "ceil": math.ceil}

    def py_eval(name, node, env):
        if isinstance(node, ast.Expression):
            return py_eval(name, node.body, env)
        if isinstance(node, ast.Constant) \
                and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.Name):
            if node.id not in env:
                err(name, f"نام ناشناخته: {node.id}")
            return env[node.id]
        if isinstance(node, ast.UnaryOp) \
                and isinstance(node.op,
                               (ast.UAdd, ast.USub)):
            v = py_eval(name, node.operand, env)
            return v if isinstance(node.op, ast.UAdd) else -v
        if isinstance(node, ast.BinOp):
            x = py_eval(name, node.left, env)
            y = py_eval(name, node.right, env)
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
                    ValueError):
                err(name, "ارزیابی حسابی نامعتبر است")
        if isinstance(node, ast.Call) \
                and isinstance(node.func, ast.Name) \
                and node.func.id in PY_FUNCS \
                and len(node.args) == 1 \
                and not node.keywords:
            try:
                return float(PY_FUNCS[node.func.id](
                    py_eval(name, node.args[0], env)))
            except (ValueError, OverflowError):
                err(name, "تابع بیرون دامنه است")
        err(name, "فقط زیرمجموعهٔ حسابی امن پشتیبانی می‌شود")

    def pyrun(it, a):
        if not a:
            err("pyrun", "code لازم است")
        code = text("pyrun", a[0], "code")
        rest = list(a[1:])
        outputs = []
        if rest and all(text_of(v) is not None
                        for v in rest):
            outputs = [text("pyrun", v, "output")
                       for v in rest]
            rest = []
        while rest and text_of(rest[0]) is not None:
            # a text followed by a number with an even
            # remainder starts the name-value pairs
            if len(rest) >= 2 \
                    and text_of(rest[1]) is None \
                    and len(rest) % 2 == 0:
                break
            outputs.append(text("pyrun", rest.pop(0),
                                "output"))
        env = {}
        for k, v in pairs("pyrun", rest).items():
            env[k] = scalar("pyrun", v, k)
        assigned = {}
        try:
            tree = ast.parse(code)
        except SyntaxError:
            err("pyrun", "code نامعتبر است")
        if not tree.body:
            err("pyrun", "code ناتهی باشد")
        for stmt in tree.body:
            if not (isinstance(stmt, ast.Assign)
                    and len(stmt.targets) == 1
                    and isinstance(stmt.targets[0],
                                   ast.Name)):
                err("pyrun",
                    "فقط انتساب حسابی امن پشتیبانی می‌شود")
            val = py_eval("pyrun", stmt.value, env)
            env[stmt.targets[0].id] = val
            assigned[stmt.targets[0].id] = val
        keys = outputs or list(assigned)
        out = {}
        for k in keys:
            if k not in env:
                err("pyrun", f"خروجی ناموجود: {k}")
            out[k] = sc(env[k])
        return struct(out)

    def pyrunfile(it, a):
        if not a:
            err("pyrunfile", "filename لازم است")
        fn = text("pyrunfile", a[0], "filename")
        if not fn.lower().endswith(".py"):
            err("pyrunfile", "فایل .py لازم است")
        outputs = [text("pyrunfile", v, "output")
                   for v in a[1:]]
        return struct({"Type": "PyRunFile",
                       "FileName": fn,
                       "NumOutputs": sc(len(outputs)),
                       "Outputs": cell_of(outputs),
                       "Executed": sc(0)})

    # ---------- MEX core ----------
    def mex(it, a):
        if not a:
            err("mex", "sourcefile لازم است")
        sources, output, setup = [], "", 0
        i = 0
        while i < len(a):
            t = text("mex", a[i], "آرگومان mex")
            if t == "-setup":
                setup = 1
            elif t == "-output":
                i += 1
                if i >= len(a):
                    err("mex", "-output نام می‌خواهد")
                output = text("mex", a[i], "output")
            elif t.startswith("-"):
                pass  # compiler flags recorded only
            elif re.search(r"\.(c|cpp|cxx|cc|f|f90|for)$",
                           t, re.I):
                sources.append(t)
            else:
                err("mex", f"فایل منبع نامعتبر: {t}")
            i += 1
        if setup and not sources:
            return struct({"Type": "MexSetup",
                           "Setup": sc(1),
                           "Built": sc(0),
                           "NumSources": sc(0)})
        if not sources:
            err("mex", "فایل منبع لازم است")
        if not output:
            output = re.sub(r"\.[^.]+$", "",
                            sources[0].replace("\\", "/")
                            .split("/")[-1])
        return struct({"Type": "MexBuild",
                       "SourceFile": sources[0],
                       "NumSources": sc(len(sources)),
                       "OutputName": output,
                       "OutputFile": output + ".mexa64",
                       "Extension": "mexa64",
                       "Built": sc(1),
                       "Setup": sc(setup)})

    def mexext(it, a):
        if not a:
            return "mexa64"
        if len(a) == 1 and text_of(a[0]) == "all":
            return struct({"Type": "MexExtAll",
                           "NumPlatforms": sc(3),
                           "Linux": "mexa64",
                           "Windows": "mexw64",
                           "Mac": "mexmaca64"})
        err("mexext", "گزینهٔ ناشناخته است")

    def mexhost(it, a):
        name = ""
        if a:
            if len(a) != 1:
                err("mexhost", "یک ورودی لازم است")
            name = text("mexhost", a[0], "name")
        return struct({"Type": "MexHost",
                       "Name": name,
                       "Status": "notloaded",
                       "ProcessId": sc(0)})

    def is_kind(kind):
        def fn(it, a):
            if len(a) != 1:
                err(kind, "یک ورودی لازم است")
            t = type_of(a[0])
            if kind == "isjava":
                return sc(1 if t in ("JavaObject",
                                     "JavaArray") else 0)
            if kind == "iscom":
                return sc(1 if t == "COMObject" else 0)
            if kind == "isevent":
                return sc(1 if t == "COMEventListeners"
                          else 0)
            if kind == "isinterface":
                if t != "COMObject":
                    return sc(0)
                return sc(num(a[0].data[0][0],
                              "IsInterface"))
            return sc(0)
        return fn

    DESC = {}
    EX = {}

    def reg(name, fn, desc, ex, arity=(-1, 1)):
        DESC[name] = desc
        EX[name] = ex
        return fn, arity

    FNS = {}
    FNS["loadlibrary"] = reg(
        "loadlibrary", loadlibrary,
        "بارگذاری کتابخانهٔ C شبیه‌سازی‌شده.",
        "lib=loadlibrary('shrlibsample','shrlibsample.h');"
        " s=lib.NumFunctions;", (-1, 3))
    FNS["unloadlibrary"] = reg(
        "unloadlibrary", unloadlibrary,
        "تخلیهٔ کتابخانهٔ شبیه‌سازی‌شده؛ ساختار تازه برمی‌گردد.",
        "lib=loadlibrary('shrlibsample');"
        " u=unloadlibrary(lib); s=u.Loaded;", (1, 1))
    FNS["calllib"] = reg(
        "calllib", calllib,
        "فراخوانی تابع کتابخانهٔ نمونهٔ شبیه‌سازی‌شده.",
        "lib=loadlibrary('shrlibsample');"
        " s=calllib(lib,'addDouble',2,3);", (-1, 1))
    FNS["libfunctions"] = reg(
        "libfunctions", lambda it, a: libfunctions(it, a),
        "فهرست توابع کتابخانهٔ شبیه‌سازی‌شده.",
        "lib=loadlibrary('shrlibsample');"
        " f=libfunctions(lib); s=f.NumFunctions;", (-1, 1))
    FNS["libfunctionsview"] = reg(
        "libfunctionsview",
        lambda it, a: libfunctions(it, a, view=True),
        "نمایش توابع کتابخانه؛ پنجره‌ای باز نمی‌شود.",
        "lib=loadlibrary('shrlibsample');"
        " f=libfunctionsview(lib); s=f.Opened;", (-1, 1))
    FNS["libisloaded"] = reg(
        "libisloaded", libisloaded,
        "بررسی بارگذاری کتابخانهٔ شبیه‌سازی‌شده.",
        "lib=loadlibrary('shrlibsample');"
        " s=libisloaded(lib);", (1, 1))
    FNS["libpointer"] = reg(
        "libpointer", libpointer,
        "اشاره‌گر C شبیه‌سازی‌شده با برش نوع و اندازهٔ بایت.",
        "p=libpointer('int16',[40000 2]); s=p.Value(1);",
        (-1, 1))
    FNS["libstruct"] = reg(
        "libstruct", libstruct,
        "ساختار C با تراز و پدینگ تحلیلی.",
        "st=libstruct('c_struct',struct('a',1,'b',2),"
        "'Types',{'int8','double'}); s=st.ByteSize;",
        (-1, 1))
    FNS["isjava"] = reg(
        "isjava", is_kind("isjava"),
        "آیا ورودی شیء Java شبیه‌سازی‌شده است؟",
        "o=javaObject('java.lang.String','abc');"
        " s=isjava(o);", (1, 1))
    FNS["javaaddpath"] = reg(
        "javaaddpath",
        lambda it, a: java_path_change(
            "javaaddpath", a, True),
        "افزودن به مسیر کلاس پویای Java شبیه‌سازی‌شده.",
        "p=javaaddpath('lib.jar','-end'); s=p.AtEnd;",
        (-1, 1))
    FNS["javaArray"] = reg(
        "javaArray", java_array,
        "آرایهٔ Java شبیه‌سازی‌شده با شمار و اندازهٔ بایت.",
        "arr=javaArray('double',[2 3]); s=arr.NumElements;",
        (-1, 1))
    FNS["javachk"] = reg(
        "javachk", javachk,
        "بررسی پشتیبانی ویژگی Java شبیه‌سازی‌شده.",
        "c=javachk('jvm'); s=c.Supported;", (1, 1))
    FNS["javaclasspath"] = reg(
        "javaclasspath", javaclasspath,
        "مسیر کلاس Java شبیه‌سازی‌شده.",
        "p=javaclasspath({'a.jar','bb.jar'});"
        " s=p.TotalLength;", (-1, 1))
    FNS["javaMethod"] = reg(
        "javaMethod", lambda it, a: java_method(it, a),
        "متد Java شبیه‌سازی‌شده: Math و ArrayList و String.",
        "s=javaMethod('pow','java.lang.Math',2,10);",
        (-1, 1))
    FNS["javaMethodEDT"] = reg(
        "javaMethodEDT",
        lambda it, a: java_method(it, a, edt=True),
        "متد Java روی EDT شبیه‌سازی‌شده؛ نخ واقعی نیست.",
        "s=javaMethodEDT('sqrt','java.lang.Math',9);",
        (-1, 1))
    FNS["javaObject"] = reg(
        "javaObject", lambda it, a: java_object(it, a),
        "شیء Java شبیه‌سازی‌شده با هش رشتهٔ Java.",
        "o=javaObject('java.lang.String','abc');"
        " s=o.HashCode;", (-1, 1))
    FNS["javaObjectEDT"] = reg(
        "javaObjectEDT",
        lambda it, a: java_object(it, a, edt=True),
        "شیء Java روی EDT شبیه‌سازی‌شده.",
        "o=javaObjectEDT('java.util.ArrayList',1,2);"
        " s=o.Size;", (-1, 1))
    FNS["javarmpath"] = reg(
        "javarmpath",
        lambda it, a: java_path_change(
            "javarmpath", a, False),
        "حذف از مسیر کلاس پویای Java شبیه‌سازی‌شده.",
        "p=javarmpath('lib.jar'); s=p.Removed;", (-1, 1))
    FNS["usejava"] = reg(
        "usejava", usejava,
        "دسترسی ویژگی Java شبیه‌سازی‌شده.",
        "s=usejava('jvm');", (1, 1))
    FNS["jenv"] = reg(
        "jenv", jenv,
        "محیط Java شبیه‌سازی‌شده؛ JVM بارگذاری نمی‌شود.",
        "e=jenv('factory'); s=strcmp(e.Status,'notloaded');",
        (-1, 1))
    FNS["JavaEnvironment"] = reg(
        "JavaEnvironment", jenv,
        "اطلاعات محیط Java شبیه‌سازی‌شده.",
        "e=JavaEnvironment(); s=strcmp(e.Configuration,"
        "'factory');", (-1, 1))
    FNS["actxserver"] = reg(
        "actxserver", lambda it, a: actxserver(it, a),
        "سرور COM شبیه‌سازی‌شده.",
        "h=actxserver('Excel.Application'); s=h.IsExe;",
        (-1, 1))
    FNS["actxGetRunningServer"] = reg(
        "actxGetRunningServer",
        lambda it, a: actxserver(it, a, running=True),
        "اتصال به سرور COM در حال اجرای شبیه‌سازی‌شده.",
        "h=actxGetRunningServer('Excel.Application');"
        " s=h.Attached;", (-1, 1))
    FNS["eventlisteners"] = reg(
        "eventlisteners", eventlisteners,
        "فهرست رویدادهای COM شبیه‌سازی‌شده.",
        "h=actxserver('Excel.Application');"
        " h=registerevent(h,'Open','handler');"
        " e=eventlisteners(h); s=e.NumEvents;", (1, 1))
    FNS["registerevent"] = reg(
        "registerevent",
        lambda it, a: registerevent(it, a, True),
        "ثبت رویداد COM؛ ساختار تازه برمی‌گردد.",
        "h=actxserver('Excel.Application');"
        " h=registerevent(h,'Open','handler');"
        " s=h.NumEvents;", (-1, 1))
    FNS["unregisterevent"] = reg(
        "unregisterevent",
        lambda it, a: registerevent(it, a, False),
        "لغو رویداد COM؛ ساختار تازه برمی‌گردد.",
        "h=actxserver('Excel.Application');"
        " h=registerevent(h,'Open','handler');"
        " h=unregisterevent(h,'Open'); s=h.NumEvents;",
        (-1, 1))
    FNS["iscom"] = reg(
        "iscom", is_kind("iscom"),
        "آیا ورودی شیء COM شبیه‌سازی‌شده است؟",
        "h=actxserver('Excel.Application'); s=iscom(h);",
        (1, 1))
    FNS["isevent"] = reg(
        "isevent", is_kind("isevent"),
        "آیا ورودی رویداد COM شبیه‌سازی‌شده است؟",
        "h=actxserver('Excel.Application');"
        " e=eventlisteners(h); s=isevent(e);", (1, 1))
    FNS["isinterface"] = reg(
        "isinterface", is_kind("isinterface"),
        "آیا ورودی رابط COM شبیه‌سازی‌شده است؟",
        "h=actxserver('Excel.Application');"
        " s=isinterface(h);", (1, 1))
    FNS["dotnetenv"] = reg(
        "dotnetenv", dotnetenv,
        "محیط .NET شبیه‌سازی‌شده؛ runtime بارگذاری نمی‌شود.",
        "e=dotnetenv('core'); s=strcmp(e.Runtime,'core');",
        (-1, 1))
    FNS["NETEnvironment"] = reg(
        "NETEnvironment", dotnetenv,
        "اطلاعات محیط .NET شبیه‌سازی‌شده.",
        "e=NETEnvironment(); s=strcmp(e.Status,'notloaded');",
        (-1, 1))
    FNS["pyenv"] = reg(
        "pyenv", pyenv,
        "محیط Python شبیه‌سازی‌شده؛ مفسر بارگذاری نمی‌شود.",
        "pe=pyenv('ExecutionMode','OutOfProcess');"
        " s=strcmp(pe.ExecutionMode,'OutOfProcess');",
        (-1, 1))
    FNS["pyrun"] = reg(
        "pyrun", pyrun,
        "اجرای زیرمجموعهٔ حسابی امن Python شبیه‌سازی‌شده.",
        "out=pyrun('y = x * 2 + 1','y','x',3); s=out.y;",
        (-1, 1))
    FNS["pyrunfile"] = reg(
        "pyrunfile", pyrunfile,
        "فایل Python شبیه‌سازی‌شده؛ خوانده و اجرا نمی‌شود.",
        "r=pyrunfile('script.py','y'); s=r.NumOutputs;",
        (-1, 1))
    FNS["pyargs"] = reg(
        "pyargs", pyargs,
        "آرگومان‌های کلیدی Python شبیه‌سازی‌شده.",
        "kw=pyargs('alpha',1,'beta',2); s=kw.NumKwargs;",
        (-1, 1))
    FNS["PythonEnvironment"] = reg(
        "PythonEnvironment", pyenv,
        "اطلاعات محیط Python شبیه‌سازی‌شده.",
        "pe=PythonEnvironment();"
        " s=strcmp(pe.ExecutionMode,'InProcess');",
        (-1, 1))
    FNS["terminate"] = reg(
        "terminate", terminate,
        "پایان فرایند Python شبیه‌سازی‌شده؛ ساختار تازه.",
        "pe=pyenv(); t=terminate(pe); s=t.Terminated;",
        (1, 1))
    FNS["mex"] = reg(
        "mex", mex,
        "ساخت MEX شبیه‌سازی‌شده؛ کامپایل واقعی نیست.",
        "b=mex('timestwo.c','-output','timestwo');"
        " s=strcmp(b.OutputFile,'timestwo.mexa64');",
        (-1, 1))
    FNS["mexext"] = reg(
        "mexext", mexext,
        "پسوند MEX سکوی شبیه‌سازی‌شدهٔ لینوکس.",
        "s=strcmp(mexext(),'mexa64');", (-1, 1))
    FNS["mexhost"] = reg(
        "mexhost", mexhost,
        "میزبان MEX شبیه‌سازی‌شده؛ فرایندی ساخته نمی‌شود.",
        "h=mexhost(); s=h.ProcessId;", (-1, 1))

    out = {}
    for nm, (fn, arity) in FNS.items():
        help_text = f"{nm}\n{DESC[nm]}\nمثال: {EX[nm]}"
        out[nm] = (fn, help_text, arity, cat)
    return out
