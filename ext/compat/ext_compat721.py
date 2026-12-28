# -*- coding: utf-8 -*-
"""گام ۷۲۱ — سازگاری Antenna Toolbox: نقص‌های D1 تا D8
گام ۷۱۸ (fuzz718-fa.md). ثبت با glob خودکار ext_compat*
پس از ext_fuzz718 و ext_compat717؛ فهرست نام‌های برهنه در
mr.py با ۲۴ نام گام ۷۱۸ کامل شد (تنها دست‌کاری mr.py،
الگوی گام ۵۱۷). ۱ نام تازهٔ مستند (arrayFactor؛ غیبتش
پیش از ساخت در برابر mr.BUILTINS با جمع کل ۵۶۸۹
راستی‌آزمایی شد) و ۳۳ override (۲۴ سازندهٔ گام ۷۱۸ و
class و isa و isobject و properties و show و mesh و
design و pattern و impedance). قراردادها از صفحه‌های
رسمی MathWorks Antenna Toolbox: صورت برهنهٔ سازنده‌ها؛
class و isa و isobject و properties روی هر ۲۴ کلاس
(شناسایی از مجموعهٔ فیلدها، الگوی گام ۵۱۷)؛ تبدیل
wireStack(libant) فقط برای عناصر واجد شرایط مستند
(dipole و dipoleFolded و dipoleMeander و dipoleCycloid
از میان ساخته‌شده‌ها؛ dipoleVee و dipoleJ و
dipoleCrossed و dipoleHelix و loopCircular و
loopRectangular در تراز نیستند و خطای صریح می‌دهند)؛
بازنویسی ویژگی با بازسنجی قید مستند از راه
_HANDLE_STRUCT_ASSIGN_HOOK با زنجیرهٔ PREV (بازسازی از
راه سازندهٔ اصلی، پس هر قید سازنده هنگام انتساب هم
اعمال می‌شود)؛ Name و FeedLocation در wireStack
فقط‌خواندنی مستند؛ Conductor و Substrate شیء metal و
dielectric واقعی (کاتالوگ گام ۵۱۷: PEC و Steel و Brass
و Air و Teflon و FR4؛ نام بی‌عدد مستند خطای صریح)؛
عنصر دوم conformalArray پاپیونی کامل با Length=0.2
مستند گام ۵۱۷؛ design آرایه‌های مستطیلی و دایره‌ای و
هم‌شکل با فاصلهٔ نیم‌موج مستند؛ show و mesh برای هر ۲۴
کلاس؛ arrayFactor با پیش‌فرض مستند az=-180:5:180 و
el=-90:5:90 و خروجی ماتریس dB به اندازهٔ el در az.
حدس‌های برچسب‌خورده: نام wireStack برای dipoleFolded و
dipoleMeander و dipoleCycloid (فقط 'Dipole' و
'Circular loop' در سند دیده شد)، شعاع design دایره‌ای
از وتر نیم‌موج، نرمال‌سازی arrayFactor بر مجموع
|وزن| و ترتیب ستونی taper مستطیلی و جای ردیف/ستون روی
محورها، و نگه‌داشتن ElementPosition کاربر در design
هم‌شکل، با متلب زنده وریفای نشده‌اند.
D1 بسته: هر ۲۴ صورت برهنه. D2 نیمه‌بسته: class و isa و
isobject و properties؛ methods مرز ماند و سنجاق دارد.
D3 نیمه‌بسته: تبدیل چهار عنصر واجد شرایط ساخته‌شده؛
بقیهٔ فهرست مستند ساخته نشده و سنجاق دارد. D4
نیمه‌بسته: انتساب مستقیم ویژگی بازسنجی می‌شود؛ انتساب
تودرتو (a.Element.Length) قلاب ندارد و سنجاق دارد. D5
بسته: Name و FeedLocation فقط‌خواندنی. D6 بسته:
Conductor و Substrate پیش‌فرض و نامی شیء واقعی‌اند؛
کاتالوگ بی‌عدد (Copper و مانند آن) خطای صریح گام ۵۱۷
ماند. D7 بسته: Length پاپیونی 0.2 مستند؛
WindingDirection مارپیچ چندرشته‌ای 'CCW' هم‌خانواده
ماند و صریح وریفای نشد. D8 نیمه‌بسته: show و mesh و
design آرایه‌ها و arrayFactor تحلیلی؛ pattern و
impedance عناصر تازه و design عنصر تازه حل‌گر MoM و
فرکانس کاتالوگ مستند ندارند و خطای صریح با نام کلاس
می‌دهند و سنجاق دارند؛ ماندهٔ کاتالوگ (pifa و discone
و dipoleBlade و biquad و حلقه‌ها و cloverleaf و
coneangle2size و مانند آن‌ها) بی‌سند رد و در نگهبان
پین شد و ساخته نشد.
"""
import copy
import math

