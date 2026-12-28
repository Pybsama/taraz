"""گام ۵۲۲ — ماندهٔ Econometrics Toolbox (لاین ۲).

خانوادهٔ نخست نامزد، ماندهٔ Econometrics، غایب بود: جست‌وجوی
واژه‌ای gjr و regARIMA و pptest و vratiotest و hfilter در
PHASES-fa.md و همهٔ fuzz*.md و compat*.md تهی بود و هیچ‌یک
builtin نبود (arima و garch و egarch و adftest و kpsstest و
lbqtest و archtest و hpfilter و bkfilter از پیش بودند). پنج
نام مستند غایب ساخته شد. قرارداد و پیش‌فرض هر نام پیش از
ساخت از صفحه‌های رسمی MathWorks خوانده شد: gjr(P,Q) با
Offset=0 و Constant و GARCH و ARCH و Leverage برابر NaN؛
regARIMA(p,D,q) با Intercept و Variance برابر NaN و Beta
تهی و P=p+D؛ pptest با Model='AR' و Test='t1' و Lags=0 و
Alpha=0.05 و p در [0.001,0.999] و جدول بحرانی همان
adftest؛ vratiotest با Period=2 و IID=false و Alpha=0.05 و
cValue=1.96 و ratio خروجی پنجم؛ hfilter با LeadLength=
LagLength=4 و هفت NaN آغازین. شاهد فازینگ بذردار در
test_fuzz522.py و گزارش fuzz522-fa.md است. اشیا struct با
فیلد نشانگر Type‌اند و هیچ نام موجودی override نمی‌شود؛
ثبت با glob خودکار ext_*.py است و mr.py دست نخورده است.
"""


