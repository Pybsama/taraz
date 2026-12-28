"""Plan-2 step 253 (Lane 1): datetime conversion functions.

isnat, isdst, tzoffset, posixtime, juliandate, convertTo and
calendar were entirely undefined in Taraz (coordinator
verified missing from mr.BUILTINS at 2730 builtins;
re-verified before this step), although datetime, duration
and calendarDuration exist, so the standard documented
conversions died at first call.  Taraz stores a datetime as
an unzoned datenum double (NaN is NaT) and its constructor
rejects 'TimeZone', so every Taraz datetime is unzoned and
the MathWorks unzoned contracts (datetime.isnat / .isdst /
.tzoffset / .posixtime / .juliandate / .convertTo and
calendar reference pages, R2026b) are implemented exactly:

- tf = isnat(t): logical, same size, true exactly at NaT.
- tf = isdst(t): false for all elements when the TimeZone
  property is empty (the page's own sentence), which is
  every datetime Taraz can hold.
- [dt,dst] = tzoffset(t): the page states the offset of an
  unzoned datetime is not defined, so both outputs are NaN
  durations of the same size, never an invented zero offset.
- p = posixtime(t): seconds since 1970-01-01 00:00 UTC,
  unzoned values treated as UTC (documented unzoned example
  datetime('2016-07-29 10:05:24') + calmonths(1:3) ->
  [1472465124 1475143524 1477735524]).  NaT gives NaN.
- jd = juliandate(t): days since noon UTC 24-Nov-4714 BCE,
  proleptic Gregorian, unzoned treated as UTC (documented
  unzoned example, same three dates ->
  [2457629.92041667 2457660.92041667 2457690.92041667]).
  NaT gives NaN.
- X = convertTo(D,dateType): the double-output dateTypes
  'excel' (documented D = datetime(2019,10:12,1,12,0,0) ->
  [43739.5 43770.5 43800.5]; the documented 1900 leap-year
  discontinuity, 59 on 28-Feb-1900 and 61 on 1-Mar-1900, is
  kept), 'excel1904', 'juliandate', 'modifiedjuliandate'
  (0 at midnight 17-Nov-1858), 'posixtime', 'yyyymmdd'
  (documented 20140402 = 2-Apr-2014) and 'datenum'.  NaT
  gives NaN.
- c = calendar / calendar(y,m) / calendar(d): the 6-by-7
  Sunday-first month matrix, zeros outside the month; d is
  a datetime scalar, a text timestamp or a legacy serial
  date number.  With no output the month is displayed with
  its header instead (documented December 1999 form).

Catalogued rejected, never approximated:
- timezones is not registered.  MATLAB returns its own
  446-by-4 IANA table (Name/Area/UTCOffset/DSTOffset) and
  the database version as a second output; Taraz carries
  no IANA database, and the host's zoneinfo list (498 names
  including aliases, host-dependent version, absent on
  some installs) is not that table, so returning it would
  be invented data.  It stays undefined until Taraz gains
  a time-zone database of its own.
- Zoned forms of isdst/tzoffset/posixtime/juliandate cannot
  arise: the datetime constructor rejects 'TimeZone'.
- convertTo's uint64/int64 dateTypes ('ntp', '.net',
  'ntfs', 'tt2000', 'epochtime'): Taraz numerics are
  doubles and cannot hold those tick counts exactly (the
  documented .NET example is 637055280000000000, beyond
  2^53), so they are rejected by name.
- calendar year 0 (documented as nonnegative) and
  non-scalar / NaT / unreadable calendar inputs: Taraz
  dates run from year 1.

Witness: test_compat253.py -- 15 of 16 guard tests red
before (14 undefined-function errors and the exist check;
the rejection test passed vacuously), green after;
reference values are the MathWorks pages' own examples.
Builtins +7.
"""

