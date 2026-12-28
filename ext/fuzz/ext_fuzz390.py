"""گام ۳۹۰ — نام نبودهٔ خانوادهٔ ریاضی ابتدایی (Lane 2).

شاهد (fuzz390_elementary.py، سه بذر 390390 و 2718 و 42): فازینگ
دیفرانسیلی خانوادهٔ ریاضی ابتدایی در برابر NumPy و غربال مستقل و
قرارداد مستند MathWorks؛ تنها نام مستند غایب spacing بود و
همین‌جا ساخته شد. نقص‌های هستهٔ مانده در fuzz390-fa.md فهرست‌اند
و این ماژول نام موجود را override نمی‌کند.

قرارداد spacing(x): فاصلهٔ شناور از |x| تا عدد شناور بزرگ‌تر
بعدی در قدرمطلق، هم‌اندازه با eps(x) برای x ناصفر؛ spacing(0)
کوچک‌ترین عدد دنرمال double یعنی 5e-324 است. ورودی ماتریس
عددی است و خروجی هم‌شکل آن؛ رشته و آرگومان اضافه خطاست.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]

    def spacing(it, args):
        if len(args) != 1:
            raise EvalError("spacing: spacing(x) یک ورودی می‌خواهد")
        if H["text_of"](args[0]) is not None:
            raise EvalError("spacing: ماتریس عددی می‌خواهد، نه رشته")
        try:
            x = np.asarray(args[0], dtype=float)
        except (TypeError, ValueError):
            raise EvalError("spacing: ماتریس عددی می‌خواهد") from None
        ax = np.abs(x)
        out = np.spacing(ax)
        # np.spacing(0) is already the smallest denormal; keep the
        # explicit guard so the contract does not ride on that.
        out = np.where(ax == 0, np.nextafter(0.0, 1.0), out)
        out = np.where(np.isnan(ax), np.nan, out)
        return out

    S = {}

    def add(name, fn, help_text, arity, cat):
        S[name] = (fn, help_text, arity, cat)

    add("spacing", spacing,
        "y = spacing(x) — فاصلهٔ شناور از |x| تا عدد شناور "
        "بزرگ‌تر بعدی؛ spacing(0) کوچک‌ترین دنرمال است.\n"
        "مثال: spacing(1)",
        (1, 1), "ریاضی ابتدایی")
    return S
