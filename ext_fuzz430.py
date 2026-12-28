"""گام ۴۳۰ — نام‌های نبودهٔ خانوادهٔ RF Toolbox، پارامترهای
شبکه (Lane 2).

شاهد (fuzz430_rf.py، سه بذر 430430 و 2718 و 42): فازینگ
دیفرانسیلی گذر نخست RF در برابر قرارداد مستند MathWorks
(فهرست توابع Data Import and Network Parameters و مثال‌های
عددی صفحه‌های s2y و s2abcd و s2h و s2t و s2s و abcd2s و
abcd2h و h2s و h2g، محدودیت پورت‌ها، z0 پیش‌فرض 50 و
بردار z0 به‌ازای هر نقطهٔ فرکانسی، ترتیب پورت Kconn در
cascadesparams، صورت‌های خاتمهٔ snp2smp و جفت‌بندی
optionهای 1 و 2 و 3 مد مخلوط) و مرجع مستقل در خود فازر
(فرم‌های صریح کتابی از ماتریس Z متعارف، اتصال حوزهٔ Z و
مکمل شور برای cascade و خاتمه، DUT شناخته‌شده برای
de-embed، فرم اسکالر جفتی برای مد مخلوط). پیش از این گام
هر ۳۴ نام زیر غایب بودند (exist صفر) و این ماژول همان‌ها
را واقعی می‌سازد و نام موجودی را override نمی‌کند:
۲۵ تبدیل مستند s2abcd و s2h و s2s و s2t و s2y و s2z و
abcd2s و abcd2h و abcd2y و abcd2z و z2abcd و z2h و z2s و
z2y و y2abcd و y2s و y2z و y2h و h2g و h2s و h2y و h2z و
h2abcd و g2h و t2s، به‌علاوهٔ cascadesparams و
deembedsparams و snp2smp و مد مخلوط s2sdd و s2scd و s2sdc
و s2scc و s2smm و smm2s.

پیاده‌سازی این‌جا حل عمومی رابطهٔ خطی است: هر نمایش
U = M W با U و W گزینش‌های خطی از حالت [V;I] است و تبدیل
با ساخت پایهٔ فضای جواب و حل دستگاه انجام می‌شود، نه
فرم‌های صریح فازر؛ cascade و خاتمه نیز در حوزهٔ موج حل
می‌شوند. نقص D1 کاتالوگ در گام ۴۳۳ بسته شد: تبدیل تکین
(نمایش مقصد وجود ندارد) ماتریس Inf/NaN فرم‌های صریح
مستند را می‌دهد، نه خطا (فرم الحاقی adjugate بر دترمینان
صفرشده). سازنده‌های شیئی sparameters و مانندش (نقص D2)
در ext_compat433.py ساخته شدند.
"""

