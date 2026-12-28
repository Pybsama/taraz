# -*- coding: utf-8 -*-
"""گام ۶۳۷ — سازگاری WLAN: نقص‌های D1 تا D8 گام ۶۳۴.

D1: ویژگی‌های مستند بیشتر پیکربندی‌ها (HT
NumExtensionStreams و AggregatedMPDU و
RecommendSmoothing؛ VHT NumUsers و APEPLength و
GroupID=63 و PartialAID=275 مستند؛ HE ExtendedRange و
Upper106ToneRU؛ SpatialMappingMatrix و CyclicShifts
همه) و پیش‌فرض‌های EHT هم‌تراز wlanEHTMUConfig مستند
(GuardInterval=3.2 و EHTLTFType=4). شیء wlanEHTSUConfig
در MathWorks نیست و سنجاق می‌ماند.
D2: برنامهٔ تن دقیق VHT160 (آغاز ‎-250 و پایلوت‌های
مستند) و HE/EHT ‏20 تا 160 (محدوده و پایلوت‌های
802.11ax/be) و اصلاح لبهٔ VHT80/HE20؛ فیلدهای
ActiveFrequencyIndices و ActiveFFTIndices و CPLength و
SampleRate افزوده شد؛ قرارداد موقعیتی DataIndices
MathWorks سنجاق است.
D3: L-STF/L-LTF در CBW40/80/160 با تکثیر دنبالهٔ
میراثی در هر زیرکانال ۲۰ مگاهرتزی و OversamplingFactor
صحیح؛ چرخش فاز زیرکانال و CSD آنتن‌ها سنجاق است.
D4: NormalizationFactor (تقسیم LLR)؛ تقریب دقیق
MathWorks وارسی نشده و LLR دقیق می‌ماند.
D5: wlanBCCDecode با decType و نرخ عددی و چندستونی و
tracebackDepth واقعی (ردیابی لغزان) و
TerminationMethod ‏Truncated/Terminated؛ رمزگذاری نیز
نرخ عددی و چندستونی.
D6: Windowing کسینوس‌برافراشته با هم‌پوشانی در CP
(طول ثابت، دمدولاسیون دقیق) و ورودی چندآنتنهٔ سه‌بعدی.
D7: گیرنده‌ها در CBW20 تا 160 و صورت مستند cbw رشته‌ای
و corrOffset؛ الگوریتم دقیق MathWorks بازتولید نشده.
D8: شاخص میدان HE SU و دادهٔ LDPC و L-SIG برای
HT/VHT/HE از فرمول طول مدت و بیت smoothing و
aggregation و extension از ویژگی‌ها؛ میدان EHT و HE-PE
سنجاق می‌ماند.
بیست‌ویک override و هیچ نام تازه؛ mr.py دست نخورد.
صورت‌های بی‌محرک تا حد امکان به نسخهٔ ۶۳۴ سپرده
می‌شوند، جز برنامهٔ تن اصلاح‌شده که در مدولاسیون نیز
اعمال است.
"""

