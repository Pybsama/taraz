# -*- coding: utf-8 -*-
"""گام ۶۱۷ — سازگاری Communications: نقص‌های D1 تا D7 گام ۶۱۴.

D1: class/isa برای gf و crcConfig و ldpcEncoderConfig و
ldpcDecoderConfig نام مستند می‌دهد و حساب آرایهٔ گالوا
(+ و - و .* و ./ و .^ و * و / و \\ و ^ و == و ~= و ترانهاده
و نمایه‌سازی و double و size و numel و sum و prod و inv و
det) روی ساختار gf کار می‌کند؛ قلاب‌های عملگر به زنجیرهٔ
پیشین (گام ۶۰۵ و پیش از آن) وصل‌اند و ساختارهای دیگر
دست‌نخورده می‌مانند.
D2: سه نام میراثی oqpskmod و oqpskdemod و randint آگاهانه
برای کد میراثی می‌مانند؛ حذفشان هدف سازگاری را نقض می‌کند.
D3: ldpcDecoderConfig و ldpcDecode و ldpcQuasiCyclicMatrix
نام‌های تازهٔ مستندند و ldpcEncoderConfig بی‌آرگومان ماتریس
پیش‌فرض WLAN نرخ ۵/۶ با ابعاد 108x648 را از روی ماتریس
نمونهٔ مستند MathWorks می‌سازد. ldpcPCM مستند است اما
ماتریس IEEE 802.15.4ab آن در دسترس نیست و ساخته نشد.
D4: semianalytic نوع‌های مستند dpsk و msk/diff و
msk/nondiff و psk/diff و psk/nondiff و oqpsk را می‌گیرد؛
'fsk' در فهرست مستند نیست و همچنان خطاست. pam و psk و qam
گام ۶۱۴ عیناً به نسخهٔ پیشین سپرده می‌شوند.
D5/D7: berfit صفرهای تجربی را کنار می‌گذارد، گزینه‌های
optimset (Display و MaxFunEvals و MaxIter و TolFun و TolX)
را اعمال می‌کند، بی‌خروجی و با 'all' رسم می‌کند و
بهینه‌سازش سیمپلکس Nelder-Mead به سبک fminsearch متلب با
آغاز یک‌هاست؛ شمارش دقیق مثال مستند (10001 و 6193) هنوز
بازتولید نمی‌شود و سنجاق می‌ماند.
D6: gfrank و gflineq و gfroots قالب field نمای نمایی
(gftuple) را به‌صورت افزونه می‌گیرند؛ صفحه‌های رسمی این
سه را فقط روی GF(p) تعریف می‌کنند.
"""