import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    CellArray = H["CellArray"]
    multi_out = H["multi_out"]
    as_array = H["as_array"]
    cat = "RF و پارامترهای شبکه"

    def err(msg):
        raise EvalError(msg)

    # ---------- input parsing ----------

    def stack(v, name, what="پارامترهای شبکه"):
        a = as_array(v)
        if isinstance(a, str) or not isinstance(a, np.ndarray) \
                or a.dtype == object or a.ndim not in (2, 3) \
                or a.size == 0 or a.shape[0] != a.shape[1]:
            err(f"{name}: {what} آرایهٔ مربعی N-by-N یا "
                "N-by-N-by-M باشد")
        a = np.asarray(a, dtype=complex)
        if a.ndim == 2:
            return a[:, :, None], False
        return a, True

    def unstack(a, was3d):
        return a if was3d else a[:, :, 0]

    def z0_list(v, name, m, what="z0"):
        """Positive real scalar, or vector of length m
        (per-frequency, per the documented note)."""
        a = as_array(v)
        if isinstance(a, str) or not isinstance(a, np.ndarray) \
                or a.dtype == object or np.iscomplexobj(a) \
                and np.any(np.imag(a) != 0):
            err(f"{name}: {what} اسکالر حقیقی مثبت یا بردار "
                "به‌طول شمار نقاط فرکانسی باشد")
        a = np.asarray(a, dtype=float)
        if a.size == 1:
            vals = [float(a.ravel()[0])] * m
        elif a.ndim == 2 and 1 in a.shape and a.size == m:
            vals = [float(x) for x in a.ravel()]
        else:
            err(f"{name}: {what} اسکالر حقیقی مثبت یا بردار "
                "به‌طول شمار نقاط فرکانسی باشد")
        if any(not math.isfinite(x) or x <= 0 for x in vals):
            err(f"{name}: {what} مثبت و متناهی باشد")
        return vals

    def scalar_real(v, name, what):
        a = as_array(v)
        if isinstance(a, str) or not isinstance(a, np.ndarray) \
                or a.size != 1 or np.iscomplexobj(a) \
                and np.imag(a.ravel()[0]) != 0:
            err(f"{name}: {what} اسکالر حقیقی باشد")
        return float(np.real(a.ravel()[0]))

    # ---------- generic linear-relation conversion ----------
    # State x = [V; I] (currents enter every port).  Each
    # representation is U = M W with U = Pu x, W = Pw x.

    def selectors(kind, n, z0):
        I = np.eye(n)
        Z = np.zeros((n, n))
        if kind == "z":
            return np.hstack([I, Z]), np.hstack([Z, I])
        if kind == "y":
            return np.hstack([Z, I]), np.hstack([I, Z])
        if kind == "s":
            c = 1.0 / (2.0 * math.sqrt(z0))
            return (np.hstack([c * I, -c * z0 * I]),
                    np.hstack([c * I, c * z0 * I]))
        if kind == "abcd":
            h = n // 2
            Pu = np.zeros((n, 2 * n))
            Pw = np.zeros((n, 2 * n))
            Pu[:h, :h] = np.eye(h)          # V_a
            Pu[h:, n:n + h] = np.eye(h)     # I_a
            Pw[:h, h:n] = np.eye(h)         # V_b
            Pw[h:, n + h:] = -np.eye(h)     # -I_b
            return Pu, Pw
        if kind == "h":
            Pu = np.zeros((2, 4)); Pw = np.zeros((2, 4))
            Pu[0, 0] = 1; Pu[1, 3] = 1      # V1, I2
            Pw[0, 2] = 1; Pw[1, 1] = 1      # I1, V2
            return Pu, Pw
        if kind == "g":
            Pu = np.zeros((2, 4)); Pw = np.zeros((2, 4))
            Pu[0, 2] = 1; Pu[1, 1] = 1      # I1, V2
            Pw[0, 0] = 1; Pw[1, 3] = 1      # V1, I2
            return Pu, Pw
        if kind == "t":
            # [a1; b1] = T [b2; a2], waves at any real z0
            c = 1.0 / (2.0 * math.sqrt(z0))
            a = np.array([[c, 0, c * z0, 0],
                          [0, c, 0, c * z0]])
            b = np.array([[c, 0, -c * z0, 0],
                          [0, c, 0, -c * z0]])
            return np.vstack([a[0], b[0]]), \
                np.vstack([b[1], a[1]])
        err(f"نمایش ناشناخته {kind}")

    def convert_one(M, frm, to, n, z0_from, z0_to, name):
        Pu, Pw = selectors(frm, n, z0_from)
        Qu, Qw = selectors(to, n, z0_to)
        # basis of solution space: x = X W
        P = np.vstack([Pu, Pw])
        rhs = np.vstack([M, np.eye(n)])
        X = np.linalg.solve(P, rhs)
        A = Qw @ X
        B = Qu @ X
        try:
            out = np.linalg.solve(A.T, B.T).T
        except np.linalg.LinAlgError:
            # Singular conversion (step 433, D1): the
            # documented explicit forms divide every entry
            # by the vanishing denominator (2*s21, C, det),
            # giving an Inf/NaN matrix, not an error.  The
            # adjugate form out = B adj(A)/det(A) with
            # det(A) = 0 is exactly that: every entry is
            # nonzero/0 = Inf or 0/0 = NaN.  adj(A) comes
            # from the SVD, A = U diag(s) V^H, as
            # det(U V^H) V diag(prod_{j != i} s_j) U^H,
            # which is also the zero matrix when the rank
            # drops by more than one (then all entries are
            # NaN, as 0/0 in the explicit forms).
            U, sv, Vh = np.linalg.svd(A)
            prods = np.array([
                np.prod(np.delete(sv, i)) for i in range(n)])
            adj = np.linalg.det(U @ Vh) \
                * (Vh.conj().T * prods) @ U.conj().T
            with np.errstate(all="ignore"):
                out = (B @ adj) / 0.0
        return out

    # name -> (from, to, z0 style, port restriction)
    CONV = {
        "s2abcd": ("s", "abcd", "z0", "even"),
        "s2h": ("s", "h", "z0", "two"),
        "s2s": ("s", "s", "s2s", "any"),
        "s2t": ("s", "t", "none", "two"),
        "s2y": ("s", "y", "z0", "any"),
        "s2z": ("s", "z", "z0", "any"),
        "abcd2s": ("abcd", "s", "z0", "even"),
        "abcd2h": ("abcd", "h", "none", "two"),
        "abcd2y": ("abcd", "y", "none", "even"),
        "abcd2z": ("abcd", "z", "none", "even"),
        "z2abcd": ("z", "abcd", "none", "even"),
        "z2h": ("z", "h", "none", "two"),
        "z2s": ("z", "s", "z0", "any"),
        "z2y": ("z", "y", "none", "any"),
        "y2abcd": ("y", "abcd", "none", "even"),
        "y2s": ("y", "s", "z0", "any"),
        "y2z": ("y", "z", "none", "any"),
        "y2h": ("y", "h", "none", "two"),
        "h2g": ("h", "g", "none", "two"),
        "h2s": ("h", "s", "z0", "two"),
        "h2y": ("h", "y", "none", "two"),
        "h2z": ("h", "z", "none", "two"),
        "h2abcd": ("h", "abcd", "none", "two"),
        "g2h": ("g", "h", "none", "two"),
        "t2s": ("t", "s", "none", "two"),
    }

    def check_ports(name, n, restriction):
        if restriction == "two" and n != 2:
            err(f"{name}: فقط شبکهٔ ۲ پورتی (2-by-2-by-M)")
        if restriction == "even" and n % 2 != 0:
            err(f"{name}: فقط شبکهٔ 2N پورتی با شمار پورت زوج")

    def make_conv(name):
        frm, to, style, restriction = CONV[name]

        def fn(it, a):
            if style == "none":
                if len(a) != 1:
                    err(f"{name}: یک ورودی می‌خواهد")
            elif style == "z0":
                if len(a) not in (1, 2):
                    err(f"{name}: یک یا دو ورودی می‌خواهد: "
                        f"{name}(params) یا {name}(params,z0)")
            else:
                if len(a) not in (1, 2, 3):
                    err(f"{name}: {name}(s_params,z0,z0_new)")
            mats, was3d = stack(a[0], name)
            n, m = mats.shape[0], mats.shape[2]
            check_ports(name, n, restriction)
            if style == "none":
                z_from = [50.0] * m
                z_to = [50.0] * m
            elif style == "z0":
                z_from = z0_list(a[1], name, m) \
                    if len(a) == 2 else [50.0] * m
                z_to = z_from
            else:
                z_from = z0_list(a[1], name, m) \
                    if len(a) >= 2 else [50.0] * m
                if len(a) == 3:
                    zn = scalar_real(a[2], name, "z0_new")
                    if not math.isfinite(zn) or zn <= 0:
                        err(f"{name}: z0_new مثبت و متناهی باشد")
                    z_to = [zn] * m
                else:
                    z_to = [50.0] * m
            out = np.empty_like(mats)
            for k in range(m):
                out[:, :, k] = convert_one(
                    mats[:, :, k], frm, to, n,
                    z_from[k], z_to[k], name)
            return unstack(out, was3d)
        return fn

    # ---------- cascade / de-embed (wave domain) ----------

    def cascade_one(s_list, kconn, name):
        sizes = [S.shape[0] for S in s_list]
        offsets = [0]
        for n in sizes:
            offsets.append(offsets[-1] + n)
        total = offsets[-1]
        S = np.zeros((total, total), dtype=complex)
        for mat, off in zip(s_list, offsets):
            n = mat.shape[0]
            S[off:off + n, off:off + n] = mat
        partner = {}
        for i, k in enumerate(kconn):
            for j in range(k):
                a = offsets[i] + sizes[i] - k + j
                b = offsets[i + 1] + j
                partner[a] = b
                partner[b] = a
        ext = [p for p in range(total) if p not in partner]
        internal = sorted(partner)
        a_map = np.zeros((total, len(ext)), dtype=complex)
        for j, p in enumerate(ext):
            a_map[p, j] = 1
        if internal:
            # a_p = b_partner(p) for internal p
            rows = []
            for p in internal:
                r = -S[partner[p]].copy()
                r[p] += 1
                rows.append(r)
            A = np.array(rows)
            try:
                a_map[internal] = np.linalg.solve(
                    A[:, internal], -A[:, ext])
            except np.linalg.LinAlgError:
                err(f"{name}: اتصال تکین است")
        return S[np.ix_(ext, range(total))] @ a_map

    def cascadesparams(it, a):
        name = "cascadesparams"
        if len(a) < 2:
            err(f"{name}: دست‌کم دو شبکه می‌خواهد")
        args = list(a)
        kconn = None
        # trailing scalar/vector that is not a square stack
        # is Kconn (a 1-port last network is therefore read
        # as Kconn, as in the documented syntax)
        last = as_array(args[-1])
        if isinstance(last, np.ndarray) \
                and last.dtype != object \
                and not (last.ndim in (2, 3)
                         and last.shape[0] == last.shape[1]
                         and last.size > 1):
            if last.size >= 1 and last.ndim == 2 \
                    and 1 in last.shape \
                    and not np.iscomplexobj(last):
                kconn = [float(x) for x in last.ravel()]
                args = args[:-1]
        if len(args) < 2:
            err(f"{name}: دست‌کم دو شبکه می‌خواهد")
        stacks = [stack(v, name) for v in args]
        sizes = [s[0].shape[0] for s in stacks]
        ms = [s[0].shape[2] for s in stacks]
        if len(set(ms)) != 1:
            # a single-frequency network does not broadcast
            err(f"{name}: شمار نقاط فرکانسی همهٔ شبکه‌ها "
                "یکسان باشد")
        m = ms[0]
        was3d = any(s[1] for s in stacks)
        if kconn is None:
            if len(set(sizes)) != 1 or sizes[0] % 2 != 0:
                err(f"{name}: بی Kconn همهٔ شبکه‌ها هم‌اندازه "
                    "و زوج‌پورت باشند")
            kconn = [sizes[0] // 2] * (len(args) - 1)
        elif len(kconn) == 1:
            kconn = kconn * (len(args) - 1)
        elif len(kconn) != len(args) - 1:
            err(f"{name}: Kconn اسکالر یا برداری به‌طول "
                "شمار شبکه‌ها منهای یک باشد")
        for i, k in enumerate(kconn):
            if k != int(k) or k < 1 \
                    or k > min(sizes[i], sizes[i + 1]):
                err(f"{name}: Kconn عدد صحیح مثبت و حداکثر "
                    "شمار پورت هر دو شبکهٔ مجاور باشد")
            kconn[i] = int(k)
        for i, n in enumerate(sizes):
            k_in = kconn[i - 1] if i > 0 else 0
            k_out = kconn[i] if i < len(kconn) else 0
            if k_in + k_out > n:
                err(f"{name}: اتصال‌های دو سوی یک شبکه از "
                    "پورت‌هایش بیشتر است")
        out = []
        for f in range(m):
            out.append(cascade_one(
                [s[0][:, :, f] for s in stacks], kconn, name))
        result = np.stack(out, axis=2) if out else \
            np.zeros((0, 0, m), dtype=complex)
        return unstack(result, was3d)

    def deembedsparams(it, a):
        name = "deembedsparams"
        if len(a) != 3:
            err(f"{name}: سه ورودی می‌خواهد: "
                f"{name}(s_params,s1_params,s3_params)")
        stacks = [stack(v, name) for v in a]
        shapes = [s[0].shape for s in stacks]
        if len(set(shapes)) != 1:
            err(f"{name}: هر سه آرایه هم‌اندازه باشند")
        n, m = shapes[0][0], shapes[0][2]
        check_ports(name, n, "even")
        was3d = any(s[1] for s in stacks)
        out = np.empty(shapes[0], dtype=complex)
        for f in range(m):
            abcds = [convert_one(s[0][:, :, f], "s", "abcd",
                                 n, 50.0, 50.0, name)
                     for s in stacks]
            if not all(np.all(np.isfinite(x)) for x in abcds):
                # a fixture with no ABCD form (singular
                # conversion, now Inf/NaN) cannot de-embed
                err(f"{name}: فیکسچر تکین است")
            try:
                a2 = np.linalg.solve(abcds[1], abcds[0]) \
                    @ np.linalg.inv(abcds[2])
            except np.linalg.LinAlgError:
                err(f"{name}: فیکسچر تکین است")
            out[:, :, f] = convert_one(a2, "abcd", "s", n,
                                       50.0, 50.0, name)
        return unstack(out, was3d)

    # ---------- snp2smp (wave termination) ----------

    def snp2smp(it, a):
        name = "snp2smp"
        if len(a) not in (1, 2, 3, 4):
            err(f"{name}: {name}(s_params,Z0,n2m_index,ZT)")
        mats, was3d = stack(a[0], name)
        n, m = mats.shape[0], mats.shape[2]
        z0 = scalar_real(a[1], name, "Z0") if len(a) >= 2 \
            else 50.0
        if not math.isfinite(z0) or z0 <= 0:
            err(f"{name}: Z0 مثبت و متناهی باشد")
        if len(a) >= 3:
            idx_a = as_array(a[2])
            if isinstance(idx_a, str) \
                    or not isinstance(idx_a, np.ndarray) \
                    or idx_a.ndim != 2 or 1 not in idx_a.shape \
                    or idx_a.size == 0 \
                    or np.iscomplexobj(idx_a):
                err(f"{name}: n2m_index بردار شاخص پورت باشد")
            index = [float(x) for x in idx_a.ravel()]
        else:
            index = [1.0, 2.0]
        if any(x != int(x) or x < 1 or x > n for x in index) \
                or len(set(index)) != len(index):
            err(f"{name}: n2m_index شاخص‌های یکتای 1..{n} باشد")
        keep = [int(x) - 1 for x in index]
        term = [p for p in range(n) if p not in keep]
        # ZT per terminated port per frequency
        zt = {p: [complex(z0)] * m for p in term}
        if len(a) == 4:
            zt = parse_zt(a[3], name, n, m, term, z0)
        out = np.empty((len(keep), len(keep), m),
                       dtype=complex)
        for f in range(m):
            S = mats[:, :, f]
            if not term:
                out[:, :, f] = S[np.ix_(keep, keep)]
                continue
            gamma = np.diag([(zt[p][f] - z0) / (zt[p][f] + z0)
                             if np.isfinite(zt[p][f]) else 1.0
                             for p in term])
            Smm = S[np.ix_(keep, keep)]
            Smt = S[np.ix_(keep, term)]
            Stm = S[np.ix_(term, keep)]
            Stt = S[np.ix_(term, term)]
            try:
                out[:, :, f] = Smm + Smt @ np.linalg.solve(
                    np.eye(len(term)) - gamma @ Stt,
                    gamma @ Stm)
            except np.linalg.LinAlgError:
                err(f"{name}: خاتمه تکین است")
        return unstack(out, was3d)

    def parse_zt(v, name, n, m, term, z0):
        zt = {p: [complex(z0)] * m for p in term}
        if isinstance(v, CellArray):
            flat = [c for row in v.data for c in row]
            if len(flat) != n:
                err(f"{name}: ZT سلولی به‌طول شمار پورت‌ها باشد")
            for p in term:
                cell = as_array(flat[p])
                if isinstance(cell, str) \
                        or not isinstance(cell, np.ndarray) \
                        or cell.ndim != 2 \
                        or 1 not in cell.shape:
                    err(f"{name}: هر خانهٔ ZT اسکالر یا بردار "
                        "به‌طول شمار نقاط فرکانسی باشد")
                if cell.size == 1:
                    zt[p] = [complex(cell.ravel()[0])] * m
                elif cell.size == m:
                    zt[p] = [complex(x) for x in cell.ravel()]
                else:
                    err(f"{name}: هر خانهٔ ZT اسکالر یا بردار "
                        "به‌طول شمار نقاط فرکانسی باشد")
            return zt
        a = as_array(v)
        if isinstance(a, str) or not isinstance(a, np.ndarray) \
                or a.dtype == object or a.ndim != 2 \
                or 1 not in a.shape or a.size == 0:
            err(f"{name}: ZT اسکالر، بردار به‌طول شمار نقاط "
                "فرکانسی، یا سلول به‌طول شمار پورت‌ها باشد")
        if a.size == 1:
            val = complex(a.ravel()[0])
            for p in term:
                zt[p] = [val] * m
        elif a.size == m:
            for p in term:
                zt[p] = [complex(x) for x in a.ravel()]
        else:
            err(f"{name}: ZT اسکالر، بردار به‌طول شمار نقاط "
                "فرکانسی، یا سلول به‌طول شمار پورت‌ها باشد")
        return zt

    # ---------- mixed mode ----------

    def mm_pairs(nports, option, name):
        if option == 1:
            pairs = []
            for base in (0, 1):
                p = base
                while p + 2 < nports:
                    pairs.append((p, p + 2))
                    p += 4
            return pairs
        if option == 2:
            return [(p, p + 1) for p in range(0, nports, 2)]
        if option == 3:
            h = nports // 2
            seq = list(range(h)) \
                + list(range(nports - 1, h - 1, -1))
            return [(seq[p], seq[p + 1])
                    for p in range(0, nports, 2)]
        err(f"{name}: option یکی از 1 و 2 و 3 باشد")

    def mm_transform(pairs, nports, single=None):
        rows = []
        for p, q in pairs:
            r = np.zeros(nports)
            r[p] = 1 / math.sqrt(2)
            r[q] = -1 / math.sqrt(2)
            rows.append(r)
        for p, q in pairs:
            r = np.zeros(nports)
            r[p] = 1 / math.sqrt(2)
            r[q] = 1 / math.sqrt(2)
            rows.append(r)
        if single is not None:
            r = np.zeros(nports)
            r[single] = 1
            rows.append(r)
        return np.array(rows)

    def parse_option(a, name):
        if len(a) == 1:
            return 1
        if len(a) == 2:
            opt = scalar_real(a[1], name, "option")
            if opt not in (1.0, 2.0, 3.0):
                err(f"{name}: option یکی از 1 و 2 و 3 باشد")
            return int(opt)
        err(f"{name}: یک یا دو ورودی می‌خواهد")

    def mm_blocks(mats, option, name):
        n, m = mats.shape[0], mats.shape[2]
        check_ports(name, n, "even")
        pairs = mm_pairs(n, option, name)
        T = mm_transform(pairs, n)
        h = n // 2
        blocks = [np.empty((h, h, m), dtype=complex)
                  for _ in range(4)]
        for f in range(m):
            smm = T @ mats[:, :, f] @ T.T
            blocks[0][:, :, f] = smm[:h, :h]    # dd
            blocks[1][:, :, f] = smm[:h, h:]    # dc
            blocks[2][:, :, f] = smm[h:, :h]    # cd
            blocks[3][:, :, f] = smm[h:, h:]    # cc
        return blocks

    def make_mm(which):
        name = "s2s" + which

        def fn(it, a):
            option = parse_option(a, name)
            mats, was3d = stack(a[0], name)
            blocks = mm_blocks(mats, option, name)
            idx = {"dd": 0, "dc": 1, "cd": 2, "cc": 3}[which]
            return unstack(blocks[idx], was3d)
        return fn

    def s2smm(it, a):
        name = "s2smm"
        mats, was3d = stack(a[0], name) if a else (None, None)
        if mats is None:
            err(f"{name}: یک یا دو ورودی می‌خواهد")
        n, m = mats.shape[0], mats.shape[2]
        if n % 2 == 1:
            if len(a) != 1:
                err(f"{name}: برای شمار پورت فرد option نیست")
            pairs = [(p, p + 1) for p in range(0, n - 1, 2)]
            T = mm_transform(pairs, n, single=n - 1)
            out = np.empty_like(mats)
            for f in range(m):
                out[:, :, f] = T @ mats[:, :, f] @ T.T
            return unstack(out, was3d)
        option = parse_option(a, name)
        blocks = mm_blocks(mats, option, name)
        return multi_out(it, [unstack(b, was3d)
                              for b in blocks])

    def smm2s(it, a):
        name = "smm2s"
        if len(a) not in (4, 5):
            err(f"{name}: {name}(s_dd,s_dc,s_cd,s_cc,option)")
        stacks = [stack(v, name) for v in a[:4]]
        shapes = [s[0].shape for s in stacks]
        if len(set(shapes)) != 1:
            err(f"{name}: هر چهار بلوک هم‌اندازه باشند")
        h, m = shapes[0][0], shapes[0][2]
        option = 1
        if len(a) == 5:
            opt = scalar_real(a[4], name, "option")
            if opt not in (1.0, 2.0, 3.0):
                err(f"{name}: option یکی از 1 و 2 و 3 باشد")
            option = int(opt)
        pairs = mm_pairs(2 * h, option, name)
        T = mm_transform(pairs, 2 * h)
        was3d = any(s[1] for s in stacks)
        out = np.empty((2 * h, 2 * h, m), dtype=complex)
        for f in range(m):
            smm = np.block([[stacks[0][0][:, :, f],
                             stacks[1][0][:, :, f]],
                            [stacks[2][0][:, :, f],
                             stacks[3][0][:, :, f]]])
            out[:, :, f] = T.T @ smm @ T
        return unstack(out, was3d)

    # ---------- registration ----------

    S = {}

    def add(nm, fn, help_text, arity):
        S[nm] = (fn, help_text, arity, cat)

    conv_help = {
        "s2abcd": ("abcd_params = s2abcd(s_params,z0)",
                   "پارامترهای پراکندگی 2N پورتی به ABCD؛ "
                   "z0 پیش‌فرض 50 اهم است و بردار به‌طول شمار "
                   "نقاط فرکانسی نیز می‌شود."),
        "s2h": ("h_params = s2h(s_params,z0)",
                "پارامترهای پراکندگی ۲ پورتی به هیبرید h؛ "
                "z0 پیش‌فرض 50 اهم است."),
        "s2s": ("s_params_new = s2s(s_params,z0,z0_new)",
                "پارامترهای پراکندگی با امپدانس مرجع z0 به "
                "امپدانس مرجع z0_new (پیش‌فرض هر دو 50 اهم)."),
        "s2t": ("t_params = s2t(s_params)",
                "پارامترهای پراکندگی ۲ پورتی به T زنجیره‌ای: "
                "[a1;b1] = T [b2;a2]."),
        "s2y": ("y_params = s2y(s_params,z0)",
                "پارامترهای پراکندگی N پورتی به ادمیتانس Y؛ "
                "z0 پیش‌فرض 50 اهم است و بردار به‌طول شمار "
                "نقاط فرکانسی نیز می‌شود."),
        "s2z": ("z_params = s2z(s_params,z0)",
                "پارامترهای پراکندگی N پورتی به امپدانس Z؛ "
                "z0 پیش‌فرض 50 اهم است."),
        "abcd2s": ("s_params = abcd2s(abcd_params,z0)",
                   "پارامترهای ABCD ‏2N پورتی به پراکندگی؛ "
                   "z0 پیش‌فرض 50 اهم است."),
        "abcd2h": ("h_params = abcd2h(abcd_params)",
                   "پارامترهای ABCD ‏۲ پورتی به هیبرید h."),
        "abcd2y": ("y_params = abcd2y(abcd_params)",
                   "پارامترهای ABCD ‏2N پورتی به ادمیتانس Y."),
        "abcd2z": ("z_params = abcd2z(abcd_params)",
                   "پارامترهای ABCD ‏2N پورتی به امپدانس Z."),
        "z2abcd": ("abcd_params = z2abcd(z_params)",
                   "پارامترهای امپدانس 2N پورتی به ABCD."),
        "z2h": ("h_params = z2h(z_params)",
                "پارامترهای امپدانس ۲ پورتی به هیبرید h."),
        "z2s": ("s_params = z2s(z_params,z0)",
                "پارامترهای امپدانس N پورتی به پراکندگی؛ "
                "z0 پیش‌فرض 50 اهم است."),
        "z2y": ("y_params = z2y(z_params)",
                "پارامترهای امپدانس N پورتی به ادمیتانس Y."),
        "y2abcd": ("abcd_params = y2abcd(y_params)",
                   "پارامترهای ادمیتانس 2N پورتی به ABCD."),
        "y2s": ("s_params = y2s(y_params,z0)",
                "پارامترهای ادمیتانس N پورتی به پراکندگی؛ "
                "z0 پیش‌فرض 50 اهم است."),
        "y2z": ("z_params = y2z(y_params)",
                "پارامترهای ادمیتانس N پورتی به امپدانس Z."),
        "y2h": ("h_params = y2h(y_params)",
                "پارامترهای ادمیتانس ۲ پورتی به هیبرید h."),
        "h2g": ("g_params = h2g(h_params)",
                "پارامترهای هیبرید h ‏۲ پورتی به هیبرید g."),
        "h2s": ("s_params = h2s(h_params,z0)",
                "پارامترهای هیبرید h ‏۲ پورتی به پراکندگی؛ "
                "z0 پیش‌فرض 50 اهم است."),
        "h2y": ("y_params = h2y(h_params)",
                "پارامترهای هیبرید h ‏۲ پورتی به ادمیتانس Y."),
        "h2z": ("z_params = h2z(h_params)",
                "پارامترهای هیبرید h ‏۲ پورتی به امپدانس Z."),
        "h2abcd": ("abcd_params = h2abcd(h_params)",
                   "پارامترهای هیبرید h ‏۲ پورتی به ABCD."),
        "g2h": ("h_params = g2h(g_params)",
                "پارامترهای هیبرید g ‏۲ پورتی به هیبرید h."),
        "t2s": ("s_params = t2s(t_params)",
                "پارامترهای T زنجیره‌ای ۲ پورتی به پراکندگی."),
    }
    example_s = "[0.1 0.2;0.8 0.1]"
    for nm, (sig, desc) in conv_help.items():
        frm = CONV[nm][0]
        ex_in = {"s": example_s, "abcd": "[1 10;0.001 1]",
                 "z": "[60 10;10 60]", "y": "[0.02 -0.005;"
                 "-0.005 0.02]", "h": "[50 0.01;-0.9 0.01]",
                 "g": "[0.02 -0.01;0.9 50]",
                 "t": "[1.2 0.1;0.1 0.8]"}[frm]
        arity = (1, 1) if CONV[nm][2] == "none" else (-1, 1)
        add(nm, make_conv(nm),
            f"{sig}\n{desc} آرایه N-by-N-by-M است و M شمار "
            "نقاط فرکانسی است؛ تبدیل تکین ماتریس Inf/NaN "
            f"فرم‌های صریح مستند را می‌دهد.\nمثال: x = {nm}"
            f"({ex_in})", arity)

    add("cascadesparams", cascadesparams,
        "s_params = cascadesparams(s1,s2,...,Kconn)\n"
        "آبشار شبکه‌های S؛ بی Kconn شبکه‌ها هم‌اندازه و "
        "زوج‌پورت‌اند و نیمهٔ دوم هر یک به نیمهٔ نخست بعدی "
        "وصل می‌شود، با Kconn آخرین Kconn پورت هر شبکه به "
        "نخستین Kconn پورت بعدی وصل می‌شود و Kconn اسکالر "
        "یا بردار به‌طول شمار شبکه‌ها منهای یک است.\n"
        "مثال: x = cascadesparams([0.1 0.2;0.8 0.1],"
        "[0.1 0.2;0.8 0.1])", (-1, 1))
    add("deembedsparams", deembedsparams,
        "s2_params = deembedsparams(s_params,s1_params,"
        "s3_params)\nحذف اثر دو فیکسچر s1 و s3 از اندازه‌گیری "
        "آبشاری 2N پورتی و بازیابی پارامترهای DUT.\n"
        "مثال: x = deembedsparams([0.1 0.2;0.8 0.1],"
        "[0.1 0.2;0.8 0.1],[0.1 0.2;0.8 0.1])",
        (3, 1))
    add("snp2smp", snp2smp,
        "s_params_mp = snp2smp(s_params_np,Z0,n2m_index,ZT)\n"
        "تبدیل و بازترتیب S ‏N پورتی به M پورتی؛ پیش‌فرض "
        "Z0 برابر 50 و n2m_index برابر [1 2] است و پورت‌های "
        "باقی‌مانده با ZT خاتمه می‌یابند (اسکالر، بردار "
        "به‌طول شمار نقاط فرکانسی، یا سلول به‌طول شمار "
        "پورت‌ها).\nمثال: x = snp2smp(eye(3))", (-1, 1))
    for which, fa in (("dd", "تفاضلی"), ("dc", "متقاطع "
                       "تفاضلی از مشترک"), ("cd", "متقاطع "
                       "مشترک از تفاضلی"), ("cc", "مشترک")):
        add("s2s" + which, make_mm(which),
            f"s{which}_params = s2s{which}(s_params,option)\n"
            f"بلوک مد {fa} پارامترهای S تک‌سر 2N پورتی؛ "
            "option ترتیب جفت‌بندی پورت‌هاست (1 پیش‌فرض، "
            "2 و 3).\n"
            f"مثال: x = s2s{which}(eye(4))", (-1, 1))
    add("s2smm", s2smm,
        "[s_dd,s_dc,s_cd,s_cc] = s2smm(s_params,option)\n"
        "پارامترهای S تک‌سر به مد مخلوط؛ برای شمار پورت فرد "
        "پورت‌ها پشت‌سرهم جفت می‌شوند و آخرین پورت تک‌سر "
        "می‌ماند و خروجی یک ماتریس است.\n"
        "مثال: [a,b,c,d] = s2smm(eye(4))", (-1, 4))
    add("smm2s", smm2s,
        "s_params = smm2s(s_dd,s_dc,s_cd,s_cc,option)\n"
        "پارامترهای مد مخلوط N پورتی به S تک‌سر 2N پورتی؛ "
        "option ترتیب جفت‌بندی پورت‌هاست (1 پیش‌فرض، 2 و 3)."
        "\nمثال: x = smm2s(eye(2),zeros(2),zeros(2),eye(2))",
        (-1, 1))
    return S
