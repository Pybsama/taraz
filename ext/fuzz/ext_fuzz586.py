"""گام ۵۸۶ — ماندهٔ مستند Financial Toolbox: بهینه‌سازی سبد
(Portfolio و PortfolioCVaR و PortfolioMAD) (لاین ۲).

هستهٔ مالی پیش‌تر پوشش یافته بود (گام ۴۴۲ و ۴۴۵: بلک-شولز و
اوراق و جریان نقدی) و دوباره ساخته نشد؛ خانوادهٔ بهینه‌سازی
سبد به‌کلی غایب بود: در آغاز این لاین ۴٬۶۱۷ builtin بود و هر
سی‌وچهار نام این گام غایب بودند. این گام می‌سازد: Portfolio و
PortfolioCVaR و PortfolioMAD و setAssetList و setInitPort و
setDefaultConstraints و setAssetMoments و setBounds و setBudget
و setEquality و setInequality و setTurnover و
setOneWayTurnover و setMinMaxNumAssets و setProbabilityLevel و
setScenarios و getBounds و getBudget و getScenarios و
getAssetMoments و checkFeasibility و estimateBounds و
estimateAssetMoments و estimateScenarioMoments و
estimatePortReturn و estimatePortRisk و estimatePortStd و
estimatePortVaR و estimatePortMoments و estimateFrontier و
estimateFrontierByReturn و estimateFrontierByRisk و
estimateFrontierLimits و estimateMaxSharpeRatio.

قراردادها از صفحه‌های رسمی MathWorks خوانده شد: شیء Portfolio
میانگین-واریانس مارکویتز با AssetMean و AssetCovar و
RiskFreeRate؛ PortfolioCVaR با سناریوهای سطری (هر سطر یک
سناریو) و ProbabilityLevel و ریسک CVaR در سطح احتمال؛
PortfolioMAD با ریسک میانگین انحراف مطلق از میانگین؛
setDefaultConstraints یعنی وزن نامنفی و مجموع یک (کران پایین
صفر و بودجهٔ یک، کران بالا ضمنی)؛ setBounds با BoundType از
Simple و Conditional (نیمه‌پیوسته: صفر یا میان دو کران)؛
setBudget و setEquality و setInequality و setTurnover و
setOneWayTurnover و setMinMaxNumAssets قیدهای خطی و گردش و
کاردینالیتی؛ estimateFrontier با NumPorts پیش‌فرض ۱۰؛
estimateFrontierLimits با Choice از Both و Min و Max؛
estimateFrontierByReturn و estimateFrontierByRisk با هدف‌های
بازده و ریسک؛ estimateMaxSharpeRatio با RiskFreeRate پیش‌فرض
صفر؛ estimatePortMoments خروجی [ریسک، بازده]؛ و خروجی‌های
[pwgt,pbuy,psell] در برآوردگرهای مرز. فرمول CVaR از
Rockafellar-Uryasev و MAD از Konno-Yamazaki و شارپ از تبدیل
Charnes-Cooper است؛ حل QP میانگین-واریانس با نقطهٔ درونی
پریمال-دوگان Mehrotra و پولیش برابری و LPها با HiGHS (scipy) و کاردینالیتی و Conditional با
شمارش زیرمجموعهٔ دقیق. انحراف‌ها در fuzz586-fa.md کاتالوگ
D1 تا D8 دارند. ثبت با glob خودکار ext_*.py در mr.py است؛
mr.py و aot.py دست نخوردند و هیچ نام موجودی override نمی‌شود.
"""

