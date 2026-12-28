"""گام ۳۵۴ — نام‌های نبودهٔ خانوادهٔ تاریخ و مدت (Lane 2).

شاهد (fuzz354_scratch.py، سه بذر 354354 و 2718 و 42): 3870 عنصر
در برابر حساب تقویمی پایتون و فرم‌های بسته و قرارداد مستند
MathWorks (صفحهٔ Dates and Time نسخهٔ R2026b)؛ پیش از این ماژول
1125 ناهمخوانی، که بخش نام‌های نبوده‌اش همین یازده نام بود:
exceltime و yyyymmdd و m2xdate و x2mdate و addtodate و months و
lweekdate و nweekdate و weeknum و isregular و time. نقص‌های
هستهٔ مانده در fuzz354-fa.md فهرست‌اند و این ماژول نام موجود را
override نمی‌کند (از جمله split که رشته‌ای است و صورت
calendarDuration آن نقص هسته است).

قراردادها: exceltime شمارهٔ سریال اکسل است (سامانهٔ 1900 با
29 فوریهٔ ساختگی، یا '1904')؛ yyyymmdd عدد YYYYMMDD است؛
m2xdate و x2mdate تبدیل سریال متلب و اکسل‌اند (DateType صفر
1900 و یک 1904)؛ addtodate مقدار Q را به میدان نام‌بردهٔ سریال
می‌افزاید (سال و ماه با گیرهٔ پایان ماه)؛ months شمار ماه‌های
کامل میان دو تاریخ است؛ lweekdate و nweekdate سریال آخرین یا
Nامین روز هفتهٔ ماه‌اند (1 یکشنبه)؛ weeknum شمارهٔ هفتهٔ سال
است (هفتهٔ 1 حاوی 1 ژانویه، W صفر آغاز یکشنبه و یک آغاز
دوشنبه)؛ isregular یکنواختی گام را در واحد زمانی یا تقویمی
می‌سنجد و خروجی دومش گام است (NaN اگر نامنظم)؛ time بخش زمانی
calendarDuration را به‌صورت duration برمی‌گرداند.
"""
import calendar
import datetime


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    multi_out = H["multi_out"]
    DateTimeArray = H["DateTimeArray"]
    DurationArray = H["DurationArray"]
    CalendarDurationArray = H["CalendarDurationArray"]
    from_datenum = H["from_datenum"]
    datenum_of = H["datenum_of"]
    cat = "تاریخ و زمان"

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

    def text(name, v, what):
        t = H["text_of"](v)
        if t is None:
            err(f"{name}: {what} رشته است")
        return t

    def dt_grid(name, v):
        if not isinstance(v, DateTimeArray):
            err(f"{name}: ورودی آرایهٔ datetime است")
        return v

    def serials(name, v, what="D"):
        """Serial-date array from datetime or numeric input."""
        if isinstance(v, DateTimeArray):
            return np.array(v.data, dtype=float)
        return arr(name, v, what)

    def excel_of(serial, datetype):
        if np.isnan(serial):
            return np.nan
        if datetype == 1:
            return serial - 695422.0
        # 1900 system: fake 29-Feb-1900 shifts the offset by one
        # from 1-Mar-1900 (serial 694021) onward.
        return serial - (693960.0 if serial >= 694021.0 else 693961.0)

    def serial_of_excel(x, datetype):
        if np.isnan(x):
            return np.nan
        if datetype == 1:
            return x + 695422.0
        return x + (693960.0 if x >= 61.0 else 693961.0)

    def datetype_of(name, v):
        a = arr(name, v, "DateType")
        if a.size != 1 or a.ravel()[0] not in (0.0, 1.0):
            err(f"{name}: DateType صفر (1900) یا یک (1904) است")
        return int(a.ravel()[0])

    def add_months(when, months):
        total = when.year * 12 + (when.month - 1) + months
        year, month = divmod(total, 12)
        month += 1
        if not 1 <= year <= 9999:
            err("تاریخ بیرون از بازهٔ سال 1 تا 9999 است")
        day = min(when.day, calendar.monthrange(year, month)[1])
        return when.replace(year=year, month=month, day=day)

    # ------------------------------------------------------- exceltime
    def exceltime(it, a):
        if not 1 <= len(a) <= 2:
            err("exceltime: e = exceltime(t) یا exceltime(t,'1904')")
        t = dt_grid("exceltime", a[0])
        datetype = 0
        if len(a) == 2:
            kind = text("exceltime", a[1], "dateType")
            if kind not in ("1900", "1904"):
                err("exceltime: dateType '1900' یا '1904' است")
            datetype = 1 if kind == "1904" else 0
        return np.array([[excel_of(v, datetype) for v in row]
                         for row in t.data], dtype=float)

    def yyyymmdd(it, a):
        if len(a) != 1:
            err("yyyymmdd: n = yyyymmdd(t)")
        t = dt_grid("yyyymmdd", a[0])
        out = []
        for row in t.data:
            r = []
            for v in row:
                if np.isnan(v):
                    r.append(np.nan)
                else:
                    w = from_datenum(v)
                    r.append(w.year * 10000 + w.month * 100 + w.day)
            out.append(r)
        return np.array(out, dtype=float)

    def m2xdate(it, a):
        if not 1 <= len(a) <= 2:
            err("m2xdate: x = m2xdate(d) یا m2xdate(d,DateType)")
        d = serials("m2xdate", a[0])
        datetype = datetype_of("m2xdate", a[1]) if len(a) == 2 else 0
        return np.vectorize(lambda v: excel_of(v, datetype))(d)

    def x2mdate(it, a):
        if not 1 <= len(a) <= 3:
            err("x2mdate: d = x2mdate(x) یا x2mdate(x,DateType)")
        x = arr("x2mdate", a[0], "X")
        datetype = datetype_of("x2mdate", a[1]) if len(a) >= 2 else 0
        out = np.vectorize(lambda v: serial_of_excel(v, datetype))(x)
        if len(a) == 3:
            kind = text("x2mdate", a[2], "outputType")
            if kind != "datetime":
                err("x2mdate: خروجی سوم فقط 'datetime' است")
            return DateTimeArray(out.tolist())
        return out

    # ------------------------------------------------------- addtodate
    def addtodate(it, a):
        if len(a) != 3:
            err("addtodate: d = addtodate(D,Q,field)")
        d = serials("addtodate", a[0])
        q = arr("addtodate", a[1], "Q")
        field = text("addtodate", a[2], "field").lower()
        if field not in ("year", "month", "day", "hour", "minute",
                         "second", "millisecond"):
            err("addtodate: field یکی از 'year' و 'month' و 'day' و "
                "'hour' و 'minute' و 'second' و 'millisecond' است")
        try:
            dd, qq = np.broadcast_arrays(d, q)
        except ValueError:
            err("addtodate: اندازهٔ D و Q ناسازگار است")
        out = np.empty(dd.shape, dtype=float)
        for idx in np.ndindex(dd.shape):
            v, k = float(dd[idx]), float(qq[idx])
            if np.isnan(v) or np.isnan(k):
                out[idx] = np.nan
            elif field in ("year", "month"):
                if k != int(k):
                    err("addtodate: Q برای سال و ماه صحیح است")
                months = int(k) * (12 if field == "year" else 1)
                out[idx] = datenum_of(add_months(from_datenum(v),
                                                 months))
            else:
                scale = {"day": 1.0, "hour": 1 / 24,
                         "minute": 1 / 1440, "second": 1 / 86400,
                         "millisecond": 1 / 86400000}[field]
                out[idx] = v + k * scale
        return out

    # ---------------------------------------------------------- months
    def whole_months(a, b):
        if np.isnan(a) or np.isnan(b):
            return np.nan
        if b < a:
            return -whole_months(b, a)
        wa, wb = from_datenum(a), from_datenum(b)
        m = (wb.year - wa.year) * 12 + (wb.month - wa.month)
        while m > 0 and datenum_of(add_months(wa, m)) > b:
            m -= 1
        while datenum_of(add_months(wa, m + 1)) <= b:
            m += 1
        return float(m)

    def months(it, a):
        if len(a) != 2:
            err("months: m = months(d1,d2)")
        d1 = serials("months", a[0], "d1")
        d2 = serials("months", a[1], "d2")
        try:
            x, y = np.broadcast_arrays(d1, d2)
        except ValueError:
            err("months: اندازهٔ دو تاریخ ناسازگار است")
        return np.vectorize(whole_months)(x, y)

    # ---------------------------------------------- lweekdate/nweekdate
    def weekdate(name, a, nth):
        # lweekdate(Weekday,Year,Month); nweekdate(N,Weekday,Year,Month)
        if len(a) != (3 if nth is None else 4):
            err(f"{name}: امضای مستند را ببین (help {name})")
        vals = [arr(name, v) for v in a]
        try:
            grids = np.broadcast_arrays(*vals)
        except ValueError:
            err(f"{name}: اندازهٔ ورودی‌ها ناسازگار است")
        out = np.empty(grids[0].shape, dtype=float)
        for idx in np.ndindex(grids[0].shape):
            vs = [float(g[idx]) for g in grids]
            if nth is None:
                wd, year, month = vs
                n = None
            else:
                n, wd, year, month = vs
            if wd != int(wd) or not 1 <= wd <= 7:
                err(f"{name}: Weekday عدد صحیح 1 تا 7 است (1 یکشنبه)")
            if year != int(year) or not 1 <= year <= 9999:
                err(f"{name}: Year عدد صحیح 1 تا 9999 است")
            if month != int(month) or not 1 <= month <= 12:
                err(f"{name}: Month عدد صحیح 1 تا 12 است")
            if n is not None and (n != int(n) or not 1 <= n <= 5):
                err(f"{name}: N عدد صحیح 1 تا 5 است")
            year, month, wd = int(year), int(month), int(wd)
            last = calendar.monthrange(year, month)[1]
            cands = [dd for dd in range(1, last + 1)
                     if (datetime.date(year, month, dd).weekday() + 1)
                     % 7 + 1 == wd]
            if n is None:
                day = cands[-1]
            elif int(n) > len(cands):
                err(f"{name}: ماه {month} سال {year} occurrence "
                    f"{int(n)} ندارد")
            else:
                day = cands[int(n) - 1]
            out[idx] = datenum_of(datetime.datetime(year, month, day))
        return out

    def lweekdate(it, a):
        return weekdate("lweekdate", a, None)

    def nweekdate(it, a):
        return weekdate("nweekdate", a, True)

    # --------------------------------------------------------- weeknum
    def weeknum(it, a):
        if not 1 <= len(a) <= 2:
            err("weeknum: n = weeknum(D) یا weeknum(D,W)")
        d = serials("weeknum", a[0])
        w = 0
        if len(a) == 2:
            wa = arr("weeknum", a[1], "W")
            if wa.size != 1 or wa.ravel()[0] not in (0.0, 1.0):
                err("weeknum: W صفر (آغاز یکشنبه) یا یک (دوشنبه) است")
            w = int(wa.ravel()[0])
        out = np.empty(d.shape, dtype=float)
        for idx in np.ndindex(d.shape):
            v = float(d[idx])
            if np.isnan(v):
                out[idx] = np.nan
                continue
            when = from_datenum(v).date()
            jan1 = datetime.date(when.year, 1, 1)
            off = jan1.weekday() if w else (jan1.weekday() + 1) % 7
            out[idx] = (when.timetuple().tm_yday - 1 + off) // 7 + 1
        return out

    # ------------------------------------------------------- isregular
    def cal_step(a, b, unit):
        """Calendar step a->b in unit as (months, days, secs) or None."""
        wa, wb = from_datenum(a), from_datenum(b)
        if unit in ("years", "quarters", "months",
                    "endofmonth", "endofquarter"):
            k = {"years": 12, "quarters": 3, "months": 1,
                 "endofmonth": 1, "endofquarter": 3}[unit]
            m = whole_months(a, b)
            if np.isnan(m) or int(m) % k:
                return None
            if abs(datenum_of(add_months(wa, int(m))) - b) > 1e-9:
                # month-end clamp sequence (31-Jan, 28-Feb, 31-Mar)
                if unit in ("months", "endofmonth") and \
                        wa.day == calendar.monthrange(
                            wa.year, wa.month)[1] and \
                        wb.day == calendar.monthrange(
                            wb.year, wb.month)[1] and \
                        (wa.hour, wa.minute, wa.second) == \
                        (wb.hour, wb.minute, wb.second):
                    return (int(m), 0, 0.0)
                return None
            return (int(m), 0, 0.0)
        if unit in ("weeks", "days"):
            diff = b - a
            step = 7.0 if unit == "weeks" else 1.0
            if abs(diff / step - round(diff / step)) > 1e-9:
                return None
            return (0, int(round(diff)), 0.0)
        return None

    def isregular(it, a):
        if not 1 <= len(a) <= 2:
            err("isregular: tf = isregular(D) یا isregular(D,unit)")
        unit = "time"
        if len(a) == 2:
            unit = text("isregular", a[1], "timeUnit").lower()
            if unit not in ("years", "quarters", "months", "weeks",
                            "days", "time", "endofmonth",
                            "endofquarter"):
                err("isregular: unit یکی از 'years' و 'quarters' و "
                    "'months' و 'weeks' و 'days' و 'time' است")
        v = a[0]
        if isinstance(v, DurationArray):
            if unit != "time":
                err("isregular: duration فقط با واحد 'time' سنجیده "
                    "می‌شود")
            vals = [x for row in v.data for x in row]
            kind = "duration"
        elif isinstance(v, DateTimeArray):
            vals = [x for row in v.data for x in row]
            kind = "datetime"
        else:
            err("isregular: D بردار datetime یا duration است")
        if len(vals) < 2 or any(np.isnan(x) for x in vals):
            tf, step = False, None
        elif unit == "time":
            diffs = [vals[i + 1] - vals[i]
                     for i in range(len(vals) - 1)]
            tf = all(d == diffs[0] and d != 0 for d in diffs) or \
                all(abs(d - diffs[0]) < 1e-12 and d != 0
                    for d in diffs)
            step = diffs[0] if tf else None
        else:
            steps = [cal_step(vals[i], vals[i + 1], unit)
                     for i in range(len(vals) - 1)]
            tf = all(s is not None and s == steps[0]
                     and s != (0, 0, 0.0) for s in steps)
            step = steps[0] if tf else None
        if not tf:
            dt = np.array([[np.nan]])
        elif unit == "time":
            dt = DurationArray([[step]])
        else:
            dt = CalendarDurationArray([[step]])
        return multi_out(it, [np.array([[bool(tf)]]), dt])

    # ------------------------------------------------------------ time
    def time_fn(it, a):
        if len(a) != 1:
            err("time: d = time(calendarDuration)")
        v = a[0]
        if not isinstance(v, CalendarDurationArray):
            err("time: ورودی calendarDuration است")
        return DurationArray(
            [[elem[2] / 86400.0 for elem in row] for row in v.data],
            unit="h")

    S = {}

    def add(name, fn, help_text, arity):
        S[name] = (fn, help_text, arity, cat)

    add("exceltime", exceltime,
        "e = exceltime(t) یا exceltime(t,'1904') — شمارهٔ سریال "
        "اکسل معادل datetime t (سامانهٔ 1900 پیش‌فرض، با 29 "
        "فوریهٔ ساختگی 1900؛ '1904' سامانهٔ 1904 است).\n"
        "مثال: e = exceltime(datetime(2023,1,31))", (-1, 1))
    add("yyyymmdd", yyyymmdd,
        "n = yyyymmdd(t) — عدد YYYYMMDD معادل datetime t.\n"
        "مثال: n = yyyymmdd(datetime(2023,1,31))", (-1, 1))
    add("m2xdate", m2xdate,
        "x = m2xdate(d) یا m2xdate(d,DateType) — سریال متلب d به "
        "سریال اکسل (DateType صفر سامانهٔ 1900 و یک سامانهٔ "
        "1904 است).\n"
        "مثال: x = m2xdate(datenum(2023,1,31))", (-1, 1))
    add("x2mdate", x2mdate,
        "d = x2mdate(x) یا x2mdate(x,DateType) — سریال اکسل x به "
        "سریال متلب (DateType صفر 1900 و یک 1904؛ با ورودی سوم "
        "'datetime' خروجی datetime است).\n"
        "مثال: d = x2mdate(44957)", (-1, 1))
    add("addtodate", addtodate,
        "d = addtodate(D,Q,field) — مقدار Q به میدان field سریال "
        "D افزوده می‌شود؛ field یکی از 'year' و 'month' و 'day' "
        "و 'hour' و 'minute' و 'second' و 'millisecond' است "
        "(سال و ماه با گیرهٔ پایان ماه).\n"
        "مثال: d = addtodate(datenum(2023,1,31),1,'month')",
        (-1, 1))
    add("months", months,
        "m = months(d1,d2) — شمار ماه‌های کامل از d1 تا d2 "
        "(سریال یا datetime؛ منفی اگر d2 پیش از d1 باشد).\n"
        "مثال: m = months(datenum(2023,1,31),datenum(2023,3,15))",
        (-1, 1))
    add("lweekdate", lweekdate,
        "d = lweekdate(Weekday,Year,Month) — سریال آخرین روز "
        "هفتهٔ Weekday در ماه (1 یکشنبه تا 7 شنبه).\n"
        "مثال: d = lweekdate(6,2023,1)", (-1, 1))
    add("nweekdate", nweekdate,
        "d = nweekdate(N,Weekday,Year,Month) — سریال Nامین روز "
        "هفتهٔ Weekday در ماه (1 یکشنبه تا 7 شنبه).\n"
        "مثال: d = nweekdate(3,2,2023,1)", (-1, 1))
    add("weeknum", weeknum,
        "n = weeknum(D) یا weeknum(D,W) — شمارهٔ هفتهٔ سال سریال "
        "D؛ هفتهٔ 1 حاوی 1 ژانویه است و W صفر آغاز یکشنبه "
        "(پیش‌فرض) و یک آغاز دوشنبه است.\n"
        "مثال: n = weeknum(datenum(2023,1,31))", (-1, 1))
    add("isregular", isregular,
        "[tf,dt] = isregular(D) یا isregular(D,unit) — آیا گام "
        "بردار datetime یا duration D یکتا و یکنواست؛ unit یکی "
        "از 'years' و 'quarters' و 'months' و 'weeks' و 'days' و "
        "'time' (پیش‌فرض) است و dt گام است (NaN اگر نامنظم).\n"
        "مثال: tf = isregular(datetime(2023,1,1)+days([0 1 2]))",
        (-1, 2))
    add("time", time_fn,
        "d = time(c) — بخش زمانی calendarDuration c به‌صورت "
        "duration.\n"
        "مثال: d = time(calendarDuration(0,0,0,2,30,0))", (-1, 1))
    return S
