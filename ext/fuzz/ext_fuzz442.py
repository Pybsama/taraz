"""گام ۴۴۲ — نام‌های نبودهٔ هستهٔ Financial Toolbox: قیمت‌گذاری
اختیار و تحلیل اوراق و جریان نقدی با صورت بسته (Lane 2).

شاهد (fuzz442_fin.py، سه بذر 442442 و 2718 و 42): فازینگ
دیفرانسیلی در برابر قرارداد مستند MathWorks و مرجع‌های مستقل
از اصول نخستین — بلک-شولز با scipy.stats.norm، درخت
Cox-Ross-Rubinstein بازگشتی با سود تقسیمی گسستهٔ escrowed
(مثال مستند binprice با ماتریس‌های دقیق)، تنزیل دستی جریان
کوپن برای مدت و تحدب (مثال‌های مستند bnddury و bndconvy و
bndconvp)، مدت و تحدب دوره‌ای cfdur و cfconv (مثال‌های
8.9709/8.7521 و 90.4493)، نگاشت cfport مستند، جبر اسناد
خزانه (قیمت و بازده پولی و معادل اوراق و نرخ تنزیل، مثال‌های
tbillyield و tbillprice و tbillrepo و tbillval01)، تبدیل
disc2rate و rate2disc با Compounding در
{-1,0,1,2,3,4,6,12,365}، جدول کوپن از سررسید به عقب برای
خانوادهٔ cpn و شمارش روز daysdif. پیش از این گام هر ۲۶ نام
زیر غایب بودند و ۲۰٬۹۱۳ از ۲۳٬۵۳۲ عنصر (۱٬۹۰۲ کیس)
ناهمخوان بود؛ پس از ساخت، هر بخشِ نام‌های تازه صفر است و
۸۱ عنصر باقی‌مانده فقط دو نقص نام‌های موجود است که این
ماژول حق override آن‌ها را ندارد: bndyield روی اوراق بلند
ZeroDivisionError خام می‌دهد (۳۳ عنصر) و cfprice/cfyield به
جای عامل زمانی نیم‌سالهٔ شبه‌کوپنی مستند با کسر سال
تقویمی تنزیل می‌کنند (۴۸ عنصر). جزئیات در fuzz442-fa.md.

نام‌ها: blsimpv و blslambda و binprice و bnddurp و bnddury
و bndconvp و bndconvy و cfdur و cfconv و cfport و
tbillprice و tbillyield و tbillrepo و tbillval01 و
tbilldisc2yield و tbillyield2disc و disc2rate و rate2disc
و cpncount و cpndaten و cpndatep و cpndatenq و cpndatepq و
cpndaysn و cpndaysp و cpnpersz و daysdif. نام‌های
bndaccrued و cpnfrac و cpndates و bndconp و bndcony نام
MathWorks نیستند و ساخته نشدند.

قراردادهای پین‌شده (MATLAB زنده وارسی نشده است): تحلیل
اوراق همان معنای خانه در ext_compat353 را دارد (جدول از
سررسید، بهرهٔ انباشته با Basis، کسر تنزیل w با
DiscountBasis پیش‌فرض 0، CompoundingFrequency پیش‌فرض 2،
Face پیش‌فرض 100، Period در {1,2,3,4,6,12} و Basis فقط
0 تا 6؛ گزینه‌های تاریخ کوپن نامنظم و Period صفر و Basis
7 تا 13 خطای نام‌دارند)؛ تاریخ شبه‌کوپن برابر تاریخ کوپن
واقعی است (ساختار هم‌زمان، بی کوپن نخست یا آخر نامنظم)؛
cpndaysn و cpndaysp و cpnpersz و daysdif روز را با Basis
می‌شمارند (1 و 4 آمریکایی 30/360، 5 و 6 اروپایی 30/360،
باقی واقعی)؛ صورت تاریخی disc2rate و rate2disc تاریخ را
با عامل زمانی نیم‌سالهٔ شبه‌کوپنی بدل می‌کند
(T = TF/2*F، برای F=365 روز واقعی، برای F=0 و -1 سال)؛
Type پیش‌فرض tbillprice برابر 1 و tbillyield2disc برابر 1
است؛ blsimpv صورت جایگاهی قدیمی
(Limit,Yield,Tolerance,Class) را نیز می‌پذیرد و بیرون
بازهٔ بدون آربیتراژ یا بالای Limit مقدار NaN می‌دهد؛
نرخ منفی در blsimpv و blslambda خطاست (blscheck مستند).
مانده‌ها: Basis 7 تا 13، کوپن نامنظم، Period صفر،
خانوادهٔ blk، cfplot و روزهای کاری lbusdate و fbusdate و
wrkdydif ساخته نشده‌اند.
"""

