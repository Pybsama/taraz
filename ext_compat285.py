"""Plan-2 step 285 (Lane 1, coordinator): closes fuzz282 D1-D12.

Witness: fuzz282_scratch.py, seeds 282282/2718/42, 15,568
mismatches / 19,550 elements before this module; catalogue in
fuzz282-fa.md.  All twelve classes are the documented MathWorks
Cash Flows contract (R2026b) replacing Taraz's loan-oriented or
partial forms:

D1 annuterm savings sign convention; D2 annurate overflow at
large n (bisection on log(1+r), no (1+r)**n blow-up); D3
amortize Principal/Interest/Balance are 1-by-NumPeriods rows;
D4 depfixdb(Cost,Salvage,Life,Period,Month) row schedule; D5
depgendb(Cost,Salvage,Life,Factor) 1-by-Life row; D6 depsoyd
row; D7 irr minimum strictly positive root, else maximum
nonpositive, else NaN; D8 irr [Return,AllRates] and matrix
columns; D9 mirr clamps nonpositive to 0 and takes matrix
columns; D10 pvvar/fvvar CFDates third input and matrix with
per-column Rate; D11 xirr Basis actual/actual default with
Guess/MaxIterations/Basis and NaN when unsolvable; D12 invalid
inputs (Due outside {0,1}, noninteger NumPeriods/compounding,
Rate <= -1) are clean EvalErrors, never raw Python leaks.

Labelled extensions kept: irr(CashFlow,Guess) still picks the
root nearest Guess (MathWorks has no Guess); xirr dates that
are not plausible datenums (< 367) are read as day offsets at
actual/365 (phase-243 pins); mirr with no negative flow still
errors.  Exact annuity forms delegate to the captured
originals after validation.
"""
import datetime
import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    multi_out = H["multi_out"]
    text_of = H["text_of"]
    import mr as _mr
    ORIG = dict(_mr.BUILTINS)
    HELP = dict(_mr.BUILTIN_HELP)
    CATEGORY = {}
    for title, names in _mr._HELP_CATEGORIES:
        for name in names:
            CATEGORY[name] = title
    cat = CATEGORY.get("irr", "اقتصاد مهندسی و مالی")

    def err(msg):
        raise EvalError(msg)

    def numeric(v):
        if text_of(v) is not None:
            return None
        try:
            a = np.asarray(H["as_array"](v))
        except Exception:
            return None
        if a.dtype == object or np.iscomplexobj(a):
            return None
        try:
            return a.astype(float)
        except (TypeError, ValueError):
            return None

    def scalar(name, what, v, finite=True):
        a = numeric(v)
        if a is None or a.size != 1:
            err(f"{name}: {what} عدد اسکالر است")
        x = float(a.ravel()[0])
        if finite and not math.isfinite(x):
            err(f"{name}: {what} عدد اسکالر متناهی است")
        return x

    def integer(name, what, v, lo=None, hi=None):
        x = scalar(name, what, v)
        if x != int(x) or (lo is not None and x < lo) \
                or (hi is not None and x > hi):
            err(f"{name}: {what} عدد صحیح است")
        return int(x)

    def due_of(name, a, idx):
        if len(a) <= idx:
            return 0
        d = scalar(name, "Due", a[idx])
        if d not in (0.0, 1.0):
            err(f"{name}: Due فقط 0 یا 1 است")
        return int(d)

    def out(x):
        return np.array([[float(x)]])

    def ann(r, n):
        return float(n) if r == 0 else (1 - (1 + r) ** -n) / r

    def payper_ref(r, n, pv, fv, due):
        return (pv - fv * (1 + r) ** -n) / (ann(r, n) * (1 + r * due))

    # ------------------------------------------------ D12 validation
    def annuity_guard(name, a, n_idx=1, due_idx=4):
        """Validate Rate/NumPeriods/Due, then delegate exact form."""
        if len(a) >= 1:
            r = scalar(name, "Rate", a[0])
            if r <= -1:
                err(f"{name}: Rate از ‎-1‎ بزرگ‌تر است")
        if len(a) > n_idx:
            integer(name, "NumPeriods", a[n_idx], lo=0)
        due_of(name, a, due_idx)

    def pvfix(it, a):
        annuity_guard("pvfix", a)
        return ORIG["pvfix"](it, list(a))

    def fvfix(it, a):
        annuity_guard("fvfix", a)
        return ORIG["fvfix"](it, list(a))

    def payper(it, a):
        annuity_guard("payper", a)
        return ORIG["payper"](it, list(a))

    def effrr(it, a):
        if len(a) >= 2:
            integer("effrr", "NumPeriods", a[1], lo=1)
        return ORIG["effrr"](it, list(a))

    def nomrr(it, a):
        if len(a) >= 2:
            integer("nomrr", "NumPeriods", a[1], lo=1)
        return ORIG["nomrr"](it, list(a))

    # ------------------------------------------------ D1 annuterm
    def annuterm(it, a):
        if not 3 <= len(a) <= 5:
            err("annuterm سه تا پنج ورودی می‌خواهد: "
                "NumPeriods = annuterm(Rate,Payment,PresentValue,"
                "FutureValue,Due)")
        r = scalar("annuterm", "Rate", a[0])
        if r <= -1:
            err("annuterm: Rate از ‎-1‎ بزرگ‌تر است")
        pmt = scalar("annuterm", "Payment", a[1])
        pv = scalar("annuterm", "PresentValue", a[2])
        fv = scalar("annuterm", "FutureValue", a[3]) \
            if len(a) > 3 else 0.0
        due = due_of("annuterm", a, 4)
        if pmt == 0:
            return out(float("nan"))
        if r == 0:
            return out((fv - pv) / pmt)
        aa = pmt * (1 + r * due)
        num, den = fv * r + aa, pv * r + aa
        if den == 0 or num / den <= 0:
            return out(float("nan"))
        return out(math.log(num / den) / math.log(1 + r))

    # ------------------------------------------------ D2 annurate
    def annurate(it, a):
        if not 3 <= len(a) <= 5:
            err("annurate سه تا پنج ورودی می‌خواهد: "
                "Rate = annurate(NumPeriods,Payment,PresentValue,"
                "FutureValue,Due)")
        n = integer("annurate", "NumPeriods", a[0], lo=1)
        pmt = scalar("annurate", "Payment", a[1])
        pv = scalar("annurate", "PresentValue", a[2])
        fv = scalar("annurate", "FutureValue", a[3]) \
            if len(a) > 3 else 0.0
        due = due_of("annurate", a, 4)

        def f(r):
            try:
                return payper_ref(r, n, pv, fv, due) - pmt
            except (OverflowError, ZeroDivisionError):
                return float("inf") if r > 0 else float("-inf")

        # scan log(1+r) so large n never overflows the bracket
        grid = [math.expm1(t) for t in
                np.linspace(math.log(1e-6), math.log(101.0), 400)]
        prev_r, prev_f = grid[0], f(grid[0])
        if prev_f == 0:
            return out(prev_r)
        for r in grid[1:]:
            fr = f(r)
            if fr == 0:
                return out(r)
            if math.isfinite(fr) and math.isfinite(prev_f) \
                    and (fr < 0) != (prev_f < 0):
                lo, hi, flo = prev_r, r, prev_f
                for _ in range(200):
                    mid = 0.5 * (lo + hi)
                    fm = f(mid)
                    if fm == 0 or hi - lo < 1e-15:
                        lo = hi = mid
                        break
                    if (fm < 0) == (flo < 0):
                        lo, flo = mid, fm
                    else:
                        hi = mid
                return out(0.5 * (lo + hi))
            prev_r, prev_f = r, fr
        return out(float("nan"))

    # ------------------------------------------------ D3 amortize
    def amortize(it, a):
        if not 3 <= len(a) <= 5:
            err("amortize سه تا پنج ورودی می‌خواهد: "
                "[Principal,Interest,Balance,Payment] = "
                "amortize(Rate,NumPeriods,PresentValue,"
                "FutureValue,Due)")
        r = scalar("amortize", "Rate", a[0])
        if r <= -1:
            err("amortize: Rate از ‎-1‎ بزرگ‌تر است")
        n = integer("amortize", "NumPeriods", a[1], lo=1)
        pv = scalar("amortize", "PresentValue", a[2])
        fv = scalar("amortize", "FutureValue", a[3]) \
            if len(a) > 3 else 0.0
        due = due_of("amortize", a, 4)
        pay = payper_ref(r, n, pv, fv, due)
        bal, prin, intr, bals = pv, [], [], []
        for k in range(n):
            it_k = 0.0 if (due and k == 0) else bal * r
            pr = pay - it_k
            bal -= pr
            prin.append(pr)
            intr.append(it_k)
            bals.append(bal)
        return multi_out(it, [np.array([prin]), np.array([intr]),
                              np.array([bals]), out(pay)])

    # ------------------------------------------------ D4-D6 depreciation
    def depfixdb(it, a):
        if not 3 <= len(a) <= 5:
            err("depfixdb سه تا پنج ورودی می‌خواهد: "
                "Depreciation = depfixdb(Cost,Salvage,Life,"
                "Period,Month)")
        cost = scalar("depfixdb", "Cost", a[0])
        salv = scalar("depfixdb", "Salvage", a[1])
        life = integer("depfixdb", "Life", a[2], lo=1)
        period = integer("depfixdb", "Period", a[3], lo=1) \
            if len(a) > 3 else life
        month = integer("depfixdb", "Month", a[4], lo=1, hi=12) \
            if len(a) > 4 else 12
        rate = 1 - (salv / cost) ** (1 / life) if cost > 0 else 0.0
        rows, accum = [], 0.0
        for k in range(period):
            if k == 0:
                d = cost * rate * month / 12
            elif k == life and month < 12:
                d = (cost - accum) * rate * (12 - month) / 12
            else:
                d = (cost - accum) * rate
            rows.append(d)
            accum += d
        return np.array([rows])

    def depgendb(it, a):
        if not 3 <= len(a) <= 4:
            err("depgendb سه یا چهار ورودی می‌خواهد: "
                "Depreciation = depgendb(Cost,Salvage,Life,Factor)")
        cost = scalar("depgendb", "Cost", a[0])
        salv = scalar("depgendb", "Salvage", a[1])
        life = integer("depgendb", "Life", a[2], lo=1)
        factor = scalar("depgendb", "Factor", a[3]) \
            if len(a) > 3 else 2.0
        rows, book = [], cost
        for k in range(life):
            d = book - salv if k == life - 1 \
                else min(book * factor / life, book - salv)
            rows.append(d)
            book -= d
        return np.array([rows])

    def depsoyd(it, a):
        if len(a) != 3:
            err("depsoyd سه ورودی می‌خواهد: "
                "Depreciation = depsoyd(Cost,Salvage,Life)")
        cost = scalar("depsoyd", "Cost", a[0])
        salv = scalar("depsoyd", "Salvage", a[1])
        life = integer("depsoyd", "Life", a[2], lo=1)
        syd = life * (life + 1) / 2
        return np.array([[(cost - salv) * (life - k) / syd
                           for k in range(life)]])

    # ------------------------------------------------ D7/D8 irr, D9 mirr
    def cf_columns(name, v):
        a = numeric(v)
        if a is None or a.ndim != 2 or a.size == 0:
            err(f"{name}: CashFlow ماتریس عددی است")
        if min(a.shape) == 1:
            return [a.ravel(order="F")]
        return [a[:, j] for j in range(a.shape[1])]

    def irr_roots(cf):
        cf = np.asarray(cf, float)
        while len(cf) > 1 and cf[-1] == 0:
            cf = cf[:-1]
        if len(cf) < 2 or not np.all(np.isfinite(cf)):
            return []
        roots = []
        for z in np.roots(cf[::-1]):
            if abs(z.imag) < 1e-8 and z.real > 0:
                roots.append(1 / z.real - 1)
        roots.sort()
        dedup = []
        for r in roots:
            if not dedup or abs(r - dedup[-1]) > 1e-9:
                dedup.append(r)
        return dedup

    def irr_pick(cf, guess=None):
        rs = irr_roots(cf)
        if not rs:
            return float("nan"), rs
        if guess is not None:
            return min(rs, key=lambda r: abs(r - guess)), rs
        pos = [r for r in rs if r > 1e-12]
        if pos:
            return min(pos), rs
        return max(rs), rs

    def irr(it, a):
        if not 1 <= len(a) <= 2:
            err("irr یک یا دو ورودی می‌خواهد: "
                "[Return,AllRates] = irr(CashFlow)")
        guess = scalar("irr", "Guess", a[1]) if len(a) > 1 else None
        cols = cf_columns("irr", a[0])
        picks = [irr_pick(c, guess) for c in cols]
        ret = np.array([[p[0] for p in picks]])
        if len(cols) == 1:
            allr = np.array([[r] for r in picks[0][1]]) \
                if picks[0][1] else np.empty((0, 1))
        else:
            allr = ret.copy()
        return multi_out(it, [ret, allr])

    def mirr_one(cf, fin, rein, matrix=False):
        cf = np.asarray(cf, float)
        k = len(cf)
        if k < 2 or not np.any(cf < 0):
            if matrix:
                return float("nan")
            err("mirr: جریان نقدی دست‌کم یک مقدار منفی می‌خواهد")
        t = np.arange(k)
        pos, neg = cf > 0, cf < 0
        fvv = float(np.sum(cf[pos] * (1 + rein) ** (k - 1 - t[pos])))
        pvv = float(np.sum(cf[neg] / (1 + fin) ** t[neg]))
        if fvv <= 0 or pvv == 0:
            return 0.0
        return max(0.0, (fvv / abs(pvv)) ** (1 / (k - 1)) - 1)

    def mirr(it, a):
        if len(a) != 3:
            err("mirr سه ورودی می‌خواهد: "
                "Return = mirr(CashFlow,FinanceRate,ReinvestRate)")
        fin = scalar("mirr", "FinanceRate", a[1])
        rein = scalar("mirr", "ReinvestRate", a[2])
        cols = cf_columns("mirr", a[0])
        return np.array([[mirr_one(c, fin, rein,
                                   matrix=len(cols) > 1)
                      for c in cols]])

    # ------------------------------------------------ dates / yearfrac
    def date_of(datenum):
        return datetime.date.fromordinal(int(round(datenum)) - 366)

    def yearfrac(d1, d2, basis):
        if basis == 0:
            if d2 < d1:
                return -yearfrac(d2, d1, 0)
            total, cur = 0.0, d1
            while cur < d2:
                nxt = datetime.date(cur.year + 1, 1, 1)
                seg = min(nxt, d2)
                diy = 366 if (cur.year % 4 == 0 and
                              (cur.year % 100 != 0
                               or cur.year % 400 == 0)) else 365
                total += (seg - cur).days / diy
                cur = seg
            return total
        days = (d2 - d1).days
        if basis == 2:
            return days / 360
        if basis == 3:
            return days / 365
        y1, m1, dd1 = d1.year, d1.month, d1.day
        y2, m2, dd2 = d2.year, d2.month, d2.day
        if basis in (5, 6):
            dd1, dd2 = min(dd1, 30), min(dd2, 30)
        else:
            if dd1 == 31:
                dd1 = 30
            if dd2 == 31 and dd1 >= 30:
                dd2 = 30
        return ((y2 - y1) * 360 + (m2 - m1) * 30 + (dd2 - dd1)) / 360

    def cfdates(name, v, k):
        a = numeric(v)
        if a is None or a.size != k:
            err(f"{name}: CFDates هم‌طول CashFlow است")
        return [date_of(x) for x in a.ravel(order="F")]

    # ------------------------------------------------ D10 pvvar/fvvar
    def pvfv_var(name, a, future):
        if not 2 <= len(a) <= 3:
            err(f"{name} دو یا سه ورودی می‌خواهد: "
                f"{name}(CashFlow,Rate,CFDates)")
        cols = cf_columns(name, a[0])
        rates = numeric(a[1])
        if rates is None or rates.size not in (1, len(cols)):
            err(f"{name}: Rate اسکالر یا بردار هم‌شمار ستون‌هاست")
        rates = [float(rates.ravel()[0])] * len(cols) \
            if rates.size == 1 else \
            [float(x) for x in rates.ravel(order="F")]
        vals = []
        for cf, r in zip(cols, rates):
            if r <= -1:
                err(f"{name}: Rate از ‎-1‎ بزرگ‌تر است")
            if len(a) == 3:
                ds = cfdates(name, a[2], len(cf))
                if future:
                    yrs = np.array([yearfrac(d, ds[-1], 0)
                                    for d in ds])
                    vals.append(float(np.sum(cf * (1 + r) ** yrs)))
                else:
                    yrs = np.array([yearfrac(ds[0], d, 0)
                                    for d in ds])
                    vals.append(float(np.sum(cf / (1 + r) ** yrs)))
            elif future:
                t = np.arange(len(cf))
                vals.append(float(np.sum(
                    cf * (1 + r) ** (len(cf) - 1 - t))))
            else:
                t = np.arange(len(cf))
                vals.append(float(np.sum(cf / (1 + r) ** t)))
        return np.array([vals])

    def pvvar(it, a):
        return pvfv_var("pvvar", a, False)

    def fvvar(it, a):
        return pvfv_var("fvvar", a, True)

    # ------------------------------------------------ D11 xirr
    def xirr(it, a):
        if not 2 <= len(a) <= 5:
            err("xirr دو تا پنج ورودی می‌خواهد: "
                "Return = xirr(CashFlow,CFDates,Guess,"
                "MaxIterations,Basis)")
        cols = cf_columns("xirr", a[0])
        if len(cols) != 1:
            err("xirr: CashFlow بردار است")
        cf = cols[0]
        guess = scalar("xirr", "Guess", a[2]) if len(a) > 2 else 0.1
        if len(a) > 3:
            integer("xirr", "MaxIterations", a[3], lo=1)
        basis = integer("xirr", "Basis", a[4], lo=0, hi=6) \
            if len(a) > 4 else 0
        if not (np.any(cf > 0) and np.any(cf < 0)):
            return out(float("nan"))
        dn = numeric(a[1])
        if dn is None or dn.size != len(cf):
            err("xirr: CFDates هم‌طول CashFlow است")
        dn = dn.ravel(order="F")
        if np.any(np.diff(dn) < 0):
            err("xirr: CFDates باید صعودی باشد")
        if float(np.min(dn)) < 367:
            # labelled extension: day offsets, actual/365
            yrs = (dn - dn[0]) / 365.0
        else:
            ds = [date_of(x) for x in dn]
            yrs = np.array([yearfrac(ds[0], d, basis) for d in ds])

        def npv(r):
            return float(np.sum(cf / (1 + r) ** yrs))

        grid = [math.expm1(t) for t in
                np.linspace(math.log(1e-6), math.log(1e7 + 1), 900)]
        brackets = []
        prev_r, prev_f = grid[0], npv(grid[0])
        for r in grid[1:]:
            fr = npv(r)
            if fr == 0:
                return out(r)
            if math.isfinite(fr) and math.isfinite(prev_f) \
                    and (fr < 0) != (prev_f < 0):
                brackets.append((prev_r, r, prev_f))
            prev_r, prev_f = r, fr
        if not brackets:
            return out(float("nan"))
        lo, hi, flo = min(brackets,
                          key=lambda b: abs(0.5 * (b[0] + b[1])
                                            - guess))
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            fm = npv(mid)
            if fm == 0 or hi - lo < 1e-14:
                lo = hi = mid
                break
            if (fm < 0) == (flo < 0):
                lo, flo = mid, fm
            else:
                hi = mid
        return out(0.5 * (lo + hi))

    entries = {
        "annuterm": (annuterm, (-1, 1)),
        "annurate": (annurate, (-1, 1)),
        "amortize": (amortize, (-1, 4)),
        "depfixdb": (depfixdb, (-1, 1)),
        "depgendb": (depgendb, (-1, 1)),
        "depsoyd": (depsoyd, (-1, 1)),
        "irr": (irr, (-1, 2)),
        "mirr": (mirr, (-1, 1)),
        "pvvar": (pvvar, (-1, 1)),
        "fvvar": (fvvar, (-1, 1)),
        "xirr": (xirr, (-1, 1)),
        "pvfix": (pvfix, (-1, 1)),
        "fvfix": (fvfix, (-1, 1)),
        "payper": (payper, (-1, 1)),
        "effrr": (effrr, (-1, 1)),
        "nomrr": (nomrr, (-1, 1)),
    }
    return {name: (fn, HELP.get(name, name), arity,
                   CATEGORY.get(name, cat))
            for name, (fn, arity) in entries.items()}
