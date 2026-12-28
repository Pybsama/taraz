"""گام ۴۹۴ — هستهٔ Fixed-Point Designer (لاین ۲).

خانواده‌های نام‌برده در دستور لاین همه ساخته بودند؛ وارسی چند
نامزد (آنتنی، آرایهٔ فازی، یادگیری عمیق، ماهواره، پهپاد،
تصویربرداری پزشکی، موازی، ابزار دقیق) نشان داد هستهٔ نقطهٔ
ثابت یکسره غایب است: fi و sfi و ufi و fimath و numerictype و
quantizer و fipref و quantize و quantizenumeric و storedInteger
و خانوادهٔ bin/hex/oct/dec و lowerbound/upperbound و lsb و
getlsb/getmsb و گزاره‌های is* و setfimath/removefimath و
num2bin/bin2num/num2int/int2num و wordlength/fractionlength.
سند هر نام پیش از ساخت از صفحه‌های رسمی MathWorks خوانده شد؛
پیش‌فرض‌ها و فرمول‌ها در fuzz494-fa.md آمده است. شیءها ساختارند
نه کلاس handle (نقص D2)؛ حساب fi و نام‌های اشغال double و eps
و range و num2hex/hex2num در این گام نیستند (D1 و D3).
شاهد fuzz_494.py است.
"""