import datetime as _datetime


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    DateTimeArray = H["DateTimeArray"]
    DurationArray = H["DurationArray"]
    from_datenum = H["from_datenum"]
    CAT = "تاریخ و زمان"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def need_datetime(name, a, extra=0):
        if len(a) != 1 + extra or \
                not isinstance(a[0], DateTimeArray):
            err(name, f"{name}(t)؛ t آرایهٔ datetime است")
        return a[0]

    def grid(dt, fn, dtype=float):
        """Elementwise map over a datetime grid, same size
        (empty grids keep their shape)."""
        rows = [[fn(x) for x in row] for row in dt.data]
        if not dt.size:
            return np.empty(dt.shape, dtype=dtype)
        return np.array(rows, dtype=dtype).reshape(dt.shape)

    def is_nat(x):
        return x != x

    # Epoch offsets in datenum days.  datenum(1970,1,1) is
    # 719529 and datenum(1858,11,17) is 678942 in Taraz's
    # own reckoning (ordinal + 366); the Julian offset
    # makes 2014-05-01 12:00 UTC the integer 2456779.
    _POSIX_EPOCH = 719529.0
    _JULIAN_OFFSET = 1721058.5
    _MJD_EPOCH = 678942.0
    _EXCEL_1904_EPOCH = 695422.0   # datenum(1904,1,1) -> 0
    _EXCEL_BUG_DAY = 694021.0      # datenum(1900,3,1)

    def posixtime_of(x):
        if is_nat(x):
            return np.nan
        # Taraz datenums are doubles near 7.4e5 days, a
        # ~10-microsecond grid; rounding to the microsecond
        # clears float dust (1472465123.9999995 for the
        # documented 1472465124) without inventing digits.
        return round((x - _POSIX_EPOCH) * 86400e6) / 1e6

    def juliandate_of(x):
        return np.nan if is_nat(x) else x + _JULIAN_OFFSET

    def excel_of(x):
        if is_nat(x):
            return np.nan
        # Excel wrongly treats 1900 as a leap year: serial
        # 59 is 28-Feb-1900 and 61 is 1-Mar-1900, so the
        # offset shifts by one day at the bug day.
        offset = 693960.0 if x >= _EXCEL_BUG_DAY else 693961.0
        # documented: rounded to the nearest microsecond
        return round((x - offset) * 86400e6) / 86400e6

    # ---------- isnat / isdst ----------
    def isnat(it, a):
        dt = need_datetime("isnat", a)
        return grid(dt, is_nat, dtype=bool)

    def isdst(it, a):
        dt = need_datetime("isdst", a)
        # Taraz datetimes are unzoned; documented false for
        # all elements when TimeZone is empty.
        return grid(dt, lambda x: False, dtype=bool)

    # ---------- tzoffset ----------
    def tzoffset(it, a):
        dt = need_datetime("tzoffset", a)
        # Unzoned: the offset is documented as not defined,
        # so dt and dst are NaN durations, never zero.
        rows = [[np.nan for _ in row] for row in dt.data]
        return multi_out(it, [
            DurationArray(rows, "h", ncols=dt.shape[1]),
            DurationArray([list(r) for r in rows], "h",
                          ncols=dt.shape[1])])

    # ---------- posixtime / juliandate ----------
    def posixtime(it, a):
        return grid(need_datetime("posixtime", a),
                    posixtime_of)

    def juliandate(it, a):
        return grid(need_datetime("juliandate", a),
                    juliandate_of)

    # ---------- convertTo ----------
    _INTEGER_TYPES = ("ntp", ".net", "ntfs", "tt2000",
                      "epochtime")

    def convert_to(it, a):
        if len(a) < 2 or not isinstance(a[0], DateTimeArray):
            err("convertTo", "X = convertTo(D, dateType)؛ "
                "D آرایهٔ datetime و dateType نام صورت عددی "
                "مقصد است")
        text = text_of(a[1])
        kind = text.strip().lower() if text is not None \
            else None
        if kind in _INTEGER_TYPES:
            err("convertTo", f"dateType ‏'{kind}' خروجی "
                "uint64/int64 می‌خواهد و عددهای تراز double "
                "است و شمار تیک‌ها را دقیق نگه نمی‌دارد؛ "
                "صورت‌های double این‌ها هستند: 'excel' و "
                "'excel1904' و 'juliandate' و "
                "'modifiedjuliandate' و 'posixtime' و "
                "'yyyymmdd' و 'datenum'")
        if len(a) != 2:
            err("convertTo", "X = convertTo(D, dateType)؛ "
                "جفت نام-مقدار فقط برای 'epochtime' است که "
                "پشتیبانی نمی‌شود")
        dt = a[0]
        if kind == "datenum":
            return grid(dt, lambda x: float(x))
        if kind == "posixtime":
            return grid(dt, posixtime_of)
        if kind == "juliandate":
            return grid(dt, juliandate_of)
        if kind == "modifiedjuliandate":
            return grid(dt, lambda x: np.nan if is_nat(x)
                        else x - _MJD_EPOCH)
        if kind == "excel":
            return grid(dt, excel_of)
        if kind == "excel1904":
            return grid(dt, lambda x: np.nan if is_nat(x)
                        else round((x - _EXCEL_1904_EPOCH)
                                   * 86400e6) / 86400e6)
        if kind == "yyyymmdd":
            def ymd_num(x):
                if is_nat(x):
                    return np.nan
                d = from_datenum(x)
                return float(d.year * 10000 + d.month * 100
                             + d.day)
            return grid(dt, ymd_num)
        err("convertTo", "dateType یکی از 'excel' و "
            "'excel1904' و 'juliandate' و "
            "'modifiedjuliandate' و 'posixtime' و 'yyyymmdd' "
            "و 'datenum' است")

    # ---------- calendar ----------
    _MONTH_NAMES = ("January", "February", "March", "April",
                    "May", "June", "July", "August",
                    "September", "October", "November",
                    "December")
    _TEXT_FORMATS = ("%Y-%m-%d", "%d-%b-%Y", "%Y/%m/%d",
                     "%m/%d/%Y", "%Y-%m-%d %H:%M:%S",
                     "%d-%b-%Y %H:%M:%S")

    def scalar_int(name, v, what):
        if type(v) is not np.ndarray or v.size != 1 or \
                v.dtype.kind not in "iuf":
            err(name, f"{what} عدد صحیح اسکالر است")
        x = float(v.ravel()[0])
        if x != x or x != int(x):
            err(name, f"{what} عدد صحیح اسکالر است")
        return int(x)

    def calendar_ym(a):
        if not a:
            today = _datetime.date.today()
            return today.year, today.month
        if len(a) == 2:
            year = scalar_int("calendar", a[0], "y")
            month = scalar_int("calendar", a[1], "m")
            if not 1 <= month <= 12:
                err("calendar", "m عدد صحیح 1 تا 12 است")
            if year < 1:
                err("calendar", "y در تراز از 1 آغاز می‌شود؛ "
                    "سال صفر و منفی پشتیبانی نمی‌شود")
            return year, month
        if len(a) == 1:
            v = a[0]
            if isinstance(v, DateTimeArray):
                if v.size != 1:
                    err("calendar", "d مقدار datetime "
                        "اسکالر است")
                x = v.data[0][0]
                if is_nat(x):
                    err("calendar", "NaT ماهی ندارد که "
                        "تقویمش نمایش داده شود")
                d = from_datenum(x)
                return d.year, d.month
            text = text_of(v)
            if text is not None:
                t = text.strip()
                for fmt in _TEXT_FORMATS:
                    try:
                        d = _datetime.datetime.strptime(t, fmt)
                        return d.year, d.month
                    except ValueError:
                        continue
                err("calendar", f"متن تاریخ خوانده نشد: "
                    f"{text!r}؛ صورت 'yyyy-mm-dd' یا "
                    "'dd-MMM-yyyy' بده، یا datetime بساز")
            if type(v) is np.ndarray and v.size == 1 and \
                    v.dtype.kind in "iuf":
                # legacy serial date number, as documented
                x = float(v.ravel()[0])
                if x != x:
                    err("calendar", "شمارهٔ سریالی NaN ماهی "
                        "ندارد")
                try:
                    d = from_datenum(x)
                except (ValueError, OverflowError):
                    err("calendar", "شمارهٔ سریالی "
                        f"{x:g} تاریخ معتبر نیست")
                return d.year, d.month
            err("calendar", "calendar یا calendar(y, m) یا "
                "calendar(d)؛ d مقدار datetime اسکالر یا متن "
                "تاریخ یا شمارهٔ سریالی است")
        err("calendar", "calendar یا calendar(y, m) یا "
            "calendar(d)")

    def calendar_matrix(year, month):
        first = _datetime.date(year, month, 1)
        # Sunday-first column of the 1st (Python Mon=0)
        lead = (first.weekday() + 1) % 7
        if month == 12:
            nxt = _datetime.date(year + 1, 1, 1) \
                if year < 9999 else None
            last_day = 31
        else:
            nxt = _datetime.date(year, month + 1, 1)
            last_day = (nxt - _datetime.timedelta(days=1)).day
        cells = [0] * lead + list(range(1, last_day + 1))
        cells += [0] * (42 - len(cells))
        return [cells[i:i + 7] for i in range(0, 42, 7)]

    def calendar(it, a):
        year, month = calendar_ym(a)
        rows = calendar_matrix(year, month)
        if it._nout_stack[-1] == 0:
            # documented display form: header, then the
            # Sunday-to-Saturday weeks
            lines = [f"{_MONTH_NAMES[month - 1]} {year}",
                     "  Su  Mo  Tu  We  Th  Fr  Sa"]
            for row in rows:
                if not any(row):
                    continue
                lines.append("".join(
                    f"{d:4d}" if d else "    "
                    for d in row).rstrip())
            it.output.append("\n".join(lines))
            return None
        return np.array(rows, dtype=float)

    return {
        "isnat": (
            isnat,
            "tf = isnat(t)\n"
            "برای هر عنصر datetime ‏t می‌گوید NaT است یا نه؛ "
            "خروجی logical هم‌اندازهٔ t است.\n"
            "مثال: tf = isnat([datetime(2020, 1, 1) NaT])",
            (1, 1), CAT),
        "isdst": (
            isdst,
            "tf = isdst(t)\n"
            "می‌گوید هر عنصر datetime در ساعت تابستانی است "
            "یا نه. datetimeهای تراز منطقهٔ زمانی ندارند و "
            "برای datetime بی‌منطقه، پاسخ مستند همه false "
            "است؛ خروجی logical هم‌اندازهٔ t است.\n"
            "مثال: tf = isdst(datetime(2014, 3, 7:11))",
            (1, 1), CAT),
        "tzoffset": (
            tzoffset,
            "dt = tzoffset(t)  یا  [dt, dst] = tzoffset(t)\n"
            "فاصلهٔ منطقهٔ زمانی هر عنصر datetime از UTC و "
            "جابه‌جایی ساعت تابستانی آن، به صورت duration. "
            "datetimeهای تراز منطقهٔ زمانی ندارند و فاصلهٔ "
            "datetime بی‌منطقه تعریف‌نشده است، پس هر دو "
            "خروجی duration ‏NaN هم‌اندازهٔ t است.\n"
            "مثال: dt = tzoffset(datetime(2020, 1, 1))",
            (1, 2), CAT),
        "posixtime": (
            posixtime,
            "p = posixtime(t)\n"
            "زمان POSIX هر عنصر datetime: ثانیه‌های سپری‌شده "
            "از 1970-01-01 00:00:00 UTC؛ datetime بی‌منطقه "
            "UTC انگاشته می‌شود. NaT، ‏NaN می‌دهد.\n"
            "مثال: p = posixtime(datetime(2020, 1, 1))",
            (1, 1), CAT),
        "juliandate": (
            juliandate,
            "jd = juliandate(t)\n"
            "تاریخ ژولیانی هر عنصر datetime: روزهای سپری‌شده "
            "از ظهر UTC روز 24-Nov-4714 BCE در تقویم "
            "گریگوری پیش‌نگر؛ datetime بی‌منطقه UTC انگاشته "
            "می‌شود. NaT، ‏NaN می‌دهد.\n"
            "مثال: jd = juliandate(datetime(2014, 5, 1, "
            "12, 0, 0))",
            (1, 1), CAT),
        "convertTo": (
            convert_to,
            "X = convertTo(D, dateType)\n"
            "هر عنصر datetime ‏D را به صورت عددی dateType "
            "برمی‌گرداند: 'excel' و 'excel1904' و "
            "'juliandate' و 'modifiedjuliandate' و "
            "'posixtime' و 'yyyymmdd' و 'datenum'. صورت‌های "
            "uint64/int64 ('ntp' و '.net' و 'ntfs' و "
            "'tt2000' و 'epochtime') پشتیبانی نمی‌شود، زیرا "
            "عددهای تراز double است. NaT، ‏NaN می‌دهد.\n"
            "مثال: X = convertTo(datetime(2019, 10, 1, 12, "
            "0, 0), 'excel')",
            (-2, 1), CAT),
        "calendar": (
            calendar,
            "c = calendar  یا  c = calendar(y, m)  یا  "
            "c = calendar(d)\n"
            "تقویم ماه به صورت ماتریس عددی 6x7: هفته‌ها از "
            "یکشنبه تا شنبه و روزهای بیرون ماه صفر است. d "
            "مقدار datetime اسکالر یا متن تاریخ یا شمارهٔ "
            "سریالی است و بی‌ورودی، ماه جاری است. بی‌خروجی "
            "صدا زده شود، ماه را با سرخطش نمایش می‌دهد.\n"
            "مثال: c = calendar(1999, 12)",
            # arity 0 so the bare zero-input call works,
            # as with today (ext_compat249)
            (0, 1), CAT),
    }
