"""گام ۴۱۸ — نام‌های نبودهٔ خانوادهٔ Communications Toolbox
(Lane 2).

شاهد (fuzz418_comm.py، سه بذر 418418 و 2718 و 42): فازینگ
دیفرانسیلی گذر نخست خانوادهٔ مخابرات در برابر قرارداد مستند
MathWorks و مرجع مستقل بسته‌فرم و بروت‌فورس در خود فازر
(هندسهٔ صورت‌فلکی psk/qam/pam/fsk با جای Gray یعنی
p = graydecode(x)، شمارش biterr/symerr، de2bi/bi2de پایهٔ p،
convenc و vitdec در برابر رمزگشایی ML بروت‌فورس، ویژگی‌های
پریتی hammgen/cyclgen و تصحیح خطای bch/rs، SNR اندازه‌گیری‌شدهٔ
awgn و فرم‌های بستهٔ berawgn/qfunc). پیش از این گام یازده نام
زیر غایب بودند (exist صفر) و این ماژول همان‌ها را واقعی
می‌سازد و نام موجودی را override نمی‌کند: bin2gray و gray2bin
(تبدیل لفظی دودویی و Gray، برای qam در هر نیمهٔ I/Q جدا؛
خروجی دوم map کامل 0:M-1)، rectpulse و intdump (تکرار هر نمونه
و میانگین هر بلوک nsampتایی، وارون یکدیگر)، rcosdesign و
gaussdesign (ضریب‌های FIR پالس‌ساز؛ انرژی rcosdesign یک و
بهرهٔ گذرگاه gaussdesign یک، یعنی جمع ضریب‌ها یک)، oct2poly و
hex2poly (ضریب‌های دودویی چندجمله‌ای)، vec2mat (ردیفی با
padding ستون‌عمده و شمار پد)، algintrlv و algdeintrlv
(Takeshita-Costello با بردار چرخهٔ mod(k*(n-1)*n/2,num) و
Welch-Costas با شاخص مبدأ mod(A*K,num+1)؛ نمونهٔ مستند
MathWorks برای num=16 و k=3 و h=4 سطرهای مبدأ
13,7,11,6,1,3,2 را می‌دهد و همین‌جا سنجیده شد).

مانده‌های صادقانه در fuzz418-fa.md است: bin2gray و gray2bin در
R2023a از MATLAB حذف شده‌اند و این‌جا صورت میراثی مستندشان
ساخته شده؛ نرمال‌سازی 'normal' در rcosdesign (انرژی یک) و
تقسیم qam در bin2gray تعریف ثبت‌شده در help همین ماژول‌اند و
با MATLAB زنده سنجیده نشده‌اند. نقص‌های نام‌های پیشین
(genqammod و bit ورودی pskmod/qammod و QAM صلیبی و خروجی سوم
biterr و طول پیام bchenc) دست نخورده و در کاتالوگ آمده‌اند.
"""