import itertools
import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    multi_out = H["multi_out"]
    name_value = H["name_value"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    StringArray = H["StringArray"]
    cat = "مالی و سبد"

    _lp = [None]

    def linprog():
        if _lp[0] is None:
            from scipy.optimize import linprog as _f
            _lp[0] = _f
        return _lp[0]

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def need(name, a, lo, hi=None):
        if len(a) < lo or (hi is not None and len(a) > hi):
            err(name, "شمار ورودی‌ها نادرست است")

    EMPTY = np.empty((0, 0))
    FIELDS = ["Class", "Name", "NumAssets", "AssetList",
              "InitPort", "AssetMean", "AssetCovar",
              "Scenarios", "NumScenarios", "ProbabilityLevel",
              "RiskFreeRate", "BuyCost", "SellCost",
              "LowerBound", "UpperBound", "BoundType",
              "LowerBudget", "UpperBudget", "AInequality",
              "bInequality", "AEquality", "bEquality",
              "Turnover", "BuyTurnover", "SellTurnover",
              "MinNumAssets", "MaxNumAssets"]
    CLASSES = ("Portfolio", "PortfolioCVaR", "PortfolioMAD")

    def is_empty(v):
        return v is None or (isinstance(v, np.ndarray)
                             and v.size == 0)

    def arr(name, v, what="ورودی"):
        if text_of(v) is not None or isinstance(
                v, (StructArray, CellArray, StringArray)):
            err(name, f"{what} آرایهٔ عددی باشد")
        a = as_array(v)
        if not isinstance(a, np.ndarray) or a.ndim < 2:
            err(name, f"{what} آرایهٔ عددی باشد")
        if np.iscomplexobj(a):
            if np.any(a.imag != 0):
                err(name, f"{what} حقیقی باشد")
            a = a.real
        return a.astype(float)

    def scalar(name, v, what):
        a = arr(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر باشد")
        return float(a.ravel()[0])

    def vec(name, v, what):
        a = arr(name, v, what)
        if min(a.shape) != 1:
            err(name, f"{what} بردار باشد")
        return a.ravel().astype(float)

    def text_arg(name, v, what="ورودی"):
        t = v if isinstance(v, str) else text_of(v)
        if t is None:
            err(name, f"{what} رشته باشد")
        return str(t)

    def cell_texts(name, v, what):
        if isinstance(v, CellArray):
            r, c = v.shape
            return [text_arg(name, v.data[i][j], what)
                    for j in range(c) for i in range(r)]
        if isinstance(v, StringArray):
            return [str(x) for row in v.data for x in row]
        return [text_arg(name, v, what)]

    def col(v):
        return np.asarray(v, dtype=float).reshape(-1, 1)

    def row(v):
        return np.asarray(v, dtype=float).reshape(1, -1)

    def one(x):
        return np.array([[float(x)]])

    # ---------- portfolio object (struct) ----------
    def blank(cls):
        f = {k: EMPTY.copy() for k in FIELDS}
        f["Class"] = cls
        if cls in ("PortfolioCVaR", "PortfolioMAD"):
            f["ProbabilityLevel"] = one(0.95)
        return f

    def copy_f(f):
        out = {}
        for k, v in f.items():
            if isinstance(v, np.ndarray):
                out[k] = v.copy()
            elif isinstance(v, CellArray):
                out[k] = CellArray(
                    [[x for x in r] for r in v.data])
            else:
                out[k] = v
        return out

    def wrap(f):
        return StructArray(FIELDS, [[f]])

    def port_of(name, v, kinds=None):
        if not (isinstance(v, StructArray)
                and v.shape == (1, 1)):
            err(name, "ورودی نخست شیء سبد باشد")
        f = v.data[0][0]
        if f.get("Class") not in CLASSES:
            err(name, "ورودی نخست شیء سبد باشد")
        if kinds is not None and f["Class"] not in kinds:
            err(name, "این تابع برای " + " و ".join(kinds)
                + " است")
        return copy_f(f)

    def num_assets(f):
        v = f["NumAssets"]
        return None if is_empty(v) else int(
            float(np.asarray(v).ravel()[0]))

    def set_num(name, f, n):
        cur = num_assets(f)
        if cur is not None and cur != n:
            err(name, f"شمار دارایی‌ها {cur} است نه {n}")
        f["NumAssets"] = one(n)

    def expand(name, f, v, what, allow_inf=True):
        """Scalar/vector property expanded to NumAssets."""
        x = vec(name, v, what)
        n = num_assets(f)
        if x.size == 1 and n is not None:
            x = np.full(n, x[0])
        elif n is None:
            if x.size > 1:
                set_num(name, f, x.size)
        elif x.size != n:
            err(name, f"{what} باید {n} عنصر داشته باشد")
        if not allow_inf and not np.all(np.isfinite(x)):
            err(name, f"{what} متناهی باشد")
        return x

    def bound_types(name, f):
        v = f["BoundType"]
        n = num_assets(f)
        if is_empty(v):
            return ["Simple"] * (n or 0)
        if isinstance(v, CellArray):
            items = cell_texts(name, v, "BoundType")
        else:
            items = [str(v)]
        items = [t.strip().capitalize() for t in items]
        for t in items:
            if t not in ("Simple", "Conditional"):
                err(name, "BoundType از Simple و Conditional"
                    " باشد")
        if len(items) == 1 and n is not None:
            items = items * n
        return items

    def apply_prop(name, f, key, value):
        cls = f["Class"]
        if key in ("GroupMatrix", "LowerGroup", "UpperGroup",
                   "GroupA", "GroupB", "LowerRatio",
                   "UpperRatio", "ConditionalBudgetThreshold",
                   "ConditionalUpperBudget"):
            err(name, "قید گروهی در این ماژول پشتیبانی "
                "نمی‌شود")
        if key == "Name":
            f["Name"] = text_arg(name, value, "Name")
        elif key == "NumAssets":
            x = scalar(name, value, key)
            if x < 1 or x != int(x):
                err(name, "NumAssets عدد صحیح مثبت باشد")
            set_num(name, f, int(x))
        elif key == "AssetList":
            items = cell_texts(name, value, key)
            set_num(name, f, len(items))
            f["AssetList"] = CellArray([[x] for x in items])
        elif key == "InitPort":
            x = vec(name, value, key)
            if x.size > 1:
                set_num(name, f, x.size)
            f["InitPort"] = col(x)
        elif key == "AssetMean":
            x = vec(name, value, key)
            set_num(name, f, x.size)
            if not np.all(np.isfinite(x)):
                err(name, "AssetMean متناهی باشد")
            f["AssetMean"] = col(x)
        elif key == "AssetCovar":
            a = arr(name, value, key)
            if a.shape[0] != a.shape[1]:
                err(name, "AssetCovar مربعی باشد")
            set_num(name, f, a.shape[0])
            if not np.all(np.isfinite(a)):
                err(name, "AssetCovar متناهی باشد")
            if np.max(np.abs(a - a.T)) > 1e-10 * max(
                    1.0, np.max(np.abs(a))):
                err(name, "AssetCovar متقارن باشد")
            a = 0.5 * (a + a.T)
            if np.min(np.linalg.eigvalsh(a)) < -1e-10 * max(
                    1.0, np.max(np.abs(a))):
                err(name, "AssetCovar نیمه‌معین مثبت باشد")
            f["AssetCovar"] = a
        elif key == "Scenarios":
            if cls == "Portfolio":
                err(name, "Scenarios برای PortfolioCVaR و "
                    "PortfolioMAD است")
            a = arr(name, value, key)
            if a.shape[0] < 1 or a.shape[1] < 1:
                err(name, "Scenarios ماتریس سناریو باشد")
            if not np.all(np.isfinite(a)):
                err(name, "Scenarios متناهی باشد")
            set_num(name, f, a.shape[1])
            f["Scenarios"] = a
            f["NumScenarios"] = one(a.shape[0])
        elif key == "ProbabilityLevel":
            if cls == "Portfolio":
                err(name, "ProbabilityLevel برای "
                    "PortfolioCVaR و PortfolioMAD است")
            x = scalar(name, value, key)
            if not 0.0 < x < 1.0:
                err(name, "ProbabilityLevel میان 0 و 1 باشد")
            f["ProbabilityLevel"] = one(x)
        elif key == "RiskFreeRate":
            f["RiskFreeRate"] = one(
                scalar(name, value, key))
        elif key in ("BuyCost", "SellCost"):
            x = expand(name, f, value, key,
                       allow_inf=False)
            if np.any(x < 0):
                err(name, f"{key} نامنفی باشد")
            f[key] = col(x)
        elif key in ("LowerBound", "UpperBound"):
            f[key] = col(expand(name, f, value, key))
        elif key == "BoundType":
            if isinstance(value, (CellArray, StringArray)):
                items = cell_texts(name, value, key)
                f["BoundType"] = CellArray(
                    [[t] for t in items])
            else:
                f["BoundType"] = text_arg(name, value, key)
            bound_types(name, f)
        elif key in ("LowerBudget", "UpperBudget"):
            f[key] = one(scalar(name, value, key))
        elif key in ("AInequality", "AEquality"):
            a = arr(name, value, key)
            n = num_assets(f)
            if n is not None and a.shape[1] != n:
                err(name, f"{key} باید {n} ستون داشته باشد")
            f[key] = a
        elif key in ("bInequality", "bEquality"):
            f[key] = col(vec(name, value, key))
        elif key in ("Turnover", "BuyTurnover",
                     "SellTurnover"):
            x = scalar(name, value, key)
            if x < 0:
                err(name, f"{key} نامنفی باشد")
            f[key] = one(x)
        elif key in ("MinNumAssets", "MaxNumAssets"):
            if is_empty(value):
                f[key] = EMPTY.copy()
            else:
                x = scalar(name, value, key)
                if x < 0 or x != int(x):
                    err(name, f"{key} عدد صحیح نامنفی باشد")
                f[key] = one(int(x))
        else:
            err(name, f"ویژگی '{key}' شناخته نیست")

    PROPS = [k for k in FIELDS if k not in
             ("Class", "NumScenarios")] + [
        "GroupMatrix", "LowerGroup", "UpperGroup",
        "GroupA", "GroupB", "LowerRatio", "UpperRatio",
        "ConditionalBudgetThreshold",
        "ConditionalUpperBudget"]

    def make_ctor(cls):
        def ctor(it, a):
            name = cls
            f = blank(cls)
            rest = list(a)
            if rest and isinstance(rest[0], StructArray):
                f = port_of(name, rest[0], kinds=(cls,))
                rest = rest[1:]
            if rest:
                opts = name_value(name, rest, PROPS)
                for k, v in opts.items():
                    apply_prop(name, f, k, v)
            return wrap(f)
        return ctor

    # ---------- moments / risk / return ----------
    def scenarios_of(name, f):
        if is_empty(f["Scenarios"]):
            err(name, "سناریو تنظیم نشده است؛ setScenarios")
        return np.asarray(f["Scenarios"], dtype=float)

    def mu_of(name, f):
        if not is_empty(f["AssetMean"]):
            return np.asarray(f["AssetMean"],
                              dtype=float).ravel()
        S = scenarios_of(name, f)
        return S.mean(axis=0)

    def sigma_of(name, f):
        if not is_empty(f["AssetCovar"]):
            return np.asarray(f["AssetCovar"], dtype=float)
        S = scenarios_of(name, f)
        if S.shape[0] < 2:
            err(name, "برای کوواریانس دست‌کم دو سناریو لازم"
                " است")
        return np.cov(S, rowvar=False, ddof=1).reshape(
            S.shape[1], S.shape[1])

    def init_vec(name, f):
        n = num_assets(f)
        if n is None:
            err(name, "شمار دارایی‌ها معلوم نیست")
        if is_empty(f["InitPort"]):
            return np.zeros(n)
        x = np.asarray(f["InitPort"], dtype=float).ravel()
        if x.size == 1:
            return np.full(n, x[0])
        if x.size != n:
            err(name, "InitPort با شمار دارایی‌ها نمی‌خواند")
        return x

    def weights_of(name, f, v):
        W = arr(name, v, "pwgt")
        n = num_assets(f)
        if n is None:
            err(name, "شمار دارایی‌ها معلوم نیست")
        if W.shape[0] != n:
            err(name, f"pwgt باید {n} سطر داشته باشد")
        if not np.all(np.isfinite(W)):
            err(name, "pwgt متناهی باشد")
        return W

    def net_return(name, f, W):
        mu = mu_of(name, f)
        ret = mu @ W
        init = init_vec(name, f)
        if not is_empty(f["BuyCost"]):
            c = expand(name, f, f["BuyCost"], "BuyCost")
            ret = ret - c @ np.maximum(W - init[:, None], 0)
        if not is_empty(f["SellCost"]):
            c = expand(name, f, f["SellCost"], "SellCost")
            ret = ret - c @ np.maximum(init[:, None] - W, 0)
        return ret

    def cvar_of_losses(losses, alpha):
        # Rockafellar-Uryasev exact empirical CVaR
        L = np.sort(np.asarray(losses, dtype=float))
        T = L.size
        # min_t t + sum(max(L-t,0))/((1-alpha) T); candidates
        # are the order statistics; suffix sums give each.
        suffix = np.concatenate(
            [np.cumsum(L[::-1])[::-1], [0.0]])
        idx = np.arange(T)
        vals = L + (suffix[idx] - (T - idx) * L) / (
            (1.0 - alpha) * T)
        return float(np.min(vals))

    def risk_of(name, f, W):
        cls = f["Class"]
        if cls == "Portfolio":
            Sig = sigma_of(name, f)
            var = np.sum(W * (Sig @ W), axis=0)
            return np.sqrt(np.maximum(var, 0.0))
        S = scenarios_of(name, f)
        R = S @ W
        if cls == "PortfolioMAD":
            return np.mean(np.abs(R - R.mean(axis=0)),
                           axis=0)
        alpha = float(np.asarray(
            f["ProbabilityLevel"]).ravel()[0])
        return np.array([cvar_of_losses(-R[:, j], alpha)
                         for j in range(W.shape[1])])

    def std_of(name, f, W):
        if f["Class"] == "Portfolio":
            return risk_of(name, f, W)
        S = scenarios_of(name, f)
        if S.shape[0] < 2:
            err(name, "برای انحراف معیار دست‌کم دو سناریو"
                " لازم است")
        return np.std(S @ W, axis=0, ddof=1)

    def var_of(name, f, W):
        if f["Class"] == "Portfolio":
            err(name, "estimatePortVaR برای PortfolioCVaR و "
                "PortfolioMAD است")
        S = scenarios_of(name, f)
        alpha = float(np.asarray(
            f["ProbabilityLevel"]).ravel()[0])
        R = S @ W
        out = []
        for j in range(W.shape[1]):
            L = np.sort(-R[:, j])
            k = min(L.size, max(1, math.ceil(alpha * L.size)))
            out.append(L[k - 1])
        return np.array(out)

    # ---------- solvers ----------
    def run_lp(name, c, A_ub, b_ub, A_eq, b_eq, bounds):
        res = linprog()(c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq,
                        b_eq=b_eq, bounds=bounds,
                        method="highs")
        if res.status == 2:
            err(name, "مسئلهٔ سبد ناشدنی است")
        if not res.success:
            err(name, f"حل LP ناکام ماند: {res.message}")
        return res.x, float(res.fun)

    def solve_qp(name, G, a, A_eq, b_eq, A_ub, b_ub, bounds):
        """Primal-dual interior-point QP (Mehrotra) with an
        equality polish: min 1/2 x'Gx + a'x subject to
        A_eq x = b_eq, A_ub x <= b_ub and bounds."""
        m = G.shape[0]
        G = 0.5 * (G + G.T)
        scale = max(1.0, float(np.max(np.abs(G))))
        G = G + (1e-13 * scale) * np.eye(m)
        rows, rhs = [], []
        if A_ub is not None and len(A_ub):
            rows.extend(list(A_ub)); rhs.extend(list(b_ub))
        for i, (lo, hi) in enumerate(bounds):
            e = np.zeros(m); e[i] = 1.0
            if hi is not None and np.isfinite(hi):
                rows.append(e); rhs.append(hi)
            if lo is not None and np.isfinite(lo):
                rows.append(-e); rhs.append(-lo)
        A = np.array(rows) if rows else np.zeros((0, m))
        b = np.array(rhs)
        Ae = A_eq if A_eq is not None else np.zeros((0, m))
        be = b_eq if b_eq is not None else np.zeros(0)
        # feasible start from LP, then interiorise it by
        # maximising the minimum slack (Chebyshev-style)
        x, _ = run_lp(name, a, A_ub, b_ub, A_eq, b_eq,
                      bounds)
        if A.shape[0] == 0:
            K = np.block([[G, Ae.T],
                          [Ae, np.zeros((len(Ae), len(Ae)))]])
            sol, *_ = np.linalg.lstsq(
                K, np.concatenate([-a, be]), rcond=None)
            return sol[:m]
        try:
            Aub2 = np.hstack([A, np.ones((A.shape[0], 1))])
            Aeq2 = np.hstack([Ae, np.zeros((len(Ae), 1))]) \
                if len(Ae) else None
            xc, _ = run_lp(name, np.concatenate(
                [np.zeros(m), [-1.0]]), Aub2, b, Aeq2,
                be if len(Ae) else None,
                [(None, None)] * (m + 1))
            if np.all(A @ xc[:m] < b):
                x = xc[:m]
        except EvalError:
            pass
        s = np.maximum(b - A @ x, 1e-8)
        lam = np.maximum(1e-4, 0.1 / np.maximum(s, 1e-8))
        lam = np.minimum(lam, 1e4)
        nu = np.zeros(len(Ae))
        for _ in range(200):
            rd = G @ x + a + A.T @ lam + Ae.T @ nu
            rp = A @ x + s - b
            re = Ae @ x - be
            mu = float(s @ lam) / len(s)
            if mu < 1e-13 and np.max(np.abs(rd)) < 1e-11 \
                    and np.max(np.abs(rp)) < 1e-11 \
                    and (not len(re)
                         or np.max(np.abs(re)) < 1e-11):
                break

            def newton(target):
                # target: vector for S dlam + Lam ds =
                # target - S Lam
                d = lam / s
                M = G + A.T @ (d[:, None] * A)
                rhs_x = -rd - A.T @ (
                    (target - s * lam + lam * rp) / s)
                K = np.block(
                    [[M, Ae.T],
                     [Ae, np.zeros((len(Ae), len(Ae)))]])
                try:
                    sol = np.linalg.solve(
                        K, np.concatenate([rhs_x, -re]))
                except np.linalg.LinAlgError:
                    sol, *_ = np.linalg.lstsq(
                        K, np.concatenate([rhs_x, -re]),
                        rcond=None)
                dx = sol[:m]; dnu = sol[m:]
                ds = -rp - A @ dx
                dlam = (target - s * lam
                        - lam * ds) / s
                return dx, ds, dlam, dnu

            def steps(ds, dlam):
                eta = min(0.999, max(0.95, 1.0 - mu))
                tp = td = 1.0
                neg = ds < 0
                if np.any(neg):
                    tp = min(tp, float(np.min(
                        -s[neg] / ds[neg])))
                neg = dlam < 0
                if np.any(neg):
                    td = min(td, float(np.min(
                        -lam[neg] / dlam[neg])))
                return eta * tp, eta * td

            dx, ds, dlam, dnu = newton(np.zeros(len(s)))
            tp, td = steps(ds, dlam)
            mu_aff = float((s + tp * ds)
                           @ (lam + td * dlam)) / len(s)
            sigma = (mu_aff / mu) ** 3 if mu > 0 else 0.0
            target = sigma * mu - ds * dlam
            dx, ds, dlam, dnu = newton(target)
            tp, td = steps(ds, dlam)
            x = x + tp * dx
            s = np.maximum(s + tp * ds, 1e-16)
            lam = np.maximum(lam + td * dlam, 1e-16)
            nu = nu + td * dnu
        # polish: active inequalities as equalities
        act = [i for i in range(A.shape[0])
               if s[i] < 1e-7 or lam[i] > s[i]]
        # keep a linearly independent subset with equalities
        basis = list(Ae); rank = np.linalg.matrix_rank(
            np.array(basis)) if basis else 0
        keep = []
        for i in act:
            trial = basis + [A[i]]
            r = np.linalg.matrix_rank(np.array(trial))
            if r > rank:
                keep.append(i); basis = trial; rank = r
        Aw = A[keep] if keep else np.zeros((0, m))
        bw = b[keep] if keep else np.zeros(0)
        K = np.block([[G, Ae.T, Aw.T],
                      [Ae, np.zeros((len(Ae), len(Ae))),
                       np.zeros((len(Ae), len(keep)))],
                      [Aw, np.zeros((len(keep), len(Ae))),
                       np.zeros((len(keep), len(keep)))]])
        sol, *_ = np.linalg.lstsq(
            K, np.concatenate([-a, be, bw]), rcond=None)
        xp = sol[:m]
        lam_p = sol[m + len(Ae):]
        obj = lambda z: 0.5 * z @ G @ z + a @ z
        if np.all(A @ xp <= b + 1e-9) and (
                not len(Ae)
                or np.max(np.abs(Ae @ xp - be)) < 1e-9) \
                and (not len(lam_p)
                     or np.min(lam_p) >= -1e-7) \
                and obj(xp) <= obj(x) + 1e-10:
            return xp
        return x

    def constraint_rows(name, f, n):
        """Bounds/budget/linear rows in w-space."""
        lb = np.full(n, -np.inf); ub = np.full(n, np.inf)
        if not is_empty(f["LowerBound"]):
            lb = expand(name, f, f["LowerBound"],
                        "LowerBound")
        if not is_empty(f["UpperBound"]):
            ub = expand(name, f, f["UpperBound"],
                        "UpperBound")
        Aeq, beq, Aub, bub = [], [], [], []
        if not is_empty(f["LowerBudget"]) or not is_empty(
                f["UpperBudget"]):
            lo = -np.inf if is_empty(f["LowerBudget"]) \
                else float(np.asarray(
                    f["LowerBudget"]).ravel()[0])
            hi = np.inf if is_empty(f["UpperBudget"]) \
                else float(np.asarray(
                    f["UpperBudget"]).ravel()[0])
            if lo == hi:
                Aeq.append(np.ones(n)); beq.append(lo)
            else:
                if np.isfinite(hi):
                    Aub.append(np.ones(n)); bub.append(hi)
                if np.isfinite(lo):
                    Aub.append(-np.ones(n)); bub.append(-lo)
        if not is_empty(f["AEquality"]):
            A = np.asarray(f["AEquality"], dtype=float)
            bv = np.asarray(f["bEquality"],
                            dtype=float).ravel()
            if A.shape != (bv.size, n):
                err(name, "AEquality و bEquality نمی‌خوانند")
            Aeq.extend(list(A)); beq.extend(list(bv))
        if not is_empty(f["AInequality"]):
            A = np.asarray(f["AInequality"], dtype=float)
            bv = np.asarray(f["bInequality"],
                            dtype=float).ravel()
            if A.shape != (bv.size, n):
                err(name, "AInequality و bInequality "
                    "نمی‌خوانند")
            Aub.extend(list(A)); bub.extend(list(bv))
        return lb, ub, Aeq, beq, Aub, bub

    def subsets_for(name, f, n):
        """None, or list of held-asset index tuples."""
        types = bound_types(name, f)
        cond = any(t == "Conditional" for t in types)
        mn = None if is_empty(f["MinNumAssets"]) else int(
            float(np.asarray(f["MinNumAssets"]).ravel()[0]))
        mx = None if is_empty(f["MaxNumAssets"]) else int(
            float(np.asarray(f["MaxNumAssets"]).ravel()[0]))
        if not cond and mn is None and mx is None:
            return None
        lo = mn if mn is not None else 0
        hi = mx if mx is not None else n
        if lo > hi or hi < 0 or lo > n:
            err(name, "MinNumAssets و MaxNumAssets ناسازگارند")
        subs = []
        for k in range(max(lo, 0), min(hi, n) + 1):
            subs.extend(itertools.combinations(range(n), k))
            if len(subs) > 20000:
                err(name, "شمارش زیرمجموعهٔ کاردینالیتی "
                    "بیش از حد بزرگ است")
        return subs

    def solve_once(name, f, mode, target=None, subset=None):
        """One (sub)problem. Returns (w, objective) where
        objective is risk for minrisk modes, net return for
        maxreturn modes, coordinate for coord mode."""
        n = num_assets(f)
        if n is None:
            err(name, "شمار دارایی‌ها معلوم نیست")
        cls = f["Class"]
        mu = mu_of(name, f)
        lb, ub, Aeq, beq, Aub, bub = constraint_rows(
            name, f, n)
        types = bound_types(name, f)
        if subset is not None:
            held = set(subset)
            for i in range(n):
                if i not in held:
                    lb[i] = ub[i] = 0.0
                elif types[i] == "Conditional":
                    pass  # lb/ub already the conditional box
        elif any(t == "Conditional" for t in types):
            err(name, "قید Conditional نیازمند شمارش است")
        init = init_vec(name, f)
        has_cost = not (is_empty(f["BuyCost"])
                        and is_empty(f["SellCost"]))
        has_turn = not (is_empty(f["Turnover"])
                        and is_empty(f["BuyTurnover"])
                        and is_empty(f["SellTurnover"]))
        need_aux = has_cost or has_turn
        # variable layout: w | buy sell | risk aux
        off_buy = n
        off_risk = n + (2 * n if need_aux else 0)
        if cls == "PortfolioCVaR":
            S = scenarios_of(name, f); T = S.shape[0]
            nvar = off_risk + 1 + T
        elif cls == "PortfolioMAD":
            S = scenarios_of(name, f); T = S.shape[0]
            nvar = off_risk + T
        else:
            S = None; T = 0; nvar = off_risk
        bounds = [(None if not np.isfinite(lb[i]) else lb[i],
                   None if not np.isfinite(ub[i]) else ub[i])
                  for i in range(n)]
        bounds += [(0.0, None)] * (nvar - n)
        if cls == "PortfolioCVaR":
            bounds[off_risk] = (None, None)  # VaR level t
        rows_eq = [np.concatenate([r, np.zeros(nvar - n)])
                   for r in Aeq]
        rhs_eq = list(beq)
        rows_ub = [np.concatenate([r, np.zeros(nvar - n)])
                   for r in Aub]
        rhs_ub = list(bub)

        def unit(i, coef=1.0):
            e = np.zeros(nvar); e[i] = coef; return e

        if need_aux:
            for i in range(n):
                # buy_i >= w_i - init_i ; sell_i >= init_i-w_i
                r = unit(i) - unit(off_buy + i)
                rows_ub.append(r); rhs_ub.append(init[i])
                r = -unit(i) - unit(off_buy + n + i)
                rows_ub.append(r); rhs_ub.append(-init[i])
            if not is_empty(f["Turnover"]):
                r = np.zeros(nvar)
                r[off_buy:off_buy + 2 * n] = 1.0
                rows_ub.append(r)
                rhs_ub.append(float(np.asarray(
                    f["Turnover"]).ravel()[0]))
            if not is_empty(f["BuyTurnover"]):
                r = np.zeros(nvar)
                r[off_buy:off_buy + n] = 1.0
                rows_ub.append(r)
                rhs_ub.append(float(np.asarray(
                    f["BuyTurnover"]).ravel()[0]))
            if not is_empty(f["SellTurnover"]):
                r = np.zeros(nvar)
                r[off_buy + n:off_buy + 2 * n] = 1.0
                rows_ub.append(r)
                rhs_ub.append(float(np.asarray(
                    f["SellTurnover"]).ravel()[0]))
        # net return linear form
        ret_c = np.zeros(nvar); ret_c[:n] = mu
        if has_cost:
            if not is_empty(f["BuyCost"]):
                ret_c[off_buy:off_buy + n] -= expand(
                    name, f, f["BuyCost"], "BuyCost")
            if not is_empty(f["SellCost"]):
                ret_c[off_buy + n:off_buy + 2 * n] -= expand(
                    name, f, f["SellCost"], "SellCost")
        # risk linear form (LP classes)
        risk_c = None
        if cls == "PortfolioCVaR":
            alpha = float(np.asarray(
                f["ProbabilityLevel"]).ravel()[0])
            risk_c = np.zeros(nvar)
            risk_c[off_risk] = 1.0
            risk_c[off_risk + 1:] = 1.0 / ((1 - alpha) * T)
            for t in range(T):
                # u_t >= -S_t w - t_var
                r = np.zeros(nvar)
                r[:n] = -S[t]
                r[off_risk] = -1.0
                r[off_risk + 1 + t] = -1.0
                rows_ub.append(r); rhs_ub.append(0.0)
        elif cls == "PortfolioMAD":
            risk_c = np.zeros(nvar)
            risk_c[off_risk:] = 1.0 / T
            dev = S - mu[None, :]
            for t in range(T):
                for sgn in (1.0, -1.0):
                    r = np.zeros(nvar)
                    r[:n] = sgn * dev[t]
                    r[off_risk + t] = -1.0
                    rows_ub.append(r); rhs_ub.append(0.0)
        A_ub = np.array(rows_ub) if rows_ub else None
        b_ub = np.array(rhs_ub) if rhs_ub else None
        A_eq = np.array(rows_eq) if rows_eq else None
        b_eq = np.array(rhs_eq) if rhs_eq else None

        def add_row(A_ub, b_ub, r, rhs):
            if A_ub is None:
                return r[None, :], np.array([rhs])
            return (np.vstack([A_ub, r]),
                    np.concatenate([b_ub, [rhs]]))

        if mode in ("minrisk", "minrisk_ret"):
            if mode == "minrisk_ret":
                A_ub, b_ub = add_row(A_ub, b_ub, -ret_c,
                                     -target)
            if cls == "Portfolio":
                Sig = sigma_of(name, f)
                G = np.zeros((nvar, nvar))
                G[:n, :n] = 2.0 * Sig
                x = solve_qp(name, G, np.zeros(nvar),
                             A_eq, b_eq, A_ub, b_ub, bounds)
                w = x[:n]
                return w, float(risk_of(name, f, col(w))[0])
            x, fun = run_lp(name, risk_c, A_ub, b_ub,
                            A_eq, b_eq, bounds)
            return x[:n], float(fun)
        if mode in ("maxreturn", "maxreturn_risk"):
            if mode == "maxreturn_risk":
                if cls == "Portfolio":
                    err(name, "هدف ریسک میانگین-واریانس با "
                        "دوبخشی حل می‌شود")
                A_ub, b_ub = add_row(A_ub, b_ub, risk_c,
                                     target)
            x, fun = run_lp(name, -ret_c, A_ub, b_ub,
                            A_eq, b_eq, bounds)
            return x[:n], float(-fun)
        if mode == "coord":
            i, sgn = target
            c = np.zeros(nvar); c[i] = sgn
            x, fun = run_lp(name, c, A_ub, b_ub,
                            A_eq, b_eq, bounds)
            return x[:n], float(sgn * fun)
        err(name, f"حالت حل ناشناخته {mode}")

    def solve_port(name, f, mode, target=None):
        n = num_assets(f)
        if n is None:
            err(name, "شمار دارایی‌ها معلوم نیست")
        subs = subsets_for(name, f, n)
        if subs is None:
            return solve_once(name, f, mode, target)
        best = None
        for sub in subs:
            try:
                w, obj = solve_once(name, f, mode, target,
                                    subset=sub)
            except EvalError:
                continue
            if best is None:
                best = (w, obj)
            elif mode.startswith("minrisk") or (
                    mode == "coord" and target[1] > 0):
                if obj < best[1] - 1e-12:
                    best = (w, obj)
            elif obj > best[1] + 1e-12:
                best = (w, obj)
        if best is None:
            err(name, "مسئلهٔ سبد ناشدنی است")
        return best

    def frontier_limits(name, f):
        w_min, r_min = solve_port(name, f, "minrisk")
        w_max, ret_max = solve_port(name, f, "maxreturn")
        # among max-return portfolios take the least risky
        w_max, _ = solve_port(name, f, "minrisk_ret",
                              target=ret_max - 1e-10)
        ret_min = float(net_return(name, f, col(w_min))[0])
        return w_min, r_min, ret_min, w_max, ret_max

    def buy_sell(f, W):
        n = W.shape[0]
        try:
            init = init_vec("estimateFrontier", f)
        except EvalError:
            init = np.zeros(n)
        return (np.maximum(W - init[:, None], 0.0),
                np.maximum(init[:, None] - W, 0.0))

    def solve_sharpe(name, f):
        if not (is_empty(f["Turnover"])
                and is_empty(f["BuyTurnover"])
                and is_empty(f["SellTurnover"])
                and is_empty(f["BuyCost"])
                and is_empty(f["SellCost"])):
            err(name, "estimateMaxSharpeRatio با گردش یا "
                "هزینه در این ماژول پشتیبانی نمی‌شود")
        n = num_assets(f)
        subs = subsets_for(name, f, n)
        if subs is None:
            return sharpe_once(name, f, None)
        best, best_val = None, -np.inf
        for sub in subs:
            try:
                w = sharpe_once(name, f, sub)
            except EvalError:
                continue
            val = sharpe_value(name, f, w)
            if val > best_val:
                best, best_val = w, val
        if best is None:
            err(name, "مسئلهٔ سبد ناشدنی است")
        return best

    def sharpe_value(name, f, w):
        rf = 0.0 if is_empty(f["RiskFreeRate"]) else float(
            np.asarray(f["RiskFreeRate"]).ravel()[0])
        ret = float(net_return(name, f, col(w))[0])
        rsk = float(risk_of(name, f, col(w))[0])
        return (ret - rf) / rsk if rsk > 0 else np.inf

    def sharpe_once(name, f, subset):
        """Charnes-Cooper: min risk(y) s.t. excess'y = 1 and
        constraints scaled by kappa; w = y/kappa."""
        n = num_assets(f)
        cls = f["Class"]
        mu = mu_of(name, f)
        rf = 0.0 if is_empty(f["RiskFreeRate"]) else float(
            np.asarray(f["RiskFreeRate"]).ravel()[0])
        excess = mu - rf
        lb, ub, Aeq, beq, Aub, bub = constraint_rows(
            name, f, n)
        if subset is not None:
            held = set(subset)
            for i in range(n):
                if i not in held:
                    lb[i] = ub[i] = 0.0
        # feasibility / positive excess check
        w_chk, ret_chk = solve_once(name, f, "maxreturn",
                                    subset=subset)
        if ret_chk - rf <= 1e-12:
            err(name, "بازده اضافی مثبت شدنی نیست؛ نسبت "
                "شارپ بیشینه تعریف نمی‌شود")
        # layout: y | risk aux | kappa
        if cls == "PortfolioCVaR":
            S = scenarios_of(name, f); T = S.shape[0]
            naux = 1 + T
        elif cls == "PortfolioMAD":
            S = scenarios_of(name, f); T = S.shape[0]
            naux = T
        else:
            S = None; T = 0; naux = 0
        nvar = n + naux + 1
        ik = nvar - 1
        rows_eq, rhs_eq, rows_ub, rhs_ub = [], [], [], []

        def scaled(row, rhs):
            r = np.zeros(nvar); r[:n] = row; r[ik] = -rhs
            return r

        r = np.zeros(nvar); r[:n] = excess
        rows_eq.append(r); rhs_eq.append(1.0)
        for row, rhs in zip(Aeq, beq):
            rows_eq.append(scaled(row, rhs)); rhs_eq.append(0.0)
        for row, rhs in zip(Aub, bub):
            rows_ub.append(scaled(row, rhs)); rhs_ub.append(0.0)
        for i in range(n):
            if np.isfinite(ub[i]):
                r = np.zeros(nvar); r[i] = 1.0
                r[ik] = -ub[i]
                rows_ub.append(r); rhs_ub.append(0.0)
            if np.isfinite(lb[i]):
                r = np.zeros(nvar); r[i] = -1.0
                r[ik] = lb[i]
                rows_ub.append(r); rhs_ub.append(0.0)
        bounds = [(None, None)] * n + [(0.0, None)] * naux \
            + [(0.0, None)]
        risk_c = None
        if cls == "PortfolioCVaR":
            alpha = float(np.asarray(
                f["ProbabilityLevel"]).ravel()[0])
            risk_c = np.zeros(nvar)
            risk_c[n] = 1.0
            risk_c[n + 1:n + 1 + T] = 1.0 / ((1 - alpha) * T)
            # t_var is free, not nonnegative
            bounds[n] = (None, None)
            for t in range(T):
                r = np.zeros(nvar)
                r[:n] = -S[t]; r[n] = -1.0
                r[n + 1 + t] = -1.0
                rows_ub.append(r); rhs_ub.append(0.0)
        elif cls == "PortfolioMAD":
            risk_c = np.zeros(nvar)
            risk_c[n:n + T] = 1.0 / T
            dev = S - mu[None, :]
            for t in range(T):
                for sgn in (1.0, -1.0):
                    r = np.zeros(nvar)
                    r[:n] = sgn * dev[t]
                    r[n + t] = -1.0
                    rows_ub.append(r); rhs_ub.append(0.0)
        A_ub = np.array(rows_ub) if rows_ub else None
        b_ub = np.array(rhs_ub) if rows_ub else None
        A_eq = np.array(rows_eq); b_eq = np.array(rhs_eq)
        if cls == "Portfolio":
            Sig = sigma_of(name, f)
            G = np.zeros((nvar, nvar)); G[:n, :n] = 2.0 * Sig
            x = solve_qp(name, G, np.zeros(nvar), A_eq, b_eq,
                         A_ub, b_ub, bounds)
        else:
            x, _ = run_lp(name, risk_c, A_ub, b_ub, A_eq,
                          b_eq, bounds)
        kappa = x[ik]
        if kappa <= 1e-12:
            err(name, "نسبت شارپ بیشینه کران‌دار نیست")
        return x[:n] / kappa

    # ---------- setters ----------
    def setter(name, fn):
        def b(it, a):
            need(name, a, 1)
            f = port_of(name, a[0])
            fn(f, list(a[1:]))
            return wrap(f)
        return b

    def b_set_asset_list(f, a):
        need("setAssetList", a, 1, 1)
        apply_prop("setAssetList", f, "AssetList", a[0])

    def b_set_init_port(f, a):
        need("setInitPort", a, 1, 1)
        apply_prop("setInitPort", f, "InitPort", a[0])

    def b_set_default(f, a):
        need("setDefaultConstraints", a, 0, 0)
        n = num_assets(f)
        if n is None:
            err("setDefaultConstraints",
                "شمار دارایی‌ها معلوم نیست")
        f["LowerBound"] = col(np.zeros(n))
        f["UpperBound"] = col(np.full(n, np.inf))
        f["BoundType"] = "Simple"
        f["LowerBudget"] = one(1.0)
        f["UpperBudget"] = one(1.0)

    def b_set_asset_moments(f, a):
        need("setAssetMoments", a, 2, 2)
        apply_prop("setAssetMoments", f, "AssetMean", a[0])
        apply_prop("setAssetMoments", f, "AssetCovar", a[1])

    def b_set_bounds(f, a):
        name = "setBounds"
        need(name, a, 2)
        opts = name_value(name, a[2:],
                          ["BoundType", "NumAssets"]) \
            if len(a) > 2 else {}
        if "NumAssets" in opts:
            apply_prop(name, f, "NumAssets", opts["NumAssets"])
        apply_prop(name, f, "LowerBound", a[0])
        apply_prop(name, f, "UpperBound", a[1])
        if "BoundType" in opts:
            apply_prop(name, f, "BoundType",
                       opts["BoundType"])
        lb = np.asarray(f["LowerBound"], dtype=float).ravel()
        ub = np.asarray(f["UpperBound"], dtype=float).ravel()
        if np.any(lb > ub):
            err(name, "LowerBound از UpperBound بزرگ‌تر است")

    def b_set_budget(f, a):
        name = "setBudget"
        need(name, a, 1, 2)
        lo = scalar(name, a[0], "LowerBudget")
        hi = scalar(name, a[1], "UpperBudget") \
            if len(a) == 2 else lo
        if lo > hi:
            err(name, "LowerBudget از UpperBudget بزرگ‌تر است")
        f["LowerBudget"] = one(lo)
        f["UpperBudget"] = one(hi)

    def make_set_linear(name, akey, bkey):
        def fn(f, a):
            need(name, a, 2, 2)
            apply_prop(name, f, akey, a[0])
            apply_prop(name, f, bkey, a[1])
            A = np.asarray(f[akey], dtype=float)
            bv = np.asarray(f[bkey], dtype=float).ravel()
            if A.shape[0] != bv.size:
                err(name, f"{akey} و {bkey} نمی‌خوانند")
        return fn

    def b_set_turnover(f, a):
        name = "setTurnover"
        need(name, a, 1, 2)
        apply_prop(name, f, "Turnover", a[0])
        if len(a) == 2:
            apply_prop(name, f, "InitPort", a[1])

    def b_set_one_way(f, a):
        name = "setOneWayTurnover"
        need(name, a, 2, 2)
        apply_prop(name, f, "BuyTurnover", a[0])
        apply_prop(name, f, "SellTurnover", a[1])

    def b_set_min_max(f, a):
        name = "setMinMaxNumAssets"
        need(name, a, 2, 2)
        apply_prop(name, f, "MinNumAssets", a[0])
        apply_prop(name, f, "MaxNumAssets", a[1])
        mn = f["MinNumAssets"]; mx = f["MaxNumAssets"]
        if not is_empty(mn) and not is_empty(mx) and float(
                np.asarray(mn).ravel()[0]) > float(
                np.asarray(mx).ravel()[0]):
            err(name, "MinNumAssets از MaxNumAssets بزرگ‌تر"
                " است")

    def b_set_prob_level(f, a):
        need("setProbabilityLevel", a, 1, 1)
        apply_prop("setProbabilityLevel", f,
                   "ProbabilityLevel", a[0])

    def b_set_scenarios(f, a):
        need("setScenarios", a, 1, 1)
        apply_prop("setScenarios", f, "Scenarios", a[0])

    # ---------- getters / validation ----------
    def b_get_bounds(it, a):
        name = "getBounds"
        need(name, a, 1, 1)
        f = port_of(name, a[0])
        n = num_assets(f)
        if is_empty(f["LowerBound"]) and is_empty(
                f["UpperBound"]):
            return multi_out(it, [EMPTY.copy(), EMPTY.copy()])
        lb = expand(name, f, f["LowerBound"], "LowerBound") \
            if not is_empty(f["LowerBound"]) \
            else np.full(n, -np.inf)
        ub = expand(name, f, f["UpperBound"], "UpperBound") \
            if not is_empty(f["UpperBound"]) \
            else np.full(n, np.inf)
        return multi_out(it, [col(lb), col(ub)])

    def b_get_budget(it, a):
        name = "getBudget"
        need(name, a, 1, 1)
        f = port_of(name, a[0])
        lo = EMPTY.copy() if is_empty(f["LowerBudget"]) \
            else one(float(np.asarray(
                f["LowerBudget"]).ravel()[0]))
        hi = EMPTY.copy() if is_empty(f["UpperBudget"]) \
            else one(float(np.asarray(
                f["UpperBudget"]).ravel()[0]))
        return multi_out(it, [lo, hi])

    def b_get_scenarios(it, a):
        name = "getScenarios"
        need(name, a, 1, 1)
        f = port_of(name, a[0])
        if is_empty(f["Scenarios"]):
            return EMPTY.copy()
        return np.asarray(f["Scenarios"], dtype=float).copy()

    def b_get_asset_moments(it, a):
        name = "getAssetMoments"
        need(name, a, 1, 1)
        f = port_of(name, a[0])
        return multi_out(it, [col(mu_of(name, f)),
                              sigma_of(name, f)])

    def b_check_feasibility(it, a):
        name = "checkFeasibility"
        need(name, a, 2, 2)
        f = port_of(name, a[0])
        W = weights_of(name, f, a[1])
        n = W.shape[0]
        lb, ub, Aeq, beq, Aub, bub = constraint_rows(
            name, f, n)
        types = bound_types(name, f)
        tol = 1e-8
        ok = np.ones(W.shape[1], dtype=bool)
        for j in range(W.shape[1]):
            w = W[:, j]
            for i in range(n):
                if types[i] == "Conditional":
                    if not (abs(w[i]) <= tol
                            or lb[i] - tol <= w[i]
                            <= ub[i] + tol):
                        ok[j] = False
                elif w[i] < lb[i] - tol or w[i] > ub[i] + tol:
                    ok[j] = False
            for r, rhs in zip(Aeq, beq):
                if abs(r @ w - rhs) > tol:
                    ok[j] = False
            for r, rhs in zip(Aub, bub):
                if r @ w > rhs + tol:
                    ok[j] = False
            init = init_vec(name, f)
            if not is_empty(f["Turnover"]) and np.sum(
                    np.abs(w - init)) > float(np.asarray(
                        f["Turnover"]).ravel()[0]) + tol:
                ok[j] = False
            if not is_empty(f["BuyTurnover"]) and np.sum(
                    np.maximum(w - init, 0)) > float(
                        np.asarray(f["BuyTurnover"])
                        .ravel()[0]) + tol:
                ok[j] = False
            if not is_empty(f["SellTurnover"]) and np.sum(
                    np.maximum(init - w, 0)) > float(
                        np.asarray(f["SellTurnover"])
                        .ravel()[0]) + tol:
                ok[j] = False
            held = int(np.sum(np.abs(w) > tol))
            if not is_empty(f["MinNumAssets"]) and held < int(
                    float(np.asarray(f["MinNumAssets"])
                          .ravel()[0])):
                ok[j] = False
            if not is_empty(f["MaxNumAssets"]) and held > int(
                    float(np.asarray(f["MaxNumAssets"])
                          .ravel()[0])):
                ok[j] = False
        return ok.reshape(1, -1)

    def b_estimate_bounds(it, a):
        name = "estimateBounds"
        need(name, a, 1, 1)
        f = port_of(name, a[0])
        n = num_assets(f)
        if n is None:
            err(name, "شمار دارایی‌ها معلوم نیست")
        lb = np.empty(n); ub = np.empty(n)
        for i in range(n):
            for sgn, dst in ((1.0, lb), (-1.0, ub)):
                try:
                    _, obj = solve_port(name, f, "coord",
                                        target=(i, sgn))
                    dst[i] = obj
                except EvalError as e:
                    if "ناشدنی" in str(e):
                        raise
                    dst[i] = -np.inf if sgn > 0 else np.inf
        return multi_out(it, [col(lb), col(ub)])

    # ---------- moment estimation ----------
    def b_estimate_asset_moments(it, a):
        name = "estimateAssetMoments"
        need(name, a, 2)
        f = port_of(name, a[0])
        R = arr(name, a[1], "AssetReturns")
        opts = name_value(name, list(a[2:]),
                          ["MissingData"]) if len(a) > 2 \
            else {}
        missing = False
        if "MissingData" in opts:
            v = opts["MissingData"]
            missing = v.strip().lower() in (
                "true", "on", "yes") if isinstance(v, str) \
                else scalar(name, v, "MissingData") != 0
        if R.shape[0] < 2:
            err(name, "AssetReturns دست‌کم دو سطر داشته باشد")
        set_num(name, f, R.shape[1])
        if np.any(~np.isfinite(R)):
            if not missing or np.any(np.isinf(R)):
                err(name, "AssetReturns مقدار نامتناهی دارد؛"
                    " MissingData را روشن کنید")
            mu = np.nanmean(R, axis=0)
            C = np.empty((R.shape[1], R.shape[1]))
            for i in range(R.shape[1]):
                for j in range(R.shape[1]):
                    m = np.isfinite(R[:, i]) & np.isfinite(
                        R[:, j])
                    if m.sum() < 2:
                        err(name, "دادهٔ کافی برای کوواریانس"
                            " نیست")
                    C[i, j] = np.cov(R[m, i], R[m, j],
                                     ddof=1)[0, 1]
        else:
            mu = R.mean(axis=0)
            C = np.cov(R, rowvar=False, ddof=1).reshape(
                R.shape[1], R.shape[1])
        f["AssetMean"] = col(mu)
        f["AssetCovar"] = C
        return wrap(f)

    def b_estimate_scenario_moments(it, a):
        name = "estimateScenarioMoments"
        need(name, a, 1, 1)
        f = port_of(name, a[0],
                    kinds=("PortfolioCVaR", "PortfolioMAD"))
        S = scenarios_of(name, f)
        if S.shape[0] < 2:
            err(name, "برای کوواریانس دست‌کم دو سناریو لازم"
                " است")
        mu = S.mean(axis=0)
        C = np.cov(S, rowvar=False, ddof=1).reshape(
            S.shape[1], S.shape[1])
        return multi_out(it, [col(mu), C])

    # ---------- portfolio estimates ----------
    def make_port_estimate(name, fn):
        def b(it, a):
            need(name, a, 2, 2)
            f = port_of(name, a[0])
            W = weights_of(name, f, a[1])
            return row(fn(name, f, W))
        return b

    def b_estimate_port_moments(it, a):
        name = "estimatePortMoments"
        need(name, a, 2, 2)
        f = port_of(name, a[0])
        W = weights_of(name, f, a[1])
        return multi_out(it, [row(risk_of(name, f, W)),
                              row(net_return(name, f, W))])

    def frontier_out(it, f, W):
        buy, sell = buy_sell(f, W)
        return multi_out(it, [W, buy, sell])

    def b_estimate_frontier(it, a):
        name = "estimateFrontier"
        need(name, a, 1, 2)
        f = port_of(name, a[0])
        num = 10
        if len(a) == 2:
            x = scalar(name, a[1], "NumPorts")
            if x < 1 or x != int(x):
                err(name, "NumPorts عدد صحیح مثبت باشد")
            num = int(x)
        w_min, _, ret_min, w_max, ret_max = \
            frontier_limits(name, f)
        if num == 1:
            return frontier_out(it, f, col(w_min))
        cols = []
        for t in np.linspace(ret_min, ret_max, num):
            w, _ = solve_port(name, f, "minrisk_ret",
                              target=float(t))
            cols.append(w)
        return frontier_out(it, f, np.array(cols).T)

    def b_frontier_by_return(it, a):
        name = "estimateFrontierByReturn"
        need(name, a, 2, 2)
        f = port_of(name, a[0])
        targets = vec(name, a[1], "TargetReturn")
        cols = []
        for t in targets:
            w, _ = solve_port(name, f, "minrisk_ret",
                              target=float(t))
            cols.append(w)
        return frontier_out(it, f, np.array(cols).T)

    def b_frontier_by_risk(it, a):
        name = "estimateFrontierByRisk"
        need(name, a, 2, 2)
        f = port_of(name, a[0])
        targets = vec(name, a[1], "TargetRisk")
        cols = []
        if f["Class"] == "Portfolio":
            w_min, r_min, ret_min, w_max, ret_max = \
                frontier_limits(name, f)
            r_max = float(risk_of(name, f, col(w_max))[0])
            for t in targets:
                if t < r_min - 1e-10:
                    err(name, "هدف ریسک از کمینهٔ ریسک "
                        "کوچک‌تر است")
                if t >= r_max:
                    cols.append(w_max); continue
                lo, hi = ret_min, ret_max
                w_lo = w_min
                for _ in range(70):
                    mid = 0.5 * (lo + hi)
                    w, r = solve_port(name, f,
                                      "minrisk_ret",
                                      target=mid)
                    if r <= t:
                        lo, w_lo = mid, w
                    else:
                        hi = mid
                cols.append(w_lo)
        else:
            for t in targets:
                w, _ = solve_port(name, f, "maxreturn_risk",
                                  target=float(t))
                cols.append(w)
        return frontier_out(it, f, np.array(cols).T)

    def b_frontier_limits(it, a):
        name = "estimateFrontierLimits"
        need(name, a, 1, 2)
        f = port_of(name, a[0])
        choice = "Both"
        if len(a) == 2:
            choice = text_arg(name, a[1], "Choice").strip(
            ).capitalize()
            if choice not in ("Both", "Min", "Max"):
                err(name, "Choice از Both و Min و Max باشد")
        w_min, _, _, w_max, _ = frontier_limits(name, f)
        if choice == "Min":
            W = col(w_min)
        elif choice == "Max":
            W = col(w_max)
        else:
            W = np.column_stack([w_min, w_max])
        return frontier_out(it, f, W)

    def b_max_sharpe(it, a):
        name = "estimateMaxSharpeRatio"
        need(name, a, 1, 1)
        f = port_of(name, a[0])
        w = solve_sharpe(name, f)
        return frontier_out(it, f, col(w))

    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    MV = ("p=Portfolio('AssetMean',[0.05;0.1;0.12],"
          "'AssetCovar',[0.01 0.002 0;0.002 0.02 0.003;"
          "0 0.003 0.03]); p=setDefaultConstraints(p); ")
    SC = ("S=[0.02 -0.01 0.03;-0.04 0.02 0.01;"
          "0.01 0.03 -0.02;0.05 0.01 0.02;-0.02 -0.03 0.04;"
          "0.03 0.02 0.01]; ")
    CV = SC + ("p=PortfolioCVaR('Scenarios',S); "
               "p=setDefaultConstraints(p); ")
    MD = SC + ("p=PortfolioMAD('Scenarios',S); "
               "p=setDefaultConstraints(p); ")

    reg("Portfolio", make_ctor("Portfolio"),
        "p = Portfolio(Name,Value)\n"
        "شیء بهینه‌سازی سبد میانگین-واریانس مارکویتز.\n"
        "مثال: " + MV + "s=p.NumAssets")
    reg("PortfolioCVaR", make_ctor("PortfolioCVaR"),
        "p = PortfolioCVaR(Name,Value)\n"
        "شیء بهینه‌سازی سبد CVaR با سناریوهای بازده.\n"
        "مثال: " + CV + "s=p.NumScenarios")
    reg("PortfolioMAD", make_ctor("PortfolioMAD"),
        "p = PortfolioMAD(Name,Value)\n"
        "شیء بهینه‌سازی سبد میانگین انحراف مطلق.\n"
        "مثال: " + MD + "s=p.NumAssets")
    reg("setAssetList", setter("setAssetList",
                               b_set_asset_list),
        "p = setAssetList(p,AssetList)\n"
        "نشاندن نام دارایی‌های سبد.\n"
        "مثال: p=Portfolio(); p=setAssetList(p,{'A','B'}); "
        "s=p.NumAssets")
    reg("setInitPort", setter("setInitPort", b_set_init_port),
        "p = setInitPort(p,InitPort)\n"
        "نشاندن سبد آغازین یا کنونی.\n"
        "مثال: " + MV + "p=setInitPort(p,[0.5;0.3;0.2]); "
        "s=p.InitPort(1)")
    reg("setDefaultConstraints",
        setter("setDefaultConstraints", b_set_default),
        "p = setDefaultConstraints(p)\n"
        "قید پیش‌فرض: وزن نامنفی و مجموع یک.\n"
        "مثال: " + MV + "s=p.LowerBudget")
    reg("setAssetMoments",
        setter("setAssetMoments", b_set_asset_moments),
        "p = setAssetMoments(p,AssetMean,AssetCovar)\n"
        "نشاندن میانگین و کوواریانس بازده دارایی‌ها.\n"
        "مثال: p=Portfolio(); p=setAssetMoments(p,[0.05;0.1],"
        "[0.01 0;0 0.02]); s=p.AssetMean(2)")
    reg("setBounds", setter("setBounds", b_set_bounds),
        "p = setBounds(p,LowerBound,UpperBound)\n"
        "کران وزن‌ها؛ BoundType از Simple و Conditional.\n"
        "مثال: " + MV + "p=setBounds(p,0,0.6); "
        "s=p.UpperBound(1)")
    reg("setBudget", setter("setBudget", b_set_budget),
        "p = setBudget(p,LowerBudget,UpperBudget)\n"
        "کران مجموع وزن‌های سبد.\n"
        "مثال: " + MV + "p=setBudget(p,0.9,1); "
        "s=p.LowerBudget")
    reg("setEquality", setter(
        "setEquality",
        make_set_linear("setEquality", "AEquality",
                        "bEquality")),
        "p = setEquality(p,AEquality,bEquality)\n"
        "قید برابری خطی وزن‌ها.\n"
        "مثال: " + MV + "p=setEquality(p,[1 0 0],0.2); "
        "s=p.bEquality(1)")
    reg("setInequality", setter(
        "setInequality",
        make_set_linear("setInequality", "AInequality",
                        "bInequality")),
        "p = setInequality(p,AInequality,bInequality)\n"
        "قید نابرابری خطی وزن‌ها.\n"
        "مثال: " + MV + "p=setInequality(p,[1 1 0],0.7); "
        "s=p.bInequality(1)")
    reg("setTurnover", setter("setTurnover", b_set_turnover),
        "p = setTurnover(p,Turnover)\n"
        "کران گردش کل سبد نسبت به سبد آغازین.\n"
        "مثال: " + MV + "p=setInitPort(p,[1;0;0]); "
        "p=setTurnover(p,0.5); s=p.Turnover")
    reg("setOneWayTurnover",
        setter("setOneWayTurnover", b_set_one_way),
        "p = setOneWayTurnover(p,BuyTurnover,SellTurnover)\n"
        "کران گردش خرید و فروش یک‌طرفه.\n"
        "مثال: " + MV + "p=setInitPort(p,[1;0;0]); "
        "p=setOneWayTurnover(p,0.3,0.3); s=p.BuyTurnover")
    reg("setMinMaxNumAssets",
        setter("setMinMaxNumAssets", b_set_min_max),
        "p = setMinMaxNumAssets(p,MinNumAssets,MaxNumAssets)\n"
        "قید کاردینالیتی شمار دارایی‌های سبد.\n"
        "مثال: " + MV + "p=setMinMaxNumAssets(p,1,2); "
        "s=p.MaxNumAssets")
    reg("setProbabilityLevel",
        setter("setProbabilityLevel", b_set_prob_level),
        "p = setProbabilityLevel(p,ProbabilityLevel)\n"
        "سطح احتمال VaR و CVaR.\n"
        "مثال: " + CV + "p=setProbabilityLevel(p,0.9); "
        "s=p.ProbabilityLevel")
    reg("setScenarios", setter("setScenarios",
                               b_set_scenarios),
        "p = setScenarios(p,Scenarios)\n"
        "نشاندن ماتریس سناریوهای بازده (هر سطر یک سناریو).\n"
        "مثال: " + SC + "p=PortfolioCVaR(); "
        "p=setScenarios(p,S); s=p.NumScenarios")
    reg("getBounds", b_get_bounds,
        "[LowerBound,UpperBound] = getBounds(p)\n"
        "کران‌های وزن از شیء سبد.\n"
        "مثال: " + MV + "[lb,ub]=getBounds(p); s=lb(1)",
        (-1, 2))
    reg("getBudget", b_get_budget,
        "[LowerBudget,UpperBudget] = getBudget(p)\n"
        "کران‌های بودجه از شیء سبد.\n"
        "مثال: " + MV + "[lo,hi]=getBudget(p); s=hi",
        (-1, 2))
    reg("getScenarios", b_get_scenarios,
        "Scenarios = getScenarios(p)\n"
        "ماتریس سناریوهای شیء سبد.\n"
        "مثال: " + CV + "q=getScenarios(p); s=size(q,1)")
    reg("getAssetMoments", b_get_asset_moments,
        "[AssetMean,AssetCovar] = getAssetMoments(p)\n"
        "میانگین و کوواریانس بازده دارایی‌ها.\n"
        "مثال: " + MV + "[m,C]=getAssetMoments(p); s=m(1)",
        (-1, 2))
    reg("checkFeasibility", b_check_feasibility,
        "isFeasible = checkFeasibility(p,pwgt)\n"
        "شدنی‌بودن سبدها نسبت به قیدهای شیء.\n"
        "مثال: " + MV + "s=checkFeasibility(p,[0.5;0.3;0.2])")
    reg("estimateBounds", b_estimate_bounds,
        "[LowerBound,UpperBound] = estimateBounds(p)\n"
        "کران سراسری وزن‌ها روی مجموعهٔ شدنی.\n"
        "مثال: " + MV + "[lb,ub]=estimateBounds(p); s=ub(1)",
        (-1, 2))
    reg("estimateAssetMoments", b_estimate_asset_moments,
        "p = estimateAssetMoments(p,AssetReturns)\n"
        "برآورد میانگین و کوواریانس از دادهٔ بازده.\n"
        "مثال: p=Portfolio(); p=estimateAssetMoments(p,"
        "[0.01 0.02;-0.02 0.01;0.03 -0.01]); "
        "s=p.AssetMean(1)")
    reg("estimateScenarioMoments",
        b_estimate_scenario_moments,
        "[AssetMean,AssetCovar] = estimateScenarioMoments(p)\n"
        "میانگین و کوواریانس سناریوهای سبد.\n"
        "مثال: " + CV + "[m,C]=estimateScenarioMoments(p); "
        "s=m(1)", (-1, 2))
    reg("estimatePortReturn", make_port_estimate(
        "estimatePortReturn",
        lambda name, f, W: net_return(name, f, W)),
        "pret = estimatePortReturn(p,pwgt)\n"
        "بازده میانگین سبدها (پس از هزینهٔ معامله).\n"
        "مثال: " + MV + "s=estimatePortReturn(p,[0.5;0.3;0.2])")
    reg("estimatePortRisk", make_port_estimate(
        "estimatePortRisk",
        lambda name, f, W: risk_of(name, f, W)),
        "prsk = estimatePortRisk(p,pwgt)\n"
        "ریسک سبدها با پروکسی شیء (انحراف معیار/CVaR/MAD).\n"
        "مثال: " + MV + "s=estimatePortRisk(p,[0.5;0.3;0.2])")
    reg("estimatePortStd", make_port_estimate(
        "estimatePortStd",
        lambda name, f, W: std_of(name, f, W)),
        "pstd = estimatePortStd(p,pwgt)\n"
        "انحراف معیار بازده سبدها.\n"
        "مثال: " + CV + "s=estimatePortStd(p,[0.5;0.3;0.2])")
    reg("estimatePortVaR", make_port_estimate(
        "estimatePortVaR",
        lambda name, f, W: var_of(name, f, W)),
        "pVaR = estimatePortVaR(p,pwgt)\n"
        "ارزش در معرض خطر سبدها در سطح احتمال شیء.\n"
        "مثال: " + CV + "s=estimatePortVaR(p,[0.5;0.3;0.2])")
    reg("estimatePortMoments", b_estimate_port_moments,
        "[prsk,pret] = estimatePortMoments(p,pwgt)\n"
        "ریسک و بازده سبدها.\n"
        "مثال: " + MV + "[rsk,ret]=estimatePortMoments(p,"
        "[0.5;0.3;0.2]); s=ret", (-1, 2))
    reg("estimateFrontier", b_estimate_frontier,
        "[pwgt,pbuy,psell] = estimateFrontier(p,NumPorts)\n"
        "سبدهای بهینه روی مرز کارا؛ NumPorts پیش‌فرض ۱۰.\n"
        "مثال: " + MV + "w=estimateFrontier(p,5); s=w(1,1)",
        (-1, 3))
    reg("estimateFrontierByReturn", b_frontier_by_return,
        "[pwgt,pbuy,psell] = "
        "estimateFrontierByReturn(p,TargetReturn)\n"
        "سبدهای کم‌ریسک با بازده هدف.\n"
        "مثال: " + MV + "w=estimateFrontierByReturn(p,0.09);"
        " s=w(1,1)", (-1, 3))
    reg("estimateFrontierByRisk", b_frontier_by_risk,
        "[pwgt,pbuy,psell] = "
        "estimateFrontierByRisk(p,TargetRisk)\n"
        "سبدهای پربازده با ریسک هدف.\n"
        "مثال: " + MV + "w=estimateFrontierByRisk(p,0.12); "
        "s=w(1,1)", (-1, 3))
    reg("estimateFrontierLimits", b_frontier_limits,
        "[pwgt,pbuy,psell] = estimateFrontierLimits(p,Choice)\n"
        "سبدهای دو سر مرز کارا؛ Choice از Both و Min و Max.\n"
        "مثال: " + MV + "w=estimateFrontierLimits(p); "
        "s=size(w,2)", (-1, 3))
    reg("estimateMaxSharpeRatio", b_max_sharpe,
        "[pwgt,pbuy,psell] = estimateMaxSharpeRatio(p)\n"
        "سبد با بیشینهٔ نسبت شارپ.\n"
        "مثال: " + MV + "w=estimateMaxSharpeRatio(p); s=w(1)",
        (-1, 3))
    return S
