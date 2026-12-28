"""گام ۶۰۲ — ماندهٔ مستند Robust Control Toolbox (لاین ۲).

در آغاز این لاین ۴٬۷۸۴ builtin بود و هر نوزده نام این گام
غایب بودند (`exist` صفر؛ هستهٔ کنترل گام ۳۳۰ و `hinfsyn` و
`musyn` از پیش بودند و دست نخوردند). این گام می‌سازد:
makeweight و loopsens و diskmargin و getDGM و getDPM و
dm2gm و gm2dm و augw و h2syn و ncfmargin و lft و lncf و
rncf و ltrsyn و mktito و fitmagfrd و ncfmr و h2synOptions
و hinfsynOptions.

قراردادها از صفحه‌های رسمی MathWorks خوانده شد: makeweight
با بهرهٔ DC و HF و گذر از mag در freq (یا فرکانس تقاطع wc)
و مرتبهٔ N با الگوی باترورث و Ts گسسته؛ loopsens با هشت
تابع حساسیت Si و Ti و Li و So و To و Lo و PSi و CSo و
Poles و Stable در پس‌خور منفی؛ مدل دیسکی diskmargin و
getDGM و getDPM و dm2gm و gm2dm با عامل ضربی
F=(1+α(1-σ)/2 δ)/(1-α(1+σ)/2 δ) و برش‌های محور حقیقی
[gmin,gmax] و فاز از هندسهٔ دیسک و صورت‌های tight و
balanced در getDGM؛ augw با z=[W1 e; W2 u; W3 G u] و
e=w-Gu و گروه‌های ورودی و خروجی U1/U2 و Y1/Y2؛ h2syn
کنترل‌کنندهٔ بهینهٔ H2 گیاه تعمیم‌یافته با دو معادلهٔ
ریکاتی LQG و info.X و info.Y؛ ncfmargin حاشیهٔ هم‌اول
نرمال‌شده b در [0,1] و فرکانس وقوع و صفر و NaN برای حلقهٔ
ناپایدار و sign پیش‌فرض ‎-1؛ lft ضرب ستاره‌ای رد‌هفر با
nu و ny اختیاری؛ lncf و rncf فاکتورگیری هم‌اول نرمال‌شده
چپ و راست با fact و عامل‌ها؛ ltrsyn بازیابی حلقهٔ LQG با
صورت‌های INPUT و OUTPUT و RHO و W اختیاری؛ mktito
گروه‌بندی U1/U2 و Y1/Y2؛ fitmagfrd برازش اندازه با
سامانهٔ پایدار کمینه‌فاز مرتبهٔ ord و پرچم زیر و بالای
داده؛ ncfmr کاهش مرتبه از فاکتورگیری هم‌اول نرمال‌شده؛ و
h2synOptions و hinfsynOptions با جفت‌های نام-مقدار.
انحراف‌ها در fuzz602-fa.md کاتالوگ D1 تا D8 دارند. ثبت با
glob خودکار ext_*.py در mr.py است؛ mr.py و aot.py دست
نخوردند و هیچ نام موجودی override نمی‌شود.
"""

