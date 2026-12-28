#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 354 Lane 2: datetime/calendar + duration differential fuzz.

Reference: Python datetime/calendar arithmetic and closed forms
(datenum = ordinal + 366, posixtime/juliandate/excel offsets,
week-of-year with week 1 starting 1-Jan and later weeks on Sunday,
ISO week, greedy calendar between) and the documented MathWorks
contract (R2026b Dates and Time page: datetime/duration/
calendarDuration families, datenum rollover of out-of-range
components, ConvertFrom/InputFormat/TimeZone, month/day names,
second fractional + 'secondofday', dateshift dayofweek rules,
juliandate 'modifiedjuliandate', datestr numeric format codes,
eomdate(serial,months), split/time overloads).

Missing documented names implemented in ext_fuzz354.py:
exceltime, yyyymmdd, m2xdate, x2mdate, addtodate, months,
lweekdate, nweekdate, weeknum, isregular, time.
Not built (remainder): timezones (table of zone names) and
datetick (axes graphics, no numeric contract).

3 seeds, element-counted like fuzz350: a shape error or an
EvalError on a valid call counts every reference element as
mismatched; a structurally invalid call is 1 element and must
raise EvalError (a raw Python leak counts as mismatch).
"""
import calendar
import math
import os
import sys
from datetime import date, datetime, timedelta

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import mr  # noqa: E402

SEEDS = [354354, 2718, 42]
results = {}
fails = []


def sec(name, elems, mism, detail=""):
    e, m = results.get(name, (0, 0))
    results[name] = (e + elems, m + mism)
    if mism and detail and len(fails) < 300:
        fails.append(f"{name}: {detail}")


def fmt(a):
    a = np.asarray(a, dtype=float)
    if a.ndim == 0:
        return repr(float(a))
    if a.ndim == 1:
        a = a.reshape(1, -1)
    return "[" + ";".join(" ".join(repr(float(v)) for v in r)
                          for r in a) + "]"


def run(src):
    return mr.run_source(src).env


def _num(v):
    """Numeric view of a Taraz value (datetime/duration/cal too)."""
    if isinstance(v, mr.DateTimeArray):
        return np.array(v.data, dtype=float)
    if isinstance(v, mr.DurationArray):
        return np.array(v.data, dtype=float)  # days
    if isinstance(v, mr.CalendarDurationArray):
        return np.array([[float(c) for c in elem] for row in v.data
                         for elem in row], dtype=float)
    return np.asarray(v, dtype=float)


def cmp(name, src, ref, var="x", rtol=1e-9, atol=1e-9):
    ref = np.asarray(ref, dtype=float)
    if ref.ndim == 1:
        ref = ref.reshape(1, -1)
    try:
        got = _num(run(src)[var])
    except Exception as e:  # noqa: BLE001
        sec(name, ref.size, ref.size,
            f"{src[:100]} -> {type(e).__name__}: {e}"[:200])
        return None
    if got.shape != ref.shape:
        sec(name, ref.size, ref.size,
            f"{src[:100]} shape {got.shape} != {ref.shape}")
        return got
    bad = ~np.isclose(got, ref, rtol=rtol, atol=atol, equal_nan=True)
    sec(name, ref.size, int(bad.sum()),
        f"{src[:100]} got={got.ravel()[:5]} ref={ref.ravel()[:5]}"
        if bad.any() else "")
    return got


def cmp_str(name, src, ref, var="x"):
    try:
        got = run(src)[var]
        if isinstance(got, mr.StringArray):
            got = got.data[0][0]
    except Exception as e:  # noqa: BLE001
        sec(name, 1, 1, f"{src[:100]} -> {type(e).__name__}: {e}"[:200])
        return
    sec(name, 1, 0 if got == ref else 1,
        f"{src[:100]} got={got!r} ref={ref!r}" if got != ref else "")


def expect_err(name, src):
    try:
        run(src)
        sec(name, 1, 1, f"{src[:100]} -> no error")
    except mr.EvalError:
        sec(name, 1, 0)
    except Exception as e:  # noqa: BLE001
        sec(name, 1, 1, f"{src[:100]} raw leak {type(e).__name__}: {e}"[:200])


# ---------------- independent references ----------------
def dnum(dt):
    """MATLAB serial date number of a datetime/date."""
    base = dt.toordinal() + 366
    if isinstance(dt, datetime):
        base += (dt.hour * 3600 + dt.minute * 60 + dt.second
                 + dt.microsecond / 1e6) / 86400
    return base


def add_months(dt, m):
    total = dt.year * 12 + (dt.month - 1) + m
    y, mo = divmod(total, 12)
    mo += 1
    d = min(dt.day, calendar.monthrange(y, mo)[1])
    return dt.replace(year=y, month=mo, day=d)


def between_ref(a, b, comps=("years", "months", "days", "time")):
    """Greedy calendar difference as (months, days, seconds)."""
    if b < a:
        m, d, s = between_ref(b, a, comps)
        return (-m, -d, -s)
    months = days = 0
    secs = 0.0
    cur = a
    step = {"years": 12, "quarters": 3, "months": 1}
    for c in comps:
        if c in step:
            k = step[c]
            n = 0
            while add_months(cur, (n + 1) * k) <= b:
                n += 1
            months += n * k
            cur = add_months(cur, n * k)
        elif c == "weeks":
            n = (b - cur).days // 7
            days += 7 * n
            cur += timedelta(days=7 * n)
        elif c == "days":
            n = (b - cur).days
            days += n
            cur += timedelta(days=n)
        elif c == "time":
            secs = (b - cur).total_seconds()
            cur = b
    return (months, days, secs)


def week_of_year(dt, monday=False):
    jan1 = date(dt.year, 1, 1)
    off = (jan1.weekday() if monday
           else (jan1.weekday() + 1) % 7)  # Sunday=0
    return (dt.timetuple().tm_yday - 1 + off) // 7 + 1


def excel_ref(dt, datetype=0):
    n = dnum(dt)
    if datetype == 1:
        return n - 695422  # 1904 system: datenum(1904,1,1)=695423 -> 1
    # 1900 system, fake 29-Feb-1900: offset 693960 from 1-Mar-1900
    return n - (693960 if dt >= datetime(1900, 3, 1) else 693961)


def dt_src(dt):
    return (f"datetime({dt.year},{dt.month},{dt.day},"
            f"{dt.hour},{dt.minute},{dt.second + dt.microsecond/1e6!r})")


def rand_dts(rng, n, y0=1990, y1=2035):
    out = []
    for _ in range(n):
        y = int(rng.integers(y0, y1))
        mo = int(rng.integers(1, 13))
        d = int(rng.integers(1, calendar.monthrange(y, mo)[1] + 1))
        out.append(datetime(y, mo, d, int(rng.integers(0, 24)),
                            int(rng.integers(0, 60)),
                            int(rng.integers(0, 60))))
    return out


MON = ["January", "February", "March", "April", "May", "June",
       "July", "August", "September", "October", "November",
       "December"]
DOW = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday",
       "Friday", "Saturday"]


for seed in SEEDS:
    rng = np.random.default_rng(seed)
    dts = rand_dts(rng, 24)
    Y = [d.year for d in dts]
    MO = [d.month for d in dts]
    D = [d.day for d in dts]
    H = [d.hour for d in dts]
    MI = [d.minute for d in dts]
    S = [d.second for d in dts]
    DN = [dnum(d) for d in dts]

    # ---- datenum / datevec / datetime construction
    cmp("datenum_ymd", f"x=datenum({fmt(Y)},{fmt(MO)},{fmt(D)});",
        [dnum(date(y, m, d)) for y, m, d in zip(Y, MO, D)])
    cmp("datenum_hms",
        f"x=datenum({fmt(Y)},{fmt(MO)},{fmt(D)},{fmt(H)},{fmt(MI)},{fmt(S)});",
        DN)
    cmp("datenum_matrix",
        f"x=datenum({fmt(np.array([Y[:6], MO[:6], D[:6]]).T)});",
        [[dnum(date(y, m, d))] for y, m, d in zip(Y[:6], MO[:6], D[:6])])
    cmp("datenum_matrix6",
        "x=datenum(" + fmt(np.array(
            [Y[:6], MO[:6], D[:6], H[:6], MI[:6], S[:6]]).T) + ");",
        [[v] for v in DN[:6]])
    # documented rollover: out-of-range components carry over;
    # month < 1 is set to 1
    roll = [(2023, 13, 1), (2023, 25, 15), (2023, 1, 32), (2023, 2, 29),
            (2024, 2, 30), (2023, 1, 0), (2023, 0, 15), (2023, -3, 15)]
    cmp("datenum_rollover",
        "x=datenum(" + fmt([r[0] for r in roll]) + ","
        + fmt([r[1] for r in roll]) + "," + fmt([r[2] for r in roll]) + ");",
        [dnum(add_months(datetime(r[0], max(r[1], 1) if r[1] < 1 else 1, 1),
                         0 if r[1] < 1 else r[1] - 1)
              + timedelta(days=r[2] - 1)) for r in roll])
    cmp("datenum_rollover_hms",
        "x=datenum(2023,1,31,25,70,90);",
        [dnum(datetime(2023, 2, 1, 2, 11, 30))])
    cmp("datevec", f"x=datevec({fmt(DN[:8])});",
        [[d.year, d.month, d.day, d.hour, d.minute, d.second]
         for d in dts[:8]])
    cmp("datevec_col", "x=datevec(" + fmt([[v] for v in DN[:4]]) + ");",
        [[d.year, d.month, d.day, d.hour, d.minute, d.second]
         for d in dts[:4]])
    cmp("datetime_ymd",
        f"x=datetime({fmt(Y)},{fmt(MO)},{fmt(D)});",
        [dnum(date(y, m, d)) for y, m, d in zip(Y, MO, D)])
    cmp("datetime_hms",
        f"x=datetime({fmt(Y)},{fmt(MO)},{fmt(D)},{fmt(H)},{fmt(MI)},{fmt(S)});",
        DN)
    cmp("datetime_matrix",
        "x=datetime(" + fmt(np.array([Y[:5], MO[:5], D[:5]]).T) + ");",
        [[dnum(date(y, m, d))] for y, m, d in zip(Y[:5], MO[:5], D[:5])])
    cmp("datetime_convertfrom_datenum",
        f"x=datetime({fmt(DN[:6])},'ConvertFrom','datenum');", DN[:6])
    cmp("datetime_convertfrom_posix",
        "x=datetime([0 86400 1675123200],'ConvertFrom','posixtime');",
        [dnum(datetime(1970, 1, 1)), dnum(datetime(1970, 1, 2)),
         dnum(datetime(2023, 1, 31))])
    cmp("datetime_convertfrom_excel",
        "x=datetime([44957 61 1],'ConvertFrom','excel');",
        [dnum(datetime(2023, 1, 31)), dnum(datetime(1900, 3, 1)),
         dnum(datetime(1900, 1, 1))])
    cmp("datetime_convertfrom_julian",
        "x=datetime([2451545 2440587.5],'ConvertFrom','juliandate');",
        [dnum(datetime(2000, 1, 1, 12)), dnum(datetime(1970, 1, 1))])
    cmp("datetime_convertfrom_yyyymmdd",
        "x=datetime([20230131 20240229],'ConvertFrom','yyyymmdd');",
        [dnum(datetime(2023, 1, 31)), dnum(datetime(2024, 2, 29))])
    cmp_str("datetime_inputformat",
            "x=datestr(datetime('31-Jan-2023','InputFormat',"
            "'dd-MMM-yyyy'),'yyyy-mm-dd');", "2023-01-31")
    cmp("datetime_timezone_posix",
        "x=posixtime(datetime(2023,7,1,12,0,0,"
        "'TimeZone','America/New_York'));",
        [(datetime(2023, 7, 1, 16) - datetime(1970, 1, 1)).total_seconds()])
    cmp("isdst_tz",
        "x=isdst(datetime(2023,7,1,'TimeZone','America/New_York'));",
        [1.0])
    cmp("tzoffset_tz",
        "x=hours(tzoffset(datetime(2023,1,1,"
        "'TimeZone','America/New_York')));", [-5.0])

    # ---- datestr codes and formats
    d0 = dts[0]
    codes = {
        0: d0.strftime("%d-%b-%Y %H:%M:%S"),
        1: d0.strftime("%d-%b-%Y"),
        2: d0.strftime("%m/%d/%y"),
        6: d0.strftime("%m/%d"),
        13: d0.strftime("%H:%M:%S"),
        14: d0.strftime("%I:%M:%S %p"),
        15: d0.strftime("%H:%M"),
        16: d0.strftime("%I:%M %p"),
        23: d0.strftime("%m/%d/%Y"),
        29: d0.strftime("%Y-%m-%d"),
        30: d0.strftime("%Y%m%dT%H%M%S"),
        31: d0.strftime("%Y-%m-%d %H:%M:%S"),
    }
    for code, ref in codes.items():
        cmp_str("datestr_codes", f"x=datestr({dnum(d0)!r},{code});", ref)
    cmp_str("datestr_fmt",
            f"x=datestr({dnum(d0)!r},'yyyy-mm-dd HH:MM:SS');",
            d0.strftime("%Y-%m-%d %H:%M:%S"))
    cmp_str("datestr_default", f"x=datestr({dnum(d0)!r});",
            d0.strftime("%d-%b-%Y %H:%M:%S"))

    # ---- component extraction
    srcs = "[" + " ".join(dt_src(d) for d in dts[:12]) + "]"
    sub = dts[:12]
    cmp("year", f"x=year({srcs});", [d.year for d in sub])
    cmp("quarter", f"x=quarter({srcs});",
        [(d.month - 1) // 3 + 1 for d in sub])
    cmp("month", f"x=month({srcs});", [d.month for d in sub])
    cmp("day", f"x=day({srcs});", [d.day for d in sub])
    cmp("hour", f"x=hour({srcs});", [d.hour for d in sub])
    cmp("minute", f"x=minute({srcs});", [d.minute for d in sub])
    cmp("second", f"x=second({srcs});", [d.second for d in sub])
    cmp("second_frac",
        "x=second(datetime(2023,1,1,0,0,1.5));", [1.5])
    cmp("second_ofday",
        f"x=second({dt_src(d0)},'secondofday');",
        [d0.hour * 3600 + d0.minute * 60 + d0.second])
    cmp("weekday", f"x=weekday({srcs});",
        [(d.weekday() + 1) % 7 + 1 for d in sub])
    cmp("weekday_serial", f"x=weekday({fmt(DN[:12])});",
        [(d.weekday() + 1) % 7 + 1 for d in sub])
    cmp_str("weekday_name",
            f"[a,x]=weekday({dt_src(d0)});",
            DOW[(d0.weekday() + 1) % 7])
    cmp_str("month_name", f"x=month({dt_src(d0)},'name');",
            MON[d0.month - 1])
    cmp_str("day_name", f"x=day({dt_src(d0)},'name');",
            DOW[(d0.weekday() + 1) % 7])
    cmp("week", f"x=week({srcs});", [week_of_year(d) for d in sub])
    cmp("week_ofmonth", f"x=week({srcs},'weekofmonth');",
        [(d.day - 1 + (date(d.year, d.month, 1).weekday() + 1) % 7) // 7 + 1
         for d in sub])
    cmp("week_iso", f"x=week({srcs},'iso-weekofyear');",
        [d.isocalendar()[1] for d in sub])
    cmp("ymd", f"[a,b,x]=ymd({srcs});", [d.day for d in sub])
    cmp("hms", f"[a,b,x]=hms({srcs});", [d.second for d in sub])
    cmp("isweekend", f"x=isweekend({srcs});",
        [1.0 if d.weekday() >= 5 else 0.0 for d in sub])

    # ---- eomday / eomdate / calendar
    cmp("eomday", f"x=eomday({fmt(Y)},{fmt(MO)});",
        [calendar.monthrange(y, m)[1] for y, m in zip(Y, MO)])
    cmp("eomdate", f"x=eomdate({fmt(DN[:10])},0);",
        [dnum(datetime(d.year, d.month,
                       calendar.monthrange(d.year, d.month)[1]))
         for d in dts[:10]])
    cmp("eomdate_shift", f"x=eomdate({fmt(DN[:10])},2);",
        [dnum(add_months(datetime(d.year, d.month, 1), 2)
              .replace(day=calendar.monthrange(
                  add_months(datetime(d.year, d.month, 1), 2).year,
                  add_months(datetime(d.year, d.month, 1), 2).month)[1]))
         for d in dts[:10]])
    y0, m0 = dts[1].year, dts[1].month
    cal = np.zeros((6, 7))
    first = date(y0, m0, 1)
    off = (first.weekday() + 1) % 7
    for dd in range(1, calendar.monthrange(y0, m0)[1] + 1):
        cal[(off + dd - 1) // 7, (off + dd - 1) % 7] = dd
    cmp("calendar", f"x=calendar({y0},{m0});", cal)

    # ---- duration family
    vals = rng.normal(0, 50, 16)
    unit_days = {"years": 365.2425, "days": 1.0, "hours": 1 / 24,
                 "minutes": 1 / 1440, "seconds": 1 / 86400,
                 "milliseconds": 1 / 86400000}
    for u, f in unit_days.items():
        cmp(f"dur_{u}", f"x=days({u}({fmt(vals)}));", vals * f)
        cmp(f"dur_to_{u}", f"x={u}(days({fmt(vals)}));", vals / f)
    hh = rng.integers(0, 48, 8).astype(float)
    mm = rng.integers(0, 90, 8).astype(float)
    ss = rng.integers(0, 90, 8).astype(float)
    cmp("duration_hms",
        f"x=seconds(duration({fmt(hh)},{fmt(mm)},{fmt(ss)}));",
        hh * 3600 + mm * 60 + ss)
    cmp("duration_format",
        "x=seconds(duration(1,30,0,'Format','hh:mm:ss'));", [5400.0])
    cmp("duration_arith",
        f"x=hours(days({fmt(vals[:8])})+hours({fmt(vals[8:])}));",
        vals[:8] * 24 + vals[8:])
    cmp("datetime_plus_duration",
        f"x={dt_src(d0)}+hours(37);",
        [dnum(d0 + timedelta(hours=37))])
    cmp("datetime_diff",
        f"x=hours({dt_src(dts[2])}-{dt_src(dts[3])});",
        [(dts[2] - dts[3]).total_seconds() / 3600])
    cmp("timeofday", f"x=hours(timeofday({srcs}));",
        [d.hour + d.minute / 60 + d.second / 3600 for d in sub])
    cmp("etime",
        "x=etime(" + fmt([[d.year, d.month, d.day, d.hour, d.minute,
                           d.second] for d in dts[:4]]) + ","
        + fmt([[d.year, d.month, d.day, d.hour, d.minute, d.second]
               for d in dts[4:8]]) + ");",
        [[(a - b).total_seconds()] for a, b in zip(dts[:4], dts[4:8])])

    # ---- calendar durations
    for u, months, days_ in [("calyears", 12, 0), ("calquarters", 3, 0),
                             ("calmonths", 1, 0), ("calweeks", 0, 7),
                             ("caldays", 0, 1)]:
        k = rng.integers(-5, 6, 6).astype(float)
        cmp(f"cal_{u}", f"x={u}({fmt(k)});",
            [[months * v, days_ * v, 0.0] for v in k])
    cmp("calendarDuration_ctor",
        "x=calendarDuration(1,2,3,4,5,6);", [[14, 3, 4 * 3600 + 5 * 60 + 6]])
    cmp("cal_add_datetime",
        "x=datetime(2023,1,31)+calmonths(1);",
        [dnum(datetime(2023, 2, 28))])
    cmp("cal_add_datetime2",
        f"x={dt_src(d0)}+calmonths(3)+caldays(10);",
        [dnum(add_months(d0, 3) + timedelta(days=10))])
    cmp("split_caldur",
        "[a,b,x]=split(calendarDuration(1,2,3,4,5,6),"
        "{'years','months','days'});", [3.0])
    cmp("split_duration",
        "[a,b,x]=split(duration(25,30,15),{'hours','minutes','seconds'});",
        [15.0])
    cmp("time_caldur", "x=hours(time(calendarDuration(0,0,0,2,30,0)));",
        [2.5])

    # ---- between / caldiff / dateshift
    pairs = [(dts[i], dts[i + 12]) for i in range(10)]
    cmp("between",
        "x=[" + ";".join(
            f"between({dt_src(a)},{dt_src(b)})" for a, b in pairs) + "];",
        [list(between_ref(a, b)) for a, b in pairs], atol=1e-4)
    cmp("between_months",
        "x=[" + ";".join(
            f"between({dt_src(a)},{dt_src(b)},'months')"
            for a, b in pairs) + "];",
        [list(between_ref(a, b, ("months",))) for a, b in pairs])
    cmp("between_ymd",
        "x=[" + ";".join(
            f"between({dt_src(a)},{dt_src(b)},"
            "{'years','months','days','time'})" for a, b in pairs) + "];",
        [list(between_ref(a, b)) for a, b in pairs], atol=1e-4)
    seq = sorted(dts[:6])
    cmp("caldiff",
        "x=caldiff([" + " ".join(dt_src(d) for d in seq) + "]);",
        [list(between_ref(seq[i], seq[i + 1])) for i in range(5)],
        atol=1e-4)
    cmp("caldiff_days",
        "x=caldiff([" + " ".join(dt_src(d) for d in seq) + "],'days');",
        [list(between_ref(seq[i], seq[i + 1], ("days",)))
         for i in range(5)])
    for unit, fn in [
            ("month", lambda d: d.replace(day=1, hour=0, minute=0, second=0)),
            ("year", lambda d: d.replace(month=1, day=1, hour=0,
                                         minute=0, second=0)),
            ("day", lambda d: d.replace(hour=0, minute=0, second=0)),
            ("quarter", lambda d: d.replace(
                month=(d.month - 1) // 3 * 3 + 1, day=1, hour=0,
                minute=0, second=0))]:
        cmp(f"dateshift_start_{unit}",
            f"x=dateshift({srcs},'start','{unit}');",
            [dnum(fn(d)) for d in sub])
    cmp("dateshift_end_month",
        f"x=dateshift({srcs},'end','month');",
        [dnum(datetime(d.year, d.month,
                       calendar.monthrange(d.year, d.month)[1]))
         for d in sub])
    cmp("dateshift_dow_next",
        f"x=dateshift({dt_src(d0)},'dayofweek',2,'next');",
        [dnum(d0.replace(hour=0, minute=0, second=0)
              + timedelta(days=((1 - d0.weekday()) % 7) or 7))])
    cmp("dateshift_dow_name",
        f"x=dateshift({dt_src(d0)},'dayofweek','monday','previous');",
        [dnum(d0.replace(hour=0, minute=0, second=0)
              - timedelta(days=((d0.weekday() - 0) % 7) or 7))])

    # ---- conversions
    cmp("posixtime", f"x=posixtime({srcs});",
        [(d - datetime(1970, 1, 1)).total_seconds() for d in sub])
    cmp("juliandate", f"x=juliandate({srcs});",
        [dnum(d) + 1721058.5 for d in sub])
    cmp("juliandate_modified",
        f"x=juliandate({srcs},'modifiedjuliandate');",
        [dnum(d) + 1721058.5 - 2400000.5 for d in sub])
    cmp("convertTo_datenum", f"x=convertTo({srcs},'datenum');",
        [dnum(d) for d in sub])
    cmp("convertTo_excel", f"x=convertTo({srcs},'excel');",
        [excel_ref(d) for d in sub])
    cmp("convertTo_posix", f"x=convertTo({srcs},'posixtime');",
        [(d - datetime(1970, 1, 1)).total_seconds() for d in sub])
    cmp("isdst_unzoned", f"x=isdst({srcs});", [0.0] * 12)
    cmp("tzoffset_unzoned", f"x=hours(tzoffset({srcs}));",
        [float("nan")] * 12)
    cmp("isnat", "x=isnat([NaT datetime(2023,1,1)]);", [1.0, 0.0])
    cmp("type_checks",
        "x=[isdatetime(datetime(2023,1,1)) isduration(days(1)) "
        "iscalendarduration(calmonths(1)) isdatetime(days(1))];",
        [1.0, 1.0, 1.0, 0.0])

    # ---- NEW names (ext_fuzz354)
    cmp("exceltime", f"x=exceltime({srcs});",
        [excel_ref(d) for d in sub])
    cmp("exceltime_1904", f"x=exceltime({srcs},'1904');",
        [excel_ref(d, 1) for d in sub])
    cmp("exceltime_1900_edge",
        "x=exceltime([datetime(1900,1,1) datetime(1900,2,28) "
        "datetime(1900,3,1)]);", [1.0, 59.0, 61.0])
    cmp("yyyymmdd", f"x=yyyymmdd({srcs});",
        [d.year * 10000 + d.month * 100 + d.day for d in sub])
    cmp("m2xdate", f"x=m2xdate({fmt(DN[:12])});",
        [excel_ref(d) for d in sub])
    cmp("m2xdate_1904", f"x=m2xdate({fmt(DN[:12])},1);",
        [excel_ref(d, 1) for d in sub])
    cmp("x2mdate", f"x=x2mdate({fmt([excel_ref(d) for d in sub])});",
        [dnum(d) for d in sub])
    cmp("x2mdate_1904",
        f"x=x2mdate({fmt([excel_ref(d, 1) for d in sub])},1);",
        [dnum(d) for d in sub])
    for field, delta in [("year", None), ("month", None),
                         ("day", timedelta(days=37)),
                         ("hour", timedelta(hours=37)),
                         ("minute", timedelta(minutes=37)),
                         ("second", timedelta(seconds=37))]:
        if field == "year":
            ref = add_months(d0, 24)
            q = 2
        elif field == "month":
            ref = add_months(d0, -3)
            q = -3
        else:
            ref = d0 + delta
            q = 37
        cmp(f"addtodate_{field}",
            f"x=addtodate({dnum(d0)!r},{q},'{field}');", [dnum(ref)])
    cmp("months",
        "x=[" + ";".join(
            f"months({dnum(a)!r},{dnum(b)!r})" for a, b in pairs) + "];",
        [[between_ref(a, b, ("months",))[0]] for a, b in pairs])
    cmp("months_dt",
        f"x=months({dt_src(pairs[0][0])},{dt_src(pairs[0][1])});",
        [between_ref(pairs[0][0], pairs[0][1], ("months",))[0]])
    # lweekdate / nweekdate: weekday 1=Sunday..7=Saturday
    lw_ref, nw_ref = [], []
    for d in sub:
        last = calendar.monthrange(d.year, d.month)[1]
        cands = [date(d.year, d.month, dd) for dd in range(1, last + 1)
                 if (date(d.year, d.month, dd).weekday() + 1) % 7 + 1 == 6]
        lw_ref.append(dnum(cands[-1]))
        nw_ref.append(dnum(cands[2] if len(cands) > 2 else cands[-1]))
    cmp("lweekdate",
        f"x=lweekdate(6,{fmt(Y[:12])},{fmt(MO[:12])});", lw_ref)
    cmp("nweekdate",
        f"x=nweekdate(3,6,{fmt(Y[:12])},{fmt(MO[:12])});", nw_ref)
    cmp("weeknum", f"x=weeknum({fmt(DN[:12])});",
        [week_of_year(d) for d in sub])
    cmp("weeknum_monday", f"x=weeknum({fmt(DN[:12])},1);",
        [week_of_year(d, monday=True) for d in sub])
    cmp("isregular_time",
        "x=isregular(datetime(2023,1,1)+days([0 1 2 3]));", [1.0])
    cmp("isregular_time_bad",
        "x=isregular(datetime(2023,1,1)+days([0 1 3]));", [0.0])
    cmp("isregular_months",
        "x=isregular(datetime(2023,1,31)+calmonths(0:3),'months');",
        [1.0])
    cmp("isregular_months_time",
        "x=isregular(datetime(2023,1,31)+calmonths(0:3),'time');",
        [0.0])
    cmp("isregular_step",
        "[a,x]=isregular(minutes([0 15 30 45]));", [15 / 1440])
    cmp("isregular_step_months",
        "[a,x]=isregular(datetime(2023,1,15)+calmonths(0:2:4),'months');",
        [[2, 0, 0]])

    # ---- structurally invalid inputs must raise EvalError
    for src in [
            "x=datetime(2023,1);",
            "x=datenum('not a date');",
            "x=datestr(datenum(2023,1,1),99);",
            "x=eomday(2023,13);",
            "x=weekday('x');",
            "x=between(datetime(2023,1,1),5);",
            "x=dateshift(datetime(2023,1,1),'bogus','month');",
            "x=posixtime(5);",
            "x=days('x');",
            "x=calmonths(1.5);",
            "x=exceltime(5);",
            "x=exceltime(datetime(2023,1,1),'1905');",
            "x=yyyymmdd(5);",
            "x=addtodate(datenum(2023,1,1),1,'bogus');",
            "x=months(5,'x');",
            "x=lweekdate(8,2023,1);",
            "x=nweekdate(0,6,2023,1);",
            "x=weeknum('x');",
            "x=isregular([1 2 3]);",
            "x=time(days(1));",
            "x=m2xdate('x');",
            "x=x2mdate([1 2],7);",
    ]:
        expect_err("invalid", src)

total_e = sum(e for e, _ in results.values())
total_m = sum(m for _, m in results.values())
for name in sorted(results):
    e, m = results[name]
    print(f"{name:32s} {e:6d} {m:6d}")
print(f"TOTAL {total_e} elements, {total_m} mismatches")
for f in fails[:60]:
    print("FAIL", f)
