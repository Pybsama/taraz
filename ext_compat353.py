"""Plan-2 step 353 (Lane 1): finance Basis contract; defects
D1-D4 of fuzz350-fa.md (1346 of 11461 elements), verified
against the MathWorks documentation and closed forms.

D1 yearfrac: Basis 0 = actual/actual (default), 1 = 30/360
   SIA, 2 = actual/360, 3 = actual/365, 4 = 30/360 BMA/PSA,
   5 = 30/360 ISDA, 6 = 30/360 European.  The old builtin had
   the Excel mapping (0 = US 30/360, 1 = actual/actual) and
   rejected 4-6.  StartDate/EndDate/Basis are conforming
   matrices with scalar broadcast.  Basis 0 follows the
   documented MathWorks formula -- actual days divided by the
   days from StartDate to exactly one year after StartDate
   (documented witnesses: 14-Mar-2003..14-Sep-2003 = 184/366,
   31-Jul-2015..30-Sep-2015 = 61/366) -- not the ISDA
   calendar-year split the fuzz350 reference used, so a
   residue of fuzz350 yearfrac0 elements stays mismatched
   against that reference by design.  Basis 1/4/5 likewise
   follow the documented February/31st rules of the Basis
   page.  Basis 7-13 is a named error (house convention, as
   in accrfrac), never a silent approximation.
D2 bndprice/bndyield: accrued interest uses the given Basis
   (accrfrac semantics of ext_fuzz350); discounting uses
   actual/actual by default (DiscountBasis default 0 for SIA
   bases), so w = 1 - accrfrac(DiscountBasis).  The old code
   inverted this (Basis 0 accrued 30/360, nonzero actual).
   Documented witness: bndprice(0.04,0.05,'20-Jan-1997',
   '15-Jun-2002',2,0) = 104.8106, accrued 0.4945.
D3 bndprice/bndyield: Yield/Price, CouponRate, Settle,
   Maturity, Period, Basis (and Face, CompoundingFrequency,
   DiscountBasis, EndMonthRule) are scalar-or-vector over
   NUMBONDS bonds, output column vectors; name-value
   'Period'/'Basis'/... after the four positional arguments
   (ordered Period/Basis/EndMonthRule still accepted).
   IssueDate/FirstCouponDate/LastCouponDate/StartDate and
   'LastCouponInterest','simple' are named errors, not
   silently ignored; Period 0 (zero-coupon) likewise.
D4 discrate/prdisc/cfprice/cfyield: Basis 6 (30/360
   European, 30E/360 as in fvdisc) accepted; every other
   Basis delegates to the previous implementation unchanged,
   so the house day-count conventions of ext_cf109 stand.

Invalid input raises EvalError, never a raw Python error.
No new builtin names.
"""
import calendar
import datetime
import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    name_value = H["name_value"]
    multi_out = H["multi_out"]

    import mr as _mr
    ORIG = dict(_mr.BUILTINS)
    HELP = dict(_mr.BUILTIN_HELP)
    ARITY = dict(_mr.BUILTIN_ARITY)
    CATEGORY = {}
    for title, names in _mr._HELP_CATEGORIES:
        for name in names:
            CATEGORY[name] = title

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    # ------------------------------------------------------ dates
    _FMTS = ("%d-%b-%Y", "%d-%B-%Y", "%Y-%m-%d", "%m/%d/%Y",
             "%d/%m/%Y", "%d-%b-%y", "%d %b %y", "%d %b %Y",
             "%d-%b-%Y %H:%M:%S")

    def parse_date(name, t):
        for fmt in _FMTS:
            try:
                return datetime.datetime.strptime(
                    t.strip(), fmt).date()
            except ValueError:
                continue
        err(name, f"تاریخ خوانده نشد: {t!r}")

    def date_array(name, v, what):
        """Object array of datetime.date, same shape as input."""
        items = _mr._text_items(v)
        if items is not None:
            shape, flat = items      # flat is column-major
            vals = []
            for t in flat:
                if t is None:
                    err(name, f"{what} تاریخ گمشده ندارد")
                vals.append(parse_date(name, t))
            return np.array(vals, dtype=object).reshape(
                shape, order="F")
        if type(v).__name__ == "DateTimeArray":
            a = np.asarray(v.data, dtype=float)
        else:
            try:
                a = np.asarray(H["as_array"](v))
            except Exception:
                err(name, f"{what} تاریخ datenum یا متن یا "
                    "datetime است")
            if a.dtype == object or np.iscomplexobj(a):
                err(name, f"{what} تاریخ datenum یا متن یا "
                    "datetime است")
            a = np.asarray(a, dtype=float)
        if a.ndim != 2 or a.size == 0 \
                or not np.all(np.isfinite(a)):
            err(name, f"{what} تاریخ datenum یا متن یا "
                "datetime است")
        out = np.empty(a.shape, dtype=object)
        for idx, x in np.ndenumerate(a):
            if not 367 <= x <= \
                    datetime.date.max.toordinal() + 366:
                err(name, f"{what} datenum معتبر نیست: {x}")
            out[idx] = datetime.date.fromordinal(int(x) - 366)
        return out

    def num_array(name, v, what):
        if text_of(v) is not None:
            err(name, f"{what} عددی است، نه رشته")
        try:
            a = np.asarray(H["as_array"](v))
        except Exception:
            err(name, f"{what} عددی است")
        if a.dtype == object or np.iscomplexobj(a) or a.ndim != 2 \
                or a.size == 0 or not np.all(np.isfinite(a)):
            err(name, f"{what} عدد متناهی است")
        return np.asarray(a, dtype=float)

    def check_basis(name, b):
        if b != int(b) or not 0 <= int(b) <= 13:
            err(name, "Basis عدد صحیح 0 تا 13 است")
        if int(b) > 6:
            err(name, f"Basis {int(b)} پشتیبانی نمی‌شود؛ "
                "0 تا 6 پذیرفته است (0 واقعی/واقعی، 1 و 4 و 5 "
                "و 6 روش 30/360، 2 واقعی/360، 3 واقعی/365)")
        return int(b)

    def feb_last(d):
        return d.month == 2 and d.day == \
            calendar.monthrange(d.year, 2)[1]

    def days360(name, d1, d2, basis):
        """30/360 day count for Basis 1/4/5/6 (Basis page)."""
        a, b = d1.day, d2.day
        if basis == 1:      # SIA
            if feb_last(d1) and feb_last(d2):
                b = 30
            if a == 31 or feb_last(d1):
                a = 30
            if a == 30 and b == 31:
                b = 30
        elif basis == 4:    # BMA/PSA
            if a == 31 or feb_last(d1):
                a = 30
            if a == 30 and b == 31:
                b = 30
        elif basis == 5:    # ISDA: February actual
            if a == 31:
                a = 30
            if a == 30 and b == 31:
                b = 30
        else:               # 6 European 30E/360
            a, b = min(a, 30), min(b, 30)
        return (d2.year - d1.year) * 360 \
            + (d2.month - d1.month) * 30 + (b - a)

    def yearfrac_one(name, d1, d2, basis):
        if basis == 0:
            # documented: actual days / days from StartDate to
            # exactly one year after StartDate
            try:
                nxt = datetime.date(d1.year + 1, d1.month,
                                    d1.day)
            except ValueError:      # 29-Feb start
                nxt = datetime.date(d1.year + 1, d1.month, 28)
            return (d2 - d1).days / (nxt - d1).days
        if basis == 2:
            return (d2 - d1).days / 360.0
        if basis == 3:
            return (d2 - d1).days / 365.0
        if d2 < d1:
            return -yearfrac_one(name, d2, d1, basis)
        return days360(name, d1, d2, basis) / 360.0

    # ------------------------------------------------- D1 yearfrac
    def yearfrac(it, a):
        name = "yearfrac"
        if len(a) not in (2, 3):
            err(name, "دو یا سه ورودی می‌خواهد: "
                "YearFraction = yearfrac(StartDate,EndDate,Basis)")
        d1 = date_array(name, a[0], "StartDate")
        d2 = date_array(name, a[1], "EndDate")
        basis = num_array(name, a[2], "Basis") \
            if len(a) == 3 else np.zeros((1, 1))
        try:
            d1, d2, basis = np.broadcast_arrays(d1, d2, basis)
        except ValueError:
            err(name, "ابعاد StartDate و EndDate و Basis "
                "با هم نمی‌خواند")
        out = np.empty(d1.shape, dtype=float)
        for idx in np.ndindex(d1.shape):
            b = check_basis(name, float(basis[idx]))
            out[idx] = yearfrac_one(name, d1[idx], d2[idx], b)
        return out

    # ------------------------------------------- D2/D3 bond family
    def add_months(d, months, eom=False):
        y = d.year + (d.month - 1 + months) // 12
        m = (d.month - 1 + months) % 12 + 1
        last = calendar.monthrange(y, m)[1]
        return datetime.date(y, m,
                             last if eom else min(d.day, last))

    def coupon_schedule(settle, maturity, period, eom_rule):
        step = 12 // period
        last = calendar.monthrange(maturity.year,
                                   maturity.month)[1]
        eom = bool(eom_rule) and maturity.day == last \
            and last <= 30
        future = [maturity]
        k = 1
        while True:
            d = add_months(maturity, -k * step, eom)
            if d <= settle:
                return d, list(reversed(future))
            future.append(d)
            k += 1

    def accrfrac_one(settle, prev, nxt, period, basis):
        # accrfrac semantics of ext_fuzz350
        if basis == 0:
            return (settle - prev).days / (nxt - prev).days
        if basis in (1, 4):
            a, b = prev.day, settle.day
            if a == 31:
                a = 30
            if b == 31 and a >= 30:
                b = 30
            days = (settle.year - prev.year) * 360 \
                + (settle.month - prev.month) * 30 + (b - a)
            return days / (360 / period)
        if basis in (5, 6):
            a, b = min(prev.day, 30), min(settle.day, 30)
            days = (settle.year - prev.year) * 360 \
                + (settle.month - prev.month) * 30 + (b - a)
            return days / (360 / period)
        if basis == 2:
            return (settle - prev).days * period / 360
        return (settle - prev).days * period / 365  # basis 3

    def bond_clean(name, yld, coupon, settle, maturity, period,
                   basis, eom, face, freq, disc_basis):
        if yld <= -freq:
            err(name, "Yield بزرگ‌تر از "
                "-CompoundingFrequency است")
        prev, future = coupon_schedule(settle, maturity,
                                       period, eom)
        nxt = future[0]
        frac = accrfrac_one(settle, prev, nxt, period, basis)
        w = 1 - accrfrac_one(settle, prev, nxt, period,
                             disc_basis)
        c = face * coupon / period
        base = 1 + yld / freq
        dirty = sum((c + (face if k == len(future) - 1 else 0))
                    / base ** ((freq / period) * (k + w))
                    for k in range(len(future)))
        accrued = c * frac
        return dirty - accrued, accrued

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
            if i < len(a) and text_of(a[i]) is None \
                    and _mr._text_items(a[i]) is None:
                # [] is the documented default placeholder
                try:
                    empty = np.asarray(
                        H["as_array"](a[i])).size == 0
                except Exception:
                    empty = False
                if not empty:
                    positional[key] = a[i]
                i += 1
            else:
                break
        opts = name_value(name, list(a[i:]), _BOND_OPTS)
        for key in ("IssueDate", "FirstCouponDate",
                    "LastCouponDate", "StartDate"):
            if key in opts:
                err(name, f"گزینهٔ '{key}' پشتیبانی نمی‌شود؛ "
                    "تاریخ‌های کوپن از Maturity ساخته می‌شوند")
        if "LastCouponInterest" in opts:
            v = opts.pop("LastCouponInterest")
            if not (isinstance(v, str)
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
        raw = {first: a[0], "CouponRate": a[1]}
        for key, dflt in defaults.items():
            v = opts.get(key, np.array([[float(dflt)]]))
            try:
                if np.asarray(H["as_array"](v)).size == 0:
                    v = np.array([[float(dflt)]])
            except Exception:
                pass
            raw[key] = v
        cols = {}
        n = 1
        for key, v in raw.items():
            arr = num_array(name, v, key)
            if min(arr.shape) != 1:
                err(name, f"{key} اسکالر یا بردار است")
            cols[key] = arr.ravel()
            n = max(n, arr.size)
        dates = {}
        for key, v in (("Settle", a[2]), ("Maturity", a[3])):
            arr = date_array(name, v, key)
            if min(arr.shape) != 1:
                err(name, f"{key} اسکالر یا بردار است")
            dates[key] = arr.ravel()
            n = max(n, arr.size)
        for key in list(cols) + list(dates):
            src = cols.get(key, dates.get(key))
            if src.size not in (1, n):
                err(name, f"{key} اسکالر یا بردار {n}تایی است "
                    "(یک مقدار برای هر اوراق)")
        rows = []
        for j in range(n):
            def pick(key):
                src = cols.get(key, dates.get(key))
                return src[0] if src.size == 1 else src[j]
            period_v = float(pick("Period"))
            if period_v != int(period_v) or int(period_v) \
                    not in (1, 2, 3, 4, 6, 12):
                err(name, "Period یکی از 1، 2، 3، 4، 6، 12 "
                    "است (0 کوپن‌صفر پشتیبانی نمی‌شود)")
            freq_v = float(pick("CompoundingFrequency"))
            if freq_v != int(freq_v) or int(freq_v) \
                    not in (1, 2, 3, 4, 6, 12):
                err(name, "CompoundingFrequency یکی از 1، 2، "
                    "3، 4، 6، 12 است")
            eom_v = float(pick("EndMonthRule"))
            if eom_v not in (0.0, 1.0):
                err(name, "EndMonthRule صفر یا یک است")
            face = float(pick("Face"))
            if face == 0:
                err(name, "Face صفر نیست")
            settle, maturity = pick("Settle"), pick("Maturity")
            if settle >= maturity:
                err(name, "Settle پیش از Maturity است")
            rows.append({
                "first": float(pick(first)),
                "coupon": float(pick("CouponRate")),
                "settle": settle, "maturity": maturity,
                "period": int(period_v),
                "basis": check_basis(name, float(pick("Basis"))),
                "eom": int(eom_v), "face": face,
                "freq": int(freq_v),
                "disc_basis": check_basis(
                    name, float(pick("DiscountBasis"))),
            })
        return rows

    def bndprice(it, a):
        name = "bndprice"
        rows = bond_rows(name, a, "Yield")
        prices, accrued = [], []
        for r in rows:
            p, acc = bond_clean(
                name, r["first"], r["coupon"], r["settle"],
                r["maturity"], r["period"], r["basis"],
                r["eom"], r["face"], r["freq"], r["disc_basis"])
            prices.append([p])
            accrued.append([acc])
        return multi_out(it, [np.array(prices, dtype=float),
                              np.array(accrued, dtype=float)])

    def bndyield(it, a):
        name = "bndyield"
        rows = bond_rows(name, a, "Price")
        out = []
        for r in rows:
            def f(y):
                return bond_clean(
                    name, y, r["coupon"], r["settle"],
                    r["maturity"], r["period"], r["basis"],
                    r["eom"], r["face"], r["freq"],
                    r["disc_basis"])[0] - r["first"]
            freq = r["freq"]
            grid = sorted(set(g for g in (
                -freq + 1e-9, -0.99 * freq, -0.9 * freq,
                -0.5 * freq, -0.1, 0.0, 0.01, 0.05, 0.1, 0.25,
                0.5, 1.0, 2.0, 5.0, 10.0, 100.0) if g > -freq))
            root = None
            prev_y, prev_f = grid[0], f(grid[0])
            if prev_f == 0:
                root = prev_y
            for y in grid[1:]:
                fy = f(y)
                if fy == 0:
                    root = y
                    break
                if prev_f * fy < 0:
                    lo, hi, flo = prev_y, y, prev_f
                    for _ in range(200):
                        mid = 0.5 * (lo + hi)
                        fm = f(mid)
                        if flo * fm <= 0:
                            hi = mid
                        else:
                            lo, flo = mid, fm
                    root = 0.5 * (lo + hi)
                    break
                prev_y, prev_f = y, fy
            if root is None:
                err(name, "بازدهی برای این قیمت یافت نشد")
            out.append([root])
        return np.array(out, dtype=float)

    # ---------------------- D4 Basis 6 discount/cash-flow family
    def yf30e(d1, d2):
        a, b = min(d1.day, 30), min(d2.day, 30)
        return ((d2.year - d1.year) * 360
                + (d2.month - d1.month) * 30 + (b - a)) / 360.0

    def disc6(name, a, last, is_rate):
        if len(a) != 5:
            return ORIG[name](None, a)
        n = 1
        for v in a[:4]:
            items = _mr._text_items(v)
            if items is not None:
                n = max(n, items[0][0] * items[0][1])
            elif type(v).__name__ == "DateTimeArray":
                n = max(n, np.asarray(v.data).size)
            else:
                arr = num_array(name, v, "ورودی")
                n = max(n, arr.size)
        settle = date_array(name, a[0], "Settle").ravel()
        maturity = date_array(name, a[1], "Maturity").ravel()
        face = num_array(name, a[2], "Face").ravel()
        val = num_array(name, a[3], last).ravel()
        for key, src in (("Settle", settle),
                         ("Maturity", maturity),
                         ("Face", face), (last, val)):
            if src.size not in (1, n):
                err(name, f"{key} اسکالر یا بردار {n}تایی است")
        out = []
        for j in range(n):
            s = settle[0] if settle.size == 1 else settle[j]
            m = maturity[0] if maturity.size == 1 \
                else maturity[j]
            f = float(face[0] if face.size == 1 else face[j])
            v = float(val[0] if val.size == 1 else val[j])
            if m <= s:
                err(name, "Maturity پس از Settle است")
            t = yf30e(s, m)
            if is_rate:
                if f == 0:
                    err(name, "Face صفر نیست")
                out.append([((f - v) / f) / t])
            else:
                out.append([f * (1 - v * t)])
        return np.array(out, dtype=float)

    def basis_is_6(a):
        if len(a) != 5:
            return False
        try:
            arr = np.asarray(H["as_array"](a[4]), dtype=float)
        except Exception:
            return False
        return arr.size == 1 and float(arr.ravel()[0]) == 6.0

    def discrate(it, a):
        if basis_is_6(a):
            return disc6("discrate", a, "Price", True)
        return ORIG["discrate"](it, a)

    def prdisc(it, a):
        if basis_is_6(a):
            return disc6("prdisc", a, "DiscRate", False)
        return ORIG["prdisc"](it, a)

    def cf_basis_is_6(a):
        for i in range(4, len(a) - 1, 2):
            key = text_of(a[i])
            if key is not None and key.strip().lower() == "basis":
                try:
                    arr = np.asarray(H["as_array"](a[i + 1]),
                                     dtype=float)
                except Exception:
                    return False
                return arr.size == 1 \
                    and float(arr.ravel()[0]) == 6.0
        return False

    def cf6(name, a, middle, is_price):
        if len(a) < 4:
            err(name, "چهار ورودی می‌خواهد: "
                f"{name}(CFlowAmounts,CFlowDates,{middle},Settle)")
        try:
            amt = np.asarray(H["as_array"](a[0]), dtype=float)
        except Exception:
            err(name, "CFlowAmounts ماتریس مبلغ‌هاست "
                "(NaN خانهٔ خالی)")
        if amt.ndim != 2 or amt.size == 0 \
                or np.any(np.isinf(amt)):
            err(name, "CFlowAmounts ماتریس مبلغ‌هاست "
                "(NaN خانهٔ خالی)")
        if _mr._text_items(a[1]) is not None:
            dates = date_array(name, a[1], "CFlowDates")
            if dates.shape != amt.shape:
                err(name, "اندازهٔ CFlowDates با CFlowAmounts "
                    "نمی‌خواند")
        else:
            # numeric/datetime matrix, NaN = empty cell
            if type(a[1]).__name__ == "DateTimeArray":
                raw = np.asarray(a[1].data, dtype=float)
            else:
                try:
                    raw = np.asarray(H["as_array"](a[1]),
                                     dtype=float)
                except Exception:
                    err(name, "CFlowDates ماتریس تاریخ‌هاست "
                        "(NaN خانهٔ خالی)")
            if raw.shape != amt.shape:
                err(name, "اندازهٔ CFlowDates با CFlowAmounts "
                    "نمی‌خواند")
            dates = np.empty(raw.shape, dtype=object)
            for idx, x in np.ndenumerate(raw):
                dates[idx] = None if math.isnan(x) else \
                    datetime.date.fromordinal(int(x) - 366)
        n = amt.shape[0]
        mid = num_array(name, a[2], middle).ravel()
        settle = date_array(name, a[3], "Settle").ravel()
        if mid.size not in (1, n) or settle.size not in (1, n):
            err(name, f"{middle} و Settle اسکالر یا بردار "
                f"{n}تایی‌اند")
        opts = name_value(name, list(a[4:]),
                          ["Basis", "CompoundingFrequency"])
        freq = 2
        if "CompoundingFrequency" in opts:
            fv = num_array(name, opts["CompoundingFrequency"],
                           "CompoundingFrequency")
            if fv.size != 1 or float(fv.ravel()[0]) \
                    not in (1, 2, 3, 4, 6, 12, 365):
                err(name, "CompoundingFrequency یکی از 1، 2، "
                    "3، 4، 6، 12، 365 است")
            freq = int(float(fv.ravel()[0]))
        rows = []
        for i in range(n):
            s = settle[0] if settle.size == 1 else settle[i]
            flows = []
            for cf, d in zip(amt[i], dates[i]):
                if math.isnan(cf) or d is None:
                    continue
                if d < s:
                    err(name, f"تاریخ جریان نقدی سطر {i + 1} "
                        "پیش از Settle است")
                flows.append((float(cf), yf30e(s, d)))
            if not flows:
                err(name, f"سطر {i + 1} هیچ جریان نقدی ندارد")
            rows.append(flows)

        def price_of(flows, y):
            return sum(cf / (1 + y / freq) ** (freq * t)
                       for cf, t in flows)

        out = []
        for i, flows in enumerate(rows):
            v = float(mid[0] if mid.size == 1 else mid[i])
            if is_price:
                if v <= -freq:
                    err(name, "Yield بزرگ‌تر از "
                        "-CompoundingFrequency است")
                out.append([price_of(flows, v)])
            else:
                def f(y):
                    return price_of(flows, y) - v
                grid = sorted(set(g for g in (
                    -freq + 1e-9, -0.99 * freq, -0.9 * freq,
                    -0.5 * freq, -0.1, 0.0, 0.01, 0.05, 0.1,
                    0.25, 0.5, 1.0, 2.0, 5.0, 10.0, 100.0)
                    if g > -freq))
                root = None
                prev_y, prev_f = grid[0], f(grid[0])
                if prev_f == 0:
                    root = prev_y
                for y in grid[1:]:
                    fy = f(y)
                    if fy == 0:
                        root = y
                        break
                    if prev_f * fy < 0:
                        lo, hi, flo = prev_y, y, prev_f
                        for _ in range(200):
                            mid_y = 0.5 * (lo + hi)
                            fm = f(mid_y)
                            if flo * fm <= 0:
                                hi = mid_y
                            else:
                                lo, flo = mid_y, fm
                        root = 0.5 * (lo + hi)
                        break
                    prev_y, prev_f = y, fy
                if root is None:
                    err(name, "بازدهی برای این قیمت یافت نشد")
                out.append([root])
        return np.array(out, dtype=float)

    def cfprice(it, a):
        if cf_basis_is_6(a):
            return cf6("cfprice", a, "Yield", True)
        return ORIG["cfprice"](it, a)

    def cfyield(it, a):
        if cf_basis_is_6(a):
            return cf6("cfyield", a, "Price", False)
        return ORIG["cfyield"](it, a)

    def entry(name, fn, help_text, arity=None):
        return (fn, help_text,
                arity if arity is not None
                else ARITY.get(name, (-1, 1)),
                CATEGORY.get(name, "اقتصاد مهندسی و مالی"))

    return {
        "yearfrac": entry(
            "yearfrac", yearfrac,
            "YearFraction = yearfrac(StartDate,EndDate,Basis)\n"
            "کسر سال میان دو تاریخ با مبنای روزشمار Basis: "
            "0 واقعی/واقعی (پیش‌فرض؛ روزهای واقعی تقسیم بر "
            "روزهای سال پس از StartDate)، 1 روش 30/360 SIA، "
            "2 واقعی/360، 3 واقعی/365، 4 روش 30/360 BMA، "
            "5 روش 30/360 ISDA و 6 روش 30/360 اروپایی. "
            "تاریخ‌ها و Basis ماتریس هم‌ابعاد یا اسکالر "
            "پخش‌شونده‌اند؛ Basis هفت تا سیزده خطای نام‌دار "
            "است.\n"
            "مثال: f = yearfrac('14-Mar-2003', '14-Sep-2003', 0)",
            arity=(-1, 1)),
        "bndprice": entry(
            "bndprice", bndprice,
            "[Price,AccruedInt] = bndprice(Yield,CouponRate,"
            "Settle,Maturity,'Period',2,'Basis',0)\n"
            "قیمت پاک و بهرهٔ انباشتهٔ اوراق به ازای Face "
            "(پیش‌فرض 100): بهرهٔ انباشته با Basis داده‌شده و "
            "تنزیل با DiscountBasis (پیش‌فرض 0 واقعی/واقعی "
            "برای مبناهای SIA) است. Yield و CouponRate و "
            "Settle و Maturity و Period و Basis اسکالر یا "
            "بردار هم‌شمار اوراق‌اند و خروجی ستونی است؛ "
            "صورت جایگاهی Period و Basis و EndMonthRule نیز "
            "پذیرفته است.\n"
            "مثال: [p,a] = bndprice([0.04;0.05;0.06], 0.05, "
            "'20-Jan-1997', '15-Jun-2002', 2, 0)",
            arity=(-1, 2)),
        "bndyield": entry(
            "bndyield", bndyield,
            "Yield = bndyield(Price,CouponRate,Settle,"
            "Maturity,'Period',2,'Basis',0)\n"
            "بازده تا سررسید اوراق از قیمت پاک؛ وارونهٔ "
            "bndprice با همان Basis و DiscountBasis و "
            "CompoundingFrequency. Price و CouponRate و "
            "Settle و Maturity و Period و Basis اسکالر یا "
            "بردار هم‌شمار اوراق‌اند.\n"
            "مثال: y = bndyield([95;100;105], 0.05, "
            "'20-Jan-1997', '15-Jun-2002', 2, 0)",
            arity=(-1, 1)),
        "discrate": entry(
            "discrate", discrate,
            HELP.get("discrate", "discrate")
            + "\nBasis شش (30/360 اروپایی) نیز پذیرفته است."),
        "prdisc": entry(
            "prdisc", prdisc,
            HELP.get("prdisc", "prdisc")
            + "\nBasis شش (30/360 اروپایی) نیز پذیرفته است."),
        "cfprice": entry(
            "cfprice", cfprice,
            HELP.get("cfprice", "cfprice")
            + "\nBasis شش (30/360 اروپایی) نیز پذیرفته است."),
        "cfyield": entry(
            "cfyield", cfyield,
            HELP.get("cfyield", "cfyield")
            + "\nBasis شش (30/360 اروپایی) نیز پذیرفته است."),
    }
