"""گام ۶۷۴ — هستهٔ Fixed-Point Designer: حساب fi و quantizer
(لاین ۲).

نامزدها سنجیده شدند: شبیه‌سازی سیمولینک فقط ۴ نام غایب داشت
(sim هست و SimulationInput نقطه‌دار است و موتور نام نقطه‌دار
را صدا نمی‌زند)، MATLAB Coder و Simulink Test و Requirements
و System Composer تقریباً همه نقطه‌دارند (coder.typeof و
sltest.harness.create و slreq.new و systemcomposer.createModel)
و در این موتور فراخوانی نقطه‌دار به BUILTINS نمی‌رسد، HDL
Coder پانزده نام سادهٔ مستند داشت؛ Fixed-Point Designer
۲۴ نام سادهٔ مستند غایب داشت و برداشته شد. در آغاز لاین شمار
builtinها ۵۲۹۱ بود و هر ۲۴ نام زیر پیش از ساخت غایب
راستی‌آزمایی شد؛ افزودهٔ این فایل دقیقاً ۲۴ است: accumpos و
accumneg و bitconcat و bitreplicate و cast64BitFiToInt و
castFiToInt و castIntToFi و ceilDiv و fixDiv و floorDiv و
nearestDiv و divide و mpy و sub و fixdt و fixptbestexp و
fixptbestprec و isdouble و ispropequal و reinterpretcast و
cordicsigmoid و copyobj و denormalmax و denormalmin.
قراردادها از فهرست رسمی توابع Fixed-Point Designer و صفحهٔ هر
نام در MathWorks خوانده شد: accumpos(a,b) با نوع a جمع
می‌کند و b به نوع a ریخته می‌شود و پیش‌فرض Floor و Wrap است
و صورت RoundingMethod و OverflowAction دارد؛ bitconcat
بیت‌های fiها را می‌چسباند و خروجی بی‌علامت با WordLength
جمع و FractionLength صفر است؛ cast64BitFiToInt فقط fi
شصت‌وچهاربیتی با FractionLength صفر را int64/uint64 می‌کند
و جز آن ورودی را دست‌نخورده برمی‌گرداند و castFiToInt همین
را برای طول‌های معادل عدد صحیح می‌کند و castIntToFi عدد
صحیح را fi هم‌طول و هم‌علامت با FractionLength صفر می‌کند؛
ceilDiv و fixDiv و floorDiv و nearestDiv خارج‌قسمت را به
عدد صحیح در جهت مستند گرد می‌کنند؛ divide(T,a,b) تقسیم
عنصری با numerictype خروجی T است؛ mpy و sub عملیات fimath
هستند و خروجی fimath محلی ندارد؛ fixdt(Signed,WordLength[,
FractionLength | TotalSlope,Bias |
SlopeAdjustmentFactor,FixedExponent,Bias]) و fixdt(name)
نوع عددی می‌سازد؛ fixptbestexp نمای بهترین دقت و
fixptbestprec بیشینهٔ دقت (گام) نمایش مقدار است؛ isdouble
نوع double را می‌شناسد؛ ispropequal برابری ویژگی‌های دو fi
است؛ reinterpretcast(a,T) بی‌تغییر دادهٔ زیرین و بی‌تغییر
WordLength به نوع T می‌رود؛ cordicsigmoid(X[,N]) سیگموید
را در بازهٔ صفر تا یک می‌دهد و برای ورودی fi خروجی علامت‌دار
هم‌طول با FractionLength دو کمتر از WordLength است؛
copyobj نسخهٔ مستقل quantizer است؛ denormalmax و
denormalmin بزرگ‌ترین و کوچک‌ترین عدد دنرمال quantizer
شناورند. fi و numerictype و quantizer و fimath همان
ساختارهای موجود موتورند. انحراف‌ها D1 تا D8 در
fuzz674-fa.md. ثبت با glob خودکار ext_*.py؛ mr.py دست
نخورد و هیچ نام موجودی override نمی‌شود.
"""
import copy
import math
import re


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    cat = "نقطهٔ ثابت"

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
            "mode": d.get("DataTypeMode", ""),
            "datatype": d.get("DataType", ""),
        }

    def type_of(v):
        """numerictype struct -> type dict"""
        d = fields(v)
        if d is None:
            return None
        return {
            "signed": int(scalar_of(d.get("Signed"), 1)),
            "wl": int(scalar_of(d.get("WordLength"), 16)),
            "fl": int(scalar_of(d.get("FractionLength"), 0)),
            "slope": scalar_of(d.get("Slope"), None),
            "bias": scalar_of(d.get("Bias"), 0.0),
            "mode": d.get("DataTypeMode", ""),
            "datatype": d.get("DataType", ""),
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

    def stored_of(v):
        d = fields(v)
        if "StoredInteger" in d:
            return np.asarray(d["StoredInteger"], dtype=float)
        t = fi_type(v)
        slope = t["slope"] if t["slope"] else 2.0 ** (-t["fl"])
        return np.round((values_of("fi", v) - t["bias"]) / slope)

    ROUND_MODES = ("floor", "ceiling", "nearest", "convergent",
                   "round", "zero")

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
            span = 2.0 ** wl
            return np.mod(q - lo, span) + lo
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
        import mr as _mr
        values = np.asarray(values, dtype=float)
        if values.ndim == 0:
            values = values.reshape(1, 1)
        elif values.ndim == 1:
            values = values.reshape(1, -1)
        fi_fn = _mr.BUILTINS["fi"]
        if bias != 0.0 or (slope is not None and
                           slope != 2.0 ** (-fl)):
            return fi_fn(it, [values, one(signed), one(wl),
                              one(slope), one(bias)])
        return fi_fn(it, [values, one(signed), one(wl),
                          one(fl)])

    def make_fi_q(it, q, signed, wl, fl, slope=None,
                  bias=0.0):
        if slope is None:
            slope = 2.0 ** (-fl)
        return make_fi(it, q * slope + bias, signed, wl, fl,
                       slope, bias)

    def broadcast(name, a, b):
        try:
            return np.broadcast_arrays(a, b)
        except ValueError:
            err(name, "ابعاد دو ورودی ناسازگار است")

    # ---------- accumpos / accumneg ----------
    def make_accum(sign, name):
        def fn(it, a):
            if not 2 <= len(a) <= 4:
                err(name, f"c = {name}(a,b[,RoundingMethod"
                          "[,OverflowAction]])")
            rounding = text_of(a[2]) if len(a) >= 3 else "Floor"
            overflow = text_of(a[3]) if len(a) >= 4 else "Wrap"
            if rounding is None or \
                    rounding.lower() not in ROUND_MODES:
                err(name, "RoundingMethod یکی از Ceiling و "
                          "Convergent و Floor و Nearest و "
                          "Round و Zero است")
            if overflow is None or overflow.lower() not in (
                    "saturate", "wrap"):
                err(name, "OverflowAction یکی از Saturate و "
                          "Wrap است")
            av, bv = values_of(name, a[0]), values_of(name, a[1])
            av, bv = broadcast(name, av, bv)
            total = av + sign * bv
            if not is_fi(a[0]):
                return total
            t = fi_type(a[0])
            q = quantize_q(total, t["signed"], t["wl"],
                           t["fl"], rounding, overflow,
                           t["slope"], t["bias"])
            return make_fi_q(it, q, t["signed"], t["wl"],
                             t["fl"], t["slope"], t["bias"])
        return fn

    # ---------- bitconcat / bitreplicate ----------
    def bits_of(name, v):
        if not is_fi(v):
            err(name, "ورودی fi است")
        t = fi_type(v)
        q = stored_of(v)
        return np.mod(q, 2.0 ** t["wl"]), t["wl"]

    def b_bitconcat(it, a):
        name = "bitconcat"
        if not a:
            err(name, "y = bitconcat(a[,b,...])")
        parts = []
        if len(a) == 1:
            bits, wl = bits_of(name, a[0])
            for q in bits.ravel(order="F"):
                parts.append((float(q), wl))
        else:
            shapes = [values_of(name, v).shape for v in a]
            scalar = [s == (1, 1) for s in shapes]
            if not all(scalar):
                # element-wise concatenation of equal shapes
                base = None
                for v in a:
                    bits, wl = bits_of(name, v)
                    if base is None:
                        base = np.zeros(bits.shape)
                        total_wl = 0
                    if bits.shape != base.shape and \
                            bits.size != 1:
                        err(name, "ابعاد ورودی‌ها ناسازگار است")
                    base = base * (2.0 ** wl) + bits
                    total_wl += wl
                if total_wl > 64:
                    err(name, "WordLength خروجی از ۶۴ گذشت (D4)")
                return make_fi_q(it, base, 0, total_wl, 0)
            for v in a:
                bits, wl = bits_of(name, v)
                parts.append((float(bits.ravel()[0]), wl))
        total_wl = sum(w for _q, w in parts)
        if total_wl > 64:
            err(name, "WordLength خروجی از ۶۴ گذشت (D4)")
        q = 0.0
        for part, wl in parts:
            q = q * (2.0 ** wl) + part
        return make_fi_q(it, one(q), 0, total_wl, 0)

    def b_bitreplicate(it, a):
        name = "bitreplicate"
        if len(a) != 2:
            err(name, "y = bitreplicate(a,n)")
        bits, wl = bits_of(name, a[0])
        n_arr = values_of(name, a[1]).ravel()
        if n_arr.size != 1 or n_arr[0] < 1 or \
                n_arr[0] != round(n_arr[0]):
            err(name, "n صحیح مثبت است")
        n = int(n_arr[0])
        if wl * n > 64:
            err(name, "WordLength خروجی از ۶۴ گذشت (D4)")
        q = np.zeros_like(bits)
        for _ in range(n):
            q = q * (2.0 ** wl) + bits
        return make_fi_q(it, q, 0, wl * n, 0)

    # ---------- cast family ----------
    INT_DTYPES = {(1, 8): "int8", (0, 8): "uint8",
                  (1, 16): "int16", (0, 16): "uint16",
                  (1, 32): "int32", (0, 32): "uint32",
                  (1, 64): "int64", (0, 64): "uint64"}

    def cast_fi_to_int(name, a, only64):
        if len(a) != 1:
            err(name, f"y = {name}(u)")
        u = a[0]
        if not is_fi(u):
            return u
        t = fi_type(u)
        if t["fl"] != 0 or t["bias"] != 0.0 or \
                (t["slope"] not in (None, 1.0)):
            return u
        if only64 and t["wl"] != 64:
            return u
        dt = INT_DTYPES.get((t["signed"], t["wl"]))
        if dt is None:
            return u
        return stored_of(u).astype(dt)

    def b_cast_int_to_fi(it, a):
        name = "castIntToFi"
        if len(a) != 1:
            err(name, "y = castIntToFi(u)")
        u = a[0]
        if is_fi(u) or isinstance(u, StructArray):
            return u
        arr = np.asarray(u)
        if arr.dtype.kind not in "iu":
            return u
        signed = 1 if arr.dtype.kind == "i" else 0
        wl = arr.dtype.itemsize * 8
        return make_fi(it, arr.astype(float), signed, wl, 0)

    # ---------- integer division rounding ----------
    def make_div_round(name, mode):
        def fn(it, a):
            if len(a) != 2:
                err(name, f"y = {name}(a,b)")
            av, bv = values_of(name, a[0]), \
                values_of(name, a[1])
            av, bv = broadcast(name, av, bv)
            if np.any(bv == 0):
                err(name, "تقسیم بر صفر")
            q = round_q(av / bv, mode)
            if is_fi(a[0]):
                t = fi_type(a[0])
                q = overflow_q(q, t["signed"], t["wl"],
                               "Saturate")
                return make_fi_q(it, q, t["signed"], t["wl"], 0)
            return q
        return fn

    # ---------- divide(T,a,b) ----------
    def b_divide(it, a):
        name = "divide"
        if len(a) == 3 and kind_of(a[0]) == "numerictype":
            t = type_of(a[0])
            av, bv = values_of(name, a[1]), \
                values_of(name, a[2])
            fimath_src = a[1] if is_fi(a[1]) else None
        elif len(a) == 2 and is_fi(a[0]):
            t = fi_type(a[0])
            av, bv = values_of(name, a[0]), \
                values_of(name, a[1])
            fimath_src = a[0]
        else:
            err(name, "c = divide(T,a,b)")
        av, bv = broadcast(name, av, bv)
        rounding, overflow = "Nearest", "Saturate"
        if fimath_src is not None:
            d = fields(fimath_src)
            rounding = d.get("RoundingMethod", rounding)
            overflow = d.get("OverflowAction", overflow)
        with np.errstate(divide="ignore", invalid="ignore"):
            quot = av / bv
        q = quantize_q(quot, t["signed"], t["wl"], t["fl"],
                       rounding, overflow, t["slope"],
                       t["bias"])
        return make_fi_q(it, q, t["signed"], t["wl"], t["fl"],
                         t["slope"], t["bias"])

    # ---------- mpy / sub (fimath operations) ----------
    def fimath_fields(name, v):
        if kind_of(v) != "fimath":
            err(name, "آرگومان نخست fimath است")
        return fields(v)

    def operand_type(name, v, other):
        if is_fi(v):
            return fi_type(v)
        if is_fi(other):
            t = fi_type(other)
            return {"signed": t["signed"], "wl": t["wl"],
                    "fl": t["fl"], "slope": None, "bias": 0.0}
        return {"signed": 1, "wl": 16, "fl": 15,
                "slope": None, "bias": 0.0}

    def b_mpy(it, a):
        name = "mpy"
        if len(a) == 3:
            f = fimath_fields(name, a[0])
            x, y = a[1], a[2]
        elif len(a) == 2:
            f, x, y = {}, a[0], a[1]
        else:
            err(name, "c = mpy(F,a,b)")
        tx, ty = operand_type(name, x, y), \
            operand_type(name, y, x)
        xv, yv = broadcast(name, values_of(name, x),
                           values_of(name, y))
        mode = str(f.get("ProductMode", "FullPrecision"))
        signed = 1 if (tx["signed"] or ty["signed"]) else 0
        if mode == "FullPrecision":
            wl, fl = tx["wl"] + ty["wl"], tx["fl"] + ty["fl"]
        elif mode == "KeepLSB":
            wl = int(scalar_of(f.get("ProductWordLength"), 32))
            fl = tx["fl"] + ty["fl"]
        elif mode == "KeepMSB":
            wl = int(scalar_of(f.get("ProductWordLength"), 32))
            int_bits = (tx["wl"] - tx["fl"]) + \
                (ty["wl"] - ty["fl"])
            fl = wl - int_bits
        elif mode == "SpecifyPrecision":
            wl = int(scalar_of(f.get("ProductWordLength"), 32))
            fl = int(scalar_of(
                f.get("ProductFractionLength"), 30))
        else:
            err(name, f"ProductMode ناشناخته {mode}")
        wl = min(wl, int(scalar_of(
            f.get("MaxProductWordLength"), 65535)))
        if wl > 64:
            err(name, "WordLength محصول از ۶۴ گذشت (D4)")
        q = quantize_q(xv * yv, signed, wl, fl,
                       f.get("RoundingMethod", "Nearest"),
                       f.get("OverflowAction", "Saturate"))
        return make_fi_q(it, q, signed, wl, fl)

    def b_sub(it, a):
        name = "sub"
        if len(a) == 3:
            f = fimath_fields(name, a[0])
            x, y = a[1], a[2]
        elif len(a) == 2:
            f, x, y = {}, a[0], a[1]
        else:
            err(name, "c = sub(F,a,b)")
        tx, ty = operand_type(name, x, y), \
            operand_type(name, y, x)
        xv, yv = broadcast(name, values_of(name, x),
                           values_of(name, y))
        mode = str(f.get("SumMode", "FullPrecision"))
        signed = 1 if (tx["signed"] or ty["signed"]) else 0
        fl_full = max(tx["fl"], ty["fl"])
        if mode == "FullPrecision":
            wl = max(tx["wl"] - tx["fl"],
                     ty["wl"] - ty["fl"]) + fl_full + 1
            fl = fl_full
        elif mode == "KeepLSB":
            wl = int(scalar_of(f.get("SumWordLength"), 32))
            fl = fl_full
        elif mode == "KeepMSB":
            wl = int(scalar_of(f.get("SumWordLength"), 32))
            fl = wl - (max(tx["wl"] - tx["fl"],
                           ty["wl"] - ty["fl"]) + 1)
        elif mode == "SpecifyPrecision":
            wl = int(scalar_of(f.get("SumWordLength"), 32))
            fl = int(scalar_of(f.get("SumFractionLength"), 30))
        else:
            err(name, f"SumMode ناشناخته {mode}")
        wl = min(wl, int(scalar_of(
            f.get("MaxSumWordLength"), 65535)))
        if wl > 64:
            err(name, "WordLength تفاضل از ۶۴ گذشت (D4)")
        q = quantize_q(xv - yv, signed, wl, fl,
                       f.get("RoundingMethod", "Nearest"),
                       f.get("OverflowAction", "Saturate"))
        return make_fi_q(it, q, signed, wl, fl)

    # ---------- fixdt ----------
    def numerictype_via(it, args):
        import mr as _mr
        return _mr.BUILTINS["numerictype"](it, args)

    def b_fixdt(it, a):
        name = "fixdt"
        args = list(a)
        override = None
        if len(args) >= 2 and text_of(args[-2]) is not None \
                and text_of(args[-2]).lower() == \
                "datatypeoverride":
            override = text_of(args[-1])
            args = args[:-2]
        if len(args) == 1 and text_of(args[0]) is not None:
            nm = text_of(args[0]).strip()
            low = nm.lower()
            if low in ("double", "single", "boolean",
                       "logical"):
                out = numerictype_via(it, [nm])
            else:
                m = re.fullmatch(
                    r"(u?fix|sfix|ufix)(\d+)(?:_en(-?\d+))?",
                    low)
                m2 = re.fullmatch(r"(u?int)(\d+)", low)
                if m:
                    signed = 0 if m.group(1).startswith("u") \
                        else 1
                    wl = int(m.group(2))
                    fl = int(m.group(3)) if m.group(3) else 0
                    out = numerictype_via(
                        it, [one(signed), one(wl), one(fl)])
                elif m2 and int(m2.group(2)) in (8, 16, 32, 64):
                    signed = 0 if low.startswith("u") else 1
                    out = numerictype_via(
                        it, [one(signed),
                             one(int(m2.group(2))), one(0)])
                else:
                    err(name, f"نام نوع {nm} شناخته نشد")
        elif 2 <= len(args) <= 5:
            out = numerictype_via(it, args)
            if len(args) == 2:
                d = fields(out)
                d["DataTypeMode"] = \
                    "Fixed-point: unspecified scaling"
        else:
            err(name, "a = fixdt(Signed,WordLength[,...])")
        if override is not None:
            d = fields(out)
            d["DataTypeOverride"] = override
            if "DataTypeOverride" not in out.fields:
                out.fields.append("DataTypeOverride")
        return out

    # ---------- fixptbestexp / fixptbestprec ----------
    def best_fl(name, a):
        if len(a) != 3:
            err(name, f"y = {name}(value,Signed,WordLength)")
        v = values_of(name, a[0])
        signed = int(values_of(name, a[1]).ravel()[0])
        wl = int(values_of(name, a[2]).ravel()[0])
        if signed not in (0, 1) or wl < 1:
            err(name, "Signed صفر یا یک و WordLength مثبت است")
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
        err(name, "مقدار در این WordLength نمی‌گنجد")

    def b_bestexp(it, a):
        return one(-best_fl("fixptbestexp", a))

    def b_bestprec(it, a):
        return one(2.0 ** (-best_fl("fixptbestprec", a)))

    # ---------- isdouble / ispropequal ----------
    def b_isdouble(it, a):
        if len(a) != 1:
            err("isdouble", "tf = isdouble(x)")
        v = a[0]
        k = kind_of(v)
        if k in ("numerictype", "fi"):
            d = fields(v)
            return one(1 if d.get("DataTypeMode") == "Double"
                       or d.get("DataType") == "double"
                       else 0)
        if isinstance(v, StructArray) or text_of(v) is not None:
            return one(0)
        arr = np.asarray(as_array(v))
        return one(1 if arr.dtype.kind == "f" and
                   arr.dtype.itemsize == 8 else 0)

    def prop_signature(v):
        d = fields(v)
        if d is None:
            return None
        keys = ("FixedKind", "DataTypeMode", "Signedness",
                "Signed", "WordLength", "FractionLength",
                "FixedExponent", "Slope", "Bias",
                "SlopeAdjustmentFactor", "Scaling",
                "DataType", "RoundingMethod",
                "OverflowAction", "ProductMode", "SumMode",
                "HasLocalFimath")
        sig = []
        for k in keys:
            val = d.get(k)
            if isinstance(val, np.ndarray):
                val = tuple(val.ravel().tolist())
            sig.append((k, val))
        return tuple(sig)

    def b_ispropequal(it, a):
        if len(a) < 2:
            err("ispropequal", "tf = ispropequal(a,b)")
        sigs = [prop_signature(v) for v in a]
        if any(s is None for s in sigs):
            err("ispropequal", "ورودی fi است")
        return one(1 if all(s == sigs[0] for s in sigs) else 0)

    # ---------- reinterpretcast ----------
    def b_reinterpretcast(it, a):
        name = "reinterpretcast"
        if len(a) != 2 or kind_of(a[1]) != "numerictype":
            err(name, "c = reinterpretcast(a,T)")
        t = type_of(a[1])
        if is_fi(a[0]):
            src = fi_type(a[0])
            if src["wl"] != t["wl"]:
                err(name, "WordLength ورودی و T باید یکی باشد")
            bits = np.mod(stored_of(a[0]), 2.0 ** t["wl"])
        else:
            arr = np.asarray(as_array(a[0]))
            if arr.dtype.kind not in "iu":
                err(name, "ورودی fi یا عدد صحیح است")
            if arr.dtype.itemsize * 8 != t["wl"]:
                err(name, "WordLength ورودی و T باید یکی باشد")
            bits = np.mod(arr.astype(float), 2.0 ** t["wl"])
        q = bits
        if t["signed"]:
            q = np.where(bits >= 2.0 ** (t["wl"] - 1),
                         bits - 2.0 ** t["wl"], bits)
        return make_fi_q(it, q, t["signed"], t["wl"], t["fl"],
                         t["slope"], t["bias"])

    # ---------- cordicsigmoid ----------
    def b_cordicsigmoid(it, a):
        name = "cordicsigmoid"
        if not 1 <= len(a) <= 2:
            err(name, "Y = cordicsigmoid(X[,N])")
        x = values_of(name, a[0])
        if len(a) == 2:
            n = values_of(name, a[1]).ravel()
            if n.size != 1 or n[0] != round(n[0]) or n[0] < 1:
                err(name, "N صحیح مثبت است")
            if is_fi(a[0]) and n[0] > fi_type(a[0])["wl"] - 1:
                err(name, "N از WordLength-1 بزرگ‌تر است")
            if not is_fi(a[0]) and n[0] > 52:
                err(name, "N برای double از ۵۲ بزرگ‌تر است")
        y = np.where(x >= 0, 1.0 / (1.0 + np.exp(-x)),
                     np.exp(x) / (1.0 + np.exp(x)))
        if is_fi(a[0]):
            wl = fi_type(a[0])["wl"]
            fl = wl - 2
            q = quantize_q(y, 1, wl, fl, "Nearest",
                           "Saturate")
            return make_fi_q(it, q, 1, wl, fl)
        return y

    # ---------- copyobj / denormal ----------
    def b_copyobj(it, a):
        if len(a) != 1 or kind_of(a[0]) != "quantizer":
            err("copyobj", "r = copyobj(q)")
        return copy.deepcopy(a[0])

    def denormal(name, a, largest):
        if len(a) != 1 or kind_of(a[0]) != "quantizer":
            err(name, f"y = {name}(q)")
        d = fields(a[0])
        mode = str(d.get("DataMode", "")).lower()
        if mode not in ("float", "single", "double"):
            return one(0)
        fmt = np.asarray(d["Format"], dtype=float).ravel()
        wl, exp_len = int(fmt[0]), int(fmt[1])
        frac = wl - 1 - exp_len
        bias = 2 ** (exp_len - 1) - 1
        emin = 1 - bias
        if largest:
            return one((1.0 - 2.0 ** (-frac)) * 2.0 ** emin)
        return one(2.0 ** (emin - frac))

    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("accumpos", make_accum(1, "accumpos"),
        "c = accumpos(a,b[,RoundingMethod[,OverflowAction]])\n"
        "با نوع a جمع می‌کند؛ پیش‌فرض Floor و Wrap.\n"
        "مثال: a=fi(1.25,1,8,4); b=fi(0.5,1,8,4); "
        "c=accumpos(a,b); s=double(c)", (-1, 1))
    reg("accumneg", make_accum(-1, "accumneg"),
        "c = accumneg(a,b[,RoundingMethod[,OverflowAction]])\n"
        "با نوع a کم می‌کند؛ پیش‌فرض Floor و Wrap.\n"
        "مثال: a=fi(1.25,1,8,4); b=fi(0.5,1,8,4); "
        "c=accumneg(a,b); s=double(c)", (-1, 1))
    reg("bitconcat", b_bitconcat,
        "y = bitconcat(a[,b,...])\nبیت‌های fiها را می‌چسباند؛ "
        "خروجی بی‌علامت است.\n"
        "مثال: a=fi(5,0,4,0); b=fi(10,0,4,0); "
        "y=bitconcat(a,b); s=double(y)", (-1, 1))
    reg("bitreplicate", b_bitreplicate,
        "y = bitreplicate(a,n)\nبیت‌های fi را n بار تکرار و "
        "می‌چسباند.\n"
        "مثال: a=fi(5,0,4,0); y=bitreplicate(a,2); "
        "s=double(y)", (2, 1))
    reg("cast64BitFiToInt",
        lambda it, a: cast_fi_to_int(
            "cast64BitFiToInt", a, True),
        "y = cast64BitFiToInt(u)\nfi شصت‌وچهاربیتی بی‌کسر را "
        "int64/uint64 می‌کند؛ جز آن ورودی دست‌نخورده است.\n"
        "مثال: u=fi(25,1,64,0); y=cast64BitFiToInt(u); "
        "s=double(y)", (1, 1))
    reg("castFiToInt",
        lambda it, a: cast_fi_to_int("castFiToInt", a, False),
        "y = castFiToInt(u)\nfi معادل عدد صحیح را به آن نوع "
        "می‌برد؛ جز آن ورودی دست‌نخورده است.\n"
        "مثال: u=fi(25,1,16,0); y=castFiToInt(u); "
        "s=double(y)", (1, 1))
    reg("castIntToFi", b_cast_int_to_fi,
        "y = castIntToFi(u)\nعدد صحیح را fi هم‌طول و هم‌علامت "
        "می‌کند.\n"
        "مثال: y=castIntToFi(int16(25)); "
        "s=[double(y) y.WordLength]", (1, 1))
    reg("ceilDiv", make_div_round("ceilDiv", "Ceiling"),
        "y = ceilDiv(a,b)\nخارج‌قسمت گرد به سوی مثبت بی‌نهایت.\n"
        "مثال: s=ceilDiv(7,2)", (2, 1))
    reg("fixDiv", make_div_round("fixDiv", "Zero"),
        "y = fixDiv(a,b)\nخارج‌قسمت گرد به سوی صفر.\n"
        "مثال: s=fixDiv(-7,2)", (2, 1))
    reg("floorDiv", make_div_round("floorDiv", "Floor"),
        "y = floorDiv(a,b)\nخارج‌قسمت گرد به سوی منفی بی‌نهایت.\n"
        "مثال: s=floorDiv(-7,2)", (2, 1))
    reg("nearestDiv", make_div_round("nearestDiv", "Nearest"),
        "y = nearestDiv(a,b)\nخارج‌قسمت گرد به نزدیک‌ترین "
        "عدد صحیح.\n"
        "مثال: s=nearestDiv(7,2)", (2, 1))
    reg("divide", b_divide,
        "c = divide(T,a,b)\nتقسیم عنصری با numerictype خروجی T.\n"
        "مثال: T=numerictype(1,16,14); c=divide(T,fi(1),"
        "fi(4)); s=double(c)", (-1, 1))
    reg("mpy", b_mpy,
        "c = mpy(F,a,b)\nضرب با fimath داده‌شده.\n"
        "مثال: F=fimath(); a=fi(1.5,1,8,4); b=fi(2,1,8,4); "
        "c=mpy(F,a,b); s=double(c)", (-1, 1))
    reg("sub", b_sub,
        "c = sub(F,a,b)\nتفریق با fimath داده‌شده.\n"
        "مثال: F=fimath(); a=fi(1.5,1,8,4); b=fi(0.5,1,8,4); "
        "c=sub(F,a,b); s=double(c)", (-1, 1))
    reg("fixdt", b_fixdt,
        "a = fixdt(Signed,WordLength[,FractionLength])\n"
        "نوع عددی نقطهٔ ثابت می‌سازد.\n"
        "مثال: t=fixdt(1,16,2); s=[t.WordLength "
        "t.FractionLength]", (-1, 1))
    reg("fixptbestexp", b_bestexp,
        "e = fixptbestexp(value,Signed,WordLength)\nنمای "
        "بهترین دقت نمایش مقدار.\n"
        "مثال: s=fixptbestexp(3.14159,1,16)", (3, 1))
    reg("fixptbestprec", b_bestprec,
        "p = fixptbestprec(value,Signed,WordLength)\nبیشینهٔ "
        "دقت نمایش مقدار.\n"
        "مثال: s=fixptbestprec(3.14159,1,16)", (3, 1))
    reg("isdouble", b_isdouble,
        "tf = isdouble(x)\nآیا ورودی نوع double است.\n"
        "مثال: s=isdouble(numerictype('double'))", (1, 1))
    reg("ispropequal", b_ispropequal,
        "tf = ispropequal(a,b)\nآیا ویژگی‌های دو fi برابر است.\n"
        "مثال: a=fi(1,1,8,4); b=fi(2,1,8,4); "
        "s=ispropequal(a,b)", (-1, 1))
    reg("reinterpretcast", b_reinterpretcast,
        "c = reinterpretcast(a,T)\nبی‌تغییر دادهٔ زیرین به نوع "
        "T می‌رود.\n"
        "مثال: a=fi(-1,1,8,7); T=numerictype(0,8,0); "
        "c=reinterpretcast(a,T); s=double(c)", (2, 1))
    reg("cordicsigmoid", b_cordicsigmoid,
        "Y = cordicsigmoid(X[,N])\nسیگموید CORDIC در بازهٔ "
        "صفر تا یک.\n"
        "مثال: s=cordicsigmoid(0)", (-1, 1))
    reg("copyobj", b_copyobj,
        "r = copyobj(q)\nنسخهٔ مستقل quantizer.\n"
        "مثال: q=quantizer('fixed',[8 4]); r=copyobj(q); "
        "s=isquantizer(r)", (1, 1))
    reg("denormalmax",
        lambda it, a: denormal("denormalmax", a, True),
        "y = denormalmax(q)\nبزرگ‌ترین عدد دنرمال quantizer "
        "شناور.\n"
        "مثال: q=quantizer('float',[8 3]); "
        "s=denormalmax(q)>0", (1, 1))
    reg("denormalmin",
        lambda it, a: denormal("denormalmin", a, False),
        "y = denormalmin(q)\nکوچک‌ترین عدد دنرمال quantizer "
        "شناور.\n"
        "مثال: q=quantizer('float',[8 3]); "
        "s=denormalmin(q)>0", (1, 1))
    return S
