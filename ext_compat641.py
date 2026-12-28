# -*- coding: utf-8 -*-
"""گام ۶۴۱ — سازگاری LTE: نقص‌های D1 تا D8 گام ۶۳۸.

D1: فاصلهٔ زیرحامل MBSFN ‏(7.5/2.5/1.25/0.37 kHz در
CP گسترده) در lteOFDMInfo و lteOFDMModulate و
lteOFDMDemodulate و lteDLResourceGridSize از جدول
مستند MathWorks (Nfft و شمار نماد و CP و NSCPRB)؛ و
NB-IoT در SC-FDMA ‏(NBULSubcarrierSpacing ‏'15kHz' و
'3.75kHz': نرخ 1.92MHz و Nfft ‏128/512 و CP و
NBULGapSamples ‏0/144 مستند) با مدولاسیون/دمدولاسیون
رفت‌وبرگشتی. شکل دقیق موج NB و Windowing پیش‌فرض
MBSFN/NB وارسی نشده و سنجاق است.
D2: شاخص همگام‌سازی TDD ‏(PSS نماد سوم زیرقاب‌های ۱ و
۶، SSS آخرین نماد زیرقاب‌های ۰ و ۵، TS 36.211 6.11)؛
دنبالهٔ SSS بیرون زیرقاب‌های ۰ و ۵ سنجاق می‌ماند.
D3: Nfft سفارشی غیرتوان‌دو در lteOFDMInfo و
lteOFDMModulate ‏(SamplingRate = Nfft*15kHz و CP
مقیاس‌شده)؛ مقیاس مطلق موج و taper و cpfraction و فاز
نیم‌زیرحاملی در برابر MathWorks وارسی نشده است.
D4: خروجی نرم Tosato-Bisaglia خطی‌تکه‌ای: LLR هر بیت
فاصلهٔ علامت‌دار تا مرز تصمیم همان بیت است، چنان‌که
اندازه‌های مستند در همهٔ نقاط صورت فلکی دقیق‌اند
(BPSK ‏1 و QPSK ‏1/sqrt(2) و 16QAM ‏[1 3]/sqrt(10)
و مانند آن). پین ۶۳۸ شاخص بیت را اشتباه گرفته بود:
در نقطهٔ بیرونی بیت علامت 3/sqrt(10) و بیت دامنه
1/sqrt(10) است.
D5: کد کانولوشنال برای ورودی کوتاه‌تر از ۶ بیت
(دم‌پیچ چرخه‌ای) و رمزگشایی ML دقیق آن؛ traceback
‏42 مستند MathWorks بازتولید نشده و سنجاق است.
D6: SpatialMux چهارآنتنه با کتاب‌کد Householder
TS 36.211 جدول 6.3.4.2.3-2 (هر ۱۶ PMI و ۱ تا ۴
لایه)، اصلاح کتاب‌کد دولایهٔ دوآنتنه، CDD تأخیر
بزرگ دو و چهارآنتنه (W(i)D(i)U)، TxDiversity
چهارآنتنه SFBC+FSTD و رمزگشایی OSFBC چهارآنتنه؛
مقیاس CSI و MultiUser وارسی نشده است.
D7: قرارداد ستون آنتن در شاخص‌های sub از مثال مستند
lteCellRSIndices: ستون سوم شمارهٔ پورت + مبناست
(0based برای پورت ۲ برابر 2 و 1based برابر 3)؛
صورت فاصله‌دار opts ‏('ind 0based') نیز پذیرفته شد.
پین ۶۳۸ مبنا را نادیده گرفته بود.
D8: شاخص PSS/SSS پیش‌فرض پورت ۰ است (مستند
lteSSSIndices: ‏port 0 oriented)؛ پین ۶۳۸ فرض
پوشش همهٔ پورت‌ها را داشت و اصلاح شد.
شانزده override و هیچ نام تازه؛ mr.py و ext_fuzz638.py
دست نخورد. صورت‌های استاندارد ۶۳۸ تا حد امکان به
نسخهٔ اصلی سپرده می‌شوند.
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
    multi_out = H["multi_out"]

    import mr as _mr

    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    ORIG_CAT = {}
    for _t, _ns in _mr._HELP_CATEGORIES:
        for _n in _ns:
            ORIG_CAT[_n] = _t
    CAT = "LTE"
    S = {}

    def override(name, fn, note, arity=None):
        help_text = ORIG_HELP.get(name, name)
        if "مثال:" in help_text:
            head, tail = help_text.split("مثال:", 1)
            help_text = (head.rstrip() + "\nگام ۶۴۱: " + note
                         + "\nمثال:" + tail)
        else:
            help_text = help_text + "\nگام ۶۴۱: " + note
        S[name] = (fn, help_text,
                   ORIG_ARITY.get(name, (-1, 1))
                   if arity is None else arity,
                   ORIG_CAT.get(name, CAT))

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def call_orig(name, it, args):
        return ORIG[name](it, list(args))

    # ---------- helpers (mirroring ext_fuzz638) ----------
    def struct(d):
        return StructArray(list(d.keys()), [[dict(d)]])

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

    def text_arg(name, v, what):
        t = text_of(v)
        if t is None:
            err(name, f"{what} رشته است")
        return t.strip()

    def fields_of(name, v, what):
        if not (isinstance(v, StructArray)
                and v.shape == (1, 1)):
            err(name, f"{what} ساختار پارامتر است")
        return v.data[0][0]

    def fnum(d, key, default=None):
        v = d.get(key, default)
        if v is None:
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

    def cp_of(name, d, key):
        cp = str(ftext(d, key, "Normal")).title()
        if cp not in ("Normal", "Extended"):
            err(name, f"{key} یکی از Normal/Extended است")
        return cp

    # SCS kHz -> (nfft factor vs 15 kHz, NSCPRB, symbols)
    SCS_TABLE = {
        15.0: (1.0, 12, None),
        7.5: (2.0, 24, 6),
        2.5: (6.0, 72, 2),
        1.25: (12.0, 144, 1),
        0.37: (40.5, 486, 1),
    }

    def scs_of(name, d):
        scs = fnum(d, "SubcarrierSpacing", 15)
        for key in SCS_TABLE:
            if abs(scs - key) < 0.01:
                return key
        err(name, "SubcarrierSpacing یکی از "
                  "15/7.5/2.5/1.25/0.37 است")

    def enb_params(name, v, need_rb=True):
        d = fields_of(name, v, "enb")
        nrb = fnum(d, "NDLRB")
        if nrb is None:
            if need_rb:
                err(name, "enb.NDLRB لازم است")
            nrb = 6
        if nrb != int(nrb) or not 6 <= nrb <= 110:
            err(name, "NDLRB عدد صحیح در [6,110] است")
        cellrefp = int(fnum(d, "CellRefP", 1))
        if cellrefp not in (1, 2, 4):
            err(name, "CellRefP یکی از 1/2/4 است")
        ncellid = int(fnum(d, "NCellID", 0))
        if not 0 <= ncellid <= 503:
            err(name, "NCellID در [0,503] است")
        nsub = int(fnum(d, "NSubframe", 0))
        if not 0 <= nsub <= 9:
            err(name, "NSubframe در [0,9] است")
        duplex = str(ftext(d, "DuplexMode", "FDD")).upper()
        if duplex not in ("FDD", "TDD"):
            err(name, "DuplexMode یکی از FDD/TDD است")
        wind = fnum(d, "Windowing")
        if wind is not None and (wind != int(wind)
                                 or wind < 0):
            err(name, "Windowing عدد صحیح نامنفی است")
        scs = scs_of(name, d)
        cp = cp_of(name, d, "CyclicPrefix")
        if scs != 15.0 and cp != "Extended":
            err(name, "SubcarrierSpacing کمتر از 15 فقط "
                      "با CyclicPrefix Extended است (D1)")
        nfft_field = fnum(d, "Nfft")
        return {"nrb": int(nrb), "cp": cp,
                "cellrefp": cellrefp, "ncellid": ncellid,
                "nsubframe": nsub, "duplex": duplex,
                "windowing": None if wind is None
                else int(wind), "scs": scs,
                "nfft_field": None if nfft_field is None
                else int(nfft_field), "d": d}

    def symbols_per_subframe(cp):
        return 14 if cp == "Normal" else 12

    # ---------- numerology (D1 MBSFN, D3 custom Nfft) --
    DEFAULT_WINDOWING = {128: 4, 256: 6, 512: 4,
                         1024: 6, 2048: 8}

    def base_nfft(nrb):
        need = 12 * nrb / 0.85
        n = 1
        while n < need:
            n *= 2
        return n

    def numerology(name, nrb, cp, windowing, scs=15.0,
                   nfft=None):
        factor, nscprb, syms = SCS_TABLE[scs]
        base = base_nfft(nrb)
        if nfft is None:
            nfft = int(round(base * factor))
        k_sub = nscprb * nrb
        if nfft <= k_sub:
            err(name, "Nfft از شمار زیرحامل‌های اشغال‌شده "
                      "بزرگ‌تر است (D3)")
        if windowing is None:
            windowing = DEFAULT_WINDOWING.get(base, 0)
        if scs == 15.0:
            if cp == "Normal":
                cbase = [160] + [144] * 6 + [160] \
                    + [144] * 6
            else:
                cbase = [512] * 12
            cps = [int(round(x * nfft / 2048))
                   for x in cbase]
            per = symbols_per_subframe(cp)
        else:
            per = syms
            div = 9 if scs == 0.37 else 4
            cps = [int(round(nfft / div))] * per
        # exact SCS: 0.37 kHz is 15/40.5 kHz
        scs_hz = 15000.0 / factor
        return {"nfft": nfft, "sr": nfft * scs_hz,
                "windowing": windowing, "cps": cps,
                "nrb": nrb, "cp": cp, "k_sub": k_sub,
                "per": per, "nscprb": nscprb, "gap": 0,
                "slot_syms": per}

    def info_struct(info, nb_gap=None):
        d = {
            "SamplingRate": one(info["sr"]),
            "Nfft": one(info["nfft"]),
            "Windowing": one(info["windowing"]),
            "CyclicPrefixLengths": np.array(
                [info["cps"]], dtype=float),
            "NSCPRB": one(info["nscprb"]),
        }
        if nb_gap is not None:
            d["NBULGapSamples"] = one(nb_gap)
        return struct(d)

    def modulate_wave(name, grid_v, info, half_shift):
        grid = arr(name, grid_v, "grid", cx=True)
        if grid.ndim == 2:
            grid = grid[:, :, None]
        if grid.ndim != 3:
            err(name, "grid آرایهٔ سه‌بعدی است")
        k_sub, nsym, nant = grid.shape
        if k_sub != info["k_sub"]:
            err(name, "سطرهای grid برابر شمار "
                      "زیرحامل‌هاست")
        per = info["slot_syms"]
        if nsym % per:
            err(name, "ستون‌های grid مضرب نماد "
                      "زیرقاب/اسلات است")
        nfft, win = info["nfft"], info["windowing"]
        cps = [info["cps"][i % len(info["cps"])]
               for i in range(nsym)]
        gap = info["gap"]
        total = sum(cps) + nsym * nfft \
            + gap * (nsym // per)
        wave = np.zeros((total, nant), dtype=complex)
        pos = 0
        for i in range(nsym):
            cp = cps[i]
            if win > cp:
                err(name, "Windowing از CP بزرگ‌تر است")
            for ant in range(nant):
                spec = np.zeros(nfft, dtype=complex)
                col = grid[:, i, ant]
                spec[1:k_sub // 2 + 1] = col[k_sub // 2:]
                spec[nfft - k_sub // 2:] = col[:k_sub // 2]
                t = np.fft.ifft(spec)
                ext = np.concatenate(
                    [t[-(cp + win):], t]) if win \
                    else np.concatenate([t[-cp:], t])
                if half_shift:
                    idx = np.arange(-(cp + win), nfft)
                    ext = ext * np.exp(
                        1j * np.pi * idx / nfft)
                if win:
                    taper = 0.5 * (1 - np.cos(
                        np.pi * (np.arange(win) + 0.5)
                        / win))
                    ext[:win] *= taper
                    ext[-win:] *= taper[::-1]
                start = pos - win
                for j, v in enumerate(ext):
                    wave[(start + j) % total, ant] += v
            pos += cp + nfft
            if gap and (i + 1) % per == 0:
                pos += gap
        return wave

    def demodulate_wave(name, wave_v, info, half_shift,
                        cpfraction):
        wave = arr(name, wave_v, "waveform", cx=True)
        if wave.ndim == 1:
            wave = wave.reshape(-1, 1)
        if wave.ndim != 2:
            err(name, "waveform ماتریس است")
        per = info["slot_syms"]
        cps_cycle = info["cps"]
        # symbols per waveform block: one grid period
        block_syms = per
        block_cps = [cps_cycle[i % len(cps_cycle)]
                     for i in range(block_syms)]
        per_block = sum(block_cps) \
            + block_syms * info["nfft"] + info["gap"]
        if wave.shape[0] % per_block:
            err(name, "طول waveform مضرب زیرقاب/اسلات "
                      "است")
        nblock = wave.shape[0] // per_block
        nsym = nblock * block_syms
        nfft, win = info["nfft"], info["windowing"]
        k_sub = info["k_sub"]
        grid = np.zeros((k_sub, nsym, wave.shape[1]),
                        dtype=complex)
        pos = 0
        for i in range(nsym):
            cp = cps_cycle[i % len(cps_cycle)]
            shift = int(round((1 - cpfraction) * cp))
            start = pos + cp - shift
            seg = wave[start:start + nfft, :]
            if seg.shape[0] < nfft:
                seg = np.vstack(
                    [seg, wave[:nfft - seg.shape[0], :]])
            if half_shift:
                idx = np.arange(-shift, nfft - shift)
                seg = seg * np.exp(
                    -1j * np.pi * idx / nfft)[:, None]
            spec = np.fft.fft(seg, axis=0)
            ramp = np.exp(2j * np.pi * shift
                          * np.arange(nfft) / nfft)
            spec = spec * ramp[:, None]
            for ant in range(wave.shape[1]):
                grid[k_sub // 2:, i, ant] = \
                    spec[1:k_sub // 2 + 1, ant]
                grid[:k_sub // 2, i, ant] = \
                    spec[nfft - k_sub // 2:, ant]
            pos += cp + nfft
            if info["gap"] and (i + 1) % per == 0:
                pos += info["gap"]
        return grid

    # ---------- D1/D3: DL grid size + OFDM -------------
    def b_dl_grid_size(it, a):
        name = "lteDLResourceGridSize"
        if len(a) != 1:
            err(name, "dims = lteDLResourceGridSize(enb)")
        p = enb_params(name, a[0])
        if p["scs"] == 15.0:
            return call_orig(name, it, a)
        _f, nscprb, syms = SCS_TABLE[p["scs"]]
        return np.array([[nscprb * p["nrb"], syms,
                          p["cellrefp"]]], dtype=float)

    override("lteDLResourceGridSize", b_dl_grid_size,
             "MBSFN: NSCPRB و شمار نماد جدولی (D1)")

    def b_ofdm_info(it, a):
        name = "lteOFDMInfo"
        if not 1 <= len(a) <= 2:
            err(name, "info = lteOFDMInfo(enb,Nfft)")
        p = enb_params(name, a[0])
        if p["scs"] == 15.0 and len(a) == 1:
            return call_orig(name, it, a)
        nfft = iscal(name, a[1], "Nfft", lo=1) \
            if len(a) == 2 else None
        return info_struct(numerology(
            name, p["nrb"], p["cp"], p["windowing"],
            p["scs"], nfft))

    override("lteOFDMInfo", b_ofdm_info,
             "MBSFN و Nfft سفارشی غیرتوان‌دو (D1/D3)")

    def b_ofdm_modulate(it, a):
        name = "lteOFDMModulate"
        if not 2 <= len(a) <= 4:
            err(name, "[wave,info] = "
                      "lteOFDMModulate(enb,grid,windowing,"
                      "Nfft)")
        p = enb_params(name, a[0])
        if p["scs"] == 15.0 and len(a) < 4:
            return call_orig(name, it, a)
        wind = p["windowing"]
        if len(a) >= 3:
            wind = iscal(name, a[2], "windowing", lo=0)
        nfft = iscal(name, a[3], "Nfft", lo=1) \
            if len(a) == 4 else None
        info = numerology(name, p["nrb"], p["cp"], wind,
                          p["scs"], nfft)
        wave = modulate_wave(name, a[1], info, False)
        return multi_out(it, [wave, info_struct(info)])

    override("lteOFDMModulate", b_ofdm_modulate,
             "MBSFN و Nfft سفارشی (D1/D3)")

    def b_ofdm_demodulate(it, a):
        name = "lteOFDMDemodulate"
        if not 2 <= len(a) <= 3:
            err(name, "grid = lteOFDMDemodulate"
                      "(enb,waveform,cpfraction)")
        p = enb_params(name, a[0])
        if p["scs"] == 15.0 and p["nfft_field"] is None:
            return call_orig(name, it, a)
        cpf = 0.55
        if len(a) == 3:
            cpf = scalar(name, a[2], "cpfraction")
            if not 0 <= cpf <= 1:
                err(name, "cpfraction در [0,1] است")
        info = numerology(name, p["nrb"], p["cp"],
                          p["windowing"], p["scs"],
                          p["nfft_field"])
        return demodulate_wave(name, a[1], info, False,
                               cpf)

    override("lteOFDMDemodulate", b_ofdm_demodulate,
             "MBSFN (D1)")

    # ---------- D1: NB-IoT SC-FDMA ---------------------
    def nb_params(name, v):
        """None for LTE ue, else NB info dict."""
        d = fields_of(name, v, "ue")
        if "NBULSubcarrierSpacing" not in d:
            return None
        raw = d["NBULSubcarrierSpacing"]
        t = text_of(raw)
        if t is not None:
            t = t.strip().lower().replace(" ", "")
            if t in ("3.75khz", "3.75"):
                scs = 3.75
            elif t in ("15khz", "15"):
                scs = 15.0
            else:
                err(name, "NBULSubcarrierSpacing یکی از "
                          "'3.75kHz'/'15kHz' است")
        else:
            scs = fnum(d, "NBULSubcarrierSpacing")
            if scs not in (3.75, 15.0):
                err(name, "NBULSubcarrierSpacing یکی از "
                          "'3.75kHz'/'15kHz' است")
        wind = fnum(d, "Windowing")
        if wind is not None and (wind != int(wind)
                                 or wind < 0):
            err(name, "Windowing عدد صحیح نامنفی است")
        if scs == 15.0:
            nfft, k_sub, gap = 128, 12, 0
            cps = [10, 9, 9, 9, 9, 9, 9,
                   10, 9, 9, 9, 9, 9, 9]
        else:
            nfft, k_sub, gap = 512, 48, 144
            cps = [16] * 14
        if wind is None:
            wind = DEFAULT_WINDOWING.get(nfft, 0)
        return {"nfft": nfft, "sr": 1920000,
                "windowing": int(wind), "cps": cps,
                "k_sub": k_sub, "per": 7,
                "nscprb": k_sub, "gap": gap,
                "slot_syms": 7, "scs": scs}

    def b_scfdma_info(it, a):
        name = "lteSCFDMAInfo"
        if len(a) != 1:
            err(name, "info = lteSCFDMAInfo(ue)")
        nb = nb_params(name, a[0])
        if nb is None:
            return call_orig(name, it, a)
        return info_struct(nb, nb_gap=nb["gap"])

    override("lteSCFDMAInfo", b_scfdma_info,
             "NB-IoT ‏3.75/15 kHz و NBULGapSamples (D1)")

    def b_scfdma_modulate(it, a):
        name = "lteSCFDMAModulate"
        if not 2 <= len(a) <= 3:
            err(name, "[wave,info] = "
                      "lteSCFDMAModulate(ue,grid,windowing)")
        nb = nb_params(name, a[0])
        if nb is None:
            return call_orig(name, it, a)
        if len(a) == 3:
            nb = dict(nb)
            nb["windowing"] = iscal(
                name, a[2], "windowing", lo=0)
        wave = modulate_wave(name, a[1], nb, True)
        return multi_out(
            it, [wave, info_struct(nb, nb_gap=nb["gap"])])

    override("lteSCFDMAModulate", b_scfdma_modulate,
             "NB-IoT (D1)")

    def b_scfdma_demodulate(it, a):
        name = "lteSCFDMADemodulate"
        if not 2 <= len(a) <= 3:
            err(name, "grid = lteSCFDMADemodulate"
                      "(ue,waveform,cpfraction)")
        nb = nb_params(name, a[0])
        if nb is None:
            return call_orig(name, it, a)
        cpf = 0.55
        if len(a) == 3:
            cpf = scalar(name, a[2], "cpfraction")
            if not 0 <= cpf <= 1:
                err(name, "cpfraction در [0,1] است")
        return demodulate_wave(name, a[1], nb, True, cpf)

    override("lteSCFDMADemodulate", b_scfdma_demodulate,
             "NB-IoT (D1)")

    # ---------- D2/D7/D8: sync + CRS indices -----------
    def parse_opts(name, v):
        opts = set()
        if v is None:
            return opts
        if isinstance(v, CellArray):
            for row in v.data:
                for cell in row:
                    t = text_of(cell)
                    if t is None:
                        err(name, "opts رشته یا سلول رشته")
                    opts.update(t.strip().lower().split())
        else:
            opts.update(
                text_arg(name, v, "opts").lower().split())
        bad = opts - {"ind", "sub", "0based", "1based"}
        if bad:
            err(name, f"opts ناشناخته: {sorted(bad)}")
        return opts

    def format_indices(p, subs_by_port, opts):
        k_sub = 12 * p["nrb"]
        per = symbols_per_subframe(p["cp"])
        base = 0 if "0based" in opts else 1
        if "sub" in opts:
            rows = []
            for port, subs in subs_by_port:
                for r, s in subs:
                    rows.append([r + base, s + base,
                                 port + base])
            if not rows:
                return np.zeros((0, 3))
            return np.array(rows, dtype=float)
        out = []
        for port, subs in subs_by_port:
            for r, s in subs:
                out.append(r + s * k_sub
                           + port * k_sub * per + base)
        return np.array(out, dtype=float).reshape(-1, 1)

    def sync_indices(name, a, which):
        if not 1 <= len(a) <= 3:
            err(name, f"ind = {name}(enb,port,opts)")
        p = enb_params(name, a[0])
        port, opts = 0, set()
        rest = list(a[1:])
        if rest and text_of(rest[0]) is None \
                and not isinstance(rest[0], CellArray):
            port = iscal(name, rest.pop(0), "port",
                         lo=0, hi=3)
        if rest:
            opts = parse_opts(name, rest.pop(0))
        if rest:
            err(name, "آرگومان اضافی")
        per_slot = 7 if p["cp"] == "Normal" else 6
        sf = p["nsubframe"]
        sym = None
        if p["duplex"] == "FDD":
            if sf in (0, 5):
                pss_sym = (per_slot - 1) if sf == 0 \
                    else (2 * per_slot - 1)
                sym = pss_sym if which == "pss" \
                    else pss_sym - 1
        else:  # TDD, TS 36.211 6.11
            if which == "pss" and sf in (1, 6):
                sym = 2
            elif which == "sss" and sf in (0, 5):
                sym = 2 * per_slot - 1
        if sym is None:
            return format_indices(p, [(port, [])], opts)
        k_sub = 12 * p["nrb"]
        rows = list(range(k_sub // 2 - 31,
                          k_sub // 2 + 31))
        return format_indices(
            p, [(port, [(r, sym) for r in rows])], opts)

    def b_pss_indices(it, a):
        return sync_indices("ltePSSIndices", a, "pss")

    def b_sss_indices(it, a):
        return sync_indices("lteSSSIndices", a, "sss")

    override("ltePSSIndices", b_pss_indices,
             "TDD و پیش‌فرض پورت ۰ و opts فاصله‌دار "
             "(D2/D7/D8)")
    override("lteSSSIndices", b_sss_indices,
             "TDD و پیش‌فرض پورت ۰ و opts فاصله‌دار "
             "(D2/D7/D8)")

    def b_cell_rs_indices(it, a):
        name = "lteCellRSIndices"
        # normalize space-separated opts for the 638 core
        args = list(a)
        for i in range(1, len(args)):
            t = text_of(args[i])
            if t is not None and len(t.strip().split()) > 1:
                opts = parse_opts(name, args[i])
                args[i] = CellArray(
                    [[o] for o in sorted(opts)])
        return call_orig(name, it, args)

    override("lteCellRSIndices", b_cell_rs_indices,
             "opts فاصله‌دار؛ ستون آنتن پورت+مبنا (D7)")

    # ---------- D4: soft symbol demodulation -----------
    MOD_BITS = {"bpsk": 1, "qpsk": 2, "16qam": 4,
                "64qam": 6, "256qam": 8, "1024qam": 10}
    MOD_NORM = {2: math.sqrt(2), 4: math.sqrt(10),
                6: math.sqrt(42), 8: math.sqrt(170),
                10: math.sqrt(682)}

    def axis_llrs(y_axis, k, a):
        """Tosato-Bisaglia piecewise-linear LLRs for one
        PAM axis.  Levels are odd multiples of a; bit 0
        is the sign bit (0 -> positive), bits 1..k-1 are
        the nested Gray magnitude bits.  LLR_j is the
        signed distance from y to bit j's decision
        boundaries, positive when bit j is 1."""
        u = y_axis / a
        out = np.empty((len(u), k))
        # sign bit: bit 1 region is u < 0
        out[:, 0] = -y_axis
        # magnitude bit j: decision boundaries at odd
        # multiples of step=2^(k-j) in |u| (nested Gray
        # map); LLR is the signed distance to the
        # nearest boundary.  Bit 1 region: j=1 is
        # |u| > step (outer half); j>=2 bands alternate
        # starting with bit 1 at |u| < step.
        au = np.abs(u)
        for j in range(1, k):
            step = float(2 ** (k - j))
            # distance to nearest odd multiple of step
            frac = np.mod(au, 2 * step)
            dist = np.abs(frac - step)
            band = np.floor((au + step)
                            / (2 * step)).astype(int)
            if j == 1:
                sign = np.where(band % 2 == 1, 1.0, -1.0)
            else:
                sign = np.where(band % 2 == 0, 1.0, -1.0)
            out[:, j] = sign * dist * a
        return out

    def b_symbol_demodulate(it, a):
        name = "lteSymbolDemodulate"
        if not 2 <= len(a) <= 3:
            err(name, "out = lteSymbolDemodulate"
                      "(in,mod,dec)")
        dec = "soft"
        if len(a) == 3:
            dec = text_arg(name, a[2], "dec").lower()
            if dec not in ("soft", "hard"):
                err(name, "dec یکی از Soft/Hard است")
        if dec == "hard":
            return call_orig(name, it, a)
        mod = text_arg(name, a[1], "mod").lower() \
            .replace(" ", "").replace("-", "")
        if mod not in MOD_BITS:
            err(name, f"مدولاسیون ناشناخته: {mod}")
        qm = MOD_BITS[mod]
        sym = mat(name, a[0], "in", cx=True)
        if sym.shape[1] != 1:
            err(name, "in بردار ستونی است")
        y = sym.ravel()
        if mod == "bpsk":
            llr = -(y.real + y.imag) / math.sqrt(2)
            return llr.reshape(-1, 1)
        k = qm // 2
        a_step = 1.0 / MOD_NORM[qm]
        li = axis_llrs(y.real, k, a_step)
        lq = axis_llrs(y.imag, k, a_step)
        llr = np.empty((len(y), qm))
        llr[:, 0::2] = li
        llr[:, 1::2] = lq
        return llr.reshape(-1, 1)

    override("lteSymbolDemodulate", b_symbol_demodulate,
             "نرم خطی‌تکه‌ای Tosato با اندازه‌های "
             "مستند (D4)")

    # ---------- D5: convolutional code, short input ----
    GEN = (0o133, 0o171, 0o165)

    def bits_col(name, v):
        a = mat(name, v, "in")
        if a.shape[1] != 1 or not np.all(
                (a == 0) | (a == 1)):
            err(name, "in بردار ستونی دودویی است")
        return a.ravel().astype(int)

    def conv_encode_bits(b):
        k = len(b)
        streams = [[] for _ in range(3)]
        for i in range(k):
            reg = [int(b[(i - j) % k]) for j in range(7)]
            for s, g in enumerate(GEN):
                streams[s].append(sum(
                    reg[j] for j in range(7)
                    if (g >> (6 - j)) & 1) % 2)
        return np.array(streams[0] + streams[1]
                        + streams[2], dtype=float)

    def b_conv_encode(it, a):
        name = "lteConvolutionalEncode"
        if len(a) != 1:
            err(name, "out = lteConvolutionalEncode(in)")
        b = bits_col(name, a[0])
        if len(b) < 1:
            err(name, "in خالی نیست")
        return conv_encode_bits(b).reshape(-1, 1)

    override("lteConvolutionalEncode", b_conv_encode,
             "ورودی کوتاه‌تر از ۶ بیت، دم‌پیچ چرخه‌ای "
             "(D5)")

    def b_conv_decode(it, a):
        name = "lteConvolutionalDecode"
        if len(a) != 1:
            err(name, "out = lteConvolutionalDecode"
                      "(softBits)")
        soft = mat(name, a[0], "softBits")
        if soft.shape[1] != 1 or len(soft) % 3 \
                or len(soft) == 0:
            err(name, "softBits بردار ستونی با طول "
                      "مضرب 3 است")
        k = len(soft) // 3
        if k >= 6:
            return call_orig(name, it, a)
        llr = soft.ravel()
        best, best_bits = None, None
        for code in range(2 ** k):
            bits = np.array(
                [(code >> (k - 1 - j)) & 1
                 for j in range(k)], dtype=int)
            coded = conv_encode_bits(bits)
            score = float(np.sum((2 * coded - 1) * llr))
            if best is None or score > best:
                best, best_bits = score, bits
        return best_bits.astype(float).reshape(-1, 1)

    override("lteConvolutionalDecode", b_conv_decode,
             "ورودی کوتاه ML دقیق (D5)")

    # ---------- D6: precoding + OSFBC decode -----------
    # TS 36.211 Table 6.3.4.2.3-2 generating vectors
    _r2 = 1 / math.sqrt(2)
    U4 = [
        [1, -1, -1, -1],
        [1, -1j, 1, 1j],
        [1, 1, -1, 1],
        [1, 1j, 1, -1j],
        [1, (-1 - 1j) * _r2, -1j, (1 - 1j) * _r2],
        [1, (1 - 1j) * _r2, 1j, (-1 - 1j) * _r2],
        [1, (1 + 1j) * _r2, -1j, (-1 + 1j) * _r2],
        [1, (-1 + 1j) * _r2, 1j, (1 + 1j) * _r2],
        [1, -1, 1, 1],
        [1, -1j, -1, -1j],
        [1, 1, 1, -1],
        [1, 1j, -1, 1j],
        [1, -1, -1, 1],
        [1, -1, 1, -1],
        [1, 1, -1, -1],
        [1, 1, 1, 1],
    ]
    # column sets {s} per (codebook index, layers-1)
    COLS4 = [
        [(1,), (1, 4), (1, 2, 4), (1, 2, 3, 4)],
        [(1,), (1, 2), (1, 2, 3), (1, 2, 3, 4)],
        [(1,), (1, 2), (1, 2, 3), (3, 2, 1, 4)],
        [(1,), (1, 2), (1, 2, 3), (3, 2, 1, 4)],
        [(1,), (1, 4), (1, 2, 4), (1, 2, 3, 4)],
        [(1,), (1, 4), (1, 2, 4), (1, 2, 3, 4)],
        [(1,), (1, 3), (1, 3, 4), (1, 3, 2, 4)],
        [(1,), (1, 3), (1, 3, 4), (1, 3, 2, 4)],
        [(1,), (1, 2), (1, 2, 4), (1, 2, 3, 4)],
        [(1,), (1, 4), (1, 3, 4), (1, 2, 3, 4)],
        [(1,), (1, 3), (1, 2, 3), (1, 3, 2, 4)],
        [(1,), (1, 3), (1, 3, 4), (1, 3, 2, 4)],
        [(1,), (1, 2), (1, 2, 3), (1, 2, 3, 4)],
        [(1,), (1, 3), (1, 2, 3), (1, 3, 2, 4)],
        [(1,), (1, 3), (1, 2, 3), (1, 3, 2, 4)],
        [(1,), (1, 2), (1, 2, 3), (1, 2, 3, 4)],
    ]

    def codebook4(idx, v):
        u = np.array(U4[idx], dtype=complex)
        w = np.eye(4) - 2 * np.outer(u, np.conj(u)) \
            / np.vdot(u, u)
        cols = [c - 1 for c in COLS4[idx][v - 1]]
        return w[:, cols] / math.sqrt(v)

    def codebook2(idx, v):
        if v == 1:
            if idx > 3:
                err("lteDLPrecode", "codebook در [0,3] است")
            return np.array(
                [[1], [[1, -1, 1j, -1j][idx]]],
                dtype=complex) / math.sqrt(2)
        if idx > 2:
            err("lteDLPrecode", "codebook در [0,2] است")
        mats = [
            [[1, 0], [0, 1]],
            [[1, 1], [1, -1]],
            [[1, 1], [1j, -1j]],
        ]
        return np.array(mats[idx], dtype=complex) \
            / math.sqrt(2)

    def b_dl_precode(it, a):
        name = "lteDLPrecode"
        if len(a) == 3 and isinstance(a[0], StructArray):
            enb = enb_params(name, a[0], need_rb=False)
            chs = fields_of(name, a[1], "chs")
            scheme = str(ftext(chs, "TxScheme", "Port0"))
            ntx = enb["cellrefp"]
            codebook = fnum(chs, "Codebookidx")
            if codebook is None:
                codebook = fnum(chs, "PMI")
            if codebook is None:
                pmi_set = chs.get("PMISet")
                if pmi_set is not None:
                    vals = np.asarray(
                        as_array(pmi_set),
                        dtype=float).ravel()
                    if len(vals) != 1:
                        err(name, "PMISet چندمقداری "
                                  "(زیرباند) ساخته نشده "
                                  "است (D6 سنجاق)")
                    codebook = float(vals[0])
            codebook = int(codebook) \
                if codebook is not None else 0
            layers = mat(name, a[2], "in", cx=True)
        elif len(a) == 4:
            layers = mat(name, a[0], "in", cx=True)
            ntx = iscal(name, a[1], "ntxants", lo=1, hi=8)
            scheme = text_arg(name, a[2], "txscheme")
            codebook = iscal(name, a[3], "codebook",
                             lo=0, hi=15)
        else:
            err(name, "out = lteDLPrecode(in,ntxants,"
                      "txscheme,codebook)")
        v = layers.shape[1]
        scheme_key = scheme.replace(" ", "").lower()
        if scheme_key == "port0":
            if v != 1:
                err(name, "Port0 یک لایه می‌خواهد")
            return layers.copy()
        if scheme_key == "txdiversity":
            if ntx == 1:
                return layers.copy()
            if ntx == 2:
                if v != 2:
                    err(name, "TxDiversity دوآنتنه دو "
                              "لایه می‌خواهد")
                out = np.empty((2 * len(layers), 2),
                               dtype=complex)
                out[0::2, 0] = layers[:, 0]
                out[1::2, 0] = layers[:, 1]
                out[0::2, 1] = -np.conj(layers[:, 1])
                out[1::2, 1] = np.conj(layers[:, 0])
                return out / math.sqrt(2)
            if ntx == 4:
                if v != 4:
                    err(name, "TxDiversity چهارآنتنه "
                              "چهار لایه می‌خواهد")
                # SFBC+FSTD, TS 36.211 6.3.4.3:
                # ports (0,2) on subcarrier pair 1,
                # ports (1,3) on pair 2
                x = layers
                out = np.zeros((4 * len(x), 4),
                               dtype=complex)
                out[0::4, 0] = x[:, 0]
                out[0::4, 2] = -np.conj(x[:, 1])
                out[1::4, 0] = x[:, 1]
                out[1::4, 2] = np.conj(x[:, 0])
                out[2::4, 1] = x[:, 2]
                out[2::4, 3] = -np.conj(x[:, 3])
                out[3::4, 1] = x[:, 3]
                out[3::4, 3] = np.conj(x[:, 2])
                return out / math.sqrt(2)
            err(name, "TxDiversity فقط ۱/۲/۴ آنتنه است")
        if scheme_key == "spatialmux":
            if ntx == 2 and v in (1, 2):
                w = codebook2(codebook, v)
            elif ntx == 4 and 1 <= v <= 4:
                w = codebook4(codebook, v)
            else:
                err(name, "SpatialMux فقط دوآنتنه "
                          "(۱/۲ لایه) و چهارآنتنه "
                          "(۱ تا ۴ لایه) است (D6)")
            return layers @ w.T
        if scheme_key == "cdd":
            if v < 2 or ntx not in (2, 4) or v > ntx:
                err(name, "CDD دست‌کم دو لایه و ۲/۴ "
                          "آنتن می‌خواهد (D6)")
            # y(i) = W(i) D(i) U x(i), TS 36.211
            # 6.3.4.2.2; U_mn = exp(-j2pi*m*n/v)/sqrt(v),
            # D(i) = diag(exp(-j2pi*i*m/v))
            m = np.arange(v)
            umat = np.exp(-2j * np.pi
                          * np.outer(m, m) / v) \
                / math.sqrt(v)
            out = np.empty((len(layers), ntx),
                           dtype=complex)
            for i in range(len(layers)):
                if ntx == 2:
                    w = codebook2(0, v)
                else:
                    idx = 12 + ((i // v) % 4)
                    w = codebook4(idx, v)
                dvec = np.exp(-2j * np.pi * i * m / v)
                out[i] = w @ (dvec * (umat @ layers[i]))
            return out
        err(name, f"txscheme ساخته نشده است: {scheme} "
                  "(D6 سنجاق)")

    override("lteDLPrecode", b_dl_precode,
             "SpatialMux چهارآنتنه و CDD و TxDiversity "
             "چهارآنتنه (D6)")

    def osfbc_pair(r0, r1, h):
        """h: (NRx,2) channel for the active port pair.
        Returns (x0,x1,denom) inverting the 1/sqrt(2)
        SFBC of ext_fuzz638."""
        denom = np.sum(np.abs(h) ** 2)
        if denom == 0:
            err("lteTransmitDiversityDecode",
                "hest صفر است")
        x0 = math.sqrt(2) * np.sum(
            np.conj(h[:, 0]) * r0
            + h[:, 1] * np.conj(r1)) / denom
        x1 = math.sqrt(2) * np.sum(
            np.conj(h[:, 0]) * r1
            - h[:, 1] * np.conj(r0)) / denom
        return x0, x1, denom

    def b_td_decode(it, a):
        name = "lteTransmitDiversityDecode"
        if len(a) != 2:
            err(name, "[out,csi] = "
                      "lteTransmitDiversityDecode"
                      "(in,hest)")
        rx = mat(name, a[0], "in", cx=True)
        hest = arr(name, a[1], "hest", cx=True)
        if hest.ndim == 2:
            hest = hest[:, None, :]
        if hest.ndim != 3 or hest.shape[0] != len(rx) \
                or hest.shape[1] != rx.shape[1]:
            err(name, "hest اندازهٔ M×NRx×CellRefP است")
        if hest.shape[2] not in (2, 4):
            err(name, "رمزگشایی فقط دو و چهارآنتنه "
                      "است (D6)")
        if len(rx) % 2:
            err(name, "شمار نمادها زوج است")
        out = np.empty(len(rx), dtype=complex)
        csi = np.empty(len(rx))
        if hest.shape[2] == 2:
            for i in range(0, len(rx), 2):
                h = hest[i:i + 2].mean(axis=0)
                x0, x1, denom = osfbc_pair(
                    rx[i], rx[i + 1], h)
                out[i], out[i + 1] = x0, x1
                csi[i] = csi[i + 1] = denom / 2
        else:
            if len(rx) % 4:
                err(name, "شمار نمادها مضرب ۴ است")
            for i in range(0, len(rx), 4):
                # pair 1: ports (0,2); pair 2: ports (1,3)
                h1 = hest[i:i + 2][:, :, [0, 2]] \
                    .mean(axis=0)
                x0, x1, d1 = osfbc_pair(
                    rx[i], rx[i + 1], h1)
                h2 = hest[i + 2:i + 4][:, :, [1, 3]] \
                    .mean(axis=0)
                x2, x3, d2 = osfbc_pair(
                    rx[i + 2], rx[i + 3], h2)
                out[i:i + 4] = [x0, x1, x2, x3]
                csi[i:i + 2] = d1 / 2
                csi[i + 2:i + 4] = d2 / 2
        return multi_out(it, [out.reshape(-1, 1),
                              csi.reshape(-1, 1)])

    override("lteTransmitDiversityDecode", b_td_decode,
             "OSFBC چهارآنتنه SFBC+FSTD (D6)")

    return S
