"""Plan-2 step 237 (Lane 1): timerange / withtol /
synchronize -- closes the step-213 flagged timetable
gap (timerange/withtol rejected by name; synchronize
existed only in the phase-575 Taraz dialect).

Documented contract followed (MathWorks timerange /
withtol / synchronize pages):
- timerange(start,end[,type]): a timetable row
  subscript selecting rows whose times lie in the
  interval; default type 'openright' [start,end),
  also 'closed' [start,end], 'open' (start,end) and
  'openleft' (start,end].  Bounds are datetime or
  duration scalars, or date text for datetime rows.
- withtol(rowTimes,tol): a row subscript selecting
  rows whose times are within the duration tol of any
  listed row time (inclusive).
- Both selectors work stored in a variable, in
  TT(S,:) / TT(S,'Var') / TT{S,'Var'} and in row
  deletion TT(S,:) = [] (the interpreter hook is
  _table_rows in mr.py, step 237; deletion now keeps
  a timetable a timetable).  On a plain table, or with
  mismatched time types, they error by name.
- synchronize(TT1,TT2,...,TTN[,newTimes][,method]
  [,Name,Value]): newTimes 'union' (default),
  'intersection', 'first', 'last', 'regular' (with
  'TimeStep' duration or 'SampleRate' Hz; grid spans
  the earliest first row time to the latest last) or
  an explicit datetime/duration vector; method
  'fillwithmissing' (default), 'fillwithconstant'
  ('Constant', default 0), 'previous', 'next',
  'nearest', 'linear', 'spline', 'pchip', 'makima'.
  Interpolation outside a timetable's span is missing;
  'previous' carries the last value forward and is
  missing before the first row, 'next' mirrors it,
  'nearest' always takes the nearest row.  Duplicate
  row times inside one timetable keep the last row
  (phase-575 behaviour, retained).  Clashing variable
  names take _1/_2/... suffixes: MATLAB appends the
  input timetable names, which a builtin receiving
  evaluated arguments cannot see -- recorded deviation.

Legacy dialect retained, deliberately: the phase-575
form ('Method'/'Grid' name-values, numeric-days
'TimeStep', (times,X) pairs, [TT,info] second output)
keeps its old semantics (default 'linear', missing
outside the span for every method, 'regular' over the
overlap) so existing Taraz scripts do not change
meaning; only the ambiguous plain
synchronize(TT1,TT2) form takes the MATLAB default
'fillwithmissing'.  The info struct is still returned
as a second output in both forms.

Honest remainders, all erroring by name: struct or
object variables in synchronize; calendarDuration
variables under interpolation methods; a 'Constant'
whose type does not match a variable fills that
variable with missing instead (MATLAB applies the
constant per variable type).

Witness: test_compat237.py -- 17 of 21 guard tests
red before (timerange/withtol rejected by name,
synchronize MATLAB forms missing or wrong-default),
green after; spline/pchip values checked against
scipy and makima against the fuzz-verified makima
builtin, the independent references.
Builtins +0 (all three names already registered;
this module overrides their contracts).
"""
import bisect
import datetime as _dt
import math

