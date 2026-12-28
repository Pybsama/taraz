"""Plan-2 step 290 (Lane 2): linear-algebra family fuzz.

Witness: fuzz290_scratch.py, seeds 290290/2718/42, 21,399
elementwise cases against NumPy as independent reference
(unique values compared directly; lu/qr/chol/svd/eig/balance/
hess/schur compared by reconstruction and structure residuals,
since signs and ordering are not unique).  1,077 mismatches
before this module; the four missing documented MathWorks
names fixed here are csf2rsf, planerot, qrdelete and qrinsert
(456 elements).  Everything else is catalogued in
fuzz290-fa.md (singular inv/mldivide/linsolve, balance
'noscale', generalised schur(A,B)/hess(A,B), empty
hess/schur/balance, det/inv text leak and ignored extra
argument) because ext_fuzz* may not redefine a core builtin.

csf2rsf(Uc,Tc) converts a complex Schur form to the real
Schur form: conjugate eigenvalue pairs on the diagonal of Tc
(adjacent, as schur(...,'complex') of a real matrix produces)
become 2-by-2 real blocks, U is real orthogonal, T real
quasi-upper-triangular and U*T*U' = Uc*Tc*Uc'.
planerot(x) returns the Givens rotation G with y = G*x and
y(2) = 0.  qrdelete/qrinsert update a QR factorisation when
a column (or, with 'row', a row) of A = Q*R is deleted or
inserted, by Givens rotations for the column forms.
"""
import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    multi_out = H["multi_out"]
    text_of = H["text_of"]
    cat = "جبر خطی"

    def err(msg):
        raise EvalError(msg)

    def numeric(name, v):
        if text_of(v) is not None:
            err(f"{name}: ماتریس عددی می‌خواهد، نه رشته")
        try:
            a = np.asarray(H["as_array"](v), dtype=complex)
        except Exception:
            err(f"{name}: ماتریس عددی می‌خواهد")
        if a.ndim != 2:
            err(f"{name}: ماتریس دوبعدی لازم است")
        return a

    def real_if(a):
        return a.real if np.max(np.abs(a.imag), initial=0) == 0 else a

    def index(name, v, hi):
        a = numeric(name, v)
        if a.size != 1:
            err(f"{name}: شاخص عدد اسکالر است")
        x = a.ravel()[0]
        if x.imag or x.real != int(x.real) or not 1 <= x.real <= hi:
            err(f"{name}: شاخص صحیح میان 1 و {hi} است")
        return int(x.real)

    # ------------------------------------------------ csf2rsf
    def csf2rsf(it, a):
        if len(a) != 2:
            err("csf2rsf دو ورودی می‌خواهد: "
                "[U, T] = csf2rsf(Uc, Tc)")
        Uc = numeric("csf2rsf", a[0])
        Tc = numeric("csf2rsf", a[1])
        n = Uc.shape[0]
        if Uc.shape != (n, n) or Tc.shape != (n, n):
            err("csf2rsf: Uc و Tc مربعی هم‌اندازه‌اند")
        if n == 0:
            return multi_out(it, [np.empty((0, 0)), np.empty((0, 0))])
        scale = max(1.0, float(np.max(np.abs(Tc))))
        if np.max(np.abs(np.tril(Tc, -1)), initial=0) > 1e-8 * scale:
            err("csf2rsf: Tc بالامثلثی است (فرم شور مختلط)")
        A = Uc @ Tc @ Uc.conj().T
        if np.max(np.abs(A.imag)) > 1e-8 * scale:
            err("csf2rsf: ماتریس نخست حقیقی نیست؛ فرم شور "
                "حقیقی ندارد")
        A = A.real
        cols = []
        i = 0
        while i < n:
            lam = Tc[i, i]
            if abs(lam.imag) <= 1e-10 * scale:
                v = Uc[:, i]
                k = int(np.argmax(np.abs(v)))
                if abs(v[k]) == 0:
                    err("csf2rsf: ستون Uc صفر است")
                v = v * np.exp(-1j * np.angle(v[k]))
                if np.max(np.abs(v.imag)) > 1e-8:
                    err("csf2rsf: بردار ویژهٔ مقدار ویژهٔ حقیقی "
                        "حقیقی نمی‌شود")
                v = v.real
                cols.append(v / np.linalg.norm(v))
                i += 1
            else:
                if i + 1 >= n or abs(Tc[i + 1, i + 1]
                                     - lam.conjugate()) \
                        > 1e-8 * scale:
                    err("csf2rsf: جفت مقدار ویژهٔ مزدوج باید "
                        "کنار هم روی قطر Tc باشد")
                u = Uc[:, i]
                basis = np.column_stack([u.real, u.imag])
                q, _ = np.linalg.qr(basis)
                if q.shape[1] != 2:
                    err("csf2rsf: زیرفضای جفت مزدوج دوبعدی نیست")
                cols.extend([q[:, 0], q[:, 1]])
                i += 2
        U = np.column_stack(cols)
        # Re-orthonormalise against drift; the nested invariant
        # subspaces are unchanged, so T stays quasi-triangular.
        U, _ = np.linalg.qr(U)
        # QR sign flips can mix a 2-by-2 block's columns only
        # within their span order; restore block structure by
        # zeroing the (numerically zero) entries below the
        # first subdiagonal and inside real-eigenvalue columns.
        T = U.T @ A @ U
        T = np.triu(T, -1)
        i = 0
        while i < n:
            if abs(Tc[i, i].imag) <= 1e-10 * scale:
                if i + 1 < n:
                    T[i + 1, i] = 0.0
                i += 1
            else:
                i += 2
        return multi_out(it, [U, T])

    # ------------------------------------------------ planerot
    def planerot(it, a):
        if len(a) != 1:
            err("planerot یک ورودی می‌خواهد: [G, y] = planerot(x)")
        x = numeric("planerot", a[0])
        if x.size != 2 or min(x.shape) != 1:
            err("planerot: x بردار دو عنصری است")
        x = x.ravel()
        r = float(np.linalg.norm(x))
        if r == 0:
            G = np.eye(2)
            y = np.zeros((2, 1))
        else:
            G = np.array([[x[0].conjugate(), x[1].conjugate()],
                          [-x[1], x[0]]]) / r
            y = np.array([[r], [0.0]], dtype=complex)
        return multi_out(it, [real_if(G), real_if(y)])

    # ------------------------------------------------ qr update
    def givens_zero(R, Q, k, col):
        """Zero R[k+1, col] with a rotation of rows k, k+1."""
        a_, b_ = R[k, col], R[k + 1, col]
        r = math.hypot(abs(a_), abs(b_))
        if r == 0:
            return R, Q
        # G = [[c, s], [-conj(s), c]] with c real, G @ [a;b] = [r';0]
        c = abs(a_) / r
        if a_ == 0:
            s = b_.conjugate() / abs(b_)
            c = 0.0
        else:
            s = (a_ / abs(a_)) * b_.conjugate() / r
        G = np.array([[c, s], [-s.conjugate(), c]], dtype=complex)
        R[k:k + 2, :] = G @ R[k:k + 2, :]
        Q[:, k:k + 2] = Q[:, k:k + 2] @ G.conj().T
        R[k + 1, col] = 0.0
        return R, Q

    def orientation(name, a, idx):
        if len(a) <= idx:
            return "col"
        t = text_of(a[idx])
        if t is None or t.lower() not in ("col", "row"):
            err(f"{name}: جهت 'col' یا 'row' است")
        return t.lower()

    def qrdelete(it, a):
        if not 3 <= len(a) <= 4:
            err("qrdelete سه یا چهار ورودی می‌خواهد: "
                "[Q1, R1] = qrdelete(Q, R, j)")
        Q = numeric("qrdelete", a[0])
        R = numeric("qrdelete", a[1])
        m, q = Q.shape
        if R.shape[0] != q:
            err("qrdelete: شمار سطرهای R با ستون‌های Q یکی است")
        n = R.shape[1]
        orient = orientation("qrdelete", a, 3)
        if orient == "row":
            j = index("qrdelete", a[2], m)
            A = np.delete(Q @ R, j - 1, axis=0)
            Q1, R1 = np.linalg.qr(A, mode="complete") \
                if A.shape[0] >= A.shape[1] else \
                np.linalg.qr(A, mode="reduced")
            if q < m:  # economy input, economy output
                k = min(A.shape)
                Q1, R1 = Q1[:, :k], R1[:k, :]
            return multi_out(it, [real_if(Q1), real_if(R1)])
        j = index("qrdelete", a[2], n)
        R1 = np.delete(R, j - 1, axis=1).copy()
        Q1 = Q.copy()
        for k in range(j - 1, min(q, n - 1)):
            if k + 1 < q:
                R1, Q1 = givens_zero(R1, Q1, k, k)
        if q < m:  # economy: trim to the new economy size
            k = min(m, n - 1)
            Q1, R1 = Q1[:, :k], R1[:k, :]
        return multi_out(it, [real_if(Q1), real_if(R1)])

    def qrinsert(it, a):
        if not 4 <= len(a) <= 5:
            err("qrinsert چهار یا پنج ورودی می‌خواهد: "
                "[Q1, R1] = qrinsert(Q, R, j, x)")
        Q = numeric("qrinsert", a[0])
        R = numeric("qrinsert", a[1])
        m, q = Q.shape
        if R.shape[0] != q:
            err("qrinsert: شمار سطرهای R با ستون‌های Q یکی است")
        n = R.shape[1]
        orient = orientation("qrinsert", a, 4)
        x = numeric("qrinsert", a[3])
        if orient == "row":
            j = index("qrinsert", a[2], m + 1)
            if x.shape != (1, n):
                err("qrinsert: x سطر هم‌طول ستون‌های A است")
            A = np.insert(Q @ R, j - 1, x[0], axis=0)
            Q1, R1 = np.linalg.qr(A, mode="complete") \
                if A.shape[0] >= A.shape[1] else \
                np.linalg.qr(A, mode="reduced")
            if q < m:
                k = min(A.shape)
                Q1, R1 = Q1[:, :k], R1[:k, :]
            return multi_out(it, [real_if(Q1), real_if(R1)])
        j = index("qrinsert", a[2], n + 1)
        if x.shape != (m, 1):
            err("qrinsert: x ستون هم‌طول سطرهای A است")
        Q1, R1 = Q.copy(), R.copy()
        if q < m and q < n + 1:
            # economy input needs one more orthonormal column
            _, _, vh = np.linalg.svd(Q1.conj().T, full_matrices=True)
            extra = vh[q:q + 1].conj().T
            Q1 = np.hstack([Q1, extra])
            R1 = np.vstack([R1, np.zeros((1, n), dtype=complex)])
            q += 1
        w = Q1.conj().T @ x
        R1 = np.insert(R1, j - 1, w[:, 0], axis=1)
        for k in range(min(q, n + 1) - 1, j - 2, -1):
            if k + 1 < q and k >= j - 1:
                R1, Q1 = givens_zero(R1, Q1, k, j - 1)
        return multi_out(it, [real_if(Q1), real_if(R1)])

    return {
        "csf2rsf": (
            csf2rsf,
            "[U, T] = csf2rsf(Uc, Tc)\n"
            "تبدیل تجزیهٔ شور مختلط به شور حقیقی: جفت‌های "
            "مزدوج روی قطر Tc بلوک‌های حقیقی 2×2 می‌شوند، U "
            "حقیقی متعامد و T حقیقی شبه‌بالامثلثی است و "
            "U*T*U' همان Uc*Tc*Uc' است.\n"
            "مثال: [Uc, Tc] = schur([0 -1; 1 0], 'complex'); "
            "[U, T] = csf2rsf(Uc, Tc);",
            (2, 2), cat),
        "planerot": (
            planerot,
            "[G, y] = planerot(x)\n"
            "چرخش گیونز برای بردار دو عنصری x: G متعامد/یکانی "
            "است، y = G*x و y(2) صفر است.\n"
            "مثال: [G, y] = planerot([3; 4])",
            (1, 2), cat),
        "qrdelete": (
            qrdelete,
            "[Q1, R1] = qrdelete(Q, R, j)\n"
            "ستون j از A = Q*R حذف و تجزیهٔ QR به‌روز می‌شود؛ "
            "با 'row' سطر j حذف می‌شود. Q1*R1 همان A بی آن "
            "ستون یا سطر است و R1 بالامثلثی می‌ماند.\n"
            "مثال: [Q, R] = qr([1 2; 3 4]); "
            "[Q1, R1] = qrdelete(Q, R, 2);",
            (-1, 2), cat),
        "qrinsert": (
            qrinsert,
            "[Q1, R1] = qrinsert(Q, R, j, x)\n"
            "ستون x در جای j از A = Q*R درج و تجزیهٔ QR "
            "به‌روز می‌شود؛ با 'row' سطر x درج می‌شود. "
            "Q1*R1 همان A با ستون یا سطر تازه است و R1 "
            "بالامثلثی می‌ماند.\n"
            "مثال: [Q, R] = qr([1 2; 3 4]); "
            "[Q1, R1] = qrinsert(Q, R, 2, [1; 0]);",
            (-1, 2), cat),
    }
