# -*- coding: utf-8 -*-
"""گام ۵۲۱ — بستن نقص‌های عناصر مدار RF فازینگ ۵۱۸ (D1 تا D8).

قرارداد هر حکم از صفحه‌های رسمی MathWorks خوانده شد (فهرست در
compat521-fa.md). D1: class/isa/isobject برای هشت عنصر ۵۱۸ و
کلاس‌های تازهٔ D3 (شناسایی از فیلد نشانگر Type و مجموعهٔ
فیلدها، الگوی گام‌های ۵۱۳ و ۵۱۷). D2: sparameters برای عناصر
و مدار و groupdelay — همه با مدل تحلیلی استاندارد (ABCD و
تحلیل گرهی MNA و مشتق فاز با Aperture مستند) و لنگرهای عددی
مثال‌های رسمی. D3: چهارده نام ماندهٔ کاتالوگ ساخته شد:
circuit و add و setports و clone و rfbudget (حل‌گر Friis
مستند) و amplifier و modulator و rfelement و nport و
lcladder و rffilter (سنتز Butterworth و Chebyshev) و
rfantenna و txlineMicrostrip (مدل Hammerstad برچسب‌خورده) و
txlineCoaxial (RLGC دقیق، لنگر getZ0 رسمی) و groupdelay.
D4 نیمه: fieldnames فیلد نشانگر Type را پنهان می‌کند ولی
دسترسی مستقیم s.Type و isfield سر جایش است. D5 و D6 پین
ماند: بازسنجی هنگام انتساب با نمایش struct ممکن نیست و صورت
برهنهٔ سازنده در فهرست mr.py است که این لاین دست نمی‌زند.
D7 نیمه: هر دو املای Phaseshift و PhaseShift فیلدند، چون سند
با خودش ناهمخوان است. D8: C=0 در seriesRLC یعنی نبود خازن
(اتصال کوتاه) و در shuntRLC یعنی نبود شاخه؛ Attenuation منفی
بهره است؛ دو سر بازهٔ CouplingCoefficient هر دو کار می‌کنند.
نمایش زیرین همان struct گام ۵۱۸ است؛ این ماژول پس از آن بار
می‌شود و نام‌های موجود را با گرفتن اصلشان override می‌کند.
"""
import copy
import math


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "RF و آنتن"
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    CATEGORY = {}
    for _title, _names in _mr._HELP_CATEGORIES:
        for _n in _names:
            CATEGORY[_n] = _title

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    # ---------- helpers ----------
    def is_num(v):
        return isinstance(v, np.ndarray) and v.dtype != object

    def real_scalar(v, name, what):
        if is_num(v) and v.size == 1 and not (
                np.iscomplexobj(v)
                and np.imag(v.ravel()[0]) != 0):
            return float(np.real(v.ravel()[0]))
        err(name, f"{what} اسکالر حقیقی باشد")

    def num_vec(v, name, what):
        if is_num(v) and not np.iscomplexobj(v):
            a = np.asarray(v, dtype=float)
            if a.ndim <= 2 and min(a.shape + (1,)) == 1 \
                    and a.size:
                return a.ravel()
        err(name, f"{what} بردار عددی باشد")

    def pairs(a, name):
        if len(a) % 2:
            err(name, "آرگومان‌ها جفت نام-مقدار باشند")
        out = []
        for i in range(0, len(a), 2):
            key = text_of(a[i])
            if key is None:
                err(name, "نام ویژگی رشته باشد")
            out.append((key.strip(), a[i + 1]))
        return out

    def cell_row(items):
        return CellArray([list(items)])

    def terminals(nports):
        names = [f"p{i + 1}+" for i in range(nports)] + \
                [f"p{i + 1}-" for i in range(nports)]
        return cell_row(names)

    def make(kind, fields):
        fields = dict(fields)
        fields["Type"] = kind
        return StructArray(list(fields), [[fields]])

    def scalar_arr(x):
        return np.array([[float(x)]])

    # ---------- object identity (D1) ----------
    MARKER_CLASSES = {
        "capacitor", "inductor", "resistor", "attenuator",
        "seriesRLC", "shuntRLC", "mutualInductor",
        "phaseshift", "amplifier", "modulator", "rfelement",
        "nport", "lcladder", "rffilter", "txlineCoaxial",
        "circuit", "rfbudget",
    }
    RFANT_FIELDS = {"Name", "Type", "Gain", "Z", "TxEIRP",
                    "PathLoss", "NumPorts", "Terminals"}
    MICRO_FIELDS = {"Name", "Type", "Width", "Height",
                    "DielectricThickness", "TotalHeight",
                    "Thickness", "EpsilonR", "LossTangent",
                    "SigmaCond", "LineLength", "StubMode",
                    "Termination", "NumPorts", "Terminals"}

    def object_class(v):
        if not isinstance(v, StructArray) or v.size == 0:
            return None
        fields = set(v.fields)
        if fields == RFANT_FIELDS:
            return "rfantenna"
        if fields == MICRO_FIELDS:
            return "txlineMicrostrip"
        if "Type" in fields:
            t = text_of(v.data[0][0]["Type"])
            if t in MARKER_CLASSES:
                return t
        return None

    def class521(it, a):
        if a:
            oc = object_class(a[0])
            if oc:
                return oc
        return ORIG["class"](it, a)

    def isa521(it, a):
        if len(a) == 2:
            oc = object_class(a[0])
            name = text_of(a[1])
            if oc and name is not None:
                return np.array([[name.strip() == oc]],
                                dtype=bool)
        return ORIG["isa"](it, a)

    def isobject521(it, a):
        if a and object_class(a[0]):
            return np.array([[True]], dtype=bool)
        return ORIG["isobject"](it, a)

    def fieldnames521(it, a):
        # D4 half-close: hide the house Type marker (and only
        # it) for RF objects whose Type is the marker, not a
        # documented property (rfantenna/txlineMicrostrip keep
        # their documented Type field visible).
        out = ORIG["fieldnames"](it, a)
        if a and isinstance(a[0], StructArray):
            oc = object_class(a[0])
            if oc in MARKER_CLASSES:
                rows = [r for r in out.data if r[0] != "Type"]
                return CellArray(rows)
        return out

    def phaseshift521(it, a):
        # D7 half-close: documented header spells the property
        # Phaseshift, the executed example PhaseShift; carry
        # both fields with the same value.
        out = ORIG["phaseshift"](it, a)
        out = copy.deepcopy(out)
        d = out.data[0][0]
        d["PhaseShift"] = np.array(d["Phaseshift"], dtype=float)
        fields = list(out.fields)
        fields.insert(fields.index("Phaseshift") + 1,
                      "PhaseShift")
        return StructArray(fields, [[d]])

    # ---------- generic name-value constructor ----------
    # spec: [(field, default, validator)] validator kinds:
    # name, finite, nonneg, pos, pos_inf, nonneg_inf, unit,
    # bool, enum:..., complex_pos, any
    def validate(name, field, kind, v):
        if kind == "any":
            return copy.deepcopy(v)
        if kind == "name":
            t = text_of(v)
            if t is None or not t:
                err(name, f"{field} رشتهٔ ناتهی باشد")
            return t
        if kind.startswith("enum:"):
            t = text_of(v)
            opts = kind[5:].split("|")
            if t is None or t.strip() not in opts:
                err(name, f"{field} یکی از "
                    f"{' و '.join(opts)} باشد")
            return t.strip()
        if kind == "bool":
            x = real_scalar(v, name, field)
            return scalar_arr(1.0 if x else 0.0)
        if kind == "complex_pos":
            if is_num(v) and v.size == 1:
                z = complex(np.asarray(v).ravel()[0])
                if np.isfinite(z.real) and np.isfinite(z.imag) \
                        and z.real > 0:
                    return np.array([[z]])
            err(name, f"{field} اسکالر با بخش حقیقی مثبت باشد")
        x = real_scalar(v, name, field)
        if kind == "finite" and not math.isfinite(x):
            err(name, f"{field} متناهی باشد")
        if kind == "nonneg" and not (math.isfinite(x)
                                     and x >= 0):
            err(name, f"{field} نامنفی متناهی باشد، {x} آمد")
        if kind == "pos" and not (math.isfinite(x) and x > 0):
            err(name, f"{field} مثبت متناهی باشد، {x} آمد")
        if kind == "pos_inf" and not x > 0:
            err(name, f"{field} مثبت باشد، {x} آمد")
        if kind == "nonneg_inf" and not x >= 0:
            err(name, f"{field} نامنفی باشد، {x} آمد")
        if kind == "unit" and not 0 <= x <= 1:
            err(name, f"{field} میان 0 و 1 باشد، {x} آمد")
        return scalar_arr(x)

    def nv_object(name, spec, extra=None):
        fields = [f for f, _, _ in spec]
        kinds = {f: k for f, _, k in spec}

        def fn(it, a):
            d = {}
            for f, default, _k in spec:
                if isinstance(default, str):
                    d[f] = default
                elif isinstance(default, np.ndarray):
                    d[f] = np.array(default)
                elif default is None:
                    d[f] = np.empty((0, 0))
                else:
                    d[f] = scalar_arr(default)
            for key, value in pairs(a, name):
                match = next(
                    (f for f in fields
                     if f.lower() == key.lower()), None)
                if match is None:
                    err(name, f"ویژگی '{key}' مستند نیست؛ "
                        f"ویژگی‌ها: {', '.join(fields)}")
                d[match] = validate(name, match,
                                    kinds[match], value)
            if extra:
                extra(it, d, a)
            d["NumPorts"] = scalar_arr(2)
            d["Terminals"] = terminals(2)
            return make(name, d)
        return fn

    def gain_spec(name_default):
        return [("Name", name_default, "name"),
                ("Gain", 0.0, "finite"),
                ("NF", 0.0, "nonneg"),
                ("OIP2", math.inf, "finite_or_inf"),
                ("OIP3", math.inf, "finite_or_inf"),
                ("Zin", 50.0, "complex_pos"),
                ("Zout", 50.0, "complex_pos")]

    # OIP2/OIP3 accept Inf (documented default) but not NaN
    _validate0 = validate

    def validate(name, field, kind, v):  # noqa: F811
        if kind == "name_or_empty":
            t = text_of(v)
            if t is None:
                err(name, f"{field} رشته باشد")
            return t
        if kind == "finite_or_inf":
            x = real_scalar(v, name, field)
            if math.isnan(x):
                err(name, f"{field} NaN نباشد")
            return scalar_arr(x)
        return _validate0(name, field, kind, v)

    # ---------- two-port analytic core (D2) ----------
    def field_num(d, field, name):
        return real_scalar(d[field], name, field)

    def abcd_series_z(z):
        return np.array([[1, z], [0, 1]], dtype=complex)

    def abcd_shunt_y(y):
        return np.array([[1, 0], [y, 1]], dtype=complex)

    def abcd_from_s(s, za, zb):
        """ABCD from S with port reference impedances za, zb
        (power waves, real references)."""
        s11, s12, s21, s22 = s[0, 0], s[0, 1], s[1, 0], s[1, 1]
        if s21 == 0:
            err("sparameters", "S21 صفر است؛ ABCD ساخته نمی‌شود")
        a = ((1 + s11) * (1 - s22) + s12 * s21) / (2 * s21) \
            * math.sqrt(za / zb)
        b = math.sqrt(za * zb) * ((1 + s11) * (1 + s22)
                                  - s12 * s21) / (2 * s21)
        c = ((1 - s11) * (1 - s22) - s12 * s21) \
            / (2 * s21 * math.sqrt(za * zb))
        dd = ((1 - s11) * (1 + s22) + s12 * s21) / (2 * s21) \
            * math.sqrt(zb / za)
        return np.array([[a, b], [c, dd]], dtype=complex)

    def s_from_abcd(m, z0):
        """S from ABCD; z0 scalar or [z1 z2] real references."""
        if np.isscalar(z0):
            za = zb = float(z0)
        else:
            za, zb = float(z0[0]), float(z0[1])
        a, b, c, d = m[0, 0], m[0, 1], m[1, 0], m[1, 1]
        den = a * zb + b + c * za * zb + d * za
        if den == 0:
            err("sparameters", "شبکه در این فرکانس تکین است")
        s11 = (a * zb + b - c * za * zb - d * za) / den
        s21 = 2 * math.sqrt(za * zb) / den
        s12 = 2 * (a * d - b * c) * math.sqrt(za * zb) / den
        s22 = (-a * zb + b - c * za * zb + d * za) / den
        return np.array([[s11, s12], [s21, s22]], dtype=complex)

    def s_from_z(zmat, z0):
        n = zmat.shape[0]
        if np.isscalar(z0):
            dvec = np.full(n, float(z0))
        else:
            dvec = np.asarray(z0, dtype=float).ravel()
            if len(dvec) != n:
                err("sparameters", "Z0 برداری به‌طول شمار پورت‌ها "
                    "باشد")
        dm = np.diag(dvec)
        try:
            s = np.linalg.solve((zmat + dm).T, (zmat - dm).T).T
        except np.linalg.LinAlgError:
            err("sparameters", "ماتریس Z در این فرکانس تکین است")
        root = np.sqrt(dvec)
        return s * np.outer(1 / root, root)

    def ladder_abcd(topology, inductances, capacitances, f):
        """ABCD of an LC ladder from its documented topology
        and L/C vectors.  Arm sequence alternates series and
        shunt branches; bandpass branches are series-LC in a
        series arm and parallel-LC in a shunt arm, bandstop
        the dual."""
        w = 2 * math.pi * f
        topo = topology.lower()
        resp = next((r for r in ("lowpass", "highpass",
                                 "bandpass", "bandstop")
                     if topo.startswith(r)), None)
        if resp is None or not (topo.endswith("tee")
                                or topo.endswith("pi")):
            err("lcladder", f"توپولوژی '{topology}' مستند نیست")
        series_first = topo.endswith("tee")
        ls = list(np.asarray(inductances, dtype=float).ravel())
        cs = list(np.asarray(capacitances, dtype=float).ravel())
        if resp in ("bandpass", "bandstop"):
            if len(ls) != len(cs) or not ls:
                err("lcladder", "در باندگذر/باندنگذر شمار "
                    "Inductances و Capacitances برابر باشد")
            branches = list(zip(ls, cs))
        else:
            branches = []
            li = ci = 0
            series = series_first
            while li < len(ls) or ci < len(cs):
                if resp == "lowpass":
                    want_l = series
                else:
                    want_l = not series
                if want_l:
                    if li >= len(ls):
                        err("lcladder", "شمار Inductances با "
                            "توپولوژی نمی‌خواند")
                    branches.append((ls[li], None))
                    li += 1
                else:
                    if ci >= len(cs):
                        err("lcladder", "شمار Capacitances با "
                            "توپولوژی نمی‌خواند")
                    branches.append((None, cs[ci]))
                    ci += 1
                series = not series
            if not branches:
                err("lcladder", "نردبان خالی است")
        m = np.eye(2, dtype=complex)
        series = series_first
        for lv, cv in branches:
            if resp == "lowpass":
                z = 1j * w * lv if lv is not None else None
                y = 1j * w * cv if cv is not None else None
            elif resp == "highpass":
                z = 1 / (1j * w * cv) if cv is not None else None
                y = 1 / (1j * w * lv) if lv is not None else None
            elif resp == "bandpass":
                if series:
                    z = 1j * w * lv + 1 / (1j * w * cv) \
                        if w else complex(math.inf)
                    y = None
                else:
                    y = 1 / (1j * w * lv) + 1j * w * cv \
                        if w else complex(math.inf)
                    z = None
            else:  # bandstop
                if series:
                    # parallel LC in series arm
                    den = 1 - w * w * lv * cv
                    z = 1j * w * lv / den if den else \
                        complex(math.inf)
                    y = None
                else:
                    den = 1j * w * lv + 1 / (1j * w * cv) \
                        if w else complex(math.inf)
                    y = 1 / den if den else complex(math.inf)
                    z = None
            if series:
                if z is None:
                    err("lcladder", "شاخهٔ سری ناقص است")
                arm = abcd_series_z(z) if np.isfinite(z) else \
                    np.array([[1, 1e30], [0, 1]], dtype=complex)
            else:
                if y is None:
                    err("lcladder", "شاخهٔ موازی ناقص است")
                arm = abcd_shunt_y(y) if np.isfinite(y) else \
                    np.array([[1, 0], [1e30, 1]], dtype=complex)
            m = m @ arm
            series = not series
        return m

    # ---------- filter synthesis (rffilter) ----------
    def prototype_g(filter_type, n, ripple_db):
        if filter_type == "Butterworth":
            return [2 * math.sin((2 * k - 1) * math.pi
                                 / (2 * n))
                    for k in range(1, n + 1)]
        if filter_type == "Chebyshev":
            beta = math.log(1 / math.tanh(ripple_db / 17.37))
            gamma = math.sinh(beta / (2 * n))
            g = []
            ak_prev = bk_prev = None
            for k in range(1, n + 1):
                ak = math.sin((2 * k - 1) * math.pi / (2 * n))
                bk = gamma ** 2 + math.sin(k * math.pi / n) ** 2
                if k == 1:
                    g.append(2 * ak / gamma)
                else:
                    g.append(4 * ak_prev * ak
                             / (bk_prev * g[-1]))
                ak_prev, bk_prev = ak, bk
            return g
        err("rffilter", f"FilterType '{filter_type}' برای "
            "سنتز LC پشتیبانی نمی‌شود")

    def filter_order_needed(filter_type, omega_s, ap, as_):
        if omega_s <= 1:
            err("rffilter", "فرکانس باندنگذر درون باندگذر است")
        if filter_type == "Butterworth":
            n = math.log10((10 ** (as_ / 10) - 1)
                           / (10 ** (ap / 10) - 1)) \
                / (2 * math.log10(omega_s))
        elif filter_type == "Chebyshev":
            n = math.acosh(math.sqrt((10 ** (as_ / 10) - 1)
                                     / (10 ** (ap / 10) - 1))) \
                / math.acosh(omega_s)
        else:
            err("rffilter", "مرتبهٔ خودکار فقط برای "
                "Butterworth و Chebyshev است")
        return max(1, math.ceil(n - 1e-12))

    def filter_design(d):
        """Return (topology, inductances, capacitances, order)
        for an rffilter dict.  Prototype g values scaled by
        eps^(1/n) for Butterworth so the passband attenuation
        Ap holds at the passband edge (anchor: the documented
        bandpass lcladder values)."""
        ftype = d["FilterType"]
        resp = d["ResponseType"]
        impl = d["Implementation"]
        if impl == "Transfer function":
            err("rffilter", "پیاده‌سازی 'Transfer function' "
                "در این گام ساخته نشده است")
        if ftype == "InverseChebyshev":
            err("rffilter", "InverseChebyshev فقط با "
                "'Transfer function' مستند است و آن ساخته "
                "نشده است")
        ap = field_num(d, "PassbandAttenuation", "rffilter")
        as_ = field_num(d, "StopbandAttenuation", "rffilter")
        zin = complex(np.asarray(d["Zin"]).ravel()[0]).real
        zout = complex(np.asarray(d["Zout"]).ravel()[0]).real
        fp = np.asarray(d["PassbandFrequency"],
                        dtype=float).ravel()
        fs = np.asarray(d["StopbandFrequency"],
                        dtype=float).ravel()
        use_order = field_num(d, "UseFilterOrder", "rffilter")
        if resp in ("Lowpass", "Highpass"):
            if len(fp) != 1:
                err("rffilter", "PassbandFrequency برای "
                    "پایین‌گذر/بالاگذر اسکالر باشد")
            omega_s = (fs[0] / fp[0] if resp == "Lowpass"
                       else fp[0] / fs[0]) if len(fs) else 2.0
        else:
            if len(fp) != 2:
                err("rffilter", "PassbandFrequency برای "
                    "باندگذر/باندنگذر دو عضوی باشد")
            f0 = math.sqrt(fp[0] * fp[1])
            fbw = (fp[1] - fp[0]) / f0
            def omega(fr):
                return abs((fr / f0 - f0 / fr) / fbw)
            if resp == "Bandpass":
                omega_s = min(omega(fs[0]), omega(fs[1])) \
                    if len(fs) == 2 else 2.0
            else:
                # bandstop: stopband inside passband edges;
                # prototype stopband ratio from stop edges
                if len(fs) == 2:
                    f0s = math.sqrt(fs[0] * fs[1])
                    fbws = (fs[1] - fs[0]) / f0s
                    omega_s = fbw / fbws if fbws else 2.0
                else:
                    omega_s = 2.0
        if use_order:
            n = int(field_num(d, "FilterOrder", "rffilter"))
            if n < 1:
                err("rffilter", "FilterOrder مثبت باشد")
        else:
            n = filter_order_needed(ftype, omega_s, ap, as_)
        g = prototype_g(ftype, n, ap)
        if ftype == "Butterworth":
            eps = math.sqrt(10 ** (ap / 10) - 1)
            if eps > 0:
                g = [gv * eps ** (1.0 / n) for gv in g]
        tee = impl == "LC Tee"
        # branch list in signal order; each branch is
        # (series?, L, C) with None for absent element
        branches = []
        if resp in ("Lowpass", "Highpass"):
            wc = 2 * math.pi * fp[0]
            r = math.sqrt(zin * zout)
            for k, gv in enumerate(g, 1):
                series = (k % 2 == 1) == tee
                if resp == "Lowpass":
                    if series:
                        branches.append(
                            (True, gv * r / wc, None))
                    else:
                        branches.append(
                            (False, None, gv / (r * wc)))
                else:
                    if series:
                        branches.append(
                            (True, None, 1 / (gv * r * wc)))
                    else:
                        branches.append(
                            (False, r / (gv * wc), None))
        else:
            f0 = math.sqrt(fp[0] * fp[1])
            w0 = 2 * math.pi * f0
            fbw = (fp[1] - fp[0]) / f0
            r = math.sqrt(zin * zout)
            for k, gv in enumerate(g, 1):
                series = (k % 2 == 1) == tee
                if resp == "Bandpass":
                    if series:
                        branches.append(
                            (True, gv * r / (fbw * w0),
                             fbw / (gv * r * w0)))
                    else:
                        branches.append(
                            (False, fbw * r / (gv * w0),
                             gv / (fbw * r * w0)))
                else:
                    if series:
                        branches.append(
                            (True, fbw * r / (gv * w0),
                             gv / (fbw * r * w0)))
                    else:
                        branches.append(
                            (False, gv * r / (fbw * w0),
                             fbw / (gv * r * w0)))
        inductances = [lv for _s, lv, _c in branches
                       if lv is not None]
        capacitances = [cv for _s, _l, cv in branches
                        if cv is not None]
        topo = resp.lower() + ("tee" if tee else "pi")
        return topo, inductances, capacitances, n, branches

    def branches_abcd(branches, resp, f):
        w = 2 * math.pi * f
        m = np.eye(2, dtype=complex)
        for series, lv, cv in branches:
            if resp == "Lowpass":
                arm = abcd_series_z(1j * w * lv) if series \
                    else abcd_shunt_y(1j * w * cv)
            elif resp == "Highpass":
                arm = abcd_series_z(1 / (1j * w * cv)) \
                    if series and w else \
                    abcd_shunt_y(1 / (1j * w * lv)) if w else \
                    abcd_series_z(1e30)
            elif resp == "Bandpass":
                if series:
                    z = 1j * w * lv + 1 / (1j * w * cv) \
                        if w else 1e30
                    arm = abcd_series_z(z)
                else:
                    y = 1 / (1j * w * lv) + 1j * w * cv \
                        if w else 1e30
                    arm = abcd_shunt_y(y)
            else:  # Bandstop
                if series:
                    den = 1 - w * w * lv * cv
                    z = 1j * w * lv / den if den else 1e30
                    arm = abcd_series_z(z)
                else:
                    den = 1j * w * lv + 1 / (1j * w * cv) \
                        if w else 1e30
                    arm = abcd_shunt_y(1 / den if den else 1e30)
            m = m @ arm
        return m

    # ---------- transmission lines ----------
    MU0 = 4e-7 * math.pi
    EPS0 = 8.8541878128e-12
    C_LIGHT = 299792458.0

    def txline_abcd(z0_line, gamma, length, stub, termination,
                    name):
        if stub == "NotAStub":
            gl = gamma * length
            return np.array(
                [[np.cosh(gl), z0_line * np.sinh(gl)],
                 [np.sinh(gl) / z0_line, np.cosh(gl)]],
                dtype=complex)
        # stub: input impedance of terminated line
        gl = gamma * length
        if termination == "Open":
            zin = z0_line / np.tanh(gl)
        elif termination == "Short":
            zin = z0_line * np.tanh(gl)
        else:
            err(name, "برای استاب Termination 'Open' یا "
                "'Short' باشد")
        if stub == "Shunt":
            return abcd_shunt_y(1 / zin)
        if stub == "Series":
            return abcd_series_z(zin)
        err(name, f"StubMode '{stub}' مستند نیست")

    def coax_params(d, f):
        a = field_num(d, "InnerRadius", "txlineCoaxial")
        b = field_num(d, "OuterRadius", "txlineCoaxial")
        if not 0 < a < b:
            err("txlineCoaxial", "InnerRadius کوچک‌تر از "
                "OuterRadius باشد")
        mur = field_num(d, "MuR", "txlineCoaxial")
        er = field_num(d, "EpsilonR", "txlineCoaxial")
        tand = field_num(d, "LossTangent", "txlineCoaxial")
        sigma = field_num(d, "SigmaCond", "txlineCoaxial")
        w = 2 * math.pi * f
        log_ba = math.log(b / a)
        lp = MU0 * mur / (2 * math.pi) * log_ba
        cp = 2 * math.pi * EPS0 * er / log_ba
        gp = w * cp * tand
        if math.isinf(sigma) or f == 0:
            rp = 0.0
        else:
            rs = math.sqrt(math.pi * f * MU0 * mur / sigma)
            rp = rs / (2 * math.pi) * (1 / a + 1 / b)
        z0_line = np.sqrt((rp + 1j * w * lp) / (gp + 1j * w * cp)) \
            if f else math.sqrt(lp / cp)
        gamma = np.sqrt((rp + 1j * w * lp) * (gp + 1j * w * cp))
        return z0_line, gamma

    def microstrip_params(d, f):
        """Hammerstad static model (labelled approximation;
        MathWorks' exact dispersion model is not documented).
        Conductor loss by the standard surface-resistance
        estimate, dielectric loss by the standard filling-
        factor formula."""
        if d["Type"] != "Standard":
            err("txlineMicrostrip", "فقط Type 'Standard' مدل "
                "شده است؛ Embedded و Inverted و Suspended "
                "خطای صریح می‌گیرند")
        wdt = field_num(d, "Width", "txlineMicrostrip")
        h = field_num(d, "Height", "txlineMicrostrip")
        er = field_num(d, "EpsilonR", "txlineMicrostrip")
        tand = field_num(d, "LossTangent", "txlineMicrostrip")
        sigma = field_num(d, "SigmaCond", "txlineMicrostrip")
        thick = field_num(d, "Thickness", "txlineMicrostrip")
        u = wdt / h
        # thickness correction (Hammerstad)
        if thick > 0:
            du = thick / (math.pi * h) * (
                1 + math.log(4 * math.pi * wdt / thick)) \
                if wdt > h / (2 * math.pi) else \
                thick / (math.pi * h) * (
                    1 + math.log(2 * h / thick))
            u = u + du
        eps_eff = (er + 1) / 2 + (er - 1) / 2 * (
            (1 + 12 / u) ** -0.5
            + (0.04 * (1 - u) ** 2 if u < 1 else 0))
        if u <= 1:
            z0_line = 60 / math.sqrt(eps_eff) * math.log(
                8 / u + u / 4)
        else:
            z0_line = 120 * math.pi / (math.sqrt(eps_eff) * (
                u + 1.393 + 0.667 * math.log(u + 1.444)))
        w = 2 * math.pi * f
        beta = w / C_LIGHT * math.sqrt(eps_eff)
        alpha_d = 0.0
        if tand and er > 1:
            alpha_d = (w / C_LIGHT) * er * (eps_eff - 1) \
                * tand / (2 * math.sqrt(eps_eff) * (er - 1))
        alpha_c = 0.0
        if not math.isinf(sigma) and f:
            rs = math.sqrt(math.pi * f * MU0 / sigma)
            alpha_c = rs / (z0_line * wdt)
        gamma = (alpha_c + alpha_d) + 1j * beta
        return complex(z0_line), gamma

    # ---------- element ABCD / S ----------
    def element_abcd(obj, f):
        """ABCD of a 2-port element at frequency f, or None
        if the object is not a 2-port element here."""
        oc = object_class(obj)
        if oc is None:
            return None
        d = obj.data[0][0]
        w = 2 * math.pi * f
        if oc == "seriesRLC":
            r = field_num(d, "R", oc)
            lv = field_num(d, "L", oc)
            cv = field_num(d, "C", oc)
            z = r + 1j * w * lv
            if cv > 0:
                z = z + (1 / (1j * w * cv) if w else 1e30)
            return abcd_series_z(z)
        if oc == "shuntRLC":
            r = field_num(d, "R", oc)
            lv = field_num(d, "L", oc)
            cv = field_num(d, "C", oc)
            y = 0j
            if math.isfinite(r):
                if r == 0:
                    return abcd_shunt_y(1e30)
                y += 1 / r
            if math.isfinite(lv):
                y += 1 / (1j * w * lv) if w and lv else 1e30
            y += 1j * w * cv
            return abcd_shunt_y(y)
        if oc == "attenuator":
            att = field_num(d, "Attenuation", oc)
            zin = field_num(d, "Zin", oc)
            zout = field_num(d, "Zout", oc)
            k = 10 ** (-att / 20)
            s = np.array([[0, k], [k, 0]], dtype=complex)
            return abcd_from_s(s, zin, zout)
        if oc == "phaseshift":
            phi = math.radians(field_num(d, "Phaseshift", oc))
            return np.array(
                [[math.cos(phi), 1j * 50 * math.sin(phi)],
                 [1j * math.sin(phi) / 50, math.cos(phi)]],
                dtype=complex)
        if oc == "mutualInductor":
            l1 = field_num(d, "Inductance1", oc)
            l2 = field_num(d, "Inductance2", oc)
            k = field_num(d, "CouplingCoefficient", oc)
            if k == 0:
                return None  # handled via Z matrix
            m_ind = k * math.sqrt(l1 * l2)
            z11, z22, z12 = 1j * w * l1, 1j * w * l2, \
                1j * w * m_ind
            return np.array(
                [[z11 / z12, (z11 * z22 - z12 ** 2) / z12],
                 [1 / z12, z22 / z12]], dtype=complex)
        if oc in ("amplifier", "modulator", "rfelement"):
            if oc == "amplifier" and field_num(
                    d, "UseNetworkData", oc):
                nd = d["NetworkData"]
                if isinstance(nd, StructArray) and nd.size:
                    return abcd_from_s(
                        nport_s(nd, f), 50.0, 50.0)
                err(oc, "UseNetworkData بدون NetworkData است")
            gain = field_num(d, "Gain", oc)
            zin = complex(np.asarray(d["Zin"]).ravel()[0])
            zout = complex(np.asarray(d["Zout"]).ravel()[0])
            if zin.imag or zout.imag:
                err(oc, "Zin و Zout مختلط در تحلیل ABCD "
                    "ساخته نشده‌اند")
            s21 = 10 ** (gain / 20)
            s = np.array([[0, 0], [s21, 0]], dtype=complex)
            return abcd_from_s(s, zin.real, zout.real)
        if oc == "lcladder":
            return ladder_abcd(
                d["Topology"],
                np.asarray(d["Inductances"], dtype=float),
                np.asarray(d["Capacitances"], dtype=float), f)
        if oc == "rffilter":
            _topo, _ls, _cs, _n, branches = filter_design(d)
            return branches_abcd(branches, d["ResponseType"], f)
        if oc == "nport":
            return abcd_from_s(nport_s(d["NetworkData"], f),
                               50.0, 50.0) \
                if int(field_num(d, "NumPorts", oc)) == 2 \
                else None
        if oc == "txlineCoaxial":
            z0_line, gamma = coax_params(d, f)
            return txline_abcd(
                z0_line, gamma,
                field_num(d, "LineLength", oc),
                d["StubMode"], d["Termination"], oc)
        if oc == "txlineMicrostrip":
            z0_line, gamma = microstrip_params(d, f)
            return txline_abcd(
                z0_line, gamma,
                field_num(d, "LineLength", oc),
                d["StubMode"], d["Termination"], oc)
        return None

    def nport_s(nd, f):
        """S matrix of a network-parameter object at f, by
        linear interpolation of the stored data (exact at
        stored frequencies; outside the stored range is an
        explicit error, extrapolation is not documented)."""
        if not isinstance(nd, StructArray) or nd.size != 1 \
                or "Parameters" not in nd.fields:
            err("nport", "NetworkData شیء پارامتر شبکه باشد")
        d = nd.data[0][0]
        kind = text_of(d["Type"]) if "Type" in d else None
        params = np.asarray(d["Parameters"], dtype=complex)
        if params.ndim == 2:
            params = params[:, :, None]
        freqs = np.asarray(d["Frequencies"],
                           dtype=float).ravel()
        if kind != "sparameters":
            # convert through the original constructor
            sobj = ORIG["sparameters"](None, [nd])
            return nport_s(sobj, f)
        if f < freqs[0] or f > freqs[-1]:
            if len(freqs) == 1 and f == freqs[0]:
                return params[:, :, 0]
            err("nport", f"فرکانس {f} بیرون بازهٔ دادهٔ "
                f"[{freqs[0]} {freqs[-1]}] است؛ برون‌یابی "
                "مستند نیست")
        if len(freqs) == 1:
            return params[:, :, 0]
        j = int(np.searchsorted(freqs, f))
        if j < len(freqs) and freqs[j] == f:
            return params[:, :, j]
        f1, f2 = freqs[j - 1], freqs[j]
        t = (f - f1) / (f2 - f1)
        return params[:, :, j - 1] * (1 - t) + params[:, :, j] * t

    def element_s(obj, f, z0):
        """S matrix of an RF object at frequency f."""
        oc = object_class(obj)
        d = obj.data[0][0] if isinstance(obj, StructArray) \
            and obj.size else {}
        if oc == "rfantenna":
            z = np.asarray(d["Z"], dtype=float).ravel()
            zeff = math.sqrt(z[0] * z[1]) if len(z) == 2 \
                else z[0]
            zref = float(z0) if np.isscalar(z0) else z0[0]
            return np.array([[(zeff - zref) / (zeff + zref)]],
                            dtype=complex)
        if oc == "nport":
            s = nport_s(d["NetworkData"], f)
            nd = d["NetworkData"].data[0][0]
            zref = field_num(nd, "Impedance", "nport") \
                if "Impedance" in nd else 50.0
            if np.isscalar(z0) and float(z0) == zref:
                return s
            # renormalize via Z
            n = s.shape[0]
            eye = np.eye(n)
            try:
                zmat = zref * np.linalg.solve(
                    (eye - s).T, (eye + s).T).T
            except np.linalg.LinAlgError:
                err("nport", "بازبهنجارسازی امپدانس تکین است")
            return s_from_z(zmat, z0)
        if oc == "circuit":
            return circuit_s(obj, f, z0)
        if oc == "mutualInductor" and field_num(
                d, "CouplingCoefficient", oc) == 0:
            w = 2 * math.pi * f
            zmat = np.diag([1j * w * field_num(
                d, "Inductance1", oc),
                1j * w * field_num(d, "Inductance2", oc)])
            return s_from_z(zmat, z0)
        m = element_abcd(obj, f)
        if m is None:
            err("sparameters", f"برای '{oc}' تحلیل "
                "S-پارامتر ساخته نشده است")
        return s_from_abcd(m, z0)

    # ---------- circuit (nodal MNA) ----------
    def circuit_elements(circ):
        d = circ.data[0][0]
        els = d["Elements"]
        if isinstance(els, CellArray):
            return [e for row in els.data for e in row]
        return []

    def element_name(el):
        d = el.data[0][0]
        return d.get("Name", object_class(el) or "element")

    def unique_name(names, wanted):
        if wanted not in names:
            return wanted
        k = 1
        while f"{wanted}_{k}" in names:
            k += 1
        return f"{wanted}_{k}"

    def new_circuit(name):
        d = {"ElementNames": cell_row([]),
             "Elements": cell_row([]),
             "Nodes": np.empty((0, 0)),
             "Name": name,
             "NumPorts": scalar_arr(0),
             "Terminals": cell_row([]),
             "PortNodes": np.empty((0, 0))}
        return make("circuit", d)

    def circuit_add(circ, nodes, el):
        """Mutate circ in place (handle semantics for the
        variable passed in) and return the stored element."""
        oc = object_class(el)
        if oc is None or oc == "rfbudget":
            err("add", "عنصر مدار RF می‌خواهد")
        d = circ.data[0][0]
        els = circuit_elements(circ)
        names = [element_name(e) for e in els]
        stored = copy.deepcopy(el)
        sd = stored.data[0][0]
        sd["Name"] = unique_name(names, element_name(el))
        # terminal node mapping
        if oc in ("capacitor", "inductor", "resistor"):
            if len(nodes) != 2:
                err("add", "عنصر پایه دو گره می‌خواهد")
            term_nodes = list(nodes)
        else:
            nports = int(field_num(sd, "NumPorts", oc)) \
                if "NumPorts" in sd else 2
            if len(nodes) == nports:
                term_nodes = list(nodes) + [0] * nports
            elif len(nodes) == 2 * nports:
                term_nodes = list(nodes)
            else:
                err("add", f"عنصر {oc} {nports} یا "
                    f"{2 * nports} گره می‌خواهد، "
                    f"{len(nodes)} آمد")
        if "ParentNodes" not in stored.fields:
            stored.fields = list(stored.fields) + \
                ["ParentNodes", "ParentPath"]
        sd["ParentNodes"] = np.array(
            [term_nodes], dtype=float)
        sd["ParentPath"] = d["Name"]
        els.append(stored)
        d["Elements"] = cell_row(els)
        d["ElementNames"] = cell_row(
            [element_name(e) for e in els])
        all_nodes = sorted({int(n) for e in els
                            for n in np.asarray(
                                e.data[0][0]["ParentNodes"],
                                dtype=float).ravel()})
        d["Nodes"] = np.array([all_nodes], dtype=float) \
            if all_nodes else np.empty((0, 0))
        return stored

    def circuit_s(circ, f, z0):
        d = circ.data[0][0]
        port_nodes = np.asarray(d["PortNodes"], dtype=float)
        if port_nodes.size == 0:
            err("sparameters", "پورت‌های مدار با setports "
                "تعریف نشده‌اند")
        ports = [(int(r[0]), int(r[1])) for r in port_nodes]
        els = circuit_elements(circ)
        nodes = sorted({int(n) for e in els for n in np.asarray(
            e.data[0][0]["ParentNodes"], dtype=float).ravel()}
            | {n for pair in ports for n in pair})
        nodes = [n for n in nodes if n != 0]
        idx = {n: i for i, n in enumerate(nodes)}
        # MNA unknowns: node voltages, then branch currents
        stamps = []  # (kind, data) per element
        n_branch = 0
        for e in els:
            oc = object_class(e)
            ed = e.data[0][0]
            tn = [int(n) for n in np.asarray(
                ed["ParentNodes"], dtype=float).ravel()]
            if oc in ("capacitor", "inductor", "resistor"):
                stamps.append(("primitive", oc, ed, tn, None))
                if primitive_is_short(oc, ed, f):
                    n_branch += 1
            elif oc == "nport" and int(field_num(
                    ed, "NumPorts", oc)) != 2:
                stamps.append(("nport", oc, ed, tn, None))
            elif oc == "circuit":
                stamps.append(("subcircuit", oc, ed, tn, e))
            elif oc == "rfantenna":
                stamps.append(("rfantenna", oc, ed, tn, None))
            else:
                m = element_abcd(e, f)
                if m is None:
                    err("sparameters", f"عنصر '{oc}' در مدار "
                        "مدل نشده است")
                if m[0, 1] != 0:
                    stamps.append(("ystamp", oc, ed, tn, m))
                else:
                    stamps.append(("abcd", oc, ed, tn, m))
                    n_branch += 2
        size = len(nodes) + n_branch
        if size == 0:
            err("sparameters", "مدار خالی است")
        amat = np.zeros((size, size), dtype=complex)
        branch = len(nodes)

        def stamp_y(a, b, y):
            # admittance y between nodes a and b (0 = ground)
            for (r, c, sgn) in ((a, a, 1), (b, b, 1),
                                (a, b, -1), (b, a, -1)):
                if r and c:
                    amat[idx[r], idx[c]] += sgn * y

        w = 2 * math.pi * f
        for kind, oc, ed, tn, extra in stamps:
            if kind == "primitive":
                y = primitive_y(oc, ed, f)
                if y is None:  # short circuit: branch current
                    a, b = tn
                    if a:
                        amat[idx[a], branch] += 1
                        amat[branch, idx[a]] += 1
                    if b:
                        amat[idx[b], branch] -= 1
                        amat[branch, idx[b]] -= 1
                    branch += 1
                elif y != 0:
                    stamp_y(tn[0], tn[1], y)
            elif kind == "rfantenna":
                z = np.asarray(ed["Z"], dtype=float).ravel()
                zeff = math.sqrt(z[0] * z[1]) if len(z) == 2 \
                    else z[0]
                stamp_y(tn[0], tn[1], 1 / zeff)
            elif kind == "nport":
                nd = ed["NetworkData"]
                smat = nport_s(nd, f)
                n = smat.shape[0]
                eye = np.eye(n)
                try:
                    ymat = np.linalg.solve(
                        (eye + smat).T, (eye - smat).T).T / 50.0
                except np.linalg.LinAlgError:
                    err("sparameters", "ماتریس Y عنصر nport "
                        "تکین است")
                pos = tn[:n]
                neg = tn[n:]
                for i in range(n):
                    for j in range(n):
                        # port i voltage v(pos_i)-v(neg_i)
                        for (r, rs) in ((pos[i], 1), (neg[i], -1)):
                            for (c, cs) in ((pos[j], 1),
                                            (neg[j], -1)):
                                if r and c:
                                    amat[idx[r], idx[c]] += \
                                        rs * cs * ymat[i, j]
            elif kind == "subcircuit":
                sub = extra
                nports = len(np.asarray(
                    sub.data[0][0]["PortNodes"], dtype=float))
                smat = circuit_s(sub, f, 50.0)
                eye = np.eye(nports)
                try:
                    ymat = np.linalg.solve(
                        (eye + smat).T, (eye - smat).T).T / 50.0
                except np.linalg.LinAlgError:
                    err("sparameters", "ماتریس Y زیرمدار تکین "
                        "است")
                pos, neg = tn[:nports], tn[nports:]
                for i in range(nports):
                    for j in range(nports):
                        for (r, rs) in ((pos[i], 1), (neg[i], -1)):
                            for (c, cs) in ((pos[j], 1),
                                            (neg[j], -1)):
                                if r and c:
                                    amat[idx[r], idx[c]] += \
                                        rs * cs * ymat[i, j]
            elif kind == "ystamp":
                # Y stamp (robust for unilateral devices whose
                # ABCD determinant is zero)
                m = extra
                a_, b_, c_, d_ = m[0, 0], m[0, 1], m[1, 0], m[1, 1]
                ymat = np.array(
                    [[d_ / b_, -(a_ * d_ - b_ * c_) / b_],
                     [-1 / b_, a_ / b_]], dtype=complex)
                p1, p2, n1, n2 = tn
                pos, neg = (p1, p2), (n1, n2)
                for i in range(2):
                    for j in range(2):
                        for (r, rs) in ((pos[i], 1), (neg[i], -1)):
                            for (c, cs) in ((pos[j], 1),
                                            (neg[j], -1)):
                                if r and c:
                                    amat[idx[r], idx[c]] += \
                                        rs * cs * ymat[i, j]
            else:  # abcd two-port, branch currents i1, i2
                m = extra
                a_, b_, c_, d_ = m[0, 0], m[0, 1], m[1, 0], m[1, 1]
                p1, p2, n1, n2 = tn
                b1, b2 = branch, branch + 1
                branch += 2
                # KCL: i1 leaves p1+ into element, i2 into p2+
                if p1:
                    amat[idx[p1], b1] += 1
                if n1:
                    amat[idx[n1], b1] -= 1
                if p2:
                    amat[idx[p2], b2] += 1
                if n2:
                    amat[idx[n2], b2] -= 1
                # V1 - A V2 + B i2 = 0
                if p1:
                    amat[b1, idx[p1]] += 1
                if n1:
                    amat[b1, idx[n1]] -= 1
                if p2:
                    amat[b1, idx[p2]] -= a_
                if n2:
                    amat[b1, idx[n2]] += a_
                amat[b1, b2] += b_
                # i1 + D i2 - C V2 = 0
                amat[b2, b1] += 1
                amat[b2, b2] += d_
                if p2:
                    amat[b2, idx[p2]] -= c_
                if n2:
                    amat[b2, idx[n2]] += c_
        # S by port-wave injection: terminate every port in
        # its reference impedance and drive port j with a
        # source Vs = 2*sqrt(z0j) behind z0j, so a_j = 1 and
        # b_i = V_i/sqrt(z0i) - delta_ij.  (A floating series
        # element has no Z matrix but a perfectly good S.)
        if np.isscalar(z0):
            zrefs = [float(z0)] * len(ports)
        else:
            zrefs = [float(z) for z in
                     np.asarray(z0, dtype=float).ravel()]
            if len(zrefs) != len(ports):
                err("sparameters", "Z0 برداری به‌طول شمار "
                    "پورت‌ها باشد")
        for (pp, nn), zref in zip(ports, zrefs):
            stamp_y(pp, nn, 1 / zref)
        smat = np.zeros((len(ports), len(ports)),
                        dtype=complex)
        for j, (pp, nn) in enumerate(ports):
            rhs = np.zeros(size, dtype=complex)
            drive = 2 / math.sqrt(zrefs[j])
            if pp:
                rhs[idx[pp]] += drive
            if nn:
                rhs[idx[nn]] -= drive
            try:
                sol = np.linalg.solve(amat, rhs)
            except np.linalg.LinAlgError:
                err("sparameters", "مدار تکین است؛ گره شناور "
                    "یا اتصال کوتاه بی‌مرجع دارد")
            for i, (pi, ni) in enumerate(ports):
                v = (sol[idx[pi]] if pi else 0) - \
                    (sol[idx[ni]] if ni else 0)
                smat[i, j] = v / math.sqrt(zrefs[i]) \
                    - (1 if i == j else 0)
        return smat

    def primitive_is_short(oc, ed, f):
        if oc == "resistor":
            return field_num(ed, "Resistance", oc) == 0
        if oc == "inductor":
            return field_num(ed, "Inductance", oc) == 0 or f == 0
        return False

    def primitive_y(oc, ed, f):
        """Admittance of a basic element; None = short."""
        w = 2 * math.pi * f
        if oc == "resistor":
            r = field_num(ed, "Resistance", oc)
            return None if r == 0 else 1 / r
        if oc == "capacitor":
            cv = field_num(ed, "Capacitance", oc)
            return 1j * w * cv
        lv = field_num(ed, "Inductance", oc)
        if lv == 0 or f == 0:
            return None
        return 1 / (1j * w * lv)

    # ---------- constructors (D3) ----------
    def amplifier_extra(it, d, a):
        fn = d["FileName"]
        if isinstance(fn, str) and fn:
            nd = ORIG["sparameters"](it, [fn])
            d["NetworkData"] = nd
            d["UseNetworkData"] = scalar_arr(1)
        elif isinstance(d["NetworkData"], StructArray) \
                and d["NetworkData"].size:
            d["UseNetworkData"] = scalar_arr(1)

    amplifier_fn = nv_object(
        "amplifier",
        [("Name", "Amplifier", "name"),
         ("UseNetworkData", 0.0, "bool"),
         ("Gain", 0.0, "finite"),
         ("NF", 0.0, "nonneg"),
         ("OIP2", math.inf, "finite_or_inf"),
         ("OIP3", math.inf, "finite_or_inf"),
         ("Zin", 50.0, "complex_pos"),
         ("Zout", 50.0, "complex_pos"),
         ("FileName", "", "name_or_empty"),
         ("NetworkData", None, "any"),
         ("NoiseData", None, "any")],
        extra=amplifier_extra)

    modulator_fn = nv_object(
        "modulator",
        [("Name", "Modulator", "name"),
         ("Gain", 0.0, "finite"),
         ("NF", 0.0, "nonneg"),
         ("OIP2", math.inf, "finite_or_inf"),
         ("OIP3", math.inf, "finite_or_inf"),
         ("LO", 1e9, "pos"),
         ("ConverterType", "Up", "enum:Up|Down"),
         ("ImageReject", 1.0, "bool"),
         ("ChannelSelect", 1.0, "bool"),
         ("Zin", 50.0, "complex_pos"),
         ("Zout", 50.0, "complex_pos")])

    rfelement_fn = nv_object("rfelement",
                             gain_spec("RFelement"))

    def nport_fn(it, a):
        name = "nport"
        obj_name = "Sparams"
        filename = ""
        nd = None
        noise = np.empty((0, 0))
        rest = list(a)
        if rest and text_of(rest[0]) is not None and not (
                len(rest) >= 2
                and text_of(rest[0]).strip().lower() in
                ("filename", "networkdata", "noisedata",
                 "name")):
            filename = text_of(rest[0]).strip()
            rest = rest[1:]
            nd = ORIG["sparameters"](it, [filename])
        elif rest and isinstance(rest[0], StructArray):
            nd = rest[0]
            rest = rest[1:]
        if rest and text_of(rest[0]) is not None and not (
                len(rest) >= 2
                and text_of(rest[0]).strip().lower() in
                ("filename", "networkdata", "noisedata",
                 "name")):
            obj_name = text_of(rest[0]).strip()
            rest = rest[1:]
        for key, value in pairs(rest, name):
            lk = key.lower()
            if lk == "filename":
                filename = text_of(value)
                if filename is None:
                    err(name, "FileName رشته باشد")
                nd = ORIG["sparameters"](it, [filename])
            elif lk == "networkdata":
                nd = value
            elif lk == "noisedata":
                noise = copy.deepcopy(value)
            elif lk == "name":
                obj_name = validate(name, "Name", "name", value)
            else:
                err(name, f"ویژگی '{key}' مستند نیست")
        if nd is None or not isinstance(nd, StructArray) \
                or "Parameters" not in nd.fields:
            err(name, "nport(filename) یا nport(netparamobj) "
                "می‌خواهد")
        nports = int(field_num(nd.data[0][0], "NumPorts", name))
        d = {"FileName": filename, "NetworkData": nd,
             "NoiseData": noise, "Name": obj_name,
             "NumPorts": scalar_arr(nports),
             "Terminals": terminals(nports)}
        return make("nport", d)

    def rffilter_fn(it, a):
        name = "rffilter"
        spec = [("FilterType", "Butterworth",
                 "enum:Butterworth|Chebyshev|InverseChebyshev"),
                ("ResponseType", "Lowpass",
                 "enum:Lowpass|Highpass|Bandpass|Bandstop"),
                ("Implementation", "LC Tee",
                 "enum:LC Tee|LC Pi|Transfer function"),
                ("FilterOrder", 3.0, "nonneg"),
                ("PassbandFrequency", None, "any"),
                ("StopbandFrequency", None, "any"),
                ("PassbandAttenuation", 10 * math.log10(2),
                 "finite"),
                ("StopbandAttenuation", 40.0, "finite"),
                ("Zin", 50.0, "complex_pos"),
                ("Zout", 50.0, "complex_pos"),
                ("Name", "Filter", "name")]
        fields = [f for f, _, _ in spec]
        kinds = {f: k for f, _, k in spec}
        d = {}
        for f, default, _k in spec:
            d[f] = default if isinstance(default, str) else \
                np.empty((0, 0)) if default is None else \
                scalar_arr(default)
        given = set()
        for key, value in pairs(a, name):
            match = next((f for f in fields
                          if f.lower() == key.lower()), None)
            if match is None:
                err(name, f"ویژگی '{key}' مستند نیست؛ "
                    f"ویژگی‌ها: {', '.join(fields)}")
            given.add(match)
            if match in ("PassbandFrequency",
                         "StopbandFrequency"):
                vec = num_vec(value, name, match)
                if not np.all(np.isfinite(vec)) \
                        or not np.all(vec > 0) \
                        or len(vec) > 2:
                    err(name, f"{match} اسکالر یا بردار دوتایی "
                        "مثبت باشد")
                d[match] = vec.reshape(1, -1)
            else:
                d[match] = validate(name, match,
                                    kinds[match], value)
        resp = d["ResponseType"]
        if "PassbandFrequency" not in given:
            d["PassbandFrequency"] = np.array(
                [[1e9]] if resp == "Lowpass" else
                [[2e9]] if resp == "Highpass" else
                [[2e9, 3e9]] if resp == "Bandpass" else
                [[1e9, 4e9]])
        if "StopbandFrequency" not in given:
            d["StopbandFrequency"] = np.array(
                [[2e9]] if resp == "Lowpass" else
                [[1e9]] if resp == "Highpass" else
                [[1.5e9, 3.5e9]] if resp == "Bandpass" else
                [[2.1e9, 2.9e9]])
        use_order = "FilterOrder" in given or \
            "StopbandFrequency" not in given
        d["UseFilterOrder"] = scalar_arr(1 if use_order else 0)
        topo, ls, cs, order, _branches = filter_design(d)
        d["FilterOrder"] = scalar_arr(order)
        design = {"FilterOrder": scalar_arr(order),
                  "Inductors": np.array([ls], dtype=float)
                  if ls else np.empty((0, 0)),
                  "Capacitors": np.array([cs], dtype=float)
                  if cs else np.empty((0, 0)),
                  "Topology": "lc" + topo,
                  "PassbandFrequency":
                      np.array(d["PassbandFrequency"],
                               dtype=float),
                  "PassbandAttenuation":
                      np.array(d["PassbandAttenuation"],
                               dtype=float)}
        d["DesignData"] = StructArray(list(design), [[design]])
        # documented display order puts DesignData and
        # UseFilterOrder before Name
        ordered = {}
        for f in ("FilterType", "ResponseType",
                  "Implementation", "FilterOrder",
                  "PassbandFrequency", "StopbandFrequency",
                  "PassbandAttenuation", "StopbandAttenuation",
                  "Zin", "Zout", "DesignData",
                  "UseFilterOrder", "Name"):
            ordered[f] = d[f]
        ordered["NumPorts"] = scalar_arr(2)
        ordered["Terminals"] = terminals(2)
        return make("rffilter", ordered)

    def lcladder_fn(it, a):
        name = "lcladder"
        obj_name = "lcfilt"
        rest = list(a)
        if rest and isinstance(rest[0], StructArray) \
                and object_class(rest[0]) == "rffilter":
            topo, ls, cs, _n, _b = filter_design(
                rest[0].data[0][0])
            rest = rest[1:]
        elif len(rest) >= 3 and text_of(rest[0]) is not None:
            topo = text_of(rest[0]).strip()
            ls = num_vec(rest[1], name, "Inductances")
            cs = num_vec(rest[2], name, "Capacitances")
            if not np.all(ls > 0) or not np.all(cs > 0):
                err(name, "Inductances و Capacitances مثبت "
                    "باشند")
            ls, cs = list(ls), list(cs)
            rest = rest[3:]
            # validate topology by building the ABCD once
            ladder_abcd(topo, ls, cs, 1e9)
        else:
            err(name, "lcladder(rffilter) یا "
                "lcladder(topology,L,C) می‌خواهد")
        if rest and text_of(rest[0]) is not None:
            obj_name = text_of(rest[0]).strip()
            rest = rest[1:]
        if rest:
            err(name, "آرگومان اضافی آمده است")
        d = {"Topology": topo,
             "Inductances": np.array([ls], dtype=float),
             "Capacitances": np.array([cs], dtype=float),
             "Name": obj_name, "NumPorts": scalar_arr(2),
             "Terminals": terminals(2)}
        return make("lcladder", d)

    def rfantenna_fn(it, a):
        name = "rfantenna"
        d = {"Name": "Antenna", "Type": "Transmitter",
             "Gain": scalar_arr(0), "Z": scalar_arr(50),
             "TxEIRP": scalar_arr(-30),
             "PathLoss": scalar_arr(0)}
        for key, value in pairs(a, name):
            lk = key.lower()
            if lk == "name":
                d["Name"] = validate(name, "Name", "name", value)
            elif lk == "type":
                d["Type"] = validate(
                    name, "Type",
                    "enum:Transmitter|Receiver|TransmitReceive",
                    value)
            elif lk in ("gain", "z"):
                vec = num_vec(value, name, key)
                if len(vec) > 2 or not np.all(
                        np.isfinite(vec)):
                    err(name, f"{key} اسکالر یا بردار دوتایی "
                        "باشد")
                if lk == "gain" and not np.all(vec >= 0):
                    err(name, "Gain نامنفی باشد")
                if lk == "z" and not np.all(vec > 0):
                    err(name, "Z مثبت باشد")
                d["Gain" if lk == "gain" else "Z"] = \
                    vec.reshape(1, -1)
            elif lk == "txeirp":
                d["TxEIRP"] = validate(name, "TxEIRP",
                                       "finite", value)
            elif lk == "pathloss":
                d["PathLoss"] = validate(name, "PathLoss",
                                         "nonneg", value)
            else:
                err(name, f"ویژگی '{key}' مستند نیست")
        if d["Type"] == "TransmitReceive":
            for f, default in (("Gain", 0.0), ("Z", 50.0)):
                vec = np.asarray(d[f], dtype=float).ravel()
                if len(vec) == 1:
                    d[f] = np.array([[vec[0], vec[0]]])
        d["NumPorts"] = scalar_arr(1)
        d["Terminals"] = terminals(1)
        return StructArray(list(d), [[d]])

    def txline_coaxial_fn(it, a):
        return nv_object(
            "txlineCoaxial",
            [("Name", "Coaxial", "name"),
             ("OuterRadius", 0.0026, "pos"),
             ("InnerRadius", 7.25e-4, "pos"),
             ("MuR", 1.0, "pos"),
             ("EpsilonR", 2.3, "pos"),
             ("LossTangent", 0.0, "nonneg"),
             ("SigmaCond", math.inf, "pos_inf"),
             ("LineLength", 0.01, "pos"),
             ("Termination", "NotApplicable",
              "enum:NotApplicable|Open|Short"),
             ("StubMode", "NotAStub",
              "enum:NotAStub|Series|Shunt")])(it, a)

    def txline_microstrip_fn(it, a):
        name = "txlineMicrostrip"
        spec = [("Name", "Microstrip", "name"),
                ("Type", "Standard",
                 "enum:Standard|Embedded|Inverted|Suspended"),
                ("Width", 6e-4, "pos"),
                ("Height", 6.35e-4, "pos"),
                ("DielectricThickness", None, "pos"),
                ("TotalHeight", None, "pos"),
                ("Thickness", 5e-6, "nonneg"),
                ("EpsilonR", 9.8, "pos"),
                ("LossTangent", 0.0, "nonneg"),
                ("SigmaCond", math.inf, "pos_inf"),
                ("LineLength", 0.01, "pos"),
                ("StubMode", "NotAStub",
                 "enum:NotAStub|Series|Shunt"),
                ("Termination", "NotApplicable",
                 "enum:NotApplicable|Open|Short")]
        fields = [f for f, _, _ in spec]
        kinds = {f: k for f, _, k in spec}
        d = {}
        for f, default, _k in spec:
            d[f] = default if isinstance(default, str) else \
                np.empty((0, 0)) if default is None else \
                scalar_arr(default)
        for key, value in pairs(a, name):
            match = next((f for f in fields
                          if f.lower() == key.lower()), None)
            if match is None:
                err(name, f"ویژگی '{key}' مستند نیست؛ "
                    f"ویژگی‌ها: {', '.join(fields)}")
            d[match] = validate(name, match, kinds[match],
                                value)
        height = field_num(d, "Height", name)
        if np.asarray(d["DielectricThickness"]).size == 0:
            d["DielectricThickness"] = scalar_arr(height)
        if np.asarray(d["TotalHeight"]).size == 0:
            d["TotalHeight"] = scalar_arr(height)
        d["NumPorts"] = scalar_arr(2)
        d["Terminals"] = terminals(2)
        return StructArray(list(d), [[d]])

    # ---------- circuit / add / setports / clone ----------
    def element_list(arg, name):
        if isinstance(arg, CellArray):
            return [e for row in arg.data for e in row]
        if isinstance(arg, StructArray) and arg.size:
            return [StructArray(arg.fields, [[c]])
                    for row in arg.data for c in row]
        err(name, "فهرست عناصر آرایه یا سلول باشد")

    def circuit_fn(it, a):
        name = "circuit"
        circ_name = "unnamed"
        elements = None
        rest = list(a)
        if rest and isinstance(rest[0], StructArray) \
                and object_class(rest[0]) == "rfbudget":
            elements = element_list(
                rest[0].data[0][0]["Elements"], name)
            rest = rest[1:]
        elif rest and isinstance(rest[0], (StructArray,
                                           CellArray)):
            elements = element_list(rest[0], name)
            rest = rest[1:]
        if rest and text_of(rest[0]) is not None:
            circ_name = text_of(rest[0]).strip()
            rest = rest[1:]
        if rest:
            err(name, "آرگومان اضافی آمده است")
        circ = new_circuit(circ_name)
        if elements is not None:
            # cascade: element i between node i and i+1
            node = 1
            for el in elements:
                oc = object_class(el)
                if oc in ("capacitor", "inductor", "resistor"):
                    circuit_add(circ, [node, node + 1], el)
                elif oc == "rfantenna":
                    circuit_add(circ, [node], el)
                    node -= 1
                else:
                    circuit_add(circ, [node, node + 1], el)
                node += 1
            d = circ.data[0][0]
            d["PortNodes"] = np.array(
                [[1, 0], [node, 0]], dtype=float)
            d["NumPorts"] = scalar_arr(2)
            d["Terminals"] = terminals(2)
        return circ

    def add_fn(it, a):
        if len(a) != 3:
            err("add", "add(circuit,nodes,element) می‌خواهد")
        circ, nodes, el = a
        if object_class(circ) != "circuit":
            err("add", "آرگومان نخست circuit باشد")
        node_vec = num_vec(nodes, "add", "nodes")
        if not np.all(node_vec == np.round(node_vec)) \
                or not np.all(node_vec >= 0):
            err("add", "گره‌ها عدد صحیح نامنفی باشند")
        return circuit_add(circ, [int(n) for n in node_vec],
                           el)

    def setports_fn(it, a):
        if len(a) < 2:
            err("setports", "setports(circuit,port1,...) "
                "می‌خواهد")
        circ = a[0]
        if object_class(circ) != "circuit":
            err("setports", "آرگومان نخست circuit باشد")
        if len(a) == 2:
            vec = num_vec(a[1], "setports", "ports")
            if not np.all(vec == np.round(vec)) \
                    or not np.all(vec >= 0):
                err("setports", "گره‌ها عدد صحیح نامنفی باشند")
            ports = [(int(n), 0) for n in vec]
        else:
            ports = []
            for arg in a[1:]:
                vec = num_vec(arg, "setports", "port")
                if len(vec) != 2:
                    err("setports", "هر پورت جفت گره [p n] "
                        "باشد")
                ports.append((int(vec[0]), int(vec[1])))
        d = circ.data[0][0]
        d["PortNodes"] = np.array(ports, dtype=float)
        d["NumPorts"] = scalar_arr(len(ports))
        d["Terminals"] = terminals(len(ports))
        return circ

    def clone_fn(it, a):
        if len(a) != 1 or object_class(a[0]) is None:
            err("clone", "clone(element) می‌خواهد")
        return copy.deepcopy(a[0])

    # ---------- rfbudget (Friis) ----------
    def element_gain_nf(el, freq):
        """(gain dB, NF dB, OIP3 dBm) of one element at the
        stage input frequency, for the Friis cascade."""
        oc = object_class(el)
        d = el.data[0][0]
        if oc in ("amplifier", "modulator", "rfelement"):
            if oc == "amplifier" and field_num(
                    d, "UseNetworkData", oc):
                s = nport_s(d["NetworkData"], freq)
                gain = 20 * math.log10(abs(s[1, 0])) \
                    if s[1, 0] else -math.inf
                nf = passive_nf(s)
                return gain, nf, field_num(d, "OIP3", oc)
            return (field_num(d, "Gain", oc),
                    field_num(d, "NF", oc),
                    field_num(d, "OIP3", oc))
        if oc == "attenuator":
            att = field_num(d, "Attenuation", oc)
            return -att, att, math.inf
        if oc == "phaseshift":
            return 0.0, 0.0, math.inf
        if oc in ("seriesRLC", "shuntRLC"):
            s = element_s(el, freq, 50.0)
            gain = 20 * math.log10(abs(s[1, 0])) \
                if s[1, 0] else -math.inf
            return gain, noisefigure_value(el, 50.0), math.inf
        if oc in ("lcladder", "rffilter", "nport",
                  "txlineCoaxial", "txlineMicrostrip",
                  "mutualInductor", "circuit"):
            s = element_s(el, freq, 50.0)
            if s.shape != (2, 2):
                err("rfbudget", f"عنصر '{oc}' دوپورتی نیست")
            gain = 20 * math.log10(abs(s[1, 0])) \
                if s[1, 0] else -math.inf
            return gain, passive_nf(s), math.inf
        err("rfbudget", f"عنصر '{oc}' در بودجه مدل نشده است")

    def passive_nf(s):
        """Noise figure of a passive two-port with matched
        source at uniform temperature: F = (1-|S11|^2)/|S21|^2
        (lossless network gives 0 dB, the documented anchor)."""
        if s[1, 0] == 0:
            return math.inf
        f_lin = (1 - abs(s[0, 0]) ** 2) / abs(s[1, 0]) ** 2
        return 10 * math.log10(max(f_lin, 1e-300))

    def rfbudget_compute(d):
        els = element_list(d["Elements"], "rfbudget") \
            if not (isinstance(d["Elements"], CellArray)
                    and not any(d["Elements"].data)) else []
        freq = d["InputFrequency"]
        power = d["AvailableInputPower"]
        bw = d["SignalBandwidth"]
        empty = np.empty((0, 0))
        for f in ("OutputFrequency", "OutputPower",
                  "TransducerGain", "NF", "IIP2", "OIP2",
                  "IIP3", "OIP3", "SNR", "EIRP", "Directivity"):
            d[f] = empty
        if not els or np.asarray(freq).size == 0:
            return
        if d["Solver"] != "Friis":
            err("rfbudget", "حل‌گر 'HarmonicBalance' در این "
                "گام ساخته نشده است؛ فقط 'Friis' مستندِ "
                "اجراشده است")
        f_in = float(np.asarray(freq).ravel()[0])
        p_in = float(np.asarray(power).ravel()[0])
        bw_hz = float(np.asarray(bw).ravel()[0])
        n = len(els)
        out_freq = np.zeros(n)
        tg = np.zeros(n)
        nf = np.zeros(n)
        iip3 = np.zeros(n)
        oip3 = np.zeros(n)
        eirp = np.full(n, np.nan)
        directivity = np.full(n, np.nan)
        gain_before = 0.0
        f_cum = 1.0
        inv_iip3 = 0.0  # 1/mW
        freq_now = f_in
        for i, el in enumerate(els):
            oc = object_class(el)
            ed = el.data[0][0]
            if oc == "rfantenna":
                gain_vec = np.asarray(ed["Gain"],
                                      dtype=float).ravel()
                if ed["Type"] == "Receiver":
                    # half-close: path loss and antenna gain
                    # as a passive stage (labelled)
                    g_stage = gain_vec[0] - field_num(
                        ed, "PathLoss", oc)
                    nf_stage = field_num(ed, "PathLoss", oc)
                    oip3_stage = math.inf
                else:
                    g_stage, nf_stage, oip3_stage = \
                        0.0, 0.0, math.inf
                    directivity[i] = gain_vec[0]
                    eirp[i] = p_in + gain_before + gain_vec[0]
            else:
                g_stage, nf_stage, oip3_stage = \
                    element_gain_nf(el, freq_now)
            f_stage = 10 ** (nf_stage / 10)
            f_cum = f_cum + (f_stage - 1) / 10 ** (
                gain_before / 10) if i else f_stage
            gain_before += g_stage
            tg[i] = gain_before
            nf[i] = 10 * math.log10(f_cum)
            iip3_stage = oip3_stage - g_stage
            if math.isfinite(iip3_stage):
                inv_iip3 += 10 ** ((tg[i] - g_stage) / 10) \
                    / 10 ** (iip3_stage / 10)
            iip3[i] = -10 * math.log10(inv_iip3) \
                if inv_iip3 else math.inf
            oip3[i] = iip3[i] + tg[i]
            if oc == "modulator":
                lo = field_num(ed, "LO", oc)
                freq_now = freq_now + lo \
                    if ed["ConverterType"] == "Up" \
                    else abs(freq_now - lo)
            out_freq[i] = freq_now
        out_power = p_in + tg
        ktb = 10 * math.log10(1.380649e-23 * 290 * bw_hz
                              * 1000)
        snr = p_in - ktb - nf
        d["OutputFrequency"] = out_freq.reshape(1, -1)
        d["OutputPower"] = out_power.reshape(1, -1)
        d["TransducerGain"] = tg.reshape(1, -1)
        d["NF"] = nf.reshape(1, -1)
        d["IIP2"] = empty
        d["OIP2"] = empty
        d["IIP3"] = iip3.reshape(1, -1)
        d["OIP3"] = oip3.reshape(1, -1)
        d["SNR"] = snr.reshape(1, -1)
        if np.all(np.isnan(eirp)):
            d["EIRP"] = empty
            d["Directivity"] = empty
        else:
            d["EIRP"] = np.where(np.isnan(eirp), 0, eirp) \
                .reshape(1, -1)
            d["Directivity"] = np.where(
                np.isnan(directivity), 0, directivity) \
                .reshape(1, -1)

    def rfbudget_fn(it, a):
        name = "rfbudget"
        d = {"Elements": cell_row([]),
             "InputFrequency": np.empty((0, 0)),
             "AvailableInputPower": np.empty((0, 0)),
             "SignalBandwidth": np.empty((0, 0)),
             "Solver": "Friis",
             "AutoUpdate": scalar_arr(1),
             "WaitBar": scalar_arr(1)}
        rest = list(a)
        if rest and isinstance(rest[0], (StructArray,
                                          CellArray)):
            els = element_list(rest[0], name)
            for el in els:
                if object_class(el) is None:
                    err(name, "Elements عناصر RF باشند")
            d["Elements"] = cell_row(els)
            rest = rest[1:]
            for field in ("InputFrequency",
                          "AvailableInputPower",
                          "SignalBandwidth"):
                if not rest:
                    err(name, "rfbudget(elements,freq,power,"
                        "bandwidth) می‌خواهد")
                d[field] = scalar_arr(real_scalar(
                    rest[0], name, field))
                rest = rest[1:]
            if rest:
                d["AutoUpdate"] = validate(
                    name, "AutoUpdate", "bool", rest[0])
                rest = rest[1:]
        for key, value in pairs(rest, name):
            lk = key.lower()
            if lk == "elements":
                els = element_list(value, name)
                d["Elements"] = cell_row(els)
            elif lk in ("inputfrequency",
                        "availableinputpower",
                        "signalbandwidth"):
                field = {"inputfrequency": "InputFrequency",
                         "availableinputpower":
                             "AvailableInputPower",
                         "signalbandwidth":
                             "SignalBandwidth"}[lk]
                d[field] = scalar_arr(real_scalar(
                    value, name, field))
            elif lk == "solver":
                d["Solver"] = validate(
                    name, "Solver",
                    "enum:Friis|HarmonicBalance", value)
            elif lk == "autoupdate":
                d["AutoUpdate"] = validate(
                    name, "AutoUpdate", "bool", value)
            elif lk == "waitbar":
                d["WaitBar"] = validate(name, "WaitBar",
                                        "bool", value)
            else:
                err(name, f"ویژگی '{key}' مستند نیست")
        rfbudget_compute(d)
        ordered = {}
        for f in ("Elements", "InputFrequency",
                  "AvailableInputPower", "SignalBandwidth",
                  "Solver", "AutoUpdate", "WaitBar",
                  "OutputFrequency", "OutputPower",
                  "TransducerGain", "NF", "IIP2", "OIP2",
                  "IIP3", "OIP3", "SNR", "EIRP",
                  "Directivity"):
            ordered[f] = d[f]
        return make("rfbudget", ordered)

    # ---------- sparameters / noisefigure overrides (D2/D8) ----------
    def freq_vec(v, name):
        vec = num_vec(v, name, "frequency")
        if not np.all(np.isfinite(vec)) or np.any(vec < 0) \
                or np.any(np.diff(vec) < 0):
            err(name, "فرکانس‌ها نامنفی و ناکاهشی باشند")
        return vec

    def sparameters521(it, a):
        if a and isinstance(a[0], StructArray) \
                and object_class(a[0]):
            name = "sparameters"
            if len(a) < 2:
                err(name, "sparameters(rfobj,frequency) "
                    "می‌خواهد")
            freqs = freq_vec(a[1], name)
            z0 = 50.0
            if len(a) >= 3:
                zarg = a[2]
                if is_num(zarg) and zarg.size > 1:
                    z0 = num_vec(zarg, name, "Z0")
                    if not np.all(z0 > 0):
                        err(name, "Z0 مثبت باشد")
                else:
                    z0 = real_scalar(zarg, name, "Z0")
                    if not z0 > 0:
                        err(name, "Z0 مثبت باشد")
            if len(a) > 3:
                err(name, "آرگومان اضافی آمده است")
            mats = [element_s(a[0], float(f), z0) for f in freqs]
            n = mats[0].shape[0]
            params = mats[0] if len(mats) == 1 else \
                np.stack(mats, axis=2)
            d = {"NumPorts": scalar_arr(n),
                 "Frequencies": freqs.reshape(-1, 1),
                 "Parameters": params,
                 "Impedance": scalar_arr(
                     z0 if np.isscalar(z0) else z0[0])}
            return make("sparameters", d)
        return ORIG["sparameters"](it, a)

    def noisefigure_value(el, zs):
        oc = object_class(el)
        d = el.data[0][0]
        if oc == "seriesRLC":
            r = field_num(d, "R", oc)
            return 10 * math.log10(1 + r / zs)
        if oc == "shuntRLC":
            r = field_num(d, "R", oc)
            return 10 * math.log10(1 + zs / r) \
                if math.isfinite(r) else 0.0
        err("noisefigure", f"برای '{oc}' فرمول مستند نیست")

    def noisefigure521(it, a):
        if a and isinstance(a[0], StructArray) \
                and object_class(a[0]) in (
                    "txlineCoaxial", "txlineMicrostrip"):
            name = "noisefigure"
            if len(a) < 2:
                err(name, "noisefigure(txline,frequency) "
                    "می‌خواهد")
            freqs = freq_vec(a[1], name)
            zs = 50.0
            if len(a) >= 3:
                zs = real_scalar(a[2], name, "zs")
                if not zs > 0:
                    err(name, "zs مثبت باشد")
            vals = []
            for f in freqs:
                s = element_s(a[0], float(f), zs)
                vals.append(passive_nf(s))
            return np.array(vals).reshape(1, -1)
        return ORIG["noisefigure"](it, a)

    # ---------- groupdelay ----------
    def groupdelay_fn(it, a):
        name = "groupdelay"
        if not a:
            err(name, "groupdelay(sparams) یا "
                "groupdelay(rfobj,freq) می‌خواهد")
        aperture = None
        z0 = 50.0
        rest = list(a)
        # name-value tail
        i = 0
        while i < len(rest):
            t = text_of(rest[i])
            if t is not None and t.strip().lower() in (
                    "aperture", "impedance"):
                if i + 1 >= len(rest):
                    err(name, f"'{t}' مقدار می‌خواهد")
                val = real_scalar(rest[i + 1], name, t)
                if t.strip().lower() == "aperture":
                    aperture = val
                else:
                    z0 = val
                rest = rest[:i] + rest[i + 2:]
            else:
                i += 1
        obj = rest[0]
        oc = object_class(obj) if isinstance(obj, StructArray) \
            else None
        is_net = isinstance(obj, StructArray) and obj.size \
            and "Parameters" in obj.fields \
            and text_of(obj.data[0][0].get("Type", "")) \
            in ("sparameters", "yparameters", "zparameters",
                "abcdparameters", "gparameters",
                "hparameters")
        if is_net:
            sobj = obj if text_of(
                obj.data[0][0]["Type"]) == "sparameters" \
                else ORIG["sparameters"](it, [obj])
            sd = sobj.data[0][0]
            params = np.asarray(sd["Parameters"], dtype=complex)
            if params.ndim == 2:
                params = params[:, :, None]
            freqs = np.asarray(sd["Frequencies"],
                               dtype=float).ravel()
            n = params.shape[0]
            pi, pj = (2, 1) if n >= 2 else (1, 1)
            if len(rest) >= 3:
                pi = int(real_scalar(rest[1], name, "i"))
                pj = int(real_scalar(rest[2], name, "j"))
            if len(freqs) < 2:
                err(name, "دادهٔ فرکانسی دست‌کم دو نقطه "
                    "می‌خواهد")
            phase = np.unwrap(np.angle(params[pi - 1, pj - 1, :]))
            gd = -np.gradient(phase, 2 * math.pi * freqs)
            return gd.reshape(-1, 1)
        if oc:
            if len(rest) < 2:
                err(name, "groupdelay(rfobj,frequency) "
                    "می‌خواهد")
            freqs = freq_vec(rest[1], name)
            nports = int(field_num(obj.data[0][0], "NumPorts",
                                   oc)) \
                if "NumPorts" in obj.fields else 2
            pi, pj = (2, 1) if nports >= 2 else (1, 1)
            if len(rest) >= 4:
                pi = int(real_scalar(rest[2], name, "i"))
                pj = int(real_scalar(rest[3], name, "j"))
            vals = []
            for f in freqs:
                ap = aperture if aperture is not None \
                    else float(f) * math.sqrt(2.220446049250313e-16)
                if ap == 0:
                    ap = 1.0
                s1 = element_s(obj, float(f) - ap / 2, z0)
                s2 = element_s(obj, float(f) + ap / 2, z0)
                dphi = np.angle(s2[pi - 1, pj - 1]
                                / s1[pi - 1, pj - 1])
                vals.append(-dphi / (2 * math.pi * ap))
            return np.array(vals).reshape(-1, 1)
        # groupdelay(S,freq[,i,j])
        if is_num(obj) and len(rest) >= 2:
            sdata = np.asarray(obj, dtype=complex)
            freqs = freq_vec(rest[1], name)
            if sdata.ndim == 2:
                sdata = sdata[:, :, None]
            n = sdata.shape[0]
            pi, pj = (2, 1) if n >= 2 else (1, 1)
            if len(rest) >= 4:
                pi = int(real_scalar(rest[2], name, "i"))
                pj = int(real_scalar(rest[3], name, "j"))
            phase = np.unwrap(np.angle(sdata[pi - 1, pj - 1, :]))
            gd = -np.gradient(phase, 2 * math.pi * freqs)
            return gd.reshape(-1, 1)
        err(name, "آرگومان نخست شیء RF یا S-پارامتر باشد")

    # ---------- registration ----------
    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    def override(name, fn):
        _mr.BUILTINS[name] = fn
        _mr.BUILTIN_ARITY[name] = ORIG_ARITY[name]

    override("class", class521)
    override("isa", isa521)
    override("isobject", isobject521)
    override("fieldnames", fieldnames521)
    override("phaseshift", phaseshift521)
    override("sparameters", sparameters521)
    override("noisefigure", noisefigure521)

    reg("amplifier", amplifier_fn,
        "تقویت‌کنندهٔ RF برای بودجهٔ لینک (Gain و NF و OIP3 و "
        "Zin و Zout؛ با FileName یا NetworkData دادهٔ شبکه).\n"
        "مثال: a = amplifier('Gain',4); a.Gain")
    reg("modulator", modulator_fn,
        "مدولاتور RF (Gain و NF و OIP3 و LO و ConverterType "
        "'Up' یا 'Down').\n"
        "مثال: m = modulator('OIP3',13); m.LO")
    reg("rfelement", rfelement_fn,
        "عنصر عمومی RF با Gain و NF و OIP3 و Zin و Zout.\n"
        "مثال: r = rfelement('Gain',10); r.Gain")
    reg("nport", nport_fn,
        "عنصر n-پورتی از فایل Touchstone یا شیء پارامتر شبکه.\n"
        "مثال: s = sparameters([0 0.5; 0.5 0],[1e9]); "
        "n = nport(s); n.NumPorts")
    reg("rffilter", rffilter_fn,
        "فیلتر RF ‏Butterworth یا Chebyshev با سنتز LC (Tee "
        "یا Pi)؛ DesignData مقادیر L و C را می‌دهد.\n"
        "مثال: f = rffilter(); f.DesignData.Topology")
    reg("lcladder", lcladder_fn,
        "نردبان LC از rffilter یا توپولوژی و بردارهای L و C.\n"
        "مثال: l = lcladder(rffilter()); l.Topology")
    reg("rfantenna", rfantenna_fn,
        "آنتن RF برای بودجهٔ لینک (Type و Gain و Z و TxEIRP و "
        "PathLoss).\n"
        "مثال: ant = rfantenna('Gain',2); ant.Type")
    reg("txlineCoaxial", txline_coaxial_fn,
        "خط انتقال هم‌محور با مدل RLGC دقیق (شعاع‌ها و EpsilonR "
        "و SigmaCond و LineLength و استاب).\n"
        "مثال: t = txlineCoaxial(); s = sparameters(t,1e9); "
        "abs(s.Parameters(2,1))")
    reg("txlineMicrostrip", txline_microstrip_fn,
        "خط میکرواستریپ (مدل Hammerstad؛ فقط Type 'Standard').\n"
        "مثال: t = txlineMicrostrip(); s = sparameters(t,1e9); "
        "abs(s.Parameters(2,1))")
    reg("circuit", circuit_fn,
        "مدار RF: circuit یا circuit(name) یا آبشار عناصر "
        "circuit([a b]) یا circuit(rfbudget).\n"
        "مثال: c = circuit([amplifier() amplifier()]); "
        "c.ElementNames")
    reg("add", add_fn,
        "افزودن عنصر به مدار روی گره‌ها: add(circuit,nodes,"
        "element)؛ مدار درجا به‌روز می‌شود.\n"
        "مثال: c = circuit(); h = add(c,[1 2],resistor(50)); "
        "c.ElementNames", (3, 1))
    reg("setports", setports_fn,
        "تعریف پورت‌های مدار: setports(circuit,[1 0],[2 0]).\n"
        "مثال: c = circuit(); add(c,[1 2],resistor(50)); "
        "setports(c,[1 0],[2 0]); c.NumPorts")
    reg("clone", clone_fn,
        "رونوشت مستقل عنصر یا مدار RF.\n"
        "مثال: a = amplifier('Gain',4); b = clone(a); b.Gain",
        (1, 1))
    reg("rfbudget", rfbudget_fn,
        "بودجهٔ لینک RF با حل‌گر Friis: بهرهٔ مبدل و NF و IIP3 "
        "و OIP3 و SNR آبشاری.\n"
        "مثال: b = rfbudget({amplifier('Gain',4)},2.1e9,-30,"
        "10e6); b.TransducerGain")
    reg("groupdelay", groupdelay_fn,
        "تأخیر گروهی: groupdelay(rfobj,freq) با Aperture "
        "پیش‌فرض freq*sqrt(eps) یا groupdelay(sparams).\n"
        "مثال: gd = groupdelay(phaseshift('Phaseshift',90),1e9)")

    return S
