"""گام ۵۹۴ — هستهٔ محاسباتی Risk Management Toolbox (لاین ۲).

در آغاز این لاین ۴٬۷۱۴ builtin بود و هر سی‌وچهار نام این گام
غایب بودند. این گام می‌سازد: valueAtRisk و expectedShortfall
و asrf و concentrationIndices و transprob و transprobbytotals
و transprobgrouptotals و transprobprep و cdsbootstrap و
cdsprice و cdsspread و cdsrpv01 و creditDefaultCopula و
creditMigrationCopula و portfolioRisk و riskContribution و
confidenceBands و varbacktest و esbacktest و esbacktestbysim
و esbacktestbyde و developmentTriangle و chainLadder و
expectedClaims و bornhuetterFerguson و capeCod و linkRatios
و linkRatioAverages و cdfSummary و ultimateClaims و
unpaidClaims و ibnr و fullTriangle و portfolioECL.

قراردادها از صفحه‌های رسمی MathWorks خوانده شد: VaR و ES از
R2025a با توزیع normal و t و empirical و سطح در (0,1) و
خروجی زیان مثبت؛ asrf با EAD پیش‌فرض ۱ و VaRLevel پیش‌فرض
0.999 و سرمایه برابر VaR منهای زیان موردانتظار؛
concentrationIndices با CRIndex پیش‌فرض ۱ و HKAlpha پیش‌فرض
0.5 و هفت شاخص CR و Deciles و Gini و HH و HK و HT و TE؛
transprob با خروجی درصد و الگوریتم duration و cohort و
برچسب پیش‌فرض AAA تا D؛ CDS با RecoveryRate پیش‌فرض 0.4 و
Period پیش‌فرض ۴ و Basis پیش‌فرض ۲ و اسپرد بر حسب نقطهٔ
پایه؛ کوپولای نکول و مهاجرت چندعاملی با VaRLevel پیش‌فرض
0.95؛ بک‌تست VaR و ES با VaRLevel پیش‌فرض 0.95 و آمارهٔ
Acerbi–Szekely؛ مثلث توسعه با SelectedLinkRatio میانگین
سادهٔ پیش‌فرض و TailFactor برابر ۱ و چهار روش chain ladder
و expected claims و Bornhuetter–Ferguson و Cape Cod؛ و
portfolioECL از PD حاشیه‌ای و LGD و EAD با تنزیل نرخ بهرهٔ
مؤثر. انحراف‌ها در fuzz594-fa.md کاتالوگ D1 تا D8 دارند.
ثبت با glob خودکار ext_*.py در mr.py است؛ mr.py و aot.py
دست نخوردند و هیچ نام موجودی override نمی‌شود.
"""

