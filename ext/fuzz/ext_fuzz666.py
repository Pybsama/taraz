"""گام ۶۶۶ — هستهٔ Stateflow (لاین ۲).

نامزد نخست فهرست لاین Simscape بود، اما نام‌های سطح‌بالای
قابل‌ساختش به ۲۰ نمی‌رسید (استقرار فایل ۱۴ نام دارد که سه‌تاش
فضای‌نامی simscape.dependency است و لاگ داده بیشتر فضای‌نامی
simscape.logging است و تخت‌کردنشان با نام‌های موجود برخورد
می‌کند)؛ پس نامزد بعدی، Stateflow، برداشته شد که دست‌کم ۲۰ نام
مستند غایب داشت. در آغاز لاین شمار builtinها ۵۲۳۸ بود و هر ۲۰
نام زیر پیش از ساخت با مفسر غایب راستی‌آزمایی شد؛ افزودهٔ این
فایل دقیقاً ۲۰ است: stateflow و sflib و sfnew و sfopen و
sfclose و sfsave و sfprint و sfpref و sfhelp و sfdebugger و
sfexplr و sfroot و sfclipboard و sfgco و convertToChart و
convertToSTT و exportAsStruct و disableInstrumentation و
exportToVersion و exportAsClass (دو تای آخر در سند با پیشوند
Stateflow. هستند و اینجا تخت شده‌اند، D5). قراردادها از صفحهٔ
رسمی توابع Stateflow و صفحهٔ هر نام در MathWorks خوانده شد:
sfnew مدل سیمولینک با بلوک Stateflow خالی می‌سازد و صورت‌های
sfnew -C (زبان کنش C، پیش‌فرض MATLAB) و sfnew -STT myModel
(جدول گذار حالت) مستند است؛ sflib کتابخانهٔ بلوک و stateflow
صفحهٔ قالب و sfhelp مستندات و sfdebugger پنجرهٔ Breakpoints and
Watch و sfexplr Model Explorer را باز می‌کند؛ sfopen مدل و
sfclose نمودار و sfsave مدل را با صورت‌های sfsave و
sfsave(modelname) و sfsave('defaults') و
sfsave(machineId,'saveasname') ذخیره می‌کند و نام پیش‌فرض مدل
تازه untitled است؛ sfprint(objects,format,outputOption,
printEntireChart) با format از default/ps/psc/eps/epsc/tif/
jpg/png/meta/bitmap و پیش‌فرض ps و printEntireChart پیش‌فرض ۱؛
sfpref ترجیح‌ها را می‌نشاند و نمونه‌های رسمی
sfpref(ActionLanguage="C") و
sfpref(EnableLabelAutoCorrectionForMAL=false) و
sfpref(PatternWizardCustomDir=...) و صورت جفتی
sfpref('ActionLanguage','C') و خواندن sfpref('ActionLanguage')
است؛ sfroot شیء ریشه و sfclipboard شیء کلیپ‌برد و sfgco
اشیای برگزیدهٔ اخیر را می‌دهد و بی‌گزینش ماتریس تهی برمی‌گرداند؛
convertToChart جدول گذار را نمودار و convertToSTT نمودار را
جدول گذار می‌کند (R2023b)؛ exportAsStruct محتوای جدول را آرایهٔ
ساختار با فیلدهای rowText/depth/rowType/
isDefaultTransitionOwner/isWhenState/hasHistory/isExpanded/
outlinedTransitionIdxs/sfObjectInfo/aslInfo/decompositionInfo
می‌دهد (مثال رسمی: دو حالت بالایی و سه زیرحالت، 1x5، عمق حالت
بالایی ۱ و فرزند ۲)؛ disableInstrumentation پویانمایی و
نقطه‌های توقف را خاموش می‌کند (R2026a)؛
Stateflow.exportToVersion(source,file_name,version) نمودار
مستقل را برای نسخهٔ پیشین صادر می‌کند و فقط R2019a و پس از آن
پذیرفته است؛ Stateflow.exportAsClass(source[,destination])
نمودار مستقل را فایل کلاس MATLAB می‌کند. انحراف‌ها D1 تا D8
در fuzz666-fa.md. ثبت با glob خودکار ext_*.py؛ mr.py دست
نخورد و هیچ نام موجودی override نمی‌شود.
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
    cat = "ماشین حالت"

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

    def is_struct(v):
        return isinstance(v, StructArray) and v.shape == (1, 1)

    def sdict(v):
        return v.data[0][0] if is_struct(v) else {}

    # ---------- model struct ----------
    MODEL_FIELDS = ["Name", "ChartType", "ActionLanguage",
                    "States", "Depths", "Transitions",
                    "IsOpen", "IsSaved", "Instrumentation",
                    "SFClass"]

    def model(name="untitled", chart="Chart", lang="MATLAB",
              states=None, depths=None, transitions=None,
              is_open=1, is_saved=0, instr=1):
        return struct({
            "Name": name, "ChartType": chart,
            "ActionLanguage": lang,
            "States": (states if states is not None
                       else CellArray([[]])),
            "Depths": (depths if depths is not None
                       else np.zeros((0, 0))),
            "Transitions": (transitions
                            if transitions is not None
                            else np.zeros((0, 0))),
            "IsOpen": one(is_open), "IsSaved": one(is_saved),
            "Instrumentation": one(instr),
            "SFClass": "model"})

    def as_model(name, v, default_name="untitled"):
        """Accept a model struct or a model name."""
        if is_struct(v) and sdict(v).get("SFClass") == "model":
            d = dict(sdict(v))
            return model(
                d.get("Name", default_name),
                d.get("ChartType", "Chart"),
                d.get("ActionLanguage", "MATLAB"),
                d.get("States"), d.get("Depths"),
                d.get("Transitions"),
                float(np.asarray(d.get("IsOpen", 1)).ravel()[0])
                if np.asarray(d.get("IsOpen", 1)).size else 1,
                float(np.asarray(d.get("IsSaved", 0)).ravel()[0])
                if np.asarray(d.get("IsSaved", 0)).size else 0,
                float(np.asarray(
                    d.get("Instrumentation", 1)).ravel()[0])
                if np.asarray(
                    d.get("Instrumentation", 1)).size else 1)
        return model(text_arg(name, v, "model"))

    def rebuild(m, **kw):
        d = dict(sdict(m))
        base = dict(
            name=d["Name"], chart=d["ChartType"],
            lang=d["ActionLanguage"], states=d["States"],
            depths=d["Depths"], transitions=d["Transitions"],
            is_open=float(np.asarray(d["IsOpen"]).ravel()[0]),
            is_saved=float(np.asarray(d["IsSaved"]).ravel()[0]),
            instr=float(np.asarray(
                d["Instrumentation"]).ravel()[0]))
        base.update(kw)
        return model(**base)

    # ---------- openers (D2: descriptive structs) ----------
    def opener(kind, title):
        def fn(it, a):
            if len(a) > 1:
                err(kind, f"{kind} حداکثر یک آرگومان می‌گیرد")
            topic = text_arg(kind, a[0], "موضوع") if a else ""
            return struct({"Name": title, "Topic": topic,
                           "SFClass": kind})
        return fn

    def b_sflib(it, a):
        if a:
            err("sflib", "sflib() آرگومان نمی‌گیرد")
        return struct({
            "Name": "Stateflow",
            "Blocks": CellArray([["Chart",
                                  "State Transition Table",
                                  "Truth Table"]]),
            "SFClass": "library"})

    # ---------- sfnew / sfopen / sfclose / sfsave ----------
    def b_sfnew(it, a):
        name = "sfnew"
        chart, lang, mname = "Chart", "MATLAB", "untitled"
        for v in a:
            t = text_arg(name, v, "آرگومان")
            low = t.lower()
            if low == "-c":
                lang = "C"
            elif low == "-matlab":
                lang = "MATLAB"
            elif low == "-stt":
                chart = "StateTransitionTable"
            elif t.startswith("-"):
                err(name, f"پرچم ناشناخته {t}")
            else:
                mname = t
        return model(mname, chart, lang)

    def b_sfopen(it, a):
        if len(a) != 1:
            err("sfopen", "sfopen(model)")
        return rebuild(as_model("sfopen", a[0]), is_open=1)

    def b_sfclose(it, a):
        if len(a) > 1:
            err("sfclose", "sfclose(chart)")
        m = as_model("sfclose", a[0]) if a else model()
        return rebuild(m, is_open=0)

    def b_sfsave(it, a):
        name = "sfsave"
        if len(a) > 2:
            err(name, "sfsave(modelname) یا "
                      "sfsave(machineId,'saveasname')")
        if not a:
            return rebuild(model(), is_saved=1)
        if len(a) == 1:
            t = text_of(a[0])
            if t is not None and t.strip() == "defaults":
                return struct({"Name": "defaults",
                               "IsSaved": one(1),
                               "SFClass": "defaults"})
            return rebuild(as_model(name, a[0]), is_saved=1)
        # sfsave(machineId, 'saveasname') or (model, saveas)
        saveas = text_arg(name, a[1], "saveasname")
        if text_of(a[0]) is not None or is_struct(a[0]):
            m = as_model(name, a[0])
        else:
            ids = num_mat(name, a[0], "machineId").ravel()
            if ids.size != 1 or ids[0] < 1 or \
                    ids[0] != round(ids[0]):
                err(name, "machineId صحیح مثبت است")
            m = model()
        return rebuild(m, name=saveas, is_saved=1)

    # ---------- sfprint ----------
    FORMATS = ("default ps psc eps epsc tif jpg png pdf "
               "meta bitmap").split()

    def b_sfprint(it, a):
        name = "sfprint"
        if not 1 <= len(a) <= 4:
            err(name, "sfprint(objects,format,outputOption,"
                      "printEntireChart)")
        m = as_model(name, a[0])
        fmt = (text_arg(name, a[1], "format").lower()
               if len(a) >= 2 else "ps")
        if fmt not in FORMATS:
            err(name, "format یکی از " + "/".join(FORMATS)
                + " است")
        output = (text_arg(name, a[2], "outputOption")
                  if len(a) >= 3 else "")
        entire = 1.0
        if len(a) >= 4:
            v = num_mat(name, a[3],
                        "printEntireChart").ravel()
            if v.size != 1 or v[0] not in (0.0, 1.0):
                err(name, "printEntireChart منطقی است")
            entire = float(v[0])
        return struct({
            "Name": sdict(m)["Name"], "Format": fmt,
            "OutputOption": output,
            "PrintEntireChart": one(entire),
            "SFClass": "printJob"})

    # ---------- sfpref ----------
    prefs = {"ActionLanguage": "MATLAB",
             "EnableLabelAutoCorrectionForMAL": 1.0,
             "PatternWizardCustomDir": ""}

    def pref_value(name, key, v):
        if key == "ActionLanguage":
            t = text_arg(name, v, key)
            if t not in ("MATLAB", "C"):
                err(name, "ActionLanguage یکی از MATLAB/C است")
            return t
        if key == "EnableLabelAutoCorrectionForMAL":
            x = num_mat(name, v, key).ravel()
            if x.size != 1 or x[0] not in (0.0, 1.0):
                err(name, f"{key} منطقی است")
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
            "SFClass": "preferences"})

    def b_sfpref(it, a):
        name = "sfpref"
        if not a:
            return prefs_struct()
        if len(a) % 2:
            # single read: sfpref('ActionLanguage')
            if len(a) == 1:
                key = text_arg(name, a[0], "preference")
                if key not in prefs:
                    err(name, f"ترجیح ناشناخته {key}")
                v = prefs[key]
                return one(v) if isinstance(v, float) else v
            err(name, "sfpref(name,value,...) جفتی است")
        for i in range(0, len(a), 2):
            key = text_arg(name, a[i], "preference")
            if key not in prefs:
                err(name, f"ترجیح ناشناخته {key}")
            prefs[key] = pref_value(name, key, a[i + 1])
        return prefs_struct()

    # ---------- root / clipboard / selection ----------
    def b_sfroot(it, a):
        if a:
            err("sfroot", "sfroot() آرگومان نمی‌گیرد")
        return struct({"Name": "Simulink.Root",
                       "SFClass": "root"})

    def b_sfclipboard(it, a):
        if a:
            err("sfclipboard", "sfclipboard() آرگومان نمی‌گیرد")
        return struct({"Contents": CellArray([[]]),
                       "SFClass": "clipboard"})

    def b_sfgco(it, a):
        if a:
            err("sfgco", "sfgco() آرگومان نمی‌گیرد")
        # documented: empty matrix when nothing is selected
        return np.zeros((0, 0))

    # ---------- convert / exportAsStruct ----------
    def make_convert(kind, want, gives):
        def fn(it, a):
            if len(a) != 1:
                err(kind, f"{kind}(object)")
            m = as_model(kind, a[0])
            if sdict(m)["ChartType"] != want:
                err(kind, f"{kind} فقط روی {want} است")
            return rebuild(m, chart=gives)
        return fn

    ROW_FIELDS = ["rowText", "depth", "rowType",
                  "isDefaultTransitionOwner", "isWhenState",
                  "hasHistory", "isExpanded",
                  "outlinedTransitionIdxs", "sfObjectInfo",
                  "aslInfo", "decompositionInfo"]

    def state_names(m):
        st = sdict(m).get("States")
        if isinstance(st, CellArray):
            return [str(x) for row in st.data for x in row]
        if isinstance(st, StringArray):
            return [str(x) for row in st.data for x in row]
        return []

    def b_export_as_struct(it, a):
        name = "exportAsStruct"
        if len(a) != 1:
            err(name, "exportAsStruct(table)")
        m = as_model(name, a[0])
        if sdict(m)["ChartType"] != "StateTransitionTable":
            err(name, "exportAsStruct فقط روی جدول گذار حالت "
                      "است؛ نخست convertToSTT")
        names = state_names(m)
        depths = np.asarray(sdict(m).get("Depths"),
                            dtype=float).ravel()
        trans = np.asarray(sdict(m).get("Transitions"),
                           dtype=float)
        ncols = trans.shape[1] if trans.ndim == 2 else 0
        empty = StructArray([], [[]])
        rows = []
        for i, sname in enumerate(names):
            depth = (float(depths[i]) if i < depths.size
                     else 1.0)
            rows.append({
                "rowText": sname, "depth": one(depth),
                "rowType": one(0),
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

    def b_disable_instrumentation(it, a):
        name = "disableInstrumentation"
        if len(a) > 1:
            err(name, "disableInstrumentation(model)")
        m = as_model(name, a[0]) if a else model()
        return rebuild(m, instr=0)

    # ---------- standalone-chart export (D5: flattened) ----------
    def b_export_to_version(it, a):
        name = "exportToVersion"
        if len(a) != 3:
            err(name, "exportToVersion(source,file_name,"
                      "version)")
        source = text_arg(name, a[0], "source")
        fname = text_arg(name, a[1], "file_name")
        version = text_arg(name, a[2], "version")
        mt = re.fullmatch(r"R(\d{4})([ab])", version)
        if not mt:
            err(name, "version صورت R2019a دارد")
        if (int(mt.group(1)), mt.group(2)) < (2019, "a"):
            err(name, "فقط R2019a و پس از آن پذیرفته است")
        return struct({"Source": source, "FileName": fname,
                       "Version": version,
                       "SFClass": "exportedChart"})

    def b_export_as_class(it, a):
        name = "exportAsClass"
        if not 1 <= len(a) <= 2:
            err(name, "exportAsClass(source,destination)")
        source = text_arg(name, a[0], "source")
        dest = (text_arg(name, a[1], "destination")
                if len(a) == 2 else "")
        base = re.split(r"[/\\]", source)[-1]
        base = re.sub(r"\.sfx$", "", base)
        return struct({"Source": source,
                       "ClassFile": base + ".m",
                       "Destination": dest,
                       "SFClass": "exportedClass"})

    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("stateflow", opener("stateflow", "Stateflow"),
        "stateflow\nصفحهٔ قالب Stateflow را باز می‌کند "
        "(اینجا ساختار توصیفی برمی‌گردد، D2).\n"
        "مثال: p=stateflow(); s=strcmp(p.Name,'Stateflow')",
        (0, 1))
    reg("sflib", b_sflib,
        "sflib\nکتابخانهٔ بلوک Stateflow را باز می‌کند.\n"
        "مثال: lib=sflib(); s=numel(lib.Blocks)", (0, 1))
    reg("sfnew", b_sfnew,
        "sfnew [-C|-MATLAB] [-STT] [modelname]\nمدل سیمولینک با "
        "بلوک Stateflow خالی می‌سازد؛ -C زبان کنش C و -STT جدول "
        "گذار حالت است و پیش‌فرض زبان MATLAB است.\n"
        "مثال: m=sfnew('-STT','myModel'); "
        "s=strcmp(m.ChartType,'StateTransitionTable')",
        (-1, 1))
    reg("sfopen", b_sfopen,
        "sfopen(model)\nمدل سیمولینک را باز می‌کند.\n"
        "مثال: m=sfopen('myModel'); s=m.IsOpen", (1, 1))
    reg("sfclose", b_sfclose,
        "sfclose(chart)\nنمودار Stateflow را می‌بندد.\n"
        "مثال: m=sfclose('myModel'); s=m.IsOpen", (-1, 1))
    reg("sfsave", b_sfsave,
        "sfsave(modelname) | sfsave('defaults') | "
        "sfsave(machineId,'saveasname')\nمدل را ذخیره می‌کند؛ "
        "نام پیش‌فرض مدل تازه untitled است.\n"
        "مثال: m=sfsave(1,'myModel'); s=m.IsSaved", (-1, 1))
    reg("sfprint", b_sfprint,
        "sfprint(objects,format,outputOption,"
        "printEntireChart)\nتصویر نمودار را صادر می‌کند؛ format "
        "از default/ps/psc/eps/epsc/tif/jpg/png/meta/bitmap و "
        "پیش‌فرض ps و printEntireChart پیش‌فرض ۱ است.\n"
        "مثال: j=sfprint('myModel','png'); "
        "s=j.PrintEntireChart", (-1, 1))
    reg("sfpref", b_sfpref,
        "sfpref(name,value,...) | v=sfpref(name)\nترجیح‌های "
        "Stateflow؛ ActionLanguage از MATLAB/C و "
        "EnableLabelAutoCorrectionForMAL منطقی و "
        "PatternWizardCustomDir مسیر است.\n"
        "مثال: sfpref('ActionLanguage','C'); "
        "s=strcmp(sfpref('ActionLanguage'),'C')", (-1, 1))
    reg("sfhelp", opener("sfhelp", "Stateflow"),
        "sfhelp\nمستندات Stateflow را در مرورگر باز می‌کند "
        "(اینجا ساختار توصیفی، D2).\n"
        "مثال: h=sfhelp(); s=strcmp(h.Name,'Stateflow')",
        (0, 1))
    reg("sfdebugger", opener("sfdebugger", "Breakpoints"),
        "sfdebugger\nپنجرهٔ Breakpoints and Watch را باز "
        "می‌کند (اینجا ساختار توصیفی، D2).\n"
        "مثال: d=sfdebugger(); s=strcmp(d.Name,'Breakpoints')",
        (0, 1))
    reg("sfexplr", opener("sfexplr", "Model Explorer"),
        "sfexplr\nModel Explorer را باز می‌کند (اینجا ساختار "
        "توصیفی، D2).\n"
        "مثال: e=sfexplr(); "
        "s=strcmp(e.Name,'Model Explorer')", (0, 1))
    reg("sfroot", b_sfroot,
        "rt = sfroot\nشیء ریشهٔ Stateflow API.\n"
        "مثال: rt=sfroot(); s=strcmp(rt.Name,'Simulink.Root')",
        (0, 1))
    reg("sfclipboard", b_sfclipboard,
        "cb = sfclipboard\nشیء کلیپ‌برد Stateflow API.\n"
        "مثال: cb=sfclipboard(); s=numel(cb.Contents)", (0, 1))
    reg("sfgco", b_sfgco,
        "objects = sfgco\nاشیای برگزیدهٔ اخیر نمودار؛ بی‌گزینش "
        "ماتریس تهی است.\n"
        "مثال: o=sfgco(); s=isempty(o)", (0, 1))
    reg("convertToChart",
        make_convert("convertToChart",
                     "StateTransitionTable", "Chart"),
        "convertToChart(table)\nجدول گذار حالت را به نمودار "
        "Stateflow بدل می‌کند.\n"
        "مثال: m=convertToChart(sfnew('-STT','m')); "
        "s=strcmp(m.ChartType,'Chart')", (1, 1))
    reg("convertToSTT",
        make_convert("convertToSTT", "Chart",
                     "StateTransitionTable"),
        "convertToSTT(chart)\nنمودار Stateflow را به جدول گذار "
        "حالت بدل می‌کند.\n"
        "مثال: m=convertToSTT(sfnew('m')); "
        "s=strcmp(m.ChartType,'StateTransitionTable')", (1, 1))
    reg("exportAsStruct", b_export_as_struct,
        "structure = exportAsStruct(table)\nمحتوای جدول گذار "
        "حالت را آرایهٔ ساختار با فیلدهای rowText/depth/"
        "rowType و مانندشان می‌دهد.\n"
        "مثال: t=sfnew('-STT','m'); t.States={'Normal'}; "
        "st=exportAsStruct(t); s=st(1).depth", (1, 1))
    reg("disableInstrumentation", b_disable_instrumentation,
        "disableInstrumentation(model)\nپویانمایی و نقطه‌های "
        "توقف Stateflow را خاموش می‌کند.\n"
        "مثال: m=disableInstrumentation('myModel'); "
        "s=m.Instrumentation", (-1, 1))
    reg("exportToVersion", b_export_to_version,
        "exported_file = exportToVersion(source,file_name,"
        "version)\nنمودار مستقل را برای نسخهٔ پیشین صادر "
        "می‌کند؛ فقط R2019a و پس از آن (در سند "
        "Stateflow.exportToVersion، D5).\n"
        "مثال: e=exportToVersion('chart','chart_19a',"
        "'R2019a'); s=strcmp(e.Version,'R2019a')", (3, 1))
    reg("exportAsClass", b_export_as_class,
        "exportAsClass(source,destination)\nنمودار مستقل را "
        "فایل کلاس MATLAB می‌کند (در سند "
        "Stateflow.exportAsClass، D5).\n"
        "مثال: e=exportAsClass('chart.sfx'); "
        "s=strcmp(e.ClassFile,'chart.m')", (-1, 1))
    return S
