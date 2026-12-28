"""Plan-2 step 282 (Lane 2): financial cash-flow family fuzz.

Witness: fuzz282_scratch.py, seeds 282282/2718/42, 19,550
elementwise cases against independent closed forms, scipy
brentq roots, polynomial irr roots and the MathWorks R2026b
Cash Flows contract.  16,648 mismatches before this module;
the missing documented MathWorks names fixed here are payadv,
payodd, payuni, deprdv, fvdisc and taxedrr (1,080 elements).
pv/fv/pmt/rate/nper/depfix/depdecl/prcpmt/intenv are not
MathWorks names and were not invented.  Everything else is
catalogued in fuzz282-fa.md (annuterm sign convention,
annurate overflow, amortize/depsoyd orientation, depfixdb and
depgendb signatures, irr convention/AllRates/matrix, mirr
nonpositive clamp and matrix, pvvar/fvvar CFDates, xirr basis).

payadv(Rate,NumPeriods,PresentValue,FutureValue,Advance):
Payment = (PV - FV*(1+Rate)^-NumPeriods) /
(Advance + annuity factor over NumPeriods-Advance), matching
the documented example payadv(0.1/12,12,1000,0,3) = 85.9389.
payodd(Rate,NumPeriods,PresentValue,FutureValue,Days): the
payper payment scaled by 1 + Rate*(Days-30)/30 (simple interest
for the odd days beyond a 30-day first period), matching
payodd(0.11/12,24,4000,0,36) = 186.7731.
payuni(CashFlow,Rate): NPV of the stream (first flow at time 0)
times the capital-recovery factor over len(CashFlow)-1
periods, matching payuni([-10000 2000 1500 3000 3800 5000],
0.08) = 429.6296.  deprdv(Cost,Salvage,Accum) =
Cost - Salvage - Accum.  taxedrr(PreTaxReturn,TaxRate) =
PreTaxReturn*(1-TaxRate).  fvdisc(Settle,Maturity,Price,
Discount,Basis) = Price/(1-Discount*yearfrac), Basis 0-6 as
in ext_cf109 (0 actual/actual ISDA, 1/4 30/360 US, 2
actual/360, 3 actual/365, 5/6 30E/360); Basis 7-13 is a named
error, never silently approximated, matching ext_cf109.
"""
import calendar
import datetime
import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    cat = "اقتصاد مهندسی و مالی"

    def err(msg):
        raise EvalError(msg)

    def scalar(name, what, v):
        if H["text_of"](v) is not None:
            err(f"{name}: {what} عدد اسکالر است، نه رشته")
        try:
            a = np.asarray(H["as_array"](v), dtype=float)
        except Exception:
            err(f"{name}: {what} عدد اسکالر است")
        if a.size != 1 or not np.all(np.isfinite(a)):
            err(f"{name}: {what} عدد اسکالر متناهی است")
        return float(a.ravel()[0])

    def integer(name, what, v, lo=None, hi=None):
        x = scalar(name, what, v)
        if x != int(x) or (lo is not None and x < lo) \
                or (hi is not None and x > hi):
            err(f"{name}: {what} عدد صحیح است")
        return int(x)

    def out(x):
        return np.array([[float(x)]])

    def ann(r, n):
        return float(n) if r == 0 else (1 - (1 + r) ** -n) / r

    def payadv(it, a):
        if len(a) != 5:
            err("payadv پنج ورودی می‌خواهد: Payment = "
                "payadv(Rate,NumPeriods,PresentValue,FutureValue,"
                "Advance)")
        r = scalar("payadv", "Rate", a[0])
        if r < 0:
            err("payadv: Rate نامنفی است")
        n = integer("payadv", "NumPeriods", a[1], lo=1)
        pv = scalar("payadv", "PresentValue", a[2])
        fv = scalar("payadv", "FutureValue", a[3])
        adv = integer("payadv", "Advance", a[4], lo=0, hi=n)
        return out((pv - fv * (1 + r) ** -n) / (adv + ann(r, n - adv)))

    def payodd(it, a):
        if len(a) != 5:
            err("payodd پنج ورودی می‌خواهد: Payment = "
                "payodd(Rate,NumPeriods,PresentValue,FutureValue,Days)")
        r = scalar("payodd", "Rate", a[0])
        if r <= -1:
            err("payodd: Rate از ‎-1‎ بزرگ‌تر است")
        n = integer("payodd", "NumPeriods", a[1], lo=1)
        pv = scalar("payodd", "PresentValue", a[2])
        fv = scalar("payodd", "FutureValue", a[3])
        days = integer("payodd", "Days", a[4], lo=0)
        base = (pv - fv * (1 + r) ** -n) / ann(r, n)
        return out(base * (1 + r * (days - 30) / 30))

    def payuni(it, a):
        if len(a) != 2:
            err("payuni دو ورودی می‌خواهد: Series = "
                "payuni(CashFlow,Rate)")
        if H["text_of"](a[0]) is not None:
            err("payuni: CashFlow بردار عددی است، نه رشته")
        try:
            cf = np.asarray(H["as_array"](a[0]), dtype=float)
        except Exception:
            err("payuni: CashFlow بردار عددی است")
        if cf.ndim != 2 or min(cf.shape) != 1 or cf.size < 2 \
                or not np.all(np.isfinite(cf)):
            err("payuni: CashFlow بردار عددی دست‌کم دو عضوی و "
                "متناهی است")
        cf = cf.ravel(order="F")
        r = scalar("payuni", "Rate", a[1])
        if r <= -1:
            err("payuni: Rate از ‎-1‎ بزرگ‌تر است")
        k = len(cf) - 1
        npv = float(np.sum(cf / (1 + r) ** np.arange(k + 1)))
        if r == 0:
            return out(npv / k)
        return out(npv * r * (1 + r) ** k / ((1 + r) ** k - 1))

    def deprdv(it, a):
        if len(a) != 3:
            err("deprdv سه ورودی می‌خواهد: Value = "
                "deprdv(Cost,Salvage,Accum)")
        cost = scalar("deprdv", "Cost", a[0])
        salv = scalar("deprdv", "Salvage", a[1])
        accum = scalar("deprdv", "Accum", a[2])
        return out(cost - salv - accum)

    def taxedrr(it, a):
        if len(a) != 2:
            err("taxedrr دو ورودی می‌خواهد: Return = "
                "taxedrr(PreTaxReturn,TaxRate)")
        pre = scalar("taxedrr", "PreTaxReturn", a[0])
        tax = scalar("taxedrr", "TaxRate", a[1])
        return out(pre * (1 - tax))

    def to_date(name, v):
        if type(v).__name__ == "DateTimeArray":
            da = np.array(v.data, dtype=float)
            if da.size != 1 or not np.all(np.isfinite(da)):
                err(f"{name}: تاریخ datetime اسکالر متناهی است")
            return datetime.date.fromordinal(int(da.ravel()[0]) - 366)
        t = H["text_of"](v)
        if t is not None:
            for fmt in ("%d-%b-%Y", "%d-%B-%Y", "%Y-%m-%d",
                        "%m/%d/%Y", "%d-%b-%y"):
                try:
                    return datetime.datetime.strptime(
                        t.strip(), fmt).date()
                except ValueError:
                    continue
            err(f"{name}: تاریخ خوانده نشد: {t!r}")
        try:
            arr = np.asarray(H["as_array"](v), dtype=float)
        except Exception:
            err(f"{name}: تاریخ datenum یا متن یا datetime است")
        if arr.size != 1 or not np.all(np.isfinite(arr)):
            err(f"{name}: تاریخ datenum اسکالر متناهی است")
        return datetime.date.fromordinal(int(arr.ravel()[0]) - 366)

    def yearfrac(d1, d2, basis):
        if basis == 0:
            if d2 < d1:
                return -yearfrac(d2, d1, basis)
            total, cur = 0.0, d1
            while cur < d2:
                nxt = min(datetime.date(cur.year + 1, 1, 1), d2)
                total += (nxt - cur).days / (
                    366 if calendar.isleap(cur.year) else 365)
                cur = nxt
            return total
        if basis == 2:
            return (d2 - d1).days / 360.0
        if basis == 3:
            return (d2 - d1).days / 365.0
        a, b = d1.day, d2.day
        if basis in (5, 6):
            a, b = min(a, 30), min(b, 30)
        else:
            if a == 31:
                a = 30
            if b == 31 and a >= 30:
                b = 30
        return ((d2.year - d1.year) * 360
                + (d2.month - d1.month) * 30 + (b - a)) / 360.0

    def fvdisc(it, a):
        if len(a) not in (4, 5):
            err("fvdisc چهار یا پنج ورودی می‌خواهد: FutureVal = "
                "fvdisc(Settle,Maturity,Price,Discount,Basis)")
        settle = to_date("fvdisc", a[0])
        maturity = to_date("fvdisc", a[1])
        price = scalar("fvdisc", "Price", a[2])
        disc = scalar("fvdisc", "Discount", a[3])
        basis = integer("fvdisc", "Basis", a[4], lo=0, hi=13) \
            if len(a) == 5 else 0
        if basis > 6:
            err(f"fvdisc: Basis {basis} پشتیبانی نمی‌شود؛ "
                "0 تا 6 پذیرفته است")
        denom = 1 - disc * yearfrac(settle, maturity, basis)
        if denom == 0:
            err("fvdisc: مخرج 1-Discount*کسر سال صفر است")
        return out(price / denom)

    return {
        "payadv": (
            payadv,
            "Payment = payadv(Rate,NumPeriods,PresentValue,"
            "FutureValue,Advance)\n"
            "قسط دوره‌ای با شمار پرداخت‌های پیش‌پرداخت Advance "
            "در آغاز؛ Rate نامنفی و NumPeriods و Advance صحیح‌اند. "
            "پرداخت در آغاز دوره باشد، یک واحد به Advance بیفزایید.\n"
            "مثال: Payment = payadv(0.1/12, 12, 1000, 0, 3)",
            (5, 1), cat),
        "payodd": (
            payodd,
            "Payment = payodd(Rate,NumPeriods,PresentValue,"
            "FutureValue,Days)\n"
            "قسط وام یا سالیانه با دورهٔ نخست نامتعارف؛ Days شمار "
            "روز تا نخستین پرداخت است و بهرهٔ روزهای افزون بر ۳۰ "
            "روز ساده حساب می‌شود.\n"
            "مثال: Payment = payodd(0.11/12, 24, 4000, 0, 36)",
            (5, 1), cat),
        "payuni": (
            payuni,
            "Series = payuni(CashFlow,Rate)\n"
            "ارزش سری یکنواخت معادل جریان نقدی متغیر CashFlow "
            "(نخستین جریان در زمان صفر) با نرخ دوره‌ای Rate.\n"
            "مثال: Series = payuni([-10000 2000 1500 3000 3800 "
            "5000], 0.08)",
            (2, 1), cat),
        "deprdv": (
            deprdv,
            "Value = deprdv(Cost,Salvage,Accum)\n"
            "ارزش استهلاک‌پذیر باقی‌مانده: Cost منهای Salvage "
            "منهای استهلاک انباشتهٔ Accum.\n"
            "مثال: Value = deprdv(13000, 1000, 7200)",
            (3, 1), cat),
        "taxedrr": (
            taxedrr,
            "Return = taxedrr(PreTaxReturn,TaxRate)\n"
            "نرخ بازده پس از مالیات: PreTaxReturn ضربدر "
            "(1-TaxRate).\n"
            "مثال: Return = taxedrr(0.12, 0.30)",
            (2, 1), cat),
        "fvdisc": (
            fvdisc,
            "FutureVal = fvdisc(Settle,Maturity,Price,Discount,"
            "Basis)\n"
            "مبلغ دریافتی در سررسید اوراق تنزیلی: Price تقسیم بر "
            "(1-Discount*کسر سال)؛ Basis پیش‌فرض 0 واقعی/واقعی "
            "است و 0 تا 6 پذیرفته می‌شود. تاریخ‌ها datetime یا "
            "متن یا datenum‌اند.\n"
            "مثال: fvdisc(datetime(2001,2,15), "
            "datetime(2001,5,15), 100, 0.0575, 2)",
            (-1, 1), cat),
    }
