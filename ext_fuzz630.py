"""گام ۶۳۰ — هستهٔ محاسباتی 5G Toolbox (لاین ۲).

۲۴ نام مستند و غایب در آغاز لاین (builtin=5008):
nrCarrierConfig و nrPDSCHConfig و nrPUSCHConfig و
nrSymbolModulate و nrSymbolDemodulate و nrCRCEncode و
nrCRCDecode و nrLayerMap و nrLayerDemap و nrPRBS و
nrResourceGrid و nrOFDMModulate و nrOFDMDemodulate و
nrOFDMInfo و nrPDSCHIndices و nrPDSCHDMRSIndices و
nrPUSCHIndices و nrPUSCHDMRSIndices و nrChannelEstimate و
nrTimingEstimate و nrEqualizeMMSE و nrTBS و nrDLSCHInfo و
nrULSCHInfo. قراردادها از صفحه‌های رسمی MathWorks و
TS 38.211/38.212/38.214؛ انحراف‌ها D1 تا D8 در
fuzz630-fa.md. ثبت با glob خودکار ext_*.py؛ mr.py دست
نخورد و هیچ نام موجودی override نمی‌شود. nrNoiseEstimate
نام مستندی نیست و ساخته نشد.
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
    cat = "5G NR"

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

    # ---------- config structs ----------
    def type_of(v):
        if isinstance(v, StructArray) and v.shape == (1, 1):
            return v.data[0][0].get("Type")
        return None

    def fields(name, v, *types):
        if type_of(v) not in types:
            err(name, "شیء " + " یا ".join(types) + " لازم است")
        return v.data[0][0]

    def fnum(d, key, default=None):
        v = d.get(key, default)
        if v is None or is_empty(v):
            return default
        if isinstance(v, (int, float)):
            return float(v)
        a = np.asarray(as_array(v), dtype=float)
        return float(a.ravel()[0]) if a.size else default

    def fvec(d, key, default=None):
        v = d.get(key, default)
        if v is None or is_empty(v):
            return default
        return np.asarray(as_array(v), dtype=float).ravel()

    def ftext(d, key, default=None):
        v = d.get(key, default)
        if v is None:
            return default
        t = text_of(v)
        return t.strip() if t is not None else v

    def apply_nv(name, d, args, allowed):
        opts = nv(name, args, allowed)
        for k, v in opts.items():
            d[k] = v
        return d

    SCS_LIST = (15, 30, 60, 120, 240, 480, 960)

    def carrier_params(name, v):
        d = fields(name, v, "nrCarrierConfig")
        scs = fnum(d, "SubcarrierSpacing", 15)
        if scs not in SCS_LIST:
            err(name, "SubcarrierSpacing یکی از 15..960 است")
        cp = str(ftext(d, "CyclicPrefix", "normal")).lower()
        if cp not in ("normal", "extended"):
            err(name, "CyclicPrefix یکی از normal/extended است")
        mu = int(round(math.log2(scs / 15)))
        return {
            "NCellID": int(fnum(d, "NCellID", 0)),
            "SubcarrierSpacing": int(scs),
            "CyclicPrefix": cp,
            "NSizeGrid": int(fnum(d, "NSizeGrid", 52)),
            "NStartGrid": int(fnum(d, "NStartGrid", 0)),
            "NSlot": int(fnum(d, "NSlot", 0)),
            "NFrame": int(fnum(d, "NFrame", 0)),
            "mu": mu,
            "SymbolsPerSlot": 12 if cp == "extended" else 14,
            "SlotsPerSubframe": 2 ** mu,
            "SlotsPerFrame": 10 * 2 ** mu,
        }

    def b_carrier_config(it, a):
        name = "nrCarrierConfig"
        d = {
            "Type": "nrCarrierConfig",
            "NCellID": one(0),
            "SubcarrierSpacing": one(15),
            "CyclicPrefix": "normal",
            "NSizeGrid": one(52),
            "NStartGrid": one(0),
            "NSlot": one(0),
            "NFrame": one(0),
            "IntracellGuardBands": np.zeros((0, 0)),
            "SymbolsPerSlot": one(14),
            "SlotsPerSubframe": one(1),
            "SlotsPerFrame": one(10),
        }
        apply_nv(name, d, a, [k for k in d if k != "Type"])
        p = carrier_params(name, struct(d))
        if not 0 <= p["NCellID"] <= 1007:
            err(name, "NCellID در [0,1007] است")
        if not 1 <= p["NSizeGrid"] <= 275:
            err(name, "NSizeGrid در [1,275] است")
        d["SymbolsPerSlot"] = one(p["SymbolsPerSlot"])
        d["SlotsPerSubframe"] = one(p["SlotsPerSubframe"])
        d["SlotsPerFrame"] = one(p["SlotsPerFrame"])
        return struct(d)

    def dmrs_struct(kind):
        d = {
            "Type": kind,
            "DMRSConfigurationType": one(1),
            "DMRSTypeAPosition": one(2),
            "DMRSAdditionalPosition": one(0),
            "DMRSLength": one(1),
            "CustomSymbolSet": np.zeros((0, 0)),
            "DMRSPortSet": np.zeros((0, 0)),
            "NIDNSCID": np.zeros((0, 0)),
            "NSCID": one(0),
            "NumCDMGroupsWithoutData": one(
                2 if kind == "nrPDSCHDMRSConfig" else 1),
            "CDMGroups": np.zeros((1, 2)),
            "DeltaShifts": np.zeros((1, 2)),
        }
        if kind == "nrPDSCHDMRSConfig":
            d["DMRSReferencePoint"] = "CRB0"
            d["DMRSDownlinkR16"] = one(0)
        else:
            d["GroupHopping"] = one(0)
            d["SequenceHopping"] = one(1)
            d["NRSID"] = np.zeros((0, 0))
        return struct(d)

    def shared_config(name, kind, a):
        d = {
            "Type": kind,
            "NSizeBWP": np.zeros((0, 0)),
            "NStartBWP": np.zeros((0, 0)),
            "Modulation": "QPSK",
            "NumLayers": one(1),
            "MappingType": "A",
            "SymbolAllocation": np.array([[0.0, 14.0]]),
            "PRBSet": np.arange(52, dtype=float).reshape(1, -1),
            "NID": np.zeros((0, 0)),
            "RNTI": one(1),
            "DMRS": dmrs_struct(
                "nrPDSCHDMRSConfig" if kind == "nrPDSCHConfig"
                else "nrPUSCHDMRSConfig"),
            "EnablePTRS": one(0),
            "NumCodewords": one(1),
        }
        if kind == "nrPDSCHConfig":
            d["ReservedRE"] = np.zeros((0, 0))
            d["PRBSetType"] = "VRB"
            d["VRBToPRBInterleaving"] = one(0)
            d["VRBBundleSize"] = one(2)
        else:
            d["TransformPrecoding"] = one(0)
            d["TransmissionScheme"] = "nonCodebook"
            d["NumAntennaPorts"] = one(1)
            d["TPMI"] = one(0)
            d["FrequencyHopping"] = "interSlot"
            d["SecondHopStartPRB"] = one(1)
        apply_nv(name, d, a, [k for k in d if k != "Type"])
        nl = int(fnum(d, "NumLayers", 1))
        if not 1 <= nl <= 8:
            err(name, "NumLayers در [1,8] است")
        d["NumCodewords"] = one(1 if nl <= 4 else 2)
        return struct(d)

    def b_pdsch_config(it, a):
        return shared_config("nrPDSCHConfig", "nrPDSCHConfig", a)

    def b_pusch_config(it, a):
        return shared_config("nrPUSCHConfig", "nrPUSCHConfig", a)

    # ---------- modulation (TS 38.211 5.1) ----------
    MOD_BITS = {"pi/2-bpsk": 1, "bpsk": 1, "qpsk": 2,
                "16qam": 4, "64qam": 6, "256qam": 8,
                "1024qam": 10}

    def mod_of(name, v):
        t = text_arg(name, v, "mod").lower().replace(" ", "")
        if t not in MOD_BITS:
            err(name, f"مدولاسیون ناشناخته: {t}")
        return t

    def axis_levels(k):
        # bits (b0,b2,...) -> unnormalized level, TS 38.211 5.1
        pts = {}
        for code in range(2 ** k):
            bits = [(code >> (k - 1 - j)) & 1 for j in range(k)]
            val = 1 - 2 * bits[-1]
            for j in range(k - 2, -1, -1):
                val = (1 - 2 * bits[j]) * (2 ** (k - 1 - j) - val)
            pts[code] = val
        return pts

    def constellation(mod):
        qm = MOD_BITS[mod]
        if mod in ("bpsk", "pi/2-bpsk"):
            return np.array([(1 + 1j) / math.sqrt(2),
                             (-1 - 1j) / math.sqrt(2)])
        k = qm // 2
        lev = axis_levels(k)
        norm = math.sqrt(2 * (2 ** qm - 1) / 3)
        pts = np.empty(2 ** qm, dtype=complex)
        for code in range(2 ** qm):
            bits = [(code >> (qm - 1 - j)) & 1
                    for j in range(qm)]
            ci = sum(bits[2 * j] << (k - 1 - j)
                     for j in range(k))
            cq = sum(bits[2 * j + 1] << (k - 1 - j)
                     for j in range(k))
            pts[code] = (lev[ci] + 1j * lev[cq]) / norm
        return pts

    def b_symbol_modulate(it, a):
        name = "nrSymbolModulate"
        if not 2 <= len(a) <= 4:
            err(name, "out = nrSymbolModulate(in,mod)")
        opts = nv(name, a[2:], ["OutputDataType"]) \
            if len(a) > 2 else {}
        if "OutputDataType" in opts:
            dt = text_arg(name, opts["OutputDataType"],
                          "OutputDataType").lower()
            if dt not in ("double", "single"):
                err(name, "OutputDataType یکی از double/single")
            # 'single' accepted, values stay double (D7)
        mod = mod_of(name, a[1])
        qm = MOD_BITS[mod]
        bits = mat(name, a[0], "in")
        if bits.shape[1] != 1 or np.any((bits != 0)
                                        & (bits != 1)):
            err(name, "in بردار ستونی دودویی است")
        b = bits.ravel().astype(int)
        if len(b) % qm:
            err(name, "طول in مضرب بیت بر نماد است")
        pts = constellation(mod)
        codes = b.reshape(-1, qm).dot(
            2 ** np.arange(qm - 1, -1, -1))
        sym = pts[codes]
        if mod == "pi/2-bpsk":
            rot = np.exp(1j * math.pi / 2
                         * (np.arange(len(sym)) % 2))
            sym = sym * rot
        return sym.reshape(-1, 1)

    def b_symbol_demodulate(it, a):
        name = "nrSymbolDemodulate"
        if not 2 <= len(a) <= 5:
            err(name, "out = nrSymbolDemodulate(in,mod,nVar)")
        mod = mod_of(name, a[1])
        qm = MOD_BITS[mod]
        rest = list(a[2:])
        nvar = 1e-10
        if rest and text_of(rest[0]) is None:
            nvar = scalar(name, rest.pop(0), "nVar")
            if nvar < 0:
                err(name, "nVar نامنفی است")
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
        if mod == "pi/2-bpsk":
            rot = np.exp(-1j * math.pi / 2
                         * (np.arange(len(y)) % 2))
            y = y * rot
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

    # ---------- CRC (TS 38.212 5.1) ----------
    CRC_POLY = {
        "6": [1, 1, 0, 0, 0, 0, 1],
        "11": [1, 1, 1, 0, 0, 0, 1, 0, 0, 0, 0, 1],
        "16": [1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1],
        "24a": [1, 1, 0, 0, 0, 0, 1, 1, 0, 0, 1, 0, 0, 1, 1,
                0, 0, 1, 1, 1, 1, 1, 0, 1, 1],
        "24b": [1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
                0, 0, 0, 0, 1, 1, 0, 0, 0, 1, 1],
        "24c": [1, 1, 0, 1, 1, 0, 0, 1, 0, 1, 0, 1, 1, 0, 0,
                0, 1, 0, 0, 0, 1, 0, 1, 1, 1],
    }

    def crc_parity(bits, poly):
        # bits: (n, cols) 0/1; returns (L, cols)
        L = len(poly) - 1
        reg = np.zeros((L, bits.shape[1]), dtype=int)
        taps = np.array(poly[1:], dtype=int).reshape(-1, 1)
        for row in bits:
            fb = reg[0] ^ row.astype(int)
            reg = np.vstack([reg[1:], np.zeros(
                (1, bits.shape[1]), dtype=int)])
            reg = reg ^ (taps * fb[None, :])
        return reg

    def crc_args(name, a, with_mask=True):
        if not 2 <= len(a) <= 3:
            err(name, f"[blk,err] = {name}(blk,poly,mask)")
        poly_name = text_arg(name, a[1], "poly").lower()
        if poly_name not in CRC_POLY:
            err(name, "poly یکی از 6/11/16/24A/24B/24C است")
        mask = iscal(name, a[2], "mask", lo=0) \
            if len(a) == 3 else 0
        data = mat(name, a[0], "blk")
        if np.any((data != 0) & (data != 1)):
            err(name, "blk دودویی است")
        return data.astype(int), CRC_POLY[poly_name], mask

    def mask_bits(mask, L):
        return np.array([(mask >> (L - 1 - i)) & 1
                         for i in range(L)]).reshape(-1, 1)

    def b_crc_encode(it, a):
        name = "nrCRCEncode"
        data, poly, mask = crc_args(name, a)
        L = len(poly) - 1
        par = crc_parity(data, poly) ^ mask_bits(mask, L)
        return np.vstack([data, par]).astype(float)

    def b_crc_decode(it, a):
        name = "nrCRCDecode"
        data, poly, mask = crc_args(name, a)
        L = len(poly) - 1
        if data.shape[0] <= L:
            err(name, "blk از طول CRC بلندتر است")
        blk, got = data[:-L], data[-L:]
        diff = got ^ crc_parity(blk, poly)
        errs = []
        for c in range(data.shape[1]):
            val = 0
            for bit in diff[:, c]:
                val = (val << 1) | int(bit)
            errs.append(val ^ mask)
        errv = np.array(errs, dtype=float).reshape(1, -1) \
            if len(errs) > 1 else one(errs[0])
        return multi_out(it, [blk.astype(float), errv])

    # ---------- PRBS (TS 38.211 5.2.1) ----------
    def prbs_seq(cinit, start, count):
        x1 = [0] * (1600 + start + count + 31)
        x2 = [0] * (1600 + start + count + 31)
        x1[0] = 1
        for i in range(31):
            x2[i] = (cinit >> i) & 1
        for n in range(1600 + start + count):
            x1[n + 31] = x1[n + 3] ^ x1[n]
            x2[n + 31] = x2[n + 3] ^ x2[n + 2] ^ x2[n + 1] \
                ^ x2[n]
        return np.array([x1[1600 + start + i]
                         ^ x2[1600 + start + i]
                         for i in range(count)], dtype=float)

    def b_prbs(it, a):
        name = "nrPRBS"
        if not 2 <= len(a) <= 4:
            err(name, "[seq,cinit] = nrPRBS(cinit,n)")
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
        opts = nv(name, a[2:], ["MappingType"]) \
            if len(a) > 2 else {}
        mapping = "binary"
        if "MappingType" in opts:
            mapping = text_arg(name, opts["MappingType"],
                               "MappingType").lower()
            if mapping not in ("binary", "signed"):
                err(name, "MappingType یکی از binary/signed")
        seq = prbs_seq(cinit, start, count)
        if mapping == "signed":
            seq = 1 - 2 * seq
        return multi_out(it, [seq.reshape(-1, 1), one(cinit)])

    # ---------- layer mapping (TS 38.211 7.3.1.3) ----------
    LAYERS_PER_CW = {1: [1], 2: [2], 3: [3], 4: [4],
                     5: [2, 3], 6: [3, 3], 7: [3, 4],
                     8: [4, 4]}

    def codewords_of(name, v):
        if isinstance(v, CellArray):
            cws = []
            for row in v.data:
                for cell in row:
                    cws.append(mat(name, cell, "codeword",
                                   cx=True).ravel())
            return cws
        return [mat(name, v, "in", cx=True).ravel()]

    def b_layer_map(it, a):
        name = "nrLayerMap"
        if len(a) != 2:
            err(name, "out = nrLayerMap(in,nLayers)")
        nl = iscal(name, a[1], "nLayers", lo=1, hi=8)
        per = LAYERS_PER_CW[nl]
        cws = codewords_of(name, a[0])
        if len(cws) != len(per):
            err(name, f"برای {nl} لایه {len(per)} کدواژه لازم است")
        cols = []
        for cw, lc in zip(cws, per):
            if len(cw) % lc:
                err(name, "طول کدواژه مضرب لایه‌های آن است")
            m = len(cw) // lc
            for j in range(lc):
                cols.append(cw[j::lc])
        if len({len(c) for c in cols}) != 1:
            err(name, "لایه‌ها هم‌طول نیستند")
        return np.column_stack(cols)

    def b_layer_demap(it, a):
        name = "nrLayerDemap"
        if len(a) != 1:
            err(name, "out = nrLayerDemap(in)")
        x = mat(name, a[0], "in", cx=True)
        nl = x.shape[1]
        if nl not in LAYERS_PER_CW:
            err(name, "شمار لایه‌ها در [1,8] است")
        per = LAYERS_PER_CW[nl]
        cws = []
        col = 0
        for lc in per:
            block = x[:, col:col + lc]
            cw = np.empty(block.size, dtype=complex)
            for j in range(lc):
                cw[j::lc] = block[:, j]
            cws.append(cw.reshape(-1, 1))
            col += lc
        return CellArray([[c] for c in cws]) \
            if len(cws) > 1 else CellArray([[cws[0]]])

    # ---------- OFDM ----------
    def ofdm_info(nrb, scs, cp, nfft=None, sample_rate=None):
        mu = int(round(math.log2(scs / 15)))
        if nfft is None:
            nfft = 128
            while 12 * nrb / nfft > 0.85:
                nfft *= 2
        if sample_rate is None:
            sample_rate = nfft * scs * 1000
        sps = 12 if cp == "extended" else 14
        slots_sf = 2 ** mu
        nsym = sps * slots_sf
        if cp == "extended":
            cps = [nfft // 4] * nsym
        else:
            base = nfft * 144 // 2048
            extra = nfft * 16 // 2048
            cps = [base + (extra if (l == 0
                                     or l == 7 * 2 ** mu)
                           else 0) for l in range(nsym)]
        return {
            "Nfft": int(nfft),
            "SampleRate": float(sample_rate),
            "CyclicPrefixLengths": cps,
            "SymbolLengths": [c + nfft for c in cps],
            "Windowing": 0,  # documented default not
            # reproduced (D4)
            "SymbolPhases": [0.0] * nsym,
            "SymbolsPerSlot": sps,
            "SlotsPerSubframe": slots_sf,
            "SlotsPerFrame": 10 * slots_sf,
            "mu": mu,
        }

    def info_struct(info):
        return struct({
            "Nfft": one(info["Nfft"]),
            "SampleRate": one(info["SampleRate"]),
            "CyclicPrefixLengths": np.array(
                [info["CyclicPrefixLengths"]], dtype=float),
            "SymbolLengths": np.array(
                [info["SymbolLengths"]], dtype=float),
            "Windowing": one(info["Windowing"]),
            "SymbolPhases": np.array(
                [info["SymbolPhases"]], dtype=float),
            "SymbolsPerSlot": one(info["SymbolsPerSlot"]),
            "SlotsPerSubframe": one(info["SlotsPerSubframe"]),
            "SlotsPerFrame": one(info["SlotsPerFrame"]),
        })

    def ofdm_parse(name, a, grid_first):
        """Return (nrb, scs, cp, nslot, rest_args)."""
        if type_of(a[0]) == "nrCarrierConfig":
            p = carrier_params(name, a[0])
            return (p["NSizeGrid"], p["SubcarrierSpacing"],
                    p["CyclicPrefix"], p["NSlot"], list(a[1:]))
        if grid_first:
            # (grid, scs, initialNSlot, ...)
            grid = arr(name, a[0], "grid", cx=True)
            nrb = grid.shape[0] // 12
            scs = iscal(name, a[1], "scs")
            nslot = iscal(name, a[2], "initialNSlot", lo=0) \
                if len(a) > 2 and text_of(a[2]) is None else 0
            rest = list(a[3:]) if len(a) > 2 \
                and text_of(a[2]) is None else list(a[2:])
            return nrb, scs, None, nslot, rest
        nrb = iscal(name, a[0], "nrb", lo=1, hi=275)
        scs = iscal(name, a[1], "scs")
        return nrb, scs, None, 0, list(a[2:])

    def ofdm_opts(name, rest, cp):
        opts = nv(name, rest, ["CyclicPrefix", "Nfft",
                               "SampleRate", "Windowing",
                               "CarrierFrequency"]) if rest \
            else {}
        if "CyclicPrefix" in opts:
            if cp is not None:
                err(name, "CyclicPrefix با carrier نمی‌آید")
            cp = text_arg(name, opts["CyclicPrefix"],
                          "CyclicPrefix").lower()
        if cp is None:
            cp = "normal"
        if cp not in ("normal", "extended"):
            err(name, "CyclicPrefix یکی از normal/extended")
        nfft = None
        if "Nfft" in opts and not is_empty(opts["Nfft"]):
            nfft = iscal(name, opts["Nfft"], "Nfft", lo=128)
        sr = None
        if "SampleRate" in opts \
                and not is_empty(opts["SampleRate"]):
            sr = scalar(name, opts["SampleRate"], "SampleRate")
            if sr <= 0:
                err(name, "SampleRate مثبت است")
        if "Windowing" in opts \
                and not is_empty(opts["Windowing"]):
            w = iscal(name, opts["Windowing"], "Windowing",
                      lo=0)
            if w:
                err(name, "Windowing ناصفر ساخته نشده است (D4)")
        if "CarrierFrequency" in opts:
            cf = scalar(name, opts["CarrierFrequency"],
                        "CarrierFrequency")
            if cf != 0:
                err(name, "CarrierFrequency ناصفر ساخته نشده "
                          "است (D6)")
        return cp, nfft, sr

    def b_ofdm_info(it, a):
        name = "nrOFDMInfo"
        if not a:
            err(name, "info = nrOFDMInfo(carrier)")
        nrb, scs, cp, _ns, rest = ofdm_parse(name, a, False)
        if scs not in SCS_LIST:
            err(name, "scs یکی از 15..960 است")
        cp, nfft, sr = ofdm_opts(name, rest, cp)
        if sr is not None and nfft is None:
            # documented gcd-maximising choice; approximated
            # by the nominal rate ratio (D4)
            nfft = int(round(sr / (scs * 1000)))
        return info_struct(ofdm_info(nrb, scs, cp, nfft, sr))

    def b_resource_grid(it, a):
        name = "nrResourceGrid"
        if not 1 <= len(a) <= 4:
            err(name, "grid = nrResourceGrid(carrier,p)")
        p = carrier_params(name, a[0])
        rest = list(a[1:])
        nant = 1
        if rest and text_of(rest[0]) is None:
            nant = iscal(name, rest.pop(0), "p", lo=1)
        if rest:
            nv(name, rest, ["OutputDataType"])
        k = 12 * p["NSizeGrid"]
        grid = np.zeros((k, p["SymbolsPerSlot"], nant),
                        dtype=complex)
        return grid[:, :, 0] if nant == 1 else grid

    def cp_lengths_for(info, nslot, nsym):
        cps = info["CyclicPrefixLengths"]
        per_subframe = len(cps)
        start = (nslot % info["SlotsPerSubframe"]) \
            * info["SymbolsPerSlot"]
        return [cps[(start + i) % per_subframe]
                for i in range(nsym)]

    def b_ofdm_modulate(it, a):
        name = "nrOFDMModulate"
        if len(a) < 2:
            err(name, "[waveform,info] = "
                      "nrOFDMModulate(carrier,grid)")
        if type_of(a[0]) == "nrCarrierConfig":
            nrb, scs, cp, nslot, rest = ofdm_parse(name, a,
                                                   False)
            grid = arr(name, rest.pop(0), "grid", cx=True)
        else:
            nrb, scs, cp, nslot, rest = ofdm_parse(name, a,
                                                   True)
            grid = arr(name, a[0], "grid", cx=True)
        cp, nfft, sr = ofdm_opts(name, rest, cp)
        if sr is not None and nfft is None:
            nfft = int(round(sr / (scs * 1000)))
        info = ofdm_info(nrb, scs, cp, nfft, sr)
        if sr is not None and abs(
                sr - info["Nfft"] * scs * 1000) > 1:
            err(name, "SampleRate بازنمونه‌برداری ساخته نشده "
                      "است (D4)")
        if grid.ndim == 2:
            grid = grid[:, :, None]
        K, L, P = grid.shape
        if K != 12 * nrb:
            err(name, "سطرهای grid برابر 12*NSizeGrid است")
        nfft = info["Nfft"]
        if K > nfft:
            err(name, "Nfft از شمار زیرحامل‌ها کوچک‌تر است")
        cps = cp_lengths_for(info, nslot, L)
        out = []
        for p in range(P):
            pieces = []
            for l in range(L):
                X = np.zeros(nfft, dtype=complex)
                half = K // 2
                X[nfft - half:] = grid[:half, l, p]
                X[:K - half] = grid[half:, l, p]
                # unitary scaling; absolute level unverified
                # against MathWorks (fuzz630-fa.md)
                x = np.fft.ifft(X) * math.sqrt(nfft)
                pieces.append(np.concatenate(
                    [x[-cps[l]:] if cps[l] else x[:0], x]))
            out.append(np.concatenate(pieces))
        wave = np.column_stack(out)
        return multi_out(it, [wave, info_struct(info)])

    def b_ofdm_demodulate(it, a):
        name = "nrOFDMDemodulate"
        if len(a) < 2:
            err(name, "grid = nrOFDMDemodulate(carrier,"
                      "waveform)")
        if type_of(a[0]) == "nrCarrierConfig":
            nrb, scs, cp, nslot, rest = ofdm_parse(name, a,
                                                   False)
            wave = mat(name, rest.pop(0), "waveform", cx=True)
        else:
            wave = mat(name, a[0], "waveform", cx=True)
            nrb = iscal(name, a[1], "nrb", lo=1, hi=275)
            scs = iscal(name, a[2], "scs")
            nslot = iscal(name, a[3], "initialNSlot", lo=0) \
                if len(a) > 3 and text_of(a[3]) is None else 0
            rest = list(a[4:]) if len(a) > 3 \
                and text_of(a[3]) is None else list(a[3:])
            cp = None
        opts_rest = [r for r in rest]
        # CyclicPrefixFraction accepted (documented); the
        # FFT window start shifts within the CP
        frac = 0.0
        if opts_rest:
            keys = [text_of(opts_rest[i])
                    for i in range(0, len(opts_rest) - 1, 2)]
            if any(k and k.lower() == "cyclicprefixfraction"
                   for k in keys):
                pairs = []
                for i in range(0, len(opts_rest), 2):
                    if text_of(opts_rest[i]) and text_of(
                            opts_rest[i]).lower() == \
                            "cyclicprefixfraction":
                        frac = scalar(name, opts_rest[i + 1],
                                      "CyclicPrefixFraction")
                    else:
                        pairs += opts_rest[i:i + 2]
                opts_rest = pairs
        cp, nfft, sr = ofdm_opts(name, opts_rest, cp)
        if sr is not None and nfft is None:
            nfft = int(round(sr / (scs * 1000)))
        info = ofdm_info(nrb, scs, cp, nfft, sr)
        if sr is not None and abs(
                sr - info["Nfft"] * scs * 1000) > 1:
            err(name, "SampleRate بازنمونه‌برداری ساخته نشده "
                      "است (D4)")
        nfft = info["Nfft"]
        K = 12 * nrb
        # number of whole symbols in the waveform
        cps_all = cp_lengths_for(info, nslot, 100000)
        pos, L = 0, 0
        while pos + cps_all[L] + nfft <= wave.shape[0]:
            pos += cps_all[L] + nfft
            L += 1
        if L == 0:
            err(name, "waveform از یک نماد کوتاه‌تر است")
        cps = cps_all[:L]
        P = wave.shape[1]
        grid = np.zeros((K, L, P), dtype=complex)
        pos = 0
        for l in range(L):
            shift = int(round(frac * cps[l]))
            start = pos + cps[l] - shift
            seg = wave[start:start + nfft]
            if len(seg) < nfft:
                seg = np.vstack([seg, np.zeros(
                    (nfft - len(seg), P), dtype=complex)])
            X = np.fft.fft(seg, axis=0) / math.sqrt(nfft)
            half = K // 2
            grid[:half, l, :] = X[nfft - half:]
            grid[half:, l, :] = X[:K - half]
            pos += cps[l] + nfft
        return grid[:, :, 0] if P == 1 else grid

    # ---------- PDSCH/PUSCH indices ----------
    def dmrs_subcarriers(cfg_type, port):
        if cfg_type == 1:
            delta = (port % 4) // 2
            return [2 * i + delta for i in range(6)]
        group = (port % 6) // 2
        return [2 * group, 2 * group + 1,
                2 * group + 6, 2 * group + 7]

    def dmrs_groups(cfg_type):
        if cfg_type == 1:
            return [[0, 2, 4, 6, 8, 10], [1, 3, 5, 7, 9, 11]]
        return [[0, 1, 6, 7], [2, 3, 8, 9], [4, 5, 10, 11]]

    def shared_params(name, carrier_v, cfg_v, kind):
        cp_ = carrier_params(name, carrier_v)
        d = fields(name, cfg_v, kind)
        dmrs_v = d.get("DMRS")
        if type_of(dmrs_v) not in ("nrPDSCHDMRSConfig",
                                   "nrPUSCHDMRSConfig"):
            err(name, "DMRS شیء پیکربندی DM-RS است")
        dm = dmrs_v.data[0][0]
        if fnum(dm, "DMRSAdditionalPosition", 0) > 0:
            err(name, "DMRSAdditionalPosition>0 ساخته نشده "
                      "است (D1)")
        if kind == "nrPDSCHConfig" and \
                fnum(d, "VRBToPRBInterleaving", 0):
            err(name, "VRBToPRBInterleaving ساخته نشده است "
                      "(D2)")
        if kind == "nrPDSCHConfig":
            reserved = fvec(d, "ReservedRE", None)
            if reserved is not None and len(reserved):
                err(name, "ReservedRE ساخته نشده است (D3)")
        if fnum(d, "EnablePTRS", 0):
            err(name, "PT-RS ساخته نشده است (D7)")
        prb = fvec(d, "PRBSet", np.arange(52, dtype=float))
        sym_alloc = fvec(d, "SymbolAllocation",
                         np.array([0.0, 14.0]))
        ports = fvec(dm, "DMRSPortSet", None)
        nl = int(fnum(d, "NumLayers", 1))
        if ports is None or not len(ports):
            ports = np.arange(nl, dtype=float)
        return {
            "carrier": cp_,
            "cfg": d,
            "dmrs": dm,
            "prb": [int(x) for x in prb],
            "sym_start": int(sym_alloc[0]),
            "sym_len": int(sym_alloc[1]),
            "mapping": str(ftext(d, "MappingType",
                                 "A")).upper(),
            "num_layers": nl,
            "modulation": d.get("Modulation", "QPSK"),
            "ports": [int(x) for x in ports],
            "nsize_bwp": fnum(d, "NSizeBWP", None),
            "nstart_bwp": fnum(d, "NStartBWP", None),
            "dmrs_type": int(fnum(dm, "DMRSConfigurationType",
                                  1)),
            "dmrs_len": int(fnum(dm, "DMRSLength", 1)),
            "type_a_pos": int(fnum(dm, "DMRSTypeAPosition",
                                   2)),
            "cdm_without": int(fnum(
                dm, "NumCDMGroupsWithoutData",
                2 if kind == "nrPDSCHConfig" else 1)),
        }

    def dmrs_symbol_set(p):
        if p["mapping"] == "A":
            first = p["type_a_pos"]
        elif p["mapping"] == "B":
            first = p["sym_start"]
        else:
            err("indices", "MappingType یکی از A/B است")
        return [first + i for i in range(p["dmrs_len"])
                if p["sym_start"] <= first + i
                < p["sym_start"] + p["sym_len"]]

    def index_opts(name, rest):
        opts = nv(name, rest, ["IndexStyle", "IndexBase",
                               "IndexOrientation"]) if rest \
            else {}
        style = "index"
        base = 1
        orient = "carrier"
        if "IndexStyle" in opts:
            style = text_arg(name, opts["IndexStyle"],
                             "IndexStyle").lower()
        if "IndexBase" in opts:
            b = text_arg(name, opts["IndexBase"],
                         "IndexBase").lower()
            base = 0 if b.startswith("0") else 1
        if "IndexOrientation" in opts:
            orient = text_arg(name, opts["IndexOrientation"],
                              "IndexOrientation").lower()
        if style not in ("index", "subscript"):
            err(name, "IndexStyle یکی از index/subscript")
        if orient not in ("carrier", "bwp"):
            err(name, "IndexOrientation یکی از carrier/bwp")
        return style, base, orient

    def format_indices(subs, p, style, base, orient):
        """subs: list per port of (subcarrier0, symbol0) with
        subcarrier relative to BWP start."""
        K_carrier = 12 * p["carrier"]["NSizeGrid"]
        L = p["carrier"]["SymbolsPerSlot"]
        nstart_bwp = int(p["nstart_bwp"] or 0)
        offset = 0 if orient == "bwp" else \
            12 * (nstart_bwp - p["carrier"]["NStartGrid"])
        K = 12 * int(p["nsize_bwp"] or
                     p["carrier"]["NSizeGrid"]) \
            if orient == "bwp" else K_carrier
        if style == "subscript":
            rows = []
            for pi, lst in enumerate(subs):
                for sc, sym in lst:
                    rows.append([sc + offset + base,
                                 sym + base, pi + base])
            return np.array(rows, dtype=float) \
                if rows else np.zeros((0, 3))
        cols = []
        for pi, lst in enumerate(subs):
            cols.append([sc + offset + sym * K
                         + pi * K * L + base
                         for sc, sym in lst])
        n = max((len(c) for c in cols), default=0)
        out = np.zeros((n, len(cols)))
        for pi, c in enumerate(cols):
            out[:len(c), pi] = c
        return out

    def data_subs(p):
        dmrs_syms = set(dmrs_symbol_set(p))
        groups = dmrs_groups(p["dmrs_type"])
        excluded = set()
        for g in groups[:p["cdm_without"]]:
            excluded.update(g)
        subs = []
        for sym in range(p["sym_start"],
                         p["sym_start"] + p["sym_len"]):
            for prb in p["prb"]:
                for k in range(12):
                    if sym in dmrs_syms and k in excluded:
                        continue
                    subs.append((12 * prb + k, sym))
        # documented order: symbol-major, subcarrier fastest
        subs.sort(key=lambda t: (t[1], t[0]))
        return subs

    def dmrs_subs(p, port):
        ks = dmrs_subcarriers(p["dmrs_type"], port)
        subs = []
        for sym in dmrs_symbol_set(p):
            for prb in p["prb"]:
                for k in ks:
                    subs.append((12 * prb + k, sym))
        subs.sort(key=lambda t: (t[1], t[0]))
        return subs

    def mod_list(name, v, ncw):
        if isinstance(v, CellArray):
            mods = [mod_of(name, cell)
                    for row in v.data for cell in row]
        elif isinstance(v, StringArray):
            mods = [mod_of(name, s) for s in
                    np.asarray(v.data).ravel()]
        else:
            mods = [mod_of(name, v)]
        if len(mods) == 1:
            mods = mods * ncw
        return mods

    def indices_common(it, name, a, kind):
        if len(a) < 2:
            err(name, f"[ind,info] = {name}(carrier,cfg)")
        p = shared_params(name, a[0], a[1], kind)
        style, base, orient = index_opts(name, a[2:])
        subs = data_subs(p)
        ind = format_indices([subs] * len(p["ports"]), p,
                             style, base, orient)
        gd = len(subs)
        nre = gd // len(p["prb"]) if p["prb"] else 0
        ncw = 1 if p["num_layers"] <= 4 else 2
        mods = mod_list(name, p["modulation"], ncw)
        per = LAYERS_PER_CW[p["num_layers"]]
        g = sum(gd * MOD_BITS[m] * per[i]
                for i, m in enumerate(mods))
        info = struct({
            "G": one(g),
            "Gd": one(gd),
            "NREPerPRB": one(nre),
            "DMRSSymbolSet": np.array(
                [dmrs_symbol_set(p)], dtype=float)
            if dmrs_symbol_set(p) else np.zeros((1, 0)),
            "PTRSSymbolSet": np.zeros((1, 0)),
            "PRBSet": np.array([p["prb"]], dtype=float),
        })
        return multi_out(it, [ind, info])

    def dmrs_indices_common(name, a, kind):
        if len(a) < 2:
            err(name, f"ind = {name}(carrier,cfg)")
        p = shared_params(name, a[0], a[1], kind)
        style, base, orient = index_opts(name, a[2:])
        subs = [dmrs_subs(p, port) for port in p["ports"]]
        return format_indices(subs, p, style, base, orient)

    def b_pdsch_indices(it, a):
        return indices_common(it, "nrPDSCHIndices", a,
                              "nrPDSCHConfig")

    def b_pusch_indices(it, a):
        return indices_common(it, "nrPUSCHIndices", a,
                              "nrPUSCHConfig")

    def b_pdsch_dmrs_indices(it, a):
        return dmrs_indices_common("nrPDSCHDMRSIndices", a,
                                   "nrPDSCHConfig")

    def b_pusch_dmrs_indices(it, a):
        return dmrs_indices_common("nrPUSCHDMRSIndices", a,
                                   "nrPUSCHConfig")

    # ---------- channel / timing estimation ----------
    def interp_grid(known, mask):
        """Linear interpolation over freq then time with
        nearest extrapolation; known/mask K-by-L."""
        K, L = known.shape
        out = np.zeros_like(known)
        for l in range(L):
            idx = np.where(mask[:, l])[0]
            if len(idx) == 0:
                continue
            out[:, l] = np.interp(
                np.arange(K), idx, known[idx, l].real) \
                + 1j * np.interp(np.arange(K), idx,
                                 known[idx, l].imag)
        for k in range(K):
            idx = np.where(np.any(mask, axis=0))[0]
            if len(idx) == 0:
                break
            out[k, :] = np.interp(
                np.arange(L), idx, out[k, idx].real) \
                + 1j * np.interp(np.arange(L), idx,
                                 out[k, idx].imag)
        return out

    def b_channel_estimate(it, a):
        name = "nrChannelEstimate"
        args = list(a)
        if args and type_of(args[0]) == "nrCarrierConfig":
            carrier_params(name, args.pop(0))
        if len(args) < 2:
            err(name, "[h,nVar] = nrChannelEstimate(rxGrid,"
                      "refInd,refSym)")
        rx = arr(name, args[0], "rxGrid", cx=True)
        if rx.ndim == 2:
            rx = rx[:, :, None]
        K, L, R = rx.shape
        rest = args[1:]
        # name-value tail
        nv_start = None
        for i, v in enumerate(rest):
            if text_of(v) is not None:
                nv_start = i
                break
        opts = {}
        if nv_start is not None:
            opts = nv(name, rest[nv_start:],
                      ["CDMLengths", "PRGBundleSize",
                       "AveragingWindow"])
            rest = rest[:nv_start]
            if opts:
                err(name, "گزینه‌های CDMLengths/PRGBundleSize "
                          "ساخته نشده است (D5)")
        if len(rest) == 1:
            ref = arr(name, rest[0], "refGrid", cx=True)
            if ref.ndim == 2:
                ref = ref[:, :, None]
            P = ref.shape[2]
            ref_planes = [ref[:, :, p] for p in range(P)]
        elif len(rest) == 2:
            ind = mat(name, rest[0], "refInd")
            sym = mat(name, rest[1], "refSym", cx=True)
            P = ind.shape[1]
            ref_planes = []
            for p in range(P):
                plane = np.zeros((K, L), dtype=complex)
                idx = ind[:, p].astype(int) - 1
                plane.ravel(order="F")[idx] = \
                    sym[:len(idx), p] \
                    if sym.shape[1] > p else sym.ravel()
                ref_planes.append(plane)
        else:
            err(name, "[h,nVar] = nrChannelEstimate(rxGrid,"
                      "refInd,refSym)")
        h = np.zeros((K, L, R, P), dtype=complex)
        nvar_terms = []
        for p in range(P):
            ref = ref_planes[p]
            mask = ref != 0
            if not np.any(mask):
                err(name, "نماد مرجع یافت نشد")
            for r in range(R):
                ls = np.zeros((K, L), dtype=complex)
                ls[mask] = rx[:, :, r][mask] / ref[mask]
                est = interp_grid(ls, mask)
                h[:, :, r, p] = est
                resid = (rx[:, :, r][mask]
                         - est[mask] * ref[mask])
                nvar_terms.append(np.mean(np.abs(resid) ** 2))
        nvar = float(np.mean(nvar_terms)) if nvar_terms else 0
        h_out = h[:, :, 0, 0] if R == 1 and P == 1 else \
            (h[:, :, :, 0] if P == 1 else h)
        return multi_out(it, [h_out, one(nvar),
                              struct({"NoiseVariance":
                                      one(nvar)})])

    def b_timing_estimate(it, a):
        name = "nrTimingEstimate"
        args = list(a)
        carrier = None
        if args and type_of(args[0]) == "nrCarrierConfig":
            carrier = args.pop(0)
        if len(args) < 2:
            err(name, "[offset,mag] = nrTimingEstimate("
                      "carrier,waveform,refGrid)")
        wave = mat(name, args[0], "waveform", cx=True)
        rest = args[1:]
        nv_start = None
        for i, v in enumerate(rest):
            if text_of(v) is not None:
                nv_start = i
                break
        if nv_start is not None:
            opts = nv(name, rest[nv_start:],
                      ["SampleRate", "CarrierFrequency",
                       "CyclicPrefix"])
            rest = rest[:nv_start]
            if opts:
                err(name, "گزینه‌های SampleRate/"
                          "CarrierFrequency ساخته نشده است "
                          "(D6)")
        if carrier is None:
            err(name, "carrier لازم است")
        if len(rest) == 1:
            ref_grid = arr(name, rest[0], "refGrid", cx=True)
        elif len(rest) == 2:
            p = carrier_params(name, carrier)
            K = 12 * p["NSizeGrid"]
            ind = mat(name, rest[0], "refInd")
            sym = mat(name, rest[1], "refSym", cx=True)
            ref_grid = np.zeros((K, p["SymbolsPerSlot"]),
                                dtype=complex)
            idx = ind.ravel().astype(int) - 1
            ref_grid.ravel(order="F")[idx] = sym.ravel()
        else:
            err(name, "[offset,mag] = nrTimingEstimate("
                      "carrier,waveform,refGrid)")
        # reference waveform via own OFDM modulator
        ref_wave = None
        saved = {}

        class _It:
            pass
        # call internal modulator directly
        p = carrier_params(name, carrier)
        info = ofdm_info(p["NSizeGrid"],
                         p["SubcarrierSpacing"],
                         p["CyclicPrefix"])
        grid = ref_grid
        if grid.ndim == 2:
            grid = grid[:, :, None]
        K, L, P = grid.shape
        nfft = info["Nfft"]
        cps = cp_lengths_for(info, p["NSlot"], L)
        pieces = []
        for l in range(L):
            X = np.zeros(nfft, dtype=complex)
            half = K // 2
            X[nfft - half:] = grid[:half, l, 0]
            X[:K - half] = grid[half:, l, 0]
            x = np.fft.ifft(X) * math.sqrt(nfft)
            pieces.append(np.concatenate(
                [x[-cps[l]:] if cps[l] else x[:0], x]))
        ref_wave = np.concatenate(pieces)
        rx = wave[:, 0]
        if len(rx) < len(ref_wave):
            err(name, "waveform از مرجع کوتاه‌تر است")
        corr = np.correlate(rx, ref_wave, mode="valid")
        mag = np.abs(corr)
        offset = int(np.argmax(mag))
        return multi_out(it, [one(offset),
                              mag.reshape(-1, 1)])

    def b_equalize_mmse(it, a):
        name = "nrEqualizeMMSE"
        if len(a) != 3:
            err(name, "[eqSym,csi] = nrEqualizeMMSE(rxSym,"
                      "hest,nVar)")
        rx = mat(name, a[0], "rxSym", cx=True)
        hest = arr(name, a[1], "hest", cx=True)
        nvar = scalar(name, a[2], "nVar")
        if nvar < 0:
            err(name, "nVar نامنفی است")
        nre, R = rx.shape
        if hest.ndim == 2:
            hest = hest[:, :, None]
        if hest.shape[0] != nre or hest.shape[1] != R:
            err(name, "hest اندازهٔ NRE-by-R-by-P دارد")
        P = hest.shape[2]
        eq = np.zeros((nre, P), dtype=complex)
        csi = np.zeros((nre, P))
        for i in range(nre):
            Hm = hest[i]  # R-by-P
            A = Hm.conj().T @ Hm + nvar * np.eye(P)
            Ainv = np.linalg.inv(A)
            eq[i] = Ainv @ Hm.conj().T @ rx[i]
            # LLR scaling; exact MathWorks scaling
            # unverified (fuzz630-fa.md)
            csi[i] = 1.0 / np.real(np.diag(Ainv))
        return multi_out(it, [eq, csi])

    # ---------- TBS (TS 38.214 5.1.3.2) ----------
    TBS_TABLE = [
        24, 32, 40, 48, 56, 64, 72, 80, 88, 96, 104, 112,
        120, 128, 136, 144, 152, 160, 168, 176, 184, 192,
        208, 224, 240, 256, 272, 288, 304, 320, 336, 352,
        368, 384, 408, 432, 456, 480, 504, 528, 552, 576,
        608, 640, 672, 704, 736, 768, 808, 848, 888, 928,
        984, 1032, 1064, 1128, 1160, 1192, 1224, 1256,
        1288, 1320, 1352, 1416, 1480, 1544, 1608, 1672,
        1736, 1800, 1864, 1928, 2024, 2088, 2152, 2216,
        2280, 2408, 2472, 2536, 2600, 2664, 2728, 2792,
        2856, 2976, 3104, 3240, 3368, 3496, 3624, 3752,
        3824]

    def tbs_one(qm, layers, nprb, nre_per_prb, tcr, xoh,
                scaling):
        nre = min(156, nre_per_prb - xoh) * nprb
        if nre <= 0 or tcr <= 0:
            return 0
        ninfo = nre * tcr * qm * layers * scaling
        if ninfo <= 3824:
            n = max(3, math.floor(math.log2(ninfo)) - 6) \
                if ninfo > 0 else 3
            ninfo_p = max(24, 2 ** n
                          * math.floor(ninfo / 2 ** n))
            for t in TBS_TABLE:
                if t >= ninfo_p:
                    return t
            return TBS_TABLE[-1]
        n = math.floor(math.log2(ninfo - 24)) - 5
        ninfo_p = max(3840, 2 ** n
                      * round((ninfo - 24) / 2 ** n))
        if tcr <= 0.25:
            c = math.ceil((ninfo_p + 24) / 3816)
        elif ninfo_p > 8424:
            c = math.ceil((ninfo_p + 24) / 8424)
        else:
            return 8 * math.ceil((ninfo_p + 24) / 8) - 24
        return 8 * c * math.ceil((ninfo_p + 24)
                                 / (8 * c)) - 24

    def b_tbs(it, a):
        name = "nrTBS"
        if a and type_of(a[0]) in ("nrPDSCHConfig",
                                   "nrPUSCHConfig"):
            err(name, "صورت nrTBS(cfg,tcr) ساخته نشده است "
                      "(D8)")
        if not 5 <= len(a) <= 7:
            err(name, "tbs = nrTBS(mod,nlayers,nPRB,"
                      "NREPerPRB,tcr,xOh,tbScaling)")
        nl = iscal(name, a[1], "nlayers", lo=1, hi=8)
        ncw = 1 if nl <= 4 else 2
        mods = mod_list(name, a[0], ncw)
        if len(mods) != ncw:
            err(name, "mod برای هر کدواژه یکی است")
        nprb = iscal(name, a[2], "nPRB", lo=0)
        nre = iscal(name, a[3], "NREPerPRB", lo=0)
        tcr = mat(name, a[4], "tcr").ravel()
        if len(tcr) == 1:
            tcr = np.repeat(tcr, ncw)
        if len(tcr) != ncw or np.any((tcr < 0) | (tcr > 1)):
            err(name, "tcr در [0,1] برای هر کدواژه است")
        xoh = iscal(name, a[5], "xOh", lo=0) \
            if len(a) >= 6 else 0
        scaling = scalar(name, a[6], "tbScaling") \
            if len(a) >= 7 else 1.0
        if not 0 < scaling <= 1:
            err(name, "tbScaling در (0,1] است")
        per = LAYERS_PER_CW[nl]
        out = [tbs_one(MOD_BITS[mods[i]], per[i], nprb, nre,
                       float(tcr[i]), xoh, scaling)
               for i in range(ncw)]
        return np.array([out], dtype=float) if ncw > 1 \
            else one(out[0])

    # ---------- DL/UL-SCH info (TS 38.212 7.2/6.2) ----------
    Z_ALL = sorted(
        [2, 4, 8, 16, 32, 64, 128, 256]
        + [3, 6, 12, 24, 48, 96, 192, 384]
        + [5, 10, 20, 40, 80, 160, 320]
        + [7, 14, 28, 56, 112, 224]
        + [9, 18, 36, 72, 144, 288]
        + [11, 22, 44, 88, 176, 352]
        + [13, 26, 52, 104, 208]
        + [15, 30, 60, 120, 240])

    def sch_info(name, a):
        if len(a) != 2:
            err(name, f"info = {name}(tBlkLen,targetCodeRate)")
        A = iscal(name, a[0], "tBlkLen", lo=0)
        R = scalar(name, a[1], "targetCodeRate")
        if A == 0:
            err(name, "tBlkLen صفر ساخته نشده است")
        if not 0 < R <= 1:
            err(name, "targetCodeRate در (0,1] است")
        if A > 3824:
            crc, L = "24A", 24
        else:
            crc, L = "16", 16
        if A <= 292 or (A <= 3824 and R <= 0.67) \
                or R <= 0.25:
            bgn = 2
        else:
            bgn = 1
        B = A + L
        kcb = 8448 if bgn == 1 else 3840
        if B <= kcb:
            C, Bp, lcb = 1, B, 0
        else:
            C = math.ceil(B / (kcb - 24))
            Bp = B + 24 * C
            lcb = 24
        Kp = math.ceil(Bp / C)
        if bgn == 1:
            kb = 22
        elif B > 640:
            kb = 10
        elif B > 560:
            kb = 9
        elif B > 192:
            kb = 8
        else:
            kb = 6
        Zc = min(z for z in Z_ALL if kb * z >= Kp)
        K = (22 if bgn == 1 else 10) * Zc
        N = (66 if bgn == 1 else 50) * Zc
        return struct({
            "CRC": crc,
            "L": one(L),
            "BGN": one(bgn),
            "C": one(C),
            "Lcb": one(lcb),
            "F": one(K - Kp),
            "Zc": one(Zc),
            "K": one(K),
            "N": one(N),
        })

    def b_dlsch_info(it, a):
        return sch_info("nrDLSCHInfo", a)

    def b_ulsch_info(it, a):
        return sch_info("nrULSCHInfo", a)

    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("nrCarrierConfig", b_carrier_config,
        "carrier = nrCarrierConfig('NSizeGrid',52)\n"
        "پارامترهای پیکربندی حامل NR.\n"
        "مثال: c=nrCarrierConfig(); s=c.NSizeGrid", (-1, 1))
    reg("nrPDSCHConfig", b_pdsch_config,
        "pdsch = nrPDSCHConfig('NumLayers',2)\n"
        "پارامترهای پیکربندی PDSCH.\n"
        "مثال: p=nrPDSCHConfig(); s=p.NumLayers", (-1, 1))
    reg("nrPUSCHConfig", b_pusch_config,
        "pusch = nrPUSCHConfig('NumLayers',2)\n"
        "پارامترهای پیکربندی PUSCH.\n"
        "مثال: p=nrPUSCHConfig(); s=p.NumLayers", (-1, 1))
    reg("nrSymbolModulate", b_symbol_modulate,
        "out = nrSymbolModulate(in,mod)\n"
        "نگاشت بیت‌ها به نمادهای مدولاسیون TS 38.211.\n"
        "مثال: s=nrSymbolModulate([0;1],'QPSK'); s=abs(s)",
        (-1, 1))
    reg("nrSymbolDemodulate", b_symbol_demodulate,
        "out = nrSymbolDemodulate(in,mod,nVar)\n"
        "دمدولاسیون نرم/سخت نمادها به بیت.\n"
        "مثال: s=nrSymbolDemodulate((1+1i)/sqrt(2),'QPSK',"
        "0.1,'DecisionType','hard'); s=s(1)", (-1, 1))
    reg("nrCRCEncode", b_crc_encode,
        "blkcrc = nrCRCEncode(blk,poly,mask)\n"
        "افزودن CRC چندجمله‌ای‌های TS 38.212.\n"
        "مثال: s=nrCRCEncode(ones(8,1),'16'); s=length(s)",
        (-1, 1))
    reg("nrCRCDecode", b_crc_decode,
        "[blk,err] = nrCRCDecode(blkcrc,poly,mask)\n"
        "بررسی و حذف CRC.\n"
        "مثال: [b,e]=nrCRCDecode(nrCRCEncode(ones(8,1),"
        "'16'),'16'); s=e", (-1, 2))
    reg("nrLayerMap", b_layer_map,
        "out = nrLayerMap(in,nLayers)\n"
        "نگاشت کدواژه‌ها به لایه‌های ارسال.\n"
        "مثال: s=nrLayerMap(ones(40,1),4); s=size(s,1)",
        (2, 1))
    reg("nrLayerDemap", b_layer_demap,
        "out = nrLayerDemap(in)\n"
        "بازگردانی لایه‌ها به کدواژه‌ها (سلول).\n"
        "مثال: c=nrLayerDemap(ones(10,4)); s=length(c{1})",
        (1, 1))
    reg("nrPRBS", b_prbs,
        "[seq,cinit] = nrPRBS(cinit,n)\n"
        "دنبالهٔ شبه‌تصادفی Gold بخش 5.2.1.\n"
        "مثال: s=nrPRBS(9,1000); s=length(s)", (-1, 2))
    reg("nrResourceGrid", b_resource_grid,
        "grid = nrResourceGrid(carrier,p)\n"
        "شبکهٔ منابع خالی یک اسلات.\n"
        "مثال: g=nrResourceGrid(nrCarrierConfig()); "
        "s=size(g,1)", (-1, 1))
    reg("nrOFDMModulate", b_ofdm_modulate,
        "[waveform,info] = nrOFDMModulate(carrier,grid)\n"
        "مدولاسیون OFDM شبکهٔ منابع.\n"
        "مثال: c=nrCarrierConfig('NSizeGrid',25); "
        "[w,i]=nrOFDMModulate(c,nrResourceGrid(c)); s=i.Nfft",
        (-1, 2))
    reg("nrOFDMDemodulate", b_ofdm_demodulate,
        "grid = nrOFDMDemodulate(carrier,waveform)\n"
        "دمدولاسیون OFDM موج به شبکهٔ منابع.\n"
        "مثال: c=nrCarrierConfig('NSizeGrid',25); "
        "g=nrOFDMDemodulate(c,nrOFDMModulate(c,"
        "nrResourceGrid(c))); s=size(g,1)", (-1, 1))
    reg("nrOFDMInfo", b_ofdm_info,
        "info = nrOFDMInfo(carrier)\n"
        "اطلاعات ابعادی OFDM.\n"
        "مثال: i=nrOFDMInfo(nrCarrierConfig('NSizeGrid',25)"
        "); s=i.Nfft", (-1, 1))
    reg("nrPDSCHIndices", b_pdsch_indices,
        "[ind,info] = nrPDSCHIndices(carrier,pdsch)\n"
        "شاخص‌های RE دادهٔ PDSCH و اطلاعات ظرفیت.\n"
        "مثال: [i,f]=nrPDSCHIndices(nrCarrierConfig(),"
        "nrPDSCHConfig()); s=f.NREPerPRB", (-1, 2))
    reg("nrPDSCHDMRSIndices", b_pdsch_dmrs_indices,
        "ind = nrPDSCHDMRSIndices(carrier,pdsch)\n"
        "شاخص‌های RE DM-RS PDSCH.\n"
        "مثال: i=nrPDSCHDMRSIndices(nrCarrierConfig(),"
        "nrPDSCHConfig()); s=length(i)", (-1, 1))
    reg("nrPUSCHIndices", b_pusch_indices,
        "[ind,info] = nrPUSCHIndices(carrier,pusch)\n"
        "شاخص‌های RE دادهٔ PUSCH و اطلاعات ظرفیت.\n"
        "مثال: [i,f]=nrPUSCHIndices(nrCarrierConfig(),"
        "nrPUSCHConfig()); s=f.NREPerPRB", (-1, 2))
    reg("nrPUSCHDMRSIndices", b_pusch_dmrs_indices,
        "ind = nrPUSCHDMRSIndices(carrier,pusch)\n"
        "شاخص‌های RE DM-RS PUSCH.\n"
        "مثال: i=nrPUSCHDMRSIndices(nrCarrierConfig(),"
        "nrPUSCHConfig()); s=length(i)", (-1, 1))
    reg("nrChannelEstimate", b_channel_estimate,
        "[h,nVar] = nrChannelEstimate(rxGrid,refInd,refSym)\n"
        "برآورد عملی کانال از نمادهای مرجع.\n"
        "مثال: g=ones(12,14); [h,n]=nrChannelEstimate(g,g);"
        " s=h(1,1)", (-1, 3))
    reg("nrTimingEstimate", b_timing_estimate,
        "[offset,mag] = nrTimingEstimate(carrier,waveform,"
        "refGrid)\nبرآورد آفست زمانی با همبستگی مرجع.\n"
        "مثال: c=nrCarrierConfig('NSizeGrid',25); "
        "g=nrResourceGrid(c); g(1,1)=1; "
        "s=nrTimingEstimate(c,nrOFDMModulate(c,g),g)",
        (-1, 2))
    reg("nrEqualizeMMSE", b_equalize_mmse,
        "[eqSym,csi] = nrEqualizeMMSE(rxSym,hest,nVar)\n"
        "اکوالایز MMSE عناصر منبع استخراج‌شده.\n"
        "مثال: s=nrEqualizeMMSE(1,1,0); s=real(s)", (3, 2))
    reg("nrTBS", b_tbs,
        "tbs = nrTBS(mod,nlayers,nPRB,NREPerPRB,tcr)\n"
        "اندازهٔ بلوک انتقال TS 38.214.\n"
        "مثال: s=nrTBS('16QAM',4,52,120,0.48)", (-1, 1))
    reg("nrDLSCHInfo", b_dlsch_info,
        "info = nrDLSCHInfo(tBlkLen,targetCodeRate)\n"
        "اطلاعات CRC و قطعه‌بندی DL-SCH.\n"
        "مثال: i=nrDLSCHInfo(8456,517/1024); s=i.Zc", (2, 1))
    reg("nrULSCHInfo", b_ulsch_info,
        "info = nrULSCHInfo(tBlkLen,targetCodeRate)\n"
        "اطلاعات CRC و قطعه‌بندی UL-SCH.\n"
        "مثال: i=nrULSCHInfo(8456,517/1024); s=i.Zc", (2, 1))
    return S
