"""گام ۵۱۸ — هستهٔ عناصر مدار RF Toolbox (لاین ۲).

خانوادهٔ پیشنهادی تبدیل‌های پارامتر شبکه پیش‌تر پوشش داشت
(fuzz430 + compat433)، پس خانوادهٔ مستند دیگری برگزیده شد:
عناصر مدار RF که در PHASES-fa.md و fuzz*.md و compat*.md
هیچ اثری از آن‌ها نیست (grep واژه‌ای capacitor و inductor و
resistor و seriesRLC و shuntRLC و attenuator و
mutualInductor و phaseshift و noisefigure تهی بود). نه نام
مستند غایب ساخته شد: capacitor و inductor و resistor و
attenuator و seriesRLC و shuntRLC و mutualInductor و
phaseshift و noisefigure. قرارداد و پیش‌فرض هر نام از
صفحه‌های رسمی MathWorks خوانده شد؛ شاهد فازینگ بذردار در
test_fuzz518.py و گزارش fuzz518-fa.md است. اشیا struct با
فیلدهای مستند و فیلد نشانگر Type (به الگوی ext_compat433)
هستند و هیچ نام موجودی override نمی‌شود؛ ثبت ماژول با glob
خودکار ext_*.py در mr.py است و mr.py دست نخورده است.
"""


