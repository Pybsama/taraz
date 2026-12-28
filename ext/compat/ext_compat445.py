"""گام ۴۴۵ (Lane 1) — بستن نقص‌های D1 تا D9 خانوادهٔ مالی
در fuzz442-fa.md.

حکم هر نقص:
D1 بسته شد: نرخ بدون ریسک منفی در blsprice و blsdelta و
blsgamma و blsvega و blstheta و blsrho (و impvol خانه)
خطای نام‌دار است؛ مستندات Rate را «positive decimal»
می‌خواند و blscheck نرخ منفی را خطا می‌داند، همان که
blsimpv و blslambda گام ۴۴۲ اجرا می‌کردند.
D2 بسته شد: Period صفر (کوپن‌صفر) در خانوادهٔ اوراق و
کوپن و cfamounts پذیرفته است؛ فقط جریان Face در سررسید
است و بهرهٔ انباشته صفر.
D3 و D4 بسته شدند: Basis هفت تا سیزده در اوراق و yearfrac
و daysdif و accrfrac و خانوادهٔ کوپن و cfprice/cfyield و
discrate/prdisc هست: 7 واقعی/365 ژاپنی (29 فوریه شمرده
نمی‌شود)، 8 واقعی/واقعی ICMA، 9 واقعی/360 ICMA، 10
واقعی/365 ICMA، 11 روش 30E/360 ICMA، 12 واقعی/365 ISDA
(بخش کبیسه بر 366 و بخش عادی بر 365)، 13 ‏BUS/252.
پیش‌فرض CompoundingFrequency برای Basis صفر تا هفت و
سیزده نیم‌ساله (2) و برای هشت تا دوازده سالانه (1) است و
DiscountBasis پیش‌فرض برای صفر تا هفت صفر و برای هشت تا
سیزده همان Basis است (صفحهٔ bndprice در بخش الگوریتم
برای 13 صفر می‌گوید و در شرح گزینه خلافش را؛ شرح گزینه و
cfamounts گرفته شد). گزینهٔ صریح همیشه حاکم است.
D5 بسته شد: IssueDate و FirstCouponDate و LastCouponDate
و StartDate و LastCouponInterest برابر 'simple' در
خانوادهٔ اوراق و کوپن و cfamounts/cfdates/cftimes هست.
هم‌زمان‌سازی جدول شبه‌کوپن: نخست FirstCouponDate، سپس
LastCouponDate، سپس Maturity. مبلغ کوپن نخست نامنظم
c برابر کسر شبه‌کوپنی IssueDate تا FirstCouponDate و
بهرهٔ جریان سررسید c برابر کسر شبه‌کوپنی از آخرین کوپن
واقعی تا Maturity است (هر دو با مثال‌های مستند سنجیده
شدند: قیمت 113.5977 و بهرهٔ 0.5855؛ بازده 0.0659) و
بهرهٔ انباشته از IssueDate در دورهٔ نخست و از آخرین کوپن
واقعی پس از آن شمرده می‌شود. 'simple' در دورهٔ آخر تنزیل
سادهٔ کسر دوره است (مثال مستند Basis هشت: 103.4743).
D6 رد شد به‌عنوان نقص اثبات‌نشده: رفتار MATLAB برای
یونانی در T=0 یا sigma=0 از سند قطعی نشد؛ خطای نام‌دار
خانه می‌ماند و ماندهٔ صادقانه است.
D7 بسته شد: bndyield (و صورت‌های p و cfyield) با حل
لگاریتمی پایدار روی log1p(Yield/freq) و log-sum-exp حل
می‌شود؛ خطای خام پایتون و زیرریز پایهٔ تنزیل نیست و قیمت
ناممکن EvalError نام‌دار است.
D8 بسته شد: cfprice/cfyield با عامل زمانی شبه‌کوپنی
تنزیل می‌کنند (Price = Σ CF/(1+Yield/F)^TF) نه کسر سال
تقویمی؛ مثال مستند 28.4999 و 36.1689 و 25.8195 دقیق
می‌نشیند. نگهبان‌های test_cf109 و test_compat353 با
معنای کهنه نوشته شده‌اند و هماهنگ‌کننده باید بدلشان کند.
D9 نیمه بسته و نیمه رد شد: blkprice و blkimpv و cfplot و
lbusdate و fbusdate و wrkdydif ساخته شدند (+6 نام).
ادعای کاتالوگ برای blkdelta و blkgamma و blklambda و
blkrho و blktheta و blkvega رد است: فهرست توابع Price
Derivative Instruments در MathWorks برای مدل Black فقط
blkprice و blkimpv دارد و هیچ‌کدام از آن شش نام سند
ندارد؛ ساختنشان عددسازی نام بود. پین D9 در test_fuzz442
چون هر دوازده نام را می‌خواهد همچنان expectedFailure
می‌ماند تا هماهنگ‌کننده اصلاحش کند.

قراردادهای پین‌شده و مانده‌های صادقانه: معنای Basis صفر
خانه حفظ شد (روزهای واقعی بر روزهای StartDate تا یک سال
پس از آن) و Basis هشت همان است؛ شمارش روز cpndaysn و
cpndaysp و cpnpersz و daysdif و بهرهٔ انباشته برای Basis
یک و چهار آمریکایی 30/360 بی قاعدهٔ فوریهٔ SIA/BMA و
برای پنج و شش و یازده اروپایی است (پین گام ۴۴۲)، حال
آنکه yearfrac قواعد فوریهٔ مستند را دارد. کسر تنزیل اوراق
w = 1 - accrfrac(DiscountBasis) خانه است و عامل cfprice
کسر ماندهٔ دورهٔ شبه‌کوپنی جاری با Basis است؛ برای
Basisهای مخرج‌ثابت این دو اندکی فرق می‌کنند و هر دو پین
خانه‌اند. StartDate آغاز مؤثر است: تسویهٔ مؤثر
max(Settle,StartDate) و قیمت از همان تاریخ است؛ با MATLAB
زنده سنجیده نشده. 'simple' فقط وقتی یک جریان مانده است
اثر می‌کند. CompoundingFrequency برابر 365 در cfprice
پذیرفتهٔ خانه است (سند 1 تا 12 را می‌گوید) و عاملش روزهای
شمرده‌شده است. تقویم تعطیلات پیش‌فرض MATLAB در
fbusdate/lbusdate نیست: بی Holiday صریح فقط آخر هفته
مانع روز کاری است و [] نیز همین است (قرارداد خانهٔ
isbusday). cfplot سری‌های عمودی را با plot خانه می‌کشد و
handle تهی برمی‌گرداند؛ ShowAmnt و Groups و Stacked و
DateFormat و DateSpacing اعتبارسنجی می‌شوند اما برچسب و
گروه‌بندی واقعی رسم نمی‌شود. Method در blkimpv فقط
'jackel2016' پذیرفته است و حل دوبخشی است. cpncount در
Period صفر یک و cpndaten سررسید است. CouponRate در
Period صفر نادیده گرفته می‌شود. بازده مثال مستند کوپن
نخست و آخر نامنظم 0.06584 می‌شود و سند 0.0659 می‌گوید؛
اختلاف در بهرهٔ کسر دورهٔ آخر با شمارش Basis است و
ماندهٔ صادقانه می‌ماند.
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
    cat_date = "تاریخ و زمان"

    import mr as _mr
    ORIG = dict(_mr.BUILTINS)
    HELP = dict(_mr.BUILTIN_HELP)
    ARITY = dict(_mr.BUILTIN_ARITY)
    CATEGORY = {}
    for title, names in _mr._HELP_CATEGORIES:
        for nm in names:
            CATEGORY[nm] = title

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    # ---------- generic helpers (house pattern, fuzz442) ----------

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
        """specs: (key, kind, value); kind num/date; scalar or
        vector, vectors share one length.  Returns list of dicts;
        a value of None stays None for every row."""
        cols = {}
        n = 1
        for key, kind, v in specs:
            if v is None:
                cols[key] = None
                continue
            a = date_array(name, v, key) if kind == "date" \
                else num(name, v, key)
            if a.ndim != 2 or min(a.shape) != 1:
                err(name, f"{key} اسکالر یا بردار است")
            cols[key] = a.ravel()
            n = max(n, a.size)
        for key, kind, v in specs:
            if cols[key] is not None and cols[key].size not in (1, n):
                err(name, f"{key} اسکالر یا بردار {n}تایی است "
                    "(یک مقدار برای هر اوراق)")
        rows = []
        for j in range(n):
            row = {}
            for key, kind, v in specs:
                src = cols[key]
                if src is None:
                    row[key] = None
                else:
                    val = src[0] if src.size == 1 else src[j]
                    row[key] = val if kind == "date" else float(val)
            rows.append(row)
        return rows

    # ---------- day count, Basis 0..13 ----------

    def check_basis(name, x):
        if x != int(x) or not 0 <= int(x) <= 13:
            err(name, "Basis عدد صحیح 0 تا 13 است")
        return int(x)

    def feb_last(d):
        return d.month == 2 and d.day == \
            calendar.monthrange(d.year, 2)[1]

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

    def days360_yf(d1, d2, basis):
        """Documented February/31st rules for yearfrac."""
        a, b = d1.day, d2.day
        if basis == 1:          # SIA
            if feb_last(d1) and feb_last(d2):
                b = 30
            if a == 31 or feb_last(d1):
                a = 30
            if a == 30 and b == 31:
                b = 30
        elif basis == 4:        # PSA/BMA
            if a == 31 or feb_last(d1):
                a = 30
            if a == 30 and b == 31:
                b = 30
        elif basis == 5:        # ISDA: February actual
            if a == 31:
                a = 30
            if a == 30 and b == 31:
                b = 30
        else:                   # 6, 11 European 30E/360
            a, b = min(a, 30), min(b, 30)
        return (d2.year - d1.year) * 360 \
            + (d2.month - d1.month) * 30 + (b - a)

    def japanese_days(d1, d2):
        """Actual days ignoring 29 February (Basis 7)."""
        if d2 < d1:
            return -japanese_days(d2, d1)
        days = (d2 - d1).days
        for y in range(d1.year, d2.year + 1):
            if calendar.isleap(y):
                feb29 = datetime.date(y, 2, 29)
                if d1 < feb29 <= d2:
                    days -= 1
        return days

    def is_busday_date(d, holidays=()):
        return d.weekday() < 5 and d not in holidays

    def busdays_between(d1, d2):
        """Business days in (d1, d2], signed (Basis 13)."""
        if d2 < d1:
            return -busdays_between(d2, d1)
        n = (d2 - d1).days
        weeks, rem = divmod(n, 7)
        count = weeks * 5
        d = d1 + datetime.timedelta(days=weeks * 7)
        for _ in range(rem):
            d += datetime.timedelta(days=1)
            if d.weekday() < 5:
                count += 1
        return count

    def counted_days(d1, d2, basis):
        """House counted days (cpn family, daysdif, accrued)."""
        if basis in (1, 4):
            return days360_us(d1, d2)
        if basis in (5, 6, 11):
            return days360_eu(d1, d2)
        if basis == 7:
            return japanese_days(d1, d2)
        if basis == 13:
            return busdays_between(d1, d2)
        return (d2 - d1).days

    def yearfrac_one(d1, d2, basis):
        if basis in (0, 8):
            # house Basis 0: actual / days to one year after start
            try:
                nxt = datetime.date(d1.year + 1, d1.month, d1.day)
            except ValueError:
                nxt = datetime.date(d1.year + 1, d1.month, 28)
            return (d2 - d1).days / (nxt - d1).days
        if basis in (2, 9):
            return (d2 - d1).days / 360.0
        if basis in (3, 10):
            return (d2 - d1).days / 365.0
        if basis == 7:
            return japanese_days(d1, d2) / 365.0
        if basis == 12:         # actual/365 ISDA split
            if d2 < d1:
                return -yearfrac_one(d2, d1, basis)
            total, cur = 0.0, d1
            while cur < d2:
                nxt = min(datetime.date(cur.year + 1, 1, 1), d2)
                total += (nxt - cur).days / (
                    366 if calendar.isleap(cur.year) else 365)
                cur = nxt
            return total
        if basis == 13:
            return busdays_between(d1, d2) / 252.0
        if d2 < d1:
            return -yearfrac_one(d2, d1, basis)
        return days360_yf(d1, d2, basis) / 360.0

    def seg_frac(a, b, qp, qn, period, basis):
        """Accrued-style fraction of segment [a,b] inside the
        quasi period [qp,qn], in period units (house accrfrac
        semantics extended to Basis 7..13)."""
        if basis in (0, 8):
            return (b - a).days / (qn - qp).days
        if basis in (1, 4):
            return days360_us(a, b) / (360 / period)
        if basis in (5, 6, 11):
            return days360_eu(a, b) / (360 / period)
        if basis in (2, 9):
            return (b - a).days * period / 360
        if basis in (3, 10):
            return (b - a).days * period / 365
        if basis == 7:
            return japanese_days(a, b) * period / 365
        if basis == 12:
            return yearfrac_one(a, b, 12) * period
        return busdays_between(a, b) * period / 252  # 13

    # ---------- quasi-coupon grid ----------

    def add_months(d, months, eom=False):
        y = d.year + (d.month - 1 + months) // 12
        m = (d.month - 1 + months) % 12 + 1
        last = calendar.monthrange(y, m)[1]
        return datetime.date(y, m,
                             last if eom else min(d.day, last))

    def eom_flag(sync, eom_rule):
        last = calendar.monthrange(sync.year, sync.month)[1]
        return bool(eom_rule) and sync.day == last and last <= 30

    def quasi_k(sync, step, eom, d):
        """k with quasi(k) <= d < quasi(k+1); quasi(0) = sync."""
        months = (d.year - sync.year) * 12 + (d.month - sync.month)
        k = months // step
        while add_months(sync, (k + 1) * step, eom) <= d:
            k += 1
        while add_months(sync, k * step, eom) > d:
            k -= 1
        return k

    def quasi_frac(a, b, sync, step, eom, period, basis):
        """Period-unit fraction of [a,b] decomposed by the quasi
        grid (odd first/last coupon interest, accrued)."""
        if b < a:
            return -quasi_frac(b, a, sync, step, eom, period, basis)
        total = 0.0
        cur = a
        guard = 0
        while cur < b:
            guard += 1
            if guard > 100000:
                err("bond", "جدول کوپن بیش از اندازه بلند است")
            k = quasi_k(sync, step, eom, cur)
            qp = add_months(sync, k * step, eom)
            qn = add_months(sync, (k + 1) * step, eom)
            seg_end = min(b, qn)
            if cur == qp and seg_end == qn:
                total += 1.0    # full quasi period counts one
            else:
                total += seg_frac(cur, seg_end, qp, qn, period,
                                  basis)
            cur = seg_end
        return total

    # ---------- D1: negative risk-free rate ----------

    def bls_guard(name):
        def fn(it, a):
            if len(a) >= 3:
                try:
                    r = np.asarray(as_array(a[2]), dtype=float)
                except Exception:
                    r = None
                if r is not None and r.size and np.any(r < 0):
                    err(name, "Rate منفی نیست (blscheck: نرخ بدون "
                        "ریسک منفی نمی‌شود)")
            return ORIG[name](it, a)
        return fn

    def impvol445(it, a):
        # impvol(price, S, K, r, T, q, 'call'): r is a[3]
        if len(a) >= 4:
            try:
                r = np.asarray(as_array(a[3]), dtype=float)
            except Exception:
                r = None
            if r is not None and r.size and np.any(r < 0):
                err("impvol", "Rate منفی نیست (blscheck: نرخ بدون "
                    "ریسک منفی نمی‌شود)")
        return ORIG["impvol"](it, a)

    # ---------- D9: Black model ----------

    def ncdf(x):
        return 0.5 * np.vectorize(math.erfc)(
            -np.asarray(x, dtype=float) / math.sqrt(2))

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

    def blk_price_pair(F, K, r, T, sig):
        vol_sqrt = sig * np.sqrt(np.maximum(T, 1e-300))
        d1 = (np.log(F / K) + 0.5 * sig ** 2 * T) \
            / np.maximum(vol_sqrt, 1e-300)
        d2 = d1 - vol_sqrt
        disc = np.exp(-r * T)
        call = disc * (F * ncdf(d1) - K * ncdf(d2))
        put = disc * (K * ncdf(-d2) - F * ncdf(-d1))
        flat = (T == 0) | (sig == 0)
        if np.any(flat):
            call = np.where(flat, disc * np.maximum(F - K, 0), call)
            put = np.where(flat, disc * np.maximum(K - F, 0), put)
        return call, put

    def blk_check(name, F, K, r, T):
        if np.any(F <= 0) or np.any(K <= 0):
            err(name, "Price و Strike مثبت‌اند")
        if np.any(r < 0):
            err(name, "Rate منفی نیست (blscheck: نرخ بدون ریسک "
                "منفی نمی‌شود)")
        if np.any(T < 0):
            err(name, "Time نامنفی است")

    def blkprice(it, a):
        name = "blkprice"
        if len(a) != 5:
            err(name, "پنج ورودی می‌خواهد: [CallPrice,PutPrice] = "
                "blkprice(Price,Strike,Rate,Time,Volatility)")
        F, K, r, T, sig = bs_broadcast(
            name, a,
            ("قیمت آتی Price", "قیمت اعمال Strike", "نرخ Rate",
             "زمان Time", "نوسان Volatility"),
            (0, 0, 0, 0, 0))
        blk_check(name, F, K, r, T)
        if np.any(sig < 0):
            err(name, "Volatility نامنفی است")
        call, put = blk_price_pair(F, K, r, T, sig)
        return multi_out(it, [call, put])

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
            arr = num(name, x, "Class")
            if arr.size != 1 or float(arr.ravel()[0]) not in (0.0, 1.0):
                err(name, "Class یکی از 'call' و 'put' یا "
                    "true و false است")
            return bool(arr.ravel()[0])

        if isinstance(v, (StringArray, CellArray)):
            grid = [[one(x) for x in row] for row in v.data]
            arr = np.array(grid, dtype=bool)
        elif text_of(v) is not None:
            arr = np.array([[one(v)]], dtype=bool)
        else:
            arr = num(name, v, "Class")
            if np.any((arr != 0) & (arr != 1)):
                err(name, "Class یکی از 'call' و 'put' یا "
                    "true و false است")
            arr = arr.astype(bool)
        try:
            return np.array(np.broadcast_to(arr, shape), dtype=bool)
        except ValueError:
            err(name, "اندازهٔ Class با ورودی‌ها نمی‌خواند")

    def blkimpv(it, a):
        name = "blkimpv"
        if len(a) < 5:
            err(name, "دست‌کم پنج ورودی می‌خواهد: Volatility = "
                "blkimpv(Price,Strike,Rate,Time,Value,'Limit',10,"
                "'Tolerance',1e-6,'Class','call')")
        limit_v, tol_v, class_v = 10.0, 1e-6, True
        rest = list(a[5:])
        if rest and text_of(rest[0]) is None \
                and not isinstance(rest[0], StringArray):
            # legacy positional Limit,Tolerance,Class
            if len(rest) > 3:
                err(name, "صورت جایگاهی سه ورودی اختیاری دارد: "
                    "Limit و Tolerance و Class")
            if len(rest) >= 1:
                limit_v = rest[0]
            if len(rest) >= 2:
                tol_v = rest[1]
            if len(rest) >= 3:
                class_v = rest[2]
        elif rest:
            opts = name_value(
                name, rest,
                ["Limit", "Tolerance", "Class", "Method"])
            limit_v = opts.get("Limit", limit_v)
            tol_v = opts.get("Tolerance", tol_v)
            class_v = opts.get("Class", class_v)
            if "Method" in opts:
                m = text_of(opts["Method"])
                if m is None or m.strip().lower() != "jackel2016":
                    err(name, "Method فقط 'jackel2016' پشتیبانی "
                        "می‌شود")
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
        value = num(name, a[4], "Value", allow_nan=True)
        F, K, r, T = bs_broadcast(
            name, [a[0], a[1], a[2], a[3]],
            ("قیمت آتی Price", "قیمت اعمال Strike", "نرخ Rate",
             "زمان Time"),
            (0, 0, 0, 0))
        try:
            F, K, r, T, value = np.broadcast_arrays(
                F, K, r, T, value)
        except ValueError:
            err(name, "اندازهٔ ورودی‌ها با هم نمی‌خواند")
        F, K, r, T, value = [np.array(v, dtype=float)
                             for v in (F, K, r, T, value)]
        blk_check(name, F, K, r, T)
        is_call = class_array(name, class_v, F.shape)
        out = np.full(F.shape, np.nan)
        for idx in np.ndindex(F.shape):
            f, k, rr, tt = F[idx], K[idx], r[idx], T[idx]
            val = value[idx]
            if tt == 0 or math.isnan(val):
                continue
            disc = math.exp(-rr * tt)
            floor = disc * max(f - k, 0.0) if is_call[idx] \
                else disc * max(k - f, 0.0)
            cap = disc * (f if is_call[idx] else k)
            eps = 1e-12 * (1 + cap)
            if val < floor - eps or val > cap + eps:
                continue
            if val <= floor + eps:
                out[idx] = 0.0
                continue
            if val >= cap - eps:
                continue

            def price_at(sig):
                c, p = blk_price_pair(
                    np.array([[f]]), np.array([[k]]),
                    np.array([[rr]]), np.array([[tt]]),
                    np.array([[sig]]))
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

    # ---------- bond model (D2, D3, D5, D7) ----------

    _BOND_OPTS = ["Period", "Basis", "EndMonthRule", "IssueDate",
                  "FirstCouponDate", "LastCouponDate", "StartDate",
                  "Face", "CompoundingFrequency", "DiscountBasis",
                  "LastCouponInterest"]
    _DATE_OPTS = ("IssueDate", "FirstCouponDate", "LastCouponDate",
                  "StartDate")

    def split_opts(name, a, n_req, positional_keys, allowed):
        """Ordered positional args then name-value pairs; a text
        argument naming an option starts the name-value part."""
        opts = {}
        i = n_req
        for key in positional_keys:
            if i >= len(a):
                break
            t = text_of(a[i])
            if t is not None and any(
                    t.strip().lower() == k.lower() for k in allowed):
                break
            if not is_empty(a[i]):
                opts[key] = a[i]
            i += 1
        if i < len(a):
            for key, v in name_value(name, list(a[i:]),
                                     allowed).items():
                if key in opts:
                    err(name, f"'{key}' هم جایگاهی آمده است هم "
                        "نام‌مقدار")
                opts[key] = v
        return opts

    def last_coupon_interest(name, opts, n):
        """Per-row 'compound'/'simple' list."""
        if "LastCouponInterest" not in opts \
                or is_empty(opts["LastCouponInterest"]):
            return ["compound"] * n
        v = opts["LastCouponInterest"]
        items = text_items(v)
        if items is None:
            err(name, "'LastCouponInterest' یکی از 'compound' و "
                "'simple' است")
        vals = [t.strip().lower() for t in items[1]]
        for s in vals:
            if s not in ("compound", "simple"):
                err(name, "'LastCouponInterest' یکی از 'compound' "
                    "و 'simple' است")
        if len(vals) == 1:
            return vals * n
        if len(vals) != n:
            err(name, "'LastCouponInterest' اسکالر یا بردار "
                f"{n}تایی است")
        return vals

    def bond_rows(name, a, first):
        if len(a) < 4:
            err(name, "چهار ورودی می‌خواهد: "
                f"{name}({first},CouponRate,Settle,Maturity,"
                "'Period',2,'Basis',0)")
        opts = split_opts(name, a, 4, _BOND_OPTS, _BOND_OPTS)
        specs = [(first, "num", a[0]),
                 ("CouponRate", "num", a[1]),
                 ("Settle", "date", a[2]),
                 ("Maturity", "date", a[3])]
        for key, dflt in (("Period", 2), ("Basis", 0),
                          ("EndMonthRule", 1), ("Face", 100)):
            v = opts.get(key)
            specs.append((key, "num",
                          np.array([[float(dflt)]])
                          if v is None or is_empty(v) else v))
        for key in _DATE_OPTS:
            v = opts.get(key)
            specs.append((key, "date",
                          None if v is None or is_empty(v) else v))
        # explicitness of freq / discount basis drives defaults
        freq_v = opts.get("CompoundingFrequency")
        disc_v = opts.get("DiscountBasis")
        specs.append(("CompoundingFrequency", "num",
                      None if freq_v is None or is_empty(freq_v)
                      else freq_v))
        specs.append(("DiscountBasis", "num",
                      None if disc_v is None or is_empty(disc_v)
                      else disc_v))
        rows = conforming_rows(name, specs)
        lci = last_coupon_interest(name, opts, len(rows))
        for row, interest in zip(rows, lci):
            period = row["Period"]
            if period != int(period) or int(period) \
                    not in (0, 1, 2, 3, 4, 6, 12):
                err(name, "Period یکی از 0، 1، 2، 3، 4، 6، 12 است")
            row["Period"] = int(period)
            row["Basis"] = check_basis(name, row["Basis"])
            if row["EndMonthRule"] not in (0.0, 1.0):
                err(name, "EndMonthRule صفر یا یک است")
            row["EndMonthRule"] = int(row["EndMonthRule"])
            if row["Face"] == 0:
                err(name, "Face صفر نیست")
            if row["Settle"] >= row["Maturity"]:
                err(name, "Settle پیش از Maturity است")
            basis = row["Basis"]
            if row["CompoundingFrequency"] is None:
                row["CompoundingFrequency"] = \
                    1 if 8 <= basis <= 12 else 2
            else:
                freq = row["CompoundingFrequency"]
                if freq != int(freq) or int(freq) \
                        not in (1, 2, 3, 4, 6, 12):
                    err(name, "CompoundingFrequency یکی از 1، 2، "
                        "3، 4، 6، 12 است")
                row["CompoundingFrequency"] = int(freq)
            if row["DiscountBasis"] is None:
                row["DiscountBasis"] = basis if basis >= 8 else 0
            else:
                row["DiscountBasis"] = check_basis(
                    name, row["DiscountBasis"])
            row["LastCouponInterest"] = interest
            settle = row["Settle"]
            if row["StartDate"] is not None:
                settle = max(settle, row["StartDate"])
            row["EffSettle"] = settle
            if settle >= row["Maturity"]:
                err(name, "StartDate پیش از Maturity است")
            issue, fcd, lcd = (row["IssueDate"],
                               row["FirstCouponDate"],
                               row["LastCouponDate"])
            if issue is not None and issue > settle:
                err(name, "IssueDate پس از Settle نیست")
            if fcd is not None:
                if fcd > row["Maturity"]:
                    err(name, "FirstCouponDate پس از Maturity نیست")
                if issue is not None and issue >= fcd:
                    err(name, "IssueDate پیش از FirstCouponDate است")
            if lcd is not None:
                if lcd > row["Maturity"]:
                    err(name, "LastCouponDate پس از Maturity نیست")
                if fcd is not None and lcd < fcd:
                    err(name, "LastCouponDate پیش از "
                        "FirstCouponDate نیست")
        return rows

    def bond_schedule(row):
        """(actual coupon dates, sync, step, eom) for Period>0."""
        period = row["Period"]
        step = 12 // period
        sync = row["FirstCouponDate"] or row["LastCouponDate"] \
            or row["Maturity"]
        eom = eom_flag(sync, row["EndMonthRule"])
        settle, maturity = row["EffSettle"], row["Maturity"]
        issue, fcd, lcd = (row["IssueDate"],
                           row["FirstCouponDate"],
                           row["LastCouponDate"])
        lo = min(settle, issue or settle, fcd or settle)
        k_lo = quasi_k(sync, step, eom, lo) - 1
        k_hi = quasi_k(sync, step, eom, maturity) + 1
        actual = []
        for k in range(k_lo, k_hi + 1):
            d = add_months(sync, k * step, eom)
            if d >= maturity:
                continue
            if fcd is not None and d < fcd:
                continue
            if fcd is None and issue is not None and d <= issue:
                continue
            if lcd is not None and d > lcd:
                continue
            actual.append(d)
        if lcd is not None and lcd < maturity \
                and lcd not in actual:
            actual.append(lcd)
        actual = sorted(set(actual))
        return actual, sync, step, eom

    def bond_flows(name, row):
        """(flows, accrued): flows are (date, amount, expo) with
        expo in compounding-frequency units."""
        settle, maturity = row["EffSettle"], row["Maturity"]
        period, basis = row["Period"], row["Basis"]
        freq, disc = row["CompoundingFrequency"], \
            row["DiscountBasis"]
        face = row["Face"]
        if period == 0:
            step = 12 // freq
            eom = eom_flag(maturity, row["EndMonthRule"])
            k = quasi_k(maturity, step, eom, settle)
            qp = add_months(maturity, k * step, eom)
            qn = add_months(maturity, (k + 1) * step, eom)
            w = 1 - seg_frac(qp, settle, qp, qn, freq, disc)
            whole = quasi_k(maturity, step, eom, maturity) - (k + 1)
            return [(maturity, face, w + whole)], 0.0
        actual, sync, step, eom = bond_schedule(row)
        c = face * row["CouponRate"] / period
        issue = row["IssueDate"]
        prev_actual = [d for d in actual if d <= settle]
        next_actual = [d for d in actual if d > settle]
        if prev_actual:
            anchor = prev_actual[-1]
        elif issue is not None:
            anchor = issue
        else:
            k = quasi_k(sync, step, eom, settle)
            anchor = add_months(sync, k * step, eom)
        accrued = c * quasi_frac(anchor, settle, sync, step, eom,
                                 period, basis)
        # discount time factors from the quasi grid
        k = quasi_k(sync, step, eom, settle)
        qp = add_months(sync, k * step, eom)
        qn = add_months(sync, (k + 1) * step, eom)
        w = 1 - seg_frac(qp, settle, qp, qn, period, disc)

        def expo_of(d):
            kd = quasi_k(sync, step, eom, d)
            qpd = add_months(sync, kd * step, eom)
            qnd = add_months(sync, (kd + 1) * step, eom)
            if d == qpd:
                tf = w + (kd - (k + 1))
            else:
                tf = w + (kd - (k + 1)) + seg_frac(
                    qpd, d, qpd, qnd, period, disc)
            return tf * freq / period

        flows = []
        first_ever = actual[0] if actual else None
        for d in next_actual:
            amt = c
            if issue is not None and d == first_ever:
                amt = c * quasi_frac(issue, d, sync, step, eom,
                                     period, basis)
            flows.append((d, amt, expo_of(d)))
        last_anchor = actual[-1] if actual else anchor
        interest = c * quasi_frac(last_anchor, maturity, sync,
                                  step, eom, period, basis)
        flows.append((maturity, face + interest, expo_of(maturity)))
        return flows, accrued

    def bond_dirty(name, row, yld, flows):
        freq = row["CompoundingFrequency"]
        if yld <= -freq:
            err(name, "Yield بزرگ‌تر از "
                "-CompoundingFrequency است")
        if row["LastCouponInterest"] == "simple" \
                and len(flows) == 1:
            _, amt, expo = flows[0]
            return amt / (1 + (yld / freq) * expo)
        x = math.log1p(yld / freq)
        return float(sum(amt * math.exp(-expo * x)
                         for _, amt, expo in flows))

    def solve_yield(name, flows, freq, target, simple=False):
        """Yield from dirty target; log-stable (D7)."""
        if simple and len(flows) == 1:
            _, amt, expo = flows[0]
            if target == 0 or expo == 0:
                err(name, "بازدهی برای این قیمت یافت نشد")
            yld = freq * (amt / target - 1) / expo
            if yld <= -freq or not math.isfinite(yld):
                err(name, "بازدهی برای این قیمت یافت نشد")
            return yld
        amts = np.array([amt for _, amt, _ in flows], dtype=float)
        expos = np.array([expo for _, _, expo in flows],
                         dtype=float)
        if np.all(amts >= 0) and np.any(amts > 0):
            if target <= 0:
                err(name, "بازدهی برای این قیمت یافت نشد")
            pos = amts > 0
            logcf = np.log(amts[pos])
            expo_p = expos[pos]
            log_target = math.log(target)

            def log_dirty(x):
                v = logcf - expo_p * x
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
            expo = -expos * math.log1p(y / freq)
            return float((amts * np.exp(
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

    def bndprice(it, a):
        name = "bndprice"
        rows = bond_rows(name, a, "Yield")
        prices, accrued = [], []
        for row in rows:
            flows, acc = bond_flows(name, row)
            dirty = bond_dirty(name, row, row["Yield"], flows)
            prices.append([dirty - acc])
            accrued.append([acc])
        return multi_out(it, [np.array(prices, dtype=float),
                              np.array(accrued, dtype=float)])

    def bndyield(it, a):
        name = "bndyield"
        rows = bond_rows(name, a, "Price")
        out = []
        for row in rows:
            flows, acc = bond_flows(name, row)
            yld = solve_yield(
                name, flows, row["CompoundingFrequency"],
                row["Price"] + acc,
                simple=row["LastCouponInterest"] == "simple")
            out.append([yld])
        return np.array(out, dtype=float)

    def bond_analytics(name, row, yld):
        freq = row["CompoundingFrequency"]
        if yld <= -freq:
            err(name, "Yield بزرگ‌تر از "
                "-CompoundingFrequency است")
        flows, acc = bond_flows(name, row)
        cfs = np.array([amt for _, amt, _ in flows], dtype=float)
        tau = np.array([expo for _, _, expo in flows],
                       dtype=float) / freq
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
        return {"clean": dirty - acc, "accrued": acc,
                "mod": mod_dur, "year": year_dur,
                "per": freq * year_dur, "yconv": year_conv,
                "pconv": freq ** 2 * year_conv}

    def yield_of_row(name, row):
        flows, acc = bond_flows(name, row)
        return solve_yield(
            name, flows, row["CompoundingFrequency"],
            row["Price"] + acc,
            simple=row["LastCouponInterest"] == "simple")

    def make_bnddur(from_price):
        name = "bnddurp" if from_price else "bnddury"
        first = "Price" if from_price else "Yield"

        def fn(it, a):
            rows = bond_rows(name, a, first)
            mod, year, per = [], [], []
            for row in rows:
                yld = yield_of_row(name, row) if from_price \
                    else row[first]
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
                yld = yield_of_row(name, row) if from_price \
                    else row[first]
                an = bond_analytics(name, row, yld)
                yconv.append([an["yconv"]])
                pconv.append([an["pconv"]])
            return multi_out(it, [np.array(yconv),
                                  np.array(pconv)])
        return fn

    # ---------- yearfrac / daysdif / accrfrac (D4) ----------

    def broadcast_dates(name, a, n_args, basis_idx):
        d1 = date_array(name, a[0], "StartDate")
        d2 = date_array(name, a[1], "EndDate")
        basis = num(name, a[basis_idx], "Basis") \
            if len(a) > basis_idx else np.zeros((1, 1))
        try:
            return np.broadcast_arrays(d1, d2, basis)
        except ValueError:
            err(name, "ابعاد StartDate و EndDate و Basis "
                "با هم نمی‌خواند")

    def yearfrac(it, a):
        name = "yearfrac"
        if len(a) not in (2, 3):
            err(name, "دو یا سه ورودی می‌خواهد: "
                "YearFraction = yearfrac(StartDate,EndDate,Basis)")
        d1, d2, basis = broadcast_dates(name, a, 3, 2)
        out = np.empty(d1.shape, dtype=float)
        for idx in np.ndindex(d1.shape):
            b = check_basis(name, float(basis[idx]))
            out[idx] = yearfrac_one(d1[idx], d2[idx], b)
        return out

    def daysdif(it, a):
        name = "daysdif"
        if len(a) not in (2, 3):
            err(name, "دو یا سه ورودی می‌خواهد: "
                "NumDays = daysdif(StartDate,EndDate,Basis)")
        d1, d2, basis = broadcast_dates(name, a, 3, 2)
        out = np.empty(d1.shape, dtype=float)
        for idx in np.ndindex(d1.shape):
            b = check_basis(name, float(basis[idx]))
            out[idx] = counted_days(d1[idx], d2[idx], b)
        return out

    def accrfrac(it, a):
        name = "accrfrac"
        if not 2 <= len(a) <= 5:
            err(name, "دو تا پنج ورودی می‌خواهد: Fraction = "
                "accrfrac(Settle,Maturity,Period,Basis,"
                "EndMonthRule)")
        settle = date_array(name, a[0], "Settle")
        maturity = date_array(name, a[1], "Maturity")
        period = num(name, a[2], "Period") if len(a) > 2 \
            else np.array([[2.0]])
        basis = num(name, a[3], "Basis") if len(a) > 3 \
            else np.array([[0.0]])
        eom = num(name, a[4], "EndMonthRule") if len(a) > 4 \
            else np.array([[0.0]])
        try:
            settle, maturity, period, basis, eom = \
                np.broadcast_arrays(settle, maturity, period,
                                    basis, eom)
        except ValueError:
            err(name, "اندازهٔ ورودی‌ها با هم نمی‌خواند")
        out = np.empty(settle.shape, dtype=float)
        for idx in np.ndindex(settle.shape):
            s, m = settle[idx], maturity[idx]
            if s > m:
                err(name, "Settle پس از Maturity نیست")
            p = float(period[idx])
            if p != int(p) or int(p) not in (0, 1, 2, 3, 4, 6, 12):
                err(name, "Period یکی از 0، 1، 2، 3، 4، 6، 12 است")
            p = int(p)
            b = check_basis(name, float(basis[idx]))
            e = float(eom[idx])
            if e not in (0.0, 1.0):
                err(name, "EndMonthRule صفر یا یک است")
            if p == 0 or s == m:
                out[idx] = 0.0
                continue
            step = 12 // p
            ef = eom_flag(m, int(e))
            k = quasi_k(m, step, ef, s)
            qp = add_months(m, k * step, ef)
            qn = add_months(m, (k + 1) * step, ef)
            out[idx] = seg_frac(qp, s, qp, qn, p, b)
        return out

    # ---------- coupon family (D2..D5) ----------

    _CPN_OPTS = ["Period", "Basis", "EndMonthRule", "IssueDate",
                 "FirstCouponDate", "LastCouponDate", "StartDate"]

    def coupon_rows(name, a):
        if len(a) < 2:
            err(name, "دو ورودی می‌خواهد: "
                f"{name}(Settle,Maturity,Period,Basis,"
                "EndMonthRule)")
        opts = split_opts(name, a, 2, _CPN_OPTS, _CPN_OPTS)
        specs = [("Settle", "date", a[0]),
                 ("Maturity", "date", a[1])]
        for key, dflt in (("Period", 2), ("Basis", 0),
                          ("EndMonthRule", 1)):
            v = opts.get(key)
            specs.append((key, "num",
                          np.array([[float(dflt)]])
                          if v is None or is_empty(v) else v))
        for key in _DATE_OPTS:
            v = opts.get(key)
            specs.append((key, "date",
                          None if v is None or is_empty(v) else v))
        rows = conforming_rows(name, specs)
        for row in rows:
            if row["Settle"] >= row["Maturity"]:
                err(name, "Settle پیش از Maturity است")
            period = row["Period"]
            if period != int(period) or int(period) \
                    not in (0, 1, 2, 3, 4, 6, 12):
                err(name, "Period یکی از 0، 1، 2، 3، 4، 6، 12 است")
            row["Period"] = int(period)
            if row["EndMonthRule"] not in (0.0, 1.0):
                err(name, "EndMonthRule صفر یا یک است")
            row["EndMonthRule"] = int(row["EndMonthRule"])
            row["Basis"] = check_basis(name, row["Basis"])
            settle = row["Settle"]
            if row["StartDate"] is not None:
                settle = max(settle, row["StartDate"])
            row["EffSettle"] = settle
            if settle >= row["Maturity"]:
                err(name, "StartDate پیش از Maturity است")
        return rows

    def coupon_dates_of(row):
        """(prev_actual, next_actual, quasi_prev, quasi_next,
        flow_count)"""
        settle, maturity = row["EffSettle"], row["Maturity"]
        period = row["Period"]
        if period == 0:
            return settle, maturity, settle, maturity, 1
        actual, sync, step, eom = bond_schedule(row)
        prevs = [d for d in actual if d <= settle]
        nexts = [d for d in actual if d > settle]
        if prevs:
            prev = prevs[-1]
        elif row["IssueDate"] is not None:
            prev = row["IssueDate"]
        else:
            k = quasi_k(sync, step, eom, settle)
            prev = add_months(sync, k * step, eom)
        nxt = nexts[0] if nexts else maturity
        k = quasi_k(sync, step, eom, settle)
        qprev = add_months(sync, k * step, eom)
        qnext = add_months(sync, (k + 1) * step, eom)
        return prev, nxt, qprev, qnext, len(nexts) + 1

    def make_coupon(kind):
        def fn(it, a):
            rows = coupon_rows(kind, a)
            out = []
            for row in rows:
                prev, nxt, qprev, qnext, count = \
                    coupon_dates_of(row)
                basis = row["Basis"]
                if kind == "cpndaten":
                    val = datenum_of(nxt)
                elif kind == "cpndatenq":
                    val = datenum_of(qnext)
                elif kind == "cpndatep":
                    val = datenum_of(prev)
                elif kind == "cpndatepq":
                    val = datenum_of(qprev)
                elif kind == "cpncount":
                    val = float(count)
                elif kind == "cpndaysn":
                    val = float(counted_days(row["EffSettle"], nxt,
                                             basis))
                elif kind == "cpndaysp":
                    val = float(counted_days(prev,
                                             row["EffSettle"],
                                             basis))
                else:  # cpnpersz
                    val = float(counted_days(prev, nxt, basis))
                out.append([val])
            return np.array(out, dtype=float)
        return fn

    # ---------- cfamounts / cftimes / cfdates ----------

    def cf_bond_rows(name, a, n_req, with_coupon):
        allowed = ["Period", "Basis", "EndMonthRule", "IssueDate",
                   "FirstCouponDate", "LastCouponDate",
                   "StartDate", "Face"]
        opts = split_opts(name, a, n_req, allowed, allowed)
        settle_v = a[1] if with_coupon else a[0]
        maturity_v = a[2] if with_coupon else a[1]
        settle = date_array(name, settle_v, "Settle")
        maturity = date_array(name, maturity_v, "Maturity")
        parts = [settle, maturity]
        keys = []
        for key, dflt in (("Period", 2), ("Basis", 0),
                          ("EndMonthRule", 0)):
            v = opts.get(key)
            parts.append(num(name, v, key)
                         if v is not None and not is_empty(v)
                         else np.array([[float(dflt)]]))
            keys.append(key)
        if with_coupon:
            parts.append(num(name, a[0], "CouponRate"))
            keys.append("CouponRate")
        v = opts.get("Face")
        parts.append(num(name, v, "Face")
                     if v is not None and not is_empty(v)
                     else np.array([[100.0]]))
        keys.append("Face")
        date_opts = {}
        for key in _DATE_OPTS:
            v = opts.get(key)
            if v is not None and not is_empty(v):
                date_opts[key] = date_array(name, v, key)
                parts.append(date_opts[key])
                keys.append(key)
        try:
            parts = np.broadcast_arrays(*parts)
        except ValueError:
            err(name, "اندازهٔ ورودی‌ها با هم نمی‌خواند")
        settle, maturity = parts[0], parts[1]
        rest = dict(zip(keys, parts[2:]))
        rows = []
        for idx in np.ndindex(settle.shape):
            s, m = settle[idx], maturity[idx]
            if s >= m:
                err(name, "Settle پیش از Maturity است")
            p = float(rest["Period"][idx])
            if p != int(p) or int(p) not in (0, 1, 2, 3, 4, 6, 12):
                err(name, "Period یکی از 0، 1، 2، 3، 4، 6، 12 است")
            e = float(rest["EndMonthRule"][idx])
            if e not in (0.0, 1.0):
                err(name, "EndMonthRule صفر یا یک است")
            row = {"Settle": s, "Maturity": m, "Period": int(p),
                   "Basis": check_basis(
                       name, float(rest["Basis"][idx])),
                   "EndMonthRule": int(e),
                   "Face": float(rest["Face"][idx]),
                   "CouponRate": float(rest["CouponRate"][idx])
                   if with_coupon else 0.0,
                   "CompoundingFrequency": 2,
                   "DiscountBasis": 0,
                   "LastCouponInterest": "compound"}
            for key in _DATE_OPTS:
                row[key] = rest[key][idx] if key in rest else None
            eff = s
            if row["StartDate"] is not None:
                eff = max(eff, row["StartDate"])
            row["EffSettle"] = eff
            if eff >= m:
                err(name, "StartDate پیش از Maturity است")
            rows.append(row)
        return rows

    def tf_semiannual(settle, d):
        """House SIA semiannual time factor of one flow date."""
        semi = [d]
        while semi[-1] > settle:
            semi.append(add_months(semi[-1], -6))
        prev_semi = semi[-1]
        next_semi = add_months(prev_semi, 6)
        frac = (settle - prev_semi).days \
            / (next_semi - prev_semi).days
        return (len(semi) - 1) - frac

    def pad(rows):
        width = max(len(r) for r in rows)
        out = np.full((len(rows), width), np.nan)
        for i, r in enumerate(rows):
            out[i, :len(r)] = r
        return out

    def cfamounts(it, a):
        name = "cfamounts"
        if len(a) < 3:
            err(name, "دست‌کم سه ورودی می‌خواهد: [CFlowAmounts,"
                "CFlowDates,TFactors,CFlowFlags,CFPrincipal] = "
                "cfamounts(CouponRate,Settle,Maturity,Period,Basis)")
        rows = cf_bond_rows(name, a, 3, with_coupon=True)
        amounts, dates, tfs, flags, prins = [], [], [], [], []
        for row in rows:
            flows, acc = bond_flows(name, row)
            settle = row["EffSettle"]
            amounts.append([-acc] + [amt for _, amt, _ in flows])
            dates.append([datenum_of(settle)]
                         + [datenum_of(d) for d, _, _ in flows])
            tfs.append([0.0] + [tf_semiannual(settle, d)
                                for d, _, _ in flows])
            flags.append([0] + [3] * (len(flows) - 1) + [4])
            prins.append([0.0] * len(flows) + [row["Face"]])
        return multi_out(it, [pad(amounts), pad(dates), pad(tfs),
                              pad(flags), pad(prins)])

    def cftimes(it, a):
        name = "cftimes"
        if len(a) < 2:
            err(name, "دست‌کم دو ورودی می‌خواهد: "
                "TFactors = cftimes(Settle,Maturity,Period,Basis)")
        rows = cf_bond_rows(name, a, 2, with_coupon=False)
        out = []
        for row in rows:
            flows, _ = bond_flows(name, row)
            out.append([tf_semiannual(row["EffSettle"], d)
                        for d, _, _ in flows])
        return pad(out)

    def cfdates(it, a):
        name = "cfdates"
        if len(a) < 2:
            err(name, "دست‌کم دو ورودی می‌خواهد: "
                "CFlowDates = cfdates(Settle,Maturity,Period,Basis)")
        rows = cf_bond_rows(name, a, 2, with_coupon=False)
        out = []
        for row in rows:
            flows, _ = bond_flows(name, row)
            out.append([datenum_of(row["EffSettle"])]
                       + [datenum_of(d) for d, _, _ in flows])
        return pad(out)

    # ---------- cfprice / cfyield (D8) ----------

    def cf_tf(settle, d, freq, basis):
        """Quasi-coupon time factor in compounding units."""
        if freq == 365:
            return float(counted_days(settle, d, basis))
        step = 12 // freq
        eom = eom_flag(d, 1)
        k = quasi_k(d, step, eom, settle)
        qp = add_months(d, k * step, eom)
        qn = add_months(d, (k + 1) * step, eom)
        whole = quasi_k(d, step, eom, d) - (k + 1)
        return whole + seg_frac(settle, qn, qp, qn, freq, basis)

    def cf_rows(name, a, middle):
        if len(a) < 4:
            err(name, "چهار ورودی می‌خواهد: "
                f"{name}(CFlowAmounts,CFlowDates,{middle},Settle)")
        amt = num(name, a[0], "CFlowAmounts", allow_nan=True)
        if amt.ndim != 2 or amt.size == 0:
            err(name, "CFlowAmounts ماتریس مبلغ‌هاست "
                "(هر سطر یک ابزار، NaN خانهٔ خالی)")
        dates = date_array(name, a[1], "CFlowDates", allow_nan=True)
        if dates.shape != amt.shape:
            err(name, "اندازهٔ CFlowDates با CFlowAmounts "
                "نمی‌خواند")
        n = amt.shape[0]
        opts = name_value(name, list(a[4:]),
                          ["Basis", "CompoundingFrequency"])

        def per_row(key, v, what):
            arr = num(name, v, what) if not isinstance(
                v, (int, float)) else np.array([[float(v)]])
            if arr.size == 1:
                return [float(arr.ravel()[0])] * n
            if arr.size != n or min(arr.shape) != 1:
                err(name, f"{what} اسکالر یا بردار {n}تایی است")
            return [float(x) for x in arr.ravel()]

        mid = per_row(middle, a[2], middle)
        settle_arr = date_array(name, a[3], "Settle")
        if settle_arr.size == 1:
            settles = [settle_arr.ravel()[0]] * n
        elif settle_arr.size == n and min(settle_arr.shape) == 1:
            settles = list(settle_arr.ravel())
        else:
            err(name, f"Settle اسکالر یا بردار {n}تایی است")
        bases = per_row("Basis", opts["Basis"], "Basis") \
            if "Basis" in opts else [0.0] * n
        freqs = per_row("CompoundingFrequency",
                        opts["CompoundingFrequency"],
                        "CompoundingFrequency") \
            if "CompoundingFrequency" in opts else [None] * n
        rows = []
        for i in range(n):
            basis = check_basis(name, bases[i])
            if freqs[i] is None:
                freq = 1 if 8 <= basis <= 12 else 2
            else:
                if freqs[i] not in (1, 2, 3, 4, 6, 12, 365):
                    err(name, "CompoundingFrequency یکی از 1، 2، "
                        "3، 4، 6، 12، 365 است")
                freq = int(freqs[i])
            flows = []
            for cf, d in zip(amt[i], dates[i]):
                if math.isnan(cf) or d is None:
                    continue
                if d < settles[i]:
                    err(name, f"تاریخ جریان نقدی سطر {i + 1} "
                        "پیش از Settle است")
                flows.append((d, float(cf),
                              cf_tf(settles[i], d, freq, basis)))
            if not flows:
                err(name, f"سطر {i + 1} هیچ جریان نقدی ندارد")
            rows.append((flows, mid[i], freq))
        return rows

    def cfprice(it, a):
        name = "cfprice"
        out = []
        for flows, yld, freq in cf_rows(name, a, "Yield"):
            if yld <= -freq:
                err(name, "Yield بزرگ‌تر از "
                    "-CompoundingFrequency است")
            x = math.log1p(yld / freq)
            out.append([float(sum(
                amt * math.exp(-expo * x)
                for _, amt, expo in flows))])
        return np.array(out, dtype=float)

    def cfyield(it, a):
        name = "cfyield"
        out = []
        for flows, price, freq in cf_rows(name, a, "Price"):
            out.append([solve_yield(name, flows, freq, price)])
        return np.array(out, dtype=float)

    # ---------- discrate / prdisc Basis 7..13 ----------

    def disc_basis_of(a):
        if len(a) != 5:
            return None
        try:
            arr = np.asarray(as_array(a[4]), dtype=float)
        except Exception:
            return None
        if arr.size and np.all(arr == np.round(arr)) \
                and np.all(arr >= 7) and np.all(arr <= 13):
            return arr
        return None

    def disc_new(name, a, last, is_rate):
        basis_arr = disc_basis_of(a)
        n = 1
        for v in a[:4]:
            items = text_items(v)
            if items is not None:
                n = max(n, items[0][0] * items[0][1])
            elif isinstance(v, DateTimeArray):
                n = max(n, np.asarray(v.data).size)
            else:
                n = max(n, num(name, v, "ورودی").size)
        n = max(n, basis_arr.size)
        settle = date_array(name, a[0], "Settle").ravel()
        maturity = date_array(name, a[1], "Maturity").ravel()
        face = num(name, a[2], "Face").ravel()
        val = num(name, a[3], last).ravel()
        basis = basis_arr.ravel()
        for key, src in (("Settle", settle),
                         ("Maturity", maturity), ("Face", face),
                         (last, val), ("Basis", basis)):
            if src.size not in (1, n):
                err(name, f"{key} اسکالر یا بردار {n}تایی است")
        out = []
        for j in range(n):
            s = settle[0] if settle.size == 1 else settle[j]
            m = maturity[0] if maturity.size == 1 else maturity[j]
            f = float(face[0] if face.size == 1 else face[j])
            v = float(val[0] if val.size == 1 else val[j])
            b = check_basis(
                name, float(basis[0] if basis.size == 1
                            else basis[j]))
            if m <= s:
                err(name, "Maturity پس از Settle است")
            t = yearfrac_one(s, m, b)
            if is_rate:
                if f == 0:
                    err(name, "Face صفر نیست")
                out.append([((f - v) / f) / t])
            else:
                out.append([f * (1 - v * t)])
        return np.array(out, dtype=float)

    def discrate(it, a):
        if disc_basis_of(a) is not None:
            return disc_new("discrate", a, "Price", True)
        return ORIG["discrate"](it, a)

    def prdisc(it, a):
        if disc_basis_of(a) is not None:
            return disc_new("prdisc", a, "DiscRate", False)
        return ORIG["prdisc"](it, a)

    # ---------- D9: cfplot, business dates ----------

    def cfplot(it, a):
        name = "cfplot"
        args = list(a)
        if len(args) >= 3:
            # cfplot(ax, CFlowDates, CFlowAmounts)
            try:
                ax = np.asarray(as_array(args[0]), dtype=float)
                is_ax = ax.size == 1 and text_of(args[0]) is None
            except Exception:
                is_ax = False
            if is_ax:
                args = args[1:]
        if len(args) < 2:
            err(name, "دو ورودی می‌خواهد: cfplot(CFlowDates,"
                "CFlowAmounts)")
        dates = date_array(name, args[0], "CFlowDates",
                           allow_nan=True)
        amt = num(name, args[1], "CFlowAmounts", allow_nan=True)
        if dates.shape != amt.shape:
            err(name, "اندازهٔ CFlowDates با CFlowAmounts "
                "نمی‌خواند")
        opts = name_value(
            name, list(args[2:]),
            ["ShowAmnt", "Groups", "DateFormat", "DateSpacing",
             "Stacked"])
        for key in ("ShowAmnt", "Stacked"):
            if key in opts:
                v = scalar_num(name, opts[key], key) \
                    if text_of(opts[key]) is None else None
                if v not in (0.0, 1.0):
                    err(name, f"'{key}' منطقی صفر یا یک است")
        if "DateSpacing" in opts:
            if scalar_num(name, opts["DateSpacing"],
                          "DateSpacing") <= 0:
                err(name, "'DateSpacing' مثبت است")
        if "DateFormat" in opts and text_of(opts["DateFormat"]) \
                is None:
            err(name, "'DateFormat' رشته است")
        if "Groups" in opts and not is_empty(opts["Groups"]):
            num(name, opts["Groups"], "Groups", allow_nan=True)
        xs, ys = [], []
        for d, cf in zip(dates.ravel(), amt.ravel()):
            if d is None or math.isnan(cf):
                continue
            dn = datenum_of(d)
            xs += [dn, dn, np.nan]
            ys += [0.0, float(cf), np.nan]
        if not xs:
            err(name, "هیچ جریان نقدی برای رسم نیست")
        ORIG["plot"](it, [np.array([xs], dtype=float),
                          np.array([ys], dtype=float)])
        empty = np.empty((0, 0), dtype=float)
        return multi_out(it, [empty, empty.copy()])

    def holiday_set(name, v):
        if v is None or is_empty(v):
            return set()
        arr = date_array(name, v, "Holiday", allow_nan=True)
        return {d for d in arr.ravel() if d is not None}

    def weekend_mask(name, v):
        if v is None or is_empty(v):
            return [True, False, False, False, False, False, True]
        arr = num(name, v, "Weekend")
        if arr.size != 7 or np.any((arr != 0) & (arr != 1)):
            err(name, "Weekend بردار هفت‌تایی صفر و یک است "
                "(نخست یکشنبه)")
        return [bool(x) for x in arr.ravel()]

    def make_busdate(first):
        name = "fbusdate" if first else "lbusdate"

        def fn(it, a):
            if not 2 <= len(a) <= 5:
                err(name, "دو تا پنج ورودی می‌خواهد: "
                    f"{name}(Year,Month,Holiday,Weekend,"
                    "outputType)")
            years = num(name, a[0], "Year")
            months = num(name, a[1], "Month")
            try:
                years, months = np.broadcast_arrays(years, months)
            except ValueError:
                err(name, "ابعاد Year و Month با هم نمی‌خواند")
            holidays = holiday_set(name, a[2]) if len(a) > 2 \
                else set()
            weekend = weekend_mask(name, a[3]) if len(a) > 3 \
                else weekend_mask(name, None)
            out_type = "datenum"
            if len(a) > 4 and not is_empty(a[4]):
                t = text_of(a[4])
                if t is None or t.strip().lower() not in (
                        "datenum", "datetime"):
                    err(name, "outputType یکی از 'datenum' و "
                        "'datetime' است")
                out_type = t.strip().lower()

            def is_bus(d):
                # weekend[0] is Sunday; weekday() Mon=0..Sun=6
                idx = (d.weekday() + 1) % 7
                return not weekend[idx] and d not in holidays

            out = np.empty(years.shape, dtype=float)
            for idx in np.ndindex(years.shape):
                y, m = float(years[idx]), float(months[idx])
                if y != int(y) or m != int(m) \
                        or not 1 <= int(m) <= 12 \
                        or not 1 <= int(y) <= 9999:
                    err(name, "Year و Month صحیح معتبرند و Month "
                        "یک تا دوازده است")
                y, m = int(y), int(m)
                last = calendar.monthrange(y, m)[1]
                days = range(1, last + 1) if first \
                    else range(last, 0, -1)
                found = None
                for day in days:
                    d = datetime.date(y, m, day)
                    if is_bus(d):
                        found = d
                        break
                if found is None:
                    err(name, "در این ماه روز کاری نیست")
                out[idx] = datenum_of(found)
            if out_type == "datetime":
                return DateTimeArray(out.tolist())
            return out
        return fn

    def wrkdydif(it, a):
        name = "wrkdydif"
        if not 2 <= len(a) <= 3:
            err(name, "دو یا سه ورودی می‌خواهد: "
                "NumDays = wrkdydif(StartDate,EndDate,Holidays)")
        d1 = date_array(name, a[0], "StartDate")
        d2 = date_array(name, a[1], "EndDate")
        try:
            d1, d2 = np.broadcast_arrays(d1, d2)
        except ValueError:
            err(name, "ابعاد StartDate و EndDate با هم نمی‌خواند")
        hol_count = 0
        hol_dates = set()
        if len(a) > 2 and not is_empty(a[2]):
            t = text_of(a[2])
            if t is not None or isinstance(
                    a[2], (CellArray, StringArray, DateTimeArray)):
                hol_dates = holiday_set(name, a[2])
            else:
                arr = num(name, a[2], "Holidays")
                if arr.size == 1 and float(arr.ravel()[0]) < 10000:
                    v = float(arr.ravel()[0])
                    if v != int(v) or v < 0:
                        err(name, "Holidays شمار تعطیلات صحیح "
                            "نامنفی یا تاریخ‌هاست")
                    hol_count = int(v)
                else:
                    hol_dates = holiday_set(name, a[2])
        out = np.empty(d1.shape, dtype=float)
        for idx in np.ndindex(d1.shape):
            s, e = d1[idx], d2[idx]
            sign = 1
            if e < s:
                s, e, sign = e, s, -1
            count = busdays_between(s, e) \
                + (1 if s.weekday() < 5 else 0)
            sub = hol_count + sum(
                1 for d in hol_dates
                if s <= d <= e and d.weekday() < 5)
            out[idx] = sign * (count - sub)
        return out

    # ---------- registration ----------

    S = {}

    def add(nm, fn, help_text, arity, category=cat_fin):
        S[nm] = (fn, help_text, arity, category)

    def override(nm, fn, note):
        S[nm] = (fn, HELP.get(nm, nm) + note,
                 ARITY.get(nm, (-1, 1)),
                 CATEGORY.get(nm, cat_fin))

    note_rate = "\nRate منفی خطای نام‌دار است (blscheck)."
    for nm in ("blsprice", "blsdelta", "blsgamma", "blsvega",
               "blstheta", "blsrho"):
        override(nm, bls_guard(nm), note_rate)
    override("impvol", impvol445, note_rate)

    add("blkprice", blkprice,
        "[CallPrice,PutPrice] = blkprice(Price,Strike,Rate,"
        "Time,Volatility)\n"
        "قیمت اختیار اروپایی آتی با مدل Black: Price قیمت آتی، "
        "Strike قیمت اعمال، Rate نرخ بدون ریسک، Time سال تا "
        "سررسید و Volatility نوسان سالانه؛ ورودی‌ها برودکست "
        "می‌شوند و Rate منفی خطاست.\n"
        "مثال: [c,p] = blkprice(20,20,0.09,4/12,0.25)",
        (-1, 2), cat_opt)
    add("blkimpv", blkimpv,
        "Volatility = blkimpv(Price,Strike,Rate,Time,Value,"
        "'Limit',10,'Tolerance',1e-6,'Class','call')\n"
        "نوسان ضمنی اختیار آتی اروپایی در مدل Black؛ Class "
        "یکی از 'call' (پیش‌فرض) و 'put' و true و false و "
        "سلول هم‌ابعاد است و قیمت بیرون بازهٔ بدون آربیتراژ "
        "یا نیازمند نوسان بالای Limit مقدار NaN می‌دهد. صورت "
        "جایگاهی قدیمی (Limit,Tolerance,Class) نیز هست.\n"
        "مثال: v = blkimpv(20,20,0.09,4/12,1.1166,'Limit',0.5)",
        (-1, 1), cat_opt)
    add("cfplot", cfplot,
        "[h,ax] = cfplot(CFlowDates,CFlowAmounts)\n"
        "نمودار جریان نقدی: پیکان عمودی در هر تاریخ با طول و "
        "جهت متناسب با مبلغ (NaN خانهٔ خالی). گزینه‌ها: "
        "ShowAmnt و Groups و DateFormat و DateSpacing و "
        "Stacked اعتبارسنجی می‌شوند؛ handleهای خانه تهی‌اند.\n"
        "مثال: cfplot([datenum('15-Jul-2004') "
        "datenum('15-Jul-2005')],[30 40])",
        (-1, 2), cat_fin)
    add("fbusdate", make_busdate(True),
        "Date = fbusdate(Year,Month,Holiday,Weekend,outputType)\n"
        "نخستین روز کاری ماه: Holiday فهرست تاریخ تعطیل و "
        "Weekend بردار هفت‌تایی صفر و یک با نخستین عنصر یکشنبه "
        "است (پیش‌فرض شنبه و یکشنبه) و outputType یکی از "
        "'datenum' (پیش‌فرض) و 'datetime' است. بی Holiday "
        "صریح تقویم تعطیلات پیش‌فرض نیست.\n"
        "مثال: d = fbusdate(2024,1)",
        (-1, 1), cat_date)
    add("lbusdate", make_busdate(False),
        "Date = lbusdate(Year,Month,Holiday,Weekend,outputType)\n"
        "آخرین روز کاری ماه: Holiday فهرست تاریخ تعطیل و "
        "Weekend بردار هفت‌تایی صفر و یک با نخستین عنصر یکشنبه "
        "است (پیش‌فرض شنبه و یکشنبه) و outputType یکی از "
        "'datenum' (پیش‌فرض) و 'datetime' است. بی Holiday "
        "صریح تقویم تعطیلات پیش‌فرض نیست.\n"
        "مثال: d = lbusdate(2024,1)",
        (-1, 1), cat_date)
    add("wrkdydif", wrkdydif,
        "NumDays = wrkdydif(StartDate,EndDate,Holidays)\n"
        "شمار روزهای کاری میان دو تاریخ با احتساب هر دو سر، "
        "منهای Holidays که شمار تعطیلات یا فهرست تاریخ‌های "
        "تعطیل است. روز کاری دوشنبه تا جمعه است.\n"
        "مثال: n = wrkdydif('9/1/2000','9/11/2000',1)",
        (-1, 1), cat_date)

    note_bond = ("\nPeriod صفر (کوپن‌صفر) و Basis صفر تا سیزده و "
                 "IssueDate و FirstCouponDate و LastCouponDate و "
                 "StartDate و LastCouponInterest برابر 'simple' "
                 "پذیرفته است؛ پیش‌فرض CompoundingFrequency برای "
                 "Basis هشت تا دوازده سالانه و DiscountBasis "
                 "برای هشت تا سیزده همان Basis است.")
    override("bndprice", bndprice, note_bond)
    override("bndyield", bndyield, note_bond)
    override("bnddury", make_bnddur(False), note_bond)
    override("bnddurp", make_bnddur(True), note_bond)
    override("bndconvy", make_bndconv(False), note_bond)
    override("bndconvp", make_bndconv(True), note_bond)
    override("yearfrac", yearfrac,
             "\nBasis هفت تا سیزده نیز هست: 7 واقعی/365 ژاپنی، "
             "8 واقعی/واقعی ICMA، 9 واقعی/360 ICMA، 10 "
             "واقعی/365 ICMA، 11 روش 30E/360 ICMA، 12 "
             "واقعی/365 ISDA، 13 ‏BUS/252.")
    override("daysdif", daysdif,
             "\nBasis صفر تا سیزده پذیرفته است.")
    override("accrfrac", accrfrac,
             "\nBasis صفر تا سیزده و Period صفر پذیرفته است.")
    for nm in ("cpncount", "cpndaten", "cpndatep", "cpndatenq",
               "cpndatepq", "cpndaysn", "cpndaysp", "cpnpersz"):
        override(nm, make_coupon(nm),
                 "\nPeriod صفر، Basis صفر تا سیزده و IssueDate و "
                 "FirstCouponDate و LastCouponDate و StartDate "
                 "پذیرفته است؛ صورت q تاریخ شبه‌کوپنی است.")
    override("cfamounts", cfamounts,
             "\nPeriod صفر، Basis صفر تا سیزده و IssueDate و "
             "FirstCouponDate و LastCouponDate و StartDate "
             "پذیرفته است.")
    override("cftimes", cftimes,
             "\nPeriod صفر، Basis صفر تا سیزده و کوپن نامنظم "
             "پذیرفته است.")
    override("cfdates", cfdates,
             "\nPeriod صفر، Basis صفر تا سیزده و کوپن نامنظم "
             "پذیرفته است.")
    override("cfprice", cfprice,
             "\nتنزیل با عامل زمانی شبه‌کوپنی است و Basis صفر "
             "تا سیزده پذیرفته است؛ پیش‌فرض "
             "CompoundingFrequency برای Basis هشت تا دوازده "
             "سالانه است.")
    override("cfyield", cfyield,
             "\nتنزیل با عامل زمانی شبه‌کوپنی است و Basis صفر "
             "تا سیزده پذیرفته است؛ پیش‌فرض "
             "CompoundingFrequency برای Basis هشت تا دوازده "
             "سالانه است.")
    override("discrate", discrate,
             "\nBasis هفت تا سیزده نیز پذیرفته است.")
    override("prdisc", prdisc,
             "\nBasis هفت تا سیزده نیز پذیرفته است.")
    return S
