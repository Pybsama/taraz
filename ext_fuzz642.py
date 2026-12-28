"""گام ۶۴۲ — هستهٔ محاسباتی Bluetooth Toolbox (لاین ۲).

۲۴ نام مستند و غایب در آغاز لاین (builtin=5082):
bleWaveformGenerator و bleIdealReceiver و
bluetoothWaveformGenerator و bluetoothWaveformConfig() و
bluetoothIdealReceiver و bluetoothPacketDuration و
bluetoothPathLoss و bluetoothRange و bluetoothRangeConfig() و
bleAngleEstimate و bleAngleEstimateConfig() و
blePositionEstimate و bleCTEIQSample و
bleLLAdvertisingChannelPDU و
bleLLAdvertisingChannelPDUConfig() و
bleLLAdvertisingChannelPDUDecode و bleLLDataChannelPDU و
bleLLDataChannelPDUConfig() و bleLLDataChannelPDUDecode و
bluetoothTestWaveform و bluetoothTestWaveformConfig() و
bleATTPDUConfig() و bleATTPDU و bleATTPDUDecode.
قراردادها از صفحه‌های رسمی MathWorks و Bluetooth Core
Specification؛ انحراف‌ها D1 تا D8 در fuzz642-fa.md. ثبت با
glob خودکار ext_*.py؛ mr.py دست نخورد و هیچ نام موجودی
override نمی‌شود. blePER نام مستندی نیست و ساخته نشد.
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
    cat = "Bluetooth"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def struct(d):
        d = {k: (np.array([[float(v)]])
                 if isinstance(v, (int, float)) else v)
             for k, v in d.items()}
        return StructArray(list(d.keys()), [[d]])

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

    def bits_col(name, v, what="in"):
        a = mat(name, v, what)
        if a.shape[1] != 1 or not np.all(
                (a == 0) | (a == 1)):
            err(name, f"{what} بردار ستونی دودویی است")
        return a.ravel().astype(int)

    def fields_of(name, v, what="cfg"):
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

    def farr(d, key, default=None):
        v = d.get(key, default)
        if v is None:
            return default
        if isinstance(v, (int, float)):
            return np.array([[float(v)]])
        return np.asarray(as_array(v), dtype=float)

    def nv_pairs(name, args):
        """Name-value pairs -> dict with lower-case keys."""
        if len(args) % 2:
            err(name, "جفت نام-مقدار ناقص است")
        out = {}
        for i in range(0, len(args), 2):
            out[text_arg(name, args[i],
                         "نام گزینه").lower()] = args[i + 1]
        return out

    def make_cfg(name, defaults, args):
        d = dict(defaults)
        canon = {k.lower(): k for k in defaults}
        for k, v in nv_pairs(name, args).items():
            if k not in canon:
                err(name, f"گزینهٔ ناشناخته: {k}")
            d[canon[k]] = v
        return struct(d)

    def hex_bytes(name, v, what):
        """Hex text (even length) or byte vector -> list."""
        t = text_of(v)
        if t is not None:
            t = t.strip().replace(" ", "")
            if len(t) % 2 or any(
                    c not in "0123456789abcdefABCDEF"
                    for c in t):
                err(name, f"{what} رشتهٔ هگز زوج است")
            return [int(t[i:i + 2], 16)
                    for i in range(0, len(t), 2)]
        if isinstance(v, StringArray):
            rows = [r[0] for r in v.data]
            return hex_bytes(name, "".join(rows), what)
        a = mat(name, v, what).ravel()
        if not np.all((a == np.floor(a)) & (a >= 0)
                      & (a <= 255)):
            err(name, f"{what} بایت‌های ۰ تا ۲۵۵ است")
        return [int(x) for x in a]

    def hex_rows(bs):
        return StringArray(
            [[f"{b:02X}"] for b in bs])

    # ---------- bit / CRC / whitening primitives -------
    def bytes_to_bits(bs):
        return np.array(
            [(b >> j) & 1 for b in bs for j in range(8)],
            dtype=int)

    def bits_to_bytes(bits):
        bits = np.asarray(bits, dtype=int).ravel()
        if len(bits) % 8:
            err("bits", "طول بیت مضرب ۸ نیست")
        return [int(sum(int(bits[i + j]) << j
                        for j in range(8)))
                for i in range(0, len(bits), 8)]

    def crc_bits(bits, poly, deg, init):
        """MSB-first CRC register over transmitted bits.

        poly includes the implicit top term removed, e.g.
        LE CRC-24 x^24+x^10+x^9+x^6+x^4+x^3+x+1 -> the
        low 24 bits 0x00065B with the register shifted
        left; init is the preset register value.
        """
        reg = init
        mask = (1 << deg) - 1
        for b in bits:
            top = (reg >> (deg - 1)) & 1
            reg = ((reg << 1) & mask) | int(b)
            if top:
                reg ^= poly
        return reg

    def le_crc24(bits, init=0x555555):
        # poly low bits: x^10+x^9+x^6+x^4+x^3+x+1
        return crc_bits(bits, 0x00065B, 24, init)

    def crc24_append(bits, init=0x555555):
        reg = le_crc24(bits, init)
        # CRC transmitted most-significant bit first
        tail = np.array(
            [(reg >> (23 - j)) & 1 for j in range(24)],
            dtype=int)
        return np.concatenate([bits, tail])

    def whiten_le(bits, channel):
        """LE data whitening, LFSR x^7+x^4+1.

        Initial register: bit 6 set, low 6 bits are the
        channel index.  Output bit is register bit 6;
        feedback is bit6 XOR bit3, shifted in at bit 0.
        """
        reg = 0x40 | (channel & 0x3F)
        out = np.empty(len(bits), dtype=int)
        for i, b in enumerate(bits):
            o = (reg >> 6) & 1
            out[i] = int(b) ^ o
            fb = o ^ ((reg >> 3) & 1)
            reg = ((reg << 1) & 0x7F) | fb
        return out

    def whiten_br(bits, init7):
        """BR/EDR whitening, same LFSR, given 7-bit init."""
        reg = 0
        for j, b in enumerate(init7):
            reg |= (int(b) & 1) << j
        out = np.empty(len(bits), dtype=int)
        for i, b in enumerate(bits):
            o = (reg >> 6) & 1
            out[i] = int(b) ^ o
            fb = o ^ ((reg >> 3) & 1)
            reg = ((reg << 1) & 0x7F) | fb
        return out

    # ---------- GFSK -----------------------------------
    def gfsk(bits, sps, h=0.5, pulse_len=1, bt=0.5):
        """Gaussian FSK, BT=0.5, deviation h*Rs/2.

        Frequency pulse is the Gaussian-filtered NRZ
        pulse truncated to pulse_len symbols; phase is
        its cumulative sum.  Bit 1 -> positive deviation.
        """
        bits = np.asarray(bits, dtype=float).ravel()
        n = len(bits)
        if n == 0:
            return np.zeros((0, 1), dtype=complex)
        # Gaussian kernel over pulse_len symbols
        span = max(1, int(pulse_len))
        t = (np.arange(span * sps) + 0.5) / sps \
            - span / 2.0
        # sigma for BT: B=bt*Rs, sigma_t = sqrt(ln2)/(2pi B)
        sigma = math.sqrt(math.log(2)) / (2 * math.pi * bt)
        kern = np.exp(-0.5 * (t / sigma) ** 2)
        kern = kern / (np.sum(kern) / sps)
        nrz = np.repeat(2 * bits - 1, sps)
        # convolve, centre the kernel on each symbol
        full = np.convolve(nrz, kern) / sps
        start = (len(kern) - 1) // 2
        freq = full[start:start + n * sps]
        if len(freq) < n * sps:
            freq = np.pad(freq, (0, n * sps - len(freq)),
                          mode="edge")
        phase = np.cumsum(freq) * (math.pi * h / sps)
        # centre phase so symbol centres are unbiased
        return np.exp(1j * phase).reshape(-1, 1)

    def gfsk_demod(wave, sps, nsym):
        """Discriminator: sign of per-symbol phase step."""
        w = np.asarray(wave, dtype=complex).ravel()
        need = nsym * sps
        if len(w) < need:
            err("gfsk", "موج کوتاه‌تر از نمادهای لازم است")
        w = w[:need]
        if sps == 1:
            step = np.angle(w * np.conj(
                np.concatenate([[1 + 0j], w[:-1]])))
            return (step > 0).astype(int)
        # integrated phase step over each symbol, using
        # the first sample of the next symbol as the
        # closing boundary where available
        ext = np.concatenate([w, w[-1:]])
        inst = np.angle(ext[1:] * np.conj(ext[:-1]))
        step = inst[:need].reshape(nsym, sps).sum(axis=1)
        return (step > 0).astype(int)

    # ---------- LE PHY ---------------------------------
    ADV_AA = np.array(
        [0, 1, 1, 0, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1,
         1, 0, 0, 1, 0, 0, 0, 1, 0, 1, 1, 1, 0, 0, 0, 1],
        dtype=int)
    LE_MODES = ("LE1M", "LE2M", "LE500K", "LE125K")

    def le_opts(name, args):
        o = nv_pairs(name, args)
        mode = str(ftext(o, "mode", "LE1M")).upper()
        if mode not in LE_MODES:
            err(name, "Mode یکی از LE1M/LE2M/LE500K/LE125K")
        chan = int(fnum(o, "channelindex", 37))
        if not 0 <= chan <= 39:
            err(name, "ChannelIndex در بازهٔ ۰ تا ۳۹ است")
        sps = int(fnum(o, "samplespersymbol", 8))
        if sps < 1:
            err(name, "SamplesPerSymbol مثبت است")
        aa = ADV_AA
        if "accessaddress" in o:
            aa = bits_col(name, o["accessaddress"],
                          "AccessAddress")
            if len(aa) != 32:
                err(name, "AccessAddress ۳۲ بیت است")
        df = str(ftext(o, "dfpackettype",
                       "Disabled")).lower()
        if df not in ("disabled", "connectioncte",
                      "connectionlesscte"):
            err(name, "DFPacketType ناشناخته است")
        return {
            "mode": mode, "chan": chan, "sps": sps,
            "aa": aa, "df": df,
            "whiten": str(ftext(o, "whitenstatus",
                                "On")).lower() == "on",
            "h": float(fnum(o, "modulationindex", 0.5)),
            "pulse": int(fnum(o, "pulselength", 1)),
            "slot": int(fnum(o, "slotduration", 2)),
            "cte_len": int(fnum(o, "ctelength", 16)),
        }

    def le_preamble(mode, aa):
        if mode in ("LE500K", "LE125K"):
            return np.tile(
                np.array([0, 0, 1, 1, 1, 1, 0, 0]), 10)
        n = 16 if mode == "LE2M" else 8
        # alternating, last preamble bit != AA first bit
        bits = np.array(
            [1 - (i % 2) for i in range(n)], dtype=int)
        if bits[-1] == aa[0]:
            bits = 1 - bits
        return bits

    def conv_encode_le(bits):
        """Rate 1/2, K=4: G0=1111b, G1=1011b taps."""
        state = [0, 0, 0]
        out = []
        for b in list(bits) + [0, 0, 0]:
            reg = [int(b)] + state
            out.append(reg[0] ^ reg[1] ^ reg[2] ^ reg[3])
            out.append(reg[0] ^ reg[2] ^ reg[3])
            state = reg[:3]
        return np.array(out, dtype=int)

    def pattern_map(bits, s):
        if s == 2:
            pat = {0: [0, 1], 1: [1, 0]}
        else:
            pat = {0: [0, 0, 1, 1, 1, 1, 0, 0],
                   1: [1, 1, 0, 0, 0, 0, 1, 1]}
        return np.array(
            [x for b in bits for x in pat[int(b)]],
            dtype=int)

    def le_coded_bits(msg, aa, mode, whiten, chan):
        s = 2 if mode == "LE500K" else 8
        ci = np.array([0, 1] if s == 2 else [1, 0],
                      dtype=int)
        block1 = pattern_map(
            conv_encode_le(np.concatenate([aa, ci])), s=8)
        body = whiten_le(msg, chan) if whiten else msg
        block2 = pattern_map(conv_encode_le(body), s=s)
        return np.concatenate(
            [le_preamble(mode, aa), block1, block2])

    def le_packet_bits(msg, o):
        if o["mode"] in ("LE500K", "LE125K"):
            return le_coded_bits(msg, o["aa"], o["mode"],
                                 o["whiten"], o["chan"])
        body = whiten_le(msg, o["chan"]) \
            if o["whiten"] else msg
        return np.concatenate(
            [le_preamble(o["mode"], o["aa"]), o["aa"],
             body])

    def cte_bits(o):
        rate = 2 if o["mode"] == "LE2M" else 1
        n = o["cte_len"] * rate
        return np.array([1 - (i % 2) for i in range(n)],
                        dtype=int)

    def b_ble_waveform(it, a):
        name = "bleWaveformGenerator"
        if not a:
            err(name, "waveform = bleWaveformGenerator"
                      "(message,Name,Value)")
        msg = bits_col(name, a[0], "message")
        if len(msg) > 2080:
            err(name, "message حداکثر ۲۰۸۰ بیت است")
        o = le_opts(name, a[1:])
        bits = le_packet_bits(msg, o)
        if o["df"] != "disabled":
            bits = np.concatenate([bits, cte_bits(o)])
        return gfsk(bits, o["sps"], o["h"], o["pulse"])

    def viterbi_le(coded_pairs):
        """Hard Viterbi for the K=4 rate-1/2 code."""
        # state = last 3 input bits (s1 s2 s3)
        INF = 10 ** 9
        metric = {0: 0}
        history = []
        for pair in coded_pairs:
            newm, back = {}, {}
            for st, m in metric.items():
                s1, s2, s3 = (st >> 2) & 1, (st >> 1) & 1, \
                    st & 1
                for b in (0, 1):
                    o0 = b ^ s1 ^ s2 ^ s3
                    o1 = b ^ s2 ^ s3
                    cost = (o0 != pair[0]) + (o1 != pair[1])
                    nst = (b << 2) | (s1 << 1) | s2
                    if m + cost < newm.get(nst, INF):
                        newm[nst] = m + cost
                        back[nst] = (st, b)
            metric = newm
            history.append(back)
        st = min(metric, key=metric.get)
        out = []
        for back in reversed(history):
            st, b = back[st]
            out.append(b)
        return np.array(out[::-1], dtype=int)

    def pattern_demap(bits, s):
        bits = np.asarray(bits, dtype=int)
        groups = bits.reshape(-1, s)
        if s == 2:
            return (groups[:, 0] > groups[:, 1]) \
                .astype(int)
        # correlate against the S=8 pattern for bit 1,
        # 11000011 (bit 0 is its complement)
        template = np.array([1, 1, -1, -1, -1, -1, 1, 1],
                            dtype=float)
        score = (2 * groups - 1) @ template
        return (score > 0).astype(int)

    def le_decode_bits(sym_bits, o, nmsg_hint=None):
        """Return (message bits, access address, n_cte)."""
        mode = o["mode"]
        if mode in ("LE500K", "LE125K"):
            s = 2 if mode == "LE500K" else 8
            rest = sym_bits[80:]
            n1 = 37 * 2 * 8  # (AA+CI+TERM1) coded, S=8
            block1 = pattern_demap(rest[:n1], 8)
            dec1 = viterbi_le(block1.reshape(-1, 2))
            aa = dec1[:32]
            block2 = pattern_demap(rest[n1:], s)
            dec2 = viterbi_le(block2.reshape(-1, 2))
            msg = dec2[:-3] if len(dec2) >= 3 else dec2
            if o["whiten"]:
                msg = whiten_le(msg, o["chan"])
            return msg, aa, 0
        npre = 16 if mode == "LE2M" else 8
        aa = sym_bits[npre:npre + 32]
        body = sym_bits[npre + 32:]
        ncte = 0
        if o["df"] != "disabled":
            ncte = len(cte_bits(o))
            body = body[:-ncte] if ncte else body
        if o["whiten"]:
            body = whiten_le(body, o["chan"])
        return body, aa, ncte

    def iq_sample_cte(wave, sps, rate, slot, cte_us):
        """IQ samples: 8 reference + sample-slot samples.

        wave starts at the CTE guard period.  Samples are
        taken 1 us apart in the reference period, then
        one per sample slot (slot = 1 or 2 us).
        """
        w = np.asarray(wave, dtype=complex).ravel()
        per_us = sps * rate

        def at(us):
            idx = int(round(us * per_us))
            return w[idx] if idx < len(w) else 0j
        out = [at(4 + k + 0.5) for k in range(8)]
        t = 12.0
        while t + 2 * slot <= cte_us + 1e-9:
            out.append(at(t + slot + slot / 2))
            t += 2 * slot
        return np.array(out, dtype=complex).reshape(-1, 1)

    def b_ble_receiver(it, a):
        name = "bleIdealReceiver"
        if not a:
            err(name, "[bits,accessAddr] = "
                      "bleIdealReceiver(waveform,...)")
        wave = mat(name, a[0], "waveform", cx=True)
        o = le_opts(name, a[1:])
        if o["df"] != "disabled" and o["slot"] == 1:
            err(name, "SlotDuration=1 ساخته نشده است (D1)")
        nsym = len(wave) // o["sps"]
        sym = gfsk_demod(wave, o["sps"], nsym)
        msg, aa, ncte = le_decode_bits(sym, o)
        iq = np.zeros((0, 1), dtype=complex)
        if o["df"] != "disabled" and ncte:
            rate = 2 if o["mode"] == "LE2M" else 1
            cte_wave = wave[(nsym - ncte) * o["sps"]:]
            iq = iq_sample_cte(cte_wave, o["sps"], rate,
                               o["slot"], o["cte_len"])
        return multi_out(it, [
            msg.astype(float).reshape(-1, 1),
            aa.astype(float).reshape(-1, 1), iq])

    def b_cte_iq(it, a):
        name = "bleCTEIQSample"
        if not a:
            err(name, "iq = bleCTEIQSample(cteWaveform,"
                      "Name,Value)")
        wave = mat(name, a[0], "cteWaveform", cx=True)
        o = le_opts(name, a[1:])
        rate = 2 if o["mode"] == "LE2M" else 1
        cte_us = len(wave) / (o["sps"] * rate)
        return iq_sample_cte(wave, o["sps"], rate,
                             o["slot"], cte_us)

    # ---------- BR/EDR ---------------------------------
    # type: (code, max payload bytes, payload hdr bytes,
    #        fec: 0 none, 2 hamming(15,10), 3 rep-1/3,
    #        crc16: 0/1, slots)
    BR_PACKETS = {
        "ID": (None, 0, 0, 0, 0, 1),
        "NULL": (0, 0, 0, 0, 0, 1),
        "POLL": (1, 0, 0, 0, 0, 1),
        "FHS": (2, 18, 0, 2, 1, 1),
        "DM1": (3, 17, 1, 2, 1, 1),
        "DH1": (4, 27, 1, 0, 1, 1),
        "HV1": (5, 10, 0, 3, 0, 1),
        "HV2": (6, 20, 0, 2, 0, 1),
        "HV3": (7, 30, 0, 0, 0, 1),
        "DV": (8, 10, 1, 3, 1, 1),
        "AUX1": (9, 29, 1, 0, 0, 1),
        "DM3": (10, 121, 2, 2, 1, 3),
        "DH3": (11, 183, 2, 0, 1, 3),
        "EV4": (12, 120, 0, 2, 1, 3),
        "EV5": (13, 180, 0, 0, 1, 3),
        "DM5": (14, 224, 2, 2, 1, 5),
        "DH5": (15, 339, 2, 0, 1, 5),
        "EV3": (7, 30, 0, 0, 1, 1),
    }
    EDR_PACKETS = {
        "2-DH1": (4, 54, 1, 0, 1, 1),
        "2-DH3": (10, 367, 2, 0, 1, 3),
        "2-DH5": (14, 679, 2, 0, 1, 5),
        "3-DH1": (8, 83, 1, 0, 1, 1),
        "3-DH3": (11, 552, 2, 0, 1, 3),
        "3-DH5": (15, 1021, 2, 0, 1, 5),
        "2-EV3": (6, 60, 0, 0, 1, 1),
        "2-EV5": (12, 360, 0, 0, 1, 3),
        "3-EV3": (7, 90, 0, 0, 1, 1),
        "3-EV5": (13, 540, 0, 0, 1, 3),
    }

    def packet_info(name, mode, ptype):
        table = BR_PACKETS if mode == "BR" \
            else EDR_PACKETS
        if ptype not in table:
            err(name, f"PacketType {ptype} برای {mode} "
                      "ساخته نشده است")
        return table[ptype]

    def waveform_cfg_defaults():
        return {
            "Mode": "BR", "PacketType": "DM1",
            "PayloadLength": 17.0, "SamplesPerSymbol": 8.0,
            "DeviceAddress": "0123456789AB",
            "LogicalTransportAddress": 1.0,
            "HeaderControlBits": np.zeros((3, 1)),
            "ModulationIndex": 0.32,
            "WhitenStatus": "On",
            "WhitenInitialization": np.zeros((7, 1)),
        }

    def b_waveform_config(it, a):
        return make_cfg("bluetoothWaveformConfig",
                        waveform_cfg_defaults(), a)

    def cfg_params(name, v):
        d = fields_of(name, v)
        mode = str(ftext(d, "Mode", "BR")).upper()
        if mode not in ("BR", "EDR2M", "EDR3M"):
            err(name, "Mode یکی از BR/EDR2M/EDR3M است")
        ptype = str(ftext(d, "PacketType",
                          "DM1")).upper()
        return d, mode, ptype

    def access_code(lap_bits, shortened=False):
        """72-bit access code (68 shortened).

        Preamble/trailer alternate against the sync word
        ends; the sync word here is a deterministic
        expansion of the LAP (see D2: the spec BCH
        construction is not reproduced).
        """
        sync = np.zeros(64, dtype=int)
        reg = 0
        for b in lap_bits:
            reg = (reg << 1) | int(b)
        x = reg | 0x800000
        for i in range(64):
            x ^= (x << 13) & 0xFFFFFFFF
            x ^= x >> 17
            x ^= (x << 5) & 0xFFFFFFFF
            x &= 0xFFFFFFFF
            sync[i] = (x >> 31) & 1
        pre = np.array(
            [1 - sync[0], sync[0], 1 - sync[0], sync[0]])
        if shortened:
            return np.concatenate([pre, sync])
        trail = np.array(
            [1 - sync[-1], sync[-1], 1 - sync[-1],
             sync[-1]])
        return np.concatenate([pre, sync, trail])

    def hec_crc8(bits, uap):
        return crc_bits(bits, 0x07, 8, uap)

    def payload_crc16(bits, uap):
        return crc_bits(bits, 0x1021, 16, uap << 8)

    def hamming_encode(bits):
        """(15,10) shortened Hamming, g=x^5+x^4+x^2+1."""
        pad = (-len(bits)) % 10
        bits = np.concatenate(
            [bits, np.zeros(pad, dtype=int)])
        out = []
        for i in range(0, len(bits), 10):
            blk = bits[i:i + 10]
            reg = crc_bits(blk, 0b110101 & 0x1F, 5, 0)
            # crc_bits with 5-bit register, poly x^4+x^2+1
            parity = np.array(
                [(reg >> (4 - j)) & 1 for j in range(5)],
                dtype=int)
            out.extend(blk)
            out.extend(parity)
        return np.array(out, dtype=int)

    def hamming_decode(bits, ndata):
        out = []
        for i in range(0, len(bits) - 14, 15):
            blk = bits[i:i + 15].copy()
            # syndrome: recompute parity of data part
            reg = crc_bits(blk[:10], 0b110101 & 0x1F, 5, 0)
            parity = np.array(
                [(reg >> (4 - j)) & 1 for j in range(5)],
                dtype=int)
            syn = parity ^ blk[10:15]
            if syn.any():
                # single-error correction by search
                for pos in range(15):
                    trial = blk.copy()
                    trial[pos] ^= 1
                    r2 = crc_bits(trial[:10],
                                  0b110101 & 0x1F, 5, 0)
                    p2 = np.array(
                        [(r2 >> (4 - j)) & 1
                         for j in range(5)], dtype=int)
                    if not (p2 ^ trial[10:15]).any():
                        blk = trial
                        break
            out.extend(blk[:10])
        return np.array(out[:ndata], dtype=int)

    def fec_encode(bits, fec):
        if fec == 3:
            return np.repeat(bits, 3)
        if fec == 2:
            return hamming_encode(bits)
        return np.asarray(bits, dtype=int)

    def fec_decode(bits, fec, ndata):
        if fec == 3:
            g = np.asarray(bits[:ndata * 3]).reshape(-1, 3)
            return (g.sum(axis=1) >= 2).astype(int)
        if fec == 2:
            return hamming_decode(bits, ndata)
        return np.asarray(bits[:ndata], dtype=int)

    def fec_len(nbits, fec):
        if fec == 3:
            return 3 * nbits
        if fec == 2:
            return 15 * math.ceil(nbits / 10)
        return nbits

    def br_packet_bits(name, d, mode, ptype, payload):
        code, maxlen, hdrb, fec, has_crc, slots = \
            packet_info(name, mode, ptype)
        if ptype == "DV":
            err(name, "بستهٔ DV ساخته نشده است (D2)")
        addr = hex_bytes(
            name, ftext(d, "DeviceAddress",
                        "0123456789AB"), "DeviceAddress")
        if len(addr) != 6:
            err(name, "DeviceAddress شش بایت است")
        lap = bytes_to_bits(addr[3:][::-1])
        uap = addr[2]
        if ptype == "ID":
            return access_code(lap, shortened=True), None
        lt = int(fnum(d, "LogicalTransportAddress", 1))
        hcb = farr(d, "HeaderControlBits",
                   np.zeros((3, 1))).ravel()
        hcb = [int(x) & 1 for x in
               list(hcb) + [0, 0, 0]][:3]
        info = np.array(
            [(lt >> j) & 1 for j in range(3)]
            + [(code >> j) & 1 for j in range(4)]
            + hcb, dtype=int)
        hec = hec_crc8(info, uap)
        info = np.concatenate(
            [info, [(hec >> (7 - j)) & 1
                    for j in range(8)]])
        header = np.repeat(info, 3)
        # payload field
        if hdrb == 1:
            phdr = np.array(
                [1, 0, 1]  # LLID=01? start=10 LSB, flow
                + [(len(payload) >> j) & 1
                   for j in range(5)], dtype=int)
            phdr[0], phdr[1] = 0, 1
        elif hdrb == 2:
            phdr = np.array(
                [0, 1, 1]
                + [(len(payload) >> j) & 1
                   for j in range(10)]
                + [0, 0, 0], dtype=int)
        else:
            phdr = np.zeros(0, dtype=int)
        body = np.concatenate([phdr, payload])
        if has_crc:
            reg = payload_crc16(body, uap)
            body = np.concatenate(
                [body, [(reg >> (15 - j)) & 1
                        for j in range(16)]])
        payload_bits = fec_encode(body, fec)
        stream = np.concatenate([header, payload_bits])
        if str(ftext(d, "WhitenStatus", "On")).lower() \
                == "on":
            init = farr(d, "WhitenInitialization",
                        np.zeros((7, 1))).ravel()
            stream = whiten_br(stream, init)
        return np.concatenate(
            [access_code(lap), stream]), (header, body)

    def dpsk_mod(bits, mode):
        """pi/4-DQPSK (EDR2M) / 8-DPSK (EDR3M)."""
        bps = 2 if mode == "EDR2M" else 3
        pad = (-len(bits)) % bps
        bits = np.concatenate(
            [bits, np.zeros(pad, dtype=int)])
        syms = []
        phase = 0.0
        gray2 = {(0, 0): math.pi / 4, (0, 1): 3 * math.pi / 4,
                 (1, 1): 5 * math.pi / 4,
                 (1, 0): 7 * math.pi / 4}
        for i in range(0, len(bits), bps):
            grp = tuple(int(x) for x in bits[i:i + bps])
            if bps == 2:
                dphi = gray2[grp]
            else:
                val = grp[0] * 4 + grp[1] * 2 + grp[2]
                # Gray order around the circle
                order = [0, 1, 3, 2, 6, 7, 5, 4]
                dphi = order.index(val) * math.pi / 4
            phase += dphi
            syms.append(np.exp(1j * phase))
        return np.array(syms, dtype=complex)

    def dpsk_demod(syms, mode):
        bps = 2 if mode == "EDR2M" else 3
        out = []
        prev = 1.0 + 0j
        gray2 = [((0, 0), math.pi / 4),
                 ((0, 1), 3 * math.pi / 4),
                 ((1, 1), 5 * math.pi / 4),
                 ((1, 0), 7 * math.pi / 4)]
        order = [0, 1, 3, 2, 6, 7, 5, 4]
        for s in syms:
            dphi = np.angle(s * np.conj(prev)) % (2 * math.pi)
            prev = s
            if bps == 2:
                grp = min(
                    gray2,
                    key=lambda kv: abs(
                        (dphi - kv[1] + math.pi)
                        % (2 * math.pi) - math.pi))[0]
                out.extend(grp)
            else:
                k = int(round(dphi / (math.pi / 4))) % 8
                val = order[k]
                out.extend([(val >> 2) & 1, (val >> 1) & 1,
                            val & 1])
        return np.array(out, dtype=int)

    def b_bt_waveform(it, a):
        name = "bluetoothWaveformGenerator"
        if len(a) != 2:
            err(name, "waveform = "
                      "bluetoothWaveformGenerator"
                      "(dataBits,cfg)")
        data = bits_col(name, a[0], "dataBits")
        d, mode, ptype = cfg_params(name, a[1])
        code, maxlen, hdrb, fec, has_crc, slots = \
            packet_info(name, mode, ptype)
        plen = int(fnum(d, "PayloadLength", maxlen))
        if len(data) != plen * 8 and ptype not in (
                "ID", "NULL", "POLL"):
            err(name, "طول dataBits برابر PayloadLength*8 "
                      "نیست")
        sps = int(fnum(d, "SamplesPerSymbol", 8))
        h = float(fnum(d, "ModulationIndex", 0.32))
        bits, _ = br_packet_bits(name, d, mode, ptype,
                                 data)
        if mode == "BR":
            return gfsk(bits, sps, h)
        # EDR: access+header GFSK, guard, sync, DPSK
        head = bits[:72 + 54]
        rest = bits[72 + 54:]
        wave_head = gfsk(head, sps, h).ravel()
        guard = np.zeros(5 * sps, dtype=complex)
        sync_bits = np.array(
            [1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1], dtype=int)
        bps = 2 if mode == "EDR2M" else 3
        # sync as DPSK symbols from a known pattern
        sync_syms = dpsk_mod(
            np.tile(sync_bits, bps)[:11 * bps], mode)
        payload_syms = dpsk_mod(rest, mode)
        trailer = dpsk_mod(np.zeros(2 * bps, dtype=int),
                           mode)
        # continue phase from sync into payload/trailer
        # (dpsk_mod restarts phase; rotate to match)
        def rotate(syms, ref):
            if len(syms) == 0:
                return syms
            return syms * (ref / abs(ref))
        payload_syms = rotate(payload_syms, sync_syms[-1])
        if len(payload_syms):
            trailer = rotate(trailer, payload_syms[-1])
        edr = np.concatenate(
            [sync_syms, payload_syms, trailer])
        wave_edr = np.repeat(edr, sps)
        return np.concatenate(
            [wave_head, guard, wave_edr]).reshape(-1, 1)

    def b_bt_receiver(it, a):
        name = "bluetoothIdealReceiver"
        if len(a) not in (1, 2):
            err(name, "[bits,info] = "
                      "bluetoothIdealReceiver(waveform,cfg)")
        wave = mat(name, a[0], "waveform", cx=True).ravel()
        if len(a) == 2 and isinstance(a[1], StructArray):
            d, mode, ptype = cfg_params(name, a[1])
        else:
            d = waveform_cfg_defaults()
            mode, ptype = "BR", "DM1"
        sps = int(fnum(d, "SamplesPerSymbol", 8))
        code, maxlen, hdrb, fec, has_crc, slots = \
            packet_info(name, mode, ptype)
        plen = int(fnum(d, "PayloadLength", maxlen))
        nbody = hdrb * 8 + plen * 8 + (16 if has_crc else 0)
        nstream = 54 + fec_len(nbody, fec)
        if mode == "BR":
            nsym = 72 + nstream
            sym = gfsk_demod(wave, sps, nsym)
            stream = sym[72:]
        else:
            head = gfsk_demod(wave, sps, 72 + 54)
            bps = 2 if mode == "EDR2M" else 3
            start = (72 + 54 + 5) * sps
            nsyms = 11 + math.ceil(nstream / bps) + 2
            seg = wave[start:start + nsyms * sps]
            syms = seg.reshape(-1, sps)[:, sps // 2]
            # drop sync symbols, demod payload+trailer
            rest = dpsk_demod(syms, mode)
            # first 11 symbols are sync: skip their bits
            stream = np.concatenate(
                [head[72:], rest[11 * bps:11 * bps
                                   + nstream]])
        if str(ftext(d, "WhitenStatus", "On")).lower() \
                == "on":
            init = farr(d, "WhitenInitialization",
                        np.zeros((7, 1))).ravel()
            stream = whiten_br(stream, init)
        header = (stream[:54].reshape(18, 3).sum(axis=1)
                  >= 2).astype(int)
        body = fec_decode(stream[54:], fec, nbody)
        data = body[hdrb * 8:hdrb * 8 + plen * 8]
        info = struct({
            "PacketType": ptype,
            "PayloadLength": float(plen),
            "LogicalTransportAddress": float(
                sum(int(header[j]) << j for j in range(3))),
            "HeaderControlBits":
                header[7:10].astype(float).reshape(-1, 1),
            "Mode": mode,
        })
        return multi_out(it, [
            data.astype(float).reshape(-1, 1), info])

    def packet_symbols(mode, ptype, plen, cte_len=0):
        """(duration seconds, symbol count)."""
        if mode in LE_MODES:
            rate = {"LE1M": 1e6, "LE2M": 2e6,
                    "LE500K": 1e6, "LE125K": 1e6}[mode]
            if mode == "LE1M":
                nsym = 8 + 32 + plen * 8
            elif mode == "LE2M":
                nsym = 16 + 32 + plen * 8
            else:
                s = 2 if mode == "LE500K" else 8
                nsym = 80 + 37 * 2 * 8 \
                    + (plen * 8 + 3) * 2 * s
            if cte_len and mode in ("LE1M", "LE2M"):
                nsym += cte_len * (2 if mode == "LE2M"
                                   else 1)
            return nsym / rate, nsym
        code, maxlen, hdrb, fec, has_crc, slots = \
            packet_info("bluetoothPacketDuration", mode,
                        ptype)
        if ptype == "ID":
            return 68e-6, 68
        nbody = hdrb * 8 + plen * 8 + (16 if has_crc else 0)
        if mode == "BR":
            nsym = 72 + 54 + fec_len(nbody, fec)
            return nsym * 1e-6, nsym
        bps = 2 if mode == "EDR2M" else 3
        nsym = 72 + 54 + 5 + 11 \
            + math.ceil(fec_len(nbody, fec) / bps) + 2
        return nsym * 1e-6, nsym

    def b_packet_duration(it, a):
        name = "bluetoothPacketDuration"
        if len(a) not in (3, 4):
            err(name, "[duration,symbols] = "
                      "bluetoothPacketDuration"
                      "(mode,packetType,payloadLength)")
        mode = text_arg(name, a[0], "mode").upper()
        ptype = text_arg(name, a[1], "packetType").upper()
        plen = iscal(name, a[2], "payloadLength", lo=0)
        cte = iscal(name, a[3], "cteLength", lo=0) \
            if len(a) == 4 else 0
        if mode not in LE_MODES + ("BR", "EDR2M",
                                   "EDR3M"):
            err(name, "mode ناشناخته است")
        dur, nsym = packet_symbols(mode, ptype, plen, cte)
        return multi_out(it, [one(dur), one(nsym)])

    # ---------- path loss / range ----------------------
    C_LIGHT = 299792458.0
    # environment -> (model, exponent, ref PL at 1 m)
    ENV_MODELS = {
        "Outdoor": ("TwoRayGroundReflection", 4.0),
        "Home": ("LogNormalShadowing", 3.0),
        "Office": ("LogNormalShadowing", 3.5),
        "Industrial": ("NISTPAP02", 2.0),
    }

    def fspl_db(dist, freq=2.44e9):
        lam = C_LIGHT / freq
        return 20 * math.log10(4 * math.pi * dist / lam)

    def path_loss_db(name, dist, env, ht=1.0, hr=1.0,
                     gain_db=0.0):
        if dist <= 0:
            err(name, "distance مثبت است")
        if env not in ENV_MODELS:
            err(name, "Environment یکی از Outdoor/Home/"
                      "Office/Industrial است")
        model, gamma = ENV_MODELS[env]
        if model == "TwoRayGroundReflection":
            # crossover: FSPL below, two-ray above
            d_cross = 4 * math.pi * ht * hr \
                / (C_LIGHT / 2.44e9)
            if dist <= d_cross:
                return fspl_db(dist)
            return 40 * math.log10(dist) \
                - 10 * math.log10(
                    (10 ** (gain_db / 10))
                    * ht ** 2 * hr ** 2)
        if model == "LogNormalShadowing":
            return fspl_db(1.0) \
                + 10 * gamma * math.log10(dist)
        # NIST PAP02-Task 6 two-slope
        pl0 = fspl_db(1.0)
        d1 = 10.0
        if dist <= d1:
            return pl0 + 20 * math.log10(dist)
        return pl0 + 20 * math.log10(d1) \
            + 35 * math.log10(dist / d1)

    def range_defaults():
        return {
            "Environment": "Outdoor",
            "SignalPowerType": "ReceiverSensitivity",
            "Mode": "LE1M",
            "ReceiverSensitivity": -73.0,
            "ReceivedSignalPower": -70.0,
            "LinkMargin": 15.0,
            "TransmitterPower": 0.0,
            "TransmitterAntennaGain": 0.0,
            "ReceiverAntennaGain": 0.0,
            "TransmitterCableLoss": 1.25,
            "ReceiverCableLoss": 1.25,
            "TransmitterAntennaHeight": 1.0,
            "ReceiverAntennaHeight": 1.0,
        }

    def range_derived(d):
        env = str(ftext(d, "Environment", "Outdoor"))
        env = env[:1].upper() + env[1:].lower()
        budget = fnum(d, "TransmitterPower", 0) \
            + fnum(d, "TransmitterAntennaGain", 0) \
            + fnum(d, "ReceiverAntennaGain", 0) \
            - fnum(d, "TransmitterCableLoss", 1.25) \
            - fnum(d, "ReceiverCableLoss", 1.25) \
            - fnum(d, "ReceiverSensitivity", -73) \
            - fnum(d, "LinkMargin", 15)
        lam = C_LIGHT / 2.44e9
        fspl_dist = lam / (4 * math.pi) \
            * 10 ** (budget / 20)
        model = ENV_MODELS.get(env, ("", 0))[0]
        return env, budget, fspl_dist, model

    def b_range_config(it, a):
        name = "bluetoothRangeConfig"
        cfg = make_cfg(name, range_defaults(), a)
        d = fields_of(name, cfg)
        env, budget, fspl_dist, model = range_derived(d)
        d["Environment"] = env
        d["FSPLDistance"] = float(fspl_dist)
        d["PathLossModel"] = model
        return struct(d)

    def b_path_loss(it, a):
        name = "bluetoothPathLoss"
        if len(a) not in (1, 2):
            err(name, "pl = bluetoothPathLoss"
                      "(distance,cfg)")
        dist = mat(name, a[0], "distance")
        env, ht, hr = "Outdoor", 1.0, 1.0
        if len(a) == 2:
            if isinstance(a[1], StructArray):
                d = fields_of(name, a[1])
                env = str(ftext(d, "Environment",
                                "Outdoor"))
                env = env[:1].upper() + env[1:].lower()
                ht = fnum(d, "TransmitterAntennaHeight", 1)
                hr = fnum(d, "ReceiverAntennaHeight", 1)
            else:
                env = text_arg(name, a[1],
                               "Environment")
                env = env[:1].upper() + env[1:].lower()
        out = np.array(
            [[path_loss_db(name, float(x), env, ht, hr)
              for x in row] for row in dist])
        return out

    def b_range(it, a):
        name = "bluetoothRange"
        if len(a) != 1:
            err(name, "distance = bluetoothRange(cfg)")
        d = fields_of(name, a[0])
        if str(ftext(d, "SignalPowerType",
                     "ReceiverSensitivity")).lower() \
                != "receiversensitivity":
            err(name, "SignalPowerType="
                      "ReceivedSignalPower ساخته نشده "
                      "است (D7)")
        env, budget, fspl_dist, model = range_derived(d)
        ht = fnum(d, "TransmitterAntennaHeight", 1)
        hr = fnum(d, "ReceiverAntennaHeight", 1)
        # invert path loss by bisection (monotone)
        lo, hi = 1e-3, 1e6
        for _ in range(200):
            mid = math.sqrt(lo * hi)
            if path_loss_db(name, mid, env, ht, hr) \
                    < budget:
                lo = mid
            else:
                hi = mid
        return one(math.sqrt(lo * hi))

    # ---------- angle / position -----------------------
    def angle_cfg_defaults():
        return {
            "ArraySize": 2.0,
            "ElementSpacing": 0.5,
            "EnableCustomArray": 0.0,
            "SlotDuration": 2.0,
            "SwitchingPattern": np.array([[1.0, 2.0]]),
        }

    def b_angle_config(it, a):
        return make_cfg("bleAngleEstimateConfig",
                        angle_cfg_defaults(), a)

    def b_angle_estimate(it, a):
        name = "bleAngleEstimate"
        if len(a) != 2:
            err(name, "angle = bleAngleEstimate"
                      "(IQsamples,cfgAngle)")
        iq = mat(name, a[0], "IQsamples", cx=True).ravel()
        d = fields_of(name, a[1], "cfgAngle")
        if fnum(d, "EnableCustomArray", 0):
            err(name, "آرایهٔ سفارشی ساخته نشده است (D8)")
        if len(iq) < 9:
            err(name, "IQsamples دست‌کم ۹ نمونه است")
        slot = fnum(d, "SlotDuration", 2)
        pattern = farr(d, "SwitchingPattern",
                       np.array([[1.0, 2.0]])).ravel()
        spacing = farr(d, "ElementSpacing",
                       np.array([[0.5]])).ravel()
        asize = farr(d, "ArraySize",
                     np.array([[2.0]])).ravel()
        # reference period: remove tone phase slope
        ref = iq[:8]
        steps = np.angle(ref[1:] * np.conj(ref[:-1]))
        slope = np.angle(np.mean(np.exp(1j * steps)))
        # sample k sits (8 + k*(2*slot) + slot) us after
        # the reference start, in 1-us IQ-sample units the
        # reference samples are 1 us apart
        ants = iq[8:]
        phases = []
        idxs = []
        for k, s in enumerate(ants):
            t_us = 8 + k * 2 * slot + slot
            phases.append(np.angle(s) - slope * t_us)
            idxs.append(int(pattern[k % len(pattern)]) - 1)
        phases = np.unwrap(np.array(phases))
        # reference antenna phase = mean of first-cycle
        # samples on element 0 if present
        if len(asize) == 1:
            # ULA: phase = c - 2*pi*spacing*sin(theta)*i
            x = np.array(idxs, dtype=float)
            A = np.column_stack([np.ones_like(x), x])
            coef, *_ = np.linalg.lstsq(A, phases,
                                       rcond=None)
            s = -coef[1] / (2 * math.pi * spacing[0])
            s = max(-1.0, min(1.0, s))
            return one(math.degrees(math.asin(s)))
        rows, cols = int(asize[0]), int(asize[1])
        # planar array, element index row-major
        pos = np.array(
            [[(i % cols) * spacing[-1],
              (i // cols) * spacing[0]] for i in idxs],
            dtype=float)
        A = np.column_stack(
            [np.ones(len(pos)), pos])
        coef, *_ = np.linalg.lstsq(A, phases, rcond=None)
        # coef[1] = -2pi * u_x, coef[2] = -2pi * u_y
        ux = -coef[1] / (2 * math.pi)
        uy = -coef[2] / (2 * math.pi)
        uz2 = max(0.0, 1 - ux ** 2 - uy ** 2)
        az = math.degrees(math.atan2(uy, ux))
        el = math.degrees(math.asin(math.sqrt(uz2)))
        return np.array([[az, el]])

    def b_position_estimate(it, a):
        name = "blePositionEstimate"
        if len(a) < 3:
            err(name, "pos = blePositionEstimate"
                      "(locators,method,...)")
        loc = mat(name, a[0], "locators")
        method = text_arg(name, a[1], "method").lower()
        dim = loc.shape[0]
        if method == "angulation":
            ang = mat(name, a[2], "angles")
            if ang.shape[1] != loc.shape[1]:
                err(name, "angles ستون به‌ازای هر مکان‌یاب")
            # least-squares intersection of rays
            A = np.zeros((dim, dim))
            bvec = np.zeros(dim)
            for j in range(loc.shape[1]):
                az = math.radians(ang[0, j])
                if dim == 2:
                    u = np.array([math.cos(az),
                                  math.sin(az)])
                else:
                    el = math.radians(ang[1, j])
                    u = np.array(
                        [math.cos(el) * math.cos(az),
                         math.cos(el) * math.sin(az),
                         math.sin(el)])
                P = np.eye(dim) - np.outer(u, u)
                A += P
                bvec += P @ loc[:, j]
            pos = np.linalg.solve(A, bvec)
            return pos.reshape(-1, 1)
        if method == "lateration":
            dist = mat(name, a[2], "distances").ravel()
            if len(dist) != loc.shape[1]:
                err(name, "distances به‌ازای هر مکان‌یاب")
            # linearised: subtract first locator equation
            A = 2 * (loc[:, 1:] - loc[:, [0]]).T
            bvec = (dist[0] ** 2 - dist[1:] ** 2
                    + np.sum(loc[:, 1:] ** 2, axis=0)
                    - np.sum(loc[:, 0] ** 2))
            pos, *_ = np.linalg.lstsq(A, bvec, rcond=None)
            # one Gauss-Newton refinement
            for _ in range(20):
                r = pos[:, None] - loc
                dn = np.linalg.norm(r, axis=0)
                J = (r / dn).T
                step, *_ = np.linalg.lstsq(
                    J, dist - dn, rcond=None)
                pos = pos + step
                if np.linalg.norm(step) < 1e-12:
                    break
            return pos.reshape(-1, 1)
        if method == "distance-angle":
            if len(a) != 4:
                err(name, "distance-angle فاصله و زاویه "
                          "می‌خواهد")
            dist = scalar(name, a[2], "distance")
            ang = mat(name, a[3], "angle").ravel()
            az = math.radians(ang[0])
            if dim == 2:
                u = np.array([math.cos(az),
                              math.sin(az)])
            else:
                el = math.radians(ang[1])
                u = np.array(
                    [math.cos(el) * math.cos(az),
                     math.cos(el) * math.sin(az),
                     math.sin(el)])
            return (loc[:, 0] + dist * u).reshape(-1, 1)
        err(name, "method یکی از angulation/lateration/"
                  "distance-angle است")

    # ---------- LL advertising PDU ---------------------
    ADV_TYPES = {
        "advertising indication": 0,
        "advertising direct indication": 1,
        "advertising non connectable indication": 2,
        "scan request": 3,
        "scan response": 4,
        "connection indication": 5,
        "advertising scan indication": 6,
    }

    def adv_cfg_defaults(ptype="Advertising indication"):
        d = {
            "PDUType": ptype,
            "ChannelSelection": "Algorithm1",
            "AdvertiserAddressType": "Random",
            "AdvertiserAddress": "0123456789AB",
        }
        t = ptype.lower()
        if t in ("advertising indication",
                 "advertising non connectable indication",
                 "advertising scan indication"):
            d["AdvertisingData"] = "020106"
        elif t == "scan response":
            d["ScanResponseData"] = "020106"
        elif t == "advertising direct indication":
            d["TargetAddressType"] = "Random"
            d["TargetAddress"] = "0123456789CD"
        elif t == "scan request":
            d["ScannerAddressType"] = "Random"
            d["ScannerAddress"] = "0123456789CD"
        return d

    def b_adv_config(it, a):
        name = "bleLLAdvertisingChannelPDUConfig"
        o = nv_pairs(name, a)
        ptype = str(ftext(o, "pdutype",
                          "Advertising indication"))
        if ptype.lower() not in ADV_TYPES:
            err(name, "PDUType ناشناخته است")
        d = adv_cfg_defaults(ptype)
        canon = {k.lower(): k for k in d}
        # allow fields of other types too
        extra = {"targetaddresstype": "TargetAddressType",
                 "targetaddress": "TargetAddress",
                 "scanneraddresstype":
                     "ScannerAddressType",
                 "scanneraddress": "ScannerAddress",
                 "advertisingdata": "AdvertisingData",
                 "scanresponsedata": "ScanResponseData"}
        canon.update(extra)
        for k, v in o.items():
            if k not in canon:
                err(name, f"گزینهٔ ناشناخته: {k}")
            d[canon[k]] = v
        return struct(d)

    def addr_air_bytes(name, v, what):
        bs = hex_bytes(name, v, what)
        if len(bs) != 6:
            err(name, f"{what} شش بایت هگز است")
        return bs[::-1]  # least-significant byte first

    def adv_payload(name, d):
        ptype = str(ftext(d, "PDUType",
                          "Advertising indication"))
        t = ptype.lower()
        if t == "connection indication":
            err(name, "Connection indication ساخته نشده "
                      "است (D3)")
        adv_a = addr_air_bytes(
            name, ftext(d, "AdvertiserAddress",
                        "0123456789AB"),
            "AdvertiserAddress")
        if t == "scan request":
            scan_a = addr_air_bytes(
                name, ftext(d, "ScannerAddress",
                            "0123456789CD"),
                "ScannerAddress")
            return ptype, scan_a + adv_a
        if t == "advertising direct indication":
            tgt = addr_air_bytes(
                name, ftext(d, "TargetAddress",
                            "0123456789CD"),
                "TargetAddress")
            return ptype, adv_a + tgt
        key = "ScanResponseData" if t == "scan response" \
            else "AdvertisingData"
        data = hex_bytes(name, ftext(d, key, "020106"),
                         key)
        return ptype, adv_a + data

    def adv_header_byte(d, ptype):
        t = ptype.lower()
        chsel = 1 if str(ftext(
            d, "ChannelSelection",
            "Algorithm1")).lower() == "algorithm2" else 0
        txadd = 1 if str(ftext(
            d, "AdvertiserAddressType",
            "Random")).lower() == "random" else 0
        rxadd = 0
        if t == "advertising direct indication":
            rxadd = 1 if str(ftext(
                d, "TargetAddressType",
                "Random")).lower() == "random" else 0
        elif t == "scan request":
            # TxAdd is scanner type, RxAdd advertiser
            txadd = 1 if str(ftext(
                d, "ScannerAddressType",
                "Random")).lower() == "random" else 0
            rxadd = 1 if str(ftext(
                d, "AdvertiserAddressType",
                "Random")).lower() == "random" else 0
        return (ADV_TYPES[t] | (chsel << 5)
                | (txadd << 6) | (rxadd << 7))

    def b_adv_pdu(it, a):
        name = "bleLLAdvertisingChannelPDU"
        if len(a) != 1:
            err(name, "pdu = bleLLAdvertisingChannelPDU"
                      "(cfg)")
        d = fields_of(name, a[0])
        ptype, payload = adv_payload(name, d)
        if len(payload) > 37:
            err(name, "بار تبلیغاتی بیش از حد مجاز است")
        header = [adv_header_byte(d, ptype),
                  len(payload)]
        bits = bytes_to_bits(header + payload)
        bits = crc24_append(bits, 0x555555)
        return bits.astype(float).reshape(-1, 1)

    def b_adv_decode(it, a):
        name = "bleLLAdvertisingChannelPDUDecode"
        if len(a) != 1:
            err(name, "[status,cfg] = "
                      "bleLLAdvertisingChannelPDUDecode"
                      "(pdu)")
        bits = bits_col(name, a[0], "pdu")
        if len(bits) % 8 or len(bits) < 8 * 5:
            return multi_out(it, [one(-102),
                                  struct({})])
        bs = bits_to_bytes(bits)
        # CRC check: recompute over header+payload
        body = bits[:-24]
        reg = le_crc24(body, 0x555555)
        tail = [(reg >> (23 - j)) & 1 for j in range(24)]
        if list(bits[-24:]) != tail:
            return multi_out(it, [one(-101),
                                  struct({})])
        length = bs[1]
        if length != len(bs) - 2 - 3:
            return multi_out(it, [one(-102),
                                  struct({})])
        code = bs[0] & 0x0F
        inv = {v: k for k, v in ADV_TYPES.items()}
        if code not in inv:
            return multi_out(it, [one(-103),
                                  struct({})])
        ptype = inv[code].title()
        ptype = ptype.replace("Non Connectable",
                              "non connectable")
        d = adv_cfg_defaults(ptype)
        d["ChannelSelection"] = "Algorithm2" \
            if (bs[0] >> 5) & 1 else "Algorithm1"
        payload = bs[2:2 + length]
        t = inv[code]
        def addr_text(bs6):
            return "".join(f"{b:02X}"
                           for b in bs6[::-1])
        if t == "scan request":
            d["ScannerAddress"] = addr_text(payload[:6])
            d["AdvertiserAddress"] = \
                addr_text(payload[6:12])
            d["ScannerAddressType"] = "Random" \
                if (bs[0] >> 6) & 1 else "Public"
            d["AdvertiserAddressType"] = "Random" \
                if (bs[0] >> 7) & 1 else "Public"
        else:
            d["AdvertiserAddress"] = \
                addr_text(payload[:6])
            d["AdvertiserAddressType"] = "Random" \
                if (bs[0] >> 6) & 1 else "Public"
            if t == "advertising direct indication":
                d["TargetAddress"] = \
                    addr_text(payload[6:12])
                d["TargetAddressType"] = "Random" \
                    if (bs[0] >> 7) & 1 else "Public"
            else:
                key = "ScanResponseData" \
                    if t == "scan response" \
                    else "AdvertisingData"
                d[key] = "".join(
                    f"{b:02X}" for b in payload[6:])
        return multi_out(it, [one(0), struct(d)])

    # ---------- LL data PDU ----------------------------
    LLID_TYPES = {
        "data (continuation fragment/empty)": 1,
        "data (start fragment/complete)": 2,
        "control": 3,
    }

    def data_cfg_defaults():
        return {
            "LLID": "Data (continuation fragment/empty)",
            "NESN": 0.0, "SequenceNumber": 0.0,
            "MoreData": 0.0, "CRCInitialization": "012345",
        }

    def b_data_config(it, a):
        return make_cfg("bleLLDataChannelPDUConfig",
                        data_cfg_defaults(), a)

    def crc_init_value(name, v):
        bs = hex_bytes(name, v, "CRCInitialization")
        if len(bs) != 3:
            err(name, "CRCInitialization سه بایت هگز است")
        return (bs[0] << 16) | (bs[1] << 8) | bs[2]

    def b_data_pdu(it, a):
        name = "bleLLDataChannelPDU"
        if len(a) != 2:
            err(name, "pdu = bleLLDataChannelPDU"
                      "(cfg,payload)")
        d = fields_of(name, a[0])
        llid_t = str(ftext(
            d, "LLID",
            "Data (continuation fragment/empty)"))
        if llid_t.lower() not in LLID_TYPES:
            err(name, "LLID ناشناخته است")
        payload = hex_bytes(name, a[1], "payload")
        if len(payload) > 251:
            err(name, "payload بیش از ۲۵۱ بایت است")
        b0 = LLID_TYPES[llid_t.lower()] \
            | (int(fnum(d, "NESN", 0)) & 1) << 2 \
            | (int(fnum(d, "SequenceNumber", 0)) & 1) << 3 \
            | (int(fnum(d, "MoreData", 0)) & 1) << 4
        bits = bytes_to_bits([b0, len(payload)]
                             + payload)
        init = crc_init_value(
            name, ftext(d, "CRCInitialization",
                        "012345"))
        bits = crc24_append(bits, init)
        return bits.astype(float).reshape(-1, 1)

    def b_data_decode(it, a):
        name = "bleLLDataChannelPDUDecode"
        if len(a) not in (2, 3):
            err(name, "[status,cfg,payload] = "
                      "bleLLDataChannelPDUDecode"
                      "(pdu,crcInit)")
        bits = bits_col(name, a[0], "pdu")
        init = crc_init_value(name, text_arg(
            name, a[1], "crcInit"))
        empty = StringArray([[""]])
        if len(bits) % 8 or len(bits) < 8 * 5:
            return multi_out(
                it, [one(-102), struct({}), empty])
        bs = bits_to_bytes(bits)
        reg = le_crc24(bits[:-24], init)
        tail = [(reg >> (23 - j)) & 1 for j in range(24)]
        if list(bits[-24:]) != tail:
            return multi_out(
                it, [one(-101), struct({}), empty])
        length = bs[1]
        if length != len(bs) - 5:
            return multi_out(
                it, [one(-102), struct({}), empty])
        inv = {v: k for k, v in LLID_TYPES.items()}
        code = bs[0] & 3
        if code not in inv:
            return multi_out(
                it, [one(-103), struct({}), empty])
        d = data_cfg_defaults()
        d["LLID"] = inv[code].capitalize()
        d["LLID"] = d["LLID"].replace(
            "(continuation", "(continuation").replace(
            "(start", "(start")
        # canonical capitalisation
        d["LLID"] = {
            1: "Data (continuation fragment/empty)",
            2: "Data (start fragment/complete)",
            3: "Control"}[code]
        d["NESN"] = float((bs[0] >> 2) & 1)
        d["SequenceNumber"] = float((bs[0] >> 3) & 1)
        d["MoreData"] = float((bs[0] >> 4) & 1)
        d["CRCInitialization"] = f"{init:06X}"
        payload = bs[2:2 + length]
        return multi_out(it, [one(0), struct(d),
                              hex_rows(payload)])

    # ---------- ATT PDU --------------------------------
    ATT_OPCODES = {
        "error response": 0x01,
        "exchange mtu request": 0x02,
        "exchange mtu response": 0x03,
        "information request": 0x04,
        "information response": 0x05,
        "read by type request": 0x08,
        "read request": 0x0A,
        "read response": 0x0B,
        "write request": 0x12,
        "write response": 0x13,
        "write command": 0x52,
    }
    ATT_ERRORS = {
        "invalid handle": 0x01,
        "read not permitted": 0x02,
        "write not permitted": 0x03,
        "invalid pdu": 0x04,
        "request not supported": 0x06,
        "invalid offset": 0x07,
        "attribute not found": 0x0A,
        "invalid attribute value length": 0x0D,
    }

    def att_cfg_defaults(opcode="Information request"):
        d = {"Opcode": opcode}
        t = opcode.lower()
        if t in ("information request",
                 "read by type request"):
            d["StartHandle"] = "0001"
            d["EndHandle"] = "FFFF"
            if t == "read by type request":
                d["AttributeType"] = "2800"
        elif t == "error response":
            d["RequestedOpcode"] = "Read request"
            d["AttributeHandle"] = "0001"
            d["ErrorMessage"] = "Invalid handle"
        elif t in ("exchange mtu request",
                   "exchange mtu response"):
            d["ClientRxMTU"] = 23.0
        elif t in ("read request", "write request",
                   "write command"):
            d["AttributeHandle"] = "0001"
            if t != "read request":
                d["AttributeValue"] = "00"
        elif t == "read response":
            d["AttributeValue"] = "00"
        return d

    def b_att_config(it, a):
        name = "bleATTPDUConfig"
        o = nv_pairs(name, a)
        opcode = str(ftext(o, "opcode",
                           "Information request"))
        if opcode.lower() not in ATT_OPCODES:
            err(name, "Opcode ناشناخته است")
        d = att_cfg_defaults(opcode)
        canon = {k.lower(): k for k in d}
        canon.update({
            "starthandle": "StartHandle",
            "endhandle": "EndHandle",
            "attributetype": "AttributeType",
            "attributehandle": "AttributeHandle",
            "attributevalue": "AttributeValue",
            "requestedopcode": "RequestedOpcode",
            "errormessage": "ErrorMessage",
            "clientrxmtu": "ClientRxMTU"})
        for k, v in o.items():
            if k not in canon:
                err(name, f"گزینهٔ ناشناخته: {k}")
            d[canon[k]] = v
        return struct(d)

    def u16le(name, v, what):
        bs = hex_bytes(name, v, what)
        if len(bs) != 2:
            err(name, f"{what} دو بایت هگز است")
        return [bs[1], bs[0]]

    def b_att_pdu(it, a):
        name = "bleATTPDU"
        if len(a) != 1:
            err(name, "pdu = bleATTPDU(cfg)")
        d = fields_of(name, a[0])
        opcode = str(ftext(d, "Opcode",
                           "Information request"))
        t = opcode.lower()
        if t not in ATT_OPCODES:
            err(name, "Opcode ناشناخته است")
        if t in ("write request", "write command",
                 "read response", "information response"):
            err(name, f"Opcode {opcode} ساخته نشده است "
                      "(D4)")
        out = [ATT_OPCODES[t]]
        if t in ("information request",
                 "read by type request"):
            out += u16le(name, ftext(d, "StartHandle",
                                     "0001"),
                         "StartHandle")
            out += u16le(name, ftext(d, "EndHandle",
                                     "FFFF"), "EndHandle")
            if t == "read by type request":
                out += u16le(
                    name, ftext(d, "AttributeType",
                                "2800"), "AttributeType")
        elif t == "error response":
            req = str(ftext(d, "RequestedOpcode",
                            "Read request")).lower()
            if req not in ATT_OPCODES:
                err(name, "RequestedOpcode ناشناخته است")
            out.append(ATT_OPCODES[req])
            out += u16le(name, ftext(d, "AttributeHandle",
                                     "0001"),
                         "AttributeHandle")
            msg = str(ftext(d, "ErrorMessage",
                            "Invalid handle")).lower()
            if msg not in ATT_ERRORS:
                err(name, "ErrorMessage ناشناخته است")
            out.append(ATT_ERRORS[msg])
        elif t in ("exchange mtu request",
                   "exchange mtu response"):
            mtu = int(fnum(d, "ClientRxMTU", 23))
            out += [mtu & 0xFF, (mtu >> 8) & 0xFF]
        elif t == "read request":
            out += u16le(name, ftext(d, "AttributeHandle",
                                     "0001"),
                         "AttributeHandle")
        return hex_rows(out)

    def b_att_decode(it, a):
        name = "bleATTPDUDecode"
        if len(a) != 1:
            err(name, "[status,cfg] = "
                      "bleATTPDUDecode(attPDU)")
        bs = hex_bytes(name, a[0], "attPDU") \
            if not isinstance(a[0], StringArray) else \
            [int(r[0], 16) for r in a[0].data]
        inv = {v: k for k, v in ATT_OPCODES.items()}
        if not bs or bs[0] not in inv:
            return multi_out(it, [one(-401),
                                  struct({})])
        t = inv[bs[0]]
        need = {"information request": 5,
                "read by type request": 7,
                "error response": 5,
                "exchange mtu request": 3,
                "exchange mtu response": 3,
                "read request": 3,
                "write response": 1}.get(t)
        if need is None or len(bs) < need:
            return multi_out(it, [one(-402),
                                  struct({})])
        opcode = t.title().replace("Mtu", "MTU")
        d = att_cfg_defaults(opcode)
        def h16(i):
            return f"{bs[i + 1]:02X}{bs[i]:02X}"
        if t in ("information request",
                 "read by type request"):
            d["StartHandle"] = h16(1)
            d["EndHandle"] = h16(3)
            if t == "read by type request":
                d["AttributeType"] = h16(5)
        elif t == "error response":
            d["RequestedOpcode"] = inv.get(
                bs[1], "Read request").title()
            d["AttributeHandle"] = h16(2)
            einv = {v: k for k, v in ATT_ERRORS.items()}
            d["ErrorMessage"] = einv.get(
                bs[4], "Invalid handle").capitalize()
        elif t in ("exchange mtu request",
                   "exchange mtu response"):
            d["ClientRxMTU"] = float(bs[1]
                                     | (bs[2] << 8))
        elif t == "read request":
            d["AttributeHandle"] = h16(1)
        return multi_out(it, [one(0), struct(d)])

    # ---------- test waveform --------------------------
    def test_cfg_defaults():
        return {
            "Mode": "LE1M", "PacketType": "ConnectionCTE",
            "PayloadType": 0.0, "PayloadLength": 37.0,
            "SamplesPerSymbol": 8.0,
            "ChannelIndex": 37.0,
            "ModulationIndex": 0.5, "PulseLength": 1.0,
            "CTELength": 16.0,
            "CTEType": np.zeros((2, 1)),
        }

    def b_test_config(it, a):
        return make_cfg("bluetoothTestWaveformConfig",
                        test_cfg_defaults(), a)

    def prbs_bits(n, deg, taps):
        reg = (1 << deg) - 1
        out = []
        for _ in range(n):
            out.append((reg >> (deg - 1)) & 1)
            fb = 0
            for t in taps:
                fb ^= (reg >> (t - 1)) & 1
            reg = ((reg << 1) & ((1 << deg) - 1)) | fb
        return np.array(out, dtype=int)

    def test_payload(ptype, nbytes):
        n = nbytes * 8
        if ptype == 0:
            return prbs_bits(n, 9, [9, 5])
        if ptype == 3:
            return prbs_bits(n, 15, [15, 14])
        patterns = {1: [1, 1, 1, 1, 0, 0, 0, 0],
                    2: [1, 0, 1, 0, 1, 0, 1, 0],
                    4: [1] * 8, 5: [0] * 8,
                    6: [0, 0, 0, 0, 1, 1, 1, 1],
                    7: [0, 1, 0, 1, 0, 1, 0, 1]}
        if ptype not in patterns:
            err("bluetoothTestWaveform",
                "PayloadType در بازهٔ ۰ تا ۷ است")
        pat = patterns[ptype]
        return np.array([pat[i % 8] for i in range(n)],
                        dtype=int)

    def b_test_waveform(it, a):
        name = "bluetoothTestWaveform"
        if len(a) != 1:
            err(name, "waveform = bluetoothTestWaveform"
                      "(cfg)")
        d = fields_of(name, a[0])
        mode = str(ftext(d, "Mode", "LE1M")).upper()
        if mode not in LE_MODES:
            err(name, "حالت BR/EDR ساخته نشده است (D5)")
        plen = int(fnum(d, "PayloadLength", 37))
        ptype = int(fnum(d, "PayloadType", 0))
        payload = test_payload(ptype, plen)
        # LE test PDU: header (payload type, length),
        # payload, CRC-24 with advertising init
        header = bytes_to_bits([ptype & 0x0F, plen])
        msg = crc24_append(
            np.concatenate([header, payload]), 0x555555)
        o = {"mode": mode,
             "chan": int(fnum(d, "ChannelIndex", 37)),
             "sps": int(fnum(d, "SamplesPerSymbol", 8)),
             "aa": ADV_AA, "df": "disabled",
             "whiten": True,
             "h": float(fnum(d, "ModulationIndex", 0.5)),
             "pulse": int(fnum(d, "PulseLength", 1)),
             "slot": 2,
             "cte_len": int(fnum(d, "CTELength", 16))}
        pkt = str(ftext(d, "PacketType",
                        "ConnectionCTE")).lower()
        bits = le_packet_bits(msg, o)
        if "cte" in pkt:
            bits = np.concatenate([bits, cte_bits(o)])
        return gfsk(bits, o["sps"], o["h"], o["pulse"])

    # ---------- registration ---------------------------
    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("bleWaveformGenerator", b_ble_waveform,
        "waveform = bleWaveformGenerator(message,...)\n"
        "موج PHY بلوتوث کم‌مصرف (GFSK).\n"
        "مثال: s=length(bleWaveformGenerator"
        "(ones(80,1)))", (-1, 1))
    reg("bleIdealReceiver", b_ble_receiver,
        "[bits,accessAddr,iq] = bleIdealReceiver"
        "(waveform,...)\n"
        "رمزگشایی ایده‌آل موج LE.\n"
        "مثال: w=bleWaveformGenerator(ones(80,1)); "
        "[b,a]=bleIdealReceiver(w); s=sum(b)", (-1, -1))
    reg("bluetoothWaveformGenerator", b_bt_waveform,
        "waveform = bluetoothWaveformGenerator"
        "(dataBits,cfg)\n"
        "موج BR/EDR بلوتوث کلاسیک.\n"
        "مثال: c=bluetoothWaveformConfig(); "
        "s=length(bluetoothWaveformGenerator"
        "(ones(136,1),c))", (2, 1))
    reg("bluetoothWaveformConfig", b_waveform_config,
        "cfg = bluetoothWaveformConfig(Name,Value)\n"
        "پیکربندی موج BR/EDR.\n"
        "مثال: c=bluetoothWaveformConfig(); "
        "s=c.SamplesPerSymbol", (-1, 1))
    reg("bluetoothIdealReceiver", b_bt_receiver,
        "[bits,info] = bluetoothIdealReceiver"
        "(waveform,cfg)\n"
        "رمزگشایی ایده‌آل موج BR/EDR.\n"
        "مثال: c=bluetoothWaveformConfig(); "
        "w=bluetoothWaveformGenerator(ones(136,1),c); "
        "[b,i]=bluetoothIdealReceiver(w,c); s=sum(b)",
        (-1, -1))
    reg("bluetoothPacketDuration", b_packet_duration,
        "[duration,symbols] = bluetoothPacketDuration"
        "(mode,packetType,payloadLength)\n"
        "مدت بستهٔ بلوتوث.\n"
        "مثال: s=bluetoothPacketDuration"
        "('BR','DM1',17)", (-1, -1))
    reg("bluetoothPathLoss", b_path_loss,
        "pl = bluetoothPathLoss(distance,cfg)\n"
        "تلفات مسیر بر حسب محیط.\n"
        "مثال: s=bluetoothPathLoss(10)", (-1, 1))
    reg("bluetoothRange", b_range,
        "distance = bluetoothRange(cfg)\n"
        "برد برآوردی پیوند بلوتوث.\n"
        "مثال: s=bluetoothRange(bluetoothRangeConfig())",
        (1, 1))
    reg("bluetoothRangeConfig", b_range_config,
        "cfg = bluetoothRangeConfig(Name,Value)\n"
        "پیکربندی برآورد برد.\n"
        "مثال: c=bluetoothRangeConfig(); "
        "s=c.FSPLDistance", (-1, 1))
    reg("bleAngleEstimate", b_angle_estimate,
        "angle = bleAngleEstimate(IQsamples,cfgAngle)\n"
        "برآورد زاویهٔ ورود/خروج LE.\n"
        "مثال: c=bleAngleEstimateConfig(); "
        "s=bleAngleEstimate(exp(1i*(0:11)'),c)", (2, 1))
    reg("bleAngleEstimateConfig", b_angle_config,
        "cfg = bleAngleEstimateConfig(Name,Value)\n"
        "پیکربندی برآورد زاویه.\n"
        "مثال: c=bleAngleEstimateConfig(); "
        "s=c.ElementSpacing", (-1, 1))
    reg("blePositionEstimate", b_position_estimate,
        "pos = blePositionEstimate(locators,method,...)"
        "\nبرآورد موقعیت گره LE.\n"
        "مثال: s=blePositionEstimate([0 10;0 0],"
        "'angulation',[45 135]); s=s(1)", (-1, 1))
    reg("bleCTEIQSample", b_cte_iq,
        "iq = bleCTEIQSample(cteWaveform,...)\n"
        "نمونه‌برداری IQ از CTE.\n"
        "مثال: s=length(bleCTEIQSample"
        "(ones(128,1)))", (-1, 1))
    reg("bleLLAdvertisingChannelPDU", b_adv_pdu,
        "pdu = bleLLAdvertisingChannelPDU(cfg)\n"
        "PDU کانال تبلیغاتی LL.\n"
        "مثال: s=length(bleLLAdvertisingChannelPDU"
        "(bleLLAdvertisingChannelPDUConfig()))", (1, 1))
    reg("bleLLAdvertisingChannelPDUConfig",
        b_adv_config,
        "cfg = bleLLAdvertisingChannelPDUConfig"
        "(Name,Value)\n"
        "پیکربندی PDU تبلیغاتی.\n"
        "مثال: c=bleLLAdvertisingChannelPDUConfig(); "
        "s=length(c.AdvertiserAddress)", (-1, 1))
    reg("bleLLAdvertisingChannelPDUDecode",
        b_adv_decode,
        "[status,cfg] = "
        "bleLLAdvertisingChannelPDUDecode(pdu)\n"
        "رمزگشایی PDU تبلیغاتی.\n"
        "مثال: p=bleLLAdvertisingChannelPDU"
        "(bleLLAdvertisingChannelPDUConfig()); "
        "[st,c]=bleLLAdvertisingChannelPDUDecode(p); "
        "s=st", (1, -1))
    reg("bleLLDataChannelPDU", b_data_pdu,
        "pdu = bleLLDataChannelPDU(cfg,payload)\n"
        "PDU کانال دادهٔ LL.\n"
        "مثال: s=length(bleLLDataChannelPDU"
        "(bleLLDataChannelPDUConfig(),'030004000A0100'))",
        (2, 1))
    reg("bleLLDataChannelPDUConfig", b_data_config,
        "cfg = bleLLDataChannelPDUConfig(Name,Value)\n"
        "پیکربندی PDU داده.\n"
        "مثال: c=bleLLDataChannelPDUConfig(); s=c.NESN",
        (-1, 1))
    reg("bleLLDataChannelPDUDecode", b_data_decode,
        "[status,cfg,payload] = "
        "bleLLDataChannelPDUDecode(pdu,crcInit)\n"
        "رمزگشایی PDU داده.\n"
        "مثال: p=bleLLDataChannelPDU"
        "(bleLLDataChannelPDUConfig(),'030004000A0100'); "
        "[st,c,pl]=bleLLDataChannelPDUDecode"
        "(p,'012345'); s=st", (-1, -1))
    reg("bluetoothTestWaveform", b_test_waveform,
        "waveform = bluetoothTestWaveform(cfg)\n"
        "موج آزمون RF-PHY بلوتوث LE.\n"
        "مثال: s=length(bluetoothTestWaveform"
        "(bluetoothTestWaveformConfig()))", (1, 1))
    reg("bluetoothTestWaveformConfig", b_test_config,
        "cfg = bluetoothTestWaveformConfig"
        "(Name,Value)\n"
        "پیکربندی موج آزمون.\n"
        "مثال: c=bluetoothTestWaveformConfig(); "
        "s=c.PayloadLength", (-1, 1))
    reg("bleATTPDUConfig", b_att_config,
        "cfg = bleATTPDUConfig(Name,Value)\n"
        "پیکربندی PDU پروتکل ATT.\n"
        "مثال: c=bleATTPDUConfig(); "
        "s=length(c.StartHandle)", (-1, 1))
    reg("bleATTPDU", b_att_pdu,
        "pdu = bleATTPDU(cfg)\n"
        "تولید PDU پروتکل ATT.\n"
        "مثال: s=length(bleATTPDU(bleATTPDUConfig()))",
        (1, 1))
    reg("bleATTPDUDecode", b_att_decode,
        "[status,cfg] = bleATTPDUDecode(attPDU)\n"
        "رمزگشایی PDU پروتکل ATT.\n"
        "مثال: [st,c]=bleATTPDUDecode"
        "(bleATTPDU(bleATTPDUConfig())); s=st", (1, -1))
    return S