import math
from datetime import datetime


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    StringArray = H["StringArray"]
    TableArray = H["TableArray"]
    stats = H["lazy_import"]("scipy.stats")
    linalg = H["lazy_import"]("scipy.linalg")
    cat = "مدیریت ریسک"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def need(name, a, lo, hi=None):
        if len(a) < lo or (hi is not None and len(a) > hi):
            err(name, "شمار ورودی‌ها نادرست است")

    def is_text(v):
        return isinstance(v, str) or text_of(v) is not None

    def text_arg(name, v, what="ورودی"):
        t = v if isinstance(v, str) else text_of(v)
        if t is None:
            err(name, f"{what} رشته باشد")
        return str(t).strip()

    def arr(name, v, what="ورودی", allow_nan=False):
        if is_text(v) or isinstance(
                v, (StructArray, CellArray, StringArray,
                    TableArray)):
            err(name, f"{what} آرایهٔ عددی باشد")
        a = as_array(v)
        if not isinstance(a, np.ndarray) or a.ndim < 2:
            err(name, f"{what} آرایهٔ عددی باشد")
        if np.iscomplexobj(a):
            if np.any(a.imag != 0):
                err(name, f"{what} حقیقی باشد")
            a = a.real
        a = a.astype(float)
        if not allow_nan and not np.all(np.isfinite(a)):
            err(name, f"{what} متناهی باشد")
        return a

    def vec(name, v, what="ورودی", allow_nan=False):
        a = arr(name, v, what, allow_nan)
        if min(a.shape) != 1:
            err(name, f"{what} بردار باشد")
        return a.ravel()

    def scalar(name, v, what="ورودی"):
        a = arr(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر باشد")
        return float(a.ravel()[0])

    def struct_of(pairs):
        fields = [k for k, _ in pairs]
        row = {}
        for k, v in pairs:
            if isinstance(v, (StructArray, CellArray,
                              StringArray, TableArray)):
                row[k] = v
            elif isinstance(v, str):
                row[k] = v
            elif isinstance(v, (list, tuple, np.ndarray)):
                row[k] = np.asarray(v, dtype=float)
                if row[k].ndim == 1:
                    row[k] = row[k].reshape(-1, 1)
            else:
                row[k] = np.array([[float(v)]])
        return StructArray(fields, [[row]])

    def fields_of(name, v, what="شیء"):
        if not isinstance(v, StructArray) or v.size != 1:
            err(name, f"{what} ساختار اسکالر باشد")
        return v.data[0][0]

    def field_num(name, d, key, allow_nan=False):
        if key not in d:
            err(name, f"فیلد {key} نیست")
        return arr(name, d[key], key, allow_nan)

    def parse_nv(name, rest, allowed):
        if len(rest) % 2:
            err(name, "گزینه‌های نام-مقدار جفت باشند")
        out = {}
        for i in range(0, len(rest), 2):
            key = text_arg(name, rest[i], "نام گزینه")
            match = [k for k in allowed
                     if k.lower() == key.lower()]
            if not match:
                err(name, f"گزینهٔ «{key}» مستند نیست")
            out[match[0]] = rest[i + 1]
        return out

    def opt_scalar(name, opts, key, default, what=None):
        if key not in opts:
            return default
        return scalar(name, opts[key], what or key)

    def opt_bool(name, opts, key, default=False):
        if key not in opts:
            return default
        v = opts[key]
        if is_text(v):
            t = text_arg(name, v, key).lower()
            if t in ("true", "1"):
                return True
            if t in ("false", "0"):
                return False
            err(name, f"{key} منطقی باشد")
        return scalar(name, v, key) != 0.0

    # ---------- normal / t kernels ----------
    def norm_cdf(x):
        return 0.5 * math.erfc(-x / math.sqrt(2.0))

    def norm_ppf(p):
        if p <= 0.0:
            return -math.inf
        if p >= 1.0:
            return math.inf
        lo, hi = -12.0, 12.0
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            if norm_cdf(mid) < p:
                lo = mid
            else:
                hi = mid
        return 0.5 * (lo + hi)

    def norm_pdf(x):
        return math.exp(-0.5 * x * x) / math.sqrt(2 * math.pi)

    # ---------- valueAtRisk / expectedShortfall ----------
    def _risk_dist(name, a):
        need(name, a, 2)
        levels = vec(name, a[1], "VaRLevels")
        if levels.size == 0 or np.any(levels <= 0) \
                or np.any(levels >= 1):
            err(name, "VaRLevels در (0,1) باشد")
        if is_text(a[0]):
            dist = text_arg(name, a[0], "توزیع").lower()
            opts = parse_nv(name, a[2:], (
                "Mean", "StandardDeviation", "DegreesOfFreedom",
                "Location", "Scale", "InputData"))
        elif isinstance(a[0], StructArray):
            d = fields_of(name, a[0], "pdobj")
            if "DistributionName" not in d:
                err(name, "pdobj فیلد DistributionName می‌خواهد")
            dist = text_arg(name, d["DistributionName"],
                            "DistributionName").lower()
            opts = {}
            for k in ("Mean", "StandardDeviation",
                      "DegreesOfFreedom", "Location", "Scale",
                      "InputData", "mu", "sigma", "nu"):
                if k in d:
                    opts[k] = d[k]
            if "mu" in opts and "Mean" not in opts:
                opts["Mean"] = opts["mu"]
                opts["Location"] = opts["mu"]
            if "sigma" in opts:
                opts.setdefault("StandardDeviation",
                                opts["sigma"])
                opts.setdefault("Scale", opts["sigma"])
            if "nu" in opts:
                opts.setdefault("DegreesOfFreedom", opts["nu"])
            extra = parse_nv(name, a[2:], (
                "Mean", "StandardDeviation", "DegreesOfFreedom",
                "Location", "Scale", "InputData"))
            opts.update(extra)
        else:
            err(name, "توزیع رشتهٔ 'normal' یا 't' یا "
                      "'empirical' یا pdobj باشد")
        dist = {"tlocationscale": "t", "normal": "normal",
                "t": "t", "empirical": "empirical"}.get(dist)
        if dist is None:
            err(name, "توزیع مستند نیست؛ normal یا t یا "
                      "empirical باشد (نقص D2)")
        return dist, levels, opts

    def _empirical_tail(data_row, level, es):
        losses = np.sort(-np.asarray(data_row, dtype=float))
        n = losses.size
        # linear-interpolation quantile (MATLAB prctile rule)
        pos = level * (n - 1)
        lo = int(math.floor(pos))
        hi = min(lo + 1, n - 1)
        var = losses[lo] + (pos - lo) * (losses[hi]
                                          - losses[lo])
        if not es:
            return var
        # fractional tail average of the worst (1-level)
        tail = (1.0 - level) * n
        whole = int(math.floor(tail))
        frac = tail - whole
        total = float(np.sum(losses[n - whole:])) \
            if whole else 0.0
        if frac > 0 and n - whole - 1 >= 0:
            total += frac * losses[n - whole - 1]
        return total / tail

    def _var_es(name, a, es):
        dist, levels, opts = _risk_dist(name, a)
        if dist == "empirical":
            if "InputData" not in opts:
                err(name, "empirical گزینهٔ InputData می‌خواهد")
            data = arr(name, opts["InputData"], "InputData")
            out = np.array([[_empirical_tail(row, lv, es)
                             for lv in levels]
                            for row in data])
            return out
        if dist == "normal":
            mu = vec(name, opts["Mean"], "Mean") \
                if "Mean" in opts else np.array([0.0])
            sd = vec(name, opts["StandardDeviation"],
                     "StandardDeviation") \
                if "StandardDeviation" in opts \
                else np.array([1.0])
            if np.any(sd < 0):
                err(name, "StandardDeviation نامنفی باشد")
            m = max(mu.size, sd.size)
            if mu.size not in (1, m) or sd.size not in (1, m):
                err(name, "Mean و StandardDeviation هم‌اندازه "
                          "باشند")
            mu = np.broadcast_to(mu, (m,))
            sd = np.broadcast_to(sd, (m,))
            out = np.empty((m, levels.size))
            for i in range(m):
                for j, lv in enumerate(levels):
                    z = norm_ppf(lv)
                    out[i, j] = -mu[i] + sd[i] * (
                        norm_pdf(z) / (1.0 - lv) if es else z)
            return out
        # t location-scale
        if "DegreesOfFreedom" not in opts:
            err(name, "t گزینهٔ DegreesOfFreedom می‌خواهد")
        nu = scalar(name, opts["DegreesOfFreedom"],
                    "DegreesOfFreedom")
        if nu < 3:
            err(name, "DegreesOfFreedom دست‌کم ۳ باشد")
        loc = vec(name, opts["Location"], "Location") \
            if "Location" in opts else np.array([0.0])
        scale = vec(name, opts["Scale"], "Scale") \
            if "Scale" in opts else np.array([1.0])
        if np.any(scale < 0):
            err(name, "Scale نامنفی باشد")
        m = max(loc.size, scale.size)
        if loc.size not in (1, m) or scale.size not in (1, m):
            err(name, "Location و Scale هم‌اندازه باشند")
        loc = np.broadcast_to(loc, (m,))
        scale = np.broadcast_to(scale, (m,))
        out = np.empty((m, levels.size))
        for i in range(m):
            for j, lv in enumerate(levels):
                q = float(stats.t.ppf(lv, nu))
                if es:
                    g = float(stats.t.pdf(q, nu))
                    tail = g / (1.0 - lv) * (nu + q * q) \
                        / (nu - 1.0)
                    out[i, j] = -loc[i] + scale[i] * tail
                else:
                    out[i, j] = -loc[i] + scale[i] * q
        return out

    def value_at_risk(it, a):
        return _var_es("valueAtRisk", a, False)

    def expected_shortfall(it, a):
        return _var_es("expectedShortfall", a, True)

    # ---------- asrf ----------
    def asrf(it, a):
        name = "asrf"
        need(name, a, 3)
        pd = vec(name, a[0], "PD")
        lgd = vec(name, a[1], "LGD")
        r = vec(name, a[2], "R")
        n = max(pd.size, lgd.size, r.size)
        for v, what in ((pd, "PD"), (lgd, "LGD"), (r, "R")):
            if v.size not in (1, n):
                err(name, f"{what} هم‌اندازه باشد")
        pd = np.broadcast_to(pd, (n,)).astype(float)
        lgd = np.broadcast_to(lgd, (n,)).astype(float)
        r = np.broadcast_to(r, (n,)).astype(float)
        if np.any(pd < 0) or np.any(pd > 1):
            err(name, "PD در [0,1] باشد")
        if np.any(lgd < 0) or np.any(lgd > 1):
            err(name, "LGD در [0,1] باشد")
        if np.any(r < 0) or np.any(r > 1):
            err(name, "R در [0,1] باشد")
        opts = parse_nv(name, a[3:], ("EAD", "VaRLevel"))
        ead = vec(name, opts["EAD"], "EAD") \
            if "EAD" in opts else np.ones(n)
        if ead.size not in (1, n):
            err(name, "EAD هم‌اندازه باشد")
        ead = np.broadcast_to(ead, (n,)).astype(float)
        level = opt_scalar(name, opts, "VaRLevel", 0.999)
        if not 0.0 < level < 1.0:
            err(name, "VaRLevel در (0,1) باشد")
        var = np.empty(n)
        z = norm_ppf(level)
        for i in range(n):
            if pd[i] <= 0.0:
                cond = 0.0
            elif pd[i] >= 1.0:
                cond = 1.0
            elif r[i] >= 1.0:
                cond = 1.0 if z > -norm_ppf(pd[i]) else 0.0
            else:
                cond = norm_cdf(
                    (norm_ppf(pd[i]) + math.sqrt(r[i]) * z)
                    / math.sqrt(1.0 - r[i]))
            var[i] = ead[i] * lgd[i] * cond
        capital = var - ead * pd * lgd
        return multi_out(it, [capital.reshape(-1, 1),
                              var.reshape(-1, 1)])

    # ---------- concentrationIndices ----------
    def concentration_indices(it, a):
        name = "concentrationIndices"
        need(name, a, 1)
        x = vec(name, a[0], "PortfolioData")
        if x.size == 0 or np.any(x < 0) or np.sum(x) <= 0:
            err(name, "PortfolioData نامنفی با مجموع مثبت باشد")
        opts = parse_nv(name, a[1:], ("CRIndex", "HKAlpha",
                                      "ID", "ScaleIndices"))
        n = x.size
        w = np.sort(x / np.sum(x))
        cr_idx = vec(name, opts["CRIndex"], "CRIndex") \
            if "CRIndex" in opts else np.array([1.0])
        if np.any(cr_idx != np.round(cr_idx)) \
                or np.any(cr_idx < 1) or np.any(cr_idx > n):
            err(name, "CRIndex عدد صحیح در [1,N] باشد")
        cr = np.array([np.sum(w[n - int(k):])
                       for k in cr_idx]).reshape(1, -1)
        # Lorenz deciles by linear interpolation
        px = np.arange(n + 1) / n
        py = np.concatenate([[0.0], np.cumsum(w)])
        deciles = np.interp(np.arange(11) / 10.0, px, py)
        deciles[0] = 0.0
        deciles[-1] = 1.0
        ranks = np.arange(1, n + 1)
        gini = 2.0 * np.sum(ranks * w) / n - (n + 1.0) / n
        hh = float(np.sum(w ** 2))
        alphas = vec(name, opts["HKAlpha"], "HKAlpha") \
            if "HKAlpha" in opts else np.array([0.5])
        if np.any(alphas <= 0) or np.any(alphas == 1.0):
            err(name, "HKAlpha مثبت و نابرابر ۱ باشد")
        hk = np.array([
            1.0 / (np.sum(w ** al) ** (1.0 / (1.0 - al)))
            for al in alphas]).reshape(1, -1)
        w_desc = w[::-1]
        ht = 1.0 / (2.0 * np.sum(ranks * w_desc) - 1.0)
        pos = w > 0
        te = float(np.sum(w[pos] * np.log(n * w[pos])))
        if opt_bool(name, opts, "ScaleIndices", False) \
                and n >= 2:
            gini = gini / ((n - 1.0) / n)
            hh = (hh - 1.0 / n) / (1.0 - 1.0 / n)
            hk = (hk - 1.0 / n) / (1.0 - 1.0 / n)
            ht = (ht - 1.0 / n) / (1.0 - 1.0 / n)
            te = te / math.log(n)
        ident = text_arg(name, opts["ID"], "ID") \
            if "ID" in opts else "Portfolio"
        ci = TableArray(
            ["ID", "CR", "Deciles", "Gini", "HH", "HK",
             "HT", "TE"],
            [CellArray([[ident]]), cr,
             deciles.reshape(1, -1),
             np.array([[gini]]), np.array([[hh]]), hk,
             np.array([[ht]]), np.array([[te]])])
        lorenz = TableArray(
            ["ProportionLoans", "ProportionValue"],
            [px.reshape(-1, 1), py.reshape(-1, 1)])
        return multi_out(it, [ci, lorenz])

    # ---------- transition probabilities ----------
    DEFAULT_LABELS = ["AAA", "AA", "A", "BBB", "BB", "B",
                      "CCC", "D"]

    def _labels(name, opts):
        if "labels" not in opts:
            return list(DEFAULT_LABELS)
        v = opts["labels"]
        if isinstance(v, CellArray):
            items = [text_arg(name, c, "labels")
                     for row in v.data for c in row]
            if not items:
                err(name, "labels تهی نباشد")
            return items
        err(name, "labels سلول رشته‌ای باشد")

    def _prep_data(name, data):
        """Numeric [id date rating] rows sorted by id, date."""
        if isinstance(data, StructArray):
            d = fields_of(name, data, "prepData")
            dates = field_num(name, d, "numericDates").ravel()
            ratings = field_num(
                name, d, "numericRatings").ravel()
            starts = field_num(name, d, "idStart").ravel()
            ids = np.empty(dates.size)
            for k in range(len(starts) - 1):
                ids[int(starts[k]) - 1:int(starts[k + 1]) - 1] \
                    = k + 1
            return np.column_stack([ids, dates, ratings])
        m = arr(name, data, "data")
        if m.shape[1] != 3 or m.shape[0] == 0:
            err(name, "data ماتریس Nx3 [id date rating] باشد "
                      "(نقص D3)")
        order = np.lexsort((m[:, 1], m[:, 0]))
        return m[order]

    def _totals_from_data(name, m, n_ratings, algorithm):
        ids = []
        per_id = []
        for ident in sorted(set(m[:, 0].tolist())):
            rows = m[m[:, 0] == ident]
            ids.append(ident)
            tv = np.zeros(n_ratings)
            tm = np.zeros((n_ratings, n_ratings))
            ratings = rows[:, 2]
            if np.any(ratings != np.round(ratings)) \
                    or np.any(ratings < 1) \
                    or np.any(ratings > n_ratings):
                err(name, "رتبه عدد صحیح در بازهٔ برچسب‌ها باشد")
            if algorithm == "duration":
                for i in range(len(rows) - 1):
                    dt = (rows[i + 1, 1] - rows[i, 1]) / 365.25
                    if dt < 0:
                        err(name, "تاریخ‌ها صعودی باشند")
                    r0 = int(ratings[i]) - 1
                    r1 = int(ratings[i + 1]) - 1
                    tv[r0] += dt
                    if r1 != r0:
                        tm[r0, r1] += 1.0
            else:
                for i in range(len(rows) - 1):
                    r0 = int(ratings[i]) - 1
                    r1 = int(ratings[i + 1]) - 1
                    tv[r0] += 1.0
                    tm[r0, r1] += 1.0
            per_id.append((tv, tm))
        sample_tv = np.sum([p[0] for p in per_id], axis=0)
        sample_tm = np.sum([p[1] for p in per_id], axis=0)
        return ids, per_id, sample_tv, sample_tm

    def _totals_struct(tv, tm, algorithm):
        return struct_of([
            ("totalsVec", tv.reshape(1, -1)),
            ("totalsMat", tm),
            ("algorithm", algorithm)])

    def _trans_mat(name, tv, tm, algorithm, interval):
        n = tm.shape[1]
        if algorithm == "cohort":
            p = np.zeros_like(tm)
            for i in range(tm.shape[0]):
                if tv[i] > 0:
                    p[i] = tm[i] / tv[i]
                else:
                    p[i, i] = 1.0
            if interval != 1.0:
                if interval != int(interval) or interval < 0:
                    err(name, "transInterval cohort عدد صحیح "
                              "نامنفی باشد")
                p = np.linalg.matrix_power(p, int(interval))
            return 100.0 * p
        q = np.zeros((n, n))
        for i in range(tm.shape[0]):
            if tv[i] > 0:
                q[i] = tm[i] / tv[i]
                q[i, i] = -np.sum(q[i])
        return 100.0 * np.asarray(
            linalg.expm(q * interval), dtype=float)

    def _read_totals(name, v):
        """List of (tv, tm, algorithm) from struct/struct array."""
        if not isinstance(v, StructArray):
            err(name, "totals ساختار باشد")
        out = []
        for row in v.data:
            for d in row:
                tv = field_num(name, d, "totalsVec").ravel()
                tm = field_num(name, d, "totalsMat")
                algo = text_arg(name, d["algorithm"],
                                "algorithm").lower() \
                    if "algorithm" in d else "duration"
                if algo not in ("duration", "cohort"):
                    err(name, "algorithm برابر duration یا "
                              "cohort باشد")
                out.append((tv, tm, algo))
        if not out:
            err(name, "totals تهی نباشد")
        return out

    def transprob(it, a):
        name = "transprob"
        need(name, a, 1)
        opts = parse_nv(name, a[1:], (
            "algorithm", "labels", "snapsPerYear",
            "transInterval"))
        algo = text_arg(name, opts["algorithm"],
                        "algorithm").lower() \
            if "algorithm" in opts else "duration"
        if algo not in ("duration", "cohort"):
            err(name, "algorithm برابر duration یا cohort باشد")
        labels = _labels(name, opts)
        interval = opt_scalar(name, opts, "transInterval", 1.0)
        if interval < 0:
            err(name, "transInterval نامنفی باشد")
        m = _prep_data(name, a[0])
        _ids, per_id, stv, stm = _totals_from_data(
            name, m, len(labels), algo)
        trans = _trans_mat(name, stv, stm, algo, interval)
        sample = _totals_struct(stv, stm, algo)
        fields = ["totalsVec", "totalsMat", "algorithm"]
        rows = [[{"totalsVec": tv.reshape(1, -1),
                  "totalsMat": tm, "algorithm": algo}]
                for tv, tm in per_id]
        id_totals = StructArray(fields, rows)
        return multi_out(it, [trans, sample, id_totals])

    def transprobbytotals(it, a):
        name = "transprobbytotals"
        need(name, a, 1)
        opts = parse_nv(name, a[1:], ("snapsPerYear",
                                      "transInterval"))
        interval = opt_scalar(name, opts, "transInterval", 1.0)
        if interval < 0:
            err(name, "transInterval نامنفی باشد")
        totals = _read_totals(name, a[0])
        algo = totals[0][2]
        if any(t[2] != algo for t in totals):
            err(name, "algorithm همهٔ totals یکسان باشد")
        stv = np.sum([t[0] for t in totals], axis=0)
        stm = np.sum([t[1] for t in totals], axis=0)
        trans = _trans_mat(name, stv, stm, algo, interval)
        return multi_out(it, [trans,
                              _totals_struct(stv, stm, algo)])

    def transprobgrouptotals(it, a):
        name = "transprobgrouptotals"
        need(name, a, 2, 2)
        totals = _read_totals(name, a[0])
        edges = vec(name, a[1], "groupingEdges")
        if np.any(edges != np.round(edges)) \
                or np.any(np.diff(edges) <= 0) \
                or edges[0] < 1:
            err(name, "groupingEdges صعودی عدد صحیح باشد")
        edges = [int(e) for e in edges]
        bounds = [0] + edges
        grouped = []
        for tv, tm, algo in totals:
            if edges[-1] > tm.shape[1]:
                err(name, "groupingEdges از شمار رتبه‌ها "
                          "بزرگ‌تر نباشد")
            g = len(edges)
            gtv = np.array([np.sum(tv[bounds[i]:bounds[i + 1]])
                            for i in range(g)])
            gtm = np.zeros((g, g))
            for i in range(g):
                for j in range(g):
                    gtm[i, j] = np.sum(
                        tm[bounds[i]:bounds[i + 1],
                           bounds[j]:bounds[j + 1]])
            if algo == "duration":
                np.fill_diagonal(gtm, 0.0)
            grouped.append((gtv, gtm, algo))
        if len(grouped) == 1:
            tv, tm, algo = grouped[0]
            return _totals_struct(tv, tm, algo)
        fields = ["totalsVec", "totalsMat", "algorithm"]
        rows = [[{"totalsVec": tv.reshape(1, -1),
                  "totalsMat": tm, "algorithm": algo}]
                for tv, tm, algo in grouped]
        return StructArray(fields, rows)

    def transprobprep(it, a):
        name = "transprobprep"
        need(name, a, 1)
        opts = parse_nv(name, a[1:], ("labels",))
        labels = _labels(name, opts)
        m = _prep_data(name, a[0])
        starts = []
        last = None
        for i, ident in enumerate(m[:, 0]):
            if ident != last:
                starts.append(i + 1)
                last = ident
        starts.append(len(m) + 1)
        return struct_of([
            ("idStart", np.array(starts, dtype=float)),
            ("numericDates", m[:, 1]),
            ("numericRatings", m[:, 2]),
            ("ratingsLabels",
             CellArray([[x] for x in labels]))])

    # ---------- CDS ----------
    def _datenum(name, v, what):
        if is_text(v):
            t = text_arg(name, v, what)
            for fmt in ("%d-%b-%Y", "%Y-%m-%d", "%d-%b-%y"):
                try:
                    dt = datetime.strptime(t, fmt)
                    break
                except ValueError:
                    continue
            else:
                err(name, f"{what} تاریخ معتبر باشد")
            base = datetime(1, 1, 1).toordinal()
            return float(dt.toordinal() - base + 1)
        return scalar(name, v, what)

    def _cds_curves(name, zero_data, prob_data, settle):
        zd = arr(name, zero_data, "ZeroData")
        if zd.shape[1] != 2 or zd.shape[0] == 0:
            err(name, "ZeroData ماتریس Mx2 [date rate] باشد")
        zt = (zd[:, 0] - settle) / 365.25
        if np.any(np.diff(zt) <= 0):
            err(name, "تاریخ‌های ZeroData صعودی باشند")
        if prob_data is None:
            return zt, zd[:, 1], None, None
        pd_ = arr(name, prob_data, "ProbData")
        if pd_.shape[1] != 2 or pd_.shape[0] == 0:
            err(name, "ProbData ماتریس Px2 [date prob] باشد")
        pt = (pd_[:, 0] - settle) / 365.25
        if np.any(np.diff(pt) <= 0) or np.any(pd_[:, 1] < 0) \
                or np.any(pd_[:, 1] > 1) \
                or np.any(np.diff(pd_[:, 1]) < -1e-12):
            err(name, "ProbData صعودی با احتمال در [0,1] باشد")
        return zt, zd[:, 1], pt, 1.0 - pd_[:, 1]

    def _zero_rate(zt, zr, t):
        return float(np.interp(t, zt, zr))

    def _survival(pt, surv, t):
        if t <= 0:
            return 1.0
        prev_t, prev_s = 0.0, 1.0
        for ti, si in zip(pt, surv):
            if t <= ti:
                if prev_s <= 0 or si <= 0:
                    return max(si, 0.0)
                lam = -math.log(si / prev_s) / (ti - prev_t)
                return prev_s * math.exp(-lam * (t - prev_t))
            prev_t, prev_s = ti, si
        if prev_s <= 0:
            return 0.0
        if len(pt) >= 2 and surv[-2] > 0:
            lam = -math.log(surv[-1] / surv[-2]) \
                / (pt[-1] - pt[-2])
        elif pt[-1] > 0 and surv[-1] > 0:
            lam = -math.log(surv[-1]) / pt[-1]
        else:
            lam = 0.0
        return prev_s * math.exp(-lam * (t - prev_t))

    def _cds_legs(name, zero_data, prob_data, settle, maturity,
                  period, basis, pay_accrued):
        zt, zr, pt, surv = _cds_curves(
            name, zero_data, prob_data, settle)
        horizon = (maturity - settle) / 365.25
        if horizon <= 0:
            err(name, "Maturity پس از Settle باشد")
        n_pay = max(1, int(round(horizon * period)))
        times = np.array([(i + 1) / period
                          for i in range(n_pay)])
        times[-1] = horizon
        if basis == 2:
            accrual = np.diff(np.concatenate([[0.0], times])) \
                * 365.25 / 360.0
        elif basis == 3:
            accrual = np.diff(np.concatenate([[0.0], times]))
        else:
            accrual = np.diff(np.concatenate([[0.0], times]))
        rpv01 = 0.0
        prev_t = 0.0
        for ti, ac in zip(times, accrual):
            disc = math.exp(-_zero_rate(zt, zr, ti) * ti)
            rpv01 += ac * disc * _survival(pt, surv, ti)
            if pay_accrued:
                mid = 0.5 * (prev_t + ti)
                disc_m = math.exp(
                    -_zero_rate(zt, zr, mid) * mid)
                rpv01 += 0.5 * ac * disc_m * (
                    _survival(pt, surv, prev_t)
                    - _survival(pt, surv, ti))
            prev_t = ti
        # protection leg by fine quadrature over segments
        edges = np.unique(np.concatenate(
            [[0.0], pt[(pt > 0) & (pt < horizon)], [horizon]]))
        protection = 0.0
        for lo, hi in zip(edges[:-1], edges[1:]):
            steps = max(8, int((hi - lo) * 200))
            grid = np.linspace(lo, hi, steps + 1)
            svals = np.array([_survival(pt, surv, t)
                              for t in grid])
            dvals = np.exp(-np.array(
                [_zero_rate(zt, zr, t) for t in grid]) * grid)
            protection += float(np.sum(
                0.5 * (dvals[:-1] + dvals[1:])
                * (svals[:-1] - svals[1:])))
        dates = settle + times * 365.25
        return rpv01, protection, dates, accrual

    def _cds_opts(name, rest):
        opts = parse_nv(name, rest, (
            "RecoveryRate", "Period", "Basis", "StartDate",
            "PayAccruedPremium", "CleanRPV01",
            "ZeroCompounding", "ZeroBasis",
            "BusinessDayConvention", "ProbDates"))
        period = opt_scalar(name, opts, "Period", 4.0)
        if period not in (1, 2, 3, 4, 6, 12):
            err(name, "Period در {1,2,3,4,6,12} باشد")
        basis = opt_scalar(name, opts, "Basis", 2.0)
        if basis != int(basis) or not 0 <= basis <= 13:
            err(name, "Basis عدد صحیح در [0,13] باشد")
        recovery = opt_scalar(name, opts, "RecoveryRate", 0.4)
        if not 0.0 <= recovery <= 1.0:
            err(name, "RecoveryRate در [0,1] باشد")
        pay_accrued = opt_bool(name, opts, "PayAccruedPremium",
                               True)
        return opts, int(period), int(basis), recovery, \
            pay_accrued

    def _maturities(name, v):
        if is_text(v):
            return [_datenum(name, v, "Maturity")]
        return list(vec(name, v, "Maturity"))

    def cdsrpv01(it, a):
        name = "cdsrpv01"
        need(name, a, 4)
        _o, period, basis, _r, pay_acc = _cds_opts(name, a[4:])
        settle = _datenum(name, a[2], "Settle")
        mats = _maturities(name, a[3])
        vals, all_dates, all_times = [], [], []
        for mat in mats:
            rpv, _p, dates, accrual = _cds_legs(
                name, a[0], a[1], settle, mat, period, basis,
                pay_acc)
            vals.append(rpv)
            all_dates.append(dates)
            all_times.append(accrual)
        width = max(len(d) for d in all_dates)
        date_mat = np.full((len(mats), width), np.nan)
        time_mat = np.full((len(mats), width), np.nan)
        for i, (d, t) in enumerate(zip(all_dates, all_times)):
            date_mat[i, :len(d)] = d
            time_mat[i, :len(t)] = t
        return multi_out(it, [np.array(vals).reshape(-1, 1),
                              date_mat, time_mat])

    def cdsspread(it, a):
        name = "cdsspread"
        need(name, a, 4)
        _o, period, basis, recovery, pay_acc = _cds_opts(
            name, a[4:])
        settle = _datenum(name, a[2], "Settle")
        mats = _maturities(name, a[3])
        vals, all_dates, all_times = [], [], []
        for mat in mats:
            rpv, prot, dates, accrual = _cds_legs(
                name, a[0], a[1], settle, mat, period, basis,
                pay_acc)
            if rpv <= 0:
                err(name, "RPV01 مثبت باشد")
            vals.append((1.0 - recovery) * prot / rpv
                        * 10000.0)
            all_dates.append(dates)
            all_times.append(accrual)
        width = max(len(d) for d in all_dates)
        date_mat = np.full((len(mats), width), np.nan)
        time_mat = np.full((len(mats), width), np.nan)
        for i, (d, t) in enumerate(zip(all_dates, all_times)):
            date_mat[i, :len(d)] = d
            time_mat[i, :len(t)] = t
        return multi_out(it, [np.array(vals).reshape(-1, 1),
                              date_mat, time_mat])

    def cdsprice(it, a):
        name = "cdsprice"
        need(name, a, 5)
        _o, period, basis, recovery, pay_acc = _cds_opts(
            name, a[5:])
        settle = _datenum(name, a[2], "Settle")
        mats = _maturities(name, a[3])
        spreads = vec(name, a[4], "Spread")
        if spreads.size not in (1, len(mats)):
            err(name, "Spread هم‌اندازهٔ Maturity باشد")
        spreads = np.broadcast_to(spreads, (len(mats),))
        vals = []
        for mat, spread in zip(mats, spreads):
            rpv, prot, _d, _t = _cds_legs(
                name, a[0], a[1], settle, mat, period, basis,
                pay_acc)
            par = (1.0 - recovery) * prot / rpv * 10000.0 \
                if rpv > 0 else 0.0
            vals.append((par - spread) * rpv / 100.0)
        return np.array(vals).reshape(-1, 1)

    def cdsbootstrap(it, a):
        name = "cdsbootstrap"
        need(name, a, 3)
        opts, period, basis, recovery, pay_acc = _cds_opts(
            name, a[3:])
        settle = _datenum(name, a[2], "Settle")
        market = arr(name, a[1], "MarketData")
        if market.shape[1] not in (2, 3) \
                or market.shape[0] == 0:
            err(name, "MarketData ماتریس Nx2 یا Nx3 باشد")
        if np.any(np.diff(market[:, 0]) <= 0):
            err(name, "تاریخ‌های MarketData صعودی باشند")
        if market.shape[1] == 2 and np.any(market[:, 1] < 0):
            err(name, "اسپرد بازار نامنفی باشد")
        if market.shape[1] == 3 and (
                np.any(market[:, 1] < 0)
                or np.any(market[:, 1] > 1)
                or np.any(market[:, 2] < 0)):
            err(name, "upfront در [0,1] و اسپرد استاندارد "
                      "نامنفی باشد")
        prob_dates = market[:, 0]
        hazards = []
        surv_points = []
        for i, mat in enumerate(prob_dates):
            if market.shape[1] == 2:
                target_spread = market[i, 1]
                upfront = None
            else:
                upfront = market[i, 1]
                target_spread = market[i, 2]
            prev_t = (prob_dates[i - 1] - settle) / 365.25 \
                if i else 0.0
            horizon = (mat - settle) / 365.25

            def par_spread(lam, i=i, mat=mat, prev_t=prev_t,
                           horizon=horizon):
                pts = list(prob_dates[:i])
                surv = list(surv_points)
                s_prev = surv[-1] if surv else 1.0
                s_new = s_prev * math.exp(
                    -lam * (horizon - prev_t))
                prob = np.column_stack([
                    np.array(pts + [mat], dtype=float),
                    1.0 - np.array(surv + [s_new])])
                rpv, prot, _d, _t = _cds_legs(
                    name, a[0], prob, settle, mat, period,
                    basis, pay_acc)
                if upfront is None:
                    return (1.0 - recovery) * prot / rpv \
                        * 10000.0, rpv
                price = ((1.0 - recovery) * prot
                         - target_spread / 10000.0 * rpv)
                return price, rpv

            target = target_spread if upfront is None \
                else upfront
            lo, hi = 0.0, 5.0
            f_lo = par_spread(lo)[0] - target
            f_hi = par_spread(hi)[0] - target
            if f_lo > 0:
                lam = 0.0
            elif f_hi < 0:
                err(name, "اسپرد بازار با خطر متناهی ساخته "
                          "نمی‌شود")
            else:
                for _ in range(80):
                    mid = 0.5 * (lo + hi)
                    if par_spread(mid)[0] - target < 0:
                        lo = mid
                    else:
                        hi = mid
                lam = 0.5 * (lo + hi)
            hazards.append(lam)
            s_prev = surv_points[-1] if surv_points else 1.0
            surv_points.append(s_prev * math.exp(
                -lam * (horizon - prev_t)))
        prob_data = np.column_stack(
            [prob_dates, 1.0 - np.array(surv_points)])
        haz_data = np.column_stack(
            [prob_dates, np.array(hazards)])
        return multi_out(it, [prob_data, haz_data])

    # ---------- copula objects ----------
    def _weights(name, weights, n):
        w = arr(name, weights, "Weights")
        if w.shape[0] != n or w.shape[1] < 1:
            err(name, "Weights ماتریس NumCounterparties در "
                      "(NumFactors+1) باشد")
        return w

    def _factor_corr(name, opts, k):
        if "FactorCorrelation" not in opts:
            return np.eye(k)
        c = arr(name, opts["FactorCorrelation"],
                "FactorCorrelation")
        if c.shape != (k, k):
            err(name, "FactorCorrelation مربعی هم‌اندازهٔ "
                      "عامل‌ها باشد")
        if np.max(np.abs(c - c.T)) > 1e-10:
            err(name, "FactorCorrelation متقارن باشد")
        return c

    def _simulate_latent(name, w, corr, n_scen, seed, copula,
                         dof):
        rng = np.random.default_rng(int(seed))
        k = corr.shape[0]
        try:
            chol = np.linalg.cholesky(
                corr + 1e-12 * np.eye(k))
        except np.linalg.LinAlgError:
            err(name, "FactorCorrelation نیم‌معین مثبت باشد")
        z = rng.standard_normal((n_scen, k)) @ chol.T
        eps = rng.standard_normal((n_scen, w.shape[0]))
        latent = z @ w[:, :-1].T + eps * w[:, -1]
        var = np.einsum("ij,jk,ik->i", w[:, :-1], corr,
                        w[:, :-1]) + w[:, -1] ** 2
        if np.any(var <= 0):
            err(name, "Weights واریانس نهفتهٔ مثبت بسازد")
        latent = latent / np.sqrt(var)
        if copula == "t":
            if dof is None or dof <= 0:
                err(name, "کوپولای t گزینهٔ DegreesOfFreedom "
                          "مثبت می‌خواهد")
            # Gaussian copula on t-transformed margins:
            # map latent through t CDF then normal quantile
            u = stats.t.cdf(latent * math.sqrt(
                dof / max(dof - 2.0, 1e-9)) if dof > 2
                else latent, dof)
            u = np.clip(u, 1e-12, 1 - 1e-12)
            latent = np.array([[norm_ppf(float(x)) for x in row]
                               for row in u])
        return latent

    def _copula_opts(name, rest):
        opts = parse_nv(name, rest, (
            "FactorCorrelation", "VaRLevel", "NumScenarios",
            "Seed", "Copula", "DegreesOfFreedom",
            "RatingLabels", "UseParallel"))
        level = opt_scalar(name, opts, "VaRLevel", 0.95)
        if not 0.0 < level < 1.0:
            err(name, "VaRLevel در (0,1) باشد")
        n_scen = int(opt_scalar(name, opts, "NumScenarios", 0))
        if n_scen < 0:
            err(name, "NumScenarios نامنفی باشد")
        seed = opt_scalar(name, opts, "Seed", 0)
        copula = text_arg(name, opts["Copula"],
                          "Copula").lower() \
            if "Copula" in opts else "gaussian"
        if copula not in ("gaussian", "t"):
            err(name, "Copula برابر Gaussian یا t باشد")
        dof = opt_scalar(name, opts, "DegreesOfFreedom",
                         None) if "DegreesOfFreedom" in opts \
            else None
        return opts, level, n_scen, seed, copula, dof

    def credit_default_copula(it, a):
        name = "creditDefaultCopula"
        need(name, a, 4)
        ead = vec(name, a[0], "EAD")
        pd = vec(name, a[1], "PD")
        lgd = vec(name, a[2], "LGD")
        n = ead.size
        if pd.size != n or lgd.size != n:
            err(name, "EAD و PD و LGD هم‌اندازه باشند")
        if np.any(pd < 0) or np.any(pd > 1) \
                or np.any(lgd < 0) or np.any(lgd > 1):
            err(name, "PD و LGD در [0,1] باشند")
        w = _weights(name, a[3], n)
        opts, level, n_scen, seed, copula, dof = \
            _copula_opts(name, a[4:])
        corr = _factor_corr(name, opts, w.shape[1] - 1)
        losses = np.empty((0, n))
        port_losses = np.empty((1, 0))
        if n_scen > 0:
            latent = _simulate_latent(
                name, w, corr, n_scen, seed, copula, dof)
            thresh = np.array([norm_ppf(p) if 0 < p < 1
                               else (-math.inf if p <= 0
                                     else math.inf)
                               for p in pd])
            losses = (latent < thresh) * (ead * lgd)
            port_losses = np.sum(losses, axis=1).reshape(1, -1)
        return struct_of([
            ("Type594", "creditDefaultCopula"),
            ("EAD", ead), ("PD", pd), ("LGD", lgd),
            ("Weights", w), ("FactorCorrelation", corr),
            ("VaRLevel", level),
            ("PortfolioLosses", port_losses),
            ("CounterpartyLosses", losses)])

    def credit_migration_copula(it, a):
        name = "creditMigrationCopula"
        need(name, a, 5)
        values = arr(name, a[0], "migrationValues")
        n, n_ratings = values.shape
        ratings = vec(name, a[1], "ratings")
        if ratings.size != n or np.any(
                ratings != np.round(ratings)) \
                or np.any(ratings < 1) \
                or np.any(ratings > n_ratings):
            err(name, "ratings عدد صحیح در بازهٔ رتبه‌ها باشد")
        trans = arr(name, a[2], "transitionMatrix")
        if trans.shape != (n_ratings, n_ratings):
            err(name, "transitionMatrix مربعی هم‌اندازهٔ "
                      "رتبه‌ها باشد")
        if np.allclose(np.sum(trans, axis=1), 100.0,
                       atol=1e-6):
            trans = trans / 100.0
        if np.any(trans < 0) or not np.allclose(
                np.sum(trans, axis=1), 1.0, atol=1e-8):
            err(name, "سطرهای transitionMatrix جمع یک باشند")
        lgd = vec(name, a[3], "LGD")
        if lgd.size not in (1, n):
            err(name, "LGD هم‌اندازه باشد")
        lgd = np.broadcast_to(lgd, (n,)).astype(float)
        if np.any(lgd < 0) or np.any(lgd > 1):
            err(name, "LGD در [0,1] باشد")
        w = _weights(name, a[4], n)
        opts, level, n_scen, seed, copula, dof = \
            _copula_opts(name, a[5:])
        corr = _factor_corr(name, opts, w.shape[1] - 1)
        current = values[np.arange(n),
                         ratings.astype(int) - 1]
        scen_values = np.empty((0, n))
        port_values = np.empty((1, 0))
        losses = np.empty((0, n))
        port_losses = np.empty((1, 0))
        if n_scen > 0:
            latent = _simulate_latent(
                name, w, corr, n_scen, seed, copula, dof)
            scen_values = np.empty((n_scen, n))
            for i in range(n):
                row = trans[int(ratings[i]) - 1]
                # worst rating (default) at the low tail
                cum_worst = np.cumsum(row[::-1])
                cuts = np.array([
                    norm_ppf(min(max(c, 0.0), 1.0))
                    if 0 < c < 1 else
                    (-math.inf if c <= 0 else math.inf)
                    for c in cum_worst[:-1]])
                idx_worst = np.sum(
                    latent[:, i][:, None] >= cuts[None, :],
                    axis=1)
                final = n_ratings - 1 - idx_worst
                vals = values[i, final]
                vals = np.where(
                    final == n_ratings - 1,
                    vals * (1.0 - lgd[i]), vals)
                scen_values[:, i] = vals
            port_values = np.sum(
                scen_values, axis=1).reshape(1, -1)
            losses = current - scen_values
            port_losses = np.sum(losses, axis=1).reshape(1, -1)
        return struct_of([
            ("Type594", "creditMigrationCopula"),
            ("migrationValues", values),
            ("ratings", ratings),
            ("TransitionMatrix", trans),
            ("LGD", lgd), ("Weights", w),
            ("FactorCorrelation", corr),
            ("VaRLevel", level),
            ("CurrentValues", current),
            ("PortfolioValues", port_values),
            ("CounterpartyValues", scen_values),
            ("PortfolioLosses", port_losses),
            ("CounterpartyLosses", losses)])

    def _copula_losses(name, v):
        d = fields_of(name, v, "شیء کوپولا")
        if "Type594" not in d or text_arg(
                name, d["Type594"], "Type") not in (
                "creditDefaultCopula",
                "creditMigrationCopula"):
            err(name, "شیء creditDefaultCopula یا "
                      "creditMigrationCopula باشد")
        losses = field_num(name, d, "CounterpartyLosses")
        port = field_num(name, d, "PortfolioLosses").ravel()
        if port.size == 0:
            err(name, "نخست شبیه‌سازی لازم است؛ در تراز "
                      "NumScenarios در سازنده داده شود "
                      "(نقص D4)")
        level = float(np.asarray(
            d["VaRLevel"], dtype=float).ravel()[0])
        return d, losses, port, level

    def _tail_stats(port, level):
        el = float(np.mean(port))
        sd = float(np.std(port, ddof=1)) if port.size > 1 \
            else 0.0
        var = float(np.quantile(port, level,
                                method="linear"))
        tail_n = (1.0 - level) * port.size
        ordered = np.sort(port)
        whole = int(math.floor(tail_n))
        frac = tail_n - whole
        total = float(np.sum(ordered[port.size - whole:])) \
            if whole else 0.0
        if frac > 0:
            total += frac * ordered[port.size - whole - 1]
        cvar = total / tail_n if tail_n > 0 else var
        return el, sd, var, cvar

    def portfolio_risk(it, a):
        name = "portfolioRisk"
        need(name, a, 1, 1)
        _d, _losses, port, level = _copula_losses(name, a[0])
        el, sd, var, cvar = _tail_stats(port, level)
        risk = TableArray(
            ["EL", "Std", "VaR", "CVaR"],
            [np.array([[v]]) for v in (el, sd, var, cvar)])
        n = port.size
        se_el = sd / math.sqrt(n)
        # order-statistic VaR interval (binomial ranks)
        k = level * n
        spread = 1.96 * math.sqrt(n * level * (1 - level))
        ordered = np.sort(port)
        lo_i = max(0, int(math.floor(k - spread)) - 1)
        hi_i = min(n - 1, int(math.ceil(k + spread)) - 1)
        tail = port[port >= var]
        se_cvar = float(np.std(tail, ddof=1)
                        / math.sqrt(max(len(tail), 1))) \
            if len(tail) > 1 else 0.0
        ci = TableArray(
            ["EL", "Std", "VaR", "CVaR"],
            [np.array([[el - 1.96 * se_el],
                       [el + 1.96 * se_el]]),
             np.array([[sd], [sd]]),
             np.array([[ordered[lo_i]], [ordered[hi_i]]]),
             np.array([[cvar - 1.96 * se_cvar],
                       [cvar + 1.96 * se_cvar]])])
        return multi_out(it, [risk, ci])

    def risk_contribution(it, a):
        name = "riskContribution"
        need(name, a, 1)
        _d, losses, port, level = _copula_losses(name, a[0])
        opts = parse_nv(name, a[1:], ("VaRWindow",))
        window = opt_scalar(name, opts, "VaRWindow", 0.05)
        if window < 0:
            err(name, "VaRWindow نامنفی باشد")
        el, sd, var, cvar = _tail_stats(port, level)
        n_cp = losses.shape[1]
        el_i = np.mean(losses, axis=0)
        if sd > 0:
            std_i = np.array([
                np.cov(losses[:, i], port, ddof=1)[0, 1] / sd
                for i in range(n_cp)])
        else:
            std_i = np.zeros(n_cp)
        tail_mask = port >= var
        cvar_i = np.mean(losses[tail_mask], axis=0) \
            if np.any(tail_mask) else el_i.copy()
        # rescale tail contributions to the fractional CVaR
        if np.sum(cvar_i) != 0:
            cvar_i = cvar_i * cvar / np.sum(cvar_i)
        half = window * abs(var) if var != 0 else window
        win_mask = np.abs(port - var) <= half
        if not np.any(win_mask):
            win_mask = port >= var
        var_i = np.mean(losses[win_mask], axis=0)
        if np.sum(var_i) != 0:
            var_i = var_i * var / np.sum(var_i)
        return TableArray(
            ["ID", "EL", "Std", "VaR", "CVaR"],
            [np.arange(1, n_cp + 1).reshape(-1, 1).astype(
                float),
             el_i.reshape(-1, 1), std_i.reshape(-1, 1),
             var_i.reshape(-1, 1), cvar_i.reshape(-1, 1)])

    def confidence_bands(it, a):
        name = "confidenceBands"
        need(name, a, 1, 1)
        _d, _losses, port, level = _copula_losses(name, a[0])
        el, sd, var, cvar = _tail_stats(port, level)
        n = port.size
        ordered = np.sort(port)
        k = level * n
        spread = 1.96 * math.sqrt(n * level * (1 - level))
        lo_i = max(0, int(math.floor(k - spread)) - 1)
        hi_i = min(n - 1, int(math.ceil(k + spread)) - 1)
        tail = port[port >= var]
        se_cvar = float(np.std(tail, ddof=1)
                        / math.sqrt(max(len(tail), 1))) \
            if len(tail) > 1 else 0.0
        measures = ["EL", "Std", "VaR", "CVaR"]
        estimate = [el, sd, var, cvar]
        lower = [el - 1.96 * sd / math.sqrt(n), sd,
                 float(ordered[lo_i]),
                 cvar - 1.96 * se_cvar]
        upper = [el + 1.96 * sd / math.sqrt(n), sd,
                 float(ordered[hi_i]),
                 cvar + 1.96 * se_cvar]
        return TableArray(
            ["Measure", "Estimate", "Lower", "Upper"],
            [CellArray([[m] for m in measures]),
             np.array(estimate).reshape(-1, 1),
             np.array(lower).reshape(-1, 1),
             np.array(upper).reshape(-1, 1)])

    # ---------- backtests ----------
    def _backtest_data(name, a, with_es):
        need(name, a, 3 if with_es else 2)
        port = vec(name, a[0], "PortfolioData")
        var_data = arr(name, a[1], "VaRData")
        if var_data.shape[0] != port.size:
            err(name, "VaRData هم‌سطر PortfolioData باشد")
        es_data = None
        rest = a[2:]
        if with_es:
            es_data = arr(name, a[2], "ESData")
            if es_data.shape != var_data.shape:
                err(name, "ESData هم‌اندازهٔ VaRData باشد")
            rest = a[3:]
        return port, var_data, es_data, rest

    def _backtest_fields(name, port, var_data, es_data, opts):
        levels = vec(name, opts["VaRLevel"], "VaRLevel") \
            if "VaRLevel" in opts else np.array([0.95])
        if levels.size == 1:
            levels = np.repeat(levels, var_data.shape[1])
        if levels.size != var_data.shape[1] \
                or np.any(levels <= 0) or np.any(levels >= 1):
            err(name, "VaRLevel در (0,1) و هم‌اندازهٔ ستون‌ها "
                      "باشد")
        failures = np.sum(port[:, None] < -var_data, axis=0)
        n = port.size
        expected = n * (1.0 - levels)
        pairs = [
            ("PortfolioData", port),
            ("VaRData", var_data),
            ("VaRLevel", levels.reshape(1, -1)),
            ("Observations", float(n)),
            ("Failures", failures.astype(float)),
            ("Expected", expected),
            ("Ratio", failures / np.maximum(expected, 1e-300)),
            ("ObservedLevel", 1.0 - failures / n),
        ]
        if es_data is not None:
            pairs.insert(2, ("ESData", es_data))
            z = []
            for j in range(var_data.shape[1]):
                mask = port < -var_data[:, j]
                if np.any(es_data[:, j] == 0):
                    err(name, "ESData ناصفر باشد")
                z.append(float(np.sum(
                    port[mask] / es_data[mask, j])
                    / (n * (1.0 - levels[j])) + 1.0))
            pairs.append(("ZUnconditional", np.array(z)))
        if "PortfolioID" in opts:
            pairs.append(("PortfolioID", text_arg(
                name, opts["PortfolioID"], "PortfolioID")))
        return pairs

    def varbacktest(it, a):
        name = "varbacktest"
        port, var_data, _es, rest = _backtest_data(
            name, a, False)
        opts = parse_nv(name, rest, ("VaRLevel", "PortfolioID",
                                     "VaRID"))
        pairs = [("Type594", "varbacktest")] + \
            _backtest_fields(name, port, var_data, None, opts)
        return struct_of(pairs)

    def esbacktest(it, a):
        name = "esbacktest"
        port, var_data, es_data, rest = _backtest_data(
            name, a, True)
        opts = parse_nv(name, rest, ("VaRLevel", "PortfolioID",
                                     "VaRID"))
        pairs = [("Type594", "esbacktest")] + \
            _backtest_fields(name, port, var_data, es_data,
                             opts)
        return struct_of(pairs)

    def _esbacktest_sim(name, a, kind):
        port, var_data, es_data, rest = _backtest_data(
            name, a, True)
        # optional Distribution positional argument
        distribution = "normal"
        if rest and is_text(rest[0]) and (
                len(rest) % 2 == 1):
            distribution = text_arg(
                name, rest[0], "Distribution").lower()
            rest = rest[1:]
        opts = parse_nv(name, rest, (
            "VaRLevel", "PortfolioID", "VaRID",
            "DegreesOfFreedom", "Location", "Scale",
            "Distribution", "NumScenarios", "Seed"))
        if "Distribution" in opts and is_text(
                opts["Distribution"]):
            distribution = text_arg(
                name, opts["Distribution"],
                "Distribution").lower()
        if distribution not in ("normal", "t"):
            err(name, "Distribution برابر normal یا t باشد")
        pairs = [("Type594", kind),
                 ("Distribution", distribution)] + \
            _backtest_fields(name, port, var_data, es_data,
                             opts)
        for key in ("DegreesOfFreedom", "Location", "Scale"):
            if key in opts:
                pairs.append((key, vec(name, opts[key], key)))
        return struct_of(pairs)

    def esbacktestbysim(it, a):
        return _esbacktest_sim("esbacktestbysim", a,
                               "esbacktestbysim")

    def esbacktestbyde(it, a):
        return _esbacktest_sim("esbacktestbyde", a,
                               "esbacktestbyde")

    # ---------- insurance triangles ----------
    def _triangle(name, v):
        d = fields_of(name, v, "developmentTriangle")
        if "Type594" not in d or text_arg(
                name, d["Type594"], "Type") != \
                "developmentTriangle":
            err(name, "شیء developmentTriangle باشد")
        return d

    def _link_ratios(claims):
        n = claims.shape[0]
        ratios = np.full((n, max(n - 1, 0)), np.nan)
        for i in range(n):
            for j in range(n - 1):
                if np.isfinite(claims[i, j]) \
                        and np.isfinite(claims[i, j + 1]) \
                        and claims[i, j] != 0:
                    ratios[i, j] = claims[i, j + 1] \
                        / claims[i, j]
        return ratios

    def _selected_ratios(claims):
        ratios = _link_ratios(claims)
        out = []
        for j in range(ratios.shape[1]):
            col = ratios[np.isfinite(ratios[:, j]), j]
            out.append(float(np.mean(col)) if col.size else 1.0)
        return np.array(out)

    def _cdf_at_age(selected, tail, n):
        cdf = np.empty(n)
        for i in range(n):
            age = n - 1 - i
            cdf[i] = tail * float(np.prod(selected[age:])) \
                if age < len(selected) else tail
        return cdf

    def development_triangle(it, a):
        name = "developmentTriangle"
        need(name, a, 1)
        opts = parse_nv(name, a[1:], (
            "Origin", "Development", "Claims",
            "SelectedLinkRatio", "TailFactor"))
        claims = arr(name, a[0], "data", allow_nan=True)
        if claims.shape[0] != claims.shape[1] \
                or claims.shape[0] < 2:
            err(name, "data ماتریس مربعی مثلث توسعه باشد "
                      "(نقص D6)")
        n = claims.shape[0]
        latest = np.empty(n)
        for i in range(n):
            row = claims[i]
            finite = np.where(np.isfinite(row))[0]
            if finite.size == 0:
                err(name, "هر سطر مثلث دست‌کم یک مقدار داشته "
                          "باشد")
            latest[i] = row[finite[-1]]
        selected = vec(name, opts["SelectedLinkRatio"],
                       "SelectedLinkRatio") \
            if "SelectedLinkRatio" in opts \
            else _selected_ratios(claims)
        if selected.size != n - 1:
            err(name, "SelectedLinkRatio به طول N-1 باشد")
        tail = opt_scalar(name, opts, "TailFactor", 1.0)
        cdf_age = _cdf_at_age(selected, tail, n)
        cdf_all = np.array([
            tail * float(np.prod(selected[j:]))
            if j < n - 1 else tail for j in range(n)])
        return struct_of([
            ("Type594", "developmentTriangle"),
            ("Claims", claims),
            ("LatestDiagonal", latest),
            ("SelectedLinkRatio", selected.reshape(1, -1)),
            ("TailFactor", tail),
            ("CumulativeDevelopmentFactors",
             cdf_all.reshape(1, -1)),
            ("CDFAtAge", cdf_age)])

    def link_ratios(it, a):
        name = "linkRatios"
        need(name, a, 1, 1)
        d = _triangle(name, a[0])
        return _link_ratios(field_num(name, d, "Claims", True))

    def link_ratio_averages(it, a):
        name = "linkRatioAverages"
        need(name, a, 1, 1)
        d = _triangle(name, a[0])
        claims = field_num(name, d, "Claims", True)
        ratios = _link_ratios(claims)
        simple, volume = [], []
        for j in range(ratios.shape[1]):
            col = ratios[:, j]
            ok = np.isfinite(col)
            simple.append(float(np.mean(col[ok]))
                          if np.any(ok) else 1.0)
            den = np.sum(claims[ok, j])
            volume.append(float(
                np.sum(claims[ok, j + 1]) / den)
                if den != 0 else 1.0)
        return struct_of([
            ("SimpleAverage", np.array(simple).reshape(1, -1)),
            ("VolumeWeightedAverage",
             np.array(volume).reshape(1, -1))])

    def cdf_summary(it, a):
        name = "cdfSummary"
        need(name, a, 1, 1)
        d = _triangle(name, a[0])
        selected = field_num(
            name, d, "SelectedLinkRatio").ravel()
        cdf = field_num(
            name, d, "CumulativeDevelopmentFactors").ravel()
        sel_row = np.concatenate([selected, [1.0]])
        percent = 1.0 / cdf
        return np.vstack([sel_row, cdf, percent])

    def full_triangle(it, a):
        name = "fullTriangle"
        need(name, a, 1, 1)
        d = _triangle(name, a[0])
        claims = field_num(name, d, "Claims", True).copy()
        selected = field_num(
            name, d, "SelectedLinkRatio").ravel()
        n = claims.shape[0]
        for i in range(n):
            for j in range(1, n):
                if not np.isfinite(claims[i, j]) \
                        and np.isfinite(claims[i, j - 1]):
                    claims[i, j] = claims[i, j - 1] \
                        * selected[j - 1]
        return claims

    def _method_obj(name, a, kind, extra_names):
        need(name, a, 2 + (1 if extra_names else 0))
        rep = _triangle(name, a[0])
        paid = _triangle(name, a[1])
        latest_rep = field_num(
            name, rep, "LatestDiagonal").ravel()
        latest_paid = field_num(
            name, paid, "LatestDiagonal").ravel()
        if latest_rep.size != latest_paid.size:
            err(name, "مثلث‌های گزارش‌شده و پرداخت‌شده "
                      "هم‌اندازه باشند")
        cdf_rep = field_num(name, rep, "CDFAtAge").ravel()
        cdf_paid = field_num(name, paid, "CDFAtAge").ravel()
        ult_rep = latest_rep * cdf_rep
        ult_paid = latest_paid * cdf_paid
        pairs = [
            ("Type594", kind),
            ("ReportedTriangle", a[0]),
            ("PaidTriangle", a[1]),
            ("LatestReported", latest_rep),
            ("LatestPaid", latest_paid),
            ("CDFReported", cdf_rep),
        ]
        rest = a[2:]
        extra = None
        if extra_names:
            extra = vec(name, a[2], extra_names)
            if extra.size not in (1, latest_rep.size):
                err(name, f"{extra_names} هم‌اندازه باشد")
            extra = np.broadcast_to(
                extra, (latest_rep.size,)).astype(float)
            rest = a[3:]
        opts = parse_nv(name, rest, ("InitialClaims",))
        if kind == "chainLadder":
            ultimate = ult_rep
        elif kind == "expectedClaims":
            initial = vec(name, opts["InitialClaims"],
                          "InitialClaims") \
                if "InitialClaims" in opts \
                else 0.5 * (ult_rep + ult_paid)
            if initial.size not in (1, latest_rep.size):
                err(name, "InitialClaims هم‌اندازه باشد")
            initial = np.broadcast_to(
                initial, (latest_rep.size,)).astype(float)
            pairs.append(("EarnedPremium", extra))
            pairs.append(("InitialClaims", initial))
            ultimate = initial
        elif kind == "bornhuetterFerguson":
            pct_unrep = 1.0 - 1.0 / cdf_rep
            pairs.append(("InitialExpectedClaims", extra))
            pairs.append(("PercentUnreported", pct_unrep))
            ultimate = latest_rep + extra * pct_unrep
        elif kind == "capeCod":
            pct_unrep = 1.0 - 1.0 / cdf_rep
            used_up = extra / cdf_rep
            ratio = float(np.sum(latest_rep)
                          / np.sum(used_up)) \
                if np.sum(used_up) != 0 else 0.0
            est_expected = extra * ratio
            pairs.extend([
                ("EarnedPremium", extra),
                ("UsedUpPremium", used_up),
                ("EstimatedClaimRatios",
                 np.where(used_up != 0,
                          latest_rep / np.where(
                              used_up == 0, 1, used_up), 0.0)),
                ("ExpectedClaimRatio", ratio),
                ("EstimatedExpectedClaims", est_expected),
                ("PercentUnreported", pct_unrep),
                ("CaseOutstanding",
                 latest_rep - latest_paid),
            ])
            ultimate = latest_rep + est_expected * pct_unrep
        else:
            err(name, "روش نامعلوم است")
        pairs.append(("UltimateClaims", ultimate))
        pairs.append(("IBNRClaims", ultimate - latest_rep))
        pairs.append(("UnpaidClaims", ultimate - latest_paid))
        return struct_of(pairs)

    def chain_ladder(it, a):
        return _method_obj("chainLadder", a, "chainLadder",
                           None)

    def expected_claims(it, a):
        return _method_obj("expectedClaims", a,
                           "expectedClaims", "earnedPremium")

    def bornhuetter_ferguson(it, a):
        return _method_obj("bornhuetterFerguson", a,
                           "bornhuetterFerguson",
                           "initialExpectedClaims")

    def cape_cod(it, a):
        return _method_obj("capeCod", a, "capeCod",
                           "earnedPremium")

    def _claims_field(name, a, field):
        need(name, a, 1, 1)
        if isinstance(a[0], StructArray):
            d = fields_of(name, a[0], "شیء")
            if field in d:
                return field_num(name, d, field)
            if d.get("Type594") is not None and text_arg(
                    name, d["Type594"], "Type") == \
                    "developmentTriangle" \
                    and field == "UltimateClaims":
                latest = field_num(
                    name, d, "LatestDiagonal").ravel()
                cdf = field_num(name, d, "CDFAtAge").ravel()
                return (latest * cdf).reshape(-1, 1)
        err(name, f"شیء روش برآورد با فیلد {field} باشد")

    def ultimate_claims(it, a):
        return _claims_field("ultimateClaims", a,
                             "UltimateClaims")

    def unpaid_claims(it, a):
        return _claims_field("unpaidClaims", a,
                             "UnpaidClaims")

    def ibnr(it, a):
        return _claims_field("ibnr", a, "IBNRClaims")

    # ---------- portfolioECL ----------
    def portfolio_ecl(it, a):
        name = "portfolioECL"
        need(name, a, 3)
        pd = arr(name, a[0], "MarginalPD")
        if np.any(pd < 0) or np.any(pd > 1):
            err(name, "MarginalPD در [0,1] باشد")
        opts = parse_nv(name, a[3:], (
            "InterestRate", "ScenarioNames",
            "ScenarioProbabilities"))
        if "ScenarioProbabilities" in opts:
            err(name, "بعد سناریو در صورت عددی پشتیبانی "
                      "نمی‌شود (نقص D7)")

        def broadcast_input(v, what):
            m = arr(name, v, what)
            if m.size == 1:
                return np.full(pd.shape, m.ravel()[0])
            if m.shape == pd.shape:
                return m
            if m.shape == (pd.shape[0], 1):
                return np.broadcast_to(m, pd.shape).copy()
            if m.shape == (1, pd.shape[1]):
                return np.broadcast_to(m, pd.shape).copy()
            err(name, f"{what} با MarginalPD سازگار باشد")

        lgd = broadcast_input(a[1], "LGD")
        ead = broadcast_input(a[2], "EAD")
        if np.any(lgd < 0) or np.any(lgd > 1):
            err(name, "LGD در [0,1] باشد")
        rate = opt_scalar(name, opts, "InterestRate", 0.0)
        if rate <= -1.0:
            err(name, "InterestRate بزرگ‌تر از ‎-1 باشد")
        periods = np.arange(1, pd.shape[1] + 1)
        discount = (1.0 + rate) ** (-periods)
        ecl = pd * lgd * ead * discount
        total = float(np.sum(ecl))
        return multi_out(it, [
            np.array([[total]]),
            np.sum(ecl, axis=1).reshape(-1, 1),
            np.sum(ecl, axis=0).reshape(1, -1)])

    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("valueAtRisk", value_at_risk,
        "VaR = valueAtRisk('normal',VaRLevels)\n"
        "ارزش در معرض خطر توزیع بازده؛ زیان مثبت است و "
        "توزیع t با DegreesOfFreedom و empirical با "
        "InputData نیز هست.\n"
        "مثال: s=valueAtRisk('normal',[0.95 0.99]); s=s(2)")
    reg("expectedShortfall", expected_shortfall,
        "ES = expectedShortfall('normal',VaRLevels)\n"
        "کسری موردانتظار توزیع بازده؛ میانگین زیان دم "
        "فراتر از VaR با همان قرارداد valueAtRisk.\n"
        "مثال: s=expectedShortfall('normal',[0.95 0.99]); "
        "s=s(2)")
    reg("asrf", asrf,
        "[capital,VaR] = asrf(PD,LGD,R)\n"
        "سرمایهٔ نظارتی مدل تک‌عاملی مجانبی؛ EAD پیش‌فرض ۱ "
        "و VaRLevel پیش‌فرض 0.999 و سرمایه VaR منهای زیان "
        "موردانتظار است.\n"
        "مثال: s=asrf(0.01,0.45,0.2)", (-1, 2))
    reg("concentrationIndices", concentration_indices,
        "[ci,Lorenz] = concentrationIndices(PortfolioData)\n"
        "شاخص‌های تمرکز CR و Deciles و Gini و HH و HK و "
        "HT و TE؛ CRIndex پیش‌فرض ۱ و HKAlpha پیش‌فرض 0.5 "
        "است (نقص D1).\n"
        "مثال: ci=concentrationIndices([1 1 1 1 1]); "
        "s=ci.HH", (-1, 2))
    reg("transprob", transprob,
        "[transMat,sampleTotals,idTotals] = transprob(data)\n"
        "ماتریس گذار رتبهٔ اعتباری بر حسب درصد از دادهٔ "
        "[id date rating]؛ algorithm پیش‌فرض duration و "
        "cohort نیز هست (نقص D3).\n"
        "مثال: s=transprob([1 0 1;1 365.25 1;2 0 2;"
        "2 365.25 3]); s=s(1,1)", (-1, 3))
    reg("transprobbytotals", transprobbytotals,
        "[transMat,sampleTotals] = "
        "transprobbytotals(totals)\n"
        "احتمال گذار از ساختار totals با transInterval "
        "بر حسب سال.\n"
        "مثال: t=struct('totalsVec',[100 50],"
        "'totalsMat',[0 5;10 0],'algorithm','duration'); "
        "s=transprobbytotals(t); s=s(1,2)", (-1, 2))
    reg("transprobgrouptotals", transprobgrouptotals,
        "totalsGrouped = transprobgrouptotals(totals,edges)\n"
        "تجمیع totals در رده‌های رتبهٔ کمتر با لبه‌های "
        "groupingEdges.\n"
        "مثال: t=struct('totalsVec',[100 50 10],"
        "'totalsMat',[0 5 1;10 0 2;0 0 0],"
        "'algorithm','duration'); "
        "g=transprobgrouptotals(t,[2 3]); "
        "s=g.totalsVec(1)")
    reg("transprobprep", transprobprep,
        "prepData = transprobprep(data)\n"
        "پیش‌پردازش دادهٔ رتبهٔ [id date rating] به "
        "idStart و numericDates و numericRatings.\n"
        "مثال: p=transprobprep([2 10 3;1 0 1;1 5 2]); "
        "s=p.numericRatings(1)")
    reg("cdsbootstrap", cdsbootstrap,
        "[ProbData,HazData] = cdsbootstrap(ZeroData,"
        "MarketData,Settle)\n"
        "بوت‌استرپ منحنی احتمال نکول از اسپردهای CDS؛ "
        "RecoveryRate پیش‌فرض 0.4 است (نقص D5).\n"
        "مثال: [p,h]=cdsbootstrap([3652.5 0.02],"
        "[3652.5 120],0); s=p(1,2)", (-1, 2))
    reg("cdsprice", cdsprice,
        "Price = cdsprice(ZeroData,ProbData,Settle,"
        "Maturity,Spread)\n"
        "قیمت CDS بر حسب درصد مبلغ اسمی از اسپرد قرارداد "
        "بر حسب نقطهٔ پایه (نقص D5).\n"
        "مثال: s=cdsprice([3652.5 0.02],[3652.5 0.02],0,"
        "1826.25,100)")
    reg("cdsspread", cdsspread,
        "Spread = cdsspread(ZeroData,ProbData,Settle,"
        "Maturity)\n"
        "اسپرد سربه‌سر CDS بر حسب نقطهٔ پایه؛ نسبت پای "
        "حفاظت به RPV01 است.\n"
        "مثال: s=cdsspread([3652.5 0.02],[3652.5 0.02],0,"
        "1826.25)", (-1, 3))
    reg("cdsrpv01", cdsrpv01,
        "RPV01 = cdsrpv01(ZeroData,ProbData,Settle,"
        "Maturity)\n"
        "ارزش فعلی پرریسک یک نقطهٔ پایهٔ CDS با Period "
        "پیش‌فرض ۴ و Basis پیش‌فرض ۲.\n"
        "مثال: s=cdsrpv01([3652.5 0.02],[3652.5 0.02],0,"
        "1826.25)", (-1, 3))
    reg("creditDefaultCopula", credit_default_copula,
        "cc = creditDefaultCopula(EAD,PD,LGD,Weights)\n"
        "مدل کوپولای نکول چندعاملی؛ VaRLevel پیش‌فرض 0.95 "
        "و شبیه‌سازی با NumScenarios و Seed در سازنده است "
        "(نقص D4).\n"
        "مثال: cc=creditDefaultCopula([100;50],"
        "[0.02;0.05],[0.4;0.6],[0.5 0.5;0.3 0.7],"
        "'NumScenarios',1000,'Seed',1); "
        "s=mean(cc.PortfolioLosses)")
    reg("creditMigrationCopula", credit_migration_copula,
        "cmc = creditMigrationCopula(migrationValues,"
        "ratings,transitionMatrix,LGD,Weights)\n"
        "مدل کوپولای مهاجرت رتبه؛ ارزش ستون نکول در "
        "(1-LGD) ضرب می‌شود (نقص D4).\n"
        "مثال: cmc=creditMigrationCopula([100 90 80;"
        "100 85 70],[1;2],[0.9 0.08 0.02;0.05 0.85 0.1;"
        "0 0 1],[0.4;0.5],[0.5 0.5;0.3 0.7],"
        "'NumScenarios',1000,'Seed',1); "
        "s=mean(cmc.PortfolioValues)")
    reg("portfolioRisk", portfolio_risk,
        "[Risk,CI] = portfolioRisk(cc)\n"
        "سنجه‌های ریسک سبد EL و Std و VaR و CVaR از "
        "سناریوهای شبیه‌سازی‌شده.\n"
        "مثال: cc=creditDefaultCopula([100;50],"
        "[0.02;0.05],[0.4;0.6],[0.5 0.5;0.3 0.7],"
        "'NumScenarios',1000,'Seed',1); "
        "r=portfolioRisk(cc); s=r.EL", (-1, 2))
    reg("riskContribution", risk_contribution,
        "Contributions = riskContribution(cc)\n"
        "سهم هر طرف مقابل در EL و Std و VaR و CVaR سبد؛ "
        "VaRWindow پیش‌فرض 0.05 است.\n"
        "مثال: cc=creditDefaultCopula([100;50],"
        "[0.02;0.05],[0.4;0.6],[0.5 0.5;0.3 0.7],"
        "'NumScenarios',1000,'Seed',1); "
        "c=riskContribution(cc); s=sum(c.EL)")
    reg("confidenceBands", confidence_bands,
        "Bands = confidenceBands(cc)\n"
        "بازهٔ اطمینان سنجه‌های ریسک سبد از سناریوها.\n"
        "مثال: cc=creditDefaultCopula([100;50],"
        "[0.02;0.05],[0.4;0.6],[0.5 0.5;0.3 0.7],"
        "'NumScenarios',1000,'Seed',1); "
        "b=confidenceBands(cc); s=b.Estimate(1)")
    reg("varbacktest", varbacktest,
        "vbt = varbacktest(PortfolioData,VaRData)\n"
        "شیء بک‌تست VaR؛ VaRLevel پیش‌فرض 0.95 و شکست "
        "بازده کمتر از ‎-VaR است (نقص D8).\n"
        "مثال: v=varbacktest([0.01;-0.05;0.02],"
        "[0.03;0.03;0.03]); s=v.Failures(1)")
    reg("esbacktest", esbacktest,
        "ebt = esbacktest(PortfolioData,VaRData,ESData)\n"
        "شیء بک‌تست ES آچربی–سکلی؛ VaRLevel پیش‌فرض 0.95 "
        "و آمارهٔ ZUnconditional در فیلد است (نقص D8).\n"
        "مثال: e=esbacktest([0.01;-0.05;0.02],"
        "[0.03;0.03;0.03],[0.04;0.04;0.04]); "
        "s=e.Failures(1)")
    reg("esbacktestbysim", esbacktestbysim,
        "ebts = esbacktestbysim(PortfolioData,VaRData,"
        "ESData,Distribution)\n"
        "شیء بک‌تست ES با اطلاعات توزیع normal یا t "
        "(نقص D8).\n"
        "مثال: e=esbacktestbysim([0.01;-0.05;0.02],"
        "[0.03;0.03;0.03],[0.04;0.04;0.04],'normal'); "
        "s=e.ZUnconditional(1)")
    reg("esbacktestbyde", esbacktestbyde,
        "ebtde = esbacktestbyde(PortfolioData,VaRData,"
        "ESData,Distribution)\n"
        "شیء بک‌تست ES با چگالی توزیع؛ صورت عددی مانند "
        "esbacktestbysim است (نقص D8).\n"
        "مثال: e=esbacktestbyde([0.01;-0.05;0.02],"
        "[0.03;0.03;0.03],[0.04;0.04;0.04],'normal'); "
        "s=e.Failures(1)")
    reg("developmentTriangle", development_triangle,
        "dT = developmentTriangle(claims)\n"
        "مثلث توسعهٔ خسارت تجمعی با NaN در نیمهٔ آینده؛ "
        "SelectedLinkRatio پیش‌فرض میانگین ساده و "
        "TailFactor برابر ۱ است (نقص D6).\n"
        "مثال: d=developmentTriangle([100 150 180;"
        "120 170 nan;140 nan nan]); s=d.LatestDiagonal(1)")
    reg("chainLadder", chain_ladder,
        "cl = chainLadder(dT_reported,dT_paid)\n"
        "برآورد خسارت پرداخت‌نشده به روش نردبان زنجیره‌ای.\n"
        "مثال: r=developmentTriangle([100 150 180;"
        "120 170 nan;140 nan nan]); "
        "p=developmentTriangle([50 90 120;60 100 nan;"
        "70 nan nan]); c=chainLadder(r,p); "
        "s=sum(unpaidClaims(c))")
    reg("expectedClaims", expected_claims,
        "ec = expectedClaims(dT_reported,dT_paid,"
        "earnedPremium)\n"
        "روش خسارت موردانتظار؛ InitialClaims پیش‌فرض "
        "میانگین خسارت نهایی گزارش‌شده و پرداخت‌شده است.\n"
        "مثال: r=developmentTriangle([100 150 180;"
        "120 170 nan;140 nan nan]); "
        "p=developmentTriangle([50 90 120;60 100 nan;"
        "70 nan nan]); e=expectedClaims(r,p,[300;320;340]); "
        "s=sum(ultimateClaims(e))")
    reg("bornhuetterFerguson", bornhuetter_ferguson,
        "bf = bornhuetterFerguson(dT_reported,dT_paid,"
        "initialExpectedClaims)\n"
        "روش بورنهوتر–فرگوسن: گزارش‌شده به‌علاوهٔ سهم "
        "گزارش‌نشدهٔ خسارت موردانتظار آغازین.\n"
        "مثال: r=developmentTriangle([100 150 180;"
        "120 170 nan;140 nan nan]); "
        "p=developmentTriangle([50 90 120;60 100 nan;"
        "70 nan nan]); b=bornhuetterFerguson(r,p,"
        "[200;210;220]); s=sum(ibnr(b))")
    reg("capeCod", cape_cod,
        "cc = capeCod(dT_reported,dT_paid,earnedPremium)\n"
        "روش کیپ‌کد: نسبت خسارت موردانتظار از حق‌بیمهٔ "
        "مصرف‌شدهٔ خود مثلث برآورد می‌شود.\n"
        "مثال: r=developmentTriangle([100 150 180;"
        "120 170 nan;140 nan nan]); "
        "p=developmentTriangle([50 90 120;60 100 nan;"
        "70 nan nan]); c=capeCod(r,p,[300;320;340]); "
        "s=c.ExpectedClaimRatio")
    reg("linkRatios", link_ratios,
        "ratios = linkRatios(dT)\n"
        "عوامل سن‌به‌سن مثلث توسعه؛ خانهٔ آینده NaN است "
        "(نقص D6).\n"
        "مثال: d=developmentTriangle([100 150 180;"
        "120 170 nan;140 nan nan]); s=linkRatios(d); "
        "s=s(1,1)")
    reg("linkRatioAverages", link_ratio_averages,
        "averages = linkRatioAverages(dT)\n"
        "میانگین ساده و حجم‌وزنی عوامل سن‌به‌سن.\n"
        "مثال: d=developmentTriangle([100 150 180;"
        "120 170 nan;140 nan nan]); "
        "a=linkRatioAverages(d); s=a.SimpleAverage(1)")
    reg("cdfSummary", cdf_summary,
        "summary = cdfSummary(dT)\n"
        "سطرهای عامل منتخب و CDF تا نهایی و درصد خسارت "
        "کل (نقص D6).\n"
        "مثال: d=developmentTriangle([100 150 180;"
        "120 170 nan;140 nan nan]); s=cdfSummary(d); "
        "s=s(2,1)")
    reg("ultimateClaims", ultimate_claims,
        "ultimate = ultimateClaims(obj)\n"
        "خسارت نهایی پیش‌بینی‌شدهٔ مثلث توسعه یا شیء روش "
        "برآورد.\n"
        "مثال: d=developmentTriangle([100 150 180;"
        "120 170 nan;140 nan nan]); "
        "s=sum(ultimateClaims(d))")
    reg("unpaidClaims", unpaid_claims,
        "unpaid = unpaidClaims(obj)\n"
        "برآورد خسارت پرداخت‌نشدهٔ شیء روش برآورد.\n"
        "مثال: r=developmentTriangle([100 150 180;"
        "120 170 nan;140 nan nan]); "
        "p=developmentTriangle([50 90 120;60 100 nan;"
        "70 nan nan]); s=sum(unpaidClaims(chainLadder(r,p)))")
    reg("ibnr", ibnr,
        "ibnrClaims = ibnr(obj)\n"
        "خسارت واقع‌شدهٔ گزارش‌نشدهٔ شیء روش برآورد.\n"
        "مثال: r=developmentTriangle([100 150 180;"
        "120 170 nan;140 nan nan]); "
        "p=developmentTriangle([50 90 120;60 100 nan;"
        "70 nan nan]); s=sum(ibnr(chainLadder(r,p)))")
    reg("fullTriangle", full_triangle,
        "full = fullTriangle(dT)\n"
        "مثلث توسعهٔ کامل با نیمهٔ آیندهٔ پیش‌بینی‌شده.\n"
        "مثال: d=developmentTriangle([100 150 180;"
        "120 170 nan;140 nan nan]); s=fullTriangle(d); "
        "s=s(3,3)")
    reg("portfolioECL", portfolio_ecl,
        "[totalECL,idECL,periodECL] = portfolioECL("
        "MarginalPD,LGD,EAD)\n"
        "زیان اعتباری موردانتظار عمر سبد از PD حاشیه‌ای و "
        "LGD و EAD با InterestRate تنزیل (نقص D7).\n"
        "مثال: s=portfolioECL([0.01 0.02],[0.4 0.4],"
        "[1000 900],'InterestRate',0.05)", (-1, 3))
    return S
