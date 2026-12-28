"""گام ۷۳۴ — هستهٔ Simulink Coverage (لاین ۲).

نامزدها با grep در PHASES-fa.md و BACKLOG-fa.md سنجیده
شدند: Database (گام ۶۵۰) و Financial (۵۸۶) و Econometrics
(۵۲۲) و Risk Management (۵۹۴) پیش‌تر فاز شده بودند؛
Simulink Requirements و Simulink Test و Report Generatorها
APIشان تقریباً سراسر نقطه‌دار است (slreq.* و sltest.* و
mlreportgen.* و slreportgen.*) و MATLAB Compiler و
Spreadsheet Link و Trading و Datafeed نام سادهٔ مستند
غایبِ دست‌کم بیست‌تایی نمی‌دهند، پس صادقانه رد شدند و
Simulink Coverage برگزیده شد: ۲۸ نام سادهٔ مستند غایب
(۲۲ نام هسته و ۶ روش slcoverage.Filter) پیش از ساخت در
برابر mr.BUILTINS راستی‌آزمایی شد (جمع کل هنگام بررسی
۵۸۵۴ بود و با لاین‌های موازی در حرکت است؛ افزودهٔ این
فایل دقیقاً ۲۸ است). قراردادها از صفحه‌های رسمی MathWorks
Simulink Coverage خوانده شد: cvtest با settings.decision
و condition و mcdc و modelRefSettings.enable و
excludeTopModel، cvsim با مدل یا cvtest و paramStruct و
خروجی دوم، cvdata با modelinfo و checksum و type از نوع
TEST_DATA و DERIVED_DATA و عملگرهای اجتماع و تفاضل و
اشتراک، توابع info با خروجی [satisfied total] و
ignoreDescendants و مثال مستند decisioninfo بلوک
Saturation با [3 4] و ۷۵ درصد، complexityinfo با
[total local] و مثال Gain با [1 0] و Switch با [1 1]،
sigrangeinfo با [min max] و برگِ غیربرگی خالی، tableinfo
با شمارش بازه‌ها و برابری نقطهٔ شکست، cvhtml با گزینهٔ
'-sRT=0'، cvsave و cvload و cvresults و cvexit و
cvmodelview و slcovmex و allNames گروه و روش‌های فیلتر
rules و removeRule و setFilterName و filterName و
setFilterDescription و filterDescription. مدل واقعی
Simulink نیست: مدل شبیه‌سازی‌شدهٔ درون‌حافظه‌ای با بلوک‌های
Saturation و Gain/Logic و Gain/Gain Table و Switch و
Relational و Overflow و تحریک تحلیلی قطعی روی شبکهٔ
۰٫۱ ثانیه تا StopTime است؛ مرزها در fuzz734-fa.md با
D1 تا D8 ثبت است و عددی ساخته نشد. نام‌های نقطه‌دار
cv.cvdatagroup و slcoverage.Filter ساخته نشدند و نام
موجودی override نمی‌شود (extract و addRule از آنِ
جعبه‌ابزارهای دیگرند). سیم‌کشی با glob خودکار ext_*.py در
mr.py است؛ mr.py دست نخورد و وابستگی تازه‌ای افزوده نشد.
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
    cat = "Simulink Coverage"

    # registry: structs are value snapshots carrying an ID;
    # live state (coverage records, saved files, active
    # results, filters) sits here
    S = {"objs": {}, "next": 1, "files": {}, "active": {},
         "cumulative": {}, "filters": {}, "reports": {}}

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

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def need(name, a, lo, hi=None):
        if len(a) < lo or (hi is not None and len(a) > hi):
            err(name, "شمار ورودی نادرست است")

    def sc(x):
        return np.array([[float(x)]])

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

    def new_id():
        i = S["next"]
        S["next"] += 1
        return i

    def rec_of(v):
        if is_struct(v) and v.size == 1 and "ID" in v.fields:
            try:
                i = int(np.asarray(v.data[0][0]["ID"],
                                   dtype=float).ravel()[0])
            except Exception:
                return None
            return S["objs"].get(i)
        return None

    def need_rec(name, v, kinds, what):
        r = rec_of(v)
        if r is None or r["kind"] not in kinds:
            err(name, f"{what} لازم است")
        return r

    def text_arg(name, v, what):
        t = text_of(v)
        if t is None or not t:
            err(name, f"{what} متن لازم است")
        return t

    # ---------- simulated model ----------
    def stimulus(stop_time):
        """Deterministic analytic stimulus, 0.1 s grid."""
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
        """Outcome execution-count vectors per block/metric."""
        ts, u, conds = stimulus(stop_time)
        out = {b: {m: [] for m in METRICS} for b in ALL_BLOCKS}
        rng = {}
        # execution: one outcome per leaf block
        for b in LEAF:
            out[b]["execution"] = [len(ts)]
        # Saturation: two decisions (u>1, u<-1), 4 outcomes
        out["Saturation"]["decision"] = [
            sum(1 for x in u if x > 1.0),
            sum(1 for x in u if x <= 1.0),
            sum(1 for x in u if x < -1.0),
            sum(1 for x in u if x >= -1.0)]
        # Logic: AND of three conditions
        logic = [all(c) for c in conds]
        out["Gain/Logic"]["decision"] = [
            sum(logic), len(logic) - sum(logic)]
        out["Gain/Logic"]["condition"] = [
            sum(1 for c in conds if c[i] == v)
            for i in range(3) for v in (True, False)]
        # MCDC unique-cause independence per condition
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
        # Switch: decision u>=0
        out["Switch"]["decision"] = [
            sum(1 for x in u if x >= 0.0),
            sum(1 for x in u if x < 0.0)]
        # Relational: decision u>=0.5, boundary tol 0.05
        out["Relational"]["decision"] = [
            sum(1 for x in u if x >= 0.5),
            sum(1 for x in u if x < 0.5)]
        out["Relational"]["relationalboundary"] = [
            sum(1 for x in u if x < 0.45),
            sum(1 for x in u if 0.45 <= x <= 0.55),
            sum(1 for x in u if x > 0.55)]
        # Overflow: int8 saturation of round(100u)
        vals = [round(100.0 * x) for x in u]
        out["Overflow"]["decision"] = [
            sum(1 for v in vals if v > 127 or v < -128),
            sum(1 for v in vals if -128 <= v <= 127)]
        out["Overflow"]["overflowsaturation"] = [
            sum(1 for v in vals if v > 127),
            sum(1 for v in vals if v < -128)]
        # Gain Table: interval execution counts
        counts = [0] * (len(BREAKPOINTS) + 1)
        brk_eq = [0] * len(BREAKPOINTS)
        for x in u:
            idx = sum(1 for bp in BREAKPOINTS if x > bp)
            counts[idx] += 1
            for i, bp in enumerate(BREAKPOINTS):
                if x == bp:
                    brk_eq[i] += 1
        out["Gain/Gain Table"]["table"] = counts
        # signal ranges of leaf outputs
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
        # settings gating: mcdc implies condition+decision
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

    def metric_counts(rec, metric, block, ignore_desc):
        blocks = [block] if ignore_desc else descendants(block)
        sat = tot = 0
        for b in blocks:
            vec = rec["data"]["outcomes"][b][metric]
            sat += sum(1 for c in vec if c > 0)
            tot += len(vec)
        return sat, tot

    def checksum_of(model):
        h = 0
        for ch in model:
            h = (h * 131 + ord(ch)) % 2147483647
        return h

    # ---------- struct builders ----------
    def settings_struct(s):
        return struct(
            ["decision", "condition", "mcdc"],
            {"decision": sc(1 if s["decision"] else 0),
             "condition": sc(1 if s["condition"] else 0),
             "mcdc": sc(1 if s["mcdc"] else 0)})

    def test_struct(rec):
        return struct(
            ["ID", "model", "settings", "modelRefSettings"],
            {"ID": sc(rec["id"]), "model": rec["model"],
             "settings": settings_struct(rec["settings"]),
             "modelRefSettings": struct(
                 ["enable", "excludeTopModel"],
                 {"enable": rec["model_ref_enable"],
                  "excludeTopModel":
                      sc(rec["exclude_top"])})})

    def data_struct(rec):
        d = rec["data"]
        return struct(
            ["ID", "modelinfo", "checksum", "type", "test",
             "filter", "simMode", "startTime", "stopTime",
             "excludeInactiveVariants"],
            {"ID": sc(rec["id"]),
             "modelinfo": struct(
                 ["analyzedModel", "ownerModel",
                  "modelVersion", "mdcdMode",
                  "logicBlkShortcircuit"],
                 {"analyzedModel": d["model"],
                  "ownerModel": d["model"],
                  "modelVersion": "1.0",
                  "mdcdMode": sc(1),
                  "logicBlkShortcircuit": sc(0)}),
             "checksum": struct(
                 ["value"], {"value": sc(checksum_of(
                     d["model"]))}),
             "type": rec["type"],
             "test": test_struct(rec["test_rec"]),
             "filter": rec.get("filter", ""),
             "simMode": "Normal",
             "startTime": sc(0),
             "stopTime": sc(d["stop_time"]),
             "excludeInactiveVariants": sc(0)})

    def group_struct(rec):
        return struct(
            ["ID", "Names"],
            {"ID": sc(rec["id"]),
             "Names": cell_col(rec["names"])})

    def make_test(model, settings=None, enable="Off",
                  exclude_top=0):
        rec = {"kind": "cvtest", "id": new_id(),
               "model": model,
               "settings": settings or {"decision": 1,
                                        "condition": 0,
                                        "mcdc": 0},
               "model_ref_enable": enable,
               "exclude_top": exclude_top}
        S["objs"][rec["id"]] = rec
        return rec

    def read_test_struct(v):
        """Settings may be edited on the struct snapshot."""
        rec = need_rec("cvsim", v, ("cvtest",), "cvtest")
        d = v.data[0][0]
        try:
            st = d["settings"].data[0][0]
            settings = {
                k: bool(scalar("cvsim", st[k], k))
                for k in ("decision", "condition", "mcdc")}
            mr = d["modelRefSettings"].data[0][0]
            enable = text_of(mr["enable"]) or "Off"
            exclude = scalar("cvsim", mr["excludeTopModel"],
                             "excludeTopModel")
        except EvalError:
            raise
        except Exception:
            settings = rec["settings"]
            enable = rec["model_ref_enable"]
            exclude = rec["exclude_top"]
        return rec, settings, enable, exclude

    def make_data(test_rec, settings, stop_time,
                  typ="TEST_DATA", data=None):
        if data is None:
            data = run_coverage(test_rec["model"], settings,
                                stop_time)
        rec = {"kind": "cvdata", "id": new_id(),
               "test_rec": test_rec, "data": data,
               "type": typ, "filter": ""}
        S["objs"][rec["id"]] = rec
        return rec

    def union_data(recs):
        """Aggregated (DERIVED_DATA) union of cvdata recs."""
        base = recs[0]
        model = base["data"]["model"]
        for r in recs[1:]:
            if r["data"]["model"] != model:
                err("cvresults",
                    "checksum مدل‌ها یکی نیست؛ تجمیع نمی‌شود")
        import copy
        data = copy.deepcopy(base["data"])
        for r in recs[1:]:
            for b in ALL_BLOCKS:
                for m in METRICS:
                    a = data["outcomes"][b][m]
                    bb = r["data"]["outcomes"][b][m]
                    if len(a) == len(bb):
                        data["outcomes"][b][m] = [
                            x + y for x, y in zip(a, bb)]
                    elif bb:
                        data["outcomes"][b][m] = list(bb)
            for b in LEAF:
                lo = min(data["range"][b][0],
                         r["data"]["range"][b][0])
                hi = max(data["range"][b][1],
                         r["data"]["range"][b][1])
                data["range"][b] = (lo, hi)
            data["table_counts"] = [
                x + y for x, y in zip(data["table_counts"],
                                      r["data"]["table_counts"])]
            data["outcomes"]["Gain/Gain Table"]["table"] = \
                list(data["table_counts"])
            data["brk_eq"] = [
                x + y for x, y in zip(data["brk_eq"],
                                      r["data"]["brk_eq"])]
            data["n"] += r["data"]["n"]
        return make_data(base["test_rec"],
                         base["data"]["settings"],
                         base["data"]["stop_time"],
                         typ="DERIVED_DATA", data=data)

    # ---------- constructors / simulation ----------
    def cvtest(it, a):
        need("cvtest", a, 1, 1)
        model = text_arg("cvtest", a[0], "نام مدل")
        return test_struct(make_test(model))

    def parse_stop_time(name, a, start):
        stop = 10.0
        i = start
        while i < len(a):
            v = a[i]
            if is_struct(v):
                d = v.data[0][0]
                for k, val in d.items():
                    if k == "StopTime":
                        t = text_of(val)
                        stop = float(t) if t is not None \
                            else scalar(name, val, k)
                    elif k in ("AbsTol", "RelTol", "MaxStep",
                               "SaveState", "SaveOutput",
                               "StateSaveName",
                               "OutputSaveName"):
                        pass
                    else:
                        err(name, f"پارامتر مدل ناشناخته: {k}")
                i += 1
            else:
                t = text_of(v)
                if t is None or i + 1 >= len(a):
                    err(name, "جفت نام-مقدار لازم است")
                if t != "StopTime":
                    err(name, f"پارامتر مدل ناشناخته: {t}")
                val = a[i + 1]
                tt = text_of(val)
                stop = float(tt) if tt is not None \
                    else scalar(name, val, t)
                i += 2
        if not (stop > 0) or stop > 1000:
            err(name, "StopTime مثبت و متناهی باشد")
        return stop

    def cvsim(it, a):
        need("cvsim", a, 1)
        tests = []
        i = 0
        while i < len(a) and (text_of(a[i]) is not None
                              and i == 0
                              or is_struct(a[i])
                              and rec_of(a[i]) is not None
                              and rec_of(a[i])["kind"]
                              == "cvtest"):
            if text_of(a[i]) is not None:
                tests.append((make_test(a[i] if isinstance(
                    a[i], str) else text_of(a[i])),
                    None, "Off", 0))
            else:
                tests.append(read_test_struct(a[i]))
            i += 1
            if text_of(a[0]) is not None:
                break
        if not tests:
            err("cvsim", "نام مدل یا cvtest لازم است")
        stop = parse_stop_time("cvsim", a, i)
        recs = []
        for test_rec, settings, enable, exclude in tests:
            if settings is None:
                settings = test_rec["settings"]
            trec = make_test(test_rec["model"], settings,
                             enable, exclude)
            rec = make_data(trec, settings, stop)
            recs.append(rec)
            model = test_rec["model"]
            S["active"][model] = rec
            S["cumulative"].setdefault(model, []).append(rec)
        if len(recs) == 1:
            sim_out = struct(
                ["tout", "yout"],
                {"tout": np.asarray(
                    recs[0]["data"]["tout"],
                    dtype=float).reshape(-1, 1),
                 "yout": np.asarray(
                     recs[0]["data"]["yout"],
                     dtype=float).reshape(-1, 1)})
            return multi_out(it, [data_struct(recs[0]),
                                  sim_out])
        grec = {"kind": "group", "id": new_id(),
                "names": [r["data"]["model"] for r in recs],
                "recs": recs}
        S["objs"][grec["id"]] = grec
        return group_struct(grec)

    def cvdata_fn(it, a):
        need("cvdata", a, 0, 1)
        if a:
            rec = need_rec("cvdata", a[0], ("cvdata",),
                           "cvdata")
            return data_struct(rec)
        trec = make_test("")
        rec = make_data(trec, trec["settings"], 0.0,
                        data=run_coverage(
                            "", trec["settings"], 0.0))
        return data_struct(rec)

    def all_names(it, a):
        need("allNames", a, 1, 2)
        rec = need_rec("allNames", a[0], ("group", "cvdata"),
                       "cv.cvdatagroup")
        if len(a) == 2:
            mode = text_arg("allNames", a[1], "simMode")
            if mode != "Normal":
                return cell_col([])
        if rec["kind"] == "group":
            return cell_col(rec["names"])
        return cell_col([rec["data"]["model"]])

    # ---------- info functions ----------
    def parse_block(name, rec, a):
        """(block suffix, ignore_descendants) from args."""
        need(name, a, 2, 3)
        path = text_arg(name, a[1], "مسیر بلوک")
        model = rec["data"]["model"]
        if path == model:
            block = ""
        elif path.startswith(model + "/"):
            block = path[len(model) + 1:]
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

    def info_fn(metric):
        def fn(it, a):
            name = metric + "info" if metric not in (
                "overflowsaturation", "relationalboundary") \
                else metric + "info"
            rec = need_rec(name, a[0], ("cvdata",), "cvdata") \
                if a else err(name, "cvdata لازم است")
            block, ignore = parse_block(name, rec, a)
            sat, tot = metric_counts(rec, metric, block,
                                     ignore)
            if tot == 0:
                cov = empty()
            else:
                cov = row([sat, tot])
            desc = struct(
                ["block", "metric", "isFiltered",
                 "filterRationale", "justifiedOutcomes"],
                {"block": rec["data"]["model"]
                 + ("/" + block if block else ""),
                 "metric": metric, "isFiltered": sc(0),
                 "filterRationale": "",
                 "justifiedOutcomes": sc(0)})
            return multi_out(it, [cov, desc])
        return fn

    def complexity_info(it, a):
        rec = need_rec("complexityinfo", a[0], ("cvdata",),
                       "cvdata") if a else err(
            "complexityinfo", "cvdata لازم است")
        block, ignore = parse_block("complexityinfo", rec, a)
        blocks = [block] if ignore else descendants(block)
        total = sum(LOCAL_COMPLEXITY[b] for b in blocks)
        if block in LEAF and total == 0:
            total = 1
        return row([total, LOCAL_COMPLEXITY[block]])

    def sig_range_info(it, a):
        rec = need_rec("sigrangeinfo", a[0], ("cvdata",),
                       "cvdata") if a else err(
            "sigrangeinfo", "cvdata لازم است")
        block, _ = parse_block("sigrangeinfo", rec, a)
        if block not in LEAF:
            return multi_out(it, [empty(), empty()])
        lo, hi = rec["data"]["range"][block]
        return multi_out(it, [sc(lo), sc(hi)])

    def sig_size_info(it, a):
        rec = need_rec("sigsizeinfo", a[0], ("cvdata",),
                       "cvdata") if a else err(
            "sigsizeinfo", "cvdata لازم است")
        block, _ = parse_block("sigsizeinfo", rec, a)
        if block not in LEAF:
            return empty()
        return row([1, 1])

    def table_info(it, a):
        rec = need_rec("tableinfo", a[0], ("cvdata",),
                       "cvdata") if a else err(
            "tableinfo", "cvdata لازم است")
        block, _ = parse_block("tableinfo", rec, a)
        if block != "Gain/Gain Table":
            return multi_out(it, [empty(), empty(),
                                  cell_col([])])
        counts = rec["data"]["table_counts"]
        cov = row([sum(1 for c in counts if c > 0),
                   len(counts)])
        brk = cell_col([sc(c) for c in rec["data"]["brk_eq"]])
        return multi_out(it, [cov, row(counts), brk])

    def get_coverage_info(it, a):
        need("getCoverageInfo", a, 3, 4)
        rec = need_rec("getCoverageInfo", a[0], ("cvdata",),
                       "cvdata")
        metric = text_arg("getCoverageInfo", a[2], "metric")
        if metric not in METRICS:
            err("getCoverageInfo", "metric ناشناخته است")
        block, ignore = parse_block(
            "getCoverageInfo", rec,
            [a[0], a[1]] + ([a[3]] if len(a) == 4 else []))
        sat, tot = metric_counts(rec, metric, block, ignore)
        return row([sat, tot]) if tot else empty()

    # ---------- save / load / results / report ----------
    def collect_data(name, vals):
        recs = []
        for v in vals:
            r = rec_of(v)
            if r is None or r["kind"] not in ("cvdata",
                                              "group"):
                err(name, "cvdata لازم است")
            if r["kind"] == "group":
                recs.extend(r["recs"])
            else:
                recs.append(r)
        return recs

    def cvsave(it, a):
        need("cvsave", a, 2)
        fname = text_arg("cvsave", a[0], "نام فایل")
        recs = collect_data("cvsave", a[1:])
        S["files"][fname] = recs
        return fname

    def cvload(it, a):
        need("cvload", a, 1, 1)
        fname = text_arg("cvload", a[0], "نام فایل")
        recs = S["files"].get(fname)
        if recs is None:
            err("cvload", "فایل پوشش یافت نشد")
        tests = cell_col([test_struct(r["test_rec"])
                          for r in recs])
        if len(recs) == 1:
            data = data_struct(recs[0])
        else:
            grec = {"kind": "group", "id": new_id(),
                    "names": [r["data"]["model"]
                              for r in recs],
                    "recs": recs}
            S["objs"][grec["id"]] = grec
            data = group_struct(grec)
        return multi_out(it, [tests, data])

    def cvresults(it, a):
        need("cvresults", a, 1, 2)
        model = text_arg("cvresults", a[0], "نام مدل")
        if len(a) == 2:
            t = text_of(a[1])
            if t == "clear":
                S["active"].pop(model, None)
                S["cumulative"].pop(model, None)
                return empty()
            recs = S["files"].get(t or "")
            if recs is None:
                err("cvresults", "فایل پوشش یافت نشد")
            for r in recs:
                if r["data"]["model"] == model:
                    S["active"][model] = r
                    S["cumulative"][model] = [r]
            if model not in S["active"]:
                err("cvresults", "دادهٔ این مدل در فایل نیست")
        rec = S["active"].get(model)
        if rec is None:
            return multi_out(it, [empty(), empty()])
        cum_recs = S["cumulative"].get(model, [rec])
        cum = union_data(cum_recs) if len(cum_recs) > 1 \
            else rec
        return multi_out(it, [data_struct(rec),
                              data_struct(cum)])

    def percent(sat, tot):
        return 100.0 * sat / tot if tot else 0.0

    def cvhtml(it, a):
        need("cvhtml", a, 2)
        fname = text_arg("cvhtml", a[0], "نام گزارش")
        vals = list(a[1:])
        options = {}
        if vals and text_of(vals[-1]) is not None:
            opt = text_of(vals[-1])
            if opt.startswith("-"):
                for part in opt.split():
                    m = re.fullmatch(r"-([A-Za-z]+)=([01])",
                                     part)
                    if not m:
                        err("cvhtml", "گزینهٔ گزارش نادرست است")
                    options[m.group(1)] = int(m.group(2))
                vals = vals[:-1]
            elif opt in ("Normal", "SIL", "PIL"):
                if opt != "Normal":
                    err("cvhtml", "simMode فقط Normal است")
                vals = vals[:-1]
        recs = collect_data("cvhtml", vals)
        lines = ["<html><head><title>Coverage Report"
                 "</title></head><body>"]
        for r in recs:
            model = r["data"]["model"]
            lines.append(f"<h1>{model}</h1><table>")
            for metric in ("execution", "decision",
                           "condition", "mcdc"):
                sat, tot = metric_counts(r, metric, "",
                                         False)
                if tot:
                    lines.append(
                        f"<tr><td>{metric}</td>"
                        f"<td>{sat}/{tot}</td>"
                        f"<td>{percent(sat, tot):.1f}%</td>"
                        "</tr>")
            lines.append("</table>")
        lines.append("</body></html>")
        html = "\n".join(lines)
        S["reports"][fname] = html
        return html

    def cvmodelview(it, a):
        need("cvmodelview", a, 1, 2)
        rec = need_rec("cvmodelview", a[0], ("cvdata",),
                       "cvdata")
        if len(a) == 2 and text_of(a[1]) != "Normal":
            err("cvmodelview", "simMode فقط Normal است")
        model = rec["data"]["model"]
        blocks = []
        for b in LEAF:
            sat, tot = metric_counts(rec, "decision", b, True)
            blocks.append(struct(
                ["block", "decisionPercent"],
                {"block": model + "/" + b,
                 "decisionPercent": sc(percent(sat, tot))}))
        return struct(
            ["model", "blocks"],
            {"model": model,
             "blocks": StructArray(
                 ["block", "decisionPercent"],
                 [[x.data[0][0] for x in blocks]])})

    def cvexit(it, a):
        need("cvexit", a, 0, 0)
        S["active"].clear()
        return sc(1)

    def slcovmex(it, a):
        need("slcovmex", a, 1)
        src = text_arg("slcovmex", a[0], "فایل منبع")
        if not re.search(r"\.(c|cpp|cxx|cc)$", src):
            err("slcovmex", "منبع C یا C++ لازم است")
        base = re.sub(r"\.(c|cpp|cxx|cc)$", "", src)
        return base.split("/")[-1] + "_cov"

    # ---------- coverage filter (by name; see D2/D7) ----------
    def filter_rec(name, v, create=False):
        fname = text_arg(name, v, "نام فیلتر")
        rec = S["filters"].get(fname)
        if rec is None:
            if not create:
                err(name, "فیلتر یافت نشد")
            rec = {"name": "", "description": "", "rules": []}
            S["filters"][fname] = rec
        return fname, rec

    def rules_fn(it, a):
        need("rules", a, 1, 1)
        _, rec = filter_rec("rules", a[0], create=True)
        return cell_col([
            struct(["selector", "rationale"],
                   {"selector": r[0], "rationale": r[1]})
            for r in rec["rules"]])

    def remove_rule(it, a):
        need("removeRule", a, 2, 2)
        _, rec = filter_rec("removeRule", a[0])
        idx = int(scalar("removeRule", a[1], "شاخص قاعده"))
        if idx < 1 or idx > len(rec["rules"]):
            err("removeRule", "شاخص قاعده بیرون از بازه است")
        rec["rules"].pop(idx - 1)
        return sc(len(rec["rules"]))

    def set_filter_name(it, a):
        need("setFilterName", a, 2, 2)
        _, rec = filter_rec("setFilterName", a[0],
                            create=True)
        rec["name"] = text_arg("setFilterName", a[1],
                               "نام فیلتر")
        # a rule may be seeded as name|rationale in the
        # description channel; see fuzz734-fa.md D7
        return rec["name"]

    def filter_name(it, a):
        need("filterName", a, 1, 1)
        _, rec = filter_rec("filterName", a[0], create=True)
        return rec["name"]

    def set_filter_description(it, a):
        need("setFilterDescription", a, 2, 2)
        _, rec = filter_rec("setFilterDescription", a[0],
                            create=True)
        desc = text_arg("setFilterDescription", a[1],
                        "شرح فیلتر")
        rec["description"] = desc
        if "|" in desc:
            sel, rat = desc.split("|", 1)
            rec["rules"].append((sel, rat))
        return desc

    def filter_description(it, a):
        need("filterDescription", a, 1, 1)
        _, rec = filter_rec("filterDescription", a[0],
                            create=True)
        return rec["description"]

    DESC = {}
    EX = {}

    def reg(name, fn, desc, ex, arity=(-1, 1)):
        DESC[name] = desc
        EX[name] = ex
        return fn, arity

    M = "slvnvdemo_cv_small_controller"
    FNS = {}
    FNS["cvtest"] = reg(
        "cvtest", cvtest,
        "مشخصات آزمون پوشش مدل؛ settings.decision و condition و mcdc.",
        f"t=cvtest('{M}'); t.settings.decision=1; s=t.settings.decision;",
        (1, 1))
    FNS["cvsim"] = reg(
        "cvsim", cvsim,
        "شبیه‌سازی مدل و بازگشت cvdata؛ در تراز مدل شبیه‌سازی‌شدهٔ تحلیلی.",
        f"t=cvtest('{M}'); d=cvsim(t); s=decisioninfo(d,'{M}'); s=s(2);",
        (-1, 2))
    FNS["cvdata"] = reg(
        "cvdata", cvdata_fn,
        "دادهٔ پوشش؛ modelinfo و checksum و type.",
        f"d=cvsim('{M}'); s=strcmp(d.type,'TEST_DATA');",
        (0, 1))
    FNS["cvload"] = reg(
        "cvload", cvload,
        "بارگذاری آزمون‌ها و نتایج پوشش از فایل.",
        f"d=cvsim('{M}'); cvsave('cov734',d); [t,d2]=cvload('cov734'); s=numel(t);",
        (1, 2))
    FNS["cvsave"] = reg(
        "cvsave", cvsave,
        "ذخیرهٔ تنظیمات و نتایج پوشش در فایل.",
        f"d=cvsim('{M}'); s=strcmp(cvsave('cov734',d),'cov734');",
        (-1, 1))
    FNS["cvresults"] = reg(
        "cvresults", cvresults,
        "دادهٔ فعال و تجمیعی پوشش مدل؛ با 'clear' پاک می‌شود.",
        f"d=cvsim('{M}'); [a,c]=cvresults('{M}'); s=strcmp(a.type,'TEST_DATA');",
        (1, 2))
    FNS["cvhtml"] = reg(
        "cvhtml", cvhtml,
        "گزارش HTML پوشش از cvdata با گزینه‌هایی چون '-sRT=0'.",
        f"d=cvsim('{M}'); h=cvhtml('covReport',d,'-sRT=0'); s=numel(h)>0;",
        (-1, 1))
    FNS["cvmodelview"] = reg(
        "cvmodelview", cvmodelview,
        "نمایش نتایج پوشش با برجسته‌سازی مدل؛ در تراز خلاصهٔ ساختاری.",
        f"d=cvsim('{M}'); v=cvmodelview(d); s=numel(v.blocks);",
        (1, 1))
    FNS["cvexit"] = reg(
        "cvexit", cvexit,
        "خروج از محیط پوشش و پاک‌کردن نتایج فعال.",
        "s=cvexit;",
        (0, 1))
    FNS["slcovmex"] = reg(
        "slcovmex", slcovmex,
        "ساخت MEX سازگار با پوشش از کد C/C++؛ در تراز فقط نام.",
        "s=strcmp(slcovmex('counter.c'),'counter_cov');",
        (-1, 1))
    FNS["allNames"] = reg(
        "allNames", all_names,
        "نام‌های cvdata در گروه cv.cvdatagroup.",
        f"t1=cvtest('{M}'); t2=cvtest('{M}'); g=cvsim(t1,t2); s=numel(allNames(g));",
        (1, 1))
    FNS["executioninfo"] = reg(
        "executioninfo", info_fn("execution"),
        "پوشش اجرا [satisfied total] برای بلوک و فرزندانش.",
        f"d=cvsim('{M}'); s=executioninfo(d,'{M}/Saturation'); s=s(1);",
        (2, 2))
    FNS["conditioninfo"] = reg(
        "conditioninfo", info_fn("condition"),
        "پوشش شرط [satisfied total]؛ هر شرط درست و نادرست.",
        f"t=cvtest('{M}'); t.settings.condition=1; d=cvsim(t); s=conditioninfo(d,'{M}/Gain/Logic'); s=s(2);",
        (2, 2))
    FNS["decisioninfo"] = reg(
        "decisioninfo", info_fn("decision"),
        "پوشش تصمیم [satisfied total]؛ مثال مستند Saturation سه از چهار.",
        f"d=cvsim('{M}'); s=decisioninfo(d,'{M}/Saturation'); s=s(2);",
        (2, 2))
    FNS["mcdcinfo"] = reg(
        "mcdcinfo", info_fn("mcdc"),
        "پوشش MCDC [satisfied total]؛ استقلال هر شرط.",
        f"t=cvtest('{M}'); t.settings.mcdc=1; d=cvsim(t); s=mcdcinfo(d,'{M}/Gain/Logic'); s=s(2);",
        (2, 2))
    FNS["getCoverageInfo"] = reg(
        "getCoverageInfo", get_coverage_info,
        "پوشش یک metric برای بلوک: [satisfied total].",
        f"d=cvsim('{M}'); s=getCoverageInfo(d,'{M}/Switch','decision'); s=s(2);",
        (3, 1))
    FNS["complexityinfo"] = reg(
        "complexityinfo", complexity_info,
        "پیچیدگی سیکلوماتیک [total local].",
        f"d=cvsim('{M}'); s=complexityinfo(d,'{M}/Switch'); s=s(2);",
        (2, 1))
    FNS["overflowsaturationinfo"] = reg(
        "overflowsaturationinfo",
        info_fn("overflowsaturation"),
        "پوشش اشباع سرریز صحیح [satisfied total].",
        f"d=cvsim('{M}'); s=overflowsaturationinfo(d,'{M}/Overflow'); s=s(2);",
        (2, 2))
    FNS["relationalboundaryinfo"] = reg(
        "relationalboundaryinfo",
        info_fn("relationalboundary"),
        "پوشش مرز رابطه‌ای [satisfied total].",
        f"d=cvsim('{M}'); s=relationalboundaryinfo(d,'{M}/Relational'); s=s(2);",
        (2, 2))
    FNS["sigrangeinfo"] = reg(
        "sigrangeinfo", sig_range_info,
        "کمینه و بیشینهٔ سیگنال خروجی بلوک برگ.",
        f"d=cvsim('{M}'); [lo,hi]=sigrangeinfo(d,'{M}/Saturation'); s=hi;",
        (2, 2))
    FNS["sigsizeinfo"] = reg(
        "sigsizeinfo", sig_size_info,
        "اندازهٔ سیگنال خروجی بلوک برگ.",
        f"d=cvsim('{M}'); s=sigsizeinfo(d,'{M}/Saturation'); s=s(1);",
        (2, 1))
    FNS["tableinfo"] = reg(
        "tableinfo", table_info,
        "پوشش جدول جست‌وجو و شمارش بازه‌ها و برابری شکست.",
        f"d=cvsim('{M}'); [c,counts,brk]=tableinfo(d,'{M}/Gain/Gain Table'); s=c(2);",
        (2, 3))
    FNS["rules"] = reg(
        "rules", rules_fn,
        "قاعده‌های فیلتر پوشش؛ در تراز با نام فیلتر.",
        "setFilterDescription('f734','Saturation|edge'); s=numel(rules('f734'));",
        (1, 1))
    FNS["removeRule"] = reg(
        "removeRule", remove_rule,
        "حذف قاعدهٔ فیلتر پوشش با شاخص.",
        "setFilterDescription('f734r','Saturation|edge'); s=removeRule('f734r',1);",
        (2, 1))
    FNS["setFilterName"] = reg(
        "setFilterName", set_filter_name,
        "نام فیلتر پوشش.",
        "s=strcmp(setFilterName('f734n','MyFilter'),'MyFilter');",
        (2, 1))
    FNS["filterName"] = reg(
        "filterName", filter_name,
        "نام فیلتر پوشش.",
        "setFilterName('f734n2','MyFilter'); s=strcmp(filterName('f734n2'),'MyFilter');",
        (1, 1))
    FNS["setFilterDescription"] = reg(
        "setFilterDescription", set_filter_description,
        "شرح فیلتر پوشش.",
        "s=strcmp(setFilterDescription('f734d','desc'),'desc');",
        (2, 1))
    FNS["filterDescription"] = reg(
        "filterDescription", filter_description,
        "شرح فیلتر پوشش.",
        "setFilterDescription('f734d2','desc'); s=strcmp(filterDescription('f734d2'),'desc');",
        (1, 1))

    out = {}
    for nm, (fn, arity) in FNS.items():
        help_text = f"{nm}\n{DESC[nm]}\nمثال: {EX[nm]}"
        out[nm] = (fn, help_text, arity, cat)
    return out
