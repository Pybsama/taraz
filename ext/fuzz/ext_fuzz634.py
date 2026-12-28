"""گام ۶۳۴ — هستهٔ محاسباتی WLAN Toolbox ‏(802.11) (لاین ۲).

۲۴ نام مستند و غایب در آغاز لاین (builtin=5032):
wlanNonHTConfig و wlanHTConfig و wlanVHTConfig و
wlanHESUConfig و wlanEHTSUConfig و wlanSymbolModulate و
wlanSymbolDemodulate و wlanBCCEncode و wlanBCCDecode و
wlanScramble و wlanOFDMInfo و wlanOFDMModulate و
wlanOFDMDemodulate و wlanFieldIndices و wlanSampleRate و
wlanLSTF و wlanLLTF و wlanLSIG و wlanHTSIG و
wlanPacketDetect و wlanSymbolTimingEstimate و
wlanCoarseCFOEstimate و wlanFineCFOEstimate و
wlanLTFChannelEstimate. قراردادها از صفحه‌های رسمی
MathWorks و IEEE 802.11؛ انحراف‌ها D1 تا D8 در
fuzz634-fa.md. ثبت با glob خودکار ext_*.py؛ mr.py دست
نخورد و هیچ نام موجودی override نمی‌شود. wlanSIG نام
مطمئنی نیست و ساخته نشد.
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
    cat = "WLAN"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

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

    def bits_col(name, v, what="in"):
        a = mat(name, v, what)
        if a.shape[1] != 1 or np.any((a != 0) & (a != 1)):
            err(name, f"{what} بردار ستونی دودویی است")
        return a.ravel().astype(int)

    # ---------- config structs ----------
    def type_of(v):
        if isinstance(v, StructArray) and v.shape == (1, 1):
            return v.data[0][0].get("Type")
        return None

    CFG_TYPES = ("wlanNonHTConfig", "wlanHTConfig",
                 "wlanVHTConfig", "wlanHESUConfig",
                 "wlanEHTSUConfig")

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

    def apply_nv(name, d, args):
        opts = nv(name, args, [k for k in d if k != "Type"])
        for k, v in opts.items():
            d[k] = v
        return d

    # MCS -> (bits per subcarrier, code rate); index by MCS
    # for VHT/HE/EHT, by MCS mod 8 for NonHT/HT (802.11).
    MCS_TABLE = [(1, 1 / 2), (2, 1 / 2), (2, 3 / 4),
                 (4, 1 / 2), (4, 3 / 4), (6, 2 / 3),
                 (6, 3 / 4), (6, 5 / 6), (8, 3 / 4),
                 (8, 5 / 6), (10, 3 / 4), (10, 5 / 6),
                 (12, 3 / 4), (12, 5 / 6)]

    def tone_plan(kind, cbw):
        """(FFTLength, occupied tones, pilot tones).

        Relative subcarrier numbers. Exact for NonHT,
        HT/VHT 20/40, VHT80 and HE20; wider plans keep the
        documented tone counts with contiguous occupancy
        (D2)."""
        if kind == "wlanNonHTConfig":
            occ = [k for k in range(-26, 27) if k]
            return 64, occ, [-21, -7, 7, 21]
        if cbw == 20 and kind in ("wlanHTConfig",
                                  "wlanVHTConfig"):
            occ = [k for k in range(-28, 29) if k]
            return 64, occ, [-21, -7, 7, 21]
        if cbw == 40 and kind in ("wlanHTConfig",
                                  "wlanVHTConfig"):
            occ = list(range(-58, -1)) + list(range(2, 59))
            return 128, occ, [-53, -25, -11, 11, 25, 53]
        if (kind == "wlanVHTConfig" and cbw == 80) or \
                (kind in ("wlanHESUConfig",
                          "wlanEHTSUConfig") and cbw == 20):
            occ = list(range(-122, -1)) + list(range(2, 123))
            return 256, occ, [-103, -75, -39, -11,
                              11, 39, 75, 103]
        table = {  # (fft, num_tones, pilot magnitudes)
            ("wlanVHTConfig", 160): (512, 484,
                [11, 39, 75, 103, 139, 167, 203, 231]),
            ("wlanHESUConfig", 40): (512, 484,
                [11, 39, 75, 103, 139, 167, 203, 231]),
            ("wlanEHTSUConfig", 40): (512, 484,
                [11, 39, 75, 103, 139, 167, 203, 231]),
            ("wlanHESUConfig", 80): (1024, 996,
                [11, 39, 75, 103, 139, 167, 203, 231]),
            ("wlanEHTSUConfig", 80): (1024, 996,
                [11, 39, 75, 103, 139, 167, 203, 231]),
            ("wlanHESUConfig", 160): (2048, 1992,
                [11, 39, 75, 103, 139, 167, 203, 231,
                 267, 295, 331, 359, 395, 423, 459, 487]),
            ("wlanEHTSUConfig", 160): (2048, 1992,
                [11, 39, 75, 103, 139, 167, 203, 231,
                 267, 295, 331, 359, 395, 423, 459, 487]),
        }
        if (kind, cbw) not in table:
            return None
        fft, ntones, pmag = table[(kind, cbw)]
        half = ntones // 2
        occ = list(range(-half, 0)) + list(range(1, half + 1))
        pilots = [-p for p in reversed(pmag)] + pmag
        return fft, occ, pilots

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
            "d": d,
        }

    def make_config(name, kind, defaults, a):
        d = {"Type": kind}
        d.update(defaults)
        apply_nv(name, d, a)
        p = cfg_params(name, struct(d))  # validates core
        if p["ntx"] < 1 or p["nsts"] < 1:
            err(name, "شمار آنتن/جریان مثبت است")
        if p["psdu"] < 0:
            err(name, "طول PSDU/APEP نامنفی است")
        if kind in ("wlanHTConfig", "wlanVHTConfig"):
            gi = str(ftext(d, "GuardInterval")).title()
            if gi not in ("Long", "Short"):
                err(name, "GuardInterval یکی از Long/Short")
            d["GuardInterval"] = gi
        if kind in ("wlanHESUConfig", "wlanEHTSUConfig"):
            gi = fnum(d, "GuardInterval", 0.8)
            if gi not in (0.8, 1.6, 3.2):
                err(name, "GuardInterval یکی از 0.8/1.6/3.2")
        return struct(d)

    def b_nonht_config(it, a):
        return make_config("wlanNonHTConfig",
                           "wlanNonHTConfig", {
            "ChannelBandwidth": "CBW20",
            "NumTransmitAntennas": one(1),
            "MCS": one(0),
            "PSDULength": one(1024),
        }, a)

    def b_ht_config(it, a):
        return make_config("wlanHTConfig", "wlanHTConfig", {
            "ChannelBandwidth": "CBW20",
            "NumTransmitAntennas": one(1),
            "NumSpaceTimeStreams": one(1),
            "MCS": one(0),
            "PSDULength": one(1024),
            "ChannelCoding": "BCC",
            "GuardInterval": "Long",
            "SpatialMapping": "Direct",
        }, a)

    def b_vht_config(it, a):
        return make_config("wlanVHTConfig",
                           "wlanVHTConfig", {
            "ChannelBandwidth": "CBW80",
            "NumTransmitAntennas": one(1),
            "NumSpaceTimeStreams": one(1),
            "MCS": one(0),
            "PSDULength": one(1024),
            "ChannelCoding": "BCC",
            "GuardInterval": "Long",
            "SpatialMapping": "Direct",
            "STBC": one(0),
            "GroupID": one(0),
            "PartialAID": one(0),
        }, a)

    def b_he_config(it, a):
        return make_config("wlanHESUConfig",
                           "wlanHESUConfig", {
            "ChannelBandwidth": "CBW20",
            "NumTransmitAntennas": one(1),
            "NumSpaceTimeStreams": one(1),
            "MCS": one(0),
            "APEPLength": one(1024),
            "ChannelCoding": "LDPC",
            "GuardInterval": one(0.8),
            "HELTFType": one(2),
            "SpatialMapping": "Direct",
            "STBC": one(0),
            "BSSColor": one(0),
        }, a)

    def b_eht_config(it, a):
        return make_config("wlanEHTSUConfig",
                           "wlanEHTSUConfig", {
            "ChannelBandwidth": "CBW20",
            "NumTransmitAntennas": one(1),
            "NumSpaceTimeStreams": one(1),
            "MCS": one(0),
            "APEPLength": one(1024),
            "ChannelCoding": "LDPC",
            "GuardInterval": one(0.8),
            "EHTLTFType": one(2),
            "SpatialMapping": "Direct",
            "STBC": one(0),
            "BSSColor": one(0),
        }, a)

    # ---------- symbol modulation (802.11 constellation) --
    MOD_BITS = {"bpsk": 1, "qpsk": 2, "16qam": 4,
                "64qam": 6, "256qam": 8, "1024qam": 10,
                "4096qam": 12}

    def mod_of(name, v):
        t = text_arg(name, v, "modulation").lower() \
            .replace(" ", "").replace("-", "")
        if t not in MOD_BITS:
            err(name, f"مدولاسیون ناشناخته: {t}")
        return t

    def gray_decode(g):
        v = 0
        while g:
            v ^= g
            g >>= 1
        return v

    def pam_level(bits):
        # sign bit first (0 negative), Gray magnitude rest:
        # 00->-3, 01->-1, 11->+1, 10->+3 for k=2 (802.11)
        k = len(bits)
        rest = 0
        for b in bits[1:]:
            rest = (rest << 1) | b
        mag = (2 ** k - 1) - 2 * gray_decode(rest)
        return (1 if bits[0] else -1) * mag

    def constellation(mod):
        qm = MOD_BITS[mod]
        if mod == "bpsk":
            return np.array([-1.0, 1.0], dtype=complex)
        k = qm // 2
        norm = math.sqrt(2 * (2 ** qm - 1) / 3)
        pts = np.empty(2 ** qm, dtype=complex)
        for code in range(2 ** qm):
            bits = [(code >> (qm - 1 - j)) & 1
                    for j in range(qm)]
            pts[code] = (pam_level(bits[:k])
                         + 1j * pam_level(bits[k:])) / norm
        return pts

    def b_symbol_modulate(it, a):
        name = "wlanSymbolModulate"
        if len(a) != 2:
            err(name, "sym = wlanSymbolModulate(in,modulation)")
        mod = mod_of(name, a[1])
        qm = MOD_BITS[mod]
        b = bits_col(name, a[0])
        if len(b) % qm:
            err(name, "طول in مضرب بیت بر نماد است")
        pts = constellation(mod)
        codes = b.reshape(-1, qm).dot(
            2 ** np.arange(qm - 1, -1, -1))
        return pts[codes].reshape(-1, 1)

    def b_symbol_demodulate(it, a):
        name = "wlanSymbolDemodulate"
        if not 2 <= len(a) <= 5:
            err(name, "out = wlanSymbolDemodulate"
                      "(in,modulation,noiseVar)")
        mod = mod_of(name, a[1])
        qm = MOD_BITS[mod]
        rest = list(a[2:])
        nvar = 1.0
        if rest and text_of(rest[0]) is None:
            nvar = scalar(name, rest.pop(0), "noiseVar")
            if nvar < 0:
                err(name, "noiseVar نامنفی است")
        opts = nv(name, rest, ["DecisionType"]) if rest else {}
        decision = "soft"
        if "DecisionType" in opts:
            decision = text_arg(
                name, opts["DecisionType"],
                "DecisionType").lower()
            if decision not in ("soft", "hard"):
                err(name, "DecisionType یکی از soft/hard است")
        sym = mat(name, a[0], "in", cx=True)
        if sym.shape[1] != 1:
            err(name, "in بردار ستونی است")
        y = sym.ravel()
        pts = constellation(mod)
        d2 = np.abs(y[:, None] - pts[None, :]) ** 2
        bitmat = np.array(
            [[(c >> (qm - 1 - j)) & 1 for j in range(qm)]
             for c in range(len(pts))])
        if decision == "hard":
            out = bitmat[np.argmin(d2, axis=1)].astype(float)
            return out.reshape(-1, 1)
        if nvar == 0:
            nvar = 1e-10
        llr = np.empty((len(y), qm))
        for j in range(qm):
            for bit, sgn in ((0, 1), (1, -1)):
                sel = d2[:, bitmat[:, j] == bit] / nvar
                m = np.min(sel, axis=1)
                lse = -m + np.log(np.sum(
                    np.exp(-(sel - m[:, None])), axis=1))
                if bit == 0:
                    llr[:, j] = lse
                else:
                    llr[:, j] -= lse
        return llr.reshape(-1, 1)

    # ---------- BCC (K=7, generators 133/171 octal) -------
    PUNCTURE = {  # keep-mask over interleaved A,B stream
        "1/2": [1, 1],
        "2/3": [1, 1, 1, 0],
        "3/4": [1, 1, 0, 1, 1, 0],
        "5/6": [1, 1, 0, 1, 1, 0, 0, 1, 1, 0],
    }
    GEN_A = [1, 0, 1, 1, 0, 1, 1]   # 133 octal
    GEN_B = [1, 1, 1, 1, 0, 0, 1]   # 171 octal

    def rate_of(name, v):
        t = text_arg(name, v, "codeRate").replace(" ", "")
        if t not in PUNCTURE:
            err(name, "codeRate یکی از '1/2'..'5/6' است")
        return t

    def bcc_coded_bits(bits):
        # returns (n,2) coded pairs A,B; zero initial state
        state = [0] * 6
        out = np.empty((len(bits), 2), dtype=int)
        for i, b in enumerate(bits):
            reg = [int(b)] + state
            out[i, 0] = sum(r & g for r, g in
                            zip(reg, GEN_A)) % 2
            out[i, 1] = sum(r & g for r, g in
                            zip(reg, GEN_B)) % 2
            state = [int(b)] + state[:5]
        return out

    def b_bcc_encode(it, a):
        name = "wlanBCCEncode"
        if len(a) != 2:
            err(name, "out = wlanBCCEncode(in,codeRate)")
        rate = rate_of(name, a[1])
        b = bits_col(name, a[0])
        stream = bcc_coded_bits(b).ravel()
        mask = np.array(PUNCTURE[rate])
        keep = mask[np.arange(len(stream)) % len(mask)] == 1
        return stream[keep].astype(float).reshape(-1, 1)

    def b_bcc_decode(it, a):
        name = "wlanBCCDecode"
        if not 2 <= len(a) <= 4:
            err(name, "out = wlanBCCDecode"
                      "(in,codeRate,tracebackDepth)")
        rate = rate_of(name, a[1])
        rest = list(a[2:])
        if rest and text_of(rest[0]) is None:
            iscal(name, rest.pop(0), "tracebackDepth", lo=1)
        if rest:
            nv(name, rest, ["TerminationMethod"])
            err(name, "TerminationMethod ساخته نشده است (D5)")
        soft = mat(name, a[0], "in")
        if soft.shape[1] != 1:
            err(name, "in بردار ستونی نرم است")
        llr_in = soft.ravel()
        num, den = (int(x) for x in rate.split("/"))
        nsteps = int(round(len(llr_in) * num / den))
        if nsteps < 1:
            err(name, "in خالی است")
        # depuncture: deleted positions get LLR 0
        mask = PUNCTURE[rate]
        full = np.zeros(2 * nsteps)
        pos = [i for i in range(2 * nsteps)
               if mask[i % len(mask)]]
        if len(pos) != len(llr_in):
            err(name, "طول in با نرخ کد سازگار نیست")
        full[pos] = llr_in
        pairs = full.reshape(nsteps, 2)
        # Viterbi, 64 states; state bits = previous 6 inputs
        # (most recent first). Score: LLR>0 favours bit 0.
        neg = -1e100
        metric = np.full(64, neg)
        metric[0] = 0.0
        # trans[state][b] = (next_state, codedA, codedB)
        trans = []
        for s in range(64):
            prev = [(s >> (5 - j)) & 1 for j in range(6)]
            row = []
            for b in (0, 1):
                reg = [b] + prev
                ca = sum(r & g for r, g in
                         zip(reg, GEN_A)) % 2
                cb = sum(r & g for r, g in
                         zip(reg, GEN_B)) % 2
                ns = ((b << 5) | (s >> 1)) & 63
                row.append((ns, ca, cb))
            trans.append(row)
        history = []
        for i in range(nsteps):
            la, lb = pairs[i]
            new_metric = np.full(64, neg)
            back = np.zeros(64, dtype=int)
            for s in range(64):
                if metric[s] == neg:
                    continue
                for b in (0, 1):
                    ns, ca, cb = trans[s][b]
                    score = metric[s] \
                        + (la if ca == 0 else -la) \
                        + (lb if cb == 0 else -lb)
                    if score > new_metric[ns]:
                        new_metric[ns] = score
                        back[ns] = s
            history.append(back)
            metric = new_metric
        state = int(np.argmax(metric))
        out = np.empty(nsteps, dtype=float)
        for i in range(nsteps - 1, -1, -1):
            out[i] = (state >> 5) & 1
            state = int(history[i][state])
        return out.reshape(-1, 1)

    # ---------- scrambler x^7+x^4+1 -----------------------
    def b_scramble(it, a):
        name = "wlanScramble"
        if len(a) != 2:
            err(name, "out = wlanScramble(in,scramblerInit)")
        data = mat(name, a[0], "in")
        if np.any((data != 0) & (data != 1)):
            err(name, "in دودویی است")
        init = mat(name, a[1], "scramblerInit")
        if init.size == 1:
            v = iscal(name, a[1], "scramblerInit", 1, 127)
            reg = [(v >> (6 - j)) & 1 for j in range(7)]
        elif init.size == 7 and np.all(
                (init == 0) | (init == 1)):
            reg = [int(x) for x in init.ravel()]
            if not any(reg):
                err(name, "scramblerInit ناصفر است")
        else:
            err(name, "scramblerInit عدد 1..127 یا بردار "
                      "دودویی ۷تایی است")
        flat = data.ravel(order="F").astype(int)
        out = np.empty(len(flat), dtype=float)
        for i, b in enumerate(flat):
            seq = reg[0] ^ reg[3]
            out[i] = b ^ seq
            reg = reg[1:] + [seq]
        return out.reshape(data.shape, order="F")

    # ---------- OFDM info / modulate / demodulate ---------
    def b_ofdm_info(it, a):
        name = "wlanOFDMInfo"
        if len(a) != 1:
            err(name, "info = wlanOFDMInfo(cfg)")
        p = cfg_params(name, a[0])
        occ = np.array(p["occ"], dtype=float)
        pilots = np.array(p["pilots"], dtype=float)
        data = np.array([k for k in p["occ"]
                         if k not in p["pilots"]], dtype=float)
        return struct({
            "FFTLength": one(p["fft"]),
            "NumTones": one(len(occ)),
            "OccupiedToneIndices": occ.reshape(-1, 1),
            "DataIndices": data.reshape(-1, 1),
            "PilotIndices": pilots.reshape(-1, 1),
        })

    def cp_default(p):
        if p["kind"] in ("wlanHESUConfig",
                         "wlanEHTSUConfig"):
            return int(round(p["sr"]
                             * float(p["gi"]) * 1e-6))
        if str(p["gi"]).title() == "Short":
            return p["fft"] // 8
        return p["fft"] // 4

    def ofdm_opts(name, args, p, demod=False):
        allowed = ["CyclicPrefixLength", "WindowLength"]
        if demod:
            allowed.append("SymbolOffset")
        opts = nv(name, args, allowed) if args else {}
        if "WindowLength" in opts:
            err(name, "Windowing ساخته نشده است (D6)")
        cp = cp_default(p)
        if "CyclicPrefixLength" in opts:
            cp = iscal(name, opts["CyclicPrefixLength"],
                       "CyclicPrefixLength", lo=0, hi=p["fft"])
        offset = 0
        if "SymbolOffset" in opts:
            offset = iscal(name, opts["SymbolOffset"],
                           "SymbolOffset", lo=0)
        return cp, offset

    def b_ofdm_modulate(it, a):
        name = "wlanOFDMModulate"
        if not 2 <= len(a) <= 6:
            err(name, "wave = wlanOFDMModulate(in,cfg)")
        p = cfg_params(name, a[1])
        cp, _ = ofdm_opts(name, a[2:], p)
        grid = mat(name, a[0], "in", cx=True)
        if grid.shape[0] != len(p["occ"]):
            err(name, "سطرهای in برابر NumTones است")
        spec = np.zeros((p["fft"], grid.shape[1]),
                        dtype=complex)
        spec[np.array(p["occ"]) % p["fft"], :] = grid
        wave = math.sqrt(p["fft"]) * np.fft.ifft(spec, axis=0)
        if cp:
            wave = np.vstack([wave[-cp:], wave])
        return wave.ravel(order="F").reshape(-1, 1)

    def b_ofdm_demodulate(it, a):
        name = "wlanOFDMDemodulate"
        if not 2 <= len(a) <= 8:
            err(name, "grid = wlanOFDMDemodulate(in,cfg)")
        p = cfg_params(name, a[1])
        cp, offset = ofdm_opts(name, a[2:], p, demod=True)
        wave = mat(name, a[0], "in", cx=True)
        if wave.shape[1] != 1:
            err(name, "in بردار ستونی است")
        x = wave.ravel()[offset:]
        sym_len = p["fft"] + cp
        if len(x) % sym_len:
            err(name, "طول in مضرب طول نماد OFDM است")
        x = x.reshape(sym_len, -1, order="F")
        spec = np.fft.fft(x[cp:], axis=0) \
            / math.sqrt(p["fft"])
        return spec[np.array(p["occ"]) % p["fft"], :]

    # ---------- sample rate / field indices ---------------
    def b_sample_rate(it, a):
        name = "wlanSampleRate"
        if len(a) != 1:
            err(name, "fs = wlanSampleRate(cfg)")
        return one(cfg_params(name, a[0])["sr"])

    def data_symbols(name, p):
        if p["coding"] != "BCC":
            err(name, "طول میدان دادهٔ LDPC ساخته نشده (D8)")
        kind = p["kind"]
        if kind == "wlanNonHTConfig":
            nsd, nsts = 48, 1
            nbpsc, rate = MCS_TABLE[p["mcs"]]
        elif kind == "wlanHTConfig":
            nsd = 52 if p["cbw"] == 20 else 108
            nsts = p["nsts"]
            nbpsc, rate = MCS_TABLE[p["mcs"] % 8]
        elif kind == "wlanVHTConfig":
            nsd = {20: 52, 40: 108, 80: 234,
                   160: 468}[p["cbw"]]
            nsts = p["nsts"]
            nbpsc, rate = MCS_TABLE[p["mcs"]]
        else:
            err(name, "شاخص میدان HE/EHT ساخته نشده (D8)")
        ndbps = nsd * nbpsc * rate * nsts
        bits = 16 + 8 * p["psdu"] + 6
        return int(math.ceil(bits / ndbps))

    def field_ranges(name, p):
        sr = p["sr"]
        us = lambda t: int(round(sr * t * 1e-6))
        kind = p["kind"]
        short = str(p["gi"]).title() == "Short"
        data_sym = us(3.6 if short else 4.0)
        fields = [("LSTF", us(8)), ("LLTF", us(8)),
                  ("LSIG", us(4))]
        if kind == "wlanNonHTConfig":
            fields.append(("NonHTData",
                           data_symbols(name, p) * us(4)))
        elif kind == "wlanHTConfig":
            fields += [("HTSIG", us(8)), ("HTSTF", us(4)),
                       ("HTLTF", p["nsts"] * us(4)),
                       ("HTData",
                        data_symbols(name, p) * data_sym)]
        elif kind == "wlanVHTConfig":
            nltf = {1: 1, 2: 2, 3: 4, 4: 4, 5: 6, 6: 6,
                    7: 8, 8: 8}.get(p["nsts"])
            if nltf is None:
                err(name, "NumSpaceTimeStreams در [1,8] است")
            fields += [("VHTSIGA", us(8)),
                       ("VHTSTF", us(4)),
                       ("VHTLTF", nltf * us(4)),
                       ("VHTSIGB", us(4)),
                       ("VHTData",
                        data_symbols(name, p) * data_sym)]
        else:
            err(name, "شاخص میدان HE/EHT ساخته نشده (D8)")
        out = {}
        start = 1
        for fname, length in fields:
            out[fname] = (start, start + length - 1)
            start += length
        return out

    def b_field_indices(it, a):
        name = "wlanFieldIndices"
        if not 1 <= len(a) <= 2:
            err(name, "ind = wlanFieldIndices(cfg,field)")
        p = cfg_params(name, a[0])
        ranges = field_ranges(name, p)
        if len(a) == 2:
            want = text_arg(name, a[1], "field").lower() \
                .replace("-", "").replace("_", "") \
                .replace(" ", "")
            match = [k for k in ranges
                     if k.lower() == want]
            if not match:
                err(name, f"میدان ناشناخته: {want}")
            s, e = ranges[match[0]]
            return np.array([[float(s), float(e)]])
        return struct({k: np.array([[float(s), float(e)]])
                       for k, (s, e) in ranges.items()})

    # ---------- legacy preamble fields --------------------
    # L-LTF frequency sequence, subcarriers -26..26 (802.11)
    LTF_SEQ = [1, 1, -1, -1, 1, 1, -1, 1, -1, 1, 1, 1, 1,
               1, 1, -1, -1, 1, 1, -1, 1, -1, 1, 1, 1, 1,
               0,
               1, -1, -1, 1, 1, -1, 1, -1, 1, -1, -1, -1,
               -1, -1, 1, 1, -1, -1, 1, -1, 1, -1, 1, 1,
               1, 1]
    # L-STF frequency sequence, subcarriers -26..26 (802.11),
    # nonzero every 4th subcarrier, scaled sqrt(13/6)
    _s = math.sqrt(13 / 6)
    _stf_nz = {-24: 1 + 1j, -20: -1 - 1j, -16: 1 + 1j,
               -12: -1 - 1j, -8: -1 - 1j, -4: 1 + 1j,
               4: -1 - 1j, 8: -1 - 1j, 12: 1 + 1j,
               16: 1 + 1j, 20: 1 + 1j, 24: 1 + 1j}
    STF_SEQ = [_s * _stf_nz.get(k, 0)
               for k in range(-26, 27)]

    def legacy_wave(name, a, which):
        if len(a) != 1:
            err(name, f"wave = {name}(cfg)")
        p = cfg_params(name, a[0])
        if p["cbw"] != 20:
            err(name, "فقط CBW20 ساخته شده است (D3)")
        seq = STF_SEQ if which == "stf" else LTF_SEQ
        spec = np.zeros(64, dtype=complex)
        spec[np.arange(-26, 27) % 64] = seq
        x = math.sqrt(64) * np.fft.ifft(spec)
        if which == "stf":
            wave = np.tile(x[:16], 10)
        else:
            wave = np.concatenate([x[-32:], x, x])
        return np.tile(wave.reshape(-1, 1), (1, p["ntx"]))

    def b_lstf(it, a):
        return legacy_wave("wlanLSTF", a, "stf")

    def b_lltf(it, a):
        return legacy_wave("wlanLLTF", a, "ltf")

    # L-SIG rate bits R1..R4 by NonHT MCS (802.11a rates
    # 6,9,12,18,24,36,48,54 Mb/s)
    LSIG_RATE = {0: [1, 1, 0, 1], 1: [1, 1, 1, 1],
                 2: [0, 1, 0, 1], 3: [0, 1, 1, 1],
                 4: [1, 0, 0, 1], 5: [1, 0, 1, 1],
                 6: [0, 0, 0, 1], 7: [0, 0, 1, 1]}

    def b_lsig(it, a):
        name = "wlanLSIG"
        if len(a) != 1:
            err(name, "bits = wlanLSIG(cfg)")
        p = cfg_params(name, a[0])
        if p["kind"] != "wlanNonHTConfig":
            err(name, "L-SIG غیر NonHT ساخته نشده (D8)")
        if p["psdu"] > 4095:
            err(name, "PSDULength در [0,4095] است")
        bits = list(LSIG_RATE[p["mcs"]]) + [0]
        bits += [(p["psdu"] >> j) & 1 for j in range(12)]
        bits.append(sum(bits) % 2)      # even parity
        bits += [0] * 6                 # tail
        return np.array(bits, dtype=float).reshape(-1, 1)

    def b_htsig(it, a):
        name = "wlanHTSIG"
        if len(a) != 1:
            err(name, "bits = wlanHTSIG(cfg)")
        p = cfg_params(name, a[0])
        if p["kind"] != "wlanHTConfig":
            err(name, "HT-SIG فقط برای wlanHTConfig است")
        bits = [(p["mcs"] >> j) & 1 for j in range(7)]
        bits.append(1 if p["cbw"] == 40 else 0)
        bits += [(p["psdu"] >> j) & 1 for j in range(16)]
        bits.append(1)                  # smoothing
        bits.append(1)                  # not sounding
        bits.append(1)                  # reserved
        bits.append(0)                  # aggregation
        bits += [0, 0]                  # STBC
        bits.append(1 if p["coding"] == "LDPC" else 0)
        bits.append(1 if str(p["gi"]).title() == "Short"
                    else 0)
        bits += [0, 0]                  # num extension streams
        # CRC-8 x^8+x^2+x+1, init all ones, complement out
        reg = 0xFF
        for b in bits:
            fb = ((reg >> 7) & 1) ^ b
            reg = ((reg << 1) & 0xFF) ^ (0x07 if fb else 0)
        crc = reg ^ 0xFF
        bits += [(crc >> (7 - j)) & 1 for j in range(8)]
        bits += [0] * 6                 # tail
        return np.array(bits, dtype=float).reshape(-1, 1)

    # ---------- receiver estimators (CBW20) ---------------
    def rx_col(name, a):
        if len(a) != 2:
            err(name, f"out = {name}(in,cfg)")
        p = cfg_params(name, a[1])
        if p["cbw"] != 20:
            err(name, "فقط CBW20 ساخته شده است (D7)")
        x = mat(name, a[0], "in", cx=True)
        return x[:, 0], p

    def b_packet_detect(it, a):
        name = "wlanPacketDetect"
        x, _ = rx_col(name, a)
        lag, win = 16, 64
        if len(x) < lag + win:
            err(name, "in کوتاه است")
        best_n, best_m = 0, -1.0
        for n in range(len(x) - lag - win + 1):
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

    def b_symbol_timing(it, a):
        name = "wlanSymbolTimingEstimate"
        x, _ = rx_col(name, a)
        tmpl = legacy_wave(name, [a[1]], "ltf")[:, 0]
        if len(x) < len(tmpl):
            err(name, "in کوتاه است")
        corr = np.abs(np.correlate(x, tmpl, mode="valid"))
        return one(int(np.argmax(corr)) - 160)

    def cfo_from_lag(name, u, v, lag, sr):
        z = np.sum(np.conj(u) * v)
        if z == 0:
            err(name, "سیگنال صفر است")
        return float(np.angle(z) * sr / (2 * math.pi * lag))

    def b_coarse_cfo(it, a):
        name = "wlanCoarseCFOEstimate"
        x, p = rx_col(name, a)
        seg = x[:160]
        if len(seg) < 80:
            err(name, "in کوتاه است")
        return one(cfo_from_lag(name, seg[:-16], seg[16:],
                                16, p["sr"]))

    def b_fine_cfo(it, a):
        name = "wlanFineCFOEstimate"
        x, p = rx_col(name, a)
        if len(x) >= 320:
            u, v = x[192:256], x[256:320]
        elif len(x) >= 160:
            u, v = x[32:96], x[96:160]
        else:
            err(name, "in کوتاه است")
        return one(cfo_from_lag(name, u, v, 64, p["sr"]))

    def b_ltf_channel_estimate(it, a):
        name = "wlanLTFChannelEstimate"
        x, p = rx_col(name, a)
        if len(x) >= 320:
            seg = x[160:320]
        elif len(x) >= 160:
            seg = x[:160]
        else:
            err(name, "in کوتاه است")
        spec = (np.fft.fft(seg[32:96])
                + np.fft.fft(seg[96:160])) / (2 * math.sqrt(64))
        tones = np.arange(-26, 27)
        seq = np.array(LTF_SEQ, dtype=complex)
        est = np.zeros(53, dtype=complex)
        nz = seq != 0
        est[nz] = spec[tones[nz] % 64] / seq[nz]
        occ = p["occ"]
        out = np.zeros(len(occ), dtype=complex)
        pos = {k: i for i, k in enumerate(occ)}
        for k, v in zip(tones, est):
            if k in pos:
                out[pos[k]] = v
        return out.reshape(-1, 1)

    # ---------- registration ------------------------------
    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("wlanNonHTConfig", b_nonht_config,
        "cfg = wlanNonHTConfig('MCS',0)\n"
        "پارامترهای پیکربندی Non-HT ‏(802.11a/g).\n"
        "مثال: c=wlanNonHTConfig(); s=c.PSDULength", (-1, 1))
    reg("wlanHTConfig", b_ht_config,
        "cfg = wlanHTConfig('MCS',0)\n"
        "پارامترهای پیکربندی HT ‏(802.11n).\n"
        "مثال: c=wlanHTConfig(); s=c.PSDULength", (-1, 1))
    reg("wlanVHTConfig", b_vht_config,
        "cfg = wlanVHTConfig('MCS',0)\n"
        "پارامترهای پیکربندی VHT ‏(802.11ac).\n"
        "مثال: c=wlanVHTConfig(); s=c.PSDULength", (-1, 1))
    reg("wlanHESUConfig", b_he_config,
        "cfg = wlanHESUConfig('MCS',0)\n"
        "پارامترهای پیکربندی HE SU ‏(802.11ax).\n"
        "مثال: c=wlanHESUConfig(); s=c.APEPLength", (-1, 1))
    reg("wlanEHTSUConfig", b_eht_config,
        "cfg = wlanEHTSUConfig('MCS',0)\n"
        "پارامترهای پیکربندی EHT SU ‏(802.11be).\n"
        "مثال: c=wlanEHTSUConfig(); s=c.APEPLength", (-1, 1))
    reg("wlanSymbolModulate", b_symbol_modulate,
        "sym = wlanSymbolModulate(in,modulation)\n"
        "نگاشت بیت‌ها به صورت فلکی 802.11.\n"
        "مثال: s=real(wlanSymbolModulate([1;0],'QPSK'))",
        (2, 1))
    reg("wlanSymbolDemodulate", b_symbol_demodulate,
        "llr = wlanSymbolDemodulate(in,modulation,noiseVar)\n"
        "دمدولاسیون نرم/سخت صورت فلکی 802.11.\n"
        "مثال: s=wlanSymbolDemodulate(1,'BPSK',1,'DecisionType','hard')",
        (-1, 1))
    reg("wlanBCCEncode", b_bcc_encode,
        "out = wlanBCCEncode(in,codeRate)\n"
        "کدگذاری کانولوشنال دودویی K=7 با پانکچر.\n"
        "مثال: s=length(wlanBCCEncode(ones(10,1),'1/2'))",
        (2, 1))
    reg("wlanBCCDecode", b_bcc_decode,
        "out = wlanBCCDecode(in,codeRate,tracebackDepth)\n"
        "رمزگشایی ویتربی نرم BCC.\n"
        "مثال: b=wlanBCCEncode([1;0;1;1],'1/2'); "
        "s=sum(wlanBCCDecode(1-2*b,'1/2',30))", (-1, 1))
    reg("wlanScramble", b_scramble,
        "out = wlanScramble(in,scramblerInit)\n"
        "اسکرامبلر x^7+x^4+1 استاندارد 802.11.\n"
        "مثال: s=sum(wlanScramble(zeros(7,1),93))", (2, 1))
    reg("wlanOFDMInfo", b_ofdm_info,
        "info = wlanOFDMInfo(cfg)\n"
        "اطلاعات ابعادی OFDM پیکربندی WLAN.\n"
        "مثال: i=wlanOFDMInfo(wlanNonHTConfig()); "
        "s=i.FFTLength", (1, 1))
    reg("wlanOFDMModulate", b_ofdm_modulate,
        "wave = wlanOFDMModulate(in,cfg)\n"
        "مدولاسیون OFDM شبکهٔ تن‌ها به موج زمانی.\n"
        "مثال: c=wlanNonHTConfig(); "
        "s=length(wlanOFDMModulate(ones(52,1),c))", (-1, 1))
    reg("wlanOFDMDemodulate", b_ofdm_demodulate,
        "grid = wlanOFDMDemodulate(in,cfg)\n"
        "دمدولاسیون OFDM موج به شبکهٔ تن‌ها.\n"
        "مثال: c=wlanNonHTConfig(); "
        "g=wlanOFDMDemodulate(wlanOFDMModulate(ones(52,1),c),c); "
        "s=real(g(1))", (-1, 1))
    reg("wlanFieldIndices", b_field_indices,
        "ind = wlanFieldIndices(cfg,field)\n"
        "شاخص نمونه‌های میدان‌های بستهٔ WLAN.\n"
        "مثال: i=wlanFieldIndices(wlanNonHTConfig(),'L-SIG'); "
        "s=i(1)", (-1, 1))
    reg("wlanSampleRate", b_sample_rate,
        "fs = wlanSampleRate(cfg)\n"
        "نرخ نمونه‌برداری موج WLAN بر حسب هرتز.\n"
        "مثال: s=wlanSampleRate(wlanNonHTConfig())", (1, 1))
    reg("wlanLSTF", b_lstf,
        "wave = wlanLSTF(cfg)\n"
        "موج زمانی میدان L-STF.\n"
        "مثال: s=length(wlanLSTF(wlanNonHTConfig()))", (1, 1))
    reg("wlanLLTF", b_lltf,
        "wave = wlanLLTF(cfg)\n"
        "موج زمانی میدان L-LTF.\n"
        "مثال: s=length(wlanLLTF(wlanNonHTConfig()))", (1, 1))
    reg("wlanLSIG", b_lsig,
        "bits = wlanLSIG(cfg)\n"
        "بیت‌های میدان L-SIG پیکربندی Non-HT.\n"
        "مثال: s=length(wlanLSIG(wlanNonHTConfig()))", (1, 1))
    reg("wlanHTSIG", b_htsig,
        "bits = wlanHTSIG(cfg)\n"
        "بیت‌های میدان HT-SIG پیکربندی HT.\n"
        "مثال: s=length(wlanHTSIG(wlanHTConfig()))", (1, 1))
    reg("wlanPacketDetect", b_packet_detect,
        "idx = wlanPacketDetect(in,cfg)\n"
        "آشکارسازی آغاز بسته با خودهمبستگی L-STF.\n"
        "مثال: c=wlanNonHTConfig(); "
        "s=wlanPacketDetect(wlanLSTF(c),c)", (2, 1))
    reg("wlanSymbolTimingEstimate", b_symbol_timing,
        "offset = wlanSymbolTimingEstimate(in,cfg)\n"
        "برآورد آفست زمانی نماد با همبستگی L-LTF.\n"
        "مثال: c=wlanNonHTConfig(); "
        "s=wlanSymbolTimingEstimate([wlanLSTF(c);wlanLLTF(c)],c)",
        (2, 1))
    reg("wlanCoarseCFOEstimate", b_coarse_cfo,
        "cfo = wlanCoarseCFOEstimate(in,cfg)\n"
        "برآورد درشت آفست فرکانس حامل از L-STF.\n"
        "مثال: c=wlanNonHTConfig(); "
        "s=wlanCoarseCFOEstimate(wlanLSTF(c),c)", (2, 1))
    reg("wlanFineCFOEstimate", b_fine_cfo,
        "cfo = wlanFineCFOEstimate(in,cfg)\n"
        "برآورد ریز آفست فرکانس حامل از L-LTF.\n"
        "مثال: c=wlanNonHTConfig(); "
        "s=wlanFineCFOEstimate([wlanLSTF(c);wlanLLTF(c)],c)",
        (2, 1))
    reg("wlanLTFChannelEstimate", b_ltf_channel_estimate,
        "chanEst = wlanLTFChannelEstimate(in,cfg)\n"
        "برآورد کانال از میدان L-LTF.\n"
        "مثال: c=wlanNonHTConfig(); "
        "h=wlanLTFChannelEstimate(wlanLLTF(c),c); "
        "s=real(h(1))", (2, 1))
    return S