NAMES24 = ("rectangularArray circularArray conformalArray "
           "infiniteArray patchMicrostripCircular "
           "patchMicrostripElliptical "
           "patchMicrostripTriangular "
           "patchMicrostripInsetfed patchMicrostripEnotch "
           "patchMicrostripHnotch dipoleCycloid "
           "dipoleHelixMultifilar helixMultifilar wireStack "
           "monopoleRadial invertedL invertedLcoplanar "
           "invertedFcoplanar reflector reflectorCorner "
           "reflectorCylindrical quadCustom bicone "
           "monocone").split()
# documented wireStack(libant) eligible elements present
# in Taraz; the rest of the documented list is absent.
WIRE_ELIGIBLE = ("dipole", "dipoleFolded", "dipoleMeander",
                 "dipoleCycloid")
WIRE_NAMES = {"dipole": "Dipole",
              "dipoleFolded": "Folded dipole",
              "dipoleMeander": "Meander dipole",
              "dipoleCycloid": "Cycloid dipole"}


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "RF و آنتن"
    ORIG = dict(_mr.BUILTINS)
    PREV_ASSIGN = getattr(_mr, "_HANDLE_STRUCT_ASSIGN_HOOK",
                          None)

    def err(msg):
        raise EvalError(msg)

    # field order / field sets from the original
    # constructors themselves (no hand-copied table)
    FIELD_ORDER = {}
    for _n in NAMES24:
        _obj = ORIG[_n](None, [])
        FIELD_ORDER[_n] = list(_obj.fields)
    # eligible/linear constructors call run_source for
    # defaults, unavailable while mr is still loading;
    # field order read from ext_fuzz514/ext_compat517
    _common = ["Conductor", "Tilt", "TiltAxis", "Load"]
    FIELD_ORDER["dipole"] = ["Length", "Width",
                             "FeedOffset"] + _common
    FIELD_ORDER["dipoleFolded"] = ["Length", "Width",
                                   "Spacing"] + _common
    FIELD_ORDER["dipoleMeander"] = [
        "Width", "ArmLength", "NotchLength",
        "NotchWidth"] + _common
    FIELD_ORDER["linearArray"] = [
        "Element", "NumElements", "ElementSpacing",
        "AmplitudeTaper", "PhaseShift", "Tilt", "TiltAxis"]
    FIELDSET_TO_CLASS = {
        frozenset(FIELD_ORDER[n]): n for n in NAMES24}
    ELIGIBLE_SETS = {
        frozenset(FIELD_ORDER[n]): n for n in WIRE_ELIGIBLE}
    BOWTIE_PARTIAL = frozenset(
        ["FlareAngle", "Conductor", "Tilt", "TiltAxis",
         "Load"])

    def object_class(v):
        if not isinstance(v, StructArray) or v.size != 1:
            return None
        return FIELDSET_TO_CLASS.get(frozenset(v.fields))

    # ---------- D6/D7 post-processing ----------
    def materialize(v):
        """Conductor/Substrate name strings become real
        metal/dielectric objects, recursively (D6); the
        partial conformal bowtie becomes the full
        documented bowtieTriangular (D7)."""
        if isinstance(v, StructArray):
            out = copy.deepcopy(v)
            for row in out.data:
                for d in row:
                    for f in list(d):
                        if f == "Conductor" and \
                                isinstance(d[f], str):
                            d[f] = ORIG["metal"](
                                None, [d[f]])
                        elif f == "Substrate" and \
                                isinstance(d[f], str):
                            d[f] = ORIG["dielectric"](
                                None, [d[f]])
                        else:
                            d[f] = materialize(d[f])
            return out
        if isinstance(v, CellArray):
            out = copy.deepcopy(v)
            for row in out.data:
                for j, c in enumerate(row):
                    if isinstance(c, StructArray) and \
                            c.size == 1 and frozenset(
                                c.fields) == BOWTIE_PARTIAL:
                        d = c.data[0][0]
                        full = ORIG["bowtieTriangular"](
                            None, ["FlareAngle",
                                   d["FlareAngle"],
                                   "Tilt", d["Tilt"],
                                   "TiltAxis", d["TiltAxis"],
                                   "Load", d["Load"]])
                        row[j] = materialize(full)
                    else:
                        row[j] = materialize(c)
            return out
        return v

    # ---------- D3 wireStack conversion ----------
    def wire_convert(libant):
        if not isinstance(libant, StructArray) or \
                libant.size != 1:
            err("wireStack: libant شیء عنصر آنتن باشد")
        oc = ELIGIBLE_SETS.get(frozenset(libant.fields))
        if oc is None:
            err("wireStack: تبدیل فقط برای عناصر واجد "
                "شرایط مستند است (dipole و dipoleFolded و "
                "dipoleMeander و dipoleCycloid ساخته‌شده؛ "
                "dipoleVee و dipoleJ و dipoleCrossed و "
                "dipoleHelix و loopCircular و "
                "loopRectangular در تراز نیستند)")
        d = libant.data[0][0]
        feed = [0.0, 0.0, 0.0]
        if "FeedOffset" in d:
            fo = np.asarray(d["FeedOffset"], dtype=float) \
                .ravel()
            if fo.size == 1:
                feed = [float(fo[0]), 0.0, 0.0]
            elif fo.size >= 2:
                feed = [float(fo[0]), float(fo[1]), 0.0]
        out = ORIG["wireStack"](None, [
            "FeedLocation", np.array([feed]),
            "FeedVoltage", np.array([[1.0]]),
            "FeedPhase", np.array([[0.0]]),
            "Tilt", d.get("Tilt", np.array([[0.0]])),
            "TiltAxis",
            d.get("TiltAxis", np.array([[1.0, 0.0, 0.0]]))])
        # Name is read-only and set only by conversion;
        # 'Dipole' documented, other labels guessed.
        out.data[0][0]["Name"] = WIRE_NAMES[oc]
        return out

    def constructor(name):
        def fn(it, a):
            if name == "wireStack" and len(a) == 1 and \
                    isinstance(a[0], StructArray):
                return wire_convert(a[0])
            return materialize(ORIG[name](it, a))
        return fn

    # ---------- D4/D5 assignment revalidation ----------
    def assign_hook(value, prop, val):
        oc = object_class(value)
        if oc is None:
            if PREV_ASSIGN is not None:
                return PREV_ASSIGN(value, prop, val)
            return None
        if oc == "wireStack" and prop in ("Name",
                                          "FeedLocation"):
            err(f"wireStack: ویژگی {prop} فقط‌خواندنی "
                "است (مستند) و فقط با تبدیل wireStack(libant)"
                " عوض می‌شود")
        if prop not in FIELD_ORDER[oc]:
            err(f"{oc}: ویژگی '{prop}' مستند نیست؛ "
                f"ویژگی‌ها: {', '.join(FIELD_ORDER[oc])}")
        d = value.data[0][0]
        args = []
        for f in FIELD_ORDER[oc]:
            args.append(f)
            args.append(val if f == prop
                        else copy.deepcopy(d[f]))
        # reconstruction through the original constructor
        # reapplies every documented constraint (D4)
        return materialize(ORIG[oc](None, args))

    _mr._HANDLE_STRUCT_ASSIGN_HOOK = assign_hook

    # ---------- D2 class identity ----------
    def class721(it, a):
        if a:
            oc = object_class(a[0])
            if oc:
                return oc
        return ORIG["class"](it, a)

    def isa721(it, a):
        if len(a) == 2:
            oc = object_class(a[0])
            name = text_of(a[1])
            if oc and name is not None:
                return np.array([[name.strip() == oc]],
                                dtype=bool)
        return ORIG["isa"](it, a)

    def isobject721(it, a):
        if a and object_class(a[0]):
            return np.array([[True]], dtype=bool)
        return ORIG["isobject"](it, a)

    def properties721(it, a):
        if len(a) == 1:
            oc = object_class(a[0])
            if oc is None:
                t = text_of(a[0])
                if t is not None and t.strip() in NAMES24:
                    oc = t.strip()
            if oc:
                return CellArray(
                    [[f] for f in FIELD_ORDER[oc]])
        return ORIG["properties"](it, a)

    # ---------- D8 show / mesh / design / analysis ----------
    def show721(it, a):
        if len(a) == 1:
            oc = object_class(a[0])
            if oc:
                d = a[0].data[0][0]
                print(f"{oc} with properties:")
                for f in a[0].fields:
                    v = d[f]
                    sub = object_class(v)
                    if sub is None and isinstance(
                            v, StructArray) and v.size == 1:
                        try:
                            sub = ORIG["class"](it, [v])
                        except Exception:
                            sub = None
                        if sub == "struct":
                            sub = None
                    if sub:
                        text = f"[1x1 {sub}]"
                    elif isinstance(v, CellArray):
                        text = (f"{{1x{len(v.data[0])} cell}}"
                                if v.data else "{}")
                    elif isinstance(v, np.ndarray):
                        text = np.array2string(
                            v, precision=6,
                            suppress_small=False)
                    else:
                        text = repr(v)
                    print(f"  {f}: {text}")
                return np.zeros((0, 0))
        return ORIG["show"](it, a)

    def mesh721(it, a):
        if len(a) == 1:
            oc = object_class(a[0])
            if oc:
                if getattr(it, "_nout_stack", None) and \
                        it._nout_stack[-1] >= 1:
                    err("mesh: ساختار مش MoM در تراز نیست و "
                        "شمار مثلث/پایه ساخته نمی‌شود")
                print(f"mesh {oc}: مش MoM در تراز نیست؛ "
                      "نمایش هندسه با show(ant) است")
                return np.zeros((0, 0))
        return ORIG["mesh"](it, a)

    C_LIGHT = 299792458.0

    def design721(it, a):
        if len(a) in (2, 3):
            oc = object_class(a[0])
            if oc in ("rectangularArray", "circularArray",
                      "conformalArray"):
                freq = np.asarray(a[1], dtype=float) \
                    if isinstance(a[1], np.ndarray) else None
                if freq is None or freq.size != 1 or \
                        not np.isfinite(freq.ravel()[0]) or \
                        freq.ravel()[0] <= 0:
                    err("design: freq اسکالر مثبت باشد")
                f = float(freq.ravel()[0])
                lam = C_LIGHT / f
                out = copy.deepcopy(a[0])
                d = out.data[0][0]
                if oc == "conformalArray":
                    if len(a) == 3:
                        if not isinstance(a[2], CellArray):
                            err("design: عناصر هم‌شکل "
                                "سل‌آرایه باشند")
                        elems = [c for row in a[2].data
                                 for c in row]
                    else:
                        elems = [ORIG["dipole"](it, []),
                                 ORIG["bowtieTriangular"](
                                     it, [])]
                    designed = [ORIG["design"](
                        it, [e, np.array([[f]])]) for e in elems]
                    d["Element"] = CellArray(
                        [[materialize(e) for e in designed]])
                    # documented default positions kept
                    # as-is (labelled guess for user-set)
                    return out
                element = a[2] if len(a) == 3 else \
                    ORIG["dipole"](it, [])
                d["Element"] = materialize(ORIG["design"](
                    it, [element, np.array([[f]])]))
                if oc == "rectangularArray":
                    # documented half-wavelength spacing
                    d["RowSpacing"] = np.array([[lam / 2]])
                    d["ColumnSpacing"] = np.array(
                        [[lam / 2]])
                else:
                    n = int(np.asarray(d["NumElements"],
                                       dtype=float)
                            .ravel()[0])
                    # chord = lambda/2 (labelled guess)
                    radius = lam / 2 if n <= 1 else \
                        (lam / 2) / (2 * math.sin(
                            math.pi / n))
                    d["Radius"] = np.array([[radius]])
                return out
            if oc is not None:
                err(f"design: برای {oc} فرکانس کاتالوگ "
                    "مستند در تراز نیست و نمونه ساخته "
                    "نمی‌شود (مرز D8)")
        return ORIG["design"](it, a)

    def analysis721(fname):
        def fn(it, a):
            if a:
                oc = object_class(a[0])
                if oc:
                    err(f"{fname}: برای {oc} مدل تحلیلی "
                        "نیست؛ حل‌گر MoM لازم است و در تراز "
                        "نیست، عدد ساخته نمی‌شود (مرز D8)")
            return ORIG[fname](it, a)
        return fn

    # ---------- arrayFactor (new documented name) ----------
    def positions_weights(oc, d):
        def weights(n):
            taper = np.asarray(d["AmplitudeTaper"],
                               dtype=float).ravel()
            phase = np.asarray(d["PhaseShift"],
                               dtype=float).ravel()
            if taper.size == 1:
                taper = np.full(n, taper[0])
            if phase.size == 1:
                phase = np.full(n, phase[0])
            if taper.size != n or phase.size != n:
                err("arrayFactor: AmplitudeTaper و "
                    "PhaseShift اسکالر یا به شمار عناصر "
                    "باشند")
            return taper * np.exp(1j * np.deg2rad(phase))

        if oc == "rectangularArray":
            if str(d["Lattice"]).strip().lower() != \
                    "rectangular":
                err("arrayFactor: Lattice مثلثی مدل "
                    "هندسی وریفای‌شده ندارد (مرز D8)")
            rows, cols = [int(x) for x in np.asarray(
                d["Size"], dtype=float).ravel()[:2]]
            rs = float(np.asarray(d["RowSpacing"],
                                  dtype=float).ravel()[0])
            cs = float(np.asarray(d["ColumnSpacing"],
                                  dtype=float).ravel()[0])
            pos = []
            for c in range(cols):
                for r in range(rows):
                    pos.append([(c - (cols - 1) / 2) * cs,
                                (r - (rows - 1) / 2) * rs,
                                0.0])
            return np.array(pos), weights(rows * cols)
        if oc == "circularArray":
            n = int(np.asarray(d["NumElements"],
                               dtype=float).ravel()[0])
            radius = float(np.asarray(d["Radius"],
                                      dtype=float).ravel()[0])
            offset = float(np.asarray(d["AngleOffset"],
                                      dtype=float).ravel()[0])
            ang = np.deg2rad(offset + np.arange(n) * 360 / n)
            pos = np.column_stack(
                [radius * np.cos(ang),
                 radius * np.sin(ang), np.zeros(n)])
            return pos, weights(n)
        if oc == "conformalArray":
            pos = np.asarray(d["ElementPosition"],
                             dtype=float)
            return pos, weights(len(pos))
        if oc == "linearArray":
            n = int(np.asarray(d["NumElements"],
                               dtype=float).ravel()[0])
            spacing = float(np.asarray(
                d["ElementSpacing"], dtype=float).ravel()[0])
            pos = np.column_stack(
                [(np.arange(n) - (n - 1) / 2) * spacing,
                 np.zeros(n), np.zeros(n)])
            return pos, weights(n)
        err(f"arrayFactor: برای {oc or 'این ورودی'} آرایهٔ "
            "مستند نیست")

    def array_factor(it, a):
        if len(a) < 2:
            err("arrayFactor: arrayFactor(object,frequency)"
                " می‌خواهد")
        oc = object_class(a[0])
        if oc is None and isinstance(a[0], StructArray) \
                and frozenset(a[0].fields) == frozenset(
                    FIELD_ORDER["linearArray"]):
            oc = "linearArray"
        if oc is None:
            err("arrayFactor: ورودی شیء آرایهٔ آنتن باشد")
        freq = np.asarray(a[1], dtype=float) \
            if isinstance(a[1], np.ndarray) else None
        if freq is None or freq.size != 1 or \
                freq.ravel()[0] <= 0 or \
                not np.isfinite(freq.ravel()[0]):
            err("arrayFactor: frequency اسکالر مثبت باشد")
        f = float(freq.ravel()[0])
        az = np.arange(-180.0, 181.0, 5.0)
        el = np.arange(-90.0, 91.0, 5.0)
        rest = list(a[2:])
        if rest and text_of(rest[0]) is None:
            if len(rest) < 2:
                err("arrayFactor: azimuth و elevation با هم"
                    " بیایند")
            az = np.asarray(rest[0], dtype=float).ravel()
            el = np.asarray(rest[1], dtype=float).ravel()
            rest = rest[2:]
        if len(rest) % 2:
            err("arrayFactor: جفت نام-مقدار لازم است")
        for i in range(0, len(rest), 2):
            key = text_of(rest[i])
            if key is None or key.strip().lower() != \
                    "coordinatesystem":
                err("arrayFactor: فقط CoordinateSystem "
                    "پشتیبانی می‌شود")
            val = text_of(rest[i + 1])
            if val is None or val.strip().lower() != "polar":
                err("arrayFactor: CoordinateSystem فقط "
                    "'polar' مدل دارد (مرز D8)")
        pos, w = positions_weights(oc, a[0].data[0][0])
        k = 2 * math.pi * f / C_LIGHT
        azr, elr = np.deg2rad(az), np.deg2rad(el)
        # u[el, az, 3]
        u = np.stack([
            np.outer(np.cos(elr), np.cos(azr)),
            np.outer(np.cos(elr), np.sin(azr)),
            np.outer(np.sin(elr), np.ones_like(azr))],
            axis=2)
        phase = k * (u @ pos.T)          # el x az x N
        af = np.abs(np.sum(w * np.exp(1j * phase), axis=2))
        norm = np.sum(np.abs(w))
        af_db = 20 * np.log10(np.maximum(af / norm, 1e-300))
        requested = it._nout_stack[-1] \
            if getattr(it, "_nout_stack", None) else 1
        if requested == 0:
            print(f"arrayFactor {oc} f={f:g} Hz — مدل "
                  f"تحلیلی؛ بیشینه {af_db.max():.2f} dB")
            return np.zeros((0, 0))
        return multi_out(it, [af_db, az.reshape(1, -1),
                              el.reshape(1, -1)])

    S = {}

    def add(name, fn, help_text, arity):
        S[name] = (fn, help_text, arity, cat)

    for nm in NAMES24:
        add(nm, constructor(nm), _mr.BUILTIN_HELP[nm],
            _mr.BUILTIN_ARITY[nm])
    for nm, fn in (("class", class721), ("isa", isa721),
                   ("isobject", isobject721),
                   ("properties", properties721),
                   ("show", show721), ("mesh", mesh721),
                   ("design", design721),
                   ("pattern", analysis721("pattern")),
                   ("impedance", analysis721("impedance"))):
        add(nm, fn, _mr.BUILTIN_HELP[nm],
            _mr.BUILTIN_ARITY[nm])
    add("arrayFactor", array_factor,
        "af = arrayFactor(object,frequency,azimuth,"
        "elevation)\nعامل آرایه در dB؛ پیش‌فرض "
        "azimuth=-180:5:180 و elevation=-90:5:90 و خروجی "
        "ماتریس elevation در azimuth؛ مدل تحلیلی جمع "
        "فازوری نرمال‌شده (نه MoM).\n"
        "مثال: af = arrayFactor(rectangularArray(),70e6,"
        "0,90); s = af", (-1, 3))
    return S
