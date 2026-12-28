# -*- coding: utf-8 -*-
"""گام ۶۳۳ — سازگاری 5G NR: نقص‌های D1 تا D8 گام ۶۳۰.

D1: موقعیت‌های اضافی DM-RS از جداول TS 38.211
(7.4.1.1.2 و 6.4.1.1.3) برای نگاشت A/B، تک‌نمادی و
دونمادی؛ PDSCH نوع B دونمادی و پرش درون‌اسلاتی PUSCH
با موقعیت اضافی خطای صریح می‌مانند.
D2: درهم‌بافی VRB به PRB با نگاشت دسته‌ای TS 38.211
7.3.1.6؛ شاخص‌ها به ترتیب توالی VRB برمی‌گردند.
D3: ReservedRE از شاخص‌های داده حذف می‌شود؛ DM-RS
دست نمی‌خورد.
D4: Windowing پیش‌فرض از فرمول EVM مستند MathWorks
(نیمهٔ CP کوتاه در CP عادی؛ نسبت‌های جدول CP گسترده)
و پنجرهٔ کسینوس‌برافراشته با هم‌پوشانی و طول ثابت در
مدولاسیون/دمدولاسیون؛ بازنمونه‌برداری SampleRate
دلخواه و CarrierFrequency ناصفر سنجاق می‌مانند.
D5: گزینه‌های CDMLengths و AveragingWindow و
PRGBundleSize و Interpolation در nrChannelEstimate؛
الگوریتم دقیق برآوردگر MathWorks بازتولید نشده است.
D6: SampleRate نامی (و بازنمونه‌برداری مرجع با FFT
برای نرخ‌های دیگر) و CyclicPrefix هم‌خوان در
nrTimingEstimate؛ CarrierFrequency ناصفر سنجاق است.
D7: PT-RS برای CP-OFDM تک‌درگاه با REOffset='00'
(مکان زمان/فرکانس TS 38.211) و گردکردن float32 برای
OutputDataType='single'؛ کلاس single در مفسر نیست و
سنجاق می‌ماند. دو نام مستند تازه:
nrPDSCHPTRSConfig و nrPUSCHPTRSConfig.
D8: صورت nrTBS(cfg,tcr[,xOh[,tbScaling/carrier]]).
چهارده override و دو نام تازه؛ صورت‌های بی‌محرک عیناً
به نسخهٔ ۶۳۰ سپرده می‌شوند. mr.py دست نخورد.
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
    CAT = "5G NR"
    S = {}

    def override(name, fn, note, arity=None):
        help_text = ORIG_HELP.get(name, name)
        if "مثال:" in help_text:
            head, tail = help_text.split("مثال:", 1)
            help_text = (head.rstrip() + "\nگام ۶۳۳: " + note
                         + "\nمثال:" + tail)
        else:
            help_text = help_text + "\nگام ۶۳۳: " + note
        S[name] = (fn, help_text,
                   ORIG_ARITY.get(name, (-1, 1))
                   if arity is None else arity,
                   ORIG_CAT.get(name, CAT))

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def call_orig(name, it, args):
        return ORIG[name](it, list(args))

    def nout(it):
        stack = getattr(it, "_nout_stack", [1])
        return stack[-1] if stack else 1

    # ---------- helpers (mirroring ext_fuzz630) ----------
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

    SCS_LIST = (15, 30, 60, 120, 240, 480, 960)
    MOD_BITS = {"pi/2-bpsk": 1, "bpsk": 1, "qpsk": 2,
                "16qam": 4, "64qam": 6, "256qam": 8,
                "1024qam": 10}
    LAYERS_PER_CW = {1: [1], 2: [2], 3: [3], 4: [4],
                     5: [2, 3], 6: [3, 3], 7: [3, 4],
                     8: [4, 4]}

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
            "mu": mu,
            "SymbolsPerSlot": 12 if cp == "extended" else 14,
            "SlotsPerSubframe": 2 ** mu,
            "SlotsPerFrame": 10 * 2 ** mu,
        }

    # ---------- D7: PT-RS config objects ----------
    def ptrs_struct(kind):
        return struct({
            "Type": kind,
            "TimeDensity": one(1),
            "FrequencyDensity": one(2),
            "REOffset": "00",
            "PTRSPortSet": np.zeros((0, 0)),
        })

    def b_ptrs_config(kind):
        def fn(it, a):
            name = kind
            d = ptrs_struct(kind).data[0][0]
            opts = nv(name, a, ["TimeDensity",
                                "FrequencyDensity",
                                "REOffset", "PTRSPortSet"]) \
                if a else {}
            for k, v in opts.items():
                d[k] = v
            if fnum(d, "TimeDensity", 1) not in (1, 2, 4):
                err(name, "TimeDensity یکی از 1/2/4 است")
            if fnum(d, "FrequencyDensity", 2) not in (2, 4):
                err(name, "FrequencyDensity یکی از 2/4 است")
            return struct(d)
        return fn

    def with_ptrs(name, kind):
        def fn(it, a):
            out = call_orig(name, it, a)
            d = out.data[0][0]
            if "PTRS" not in d:
                d["PTRS"] = ptrs_struct(
                    "nrPDSCHPTRSConfig"
                    if kind == "nrPDSCHConfig"
                    else "nrPUSCHPTRSConfig")
                out.fields = list(d.keys())
            return out
        return fn

    # ---------- shared PDSCH/PUSCH parameters ----------
    def shared_params(name, carrier_v, cfg_v, kind):
        cp_ = carrier_params(name, carrier_v)
        d = fields(name, cfg_v, kind)
        dmrs_v = d.get("DMRS")
        if type_of(dmrs_v) not in ("nrPDSCHDMRSConfig",
                                   "nrPUSCHDMRSConfig"):
            err(name, "DMRS شیء پیکربندی DM-RS است")
        dm = dmrs_v.data[0][0]
        prb = fvec(d, "PRBSet", np.arange(52, dtype=float))
        sym_alloc = fvec(d, "SymbolAllocation",
                         np.array([0.0, 14.0]))
        ports = fvec(dm, "DMRSPortSet", None)
        nl = int(fnum(d, "NumLayers", 1))
        if ports is None or not len(ports):
            ports = np.arange(nl, dtype=float)
        reserved = fvec(d, "ReservedRE", None) \
            if kind == "nrPDSCHConfig" else None
        custom = fvec(dm, "CustomSymbolSet", None)
        ptrs_v = d.get("PTRS")
        ptrs = ptrs_v.data[0][0] \
            if type_of(ptrs_v) in ("nrPDSCHPTRSConfig",
                                   "nrPUSCHPTRSConfig") \
            else {}
        return {
            "kind": kind,
            "carrier": cp_,
            "cfg": d,
            "dmrs": dm,
            "ptrs": ptrs,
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
            "additional": int(fnum(
                dm, "DMRSAdditionalPosition", 0)),
            "cdm_without": int(fnum(
                dm, "NumCDMGroupsWithoutData",
                2 if kind == "nrPDSCHConfig" else 1)),
            "custom": [int(x) for x in custom]
            if custom is not None and len(custom) else [],
            "interleaving": int(fnum(
                d, "VRBToPRBInterleaving", 0))
            if kind == "nrPDSCHConfig" else 0,
            "bundle_size": int(fnum(d, "VRBBundleSize", 2))
            if kind == "nrPDSCHConfig" else 2,
            "prbset_type": str(ftext(d, "PRBSetType", "VRB"))
            .upper() if kind == "nrPDSCHConfig" else "VRB",
            "reserved": [int(x) for x in reserved]
            if reserved is not None and len(reserved) else [],
            "enable_ptrs": int(fnum(d, "EnablePTRS", 0)),
            "rnti": int(fnum(d, "RNTI", 1)),
            "transform": int(fnum(d, "TransformPrecoding", 0))
            if kind == "nrPUSCHConfig" else 0,
            "hopping": str(ftext(d, "FrequencyHopping",
                                 "interSlot")).lower()
            if kind == "nrPUSCHConfig" else "",
        }

    def triggered(p):
        return bool(p["additional"] > 0 or p["interleaving"]
                    or p["reserved"] or p["enable_ptrs"]
                    or p["custom"])

    # ---------- D1: DM-RS symbol positions ----------
    def additional_starts(name, p):
        """Additional DM-RS start symbols (absolute), TS
        38.211 Tables 7.4.1.1.2-3..6 / 6.4.1.1.3-3..6."""
        pos = p["additional"]
        if pos == 0:
            return []
        if pos not in (1, 2, 3):
            err(name, "DMRSAdditionalPosition در [0,3] است")
        if p["hopping"] == "intraslot":
            err(name, "موقعیت اضافی DM-RS با پرش درون‌اسلاتی "
                      "ساخته نشده است (D1)")
        start, length = p["sym_start"], p["sym_len"]
        if p["dmrs_len"] == 2:
            if pos > 1:
                err(name, "DM-RS دونمادی فقط موقعیت اضافی "
                          "0/1 دارد (D1)")
            if p["mapping"] == "A":
                ld = start + length
                if ld <= 9:
                    return []
                return [8] if ld <= 12 else [10]
            if p["kind"] == "nrPDSCHConfig":
                err(name, "موقعیت اضافی DM-RS دونمادی "
                          "PDSCH نوع B ساخته نشده است (D1)")
            if length <= 7:
                return []
            rel = 5 if length <= 9 else \
                7 if length <= 11 else 9
            return [start + rel]
        if p["dmrs_len"] != 1:
            err(name, "DMRSLength یکی از 1/2 است")
        if p["mapping"] == "A":
            ld = start + length
            if ld <= 7:
                return []
            if ld <= 9:
                return [7]
            if pos == 1:
                return [9] if ld <= 12 else [11]
            if pos == 2:
                return [6, 9] if ld <= 12 else [7, 11]
            return [6, 9] if ld <= 11 else [5, 8, 11]
        if p["kind"] == "nrPDSCHConfig":
            if pos > 1:
                err(name, "PDSCH نوع B فقط موقعیت اضافی "
                          "0/1 دارد (D1)")
            if length > 7:
                err(name, "طول تخصیص PDSCH نوع B حداکثر "
                          "7 است (D1)")
            return [start + 4] if length >= 6 else []
        if length <= 4:
            return []
        if length <= 7:
            return [start + 4]
        if length <= 9:
            return [start + 6] if pos == 1 \
                else [start + 3, start + 6]
        if length <= 11:
            if pos == 1:
                return [start + 8]
            return [start + 4, start + 8] if pos == 2 \
                else [start + 3, start + 6, start + 9]
        if pos == 1:
            return [start + 10]
        return [start + 5, start + 10] if pos == 2 \
            else [start + 3, start + 6, start + 9]

    def dmrs_symbol_set(name, p):
        lo, hi = p["sym_start"], p["sym_start"] + p["sym_len"]
        if p["custom"]:
            return sorted({s for s in p["custom"]
                           if lo <= s < hi})
        if p["mapping"] == "A":
            first = p["type_a_pos"]
        elif p["mapping"] == "B":
            first = p["sym_start"]
        else:
            err(name, "MappingType یکی از A/B است")
        starts = [first] + additional_starts(name, p)
        syms = set()
        for s in starts:
            for i in range(p["dmrs_len"]):
                if lo <= s + i < hi:
                    syms.add(s + i)
        return sorted(syms)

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

    # ---------- D2: VRB-to-PRB bundle interleaving ----------
    def mapped_prb_sequence(name, p):
        if not p["interleaving"]:
            return list(p["prb"])
        if p["prbset_type"] != "VRB":
            err(name, "درهم‌بافی با PRBSetType='PRB' ساخته "
                      "نشده است (D2)")
        size_l = p["bundle_size"]
        if size_l not in (2, 4):
            err(name, "VRBBundleSize یکی از 2/4 است")
        nstart = int(p["nstart_bwp"]) \
            if p["nstart_bwp"] is not None \
            else p["carrier"]["NStartGrid"]
        nsize = int(p["nsize_bwp"]) \
            if p["nsize_bwp"] is not None \
            else p["carrier"]["NSizeGrid"]
        # bundles aligned to the CRB grid (TS 38.211
        # 7.3.1.6): first/last may be shorter
        starts, sizes = [], []
        pos = 0
        first = size_l - (nstart % size_l) \
            if nstart % size_l else size_l
        while pos < nsize:
            sz = min(first if pos == 0 else size_l,
                     nsize - pos)
            starts.append(pos)
            sizes.append(sz)
            pos += sz
        nbundle = len(starts)
        cols = nbundle // 2

        def image(j):
            if j == nbundle - 1 or cols == 0:
                return j
            return (j % 2) * cols + j // 2

        out = []
        for vrb in p["prb"]:
            j = next((i for i in range(nbundle)
                      if starts[i] <= vrb
                      < starts[i] + sizes[i]), None)
            if j is None:
                err(name, "PRBSet بیرون از BWP است (D2)")
            out.append(starts[image(j)] + (vrb - starts[j]))
        return out

    # ---------- D7: PT-RS positions ----------
    def ptrs_positions(name, p, dmrs_syms, prb_seq):
        """Return (symbol set, RE subscripts).  CP-OFDM,
        single lowest DM-RS port, REOffset '00' only."""
        if not p["enable_ptrs"]:
            return [], []
        if p["transform"]:
            err(name, "PT-RS با TransformPrecoding ساخته "
                      "نشده است (D7)")
        if p["hopping"] == "intraslot":
            err(name, "PT-RS با پرش درون‌اسلاتی ساخته نشده "
                      "است (D7)")
        d = p["ptrs"]
        dens_t = int(fnum(d, "TimeDensity", 1))
        dens_f = int(fnum(d, "FrequencyDensity", 2))
        if dens_t not in (1, 2, 4):
            err(name, "PTRS.TimeDensity یکی از 1/2/4 است")
        if dens_f not in (2, 4):
            err(name, "PTRS.FrequencyDensity یکی از 2/4 است")
        offset = str(ftext(d, "REOffset", "00"))
        if offset != "00":
            err(name, "PTRS.REOffset غیر از '00' ساخته نشده "
                      "است (D7)")
        port_set = fvec(d, "PTRSPortSet", None)
        lowest = min(p["ports"]) if p["ports"] else 0
        if port_set is not None and len(port_set):
            vals = [int(x) for x in port_set]
            if vals not in ([lowest], [1000 + lowest]):
                err(name, "PTRS.PTRSPortSet غیر از پایین‌ترین "
                          "درگاه DM-RS ساخته نشده است (D7)")
        # time: reference starts one interval before the
        # allocation; an interval overlapping a DM-RS
        # symbol resets the reference to that symbol
        lo = p["sym_start"]
        hi = lo + p["sym_len"]
        dmrs_set = set(dmrs_syms)
        syms = []
        ref = lo - dens_t
        cand = lo
        while cand < hi:
            overlap = [s for s in dmrs_set
                       if ref < s <= cand]
            if overlap:
                ref = max(overlap)
                cand = ref + dens_t
                continue
            if cand not in dmrs_set:
                syms.append(cand)
            ref = cand
            cand = ref + dens_t
        # frequency: one RE every dens_f allocated RBs,
        # starting RB from RNTI, subcarrier = first DM-RS
        # subcarrier of the port's CDM group (offset '00')
        k_ref_rb = p["rnti"] % dens_f
        k_ref_re = dmrs_subcarriers(p["dmrs_type"],
                                    lowest)[0]
        subs = []
        for sym in syms:
            for i, prb in enumerate(prb_seq):
                if i % dens_f == k_ref_rb:
                    subs.append((12 * prb + k_ref_re, sym))
        if not p["interleaving"]:
            subs.sort(key=lambda t: (t[1], t[0]))
        return syms, subs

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

    def mod_list(name, v, ncw):
        if isinstance(v, CellArray):
            mods = [text_arg(name, cell, "mod").lower()
                    .replace(" ", "")
                    for row in v.data for cell in row]
        elif isinstance(v, StringArray):
            mods = [text_arg(name, s, "mod").lower()
                    .replace(" ", "")
                    for s in np.asarray(v.data).ravel()]
        else:
            mods = [text_arg(name, v, "mod").lower()
                    .replace(" ", "")]
        for m in mods:
            if m not in MOD_BITS:
                err(name, f"مدولاسیون ناشناخته: {m}")
        if len(mods) == 1:
            mods = mods * ncw
        return mods

    def indices_own(it, name, a, kind):
        p = shared_params(name, a[0], a[1], kind)
        style, base, orient = index_opts(name, a[2:])
        prb_seq = mapped_prb_sequence(name, p)
        dmrs_syms = dmrs_symbol_set(name, p)
        ptrs_syms, ptrs_subs = ptrs_positions(
            name, p, dmrs_syms, prb_seq)
        excluded = set()
        for g in dmrs_groups(p["dmrs_type"])[:p["cdm_without"]]:
            excluded.update(g)
        dmrs_set = set(dmrs_syms)
        # D3: ReservedRE are 0-based linear RE indices
        # within the BWP, column-major over subcarriers
        k_bwp = 12 * int(p["nsize_bwp"] or
                         p["carrier"]["NSizeGrid"])
        reserved = set()
        for idx in p["reserved"]:
            if idx < 0:
                err(name, "ReservedRE نامنفی است (D3)")
            reserved.add((idx % k_bwp, idx // k_bwp))
        ptrs_set = set(ptrs_subs)
        subs, ptrs_removed = [], 0
        for sym in range(p["sym_start"],
                         p["sym_start"] + p["sym_len"]):
            for prb in prb_seq:
                for k in range(12):
                    sc = 12 * prb + k
                    if sym in dmrs_set and k in excluded:
                        continue
                    if (sc, sym) in reserved:
                        continue
                    if (sc, sym) in ptrs_set:
                        ptrs_removed += 1
                        continue
                    subs.append((sc, sym))
        if not p["interleaving"]:
            subs.sort(key=lambda t: (t[1], t[0]))
        ind = format_indices([subs] * len(p["ports"]), p,
                             style, base, orient)
        gd = len(subs)
        # NREPerPRB excludes DM-RS/reserved REs but not
        # PT-RS REs (documented example: 156 with PT-RS)
        nre = (gd + ptrs_removed) // len(p["prb"]) \
            if p["prb"] else 0
        ncw = 1 if p["num_layers"] <= 4 else 2
        mods = mod_list(name, p["modulation"], ncw)
        per = LAYERS_PER_CW[p["num_layers"]]
        g = sum(gd * MOD_BITS[m] * per[i]
                for i, m in enumerate(mods))
        info = struct({
            "G": one(g),
            "Gd": one(gd),
            "NREPerPRB": one(nre),
            "DMRSSymbolSet": np.array([dmrs_syms],
                                      dtype=float)
            if dmrs_syms else np.zeros((1, 0)),
            "PTRSSymbolSet": np.array([ptrs_syms],
                                      dtype=float)
            if ptrs_syms else np.zeros((1, 0)),
            "PRBSet": np.array([prb_seq], dtype=float),
        })
        ptrs_ind = format_indices([ptrs_subs], p, style,
                                  base, orient)
        return multi_out(it, [ind, info, ptrs_ind])

    def indices_override(name, kind):
        def fn(it, a):
            if len(a) < 2:
                err(name, f"[ind,info] = {name}(carrier,cfg)")
            p = shared_params(name, a[0], a[1], kind)
            if not triggered(p) and nout(it) <= 2:
                return call_orig(name, it, a)
            return indices_own(it, name, a, kind)
        return fn

    def dmrs_indices_override(name, kind):
        def fn(it, a):
            if len(a) < 2:
                err(name, f"ind = {name}(carrier,cfg)")
            p = shared_params(name, a[0], a[1], kind)
            if not triggered(p):
                return call_orig(name, it, a)
            style, base, orient = index_opts(name, a[2:])
            prb_seq = mapped_prb_sequence(name, p)
            dmrs_syms = dmrs_symbol_set(name, p)
            subs = []
            for port in p["ports"]:
                ks = dmrs_subcarriers(p["dmrs_type"], port)
                lst = [(12 * prb + k, sym)
                       for sym in dmrs_syms
                       for prb in prb_seq for k in ks]
                if not p["interleaving"]:
                    lst.sort(key=lambda t: (t[1], t[0]))
                subs.append(lst)
            return format_indices(subs, p, style, base,
                                  orient)
        return fn

    # ---------- D4: OFDM info / windowing ----------
    def default_windowing(nrb, scs, cp, nfft, cps):
        """E = floor((N_CP-W)*Nfft/N_FFT,nominal) from the
        TS 38.101/38.104 EVM tables as documented by
        MathWorks: normal CP excludes half the short CP;
        extended CP excludes 36/1024 of Nfft up to 50 MHz
        occupied and 29/1024 above (documented points:
        36 at 52 RB/60 kHz extended, 116 at 150 RB)."""
        if cp == "extended":
            occ_mhz = nrb * 12 * scs / 1000.0
            ratio = 36 / 1024 if occ_mhz <= 50 else 29 / 1024
            return int(math.floor(nfft * ratio))
        return min(cps) // 2

    def ofdm_info_calc(nrb, scs, cp, nfft=None,
                       sample_rate=None, windowing=None):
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
        if windowing is None:
            windowing = default_windowing(nrb, scs, cp,
                                          nfft, cps)
        return {
            "Nfft": int(nfft),
            "SampleRate": float(sample_rate),
            "CyclicPrefixLengths": cps,
            "SymbolLengths": [c + nfft for c in cps],
            "Windowing": int(windowing),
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
        if type_of(a[0]) == "nrCarrierConfig":
            p = carrier_params(name, a[0])
            return (p["NSizeGrid"], p["SubcarrierSpacing"],
                    p["CyclicPrefix"], p["NSlot"], list(a[1:]))
        if grid_first:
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
        wind = None
        if "Windowing" in opts \
                and not is_empty(opts["Windowing"]):
            wind = iscal(name, opts["Windowing"], "Windowing",
                         lo=0)
        if "CarrierFrequency" in opts:
            cf = scalar(name, opts["CarrierFrequency"],
                        "CarrierFrequency")
            if cf != 0:
                err(name, "CarrierFrequency ناصفر ساخته نشده "
                          "است (D6)")
        return cp, nfft, sr, wind

    def resolve_ofdm(name, nrb, scs, cp, nfft, sr, wind):
        if scs not in SCS_LIST:
            err(name, "scs یکی از 15..960 است")
        if sr is not None and nfft is None:
            nfft = int(round(sr / (scs * 1000)))
        info = ofdm_info_calc(nrb, scs, cp, nfft, sr, wind)
        if sr is not None and abs(
                sr - info["Nfft"] * scs * 1000) > 1:
            err(name, "SampleRate بازنمونه‌برداری ساخته نشده "
                      "است (D4)")
        return info

    def b_ofdm_info(it, a):
        name = "nrOFDMInfo"
        if not a:
            err(name, "info = nrOFDMInfo(carrier)")
        nrb, scs, cp, _ns, rest = ofdm_parse(name, a, False)
        cp, nfft, sr, wind = ofdm_opts(name, rest, cp)
        if sr is not None and nfft is None:
            nfft = int(round(sr / (scs * 1000)))
        if scs not in SCS_LIST:
            err(name, "scs یکی از 15..960 است")
        return info_struct(ofdm_info_calc(nrb, scs, cp, nfft,
                                          sr, wind))

    def cp_lengths_for(info, nslot, nsym):
        cps = info["CyclicPrefixLengths"]
        per_subframe = len(cps)
        start = (nslot % info["SlotsPerSubframe"]) \
            * info["SymbolsPerSlot"]
        return [cps[(start + i) % per_subframe]
                for i in range(nsym)]

    def modulate_grid(name, grid, info, nslot):
        """Raised-cosine windowing with overlap; waveform
        length equals sum of symbol lengths (first W
        samples overlapped with last W and moved to the
        end, as documented).  Exact ramp sample alignment
        is unverified against MathWorks (D4)."""
        if grid.ndim == 2:
            grid = grid[:, :, None]
        K, L, P = grid.shape
        nfft = info["Nfft"]
        wind = info["Windowing"]
        cps = cp_lengths_for(info, nslot, L)
        if wind > min(cps):
            err(name, "Windowing از طول CP بزرگ‌تر است (D4)")
        total = sum(c + nfft for c in cps)
        wave = np.zeros((total + wind, P), dtype=complex)
        if wind:
            n = np.arange(wind)
            ramp = 0.5 - 0.5 * np.cos(
                math.pi * (n + 0.5) / wind)
        pos = 0
        for l in range(L):
            X = np.zeros((nfft, P), dtype=complex)
            half = K // 2
            X[nfft - half:] = grid[:half, l, :]
            X[:K - half] = grid[half:, l, :]
            x = np.fft.ifft(X, axis=0) * math.sqrt(nfft)
            seg = np.vstack([x[-cps[l]:] if cps[l]
                             else x[:0], x])
            if wind:
                ext = np.vstack([seg, x[:wind]])
                ext[:wind] *= ramp[:, None]
                ext[-wind:] *= (1 - ramp)[:, None]
                wave[pos:pos + len(ext)] += ext
            else:
                wave[pos:pos + len(seg)] += seg
            pos += len(seg)
        if wind:
            out = np.vstack([wave[wind:total],
                             wave[:wind] + wave[total:]])
        else:
            out = wave[:total]
        return out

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
        cp, nfft, sr, wind = ofdm_opts(name, rest, cp)
        if wind == 0:
            return call_orig(name, it, a)
        info = resolve_ofdm(name, nrb, scs, cp, nfft, sr,
                            wind)
        if grid.shape[0] != 12 * nrb:
            err(name, "سطرهای grid برابر 12*NSizeGrid است")
        if grid.shape[0] > info["Nfft"]:
            err(name, "Nfft از شمار زیرحامل‌ها کوچک‌تر است")
        wave = modulate_grid(name, grid, info, nslot)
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
        frac = 0.0
        opts_rest = list(rest)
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
        cp, nfft, sr, wind = ofdm_opts(name, opts_rest, cp)
        if wind == 0 and frac == 0:
            return call_orig(name, it, a)
        info = resolve_ofdm(name, nrb, scs, cp, nfft, sr,
                            wind)
        nfft = info["Nfft"]
        wind = info["Windowing"]
        K = 12 * nrb
        cps_all = cp_lengths_for(info, nslot, 100000)
        pos, L = 0, 0
        while pos + cps_all[L] + nfft <= wave.shape[0]:
            pos += cps_all[L] + nfft
            L += 1
        if L == 0:
            err(name, "waveform از یک نماد کوتاه‌تر است")
        cps = cps_all[:L]
        if wind > min(cps):
            err(name, "Windowing از طول CP بزرگ‌تر است (D4)")
        P = wave.shape[1]
        grid = np.zeros((K, L, P), dtype=complex)
        pos = 0
        for l in range(L):
            shift = int(round(frac * cps[l]))
            start = pos + cps[l] - wind - shift
            seg = wave[start:start + nfft]
            if len(seg) < nfft:
                seg = np.vstack([seg, np.zeros(
                    (nfft - len(seg), P), dtype=complex)])
            X = np.fft.fft(seg, axis=0) / math.sqrt(nfft)
            if shift:
                k = np.arange(nfft)
                X = X * np.exp(2j * math.pi * k * shift
                               / nfft)[:, None]
            half = K // 2
            grid[:half, l, :] = X[nfft - half:]
            grid[half:, l, :] = X[:K - half]
            pos += cps[l] + nfft
        return grid[:, :, 0] if P == 1 else grid

    # ---------- D5: channel estimation options ----------
    def interp_grid(known, mask):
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

    def average_ls(ls, mask, win_f, win_t):
        """Average LS estimates over win_f adjacent
        reference symbols in frequency and win_t in time
        (odd windows, centred; 1 = no averaging)."""
        if win_f <= 1 and win_t <= 1:
            return ls
        K, L = ls.shape
        out = np.zeros_like(ls)
        hf, ht = win_f // 2, win_t // 2
        for k in range(K):
            for l in range(L):
                if not mask[k, l]:
                    continue
                vals = []
                # neighbouring reference positions: scan
                # outward collecting reference REs
                col = [kk for kk in range(K) if mask[kk, l]]
                ci = col.index(k)
                ks = col[max(0, ci - hf):ci + hf + 1] \
                    if win_f > 1 else [k]
                row = [ll for ll in range(L) if mask[k, ll]]
                ri = row.index(l)
                ls_ = row[max(0, ri - ht):ri + ht + 1] \
                    if win_t > 1 else [l]
                for kk in ks:
                    for ll in ls_:
                        if mask[kk, ll]:
                            vals.append(ls[kk, ll])
                out[k, l] = np.mean(vals) if vals else ls[k, l]
        return out

    def b_channel_estimate(it, a):
        name = "nrChannelEstimate"
        args = list(a)
        carrier = None
        if args and type_of(args[0]) == "nrCarrierConfig":
            carrier = carrier_params(name, args.pop(0))
        if len(args) < 2:
            err(name, "[h,nVar] = nrChannelEstimate(rxGrid,"
                      "refInd,refSym)")
        rx = arr(name, args[0], "rxGrid", cx=True)
        if rx.ndim == 2:
            rx = rx[:, :, None]
        K, L, R = rx.shape
        rest = args[1:]
        nv_start = None
        for i, v in enumerate(rest):
            if text_of(v) is not None:
                nv_start = i
                break
        opts = {}
        if nv_start is not None:
            opts = nv(name, rest[nv_start:],
                      ["CDMLengths", "PRGBundleSize",
                       "AveragingWindow", "Interpolation",
                       "CyclicPrefix"])
            rest = rest[:nv_start]
        if not opts:
            return call_orig(name, it, a)
        cdm = [1, 1]
        if "CDMLengths" in opts:
            v = mat(name, opts["CDMLengths"],
                    "CDMLengths").ravel()
            if len(v) != 2 or np.any(v < 1) \
                    or np.any(v != np.round(v)):
                err(name, "CDMLengths بردار [FD TD] است")
            cdm = [int(v[0]), int(v[1])]
        avg = [0, 0]
        if "AveragingWindow" in opts:
            v = mat(name, opts["AveragingWindow"],
                    "AveragingWindow").ravel()
            if len(v) != 2 or np.any(v < 0) \
                    or np.any(v != np.round(v)) \
                    or np.any((v > 0) & (v % 2 == 0)):
                err(name, "AveragingWindow بردار فرد نامنفی "
                          "[F T] است")
            avg = [int(v[0]), int(v[1])]
        prg = None
        if "PRGBundleSize" in opts \
                and not is_empty(opts["PRGBundleSize"]):
            if carrier is None:
                err(name, "PRGBundleSize فقط با carrier "
                          "می‌آید (D5)")
            prg = iscal(name, opts["PRGBundleSize"],
                        "PRGBundleSize")
            if prg not in (2, 4):
                err(name, "PRGBundleSize یکی از 2/4 است")
        interp = True
        if "Interpolation" in opts:
            t = text_arg(name, opts["Interpolation"],
                         "Interpolation").lower()
            if t not in ("on", "off"):
                err(name, "Interpolation یکی از on/off است")
            interp = t == "on"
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
        # 0 in AveragingWindow = SNR-determined in
        # MathWorks; here it resolves to no averaging
        # beyond CDM despreading (D5, documented limit)
        win_f = max(cdm[0] if cdm[0] % 2 else cdm[0] + 1,
                    avg[0], 1)
        win_t = max(cdm[1] if cdm[1] % 2 else cdm[1] + 1,
                    avg[1], 1)
        h = np.zeros((K, L, R, P), dtype=complex)
        resid_all = []
        for p in range(P):
            ref = ref_planes[p]
            mask = ref != 0
            if not np.any(mask):
                err(name, "نماد مرجع یافت نشد")
            for r in range(R):
                ls = np.zeros((K, L), dtype=complex)
                ls[mask] = rx[:, :, r][mask] / ref[mask]
                ls = average_ls(ls, mask, win_f, win_t)
                est = interp_grid(ls, mask) if interp \
                    else np.where(mask, ls, 0)
                h[:, :, r, p] = est
                resid = (rx[:, :, r][mask]
                         - est[mask] * ref[mask])
                resid_all.append((mask, np.abs(resid) ** 2))
        h_out = h[:, :, 0, 0] if R == 1 and P == 1 else \
            (h[:, :, :, 0] if P == 1 else h)
        if prg is None:
            nvar = float(np.mean(
                [np.mean(v) for _m, v in resid_all])) \
                if resid_all else 0.0
            info = struct({
                "AveragingWindow": np.array(
                    [[avg[0], avg[1]]], dtype=float),
                "NoiseVariance": one(nvar),
            })
            return multi_out(it, [h_out, one(nvar), info])
        nrb = K // 12
        nprg = int(math.ceil(nrb / prg))
        sums = np.zeros(nprg)
        counts = np.zeros(nprg)
        for mask, vals in resid_all:
            ks = np.where(mask)[0]
            grp = np.minimum(ks // (12 * prg), nprg - 1)
            np.add.at(sums, grp, vals)
            np.add.at(counts, grp, 1)
        nvar = np.where(counts > 0, sums / np.maximum(
            counts, 1), 0.0).reshape(-1, 1)
        info = struct({
            "AveragingWindow": np.tile(
                np.array([[avg[0], avg[1]]], dtype=float),
                (nprg, 1)),
            "NoiseVariance": nvar,
        })
        return multi_out(it, [h_out, nvar, info])

    # ---------- D6: timing estimation options ----------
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
        opts = {}
        if nv_start is not None:
            opts = nv(name, rest[nv_start:],
                      ["SampleRate", "CarrierFrequency",
                       "CyclicPrefix"])
            rest = rest[:nv_start]
        if carrier is None:
            err(name, "carrier لازم است")
        p = carrier_params(name, carrier)
        if "CarrierFrequency" in opts:
            cf = scalar(name, opts["CarrierFrequency"],
                        "CarrierFrequency")
            if cf != 0:
                err(name, "CarrierFrequency ناصفر ساخته نشده "
                          "است (D6)")
        if "CyclicPrefix" in opts:
            cp = text_arg(name, opts["CyclicPrefix"],
                          "CyclicPrefix").lower()
            if cp != p["CyclicPrefix"]:
                err(name, "CyclicPrefix با carrier ناهم‌خوان "
                          "است (D6)")
        sr = None
        if "SampleRate" in opts \
                and not is_empty(opts["SampleRate"]):
            sr = scalar(name, opts["SampleRate"],
                        "SampleRate")
            if sr <= 0:
                err(name, "SampleRate مثبت است")
        if len(rest) == 1:
            ref_grid = arr(name, rest[0], "refGrid", cx=True)
        elif len(rest) == 2:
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
        info = ofdm_info_calc(p["NSizeGrid"],
                              p["SubcarrierSpacing"],
                              p["CyclicPrefix"])
        ref_wave = modulate_grid(name, ref_grid, info,
                                 p["NSlot"])[:, 0]
        nominal = info["SampleRate"]
        if sr is not None and abs(sr - nominal) > 1:
            # resample the reference to the waveform rate
            # by FFT resampling; exact MathWorks filter
            # unverified (D6)
            n_new = int(round(len(ref_wave) * sr / nominal))
            if n_new < 1:
                err(name, "SampleRate بیش از حد کوچک است")
            spec = np.fft.fft(ref_wave)
            out_spec = np.zeros(n_new, dtype=complex)
            keep = min(len(ref_wave), n_new)
            half = keep // 2
            out_spec[:half] = spec[:half]
            out_spec[n_new - (keep - half):] = \
                spec[len(ref_wave) - (keep - half):]
            ref_wave = np.fft.ifft(out_spec) \
                * (n_new / len(ref_wave))
        rx = wave[:, 0]
        if len(rx) < len(ref_wave):
            err(name, "waveform از مرجع کوتاه‌تر است")
        corr = np.correlate(rx, ref_wave, mode="valid")
        mag = np.abs(corr)
        offset = int(np.argmax(mag))
        return multi_out(it, [one(offset),
                              mag.reshape(-1, 1)])

    # ---------- D8: nrTBS config syntax ----------
    def b_tbs(it, a):
        name = "nrTBS"
        if not a or type_of(a[0]) not in (
                "nrPDSCHConfig", "nrPUSCHConfig"):
            return call_orig(name, it, a)
        kind = type_of(a[0])
        if len(a) < 2 or len(a) > 4:
            err(name, "tbs = nrTBS(cfg,tcr,xOh,tbScaling)")
        d = a[0].data[0][0]
        # carrier sized to the BWP (or the PRB set span)
        nsize = fnum(d, "NSizeBWP", None)
        prb = fvec(d, "PRBSet", np.arange(52, dtype=float))
        if nsize is None:
            nsize = max(52, int(np.max(prb)) + 1) \
                if len(prb) else 52
        carrier = struct({
            "Type": "nrCarrierConfig",
            "NCellID": one(0),
            "SubcarrierSpacing": one(15),
            "CyclicPrefix": "normal",
            "NSizeGrid": one(int(nsize)),
            "NStartGrid": one(0),
            "NSlot": one(0),
        })
        # NREPerPRB from the (possibly D1/D3/D7-aware)
        # indices info of this lane
        idx_name = "nrPDSCHIndices" \
            if kind == "nrPDSCHConfig" else "nrPUSCHIndices"
        p = shared_params(idx_name, carrier, a[0], kind)
        if triggered(p):
            saved = it._nout_stack[-1] \
                if getattr(it, "_nout_stack", None) else 1
            try:
                if getattr(it, "_nout_stack", None):
                    it._nout_stack[-1] = 2
                res = indices_own(it, idx_name,
                                  [carrier, a[0]], kind)
            finally:
                if getattr(it, "_nout_stack", None):
                    it._nout_stack[-1] = saved
            info = res[1]
        else:
            saved = it._nout_stack[-1] \
                if getattr(it, "_nout_stack", None) else 1
            try:
                if getattr(it, "_nout_stack", None):
                    it._nout_stack[-1] = 2
                res = call_orig(idx_name, it, [carrier, a[0]])
            finally:
                if getattr(it, "_nout_stack", None):
                    it._nout_stack[-1] = saved
            info = res[1]
        nre = int(fnum(info.data[0][0], "NREPerPRB", 0))
        xoh = a[2] if len(a) >= 3 else one(0)
        scaling = one(1)
        if len(a) >= 4:
            if type_of(a[3]) == "nrCarrierConfig":
                err(name, "صورت carrier برای PUSCH درهم‌تافته "
                          "ساخته نشده است (D8)")
            scaling = a[3]
        return call_orig(name, it, [
            d.get("Modulation", "QPSK"),
            one(fnum(d, "NumLayers", 1)),
            one(len(prb)),
            one(nre),
            a[1], xoh, scaling])

    # ---------- D7: single-precision values ----------
    def b_symbol_modulate(it, a):
        name = "nrSymbolModulate"
        out = call_orig(name, it, a)
        opts = nv(name, a[2:], ["OutputDataType"]) \
            if len(a) > 2 else {}
        if "OutputDataType" in opts:
            dt = text_arg(name, opts["OutputDataType"],
                          "OutputDataType").lower()
            if dt == "single":
                v = np.asarray(out, dtype=complex)
                return (v.real.astype(np.float32)
                        + 1j * v.imag.astype(np.float32))
        return out

    def b_resource_grid(it, a):
        out = call_orig("nrResourceGrid", it, a)
        rest = list(a[1:])
        if rest and text_of(rest[0]) is None:
            rest = rest[1:]
        opts = nv("nrResourceGrid", rest,
                  ["OutputDataType"]) if rest else {}
        if "OutputDataType" in opts:
            dt = text_arg("nrResourceGrid",
                          opts["OutputDataType"],
                          "OutputDataType").lower()
            if dt == "single":
                return np.asarray(out, dtype=complex) \
                    .astype(np.complex64)
        return out

    # ---------- registration ----------
    override("nrPDSCHConfig",
             with_ptrs("nrPDSCHConfig", "nrPDSCHConfig"),
             "فیلد مستند PTRS افزوده شد (D7).")
    override("nrPUSCHConfig",
             with_ptrs("nrPUSCHConfig", "nrPUSCHConfig"),
             "فیلد مستند PTRS افزوده شد (D7).")
    override("nrPDSCHIndices",
             indices_override("nrPDSCHIndices",
                              "nrPDSCHConfig"),
             "موقعیت اضافی DM-RS و درهم‌بافی VRB و "
             "ReservedRE و PT-RS و خروجی سوم ptrsInd "
             "(D1/D2/D3/D7).", arity=(-1, 3))
    override("nrPUSCHIndices",
             indices_override("nrPUSCHIndices",
                              "nrPUSCHConfig"),
             "موقعیت اضافی DM-RS و PT-RS و خروجی سوم "
             "ptrsInd (D1/D7).", arity=(-1, 3))
    override("nrPDSCHDMRSIndices",
             dmrs_indices_override("nrPDSCHDMRSIndices",
                                   "nrPDSCHConfig"),
             "موقعیت اضافی DM-RS و درهم‌بافی VRB (D1/D2).")
    override("nrPUSCHDMRSIndices",
             dmrs_indices_override("nrPUSCHDMRSIndices",
                                   "nrPUSCHConfig"),
             "موقعیت اضافی DM-RS (D1).")
    override("nrOFDMInfo", b_ofdm_info,
             "Windowing پیش‌فرض EVM و گزینهٔ Windowing (D4).")
    override("nrOFDMModulate", b_ofdm_modulate,
             "پنجرهٔ کسینوس‌برافراشته و هم‌پوشانی با طول "
             "ثابت (D4).")
    override("nrOFDMDemodulate", b_ofdm_demodulate,
             "وارون پنجرهٔ هم‌پوشان و تصحیح فاز "
             "CyclicPrefixFraction (D4).")
    override("nrChannelEstimate", b_channel_estimate,
             "گزینه‌های CDMLengths و AveragingWindow و "
             "PRGBundleSize و Interpolation (D5).")
    override("nrTimingEstimate", b_timing_estimate,
             "گزینه‌های SampleRate و CyclicPrefix (D6).")
    override("nrTBS", b_tbs,
             "صورت nrTBS(cfg,tcr) (D8).")
    override("nrResourceGrid", b_resource_grid,
             "کلاس single برای OutputDataType='single' "
             "(D7).")
    override("nrSymbolModulate", b_symbol_modulate,
             "گردکردن float32 برای OutputDataType='single' "
             "(D7).")
    for kind in ("nrPDSCHPTRSConfig", "nrPUSCHPTRSConfig"):
        S[kind] = (
            b_ptrs_config(kind),
            f"cfg = {kind}()\n"
            "پارامترهای پیکربندی PT-RS.\n"
            f"مثال: p={kind}(); s=p.TimeDensity",
            (-1, 1), CAT)
    return S