import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    name_value = H["name_value"]
    CellArray = H["CellArray"]
    StructArray = H["StructArray"]
    StringArray = H["StringArray"]
    logical_scalar = H["logical_scalar"]
    cat = "نقطهٔ ثابت"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def struct(d):
        return StructArray(list(d.keys()), [[dict(d)]])

    def num(x):
        return np.array([[float(x)]])

    def mat(name, v, what="ورودی"):
        if text_of(v) is not None or isinstance(
                v, (CellArray, StructArray, StringArray)):
            err(name, f"{what} ماتریس عددی است")
        try:
            a = np.asarray(as_array(v))
        except Exception:
            err(name, f"{what} ماتریس عددی است")
        if a.dtype == object:
            err(name, f"{what} ماتریس عددی است")
        a = a.astype(complex) if np.iscomplexobj(a) \
            else a.astype(float)
        if a.ndim == 0:
            a = a.reshape(1, 1)
        if a.ndim != 2:
            err(name, f"{what} ماتریس عددی است")
        return a

    def scalar(name, v, what):
        a = mat(name, v, what)
        if a.size != 1 or np.iscomplexobj(a) and a.imag.any():
            err(name, f"{what} اسکالر حقیقی است")
        return float(np.real(a.ravel()[0]))

    def text(name, v, what):
        t = text_of(v)
        if t is None:
            err(name, f"{what} متن است")
        return t

    def kind_of(v):
        if isinstance(v, StructArray) and v.shape == (1, 1):
            return v.data[0][0].get("FixedKind")
        return None

    def sdict(name, v, kind, what):
        if kind_of(v) != kind:
            err(name, f"{what} لازم است")
        return v.data[0][0]

    # ---------- quantization core ----------
    ROUND_ALIASES = {
        "nearest": "nearest", "ceiling": "ceiling",
        "ceil": "ceiling", "convergent": "convergent",
        "zero": "zero", "fix": "zero", "floor": "floor",
        "round": "round"}

    def round_stored(t, mode):
        """Round real array t to stored integers per mode.
        Nearest ties go to +Inf, Round ties away from zero,
        Convergent ties to even (documented fimath rules)."""
        if mode == "nearest":
            return np.floor(t + 0.5)
        if mode == "round":
            return np.sign(t) * np.floor(np.abs(t) + 0.5)
        if mode == "convergent":
            return np.rint(t)
        if mode == "ceiling":
            return np.ceil(t)
        if mode == "floor":
            return np.floor(t)
        return np.trunc(t)  # zero

    def stored_range(signed, w):
        if signed:
            return -(2.0 ** (w - 1)), 2.0 ** (w - 1) - 1.0
        return 0.0, 2.0 ** w - 1.0

    def quant_stored(values, signed, w, slope, bias, rounding,
                     overflow):
        """Real-world values -> stored integers (float array,
        complex split per part).  NaN maps to stored 0; Inf
        saturates to the extreme or wraps to 0 (documented)."""
        v = np.asarray(values)
        if np.iscomplexobj(v):
            re = quant_stored(v.real, signed, w, slope, bias,
                              rounding, overflow)
            im = quant_stored(v.imag, signed, w, slope, bias,
                              rounding, overflow)
            return re + 1j * im
        v = v.astype(float)
        lo, hi = stored_range(signed, w)
        with np.errstate(all="ignore"):
            t = (v - bias) / slope
            stored = round_stored(t, rounding)
        stored = np.where(np.isnan(v), 0.0, stored)
        if overflow == "wrap":
            stored = np.where(np.isinf(v), 0.0, stored)
            stored = lo + np.mod(stored - lo, 2.0 ** w)
        else:
            stored = np.where(np.isposinf(v), hi, stored)
            stored = np.where(np.isneginf(v), lo, stored)
            stored = np.clip(stored, lo, hi)
        return stored

    def best_fraction(values, signed, w, name):
        """Largest fraction length whose nearest-rounded stored
        integers stay in range (documented best precision)."""
        v = np.asarray(values, dtype=complex)
        parts = np.concatenate([v.real.ravel(), v.imag.ravel()])
        finite = parts[np.isfinite(parts)]
        if finite.size != parts.size:
            err(name, "مقدار نامتناهی numerictype کامل "
                      "می‌خواهد")
        if finite.size == 0 or np.all(finite == 0):
            return w - 1 if signed else w
        lo, hi = stored_range(signed, w)

        def feasible(f):
            with np.errstate(all="ignore"):
                stored = np.floor(np.ldexp(finite, f) + 0.5)
            return bool(np.all(stored >= lo) and
                        np.all(stored <= hi))

        a, b = -2000, 2000
        while a < b:
            mid = (a + b + 1) // 2
            if feasible(mid):
                a = mid
            else:
                b = mid - 1
        return a

    def slope_parts(slope):
        fe = math.floor(math.log2(slope))
        return slope / (2.0 ** fe), fe

    # ---------- numerictype ----------
    NT_PROPS = ["Signed", "Signedness", "WordLength",
                "FractionLength", "FixedExponent", "Slope",
                "Bias", "SlopeAdjustmentFactor", "Scaling",
                "DataTypeMode", "DataType"]

    def check_word(name, signed, w):
        if w != round(w) or w > 65535 or \
                (signed and w < 2) or (not signed and w < 1):
            err(name, "WordLength عدد صحیح در بازهٔ مجاز است "
                      "(علامت‌دار ۲ تا ۶۵۵۳۵)")
        return int(w)

    def make_nt(signed=1, w=16, scaling="BinaryPoint", f=15,
                slope=None, bias=0.0):
        if signed not in (0, 1, 0.0, 1.0, True, False):
            raise EvalError("fi: Signedness صفر یا یک است")
        signed = 1 if signed else 0
        if scaling == "BinaryPoint":
            slope = 2.0 ** (-f)
            bias = 0.0
            mode = "Fixed-point: binary point scaling"
        elif scaling == "SlopeBias":
            f = -slope_parts(slope)[1]
            mode = "Fixed-point: slope and bias scaling"
        else:
            slope, bias, f = 1.0, 0.0, None
            mode = "Fixed-point: unspecified scaling"
        saf, fe = slope_parts(slope)
        return {
            "FixedKind": "numerictype",
            "DataTypeMode": mode,
            "Signedness": "Signed" if signed else "Unsigned",
            "Signed": num(signed),
            "WordLength": num(w),
            "FractionLength": num(f) if f is not None
            else np.zeros((0, 0)),
            "FixedExponent": num(fe) if scaling != "Unspecified"
            else np.zeros((0, 0)),
            "Slope": num(slope), "Bias": num(bias),
            "SlopeAdjustmentFactor": num(saf),
            "Scaling": scaling, "DataType": "Fixed"}

    def nt_fields(name, d):
        """(signed, w, scaling, f, slope, bias) of an nt dict."""
        signed = int(scalar(name, d["Signed"], "Signed"))
        w = check_word(name, signed,
                       scalar(name, d["WordLength"], "WordLength"))
        scaling = d["Scaling"]
        slope = scalar(name, d["Slope"], "Slope")
        bias = scalar(name, d["Bias"], "Bias")
        f = None
        if scaling == "BinaryPoint":
            f = int(scalar(name, d["FractionLength"],
                           "FractionLength"))
        return signed, w, scaling, f, slope, bias

    def apply_nt_opts(name, base, opts):
        signed, w, scaling, f, slope, bias = nt_fields(name, base)
        if "Signed" in opts:
            signed = 1 if scalar(name, opts["Signed"],
                                 "Signed") else 0
        if "Signedness" in opts:
            t = text(name, opts["Signedness"], "Signedness")
            if t not in ("Signed", "Unsigned"):
                err(name, "Signedness یکی از Signed و Unsigned "
                          "است")
            signed = 1 if t == "Signed" else 0
        if "WordLength" in opts:
            w = scalar(name, opts["WordLength"], "WordLength")
        w = check_word(name, signed, w)
        if "FractionLength" in opts or "FixedExponent" in opts:
            if "FractionLength" in opts:
                f = scalar(name, opts["FractionLength"],
                           "FractionLength")
            else:
                f = -scalar(name, opts["FixedExponent"],
                            "FixedExponent")
            if f != round(f) or not -65535 <= f <= 65535:
                err(name, "FractionLength عدد صحیح در بازهٔ "
                          "‎-65535 تا 65535 است")
            scaling, f = "BinaryPoint", int(f)
        if "Slope" in opts or "Bias" in opts or \
                "SlopeAdjustmentFactor" in opts:
            if "SlopeAdjustmentFactor" in opts:
                saf = scalar(name, opts["SlopeAdjustmentFactor"],
                             "SlopeAdjustmentFactor")
                if not 1 <= saf < 2:
                    err(name, "SlopeAdjustmentFactor در بازهٔ "
                              "[1,2) است")
                fe = -f if f is not None else 0
                if "FixedExponent" in opts:
                    fe = scalar(name, opts["FixedExponent"],
                                "FixedExponent")
                slope = saf * (2.0 ** fe)
            if "Slope" in opts:
                slope = scalar(name, opts["Slope"], "Slope")
            if slope <= 0 or not math.isfinite(slope):
                err(name, "Slope مثبت و متناهی است")
            if "Bias" in opts:
                bias = scalar(name, opts["Bias"], "Bias")
            scaling = "SlopeBias"
        if "Scaling" in opts:
            t = text(name, opts["Scaling"], "Scaling")
            if t not in ("BinaryPoint", "SlopeBias",
                         "Unspecified"):
                err(name, "Scaling معتبر نیست")
            scaling = t
            if scaling == "BinaryPoint" and f is None:
                f = w - 1 if signed else w
        if "DataTypeMode" in opts or "DataType" in opts:
            err(name, "DataTypeMode در این گام فقط نقطهٔ ثابت "
                      "است")
        return make_nt(signed, w, scaling,
                       f if f is not None else 15, slope, bias)

    def parse_nt(name, a):
        if a and kind_of(a[0]) == "fi":
            base = dict(a[0].data[0][0]["numerictype"].data[0][0])
            rest = a[1:]
        elif a and kind_of(a[0]) == "numerictype":
            base = dict(a[0].data[0][0])
            rest = a[1:]
        elif a and text_of(a[0]) is not None and \
                text_of(a[0]) in ("double", "single", "boolean"):
            err(name, "numerictype شناور در این گام نیست")
        else:
            pos = []
            i = 0
            while i < len(a) and text_of(a[i]) is None:
                pos.append(scalar(name, a[i], "ورودی numerictype"))
                i += 1
            rest = a[i:]
            if len(pos) == 0:
                base = make_nt()
            elif len(pos) == 1:
                base = make_nt(pos[0], 16, "Unspecified")
            elif len(pos) == 2:
                base = make_nt(pos[0], check_word(name, pos[0],
                                                  pos[1]),
                               "Unspecified")
            elif len(pos) == 3:
                if pos[2] != round(pos[2]) or \
                        not -65535 <= pos[2] <= 65535:
                    err(name, "FractionLength عدد صحیح در بازهٔ "
                              "مجاز است")
                base = make_nt(pos[0],
                               check_word(name, pos[0], pos[1]),
                               "BinaryPoint", int(pos[2]))
            elif len(pos) == 4:
                if pos[2] <= 0 or not math.isfinite(pos[2]):
                    err(name, "Slope مثبت و متناهی است")
                base = make_nt(pos[0],
                               check_word(name, pos[0], pos[1]),
                               "SlopeBias", slope=pos[2],
                               bias=pos[3])
            elif len(pos) == 5:
                if not 1 <= pos[2] < 2 or pos[3] != round(pos[3]):
                    err(name, "SlopeAdjustmentFactor در [1,2) و "
                              "FixedExponent صحیح است")
                base = make_nt(pos[0],
                               check_word(name, pos[0], pos[1]),
                               "SlopeBias",
                               slope=pos[2] * (2.0 ** pos[3]),
                               bias=pos[4])
            else:
                err(name, "numerictype(s,w,f) یا (s,w,slope,bias) "
                          "یا (s,w,saf,fixedexponent,bias)")
        if rest:
            opts = name_value(name, rest, NT_PROPS)
            base = apply_nt_opts(name, base, opts)
        return struct(base)

    # ---------- fimath ----------
    FM_PROPS = ["RoundingMethod", "OverflowAction", "ProductMode",
                "SumMode", "ProductWordLength",
                "ProductFractionLength", "ProductFixedExponent",
                "ProductSlope", "ProductSlopeAdjustmentFactor",
                "ProductBias", "SumWordLength",
                "SumFractionLength", "SumFixedExponent",
                "SumSlope", "SumSlopeAdjustmentFactor", "SumBias",
                "MaxProductWordLength", "MaxSumWordLength",
                "CastBeforeSum"]

    def make_fm():
        d = {"FixedKind": "fimath",
             "RoundingMethod": "Nearest",
             "OverflowAction": "Saturate",
             "ProductMode": "FullPrecision",
             "SumMode": "FullPrecision",
             "CastBeforeSum": num(0),
             "MaxProductWordLength": num(65535),
             "MaxSumWordLength": num(65535)}
        for p in ("Product", "Sum"):
            d[p + "WordLength"] = num(32)
            d[p + "FractionLength"] = num(30)
            d[p + "FixedExponent"] = num(-30)
            d[p + "Slope"] = num(2.0 ** -30)
            d[p + "SlopeAdjustmentFactor"] = num(1)
            d[p + "Bias"] = num(0)
        return d

    def apply_fm_opts(name, base, opts):
        d = dict(base)
        for k, v in opts.items():
            if k == "RoundingMethod":
                t = text(name, v, k)
                if t not in ("Nearest", "Ceiling", "Convergent",
                             "Zero", "Floor", "Round"):
                    err(name, "RoundingMethod معتبر نیست")
                d[k] = t
            elif k == "OverflowAction":
                t = text(name, v, k)
                if t not in ("Saturate", "Wrap"):
                    err(name, "OverflowAction یکی از Saturate و "
                              "Wrap است")
                d[k] = t
            elif k in ("ProductMode", "SumMode"):
                t = text(name, v, k)
                if t not in ("FullPrecision", "KeepLSB",
                             "KeepMSB", "SpecifyPrecision"):
                    err(name, f"{k} معتبر نیست")
                d[k] = t
            elif k == "CastBeforeSum":
                d[k] = num(1 if scalar(name, v, k) else 0)
            elif k.endswith("SlopeAdjustmentFactor"):
                x = scalar(name, v, k)
                if not 1 <= x < 2:
                    err(name, f"{k} در بازهٔ [1,2) است")
                d[k] = num(x)
                p = k[:-len("SlopeAdjustmentFactor")]
                fe = scalar(name, d[p + "FixedExponent"],
                            "FixedExponent")
                d[p + "Slope"] = num(x * (2.0 ** fe))
            elif k.endswith("FixedExponent"):
                x = scalar(name, v, k)
                if x != round(x) or x == 0:
                    err(name, f"{k} عدد صحیح ناصفر است")
                p = k[:-len("FixedExponent")]
                d[k] = num(x)
                d[p + "FractionLength"] = num(-x)
                saf = scalar(name, d[p + "SlopeAdjustmentFactor"],
                             "SlopeAdjustmentFactor")
                d[p + "Slope"] = num(saf * (2.0 ** x))
            elif k.endswith("FractionLength"):
                x = scalar(name, v, k)
                if x != round(x) or x == 0:
                    err(name, f"{k} عدد صحیح ناصفر است")
                p = k[:-len("FractionLength")]
                d[k] = num(x)
                d[p + "FixedExponent"] = num(-x)
                saf = scalar(name, d[p + "SlopeAdjustmentFactor"],
                             "SlopeAdjustmentFactor")
                d[p + "Slope"] = num(saf * (2.0 ** (-x)))
            elif k.endswith("Slope"):
                x = scalar(name, v, k)
                if x <= 0 or not math.isfinite(x):
                    err(name, f"{k} مثبت و متناهی است")
                p = k[:-len("Slope")]
                saf, fe = slope_parts(x)
                d[k] = num(x)
                d[p + "SlopeAdjustmentFactor"] = num(saf)
                d[p + "FixedExponent"] = num(fe)
                d[p + "FractionLength"] = num(-fe)
            elif k.endswith("WordLength"):
                x = scalar(name, v, k)
                if x < 1 or x != round(x):
                    err(name, f"{k} عدد صحیح مثبت است")
                d[k] = num(x)
            else:  # ProductBias / SumBias
                d[k] = num(scalar(name, v, k))
        return d

    def parse_fm(name, a):
        if a and kind_of(a[0]) == "fi":
            base = dict(a[0].data[0][0]["fimath"].data[0][0])
            rest = a[1:]
        elif a and kind_of(a[0]) == "fimath":
            base = dict(a[0].data[0][0])
            rest = a[1:]
        else:
            base, rest = make_fm(), a
        if rest:
            base = apply_fm_opts(
                name, base, name_value(name, rest, FM_PROPS))
        return struct(base)

    # ---------- fi ----------
    def bits_of(stored_scalar, w):
        """Unsigned two's-complement bit pattern as int."""
        return int(stored_scalar) % (2 ** w)

    def make_fi(name, values, nt_d, fm_d, local_fm):
        signed, w, scaling, f, slope, bias = nt_fields(name, nt_d)
        if scaling == "Unspecified":
            f = best_fraction(values, signed, w, name)
            nt_d = make_nt(signed, w, "BinaryPoint", f)
            signed, w, scaling, f, slope, bias = \
                nt_fields(name, nt_d)
        rounding = ROUND_ALIASES[fm_d["RoundingMethod"].lower()]
        overflow = fm_d["OverflowAction"].lower()
        stored = quant_stored(values, signed, w, slope, bias,
                              rounding, overflow)
        data = slope * stored + bias
        if stored.size == 1 and not np.iscomplexobj(stored):
            u = bits_of(float(stored.ravel()[0]), w)
            bin_s = format(u, f"0{w}b")
            hex_s = format(u, f"0{(w + 3) // 4}X")
            oct_s = format(u, f"0{(w + 2) // 3}o")
            dec_s = str(u)
            sdec_s = str(int(stored.ravel()[0]))
            value_s = repr(float(data.ravel()[0]))
        else:
            # char-matrix data properties of arrays are not
            # reproduced (D6); first element stands in.
            bin_s = hex_s = oct_s = dec_s = sdec_s = ""
            value_s = ""
            if stored.size:
                u = bits_of(float(np.real(stored.ravel()[0])), w)
                bin_s = format(u, f"0{w}b")
                hex_s = format(u, f"0{(w + 3) // 4}X")
                oct_s = format(u, f"0{(w + 2) // 3}o")
                dec_s = str(u)
                sdec_s = str(int(np.real(stored.ravel()[0])))
        d = {"FixedKind": "fi", "Data": data,
             "StoredInteger": stored,
             "numerictype": struct(nt_d), "fimath": struct(fm_d),
             "HasLocalFimath": num(1 if local_fm else 0),
             "bin": bin_s, "dec": dec_s, "hex": hex_s,
             "oct": oct_s, "sdec": sdec_s, "Value": value_s,
             "RoundingMethod": fm_d["RoundingMethod"],
             "OverflowAction": fm_d["OverflowAction"],
             "ProductMode": fm_d["ProductMode"],
             "SumMode": fm_d["SumMode"]}
        for k in ("DataTypeMode", "Signedness", "Signed",
                  "WordLength", "FractionLength", "FixedExponent",
                  "Slope", "Bias", "SlopeAdjustmentFactor",
                  "Scaling", "DataType"):
            d[k] = nt_d[k]
        return struct(d)

    FI_NV = NT_PROPS + FM_PROPS + ["numerictype", "fimath"]

    def build_fi(name, a, forced_signed=None):
        if not a:
            return make_fi(name, np.zeros((0, 0)),
                           make_nt(forced_signed
                                   if forced_signed is not None
                                   else 1,
                                   16, "BinaryPoint",
                                   15 if forced_signed != 0 else 16),
                           make_fm(), False)
        v = a[0]
        if kind_of(v) == "fi":
            values = v.data[0][0]["Data"]
            base_nt = dict(v.data[0][0]["numerictype"]
                           .data[0][0])
            base_fm = dict(v.data[0][0]["fimath"].data[0][0])
            local = bool(scalar(name, v.data[0][0]
                                ["HasLocalFimath"], "HasLocalFimath"))
        else:
            values = mat(name, v, "v")
            base_nt = None
            base_fm = make_fm()
            local = False
        rest = list(a[1:])
        # positional numerictype / fimath objects
        for _ in range(2):
            if rest and kind_of(rest[0]) == "numerictype":
                base_nt = dict(rest.pop(0).data[0][0])
            elif rest and kind_of(rest[0]) == "fimath":
                base_fm = dict(rest.pop(0).data[0][0])
                local = True
            else:
                break
        # positional numeric s,w,... (s omitted for sfi/ufi)
        pos = []
        while rest and text_of(rest[0]) is None and \
                kind_of(rest[0]) is None:
            pos.append(scalar(name, rest.pop(0), "ورودی fi"))
        if rest and kind_of(rest[0]) == "fimath":
            base_fm = dict(rest.pop(0).data[0][0])
            local = True
        if pos:
            if forced_signed is None:
                signed, nums = pos[0], pos[1:]
            else:
                signed, nums = forced_signed, pos
            if len(nums) == 0:
                nt = make_nt(signed, 16, "Unspecified")
            elif len(nums) == 1:
                nt = make_nt(signed,
                             check_word(name, signed, nums[0]),
                             "Unspecified")
            elif len(nums) == 2:
                if nums[1] != round(nums[1]) or \
                        not -65535 <= nums[1] <= 65535:
                    err(name, "FractionLength عدد صحیح در بازهٔ "
                              "مجاز است")
                nt = make_nt(signed,
                             check_word(name, signed, nums[0]),
                             "BinaryPoint", int(nums[1]))
            elif len(nums) == 3:
                if nums[1] <= 0 or not math.isfinite(nums[1]):
                    err(name, "Slope مثبت و متناهی است")
                nt = make_nt(signed,
                             check_word(name, signed, nums[0]),
                             "SlopeBias", slope=nums[1],
                             bias=nums[2])
            elif len(nums) == 4:
                if not 1 <= nums[1] < 2 or \
                        nums[2] != round(nums[2]):
                    err(name, "SlopeAdjustmentFactor در [1,2) و "
                              "FixedExponent صحیح است")
                nt = make_nt(signed,
                             check_word(name, signed, nums[0]),
                             "SlopeBias",
                             slope=nums[1] * (2.0 ** nums[2]),
                             bias=nums[3])
            else:
                err(name, "fi(v,s,w,f) یا fi(v,s,w,slope,bias) یا "
                          "fi(v,s,w,saf,fixedexponent,bias)")
            base_nt = nt
        if base_nt is None:
            signed = forced_signed if forced_signed is not None \
                else 1
            base_nt = make_nt(signed, 16, "Unspecified")
        if forced_signed is not None:
            base_nt = apply_nt_opts(name, base_nt,
                                    {"Signed": num(forced_signed)})
        if rest:
            opts = name_value(name, rest, FI_NV)
            if "numerictype" in opts:
                base_nt = dict(sdict(name, opts.pop("numerictype"),
                                     "numerictype",
                                     "numerictype"))
            if "fimath" in opts:
                base_fm = dict(sdict(name, opts.pop("fimath"),
                                     "fimath", "fimath"))
                local = True
            nt_opts = {k: opts[k] for k in NT_PROPS if k in opts}
            fm_opts = {k: opts[k] for k in FM_PROPS if k in opts}
            if nt_opts:
                base_nt = apply_nt_opts(name, base_nt, nt_opts)
            if fm_opts:
                base_fm = apply_fm_opts(name, base_fm, fm_opts)
                local = True
        return make_fi(name, values, base_nt, base_fm, local)

    def fi_parts(name, v):
        return sdict(name, v, "fi", "fi")

    # ---------- quantizer ----------
    Q_DATAMODES = ("fixed", "ufixed", "float", "single", "double")
    Q_ROUNDMODES = ("ceil", "convergent", "fix", "floor",
                    "nearest", "round")
    Q_OVERFLOW = ("saturate", "wrap")
    Q_PROPS = ["DataMode", "Mode", "RoundMode", "OverflowMode",
               "Format"]

    def make_q():
        return {"FixedKind": "quantizer", "DataMode": "fixed",
                "Mode": "fixed", "RoundMode": "floor",
                "OverflowMode": "saturate",
                "Format": np.array([[16.0, 15.0]]),
                "Max": num(-np.inf), "Min": num(np.inf),
                "NOperations": num(0), "NOverflows": num(0),
                "NUnderflows": num(0)}

    def apply_q(name, d, key, v):
        if key in ("DataMode", "Mode"):
            t = text(name, v, key)
            if t not in Q_DATAMODES:
                err(name, "DataMode معتبر نیست")
            d["DataMode"] = d["Mode"] = t
            if t == "double":
                d["Format"] = np.array([[64.0, 11.0]])
            elif t == "single":
                d["Format"] = np.array([[32.0, 8.0]])
        elif key == "RoundMode":
            t = text(name, v, key)
            if t not in Q_ROUNDMODES:
                err(name, "RoundMode معتبر نیست")
            d["RoundMode"] = t
        elif key == "OverflowMode":
            t = text(name, v, key)
            if t not in Q_OVERFLOW:
                err(name, "OverflowMode یکی از saturate و wrap "
                          "است")
            d["OverflowMode"] = t
        elif key == "Format":
            a = mat(name, v, "Format").ravel()
            if a.size != 2 or np.any(a != np.round(a)):
                err(name, "Format بردار دو عنصری صحیح است")
            d["Format"] = a.reshape(1, 2).astype(float)
        return d

    def check_q(name, d):
        w, f = (int(x) for x in d["Format"].ravel())
        if d["DataMode"] in ("fixed", "ufixed"):
            if w < 2 or not 0 <= f <= w - 1:
                err(name, "Format ثابت: wordlength دست‌کم ۲ و "
                          "fractionlength میان ۰ و wordlength-1")
        elif d["DataMode"] == "float":
            if w < 3 or not 1 <= f < w:
                err(name, "Format شناور: [wordlength "
                          "exponentlength] معتبر نیست")
        return d

    def parse_q(name, a):
        d = make_q()
        i = 0
        while i < len(a):
            v = a[i]
            t = text_of(v)
            if t is not None and t in Q_PROPS:
                if i + 1 >= len(a):
                    err(name, "quantizer جفت نام-مقدار می‌خواهد")
                apply_q(name, d, t, a[i + 1])
                i += 2
            elif t is not None and t in Q_DATAMODES:
                apply_q(name, d, "DataMode", v)
                i += 1
            elif t is not None and t in Q_ROUNDMODES:
                apply_q(name, d, "RoundMode", v)
                i += 1
            elif t is not None and t in Q_OVERFLOW:
                apply_q(name, d, "OverflowMode", v)
                i += 1
            elif isinstance(v, StructArray) and v.shape == (1, 1) \
                    and kind_of(v) is None:
                for k, val in v.data[0][0].items():
                    if k not in Q_PROPS:
                        err(name, f"ویژگی quantizer ناشناخته: {k}")
                    apply_q(name, d, k, val)
                i += 1
            elif isinstance(v, CellArray):
                if i + 1 >= len(a) or \
                        not isinstance(a[i + 1], CellArray):
                    err(name, "quantizer(pn,pv) دو سلول می‌خواهد")
                pn = [c for row in v.data for c in row]
                pv = [c for row in a[i + 1].data for c in row]
                if len(pn) != len(pv):
                    err(name, "pn و pv هم‌اندازه‌اند")
                for k, val in zip(pn, pv):
                    apply_q(name, d, text(name, k, "pn"), val)
                i += 2
            elif t is None:
                apply_q(name, d, "Format", v)
                i += 1
            else:
                err(name, f"مقدار quantizer ناشناخته: {t}")
        return struct(check_q(name, d))

    def q_params(name, v):
        d = sdict(name, v, "quantizer", "quantizer")
        if d["DataMode"] not in ("fixed", "ufixed"):
            err(name, "quantizer شناور/تکی/دوتایی در این گام "
                      "نیست")
        w, f = (int(x) for x in mat(name, d["Format"],
                                    "Format").ravel())
        return d, (1 if d["DataMode"] == "fixed" else 0), w, f

    def q_quantize(name, q, values):
        d, signed, w, f = q_params(name, q)
        stored = quant_stored(values, signed, w, 2.0 ** (-f), 0.0,
                              ROUND_ALIASES[d["RoundMode"]],
                              d["OverflowMode"])
        return stored, (2.0 ** (-f)) * stored

    # ---------- fipref ----------
    PREF_ENUMS = {
        "NumberDisplay": ("bin", "dec", "hex", "int", "none",
                          "RealWorldValue"),
        "NumericTypeDisplay": ("full", "short", "none"),
        "FimathDisplay": ("full", "none"),
        "LoggingMode": ("Off", "on"),
        "DataTypeOverride": ("ForceOff", "ScaledDoubles",
                             "TrueDoubles", "TrueSingles"),
        "DataTypeOverrideAppliesTo": ("AllNumericTypes",
                                      "Fixed-Point",
                                      "Floating-Point")}

    def parse_pref(name, a):
        d = {"FixedKind": "fipref",
             "NumberDisplay": "RealWorldValue",
             "NumericTypeDisplay": "full",
             "FimathDisplay": "full", "LoggingMode": "Off",
             "DataTypeOverride": "ForceOff",
             "DataTypeOverrideAppliesTo": "AllNumericTypes"}
        if a:
            opts = name_value(name, a, list(PREF_ENUMS))
            for k, v in opts.items():
                t = text(name, v, k)
                if t not in PREF_ENUMS[k]:
                    err(name, f"{k} معتبر نیست")
                d[k] = t
        return struct(d)

    # ---------- function bodies ----------
    def one_arg(name, a):
        if len(a) != 1:
            err(name, f"{name} یک ورودی می‌خواهد")
        return a[0]

    def pred(fn):
        def body(it, a):
            return logical_scalar(fn(one_arg("is*", a)))
        return body

    def b_set_fimath(it, a):
        name = "setfimath"
        if len(a) != 2:
            err(name, "setfimath(a,F) دو ورودی می‌خواهد")
        d = fi_parts(name, a[0])
        fm = dict(sdict(name, a[1], "fimath", "fimath"))
        nt = dict(d["numerictype"].data[0][0])
        return make_fi(name, d["Data"], nt, fm, True)

    def b_remove_fimath(it, a):
        name = "removefimath"
        d = fi_parts(name, one_arg(name, a))
        nt = dict(d["numerictype"].data[0][0])
        return make_fi(name, d["Data"], nt, make_fm(), False)

    def b_quantize(it, a):
        name = "quantize"
        if len(a) != 2:
            err(name, "quantize(q,x) دو ورودی می‌خواهد")
        return q_quantize(name, a[0],
                          mat(name, a[1], "x"))[1]

    def b_quantizenumeric(it, a):
        name = "quantizenumeric"
        if len(a) not in (4, 5, 6):
            err(name, "quantizenumeric(x,s,w,f[,r[,o]])")
        x = mat(name, a[0], "x")
        signed = 1 if scalar(name, a[1], "s") else 0
        w = check_word(name, signed, scalar(name, a[2], "w"))
        f = scalar(name, a[3], "f")
        if f != round(f) or not -65535 <= f <= 65535:
            err(name, "f عدد صحیح در بازهٔ مجاز است")
        rounding = "nearest"
        overflow = "saturate"
        if len(a) >= 5:
            t = text(name, a[4], "r").lower()
            if t not in ROUND_ALIASES:
                err(name, "r روش گردکردن معتبر نیست")
            rounding = ROUND_ALIASES[t]
        if len(a) == 6:
            overflow = text(name, a[5], "o").lower()
            if overflow not in Q_OVERFLOW:
                err(name, "o یکی از saturate و wrap است")
        stored = quant_stored(x, signed, w, 2.0 ** (-int(f)), 0.0,
                              rounding, overflow)
        return (2.0 ** (-int(f))) * stored

    def char_rows(rows):
        # char matrix: rows joined by newline is NOT MATLAB;
        # single row stays a char vector, several rows become a
        # cell column of char vectors (catalogued D6).
        if len(rows) == 1:
            return rows[0]
        return CellArray([[r] for r in rows])

    def b_num2bin(it, a):
        name = "num2bin"
        if len(a) != 2:
            err(name, "num2bin(q,x) دو ورودی می‌خواهد")
        d, signed, w, f = q_params(name, a[0])
        x = mat(name, a[1], "x")
        stored, _ = q_quantize(name, a[0], x)
        rows = [format(bits_of(float(s), w), f"0{w}b")
                for s in np.real(stored).ravel(order="F")]
        return char_rows(rows)

    def b_bin2num(it, a):
        name = "bin2num"
        if len(a) != 2:
            err(name, "bin2num(q,b) دو ورودی می‌خواهد")
        d, signed, w, f = q_params(name, a[0])
        b = a[1]
        if isinstance(b, CellArray):
            rows = [text(name, c, "b")
                    for row in b.data for c in row]
        else:
            rows = [text(name, b, "b")]
        out = []
        for r in rows:
            if len(r) != w or any(c not in "01" for c in r):
                err(name, f"b رشتهٔ دودویی {w} بیتی است")
            u = int(r, 2)
            stored = u - 2 ** w if signed and u >= 2 ** (w - 1) \
                else u
            out.append(stored * (2.0 ** (-f)))
        return np.array(out, dtype=float).reshape(-1, 1)

    def b_num2int(it, a):
        name = "num2int"
        if len(a) != 2:
            err(name, "num2int(q,x) دو ورودی می‌خواهد")
        stored, _ = q_quantize(name, a[0], mat(name, a[1], "x"))
        return np.real(stored)

    def b_int2num(it, a):
        name = "int2num"
        if len(a) != 2:
            err(name, "int2num(q,x) دو ورودی می‌خواهد")
        d, signed, w, f = q_params(name, a[0])
        x = mat(name, a[1], "x")
        lo, hi = stored_range(signed, w)
        if np.any(np.real(x) != np.round(np.real(x))) or \
                np.any(np.real(x) < lo) or np.any(np.real(x) > hi):
            err(name, "x عدد صحیح ذخیره‌شده در بازهٔ quantizer "
                      "است")
        return (2.0 ** (-f)) * np.real(x)

    def stored_of(name, a):
        d = fi_parts(name, one_arg(name, a))
        return d, d["StoredInteger"]

    def b_stored_integer(it, a):
        d, stored = stored_of("storedInteger", a)
        w = int(scalar("storedInteger", d["WordLength"],
                       "WordLength"))
        if w > 64:
            err("storedInteger", "storedInteger بیش از ۶۴ بیت "
                                 "را پشتیبانی نمی‌کند")
        return stored

    def b_int(it, a):
        return stored_of("int", a)[1]

    def b_lsb(it, a):
        name = "lsb"
        v = one_arg(name, a)
        if kind_of(v) == "quantizer":
            d, signed, w, f = q_params(name, v)
            return num(2.0 ** (-f))
        d = fi_parts(name, v)
        return num(scalar(name, d["Slope"], "Slope"))

    def repr_fn(name, key):
        def body(it, a):
            d = fi_parts(name, one_arg(name, a))
            stored = d["StoredInteger"]
            w = int(scalar(name, d["WordLength"], "WordLength"))
            rows = []
            for s in np.real(stored).ravel(order="F"):
                u = bits_of(float(s), w)
                if key == "bin":
                    rows.append(format(u, f"0{w}b"))
                elif key == "hex":
                    rows.append(format(u, f"0{(w + 3) // 4}X"))
                elif key == "oct":
                    rows.append(format(u, f"0{(w + 2) // 3}o"))
                elif key == "dec":
                    rows.append(str(u))
                else:
                    rows.append(str(int(s)))
            if not rows:
                return ""
            return char_rows(rows)
        return body

    def bound_fn(name, upper):
        def body(it, a):
            v = one_arg(name, a)
            if kind_of(v) == "fi":
                nt = dict(v.data[0][0]["numerictype"].data[0][0])
                fm = dict(v.data[0][0]["fimath"].data[0][0])
                local = bool(scalar(name, v.data[0][0]
                                    ["HasLocalFimath"],
                                    "HasLocalFimath"))
            elif kind_of(v) == "numerictype":
                nt, fm, local = dict(v.data[0][0]), make_fm(), False
            else:
                err(name, f"{name} ورودی fi یا numerictype "
                          "می‌خواهد")
            signed, w, scaling, f, slope, bias = \
                nt_fields(name, nt)
            if scaling == "Unspecified":
                err(name, "numerictype با مقیاس نامشخص کران "
                          "ندارد")
            lo, hi = stored_range(signed, w)
            value = slope * (hi if upper else lo) + bias
            return make_fi(name, np.array([[value]]), nt, fm,
                           local)
        return body

    def bit_fn(name, msb):
        def body(it, a):
            d = fi_parts(name, one_arg(name, a))
            stored = d["StoredInteger"]
            w = int(scalar(name, d["WordLength"], "WordLength"))
            idx = w - 1 if msb else 0
            bits = [(bits_of(float(s), w) >> idx) & 1
                    for s in np.real(stored).ravel(order="F")]
            return np.array(bits, dtype=float).reshape(
                stored.shape, order="F")
        return body

    def q_len_fn(name, which):
        def body(it, a):
            d = sdict(name, one_arg(name, a), "quantizer",
                      "quantizer")
            return num(d["Format"].ravel()[which])
        return body

    S = {}

    def add(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    add("fi", lambda it, a: build_fi("fi", a),
        "a = fi(v,s,w,f)\nشیء عددی نقطهٔ ثابت؛ پیش‌فرض "
        "علامت‌دار، WordLength=16 و FractionLength بهترین دقت؛ "
        "fi(v,s,w,slope,bias) مقیاس شیب و بایاس است.\n"
        "مثال: a = fi(pi,1,8,3)", (-1, 1))
    add("sfi", lambda it, a: build_fi("sfi", a, 1),
        "a = sfi(v,w,f)\nfi علامت‌دار (ناهم‌توصیه؛ fi را به کار "
        "ببرید).\nمثال: a = sfi(pi,8,3)", (-1, 1))
    add("ufi", lambda it, a: build_fi("ufi", a, 0),
        "a = ufi(v,w,f)\nfi بی‌علامت.\nمثال: a = ufi(pi,8,4)",
        (-1, 1))
    add("fimath", lambda it, a: parse_fm("fimath", a),
        "F = fimath('RoundingMethod','Floor',"
        "'OverflowAction','Wrap')\nقواعد حساب نقطهٔ ثابت؛ "
        "پیش‌فرض Nearest و Saturate و FullPrecision.\n"
        "مثال: F = fimath()", (-1, 1))
    add("numerictype", lambda it, a: parse_nt("numerictype", a),
        "T = numerictype(s,w,f)\nنوع عددی؛ پیش‌فرض علامت‌دار "
        "۱۶ بیت با FractionLength=15.\n"
        "مثال: T = numerictype(1,8,4)", (-1, 1))
    add("quantizer", lambda it, a: parse_q("quantizer", a),
        "q = quantizer('fixed','floor','wrap',[6 2])\nشیء "
        "کوانتایزر؛ پیش‌فرض fixed و floor و saturate و "
        "Format=[16 15].\nمثال: q = quantizer()", (-1, 1))
    add("fipref", lambda it, a: parse_pref("fipref", a),
        "P = fipref('NumberDisplay','bin')\nترجیح‌های نمایش "
        "fi؛ پیش‌فرض RealWorldValue و full و full و Off و "
        "ForceOff.\nمثال: P = fipref()", (-1, 1))
    add("isfi", pred(lambda v: kind_of(v) == "fi"),
        "tf = isfi(a)\nآیا ورودی fi است؟\n"
        "مثال: tf = isfi(fi(pi))", (1, 1))
    add("isfimath", pred(lambda v: kind_of(v) == "fimath"),
        "tf = isfimath(F)\nآیا ورودی fimath است؟\n"
        "مثال: tf = isfimath(fimath())", (1, 1))
    add("isquantizer", pred(lambda v: kind_of(v) == "quantizer"),
        "tf = isquantizer(q)\nآیا ورودی quantizer است؟\n"
        "مثال: tf = isquantizer(quantizer())", (1, 1))
    add("isfipref", pred(lambda v: kind_of(v) == "fipref"),
        "tf = isfipref(P)\nآیا ورودی fipref است؟\n"
        "مثال: tf = isfipref(fipref())", (1, 1))
    add("isfimathlocal",
        pred(lambda v: kind_of(v) == "fi" and bool(
            v.data[0][0]["HasLocalFimath"].ravel()[0])),
        "tf = isfimathlocal(a)\nآیا fi fimath محلی دارد؟\n"
        "مثال: tf = isfimathlocal(fi(pi))", (1, 1))
    add("issigned",
        pred(lambda v: kind_of(v) in ("fi", "numerictype") and
             bool(v.data[0][0]["Signed"].ravel()[0])),
        "tf = issigned(a)\nآیا نوع علامت‌دار است؟\n"
        "مثال: tf = issigned(fi(pi,0,8,4))", (1, 1))
    add("isfixed",
        pred(lambda v: kind_of(v) in ("fi", "numerictype")),
        "tf = isfixed(a)\nآیا ورودی نوع نقطهٔ ثابت است؟\n"
        "مثال: tf = isfixed(fi(pi))", (1, 1))
    add("isscalingbinarypoint",
        pred(lambda v: kind_of(v) in ("fi", "numerictype") and
             v.data[0][0]["Scaling"] == "BinaryPoint"),
        "tf = isscalingbinarypoint(a)\nآیا مقیاس نقطهٔ دودویی "
        "است؟\nمثال: tf = isscalingbinarypoint(fi(pi,1,8,3))",
        (1, 1))
    add("isslopebiasscaled",
        pred(lambda v: kind_of(v) in ("fi", "numerictype") and
             v.data[0][0]["Scaling"] == "SlopeBias"),
        "tf = isslopebiasscaled(a)\nآیا مقیاس شیب و بایاس است؟\n"
        "مثال: tf = isslopebiasscaled(fi(pi,1,16,3,2))", (1, 1))
    add("setfimath", b_set_fimath,
        "a = setfimath(a,F)\nfimath را به fi می‌نشاند.\n"
        "مثال: a = setfimath(fi(pi),fimath())", (2, 1))
    add("removefimath", b_remove_fimath,
        "a = removefimath(a)\nfimath محلی fi را برمی‌دارد.\n"
        "مثال: a = removefimath(fi(pi))", (1, 1))
    add("quantize", b_quantize,
        "y = quantize(q,x)\nداده را با quantizer کوانتیزه "
        "می‌کند؛ خروجی double است.\n"
        "مثال: y = quantize(quantizer([5 3]),pi)", (2, 1))
    add("quantizenumeric", b_quantizenumeric,
        "y = quantizenumeric(x,s,w,f,r,o)\nکوانتیزهٔ عددی بی‌"
        "ساخت fi؛ پیش‌فرض nearest و saturate.\n"
        "مثال: y = quantizenumeric(pi,1,16,13,'ceil')", (-1, 1))
    add("num2bin", b_num2bin,
        "b = num2bin(q,x)\nنمایش دودویی مکمل دو با quantizer.\n"
        "مثال: b = num2bin(quantizer([5 3]),0.5)", (2, 1))
    add("bin2num", b_bin2num,
        "x = bin2num(q,b)\nرشتهٔ دودویی مکمل دو را با quantizer "
        "به عدد بدل می‌کند.\n"
        "مثال: x = bin2num(quantizer([3 2]),'111')", (2, 1))
    add("num2int", b_num2int,
        "y = num2int(q,x)\nعدد صحیح ذخیره‌شده با quantizer.\n"
        "مثال: y = num2int(quantizer([5 3]),0.5)", (2, 1))
    add("int2num", b_int2num,
        "x = int2num(q,y)\nعدد صحیح ذخیره‌شده را با quantizer "
        "به مقدار واقعی بدل می‌کند.\n"
        "مثال: x = int2num(quantizer([5 3]),4)", (2, 1))
    add("storedInteger", b_stored_integer,
        "y = storedInteger(a)\nعدد صحیح ذخیره‌شدهٔ fi.\n"
        "مثال: y = storedInteger(fi(-0.5,1,3,1))", (1, 1))
    add("storedIntegerToDouble", b_int,
        "y = storedIntegerToDouble(a)\nعدد صحیح ذخیره‌شدهٔ fi "
        "به صورت double.\n"
        "مثال: y = storedIntegerToDouble(fi(pi,1,8,3))", (1, 1))
    add("int", b_int,
        "y = int(a)\nعدد صحیح ذخیره‌شدهٔ fi.\n"
        "مثال: y = int(fi(-0.5,1,3,1))", (1, 1))
    add("lsb", b_lsb,
        "y = lsb(a)\nمقیاس کم‌ارزش‌ترین بیت fi یا quantizer.\n"
        "مثال: y = lsb(fi(pi,1,8,3))", (1, 1))
    for nm, key, fa in (("bin", "bin", "دودویی بی‌علامت"),
                        ("hex", "hex", "شانزده‌شانزدهی"),
                        ("oct", "oct", "هشت‌هشتی"),
                        ("dec", "dec", "دهدهی بی‌علامت"),
                        ("sdec", "sdec", "دهدهی علامت‌دار")):
        add(nm, repr_fn(nm, key),
            f"s = {nm}(a)\nنمایش {fa} عدد صحیح ذخیره‌شدهٔ fi.\n"
            f"مثال: s = {nm}(fi(-0.5,1,3,1))", (1, 1))
    add("lowerbound", bound_fn("lowerbound", False),
        "y = lowerbound(T)\nکمترین مقدار نمایان‌پذیر numerictype "
        "یا fi.\nمثال: y = lowerbound(numerictype(1,8,3))",
        (1, 1))
    add("upperbound", bound_fn("upperbound", True),
        "y = upperbound(T)\nبیشترین مقدار نمایان‌پذیر "
        "numerictype یا fi.\n"
        "مثال: y = upperbound(numerictype(1,8,3))", (1, 1))
    add("getlsb", bit_fn("getlsb", False),
        "y = getlsb(a)\nکم‌ارزش‌ترین بیت عدد ذخیره‌شدهٔ fi.\n"
        "مثال: y = getlsb(fi(-0.5,1,3,1))", (1, 1))
    add("getmsb", bit_fn("getmsb", True),
        "y = getmsb(a)\nپرارزش‌ترین بیت عدد ذخیره‌شدهٔ fi.\n"
        "مثال: y = getmsb(fi(-0.5,1,3,1))", (1, 1))
    add("wordlength", q_len_fn("wordlength", 0),
        "w = wordlength(q)\nطول کلمهٔ quantizer.\n"
        "مثال: w = wordlength(quantizer([5 3]))", (1, 1))
    add("fractionlength", q_len_fn("fractionlength", 1),
        "f = fractionlength(q)\nطول کسر quantizer.\n"
        "مثال: f = fractionlength(quantizer([5 3]))", (1, 1))
    return S
