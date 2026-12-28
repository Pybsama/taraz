"""گام ۷۱۰ — ماندهٔ Control System Toolbox (لاین ۲).

نام «Control System» در PHASES-fa.md صفر بار آمده است،
اما هستهٔ tf و ss و zpk و pole و zero و damp و step و
impulse و bode و margin و rlocus و lqr و place و acker
و ctrb و obsv و gram و lyap و dlyap و care و dare و
kalman و pid و feedback و series و parallel و minreal
و balreal و modred و dcgain و bandwidth و getPeakGain
و hinfnorm و freqresp و evalfr و ssdata و tfdata و
zpkdata و c2d و d2c و append و blkdiag و connect و
norm و lsim و initial و nyquist و nichols و pzmap و
sigma و stepinfo و covar و estim و reg و augstate و
canon و ctrbf و obsvf و pidtune و pidstd و frd همگی
از پیش در mr.BUILTINS بودند؛ غیبت هر ۲۴ نام زیر پیش
از ساخت راستی‌آزمایی شد (جمع کل هنگام بررسی ۵۵۹۶ و
با لاین‌های موازی در حرکت؛ افزودهٔ این فایل دقیقاً ۲۴
است). قراردادها از فهرست‌ها و صفحات رسمی MathWorks
Control System Toolbox خوانده شد: icare و idare با
[X,K,L,info] و پیش‌فرض‌های B=0 و R=I و S=0 و E=I و
G=0 و گزینه‌های 'anti' و 'noscaling' و مثال مستند
icare با G=-B*B' و Q=C'*C؛ gcare و gdare با مداد
همیلتونی/سیمپلکتیک و report برابر ‎-1 و ‎-2 و 0 و
صورت 'factor'؛ dlyapchol با X=R'*R و
A*X*A'-X+B*B'=0؛ lqgreg و lqgtrack با kest و k و
'1dof' و '2dof' و controls؛ thiran(tau,Ts) با
N=ceil(tau/Ts)؛ delay2z و hasInternalDelay و
getDelayModel و setDelayModel با [H,tau] و صورت
یازده‌خروجی؛ genss و genmat و realp و sumblk با
sumblk('e = r - y') و signalsize و جای‌نگهدار %؛
AnalysisPoint(name,N) و tunableSS(name,Nx,Ny,Nu) و
Astruct؛ getIOTransfer و getLoopTransfer و
getSensitivity و getPoints روی genss؛ isstatic و
pid2(Kp,Ki,Kd,Tf,b,c,Ts). مدل‌ها ساختارند و موتور
LFT و اتصال نام‌محور تازه نیست (مرز صریح D5 و D8).
انحراف‌ها D1 تا D8 در fuzz710-fa.md. ثبت با glob
خودکار ext_*.py؛ mr.py دست نخورد.
"""
import math
import re


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "Control System Toolbox"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def need(name, a, lo, hi=None):
        if len(a) < lo or (hi is not None and len(a) > hi):
            err(name, "شمار ورودی نادرست است")

    def is_empty(v):
        try:
            return np.asarray(as_array(v)).size == 0
        except Exception:
            return False

    def mat(name, v, what="ورودی"):
        if isinstance(v, StructArray):
            d = sdict(v)
            if "Value" in d:
                v = d["Value"]
            else:
                err(name, f"{what} عددی لازم است")
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} عددی لازم است")
        if a.ndim == 0:
            a = a.reshape(1, 1)
        if a.ndim != 2:
            err(name, f"{what} باید دوبعدی باشد")
        if np.any(np.isnan(a)):
            err(name, f"{what} NaN نمی‌پذیرد")
        return a

    def scalar(name, v, what, positive=False,
               nonnegative=False):
        a = mat(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر لازم است")
        x = float(a.ravel()[0])
        if not math.isfinite(x):
            err(name, f"{what} متناهی است")
        if positive and not x > 0:
            err(name, f"{what} مثبت است")
        if nonnegative and x < 0:
            err(name, f"{what} نامنفی است")
        return x

    def text(name, v, what, allowed=None):
        t = text_of(v)
        if t is None:
            err(name, f"{what} رشته لازم است")
        t = t.strip()
        if allowed is not None:
            for a in allowed:
                if t.lower() == a.lower():
                    return a
            err(name, f"{what} یکی از "
                + " و ".join(allowed) + " است")
        return t

    def sdict(v):
        if not isinstance(v, StructArray) or \
                len(v.data) != 1 or len(v.data[0]) != 1:
            return None
        return v.data[0][0]

    def struct_of(d):
        return StructArray(list(d.keys()), [[dict(d)]])

    def sc(x):
        return np.array([[float(x)]])

    def empty():
        return np.zeros((0, 0))

    def names_of(v, n):
        if v is None:
            return [""] * n
        t = text_of(v)
        if t is not None:
            return [t] + [""] * (n - 1) if n else []
        if isinstance(v, CellArray):
            flat = [c for row in v.data for c in row]
            out = [text_of(c) or "" for c in flat]
            return (out + [""] * n)[:n]
        return [""] * n

    def names_store(names):
        if len(names) == 1:
            return names[0]
        return CellArray([[x] for x in names])

    def cell_col(items):
        return CellArray([[x] for x in items])

    # ---------- system struct helpers ----------
    def tf_to_ss(num, den):
        num = np.asarray(num, dtype=float).ravel()
        den = np.asarray(den, dtype=float).ravel()
        while den.size > 1 and den[0] == 0:
            den = den[1:]
        if den.size == 0 or den[0] == 0:
            err("sys", "مخرج صفر نمی‌شود")
        num = num / den[0]
        den = den / den[0]
        n = den.size - 1
        if num.size > n + 1:
            err("sys", "مدل نامناسب (improper) پشتیبانی "
                "نمی‌شود (مرز D7)")
        num = np.concatenate(
            [np.zeros(n + 1 - num.size), num])
        if n == 0:
            return (np.zeros((0, 0)), np.zeros((0, 1)),
                    np.zeros((1, 0)), num.reshape(1, 1))
        A = np.zeros((n, n))
        A[0, :] = -den[1:]
        if n > 1:
            A[1:, :-1] = np.eye(n - 1)
        B = np.zeros((n, 1))
        B[0, 0] = 1.0
        C = (num[1:] - num[0] * den[1:]).reshape(1, n)
        D = num[:1].reshape(1, 1)
        return A, B, C, D

    def ss_to_tf(A, B, C, D):
        n = A.shape[0]
        if n == 0:
            return D.reshape(1, 1).copy(), np.array([[1.0]])
        from scipy.signal import ss2tf
        num, den = ss2tf(A, B, C, D)
        return (np.asarray(num, dtype=float).reshape(1, -1),
                np.asarray(den, dtype=float).reshape(1, -1))

    def sys_parts(name, v):
        d = sdict(v)
        if d is None:
            # numeric static gain
            D = mat(name, v, "sys")
            ny, nu = D.shape
            return {"A": np.zeros((0, 0)),
                    "B": np.zeros((0, nu)),
                    "C": np.zeros((ny, 0)), "D": D,
                    "Ts": 0.0, "raw": {}}
        if "A" in d and "B" in d and "C" in d and "D" in d \
                and not isinstance(d["A"], StructArray):
            A = mat(name, d["A"], "A")
            B = mat(name, d["B"], "B")
            C = mat(name, d["C"], "C")
            D = mat(name, d["D"], "D")
            n = A.shape[0]
            if A.shape != (n, n):
                err(name, "A مربعی است")
            if B.shape[0] != n and not (n == 0
                                        and B.size == 0):
                B = B.reshape(n, -1) if B.size else \
                    np.zeros((n, D.shape[1]))
            if C.shape[1] != n and not (n == 0
                                        and C.size == 0):
                C = C.reshape(-1, n) if C.size else \
                    np.zeros((D.shape[0], n))
            if n == 0:
                B = np.zeros((0, D.shape[1]))
                C = np.zeros((D.shape[0], 0))
        elif "Numerator" in d and "Denominator" in d and \
                not isinstance(d["Numerator"], StructArray):
            num = mat(name, d["Numerator"], "Numerator")
            den = mat(name, d["Denominator"], "Denominator")
            A, B, C, D = tf_to_ss(num, den)
        elif "D" in d:
            D = mat(name, d["D"], "D")
            A = np.zeros((0, 0))
            B = np.zeros((0, D.shape[1]))
            C = np.zeros((D.shape[0], 0))
        else:
            err(name, "مدل دینامیکی لازم است")
        ts = 0.0
        if "Ts" in d:
            ts = scalar(name, d["Ts"], "Ts",
                        nonnegative=True)
        return {"A": A, "B": B, "C": C, "D": D,
                "Ts": ts, "raw": d}

    def make_sys(A, B, C, D, ts=0.0, extra=None,
                 in_names=None, out_names=None):
        A = np.asarray(A, dtype=float)
        B = np.asarray(B, dtype=float)
        C = np.asarray(C, dtype=float)
        D = np.asarray(D, dtype=float)
        if A.size == 0:
            A = np.zeros((0, 0))
        n = A.shape[0]
        ny, nu = D.shape
        if B.size == 0:
            B = np.zeros((n, nu))
        if C.size == 0:
            C = np.zeros((ny, n))
        d = {"A": A, "B": B, "C": C, "D": D,
             "Ts": sc(ts)}
        if ny == 1 and nu == 1:
            try:
                num, den = ss_to_tf(A, B, C, D)
                d["Numerator"] = num
                d["Denominator"] = den
            except Exception:
                pass
        if in_names is not None:
            d["InputName"] = names_store(in_names)
        if out_names is not None:
            d["OutputName"] = names_store(out_names)
        if extra:
            d.update(extra)
        return struct_of(d)

    def delay_vec(name, d, key, n):
        if key not in d:
            return np.zeros(n)
        a = mat(name, d[key], key).ravel()
        if a.size == 1:
            return np.full(n, a[0])
        if a.size != n:
            err(name, f"{key} طول {n} دارد")
        return a.astype(float)

    # ---------- Riccati core ----------
    def sym(a):
        return (a + a.T) / 2

    def eig_sorted(M, E=None):
        if M.shape[0] == 0:
            return np.zeros((0, 1), dtype=complex)
        if E is None:
            w = np.linalg.eigvals(M)
        else:
            from scipy.linalg import eig as geig
            w = geig(M, E, right=False)
        w = sorted(w, key=lambda z: (z.real, z.imag))
        return np.asarray(w, dtype=complex).reshape(-1, 1)

    def ham_solve(Ah, Qh, Gh, anti=False):
        """Y solving Ah'Y+YAh+Y Gh Y+Qh=0 via Hamiltonian
        invariant subspace (Gh symmetric, usually <=0)."""
        n = Ah.shape[0]
        if n == 0:
            return np.zeros((0, 0))
        Ham = np.block([[Ah, Gh], [-Qh, -Ah.T]])
        w, V = np.linalg.eig(Ham)
        if anti:
            idx = [i for i in range(2 * n)
                   if w[i].real > 1e-10]
        else:
            idx = [i for i in range(2 * n)
                   if w[i].real < -1e-10]
        if len(idx) != n:
            err("riccati", "جواب پایدارساز متناهی نیست")
        U = V[:, idx]
        U1, U2 = U[:n], U[n:]
        Y = np.linalg.solve(U1.T, U2.T).T
        if np.max(np.abs(Y.imag)) > 1e-6 * \
                (1 + np.max(np.abs(Y.real))):
            err("riccati", "جواب حقیقی نیست")
        return sym(Y.real)

    def icare_core(A, B, Q, R, S, E, G, anti=False):
        n = A.shape[0]
        m = B.shape[1]
        if np.linalg.cond(E) > 1e14:
            err("icare", "E تکین پشتیبانی نمی‌شود (مرز D1)")
        Ei = np.linalg.inv(E)
        Ah = Ei @ A
        Bh = Ei @ B
        Gh = Ei @ G @ Ei.T
        if m:
            Ri = np.linalg.inv(R)
            Ah2 = Ah - Bh @ Ri @ S.T
            Qh = Q - S @ Ri @ S.T
            Gh2 = Gh - Bh @ Ri @ Bh.T
        else:
            Ah2, Qh, Gh2 = Ah, Q, Gh
        Y = ham_solve(Ah2, sym(Qh), sym(Gh2), anti)
        X = sym(Ei.T @ Y @ Ei)
        if m:
            K = np.linalg.solve(R, B.T @ X @ E + S.T)
        else:
            K = np.zeros((0, n))
        L = eig_sorted(A - B @ K, E)
        return X, K, L

    def idare_core(A, B, Q, R, S, E, anti=False):
        n = A.shape[0]
        m = B.shape[1]
        if np.linalg.cond(E) > 1e14:
            err("idare", "E تکین پشتیبانی نمی‌شود (مرز D1)")
        Ei = np.linalg.inv(E)
        Ah = Ei @ A
        Qh = sym(Ei.T @ Q @ Ei)
        Sh = Ei.T @ S
        if not anti:
            from scipy.linalg import solve_discrete_are
            X = solve_discrete_are(Ah, B, Qh, R, s=Sh)
            X = sym(X)
        else:
            # symplectic matrix subspace (Ah_s invertible)
            if m:
                Ri = np.linalg.inv(R)
                As = Ah - B @ Ri @ Sh.T
                Qs = sym(Qh - Sh @ Ri @ Sh.T)
                Gm = B @ Ri @ B.T
            else:
                As, Qs, Gm = Ah, Qh, np.zeros((n, n))
            if np.linalg.cond(As) > 1e14:
                err("idare", "'anti' با A تکین پشتیبانی "
                    "نمی‌شود (مرز D1)")
            AsiT = np.linalg.inv(As.T)
            Sym = np.block(
                [[As + Gm @ AsiT @ Qs, -Gm @ AsiT],
                 [-AsiT @ Qs, AsiT]])
            w, V = np.linalg.eig(Sym)
            idx = [i for i in range(2 * n)
                   if abs(w[i]) > 1 + 1e-10]
            if len(idx) != n:
                err("idare", "جواب ضدپایدارساز نیست")
            U = V[:, idx]
            X = np.linalg.solve(U[:n].T, U[n:].T).T
            X = sym(X.real)
        if m:
            K = np.linalg.solve(R + B.T @ X @ B,
                                B.T @ X @ Ah + Sh.T)
        else:
            K = np.zeros((0, n))
        L = eig_sorted(A - B @ K, E)
        return X, K, L

    def riccati_args(name, a, with_g):
        opts = []
        a = list(a)
        while a and text_of(a[-1]) is not None:
            opts.append(text(name, a.pop(), "گزینه",
                             ["anti", "noscaling"]))
        need(name, a, 3, 7 if with_g else 6)
        A = mat(name, a[0], "A")
        n = A.shape[0]
        if A.shape != (n, n):
            err(name, "A مربعی است")
        B = np.zeros((n, 0)) if is_empty(a[1]) else \
            mat(name, a[1], "B")
        if B.shape[0] != n:
            err(name, "B سطرهای A را دارد")
        m = B.shape[1]
        Q = np.zeros((n, n)) if is_empty(a[2]) else \
            mat(name, a[2], "Q")
        if Q.size == 1:
            Q = Q * np.eye(n)
        if Q.shape != (n, n):
            err(name, "Q اندازهٔ A را دارد")
        R = np.eye(m)
        S = np.zeros((n, m))
        E = np.eye(n)
        G = np.zeros((n, n))
        if len(a) >= 4 and not is_empty(a[3]):
            R = mat(name, a[3], "R")
            if R.size == 1 and m:
                R = R * np.eye(m)
        if len(a) >= 5 and not is_empty(a[4]):
            S = mat(name, a[4], "S")
            if S.size == 1:
                S = np.full((n, m), S.ravel()[0])
        if len(a) >= 6 and not is_empty(a[5]):
            E = mat(name, a[5], "E")
        if with_g and len(a) >= 7 and not is_empty(a[6]):
            G = mat(name, a[6], "G")
            if G.size == 1:
                G = G * np.eye(n)
        if R.shape != (m, m) or S.shape != (n, m) or \
                E.shape != (n, n) or G.shape != (n, n):
            err(name, "اندازهٔ ماتریس‌ها ناسازگار است")
        return A, B, sym(Q), sym(R), S, E, sym(G), \
            ("anti" in opts)

    def info_struct(n, m):
        return struct_of({
            "Sx": np.ones((n, 1)),
            "Sr": np.ones((m, 1)),
            "Report": sc(0)})

    def b_icare(it, a):
        A, B, Q, R, S, E, G, anti = riccati_args(
            "icare", a, True)
        X, K, L = icare_core(A, B, Q, R, S, E, G, anti)
        return multi_out(it, [X, K, L,
                              info_struct(A.shape[0],
                                          B.shape[1])])

    def b_idare(it, a):
        A, B, Q, R, S, E, _G, anti = riccati_args(
            "idare", a, False)
        X, K, L = idare_core(A, B, Q, R, S, E, anti)
        return multi_out(it, [X, K, L,
                              info_struct(A.shape[0],
                                          B.shape[1])])

    def pencil_parts(name, a):
        a = list(a)
        factor = False
        if a and text_of(a[-1]) is not None:
            text(name, a.pop(), "گزینه", ["factor"])
            factor = True
        need(name, a, 1, 3)
        Hm = mat(name, a[0], "H")
        N = Hm.shape[0]
        if Hm.shape != (N, N):
            err(name, "H مربعی است")
        ns = None
        Jm = None
        if len(a) >= 2 and not is_empty(a[1]):
            if text_of(a[1]) is not None:
                err(name, "J ماتریس است")
            # a scalar second argument is ns
            cand = mat(name, a[1], "J")
            if cand.size == 1 and len(a) == 2:
                ns = int(cand.ravel()[0])
            else:
                Jm = cand
        if len(a) >= 3:
            ns = int(scalar(name, a[2], "ns",
                            nonnegative=True))
        if ns is None:
            ns = N // 2
        m = N - 2 * ns
        if m < 0:
            err(name, "ns بزرگ است")
        if Jm is None:
            Jm = np.zeros((N, N))
            Jm[:ns, :ns] = np.eye(ns)
            Jm[ns:2 * ns, ns:2 * ns] = np.eye(ns)
        if Jm.shape != (N, N):
            err(name, "J اندازهٔ H را دارد")
        return Hm, Jm, ns, m, factor

    def blk(M, i, j, ns, m):
        sizes = [ns, ns, m]
        r0 = sum(sizes[:i])
        c0 = sum(sizes[:j])
        return M[r0:r0 + sizes[i], c0:c0 + sizes[j]]

    def b_gcare(it, a):
        Hm, Jm, ns, m, factor = pencil_parts("gcare", a)
        A = blk(Hm, 0, 0, ns, m)
        G = blk(Hm, 0, 1, ns, m)
        B = blk(Hm, 0, 2, ns, m)
        Q = -blk(Hm, 1, 0, ns, m)
        S = -blk(Hm, 1, 2, ns, m)
        R = blk(Hm, 2, 2, ns, m)
        E = blk(Jm, 0, 0, ns, m)
        if m and np.all(R == 0):
            R = np.eye(m)
        # axis eigenvalues -> all empty, report -1
        from scipy.linalg import eig as geig
        w = geig(Hm, Jm, right=False)
        finite = w[np.isfinite(w)]
        if np.any(np.abs(finite.real) <= 1e-9):
            if factor:
                return multi_out(
                    it, [empty(), empty(), empty(),
                         empty()])
            return multi_out(it, [empty(), empty(),
                                  sc(-1)])
        try:
            X, _K, L = icare_core(A, B, sym(Q), sym(R),
                                  S, E, sym(G))
        except Exception:
            if factor:
                return multi_out(
                    it, [empty(), empty(), empty(),
                         empty()])
            return multi_out(it, [empty(), empty(),
                                  sc(-2)])
        if factor:
            return multi_out(it, [np.eye(ns), X,
                                  np.eye(ns), L])
        return multi_out(it, [X, L, sc(0)])

    def b_gdare(it, a):
        Hm, Jm, ns, m, factor = pencil_parts("gdare", a)
        A = blk(Hm, 0, 0, ns, m)
        B = blk(Hm, 0, 2, ns, m)
        Q = blk(Hm, 1, 0, ns, m)
        E = blk(Hm, 1, 1, ns, m).T
        S = -blk(Hm, 1, 2, ns, m)
        R = blk(Hm, 2, 2, ns, m)
        if m and np.all(R == 0):
            R = np.eye(m)
        from scipy.linalg import eig as geig
        w = geig(Hm, Jm, right=False)
        finite = w[np.isfinite(w)]
        if np.any(np.abs(np.abs(finite) - 1) <= 1e-9):
            if factor:
                return multi_out(
                    it, [empty(), empty(), empty(),
                         empty()])
            return multi_out(it, [empty(), empty(),
                                  sc(-1)])
        try:
            X, _K, L = idare_core(A, B, sym(Q), sym(R),
                                  S, E)
        except Exception:
            if factor:
                return multi_out(
                    it, [empty(), empty(), empty(),
                         empty()])
            return multi_out(it, [empty(), empty(),
                                  sc(-2)])
        if factor:
            return multi_out(it, [np.eye(ns), X,
                                  np.eye(ns), L])
        return multi_out(it, [X, L, sc(0)])

    def b_dlyapchol(it, a):
        need("dlyapchol", a, 2, 3)
        A = mat("dlyapchol", a[0], "A")
        B = mat("dlyapchol", a[1], "B")
        n = A.shape[0]
        if A.shape != (n, n) or B.shape[0] != n:
            err("dlyapchol", "اندازه‌ها ناسازگار است")
        E = np.eye(n)
        if len(a) == 3 and not is_empty(a[2]):
            E = mat("dlyapchol", a[2], "E")
        if np.max(np.abs(np.linalg.eigvals(
                np.linalg.solve(E, A)))) >= 1:
            err("dlyapchol", "مقادیر ویژهٔ A درون دایرهٔ "
                "واحدند")
        from scipy.linalg import solve_discrete_lyapunov
        # A X A' - E X E' + B B' = 0; transform
        # Ah = E^-1 A, Bh = E^-1 B, X solves standard
        Ah = np.linalg.solve(E, A)
        Bh = np.linalg.solve(E, B)
        X = solve_discrete_lyapunov(Ah, Bh @ Bh.T)
        X = sym(X)
        # Cholesky factor R with X = R' R (upper R)
        w, V = np.linalg.eigh(X)
        if w.min() < -1e-8 * (1 + w.max()):
            err("dlyapchol", "X معین مثبت نیست")
        w = np.clip(w, 0, None)
        # upper-triangular factor via Cholesky when PD,
        # else eigen factor (still R'R = X)
        try:
            R = np.linalg.cholesky(
                X + 1e-14 * np.eye(n)).T
            if np.max(np.abs(R.T @ R - X)) > \
                    1e-6 * (1 + np.max(np.abs(X))):
                raise np.linalg.LinAlgError
        except np.linalg.LinAlgError:
            R = np.diag(np.sqrt(w)) @ V.T
        resid = A @ X @ A.T - E @ X @ E.T + B @ B.T
        rel = np.linalg.norm(resid) / max(
            1.0, np.linalg.norm(B @ B.T))
        return multi_out(it, [R, sc(rel)])

    # ---------- LQG formation ----------
    def kest_parts(name, kest, k):
        p = sys_parts(name, kest)
        Ak, Bk, Ck, Dk = p["A"], p["B"], p["C"], p["D"]
        nx = Ak.shape[0]
        K = mat(name, k, "k")
        return p, Ak, Bk, Ck, Dk, nx, K

    def parse_controls(name, rest, nu_k):
        controls = None
        dof = "2dof"
        for v in rest:
            t = text_of(v)
            if t is not None:
                dof = text(name, v, "dof",
                           ["1dof", "2dof"])
            else:
                c = mat(name, v, "controls").ravel()
                controls = [int(x) - 1 for x in c]
                if any(x < 0 or x >= nu_k
                       for x in controls):
                    err(name, "controls بیرون بازه است")
        return dof, controls

    def b_lqgreg(it, a):
        need("lqgreg", a, 2, 3)
        p, Ak, Bk, Ck, Dk, nx, K = kest_parts(
            "lqgreg", a[0], a[1])
        nu = K.shape[0]
        if K.shape[1] != nx:
            err("lqgreg", "k اندازهٔ nu×nx دارد")
        _dof, controls = parse_controls(
            "lqgreg", a[2:], Bk.shape[1])
        if controls is None:
            controls = list(range(nu))
        if len(controls) != nu:
            err("lqgreg", "controls شمار nu دارد")
        meas = [j for j in range(Bk.shape[1])
                if j not in controls]
        Bu, By = Bk[:, controls], Bk[:, meas]
        Cx = Ck[:nx]
        Du, Dy = Dk[:nx][:, controls], Dk[:nx][:, meas]
        M = np.eye(nu) + K @ Du
        MinvK = np.linalg.solve(M, K)
        Areg = Ak - Bu @ MinvK @ Cx
        Breg = By - Bu @ MinvK @ Dy
        Creg = -MinvK @ Cx
        Dreg = -MinvK @ Dy
        return make_sys(Areg, Breg, Creg, Dreg, p["Ts"])

    def b_lqgtrack(it, a):
        need("lqgtrack", a, 2, 4)
        p, Ak, Bk, Ck, Dk, nx, K = kest_parts(
            "lqgtrack", a[0], a[1])
        nu = K.shape[0]
        ny = K.shape[1] - nx
        if ny <= 0:
            err("lqgtrack", "k اندازهٔ nu×(nx+ny) دارد")
        dof, controls = parse_controls(
            "lqgtrack", a[2:], Bk.shape[1])
        if controls is None:
            controls = list(range(nu))
        meas = [j for j in range(Bk.shape[1])
                if j not in controls]
        if len(meas) != ny:
            err("lqgtrack", "کانال‌های اندازه‌گیری kest "
                "شمار ny دارند")
        Kx, Ki = K[:, :nx], K[:, nx:]
        Bu, By = Bk[:, controls], Bk[:, meas]
        Cx = Ck[:nx]
        Du, Dy = Dk[:nx][:, controls], Dk[:nx][:, meas]
        ts = p["Ts"]
        # inputs w: 2dof [r;y], 1dof [e] with y=-e (D3)
        if dof == "2dof":
            # y_in = [0 I] w ; e = [I -I] w
            Ey = np.hstack([np.zeros((ny, ny)),
                            np.eye(ny)])
            Ee = np.hstack([np.eye(ny), -np.eye(ny)])
        else:
            Ey = -np.eye(ny)
            Ee = np.eye(ny)
        nw = Ey.shape[1]
        M = np.eye(nu) + Kx @ Du
        Minv = np.linalg.inv(M)
        # u = -Minv Kx Cx x - Minv Ki xi
        #     - Minv Kx Dy Ey w
        A11 = Ak - Bu @ Minv @ Kx @ Cx
        A12 = -Bu @ Minv @ Ki
        B1 = By @ Ey - Bu @ Minv @ Kx @ Dy @ Ey
        if ts == 0:
            A21 = np.zeros((ny, nx))
            A22 = np.zeros((ny, ny))
            B2 = Ee
        else:
            A21 = np.zeros((ny, nx))
            A22 = np.eye(ny)
            B2 = ts * Ee
        Areg = np.block([[A11, A12], [A21, A22]])
        Breg = np.vstack([B1, B2])
        Creg = np.hstack([-Minv @ Kx @ Cx, -Minv @ Ki])
        Dreg = -Minv @ Kx @ Dy @ Ey
        return make_sys(Areg, Breg, Creg, Dreg, ts)

    # ---------- delays ----------
    def b_thiran(it, a):
        need("thiran", a, 2, 3)
        tau = scalar("thiran", a[0], "tau",
                     nonnegative=True)
        ts = scalar("thiran", a[1], "Ts", positive=True)
        D = tau / ts
        order = int(math.ceil(D - 1e-12)) if D > 0 else 0
        if len(a) == 3:
            order = int(scalar("thiran", a[2], "order",
                               nonnegative=True))
        if order == 0:
            num = np.array([[1.0]])
            den = np.array([[1.0]])
        else:
            den = np.zeros(order + 1)
            if abs(D - round(D)) < 1e-12 and \
                    int(round(D)) == order:
                den[0] = 1.0
                num = den[::-1].copy()
                return struct_of({
                    "Numerator": num.reshape(1, -1),
                    "Denominator": den.reshape(1, -1),
                    "Ts": sc(ts)})
            for k in range(order + 1):
                prod = 1.0
                for nn in range(order + 1):
                    prod *= (D - order + nn) / \
                        (D - order + k + nn)
                den[k] = ((-1) ** k) * math.comb(order, k) \
                    * prod
            num = den[::-1].copy()
        return struct_of({
            "Numerator": num.reshape(1, -1),
            "Denominator": den.reshape(1, -1),
            "Ts": sc(ts)})

    def shift_augment(A, B, C, D, kin, kout):
        """Insert kin[j] delay states on input j and
        kout[i] on output i (discrete)."""
        n = A.shape[0]
        ny, nu = D.shape
        # input chains: state blocks per input
        blocks = []
        total_in = sum(kin)
        # new state [x; xin]; u_j = last of chain or input
        A2 = np.zeros((n + total_in, n + total_in))
        B2 = np.zeros((n + total_in, nu))
        A2[:n, :n] = A
        C2 = np.zeros((ny, n + total_in))
        C2[:, :n] = C
        D2 = D.copy()
        off = n
        for j in range(nu):
            k = kin[j]
            if k == 0:
                B2[:n, j] = B[:, j]
                continue
            # chain states s1..sk: s1' = u, si' = s(i-1)
            # plant input = sk
            A2[:n, off + k - 1] += B[:, j]
            C2[:, off + k - 1] += D[:, j]
            D2[:, j] = 0
            B2[off, j] = 1.0
            for i in range(1, k):
                A2[off + i, off + i - 1] = 1.0
            off += k
        A, B, C, D = A2, B2, C2, D2
        n = A.shape[0]
        total_out = sum(kout)
        A3 = np.zeros((n + total_out, n + total_out))
        B3 = np.zeros((n + total_out, nu))
        C3 = np.zeros((ny, n + total_out))
        D3 = D.copy()
        A3[:n, :n] = A
        B3[:n] = B
        off = n
        for i in range(ny):
            k = kout[i]
            if k == 0:
                C3[i, :n] = C[i]
                continue
            # chain t1..tk: t1' = y_i, ti'=t(i-1), out=tk
            A3[off, :n] = C[i]
            B3[off] = D[i]
            D3[i] = 0
            C3[i, off + k - 1] = 1.0
            for t in range(1, k):
                A3[off + t, off + t - 1] = 1.0
            off += k
        return A3, B3, C3, D3

    def b_delay2z(it, a):
        need("delay2z", a, 1, 1)
        p = sys_parts("delay2z", a[0])
        ts = p["Ts"]
        if ts <= 0:
            err("delay2z", "مدل گسسته لازم است")
        d = p["raw"]
        ny, nu = p["D"].shape
        kin_s = delay_vec("delay2z", d, "InputDelay", nu)
        kout_s = delay_vec("delay2z", d, "OutputDelay",
                           ny)
        if "ioDelay" in d:
            io = mat("delay2z", d["ioDelay"], "ioDelay")
            if io.shape == (1, 1):
                kin_s = kin_s + io.ravel()[0]
            elif np.all(io == np.diag(np.diag(io))) and \
                    io.shape == (ny, nu) and ny == nu:
                kout_s = kout_s + np.diag(io)
            else:
                err("delay2z", "ioDelay ماتریسی پشتیبانی "
                    "نمی‌شود (مرز D4)")

        def steps(vals):
            out = []
            for v in vals:
                k = v / ts
                if abs(k - round(k)) > 1e-6 or k < 0:
                    err("delay2z", "تأخیر مضرب صحیح Ts "
                        "است (مرز D4)")
                out.append(int(round(k)))
            return out

        kin, kout = steps(kin_s), steps(kout_s)
        A, B, C, D = p["A"], p["B"], p["C"], p["D"]
        extra = {}
        # internal delays via delay model
        tau = delay_vec("delay2z", d, "InternalDelay", 0) \
            if "InternalDelay" in d else np.zeros(0)
        if tau.size and np.any(tau > 0):
            if "B1" not in d:
                err("delay2z", "تأخیر درونی بی‌مدل تأخیر "
                    "پشتیبانی نمی‌شود (مرز D4)")
            ktau = steps(tau)
            B1 = mat("delay2z", d["B1"], "B1")
            B2 = mat("delay2z", d["B2"], "B2")
            C1 = mat("delay2z", d["C1"], "C1")
            C2 = mat("delay2z", d["C2"], "C2")
            D11 = mat("delay2z", d["D11"], "D11")
            D12 = mat("delay2z", d["D12"], "D12")
            D21 = mat("delay2z", d["D21"], "D21")
            D22 = mat("delay2z", d["D22"], "D22")
            # H inputs [w;u], outputs [z;y]; delay z->w
            H_A, H_B = A, np.hstack([B1, B2])
            H_C = np.vstack([C1, C2])
            H_D = np.block([[D11, D12], [D21, D22]])
            nz = len(ktau)
            # augment: inputs [u], outputs [y] with
            # internal chain states fed by z
            total = sum(ktau)
            n0 = A.shape[0]
            A2 = np.zeros((n0 + total, n0 + total))
            B2m = np.zeros((n0 + total, nu))
            C2m = np.zeros((ny, n0 + total))
            D2m = D22.copy()
            A2[:n0, :n0] = A
            B2m[:n0] = B2
            C2m[:, :n0] = C2
            off = n0
            for i in range(nz):
                k = ktau[i]
                if k == 0:
                    # w_i = z_i algebraic: fold in
                    # (handled by zero-delay A,B,C,D if
                    # all zero; mixed case unsupported)
                    err("delay2z", "تأخیر درونی صفر در "
                        "میان تأخیرها پشتیبانی نمی‌شود "
                        "(مرز D4)")
                # w_i = last chain state
                A2[:n0, off + k - 1] += B1[:, i]
                C2m[:, off + k - 1] += D21[:, i]
                # first chain state' = z_i
                A2[off, :n0] = C1[i]
                B2m[off] = D12[i]
                for j in range(nz):
                    kj = ktau[j]
                    # z_i depends on w_j = last state j
                    off_j = n0 + sum(ktau[:j])
                    A2[off, off_j + kj - 1] += D11[i, j]
                for t in range(1, k):
                    A2[off + t, off + t - 1] = 1.0
                off += k
            A, B, C, D = A2, B2m, C2m, D2m
        A, B, C, D = shift_augment(A, B, C, D, kin, kout)
        in_names = names_of(d.get("InputName"), nu) \
            if "InputName" in d else None
        out_names = names_of(d.get("OutputName"), ny) \
            if "OutputName" in d else None
        return make_sys(A, B, C, D, ts, extra,
                        in_names, out_names)

    def b_hasinternaldelay(it, a):
        need("hasInternalDelay", a, 1, 1)
        d = sdict(a[0])
        val = False
        if d is not None and "InternalDelay" in d:
            tau = mat("hasInternalDelay",
                      d["InternalDelay"], "InternalDelay")
            val = bool(np.any(tau > 0))
        return np.array([[val]])

    def b_getdelaymodel(it, a):
        need("getDelayModel", a, 1, 2)
        if len(a) == 2:
            text("getDelayModel", a[1], "form", ["lft"])
        p = sys_parts("getDelayModel", a[0])
        d = p["raw"]
        tau = np.zeros((0, 1))
        if "InternalDelay" in d:
            tau = mat("getDelayModel", d["InternalDelay"],
                      "InternalDelay").reshape(-1, 1)
            tau = tau[tau.ravel() > 0].reshape(-1, 1)
        nout = it._nout_stack[-1] \
            if getattr(it, "_nout_stack", None) else 1
        if nout <= 2:
            if "B1" in d and tau.size:
                B1 = mat("getDelayModel", d["B1"], "B1")
                B2 = mat("getDelayModel", d["B2"], "B2")
                C1 = mat("getDelayModel", d["C1"], "C1")
                C2 = mat("getDelayModel", d["C2"], "C2")
                D11 = mat("getDelayModel", d["D11"], "D11")
                D12 = mat("getDelayModel", d["D12"], "D12")
                D21 = mat("getDelayModel", d["D21"], "D21")
                D22 = mat("getDelayModel", d["D22"], "D22")
                H = make_sys(
                    mat("getDelayModel", d["DelayA"],
                        "A") if "DelayA" in d else p["A"],
                    np.hstack([B1, B2]),
                    np.vstack([C1, C2]),
                    np.block([[D11, D12], [D21, D22]]),
                    p["Ts"])
            else:
                H = make_sys(p["A"], p["B"], p["C"],
                             p["D"], p["Ts"])
                tau = np.zeros((0, 1))
            return multi_out(it, [H, tau])
        # 11-output matrix form
        if "B1" in d and tau.size:
            outs = [mat("getDelayModel", d["DelayA"],
                        "A") if "DelayA" in d else p["A"],
                    mat("getDelayModel", d["B1"], "B1"),
                    mat("getDelayModel", d["B2"], "B2"),
                    mat("getDelayModel", d["C1"], "C1"),
                    mat("getDelayModel", d["C2"], "C2"),
                    mat("getDelayModel", d["D11"], "D11"),
                    mat("getDelayModel", d["D12"], "D12"),
                    mat("getDelayModel", d["D21"], "D21"),
                    mat("getDelayModel", d["D22"], "D22"),
                    empty(), tau]
        else:
            outs = [p["A"], p["B"], empty(), p["C"],
                    empty(), p["D"], empty(), empty(),
                    empty(), empty(), np.zeros((0, 1))]
        return multi_out(it, outs)

    def b_setdelaymodel(it, a):
        if len(a) == 2:
            p = sys_parts("setDelayModel", a[0])
            tau = mat("setDelayModel", a[1], "tau") \
                .ravel()
            nz = tau.size
            ny, nu = p["D"].shape
            if ny < nz or nu < nz:
                err("setDelayModel", "H دست‌کم nz ورودی و "
                    "خروجی دارد")
            # H inputs [w;u], outputs [z;y]
            B1, B2 = p["B"][:, :nz], p["B"][:, nz:]
            C1, C2 = p["C"][:nz], p["C"][nz:]
            D11 = p["D"][:nz, :nz]
            D12 = p["D"][:nz, nz:]
            D21 = p["D"][nz:, :nz]
            D22 = p["D"][nz:, nz:]
            A, ts = p["A"], p["Ts"]
        elif len(a) == 10:
            A = mat("setDelayModel", a[0], "A")
            B1 = mat("setDelayModel", a[1], "B1")
            B2 = mat("setDelayModel", a[2], "B2")
            C1 = mat("setDelayModel", a[3], "C1")
            C2 = mat("setDelayModel", a[4], "C2")
            D11 = mat("setDelayModel", a[5], "D11")
            D12 = mat("setDelayModel", a[6], "D12")
            D21 = mat("setDelayModel", a[7], "D21")
            D22 = mat("setDelayModel", a[8], "D22")
            tau = mat("setDelayModel", a[9], "tau").ravel()
            ts = 0.0
        else:
            err("setDelayModel", "صورت (H,tau) یا "
                "(A,B1,B2,C1,C2,D11,D12,D21,D22,tau) است")
        if np.any(tau < 0):
            err("setDelayModel", "tau نامنفی است")
        nz = tau.size
        # zero-delay A,B,C,D (w = z)
        try:
            Minv = np.linalg.inv(np.eye(nz) - D11) \
                if nz else np.zeros((0, 0))
            A0 = A + B1 @ Minv @ C1
            B0 = B2 + B1 @ Minv @ D12
            C0 = C2 + D21 @ Minv @ C1
            D0 = D22 + D21 @ Minv @ D12
        except np.linalg.LinAlgError:
            A0, B0, C0, D0 = A, B2, C2, D22
        extra = {"InternalDelay": tau.reshape(-1, 1),
                 "DelayA": A,
                 "B1": B1, "B2": B2, "C1": C1, "C2": C2,
                 "D11": D11, "D12": D12, "D21": D21,
                 "D22": D22}
        return make_sys(A0, B0, C0, D0, ts, extra)

    # ---------- generalized / tunable blocks ----------
    def block_value(v):
        d = sdict(v)
        if d is not None and "Value" in d:
            return mat("block", d["Value"], "Value"), d
        return None, d

    def collect_blocks(vals):
        blocks = {}
        for v in vals:
            d = sdict(v)
            if d is None:
                continue
            if "Blocks" in d and isinstance(
                    d["Blocks"], StructArray):
                bd = sdict(d["Blocks"])
                if bd:
                    blocks.update(bd)
            if d.get("Type") in ("realp", "tunableSS",
                                 "AnalysisPoint") and \
                    "Name" in d:
                blocks[text_of(d["Name"]) or "block"] = v
        return blocks

    def b_realp(it, a):
        need("realp", a, 1, 2)
        name = text("realp", a[0], "name")
        val = np.array([[1.0]])
        if len(a) == 2:
            val = mat("realp", a[1], "value")
        return struct_of({
            "Name": name, "Value": val,
            "Minimum": np.full(val.shape, -np.inf),
            "Maximum": np.full(val.shape, np.inf),
            "Free": np.ones(val.shape),
            "Scale": sc(1), "Type": "realp",
            "A": empty(), "B": np.zeros((0, val.shape[1])),
            "C": np.zeros((val.shape[0], 0)), "D": val,
            "Ts": sc(0)})

    def b_genmat(it, a):
        need("genmat", a, 1, 1)
        val, d = block_value(a[0])
        if val is None:
            val = mat("genmat", a[0], "A")
            blocks = {}
        else:
            blocks = collect_blocks([a[0]])
            if d is not None and d.get("Type") == "realp":
                blocks[text_of(d["Name"]) or "block"] = a[0]
        return struct_of({
            "Name": "", "Value": val, "Type": "genmat",
            "Blocks": struct_of(blocks) if blocks
            else struct_of({})})

    def nv_pairs(name, args, allowed):
        if len(args) % 2:
            err(name, "جفت نام-مقدار لازم است")
        out = {}
        for i in range(0, len(args), 2):
            k = text_of(args[i])
            if k is None or k.strip() not in allowed:
                err(name, f"گزینهٔ ناشناخته {k}")
            out[k.strip()] = args[i + 1]
        return out

    def b_genss(it, a):
        need("genss", a, 1)
        # split name-value tail
        i = 0
        while i < len(a) and text_of(a[i]) is None:
            i += 1
        pos, rest = a[:i], a[i:]
        opts = nv_pairs("genss", rest,
                        ["InputName", "OutputName",
                         "InputDelay", "OutputDelay",
                         "Ts", "Name"])
        blocks = collect_blocks(pos)
        if len(pos) == 1:
            p = sys_parts("genss", pos[0])
            A, B, C, D, ts = p["A"], p["B"], p["C"], \
                p["D"], p["Ts"]
            raw = p["raw"]
            if "Blocks" in raw and isinstance(
                    raw["Blocks"], StructArray):
                bd = sdict(raw["Blocks"])
                if bd:
                    blocks.update(bd)
        elif len(pos) in (4, 5):
            vals = []
            for v in pos[:4]:
                val, _d = block_value(v)
                vals.append(val if val is not None
                            else mat("genss", v, "ماتریس"))
            A, B, C, D = vals
            ts = scalar("genss", pos[4], "Ts",
                        nonnegative=True) \
                if len(pos) == 5 else 0.0
            raw = {}
        else:
            err("genss", "صورت genss(sys) یا "
                "genss(A,B,C,D[,Ts]) است")
        if "Ts" in opts:
            ts = scalar("genss", opts["Ts"], "Ts",
                        nonnegative=True)
        ny, nu = D.shape
        in_names = names_of(opts.get("InputName"), nu) \
            if "InputName" in opts else \
            (names_of(raw.get("InputName"), nu)
             if "InputName" in raw else None)
        out_names = names_of(opts.get("OutputName"), ny) \
            if "OutputName" in opts else \
            (names_of(raw.get("OutputName"), ny)
             if "OutputName" in raw else None)
        extra = {"Type": "genss",
                 "Blocks": struct_of(blocks) if blocks
                 else struct_of({})}
        for k in ("InputDelay", "OutputDelay", "Name",
                  "AnalysisPoints", "InternalDelay"):
            if k in opts:
                extra[k] = opts[k]
            elif k in raw:
                extra[k] = raw[k]
        return make_sys(A, B, C, D, ts, extra,
                        in_names, out_names)

    def b_sumblk(it, a):
        need("sumblk", a, 1)
        formula = text("sumblk", a[0], "formula")
        if "=" not in formula:
            err("sumblk", "formula صورت 'e = r - y' دارد")
        lhs, rhs = formula.split("=", 1)
        lhs = lhs.strip()
        # placeholders %name replaced by signames args
        signames = []
        size = 1
        for v in a[1:]:
            if text_of(v) is not None or \
                    isinstance(v, CellArray):
                signames.append(v)
            else:
                size = int(scalar("sumblk", v,
                                  "signalsize",
                                  positive=True))
        placeholders = re.findall(r"%([A-Za-z]\w*)",
                                  formula)
        if len(placeholders) != len(signames):
            err("sumblk", "شمار signames با جای‌نگهدارها "
                "برابر است")
        repl = {}
        for ph, sn in zip(placeholders, signames):
            names = names_of(sn, 10 ** 6) \
                if isinstance(sn, CellArray) else \
                [text("sumblk", sn, "signames")]
            if isinstance(sn, CellArray):
                flat = [c for row in sn.data for c in row]
                names = [text_of(c) or "" for c in flat]
            repl[ph] = names
            if len(names) > 1:
                size = len(names)
        # tokenise rhs terms
        rhs = rhs.strip()
        if not rhs:
            err("sumblk", "سمت راست خالی است")
        terms = re.findall(r"([+-]?)\s*(%?[A-Za-z]\w*)",
                           rhs)
        joined = "".join(s + t for s, t in terms)
        if joined.replace(" ", "") != \
                rhs.replace(" ", ""):
            err("sumblk", "formula فقط جمع و تفریق "
                "نام‌هاست")
        in_names, signs = [], []
        for sign, tok in terms:
            sgn = -1.0 if sign == "-" else 1.0
            if tok.startswith("%"):
                names = repl[tok[1:]]
                in_names.extend(names)
                signs.extend([sgn] * len(names))
            elif size > 1 and not signames:
                in_names.extend(
                    f"{tok}({i + 1})"
                    for i in range(size))
                signs.extend([sgn] * size)
            elif size > 1:
                in_names.extend(
                    f"{tok}({i + 1})"
                    for i in range(size))
                signs.extend([sgn] * size)
            else:
                in_names.append(tok)
                signs.append(sgn)
        if lhs.startswith("%"):
            out_names = repl[lhs[1:]]
        elif size > 1:
            out_names = [f"{lhs}({i + 1})"
                         for i in range(size)]
        else:
            out_names = [lhs]
        ny = len(out_names)
        nu = len(in_names)
        D = np.zeros((ny, nu))
        # each term block contributes sgn*I_size (or the
        # placeholder's own channels in order)
        col = 0
        for sign, tok in terms:
            sgn = -1.0 if sign == "-" else 1.0
            if tok.startswith("%"):
                wdt = len(repl[tok[1:]])
            else:
                wdt = size
            for i in range(min(ny, wdt)):
                D[i, col + i] = sgn
            col += wdt
        return make_sys(np.zeros((0, 0)),
                        np.zeros((0, nu)),
                        np.zeros((ny, 0)), D, 0.0,
                        {"Type": "sumblk"},
                        in_names, out_names)

    def b_analysispoint(it, a):
        need("AnalysisPoint", a, 1, 2)
        name = text("AnalysisPoint", a[0], "name")
        nch = 1
        if len(a) == 2:
            nch = int(scalar("AnalysisPoint", a[1], "N",
                             positive=True))
        loc = [name] if nch == 1 else \
            [f"{name}({i + 1})" for i in range(nch)]
        return make_sys(
            np.zeros((0, 0)), np.zeros((0, nch)),
            np.zeros((nch, 0)), np.eye(nch), 0.0,
            {"Name": name, "Type": "AnalysisPoint",
             "Location": names_store(loc),
             "Open": np.zeros((nch, 1))},
            loc, loc)

    def b_tunabless(it, a):
        need("tunableSS", a, 2, 6)
        name = text("tunableSS", a[0], "name")
        rest = list(a[1:])
        astruct = "full"
        if rest and text_of(rest[-1]) is not None:
            astruct = text("tunableSS", rest.pop(),
                           "Astruct",
                           ["full", "tridiag",
                            "companion"])
        ts = 0.0
        if len(rest) == 1:
            p = sys_parts("tunableSS", rest[0])
            A, B, C, D, ts = p["A"], p["B"], p["C"], \
                p["D"], p["Ts"]
        elif len(rest) in (3, 4):
            nx = int(scalar("tunableSS", rest[0], "Nx",
                            nonnegative=True))
            ny = int(scalar("tunableSS", rest[1], "Ny",
                            nonnegative=True))
            nu = int(scalar("tunableSS", rest[2], "Nu",
                            nonnegative=True))
            if len(rest) == 4:
                ts = scalar("tunableSS", rest[3], "Ts",
                            nonnegative=True)
            A = -np.eye(nx)
            if astruct == "companion" and nx:
                A = np.zeros((nx, nx))
                if nx > 1:
                    A[1:, :-1] = np.eye(nx - 1)
                A[:, -1] = -1.0
            B = np.ones((nx, nu))
            C = np.ones((ny, nx))
            D = np.zeros((ny, nu))
        else:
            err("tunableSS", "صورت (name,Nx,Ny,Nu[,Ts]) "
                "یا (name,sys) است")
        if astruct == "tridiag":
            nx = A.shape[0]
            mask = np.abs(np.subtract.outer(
                range(nx), range(nx))) <= 1
            A = A * mask
        return make_sys(A, B, C, D, ts,
                        {"Name": name,
                         "Type": "tunableSS",
                         "Astruct": astruct})

    # ---------- analysis-point extraction ----------
    def channel_names(p):
        ny, nu = p["D"].shape
        raw = p["raw"]
        return (names_of(raw.get("InputName"), nu),
                names_of(raw.get("OutputName"), ny))

    def name_list(name, v):
        t = text_of(v)
        if t is not None:
            return [t]
        if isinstance(v, CellArray):
            return [text_of(c) or ""
                    for row in v.data for c in row]
        err(name, "نام یا سلول نام‌ها لازم است")

    def select_channels(name, p, ins, outs):
        in_names, out_names = channel_names(p)
        try:
            ci = [in_names.index(x) for x in ins]
            ro = [out_names.index(x) for x in outs]
        except ValueError:
            err(name, "کانال نام‌دار یافت نشد (مرز D6)")
        return make_sys(p["A"], p["B"][:, ci],
                        p["C"][ro], p["D"][np.ix_(ro, ci)],
                        p["Ts"], {"Type": "genss"},
                        ins, outs)

    def b_getiotransfer(it, a):
        need("getIOTransfer", a, 3, 4)
        p = sys_parts("getIOTransfer", a[0])
        ins = name_list("getIOTransfer", a[1])
        outs = name_list("getIOTransfer", a[2])
        # opening argument accepted; channel selection
        # with opened inputs zeroed is the scope (D6)
        return select_channels("getIOTransfer", p,
                               ins, outs)

    def b_getpoints(it, a):
        need("getPoints", a, 1, 1)
        d = sdict(a[0])
        pts = []
        if d is not None:
            if "AnalysisPoints" in d:
                pts = name_list("getPoints",
                                d["AnalysisPoints"]) \
                    if not isinstance(
                        d["AnalysisPoints"],
                        np.ndarray) else []
            if "Blocks" in d and isinstance(
                    d["Blocks"], StructArray):
                bd = sdict(d["Blocks"]) or {}
                for _k, v in bd.items():
                    vd = sdict(v)
                    if vd is not None and vd.get(
                            "Type") == "AnalysisPoint":
                        loc = vd.get("Location")
                        pts.extend(name_list(
                            "getPoints", loc))
            if d.get("Type") == "AnalysisPoint":
                pts.extend(name_list(
                    "getPoints", d.get("Location")))
        # deduplicate, keep order
        seen, out = set(), []
        for x in pts:
            if x not in seen:
                seen.add(x)
                out.append(x)
        return cell_col(out)

    def sensitivity_sys(name, a, comp=False):
        need(name, a, 2, 3)
        p = sys_parts(name, a[0])
        loc = name_list(name, a[1])
        in_names, out_names = channel_names(p)
        if any(x not in in_names or x not in out_names
               for x in loc):
            err(name, "نقطهٔ تحلیل کانال ورودی و خروجی "
                "هم‌نام می‌خواهد (مرز D6)")
        ci = [in_names.index(x) for x in loc]
        ro = [out_names.index(x) for x in loc]
        return p, loc, ci, ro

    def b_getsensitivity(it, a):
        p, loc, ci, ro = sensitivity_sys(
            "getSensitivity", a)
        return make_sys(p["A"], p["B"][:, ci],
                        p["C"][ro],
                        p["D"][np.ix_(ro, ci)], p["Ts"],
                        {"Type": "genss"}, loc, loc)

    def b_getlooptransfer(it, a):
        need("getLoopTransfer", a, 2, 4)
        p, loc, ci, ro = sensitivity_sys(
            "getLoopTransfer", a[:2])
        sign = -1.0
        for v in a[2:]:
            if text_of(v) is None:
                sign = scalar("getLoopTransfer", v,
                              "sign")
                if sign not in (-1.0, 1.0):
                    err("getLoopTransfer",
                        "sign برابر ‎-1 یا 1 است")
        # S = disturbance->measurement at the point;
        # open loop L with S = (I - sign*L)^-1 for the
        # documented sign convention (sign=-1: negative
        # feedback, S=(I+L)^-1, L=S^-1-I).
        As, Bs = p["A"], p["B"][:, ci]
        Cs, Ds = p["C"][ro], p["D"][np.ix_(ro, ci)]
        if np.linalg.cond(Ds) > 1e14:
            err("getLoopTransfer", "S با D تکین وارون "
                "نمی‌شود (مرز D6)")
        Di = np.linalg.inv(Ds)
        # S^-1 realization
        Ainv = As - Bs @ Di @ Cs
        Binv = Bs @ Di
        Cinv = -Di @ Cs
        Dinv = Di
        k = len(loc)
        # L = sign*(I - S^-1)  [sign=-1 -> S^-1-I]
        return make_sys(Ainv, Binv, -sign * Cinv,
                        sign * (np.eye(k) - Dinv),
                        p["Ts"], {"Type": "genss"},
                        loc, loc)

    def b_isstatic(it, a):
        need("isstatic", a, 1, 1)
        p = sys_parts("isstatic", a[0])
        d = p["raw"]
        dyn = p["A"].shape[0] > 0
        for key in ("InputDelay", "OutputDelay",
                    "ioDelay", "InternalDelay"):
            if key in d:
                v = mat("isstatic", d[key], key)
                if np.any(v > 0):
                    dyn = True
        return np.array([[not dyn]])

    # ---------- pid2 ----------
    def b_pid2(it, a):
        # pid2(sys) conversion unsupported (D7) unless
        # the struct already carries pid2 fields
        if len(a) == 1 and sdict(a[0]) is not None:
            d = sdict(a[0])
            if "Kp" in d and "b" in d:
                return a[0]
            err("pid2", "تبدیل pid2(sys) پشتیبانی "
                "نمی‌شود (مرز D7)")
        need("pid2", a, 0, 7)
        vals = [1.0, 0.0, 0.0, 0.0, 1.0, 1.0, 0.0]
        names = ["Kp", "Ki", "Kd", "Tf", "b", "c", "Ts"]
        for i, v in enumerate(a):
            vals[i] = scalar("pid2", v, names[i])
        Kp, Ki, Kd, Tf, b, c, ts = vals
        if Tf < 0 or ts < 0:
            err("pid2", "Tf و Ts نامنفی‌اند")
        extra = {"Kp": sc(Kp), "Ki": sc(Ki),
                 "Kd": sc(Kd), "Tf": sc(Tf), "b": sc(b),
                 "c": sc(c), "Type": "pid2"}
        # channel polynomials Cr, Cy (continuous form;
        # discrete ForwardEuler noted in D7)
        # Cr = Kp*b + Ki/s + Kd*c*s/(Tf*s+1)
        # common den s*(Tf*s+1) or s
        if Tf > 0:
            den = np.array([Tf, 1.0, 0.0])
            num_r = np.array([Kp * b * Tf + Kd * c,
                              Kp * b + Ki * Tf, Ki])
            num_y = -np.array([Kp * Tf + Kd,
                               Kp + Ki * Tf, Ki])
        else:
            den = np.array([1.0, 0.0])
            num_r = np.array([Kd * c, Kp * b, Ki])
            num_y = -np.array([Kd, Kp, Ki])
        extra["NumeratorR"] = num_r.reshape(1, -1)
        extra["NumeratorY"] = num_y.reshape(1, -1)
        extra["Denominator"] = den.reshape(1, -1)
        if ts == 0 and Tf == 0 and Kd != 0:
            # improper derivative: polynomial form only
            d = dict(extra)
            d["Ts"] = sc(0)
            return struct_of(d)
        # state [xi; xd], inputs [r; y]
        if ts == 0:
            if Tf > 0:
                A = np.array([[0.0, 0.0],
                              [0.0, -1.0 / Tf]])
                B = np.array([[1.0, -1.0],
                              [c / Tf, -1.0 / Tf]])
                C = np.array([[Ki, -Kd / Tf]])
                D = np.array([[Kp * b + Kd * c / Tf,
                               -Kp - Kd / Tf]])
            else:
                A = np.zeros((1, 1))
                B = np.array([[1.0, -1.0]])
                C = np.array([[Ki]])
                D = np.array([[Kp * b, -Kp]])
        else:
            if Tf + ts == 0:
                err("pid2", "Tf+Ts صفر نمی‌شود")
            alpha = Tf / (Tf + ts)
            g = Kd / (Tf + ts)
            A = np.array([[1.0, 0.0], [0.0, alpha]])
            B = np.array([[ts, -ts], [c, -1.0]])
            C = np.array([[Ki, g * (alpha - 1)]])
            D = np.array([[Kp * b + g * c, -Kp - g]])
        sys = make_sys(A, B, C, D, ts, extra,
                       ["r", "y"], ["u"])
        return sys

    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("icare", b_icare,
        "[X,K,L,info] = icare(A,B,Q,R,S,E,G)\nحل‌گر ضمنی "
        "ریکاتی پیوسته.\nمثال: [X,K,L]=icare(-1,1,1,1);"
        " s=X", (-1, 4))
    reg("idare", b_idare,
        "[X,K,L,info] = idare(A,B,Q,R,S,E)\nحل‌گر ضمنی "
        "ریکاتی گسسته.\nمثال: [X,K,L]=idare(0.5,1,1,1);"
        " s=X", (-1, 4))
    reg("dlyapchol", b_dlyapchol,
        "R = dlyapchol(A,B)\nعامل چولسکی جواب لیاپانوف "
        "گسسته، X=R'*R.\nمثال: R=dlyapchol(0.5,1);"
        " s=R'*R", (-1, 2))
    reg("gcare", b_gcare,
        "[X,L,report] = gcare(H,J,ns)\nحل‌گر تعمیم‌یافتهٔ "
        "ریکاتی پیوسته از مداد همیلتونی.\nمثال: "
        "[X,L,r]=gcare([-1 0 1;-1 1 0;0 1 1],"
        "[1 0 0;0 1 0;0 0 0],1); s=X", (-1, 4))
    reg("gdare", b_gdare,
        "[X,L,report] = gdare(H,J,ns)\nحل‌گر تعمیم‌یافتهٔ "
        "ریکاتی گسسته از مداد سیمپلکتیک.\nمثال: "
        "[X,L,r]=gdare([0.5 0 1;1 1 0;0 0 1],"
        "[1 0 0;0 0.5 0;0 1 0],1); s=X", (-1, 4))
    reg("lqgreg", b_lqgreg,
        "rlqg = lqgreg(kest,k)\nتنظیم‌گر LQG از تخمین‌گر "
        "کالمن و بهرهٔ حالت.\nمثال: kest=kalman("
        "ss(-1,1,1,0),1,1); o=lqgreg(kest,1); s=o.A")
    reg("lqgtrack", b_lqgtrack,
        "C = lqgtrack(kest,k)\nکنترل‌گر سرووی LQG با "
        "عمل انتگرالی.\nمثال: kest=kalman(ss(-1,1,1,0),"
        "1,1); o=lqgtrack(kest,[1 1]); s=o.A(1,1)")
    reg("thiran", b_thiran,
        "sys = thiran(tau,Ts)\nفیلتر تأخیر کسری Thiran "
        "تمام‌گذر.\nمثال: o=thiran(0.25,0.1);"
        " s=o.Numerator(1)")
    reg("delay2z", b_delay2z,
        "sysnd = delay2z(sysd)\nتبدیل تأخیر مدل گسسته به "
        "قطب در z=0.\nمثال: o=delay2z(tf([1],[1 -0.5],"
        "0.1,'InputDelay',0.2)); s=o.Denominator(3)")
    reg("hasInternalDelay", b_hasinternaldelay,
        "tf = hasInternalDelay(sys)\nآیا مدل تأخیر درونی "
        "دارد.\nمثال: s=hasInternalDelay(ss(-1,1,1,0))")
    reg("getDelayModel", b_getdelaymodel,
        "[H,tau] = getDelayModel(sys)\nتجزیهٔ مدل تأخیر "
        "درونی به بخش بی‌تأخیر و tau.\nمثال: "
        "[H,tau]=getDelayModel(ss(-1,1,1,0));"
        " s=numel(tau)", (-1, 11))
    reg("setDelayModel", b_setdelaymodel,
        "sys = setDelayModel(H,tau)\nساخت مدل با تأخیر "
        "درونی از اتصال LFT.\nمثال: o=setDelayModel("
        "ss([-1 0;0 -2],[1 0;0 1],[1 0;0 1],"
        "[0 0;0 0]),1); s=o.InternalDelay")
    reg("genss", b_genss,
        "sys = genss(A,B,C,D)\nمدل فضای حالت تعمیم‌یافته "
        "با بلوک‌های قابل تنظیم.\nمثال: o=genss(-1,1,1,0);"
        " s=o.A")
    reg("genmat", b_genmat,
        "M = genmat(A)\nماتریس تعمیم‌یافته با پارامترهای "
        "قابل تنظیم.\nمثال: o=genmat([1 2]); s=o.Value(2)")
    reg("realp", b_realp,
        "p = realp(name,value)\nپارامتر حقیقی قابل "
        "تنظیم.\nمثال: o=realp('a',3); s=o.Value")
    reg("sumblk", b_sumblk,
        "S = sumblk(formula)\nاتصال جمع نام‌محور.\nمثال: "
        "o=sumblk('e = r - y'); s=o.D(2)")
    reg("AnalysisPoint", b_analysispoint,
        "AP = AnalysisPoint(name,N)\nنقطهٔ تحلیل برای "
        "استخراج پاسخ.\nمثال: o=AnalysisPoint('u');"
        " s=o.D")
    reg("tunableSS", b_tunabless,
        "blk = tunableSS(name,Nx,Ny,Nu)\nمدل فضای حالت "
        "قابل تنظیم با مرتبهٔ ثابت.\nمثال: "
        "o=tunableSS('C',2,1,1); s=o.A(1,1)")
    reg("getIOTransfer", b_getiotransfer,
        "H = getIOTransfer(T,inputs,outputs)\nتابع تبدیل "
        "ورودی-خروجی مدل تعمیم‌یافته.\nمثال: "
        "T=genss(-1,1,1,0,'InputName','r',"
        "'OutputName','y'); o=getIOTransfer(T,'r','y');"
        " s=o.A")
    reg("getLoopTransfer", b_getlooptransfer,
        "L = getLoopTransfer(T,location,sign)\nتابع "
        "تبدیل حلقهٔ باز در نقطهٔ تحلیل.\nمثال: "
        "T=genss(-2,[1 1],[1;1],[0 0;0 1],"
        "'InputName',{'r','u'},'OutputName',{'y','u'});"
        " o=getLoopTransfer(T,'u',-1); s=o.A")
    reg("getSensitivity", b_getsensitivity,
        "S = getSensitivity(T,location)\nتابع حساسیت در "
        "نقطهٔ تحلیل.\nمثال: T=genss(-2,[1 1],[1;1],"
        "[0 0;0 0],'InputName',{'r','u'},"
        "'OutputName',{'y','u'}); "
        "o=getSensitivity(T,'u'); s=o.A")
    reg("getPoints", b_getpoints,
        "pts = getPoints(T)\nفهرست نقاط تحلیل مدل "
        "تعمیم‌یافته.\nمثال: o=getPoints(AnalysisPoint("
        "'u')); s=numel(o)")
    reg("isstatic", b_isstatic,
        "tf = isstatic(sys)\nآیا مدل بهرهٔ ایستاست.\n"
        "مثال: s=isstatic(tf([2],[1]))")
    reg("pid2", b_pid2,
        "C2 = pid2(Kp,Ki,Kd,Tf,b,c)\nکنترل‌گر PID "
        "دودرجه‌آزادی فرم موازی.\nمثال: "
        "o=pid2(1,2,0,0,0.5,1); s=o.Kp")
    return S
