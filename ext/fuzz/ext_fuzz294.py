"""Plan-2 step 294 (Lane 2): polynomial + special-function fuzz.

Witness: fuzz294_scratch.py, seeds 294294/2718/42, 6,234
elementwise cases against NumPy/SciPy as independent reference
adapted to the documented MathWorks contract (coefficients
highest-degree first, roots/residue columns, conv same/valid,
polyfit mu/S, polyval delta, bessel/airy scale factors,
legendre sch/norm factors, gammainc scaled forms).  278
mismatches before this module; the two missing documented
names fixed here are polyvalm and convmtx (270 elements).
Everything else is catalogued in fuzz294-fa.md (polyarea
rejecting a self-intersecting polygon, legendre empty shape)
because ext_fuzz* may not redefine a core builtin.

polyvalm(p, X) evaluates the polynomial with coefficients p
(highest degree first) at the square matrix X:
p(1)*X^n + ... + p(n)*X + p(n+1)*I.
convmtx(h, n) returns the (n+length(h)-1)-by-n convolution
matrix C with C*x = conv(h, x) as a column for length-n x.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    cat = "چندجمله‌ای"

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

    def vector(name, v):
        a = numeric(name, v)
        if a.size == 0 or min(a.shape) != 1:
            err(f"{name}: بردار ناتهی لازم است")
        return a.ravel()

    # ------------------------------------------------ polyvalm
    def polyvalm(it, a):
        if len(a) != 2:
            err("polyvalm دو ورودی می‌خواهد: Y = polyvalm(p, X)")
        p = vector("polyvalm", a[0])
        X = numeric("polyvalm", a[1])
        if X.shape[0] != X.shape[1]:
            err("polyvalm: X ماتریس مربعی است")
        n = X.shape[0]
        Y = np.zeros((n, n), dtype=complex)
        for c in p:  # Horner: Y = Y*X + c*I
            Y = Y @ X + c * np.eye(n)
        return real_if(Y)

    # ------------------------------------------------ convmtx
    def convmtx(it, a):
        if len(a) != 2:
            err("convmtx دو ورودی می‌خواهد: C = convmtx(h, n)")
        h = vector("convmtx", a[0])
        nv = numeric("convmtx", a[1])
        if nv.size != 1:
            err("convmtx: n عدد صحیح مثبت اسکالر است")
        x = nv.ravel()[0]
        if x.imag or x.real != int(x.real) or x.real < 1:
            err("convmtx: n عدد صحیح مثبت اسکالر است")
        n = int(x.real)
        C = np.zeros((n + len(h) - 1, n), dtype=complex)
        for j in range(n):
            C[j:j + len(h), j] = h
        return real_if(C)

    return {
        "polyvalm": (
            polyvalm,
            "Y = polyvalm(p, X)\n"
            "چندجمله‌ای با ضرایب p (از درجهٔ بالا) روی ماتریس "
            "مربعی X ارزیابی می‌شود: "
            "p(1)*X^n + ... + p(n)*X + p(n+1)*I.\n"
            "مثال: polyvalm([1 0 -1], [1 2; 3 4])",
            (2, 2), cat),
        "convmtx": (
            convmtx,
            "C = convmtx(h, n)\n"
            "ماتریس کانولوشن (n+length(h)-1)×n که برای هر بردار "
            "ستونی x با طول n، ‏C*x همان conv(h, x) ستونی است.\n"
            "مثال: convmtx([1 2], 3)",
            (2, 2), cat),
    }
