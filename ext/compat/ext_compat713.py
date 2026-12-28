# -*- coding: utf-8 -*-
"""گام ۷۱۳ — سازگاری Control System Toolbox: نقص‌های
D1 تا D8 گام ۷۱۰ (fuzz710-fa.md). ثبت با glob خودکار
ext_compat*.py پس از ext_fuzz710؛ mr.py دست نخورد.
۱۰ نام تازهٔ مستند (setValue و getBlockValue و
setBlockValue و replaceBlock و nblocks و showTunable و
showBlockValue و getCompSensitivity و pidstd2 و
connectOptions؛ غیبت هر ۱۰ پیش از ساخت در برابر
mr.BUILTINS با جمع کل ۵۶۲۸ راستی‌آزمایی شد) و
override نام‌های موجود. قراردادها از صفحات رسمی
MathWorks خوانده شد: icare و idare با info دارای Sx و
Sr و U و V و W و Report صفر تا ۴ و E و R وارون‌پذیر
(https://in.mathworks.com/help/control/ref/icare.html)؛
gcare و gdare با X=D*(X2/X1)*D در صورت factor؛
lqgtrack با ورودی‌های [Ud;r;y] و [Ud;e] و انتگرال
ForwardEuler گسسته و تخمین‌گر جاری یا تأخیری؛ delay2z
برای مدل گسسته و FRD و جذب تأخیر در فاز پاسخ فرکانسی؛
genmat از حساب realp با عملگرهای + و - و * و / و \\ و ^
و Blocks و M.Blocks.a.Value و getValue و setValue و
replaceBlock و nblocks؛ getIOTransfer و getLoopTransfer
و getSensitivity و getCompSensitivity با آرگومان
opening برای نقطهٔ تحلیل و getPoints سلولی؛ pid2 با
تبدیل pid2(sys) و IFormula و DFormula از نوع
ForwardEuler و BackwardEuler و Trapezoidal و شرط
Tf>Ts/2 برای ForwardEuler و pidstd2 فرم استاندارد؛
connect نام‌محور با sumblk و APs و connectOptions.
حدس‌های برچسب‌خورده: الگوریتم دقیق مقیاس Sx و Sr و D
عامل gcare و gdare (توان ده تعادل‌بخشی ما؛ هویت‌های
مستند دقیق‌اند)، قرارداد علامت W در info، مقدارهای
آغازین tunableSS، شکل نام‌های SISO به‌صورت رشته و
الحاق کانال‌های نقطهٔ تحلیل به InputName و
OutputName در connect، واحد ثانیه برای تأخیر گسسته
(قرارداد موجود تراز و سبد ۷۱۰؛ متلب نمونه می‌شمارد).
D1 نیمه‌بسته: info کامل با U و V و W و مقیاس و
Reportهای ۰ و ۱ و ۲ و ۳ و ۴ و anti گسسته با مداد
سیمپلکتیک QZ با تشخیص مقدار ویژهٔ نامتناهی ضدپایدار (Report 2)؛ سنجاق E تکین ماند چون
سند E وارون‌پذیر می‌خواهد.
D2 نیمه‌بسته: factor با D قطری تعادل‌بخش غیربدیهی و
هویت دقیق X=D*(X2/X1)*D و سنجاق ۷۱۰ برداشته شد؛
مقدار دقیق D متلب وریفای نشده و سنجاق ماند.
D3 نیمه‌بسته: ورودی‌های Ud و تشخیص جاری و تأخیری و
گزینش خروجی تخمین‌گر با نام؛ سنجاق D ماند چون از
u=-K[xhat;xi] و Du=0 نتیجه D=0 است، نه ۱.
D4 نیمه‌بسته: delay2z برای FRD و ioDelay ماتریسی
عمومی و تأخیر درونی صفر آمیخته؛ سنجاق FRD برداشته
شد؛ واحد تأخیر گسسته ثانیه ماند و سنجاقش هست.
D5 نیمه‌بسته: حساب genmat و genss با قلاب عملگر و
tf و ss با ضریب genmat و horzcat و vertcat و cat و
getValue و setValue و getBlockValue و setBlockValue و
replaceBlock و nblocks و showTunable و showBlockValue
و systune روی Blocks و ماسک Free در tunableSS و
سنجاق realp برداشته شد؛ الحاق [1 a] و getLFTModel و
sampleBlock و جهش تودرتوی Blocks.a.Value بدون
getValue مرز ماند و سنجاق الحاق هست.
D6 نیمه‌بسته: opening واقعی نقطهٔ تحلیل با جبر
بازکردن حلقه و getCompSensitivity و وارون حساسیت با
D تکین در صورت SISO؛ سنجاق opening با 'r' ماند چون
opening باید نقطهٔ تحلیل باشد و r فقط ورودی است.
D7 نیمه‌بسته: تبدیل pid2(sys) پیوسته و گسسته با هر
سه فرمول و pidstd2 و سنجاق تبدیل برداشته شد؛
Tf=0 و Kd ناصفر پیوسته نامناسب و بی‌تحقق فضای حالت
ماند و سنجاقش هست.
D8 نیمه‌بسته: connect نام‌محور با sumblk و
AnalysisPoint و APs و connectOptions و getPoints و
سنجاق connect برداشته شد؛ شکل سلولی نام‌های SISO و
صورت شاخصی connect مرز ماند و سنجاقش هست.
"""
import math
import re


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "Control System Toolbox"
    ORIG = dict(_mr.BUILTINS)
    PREV_BINOP = getattr(_mr, "_SYS_BINOP_HOOK", None)
    PREV_UNOP = getattr(_mr, "_SYS_UNOP_HOOK", None)
    PREV_TRANSPOSE = getattr(
        _mr, "_FIXED_TRANSPOSE_HOOK", None)

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def need(name, a, lo, hi=None):
        if len(a) < lo or (hi is not None and len(a) > hi):
            err(name, "شمار ورودی نادرست است")

    def is_empty(v):
        try:
            return np.asarray(as_array(v)).size == 0
        except Exception:
            return False

    def sdict(v):
        if not isinstance(v, StructArray) or \
                len(v.data) != 1 or len(v.data[0]) != 1:
            return None
        return v.data[0][0]

    def struct_of(d):
        return StructArray(list(d.keys()), [[dict(d)]])

    def sc(x):
        return np.array([[float(x)]])

    def empty():
        return np.zeros((0, 0))

    def mat(name, v, what="ورودی"):
        if isinstance(v, StructArray):
            d = sdict(v)
            if d is not None and "Value" in d:
                v = d["Value"]
            else:
                err(name, f"{what} عددی لازم است")
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} عددی لازم است")
        if a.ndim == 0:
            a = a.reshape(1, 1)
        if a.ndim != 2:
            err(name, f"{what} باید دوبعدی باشد")
        if np.any(np.isnan(a)):
            err(name, f"{what} NaN نمی‌پذیرد")
        return a

    def scalar(name, v, what, positive=False,
               nonnegative=False):
        a = mat(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر لازم است")
        x = float(a.ravel()[0])
        if not math.isfinite(x):
            err(name, f"{what} متناهی است")
        if positive and not x > 0:
            err(name, f"{what} مثبت است")
        if nonnegative and x < 0:
            err(name, f"{what} نامنفی است")
        return x

    def text(name, v, what, allowed=None):
        t = text_of(v)
        if t is None:
            err(name, f"{what} رشته لازم است")
        t = t.strip()
        if allowed is not None:
            for cand in allowed:
                if t.lower() == cand.lower():
                    return cand
            err(name, f"{what} یکی از "
                + " و ".join(allowed) + " است")
        return t

    def names_of(v, n):
        if v is None:
            return [""] * n
        t = text_of(v)
        if t is not None:
            return [t] + [""] * (n - 1) if n else []
        if isinstance(v, CellArray):
            flat = [c for row in v.data for c in row]
            out = [text_of(c) or "" for c in flat]
            return (out + [""] * n)[:n]
        return [""] * n

    def names_store(names):
        if len(names) == 1:
            return names[0]
        return CellArray([[x] for x in names])

    def cell_col(items):
        return CellArray([[x] for x in items])

    def name_list(name, v):
        t = text_of(v)
        if t is not None:
            return [t]
        if isinstance(v, CellArray):
            return [text_of(c) or ""
                    for row in v.data for c in row]
        err(name, "نام یا سلول نام‌ها لازم است")

    def nv_pairs(name, args, allowed):
        if len(args) % 2:
            err(name, "جفت نام-مقدار لازم است")
        out = {}
        for i in range(0, len(args), 2):
            k = text_of(args[i])
            if k is None or k.strip() not in allowed:
                err(name, f"گزینهٔ ناشناخته {k}")
            out[k.strip()] = args[i + 1]
        return out

    def call_orig(name, args, nout):
        class _Fake:
            _nout_stack = [nout]
        return ORIG[name](_Fake(), list(args))

    # ---------- system struct helpers ----------
    def tf_to_ss(num, den):
        num = np.asarray(num, dtype=float).ravel()
        den = np.asarray(den, dtype=float).ravel()
        while den.size > 1 and den[0] == 0:
            den = den[1:]
        if den.size == 0 or den[0] == 0:
            err("sys", "مخرج صفر نمی‌شود")
        num = num / den[0]
        den = den / den[0]
        n = den.size - 1
        if num.size > n + 1:
            err("sys", "مدل نامناسب (improper) پشتیبانی "
                "نمی‌شود (مرز D7)")
        num = np.concatenate(
            [np.zeros(n + 1 - num.size), num])
        if n == 0:
            return (np.zeros((0, 0)), np.zeros((0, 1)),
                    np.zeros((1, 0)), num.reshape(1, 1))
        A = np.zeros((n, n))
        A[0, :] = -den[1:]
        if n > 1:
            A[1:, :-1] = np.eye(n - 1)
        B = np.zeros((n, 1))
        B[0, 0] = 1.0
        C = (num[1:] - num[0] * den[1:]).reshape(1, n)
        D = num[:1].reshape(1, 1)
        return A, B, C, D

    def ss_to_tf(A, B, C, D):
        n = A.shape[0]
        if n == 0:
            return D.reshape(1, 1).copy(), np.array([[1.0]])
        from scipy.signal import ss2tf
        num, den = ss2tf(A, B, C, D)
        return (np.asarray(num, dtype=float).reshape(1, -1),
                np.asarray(den, dtype=float).reshape(1, -1))

    def sys_parts(name, v):
        d = sdict(v)
        if d is None:
            D = mat(name, v, "sys")
            ny, nu = D.shape
            return {"A": np.zeros((0, 0)),
                    "B": np.zeros((0, nu)),
                    "C": np.zeros((ny, 0)), "D": D,
                    "Ts": 0.0, "raw": {}}
        if "A" in d and "B" in d and "C" in d and "D" in d \
                and not isinstance(d["A"], StructArray):
            A = mat(name, d["A"], "A")
            B = mat(name, d["B"], "B")
            C = mat(name, d["C"], "C")
            D = mat(name, d["D"], "D")
            n = A.shape[0]
            if A.shape != (n, n):
                err(name, "A مربعی است")
            if B.shape[0] != n:
                B = B.reshape(n, -1) if B.size else \
                    np.zeros((n, D.shape[1]))
            if C.shape[1] != n:
                C = C.reshape(-1, n) if C.size else \
                    np.zeros((D.shape[0], n))
            if n == 0:
                B = np.zeros((0, D.shape[1]))
                C = np.zeros((D.shape[0], 0))
        elif "Numerator" in d and "Denominator" in d and \
                not isinstance(d["Numerator"], StructArray):
            num = mat(name, d["Numerator"], "Numerator")
            den = mat(name, d["Denominator"], "Denominator")
            A, B, C, D = tf_to_ss(num, den)
        elif "D" in d and not isinstance(d["D"],
                                         StructArray):
            D = mat(name, d["D"], "D")
            A = np.zeros((0, 0))
            B = np.zeros((0, D.shape[1]))
            C = np.zeros((D.shape[0], 0))
        else:
            err(name, "مدل دینامیکی لازم است")
        ts = 0.0
        if "Ts" in d:
            ts = scalar(name, d["Ts"], "Ts",
                        nonnegative=True)
        return {"A": A, "B": B, "C": C, "D": D,
                "Ts": ts, "raw": d}

    def make_sys(A, B, C, D, ts=0.0, extra=None,
                 in_names=None, out_names=None):
        A = np.asarray(A, dtype=float)
        B = np.asarray(B, dtype=float)
        C = np.asarray(C, dtype=float)
        D = np.asarray(D, dtype=float)
        if A.size == 0:
            A = np.zeros((0, 0))
        n = A.shape[0]
        ny, nu = D.shape
        if B.size == 0:
            B = np.zeros((n, nu))
        if C.size == 0:
            C = np.zeros((ny, n))
        d = {"A": A, "B": B, "C": C, "D": D,
             "Ts": sc(ts)}
        if ny == 1 and nu == 1:
            try:
                num, den = ss_to_tf(A, B, C, D)
                d["Numerator"] = num
                d["Denominator"] = den
            except Exception:
                pass
        if in_names is not None:
            d["InputName"] = names_store(in_names)
        if out_names is not None:
            d["OutputName"] = names_store(out_names)
        if extra:
            d.update(extra)
        return struct_of(d)

    def delay_vec(name, d, key, n):
        if key not in d:
            return np.zeros(n)
        a = mat(name, d[key], key).ravel()
        if n == 0:
            return a.astype(float)
        if a.size == 1:
            return np.full(n, a[0])
        if a.size != n:
            err(name, f"{key} طول {n} دارد")
        return a.astype(float)

    def channel_names(p):
        ny, nu = p["D"].shape
        raw = p["raw"]
        return (names_of(raw.get("InputName"), nu),
                names_of(raw.get("OutputName"), ny))

    # ---------- expression / blocks (D5) ----------
    def expr_struct(node):
        op = node[0]
        d = {"Op": op}
        if op == "const":
            d["Value"] = np.asarray(node[1], dtype=float)
        elif op == "block":
            d["Name"] = node[1]
        elif op in ("add", "sub", "mul", "div", "ldiv",
                    "emul", "ediv", "epow"):
            d["Left"] = expr_struct(node[1])
            d["Right"] = expr_struct(node[2])
        elif op in ("neg", "transpose"):
            d["Left"] = expr_struct(node[1])
        elif op == "pow":
            d["Left"] = expr_struct(node[1])
            d["Value"] = sc(node[2])
        elif op in ("hcat", "vcat"):
            d["Items"] = CellArray(
                [[expr_struct(x) for x in node[1]]])
        return struct_of(d)

    def expr_node(v):
        d = sdict(v)
        if d is None or "Op" not in d:
            return ("const", np.zeros((0, 0)))
        op = d["Op"]
        if op == "const":
            return ("const", mat("expr", d["Value"]))
        if op == "block":
            return ("block", text_of(d["Name"]) or "")
        if op in ("add", "sub", "mul", "div", "ldiv",
                  "emul", "ediv", "epow"):
            return (op, expr_node(d["Left"]),
                    expr_node(d["Right"]))
        if op in ("neg", "transpose"):
            return (op, expr_node(d["Left"]))
        if op == "pow":
            return ("pow", expr_node(d["Left"]),
                    float(np.asarray(d["Value"],
                                     dtype=float).ravel()[0]))
        if op in ("hcat", "vcat"):
            items = [expr_node(c)
                     for row in d["Items"].data
                     for c in row]
            return (op, items)
        return ("const", np.zeros((0, 0)))

    def blocks_dict(v):
        d = sdict(v)
        out = {}
        if d is None:
            return out
        if "Blocks" in d and isinstance(d["Blocks"],
                                       StructArray):
            bd = sdict(d["Blocks"]) or {}
            out.update(bd)
        if d.get("Type") in ("realp", "tunableSS",
                             "AnalysisPoint") and \
                "Name" in d:
            out[text_of(d["Name"]) or "block"] = v
        return out

    def block_value_matrix(name, blk):
        d = sdict(blk)
        if d is None:
            return mat(name, blk, "block")
        if "Value" in d:
            return mat(name, d["Value"], "Value")
        if "D" in d:
            return mat(name, d["D"], "D")
        err(name, "بلوک مقدار ندارد")

    def expr_eval(name, node, blocks):
        op = node[0]
        if op == "const":
            return np.asarray(node[1], dtype=float)
        if op == "block":
            if node[1] not in blocks:
                err(name, f"بلوک {node[1]} یافت نشد")
            return block_value_matrix(name, blocks[node[1]])
        if op == "neg":
            return -expr_eval(name, node[1], blocks)
        if op == "transpose":
            return expr_eval(name, node[1], blocks).T
        if op == "pow":
            x = expr_eval(name, node[1], blocks)
            k = node[2]
            if x.size == 1:
                return x ** k
            if k != int(k):
                err(name, "توان ماتریسی صحیح است")
            return np.linalg.matrix_power(x, int(k))
        if op in ("hcat", "vcat"):
            parts = [expr_eval(name, x, blocks)
                     for x in node[1]]
            parts = [p for p in parts if p.size]
            if not parts:
                return np.zeros((0, 0))
            return np.hstack(parts) if op == "hcat" \
                else np.vstack(parts)
        x = expr_eval(name, node[1], blocks)
        y = expr_eval(name, node[2], blocks)
        if op == "add":
            return x + y
        if op == "sub":
            return x - y
        if op == "mul":
            return x * y if x.size == 1 or y.size == 1 \
                else x @ y
        if op == "emul":
            return x * y
        if op == "ediv":
            return x / y
        if op == "epow":
            return x ** y
        if op == "div":
            if y.size == 1:
                return x / y.ravel()[0]
            return np.linalg.solve(y.T, x.T).T
        if op == "ldiv":
            if x.size == 1:
                return y / x.ravel()[0]
            return np.linalg.solve(x, y)
        err(name, f"عملگر {op} در عبارت نیست")

    def expr_blocks(node, acc=None):
        if acc is None:
            acc = set()
        if node[0] == "block":
            acc.add(node[1])
        for part in node[1:]:
            if isinstance(part, tuple):
                expr_blocks(part, acc)
            elif isinstance(part, list):
                for x in part:
                    expr_blocks(x, acc)
        return acc

    def operand_expr(name, v):
        """(node, blocks, value) for realp/genmat/numeric,
        else None."""
        d = sdict(v)
        if d is not None and d.get("Type") == "realp":
            nm = text_of(d["Name"]) or "block"
            return ("block", nm), {nm: v}, \
                mat(name, d["Value"], "Value")
        if d is not None and d.get("Type") == "genmat":
            node = expr_node(d["Expr"]) \
                if "Expr" in d else \
                ("const", mat(name, d["Value"], "Value"))
            return node, blocks_dict(v), \
                mat(name, d["Value"], "Value")
        if d is None:
            try:
                a = mat(name, v, "عملوند")
            except Exception:
                return None
            return ("const", a), {}, a
        return None

    def make_genmat(node, blocks):
        val = expr_eval("genmat", node, blocks)
        return struct_of({
            "Name": "", "Value": val, "Type": "genmat",
            "Blocks": struct_of(blocks) if blocks
            else struct_of({}),
            "Expr": expr_struct(node)})

    def recompute_genmat(d, blocks):
        node = expr_node(d["Expr"]) if "Expr" in d else \
            ("const", mat("genmat", d["Value"], "Value"))
        return make_genmat(node, blocks)

    # ---------- D1: icare / idare ----------
    def sym(a):
        return (a + a.T) / 2

    def eig_sorted(M, E=None):
        if M.shape[0] == 0:
            return np.zeros((0, 1), dtype=complex)
        if E is None:
            w = np.linalg.eigvals(M)
        else:
            from scipy.linalg import eig as geig
            w = geig(M, E, right=False)
        w = sorted(w, key=lambda z: (z.real, z.imag))
        return np.asarray(w, dtype=complex).reshape(-1, 1)

    def riccati_args(name, a, with_g):
        opts = []
        a = list(a)
        while a and text_of(a[-1]) is not None:
            opts.append(text(name, a.pop(), "گزینه",
                             ["anti", "noscaling"]))
        need(name, a, 3, 7 if with_g else 6)
        A = mat(name, a[0], "A")
        n = A.shape[0]
        if A.shape != (n, n):
            err(name, "A مربعی است")
        B = np.zeros((n, 0)) if is_empty(a[1]) else \
            mat(name, a[1], "B")
        if B.shape[0] != n:
            err(name, "B سطرهای A را دارد")
        m = B.shape[1]
        Q = np.zeros((n, n)) if is_empty(a[2]) else \
            mat(name, a[2], "Q")
        if Q.size == 1:
            Q = Q * np.eye(n)
        if Q.shape != (n, n):
            err(name, "Q اندازهٔ A را دارد")
        R = np.eye(m)
        S = np.zeros((n, m))
        E = np.eye(n)
        G = np.zeros((n, n))
        if len(a) >= 4 and not is_empty(a[3]):
            R = mat(name, a[3], "R")
            if R.size == 1 and m:
                R = R * np.eye(m)
        if len(a) >= 5 and not is_empty(a[4]):
            S = mat(name, a[4], "S")
            if S.size == 1:
                S = np.full((n, m), S.ravel()[0])
        if len(a) >= 6 and not is_empty(a[5]):
            E = mat(name, a[5], "E")
        if with_g and len(a) >= 7 and not is_empty(a[6]):
            G = mat(name, a[6], "G")
            if G.size == 1:
                G = G * np.eye(n)
        if R.shape != (m, m) or S.shape != (n, m) or \
                E.shape != (n, n) or G.shape != (n, n):
            err(name, "اندازهٔ ماتریس‌ها ناسازگار است")
        return A, B, sym(Q), sym(R), S, E, sym(G), \
            ("anti" in opts), ("noscaling" in opts)

    def pow10_scale(vals):
        out = []
        for v in vals:
            if v <= 0 or not math.isfinite(v):
                out.append(1.0)
            else:
                out.append(10.0 ** round(math.log10(v)))
        return np.asarray(out, dtype=float)

    def riccati_info(A, B, Q, R, S, E, G, X, K,
                     noscaling, report):
        n, m = A.shape[0], B.shape[1]
        if noscaling:
            sx = np.ones(n)
            sr = np.ones(m)
        else:
            # labelled equilibration: power-of-ten state
            # and input scales from row/column magnitudes;
            # well-scaled data gives exactly 1 (fuzz710)
            row = np.maximum(
                np.max(np.abs(A), axis=1) if n else
                np.zeros(0),
                np.sqrt(np.maximum(np.abs(np.diag(Q)),
                                   0.0)))
            if n and np.any(G):
                row = np.maximum(
                    row, np.sqrt(np.max(np.abs(G),
                                        axis=1)))
            sx = pow10_scale(np.sqrt(np.maximum(row, 1e-300)))
            if m:
                col = np.maximum(
                    np.sqrt(np.abs(np.diag(R))),
                    np.max(np.abs(B), axis=0))
                sr = pow10_scale(np.sqrt(
                    np.maximum(col, 1e-300)))
            else:
                sr = np.zeros(0)
        Dx = np.diag(sx) if n else np.zeros((0, 0))
        Dr = np.diag(sr) if m else np.zeros((0, 0))
        if X is None or X.size == 0:
            U = np.zeros((n, 0))
            V = np.zeros((n, 0))
            W = np.zeros((m, 0))
        else:
            # scaled basis [U;V;W] with the identities
            # X = Dx^-1 (V/U) Dx^-1 and
            # K = -Dr W U^-1 Dx^-1 (our convention,
            # labelled; MATLAB scaling is undocumented)
            U = np.eye(n)
            V = Dx @ X @ Dx
            W = -np.linalg.solve(Dr, K @ Dx) if m else \
                np.zeros((0, n))
        return struct_of({
            "Sx": sx.reshape(-1, 1),
            "Sr": sr.reshape(-1, 1),
            "U": U, "V": V, "W": W,
            "Report": sc(report)})

    def ham_basis(Ah, Qh, Gh, anti):
        n = Ah.shape[0]
        Ham = np.block([[Ah, Gh], [-Qh, -Ah.T]])
        w, V = np.linalg.eig(Ham)
        return Ham, w, V

    def icare_core(A, B, Q, R, S, E, G, anti=False):
        """(X,K,L,report); X None when no finite
        solution (report 2 or 3)."""
        n, m = A.shape[0], B.shape[1]
        if np.linalg.cond(E) > 1e14:
            err("icare", "E وارون‌پذیر لازم است (سند؛ "
                "مرز D1)")
        if m and np.linalg.cond(R) > 1e14:
            err("icare", "R وارون‌پذیر لازم است (سند)")
        Ei = np.linalg.inv(E)
        Ah = Ei @ A
        Bh = Ei @ B
        Gh = Ei @ G @ Ei.T
        if m:
            Ri = np.linalg.inv(R)
            Ah2 = Ah - Bh @ Ri @ S.T
            Qh = Q - S @ Ri @ S.T
            Gh2 = Gh - Bh @ Ri @ Bh.T
        else:
            Ah2, Qh, Gh2 = Ah, Q, Gh
        if n == 0:
            return (np.zeros((0, 0)), np.zeros((m, 0)),
                    np.zeros((0, 1), dtype=complex), 0)
        _Ham, w, V = ham_basis(Ah2, sym(Qh), sym(Gh2),
                               anti)
        tol = 1e-9 * max(1.0, float(np.max(np.abs(w))))
        axis = [i for i in range(2 * n)
                if abs(w[i].real) <= tol]
        if axis:
            sel = [i for i in range(2 * n)
                   if w[i].real < -tol] + axis
            sel = sel[:n] if len(sel) >= n else \
                sel + [i for i in range(2 * n)
                       if i not in sel][:n - len(sel)]
            L = np.asarray(sorted(
                (w[i] for i in sel),
                key=lambda z: (z.real, z.imag)),
                dtype=complex).reshape(-1, 1)
            return None, None, L, 3
        if anti:
            idx = [i for i in range(2 * n)
                   if w[i].real > tol]
        else:
            idx = [i for i in range(2 * n)
                   if w[i].real < -tol]
        if len(idx) != n:
            return None, None, eig_sorted(A, E), 2
        U = V[:, idx]
        U1, U2 = U[:n], U[n:]
        if np.linalg.cond(U1) > 1e14:
            L = np.asarray(sorted(
                (w[i] for i in idx),
                key=lambda z: (z.real, z.imag)),
                dtype=complex).reshape(-1, 1)
            return None, None, L, 2
        Y = np.linalg.solve(U1.T, U2.T).T
        if np.max(np.abs(Y.imag)) > 1e-6 * \
                (1 + np.max(np.abs(Y.real))):
            return None, None, eig_sorted(A, E), 2
        X = sym(Ei.T @ sym(Y.real) @ Ei)
        if not np.all(np.isfinite(X)):
            return None, None, eig_sorted(A, E), 2
        K = np.linalg.solve(R, B.T @ X @ E + S.T) \
            if m else np.zeros((0, n))
        L = eig_sorted(A + G @ X @ E - B @ K, E)
        # residual for Report 1 (poor accuracy)
        resid = A.T @ X @ E + E.T @ X @ A + \
            E.T @ X @ G @ X @ E + Q
        if m:
            resid = resid - (E.T @ X @ B + S) @ \
                np.linalg.solve(R, B.T @ X @ E + S.T)
        scale = max(1.0, float(np.linalg.norm(Q)),
                    float(np.linalg.norm(A.T @ X @ E)))
        report = 1 if float(np.linalg.norm(resid)) > \
            1e-8 * scale else 0
        return X, K, L, report

    def idare_core(A, B, Q, R, S, E, anti=False):
        n, m = A.shape[0], B.shape[1]
        if np.linalg.cond(E) > 1e14:
            err("idare", "E وارون‌پذیر لازم است (سند؛ "
                "مرز D1)")
        if m and np.linalg.cond(R) > 1e14:
            err("idare", "R وارون‌پذیر لازم است (سند)")
        Ei = np.linalg.inv(E)
        Ah = Ei @ A
        Qh = sym(Ei.T @ Q @ Ei)
        Sh = Ei.T @ S
        if n == 0:
            return (np.zeros((0, 0)), np.zeros((m, 0)),
                    np.zeros((0, 1), dtype=complex), 0)
        # symplectic pencil (gdare form) for axis check
        # and the anti-stabilizing subspace (QZ, so a
        # singular A is fine: D1)
        Hp = np.block([[Ah, np.zeros((n, n)), B],
                       [Qh, np.eye(n), -Sh],
                       [Sh.T, np.zeros((m, n)), R]])
        Jp = np.zeros((2 * n + m, 2 * n + m))
        Jp[:n, :n] = np.eye(n)
        Jp[n:2 * n, n:2 * n] = Ah.T
        if m:
            Jp[2 * n:, n:2 * n] = B.T
        from scipy.linalg import eig as geig
        w = geig(Hp, Jp, right=False)
        finite = w[np.isfinite(w)]
        tol = 1e-9
        if np.any(np.abs(np.abs(finite) - 1) <= tol):
            sel = [z for z in finite if abs(z) < 1 - tol]
            sel += [z for z in finite
                    if abs(abs(z) - 1) <= tol]
            sel = sel[:n]
            L = np.asarray(sorted(
                sel, key=lambda z: (z.real, z.imag)),
                dtype=complex).reshape(-1, 1)
            return None, None, L, 3
        if not anti:
            from scipy.linalg import solve_discrete_are
            try:
                X = sym(solve_discrete_are(Ah, B, Qh, R,
                                           s=Sh))
            except Exception:
                return None, None, eig_sorted(A, E), 2
        else:
            w2, V = geig(Hp, Jp)
            idx = [i for i in range(len(w2))
                   if not np.isnan(w2[i])
                   and abs(w2[i]) > 1 + tol]
            # drop algebraic infinite eigenvalues
            # (U component ~0) beyond the n-dim
            # anti-stable subspace
            while len(idx) > n:
                infs = [i for i in idx
                        if not np.isfinite(w2[i])]
                if not infs:
                    break
                drop = min(
                    infs,
                    key=lambda i: float(
                        np.linalg.norm(V[:n, i])))
                idx.remove(drop)
            if len(idx) != n:
                return None, None, eig_sorted(A, E), 2
            U = V[:, idx]
            U1, U2 = U[:n], U[n:2 * n]
            if np.linalg.cond(U1) > 1e14:
                return None, None, eig_sorted(A, E), 2
            X = -np.linalg.solve(U1.T, U2.T).T
            if np.max(np.abs(X.imag)) > 1e-6 * \
                    (1 + np.max(np.abs(X.real))):
                return None, None, eig_sorted(A, E), 2
            X = sym(X.real)
        if not np.all(np.isfinite(X)):
            return None, None, eig_sorted(A, E), 2
        K = np.linalg.solve(R + B.T @ X @ B,
                            B.T @ X @ Ah + Sh.T) \
            if m else np.zeros((0, n))
        L = eig_sorted(A - B @ K, E)
        resid = Ah.T @ X @ Ah - X + Qh
        if m:
            resid = resid - (Ah.T @ X @ B + Sh) @ \
                np.linalg.solve(
                    R + B.T @ X @ B, B.T @ X @ Ah + Sh.T)
        scale = max(1.0, float(np.linalg.norm(Qh)),
                    float(np.linalg.norm(X)))
        report = 1 if float(np.linalg.norm(resid)) > \
            1e-8 * scale else 0
        return X, K, L, report

    def riccati_solve(name, a, with_g):
        A, B, Q, R, S, E, G, anti, noscaling = \
            riccati_args(name, a, with_g)
        n, m = A.shape[0], B.shape[1]
        # singular pencil [B;S;R] (Report 4, R2024a)
        if m:
            stack = np.vstack([B, S, R])
            if np.linalg.matrix_rank(stack) < m:
                info = riccati_info(A, B, Q, R, S, E, G,
                                    None, None,
                                    noscaling, 4)
                return empty(), empty(), \
                    np.full((n, 1), np.nan), info
        if with_g:
            X, K, L, report = icare_core(A, B, Q, R, S,
                                         E, G, anti)
        else:
            X, K, L, report = idare_core(A, B, Q, R, S,
                                         E, anti)
        info = riccati_info(A, B, Q, R, S, E, G, X, K,
                            noscaling, report)
        if X is None:
            return empty(), empty(), L, info
        return X, K, L, info

    def b_icare(it, a):
        return multi_out(it, list(riccati_solve(
            "icare", a, True)))

    def b_idare(it, a):
        return multi_out(it, list(riccati_solve(
            "idare", a, False)))

    # ---------- D2: gcare / gdare factor ----------
    def factor_form(name, a):
        a = list(a)
        if not a or text_of(a[-1]) is None or \
                text_of(a[-1]).strip().lower() != "factor":
            return None
        base = call_orig(name, a[:-1], 3)
        X, L, report = base[0], base[1], \
            float(np.asarray(base[2], dtype=float)
                  .ravel()[0])
        if report != 0 or np.asarray(X).size == 0:
            return [empty(), empty(), empty(), empty()]
        X = np.asarray(X, dtype=float)
        n = X.shape[0]
        d = pow10_scale(np.sqrt(np.abs(np.diag(X))))
        D = np.diag(d)
        X1 = D.copy()
        X2 = np.linalg.solve(D, X)
        # documented identity X = D*(X2/X1)*D exactly
        return [X1, X2, D, L]

    def b_gcare(it, a):
        f = factor_form("gcare", a)
        if f is not None:
            return multi_out(it, f)
        return ORIG["gcare"](it, a)

    def b_gdare(it, a):
        f = factor_form("gdare", a)
        if f is not None:
            return multi_out(it, f)
        return ORIG["gdare"](it, a)

    # ---------- D3: lqgreg / lqgtrack ----------
    def kest_parts(name, kest, k):
        p = sys_parts(name, kest)
        Ak, Bk, Ck, Dk = p["A"], p["B"], p["C"], p["D"]
        nx = Ak.shape[0]
        K = mat(name, k, "k")
        # state-estimate output rows: named x/xhat rows
        # when OutputName is present, else the first nx
        # (kalman returns [xhat;yhat]: documented)
        _ins, outs = channel_names(p)
        named = [i for i, nm in enumerate(outs)
                 if re.fullmatch(r"x\d*|xhat\d*", nm or "")]
        rows = named if len(named) == nx else \
            list(range(nx))
        return p, Ak, Bk, Ck[rows], Dk[rows], nx, K

    def parse_controls(name, rest, nu_k):
        controls = None
        dof = "2dof"
        for v in rest:
            t = text_of(v)
            if t is not None:
                dof = text(name, v, "dof",
                           ["1dof", "2dof"])
            else:
                c = mat(name, v, "controls").ravel()
                controls = [int(x) - 1 for x in c]
                if any(x < 0 or x >= nu_k
                       for x in controls):
                    err(name, "controls بیرون بازه است")
        return dof, controls

    def kest_channels(name, Bk, Ck_full_rows, nu, ny,
                      controls):
        """Split kest inputs into control u, known Ud
        and measurement y (last ny of the rest)."""
        if controls is None:
            controls = list(range(nu))
        if len(controls) != nu:
            err(name, "controls شمار nu دارد")
        rest = [j for j in range(Bk.shape[1])
                if j not in controls]
        if len(rest) < ny:
            err(name, "کانال‌های اندازه‌گیری kest "
                "شمار ny دارند")
        meas = rest[len(rest) - ny:] if ny else []
        ud = rest[:len(rest) - ny] if ny else rest
        return controls, ud, meas

    def estimator_type(p, Dk):
        if p["Ts"] == 0:
            return "continuous"
        return "current" if np.any(np.abs(Dk) > 0) \
            else "delayed"

    def b_lqgreg(it, a):
        need("lqgreg", a, 2, 3)
        p0 = sys_parts("lqgreg", a[0])
        p, Ak, Bk, Ck, Dk, nx, K = kest_parts(
            "lqgreg", a[0], a[1])
        nu = K.shape[0]
        if K.shape[1] != nx:
            err("lqgreg", "k اندازهٔ nu×nx دارد")
        _dof, controls = parse_controls(
            "lqgreg", a[2:], Bk.shape[1])
        ny = max(0, p0["C"].shape[0] - nx)
        if controls is None and \
                Bk.shape[1] - nu < ny:
            ny = Bk.shape[1] - nu
        controls, ud, meas = kest_channels(
            "lqgreg", Bk, Ck, nu, ny, controls)
        Bu, Bud, By = Bk[:, controls], Bk[:, ud], \
            Bk[:, meas]
        Du, Dud, Dy = Dk[:, controls], Dk[:, ud], \
            Dk[:, meas]
        M = np.eye(nu) + K @ Du
        MinvK = np.linalg.solve(M, K)
        Areg = Ak - Bu @ MinvK @ Ck
        # inputs [Ud;y]
        Breg = np.hstack([
            Bud - Bu @ MinvK @ Dud,
            By - Bu @ MinvK @ Dy])
        Creg = -MinvK @ Ck
        Dreg = -MinvK @ np.hstack([Dud, Dy])
        in_names = [f"Ud{i + 1}" for i in range(len(ud))] \
            + [f"y{i + 1}" for i in range(len(meas))]
        return make_sys(Areg, Breg, Creg, Dreg, p["Ts"],
                        {"Type": "lqgreg",
                         "EstimatorType":
                             estimator_type(p, Dk)},
                        in_names, ["u"] * nu)

    def b_lqgtrack(it, a):
        need("lqgtrack", a, 2, 4)
        p, Ak, Bk, Ck, Dk, nx, K = kest_parts(
            "lqgtrack", a[0], a[1])
        nu = K.shape[0]
        ny = K.shape[1] - nx
        if ny <= 0:
            err("lqgtrack", "k اندازهٔ nu×(nx+ny) دارد")
        dof, controls = parse_controls(
            "lqgtrack", a[2:], Bk.shape[1])
        controls, ud, meas = kest_channels(
            "lqgtrack", Bk, Ck, nu, ny, controls)
        Kx, Ki = K[:, :nx], K[:, nx:]
        Bu, Bud, By = Bk[:, controls], Bk[:, ud], \
            Bk[:, meas]
        Du, Dud, Dy = Dk[:, controls], Dk[:, ud], \
            Dk[:, meas]
        ts = p["Ts"]
        nud = len(ud)
        # inputs w: [Ud;r;y] (2dof) or [Ud;e] (1dof,
        # estimator measurement y=-e: D3 remainder)
        if dof == "2dof":
            Ey = np.hstack([np.zeros((ny, nud + ny)),
                            np.eye(ny)])
            Ee = np.hstack([np.zeros((ny, nud)),
                            np.eye(ny), -np.eye(ny)])
            in_names = [f"Ud{i + 1}" for i in range(nud)] \
                + [f"r{i + 1}" for i in range(ny)] \
                + [f"y{i + 1}" for i in range(ny)]
        else:
            Ey = np.hstack([np.zeros((ny, nud)),
                            -np.eye(ny)])
            Ee = np.hstack([np.zeros((ny, nud)),
                            np.eye(ny)])
            in_names = [f"Ud{i + 1}" for i in range(nud)] \
                + [f"e{i + 1}" for i in range(ny)]
        nw = Ey.shape[1]
        Eud = np.hstack([np.eye(nud),
                         np.zeros((nud, nw - nud))]) \
            if nud else np.zeros((0, nw))
        M = np.eye(nu) + Kx @ Du
        Minv = np.linalg.inv(M)
        A11 = Ak - Bu @ Minv @ Kx @ Ck
        A12 = -Bu @ Minv @ Ki
        B1 = Bud @ Eud + By @ Ey - \
            Bu @ Minv @ Kx @ (Dud @ Eud + Dy @ Ey)
        if ts == 0:
            A22 = np.zeros((ny, ny))
            B2 = Ee
        else:
            A22 = np.eye(ny)
            B2 = ts * Ee
        Areg = np.block([[A11, A12],
                         [np.zeros((ny, nx)), A22]])
        Breg = np.vstack([B1, B2])
        Creg = np.hstack([-Minv @ Kx @ Ck, -Minv @ Ki])
        Dreg = -Minv @ Kx @ (Dud @ Eud + Dy @ Ey)
        return make_sys(Areg, Breg, Creg, Dreg, ts,
                        {"Type": "lqgtrack",
                         "EstimatorType":
                             estimator_type(p, Dk)},
                        in_names, ["u"] * nu)

    # ---------- D4: delay2z ----------
    def shift_augment(A, B, C, D, kin, kout):
        n = A.shape[0]
        ny, nu = D.shape
        total_in = sum(kin)
        A2 = np.zeros((n + total_in, n + total_in))
        B2 = np.zeros((n + total_in, nu))
        A2[:n, :n] = A
        C2 = np.zeros((ny, n + total_in))
        C2[:, :n] = C
        D2 = D.copy()
        off = n
        for j in range(nu):
            k = kin[j]
            if k == 0:
                B2[:n, j] = B[:, j]
                continue
            A2[:n, off + k - 1] += B[:, j]
            C2[:, off + k - 1] += D[:, j]
            D2[:, j] = 0
            B2[off, j] = 1.0
            for i in range(1, k):
                A2[off + i, off + i - 1] = 1.0
            off += k
        A, B, C, D = A2, B2, C2, D2
        n = A.shape[0]
        total_out = sum(kout)
        A3 = np.zeros((n + total_out, n + total_out))
        B3 = np.zeros((n + total_out, nu))
        C3 = np.zeros((ny, n + total_out))
        D3 = D.copy()
        A3[:n, :n] = A
        B3[:n] = B
        off = n
        for i in range(ny):
            k = kout[i]
            if k == 0:
                C3[i, :n] = C[i]
                continue
            A3[off, :n] = C[i]
            B3[off] = D[i]
            D3[i] = 0
            C3[i, off + k - 1] = 1.0
            for t in range(1, k):
                A3[off + t, off + t - 1] = 1.0
            off += k
        return A3, B3, C3, D3

    def pair_delay_augment(A, B, C, D, K):
        """Per-I/O-pair delays K[i,j] (steps): replicate
        the plant state per output row; transfer exact."""
        n = A.shape[0]
        ny, nu = D.shape
        chains = [(i, j, int(K[i, j]))
                  for i in range(ny) for j in range(nu)
                  if K[i, j] > 0]
        total_chain = sum(k for _i, _j, k in chains)
        N = ny * n + total_chain
        A2 = np.zeros((N, N))
        B2 = np.zeros((N, nu))
        C2 = np.zeros((ny, N))
        D2 = np.zeros((ny, nu))
        for i in range(ny):
            A2[i * n:(i + 1) * n, i * n:(i + 1) * n] = A
            C2[i, i * n:(i + 1) * n] = C[i]
        off = ny * n
        chain_last = {}
        for i, j, k in chains:
            chain_last[(i, j)] = off + k - 1
            B2[off, j] = 1.0
            for t in range(1, k):
                A2[off + t, off + t - 1] = 1.0
            off += k
        for i in range(ny):
            for j in range(nu):
                if K[i, j] == 0:
                    B2[i * n:(i + 1) * n, j] += B[:, j]
                    D2[i, j] += D[i, j]
                else:
                    last = chain_last[(i, j)]
                    A2[i * n:(i + 1) * n, last] += B[:, j]
                    C2[i, last] += D[i, j]
        return A2, B2, C2, D2

    def fold_zero_internal(A, B1, B2, C1, C2, D11, D12,
                           D21, D22, tau):
        """Fold zero internal-delay channels (w=z)
        algebraically; returns reduced delay model with
        only positive delays (D4)."""
        zero = [i for i, t in enumerate(tau) if t == 0]
        pos = [i for i, t in enumerate(tau) if t > 0]
        if not zero:
            return A, B1, B2, C1, C2, D11, D12, D21, \
                D22, tau
        M = np.eye(len(zero)) - D11[np.ix_(zero, zero)]
        if np.linalg.cond(M) > 1e14:
            err("delay2z", "حلقهٔ جبری تأخیر درونی صفر "
                "تکین است")
        Minv = np.linalg.inv(M)
        # w0 = Minv(C1_0 x + D11_0p w_p + D12_0 u)
        A_n = A + B1[:, zero] @ Minv @ C1[zero]
        B1_n = B1[:, pos] + B1[:, zero] @ Minv @ \
            D11[np.ix_(zero, pos)]
        B2_n = B2 + B1[:, zero] @ Minv @ D12[zero]
        C1_n = C1[pos] + D11[np.ix_(pos, zero)] @ \
            Minv @ C1[zero]
        D11_n = D11[np.ix_(pos, pos)] + \
            D11[np.ix_(pos, zero)] @ Minv @ \
            D11[np.ix_(zero, pos)]
        D12_n = D12[pos] + D11[np.ix_(pos, zero)] @ \
            Minv @ D12[zero]
        C2_n = C2 + D21[:, zero] @ Minv @ C1[zero]
        D21_n = D21[:, pos] + D21[:, zero] @ Minv @ \
            D11[np.ix_(zero, pos)]
        D22_n = D22 + D21[:, zero] @ Minv @ D12[zero]
        return A_n, B1_n, B2_n, C1_n, C2_n, D11_n, \
            D12_n, D21_n, D22_n, tau[pos]

    def b_delay2z(it, a):
        need("delay2z", a, 1, 1)
        d0 = sdict(a[0])
        # FRD form: absorb delays into phase (D4)
        if d0 is not None and "ResponseData" in d0 and \
                "Frequency" in d0:
            resp = np.asarray(d0["ResponseData"],
                              dtype=complex)
            freq = np.asarray(d0["Frequency"],
                              dtype=float).ravel()
            ts = scalar("delay2z", d0["Ts"], "Ts",
                        nonnegative=True) \
                if "Ts" in d0 else 0.0
            kin = delay_vec("delay2z", d0, "InputDelay", 1)
            kout = delay_vec("delay2z", d0,
                             "OutputDelay", 1)
            io = mat("delay2z", d0["ioDelay"], "ioDelay") \
                if "ioDelay" in d0 else np.zeros((1, 1))
            tau = float(kout[0] + kin[0] + io.ravel()[0]) \
                if io.size == 1 else None
            if resp.ndim == 3:
                ny, nu, nw = resp.shape
                kin_v = delay_vec("delay2z", d0,
                                  "InputDelay", nu)
                kout_v = delay_vec("delay2z", d0,
                                   "OutputDelay", ny)
                io_m = io if io.shape == (ny, nu) else \
                    np.zeros((ny, nu))
                for i in range(ny):
                    for j in range(nu):
                        t_ij = kout_v[i] + kin_v[j] + \
                            io_m[i, j]
                        resp[i, j, :] = resp[i, j, :] * \
                            np.exp(-1j * freq * t_ij)
            else:
                if tau is None:
                    err("delay2z", "ioDelay ماتریسی برای "
                        "FRD چندورودی لازم است")
                phase = np.exp(-1j * freq * tau)
                if resp.shape[0] == freq.size:
                    resp = resp * phase.reshape(-1, 1)
                elif resp.shape[1] == freq.size:
                    resp = resp * phase.reshape(1, -1)
                else:
                    err("delay2z", "ابعاد ResponseData با "
                        "Frequency نمی‌خواند")
            out = dict(d0)
            out["ResponseData"] = resp
            for key in ("InputDelay", "OutputDelay",
                        "ioDelay", "InternalDelay"):
                if key in out:
                    out[key] = np.zeros_like(
                        np.asarray(out[key], dtype=float))
            return struct_of(out)
        p = sys_parts("delay2z", a[0])
        ts = p["Ts"]
        if ts <= 0:
            err("delay2z", "مدل گسسته یا FRD لازم است")
        d = p["raw"]
        ny, nu = p["D"].shape
        kin_s = delay_vec("delay2z", d, "InputDelay", nu)
        kout_s = delay_vec("delay2z", d, "OutputDelay",
                           ny)
        io_m = np.zeros((ny, nu))
        if "ioDelay" in d:
            io = mat("delay2z", d["ioDelay"], "ioDelay")
            if io.shape == (1, 1):
                io_m[:] = io.ravel()[0]
            elif io.shape == (ny, nu):
                io_m = io
            else:
                err("delay2z", "ioDelay اندازهٔ ny×nu دارد")

        def steps(vals):
            out = []
            for v in np.asarray(vals, dtype=float).ravel():
                k = v / ts
                if abs(k - round(k)) > 1e-6 or k < 0:
                    err("delay2z", "تأخیر مضرب صحیح Ts "
                        "است (واحد ثانیه، مرز D4)")
                out.append(int(round(k)))
            return out

        A, B, C, D = p["A"], p["B"], p["C"], p["D"]
        tau = delay_vec("delay2z", d, "InternalDelay", 0) \
            if "InternalDelay" in d else np.zeros(0)
        if tau.size and np.any(tau > 0):
            if "B1" not in d:
                err("delay2z", "تأخیر درونی بی‌مدل تأخیر "
                    "پشتیبانی نمی‌شود (مرز D4)")
            B1 = mat("delay2z", d["B1"], "B1")
            B2 = mat("delay2z", d["B2"], "B2")
            C1 = mat("delay2z", d["C1"], "C1")
            C2 = mat("delay2z", d["C2"], "C2")
            D11 = mat("delay2z", d["D11"], "D11")
            D12 = mat("delay2z", d["D12"], "D12")
            D21 = mat("delay2z", d["D21"], "D21")
            D22 = mat("delay2z", d["D22"], "D22")
            A_h = mat("delay2z", d["DelayA"], "A") \
                if "DelayA" in d else A
            (A_h, B1, B2, C1, C2, D11, D12, D21, D22,
             tau_p) = fold_zero_internal(
                A_h, B1, B2, C1, C2, D11, D12, D21, D22,
                tau)
            if tau_p.size == 0:
                A, B, C, D = A_h, B2, C2, D22
            else:
                ktau = steps(tau_p)
                nz = len(ktau)
                total = sum(ktau)
                n0 = A_h.shape[0]
                A2 = np.zeros((n0 + total, n0 + total))
                B2m = np.zeros((n0 + total, nu))
                C2m = np.zeros((ny, n0 + total))
                D2m = D22.copy()
                A2[:n0, :n0] = A_h
                B2m[:n0] = B2
                C2m[:, :n0] = C2
                off = n0
                lasts = []
                for i in range(nz):
                    lasts.append(off + ktau[i] - 1)
                    off += ktau[i]
                off = n0
                for i in range(nz):
                    k = ktau[i]
                    A2[:n0, lasts[i]] += B1[:, i]
                    C2m[:, lasts[i]] += D21[:, i]
                    A2[off, :n0] = C1[i]
                    B2m[off] = D12[i]
                    for j in range(nz):
                        A2[off, lasts[j]] += D11[i, j]
                    for t in range(1, k):
                        A2[off + t, off + t - 1] = 1.0
                    off += k
                A, B, C, D = A2, B2m, C2m, D2m
        elif tau.size:
            # all-zero internal delays: zero-delay model
            pass
        kin, kout = steps(kin_s), steps(kout_s)
        if np.any(io_m != 0):
            K = np.zeros((ny, nu), dtype=int)
            for i in range(ny):
                for j in range(nu):
                    K[i, j] = kin[j] + kout[i] + \
                        steps([io_m[i, j]])[0]
            A, B, C, D = pair_delay_augment(A, B, C, D, K)
        else:
            A, B, C, D = shift_augment(A, B, C, D, kin,
                                       kout)
        in_names = names_of(d.get("InputName"), nu) \
            if "InputName" in d else None
        out_names = names_of(d.get("OutputName"), ny) \
            if "OutputName" in d else None
        return make_sys(A, B, C, D, ts, {},
                        in_names, out_names)

    # ---------- D5: blocks / genmat / genss ----------
    def b_realp(it, a):
        need("realp", a, 1, 2)
        name = text("realp", a[0], "name")
        val = np.array([[1.0]])
        if len(a) == 2:
            val = mat("realp", a[1], "value")
        return struct_of({
            "Name": name, "Value": val,
            "Minimum": np.full(val.shape, -np.inf),
            "Maximum": np.full(val.shape, np.inf),
            "Free": np.ones(val.shape),
            "Scale": sc(1), "Type": "realp",
            "A": empty(), "B": np.zeros((0, val.shape[1])),
            "C": np.zeros((val.shape[0], 0)), "D": val,
            "Ts": sc(0)})

    def b_genmat(it, a):
        need("genmat", a, 1, 1)
        got = operand_expr("genmat", a[0])
        if got is None:
            err("genmat", "عدد یا realp یا genmat لازم است")
        node, blocks, _val = got
        return make_genmat(node, blocks)

    def sys_expr_struct(node):
        op = node[0]
        d = {"Op": op}
        if op == "const":
            A, B, C, D, ts = node[1]
            d.update({"A": A, "B": B, "C": C, "D": D,
                      "Ts": sc(ts)})
        elif op == "block":
            d["Name"] = node[1]
        elif op == "matsys":
            _A, _B, _C, _D, ts = node[1]
            d["Ts"] = sc(ts)
            for key, sub in zip(
                    ("ExprA", "ExprB", "ExprC", "ExprD"),
                    node[2]):
                d[key] = expr_struct(sub)
        elif op in ("add", "sub", "mul", "div", "ldiv"):
            d["Left"] = sys_expr_struct(node[1])
            d["Right"] = sys_expr_struct(node[2])
        elif op == "feedback":
            d["Left"] = sys_expr_struct(node[1])
            d["Right"] = sys_expr_struct(node[2])
            d["Value"] = sc(node[3])
        elif op == "neg":
            d["Left"] = sys_expr_struct(node[1])
        return struct_of(d)

    def sys_expr_node(v):
        d = sdict(v)
        if d is None or "Op" not in d:
            return None
        op = d["Op"]
        if op == "const":
            return ("const", (
                mat("sys", d["A"], "A"),
                mat("sys", d["B"], "B"),
                mat("sys", d["C"], "C"),
                mat("sys", d["D"], "D"),
                scalar("sys", d["Ts"], "Ts",
                       nonnegative=True)))
        if op == "block":
            return ("block", text_of(d["Name"]) or "")
        if op == "matsys":
            ts = scalar("sys", d["Ts"], "Ts",
                        nonnegative=True)
            subs = [expr_node(d[k]) for k in
                    ("ExprA", "ExprB", "ExprC", "ExprD")]
            return ("matsys", (None, None, None, None, ts),
                    subs)
        if op in ("add", "sub", "mul", "div", "ldiv"):
            return (op, sys_expr_node(d["Left"]),
                    sys_expr_node(d["Right"]))
        if op == "feedback":
            return ("feedback", sys_expr_node(d["Left"]),
                    sys_expr_node(d["Right"]),
                    float(np.asarray(d["Value"],
                                     dtype=float).ravel()[0]))
        if op == "neg":
            return ("neg", sys_expr_node(d["Left"]))
        return None

    def abcd_parallel(x, y, sign=1.0):
        A1, B1, C1, D1, ts = x
        A2, B2, C2, D2, _ts = y
        n1, n2 = A1.shape[0], A2.shape[0]
        A = np.zeros((n1 + n2, n1 + n2))
        A[:n1, :n1] = A1
        A[n1:, n1:] = A2
        B = np.vstack([B1, B2])
        C = np.hstack([C1, sign * C2])
        D = D1 + sign * D2
        return A, B, C, D, ts

    def abcd_series(x, y):
        """y after x: y*x."""
        A1, B1, C1, D1, ts = x
        A2, B2, C2, D2, _ts = y
        n1, n2 = A1.shape[0], A2.shape[0]
        A = np.zeros((n1 + n2, n1 + n2))
        A[:n1, :n1] = A1
        A[n1:, :n1] = B2 @ C1
        A[n1:, n1:] = A2
        B = np.vstack([B1, B2 @ D1])
        C = np.hstack([D2 @ C1, C2])
        D = D2 @ D1
        return A, B, C, D, ts

    def abcd_inverse(x):
        A, B, C, D, ts = x
        if D.shape[0] != D.shape[1] or \
                np.linalg.cond(D) > 1e14:
            err("sys", "وارون مدل D وارون‌پذیر می‌خواهد")
        Di = np.linalg.inv(D)
        return (A - B @ Di @ C, B @ Di, -Di @ C, Di, ts)

    def abcd_feedback(x, y, sign=-1.0):
        """x with feedback y: u = r + sign*y_out."""
        A1, B1, C1, D1, ts = x
        A2, B2, C2, D2, _ts = y
        n1, n2 = A1.shape[0], A2.shape[0]
        # e = r + sign*(C2 x2 + D2 (C1 x1 + D1 e))
        M = np.eye(D1.shape[1]) - sign * D2 @ D1
        if np.linalg.cond(M) > 1e14:
            err("feedback", "حلقهٔ جبری تکین است")
        Minv = np.linalg.inv(M)
        # e = Minv r + sign Minv D2 C1 x1
        #     + sign Minv C2 x2
        E1 = sign * Minv @ D2 @ C1
        E2 = sign * Minv @ C2
        A = np.zeros((n1 + n2, n1 + n2))
        A[:n1, :n1] = A1 + B1 @ E1
        A[:n1, n1:] = B1 @ E2
        A[n1:, :n1] = B2 @ (C1 + D1 @ E1)
        A[n1:, n1:] = A2 + B2 @ D1 @ E2
        B = np.vstack([B1 @ Minv, B2 @ D1 @ Minv])
        C = np.hstack([C1 + D1 @ E1, D1 @ E2])
        D = D1 @ Minv
        return A, B, C, D, ts

    def sys_expr_eval(name, node, blocks):
        op = node[0]
        if op == "const":
            return node[1]
        if op == "block":
            if node[1] not in blocks:
                err(name, f"بلوک {node[1]} یافت نشد")
            p = sys_parts(name, blocks[node[1]])
            return p["A"], p["B"], p["C"], p["D"], p["Ts"]
        if op == "matsys":
            ts = node[1][4]
            A, B, C, D = [expr_eval(name, sub, blocks)
                          for sub in node[2]]
            if A.size == 0:
                A = np.zeros((0, 0))
            n = A.shape[0]
            if B.size == 0:
                B = np.zeros((n, D.shape[1]))
            if C.size == 0:
                C = np.zeros((D.shape[0], n))
            return A, B, C, D, ts
        if op == "neg":
            A, B, C, D, ts = sys_expr_eval(name, node[1],
                                           blocks)
            return A, B, -C, -D, ts
        x = sys_expr_eval(name, node[1], blocks)
        y = sys_expr_eval(name, node[2], blocks)
        if op == "add":
            return abcd_parallel(x, y, 1.0)
        if op == "sub":
            return abcd_parallel(x, y, -1.0)
        if op == "mul":
            return abcd_series(x, y)
        if op == "div":
            return abcd_series(abcd_inverse(y), x)
        if op == "ldiv":
            return abcd_series(y, abcd_inverse(x))
        if op == "feedback":
            return abcd_feedback(x, y, node[3])
        err(name, f"عملگر {op} در عبارت سامانه نیست")

    def operand_sys_expr(name, v):
        """(node, blocks) for genss/tunable/AP/sys."""
        d = sdict(v)
        if d is not None and "SysExpr" in d:
            node = sys_expr_node(d["SysExpr"])
            if node is not None:
                return node, blocks_dict(v)
        if d is not None and d.get("Type") in (
                "tunableSS", "AnalysisPoint"):
            nm = text_of(d["Name"]) or "block"
            return ("block", nm), {nm: v}
        if d is not None and d.get("Type") == "realp":
            nm = text_of(d["Name"]) or "block"
            return ("block", nm), {nm: v}
        p = sys_parts(name, v)
        return ("const", (p["A"], p["B"], p["C"],
                          p["D"], p["Ts"])), blocks_dict(v)

    def make_genss_from_expr(node, blocks, in_names=None,
                             out_names=None, extra=None):
        A, B, C, D, ts = sys_expr_eval("genss", node,
                                       blocks)
        ex = {"Type": "genss",
              "Blocks": struct_of(blocks) if blocks
              else struct_of({}),
              "SysExpr": sys_expr_struct(node)}
        if extra:
            ex.update(extra)
        return make_sys(A, B, C, D, ts, ex,
                        in_names, out_names)

    def b_genss(it, a):
        need("genss", a, 1)
        i = 0
        while i < len(a) and text_of(a[i]) is None:
            i += 1
        pos, rest = a[:i], a[i:]
        opts = nv_pairs("genss", rest,
                        ["InputName", "OutputName",
                         "InputDelay", "OutputDelay",
                         "Ts", "Name"])
        if len(pos) == 1:
            node, blocks = operand_sys_expr("genss",
                                            pos[0])
            p = sys_parts("genss", pos[0])
            ts = p["Ts"]
            raw = p["raw"]
            ny, nu = p["D"].shape
            in_names = names_of(opts.get("InputName"), nu) \
                if "InputName" in opts else \
                (names_of(raw.get("InputName"), nu)
                 if "InputName" in raw else None)
            out_names = names_of(
                opts.get("OutputName"), ny) \
                if "OutputName" in opts else \
                (names_of(raw.get("OutputName"), ny)
                 if "OutputName" in raw else None)
            extra = {}
            for k in ("InputDelay", "OutputDelay",
                      "Name", "AnalysisPoints",
                      "InternalDelay"):
                if k in opts:
                    extra[k] = opts[k]
                elif k in raw:
                    extra[k] = raw[k]
            if "Ts" in opts:
                ts = scalar("genss", opts["Ts"], "Ts",
                            nonnegative=True)
                # rebuild const node with new Ts
                A, B, C, D, _t = sys_expr_eval(
                    "genss", node, blocks)
                node = ("const", (A, B, C, D, ts))
            return make_genss_from_expr(
                node, blocks, in_names, out_names, extra)
        if len(pos) in (4, 5):
            subs, blocks = [], {}
            for v in pos[:4]:
                got = operand_expr("genss", v)
                if got is None:
                    err("genss", "ماتریس یا genmat لازم است")
                subs.append(got[0])
                blocks.update(got[1])
            ts = scalar("genss", pos[4], "Ts",
                        nonnegative=True) \
                if len(pos) == 5 else 0.0
            if "Ts" in opts:
                ts = scalar("genss", opts["Ts"], "Ts",
                            nonnegative=True)
            node = ("matsys", (None, None, None, None, ts),
                    subs)
            A, B, C, D, _t = sys_expr_eval("genss", node,
                                           blocks)
            ny, nu = D.shape
            in_names = names_of(opts.get("InputName"), nu) \
                if "InputName" in opts else None
            out_names = names_of(
                opts.get("OutputName"), ny) \
                if "OutputName" in opts else None
            extra = {k: opts[k] for k in
                     ("InputDelay", "OutputDelay", "Name")
                     if k in opts}
            return make_genss_from_expr(
                node, blocks, in_names, out_names, extra)
        err("genss", "صورت genss(sys) یا "
            "genss(A,B,C,D[,Ts]) است")

    def b_tunabless(it, a):
        need("tunableSS", a, 2, 6)
        name = text("tunableSS", a[0], "name")
        rest = list(a[1:])
        astruct = "full"
        if rest and text_of(rest[-1]) is not None:
            astruct = text("tunableSS", rest.pop(),
                           "Astruct",
                           ["full", "tridiag",
                            "companion"])
        ts = 0.0
        if len(rest) == 1:
            p = sys_parts("tunableSS", rest[0])
            A, B, C, D, ts = p["A"], p["B"], p["C"], \
                p["D"], p["Ts"]
        elif len(rest) in (3, 4):
            nx = int(scalar("tunableSS", rest[0], "Nx",
                            nonnegative=True))
            ny = int(scalar("tunableSS", rest[1], "Ny",
                            nonnegative=True))
            nu = int(scalar("tunableSS", rest[2], "Nu",
                            nonnegative=True))
            if len(rest) == 4:
                ts = scalar("tunableSS", rest[3], "Ts",
                            nonnegative=True)
            # initial values unverified against live
            # MATLAB (D5 remainder, as in step 710)
            A = -np.eye(nx)
            if astruct == "companion" and nx:
                A = np.zeros((nx, nx))
                if nx > 1:
                    A[1:, :-1] = np.eye(nx - 1)
                A[:, -1] = -1.0
            B = np.ones((nx, nu))
            C = np.ones((ny, nx))
            D = np.zeros((ny, nu))
        else:
            err("tunableSS", "صورت (name,Nx,Ny,Nu[,Ts]) "
                "یا (name,sys) است")
        nx = A.shape[0]
        if astruct == "tridiag":
            mask = np.abs(np.subtract.outer(
                range(nx), range(nx))) <= 1
            A = A * mask
            afree = mask.astype(float)
        elif astruct == "companion":
            afree = np.zeros((nx, nx))
            if nx:
                afree[:, -1] = 1.0
        else:
            afree = np.ones((nx, nx))
        blk = make_sys(A, B, C, D, ts,
                       {"Name": name,
                        "Type": "tunableSS",
                        "Astruct": astruct,
                        "AFree": afree,
                        "BFree": np.ones(B.shape),
                        "CFree": np.ones(C.shape),
                        "DFree": np.ones(D.shape)})
        d = dict(sdict(blk))
        d["Blocks"] = struct_of({name: blk})
        return struct_of(d)

    # arithmetic hooks (D5)
    def is_block_operand(v):
        d = sdict(v)
        return d is not None and (
            d.get("Type") in ("realp", "genmat", "genss",
                              "tunableSS",
                              "AnalysisPoint")
            or "SysExpr" in d
            or (d.get("Type") is None and "Blocks" in d
                and isinstance(d["Blocks"], StructArray)
                and sdict(d["Blocks"])))

    def binop_hook(op, x, y):
        # genmat / realp arithmetic
        gx = operand_expr("genmat", x) \
            if is_block_operand(x) else None
        gy = operand_expr("genmat", y) \
            if is_block_operand(y) else None
        x_is_mat = gx is not None and sdict(x) is not None \
            and sdict(x).get("Type") in ("realp",
                                         "genmat")
        y_is_mat = gy is not None and sdict(y) is not None \
            and sdict(y).get("Type") in ("realp",
                                         "genmat")
        if x_is_mat or y_is_mat:
            other_sys = (is_block_operand(x) and not x_is_mat) \
                or (is_block_operand(y) and not y_is_mat)
            if not other_sys:
                if gx is None:
                    gx = operand_expr("genmat", x)
                if gy is None:
                    gy = operand_expr("genmat", y)
                if gx is None or gy is None:
                    err("genmat", "عملوند عددی یا realp "
                        "یا genmat لازم است")
                opmap = {"+": "add", "-": "sub",
                         "*": "mul", "/": "div",
                         "\\": "ldiv", ".*": "emul",
                         "./": "ediv", ".^": "epow"}
                if op == "^":
                    if gy[2].size != 1:
                        err("genmat", "توان اسکالر لازم است")
                    node = ("pow", gx[0],
                            float(gy[2].ravel()[0]))
                elif op in opmap:
                    node = (opmap[op], gx[0], gy[0])
                else:
                    err("genmat", f"عملگر {op} روی genmat "
                        "نیست")
                blocks = dict(gx[1])
                blocks.update(gy[1])
                return make_genmat(node, blocks)
        # genss / tunable system arithmetic
        if is_block_operand(x) or is_block_operand(y):
            if op not in ("+", "-", "*", "/", "\\"):
                if PREV_BINOP is not None:
                    return PREV_BINOP(op, x, y)
                return None
            nx_, bx = operand_sys_expr("genss", x)
            ny_, by = operand_sys_expr("genss", y)
            opmap = {"+": "add", "-": "sub", "*": "mul",
                     "/": "div", "\\": "ldiv"}
            node = (opmap[op], nx_, ny_)
            blocks = dict(bx)
            blocks.update(by)
            return make_genss_from_expr(node, blocks)
        if PREV_BINOP is not None:
            return PREV_BINOP(op, x, y)
        return None

    def unop_hook(op, v):
        d = sdict(v)
        if d is not None and d.get("Type") in (
                "realp", "genmat") and op in ("-", "+"):
            node, blocks, _val = operand_expr("genmat", v)
            if op == "-":
                node = ("neg", node)
            return make_genmat(node, blocks)
        if d is not None and is_block_operand(v) \
                and op in ("-", "+"):
            node, blocks = operand_sys_expr("genss", v)
            if op == "-":
                node = ("neg", node)
            return make_genss_from_expr(node, blocks)
        if PREV_UNOP is not None:
            return PREV_UNOP(op, v)
        return None

    def transpose_hook(v, conjugate):
        d = sdict(v)
        if d is not None and d.get("Type") in (
                "realp", "genmat"):
            node, blocks, _val = operand_expr("genmat", v)
            return make_genmat(("transpose", node),
                               blocks)
        if PREV_TRANSPOSE is not None:
            return PREV_TRANSPOSE(v, conjugate)
        return None

    _mr._SYS_BINOP_HOOK = binop_hook
    _mr._SYS_UNOP_HOOK = unop_hook
    _mr._FIXED_TRANSPOSE_HOOK = transpose_hook

    def cat_impl(name, dim, args):
        if not any(is_block_operand(v) and
                   sdict(v).get("Type") in
                   ("realp", "genmat") for v in args):
            return None
        nodes, blocks = [], {}
        for v in args:
            got = operand_expr(name, v)
            if got is None:
                err(name, "عملوند عددی یا realp یا genmat "
                    "لازم است")
            nodes.append(got[0])
            blocks.update(got[1])
        op = "hcat" if dim == 2 else "vcat"
        return make_genmat((op, nodes), blocks)

    def b_horzcat(it, a):
        out = cat_impl("horzcat", 2, a)
        return out if out is not None else \
            ORIG["horzcat"](it, a)

    def b_vertcat(it, a):
        out = cat_impl("vertcat", 1, a)
        return out if out is not None else \
            ORIG["vertcat"](it, a)

    def b_cat(it, a):
        if len(a) >= 2:
            dim = mat("cat", a[0], "dim")
            if dim.size == 1 and dim.ravel()[0] in (1, 2):
                out = cat_impl("cat", int(dim.ravel()[0]),
                               a[1:])
                if out is not None:
                    return out
        return ORIG["cat"](it, a)

    def coeff_exprs(name, v):
        """Coefficient vector as list of expr nodes."""
        d = sdict(v)
        if d is not None and d.get("Type") in (
                "realp", "genmat"):
            node, blocks, val = operand_expr(name, v)
            if val.shape[0] == 1 and val.shape[1] > 1:
                # split a row genmat into entries via
                # const/block structure when possible:
                # only hcat of scalars splits exactly
                if node[0] == "hcat":
                    return list(node[1]), blocks
                err(name, "بردار ضریب genmat باید با "
                    "horzcat ساخته شود (مرز D5)")
            return [node], blocks
        a = mat(name, v, "ضریب‌ها").ravel()
        return [("const", np.array([[x]])) for x in a], {}

    def b_tf(it, a):
        if any(is_block_operand(v) and
               sdict(v).get("Type") in ("realp", "genmat")
               for v in a[:2]):
            need("tf", a, 2)
            num_nodes, blocks = coeff_exprs("tf", a[0])
            den_nodes, b2 = coeff_exprs("tf", a[1])
            blocks.update(b2)
            ts = 0.0
            rest = list(a[2:])
            if rest and text_of(rest[0]) is None:
                ts = scalar("tf", rest.pop(0), "Ts",
                            nonnegative=True)
            opts = nv_pairs("tf", rest,
                            ["InputName", "OutputName",
                             "InputDelay", "OutputDelay"])
            # companion realization with expr entries:
            # A first row -den[1:]/den[0], B e1,
            # C num[1:]-num[0]*den[1:] (den[0]=1 scope)
            den_val = [float(expr_eval(
                "tf", nd, blocks).ravel()[0])
                for nd in den_nodes]
            if abs(den_val[0] - 1.0) > 1e-12:
                err("tf", "ضریب پیشروی مخرج genmat باید "
                    "۱ باشد (مرز D5)")
            n = len(den_nodes) - 1
            num_nodes = [("const", np.zeros((1, 1)))] * \
                max(0, n + 1 - len(num_nodes)) + num_nodes
            if len(num_nodes) > n + 1:
                err("tf", "مدل نامناسب است")
            zero = ("const", np.zeros((1, 1)))
            one = ("const", np.ones((1, 1)))
            if n == 0:
                A_node = ("const", np.zeros((0, 0)))
                B_node = ("const", np.zeros((0, 1)))
                C_node = ("const", np.zeros((1, 0)))
                D_node = num_nodes[0]
            else:
                a_rows = [[("neg", den_nodes[j + 1])
                           for j in range(n)]]
                for i in range(1, n):
                    row = [one if j == i - 1 else zero
                           for j in range(n)]
                    a_rows.append(row)
                A_node = ("vcat", [("hcat", r)
                                   for r in a_rows])
                B_node = ("vcat", [one] +
                          [zero] * (n - 1))
                c_nodes = []
                for j in range(n):
                    c_nodes.append((
                        "sub", num_nodes[j + 1],
                        ("mul", num_nodes[0],
                         den_nodes[j + 1])))
                C_node = ("hcat", c_nodes)
                D_node = num_nodes[0]
            node = ("matsys", (None, None, None, None, ts),
                    [A_node, B_node, C_node, D_node])
            extra = {k: opts[k] for k in
                     ("InputDelay", "OutputDelay")
                     if k in opts}
            in_names = names_of(opts.get("InputName"), 1) \
                if "InputName" in opts else None
            out_names = names_of(opts.get("OutputName"), 1) \
                if "OutputName" in opts else None
            return make_genss_from_expr(
                node, blocks, in_names, out_names, extra)
        return ORIG["tf"](it, a)

    def b_ss(it, a):
        if any(is_block_operand(v) and
               sdict(v).get("Type") in ("realp", "genmat")
               for v in a[:4]):
            # ss(A,B,C,D) with genmat entries -> genss
            return b_genss(it, a)
        return ORIG["ss"](it, a)

    def model_blocks_and_recompute(name, v, blocks):
        """Recompute a genmat/genss/connect model with
        the given block values."""
        d = sdict(v)
        if d is None:
            err(name, "مدل تعمیم‌یافته لازم است")
        if d.get("Type") == "genmat":
            return recompute_genmat(d, blocks)
        if "ConnectBlocks" in d:
            return connect_recompute(name, d, blocks)
        if "SysExpr" in d:
            node = sys_expr_node(d["SysExpr"])
            in_names = names_of(d.get("InputName"),
                                mat(name, d["D"], "D")
                                .shape[1]) \
                if "InputName" in d else None
            out_names = names_of(d.get("OutputName"),
                                 mat(name, d["D"], "D")
                                 .shape[0]) \
                if "OutputName" in d else None
            extra = {k: d[k] for k in
                     ("AnalysisPoints", "InputDelay",
                      "OutputDelay", "InternalDelay",
                      "Name") if k in d}
            return make_genss_from_expr(
                node, blocks, in_names, out_names, extra)
        if d.get("Type") in ("realp", "tunableSS",
                             "AnalysisPoint"):
            nm = text_of(d["Name"]) or "block"
            return blocks.get(nm, v)
        # plain sys with Blocks: numeric value as-is
        return v

    def block_values_from(name, src):
        """dict name->block struct from a struct of
        values/blocks or a model with Blocks."""
        d = sdict(src)
        if d is None:
            err(name, "ساختار مقدار بلوک‌ها لازم است")
        if "Blocks" in d and isinstance(d["Blocks"],
                                        StructArray):
            return blocks_dict(src)
        out = {}
        for k, val in d.items():
            if isinstance(val, StructArray):
                out[k] = val
            else:
                # numeric value -> realp-like block
                out[k] = struct_of({
                    "Name": k,
                    "Value": mat(name, val, k),
                    "Type": "realp",
                    "D": mat(name, val, k),
                    "A": empty(),
                    "B": np.zeros((0, mat(name, val, k)
                                   .shape[1])),
                    "C": np.zeros((mat(name, val, k)
                                   .shape[0], 0)),
                    "Ts": sc(0)})
        return out

    def b_getvalue(it, a):
        d = sdict(a[0]) if a else None
        if d is not None and (is_block_operand(a[0]) or
                              "Blocks" in d or
                              "SysExpr" in d or
                              "ConnectBlocks" in d):
            need("getValue", a, 1, 2)
            blocks = blocks_dict(a[0])
            if d.get("Type") in ("realp", "tunableSS",
                                 "AnalysisPoint") and \
                    len(a) == 1:
                if d.get("Type") == "realp":
                    return mat("getValue", d["Value"],
                               "Value")
                p = sys_parts("getValue", a[0])
                return make_sys(p["A"], p["B"], p["C"],
                                p["D"], p["Ts"])
            if len(a) == 2:
                blocks.update(block_values_from(
                    "getValue", a[1]))
            out = model_blocks_and_recompute(
                "getValue", a[0], blocks)
            # numeric current value: strip Blocks/Expr
            od = sdict(out)
            if od is not None and \
                    od.get("Type") == "genmat":
                return mat("getValue", od["Value"],
                           "Value")
            if od is not None and "A" in od:
                p = sys_parts("getValue", out)
                in_names = names_of(
                    od.get("InputName"), p["D"].shape[1]) \
                    if "InputName" in od else None
                out_names = names_of(
                    od.get("OutputName"), p["D"].shape[0]) \
                    if "OutputName" in od else None
                return make_sys(p["A"], p["B"], p["C"],
                                p["D"], p["Ts"], {},
                                in_names, out_names)
            return out
        return ORIG["getValue"](it, a)

    def set_block_value_in(blocks, nm, val):
        blocks = dict(blocks)
        if isinstance(val, StructArray):
            blocks[nm] = val
            return blocks
        old = blocks.get(nm)
        od = sdict(old) if old is not None else None
        if od is not None and od.get("Type") == \
                "tunableSS":
            p = sys_parts("setBlockValue", val)
            nd = dict(od)
            nd.update({"A": p["A"], "B": p["B"],
                       "C": p["C"], "D": p["D"],
                       "Ts": sc(p["Ts"])})
            blocks[nm] = struct_of(nd)
            return blocks
        v = mat("setBlockValue", val, nm)
        if od is not None:
            nd = dict(od)
            nd["Value"] = v
            nd["D"] = v
            blocks[nm] = struct_of(nd)
        else:
            blocks[nm] = struct_of({
                "Name": nm, "Value": v, "Type": "realp",
                "D": v, "A": empty(),
                "B": np.zeros((0, v.shape[1])),
                "C": np.zeros((v.shape[0], 0)),
                "Ts": sc(0)})
        return blocks

    def b_setvalue(it, a):
        need("setValue", a, 2, 2)
        d = sdict(a[0])
        if d is None:
            err("setValue", "بلوک لازم است")
        if d.get("Type") == "realp":
            nd = dict(d)
            v = mat("setValue", a[1], "Value")
            nd["Value"] = v
            nd["D"] = v
            return struct_of(nd)
        if d.get("Type") in ("tunableSS",
                             "AnalysisPoint"):
            p = sys_parts("setValue", a[1])
            nd = dict(d)
            nd.update({"A": p["A"], "B": p["B"],
                       "C": p["C"], "D": p["D"],
                       "Ts": sc(p["Ts"])})
            return struct_of(nd)
        err("setValue", "بلوک قابل تنظیم لازم است")

    def b_getblockvalue(it, a):
        need("getBlockValue", a, 1, 2)
        blocks = blocks_dict(a[0])
        if len(a) == 2:
            names = name_list("getBlockValue", a[1])
        else:
            names = list(blocks.keys())
        out = {}
        for nm in names:
            if nm not in blocks:
                err("getBlockValue",
                    f"بلوک {nm} یافت نشد")
            blk = blocks[nm]
            bd = sdict(blk)
            if bd is not None and bd.get("Type") == \
                    "realp":
                out[nm] = mat("getBlockValue",
                              bd["Value"], "Value")
            else:
                p = sys_parts("getBlockValue", blk)
                out[nm] = make_sys(p["A"], p["B"], p["C"],
                                   p["D"], p["Ts"])
        return struct_of(out)

    def b_setblockvalue(it, a):
        need("setBlockValue", a, 2, 3)
        blocks = blocks_dict(a[0])
        if len(a) == 3:
            nm = text("setBlockValue", a[1], "name")
            blocks = set_block_value_in(blocks, nm, a[2])
        else:
            vals = block_values_from("setBlockValue",
                                     a[1])
            for nm, blk in vals.items():
                blocks = set_block_value_in(
                    blocks, nm, blk)
        return model_blocks_and_recompute(
            "setBlockValue", a[0], blocks)

    def b_replaceblock(it, a):
        need("replaceBlock", a, 2, 3)
        blocks = blocks_dict(a[0])
        if len(a) == 3:
            nm = text("replaceBlock", a[1], "name")
            blocks = set_block_value_in(blocks, nm, a[2])
        else:
            vals = block_values_from("replaceBlock",
                                     a[1])
            for nm, blk in vals.items():
                blocks = set_block_value_in(
                    blocks, nm, blk)
        return model_blocks_and_recompute(
            "replaceBlock", a[0], blocks)

    def b_nblocks(it, a):
        need("nblocks", a, 1, 1)
        return sc(len(blocks_dict(a[0])))

    def b_showtunable(it, a):
        need("showTunable", a, 1, 1)
        return b_getblockvalue(it, a)

    def b_showblockvalue(it, a):
        need("showBlockValue", a, 1, 1)
        return b_getblockvalue(it, a)

    def b_systune(it, a):
        d = sdict(a[0]) if a else None
        blocks = blocks_dict(a[0]) if a else {}
        tunable = {k: v for k, v in blocks.items()
                   if sdict(v) is not None and
                   sdict(v).get("Type") in
                   ("realp", "tunableSS")}
        if d is None or not tunable or \
                ("SysExpr" not in d and
                 "ConnectBlocks" not in d):
            return ORIG["systune"](it, a)
        need("systune", a, 1, 4)
        # goals: only Gain bound scope; else honest
        bound = 1.0
        for goal_arg in a[1:3]:
            if goal_arg is None or is_empty(goal_arg):
                continue
            gd = sdict(goal_arg)
            if gd is not None and gd.get("Type") == \
                    "Gain" and "Bound" in gd:
                bound = scalar("systune", gd["Bound"],
                               "Bound", positive=True)
            elif isinstance(goal_arg, CellArray) and \
                    not goal_arg.data:
                continue
            else:
                err("systune", "هدف‌های systune روی "
                    "genss فقط Gain است (مرز D5)")
        # parameters: realp entries + tunableSS free
        params = []  # (block, kind, i, j, x0, lo, hi)
        for nm, blk in tunable.items():
            bd = sdict(blk)
            if bd.get("Type") == "realp":
                val = mat("systune", bd["Value"], "Value")
                free = mat("systune", bd["Free"], "Free") \
                    if "Free" in bd else np.ones(val.shape)
                lo_m = mat("systune", bd["Minimum"],
                           "Minimum") \
                    if "Minimum" in bd else \
                    np.full(val.shape, -np.inf)
                hi_m = mat("systune", bd["Maximum"],
                           "Maximum") \
                    if "Maximum" in bd else \
                    np.full(val.shape, np.inf)
                for i in range(val.shape[0]):
                    for j in range(val.shape[1]):
                        if free[i, j]:
                            params.append(
                                (nm, "Value", i, j,
                                 val[i, j], lo_m[i, j],
                                 hi_m[i, j]))
            else:
                for field in ("A", "B", "C", "D"):
                    val = mat("systune", bd[field], field)
                    free = mat("systune",
                               bd[field + "Free"],
                               field + "Free") \
                        if field + "Free" in bd else \
                        np.ones(val.shape)
                    for i in range(val.shape[0]):
                        for j in range(val.shape[1]):
                            if free[i, j]:
                                params.append(
                                    (nm, field, i, j,
                                     val[i, j], -np.inf,
                                     np.inf))
        if not params:
            err("systune", "پارامتر آزاد قابل‌تنظیمی "
                "در CL0 نیست")

        def build(x):
            bl = dict(blocks)
            for (nm, field, i, j, _x0, _lo, _hi), xv \
                    in zip(params, x):
                bd = dict(sdict(bl[nm]))
                val = mat("systune", bd[field],
                          field).copy()
                val[i, j] = xv
                bd[field] = val
                if field == "Value":
                    bd["D"] = val
                bl[nm] = struct_of(bd)
            return model_blocks_and_recompute(
                "systune", a[0], bl), bl

        def objective(x):
            try:
                model, _bl = build(x)
                p = sys_parts("systune", model)
            except Exception:
                return 1e6
            A, B, C, D, ts = p["A"], p["B"], p["C"], \
                p["D"], p["Ts"]
            if A.shape[0]:
                poles = np.linalg.eigvals(A)
                if ts == 0 and np.max(poles.real) >= 0:
                    return 100 + float(
                        np.max(poles.real))
                if ts > 0 and np.max(np.abs(poles)) >= 1:
                    return 100 + float(
                        np.max(np.abs(poles)))
            # Hinf norm on a frequency grid (labelled
            # approximation, as in step 605 systune)
            ws = np.logspace(-3, 3, 240)
            peak = 0.0
            n = A.shape[0]
            for w in ws:
                s = 1j * w if ts == 0 else \
                    np.exp(1j * w * ts)
                if n:
                    H = C @ np.linalg.solve(
                        s * np.eye(n) - A, B) + D
                else:
                    H = D.astype(complex)
                peak = max(peak, float(
                    np.linalg.svd(H, compute_uv=False)[0]))
            return peak / bound

        from scipy.optimize import minimize
        x0 = np.array([p[4] for p in params], dtype=float)
        bounds = []
        for _nm, _f, _i, _j, xv, lo, hi in params:
            scale = max(10.0, 100 * abs(xv))
            bounds.append((lo if np.isfinite(lo)
                           else -scale,
                           hi if np.isfinite(hi)
                           else scale))
        best_x, best_f = x0, objective(x0)
        rng = np.random.default_rng(713)
        starts = [x0] + [
            np.clip(x0 * rng.uniform(0.3, 3.0,
                                     size=len(x0))
                    + rng.normal(0, 0.1, size=len(x0)),
                    [b[0] for b in bounds],
                    [b[1] for b in bounds])
            for _ in range(4)]
        for xs in starts:
            res = minimize(objective, xs,
                           method="Nelder-Mead",
                           options={"maxiter": 800,
                                    "xatol": 1e-6,
                                    "fatol": 1e-8})
            x = np.clip(res.x, [b[0] for b in bounds],
                        [b[1] for b in bounds])
            f = objective(x)
            if f < best_f:
                best_f, best_x = f, x
        model, _bl = build(best_x)
        info = struct_of({
            "SoftValues": np.array([[best_f]]),
            "HardValues": np.zeros((1, 0)),
            "Iterations": sc(len(starts))})
        return multi_out(it, [model, sc(best_f), sc(0),
                              info])

    # ---------- D8: connect / D6: opening ----------
    def connect_build(name, block_vals, inputs, outputs,
                      aps, blocks_override=None):
        """Name-based interconnection.  Returns genss
        struct with AP channels appended to the name
        lists (labelled) and ConnectBlocks stored for
        recomputation after block updates."""
        elems = []  # (A,B,C,D,ts,in_names,out_names)
        blocks = {}
        ap_names = list(aps)
        ts = None
        for v in block_vals:
            d = sdict(v)
            if d is not None and d.get("Type") == \
                    "AnalysisPoint":
                loc = name_list(name, d.get("Location"))
                for nm in loc:
                    if nm not in ap_names:
                        ap_names.append(nm)
                blocks.update(blocks_dict(v))
                continue
            p = sys_parts(name, v)
            if ts is None:
                ts = p["Ts"]
            elif p["Ts"] != ts:
                err(name, "Ts همهٔ بلوک‌ها برابر است")
            ins, outs = channel_names(p)
            if any(not nm for nm in ins + outs):
                err(name, "هر کانال بلوک نام می‌خواهد")
            elems.append((p["A"], p["B"], p["C"], p["D"],
                          ins, outs))
            blocks.update(blocks_dict(v))
        if blocks_override:
            # replace tunable block values inside elems
            # is handled by caller rebuilding block_vals;
            # here just merge for the Blocks field
            blocks.update(blocks_override)
        if ts is None:
            ts = 0.0
        # signal list
        signals = []
        for _A, _B, _C, _D, ins, outs in elems:
            for nm in outs + ins:
                if nm not in signals:
                    signals.append(nm)
        for nm in inputs + outputs + ap_names:
            if nm not in signals:
                err(name, f"سیگنال {nm} در بلوک‌ها نیست")
        producers = {}
        for ei, (_A, _B, _C, _D, _ins, outs) in \
                enumerate(elems):
            for oi, nm in enumerate(outs):
                if nm in producers:
                    err(name, f"سیگنال {nm} دو تولیدکننده "
                        "دارد")
                producers[nm] = (ei, oi)
        for nm in signals:
            if nm not in producers and nm not in inputs \
                    and nm not in ap_names:
                err(name, f"سیگنال {nm} تولیدکننده یا "
                    "ورودی خارجی ندارد")
        for nm in outputs:
            if nm not in producers and nm not in inputs:
                err(name, f"خروجی {nm} تولیدکننده ندارد")
        # aggregate state
        offsets = []
        ntot = 0
        for A, _B, _C, _D, _ins, _outs in elems:
            offsets.append(ntot)
            ntot += A.shape[0]
        A_all = np.zeros((ntot, ntot))
        for ei, (A, _B, _C, _D, _ins, _outs) in \
                enumerate(elems):
            o = offsets[ei]
            A_all[o:o + A.shape[0], o:o + A.shape[0]] = A
        nsig = len(signals)
        sig_idx = {nm: i for i, nm in enumerate(signals)}
        # v = C_all x + D_all v + E_ext e
        C_all = np.zeros((nsig, ntot))
        D_all = np.zeros((nsig, nsig))
        for nm, (ei, oi) in producers.items():
            _A, _B, C, D, ins, _outs = elems[ei]
            o = offsets[ei]
            C_all[sig_idx[nm], o:o + C.shape[1]] = C[oi]
            for j, inm in enumerate(ins):
                D_all[sig_idx[nm], sig_idx[inm]] += D[oi, j]
        ext_names = list(inputs) + \
            [nm for nm in ap_names]
        E_ext = np.zeros((nsig, len(ext_names)))
        for j, nm in enumerate(inputs):
            if nm not in producers:
                E_ext[sig_idx[nm], j] = 1.0
            else:
                # external input added at a produced
                # signal (disturbance injection)
                E_ext[sig_idx[nm], j] = 1.0
        for j, nm in enumerate(ap_names):
            E_ext[sig_idx[nm], len(inputs) + j] = 1.0
        M = np.eye(nsig) - D_all
        if np.linalg.cond(M) > 1e14:
            err(name, "اتصال خوش‌تعریف نیست "
                "(حلقهٔ جبری تکین)")
        Minv = np.linalg.inv(M)
        # x' = A_all x + B_sig v
        B_sig = np.zeros((ntot, nsig))
        for ei, (_A, B, _C, _D, ins, _outs) in \
                enumerate(elems):
            o = offsets[ei]
            for j, inm in enumerate(ins):
                B_sig[o:o + B.shape[0],
                      sig_idx[inm]] += B[:, j]
        A_cl = A_all + B_sig @ Minv @ C_all
        B_cl = B_sig @ Minv @ E_ext
        out_names_all = list(outputs) + list(ap_names)
        sel = [sig_idx[nm] for nm in out_names_all]
        C_cl = (Minv @ C_all)[sel]
        D_cl = (Minv @ E_ext)[sel]
        extra = {"Type": "genss",
                 "Blocks": struct_of(blocks) if blocks
                 else struct_of({}),
                 "AnalysisPoints": cell_col(ap_names)
                 if ap_names else cell_col([]),
                 "ConnectBlocks": CellArray(
                     [[v for v in block_vals]]),
                 "ConnectInputs": cell_col(inputs),
                 "ConnectOutputs": cell_col(outputs),
                 "ConnectAPs": cell_col(ap_names)}
        return make_sys(A_cl, B_cl, C_cl, D_cl, ts,
                        extra, ext_names, out_names_all)

    def connect_recompute(name, d, blocks):
        block_vals = [c for row in
                      d["ConnectBlocks"].data for c in row]
        # substitute updated tunable blocks by name
        new_vals = []
        for v in block_vals:
            vd = sdict(v)
            if vd is not None and vd.get("Type") in (
                    "tunableSS", "AnalysisPoint",
                    "realp"):
                nm = text_of(vd["Name"]) or ""
                new_vals.append(blocks.get(nm, v))
            elif vd is not None and "SysExpr" in vd:
                new_vals.append(
                    model_blocks_and_recompute(
                        name, v, blocks))
            else:
                new_vals.append(v)
        inputs = name_list(name, d["ConnectInputs"]) \
            if d["ConnectInputs"].data else []
        outputs = name_list(name, d["ConnectOutputs"]) \
            if d["ConnectOutputs"].data else []
        aps = name_list(name, d["ConnectAPs"]) \
            if d["ConnectAPs"].data and \
            d["ConnectAPs"].data[0] else []
        return connect_build(name, new_vals, inputs,
                             outputs, aps, blocks)

    def b_connectoptions(it, a):
        opts = nv_pairs("connectOptions", a,
                        ["Simplify"])
        simp = 1.0
        if "Simplify" in opts:
            v = opts["Simplify"]
            t = text_of(v)
            if t is not None:
                simp = 1.0 if t.lower() in (
                    "true", "on") else 0.0
            else:
                simp = float(mat("connectOptions", v,
                                 "Simplify").ravel()[0] != 0)
        return struct_of({"Type": "connectOptions",
                          "Simplify": sc(simp)})

    def b_connect(it, a):
        # icdevice form delegates to the original
        if len(a) == 1:
            return ORIG["connect"](it, a)
        a = list(a)
        # trailing connectOptions struct
        if a and sdict(a[-1]) is not None and \
                sdict(a[-1]).get("Type") == \
                "connectOptions":
            a.pop()
        if len(a) < 3:
            err("connect", "صورت connect(sys1,...,"
                "inputs,outputs[,APs]) است")
        # index-based form is a labelled remainder
        if text_of(a[-1]) is None and \
                not isinstance(a[-1], CellArray) and \
                sdict(a[-1]) is None and len(a) == 4:
            err("connect", "صورت شاخصی connect مرز D8 "
                "است")
        aps = []
        # APs present when last three args are all
        # name lists and there are >=2 block args
        def is_names(v):
            return text_of(v) is not None or \
                isinstance(v, CellArray)
        if len(a) >= 4 and is_names(a[-1]) and \
                is_names(a[-2]) and is_names(a[-3]):
            aps = name_list("connect", a[-1])
            outputs = name_list("connect", a[-2])
            inputs = name_list("connect", a[-3])
            block_vals = a[:-3]
        else:
            outputs = name_list("connect", a[-1])
            inputs = name_list("connect", a[-2])
            block_vals = a[:-2]
        if not block_vals:
            err("connect", "دست‌کم یک بلوک لازم است")
        return connect_build("connect", block_vals,
                             inputs, outputs, aps)

    def b_getpoints(it, a):
        need("getPoints", a, 1, 1)
        d = sdict(a[0])
        pts = []
        if d is not None:
            if "AnalysisPoints" in d and isinstance(
                    d["AnalysisPoints"], CellArray):
                pts.extend(name_list(
                    "getPoints", d["AnalysisPoints"]))
            blocks = blocks_dict(a[0])
            for _k, v in blocks.items():
                vd = sdict(v)
                if vd is not None and vd.get("Type") == \
                        "AnalysisPoint":
                    pts.extend(name_list(
                        "getPoints", vd.get("Location")))
            if d.get("Type") == "AnalysisPoint":
                pts.extend(name_list(
                    "getPoints", d.get("Location")))
        seen, out = set(), []
        for x in pts:
            if x and x not in seen:
                seen.add(x)
                out.append(x)
        return cell_col(out)

    def open_points(name, p, opening):
        """Recompute the model with the named analysis
        points opened (loop-breaking algebra, D6).
        T maps [e;d] -> [y;z]; opening q removes the
        identity feedback z_q -> d_q for q in opening
        while other points stay closed."""
        if not opening:
            return p
        in_names, out_names = channel_names(p)
        for nm in opening:
            if nm not in in_names or nm not in out_names:
                err(name, f"opening {nm} نقطهٔ تحلیل "
                    "نیست (ورودی و خروجی هم‌نام لازم "
                    "است، مرز D6)")
        A, B, C, D = p["A"], p["B"], p["C"], p["D"]
        # point channels: names in both lists
        points = [nm for nm in in_names
                  if nm in out_names]
        # Recover open plant P from T: d_total = d + z
        # for point channels, d_total = d otherwise.
        # T: x'=Ax+B d_ext, out=Cx+D d_ext with
        # d_ext = d_total - E z, E selects point outs
        # into point ins.
        nu, ny = D.shape[1], D.shape[0]
        E = np.zeros((nu, ny))
        for nm in points:
            E[in_names.index(nm),
              out_names.index(nm)] = 1.0
        # out = Cx + D(d_total - E out)
        # (I + D E) out = Cx + D d_total
        M1 = np.eye(ny) + D @ E
        if np.linalg.cond(M1) > 1e14:
            err(name, "بازکردن حلقه تکین است")
        M1i = np.linalg.inv(M1)
        Cp = M1i @ C
        Dp = M1i @ D
        # x' = Ax + B(d_total - E out)
        Ap = A - B @ E @ Cp
        Bp = B - B @ E @ Dp
        # Close points not in opening: d_total =
        # d_ext + E_c out, E_c selects closed points
        Ec = np.zeros((nu, ny))
        for nm in points:
            if nm not in opening:
                Ec[in_names.index(nm),
                   out_names.index(nm)] = 1.0
        # out = Cp x + Dp(d_ext + Ec out)
        M2 = np.eye(ny) - Dp @ Ec
        if np.linalg.cond(M2) > 1e14:
            err(name, "بستن حلقه تکین است")
        M2i = np.linalg.inv(M2)
        C2 = M2i @ Cp
        D2 = M2i @ Dp
        A2 = Ap + Bp @ Ec @ C2
        B2 = Bp + Bp @ Ec @ D2
        return {"A": A2, "B": B2, "C": C2, "D": D2,
                "Ts": p["Ts"], "raw": p["raw"]}

    def select_channels(name, p, ins, outs, extra=None):
        in_names, out_names = channel_names(p)
        try:
            ci = [in_names.index(x) for x in ins]
            ro = [out_names.index(x) for x in outs]
        except ValueError:
            err(name, "کانال نام‌دار یافت نشد (مرز D6)")
        ex = {"Type": "genss"}
        if extra:
            ex.update(extra)
        return make_sys(p["A"], p["B"][:, ci],
                        p["C"][ro], p["D"][np.ix_(ro, ci)],
                        p["Ts"], ex, ins, outs)

    def b_getiotransfer(it, a):
        need("getIOTransfer", a, 3, 4)
        p = sys_parts("getIOTransfer", a[0])
        ins = name_list("getIOTransfer", a[1])
        outs = name_list("getIOTransfer", a[2])
        opening = name_list("getIOTransfer", a[3]) \
            if len(a) == 4 else []
        p = open_points("getIOTransfer", p, opening)
        extra = {}
        if opening:
            extra["AnalysisPoints"] = cell_col(opening)
            blocks = {}
            for nm in opening:
                blocks[nm] = struct_of({
                    "Name": nm, "Type": "AnalysisPoint",
                    "Location": nm,
                    "Open": np.ones((1, 1)),
                    "A": empty(),
                    "B": np.zeros((0, 1)),
                    "C": np.zeros((1, 0)),
                    "D": np.ones((1, 1)), "Ts": sc(0)})
            extra["Blocks"] = struct_of(blocks)
        return select_channels("getIOTransfer", p, ins,
                               outs, extra)

    def sensitivity_parts(name, a):
        need(name, a, 2, 3)
        p = sys_parts(name, a[0])
        loc = name_list(name, a[1])
        opening = name_list(name, a[2]) \
            if len(a) == 3 else []
        p = open_points(name, p, opening)
        in_names, out_names = channel_names(p)
        if any(x not in in_names or x not in out_names
               for x in loc):
            err(name, "نقطهٔ تحلیل کانال ورودی و خروجی "
                "هم‌نام می‌خواهد (مرز D6)")
        ci = [in_names.index(x) for x in loc]
        ro = [out_names.index(x) for x in loc]
        return p, loc, ci, ro

    def b_getsensitivity(it, a):
        p, loc, ci, ro = sensitivity_parts(
            "getSensitivity", a)
        return make_sys(p["A"], p["B"][:, ci],
                        p["C"][ro],
                        p["D"][np.ix_(ro, ci)], p["Ts"],
                        {"Type": "genss"}, loc, loc)

    def b_getcompsensitivity(it, a):
        p, loc, ci, ro = sensitivity_parts(
            "getCompSensitivity", a)
        k = len(loc)
        # T = I - S
        return make_sys(p["A"], p["B"][:, ci],
                        -p["C"][ro],
                        np.eye(k) - p["D"][np.ix_(ro, ci)],
                        p["Ts"], {"Type": "genss"},
                        loc, loc)

    def b_getlooptransfer(it, a):
        need("getLoopTransfer", a, 2, 4)
        sign = -1.0
        opening = []
        for v in a[2:]:
            if text_of(v) is None and \
                    not isinstance(v, CellArray):
                sign = scalar("getLoopTransfer", v,
                              "sign")
                if sign not in (-1.0, 1.0):
                    err("getLoopTransfer",
                        "sign برابر ‎-1 یا 1 است")
            else:
                opening = name_list("getLoopTransfer", v)
        p, loc, ci, ro = sensitivity_parts(
            "getLoopTransfer", [a[0], a[1]] +
            ([cell_col(opening)] if opening else []))
        As, Bs = p["A"], p["B"][:, ci]
        Cs, Ds = p["C"][ro], p["D"][np.ix_(ro, ci)]
        k = len(loc)
        if np.linalg.cond(Ds) > 1e14:
            # S inverse improper: SISO polynomial form
            # L = sign*(I - S^-1) (D6)
            if k != 1:
                err("getLoopTransfer", "S با D تکین و "
                    "چندکاناله وارون نمی‌شود (مرز D6)")
            num, den = ss_to_tf(As, Bs, Cs, Ds)
            num = num.ravel()
            den = den.ravel()
            L = max(num.size, den.size)
            num_p = np.concatenate(
                [np.zeros(L - num.size), num])
            den_p = np.concatenate(
                [np.zeros(L - den.size), den])
            lnum = sign * (num_p - den_p)
            lden = num_p
            while lden.size > 1 and lden[0] == 0:
                lden = lden[1:]
            while lnum.size > 1 and lnum[0] == 0:
                lnum = lnum[1:]
            try:
                A2, B2, C2, D2 = tf_to_ss(lnum, lden)
                return make_sys(A2, B2, C2, D2, p["Ts"],
                                {"Type": "genss"},
                                loc, loc)
            except Exception:
                return struct_of({
                    "Numerator": lnum.reshape(1, -1),
                    "Denominator": lden.reshape(1, -1),
                    "Ts": sc(p["Ts"]), "Type": "genss",
                    "InputName": names_store(loc),
                    "OutputName": names_store(loc)})
        Di = np.linalg.inv(Ds)
        Ainv = As - Bs @ Di @ Cs
        Binv = Bs @ Di
        Cinv = -Di @ Cs
        Dinv = Di
        # L = sign*(I - S^-1)
        return make_sys(Ainv, Binv, -sign * Cinv,
                        sign * (np.eye(k) - Dinv),
                        p["Ts"], {"Type": "genss"},
                        loc, loc)

    def b_feedback(it, a):
        if any(is_block_operand(v) for v in a[:2]):
            need("feedback", a, 2, 3)
            sign = -1.0
            if len(a) == 3:
                sign = scalar("feedback", a[2], "sign")
            d2 = sdict(a[1])
            if d2 is not None and d2.get("Type") == \
                    "AnalysisPoint":
                # feedback(F, AP): AP in feedback path
                loc = name_list("feedback",
                                d2.get("Location"))
                fwd = a[0]
                p = sys_parts("feedback", fwd)
                ins, outs = channel_names(p)
                in_nm = ins[0] if ins and ins[0] else "e"
                out_nm = outs[0] if outs and outs[0] \
                    else "y"
                # rename fwd channels to e -> y
                fd = dict(p["raw"]) if p["raw"] else {}
                fwd2 = make_sys(
                    p["A"], p["B"], p["C"], p["D"],
                    p["Ts"],
                    {k: fd[k] for k in
                     ("Type", "Blocks", "SysExpr")
                     if k in fd},
                    [in_nm], [out_nm])
                formula = f"{in_nm} = r " + \
                    ("+ " if sign > 0 else "- ") + loc[0]
                sb = call_orig("sumblk", [formula], 1)
                ident = make_sys(
                    np.zeros((0, 0)), np.zeros((0, 1)),
                    np.zeros((1, 0)), np.ones((1, 1)),
                    p["Ts"], {}, [out_nm], [loc[0]])
                return connect_build(
                    "feedback", [fwd2, sb, ident], ["r"],
                    [out_nm], loc)
            node1, blocks = operand_sys_expr("feedback",
                                             a[0])
            if sdict(a[1]) is None:
                g = mat("feedback", a[1], "sys2")
                node2 = ("const", (np.zeros((0, 0)),
                                   np.zeros((0, g.shape[1])),
                                   np.zeros((g.shape[0], 0)),
                                   g, 0.0))
            else:
                node2, b2 = operand_sys_expr("feedback",
                                             a[1])
                blocks.update(b2)
            node = ("feedback", node1, node2, sign)
            return make_genss_from_expr(node, blocks)
        return ORIG["feedback"](it, a)

    def b_series(it, a):
        if any(is_block_operand(v) for v in a[:2]):
            need("series", a, 2, 2)
            node1, blocks = operand_sys_expr("series",
                                             a[0])
            node2, b2 = operand_sys_expr("series", a[1])
            blocks.update(b2)
            return make_genss_from_expr(
                ("mul", node1, node2), blocks)
        return ORIG["series"](it, a)

    def b_parallel(it, a):
        if any(is_block_operand(v) for v in a[:2]):
            need("parallel", a, 2, 2)
            node1, blocks = operand_sys_expr("parallel",
                                             a[0])
            node2, b2 = operand_sys_expr("parallel",
                                         a[1])
            blocks.update(b2)
            return make_genss_from_expr(
                ("add", node1, node2), blocks)
        return ORIG["parallel"](it, a)

    # ---------- D7: pid2 / pidstd2 ----------
    def pid_basis(s, ts, iform, dform, Tf):
        """(1, IF, derivative term) at s (continuous)
        or z (discrete)."""
        if ts == 0:
            return 1.0, 1.0 / s, s / (Tf * s + 1.0)
        z = s
        if iform == "ForwardEuler":
            IF = ts / (z - 1)
        elif iform == "BackwardEuler":
            IF = ts * z / (z - 1)
        else:
            IF = ts * (z + 1) / (2 * (z - 1))
        if dform == "ForwardEuler":
            DF = ts / (z - 1)
        elif dform == "BackwardEuler":
            DF = ts * z / (z - 1)
        else:
            DF = ts * (z + 1) / (2 * (z - 1))
        return 1.0, IF, 1.0 / (Tf + DF)

    def pid_realization(Kp, Ki, Kd, Tf, b, c, ts,
                        iform, dform):
        """State [xi;xd], inputs [r;y], output u."""
        if ts == 0:
            if Tf > 0:
                A = np.array([[0.0, 0.0],
                              [0.0, -1.0 / Tf]])
                B = np.array([[1.0, -1.0],
                              [c / Tf, -1.0 / Tf]])
                C = np.array([[Ki, -Kd / Tf]])
                D = np.array([[Kp * b + Kd * c / Tf,
                               -Kp - Kd / Tf]])
                return A, B, C, D
            A = np.zeros((1, 1))
            B = np.array([[1.0, -1.0]])
            C = np.array([[Ki]])
            D = np.array([[Kp * b, -Kp]])
            return A, B, C, D
        # integrator: xi[n+1]=xi[n]+Ts e, output
        # Ki*xi + Ki*d_i*e with d_i from IFormula
        d_i = {"ForwardEuler": 0.0,
               "BackwardEuler": ts,
               "Trapezoidal": ts / 2}[iform]
        if Kd == 0:
            A = np.array([[1.0]])
            B = np.array([[ts, -ts]])
            C = np.array([[Ki]])
            D = np.array([[Kp * b + Ki * d_i,
                           -Kp - Ki * d_i]])
            return A, B, C, D
        if dform == "ForwardEuler":
            if Tf <= ts / 2:
                err("pid2", "با DFormula برابر "
                    "ForwardEuler باید Tf>Ts/2 باشد "
                    "(سند)")
            pole = 1 - ts / Tf
            dcoef = Kd / Tf
        elif dform == "BackwardEuler":
            pole = Tf / (Tf + ts)
            dcoef = Kd / (Tf + ts)
        else:
            pole = (2 * Tf - ts) / (2 * Tf + ts)
            dcoef = 2 * Kd / (2 * Tf + ts)
        # derivative channel: dcoef*(z-1)/(z-pole) * w
        A = np.array([[1.0, 0.0], [0.0, pole]])
        B = np.array([[ts, -ts], [c, -1.0]])
        C = np.array([[Ki, dcoef * (pole - 1)]])
        D = np.array([[Kp * b + Ki * d_i + dcoef * c,
                       -Kp - Ki * d_i - dcoef]])
        return A, B, C, D

    def make_pid2(Kp, Ki, Kd, Tf, b, c, ts, iform,
                  dform, in_names=None, out_names=None):
        extra = {"Kp": sc(Kp), "Ki": sc(Ki),
                 "Kd": sc(Kd), "Tf": sc(Tf), "b": sc(b),
                 "c": sc(c), "Type": "pid2",
                 "IFormula": iform, "DFormula": dform}
        if ts == 0:
            if Tf > 0:
                den = np.array([Tf, 1.0, 0.0])
                num_r = np.array(
                    [Kp * b * Tf + Kd * c,
                     Kp * b + Ki * Tf, Ki])
                num_y = -np.array(
                    [Kp * Tf + Kd, Kp + Ki * Tf, Ki])
            else:
                den = np.array([1.0, 0.0])
                num_r = np.array([Kd * c, Kp * b, Ki])
                num_y = -np.array([Kd, Kp, Ki])
            extra["NumeratorR"] = num_r.reshape(1, -1)
            extra["NumeratorY"] = num_y.reshape(1, -1)
            extra["Denominator"] = den.reshape(1, -1)
            if Tf == 0 and Kd != 0:
                # improper derivative: polynomial form
                # only (D7 remainder)
                d = dict(extra)
                d["Ts"] = sc(0)
                d["InputName"] = names_store(
                    in_names or ["r", "y"])
                d["OutputName"] = names_store(
                    out_names or ["u"])
                return struct_of(d)
        A, B, C, D = pid_realization(
            Kp, Ki, Kd, Tf, b, c, ts, iform, dform)
        return make_sys(A, B, C, D, ts, extra,
                        in_names or ["r", "y"],
                        out_names or ["u"])

    def pid_fit_channel(name, num, den, ts, iform,
                        dform):
        """Fit Kp+Ki*IF+Kd*Dterm to num/den; returns
        (Kp,Ki,Kd,Tf) or raises."""
        num = np.asarray(num, dtype=float).ravel()
        den = np.asarray(den, dtype=float).ravel()
        while den.size > 1 and den[0] == 0:
            den = den[1:]
        while num.size > 1 and num[0] == 0:
            num = num[1:]
        if den.size == 0 or den[0] == 0:
            err(name, "مخرج صفر نمی‌شود")
        # Tf from the non-integrator pole
        roots = np.roots(den) if den.size > 1 else \
            np.zeros(0)
        Tf = 0.0
        others = []
        for r in roots:
            if ts == 0 and abs(r) < 1e-9:
                continue
            if ts > 0 and abs(r - 1) < 1e-9:
                continue
            others.append(r)
        if len(others) > 1:
            err(name, "مدل فرم PID ندارد (قطب اضافی)")
        if others:
            r = others[0]
            if abs(r.imag) > 1e-9:
                err(name, "مدل فرم PID ندارد (قطب مختلط)")
            r = float(r.real)
            if ts == 0:
                if r >= 0:
                    err(name, "قطب مشتق PID منفی است")
                Tf = -1.0 / r
            elif dform == "ForwardEuler":
                # pole = 1 - Ts/Tf
                if r >= 1:
                    err(name, "قطب مشتق PID نامعتبر است")
                Tf = ts / (1 - r)
            elif dform == "BackwardEuler":
                # pole = Tf/(Tf+Ts)
                if not 0 <= r < 1:
                    err(name, "قطب مشتق PID نامعتبر است")
                Tf = r * ts / (1 - r) if r > 0 else 0.0
            else:
                # pole = (2Tf-Ts)/(2Tf+Ts)
                if not -1 < r < 1:
                    err(name, "قطب مشتق PID نامعتبر است")
                Tf = ts * (1 + r) / (2 * (1 - r))
        # linear solve for Kp,Ki,Kd at sample points
        if ts == 0:
            pts = [0.37, 1.31, 4.73, 0.11]
        else:
            pts = [np.exp(1j * w)
                   for w in (0.31, 1.07, 2.13, 0.53)]
        rows, rhs = [], []
        for s in pts:
            basis = pid_basis(s, ts, iform, dform, Tf)
            rows.append(basis)
            rhs.append(np.polyval(num, s) /
                       np.polyval(den, s))
        M = np.asarray(rows, dtype=complex)
        y = np.asarray(rhs, dtype=complex)
        sol, *_ = np.linalg.lstsq(M, y, rcond=None)
        if np.max(np.abs(sol.imag)) > 1e-7 * \
                (1 + np.max(np.abs(sol.real))):
            err(name, "مدل فرم PID ندارد")
        sol = sol.real
        # verify at fresh points
        for s in ([0.83, 2.97] if ts == 0 else
                  [np.exp(1j * w) for w in (0.71, 1.71)]):
            basis = np.asarray(
                pid_basis(s, ts, iform, dform, Tf),
                dtype=complex)
            want = np.polyval(num, s) / np.polyval(den, s)
            if abs(basis @ sol - want) > 1e-7 * \
                    (1 + abs(want)):
                err(name, "مدل فرم PID ندارد")
        Kp, Ki, Kd = (float(sol[0]), float(sol[1]),
                      float(sol[2]))
        if abs(Kd) < 1e-12:
            Kd, Tf = 0.0, Tf
        return Kp, Ki, Kd, Tf

    def pid_convert(name, sysv, iform, dform):
        d = sdict(sysv)
        if d is not None and "Kp" in d and "b" in d:
            return sysv
        p = sys_parts(name, sysv)
        A, B, C, D, ts = p["A"], p["B"], p["C"], \
            p["D"], p["Ts"]
        ny, nu = D.shape
        if ny != 1 or nu not in (1, 2):
            err(name, "تبدیل PID مدل SISO یا دودرودی "
                "[r;y] می‌خواهد")
        # channel polynomials via ss2tf per input
        chans = []
        for j in range(nu):
            num, den = ss_to_tf(A, B[:, [j]], C,
                                D[:, [j]])
            chans.append((num.ravel(), den.ravel()))
        if nu == 1:
            # single-input PID: b=c=1, Cy=-C
            num, den = chans[0]
            Kp, Ki, Kd, Tf = pid_fit_channel(
                name, num, den, ts, iform, dform)
            return make_pid2(Kp, Ki, Kd, Tf, 1.0, 1.0,
                             ts, iform, dform)
        # two inputs [r;y]: fit -Cy, then b,c from Cr
        num_y, den_y = chans[1]
        Kp, Ki, Kd, Tf = pid_fit_channel(
            name, -num_y, den_y, ts, iform, dform)
        num_r, den_r = chans[0]
        # Cr = (Kp b) + Ki IF + (Kd c) Dterm: linear
        if ts == 0:
            pts = [0.37, 1.31, 4.73]
        else:
            pts = [np.exp(1j * w)
                   for w in (0.31, 1.07, 2.13)]
        rows, rhs = [], []
        for s in pts:
            basis = pid_basis(s, ts, iform, dform, Tf)
            rows.append([basis[0], basis[2]])
            rhs.append(np.polyval(num_r, s) /
                       np.polyval(den_r, s) -
                       Ki * basis[1])
        sol, *_ = np.linalg.lstsq(
            np.asarray(rows, dtype=complex),
            np.asarray(rhs, dtype=complex), rcond=None)
        kpb, kdc = float(sol[0].real), float(sol[1].real)
        b = kpb / Kp if Kp != 0 else 1.0
        c = kdc / Kd if Kd != 0 else 1.0
        return make_pid2(Kp, Ki, Kd, Tf, b, c, ts,
                         iform, dform)

    def parse_pid_opts(name, args):
        iform = dform = "ForwardEuler"
        in_names = out_names = None
        if args:
            opts = nv_pairs(name, args,
                            ["IFormula", "DFormula",
                             "InputName", "OutputName"])
            if "IFormula" in opts:
                iform = text(name, opts["IFormula"],
                             "IFormula",
                             ["ForwardEuler",
                              "BackwardEuler",
                              "Trapezoidal"])
            if "DFormula" in opts:
                dform = text(name, opts["DFormula"],
                             "DFormula",
                             ["ForwardEuler",
                              "BackwardEuler",
                              "Trapezoidal"])
            if "InputName" in opts:
                in_names = name_list(name,
                                     opts["InputName"])
            if "OutputName" in opts:
                out_names = name_list(
                    name, opts["OutputName"])
        return iform, dform, in_names, out_names

    def b_pid2(it, a):
        a = list(a)
        # split name-value tail
        i = 0
        while i < len(a) and text_of(a[i]) is None:
            i += 1
        pos, rest = a[:i], a[i:]
        iform, dform, in_names, out_names = \
            parse_pid_opts("pid2", rest)
        if len(pos) == 1 and sdict(pos[0]) is not None:
            return pid_convert("pid2", pos[0], iform,
                               dform)
        need("pid2", pos, 0, 7)
        vals = [1.0, 0.0, 0.0, 0.0, 1.0, 1.0, 0.0]
        names = ["Kp", "Ki", "Kd", "Tf", "b", "c", "Ts"]
        for j, v in enumerate(pos):
            vals[j] = scalar("pid2", v, names[j])
        Kp, Ki, Kd, Tf, b, c, ts = vals
        if Tf < 0 or ts < 0:
            err("pid2", "Tf و Ts نامنفی‌اند")
        return make_pid2(Kp, Ki, Kd, Tf, b, c, ts,
                         iform, dform, in_names,
                         out_names)

    def b_pidstd2(it, a):
        a = list(a)
        i = 0
        while i < len(a) and text_of(a[i]) is None:
            i += 1
        pos, rest = a[:i], a[i:]
        iform, dform, in_names, out_names = \
            parse_pid_opts("pidstd2", rest)
        if len(pos) == 1 and sdict(pos[0]) is not None:
            conv = pid_convert("pidstd2", pos[0], iform,
                               dform)
            d = sdict(conv)
            Kp = float(np.asarray(d["Kp"]).ravel()[0])
            Ki = float(np.asarray(d["Ki"]).ravel()[0])
            Kd = float(np.asarray(d["Kd"]).ravel()[0])
            Tf = float(np.asarray(d["Tf"]).ravel()[0])
            b = float(np.asarray(d["b"]).ravel()[0])
            c = float(np.asarray(d["c"]).ravel()[0])
            ts = float(np.asarray(d["Ts"]).ravel()[0]) \
                if "Ts" in d else 0.0
        else:
            need("pidstd2", pos, 0, 7)
            vals = [1.0, np.inf, 0.0, np.inf, 1.0, 1.0,
                    0.0]
            names = ["Kp", "Ti", "Td", "N", "b", "c",
                     "Ts"]
            for j, v in enumerate(pos):
                av = mat("pidstd2", v, names[j])
                vals[j] = float(av.ravel()[0])
            Kp, Ti, Td, N, b, c, ts = vals
            if Ti == 0 or N == 0:
                err("pidstd2", "Ti و N صفر نمی‌شوند")
            Ki = Kp / Ti if np.isfinite(Ti) else 0.0
            Kd = Kp * Td
            Tf = Td / N if np.isfinite(N) else 0.0
        Ti = Kp / Ki if Ki != 0 else np.inf
        Td = Kd / Kp if Kp != 0 else 0.0
        N = Td / Tf if Tf != 0 else np.inf
        out = make_pid2(Kp, Ki, Kd, Tf, b, c, ts,
                        iform, dform, in_names, out_names)
        d = dict(sdict(out))
        d["Type"] = "pidstd2"
        d["Ti"] = sc(Ti)
        d["Td"] = sc(Td)
        d["N"] = sc(N)
        return struct_of(d)

    # ---------- registration ----------
    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("icare", b_icare,
        "[X,K,L,info] = icare(A,B,Q,R,S,E,G)\nحل‌گر ضمنی "
        "ریکاتی پیوسته با info کامل و Report (D1).\n"
        "مثال: [X,K,L,info]=icare(-1,1,1,1); "
        "s=info.Report", (-1, 4))
    reg("idare", b_idare,
        "[X,K,L,info] = idare(A,B,Q,R,S,E)\nحل‌گر ضمنی "
        "ریکاتی گسسته با info کامل و anti با QZ (D1).\n"
        "مثال: [X,K,L,info]=idare(0.5,1,1,1); "
        "s=info.Report", (-1, 4))
    reg("gcare", b_gcare,
        "[X,L,report] = gcare(H,J,ns) یا "
        "[X1,X2,D,L] = gcare(H,J,ns,'factor')\nحل‌گر "
        "تعمیم‌یافتهٔ ریکاتی پیوسته؛ D قطری تعادل‌بخش "
        "(D2).\nمثال: [X1,X2,D,L]=gcare([-1 0 100;"
        "-1 1 0;0 100 1],[1 0 0;0 1 0;0 0 0],1,"
        "'factor'); s=D(1,1)", (-1, 4))
    reg("gdare", b_gdare,
        "[X,L,report] = gdare(H,J,ns) یا "
        "[X1,X2,D,L] = gdare(H,J,ns,'factor')\nحل‌گر "
        "تعمیم‌یافتهٔ ریکاتی گسسته؛ D قطری تعادل‌بخش "
        "(D2).\nمثال: [X1,X2,D,L]=gdare([0.5 0 1;"
        "1 1 0;0 0 1],[1 0 0;0 0.5 0;0 1 0],1,"
        "'factor'); s=D(1,1)", (-1, 4))
    reg("lqgreg", b_lqgreg,
        "rlqg = lqgreg(kest,k[,controls])\nتنظیم‌گر "
        "LQG با ورودی‌های [Ud;y] (D3).\nمثال: "
        "kest=kalman(ss(-1,1,1,0),1,1); "
        "o=lqgreg(kest,1); s=o.A")
    reg("lqgtrack", b_lqgtrack,
        "C = lqgtrack(kest,k[,'1dof'|'2dof',controls])"
        "\nکنترل‌گر سرووی LQG با [Ud;r;y] یا [Ud;e] "
        "(D3).\nمثال: kest=kalman(ss(-1,1,1,0),1,1); "
        "o=lqgtrack(kest,[1 1]); s=o.A(1,1)")
    reg("delay2z", b_delay2z,
        "sysnd = delay2z(sysd)\nتبدیل تأخیر مدل گسسته "
        "به قطب در z=0 و جذب تأخیر FRD در فاز (D4).\n"
        "مثال: o=delay2z(frd([1],[1])); "
        "s=o.ResponseData(1)")
    reg("genss", b_genss,
        "sys = genss(A,B,C,D)\nمدل فضای حالت تعمیم‌یافته "
        "با بلوک‌های قابل تنظیم و عبارت (D5).\nمثال: "
        "a=realp('a',2); o=genss(-a,1,1,0); s=o.A")
    reg("genmat", b_genmat,
        "M = genmat(A)\nماتریس تعمیم‌یافته با پارامترهای "
        "قابل تنظیم (D5).\nمثال: a=realp('a',2); "
        "o=genmat(a+1); s=o.Value")
    reg("realp", b_realp,
        "p = realp(name,value)\nپارامتر حقیقی قابل "
        "تنظیم (D5).\nمثال: o=realp('a',3); s=o.Value")
    reg("tunableSS", b_tunabless,
        "blk = tunableSS(name,Nx,Ny,Nu)\nمدل فضای حالت "
        "قابل تنظیم با ماسک Free (D5).\nمثال: "
        "o=tunableSS('C',2,1,1); s=o.AFree(1,1)")
    reg("getIOTransfer", b_getiotransfer,
        "H = getIOTransfer(T,inputs,outputs[,opening])"
        "\nتابع تبدیل ورودی-خروجی با بازکردن نقطهٔ "
        "تحلیل (D6).\nمثال: T=genss(-1,1,1,0,"
        "'InputName','r','OutputName','y'); "
        "o=getIOTransfer(T,'r','y'); s=o.A")
    reg("getLoopTransfer", b_getlooptransfer,
        "L = getLoopTransfer(T,location,sign[,opening])"
        "\nتابع تبدیل حلقهٔ باز در نقطهٔ تحلیل (D6).\n"
        "مثال: T=genss(-2,[1 1],[1;1],[0 0;0 1],"
        "'InputName',{'r','u'},'OutputName',{'y','u'});"
        " o=getLoopTransfer(T,'u',-1); s=o.A")
    reg("getSensitivity", b_getsensitivity,
        "S = getSensitivity(T,location[,opening])\n"
        "تابع حساسیت در نقطهٔ تحلیل (D6).\nمثال: "
        "T=genss(-2,[1 1],[1;1],[0 0;0 0],"
        "'InputName',{'r','u'},'OutputName',{'y','u'});"
        " o=getSensitivity(T,'u'); s=o.A")
    reg("getCompSensitivity", b_getcompsensitivity,
        "T = getCompSensitivity(T,location[,opening])"
        "\nحساسیت مکمل I-S در نقطهٔ تحلیل (D6).\n"
        "مثال: T=genss(-2,[1 1],[1;1],[0 0;0 1],"
        "'InputName',{'r','u'},'OutputName',{'y','u'});"
        " o=getCompSensitivity(T,'u'); s=o.D")
    reg("getPoints", b_getpoints,
        "pts = getPoints(T)\nفهرست نقاط تحلیل مدل "
        "تعمیم‌یافته (D8).\nمثال: "
        "o=getPoints(AnalysisPoint('u')); s=numel(o)")
    reg("pid2", b_pid2,
        "C2 = pid2(Kp,Ki,Kd,Tf,b,c) یا pid2(sys)\n"
        "کنترل‌گر PID دودرجه‌آزادی فرم موازی با تبدیل "
        "و IFormula و DFormula (D7).\nمثال: "
        "o=pid2(tf([1 1],[1 0])); s=o.Kp")
    reg("pidstd2", b_pidstd2,
        "C2 = pidstd2(Kp,Ti,Td,N,b,c) یا pidstd2(sys)"
        "\nکنترل‌گر PID دودرجه‌آزادی فرم استاندارد "
        "(D7).\nمثال: o=pidstd2(2,1,0.5,10,1,1); "
        "s=o.Ki")
    reg("connect", b_connect,
        "sysc = connect(sys1,...,inputs,outputs[,APs])"
        "\nاتصال نام‌محور بلوک‌ها با sumblk و نقطهٔ "
        "تحلیل (D8)؛ connect(d) برای icdevice.\n"
        "مثال: G=tf([1],[1 1],'InputName','u',"
        "'OutputName','y'); C=tf([2],[1],"
        "'InputName','e','OutputName','u'); "
        "T=connect(G,C,sumblk('e = r - y'),'r','y'); "
        "s=T.A")
    reg("connectOptions", b_connectoptions,
        "opts = connectOptions('Simplify',tf)\n"
        "گزینه‌های connect (D8).\nمثال: "
        "o=connectOptions('Simplify',false); "
        "s=o.Simplify")
    reg("feedback", b_feedback,
        "sys = feedback(sys1,sys2[,sign])\nپس‌خور؛ با "
        "AnalysisPoint و genss نیز (D5 و D6).\nمثال: "
        "H=feedback(tf(1,[1 1]),1); s=numel(H.Numerator)")
    reg("series", b_series,
        "sys = series(sys1,sys2)\nاتصال سری؛ با genss "
        "نیز (D5).\nمثال: H=series(tf(1,[1 1]),"
        "tf(1,[1 2])); s=numel(H.Numerator)", (2, 1))
    reg("parallel", b_parallel,
        "sys = parallel(sys1,sys2)\nاتصال موازی؛ با "
        "genss نیز (D5).\nمثال: H=parallel(tf(1,[1 1]),"
        "tf(1,[1 2])); s=numel(H.Numerator)", (2, 1))
    reg("tf", b_tf,
        "sys = tf(num,den[,Ts])\nتابع تبدیل؛ با ضریب "
        "genmat مدل genss می‌سازد (D5).\nمثال: "
        "a=realp('a',2); o=tf(a,horzcat(1,a)); s=o.A")
    reg("ss", b_ss,
        "sys = ss(A,B,C,D[,Ts])\nمدل فضای حالت؛ با "
        "ماتریس genmat مدل genss می‌سازد (D5).\n"
        "مثال: a=realp('a',2); o=ss(-a,1,1,0); s=o.A")
    reg("horzcat", b_horzcat,
        "C = horzcat(A,B,...)\nالحاق افقی؛ با realp و "
        "genmat نیز (D5).\nمثال: a=realp('a',2); "
        "o=horzcat(1,a); s=o.Value(2)")
    reg("vertcat", b_vertcat,
        "C = vertcat(A,B,...)\nالحاق عمودی؛ با realp و "
        "genmat نیز (D5).\nمثال: a=realp('a',2); "
        "o=vertcat(1,a); s=o.Value(2)")
    reg("cat", b_cat,
        "C = cat(dim,A,B,...)\nالحاق روی بعد dim؛ با "
        "realp و genmat نیز (D5).\nمثال: "
        "a=realp('a',2); o=cat(2,1,a); s=o.Value(2)")
    reg("getValue", b_getvalue,
        "curval = getValue(M[,blockvalues])\nمقدار "
        "کنونی مدل تعمیم‌یافته (D5).\nمثال: "
        "a=realp('a',2); M=genmat(a+1); "
        "s=getValue(M)")
    reg("setValue", b_setvalue,
        "blk = setValue(blk,value)\nتغییر مقدار بلوک "
        "قابل تنظیم (D5).\nمثال: a=realp('a',2); "
        "o=setValue(a,5); s=o.Value")
    reg("getBlockValue", b_getblockvalue,
        "vals = getBlockValue(M[,names])\nمقدار بلوک‌های "
        "مدل تعمیم‌یافته (D5).\nمثال: a=realp('a',2); "
        "M=genmat(a+1); v=getBlockValue(M); s=v.a")
    reg("setBlockValue", b_setblockvalue,
        "M = setBlockValue(M,name,value)\nتغییر مقدار "
        "بلوک در مدل تعمیم‌یافته (D5).\nمثال: "
        "a=realp('a',2); M=genmat(a+1); "
        "M=setBlockValue(M,'a',5); s=M.Value")
    reg("replaceBlock", b_replaceblock,
        "M = replaceBlock(M,name,blk)\nجایگزینی بلوک در "
        "مدل تعمیم‌یافته (D5).\nمثال: a=realp('a',2); "
        "M=genmat(a+1); M=replaceBlock(M,'a',"
        "realp('a',5)); s=M.Value")
    reg("nblocks", b_nblocks,
        "nb = nblocks(M)\nشمار بلوک‌های مدل تعمیم‌یافته "
        "(D5).\nمثال: a=realp('a',2); M=genmat(a+1); "
        "s=nblocks(M)")
    reg("showTunable", b_showtunable,
        "vals = showTunable(M)\nمقدار بلوک‌های قابل "
        "تنظیم (D5).\nمثال: a=realp('a',2); "
        "M=genmat(a+1); v=showTunable(M); s=v.a")
    reg("showBlockValue", b_showblockvalue,
        "vals = showBlockValue(M)\nمقدار بلوک‌های مدل "
        "تعمیم‌یافته (D5).\nمثال: a=realp('a',2); "
        "M=genmat(a+1); v=showBlockValue(M); s=v.a")
    reg("systune", b_systune,
        "[CL,fSoft,gHard,info] = systune(CL0,...)\n"
        "تنظیم ساخت‌یافته؛ روی genss با Blocks نیز "
        "(D5).\nمثال: a=realp('a',2); "
        "CL0=genss(-1,1,1,0); [CL,f]=systune("
        "feedback(tf(1,[1 1])*tunablePID('C','pi'),1));"
        " s=f", (-1, 4))
    return S
