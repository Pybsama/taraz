# -*- coding: utf-8 -*-
"""گام ۵۲۵ — بستن کاتالوگ D1 تا D8 ماندهٔ Econometrics گام ۵۲۲.

قرارداد هر حکم از صفحه‌های رسمی MathWorks خوانده شد (فهرست در
compat525-fa.md). D1 بسته: class/isa/isobject برای gjr و
regARIMA و کلاس‌های تازهٔ D3 (شناسایی از فیلد نشانگر Type،
الگوی گام‌های ۵۱۳ و ۵۱۷ و ۵۲۱). D2 نیمه‌بسته: متدهای
estimate و simulate و forecast و infer برای gjr و regARIMA
با صورت عددی مستند (NumPaths و Y0/V0/E0 و X/XF/X0/U0)؛
پیش‌نمونهٔ جدول و گزینه‌های نمایش خطای صریح می‌گیرند.
D3 نیمه‌بسته: هر هشت نام مانده ساخته شد — egcitest و
jcitest و ssm و dssm و bayeslm و conjugateblm و cffilter
و lassoblm — با تحلیل آن‌جا که مستند و تحلیلی است و خطای
صریح آن‌جا که جدول بحرانی یا مدل مستند در دست نیست.
D4 نیمه‌بسته: fieldnames نشانگر Type را پنهان می‌کند؛
دسترسی مستقیم و isfield سر جایش است. D5 بسته: ورودی جدول
و timetable و DataVariable/DataVariables برای pptest و
vratiotest و hfilter با خروجی StatTbl مستند. D6 و D7 پین
ماند: صورت برهنهٔ سازنده در فهرست mr.py است و بازسنجی
هنگام انتساب با نمایش struct ممکن نیست. D8 نیمه‌بسته:
FStat رگرسیون pptest با فرمول استاندارد F ساخته شد؛ علامت
AR و درون‌یابی p همان تفسیر برچسب‌خوردهٔ گام ۵۲۲ ماند.
نمایش زیرین همان struct گام ۵۲۲ است؛ این ماژول پس از آن
بار می‌شود و نام‌های موجود را با گرفتن اصلشان override
می‌کند؛ mr.py دست نخورده است.
"""
import copy
import math


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    TableArray = H["TableArray"]
    cat = "مالی و اقتصادسنجی"
    ORIG = dict(_mr.BUILTINS)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def num(x):
        return np.array([[float(x)]])

    def is_num(v):
        return isinstance(v, np.ndarray) and v.dtype != object

    def real_scalar(v, name, what, allow_nan=False):
        if is_num(v) and v.size == 1 and not (
                np.iscomplexobj(v)
                and np.imag(v.ravel()[0]) != 0):
            x = float(np.real(v.ravel()[0]))
            if math.isnan(x) and not allow_nan:
                err(name, f"{what} NaN نباشد")
            return x
        err(name, f"{what} اسکالر حقیقی باشد")

    def pos_int(v, name, what, lo=0):
        x = real_scalar(v, name, what)
        if x != int(x) or x < lo or not math.isfinite(x):
            err(name, f"{what} عدد صحیح >= {lo} باشد")
        return int(x)

    def nv_pairs(name, args, allowed):
        if len(args) % 2:
            err(name, "آرگومان‌ها جفت نام-مقدار باشند")
        out = {}
        for i in range(0, len(args), 2):
            key = text_of(args[i])
            if key is None:
                err(name, "نام گزینه رشته باشد")
            match = next((f for f in allowed
                          if f.lower() == key.strip().lower()),
                         None)
            if match is None:
                err(name, f"گزینهٔ '{key}' مستند نیست؛ "
                    f"گزینه‌ها: {', '.join(allowed)}")
            out[match] = args[i + 1]
        return out

    def matrix_of(v, name, what="داده"):
        if text_of(v) is not None:
            err(name, f"{what} ماتریس عددی باشد، نه رشته")
        arr = as_array(v)
        if not isinstance(arr, np.ndarray) or arr.ndim != 2 \
                or arr.size == 0:
            err(name, f"{what} ماتریس عددی ناتهی باشد")
        if np.iscomplexobj(arr):
            if np.any(arr.imag != 0):
                err(name, f"{what} حقیقی باشد")
            arr = arr.real
        return arr.astype(float)

    def series_of(v, name, what="سری"):
        arr = matrix_of(v, name, what)
        if min(arr.shape) != 1:
            err(name, f"{what} بردار باشد")
        y = arr.ravel()
        y = y[~np.isnan(y)]
        if not np.all(np.isfinite(y)):
            err(name, f"{what} متناهی باشد")
        return y

    def vec_opt(v, name, what):
        arr = as_array(v)
        if isinstance(arr, np.ndarray) and arr.size >= 1 \
                and min(arr.shape) == 1:
            return [float(x) for x in np.real(arr).ravel()]
        err(name, f"{what} اسکالر یا بردار باشد")

    def text_list(v, name, what):
        t = text_of(v)
        if t is not None:
            return [t.strip()]
        if isinstance(v, CellArray):
            out = []
            for row in v.data:
                for item in row:
                    tt = text_of(item)
                    if tt is None:
                        err(name, f"{what} رشته یا سلول رشته باشد")
                    out.append(tt.strip())
            return out
        # string array: rows of text via as_array fallback
        arr = as_array(v)
        if isinstance(arr, np.ndarray) and arr.dtype == object:
            return [str(x).strip() for x in arr.ravel()]
        err(name, f"{what} رشته یا سلول رشته باشد")

    def make(kind, fields):
        fields = dict(fields)
        fields["Type"] = kind
        return StructArray(list(fields), [[fields]])

    def cell_of(vals):
        return CellArray([[num(v) for v in vals]])

    def coeff_list(cell):
        if isinstance(cell, CellArray):
            return [float(np.real(as_array(c)).ravel()[0])
                    for row in cell.data for c in row]
        return []

    # ---------- object identity (D1) / fieldnames (D4) ----------
    MARKER_CLASSES = {
        "gjr", "regARIMA", "ssm", "dssm", "diffuseblm",
        "conjugateblm", "semiconjugateblm", "lassoblm",
        "mixconjugateblm", "mixsemiconjugateblm",
        "customblm", "empiricalblm",
    }

    def object_class(v):
        if isinstance(v, StructArray) and v.size \
                and "Type" in v.fields:
            t = text_of(v.data[0][0]["Type"])
            if t in MARKER_CLASSES:
                return t
        return None

    def class525(it, a):
        if a:
            oc = object_class(a[0])
            if oc:
                return oc
        return ORIG["class"](it, a)

    def isa525(it, a):
        if len(a) == 2:
            oc = object_class(a[0])
            name = text_of(a[1])
            if oc and name is not None:
                return np.array([[name.strip() == oc]],
                                dtype=bool)
        return ORIG["isa"](it, a)

    def isobject525(it, a):
        if a and object_class(a[0]):
            return np.array([[True]], dtype=bool)
        return ORIG["isobject"](it, a)

    def fieldnames525(it, a):
        out = ORIG["fieldnames"](it, a)
        if a and isinstance(a[0], StructArray) \
                and object_class(a[0]):
            rows = [r for r in out.data if r[0] != "Type"]
            return CellArray(rows)
        return out

    # ---------- table helpers (D5) ----------
    def is_table(v):
        return isinstance(v, TableArray)

    def select_vars(tbl, spec, name, opt="DataVariable",
                    single=False):
        names = list(tbl.names)
        if spec is None:
            return [len(names) - 1] if single \
                else list(range(len(names)))
        t = text_of(spec)
        if t is not None:
            spec = [t.strip()]
        elif isinstance(spec, CellArray):
            spec = text_list(spec, name, opt)
        elif is_num(spec):
            vals = [float(x) for x in np.real(spec).ravel()]
            if vals and all(v in (0.0, 1.0) for v in vals) \
                    and len(vals) == len(names):
                idx = [i for i, v in enumerate(vals) if v]
            else:
                idx = []
                for v in vals:
                    if v != int(v) or not 1 <= v <= len(names):
                        err(name, f"{opt} نمایهٔ معتبر باشد")
                    idx.append(int(v) - 1)
            if single and len(idx) != 1:
                err(name, f"{opt} یک متغیر برگزیند")
            return idx
        else:
            arr = as_array(spec)
            if isinstance(arr, np.ndarray) \
                    and arr.dtype == object:
                spec = [str(x).strip() for x in arr.ravel()]
            else:
                err(name, f"{opt} نام یا نمایهٔ متغیر باشد")
        idx = []
        for nm in spec:
            if nm not in names:
                err(name, f"متغیر '{nm}' در جدول نیست؛ "
                    f"متغیرها: {', '.join(names)}")
            idx.append(names.index(nm))
        if single and len(idx) != 1:
            err(name, f"{opt} یک متغیر برگزیند")
        return idx

    def table_col(tbl, idx, name):
        col = tbl.cols[idx]
        if not is_num(col):
            err(name, f"متغیر '{tbl.names[idx]}' عددی باشد")
        return np.real(col).astype(float)

    def stat_table(names, cols, nrows):
        rownames = [f"Test {i + 1}" for i in range(nrows)]
        return TableArray(names, cols, rownames)

    def call_orig(it, fn, args, nout):
        stack = getattr(it, "_nout_stack", None)
        if stack is None:
            return fn(it, args)
        stack.append(nout)
        try:
            out = fn(it, args)
        finally:
            stack.pop()
        # multi_out returns MultiOut when nout > 1
        outs = getattr(out, "outs", None)
        if outs is None:
            outs = getattr(out, "values", None)
        if outs is None and nout > 1:
            outs = list(out)
        return outs if nout > 1 else out

    # ---------- regression statistics (shared) ----------
    def reg_struct(dep, X, names, extra=None):
        n, k = X.shape
        beta, *_ = np.linalg.lstsq(X, dep, rcond=None)
        resid = dep - X @ beta
        dof = max(n - k, 1)
        sse = float(resid @ resid)
        sst = float(((dep - dep.mean()) ** 2).sum())
        ssr = sst - sse
        mse = sse / dof
        try:
            cov = mse * np.linalg.inv(X.T @ X)
        except np.linalg.LinAlgError:
            cov = mse * np.linalg.pinv(X.T @ X)
        se = np.sqrt(np.maximum(np.diag(cov), 0.0))
        from statistics import NormalDist
        nd = NormalDist()
        tstat = beta / np.where(se > 0, se, np.nan)
        tp = [2 * (1 - nd.cdf(abs(float(t))))
              if math.isfinite(t) else float("nan")
              for t in tstat]
        # D8: standard overall F statistic (documented field;
        # numerator df excludes a constant column when present)
        has_const = bool(np.allclose(X[:, 0], 1.0)) if k else False
        df1 = k - 1 if has_const else k
        if df1 > 0 and mse > 0:
            fstat = (ssr / df1) / mse
            try:
                from scipy import stats as _st
                fp = float(_st.f.sf(fstat, df1, dof))
            except Exception:
                fp = float("nan")
        else:
            fstat, fp = float("nan"), float("nan")
        ll = -0.5 * n * (math.log(2 * math.pi * sse / n) + 1) \
            if sse > 0 else float("nan")
        row = {
            "num": num(n), "size": num(n),
            "names": CellArray([[nm] for nm in names]),
            "coeff": beta.reshape(-1, 1),
            "se": se.reshape(-1, 1), "Cov": cov,
            "tStats": StructArray(
                ["tStat", "pVal"],
                [[{"tStat": tstat.reshape(-1, 1),
                   "pVal": np.array(tp).reshape(-1, 1)}]]),
            "FStat": StructArray(
                ["FStat", "pVal"],
                [[{"FStat": num(fstat), "pVal": num(fp)}]]),
            "yMu": num(dep.mean()),
            "ySigma": num(dep.std(ddof=1)) if n > 1
            else num(float("nan")),
            "yHat": (X @ beta).reshape(-1, 1),
            "res": resid.reshape(-1, 1),
            "DWStat": num(float((np.diff(resid) ** 2).sum()
                                / sse) if sse > 0
                          else float("nan")),
            "SSR": num(ssr), "SSE": num(sse), "SST": num(sst),
            "MSE": num(mse), "RMSE": num(math.sqrt(mse)),
            "RSq": num(1 - sse / sst if sst > 0
                       else float("nan")),
            "aRSq": num(1 - mse / (sst / max(n - 1, 1))
                        if sst > 0 else float("nan")),
            "LL": num(ll),
            "AIC": num(-2 * ll + 2 * k),
            "BIC": num(-2 * ll + k * math.log(n)),
            "HQC": num(-2 * ll
                       + 2 * k * math.log(math.log(n)))
            if n > 1 else num(float("nan")),
        }
        if extra:
            row.update(extra)
        return row, beta, resid

    def reg_array(rows):
        fields = list(rows[0])
        return StructArray(fields, [[r] for r in rows])

    # ---------- D5 table input + D8 FStat patch ----------
    def expand_opts(name, opts, spec):
        # spec: {opt: (default_list, parser)} -> list of dicts
        cols = {}
        for key, (default, parser) in spec.items():
            cols[key] = parser(opts[key]) if key in opts \
                else list(default)
        n = max(len(v) for v in cols.values())
        for key, v in cols.items():
            if len(v) == 1:
                cols[key] = v * n
            elif len(v) != n:
                err(name, "بردارهای گزینه هم‌طول باشند")
        return [{k: cols[k][i] for k in cols}
                for i in range(n)]

    def pptest525(it, a):
        name = "pptest"
        if not a:
            return ORIG[name](it, a)
        if is_table(a[0]):
            tbl = a[0]
            opts = nv_pairs(name, a[1:],
                            ["Model", "Test", "Lags", "Alpha",
                             "DataVariable"])
            idx = select_vars(tbl, opts.get("DataVariable"),
                              name, single=True)[0]
            y = table_col(tbl, idx, name)
            rest = []
            for key in ("Model", "Test", "Lags", "Alpha"):
                if key in opts:
                    rest += [key, opts[key]]
            h, p, s, c, reg = call_orig(
                it, ORIG[name], [y] + rest, 5)
            rows = expand_opts(name, opts, {
                "Model": (["AR"], lambda v: [
                    x.upper() for x in
                    text_list(v, name, "Model")]),
                "Test": (["t1"], lambda v: [
                    x.lower() for x in
                    text_list(v, name, "Test")]),
                "Lags": ([0], lambda v: [
                    int(x) for x in vec_opt(v, name, "Lags")]),
                "Alpha": ([0.05], lambda v:
                          vec_opt(v, name, "Alpha")),
            })
            n = len(rows)
            tbl_out = stat_table(
                ["h", "pValue", "stat", "cValue", "Lags",
                 "Alpha", "Model", "Test"],
                [np.asarray(h, dtype=bool).reshape(n, 1),
                 np.asarray(p, dtype=float).reshape(n, 1),
                 np.asarray(s, dtype=float).reshape(n, 1),
                 np.asarray(c, dtype=float).reshape(n, 1),
                 np.array([[r["Lags"]] for r in rows],
                          dtype=float),
                 np.array([[r["Alpha"]] for r in rows],
                          dtype=float),
                 CellArray([[r["Model"]] for r in rows]),
                 CellArray([[r["Test"].upper()]
                            for r in rows])], n)
            return multi_out(it, [tbl_out,
                                  patch_fstat(reg)])
        if any(text_of(x) is not None
               and text_of(x).strip().lower()
               == "datavariable" for x in a[1:]):
            err(name, "DataVariable فقط با ورودی جدول است")
        outs = call_orig(it, ORIG[name], a, 5)
        outs = list(outs)
        outs[4] = patch_fstat(outs[4])
        return multi_out(it, outs)

    def patch_fstat(reg):
        # D8: FStat was NaN in step 522; fill the standard
        # overall F from the regression sums of squares that
        # the reg structure itself carries.
        if not isinstance(reg, StructArray):
            return reg
        reg = copy.deepcopy(reg)
        for row in reg.data:
            for r in row:
                try:
                    ssr = float(r["SSR"][0, 0])
                    mse = float(r["MSE"][0, 0])
                    n = float(r["size"][0, 0])
                    k = len(r["coeff"])
                    names = [x[0] for x in
                             r["names"].data] \
                        if isinstance(r.get("names"),
                                      CellArray) else []
                    df1 = k - 1 if names and names[0] == "c" \
                        else k
                    if df1 > 0 and mse > 0:
                        f = (ssr / df1) / mse
                        from scipy import stats as _st
                        fp = float(_st.f.sf(f, df1, n - k))
                        r["FStat"] = StructArray(
                            ["FStat", "pVal"],
                            [[{"FStat": num(f),
                               "pVal": num(fp)}]])
                except Exception:
                    pass
        return reg

    def vratiotest525(it, a):
        name = "vratiotest"
        if not a:
            return ORIG[name](it, a)
        if is_table(a[0]):
            tbl = a[0]
            opts = nv_pairs(name, a[1:],
                            ["Period", "IID", "Alpha",
                             "DataVariable"])
            idx = select_vars(tbl, opts.get("DataVariable"),
                              name, single=True)[0]
            y = table_col(tbl, idx, name)
            rest = []
            for key in ("Period", "IID", "Alpha"):
                if key in opts:
                    rest += [key, opts[key]]
            h, p, s, c, ratio = call_orig(
                it, ORIG[name], [y] + rest, 5)
            rows = expand_opts(name, opts, {
                "Period": ([2], lambda v: [
                    int(x) for x in
                    vec_opt(v, name, "Period")]),
                "IID": ([False], lambda v: [
                    bool(x) for x in vec_opt(v, name, "IID")]),
                "Alpha": ([0.05], lambda v:
                          vec_opt(v, name, "Alpha")),
            })
            n = len(rows)
            tbl_out = stat_table(
                ["h", "pValue", "stat", "cValue", "Alpha",
                 "Period", "IID"],
                [np.asarray(h, dtype=bool).reshape(n, 1),
                 np.asarray(p, dtype=float).reshape(n, 1),
                 np.asarray(s, dtype=float).reshape(n, 1),
                 np.asarray(c, dtype=float).reshape(n, 1),
                 np.array([[r["Alpha"]] for r in rows],
                          dtype=float),
                 np.array([[r["Period"]] for r in rows],
                          dtype=float),
                 np.array([[r["IID"]] for r in rows],
                          dtype=bool)], n)
            return multi_out(
                it, [tbl_out,
                     np.asarray(ratio, dtype=float)
                     .reshape(n, 1)])
        if any(text_of(x) is not None
               and text_of(x).strip().lower()
               == "datavariable" for x in a[1:]):
            err(name, "DataVariable فقط با ورودی جدول است")
        return ORIG[name](it, a)

    def filter_table(it, name, tbl, opts, rest):
        idxs = select_vars(tbl, opts.get("DataVariables"),
                           name, opt="DataVariables")
        Y = np.column_stack([table_col(tbl, i, name)
                             for i in idxs])
        trend, cyc = call_orig(it, ORIG[name], [Y] + rest, 2) \
            if name in ORIG else (None, None)
        return idxs, trend, cyc

    def hfilter525(it, a):
        name = "hfilter"
        if not a:
            return ORIG[name](it, a)
        if is_table(a[0]):
            tbl = a[0]
            opts = nv_pairs(name, a[1:],
                            ["LeadLength", "LagLength",
                             "DataVariables"])
            rest = []
            for key in ("LeadLength", "LagLength"):
                if key in opts:
                    rest += [key, opts[key]]
            idxs, trend, cyc = filter_table(
                it, name, tbl, opts, rest)
            names = [tbl.names[i] for i in idxs]
            tt = TableArray(
                names,
                [trend[:, j:j + 1]
                 for j in range(len(names))],
                tbl.rownames, tbl.rowtimes, tbl.time_name)
            ct = TableArray(
                names,
                [cyc[:, j:j + 1]
                 for j in range(len(names))],
                tbl.rownames, tbl.rowtimes, tbl.time_name)
            return multi_out(it, [tt, ct])
        if any(text_of(x) is not None
               and text_of(x).strip().lower()
               == "datavariables" for x in a[1:]):
            err(name, "DataVariables فقط با ورودی جدول است")
        return ORIG[name](it, a)

    # ---------- D2 model methods: gjr ----------
    def gjr_params(mdl, name):
        d = mdl.data[0][0]
        dist = d["Distribution"].data[0][0]
        return {
            "Constant": float(d["Constant"][0, 0]),
            "GARCH": coeff_list(d["GARCH"]),
            "ARCH": coeff_list(d["ARCH"]),
            "Leverage": coeff_list(d["Leverage"]),
            "Offset": float(d["Offset"][0, 0]),
            "Dist": dist["Name"],
            "DoF": float(dist["DoF"][0, 0])
            if "DoF" in dist else None,
        }

    def gjr_uncond(p):
        denom = 1.0 - sum(p["GARCH"]) - sum(p["ARCH"]) \
            - 0.5 * sum(p["Leverage"])
        if denom > 0 and p["Constant"] > 0:
            return p["Constant"] / denom
        return None

    def gjr_require_full(p, name):
        vals = [p["Constant"], p["Offset"]] + p["GARCH"] \
            + p["ARCH"] + p["Leverage"]
        if p["Dist"] == "t":
            vals.append(p["DoF"])
        if any(v is None or math.isnan(v) for v in vals):
            err(name, "مدل کامل مشخص نیست؛ پارامتر NaN دارد "
                "(نخست estimate)")

    def gjr_variance(p, eps, v_pre, e_pre):
        # v_t for t over eps; v_pre/e_pre are presample
        # variances/innovations, oldest first.
        T = len(eps)
        v = np.empty(T)
        vhist = list(v_pre)
        ehist = list(e_pre)
        for t in range(T):
            val = p["Constant"]
            for j, g in enumerate(p["GARCH"], 1):
                val += g * vhist[-j]
            for j, al in enumerate(p["ARCH"], 1):
                val += al * ehist[-j] ** 2
            for j, xi in enumerate(p["Leverage"], 1):
                e = ehist[-j]
                if e < 0:
                    val += xi * e ** 2
            v[t] = val
            vhist.append(val)
            ehist.append(eps[t])
        return v

    def gjr_presample(p, opts, name, y_var=None):
        need = max(len(p["GARCH"]), len(p["ARCH"]),
                   len(p["Leverage"]), 1)
        unc = gjr_uncond(p)
        base_v = unc if unc is not None else (
            y_var if y_var else max(p["Constant"], 1e-8))
        v_pre = [base_v] * need
        e_pre = [math.sqrt(base_v)] * need
        if "V0" in opts:
            v0 = series_of(opts["V0"], name, "V0")
            if np.any(v0 <= 0):
                err(name, "V0 مثبت باشد")
            v_pre = (v_pre + list(v0))[-need:]
        if "E0" in opts:
            e0 = series_of(opts["E0"], name, "E0")
            e_pre = (e_pre + list(e0))[-need:]
        if "Y0" in opts:
            y0 = series_of(opts["Y0"], name, "Y0")
            e_pre = (e_pre + list(y0 - p["Offset"]))[-need:]
        return v_pre, e_pre

    def draw_z(it, p, shape):
        rng = getattr(it, "_rng", None) \
            or np.random.default_rng()
        if p["Dist"] == "t":
            dof = p["DoF"]
            return rng.standard_t(dof, shape) \
                / math.sqrt(dof / (dof - 2))
        return rng.standard_normal(shape)

    def gjr_simulate(it, mdl, a):
        name = "simulate"
        if len(a) < 2:
            err(name, "simulate(Mdl,numObs) می‌خواهد")
        nobs = pos_int(a[1], name, "numObs", lo=1)
        opts = nv_pairs(name, a[2:],
                        ["NumPaths", "E0", "V0", "Y0"])
        npaths = pos_int(opts["NumPaths"], name, "NumPaths",
                         lo=1) if "NumPaths" in opts else 1
        p = gjr_params(mdl, name)
        gjr_require_full(p, name)
        V = np.empty((nobs, npaths))
        Y = np.empty((nobs, npaths))
        z = draw_z(it, p, (nobs, npaths))
        for path in range(npaths):
            v_pre, e_pre = gjr_presample(p, opts, name)
            vhist, ehist = list(v_pre), list(e_pre)
            for t in range(nobs):
                val = p["Constant"]
                for j, g in enumerate(p["GARCH"], 1):
                    val += g * vhist[-j]
                for j, al in enumerate(p["ARCH"], 1):
                    val += al * ehist[-j] ** 2
                for j, xi in enumerate(p["Leverage"], 1):
                    if ehist[-j] < 0:
                        val += xi * ehist[-j] ** 2
                if val <= 0:
                    err(name, "واریانس شرطی نامثبت شد؛ "
                        "پارامترها مجاز نیستند")
                e = math.sqrt(val) * z[t, path]
                V[t, path] = val
                Y[t, path] = p["Offset"] + e
                vhist.append(val)
                ehist.append(e)
        return multi_out(it, [V, Y])

    def gjr_infer(it, mdl, a):
        name = "infer"
        if len(a) < 2:
            err(name, "infer(Mdl,Y) می‌خواهد")
        if is_table(a[1]):
            err(name, "infer با جدول در این گام ساخته نشده "
                "است (ماندهٔ برچسب‌خوردهٔ D2)")
        Y = matrix_of(a[1], name, "Y")
        opts = nv_pairs(name, a[2:], ["E0", "V0", "Y0"])
        p = gjr_params(mdl, name)
        gjr_require_full(p, name)
        V = np.empty_like(Y)
        E = Y - p["Offset"]
        logl = np.empty((1, Y.shape[1]))
        for c in range(Y.shape[1]):
            v_pre, e_pre = gjr_presample(
                p, opts, name, y_var=float(np.var(Y[:, c])))
            v = gjr_variance(p, E[:, c], v_pre, e_pre)
            if np.any(v <= 0):
                err(name, "واریانس شرطی نامثبت شد")
            V[:, c] = v
            logl[0, c] = gjr_logl(p, E[:, c], v)
        return multi_out(it, [V, E, logl])

    def gjr_logl(p, eps, v):
        if p["Dist"] == "t":
            dof = p["DoF"]
            from scipy.special import gammaln
            return float(np.sum(
                gammaln((dof + 1) / 2) - gammaln(dof / 2)
                - 0.5 * math.log(math.pi * (dof - 2))
                - 0.5 * np.log(v)
                - (dof + 1) / 2 * np.log(
                    1 + eps ** 2 / ((dof - 2) * v))))
        return float(np.sum(
            -0.5 * (math.log(2 * math.pi) + np.log(v)
                    + eps ** 2 / v)))

    def gjr_forecast(it, mdl, a):
        name = "forecast"
        if len(a) < 2:
            err(name, "forecast(Mdl,numPeriods) می‌خواهد")
        horizon = pos_int(a[1], name, "numPeriods", lo=1)
        opts = nv_pairs(name, a[2:], ["Y0", "V0", "E0"])
        p = gjr_params(mdl, name)
        gjr_require_full(p, name)
        v_pre, e_pre = gjr_presample(p, opts, name)
        # presample innovations are known only when E0/Y0
        # was supplied; otherwise their squared expectation
        # is the presample variance and the leverage
        # expectation is half of it, so the no-presample
        # forecast is the unconditional variance (documented)
        known_e = 0
        for key in ("E0", "Y0"):
            if key in opts:
                known_e = max(known_e, min(
                    len(series_of(opts[key], name, key)),
                    len(e_pre)))
        vhist, ehist = list(v_pre), list(e_pre)
        out = np.empty((horizon, 1))
        for h in range(horizon):
            val = p["Constant"]
            for j, g in enumerate(p["GARCH"], 1):
                val += g * vhist[-j]
            for j, al in enumerate(p["ARCH"], 1):
                # future squared innovations: expectation
                # is the forecast variance itself (MMSE)
                val += al * (ehist[-j] ** 2
                             if 0 < j - h <= known_e
                             else vhist[-j])
            for j, xi in enumerate(p["Leverage"], 1):
                if 0 < j - h <= known_e:
                    if ehist[-j] < 0:
                        val += xi * ehist[-j] ** 2
                else:
                    val += 0.5 * xi * vhist[-j]
            out[h, 0] = val
            vhist.append(val)
            ehist.append(0.0)
        return out

    def gjr_estimate(it, mdl, a):
        name = "estimate"
        if len(a) < 2:
            err(name, "estimate(Mdl,Y) می‌خواهد")
        if is_table(a[1]):
            err(name, "estimate با جدول در این گام ساخته "
                "نشده است (ماندهٔ برچسب‌خوردهٔ D2)")
        y = series_of(a[1], name, "Y")
        if len(y) < 20:
            err(name, "دست‌کم 20 مشاهده لازم است")
        opts = nv_pairs(name, a[2:], ["E0", "V0", "Y0"])
        p0 = gjr_params(mdl, name)
        # free parameters: every NaN entry, in fixed order
        slots = []
        if math.isnan(p0["Constant"]):
            slots.append(("Constant", None))
        for field in ("GARCH", "ARCH", "Leverage"):
            for j, v in enumerate(p0[field]):
                if math.isnan(v):
                    slots.append((field, j))
        if math.isnan(p0["Offset"]):
            slots.append(("Offset", None))
        if p0["Dist"] == "t" and (p0["DoF"] is None
                                  or math.isnan(p0["DoF"])):
            slots.append(("DoF", None))
        var_y = float(np.var(y)) or 1.0

        def build(theta):
            p = copy.deepcopy(p0)
            for (field, j), val in zip(slots, theta):
                if j is None:
                    p[field] = float(val)
                else:
                    p[field][j] = float(val)
            return p

        def nll(theta):
            p = build(theta)
            eps = y - p["Offset"]
            v_pre, e_pre = gjr_presample(p, opts, name,
                                         y_var=var_y)
            v = gjr_variance(p, eps, v_pre, e_pre)
            if np.any(v <= 0) or not np.all(np.isfinite(v)):
                return 1e12
            return -gjr_logl(p, eps, v)

        if slots:
            from scipy.optimize import minimize
            x0, bounds = [], []
            for field, j in slots:
                if field == "Constant":
                    x0.append(0.05 * var_y)
                    bounds.append((1e-12, None))
                elif field == "GARCH":
                    x0.append(0.7 / max(len(p0["GARCH"]), 1))
                    bounds.append((0.0, 2.0))
                elif field == "ARCH":
                    x0.append(0.1 / max(len(p0["ARCH"]), 1))
                    bounds.append((0.0, 2.0))
                elif field == "Leverage":
                    x0.append(0.05)
                    bounds.append((-1.0, 2.0))
                elif field == "Offset":
                    x0.append(float(np.mean(y)))
                    bounds.append((None, None))
                else:  # DoF
                    x0.append(10.0)
                    bounds.append((2.1, 200.0))
            res = minimize(nll, np.array(x0), method="L-BFGS-B",
                           bounds=bounds)
            theta = res.x
            logl = -float(res.fun)
            cov = numeric_cov(nll, theta)
        else:
            theta = np.empty(0)
            logl = -nll(theta)
            cov = np.empty((0, 0))
        p = build(theta)
        est = copy.deepcopy(mdl)
        d = est.data[0][0]
        d["Constant"] = num(p["Constant"])
        d["Offset"] = num(p["Offset"])
        for field in ("GARCH", "ARCH", "Leverage"):
            d[field] = cell_of(p[field])
        if p["Dist"] == "t":
            d["Distribution"] = StructArray(
                ["Name", "DoF"],
                [[{"Name": "t", "DoF": num(p["DoF"])}]])
        info = StructArray(
            ["LogLikelihood", "NumObservations"],
            [[{"LogLikelihood": num(logl),
               "NumObservations": num(len(y))}]])
        return multi_out(it, [est, cov, num(logl), info])

    def numeric_cov(nll, theta):
        n = len(theta)
        if n == 0:
            return np.empty((0, 0))
        h = 1e-5 * np.maximum(1.0, np.abs(theta))
        f0 = nll(theta)
        hess = np.zeros((n, n))
        for i in range(n):
            ei = np.zeros(n)
            ei[i] = h[i]
            hess[i, i] = (nll(theta + ei) - 2 * f0
                          + nll(theta - ei)) / h[i] ** 2
            for j in range(i + 1, n):
                ej = np.zeros(n)
                ej[j] = h[j]
                hess[i, j] = hess[j, i] = (
                    nll(theta + ei + ej)
                    - nll(theta + ei - ej)
                    - nll(theta - ei + ej)
                    + nll(theta - ei - ej)) \
                    / (4 * h[i] * h[j])
        try:
            return np.linalg.inv(hess)
        except np.linalg.LinAlgError:
            return np.linalg.pinv(hess)

    # ---------- D2 model methods: regARIMA ----------
    def reg_params(mdl, name):
        d = mdl.data[0][0]
        if coeff_list(d["SAR"]) or coeff_list(d["SMA"]):
            err(name, "SAR/SMA فصلی در این گام ساخته نشده "
                "است (ماندهٔ برچسب‌خوردهٔ D2)")
        dist = d["Distribution"].data[0][0]
        beta = np.asarray(d["Beta"], dtype=float).ravel()
        return {
            "Intercept": float(d["Intercept"][0, 0]),
            "Beta": list(beta),
            "AR": coeff_list(d["AR"]),
            "MA": coeff_list(d["MA"]),
            "D": int(d["D"][0, 0]),
            "Variance": float(d["Variance"][0, 0]),
            "Dist": dist["Name"],
            "DoF": float(dist["DoF"][0, 0])
            if "DoF" in dist else None,
        }

    def reg_require_full(p, name):
        vals = [p["Intercept"], p["Variance"]] + p["Beta"] \
            + p["AR"] + p["MA"]
        if p["Dist"] == "t":
            vals.append(p["DoF"])
        if any(v is None or math.isnan(v) for v in vals):
            err(name, "مدل کامل مشخص نیست؛ پارامتر NaN دارد "
                "(نخست estimate)")

    def ar_poly(p):
        # (1 - phi L)(1 - L)^D = 1 - sum a_j L^j
        poly = np.array([1.0])
        if p["AR"]:
            poly = np.convolve(
                poly, np.array([1.0] + [-v for v in p["AR"]]))
        for _ in range(p["D"]):
            poly = np.convolve(poly, np.array([1.0, -1.0]))
        return -poly[1:]  # a_j coefficients

    def reg_eps(p, u, u_pre, e_pre):
        a = ar_poly(p)
        eps = np.empty(len(u))
        uhist = list(u_pre)
        ehist = list(e_pre)
        for t in range(len(u)):
            val = u[t]
            for j, aj in enumerate(a, 1):
                val -= aj * uhist[-j]
            for j, th in enumerate(p["MA"], 1):
                val -= th * ehist[-j]
            eps[t] = val
            uhist.append(u[t])
            ehist.append(val)
        return eps

    def reg_presample(p, opts, name, u_first=0.0):
        need = max(len(ar_poly(p)), len(p["MA"]), 1)
        u_pre = [u_first] * need
        e_pre = [0.0] * need
        if "U0" in opts:
            u0 = series_of(opts["U0"], name, "U0")
            u_pre = (u_pre + list(u0))[-need:]
        if "E0" in opts:
            e0 = series_of(opts["E0"], name, "E0")
            e_pre = (e_pre + list(e0))[-need:]
        return u_pre, e_pre

    def reg_regressors(p, opts, name, nobs, key="X"):
        if key in opts:
            X = matrix_of(opts[key], name, key)
            if X.shape[0] != nobs:
                err(name, f"{key} باید {nobs} سطر داشته باشد")
            if X.shape[1] != len(p["Beta"]):
                err(name, f"{key} باید به شمار Beta ستون "
                    "داشته باشد")
            return X
        if p["Beta"]:
            err(name, f"مدل Beta دارد؛ {key} لازم است")
        return np.empty((nobs, 0))

    def reg_simulate(it, mdl, a):
        name = "simulate"
        if len(a) < 2:
            err(name, "simulate(Mdl,numObs) می‌خواهد")
        nobs = pos_int(a[1], name, "numObs", lo=1)
        opts = nv_pairs(name, a[2:],
                        ["X", "NumPaths", "U0", "E0", "Y0",
                         "X0"])
        npaths = pos_int(opts["NumPaths"], name, "NumPaths",
                         lo=1) if "NumPaths" in opts else 1
        p = reg_params(mdl, name)
        reg_require_full(p, name)
        X = reg_regressors(p, opts, name, nobs)
        base = p["Intercept"] + (X @ np.array(p["Beta"])
                                 if p["Beta"]
                                 else np.zeros(nobs))
        acoef = ar_poly(p)
        Y = np.empty((nobs, npaths))
        z = draw_z(it, {"Dist": p["Dist"], "DoF": p["DoF"]},
                   (nobs, npaths))
        for path in range(npaths):
            u_pre, e_pre = reg_presample(p, opts, name)
            uhist, ehist = list(u_pre), list(e_pre)
            for t in range(nobs):
                e = math.sqrt(p["Variance"]) * z[t, path]
                u = e
                for j, aj in enumerate(acoef, 1):
                    u += aj * uhist[-j]
                for j, th in enumerate(p["MA"], 1):
                    u += th * ehist[-j]
                Y[t, path] = base[t] + u
                uhist.append(u)
                ehist.append(e)
        return Y

    def reg_infer(it, mdl, a):
        name = "infer"
        if len(a) < 2:
            err(name, "infer(Mdl,Y) می‌خواهد")
        if is_table(a[1]):
            err(name, "infer با جدول در این گام ساخته نشده "
                "است (ماندهٔ برچسب‌خوردهٔ D2)")
        Y = matrix_of(a[1], name, "Y")
        opts = nv_pairs(name, a[2:], ["X", "U0", "E0"])
        p = reg_params(mdl, name)
        reg_require_full(p, name)
        X = reg_regressors(p, opts, name, Y.shape[0])
        base = p["Intercept"] + (X @ np.array(p["Beta"])
                                 if p["Beta"]
                                 else np.zeros(Y.shape[0]))
        U = Y - np.asarray(base).reshape(-1, 1)
        E = np.empty_like(U)
        logl = np.empty((1, Y.shape[1]))
        for c in range(Y.shape[1]):
            u_pre, e_pre = reg_presample(
                p, opts, name, u_first=float(U[0, c]))
            E[:, c] = reg_eps(p, U[:, c], u_pre, e_pre)
            v = np.full(len(U), p["Variance"])
            logl[0, c] = gjr_logl(
                {"Dist": p["Dist"], "DoF": p["DoF"]},
                E[:, c], v)
        V = np.full_like(U, p["Variance"])
        return multi_out(it, [E, U, V, logl])

    def reg_forecast(it, mdl, a):
        name = "forecast"
        if len(a) < 2:
            err(name, "forecast(Mdl,numPeriods) می‌خواهد")
        horizon = pos_int(a[1], name, "numPeriods", lo=1)
        opts = nv_pairs(name, a[2:],
                        ["Y0", "X0", "XF", "U0", "E0"])
        p = reg_params(mdl, name)
        reg_require_full(p, name)
        XF = reg_regressors(p, opts, name, horizon, key="XF") \
            if p["Beta"] else np.empty((horizon, 0))
        # presample disturbances: U0, else inferred from
        # Y0/X0, else zero (documented backcast approximated
        # by the last observed disturbance, labelled)
        if "U0" in opts:
            u_pre, e_pre = reg_presample(p, opts, name)
        elif "Y0" in opts:
            y0 = series_of(opts["Y0"], name, "Y0")
            if p["Beta"]:
                if "X0" not in opts:
                    err(name, "با Beta و Y0، ‏X0 لازم است")
                X0 = matrix_of(opts["X0"], name, "X0")
                u0 = y0 - p["Intercept"] \
                    - X0 @ np.array(p["Beta"])
            else:
                u0 = y0 - p["Intercept"]
            o2 = dict(opts)
            o2["U0"] = u0.reshape(-1, 1)
            u_pre, e_pre = reg_presample(p, o2, name)
            if "E0" not in opts:
                eps0 = reg_eps(p, u0,
                               [float(u0[0])] * len(u_pre),
                               [0.0] * len(e_pre))
                e_pre = (e_pre + list(eps0))[-len(e_pre):]
        else:
            u_pre, e_pre = reg_presample(p, opts, name)
        acoef = ar_poly(p)
        uhist, ehist = list(u_pre), list(e_pre)
        U = np.empty((horizon, 1))
        for h in range(horizon):
            u = 0.0
            for j, aj in enumerate(acoef, 1):
                u += aj * uhist[-j]
            for j, th in enumerate(p["MA"], 1):
                if h - j < 0:
                    u += th * ehist[-j]
            U[h, 0] = u
            uhist.append(u)
            ehist.append(0.0)
        base = p["Intercept"] + (XF @ np.array(p["Beta"])
                                 if p["Beta"]
                                 else np.zeros(horizon))
        Y = np.asarray(base, dtype=float).reshape(horizon, 1) \
            + U
        # psi weights of the ARIMA error for YMSE
        psi = np.zeros(horizon)
        if horizon:
            psi[0] = 1.0
        for h in range(1, horizon):
            val = p["MA"][h - 1] if h - 1 < len(p["MA"]) \
                else 0.0
            for j, aj in enumerate(acoef, 1):
                if h - j >= 0:
                    val += aj * psi[h - j]
            psi[h] = val
        ymse = (p["Variance"]
                * np.cumsum(psi ** 2)).reshape(-1, 1)
        return multi_out(it, [Y, ymse, U])

    def reg_estimate(it, mdl, a):
        name = "estimate"
        if len(a) < 2:
            err(name, "estimate(Mdl,Y) می‌خواهد")
        if is_table(a[1]):
            err(name, "estimate با جدول در این گام ساخته "
                "نشده است (ماندهٔ برچسب‌خوردهٔ D2)")
        y = series_of(a[1], name, "Y")
        if len(y) < 20:
            err(name, "دست‌کم 20 مشاهده لازم است")
        opts = nv_pairs(name, a[2:], ["X", "U0", "E0"])
        p0 = reg_params(mdl, name)
        if "X" in opts:
            X = matrix_of(opts["X"], name, "X")
            if X.shape[0] != len(y):
                err(name, "X هم‌سطر Y باشد")
            if not p0["Beta"]:
                p0["Beta"] = [float("nan")] * X.shape[1]
            elif X.shape[1] != len(p0["Beta"]):
                err(name, "X به شمار Beta ستون داشته باشد")
        else:
            X = np.empty((len(y), 0))
            if p0["Beta"]:
                err(name, "مدل Beta دارد؛ X لازم است")
        slots = []
        if math.isnan(p0["Intercept"]):
            slots.append(("Intercept", None))
        for field in ("Beta", "AR", "MA"):
            for j, v in enumerate(p0[field]):
                if math.isnan(v):
                    slots.append((field, j))
        if math.isnan(p0["Variance"]):
            slots.append(("Variance", None))
        if p0["Dist"] == "t" and (p0["DoF"] is None
                                  or math.isnan(p0["DoF"])):
            slots.append(("DoF", None))

        def build(theta):
            p = copy.deepcopy(p0)
            for (field, j), val in zip(slots, theta):
                if j is None:
                    p[field] = float(val)
                else:
                    p[field][j] = float(val)
            return p

        def nll(theta):
            p = build(theta)
            base = p["Intercept"] + (
                X @ np.array(p["Beta"]) if p["Beta"] else 0.0)
            u = y - base
            u_pre, e_pre = reg_presample(
                p, opts, name, u_first=float(u[0]))
            eps = reg_eps(p, u, u_pre, e_pre)
            if not np.all(np.isfinite(eps)):
                return 1e12
            v = np.full(len(y), p["Variance"])
            return -gjr_logl(
                {"Dist": p["Dist"], "DoF": p["DoF"]}, eps, v)

        if slots:
            from scipy.optimize import minimize
            x0, bounds = [], []
            for field, j in slots:
                if field == "Intercept":
                    x0.append(float(np.mean(y)))
                    bounds.append((None, None))
                elif field == "Beta":
                    x0.append(0.0)
                    bounds.append((None, None))
                elif field in ("AR", "MA"):
                    x0.append(0.1)
                    bounds.append((-2.0, 2.0))
                elif field == "Variance":
                    x0.append(float(np.var(y)) or 1.0)
                    bounds.append((1e-12, None))
                else:
                    x0.append(10.0)
                    bounds.append((2.1, 200.0))
            res = minimize(nll, np.array(x0), method="L-BFGS-B",
                           bounds=bounds)
            theta = res.x
            logl = -float(res.fun)
            cov = numeric_cov(nll, theta)
        else:
            theta = np.empty(0)
            logl = -nll(theta)
            cov = np.empty((0, 0))
        p = build(theta)
        est = copy.deepcopy(mdl)
        d = est.data[0][0]
        d["Intercept"] = num(p["Intercept"])
        d["Variance"] = num(p["Variance"])
        d["Beta"] = np.array([p["Beta"]], dtype=float) \
            if p["Beta"] else np.empty((1, 0))
        d["AR"] = cell_of(p["AR"])
        d["MA"] = cell_of(p["MA"])
        if p["Dist"] == "t":
            d["Distribution"] = StructArray(
                ["Name", "DoF"],
                [[{"Name": "t", "DoF": num(p["DoF"])}]])
        info = StructArray(
            ["LogLikelihood", "NumObservations"],
            [[{"LogLikelihood": num(logl),
               "NumObservations": num(len(y))}]])
        return multi_out(it, [est, cov, num(logl), info])

    # ---------- method dispatch ----------
    def simulate525(it, a):
        if a:
            oc = object_class(a[0])
            if oc == "gjr":
                return gjr_simulate(it, a[0], a)
            if oc == "regARIMA":
                return reg_simulate(it, a[0], a)
        return ORIG["simulate"](it, a)

    def forecast525(it, a):
        if a:
            oc = object_class(a[0])
            if oc == "gjr":
                return gjr_forecast(it, a[0], a)
            if oc == "regARIMA":
                return reg_forecast(it, a[0], a)
            if oc in ("conjugateblm", "diffuseblm",
                      "semiconjugateblm", "lassoblm"):
                return blm_forecast(it, a[0], a)
        return ORIG["forecast"](it, a)

    def infer525(it, a):
        if a:
            oc = object_class(a[0])
            if oc == "gjr":
                return gjr_infer(it, a[0], a)
            if oc == "regARIMA":
                return reg_infer(it, a[0], a)
            if oc:
                err("infer", f"infer برای {oc} در این گام "
                    "ساخته نشده است (ماندهٔ برچسب‌خورده)")
        err("infer", "infer(Mdl,Y) با Mdl از gjr یا "
            "regARIMA می‌خواهد")

    def estimate525(it, a):
        if a:
            oc = object_class(a[0])
            if oc == "gjr":
                return gjr_estimate(it, a[0], a)
            if oc == "regARIMA":
                return reg_estimate(it, a[0], a)
            if oc in ("conjugateblm", "diffuseblm"):
                return blm_estimate(it, a[0], a)
            if oc:
                err("estimate", f"estimate برای {oc} در این "
                    "گام ساخته نشده است (ماندهٔ برچسب‌خوردهٔ "
                    "D3؛ MCMC یا فیلتر کالمن می‌خواهد)")
        err("estimate", "estimate(Mdl,Y) با Mdl از gjr یا "
            "regARIMA یا bayeslm می‌خواهد")

    # ---------- D3: cffilter ----------
    def cf_cycle(y, lower, upper, symmetric, lag, stationary,
                 drift):
        T = len(y)
        x = y.astype(float).copy()
        line = np.zeros(T)
        if drift:
            line = np.arange(T) * (x[-1] - x[0]) / (T - 1)
            x = x - line
        a = 2 * math.pi / upper
        b = 2 * math.pi / lower
        B0 = (b - a) / math.pi

        def Bj(j):
            if j == 0:
                return B0
            return (math.sin(b * j) - math.sin(a * j)) \
                / (math.pi * j)

        cyc = np.full(T, np.nan)
        if symmetric:
            # Baxter-King form of the symmetric CF filter:
            # ideal weights shifted so they sum to zero
            w = np.array([Bj(j) for j in range(lag + 1)])
            theta = -(w[0] + 2 * w[1:].sum()) / (2 * lag + 1)
            w = w + theta
            for t in range(lag, T - lag):
                cyc[t] = w[0] * x[t] + sum(
                    w[j] * (x[t + j] + x[t - j])
                    for j in range(1, lag + 1))
        else:
            # asymmetric full-sample CF (random-walk form);
            # stationary form uses ideal weights truncated at
            # the endpoints (documented adjustment, labelled)
            B = np.array([Bj(j) for j in range(T)])
            for t in range(T):
                nf = T - 1 - t  # future obs
                npast = t       # past obs
                val = B0 * x[t]
                if nf >= 1:
                    val += float(B[1:nf] @ x[t + 1:T - 1]) \
                        if nf > 1 else 0.0
                    if stationary:
                        val += B[nf] * x[T - 1]
                    else:
                        tail = -0.5 * B0 - B[1:nf].sum()
                        val += tail * x[T - 1]
                if npast >= 1:
                    val += float(B[1:npast]
                                 @ x[t - 1:0:-1]) \
                        if npast > 1 else 0.0
                    if stationary:
                        val += B[npast] * x[0]
                    else:
                        tail = -0.5 * B0 - B[1:npast].sum()
                        val += tail * x[0]
                cyc[t] = val
        trend = y - cyc
        return trend, cyc

    def cffilter_fn(it, a):
        name = "cffilter"
        if not a:
            err(name, "[Trend,Cyclical] = cffilter(Y) "
                "می‌خواهد")
        tbl = a[0] if is_table(a[0]) else None
        opts = nv_pairs(name, a[1:],
                        ["LowerCutoff", "UpperCutoff",
                         "FilterType", "LagLength",
                         "Stationarity", "Drift",
                         "DataVariables"])
        if tbl is not None:
            idxs = select_vars(tbl, opts.get("DataVariables"),
                               name, opt="DataVariables")
            Y = np.column_stack([table_col(tbl, i, name)
                                 for i in idxs])
            names = [tbl.names[i] for i in idxs]
        else:
            if "DataVariables" in opts:
                err(name, "DataVariables فقط با ورودی جدول "
                    "است")
            Y = matrix_of(a[0], name, "Y")
            names = None
        # documented: rows with any NaN are removed
        keep = ~np.isnan(Y).any(axis=1)
        Yk = Y[keep]
        if len(Yk) < 5:
            err(name, "دست‌کم 5 مشاهدهٔ کامل لازم است")
        nvars = Y.shape[1]

        def per_var(key, default, parser):
            if key not in opts:
                return [default] * nvars
            vals = parser(opts[key])
            if len(vals) == 1:
                return vals * nvars
            if len(vals) != nvars:
                err(name, f"{key} اسکالر یا به شمار سری‌ها "
                    "باشد")
            return vals

        lowers = per_var("LowerCutoff", 6.0,
                         lambda v: vec_opt(v, name,
                                           "LowerCutoff"))
        uppers = per_var("UpperCutoff", 32.0,
                         lambda v: vec_opt(v, name,
                                           "UpperCutoff"))
        lags = per_var("LagLength", 12,
                       lambda v: [int(x) for x in
                                  vec_opt(v, name,
                                          "LagLength")])
        stats_ = per_var("Stationarity", False,
                         lambda v: [bool(x) for x in
                                    vec_opt(v, name,
                                            "Stationarity")])
        drifts = per_var("Drift", False,
                         lambda v: [bool(x) for x in
                                    vec_opt(v, name, "Drift")])
        symmetric = "LagLength" in opts
        if "FilterType" in opts:
            ft = text_of(opts["FilterType"])
            if ft is None or ft.strip().lower() not in (
                    "asymmetric", "symmetric"):
                err(name, "FilterType برابر 'asymmetric' یا "
                    "'symmetric' باشد")
            symmetric = ft.strip().lower() == "symmetric" \
                or symmetric
        trend_k = np.empty_like(Yk)
        cyc_k = np.empty_like(Yk)
        for j in range(nvars):
            if not 2 <= lowers[j] < uppers[j]:
                err(name, "2 <= LowerCutoff < UpperCutoff "
                    "باشد")
            if symmetric and not 1 <= lags[j] \
                    < (len(Yk) - 1) / 2:
                err(name, "LagLength میان 1 و (numObs-1)/2 "
                    "باشد")
            tr, cy = cf_cycle(Yk[:, j], lowers[j], uppers[j],
                              symmetric, lags[j], stats_[j],
                              drifts[j])
            trend_k[:, j] = tr
            cyc_k[:, j] = cy
        trend = np.full_like(Y, np.nan)
        cyc = np.full_like(Y, np.nan)
        trend[keep] = trend_k
        cyc[keep] = cyc_k
        if tbl is not None:
            tt = TableArray(
                names,
                [trend[:, j:j + 1] for j in range(nvars)],
                tbl.rownames, tbl.rowtimes, tbl.time_name)
            ct = TableArray(
                names,
                [cyc[:, j:j + 1] for j in range(nvars)],
                tbl.rownames, tbl.rowtimes, tbl.time_name)
            return multi_out(it, [tt, ct])
        return multi_out(it, [trend, cyc])

    # ---------- D3: egcitest ----------
    # MacKinnon critical values, two variables with constant
    # in the cointegrating regression (in-house table from
    # phase 781; 1/5/10 percent).  Other dimensions/forms
    # have no sourced table here: explicit error, labelled.
    EG_CV = [-3.90, -3.34, -3.04]
    EG_QUANT = [0.01, 0.05, 0.10]

    def logit_interp(stat, crits, quant, clip=(0.001, 0.999)):
        ys = np.log(np.array(quant) / (1 - np.array(quant)))
        crits = np.asarray(crits, dtype=float)
        if stat <= crits[0]:
            slope = (ys[1] - ys[0]) / (crits[1] - crits[0])
            logit = ys[0] + slope * (stat - crits[0])
        elif stat >= crits[-1]:
            slope = (ys[-1] - ys[-2]) / (crits[-1]
                                         - crits[-2])
            logit = ys[-1] + slope * (stat - crits[-1])
        else:
            logit = float(np.interp(stat, crits, ys))
        p = 1.0 / (1.0 + math.exp(-max(min(logit, 30.0),
                                       -30.0)))
        return min(max(p, clip[0]), clip[1])

    def crit_at_alpha(crits, quant, alpha):
        ys = np.log(np.array(quant) / (1 - np.array(quant)))
        la = math.log(alpha / (1 - alpha))
        if la <= ys[0]:
            slope = (crits[1] - crits[0]) / (ys[1] - ys[0])
            return float(crits[0] + slope * (la - ys[0]))
        if la >= ys[-1]:
            slope = (crits[-1] - crits[-2]) / (ys[-1]
                                               - ys[-2])
            return float(crits[-1] + slope * (la - ys[-1]))
        return float(np.interp(la, ys, crits))

    def egcitest_fn(it, a):
        name = "egcitest"
        if not a:
            err(name, "[h,pValue,stat,cValue] = egcitest(Y) "
                "می‌خواهد")
        tbl = a[0] if is_table(a[0]) else None
        opts = nv_pairs(name, a[1:],
                        ["CReg", "CVec", "RReg", "Lags",
                         "Test", "Alpha", "ResponseVariable",
                         "PredictorVariables",
                         "PredictorNames"])
        if tbl is not None:
            resp = select_vars(
                tbl, opts.get("ResponseVariable"), name,
                opt="ResponseVariable", single=True)[0] \
                if "ResponseVariable" in opts else 0
            pred_spec = opts.get("PredictorVariables",
                                 opts.get("PredictorNames"))
            if pred_spec is not None:
                preds = select_vars(tbl, pred_spec, name,
                                    opt="PredictorVariables")
            else:
                preds = [i for i in range(len(tbl.names))
                         if i != resp]
            Y = np.column_stack(
                [table_col(tbl, resp, name)]
                + [table_col(tbl, i, name) for i in preds])
        else:
            Y = matrix_of(a[0], name, "Y")
        keep = ~np.isnan(Y).any(axis=1)
        Y = Y[keep]
        T, ndims = Y.shape
        if ndims < 2:
            err(name, "دست‌کم دو سری لازم است")
        if T < 20:
            err(name, "دست‌کم 20 مشاهده لازم است")
        if "CVec" in opts:
            err(name, "CVec در این گام ساخته نشده است "
                "(ماندهٔ برچسب‌خوردهٔ D3)")
        rows = expand_opts(name, opts, {
            "CReg": (["c"], lambda v: [
                x.lower() for x in text_list(v, name,
                                             "CReg")]),
            "RReg": (["pp"], lambda v: [
                x.lower() for x in text_list(v, name,
                                             "RReg")]),
            "Test": (["t1"], lambda v: [
                x.lower() for x in text_list(v, name,
                                             "Test")]),
            "Lags": ([0], lambda v: [
                int(x) for x in vec_opt(v, name, "Lags")]),
            "Alpha": ([0.05], lambda v:
                      vec_opt(v, name, "Alpha")),
        })
        hs, ps, stats_, cvs = [], [], [], []
        reg1_rows, reg2_rows = [], []
        for r in rows:
            if r["CReg"] not in ("nc", "c", "ct", "ctt"):
                err(name, "CReg یکی از 'nc' و 'c' و 'ct' و "
                    "'ctt' باشد")
            if r["RReg"] not in ("adf", "pp"):
                err(name, "RReg برابر 'adf' یا 'pp' باشد")
            if r["Test"] not in ("t1", "t2"):
                err(name, "Test برابر 't1' یا 't2' باشد")
            if not 0.001 <= r["Alpha"] <= 0.999:
                err(name, "Alpha میان 0.001 و 0.999 باشد")
            if r["Lags"] < 0:
                err(name, "Lags نامنفی باشد")
            if not (r["CReg"] == "c" and ndims == 2
                    and r["Test"] == "t1"):
                err(name, "جدول بحرانی مستند این گام فقط "
                    "CReg='c' با دو متغیر و Test='t1' است؛ "
                    "صورت‌های دیگر ماندهٔ برچسب‌خوردهٔ D3 "
                    "است و عدد ساختگی ساخته نمی‌شود")
            det = []
            names1 = []
            if r["CReg"] in ("c", "ct", "ctt"):
                det.append(np.ones(T))
                names1.append("c")
            if r["CReg"] in ("ct", "ctt"):
                det.append(np.arange(1, T + 1, dtype=float))
                names1.append("t")
            if r["CReg"] == "ctt":
                det.append(np.arange(1, T + 1,
                                     dtype=float) ** 2)
                names1.append("t2")
            X1 = np.column_stack(det + [Y[:, j]
                                       for j in
                                       range(1, ndims)])
            names1 += [f"b{j}" for j in range(1, ndims)]
            row1, _b1, resid = reg_struct(Y[:, 0], X1,
                                          names1)
            # residual regression, Model='AR' (documented)
            stat, row2 = residual_unit_root(
                resid, r["RReg"], r["Lags"], r["Test"], name)
            p = logit_interp(stat, EG_CV, EG_QUANT)
            cv = crit_at_alpha(EG_CV, EG_QUANT, r["Alpha"])
            hs.append(p < r["Alpha"])
            ps.append(p)
            stats_.append(stat)
            cvs.append(cv)
            reg1_rows.append(row1)
            reg2_rows.append(row2)
        n = len(rows)
        reg1 = reg_array(reg1_rows)
        reg2 = reg_array(reg2_rows)
        if tbl is not None:
            tbl_out = stat_table(
                ["h", "pValue", "stat", "cValue", "Lags",
                 "Alpha", "Test", "CReg", "RReg"],
                [np.array(hs, dtype=bool).reshape(n, 1),
                 np.array(ps).reshape(n, 1),
                 np.array(stats_).reshape(n, 1),
                 np.array(cvs).reshape(n, 1),
                 np.array([[r["Lags"]] for r in rows],
                          dtype=float),
                 np.array([[r["Alpha"]] for r in rows],
                          dtype=float),
                 CellArray([[r["Test"]] for r in rows]),
                 CellArray([[r["CReg"]] for r in rows]),
                 CellArray([[r["RReg"].upper()]
                            for r in rows])], n)
            return multi_out(it, [tbl_out, reg1, reg2])
        return multi_out(it, [
            np.array([hs], dtype=bool), np.array([ps]),
            np.array([stats_]), np.array([cvs]), reg1, reg2])

    def residual_unit_root(e, rreg, lags, test, name):
        # ADF: de_t = rho e_{t-1} + sum gamma_j de_{t-j}
        # PP:  e_t = phi e_{t-1}, Newey-West correction
        T = len(e)
        if rreg == "adf":
            start = lags + 1
            dep = np.diff(e)[lags:]
            cols = [e[start - 1:T - 1]]
            names = ["a"]
            for j in range(1, lags + 1):
                cols.append(np.diff(e)[lags - j:T - 1 - j])
                names.append(f"d{j}")
            X = np.column_stack(cols)
            row, beta, _res = reg_struct(dep, X, names)
            rho = float(beta[0])
            se = float(row["se"][0, 0])
            n = len(dep)
            if test == "t1":
                stat = rho / se
            else:
                stat = n * rho
            return stat, row
        dep, lag_e = e[1:], e[:-1]
        X = lag_e.reshape(-1, 1)
        row, beta, resid = reg_struct(dep, X, ["a"])
        phi = float(beta[0])
        se = float(row["se"][0, 0])
        n = len(dep)
        s2 = float(row["MSE"][0, 0])
        gamma = [float(resid[k:] @ resid[:n - k]) / n
                 for k in range(lags + 1)]
        nw = gamma[0] + 2.0 * sum(
            (1 - j / (lags + 1)) * gamma[j]
            for j in range(1, lags + 1))
        if nw <= 0:
            err(name, "برآورد نیوی-وست مثبت نیست")
        if test == "t1":
            stat = math.sqrt(gamma[0] / nw) * (phi - 1) / se \
                - 0.5 * (nw - gamma[0]) / math.sqrt(nw) \
                * n * se / math.sqrt(s2)
        else:
            stat = n * (phi - 1) - 0.5 * n ** 2 * se ** 2 \
                / s2 * (nw - gamma[0])
        row = dict(row)
        row["NWEst"] = num(nw)
        return stat, row

    # ---------- D3: jcitest ----------
    # MacKinnon-Haug-Michelis (1999) critical values for the
    # H1 form (unrestricted constant), in-house table from
    # phase 418; other Johansen forms have no sourced table
    # here and error explicitly.
    JC_TRACE = {1: [2.7055, 3.8415, 6.6349],
                2: [13.4294, 15.4943, 19.9349],
                3: [27.0669, 29.7961, 35.4628],
                4: [44.4929, 47.8545, 54.6815],
                5: [65.8202, 69.8189, 77.8202]}
    JC_MAX = {1: [2.7055, 3.8415, 6.6349],
              2: [12.2971, 14.2639, 18.5200],
              3: [18.8928, 21.1314, 25.8650],
              4: [25.1236, 27.5843, 32.7172],
              5: [31.2379, 33.8777, 38.5252]}
    JC_QUANT = [0.10, 0.05, 0.01]

    def jcitest_fn(it, a):
        name = "jcitest"
        if not a:
            err(name, "h = jcitest(Y) می‌خواهد")
        tbl = a[0] if is_table(a[0]) else None
        opts = nv_pairs(name, a[1:],
                        ["Model", "Lags", "Test", "Alpha",
                         "DataVariables"])
        if tbl is not None:
            idxs = select_vars(tbl, opts.get("DataVariables"),
                               name, opt="DataVariables")
            Y = np.column_stack([table_col(tbl, i, name)
                                 for i in idxs])
        else:
            Y = matrix_of(a[0], name, "Y")
        keep = ~np.isnan(Y).any(axis=1)
        Y = Y[keep]
        T, k = Y.shape
        if k < 2:
            err(name, "دست‌کم دو سری لازم است")
        if k > 5:
            err(name, "جدول بحرانی MHM این گام تا پنج سری "
                "است (ماندهٔ برچسب‌خوردهٔ D3)")
        if T < 30:
            err(name, "دست‌کم 30 مشاهده لازم است")
        rows = expand_opts(name, opts, {
            "Model": (["H1"], lambda v: [
                x.upper() for x in text_list(v, name,
                                             "Model")]),
            "Test": (["trace"], lambda v: [
                x.lower() for x in text_list(v, name,
                                             "Test")]),
            "Lags": ([0], lambda v: [
                int(x) for x in vec_opt(v, name, "Lags")]),
            "Alpha": ([0.05], lambda v:
                      vec_opt(v, name, "Alpha")),
        })
        h_rows, p_rows, s_rows, c_rows = [], [], [], []
        mle_rows = []
        for r in rows:
            if r["Model"] != "H1":
                err(name, "فقط فرم H1 با جدول بحرانی مستند "
                    "ساخته شده است؛ فرم‌های دیگر ماندهٔ "
                    "برچسب‌خوردهٔ D3 است")
            if r["Test"] not in ("trace", "maxeig"):
                err(name, "Test برابر 'trace' یا 'maxeig' "
                    "باشد")
            if r["Lags"] < 0:
                err(name, "Lags نامنفی باشد")
            if not 0 < r["Alpha"] < 1:
                err(name, "Alpha میان 0 و 1 باشد")
            q = r["Lags"]  # VEC lags; VAR order q+1
            dY = np.diff(Y, axis=0)
            dep = dY[q:]
            level = Y[q:T - 1]
            nobs = len(dep)
            cols = [np.ones((nobs, 1))]
            for i in range(1, q + 1):
                cols.append(dY[q - i:T - 1 - i])
            Z = np.column_stack(cols)

            def resid_of(M):
                coef, *_ = np.linalg.lstsq(Z, M, rcond=None)
                return M - Z @ coef

            R0, R1 = resid_of(dep), resid_of(level)
            S00 = R0.T @ R0 / nobs
            S11 = R1.T @ R1 / nobs
            S01 = R0.T @ R1 / nobs
            try:
                M = np.linalg.solve(
                    S11, S01.T @ np.linalg.solve(S00, S01))
            except np.linalg.LinAlgError:
                err(name, "ماتریس‌های گشتاور تکین‌اند")
            evals, evecs = np.linalg.eig(M)
            order = np.argsort(-evals.real)
            lam = np.clip(evals.real[order], 0.0,
                          1.0 - 1e-12)
            beta_all = evecs.real[:, order]
            for j in range(k):
                scale = math.sqrt(max(
                    beta_all[:, j] @ S11 @ beta_all[:, j],
                    1e-300))
                beta_all[:, j] /= scale
            if r["Test"] == "trace":
                stat = np.array([
                    -nobs * np.sum(np.log(1 - lam[rr:]))
                    for rr in range(k)])
                table = JC_TRACE
            else:
                stat = -nobs * np.log(1 - lam)
                table = JC_MAX
            crits = [table[k - rr] for rr in range(k)]
            # crits are [90,95,99] percent points
            p = np.array([
                jc_pvalue(stat[rr], crits[rr])
                for rr in range(k)])
            cv = np.array([
                jc_crit(crits[rr], r["Alpha"])
                for rr in range(k)])
            h_rows.append(p < r["Alpha"])
            p_rows.append(p)
            s_rows.append(stat)
            c_rows.append(cv)
            mle = {"eigVal": lam.reshape(-1, 1)}
            for rr in range(k + 1):
                if rr == 0:
                    B = np.zeros((k, 0))
                    A = np.zeros((k, 0))
                else:
                    B = beta_all[:, :rr].copy()
                    A = S01 @ B
                    for j in range(rr):
                        if abs(B[0, j]) > 1e-10:
                            A[:, j] *= B[0, j]
                            B[:, j] /= B[0, j]
                mle[f"r{rr}"] = StructArray(
                    ["paramVals"],
                    [[{"paramVals": StructArray(
                        ["B", "A"],
                        [[{"B": B, "A": A}]])}]])
            mle_rows.append(mle)
        n = len(rows)
        h_tbl = TableArray(
            [f"r{rr}" for rr in range(k)]
            + ["Model", "Lags", "Test", "Alpha"],
            [np.array([[bool(h_rows[i][rr])]
                       for i in range(n)], dtype=bool)
             for rr in range(k)]
            + [CellArray([[r["Model"]] for r in rows]),
               np.array([[r["Lags"]] for r in rows],
                        dtype=float),
               CellArray([[r["Test"]] for r in rows]),
               np.array([[r["Alpha"]] for r in rows],
                        dtype=float)],
            [f"t{i + 1}" for i in range(n)])
        fields = list(mle_rows[0])
        mles = StructArray(fields, [[m] for m in mle_rows])
        return multi_out(it, [
            h_tbl, np.array(p_rows), np.array(s_rows),
            np.array(c_rows), mles])

    def jc_pvalue(stat, crits90_95_99):
        # right-tail p by logit interpolation on the
        # 90/95/99 percent points (labelled approximation,
        # same convention as phase 418)
        quant = np.array([0.10, 0.05, 0.01])
        ys = np.log(quant / (1 - quant))
        crits = np.asarray(crits90_95_99, dtype=float)
        if stat <= crits[0]:
            slope = (ys[1] - ys[0]) / (crits[1] - crits[0])
            logit = ys[0] + slope * (stat - crits[0])
        elif stat >= crits[-1]:
            slope = (ys[-1] - ys[-2]) / (crits[-1]
                                         - crits[-2])
            logit = ys[-1] + slope * (stat - crits[-1])
        else:
            logit = float(np.interp(stat, crits, ys))
        p = 1.0 / (1.0 + math.exp(-max(min(logit, 30.0),
                                       -30.0)))
        return min(max(p, 0.001), 0.999)

    def jc_crit(crits90_95_99, alpha):
        quant = np.array([0.10, 0.05, 0.01])
        ys = np.log(quant / (1 - quant))
        la = math.log(alpha / (1 - alpha))
        crits = np.asarray(crits90_95_99, dtype=float)
        if la >= ys[0]:
            slope = (crits[1] - crits[0]) / (ys[1] - ys[0])
            return float(crits[0] + slope * (la - ys[0]))
        if la <= ys[-1]:
            slope = (crits[-1] - crits[-2]) / (ys[-1]
                                               - ys[-2])
            return float(crits[-1] + slope * (la - ys[-1]))
        # ys decreasing; interp on reversed
        return float(np.interp(la, ys[::-1], crits[::-1]))

    # ---------- D3: ssm / dssm ----------
    def ssm_fn(kind):
        def fn(it, a):
            name = kind
            if not a:
                err(name, f"Mdl = {name}(A,B,C) یا "
                    f"{name}(A,B,C,D) می‌خواهد")
            if object_class(a[0]) in ("ssm", "dssm"):
                # documented conversion: diffuse variances
                # Inf -> 1e7 when converting to ssm
                src = copy.deepcopy(a[0])
                d = src.data[0][0]
                if kind == "ssm":
                    cov = np.asarray(d["Cov0"], dtype=float)
                    cov[np.isinf(cov)] = 1e7
                    d["Cov0"] = cov
                d["Type"] = kind
                return StructArray(list(d), [[d]])
            if not is_num(a[0]):
                err(name, "ParamMap تابعی در این گام ساخته "
                    "نشده است (ماندهٔ برچسب‌خوردهٔ D3)؛ "
                    "ماتریس‌های A و B و C بده")
            pos = []
            rest = list(a)
            while rest and is_num(rest[0]) and len(pos) < 4:
                pos.append(matrix_of(rest[0], name, "ماتریس"))
                rest = rest[1:]
            if len(pos) < 3:
                err(name, f"{name}(A,B,C[,D]) می‌خواهد")
            A, B, C = pos[0], pos[1], pos[2]
            D = pos[3] if len(pos) == 4 else np.empty((0, 0))
            m = A.shape[0]
            if A.shape[1] != m:
                err(name, "A مربعی باشد")
            if B.shape[0] != m:
                err(name, "B به شمار حالت‌ها سطر داشته باشد")
            if C.shape[1] != m:
                err(name, "C به شمار حالت‌ها ستون داشته باشد")
            if D.size and D.shape[0] != C.shape[0]:
                err(name, "D به شمار مشاهدات سطر داشته باشد")
            opts = nv_pairs(name, rest,
                            ["Mean0", "Cov0", "StateType"])
            # defaults: labelled approximation (the official
            # Algorithms defaults were not reproduced here)
            mean0 = np.zeros((m, 1))
            if kind == "dssm":
                state_type = np.full((m, 1), 2.0)
                cov0 = np.diag([math.inf] * m)
            else:
                state_type = np.zeros((m, 1))
                cov0 = np.eye(m)
                if np.all(np.isfinite(A)) and np.all(
                        np.isfinite(B)):
                    try:
                        from scipy.linalg import \
                            solve_discrete_lyapunov
                        if max(abs(np.linalg.eigvals(A))) < 1:
                            cov0 = solve_discrete_lyapunov(
                                A, B @ B.T)
                    except Exception:
                        pass
            if "Mean0" in opts:
                mean0 = matrix_of(opts["Mean0"], name,
                                  "Mean0").reshape(m, 1) \
                    if as_array(opts["Mean0"]).size == m \
                    else err(name, "Mean0 به شمار حالت‌ها "
                             "عنصر داشته باشد")
            if "Cov0" in opts:
                cov0 = matrix_of(opts["Cov0"], name, "Cov0")
                if cov0.shape != (m, m):
                    err(name, "Cov0 مربعی به شمار حالت‌ها "
                        "باشد")
            if "StateType" in opts:
                st = vec_opt(opts["StateType"], name,
                             "StateType")
                if len(st) == 1:
                    st = st * m
                if len(st) != m or any(
                        v not in (0.0, 1.0, 2.0) for v in st):
                    err(name, "StateType از 0 و 1 و 2 و به "
                        "شمار حالت‌ها باشد")
                state_type = np.array(st).reshape(m, 1)
            return make(kind, {
                "A": A, "B": B, "C": C, "D": D,
                "Mean0": mean0, "Cov0": cov0,
                "StateType": state_type,
                "ParamMap": np.empty((0, 0))})
        return fn

    # ---------- D3: bayeslm family ----------
    def blm_object(p, model_type, opts, name):
        intercept = True
        if "Intercept" in opts:
            intercept = bool(real_scalar(opts["Intercept"],
                                         name, "Intercept"))
        k = p + (1 if intercept else 0)
        var_names = None
        if "VarNames" in opts:
            var_names = text_list(opts["VarNames"], name,
                                  "VarNames")
            if len(var_names) == p:
                var_names = (["Intercept"] if intercept
                             else []) + var_names
            elif len(var_names) != k:
                err(name, "VarNames به شمار پیش‌بین‌ها یا "
                    "ضرایب باشد")
        if var_names is None:
            var_names = (["Intercept"] if intercept else []) \
                + [f"Beta({j})" for j in range(1, p + 1)]
        fields = {
            "NumPredictors": num(p),
            "Intercept": num(1 if intercept else 0),
            "VarNames": CellArray([[v] for v in var_names]),
        }
        cls = {"diffuse": "diffuseblm",
               "conjugate": "conjugateblm",
               "semiconjugate": "semiconjugateblm",
               "lasso": "lassoblm",
               "mixconjugate": "mixconjugateblm",
               "mixsemiconjugate": "mixsemiconjugateblm",
               }[model_type]
        if model_type in ("conjugate", "semiconjugate",
                          "mixconjugate", "mixsemiconjugate"):
            mu = np.zeros((k, 1))
            if "Mu" in opts:
                mu = matrix_of(opts["Mu"], name, "Mu") \
                    .reshape(k, 1) \
                    if as_array(opts["Mu"]).size == k \
                    else err(name, "Mu به شمار ضرایب عنصر "
                             "داشته باشد")
            # documented defaults: A=3, B=1; semiconjugate
            # prior std 100 (V=10000 I); conjugate V=I is a
            # labelled approximation of the default
            V = np.eye(k) * (10000.0 if "semi" in model_type
                             else 1.0)
            if "V" in opts:
                V = matrix_of(opts["V"], name, "V")
                if V.shape != (k, k):
                    err(name, "V مربعی به شمار ضرایب باشد")
            A = real_scalar(opts["A"], name, "A") \
                if "A" in opts else 3.0
            B = real_scalar(opts["B"], name, "B") \
                if "B" in opts else 1.0
            if A <= 0 or B <= 0:
                err(name, "A و B مثبت باشند")
            fields.update({"Mu": mu, "V": V,
                           "A": num(A), "B": num(B)})
        if model_type == "lasso":
            # documented default shrinkage: 0.01 intercept,
            # 1 for other coefficients
            lam = np.ones((k, 1))
            if intercept:
                lam[0, 0] = 0.01
            if "Lambda" in opts:
                lv = vec_opt(opts["Lambda"], name, "Lambda")
                if len(lv) == 1:
                    lam = np.full((k, 1), lv[0])
                elif len(lv) == k:
                    lam = np.array(lv).reshape(k, 1)
                else:
                    err(name, "Lambda اسکالر یا به شمار "
                        "ضرایب باشد")
            if np.any(lam <= 0):
                err(name, "Lambda مثبت باشد")
            A = real_scalar(opts["A"], name, "A") \
                if "A" in opts else 3.0
            B = real_scalar(opts["B"], name, "B") \
                if "B" in opts else 1.0
            fields.update({"Lambda": lam, "A": num(A),
                           "B": num(B)})
        return make(cls, fields)

    def bayeslm_fn(it, a):
        name = "bayeslm"
        if not a:
            err(name, "PriorMdl = bayeslm(NumPredictors) "
                "می‌خواهد")
        p = pos_int(a[0], name, "NumPredictors", lo=0)
        opts = nv_pairs(name, a[1:],
                        ["ModelType", "Intercept", "VarNames",
                         "Mu", "V", "A", "B", "Lambda",
                         "LogPDF", "BetaDraws", "Sigma2Draws"])
        model_type = "diffuse"
        if "ModelType" in opts:
            mt = text_of(opts["ModelType"])
            if mt is None:
                err(name, "ModelType رشته باشد")
            model_type = mt.strip().lower()
        if model_type in ("custom", "empirical"):
            err(name, f"ModelType '{model_type}' در این گام "
                "ساخته نشده است (ماندهٔ برچسب‌خوردهٔ D3)")
        if model_type not in ("diffuse", "conjugate",
                              "semiconjugate", "lasso",
                              "mixconjugate",
                              "mixsemiconjugate"):
            err(name, "ModelType مستند نیست")
        return blm_object(p, model_type, opts, name)

    def blm_direct(model_type):
        # conjugateblm/lassoblm are documented classes
        # returned by bayeslm; a direct constructor call is
        # not documented syntax and is labelled as such.
        def fn(it, a):
            name = model_type + "blm" \
                if model_type != "lasso" else "lassoblm"
            if not a:
                err(name, f"Mdl = {name}(NumPredictors) "
                    "می‌خواهد (صورت مستقیم نامستند؛ راه "
                    "مستند bayeslm است)")
            p = pos_int(a[0], name, "NumPredictors", lo=0)
            opts = nv_pairs(name, a[1:],
                            ["Intercept", "VarNames", "Mu",
                             "V", "A", "B", "Lambda"])
            return blm_object(p, model_type, opts, name)
        return fn

    def blm_design(mdl, X, name):
        d = mdl.data[0][0]
        intercept = bool(d["Intercept"][0, 0])
        p = int(d["NumPredictors"][0, 0])
        if X.shape[1] != p:
            err(name, "X به شمار پیش‌بین‌ها ستون داشته باشد")
        if intercept:
            return np.column_stack([np.ones(len(X)), X])
        return X

    def blm_estimate(it, mdl, a):
        # analytic posterior for conjugate and diffuse
        # priors (normal-inverse-gamma); diffuse is the
        # Jeffreys-prior limit and returns conjugateblm,
        # as documented
        name = "estimate"
        if len(a) < 3:
            err(name, "estimate(PriorMdl,X,y) می‌خواهد")
        X = matrix_of(a[1], name, "X")
        y = series_of(a[2], name, "y")
        if X.shape[0] != len(y):
            err(name, "X و y هم‌سطر باشند")
        d = mdl.data[0][0]
        Z = blm_design(mdl, X, name)
        n, k = Z.shape
        if object_class(mdl) == "diffuseblm":
            mu0 = np.zeros(k)
            V0inv = np.zeros((k, k))
            A0, B0 = 0.0, 0.0
            # Jeffreys: posterior A=(n-k)/2 form via the
            # conjugate update with A0=B0=0 and flat beta
            Vn_inv = Z.T @ Z
            Vn = np.linalg.inv(Vn_inv)
            mun = Vn @ (Z.T @ y)
            An = (n - k) / 2.0
            Bn = 0.5 * float((y - Z @ mun) @ (y - Z @ mun))
        else:
            mu0 = np.asarray(d["Mu"], dtype=float).ravel()
            V0 = np.asarray(d["V"], dtype=float)
            A0 = float(d["A"][0, 0])
            B0 = float(d["B"][0, 0])
            V0inv = np.linalg.inv(V0)
            Vn = np.linalg.inv(V0inv + Z.T @ Z)
            mun = Vn @ (V0inv @ mu0 + Z.T @ y)
            An = A0 + n / 2.0
            Bn = B0 + 0.5 * float(
                y @ y + mu0 @ V0inv @ mu0
                - mun @ np.linalg.inv(Vn) @ mun)
        est = copy.deepcopy(mdl)
        ed = est.data[0][0]
        ed["Mu"] = mun.reshape(-1, 1)
        ed["V"] = Vn
        ed["A"] = num(An)
        ed["B"] = num(Bn)
        ed["Type"] = "conjugateblm"
        fields = ["NumPredictors", "Intercept", "VarNames",
                  "Mu", "V", "A", "B", "Type"]
        return StructArray(fields, [[ed]])

    def blm_forecast(it, mdl, a):
        name = "forecast"
        if len(a) < 2:
            err(name, "forecast(Mdl,XF) می‌خواهد")
        XF = matrix_of(a[1], name, "XF")
        d = mdl.data[0][0]
        Z = blm_design(mdl, XF, name)
        if object_class(mdl) == "diffuseblm":
            err(name, "forecast از پیشین diffuse بی‌نهایت "
                "واریانس دارد؛ نخست estimate")
        if "Mu" not in d:
            err(name, "forecast برای این کلاس در این گام "
                "ساخته نشده است (ماندهٔ برچسب‌خوردهٔ D3)")
        mu = np.asarray(d["Mu"], dtype=float).ravel()
        V = np.asarray(d["V"], dtype=float)
        A = float(d["A"][0, 0])
        B = float(d["B"][0, 0])
        yf = (Z @ mu).reshape(-1, 1)
        # predictive variance of the normal-inverse-gamma:
        # (B/A)(1 + z'Vz) for conjugate; labelled for
        # semiconjugate (same form, approximation)
        var = (B / A) * (1.0 + np.sum((Z @ V) * Z, axis=1))
        return multi_out(it, [yf, var.reshape(-1, 1)])

    # ---------- registration ----------
    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    def override(name, fn):
        _mr.BUILTINS[name] = fn
        _mr.BUILTIN_ARITY[name] = ORIG_ARITY[name]

    override("class", class525)
    override("isa", isa525)
    override("isobject", isobject525)
    override("fieldnames", fieldnames525)
    override("pptest", pptest525)
    override("vratiotest", vratiotest525)
    override("hfilter", hfilter525)
    override("simulate", simulate525)
    override("forecast", forecast525)
    # gjr simulate returns [V,Y] and regARIMA forecast
    # [Y,YMSE,U]; widen the output arity of the dispatchers
    _mr.BUILTIN_ARITY["simulate"] = (-1, 2)
    _mr.BUILTIN_ARITY["forecast"] = (-1, 3)

    reg("estimate", estimate525,
        "EstMdl = estimate(Mdl,Y)\nبرازش مدل gjr یا "
        "regARIMA با بیشینهٔ درست‌نمایی روی پارامترهای NaN، "
        "یا پسین تحلیلی bayeslm مزدوج و diffuse با "
        "estimate(PriorMdl,X,y).\n"
        "مثال: m = estimate(gjr(1,1),sin((1:200)')/5); "
        "m.Constant", (-1, 4))
    reg("infer", infer525,
        "[V,E,logL] = infer(Mdl,Y)\nواریانس شرطی و "
        "نوآوری‌های gjr؛ برای regARIMA خروجی [E,U,V,logL] "
        "است.\n"
        "مثال: m = gjr(Constant=0.001,GARCH=0.5,ARCH=0.2,"
        "Leverage=0.2); v = infer(m,sin((1:50)')/10)",
        (-1, 4))
    reg("egcitest", egcitest_fn,
        "[h,pValue,stat,cValue,reg1,reg2] = egcitest(Y)\n"
        "آزمون هم‌انباشتگی انگل-گرنجر؛ پیش‌فرض CReg='c' و "
        "RReg='pp' و Test='t1' و Lags=0 و Alpha=0.05؛ "
        "جدول بحرانی مک‌کینون این گام دو متغیر با ثابت "
        "است و صورت‌های دیگر خطای صریح می‌گیرند. ورودی "
        "جدول StatTbl نه‌ستونی می‌دهد.\n"
        "مثال: t = (1:200)'; x = cumsum(sin(t)/10); "
        "[h,p] = egcitest([x x + sin(3*t)/20])", (-1, 6))
    reg("jcitest", jcitest_fn,
        "h = jcitest(Y)\nآزمون هم‌انباشتگی یوهانسن؛ "
        "پیش‌فرض Model='H1' و Test='trace' و Lags=0 و "
        "Alpha=0.05؛ h جدول تصمیم‌های رتبه‌ای و خروجی‌های "
        "بعدی pValue و stat و cValue و mles است. فرم‌های "
        "دیگر خطای صریح می‌گیرند.\n"
        "مثال: t = (1:200)'; x = cumsum(sin(t)/10); "
        "h = jcitest([x x + sin(3*t)/20])", (-1, 5))
    reg("ssm", ssm_fn("ssm"),
        "Mdl = ssm(A,B,C) یا ssm(A,B,C,D)\nمدل فضای حالت "
        "گاوسی خطی استاندارد با Mean0 و Cov0 و StateType؛ "
        "تبدیل از dssm واریانس‌های Inf را 1e7 می‌کند.\n"
        "مثال: m = ssm(0.5,0.2,2,0.01); m.A", (-1, 1))
    reg("dssm", ssm_fn("dssm"),
        "Mdl = dssm(A,B,C,D)\nمدل فضای حالت با توزیع "
        "آغازین diffuse (StateType=2 و Cov0 برابر Inf).\n"
        "مثال: m = dssm(1,0.2,1,0.1); m.StateType",
        (-1, 1))
    reg("bayeslm", bayeslm_fn,
        "PriorMdl = bayeslm(NumPredictors)\nمدل رگرسیون "
        "خطی بیزی؛ پیش‌فرض diffuse و Intercept=1؛ "
        "ModelTypeهای conjugate و semiconjugate و lasso "
        "و mixها مستندند و A=3 و B=1 پیش‌فرض است.\n"
        "مثال: m = bayeslm(3); m.NumPredictors", (-1, 1))
    reg("conjugateblm", blm_direct("conjugate"),
        "Mdl = conjugateblm(NumPredictors)\nکلاس پیشین "
        "مزدوج نرمال-وارون‌گاما؛ راه مستند ساخت "
        "bayeslm(p,ModelType='conjugate') است و صورت "
        "مستقیم برچسب‌خورده است.\n"
        "مثال: m = conjugateblm(3); m.A", (-1, 1))
    reg("lassoblm", blm_direct("lasso"),
        "Mdl = lassoblm(NumPredictors)\nکلاس پیشین لاسوی "
        "بیزی با Lambda پیش‌فرض 0.01 برای ثابت و 1 برای "
        "بقیه؛ راه مستند ساخت "
        "bayeslm(p,ModelType='lasso') است.\n"
        "مثال: m = lassoblm(3); m.Lambda", (-1, 1))
    reg("cffilter", cffilter_fn,
        "[Trend,Cyclical] = cffilter(Y)\nفیلتر "
        "کریستیانو-فیتزجرالد؛ پیش‌فرض LowerCutoff=6 و "
        "UpperCutoff=32 و نامتقارن و LagLength=12 برای "
        "صورت متقارن؛ ورودی جدول با DataVariables.\n"
        "مثال: y = (1:100)' + 5*sin((1:100)'/4); "
        "[tr,cy] = cffilter(y); s = tr(50) + cy(50)",
        (-1, 2))

    return S
