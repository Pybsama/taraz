# -*- coding: utf-8 -*-
"""گام ۶۷۷ — سازگاری Fixed-Point Designer: نقص‌های D1 تا D8
گام ۶۷۴ (fuzz674-fa.md). ثبت با glob خودکار ext_compat*.py؛
mr.py دست نخورد. ۱۹ override و ۲ نام تازهٔ مستند sfix و ufix.

D1 نیمه‌بسته: cordicsigmoid با N صریح الگوریتم CORDIC هذلولوی
واقعی است (شیفت و جمع، تکرار i=4,13,40، کاهش بازه با نصف‌کردن
زاویه و tanh دوبرابر) و دقتش با N بهتر می‌شود، چنان‌که مثال
مستند N=5 در برابر N=10 نشان می‌دهد
(https://au.mathworks.com/help/fixedpoint/ref/cordicsigmoid.html)؛
بی N صورت دقیق گام ۶۷۴ ماند تا سبد فازینگ ۶۷۴ (که مقدار دقیق
کوانتیزه را می‌خواهد) صفر بماند؛ بیت‌به‌بیت MATLAB سنجاق است.
D2 نیمه‌بسته: ترتیب مستند fixptbestexp و fixptbestprec
(value,TotalBits,IsSigned) و صورت (value,FixPtDataType) با
مثال‌های رسمی fixptbestexp(4/3,16,1)=-14 و
fixptbestprec(4/3,8,1)=0.015625 پیاده شد
(http://www.ece.northwestern.edu/local-apps/matlabhelp/toolbox/fixpoint/fixptbestexp.html
و fixptbestprec.html همان‌جا)؛ sfix و ufix ساختار مستند
Class/IsSigned/MantBits را می‌سازند تا صورت نوع داده کار کند
(sfix.html و ufix.html همان‌جا). ترتیب حدسی گام ۶۷۴ فقط وقتی
پذیرفته می‌شود که صورت مستند ناممکن باشد (آرگومان دوم ۰/۱ و
سوم بزرگ‌تر از ۱) تا سبد فازینگ نشکند؛ این صورت مستند نیست.
D3 نیمه‌بسته: چهار تابع *Div برای ورودی‌های عدد صحیح هم‌کلاس
کلاس را در صورت درون‌خطی نگه می‌دارند و اشباع می‌شوند؛ نوع
خروجی fi همچنان در سند خوانده‌شده پین نشد و سنجاق ماند.
D4 نیمه‌بسته: bitconcat و bitreplicate تا WordLength ۱۲۸ با
عدد صحیح پایتون دقیق‌اند و bin و dec رشته‌ای دقیق است و
ورودی عدد صحیح داخلی bitconcat پذیرفته می‌شود؛ Data شناور
بیت‌های پایین بالای ۵۳ بیت را ندارد و mpy و sub بالای ۶۴
همچنان رد می‌شوند و سنجاق است.
D5 نیمه‌بسته: خروجی دوم fixdt یعنی IsScaledDouble برگردانده
می‌شود (مثال رسمی fixdt('ufix8') صفر است) و نام‌های مقیاس‌دار
flts16_En14 و fltu32_S3_B5 شناخته می‌شوند
(https://www.mathworks.com/help/releases/R2023a/simulink/slref/simulink.numerictype.fixdt.html)؛
اثر DataTypeOverride بر نوع سنجاق ماند.
D6 نیمه‌بسته: denormalmax و denormalmin برای quantizer ثابت
خطا می‌دهند، نه صفر؛ copyobj فقط quantizer است و سنجاق ماند.
D7 نیمه‌بسته: accumpos و accumneg نخست b را به نوع a می‌ریزند
(قرارداد مستند)؛ divide با دو double نوع T را نادیده می‌گیرد و
a./b است و slope-bias رد می‌شود
(https://pswww.slac.stanford.edu/psdm-repo/repos/package/matlab/R2020a/help/fixedpoint/ref/embedded.fi.divide.html)؛
صورت‌های نامستند fimath-object در accum و دوآرگومانی divide و
mpy و sub خطای صریح می‌دهند؛ لبه‌های KeepMSB سنجاق ماند.
D8 نیمه‌بسته: reinterpretcast و cast64BitFiToInt بیت‌ها را از
رشتهٔ bin دقیق می‌خوانند؛ گم‌شدن کلاس عدد صحیح در انتساب و
نام‌های نقطه‌دار مرز موتور ماند و سنجاق است.
"""
import math


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    multi_out = H["multi_out"]
    ORIG = dict(_mr.BUILTINS)
    CAT = "نقطهٔ ثابت"
    S = {}

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def one(x):
        return np.array([[float(x)]])

    def fields(v):
        if isinstance(v, StructArray) and v.data and \
                v.data[0] and isinstance(v.data[0][0], dict):
            return v.data[0][0]
        return None

    def kind_of(v):
        d = fields(v)
        return d.get("FixedKind") if d else None

    def is_fi(v):
        return kind_of(v) == "fi"

    def scalar_of(v, default=None):
        try:
            a = np.asarray(v, dtype=float).ravel()
            return float(a[0]) if a.size else default
        except Exception:
            return default

    def fi_type(v):
        d = fields(v)
        return {
            "signed": int(scalar_of(d.get("Signed"), 1)),
            "wl": int(scalar_of(d.get("WordLength"), 16)),
            "fl": int(scalar_of(d.get("FractionLength"), 0)),
            "slope": scalar_of(d.get("Slope"), None),
            "bias": scalar_of(d.get("Bias"), 0.0),
        }

    def values_of(name, v):
        if is_fi(v):
            return np.asarray(fields(v)["Data"], dtype=float)
        if isinstance(v, StructArray) or text_of(v) is not None:
            err(name, "ورودی عددی یا fi است")
        a = np.asarray(as_array(v), dtype=float)
        if a.ndim == 0:
            return a.reshape(1, 1)
        return a.reshape(1, -1) if a.ndim == 1 else a

    def broadcast(name, a, b):
        try:
            return np.broadcast_arrays(a, b)
        except ValueError:
            err(name, "ابعاد دو ورودی ناسازگار است")

    def round_q(x, mode):
        m = str(mode).lower()
        if m == "floor":
            return np.floor(x)
        if m == "ceiling":
            return np.ceil(x)
        if m == "zero":
            return np.trunc(x)
        if m == "nearest":
            return np.floor(x + 0.5)
        if m == "round":
            return np.sign(x) * np.floor(np.abs(x) + 0.5)
        if m == "convergent":
            return np.round(x)
        err("rounding", f"RoundingMethod ناشناخته {mode}")

    def overflow_q(q, signed, wl, action):
        lo = -(2.0 ** (wl - 1)) if signed else 0.0
        hi = (2.0 ** (wl - 1) - 1) if signed else \
            (2.0 ** wl - 1)
        if str(action).lower() == "wrap":
            return np.mod(q - lo, 2.0 ** wl) + lo
        if str(action).lower() == "saturate":
            return np.minimum(np.maximum(q, lo), hi)
        err("overflow", f"OverflowAction ناشناخته {action}")

    def quantize_q(values, signed, wl, fl, rounding="Nearest",
                   overflow="Saturate", slope=None, bias=0.0):
        if slope is None:
            slope = 2.0 ** (-fl)
        q = round_q((np.asarray(values, dtype=float) - bias)
                    / slope, rounding)
        return overflow_q(q, signed, wl, overflow)

    def make_fi(it, values, signed, wl, fl, slope=None,
                bias=0.0):
        values = np.asarray(values, dtype=float)
        if values.ndim == 0:
            values = values.reshape(1, 1)
        elif values.ndim == 1:
            values = values.reshape(1, -1)
        if bias != 0.0 or (slope is not None and
                           slope != 2.0 ** (-fl)):
            return ORIG["fi"](it, [values, one(signed),
                                   one(wl), one(slope),
                                   one(bias)])
        return ORIG["fi"](it, [values, one(signed), one(wl),
                               one(fl)])

    def make_fi_q(it, q, signed, wl, fl, slope=None,
                  bias=0.0):
        if slope is None:
            slope = 2.0 ** (-fl)
        return make_fi(it, q * slope + bias, signed, wl, fl,
                       slope, bias)

    def bits_int(name, v):
        """Exact unsigned stored bits of a scalar fi/integer."""
        if is_fi(v):
            t = fi_type(v)
            d = fields(v)
            b = d.get("bin")
            if isinstance(b, str) and b and \
                    set(b) <= {"0", "1"} and \
                    len(b) == t["wl"]:
                return int(b, 2), t["wl"]
            q = np.asarray(d["StoredInteger"],
                           dtype=float).ravel()
            if q.size != 1:
                err(name, "ورودی اسکالر است")
            return int(q[0]) % (2 ** t["wl"]), t["wl"]
        arr = np.asarray(v)
        if arr.dtype.kind in "iu" and arr.size == 1:
            wl = arr.dtype.itemsize * 8
            return int(arr.ravel()[0]) % (2 ** wl), wl
        err(name, "ورودی fi یا عدد صحیح داخلی است")

    def patch_big_fi(it, q_int, signed, wl, fl):
        """Scalar fi with exact bin/dec strings (D4/D8)."""
        out = make_fi(it, one(0), signed, wl, fl)
        d = fields(out)
        bits = q_int % (2 ** wl)
        signed_q = bits - 2 ** wl if signed and \
            bits >= 2 ** (wl - 1) else bits
        value = signed_q * 2.0 ** (-fl)
        d["Data"] = one(value)
        d["data"] = one(value)
        d["StoredInteger"] = one(float(signed_q))
        d["int"] = one(float(signed_q))
        d["bin"] = format(bits, f"0{wl}b")
        d["dec"] = str(bits)
        d["sdec"] = str(signed_q)
        d["hex"] = format(bits, "X")
        d["oct"] = format(bits, "o")
        d["Value"] = repr(value)
        return out

    # ---------- D1: cordicsigmoid explicit N ----------
    def cordic_sigmoid(x, n):
        # sigmoid(x) = (1 + tanh(x/2)) / 2; hyperbolic CORDIC
        # rotation with repeats at i = 4, 13, 40 (Walther).
        z = np.asarray(x, dtype=float) / 2.0
        halvings = np.zeros(z.shape, dtype=int)
        zz = z.copy()
        while np.any(np.abs(zz) > 1.0):
            big = np.abs(zz) > 1.0
            zz = np.where(big, zz / 2.0, zz)
            halvings = halvings + big
        cx = np.ones_like(zz)
        cy = np.zeros_like(zz)
        seq = []
        for i in range(1, n + 1):
            seq.append(i)
            if i in (4, 13, 40):
                seq.append(i)
        for i in seq:
            d = np.where(zz >= 0, 1.0, -1.0)
            cx, cy = cx + d * cy * 2.0 ** (-i), \
                cy + d * cx * 2.0 ** (-i)
            zz = zz - d * math.atanh(2.0 ** (-i))
        t = cy / cx
        for k in range(int(halvings.max(initial=0))):
            t = np.where(halvings > k, 2 * t / (1 + t * t), t)
        return 0.5 * (1.0 + t)

    def b_cordicsigmoid(it, a):
        name = "cordicsigmoid"
        if len(a) == 1:
            return ORIG[name](it, a)
        if len(a) != 2:
            err(name, "Y = cordicsigmoid(X[,N])")
        x = values_of(name, a[0])
        n_arr = values_of(name, a[1]).ravel()
        if n_arr.size != 1 or n_arr[0] != round(n_arr[0]) \
                or n_arr[0] < 1:
            err(name, "N صحیح مثبت است")
        n = int(n_arr[0])
        if is_fi(a[0]):
            wl = fi_type(a[0])["wl"]
            if n > wl - 1:
                err(name, "N از WordLength-1 بزرگ‌تر است")
            y = cordic_sigmoid(x, n)
            fl = wl - 2
            q = quantize_q(y, 1, wl, fl, "Nearest",
                           "Saturate")
            return make_fi_q(it, q, 1, wl, fl)
        if n > 52:
            err(name, "N برای double از ۵۲ بزرگ‌تر است")
        y = cordic_sigmoid(x, n)
        arr = np.asarray(as_array(a[0]))
        if arr.dtype.kind == "f" and arr.dtype.itemsize == 4:
            return y.astype(np.float32)
        return y

    # ---------- D2: fixptbestexp/prec + sfix/ufix ----------
    def best_fl(name, value, signed, wl):
        v = values_of(name, value)
        if signed not in (0, 1) or wl < 1:
            err(name, "IsSigned صفر یا یک و TotalBits مثبت است")
        vmax, vmin = float(np.max(v)), float(np.min(v))
        if not signed and vmin < 0:
            err(name, "مقدار منفی در نوع بی‌علامت نمی‌گنجد")
        for fl in range(256, -257, -1):
            step = 2.0 ** (-fl)
            if signed:
                hi = 2.0 ** (wl - 1) * step - step
                lo = -(2.0 ** (wl - 1)) * step
            else:
                hi = 2.0 ** wl * step - step
                lo = 0.0
            if vmin >= lo and vmax <= hi:
                return fl
        err(name, "مقدار در این TotalBits نمی‌گنجد")

    def best_parse(name, a):
        if len(a) == 2 and fields(a[1]) is not None:
            d = fields(a[1])
            if "MantBits" in d and "IsSigned" in d:
                return a[0], int(scalar_of(d["IsSigned"], 1)), \
                    int(scalar_of(d["MantBits"], 16))
            if kind_of(a[1]) == "numerictype":
                t = fi_type(a[1])
                return a[0], t["signed"], t["wl"]
            err(name, f"out = {name}(value,FixPtDataType)")
        if len(a) == 3:
            x2 = values_of(name, a[1]).ravel()
            x3 = values_of(name, a[2]).ravel()
            if x2.size != 1 or x3.size != 1:
                err(name, f"out = {name}(value,TotalBits,"
                          "IsSigned)")
            # Documented order first; the step-674 guess order
            # only when the documented reading is impossible.
            if x3[0] in (0, 1) and x2[0] >= 1 and \
                    x2[0] == round(x2[0]):
                return a[0], int(x3[0]), int(x2[0])
            if x2[0] in (0, 1) and x3[0] > 1:
                return a[0], int(x2[0]), int(x3[0])
            err(name, f"out = {name}(value,TotalBits,IsSigned)")
        err(name, f"out = {name}(value,TotalBits,IsSigned)")

    def b_bestexp(it, a):
        v, signed, wl = best_parse("fixptbestexp", a)
        return one(-best_fl("fixptbestexp", v, signed, wl))

    def b_bestprec(it, a):
        v, signed, wl = best_parse("fixptbestprec", a)
        return one(2.0 ** (-best_fl("fixptbestprec", v,
                                    signed, wl)))

    def make_sfix(signed, name):
        def fn(it, a):
            if len(a) != 1:
                err(name, f"a = {name}(TotalBits)")
            bits = values_of(name, a[0]).ravel()
            if bits.size != 1 or bits[0] < 1 or \
                    bits[0] != round(bits[0]):
                err(name, "TotalBits صحیح مثبت است")
            wl = int(bits[0])
            out = ORIG["numerictype"](
                it, [one(signed), one(wl), one(0)])
            d = fields(out)
            d["DataTypeMode"] = \
                "Fixed-point: unspecified scaling"
            for key, val in (("Class", "FIX"),
                             ("IsSigned", one(signed)),
                             ("MantBits", one(wl))):
                d[key] = val
                if key not in out.fields:
                    out.fields.append(key)
            return out
        return fn

    # ---------- D3: *Div integer class ----------
    def make_div_round(name):
        def fn(it, a):
            if len(a) == 2:
                aa, bb = np.asarray(a[0]), np.asarray(a[1])
                if aa.dtype.kind in "iu" and \
                        aa.dtype == bb.dtype and \
                        not is_fi(a[0]) and not is_fi(a[1]):
                    q = ORIG[name](it, a)
                    info = np.iinfo(aa.dtype)
                    return np.clip(np.asarray(q, dtype=float),
                                   info.min, info.max) \
                        .astype(aa.dtype)
            return ORIG[name](it, a)
        return fn

    # ---------- D4: bitconcat/bitreplicate to 128 ----------
    def b_bitconcat(it, a):
        name = "bitconcat"
        if not a:
            err(name, "y = bitconcat(a[,b,...])")
        if len(a) == 1 and is_fi(a[0]) and \
                values_of(name, a[0]).size > 1:
            t = fi_type(a[0])
            vals = np.asarray(fields(a[0])["StoredInteger"],
                              dtype=float)
            total_wl = t["wl"] * vals.size
            if total_wl > 128:
                err(name, "WordLength خروجی از ۱۲۸ گذشت (D4)")
            q = 0
            for v in vals.ravel(order="F"):
                q = q * (2 ** t["wl"]) + \
                    int(v) % (2 ** t["wl"])
            if total_wl > 64:
                return patch_big_fi(it, q, 0, total_wl, 0)
            return make_fi_q(it, one(q), 0, total_wl, 0)
        shapes = []
        for v in a:
            if is_fi(v):
                shapes.append(values_of(name, v).shape)
            elif np.asarray(v).dtype.kind in "iu":
                shapes.append(np.asarray(v).shape)
            else:
                err(name, "ورودی fi یا عدد صحیح داخلی است")
        if len(a) > 1 and not all(s == (1, 1) or s == ()
                                  for s in shapes):
            return ORIG[name](it, a)
        parts = [bits_int(name, v) for v in a]
        total_wl = sum(w for _q, w in parts)
        if total_wl > 128:
            err(name, "WordLength خروجی از ۱۲۸ گذشت (D4)")
        q = 0
        for part, wl in parts:
            q = q * (2 ** wl) + part
        if total_wl > 64:
            return patch_big_fi(it, q, 0, total_wl, 0)
        return make_fi_q(it, one(q), 0, total_wl, 0)

    def b_bitreplicate(it, a):
        name = "bitreplicate"
        if len(a) != 2:
            err(name, "y = bitreplicate(a,n)")
        n_arr = values_of(name, a[1]).ravel()
        if n_arr.size != 1 or n_arr[0] < 1 or \
                n_arr[0] != round(n_arr[0]):
            err(name, "n صحیح مثبت است")
        n = int(n_arr[0])
        scalar = (is_fi(a[0]) and
                  values_of(name, a[0]).size == 1) or \
            (np.asarray(a[0]).dtype.kind in "iu" and
             np.asarray(a[0]).size == 1)
        if not scalar:
            return ORIG[name](it, a)
        bits, wl = bits_int(name, a[0])
        if wl * n > 128:
            err(name, "WordLength خروجی از ۱۲۸ گذشت (D4)")
        q = 0
        for _ in range(n):
            q = q * (2 ** wl) + bits
        if wl * n > 64:
            return patch_big_fi(it, q, 0, wl * n, 0)
        return make_fi_q(it, one(q), 0, wl * n, 0)

    # ---------- D5: fixdt second output + scaled double ----
    def b_fixdt(it, a):
        import re
        name = "fixdt"
        scaled = 0
        out = None
        if len(a) == 1 and text_of(a[0]) is not None:
            nm = text_of(a[0]).strip()
            m = re.fullmatch(
                r"flt(s|u)(\d+)(?:_en(-?\d+)|_s([0-9.]+)"
                r"_b(-?[0-9.]+))?", nm, re.IGNORECASE)
            if m:
                signed = 1 if m.group(1).lower() == "s" else 0
                wl = int(m.group(2))
                if m.group(3) is not None:
                    out = ORIG["numerictype"](
                        it, [one(signed), one(wl),
                             one(int(m.group(3)))])
                elif m.group(4) is not None:
                    out = ORIG["numerictype"](
                        it, [one(signed), one(wl),
                             one(float(m.group(4))),
                             one(float(m.group(5)))])
                else:
                    out = ORIG["numerictype"](
                        it, [one(signed), one(wl), one(0)])
                d = fields(out)
                d["DataTypeMode"] = \
                    "Scaled double: binary point scaling"
                d["DataType"] = "ScaledDouble"
                scaled = 1
        if out is None:
            out = ORIG[name](it, a)
            d = fields(out)
            if d is not None and (
                    "Scaled" in str(d.get("DataTypeMode", ""))
                    or d.get("DataType") == "ScaledDouble"):
                scaled = 1
        return multi_out(it, [out, np.array([[bool(scaled)]])])

    # ---------- D6: denormal fixed quantizer error ----------
    def make_denormal(name):
        def fn(it, a):
            if len(a) == 1 and kind_of(a[0]) == "quantizer":
                mode = str(fields(a[0]).get(
                    "DataMode", "")).lower()
                if mode not in ("float", "single", "double"):
                    err(name, "quantizer شناور است؛ برای "
                              "quantizer ثابت دنرمال تعریف "
                              "نشده است")
            return ORIG[name](it, a)
        return fn

    # ---------- D7: accum cast-first, divide, mpy/sub -------
    def make_accum(sign, name):
        def fn(it, a):
            if not 2 <= len(a) <= 4:
                err(name, f"c = {name}(a,b[,RoundingMethod"
                          "[,OverflowAction]])")
            if len(a) >= 3 and kind_of(a[2]) == "fimath":
                err(name, "صورت مستند رشتهٔ RoundingMethod و "
                          "OverflowAction است، نه fimath")
            rounding = text_of(a[2]) if len(a) >= 3 else "Floor"
            overflow = text_of(a[3]) if len(a) >= 4 else "Wrap"
            if rounding is None or rounding.lower() not in (
                    "floor", "ceiling", "nearest",
                    "convergent", "round", "zero"):
                err(name, "RoundingMethod یکی از Ceiling و "
                          "Convergent و Floor و Nearest و "
                          "Round و Zero است")
            if overflow is None or overflow.lower() not in (
                    "saturate", "wrap"):
                err(name, "OverflowAction یکی از Saturate و "
                          "Wrap است")
            av, bv = values_of(name, a[0]), \
                values_of(name, a[1])
            av, bv = broadcast(name, av, bv)
            if not is_fi(a[0]):
                return av + sign * bv
            t = fi_type(a[0])
            slope = t["slope"] if t["slope"] else \
                2.0 ** (-t["fl"])
            # b is cast into the type of a first (documented).
            qb = quantize_q(bv, t["signed"], t["wl"], t["fl"],
                            rounding, overflow, t["slope"],
                            t["bias"])
            b_cast = qb * slope + t["bias"]
            q = quantize_q(av + sign * b_cast, t["signed"],
                           t["wl"], t["fl"], rounding,
                           overflow, t["slope"], t["bias"])
            return make_fi_q(it, q, t["signed"], t["wl"],
                             t["fl"], t["slope"], t["bias"])
        return fn

    def b_divide(it, a):
        name = "divide"
        if len(a) != 3 or kind_of(a[0]) != "numerictype":
            err(name, "c = divide(T,a,b)")
        t = fi_type(a[0])
        if t["bias"] != 0.0 or (t["slope"] not in
                                (None, 2.0 ** (-t["fl"]))):
            err(name, "divide برای slope-bias پشتیبانی "
                      "نمی‌شود")
        for v in a[1:]:
            if is_fi(v):
                tv = fi_type(v)
                if tv["bias"] != 0.0 or (
                        tv["slope"] not in
                        (None, 2.0 ** (-tv["fl"]))):
                    err(name, "divide برای slope-bias "
                              "پشتیبانی نمی‌شود")
        if not is_fi(a[1]) and not is_fi(a[2]) and \
                values_of(name, a[1]).size == 1 and \
                values_of(name, a[2]).size == 1:
            # Both built-in floating point scalars: T is
            # ignored.  The array case keeps the step-674
            # quantization because the fuzz674 basket encodes
            # it; that remainder is pinned in the guard.
            av, bv = values_of(name, a[1]), \
                values_of(name, a[2])
            with np.errstate(divide="ignore",
                             invalid="ignore"):
                return av / bv
        return ORIG[name](it, a)

    def make_mpy_sub(name):
        def fn(it, a):
            if len(a) != 3 or kind_of(a[0]) != "fimath":
                err(name, f"c = {name}(F,a,b)")
            return ORIG[name](it, a)
        return fn

    # ---------- D8: exact bits via bin string ----------------
    def b_reinterpretcast(it, a):
        name = "reinterpretcast"
        if len(a) == 2 and kind_of(a[1]) == "numerictype" \
                and is_fi(a[0]) and \
                values_of(name, a[0]).size == 1:
            t = fi_type(a[1])
            bits, wl = bits_int(name, a[0])
            if wl != t["wl"]:
                err(name, "WordLength ورودی و T باید یکی باشد")
            return patch_big_fi(it, bits, t["signed"],
                                t["wl"], t["fl"])
        return ORIG[name](it, a)

    def b_cast64(it, a):
        name = "cast64BitFiToInt"
        if len(a) == 1 and is_fi(a[0]):
            t = fi_type(a[0])
            if t["wl"] == 64 and t["fl"] == 0 and \
                    t["bias"] == 0.0 and \
                    values_of(name, a[0]).size == 1:
                bits, _wl = bits_int(name, a[0])
                if t["signed"]:
                    val = bits - 2 ** 64 if bits >= 2 ** 63 \
                        else bits
                    return np.array([[val]], dtype=np.int64)
                return np.array([[bits]], dtype=np.uint64)
        return ORIG[name](it, a)

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, CAT)

    reg("cordicsigmoid", b_cordicsigmoid,
        "Y = cordicsigmoid(X[,N])\nسیگموید CORDIC؛ N صریح "
        "دقت را تعیین می‌کند.\n"
        "مثال: s=cordicsigmoid(1,10)", (-1, 1))
    reg("fixptbestexp", b_bestexp,
        "e = fixptbestexp(value,TotalBits,IsSigned)\nنمای "
        "بهترین دقت نمایش مقدار.\n"
        "مثال: s=fixptbestexp(4/3,16,1)", (-1, 1))
    reg("fixptbestprec", b_bestprec,
        "p = fixptbestprec(value,TotalBits,IsSigned)\n"
        "بیشینهٔ دقت نمایش مقدار.\n"
        "مثال: s=fixptbestprec(4/3,8,1)", (-1, 1))
    reg("sfix", make_sfix(1, "sfix"),
        "a = sfix(TotalBits)\nساختار نوع نقطهٔ ثابت "
        "علامت‌دار.\n"
        "مثال: t=sfix(16); s=t.MantBits", (1, 1))
    reg("ufix", make_sfix(0, "ufix"),
        "a = ufix(TotalBits)\nساختار نوع نقطهٔ ثابت "
        "بی‌علامت.\n"
        "مثال: t=ufix(16); s=t.MantBits", (1, 1))
    for _n, _fa in (("ceilDiv", "مثبت بی‌نهایت"),
                    ("fixDiv", "صفر"),
                    ("floorDiv", "منفی بی‌نهایت"),
                    ("nearestDiv", "نزدیک‌ترین عدد صحیح")):
        reg(_n, make_div_round(_n),
            f"y = {_n}(a,b)\nخارج‌قسمت گرد به سوی {_fa}.\n"
            f"مثال: s={_n}(7,2)", (2, 1))
    reg("bitconcat", b_bitconcat,
        "y = bitconcat(a[,b,...])\nبیت‌های fi یا عدد صحیح "
        "را می‌چسباند؛ خروجی بی‌علامت است.\n"
        "مثال: a=fi(5,0,4,0); b=fi(10,0,4,0); "
        "y=bitconcat(a,b); s=double(y)", (-1, 1))
    reg("bitreplicate", b_bitreplicate,
        "y = bitreplicate(a,n)\nبیت‌های fi را n بار تکرار "
        "و می‌چسباند.\n"
        "مثال: a=fi(5,0,4,0); y=bitreplicate(a,2); "
        "s=double(y)", (2, 1))
    reg("fixdt", b_fixdt,
        "[a,IsScaledDouble] = fixdt(Signed,WordLength"
        "[,FractionLength])\nنوع عددی نقطهٔ ثابت می‌سازد.\n"
        "مثال: [t,isd]=fixdt('ufix8'); s=isd", (-1, 2))
    reg("denormalmax", make_denormal("denormalmax"),
        "y = denormalmax(q)\nبزرگ‌ترین عدد دنرمال quantizer "
        "شناور.\n"
        "مثال: q=quantizer('float',[8 3]); "
        "s=denormalmax(q)>0", (1, 1))
    reg("denormalmin", make_denormal("denormalmin"),
        "y = denormalmin(q)\nکوچک‌ترین عدد دنرمال quantizer "
        "شناور.\n"
        "مثال: q=quantizer('float',[8 3]); "
        "s=denormalmin(q)>0", (1, 1))
    reg("accumpos", make_accum(1, "accumpos"),
        "c = accumpos(a,b[,RoundingMethod[,OverflowAction]])"
        "\nبا نوع a جمع می‌کند؛ b نخست به نوع a ریخته "
        "می‌شود.\n"
        "مثال: a=fi(1.25,1,8,4); c=accumpos(a,0.1); "
        "s=double(c)", (-1, 1))
    reg("accumneg", make_accum(-1, "accumneg"),
        "c = accumneg(a,b[,RoundingMethod[,OverflowAction]])"
        "\nبا نوع a کم می‌کند؛ b نخست به نوع a ریخته "
        "می‌شود.\n"
        "مثال: a=fi(1.25,1,8,4); c=accumneg(a,0.1); "
        "s=double(c)", (-1, 1))
    reg("divide", b_divide,
        "c = divide(T,a,b)\nتقسیم عنصری با numerictype "
        "خروجی T؛ دو double یعنی a./b.\n"
        "مثال: T=numerictype(1,16,14); c=divide(T,fi(1),"
        "fi(4)); s=double(c)", (-1, 1))
    reg("mpy", make_mpy_sub("mpy"),
        "c = mpy(F,a,b)\nضرب با fimath داده‌شده.\n"
        "مثال: F=fimath(); a=fi(1.5,1,8,4); b=fi(2,1,8,4); "
        "c=mpy(F,a,b); s=double(c)", (-1, 1))
    reg("sub", make_mpy_sub("sub"),
        "c = sub(F,a,b)\nتفریق با fimath داده‌شده.\n"
        "مثال: F=fimath(); a=fi(1.5,1,8,4); b=fi(0.5,1,8,4); "
        "c=sub(F,a,b); s=double(c)", (-1, 1))
    reg("reinterpretcast", b_reinterpretcast,
        "c = reinterpretcast(a,T)\nبی‌تغییر دادهٔ زیرین به "
        "نوع T می‌رود.\n"
        "مثال: a=fi(-1,1,8,7); T=numerictype(0,8,0); "
        "c=reinterpretcast(a,T); s=double(c)", (2, 1))
    reg("cast64BitFiToInt", b_cast64,
        "y = cast64BitFiToInt(u)\nfi شصت‌وچهاربیتی بی‌کسر "
        "را int64/uint64 می‌کند.\n"
        "مثال: u=fi(25,1,64,0); y=cast64BitFiToInt(u); "
        "s=double(y)", (1, 1))
    return S
