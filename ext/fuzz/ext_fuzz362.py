"""گام ۳۶۲ — نام نبودهٔ خانوادهٔ ماتریس تنک (Lane 2).

شاهد (fuzz362_scratch.py، سه بذر 362362 و 2718 و 42): فازینگ
دیفرانسیلی خانوادهٔ sparse در برابر scipy.sparse و قرارداد مستند
MathWorks؛ تنها نام مستند غایب gplot بود و همین‌جا ساخته شد.
نقص‌های هستهٔ مانده در fuzz362-fa.md فهرست‌اند و این ماژول نام
موجود را override نمی‌کند.

قرارداد gplot: gplot(A,xy) گراف با ماتریس مجاورت A (تنک یا پر،
مربعی) و مختصات گره‌ها xy به‌اندازهٔ n در ۲ را رسم می‌کند و
صورت سوم رشتهٔ LineSpec است. محیط تراز بی‌نمایش است و plot هم
در آن None می‌دهد، پس gplot پس از وارسی ورودی None می‌دهد؛
دستگیرهٔ خط مستند در محیط بی‌نمایش بازنمایی‌پذیر نیست و این
ماندهٔ صادقانه در کاتالوگ ثبت است.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    SparseArray = H["SparseArray"]

    def err(msg):
        raise EvalError(msg)

    def gplot(it, args):
        if len(args) not in (2, 3):
            err("gplot: دو یا سه ورودی می‌خواهد: gplot(A,xy[,LineSpec])")
        A, xy = args[0], args[1]
        if isinstance(A, SparseArray):
            A = A.mat.toarray()
        if not isinstance(A, np.ndarray) or A.ndim != 2 \
                or A.shape[0] != A.shape[1]:
            err("gplot: A ماتریس مجاورت مربعی است")
        n = A.shape[0]
        if not isinstance(xy, np.ndarray) or xy.shape != (n, 2):
            err("gplot: xy باید n در ۲ باشد (n شمار گره‌ها)")
        if len(args) == 3 and H["text_of"](args[2]) is None:
            err("gplot: ورودی سوم رشتهٔ LineSpec است")
        return None

    S = {}

    def add(name, fn, help_text, arity, cat):
        S[name] = (fn, help_text, arity, cat)

    add("gplot", gplot,
        "gplot(A,xy) یا gplot(A,xy,LineSpec) — گراف با ماتریس "
        "مجاورت A (تنک یا پر) و مختصات گره‌ها xy به‌اندازهٔ n در "
        "۲ رسم می‌شود؛ در محیط بی‌نمایش پس از وارسی ورودی چیزی "
        "برنمی‌گرداند.\n"
        "مثال: gplot(sparse([0 1;1 0]),[0 0;1 1])",
        (-1, 1), "ماتریس تنک")
    return S