import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    lazy_import = H["lazy_import"]
    cat = "سامانهٔ خطی و کنترل"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def need(name, a, lo, hi=None):
        if len(a) < lo or (hi is not None and len(a) > hi):
            err(name, "شمار ورودی‌ها نادرست است")

    def struct(fields):
        return StructArray(list(fields), [[fields]])

    def is_empty(v):
        if getattr(v, "fields", None) is not None:
            return False
        a = as_array(v)
        return isinstance(a, np.ndarray) and a.size == 0

    def arr(name, v, what="ورودی"):
        a = as_array(v)
        if isinstance(a, str) or not isinstance(a, np.ndarray) \
                or a.dtype == object or a.ndim != 2 \
                or np.iscomplexobj(a) \
                or not np.all(np.isfinite(a)):
            err(name, f"{what} آرایهٔ عددی حقیقی متناهی باشد")
        return np.asarray(a, dtype=float)

    def scalar(name, v, what="ورودی"):
        a = arr(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر باشد")
        return float(a.ravel()[0])

    def text_arg(name, v, what="ورودی"):
        t = text_of(v)
        if t is None:
            err(name, f"{what} رشته باشد")
        return t.strip()

    # ---------- state-space core ----------
    # system tuple (A, B, C, D, Ts); static gain has 0 states

    def parse_sys(name, v, what="سامانه"):
        fields = getattr(v, "fields", None)
        if fields is not None:
            row = v.data[0][0]
            ts = float(np.asarray(row.get("Ts", 0.0), float)
                       .ravel()[0])
            if "A" in row and "B" in row:
                A, B, C, D = (np.asarray(row[k], float)
                              for k in ("A", "B", "C", "D"))
                return (A.reshape(A.shape[0], A.shape[0])
                        if A.size else np.zeros((0, 0)),
                        B.reshape(A.shape[0], D.shape[1]),
                        C.reshape(D.shape[0], A.shape[0]),
                        D, ts), row
            if "Numerator" in row and "Denominator" in row:
                num = np.asarray(row["Numerator"], float).ravel()
                den = np.asarray(row["Denominator"],
                                 float).ravel()
                if den.size == 1:
                    return (np.zeros((0, 0)), np.zeros((0, 1)),
                            np.zeros((1, 0)),
                            np.array([[num[0] / den[0]]]),
                            ts), row
                signal = lazy_import("scipy.signal")
                A, B, C, D = signal.tf2ss(num, den)
                return (np.asarray(A, float), np.asarray(B, float),
                        np.asarray(C, float),
                        np.asarray(D, float), ts), row
            err(name, f"{what} مدل دینامیکی ss یا tf باشد")
        a = arr(name, v, what)
        if a.size == 0:
            err(name, f"{what} تهی نباشد")
        return (np.zeros((0, 0)), np.zeros((0, a.shape[1])),
                np.zeros((a.shape[0], 0)), a, 0.0), {}

    def sys_of(name, v, what="سامانه"):
        return parse_sys(name, v, what)[0]

    def dims(s):
        return s[3].shape  # (outputs, inputs)

    def make_sys(s, extra=None):
        A, B, C, D, ts = s
        fields = {"A": A, "B": B, "C": C, "D": D,
                  "Ts": np.array([[ts]])}
        if D.shape == (1, 1):
            if A.shape[0] == 0:
                fields["Numerator"] = D.copy()
                fields["Denominator"] = np.array([[1.0]])
            else:
                signal = lazy_import("scipy.signal")
                num, den = signal.ss2tf(A, B, C, D)
                num = np.real(num).ravel()
                while num.size > 1 and num[0] == 0:
                    num = num[1:]
                fields["Numerator"] = num.reshape(1, -1)
                fields["Denominator"] = np.real(den).ravel() \
                    .reshape(1, -1)
        if extra:
            fields.update(extra)
        return struct(fields)

    def check_ts(name, s1, s2):
        if s1[4] != s2[4]:
            err(name, "Ts دو سامانه برابر باشد")
        return s1[4]

    def series(name, s2, s1):
        # s2 * s1
        ts = check_ts(name, s1, s2)
        A1, B1, C1, D1, _ = s1
        A2, B2, C2, D2, _ = s2
        if D1.shape[0] != D2.shape[1]:
            err(name, "ابعاد ورودی و خروجی دو سامانه سازگار نیست")
        n1, n2 = A1.shape[0], A2.shape[0]
        A = np.block([[A1, np.zeros((n1, n2))], [B2 @ C1, A2]])
        B = np.vstack([B1, B2 @ D1])
        C = np.hstack([D2 @ C1, C2])
        return A, B, C, D2 @ D1, ts

    def add_sys(name, s1, s2, sign=1.0):
        ts = check_ts(name, s1, s2)
        A1, B1, C1, D1, _ = s1
        A2, B2, C2, D2, _ = s2
        if D1.shape != D2.shape:
            err(name, "ابعاد دو سامانه برابر باشد")
        n1, n2 = A1.shape[0], A2.shape[0]
        A = np.block([[A1, np.zeros((n1, n2))],
                      [np.zeros((n2, n1)), A2]])
        B = np.vstack([B1, B2])
        C = np.hstack([C1, sign * C2])
        return A, B, C, D1 + sign * D2, ts

    def neg_sys(s):
        A, B, C, D, ts = s
        return A, B, -C, -D, ts

    def eye_sys(n, ts=0.0):
        return (np.zeros((0, 0)), np.zeros((0, n)),
                np.zeros((n, 0)), np.eye(n), ts)

    def inv_sys(name, s):
        A, B, C, D, ts = s
        if D.shape[0] != D.shape[1]:
            err(name, "وارون سامانهٔ مربعی می‌خواهد")
        try:
            Di = np.linalg.inv(D)
        except np.linalg.LinAlgError:
            err(name, "ماتریس D وارون‌پذیر نیست و وارون سامانه "
                      "ساخته نمی‌شود")
        if not np.all(np.isfinite(Di)):
            err(name, "ماتریس D وارون‌پذیر نیست")
        return A - B @ Di @ C, B @ Di, -Di @ C, Di, ts

    def hcat(name, s1, s2):
        ts = check_ts(name, s1, s2)
        A1, B1, C1, D1, _ = s1
        A2, B2, C2, D2, _ = s2
        if D1.shape[0] != D2.shape[0]:
            err(name, "شمار خروجی‌های دو سامانه برابر باشد")
        n1, n2 = A1.shape[0], A2.shape[0]
        A = np.block([[A1, np.zeros((n1, n2))],
                      [np.zeros((n2, n1)), A2]])
        B = np.block([[B1, np.zeros((n1, D2.shape[1]))],
                      [np.zeros((n2, D1.shape[1])), B2]])
        C = np.hstack([C1, C2])
        return A, B, C, np.hstack([D1, D2]), ts

    def vcat(name, s1, s2):
        ts = check_ts(name, s1, s2)
        A1, B1, C1, D1, _ = s1
        A2, B2, C2, D2, _ = s2
        if D1.shape[1] != D2.shape[1]:
            err(name, "شمار ورودی‌های دو سامانه برابر باشد")
        n1, n2 = A1.shape[0], A2.shape[0]
        A = np.block([[A1, np.zeros((n1, n2))],
                      [np.zeros((n2, n1)), A2]])
        B = np.vstack([B1, B2])
        C = np.block([[C1, np.zeros((D1.shape[0], n2))],
                      [np.zeros((D2.shape[0], n1)), C2]])
        return A, B, C, np.vstack([D1, D2]), ts

    def block_diag_sys(name, s, k):
        out = s
        for _ in range(k - 1):
            A1, B1, C1, D1, ts = out
            A2, B2, C2, D2, _ = s
            n1, n2 = A1.shape[0], A2.shape[0]
            A = np.block([[A1, np.zeros((n1, n2))],
                          [np.zeros((n2, n1)), A2]])
            B = np.block([[B1, np.zeros((n1, D2.shape[1]))],
                          [np.zeros((n2, D1.shape[1])), B2]])
            C = np.block([[C1, np.zeros((D1.shape[0], n2))],
                          [np.zeros((D2.shape[0], n1)), C2]])
            D = np.block([[D1, np.zeros((D1.shape[0],
                                         D2.shape[1]))],
                          [np.zeros((D2.shape[0],
                                     D1.shape[1])), D2]])
            out = A, B, C, D, ts
        return out

    def lft_ss(name, P, K, nu=None, ny=None):
        A, B, C, D, ts = P
        Ak, Bk, Ck, Dk, _ = K
        check_ts(name, P, K)
        if nu is None:
            nu = min(D.shape[1], Dk.shape[0])
        if ny is None:
            ny = min(D.shape[0], Dk.shape[1])
        if nu < 0 or ny < 0 or nu > D.shape[1] \
                or ny > D.shape[0] or nu > Dk.shape[0] \
                or ny > Dk.shape[1]:
            err(name, "nu و ny با ابعاد دو سامانه سازگار نیست")
        # split K: inputs [y (ny); w2], outputs [u (nu); z2]
        Bk1, Bk2 = Bk[:, :ny], Bk[:, ny:]
        Ck1, Ck2 = Ck[:nu], Ck[nu:]
        Dk11, Dk12 = Dk[:nu, :ny], Dk[:nu, ny:]
        Dk21, Dk22 = Dk[nu:, :ny], Dk[nu:, ny:]
        B1 = B[:, :D.shape[1] - nu] if nu else B
        B2 = B[:, D.shape[1] - nu:] if nu \
            else np.zeros((A.shape[0], 0))
        C1 = C[:D.shape[0] - ny] if ny else C
        C2 = C[D.shape[0] - ny:] if ny \
            else np.zeros((0, A.shape[0]))
        D11 = D[:D.shape[0] - ny, :D.shape[1] - nu]
        D12 = D[:D.shape[0] - ny, D.shape[1] - nu:]
        D21 = D[D.shape[0] - ny:, :D.shape[1] - nu]
        D22 = D[D.shape[0] - ny:, D.shape[1] - nu:]
        try:
            M = np.linalg.inv(np.eye(nu) - Dk11 @ D22)
            N = np.linalg.inv(np.eye(ny) - D22 @ Dk11)
        except np.linalg.LinAlgError:
            err(name, "حلقهٔ جبری اتصال تکین است")
        # u = M(Ck1 xk + Dk11 C2 x + Dk11 D21 w1 + Dk12 w2)
        Acl = np.block([
            [A + B2 @ M @ Dk11 @ C2, B2 @ M @ Ck1],
            [Bk1 @ N @ C2, Ak + Bk1 @ D22 @ M @ Ck1]])
        Bcl = np.block([
            [B1 + B2 @ M @ Dk11 @ D21, B2 @ M @ Dk12],
            [Bk1 @ N @ D21, Bk2 + Bk1 @ D22 @ M @ Dk12]])
        Ccl = np.block([
            [C1 + D12 @ M @ Dk11 @ C2, D12 @ M @ Ck1],
            [Dk21 @ N @ C2, Ck2 + Dk21 @ D22 @ M @ Ck1]])
        Dcl = np.block([
            [D11 + D12 @ M @ Dk11 @ D21, D12 @ M @ Dk12],
            [Dk21 @ N @ D21, Dk22 + Dk21 @ D22 @ M @ Dk12]])
        return Acl, Bcl, Ccl, Dcl, ts

    def freq_resp(s, w):
        A, B, C, D, ts = s
        if ts > 0:
            z = np.exp(1j * w * ts)
            if A.shape[0] == 0:
                return D.astype(complex)
            return C @ np.linalg.solve(
                z * np.eye(A.shape[0]) - A, B) + D
        if A.shape[0] == 0:
            return D.astype(complex)
        return C @ np.linalg.solve(
            1j * w * np.eye(A.shape[0]) - A, B) + D

    def hinf_norm(name, s):
        A, B, C, D, ts = s
        if ts > 0:
            err(name, "نرم H∞ گسسته در این گام نیست "
                      "(نقص D8 در fuzz602-fa.md)")
        if A.shape[0] and np.any(np.linalg.eigvals(A).real >= 0):
            return math.inf, float("nan")
        # lower bound from a frequency sweep
        ws = np.concatenate([[0.0], np.logspace(-6, 6, 1200)])
        vals = [np.linalg.svd(freq_resp(s, w),
                              compute_uv=False)[0] for w in ws]
        lo = max(vals + [np.linalg.svd(D, compute_uv=False)[0]
                         if D.size else 0.0])
        w_best = float(ws[int(np.argmax(vals))])

        def has_imag_eig(gam):
            R = gam ** 2 * np.eye(D.shape[1]) - D.T @ D
            try:
                Ri = np.linalg.inv(R)
            except np.linalg.LinAlgError:
                return True
            Abar = A + B @ Ri @ D.T @ C
            Ham = np.block([[Abar, B @ Ri @ B.T],
                            [-C.T @ (np.eye(D.shape[0])
                                     + D @ Ri @ D.T) @ C,
                             -Abar.T]])
            ev = np.linalg.eigvals(Ham)
            scale = max(1.0, np.max(np.abs(ev)))
            return np.any(np.abs(ev.real) < 1e-8 * scale)

        if lo == 0:
            return 0.0, 0.0
        hi = lo * 1.0001 + 1e-12
        while has_imag_eig(hi):
            lo = hi
            hi *= 1.5
            if hi > 1e12:
                err(name, "نرم H∞ همگرا نشد")
        for _ in range(80):
            mid = 0.5 * (lo + hi)
            if has_imag_eig(mid):
                lo = mid
            else:
                hi = mid
        # refine peak frequency near the sweep best
        optimize = lazy_import("scipy.optimize")
        if w_best > 0:
            res = optimize.minimize_scalar(
                lambda lw: -np.linalg.svd(
                    freq_resp(s, math.exp(lw)),
                    compute_uv=False)[0],
                bounds=(math.log(w_best) - 0.2,
                        math.log(w_best) + 0.2),
                method="bounded")
            w_best = math.exp(res.x)
        return hi, w_best

    def care(name, A, B, Q, R):
        linalg = lazy_import("scipy.linalg")
        try:
            X = linalg.solve_continuous_are(A, B, Q, R)
        except Exception:
            err(name, "معادلهٔ ریکاتی جواب پایدارساز ندارد")
        return (X + X.T) / 2

    # ---------- disk geometry ----------
    def disk_pm(gmin, gmax):
        c = (1.0 + gmin * gmax) / (gmin + gmax)
        return math.degrees(math.acos(max(-1.0, min(1.0, c))))

    def dm_to_dgm(alpha, sigma):
        u = alpha * (1 - sigma) / 2
        v = alpha * (1 + sigma) / 2
        if 1 - v == 0 or 1 + v == 0:
            err("dm2gm", "دیسک تکین است")
        return (1 - u) / (1 + v), (1 + u) / (1 - v)

    def dgm_to_dm(gmin, gmax):
        if gmax == gmin:
            err("gm2dm", "بازهٔ بهره تهی است")
        v = (gmax + gmin - 2) / (gmax - gmin)
        u = 1 - gmin - gmin * v
        alpha = u + v
        if alpha == 0:
            return 0.0, 0.0
        return alpha, (v - u) / alpha

    def dm2gm(it, a):
        name = "dm2gm"
        need(name, a, 1, 2)
        alpha = arr(name, a[0], "alpha")
        if np.any(alpha < 0):
            err(name, "alpha نامنفی باشد")
        if len(a) == 1:
            gm = np.empty_like(alpha)
            pm = np.empty_like(alpha)
            for idx in np.ndindex(alpha.shape):
                gmin, gmax = dm_to_dgm(float(alpha[idx]), 0.0)
                gm[idx] = gmax
                pm[idx] = disk_pm(gmin, gmax)
            return multi_out(it, [gm, pm])
        sigma = arr(name, a[1], "sigma")
        try:
            alpha_b, sigma_b = np.broadcast_arrays(alpha, sigma)
        except ValueError:
            err(name, "اندازهٔ alpha و sigma سازگار نیست")
        dgm = np.empty(alpha_b.shape + (2,))
        dpm = np.empty(alpha_b.shape + (2,))
        for idx in np.ndindex(alpha_b.shape):
            gmin, gmax = dm_to_dgm(float(alpha_b[idx]),
                                   float(sigma_b[idx]))
            dgm[idx] = [gmin, gmax]
            p = disk_pm(gmin, gmax)
            dpm[idx] = [-p, p]
        return multi_out(it, [dgm.reshape(-1, 2),
                              dpm.reshape(-1, 2)])

    def gm2dm(it, a):
        name = "gm2dm"
        need(name, a, 1, 1)
        dgm = arr(name, a[0], "DGM")
        if dgm.shape[1] == 1:
            gm = dgm.ravel()
            if np.any(gm < 1):
                err(name, "GM دست‌کم ۱ باشد")
            rows = [(1 / g, g) for g in gm]
        elif dgm.shape[1] == 2:
            rows = [(float(r[0]), float(r[1])) for r in dgm]
        else:
            err(name, "DGM بردار [gmin gmax] یا ماتریس "
                      "دوستونی باشد")
        alpha = np.empty((len(rows), 1))
        sigma = np.empty((len(rows), 1))
        for i, (gmin, gmax) in enumerate(rows):
            if not gmin < 1 < gmax:
                err(name, "gmin < 1 < gmax باشد")
            alpha[i, 0], sigma[i, 0] = dgm_to_dm(gmin, gmax)
        return multi_out(it, [alpha, sigma])

    def getDPM(it, a):
        name = "getDPM"
        need(name, a, 1, 1)
        dgm = arr(name, a[0], "DGM")
        if dgm.shape[1] == 1:
            gm = dgm.ravel()
            if np.any(gm < 1):
                err(name, "GM دست‌کم ۱ باشد")
            rows = [(1 / g, g) for g in gm]
        elif dgm.shape[1] == 2:
            rows = [(float(r[0]), float(r[1])) for r in dgm]
        else:
            err(name, "DGM بردار [gmin gmax] یا ماتریس "
                      "دوستونی باشد")
        out = np.empty((len(rows), 2))
        for i, (gmin, gmax) in enumerate(rows):
            if not gmin < 1 < gmax:
                err(name, "gmin < 1 < gmax باشد")
            p = disk_pm(gmin, gmax)
            out[i] = [-p, p]
        return out

    def _gain_rows(name, v, what):
        if is_empty(v):
            return None
        a = arr(name, v, what)
        if a.shape[1] == 1:
            return [(1 / float(g), float(g)) if what == "GM"
                    else (-float(g), float(g))
                    for g in a.ravel()]
        if a.shape[1] == 2:
            return [(float(r[0]), float(r[1])) for r in a]
        err(name, f"{what} اسکالر یا بردار دوستونی یا ماتریس "
                  "دوستونی باشد")

    def getDGM(it, a):
        name = "getDGM"
        need(name, a, 2, 3)
        mode = text_arg(name, a[2], "mode").lower() \
            if len(a) == 3 else "tight"
        if mode not in ("tight", "balanced"):
            err(name, "mode یکی از 'tight' و 'balanced' باشد")
        gains = _gain_rows(name, a[0], "GM")
        phases = _gain_rows(name, a[1], "PM")
        if gains is None and phases is None:
            err(name, "GM و PM هر دو تهی نباشند")
        n = max(len(gains or []), len(phases or []), 1)
        if gains is not None and len(gains) not in (1, n):
            err(name, "شمار ردیف‌های GM و PM سازگار نیست")
        if phases is not None and len(phases) not in (1, n):
            err(name, "شمار ردیف‌های GM و PM سازگار نیست")
        dgm = np.empty((n, 2))
        dpm = np.empty((n, 2))
        for i in range(n):
            glo, ghi = gains[min(i, len(gains) - 1)] \
                if gains else (None, None)
            pm = max(abs(phases[min(i, len(phases) - 1)][0]),
                     abs(phases[min(i, len(phases) - 1)][1])) \
                if phases else None
            if pm is not None and not 0 <= pm < 180:
                err(name, "PM در [0,180) درجه باشد")
            if glo is not None and not 0 < glo <= 1 <= ghi:
                err(name, "بازهٔ بهره 0 < glo <= 1 <= ghi باشد")
            if mode == "balanced":
                g = 1.0
                if glo is not None:
                    g = max(g, ghi, 1 / glo)
                if pm is not None:
                    g = max(g, math.tan(math.radians(
                        45 + pm / 2)))
                gmin, gmax = 1 / g, g
            else:
                if glo is None:
                    g = math.tan(math.radians(45 + pm / 2))
                    gmin, gmax = 1 / g, g
                elif pm is None or disk_pm(glo, ghi) >= pm:
                    gmin, gmax = glo, ghi
                else:
                    c = math.cos(math.radians(pm))
                    # expand gmin down (ghi fixed) or gmax up
                    cand = []
                    if ghi != c:
                        gmin2 = (c * ghi - 1) / (ghi - c)
                        if gmin2 < glo:
                            cand.append((gmin2, ghi))
                    if glo != c:
                        gmax2 = (c * glo - 1) / (glo - c)
                        if gmax2 > ghi:
                            cand.append((glo, gmax2))
                    if not cand:
                        err(name, "دیسکی با این بهره و فاز نیست")
                    # smallest disk: least log-gain extent
                    gmin, gmax = min(
                        cand,
                        key=lambda r: max(r[1], 1 / r[0]))
            dgm[i] = [gmin, gmax]
            p = disk_pm(gmin, gmax)
            dpm[i] = [-p, p]
        return multi_out(it, [dgm, dpm])

    # ---------- makeweight ----------
    def makeweight(it, a):
        name = "makeweight"
        need(name, a, 3, 5)
        dc = scalar(name, a[0], "dcgain")
        second = arr(name, a[1], "[freq,mag]").ravel()
        if second.size == 1:
            freq, mag = float(second[0]), 1.0
        elif second.size == 2:
            freq, mag = float(second[0]), float(second[1])
        else:
            err(name, "ورودی دوم wc یا [freq,mag] باشد")
        hf = scalar(name, a[2], "hfgain")
        ts = scalar(name, a[3], "Ts") if len(a) >= 4 else 0.0
        order = scalar(name, a[4], "N") if len(a) == 5 else 1.0
        if freq <= 0 or mag <= 0 or dc == 0:
            err(name, "freq و mag مثبت و dcgain ناصفر باشد")
        if not (abs(dc) > mag > abs(hf)
                or abs(dc) < mag < abs(hf)):
            err(name, "|dcgain| و mag و |hfgain| یکنوا باشند")
        if ts < 0 and ts != -1:
            err(name, "Ts نامنفی یا ‎-1 باشد")
        if ts > 0 and freq * ts >= math.pi:
            err(name, "freq*Ts < pi باشد")
        if order != int(order) or order < 1:
            err(name, "N عدد صحیح مثبت باشد")
        order = int(order)
        # continuous prototype (prewarped if discrete)
        w = (2 / ts) * math.tan(freq * ts / 2) if ts > 0 \
            else freq
        if hf == 0:
            # |W(jw)| = |dc| / sqrt(1+(w/p)^(2N)) = mag
            ratio = (abs(dc) / mag) ** 2 - 1
            p = w / ratio ** (1 / (2 * order))
            poles = [p * np.exp(1j * math.pi
                                * (2 * k + order - 1)
                                / (2 * order))
                     for k in range(1, order + 1)]
            den = np.real(np.poly(poles))
            num = np.array([dc * p ** order])
        else:
            ratio = dc / hf
            # mag^2 = dc^2 (1+x/R^2)/(1+x), x=(w/p)^(2N)
            m2 = (mag / dc) ** 2
            x = (1 - m2) / (m2 - 1 / ratio ** 2)
            if x <= 0:
                err(name, "قیود بهره سازگار نیست")
            p = w / x ** (1 / (2 * order))
            z = p * abs(ratio) ** (1 / order)
            poles = [p * np.exp(1j * math.pi
                                * (2 * k + order - 1)
                                / (2 * order))
                     for k in range(1, order + 1)]
            zsign = 1.0 if ratio > 0 else -1.0
            zeros = [zsign * z * np.exp(
                1j * math.pi * (2 * k + order - 1)
                / (2 * order)) for k in range(1, order + 1)]
            den = np.real(np.poly(poles))
            num = hf * np.real(np.poly(zeros))
        if ts == 0:
            signal = lazy_import("scipy.signal")
            A, B, C, D = signal.tf2ss(num, den)
            return make_sys((np.asarray(A, float),
                             np.asarray(B, float),
                             np.asarray(C, float),
                             np.asarray(D, float), 0.0))
        # bilinear s = (2/Ts)(z-1)/(z+1)
        def bilinear(coef):
            n = len(coef) - 1
            out = np.zeros(n + 1)
            c = 2 / ts
            for i, v in enumerate(coef):
                power = n - i
                # v * c^power * (z-1)^power * (z+1)^(n-power)
                poly = np.array([1.0])
                for _ in range(power):
                    poly = np.convolve(poly, [1.0, -1.0])
                for _ in range(n - power):
                    poly = np.convolve(poly, [1.0, 1.0])
                out += v * c ** power * poly
            return out

        n = max(len(num), len(den)) - 1
        num_p = np.concatenate([np.zeros(n + 1 - len(num)), num])
        den_p = np.concatenate([np.zeros(n + 1 - len(den)), den])
        num_d = bilinear(num_p)
        den_d = bilinear(den_p)
        signal = lazy_import("scipy.signal")
        A, B, C, D = signal.tf2ss(num_d, den_d)
        return make_sys((np.asarray(A, float),
                         np.asarray(B, float),
                         np.asarray(C, float),
                         np.asarray(D, float), ts))

    # ---------- loopsens / diskmargin ----------
    def loopsens(it, a):
        name = "loopsens"
        need(name, a, 2, 2)
        P = sys_of(name, a[0], "P")
        C = sys_of(name, a[1], "C")
        ts = check_ts(name, P, C)
        if dims(P)[0] != dims(C)[1] or dims(C)[0] != dims(P)[1]:
            err(name, "ابعاد P و C برای حلقه سازگار نیست")
        Li = series(name, C, P)
        Lo = series(name, P, C)
        Si = inv_sys(name, add_sys(name, eye_sys(dims(Li)[0], ts),
                                   Li))
        So = inv_sys(name, add_sys(name, eye_sys(dims(Lo)[0], ts),
                                   Lo))
        Ti = add_sys(name, eye_sys(dims(Li)[0], ts), Si, sign=-1)
        To = add_sys(name, eye_sys(dims(Lo)[0], ts), So, sign=-1)
        PSi = series(name, P, Si)
        CSo = series(name, C, So)
        # closed-loop poles: u = d - C y, y = P u
        Ap, Bp, Cp, Dp, _ = P
        Ac, Bc, Cc, Dc, _ = C
        try:
            M = np.linalg.inv(np.eye(dims(P)[1]) + Dc @ Dp)
        except np.linalg.LinAlgError:
            err(name, "حلقهٔ جبری پس‌خور تکین است")
        Acl = np.block([
            [Ap - Bp @ M @ Dc @ Cp, -Bp @ M @ Cc],
            [Bc @ Cp - Bc @ Dp @ M @ Dc @ Cp,
             Ac - Bc @ Dp @ M @ Cc]])
        poles = np.linalg.eigvals(Acl) if Acl.shape[0] \
            else np.array([])
        if ts > 0:
            stable = bool(np.all(np.abs(poles) < 1))
        else:
            stable = bool(np.all(poles.real < 0))
        fields = {"Si": make_sys(Si), "Ti": make_sys(Ti),
                  "Li": make_sys(Li), "So": make_sys(So),
                  "To": make_sys(To), "Lo": make_sys(Lo),
                  "PSi": make_sys(PSi), "CSo": make_sys(CSo),
                  "Poles": poles.reshape(-1, 1),
                  "Stable": np.array([[1.0 if stable else 0.0]])}
        return struct(fields)

    def disk_margin_one(name, L, sigma):
        if dims(L) != (1, 1):
            err(name, "diskmargin این گام SISO است؛ MIMO نقص "
                      "D3 در fuzz602-fa.md است")
        ts = L[4]

        def alpha_at(w):
            try:
                val = freq_resp(L, w)[0, 0]
            except np.linalg.LinAlgError:
                return 2 / abs(1 - sigma) if sigma != 1 \
                    else math.inf
            if not np.isfinite(val):
                return 2 / abs(1 - sigma) if sigma != 1 \
                    else math.inf
            den = abs((1 - sigma) * val - (1 + sigma))
            if den == 0:
                return math.inf
            return 2 * abs(val + 1) / den

        if ts > 0:
            ws = np.linspace(0, math.pi / ts, 4001)
        else:
            ws = np.concatenate([[0.0],
                                 np.logspace(-7, 7, 6000)])
        vals = np.array([alpha_at(w) for w in ws])
        i = int(np.argmin(vals))
        alpha, w_best = float(vals[i]), float(ws[i])
        optimize = lazy_import("scipy.optimize")
        lo = ws[max(i - 1, 0)]
        hi = ws[min(i + 1, len(ws) - 1)]
        if hi > lo:
            if ts > 0:
                res = optimize.minimize_scalar(
                    alpha_at, bounds=(lo, hi), method="bounded")
                if res.fun < alpha:
                    alpha, w_best = float(res.fun), float(res.x)
            elif lo > 0:
                res = optimize.minimize_scalar(
                    lambda lw: alpha_at(math.exp(lw)),
                    bounds=(math.log(lo), math.log(hi)),
                    method="bounded")
                if res.fun < alpha:
                    alpha = float(res.fun)
                    w_best = math.exp(res.x)
        gmin, gmax = dm_to_dgm(alpha, sigma)
        pm = disk_pm(gmin, gmax)
        # closed-loop stability of feedback(L,1)
        A, B, C, D, _ = L
        if A.shape[0]:
            Acl = A - B @ C / (1 + D[0, 0]) \
                if 1 + D[0, 0] != 0 else A
            poles = np.linalg.eigvals(Acl)
            stable = bool(np.all(np.abs(poles) < 1)) if ts > 0 \
                else bool(np.all(poles.real < 0))
        else:
            stable = True
        try:
            l_worst = freq_resp(L, w_best)[0, 0]
            worst = -1 / l_worst if l_worst != 0 \
                else complex(math.inf)
        except np.linalg.LinAlgError:
            worst = complex(0.0)
        fields = {
            "GainMargin": np.array([[gmin, gmax]]),
            "PhaseMargin": np.array([[-pm, pm]]),
            "DiskMargin": np.array([[alpha]]),
            "LowerBound": np.array([[alpha]]),
            "UpperBound": np.array([[alpha]]),
            "Frequency": np.array([[w_best]]),
            "WorstPerturbation": np.array([[worst]]),
            "Stable": np.array([[1.0 if stable else 0.0]])}
        return struct(fields)

    def diskmargin(it, a):
        name = "diskmargin"
        need(name, a, 1, 3)
        sigma = 0.0
        args = list(a)
        if len(args) >= 2 and text_of(args[-1]) is None:
            last = arr(name, args[-1], "sigma")
            # a trailing scalar after a system is sigma;
            # a second system is a struct / matrix plant
            if last.size == 1 and len(args) == 3:
                sigma = float(last.ravel()[0])
                args = args[:2]
            elif last.size == 1 and len(args) == 2 and \
                    getattr(args[0], "fields", None) is not None:
                sigma = float(last.ravel()[0])
                args = args[:1]
        if len(args) == 1:
            L = sys_of(name, args[0], "L")
            return disk_margin_one(name, L, sigma)
        if len(args) == 2:
            P = sys_of(name, args[0], "P")
            C = sys_of(name, args[1], "C")
            Lo = series(name, P, C)
            Li = series(name, C, P)
            return struct({
                "Output": disk_margin_one(name, Lo, sigma),
                "Input": disk_margin_one(name, Li, sigma)})
        err(name, "diskmargin(L) یا diskmargin(P,C) با sigma "
                  "اختیاری باشد")

    # ---------- lft / mktito / augw ----------
    def lft(it, a):
        name = "lft"
        need(name, a, 2, 4)
        P = sys_of(name, a[0], "sys1")
        K = sys_of(name, a[1], "sys2")
        nu = int(scalar(name, a[2], "nu")) if len(a) >= 3 \
            else None
        ny = int(scalar(name, a[3], "ny")) if len(a) == 4 \
            else None
        return make_sys(lft_ss(name, P, K, nu, ny))

    def group_fields(nmeas, ncont, nout, nin):
        ig = struct({"U1": np.arange(1, nin - ncont + 1)
                     .reshape(1, -1).astype(float),
                     "U2": np.arange(nin - ncont + 1, nin + 1)
                     .reshape(1, -1).astype(float)})
        og = struct({"Y1": np.arange(1, nout - nmeas + 1)
                     .reshape(1, -1).astype(float),
                     "Y2": np.arange(nout - nmeas + 1, nout + 1)
                     .reshape(1, -1).astype(float)})
        return {"InputGroup": ig, "OutputGroup": og}

    def mktito(it, a):
        name = "mktito"
        need(name, a, 3, 3)
        P, row = parse_sys(name, a[0], "P")
        nmeas = int(scalar(name, a[1], "nmeas"))
        ncont = int(scalar(name, a[2], "ncont"))
        nout, nin = dims(P)
        if not 0 <= nmeas <= nout or not 0 <= ncont <= nin:
            err(name, "nmeas و ncont در ابعاد گیاه باشند")
        extra = group_fields(nmeas, ncont, nout, nin)
        return make_sys(P, extra)

    def weight_sys(name, v, size, ts, what):
        if is_empty(v):
            return None
        W = sys_of(name, v, what)
        if W[4] == 0 and ts > 0 and W[0].shape[0] == 0:
            W = W[0], W[1], W[2], W[3], ts
        if W[4] != ts:
            err(name, f"Ts {what} با گیاه برابر باشد")
        if dims(W) == (1, 1) and size > 1:
            return block_diag_sys(name, W, size)
        if dims(W) != (size, size):
            err(name, f"{what} مربعی {size} در {size} یا SISO "
                      "باشد")
        return W

    def augw(it, a):
        name = "augw"
        need(name, a, 2, 4)
        G = sys_of(name, a[0], "G")
        p, m = dims(G)
        ts = G[4]
        W1 = weight_sys(name, a[1], p, ts, "W1") \
            if len(a) >= 2 else None
        W2 = weight_sys(name, a[2], m, ts, "W2") \
            if len(a) >= 3 else None
        W3 = weight_sys(name, a[3], p, ts, "W3") \
            if len(a) == 4 else None
        Ag, Bg, Cg, Dg, _ = G
        blocks = []
        # state blocks: G, then weights present
        weights = [("W1", W1), ("W2", W2), ("W3", W3)]
        present = [(k, w) for k, w in weights if w is not None]
        ns = [Ag.shape[0]] + [w[0].shape[0] for _, w in present]
        n = sum(ns)
        offsets = np.cumsum([0] + ns)
        A = np.zeros((n, n))
        B = np.zeros((n, p + m))  # inputs [w; u]
        # xg
        A[:ns[0], :ns[0]] = Ag
        B[:ns[0], p:] = Bg
        # e = w - Cg xg - Dg u ; yG = Cg xg + Dg u
        rows = []
        for (kind, W), off, nw in zip(present, offsets[1:],
                                      ns[1:]):
            Aw, Bw, Cw, Dw, _ = W
            A[off:off + nw, off:off + nw] = Aw
            if kind == "W1":
                A[off:off + nw, :ns[0]] = -Bw @ Cg
                B[off:off + nw, :p] = Bw
                B[off:off + nw, p:] = -Bw @ Dg
                crow = np.zeros((Dw.shape[0], n))
                crow[:, :ns[0]] = -Dw @ Cg
                crow[:, off:off + nw] = Cw
                drow = np.hstack([Dw, -Dw @ Dg])
            elif kind == "W2":
                B[off:off + nw, p:] = Bw
                crow = np.zeros((Dw.shape[0], n))
                crow[:, off:off + nw] = Cw
                drow = np.hstack([np.zeros((Dw.shape[0], p)),
                                  Dw])
            else:
                A[off:off + nw, :ns[0]] = Bw @ Cg
                B[off:off + nw, p:] = Bw @ Dg
                crow = np.zeros((Dw.shape[0], n))
                crow[:, :ns[0]] = Dw @ Cg
                crow[:, off:off + nw] = Cw
                drow = np.hstack([np.zeros((Dw.shape[0], p)),
                                  Dw @ Dg])
            rows.append((crow, drow))
        crow = np.zeros((p, n))
        crow[:, :ns[0]] = -Cg
        rows.append((crow, np.hstack([np.eye(p), -Dg])))
        C = np.vstack([r[0] for r in rows])
        D = np.vstack([r[1] for r in rows])
        P = A, B, C, D, ts
        extra = group_fields(p, m, D.shape[0], p + m)
        return make_sys(P, extra)

    # ---------- normalized coprime factorization ----------
    def rncf_ss(name, s):
        A, B, C, D, ts = s
        if ts > 0:
            err(name, "فاکتورگیری گسسته در این گام نیست "
                      "(نقص D8 در fuzz602-fa.md)")
        R = np.eye(D.shape[1]) + D.T @ D
        Ri = np.linalg.inv(R)
        X = care(name, A - B @ Ri @ D.T @ C, B,
                 C.T @ C - C.T @ D @ Ri @ D.T @ C, R)
        F = -Ri @ (B.T @ X + D.T @ C)
        Acl = A + B @ F
        ev, V = np.linalg.eigh(R)
        S = V @ np.diag(ev ** -0.5) @ V.T
        Mr = Acl, B @ S, F, S, ts
        Nr = Acl, B @ S, C + D @ F, D @ S, ts
        fact = vcat(name, Mr, Nr)
        return fact, Mr, Nr

    def lncf_ss(name, s):
        A, B, C, D, ts = s
        if ts > 0:
            err(name, "فاکتورگیری گسسته در این گام نیست "
                      "(نقص D8 در fuzz602-fa.md)")
        Sm = np.eye(D.shape[0]) + D @ D.T
        Si = np.linalg.inv(Sm)
        Y = care(name, (A - B @ D.T @ Si @ C).T, C.T,
                 B @ B.T - B @ D.T @ Si @ D @ B.T, Sm)
        Hm = -(Y @ C.T + B @ D.T) @ Si
        Acl = A + Hm @ C
        ev, V = np.linalg.eigh(Sm)
        S = V @ np.diag(ev ** -0.5) @ V.T
        Ml = Acl, Hm, S @ C, S, ts
        Nl = Acl, B + Hm @ D, S @ C, S @ D, ts
        fact = hcat(name, Ml, Nl)
        return fact, Ml, Nl

    def rncf(it, a):
        name = "rncf"
        need(name, a, 1, 1)
        fact, Mr, Nr = rncf_ss(name, sys_of(name, a[0], "sys"))
        return multi_out(it, [make_sys(fact), make_sys(Mr),
                              make_sys(Nr)])

    def lncf(it, a):
        name = "lncf"
        need(name, a, 1, 1)
        fact, Ml, Nl = lncf_ss(name, sys_of(name, a[0], "sys"))
        return multi_out(it, [make_sys(fact), make_sys(Ml),
                              make_sys(Nl)])

    def ncfmargin(it, a):
        name = "ncfmargin"
        need(name, a, 2, 4)
        P = sys_of(name, a[0], "P")
        C = sys_of(name, a[1], "C")
        sign = -1.0
        tol = 0.001
        for v in a[2:]:
            val = scalar(name, v, "sign/tol")
            if val in (-1.0, 1.0):
                sign = val
            elif 0 < val < 1:
                tol = val
            else:
                err(name, "sign یکی از ‎-1 و ‎+1 و tol در "
                          "(0,1) باشد")
        if sign > 0:
            C = neg_sys(C)
        # T = [[To, PSi], [CSo, Si]] for negative feedback
        Li = series(name, C, P)
        Lo = series(name, P, C)
        Si = inv_sys(name, add_sys(name, eye_sys(dims(Li)[0],
                                                P[4]), Li))
        So = inv_sys(name, add_sys(name, eye_sys(dims(Lo)[0],
                                                P[4]), Lo))
        To = add_sys(name, eye_sys(dims(Lo)[0], P[4]), So,
                     sign=-1)
        PSi = series(name, P, Si)
        CSo = series(name, C, So)
        T = vcat(name, hcat(name, To, PSi), hcat(name, CSo, Si))
        # closed-loop stability
        Ap, Bp, Cp, Dp, ts = P
        Ac, Bc, Cc, Dc, _ = C
        M = np.linalg.inv(np.eye(dims(P)[1]) + Dc @ Dp)
        Acl = np.block([
            [Ap - Bp @ M @ Dc @ Cp, -Bp @ M @ Cc],
            [Bc @ Cp - Bc @ Dp @ M @ Dc @ Cp,
             Ac - Bc @ Dp @ M @ Cc]])
        poles = np.linalg.eigvals(Acl) if Acl.shape[0] \
            else np.array([])
        stable = bool(np.all(np.abs(poles) < 1)) if ts > 0 \
            else bool(np.all(poles.real < 0))
        if not stable:
            return multi_out(it, [np.array([[0.0]]),
                                  np.array([[float("nan")]])])
        norm, w_peak = hinf_norm(name, T)
        marg = 1 / norm if norm > 0 else 1.0
        return multi_out(it, [np.array([[min(marg, 1.0)]]),
                              np.array([[w_peak]])])

    # ---------- h2syn ----------
    def partition(name, P, row, args):
        nout, nin = dims(P)
        nmeas = ncont = None
        rest = []
        for v in args:
            if text_of(v) is not None or \
                    getattr(v, "fields", None) is not None:
                rest.append(v)
            else:
                val = arr(name, v, "nmeas/ncont")
                if val.size == 1 and nmeas is None:
                    nmeas = int(val.ravel()[0])
                elif val.size == 1 and ncont is None:
                    ncont = int(val.ravel()[0])
                else:
                    rest.append(v)
        if nmeas is None or ncont is None:
            ig = row.get("InputGroup")
            og = row.get("OutputGroup")
            if ig is not None and og is not None:
                igd = ig.data[0][0]
                ogd = og.data[0][0]
                if ncont is None and "U2" in igd:
                    ncont = int(np.asarray(igd["U2"]).size)
                if nmeas is None and "Y2" in ogd:
                    nmeas = int(np.asarray(ogd["Y2"]).size)
        if nmeas is None or ncont is None:
            err(name, "nmeas و ncont یا گروه‌های mktito و "
                      "augw لازم است")
        if not 0 < nmeas <= nout or not 0 < ncont <= nin:
            err(name, "nmeas و ncont در ابعاد گیاه باشند")
        return nmeas, ncont, rest

    def h2_norm(name, s):
        A, B, C, D, ts = s
        if np.any(D != 0):
            return math.inf
        if A.shape[0] == 0:
            return 0.0
        if np.any(np.linalg.eigvals(A).real >= 0):
            return math.inf
        linalg = lazy_import("scipy.linalg")
        Q = linalg.solve_continuous_lyapunov(A, -B @ B.T)
        return math.sqrt(max(0.0, np.trace(C @ Q @ C.T)))

    def h2syn(it, a):
        name = "h2syn"
        need(name, a, 1, 4)
        P, row = parse_sys(name, a[0], "P")
        if P[4] > 0:
            err(name, "h2syn گسسته در این گام نیست "
                      "(نقص D8 در fuzz602-fa.md)")
        nmeas, ncont, rest = partition(name, P, row, a[1:])
        A, B, C, D, ts = P
        B1, B2 = B[:, :-ncont], B[:, -ncont:]
        C1, C2 = C[:-nmeas], C[-nmeas:]
        D11, D12 = D[:-nmeas, :-ncont], D[:-nmeas, -ncont:]
        D21, D22 = D[-nmeas:, :-ncont], D[-nmeas:, -ncont:]
        if np.any(D11 != 0):
            err(name, "D11 ناصفر و منظم‌سازی خودکار در این "
                      "گام نیست (نقص D5 در fuzz602-fa.md)")
        R = D12.T @ D12
        S = D21 @ D21.T
        if np.linalg.matrix_rank(D12) < ncont \
                or np.linalg.matrix_rank(D21) < nmeas:
            err(name, "D12 رتبهٔ ستونی کامل و D21 رتبهٔ "
                      "سطری کامل داشته باشد")
        Ri = np.linalg.inv(R)
        Si = np.linalg.inv(S)
        # state-feedback Riccati with cross term C1' D12
        Abar = A - B2 @ Ri @ D12.T @ C1
        Q = C1.T @ C1 - C1.T @ D12 @ Ri @ D12.T @ C1
        X = care(name, Abar, B2, Q, R)
        F = -Ri @ (B2.T @ X + D12.T @ C1)
        # filter Riccati with cross term B1 D21'
        Abar2 = A - B1 @ D21.T @ Si @ C2
        Q2 = B1 @ B1.T - B1 @ D21.T @ Si @ D21 @ B1.T
        Y = care(name, Abar2.T, C2.T, Q2, S)
        Hm = -(Y @ C2.T + B1 @ D21.T) @ Si
        Kp = (A + B2 @ F + Hm @ C2, -Hm, F,
              np.zeros((ncont, nmeas)), ts)
        if np.any(D22 != 0):
            # u = K'(y - D22 u)  =>  K = (I + K' D22)^-1 K'
            D22s = (np.zeros((0, 0)), np.zeros((0, ncont)),
                    np.zeros((nmeas, 0)), D22, ts)
            K = series(name, inv_sys(
                name, add_sys(name, eye_sys(ncont, ts),
                              series(name, Kp, D22s))), Kp)
        else:
            K = Kp
        CL = lft_ss(name, P, K, ncont, nmeas)
        gamma = h2_norm(name, CL)
        info = struct({"X": X, "Y": Y})
        return multi_out(it, [make_sys(K), make_sys(CL),
                              np.array([[gamma]]), info])

    # ---------- ltrsyn ----------
    def ltrsyn(it, a):
        name = "ltrsyn"
        need(name, a, 5, 7)
        G = sys_of(name, a[0], "G")
        if G[4] > 0:
            err(name, "ltrsyn فقط پیوسته است")
        A, B, C, D, ts = G
        if np.any(D != 0):
            err(name, "گیاه ltrsyn اکیداً سره باشد (D صفر)")
        F = arr(name, a[1], "F")
        XI = arr(name, a[2], "XI")
        THETA = arr(name, a[3], "THETA")
        rho = arr(name, a[4], "RHO").ravel()
        if rho.size == 0 or np.any(rho < 0):
            err(name, "RHO بردار نامنفی باشد")
        w = None
        opt = "input"
        for v in a[5:]:
            if text_of(v) is not None:
                opt = text_arg(name, v, "OPT").lower()
            else:
                w = arr(name, v, "W").ravel()
        if opt not in ("input", "output"):
            err(name, "OPT یکی از 'INPUT' و 'OUTPUT' باشد")
        r = float(rho[-1])
        if opt == "input":
            if F.shape != (B.shape[1], A.shape[0]):
                err(name, "F ابعاد بهرهٔ پس‌خور حالت باشد")
            if XI.shape != (A.shape[0], A.shape[0]) \
                    or THETA.shape != (C.shape[0], C.shape[0]):
                err(name, "XI و THETA ابعاد نویز باشند")
            Y = care(name, A.T, C.T, XI + r * B @ B.T, THETA)
            Hm = Y @ C.T @ np.linalg.inv(THETA)
            # sign so K*G recovers F (sI-A)^-1 B
            K = (A - B @ F - Hm @ C, Hm, F,
                 np.zeros((B.shape[1], C.shape[0])), ts)
            target = (A, B, F, np.zeros((B.shape[1],
                                         B.shape[1])), ts)
        else:
            if F.shape != (A.shape[0], C.shape[0]):
                err(name, "F ابعاد بهرهٔ فیلتر کالمن باشد")
            if XI.shape != (A.shape[0], A.shape[0]) \
                    or THETA.shape != (B.shape[1], B.shape[1]):
                err(name, "XI=Q و THETA=R ابعاد هزینه باشند")
            X = care(name, A, B, XI + r * C.T @ C, THETA)
            Kc = np.linalg.inv(THETA) @ B.T @ X
            K = (A - B @ Kc - F @ C, F, Kc,
                 np.zeros((B.shape[1], C.shape[0])), ts)
            target = (A, F, C, np.zeros((C.shape[0],
                                         C.shape[0])), ts)
        if w is None:
            w = np.logspace(-2, 2, 50)
        loop = series(name, K, G) if opt == "input" \
            else series(name, G, K)
        svl = np.empty((len(w), 2))
        for i, wi in enumerate(w):
            val = freq_resp(loop, wi)
            if val.shape == (1, 1):
                svl[i] = [val[0, 0].real, val[0, 0].imag]
            else:
                svl[i] = [np.linalg.svd(val,
                                        compute_uv=False)[0],
                          wi]
        return multi_out(it, [make_sys(K), svl,
                              w.reshape(-1, 1)])

    # ---------- fitmagfrd / ncfmr ----------
    def fitmagfrd(it, a):
        name = "fitmagfrd"
        need(name, a, 2, 5)
        fields = getattr(a[0], "fields", None)
        if fields is None or "ResponseData" not in fields \
                or "Frequency" not in fields:
            err(name, "ورودی نخست مدل frd باشد")
        row = a[0].data[0][0]
        resp = np.asarray(row["ResponseData"]).ravel()
        w = np.asarray(row["Frequency"], float).ravel()
        ts = float(np.asarray(row.get("Ts", 0.0), float)
                   .ravel()[0])
        if ts > 0:
            err(name, "fitmagfrd گسسته در این گام نیست "
                      "(نقص D8 در fuzz602-fa.md)")
        order = int(scalar(name, a[1], "ord"))
        if order < 1:
            err(name, "ord مثبت باشد")
        flag = 0
        for v in a[2:]:
            if is_empty(v):
                continue
            val = scalar(name, v, "flag")
            if val in (-1.0, 0.0, 1.0):
                flag = int(val)
            else:
                err(name, "wt و focus غیرتهی در این گام نیست "
                          "(نقص D8 در fuzz602-fa.md)")
        mag = np.abs(resp)
        if np.any(w <= 0) or np.any(mag <= 0) or len(w) < 3:
            err(name, "فرکانس و اندازهٔ داده مثبت باشد")
        # stable minimum-phase fit: poles/zeros at -exp(x),
        # gain exp(g); least squares on log magnitude
        optimize = lazy_import("scipy.optimize")
        logw = np.log(w)
        logm = np.log(mag)

        def resid(x):
            g = x[0]
            zeros = x[1:1 + order]
            poles = x[1 + order:1 + 2 * order]
            out = np.full_like(logw, g + np.sum(zeros)
                               - np.sum(poles))
            for z in zeros:
                out += 0.5 * np.logaddexp(0.0, 2 * (logw - z))
            for p in poles:
                out -= 0.5 * np.logaddexp(0.0, 2 * (logw - p))
            return out - logm

        span = (logw.min(), logw.max())
        x0 = np.concatenate([[logm[0]],
                             np.linspace(span[0], span[1],
                                         order),
                             np.linspace(span[0], span[1],
                                         order)])
        best = None
        starts = []
        for zshift in (-3.0, -1.0, 0.0, 1.0, 3.0):
            for pshift in (-1.0, 0.0, 1.0):
                x = x0.copy()
                x[1:1 + order] += zshift
                x[1 + order:1 + 2 * order] += pshift
                starts.append(x)
        for x_start in starts:
            res = optimize.least_squares(
                resid, x_start, method="lm",
                max_nfev=20000)
            if best is None or res.cost < best.cost:
                best = res
        x = best.x
        gain = math.exp(x[0])
        zeros = -np.exp(x[1:1 + order])
        poles = -np.exp(x[1 + order:1 + 2 * order])
        num = gain * np.real(np.poly(zeros))
        den = np.real(np.poly(poles))
        if flag != 0:
            fit_mag = np.abs(np.polyval(num, 1j * w)
                             / np.polyval(den, 1j * w))
            if flag < 0:
                scale = np.min(mag / fit_mag)
            else:
                scale = np.max(mag / fit_mag)
            num = num * scale
        signal = lazy_import("scipy.signal")
        A, B, C, D = signal.tf2ss(num, den)
        return make_sys((np.asarray(A, float),
                         np.asarray(B, float),
                         np.asarray(C, float),
                         np.asarray(D, float), 0.0))

    def balanced_truncate(name, s, order):
        A, B, C, D, ts = s
        n = A.shape[0]
        if order >= n:
            return s, np.array([])
        linalg = lazy_import("scipy.linalg")
        Wc = linalg.solve_continuous_lyapunov(A, -B @ B.T)
        Wo = linalg.solve_continuous_lyapunov(A.T, -C.T @ C)
        # square-root balancing
        ev, V = np.linalg.eigh((Wc + Wc.T) / 2)
        ev = np.maximum(ev, 0)
        Lc = V @ np.diag(np.sqrt(ev)) @ V.T
        M = Lc @ Wo @ Lc
        ev2, U = np.linalg.eigh((M + M.T) / 2)
        idx = np.argsort(ev2)[::-1]
        ev2 = np.maximum(ev2[idx], 0)
        U = U[:, idx]
        hsv = np.sqrt(ev2)
        keep = order
        T = Lc @ U[:, :keep] @ np.diag(hsv[:keep] ** -0.5)
        Ti = np.diag(hsv[:keep] ** -0.5) @ U[:, :keep].T \
            @ np.linalg.inv(Lc)
        return (Ti @ A @ T, Ti @ B, C @ T, D, ts), hsv

    def ncfmr(it, a):
        name = "ncfmr"
        need(name, a, 1, 3)
        G = sys_of(name, a[0], "G")
        fact, Ml, Nl = lncf_ss(name, G)
        if len(a) >= 2 and not is_empty(a[1]) \
                and text_of(a[1]) is None \
                and getattr(a[1], "fields", None) is None:
            order = int(scalar(name, a[1], "ord"))
        else:
            order = G[0].shape[0]
        if order < 0:
            err(name, "ord نامنفی باشد")
        red, hsv = balanced_truncate(name, fact, order)
        p = dims(G)[0]
        # split [Ml_red Nl_red]
        A, B, C, D, ts = red
        Bm, Bn = B[:, :p], B[:, p:]
        Dm, Dn = D[:, :p], D[:, p:]
        try:
            Dm_inv = np.linalg.inv(Dm)
        except np.linalg.LinAlgError:
            err(name, "Dm در فاکتور کاهش‌یافته تکین است")
        Gred = (A - Bm @ Dm_inv @ C,
                Bn - Bm @ Dm_inv @ Dn,
                Dm_inv @ C, Dm_inv @ Dn, ts)
        err_bound = 2 * float(np.sum(hsv[order:])) \
            if hsv.size > order else 0.0
        info = struct({
            "HankelSingularValues": hsv.reshape(-1, 1),
            "ErrorBound": np.array([[err_bound]])})
        return multi_out(it, [make_sys(Gred), info])

    # ---------- options ----------
    def options_struct(name, a, defaults):
        fields = dict(defaults)
        if len(a) % 2:
            err(name, "جفت‌های نام-مقدار لازم است")
        for i in range(0, len(a), 2):
            key = text_arg(name, a[i], "نام گزینه")
            match = [k for k in defaults
                     if k.lower() == key.lower()]
            if not match:
                err(name, f"گزینهٔ «{key}» شناخته نیست")
            key = match[0]
            v = a[i + 1]
            if text_of(v) is not None:
                fields[key] = text_arg(name, v, key)
            else:
                fields[key] = arr(name, v, key)
        return struct(fields)

    def h2synOptions(it, a):
        return options_struct(
            "h2synOptions", a,
            {"Display": "off", "Regularize": "on",
             "Scaling": "on"})

    def hinfsynOptions(it, a):
        return options_struct(
            "hinfsynOptions", a,
            {"Method": "ric", "RelTol": np.array([[0.001]]),
             "Display": "off", "Regularize": "on",
             "Scaling": "on"})

    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("makeweight", makeweight,
        "W = makeweight(dcgain,[freq,mag],hfgain,Ts,N)\n"
        "وزن یکنواخت با بهرهٔ DC و HF و گذر از mag در freq؛ "
        "صورت wc به جای [freq,mag] و مرتبهٔ N باترورث و Ts "
        "گسسته نیز هست.\n"
        "مثال: W=makeweight(100,[1,3.16],0.1); s=dcgain(W)")
    reg("loopsens", loopsens,
        "loops = loopsens(P,C)\nتوابع حساسیت حلقهٔ پس‌خور "
        "منفی: Si و Ti و Li و So و To و Lo و PSi و CSo و "
        "Poles و Stable.\n"
        "مثال: L=loopsens(tf(1,[1 1]),1); s=dcgain(L.Si)")
    reg("diskmargin", diskmargin,
        "DM = diskmargin(L,sigma)\nحاشیهٔ دیسکی بهره و فاز "
        "حلقهٔ SISO با GainMargin و PhaseMargin و "
        "DiskMargin و Frequency؛ صورت diskmargin(P,C) "
        "حاشیهٔ ورودی و خروجی می‌دهد.\n"
        "مثال: DM=diskmargin(tf(1,[1 1 0])); s=DM.DiskMargin")
    reg("getDGM", getDGM,
        "[DGM,DPM] = getDGM(GM,PM,'tight')\nکوچک‌ترین دیسک "
        "گیرندهٔ بهره و فاز هدف؛ 'balanced' بهرهٔ متقارن "
        "می‌دهد و [] قید را برمی‌دارد.\n"
        "مثال: DGM=getDGM(2,40,'tight'); s=DGM(2)", (-1, 2))
    reg("getDPM", getDPM,
        "DPM = getDPM(DGM)\nبازهٔ فاز دیسکی متناظر با بازهٔ "
        "بهرهٔ [gmin gmax] یا GM اسکالر متقارن.\n"
        "مثال: DPM=getDPM([0.5 2]); s=DPM(2)")
    reg("dm2gm", dm2gm,
        "[GM,PM] = dm2gm(alpha)\nبهره و فاز دیسک با اندازهٔ "
        "alpha و چولگی صفر؛ [DGM,DPM]=dm2gm(alpha,sigma) "
        "بازه‌های بهره و فاز می‌دهد.\n"
        "مثال: [GM,PM]=dm2gm(0.5); s=GM", (-1, 2))
    reg("gm2dm", gm2dm,
        "[alpha,sigma] = gm2dm(DGM)\nاندازه و چولگی دیسک از "
        "بازهٔ بهرهٔ [gmin gmax].\n"
        "مثال: [alpha,sigma]=gm2dm([0.6 1.6667]); s=alpha",
        (-1, 2))
    reg("augw", augw,
        "P = augw(G,W1,W2,W3)\nگیاه تعمیم‌یافتهٔ حساسیت "
        "مخلوط: z=[W1 e; W2 u; W3 G u] و e=w-Gu و "
        "گروه‌های U1/U2 و Y1/Y2؛ وزن تهی [] حذف می‌شود.\n"
        "مثال: P=augw(tf(1,[1 1]),1,0.1,[]); s=P.D(1,1)")
    reg("h2syn", h2syn,
        "[K,CL,gamma,info] = h2syn(P,nmeas,ncont)\n"
        "کنترل‌کنندهٔ بهینهٔ H2 گیاه تعمیم‌یافته و حلقهٔ "
        "بسته و نرم H2 و info.X و info.Y.\n"
        "مثال: P=augw(tf(1,[1 1]),tf(1,[1 1]),1,[]); "
        "[K,CL,g]=h2syn(P,1,1); s=g", (-1, 4))
    reg("ncfmargin", ncfmargin,
        "[marg,freq] = ncfmargin(P,C,sign,tol)\nحاشیهٔ "
        "پایداری هم‌اول نرمال‌شده در [0,1] و فرکانس وقوع؛ "
        "حلقهٔ ناپایدار صفر و NaN می‌دهد.\n"
        "مثال: s=ncfmargin(tf(1,[1 1]),0.5)", (-1, 2))
    reg("lft", lft,
        "sys = lft(sys1,sys2,nu,ny)\nضرب ستاره‌ای رد‌هفر: "
        "nu خروجی نخست sys2 به nu ورودی پایانی sys1 و ny "
        "خروجی پایانی sys1 به ny ورودی نخست sys2 وصل است.\n"
        "مثال: P=augw(tf(1,[1 1]),1,1,[]); "
        "CL=lft(P,1,1,1); s=dcgain(CL)")
    reg("lncf", lncf,
        "[fact,Ml,Nl] = lncf(sys)\nفاکتورگیری هم‌اول "
        "نرمال‌شدهٔ چپ: sys=Ml^-1 Nl و fact=[Ml Nl] "
        "نرمال‌شده است.\n"
        "مثال: [f,M,N]=lncf(tf(1,[1 1])); s=dcgain(M)",
        (-1, 3))
    reg("rncf", rncf,
        "[fact,Mr,Nr] = rncf(sys)\nفاکتورگیری هم‌اول "
        "نرمال‌شدهٔ راست: sys=Nr Mr^-1 و fact=[Mr;Nr] "
        "نرمال‌شده است.\n"
        "مثال: [f,M,N]=rncf(tf(1,[1 1])); s=dcgain(M)",
        (-1, 3))
    reg("ltrsyn", ltrsyn,
        "[K,SVL,W1] = ltrsyn(G,F,XI,THETA,RHO,W,OPT)\n"
        "بازیابی حلقهٔ LQG؛ OPT از 'INPUT' (پیش‌فرض) و "
        "'OUTPUT' و K برای RHO پایانی است.\n"
        "مثال: G=ss(-1,1,1,0); "
        "[K,SVL,W1]=ltrsyn(G,0.5,1,1,10); s=K.C(1)", (-1, 3))
    reg("mktito", mktito,
        "P = mktito(P,nmeas,ncont)\nگروه‌بندی ورودی و "
        "خروجی گیاه تعمیم‌یافته در U1/U2 و Y1/Y2.\n"
        "مثال: P=mktito(ss(-1,[1 1],[1;1],[0 0;0 0]),1,1); "
        "s=P.InputGroup.U2(1)")
    reg("fitmagfrd", fitmagfrd,
        "sys = fitmagfrd(sysg,ord,[],[],flag)\nبرازش دادهٔ "
        "اندازهٔ frd با سامانهٔ پایدار کمینه‌فاز مرتبهٔ "
        "ord؛ flag ‎-1 زیر و ‎+1 بالای داده است.\n"
        "مثال: F=frd(tf(1,[1 1]),[0.1 1 10]); "
        "sys=fitmagfrd(F,1); s=dcgain(sys)")
    reg("ncfmr", ncfmr,
        "[Gred,info] = ncfmr(G,ord)\nکاهش مرتبه از "
        "فاکتورگیری هم‌اول نرمال‌شده با مقادیر تکین "
        "هانکل و کران خطا در info.\n"
        "مثال: [Gr,info]=ncfmr(tf(1,[1 1]),1); s=dcgain(Gr)",
        (-1, 2))
    reg("h2synOptions", h2synOptions,
        "opts = h2synOptions('Regularize','off')\nگزینه‌های "
        "h2syn: Display و Regularize و Scaling.\n"
        "مثال: o=h2synOptions('Display','on'); s=1")
    reg("hinfsynOptions", hinfsynOptions,
        "opts = hinfsynOptions('Method','ric','RelTol',"
        "0.001)\nگزینه‌های hinfsyn و mixsyn: Method و "
        "RelTol و Display و Regularize و Scaling.\n"
        "مثال: o=hinfsynOptions('RelTol',0.01); s=o.RelTol")
    return S