import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    StringArray = H["StringArray"]

    import mr as _mr

    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    ORIG_CAT = {}
    for _t, _ns in _mr._HELP_CATEGORIES:
        for _n in _ns:
            ORIG_CAT[_n] = _t
    CAT = "مخابرات"
    S = {}

    def override(name, fn, note, arity=None):
        help_text = ORIG_HELP.get(name, name)
        if "مثال:" in help_text:
            head, tail = help_text.split("مثال:", 1)
            help_text = (head.rstrip() + "\nگام ۶۱۷: " + note +
                         "\nمثال:" + tail)
        else:
            help_text = help_text + "\nگام ۶۱۷: " + note
        S[name] = (fn, help_text,
                   ORIG_ARITY.get(name, (-1, 1))
                   if arity is None else arity,
                   ORIG_CAT.get(name, CAT))

    def new(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, CAT)

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def call_orig(name, it, args, nout=1):
        it._nout_stack.append(max(nout, 1))
        try:
            out = ORIG[name](it, list(args))
        finally:
            it._nout_stack.pop()
        if nout <= 1:
            return out
        return list(out)

    def delegate(name, it, args):
        stack = getattr(it, "_nout_stack", None)
        n = stack[-1] if stack else 1
        if n <= 1:
            return call_orig(name, it, args, 1)
        return multi_out(it, call_orig(name, it, args, n))

    def nout_of(it):
        stack = getattr(it, "_nout_stack", None)
        return stack[-1] if stack else 1

    def struct(d):
        return StructArray(list(d.keys()), [[dict(d)]])

    def is_empty(v):
        return isinstance(v, np.ndarray) and v.size == 0

    def mat(name, v, what="ورودی", finite=True,
            complex_ok=False):
        if text_of(v) is not None or isinstance(
                v, (CellArray, StructArray, StringArray)):
            err(name, f"{what} ماتریس عددی است")
        try:
            a = np.asarray(as_array(v),
                           dtype=complex if complex_ok else float)
        except Exception:
            err(name, f"{what} ماتریس عددی است")
        if a.ndim == 0:
            a = a.reshape(1, 1)
        if a.ndim != 2 or (finite
                           and not np.all(np.isfinite(a))):
            err(name, f"{what} ماتریس عددی متناهی است")
        if not complex_ok and np.iscomplexobj(a):
            err(name, f"{what} ماتریس عددی حقیقی است")
        return a

    def scalar(name, v, what="ورودی"):
        a = mat(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر است")
        return float(a.ravel()[0])

    def int_scalar(name, v, what, lo=None, hi=None):
        x = scalar(name, v, what)
        if x != int(x) or (lo is not None and x < lo) \
                or (hi is not None and x > hi):
            err(name, f"{what} عدد صحیح در بازهٔ مجاز است")
        return int(x)

    def nv_pairs(name, args, allowed):
        out = {}
        if len(args) % 2:
            err(name, "جفت‌های نام-مقدار لازم است")
        for i in range(0, len(args), 2):
            k = text_of(args[i])
            if k is None:
                err(name, "نام گزینه رشته است")
            match = [x for x in allowed
                     if x.lower() == k.lower()]
            if not match:
                err(name, f"گزینهٔ ناشناخته {k}")
            out[match[0]] = args[i + 1]
        return out

    def type_of(v):
        if isinstance(v, StructArray) and v.shape == (1, 1):
            return v.data[0][0].get("Type")
        return None

    # ---------- D1: Galois array arithmetic ----------
    def is_gf(v):
        return type_of(v) == "gf"

    def gf_parts(v):
        d = v.data[0][0]
        return (np.asarray(d["x"], dtype=float),
                int(np.asarray(d["m"], dtype=float).ravel()[0]),
                int(np.asarray(d["prim_poly"],
                               dtype=float).ravel()[0]))

    def make_gf(x, m, prim):
        return struct({"Type": "gf",
                       "x": np.asarray(x, dtype=float),
                       "m": np.array([[float(m)]]),
                       "prim_poly": np.array([[float(prim)]])})

    def gf_mul_elem(x, y, prim, m):
        result = 0
        while y:
            if y & 1:
                result ^= x
            y >>= 1
            x <<= 1
            if x & (1 << m):
                x ^= prim
        return result

    def gf_pow_elem(x, e, prim, m):
        if e < 0:
            if x == 0:
                err("gf", "توان منفی صفر در GF تعریف نشده است")
            x = gf_pow_elem(x, (1 << m) - 2, prim, m)
            e = -e
        result = 1
        while e:
            if e & 1:
                result = gf_mul_elem(result, x, prim, m)
            x = gf_mul_elem(x, x, prim, m)
            e >>= 1
        return result

    def gf_operand(name, v, m, prim):
        if is_gf(v):
            x, vm, vp = gf_parts(v)
            if vm != m or vp != prim:
                err(name, "هر دو عملوند GF یک m و prim_poly "
                          "می‌خواهند")
            return x.astype(int)
        a = mat(name, v, "عملوند GF")
        if np.any(a != np.round(a)) or np.any(a < 0) \
                or np.any(a >= (1 << m)):
            err(name, f"عملوند عددی عنصر GF(2^{m}) است")
        return a.astype(int)

    def gf_broadcast(name, a, b):
        try:
            return np.broadcast_arrays(a, b)
        except ValueError:
            err(name, "ابعاد عملوندهای GF ناسازگار است")

    def gf_elementwise(name, op, lv, rv):
        ref = lv if is_gf(lv) else rv
        _x, m, prim = gf_parts(ref)
        a = gf_operand(name, lv, m, prim)
        b = gf_operand(name, rv, m, prim)
        a, b = gf_broadcast(name, a, b)
        out = np.zeros(a.shape, dtype=int)
        for idx in np.ndindex(a.shape):
            x, y = int(a[idx]), int(b[idx])
            if op in ("+", "-"):
                out[idx] = x ^ y
            elif op == ".*":
                out[idx] = gf_mul_elem(x, y, prim, m)
            elif op == "./":
                if y == 0:
                    err(name, "تقسیم بر صفر در GF")
                out[idx] = gf_mul_elem(
                    x, gf_pow_elem(y, -1, prim, m), prim, m)
            elif op == ".^":
                out[idx] = gf_pow_elem(x, y, prim, m)
        return make_gf(out, m, prim)

    def gf_matmul(name, a, b, m, prim):
        if a.shape[1] != b.shape[0]:
            err(name, "ابعاد ضرب ماتریسی GF ناسازگار است")
        out = np.zeros((a.shape[0], b.shape[1]), dtype=int)
        for i in range(a.shape[0]):
            for k in range(a.shape[1]):
                if a[i, k]:
                    for j in range(b.shape[1]):
                        out[i, j] ^= gf_mul_elem(
                            int(a[i, k]), int(b[k, j]), prim, m)
        return out

    def gf_solve(name, a, b, m, prim):
        """Solve a X = b over GF(2^m); a square nonsingular."""
        n = a.shape[0]
        if a.shape[1] != n or b.shape[0] != n:
            err(name, "حل GF ماتریس مربعی هم‌سطر می‌خواهد")
        aug = np.hstack([a.copy(), b.copy()])
        for c in range(n):
            pivot = None
            for i in range(c, n):
                if aug[i, c]:
                    pivot = i
                    break
            if pivot is None:
                err(name, "ماتریس GF تکین است")
            aug[[c, pivot]] = aug[[pivot, c]]
            inv = gf_pow_elem(int(aug[c, c]), -1, prim, m)
            aug[c] = [gf_mul_elem(int(v), inv, prim, m)
                      for v in aug[c]]
            for i in range(n):
                if i != c and aug[i, c]:
                    factor = int(aug[i, c])
                    aug[i] = [int(v) ^ gf_mul_elem(
                        factor, int(w), prim, m)
                        for v, w in zip(aug[i], aug[c])]
        return aug[:, n:]

    def gf_binop(op, lv, rv):
        name = "gf"
        if op in ("+", "-", ".*", "./"):
            return gf_elementwise(name, op, lv, rv)
        if op == ".^":
            ref = lv if is_gf(lv) else rv
            _x, m, prim = gf_parts(ref)
            base = gf_operand(name, lv, m, prim) \
                if is_gf(lv) else None
            if base is None:
                err(name, "پایهٔ .^ آرایهٔ GF است")
            expo = mat(name, rv, "توان") \
                if not is_gf(rv) else gf_parts(rv)[0]
            if np.any(expo != np.round(expo)):
                err(name, "توان GF عدد صحیح است")
            base, expo = gf_broadcast(name, base,
                                      expo.astype(int))
            out = np.array(
                [gf_pow_elem(int(x), int(e), prim, m)
                 for x, e in zip(base.ravel(), expo.ravel())],
                dtype=int).reshape(base.shape)
            return make_gf(out, m, prim)
        if op in ("==", "~="):
            ref = lv if is_gf(lv) else rv
            _x, m, prim = gf_parts(ref)
            a = gf_operand(name, lv, m, prim)
            b = gf_operand(name, rv, m, prim)
            a, b = gf_broadcast(name, a, b)
            return (a == b) if op == "==" else (a != b)
        if op in ("&", "|"):
            ref = lv if is_gf(lv) else rv
            _x, m, prim = gf_parts(ref)
            a = gf_operand(name, lv, m, prim) != 0
            b = gf_operand(name, rv, m, prim) != 0
            a, b = gf_broadcast(name, a, b)
            return (a & b) if op == "&" else (a | b)
        if op == "*":
            ref = lv if is_gf(lv) else rv
            _x, m, prim = gf_parts(ref)
            a = gf_operand(name, lv, m, prim)
            b = gf_operand(name, rv, m, prim)
            if a.size == 1 or b.size == 1:
                return gf_elementwise(name, ".*", lv, rv)
            return make_gf(gf_matmul(name, a, b, m, prim),
                           m, prim)
        if op == "\\":
            ref = lv if is_gf(lv) else rv
            _x, m, prim = gf_parts(ref)
            a = gf_operand(name, lv, m, prim)
            b = gf_operand(name, rv, m, prim)
            if a.size == 1:
                return gf_elementwise(name, "./", rv, lv)
            return make_gf(gf_solve(name, a, b, m, prim),
                           m, prim)
        if op == "/":
            ref = lv if is_gf(lv) else rv
            _x, m, prim = gf_parts(ref)
            a = gf_operand(name, lv, m, prim)
            b = gf_operand(name, rv, m, prim)
            if b.size == 1:
                return gf_elementwise(name, "./", lv, rv)
            # X = A / B  <=>  B' X' = A'
            solved = gf_solve(name, b.T.copy(), a.T.copy(),
                              m, prim)
            return make_gf(solved.T.copy(), m, prim)
        if op == "^":
            if not is_gf(lv):
                err(name, "پایهٔ ^ آرایهٔ GF است")
            x, m, prim = gf_parts(lv)
            e = scalar(name, rv, "توان")
            if e != int(e):
                err(name, "توان ماتریسی GF عدد صحیح است")
            e = int(e)
            a = x.astype(int)
            if a.size == 1:
                return make_gf(
                    np.array([[gf_pow_elem(int(a.ravel()[0]),
                                            e, prim, m)]]),
                    m, prim)
            if a.shape[0] != a.shape[1]:
                err(name, "توان ماتریسی GF ماتریس مربعی "
                          "می‌خواهد")
            if e < 0:
                a = gf_solve(name, a,
                             np.eye(a.shape[0], dtype=int),
                             m, prim)
                e = -e
            result = np.eye(a.shape[0], dtype=int)
            while e:
                if e & 1:
                    result = gf_matmul(name, result, a, m, prim)
                a = gf_matmul(name, a, a, m, prim)
                e >>= 1
            return make_gf(result, m, prim)
        return None

    PREV_BINOP = getattr(_mr, "_SYS_BINOP_HOOK", None)
    PREV_UNOP = getattr(_mr, "_SYS_UNOP_HOOK", None)
    PREV_TRANSPOSE = getattr(_mr, "_FIXED_TRANSPOSE_HOOK",
                             None)
    PREV_STRUCT_CALL = getattr(_mr, "_STRUCT_CALL_HOOK", None)

    def binop_hook(op, lv, rv):
        if is_gf(lv) or is_gf(rv):
            out = gf_binop(op, lv, rv)
            if out is not None:
                return out
        if PREV_BINOP is not None:
            return PREV_BINOP(op, lv, rv)
        return None

    def unop_hook(op, v):
        if is_gf(v):
            if op in ("-", "+"):
                return v
            if op == "~":
                return gf_parts(v)[0] == 0
            return None
        if PREV_UNOP is not None:
            return PREV_UNOP(op, v)
        return None

    def transpose_hook(v, conjugate):
        if is_gf(v):
            x, m, prim = gf_parts(v)
            return make_gf(x.T.copy(), m, prim)
        if PREV_TRANSPOSE is not None:
            return PREV_TRANSPOSE(v, conjugate)
        return None

    def struct_call_hook(it, obj):
        if is_gf(obj):
            x, m, prim = gf_parts(obj)

            def evaluator(args):
                if len(args) == 1:
                    idx = mat("gf", args[0], "اندیس")
                    if np.any(idx != np.round(idx)):
                        err("gf", "اندیس عدد صحیح است")
                    flat = idx.astype(int).ravel()
                    if np.any(flat < 1) \
                            or np.any(flat > x.size):
                        err("gf", "اندیس بیرون از محدوده است")
                    picked = x.ravel(order="F")[flat - 1]
                    return make_gf(picked.reshape(idx.shape),
                                   m, prim)
                if len(args) == 2:
                    rows = mat("gf", args[0], "اندیس سطر")
                    cols = mat("gf", args[1], "اندیس ستون")
                    if np.any(rows != np.round(rows)) \
                            or np.any(cols != np.round(cols)):
                        err("gf", "اندیس عدد صحیح است")
                    r = rows.astype(int).ravel()
                    c = cols.astype(int).ravel()
                    if np.any(r < 1) or np.any(r > x.shape[0]) \
                            or np.any(c < 1) \
                            or np.any(c > x.shape[1]):
                        err("gf", "اندیس بیرون از محدوده است")
                    return make_gf(x[np.ix_(r - 1, c - 1)],
                                   m, prim)
                err("gf", "نمایه‌سازی GF یک یا دو اندیس "
                          "می‌خواهد")
            return evaluator
        if PREV_STRUCT_CALL is not None:
            return PREV_STRUCT_CALL(it, obj)
        return None

    _mr._SYS_BINOP_HOOK = binop_hook
    _mr._SYS_UNOP_HOOK = unop_hook
    _mr._FIXED_TRANSPOSE_HOOK = transpose_hook
    _mr._STRUCT_CALL_HOOK = struct_call_hook

    CLASS_TYPES = ("gf", "crcConfig", "ldpcEncoderConfig",
                   "ldpcDecoderConfig")

    def b_class(it, a):
        if a and type_of(a[0]) in CLASS_TYPES:
            return type_of(a[0])
        return delegate("class", it, a)

    def b_isa(it, a):
        if len(a) >= 2 and type_of(a[0]) in CLASS_TYPES:
            want = text_of(a[1])
            return np.array([[type_of(a[0]) == want]])
        return delegate("isa", it, a)

    def b_double(it, a):
        if a and is_gf(a[0]):
            return gf_parts(a[0])[0].copy()
        return delegate("double", it, a)

    def b_size(it, a):
        if a and is_gf(a[0]):
            shape = gf_parts(a[0])[0].shape
            if len(a) > 1:
                dim = int_scalar("size", a[1], "dim", lo=1)
                value = shape[dim - 1] if dim <= 2 else 1
                return np.array([[float(value)]])
            return np.array([[float(shape[0]),
                              float(shape[1])]])
        return delegate("size", it, a)

    def b_numel(it, a):
        if a and is_gf(a[0]):
            return np.array([[float(gf_parts(a[0])[0].size)]])
        return delegate("numel", it, a)

    def gf_reduce(name, a, multiply):
        x, m, prim = gf_parts(a[0])
        values = x.astype(int)
        dim = None
        if len(a) > 1 and not is_empty(a[1]):
            if text_of(a[1]) is not None:
                if text_of(a[1]).strip().lower() != "all":
                    err(name, "dim عدد یا 'all' است")
            else:
                dim = int_scalar(name, a[1], "dim", lo=1, hi=2)
        if dim is None:
            dim = 1 if values.shape[0] != 1 else 2
        axis = dim - 1 if dim else None
        if axis is None:
            seqs = [values.ravel(order="F")]
            shape = (1, 1)
        elif axis == 0:
            seqs = [values[:, j] for j in range(values.shape[1])]
            shape = (1, values.shape[1])
        else:
            seqs = [values[i, :] for i in range(values.shape[0])]
            shape = (values.shape[0], 1)
        out = []
        for seq in seqs:
            acc = 1 if multiply else 0
            for v in seq:
                acc = gf_mul_elem(acc, int(v), prim, m) \
                    if multiply else acc ^ int(v)
            out.append(acc)
        return make_gf(np.array(out, dtype=float).reshape(shape),
                       m, prim)

    def b_sum(it, a):
        if a and is_gf(a[0]):
            return gf_reduce("sum", a, False)
        return delegate("sum", it, a)

    def b_prod(it, a):
        if a and is_gf(a[0]):
            return gf_reduce("prod", a, True)
        return delegate("prod", it, a)

    def b_inv(it, a):
        if a and is_gf(a[0]):
            x, m, prim = gf_parts(a[0])
            values = x.astype(int)
            if values.size == 1:
                if values.ravel()[0] == 0:
                    err("inv", "وارون صفر در GF نیست")
                return make_gf(np.array([[gf_pow_elem(
                    int(values.ravel()[0]), -1, prim, m)]]),
                    m, prim)
            solved = gf_solve(
                "inv", values,
                np.eye(values.shape[0], dtype=int), m, prim)
            return make_gf(solved, m, prim)
        return delegate("inv", it, a)

    def b_det(it, a):
        if a and is_gf(a[0]):
            x, m, prim = gf_parts(a[0])
            values = x.astype(int)
            if values.shape[0] != values.shape[1]:
                err("det", "ماتریس GF مربعی است")
            n = values.shape[0]
            work = values.copy()
            det_value = 1
            for c in range(n):
                pivot = None
                for i in range(c, n):
                    if work[i, c]:
                        pivot = i
                        break
                if pivot is None:
                    return make_gf(np.zeros((1, 1)), m, prim)
                if pivot != c:
                    work[[c, pivot]] = work[[pivot, c]]
                det_value = gf_mul_elem(
                    det_value, int(work[c, c]), prim, m)
                inv = gf_pow_elem(int(work[c, c]), -1, prim, m)
                for i in range(c + 1, n):
                    if work[i, c]:
                        factor = gf_mul_elem(
                            int(work[i, c]), inv, prim, m)
                        work[i] = [int(v) ^ gf_mul_elem(
                            factor, int(w), prim, m)
                            for v, w in zip(work[i], work[c])]
            return make_gf(np.array([[float(det_value)]]),
                           m, prim)
        return delegate("det", it, a)

    # ---------- D3: LDPC decoder remainder ----------
    WLAN_P = [
        [17, 13, 8, 21, 9, 3, 18, 12, 10, 0, 4, 15, 19, 2, 5,
         10, 26, 19, 13, 13, 1, 0, -1, -1],
        [3, 12, 11, 14, 11, 25, 5, 18, 0, 9, 2, 26, 26, 10,
         24, 7, 14, 20, 4, 2, -1, 0, 0, -1],
        [22, 16, 4, 3, 10, 21, 12, 5, 21, 14, 19, 5, -1, 8,
         5, 18, 11, 5, 5, 15, 0, -1, 0, 0],
        [7, 7, 14, 14, 4, 16, 16, 24, 24, 10, 1, 7, 15, 6,
         10, 26, 8, 18, 21, 14, 1, -1, -1, 0],
    ]

    def quasi_matrix(name, block_size, proto):
        if np.any(proto != np.round(proto)) \
                or np.any(proto < -1) \
                or np.any(proto >= block_size):
            err(name, "درایه‌های ماتریس نمونه صحیح در "
                      "[-1,blockSize-1] هستند")
        rows, cols = proto.shape
        h = np.zeros((rows * block_size, cols * block_size))
        for i in range(rows):
            for j in range(cols):
                shift = int(proto[i, j])
                if shift < 0:
                    continue
                for r in range(block_size):
                    h[i * block_size + r,
                      j * block_size
                      + (r + shift) % block_size] = 1.0
        return h

    def b_ldpc_quasi(it, a):
        name = "ldpcQuasiCyclicMatrix"
        if len(a) != 2:
            err(name, "H = ldpcQuasiCyclicMatrix(blockSize,P)")
        block_size = int_scalar(name, a[0], "blockSize", lo=1)
        proto = mat(name, a[1], "P")
        return quasi_matrix(name, block_size, proto)

    def ldpc_config(kind, h, algorithm=None):
        rows, cols = h.shape
        fields = {
            "Type": kind,
            "ParityCheckMatrix": np.asarray(h, dtype=float),
        }
        if algorithm is not None:
            fields["Algorithm"] = algorithm
        fields.update({
            "BlockLength": np.array([[float(cols)]]),
            "NumInformationBits": np.array(
                [[float(cols - rows)]]),
            "NumParityCheckBits": np.array([[float(rows)]]),
            "CodeRate": np.array([[(cols - rows) / cols]]),
        })
        if algorithm is not None:
            fields["NumRowsPerLayer"] = np.array(
                [[float(rows)]])
        return struct(fields)

    def default_h():
        return quasi_matrix("ldpcEncoderConfig", 27,
                            np.array(WLAN_P, dtype=float))

    def b_ldpc_encoder_config(it, a):
        name = "ldpcEncoderConfig"
        if not a:
            return ldpc_config(name, default_h())
        if type_of(a[0]) == "ldpcDecoderConfig":
            h = np.asarray(
                a[0].data[0][0]["ParityCheckMatrix"], float)
            return ldpc_config(name, h)
        return delegate(name, it, a)

    LDPC_ALGORITHMS = ("bp", "layered-bp", "norm-min-sum",
                       "offset-min-sum")

    def b_ldpc_decoder_config(it, a):
        name = "ldpcDecoderConfig"
        algorithm = "bp"
        if not a:
            return ldpc_config(name, default_h(), algorithm)
        if len(a) > 2:
            err(name, "decodercfg = ldpcDecoderConfig(H,alg)")
        if len(a) == 2:
            algorithm = text_of(a[1])
            if algorithm is None or algorithm.strip().lower() \
                    not in LDPC_ALGORITHMS:
                err(name, "alg یکی از 'bp' و 'layered-bp' و "
                          "'norm-min-sum' و 'offset-min-sum' "
                          "است")
            algorithm = algorithm.strip().lower()
        if type_of(a[0]) in ("ldpcEncoderConfig",
                             "ldpcDecoderConfig"):
            h = np.asarray(
                a[0].data[0][0]["ParityCheckMatrix"], float)
            if len(a) == 1 \
                    and type_of(a[0]) == "ldpcDecoderConfig":
                algorithm = a[0].data[0][0].get(
                    "Algorithm", "bp")
            return ldpc_config(name, h, algorithm)
        h = mat(name, a[0], "ParityCheckMatrix")
        if np.any((h != 0) & (h != 1)):
            err(name, "ParityCheckMatrix دودویی است")
        rows, cols = h.shape
        if cols <= rows or rows < 1:
            err(name, "H ابعاد (N-K)xN با N>K دارد")
        return ldpc_config(name, h, algorithm)

    def ldpc_decode_column(llr, h, max_iter, algorithm,
                           scaling, offset, termination):
        rows, cols = h.shape
        checks = [np.nonzero(h[i])[0] for i in range(rows)]
        # message check->variable, stored per check row
        msg = [np.zeros(len(c)) for c in checks]
        total = llr.copy()
        actual = max_iter
        hard = (total < 0).astype(int)
        for iteration in range(1, max_iter + 1):
            if algorithm == "bp":
                # flooding: variable->check from previous total
                new_msg = []
                for i, cols_i in enumerate(checks):
                    incoming = total[cols_i] - msg[i]
                    out = np.zeros(len(cols_i))
                    for j in range(len(cols_i)):
                        others = np.delete(incoming, j)
                        if len(others) == 0:
                            out[j] = 0.0
                            continue
                        clipped = np.clip(others, -30.0, 30.0)
                        prod = np.prod(np.tanh(clipped / 2.0))
                        prod = np.clip(prod, -1 + 1e-12,
                                       1 - 1e-12)
                        out[j] = 2.0 * np.arctanh(prod)
                    new_msg.append(out)
                total = llr.copy()
                for i, cols_i in enumerate(checks):
                    total[cols_i] += new_msg[i]
                msg = new_msg
            else:
                # layered: rows in order, totals updated in place
                for i, cols_i in enumerate(checks):
                    incoming = total[cols_i] - msg[i]
                    out = np.zeros(len(cols_i))
                    for j in range(len(cols_i)):
                        others = np.delete(incoming, j)
                        if len(others) == 0:
                            continue
                        sign = np.prod(np.sign(others))
                        magnitude = np.min(np.abs(others))
                        if algorithm == "layered-bp":
                            clipped = np.clip(others, -30.0,
                                              30.0)
                            prod = np.prod(
                                np.tanh(clipped / 2.0))
                            prod = np.clip(prod, -1 + 1e-12,
                                           1 - 1e-12)
                            out[j] = 2.0 * np.arctanh(prod)
                        elif algorithm == "norm-min-sum":
                            out[j] = scaling * sign * magnitude
                        else:
                            out[j] = sign * max(
                                magnitude - offset, 0.0)
                    total[cols_i] += out - msg[i]
                    msg[i] = out
            hard = (total < 0).astype(int)
            if termination == "early" \
                    and np.all((h.astype(int) @ hard) % 2 == 0):
                actual = iteration
                break
        parity = (h.astype(int) @ hard) % 2
        return total, hard, actual, parity

    def b_ldpc_decode(it, a):
        name = "ldpcDecode"
        if len(a) < 3:
            err(name, "[y,actualNumIter,finalParityChecks] = "
                      "ldpcDecode(llr,decodercfg,maxNumIter)")
        llr = mat(name, a[0], "llr")
        if type_of(a[1]) != "ldpcDecoderConfig":
            err(name, "decodercfg از ldpcDecoderConfig است")
        cfg = a[1].data[0][0]
        h = np.asarray(cfg["ParityCheckMatrix"], float)
        algorithm = cfg.get("Algorithm", "bp")
        max_iter = int_scalar(name, a[2], "maxNumIter", lo=1)
        opts = nv_pairs(
            name, a[3:],
            ["OutputFormat", "DecisionType",
             "MinSumScalingFactor", "MinSumOffset",
             "Termination"]) if len(a) > 3 else {}
        output_format = (text_of(opts.get("OutputFormat"))
                         or "info").strip().lower()
        if output_format not in ("info", "whole"):
            err(name, "OutputFormat یکی از 'info' و 'whole' "
                      "است")
        decision = (text_of(opts.get("DecisionType"))
                    or "hard").strip().lower()
        if decision not in ("hard", "soft"):
            err(name, "DecisionType یکی از 'hard' و 'soft' "
                      "است")
        scaling = scalar(name, opts["MinSumScalingFactor"],
                         "MinSumScalingFactor") \
            if "MinSumScalingFactor" in opts else 0.75
        if not 0.0 < scaling <= 1.0:
            err(name, "MinSumScalingFactor در (0,1] است")
        offset = scalar(name, opts["MinSumOffset"],
                        "MinSumOffset") \
            if "MinSumOffset" in opts else 0.5
        if offset < 0:
            err(name, "MinSumOffset نامنفی است")
        termination = (text_of(opts.get("Termination"))
                       or "early").strip().lower()
        if termination not in ("early", "max"):
            err(name, "Termination یکی از 'early' و 'max' "
                      "است")
        rows, cols = h.shape
        if llr.shape[0] != cols:
            err(name, f"llr در هر ستون {cols} مقدار دارد")
        k = cols - rows
        out_cols, actuals, parity_cols = [], [], []
        for col in range(llr.shape[1]):
            total, hard, actual, parity = ldpc_decode_column(
                llr[:, col].astype(float), h, max_iter,
                algorithm, scaling, offset, termination)
            values = hard.astype(float) if decision == "hard" \
                else total
            out_cols.append(values if output_format == "whole"
                            else values[:k])
            actuals.append(float(actual))
            parity_cols.append(parity.astype(float))
        return multi_out(it, [
            np.array(out_cols, dtype=float).T,
            np.array([actuals], dtype=float),
            np.array(parity_cols, dtype=float).T])

    # ---------- D4: documented semianalytic types ----------
    SEMI_TYPES = {
        "psk/nondiff": (2, 4, 8, 16, 32, 64),
        "psk/diff": (2, 4),
        "dpsk": (2, 4),
        "oqpsk": (4,),
        "msk/diff": (2,),
        "msk/nondiff": (2,),
    }

    def qfunc(x):
        from scipy.special import erfc
        return 0.5 * erfc(np.asarray(x, dtype=float)
                          / math.sqrt(2.0))

    def wedge_correct_prob(r, target_angle, m, sigma):
        normals = []
        for sign in (-1.0, 1.0):
            edge = target_angle + sign * math.pi / m
            normals.append(np.array(
                [sign * math.sin(edge),
                 -sign * math.cos(edge)]))
        thetas = np.linspace(0.0, 2.0 * math.pi, 721)[:-1]
        dirs = np.vstack([np.cos(thetas), np.sin(thetas)])
        r_vec = np.array([r.real, r.imag])
        rho_lo = np.zeros(len(thetas))
        rho_hi = np.full(len(thetas), np.inf)
        feasible = np.ones(len(thetas), dtype=bool)
        for normal in normals:
            alpha = float(normal @ r_vec)
            beta = normal @ dirs
            pos = beta > 1e-15
            neg = beta < -1e-15
            rho_lo[pos] = np.maximum(rho_lo[pos],
                                     -alpha / beta[pos])
            rho_hi[neg] = np.minimum(rho_hi[neg],
                                     -alpha / beta[neg])
            feasible &= ~((np.abs(beta) <= 1e-15)
                          & (alpha < 0))
        rho_lo = np.maximum(rho_lo, 0.0)
        ok = feasible & (rho_hi > rho_lo)
        with np.errstate(all="ignore"):
            seg = np.exp(-rho_lo ** 2 / (2.0 * sigma ** 2)) \
                - np.where(np.isinf(rho_hi), 0.0,
                           np.exp(-rho_hi ** 2
                                  / (2.0 * sigma ** 2)))
        return float(np.mean(np.where(ok, seg, 0.0)))

    def b_semianalytic(it, a):
        name = "semianalytic"
        if len(a) < 5:
            err(name, "ber = semianalytic(txsig,rxsig,modtype,"
                      "M,Nsamp,num,den,EbNo)")
        modtype = text_of(a[2])
        if modtype is None:
            err(name, "modtype رشته است")
        modtype = modtype.strip().lower()
        if modtype in ("pam", "psk", "qam"):
            return delegate(name, it, a)
        if modtype not in SEMI_TYPES:
            err(name, "modtype مستند یکی از 'dpsk' و "
                      "'msk/diff' و 'msk/nondiff' و 'psk/diff' "
                      "و 'psk/nondiff' و 'oqpsk' و 'qam' است")
        m = int_scalar(name, a[3], "M", lo=2)
        if m not in SEMI_TYPES[modtype]:
            err(name, f"M برای {modtype} یکی از "
                      f"{SEMI_TYPES[modtype]} است")
        k = int(round(math.log2(m)))
        nsamp = int_scalar(name, a[4], "Nsamp", lo=1)
        tx = mat(name, a[0], "txsig",
                 complex_ok=True).ravel(order="F")
        rx = mat(name, a[1], "rxsig",
                 complex_ok=True).ravel(order="F")
        if len(tx) != len(rx) or len(tx) < nsamp:
            err(name, "txsig و rxsig هم‌طول و دست‌کم Nsamp")
        rest = list(a[5:])
        long_filter = modtype in ("oqpsk", "msk/diff",
                                  "msk/nondiff")
        default_filter = len(rest) < 2
        if default_filter:
            length = 2 * nsamp if long_filter else nsamp
            num = np.ones(length) / length
            den = np.array([1.0])
        else:
            num = mat(name, rest[0], "num").ravel(order="F")
            den = mat(name, rest[1], "den").ravel(order="F")
            rest = rest[2:]
        ebno = mat(name, rest[0], "EbNo") if rest \
            else np.arange(0.0, 21.0).reshape(1, -1)
        from scipy.signal import lfilter
        rx_filt = lfilter(num, den, rx)
        rx_sym = rx_filt[nsamp - 1::nsamp]
        tx_sym = tx[0::nsamp]
        n = min(len(rx_sym), len(tx_sym))
        rx_sym, tx_sym = rx_sym[:n], tx_sym[:n]
        avgpower_tx = float(np.mean(np.abs(tx) ** 2))
        if avgpower_tx <= 0:
            err(name, "txsig توان مثبت دارد")
        delta = np.zeros(max(64, 8 * nsamp + len(num)
                             + len(den)))
        delta[0] = 1.0
        h = lfilter(num, den, delta)
        basis = 2 * nsamp if (default_filter
                              and long_filter) else nsamp
        gain = math.sqrt(basis * float(np.sum(np.abs(h) ** 2)))
        pts = np.exp(2j * math.pi * np.arange(m) / m) \
            * math.sqrt(avgpower_tx)
        tx_idx = np.argmin(
            np.abs(tx_sym[:, None] - pts[None, :]), axis=1)
        bers = []
        for eb in ebno.ravel(order="F"):
            gamma = 10.0 ** (eb / 10.0)
            sigma = gain * math.sqrt(
                avgpower_tx / (2.0 * k * gamma))
            ser = sum(
                1.0 - wedge_correct_prob(
                    r, math.atan2(pts[ti].imag, pts[ti].real),
                    m, sigma)
                for r, ti in zip(rx_sym, tx_idx))
            base = ser / n / k
            if modtype in ("psk/diff", "msk/diff"):
                ber = 2.0 * base * (1.0 - base)
            elif modtype == "dpsk":
                # effective Eb/N0 from the nondifferential
                # BER, then the exact differential-detection
                # curve (berawgn) at that Eb/N0
                from scipy.special import ndtri
                clipped = min(max(base, 1e-15), 0.499999)
                z = float(ndtri(1.0 - clipped))
                gamma_eff = z * z / 2.0
                if m == 2:
                    ber = 0.5 * math.exp(-gamma_eff)
                else:
                    eb_eff = 10.0 * math.log10(
                        max(gamma_eff, 1e-15))
                    ber = float(np.asarray(call_orig(
                        "berawgn", it,
                        [np.array([[eb_eff]]), "dpsk",
                         np.array([[4.0]])]),
                        dtype=float).ravel()[0])
            else:
                ber = base
            bers.append(ber)
        ber = np.array(bers).reshape(ebno.shape, order="F")
        avgampl = np.array([[complex(np.mean(rx_sym))]])
        avgpower = np.array(
            [[float(np.mean(np.abs(rx_sym) ** 2))]])
        return multi_out(it, [ber, avgampl, avgpower])

    # ---------- D5/D7: berfit ----------
    BERFIT_TYPES = ("exp", "exp+const", "polyRatio",
                    "doubleExp+const")

    def berfit_model(kind, coeffs, x):
        x = np.asarray(x, dtype=float)
        if kind == "exp":
            a1, a2, a3, a4 = coeffs
            return a1 * np.exp(
                -a4 * np.maximum(x - a2, 0.0) ** a3)
        if kind == "exp+const":
            return berfit_model("exp", coeffs[:4], x) \
                + coeffs[4]
        if kind == "doubleExp+const":
            return berfit_model("exp", coeffs[:4], x) \
                + berfit_model("exp", coeffs[4:8], x) \
                + coeffs[8]
        a1, a2, a3, a4, a5, a6 = coeffs
        return (a1 * x ** 2 + a2 * x + a3) \
            / (x ** 3 + a4 * x ** 2 + a5 * x + a6)

    class _BudgetExceeded(Exception):
        pass

    def nelder_mead(objective, x0, max_fev, max_iter,
                    tol_x, tol_fun):
        """MATLAB fminsearch simplex; returns coeffs, value,
        funcCount, iterations, capped flag."""
        x0 = np.array(x0, dtype=float)
        n = len(x0)
        count = [0]

        def evaluate(point):
            if count[0] >= max_fev + 1:
                raise _BudgetExceeded
            count[0] += 1
            return objective(point)

        v = np.zeros((n, n + 1))
        v[:, 0] = x0
        for j in range(n):
            y = x0.copy()
            y[j] = y[j] * 1.05 if y[j] != 0 else 0.00025
            v[:, j + 1] = y
        capped = False
        iterations = 0
        try:
            fv = np.array([evaluate(v[:, i])
                           for i in range(n + 1)])
            while count[0] <= max_fev \
                    and iterations < max_iter:
                order = np.argsort(fv, kind="stable")
                v, fv = v[:, order], fv[order]
                if np.max(np.abs(v[:, 1:] - v[:, [0]])) \
                        <= tol_x and np.max(
                            np.abs(fv[1:] - fv[0])) <= tol_fun:
                    break
                iterations += 1
                centroid = v[:, :n].mean(axis=1)
                xr = 2.0 * centroid - v[:, n]
                fr = evaluate(xr)
                if fr < fv[0]:
                    xe = 3.0 * centroid - 2.0 * v[:, n]
                    fe = evaluate(xe)
                    if fe < fr:
                        v[:, n], fv[n] = xe, fe
                    else:
                        v[:, n], fv[n] = xr, fr
                elif fr < fv[n - 1]:
                    v[:, n], fv[n] = xr, fr
                elif fr < fv[n]:
                    xc = 1.5 * centroid - 0.5 * v[:, n]
                    fc = evaluate(xc)
                    if fc <= fr:
                        v[:, n], fv[n] = xc, fc
                    else:
                        for j in range(1, n + 1):
                            v[:, j] = v[:, 0] + 0.5 * (
                                v[:, j] - v[:, 0])
                            fv[j] = evaluate(v[:, j])
                else:
                    xc = 0.5 * centroid + 0.5 * v[:, n]
                    fc = evaluate(xc)
                    if fc < fv[n]:
                        v[:, n], fv[n] = xc, fc
                    else:
                        for j in range(1, n + 1):
                            v[:, j] = v[:, 0] + 0.5 * (
                                v[:, j] - v[:, 0])
                            fv[j] = evaluate(v[:, j])
            else:
                capped = True
            if count[0] > max_fev or iterations >= max_iter:
                capped = True
        except _BudgetExceeded:
            capped = True
            order = np.argsort(fv, kind="stable")
            v, fv = v[:, order], fv[order]
            return v[:, 0], float(fv[0]), count[0], \
                iterations, capped
        order = np.argsort(fv, kind="stable")
        v, fv = v[:, order], fv[order]
        return v[:, 0], float(fv[0]), count[0], iterations, \
            capped

    def berfit_one(kind, x, log_emp, x_fit, options):
        emp = np.exp(log_emp)

        def objective(c):
            with np.errstate(all="ignore"):
                f = berfit_model(kind, c, x)
            if not np.all(np.isfinite(f)) or np.any(f <= 0):
                return 1e100
            r = np.log(f) - log_emp
            return float(r @ r)

        ncoef = {"exp": 4, "exp+const": 5, "polyRatio": 6,
                 "doubleExp+const": 9}[kind]
        a1 = float(emp[0])
        extra = {
            "exp": [[a1, 0.0, 0.5, 0.5], [1.0, 0.0, 0.3, 1.0]],
            "exp+const": [[a1, 0.0, 0.5, 0.5, emp[-1] / 2],
                          [a1, 0.0, 1.0, 0.1, 0.0]],
            "doubleExp+const": [[a1 / 2, 0.0, 0.5, 0.5,
                                 a1 / 2, 0.0, 1.0, 0.05,
                                 emp[-1] / 2]],
            "polyRatio": [[0.0, 0.0, a1, 0.0, 0.0, 1.0],
                          [a1, 0.0, 0.0, 1.0, 0.0, 1.0]],
        }[kind]
        starts = [[1.0] * ncoef] + extra
        budget = options["MaxFunEvals"]
        best = None
        total_fev = 0
        total_iter = 0
        capped = False
        for c0 in starts:
            remaining = budget - total_fev
            if remaining < ncoef + 2:
                break
            coeffs, value, fev, iterations, hit = \
                nelder_mead(objective, c0, remaining,
                            options["MaxIter"],
                            options["TolX"],
                            options["TolFun"])
            total_fev += fev
            total_iter += iterations
            capped = capped or hit
            if best is None or value < best[1]:
                best = (coeffs, value)
            if hit and total_fev > budget:
                break
        coeffs, sse = best
        with np.errstate(all="ignore"):
            fitted = berfit_model(kind, coeffs, x_fit)
        valid = np.all(np.isfinite(fitted)) \
            and np.all(fitted >= 0) and np.all(fitted <= 1) \
            and np.all(np.diff(fitted) <= 1e-12)
        return coeffs, sse, fitted, valid, total_fev, \
            total_iter, capped

    def b_berfit(it, a):
        name = "berfit"
        if len(a) < 2:
            err(name, "fitber = berfit(empEbNo,empber,fitEbNo,"
                      "options,fittype)")
        emp_ebno = mat(name, a[0], "empEbNo")
        emp_ber = mat(name, a[1], "empber")
        if emp_ebno.size != emp_ber.size or emp_ebno.size < 4:
            err(name, "empEbNo و empber هم‌طول و دست‌کم ۴ نقطه")
        emp_x = emp_ebno.ravel(order="F")
        emp_y = emp_ber.ravel(order="F")
        if np.any(np.diff(emp_x) <= 0):
            err(name, "empEbNo صعودی است")
        if np.any(emp_y < 0) or np.any(emp_y > 1):
            err(name, "empber در [0,1] است")
        # zero empirical BER has no logarithm; drop those
        # points (documented objective is log-domain)
        positive = emp_y > 0
        if np.sum(positive) < 4:
            err(name, "دست‌کم ۴ نقطهٔ empber مثبت لازم است")
        emp_x_fit = emp_x[positive]
        emp_y_fit = emp_y[positive]
        fit_ebno = emp_ebno
        if len(a) > 2 and not is_empty(a[2]):
            fit_ebno = mat(name, a[2], "fitEbNo")
            if fit_ebno.size < emp_ebno.size:
                err(name, "طول fitEbNo دست‌کم empEbNo است")
            if np.any(np.diff(fit_ebno.ravel(order="F")) < 0):
                err(name, "fitEbNo صعودی است")
        options = {"Display": "off", "MaxFunEvals": 10000,
                   "MaxIter": 10000, "TolFun": 1e-4,
                   "TolX": 1e-4}
        if len(a) > 3 and not is_empty(a[3]):
            if not isinstance(a[3], StructArray) \
                    or a[3].shape != (1, 1):
                err(name, "options ساختار optimset است یا []")
            given = a[3].data[0][0]
            for key, value in given.items():
                if is_empty(value):
                    continue
                match = [k for k in
                         list(options)
                         + ["MaxFunctionEvaluations",
                            "MaxIterations"]
                         if k.lower() == key.lower()]
                if not match:
                    continue
                field = match[0]
                if field == "Display":
                    display = text_of(value)
                    if display is None or display.strip().lower() \
                            not in ("off", "iter", "final",
                                    "notify"):
                        err(name, "Display یکی از 'off' و "
                                  "'iter' و 'final' و "
                                  "'notify' است")
                    options["Display"] = display.strip().lower()
                else:
                    number = scalar(name, value, field)
                    if number <= 0:
                        err(name, f"{field} مثبت است")
                    canonical = {
                        "MaxFunctionEvaluations":
                            "MaxFunEvals",
                        "MaxIterations": "MaxIter",
                    }.get(field, field)
                    options[canonical] = int(number) \
                        if canonical in ("MaxFunEvals",
                                         "MaxIter") else number
        fittype = None
        if len(a) > 4:
            fittype = text_of(a[4])
            if fittype is None:
                err(name, "fittype رشته است")
            match = [t for t in BERFIT_TYPES + ("all",)
                     if t.lower() == fittype.strip().lower()]
            if not match:
                err(name, "fittype یکی از 'exp' و 'exp+const' و "
                          "'polyRatio' و 'doubleExp+const' و "
                          "'all' است")
            fittype = match[0]
        x = 10.0 ** (emp_x_fit / 10.0)
        x_fit = 10.0 ** (fit_ebno.ravel(order="F") / 10.0)
        kinds = ("exp", "exp+const", "polyRatio") \
            if fittype is None else \
            BERFIT_TYPES if fittype == "all" else (fittype,)
        results = []
        for kind in kinds:
            coeffs, sse, fitted, valid, fev, iterations, \
                capped = berfit_one(
                    kind, x, np.log(emp_y_fit), x_fit, options)
            results.append((kind, coeffs, sse, fitted, valid,
                            fev, iterations, capped))
        valid_results = [r for r in results if r[4]]
        if valid_results:
            kind, coeffs, sse, fitted, _v, fev, iterations, \
                capped = min(valid_results, key=lambda r: r[2])
            exit_state = (
                "The maximum number of function evaluations "
                "was exceeded." if capped else
                "The curve fit converged to a solution.")
            coeffs_out = coeffs.reshape(-1, 1)
        else:
            kind, _c, sse, fitted, _v, fev, iterations, \
                capped = min(results, key=lambda r: r[2])
            fitted = np.full_like(fitted, np.nan)
            exit_state = "No desirable fit was found."
            coeffs_out = np.zeros((0, 0))
        if options["Display"] in ("notify", "final", "iter") \
                and (capped or options["Display"] != "notify"):
            print(f"berfit: {exit_state} "
                  f"(funcCount={fev}, "
                  f"iterations={iterations})")
        fitber = fitted.reshape(fit_ebno.shape, order="F")
        if nout_of(it) == 0 or fittype == "all":
            # documented plotting form; log-domain BER plot
            try:
                if fittype == "all":
                    call_orig("plot", it, [
                        emp_x.reshape(-1, 1),
                        np.log10(np.maximum(
                            emp_y, 1e-300)).reshape(-1, 1)])
                    if "hold" in ORIG:
                        call_orig("hold", it, ["on"])
                    for _kind, _c, _s, fit_values, valid, \
                            _f, _i, _cap in results:
                        if valid:
                            call_orig("plot", it, [
                                fit_ebno.ravel(
                                    order="F").reshape(-1, 1),
                                np.log10(np.maximum(
                                    fit_values,
                                    1e-300)).reshape(-1, 1)])
                    if "hold" in ORIG:
                        call_orig("hold", it, ["off"])
                else:
                    call_orig("plot", it, [
                        emp_x.reshape(-1, 1),
                        np.log10(np.maximum(
                            emp_y, 1e-300)).reshape(-1, 1)])
                    if "hold" in ORIG:
                        call_orig("hold", it, ["on"])
                        call_orig("plot", it, [
                            fit_ebno.ravel(
                                order="F").reshape(-1, 1),
                            np.log10(np.maximum(
                                fitted, 1e-300)).reshape(-1, 1)])
                        call_orig("hold", it, ["off"])
            except EvalError:
                pass
        props = struct({
            "fitType": kind,
            "coeffs": coeffs_out,
            "sumSqErr": np.array([[sse]]),
            "exitState": exit_state,
            "funcCount": np.array([[float(fev)]]),
            "iterations": np.array([[float(iterations)]])})
        return multi_out(it, [fitber, props])

    # ---------- D6: field exponential format ----------
    def parse_field(name, v):
        field = mat(name, v, "field", finite=True)
        rows, m = field.shape
        if m < 1 or rows < 2:
            err(name, "field ماتریس gftuple همهٔ عنصرهاست")
        p = int(round(rows ** (1.0 / m)))
        if p < 2 or p ** m != rows:
            err(name, "field ابعاد p^m در m دارد")
        if any(p % d == 0 for d in range(2, int(p ** 0.5) + 1)):
            err(name, "p در field اول است")
        if np.any(field != np.round(field)) \
                or np.any(field < 0) or np.any(field >= p):
            err(name, "درایه‌های field صحیح در [0,p-1] هستند")
        tuples = [tuple(int(c) for c in row) for row in field]
        if tuples[0] != tuple([0] * m) \
                or tuples[1] != tuple([1] + [0] * (m - 1)) \
                or len(set(tuples)) != rows:
            err(name, "field از gftuple((-1:p^m-2)',m,p) است")
        lookup = {t: (None if i == 0 else i - 1)
                  for i, t in enumerate(tuples)}
        return {"p": p, "m": m, "q": rows, "tuples": tuples,
                "lookup": lookup}

    def field_element(name, value, field):
        if np.isinf(value) and value < 0:
            return None
        if value == -1:
            return None
        if value != int(value) or value < 0 \
                or value > field["q"] - 2:
            err(name, "عنصر نمای نمایی -Inf یا در "
                      "[0,p^m-2] است")
        return int(value)

    def field_tuple(field, element):
        if element is None:
            return tuple([0] * field["m"])
        return field["tuples"][element + 1]

    def field_add(field, x, y):
        p = field["p"]
        total = tuple((a + b) % p for a, b in zip(
            field_tuple(field, x), field_tuple(field, y)))
        return field["lookup"][total]

    def field_mul(field, x, y):
        if x is None or y is None:
            return None
        return (x + y) % (field["q"] - 1)

    def field_inv(field, x):
        if x is None:
            err("gf", "وارون صفر در میدان نیست")
        return (-x) % (field["q"] - 1)

    def field_neg(field, x):
        p = field["p"]
        total = tuple((-a) % p
                      for a in field_tuple(field, x))
        return field["lookup"][total]

    def field_matrix(name, v, field):
        a = mat(name, v, "ماتریس میدان", finite=False)
        return [[field_element(name, float(value), field)
                 for value in row] for row in a]

    def field_eliminate(matrix, field, rhs=None):
        rows = len(matrix)
        cols = len(matrix[0]) if rows else 0
        a = [list(row) for row in matrix]
        b = list(rhs) if rhs is not None else None
        pivots = []
        r = 0
        for c in range(cols):
            pivot = None
            for i in range(r, rows):
                if a[i][c] is not None:
                    pivot = i
                    break
            if pivot is None:
                continue
            a[r], a[pivot] = a[pivot], a[r]
            if b is not None:
                b[r], b[pivot] = b[pivot], b[r]
            inv = field_inv(field, a[r][c])
            a[r] = [field_mul(field, v, inv) for v in a[r]]
            if b is not None:
                b[r] = field_mul(field, b[r], inv)
            for i in range(rows):
                if i != r and a[i][c] is not None:
                    factor = a[i][c]
                    a[i] = [field_add(
                        field, v,
                        field_neg(field, field_mul(
                            field, factor, w)))
                        for v, w in zip(a[i], a[r])]
                    if b is not None:
                        b[i] = field_add(
                            field, b[i],
                            field_neg(field, field_mul(
                                field, factor, b[r])))
            pivots.append(c)
            r += 1
            if r == rows:
                break
        solution = None
        if b is not None:
            inconsistent = any(
                all(v is None for v in a[i]) and b[i] is not None
                for i in range(rows))
            if not inconsistent:
                solution = [None] * cols
                for i, c in enumerate(pivots):
                    solution[c] = b[i]
        return len(pivots), solution

    def exp_out(element):
        return -np.inf if element is None else float(element)

    def is_field_arg(v):
        return v is not None and not is_empty(v) \
            and text_of(v) is None \
            and not isinstance(v, (StructArray, CellArray,
                                   StringArray)) \
            and mat("gf", v, "p/field").size > 1

    def b_gfrank(it, a):
        if len(a) > 1 and is_field_arg(a[1]):
            field = parse_field("gfrank", a[1])
            matrix = field_matrix("gfrank", a[0], field)
            rank, _s = field_eliminate(matrix, field)
            return np.array([[float(rank)]])
        return delegate("gfrank", it, a)

    def b_gflineq(it, a):
        if len(a) > 2 and is_field_arg(a[2]):
            field = parse_field("gflineq", a[2])
            matrix = field_matrix("gflineq", a[0], field)
            rhs_mat = mat("gflineq", a[1], "b", finite=False)
            rhs = [field_element("gflineq", float(v), field)
                   for v in rhs_mat.ravel(order="F")]
            if len(rhs) != len(matrix):
                err("gflineq", "طول b شمار سطرهای a است")
            _rank, solution = field_eliminate(
                matrix, field, rhs)
            if solution is None:
                return multi_out(it, [np.zeros((0, 0)),
                                      np.array([[0.0]])])
            return multi_out(it, [
                np.array([[exp_out(v)] for v in solution],
                         dtype=float),
                np.array([[1.0]])])
        return delegate("gflineq", it, a)

    def b_gfroots(it, a):
        if len(a) > 1 and is_field_arg(a[1]):
            field = parse_field("gfroots", a[1])
            coeffs_mat = mat("gfroots", a[0], "a",
                             finite=False)
            if coeffs_mat.shape[0] != 1:
                err("gfroots", "a بردار سطری ضرایب صعودی است")
            coeffs = [field_element("gfroots", float(v), field)
                      for v in coeffs_mat.ravel()]
            roots = []
            candidates = [None] + list(range(field["q"] - 1))
            for candidate in candidates:
                value = None
                for coeff in coeffs[::-1]:
                    value = field_add(
                        field,
                        field_mul(field, value, candidate)
                        if value is not None else None,
                        coeff)
                if value is None:
                    roots.append(exp_out(candidate))
            return np.array(roots, dtype=float).reshape(-1, 1)
        return delegate("gfroots", it, a)

    override("class", b_class,
             "نام کلاس مستند gf و crcConfig و "
             "ldpcEncoderConfig و ldpcDecoderConfig")
    override("isa", b_isa, "isa برای همان کلاس‌های مستند")
    override("double", b_double, "double آرایهٔ GF مقدارهای آن")
    override("size", b_size, "size آرایهٔ GF ابعاد مقدارها")
    override("numel", b_numel, "numel آرایهٔ GF شمار عنصرها")
    override("sum", b_sum, "جمع GF(2^m)")
    override("prod", b_prod, "ضرب GF(2^m)")
    override("inv", b_inv, "وارون GF(2^m)")
    override("det", b_det, "دترمینان GF(2^m)")
    override("ldpcEncoderConfig", b_ldpc_encoder_config,
             "بی‌آرگومان ماتریس پیش‌فرض WLAN ‏108x648 و "
             "ساخت از ldpcDecoderConfig")
    override("semianalytic", b_semianalytic,
             "نوع‌های مستند dpsk و msk/diff و msk/nondiff و "
             "psk/diff و psk/nondiff و oqpsk")
    override("berfit", b_berfit,
             "صفر تجربی کنار گذاشته می‌شود، گزینه‌های "
             "optimset اعمال و بی‌خروجی رسم می‌شود")
    override("gfrank", b_gfrank,
             "قالب field نمای نمایی به‌صورت افزونه")
    override("gflineq", b_gflineq,
             "قالب field نمای نمایی به‌صورت افزونه")
    override("gfroots", b_gfroots,
             "قالب field نمای نمایی به‌صورت افزونه")

    new("ldpcQuasiCyclicMatrix", b_ldpc_quasi,
        "H = ldpcQuasiCyclicMatrix(blockSize,P)\n"
        "ماتریس بررسی توازن شبه‌چرخه‌ای: درایهٔ -1 زیرماتریس "
        "صفر، 0 همانی و n همانی چرخیده به اندازهٔ n است.\n"
        "مثال: H=ldpcQuasiCyclicMatrix(2,[0 -1;1 0]);"
        " s=sum(H(:))", (2, 1))
    new("ldpcDecoderConfig", b_ldpc_decoder_config,
        "decodercfg = ldpcDecoderConfig(H,alg)\n"
        "پیکربندی رمزگشای LDPC؛ بی‌آرگومان ماتریس پیش‌فرض "
        "WLAN نرخ ۵/۶ و alg یکی از 'bp' و 'layered-bp' و "
        "'norm-min-sum' و 'offset-min-sum' است.\n"
        "مثال: c=ldpcDecoderConfig([1 1 0 1 0;0 1 1 0 1]);"
        " s=c.NumInformationBits", (-1, 1))
    new("ldpcDecode", b_ldpc_decode,
        "[y,actualNumIter,finalParityChecks] = "
        "ldpcDecode(llr,decodercfg,maxNumIter)\n"
        "رمزگشایی LDPC از LLR با انتشار باور؛ گزینه‌های "
        "OutputFormat و DecisionType و MinSumScalingFactor "
        "و MinSumOffset و Termination.\n"
        "مثال: c=ldpcDecoderConfig([1 1 0 1 0;0 1 1 0 1]);"
        " y=ldpcDecode([5;-5;5;-5;5],c,10); s=y(1)", (-1, 3))
    return S