def register(H):
    import math
    from statistics import NormalDist

    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "مالی و اقتصادسنجی"
    ND = NormalDist()

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def num(x):
        return np.array([[float(x)]])

    def real_scalar(v, name, what, allow_nan=False):
        arr = as_array(v)
        if isinstance(arr, np.ndarray) and arr.size == 1 \
                and not (np.iscomplexobj(arr)
                         and np.imag(arr.ravel()[0]) != 0):
            x = float(np.real(arr.ravel()[0]))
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
                err(name, "نام ویژگی رشته باشد")
            match = next((f for f in allowed
                          if f.lower() == key.strip().lower()),
                         None)
            if match is None:
                err(name, f"ویژگی '{key}' مستند نیست؛ "
                    f"ویژگی‌ها: {', '.join(allowed)}")
            out[match] = args[i + 1]
        return out

    def cell_of(vals):
        return CellArray([[num(v) for v in vals]])

    def coeff_cell(v, name, what):
        if isinstance(v, CellArray):
            vals = []
            for row in v.data:
                for item in row:
                    vals.append(real_scalar(
                        item, name, what, allow_nan=True))
            return vals
        arr = as_array(v)
        if isinstance(arr, np.ndarray) and arr.size >= 1 \
                and min(arr.shape) == 1 \
                and not (np.iscomplexobj(arr)
                         and np.any(arr.imag != 0)):
            return [float(x) for x in
                    np.real(arr).ravel()]
        err(name, f"{what} اسکالر یا سلول ضرایب باشد")

    def lags_of(v, name, what):
        arr = as_array(v)
        if not isinstance(arr, np.ndarray) or arr.size == 0 \
                or min(arr.shape) != 1:
            err(name, f"{what} بردار وقفه‌های مثبت باشد")
        lags = []
        for x in np.real(arr).ravel():
            if float(x) != int(x) or x < 1:
                err(name, f"{what} وقفه‌های صحیح مثبت باشد")
            lags.append(int(x))
        if len(set(lags)) != len(lags):
            err(name, f"{what} وقفهٔ تکراری نداشته باشد")
        return lags

    def distribution(v, name):
        t = text_of(v)
        if t is not None:
            key = t.strip().lower()
            if key in ("gaussian", "normal"):
                return StructArray(["Name"],
                                   [[{"Name": "Gaussian"}]])
            if key == "t":
                return StructArray(
                    ["Name", "DoF"],
                    [[{"Name": "t", "DoF": num(float("nan"))}]])
            err(name, "Distribution برابر 'Gaussian' یا 't' "
                "باشد")
        if isinstance(v, StructArray) and v.size == 1:
            row = v.data[0][0]
            nm = text_of(row.get("Name"))
            if nm is not None and nm.strip().lower() == "t":
                dof = real_scalar(row.get("DoF"), name, "DoF",
                                  allow_nan=True)
                if not math.isnan(dof) and dof <= 2:
                    err(name, "DoF بزرگ‌تر از 2 باشد")
                return StructArray(
                    ["Name", "DoF"],
                    [[{"Name": "t", "DoF": num(dof)}]])
            if nm is not None and \
                    nm.strip().lower() in ("gaussian", "normal"):
                return StructArray(["Name"],
                                   [[{"Name": "Gaussian"}]])
        err(name, "Distribution رشته یا struct نام باشد")

    def dist_name(dist):
        return dist.data[0][0]["Name"]

    def make(kind, fields):
        fields = dict(fields)
        fields["Type"] = kind
        return StructArray(list(fields), [[fields]])

    # ---------- gjr ----------
    def gjr(it, a):
        name = "gjr"
        allowed = ["Constant", "GARCH", "ARCH", "Leverage",
                   "GARCHLags", "ARCHLags", "LeverageLags",
                   "Offset", "Distribution"]
        if len(a) == 2 and text_of(a[0]) is None \
                and text_of(a[1]) is None:
            p = pos_int(a[0], name, "P")
            q = pos_int(a[1], name, "Q")
            opts = {}
            glags = list(range(1, p + 1))
            alags = list(range(1, q + 1))
            llags = list(range(1, q + 1))
        elif len(a) % 2 == 0:
            opts = nv_pairs(name, a, allowed)
            glags = lags_of(opts["GARCHLags"], name,
                            "GARCHLags") \
                if "GARCHLags" in opts else [1]
            alags = lags_of(opts["ARCHLags"], name, "ARCHLags") \
                if "ARCHLags" in opts else [1]
            llags = lags_of(opts["LeverageLags"], name,
                            "LeverageLags") \
                if "LeverageLags" in opts else list(alags)
            p, q = max(glags), max(alags + llags)
        else:
            err(name, "gjr(P,Q) یا gjr(Name=Value,...) "
                "می‌خواهد")
        coeffs = {}
        for field, lags in (("GARCH", glags), ("ARCH", alags),
                            ("Leverage", llags)):
            if field in opts:
                vals = coeff_cell(opts[field], name, field)
                if len(vals) != len(lags):
                    err(name, f"{field} به شمار وقفه‌هایش "
                        f"ضریب می‌خواهد")
            else:
                vals = [float("nan")] * len(lags)
            coeffs[field] = vals
        constant = real_scalar(opts["Constant"], name,
                               "Constant", allow_nan=True) \
            if "Constant" in opts else float("nan")
        offset = real_scalar(opts["Offset"], name, "Offset",
                             allow_nan=True) \
            if "Offset" in opts else 0.0
        dist = distribution(opts["Distribution"], name) \
            if "Distribution" in opts else distribution(
                "Gaussian", name)
        desc = (f"GJR({p},{q}) Conditional Variance Model "
                f"({dist_name(dist)} Distribution)")
        return make(name, {
            "Description": desc, "Distribution": dist,
            "P": num(p), "Q": num(q), "Constant": num(constant),
            "GARCH": cell_of(coeffs["GARCH"]),
            "ARCH": cell_of(coeffs["ARCH"]),
            "Leverage": cell_of(coeffs["Leverage"]),
            "Offset": num(offset)})

    # ---------- regARIMA ----------
    def regarima(it, a):
        name = "regARIMA"
        allowed = ["Intercept", "Beta", "AR", "SAR", "MA",
                   "SMA", "ARLags", "SARLags", "MALags",
                   "SMALags", "Variance", "Distribution", "D",
                   "Seasonality"]
        d_int = 0
        if len(a) == 3 and all(text_of(x) is None for x in a):
            p = pos_int(a[0], name, "p")
            d_int = pos_int(a[1], name, "D")
            q = pos_int(a[2], name, "q")
            opts = {}
            arlags = list(range(1, p + 1))
            malags = list(range(1, q + 1))
        elif len(a) % 2 == 0:
            opts = nv_pairs(name, a, allowed)
            if "D" in opts:
                d_int = pos_int(opts["D"], name, "D")
            arlags = lags_of(opts["ARLags"], name, "ARLags") \
                if "ARLags" in opts else None
            malags = lags_of(opts["MALags"], name, "MALags") \
                if "MALags" in opts else None
        else:
            err(name, "regARIMA(p,D,q) یا "
                "regARIMA(Name=Value,...) می‌خواهد")
        polys = {}
        for field, lags in (("AR", arlags), ("MA", malags),
                            ("SAR", None), ("SMA", None)):
            lag_key = field + "Lags"
            if lags is None and lag_key in opts:
                lags = lags_of(opts[lag_key], name, lag_key)
            if field in opts:
                vals = coeff_cell(opts[field], name, field)
                if lags is None:
                    lags = list(range(1, len(vals) + 1))
                elif len(vals) != len(lags):
                    err(name, f"{field} به شمار وقفه‌هایش "
                        f"ضریب می‌خواهد")
            elif lags:
                vals = [float("nan")] * len(lags)
            else:
                vals, lags = [], []
            polys[field] = (vals, lags)
        intercept = real_scalar(opts["Intercept"], name,
                                "Intercept", allow_nan=True) \
            if "Intercept" in opts else float("nan")
        variance = real_scalar(opts["Variance"], name,
                               "Variance", allow_nan=True) \
            if "Variance" in opts else float("nan")
        if not math.isnan(variance) and variance <= 0:
            err(name, "Variance مثبت باشد")
        if "Beta" in opts:
            beta = np.array(
                [coeff_cell(opts["Beta"], name, "Beta")],
                dtype=float)
        else:
            beta = np.empty((1, 0))
        dist = distribution(opts["Distribution"], name) \
            if "Distribution" in opts else distribution(
                "Gaussian", name)
        ar_max = max(polys["AR"][1], default=0)
        ma_max = max(polys["MA"][1], default=0)
        desc = (f"ARIMA({ar_max},{d_int},{ma_max}) Error "
                f"Model ({dist_name(dist)} Distribution)")
        fields = {
            "Description": desc, "Distribution": dist,
            "Intercept": num(intercept), "Beta": beta,
            "P": num(ar_max + d_int), "D": num(d_int),
            "Q": num(ma_max),
            "AR": cell_of(polys["AR"][0]),
            "SAR": cell_of(polys["SAR"][0]),
            "MA": cell_of(polys["MA"][0]),
            "SMA": cell_of(polys["SMA"][0]),
            "Variance": num(variance)}
        return make(name, fields)

    # ---------- shared series / OLS ----------
    def series(name, v):
        if text_of(v) is not None:
            err(name, "سری بردار عددی باشد، نه رشته")
        arr = as_array(v)
        if not isinstance(arr, np.ndarray) or arr.ndim != 2 \
                or arr.size == 0 or min(arr.shape) != 1:
            err(name, "سری بردار ناتهی باشد")
        if np.iscomplexobj(arr):
            if np.any(arr.imag != 0):
                err(name, "سری حقیقی باشد")
            arr = arr.real
        y = arr.ravel().astype(float)
        y = y[~np.isnan(y)]  # documented: NaNs removed
        if not np.all(np.isfinite(y)):
            err(name, "سری متناهی باشد")
        return y

    def ols(X, dep):
        beta, *_ = np.linalg.lstsq(X, dep, rcond=None)
        resid = dep - X @ beta
        dof = max(len(dep) - X.shape[1], 1)
        s2 = float(resid @ resid) / dof
        try:
            cov = s2 * np.linalg.inv(X.T @ X)
        except np.linalg.LinAlgError:
            cov = s2 * np.linalg.pinv(X.T @ X)
        se = np.sqrt(np.maximum(np.diag(cov), 0.0))
        return beta, resid, cov, se, s2

    # MacKinnon response surface, identical tables to adftest
    # (documented for pptest); quantiles 1/2.5/5/10 percent.
    CV = {
        "AR": [(-2.56574, -2.2358, -3.627),
               (-2.23580, -1.4389, -2.809),
               (-1.93931, -0.3984, 0.0),
               (-1.61560, -0.1817, 0.0)],
        "ARD": [(-3.43035, -6.5393, -16.786),
                (-3.12112, -4.3644, -11.234),
                (-2.86154, -2.8903, -4.234),
                (-2.56677, -1.5384, -2.809)],
        "TS": [(-3.95877, -9.0531, -28.428),
               (-3.66868, -6.4909, -18.512),
               (-3.41049, -4.3904, -9.036),
               (-3.12705, -2.5856, -3.925)],
    }
    QUANT = np.array([0.01, 0.025, 0.05, 0.10])

    def crit_at(model, n, alpha):
        crits = np.array([p0 + p1 / n + p2 / n ** 2
                          for p0, p1, p2 in CV[model]])
        logit_q = np.log(QUANT / (1 - QUANT))
        la = math.log(alpha / (1 - alpha))
        if la <= logit_q[0]:
            slope = (crits[1] - crits[0]) / \
                (logit_q[1] - logit_q[0])
            return float(crits[0] + slope * (la - logit_q[0]))
        if la >= logit_q[-1]:
            slope = (crits[-1] - crits[-2]) / \
                (logit_q[-1] - logit_q[-2])
            return float(crits[-1]
                         + slope * (la - logit_q[-1]))
        return float(np.interp(la, logit_q, crits))

    def pvalue_pp(model, n, stat):
        crits = np.array([p0 + p1 / n + p2 / n ** 2
                          for p0, p1, p2 in CV[model]])
        logit_q = np.log(QUANT / (1 - QUANT))
        if stat <= crits[0]:
            slope = (logit_q[1] - logit_q[0]) / \
                (crits[1] - crits[0])
            logit = logit_q[0] + slope * (stat - crits[0])
        elif stat >= crits[-1]:
            slope = (logit_q[-1] - logit_q[-2]) / \
                (crits[-1] - crits[-2])
            logit = logit_q[-1] + slope * (stat - crits[-1])
        else:
            logit = float(np.interp(stat, crits, logit_q))
        p = 1.0 / (1.0 + math.exp(-max(min(logit, 30.0),
                                       -30.0)))
        return min(max(p, 0.001), 0.999)  # documented clip

    def vec_opt(v, name, what):
        arr = as_array(v)
        if isinstance(arr, np.ndarray) and arr.size >= 1 \
                and min(arr.shape) == 1:
            return [float(x) for x in np.real(arr).ravel()]
        err(name, f"{what} اسکالر یا بردار باشد")

    # ---------- pptest ----------
    def pptest(it, a):
        name = "pptest"
        if not a:
            err(name, "[h,pValue,stat,cValue,reg] = pptest(y) "
                "می‌خواهد")
        y = series(name, a[0])
        if len(y) < 10:
            err(name, "دست‌کم 10 مشاهده لازم است")
        if y.std() == 0:
            err(name, "سری ثابت است؛ ریشهٔ واحد معنا ندارد")
        opts = nv_pairs(name, a[1:],
                        ["Model", "Test", "Lags", "Alpha"])
        model = "AR"
        if "Model" in opts:
            mv = text_of(opts["Model"])
            if mv is None or mv.strip().upper() not in CV:
                err(name, "Model یکی از 'AR' و 'ARD' و 'TS' "
                    "باشد")
            model = mv.strip().upper()
        test = "t1"
        if "Test" in opts:
            tv = text_of(opts["Test"])
            if tv is None or tv.strip().lower() not in \
                    ("t1", "t2"):
                err(name, "Test برابر 't1' یا 't2' باشد")
            test = tv.strip().lower()
        lags_list = [0]
        if "Lags" in opts:
            lags_list = []
            for x in vec_opt(opts["Lags"], name, "Lags"):
                if x != int(x) or x < 0:
                    err(name, "Lags صحیح نامنفی باشد")
                lags_list.append(int(x))
        alphas = [0.05]
        if "Alpha" in opts:
            alphas = vec_opt(opts["Alpha"], name, "Alpha")
            if any(not 0 < x < 1 for x in alphas):
                err(name, "Alpha میان 0 و 1 باشد")
        ntests = max(len(lags_list), len(alphas))
        if len(lags_list) == 1:
            lags_list *= ntests
        if len(alphas) == 1:
            alphas *= ntests
        if len(lags_list) != len(alphas):
            err(name, "بردارهای گزینه هم‌طول باشند")
        dep = y[1:]
        n = len(dep)
        cols, names = [], []
        if model in ("ARD", "TS"):
            cols.append(np.ones(n))
            names.append("c")
        if model == "TS":
            cols.append(np.arange(2, len(y) + 1, dtype=float))
            names.append("d")
        cols.append(y[:-1])
        names.append("a")
        X = np.column_stack(cols)
        beta, resid, cov, se, s2 = ols(X, dep)
        phi, se_phi = float(beta[-1]), float(se[-1])
        if se_phi <= 0 or not math.isfinite(phi):
            err(name, "رگرسیون تکین است")
        gamma = [float(resid[k:] @ resid[:n - k]) / n
                 for k in range(max(lags_list) + 1)]
        hs, ps, stats, cvs, regs = [], [], [], [], []
        for lags, alpha in zip(lags_list, alphas):
            if lags >= n:
                err(name, "Lags از طول سری کوچک‌تر باشد")
            nw = gamma[0] + 2.0 * sum(
                (1 - j / (lags + 1)) * gamma[j]
                for j in range(1, lags + 1))
            if nw <= 0:
                err(name, "برآورد نیوی-وست مثبت نیست")
            if test == "t1":
                stat = math.sqrt(gamma[0] / nw) \
                    * (phi - 1) / se_phi \
                    - 0.5 * (nw - gamma[0]) / math.sqrt(nw) \
                    * n * se_phi / math.sqrt(s2)
            else:
                stat = n * (phi - 1) - 0.5 * n ** 2 \
                    * se_phi ** 2 / s2 * (nw - gamma[0])
            p = pvalue_pp(model, n, stat)
            cv = crit_at(model, n, alpha)
            hs.append(p < alpha)
            ps.append(p)
            stats.append(stat)
            cvs.append(cv)
            regs.append((lags, nw))
        reg_rows = []
        for lags, nw in regs:
            k = X.shape[1]
            sse = float(resid @ resid)
            sst = float(((dep - dep.mean()) ** 2).sum())
            ssr = sst - sse
            mse = sse / max(n - k, 1)
            ll = -0.5 * n * (math.log(2 * math.pi * sse / n)
                             + 1)
            tstat = beta / np.where(se > 0, se, np.nan)
            tp = [2 * (1 - ND.cdf(abs(float(t))))
                  if math.isfinite(t) else float("nan")
                  for t in tstat]
            dw = float((np.diff(resid) ** 2).sum() / sse) \
                if sse > 0 else float("nan")
            reg_rows.append({
                "num": num(len(y)), "size": num(n),
                "names": CellArray([[nm] for nm in names]),
                "coeff": beta.reshape(-1, 1),
                "se": se.reshape(-1, 1), "Cov": cov,
                "tStats": StructArray(
                    ["tStat", "pVal"],
                    [[{"tStat": tstat.reshape(-1, 1),
                       "pVal": np.array(tp).reshape(-1, 1)}]]),
                "FStat": StructArray(
                    ["FStat", "pVal"],
                    [[{"FStat": num(float("nan")),
                       "pVal": num(float("nan"))}]]),
                "yMu": num(dep.mean()),
                "ySigma": num(dep.std(ddof=1)),
                "yHat": (X @ beta).reshape(-1, 1),
                "res": resid.reshape(-1, 1),
                "autoCov": np.array(
                    gamma[:lags + 1]).reshape(-1, 1),
                "NWEst": num(nw), "DWStat": num(dw),
                "SSR": num(ssr), "SSE": num(sse),
                "SST": num(sst), "MSE": num(mse),
                "RMSE": num(math.sqrt(mse)),
                "RSq": num(1 - sse / sst if sst > 0
                           else float("nan")),
                "aRSq": num(1 - (sse / max(n - k, 1))
                            / (sst / max(n - 1, 1))
                            if sst > 0 else float("nan")),
                "LL": num(ll),
                "AIC": num(-2 * ll + 2 * k),
                "BIC": num(-2 * ll + k * math.log(n)),
                "HQC": num(-2 * ll
                           + 2 * k * math.log(math.log(n)))})
        fields = list(reg_rows[0])
        reg = StructArray(fields, [[r] for r in reg_rows])
        return multi_out(it, [
            np.array([hs], dtype=bool), np.array([ps]),
            np.array([stats]), np.array([cvs]), reg])

    # ---------- vratiotest ----------
    def vratiotest(it, a):
        name = "vratiotest"
        if not a:
            err(name, "[h,pValue,stat,cValue,ratio] = "
                "vratiotest(y) می‌خواهد")
        y = series(name, a[0])
        opts = nv_pairs(name, a[1:],
                        ["Period", "IID", "Alpha"])
        periods = [2]
        if "Period" in opts:
            periods = []
            for x in vec_opt(opts["Period"], name, "Period"):
                if x != int(x) or x <= 1:
                    err(name, "Period صحیح بزرگ‌تر از 1 باشد")
                periods.append(int(x))
        iids = [False]
        if "IID" in opts:
            iids = [bool(x) for x in
                    vec_opt(opts["IID"], name, "IID")]
        alphas = [0.05]
        if "Alpha" in opts:
            alphas = vec_opt(opts["Alpha"], name, "Alpha")
            if any(not 0 < x < 1 for x in alphas):
                err(name, "Alpha میان 0 و 1 باشد")
        ntests = max(len(periods), len(iids), len(alphas))
        for lst in (periods, iids, alphas):
            if len(lst) == 1:
                lst *= ntests
        if not (len(periods) == len(iids) == len(alphas)):
            err(name, "بردارهای گزینه هم‌طول باشند")
        hs, ps, stats, cvs, ratios = [], [], [], [], []
        for q, iid, alpha in zip(periods, iids, alphas):
            if q >= (len(y)) / 2:
                err(name, "Period کوچک‌تر از T/2 باشد")
            nq = (len(y) - 1) // q
            m = nq * q  # returns used; tail discarded (doc)
            yy = y[:m + 1]
            mu = (yy[-1] - yy[0]) / m
            r = np.diff(yy)
            ss = float(((r - mu) ** 2).sum())
            if ss <= 0:
                err(name, "بازده‌ها ثابت‌اند؛ نسبت واریانس "
                    "معنا ندارد")
            var_a = ss / (m - 1)
            horizon = yy[q:] - yy[:-q] - q * mu
            m_adj = q * (nq - q + 1) * (1 - q / m)
            var_c = float((horizon ** 2).sum()) / (q * m_adj)
            ratio = var_c / var_a
            if iid:
                phi_q = 2 * (2 * q - 1) * (q - 1) / (3 * q * m)
                z = (ratio - 1) / math.sqrt(phi_q)
            else:
                rc = r - mu
                theta = 0.0
                for j in range(1, q):
                    delta = float(((rc[j:] ** 2)
                                   * (rc[:-j] ** 2)).sum()) \
                        / ss ** 2
                    theta += (2 * (q - j) / q) ** 2 * delta
                if theta <= 0:
                    err(name, "واریانس مقاوم مثبت نیست")
                z = (ratio - 1) / math.sqrt(theta)
            p = math.erfc(abs(z) / math.sqrt(2))
            cv = ND.inv_cdf(1 - alpha / 2)
            hs.append(abs(z) > cv)
            ps.append(p)
            stats.append(z)
            cvs.append(cv)
            ratios.append(ratio)
        return multi_out(it, [
            np.array([hs], dtype=bool), np.array([ps]),
            np.array([stats]), np.array([cvs]),
            np.array([ratios])])

    # ---------- hfilter ----------
    def hfilter(it, a):
        name = "hfilter"
        if not a:
            err(name, "[Trend,Cyclical] = hfilter(Y) "
                "می‌خواهد")
        if text_of(a[0]) is not None:
            err(name, "Y ماتریس عددی باشد، نه رشته")
        arr = as_array(a[0])
        if not isinstance(arr, np.ndarray) or arr.ndim != 2 \
                or arr.size == 0:
            err(name, "Y ماتریس ناتهی باشد")
        if np.iscomplexobj(arr):
            if np.any(arr.imag != 0):
                err(name, "Y حقیقی باشد")
            arr = arr.real
        Y = arr.astype(float)
        if not np.all(np.isfinite(Y)):
            err(name, "Y متناهی باشد")
        opts = nv_pairs(name, a[1:],
                        ["LeadLength", "LagLength"])
        lead = pos_int(opts["LeadLength"], name, "LeadLength",
                       lo=1) if "LeadLength" in opts else 4
        lag = pos_int(opts["LagLength"], name, "LagLength",
                      lo=1) if "LagLength" in opts else 4
        T = Y.shape[0]
        start = lead + lag - 1
        if T <= start + lag:
            err(name, "سری برای LeadLength و LagLength "
                "کوتاه است")
        trend = np.full_like(Y, np.nan)
        for col in range(Y.shape[1]):
            y = Y[:, col]
            rows = T - start
            X = np.column_stack(
                [np.ones(rows)] + [
                    y[start - lead - j:T - lead - j]
                    for j in range(lag)])
            beta, *_ = np.linalg.lstsq(X, y[start:],
                                       rcond=None)
            trend[start:, col] = X @ beta
        return multi_out(it, [trend, Y - trend])

    S = {}

    def add(name, fn, help_text, arity):
        S[name] = (fn, help_text, arity, cat)

    add("gjr", gjr,
        "Mdl = gjr(P,Q)\nمدل GJR واریانس شرطی؛ پیش‌فرض "
        "Offset=0 و Constant و GARCH و ARCH و Leverage برابر "
        "NaN و توزیع Gaussian؛ صورت نام-مقدار با GARCHLags و "
        "ARCHLags و LeverageLags و Distribution='t' نیز "
        "مستند است.\n"
        "مثال: Mdl = gjr(1,1); o = Mdl.Offset", (-1, 1))
    add("regARIMA", regarima,
        "Mdl = regARIMA(p,D,q)\nرگرسیون با خطای ARIMA؛ "
        "پیش‌فرض Intercept و Variance برابر NaN و Beta تهی "
        "و P=p+D؛ صورت نام-مقدار با AR و MA سلولی و Beta و "
        "Variance مستند است.\n"
        "مثال: Mdl = regARIMA(2,0,1); p = Mdl.P", (-1, 1))
    add("pptest", pptest,
        "[h,pValue,stat,cValue,reg] = pptest(y)\nآزمون "
        "ریشهٔ واحد فیلیپس-پرون؛ پیش‌فرض Model='AR' و "
        "Test='t1' و Lags=0 و Alpha=0.05؛ Modelهای 'ARD' و "
        "'TS' و Test='t2' مستندند و p در [0.001,0.999] "
        "بریده می‌شود.\n"
        "مثال: t = (1:200)'; [h,p] = pptest(sin(t/3) + "
        "0.2*cos(91*t))", (-1, 5))
    add("vratiotest", vratiotest,
        "[h,pValue,stat,cValue,ratio] = vratiotest(y)\n"
        "آزمون نسبت واریانس گام تصادفی لو-مک‌کینلی؛ پیش‌فرض "
        "Period=2 و IID=false و Alpha=0.05 و cValue=1.96؛ "
        "دنبالهٔ مازاد بر مضرب Period کنار گذاشته می‌شود.\n"
        "مثال: y = cumsum(sin((1:200)')/10); "
        "[h,p,s,c,r] = vratiotest(y)", (-1, 5))
    add("hfilter", hfilter,
        "[Trend,Cyclical] = hfilter(Y)\nفیلتر همیلتون؛ "
        "پیش‌فرض LeadLength=LagLength=4 و هفت مقدار آغازین "
        "NaN و Trend+Cyclical برابر Y است.\n"
        "مثال: y = (1:60)' + 5*sin((1:60)'/4); "
        "[tr,cy] = hfilter(y); s = tr(8) + cy(8)", (-1, 2))
    return S
