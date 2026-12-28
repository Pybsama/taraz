# -*- coding: utf-8 -*-
"""گام ۷۳۷ — سازگاری Simulink Coverage (لاین ۱):
نقص‌های D1 تا D8 گام ۷۳۴ (fuzz734-fa.md). ثبت با glob
خودکار ext_compat* پس از ext_fuzz734؛ mr.py دست نخورد.
رجیستری گام ۷۳۴ بسته است، پس این فایل روی خروجی‌های آن
می‌نشیند: cvtest و cvdata و گروه را با ID همان گام در
رجیستری کناری نگه می‌دارد و شمارش پیامدها را با همان
مدل شبیه‌سازی‌شدهٔ تحلیلی گام ۷۳۴ (شبکهٔ ۰٫۱ ثانیه،
شش بلوک برگ) بازمی‌سازد تا description و عملگرها و
فیلتر و extract عدد واقعی داشته باشند؛ ساخت و اعتبارسنجی
پایه به توابع گام ۷۳۴ واگذار می‌شود. ۲ نام تازهٔ مستند
(غیبت هر ۲ پیش از ساخت در برابر mr.BUILTINS با جمع کل
۵۸۸۵ راستی‌آزمایی شد): getAll و allSimulationModes،
روش‌های مستند cv.cvdatagroup. قراردادها از صفحه‌های
رسمی MathWorks خوانده شد: extract استخراج زیرسیستم،
عملگرهای + اجتماع و - تفاضل و * اشتراک cvdata،
description توابع info با isFiltered و
justifiedCoverage و isJustified و filterRationale و
decision(1).text برابر 'U >= LL' و
outcome.executionCount، cvsave با پسوند .cvt و
cvload با restoreTotal، cvhtml با '-sRT=0' و فایل
گزارش، allNames و get و getAll و allSimulationModes
گروه، روش‌های slcoverage.Filter یعنی addRule و
removeRule و rules و setFilterName و filterName و
setFilterDescription و filterDescription و اعمال فیلتر
با انتساب cvdata.filter.
D1 نیمه‌بسته: extract و addRule override شد و برای
غیرپوشش به رفتار پیشین واگذار می‌شود؛ سازندهٔ نقطه‌دار
selector و Filter نیست و قاعده از کانال نام فیلتر با
selector متنی یا struct ثبت می‌شود. D2 نیمه‌بسته:
class نام‌های cvtest و cvdata و cv.cvdatagroup را
می‌دهد، نحو متدی با فیلد handle و عملگرهای + و - و *
و plus و minus و mtimes و delete و isvalid و get و
set و properties و methods برقرار است؛ شیء واقعی
کلاس نیست و دسترسی ویژگی پس از delete خطا نمی‌دهد.
D3 نیمه‌بسته: هر نام مدل همان مدل شبیه‌سازی‌شدهٔ ثابت
است؛ مدل واقعی Simulink و بلوک کاربر و Stateflow و
مدل مرجع نیست و سنجاق ماند. D4 نیمه‌بسته: تحریک
ساخت تراز است و مثال مستند Saturation با [3 4] در
StopTime پیش‌فرض بازتولید نمی‌شود و سنجاق ماند. D5
نیمه‌بسته: description مستند با executionCount واقعی
ساخته شد و getCoverageInfo خروجی دوم دارد؛ شکل
sigsizeinfo و پیش‌فرض‌های settings جز decision از
سند قطعی وریفای نشد و ماند. D6 نیمه‌بسته: cvsave
فایل واقعی .cvt می‌نویسد و cvload آن را می‌خواند و
cvhtml فایل گزارش می‌نویسد و cvsave و cvexit خروجی
ندارند؛ cvdata با بستن مدل باطل نمی‌شود و بازگشت
cvhtml متن گزارش است نه reportInfo مستند. D7
نیمه‌بسته: get و getAll و allSimulationModes و
allNames گروه و فیلتر نام‌کانالی کار می‌کند؛ اشیای
نقطه‌دار cv.cvdatagroup و slcoverage.Filter و
selector ساختاری و فایل CVF واقعی نیست و سنجاق ماند.
D8 نیمه‌بسته: فیلتر اعمال‌شده بر info و گزارش اثر
می‌گذارد و cvmodelview خلاصهٔ ساختاری می‌دهد؛
شبیه‌سازی واقعی و SIL و PIL و باینری MEX و
برجسته‌سازی گرافیکی و Results Explorer نیست و سنجاق
ماند. حدس‌های برچسب‌خورده: متن تصمیم دوم Saturation
و متن پیامدها، شمارش تفاضل و اشتراک، قالب JSON فایل
.cvt، پسوند .html گزارش بی‌پسوند، فیلد version و
name گروه، و معنای کانال نام فیلتر (مسیر ساده یعنی
Exclude و selector متریک‌دار یعنی Justify). هیچ معنای
ساختگی تمام‌بسته اعلام نشد.
"""
import copy
import json
import math
import os
import re


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "Simulink Coverage"
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    PREV_ASSIGN = getattr(_mr, "_HANDLE_STRUCT_ASSIGN_HOOK",
                          None)
    PREV_BINOP = getattr(_mr, "_SYS_BINOP_HOOK", None)

    S = {"objs": {}, "filters": {}, "active": {},
         "cumulative": {}, "next_filter": 737000001}
    LEAF = ("Saturation", "Gain/Logic", "Gain/Gain Table",
            "Switch", "Relational", "Overflow")
    ALL_BLOCKS = ("", "Saturation", "Gain", "Gain/Logic",
                  "Gain/Gain Table", "Switch", "Relational",
                  "Overflow")
    BREAKPOINTS = (-2.0, -1.0, 0.0, 1.0, 2.0)
    TABLE_VALUES = (-2.0, -0.5, 0.0, 0.5, 2.0)
    METRICS = ("execution", "decision", "condition", "mcdc",
               "complexity", "overflowsaturation",
               "relationalboundary", "table")
    LOCAL_COMPLEXITY = {"": 0, "Saturation": 2, "Gain": 0,
                        "Gain/Logic": 1, "Gain/Gain Table": 0,
                        "Switch": 1, "Relational": 1,
                        "Overflow": 1}
    M = "slvnvdemo_cv_small_controller"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def need(name, a, lo, hi=None):
        if len(a) < lo or (hi is not None and len(a) > hi):
            err(name, "شمار ورودی نادرست است")

    def sc(x):
        return np.array([[float(x)]])

    def lg(x):
        return np.array([[bool(x)]])

    def row(vals):
        return np.asarray(vals, dtype=float).reshape(1, -1) \
            if len(vals) else np.empty((0, 0))

    def empty():
        return np.empty((0, 0))

    def scalar(name, v, what):
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} عددی لازم است")
        if a.size != 1 or not np.isfinite(a.ravel()[0]):
            err(name, f"{what} اسکالر متناهی باشد")
        return float(a.ravel()[0])

    def is_struct(v):
        return isinstance(v, StructArray)

    def cell_items(v):
        if isinstance(v, CellArray):
            return [v.data[i][j] for i in range(v.shape[0])
                    for j in range(v.shape[1])]
        return None

    def cell_col(items):
        return CellArray([[x] for x in items]) if items \
            else CellArray([])

    def struct(fields, d):
        return StructArray(fields, [[d]])

    def text_arg(name, v, what):
        t = text_of(v)
        if t is None or not t:
            err(name, f"{what} متن لازم است")
        return t

    # ---------- simulated model (same as step 734) ----
    def stimulus(stop_time):
        n = int(round(stop_time * 10.0)) + 1
        ts = [k / 10.0 for k in range(n)]
        u = [1.6 * math.sin(2.0 * math.pi * t / 4.0)
             + 0.4 * math.cos(2.0 * math.pi * t / 1.7)
             for t in ts]
        conds = [(uu > 0.0,
                  math.sin(2.0 * math.pi * t / 3.0) > 0.0,
                  math.cos(2.0 * math.pi * t / 5.0) > -0.2)
                 for t, uu in zip(ts, u)]
        return ts, u, conds

    def table_output(uu):
        if uu <= BREAKPOINTS[0]:
            return TABLE_VALUES[0]
        if uu >= BREAKPOINTS[-1]:
            return TABLE_VALUES[-1]
        for i in range(len(BREAKPOINTS) - 1):
            lo, hi = BREAKPOINTS[i], BREAKPOINTS[i + 1]
            if lo <= uu <= hi:
                f = (uu - lo) / (hi - lo)
                return TABLE_VALUES[i] + f * (
                    TABLE_VALUES[i + 1] - TABLE_VALUES[i])
        return TABLE_VALUES[-1]

    def run_coverage(model, settings, stop_time):
        ts, u, conds = stimulus(stop_time)
        out = {b: {m: [] for m in METRICS}
               for b in ALL_BLOCKS}
        rng = {}
        for b in LEAF:
            out[b]["execution"] = [len(ts)]
        out["Saturation"]["decision"] = [
            sum(1 for x in u if x > 1.0),
            sum(1 for x in u if x <= 1.0),
            sum(1 for x in u if x < -1.0),
            sum(1 for x in u if x >= -1.0)]
        logic = [all(c) for c in conds]
        out["Gain/Logic"]["decision"] = [
            sum(logic), len(logic) - sum(logic)]
        out["Gain/Logic"]["condition"] = [
            sum(1 for c in conds if c[i] == v)
            for i in range(3) for v in (True, False)]
        mcdc = []
        for i in range(3):
            seen = {}
            ok = 0
            for c, o in zip(conds, logic):
                key = tuple(c[j] for j in range(3) if j != i)
                if key in seen and seen[key][0] != c[i] \
                        and seen[key][1] != o:
                    ok = 1
                seen.setdefault(key, (c[i], o))
                if key in seen and seen[key][0] != c[i] \
                        and seen[key][1] != o:
                    ok = 1
            mcdc.append(ok)
        out["Gain/Logic"]["mcdc"] = mcdc
        out["Switch"]["decision"] = [
            sum(1 for x in u if x >= 0.0),
            sum(1 for x in u if x < 0.0)]
        out["Relational"]["decision"] = [
            sum(1 for x in u if x >= 0.5),
            sum(1 for x in u if x < 0.5)]
        out["Relational"]["relationalboundary"] = [
            sum(1 for x in u if x < 0.45),
            sum(1 for x in u if 0.45 <= x <= 0.55),
            sum(1 for x in u if x > 0.55)]
        vals = [round(100.0 * x) for x in u]
        out["Overflow"]["decision"] = [
            sum(1 for v in vals if v > 127 or v < -128),
            sum(1 for v in vals if -128 <= v <= 127)]
        out["Overflow"]["overflowsaturation"] = [
            sum(1 for v in vals if v > 127),
            sum(1 for v in vals if v < -128)]
        counts = [0] * (len(BREAKPOINTS) + 1)
        brk_eq = [0] * len(BREAKPOINTS)
        for x in u:
            idx = sum(1 for bp in BREAKPOINTS if x > bp)
            counts[idx] += 1
            for i, bp in enumerate(BREAKPOINTS):
                if x == bp:
                    brk_eq[i] += 1
        out["Gain/Gain Table"]["table"] = counts
        outputs = {
            "Saturation": [min(1.0, max(-1.0, x)) for x in u],
            "Gain/Logic": [1.0 if o else 0.0 for o in logic],
            "Gain/Gain Table": [table_output(x) for x in u],
            "Switch": [abs(x) for x in u],
            "Relational": [1.0 if x >= 0.5 else 0.0
                           for x in u],
            "Overflow": [float(min(127, max(-128, v)))
                         for v in vals],
        }
        for b, ys in outputs.items():
            rng[b] = (min(ys), max(ys)) if ys else (
                float("inf"), float("-inf"))
        dec = bool(settings["decision"] or settings["mcdc"]
                   or settings["condition"])
        cond_on = bool(settings["condition"]
                       or settings["mcdc"])
        if not dec:
            for b in ALL_BLOCKS:
                out[b]["decision"] = []
        if not cond_on:
            for b in ALL_BLOCKS:
                out[b]["condition"] = []
        if not settings["mcdc"]:
            for b in ALL_BLOCKS:
                out[b]["mcdc"] = []
        return {"model": model, "outcomes": out, "range": rng,
                "table_counts": counts, "brk_eq": brk_eq,
                "settings": dict(settings),
                "stop_time": stop_time, "n": len(ts),
                "tout": ts, "yout": outputs["Saturation"]}

    def descendants(block):
        if block == "":
            return list(ALL_BLOCKS)
        return [b for b in ALL_BLOCKS
                if b == block or b.startswith(block + "/")]

    def checksum_of(model):
        h = 0
        for ch in model:
            h = (h * 131 + ord(ch)) % 2147483647
        return h

    # ---------- identity / side registry ----------
    def id_of(v):
        if is_struct(v) and v.size == 1 and "ID" in v.fields:
            try:
                return int(np.asarray(
                    v.data[0][0]["ID"], dtype=float)
                    .ravel()[0])
            except Exception:
                return None
        return None

    SIGNATURE = {
        "cvtest": {"ID", "model", "settings",
                   "modelRefSettings"},
        "cvdata": {"ID", "modelinfo", "checksum", "type"},
        "group": {"ID", "Names"},
        "filter": {"ID", "Name", "Description", "Rules"},
        "rule": {"ID", "selector", "rationale", "mode"},
    }
    CLASS_OF = {"cvtest": "cvtest", "cvdata": "cvdata",
                "group": "cv.cvdatagroup",
                "filter": "slcoverage.Filter",
                "rule": "slcoverage.FilterRule"}

    def kind_of(v):
        if not is_struct(v) or v.size != 1:
            return None
        fields = set(v.fields)
        for kind, sig in SIGNATURE.items():
            if sig <= fields:
                # cvdata test field also carries settings;
                # cvtest signature is checked first only
                # when modelinfo is absent
                if kind == "cvtest" and "modelinfo" in fields:
                    continue
                return kind
        return None

    def rec_of(v, kinds=None):
        kind = kind_of(v)
        if kind is None or (kinds and kind not in kinds):
            return None
        rid = id_of(v)
        if rid is None:
            return None
        rec = S["objs"].get(rid)
        if rec is None or rec["kind"] != kind:
            return None
        rec["struct"] = v
        return rec

    def read_settings(test_struct_value):
        d = test_struct_value.data[0][0]
        st = d["settings"].data[0][0]
        settings = {k: bool(scalar("cvsim", st[k], k))
                    for k in ("decision", "condition",
                              "mcdc")}
        mr = d["modelRefSettings"].data[0][0]
        enable = text_of(mr["enable"]) or "Off"
        exclude = scalar("cvsim", mr["excludeTopModel"],
                         "excludeTopModel")
        return settings, enable, exclude

    def ensure_test(v):
        rec = rec_of(v, ("cvtest",))
        if rec is not None:
            return rec
        if kind_of(v) != "cvtest":
            return None
        try:
            settings, enable, exclude = read_settings(v)
            model = text_of(v.data[0][0]["model"]) or ""
        except Exception:
            return None
        rec = {"kind": "cvtest", "id": id_of(v),
               "model": model, "settings": settings,
               "model_ref_enable": enable,
               "exclude_top": exclude, "struct": v,
               "deleted": False}
        S["objs"][rec["id"]] = rec
        return rec

    def ensure_data(v):
        rec = rec_of(v, ("cvdata",))
        if rec is not None:
            return rec
        if kind_of(v) != "cvdata":
            return None
        try:
            d = v.data[0][0]
            mi = d["modelinfo"].data[0][0]
            analyzed = text_of(mi["analyzedModel"]) or ""
            owner = text_of(mi["ownerModel"]) or analyzed
            root = ""
            model = owner
            if analyzed.startswith(owner + "/"):
                root = analyzed[len(owner) + 1:]
            elif analyzed != owner:
                model = analyzed
            settings, enable, exclude = read_settings(
                d["test"])
            stop = scalar("cvdata", d["stopTime"],
                          "stopTime")
            typ = text_of(d["type"]) or "TEST_DATA"
            filt = text_of(d.get("filter", "")) or ""
        except Exception:
            return None
        rec = {"kind": "cvdata", "id": id_of(v),
               "model": model, "root": root,
               "settings": settings, "stop_time": stop,
               "type": typ, "filter": filt,
               "data": run_coverage(model, settings, stop),
               "struct": v, "deleted": False,
               "test_model": model,
               "model_ref_enable": enable,
               "exclude_top": exclude}
        S["objs"][rec["id"]] = rec
        return rec

    def ensure_group(v):
        rec = rec_of(v, ("group",))
        if rec is not None:
            return rec
        if kind_of(v) != "group":
            return None
        names = cell_items(v.data[0][0]["Names"]) or []
        names = [text_of(x) or "" for x in names]
        recs = []
        for nm in names:
            act = S["active"].get(nm)
            if act is not None:
                recs.append(act)
        rec = {"kind": "group", "id": id_of(v),
               "names": names, "recs": recs, "struct": v,
               "deleted": False, "name": ""}
        S["objs"][rec["id"]] = rec
        return rec

    def ensure_any(v):
        kind = kind_of(v)
        if kind == "cvtest":
            return ensure_test(v)
        if kind == "cvdata":
            return ensure_data(v)
        if kind == "group":
            return ensure_group(v)
        if kind in ("filter", "rule"):
            return rec_of(v, (kind,))
        return None

    def object_class(v):
        rec = ensure_any(v)
        if rec is not None:
            return CLASS_OF[rec["kind"]]
        return None

    # ---------- method-handle injection (as step 733) --
    def inject(obj, methods):
        if not is_struct(obj) or obj.size != 1:
            return obj
        obj.fields = list(obj.fields)
        for m in methods:
            if m not in obj.fields:
                obj.fields.append(m)
            if m in obj.data[0][0]:
                continue
            body = ("call", m, [("var", "self737"),
                                ("cellindex",
                                 ("var", "varargin"),
                                 [("colon",)])])
            obj.data[0][0][m] = _mr.FunctionHandle(
                params=["varargin"], body=body,
                captured={"self737": obj})
        return obj

    DATA_M = ("executioninfo", "conditioninfo",
              "decisioninfo", "mcdcinfo", "complexityinfo",
              "overflowsaturationinfo",
              "relationalboundaryinfo", "sigrangeinfo",
              "sigsizeinfo", "tableinfo", "getCoverageInfo",
              "extract", "plus", "minus", "mtimes",
              "delete", "isvalid", "properties", "methods",
              "get", "set")
    TEST_M = ("delete", "isvalid", "properties", "methods",
              "get", "set")
    GROUP_M = ("allNames", "get", "getAll",
               "allSimulationModes", "delete", "isvalid",
               "properties", "methods")
    FILTER_M = ("addRule", "removeRule", "rules",
                "setFilterName", "filterName",
                "setFilterDescription", "filterDescription",
                "delete", "isvalid", "properties",
                "methods")

    def set_fields(obj, values):
        obj.fields = list(obj.fields)
        d = obj.data[0][0]
        for k, v in values.items():
            if k not in obj.fields:
                obj.fields.append(k)
            d[k] = v
        return obj

    def decorate(v):
        rec = ensure_any(v)
        if rec is None:
            return v
        if rec["kind"] == "cvdata":
            if "version" not in v.fields:
                set_fields(v, {"version": "R2026b"})
            inject(v, DATA_M)
        elif rec["kind"] == "cvtest":
            inject(v, TEST_M)
        elif rec["kind"] == "group":
            if "name" not in v.fields:
                set_fields(v, {"name": rec.get("name", "")})
            inject(v, GROUP_M)
        elif rec["kind"] == "filter":
            inject(v, FILTER_M)
        rec["struct"] = v
        return v

    def decorate_multi(out):
        if isinstance(out, tuple):
            return type(out)(decorate(x) if is_struct(x)
                             else x for x in out)
        return decorate(out) if is_struct(out) else out

    def settings_struct(s):
        return struct(
            ["decision", "condition", "mcdc"],
            {"decision": sc(1 if s["decision"] else 0),
             "condition": sc(1 if s["condition"] else 0),
             "mcdc": sc(1 if s["mcdc"] else 0)})

    def test_struct_of(rec):
        return struct(
            ["ID", "model", "settings", "modelRefSettings"],
            {"ID": sc(rec["id"]), "model": rec["model"],
             "settings": settings_struct(rec["settings"]),
             "modelRefSettings": struct(
                 ["enable", "excludeTopModel"],
                 {"enable": rec.get("model_ref_enable",
                                     "Off"),
                  "excludeTopModel": sc(
                      rec.get("exclude_top", 0))})})

    def data_struct_of(rec, shell):
        """Fill an ORIG cvdata shell with rec's fields."""
        analyzed = rec["model"] + (
            "/" + rec["root"] if rec["root"] else "")
        set_fields(shell, {
            "modelinfo": struct(
                ["analyzedModel", "ownerModel",
                 "modelVersion", "mdcdMode",
                 "logicBlkShortcircuit"],
                {"analyzedModel": analyzed,
                 "ownerModel": rec["model"],
                 "modelVersion": "1.0",
                 "mdcdMode": sc(1),
                 "logicBlkShortcircuit": sc(0)}),
            "checksum": struct(
                ["value"],
                {"value": sc(checksum_of(rec["model"]))}),
            "type": rec["type"],
            "test": test_struct_of({
                "id": rec["id"], "model": rec["model"],
                "settings": rec["settings"],
                "model_ref_enable": rec.get(
                    "model_ref_enable", "Off"),
                "exclude_top": rec.get("exclude_top", 0)}),
            "filter": rec.get("filter", ""),
            "simMode": "Normal",
            "startTime": sc(0),
            "stopTime": sc(rec["stop_time"]),
            "excludeInactiveVariants": sc(0),
            "version": "R2026b"})
        rec["struct"] = shell
        return decorate(shell)

    def new_data_rec(it, model, root, settings, stop, typ,
                     data, filt=""):
        shell = ORIG["cvdata"](it, [])
        rec = {"kind": "cvdata", "id": id_of(shell),
               "model": model, "root": root,
               "settings": dict(settings),
               "stop_time": stop, "type": typ,
               "filter": filt, "data": data,
               "struct": shell, "deleted": False,
               "model_ref_enable": "Off", "exclude_top": 0}
        S["objs"][rec["id"]] = rec
        return rec, data_struct_of(rec, shell)

    def need_data(name, v):
        rec = ensure_data(v)
        if rec is None:
            err(name, "cvdata لازم است")
        if rec["deleted"]:
            err(name, "cvdata حذف شده است")
        return rec

    def collect_data(name, vals):
        recs = []
        for v in vals:
            if kind_of(v) == "group":
                grec = ensure_group(v)
                if grec is None or not grec["recs"]:
                    err(name, "cvdata لازم است")
                recs.extend(grec["recs"])
            else:
                recs.append(need_data(name, v))
        return recs

    # ---------- filter channel ----------
    def filter_rec(name, v, create=False):
        if kind_of(v) == "filter":
            rec = rec_of(v, ("filter",))
            if rec is not None:
                return rec
        fname = text_arg(name, v, "نام فیلتر")
        rec = S["filters"].get(fname)
        if rec is None:
            if not create:
                err(name, "فیلتر یافت نشد")
            rec = {"kind": "filter",
                   "id": S["next_filter"], "key": fname,
                   "name": "", "description": "",
                   "rules": [], "struct": None,
                   "deleted": False}
            S["next_filter"] += 1
            S["filters"][fname] = rec
            S["objs"][rec["id"]] = rec
        return rec

    def parse_rule(name, v):
        """Rule from text or struct selector channel."""
        t = text_of(v)
        if t is not None:
            parts = [p.strip() for p in t.split("|")]
            if len(parts) >= 3 and \
                    parts[1].lower() in METRICS:
                # path|metric|objective|outcome|rationale
                sel = "|".join(parts[:4])
                rat = "|".join(parts[4:])
            elif "|" in t:
                sel, rat = t.split("|", 1)
            else:
                sel, rat = t, ""
            return {"selector": sel.strip(),
                    "rationale": rat.strip(), "mode": ""}
        if is_struct(v) and v.size == 1:
            d = v.data[0][0]
            sel = text_of(d.get("selector", "")) or ""
            if not sel and "block" in d:
                sel = text_of(d["block"]) or ""
                metric = text_of(d.get("metric", "")) or ""
                if metric:
                    sel += "|" + metric
                    if "objective" in d:
                        sel += "|" + str(int(scalar(
                            name, d["objective"],
                            "objective")))
                    if "outcome" in d:
                        sel += "|" + str(int(scalar(
                            name, d["outcome"], "outcome")))
            rat = text_of(d.get("rationale", "")) or ""
            mode = text_of(d.get("mode", "")) or ""
            if not sel:
                err(name, "selector قاعده لازم است")
            return {"selector": sel, "rationale": rat,
                    "mode": mode}
        err(name, "قاعده متن یا struct selector باشد")

    def rule_struct(rule):
        return struct(
            ["selector", "rationale", "mode"],
            {"selector": rule["selector"],
             "rationale": rule["rationale"],
             "mode": rule.get("mode", "")})

    def applied_rules(rec):
        fname = rec.get("filter", "")
        if not fname:
            return []
        frec = S["filters"].get(fname)
        if frec is None:
            # filter file name may carry the filter's
            # display name instead of its channel key
            for cand in S["filters"].values():
                if cand["name"] == fname:
                    frec = cand
                    break
        return list(frec["rules"]) if frec else []

    def rule_parts(rule):
        parts = [p.strip() for p in
                 rule["selector"].split("|")]
        return parts

    def is_excluded(rec, block):
        path = rec["model"] + ("/" + block if block else "")
        for rule in applied_rules(rec):
            parts = rule_parts(rule)
            mode = (rule.get("mode") or "").lower()
            if len(parts) == 1 and mode != "justify":
                sel = parts[0]
                if sel == path or path.startswith(sel + "/"):
                    return rule
        return None

    def justified_outcomes(rec, metric, block):
        """{(objective_idx, outcome_idx): rule} 1-based."""
        path = rec["model"] + ("/" + block if block else "")
        out = {}
        for rule in applied_rules(rec):
            parts = rule_parts(rule)
            mode = (rule.get("mode") or "").lower()
            if len(parts) >= 2 and mode != "exclude":
                if parts[0] == path and \
                        parts[1].lower() == metric:
                    obj = int(parts[2]) if len(parts) > 2 \
                        else 1
                    oc = int(parts[3]) if len(parts) > 3 \
                        else 1
                    out[(obj, oc)] = rule
        return out

    # ---------- coverage counting with filter ----------
    def objective_groups(metric, block, vec):
        """Group outcome vector into objectives."""
        if metric == "decision" and block == "Saturation" \
                and len(vec) == 4:
            return [vec[:2], vec[2:]]
        if metric == "condition" and len(vec) == 6:
            return [vec[0:2], vec[2:4], vec[4:6]]
        if metric == "mcdc" and len(vec) == 3:
            return [[v] for v in vec]
        return [list(vec)] if vec else []

    def metric_counts(rec, metric, block, ignore_desc):
        blocks = [block] if ignore_desc else \
            [b for b in descendants(block)
             if b == block or b.startswith(
                 (rec["root"] + "/") if rec["root"] else "")
             or not rec["root"]]
        if rec["root"]:
            blocks = [b for b in blocks
                      if b == rec["root"] or
                      b.startswith(rec["root"] + "/")]
        sat = tot = 0
        for b in blocks:
            if is_excluded(rec, b) is not None and b != block:
                continue
            vec = rec["data"]["outcomes"][b][metric]
            groups = objective_groups(metric, b, vec)
            just = justified_outcomes(rec, metric, b)
            for gi, group in enumerate(groups, 1):
                for oi, c in enumerate(group, 1):
                    tot += 1
                    if c > 0 or (gi, oi) in just:
                        sat += 1
        return sat, tot

    def parse_block(name, rec, a):
        need(name, a, 2, 3)
        path = text_arg(name, a[1], "مسیر بلوک")
        model = rec["model"]
        root_path = model + ("/" + rec["root"]
                             if rec["root"] else "")
        if path == root_path:
            block = rec["root"]
        elif path == model and not rec["root"]:
            block = ""
        elif path.startswith(model + "/"):
            block = path[len(model) + 1:]
            if rec["root"] and not (
                    block == rec["root"] or
                    block.startswith(rec["root"] + "/")):
                err(name, "مسیر بلوک از این داده نیست")
        else:
            err(name, "مسیر بلوک از این مدل نیست")
        if block not in ALL_BLOCKS:
            err(name, "بلوک در مدل شبیه‌سازی‌شده نیست")
        ignore = False
        if len(a) == 3:
            t = text_of(a[2])
            if t is not None:
                if t != "Normal":
                    err(name, "simMode فقط Normal است")
            else:
                ignore = bool(scalar(name, a[2],
                                     "ignoreDescendants"))
        return block, ignore

    OBJECTIVE_TEXT = {
        ("decision", "Saturation"): ["U >= LL", "U <= UL"],
        ("decision", "Gain/Logic"): ["Logic output"],
        ("decision", "Switch"): ["Switch control"],
        ("decision", "Relational"): ["Relational output"],
        ("decision", "Overflow"): ["Overflow saturation"],
        ("condition", "Gain/Logic"): [
            "Condition 1", "Condition 2", "Condition 3"],
        ("mcdc", "Gain/Logic"): [
            "Condition 1", "Condition 2", "Condition 3"],
        ("execution", ""): ["Block execution"],
        ("relationalboundary", "Relational"): [
            "Relational boundary"],
        ("overflowsaturation", "Overflow"): [
            "Overflow saturation"],
        ("table", "Gain/Gain Table"): ["Lookup table"],
    }

    def description_of(rec, metric, block):
        vec = rec["data"]["outcomes"][block][metric]
        groups = objective_groups(metric, block, vec)
        just = justified_outcomes(rec, metric, block)
        excl = is_excluded(rec, block)
        texts = OBJECTIVE_TEXT.get((metric, block), [])
        objectives = []
        justified_cov = 0
        rationale = ""
        for gi, group in enumerate(groups, 1):
            outcomes = []
            for oi, c in enumerate(group, 1):
                is_just = (gi, oi) in just
                if is_just and c == 0:
                    justified_cov += 1
                    rationale = just[(gi, oi)]["rationale"]
                outcomes.append({
                    "text": "true" if oi == 1 else "false",
                    "executionCount": sc(c),
                    "isFiltered": sc(1 if excl else 0),
                    "isJustified": sc(1 if is_just else 0),
                    "filterRationale":
                        just[(gi, oi)]["rationale"]
                        if is_just else ""})
            objectives.append({
                "text": texts[gi - 1] if gi - 1 < len(texts)
                        else f"{metric} objective {gi}",
                "outcome": StructArray(
                    ["text", "executionCount", "isFiltered",
                     "isJustified", "filterRationale"],
                    [outcomes]) if outcomes else
                    StructArray(
                        ["text", "executionCount",
                         "isFiltered", "isJustified",
                         "filterRationale"], [])})
        if excl is not None:
            rationale = excl["rationale"]
        fields = ["isFiltered", "justifiedCoverage",
                  "isJustified", "filterRationale", metric]
        return struct(fields, {
            "isFiltered": sc(1 if excl else 0),
            "justifiedCoverage": sc(justified_cov),
            "isJustified": sc(1 if justified_cov else 0),
            "filterRationale": rationale,
            metric: StructArray(["text", "outcome"],
                                [objectives]) if objectives
                    else StructArray(["text", "outcome"],
                                     [])})

    # ---------- constructors / simulation ----------
    def cvtest737(it, a):
        out = ORIG["cvtest"](it, a)
        ensure_test(out)
        return decorate(out)

    def parse_stop_time(name, a, start):
        stop = 10.0
        i = start
        while i < len(a):
            v = a[i]
            if is_struct(v):
                for k, val in v.data[0][0].items():
                    if k == "StopTime":
                        t = text_of(val)
                        stop = float(t) if t is not None \
                            else scalar(name, val, k)
                i += 1
            else:
                t = text_of(v)
                if t == "StopTime" and i + 1 < len(a):
                    val = a[i + 1]
                    tt = text_of(val)
                    stop = float(tt) if tt is not None \
                        else scalar(name, val, t)
                    i += 2
                else:
                    i += 1
        return stop

    def cvsim737(it, a):
        out = ORIG["cvsim"](it, a)
        # mirror the step-734 parse for the side registry
        tests = []
        i = 0
        while i < len(a):
            if text_of(a[i]) is not None and i == 0:
                tests.append((text_of(a[i]),
                              {"decision": 1, "condition": 0,
                               "mcdc": 0}, "Off", 0))
                i += 1
                break
            if kind_of(a[i]) == "cvtest":
                settings, enable, exclude = \
                    read_settings(a[i])
                model = text_of(a[i].data[0][0]["model"]) \
                    or ""
                tests.append((model, settings, enable,
                              exclude))
                i += 1
                continue
            break
        stop = parse_stop_time("cvsim", a, i)
        first = out[0] if isinstance(out, tuple) else out
        if len(tests) == 1 and kind_of(first) == "cvdata":
            model, settings, enable, exclude = tests[0]
            rec = {"kind": "cvdata", "id": id_of(first),
                   "model": model, "root": "",
                   "settings": settings, "stop_time": stop,
                   "type": "TEST_DATA", "filter": "",
                   "data": run_coverage(model, settings,
                                        stop),
                   "struct": first, "deleted": False,
                   "model_ref_enable": enable,
                   "exclude_top": exclude}
            S["objs"][rec["id"]] = rec
            S["active"][model] = rec
            S["cumulative"].setdefault(model, []).append(rec)
        elif kind_of(first) == "group":
            names = cell_items(first.data[0][0]["Names"]) \
                or []
            recs = []
            for (model, settings, enable, exclude) in tests:
                rec = {"kind": "cvdata",
                       "id": None, "model": model,
                       "root": "", "settings": settings,
                       "stop_time": stop,
                       "type": "TEST_DATA", "filter": "",
                       "data": run_coverage(
                           model, settings, stop),
                       "struct": None, "deleted": False,
                       "model_ref_enable": enable,
                       "exclude_top": exclude}
                recs.append(rec)
                S["active"][model] = rec
                S["cumulative"].setdefault(
                    model, []).append(rec)
            grec = {"kind": "group", "id": id_of(first),
                    "names": [text_of(x) or ""
                              for x in names],
                    "recs": recs, "struct": first,
                    "deleted": False, "name": ""}
            S["objs"][grec["id"]] = grec
            # give member recs real shells lazily via get
            for rec in recs:
                rec["group"] = grec
        return decorate_multi(out)

    def cvdata737(it, a):
        if a and kind_of(a[0]) == "cvdata":
            rec = need_data("cvdata", a[0])
            return decorate(a[0])
        out = ORIG["cvdata"](it, a)
        ensure_data(out)
        return decorate(out)

    def combine(it, ra, rb, op):
        if ra["model"] != rb["model"] or \
                ra["root"] != rb["root"]:
            err(op, "checksum مدل‌ها یکی نیست؛ "
                    "ترکیب نمی‌شود")
        data = copy.deepcopy(ra["data"])
        for b in ALL_BLOCKS:
            for m in METRICS:
                va = ra["data"]["outcomes"][b][m]
                vb = rb["data"]["outcomes"][b][m]
                if len(va) != len(vb):
                    if vb and not va:
                        data["outcomes"][b][m] = list(vb)
                    continue
                if op == "plus":
                    data["outcomes"][b][m] = [
                        x + y for x, y in zip(va, vb)]
                elif op == "minus":
                    data["outcomes"][b][m] = [
                        x if y == 0 else 0
                        for x, y in zip(va, vb)]
                else:
                    data["outcomes"][b][m] = [
                        min(x, y) for x, y in zip(va, vb)]
            if b in LEAF:
                lo_a, hi_a = ra["data"]["range"][b]
                lo_b, hi_b = rb["data"]["range"][b]
                if op == "plus":
                    data["range"][b] = (min(lo_a, lo_b),
                                        max(hi_a, hi_b))
                elif op == "mtimes":
                    data["range"][b] = (max(lo_a, lo_b),
                                        min(hi_a, hi_b))
        if op == "plus":
            data["table_counts"] = [
                x + y for x, y in zip(
                    ra["data"]["table_counts"],
                    rb["data"]["table_counts"])]
            data["brk_eq"] = [
                x + y for x, y in zip(ra["data"]["brk_eq"],
                                      rb["data"]["brk_eq"])]
            data["n"] = ra["data"]["n"] + rb["data"]["n"]
        else:
            data["table_counts"] = list(
                data["outcomes"]["Gain/Gain Table"]["table"])
        settings = {k: bool(ra["settings"][k] or
                            rb["settings"][k])
                    for k in ra["settings"]}
        rec, shell = new_data_rec(
            it, ra["model"], ra["root"], settings,
            ra["stop_time"], "DERIVED_DATA", data,
            filt=ra.get("filter", ""))
        rec["model_ref_enable"] = ra.get(
            "model_ref_enable", "Off")
        rec["exclude_top"] = ra.get("exclude_top", 0)
        return rec, shell

    def binop737(op_name):
        def fn(it, a):
            if len(a) == 2 and kind_of(a[0]) == "cvdata" \
                    and kind_of(a[1]) == "cvdata":
                _, shell = combine(
                    it, need_data(op_name, a[0]),
                    need_data(op_name, a[1]), op_name)
                return shell
            if len(a) == 2 and kind_of(a[0]) == "group" \
                    and kind_of(a[1]) == "group":
                ga, gb = ensure_group(a[0]), \
                    ensure_group(a[1])
                recs = []
                for ra in ga["recs"]:
                    match = [r for r in gb["recs"]
                             if r["model"] == ra["model"]]
                    if not match:
                        err(op_name, "گروه‌ها هم‌مدل نیستند")
                    rec, _ = combine(it, ra, match[0],
                                     op_name)
                    recs.append(rec)
                shell = ORIG["cvsim"](it, [
                    ORIG["cvtest"](it, [r["model"]])
                    for r in recs]) if len(recs) > 1 else \
                    recs[0]["struct"]
                if kind_of(shell) == "group":
                    grec = {"kind": "group",
                            "id": id_of(shell),
                            "names": [r["model"]
                                      for r in recs],
                            "recs": recs, "struct": shell,
                            "deleted": False, "name": ""}
                    S["objs"][grec["id"]] = grec
                    return decorate(shell)
                return shell
            return ORIG[op_name](it, a)
        return fn

    def eq737(it, a):
        if len(a) == 2 and kind_of(a[0]) in (
                "cvdata", "cvtest", "group") and \
                kind_of(a[1]) == kind_of(a[0]):
            return lg(id_of(a[0]) == id_of(a[1]))
        return ORIG["eq"](it, a)

    def ne737(it, a):
        if len(a) == 2 and kind_of(a[0]) in (
                "cvdata", "cvtest", "group") and \
                kind_of(a[1]) == kind_of(a[0]):
            return lg(id_of(a[0]) != id_of(a[1]))
        return ORIG["ne"](it, a)

    def extract737(it, a):
        if a and kind_of(a[0]) == "cvdata":
            need("extract", a, 2, 2)
            rec = need_data("extract", a[0])
            block, _ = parse_block("extract", rec, a)
            data = copy.deepcopy(rec["data"])
            _, shell = new_data_rec(
                it, rec["model"], block, rec["settings"],
                rec["stop_time"], "DERIVED_DATA", data,
                filt=rec.get("filter", ""))
            return shell
        return ORIG["extract"](it, a)

    # ---------- info functions ----------
    def info737(metric):
        name = metric + "info"

        def fn(it, a):
            if not a:
                err(name, "cvdata لازم است")
            rec = need_data(name, a[0])
            block, ignore = parse_block(name, rec, a)
            sat, tot = metric_counts(rec, metric, block,
                                     ignore)
            cov = row([sat, tot]) if tot else empty()
            return multi_out(it, [
                cov, description_of(rec, metric, block)])
        return fn

    def complexity737(it, a):
        if not a:
            err("complexityinfo", "cvdata لازم است")
        rec = need_data("complexityinfo", a[0])
        block, ignore = parse_block("complexityinfo", rec, a)
        blocks = [block] if ignore else descendants(block)
        if rec["root"]:
            blocks = [b for b in blocks
                      if b == rec["root"] or
                      b.startswith(rec["root"] + "/")]
        total = sum(LOCAL_COMPLEXITY[b] for b in blocks
                    if is_excluded(rec, b) is None
                    or b == block)
        if block in LEAF and total == 0:
            total = 1
        return row([total, LOCAL_COMPLEXITY[block]])

    def sigrange737(it, a):
        if not a:
            err("sigrangeinfo", "cvdata لازم است")
        rec = need_data("sigrangeinfo", a[0])
        block, _ = parse_block("sigrangeinfo", rec, a)
        if block not in LEAF:
            return multi_out(it, [empty(), empty()])
        lo, hi = rec["data"]["range"][block]
        return multi_out(it, [sc(lo), sc(hi)])

    def sigsize737(it, a):
        if not a:
            err("sigsizeinfo", "cvdata لازم است")
        rec = need_data("sigsizeinfo", a[0])
        block, _ = parse_block("sigsizeinfo", rec, a)
        if block not in LEAF:
            return empty()
        return row([1, 1])

    def table737(it, a):
        if not a:
            err("tableinfo", "cvdata لازم است")
        rec = need_data("tableinfo", a[0])
        block, _ = parse_block("tableinfo", rec, a)
        if block != "Gain/Gain Table":
            return multi_out(it, [empty(), empty(),
                                  cell_col([])])
        counts = rec["data"]["table_counts"]
        cov = row([sum(1 for c in counts if c > 0),
                   len(counts)])
        brk = cell_col([sc(c) for c in rec["data"]["brk_eq"]])
        return multi_out(it, [cov, row(counts), brk])

    def get_coverage737(it, a):
        need("getCoverageInfo", a, 3, 4)
        rec = need_data("getCoverageInfo", a[0])
        metric = text_arg("getCoverageInfo", a[2], "metric")
        metric = metric.strip().lower()
        if metric not in METRICS:
            err("getCoverageInfo", "metric ناشناخته است")
        block, ignore = parse_block(
            "getCoverageInfo", rec,
            [a[0], a[1]] + ([a[3]] if len(a) == 4 else []))
        sat, tot = metric_counts(rec, metric, block, ignore)
        cov = row([sat, tot]) if tot else empty()
        return multi_out(it, [
            cov, description_of(rec, metric, block)])

    # ---------- save / load / results / report ----------
    def rec_to_json(rec):
        data = rec["data"]
        return {
            "format": "taraz-cvt-737",
            "model": rec["model"], "root": rec["root"],
            "settings": rec["settings"],
            "stop_time": rec["stop_time"],
            "type": rec["type"],
            "filter": rec.get("filter", ""),
            "outcomes": data["outcomes"],
            "range": {k: list(v)
                      for k, v in data["range"].items()},
            "table_counts": data["table_counts"],
            "brk_eq": data["brk_eq"], "n": data["n"]}

    def rec_from_json(it, item):
        settings = {k: bool(item["settings"][k])
                    for k in ("decision", "condition",
                              "mcdc")}
        data = run_coverage(item["model"], settings,
                            float(item["stop_time"]))
        data["outcomes"] = {
            b: {m: list(item["outcomes"][b][m])
                for m in METRICS} for b in ALL_BLOCKS}
        data["range"] = {k: tuple(v) for k, v in
                         item["range"].items()}
        data["table_counts"] = list(item["table_counts"])
        data["brk_eq"] = list(item["brk_eq"])
        data["n"] = int(item["n"])
        rec, shell = new_data_rec(
            it, item["model"], item.get("root", ""),
            settings, float(item["stop_time"]),
            item.get("type", "TEST_DATA"), data,
            filt=item.get("filter", ""))
        return rec, shell

    def cvt_path(fname):
        return fname if fname.lower().endswith(".cvt") \
            else fname + ".cvt"

    def cvsave737(it, a):
        need("cvsave", a, 2)
        fname = text_arg("cvsave", a[0], "نام فایل")
        vals = list(a[1:])
        if len(vals) == 1 and text_of(vals[0]) is not None:
            model = text_of(vals[0])
            act = S["active"].get(model)
            if act is None:
                return ORIG["cvsave"](it, a)
            recs = [act]
        elif all(kind_of(v) == "cvtest" for v in vals):
            recs = []
            for v in vals:
                trec = ensure_test(v)
                data = run_coverage(
                    trec["model"], trec["settings"], 0.0)
                recs.append({
                    "kind": "cvdata", "id": None,
                    "model": trec["model"], "root": "",
                    "settings": trec["settings"],
                    "stop_time": 0.0, "type": "TEST_DATA",
                    "filter": "", "data": data,
                    "struct": None, "deleted": False})
        else:
            recs = collect_data("cvsave", vals)
        payload = {"format": "taraz-cvt-737",
                   "records": [rec_to_json(r) for r in recs]}
        with open(cvt_path(fname), "w",
                  encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False)
        # keep the step-734 in-memory registry in sync
        try:
            ORIG["cvsave"](it, a)
        except Exception:
            pass
        return empty()

    def cvload737(it, a):
        need("cvload", a, 1, 2)
        fname = text_arg("cvload", a[0], "نام فایل")
        path = cvt_path(fname)
        if os.path.isfile(path):
            try:
                with open(path, encoding="utf-8") as fh:
                    payload = json.load(fh)
            except Exception:
                payload = None
            if isinstance(payload, dict) and \
                    payload.get("format") == \
                    "taraz-cvt-737":
                recs, shells = [], []
                for item in payload["records"]:
                    rec, shell = rec_from_json(it, item)
                    recs.append(rec)
                    shells.append(shell)
                restore = True
                if len(a) == 2:
                    restore = bool(scalar(
                        "cvload", a[1], "restoreTotal"))
                for rec in recs:
                    S["active"][rec["model"]] = rec
                    if restore:
                        S["cumulative"].setdefault(
                            rec["model"], []).append(rec)
                    else:
                        S["cumulative"][rec["model"]] = [rec]
                tests = cell_col([
                    decorate(test_struct_of({
                        "id": r["id"], "model": r["model"],
                        "settings": r["settings"]}))
                    for r in recs])
                if len(recs) == 1:
                    data = shells[0]
                else:
                    shell = ORIG["cvsim"](it, [
                        ORIG["cvtest"](it, [r["model"]])
                        for r in recs])
                    grec = {"kind": "group",
                            "id": id_of(shell),
                            "names": [r["model"]
                                      for r in recs],
                            "recs": recs, "struct": shell,
                            "deleted": False, "name": ""}
                    S["objs"][grec["id"]] = grec
                    data = decorate(shell)
                return multi_out(it, [tests, data])
        out = ORIG["cvload"](it, a)
        if isinstance(out, tuple):
            tests, data = out[0], out[1]
            for t in cell_items(tests) or []:
                ensure_test(t)
                decorate(t)
            ensure_any(data)
            return multi_out(it, [tests, decorate(data)])
        return decorate_multi(out)

    def cvresults737(it, a):
        need("cvresults", a, 1, 2)
        model = text_arg("cvresults", a[0], "نام مدل")
        if len(a) == 2 and text_of(a[1]) == "clear":
            S["active"].pop(model, None)
            S["cumulative"].pop(model, None)
            ORIG["cvresults"](it, a)
            return empty()
        if len(a) == 2:
            # load from file through our cvload path
            fname = text_of(a[1])
            if fname is None:
                err("cvresults", "نام فایل متن باشد")
            cvload737(it, [a[1]])
            if model not in S["active"]:
                err("cvresults",
                    "دادهٔ این مدل در فایل نیست")
        rec = S["active"].get(model)
        if rec is None:
            out = ORIG["cvresults"](it, [a[0]])
            return out
        cum_recs = S["cumulative"].get(model, [rec])
        if len(cum_recs) > 1:
            cum = cum_recs[0]
            cum_shell = None
            for other in cum_recs[1:]:
                cum, cum_shell = combine(it, cum, other,
                                         "plus")
        else:
            cum, cum_shell = rec, decorate(rec["struct"]) \
                if rec["struct"] is not None else \
                data_struct_of(rec, ORIG["cvdata"](it, []))
        act_shell = decorate(rec["struct"]) \
            if rec["struct"] is not None else \
            data_struct_of(rec, ORIG["cvdata"](it, []))
        return multi_out(it, [act_shell, cum_shell])

    def percent(sat, tot):
        return 100.0 * sat / tot if tot else 0.0

    def cvhtml737(it, a):
        need("cvhtml", a, 2)
        fname = text_arg("cvhtml", a[0], "نام گزارش")
        vals = list(a[1:])
        if vals and text_of(vals[-1]) is not None:
            opt = text_of(vals[-1])
            if opt.startswith("-"):
                for part in opt.split():
                    if not re.fullmatch(
                            r"-([A-Za-z]+)=([01])", part):
                        err("cvhtml",
                            "گزینهٔ گزارش نادرست است")
                vals = vals[:-1]
            elif opt in ("Normal", "SIL", "PIL"):
                if opt != "Normal":
                    err("cvhtml", "simMode فقط Normal است")
                vals = vals[:-1]
        recs = collect_data("cvhtml", vals)
        lines = ["<html><head><title>Coverage Report"
                 "</title></head><body>"]
        for r in recs:
            model = r["model"]
            lines.append(f"<h1>{model}</h1><table>")
            for metric in ("execution", "decision",
                           "condition", "mcdc"):
                sat, tot = metric_counts(
                    r, metric, r["root"], False)
                if tot:
                    lines.append(
                        f"<tr><td>{metric}</td>"
                        f"<td>{sat}/{tot}</td>"
                        f"<td>{percent(sat, tot):.1f}%</td>"
                        "</tr>")
            for rule in applied_rules(r):
                lines.append(
                    "<tr><td>filter</td>"
                    f"<td>{rule['selector']}</td>"
                    f"<td>{rule['rationale']}</td></tr>")
            lines.append("</table>")
        lines.append("</body></html>")
        html = "\n".join(lines)
        path = fname if fname.lower().endswith(
            (".html", ".htm")) else fname + ".html"
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(html)
        return html

    def cvmodelview737(it, a):
        need("cvmodelview", a, 1, 2)
        rec = need_data("cvmodelview", a[0])
        if len(a) == 2 and text_of(a[1]) != "Normal":
            err("cvmodelview", "simMode فقط Normal است")
        model = rec["model"]
        blocks = []
        for b in LEAF:
            if rec["root"] and not (
                    b == rec["root"] or
                    b.startswith(rec["root"] + "/")):
                continue
            sat, tot = metric_counts(rec, "decision", b,
                                     True)
            blocks.append({
                "block": model + "/" + b,
                "decisionPercent": sc(percent(sat, tot))})
        return struct(
            ["model", "blocks"],
            {"model": model,
             "blocks": StructArray(
                 ["block", "decisionPercent"],
                 [blocks]) if blocks else StructArray(
                     ["block", "decisionPercent"], [])})

    def cvexit737(it, a):
        need("cvexit", a, 0, 0)
        S["active"].clear()
        S["cumulative"].clear()
        try:
            ORIG["cvexit"](it, a)
        except Exception:
            pass
        return empty()

    def slcovmex737(it, a):
        return ORIG["slcovmex"](it, a)

    def all_names737(it, a):
        need("allNames", a, 1, 2)
        if kind_of(a[0]) == "group":
            grec = ensure_group(a[0])
            if len(a) == 2:
                mode = text_arg("allNames", a[1], "simMode")
                if mode != "Normal":
                    return cell_col([])
            return cell_col(grec["names"])
        if kind_of(a[0]) == "cvdata":
            rec = need_data("allNames", a[0])
            if len(a) == 2 and text_of(a[1]) != "Normal":
                return cell_col([])
            return cell_col([rec["model"]])
        return ORIG["allNames"](it, a)

    def get_all737(it, a):
        need("getAll", a, 1, 1)
        if kind_of(a[0]) != "group":
            err("getAll", "cv.cvdatagroup لازم است")
        grec = ensure_group(a[0])
        shells = []
        for rec in grec["recs"]:
            if rec["struct"] is None:
                shell = ORIG["cvdata"](it, [])
                rec["id"] = id_of(shell)
                S["objs"][rec["id"]] = rec
                shells.append(data_struct_of(rec, shell))
            else:
                shells.append(decorate(rec["struct"]))
        return cell_col(shells)

    def all_sim_modes737(it, a):
        need("allSimulationModes", a, 1, 1)
        if kind_of(a[0]) != "group":
            err("allSimulationModes",
                "cv.cvdatagroup لازم است")
        grec = ensure_group(a[0])
        return cell_col(["Normal"] * len(grec["recs"]))

    # ---------- filter methods ----------
    def rules737(it, a):
        need("rules", a, 1, 1)
        if kind_of(a[0]) == "filter" or \
                text_of(a[0]) is not None:
            rec = filter_rec("rules", a[0], create=True)
            return cell_col([rule_struct(r)
                             for r in rec["rules"]])
        return ORIG["rules"](it, a)

    def remove_rule737(it, a):
        need("removeRule", a, 2, 2)
        if kind_of(a[0]) == "filter" or \
                text_of(a[0]) is not None:
            rec = filter_rec("removeRule", a[0])
            idx = int(scalar("removeRule", a[1],
                             "شاخص قاعده"))
            if idx < 1 or idx > len(rec["rules"]):
                err("removeRule",
                    "شاخص قاعده بیرون از بازه است")
            rec["rules"].pop(idx - 1)
            return sc(len(rec["rules"]))
        return ORIG["removeRule"](it, a)

    def add_rule737(it, a):
        if len(a) == 2 and (kind_of(a[0]) == "filter" or
                            text_of(a[0]) is not None and
                            text_of(a[0]) in S["filters"]):
            rec = filter_rec("addRule", a[0], create=True)
            rec["rules"].append(parse_rule("addRule", a[1]))
            return sc(len(rec["rules"]))
        if len(a) == 2 and text_of(a[0]) is not None and \
                (text_of(a[1]) is not None or
                 is_struct(a[1])):
            # name channel: a fresh filter key with a
            # selector rule; FIS addRule takes a struct
            # first argument, never text
            rec = filter_rec("addRule", a[0], create=True)
            rec["rules"].append(parse_rule("addRule", a[1]))
            return sc(len(rec["rules"]))
        return ORIG["addRule"](it, a)

    def set_filter_name737(it, a):
        need("setFilterName", a, 2, 2)
        rec = filter_rec("setFilterName", a[0], create=True)
        rec["name"] = text_arg("setFilterName", a[1],
                               "نام فیلتر")
        return empty()

    def filter_name737(it, a):
        need("filterName", a, 1, 1)
        rec = filter_rec("filterName", a[0], create=True)
        return rec["name"]

    def set_filter_desc737(it, a):
        need("setFilterDescription", a, 2, 2)
        rec = filter_rec("setFilterDescription", a[0],
                         create=True)
        desc = text_arg("setFilterDescription", a[1],
                        "شرح فیلتر")
        rec["description"] = desc
        if "|" in desc:
            sel, rat = desc.split("|", 1)
            rec["rules"].append(
                {"selector": sel.strip(),
                 "rationale": rat.strip(), "mode": ""})
        return empty()

    def filter_desc737(it, a):
        need("filterDescription", a, 1, 1)
        rec = filter_rec("filterDescription", a[0],
                         create=True)
        return rec["description"]

    # ---------- generic object surface ----------
    PROPS = {
        "cvtest": ["model", "settings", "modelRefSettings"],
        "cvdata": ["version", "ID", "type", "test",
                   "checksum", "modelinfo", "filter",
                   "simMode", "startTime", "stopTime",
                   "excludeInactiveVariants"],
        "cv.cvdatagroup": ["name"],
        "slcoverage.Filter": ["Name", "Description"],
        "slcoverage.FilterRule": ["selector", "rationale",
                                  "mode"],
    }
    METHODS = {
        "cvtest": list(TEST_M),
        "cvdata": list(DATA_M),
        "cv.cvdatagroup": list(GROUP_M),
        "slcoverage.Filter": list(FILTER_M),
        "slcoverage.FilterRule": [],
    }
    WRITABLE = {
        "cvdata": {"filter"},
        "cv.cvdatagroup": {"name"},
        "cvtest": {"settings", "modelRefSettings"},
    }

    def class737(it, a):
        if a:
            oc = object_class(a[0])
            if oc:
                return oc
        return ORIG["class"](it, a)

    def isa737(it, a):
        if len(a) == 2:
            oc = object_class(a[0])
            name = text_of(a[1])
            if oc and name is not None:
                return lg(name.strip() == oc)
        return ORIG["isa"](it, a)

    def isobject737(it, a):
        if a and object_class(a[0]):
            return lg(True)
        return ORIG["isobject"](it, a)

    def properties737(it, a):
        if len(a) == 1:
            oc = object_class(a[0])
            if oc is None:
                t = text_of(a[0])
                if t is not None and t.strip() in PROPS:
                    oc = t.strip()
            if oc:
                return cell_col(PROPS[oc])
        return ORIG["properties"](it, a)

    def methods737(it, a):
        if len(a) == 1:
            oc = object_class(a[0])
            if oc is None:
                t = text_of(a[0])
                if t is not None and t.strip() in METHODS:
                    oc = t.strip()
            if oc:
                return cell_col(METHODS[oc])
        return ORIG["methods"](it, a)

    def delete737(it, a):
        if a and kind_of(a[0]) in ("cvdata", "cvtest",
                                   "group", "filter"):
            rec = ensure_any(a[0])
            if rec is not None:
                rec["deleted"] = True
            return empty()
        return ORIG["delete"](it, a)

    def isvalid737(it, a):
        if a and kind_of(a[0]) in ("cvdata", "cvtest",
                                   "group", "filter"):
            rec = ensure_any(a[0])
            return lg(rec is not None and
                      not rec.get("deleted", False))
        return ORIG["isvalid"](it, a)

    def prop_values(rec):
        obj = rec.get("struct")
        d = obj.data[0][0] if obj is not None else {}
        oc = CLASS_OF[rec["kind"]]
        vals = {}
        for k in PROPS.get(oc, []):
            if k in d:
                vals[k] = d[k]
            elif k == "name":
                vals[k] = rec.get("name", "")
            elif k == "filter":
                vals[k] = rec.get("filter", "")
            else:
                vals[k] = empty()
        return vals

    def get737(it, a):
        if a and kind_of(a[0]) == "group" and len(a) >= 2 \
                and text_of(a[1]) is not None:
            grec = ensure_group(a[0])
            name = text_of(a[1])
            mode = text_of(a[2]) if len(a) >= 3 else None
            if mode is not None and mode != "Normal":
                return empty()
            for rec in grec["recs"]:
                if rec["model"] == name:
                    if rec["struct"] is None:
                        shell = ORIG["cvdata"](it, [])
                        rec["id"] = id_of(shell)
                        S["objs"][rec["id"]] = rec
                        return data_struct_of(rec, shell)
                    return decorate(rec["struct"])
            return empty()
        if a and kind_of(a[0]) in ("cvdata", "cvtest",
                                   "group", "filter"):
            rec = ensure_any(a[0])
            if rec is not None:
                rec["struct"] = a[0]
                vals = prop_values(rec)
                if len(a) == 1:
                    fields = list(vals)
                    return StructArray(fields, [[vals]])
                t = text_of(a[1])
                if t is None or t not in vals:
                    err("get", f"ویژگی '{t}' نیست")
                return vals[t]
        return ORIG["get"](it, a)

    def apply_filter(rec, val):
        t = text_of(val)
        if t is None:
            if kind_of(val) == "filter":
                frec = rec_of(val, ("filter",))
                t = frec["key"] if frec else None
            if t is None:
                err("set", "filter نام فایل فیلتر باشد")
        rec["filter"] = t
        if rec.get("struct") is not None:
            set_fields(rec["struct"], {"filter": t})
        return rec.get("struct")

    def set737(it, a):
        if a and kind_of(a[0]) in ("cvdata", "cvtest",
                                   "group"):
            rec = ensure_any(a[0])
            if rec is not None:
                rec["struct"] = a[0]
                oc = CLASS_OF[rec["kind"]]
                if len(a) == 1:
                    return cell_col(sorted(
                        WRITABLE.get(oc, set())))
                if len(a) % 2 == 0:
                    err("set", "جفت نام-مقدار لازم است")
                for i in range(1, len(a), 2):
                    t = text_of(a[i])
                    if t is None:
                        err("set", "نام ویژگی متن باشد")
                    prop = t.strip()
                    if rec["kind"] == "cvdata" and \
                            prop == "filter":
                        apply_filter(rec, a[i + 1])
                    elif rec["kind"] == "group" and \
                            prop == "name":
                        rec["name"] = text_arg(
                            "set", a[i + 1], "name")
                        set_fields(a[0],
                                   {"name": rec["name"]})
                    elif prop in WRITABLE.get(oc, set()):
                        set_fields(a[0], {prop: a[i + 1]})
                    else:
                        err("set", f"ویژگی '{prop}' "
                                   "نوشتنی نیست")
                return a[0]
        return ORIG["set"](it, a)

    # ---------- hooks ----------
    def assign_hook(value, prop, val):
        kind = kind_of(value)
        if kind is None:
            if PREV_ASSIGN is not None:
                return PREV_ASSIGN(value, prop, val)
            return None
        rec = ensure_any(value)
        if rec is None:
            if PREV_ASSIGN is not None:
                return PREV_ASSIGN(value, prop, val)
            return None
        rec["struct"] = value
        oc = CLASS_OF[kind]
        if kind == "cvdata" and prop == "filter":
            apply_filter(rec, val)
            return value
        if kind == "group" and prop == "name":
            t = text_of(val)
            if t is None:
                err(oc, "name متن باشد")
            rec["name"] = t
            set_fields(value, {"name": t})
            return value
        if prop in WRITABLE.get(oc, set()):
            set_fields(value, {prop: val})
            return value
        if prop in PROPS.get(oc, []) or prop in (
                "ID", "model", "modelinfo", "checksum",
                "type", "test", "Names"):
            err(oc, f"ویژگی '{prop}' فقط‌خواندنی است")
        if PREV_ASSIGN is not None:
            return PREV_ASSIGN(value, prop, val)
        return None

    _mr._HANDLE_STRUCT_ASSIGN_HOOK = assign_hook

    def binop_hook(op, x, y):
        if op in ("+", "-", "*") and \
                kind_of(x) == "cvdata" and \
                kind_of(y) == "cvdata":
            name = {"+": "plus", "-": "minus",
                    "*": "mtimes"}[op]
            # no interpreter handle here; shells need one
            # only for ORIG cvdata(), which ignores it
            _, shell = combine(None, need_data(name, x),
                               need_data(name, y), name)
            return shell
        if op in ("+", "-", "*") and \
                kind_of(x) == "group" and \
                kind_of(y) == "group":
            name = {"+": "plus", "-": "minus",
                    "*": "mtimes"}[op]
            return binop737(name)(None, [x, y])
        if op in ("==", "~=") and kind_of(x) in (
                "cvdata", "cvtest", "group") and \
                kind_of(y) == kind_of(x):
            same = id_of(x) == id_of(y)
            return lg(same if op == "==" else not same)
        if PREV_BINOP is not None:
            return PREV_BINOP(op, x, y)
        return None

    _mr._SYS_BINOP_HOOK = binop_hook

    # ---------- registration ----------
    NEW = {"getAll": get_all737,
           "allSimulationModes": all_sim_modes737}
    HELP_NEW = {
        "getAll": (
            "covDataArray = getAll(cvdg)\n"
            "همهٔ cvdataهای گروه cv.cvdatagroup.\n"
            f"مثال: t1=cvtest('{M}'); t2=cvtest('{M}');"
            " g=cvsim(t1,t2); s=numel(getAll(g));"),
        "allSimulationModes": (
            "modes = allSimulationModes(cvdg)\n"
            "حالت‌های شبیه‌سازی cvdataهای گروه.\n"
            f"مثال: t1=cvtest('{M}'); t2=cvtest('{M}');"
            " g=cvsim(t1,t2);"
            " s=numel(allSimulationModes(g));"),
    }
    OVERRIDES = {
        "cvtest": cvtest737, "cvsim": cvsim737,
        "cvdata": cvdata737, "cvload": cvload737,
        "cvsave": cvsave737, "cvresults": cvresults737,
        "cvhtml": cvhtml737, "cvmodelview": cvmodelview737,
        "cvexit": cvexit737, "slcovmex": slcovmex737,
        "allNames": all_names737,
        "executioninfo": info737("execution"),
        "conditioninfo": info737("condition"),
        "decisioninfo": info737("decision"),
        "mcdcinfo": info737("mcdc"),
        "getCoverageInfo": get_coverage737,
        "complexityinfo": complexity737,
        "overflowsaturationinfo":
            info737("overflowsaturation"),
        "relationalboundaryinfo":
            info737("relationalboundary"),
        "sigrangeinfo": sigrange737,
        "sigsizeinfo": sigsize737,
        "tableinfo": table737,
        "rules": rules737, "removeRule": remove_rule737,
        "setFilterName": set_filter_name737,
        "filterName": filter_name737,
        "setFilterDescription": set_filter_desc737,
        "filterDescription": filter_desc737,
        "extract": extract737, "addRule": add_rule737,
        "class": class737, "isa": isa737,
        "isobject": isobject737,
        "properties": properties737,
        "methods": methods737, "delete": delete737,
        "isvalid": isvalid737, "get": get737,
        "set": set737, "plus": binop737("plus"),
        "minus": binop737("minus"),
        "mtimes": binop737("mtimes"),
        "eq": eq737, "ne": ne737,
    }
    HELP_FIX = {
        "cvsave": (
            "cvsave(fileName,covData)\n"
            "ذخیرهٔ تنظیمات و نتایج پوشش در فایل .cvt؛ "
            "خروجی ندارد.\n"
            f"مثال: d=cvsim('{M}'); cvsave('cov737',d);"
            " s=exist('cov737.cvt','file');"),
        "cvexit": (
            "cvexit\n"
            "خروج از محیط پوشش و پاک‌کردن نتایج فعال؛ "
            "خروجی ندارد.\n"
            "مثال: cvexit; s=1;"),
        "removeRule": (
            "removeRule(filt,index)\n"
            "حذف قاعدهٔ فیلتر پوشش با شاخص؛ خروجی ندارد.\n"
            "مثال: setFilterDescription('f737r',"
            "'Saturation|edge'); removeRule('f737r',1);"
            " s=numel(rules('f737r'));"),
        "setFilterName": (
            "setFilterName(filt,name)\n"
            "نام فیلتر پوشش را می‌نشاند؛ خروجی ندارد.\n"
            "مثال: setFilterName('f737n','MyFilter');"
            " s=strcmp(filterName('f737n'),'MyFilter');"),
        "setFilterDescription": (
            "setFilterDescription(filt,description)\n"
            "شرح فیلتر پوشش را می‌نشاند؛ خروجی ندارد.\n"
            "مثال: setFilterDescription('f737d','desc');"
            " s=strcmp(filterDescription('f737d'),"
            "'desc');"),
        "extract": (
            "subData = extract(cvdo,subsystem)\n"
            "دادهٔ پوشش زیرسیستم را از دادهٔ سطح سیستم "
            "برمی‌دارد؛ روی ورودی دیگر رفتار پیشین.\n"
            f"مثال: d=cvsim('{M}');"
            f" sub=extract(d,'{M}/Gain');"
            f" s=decisioninfo(sub,'{M}/Gain'); s=s(2);"),
        "addRule": (
            "addRule(filt,rule)\n"
            "قاعدهٔ فیلتر پوشش را می‌افزاید؛ روی FIS "
            "رفتار پیشین.\n"
            "مثال: setFilterName('f737a','F');"
            f" addRule('f737a','{M}/Saturation|edge');"
            " s=numel(rules('f737a'));"),
        "plus": (
            "plus(cvdo1,cvdo2) — covData = cvdo1 + cvdo2\n"
            "اجتماع داده‌های پوشش؛ روی ورودی دیگر رفتار "
            "پیشین.\n"
            f"مثال: d=cvsim('{M}'); e=cvsim('{M}');"
            f" u=d+e; s=decisioninfo(u,'{M}'); s=s(2);"),
    }

    out = {}
    for nm, fn in OVERRIDES.items():
        arity = ORIG_ARITY[nm]
        if nm in ("cvsave", "setFilterName",
                  "setFilterDescription", "removeRule"):
            arity = (-1, 0)
        if nm == "cvexit":
            arity = (0, 0)
        if nm == "getCoverageInfo":
            arity = (-1, 2)
        if nm == "allNames":
            arity = (-1, 1)
        out[nm] = (fn, HELP_FIX.get(nm, ORIG_HELP[nm]),
                   arity, cat)
    for nm, fn in NEW.items():
        out[nm] = (fn, HELP_NEW[nm], (-1, 1), cat)
    return out
