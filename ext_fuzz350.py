"""گام ۳۵۰ — نام‌های نبودهٔ خانوادهٔ مالی (Lane 2).

شاهد (fuzz350_scratch.py، سه بذر 350350 و 2718 و 42): 11461
عنصر در برابر فرم‌های بستهٔ مستقل، ریشهٔ brentq اسکای‌پای،
ریشه‌های چندجمله‌ای irr و قرارداد مستند MathWorks؛ پیش از این
ماژول 6661 ناهمخوانی، که 5315 عنصرش همین ده نام نبوده بود:
accrfrac و daysact و days360 و sharpe و maxdrawdown و portvar
و portstd و cfamounts و cftimes و cfdates. نقص‌های هستهٔ مانده
(yearfrac و bndprice/bndyield و discrate/prdisc) در
fuzz350-fa.md فهرست‌اند و این ماژول نام موجود را override
نمی‌کند.

قراردادها: accrfrac کسر دورهٔ کوپن پیش از تسویه است (مبنای 0
واقعی/واقعی نسبت روزهای واقعی، 1 و 4 روش 30/360 آمریکایی،
5 و 6 روش 30E/360، 2 واقعی/360 و 3 واقعی/365 با مقیاس
Period)؛ daysact روزهای واقعی و days360 با Method صفر
آمریکایی و یک اروپایی است؛ sharpe میانگین بازده مازاد بر
انحراف معیار آن (ddof=1) به‌ازای هر ستون است؛ maxdrawdown
بیشینهٔ افت از قله با قالب‌های return (پیش‌فرض) و arithmetic
و geometric و شاخص [قله؛ حضیض] (NaN اگر افتی نیست)؛
portvar واریانس w'Σw هر سطر وزن و portstd جذر آن است؛
cfamounts ماتریس مبلغ‌ها (نخست بهرهٔ انباشتهٔ منفی) و
تاریخ‌ها (datenum) و عامل‌های زمانی نیم‌سالهٔ SIA و پرچم‌ها
(0 انباشته، 3 کوپن، 4 کوپن+اصل) و اصل را با NaN برای
ردیف‌های کوتاه‌تر برمی‌گرداند؛ cftimes فقط عامل‌های جریان‌های
آتی و cfdates همان تاریخ‌های cfamounts است. Basis هفت تا
سیزده خطای نام‌دار است، نه تقریب خاموش.
"""
import calendar
import datetime
import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    multi_out = H["multi_out"]
    name_value = H["name_value"]
    cat = "اقتصاد مهندسی و مالی"

    def err(msg):
        raise EvalError(msg)

    def arr(name, v, what="X"):
        if H["text_of"](v) is not None:
            err(f"{name}: {what} باید عددی باشد، نه رشته")
        try:
            a = np.asarray(H["as_array"](v))
        except Exception:
            err(f"{name}: {what} باید عددی باشد")
        if a.dtype == object or np.iscomplexobj(a):
            err(f"{name}: {what} باید عدد حقیقی باشد")
        return np.asarray(a, dtype=float)

    def scalar(name, v, what):
        a = arr(name, v, what)
        if a.size != 1 or not np.all(np.isfinite(a)):
            err(f"{name}: {what} اسکالر متناهی است")
        return float(a.ravel()[0])

    def num(x):
        return np.array([[float(x)]])

    # ---------------------------------------------------------- dates
    def date_array(name, v, what):
        """Object array of datetime.date, same shape as input."""
        t = H["text_of"](v)
        if t is not None:
            return np.array([[parse_date(name, t)]], dtype=object)
        if type(v).__name__ == "DateTimeArray":
            a = np.asarray(v.data, dtype=float)
        else:
            a = arr(name, v, what)
        if a.ndim != 2 or a.size == 0 or not np.all(np.isfinite(a)):
            err(f"{name}: {what} تاریخ datenum یا متن یا datetime است")
        out = np.empty(a.shape, dtype=object)
        for idx, x in np.ndenumerate(a):
            if x != int(x) or not 367 <= x <= \
                    datetime.date.max.toordinal() + 366:
                err(f"{name}: {what} datenum معتبر نیست: {x}")
            out[idx] = datetime.date.fromordinal(int(x) - 366)
        return out

    def parse_date(name, t):
        for fmt in ("%d-%b-%Y", "%d-%B-%Y", "%Y-%m-%d",
                    "%d/%m/%Y", "%m/%d/%Y", "%d-%b-%y"):
            try:
                return datetime.datetime.strptime(
                    t.strip(), fmt).date()
            except ValueError:
                continue
        err(f"{name}: تاریخ خوانده نشد: {t!r}")

    def datenum(d):
        return float(d.toordinal() + 366)

    def broadcast(name, *arrays):
        try:
            return np.broadcast_arrays(*arrays)
        except ValueError:
            err(f"{name}: اندازهٔ ورودی‌ها با هم نمی‌خواند")

    def days360_us(d1, d2):
        a, b = d1.day, d2.day
        if a == 31:
            a = 30
        if b == 31 and a >= 30:
            b = 30
        return (d2.year - d1.year) * 360 + (d2.month - d1.month) * 30 \
            + b - a

    def days360_eu(d1, d2):
        a, b = min(d1.day, 30), min(d2.day, 30)
        return (d2.year - d1.year) * 360 + (d2.month - d1.month) * 30 \
            + b - a

    def add_months(d, months, eom=False):
        y = d.year + (d.month - 1 + months) // 12
        m = (d.month - 1 + months) % 12 + 1
        last = calendar.monthrange(y, m)[1]
        return datetime.date(y, m, last if eom else min(d.day, last))

    def check_period(name, p):
        if p != int(p) or int(p) not in (0, 1, 2, 3, 4, 6, 12):
            err(f"{name}: Period یکی از 0، 1، 2، 3، 4، 6، 12 است")
        return int(p)

    def check_basis(name, b):
        if b != int(b) or not 0 <= int(b) <= 13:
            err(f"{name}: Basis عدد صحیح 0 تا 13 است")
        if int(b) > 6:
            err(f"{name}: Basis {int(b)} پشتیبانی نمی‌شود؛ "
                "0 تا 6 پذیرفته است (0 واقعی/واقعی، 1 و 4 و 5 و 6 "
                "روش 30/360، 2 واقعی/360، 3 واقعی/365)")
        return int(b)

    def coupon_schedule(settle, maturity, period, eom_rule=0):
        if period == 0:
            return settle, [maturity]
        step = 12 // period
        last = calendar.monthrange(maturity.year, maturity.month)[1]
        eom = bool(eom_rule) and maturity.day == last and last <= 30
        dates = [maturity]
        while dates[-1] > settle:
            dates.append(add_months(dates[-1], -step, eom))
        return dates[-1], sorted(d for d in dates if d > settle)

    def accrfrac_one(settle, maturity, period, basis, eom_rule=0):
        if period == 0:
            return 0.0
        prev, future = coupon_schedule(settle, maturity, period,
                                       eom_rule)
        nxt = future[0]
        if basis == 0:
            return (settle - prev).days / (nxt - prev).days
        if basis in (1, 4):
            return days360_us(prev, settle) / (360 / period)
        if basis in (5, 6):
            return days360_eu(prev, settle) / (360 / period)
        if basis == 2:
            return (settle - prev).days * period / 360
        return (settle - prev).days * period / 365  # basis 3

    def tfactors(settle, maturity, period, eom_rule=0):
        """SIA time factors (semiannual units) of future flows."""
        if period == 0:
            future = [maturity]
        else:
            _, future = coupon_schedule(settle, maturity, period,
                                        eom_rule)
        # SIA: for each cash-flow date d, TF = (semiannual steps
        # from the pseudo-coupon date at/before settle, on the
        # semiannual schedule anchored at d, to d) minus the
        # accrued fraction of that pseudo period.  This matches
        # the documented cfamounts example, where quarterly
        # TFactors alternate 0.2404/0.7403/1.2404 (not exact
        # half steps) because Mar/Sep pseudo periods differ.
        out = []
        for d in future:
            semi = [d]
            while semi[-1] > settle:
                semi.append(add_months(semi[-1], -6))
            prev_semi = semi[-1]
            next_semi = add_months(prev_semi, 6)
            frac = (settle - prev_semi).days \
                / (next_semi - prev_semi).days
            out.append((len(semi) - 1) - frac)
        return future, out

    # ------------------------------------------------- daysact/days360
    def daysact(it, a):
        if len(a) != 2:
            err("daysact دو ورودی می‌خواهد: "
                "NumDays = daysact(StartDate,EndDate)")
        d1 = date_array("daysact", a[0], "StartDate")
        d2 = date_array("daysact", a[1], "EndDate")
        d1, d2 = broadcast("daysact", d1, d2)
        return np.array([[float((y - x).days) for x, y in zip(r1, r2)]
                         for r1, r2 in zip(d1, d2)])

    def days360(it, a):
        if not 2 <= len(a) <= 3:
            err("days360 دو یا سه ورودی می‌خواهد: "
                "NumDays = days360(StartDate,EndDate,Method)")
        method = 0
        if len(a) == 3:
            method = scalar("days360", a[2], "Method")
            if method not in (0.0, 1.0):
                err("days360: Method صفر (آمریکایی) یا یک "
                    "(اروپایی) است")
            method = int(method)
        d1 = date_array("days360", a[0], "StartDate")
        d2 = date_array("days360", a[1], "EndDate")
        d1, d2 = broadcast("days360", d1, d2)
        f = days360_us if method == 0 else days360_eu
        return np.array([[float(f(x, y)) for x, y in zip(r1, r2)]
                         for r1, r2 in zip(d1, d2)])

    # ------------------------------------------------------- accrfrac
    def accrfrac(it, a):
        if not 2 <= len(a) <= 5:
            err("accrfrac دو تا پنج ورودی می‌خواهد: Fraction = "
                "accrfrac(Settle,Maturity,Period,Basis,EndMonthRule)")
        settle = date_array("accrfrac", a[0], "Settle")
        maturity = date_array("accrfrac", a[1], "Maturity")
        period = arr("accrfrac", a[2], "Period") if len(a) > 2 \
            else np.array([[2.0]])
        basis = arr("accrfrac", a[3], "Basis") if len(a) > 3 \
            else np.array([[0.0]])
        eom = arr("accrfrac", a[4], "EndMonthRule") if len(a) > 4 \
            else np.array([[0.0]])
        settle, maturity, period, basis, eom = broadcast(
            "accrfrac", settle, maturity, period, basis, eom)
        out = np.empty(settle.shape)
        for idx in np.ndindex(settle.shape):
            s, m = settle[idx], maturity[idx]
            if s > m:
                err("accrfrac: Settle پس از Maturity نیست")
            p = check_period("accrfrac", float(period[idx]))
            b = check_basis("accrfrac", float(basis[idx]))
            e = float(eom[idx])
            if e not in (0.0, 1.0):
                err("accrfrac: EndMonthRule صفر یا یک است")
            out[idx] = accrfrac_one(s, m, p, b, int(e))
        return out

    # --------------------------------------------------------- sharpe
    def sharpe(it, a):
        if len(a) != 2:
            err("sharpe دو ورودی می‌خواهد: Ratio = sharpe(Asset,Cash)")
        asset = arr("sharpe", a[0], "Asset")
        if asset.ndim != 2 or asset.shape[0] < 2 \
                or not np.all(np.isfinite(asset)):
            err("sharpe: Asset ماتریس بازده NUMOBS-by-NUMASSETS "
                "با دست‌کم دو مشاهده است")
        cash = arr("sharpe", a[1], "Cash")
        nobs = asset.shape[0]
        if cash.size == 1:
            excess = asset - float(cash.ravel()[0])
        elif cash.shape == asset.shape:
            excess = asset - cash
        elif cash.size == nobs:
            excess = asset - cash.ravel().reshape(-1, 1)
        else:
            err("sharpe: Cash اسکالر، بردار هم‌طول مشاهده‌ها، یا "
                "هم‌اندازهٔ Asset است")
        if not np.all(np.isfinite(excess)):
            err("sharpe: بازده‌ها باید متناهی باشند")
        sd = excess.std(axis=0, ddof=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            ratio = excess.mean(axis=0) / sd
        return ratio.reshape(1, -1)

    # ---------------------------------------------------- maxdrawdown
    def maxdrawdown(it, a):
        if not 1 <= len(a) <= 2:
            err("maxdrawdown یک یا دو ورودی می‌خواهد: "
                "[MaxDD,MaxDDIndex] = maxdrawdown(Asset,Format)")
        asset = arr("maxdrawdown", a[0], "Asset")
        if asset.ndim != 2 or asset.size == 0 \
                or not np.all(np.isfinite(asset)):
            err("maxdrawdown: Asset ماتریس قیمت NUMOBS-by-"
                "NUMASSETS متناهی است")
        form = "return"
        if len(a) == 2:
            t = H["text_of"](a[1])
            if t is None:
                err("maxdrawdown: Format رشته است: 'return' یا "
                    "'arithmetic' یا 'geometric'")
            t = t.strip().lower()
            match = [f for f in ("return", "arithmetic", "geometric")
                     if f.startswith(t) and t]
            if len(match) != 1:
                err("maxdrawdown: Format یکی از 'return' و "
                    "'arithmetic' و 'geometric' است")
            form = match[0]
        if form == "geometric" and np.any(asset <= 0):
            err("maxdrawdown: قالب geometric قیمت مثبت می‌خواهد")
        nass = asset.shape[1]
        maxdd = np.zeros(nass)
        index = np.full((2, nass), np.nan)
        for j in range(nass):
            p = asset[:, j]
            peak, peak_i = p[0], 0
            best, best_pair = 0.0, None
            for i, x in enumerate(p):
                if x > peak:
                    peak, peak_i = x, i
                if form == "return":
                    dd = (peak - x) / peak if peak != 0 else 0.0
                elif form == "arithmetic":
                    dd = peak - x
                else:
                    dd = math.log(peak) - math.log(x)
                if dd > best:
                    best, best_pair = dd, (peak_i, i)
            maxdd[j] = best
            if best_pair is not None:
                index[:, j] = [best_pair[0] + 1, best_pair[1] + 1]
        return multi_out(it, [maxdd.reshape(1, -1), index])

    # ------------------------------------------------- portvar/portstd
    def port_moments(name, a):
        if not 2 <= len(a) <= 3:
            err(f"{name} دو یا سه ورودی می‌خواهد: {name}"
                "(ExpReturn,ExpCovariance,PortWts)")
        mu = arr(name, a[0], "ExpReturn").ravel()
        cov = arr(name, a[1], "ExpCovariance")
        n = mu.size
        if n == 0 or cov.shape != (n, n) \
                or not np.all(np.isfinite(mu)) \
                or not np.all(np.isfinite(cov)):
            err(f"{name}: ExpCovariance ماتریس {n}x{n} متناهی است")
        if not np.allclose(cov, cov.T, rtol=1e-9, atol=1e-12):
            err(f"{name}: ExpCovariance متقارن است")
        if len(a) == 3:
            w = arr(name, a[2], "PortWts")
            if w.ndim != 2 or not np.all(np.isfinite(w)):
                err(f"{name}: PortWts ماتریس وزن متناهی است")
            if w.shape[1] != n and w.shape == (n, 1):
                w = w.T
            if w.shape[1] != n or w.shape[0] == 0:
                err(f"{name}: هر سطر PortWts {n} وزن دارد")
        else:
            w = np.ones((1, n)) / n
        var = np.einsum("ij,jk,ik->i", w, cov, w)
        ret = w @ mu
        return var, ret

    def portvar(it, a):
        var, ret = port_moments("portvar", a)
        return multi_out(it, [var.reshape(-1, 1), ret.reshape(-1, 1)])

    def portstd(it, a):
        var, ret = port_moments("portstd", a)
        sd = np.array([math.sqrt(v) if v >= 0 else float("nan")
                       for v in var])
        return multi_out(it, [sd.reshape(-1, 1), ret.reshape(-1, 1)])

    # ------------------------------------------- cfamounts/cftimes/cfdates
    def bond_args(name, a, n_req, positional, allowed):
        """Split trailing positional args from name-value pairs."""
        rest = list(a[n_req:])
        opts = {}
        if rest and H["text_of"](rest[0]) is not None:
            opts = name_value(name, rest, allowed)
        else:
            if len(rest) > len(positional):
                err(f"{name}: ورودی اضافی")
            for key, v in zip(positional, rest):
                opts[key] = v
        return opts

    def bond_rows(name, settle_v, maturity_v, opts, coupon_v=None):
        settle = date_array(name, settle_v, "Settle")
        maturity = date_array(name, maturity_v, "Maturity")
        period = arr(name, opts["Period"], "Period") \
            if "Period" in opts else np.array([[2.0]])
        basis = arr(name, opts["Basis"], "Basis") \
            if "Basis" in opts else np.array([[0.0]])
        eom = arr(name, opts["EndMonthRule"], "EndMonthRule") \
            if "EndMonthRule" in opts else np.array([[0.0]])
        parts = [settle, maturity, period, basis, eom]
        if coupon_v is not None:
            parts.append(arr(name, coupon_v, "CouponRate"))
        if "Face" in opts:
            parts.append(arr(name, opts["Face"], "Face"))
        parts = broadcast(name, *parts)
        settle, maturity, period, basis, eom = parts[:5]
        coupon = parts[5] if coupon_v is not None else None
        face = parts[6] if "Face" in opts else None
        rows = []
        for idx in np.ndindex(settle.shape):
            s, m = settle[idx], maturity[idx]
            if s >= m:
                err(f"{name}: Settle پیش از Maturity است")
            p = check_period(name, float(period[idx]))
            b = check_basis(name, float(basis[idx]))
            e = float(eom[idx])
            if e not in (0.0, 1.0):
                err(f"{name}: EndMonthRule صفر یا یک است")
            row = {"settle": s, "maturity": m, "period": p,
                   "basis": b, "eom": int(e)}
            if coupon is not None:
                c = float(coupon[idx])
                if not math.isfinite(c) or c < 0:
                    err(f"{name}: CouponRate نامنفی متناهی است")
                row["coupon"] = c
            row["face"] = float(face[idx]) if face is not None \
                else 100.0
            if not math.isfinite(row["face"]) or row["face"] <= 0:
                err(f"{name}: Face مثبت متناهی است")
            rows.append(row)
        return rows

    def pad(rows):
        width = max(len(r) for r in rows)
        out = np.full((len(rows), width), np.nan)
        for i, r in enumerate(rows):
            out[i, :len(r)] = r
        return out

    def cfamounts(it, a):
        if len(a) < 3:
            err("cfamounts دست‌کم سه ورودی می‌خواهد: [CFlowAmounts,"
                "CFlowDates,TFactors,CFlowFlags,CFPrincipal] = "
                "cfamounts(CouponRate,Settle,Maturity,Period,Basis)")
        opts = bond_args("cfamounts", a, 3,
                         ["Period", "Basis", "EndMonthRule"],
                         ["Period", "Basis", "EndMonthRule", "Face"])
        rows = bond_rows("cfamounts", a[1], a[2], opts, coupon_v=a[0])
        amounts, dates, tfs, flags, prins = [], [], [], [], []
        for r in rows:
            future, tf = tfactors(r["settle"], r["maturity"],
                                  r["period"], r["eom"])
            frac = accrfrac_one(r["settle"], r["maturity"],
                                r["period"], r["basis"], r["eom"])
            c = r["face"] * r["coupon"] / r["period"] \
                if r["period"] else 0.0
            amounts.append([-c * frac] + [c] * (len(future) - 1)
                           + [c + r["face"]])
            dates.append([datenum(r["settle"])]
                         + [datenum(d) for d in future])
            tfs.append([0.0] + tf)
            flags.append([0] + [3] * (len(future) - 1) + [4])
            prins.append([0.0] * len(future) + [r["face"]])
        return multi_out(it, [pad(amounts), pad(dates), pad(tfs),
                              pad(flags), pad(prins)])

    def cftimes(it, a):
        if len(a) < 2:
            err("cftimes دست‌کم دو ورودی می‌خواهد: "
                "TFactors = cftimes(Settle,Maturity,Period,Basis)")
        opts = bond_args("cftimes", a, 2,
                         ["Period", "Basis", "EndMonthRule"],
                         ["Period", "Basis", "EndMonthRule"])
        rows = bond_rows("cftimes", a[0], a[1], opts)
        return pad([tfactors(r["settle"], r["maturity"], r["period"],
                             r["eom"])[1] for r in rows])

    def cfdates(it, a):
        if len(a) < 2:
            err("cfdates دست‌کم دو ورودی می‌خواهد: "
                "CFlowDates = cfdates(Settle,Maturity,Period,Basis)")
        opts = bond_args("cfdates", a, 2,
                         ["Period", "Basis", "EndMonthRule"],
                         ["Period", "Basis", "EndMonthRule"])
        rows = bond_rows("cfdates", a[0], a[1], opts)
        out = []
        for r in rows:
            future, _ = tfactors(r["settle"], r["maturity"],
                                 r["period"], r["eom"])
            out.append([datenum(r["settle"])]
                       + [datenum(d) for d in future])
        return pad(out)

    S = {}

    def add(name, fn, help_text, arity):
        S[name] = (fn, help_text, arity, cat)

    add("accrfrac", accrfrac,
        "Fraction = accrfrac(Settle,Maturity,Period,Basis,"
        "EndMonthRule) — کسر دورهٔ کوپن پیش از تسویه (برای بهرهٔ "
        "انباشته): Period کوپن در سال (پیش‌فرض 2) و Basis مبنای "
        "روز‌شمار 0 تا 6 است (0 واقعی/واقعی پیش‌فرض، 1 و 4 و 5 و "
        "6 روش 30/360، 2 واقعی/360، 3 واقعی/365).\n"
        "مثال: f = accrfrac(datenum(1993,11,1),"
        "datenum(1995,6,15),2,0)", (-1, 1))
    add("daysact", daysact,
        "NumDays = daysact(StartDate,EndDate) — شمار روزهای "
        "واقعی میان دو تاریخ (datenum یا متن یا datetime)؛ "
        "ورودی‌ها عنصر‌به‌عنصر و با پخش اسکالر.\n"
        "مثال: n = daysact(datenum(2023,1,31),datenum(2023,7,31))",
        (-1, 1))
    add("days360", days360,
        "NumDays = days360(StartDate,EndDate,Method) — شمار "
        "روزها با قرارداد 30/360: Method صفر آمریکایی "
        "(پیش‌فرض) و یک اروپایی است.\n"
        "مثال: n = days360(datenum(2023,1,31),datenum(2023,7,31))",
        (-1, 1))
    add("sharpe", sharpe,
        "Ratio = sharpe(Asset,Cash) — نسبت شارپ هر ستون بازده "
        "Asset: میانگین بازده مازاد بر Cash تقسیم بر انحراف "
        "معیار آن؛ Cash اسکالر، بردار هم‌طول مشاهده‌ها یا "
        "هم‌اندازهٔ Asset است.\n"
        "مثال: r = sharpe([0.01;0.02;-0.01;0.03],0.001)", (-1, 1))
    add("maxdrawdown", maxdrawdown,
        "[MaxDD,MaxDDIndex] = maxdrawdown(Asset,Format) — "
        "بیشینهٔ افت قیمت هر ستون از قله تا حضیض: Format یکی از "
        "'return' (پیش‌فرض، افت نسبی) و 'arithmetic' (افت مطلق) "
        "و 'geometric' (افت لگاریتمی) است و MaxDDIndex شاخص "
        "[قله؛ حضیض] است (NaN اگر افتی نیست).\n"
        "مثال: [d,i] = maxdrawdown([100;120;90;110])", (-1, 2))
    add("portvar", portvar,
        "[PortVariance,PortReturn] = portvar(ExpReturn,"
        "ExpCovariance,PortWts) — واریانس هر سطر وزن PortWts "
        "(w'Σw) و بازده مورد انتظار آن؛ بی PortWts وزن برابر "
        "است.\n"
        "مثال: v = portvar([0.01 0.02],[0.04 0.01;0.01 0.09],"
        "[0.5 0.5])", (-1, 2))
    add("portstd", portstd,
        "[PortRisk,PortReturn] = portstd(ExpReturn,"
        "ExpCovariance,PortWts) — انحراف معیار سبد (جذر "
        "portvar) هر سطر وزن و بازده مورد انتظار آن؛ بی "
        "PortWts وزن برابر است.\n"
        "مثال: s = portstd([0.01 0.02],[0.04 0.01;0.01 0.09],"
        "[0.5 0.5])", (-1, 2))
    add("cfamounts", cfamounts,
        "[CFlowAmounts,CFlowDates,TFactors,CFlowFlags,"
        "CFPrincipal] = cfamounts(CouponRate,Settle,Maturity,"
        "Period,Basis) — جریان‌های نقدی سبد اوراق: نخستین عنصر "
        "هر سطر بهرهٔ انباشتهٔ منفی در Settle است، سپس کوپن‌ها "
        "و در سررسید کوپن+اصل (Face پیش‌فرض 100)؛ تاریخ‌ها "
        "datenum و TFactors عامل زمانی نیم‌سالهٔ SIA و پرچم‌ها "
        "0 و 3 و 4 است و ردیف‌های کوتاه‌تر NaN می‌گیرند. "
        "گزینه‌های نام‌مقدار: Period و Basis و EndMonthRule و "
        "Face.\n"
        "مثال: [a,d,t] = cfamounts(0.05,datenum(1993,11,1),"
        "datenum(1995,6,15),2,0)", (-1, 5))
    add("cftimes", cftimes,
        "TFactors = cftimes(Settle,Maturity,Period,Basis) — "
        "عامل زمانی جریان‌های نقدی آتی اوراق در واحد دورهٔ "
        "نیم‌ساله با قرارداد واقعی/واقعی SIA؛ ردیف‌های "
        "کوتاه‌تر NaN می‌گیرند.\n"
        "مثال: t = cftimes(datenum(1997,3,15),"
        "datenum(1999,9,1),2)", (-1, 1))
    add("cfdates", cfdates,
        "CFlowDates = cfdates(Settle,Maturity,Period,Basis) — "
        "تاریخ‌های جریان نقدی اوراق (datenum): نخست Settle و "
        "سپس تاریخ کوپن‌ها تا سررسید؛ ردیف‌های کوتاه‌تر NaN "
        "می‌گیرند.\n"
        "مثال: d = cfdates(datenum(1993,11,1),"
        "datenum(1995,6,15),2,0)", (-1, 1))
    return S
