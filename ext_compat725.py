# -*- coding: utf-8 -*-
"""گام ۷۲۵ — سازگاری SerDes Toolbox: نقص‌های D1 تا D8
گام ۷۲۲ (fuzz722-fa.md). ثبت با glob خودکار ext_compat*
پس از ext_fuzz722؛ mr.py دست نخورد (پس صورت برهنهٔ
eyeDiagramSI و eyeMask و بستهٔ serdes.* سنجاق مانده‌اند).
۱۷ نام تازهٔ مستند (غیبت هر ۱۷ پیش از ساخت در برابر
mr.BUILTINS با جمع کل ۵۷۱۴ راستی‌آزمایی شد):
pulse2stateye و eyeDiagramSI و eyeContour و چهارده تابع
سنجش چشم (eyeHeight و eyeWidth و eyeArea و eyeAmplitude
و eyeLevels و eyeCrossing و eyeCenter و eyeLinearity و
com و vec و upperContour و lowerContour و closedContour)
و findall. ۲۲ override: یازده تابع jitter/timingError،
pulse2pda، چهار سازندهٔ eyeMask، و class و isa و
isobject و properties و margin و plot.
قراردادها از صفحه‌های رسمی MathWorks SerDes/Mixed-Signal:
D1 هیسترزیس DebounceGain/DebounceHold (بازهٔ [0,1]
مستند؛ معادلهٔ آستانهٔ اصلاح‌شده در سند به‌صورت تصویر
است و خوانده نشد، پس پهنای باند حدس برچسب‌خورده است)؛
D2 آستانهٔ هیستوگرامی مستند (Otsu) و استنتاج SymbolTime
حدس برچسب‌خورده (در نحو رسمی SymbolTime آمده است)؛
D3 eyeMask با Shape از نوع polyshape و ویژگی‌های مستند
Shape و Position و OptimizeTime (پیش‌فرض off) و TimeUnit
(پیش‌فرض UI) و UpperLimit و LowerLimit و UserData و
w1 و w2 و h و FileName، به‌علاوهٔ aliasهای Width و
Height و Width2 گام ۷۲۲ برای نشکستن پیکره (فهرست دقیق
ویژگی‌ها مانده و سنجاق دارد)؛ D4 pulse2stateye با توزیع
دقیق ISI مستند (اغتشاش ولتاژ cursor با ISI) و
ClockIndex، ولی بین‌بندی Hula-Hoop و شمار بین VH و
قرارداد TH حدس برچسب‌خورده و سنجاق دارد؛ D5
eyeDiagramSI و eyeContour (SER پیش‌فرض ۰ مستند) و
خانوادهٔ سنجش چشم روی هیستوگرام تاخوردهٔ موج، با
پیش‌فرض‌های بلوک Eye Measurement (Modulation=2 و
SymbolsPerDiagram=2 و TimeBins=256 و AmplitudeBins=257)
به‌عنوان حدس برای شیء؛ SParameterChannel و
eyeMaskFromFile بی‌سند کافی ساخته نشدند و سنجاق دارند؛
D6 بستهٔ serdes.* بدون دست‌کاری mr.py شدنی نیست و
سنجاق ماند؛ D7 سند مثال رسمی pulse2pda را با legend
بالا و پایین نشان می‌دهد، پس E ماتریس N در ۲ درست است
و پین بردار گام ۷۲۲ حدسی بود و برداشته شد؛ D خروجی
الگوی بدترین‌حالت مستند (Upper pattern) شد و شکل دقیقش
حدس برچسب‌خورده است؛ D8 Plot هیستوگرام رسم می‌کند و
findall(0,'type','figure') آن را می‌یابد، امضاهای
jitterPeriodic و jitterSinusoidal به صورت مستند
[a,f,p] و jitterRandom به [RJrms,pdf,binEdges] درآمد،
FutureSymbols پیش‌فرض مستند (۰ برای PAM2 و ۱ برای
PAM3+) اعمال شد، آستانه‌های چندگانهٔ PAM پشتیبانی
می‌شود، ولی PastSymbols پیش‌فرض ۳ حدس ماند و سنجاق
دارد و شبیه‌سازی کانال و IBIS-AMI در تراز نیست.
"""
import copy
import math


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "SerDes Toolbox"
    ORIG = dict(_mr.BUILTINS)
    PREV_ASSIGN = getattr(_mr, "_HANDLE_STRUCT_ASSIGN_HOOK",
                          None)
    FIGURES = [0]

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def mat(name, v, what="ورودی"):
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} عددی لازم است")
        if a.ndim == 0:
            a = a.reshape(1, 1)
        if a.ndim != 2 or a.size == 0:
            err(name, f"{what} ماتریس ناتهی باشد")
        if not np.all(np.isfinite(a)):
            err(name, f"{what} متناهی باشد")
        return a

    def vec(name, v, what="بردار"):
        a = mat(name, v, what)
        if min(a.shape) != 1:
            err(name, f"{what} بردار باشد")
        return a.ravel()

    def scalar(name, v, what, positive=False):
        a = mat(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر باشد")
        x = float(a.ravel()[0])
        if positive and not x > 0:
            err(name, f"{what} مثبت باشد، {x} آمد")
        return x

    def int_pos(name, v, what):
        x = scalar(name, v, what, positive=True)
        if x != int(x):
            err(name, f"{what} عدد صحیح مثبت باشد")
        return int(x)

    def sc(x):
        return np.array([[float(x)]])

    def col(x):
        return np.asarray(x, dtype=float).reshape(-1, 1)

    def row(x):
        return np.asarray(x, dtype=float).reshape(1, -1)

    # ---------- object identity (D3/D5) ----------
    MASK_FIELDS = ["Shape", "Position", "OptimizeTime",
                   "TimeUnit", "UpperLimit", "LowerLimit",
                   "UserData", "w1", "w2", "h", "FileName",
                   "Width", "Height", "Width2"]
    SHAPE_FIELDS = ["Vertices", "Area", "Perimeter",
                    "NumRegions", "NumHoles", "Centroid",
                    "X", "Y"]
    EYE_FIELDS = ["SymbolThresholds", "SampleInterval",
                  "SymbolTime", "Modulation",
                  "SymbolsPerDiagram", "TimeBins",
                  "AmplitudeBins", "AmplitudeRange",
                  "Waveform"]
    CONTOUR_FIELDS = ["SER", "Extrapolation",
                      "SampleInterval", "SymbolTime",
                      "SymbolThresholds", "EyeDiagram"]
    FIELDSETS = {frozenset(MASK_FIELDS): "eyeMask",
                 frozenset(SHAPE_FIELDS): "polyshape",
                 frozenset(EYE_FIELDS): "eyeDiagramSI",
                 frozenset(CONTOUR_FIELDS): "eyeContour"}

    def object_class(v):
        if not isinstance(v, StructArray) or v.size != 1:
            return None
        return FIELDSETS.get(frozenset(v.fields))

    def struct_of(fields, d):
        return StructArray(fields, [[d]])

    # ---------- D3 eyeMask ----------
    def shape_struct(xs, ys):
        xs = [float(v) for v in xs]
        ys = [float(v) for v in ys]
        if len(xs) >= 3:
            area = 0.5 * abs(sum(
                xs[i] * ys[(i + 1) % len(xs)]
                - xs[(i + 1) % len(xs)] * ys[i]
                for i in range(len(xs))))
            per = sum(math.hypot(
                xs[(i + 1) % len(xs)] - xs[i],
                ys[(i + 1) % len(xs)] - ys[i])
                for i in range(len(xs)))
            cen = [float(np.mean(xs)), float(np.mean(ys))]
        else:
            area = per = 0.0
            cen = [0.0, 0.0]
        return struct_of(SHAPE_FIELDS, {
            "Vertices": np.column_stack([xs, ys])
            if xs else np.zeros((0, 2)),
            "Area": sc(area), "Perimeter": sc(per),
            "NumRegions": sc(1 if xs else 0),
            "NumHoles": sc(0), "Centroid": row(cen),
            "X": row(xs), "Y": row(ys)})

    def mask_struct(xs, ys, w1, w2, h):
        return struct_of(MASK_FIELDS, {
            "Shape": shape_struct(xs, ys),
            "Position": row([0.0, 0.0]),
            "OptimizeTime": "off", "TimeUnit": "UI",
            "UpperLimit": sc(float("inf")),
            "LowerLimit": sc(float("-inf")),
            "UserData": np.zeros((0, 0)),
            "w1": sc(w1), "w2": sc(w2), "h": sc(h),
            "FileName": "",
            "Width": sc(w1), "Height": sc(h),
            "Width2": sc(w2)})

    def eye_mask(it, a):
        if len(a) == 0:
            return mask_struct([], [], 0.0, 0.0, 0.0)
        if len(a) != 2:
            err("eyeMask", "eyeMask(x,y) یا eyeMask() باشد")
        x = vec("eyeMask", a[0], "x")
        y = vec("eyeMask", a[1], "y")
        if len(x) != len(y) or len(x) < 3:
            err("eyeMask", "x و y هم‌طول و دست‌کم ۳ رأس باشند")
        return mask_struct(x, y, x.max() - x.min(),
                           x.max() - x.min(),
                           y.max() - y.min())

    def eye_mask_rectangle(it, a):
        if len(a) != 2:
            err("eyeMaskRectangle", "دو ورودی w1 و h لازم است")
        w = scalar("eyeMaskRectangle", a[0], "w1",
                   positive=True)
        h = scalar("eyeMaskRectangle", a[1], "h",
                   positive=True)
        return mask_struct([-w / 2, -w / 2, w / 2, w / 2],
                           [-h / 2, h / 2, h / 2, -h / 2],
                           w, w, h)

    def eye_mask_diamond(it, a):
        if len(a) != 2:
            err("eyeMaskDiamond", "دو ورودی w1 و h لازم است")
        w = scalar("eyeMaskDiamond", a[0], "w1",
                   positive=True)
        h = scalar("eyeMaskDiamond", a[1], "h",
                   positive=True)
        return mask_struct([-w / 2, 0, w / 2, 0],
                           [0, h / 2, 0, -h / 2], w, w, h)

    def eye_mask_hexagon(it, a):
        if len(a) != 3:
            err("eyeMaskHexagon", "سه ورودی w1 و w2 و h لازم است")
        w1 = scalar("eyeMaskHexagon", a[0], "w1",
                    positive=True)
        w2 = scalar("eyeMaskHexagon", a[1], "w2",
                    positive=True)
        h = scalar("eyeMaskHexagon", a[2], "h",
                   positive=True)
        return mask_struct(
            [-w1 / 2, -w2 / 2, w2 / 2, w1 / 2, w2 / 2,
             -w2 / 2],
            [0, h / 2, h / 2, 0, -h / 2, -h / 2],
            w1, w2, h)

    # ---------- D5 eyeDiagramSI / eyeContour ----------
    def eye_struct():
        return struct_of(EYE_FIELDS, {
            "SymbolThresholds": np.zeros((1, 0)),
            "SampleInterval": sc(1.0),
            "SymbolTime": sc(8.0),
            "Modulation": sc(2.0),
            "SymbolsPerDiagram": sc(2.0),
            "TimeBins": sc(256.0),
            "AmplitudeBins": sc(257.0),
            "AmplitudeRange": np.zeros((1, 0)),
            "Waveform": np.zeros((1, 0))})

    def set_eye_prop(d, prop, val, name="eyeDiagramSI"):
        if prop in ("SampleInterval", "SymbolTime",
                    "Modulation", "SymbolsPerDiagram",
                    "TimeBins", "AmplitudeBins"):
            x = scalar(name, val, prop, positive=True)
            if prop in ("Modulation", "TimeBins",
                        "AmplitudeBins") and x != int(x):
                err(name, f"{prop} عدد صحیح باشد")
            d[prop] = sc(x)
        elif prop in ("SymbolThresholds",
                      "AmplitudeRange", "Waveform"):
            d[prop] = row(vec(name, val, prop))
        else:
            err(name, f"ویژگی '{prop}' مستند نیست")
        return d

    def eye_diagram_si(it, a):
        obj = eye_struct()
        d = obj.data[0][0]
        i = 0
        # documented usage form eyeDiagramSI(data)
        if a and text_of(a[0]) is None and \
                not isinstance(a[0], StructArray):
            d["Waveform"] = row(vec("eyeDiagramSI", a[0],
                                    "data"))
            i = 1
            if len(a) > 2:
                d["SymbolThresholds"] = row(vec(
                    "eyeDiagramSI", a[2], "thresholds"))
        while i < len(a):
            t = text_of(a[i])
            if t is None or i + 1 >= len(a):
                err("eyeDiagramSI", "جفت نام-مقدار لازم است")
            set_eye_prop(d, t.strip(), a[i + 1])
            i += 2
        return obj

    def eye_contour(it, a):
        if not a or object_class(a[0]) != "eyeDiagramSI":
            err("eyeContour",
                "eyeContour(eyeObj) شیء eyeDiagramSI می‌خواهد")
        eye = a[0]
        ed = eye.data[0][0]
        d = {"SER": sc(0.0), "Extrapolation": "None",
             "SampleInterval": copy.deepcopy(
                 ed["SampleInterval"]),
             "SymbolTime": copy.deepcopy(ed["SymbolTime"]),
             "SymbolThresholds": copy.deepcopy(
                 ed["SymbolThresholds"]),
             "EyeDiagram": copy.deepcopy(eye)}
        i = 1
        while i < len(a):
            t = text_of(a[i])
            if t is None or i + 1 >= len(a):
                err("eyeContour", "جفت نام-مقدار لازم است")
            key = t.strip()
            if key == "SER":
                x = scalar("eyeContour", a[i + 1], "SER")
                if not 0 <= x < 1:
                    err("eyeContour", "SER در [0,1) باشد")
                d["SER"] = sc(x)
            elif key == "Extrapolation":
                v = text_of(a[i + 1])
                if v is None:
                    err("eyeContour",
                        "Extrapolation متن باشد")
                d["Extrapolation"] = v.strip()
            else:
                err("eyeContour",
                    f"آرگومان '{key}' مستند نیست")
            i += 2
        return struct_of(CONTOUR_FIELDS, d)

    def unwrap_eye(name, v):
        oc = object_class(v)
        if oc == "eyeDiagramSI":
            return v.data[0][0]
        if oc == "eyeContour":
            return v.data[0][0]["EyeDiagram"].data[0][0]
        err(name, "ورودی eyeDiagramSI یا eyeContour باشد")

    def eye_data(name, v):
        d = unwrap_eye(name, v)
        y = np.asarray(d["Waveform"], dtype=float).ravel()
        if y.size == 0:
            err(name, "موجی در eyeDiagramSI نیست؛ "
                      "eyeDiagramSI(data) بسازید")
        st = float(np.asarray(d["SymbolTime"],
                              dtype=float).ravel()[0])
        si = float(np.asarray(d["SampleInterval"],
                              dtype=float).ravel()[0])
        sps = max(1, int(round(st / si)))
        thr = np.asarray(d["SymbolThresholds"],
                         dtype=float).ravel()
        if thr.size == 0:
            mod = int(np.asarray(d["Modulation"],
                                 dtype=float).ravel()[0])
            thr = histogram_thresholds(y, max(1, mod - 1))
        return y, st, si, sps, np.sort(thr)

    def phase_heights(y, sps, thr):
        """Per-phase worst-case opening of the lowest eye:
        min sample above first threshold minus max sample
        below it (labelled model, SER=0 contour)."""
        heights = np.full(sps, np.nan)
        upper = np.full(sps, np.nan)
        lower = np.full(sps, np.nan)
        for r in range(sps):
            seg = y[r::sps]
            above = seg[seg > thr[0]]
            below = seg[seg <= thr[0]]
            if above.size and below.size:
                upper[r] = above.min()
                lower[r] = below.max()
                heights[r] = upper[r] - lower[r]
        return heights, upper, lower

    def level_stats(y, sps, thr):
        centre = y[(sps // 2)::sps]
        if centre.size == 0:
            centre = y
        bounds = np.concatenate([[-np.inf], thr, [np.inf]])
        rows = []
        for k in range(len(thr) + 1):
            seg = centre[(centre > bounds[k])
                         & (centre <= bounds[k + 1])]
            rows.append((float(np.mean(seg))
                         if seg.size else float("nan"),
                         float(np.std(seg))
                         if seg.size else float("nan")))
        return rows

    def parse_eye_nv(name, a, start=1):
        nv = {}
        i = start
        while i < len(a):
            t = text_of(a[i])
            if t is not None and t.strip().lower() in (
                    "ser", "extrapolation", "plot",
                    "timeunit", "amplitudeunit"):
                if i + 1 >= len(a):
                    err(name, f"مقدار {t} نیست")
                nv[t.strip().lower()] = a[i + 1]
                i += 2
            else:
                break
        return nv, i

    def maybe_plot_eye(name, v, nv):
        if "plot" in nv and truthy(name, nv["plot"]):
            draw_histogram(name, np.asarray(
                unwrap_eye(name, v)["Waveform"],
                dtype=float).ravel())

    def truthy(name, v):
        t = text_of(v)
        if t is not None:
            return t.strip().lower() in ("on", "true", "1")
        return bool(scalar(name, v, "Plot"))

    def draw_histogram(name, values):
        FIGURES[0] += 1
        try:
            ORIG["figure"](None, [])
            ORIG["histogram"](None, [row(values)])
        except Exception:
            pass  # headless graphics state only

    def eye_height(it, a):
        if not a:
            err("eyeHeight", "eyeHeight(obj) لازم است")
        y, st, si, sps, thr = eye_data("eyeHeight", a[0])
        heights, _, _ = phase_heights(y, sps, thr)
        if len(a) > 1 and text_of(a[1]) is None:
            t = scalar("eyeHeight", a[1], "time")
            r = int(round(t / si)) % sps
            nv, _ = parse_eye_nv("eyeHeight", a, 2)
            maybe_plot_eye("eyeHeight", a[0], nv)
            return multi_out(it, [sc(heights[r]), sc(t)])
        nv, _ = parse_eye_nv("eyeHeight", a)
        maybe_plot_eye("eyeHeight", a[0], nv)
        r = int(np.nanargmax(heights))
        return multi_out(it, [sc(heights[r]),
                              sc(r * si)])

    def eye_width(it, a):
        if not a:
            err("eyeWidth", "eyeWidth(obj) لازم است")
        y, st, si, sps, thr = eye_data("eyeWidth", a[0])
        heights, _, _ = phase_heights(y, sps, thr)
        amp = scalar("eyeWidth", a[1], "amp") \
            if len(a) > 1 and text_of(a[1]) is None \
            else float(thr[0])
        nv, _ = parse_eye_nv("eyeWidth", a,
                             2 if len(a) > 1 and
                             text_of(a[1]) is None else 1)
        maybe_plot_eye("eyeWidth", a[0], nv)
        width = float(np.sum(heights > 0)) * si
        return multi_out(it, [sc(width), sc(amp)])

    def eye_area(it, a):
        if not a:
            err("eyeArea", "eyeArea(obj) لازم است")
        y, st, si, sps, thr = eye_data("eyeArea", a[0])
        heights, _, _ = phase_heights(y, sps, thr)
        nv, _ = parse_eye_nv("eyeArea", a,
                             2 if len(a) > 1 and
                             text_of(a[1]) is None else 1)
        maybe_plot_eye("eyeArea", a[0], nv)
        return sc(np.nansum(np.maximum(heights, 0)) * si)

    def eye_amplitude(it, a):
        y, st, si, sps, thr = eye_data("eyeAmplitude",
                                       a[0])
        rows = level_stats(y, sps, thr)
        nv, _ = parse_eye_nv("eyeAmplitude", a)
        maybe_plot_eye("eyeAmplitude", a[0], nv)
        return sc(rows[-1][0] - rows[0][0])

    def eye_levels(it, a):
        y, st, si, sps, thr = eye_data("eyeLevels", a[0])
        rows = level_stats(y, sps, thr)
        # labelled guess: [mean std] per symbol level
        return np.array(rows, dtype=float)

    def eye_crossing(it, a):
        y, st, si, sps, thr = eye_data("eyeCrossing", a[0])
        heights, _, _ = phase_heights(y, sps, thr)
        open_ph = np.where(heights > 0)[0]
        if open_ph.size == 0:
            return multi_out(it, [np.zeros((1, 0)),
                                  np.zeros((1, 0))])
        times = row([open_ph.min() * si,
                     open_ph.max() * si])
        return multi_out(it, [times,
                              row([thr[0], thr[0]])])

    def eye_center(it, a):
        y, st, si, sps, thr = eye_data("eyeCenter", a[0])
        heights, _, _ = phase_heights(y, sps, thr)
        r = int(np.nanargmax(heights))
        return multi_out(it, [sc(r * si), sc(thr[0])])

    def eye_linearity(it, a):
        y, st, si, sps, thr = eye_data("eyeLinearity",
                                       a[0])
        rows = level_stats(y, sps, thr)
        means = np.array([r[0] for r in rows])
        if len(means) < 3:
            return sc(100.0)
        diffs = np.diff(means)
        # labelled guess: percent spacing uniformity
        return sc(100.0 * (1.0 - np.std(diffs)
                           / np.mean(diffs)))

    def eye_vec(it, a):
        y, st, si, sps, thr = eye_data("vec", a[0])
        heights, _, _ = phase_heights(y, sps, thr)
        rows = level_stats(y, sps, thr)
        amp = rows[-1][0] - rows[0][0]
        h = np.nanmax(heights)
        if h <= 0:
            return sc(float("inf"))
        return sc(20 * math.log10(amp / h))

    def eye_com(it, a):
        # documented COM form 20log10(Signal/Noise);
        # noise taken as closure (amplitude-height),
        # labelled guess for the contour definition
        y, st, si, sps, thr = eye_data("com", a[0])
        heights, _, _ = phase_heights(y, sps, thr)
        rows = level_stats(y, sps, thr)
        amp = rows[-1][0] - rows[0][0]
        h = np.nanmax(heights)
        noise = amp - h
        if noise <= 0:
            return sc(float("inf"))
        return sc(20 * math.log10(h / noise))

    def contour_side(name, upper_side):
        def fn(it, a):
            y, st, si, sps, thr = eye_data(name, a[0])
            _, upper, lower = phase_heights(y, sps, thr)
            amp = upper if upper_side else lower
            ok = np.isfinite(amp)
            return multi_out(it, [row(np.where(ok)[0] * si),
                                  row(amp[ok])])
        return fn

    def closed_contour(it, a):
        y, st, si, sps, thr = eye_data("closedContour",
                                       a[0])
        _, upper, lower = phase_heights(y, sps, thr)
        ok = np.isfinite(upper) & np.isfinite(lower)
        t = np.where(ok)[0] * si
        times = np.concatenate([t, t[::-1]])
        amps = np.concatenate([upper[ok], lower[ok][::-1]])
        return multi_out(it, [row(times), row(amps)])

    # ---------- D4 pulse2stateye ----------
    def pulse2stateye(it, a):
        if len(a) not in (3, 4):
            err("pulse2stateye",
                "pulse2stateye(P,N,M[,ClockIndex]) لازم است")
        P = mat("pulse2stateye", a[0], "P")[:, 0]
        N = int_pos("pulse2stateye", a[1], "N")
        M = int_pos("pulse2stateye", a[2], "M")
        if M < 2:
            err("pulse2stateye", "M دست‌کم ۲ باشد")
        clock = int_pos("pulse2stateye", a[3],
                        "ClockIndex") if len(a) == 4 else None
        levels = np.linspace(-1.0, 1.0, M)
        n_ui = int(math.ceil(len(P) / N))
        pad = np.zeros(n_ui * N)
        pad[:len(P)] = P
        C = pad.reshape(n_ui, N)
        # vertical bins: labelled guess (Hula-Hoop
        # binning undocumented); exact ISI distribution
        # per phase by enumeration/convolution
        vmax = float(np.sum(np.abs(C), axis=0).max())
        if vmax == 0:
            vmax = 1.0
        nb = 256
        vh = np.linspace(-vmax, vmax, nb)
        dv = vh[1] - vh[0]
        S = np.zeros((nb, N))
        S1 = np.zeros((nb, N, M))
        for r in range(N):
            cursors = C[:, r]
            main = int(np.argmax(np.abs(cursors)))
            isi = np.delete(cursors, main)
            isi = isi[np.abs(isi) > 0]
            # distribution of ISI sum over symbol levels
            dist = {0.0: 1.0}
            for c in isi:
                new = {}
                for v, p in dist.items():
                    for lev in levels:
                        key = round(v + lev * c, 12)
                        new[key] = new.get(key, 0.0) \
                            + p / M
                dist = new
                if len(dist) > 20000:
                    # bin-prune (labelled approximation)
                    binned = {}
                    for v, p in dist.items():
                        key = round(v / dv) * dv
                        binned[key] = binned.get(key, 0.0) + p
                    dist = binned
            for li, lev in enumerate(levels):
                for v, p in dist.items():
                    volt = lev * cursors[main] + v
                    k = int(round((volt + vmax)
                                  / (2 * vmax) * (nb - 1)))
                    if 0 <= k < nb:
                        S[k, r] += p / M
                        S1[k, r, li] += p / M
        th = row(np.arange(N) / N)
        if clock is not None:
            shift = (N // 2 - (clock - 1) % N) % N
            S = np.roll(S, shift, axis=1)
            S1 = np.roll(S1, shift, axis=1)
        requested = it._nout_stack[-1] \
            if getattr(it, "_nout_stack", None) else 1
        if requested == 0:
            draw_histogram("pulse2stateye", vh)
            return np.zeros((0, 0))
        return multi_out(it, [S, col(vh), th, S1])

    # ---------- D7 pulse2pda ----------
    def pulse2pda(it, a):
        if len(a) not in (3, 4):
            err("pulse2pda", "pulse2pda(P,N,M[,DC]) لازم است")
        P = mat("pulse2pda", a[0], "P")[:, 0].copy()
        N = int_pos("pulse2pda", a[1], "N")
        M = int_pos("pulse2pda", a[2], "M")
        if M < 2:
            err("pulse2pda", "M دست‌کم ۲ باشد")
        dc = bool(scalar("pulse2pda", a[3], "DC")) \
            if len(a) == 4 else False
        if not dc:
            P = P - P[0]
        n_ui = int(math.ceil(len(P) / N))
        pad = np.zeros(n_ui * N)
        pad[:len(P)] = P
        C = pad.reshape(n_ui, N)
        j0 = int(np.argmax(np.abs(C).max(axis=1)))
        main = C[j0]
        isi = np.sum(np.abs(C), axis=0) - np.abs(main)
        upper = main - isi * (2.0 / M)
        lower = -main + isi * (2.0 / M)
        E = np.column_stack([upper, lower])
        TH = row(np.arange(N) / N)
        # documented D: upper pattern of PDA eye limit;
        # worst-case symbol pattern at the phase of the
        # maximum upper eye (shape labelled guess)
        r = int(np.argmax(upper))
        levels = np.linspace(-1.0, 1.0, M)
        pattern = np.where(
            np.sign(C[:, r]) == np.sign(main[r]),
            levels[-1], levels[0])
        pattern[j0] = levels[-1] if main[r] >= 0 \
            else levels[0]
        return multi_out(it, [E, TH, col(pattern)])

    # ---------- jitter core (D1/D2/D8) ----------
    NV_KEYS = {"symbolthresholds", "referencethresholds",
               "sampleinterval", "symboltime", "plot",
               "debouncegain", "debouncehold", "delaytime",
               "sjfrequencies", "pastsymbols",
               "futuresymbols", "dcdreference", "binedges",
               "interval", "compare", "ddj", "isi", "dcd",
               "sj"}

    def parse_jitter_args(name, a):
        pos, nv = [], {}
        i = 0
        while i < len(a):
            t = text_of(a[i])
            if t is not None and \
                    t.strip().lower() in NV_KEYS:
                if i + 1 >= len(a):
                    err(name, f"مقدار {t} نیست")
                nv[t.strip().lower()] = a[i + 1]
                i += 2
            elif t is not None:
                err(name,
                    f"آرگومان نام-مقدار '{t}' مستند نیست")
            else:
                pos.append(a[i])
                i += 1
        return pos, nv

    def histogram_thresholds(y, count):
        """Documented histogram thresholds; Otsu split
        recursively (exact MathWorks heuristic
        unverified, labelled guess)."""
        if count <= 0:
            return np.array([])
        if count == 1:
            hist, edges = np.histogram(y, bins=64)
            centres = 0.5 * (edges[:-1] + edges[1:])
            best, best_var = centres[len(centres) // 2], -1
            total = hist.sum()
            for k in range(1, len(hist)):
                w0, w1 = hist[:k].sum(), hist[k:].sum()
                if w0 == 0 or w1 == 0:
                    continue
                m0 = np.sum(hist[:k] * centres[:k]) / w0
                m1 = np.sum(hist[k:] * centres[k:]) / w1
                var = w0 * w1 * (m0 - m1) ** 2 / total
                if var > best_var:
                    best_var, best = var, edges[k]
            return np.array([best])
        # PAM: evenly spaced between level clusters
        lo, hi = np.percentile(y, [5, 95])
        return np.linspace(lo, hi, count + 2)[1:-1] \
            if hi > lo else np.zeros(count)

    def edges_hysteresis(name, x, y, thresholds, gain,
                         hold, symbol_time):
        """D1: Schmitt-trigger edge detection.  Band
        half-width = gain * distance from threshold to
        nearer rail (labelled guess; documented equation
        is an image).  Hold: fraction of UI the modified
        threshold is held (documented)."""
        thresholds = np.sort(np.asarray(thresholds,
                                        dtype=float))
        level = int(np.sum(y[0] > thresholds))
        times, rising, origins, dests, idxs = \
            [], [], [], [], []
        hold_until = -np.inf
        for i in range(1, len(y)):
            for ti, thr in enumerate(thresholds):
                if level == ti and y[i] > thr:
                    band = gain * max(
                        min(thr - y.min(), y.max() - thr),
                        0.0)
                    if y[i] <= thr + band and \
                            x[i] < hold_until:
                        continue
                    if gain > 0 and y[i] <= thr + band:
                        # need crossing of modified thr
                        if not (y[i - 1] <= thr + band
                                < y[i]):
                            continue
                    frac = (thr - y[i - 1]) / \
                        (y[i] - y[i - 1]) \
                        if y[i] != y[i - 1] else 0.0
                    times.append(x[i - 1] + frac
                                 * (x[i] - x[i - 1]))
                    rising.append(True)
                    origins.append(level + 1)
                    dests.append(level + 2)
                    idxs.append(i - 1)
                    level += 1
                    if symbol_time:
                        hold_until = times[-1] \
                            + hold * symbol_time
                elif level == ti + 1 and y[i] < thr:
                    band = gain * max(
                        min(thr - y.min(), y.max() - thr),
                        0.0)
                    if gain > 0 and y[i] >= thr - band:
                        if not (y[i - 1] >= thr - band
                                > y[i]):
                            continue
                    frac = (thr - y[i - 1]) / \
                        (y[i] - y[i - 1]) \
                        if y[i] != y[i - 1] else 0.0
                    times.append(x[i - 1] + frac
                                 * (x[i] - x[i - 1]))
                    rising.append(False)
                    origins.append(level + 1)
                    dests.append(level)
                    idxs.append(i - 1)
                    level -= 1
                    if symbol_time:
                        hold_until = times[-1] \
                            + hold * symbol_time
        if not times:
            err(name, "گذر از آستانه در موج نیست")
        return (np.array(times), np.array(rising),
                np.array(origins), np.array(dests),
                np.array(idxs))

    def timing(name, a):
        pos, nv = parse_jitter_args(name, a)
        si = scalar(name, nv["sampleinterval"],
                    "SampleInterval", positive=True) \
            if "sampleinterval" in nv else None
        st = scalar(name, nv["symboltime"], "SymbolTime",
                    positive=True) \
            if "symboltime" in nv else None
        gain = scalar(name, nv["debouncegain"],
                      "DebounceGain") \
            if "debouncegain" in nv else 0.0
        hold = scalar(name, nv["debouncehold"],
                      "DebounceHold") \
            if "debouncehold" in nv else 0.0
        if not 0 <= gain <= 1:
            err(name, "DebounceGain در [0,1] باشد (مستند)")
        if not 0 <= hold <= 1:
            err(name, "DebounceHold در [0,1] باشد (مستند)")
        thr = vec(name, nv["symbolthresholds"],
                  "SymbolThresholds") \
            if "symbolthresholds" in nv else None
        ref = None
        # eyeDiagramSI as y (documented)
        if pos and object_class(pos[-1]) == "eyeDiagramSI" \
                and len(pos) <= 2:
            d = pos[-1].data[0][0]
            y = np.asarray(d["Waveform"], dtype=float) \
                .ravel()
            if y.size == 0:
                err(name, "موجی در eyeDiagramSI نیست")
            si = si or float(np.asarray(
                d["SampleInterval"], dtype=float).ravel()[0])
            st = st or float(np.asarray(
                d["SymbolTime"], dtype=float).ravel()[0])
            if thr is None:
                t0 = np.asarray(d["SymbolThresholds"],
                                dtype=float).ravel()
                thr = t0 if t0.size else None
            x = np.arange(len(y)) * si
            pos = []
        elif len(pos) == 4:
            x = vec(name, pos[0], "x")
            y = vec(name, pos[1], "y")
            ref = (vec(name, pos[2], "xr"),
                   vec(name, pos[3], "yr"))
        elif len(pos) == 2 and si is not None and \
                "symboltime" not in nv and \
                len(vec(name, pos[0], "y")) == \
                len(vec(name, pos[1], "yr")) and False:
            y = vec(name, pos[0], "y")
            yr = vec(name, pos[1], "yr")
            x = np.arange(len(y)) * si
            ref = (np.arange(len(yr)) * si, yr)
        elif len(pos) == 2:
            # (x,y) or (y,yr) with SampleInterval: x must
            # be monotonic time; heuristic of step 722
            # kept: SampleInterval + no SymbolTime means
            # reference form only if lengths equal and
            # first vector is not monotonic time-like
            first = vec(name, pos[0], "x")
            second = vec(name, pos[1], "y")
            if si is not None and st is None and \
                    len(first) == len(second) and \
                    not np.all(np.diff(first) > 0):
                y = first
                x = np.arange(len(y)) * si
                ref = (np.arange(len(second)) * si, second)
            else:
                x, y = first, second
        elif len(pos) == 1:
            if si is None:
                # documented: x alone is edge times
                et = vec(name, pos[0], "x")
                if st is None:
                    st = float(np.median(np.diff(et))) \
                        if len(et) > 1 else 1.0
                te = ((et / st + 0.5) % 1.0 - 0.5) * st
                return {"te": te, "et": et,
                        "rising": np.ones(len(et), bool),
                        "origin": np.ones(len(et), int),
                        "dest": np.full(len(et), 2),
                        "ref": et - te,
                        "sym": np.zeros(len(et), int),
                        "nv": nv, "st": st,
                        "levels": 2}
            y = vec(name, pos[0], "y")
            x = np.arange(len(y)) * si
        else:
            err(name, "صورت ورودی مستند نیست")
        if len(x) != len(y):
            err(name, "x و y هم‌طول باشند")
        if thr is None:
            thr = histogram_thresholds(y, 1)
        et, rising, origin, dest, idx = edges_hysteresis(
            name, x, y, thr, gain, hold, st)
        if ref is not None:
            xr, yr = ref
            rthr = vec(name, nv["referencethresholds"],
                       "ReferenceThresholds") \
                if "referencethresholds" in nv \
                else histogram_thresholds(yr, len(thr))
            rt, rrising, _, _, _ = edges_hysteresis(
                name, xr, yr, rthr, gain, hold, st)
            m = min(len(et), len(rt))
            et, rising, origin, dest, idx, rt = \
                et[:m], rising[:m], origin[:m], \
                dest[:m], idx[:m], rt[:m]
            te = et - rt
            delay = scalar(name, nv["delaytime"],
                           "Delaytime") \
                if "delaytime" in nv else 0.0
            te = te - delay
            ref_times = rt
            if st is None:
                st = float(np.median(np.diff(rt))) \
                    if len(rt) > 1 else 1.0
        else:
            if st is None:
                # D2 labelled guess: median edge spacing
                st = float(np.median(np.diff(et))) \
                    if len(et) > 1 else 1.0
                if st <= 0:
                    st = 1.0
            te = ((et / st + 0.5) % 1.0 - 0.5) * st
            ref_times = et - te
        sym_before = (origin - 1)[:len(et)]
        return {"te": te, "et": et, "rising": rising,
                "origin": origin, "dest": dest,
                "ref": ref_times, "sym": sym_before,
                "nv": nv, "st": st,
                "levels": len(thr) + 1}

    def rms(v):
        v = np.asarray(v, dtype=float)
        return float(np.sqrt(np.mean(v ** 2))) if len(v) \
            else 0.0

    def pkpk(v):
        v = np.asarray(v, dtype=float)
        return float(v.max() - v.min()) if len(v) else 0.0

    def dcd_parts(T):
        te = T["te"]
        odd, even = te[0::2], te[1::2]
        mo = float(np.mean(odd)) if len(odd) else 0.0
        me = float(np.mean(even)) if len(even) else mo
        seq = np.where(np.arange(len(te)) % 2 == 0, mo, me)
        return mo, me, seq

    def isi_parts(name, T):
        te, sym = T["te"], T["sym"]
        nv = T["nv"]
        past = int_pos(name, nv["pastsymbols"],
                       "PastSymbols") \
            if "pastsymbols" in nv else 3
        # documented FutureSymbols default
        future = int(scalar(name, nv["futuresymbols"],
                            "FutureSymbols")) \
            if "futuresymbols" in nv else \
            (0 if T["levels"] <= 2 else 1)
        delays = list(range(-past, 0)) + \
            list(range(1, future + 1))
        nlev = T["levels"]
        mean = np.zeros((nlev, len(delays)))
        var = np.zeros((nlev, len(delays)))
        seq = np.zeros(len(te))
        for j, d in enumerate(delays):
            shifted = np.full(len(te), -1)
            if d < 0:
                shifted[-d:] = sym[:d]
            else:
                shifted[:-d] = sym[d:]
            for lev in range(nlev):
                m = shifted == lev
                if np.any(m):
                    mean[lev, j] = np.mean(te[m])
                    var[lev, j] = np.var(te[m])
            centre = np.mean(mean[:, j])
            contrib = np.where(
                shifted >= 0,
                mean[np.maximum(shifted, 0), j] - centre,
                0.0)
            seq = seq + contrib
            mean[:, j] = mean[:, j] - centre
        return seq, mean, var, delays

    def sj_components(T, resid, count=1):
        t = T["et"]
        if len(t) < 8 or t[-1] <= t[0]:
            return [(0.0, 0.0, 0.0,
                     np.zeros_like(resid))]
        tu = np.linspace(t[0], t[-1], len(t))
        ru = np.interp(tu, t, resid)
        ru = ru - ru.mean()
        F = np.fft.rfft(ru)  # documented rectangular window
        freqs = np.fft.rfftfreq(len(ru), tu[1] - tu[0])
        if len(F) <= 1:
            return [(0.0, 0.0, 0.0, np.zeros_like(resid))]
        order = np.argsort(-np.abs(F[1:])) + 1
        comps = []
        used = []
        for k in order:
            if any(abs(k - u) <= 1 for u in used):
                continue
            used.append(k)
            f = freqs[k]
            A = np.column_stack(
                [np.cos(2 * np.pi * f * t),
                 np.sin(2 * np.pi * f * t),
                 np.ones(len(t))])
            coef, *_ = np.linalg.lstsq(A, resid,
                                       rcond=None)
            amp = float(np.hypot(coef[0], coef[1]))
            phase = float(np.arctan2(-coef[1], coef[0]))
            seq = amp * np.cos(2 * np.pi * f * t + phase)
            comps.append((amp, float(f), phase, seq))
            if len(comps) >= count:
                break
        return comps

    def decompose(name, T):
        te = T["te"]
        mo, me, dcd_seq = dcd_parts(T)
        isi_seq, imean, ivar, delays = isi_parts(name, T)
        ddj_seq = dcd_seq - np.mean(dcd_seq) + isi_seq
        count = int_pos(name, T["nv"]["sjfrequencies"],
                        "SJFrequencies") \
            if "sjfrequencies" in T["nv"] else 1
        comps = sj_components(
            T, te - np.mean(te) - ddj_seq, count)
        sj_seq = np.sum([c[3] for c in comps], axis=0)
        dj_seq = ddj_seq + sj_seq
        rj_seq = te - np.mean(te) - dj_seq
        return {"te": te, "mo": mo, "me": me,
                "dcd": dcd_seq, "isi": isi_seq,
                "imean": imean, "ivar": ivar,
                "delays": delays, "ddj": ddj_seq,
                "sj": sj_seq, "comps": comps,
                "sja": comps[0][0], "sjf": comps[0][1],
                "sjp": comps[0][2], "dj": dj_seq,
                "rj": rj_seq}

    def pdf_bins(name, T, seq):
        nv = T["nv"]
        if "binedges" in nv:
            be = vec(name, nv["binedges"], "BinEdges")
        else:
            n = len(seq)
            sd = np.std(seq)
            width = 3.5 * sd / max(n, 1) ** (1 / 3) / 2 \
                if sd > 0 else 1.0
            lo = seq.min() - width
            hi = seq.max() + width
            be = np.arange(lo, hi + width, width)
        counts, _ = np.histogram(seq, bins=be)
        widths = np.diff(be)
        pdf = counts / max(len(seq), 1) / widths
        return pdf, be

    def corr_struct(name, T, metric, mean, var, seq,
                    symbol_index):
        pdf, be = pdf_bins(name, T, seq)
        fields = ["Metric", "Mean", "Variance", "PDF",
                  "BinEdges", "SymbolIndex"]
        d = {"Metric": metric,
             "Mean": np.asarray(mean, dtype=float),
             "Variance": np.asarray(var, dtype=float),
             "PDF": row(pdf), "BinEdges": row(be),
             "SymbolIndex": row(symbol_index)}
        return StructArray(fields, [[d]])

    def maybe_plot(name, T, seq):
        if "plot" in T["nv"] and truthy(name,
                                        T["nv"]["plot"]):
            draw_histogram(name, seq)

    def timing_error(it, a):
        T = timing("timingError", a)
        te = T["te"]
        nlev = T["levels"]
        cells = []
        for o in range(1, nlev + 1):
            row_cells = []
            for dst in range(1, nlev + 1):
                m = (T["origin"] == o) & (T["dest"] == dst)
                row_cells.append(col(te[m]))
            cells.append(row_cells)
        tes = CellArray(cells)
        index = np.column_stack(
            [T["origin"], T["dest"],
             np.arange(1, len(te) + 1)])
        maybe_plot("timingError", T, te)
        return multi_out(it, [col(te), tes, index,
                              col(T["ref"])])

    def time_interval_error(it, a):
        T = timing("timeIntervalError", a)
        interval = int_pos("timeIntervalError",
                           T["nv"]["interval"],
                           "Interval") \
            if "interval" in T["nv"] else 1
        te = T["te"]
        if len(te) <= interval:
            err("timeIntervalError",
                "لبه‌ها از Interval کمترند")
        tie = te[interval:] - te[:-interval]
        tes = CellArray([[col(tie)]])
        index = np.column_stack(
            [np.ones(len(tie)), np.ones(len(tie)),
             np.arange(1, len(tie) + 1)])
        maybe_plot("timeIntervalError", T, tie)
        return multi_out(it, [col(tie), tes, index])

    def jitter_total(it, a):
        T = timing("jitterTotal", a)
        pdf, be = pdf_bins("jitterTotal", T, T["te"])
        maybe_plot("jitterTotal", T, T["te"])
        return multi_out(
            it, [sc(rms(T["te"] - T["te"].mean())),
                 sc(pkpk(T["te"])), row(pdf), row(be)])

    def jitter_duty_cycle(it, a):
        T = timing("jitterDutyCycle", a)
        D = decompose("jitterDutyCycle", T)
        seq = D["dcd"] - np.mean(D["dcd"])
        c = corr_struct(
            "jitterDutyCycle", T, "DCD",
            col([D["mo"], D["me"]]),
            col([np.var(T["te"][0::2]),
                 np.var(T["te"][1::2])
                 if len(T["te"]) > 1 else 0.0]),
            seq, [1, 2])
        maybe_plot("jitterDutyCycle", T, seq)
        return multi_out(it, [sc(rms(seq)),
                              sc(abs(D["mo"] - D["me"])), c])

    def jitter_intersymbol(it, a):
        T = timing("jitterIntersymbol", a)
        D = decompose("jitterIntersymbol", T)
        c = corr_struct("jitterIntersymbol", T, "ISI",
                        D["imean"], D["ivar"], D["isi"],
                        D["delays"])
        maybe_plot("jitterIntersymbol", T, D["isi"])
        return multi_out(it, [sc(rms(D["isi"])),
                              sc(pkpk(D["isi"])), c])

    def jitter_data_dependent(it, a):
        T = timing("jitterDataDependent", a)
        D = decompose("jitterDataDependent", T)
        pdf, be = pdf_bins("jitterDataDependent", T,
                           D["ddj"])
        maybe_plot("jitterDataDependent", T, D["ddj"])
        return multi_out(it, [sc(rms(D["ddj"])),
                              sc(pkpk(D["ddj"])),
                              row(pdf), row(be)])

    def sj_outputs(it, name, a):
        T = timing(name, a)
        D = decompose(name, T)
        maybe_plot(name, T, D["sj"])
        amps = row([c[0] for c in D["comps"]])
        freqs = row([c[1] for c in D["comps"]])
        phases = row([c[2] for c in D["comps"]])
        if len(D["comps"]) == 1:
            amps, freqs, phases = sc(amps[0, 0]), \
                sc(freqs[0, 0]), sc(phases[0, 0])
        return multi_out(it, [amps, freqs, phases])

    def jitter_sinusoidal(it, a):
        return sj_outputs(it, "jitterSinusoidal", a)

    def jitter_periodic(it, a):
        # documented [aPJ,fPJ,pPJ], harmonics included
        # in the periodic trend (model labelled guess)
        return sj_outputs(it, "jitterPeriodic", a)

    def jitter_deterministic(it, a):
        T = timing("jitterDeterministic", a)
        D = decompose("jitterDeterministic", T)
        pdf, be = pdf_bins("jitterDeterministic", T,
                           D["dj"])
        maybe_plot("jitterDeterministic", T, D["dj"])
        return multi_out(it, [sc(rms(D["dj"])),
                              sc(pkpk(D["dj"])),
                              row(pdf), row(be)])

    def jitter_random(it, a):
        T = timing("jitterRandom", a)
        D = decompose("jitterRandom", T)
        pdf, be = pdf_bins("jitterRandom", T, D["rj"])
        maybe_plot("jitterRandom", T, D["rj"])
        return multi_out(it, [sc(rms(D["rj"])), row(pdf),
                              row(be)])

    def jitter(it, a):
        T = timing("jitter", a)
        D = decompose("jitter", T)
        te = T["te"]
        fields = ["TJrms", "TJpkpk", "RJrms", "DJrms",
                  "DJpkpk", "SJa", "SJf", "SJp", "DDJrms",
                  "DDJpkpk", "DCDrms", "DCDpkpk", "ISIrms",
                  "ISIpkpk"]
        dcd_seq = D["dcd"] - np.mean(D["dcd"])
        vals = [rms(te - te.mean()), pkpk(te),
                rms(D["rj"]), rms(D["dj"]), pkpk(D["dj"]),
                D["sja"], D["sjf"], D["sjp"],
                rms(D["ddj"]), pkpk(D["ddj"]),
                rms(dcd_seq), abs(D["mo"] - D["me"]),
                rms(D["isi"]), pkpk(D["isi"])]
        maybe_plot("jitter", T, te)
        return StructArray(
            fields, [[{f: sc(v)
                       for f, v in zip(fields, vals)}]])

    # ---------- class identity / assignment ----------
    def class725(it, a):
        if a:
            oc = object_class(a[0])
            if oc:
                return oc
        return ORIG["class"](it, a)

    def isa725(it, a):
        if len(a) == 2:
            oc = object_class(a[0])
            name = text_of(a[1])
            if oc and name is not None:
                return np.array([[name.strip() == oc]],
                                dtype=bool)
        return ORIG["isa"](it, a)

    def isobject725(it, a):
        if a and object_class(a[0]):
            return np.array([[True]], dtype=bool)
        return ORIG["isobject"](it, a)

    def properties725(it, a):
        if len(a) == 1:
            oc = object_class(a[0])
            if oc is None:
                t = text_of(a[0])
                if t is not None and t.strip() in (
                        "eyeMask", "eyeDiagramSI",
                        "eyeContour", "polyshape"):
                    oc = t.strip()
            if oc:
                fields = {"eyeMask": MASK_FIELDS,
                          "polyshape": SHAPE_FIELDS,
                          "eyeDiagramSI": EYE_FIELDS,
                          "eyeContour": CONTOUR_FIELDS}[oc]
                return CellArray([[f] for f in fields])
        return ORIG["properties"](it, a)

    def assign_hook(value, prop, val):
        oc = object_class(value)
        if oc is None:
            if PREV_ASSIGN is not None:
                return PREV_ASSIGN(value, prop, val)
            return None
        out = copy.deepcopy(value)
        d = out.data[0][0]
        if oc == "eyeMask":
            if prop == "Position":
                v = vec("eyeMask", val, "Position")
                if len(v) != 2:
                    err("eyeMask", "Position بردار ۲تایی باشد")
                d["Position"] = row(v)
            elif prop in ("w1", "w2", "h", "Width",
                          "Height", "Width2"):
                x = scalar("eyeMask", val, prop,
                           positive=True)
                key = {"Width": "w1", "Height": "h",
                       "Width2": "w2"}.get(prop, prop)
                d[key] = sc(x)
                d[{"w1": "Width", "h": "Height",
                   "w2": "Width2"}[key]] = sc(x)
                # rebuild shape for rectangle-like masks
                w1 = float(d["w1"].ravel()[0])
                w2 = float(d["w2"].ravel()[0])
                h = float(d["h"].ravel()[0])
                n = len(np.asarray(
                    d["Shape"].data[0][0]["X"]).ravel())
                if n == 4:
                    d["Shape"] = shape_struct(
                        [-w1 / 2, -w1 / 2, w1 / 2, w1 / 2],
                        [-h / 2, h / 2, h / 2, -h / 2])
                elif n == 6:
                    d["Shape"] = shape_struct(
                        [-w1 / 2, -w2 / 2, w2 / 2, w1 / 2,
                         w2 / 2, -w2 / 2],
                        [0, h / 2, h / 2, 0, -h / 2,
                         -h / 2])
            elif prop in ("OptimizeTime", "TimeUnit",
                          "FileName"):
                t = text_of(val)
                if t is None:
                    err("eyeMask", f"{prop} متن باشد")
                if prop == "OptimizeTime" and \
                        t.strip() not in ("off",
                                          "HeightMargin",
                                          "WidthMargin"):
                    err("eyeMask",
                        "OptimizeTime یکی از off و "
                        "HeightMargin و WidthMargin باشد")
                if prop == "TimeUnit" and t.strip() not in (
                        "UI", "Seconds", "Samples",
                        "seconds", "samples"):
                    err("eyeMask",
                        "TimeUnit یکی از UI و seconds و "
                        "samples باشد")
                d[prop] = t.strip()
            elif prop in ("UpperLimit", "LowerLimit"):
                d[prop] = sc(scalar("eyeMask", val, prop))
            elif prop == "Shape":
                if object_class(val) != "polyshape":
                    err("eyeMask", "Shape از نوع polyshape باشد")
                d["Shape"] = copy.deepcopy(val)
            elif prop == "UserData":
                d["UserData"] = copy.deepcopy(val)
            else:
                err("eyeMask",
                    f"ویژگی '{prop}' مستند نیست")
            return out
        if oc == "eyeDiagramSI":
            set_eye_prop(d, prop, val)
            return out
        if oc == "eyeContour":
            if prop == "SER":
                x = scalar("eyeContour", val, "SER")
                if not 0 <= x < 1:
                    err("eyeContour", "SER در [0,1) باشد")
                d["SER"] = sc(x)
            elif prop == "Extrapolation":
                t = text_of(val)
                if t is None:
                    err("eyeContour",
                        "Extrapolation متن باشد")
                d["Extrapolation"] = t.strip()
            else:
                err("eyeContour",
                    f"ویژگی '{prop}' مستند نیست")
            return out
        err(oc, f"ویژگی '{prop}' فقط‌خواندنی است")

    _mr._HANDLE_STRUCT_ASSIGN_HOOK = assign_hook

    def margin725(it, a):
        if len(a) >= 2 and object_class(a[0]) == "eyeMask":
            mask = a[0].data[0][0]
            y, st, si, sps, thr = eye_data("margin", a[1])
            heights, _, _ = phase_heights(y, sps, thr)
            h_eye = float(np.nanmax(heights))
            w_eye = float(np.sum(heights > 0)) * si / st
            w1 = float(mask["w1"].ravel()[0])
            h = float(mask["h"].ravel()[0])
            # labelled guess: [width height] margins,
            # half the slack on each side
            return row([(w_eye - w1) / 2,
                        (h_eye - h) / 2])
        return ORIG["margin"](it, a)

    def plot725(it, a):
        if a and object_class(a[0]) in (
                "eyeMask", "eyeDiagramSI", "eyeContour"):
            FIGURES[0] += 1
            try:
                ORIG["figure"](None, [])
                if object_class(a[0]) == "eyeMask":
                    sh = a[0].data[0][0]["Shape"] \
                        .data[0][0]
                    ORIG["plot"](it, [sh["X"], sh["Y"]])
                else:
                    y = np.asarray(
                        unwrap_eye("plot", a[0])["Waveform"],
                        dtype=float).ravel()
                    ORIG["histogram"](None, [row(y)])
            except Exception:
                pass
            return np.zeros((0, 0))
        return ORIG["plot"](it, a)

    def findall725(it, a):
        # documented graphics query, figure subset
        want_figure = False
        for v in a:
            t = text_of(v)
            if t is not None and t.strip().lower() == \
                    "figure":
                want_figure = True
        if want_figure and FIGURES[0] > 0:
            return row(np.arange(1, FIGURES[0] + 1))
        return np.zeros((1, 0))

    HELP_NEW = {
        "pulse2stateye": (
            "[S,VH,TH] = pulse2stateye(P,N,M)\n"
            "چشم آماری از پاسخ پالس با توزیع دقیق ISI؛ "
            "بین‌بندی حدس برچسب‌خورده است.\n"
            "مثال: [S,VH,TH]=pulse2stateye([0;1;0;0],2,2);"
            " s=sum(sum(S));"),
        "eyeDiagramSI": (
            "eye = eyeDiagramSI(data,'SymbolTime',t,"
            "'SampleInterval',s)\n"
            "شیء نمودار چشم از دادهٔ حوزهٔ زمان.\n"
            "مثال: eye=eyeDiagramSI([-1 -1 1 1 -1 -1 1 1],"
            "'SymbolTime',4,'SampleInterval',1,"
            "'SymbolThresholds',0); s=eye.SymbolTime;"),
        "eyeContour": (
            "c = eyeContour(eyeObj,'SER',1e-3)\n"
            "کانتور چشم در نرخ خطای نماد داده‌شده.\n"
            "مثال: eye=eyeDiagramSI([-1 -1 1 1 -1 -1 1 1],"
            "'SymbolTime',4,'SampleInterval',1,"
            "'SymbolThresholds',0); c=eyeContour(eye);"
            " s=c.SER;"),
        "findall": (
            "h = findall(0,'type','figure')\n"
            "دسته‌های گرافیکی؛ زیرمجموعهٔ figure.\n"
            "مثال: s=numel(findall(0,'type','figure'));"),
    }
    EYE_EXAMPLE = (
        "eye=eyeDiagramSI([-1 -1 -1 1 1 1 -1 -1 -1 1 1 1],"
        "'SymbolTime',3,'SampleInterval',1,"
        "'SymbolThresholds',0); ")
    for nm, desc in (
            ("eyeHeight", "ارتفاع عمودی چشم"),
            ("eyeWidth", "پهنای افقی چشم"),
            ("eyeArea", "مساحت چشم"),
            ("eyeAmplitude", "دامنهٔ چشم"),
            ("eyeLevels", "آمار ترازهای نماد"),
            ("eyeCrossing", "نقاط گذر چشم"),
            ("eyeCenter", "نقطهٔ مرکز چشم"),
            ("eyeLinearity", "خطی‌بودن چشم"),
            ("com", "حاشیهٔ عملکرد کانال"),
            ("vec", "بسته‌شدن عمودی چشم"),
            ("upperContour", "کانتور بالای چشم"),
            ("lowerContour", "کانتور پایین چشم"),
            ("closedContour", "کانتور بستهٔ چشم")):
        if nm in ("upperContour", "lowerContour",
                  "closedContour", "eyeCrossing",
                  "eyeCenter"):
            HELP_NEW[nm] = (
                f"[time,amp] = {nm}(obj)\n{desc}.\n"
                f"مثال: {EYE_EXAMPLE}[t,a]={nm}(eye);"
                " s=numel(t);")
        elif nm == "eyeLevels":
            HELP_NEW[nm] = (
                f"L = {nm}(obj)\n{desc}؛ [میانگین انحراف] "
                "هر تراز (حدس برچسب‌خورده).\n"
                f"مثال: {EYE_EXAMPLE}L={nm}(eye);"
                " s=L(2,1);")
        elif nm in ("eyeHeight", "eyeWidth"):
            HELP_NEW[nm] = (
                f"[v,t] = {nm}(obj)\n{desc}.\n"
                f"مثال: {EYE_EXAMPLE}s={nm}(eye);")
        else:
            HELP_NEW[nm] = (
                f"v = {nm}(obj)\n{desc}.\n"
                f"مثال: {EYE_EXAMPLE}s={nm}(eye);")

    FNS_NEW = {
        "pulse2stateye": pulse2stateye,
        "eyeDiagramSI": eye_diagram_si,
        "eyeContour": eye_contour,
        "eyeHeight": eye_height,
        "eyeWidth": eye_width,
        "eyeArea": eye_area,
        "eyeAmplitude": eye_amplitude,
        "eyeLevels": eye_levels,
        "eyeCrossing": eye_crossing,
        "eyeCenter": eye_center,
        "eyeLinearity": eye_linearity,
        "com": eye_com,
        "vec": eye_vec,
        "upperContour": contour_side("upperContour", True),
        "lowerContour": contour_side("lowerContour",
                                     False),
        "closedContour": closed_contour,
        "findall": findall725,
    }
    ARITY_NEW = {"pulse2stateye": (-1, 4),
                 "eyeHeight": (-1, 2), "eyeWidth": (-1, 2),
                 "eyeCrossing": (-1, 2),
                 "eyeCenter": (-1, 2),
                 "upperContour": (-1, 2),
                 "lowerContour": (-1, 2),
                 "closedContour": (-1, 2)}
    OVERRIDES = {
        "timingError": timing_error,
        "timeIntervalError": time_interval_error,
        "jitterTotal": jitter_total,
        "jitterDutyCycle": jitter_duty_cycle,
        "jitterIntersymbol": jitter_intersymbol,
        "jitterDataDependent": jitter_data_dependent,
        "jitterSinusoidal": jitter_sinusoidal,
        "jitterPeriodic": jitter_periodic,
        "jitterDeterministic": jitter_deterministic,
        "jitterRandom": jitter_random,
        "jitter": jitter,
        "pulse2pda": pulse2pda,
        "eyeMask": eye_mask,
        "eyeMaskRectangle": eye_mask_rectangle,
        "eyeMaskDiamond": eye_mask_diamond,
        "eyeMaskHexagon": eye_mask_hexagon,
        "class": class725,
        "isa": isa725,
        "isobject": isobject725,
        "properties": properties725,
        "margin": margin725,
        "plot": plot725,
    }
    S = {}
    for nm, fn in OVERRIDES.items():
        arity = (-1, 3) if nm == "jitterPeriodic" \
            else _mr.BUILTIN_ARITY[nm]
        S[nm] = (fn, _mr.BUILTIN_HELP[nm], arity, cat)
    for nm, fn in FNS_NEW.items():
        S[nm] = (fn, HELP_NEW[nm],
                 ARITY_NEW.get(nm, (-1, 1)), cat)
    return S