import calendar
import datetime
import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    name_value = H["name_value"]
    multi_out = H["multi_out"]
    CellArray = H["CellArray"]
    StringArray = H["StringArray"]
    DateTimeArray = H["DateTimeArray"]
    cat_fin = "اقتصاد مهندسی و مالی"
    cat_opt = "مالی و اقتصادسنجی"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    # ---------- generic helpers ----------

    def is_empty(v):
        if isinstance(v, (CellArray, StringArray, DateTimeArray)):
            return v.size == 0
        if isinstance(v, str):
            return v == ""
        try:
            return np.asarray(as_array(v)).size == 0
        except Exception:
            return False

    def num(name, v, what, allow_nan=False, allow_empty=False):
        if text_of(v) is not None or isinstance(
                v, (CellArray, StringArray, DateTimeArray)):
            err(name, f"{what} عددی است، نه رشته یا سلول یا datetime")
        try:
            a = np.asarray(as_array(v))
        except Exception:
            err(name, f"{what} عددی است")
        if a.dtype == object or np.iscomplexobj(a) or a.ndim > 2:
            err(name, f"{what} ماتریس عددی حقیقی است")
        a = np.asarray(a, dtype=float)
        if a.size == 0 and not allow_empty:
            err(name, f"{what} تهی نیست")
        if np.any(np.isinf(a)):
            err(name, f"{what} متناهی است")
        if not allow_nan and np.any(np.isnan(a)):
            err(name, f"{what} متناهی است و NaN ندارد")
        return a

    def scalar_num(name, v, what):
        a = num(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر است")
        return float(a.ravel()[0])

    def int_in(name, v, what, allowed):
        x = scalar_num(name, v, what) \
            if not isinstance(v, (int, float)) else float(v)
        if x != int(x) or int(x) not in allowed:
            err(name, f"{what} یکی از "
                + "، ".join(str(k) for k in allowed) + " است")
        return int(x)

    _FMTS = ("%d-%b-%Y", "%d-%B-%Y", "%Y-%m-%d", "%m/%d/%Y",
             "%d/%m/%Y", "%d-%b-%y", "%d %b %y", "%d %b %Y",
             "%d-%b-%Y %H:%M:%S", "%Y/%m/%d")

    def parse_date(name, t):
        for fmt in _FMTS:
            try:
                return datetime.datetime.strptime(
                    t.strip(), fmt).date()
            except ValueError:
                continue
        err(name, f"تاریخ خوانده نشد: {t!r}")

    def text_items(v):
        """(shape, flat column-major texts) or None."""
        if isinstance(v, str):
            return (1, 1), [v]
        if isinstance(v, StringArray):
            return v.shape, v.flat_column_major()
        if isinstance(v, CellArray) and all(
                text_of(x) is not None
                for x in v.flat_column_major()):
            return v.shape, [text_of(x)
                             for x in v.flat_column_major()]
        return None

    def date_array(name, v, what, allow_nan=False):
        """Object array of datetime.date (or None for NaN pad)."""
        items = text_items(v)
        if items is not None:
            shape, flat = items
            vals = []
            for t in flat:
                if t is None or t == "":
                    if allow_nan:
                        vals.append(None)
                        continue
                    err(name, f"{what} تاریخ گمشده ندارد")
                vals.append(parse_date(name, t))
            return np.array(vals, dtype=object).reshape(
                shape, order="F")
        if isinstance(v, DateTimeArray):
            a = np.array(v.data, dtype=float)
        else:
            a = num(name, v, what, allow_nan=allow_nan)
        if a.ndim != 2 or a.size == 0:
            err(name, f"{what} تاریخ datenum یا متن یا datetime است")
        out = np.empty(a.shape, dtype=object)
        for idx, x in np.ndenumerate(a):
            if math.isnan(x):
                if not allow_nan:
                    err(name, f"{what} تاریخ گمشده ندارد")
                out[idx] = None
                continue
            if not 367 <= x <= datetime.date.max.toordinal() + 366:
                err(name, f"{what} datenum معتبر نیست: {x}")
            out[idx] = datetime.date.fromordinal(int(x) - 366)
        return out

    def datenum_of(d):
        return float(d.toordinal() + 366)

    def conforming_rows(name, specs):
        """specs: list of (key, kind, value); kind num/date.

        Each value is a scalar or a vector; vectors share one
        length n.  Returns a list of n dicts.
        """
        cols = {}
        n = 1
        for key, kind, v in specs:
            if kind == "date":
                a = date_array(name, v, key)
            else:
                a = num(name, v, key)
            if a.ndim != 2 or min(a.shape) != 1:
                err(name, f"{key} اسکالر یا بردار است")
            cols[key] = a.ravel()
            n = max(n, a.size)
        for key, kind, v in specs:
            if cols[key].size not in (1, n):
                err(name, f"{key} اسکالر یا بردار {n}تایی است "
                    "(یک مقدار برای هر اوراق)")
        rows = []
        for j in range(n):
            row = {}
            for key, kind, v in specs:
                src = cols[key]
                val = src[0] if src.size == 1 else src[j]
                row[key] = val if kind == "date" else float(val)
            rows.append(row)
        return rows

    def check_basis(name, x):
        if x != int(x) or not 0 <= int(x) <= 13:
            err(name, "Basis عدد صحیح 0 تا 13 است")
        if int(x) > 6:
            err(name, f"Basis {int(x)} پشتیبانی نمی‌شود؛ "
                "0 تا 6 پذیرفته است (0 واقعی/واقعی، 1 و 4 و 5 "
                "و 6 روش 30/360، 2 واقعی/360، 3 واقعی/365)")
        return int(x)

    def days360_us(d1, d2):
        a, b = d1.day, d2.day
        if a == 31:
            a = 30
        if b == 31 and a >= 30:
            b = 30
        return (d2.year - d1.year) * 360 \
            + (d2.month - d1.month) * 30 + (b - a)

    def days360_eu(d1, d2):
        a, b = min(d1.day, 30), min(d2.day, 30)
        return (d2.year - d1.year) * 360 \
            + (d2.month - d1.month) * 30 + (b - a)

    def counted_days(d1, d2, basis):
        if basis in (1, 4):
            return days360_us(d1, d2)
        if basis in (5, 6):
            return days360_eu(d1, d2)
        return (d2 - d1).days

    def add_months(d, months, eom=False):
        y = d.year + (d.month - 1 + months) // 12
        m = (d.month - 1 + months) % 12 + 1
        last = calendar.monthrange(y, m)[1]
        return datetime.date(y, m,
                             last if eom else min(d.day, last))

    def coupon_schedule(settle, maturity, period, eom_rule):
        """(previous coupon on-or-before settle, future list)."""
        step = 12 // period
        last = calendar.monthrange(maturity.year,
                                   maturity.month)[1]
        eom = bool(eom_rule) and maturity.day == last \
            and last <= 30
        future = [maturity]
        k = 1
        while True:
            if k > 100000:
                err("coupon", "جدول کوپن بیش از اندازه بلند است")
            d = add_months(maturity, -k * step, eom)
            if d <= settle:
                return d, list(reversed(future))
            future.append(d)
            k += 1

    def accrfrac_one(settle, prev, nxt, period, basis):
        if basis == 0:
            return (settle - prev).days / (nxt - prev).days
        if basis in (1, 4):
            return days360_us(prev, settle) / (360 / period)
        if basis in (5, 6):
            return days360_eu(prev, settle) / (360 / period)
        if basis == 2:
            return (settle - prev).days * period / 360
        return (settle - prev).days * period / 365

    # ---------- Black-Scholes family ----------

    def ncdf(x):
        # erfc form keeps the far tails (deep ITM/OTM prices
        # near 1e-10) accurate where 1+erf cancels
        return 0.5 * np.vectorize(math.erfc)(
            -np.asarray(x, dtype=float) / math.sqrt(2))

    def bs_price_pair(S, K, r, T, sig, q):
        S, K, r, T, sig, q = [np.asarray(v, dtype=float)
                              for v in (S, K, r, T, sig, q)]
        vol_sqrt = sig * np.sqrt(np.maximum(T, 1e-300))
        d1 = (np.log(S / K)
              + (r - q + 0.5 * sig ** 2) * T) \
            / np.maximum(vol_sqrt, 1e-300)
        d2 = d1 - vol_sqrt
        call = S * np.exp(-q * T) * ncdf(d1) \
            - K * np.exp(-r * T) * ncdf(d2)
        put = K * np.exp(-r * T) * ncdf(-d2) \
            - S * np.exp(-q * T) * ncdf(-d1)
        flat = (T == 0) | (sig == 0)
        if np.any(flat):
            call = np.where(
                flat,
                np.maximum(S * np.exp(-q * T)
                           - K * np.exp(-r * T), 0), call)
            put = np.where(
                flat,
                np.maximum(K * np.exp(-r * T)
                           - S * np.exp(-q * T), 0), put)
        return call, put, d1

    def bs_broadcast(name, a, labels, defaults):
        vals = []
        for i, what in enumerate(labels):
            if i < len(a):
                vals.append(num(name, a[i], what))
            else:
                vals.append(np.array([[defaults[i]]], dtype=float))
        try:
            out = np.broadcast_arrays(*vals)
        except ValueError:
            err(name, "اندازهٔ ورودی‌ها با هم نمی‌خواند")
        return [np.array(v, dtype=float) for v in out]

    def blslambda(it, a):
        name = "blslambda"
        if len(a) not in (5, 6):
            err(name, "پنج یا شش ورودی می‌خواهد: "
                "[CallEl,PutEl] = blslambda(Price,Strike,Rate,"
                "Time,Volatility,Yield)")
        S, K, r, T, sig, q = bs_broadcast(
            name, a,
            ("قیمت دارایی Price", "قیمت اعمال Strike",
             "نرخ Rate", "زمان Time", "نوسان Volatility",
             "بازده سود Yield"),
            (0, 0, 0, 0, 0, 0.0))
        if np.any(S <= 0) or np.any(K <= 0):
            err(name, "Price و Strike مثبت‌اند")
        if np.any(r < 0):
            err(name, "Rate منفی نیست (blscheck)")
        if np.any(T < 0) or np.any(sig < 0):
            err(name, "Time و Volatility نامنفی‌اند")
        call, put, d1 = bs_price_pair(S, K, r, T, sig, q)
        eq = np.exp(-q * T)
        dc = eq * ncdf(d1)
        dp = -eq * ncdf(-d1)
        flat = (T == 0) | (sig == 0)
        if np.any(flat):
            # degenerate delta: 1/0 by forward moneyness
            itm = S * np.exp(-q * T) > K * np.exp(-r * T)
            dc = np.where(flat, np.where(itm, eq, 0.0), dc)
            dp = np.where(flat, np.where(itm, 0.0, -eq), dp)
        with np.errstate(divide="ignore", invalid="ignore"):
            call_el = dc * S / call
            put_el = dp * S / put
        return multi_out(it, [call_el, put_el])

    def class_array(name, v, shape):
        """Boolean array (True=call) broadcast to shape."""
        def one(x):
            t = text_of(x)
            if t is not None:
                s = t.strip().lower()
                if s == "call":
                    return True
                if s == "put":
                    return False
                err(name, "Class یکی از 'call' و 'put' یا "
                    "true و false است")
            a = num(name, x, "Class")
            if a.size != 1 or float(a.ravel()[0]) not in (0.0, 1.0):
                err(name, "Class یکی از 'call' و 'put' یا "
                    "true و false است")
            return bool(a.ravel()[0])

        if isinstance(v, StringArray):
            grid = [[one(x) for x in row] for row in v.data]
            arr = np.array(grid, dtype=bool)
        elif isinstance(v, CellArray):
            grid = [[one(x) for x in row] for row in v.data]
            arr = np.array(grid, dtype=bool)
        elif text_of(v) is not None:
            arr = np.array([[one(v)]], dtype=bool)
        else:
            a = num(name, v, "Class")
            if np.any((a != 0) & (a != 1)):
                err(name, "Class یکی از 'call' و 'put' یا "
                    "true و false است")
            arr = a.astype(bool)
        try:
            return np.array(np.broadcast_to(arr, shape), dtype=bool)
        except ValueError:
            err(name, "اندازهٔ Class با ورودی‌ها نمی‌خواند")

    def blsimpv(it, a):
        name = "blsimpv"
        if len(a) < 5:
            err(name, "دست‌کم پنج ورودی می‌خواهد: "
                "Volatility = blsimpv(Price,Strike,Rate,Time,"
                "Value,'Yield',0,'Class','call')")
        limit_v, yield_v, tol_v, class_v = 10.0, 0.0, 1e-6, True
        rest = list(a[5:])
        if rest and text_of(rest[0]) is None \
                and not isinstance(rest[0], StringArray):
            # legacy positional Limit,Yield,Tolerance,Class
            if len(rest) > 4:
                err(name, "صورت جایگاهی چهار ورودی اختیاری دارد: "
                    "Limit و Yield و Tolerance و Class")
            if len(rest) >= 1:
                limit_v = rest[0]
            if len(rest) >= 2:
                yield_v = rest[1]
            if len(rest) >= 3:
                tol_v = rest[2]
            if len(rest) >= 4:
                class_v = rest[3]
        elif rest:
            opts = name_value(
                name, rest,
                ["Limit", "Yield", "Tolerance", "Class"])
            limit_v = opts.get("Limit", limit_v)
            yield_v = opts.get("Yield", yield_v)
            tol_v = opts.get("Tolerance", tol_v)
            class_v = opts.get("Class", class_v)
        limit = scalar_num(name, limit_v, "Limit") \
            if not isinstance(limit_v, (int, float)) \
            else float(limit_v)
        tol = scalar_num(name, tol_v, "Tolerance") \
            if not isinstance(tol_v, (int, float)) \
            else float(tol_v)
        if limit <= 0:
            err(name, "Limit مثبت است")
        if tol <= 0:
            err(name, "Tolerance مثبت است")
        # Value may be NaN (result NaN); keep it apart
        value = num(name, a[4], "Value", allow_nan=True)
        S, K, r, T, q = bs_broadcast(
            name, [a[0], a[1], a[2], a[3], yield_v],
            ("قیمت دارایی Price", "قیمت اعمال Strike",
             "نرخ Rate", "زمان Time", "بازده سود Yield"),
            (0, 0, 0, 0, 0.0))
        try:
            S, K, r, T, q, value = np.broadcast_arrays(
                S, K, r, T, q, value)
        except ValueError:
            err(name, "اندازهٔ ورودی‌ها با هم نمی‌خواند")
        S, K, r, T, q, value = [np.array(v, dtype=float)
                                for v in (S, K, r, T, q, value)]
        if np.any(S <= 0) or np.any(K <= 0):
            err(name, "Price و Strike مثبت‌اند")
        if np.any(r < 0):
            err(name, "Rate منفی نیست (blscheck: نرخ بدون "
                "ریسک منفی نمی‌شود)")
        if np.any(T < 0):
            err(name, "Time نامنفی است")
        is_call = class_array(name, class_v, S.shape)
        out = np.full(S.shape, np.nan)
        for idx in np.ndindex(S.shape):
            s, k, rr, tt, qq = (S[idx], K[idx], r[idx],
                                T[idx], q[idx])
            val = value[idx]
            if tt == 0 or math.isnan(val):
                continue
            call0, put0, _ = bs_price_pair(
                np.array([[s]]), np.array([[k]]),
                np.array([[rr]]), np.array([[tt]]),
                np.array([[0.0]]), np.array([[qq]]))
            floor = float(call0[0, 0] if is_call[idx]
                          else put0[0, 0])
            cap = s * math.exp(-qq * tt) if is_call[idx] \
                else k * math.exp(-rr * tt)
            eps = 1e-12 * (1 + cap)
            if val < floor - eps or val > cap + eps:
                continue
            if val <= floor + eps:
                out[idx] = 0.0
                continue
            if val >= cap - eps:
                continue

            def price_at(sig):
                c, p, _ = bs_price_pair(
                    np.array([[s]]), np.array([[k]]),
                    np.array([[rr]]), np.array([[tt]]),
                    np.array([[sig]]), np.array([[qq]]))
                return float(c[0, 0] if is_call[idx] else p[0, 0])

            if val > price_at(limit) + eps:
                continue
            lo, hi = 0.0, limit
            for _ in range(300):
                if hi - lo <= tol:
                    break
                mid = 0.5 * (lo + hi)
                if price_at(mid) < val:
                    lo = mid
                else:
                    hi = mid
            out[idx] = 0.5 * (lo + hi)
        return out

    def binprice(it, a):
        name = "binprice"
        if not 7 <= len(a) <= 10:
            err(name, "هفت تا ده ورودی می‌خواهد: "
                "[AssetPrice,OptionValue] = binprice(Price,"
                "Strike,Rate,Time,Increment,Volatility,Flag,"
                "DividendRate,Dividend,ExDiv)")
        S = scalar_num(name, a[0], "Price")
        K = scalar_num(name, a[1], "Strike")
        r = scalar_num(name, a[2], "Rate")
        T = scalar_num(name, a[3], "Time")
        inc = scalar_num(name, a[4], "Increment")
        sig = scalar_num(name, a[5], "Volatility")
        flag = scalar_num(name, a[6], "Flag")
        if S <= 0 or K <= 0:
            err(name, "Price و Strike مثبت‌اند")
        if T <= 0:
            err(name, "Time مثبت است")
        if inc <= 0:
            err(name, "Increment مثبت است")
        if sig < 0:
            err(name, "Volatility نامنفی است")
        if flag not in (0.0, 1.0):
            err(name, "Flag یک برای اختیار خرید و صفر برای "
                "اختیار فروش است")
        q = scalar_num(name, a[7], "DividendRate") \
            if len(a) >= 8 and not is_empty(a[7]) else 0.0
        divs = np.zeros(0)
        exs = np.zeros(0)
        if len(a) == 9:
            err(name, "Dividend و ExDiv با هم می‌آیند")
        if len(a) == 10:
            divs = num(name, a[8], "Dividend",
                       allow_empty=True).ravel()
            exs = num(name, a[9], "ExDiv",
                      allow_empty=True).ravel()
            if divs.size != exs.size:
                err(name, "Dividend و ExDiv هم‌اندازه‌اند")
            if np.any(exs < 0):
                err(name, "ExDiv نامنفی است (به واحد دوره)")
            if divs.size and q != 0:
                err(name, "با Dividend و ExDiv گسسته، "
                    "DividendRate صفر است")
        n = max(1, int(round(T / inc)))
        if n > 10000:
            err(name, "شمار گام‌های درخت بیش از 10000 است؛ "
                "Increment را بزرگ‌تر کنید")
        dt = T / n
        u = math.exp(sig * math.sqrt(dt))
        d = 1 / u
        if u == d:
            p = 0.5
        else:
            p = (math.exp((r - q) * dt) - d) / (u - d)
        pvdiv = np.zeros(n + 1)
        for step in range(n + 1):
            pvdiv[step] = sum(
                dv * math.exp(-r * (ex - step) * dt)
                for dv, ex in zip(divs, exs) if step < ex)
        s_star = S - pvdiv[0]
        asset = np.zeros((n + 1, n + 1))
        for j in range(n + 1):
            for i in range(j + 1):
                asset[i, j] = s_star * u ** (j - i) * d ** i \
                    + pvdiv[j]

        def payoff(spot):
            return max(spot - K, 0.0) if flag == 1 \
                else max(K - spot, 0.0)

        value = np.zeros((n + 1, n + 1))
        for i in range(n + 1):
            value[i, n] = payoff(asset[i, n])
        disc = math.exp(-r * dt)
        for j in range(n - 1, -1, -1):
            for i in range(j + 1):
                cont = disc * (p * value[i, j + 1]
                               + (1 - p) * value[i + 1, j + 1])
                value[i, j] = max(payoff(asset[i, j]), cont)
        return multi_out(it, [asset, value])

    # ---------- bond analytics ----------

    _BOND_OPTS = ["Period", "Basis", "EndMonthRule", "Face",
                  "CompoundingFrequency", "DiscountBasis",
                  "IssueDate", "FirstCouponDate",
                  "LastCouponDate", "StartDate",
                  "LastCouponInterest"]

    def bond_rows(name, a, first):
        if len(a) < 4:
            err(name, "چهار ورودی می‌خواهد: "
                f"{name}({first},CouponRate,Settle,Maturity,"
                "'Period',2,'Basis',0)")
        positional = {}
        i = 4
        for key in ("Period", "Basis", "EndMonthRule"):
            if i < len(a) and text_items(a[i]) is None:
                if not is_empty(a[i]):
                    positional[key] = a[i]
                i += 1
            else:
                break
        opts = name_value(name, list(a[i:]), _BOND_OPTS)
        for key in ("IssueDate", "FirstCouponDate",
                    "LastCouponDate", "StartDate"):
            if key in opts and not is_empty(opts[key]):
                err(name, f"گزینهٔ '{key}' پشتیبانی نمی‌شود؛ "
                    "تاریخ‌های کوپن از Maturity ساخته می‌شوند "
                    "(کوپن نامنظم نیست)")
        if "LastCouponInterest" in opts:
            v = opts.pop("LastCouponInterest")
            if not is_empty(v) and not (
                    isinstance(v, str)
                    and v.strip().lower() == "compound"):
                err(name, "'LastCouponInterest' فقط "
                    "'compound' پشتیبانی می‌شود")
        for key, v in positional.items():
            if key in opts:
                err(name, f"'{key}' هم جایگاهی آمده است هم "
                    "نام‌مقدار")
            opts[key] = v
        defaults = {"Period": 2, "Basis": 0, "EndMonthRule": 1,
                    "Face": 100, "CompoundingFrequency": 2,
                    "DiscountBasis": 0}
        specs = [(first, "num", a[0]),
                 ("CouponRate", "num", a[1]),
                 ("Settle", "date", a[2]),
                 ("Maturity", "date", a[3])]
        for key, dflt in defaults.items():
            v = opts.get(key, np.array([[float(dflt)]]))
            if is_empty(v):
                v = np.array([[float(dflt)]])
            specs.append((key, "num", v))
        rows = conforming_rows(name, specs)
        for row in rows:
            period = row["Period"]
            if period != int(period) or int(period) \
                    not in (1, 2, 3, 4, 6, 12):
                err(name, "Period یکی از 1، 2، 3، 4، 6، 12 "
                    "است (0 کوپن‌صفر پشتیبانی نمی‌شود)")
            freq = row["CompoundingFrequency"]
            if freq != int(freq) or int(freq) \
                    not in (1, 2, 3, 4, 6, 12):
                err(name, "CompoundingFrequency یکی از 1، 2، "
                    "3، 4، 6، 12 است")
            if row["EndMonthRule"] not in (0.0, 1.0):
                err(name, "EndMonthRule صفر یا یک است")
            if row["Face"] == 0:
                err(name, "Face صفر نیست")
            if row["Settle"] >= row["Maturity"]:
                err(name, "Settle پیش از Maturity است")
            row["Period"] = int(period)
            row["CompoundingFrequency"] = int(freq)
            row["EndMonthRule"] = int(row["EndMonthRule"])
            row["Basis"] = check_basis(name, row["Basis"])
            row["DiscountBasis"] = check_basis(
                name, row["DiscountBasis"])
        return rows

    def bond_cashflows(row):
        period = row["Period"]
        prev, future = coupon_schedule(
            row["Settle"], row["Maturity"], period,
            row["EndMonthRule"])
        nxt = future[0]
        frac = accrfrac_one(row["Settle"], prev, nxt, period,
                            row["Basis"])
        w = 1 - accrfrac_one(row["Settle"], prev, nxt, period,
                             row["DiscountBasis"])
        c = row["Face"] * row["CouponRate"] / period
        cfs = np.array([c] * len(future), dtype=float)
        cfs[-1] += row["Face"]
        tau = (np.arange(len(future)) + w) / period
        return cfs, tau, c * frac

    def bond_analytics(name, row, yld):
        freq = row["CompoundingFrequency"]
        if yld <= -freq:
            err(name, "Yield بزرگ‌تر از "
                "-CompoundingFrequency است")
        cfs, tau, accrued = bond_cashflows(row)
        expo = -freq * tau * math.log1p(yld / freq)
        if np.all(cfs >= 0) and np.any(cfs > 0):
            pos = cfs > 0
            logpv = np.log(cfs[pos]) + expo[pos]
            weights = np.exp(logpv - logpv.max())
            tau_w = tau[pos]
            dirty = math.exp(logpv.max()) * weights.sum() \
                if logpv.max() < 700 else math.inf
        else:
            pv = cfs * np.exp(np.clip(expo, -700, 700))
            weights = pv
            tau_w = tau
            dirty = float(pv.sum())
        denom = weights.sum()
        if denom == 0:
            err(name, "قیمت کثیف صفر است؛ مدت و تحدب تعریف "
                "نمی‌شود")
        year_dur = float((tau_w * weights).sum() / denom)
        mod_dur = year_dur / (1 + yld / freq)
        year_conv = float(
            (tau_w * (tau_w + 1 / freq) * weights).sum()
            / denom / (1 + yld / freq) ** 2)
        return {"clean": dirty - accrued, "accrued": accrued,
                "mod": mod_dur, "year": year_dur,
                "per": freq * year_dur, "yconv": year_conv,
                "pconv": freq ** 2 * year_conv}

    def yield_from_clean(name, row, clean):
        freq = row["CompoundingFrequency"]
        cfs, tau, accrued = bond_cashflows(row)
        target = clean + accrued
        if np.all(cfs >= 0) and np.any(cfs > 0):
            if target <= 0:
                err(name, "بازدهی برای این قیمت یافت نشد")
            pos = cfs > 0
            logcf = np.log(cfs[pos])
            tau_p = tau[pos]
            log_target = math.log(target)

            def log_dirty(x):
                v = logcf - freq * tau_p * x
                m = v.max()
                return m + math.log(np.exp(v - m).sum())

            lo, hi = -1.0, 1.0
            while log_dirty(lo) < log_target and lo > -1e6:
                lo *= 2
            while log_dirty(hi) > log_target and hi < 1e6:
                hi *= 2
            for _ in range(300):
                mid = 0.5 * (lo + hi)
                if log_dirty(mid) > log_target:
                    lo = mid
                else:
                    hi = mid
            yld = freq * math.expm1(0.5 * (lo + hi))
            if not math.isfinite(yld):
                err(name, "بازدهی برای این قیمت یافت نشد")
            return yld

        def dirty(y):
            expo = -freq * tau * math.log1p(y / freq)
            return float((cfs * np.exp(
                np.clip(expo, -700, 700))).sum()) - target

        lo = -freq * (1 - 1e-10)
        hi = 1.0
        flo, fhi = dirty(lo), dirty(hi)
        while flo * fhi > 0 and hi < 1e12:
            hi *= 2
            fhi = dirty(hi)
        if flo * fhi > 0:
            err(name, "بازدهی برای این قیمت یافت نشد")
        for _ in range(300):
            mid = 0.5 * (lo + hi)
            fm = dirty(mid)
            if flo * fm <= 0:
                hi = mid
            else:
                lo, flo = mid, fm
        return 0.5 * (lo + hi)

    def make_bnddur(from_price):
        name = "bnddurp" if from_price else "bnddury"
        first = "Price" if from_price else "Yield"

        def fn(it, a):
            rows = bond_rows(name, a, first)
            mod, year, per = [], [], []
            for row in rows:
                yld = yield_from_clean(name, row, row[first]) \
                    if from_price else row[first]
                an = bond_analytics(name, row, yld)
                mod.append([an["mod"]])
                year.append([an["year"]])
                per.append([an["per"]])
            return multi_out(it, [np.array(mod), np.array(year),
                                  np.array(per)])
        return fn

    def make_bndconv(from_price):
        name = "bndconvp" if from_price else "bndconvy"
        first = "Price" if from_price else "Yield"

        def fn(it, a):
            rows = bond_rows(name, a, first)
            yconv, pconv = [], []
            for row in rows:
                yld = yield_from_clean(name, row, row[first]) \
                    if from_price else row[first]
                an = bond_analytics(name, row, yld)
                yconv.append([an["yconv"]])
                pconv.append([an["pconv"]])
            return multi_out(it, [np.array(yconv),
                                  np.array(pconv)])
        return fn

    # ---------- periodic cash flows ----------

    def cf_series(name, v):
        a = num(name, v, "CashFlow")
        if a.size == 0:
            err(name, "CashFlow تهی نیست")
        return a

    def pv_weights(cf, y):
        t = np.arange(1, len(cf) + 1, dtype=float)
        expo = -t * math.log1p(y)
        if np.all(cf >= 0) and np.any(cf > 0):
            pos = cf > 0
            logpv = np.log(cf[pos]) + expo[pos]
            w = np.exp(logpv - logpv.max())
            return t[pos], w
        return t, cf * np.exp(np.clip(expo, -700, 700))

    def cfdur(it, a):
        name = "cfdur"
        if len(a) != 2:
            err(name, "دو ورودی می‌خواهد: "
                "[Duration,ModDuration] = cfdur(CashFlow,Yield)")
        cf = cf_series(name, a[0])
        y = num(name, a[1], "Yield")
        if min(cf.shape) == 1:
            series = [cf.ravel()]
            yields = y.ravel()
            if yields.size == 0:
                err(name, "Yield تهی نیست")
            pairs = [(series[0], float(yy)) for yy in yields]
        else:
            yields = y.ravel()
            if yields.size not in (1, cf.shape[1]):
                err(name, "Yield اسکالر یا بردار هم‌طول شمار "
                    "ستون‌های CashFlow است")
            pairs = [(cf[:, j],
                      float(yields[0] if yields.size == 1
                            else yields[j]))
                     for j in range(cf.shape[1])]
        durs, mods = [], []
        for series, yy in pairs:
            if yy <= -1:
                err(name, "Yield بزرگ‌تر از -1 است")
            t, w = pv_weights(series, yy)
            if w.sum() == 0:
                err(name, "ارزش فعلی جریان صفر است؛ مدت تعریف "
                    "نمی‌شود")
            dur = float((t * w).sum() / w.sum())
            durs.append(dur)
            mods.append(dur / (1 + yy))
        return multi_out(it, [np.array([durs]),
                              np.array([mods])])

    def cfconv(it, a):
        name = "cfconv"
        if len(a) != 2:
            err(name, "دو ورودی می‌خواهد: "
                "CFlowConvexity = cfconv(CashFlow,Yield)")
        cf = cf_series(name, a[0])
        if min(cf.shape) != 1:
            err(name, "CashFlow بردار است")
        y = scalar_num(name, a[1], "Yield")
        if y <= -1:
            err(name, "Yield بزرگ‌تر از -1 است")
        t, w = pv_weights(cf.ravel(), y)
        if w.sum() == 0:
            err(name, "ارزش فعلی جریان صفر است؛ تحدب تعریف "
                "نمی‌شود")
        conv = float((t * (t + 1) * w).sum() / w.sum()
                     / (1 + y) ** 2)
        return np.array([[conv]])

    def cfport(it, a):
        name = "cfport"
        if len(a) not in (2, 3):
            err(name, "دو یا سه ورودی می‌خواهد: "
                "[CFBondDate,AllDates,AllTF,IndByBond] = "
                "cfport(CFlowAmounts,CFlowDates,TFactors)")
        amt = num(name, a[0], "CFlowAmounts", allow_nan=True)
        if amt.size == 0:
            err(name, "CFlowAmounts تهی نیست")
        was_datetime = isinstance(a[1], DateTimeArray)
        dates = date_array(name, a[1], "CFlowDates",
                           allow_nan=True)
        if dates.shape != amt.shape:
            err(name, "اندازهٔ CFlowDates با CFlowAmounts "
                "نمی‌خواند")
        tf = None
        if len(a) == 3 and not is_empty(a[2]):
            tf = num(name, a[2], "TFactors", allow_nan=True)
            if tf.shape != amt.shape:
                err(name, "اندازهٔ TFactors با CFlowAmounts "
                    "نمی‌خواند")
        entries = []          # (row, col, amount, date, tf)
        for i in range(amt.shape[0]):
            for j in range(amt.shape[1]):
                amount, d = amt[i, j], dates[i, j]
                if math.isnan(amount) and d is None:
                    continue
                if math.isnan(amount) or d is None:
                    err(name, "خانهٔ خالی هم در مبلغ و هم در "
                        "تاریخ NaN است")
                t = None
                if tf is not None:
                    t = tf[i, j]
                    if math.isnan(t):
                        err(name, "TFactors خانهٔ جریان نقدی "
                            "NaN ندارد")
                entries.append((i, j, float(amount), d, t))
        if not entries:
            err(name, "هیچ جریان نقدی نیست")
        all_dates = sorted({e[3] for e in entries})
        index = {d: k for k, d in enumerate(all_dates)}
        bond_date = np.zeros((amt.shape[0], len(all_dates)))
        ind = np.full(amt.shape, np.nan)
        all_tf = np.full(len(all_dates), np.nan)
        for i, j, amount, d, t in entries:
            k = index[d]
            bond_date[i, k] += amount
            ind[i, j] = k + 1
            if t is not None and math.isnan(all_tf[k]):
                all_tf[k] = t
        if tf is None:
            all_tf = np.array(
                [(d - all_dates[0]).days for d in all_dates],
                dtype=float)
        all_dates_col = np.array(
            [[datenum_of(d)] for d in all_dates], dtype=float)
        if was_datetime:
            all_dates_out = DateTimeArray(
                [[float(v)] for v in all_dates_col.ravel()])
        else:
            all_dates_out = all_dates_col
        return multi_out(it, [bond_date, all_dates_out,
                              all_tf.reshape(-1, 1), ind])

    # ---------- Treasury bills ----------

    def tbill_rows(name, specs):
        rows = conforming_rows(name, specs)
        for row in rows:
            if row["Settle"] >= row["Maturity"]:
                err(name, "Settle پیش از Maturity است")
            row["DSM"] = (row["Maturity"] - row["Settle"]).days
        return rows

    def tbill_price_of(name, rate, dsm, typ):
        if typ == 3:
            return 100 * (1 - rate * dsm / 360)
        if typ == 1:
            denom = 1 + rate * dsm / 360
        elif dsm <= 182:
            denom = 1 + rate * dsm / 365
        else:
            denom = (1 + rate / 2) \
                * (1 + (2 * dsm / 365 - 1) * rate / 2)
        if denom == 0:
            err(name, "نرخ به قیمت تعریف‌نشده می‌رسد")
        return 100 / denom

    def tbill_yields_of(price, dsm):
        mmy = (100 - price) / price * 360 / dsm
        disc = (100 - price) / 100 * 360 / dsm
        if dsm <= 182:
            bey = (100 - price) / price * 365 / dsm
        else:
            aa = (2 * dsm / 365 - 1) / 4
            bb = 0.5 + (2 * dsm / 365 - 1) / 2
            bey = (-bb + math.sqrt(
                bb ** 2 - 4 * aa * (1 - 100 / price))) / (2 * aa)
        return mmy, bey, disc

    def tbillprice(it, a):
        name = "tbillprice"
        if len(a) not in (3, 4):
            err(name, "سه یا چهار ورودی می‌خواهد: "
                "Price = tbillprice(Rate,Settle,Maturity,Type)")
        rows = tbill_rows(name, [
            ("Rate", "num", a[0]), ("Settle", "date", a[1]),
            ("Maturity", "date", a[2]),
            ("Type", "num", a[3] if len(a) == 4
             else np.array([[1.0]]))])
        out = []
        for row in rows:
            typ = int_in(name, row["Type"], "Type", (1, 2, 3))
            out.append([tbill_price_of(name, row["Rate"],
                                       row["DSM"], typ)])
        return np.array(out, dtype=float)

    def tbillyield(it, a):
        name = "tbillyield"
        if len(a) != 3:
            err(name, "سه ورودی می‌خواهد: "
                "[MMYield,BEYield,Discount] = "
                "tbillyield(Price,Settle,Maturity)")
        rows = tbill_rows(name, [
            ("Price", "num", a[0]), ("Settle", "date", a[1]),
            ("Maturity", "date", a[2])])
        mmy, bey, disc = [], [], []
        for row in rows:
            if row["Price"] <= 0:
                err(name, "Price مثبت است")
            m, b, d = tbill_yields_of(row["Price"], row["DSM"])
            mmy.append([m])
            bey.append([b])
            disc.append([d])
        return multi_out(it, [np.array(mmy), np.array(bey),
                              np.array(disc)])

    def tbilldisc2yield(it, a):
        name = "tbilldisc2yield"
        if len(a) != 3:
            err(name, "سه ورودی می‌خواهد: "
                "[BEYield,MMYield] = tbilldisc2yield(Discount,"
                "Settle,Maturity)")
        rows = tbill_rows(name, [
            ("Discount", "num", a[0]),
            ("Settle", "date", a[1]),
            ("Maturity", "date", a[2])])
        bey, mmy = [], []
        for row in rows:
            price = 100 * (1 - row["Discount"] * row["DSM"] / 360)
            if price <= 0:
                err(name, "Discount به قیمت مثبت نمی‌رسد")
            m, b, _ = tbill_yields_of(price, row["DSM"])
            bey.append([b])
            mmy.append([m])
        return multi_out(it, [np.array(bey), np.array(mmy)])

    def tbillyield2disc(it, a):
        name = "tbillyield2disc"
        if len(a) not in (3, 4):
            err(name, "سه یا چهار ورودی می‌خواهد: "
                "Discount = tbillyield2disc(Yield,Settle,"
                "Maturity,Type)")
        rows = tbill_rows(name, [
            ("Yield", "num", a[0]), ("Settle", "date", a[1]),
            ("Maturity", "date", a[2]),
            ("Type", "num", a[3] if len(a) == 4
             else np.array([[1.0]]))])
        out = []
        for row in rows:
            typ = int_in(name, row["Type"], "Type", (1, 2))
            price = tbill_price_of(name, row["Yield"],
                                   row["DSM"], typ)
            out.append([(100 - price) / 100 * 360 / row["DSM"]])
        return np.array(out, dtype=float)

    def tbillrepo(it, a):
        name = "tbillrepo"
        if len(a) != 5:
            err(name, "پنج ورودی می‌خواهد: "
                "TBEDiscount = tbillrepo(RepoRate,"
                "InitialDiscount,PurchaseDate,SaleDate,Maturity)")
        rows = conforming_rows(name, [
            ("RepoRate", "num", a[0]),
            ("InitialDiscount", "num", a[1]),
            ("PurchaseDate", "date", a[2]),
            ("SaleDate", "date", a[3]),
            ("Maturity", "date", a[4])])
        out = []
        for row in rows:
            if not row["PurchaseDate"] < row["SaleDate"] \
                    < row["Maturity"]:
                err(name, "PurchaseDate پیش از SaleDate و "
                    "SaleDate پیش از Maturity است")
            dsm_buy = (row["Maturity"]
                       - row["PurchaseDate"]).days
            hold = (row["SaleDate"] - row["PurchaseDate"]).days
            dsm_sale = (row["Maturity"] - row["SaleDate"]).days
            p_buy = 100 * (1 - row["InitialDiscount"]
                           * dsm_buy / 360)
            if p_buy <= 0:
                err(name, "InitialDiscount به قیمت مثبت نمی‌رسد")
            p_sale = p_buy * (1 + row["RepoRate"] * hold / 360)
            out.append([(100 - p_sale) / 100 * 360 / dsm_sale])
        return np.array(out, dtype=float)

    def tbillval01(it, a):
        name = "tbillval01"
        if len(a) != 2:
            err(name, "دو ورودی می‌خواهد: "
                "[Val01Disc,Val01MMY,Val01BEY] = "
                "tbillval01(Settle,Maturity)")
        rows = tbill_rows(name, [
            ("Settle", "date", a[0]),
            ("Maturity", "date", a[1])])
        disc, mmy, bey = [], [], []
        for row in rows:
            disc.append([100 * 1e-4 * row["DSM"] / 360])
            mmy.append([100 * 1e-4 * row["DSM"] / 360])
            bey.append([100 * 1e-4 * row["DSM"] / 365])
        return multi_out(it, [np.array(disc), np.array(mmy),
                              np.array(bey)])

    # ---------- discount / rate conversion ----------

    def tmfactor_one(settle, maturity, basis=0, eom_rule=1):
        """Semiannual quasi-coupon time factor."""
        prev, future = coupon_schedule(settle, maturity, 2,
                                       eom_rule)
        nxt = future[0]
        if basis == 0:
            w = (nxt - settle).days / (nxt - prev).days
        elif basis in (1, 4):
            w = days360_us(settle, nxt) / 180
        elif basis in (5, 6):
            w = days360_eu(settle, nxt) / 180
        elif basis == 2:
            w = (nxt - settle).days * 2 / 360
        else:
            w = (nxt - settle).days * 2 / 365
        return (len(future) - 1) + w

    def disc_rate_convert(name, comp, x, dt, to_disc):
        if np.any(dt <= 0):
            err(name, "EndTimes بزرگ‌تر از StartTimes است")
        if to_disc:
            if comp == -1:
                return np.exp(-x * dt)
            if comp == 0:
                denom = 1 + x * dt
                if np.any(denom <= 0):
                    err(name, "Rates به عامل تنزیل مثبت نمی‌رسد")
                return 1 / denom
            if np.any(x <= -comp):
                err(name, "Rates بزرگ‌تر از -Compounding است")
            return np.exp(-dt * np.log1p(x / comp))
        if np.any(x <= 0):
            err(name, "Disc مثبت است")
        if comp == -1:
            return -np.log(x) / dt
        if comp == 0:
            return (1 / x - 1) / dt
        return comp * np.expm1(-np.log(x) / dt)

    def make_disc_rate(to_disc):
        name = "rate2disc" if to_disc else "disc2rate"
        x_label = "Rates" if to_disc else "Disc"

        def fn(it, a):
            if len(a) not in (3, 4, 5, 6, 7):
                err(name, "سه تا هفت ورودی می‌خواهد: "
                    f"{name}(Compounding,{x_label},EndTimes,"
                    "StartTimes) یا صورت تاریخی با "
                    "ValuationDate و Basis و EndMonthRule")
            comp = int_in(name, a[0], "Compounding",
                          (-1, 0, 1, 2, 3, 4, 6, 12, 365))
            x = num(name, a[1], x_label)
            if x.size == 0:
                err(name, f"{x_label} تهی نیست")
            if len(a) >= 5:
                # date form
                ends = date_array(name, a[2], "EndDates").ravel()
                if ends.size not in (1, x.shape[0]):
                    err(name, "EndDates بردار هم‌طول شمار "
                        "سطرهای ورودی است")
                if ends.size == 1 and x.shape[0] > 1:
                    ends = np.repeat(ends, x.shape[0])
                valuation = date_array(
                    name, a[4], "ValuationDate")
                if valuation.size != 1:
                    err(name, "ValuationDate اسکالر است")
                valuation = valuation.ravel()[0]
                basis = check_basis(
                    name, scalar_num(name, a[5], "Basis")) \
                    if len(a) >= 6 and not is_empty(a[5]) else 0
                eom = int_in(name, a[6], "EndMonthRule", (0, 1)) \
                    if len(a) >= 7 and not is_empty(a[6]) else 1
                if is_empty(a[3]):
                    starts = np.array(
                        [valuation] * x.shape[0], dtype=object)
                else:
                    starts = date_array(
                        name, a[3], "StartDates").ravel()
                    if starts.size not in (1, x.shape[0]):
                        err(name, "StartDates تهی یا بردار "
                            "هم‌طول شمار سطرهای ورودی است")
                    if starts.size == 1 and x.shape[0] > 1:
                        starts = np.repeat(starts, x.shape[0])

                def times(dates):
                    out = []
                    for d in dates:
                        if d < valuation:
                            err(name, "تاریخ‌ها پیش از "
                                "ValuationDate نیستند")
                        if d == valuation:
                            out.append(0.0)
                        elif comp == 365:
                            out.append(float(
                                (d - valuation).days))
                        else:
                            tf = tmfactor_one(valuation, d,
                                              basis, eom)
                            out.append(tf / 2 * comp
                                       if comp > 0 else tf / 2)
                    return np.array(out, dtype=float)

                end_t = times(ends)
                start_t = times(starts)
                dt = (end_t - start_t).reshape(-1, 1)
                out = disc_rate_convert(name, comp, x, dt,
                                        to_disc)
                return multi_out(
                    it, [out, end_t.reshape(-1, 1),
                         start_t.reshape(-1, 1)])
            ends = num(name, a[2], "EndTimes")
            starts = num(name, a[3], "StartTimes") \
                if len(a) == 4 else np.zeros((1, 1))
            try:
                ends_b, starts_b = np.broadcast_arrays(
                    ends, starts)
            except ValueError:
                err(name, "اندازهٔ EndTimes و StartTimes "
                    "نمی‌خواند")
            if ends_b.shape == x.shape:
                dt = ends_b - starts_b
            elif ends_b.size == x.shape[0] \
                    and min(ends_b.shape) == 1:
                dt = (ends_b.ravel()
                      - starts_b.ravel()).reshape(-1, 1)
            elif ends_b.size == 1:
                dt = np.full((x.shape[0], 1),
                             float(ends_b.ravel()[0]
                                   - starts_b.ravel()[0]))
            else:
                err(name, "EndTimes بردار هم‌طول شمار سطرهای "
                    "ورودی است")
            out = disc_rate_convert(name, comp, x, dt, to_disc)
            return multi_out(
                it, [out,
                     np.asarray(ends_b, dtype=float).reshape(
                         -1, 1) if ends_b.size == x.shape[0]
                     else np.full((x.shape[0], 1),
                                  float(ends_b.ravel()[0])),
                     np.asarray(starts_b, dtype=float).reshape(
                         -1, 1) if starts_b.size == x.shape[0]
                     else np.full((x.shape[0], 1),
                                  float(starts_b.ravel()[0]))])
        return fn

    # ---------- coupon family and daysdif ----------

    _CPN_OPTS = ["Period", "Basis", "EndMonthRule", "IssueDate",
                 "FirstCouponDate", "LastCouponDate",
                 "StartDate"]

    def coupon_rows(name, a):
        if len(a) < 2:
            err(name, "دو ورودی می‌خواهد: "
                f"{name}(Settle,Maturity,Period,Basis,"
                "EndMonthRule)")
        opts = {}
        if len(a) >= 3 and text_items(a[2]) is not None:
            opts = name_value(name, list(a[2:]), _CPN_OPTS)
        else:
            keys = ["Period", "Basis", "EndMonthRule",
                    "IssueDate", "FirstCouponDate",
                    "LastCouponDate", "StartDate"]
            if len(a) > 2 + len(keys):
                err(name, "ورودی بیش از اندازه است")
            for key, v in zip(keys, a[2:]):
                opts[key] = v
        for key in ("IssueDate", "FirstCouponDate",
                    "LastCouponDate", "StartDate"):
            if key in opts and not is_empty(opts[key]):
                err(name, f"گزینهٔ '{key}' پشتیبانی نمی‌شود؛ "
                    "تاریخ‌های کوپن از Maturity ساخته می‌شوند "
                    "(کوپن نامنظم نیست)")
        specs = [("Settle", "date", a[0]),
                 ("Maturity", "date", a[1])]
        for key, dflt in (("Period", 2), ("Basis", 0),
                          ("EndMonthRule", 1)):
            v = opts.get(key, np.array([[float(dflt)]]))
            if is_empty(v):
                v = np.array([[float(dflt)]])
            specs.append((key, "num", v))
        rows = conforming_rows(name, specs)
        for row in rows:
            if row["Settle"] >= row["Maturity"]:
                err(name, "Settle پیش از Maturity است")
            period = row["Period"]
            if period != int(period) or int(period) \
                    not in (1, 2, 3, 4, 6, 12):
                err(name, "Period یکی از 1، 2، 3، 4، 6، 12 "
                    "است (0 کوپن‌صفر پشتیبانی نمی‌شود)")
            if row["EndMonthRule"] not in (0.0, 1.0):
                err(name, "EndMonthRule صفر یا یک است")
            row["Period"] = int(period)
            row["EndMonthRule"] = int(row["EndMonthRule"])
            row["Basis"] = check_basis(name, row["Basis"])
            prev, future = coupon_schedule(
                row["Settle"], row["Maturity"], row["Period"],
                row["EndMonthRule"])
            row["Prev"] = prev
            row["Future"] = future
        return rows

    def make_coupon(kind):
        name = kind

        def fn(it, a):
            rows = coupon_rows(name, a)
            out = []
            for row in rows:
                prev, future = row["Prev"], row["Future"]
                nxt = future[0]
                basis = row["Basis"]
                if kind in ("cpndaten", "cpndatenq"):
                    val = datenum_of(nxt)
                elif kind in ("cpndatep", "cpndatepq"):
                    val = datenum_of(prev)
                elif kind == "cpncount":
                    val = float(len(future))
                elif kind == "cpndaysn":
                    val = float(counted_days(row["Settle"], nxt,
                                             basis))
                elif kind == "cpndaysp":
                    val = float(counted_days(prev, row["Settle"],
                                             basis))
                else:  # cpnpersz
                    val = float(counted_days(prev, nxt, basis))
                out.append([val])
            return np.array(out, dtype=float)
        return fn

    def daysdif(it, a):
        name = "daysdif"
        if len(a) not in (2, 3):
            err(name, "دو یا سه ورودی می‌خواهد: "
                "NumDays = daysdif(StartDate,EndDate,Basis)")
        d1 = date_array(name, a[0], "StartDate")
        d2 = date_array(name, a[1], "EndDate")
        basis = num(name, a[2], "Basis") \
            if len(a) == 3 else np.zeros((1, 1))
        try:
            d1, d2, basis = np.broadcast_arrays(d1, d2, basis)
        except ValueError:
            err(name, "ابعاد StartDate و EndDate و Basis "
                "با هم نمی‌خواند")
        out = np.empty(d1.shape, dtype=float)
        for idx in np.ndindex(d1.shape):
            b = check_basis(name, float(basis[idx]))
            out[idx] = counted_days(d1[idx], d2[idx], b)
        return out

    # ---------- registration ----------

    S = {}

    def add(nm, fn, help_text, arity, category=cat_fin):
        S[nm] = (fn, help_text, arity, category)

    add("blsimpv", blsimpv,
        "Volatility = blsimpv(Price,Strike,Rate,Time,Value,"
        "'Yield',Yield,'Class','call','Limit',10,"
        "'Tolerance',1e-6)\n"
        "نوسان ضمنی بلک-شولز از قیمت گزینه؛ Class برابر "
        "'call' (پیش‌فرض) یا 'put' یا true و false است و "
        "Yield بازده سود است. قیمت بیرون بازهٔ بدون آربیتراژ "
        "یا نیازمند نوسان بالای Limit مقدار NaN می‌دهد و "
        "Rate منفی خطاست.\n"
        "مثال: v = blsimpv(100,100,0.05,1,10.4506)",
        (-1, 1), cat_opt)
    add("blslambda", blslambda,
        "[CallEl,PutEl] = blslambda(Price,Strike,Rate,Time,"
        "Volatility,Yield)\n"
        "کشسانی بلک-شولز، یعنی delta*Price/قیمت گزینه، برای "
        "خرید و فروش؛ Yield پیش‌فرض صفر است و ورودی‌ها "
        "برودکست می‌شوند.\n"
        "مثال: [c,p] = blslambda(100,100,0.05,1,0.2)",
        (-1, 2), cat_opt)
    add("binprice", binprice,
        "[AssetPrice,OptionValue] = binprice(Price,Strike,"
        "Rate,Time,Increment,Volatility,Flag,DividendRate,"
        "Dividend,ExDiv)\n"
        "درخت دوجمله‌ای Cox-Ross-Rubinstein اختیار آمریکایی؛ "
        "Flag یک خرید و صفر فروش است، Increment چنان تنظیم "
        "می‌شود که Time/Increment صحیح شود و خروجی‌ها ماتریس "
        "مثلثی بالای درخت‌اند. Dividend و ExDiv سود گسسته "
        "به واحد دوره‌اند و با آن‌ها DividendRate صفر است.\n"
        "مثال: [a,v] = binprice(52,50,0.1,5/12,1/12,0.4,0,"
        "0,2.06,3.5)",
        (-1, 2), cat_opt)
    add("bnddury", make_bnddur(False),
        "[ModDuration,YearDuration,PerDuration] = "
        "bnddury(Yield,CouponRate,Settle,Maturity,Period,"
        "Basis)\n"
        "مدت اوراق از بازده؛ Period پیش‌فرض 2 و Basis "
        "پیش‌فرض 0 است و گزینه‌های نام-مقدار Face و "
        "CompoundingFrequency و DiscountBasis و EndMonthRule "
        "نیز هست. ورودی‌ها اسکالر یا بردار هم‌طول‌اند و "
        "خروجی ستونی است.\n"
        "مثال: [m,y,p] = bnddury(0.04,0.055,'02-Aug-1999',"
        "'15-Jun-2004',2,0)",
        (-1, 3))
    add("bnddurp", make_bnddur(True),
        "[ModDuration,YearDuration,PerDuration] = "
        "bnddurp(Price,CouponRate,Settle,Maturity,Period,"
        "Basis)\n"
        "مدت اوراق از قیمت پاک؛ نخست بازده از قیمت حل "
        "می‌شود. Period پیش‌فرض 2 و Basis پیش‌فرض 0 است.\n"
        "مثال: [m,y,p] = bnddurp(106,0.055,'02-Aug-1999',"
        "'15-Jun-2004',2,0)",
        (-1, 3))
    add("bndconvy", make_bndconv(False),
        "[YearConvexity,PerConvexity] = bndconvy(Yield,"
        "CouponRate,Settle,Maturity,Period,Basis)\n"
        "تحدب اوراق از بازده؛ Period پیش‌فرض 2 و Basis "
        "پیش‌فرض 0 است و PerConvexity روی "
        "CompoundingFrequency است.\n"
        "مثال: [y,p] = bndconvy(0.04,0.055,'02-Aug-1999',"
        "'15-Jun-2004',2,0)",
        (-1, 2))
    add("bndconvp", make_bndconv(True),
        "[YearConvexity,PerConvexity] = bndconvp(Price,"
        "CouponRate,Settle,Maturity,Period,Basis)\n"
        "تحدب اوراق از قیمت پاک؛ نخست بازده از قیمت حل "
        "می‌شود. Period پیش‌فرض 2 و Basis پیش‌فرض 0 است.\n"
        "مثال: [y,p] = bndconvp(106,0.055,'02-Aug-1999',"
        "'15-Jun-2004',2,0)",
        (-1, 2))
    add("cfdur", cfdur,
        "[Duration,ModDuration] = cfdur(CashFlow,Yield)\n"
        "مدت جریان نقدی دوره‌ای (بی تاریخ)؛ CashFlow بردار "
        "یا ماتریسی است که هر ستونش یک جریان است و Yield "
        "اسکالر یا بردار هم‌طول ستون‌هاست.\n"
        "مثال: [d,m] = cfdur([2.5 2.5 102.5],0.025)",
        (-1, 2))
    add("cfconv", cfconv,
        "CFlowConvexity = cfconv(CashFlow,Yield)\n"
        "تحدب جریان نقدی دوره‌ای؛ CashFlow بردار و Yield "
        "اسکالر است.\n"
        "مثال: c = cfconv([2.5 2.5 102.5],0.025)",
        (-1, 1))
    add("cfport", cfport,
        "[CFBondDate,AllDates,AllTF,IndByBond] = "
        "cfport(CFlowAmounts,CFlowDates,TFactors)\n"
        "نگاشت جریان‌های پرتفوی روی تاریخ‌های یکتای مرتب؛ "
        "خانهٔ خالی در مبلغ و تاریخ هر دو NaN است، "
        "CFBondDate در تاریخ بی جریان صفر است و بی TFactors "
        "مقدار AllTF روز از نخستین تاریخ است.\n"
        "مثال: [b,ad,at,ib] = cfport([2 102;2.5 102.5],"
        "[datenum('15-Aug-1999') datenum('15-Aug-2000');"
        "datenum('15-Dec-1999') datenum('15-Dec-2000')])",
        (-1, 4))
    add("tbillprice", tbillprice,
        "Price = tbillprice(Rate,Settle,Maturity,Type)\n"
        "قیمت سند خزانه با ارزش اسمی 100؛ Type یک بازده "
        "بازار پول (پیش‌فرض)، دو بازده معادل اوراق و سه "
        "نرخ تنزیل است.\n"
        "مثال: p = tbillprice(0.045,'01-Oct-2002',"
        "'31-Mar-2003',2)",
        (-1, 1))
    add("tbillyield", tbillyield,
        "[MMYield,BEYield,Discount] = tbillyield(Price,"
        "Settle,Maturity)\n"
        "بازده بازار پول و بازده معادل اوراق و نرخ تنزیل "
        "سند خزانه از قیمت، با ارزش اسمی 100.\n"
        "مثال: [m,b,d] = tbillyield(98.75,'01-Oct-2002',"
        "'31-Mar-2003')",
        (-1, 3))
    add("tbillrepo", tbillrepo,
        "TBEDiscount = tbillrepo(RepoRate,InitialDiscount,"
        "PurchaseDate,SaleDate,Maturity)\n"
        "نرخ تنزیل سربه‌سر فروش سند خزانه پس از نگهداری با "
        "نرخ بازخرید RepoRate از تنزیل آغازین "
        "InitialDiscount.\n"
        "مثال: d = tbillrepo(0.0149,0.0161,'26-Sep-2002',"
        "'26-Oct-2002','26-Dec-2002')",
        (-1, 1))
    add("tbillval01", tbillval01,
        "[Val01Disc,Val01MMY,Val01BEY] = "
        "tbillval01(Settle,Maturity)\n"
        "ارزش یک نقطهٔ پایه (0.0001) نرخ تنزیل و بازده "
        "بازار پول و بازده معادل اوراق سند خزانه.\n"
        "مثال: [a,b,c] = tbillval01('01-Mar-2003',"
        "'30-Jun-2003')",
        (-1, 3))
    add("tbilldisc2yield", tbilldisc2yield,
        "[BEYield,MMYield] = tbilldisc2yield(Discount,"
        "Settle,Maturity)\n"
        "بدل نرخ تنزیل سند خزانه به بازده معادل اوراق و "
        "بازده بازار پول.\n"
        "مثال: [b,m] = tbilldisc2yield(0.0249,"
        "'01-Oct-2002','31-Mar-2003')",
        (-1, 2))
    add("tbillyield2disc", tbillyield2disc,
        "Discount = tbillyield2disc(Yield,Settle,Maturity,"
        "Type)\n"
        "بدل بازده سند خزانه به نرخ تنزیل؛ Type یک بازده "
        "بازار پول (پیش‌فرض) و دو بازده معادل اوراق است.\n"
        "مثال: d = tbillyield2disc(0.0252,'01-Oct-2002',"
        "'31-Mar-2003',1)",
        (-1, 1))
    add("disc2rate", make_disc_rate(False),
        "Rates = disc2rate(Compounding,Disc,EndTimes,"
        "StartTimes)\n"
        "نرخ صفر از عامل تنزیل؛ Compounding یکی از -1 و 0 "
        "و 1 و 2 و 3 و 4 و 6 و 12 و 365 است و زمان‌ها به "
        "واحد دورهٔ مرکب‌اند (برای 365 روز و برای -1 و 0 "
        "سال). صورت تاریخی با EndDates و StartDates و "
        "ValuationDate نیز هست.\n"
        "مثال: r = disc2rate(2,[0.9756;0.9426;0.8799],"
        "[1;2;4])",
        (-1, 3))
    add("rate2disc", make_disc_rate(True),
        "Disc = rate2disc(Compounding,Rates,EndTimes,"
        "StartTimes)\n"
        "عامل تنزیل از نرخ صفر؛ Compounding یکی از -1 و 0 "
        "و 1 و 2 و 3 و 4 و 6 و 12 و 365 است و زمان‌ها به "
        "واحد دورهٔ مرکب‌اند (برای 365 روز و برای -1 و 0 "
        "سال). صورت تاریخی با EndDates و StartDates و "
        "ValuationDate نیز هست.\n"
        "مثال: d = rate2disc(2,[0.05;0.06;0.065],[1;2;4])",
        (-1, 3))
    add("cpncount", make_coupon("cpncount"),
        "NumCoupons = cpncount(Settle,Maturity,Period,"
        "Basis,EndMonthRule)\n"
        "شمار پرداخت‌های کوپن مانده تا سررسید؛ Period "
        "پیش‌فرض 2 و Basis پیش‌فرض 0 و EndMonthRule "
        "پیش‌فرض 1 است.\n"
        "مثال: n = cpncount('10-Dec-1997','10-Jun-2004')",
        (-1, 1))
    add("cpndaten", make_coupon("cpndaten"),
        "NextCouponDate = cpndaten(Settle,Maturity,Period,"
        "Basis,EndMonthRule)\n"
        "تاریخ کوپن بعدی، اکیداً پس از Settle، به صورت "
        "datenum؛ Period پیش‌فرض 2 و EndMonthRule پیش‌فرض "
        "1 است.\n"
        "مثال: d = cpndaten('30-May-1997','30-Nov-2002')",
        (-1, 1))
    add("cpndatep", make_coupon("cpndatep"),
        "PrevCouponDate = cpndatep(Settle,Maturity,Period,"
        "Basis,EndMonthRule)\n"
        "تاریخ کوپن پیشین، در Settle یا پیش از آن، به صورت "
        "datenum.\n"
        "مثال: d = cpndatep('10-Dec-1997','10-Jun-2004')",
        (-1, 1))
    add("cpndatenq", make_coupon("cpndatenq"),
        "NextQuasiCouponDate = cpndatenq(Settle,Maturity,"
        "Period,Basis,EndMonthRule)\n"
        "تاریخ شبه‌کوپن بعدی به صورت datenum؛ در ساختار "
        "هم‌زمان برابر تاریخ کوپن بعدی است.\n"
        "مثال: d = cpndatenq('30-May-1997','30-Nov-2002')",
        (-1, 1))
    add("cpndatepq", make_coupon("cpndatepq"),
        "PrevQuasiCouponDate = cpndatepq(Settle,Maturity,"
        "Period,Basis,EndMonthRule)\n"
        "تاریخ شبه‌کوپن پیشین به صورت datenum؛ در ساختار "
        "هم‌زمان برابر تاریخ کوپن پیشین است.\n"
        "مثال: d = cpndatepq('10-Dec-1997','10-Jun-2004')",
        (-1, 1))
    add("cpndaysn", make_coupon("cpndaysn"),
        "DaysToNext = cpndaysn(Settle,Maturity,Period,"
        "Basis,EndMonthRule)\n"
        "روزهای شمرده‌شده با Basis از Settle تا کوپن بعدی.\n"
        "مثال: d = cpndaysn('10-Dec-1997','10-Jun-2004')",
        (-1, 1))
    add("cpndaysp", make_coupon("cpndaysp"),
        "DaysSincePrev = cpndaysp(Settle,Maturity,Period,"
        "Basis,EndMonthRule)\n"
        "روزهای شمرده‌شده با Basis از کوپن پیشین تا Settle.\n"
        "مثال: d = cpndaysp('10-Dec-1997','10-Jun-2004')",
        (-1, 1))
    add("cpnpersz", make_coupon("cpnpersz"),
        "PeriodSize = cpnpersz(Settle,Maturity,Period,"
        "Basis,EndMonthRule)\n"
        "روزهای شمرده‌شده با Basis در دورهٔ کوپنی که "
        "Settle در آن است.\n"
        "مثال: d = cpnpersz('10-Dec-1997','10-Jun-2004')",
        (-1, 1))
    add("daysdif", daysdif,
        "NumDays = daysdif(StartDate,EndDate,Basis)\n"
        "شمار روز میان دو تاریخ با مبنای Basis: 0 و 2 و 3 "
        "واقعی، 1 و 4 آمریکایی 30/360 و 5 و 6 اروپایی "
        "30/360؛ ورودی‌ها ماتریس هم‌ابعاد یا اسکالر "
        "پخش‌شونده‌اند.\n"
        "مثال: d = daysdif('01-Jan-2024','01-Jul-2024',1)",
        (-1, 1))
    return S
