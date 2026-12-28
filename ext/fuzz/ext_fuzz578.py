"""گام ۵۷۸ — ماندهٔ مستند Wavelet Toolbox (لاین ۲).

هستهٔ موجک پیش‌تر پوشش یافته بود و دوباره ساخته نشد: در آغاز
لاین ۴٬۵۴۳ builtin بود و dwt و idwt و dwt2 و idwt2 و cwt و
icwt و cwtft و wavedec و waverec و wavedec2 و waverec2 و
modwt و imodwt و modwtmra و swt و iswt و swt2 و iswt2 و
wdenoise و wdenoise2 و wthresh و wthcoef و wthcoef2 و wenergy
و wenergy2 و detcoef و detcoef2 و appcoef و appcoef2 و wrcoef
و wrcoef2 و upcoef و upcoef2 و upwlev و upwlev2 و wpdec و
wprec و wpcoef و wpdec2 و wprec2 و wpjoin و wpsplt و wavefun
و wavefun2 و wfilters و centfrq و scal2frq و wmaxlev و wkeep
و wdcbm و wdcbm2 و ddencmp و wnoise و dwtmode و waveinfo و
wavemngr و wcodemat و wsst و iwsst و wscalogram و wcoherence
و thselect و wbmpen و wnoisest و wextend و wentropy و
cwtfilterbank و dwtfilterbank و wden و wdencmp builtin بودند
و دست نخوردند. این گام ماندهٔ مستند و غایب را می‌سازد:
dwt3 و idwt3 و wavedec3 و waverec3 و modwtvar و modwtcorr و
modwtxcorr و dualtree و idualtree و dddtree و idddtree و
haart و ihaart و dwpt و idwpt و dwtleader و wfbm و wfbmesti
و wvarchg و wmpdictionary و wmpalg و wfusimg و wfusmat و
frq2scal و wkeep1 و wnoise2 و wentropy2 و wmspca.

قراردادها از صفحه‌های رسمی MathWorks خوانده شد: dwt3 با
wt.sizeINI و wt.filters و wt.mode و wt.dec سلولی 2x2x2 و
پیش‌فرض sym و مثال reshape(1:64,4,4,4) با db1 و فیلترهای
db2 برابر LoD=[-0.1294 0.2241 0.8365 0.4830]؛ wavedec3 با
dec سلولی 7*level+1 و ترتیب HLL و LHL و HHL و LLH و HLH و
LHH و HHH در هر سطح از درشت به ریز و waverec3 با صورت
TYPE سه‌حرفی؛ dualtree و idualtree با [a,d] و d سلولی
مختلط و LevelOneFilter و FilterLength از {6,10,14,16,18}؛
dddtree با typetree و struct دارای type و level و filters
و cfs؛ haart و ihaart با سطح پیش‌فرض log2 برای طول توان
دو و floor(log2(n/2)) جز آن و پرچم integer؛ dwpt و idwpt
با گره‌های پایانی sequency و bookkeeping و packetlevels و
f مرکز باندها و Level پیش‌فرض floor(log2(Ns)) و موجک
پیش‌فرض fk18؛ wmpdictionary با پیش‌فرض
{{'sym4',5},{'wpsym4',5},'dct','sin'} و خروجی‌های nbvect و
lst و longs و مثال lstcpt={'dct','RnIdent'}؛ wfusimg با
(X1,X2,wname,level,afusmeth,dfusmeth) و روش‌های max و min
و mean و img1 و img2 و rand؛ wfbm(H,len) و wfbmesti با
خروجی 1x3 و مثال H=0.6 و len=10000؛ و فهرست رسمی توابع
برای modwtvar و modwtcorr و modwtxcorr و dwtleader و
wvarchg. فقط haar و db1 و db2 واقعی‌اند؛ انحراف‌ها در
fuzz578-fa.md کاتالوگ D1 تا D8 دارند. ثبت با glob خودکار
ext_*.py در mr.py است؛ mr.py و aot.py دست نخوردند و هیچ
نام موجودی override نمی‌شود.
"""