import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    multi_out = H["multi_out"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    cat = "سیگنال و FFT"

    def err(msg):
        raise EvalError(msg)

    def num_mat(v, name, what, complex_ok=False):
        a = as_array(v)
        if isinstance(a, str) or not isinstance(a, np.ndarray) \
                or a.dtype == object or a.ndim != 2 \
                or a.size == 0 \
                or (np.iscomplexobj(a) and not complex_ok) \
                or not np.all(np.isfinite(a)):
            err(f"{name}: {what} ماتریس عددی متناهی باشد")
        return a

    def scalar_num(v, name, what):
        a = num_mat(v, name, what)
        if a.size != 1:
            err(f"{name}: {what} اسکالر عددی باشد")
        return float(np.real(a.ravel()[0]))

    def scalar_int(v, name, what, lo=None, hi=None):
        x = scalar_num(v, name, what)
        if x != int(x) or (lo is not None and x < lo) \
                or (hi is not None and x > hi):
            err(f"{name}: {what} عدد صحیح در بازهٔ مجاز باشد، "
                f"{x} آمد")
        return int(x)

    def text_arg(v, name, what):
        t = text_of(v)
        if t is None:
            err(f"{name}: {what} رشته باشد")
        return t.strip()

    def row(v, dtype=float):
        return np.asarray(v, dtype=dtype).reshape(1, -1)

    # ---------- bin2gray / gray2bin ----------
    def graycode(x):
        return x ^ (x >> 1)

    def graydecode(g):
        x, s = g, 1
        while (g >> s) > 0:
            x ^= g >> s
            s += 1
        return x

    def gray_convert(it, a, name, forward):
        if len(a) != 3:
            err(f"{name} سه ورودی می‌خواهد: "
                f"y = {name}(x,modulation,M)")
        mod = text_arg(a[1], name, "modulation").lower()
        if mod not in ("qam", "pam", "fsk", "dpsk", "psk"):
            err(f"{name}: modulation یکی از 'qam' و 'pam' و "
                "'fsk' و 'dpsk' و 'psk' باشد")
        M = scalar_int(a[2], name, "M", lo=2)
        if M & (M - 1):
            err(f"{name}: M توان ۲ باشد")
        X = num_mat(a[0], name, "x")
        if np.any(X != np.floor(X)) or np.any(X < 0) \
                or np.any(X >= M):
            err(f"{name}: x صحیح در [0, M-1] باشد")
        fn = graycode if forward else graydecode

        def conv(v):
            v = int(v)
            if mod == "qam":
                h = int(round(math.log2(M))) // 2
                if h == 0:
                    return fn(v)
                return (fn(v >> h) << h) | fn(v & ((1 << h) - 1))
            return fn(v)

        y = np.vectorize(conv)(X.astype(int)).astype(float)
        mp = row([conv(v) for v in range(M)])
        return multi_out(it, [y, mp])

    def bin2gray(it, a):
        return gray_convert(it, a, "bin2gray", True)

    def gray2bin(it, a):
        return gray_convert(it, a, "gray2bin", False)

    # ---------- rectpulse / intdump ----------
    def rectpulse(it, a):
        if len(a) != 2:
            err("rectpulse دو ورودی می‌خواهد: "
                "Y = rectpulse(X,nsamp)")
        X = num_mat(a[0], "rectpulse", "X", complex_ok=True)
        ns = scalar_int(a[1], "rectpulse", "nsamp", lo=1)
        if X.shape[0] == 1 and X.shape[1] > 1:
            return np.repeat(X, ns, axis=1)
        return np.repeat(X, ns, axis=0)

    def intdump(it, a):
        if len(a) != 2:
            err("intdump دو ورودی می‌خواهد: "
                "Y = intdump(X,nsamp)")
        X = num_mat(a[0], "intdump", "X", complex_ok=True)
        ns = scalar_int(a[1], "intdump", "nsamp", lo=1)
        if X.shape[0] == 1 and X.shape[1] > 1:
            if X.shape[1] % ns:
                err("intdump: طول X مضرب nsamp باشد")
            return X.reshape(-1, ns).mean(axis=1).reshape(1, -1)
        if X.shape[0] % ns:
            err("intdump: شمار سطرهای X مضرب nsamp باشد")
        return X.reshape(-1, ns, X.shape[1]).mean(axis=1)

    # ---------- rcosdesign / gaussdesign ----------
    def design_args(a, name, lo, hi, defaults):
        if not (1 <= len(a) <= 4):
            err(f"{name}: {name}(p,span,sps) با span و sps "
                "اختیاری")
        p = scalar_num(a[0], name, "پارامتر")
        if p < lo or (hi is not None and p > hi) \
                or (lo == 0 and False):
            err(f"{name}: پارامتر در بازهٔ مجاز باشد")
        if name == "gaussdesign" and p <= 0:
            err("gaussdesign: bt مثبت باشد")
        span = scalar_int(a[1], name, "span", lo=1) \
            if len(a) > 1 else defaults[0]
        sps = scalar_int(a[2], name, "sps", lo=1) \
            if len(a) > 2 else defaults[1]
        if (span * sps) % 2:
            err(f"{name}: span*sps زوج باشد")
        return p, span, sps

    def rcosdesign(it, a):
        beta, span, sps = design_args(a, "rcosdesign", 0.0, 1.0,
                                      (None, None)) \
            if len(a) >= 3 else (None, None, None)
        if beta is None:
            err("rcosdesign سه ورودی می‌خواهد: "
                "b = rcosdesign(beta,span,sps)")
        shape = "sqrt"
        if len(a) > 3:
            shape = text_arg(a[3], "rcosdesign",
                             "shape").lower()
            if shape not in ("sqrt", "normal"):
                err("rcosdesign: shape 'sqrt' یا 'normal' باشد")
        t = np.arange(-span * sps // 2,
                      span * sps // 2 + 1) / sps
        b = np.zeros_like(t)
        for i, ti in enumerate(t):
            if shape == "sqrt":
                if ti == 0:
                    b[i] = 1 - beta + 4 * beta / np.pi
                elif beta > 0 and abs(abs(ti)
                                      - 1 / (4 * beta)) < 1e-12:
                    b[i] = (beta / np.sqrt(2)) * (
                        (1 + 2 / np.pi)
                        * np.sin(np.pi / (4 * beta))
                        + (1 - 2 / np.pi)
                        * np.cos(np.pi / (4 * beta)))
                else:
                    b[i] = (np.sin(np.pi * ti * (1 - beta))
                            + 4 * beta * ti
                            * np.cos(np.pi * ti * (1 + beta))) / (
                                np.pi * ti
                                * (1 - (4 * beta * ti) ** 2))
            else:
                if ti == 0:
                    b[i] = 1.0
                elif beta > 0 and abs(abs(ti)
                                      - 1 / (2 * beta)) < 1e-12:
                    b[i] = np.sinc(ti) * np.pi / 4
                else:
                    b[i] = (np.sinc(ti)
                            * np.cos(np.pi * beta * ti)
                            / (1 - (2 * beta * ti) ** 2))
        return row(b / np.sqrt(np.sum(b ** 2)))

    def gaussdesign(it, a):
        if len(a) > 3:
            err("gaussdesign حداکثر سه ورودی می‌خواهد: "
                "h = gaussdesign(bt,span,sps)")
        bt, span, sps = design_args(a, "gaussdesign", 0.0, None,
                                    (3, 2))
        t = np.arange(-span * sps // 2,
                      span * sps // 2 + 1) / sps
        h = np.exp(-2 * (np.pi * bt * t) ** 2 / math.log(2))
        return row(h / np.sum(h))

    # ---------- oct2poly / hex2poly ----------
    def oct2poly(it, a):
        if len(a) != 1:
            err("oct2poly یک ورودی می‌خواهد: p = oct2poly(oct)")
        X = num_mat(a[0], "oct2poly", "oct")
        vals = []
        for v in X.ravel(order="F"):
            if v != int(v) or v < 0:
                err("oct2poly: ورودی عدد صحیح نامنفی با "
                    "رقم‌های اکتال باشد")
            s = str(int(v))
            if any(c not in "01234567" for c in s):
                err("oct2poly: رقم‌های ورودی اکتال (0 تا 7) "
                    "باشند")
            vals.append(int(s, 8))
        width = max(1, max(v.bit_length() for v in vals))
        return np.array([[ (v >> (width - 1 - j)) & 1
                            for j in range(width)]
                          for v in vals], dtype=float)

    def hex2poly(it, a):
        if len(a) != 1:
            err("hex2poly یک ورودی می‌خواهد: p = hex2poly(hex)")
        s = text_arg(a[0], "hex2poly", "hex").strip()
        if not s or any(c not in "0123456789abcdefABCDEF"
                        for c in s):
            err("hex2poly: ورودی رشتهٔ هگزادسیمال باشد")
        v = int(s, 16)
        width = max(1, v.bit_length())
        return row([(v >> (width - 1 - j)) & 1
                    for j in range(width)])

    # ---------- vec2mat ----------
    def vec2mat(it, a):
        if not (2 <= len(a) <= 3):
            err("vec2mat دو یا سه ورودی می‌خواهد: "
                "[mat,padded] = vec2mat(vec,matcol,padding)")
        X = num_mat(a[0], "vec2mat", "vec", complex_ok=True)
        if min(X.shape) != 1:
            err("vec2mat: vec بردار باشد")
        cols = scalar_int(a[1], "vec2mat", "matcol", lo=1)
        v = X.ravel(order="F")
        rows = math.ceil(len(v) / cols)
        pad = rows * cols - len(v)
        if pad:
            if len(a) > 2:
                P = num_mat(a[2], "vec2mat", "padding",
                            complex_ok=True)
                pv = P.ravel(order="F")
                vals = [pv[min(i, len(pv) - 1)]
                        for i in range(pad)]
            else:
                vals = [0] * pad
            v = np.concatenate([v, np.array(vals,
                                            dtype=v.dtype)])
        return multi_out(it, [v.reshape(rows, cols),
                              np.array([[float(pad)]])])

    # ---------- algintrlv / algdeintrlv ----------
    def is_prime(n):
        if n < 2:
            return False
        return all(n % d for d in range(2, int(n ** 0.5) + 1))

    def alg_perm(a, name):
        if len(a) < 3:
            err(f"{name}: {name}(data,num,method,...)")
        X = num_mat(a[0], name, "data", complex_ok=True)
        num = scalar_int(a[1], name, "num", lo=1)
        method = text_arg(a[2], name, "method").lower()
        if min(X.shape) == 1:
            n = X.size
            vec = True
        else:
            n = X.shape[0]
            vec = False
        if n != num:
            err(f"{name}: num با طول یا شمار سطرهای data "
                "یکی باشد")
        if method == "takeshita-costello":
            if len(a) != 5:
                err(f"{name}: صورت Takeshita-Costello "
                    "k و h می‌خواهد")
            if num & (num - 1):
                err(f"{name}: در Takeshita-Costello num توان "
                    "۲ باشد")
            k = scalar_int(a[3], name, "k", lo=1, hi=num - 1)
            h = scalar_int(a[4], name, "h", lo=0, hi=num - 1)
            if k % 2 == 0:
                err(f"{name}: k فرد باشد")
            c = [(k * (i - 1) * i // 2) % num
                 for i in range(1, num + 1)]
            order = sorted(range(num), key=lambda i: c[i])
            perm = [c[(i + 1) % num] + 1 for i in order]
            perm = [perm[(i + h) % num] for i in range(num)]
        elif method == "welch-costas":
            if len(a) != 4:
                err(f"{name}: صورت Welch-Costas alph می‌خواهد")
            if not is_prime(num + 1):
                err(f"{name}: در Welch-Costas num+1 اول باشد")
            A = scalar_int(a[3], name, "alph", lo=1, hi=num)
            # A must be a primitive element of GF(num+1)
            seen, v = set(), 1
            for _ in range(num):
                v = (v * A) % (num + 1)
                seen.add(v)
            if len(seen) != num:
                err(f"{name}: alph عنصر اولیهٔ GF(num+1) باشد")
            perm = [(A * K) % (num + 1)
                    for K in range(1, num + 1)]
        else:
            err(f"{name}: method 'takeshita-costello' یا "
                "'welch-costas' باشد")
        return X, vec, [p - 1 for p in perm]

    def alg_apply(it, a, name, inverse):
        X, vec, perm = alg_perm(a, name)
        if inverse:
            inv = [0] * len(perm)
            for i, p in enumerate(perm):
                inv[p] = i
            perm = inv
        if vec:
            flat = X.ravel(order="F")[perm]
            return flat.reshape(X.shape)
        return X[perm, :]

    def algintrlv(it, a):
        return alg_apply(it, a, "algintrlv", False)

    def algdeintrlv(it, a):
        return alg_apply(it, a, "algdeintrlv", True)

    S = {}

    def add(nm, fn, help_text, arity):
        S[nm] = (fn, help_text, arity, cat)

    add("bin2gray", bin2gray,
        "[y,map] = bin2gray(x,modulation,M)\nتبدیل عددهای "
        "دودویی به کد Gray ‏(x xor x>>1؛ برای 'qam' در هر "
        "نیمهٔ I/Q جدا)؛ modulation یکی از 'qam' و 'pam' و "
        "'fsk' و 'dpsk' و 'psk' و M توان ۲ است و map نگاشت "
        "کامل 0:M-1 است. صورت میراثی مستند (در R2023a حذف "
        "شد).\nمثال: y = bin2gray(0:7,'psk',8)", (3, 2))
    add("gray2bin", gray2bin,
        "[y,map] = gray2bin(x,modulation,M)\nوارون bin2gray: "
        "تبدیل کد Gray به عدد دودویی (برای 'qam' در هر نیمهٔ "
        "I/Q جدا)؛ map نگاشت کامل 0:M-1 است.\n"
        "مثال: y = gray2bin(0:7,'psk',8)", (3, 2))
    add("rectpulse", rectpulse,
        "Y = rectpulse(X,nsamp)\nشکل‌دهی پالس مستطیلی: هر "
        "نمونهٔ X ‏nsamp بار تکرار می‌شود (ستون‌ها کانال‌های "
        "جدا).\nمثال: Y = rectpulse([1;2],3)", (2, 1))
    add("intdump", intdump,
        "Y = intdump(X,nsamp)\nانتگرال‌گیری و تخلیه: میانگین "
        "هر بلوک nsampتایی از سطرهای X (ستون‌ها کانال‌های "
        "جدا)؛ وارون rectpulse و طول X مضرب nsamp باشد.\n"
        "مثال: Y = intdump([1;1;2;2],2)", (2, 1))
    add("rcosdesign", rcosdesign,
        "b = rcosdesign(beta,span,sps,shape)\nضریب‌های FIR "
        "پالس‌ساز کسینوس برافراشته؛ shape 'sqrt' (پیش‌فرض، "
        "ریشهٔ کسینوس برافراشته) یا 'normal' است، طول "
        "span*sps+1 و انرژی فیلتر یک است و span*sps زوج "
        "باشد.\nمثال: b = rcosdesign(0.25,6,4)", (-1, 1))
    add("gaussdesign", gaussdesign,
        "h = gaussdesign(bt,span,sps)\nضریب‌های FIR پالس‌ساز "
        "گاوسی با bt حاصل‌ضرب پهنای باند 3dB در زمان نماد؛ "
        "span پیش‌فرض 3 و sps پیش‌فرض 2 است، طول "
        "span*sps+1 و جمع ضریب‌ها یک (بهرهٔ گذرگاه یک) و "
        "span*sps زوج باشد.\nمثال: h = gaussdesign(0.3,4,8)",
        (-1, 1))
    add("oct2poly", oct2poly,
        "p = oct2poly(oct)\nتبدیل عدد اکتال (رقم‌ها به صورت "
        "عدد دهدهی‌نما، مانند 13) به ضریب‌های دودویی "
        "چندجمله‌ای از توان بالا به پایین؛ هر سطر ورودی یک "
        "سطر خروجی است.\nمثال: p = oct2poly([13 15])", (1, 1))
    add("hex2poly", hex2poly,
        "p = hex2poly(hex)\nتبدیل رشتهٔ هگزادسیمال به "
        "ضریب‌های دودویی چندجمله‌ای از توان بالا به پایین "
        "بدون صفرهای پیشرو.\nمثال: p = hex2poly('D')", (1, 1))
    add("vec2mat", vec2mat,
        "[mat,padded] = vec2mat(vec,matcol,padding)\nتبدیل "
        "بردار به ماتریس با matcol ستون، سطر‌به‌سطر؛ سطر آخر "
        "با padding (به ترتیب ستون‌عمده، پیش‌فرض صفر) پر "
        "می‌شود و padded شمار پد است.\n"
        "مثال: [mat,p] = vec2mat(1:5,3)", (-1, 2))
    add("algintrlv", algintrlv,
        "intrlvd = algintrlv(data,num,'takeshita-costello',"
        "k,h) یا algintrlv(data,num,'welch-costas',alph)\n"
        "درهم‌نهش جبری: Takeshita-Costello با num توان ۲ و "
        "k فرد و شیفت h، یا Welch-Costas با num+1 اول و alph "
        "عنصر اولیهٔ GF(num+1)؛ ستون‌ها جدا پردازش "
        "می‌شوند.\nمثال: y = algintrlv((1:16)',16,"
        "'takeshita-costello',3,4)", (-1, 1))
    add("algdeintrlv", algdeintrlv,
        "deintrlvd = algdeintrlv(data,num,"
        "'takeshita-costello',k,h) یا algdeintrlv(data,num,"
        "'welch-costas',alph)\nوارون algintrlv با همان "
        "پارامترها.\nمثال: y = algdeintrlv((1:16)',16,"
        "'takeshita-costello',3,4)", (-1, 1))
    return S