import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    CellArray = H["CellArray"]
    StructArray = H["StructArray"]
    StringArray = H["StringArray"]
    SparseArray = H["SparseArray"]

    import mr as _mr

    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    ORIG_CAT = {}
    for _t, _ns in _mr._HELP_CATEGORIES:
        for _n in _ns:
            ORIG_CAT[_n] = _t
    CAT = "WLAN"
    S = {}

    def override(name, fn, note, arity=None):
        help_text = ORIG_HELP.get(name, name)
        if "مثال:" in help_text:
            head, tail = help_text.split("مثال:", 1)
            help_text = (head.rstrip() + "\nگام ۶۳۷: " + note
                         + "\nمثال:" + tail)
        else:
            help_text = help_text + "\nگام ۶۳۷: " + note
        S[name] = (fn, help_text,
                   ORIG_ARITY.get(name, (-1, 1))
                   if arity is None else arity,
                   ORIG_CAT.get(name, CAT))

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def call_orig(name, it, args):
        return ORIG[name](it, list(args))

    # ---------- helpers (mirroring ext_fuzz634) ----------
    def struct(d):
        return StructArray(list(d.keys()), [[dict(d)]])

    def is_empty(v):
        return isinstance(v, np.ndarray) and v.size == 0

    def arr(name, v, what="ورودی", cx=False):
        if isinstance(v, SparseArray):
            v = v.full()
        if text_of(v) is not None or isinstance(
                v, (CellArray, StructArray, StringArray)):
            err(name, f"{what} آرایهٔ عددی است")
        try:
            a = np.asarray(as_array(v),
                           dtype=complex if cx else float)
        except Exception:
            err(name, f"{what} آرایهٔ عددی است")
        if a.ndim == 0:
            a = a.reshape(1, 1)
        if not np.all(np.isfinite(a)):
            err(name, f"{what} آرایهٔ عددی متناهی است")
        return a

    def mat(name, v, what="ورودی", cx=False):
        a = arr(name, v, what, cx)
        if a.ndim != 2:
            err(name, f"{what} ماتریس است")
        return a

    def scalar(name, v, what="ورودی"):
        a = mat(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر است")
        return float(a.ravel()[0])

    def iscal(name, v, what, lo=None, hi=None):
        x = scalar(name, v, what)
        if x != int(x) or (lo is not None and x < lo) \
                or (hi is not None and x > hi):
            err(name, f"{what} عدد صحیح در بازهٔ مجاز است")
        return int(x)

    def one(x):
        return np.array([[float(x)]])

    def nv(name, args, allowed):
        out = {}
        if len(args) % 2:
            err(name, "جفت‌های نام-مقدار لازم است")
        for i in range(0, len(args), 2):
            k = text_of(args[i])
            match = [x for x in allowed
                     if k is not None
                     and x.lower() == k.strip().lower()]
            if not match:
                err(name, f"گزینهٔ ناشناخته: {k}")
            out[match[0]] = args[i + 1]
        return out

    def text_arg(name, v, what):
        t = text_of(v)
        if t is None:
            err(name, f"{what} رشته است")
        return t.strip()

    CFG_TYPES = ("wlanNonHTConfig", "wlanHTConfig",
                 "wlanVHTConfig", "wlanHESUConfig",
                 "wlanEHTSUConfig")

    def type_of(v):
        if isinstance(v, StructArray) and v.shape == (1, 1):
            return v.data[0][0].get("Type")
        return None

    def fields(name, v):
        if type_of(v) not in CFG_TYPES:
            err(name, "شیء پیکربندی WLAN لازم است")
        return v.data[0][0]

    def fnum(d, key, default=None):
        v = d.get(key, default)
        if v is None or is_empty(v):
            return default
        if isinstance(v, (int, float)):
            return float(v)
        a = np.asarray(as_array(v), dtype=float)
        return float(a.ravel()[0]) if a.size else default

    def ftext(d, key, default=None):
        v = d.get(key, default)
        if v is None:
            return default
        t = text_of(v)
        return t.strip() if t is not None else v

    MCS_TABLE = [(1, 1 / 2), (2, 1 / 2), (2, 3 / 4),
                 (4, 1 / 2), (4, 3 / 4), (6, 2 / 3),
                 (6, 3 / 4), (6, 5 / 6), (8, 3 / 4),
                 (8, 5 / 6), (10, 3 / 4), (10, 5 / 6),
                 (12, 3 / 4), (12, 5 / 6)]

    # ---------- D2: exact tone plans ----------
    def _seg(lo, hi, excl):
        return [k for k in range(lo, hi + 1)
                if k not in excl]

    def tone_plan(kind, cbw):
        """(FFTLength, occupied, pilots), relative
        subcarrier numbers.  VHT160 ranges/pilots and
        HE/EHT 20-160 RU tone plans per IEEE 802.11;
        VHT80/HE20 edges -122..-2, 2..122 (HE20 DC
        nulls -1,0,1 give the same occupied set)."""
        if kind == "wlanNonHTConfig":
            return 64, _seg(-26, 26, {0}), [-21, -7, 7, 21]
        if kind in ("wlanHTConfig", "wlanVHTConfig"):
            if cbw == 20:
                return 64, _seg(-28, 28, {0}), \
                    [-21, -7, 7, 21]
            if cbw == 40:
                return 128, _seg(-58, 58, {-1, 0, 1}), \
                    [-53, -25, -11, 11, 25, 53]
            if cbw == 80:
                return 256, _seg(-122, 122, {-1, 0, 1}), \
                    [-103, -75, -39, -11, 11, 39, 75, 103]
            if cbw == 160:
                occ = (_seg(-250, -130, set())
                       + _seg(-126, -6, set())
                       + _seg(6, 126, set())
                       + _seg(130, 250, set()))
                pmag = [25, 53, 89, 117, 139, 167,
                        203, 231]
                return 512, occ, \
                    [-p for p in reversed(pmag)] + pmag
            return None
        # HE / EHT
        if cbw == 20:
            return 256, _seg(-122, 122, {-1, 0, 1}), \
                [-116, -90, -48, -22, 22, 48, 90, 116]
        if cbw == 40:
            pmag = [10, 36, 78, 104, 144, 170, 212, 238]
            return 512, _seg(-244, 244, {-2, -1, 0, 1, 2}), \
                [-p for p in reversed(pmag)] + pmag
        if cbw == 80:
            pmag = [18, 86, 152, 220, 266, 334, 400, 468]
            return 1024, \
                _seg(-500, 500, {-2, -1, 0, 1, 2}), \
                [-p for p in reversed(pmag)] + pmag
        if cbw == 160:
            _, occ80, pil80 = tone_plan(kind, 80)
            occ = [k - 512 for k in occ80] \
                + [k + 512 for k in occ80]
            pil = [k - 512 for k in pil80] \
                + [k + 512 for k in pil80]
            return 2048, occ, pil
        return None

    CBW_OK = {
        "wlanNonHTConfig": (5, 10, 20),
        "wlanHTConfig": (20, 40),
        "wlanVHTConfig": (20, 40, 80, 160),
        "wlanHESUConfig": (20, 40, 80, 160),
        "wlanEHTSUConfig": (20, 40, 80, 160),
    }
    MCS_MAX = {"wlanNonHTConfig": 7, "wlanHTConfig": 76,
               "wlanVHTConfig": 9, "wlanHESUConfig": 11,
               "wlanEHTSUConfig": 13}

    def cfg_params(name, v):
        d = fields(name, v)
        kind = d["Type"]
        cbw_txt = str(ftext(d, "ChannelBandwidth",
                            "CBW20")).upper().replace(" ", "")
        if not cbw_txt.startswith("CBW") or \
                not cbw_txt[3:].isdigit():
            err(name, "ChannelBandwidth صورت CBW<n> است")
        cbw = int(cbw_txt[3:])
        if cbw not in CBW_OK[kind]:
            err(name, f"ChannelBandwidth برای {kind} نامعتبر")
        plan = tone_plan(kind, cbw)
        if plan is None:
            err(name, "برنامهٔ تن این پهنای باند نیست")
        fft, occ, pilots = plan
        mcs = int(fnum(d, "MCS", 0))
        if not 0 <= mcs <= MCS_MAX[kind]:
            err(name, f"MCS در [0,{MCS_MAX[kind]}] است")
        gi = ftext(d, "GuardInterval", "Long")
        if not isinstance(gi, str):
            gi = float(np.asarray(as_array(gi),
                                  dtype=float).ravel()[0])
        coding = str(ftext(d, "ChannelCoding",
                           "BCC")).upper()
        if coding not in ("BCC", "LDPC"):
            err(name, "ChannelCoding یکی از BCC/LDPC است")
        return {
            "kind": kind, "cbw": cbw, "fft": fft,
            "sr": cbw * 1e6, "occ": occ, "pilots": pilots,
            "mcs": mcs, "gi": gi, "coding": coding,
            "ntx": int(fnum(d, "NumTransmitAntennas", 1)),
            "nsts": int(fnum(d, "NumSpaceTimeStreams", 1)),
            "psdu": int(fnum(d, "PSDULength",
                             fnum(d, "APEPLength", 1024))),
            "apep": int(fnum(d, "APEPLength",
                             fnum(d, "PSDULength", 1024))),
            "d": d,
        }

    def cp_default(p):
        if p["kind"] in ("wlanHESUConfig",
                         "wlanEHTSUConfig"):
            return int(round(p["sr"]
                             * float(p["gi"]) * 1e-6))
        if str(p["gi"]).title() == "Short":
            return p["fft"] // 8
        return p["fft"] // 4

    # ---------- D1: config properties ----------
    EXTRA = {
        "wlanNonHTConfig": {
            "Modulation": "OFDM",
            "CyclicShifts": np.zeros((0, 0)),
        },
        "wlanHTConfig": {
            "NumExtensionStreams": one(0),
            "SpatialMappingMatrix": np.zeros((0, 0)),
            "AggregatedMPDU": one(0),
            "RecommendSmoothing": one(1),
            "CyclicShifts": np.zeros((0, 0)),
        },
        "wlanVHTConfig": {
            "NumUsers": one(1),
            "UserPositions": np.zeros((0, 0)),
            "SpatialMappingMatrix": np.zeros((0, 0)),
            "APEPLength": one(1024),
            "CyclicShifts": np.zeros((0, 0)),
        },
        "wlanHESUConfig": {
            "ExtendedRange": one(0),
            "Upper106ToneRU": one(0),
            "SpatialMappingMatrix": np.zeros((0, 0)),
            "CyclicShifts": np.zeros((0, 0)),
        },
        "wlanEHTSUConfig": {
            "SpatialMappingMatrix": np.zeros((0, 0)),
            "CyclicShifts": np.zeros((0, 0)),
        },
    }

    def _check_range(name, d, key, lo, hi):
        if key in d:
            v = fnum(d, key)
            if v is None or v != int(v) \
                    or not lo <= v <= hi:
                err(name, f"{key} عدد صحیح در "
                          f"[{lo},{hi}] است")

    def make_config(name, kind):
        def fn(it, a):
            base = call_orig(name, it, [])
            d = dict(base.data[0][0])
            d.update(EXTRA[kind])
            if kind == "wlanVHTConfig":
                # documented defaults (MathWorks example)
                d["GroupID"] = one(63)
                d["PartialAID"] = one(275)
            if kind == "wlanEHTSUConfig":
                # wlanEHTMUConfig documented defaults
                d["GuardInterval"] = one(3.2)
                d["EHTLTFType"] = one(4)
            opts = nv(name, list(a),
                      [k for k in d if k != "Type"]) \
                if a else {}
            for k, v in opts.items():
                d[k] = v
            if kind == "wlanVHTConfig":
                if "APEPLength" in opts \
                        and "PSDULength" not in opts:
                    d["PSDULength"] = opts["APEPLength"]
                if "PSDULength" in opts \
                        and "APEPLength" not in opts:
                    d["APEPLength"] = opts["PSDULength"]
            # validate core through the 634 contract
            core = {k: v for k, v in opts.items()
                    if k in base.data[0][0]}
            if core:
                flat = []
                for k, v in core.items():
                    flat += [k, v]
                call_orig(name, it, flat)
            p = cfg_params(name, struct(d))
            if p["ntx"] < 1 or p["nsts"] < 1:
                err(name, "شمار آنتن/جریان مثبت است")
            if p["psdu"] < 0 or p["apep"] < 0:
                err(name, "طول PSDU/APEP نامنفی است")
            if "SpatialMapping" in d:
                sm = str(ftext(d, "SpatialMapping")).title()
                if sm not in ("Direct", "Hadamard",
                              "Fourier", "Custom"):
                    err(name, "SpatialMapping یکی از "
                              "Direct/Hadamard/Fourier/"
                              "Custom است")
                d["SpatialMapping"] = sm
            if kind == "wlanNonHTConfig":
                mod = str(ftext(d, "Modulation")).upper()
                if mod not in ("OFDM", "DSSS"):
                    err(name, "Modulation یکی از "
                              "OFDM/DSSS است")
                d["Modulation"] = mod
            _check_range(name, d, "NumExtensionStreams",
                         0, 3)
            _check_range(name, d, "NumUsers", 1, 4)
            _check_range(name, d, "AggregatedMPDU", 0, 1)
            _check_range(name, d, "RecommendSmoothing",
                         0, 1)
            _check_range(name, d, "ExtendedRange", 0, 1)
            _check_range(name, d, "Upper106ToneRU", 0, 1)
            _check_range(name, d, "GroupID", 0, 63)
            _check_range(name, d, "PartialAID", 0, 511)
            _check_range(name, d, "BSSColor", 0, 63)
            _check_range(name, d, "STBC", 0, 1)
            if "HELTFType" in d and \
                    fnum(d, "HELTFType") not in (1, 2, 4):
                err(name, "HELTFType یکی از 1/2/4 است")
            if "EHTLTFType" in d and \
                    fnum(d, "EHTLTFType") not in (2, 4):
                err(name, "EHTLTFType یکی از 2/4 است")
            if kind in ("wlanHESUConfig",
                        "wlanEHTSUConfig"):
                if float(p["gi"]) not in (0.8, 1.6, 3.2):
                    err(name, "GuardInterval یکی از "
                              "0.8/1.6/3.2")
            return struct(d)
        return fn

    for _kind in CFG_TYPES:
        override(_kind, make_config(_kind, _kind),
                 "ویژگی‌های مستند بیشتر (D1)")

    # ---------- D2/D6: OFDM info/modulate/demodulate ---
    def b_ofdm_info(it, a):
        name = "wlanOFDMInfo"
        if len(a) != 1:
            err(name, "info = wlanOFDMInfo(cfg)")
        p = cfg_params(name, a[0])
        occ = np.array(p["occ"], dtype=float)
        pilots = np.array(p["pilots"], dtype=float)
        data = np.array([k for k in p["occ"]
                         if k not in p["pilots"]],
                        dtype=float)
        return struct({
            "FFTLength": one(p["fft"]),
            "NumTones": one(len(occ)),
            "OccupiedToneIndices": occ.reshape(-1, 1),
            "ActiveFrequencyIndices": occ.reshape(-1, 1),
            "ActiveFFTIndices":
                (occ % p["fft"] + 1).reshape(-1, 1),
            "DataIndices": data.reshape(-1, 1),
            "PilotIndices": pilots.reshape(-1, 1),
            "CPLength": one(cp_default(p)),
            "SampleRate": one(p["sr"]),
        })

    override("wlanOFDMInfo", b_ofdm_info,
             "برنامهٔ تن دقیق پهن‌باند (D2)")

    def ofdm_opts(name, args, p, demod=False):
        allowed = ["CyclicPrefixLength", "WindowLength"]
        if demod:
            allowed.append("SymbolOffset")
        opts = nv(name, args, allowed) if args else {}
        cp = cp_default(p)
        if "CyclicPrefixLength" in opts:
            cp = iscal(name, opts["CyclicPrefixLength"],
                       "CyclicPrefixLength", lo=0,
                       hi=p["fft"])
        win = 0
        if "WindowLength" in opts:
            win = iscal(name, opts["WindowLength"],
                        "WindowLength", lo=0)
            if win > cp:
                err(name, "WindowLength از طول CP "
                          "بزرگ‌تر نیست (D6 سنجاق)")
        offset = 0
        if "SymbolOffset" in opts:
            offset = iscal(name, opts["SymbolOffset"],
                           "SymbolOffset", lo=0)
        return cp, win, offset

    def b_ofdm_modulate(it, a):
        name = "wlanOFDMModulate"
        if not 2 <= len(a) <= 6:
            err(name, "wave = wlanOFDMModulate(in,cfg)")
        p = cfg_params(name, a[1])
        cp, win, _ = ofdm_opts(name, list(a[2:]), p)
        grid = arr(name, a[0], "in", cx=True)
        if grid.ndim == 2:
            grid = grid[:, :, None]
        if grid.ndim != 3 \
                or grid.shape[0] != len(p["occ"]):
            err(name, "سطرهای in برابر NumTones است")
        nsym, nant = grid.shape[1], grid.shape[2]
        spec = np.zeros((p["fft"], nsym, nant),
                        dtype=complex)
        spec[np.array(p["occ"]) % p["fft"], :, :] = grid
        x = math.sqrt(p["fft"]) \
            * np.fft.ifft(spec, axis=0)
        sym_len = p["fft"] + cp
        wave = np.zeros((nsym * sym_len, nant),
                        dtype=complex)
        if win:
            # raised-cosine rise/fall, complementary;
            # overlap of the cyclic suffix falls inside
            # the next symbol's CP, FFT part untouched
            rise = 0.5 * (1 - np.cos(
                np.pi * (np.arange(win) + 0.5) / win))
            fall = 1 - rise
            for s in range(nsym):
                ext = np.vstack(
                    [x[-cp:, s, :] if cp else
                     np.zeros((0, nant), dtype=complex),
                     x[:, s, :],
                     x[:win, s, :]])
                w = np.ones(sym_len + win)
                w[:win] = rise
                w[sym_len:] = fall
                ext = ext * w[:, None]
                lo = s * sym_len
                hi = min(lo + sym_len + win, len(wave))
                wave[lo:hi] += ext[:hi - lo]
        else:
            for s in range(nsym):
                seg = np.vstack(
                    [x[-cp:, s, :] if cp else
                     np.zeros((0, nant), dtype=complex),
                     x[:, s, :]])
                wave[s * sym_len:(s + 1) * sym_len] = seg
        return wave if nant > 1 else wave[:, :1]

    override("wlanOFDMModulate", b_ofdm_modulate,
             "Windowing و چندآنتنه (D6)، تن دقیق (D2)")

    def b_ofdm_demodulate(it, a):
        name = "wlanOFDMDemodulate"
        if not 2 <= len(a) <= 8:
            err(name, "grid = wlanOFDMDemodulate(in,cfg)")
        p = cfg_params(name, a[1])
        cp, _win, offset = ofdm_opts(
            name, list(a[2:]), p, demod=True)
        wave = mat(name, a[0], "in", cx=True)
        x = wave[offset:, :]
        sym_len = p["fft"] + cp
        if len(x) % sym_len:
            err(name, "طول in مضرب طول نماد OFDM است")
        nsym = len(x) // sym_len
        nant = x.shape[1]
        x = x.reshape(nsym, sym_len, nant)
        spec = np.fft.fft(x[:, cp:, :], axis=1) \
            / math.sqrt(p["fft"])
        grid = spec[:, np.array(p["occ"]) % p["fft"], :]
        grid = np.transpose(grid, (1, 0, 2))
        return grid if nant > 1 else grid[:, :, 0]

    override("wlanOFDMDemodulate", b_ofdm_demodulate,
             "Windowing و چندآنتنه (D6)، تن دقیق (D2)")

    # ---------- D3: legacy preamble at any CBW ---------
    LTF_SEQ = [1, 1, -1, -1, 1, 1, -1, 1, -1, 1, 1, 1, 1,
               1, 1, -1, -1, 1, 1, -1, 1, -1, 1, 1, 1, 1,
               0,
               1, -1, -1, 1, 1, -1, 1, -1, 1, -1, -1, -1,
               -1, -1, 1, 1, -1, -1, 1, -1, 1, -1, 1, 1,
               1, 1]
    _s = math.sqrt(13 / 6)
    _stf_nz = {-24: 1 + 1j, -20: -1 - 1j, -16: 1 + 1j,
               -12: -1 - 1j, -8: -1 - 1j, -4: 1 + 1j,
               4: -1 - 1j, 8: -1 - 1j, 12: 1 + 1j,
               16: 1 + 1j, 20: 1 + 1j, 24: 1 + 1j}
    STF_SEQ = [_s * _stf_nz.get(k, 0)
               for k in range(-26, 27)]

    def legacy_wave(name, cfg, which, osf=1):
        p = cfg_params(name, cfg)
        scale = max(1, p["cbw"] // 20)
        fft = 64 * scale
        seq = STF_SEQ if which == "stf" else LTF_SEQ
        spec = np.zeros(fft, dtype=complex)
        centers = [64 * i - fft // 2 + 32
                   for i in range(scale)]
        for c in centers:
            tones = c + np.arange(-26, 27)
            spec[tones % fft] = seq
        if osf > 1:
            big = np.zeros(fft * osf, dtype=complex)
            tones = np.arange(-fft // 2, fft // 2)
            big[tones % (fft * osf)] = \
                spec[tones % fft]
            x = osf * math.sqrt(fft) \
                * np.fft.ifft(big)
            unit = scale * osf
        else:
            x = math.sqrt(fft) * np.fft.ifft(spec)
            unit = scale
        if which == "stf":
            wave = np.tile(x[:16 * unit], 10)
        else:
            wave = np.concatenate(
                [x[-32 * unit:], x, x])
        return np.tile(wave.reshape(-1, 1), (1, p["ntx"]))

    def _osf_opt(name, args):
        if not args:
            return 1
        opts = nv(name, list(args), ["OversamplingFactor"])
        return iscal(name, opts["OversamplingFactor"],
                     "OversamplingFactor", lo=1)

    def b_lstf(it, a):
        if not 1 <= len(a) <= 3:
            err("wlanLSTF", "wave = wlanLSTF(cfg)")
        return legacy_wave("wlanLSTF", a[0], "stf",
                           _osf_opt("wlanLSTF", a[1:]))

    def b_lltf(it, a):
        if not 1 <= len(a) <= 3:
            err("wlanLLTF", "wave = wlanLLTF(cfg)")
        return legacy_wave("wlanLLTF", a[0], "ltf",
                           _osf_opt("wlanLLTF", a[1:]))

    override("wlanLSTF", b_lstf,
             "CBW40 تا 160 و OversamplingFactor (D3)")
    override("wlanLLTF", b_lltf,
             "CBW40 تا 160 و OversamplingFactor (D3)")

    # ---------- D4: demodulate NormalizationFactor -----
    def b_symbol_demodulate(it, a):
        name = "wlanSymbolDemodulate"
        args = list(a)
        nf = None
        rest = args[2:]
        kept = []
        i = 0
        while i < len(rest):
            t = text_of(rest[i])
            if t is not None and t.strip().lower() == \
                    "normalizationfactor":
                if i + 1 >= len(rest):
                    err(name, "NormalizationFactor مقدار "
                              "می‌خواهد")
                nf = scalar(name, rest[i + 1],
                            "NormalizationFactor")
                if nf <= 0:
                    err(name, "NormalizationFactor مثبت "
                              "است")
                i += 2
            else:
                kept.append(rest[i])
                i += 1
        out = call_orig(name, it, args[:2] + kept)
        if nf is not None:
            hard = any(
                text_of(x) is not None
                and text_of(x).strip().lower() == "hard"
                for x in kept)
            if not hard:
                out = np.asarray(out, dtype=float) / nf
        return out

    override("wlanSymbolDemodulate", b_symbol_demodulate,
             "NormalizationFactor (D4)")

    # ---------- D5: BCC encode/decode ------------------
    PUNCTURE = {
        "1/2": [1, 1],
        "2/3": [1, 1, 1, 0],
        "3/4": [1, 1, 0, 1, 1, 0],
        "5/6": [1, 1, 0, 1, 1, 0, 0, 1, 1, 0],
    }
    GEN_A = [1, 0, 1, 1, 0, 1, 1]
    GEN_B = [1, 1, 1, 1, 0, 0, 1]

    def rate_of(name, v):
        t = text_of(v)
        if t is not None:
            t = t.strip().replace(" ", "")
            if t not in PUNCTURE:
                err(name, "codeRate یکی از '1/2'..'5/6' "
                          "است")
            return t
        x = scalar(name, v, "codeRate")
        for k in PUNCTURE:
            num, den = (int(s) for s in k.split("/"))
            if abs(x - num / den) < 1e-12:
                return k
        err(name, "codeRate یکی از 1/2..5/6 است")

    def bcc_encode_col(bits, rate):
        state = [0] * 6
        pairs = np.empty((len(bits), 2), dtype=int)
        for i, b in enumerate(bits):
            reg = [int(b)] + state
            pairs[i, 0] = sum(r & g for r, g in
                              zip(reg, GEN_A)) % 2
            pairs[i, 1] = sum(r & g for r, g in
                              zip(reg, GEN_B)) % 2
            state = [int(b)] + state[:5]
        stream = pairs.ravel()
        mask = np.array(PUNCTURE[rate])
        keep = mask[np.arange(len(stream))
                    % len(mask)] == 1
        return stream[keep].astype(float)

    def b_bcc_encode(it, a):
        name = "wlanBCCEncode"
        if len(a) != 2:
            err(name, "out = wlanBCCEncode(in,codeRate)")
        rate = rate_of(name, a[1])
        data = mat(name, a[0], "in")
        if np.any((data != 0) & (data != 1)):
            err(name, "in دودویی است")
        cols = [bcc_encode_col(data[:, j].astype(int),
                               rate)
                for j in range(data.shape[1])]
        return np.column_stack(cols) if cols else data

    override("wlanBCCEncode", b_bcc_encode,
             "نرخ عددی و چندستونی (D5)")

    # Viterbi transitions, state = previous 6 inputs,
    # most recent first (as ext_fuzz634)
    TRANS = []
    for _st in range(64):
        _prev = [(_st >> (5 - j)) & 1 for j in range(6)]
        _row = []
        for _b in (0, 1):
            _reg = [_b] + _prev
            _ca = sum(r & g for r, g in
                      zip(_reg, GEN_A)) % 2
            _cb = sum(r & g for r, g in
                      zip(_reg, GEN_B)) % 2
            _row.append((((_b << 5) | (_st >> 1)) & 63,
                         _ca, _cb))
        TRANS.append(_row)

    def bcc_decode_col(llr_in, rate, tdepth, terminated):
        num, den = (int(s) for s in rate.split("/"))
        nsteps = int(round(len(llr_in) * num / den))
        if nsteps < 1:
            err("wlanBCCDecode", "in خالی است")
        mask = PUNCTURE[rate]
        full = np.zeros(2 * nsteps)
        pos = [i for i in range(2 * nsteps)
               if mask[i % len(mask)]]
        if len(pos) != len(llr_in):
            err("wlanBCCDecode",
                "طول in با نرخ کد سازگار نیست")
        full[pos] = llr_in
        pairs = full.reshape(nsteps, 2)
        depth = min(tdepth, nsteps) if tdepth else nsteps
        neg = -1e100
        metric = np.full(64, neg)
        metric[0] = 0.0
        history = []
        out = np.empty(nsteps, dtype=float)
        emitted = 0
        for i in range(nsteps):
            la, lb = pairs[i]
            new_metric = np.full(64, neg)
            back = np.zeros(64, dtype=int)
            for st in range(64):
                if metric[st] == neg:
                    continue
                for b in (0, 1):
                    ns, ca, cb = TRANS[st][b]
                    score = metric[st] \
                        + (la if ca == 0 else -la) \
                        + (lb if cb == 0 else -lb)
                    if score > new_metric[ns]:
                        new_metric[ns] = score
                        back[ns] = st
            history.append(back)
            metric = new_metric
            if depth < nsteps and i >= depth:
                # sliding traceback: emit bit i-depth
                st = int(np.argmax(metric))
                for j in range(depth):
                    st = int(history[i - j][st])
                out[emitted] = (st >> 5) & 1
                emitted += 1
        state = 0 if terminated else int(np.argmax(metric))
        tail = []
        for i in range(nsteps - 1, emitted - 1, -1):
            tail.append((state >> 5) & 1)
            state = int(history[i][state])
        out[emitted:] = tail[::-1]
        return out

    def b_bcc_decode(it, a):
        name = "wlanBCCDecode"
        if not 2 <= len(a) <= 6:
            err(name, "out = wlanBCCDecode"
                      "(in,codeRate,decType,tDepth)")
        rate = rate_of(name, a[1])
        dec = "soft"
        tdepth = None
        terminated = False
        rest = list(a[2:])
        i = 0
        while i < len(rest):
            t = text_of(rest[i])
            if t is not None:
                tt = t.strip().lower()
                if tt in ("soft", "hard"):
                    dec = tt
                    i += 1
                elif tt == "terminationmethod":
                    if i + 1 >= len(rest):
                        err(name, "TerminationMethod مقدار "
                                  "می‌خواهد")
                    v = text_arg(
                        name, rest[i + 1],
                        "TerminationMethod").lower()
                    if v not in ("truncated",
                                 "terminated"):
                        err(name, "TerminationMethod یکی "
                                  "از Truncated/Terminated "
                                  "است")
                    terminated = v == "terminated"
                    i += 2
                else:
                    err(name, f"گزینهٔ ناشناخته: {t}")
            else:
                tdepth = iscal(name, rest[i],
                               "tracebackDepth", lo=1)
                i += 1
        data = mat(name, a[0], "in")
        cols = []
        for j in range(data.shape[1]):
            col = data[:, j]
            if dec == "hard":
                if np.any((col != 0) & (col != 1)):
                    err(name, "in سخت دودویی است")
                col = 1 - 2 * col
            cols.append(bcc_decode_col(
                col, rate, tdepth, terminated))
        return np.column_stack(cols)

    override("wlanBCCDecode", b_bcc_decode,
             "decType و tracebackDepth واقعی و "
             "TerminationMethod (D5)")

    # ---------- D8: field indices / SIG ----------------
    def data_symbols(name, p):
        kind = p["kind"]
        if kind == "wlanNonHTConfig":
            nsd, nsts = 48, 1
            nbpsc, rate = MCS_TABLE[p["mcs"]]
            length = p["psdu"]
        elif kind == "wlanHTConfig":
            nsd = 52 if p["cbw"] == 20 else 108
            nsts = p["nsts"]
            nbpsc, rate = MCS_TABLE[p["mcs"] % 8]
            length = p["psdu"]
        elif kind == "wlanVHTConfig":
            nsd = {20: 52, 40: 108, 80: 234,
                   160: 468}[p["cbw"]]
            nsts = p["nsts"]
            nbpsc, rate = MCS_TABLE[p["mcs"]]
            length = p["apep"]
        elif kind in ("wlanHESUConfig",
                      "wlanEHTSUConfig"):
            nsd = {20: 234, 40: 468, 80: 980,
                   160: 1960}[p["cbw"]]
            nsts = p["nsts"]
            nbpsc, rate = MCS_TABLE[p["mcs"]]
            length = p["apep"]
        else:
            err(name, "پیکربندی ناشناخته")
        if length == 0:
            return 0
        ndbps = nsd * nbpsc * rate * nsts
        bits = 16 + 8 * length \
            + (6 if p["coding"] == "BCC" else 0)
        return int(math.ceil(bits / ndbps))

    def field_ranges(name, p):
        sr = p["sr"]
        us = lambda t: int(round(sr * t * 1e-6))
        kind = p["kind"]
        short = str(p["gi"]).title() == "Short"
        fields = [("LSTF", us(8)), ("LLTF", us(8)),
                  ("LSIG", us(4))]
        if kind == "wlanNonHTConfig":
            fields.append(
                ("NonHTData",
                 data_symbols(name, p) * us(4)))
        elif kind == "wlanHTConfig":
            fields += [
                ("HTSIG", us(8)), ("HTSTF", us(4)),
                ("HTLTF", p["nsts"] * us(4)),
                ("HTData", data_symbols(name, p)
                 * us(3.6 if short else 4.0))]
        elif kind == "wlanVHTConfig":
            nltf = {1: 1, 2: 2, 3: 4, 4: 4, 5: 6, 6: 6,
                    7: 8, 8: 8}.get(p["nsts"])
            if nltf is None:
                err(name, "NumSpaceTimeStreams در "
                          "[1,8] است")
            fields += [
                ("VHTSIGA", us(8)), ("VHTSTF", us(4)),
                ("VHTLTF", nltf * us(4)),
                ("VHTSIGB", us(4)),
                ("VHTData", data_symbols(name, p)
                 * us(3.6 if short else 4.0))]
        elif kind == "wlanHESUConfig":
            nltf = {1: 1, 2: 2, 3: 4, 4: 4, 5: 6, 6: 6,
                    7: 8, 8: 8}.get(p["nsts"])
            if nltf is None:
                err(name, "NumSpaceTimeStreams در "
                          "[1,8] است")
            d = p["d"]
            ltf_type = int(fnum(d, "HELTFType", 2))
            gi = float(p["gi"])
            er = int(fnum(d, "ExtendedRange", 0))
            fields += [
                ("RLSIG", us(4)),
                ("HESIGA", us(16 if er else 8)),
                ("HESTF", us(4)),
                ("HELTF", nltf
                 * us(ltf_type * 3.2 + gi)),
                ("HEData", data_symbols(name, p)
                 * us(12.8 + gi))]
        else:
            err(name, "شاخص میدان EHT ساخته نشده "
                      "(D8 سنجاق)")
        out = {}
        start = 1
        for fname, length in fields:
            out[fname] = (start, start + length - 1)
            start += length
        return out

    def b_field_indices(it, a):
        name = "wlanFieldIndices"
        if not 1 <= len(a) <= 4:
            err(name, "ind = wlanFieldIndices(cfg,field)")
        p = cfg_params(name, a[0])
        ranges = field_ranges(name, p)
        rest = list(a[1:])
        field = None
        if rest and text_of(rest[0]) is not None \
                and text_of(rest[0]).strip().lower() \
                != "oversamplingfactor":
            field = text_arg(name, rest.pop(0), "field")
        osf = _osf_opt(name, rest) if rest else 1

        def scaled(se):
            s, e = se
            return np.array([[float((s - 1) * osf + 1),
                              float(e * osf)]])

        if field is not None:
            want = field.lower().replace("-", "") \
                .replace("_", "").replace(" ", "")
            match = [k for k in ranges
                     if k.lower() == want]
            if not match:
                err(name, f"میدان ناشناخته: {want}")
            return scaled(ranges[match[0]])
        return struct({k: scaled(v)
                       for k, v in ranges.items()})

    override("wlanFieldIndices", b_field_indices,
             "HE SU و LDPC و OversamplingFactor (D8)")

    LSIG_RATE = {0: [1, 1, 0, 1], 1: [1, 1, 1, 1],
                 2: [0, 1, 0, 1], 3: [0, 1, 1, 1],
                 4: [1, 0, 0, 1], 5: [1, 0, 1, 1],
                 6: [0, 0, 0, 1], 7: [0, 0, 1, 1]}

    def b_lsig(it, a):
        name = "wlanLSIG"
        if len(a) != 1:
            err(name, "bits = wlanLSIG(cfg)")
        p = cfg_params(name, a[0])
        if p["kind"] == "wlanNonHTConfig":
            return call_orig(name, it, a)
        if p["kind"] == "wlanEHTSUConfig":
            err(name, "L-SIG برای EHT ساخته نشده "
                      "(D8 سنجاق)")
        # HT/VHT/HE: rate 6 Mb/s, length encodes the
        # PPDU duration: L_LENGTH =
        # ceil((TXTIME-20)/4)*3-3  (IEEE 802.11)
        ranges = field_ranges(name, p)
        total_us = max(e for _, e in ranges.values()) \
            / p["sr"] * 1e6
        length = int(math.ceil((total_us - 20) / 4)) \
            * 3 - 3
        if not 0 <= length <= 4095:
            err(name, "طول L-SIG بیرون از [0,4095] است")
        bits = list(LSIG_RATE[0]) + [0]
        bits += [(length >> j) & 1 for j in range(12)]
        bits.append(sum(bits) % 2)
        bits += [0] * 6
        return np.array(bits, dtype=float).reshape(-1, 1)

    override("wlanLSIG", b_lsig,
             "HT/VHT/HE از فرمول مدت (D8)")

    def b_htsig(it, a):
        name = "wlanHTSIG"
        if len(a) != 1:
            err(name, "bits = wlanHTSIG(cfg)")
        p = cfg_params(name, a[0])
        if p["kind"] != "wlanHTConfig":
            err(name, "HT-SIG فقط برای wlanHTConfig است")
        d = p["d"]
        bits = [(p["mcs"] >> j) & 1 for j in range(7)]
        bits.append(1 if p["cbw"] == 40 else 0)
        bits += [(p["psdu"] >> j) & 1 for j in range(16)]
        bits.append(int(fnum(d, "RecommendSmoothing", 1)))
        bits.append(1)                  # not sounding
        bits.append(1)                  # reserved
        bits.append(int(fnum(d, "AggregatedMPDU", 0)))
        bits += [0, 0]                  # STBC
        bits.append(1 if p["coding"] == "LDPC" else 0)
        bits.append(1 if str(p["gi"]).title() == "Short"
                    else 0)
        ext = int(fnum(d, "NumExtensionStreams", 0))
        bits += [(ext >> j) & 1 for j in range(2)]
        reg = 0xFF
        for b in bits:
            fb = ((reg >> 7) & 1) ^ b
            reg = ((reg << 1) & 0xFF) ^ (0x07 if fb else 0)
        crc = reg ^ 0xFF
        bits += [(crc >> (7 - j)) & 1 for j in range(8)]
        bits += [0] * 6                 # tail
        return np.array(bits, dtype=float).reshape(-1, 1)

    override("wlanHTSIG", b_htsig,
             "smoothing/aggregation/extension از "
             "ویژگی‌ها (D8)")

    # ---------- D7: receivers at any CBW ---------------
    def rx_params(name, a):
        """(x column, cbw, scale, cfg-or-None, extra)"""
        if not 2 <= len(a) <= 4:
            err(name, f"out = {name}(in,cfg)")
        x = mat(name, a[0], "in", cx=True)[:, 0]
        cfg = None
        t = text_of(a[1])
        if t is not None:
            tt = t.strip().upper().replace(" ", "")
            if not tt.startswith("CBW") \
                    or not tt[3:].isdigit():
                err(name, "cbw صورت CBW<n> است")
            cbw = int(tt[3:])
        else:
            cfg = a[1]
            cbw = cfg_params(name, cfg)["cbw"]
        if cbw not in (20, 40, 80, 160):
            err(name, "فقط CBW20 تا CBW160 ساخته شده "
                      "است (D7)")
        return x, cbw, cbw // 20, cfg, list(a[2:])

    def _corr_offset(name, extra, unit):
        if not extra:
            return 0
        v = scalar(name, extra[0], "corrOffset")
        if not 0 <= v <= 1:
            err(name, "corrOffset در [0,1] است")
        return int(round(v * unit))

    def b_packet_detect(it, a):
        name = "wlanPacketDetect"
        x, _cbw, scale, _cfg, extra = rx_params(name, a)
        lag, win = 16 * scale, 64 * scale
        start = 0
        if extra:
            start = iscal(name, extra[0], "searchOffset",
                          lo=0)
        if len(x) < start + lag + win:
            err(name, "in کوتاه است")
        best_n, best_m = start, -1.0
        for n in range(start, len(x) - lag - win + 1):
            u = x[n:n + win]
            v = x[n + lag:n + lag + win]
            den = np.sum(np.abs(v) ** 2)
            m = abs(np.sum(np.conj(u) * v)) / den \
                if den > 0 else 0.0
            if m > 0.9:
                return one(n + 1)
            if m > best_m:
                best_n, best_m = n, m
        return one(best_n + 1)

    def _cfg_for_cbw(name, cfg, cbw):
        if cfg is not None:
            return cfg
        kind = "wlanHTConfig" if cbw <= 40 \
            else "wlanVHTConfig"
        return call_orig(kind, it_global[0],
                         ["ChannelBandwidth",
                          f"CBW{cbw}"])

    it_global = [None]

    def b_symbol_timing(it, a):
        name = "wlanSymbolTimingEstimate"
        it_global[0] = it
        x, cbw, scale, cfg, _e = rx_params(name, a)
        tmpl = legacy_wave(
            name, _cfg_for_cbw(name, cfg, cbw),
            "ltf")[:, 0]
        if len(x) < len(tmpl):
            err(name, "in کوتاه است")
        corr = np.abs(np.correlate(x, tmpl, mode="valid"))
        return one(int(np.argmax(corr)) - 160 * scale)

    def cfo_from_lag(name, u, v, lag, sr):
        z = np.sum(np.conj(u) * v)
        if z == 0:
            err(name, "سیگنال صفر است")
        return float(np.angle(z) * sr
                     / (2 * math.pi * lag))

    def b_coarse_cfo(it, a):
        name = "wlanCoarseCFOEstimate"
        x, cbw, scale, _cfg, extra = rx_params(name, a)
        lag = 16 * scale
        off = _corr_offset(name, extra, lag)
        seg = x[off:off + 160 * scale]
        if len(seg) < 80 * scale:
            err(name, "in کوتاه است")
        return one(cfo_from_lag(name, seg[:-lag],
                                seg[lag:], lag,
                                cbw * 1e6))

    def b_fine_cfo(it, a):
        name = "wlanFineCFOEstimate"
        x, cbw, scale, _cfg, extra = rx_params(name, a)
        lag = 64 * scale
        off = _corr_offset(name, extra, 32 * scale)
        x = x[off:]
        if len(x) >= 320 * scale:
            u = x[192 * scale:256 * scale]
            v = x[256 * scale:320 * scale]
        elif len(x) >= 160 * scale:
            u = x[32 * scale:96 * scale]
            v = x[96 * scale:160 * scale]
        else:
            err(name, "in کوتاه است")
        return one(cfo_from_lag(name, u, v, lag,
                                cbw * 1e6))

    def b_ltf_channel_estimate(it, a):
        name = "wlanLTFChannelEstimate"
        x, cbw, scale, cfg, _e = rx_params(name, a)
        if len(x) >= 320 * scale:
            seg = x[160 * scale:320 * scale]
        elif len(x) >= 160 * scale:
            seg = x[:160 * scale]
        else:
            err(name, "in کوتاه است")
        fft = 64 * scale
        spec = (np.fft.fft(seg[32 * scale:96 * scale])
                + np.fft.fft(seg[96 * scale:160 * scale])) \
            / (2 * math.sqrt(fft))
        if cfg is not None:
            occ = cfg_params(name, cfg)["occ"]
        else:
            kind = "wlanHTConfig" if cbw <= 40 \
                else "wlanVHTConfig"
            occ = tone_plan(kind, cbw)[1]
        centers = [64 * i - fft // 2 + 32
                   for i in range(scale)]
        seq = np.array(LTF_SEQ, dtype=complex)
        out = np.zeros(len(occ), dtype=complex)
        for i, k in enumerate(occ):
            for c in centers:
                rel = k - c
                if -26 <= rel <= 26 and seq[rel + 26] != 0:
                    out[i] = spec[k % fft] / seq[rel + 26]
                    break
        return out.reshape(-1, 1)

    override("wlanPacketDetect", b_packet_detect,
             "CBW20 تا 160 و cbw رشته‌ای (D7)")
    override("wlanSymbolTimingEstimate", b_symbol_timing,
             "CBW20 تا 160 و cbw رشته‌ای (D7)")
    override("wlanCoarseCFOEstimate", b_coarse_cfo,
             "CBW20 تا 160 و corrOffset (D7)")
    override("wlanFineCFOEstimate", b_fine_cfo,
             "CBW20 تا 160 و corrOffset (D7)")
    override("wlanLTFChannelEstimate",
             b_ltf_channel_estimate,
             "CBW20 تا 160 و cbw رشته‌ای (D7)")

    return S