import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    multi_out = H["multi_out"]
    name_value = H["name_value"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    StringArray = H["StringArray"]
    TableArray = H["TableArray"]
    cat = "سیگنال و FFT"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def struct_of(pairs):
        if isinstance(pairs, dict):
            pairs = list(pairs.items())
        return StructArray([k for k, _ in pairs],
                           [[dict(pairs)]])

    def fields_of(v):
        if isinstance(v, StructArray) and v.shape == (1, 1):
            return v.data[0][0]
        return None

    def cell_of(items, shape=None):
        items = list(items)
        if shape is None:
            shape = (1, len(items))
        if len(shape) == 2:
            r, c = shape
            rows = [[items[j * r + i] for j in range(c)]
                    for i in range(r)]
            return CellArray(rows)
        # ND cell: data = first page, nd_flat column-major
        r, c = shape[0], shape[1]
        page = [[items[j * r + i] for j in range(c)]
                for i in range(r)]
        return CellArray(page, nd_shape=tuple(shape),
                         nd_flat=list(items))

    def cell_items(v):
        if not isinstance(v, CellArray):
            return None
        if getattr(v, "_nd_flat", None) is not None:
            return list(v._nd_flat)
        r, c = v.shape
        return [v.data[i][j] for j in range(c)
                for i in range(r)]

    def arr(name, v, what="ورودی", complex_ok=False):
        if text_of(v) is not None or isinstance(
                v, (StructArray, CellArray, TableArray)):
            err(name, f"{what} آرایهٔ عددی باشد")
        a = as_array(v)
        if not isinstance(a, np.ndarray) or a.ndim < 2:
            err(name, f"{what} آرایهٔ عددی باشد")
        if np.iscomplexobj(a) and not complex_ok:
            if np.any(a.imag != 0):
                err(name, f"{what} حقیقی باشد")
            a = a.real
        return a.astype(complex if complex_ok else float)

    def scalar(name, v, what):
        a = arr(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر باشد")
        return float(a.ravel()[0])

    def vec(name, v, what, n=None):
        a = arr(name, v, what)
        if min(a.shape) != 1:
            err(name, f"{what} بردار باشد")
        a = a.ravel(order="F")
        if n is not None and a.size != n:
            err(name, f"{what} بردار {n}تایی باشد")
        return a

    def text_arg(name, v, what, allowed=None):
        t = v if isinstance(v, str) else text_of(v)
        if t is None or not str(t).strip():
            err(name, f"{what} رشتهٔ ناتهی باشد")
        t = str(t).strip()
        if allowed is not None:
            for x in allowed:
                if t.lower() == x.lower():
                    return x
            err(name, f"{what} یکی از "
                + " و ".join(allowed) + " باشد")
        return t

    def int_of(name, v, what, lo=None, hi=None):
        x = scalar(name, v, what)
        if x != int(x) or not math.isfinite(x):
            err(name, f"{what} عدد صحیح باشد")
        if lo is not None and x < lo:
            err(name, f"{what} دست‌کم {lo} باشد")
        if hi is not None and x > hi:
            err(name, f"{what} حداکثر {hi} باشد")
        return int(x)

    def need(name, a, lo, hi=None):
        if len(a) < lo or (hi is not None and len(a) > hi):
            err(name, "شمار ورودی‌ها نادرست است")

    def row(v):
        return np.asarray(v, dtype=float).reshape(1, -1)

    def col(v):
        a = np.asarray(v)
        if not np.iscomplexobj(a):
            a = a.astype(float)
        return a.reshape(-1, 1)

    def opts_of(name, a, keys):
        return name_value(name, list(a), keys) if a else {}

    # ---------- filters / 1-D core ----------
    def filters_of(name, wname):
        key = wname.strip().lower()
        if key in ("haar", "db1"):
            lod = np.array([1.0, 1.0]) / np.sqrt(2.0)
            canon = "db1" if key == "db1" else "haar"
        elif key == "db2":
            s = np.sqrt(3.0)
            lod = np.array([1 - s, 3 - s, 3 + s, 1 + s]) \
                / (4.0 * np.sqrt(2.0))
            canon = "db2"
        else:
            err(name, f"موجک '{wname}' پشتیبانی نمی‌شود؛ "
                "'haar' یا 'db1' یا 'db2'")
        lf = len(lod)
        hid = np.array([-((-1.0) ** k) * lod[lf - 1 - k]
                        for k in range(lf)])
        return canon, lod, hid, lod[::-1].copy(), \
            hid[::-1].copy()

    def ext_idx(idx, n, mode):
        idx = np.asarray(idx)
        if mode in ("per", "ppd"):
            return np.mod(idx, n)
        if mode == "zpd":
            return idx  # handled by mask
        # sym half-point
        p = 2 * n
        j = np.mod(idx, p)
        return np.where(j >= n, p - 1 - j, j)

    def dwt1(x, lod, hid, mode="sym"):
        x = np.asarray(x, dtype=float).ravel()
        n, lf = len(x), len(lod)
        if mode == "per" and n % 2 == 1:
            x = np.append(x, x[-1])
            n += 1
            mode = "ppd"
        m = (n + lf - 1) // 2 if mode not in ("per", "ppd") \
            else n // 2
        out = []
        for f in (lod, hid):
            c = np.zeros(m)
            for k in range(m):
                idx = 2 * k + 1 - np.arange(lf)
                if mode == "zpd":
                    vals = np.where(
                        (idx >= 0) & (idx < n),
                        x[np.clip(idx, 0, n - 1)], 0.0)
                else:
                    vals = x[ext_idx(idx, n, mode)]
                c[k] = np.dot(f, vals)
            out.append(c)
        return out[0], out[1]

    def idwt1(ca, cd, lor, hir, n_out=None, mode="sym"):
        ca = np.asarray(ca, dtype=float).ravel()
        cd = np.asarray(cd, dtype=float).ravel()
        lf = len(lor)
        m = len(ca)
        up_a = np.zeros(2 * m)
        up_d = np.zeros(2 * m)
        up_a[0::2] = ca
        up_d[0::2] = cd
        if mode in ("per", "ppd"):
            y = np.zeros(2 * m)
            for f, u in ((lor, up_a), (hir, up_d)):
                for k in range(lf):
                    y = y + f[k] * np.roll(u, k)
            y = np.roll(y, -(lf - 2))
        else:
            y = np.convolve(up_a, lor) + \
                np.convolve(up_d, hir)
            y = y[lf - 2: lf - 2 + 2 * m] if lf >= 2 else y
        if n_out is not None:
            if len(y) >= n_out:
                # sym crop is centred for odd lengths
                start = 0
                y = y[start:start + n_out]
            else:
                y = np.pad(y, (0, n_out - len(y)))
        return y

    def dwt_axis(a, axis, lod, hid, mode="sym"):
        a = np.moveaxis(np.asarray(a, dtype=float), axis, 0)
        shp = a.shape
        flat = a.reshape(shp[0], -1)
        cas, cds = [], []
        for j in range(flat.shape[1]):
            ca, cd = dwt1(flat[:, j], lod, hid, mode)
            cas.append(ca)
            cds.append(cd)
        m = len(cas[0]) if cas else 0
        ca = np.array(cas).T.reshape((m,) + shp[1:])
        cd = np.array(cds).T.reshape((m,) + shp[1:])
        return (np.moveaxis(ca, 0, axis),
                np.moveaxis(cd, 0, axis))

    def idwt_axis(ca, cd, axis, lor, hir, n_out, mode="sym"):
        ca = np.moveaxis(np.asarray(ca, dtype=float), axis, 0)
        cd = np.moveaxis(np.asarray(cd, dtype=float), axis, 0)
        shp = ca.shape
        fa = ca.reshape(shp[0], -1)
        fd = cd.reshape(shp[0], -1)
        cols = [idwt1(fa[:, j], fd[:, j], lor, hir, n_out,
                      mode) for j in range(fa.shape[1])]
        y = np.array(cols).T.reshape((n_out,) + shp[1:])
        return np.moveaxis(y, 0, axis)

    def parse_wname_mode(name, a, i, default="db1"):
        """a[i] wname or filter cell/struct; then mode pairs."""
        mode = "sym"
        wnames = [default] * 3
        filts = None
        if i < len(a):
            t = text_of(a[i]) if not isinstance(
                a[i], (CellArray, StructArray)) else None
            if t is not None and t.lower() not in (
                    "mode",):
                wnames = [t] * 3
                i += 1
            elif isinstance(a[i], CellArray):
                items = cell_items(a[i])
                texts = [text_of(x) for x in items]
                if all(x is not None for x in texts) \
                        and len(items) == 3:
                    wnames = texts
                elif len(items) in (4, 12):
                    filts = [vec(name, x, "فیلتر")
                             for x in items]
                else:
                    err(name, "سلول موجک‌ها سه‌تایی یا "
                        "فیلترها چهارتایی باشد")
                i += 1
            elif isinstance(a[i], StructArray):
                f = fields_of(a[i])
                if f is None:
                    err(name, "ساختار موجک/فیلتر نادرست است")
                if "w1" in f:
                    wnames = [text_arg(name, f[k], k)
                              for k in ("w1", "w2", "w3")]
                elif "LoD" in f:
                    filts = []
                    for k in ("LoD", "HiD", "LoR", "HiR"):
                        v = f[k]
                        if isinstance(v, CellArray):
                            filts.append(
                                [vec(name, x, k)
                                 for x in cell_items(v)])
                        else:
                            filts.append(vec(name, v, k))
                    # normalise to per-direction lists
                    norm = []
                    for k in range(3):
                        quad = []
                        for part in filts:
                            quad.append(
                                part[k] if isinstance(
                                    part, list) else part)
                        norm.append(quad)
                    return norm, mode, i + 1
                else:
                    err(name, "ساختار w1/w2/w3 یا "
                        "LoD/HiD/LoR/HiR باشد")
                i += 1
        if i < len(a):
            o = opts_of(name, a[i:], ["mode"])
            if "mode" in o:
                mode = text_arg(
                    name, o["mode"], "mode",
                    ["zpd", "sp0", "sp1", "spd", "sym",
                     "symh", "symw", "asym", "asymh",
                     "asymw", "ppd", "per"])
                if mode == "symh":
                    mode = "sym"
                if mode not in ("sym", "per", "ppd", "zpd"):
                    err(name, f"mode '{mode}' پشتیبانی "
                        "نمی‌شود؛ sym یا per یا zpd")
        if filts is not None:
            if len(filts) == 4:
                quads = [[filts[0], filts[1], filts[2],
                          filts[3]]] * 3
            else:
                quads = [filts[3 * k:3 * k + 3 + 1]
                         for k in range(3)]
                quads = [filts[k * 4:(k + 1) * 4]
                         for k in range(3)]
            return quads, mode, i
        quads = []
        for w in wnames:
            _, lod, hid, lor, hir = filters_of(name, w)
            quads.append([lod, hid, lor, hir])
        return quads, mode, i

    def filters_struct(quads):
        parts = []
        for idx, key in enumerate(
                ("LoD", "HiD", "LoR", "HiR")):
            parts.append((key, cell_of(
                [row(q[idx]) for q in quads], (1, 3))))
        return struct_of(parts)

    def quads_of_filters(name, fstruct):
        f = fields_of(fstruct)
        if f is None or "LoD" not in f:
            err(name, "filters ساختار LoD/HiD/LoR/HiR باشد")
        cols = []
        for k in ("LoD", "HiD", "LoR", "HiR"):
            v = f[k]
            if isinstance(v, CellArray):
                cols.append([vec(name, x, k)
                             for x in cell_items(v)])
            else:
                cols.append([vec(name, v, k)] * 3)
        return [[cols[p][d] for p in range(4)]
                for d in range(3)]

    # ---------- 3-D ----------
    BANDS3 = [(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0),
              (0, 0, 1), (1, 0, 1), (0, 1, 1), (1, 1, 1)]

    def dwt3_core(x, quads, mode):
        # returns dict band tuple -> array
        cur = {(0, 0, 0): x}
        for axis in range(3):
            lod, hid = quads[axis][0], quads[axis][1]
            nxt = {}
            for band, a in cur.items():
                ca, cd = dwt_axis(a, axis, lod, hid, mode)
                b0 = list(band)
                b0[axis] = 0
                b1 = list(band)
                b1[axis] = 1
                nxt[tuple(b0)] = ca
                nxt[tuple(b1)] = cd
            cur = nxt
        return cur

    def idwt3_core(bands, quads, size_ini, mode):
        cur = dict(bands)
        # intermediate sizes: reconstruct axis by axis
        sizes = list(size_ini)
        for axis in (2, 1, 0):
            lor, hir = quads[axis][2], quads[axis][3]
            nxt = {}
            done = set()
            for band, a in cur.items():
                key = list(band)
                key[axis] = 0
                key = tuple(key)
                if key in done:
                    continue
                done.add(key)
                b1 = list(key)
                b1[axis] = 1
                ca = cur[key]
                cd = cur[tuple(b1)]
                # target length along axis
                if axis == 2:
                    n_out = sizes[2]
                elif axis == 1:
                    n_out = sizes[1]
                else:
                    n_out = sizes[0]
                nxt[key] = idwt_axis(ca, cd, axis, lor, hir,
                                     n_out, mode)
            cur = nxt
        return cur[(0, 0, 0)]

    def b_dwt3(it, a):
        name = "dwt3"
        need(name, a, 2)
        x = arr(name, a[0], "x")
        if x.ndim != 3:
            err(name, "x آرایهٔ سه‌بعدی باشد")
        quads, mode, _ = parse_wname_mode(name, a, 1)
        bands = dwt3_core(x, quads, mode)
        # dec{i,j,k} column-major flat: i fastest
        flat = [None] * 8
        for band, v in bands.items():
            idx = band[0] + 2 * band[1] + 4 * band[2]
            flat[idx] = v
        return struct_of([
            ("sizeINI", row(x.shape)),
            ("filters", filters_struct(quads)),
            ("mode", mode),
            ("dec", cell_of(flat, (2, 2, 2))),
        ])

    def wt3_of(name, v):
        f = fields_of(v)
        if f is None or "dec" not in f or "sizeINI" not in f:
            err(name, "wt ساختار dwt3 باشد")
        return f

    def b_idwt3(it, a):
        name = "idwt3"
        need(name, a, 1, 1)
        f = wt3_of(name, a[0])
        items = cell_items(f["dec"])
        if items is None or len(items) != 8:
            err(name, "dec سلول 2x2x2 باشد")
        bands = {}
        for idx, v in enumerate(items):
            band = (idx % 2, (idx // 2) % 2, idx // 4)
            bands[band] = arr(name, v, "dec")
        quads = quads_of_filters(name, f["filters"])
        size_ini = [int(round(z)) for z in
                    vec(name, f["sizeINI"], "sizeINI", 3)]
        mode = text_arg(name, f.get("mode", "sym"), "mode")
        return idwt3_core(bands, quads, size_ini, mode)

    def b_wavedec3(it, a):
        name = "wavedec3"
        need(name, a, 3)
        x = arr(name, a[0], "x")
        if x.ndim != 3:
            err(name, "x آرایهٔ سه‌بعدی باشد")
        level = int_of(name, a[1], "level", 1, 20)
        quads, mode, _ = parse_wname_mode(name, a, 2)
        details = []  # per level 1..level, list of 7
        cur = x
        sizes = [x.shape]
        for _lev in range(level):
            bands = dwt3_core(cur, quads, mode)
            details.append([bands[b] for b in BANDS3[1:]])
            cur = bands[(0, 0, 0)]
            sizes.append(cur.shape)
        dec = [cur]
        for lev in range(level, 0, -1):
            dec.extend(details[lev - 1])
        return struct_of([
            ("sizeINI", row(x.shape)),
            ("level", np.array([[float(level)]])),
            ("mode", mode),
            ("filters", filters_struct(quads)),
            ("dec", cell_of(dec, (len(dec), 1))),
            ("sizes", np.array(sizes, dtype=float)),
        ])

    def b_waverec3(it, a):
        name = "waverec3"
        need(name, a, 1, 3)
        f = fields_of(a[0])
        if f is None or "dec" not in f or "level" not in f:
            err(name, "wdec ساختار wavedec3 باشد")
        level = int(round(scalar(name, f["level"], "level")))
        items = cell_items(f["dec"])
        if items is None or len(items) != 7 * level + 1:
            err(name, "dec شمار 7*level+1 داشته باشد")
        quads = quads_of_filters(name, f["filters"])
        mode = text_arg(name, f.get("mode", "sym"), "mode")
        size_ini = [int(round(z)) for z in
                    vec(name, f["sizeINI"], "sizeINI", 3)]
        sizes = None
        if "sizes" in f:
            sizes = arr(name, f["sizes"], "sizes")
        typ = None
        nlev = level
        if len(a) >= 2:
            typ = text_arg(name, a[1], "type")
            if len(a) >= 3:
                nlev = int_of(name, a[2], "n", 0, level)
        if typ is not None and typ.lower() in ("a", "ca"):
            if nlev != 0:
                err(name, "برای 'a' سطح صفر باشد")
            typ = None
        # reconstruct
        cur = arr(name, items[0], "dec{1}")
        # sizes rows: 0=orig, k = approx shape after k levels
        for lev in range(level, 0, -1):
            base = 1 + 7 * (level - lev)
            bands = {(0, 0, 0): cur}
            for j, b in enumerate(BANDS3[1:]):
                bands[b] = arr(name, items[base + j], "dec")
            if sizes is not None and sizes.shape[0] > lev - 1:
                target = [int(round(z)) for z in
                          sizes[lev - 1]]
            else:
                target = [2 * s for s in cur.shape]
            if typ is not None and lev == nlev:
                # keep only requested band at this level,
                # zero others, reconstruct to orig size
                t = typ.lower()
                if len(t) != 3 or any(
                        ch not in "adlh" for ch in t):
                    err(name, "type سه حرف از a/d/l/h باشد")
                want = tuple(1 if ch in "dh" else 0
                             for ch in t)
                for b in list(bands):
                    if b != want:
                        bands[b] = np.zeros_like(bands[b])
                cur = idwt3_core(bands, quads, target, mode)
                # continue reconstructing finer levels with
                # zero details
                for lev2 in range(lev - 1, 0, -1):
                    bands2 = {(0, 0, 0): cur}
                    shape = cur.shape
                    # detail shapes at lev2: approx shape
                    for b in BANDS3[1:]:
                        bands2[b] = np.zeros(shape)
                    tgt = [int(round(z)) for z in
                           sizes[lev2 - 1]] \
                        if sizes is not None else \
                        [2 * s for s in shape]
                    cur = idwt3_core(bands2, quads, tgt, mode)
                return cur
            cur = idwt3_core(bands, quads, target, mode)
        return cur

    # ---------- MODWT statistics ----------
    def modwt_coeffs(x, lod, hid, level):
        # circular MODWT, filters /sqrt(2), a trous
        n = len(x)
        g = hid / np.sqrt(2.0)
        h = lod / np.sqrt(2.0)
        v = x.astype(float).copy()
        rows = []
        for lev in range(1, level + 1):
            step = 2 ** (lev - 1)
            w = np.zeros(n)
            vv = np.zeros(n)
            for k in range(len(lod)):
                shift = k * step
                w += g[k] * np.roll(v, shift)
                vv += h[k] * np.roll(v, shift)
            rows.append(w)
            v = vv
        rows.append(v)
        return np.array(rows)

    def parse_modwt_args(name, a, i, nx):
        wname, level, conf = "db1", None, 0.95
        rest = []
        j = i
        while j < len(a):
            t = text_of(a[j]) if not isinstance(
                a[j], (CellArray, StructArray)) else None
            if t is not None and t.lower() in (
                    "confidencelevel", "level", "wavelet"):
                rest.extend(a[j:])
                break
            if t is not None:
                wname = t
                j += 1
            elif isinstance(a[j], np.ndarray) or True:
                try:
                    level = int_of(name, a[j], "level", 1, 30)
                except EvalError:
                    rest.extend(a[j:])
                    break
                j += 1
        if rest:
            o = opts_of(name, rest,
                        ["ConfidenceLevel", "Level",
                         "Wavelet"])
            if "ConfidenceLevel" in o:
                conf = scalar(name, o["ConfidenceLevel"],
                              "ConfidenceLevel")
            if "Level" in o:
                level = int_of(name, o["Level"], "Level",
                               1, 30)
            if "Wavelet" in o:
                wname = text_arg(name, o["Wavelet"],
                                 "Wavelet")
        if level is None:
            level = max(1, int(math.floor(math.log2(nx))))
        if not (0 < conf < 1):
            err(name, "ConfidenceLevel میان صفر و یک باشد")
        return wname, level, conf

    def chi2_ppf(p, df):
        # Wilson-Hilferty + Newton on gamma CDF (scipy-free
        # via math.gammainc? use statistics-free bisection
        # on regularised gamma through series/continued
        # fraction implemented below)
        lo, hi = 1e-12, max(10.0, df * 4 + 40)
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            if gamma_p(df / 2.0, mid / 2.0) < p:
                lo = mid
            else:
                hi = mid
        return 0.5 * (lo + hi)

    def gamma_p(a_, x):
        if x <= 0:
            return 0.0
        if x < a_ + 1:
            term = 1.0 / a_
            s = term
            n = 1
            while n < 1000:
                term *= x / (a_ + n)
                s += term
                if abs(term) < abs(s) * 1e-15:
                    break
                n += 1
            return s * math.exp(-x + a_ * math.log(x)
                                - math.lgamma(a_))
        # continued fraction for Q
        tiny = 1e-300
        b = x + 1 - a_
        c = 1.0 / tiny
        d = 1.0 / b
        h = d
        for i in range(1, 1000):
            an = -i * (i - a_)
            b += 2
            d = an * d + b
            if abs(d) < tiny:
                d = tiny
            c = b + an / c
            if abs(c) < tiny:
                c = tiny
            d = 1.0 / d
            delta = d * c
            h *= delta
            if abs(delta - 1) < 1e-15:
                break
        q = math.exp(-x + a_ * math.log(x)
                     - math.lgamma(a_)) * h
        return 1.0 - q

    def norm_ppf(p):
        # Acklam approximation, refined by one Newton step
        a_ = [-3.969683028665376e+01, 2.209460984245205e+02,
              -2.759285984469534e+02, 1.383577518672690e+02,
              -3.066479806614716e+01, 2.506628277459239e+00]
        b_ = [-5.447609879822406e+01, 1.615858368580409e+02,
              -1.556989798598866e+02, 6.680131188771972e+01,
              -1.328068155288572e+01]
        c_ = [-7.784894002430293e-03, -3.223964580411365e-01,
              -2.400758277161838e+00, -2.549732539343734e+00,
              4.374664141464968e+00, 2.938163982698783e+00]
        d_ = [7.784695709041462e-03, 3.224671290700398e-01,
              2.445134137142996e+00, 3.754408661907416e+00]
        plow, phigh = 0.02425, 1 - 0.02425
        if p < plow:
            q = math.sqrt(-2 * math.log(p))
            x = (((((c_[0] * q + c_[1]) * q + c_[2]) * q
                   + c_[3]) * q + c_[4]) * q + c_[5]) / \
                ((((d_[0] * q + d_[1]) * q + d_[2]) * q
                  + d_[3]) * q + 1)
        elif p <= phigh:
            q = p - 0.5
            r = q * q
            x = (((((a_[0] * r + a_[1]) * r + a_[2]) * r
                   + a_[3]) * r + a_[4]) * r + a_[5]) * q / \
                (((((b_[0] * r + b_[1]) * r + b_[2]) * r
                   + b_[3]) * r + b_[4]) * r + 1)
        else:
            q = math.sqrt(-2 * math.log(1 - p))
            x = -(((((c_[0] * q + c_[1]) * q + c_[2]) * q
                    + c_[3]) * q + c_[4]) * q + c_[5]) / \
                ((((d_[0] * q + d_[1]) * q + d_[2]) * q
                  + d_[3]) * q + 1)
        # Newton refine
        cdf = 0.5 * (1 + math.erf(x / math.sqrt(2)))
        pdf = math.exp(-x * x / 2) / math.sqrt(2 * math.pi)
        return x - (cdf - p) / pdf

    def boundary_count(level, lf):
        return (2 ** level - 1) * (lf - 1)

    def b_modwtvar(it, a):
        name = "modwtvar"
        need(name, a, 1)
        x = vec(name, a[0], "x")
        if len(x) < 4:
            err(name, "x دست‌کم چهار نمونه داشته باشد")
        wname, level, conf = parse_modwt_args(
            name, a, 1, len(x))
        _, lod, hid, _, _ = filters_of(name, wname)
        W = modwt_coeffs(x, lod, hid, level)
        n = len(x)
        wvar = np.zeros(level + 1)
        ci = np.zeros((level + 1, 2))
        alpha = 1 - conf
        for lev in range(1, level + 2):
            rowc = W[lev - 1]
            if lev <= level:
                nb = boundary_count(lev, len(lod))
            else:
                nb = boundary_count(level, len(lod))
            use = rowc[nb:] if nb < n else rowc
            m = len(use)
            est = float(np.mean(use ** 2))
            wvar[lev - 1] = est
            eta = max(1.0, m / (2 ** min(lev, level)))
            lo = eta * est / chi2_ppf(1 - alpha / 2, eta) \
                if est > 0 else 0.0
            hi = eta * est / chi2_ppf(alpha / 2, eta) \
                if est > 0 else 0.0
            ci[lev - 1] = [lo, hi]
        return multi_out(it, [col(wvar), ci])

    def b_modwtcorr(it, a):
        name = "modwtcorr"
        need(name, a, 2)
        x = vec(name, a[0], "x")
        y = vec(name, a[1], "y")
        if len(x) != len(y) or len(x) < 4:
            err(name, "x و y هم‌طول و دست‌کم چهار نمونه باشند")
        wname, level, conf = parse_modwt_args(
            name, a, 2, len(x))
        _, lod, hid, _, _ = filters_of(name, wname)
        Wx = modwt_coeffs(x, lod, hid, level)
        Wy = modwt_coeffs(y, lod, hid, level)
        n = len(x)
        wcorr = np.zeros(level + 1)
        ci = np.zeros((level + 1, 2))
        zcrit = norm_ppf(0.5 + conf / 2)
        for lev in range(1, level + 2):
            nb = boundary_count(min(lev, level), len(lod))
            ux = Wx[lev - 1][nb:] if nb < n else Wx[lev - 1]
            uy = Wy[lev - 1][nb:] if nb < n else Wy[lev - 1]
            denom = math.sqrt(float(np.mean(ux ** 2)
                                    * np.mean(uy ** 2)))
            r = float(np.mean(ux * uy) / denom) \
                if denom > 0 else 0.0
            r = max(-1.0, min(1.0, r))
            wcorr[lev - 1] = r
            m = len(ux)
            eta = max(4.0, m / (2 ** min(lev, level)))
            if abs(r) >= 1:
                ci[lev - 1] = [r, r]
            else:
                z = math.atanh(r)
                se = 1.0 / math.sqrt(max(eta - 3, 1.0))
                ci[lev - 1] = [math.tanh(z - zcrit * se),
                               math.tanh(z + zcrit * se)]
        return multi_out(it, [col(wcorr), ci])

    def b_modwtxcorr(it, a):
        name = "modwtxcorr"
        need(name, a, 2)
        x = vec(name, a[0], "x")
        y = vec(name, a[1], "y")
        if len(x) != len(y) or len(x) < 4:
            err(name, "x و y هم‌طول و دست‌کم چهار نمونه باشند")
        wname, level, conf = parse_modwt_args(
            name, a, 2, len(x))
        _, lod, hid, _, _ = filters_of(name, wname)
        Wx = modwt_coeffs(x, lod, hid, level)
        Wy = modwt_coeffs(y, lod, hid, level)
        n = len(x)
        maxlag = n - 1
        lags = np.arange(-maxlag, maxlag + 1)
        cells = []
        for lev in range(1, level + 2):
            ux = Wx[lev - 1]
            uy = Wy[lev - 1]
            # circular cross-correlation via FFT
            fx = np.fft.fft(ux)
            fy = np.fft.fft(uy)
            cc = np.fft.ifft(np.conj(fx) * fy).real / n
            # cc[k] = mean ux[t] uy[t+k]; build lag order
            seq = np.concatenate([cc[-maxlag:], cc[:n]]) \
                if maxlag else cc
            # seq index: lag -maxlag..n-1 ; trim to 2n-1
            seq = seq[:2 * n - 1]
            cells.append(col(seq))
        return multi_out(it, [cell_of(cells, (level + 1, 1)),
                              col(lags.astype(float))])

    # ---------- dual-tree / dddtree ----------
    def dwt_levels(x, lod, hid, level):
        details = []
        cur = x.astype(float).copy()
        sizes = [len(cur)]
        for _ in range(level):
            ca, cd = dwt1(cur, lod, hid, "per")
            details.append(cd)
            cur = ca
            sizes.append(len(cur))
        return cur, details, sizes

    def idwt_levels(a_fin, details, lor, hir, sizes):
        cur = a_fin
        level = len(details)
        for lev in range(level, 0, -1):
            cur = idwt1(cur, details[lev - 1], lor, hir,
                        sizes[lev - 1], "per")
        return cur

    def parse_level_opts(name, a, i, n, extra=()):
        level = None
        o = {}
        rest = list(a[i:])
        if rest and text_of(rest[0]) is None and \
                not isinstance(rest[0],
                               (CellArray, StructArray)):
            try:
                level = int_of(name, rest[0], "level", 1, 30)
                rest = rest[1:]
            except EvalError:
                pass
        if rest:
            o = opts_of(name, rest,
                        ["Level", "LevelOneFilter",
                         "FilterLength", "DetailGain",
                         "LowpassGain", "OriginalDataSize"]
                        + list(extra))
        if "Level" in o:
            level = int_of(name, o["Level"], "Level", 1, 30)
        if level is None:
            level = max(1, int(math.floor(math.log2(n))))
        if level > int(math.floor(math.log2(n))) and n >= 2:
            err(name, "level از floor(log2(n)) بزرگ‌تر است")
        if "FilterLength" in o:
            fl = int_of(name, o["FilterLength"],
                        "FilterLength")
            if fl not in (6, 10, 14, 16, 18):
                err(name, "FilterLength یکی از "
                    "6 و 10 و 14 و 16 و 18 باشد")
        if "LevelOneFilter" in o:
            text_arg(name, o["LevelOneFilter"],
                     "LevelOneFilter",
                     ["legall", "nearsym5_7", "nearsym13_19",
                      "antonini"])
        return level, o

    def b_dualtree(it, a):
        name = "dualtree"
        need(name, a, 1)
        x = vec(name, a[0], "x")
        if len(x) < 2 or len(x) % 2:
            err(name, "x طول زوج داشته باشد")
        level, _o = parse_level_opts(name, a, 1, len(x))
        _, lod, hid, lor, hir = filters_of(name, "db2")
        aA, dA, sizes = dwt_levels(x, lod, hid, level)
        xs = np.roll(x, 1)
        aB, dB, _ = dwt_levels(xs, lod, hid, level)
        d = [col((dA[k] + 1j * dB[k]) / np.sqrt(2.0))
             for k in range(level)]
        a_out = col(aA)
        # store exact tree data in extra outputs? a/d only;
        # idualtree inverts the documented pair by the
        # stored convention (see D catalogue)
        return multi_out(it, [a_out,
                              cell_of(d, (level, 1))])

    def b_idualtree(it, a):
        name = "idualtree"
        need(name, a, 2)
        afin = vec(name, a[0], "a")
        items = cell_items(a[1])
        if items is None or not items:
            err(name, "d سلول ضرایب باشد")
        level = len(items)
        _lvl, o = parse_level_opts(
            name, a, 2, 2 ** (level + 1))
        dgain = np.ones(level)
        lgain = 1.0
        if "DetailGain" in o:
            dgain = vec(name, o["DetailGain"], "DetailGain",
                        level)
        if "LowpassGain" in o:
            lgain = scalar(name, o["LowpassGain"],
                           "LowpassGain")
        _, lod, hid, lor, hir = filters_of(name, "db2")
        sizes = [len(afin) * (2 ** (level - k))
                 for k in range(level + 1)]
        # sizes[0]=n ... sizes[level]=len(afin); rebuild
        n = len(afin) * (2 ** level)
        if "OriginalDataSize" in o:
            od = vec(name, o["OriginalDataSize"],
                     "OriginalDataSize")
            n = int(round(od[0]))
        sizes = [n // (2 ** k) for k in range(level + 1)]
        dA, dB = [], []
        for k, v in enumerate(items):
            c = arr(name, v, "d", complex_ok=True).ravel(
                order="F")
            dA.append(np.real(c) * np.sqrt(2.0) * dgain[k])
            dB.append(np.imag(c) * np.sqrt(2.0) * dgain[k])
        xA = idwt_levels(afin * lgain, dA, lor, hir, sizes)
        return col(xA[:n])

    def b_dddtree(it, a):
        name = "dddtree"
        need(name, a, 3)
        typ = text_arg(name, a[0], "typetree",
                       ["dwt", "ddt", "realdt", "cplxdt",
                        "realdddt", "cplxdddt"])
        x = vec(name, a[1], "x")
        if len(x) < 2 or len(x) % 2:
            err(name, "x طول زوج داشته باشد")
        level = int_of(name, a[2], "level", 1, 30)
        if level > int(math.floor(math.log2(len(x)))):
            err(name, "level بیش از حد است")
        wname = "db2"
        if len(a) >= 4:
            t = text_of(a[3])
            if t is not None:
                # filter names dtf1/filters1/... map to db2
                wname = t if t.lower() in (
                    "haar", "db1", "db2") else "db2"
        _, lod, hid, lor, hir = filters_of(name, wname)
        aA, dA, sizes = dwt_levels(x, lod, hid, level)
        cfs = []
        if typ == "dwt":
            for k in range(level):
                cfs.append(col(dA[k]))
            cfs.append(col(aA))
        elif typ == "ddt":
            xs = np.roll(x, 1)
            aB, dB, _ = dwt_levels(xs, lod, hid, level)
            for k in range(level):
                cfs.append(np.column_stack([dA[k], dB[k]]))
            cfs.append(col(aA))
        elif typ in ("realdt", "realdddt"):
            xs = np.roll(x, 1)
            aB, dB, _ = dwt_levels(xs, lod, hid, level)
            for k in range(level):
                cfs.append(np.column_stack([dA[k], dB[k]]))
            cfs.append(np.column_stack([aA, aB]))
        else:  # cplxdt / cplxdddt
            xs = np.roll(x, 1)
            aB, dB, _ = dwt_levels(xs, lod, hid, level)
            for k in range(level):
                cfs.append(np.column_stack(
                    [dA[k], dB[k]]).astype(complex))
                # store as complex pairs in 2 cols real/imag
                cfs[-1] = np.column_stack([dA[k], dB[k]])
            cfs.append(np.column_stack([aA, aB]))
        filt = struct_of([
            ("LoD", row(lod)), ("HiD", row(hid)),
            ("LoR", row(lor)), ("HiR", row(hir))])
        return struct_of([
            ("type", typ),
            ("level", np.array([[float(level)]])),
            ("filters", filt),
            ("cfs", cell_of(cfs, (1, len(cfs)))),
            ("sizeINI", row([len(x)])),
        ])

    def b_idddtree(it, a):
        name = "idddtree"
        need(name, a, 1, 1)
        f = fields_of(a[0])
        if f is None or "cfs" not in f or "type" not in f:
            err(name, "wt ساختار dddtree باشد")
        typ = text_arg(name, f["type"], "type")
        level = int(round(scalar(name, f["level"], "level")))
        items = cell_items(f["cfs"])
        if items is None or len(items) != level + 1:
            err(name, "cfs شمار level+1 داشته باشد")
        ff = fields_of(f["filters"])
        lor = vec(name, ff["LoR"], "LoR")
        hir = vec(name, ff["HiR"], "HiR")
        n = int(round(vec(name, f["sizeINI"], "sizeINI")[0])) \
            if "sizeINI" in f else None
        last = arr(name, items[-1], "cfs")
        if n is None:
            n = last.shape[0] * (2 ** level)
        sizes = [n // (2 ** k) for k in range(level + 1)]
        if typ == "dwt":
            dA = [vec(name, items[k], "cfs")
                  for k in range(level)]
            x = idwt_levels(vec(name, items[-1], "cfs"),
                            dA, lor, hir, sizes)
            return col(x)
        dA, dB = [], []
        for k in range(level):
            m = arr(name, items[k], "cfs")
            dA.append(m[:, 0])
            dB.append(m[:, 1] if m.shape[1] > 1
                      else np.zeros(m.shape[0]))
        if last.shape[1] > 1:
            aA, aB = last[:, 0], last[:, 1]
        else:
            aA = aB = last[:, 0]
        xA = idwt_levels(aA, dA, lor, hir, sizes)
        return col(xA)

    # ---------- Haar ----------
    def haar_level_default(n):
        if n & (n - 1) == 0:
            return int(math.log2(n))
        return int(math.floor(math.log2(n / 2)))

    def b_haart(it, a):
        name = "haart"
        need(name, a, 1, 3)
        X = arr(name, a[0], "x")
        if X.ndim != 2:
            err(name, "x بردار یا ماتریس باشد")
        was_row = X.shape[0] == 1 and X.shape[1] > 1
        # signals along columns if matrix with >1 row and
        # even rows; vector along its length
        if min(X.shape) == 1:
            sigs = [X.ravel(order="F")]
            multi = False
        else:
            sigs = [X[:, j] for j in range(X.shape[1])]
            multi = True
        n = len(sigs[0])
        if n < 2 or n % 2:
            err(name, "طول سیگنال زوج باشد")
        level, integer = None, False
        for v in a[1:]:
            t = text_of(v)
            if t is not None:
                fl = text_arg(name, v, "integerflag",
                              ["integer", "noninteger"])
                integer = fl == "integer"
            else:
                level = int_of(name, v, "level", 1, 30)
        maxlev = haar_level_default(n)
        if level is None:
            level = maxlev
        if level > maxlev:
            err(name, "level بیش از حد مجاز است")
        if integer and not np.all(
                np.equal(X, np.round(X))):
            integer = False
        all_a, all_d = [], []
        for x in sigs:
            cur = x.astype(float).copy()
            ds = []
            for _ in range(level):
                e, o = cur[0::2], cur[1::2]
                if integer:
                    av = np.floor((e + o) / 2.0)
                    dv = o - e
                else:
                    av = (e + o) / np.sqrt(2.0)
                    dv = (e - o) / np.sqrt(2.0)
                ds.append(dv)
                cur = av
            all_a.append(cur)
            all_d.append(ds)
        if multi:
            a_out = np.column_stack(all_a)
            if level == 1:
                d_out = np.column_stack(
                    [d[0] for d in all_d])
            else:
                d_out = cell_of(
                    [np.column_stack([all_d[s][k]
                                      for s in range(
                                          len(sigs))])
                     for k in range(level)], (level, 1))
        else:
            a_out = row(all_a[0]) if was_row else \
                col(all_a[0])
            if level == 1:
                d_out = row(all_d[0][0]) if was_row else \
                    col(all_d[0][0])
            else:
                d_out = cell_of(
                    [row(d) if was_row else col(d)
                     for d in all_d[0]], (level, 1))
        return multi_out(it, [a_out, d_out])

    def b_ihaart(it, a):
        name = "ihaart"
        need(name, a, 2, 4)
        A = arr(name, a[0], "a")
        level, integer = None, False
        for v in a[2:]:
            t = text_of(v)
            if t is not None:
                integer = text_arg(
                    name, v, "integerflag",
                    ["integer", "noninteger"]) == "integer"
            else:
                level = int_of(name, v, "level", 1, 30)
        if isinstance(a[1], CellArray):
            items = cell_items(a[1])
            if level is None:
                level = len(items)
            details = [arr(name, v, "d") for v in items]
        else:
            details = [arr(name, a[1], "d")]
            if level is None:
                level = 1
        if level != len(details):
            err(name, "level با شمار جزئیات نمی‌خواند")
        was_row = A.shape[0] == 1 and A.shape[1] > 1 and \
            details[0].shape[0] == 1
        multi = A.ndim == 2 and A.shape[1] > 1 and \
            details[0].shape[1] == A.shape[1] and \
            details[0].shape[0] > 1
        if multi:
            sigs_a = [A[:, j] for j in range(A.shape[1])]
            sigs_d = [[details[k][:, j]
                       for k in range(level)]
                      for j in range(A.shape[1])]
        else:
            sigs_a = [A.ravel(order="F")]
            sigs_d = [[details[k].ravel(order="F")
                       for k in range(level)]]
        outs = []
        for cur0, ds in zip(sigs_a, sigs_d):
            cur = cur0.astype(float).copy()
            for lev in range(level, 0, -1):
                d = ds[lev - 1]
                if len(d) != len(cur):
                    err(name, "اندازهٔ جزئیات ناسازگار است")
                x = np.zeros(2 * len(cur))
                if integer:
                    # a=floor((e+o)/2), d=o-e
                    e = cur - np.floor(d / 2.0)
                    o = e + d
                else:
                    e = (cur + d) / np.sqrt(2.0)
                    o = (cur - d) / np.sqrt(2.0)
                x[0::2], x[1::2] = e, o
                cur = x
            outs.append(cur)
        if multi:
            return np.column_stack(outs)
        return row(outs[0]) if was_row else col(outs[0])

    # ---------- DWPT ----------
    def sequency_order(level):
        # Gray-code sequency permutation of packet nodes
        n = 2 ** level
        order = []
        for i in range(n):
            g = i ^ (i >> 1)
            order.append(g)
        # sequency index -> natural node: inverse gray
        inv = [0] * n
        for seq, nat in enumerate(order):
            inv[nat] = seq
        return inv  # natural node k sits at sequency inv[k]

    def packet_nodes(x, lod, hid, level):
        nodes = [x.astype(float)]
        sizes = [len(x)]
        for _ in range(level):
            nxt = []
            for nd in nodes:
                ca, cd = dwt1(nd, lod, hid, "per")
                nxt.extend([ca, cd])
            nodes = nxt
            sizes.append(len(nodes[0]))
        return nodes, sizes

    def b_dwpt(it, a):
        name = "dwpt"
        need(name, a, 1)
        X = arr(name, a[0], "X")
        if X.ndim != 2:
            err(name, "X بردار یا ماتریس باشد")
        if min(X.shape) == 1:
            sigs = [X.ravel(order="F")]
            multi = False
        else:
            sigs = [X[:, j] for j in range(X.shape[1])]
            multi = True
        ns = len(sigs[0])
        wname, level = "db2", None
        rest = list(a[1:])
        filts = None
        if rest:
            t = text_of(rest[0])
            if t is not None and t.lower() not in (
                    "level", "boundary"):
                wname = t
                rest = rest[1:]
            elif t is None and len(rest) >= 2 and \
                    text_of(rest[1]) is None:
                filts = (vec(name, rest[0], "LoD"),
                         vec(name, rest[1], "HiD"))
                rest = rest[2:]
        if rest:
            o = opts_of(name, rest, ["Level", "Boundary"])
            if "Level" in o:
                level = int_of(name, o["Level"], "Level",
                               1, 30)
            if "Boundary" in o:
                text_arg(name, o["Boundary"], "Boundary",
                         ["periodic", "reflection"])
        if level is None:
            level = max(1, int(math.floor(math.log2(ns))))
        if filts is not None:
            lod, hid = filts
        else:
            _, lod, hid, _, _ = filters_of(name, wname)
        inv = sequency_order(level)
        per_sig = []
        sizes = None
        for x in sigs:
            nodes, sizes = packet_nodes(x, lod, hid, level)
            seq = [None] * len(nodes)
            for nat, nd in enumerate(nodes):
                seq[inv[nat]] = nd
            per_sig.append(seq)
        cells = []
        for k in range(2 ** level):
            if multi:
                cells.append(np.column_stack(
                    [per_sig[s][k]
                     for s in range(len(sigs))]).T
                    if False else np.array(
                        [per_sig[s][k]
                         for s in range(len(sigs))]))
            else:
                cells.append(row(per_sig[0][k]))
        # bookkeeping: [ns, level, node lengths by level...]
        bk = row([ns, level] + sizes[1:])
        plevels = row([level] * (2 ** level))
        nn = 2 ** level
        f = row([(k + 0.5) / (2 * nn) for k in range(nn)])
        energy = []
        for k in range(nn):
            e = sum(float(np.sum(per_sig[s][k] ** 2))
                    for s in range(len(sigs)))
            energy.append(e)
        tot = sum(energy) or 1.0
        rel = cell_of([np.array([[e / tot]])
                       for e in energy], (1, nn))
        return multi_out(it, [cell_of(cells, (1, nn)), bk,
                              plevels, f, rel])

    def b_idwpt(it, a):
        name = "idwpt"
        need(name, a, 2)
        items = cell_items(a[0])
        if items is None or not items:
            err(name, "wpt سلول گره‌ها باشد")
        bk = vec(name, a[1], "l")
        if len(bk) < 2:
            err(name, "l بردار bookkeeping باشد")
        ns, level = int(round(bk[0])), int(round(bk[1]))
        if len(items) != 2 ** level:
            err(name, "شمار گره‌ها با level نمی‌خواند")
        wname = "db2"
        filts = None
        rest = list(a[2:])
        if rest:
            t = text_of(rest[0])
            if t is not None:
                wname = t
            elif len(rest) >= 2:
                filts = (vec(name, rest[0], "LoR"),
                         vec(name, rest[1], "HiR"))
        if filts is not None:
            lor, hir = filts
        else:
            _, _, _, lor, hir = filters_of(name, wname)
        inv = sequency_order(level)
        # natural order nodes per signal
        first = arr(name, items[0], "wpt")
        multi = first.ndim == 2 and first.shape[0] > 1 and \
            first.shape[1] != ns // (2 ** level) or \
            (first.shape[0] > 1 and first.shape[1] ==
             ns // (2 ** level) and False)
        # multi if each node has >1 rows and row count
        # consistent and node length = columns
        node_len = ns // (2 ** level)
        multi = first.shape[1] == node_len and \
            first.shape[0] > 1
        if multi:
            nsig = first.shape[0]
            sig_nodes = []
            for s in range(nsig):
                nat = [None] * len(items)
                for seq_idx, v in enumerate(items):
                    m = arr(name, v, "wpt")
                    nat_node = inv.index(seq_idx) \
                        if False else None
                    sig_nodes.append(None)
                sig_nodes.pop()
                nat = [None] * len(items)
                for nat_idx in range(len(items)):
                    seq_idx = inv[nat_idx]
                    m = arr(name, items[seq_idx], "wpt")
                    nat[nat_idx] = m[s, :]
                sig_nodes.append(nat)
        else:
            nat = [None] * len(items)
            for nat_idx in range(len(items)):
                seq_idx = inv[nat_idx]
                nat[nat_idx] = vec(
                    name, items[seq_idx], "wpt")
            sig_nodes = [nat]
        outs = []
        for nodes in sig_nodes:
            cur = nodes
            for lev in range(level, 0, -1):
                nxt = []
                target = ns // (2 ** (lev - 1))
                for k in range(0, len(cur), 2):
                    nxt.append(idwt1(cur[k], cur[k + 1],
                                     lor, hir, target,
                                     "per"))
                cur = nxt
            outs.append(cur[0])
        if multi:
            return np.column_stack(outs)
        return row(outs[0])

    # ---------- leaders / fBm / variance change ----------
    def b_dwtleader(it, a):
        name = "dwtleader"
        need(name, a, 1)
        x = vec(name, a[0], "x")
        if len(x) < 8:
            err(name, "x دست‌کم هشت نمونه داشته باشد")
        wname, level = "db2", None
        rest = list(a[1:])
        if rest and text_of(rest[0]) is not None and \
                text_of(rest[0]).lower() not in (
                    "level", "q"):
            wname = text_of(rest[0])
            rest = rest[1:]
        qvals = np.array([-2., -1., 0., 1., 2.])
        if rest:
            o = opts_of(name, rest, ["Level", "Q"])
            if "Level" in o:
                level = int_of(name, o["Level"], "Level",
                               1, 30)
            if "Q" in o:
                qvals = vec(name, o["Q"], "Q")
        if level is None:
            level = max(2, int(math.floor(math.log2(
                len(x)))) - 1)
        _, lod, hid, _, _ = filters_of(name, wname)
        # detail coefficients per level (periodic)
        details = []
        cur = x.copy()
        for _ in range(level):
            ca, cd = dwt1(cur, lod, hid, "per")
            details.append(cd)
            cur = ca
        # leaders: sup |d| over dyadic neighbourhood
        # (3 intervals) and finer levels, normalised
        leaders = []
        for lev in range(1, level + 1):
            d = np.abs(details[lev - 1]) \
                / (2 ** (lev / 2.0))
            lead = d.copy()
            for finer in range(lev + 1, level + 1):
                df = np.abs(details[finer - 1]) \
                    / (2 ** (finer / 2.0))
                ratio = 2 ** (finer - lev)
                # map finer coefficients to coarse bins
                m = len(d)
                cand = np.zeros(m)
                for k in range(m):
                    seg = df[k * ratio:(k + 1) * ratio]
                    if len(seg):
                        cand[k] = seg.max()
                lead = np.maximum(lead, cand)
            # neighbourhood sup (adjacent bins)
            nb = lead.copy()
            nb[1:] = np.maximum(nb[1:], lead[:-1])
            nb[:-1] = np.maximum(nb[:-1], lead[1:])
            leaders.append(nb)
        # structure function S(q,j)=mean(lead^q), zeta(q)
        # slope of log2 S vs j; c1,c2 from zeta fit
        S = np.zeros((len(qvals), level))
        for qi, q in enumerate(qvals):
            for lev in range(level):
                lead = leaders[lev]
                lead = lead[lead > 0]
                if len(lead) == 0:
                    S[qi, lev] = 0.0
                elif q == 0:
                    S[qi, lev] = float(np.exp(
                        np.mean(np.log(lead))))
                else:
                    S[qi, lev] = float(np.mean(lead ** q))
        js = np.arange(1, level + 1, dtype=float)
        zeta = np.zeros(len(qvals))
        for qi in range(len(qvals)):
            yv = np.log2(np.maximum(S[qi], 1e-300))
            if level >= 2:
                zeta[qi] = np.polyfit(js, yv, 1)[0]
        # cumulants: zeta(q) ~ c1 q + c2 q^2/2
        if len(qvals) >= 3 and np.any(qvals != 0):
            A = np.column_stack([qvals, qvals ** 2 / 2])
            coef, *_ = np.linalg.lstsq(A, zeta, rcond=None)
            c1, c2 = float(coef[0]), float(coef[1])
        else:
            c1, c2 = 0.0, 0.0
        out = struct_of([
            ("q", row(qvals)),
            ("zeta", row(zeta)),
            ("c1", np.array([[c1]])),
            ("c2", np.array([[c2]])),
            ("level", np.array([[float(level)]])),
            ("leaders", cell_of(
                [row(v) for v in leaders], (1, level))),
            ("S", S),
        ])
        return multi_out(it, [out, row(zeta)])

    def b_wfbm(it, a):
        name = "wfbm"
        need(name, a, 2, 3)
        Hv = scalar(name, a[0], "H")
        if not (0 < Hv < 1):
            err(name, "H میان صفر و یک باشد")
        n = int_of(name, a[1], "len", 1, 20000)
        # exact fBm covariance Cholesky (t=1..n)
        t = np.arange(1, n + 1, dtype=float)
        ti = t[:, None]
        tj = t[None, :]
        cov = 0.5 * (ti ** (2 * Hv) + tj ** (2 * Hv)
                     - np.abs(ti - tj) ** (2 * Hv))
        cov += np.eye(n) * 1e-12
        try:
            L = np.linalg.cholesky(cov)
        except np.linalg.LinAlgError:
            w, V = np.linalg.eigh(cov)
            L = V @ np.diag(np.sqrt(np.maximum(w, 0)))
        z = np.random.standard_normal(n)
        return row(L @ z)

    def b_wfbmesti(it, a):
        name = "wfbmesti"
        need(name, a, 1, 1)
        x = vec(name, a[0], "X")
        if len(x) < 16:
            err(name, "X دست‌کم شانزده نمونه داشته باشد")
        # 1) Istas-Lang discrete second derivative
        def dsod(sig):
            d2 = sig[2:] - 2 * sig[1:-1] + sig[:-2]
            d2b = sig[4::2] - 2 * sig[2:-2:2] + sig[0:-4:2] \
                if len(sig) >= 8 else d2
            v1 = np.mean(d2 ** 2)
            v2 = np.mean(d2b ** 2)
            if v1 <= 0 or v2 <= 0:
                return 0.5
            return 0.5 * math.log2(v2 / v1)
        h1 = dsod(x)
        # 2) wavelet version: Haar detail variance ratio
        def haar_details(sig, levels):
            cur = sig.copy()
            out = []
            for _ in range(levels):
                if len(cur) % 2:
                    cur = cur[:-1]
                e, o = cur[0::2], cur[1::2]
                out.append((e - o) / np.sqrt(2.0))
                cur = (e + o) / np.sqrt(2.0)
            return out
        maxlev = int(math.floor(math.log2(len(x))))
        details = haar_details(x, maxlev)
        vars_ = np.array([np.mean(d ** 2)
                          for d in details])
        # detail var at level j ~ 2^{j(2H-1)} (normalised)
        js = np.arange(1, maxlev + 1, dtype=float)
        good = vars_ > 0
        # regression over intermediate levels 2..7 when
        # available (finest/coarsest are boundary-biased)
        sel = good & (js >= 2) & (js <= 7)
        if sel.sum() >= 2:
            good = sel
        if good.sum() >= 2:
            slope = np.polyfit(js[good],
                               np.log2(vars_[good]), 1)[0]
            h3 = (slope - 1) / 2.0
        else:
            h3 = 0.5
        # wavelet DSOD: second derivative of approx coeffs
        cur = x.copy()
        if len(cur) % 2:
            cur = cur[:-1]
        approx = (cur[0::2] + cur[1::2]) / np.sqrt(2.0)
        h2 = dsod(approx) if len(approx) >= 8 else h1
        return row([h1, h2, h3])

    def b_wvarchg(it, a):
        name = "wvarchg"
        need(name, a, 1)
        x = vec(name, a[0], "x")
        if len(x) < 8:
            err(name, "x دست‌کم هشت نمونه داشته باشد")
        # options: level / threshold-like positional
        level = None
        rest = list(a[1:])
        if rest and text_of(rest[0]) is None:
            try:
                level = int_of(name, rest[0], "level", 1, 30)
                rest = rest[1:]
            except EvalError:
                pass
        thresh = None
        if rest:
            o = opts_of(name, rest,
                        ["Level", "Threshold", "Wavelet"])
            if "Level" in o:
                level = int_of(name, o["Level"], "Level",
                               1, 30)
            if "Threshold" in o:
                thresh = scalar(name, o["Threshold"],
                                "Threshold")
        if level is None:
            level = max(1, int(math.floor(math.log2(
                len(x)))) - 2)
        _, lod, hid, _, _ = filters_of(name, "db2")
        W = modwt_coeffs(x, lod, hid, level)
        # local variance of finest detail, windowed;
        # change points = peaks of log-var ratio
        d = W[0] ** 2
        n = len(x)
        win = max(4, n // 16)
        loc = np.convolve(d, np.ones(win) / win,
                          mode="same")
        med = np.quantile(loc[loc > 0], 0.25) \
            if np.any(loc > 0) else 1.0
        if thresh is None:
            thresh = 4.0
        above = loc > thresh * med
        pts = []
        i = 0
        while i < n:
            if above[i]:
                j = i
                while j < n and above[j]:
                    j += 1
                pts.append(i + 1)  # 1-based start
                i = j
            else:
                i += 1
        # also report segment variances
        bounds = [0] + [p - 1 for p in pts] + [n]
        segvar = []
        for s in range(len(bounds) - 1):
            seg = x[bounds[s]:bounds[s + 1]]
            segvar.append(float(np.var(seg))
                          if len(seg) else 0.0)
        return multi_out(it, [row(pts), row(segvar)])

    # ---------- matching pursuit ----------
    def dct_atoms(n):
        k = np.arange(n)[:, None]
        m = np.arange(n)[None, :]
        A = np.cos(np.pi * (2 * k + 1) * m / (2 * n))
        A[:, 0] *= 1.0 / np.sqrt(2.0)
        A *= np.sqrt(2.0 / n)
        return A

    def sin_atoms(n):
        k = np.arange(1, n + 1)[:, None]
        m = np.arange(1, n + 1)[None, :]
        return np.sqrt(2.0 / (n + 1)) * np.sin(
            np.pi * k * m / (n + 1))

    def dwt_atoms(n, lod, hid, level):
        # columns = inverse DWT of unit coefficient vectors
        cols = []
        # coefficient lengths per level
        sizes = [n]
        cur = n
        for _ in range(level):
            cur = (cur + len(lod) - 1) // 2 \
                if False else cur // 2
            sizes.append(cur)
        total = sizes[-1] + sum(sizes[1:])
        # build via synthesis from each unit coeff
        _, _, lor, hir = lod, hid, lod[::-1], hid[::-1]
        for idx in range(total):
            # parse idx: approx then details coarse->fine
            pos = 0
            approx = np.zeros(sizes[-1])
            details = [np.zeros(sizes[k + 1])
                       for k in range(level)]
            if idx < sizes[-1]:
                approx[idx] = 1.0
            else:
                pos = sizes[-1]
                placed = False
                for lev in range(level, 0, -1):
                    ln = sizes[lev]
                    if pos <= idx < pos + ln:
                        details[lev - 1][idx - pos] = 1.0
                        placed = True
                        break
                    pos += ln
                if not placed:
                    continue
            cur = approx
            for lev in range(level, 0, -1):
                cur = idwt1(cur, details[lev - 1], lor, hir,
                            sizes[lev - 1], "per")
            cols.append(cur[:n])
        A = np.array(cols).T if cols else np.zeros((n, 0))
        norms = np.linalg.norm(A, axis=0)
        norms[norms == 0] = 1.0
        return A / norms

    def parse_lstcpt(name, v):
        items = cell_items(v)
        if items is None:
            t = text_of(v)
            if t is not None:
                return [t]
            err(name, "lstcpt سلول باشد")
        out = []
        for it_ in items:
            sub = cell_items(it_)
            if sub is not None:
                out.append(sub)
            else:
                out.append(it_)
        return out

    def b_wmpdictionary(it, a):
        name = "wmpdictionary"
        need(name, a, 1)
        n = int_of(name, a[0], "N", 2, 4096)
        lstcpt = None
        addbeg = addend = None
        if len(a) > 1:
            o = opts_of(name, a[1:],
                        ["lstcpt", "LstCpt", "addbegdict",
                         "addenddict"])
            for k in ("lstcpt", "LstCpt"):
                if k in o:
                    lstcpt = parse_lstcpt(name, o[k])
            if "addbegdict" in o:
                addbeg = arr(name, o["addbegdict"],
                             "addbegdict")
            if "addenddict" in o:
                addend = arr(name, o["addenddict"],
                             "addenddict")
        if lstcpt is None:
            lstcpt = [[ "db2", 5], ["wpdb2", 5],
                      "dct", "sin"]
        blocks, nbvect, lst, longs = [], [], [], []
        if addbeg is not None:
            if addbeg.shape[0] != n:
                err(name, "addbegdict سطر N داشته باشد")
            blocks.append(addbeg)
            nbvect.append(addbeg.shape[1])
            lst.append("addbegdict")
            longs.append(addbeg.shape[1])
        for spec in lstcpt:
            if isinstance(spec, list):
                wname = text_arg(name, spec[0], "subdict")
                lev = int(round(scalar(
                    name, spec[1], "level"))) \
                    if len(spec) > 1 else 5
                lev = max(1, min(lev, int(math.floor(
                    math.log2(n))) if n >= 2 else 1))
                is_wp = wname.lower().startswith("wp")
                base = wname[2:] if is_wp else wname
                _, lod, hid, _, _ = filters_of(name, base)
                if is_wp:
                    nodes, _sz = packet_nodes(
                        np.eye(n)[0], lod, hid, lev) \
                        if False else (None, None)
                    # packet atoms: synthesis of unit
                    # terminal-node coefficients
                    nn = 2 ** lev
                    node_len = max(1, n // nn)
                    cols = []
                    inv = sequency_order(lev)
                    for seq_idx in range(nn):
                        for pos in range(node_len):
                            cells = [np.zeros(node_len)
                                     for _ in range(nn)]
                            cells[seq_idx][pos] = 1.0
                            nat = [None] * nn
                            for nat_idx in range(nn):
                                nat[nat_idx] = cells[
                                    inv[nat_idx]]
                            cur = nat
                            for lv in range(lev, 0, -1):
                                nxt = []
                                tgt = n // (2 ** (lv - 1))
                                for k in range(
                                        0, len(cur), 2):
                                    nxt.append(idwt1(
                                        cur[k], cur[k + 1],
                                        lod[::-1],
                                        hid[::-1], tgt,
                                        "per"))
                                cur = nxt
                            cols.append(cur[0][:n])
                    A = np.array(cols).T
                    norms = np.linalg.norm(A, axis=0)
                    norms[norms == 0] = 1.0
                    A = A / norms
                else:
                    A = dwt_atoms(n, lod, hid, lev)
                label = f"{wname},{lev}"
            else:
                t = text_arg(name, spec, "subdict")
                low = t.lower()
                if low == "dct":
                    A = dct_atoms(n)
                elif low == "sin":
                    A = sin_atoms(n)
                elif low == "rnident":
                    A = np.eye(n)
                elif low in ("haar", "db1", "db2"):
                    _, lod, hid, _, _ = filters_of(name, t)
                    lev = max(1, int(math.floor(
                        math.log2(n))))
                    A = dwt_atoms(n, lod, hid, lev)
                else:
                    err(name, f"زیرفرهنگ '{t}' پشتیبانی "
                        "نمی‌شود")
                label = t
            blocks.append(A)
            nbvect.append(A.shape[1])
            lst.append(label)
            longs.append(A.shape[1])
        if addend is not None:
            if addend.shape[0] != n:
                err(name, "addenddict سطر N داشته باشد")
            blocks.append(addend)
            nbvect.append(addend.shape[1])
            lst.append("addenddict")
            longs.append(addend.shape[1])
        mpdict = np.hstack(blocks) if blocks else \
            np.zeros((n, 0))
        return multi_out(it, [
            mpdict, row(nbvect),
            cell_of(lst, (1, len(lst))), row(longs)])

    def b_wmpalg(it, a):
        name = "wmpalg"
        need(name, a, 2)
        alg = "OMP"
        i = 0
        t = text_of(a[0])
        if t is not None:
            alg = text_arg(name, a[0], "alg",
                           ["OMP", "MP", "WMP"])
            i = 1
        if len(a) < i + 2:
            err(name, "y و mpdict لازم است")
        y = vec(name, a[i], "y")
        D = arr(name, a[i + 1], "mpdict")
        if D.shape[0] != len(y):
            err(name, "mpdict سطر هم‌طول y داشته باشد")
        itermax = min(10, D.shape[1])
        rest = list(a[i + 2:])
        if rest:
            # positional itermax or name-value
            if text_of(rest[0]) is None:
                itermax = int_of(name, rest[0], "itermax",
                                 1, 10000)
                rest = rest[1:]
            if rest:
                o = opts_of(name, rest,
                            ["itermax", "maxerr", "typeplot"])
                if "itermax" in o:
                    itermax = int_of(name, o["itermax"],
                                     "itermax", 1, 10000)
        norms = np.linalg.norm(D, axis=0)
        norms[norms == 0] = 1.0
        Dn = D / norms
        r = y.copy()
        idxs, coeffs = [], []
        yfit = np.zeros_like(y)
        for _ in range(itermax):
            if np.linalg.norm(r) < 1e-14:
                break
            scores = Dn.T @ r
            j = int(np.argmax(np.abs(scores)))
            if alg == "MP":
                c = scores[j]
                idxs.append(j + 1)
                coeffs.append(c / norms[j])
                yfit = yfit + c * Dn[:, j]
                r = y - yfit
            else:  # OMP
                if j + 1 in idxs:
                    break
                idxs.append(j + 1)
                A = D[:, [k - 1 for k in idxs]]
                sol, *_ = np.linalg.lstsq(A, y, rcond=None)
                coeffs = list(sol)
                yfit = A @ sol
                r = y - yfit
        qual = float(np.linalg.norm(r) /
                     (np.linalg.norm(y) or 1.0))
        return multi_out(it, [col(yfit), col(r),
                              col(coeffs), col(idxs),
                              np.array([[qual]])])

    # ---------- fusion ----------
    def fuse_pair(name, A, B, meth):
        if isinstance(meth, StructArray):
            f = fields_of(meth)
            nm = text_arg(name, f["name"], "name",
                          ["linear", "UD_fusion",
                           "DU_fusion", "LR_fusion",
                           "RL_fusion", "UserDEF"])
            param = scalar(name, f["param"], "param") \
                if "param" in f else 0.5
            if nm == "linear":
                return param * A + (1 - param) * B
            # directional: weight ramp
            r, c = A.shape[:2]
            if nm in ("UD_fusion", "DU_fusion"):
                w = np.linspace(0, 1, r)[:, None]
                if nm == "DU_fusion":
                    w = 1 - w
                w = np.broadcast_to(w, A.shape[:2])
            else:
                w = np.linspace(0, 1, c)[None, :]
                if nm == "RL_fusion":
                    w = 1 - w
                w = np.broadcast_to(w, A.shape[:2])
            if A.ndim == 3:
                w = w[:, :, None]
            return w * A + (1 - w) * B
        m = text_arg(name, meth, "fusmeth",
                     ["max", "min", "mean", "img1", "img2",
                      "rand"])
        if m == "max":
            return np.maximum(A, B)
        if m == "min":
            return np.minimum(A, B)
        if m == "mean":
            return 0.5 * (A + B)
        if m == "img1":
            return A.copy()
        if m == "img2":
            return B.copy()
        mask = np.random.random(A.shape) < 0.5
        return np.where(mask, A, B)

    def b_wfusmat(it, a):
        name = "wfusmat"
        need(name, a, 3, 3)
        A = arr(name, a[0], "x1")
        B = arr(name, a[1], "x2")
        if A.shape != B.shape:
            err(name, "x1 و x2 هم‌اندازه باشند")
        return fuse_pair(name, A, B, a[2])

    def wavedec2_core(X, lod, hid, level):
        details = []
        cur = X
        sizes = [X.shape]
        for _ in range(level):
            ca, cd = dwt_axis(cur, 0, lod, hid, "sym")
            caa, cad = dwt_axis(ca, 1, lod, hid, "sym")
            cda, cdd = dwt_axis(cd, 1, lod, hid, "sym")
            details.append((cad, cda, cdd))
            cur = caa
            sizes.append(cur.shape)
        return cur, details, sizes

    def waverec2_core(approx, details, lor, hir, sizes):
        cur = approx
        level = len(details)
        for lev in range(level, 0, -1):
            ch, cv, cd = details[lev - 1]
            target = sizes[lev - 1]
            ca = idwt_axis(cur, ch, 1, lor, hir,
                           target[1], "sym")
            cd_ = idwt_axis(cv, cd, 1, lor, hir,
                            target[1], "sym")
            cur = idwt_axis(ca, cd_, 0, lor, hir,
                            target[0], "sym")
        return cur

    def b_wfusimg(it, a):
        name = "wfusimg"
        need(name, a, 6, 7)
        X1 = arr(name, a[0], "X1")
        X2 = arr(name, a[1], "X2")
        if X1.shape != X2.shape or X1.ndim not in (2, 3):
            err(name, "X1 و X2 هم‌اندازه و دوبعدی باشند")
        wname = text_arg(name, a[2], "wname")
        level = int_of(name, a[3], "level", 1, 20)
        _, lod, hid, lor, hir = filters_of(name, wname)
        channels = [X1] if X1.ndim == 2 else \
            [X1[:, :, k] for k in range(X1.shape[2])]
        channels2 = [X2] if X2.ndim == 2 else \
            [X2[:, :, k] for k in range(X2.shape[2])]
        outs = []
        trees = []
        for c1, c2 in zip(channels, channels2):
            ap1, det1, sizes = wavedec2_core(
                c1, lod, hid, level)
            ap2, det2, _ = wavedec2_core(
                c2, lod, hid, level)
            apf = fuse_pair(name, ap1, ap2, a[4])
            detf = []
            for (h1, v1, d1), (h2, v2, d2) in zip(
                    det1, det2):
                detf.append((
                    fuse_pair(name, h1, h2, a[5]),
                    fuse_pair(name, v1, v2, a[5]),
                    fuse_pair(name, d1, d2, a[5])))
            outs.append(waverec2_core(
                apf, detf, lor, hir, sizes))
            trees.append((apf, detf))
        xf = outs[0] if X1.ndim == 2 else np.stack(
            outs, axis=2)
        def tree_struct(ap, det):
            cells = [ap]
            for h, v, d in det:
                cells.extend([h, v, d])
            return struct_of([
                ("wname", wname),
                ("level", np.array([[float(level)]])),
                ("dec", cell_of(cells, (1, len(cells)))),
            ])
        ap1, det1, _s = wavedec2_core(
            channels[0], lod, hid, level)
        ap2, det2, _s = wavedec2_core(
            channels2[0], lod, hid, level)
        return multi_out(it, [
            xf, tree_struct(trees[0][0], trees[0][1]),
            tree_struct(ap1, det1),
            tree_struct(ap2, det2)])

    # ---------- utilities ----------
    CENTFRQ = {"haar": 0.7421875, "db1": 0.7421875,
               "db2": 0.71875}

    def b_frq2scal(it, a):
        name = "frq2scal"
        need(name, a, 2, 3)
        f = arr(name, a[0], "f")
        if np.any(f <= 0):
            err(name, "f مثبت باشد")
        wname = text_arg(name, a[1], "wname")
        key = wname.lower()
        if key not in CENTFRQ:
            err(name, f"موجک '{wname}' پشتیبانی نمی‌شود")
        delta = scalar(name, a[2], "delta") \
            if len(a) >= 3 else 1.0
        if delta <= 0:
            err(name, "delta مثبت باشد")
        return CENTFRQ[key] / (f * delta)

    def b_wkeep1(it, a):
        name = "wkeep1"
        need(name, a, 2, 4)
        x = arr(name, a[0], "x")
        if x.ndim != 2 or min(x.shape) != 1:
            # matrix: keep along dimension
            pass
        length = int_of(name, a[1], "length", 0, 100000)
        first = None
        dim = 1
        for v in a[2:]:
            t = text_of(v)
            if t is not None:
                first = text_arg(name, v, "first",
                                 ["l", "c", "r"])
            else:
                dim = int_of(name, v, "dim", 1, 3)
        if x.ndim == 2 and min(x.shape) == 1:
            v = x.ravel(order="F")
            was_row = x.shape[0] == 1
            n = len(v)
            if length > n:
                err(name, "length از طول x بزرگ‌تر است")
            if first is None or first == "c":
                start = (n - length) // 2
            elif first == "l":
                start = 0
            else:
                start = n - length
            out = v[start:start + length]
            return row(out) if was_row else col(out)
        axis = dim - 1
        n = x.shape[axis]
        if length > n:
            err(name, "length از اندازهٔ بعد بزرگ‌تر است")
        if first is None or first == "c":
            start = (n - length) // 2
        elif first == "l":
            start = 0
        else:
            start = n - length
        sl = [slice(None)] * x.ndim
        sl[axis] = slice(start, start + length)
        return x[tuple(sl)]

    def b_wnoise2(it, a):
        name = "wnoise2"
        need(name, a, 3, 5)
        # wnoise2(fun,n,sqrt_snr[,init]) like wnoise but 2-D
        fun = int_of(name, a[0], "fun", 1, 6)
        n = int_of(name, a[1], "n", 2, 1024)
        sqrt_snr = scalar(name, a[2], "sqrt_snr")
        if sqrt_snr < 0:
            err(name, "sqrt_snr نامنفی باشد")
        # base patterns on n x n grid
        t = np.linspace(0, 1, n)
        Xg, Yg = np.meshgrid(t, t)
        if fun == 1:
            base = np.exp(-((Xg - 0.5) ** 2
                            + (Yg - 0.5) ** 2) / 0.02)
        elif fun == 2:
            base = (np.abs(Xg - 0.5) < 0.25) * \
                (np.abs(Yg - 0.5) < 0.25)
            base = base.astype(float)
        elif fun == 3:
            base = np.sin(2 * np.pi * 3 * Xg) * \
                np.cos(2 * np.pi * 3 * Yg)
        elif fun == 4:
            base = Xg + Yg
        elif fun == 5:
            base = np.sqrt(Xg ** 2 + Yg ** 2)
        else:
            base = np.where(Xg > Yg, 1.0, -1.0)
        noise = np.random.standard_normal((n, n))
        # scale: std(base)/std(noise) = sqrt_snr
        sb = np.std(base)
        if sqrt_snr == 0:
            return base
        scale = sb / sqrt_snr if sb > 0 else 1.0
        return base + scale * noise / np.std(noise)

    def b_wentropy2(it, a):
        name = "wentropy2"
        need(name, a, 2, 3)
        X = arr(name, a[0], "X")
        if X.ndim != 2:
            err(name, "X ماتریس باشد")
        typ = text_arg(name, a[1], "type",
                       ["shannon", "logenergy", "threshold",
                        "sure", "norm"])
        p = scalar(name, a[2], "p") if len(a) >= 3 else None
        v = X.ravel()
        if typ == "shannon":
            s = v ** 2
            s = s[s > 0]
            return np.array([[float(-np.sum(
                s * np.log(s)))]])
        if typ == "logenergy":
            s = v ** 2
            s = s[s > 0]
            return np.array([[float(np.sum(np.log(s)))]])
        if typ == "threshold":
            if p is None:
                err(name, "برای threshold پارامتر p لازم است")
            return np.array([[float(np.sum(
                np.abs(v) > p))]])
        if typ == "sure":
            if p is None:
                err(name, "برای sure پارامتر p لازم است")
            return np.array([[float(
                len(v) - 2 * np.sum(np.abs(v) <= p)
                + np.sum(np.minimum(v ** 2, p ** 2)))]])
        if p is None or p <= 0:
            err(name, "برای norm پارامتر p مثبت لازم است")
        return np.array([[float(np.sum(np.abs(v) ** p))]])

    def b_wmspca(it, a):
        name = "wmspca"
        need(name, a, 1)
        X = arr(name, a[0], "X")
        if X.ndim != 2 or min(X.shape) < 2:
            err(name, "X ماتریس چندسیگناله باشد")
        # signals in rows; wavelet PCA: DWT each row,
        # PCA on approximation+details, retain components
        # explaining >= threshold (default 90%)
        wname, level, thresh = "db2", None, 0.9
        rest = list(a[1:])
        if rest and text_of(rest[0]) is not None and \
                text_of(rest[0]).lower() not in (
                    "level", "threshold", "wavelet"):
            wname = text_of(rest[0])
            rest = rest[1:]
        if rest and text_of(rest[0]) is None:
            try:
                level = int_of(name, rest[0], "level",
                               1, 30)
                rest = rest[1:]
            except EvalError:
                pass
        if rest:
            o = opts_of(name, rest,
                        ["Level", "Threshold", "Wavelet",
                         "NbComp"])
            if "Level" in o:
                level = int_of(name, o["Level"], "Level",
                               1, 30)
            if "Threshold" in o:
                thresh = scalar(name, o["Threshold"],
                                "Threshold")
            if "Wavelet" in o:
                wname = text_arg(name, o["Wavelet"],
                                 "Wavelet")
            nbcomp = int_of(name, o["NbComp"], "NbComp",
                            1, 10000) if "NbComp" in o \
                else None
        else:
            nbcomp = None
        if not (0 < thresh <= 1):
            err(name, "Threshold میان صفر و یک باشد")
        n_sig, ns = X.shape
        if level is None:
            level = max(1, int(math.floor(
                math.log2(ns))) - 1)
        _, lod, hid, lor, hir = filters_of(name, wname)
        # coefficient matrix (signals x coeffs)
        coeffs, sizes = [], None
        for s in range(n_sig):
            cur = X[s].copy()
            ds = []
            sz = [ns]
            for _ in range(level):
                ca, cd = dwt1(cur, lod, hid, "per")
                ds.append(cd)
                cur = ca
                sz.append(len(cur))
            sizes = sz
            coeffs.append(np.concatenate(
                [cur] + ds[::-1]))
        C = np.array(coeffs)
        mu = C.mean(axis=0)
        Cc = C - mu
        U, S, Vt = np.linalg.svd(Cc, full_matrices=False)
        var = S ** 2
        ratio = var / var.sum() if var.sum() > 0 else \
            np.zeros_like(var)
        if nbcomp is not None:
            k = min(nbcomp, len(S))
        else:
            cum = np.cumsum(ratio)
            k = int(np.searchsorted(cum, thresh) + 1)
            k = max(1, min(k, len(S)))
        Crec = mu + (U[:, :k] * S[:k]) @ Vt[:k]
        # inverse DWT per signal
        Xrec = np.zeros_like(X)
        for s in range(n_sig):
            pos = 0
            approx = Crec[s, :sizes[-1]]
            pos = sizes[-1]
            details = {}
            for lev in range(level, 0, -1):
                ln = sizes[lev]
                details[lev] = Crec[s, pos:pos + ln]
                pos += ln
            cur = approx
            for lev in range(level, 0, -1):
                cur = idwt1(cur, details[lev], lor, hir,
                            sizes[lev - 1], "per")
            Xrec[s] = cur[:ns]
        out = struct_of([
            ("wname", wname),
            ("level", np.array([[float(level)]])),
            ("nbcomp", np.array([[float(k)]])),
            ("explained", row(ratio * 100)),
            ("coeff", C),
            ("scores", U * S),
            ("loadings", Vt.T),
            ("mean", row(mu)),
        ])
        return multi_out(it, [Xrec, out])

    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("dwt3", b_dwt3,
        "wt = dwt3(x,wname)\n"
        "تجزیهٔ سه‌بعدی تک‌سطحی؛ wt.dec سلول 2x2x2.\n"
        "مثال: X=reshape(1:64,4,4,4); wt=dwt3(X,'db1'); "
        "s=wt.sizeINI(1)")
    reg("idwt3", b_idwt3,
        "x = idwt3(wt)\nبازسازی سه‌بعدی از ساختار dwt3.\n"
        "مثال: X=reshape(1:64,4,4,4); "
        "Y=idwt3(dwt3(X,'db1')); s=Y(1,1,1)")
    reg("wavedec3", b_wavedec3,
        "wdec = wavedec3(x,level,wname)\n"
        "تجزیهٔ سه‌بعدی چندسطحی؛ dec شمار 7*level+1.\n"
        "مثال: X=reshape(1:64,4,4,4); "
        "w=wavedec3(X,2,'db1'); s=numel(w.dec)")
    reg("waverec3", b_waverec3,
        "x = waverec3(wdec[,type,n])\n"
        "بازسازی سه‌بعدی چندسطحی.\n"
        "مثال: X=reshape(1:64,4,4,4); "
        "Y=waverec3(wavedec3(X,2,'db1')); s=Y(2,1,1)")
    reg("modwtvar", b_modwtvar,
        "[wvar,wvarCI] = modwtvar(x,wname,level)\n"
        "واریانس چندمقیاسی MODWT با بازهٔ اطمینان.\n"
        "مثال: [v,ci]=modwtvar(1:32,'db1',3); s=numel(v)",
        (-1, 2))
    reg("modwtcorr", b_modwtcorr,
        "[wcorr,wcorrCI] = modwtcorr(x,y,wname,level)\n"
        "همبستگی چندمقیاسی MODWT.\n"
        "مثال: [r,ci]=modwtcorr(1:32,1:32,'db1',3); "
        "s=r(1)", (-1, 2))
    reg("modwtxcorr", b_modwtxcorr,
        "[wxcorr,lags] = modwtxcorr(x,y,wname,level)\n"
        "همبستگی متقاطع موجکی MODWT.\n"
        "مثال: [c,l]=modwtxcorr(1:16,1:16,'db1',2); "
        "s=numel(c)", (-1, 2))
    reg("dualtree", b_dualtree,
        "[a,d] = dualtree(x[,Name,Value])\n"
        "تبدیل موجک مختلط درخت دوگانهٔ Kingsbury.\n"
        "مثال: [a,d]=dualtree(1:32,'Level',3); "
        "s=numel(d)", (-1, 2))
    reg("idualtree", b_idualtree,
        "xrec = idualtree(a,d[,Name,Value])\n"
        "وارون تبدیل درخت دوگانه.\n"
        "مثال: [a,d]=dualtree(1:32,'Level',3); "
        "y=idualtree(a,d); s=y(1)")
    reg("dddtree", b_dddtree,
        "wt = dddtree(typetree,x,level,fname)\n"
        "تبدیل درخت دوگانه و چگالی دوگانهٔ یک‌بعدی.\n"
        "مثال: wt=dddtree('cplxdt',1:32,3,'db2'); "
        "s=wt.level")
    reg("idddtree", b_idddtree,
        "xrec = idddtree(wt)\nوارون dddtree.\n"
        "مثال: wt=dddtree('dwt',1:32,3,'db2'); "
        "y=idddtree(wt); s=y(1)")
    reg("haart", b_haart,
        "[a,d] = haart(x[,level][,integerflag])\n"
        "تبدیل Haar یک‌بعدی.\n"
        "مثال: [a,d]=haart([1 2 3 4],1); s=a(1)",
        (-1, 2))
    reg("ihaart", b_ihaart,
        "x = ihaart(a,d[,level][,integerflag])\n"
        "وارون تبدیل Haar.\n"
        "مثال: [a,d]=haart([1 2 3 4],1); "
        "y=ihaart(a,d); s=y(1)")
    reg("dwpt", b_dwpt,
        "[wpt,l,packetlevels,f] = dwpt(X,wname)\n"
        "تبدیل بستهٔ موجک چندسیگناله.\n"
        "مثال: [w,l]=dwpt(1:32,'db1','Level',3); "
        "s=numel(w)", (-1, 5))
    reg("idwpt", b_idwpt,
        "Xrec = idwpt(wpt,l,wname)\nوارون dwpt.\n"
        "مثال: [w,l]=dwpt(1:32,'db1','Level',3); "
        "y=idwpt(w,l,'db1'); s=y(1)")
    reg("dwtleader", b_dwtleader,
        "[out,zeta] = dwtleader(x,wname)\n"
        "برآورد رهبران موجکی چندفرکتالی.\n"
        "مثال: o=dwtleader(sin(1:128),'db2'); s=o.c1",
        (-1, 2))
    reg("wfbm", b_wfbm,
        "x = wfbm(H,len)\nسنتز حرکت براونی کسری.\n"
        "مثال: rng(1); x=wfbm(0.6,16); s=numel(x)")
    reg("wfbmesti", b_wfbmesti,
        "hest = wfbmesti(X)\n"
        "سه برآورد شاخص Hurst حرکت براونی کسری.\n"
        "مثال: rng(1); h=wfbmesti(wfbm(0.6,512)); s=h(3)")
    reg("wvarchg", b_wvarchg,
        "[pts,segvar] = wvarchg(x)\n"
        "نقطه‌های تغییر واریانس.\n"
        "مثال: p=wvarchg([ones(1,32) 10*randn(1,32)]); "
        "s=numel(p)", (-1, 2))
    reg("wmpdictionary", b_wmpdictionary,
        "[mpdict,nbvect,lst,longs] = wmpdictionary(N)\n"
        "فرهنگ تعقیب تطبیقی.\n"
        "مثال: [d,nb]=wmpdictionary(16,'lstcpt',"
        "{'dct','RnIdent'}); s=size(d,2)", (-1, 4))
    reg("wmpalg", b_wmpalg,
        "[yfit,r,coeff,iopt,qual] = wmpalg('OMP',y,mpdict)\n"
        "تعقیب تطبیقی متعامد.\n"
        "مثال: d=wmpdictionary(8,'lstcpt',{'RnIdent'}); "
        "[yf,r,c,io]=wmpalg('OMP',[1 0 0 0 0 0 0 0]',d,"
        "'itermax',1); s=io(1)", (-1, 5))
    reg("wfusimg", b_wfusimg,
        "xfus = wfusimg(X1,X2,wname,level,afusmeth,"
        "dfusmeth)\nادغام دو تصویر با موجک.\n"
        "مثال: X=magic(8); Y=wfusimg(X,X,'db1',2,"
        "'mean','mean'); s=Y(1,1)", (-1, 4))
    reg("wfusmat", b_wfusmat,
        "xfus = wfusmat(x1,x2,fusmeth)\n"
        "ادغام دو ماتریس عنصر‌به‌عنصر.\n"
        "مثال: y=wfusmat([1 5],[3 2],'max'); s=y(2)")
    reg("frq2scal", b_frq2scal,
        "scal = frq2scal(f,wname,delta)\n"
        "تبدیل بسامد به مقیاس موجک.\n"
        "مثال: s=frq2scal(0.25,'db1',1)")
    reg("wkeep1", b_wkeep1,
        "y = wkeep1(x,length[,first][,dim])\n"
        "نگه‌داشتن بخشی از بردار یا ماتریس.\n"
        "مثال: y=wkeep1(1:10,4); s=y(1)")
    reg("wnoise2", b_wnoise2,
        "x = wnoise2(fun,n,sqrt_snr)\n"
        "تصویر آزمون نویزی دوبعدی.\n"
        "مثال: rng(1); x=wnoise2(1,8,2); s=size(x,1)")
    reg("wentropy2", b_wentropy2,
        "e = wentropy2(X,type[,p])\nآنتروپی موجکی دوبعدی.\n"
        "مثال: s=wentropy2([1 2;3 4],'shannon')")
    reg("wmspca", b_wmspca,
        "[Xrec,info] = wmspca(X,wname,level)\n"
        "PCA چندسیگناله در حوزهٔ موجک.\n"
        "مثال: [y,info]=wmspca(randn(4,32),'db1',2); "
        "s=info.nbcomp", (-1, 2))
    return S