EPS = 1e-10          # days; ~8.6 microseconds
EXACT = 1e-9         # exact-time match tolerance, days


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    CellArray = H["CellArray"]
    StringArray = H["StringArray"]
    CategoricalArray = H["CategoricalArray"]
    TableArray = H["TableArray"]
    StructArray = H["StructArray"]
    DateTimeArray = H["DateTimeArray"]
    DurationArray = H["DurationArray"]
    CalendarDurationArray = H["CalendarDurationArray"]
    datenum_of = H["datenum_of"]
    from_datenum = H["from_datenum"]

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    # ---------- time values ----------
    def parse_date_text(name, text):
        text = text.strip()
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M",
                    "%Y-%m-%d", "%d-%b-%Y %H:%M:%S",
                    "%d-%b-%Y %H:%M", "%d-%b-%Y",
                    "%m/%d/%Y", "%d/%m/%Y", "%Y/%m/%d"):
            try:
                return datenum_of(
                    _dt.datetime.strptime(text, fmt))
            except ValueError:
                continue
        err(name, f"تاریخ خوانده نشد: {text!r}؛ صورت "
                  "'yyyy-MM-dd HH:mm:ss' یا 'dd-MMM-yyyy'")

    def time_scalar(name, v, what):
        """(kind, value) for a datetime/duration scalar or
        date text; kind is 'datetime' or 'duration'."""
        if isinstance(v, DateTimeArray) and v.size == 1:
            val = float(v.data[0][0])
            kind = "datetime"
        elif isinstance(v, DurationArray) and v.size == 1:
            val = float(v.data[0][0])
            kind = "duration"
        elif text_of(v) is not None:
            return "datetime", parse_date_text(
                name, text_of(v))
        else:
            err(name, f"{what} یک datetime یا duration "
                      "اسکالر یا متن تاریخ باشد")
        if math.isnan(val):
            err(name, f"{what} گمشده (NaT/NaN) نمی‌شود")
        return kind, val

    def time_vector(name, v, what):
        if isinstance(v, (DateTimeArray, DurationArray)):
            kind = ("datetime" if isinstance(v, DateTimeArray)
                    else "duration")
            vals = [float(x) for x in v.flat_column_major()]
            if any(math.isnan(x) for x in vals):
                err(name, f"{what} گمشده (NaT/NaN) نمی‌شود")
            return kind, vals
        err(name, f"{what} بردار datetime یا duration باشد")

    def fmt_time(kind, val):
        if kind == "datetime":
            return from_datenum(val).strftime(
                "%d-%b-%Y %H:%M:%S")
        return f"{val * 24:g} hr"

    def row_kind(name, t):
        if not isinstance(t, TableArray) \
                or not t.is_timetable:
            err(name, "زیرنویس زمان فقط روی timetable "
                      "می‌نشیند؛ جدول ساده زمان سطر ندارد")
        return ("datetime" if isinstance(t.rowtimes,
                                         DateTimeArray)
                else "duration")

    def check_kind(name, want, got):
        if want != got:
            err(name, f"نوع زمان زیرنویس ({want}) با زمان "
                      f"سطرهای timetable ({got}) نمی‌خواند")

    # ---------- selectors ----------
    # StringArray subclasses, like ext_compat213's
    # vartype selector, so echo/disp shows the
    # documented text; _spawn returns a fresh selector
    # so a stored selector survives copying.
    def selector_class():
        class TimeSelector(StringArray):
            def _spawn(self, rows):
                return self._clone()

        return TimeSelector

    TimeSelector = selector_class()

    class TimeRangeSelector(TimeSelector):
        def __init__(self, kind, start, end, itype):
            self.kind, self.start, self.end = kind, start, end
            self.itype = itype
            left = "[" if itype in ("closed", "openright") \
                else "("
            right = "]" if itype in ("closed", "openleft") \
                else ")"
            super().__init__([[
                "timetable timerange subscript: Select "
                "timetable rows with times in the interval "
                f"{left}{fmt_time(kind, start)}, "
                f"{fmt_time(kind, end)}{right}"]])

        def _clone(self):
            return TimeRangeSelector(
                self.kind, self.start, self.end, self.itype)

        def taraz_time_rows(self, t):
            check_kind("timerange", self.kind,
                       row_kind("timerange", t))
            lo_inc = self.itype in ("closed", "openright")
            hi_inc = self.itype in ("closed", "openleft")
            out = []
            for i, row in enumerate(t.rowtimes.data):
                x = float(row[0])
                lo = x >= self.start - EPS if lo_inc \
                    else x > self.start + EPS
                hi = x <= self.end + EPS if hi_inc \
                    else x < self.end - EPS
                if lo and hi:
                    out.append(i)
            return out

    class WithTolSelector(TimeSelector):
        def __init__(self, kind, times, tol):
            self.kind, self.times, self.tol = kind, times, tol
            super().__init__([[
                "timetable withtol subscript: Select "
                "timetable rows with times within "
                f"{tol * 86400:g} seconds of the specified "
                "row times"]])

        def _clone(self):
            return WithTolSelector(
                self.kind, list(self.times), self.tol)

        def taraz_time_rows(self, t):
            check_kind("withtol", self.kind,
                       row_kind("withtol", t))
            return [i for i, row in enumerate(t.rowtimes.data)
                    if any(abs(float(row[0]) - x)
                           <= self.tol + EPS
                           for x in self.times)]

    def timerange(it, args):
        if len(args) not in (2, 3):
            err("timerange",
                "S = timerange(startTime, endTime[, type])")
        kind, start = time_scalar("timerange", args[0],
                                  "startTime")
        kind2, end = time_scalar("timerange", args[1],
                                 "endTime")
        if kind != kind2:
            err("timerange", "startTime و endTime هم‌نوع "
                             "باشند (هر دو datetime یا هر "
                             "دو duration)")
        itype = "openright"
        if len(args) == 3:
            text = text_of(args[2])
            if text is None or text.strip().lower() not in (
                    "closed", "open", "openleft", "openright"):
                err("timerange", "type یکی از 'closed' و "
                                 "'open' و 'openleft' و "
                                 "'openright' است")
            itype = text.strip().lower()
        return TimeRangeSelector(kind, start, end, itype)

    def withtol(it, args):
        if len(args) != 2:
            err("withtol", "S = withtol(rowTimes, tol)")
        if isinstance(args[0], (DateTimeArray,
                                DurationArray)) \
                and args[0].size == 1:
            kind, val = time_scalar("withtol", args[0],
                                    "rowTimes")
            times = [val]
        else:
            kind, times = time_vector("withtol", args[0],
                                      "rowTimes")
        if not isinstance(args[1], DurationArray) \
                or args[1].size != 1:
            err("withtol", "tol یک duration اسکالر باشد: "
                           "withtol(rowTimes, seconds(5))")
        tol = float(args[1].data[0][0])
        if math.isnan(tol) or tol < 0:
            err("withtol", "tol نامنفی باشد")
        return WithTolSelector(kind, times, tol)

    # ---------- synchronize ----------
    METHODS = ("fillwithmissing", "fillwithconstant",
               "previous", "next", "nearest", "linear",
               "spline", "pchip", "makima")
    INTERP = ("linear", "spline", "pchip", "makima")
    NEW_TIMES = ("union", "intersection", "first", "last",
                 "regular")
    LEGACY_METHODS = ("linear", "previous", "next",
                      "nearest", "fillwithmissing")

    def dedup(old, cols):
        """Sort (pairs form) and keep the last row of any
        duplicate time, as phase 575 did."""
        order = sorted(range(len(old)), key=lambda i: old[i])
        keep = []
        for i in order:
            if keep and abs(old[i] - old[keep[-1]]) <= EXACT:
                keep[-1] = i
            else:
                keep.append(i)
        return [old[i] for i in keep], keep

    def pick_index(old, t, method, legacy):
        """Source row for pick/fill methods, or None for
        missing.  legacy: outside the span is missing
        for every method (phase-575 semantics)."""
        if not old:
            return None
        j = bisect.bisect_left(old, t - EXACT)
        if j < len(old) and abs(old[j] - t) <= EXACT:
            return j
        if method in ("fillwithmissing", "fillwithconstant"):
            return None
        if legacy and (t < old[0] or t > old[-1]):
            return None
        if method == "previous":
            return j - 1 if j > 0 else None
        if method == "next":
            return j if j < len(old) else None
        # nearest (ties take the earlier row, as retime)
        if j == 0:
            return 0
        if j >= len(old):
            return len(old) - 1
        return j - 1 if t - old[j - 1] <= old[j] - t else j

    def interp_values(old, y, new, method):
        """One real column interpolated onto new; outside
        the span (and NaN source values) stay NaN."""
        out = np.full(len(new), np.nan)
        if not old:
            return out
        exact = {}
        for i, t in enumerate(old):
            exact[t] = y[i]
        inside = [k for k, t in enumerate(new)
                  if old[0] - EXACT <= t <= old[-1] + EXACT]
        if not inside:
            return out
        q = np.array([min(max(new[k], old[0]), old[-1])
                      for k in inside])
        if len(old) == 1:
            vals = np.where(
                np.abs(q - old[0]) <= EXACT, y[0], np.nan)
        elif method == "linear" or len(old) == 2:
            vals = np.interp(q, old, y)
        elif method == "spline" and len(old) == 3:
            vals = np.polyval(np.polyfit(old, y, 2), q)
        elif method == "makima":
            vals = makima_values(old, y, q)
        else:
            from scipy import interpolate as _si
            if method == "spline":
                fn = _si.CubicSpline(old, y)
            else:
                fn = _si.PchipInterpolator(old, y)
            vals = np.asarray(fn(q), dtype=float)
        for k, v in zip(inside, vals):
            out[k] = v
        return out

    def makima_values(old, y, q):
        """Modified Akima (MathWorks makima): node slopes
        are secant slopes weighted by
        |m_{i+1}-m_i| + |m_{i+1}+m_i|/2 and the mirror
        weight, end secants linearly extrapolated; the
        same formula ext_fuzz230 fuzz-verified for the
        makima builtin (scipy 1.11 has no makima)."""
        x = np.asarray(old, dtype=float)
        v = np.asarray(y, dtype=float)
        m = np.diff(v) / np.diff(x)
        me = np.concatenate(
            ([3 * m[0] - 2 * m[1], 2 * m[0] - m[1]], m,
             [2 * m[-1] - m[-2], 3 * m[-1] - 2 * m[-2]]))
        w1 = np.abs(me[3:] - me[2:-1]) \
            + np.abs(me[3:] + me[2:-1]) / 2
        w2 = np.abs(me[1:-2] - me[:-3]) \
            + np.abs(me[1:-2] + me[:-3]) / 2
        den = w1 + w2
        d = np.where(den == 0, (me[1:-2] + me[2:-1]) / 2,
                     (w1 * me[1:-2] + w2 * me[2:-1])
                     / np.where(den == 0, 1, den))
        j = np.clip(np.searchsorted(x, q, side="right") - 1,
                    0, len(x) - 2)
        h = x[j + 1] - x[j]
        s = (q - x[j]) / h
        return ((2 * s ** 3 - 3 * s ** 2 + 1) * v[j]
                + (s ** 3 - 2 * s ** 2 + s) * h * d[j]
                + (-2 * s ** 3 + 3 * s ** 2) * v[j + 1]
                + (s ** 3 - s ** 2) * h * d[j + 1])

    def constant_for(col, constant):
        """The fill value for one variable under
        fillwithconstant, or the _MISSING sentinel when
        the constant's type does not match the variable."""
        if type(col) is np.ndarray:
            if type(constant) is np.ndarray \
                    and constant.size == 1:
                return constant.ravel()[0]
            return _MISSING
        if isinstance(col, StringArray):
            return constant if isinstance(constant, str) \
                else _MISSING
        if isinstance(col, CategoricalArray):
            return constant if isinstance(constant, str) \
                and constant in col.cats else _MISSING
        if isinstance(col, (DateTimeArray, DurationArray)):
            if type(constant) is type(col) \
                    and constant.size == 1:
                return float(constant.data[0][0])
            return _MISSING
        if isinstance(col, CellArray):
            return constant
        return _MISSING

    class _Missing:
        pass

    _MISSING = _Missing()

    def resample(col, old, new, method, constant, legacy):
        """One variable resampled from old row times onto
        new row times."""
        if isinstance(col, (StructArray, TableArray)) or \
                type(col).__name__ == "ClassObject":
            err("synchronize",
                f"متغیر {type(col).__name__} در synchronize "
                "پشتیبانی نمی‌شود")
        if method in INTERP and isinstance(
                col, CalendarDurationArray):
            err("synchronize",
                "متغیر calendarDuration با روش درون‌یابی "
                "نمی‌آید؛ 'previous' یا 'nearest' بزن")
        width = col.shape[1]
        if type(col) is np.ndarray and col.dtype != bool:
            if method in INTERP:
                parts = [interp_values(
                    old, np.real(col[:, j]).astype(float),
                    new, method) for j in range(width)]
                if np.iscomplexobj(col):
                    imag = [interp_values(
                        old, np.imag(col[:, j]).astype(float),
                        new, method) for j in range(width)]
                    return np.array(parts).T + 1j * \
                        np.array(imag).T
                return np.array(parts).T.reshape(len(new),
                                                 width)
            fill = constant_for(col, constant) \
                if method == "fillwithconstant" else _MISSING
            out = np.full((len(new), width), np.nan,
                          dtype=complex if np.iscomplexobj(col)
                          else float)
            for r, t in enumerate(new):
                src = pick_index(old, t, method, legacy)
                if src is not None:
                    out[r] = col[src]
                elif fill is not _MISSING:
                    out[r] = fill
            return out
        if type(col) is np.ndarray:      # logical
            if method in INTERP:
                return resample(col.astype(float), old, new,
                                method, constant, legacy)
            fill = constant_for(col, constant) \
                if method == "fillwithconstant" else _MISSING
            out = np.zeros((len(new), width), dtype=bool)
            for r, t in enumerate(new):
                src = pick_index(old, t, method, legacy)
                if src is not None:
                    out[r] = col[src]
                elif fill is not _MISSING:
                    out[r] = bool(fill)
            return out
        if isinstance(col, (DateTimeArray, DurationArray)) \
                and method in INTERP:
            parts = []
            for j in range(width):
                y = [float(col.data[i][j])
                     for i in range(len(old))]
                parts.append(interp_values(old, y, new,
                                           method))
            return col._spawn([
                [float(parts[j][r]) for j in range(width)]
                for r in range(len(new))])
        # grid / cell variables: pick rows, fill missing
        fill = constant_for(col, constant) \
            if method == "fillwithconstant" else _MISSING
        rows = []
        for t in new:
            src = pick_index(
                old, t,
                "fillwithmissing" if method in INTERP
                else method, legacy)
            if src is not None:
                rows.append(list(col.data[src]))
            elif fill is not _MISSING:
                rows.append([fill] * width)
            elif isinstance(col, CellArray):
                rows.append([H["empty_array"]()] * width)
            elif isinstance(col, (StringArray,
                                  CategoricalArray)):
                rows.append([None] * width)
            else:
                rows.append([np.nan] * width)
        if isinstance(col, CellArray):
            return CellArray(rows)
        return col._spawn(rows)

    def series_from_table(tt):
        kind = ("datetime" if isinstance(tt.rowtimes,
                                         DateTimeArray)
                else "duration")
        old = [float(r[0]) for r in tt.rowtimes.data]
        return kind, old, list(zip(tt.names, tt.cols)), tt

    def series_from_pair(a, i):
        v = a[i]
        if isinstance(v, (DateTimeArray, DurationArray)):
            kind, old = time_vector("synchronize", v,
                                    "زمان‌های سری")
            proto = v
        else:
            try:
                g = np.asarray(H["as_array"](v), dtype=float)
            except Exception:
                err("synchronize",
                    "هر ورودی timetable باشد (یا در فرم "
                    "قدیمی تراز جفت (times, X))")
            old = [float(x) for x in g.ravel(order="F")]
            if any(math.isnan(x) for x in old):
                err("synchronize", "زمان سری NaN نمی‌شود")
            kind, proto = "numeric", None
        if i + 1 >= len(a):
            err("synchronize",
                "هر سری یا timetable است یا جفت (times, X)")
        X = np.asarray(H["as_array"](a[i + 1]), dtype=float)
        if X.ndim == 1:
            X = X.reshape(-1, 1)
        if X.shape[0] == 1 and X.shape[1] == len(old) \
                and len(old) > 1:
            X = X.T
        if X.shape[0] != len(old):
            err("synchronize",
                "سطرهای X با زمان‌ها نمی‌خواند")
        cols = [(f"Var{k + 1}", X[:, [k]])
                for k in range(X.shape[1])]
        return kind, old, cols, proto

    def slice_cols(cols, keep):
        out = []
        for nm, col in cols:
            if type(col) is np.ndarray:
                out.append((nm, col[keep, :]))
            elif isinstance(col, CellArray):
                out.append((nm, CellArray(
                    [list(col.data[i]) for i in keep])))
            else:
                out.append((nm, col._spawn(
                    [list(col.data[i]) for i in keep])))
        return out

    def synchronize(it, a):
        if len(a) < 2:
            err("synchronize",
                "TT = synchronize(TT1, TT2[, newTimes]"
                "[, method])")
        legacy = False
        series = []       # (kind, old, cols, proto/tt)
        if isinstance(a[0], TableArray):
            i = 0
            while i < len(a) and isinstance(a[i], TableArray):
                if not a[i].is_timetable:
                    err("synchronize",
                        "ورودی‌ها timetable باشند؛ جدول "
                        "ساده زمان سطر ندارد")
                series.append(series_from_table(a[i]))
                i += 1
            if len(series) < 2:
                err("synchronize",
                    "دست‌کم دو timetable می‌خواهد: "
                    "synchronize(TT1, TT2)")
            rest = list(a[i:])
        else:
            legacy = True
            i = 0
            for _ in range(2):
                if i >= len(a):
                    err("synchronize",
                        "فرم قدیمی دو سری (times, X) "
                        "می‌خواهد")
                series.append(series_from_pair(a, i))
                i += 2
            rest = list(a[i:])
        kinds = {s[0] for s in series}
        if len(kinds) > 1:
            err("synchronize",
                "زمان همهٔ timetableها هم‌نوع باشد (همه "
                "datetime یا همه duration)")

        # positional newTimes / method, then name-values
        new_kind, new_vec, method = None, None, None
        pos = []
        while rest and len(pos) < 2:
            v = rest[0]
            text = text_of(v)
            if text is not None and text.strip().lower() \
                    in NEW_TIMES + METHODS:
                pos.append(text.strip().lower())
                rest = rest[1:]
            elif isinstance(v, (DateTimeArray,
                                DurationArray)):
                if new_vec is not None or new_kind:
                    err("synchronize",
                        "newTimes دوبار آمده است")
                kind, new_vec = time_vector(
                    "synchronize", v, "newTimes")
                if kind != series[0][0]:
                    err("synchronize",
                        "newTimes هم‌نوع زمان سطرها باشد")
                if any(new_vec[k] > new_vec[k + 1] + EXACT
                       for k in range(len(new_vec) - 1)):
                    err("synchronize",
                        "newTimes صعودی مرتب باشد")
                rest = rest[1:]
            else:
                break
        for text in pos:
            if text in NEW_TIMES:
                if new_kind or new_vec is not None:
                    err("synchronize",
                        "newTimes دوبار آمده است")
                new_kind = text
            else:
                if method:
                    err("synchronize", "method دوبار آمده است")
                method = text
        opts = H["name_value"](
            "synchronize", rest,
            ["Constant", "TimeStep", "SampleRate",
             "Method", "Grid"])
        if "Method" in opts or "Grid" in opts:
            legacy = True
        if "Method" in opts:
            text = opts["Method"]
            if not isinstance(text, str) \
                    or text.strip().lower() \
                    not in LEGACY_METHODS:
                err("synchronize",
                    "Method یکی از " +
                    " و ".join(LEGACY_METHODS) + " است")
            if method:
                err("synchronize", "method دوبار آمده است")
            method = text.strip().lower()
        if "Grid" in opts:
            text = opts["Grid"]
            if not isinstance(text, str) \
                    or text.strip().lower() not in (
                        "union", "intersection", "regular"):
                err("synchronize",
                    "Grid یکی از union و intersection و "
                    "regular است")
            if new_kind or new_vec is not None:
                err("synchronize", "newTimes دوبار آمده است")
            new_kind = text.strip().lower()
        step = None
        if "TimeStep" in opts and "SampleRate" in opts:
            err("synchronize",
                "'TimeStep' و 'SampleRate' با هم نمی‌آیند")
        if "TimeStep" in opts:
            v = opts["TimeStep"]
            if isinstance(v, DurationArray) and v.size == 1:
                step = float(v.data[0][0])
            elif type(v) is np.ndarray and v.size == 1:
                # legacy numeric step, in days
                legacy = True
                step = float(v.ravel()[0])
            else:
                err("synchronize",
                    "'TimeStep' یک duration اسکالر باشد: "
                    "'TimeStep', hours(1)")
            if not math.isfinite(step) or step <= 0:
                err("synchronize", "'TimeStep' مثبت باشد")
        if "SampleRate" in opts:
            v = opts["SampleRate"]
            if type(v) is not np.ndarray or v.size != 1:
                err("synchronize",
                    "'SampleRate' عدد اسکالر (هرتز) باشد")
            rate = float(v.ravel()[0])
            if not math.isfinite(rate) or rate <= 0:
                err("synchronize", "'SampleRate' مثبت باشد")
            step = 1.0 / (rate * 86400.0)
        if step is not None:
            if new_kind not in (None, "regular") \
                    or new_vec is not None:
                err("synchronize",
                    "'TimeStep'/'SampleRate' فقط با "
                    "'regular' می‌آید")
            new_kind = "regular"
        if new_kind == "regular" and step is None:
            err("synchronize",
                "'regular' گام می‌خواهد: synchronize(TT1,"
                "TT2,'regular',method,'TimeStep',hours(1))")
        constant = np.array([[0.0]])
        if "Constant" in opts:
            if method not in (None, "fillwithconstant"):
                err("synchronize",
                    "'Constant' فقط با 'fillwithconstant' "
                    "معنا دارد")
            method = "fillwithconstant"
            v = opts["Constant"]
            constant = v if not isinstance(v, str) \
                else v
            if type(v) is np.ndarray and v.size != 1:
                err("synchronize",
                    "'Constant' اسکالر باشد")
        if method is None:
            method = "linear" if legacy else "fillwithmissing"
        if new_kind is None and new_vec is None:
            new_kind = "union"

        # dedup each series (last duplicate row wins)
        deduped = []
        for kind, old, cols, proto in series:
            old2, keep = dedup(old, cols)
            deduped.append((kind, old2,
                            slice_cols(cols, keep), proto))
        series = deduped
        nonempty = [s for s in series if s[1]]

        if new_vec is not None:
            grid = list(new_vec)
            grid_kind = "vector"
        elif new_kind == "union":
            grid = sorted({t for s in series for t in s[1]})
            grid_kind = "union"
        elif new_kind == "intersection":
            common = set(series[0][1])
            for s in series[1:]:
                common &= set(s[1])
            grid = sorted(common)
            grid_kind = "intersection"
            if legacy and not grid:
                err("synchronize", "زمان مشترکی نیست")
        elif new_kind == "first":
            grid = list(series[0][1])
            grid_kind = "first"
        elif new_kind == "last":
            grid = list(series[-1][1])
            grid_kind = "last"
        else:                                   # regular
            if not nonempty:
                err("synchronize",
                    "شبکهٔ regular روی timetable خالی "
                    "ساخته نمی‌شود")
            if legacy:
                lo = max(s[1][0] for s in nonempty)
                hi = min(s[1][-1] for s in nonempty)
                if hi < lo:
                    err("synchronize",
                        "بازهٔ مشترک دو سری خالی است")
            else:
                lo = min(s[1][0] for s in nonempty)
                hi = max(s[1][-1] for s in nonempty)
            k_max = int(math.floor((hi - lo) / step + 1e-9))
            if k_max > 200000:
                err("synchronize",
                    "شبکه از 200000 نقطه می‌گذرد")
            grid = [lo + k * step for k in range(k_max + 1)]
            grid_kind = "regular"

        # variable names: clashes take _1/_2/... suffixes
        counts = {}
        for _k, _o, cols, _p in series:
            for nm, _c in cols:
                counts[nm] = counts.get(nm, 0) + 1
        out_names, out_cols = [], []
        for idx, (_k, old, cols, _p) in enumerate(series):
            for nm, col in cols:
                name = f"{nm}_{idx + 1}" \
                    if counts[nm] > 1 else nm
                while name in out_names:
                    name += "_"
                out_names.append(name)
                out_cols.append(resample(
                    col, old, grid, method, constant,
                    legacy))
        first = series[0][3]
        if isinstance(first, TableArray):
            time_name = first.time_name
            if time_name in out_names:
                err("synchronize",
                    f"نام متغیر {time_name!r} با نام زمان "
                    "سطرها یکی است")
            TT = TableArray(out_names, out_cols, None,
                            first.rowtimes._spawn(
                                [[t] for t in grid]),
                            time_name)
        elif first is not None:        # legacy (times, X)
            TT = TableArray(out_names, out_cols, None,
                            first._spawn([[t] for t in grid]),
                            "Time")
        else:
            TT = TableArray(["Time"] + out_names,
                            [np.array([[t] for t in grid],
                                      dtype=float)] + out_cols)

        def num(x):
            return np.array([[float(x)]])

        fields = ["rows", "grid", "method", "overlapStart",
                  "overlapEnd", "leftRows", "rightRows"]
        row = {
            "rows": num(len(grid)), "grid": grid_kind,
            "method": method,
            "overlapStart": num(max(s[1][0]
                                    for s in nonempty))
            if nonempty else num(np.nan),
            "overlapEnd": num(min(s[1][-1]
                                  for s in nonempty))
            if nonempty else num(np.nan),
            "leftRows": num(len(series[0][1])),
            "rightRows": num(len(series[1][1])),
        }
        return multi_out(it, [TT, StructArray(fields,
                                              [[row]])])

    CAT = "جدول"
    return {
        "timerange": (
            timerange,
            "S = timerange(startTime, endTime)  یا  "
            "S = timerange(startTime, endTime, 'closed')\n"
            "زیرنویس سطر timetable است: سطرهایی را "
            "برمی‌دارد که زمانشان در بازه است؛ پیش‌فرض "
            "'openright' یعنی [start,end) و 'closed' "
            "[start,end] و 'open' (start,end) و 'openleft' "
            "(start,end] است. کران‌ها datetime یا duration "
            "اسکالر یا متن تاریخ‌اند و گزینش‌گر در متغیر "
            "هم می‌نشیند: TT(S,:) و حذف سطر TT(S,:) = [].\n"
            "مثال: TT = timetable(datetime(2026,1,1) + "
            "hours([0;1;2]), [10;20;30]); U = "
            "TT(timerange(datetime(2026,1,1), "
            "datetime(2026,1,1,2,0,0)), :)",
            (-1, 1), CAT),
        "withtol": (
            withtol,
            "S = withtol(rowTimes, tol)\n"
            "زیرنویس سطر timetable است: سطرهایی را "
            "برمی‌دارد که زمانشان در تلرانس tol (یک "
            "duration) از یکی از rowTimes باشد؛ "
            "گزینش‌گر در متغیر هم می‌نشیند.\n"
            "مثال: TT = timetable(datetime(2026,1,1) + "
            "minutes([0;62;120]), [10;20;30]); U = "
            "TT(withtol(datetime(2026,1,1,1,0,0), "
            "minutes(5)), :)",
            (-1, 1), CAT),
        "synchronize": (
            synchronize,
            "TT = synchronize(TT1, TT2)  یا  TT = "
            "synchronize(TT1, TT2, newTimes, method)\n"
            "timetableها را روی زمان مشترک هم‌تراز "
            "می‌کند: newTimes یکی از 'union' (پیش‌فرض) و "
            "'intersection' و 'first' و 'last' و 'regular' "
            "(با 'TimeStep' یا 'SampleRate') یا بردار زمان "
            "است و method یکی از 'fillwithmissing' "
            "(پیش‌فرض) و 'fillwithconstant' (با 'Constant') "
            "و 'previous' و 'next' و 'nearest' و 'linear' "
            "و 'spline' و 'pchip' و 'makima'. درون‌یابی "
            "بیرون از بازهٔ هر timetable گمشده می‌دهد و "
            "متغیر هم‌نام پسوند _1 و _2 می‌گیرد. فرم قدیمی "
            "تراز ('Method'/'Grid' و جفت (times,X) و خروجی "
            "دوم info) با همان معنای پیشین می‌ماند.\n"
            "مثال: TT1 = timetable(hours([0;2]), [0;20], "
            "'VariableNames', {'a'}); TT2 = "
            "timetable(hours([1;3]), [100;300], "
            "'VariableNames', {'b'}); TT = "
            "synchronize(TT1, TT2, 'union', 'linear')",
            (-1, 2), "تاریخ و زمان"),
    }
