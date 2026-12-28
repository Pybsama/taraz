"""گام ۴۱۴ — نام‌های نبودهٔ خانوادهٔ Wavelet Toolbox (Lane 2).

شاهد (fuzz414_wavelet.py، سه بذر 414414 و 2718 و 42): فازینگ
دیفرانسیلی هستهٔ عددی موجک در برابر قرارداد مستند MathWorks و
مرجع مستقل کدشده از تعریف ریاضی در فازر (PyWavelets روی ماشین
نصب نیست): فرم‌های بستهٔ فیلترهای Haar و db2 در ترتیب MATLAB
‏(LoD = [(1-sqrt3) (3-sqrt3) (3+sqrt3) (1+sqrt3)]/(4 sqrt2) و
HiD[k] = -(-1)^k LoD[lf-1-k] و LoR و HiR وارونه‌ها)، تحلیل
c[k] = sum_m F[m] x_ext[2k+1-m] با گسترش متقارن نیم‌نقطه‌ای
('sym'، پیش‌فرض مستند dwtmode) و floor((n+lf-1)/2) ضریب،
سنتز با بالابردن نمونه و کانولوشن LoR و HiR و برش lf-2 نمونه
(بازسازی کامل دقیق)، آستانه‌گذاری نرم و سخت، فرم‌های بستهٔ
thselect، MODWT دایره‌ای با فیلترهای تقسیم بر sqrt(2)، و
wavefun با پالایش دقیق dyadic.

پیش از این گام dwt و idwt و wfilters (هسته) و wavedec و waverec
(فاز ۱۷۶، فقط Haar) بودند و ۳۷ نام زیر غایب بودند (exist صفر)؛
این ماژول همان‌ها را واقعی می‌سازد و نام موجودی را override
نمی‌کند: بازسازی و استخراج ضریب (wrcoef و upcoef و detcoef و
appcoef و صورت‌های دوبعدی)، dwt2 و idwt2 و wavedec2 و waverec2،
ابزارها (wfiltinfo و dwtmode و wmaxlev و dyaddown و dyadup و
wextend و wcodemat و wavefun و orthfilt و qmf و wenergy و
wenergy2 و wentropy)، آستانه و نویززدایی (wthresh و thselect و
wthrmngr و ddencmp و wden و wdencmp)، بستهٔ موجک (wpdec و
wpcoef و wprcoef روی struct با فیلدهای wname و ent و depth و
signal_length و nodes؛ گرهٔ ریشه ۰ و فرزندان 2n+1 و 2n+2) و
MODWT ‏(modwt و imodwt و modwtmra).

مانده‌های صادقانه در fuzz414-fa.md است: فقط haar و db1 و db2
(خانواده‌های db3 و sym و coif و bior نیستند)، wfilters و dwt و
idwt و wavedec هستهٔ پیشین با ترتیب فیلتر db2 وارونه و گسترش
تمام‌نقطه‌ای از قرارداد MATLAB دورند و این ماژول آن‌ها را دست
نمی‌زند، dwtmode فقط وضعیت را نگه می‌دارد و dwt پیشین را عوض
نمی‌کند، و برآوردگر نویز ddencmp (میانهٔ جزئیات Haar جفتی بر
0.6745) و علامت qmf و ترتیب جزئیات wenergy (D1 تا DN) تعریف
ثبت‌شده در help همین ماژول‌اند و با MATLAB سنجیده نشده‌اند.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    multi_out = H["multi_out"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "سیگنال و FFT"
    state = {"mode": "sym"}
    MODES = ("zpd", "sp0", "sp1", "sym", "symw", "asym",
             "asymw", "ppd", "per")

    def err(msg):
        raise EvalError(msg)

    # ---------- argument helpers ----------
    def num_mat(v, name, what):
        a = as_array(v)
        if isinstance(a, str) or not isinstance(a, np.ndarray) \
                or a.dtype == object or a.ndim != 2 \
                or a.size == 0 or np.iscomplexobj(a) \
                or not np.all(np.isfinite(a)):
            err(f"{name}: {what} ماتریس عددی حقیقی متناهی باشد")
        return np.asarray(a, dtype=float)

    def num_vec(v, name, what):
        a = num_mat(v, name, what)
        if min(a.shape) != 1:
            err(f"{name}: {what} بردار عددی باشد")
        return a.ravel(order="F").copy()

    def scalar_num(v, name, what):
        a = num_mat(v, name, what)
        if a.size != 1:
            err(f"{name}: {what} اسکالر عددی باشد")
        return float(a.ravel()[0])

    def scalar_int(v, name, what, lo=None, hi=None):
        x = scalar_num(v, name, what)
        if x != int(x) or (lo is not None and x < lo) \
                or (hi is not None and x > hi):
            err(f"{name}: {what} عدد صحیح "
                f"{'دست‌کم ' + str(lo) if lo is not None else ''}"
                f" باشد، {x} آمد")
        return int(x)

    def text_arg(v, name, what):
        t = text_of(v)
        if t is None:
            err(f"{name}: {what} رشته باشد")
        return t.strip()

    def row(v):
        return np.asarray(v, dtype=float).reshape(1, -1)

    def scal(v):
        return np.array([[float(v)]])

    # ---------- filters ----------
    def filters_of(wname, name):
        key = wname.strip().lower()
        if key in ("haar", "db1"):
            lod = np.array([1.0, 1.0]) / np.sqrt(2.0)
            canon = "haar"
        elif key == "db2":
            s = np.sqrt(3.0)
            lod = np.array([1 - s, 3 - s, 3 + s, 1 + s]) \
                / (4.0 * np.sqrt(2.0))
            canon = "db2"
        else:
            err(f"{name}: موجک '{wname}' پشتیبانی نمی‌شود؛ "
                "'haar' یا 'db1' یا 'db2'، یا فیلترها را بده")
        lf = len(lod)
        hid = np.array([-((-1.0) ** k) * lod[lf - 1 - k]
                        for k in range(lf)])
        return canon, lod, hid, lod[::-1].copy(), hid[::-1].copy()

    def parse_filters(args, i, name, kind):
        """args[i] is wname text, or args[i],args[i+1] are the
        Lo/Hi pair for kind 'd' (decomposition) or 'r'
        (reconstruction).  Returns (lod,hid,lor,hir,consumed)."""
        if i >= len(args):
            err(f"{name}: نام موجک یا فیلترها لازم است")
        t = text_of(args[i])
        if t is not None:
            _, lod, hid, lor, hir = filters_of(t, name)
            return lod, hid, lor, hir, 1
        if i + 1 >= len(args):
            err(f"{name}: دو فیلتر Lo و Hi لازم است")
        lo = num_vec(args[i], name, "فیلتر Lo")
        hi = num_vec(args[i + 1], name, "فیلتر Hi")
        if len(lo) != len(hi) or len(lo) < 2:
            err(f"{name}: فیلترها هم‌طول و دست‌کم دو مؤلفه‌اند")
        if kind == "d":
            return lo, hi, lo[::-1].copy(), hi[::-1].copy(), 2
        return lo[::-1].copy(), hi[::-1].copy(), lo, hi, 2

    # ---------- 1-D transform core (sym half-point) ----------
    def dwt1(x, lod, hid):
        n, lf = len(x), len(lod)
        cnt = (n + lf - 1) // 2

        def at(i):
            j = i % (2 * n)
            return x[j if j < n else 2 * n - 1 - j]
        ca = np.array([sum(lod[m] * at(2 * k + 1 - m)
                           for m in range(lf))
                       for k in range(cnt)])
        cd = np.array([sum(hid[m] * at(2 * k + 1 - m)
                           for m in range(lf))
                       for k in range(cnt)])
        return ca, cd

    def idwt1(ca, cd, lor, hir, length):
        ua = np.zeros(2 * len(ca)); ua[::2] = ca
        ud = np.zeros(2 * len(cd)); ud[::2] = cd
        full = np.convolve(ua, lor) + np.convolve(ud, hir)
        return full[len(lor) - 2:len(lor) - 2 + length]

    def wavedec_core(x, level, lod, hid):
        details, cur = [], x
        for _ in range(level):
            cur, d = dwt1(cur, lod, hid)
            details.append(d)
        parts = [cur] + details[::-1]
        C = np.concatenate(parts)
        L = [len(cur)] + [len(d) for d in details[::-1]] \
            + [len(x)]
        return C, L, details

    def parse_cl(a, i, name):
        C = num_vec(a[i], name, "C")
        Lraw = num_vec(a[i + 1], name, "L")
        if len(Lraw) < 3 or np.any(Lraw != np.round(Lraw)) \
                or np.any(Lraw < 1):
            err(f"{name}: L طول‌های صحیح مثبت "
                "[lenA lenD_N ... lenD_1 lenx] باشد")
        L = [int(v) for v in Lraw]
        if sum(L[:-1]) != len(C):
            err(f"{name}: مجموع طول‌های L با شمار C نمی‌خواند")
        return C, L

    def segments(C, L):
        """(approx, [D1..DN]) from C/L bookkeeping."""
        nlev = len(L) - 2
        offs, pos = [], 0
        for ln in L[:-1]:
            offs.append(pos); pos += ln
        approx = C[:L[0]]
        details = []
        for j in range(1, nlev + 1):
            o = offs[nlev - j + 1]
            details.append(C[o:o + L[nlev - j + 1]])
        return approx, details

    def reconstruct(C, L, lor, hir, keep=None):
        """keep=None: all; ('a',N) or ('d',N): one component."""
        nlev = len(L) - 2
        approx, details = segments(C, L)
        cur = approx.copy() if keep is None \
            or keep[0] == "a" else np.zeros_like(approx)
        for j in range(nlev, 0, -1):
            d = details[j - 1] if keep is None \
                or keep == ("d", j) else np.zeros_like(
                    details[j - 1])
            target = L[-1] if j == 1 else L[nlev - (j - 1) + 1]
            cur = idwt1(cur, d, lor, hir, target)
        return cur

    def upcoef_core(kind, x, lor, hir, steps, length=None):
        cur = x
        for s in range(steps):
            f = hir if (kind == "d" and s == 0) else lor
            up = np.zeros(2 * len(cur)); up[::2] = cur
            full = np.convolve(up, f)
            default = 2 * len(cur) - len(f) + 2
            take = length if (length is not None
                              and s == steps - 1) else default
            if take < 1 or take > len(full) - (len(f) - 2):
                err("upcoef: طول خواسته‌شده بیرون بازهٔ "
                    "بازسازی است")
            cur = full[len(f) - 2:len(f) - 2 + take]
        return cur

    # ---------- coefficient extraction / reconstruction ----------
    def wrcoef(it, a):
        name = "wrcoef"
        if len(a) < 4:
            err("wrcoef چهار تا شش ورودی می‌خواهد: "
                "x = wrcoef('a'|'d', C, L, wname, N)")
        kind = text_arg(a[0], name, "نوع").lower()
        if kind not in ("a", "d"):
            err("wrcoef: نوع 'a' یا 'd' باشد")
        C, L = parse_cl(a, 1, name)
        _, _, lor, hir, used = parse_filters(a, 3, name, "r")
        nlev = len(L) - 2
        level = nlev
        if len(a) > 3 + used:
            level = scalar_int(a[3 + used], name, "N", 1, nlev)
        if len(a) > 4 + used:
            err("wrcoef: ورودی اضافه آمد")
        return row(reconstruct(C, L, lor, hir, (kind, level)))

    def upcoef(it, a):
        name = "upcoef"
        if len(a) < 3:
            err("upcoef سه تا شش ورودی می‌خواهد: "
                "y = upcoef('a'|'d', x, wname, N, L)")
        kind = text_arg(a[0], name, "نوع").lower()
        if kind not in ("a", "d"):
            err("upcoef: نوع 'a' یا 'd' باشد")
        x = num_vec(a[1], name, "x")
        _, _, lor, hir, used = parse_filters(a, 2, name, "r")
        steps, length = 1, None
        rest = a[2 + used:]
        if len(rest) >= 1:
            steps = scalar_int(rest[0], name, "N", 1, 30)
        if len(rest) >= 2:
            length = scalar_int(rest[1], name, "L", 1)
        if len(rest) > 2:
            err("upcoef: ورودی اضافه آمد")
        return row(upcoef_core(kind, x, lor, hir, steps, length))

    def detcoef(it, a):
        name = "detcoef"
        if len(a) not in (2, 3):
            err("detcoef دو یا سه ورودی می‌خواهد: "
                "d = detcoef(C, L, N)")
        C, L = parse_cl(a, 0, name)
        _, details = segments(C, L)
        if len(a) == 2:
            return CellArray([[row(d)] for d in details])
        raw = num_vec(a[2], name, "N")
        levels = []
        for v in raw:
            if v != int(v) or not 1 <= int(v) <= len(details):
                err(f"detcoef: N سطحی میان ۱ و "
                    f"{len(details)} باشد")
            levels.append(int(v))
        outs = [row(details[j - 1]) for j in levels]
        return multi_out(it, outs)

    def appcoef(it, a):
        name = "appcoef"
        if len(a) < 3:
            err("appcoef سه تا پنج ورودی می‌خواهد: "
                "a = appcoef(C, L, wname, N)")
        C, L = parse_cl(a, 0, name)
        _, _, lor, hir, used = parse_filters(a, 2, name, "r")
        nlev = len(L) - 2
        level = nlev
        if len(a) > 2 + used:
            level = scalar_int(a[2 + used], name, "N", 1, nlev)
        cur = C[:L[0]].copy()
        for j in range(nlev, level, -1):
            target = L[nlev - (j - 1) + 1]
            cur = upcoef_core("a", cur, lor, hir, 1, target)
        return row(cur)

    # ---------- 2-D core ----------
    def dwt2_core(X, lod, hid):
        def along(M, axis):
            lo = np.apply_along_axis(
                lambda v: dwt1(v, lod, hid)[0], axis, M)
            hi = np.apply_along_axis(
                lambda v: dwt1(v, lod, hid)[1], axis, M)
            return lo, hi
        row_lo, row_hi = along(X, 1)
        ca, cv = along(row_lo, 0)
        ch, cd = along(row_hi, 0)
        return ca, ch, cv, cd

    def idwt2_core(ca, ch, cv, cd, lor, hir, shape):
        def inv_axis(lo, hi, length, axis):
            lo = np.moveaxis(lo, axis, 0)
            hi = np.moveaxis(hi, axis, 0)
            cols = [idwt1(lo[:, j], hi[:, j], lor, hir, length)
                    for j in range(lo.shape[1])]
            return np.moveaxis(np.column_stack(cols), 0, axis)
        row_lo = inv_axis(ca, cv, shape[0], 0)
        row_hi = inv_axis(ch, cd, shape[0], 0)
        return inv_axis(row_lo, row_hi, shape[1], 1)

    def dwt2(it, a):
        name = "dwt2"
        if len(a) < 2:
            err("dwt2 دو یا سه ورودی می‌خواهد: "
                "[cA,cH,cV,cD] = dwt2(X, wname)")
        X = num_mat(a[0], name, "X")
        lod, hid, _, _, used = parse_filters(a, 1, name, "d")
        if len(a) > 1 + used:
            err("dwt2: ورودی اضافه آمد")
        return multi_out(it, list(dwt2_core(X, lod, hid)))

    def idwt2(it, a):
        name = "idwt2"
        if len(a) < 5:
            err("idwt2 پنج تا هشت ورودی می‌خواهد: "
                "x = idwt2(cA,cH,cV,cD,wname,S)")
        parts = [num_mat(a[i], name, "ضریب") for i in range(4)]
        if len({p.shape for p in parts}) != 1:
            err("idwt2: چهار زیرباند هم‌اندازه باشند")
        _, _, lor, hir, used = parse_filters(a, 4, name, "r")
        lf = len(lor)
        shape = (2 * parts[0].shape[0] - lf + 2,
                 2 * parts[0].shape[1] - lf + 2)
        if len(a) > 4 + used:
            s = num_vec(a[4 + used], name, "S")
            if len(s) != 2 or np.any(s != np.round(s)) \
                    or np.any(s < 1):
                err("idwt2: S اندازهٔ [سطر ستون] باشد")
            shape = (int(s[0]), int(s[1]))
        return idwt2_core(*parts, lor, hir, shape)

    def wavedec2_core(X, level, lod, hid):
        details, cur = [], X
        for _ in range(level):
            ca, ch, cv, cd = dwt2_core(cur, lod, hid)
            details.append((ch, cv, cd))
            cur = ca
        parts = [cur.ravel(order="F")]
        S = [cur.shape]
        for ch, cv, cd in details[::-1]:
            parts += [ch.ravel(order="F"), cv.ravel(order="F"),
                      cd.ravel(order="F")]
            S.append(ch.shape)
        S.append(X.shape)
        return np.concatenate(parts), S, details

    def parse_cs(a, i, name):
        C = num_vec(a[i], name, "C")
        Sraw = num_mat(a[i + 1], name, "S")
        if Sraw.shape[1] != 2 or Sraw.shape[0] < 3 \
                or np.any(Sraw != np.round(Sraw)) \
                or np.any(Sraw < 1):
            err(f"{name}: S ماتریس اندازه‌ها باشد")
        S = [(int(r), int(c)) for r, c in Sraw]
        nlev = len(S) - 2
        total = S[0][0] * S[0][1] + sum(
            3 * S[j][0] * S[j][1] for j in range(1, nlev + 1))
        if total != len(C):
            err(f"{name}: اندازه‌های S با شمار C نمی‌خواند")
        return C, S

    def segments2(C, S):
        nlev = len(S) - 2
        pos = 0
        approx = C[:S[0][0] * S[0][1]].reshape(S[0], order="F")
        pos += S[0][0] * S[0][1]
        details = {}  # level -> (H,V,D)
        for j in range(nlev, 0, -1):
            shp = S[nlev - j + 1]
            cnt = shp[0] * shp[1]
            trio = []
            for _ in range(3):
                trio.append(C[pos:pos + cnt].reshape(
                    shp, order="F"))
                pos += cnt
            details[j] = tuple(trio)
        return approx, details

    def reconstruct2(C, S, lor, hir, keep=None):
        nlev = len(S) - 2
        approx, details = segments2(C, S)
        cur = approx.copy() if keep is None \
            or keep[0] == "a" else np.zeros_like(approx)
        kind_idx = {"h": 0, "v": 1, "d": 2}
        for j in range(nlev, 0, -1):
            trio = []
            for idx in range(3):
                if keep is None:
                    trio.append(details[j][idx])
                elif keep[1] == j \
                        and kind_idx.get(keep[0]) == idx:
                    trio.append(details[j][idx])
                else:
                    trio.append(np.zeros_like(details[j][idx]))
            target = S[-1] if j == 1 else S[nlev - (j - 1) + 1]
            cur = idwt2_core(cur, *trio, lor, hir, target)
        return cur

    def wavedec2(it, a):
        name = "wavedec2"
        if len(a) < 3:
            err("wavedec2 سه یا چهار ورودی می‌خواهد: "
                "[C,S] = wavedec2(X,N,wname)")
        X = num_mat(a[0], name, "X")
        level = scalar_int(a[1], name, "N", 1, 30)
        lod, hid, _, _, used = parse_filters(a, 2, name, "d")
        if len(a) > 2 + used:
            err("wavedec2: ورودی اضافه آمد")
        C, S, _ = wavedec2_core(X, level, lod, hid)
        return multi_out(it, [row(C),
                              np.array(S, dtype=float)])

    def waverec2(it, a):
        name = "waverec2"
        if len(a) < 3:
            err("waverec2 سه یا چهار ورودی می‌خواهد: "
                "x = waverec2(C,S,wname)")
        C, S = parse_cs(a, 0, name)
        _, _, lor, hir, used = parse_filters(a, 2, name, "r")
        if len(a) > 2 + used:
            err("waverec2: ورودی اضافه آمد")
        return reconstruct2(C, S, lor, hir)

    def detcoef2(it, a):
        name = "detcoef2"
        if len(a) != 4:
            err("detcoef2 چهار ورودی می‌خواهد: "
                "d = detcoef2('h'|'v'|'d',C,S,N)")
        kind = text_arg(a[0], name, "نوع").lower()
        if kind not in ("h", "v", "d"):
            err("detcoef2: نوع 'h' یا 'v' یا 'd' باشد")
        C, S = parse_cs(a, 1, name)
        level = scalar_int(a[3], name, "N", 1, len(S) - 2)
        _, details = segments2(C, S)
        return details[level][{"h": 0, "v": 1, "d": 2}[kind]]

    def appcoef2(it, a):
        name = "appcoef2"
        if len(a) < 3:
            err("appcoef2 سه تا پنج ورودی می‌خواهد: "
                "a = appcoef2(C,S,wname,N)")
        C, S = parse_cs(a, 0, name)
        _, _, lor, hir, used = parse_filters(a, 2, name, "r")
        nlev = len(S) - 2
        level = nlev
        if len(a) > 2 + used:
            level = scalar_int(a[2 + used], name, "N", 1, nlev)
        approx, _ = segments2(C, S)
        cur = approx
        for j in range(nlev, level, -1):
            z = np.zeros_like(cur)
            target = S[nlev - (j - 1) + 1]
            cur = idwt2_core(cur, z, z, z, lor, hir, target)
        return cur

    def wrcoef2(it, a):
        name = "wrcoef2"
        if len(a) < 4:
            err("wrcoef2 چهار تا شش ورودی می‌خواهد: "
                "x = wrcoef2('a'|'h'|'v'|'d',C,S,wname,N)")
        kind = text_arg(a[0], name, "نوع").lower()
        if kind not in ("a", "h", "v", "d"):
            err("wrcoef2: نوع 'a' یا 'h' یا 'v' یا 'd' باشد")
        C, S = parse_cs(a, 1, name)
        _, _, lor, hir, used = parse_filters(a, 3, name, "r")
        nlev = len(S) - 2
        level = nlev
        if len(a) > 3 + used:
            level = scalar_int(a[3 + used], name, "N", 1, nlev)
        return reconstruct2(C, S, lor, hir, (kind, level))

    def upcoef2(it, a):
        name = "upcoef2"
        if len(a) < 3:
            err("upcoef2 سه تا شش ورودی می‌خواهد: "
                "y = upcoef2('a'|'h'|'v'|'d',X,wname,N,S)")
        kind = text_arg(a[0], name, "نوع").lower()
        if kind not in ("a", "h", "v", "d"):
            err("upcoef2: نوع 'a' یا 'h' یا 'v' یا 'd' باشد")
        X = num_mat(a[1], name, "X")
        _, _, lor, hir, used = parse_filters(a, 2, name, "r")
        rest = a[2 + used:]
        steps, target = 1, None
        if len(rest) >= 1:
            steps = scalar_int(rest[0], name, "N", 1, 30)
        if len(rest) >= 2:
            s = num_vec(rest[1], name, "S")
            if len(s) != 2:
                err("upcoef2: S اندازهٔ [سطر ستون] باشد")
            target = (int(s[0]), int(s[1]))
        lf = len(lor)
        cur = X
        for s_ in range(steps):
            z = np.zeros_like(cur)
            parts = {"a": (cur, z, z, z), "h": (z, cur, z, z),
                     "v": (z, z, cur, z),
                     "d": (z, z, z, cur)}[kind if s_ == 0
                                          else "a"]
            shape = target if (target is not None
                               and s_ == steps - 1) else (
                2 * cur.shape[0] - lf + 2,
                2 * cur.shape[1] - lf + 2)
            cur = idwt2_core(*parts, lor, hir, shape)
        return cur

    # ---------- utilities ----------
    def wfiltinfo(it, a):
        name = "wfiltinfo"
        if len(a) != 1:
            err("wfiltinfo یک ورودی می‌خواهد: "
                "info = wfiltinfo(wname)")
        wname = text_arg(a[0], name, "نام موجک")
        canon, lod, hid, lor, hir = filters_of(wname, name)
        fields = ["Name", "Family", "Length", "LoD", "HiD",
                  "LoR", "HiR", "Orthogonal"]
        info = StructArray(fields, [[{
            "Name": canon,
            "Family": "haar" if canon == "haar" else "db",
            "Length": scal(len(lod)), "LoD": row(lod),
            "HiD": row(hid), "LoR": row(lor), "HiR": row(hir),
            "Orthogonal": scal(1)}]])
        requested = it._nout_stack[-1] \
            if getattr(it, "_nout_stack", None) else 1
        if requested <= 1:
            return info
        return multi_out(it, [row(lod), row(hid), row(lor),
                              row(hir), info])

    def dwtmode(it, a):
        name = "dwtmode"
        if len(a) == 0:
            return state["mode"]
        if len(a) != 1:
            err("dwtmode صفر یا یک ورودی می‌خواهد")
        mode = text_arg(a[0], name, "حالت").lower()
        if mode == "status":
            return state["mode"]
        if mode not in MODES:
            err(f"dwtmode: حالت '{mode}' شناخته نیست؛ یکی از "
                + " و ".join(MODES))
        prev = state["mode"]
        state["mode"] = mode
        return prev

    def wmaxlev(it, a):
        name = "wmaxlev"
        if len(a) != 2:
            err("wmaxlev دو ورودی می‌خواهد: "
                "L = wmaxlev(lenx, wname)")
        n = scalar_int(a[0], name, "lenx", 1)
        if text_of(a[1]) is not None:
            _, lod, _, _, _ = filters_of(text_of(a[1]), name)
            lf = len(lod)
        else:
            lf = scalar_int(a[1], name, "lf", 2)
        if n < lf - 1:
            return scal(0)
        return scal(int(np.floor(np.log2(n / (lf - 1)))))

    def dyad_parse(a, name):
        evenodd, typ = None, None
        for v in a:
            t = text_arg(v, name, "گزینه").lower()
            if t in ("e", "o"):
                evenodd = t
            elif t in ("r", "c", "m"):
                typ = t
            else:
                err(f"{name}: گزینهٔ '{t}' شناخته نیست؛ "
                    "'e' یا 'o' و 'r' یا 'c' یا 'm'")
        return evenodd, typ

    def dyaddown(it, a):
        name = "dyaddown"
        if not 1 <= len(a) <= 3:
            err("dyaddown یک تا سه ورودی می‌خواهد: "
                "y = dyaddown(x,'o'|'e','r'|'c'|'m')")
        X = num_mat(a[0], name, "x")
        evenodd, typ = dyad_parse(a[1:], name)
        start = 0 if (evenodd or "o") == "o" else 1
        if typ is None:
            typ = "m" if min(X.shape) > 1 else (
                "r" if X.shape[1] == 1 else "c")
        if typ == "r":
            return X[start::2, :]
        if typ == "c":
            return X[:, start::2]
        return X[start::2, start::2]

    def dyadup(it, a):
        name = "dyadup"
        if not 1 <= len(a) <= 3:
            err("dyadup یک تا سه ورودی می‌خواهد: "
                "y = dyadup(x,'e'|'o','r'|'c'|'m')")
        X = num_mat(a[0], name, "x")
        evenodd, typ = dyad_parse(a[1:], name)
        # 'e': zeros at even 1-based positions (data at 0::2);
        # 'o': zeros at odd positions (data at 1::2)
        start = 0 if (evenodd or "e") == "e" else 1
        if typ is None:
            typ = "m" if min(X.shape) > 1 else (
                "r" if X.shape[1] == 1 else "c")
        out = np.zeros((2 * X.shape[0] if typ in ("r", "m")
                        else X.shape[0],
                        2 * X.shape[1] if typ in ("c", "m")
                        else X.shape[1]))
        rs = slice(start, None, 2) if typ in ("r", "m") \
            else slice(None)
        cs = slice(start, None, 2) if typ in ("c", "m") \
            else slice(None)
        out[rs, cs] = X
        return out

    def extend_values(x, mode, length):
        n = len(x)

        def at(i):
            if 0 <= i < n:
                return x[i]
            if mode == "zpd":
                return 0.0
            if mode == "sp0":
                return x[0] if i < 0 else x[-1]
            if mode == "sp1":
                if n < 2:
                    return x[0]
                return x[0] + i * (x[1] - x[0]) if i < 0 \
                    else x[-1] + (i - n + 1) * (x[-1] - x[-2])
            if mode in ("ppd", "per"):
                return x[i % n]
            if mode == "sym":
                j = i % (2 * n)
                return x[j if j < n else 2 * n - 1 - j]
            if mode == "symw":
                if n == 1:
                    return x[0]
                j = i % (2 * n - 2)
                return x[j if j < n else 2 * n - 2 - j]
            if mode == "asym":
                if i < 0:
                    return 2 * x[0] - at(-i - 1)
                return 2 * x[-1] - at(2 * n - 1 - i)
            if mode == "asymw":
                if i < 0:
                    return 2 * x[0] - at(-i)
                return 2 * x[-1] - at(2 * n - 2 - i)
            err(f"wextend: حالت '{mode}' شناخته نیست")
        return np.array([at(i)
                         for i in range(-length, n + length)])

    def wextend(it, a):
        name = "wextend"
        if len(a) != 4:
            err("wextend چهار ورودی می‌خواهد: "
                "y = wextend('1d'|'2d'|'ar'|'ac',mode,x,L)")
        typ = text_arg(a[0], name, "نوع").lower()
        mode = text_arg(a[1], name, "حالت").lower()
        if mode not in MODES:
            err(f"wextend: حالت '{mode}' شناخته نیست")
        X = num_mat(a[2], name, "x")
        length = scalar_int(a[3], name, "L", 0)
        if typ == "1d":
            if min(X.shape) != 1:
                err("wextend: در '1d' ورودی بردار باشد")
            col = X.shape[1] == 1 and X.shape[0] > 1
            y = extend_values(X.ravel(order="F"), mode, length)
            return y.reshape(-1, 1) if col else row(y)
        if typ == "ar":
            cols = [extend_values(X[:, j], mode, length)
                    for j in range(X.shape[1])]
            return np.column_stack(cols)
        if typ == "ac":
            rows_ = [extend_values(X[i, :], mode, length)
                     for i in range(X.shape[0])]
            return np.row_stack(rows_)
        if typ == "2d":
            tmp = np.column_stack(
                [extend_values(X[:, j], mode, length)
                 for j in range(X.shape[1])])
            return np.row_stack(
                [extend_values(tmp[i, :], mode, length)
                 for i in range(tmp.shape[0])])
        err(f"wextend: نوع '{typ}' شناخته نیست؛ "
            "'1d' یا '2d' یا 'ar' یا 'ac'")

    def wcodemat(it, a):
        name = "wcodemat"
        if not 2 <= len(a) <= 4:
            err("wcodemat دو تا چهار ورودی می‌خواهد: "
                "y = wcodemat(X,nbcodes,'mat'|'row'|'col',absol)")
        X = num_mat(a[0], name, "X")
        nb = scalar_int(a[1], name, "nbcodes", 2)
        opt = "mat"
        absol = 0
        if len(a) >= 3:
            if text_of(a[2]) is not None:
                opt = text_of(a[2]).strip().lower()
            else:
                absol = scalar_int(a[2], name, "absol", 0, 1)
        if len(a) >= 4:
            absol = scalar_int(a[3], name, "absol", 0, 1)
        if opt not in ("mat", "row", "col"):
            err("wcodemat: گزینه 'mat' یا 'row' یا 'col' باشد")
        V = np.abs(X) if absol else X
        axis = {"mat": None, "row": 1, "col": 0}[opt]
        mn = V.min(axis=axis, keepdims=True)
        mx = V.max(axis=axis, keepdims=True)
        span = np.where(mx > mn, mx - mn, 1.0)
        coded = np.round((V - mn) / span * (nb - 1)) + 1
        return np.where(mx > mn, coded, 1.0)

    def wavefun(it, a):
        name = "wavefun"
        if not 1 <= len(a) <= 2:
            err("wavefun یک یا دو ورودی می‌خواهد: "
                "[phi,psi,x] = wavefun(wname,iter)")
        wname = text_arg(a[0], name, "نام موجک")
        canon, _, _, lor, hir = filters_of(wname, name)
        iters = scalar_int(a[1], name, "iter", 0, 12) \
            if len(a) == 2 else 8
        h, g = lor, hir
        support = len(h) - 1
        if canon == "haar":
            phi_int = np.array([1.0, 0.0])
        else:
            s = np.sqrt(3.0)
            phi_int = np.array([0.0, (1 + s) / 2,
                                (1 - s) / 2, 0.0])
        # exact dyadic refinement, level by level
        vals = phi_int.copy()
        for _ in range(iters):
            new = np.zeros(2 * len(vals) - 1)
            # new[i] = phi(i / 2^level): even i known, odd i
            # from phi(x) = sqrt2 sum_k h[k] phi(2x-k)
            new[0::2] = vals
            for i in range(1, len(new), 2):
                # 2x = i/2^(level-1); phi(2x-k) index in vals
                tot = 0.0
                for k in range(len(h)):
                    idx = i - k * (len(vals) - 1) // support \
                        if support else i
                    # vals grid step 1/2^(level-1) over
                    # [0,support]: index of (i/2^(level-1) - k)
                    # is i - k*2^(level-1); 2^(level-1) =
                    # (len(vals)-1)/support
                    if 0 <= idx < len(vals):
                        tot += h[k] * vals[idx]
                new[i] = np.sqrt(2.0) * tot
            vals = new
        den = 2 ** iters
        x = np.arange(support * den + 1) / den
        phi = vals
        # psi(x) = sqrt2 sum_k g[k] phi(2x-k); phi on finer grid
        psi = np.zeros_like(phi)
        for i in range(len(phi)):
            tot = 0.0
            for k in range(len(g)):
                # index of 2x-k on phi grid: 2i - k*den
                idx = 2 * i - k * den
                if 0 <= idx < len(phi):
                    tot += g[k] * phi[idx]
            psi[i] = np.sqrt(2.0) * tot
        return multi_out(it, [row(phi), row(psi), row(x)])

    def orthfilt(it, a):
        name = "orthfilt"
        if len(a) != 1:
            err("orthfilt یک ورودی می‌خواهد: "
                "[LoD,HiD,LoR,HiR] = orthfilt(wname|LoD)")
        if text_of(a[0]) is not None:
            _, lod, hid, lor, hir = filters_of(
                text_of(a[0]), name)
        else:
            lod = num_vec(a[0], name, "LoD")
            if len(lod) < 2:
                err("orthfilt: LoD دست‌کم دو مؤلفه باشد")
            lf = len(lod)
            hid = np.array([-((-1.0) ** k) * lod[lf - 1 - k]
                            for k in range(lf)])
            lor, hir = lod[::-1].copy(), hid[::-1].copy()
        return multi_out(it, [row(lod), row(hid), row(lor),
                              row(hir)])

    def qmf(it, a):
        name = "qmf"
        if not 1 <= len(a) <= 2:
            err("qmf یک یا دو ورودی می‌خواهد: "
                "y = qmf(w,'even'|'odd')")
        w = num_vec(a[0], name, "w")
        parity = "even"
        if len(a) == 2:
            parity = text_arg(a[1], name, "parity").lower()
            if parity not in ("even", "odd"):
                err("qmf: parity 'even' یا 'odd' باشد")
        lf = len(w)
        y = np.array([((-1.0) ** k) * w[lf - 1 - k]
                      for k in range(lf)])
        return row(y if parity == "even" else -y)

    def wenergy(it, a):
        name = "wenergy"
        if len(a) != 2:
            err("wenergy دو ورودی می‌خواهد: "
                "[Ea,Ed] = wenergy(C,L)")
        C, L = parse_cl(a, 0, name)
        tot = np.sum(C ** 2)
        if tot == 0:
            err("wenergy: انرژی کل صفر است")
        _, details = segments(C, L)
        ea = 100.0 * np.sum(C[:L[0]] ** 2) / tot
        ed = [100.0 * np.sum(d ** 2) / tot for d in details]
        return multi_out(it, [scal(ea), row(ed)])

    def wenergy2(it, a):
        name = "wenergy2"
        if len(a) != 2:
            err("wenergy2 دو ورودی می‌خواهد: "
                "[Ea,Eh,Ev,Ed] = wenergy2(C,S)")
        C, S = parse_cs(a, 0, name)
        tot = np.sum(C ** 2)
        if tot == 0:
            err("wenergy2: انرژی کل صفر است")
        approx, details = segments2(C, S)
        ea = 100.0 * np.sum(approx ** 2) / tot
        eh = ev = ed = 0.0
        for trio in details.values():
            eh += 100.0 * np.sum(trio[0] ** 2) / tot
            ev += 100.0 * np.sum(trio[1] ** 2) / tot
            ed += 100.0 * np.sum(trio[2] ** 2) / tot
        return multi_out(it, [scal(ea), scal(eh), scal(ev),
                              scal(ed)])

    def wentropy(it, a):
        name = "wentropy"
        if not 2 <= len(a) <= 3:
            err("wentropy دو یا سه ورودی می‌خواهد: "
                "e = wentropy(x,'shannon'|'log energy'|"
                "'threshold'|'sure'|'norm',p)")
        x = num_vec(a[0], name, "x")
        typ = text_arg(a[1], name, "نوع").lower()
        p = scalar_num(a[2], name, "p") if len(a) == 3 else None
        s = x ** 2
        if typ == "shannon":
            pos = s[s > 0]
            return scal(-np.sum(pos * np.log(pos)))
        if typ in ("log energy", "logenergy"):
            if np.any(s == 0):
                err("wentropy: در 'log energy' مؤلفهٔ صفر "
                    "لگاریتم ندارد")
            return scal(np.sum(np.log(s)))
        if typ == "threshold":
            if p is None:
                err("wentropy: 'threshold' پارامتر p می‌خواهد")
            return scal(np.sum(np.abs(x) > p))
        if typ == "sure":
            if p is None:
                err("wentropy: 'sure' پارامتر p می‌خواهد")
            return scal(len(x) - np.sum(np.abs(x) <= p)
                        + np.sum(np.minimum(s, p ** 2)))
        if typ == "norm":
            if p is None:
                err("wentropy: 'norm' پارامتر p می‌خواهد")
            return scal(np.sum(np.abs(x) ** p))
        err(f"wentropy: نوع '{typ}' شناخته نیست")

    # ---------- thresholding ----------
    def wthresh_calc(x, sorh, thr):
        if sorh == "h":
            return np.where(np.abs(x) > thr, x, 0.0)
        return np.sign(x) * np.maximum(np.abs(x) - thr, 0.0)

    def wthresh(it, a):
        name = "wthresh"
        if len(a) != 3:
            err("wthresh سه ورودی می‌خواهد: "
                "y = wthresh(x,'s'|'h',thr)")
        X = num_mat(a[0], name, "x")
        sorh = text_arg(a[1], name, "sorh").lower()
        if sorh not in ("s", "h"):
            err("wthresh: sorh 's' یا 'h' باشد")
        thr_mat = num_mat(a[2], name, "thr")
        if thr_mat.size == 1:
            thr = float(thr_mat.ravel()[0])
            if thr < 0:
                err("wthresh: thr نامنفی باشد")
        elif thr_mat.shape == X.shape:
            if np.any(thr_mat < 0):
                err("wthresh: thr نامنفی باشد")
            thr = thr_mat
        else:
            err("wthresh: thr اسکالر یا هم‌اندازهٔ x باشد")
        return wthresh_calc(X, sorh, thr)

    def thselect_calc(x, rule, name):
        n = len(x)
        if rule == "sqtwolog":
            return np.sqrt(2.0 * np.log(n)) if n > 1 else 0.0
        if rule == "minimaxi":
            return 0.0 if n <= 32 else \
                0.3936 + 0.1829 * np.log2(n)
        if rule == "rigrsure":
            sx = np.sort(np.abs(x)) ** 2
            k = np.arange(1, n + 1)
            risks = (n - 2 * k + np.cumsum(sx)
                     + (n - k) * sx) / n
            return float(np.sqrt(sx[np.argmin(risks)]))
        if rule == "heursure":
            if n < 2:
                return 0.0
            eta = (np.sum(x ** 2) - n) / n
            crit = np.sqrt((np.log2(n)) ** 3 / n)
            if eta < crit:
                return thselect_calc(x, "sqtwolog", name)
            return min(thselect_calc(x, "rigrsure", name),
                       thselect_calc(x, "sqtwolog", name))
        err(f"{name}: قاعدهٔ '{rule}' شناخته نیست؛ 'rigrsure' "
            "یا 'heursure' یا 'sqtwolog' یا 'minimaxi'")

    def thselect(it, a):
        name = "thselect"
        if len(a) != 2:
            err("thselect دو ورودی می‌خواهد: "
                "thr = thselect(x,'rigrsure'|'heursure'|"
                "'sqtwolog'|'minimaxi')")
        x = num_vec(a[0], name, "x")
        rule = text_arg(a[1], name, "قاعده").lower()
        return scal(thselect_calc(x, rule, name))

    def wthrmngr(it, a):
        name = "wthrmngr"
        if len(a) != 3:
            err("wthrmngr سه ورودی می‌خواهد: "
                "[thr,sorh,keepapp] = "
                "wthrmngr('den'|'cmp',option,x)")
        kind = text_arg(a[0], name, "نوع").lower()
        if kind not in ("den", "cmp"):
            err("wthrmngr: نوع 'den' یا 'cmp' باشد")
        option = text_arg(a[1], name, "option").lower()
        x = num_vec(a[2], name, "x")
        thr = thselect_calc(x, option, name)
        sorh = "s" if kind == "den" else "h"
        return multi_out(it, [scal(thr), sorh, scal(1)])

    def ddencmp(it, a):
        name = "ddencmp"
        if len(a) != 3:
            err("ddencmp سه ورودی می‌خواهد: "
                "[thr,sorh,keepapp,crit] = "
                "ddencmp('den'|'cmp','wv'|'wp',x)")
        kind = text_arg(a[0], name, "نوع").lower()
        typ = text_arg(a[1], name, "گونه").lower()
        if kind not in ("den", "cmp"):
            err("ddencmp: نوع 'den' یا 'cmp' باشد")
        if typ not in ("wv", "wp"):
            err("ddencmp: گونه 'wv' یا 'wp' باشد")
        x = num_vec(a[2], name, "x")
        if len(x) < 2:
            err("ddencmp: x دست‌کم دو نمونه باشد")
        # noise estimate pinned in help: median absolute Haar
        # detail (pairwise differences / sqrt(2)) over 0.6745
        d1 = (x[0::2][:len(x) // 2] - x[1::2]) / np.sqrt(2.0)
        sigma = np.median(np.abs(d1)) / 0.6745
        thr = sigma * np.sqrt(2.0 * np.log(len(x)))
        sorh = "s" if kind == "den" else "h"
        crit = "sqtwolog" if kind == "den" else "bal"
        return multi_out(it, [scal(thr), sorh, scal(1), crit])

    def wden(it, a):
        name = "wden"
        if len(a) != 6:
            err("wden شش ورودی می‌خواهد: "
                "xd = wden(x,tptr,sorh,scal,N,wname)")
        x = num_vec(a[0], name, "x")
        tptr = text_arg(a[1], name, "tptr").lower()
        sorh = text_arg(a[2], name, "sorh").lower()
        if sorh not in ("s", "h"):
            err("wden: sorh 's' یا 'h' باشد")
        scal_ = text_arg(a[3], name, "scal").lower()
        if scal_ not in ("one", "sln", "mln"):
            err("wden: scal 'one' یا 'sln' یا 'mln' باشد")
        level = scalar_int(a[4], name, "N", 1, 30)
        lod, hid, lor, hir, used = parse_filters(a, 5, name, "d")
        if used != 1:
            err("wden: نام موجک لازم است")
        C, L, details = wavedec_core(x, level, lod, hid)
        sig1 = np.median(np.abs(details[0])) / 0.6745
        new_details = []
        for d in details:
            if scal_ == "one":
                sigma = 1.0
            elif scal_ == "sln":
                sigma = sig1
            else:
                sigma = np.median(np.abs(d)) / 0.6745
            thr = 0.0 if sigma == 0 else sigma * \
                thselect_calc(d / sigma, tptr, name)
            new_details.append(wthresh_calc(d, sorh, thr))
        Cn = np.concatenate([C[:L[0]]]
                            + new_details[::-1])
        xd = reconstruct(Cn, L, lor, hir)
        return multi_out(it, [row(xd), row(Cn),
                              row(np.array(L, dtype=float))])

    def wdencmp(it, a):
        name = "wdencmp"
        if len(a) not in (7, 8):
            err("wdencmp هفت یا هشت ورودی می‌خواهد: "
                "xd = wdencmp('gbl'|'lvd',x,wname,N,thr,"
                "sorh,keepapp)")
        kind = text_arg(a[0], name, "نوع").lower()
        if kind not in ("gbl", "lvd"):
            err("wdencmp: نوع 'gbl' یا 'lvd' باشد")
        if len(a) == 8:  # C,L form
            C, L = parse_cl(a, 1, name)
            lod, hid, lor, hir, used = parse_filters(
                a, 3, name, "d")
            rest = a[3 + used:]
            level = len(L) - 2
            if len(rest) != 4:
                err("wdencmp: صورت C و L چهار ورودی پایانی "
                    "می‌خواهد")
            n_arg = scalar_int(rest[0], name, "N", 1, level)
            if n_arg != level:
                err("wdencmp: N با سطح تجزیهٔ C و L نمی‌خواند")
            thr_arg, sorh_v, keep_v = rest[1], rest[2], rest[3]
            _, details = segments(C, L)
            approx = C[:L[0]]
        else:
            x = num_vec(a[1], name, "x")
            lod, hid, lor, hir, used = parse_filters(
                a, 2, name, "d")
            rest = a[2 + used:]
            if len(rest) != 4:
                err("wdencmp: چهار ورودی پایانی لازم است")
            level = scalar_int(rest[0], name, "N", 1, 30)
            thr_arg, sorh_v, keep_v = rest[1], rest[2], rest[3]
            C, L, details = wavedec_core(x, level, lod, hid)
            approx = C[:L[0]]
        sorh = text_arg(sorh_v, name, "sorh").lower()
        if sorh not in ("s", "h"):
            err("wdencmp: sorh 's' یا 'h' باشد")
        keepapp = scalar_int(keep_v, name, "keepapp", 0, 1)
        thr_vec = num_vec(thr_arg, name, "thr")
        if np.any(thr_vec < 0):
            err("wdencmp: thr نامنفی باشد")
        if kind == "gbl":
            if len(thr_vec) != 1:
                err("wdencmp: در 'gbl' آستانه اسکالر باشد")
            thrs = [thr_vec[0]] * level
        else:
            if len(thr_vec) != level:
                err(f"wdencmp: در 'lvd' آستانه بردار "
                    f"{level}تایی [t1 ... tN] باشد")
            thrs = list(thr_vec)
        new_details = [wthresh_calc(details[j], sorh, thrs[j])
                       for j in range(level)]
        Cn = np.concatenate([
            approx if keepapp else np.zeros_like(approx)]
            + new_details[::-1])
        xd = reconstruct(Cn, L, lor, hir)
        return multi_out(it, [row(xd), row(Cn),
                              row(np.array(L, dtype=float))])

    # ---------- wavelet packet ----------
    WP_FIELDS = ["wname", "ent", "depth", "signal_length",
                 "nodes"]

    def wpdec(it, a):
        name = "wpdec"
        if not 3 <= len(a) <= 4:
            err("wpdec سه یا چهار ورودی می‌خواهد: "
                "t = wpdec(x,N,wname,ent)")
        x = num_vec(a[0], name, "x")
        depth = scalar_int(a[1], name, "N", 0, 12)
        wname = text_arg(a[2], name, "نام موجک")
        canon, lod, hid, _, _ = filters_of(wname, name)
        ent = "shannon"
        if len(a) == 4:
            ent = text_arg(a[3], name, "ent").lower()
            if ent not in ("shannon", "log energy",
                           "threshold", "sure", "norm"):
                err(f"wpdec: ent '{ent}' شناخته نیست")
        nodes = {0: x}
        for d in range(depth):
            for node in range(2 ** d - 1, 2 ** (d + 1) - 1):
                ca, cd = dwt1(nodes[node], lod, hid)
                nodes[2 * node + 1] = ca
                nodes[2 * node + 2] = cd
        ordered = [nodes[i] for i in range(2 ** (depth + 1) - 1)]
        return StructArray(WP_FIELDS, [[{
            "wname": canon, "ent": ent, "depth": scal(depth),
            "signal_length": scal(len(x)),
            "nodes": CellArray([[row(v)] for v in ordered])}]])

    def wp_tree(v, name):
        if not isinstance(v, StructArray) \
                or not set(WP_FIELDS) <= set(v.fields) \
                or v.size != 1:
            err(f"{name}: ورودی نخست درخت wpdec باشد")
        return v.data[0][0]

    def wp_node(tree, v, name):
        depth = int(np.asarray(tree["depth"]).ravel()[0])
        node = scalar_int(v, name, "node", 0,
                          2 ** (depth + 1) - 2)
        return depth, node

    def wpcoef(it, a):
        name = "wpcoef"
        if len(a) != 2:
            err("wpcoef دو ورودی می‌خواهد: "
                "c = wpcoef(tree,node)")
        tree = wp_tree(a[0], name)
        _, node = wp_node(tree, a[1], name)
        cell = tree["nodes"]
        return cell.data[node][0]

    def wprcoef(it, a):
        name = "wprcoef"
        if len(a) != 2:
            err("wprcoef دو ورودی می‌خواهد: "
                "x = wprcoef(tree,node)")
        tree = wp_tree(a[0], name)
        depth, node = wp_node(tree, a[1], name)
        _, lod, hid, lor, hir = filters_of(tree["wname"], name)
        n = int(np.asarray(tree["signal_length"]).ravel()[0])
        lens = [n]
        for _ in range(depth):
            ca, _ = dwt1(np.zeros(lens[-1]), lod, hid)
            lens.append(len(ca))
        cur = np.asarray(tree["nodes"].data[node][0],
                         dtype=float).ravel()
        node_depth = int(np.floor(np.log2(node + 1)))
        nd = node
        for d in range(node_depth, 0, -1):
            z = np.zeros_like(cur)
            if nd % 2 == 0:  # detail child
                cur = idwt1(z, cur, lor, hir, lens[d - 1])
            else:
                cur = idwt1(cur, z, lor, hir, lens[d - 1])
            nd = (nd - 1) // 2
        return row(cur)

    # ---------- MODWT ----------
    def modwt_core(x, lor, hir, level):
        h, g = lor / np.sqrt(2.0), hir / np.sqrt(2.0)
        n = len(x)
        V, rows = x.copy(), []
        for j in range(1, level + 1):
            step = 2 ** (j - 1)
            idx = (np.arange(n)[:, None]
                   - step * np.arange(len(g))[None, :]) % n
            W = V[idx] @ g
            V = V[idx] @ h
            rows.append(W)
        rows.append(V)
        return np.array(rows)

    def imodwt_core(W, lor, hir):
        h, g = lor / np.sqrt(2.0), hir / np.sqrt(2.0)
        level, n = W.shape[0] - 1, W.shape[1]
        V = W[-1].copy()
        for j in range(level, 0, -1):
            step = 2 ** (j - 1)
            idx = (np.arange(n)[:, None]
                   + step * np.arange(len(h))[None, :]) % n
            V = V[idx] @ h + W[j - 1][idx] @ g
        return V

    def modwt(it, a):
        name = "modwt"
        if not 2 <= len(a) <= 5:
            err("modwt دو تا پنج ورودی می‌خواهد: "
                "w = modwt(x,wname,level)")
        X = num_mat(a[0], name, "x")
        if min(X.shape) != 1:
            err("modwt: x بردار باشد")
        col = X.shape[1] == 1 and X.shape[0] > 1
        x = X.ravel(order="F")
        wname = text_arg(a[1], name, "نام موجک")
        _, _, _, lor, hir = filters_of(wname, name)
        level = int(np.floor(np.log2(len(x)))) if len(x) > 1 \
            else 1
        rest = a[2:]
        if rest and text_of(rest[0]) is None:
            level = scalar_int(rest[0], name, "level", 1, 30)
            rest = rest[1:]
        if rest:
            # name-value pairs; only 'circular',true supported
            if len(rest) % 2:
                err("modwt: گزینه‌ها جفت نام-مقدارند")
            for i in range(0, len(rest), 2):
                key = text_arg(rest[i], name, "گزینه").lower()
                if key != "circular":
                    err(f"modwt: گزینهٔ '{key}' شناخته نیست")
                val = scalar_num(rest[i + 1], name, "circular")
                if val != 1:
                    err("modwt: فقط 'circular',true پشتیبانی "
                        "می‌شود")
        W = modwt_core(x, lor, hir, level)
        return W.T if col else W

    def parse_modwt_matrix(a, name):
        W = num_mat(a[0], name, "w")
        wname = text_arg(a[1], name, "نام موجک")
        _, _, _, lor, hir = filters_of(wname, name)
        # rows are levels unless the matrix is taller than wide
        # (column-signal form from modwt)
        transposed = W.shape[0] > W.shape[1]
        return (W.T if transposed else W), lor, hir, transposed

    def imodwt(it, a):
        name = "imodwt"
        if len(a) != 2:
            err("imodwt دو ورودی می‌خواهد: "
                "x = imodwt(w,wname)")
        W, lor, hir, transposed = parse_modwt_matrix(a, name)
        x = imodwt_core(W, lor, hir)
        return x.reshape(-1, 1) if transposed else row(x)

    def modwtmra(it, a):
        name = "modwtmra"
        if len(a) != 2:
            err("modwtmra دو ورودی می‌خواهد: "
                "mra = modwtmra(w,wname)")
        W, lor, hir, transposed = parse_modwt_matrix(a, name)
        rows = []
        for r in range(W.shape[0]):
            W1 = np.zeros_like(W)
            W1[r] = W[r]
            rows.append(imodwt_core(W1, lor, hir))
        M = np.array(rows)
        return M.T if transposed else M

    S = {}

    def add(nm, fn, help_text, arity):
        S[nm] = (fn, help_text, arity, cat)

    add("wrcoef", wrcoef,
        "x = wrcoef('a'|'d',C,L,wname,N)\nبازسازی مؤلفهٔ تقریب "
        "یا جزئیات سطح N از تجزیهٔ wavedec به طول سیگنال اصلی؛ "
        "N پیش‌فرض بیشینه سطح است و صورت فیلتری wrcoef(type,C,L,"
        "LoR,HiR,N) هم هست.\nمثال: [C,L] = wavedec([1 2 3 4],1,"
        "'haar'); x = wrcoef('a',C,L,'haar',1)", (-1, 1))
    add("upcoef", upcoef,
        "y = upcoef('a'|'d',x,wname,N,L)\nبازسازی مستقیم ضرایب "
        "x به اندازهٔ N سطح: گام نخست با LoR برای 'a' و HiR "
        "برای 'd' و گام‌های بعد با LoR؛ L طول نهایی اختیاری "
        "است.\nمثال: y = upcoef('a',[1 2],'haar',1)", (-1, 1))
    add("detcoef", detcoef,
        "d = detcoef(C,L,N)\nضرایب جزئیات سطح N از تجزیهٔ "
        "wavedec؛ بی N سلول همهٔ جزئیات D1 تا DN و با بردار N "
        "خروجی چندگانه است.\nمثال: [C,L] = wavedec([1 2 3 4],1,"
        "'haar'); d = detcoef(C,L,1)", (-1, 8))
    add("appcoef", appcoef,
        "a = appcoef(C,L,wname,N)\nضرایب تقریب سطح N از تجزیهٔ "
        "wavedec؛ N پیش‌فرض بیشینه سطح است.\nمثال: [C,L] = "
        "wavedec([1 2 3 4],1,'haar'); a = appcoef(C,L,'haar',1)",
        (-1, 1))
    add("wfiltinfo", wfiltinfo,
        "info = wfiltinfo(wname)\nاطلاعات فیلتر موجک در struct "
        "با فیلدهای Name و Family و Length و LoD و HiD و LoR و "
        "HiR و Orthogonal؛ صورت [LoD,HiD,LoR,HiR,info] هم هست."
        "\nمثال: info = wfiltinfo('db2')", (1, 5))
    add("dwtmode", dwtmode,
        "mode = dwtmode() یا prev = dwtmode(mode)\nحالت گسترش "
        "مرزی جاری را می‌خواند یا می‌نهد و حالت پیشین را "
        "برمی‌گرداند؛ حالت‌ها zpd و sp0 و sp1 و sym و symw و "
        "asym و asymw و ppd و per و پیش‌فرض sym است. توجه: "
        "dwt هستهٔ پیشین این وضعیت را نمی‌خواند.\nمثال: "
        "prev = dwtmode('sym')", (-1, 1))
    add("wmaxlev", wmaxlev,
        "L = wmaxlev(lenx,wname)\nبیشینه سطح تجزیهٔ معنادار: "
        "floor(log2(lenx/(lf-1))) که lf طول فیلتر است؛ ورودی "
        "دوم می‌تواند خود lf باشد.\nمثال: L = wmaxlev(100,"
        "'db2')", (2, 1))
    add("dyaddown", dyaddown,
        "y = dyaddown(x,'o'|'e','r'|'c'|'m')\nپایین‌برداری "
        "دوتایی: 'o' نمونه‌های فرد و 'e' نمونه‌های زوج را نگه "
        "می‌دارد (پیش‌فرض 'o')؛ 'r' سطرها و 'c' ستون‌ها و 'm' "
        "هر دو.\nمثال: y = dyaddown([1 2 3 4])", (-1, 1))
    add("dyadup", dyadup,
        "y = dyadup(x,'e'|'o','r'|'c'|'m')\nبالابرداری "
        "دوتایی با درج صفر: 'e' صفر در جایگاه‌های زوج "
        "(پیش‌فرض) و 'o' صفر در جایگاه‌های فرد؛ 'r' و 'c' و "
        "'m' جهت را تعیین می‌کنند.\nمثال: y = dyadup([1 2])",
        (-1, 1))
    add("wextend", wextend,
        "y = wextend('1d'|'2d'|'ar'|'ac',mode,x,L)\nگسترش "
        "مرزی به اندازهٔ L از هر سو با حالت mode (zpd و sp0 و "
        "sp1 و sym و symw و asym و asymw و ppd و per)؛ 'ar' "
        "سطر و 'ac' ستون می‌افزاید.\nمثال: y = wextend('1d',"
        "'sym',[1 2 3],2)", (4, 1))
    add("wthresh", wthresh,
        "y = wthresh(x,'s'|'h',thr)\nآستانه‌گذاری نرم ('s': "
        "sign(x)*max(|x|-thr,0)) یا سخت ('h': نگه‌داشتن "
        "|x|>thr).\nمثال: y = wthresh([-2 0.5 3],'s',1)",
        (3, 1))
    add("wthrmngr", wthrmngr,
        "[thr,sorh,keepapp] = wthrmngr('den'|'cmp',option,x)\n"
        "آستانهٔ thselect با قاعدهٔ option و sorh نرم برای "
        "'den' و سخت برای 'cmp' و keepapp یک.\nمثال: "
        "[thr,sorh,keepapp] = wthrmngr('den','sqtwolog',"
        "[1 2 3 4])", (3, 3))
    add("ddencmp", ddencmp,
        "[thr,sorh,keepapp,crit] = ddencmp('den'|'cmp',"
        "'wv'|'wp',x)\nآستانهٔ پیش‌فرض نویززدایی یا فشرده‌سازی: "
        "sigma از میانهٔ قدرمطلق جزئیات Haar جفتی بر 0.6745 و "
        "thr = sigma*sqrt(2*log(n))؛ sorh نرم برای 'den' و "
        "سخت برای 'cmp'.\nمثال: [thr,sorh,keepapp] = "
        "ddencmp('den','wv',[1 2 3 4 5 6 7 8])", (3, 4))
    add("wden", wden,
        "[xd,cxd,lxd] = wden(x,tptr,sorh,scal,N,wname)\n"
        "نویززدایی موجکی: تجزیه تا سطح N و آستانه‌گذاری "
        "جزئیات با قاعدهٔ tptr و مقیاس نویز scal ('one' بی "
        "مقیاس و 'sln' از سطح یک و 'mln' سطح‌به‌سطح، sigma از "
        "میانه بر 0.6745).\nمثال: xd = wden([1 2 3 4 5 6 7 8],"
        "'sqtwolog','s','sln',2,'haar')", (6, 3))
    add("wpdec", wpdec,
        "t = wpdec(x,N,wname,ent)\nتجزیهٔ بستهٔ موجک تا عمق "
        "N در struct با فیلدهای wname و ent و depth و "
        "signal_length و nodes؛ گرهٔ ریشه ۰ و فرزندان تقریب و "
        "جزئیات 2n+1 و 2n+2 و ent پیش‌فرض 'shannon' است.\n"
        "مثال: t = wpdec([1 2 3 4],2,'haar')", (-1, 1))
    add("dwt2", dwt2,
        "[cA,cH,cV,cD] = dwt2(X,wname)\nتبدیل موجک دوبعدی "
        "یک‌سطحی: cH جزئیات افقی (بالاگذر در راستای ستون‌ها) "
        "و cV عمودی و cD قطری؛ صورت فیلتری dwt2(X,LoD,HiD) هم "
        "هست.\nمثال: [cA,cH,cV,cD] = dwt2([1 2;3 4],'haar')",
        (-1, 4))
    add("idwt2", idwt2,
        "x = idwt2(cA,cH,cV,cD,wname,S)\nوارون dwt2؛ S اندازهٔ "
        "بازسازی [سطر ستون] اختیاری است.\nمثال: [cA,cH,cV,cD] "
        "= dwt2([1 2;3 4],'haar'); x = idwt2(cA,cH,cV,cD,"
        "'haar',[2 2])", (-1, 1))
    add("wavedec2", wavedec2,
        "[C,S] = wavedec2(X,N,wname)\nتجزیهٔ موجک دوبعدی "
        "چندسطحی: C بردار [A_N H_N V_N D_N ...] ستون‌محور و S "
        "ماتریس اندازه‌ها.\nمثال: [C,S] = wavedec2([1 2;3 4],"
        "1,'haar')", (-1, 2))
    add("waverec2", waverec2,
        "x = waverec2(C,S,wname)\nبازسازی از تجزیهٔ wavedec2."
        "\nمثال: [C,S] = wavedec2([1 2;3 4],1,'haar'); x = "
        "waverec2(C,S,'haar')", (-1, 1))
    add("appcoef2", appcoef2,
        "a = appcoef2(C,S,wname,N)\nضرایب تقریب سطح N از "
        "تجزیهٔ wavedec2.\nمثال: [C,S] = wavedec2([1 2;3 4],1,"
        "'haar'); a = appcoef2(C,S,'haar',1)", (-1, 1))
    add("detcoef2", detcoef2,
        "d = detcoef2('h'|'v'|'d',C,S,N)\nضرایب جزئیات افقی یا "
        "عمودی یا قطری سطح N از تجزیهٔ wavedec2.\nمثال: "
        "[C,S] = wavedec2([1 2;3 4],1,'haar'); d = "
        "detcoef2('h',C,S,1)", (4, 1))
    add("wrcoef2", wrcoef2,
        "x = wrcoef2('a'|'h'|'v'|'d',C,S,wname,N)\nبازسازی "
        "مؤلفهٔ تقریب یا جزئیات سطح N به اندازهٔ تصویر اصلی."
        "\nمثال: [C,S] = wavedec2([1 2;3 4],1,'haar'); x = "
        "wrcoef2('a',C,S,'haar',1)", (-1, 1))
    add("upcoef2", upcoef2,
        "y = upcoef2('a'|'h'|'v'|'d',X,wname,N,S)\nبازسازی "
        "مستقیم زیرباند X به اندازهٔ N سطح؛ S اندازهٔ نهایی "
        "اختیاری [سطر ستون] است.\nمثال: y = upcoef2('a',"
        "[1 2;3 4],'haar',1)", (-1, 1))
    add("wcodemat", wcodemat,
        "y = wcodemat(X,nbcodes,'mat'|'row'|'col',absol)\n"
        "کدگذاری ماتریس به اعداد صحیح ۱ تا nbcodes با مقیاس "
        "کمینه-بیشینه؛ absol یک یعنی قدرمطلق.\nمثال: y = "
        "wcodemat([1 2;3 4],16)", (-1, 1))
    add("wavefun", wavefun,
        "[phi,psi,x] = wavefun(wname,iter)\nتابع مقیاس و موجک "
        "روی شبکهٔ dyadic با گام 2^-iter روی تکیه‌گاه، با "
        "پالایش دقیق از مقادیر صحیح؛ iter پیش‌فرض ۸ است.\n"
        "مثال: [phi,psi,x] = wavefun('db2',5)", (-1, 3))
    add("orthfilt", orthfilt,
        "[LoD,HiD,LoR,HiR] = orthfilt(wname|LoD)\nچهار فیلتر "
        "متعامد از نام موجک یا از LoD با HiD[k] = "
        "-(-1)^k LoD[lf-1-k] و وارونه‌ها برای بازسازی.\n"
        "مثال: [LoD,HiD,LoR,HiR] = orthfilt('db2')", (1, 4))
    add("qmf", qmf,
        "y = qmf(w,'even'|'odd')\nفیلتر آینه‌ای مربعی: "
        "y[k] = (-1)^k w[lf-1-k] برای 'even' (پیش‌فرض) و "
        "قرینهٔ آن برای 'odd'.\nمثال: y = qmf([1 2 3 4])",
        (-1, 1))
    add("wenergy", wenergy,
        "[Ea,Ed] = wenergy(C,L)\nدرصد انرژی تقریب و جزئیات "
        "D1 تا DN از تجزیهٔ wavedec.\nمثال: [C,L] = "
        "wavedec([1 2 3 4],1,'haar'); [Ea,Ed] = wenergy(C,L)",
        (2, 2))
    add("wenergy2", wenergy2,
        "[Ea,Eh,Ev,Ed] = wenergy2(C,S)\nدرصد انرژی تقریب و "
        "جزئیات افقی و عمودی و قطری (جمع همهٔ سطح‌ها) از "
        "تجزیهٔ wavedec2.\nمثال: [C,S] = wavedec2([1 2;3 4],1,"
        "'haar'); [Ea,Eh,Ev,Ed] = wenergy2(C,S)", (2, 4))
    add("wentropy", wentropy,
        "e = wentropy(x,type,p)\nآنتروپی موجکی: 'shannon' "
        "یعنی -sum(s.*log(s)) با s=x.^2 و 'log energy' یعنی "
        "sum(log(s)) و 'threshold' شمار |x|>p و 'sure' یعنی "
        "n-#{|x|<=p}+sum(min(s,p^2)) و 'norm' یعنی "
        "sum(|x|.^p).\nمثال: e = wentropy([1 2 3],'shannon')",
        (-1, 1))
    add("thselect", thselect,
        "thr = thselect(x,rule)\nآستانهٔ انتخابی با قاعدهٔ "
        "'rigrsure' یا 'heursure' یا 'sqtwolog' "
        "(sqrt(2*log(n))) یا 'minimaxi'.\nمثال: thr = "
        "thselect([1 2 3 4],'sqtwolog')", (2, 1))
    add("wdencmp", wdencmp,
        "[xd,cxd,lxd] = wdencmp('gbl'|'lvd',x,wname,N,thr,"
        "sorh,keepapp)\nنویززدایی یا فشرده‌سازی با آستانهٔ "
        "سراسری ('gbl' اسکالر) یا سطحی ('lvd' بردار "
        "[t1 ... tN] برای D1 تا DN)؛ صورت C و L هم هست و "
        "keepapp صفر تقریب را صفر می‌کند.\nمثال: xd = "
        "wdencmp('gbl',[1 2 3 4 5 6 7 8],'haar',2,0.5,'s',1)",
        (-1, 3))
    add("modwt", modwt,
        "w = modwt(x,wname,level)\nتبدیل موجک گسستهٔ بیشینه "
        "هم‌پوشان دایره‌ای: سطرهای w جزئیات W1 تا Wlevel و "
        "تقریب Vlevel با فیلترهای تقسیم بر sqrt(2)؛ level "
        "پیش‌فرض floor(log2(n)) است.\nمثال: w = modwt("
        "[1 2 3 4 5 6 7 8],'haar',2)", (-1, 1))
    add("imodwt", imodwt,
        "x = imodwt(w,wname)\nوارون modwt؛ سطرهای w سطح‌ها "
        "هستند (صورت ستونی modwt هم پذیرفته است).\nمثال: w = "
        "modwt([1 2 3 4 5 6 7 8],'haar',2); x = imodwt(w,"
        "'haar')", (2, 1))
    add("modwtmra", modwtmra,
        "mra = modwtmra(w,wname)\nتحلیل چندتفکیکی از ضرایب "
        "modwt: سطرها مؤلفه‌های D1 تا Dlevel و Slevel و "
        "جمعشان سیگنال اصلی است.\nمثال: w = modwt("
        "[1 2 3 4 5 6 7 8],'haar',2); mra = modwtmra(w,"
        "'haar')", (2, 1))
    add("wpcoef", wpcoef,
        "c = wpcoef(tree,node)\nضرایب گرهٔ node از درخت "
        "wpdec؛ ریشه ۰ و فرزندان 2n+1 و 2n+2.\nمثال: t = "
        "wpdec([1 2 3 4],2,'haar'); c = wpcoef(t,1)", (2, 1))
    add("wprcoef", wprcoef,
        "x = wprcoef(tree,node)\nبازسازی مؤلفهٔ گرهٔ node از "
        "درخت wpdec به طول سیگنال اصلی.\nمثال: t = wpdec("
        "[1 2 3 4],2,'haar'); x = wprcoef(t,1)", (2, 1))
    return S
