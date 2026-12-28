# -*- coding: utf-8 -*-
"""گام ۶۴۵ — سازگاری Bluetooth: نقص‌های D1 تا D8 گام ۶۴۲.

D1: نمونه‌برداری CTE با SlotDuration=1 در
bleIdealReceiver (۸ نمونهٔ مرجع + یک نمونه در هر جفت
اسلات switch/sample؛ شمار 8+(CTE-12)/(2*slot)).
جای دقیق نمونه و فاز مطلق GFSK در برابر MathWorks
وارسی نشده و سنجاق است.
D2: بستهٔ DV (صدای ۸۰بیتی بی-FEC + میدان داده با
سرآیند یک‌بایتی و CRC-16 و همینگ 15,10؛ PayloadLength
مجموع بایت‌های کاربر ۱۰ تا ۱۹) در مولد و گیرنده و
bluetoothPacketDuration. کد دسترسی BCH استاندارد و
چندجمله‌ای HEC مشخصات بازتولید نشده و سنجاق است.
D3: Connection indication ‏(CONNECT_IND: ‏InitA و
AdvA و LLData ‏۲۲بایتی، مجموع 288 بیت) در پیکربندی و
مولد و رمزگشای PDU تبلیغاتی. نام و پیش‌فرض فیلدهای
MathWorks وارسی نشده و سنجاق است.
D4: opcodeهای ATT ‏Write request و Write command و
Read response و Information response (قالب‌های
مشخصات ATT) در پیکربندی و مولد و رمزگشا. زوج‌های
چندگانهٔ Information response سنجاق می‌ماند.
D5: موج آزمون BR/EDR با FixedPayloadLength و الگوی
بار آزمون و سفیدکنندگی خاموش (مشخصات آزمون فرستنده)
از راه مولد BR/EDR گام ۶۴۲. نشانی دسترسی بستهٔ آزمون
LE وارسی نشده و سنجاق است.
D6: حساسیت گیرنده به‌ازای مد (LE500K حداکثر ‎-75 و
LE125K حداکثر ‎-82 dBm طبق مشخصات) و بازمحاسبهٔ
FSPLDistance در bluetoothRangeConfig. نگاشت مدل
محیطی و رفتار setter سنجاق می‌ماند.
D7: برد با SignalPowerType=ReceivedSignalPower
(پیش‌فرض ‎-79 dBm و بودجه بدون LinkMargin) با
وارون‌سازی تلفات مسیر. بردار خروجی MathWorks سنجاق
می‌ماند.
D8: آرایهٔ سفارشی در bleAngleEstimate با برازش فاز
روی موقعیت‌های سه‌بعدی عنصرها (خروجی آزیموت و
ارتفاع). قرارداد علامت فاز سنجاق می‌ماند.
شانزده override و هیچ نام تازه؛ mr.py و ext_fuzz642.py
دست نخورد. صورت‌های استاندارد ۶۴۲ تا حد امکان به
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
    CAT = "Bluetooth"
    S = {}

    def override(name, fn, note, arity=None):
        help_text = ORIG_HELP.get(name, name)
        if "مثال:" in help_text:
            head, tail = help_text.split("مثال:", 1)
            help_text = (head.rstrip() + "\nگام ۶۴۵: " + note
                         + "\nمثال:" + tail)
        else:
            help_text = help_text + "\nگام ۶۴۵: " + note
        S[name] = (fn, help_text,
                   ORIG_ARITY.get(name, (-1, 1))
                   if arity is None else arity,
                   ORIG_CAT.get(name, CAT))

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def call_orig(name, it, args):
        return ORIG[name](it, list(args))

    # ---------- helpers (mirroring ext_fuzz642) ----------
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
        if len(args) % 2:
            err(name, "جفت نام-مقدار ناقص است")
        out = {}
        for i in range(0, len(args), 2):
            out[text_arg(name, args[i],
                         "نام گزینه").lower()] = args[i + 1]
        return out

    def hex_bytes(name, v, what):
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
        return StringArray([[f"{b:02X}"] for b in bs])

    def bytes_to_bits(bs):
        return np.array(
            [(b >> j) & 1 for b in bs for j in range(8)],
            dtype=int)

    def bits_to_bytes(bits):
        bits = np.asarray(bits, dtype=int).ravel()
        return [int(sum(int(bits[i + j]) << j
                        for j in range(8)))
                for i in range(0, len(bits), 8)]

    def crc_bits(bits, poly, deg, init):
        reg = init
        mask = (1 << deg) - 1
        for b in bits:
            top = (reg >> (deg - 1)) & 1
            reg = ((reg << 1) & mask) | int(b)
            if top:
                reg ^= poly
        return reg

    def le_crc24(bits, init=0x555555):
        return crc_bits(bits, 0x00065B, 24, init)

    def crc24_append(bits, init=0x555555):
        reg = le_crc24(bits, init)
        tail = np.array(
            [(reg >> (23 - j)) & 1 for j in range(24)],
            dtype=int)
        return np.concatenate([bits, tail])

    def whiten_br(bits, init7):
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

    def gfsk(bits, sps, h=0.5, pulse_len=1, bt=0.5):
        bits = np.asarray(bits, dtype=float).ravel()
        n = len(bits)
        if n == 0:
            return np.zeros((0, 1), dtype=complex)
        span = max(1, int(pulse_len))
        t = (np.arange(span * sps) + 0.5) / sps \
            - span / 2.0
        sigma = math.sqrt(math.log(2)) / (2 * math.pi * bt)
        kern = np.exp(-0.5 * (t / sigma) ** 2)
        kern = kern / (np.sum(kern) / sps)
        nrz = np.repeat(2 * bits - 1, sps)
        full = np.convolve(nrz, kern) / sps
        start = (len(kern) - 1) // 2
        freq = full[start:start + n * sps]
        if len(freq) < n * sps:
            freq = np.pad(freq, (0, n * sps - len(freq)),
                          mode="edge")
        phase = np.cumsum(freq) * (math.pi * h / sps)
        return np.exp(1j * phase).reshape(-1, 1)

    def gfsk_demod(wave, sps, nsym):
        w = np.asarray(wave, dtype=complex).ravel()
        need = nsym * sps
        if len(w) < need:
            err("gfsk", "موج کوتاه‌تر از نمادهای لازم است")
        w = w[:need]
        if sps == 1:
            step = np.angle(w * np.conj(
                np.concatenate([[1 + 0j], w[:-1]])))
            return (step > 0).astype(int)
        ext = np.concatenate([w, w[-1:]])
        inst = np.angle(ext[1:] * np.conj(ext[:-1]))
        step = inst[:need].reshape(nsym, sps).sum(axis=1)
        return (step > 0).astype(int)

    # ---------- D1: CTE SlotDuration=1 ------------------
    def iq_sample_cte(wave, sps, rate, slot, cte_us):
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
            return call_orig(name, it, a)
        o = nv_pairs(name, a[1:])
        slot = int(fnum(o, "slotduration", 2)) \
            if "slotduration" in o else 2
        df = str(ftext(o, "dfpackettype",
                       "Disabled")).lower()
        if df == "disabled" or slot != 1:
            return call_orig(name, it, a)
        mode = str(ftext(o, "mode", "LE1M")).upper()
        if mode in ("LE500K", "LE125K"):
            err(name, "CTE در مد کدشده نیست (D1)")
        sps = int(fnum(o, "samplespersymbol", 8)) \
            if "samplespersymbol" in o else 8
        cte_len = int(fnum(o, "ctelength", 16)) \
            if "ctelength" in o else 16
        # bits/address from the 642 core at slot 2,
        # IQ resampled here at slot 1
        args = list(a)
        for i in range(1, len(args) - 1, 2):
            if text_arg(name, args[i],
                        "نام گزینه").lower() \
                    == "slotduration":
                args[i + 1] = one(2)
        bits, aa, _iq2 = call_orig(name, it, args)
        wave = mat(name, a[0], "waveform", cx=True)
        rate = 2 if mode == "LE2M" else 1
        ncte = cte_len * rate
        nsym = len(wave) // sps
        cte_wave = wave[(nsym - ncte) * sps:]
        iq = iq_sample_cte(cte_wave, sps, rate, 1,
                           cte_len)
        return multi_out(it, [bits, aa, iq])

    override("bleIdealReceiver", b_ble_receiver,
             "CTE با SlotDuration=1 (D1)")

    # ---------- D2: DV packet ---------------------------
    BR_MAX = {"ID": 0, "NULL": 0, "POLL": 0, "FHS": 18,
              "DM1": 17, "DH1": 27, "HV1": 10, "HV2": 20,
              "HV3": 30, "DV": 19, "AUX1": 29, "DM3": 121,
              "DH3": 183, "EV4": 120, "EV5": 180,
              "DM5": 224, "DH5": 339, "EV3": 30}
    EDR_MAX = {"2-DH1": 54, "2-DH3": 367, "2-DH5": 679,
               "3-DH1": 83, "3-DH3": 552, "3-DH5": 1021,
               "2-EV3": 60, "2-EV5": 360, "3-EV3": 90,
               "3-EV5": 540}

    def cfg_mode_type(name, v):
        d = fields_of(name, v)
        mode = str(ftext(d, "Mode", "BR")).upper()
        ptype = str(ftext(d, "PacketType",
                          "DM1")).upper()
        return d, mode, ptype

    def access_code(lap_bits):
        # 642 deterministic LAP expansion (see D2 pin:
        # the spec BCH sync word is not reproduced)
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
        trail = np.array(
            [1 - sync[-1], sync[-1], 1 - sync[-1],
             sync[-1]])
        return np.concatenate([pre, sync, trail])

    def hamming_encode(bits):
        pad = (-len(bits)) % 10
        bits = np.concatenate(
            [bits, np.zeros(pad, dtype=int)])
        out = []
        for i in range(0, len(bits), 10):
            blk = bits[i:i + 10]
            reg = crc_bits(blk, 0b110101 & 0x1F, 5, 0)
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
            reg = crc_bits(blk[:10], 0b110101 & 0x1F, 5, 0)
            parity = np.array(
                [(reg >> (4 - j)) & 1 for j in range(5)],
                dtype=int)
            syn = parity ^ blk[10:15]
            if syn.any():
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

    def dv_symbols(plen):
        # access 72 + header 54 + voice 80 + coded data
        ndata = 8 + (plen - 10) * 8 + 16
        return 72 + 54 + 80 + 15 * math.ceil(ndata / 10)

    def dv_header(name, d, addr):
        lt = int(fnum(d, "LogicalTransportAddress", 1))
        hcb = farr(d, "HeaderControlBits",
                   np.zeros((3, 1))).ravel()
        hcb = [int(x) & 1 for x in
               list(hcb) + [0, 0, 0]][:3]
        info = np.array(
            [(lt >> j) & 1 for j in range(3)]
            + [(8 >> j) & 1 for j in range(4)] + hcb,
            dtype=int)
        hec = crc_bits(info, 0x07, 8, addr[2])
        info = np.concatenate(
            [info, [(hec >> (7 - j)) & 1
                    for j in range(8)]])
        return np.repeat(info, 3)

    def b_bt_waveform(it, a):
        name = "bluetoothWaveformGenerator"
        if len(a) != 2 or not isinstance(a[1],
                                         StructArray):
            return call_orig(name, it, a)
        d, mode, ptype = cfg_mode_type(name, a[1])
        if ptype != "DV":
            return call_orig(name, it, a)
        if mode != "BR":
            err(name, "DV فقط در BR است (D2)")
        data = bits_col(name, a[0], "dataBits")
        plen = int(fnum(d, "PayloadLength", 18))
        if not 10 <= plen <= 19:
            err(name, "PayloadLength بستهٔ DV در "
                      "[10,19] است (D2)")
        if len(data) != plen * 8:
            err(name, "طول dataBits برابر "
                      "PayloadLength*8 نیست")
        addr = hex_bytes(
            name, ftext(d, "DeviceAddress",
                        "0123456789AB"), "DeviceAddress")
        if len(addr) != 6:
            err(name, "DeviceAddress شش بایت است")
        lap = bytes_to_bits(addr[3:][::-1])
        voice, body_user = data[:80], data[80:]
        phdr = np.array(
            [0, 1, 1]
            + [(len(body_user) // 8 >> j) & 1
               for j in range(5)], dtype=int)
        body = np.concatenate([phdr, body_user])
        reg = crc_bits(body, 0x1021, 16, addr[2] << 8)
        body = np.concatenate(
            [body, [(reg >> (15 - j)) & 1
                    for j in range(16)]])
        stream = np.concatenate(
            [dv_header(name, d, addr), voice,
             hamming_encode(body)])
        if str(ftext(d, "WhitenStatus", "On")).lower() \
                == "on":
            init = farr(d, "WhitenInitialization",
                        np.zeros((7, 1))).ravel()
            stream = whiten_br(stream, init)
        bits = np.concatenate([access_code(lap), stream])
        sps = int(fnum(d, "SamplesPerSymbol", 8))
        h = float(fnum(d, "ModulationIndex", 0.32))
        return gfsk(bits, sps, h)

    override("bluetoothWaveformGenerator", b_bt_waveform,
             "بستهٔ DV (D2)")

    def b_bt_receiver(it, a):
        name = "bluetoothIdealReceiver"
        if len(a) != 2 or not isinstance(a[1],
                                         StructArray):
            return call_orig(name, it, a)
        d, mode, ptype = cfg_mode_type(name, a[1])
        if ptype != "DV":
            return call_orig(name, it, a)
        wave = mat(name, a[0], "waveform", cx=True).ravel()
        plen = int(fnum(d, "PayloadLength", 18))
        if not 10 <= plen <= 19:
            err(name, "PayloadLength بستهٔ DV در "
                      "[10,19] است (D2)")
        sps = int(fnum(d, "SamplesPerSymbol", 8))
        nsym = dv_symbols(plen)
        sym = gfsk_demod(wave, sps, nsym)
        stream = sym[72:]
        if str(ftext(d, "WhitenStatus", "On")).lower() \
                == "on":
            init = farr(d, "WhitenInitialization",
                        np.zeros((7, 1))).ravel()
            stream = whiten_br(stream, init)
        header = (stream[:54].reshape(18, 3).sum(axis=1)
                  >= 2).astype(int)
        voice = stream[54:54 + 80]
        ndata = 8 + (plen - 10) * 8 + 16
        body = hamming_decode(stream[54 + 80:], ndata)
        data = np.concatenate(
            [voice, body[8:8 + (plen - 10) * 8]])
        info = struct({
            "PacketType": "DV",
            "PayloadLength": float(plen),
            "LogicalTransportAddress": float(
                sum(int(header[j]) << j
                    for j in range(3))),
            "HeaderControlBits":
                header[7:10].astype(float).reshape(-1, 1),
            "Mode": mode,
        })
        return multi_out(it, [
            data.astype(float).reshape(-1, 1), info])

    override("bluetoothIdealReceiver", b_bt_receiver,
             "دریافت بستهٔ DV (D2)")

    def b_packet_duration(it, a):
        name = "bluetoothPacketDuration"
        if len(a) >= 2 and text_of(a[1]) is not None \
                and text_of(a[1]).strip().upper() == "DV":
            mode = text_arg(name, a[0], "mode").upper()
            if mode != "BR":
                err(name, "DV فقط در BR است (D2)")
            plen = iscal(name, a[2], "payloadLength",
                         lo=10, hi=19)
            nsym = dv_symbols(plen)
            return multi_out(it, [one(nsym * 1e-6),
                                  one(nsym)])
        return call_orig(name, it, a)

    override("bluetoothPacketDuration", b_packet_duration,
             "مدت بستهٔ DV (D2)")

    # ---------- D3: CONNECT_IND -------------------------
    LL_FIELDS = {
        "initiatoraddresstype": "InitiatorAddressType",
        "initiatoraddress": "InitiatorAddress",
        "lldata": "LLData",
        "accessaddress": "AccessAddress",
        "crcinitialization": "CRCInitialization",
        "winsize": "WinSize", "winoffset": "WinOffset",
        "interval": "Interval", "latency": "Latency",
        "timeout": "Timeout", "channelmap": "ChannelMap",
        "hop": "Hop", "sca": "SCA",
    }

    def adv_conn_defaults():
        return {
            "PDUType": "Connection indication",
            "ChannelSelection": "Algorithm1",
            "AdvertiserAddressType": "Random",
            "AdvertiserAddress": "0123456789AB",
            "InitiatorAddressType": "Random",
            "InitiatorAddress": "0123456789CD",
            "LLData": "00" * 22,
            "AccessAddress": "00000000",
            "CRCInitialization": "000000",
            "WinSize": 0.0, "WinOffset": 0.0,
            "Interval": 0.0, "Latency": 0.0,
            "Timeout": 0.0, "ChannelMap": "0000000000",
            "Hop": 0.0, "SCA": 0.0,
        }

    def b_adv_config(it, a):
        name = "bleLLAdvertisingChannelPDUConfig"
        o = nv_pairs(name, a)
        ptype = str(ftext(o, "pdutype",
                          "Advertising indication"))
        if ptype.lower() != "connection indication":
            return call_orig(name, it, a)
        d = adv_conn_defaults()
        canon = {k.lower(): k for k in d}
        canon.update(LL_FIELDS)
        for k, v in o.items():
            if k not in canon:
                err(name, f"گزینهٔ ناشناخته: {k}")
            d[canon[k]] = v
        return struct(d)

    override("bleLLAdvertisingChannelPDUConfig",
             b_adv_config,
             "Connection indication و LLData (D3)")

    def addr_air(name, v, what):
        bs = hex_bytes(name, v, what)
        if len(bs) != 6:
            err(name, f"{what} شش بایت هگز است")
        return bs[::-1]

    def ll_data_bytes(name, d):
        sub = any(
            fnum(d, k, 0) for k in
            ("WinSize", "WinOffset", "Interval",
             "Latency", "Timeout", "Hop", "SCA")) \
            or str(ftext(d, "AccessAddress",
                         "00000000")).strip("0") \
            or str(ftext(d, "CRCInitialization",
                         "000000")).strip("0") \
            or str(ftext(d, "ChannelMap",
                         "0000000000")).strip("0")
        if not sub:
            bs = hex_bytes(name, ftext(d, "LLData",
                                       "00" * 22),
                           "LLData")
            if len(bs) != 22:
                err(name, "LLData بیست‌ودو بایت هگز است")
            return bs
        aa = hex_bytes(name, ftext(d, "AccessAddress",
                                   "00000000"),
                       "AccessAddress")
        crc = hex_bytes(name, ftext(
            d, "CRCInitialization", "000000"),
            "CRCInitialization")
        chm = hex_bytes(name, ftext(d, "ChannelMap",
                                    "0000000000"),
                        "ChannelMap")
        if len(aa) != 4 or len(crc) != 3 \
                or len(chm) != 5:
            err(name, "AccessAddress چهار و "
                      "CRCInitialization سه و ChannelMap "
                      "پنج بایت هگز است (D3)")

        def le(v, n):
            v = int(v)
            return [(v >> (8 * j)) & 0xFF
                    for j in range(n)]
        hop = int(fnum(d, "Hop", 0)) & 0x1F
        sca = int(fnum(d, "SCA", 0)) & 0x07
        return (aa[::-1] + crc[::-1]
                + le(fnum(d, "WinSize", 0), 1)
                + le(fnum(d, "WinOffset", 0), 2)
                + le(fnum(d, "Interval", 0), 2)
                + le(fnum(d, "Latency", 0), 2)
                + le(fnum(d, "Timeout", 0), 2)
                + chm[::-1] + [hop | (sca << 5)])

    def b_adv_pdu(it, a):
        name = "bleLLAdvertisingChannelPDU"
        if len(a) != 1 or not isinstance(a[0],
                                         StructArray):
            return call_orig(name, it, a)
        d = fields_of(name, a[0])
        if str(ftext(d, "PDUType", "")).lower() \
                != "connection indication":
            return call_orig(name, it, a)
        init_a = addr_air(
            name, ftext(d, "InitiatorAddress",
                        "0123456789CD"),
            "InitiatorAddress")
        adv_a = addr_air(
            name, ftext(d, "AdvertiserAddress",
                        "0123456789AB"),
            "AdvertiserAddress")
        payload = init_a + adv_a + ll_data_bytes(name, d)
        chsel = 1 if str(ftext(
            d, "ChannelSelection",
            "Algorithm1")).lower() == "algorithm2" else 0
        txadd = 1 if str(ftext(
            d, "InitiatorAddressType",
            "Random")).lower() == "random" else 0
        rxadd = 1 if str(ftext(
            d, "AdvertiserAddressType",
            "Random")).lower() == "random" else 0
        header = [5 | (chsel << 5) | (txadd << 6)
                  | (rxadd << 7), len(payload)]
        bits = crc24_append(
            bytes_to_bits(header + payload), 0x555555)
        return bits.astype(float).reshape(-1, 1)

    override("bleLLAdvertisingChannelPDU", b_adv_pdu,
             "CONNECT_IND ‏288 بیت (D3)")

    def b_adv_decode(it, a):
        name = "bleLLAdvertisingChannelPDUDecode"
        if len(a) != 1:
            return call_orig(name, it, a)
        try:
            bits = bits_col(name, a[0], "pdu")
        except Exception:
            return call_orig(name, it, a)
        if len(bits) % 8 or len(bits) < 40:
            return call_orig(name, it, a)
        bs = bits_to_bytes(bits)
        if bs[0] & 0x0F != 5:
            return call_orig(name, it, a)
        reg = le_crc24(bits[:-24], 0x555555)
        tail = [(reg >> (23 - j)) & 1 for j in range(24)]
        if list(bits[-24:]) != tail:
            return multi_out(it, [one(-101), struct({})])
        if bs[1] != 34 or len(bs) != 2 + 34 + 3:
            return multi_out(it, [one(-102), struct({})])
        payload = bs[2:36]
        ll = payload[12:34]

        def addr_text(bs6):
            return "".join(f"{b:02X}" for b in bs6[::-1])

        def le(bsx):
            return float(sum(b << (8 * j)
                             for j, b in enumerate(bsx)))
        d = adv_conn_defaults()
        d["ChannelSelection"] = "Algorithm2" \
            if (bs[0] >> 5) & 1 else "Algorithm1"
        d["InitiatorAddressType"] = "Random" \
            if (bs[0] >> 6) & 1 else "Public"
        d["AdvertiserAddressType"] = "Random" \
            if (bs[0] >> 7) & 1 else "Public"
        d["InitiatorAddress"] = addr_text(payload[:6])
        d["AdvertiserAddress"] = addr_text(payload[6:12])
        d["LLData"] = "".join(f"{b:02X}" for b in ll)
        d["AccessAddress"] = "".join(
            f"{b:02X}" for b in ll[0:4][::-1])
        d["CRCInitialization"] = "".join(
            f"{b:02X}" for b in ll[4:7][::-1])
        d["WinSize"] = le(ll[7:8])
        d["WinOffset"] = le(ll[8:10])
        d["Interval"] = le(ll[10:12])
        d["Latency"] = le(ll[12:14])
        d["Timeout"] = le(ll[14:16])
        d["ChannelMap"] = "".join(
            f"{b:02X}" for b in ll[16:21][::-1])
        d["Hop"] = float(ll[21] & 0x1F)
        d["SCA"] = float((ll[21] >> 5) & 0x07)
        return multi_out(it, [one(0), struct(d)])

    override("bleLLAdvertisingChannelPDUDecode",
             b_adv_decode,
             "رمزگشایی CONNECT_IND (D3)")

    # ---------- D4: ATT opcodes -------------------------
    ATT_NEW = {"write request": 0x12,
               "write command": 0x52,
               "read response": 0x0B,
               "information response": 0x05}

    def b_att_config(it, a):
        name = "bleATTPDUConfig"
        o = nv_pairs(name, a)
        opcode = str(ftext(o, "opcode",
                           "Information request"))
        if opcode.lower() != "information response":
            return call_orig(name, it, a)
        d = {"Opcode": opcode, "Format": 1.0,
             "AttributeHandle": "0001",
             "AttributeType": "2800"}
        canon = {k.lower(): k for k in d}
        for k, v in o.items():
            if k not in canon:
                err(name, f"گزینهٔ ناشناخته: {k}")
            d[canon[k]] = v
        return struct(d)

    override("bleATTPDUConfig", b_att_config,
             "Information response (D4)")

    def u16le(name, v, what):
        bs = hex_bytes(name, v, what)
        if len(bs) != 2:
            err(name, f"{what} دو بایت هگز است")
        return [bs[1], bs[0]]

    def b_att_pdu(it, a):
        name = "bleATTPDU"
        if len(a) != 1 or not isinstance(a[0],
                                         StructArray):
            return call_orig(name, it, a)
        d = fields_of(name, a[0])
        opcode = str(ftext(d, "Opcode",
                           "Information request"))
        t = opcode.lower()
        if t not in ATT_NEW:
            return call_orig(name, it, a)
        out = [ATT_NEW[t]]
        if t in ("write request", "write command"):
            out += u16le(name, ftext(
                d, "AttributeHandle", "0001"),
                "AttributeHandle")
            out += hex_bytes(name, ftext(
                d, "AttributeValue", "00"),
                "AttributeValue")
        elif t == "read response":
            out += hex_bytes(name, ftext(
                d, "AttributeValue", "00"),
                "AttributeValue")
        else:  # information response
            fmt = int(fnum(d, "Format", 1))
            uuid = hex_bytes(name, ftext(
                d, "AttributeType", "2800"),
                "AttributeType")
            if fmt == 1 and len(uuid) != 2:
                err(name, "Format=1 UUID شانزده‌بیتی "
                          "می‌خواهد (D4)")
            if fmt == 2 and len(uuid) != 16:
                err(name, "Format=2 UUID "
                          "۱۲۸بیتی می‌خواهد (D4)")
            if fmt not in (1, 2):
                err(name, "Format یکی از 1/2 است (D4)")
            out.append(fmt)
            out += u16le(name, ftext(
                d, "AttributeHandle", "0001"),
                "AttributeHandle")
            out += uuid[::-1]
        return hex_rows(out)

    override("bleATTPDU", b_att_pdu,
             "Write/Read/Information response (D4)")

    def b_att_decode(it, a):
        name = "bleATTPDUDecode"
        if len(a) != 1:
            return call_orig(name, it, a)
        if isinstance(a[0], StringArray):
            try:
                bs = [int(r[0], 16) for r in a[0].data]
            except Exception:
                return call_orig(name, it, a)
        else:
            try:
                bs = hex_bytes(name, a[0], "attPDU")
            except Exception:
                return call_orig(name, it, a)
        inv = {v: k for k, v in ATT_NEW.items()}
        if not bs or bs[0] not in inv:
            return call_orig(name, it, a)
        t = inv[bs[0]]
        opcode = t.title()
        if t in ("write request", "write command"):
            if len(bs) < 3:
                return multi_out(it, [one(-402),
                                      struct({})])
            d = {"Opcode": opcode,
                 "AttributeHandle":
                     f"{bs[2]:02X}{bs[1]:02X}",
                 "AttributeValue": "".join(
                     f"{b:02X}" for b in bs[3:])}
        elif t == "read response":
            if len(bs) < 2:
                return multi_out(it, [one(-402),
                                      struct({})])
            d = {"Opcode": opcode,
                 "AttributeValue": "".join(
                     f"{b:02X}" for b in bs[1:])}
        else:
            if len(bs) < 6:
                return multi_out(it, [one(-402),
                                      struct({})])
            fmt = bs[1]
            pair = 4 if fmt == 1 else 18 if fmt == 2 \
                else 0
            if not pair or (len(bs) - 2) % pair:
                return multi_out(it, [one(-410),
                                      struct({})])
            uuid = bs[4:4 + pair - 2]
            d = {"Opcode": opcode, "Format": float(fmt),
                 "AttributeHandle":
                     f"{bs[3]:02X}{bs[2]:02X}",
                 "AttributeType": "".join(
                     f"{b:02X}" for b in uuid[::-1])}
        return multi_out(it, [one(0), struct(d)])

    override("bleATTPDUDecode", b_att_decode,
             "رمزگشایی opcodeهای تازهٔ ATT (D4)")

    # ---------- D5: BR/EDR test waveform ----------------
    def test_defaults():
        return {
            "Mode": "LE1M", "PacketType": "ConnectionCTE",
            "PayloadType": 0.0, "PayloadLength": 37.0,
            "SamplesPerSymbol": 8.0, "ChannelIndex": 37.0,
            "ModulationIndex": 0.5, "PulseLength": 1.0,
            "CTELength": 16.0, "CTEType": np.zeros((2, 1)),
            "FixedPayloadLength": 0.0,
        }

    def b_test_config(it, a):
        name = "bluetoothTestWaveformConfig"
        o = nv_pairs(name, a)
        mode = str(ftext(o, "mode", "LE1M")).upper()
        if mode not in ("BR", "EDR2M", "EDR3M") \
                and "fixedpayloadlength" not in o:
            return call_orig(name, it, a)
        d = test_defaults()
        if mode in ("BR", "EDR2M", "EDR3M"):
            d["Mode"] = mode
            d["PacketType"] = {"BR": "DH1",
                               "EDR2M": "2-DH1",
                               "EDR3M": "3-DH1"}[mode]
        canon = {k.lower(): k for k in d}
        for k, v in o.items():
            if k not in canon:
                err(name, f"گزینهٔ ناشناخته: {k}")
            d[canon[k]] = v
        if mode in ("BR", "EDR2M", "EDR3M") \
                and "fixedpayloadlength" not in o:
            table = BR_MAX if mode == "BR" else EDR_MAX
            ptype = str(ftext(d, "PacketType",
                              "DH1")).upper()
            if ptype in table:
                d["FixedPayloadLength"] = float(
                    table[ptype])
        return struct(d)

    override("bluetoothTestWaveformConfig", b_test_config,
             "FixedPayloadLength برای BR/EDR (D5)")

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
        if len(a) != 1 or not isinstance(a[0],
                                         StructArray):
            return call_orig(name, it, a)
        d = fields_of(name, a[0])
        mode = str(ftext(d, "Mode", "LE1M")).upper()
        if mode not in ("BR", "EDR2M", "EDR3M"):
            return call_orig(name, it, a)
        ptype = str(ftext(d, "PacketType",
                          "DH1")).upper()
        table = BR_MAX if mode == "BR" else EDR_MAX
        if ptype not in table:
            err(name, f"PacketType {ptype} برای {mode} "
                      "ساخته نشده است (D5)")
        fixed = int(fnum(d, "FixedPayloadLength", 0))
        plen = fixed if fixed > 0 else table[ptype]
        if plen > table[ptype]:
            err(name, "FixedPayloadLength از بیشینهٔ "
                      "بسته بزرگ‌تر است (D5)")
        ptype_payload = int(fnum(d, "PayloadType", 0))
        payload = test_payload(ptype_payload, plen)
        h = float(fnum(d, "ModulationIndex", 0.5))
        if h > 0.35:
            h = 0.32
        cfg = struct({
            "Mode": mode, "PacketType": ptype,
            "PayloadLength": float(plen),
            "SamplesPerSymbol": float(
                fnum(d, "SamplesPerSymbol", 8)),
            "DeviceAddress": "0123456789AB",
            "LogicalTransportAddress": 1.0,
            "HeaderControlBits": np.zeros((3, 1)),
            "ModulationIndex": h,
            # transmitter test mode: whitening off
            "WhitenStatus": "Off",
            "WhitenInitialization": np.zeros((7, 1)),
        })
        return ORIG["bluetoothWaveformGenerator"](
            it, [payload.astype(float).reshape(-1, 1),
                 cfg])

    override("bluetoothTestWaveform", b_test_waveform,
             "موج آزمون BR/EDR (D5)")

    # ---------- D6/D7: range ----------------------------
    C_LIGHT = 299792458.0
    ENV_MODELS = {
        "Outdoor": ("TwoRayGroundReflection", 4.0),
        "Home": ("LogNormalShadowing", 3.0),
        "Office": ("LogNormalShadowing", 3.5),
        "Industrial": ("NISTPAP02", 2.0),
    }
    SENS_MAX = {"LE125K": -82.0, "LE500K": -75.0}

    def fspl_db(dist, freq=2.44e9):
        lam = C_LIGHT / freq
        return 20 * math.log10(4 * math.pi * dist / lam)

    def path_loss_db(name, dist, env, ht=1.0, hr=1.0):
        if dist <= 0:
            err(name, "distance مثبت است")
        if env not in ENV_MODELS:
            err(name, "Environment ناشناخته است")
        model, gamma = ENV_MODELS[env]
        if model == "TwoRayGroundReflection":
            d_cross = 4 * math.pi * ht * hr \
                / (C_LIGHT / 2.44e9)
            if dist <= d_cross:
                return fspl_db(dist)
            return 40 * math.log10(dist) \
                - 10 * math.log10(ht ** 2 * hr ** 2)
        if model == "LogNormalShadowing":
            return fspl_db(1.0) \
                + 10 * gamma * math.log10(dist)
        pl0 = fspl_db(1.0)
        if dist <= 10.0:
            return pl0 + 20 * math.log10(dist)
        return pl0 + 20 * math.log10(10.0) \
            + 35 * math.log10(dist / 10.0)

    def range_budget(d):
        base = fnum(d, "TransmitterPower", 0) \
            + fnum(d, "TransmitterAntennaGain", 0) \
            + fnum(d, "ReceiverAntennaGain", 0) \
            - fnum(d, "TransmitterCableLoss", 1.25) \
            - fnum(d, "ReceiverCableLoss", 1.25)
        if str(ftext(d, "SignalPowerType",
                     "ReceiverSensitivity")).lower() \
                == "receivedsignalpower":
            return base - fnum(d, "ReceivedSignalPower",
                               -79)
        return base - fnum(d, "ReceiverSensitivity", -73) \
            - fnum(d, "LinkMargin", 15)

    def b_range_config(it, a):
        name = "bluetoothRangeConfig"
        o = nv_pairs(name, a)
        cfg = call_orig(name, it, a)
        d = dict(fields_of(name, cfg))
        mode = str(ftext(d, "Mode", "LE1M")).upper()
        sens_max = SENS_MAX.get(mode, -70.0)
        if "receiversensitivity" in o:
            sens = fnum(d, "ReceiverSensitivity", -73)
            if sens > sens_max or sens < -110:
                err(name, f"ReceiverSensitivity برای "
                          f"{mode} در [-110,{sens_max:g}] "
                          "است (D6)")
        elif fnum(d, "ReceiverSensitivity", -73) \
                > sens_max:
            d["ReceiverSensitivity"] = sens_max
        if str(ftext(d, "SignalPowerType",
                     "")).lower() \
                == "receivedsignalpower" \
                and "receivedsignalpower" not in o:
            d["ReceivedSignalPower"] = -79.0
        budget = range_budget(d)
        lam = C_LIGHT / 2.44e9
        d["FSPLDistance"] = float(
            lam / (4 * math.pi) * 10 ** (budget / 20))
        return struct(d)

    override("bluetoothRangeConfig", b_range_config,
             "حساسیت به‌ازای مد و پیش‌فرض "
             "ReceivedSignalPower ‏-79 (D6/D7)")

    def b_range(it, a):
        name = "bluetoothRange"
        if len(a) != 1 or not isinstance(a[0],
                                         StructArray):
            return call_orig(name, it, a)
        d = fields_of(name, a[0])
        if str(ftext(d, "SignalPowerType",
                     "ReceiverSensitivity")).lower() \
                != "receivedsignalpower":
            return call_orig(name, it, a)
        env = str(ftext(d, "Environment", "Outdoor"))
        env = env[:1].upper() + env[1:].lower()
        ht = fnum(d, "TransmitterAntennaHeight", 1)
        hr = fnum(d, "ReceiverAntennaHeight", 1)
        budget = range_budget(d)
        lo, hi = 1e-3, 1e6
        for _ in range(200):
            mid = math.sqrt(lo * hi)
            if path_loss_db(name, mid, env, ht, hr) \
                    < budget:
                lo = mid
            else:
                hi = mid
        return one(math.sqrt(lo * hi))

    override("bluetoothRange", b_range,
             "برد ReceivedSignalPower (D7)")

    # ---------- D8: custom array angle ------------------
    def b_angle_config(it, a):
        name = "bleAngleEstimateConfig"
        o = nv_pairs(name, a)
        if "elementposition" not in o:
            return call_orig(name, it, a)
        d = {
            "ArraySize": 2.0, "ElementSpacing": 0.5,
            "EnableCustomArray": 0.0, "SlotDuration": 2.0,
            "SwitchingPattern": np.array([[1.0, 2.0]]),
            "ElementPosition": np.zeros((3, 2)),
        }
        canon = {k.lower(): k for k in d}
        for k, v in o.items():
            if k not in canon:
                err(name, f"گزینهٔ ناشناخته: {k}")
            d[canon[k]] = v
        return struct(d)

    override("bleAngleEstimateConfig", b_angle_config,
             "ElementPosition آرایهٔ سفارشی (D8)")

    def b_angle_estimate(it, a):
        name = "bleAngleEstimate"
        if len(a) != 2 or not isinstance(a[1],
                                         StructArray):
            return call_orig(name, it, a)
        d = fields_of(name, a[1], "cfgAngle")
        if not fnum(d, "EnableCustomArray", 0):
            return call_orig(name, it, a)
        iq = mat(name, a[0], "IQsamples", cx=True).ravel()
        if len(iq) < 9:
            err(name, "IQsamples دست‌کم ۹ نمونه است")
        pos_all = farr(d, "ElementPosition")
        if pos_all is None or pos_all.ndim != 2 \
                or pos_all.shape[0] != 3:
            err(name, "ElementPosition ماتریس 3xN است "
                      "(D8)")
        slot = fnum(d, "SlotDuration", 2)
        pattern = farr(d, "SwitchingPattern",
                       np.array([[1.0, 2.0]])).ravel()
        ref = iq[:8]
        steps = np.angle(ref[1:] * np.conj(ref[:-1]))
        slope = np.angle(np.mean(np.exp(1j * steps)))
        ants = iq[8:]
        phases = []
        poss = []
        for k, s in enumerate(ants):
            t_us = 8 + k * 2 * slot + slot
            phases.append(np.angle(s) - slope * t_us)
            idx = int(pattern[k % len(pattern)]) - 1
            if not 0 <= idx < pos_all.shape[1]:
                err(name, "SwitchingPattern بیرون "
                          "ElementPosition است (D8)")
            poss.append(pos_all[:, idx])
        phases = np.array(phases)
        poss = np.array(poss)  # K x 3, wavelengths
        # phase = c - 2*pi*pos.u ; grid + refine on
        # (azimuth, elevation), intercept by magnitude
        def score(az_deg, el_deg):
            az = math.radians(az_deg)
            el = math.radians(el_deg)
            u = np.array([math.cos(el) * math.cos(az),
                          math.cos(el) * math.sin(az),
                          math.sin(el)])
            return abs(np.sum(np.exp(
                1j * (phases + 2 * math.pi
                      * (poss @ u)))))
        best = (-1.0, 0.0, 0.0)
        az = -180.0
        while az < 180.0:
            el = -90.0
            while el <= 90.0:
                sc = score(az, el)
                if sc > best[0]:
                    best = (sc, az, el)
                el += 2.0
            az += 2.0
        step = 2.0
        while step > 1e-7:
            improved = False
            for daz in (-step, 0.0, step):
                for del_ in (-step, 0.0, step):
                    az = best[1] + daz
                    el = max(-90.0, min(90.0,
                                        best[2] + del_))
                    sc = score(az, el)
                    if sc > best[0] + 1e-12:
                        best = (sc, az, el)
                        improved = True
            if not improved:
                step /= 2.0
        az = (best[1] + 180.0) % 360.0 - 180.0
        return np.array([[az, best[2]]], dtype=float)

    override("bleAngleEstimate", b_angle_estimate,
             "آرایهٔ سفارشی ElementPosition (D8)")

    return S