def register(H):
    import math

    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "RF و آنتن"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    # ---------- helpers ----------
    def real_scalar(v, name, what):
        if isinstance(v, np.ndarray) and v.dtype != object \
                and v.size == 1 \
                and not (np.iscomplexobj(v)
                         and np.imag(v.ravel()[0]) != 0):
            return float(np.real(v.ravel()[0]))
        err(name, f"{what} اسکالر حقیقی باشد")

    def check(name, what, x, lo=None, hi=None,
              allow_inf=False, lo_open=False):
        if math.isnan(x) or (not allow_inf
                             and not math.isfinite(x)):
            err(name, f"{what} متناهی باشد")
        if lo is not None and (x <= lo if lo_open else x < lo):
            err(name, f"{what} باید "
                + ("> " if lo_open else ">= ")
                + f"{lo} باشد، {x} آمد")
        if hi is not None and x > hi:
            err(name, f"{what} باید <= {hi} باشد، {x} آمد")
        return np.array([[x]])

    def terminals(four):
        names = ["p1+", "p2+", "p1-", "p2-"] if four \
            else ["p", "n"]
        return CellArray([names])

    def make(kind, fields):
        fields = dict(fields)
        fields["Type"] = kind
        return StructArray(list(fields), [[fields]])

    # ---------- basic elements (positional value [, name]) --
    BASIC = {
        # name: (value field, default Name, lo, lo_open)
        "capacitor": ("Capacitance", "C", None, False),
        "inductor": ("Inductance", "L", None, False),
        "resistor": ("Resistance", "R", 0.0, False),
    }

    def basic(name):
        field, default_name, lo, lo_open = BASIC[name]

        def fn(it, a):
            if not 1 <= len(a) <= 2:
                err(name, f"{name}(value) یا "
                    f"{name}(value,name) می‌خواهد")
            x = real_scalar(a[0], name, field)
            val = check(name, field, x, lo=lo,
                        lo_open=lo_open)
            nm = default_name
            if len(a) == 2:
                nm = text_of(a[1])
                if nm is None or not nm:
                    err(name, "نام رشتهٔ ناتهی باشد")
            return make(name, {field: val, "Name": nm,
                               "Terminals": terminals(False)})
        return fn

    # ---------- name-value elements ----------
    # kind -> [(field, default, validator kind)] in documented
    # order; NumPorts/Terminals read-only appended after.
    SPECS = {
        "attenuator": [
            ("Name", "Attenuator", "name"),
            ("Attenuation", 3.0, "finite"),
            ("Zin", 50.0, "pos"),
            ("Zout", 50.0, "pos")],
        "seriesRLC": [
            ("Name", "seriesRLC", "name"),
            ("R", 0.0, "nonneg"),
            ("L", 0.0, "nonneg"),
            ("C", 0.0, "nonneg")],
        "shuntRLC": [
            ("Name", "shuntRLC", "name"),
            ("R", math.inf, "nonneg_inf"),
            ("L", math.inf, "nonneg_inf"),
            ("C", 0.0, "nonneg")],
        "mutualInductor": [
            ("Name", "MutualInductor", "name"),
            ("Inductance1", 1e-6, "pos"),
            ("Inductance2", 1e-6, "pos"),
            ("CouplingCoefficient", 0.9, "unit")],
        "phaseshift": [
            ("Name", "phaseshift", "name"),
            ("Phaseshift", 90.0, "pos")],
    }

    def validate(name, field, kind, v):
        if kind == "name":
            t = text_of(v)
            if t is None or not t:
                err(name, f"{field} رشتهٔ ناتهی باشد")
            return t
        x = real_scalar(v, name, field)
        if kind == "finite":
            return check(name, field, x)
        if kind == "pos":
            return check(name, field, x, lo=0.0, lo_open=True)
        if kind == "nonneg":
            return check(name, field, x, lo=0.0)
        if kind == "nonneg_inf":
            return check(name, field, x, lo=0.0,
                         allow_inf=True)
        if kind == "unit":
            return check(name, field, x, lo=0.0, hi=1.0)
        raise AssertionError(kind)

    def nv_constructor(name):
        spec = SPECS[name]
        fields = [f for f, _, _ in spec]
        kinds = {f: k for f, _, k in spec}

        def fn(it, a):
            if len(a) % 2:
                err(name, "آرگومان‌ها جفت نام-مقدار باشند")
            d = {}
            for f, default, _k in spec:
                d[f] = default if isinstance(default, str) \
                    else np.array([[float(default)]])
            for i in range(0, len(a), 2):
                key = text_of(a[i])
                if key is None:
                    err(name, "نام ویژگی رشته باشد")
                match = next(
                    (f for f in fields
                     if f.lower() == key.strip().lower()), None)
                if match is None:
                    err(name, f"ویژگی '{key}' مستند نیست؛ "
                        f"ویژگی‌ها: {', '.join(fields)}")
                d[match] = validate(name, match,
                                    kinds[match], a[i + 1])
            d["NumPorts"] = np.array([[2.0]])
            d["Terminals"] = terminals(True)
            return make(name, d)
        return fn

    # ---------- noisefigure ----------
    def noisefigure(it, a):
        name = "noisefigure"
        if not 2 <= len(a) <= 3:
            err(name, "noisefigure(RLCckt,frequency[,zs]) "
                "می‌خواهد")
        obj = a[0]
        if not isinstance(obj, StructArray) or obj.size != 1 \
                or "Type" not in obj.fields:
            err(name, "شیء seriesRLC یا shuntRLC می‌خواهد؛ "
                "خط انتقال ساخته نشده است")
        row = obj.data[0][0]
        kind = text_of(row["Type"])
        if kind not in ("seriesRLC", "shuntRLC"):
            err(name, "شیء seriesRLC یا shuntRLC می‌خواهد؛ "
                "خط انتقال ساخته نشده است")
        freq = real_scalar(a[1], name, "frequency")
        check(name, "frequency", freq, lo=0.0, lo_open=True)
        zs = 50.0
        if len(a) == 3:
            zs = real_scalar(a[2], name, "zs")
            check(name, "zs", zs, lo=0.0, lo_open=True)
        r = real_scalar(row["R"], name, "R")
        check(name, "R", r, lo=0.0, allow_inf=True)
        # Passive two-port at uniform temperature: the noise
        # factor is 1 + R/zs (series impedance) resp.
        # 1 + zs/R (shunt admittance, G = 1/R); the lossless
        # L and C parts cancel, so nf is frequency-free.
        # Both official examples pin this: series
        # R=2e3, zs=50 -> 10*log10(41) = 16.1278 and shunt
        # R=60, zs=50 -> 10*log10(1+50/60) = 2.6324.
        if kind == "seriesRLC":
            factor = 1.0 + r / zs
        else:
            factor = 1.0 + zs / r if r > 0 else math.inf
        return np.array([[10.0 * math.log10(factor)]])

    S = {}

    def add(name, fn, help_text, arity):
        S[name] = (fn, help_text, arity, cat)

    add("capacitor", basic("capacitor"),
        "c = capacitor(cvalue[,cname])\nخازن مدار RF؛ مقدار "
        "اسکالر حقیقی فاراد (منفی از R2023a پذیرفته است) و نام "
        "پیش‌فرض 'C' و Terminals برابر {'p' 'n'}.\n"
        "مثال: c = capacitor(2e-6); v = c.Capacitance", (2, 1))
    add("inductor", basic("inductor"),
        "l = inductor(lvalue[,lname])\nسلف مدار RF؛ مقدار "
        "اسکالر حقیقی هانری (منفی از R2023a پذیرفته است) و نام "
        "پیش‌فرض 'L' و Terminals برابر {'p' 'n'}.\n"
        "مثال: l = inductor(3e-9); v = l.Inductance", (2, 1))
    add("resistor", basic("resistor"),
        "r = resistor(rvalue[,rname])\nمقاومت مدار RF؛ مقدار "
        "اسکالر نامنفی اهم و نام پیش‌فرض 'R' و Terminals "
        "برابر {'p' 'n'}.\n"
        "مثال: r = resistor(100); v = r.Resistance", (2, 1))
    add("attenuator", nv_constructor("attenuator"),
        "att = attenuator('Attenuation',dB,'Zin',z,'Zout',z)\n"
        "تضعیف‌کنندهٔ دوپورتی؛ پیش‌فرض Attenuation=3 dB و "
        "Zin=Zout=50 و NumPorts=2.\n"
        "مثال: att = attenuator('Attenuation',18,'Zin',600,"
        "'Zout',600); d = att.Attenuation", (8, 1))
    add("seriesRLC", nv_constructor("seriesRLC"),
        "rlc = seriesRLC('R',r,'L',l,'C',c)\nمدار RLC سری "
        "دوپورتی؛ پیش‌فرض R=L=C=0 و NumPorts=2.\n"
        "مثال: rlc = seriesRLC('R',2e3,'L',40e-3,'C',1e-6); "
        "r = rlc.R", (8, 1))
    add("shuntRLC", nv_constructor("shuntRLC"),
        "rlc = shuntRLC('R',r,'L',l,'C',c)\nمدار RLC موازی "
        "دوپورتی؛ پیش‌فرض R=L=inf و C=0 و NumPorts=2.\n"
        "مثال: rlc = shuntRLC('R',60,'L',1e-3,'C',50e-6); "
        "r = rlc.R", (8, 1))
    add("mutualInductor", nv_constructor("mutualInductor"),
        "mi = mutualInductor('Inductance1',l1,'Inductance2',l2,"
        "'CouplingCoefficient',k)\nسلف متقابل؛ پیش‌فرض "
        "Inductance1=Inductance2=1e-6 و CouplingCoefficient="
        "0.9 میان 0 و 1.\n"
        "مثال: mi = mutualInductor('Inductance1',33e-9,"
        "'Inductance2',26e-9,'CouplingCoefficient',0.55); "
        "k = mi.CouplingCoefficient", (8, 1))
    add("phaseshift", nv_constructor("phaseshift"),
        "psh = phaseshift('Phaseshift',deg)\nمدار شیفت فاز "
        "دوپورتی؛ پیش‌فرض Phaseshift=90 درجه و NumPorts=2.\n"
        "مثال: psh = phaseshift('Phaseshift',25); "
        "d = psh.Phaseshift", (4, 1))
    add("noisefigure", noisefigure,
        "nf = noisefigure(RLCckt,frequency[,zs])\nعدد نویز "
        "مدار seriesRLC یا shuntRLC بر حسب dB؛ zs پیش‌فرض 50 "
        "اهم؛ سری 10*log10(1+R/zs) و موازی "
        "10*log10(1+zs/R).\n"
        "مثال: rlc = seriesRLC('R',2e3,'L',40e-3,'C',1e-6); "
        "nf = noisefigure(rlc,1e9)", (3, 1))
    return S
