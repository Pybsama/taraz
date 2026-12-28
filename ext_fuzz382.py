"""گام ۳۸۲ — نام نبودهٔ خانوادهٔ بیتی (Lane 2).

شاهد (fuzz382_bitwise.py، سه بذر 382382 و 2718 و 42): فازینگ
دیفرانسیلی خانوادهٔ bitwise و تبدیل مبنا در برابر معنای عدد
صحیح Python و قرارداد مستند MathWorks؛ تنها نام مستند غایب
bitmax بود و همین‌جا ساخته شد. نقص‌های هستهٔ مانده در
fuzz382-fa.md فهرست‌اند و این ماژول نام موجود را override
نمی‌کند.

قرارداد bitmax: bitmax بزرگ‌ترین عدد صحیح دقیق double یعنی
2^53 است؛ bitmax('uint8') تا bitmax('int64') بزرگ‌ترین مقدار
آن کلاس صحیح را با همان کلاس می‌دهد؛ نام دیگر خطاست.
"""

_BITMAX = {"uint8": 255, "uint16": 65535, "uint32": 4294967295,
           "uint64": 18446744073709551615, "int8": 127,
           "int16": 32767, "int32": 2147483647,
           "int64": 9223372036854775807}


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]

    def bitmax(it, args):
        if len(args) == 0:
            return np.array([[float(2 ** 53)]])
        if len(args) != 1:
            raise EvalError("bitmax: bitmax یا bitmax('uint8')")
        text = H["text_of"](args[0])
        if text is None or text.strip().lower() not in _BITMAX:
            raise EvalError(
                "bitmax: نام کلاس یکی از uint8..uint64 و "
                "int8..int64 است")
        name = text.strip().lower()
        return np.array([[_BITMAX[name]]], dtype=np.dtype(name))

    S = {}

    def add(name, fn, help_text, arity, cat):
        S[name] = (fn, help_text, arity, cat)

    add("bitmax", bitmax,
        "bitmax یا bitmax('uint8') — بزرگ‌ترین عدد صحیح دقیق "
        "double (2^53) یا بزرگ‌ترین مقدار کلاس صحیح نام‌برده با "
        "همان کلاس.\n"
        "مثال: bitmax('uint8')",
        (-1, 1), "بیتی")
    return S
