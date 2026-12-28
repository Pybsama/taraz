"""گام ۶۳۸ — هستهٔ محاسباتی LTE Toolbox (لاین ۲).

۲۴ نام مستند و غایب در آغاز لاین (builtin=5058):
lteDLResourceGridSize و lteOFDMInfo و lteOFDMModulate و
lteOFDMDemodulate و lteSCFDMAInfo و lteSCFDMAModulate و
lteSCFDMADemodulate و ltePSS و lteSSS و lteCellRS و
lteCellRSIndices و ltePSSIndices و lteSSSIndices و
ltePRBS و lteSymbolModulate و lteSymbolDemodulate و
lteCRCEncode و lteCRCDecode و lteConvolutionalEncode و
lteConvolutionalDecode و lteRateMatchConvolutional و
lteRateRecoverConvolutional و lteDLPrecode و
lteTransmitDiversityDecode. قراردادها از صفحه‌های رسمی
MathWorks و TS 36.211/36.212؛ انحراف‌ها D1 تا D8 در
fuzz638-fa.md. ثبت با glob خودکار ext_*.py؛ mr.py دست
نخورد و هیچ نام موجودی override نمی‌شود.
lteTransmitDiversityPrecode نام مستندی نیست (پیش‌کدگذاری
تنوع ارسال در lteDLPrecode است) و ساخته نشد.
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
    cat = "LTE"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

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

    def bits_col(name, v, what="in", allow_filler=False):
        a = mat(name, v, what)
        ok = (a == 0) | (a == 1)
        if allow_filler:
            ok = ok | (a == -1)
        if a.shape[1] != 1 or not np.all(ok):
            err(name, f"{what} بردار ستونی دودویی است")
        return a.ravel()

    # ---------- enb / ue parameter structs ----------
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
        scs = fnum(d, "SubcarrierSpacing", 15)
        if scs != 15:
            err(name, "SubcarrierSpacing غیر 15 ساخته "
                      "نشده است (D1)")
        return {"nrb": int(nrb), "cp": cp_of(
                    name, d, "CyclicPrefix"),
                "cellrefp": cellrefp, "ncellid": ncellid,
                "nsubframe": nsub, "duplex": duplex,
                "windowing": None if wind is None
                else int(wind), "d": d}

    def ue_params(name, v):
        d = fields_of(name, v, "ue")
        if "NBULSubcarrierSpacing" in d:
            err(name, "NB-IoT ساخته نشده است (D1)")
        nrb = fnum(d, "NULRB")
        if nrb is None:
            err(name, "ue.NULRB لازم است")
        if nrb != int(nrb) or not 6 <= nrb <= 110:
            err(name, "NULRB عدد صحیح در [6,110] است")
        wind = fnum(d, "Windowing")
        if wind is not None and (wind != int(wind)
                                 or wind < 0):
            err(name, "Windowing عدد صحیح نامنفی است")
        return {"nrb": int(nrb), "cp": cp_of(
                    name, d, "CyclicPrefixUL"),
                "windowing": None if wind is None
                else int(wind), "d": d}

    def symbols_per_subframe(cp):
        return 14 if cp == "Normal" else 12

    # ---------- OFDM / SC-FDMA numerology ----------
    DEFAULT_WINDOWING = {128: 4, 256: 6, 512: 4,
                         1024: 6, 2048: 8}

    def numerology(name, nrb, cp, windowing, nfft=None):
        if nfft is None:
            need = 12 * nrb / 0.85
            nfft = 1
            while nfft < need:
                nfft *= 2
        if nfft < 128 or nfft & (nfft - 1):
            err(name, "Nfft توان دوی دست‌کم 128 است (D1)")
        if windowing is None:
            windowing = DEFAULT_WINDOWING.get(nfft, 0)
        scale = nfft / 2048
        if cp == "Normal":
            base = [160] + [144] * 6 + [160] + [144] * 6
        else:
            base = [512] * 12
        cps = [int(round(x * scale)) for x in base]
        return {"nfft": nfft, "sr": nfft * 15000,
                "windowing": windowing, "cps": cps,
                "nrb": nrb, "cp": cp}

    def info_struct(info):
        return struct({
            "SamplingRate": one(info["sr"]),
            "Nfft": one(info["nfft"]),
            "Windowing": one(info["windowing"]),
            "CyclicPrefixLengths": np.array(
                [info["cps"]], dtype=float),
            "NSCPRB": one(12),
        })

    def b_dl_grid_size(it, a):
        name = "lteDLResourceGridSize"
        if len(a) != 1:
            err(name, "dims = lteDLResourceGridSize(enb)")
        p = enb_params(name, a[0])
        return np.array([[12 * p["nrb"],
                          symbols_per_subframe(p["cp"]),
                          p["cellrefp"]]], dtype=float)

    def b_ofdm_info(it, a):
        name = "lteOFDMInfo"
        if not 1 <= len(a) <= 2:
            err(name, "info = lteOFDMInfo(enb,Nfft)")
        p = enb_params(name, a[0])
        nfft = iscal(name, a[1], "Nfft", lo=1) \
            if len(a) == 2 else None
        return info_struct(numerology(
            name, p["nrb"], p["cp"], p["windowing"], nfft))

    def b_scfdma_info(it, a):
        name = "lteSCFDMAInfo"
        if len(a) != 1:
            err(name, "info = lteSCFDMAInfo(ue)")
        p = ue_params(name, a[0])
        return info_struct(numerology(
            name, p["nrb"], p["cp"], p["windowing"]))

    def modulate_wave(name, grid_v, info, half_shift):
        grid = arr(name, grid_v, "grid", cx=True)
        if grid.ndim == 2:
            grid = grid[:, :, None]
        if grid.ndim != 3:
            err(name, "grid آرایهٔ سه‌بعدی است")
        k_sub, nsym, nant = grid.shape
        if k_sub != 12 * info["nrb"]:
            err(name, "سطرهای grid برابر 12*NRB است")
        per = len(info["cps"])
        if nsym % per:
            err(name, "ستون‌های grid مضرب نماد زیرقاب است")
        nfft, win = info["nfft"], info["windowing"]
        cps = [info["cps"][i % per] for i in range(nsym)]
        total = sum(cps) + nsym * nfft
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
                ext = np.concatenate([t[-(cp + win):], t]) \
                    if win else np.concatenate([t[-cp:], t])
                if half_shift:
                    idx = np.arange(-(cp + win), nfft)
                    ext = ext * np.exp(1j * np.pi * idx
                                       / nfft)
                if win:
                    taper = 0.5 * (1 - np.cos(
                        np.pi * (np.arange(win) + 0.5) / win))
                    ext[:win] *= taper
                    ext[-win:] *= taper[::-1]
                start = pos - win
                for j, v in enumerate(ext):
                    wave[(start + j) % total, ant] += v
            pos += cp + nfft
        return wave

    def demodulate_wave(name, wave_v, info, half_shift,
                        cpfraction):
        wave = arr(name, wave_v, "waveform", cx=True)
        if wave.ndim == 1:
            wave = wave.reshape(-1, 1)
        if wave.ndim != 2:
            err(name, "waveform ماتریس است")
        per = len(info["cps"])
        per_sub = sum(info["cps"]) + per * info["nfft"]
        if wave.shape[0] % per_sub:
            err(name, "طول waveform مضرب زیرقاب است")
        nsub = wave.shape[0] // per_sub
        nsym = nsub * per
        nfft, win = info["nfft"], info["windowing"]
        k_sub = 12 * info["nrb"]
        grid = np.zeros((k_sub, nsym, wave.shape[1]),
                        dtype=complex)
        pos = 0
        for i in range(nsym):
            cp = info["cps"][i % per]
            shift = int(round((1 - cpfraction) * cp))
            start = pos + cp - shift
            seg = wave[start:start + nfft, :]
            if seg.shape[0] < nfft:  # wrap circularly
                seg = np.vstack(
                    [seg, wave[:nfft - seg.shape[0], :]])
            if half_shift:
                idx = np.arange(-shift, nfft - shift)
                seg = seg * np.exp(-1j * np.pi * idx
                                   / nfft)[:, None]
            spec = np.fft.fft(seg, axis=0)
            # window began `shift` samples before the FFT
            # part: undo the cyclic-shift phase ramp
            ramp = np.exp(2j * np.pi * shift
                          * np.arange(nfft) / nfft)
            spec = spec * ramp[:, None]
            for ant in range(wave.shape[1]):
                grid[k_sub // 2:, i, ant] = \
                    spec[1:k_sub // 2 + 1, ant]
                grid[:k_sub // 2, i, ant] = \
                    spec[nfft - k_sub // 2:, ant]
            pos += cp + nfft
        return grid

    def b_ofdm_modulate(it, a):
        name = "lteOFDMModulate"
        if not 2 <= len(a) <= 4:
            err(name, "[wave,info] = "
                      "lteOFDMModulate(enb,grid,windowing,"
                      "Nfft)")
        p = enb_params(name, a[0])
        wind = p["windowing"]
        if len(a) >= 3:
            wind = iscal(name, a[2], "windowing", lo=0)
        nfft = iscal(name, a[3], "Nfft", lo=1) \
            if len(a) == 4 else None
        info = numerology(name, p["nrb"], p["cp"], wind,
                          nfft)
        wave = modulate_wave(name, a[1], info, False)
        return multi_out(it, [wave, info_struct(info)])

    def b_ofdm_demodulate(it, a):
        name = "lteOFDMDemodulate"
        if not 2 <= len(a) <= 3:
            err(name, "grid = lteOFDMDemodulate"
                      "(enb,waveform,cpfraction)")
        p = enb_params(name, a[0])
        cpf = 0.55
        if len(a) == 3:
            cpf = scalar(name, a[2], "cpfraction")
            if not 0 <= cpf <= 1:
                err(name, "cpfraction در [0,1] است")
        info = numerology(name, p["nrb"], p["cp"],
                          p["windowing"])
        return demodulate_wave(name, a[1], info, False,
                               cpf)

    def b_scfdma_modulate(it, a):
        name = "lteSCFDMAModulate"
        if not 2 <= len(a) <= 3:
            err(name, "[wave,info] = "
                      "lteSCFDMAModulate(ue,grid,windowing)")
        p = ue_params(name, a[0])
        wind = p["windowing"]
        if len(a) == 3:
            wind = iscal(name, a[2], "windowing", lo=0)
        info = numerology(name, p["nrb"], p["cp"], wind)
        wave = modulate_wave(name, a[1], info, True)
        return multi_out(it, [wave, info_struct(info)])

    def b_scfdma_demodulate(it, a):
        name = "lteSCFDMADemodulate"
        if not 2 <= len(a) <= 3:
            err(name, "grid = lteSCFDMADemodulate"
                      "(ue,waveform,cpfraction)")
        p = ue_params(name, a[0])
        cpf = 0.55
        if len(a) == 3:
            cpf = scalar(name, a[2], "cpfraction")
            if not 0 <= cpf <= 1:
                err(name, "cpfraction در [0,1] است")
        info = numerology(name, p["nrb"], p["cp"],
                          p["windowing"])
        return demodulate_wave(name, a[1], info, True, cpf)

    # ---------- PRBS (TS 36.211 7.2, Gold, Nc=1600) -----
    def prbs_seq(cinit, start, count):
        total = 1600 + start + count
        x1 = [0] * (total + 31)
        x2 = [0] * (total + 31)
        x1[0] = 1
        for i in range(31):
            x2[i] = (cinit >> i) & 1
        for n in range(total):
            x1[n + 31] = x1[n + 3] ^ x1[n]
            x2[n + 31] = x2[n + 3] ^ x2[n + 2] \
                ^ x2[n + 1] ^ x2[n]
        return np.array([x1[1600 + start + i]
                         ^ x2[1600 + start + i]
                         for i in range(count)], dtype=float)

    def b_prbs(it, a):
        name = "ltePRBS"
        if not 2 <= len(a) <= 3:
            err(name, "[seq,cinit] = ltePRBS(cinit,n)")
        cinit = iscal(name, a[0], "cinit", lo=0,
                      hi=2 ** 31 - 1)
        nv_ = mat(name, a[1], "n").ravel()
        if len(nv_) == 1:
            start, count = 0, int(nv_[0])
        elif len(nv_) == 2:
            start, count = int(nv_[0]), int(nv_[1])
        else:
            err(name, "n اسکالر یا [p m] است")
        if start < 0 or count < 0:
            err(name, "n نامنفی است")
        mapping = "binary"
        if len(a) == 3:
            mapping = text_arg(name, a[2],
                               "mapping").lower()
            if mapping not in ("binary", "signed"):
                err(name, "mapping یکی از binary/signed")
        seq = prbs_seq(cinit, start, count)
        if mapping == "signed":
            seq = 1 - 2 * seq
        return multi_out(it, [seq.reshape(-1, 1),
                              one(cinit)])

    # ---------- PSS / SSS (TS 36.211 6.11) ---------------
    def b_pss(it, a):
        name = "ltePSS"
        if len(a) != 1:
            err(name, "sym = ltePSS(enb)")
        p = enb_params(name, a[0], need_rb=False)
        u = (25, 29, 34)[p["ncellid"] % 3]
        n = np.arange(62)
        phase = np.where(
            n <= 30, n * (n + 1), (n + 1) * (n + 2))
        return np.exp(-1j * np.pi * u * phase
                      / 63).reshape(-1, 1)

    def m_seq31(taps):
        x = [0, 0, 0, 0, 1]
        while len(x) < 31:
            i = len(x) - 5
            x.append(sum(x[i + t] for t in taps) % 2)
        return np.array(x[:31])

    def b_sss(it, a):
        name = "lteSSS"
        if len(a) != 1:
            err(name, "sym = lteSSS(enb)")
        p = enb_params(name, a[0], need_rb=False)
        nid1, nid2 = p["ncellid"] // 3, p["ncellid"] % 3
        q_prime = nid1 // 30
        q = (nid1 + q_prime * (q_prime + 1) // 2) // 30
        m_prime = nid1 + q * (q + 1) // 2
        m0 = m_prime % 31
        m1 = (m0 + m_prime // 31 + 1) % 31
        s_t = m_seq31([0, 2])          # x^5+x^2+1
        c_t = m_seq31([0, 3])          # x^5+x^3+1
        z_t = m_seq31([0, 1, 2, 4])    # x^5+x^4+x^2+x+1
        n = np.arange(31)
        s0 = 1 - 2 * s_t[(n + m0) % 31]
        s1 = 1 - 2 * s_t[(n + m1) % 31]
        c0 = 1 - 2 * c_t[(n + nid2) % 31]
        c1 = 1 - 2 * c_t[(n + nid2 + 3) % 31]
        z0 = 1 - 2 * z_t[(n + (m0 % 8)) % 31]
        z1 = 1 - 2 * z_t[(n + (m1 % 8)) % 31]
        d = np.empty(62)
        if p["nsubframe"] < 5:
            d[0::2] = s0 * c0
            d[1::2] = s1 * c1 * z0
        else:
            d[0::2] = s1 * c0
            d[1::2] = s0 * c1 * z1
        return d.astype(complex).reshape(-1, 1)

    # ---------- indices ----------------------------------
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
                    opts.add(t.strip().lower())
        else:
            opts.add(text_arg(name, v, "opts").lower())
        bad = opts - {"ind", "sub", "0based", "1based"}
        if bad:
            err(name, f"opts ناشناخته: {sorted(bad)}")
        return opts

    def format_indices(name, p, subs_by_port, opts):
        """subs_by_port: list of (port, [(row0,sym0),...])"""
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
        if p["duplex"] != "FDD":
            err(name, "شاخص همگام‌سازی TDD ساخته نشده "
                      "است (D2)")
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
        if sf not in (0, 5):
            return format_indices(name, p, [(port, [])],
                                  opts)
        # FDD: PSS last symbol of slot 0/10, SSS symbol
        # before it; subframe 5 uses the second slot
        pss_sym = (per_slot - 1) if sf == 0 \
            else (2 * per_slot - 1)
        sym = pss_sym if which == "pss" else pss_sym - 1
        k_sub = 12 * p["nrb"]
        rows = list(range(k_sub // 2 - 31, k_sub // 2 + 31))
        return format_indices(
            name, p, [(port, [(r, sym) for r in rows])],
            opts)

    def b_pss_indices(it, a):
        return sync_indices("ltePSSIndices", a, "pss")

    def b_sss_indices(it, a):
        return sync_indices("lteSSSIndices", a, "sss")

    # ---------- Cell RS (TS 36.211 6.10.1) ---------------
    def crs_positions(p, port):
        """[(row0, sym0, slot, l)] in mapping order."""
        vshift = p["ncellid"] % 6
        out = []
        second = 4 if p["cp"] == "Normal" else 3
        per_slot = 7 if p["cp"] == "Normal" else 6
        for slot_in_sf in (0, 1):
            ns = 2 * p["nsubframe"] + slot_in_sf
            if port == 0:
                spots = [(0, 0), (second, 3)]
            elif port == 1:
                spots = [(0, 3), (second, 0)]
            elif port == 2:
                spots = [(1, 3 * (ns % 2))]
            else:
                spots = [(1, 3 + 3 * (ns % 2))]
            for l, v in spots:
                sym = slot_in_sf * per_slot + l
                for m in range(2 * p["nrb"]):
                    row = 6 * m + (v + vshift) % 6
                    out.append((row, sym, ns, l, m))
        return out

    def ports_arg(name, a, p):
        """(ports, opts) from optional args after enb."""
        ports = list(range(p["cellrefp"]))
        opts = set()
        rest = list(a)
        if rest and text_of(rest[0]) is None \
                and not isinstance(rest[0], CellArray):
            vals = mat(name, rest.pop(0),
                       "ports").ravel()
            ports = []
            for v in vals:
                if v != int(v) or not 0 <= v <= 3:
                    err(name, "ports در [0,3] است")
                ports.append(int(v))
        if rest:
            opts = parse_opts(name, rest.pop(0))
        if rest:
            err(name, "آرگومان اضافی")
        return ports, opts

    def b_cell_rs_indices(it, a):
        name = "lteCellRSIndices"
        if not 1 <= len(a) <= 3:
            err(name, "ind = lteCellRSIndices"
                      "(enb,ports,opts)")
        p = enb_params(name, a[0])
        ports, opts = ports_arg(name, a[1:], p)
        subs = [(port, [(r, s) for r, s, *_ in
                         crs_positions(p, port)])
                for port in ports]
        return format_indices(name, p, subs, opts)

    def b_cell_rs(it, a):
        name = "lteCellRS"
        if not 1 <= len(a) <= 2:
            err(name, "sym = lteCellRS(enb,port)")
        p = enb_params(name, a[0])
        ports, _ = ports_arg(name, a[1:], p)
        ncp = 1 if p["cp"] == "Normal" else 0
        out = []
        cache = {}
        for port in ports:
            for row, sym, ns, l, m in crs_positions(p,
                                                    port):
                key = (ns, l)
                if key not in cache:
                    cinit = (1024 * (7 * (ns + 1) + l + 1)
                             * (2 * p["ncellid"] + 1)
                             + 2 * p["ncellid"] + ncp)
                    cache[key] = prbs_seq(cinit, 0, 440)
                c = cache[key]
                mm = m + 110 - p["nrb"]
                out.append(((1 - 2 * c[2 * mm])
                            + 1j * (1 - 2 * c[2 * mm + 1]))
                           / math.sqrt(2))
        return np.array(out, dtype=complex).reshape(-1, 1)

    # ---------- symbol modulation (TS 36.211 7.1) --------
    MOD_BITS = {"bpsk": 1, "qpsk": 2, "16qam": 4,
                "64qam": 6, "256qam": 8, "1024qam": 10}

    def mod_of(name, v):
        t = text_arg(name, v, "mod").lower() \
            .replace(" ", "").replace("-", "")
        if t not in MOD_BITS:
            err(name, f"مدولاسیون ناشناخته: {t}")
        return t

    def constellation(mod):
        qm = MOD_BITS[mod]
        if mod == "bpsk":
            return np.array([(1 + 1j), -(1 + 1j)],
                            dtype=complex) / math.sqrt(2)
        k = qm // 2
        norm = {2: math.sqrt(2), 4: math.sqrt(10),
                6: math.sqrt(42), 8: math.sqrt(170),
                10: math.sqrt(682)}[qm]

        def axis_level(bits):
            # TS 36.211 nested form: sign bit first
            # (0 -> +), then Gray magnitude bits; e.g.
            # 64QAM: s*(4 - t1*(2 - t2)), t = 1-2b
            if k == 1:
                return 1 - 2 * bits[0]

            def rec(j):
                if j == k - 1:
                    return 2 - (1 - 2 * bits[j])
                return 2 ** (k - j) \
                    - (1 - 2 * bits[j]) * rec(j + 1)

            return (1 - 2 * bits[0]) * rec(1)

        pts = np.empty(2 ** qm, dtype=complex)
        for code in range(2 ** qm):
            bits = [(code >> (qm - 1 - j)) & 1
                    for j in range(qm)]
            pts[code] = (axis_level(bits[0::2])
                         + 1j * axis_level(bits[1::2])) \
                / norm
        return pts

    def b_symbol_modulate(it, a):
        name = "lteSymbolModulate"
        if len(a) != 2:
            err(name, "sym = lteSymbolModulate(in,mod)")
        mod = mod_of(name, a[1])
        qm = MOD_BITS[mod]
        b = bits_col(name, a[0]).astype(int)
        if len(b) % qm:
            err(name, "طول in مضرب بیت بر نماد است")
        pts = constellation(mod)
        codes = b.reshape(-1, qm).dot(
            2 ** np.arange(qm - 1, -1, -1))
        return pts[codes].reshape(-1, 1)

    def b_symbol_demodulate(it, a):
        name = "lteSymbolDemodulate"
        if not 2 <= len(a) <= 3:
            err(name, "out = lteSymbolDemodulate"
                      "(in,mod,dec)")
        mod = mod_of(name, a[1])
        qm = MOD_BITS[mod]
        dec = "soft"
        if len(a) == 3:
            dec = text_arg(name, a[2], "dec").lower()
            if dec not in ("soft", "hard"):
                err(name, "dec یکی از Soft/Hard است")
        sym = mat(name, a[0], "in", cx=True)
        if sym.shape[1] != 1:
            err(name, "in بردار ستونی است")
        y = sym.ravel()
        pts = constellation(mod)
        d2 = np.abs(y[:, None] - pts[None, :]) ** 2
        bitmat = np.array(
            [[(c >> (qm - 1 - j)) & 1 for j in range(qm)]
             for c in range(len(pts))])
        if dec == "hard":
            out = bitmat[np.argmin(d2, axis=1)] \
                .astype(float)
            return out.reshape(-1, 1)
        # soft: signed distance difference (positive =
        # bit 1), scaled so BPSK/QPSK points give the
        # documented magnitudes 1 and 1/sqrt(2) (D4)
        llr = np.empty((len(y), qm))
        for j in range(qm):
            d0 = np.sqrt(np.min(
                d2[:, bitmat[:, j] == 0], axis=1))
            d1 = np.sqrt(np.min(
                d2[:, bitmat[:, j] == 1], axis=1))
            llr[:, j] = (d0 - d1) / 2
        return llr.reshape(-1, 1)

    # ---------- CRC (TS 36.212 5.1.1) --------------------
    CRC_POLY = {
        "24a": [24, 23, 18, 17, 14, 11, 10, 7, 6, 5, 4,
                3, 1, 0],
        "24b": [24, 23, 6, 5, 1, 0],
        "16": [16, 12, 5, 0],
        "8": [8, 7, 4, 3, 1, 0],
    }

    def crc_args(name, a):
        if not 2 <= len(a) <= 3:
            err(name, f"out = {name}(blk,poly,mask)")
        poly = text_arg(name, a[1], "poly").lower()
        if poly not in CRC_POLY:
            err(name, "poly یکی از '8'/'16'/'24A'/'24B'")
        mask = iscal(name, a[2], "mask", lo=0) \
            if len(a) == 3 else 0
        data = mat(name, a[0], "blk")
        ok = (data == 0) | (data == 1) | (data == -1)
        if not np.all(ok):
            err(name, "blk دودویی است (‎-1 بیت پرکننده)")
        return data, poly, mask

    def crc_parity(col, poly):
        deg = CRC_POLY[poly][0]
        taps = [deg - 1 - t
                for t in CRC_POLY[poly][1:]]
        reg = [0] * deg
        for b in col:
            fb = int(b) ^ reg[0]
            reg = reg[1:] + [0]
            if fb:
                for t in taps:
                    if t < deg:
                        reg[t] ^= 1
        return np.array(reg, dtype=int)

    def mask_bits(mask, deg):
        return np.array([(mask >> (deg - 1 - i)) & 1
                         for i in range(deg)], dtype=int)

    def b_crc_encode(it, a):
        name = "lteCRCEncode"
        data, poly, mask = crc_args(name, a)
        deg = CRC_POLY[poly][0]
        cols = []
        for c in range(data.shape[1]):
            col = np.where(data[:, c] < 0, 0, data[:, c])
            par = crc_parity(col, poly) \
                ^ mask_bits(mask, deg)
            cols.append(np.concatenate([data[:, c], par]))
        return np.array(cols).T

    def b_crc_decode(it, a):
        name = "lteCRCDecode"
        data, poly, mask = crc_args(name, a)
        deg = CRC_POLY[poly][0]
        if data.shape[0] <= deg:
            err(name, "blk از طول CRC بلندتر است")
        blk = data[:-deg]
        errs = []
        for c in range(data.shape[1]):
            col = np.where(blk[:, c] < 0, 0, blk[:, c])
            diff = data[-deg:, c].astype(int) \
                ^ crc_parity(col, poly)
            val = 0
            for bit in diff:
                val = (val << 1) | int(bit)
            errs.append(val ^ mask)
        errv = np.array(errs, dtype=float).reshape(1, -1) \
            if len(errs) > 1 else one(errs[0])
        return multi_out(it, [blk.astype(float), errv])

    # ---------- convolutional code (TS 36.212 5.1.3.1) ---
    GEN = (0o133, 0o171, 0o165)

    def b_conv_encode(it, a):
        name = "lteConvolutionalEncode"
        if len(a) != 1:
            err(name, "out = lteConvolutionalEncode(in)")
        b = bits_col(name, a[0]).astype(int)
        if len(b) < 6:
            err(name, "in دست‌کم 6 بیت است (D5)")
        # tail-biting: register preloaded with last 6
        # bits, newest first
        state = [int(b[-1 - j]) for j in range(6)]
        streams = [[] for _ in range(3)]
        for bit in b:
            reg = [int(bit)] + state
            for s, g in enumerate(GEN):
                streams[s].append(sum(
                    reg[j] for j in range(7)
                    if (g >> (6 - j)) & 1) % 2)
            state = [int(bit)] + state[:5]
        return np.array(streams[0] + streams[1]
                        + streams[2],
                        dtype=float).reshape(-1, 1)

    def b_conv_decode(it, a):
        name = "lteConvolutionalDecode"
        if len(a) != 1:
            err(name, "out = lteConvolutionalDecode"
                      "(softBits)")
        soft = mat(name, a[0], "softBits")
        if soft.shape[1] != 1 or len(soft) % 3:
            err(name, "softBits بردار ستونی با طول "
                      "مضرب 3 است")
        k = len(soft) // 3
        if k < 6:
            err(name, "softBits دست‌کم 18 عضو است (D5)")
        llr = soft.ravel().reshape(3, k).T  # (k,3) G0G1G2
        # transitions: state = previous 6 bits, newest
        # in bit 5; coded bits per (state, input)
        coded = np.zeros((64, 2, 3), dtype=int)
        nxt = np.zeros((64, 2), dtype=int)
        for s in range(64):
            prev = [(s >> (5 - j)) & 1 for j in range(6)]
            for bit in (0, 1):
                reg = [bit] + prev
                for gi, g in enumerate(GEN):
                    coded[s, bit, gi] = sum(
                        reg[j] for j in range(7)
                        if (g >> (6 - j)) & 1) % 2
                nxt[s, bit] = ((bit << 5) | (s >> 1)) & 63
        # branch score: soft > 0 favours bit 1
        sign = 2 * coded - 1            # (64,2,3)
        branch = sign @ llr.T           # (64,2,k)
        best = None
        # exact tail-biting ML: try every start state,
        # require end state == start state (D5)
        for s0 in range(64):
            metric = np.full(64, -1e100)
            metric[s0] = 0.0
            back = np.zeros((k, 64), dtype=int)
            # predecessor states of ns: s = ((ns&31)<<1)|x,
            # input bit = ns>>5
            s_idx = ((np.arange(64) & 31) << 1)[:, None] \
                + np.array([0, 1])[None, :]
            bit_idx = (np.arange(64) >> 5)[:, None] \
                + np.zeros((1, 2), dtype=int)
            for i in range(k):
                cand = metric[s_idx] \
                    + branch[s_idx, bit_idx, i]
                choice = np.argmax(cand, axis=1)
                metric = cand[np.arange(64), choice]
                back[i] = s_idx[np.arange(64), choice]
            score = metric[s0]
            if best is None or score > best[0]:
                state = s0
                bits = np.empty(k)
                for i in range(k - 1, -1, -1):
                    bits[i] = (state >> 5) & 1
                    state = int(back[i, state])
                best = (score, bits)
        return best[1].reshape(-1, 1)

    # ---------- rate matching (TS 36.212 5.1.4.2) --------
    SUBBLOCK_PERM = [0, 16, 8, 24, 4, 20, 12, 28, 2, 18,
                     10, 26, 6, 22, 14, 30, 1, 17, 9, 25,
                     5, 21, 13, 29, 3, 19, 11, 27, 7, 23,
                     15, 31]

    def subblock_interleave(stream):
        """stream: list with None for dummy; returns
        interleaved list (length R*32)."""
        d = len(stream)
        r = math.ceil(d / 32)
        nd = r * 32 - d
        padded = [None] * nd + list(stream)
        # write row-wise into R x 32, permute columns,
        # read column-wise
        mat_ = [padded[i * 32:(i + 1) * 32]
                for i in range(r)]
        out = []
        for j in range(32):
            col = SUBBLOCK_PERM[j]
            for i in range(r):
                out.append(mat_[i][col])
        return out

    def rate_match_buffer(streams):
        """streams: 3 lists; returns circular buffer w
        (with None dummies)."""
        v = [subblock_interleave(s) for s in streams]
        kpi = len(v[0])
        w = list(v[0])
        for i in range(kpi):
            w.append(v[1][i])
            w.append(v[2][i])
        return w

    def b_rate_match(it, a):
        name = "lteRateMatchConvolutional"
        if len(a) != 2:
            err(name, "out = lteRateMatchConvolutional"
                      "(in,outlen)")
        outlen = iscal(name, a[1], "outlen", lo=1)
        data = mat(name, a[0], "in")
        if data.shape[1] != 1 or len(data) % 3:
            err(name, "in بردار ستونی با طول مضرب 3")
        ok = (data == 0) | (data == 1) | (data == -1)
        if not np.all(ok):
            err(name, "in دودویی است (‎-1 بیت پرکننده)")
        d = len(data) // 3
        streams = [[None if x < 0 else int(x)
                    for x in data[i * d:(i + 1) * d, 0]]
                   for i in range(3)]
        w = rate_match_buffer(streams)
        out = []
        i = 0
        while len(out) < outlen:
            v = w[i % len(w)]
            if v is not None:
                out.append(v)
            i += 1
            if i > 100 * len(w) + outlen:
                err(name, "بافر خالی است")
        return np.array(out, dtype=float).reshape(-1, 1)

    def b_rate_recover(it, a):
        name = "lteRateRecoverConvolutional"
        if len(a) != 2:
            err(name, "out = lteRateRecoverConvolutional"
                      "(in,inlen)")
        inlen = iscal(name, a[1], "inlen", lo=3)
        if inlen % 3:
            err(name, "inlen مضرب 3 است")
        soft = mat(name, a[0], "in")
        if soft.shape[1] != 1:
            err(name, "in بردار ستونی نرم است")
        d = inlen // 3
        # buffer positions of each original bit
        streams = [[(i, j) for j in range(d)]
                   for i in range(3)]
        w = rate_match_buffer(streams)
        acc = np.zeros((3, d))
        pos = 0
        taken = 0
        while taken < len(soft):
            v = w[pos % len(w)]
            if v is not None:
                acc[v[0], v[1]] += soft[taken, 0]
                taken += 1
            pos += 1
        return acc.ravel().reshape(-1, 1)

    # ---------- DL precoding (TS 36.211 6.3.4) -----------
    def b_dl_precode(it, a):
        name = "lteDLPrecode"
        if len(a) == 3 and isinstance(a[0], StructArray):
            enb = enb_params(name, a[0], need_rb=False)
            chs = fields_of(name, a[1], "chs")
            scheme = str(ftext(chs, "TxScheme",
                               "Port0"))
            ntx = enb["cellrefp"]
            codebook = int(fnum(chs, "PMI", 0))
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
            if ntx != 2 or v != 2:
                err(name, "TxDiversity چهارآنتنه ساخته "
                          "نشده است (D6)")
            out = np.empty((2 * len(layers), 2),
                           dtype=complex)
            out[0::2, 0] = layers[:, 0]
            out[1::2, 0] = layers[:, 1]
            out[0::2, 1] = -np.conj(layers[:, 1])
            out[1::2, 1] = np.conj(layers[:, 0])
            return out / math.sqrt(2)
        if scheme_key == "spatialmux":
            if ntx != 2 or v not in (1, 2):
                err(name, "SpatialMux فقط دوآنتنه ساخته "
                          "شده است (D6)")
            if v == 1:
                if codebook > 3:
                    err(name, "codebook در [0,3] است")
                w = np.array([[1],
                              [np.exp(1j * codebook
                                      * math.pi / 2)]],
                             dtype=complex)
                # PMI 1 is -1, 2 is +j, 3 is -j:
                w[1, 0] = [1, -1, 1j, -1j][codebook]
            else:
                if codebook > 2:
                    err(name, "codebook در [0,2] است")
                w = np.diag([1, [1, -1, 1j][codebook]]) \
                    .astype(complex)
            return layers @ w.T / math.sqrt(2)
        err(name, f"txscheme ساخته نشده است: {scheme} "
                  "(D6)")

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
        if hest.shape[2] != 2:
            err(name, "رمزگشایی چهارآنتنه ساخته نشده "
                      "است (D6)")
        if len(rx) % 2:
            err(name, "شمار نمادها زوج است")
        out = np.empty(len(rx), dtype=complex)
        csi = np.empty(len(rx))
        for i in range(0, len(rx), 2):
            h = hest[i:i + 2].mean(axis=0)  # (NRx,2)
            denom = np.sum(np.abs(h) ** 2)
            if denom == 0:
                err(name, "hest صفر است")
            r0, r1 = rx[i], rx[i + 1]
            x0 = math.sqrt(2) * np.sum(
                np.conj(h[:, 0]) * r0
                + h[:, 1] * np.conj(r1)) / denom
            x1 = math.sqrt(2) * np.sum(
                np.conj(h[:, 0]) * r1
                - h[:, 1] * np.conj(r0)) / denom
            out[i], out[i + 1] = x0, x1
            csi[i] = csi[i + 1] = denom / 2
        return multi_out(it, [out.reshape(-1, 1),
                              csi.reshape(-1, 1)])

    # ---------- registration ------------------------------
    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("lteDLResourceGridSize", b_dl_grid_size,
        "dims = lteDLResourceGridSize(enb)\n"
        "اندازهٔ شبکهٔ منبع زیرقاب پایین‌سو.\n"
        "مثال: e=struct('NDLRB',6,'CellRefP',1); "
        "s=lteDLResourceGridSize(e); s=s(1)", (1, 1))
    reg("lteOFDMInfo", b_ofdm_info,
        "info = lteOFDMInfo(enb)\n"
        "اطلاعات مدولاسیون OFDM.\n"
        "مثال: i=lteOFDMInfo(struct('NDLRB',50)); "
        "s=i.Nfft", (-1, 1))
    reg("lteOFDMModulate", b_ofdm_modulate,
        "[wave,info] = lteOFDMModulate(enb,grid)\n"
        "مدولاسیون OFDM شبکهٔ منبع به موج زمانی.\n"
        "مثال: e=struct('NDLRB',6,'Windowing',0); "
        "w=lteOFDMModulate(e,ones(72,14)); s=length(w)",
        (-1, -1))
    reg("lteOFDMDemodulate", b_ofdm_demodulate,
        "grid = lteOFDMDemodulate(enb,waveform)\n"
        "دمدولاسیون OFDM موج به شبکهٔ منبع.\n"
        "مثال: e=struct('NDLRB',6,'Windowing',0); "
        "g=lteOFDMDemodulate(e,lteOFDMModulate"
        "(e,ones(72,14))); s=real(g(1,1))", (-1, 1))
    reg("lteSCFDMAInfo", b_scfdma_info,
        "info = lteSCFDMAInfo(ue)\n"
        "اطلاعات مدولاسیون SC-FDMA.\n"
        "مثال: i=lteSCFDMAInfo(struct('NULRB',50)); "
        "s=i.SamplingRate", (1, 1))
    reg("lteSCFDMAModulate", b_scfdma_modulate,
        "[wave,info] = lteSCFDMAModulate(ue,grid)\n"
        "مدولاسیون SC-FDMA بالاسو.\n"
        "مثال: u=struct('NULRB',6,'Windowing',0); "
        "w=lteSCFDMAModulate(u,ones(72,14)); s=length(w)",
        (-1, -1))
    reg("lteSCFDMADemodulate", b_scfdma_demodulate,
        "grid = lteSCFDMADemodulate(ue,waveform)\n"
        "دمدولاسیون SC-FDMA بالاسو.\n"
        "مثال: u=struct('NULRB',6,'Windowing',0); "
        "g=lteSCFDMADemodulate(u,lteSCFDMAModulate"
        "(u,ones(72,14))); s=real(g(1,1))", (-1, 1))
    reg("ltePSS", b_pss,
        "sym = ltePSS(enb)\n"
        "سیگنال همگام‌سازی اولیه (زادوف‌چو ۶۲تایی).\n"
        "مثال: s=length(ltePSS(struct('NCellID',0)))",
        (1, 1))
    reg("lteSSS", b_sss,
        "sym = lteSSS(enb)\n"
        "سیگنال همگام‌سازی ثانویه (۶۲تایی).\n"
        "مثال: s=length(lteSSS(struct('NCellID',0)))",
        (1, 1))
    reg("lteCellRS", b_cell_rs,
        "sym = lteCellRS(enb,port)\n"
        "سیگنال مرجع ویژهٔ سلول.\n"
        "مثال: e=struct('NDLRB',6,'NCellID',0,"
        "'CellRefP',1); s=length(lteCellRS(e,0))",
        (-1, 1))
    reg("lteCellRSIndices", b_cell_rs_indices,
        "ind = lteCellRSIndices(enb,port,opts)\n"
        "شاخص عنصرهای منبع CRS.\n"
        "مثال: e=struct('NDLRB',6,'NCellID',0,"
        "'CellRefP',1); s=length(lteCellRSIndices(e,0))",
        (-1, 1))
    reg("ltePSSIndices", b_pss_indices,
        "ind = ltePSSIndices(enb,port,opts)\n"
        "شاخص عنصرهای منبع PSS.\n"
        "مثال: e=struct('NDLRB',6,'NSubframe',0); "
        "s=length(ltePSSIndices(e))", (-1, 1))
    reg("lteSSSIndices", b_sss_indices,
        "ind = lteSSSIndices(enb,port,opts)\n"
        "شاخص عنصرهای منبع SSS.\n"
        "مثال: e=struct('NDLRB',6,'NSubframe',0); "
        "s=length(lteSSSIndices(e))", (-1, 1))
    reg("ltePRBS", b_prbs,
        "[seq,cinit] = ltePRBS(cinit,n)\n"
        "دنبالهٔ شبه‌تصادفی گلد طول‌۳۱.\n"
        "مثال: s=sum(ltePRBS(162,4))", (-1, -1))
    reg("lteSymbolModulate", b_symbol_modulate,
        "sym = lteSymbolModulate(in,mod)\n"
        "نگاشت بیت‌ها به صورت فلکی LTE.\n"
        "مثال: s=real(lteSymbolModulate([0;0],'QPSK'))",
        (2, 1))
    reg("lteSymbolDemodulate", b_symbol_demodulate,
        "out = lteSymbolDemodulate(in,mod,dec)\n"
        "دمدولاسیون نرم/سخت صورت فلکی LTE.\n"
        "مثال: s=lteSymbolDemodulate(0.7+0.7i,'QPSK',"
        "'Hard'); s=s(1)", (-1, 1))
    reg("lteCRCEncode", b_crc_encode,
        "blkcrc = lteCRCEncode(blk,poly,mask)\n"
        "محاسبه و افزودن CRC.\n"
        "مثال: s=length(lteCRCEncode(ones(100,1),'24A'))",
        (-1, 1))
    reg("lteCRCDecode", b_crc_decode,
        "[blk,err] = lteCRCDecode(blkcrc,poly,mask)\n"
        "وارسی و حذف CRC.\n"
        "مثال: [b,e]=lteCRCDecode(lteCRCEncode"
        "(ones(10,1),'16'),'16'); s=e", (-1, -1))
    reg("lteConvolutionalEncode", b_conv_encode,
        "out = lteConvolutionalEncode(in)\n"
        "کدگذاری کانولوشنال دم‌پیچ نرخ 1/3.\n"
        "مثال: s=length(lteConvolutionalEncode"
        "(ones(10,1)))", (1, 1))
    reg("lteConvolutionalDecode", b_conv_decode,
        "out = lteConvolutionalDecode(softBits)\n"
        "رمزگشایی ویتربی نرم دم‌پیچ.\n"
        "مثال: b=[1;0;1;1;0;0;1;1]; "
        "s=sum(lteConvolutionalDecode(2*"
        "lteConvolutionalEncode(b)-1))", (1, 1))
    reg("lteRateMatchConvolutional", b_rate_match,
        "out = lteRateMatchConvolutional(in,outlen)\n"
        "تطبیق نرخ کد کانولوشنال.\n"
        "مثال: s=length(lteRateMatchConvolutional"
        "(ones(30,1),20))", (2, 1))
    reg("lteRateRecoverConvolutional", b_rate_recover,
        "out = lteRateRecoverConvolutional(in,inlen)\n"
        "بازیابی تطبیق نرخ کانولوشنال.\n"
        "مثال: s=length(lteRateRecoverConvolutional"
        "(ones(20,1),30))", (2, 1))
    reg("lteDLPrecode", b_dl_precode,
        "out = lteDLPrecode(in,ntxants,txscheme,"
        "codebook)\n"
        "پیش‌کدگذاری لایه‌های پایین‌سو.\n"
        "مثال: s=real(lteDLPrecode([1;1],1,'Port0',0))",
        (-1, 1))
    reg("lteTransmitDiversityDecode", b_td_decode,
        "[out,csi] = lteTransmitDiversityDecode"
        "(in,hest)\n"
        "رمزگشایی OSFBC تنوع ارسال.\n"
        "مثال: h=cat(3,[1;1],[0;0]); "
        "[o,c]=lteTransmitDiversityDecode"
        "([1;1]/sqrt(2),h); s=real(o(1))", (-1, -1))
    return S
