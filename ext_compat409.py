"""Plan-2 step 409 (Lane 1): sparse iterative-solver defects
D1-D10 of fuzz406-fa.md (419/43495 elements mismatched before;
fuzz406_sparse.py is the witness).  No mr.py hook: this module
loads after ext_fuzz406 (ext_compat* sort last in
mr._load_extensions) and overrides the solver/eigensolver
names, capturing the originals for the forms that were already
clean (real double pcg/gmres/bicgstab/minres/symmlq delegate
after strict validation, so their iteration counts and flags
are unchanged).

- D1 bicg/cgs/qmr/tfqmr are reimplemented with shadow-residual
  restart on breakdown (rho/denominator/delta exactly zero
  while the true residual is still above tol): the shadow
  residual is reset to the current residual and iteration
  continues instead of flag 4 with a wrong x.  SciPy's bicg/
  cgs/qmr break down on the same 2x2 witness (info -10/-10/
  -15, checked 2026-12-25); the restart is what makes the
  documented flag-0 contract reachable there.
- D2 the documented afun(x,flag) form with 'transp'/'notransp'
  is honoured for bicg/cgs/qmr/tfqmr (and preconditioner
  handles); one-argument handles keep working (anonymous
  handles are dispatched on their parameter count, named
  handles try the two-argument form first).
- D3 complex arithmetic in pcg/gmres/bicgstab (and the bicg
  family, lsqr, minres/symmlq) keeps the imaginary part:
  Hermitian inner products (vdot) and A' as conjugate
  transpose.
- D4 single input gives single x (and relres/resvec).
- D5 lsqr has the sixth documented output lsvec (scaled
  normal-equation error estimate per iteration, length
  iter+1) and at most seven inputs; the undocumented eighth
  damp argument is rejected.
- D6 eigs gains documented 'bothendsreal'/'bothendsimag'
  (k/2 from each end, one more from the high end if k odd)
  and 'smallestnz' (smallest nonzero magnitude; not in the
  current MathWorks sigma table, kept as a labelled
  extension because fuzz406 pins it and it breaks no MATLAB
  script); undocumented 'bothends' is rejected ('be', the
  R2017a spelling, stays).  k >= n is NOT an error: MathWorks
  documents k larger than size(A,2) clamping to size(A,2)
  (eigs page, read 2026-12-25), so the fuzz406 invalid-k
  cases are a rejected claim and stay as the documented
  remainder.
- D7 svds gains the documented afun form svds(Afun,[m n],...)
  (the m,n two-scalar spelling is also accepted as an
  extension), a numeric fourth argument (positional tol) is
  rejected, and k clamping follows MathWorks (k larger than
  min(size(A)) is replaced by the maximum meaningful k), so
  the fuzz406 invalid-k cases are likewise a rejected claim.
- D8 ilu gains [L,U,P] and the options struct (type
  'nofill'/'crout'/'ilutp', droptol, milu, udiag, thresh);
  L, U, P are sparse, one output is W = L+U-speye.  Column
  pivoting in ilutp fires only when the diagonal pivot is
  below thresh times the row maximum, so a well-scaled
  matrix keeps P = I.
- D9 invalid inputs are rejected: tol NaN/nonpositive,
  maxit zero/fractional, restart zero/fractional, dense A in
  ichol/ilu (both documented for sparse A; ichol now also
  returns sparse L).
- D10 numgrid regions 'L','C','B','H','A','N','D' join 'S',
  with the mask formulas of the MathWorks numgrid (Burkardt's
  MIT port of the MathWorks original, read 2026-12-25;
  numbering column-major as MATLAB logical indexing, verified
  against the MathWorks finite-difference example
  numgrid('L',10)); 'N' numbers the square interior in nested
  dissection order via dissect(delsq(numgrid('S',n))).

Honest remainders: eigs/svds k-clamp cases above (12 fuzz
elements); complex minres/symmlq use Arnoldi residual
minimisation over the same Krylov space rather than the
Paige-Saunders LQ iterate; ilu 'crout'/'ilutp' dropping is
row-wise threshold dropping, not MathWorks' exact Crout
column algorithm, and milu compensation is the standard
dropped-fill-to-diagonal form.
"""


def register(H):
    import math

    np = H["np"]
    EvalError = H["EvalError"]
    SparseArray = H["SparseArray"]
    StructArray = H["StructArray"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    multi_out = H["multi_out"]

    import mr as _mr
    ORIG = dict(_mr.BUILTINS)
    HELP = dict(_mr.BUILTIN_HELP)
    ARITY = dict(_mr.BUILTIN_ARITY)
    CATEGORY = {}
    for title, names in _mr._HELP_CATEGORIES:
        for name in names:
            CATEGORY[name] = title
    cat = "جبر خطی"

    def entry(name, fn, note, arity=None, replace=False):
        help_text = HELP.get(name)
        if replace or not help_text:
            help_text = note
        else:
            help_text = help_text + "\n" + note
        return (fn, help_text,
                arity if arity is not None
                else ARITY.get(name, (0, 1)),
                CATEGORY.get(name, cat))

    def err(msg):
        raise EvalError(msg)

    # -------------------------------------------------- helpers
    def is_empty(v):
        return type(v) is np.ndarray and v.size == 0

    def is_handle(v):
        return isinstance(v, _mr.FunctionHandle)

    def dtype_flags(values):
        single = False
        cx = False
        for v in values:
            dt = None
            if type(v) is np.ndarray:
                dt = v.dtype
            elif isinstance(v, SparseArray):
                dt = v.dtype
            if dt is not None:
                if dt in (np.float32, np.complex64):
                    single = True
                if np.issubdtype(dt, np.complexfloating):
                    cx = True
        return single, cx

    def handle_two_arg(h):
        """True/False when an anonymous handle's parameter count
        decides; None for named/nested (probe at call time)."""
        params = getattr(h, "params", None)
        if params is None:
            return None
        return len(params) >= 2 or "varargin" in params

    def call_op(it, name, h, x, transp, n_out_expected):
        """Call an operator/preconditioner handle for A*x
        (transp False) or A'*x (transp True), honouring both
        the one-argument and afun(x,flag) documented forms."""
        col = np.asarray(x).reshape(-1, 1)
        mode = "transp" if transp else "notransp"
        two = handle_two_arg(h)
        if two is True:
            out = it.call_handle(h, [col, mode], 1)
        elif two is False:
            if transp:
                try:
                    out = it.call_handle(h, [col, mode], 1)
                except EvalError as exc:
                    err(f"{name}: دستگیرهٔ A باید با ورودی دوم "
                        f"'transp' هم کار کند ({exc})")
            else:
                out = it.call_handle(h, [col], 1)
        else:
            # named/nested: one-argument call first (the
            # afun(v) / nargin<2 convention), falling back to
            # the documented afun(v,'notransp') form when the
            # function needs the flag argument.
            if transp:
                out = it.call_handle(h, [col, mode], 1)
            else:
                try:
                    out = it.call_handle(h, [col], 1)
                except EvalError:
                    out = it.call_handle(h, [col, mode], 1)
        y = as_array(out)
        if isinstance(y, str) or y.ndim > 2 \
                or y.size != n_out_expected:
            err(f"{name}: دستگیره باید بردار "
                f"{n_out_expected}تایی برگرداند")
        return np.asarray(y).ravel()

    def dense_matrix(name, v, square=False):
        a = as_array(v)
        if isinstance(a, str) or a.ndim != 2:
            err(f"{name}: ماتریس عددی دوبعدی می‌خواهد")
        if square and a.shape[0] != a.shape[1]:
            err(f"{name}: ماتریس باید مربعی باشد "
                f"(این یکی {a.shape[0]}x{a.shape[1]} است)")
        return a

    def check_scalar(name, label, v, integer=False):
        """Validate a tol/maxit/restart scalar; returns float."""
        a = as_array(v)
        if isinstance(a, str) or a.size != 1:
            err(f"{name}: {label} اسکالر است")
        val = a.ravel()[0]
        if np.iscomplexobj(a) and val.imag != 0:
            err(f"{name}: {label} حقیقی است")
        val = float(np.real(val))
        if not math.isfinite(val) or val <= 0:
            err(f"{name}: {label} مثبت و متناهی باشد")
        if integer and val != int(val):
            err(f"{name}: {label} عدد صحیح مثبت باشد")
        return val

    def validate_tol_maxit(name, a, gmres=False):
        """D9: strict tol/maxit/restart before any delegation."""
        rest = list(a[2:])
        if gmres and rest and not is_empty(rest[0]) \
                and type(rest[0]) is np.ndarray:
            check_scalar(name, "restart", rest[0], integer=True)
            rest = rest[1:]
        elif gmres and rest:
            rest = rest[1:]
        if rest and not is_empty(rest[0]) \
                and type(rest[0]) is np.ndarray:
            check_scalar(name, "tol", rest[0])
            rest = rest[1:]
        elif rest:
            rest = rest[1:]
        if rest and not is_empty(rest[0]) \
                and type(rest[0]) is np.ndarray:
            check_scalar(name, "maxit", rest[0], integer=True)

    def parse_solver(it, name, a, gmres=False):
        """Shared argument reading for the square solvers.
        Returns a dict with operator/preconditioner applies
        (complex-aware), b, tol, maxit, restart, x0, flags."""
        if len(a) < 2 or len(a) > (8 if gmres else 7):
            form = ("gmres(A, b, restart, tol, maxit, M, M2, x0)"
                    if gmres else
                    f"{name}(A, b, tol, maxit, M, M2, x0)")
            err(f"{name} دست‌کم دو ورودی می‌خواهد: {form}")
        b_arr = as_array(a[1])
        if isinstance(b_arr, str) or b_arr.ndim != 2 \
                or b_arr.shape[1] != 1 or b_arr.shape[0] == 0:
            err(f"{name}: b بردار ستونی باشد")
        n = b_arr.shape[0]
        rest = list(a[2:])
        restart = None
        if gmres:
            restart = min(n, 10)
            if rest and (is_empty(rest[0])
                         or type(rest[0]) is np.ndarray):
                if not is_empty(rest[0]):
                    restart = int(check_scalar(
                        name, "restart", rest[0], integer=True))
                rest.pop(0)
        tol = 1e-6
        if rest and (is_empty(rest[0])
                     or type(rest[0]) is np.ndarray):
            if not is_empty(rest[0]):
                tol = check_scalar(name, "tol", rest[0])
            rest.pop(0)
        maxit = None
        if rest and (is_empty(rest[0])
                     or type(rest[0]) is np.ndarray):
            if not is_empty(rest[0]):
                maxit = int(check_scalar(
                    name, "maxit", rest[0], integer=True))
            rest.pop(0)
        if maxit is None:
            maxit = min(int(math.ceil(n / restart)), 10) \
                if gmres else min(n, 20)
        m1 = rest.pop(0) if rest else None
        m2 = rest.pop(0) if rest else None
        x0 = None
        if rest:
            x0 = rest.pop(0)
        single, cx = dtype_flags([a[0], a[1], m1, m2, x0])
        dtype = complex if cx else float
        b = np.asarray(b_arr, dtype=dtype).ravel()
        if x0 is None or is_empty(x0):
            x = np.zeros(n, dtype=dtype)
        else:
            x0_arr = as_array(x0)
            if isinstance(x0_arr, str) or x0_arr.size != n:
                err(f"{name}: x0 هم‌اندازهٔ b باشد")
            x = np.asarray(x0_arr, dtype=dtype).ravel().copy()

        bilinear = False
        if is_handle(a[0]):
            h = a[0]
            apply = lambda v, h=h: call_op(
                it, name, h, v, False, n)
            apply_t = lambda v, h=h: call_op(
                it, name, h, v, True, n)
        else:
            mat = dense_matrix(name, a[0], square=True)
            if mat.shape[0] != n:
                err(f"{name}: اندازهٔ A با b نمی‌خواند "
                    f"(A {mat.shape[0]}x{mat.shape[1]} و b "
                    f"{n} سطر دارد)")
            mat = np.asarray(mat, dtype=dtype)
            bilinear = bool(np.iscomplexobj(mat)
                            and np.allclose(mat, mat.T)
                            and not np.allclose(
                                mat, mat.conj().T))
            apply = lambda v, m=mat: m @ v
            apply_t = lambda v, m=mat: m.conj().T @ v

        parts, parts_t, singular = [], [], False
        for m in (m1, m2):
            if m is None or is_empty(m):
                continue
            if is_handle(m):
                parts.append(lambda v, h=m: call_op(
                    it, name, h, v, False, n))
                parts_t.append(lambda v, h=m: call_op(
                    it, name, h, v, True, n))
            else:
                pm = dense_matrix(name, m, square=True)
                if pm.shape[0] != n:
                    err(f"{name}: اندازهٔ پیش‌شرط‌ساز با b "
                        "نمی‌خواند")
                pm = np.asarray(pm, dtype=dtype)
                if np.linalg.matrix_rank(pm) < n:
                    singular = True
                    break
                parts.append(lambda v, mm=pm:
                             np.linalg.solve(mm, v))
                parts_t.append(lambda v, mm=pm:
                               np.linalg.solve(mm.conj().T, v))

        def precond(v):
            z = v
            for part in parts:
                z = part(z)
            return z

        def precond_t(v):
            z = v
            for part in reversed(parts_t):
                z = part(z)
            return z

        return {"apply": apply, "apply_t": apply_t, "b": b,
                "tol": tol, "maxit": maxit, "restart": restart,
                "precond": precond, "precond_t": precond_t,
                "singular": singular, "x": x, "n": n,
                "single": single, "cx": cx,
                "bilinear": bilinear}

    def result(it, st, x, flag, relres, iters, resvec,
               extra=None):
        x = maybe_real(np.asarray(x)).reshape(-1, 1)
        rv = np.asarray(resvec, dtype=float).reshape(-1, 1)
        rr = np.array([[float(relres)]])
        if st["single"]:
            x = x.astype(np.complex64 if np.iscomplexobj(x)
                         else np.float32)
            rv = rv.astype(np.float32)
            rr = rr.astype(np.float32)
        it_arr = np.array([iters], dtype=float).reshape(1, -1) \
            if isinstance(iters, (list, tuple)) \
            else np.array([[float(iters)]])
        outs = [x, np.array([[float(flag)]]), rr, it_arr, rv]
        if extra is not None:
            outs.append(extra)
        return multi_out(it, outs)

    def needs_own_path(a):
        """Complex/single/two-argument-handle inputs cannot go
        to the original real-double implementations."""
        single, cx = dtype_flags(a)
        if single or cx:
            return True
        for v in a:
            if is_handle(v) and handle_two_arg(v) is True:
                return True
        return False

    # ------------------------------------------------------ pcg
    def pcg_own(it, a):
        st = parse_solver(it, "pcg", a)
        apply, precond = st["apply"], st["precond"]
        b, x, tol = st["b"], st["x"], st["tol"]
        nb = np.linalg.norm(b)
        denom = nb if nb else 1.0
        r = b - apply(x)
        resvec = [float(np.linalg.norm(r))]
        relres = resvec[0] / denom
        if st["singular"]:
            return result(it, st, x, 2, relres, 0, resvec)
        if relres <= tol:
            return result(it, st, x, 0, relres, 0, resvec)
        inner = (lambda u, v: u @ v) if st["bilinear"] \
            else np.vdot
        z = precond(r)
        p = z.copy()
        rz = inner(r, z)
        flag, iters = 1, st["maxit"]
        for k in range(1, st["maxit"] + 1):
            ap = apply(p)
            pap = inner(p, ap)
            if not np.isfinite(pap) or pap == 0 or (
                    not st["bilinear"] and pap.real <= 0):
                flag, iters = 4, k - 1
                break
            alpha = rz / pap
            x = x + alpha * p
            r = r - alpha * ap
            resvec.append(float(np.linalg.norm(r)))
            relres = resvec[-1] / denom
            iters = k
            if relres <= tol:
                flag = 0
                break
            z = precond(r)
            rz_new = inner(r, z)
            if rz == 0:
                flag = 4
                break
            p = z + (rz_new / rz) * p
            rz = rz_new
        return result(it, st, x, flag, relres, iters, resvec)

    def pcg(it, a):
        validate_tol_maxit("pcg", a)
        if needs_own_path(a):
            return pcg_own(it, a)
        return ORIG["pcg"](it, a)

    # ------------------------------------------------ bicgstab
    def bicgstab_own(it, a):
        st = parse_solver(it, "bicgstab", a)
        apply, precond = st["apply"], st["precond"]
        b, x, tol = st["b"], st["x"], st["tol"]
        nb = np.linalg.norm(b)
        denom = nb if nb else 1.0
        r = b - apply(x)
        resvec = [float(np.linalg.norm(r))]
        relres = resvec[0] / denom
        if st["singular"]:
            return result(it, st, x, 2, relres, 0, resvec)
        if relres <= tol:
            return result(it, st, x, 0, relres, 0, resvec)
        rhat = r.copy()
        rho = alpha = omega = 1.0 + 0.0j
        v = np.zeros_like(r)
        p = np.zeros_like(r)
        flag, iters = 1, st["maxit"]
        for k in range(1, st["maxit"] + 1):
            rho_new = np.vdot(rhat, r)
            if rho_new == 0 or omega == 0 \
                    or not np.isfinite(rho_new):
                flag, iters = 4, k - 1
                break
            beta = (rho_new / rho) * (alpha / omega)
            p = r + beta * (p - omega * v)
            phat = precond(p)
            v = apply(phat)
            denom_v = np.vdot(rhat, v)
            if denom_v == 0 or not np.isfinite(denom_v):
                flag, iters = 4, k - 1
                break
            alpha = rho_new / denom_v
            s = r - alpha * v
            if np.linalg.norm(s) / denom <= tol:
                x = x + alpha * phat
                r = s
                resvec.append(float(np.linalg.norm(r)))
                relres = resvec[-1] / denom
                flag, iters = 0, k
                break
            shat = precond(s)
            t = apply(shat)
            tt = np.vdot(t, t)
            if tt == 0 or not np.isfinite(tt):
                flag, iters = 4, k - 1
                break
            omega = np.vdot(t, s) / tt
            x = x + alpha * phat + omega * shat
            r = s - omega * t
            resvec.append(float(np.linalg.norm(r)))
            relres = resvec[-1] / denom
            rho = rho_new
            iters = k
            if relres <= tol:
                flag = 0
                break
            if len(resvec) > 2 and resvec[-1] == resvec[-2]:
                flag = 3
                break
        return result(it, st, x, flag, relres, iters, resvec)

    def bicgstab(it, a):
        validate_tol_maxit("bicgstab", a)
        if needs_own_path(a):
            return bicgstab_own(it, a)
        return ORIG["bicgstab"](it, a)

    # ---------------------------------------------------- gmres
    def gmres_own(it, a):
        st = parse_solver(it, "gmres", a, gmres=True)
        apply, precond = st["apply"], st["precond"]
        b, x, tol = st["b"], st["x"], st["tol"]
        n, restart = st["n"], st["restart"]
        nb = np.linalg.norm(b)
        denom = nb if nb else 1.0
        r = b - apply(x)
        resvec = [float(np.linalg.norm(r))]
        relres = resvec[0] / denom
        if st["singular"]:
            return result(it, st, x, 2, relres, [0, 0], resvec)
        if relres <= tol:
            return result(it, st, x, 0, relres, [0, 0], resvec)
        dtype = complex if st["cx"] else float
        flag = 1
        outer_done = inner_done = 0
        for outer in range(1, st["maxit"] + 1):
            outer_done = outer
            beta = np.linalg.norm(r)
            if beta == 0:
                flag = 0
                break
            m = min(restart, n)
            V = np.zeros((n, m + 1), dtype=dtype)
            Hm = np.zeros((m + 1, m), dtype=dtype)
            V[:, 0] = r / beta
            converged = False
            for j in range(m):
                inner_done = j + 1
                w = apply(precond(V[:, j])).astype(dtype)
                for _ in range(2):  # Arnoldi + reorthogonalise
                    for i in range(j + 1):
                        hij = np.vdot(V[:, i], w)
                        Hm[i, j] += hij
                        w = w - hij * V[:, i]
                Hm[j + 1, j] = np.linalg.norm(w)
                if Hm[j + 1, j] > 0:
                    V[:, j + 1] = w / Hm[j + 1, j]
                e1 = np.zeros(j + 2, dtype=dtype)
                e1[0] = beta
                y, *_ = np.linalg.lstsq(
                    Hm[:j + 2, :j + 1], e1, rcond=None)
                resid = float(np.linalg.norm(
                    e1 - Hm[:j + 2, :j + 1] @ y))
                resvec.append(resid)
                relres = resid / denom
                if relres <= tol or Hm[j + 1, j] == 0:
                    x = x + precond(V[:, :j + 1] @ y)
                    converged = relres <= tol
                    break
            else:
                e1 = np.zeros(m + 1, dtype=dtype)
                e1[0] = beta
                y, *_ = np.linalg.lstsq(Hm, e1, rcond=None)
                x = x + precond(V[:, :m] @ y)
            r = b - apply(x)
            relres = float(np.linalg.norm(r)) / denom
            if converged or relres <= tol:
                flag = 0
                break
        return result(it, st, x, flag, relres,
                      [outer_done, inner_done], resvec)

    def gmres(it, a):
        validate_tol_maxit("gmres", a, gmres=True)
        if needs_own_path(a):
            return gmres_own(it, a)
        return ORIG["gmres"](it, a)

    # --------------------------------------- bicg family (D1/D2)
    def family_start(it, name, a):
        st = parse_solver(it, name, a)
        b, x = st["b"], st["x"]
        nb = np.linalg.norm(b)
        st["denom"] = nb if nb else 1.0
        st["r"] = b - st["apply"](x)
        st["resvec"] = [float(np.linalg.norm(st["r"]))]
        st["best_x"] = x.copy()
        st["best_res"] = st["resvec"][0]
        st["best_iter"] = 0
        return st

    def family_track(st, k):
        res = float(np.linalg.norm(
            st["b"] - st["apply"](st["x"])))
        st["resvec"].append(res)
        if res < st["best_res"]:
            st["best_x"] = st["x"].copy()
            st["best_res"] = res
            st["best_iter"] = k
        return res / st["denom"]

    def family_finish(it, st, flag, iters):
        if flag == 0:
            return result(it, st, st["x"], 0,
                          st["resvec"][-1] / st["denom"], iters,
                          st["resvec"])
        return result(it, st, st["best_x"], flag,
                      st["best_res"] / st["denom"],
                      st["best_iter"], st["resvec"])

    def family_early(it, st):
        relres = st["resvec"][0] / st["denom"]
        if st["singular"]:
            return result(it, st, st["x"], 2, relres, 0,
                          st["resvec"])
        if relres <= st["tol"]:
            return result(it, st, st["x"], 0, relres, 0,
                          st["resvec"])
        return None

    def bicg(it, a):
        st = family_start(it, "bicg", a)
        early = family_early(it, st)
        if early is not None:
            return early
        apply, apply_t = st["apply"], st["apply_t"]
        precond, precond_t = st["precond"], st["precond_t"]
        x, r = st["x"], st["r"]

        def shadow(r):
            return r.copy(), r.copy(), r.copy(), np.vdot(r, r)

        rhat, p, phat, rho = shadow(r)
        restarted = False
        restart_best = None
        flag, iters = 1, st["maxit"]
        for k in range(1, st["maxit"] + 1):
            mp = precond(p)
            q = apply(mp)
            denom_v = np.vdot(phat, q)
            if denom_v == 0 or not np.isfinite(denom_v) \
                    or rho == 0:
                if restarted:
                    flag, iters = 4, k - 1
                    break
                rhat, p, phat, rho = shadow(r)
                restarted = True
                mp = precond(p)
                q = apply(mp)
                denom_v = np.vdot(phat, q)
                if denom_v == 0 or not np.isfinite(denom_v):
                    flag, iters = 4, k - 1
                    break
            alpha = rho / denom_v
            x_new = x + alpha * mp
            r = r - alpha * q
            stagnant = np.array_equal(x_new, x)
            x = st["x"] = x_new
            restarted = False
            if family_track(st, k) <= st["tol"]:
                flag, iters = 0, k
                break
            if stagnant:
                if restart_best is not None and \
                        st["best_res"] >= restart_best:
                    flag, iters = 3, k
                    break
                restart_best = st["best_res"]
                r = st["b"] - apply(x)
                rhat, p, phat, rho = shadow(r)
                restarted = True
                continue
            rhat = rhat - np.conj(alpha) * precond_t(apply_t(phat))
            rho_new = np.vdot(rhat, r)
            if rho_new == 0 or not np.isfinite(rho_new):
                # D1: shadow breakdown, not solver breakdown
                rhat, p, phat, rho = shadow(r)
                restarted = True
                continue
            beta = rho_new / rho
            p = r + beta * p
            phat = rhat + beta * phat
            rho = rho_new
        return family_finish(it, st, flag, iters)

    def cgs(it, a):
        st = family_start(it, "cgs", a)
        early = family_early(it, st)
        if early is not None:
            return early
        apply, precond = st["apply"], st["precond"]
        x, r = st["x"], st["r"]

        def shadow(r):
            return r.copy(), r.copy(), r.copy(), np.vdot(r, r)

        rhat, u, p, rho = shadow(r)
        restarted = False
        restart_best = None
        flag, iters = 1, st["maxit"]
        for k in range(1, st["maxit"] + 1):
            v = apply(precond(p))
            denom_v = np.vdot(rhat, v)
            if denom_v == 0 or not np.isfinite(denom_v) \
                    or rho == 0:
                if restarted:
                    flag, iters = 4, k - 1
                    break
                rhat, u, p, rho = shadow(r)
                restarted = True
                v = apply(precond(p))
                denom_v = np.vdot(rhat, v)
                if denom_v == 0 or not np.isfinite(denom_v):
                    flag, iters = 4, k - 1
                    break
            alpha = rho / denom_v
            q = u - alpha * v
            w = precond(u + q)
            x_new = x + alpha * w
            r = r - alpha * apply(w)
            stagnant = np.array_equal(x_new, x)
            x = st["x"] = x_new
            restarted = False
            if family_track(st, k) <= st["tol"]:
                flag, iters = 0, k
                break
            if stagnant:
                if restart_best is not None and \
                        st["best_res"] >= restart_best:
                    flag, iters = 3, k
                    break
                restart_best = st["best_res"]
                r = st["b"] - apply(x)
                rhat, u, p, rho = shadow(r)
                restarted = True
                continue
            rho_new = np.vdot(rhat, r)
            if rho_new == 0 or not np.isfinite(rho_new):
                r = st["b"] - apply(x)
                rhat, u, p, rho = shadow(r)
                restarted = True
                continue
            beta = rho_new / rho
            u = r + beta * q
            p = u + beta * (q + beta * p)
            rho = rho_new
        return family_finish(it, st, flag, iters)

    def tfqmr(it, a):
        st = family_start(it, "tfqmr", a)
        early = family_early(it, st)
        if early is not None:
            return early
        apply, precond = st["apply"], st["precond"]
        x, r = st["x"], st["r"]

        def shadow(r):
            return (r.copy(), r.copy(), r.copy(), r.copy(),
                    np.zeros_like(r), float(np.linalg.norm(r)),
                    0.0, 0.0 + 0.0j, np.vdot(r, r))

        (rhat, u, p, w, d, tau, theta, eta, rho) = shadow(r)
        restarted = False
        restart_best = None
        flag, iters = 1, st["maxit"]
        for k in range(1, st["maxit"] + 1):
            v = apply(precond(p))
            sigma = np.vdot(rhat, v)
            if sigma == 0 or not np.isfinite(sigma) or rho == 0:
                if restarted:
                    flag, iters = 4, k - 1
                    break
                r = st["b"] - apply(x)
                (rhat, u, p, w, d, tau, theta, eta,
                 rho) = shadow(r)
                restarted = True
                v = apply(precond(p))
                sigma = np.vdot(rhat, v)
                if sigma == 0 or not np.isfinite(sigma):
                    flag, iters = 4, k - 1
                    break
            alpha = rho / sigma
            q = u - alpha * v
            x_old = x
            for yv in (u, q):  # half steps m = 2k-1, 2k
                w = w - alpha * apply(precond(yv))
                d = yv + (theta * theta * eta / alpha) * d
                theta = float(np.linalg.norm(w)) / tau \
                    if tau else 0.0
                c = 1.0 / math.sqrt(1.0 + theta * theta)
                tau = tau * theta * c
                eta = c * c * alpha
                x = x + eta * precond(d)
            r = w
            stagnant = np.array_equal(x, x_old)
            st["x"] = x
            restarted = False
            if family_track(st, k) <= st["tol"]:
                flag, iters = 0, k
                break
            if stagnant:
                if restart_best is not None and \
                        st["best_res"] >= restart_best:
                    flag, iters = 3, k
                    break
                restart_best = st["best_res"]
                r = st["b"] - apply(x)
                (rhat, u, p, w, d, tau, theta, eta,
                 rho) = shadow(r)
                restarted = True
                continue
            rho_new = np.vdot(rhat, r)
            if rho_new == 0 or not np.isfinite(rho_new):
                r = st["b"] - apply(x)
                (rhat, u, p, w, d, tau, theta, eta,
                 rho) = shadow(r)
                restarted = True
                continue
            beta = rho_new / rho
            u = r + beta * q
            p = u + beta * (q + beta * p)
            rho = rho_new
        return family_finish(it, st, flag, iters)

    def qmr(it, a):
        st = family_start(it, "qmr", a)
        early = family_early(it, st)
        if early is not None:
            return early
        apply, apply_t = st["apply"], st["apply_t"]
        precond, precond_t = st["precond"], st["precond_t"]

        def b_op(v):
            return apply(precond(v))

        def bt_op(w):
            return precond_t(apply_t(w))

        flag, iters = 1, st["maxit"]
        k = 0
        x_seg = st["x"].copy()
        seg_res = st["resvec"][0]
        while k < st["maxit"]:
            r0 = st["b"] - apply(x_seg)
            beta1 = float(np.linalg.norm(r0))
            if beta1 == 0:
                flag, iters = 0, k
                st["x"] = x_seg
                break
            v = r0 / beta1
            w = r0 / beta1  # w'v = 1
            basis_v, basis_w = [v], [w]
            alphas, betas, gammas = [], [], []
            broke = False
            seg_steps = 0
            while k < st["maxit"] and seg_steps < st["n"]:
                seg_steps += 1
                k += 1
                bv = b_op(v)
                alpha = np.vdot(w, bv)
                if not np.isfinite(alpha):
                    broke = True
                    break
                z = bv - alpha * v
                zhat = bt_op(w) - np.conj(alpha) * w
                if len(alphas) >= 1:
                    z = z - betas[-1] * basis_v[-2]
                    zhat = zhat - np.conj(gammas[-1]) * basis_w[-2]
                vmat = np.column_stack(basis_v)
                wmat = np.column_stack(basis_w)
                for _ in range(2):  # full re-biorthogonalisation
                    z = z - vmat @ (wmat.conj().T @ z)
                    zhat = zhat - wmat @ (vmat.conj().T @ zhat)
                alphas.append(alpha)
                delta = np.vdot(zhat, z)
                step = len(alphas)
                if delta == 0 or not np.isfinite(delta):
                    if np.linalg.norm(z) > 0:
                        # serious breakdown: take the
                        # quasi-minimal iterate, then restart
                        # the Lanczos process from it (D1)
                        tbar = _qmr_tbar(alphas, betas, gammas,
                                         step, 0.0)
                        _qmr_iterate(st, x_seg, basis_v, tbar,
                                     beta1, k, family_track)
                        if st["resvec"][-1] / st["denom"] \
                                <= st["tol"]:
                            flag, iters = 0, k
                        else:
                            broke = True
                        break
                    gamma_next = 0.0
                    beta_next = 0.0
                else:
                    gamma_next = math.sqrt(abs(delta))
                    beta_next = delta / gamma_next
                tbar = _qmr_tbar(alphas, betas, gammas, step,
                                 gamma_next)
                _qmr_iterate(st, x_seg, basis_v, tbar, beta1, k,
                             family_track)
                if st["resvec"][-1] / st["denom"] <= st["tol"]:
                    flag, iters = 0, k
                    break
                if gamma_next == 0:
                    flag, iters = 4, k
                    break
                betas.append(beta_next)
                gammas.append(gamma_next)
                v = z / gamma_next
                w = zhat / np.conj(beta_next)
                basis_v.append(v)
                basis_w.append(w)
            if flag == 0:
                break
            if not broke and k >= st["maxit"]:
                break
            if not broke:
                # segment reached the Krylov dimension n
                # without converging: restart from best x
                x_seg = st["best_x"].copy()
                st["x"] = x_seg.copy()
                seg_res = st["best_res"]
                if seg_res / st["denom"] <= st["tol"]:
                    flag, iters = 0, k
                    break
                continue
            # restart segment from the best iterate so far;
            # no progress since segment start means flag 4
            if st["best_res"] >= seg_res and k >= 1 \
                    and st["best_iter"] < k:
                # still restart once from current x if it moved
                if np.array_equal(st["x"], x_seg):
                    flag, iters = 4, k
                    break
            x_seg = st["x"].copy()
            seg_res = float(np.linalg.norm(
                st["b"] - apply(x_seg)))
            if seg_res / st["denom"] <= st["tol"]:
                flag, iters = 0, k
                break
        return family_finish(it, st, flag, iters)

    def _qmr_tbar(alphas, betas, gammas, k, gamma_next):
        tbar = np.zeros((k + 1, k), dtype=complex)
        for i in range(k):
            tbar[i, i] = alphas[i]
            if i + 1 < k:
                tbar[i, i + 1] = betas[i]
                tbar[i + 1, i] = gammas[i]
        tbar[k, k - 1] = gamma_next
        return tbar

    def _qmr_iterate(st, x_seg, basis_v, tbar, beta1, k, track):
        rhs = np.zeros(tbar.shape[0], dtype=complex)
        rhs[0] = beta1
        y = np.linalg.lstsq(tbar, rhs, rcond=None)[0]
        st["x"] = x_seg + st["precond"](
            np.column_stack(basis_v) @ y)
        track(st, k)

    # ------------------------------------------ minres / symmlq
    def lanczos_own(it, name, a):
        """Complex/single path: Arnoldi residual minimisation
        over the Krylov space (see module docstring)."""
        st = parse_solver(it, name, a)
        apply, precond = st["apply"], st["precond"]
        b, x0, tol = st["b"], st["x"], st["tol"]
        n = st["n"]
        nb = np.linalg.norm(b)
        denom = nb if nb else 1.0
        r0 = b - apply(x0)
        resvec = [float(np.linalg.norm(r0))]
        resveccg = [float(np.linalg.norm(apply(r0)))]
        relres = resvec[0] / denom

        def out(x, flag, rel, iters):
            return result(
                it, st, x, flag, rel, iters, resvec,
                extra=np.asarray(resveccg, dtype=float)
                .reshape(-1, 1))

        if st["singular"]:
            return out(x0, 2, relres, 0)
        if relres <= tol or resveccg[0] == 0:
            return out(x0, 0, relres, 0)
        dtype = complex if st["cx"] else float
        beta = resvec[0]
        V = np.zeros((n, st["maxit"] + 1), dtype=dtype)
        Hm = np.zeros((st["maxit"] + 1, st["maxit"]),
                      dtype=dtype)
        V[:, 0] = r0 / beta
        x = x0
        flag, iters = 1, st["maxit"]
        for k in range(1, st["maxit"] + 1):
            w = apply(precond(V[:, k - 1])).astype(dtype)
            for _ in range(2):
                for i in range(k):
                    hij = np.vdot(V[:, i], w)
                    Hm[i, k - 1] += hij
                    w = w - hij * V[:, i]
            Hm[k, k - 1] = np.linalg.norm(w)
            if Hm[k, k - 1] > 0 and k <= st["maxit"]:
                V[:, k] = w / Hm[k, k - 1]
            e1 = np.zeros(k + 1, dtype=dtype)
            e1[0] = beta
            y, *_ = np.linalg.lstsq(Hm[:k + 1, :k], e1,
                                    rcond=None)
            x = x0 + precond(V[:, :k] @ y)
            r = b - apply(x)
            res = float(np.linalg.norm(r))
            resvec.append(res)
            resveccg.append(float(np.linalg.norm(apply(r))))
            relres = res / denom
            iters = k
            if relres <= tol or resveccg[-1] == 0:
                flag = 0
                break
            if Hm[k, k - 1] == 0:
                flag = 4
                break
        return out(x, flag, relres, iters)

    def minres(it, a):
        validate_tol_maxit("minres", a)
        if needs_own_path(a):
            return lanczos_own(it, "minres", a)
        return ORIG["minres"](it, a)

    def symmlq(it, a):
        validate_tol_maxit("symmlq", a)
        if needs_own_path(a):
            return lanczos_own(it, "symmlq", a)
        return ORIG["symmlq"](it, a)

    # ----------------------------------------------------- lsqr
    def lsqr(it, a):
        if len(a) < 2:
            err("lsqr دست‌کم دو ورودی می‌خواهد: "
                "[x, flag, relres, iter, resvec, lsvec] = "
                "lsqr(A, b, tol, maxit, M1, M2, x0)")
        if len(a) > 7:
            err("lsqr حداکثر هفت ورودی می‌گیرد: "
                "lsqr(A, b, tol, maxit, M1, M2, x0)؛ "
                "آرگومان damp مستند نیست")
        b_arr = dense_matrix("lsqr", a[1])
        if b_arr.shape[1] != 1 or b_arr.shape[0] == 0:
            err("lsqr: b بردار ستونی است")
        m = b_arr.shape[0]
        single, cx = dtype_flags(a)
        dtype = complex if cx else float
        b = np.asarray(b_arr, dtype=dtype).ravel()

        bilinear = False
        if is_handle(a[0]):
            h = a[0]
            # A' * b has length n: probe to learn n
            col = b.reshape(-1, 1)
            two = handle_two_arg(h)
            if two is False:
                err("lsqr: دستگیرهٔ A باید afun(x,'transp') و "
                    "afun(x,'notransp') را بپذیرد")
            out = it.call_handle(h, [col, "transp"], 1)
            parr = as_array(out)
            if isinstance(parr, str) or parr.ndim > 2 \
                    or parr.size == 0:
                err("lsqr: دستگیرهٔ A بردار ناتهی برگرداند")
            n = parr.size
            Aop = lambda v: call_op(it, "lsqr", h, v, False, m)
            ATop = lambda v: call_op(it, "lsqr", h, v, True, n)
            Amat = None
        else:
            Amat = dense_matrix("lsqr", a[0])
            if Amat.shape[0] != m:
                err("lsqr: شمار سطرهای A و b باید برابر باشد")
            if not np.all(np.isfinite(Amat)):
                err("lsqr: A نباید NaN یا Inf داشته باشد")
            n = Amat.shape[1]
            Amat = np.asarray(Amat, dtype=dtype)
            Aop = lambda v: Amat @ v
            ATop = lambda v: Amat.conj().T @ v
        if not np.all(np.isfinite(b)):
            err("lsqr: b نباید NaN یا Inf داشته باشد")

        tol = 1e-6
        if len(a) > 2 and not is_empty(a[2]):
            tol = check_scalar("lsqr", "tol", a[2])
        maxit = min(m, n) if Amat is not None else 100
        if len(a) > 3 and not is_empty(a[3]):
            maxit = int(check_scalar("lsqr", "maxit", a[3],
                                     integer=True))
        prec_mat = None
        singular = False
        if len(a) > 5 and not (is_empty(a[4])
                               and is_empty(a[5])):
            mats = []
            for mv in (a[4], a[5]):
                if is_empty(mv):
                    mats.append(np.eye(n, dtype=dtype))
                elif is_handle(mv):
                    err("lsqr: پیش‌شرط‌ساز ماتریس است")
                else:
                    mm = dense_matrix("lsqr", mv, square=True)
                    if mm.shape[0] != n:
                        err(f"lsqr: M1 و M2 باید {n}×{n} باشند")
                    mats.append(np.asarray(mm, dtype=dtype))
            try:
                prec_mat = np.linalg.inv(mats[0] @ mats[1])
            except np.linalg.LinAlgError:
                singular = True
        elif len(a) > 4 and not is_empty(a[4]):
            # lsqr(A,b,tol,maxit,M): single preconditioner
            if is_handle(a[4]):
                err("lsqr: پیش‌شرط‌ساز ماتریس است")
            mm = dense_matrix("lsqr", a[4], square=True)
            if mm.shape[0] != n:
                err(f"lsqr: M باید {n}×{n} باشد")
            try:
                prec_mat = np.linalg.inv(
                    np.asarray(mm, dtype=dtype))
            except np.linalg.LinAlgError:
                singular = True
        x = np.zeros(n, dtype=dtype)
        if len(a) > 6 and not is_empty(a[6]):
            x0_arr = as_array(a[6])
            if isinstance(x0_arr, str) or x0_arr.size != n:
                err(f"lsqr: x0 باید {n} مؤلفه داشته باشد")
            x = np.asarray(x0_arr, dtype=dtype).ravel().copy()

        st = {"single": single}
        bnorm = float(np.linalg.norm(b))
        denom = bnorm if bnorm else 1.0
        r0 = b - Aop(x)
        resvec = [float(np.linalg.norm(r0))]

        # MathWorks: lsvec estimates
        # norm((A*inv(M))'*(b-A*x)) / norm(A*inv(M),'fro')
        fro = [None]

        def lsvec_entry(xk, resid, anorm):
            if fro[0] is None:
                if Amat is not None and prec_mat is not None:
                    fro[0] = float(np.linalg.norm(
                        Amat @ prec_mat))
                elif Amat is not None:
                    fro[0] = float(np.linalg.norm(Amat))
                else:
                    fro[0] = max(anorm, 1e-300)
            if prec_mat is not None:
                grad = float(np.linalg.norm(
                    prec_mat.conj().T @ ATop(b - Aop(xk))))
            else:
                grad = float(np.linalg.norm(ATop(b - Aop(xk))))
            return grad / max(fro[0], 1e-300)

        if singular:
            rel = resvec[0] / denom
            return result(it, st, x, 2, rel, 0, resvec,
                          extra=np.array([[lsvec_entry(
                              x, resvec[0], 1.0)]]))
        if prec_mat is not None:
            Aop2 = lambda v: Aop(prec_mat @ v)
            ATop2 = lambda v: prec_mat.conj().T @ ATop(v)
            finish = lambda y: x + prec_mat @ y
        else:
            Aop2, ATop2 = Aop, ATop
            finish = lambda y: x + y
        beta = float(np.linalg.norm(r0))
        y = np.zeros(n, dtype=dtype)
        if beta == 0:
            return result(it, st, x, 0, 0.0, 0, resvec,
                          extra=np.zeros((1, 1)))
        u = r0 / beta
        v = ATop2(u)
        alpha = float(np.linalg.norm(v))
        anorm = alpha
        lsvec = [lsvec_entry(x, resvec[0], max(anorm, 1e-300))]
        if alpha == 0:
            rel = resvec[0] / denom
            return result(it, st, x, 0, rel, 0, resvec,
                          extra=np.asarray(lsvec).reshape(-1, 1))
        v = v / alpha
        w = v.copy()
        phibar, rhobar = beta, alpha
        flag, iters = 1, maxit
        for k in range(1, maxit + 1):
            u_new = Aop2(v) - alpha * u
            beta = float(np.linalg.norm(u_new))
            if beta > 0:
                u = u_new / beta
                v_new = ATop2(u) - beta * v
                alpha = float(np.linalg.norm(v_new))
                if alpha > 0:
                    v = v_new / alpha
            rho = math.hypot(rhobar, beta)
            cs, sn = rhobar / rho, beta / rho
            theta = sn * alpha
            rhobar = -cs * alpha
            phi = cs * phibar
            phibar = sn * phibar
            y = y + (phi / rho) * w
            w = v - (theta / rho) * w
            iters = k
            xk = finish(y)
            resid = float(np.linalg.norm(b - Aop(xk)))
            resvec.append(resid)
            anorm = max(anorm, alpha, beta)
            lsvec.append(lsvec_entry(xk, resid, anorm))
            grad = float(np.linalg.norm(ATop(b - Aop(xk))))
            if grad <= tol * anorm * max(resid, 1e-300) \
                    or resid <= tol * bnorm:
                flag = 0
                break
            if beta == 0 or alpha == 0:
                flag = 0
                break
        xk = finish(y)
        resid = float(np.linalg.norm(b - Aop(xk)))
        relres = resid / denom
        return result(it, st, xk, flag, relres, iters, resvec,
                      extra=np.asarray(lsvec, dtype=float)
                      .reshape(-1, 1))

    # ----------------------------------------------------- eigs
    EIGS_SIGMAS = {
        "largestabs": "la", "lm": "la", "la": "la",
        "smallestabs": "sa", "sm": "sa", "sa": "sa",
        "largestreal": "lr", "lr": "lr",
        "smallestreal": "sr", "sr": "sr",
        "largestimag": "li", "li": "li",
        "smallestimag": "si", "si": "si",
        "bothendsreal": "ber", "be": "ber",
        "bothendsimag": "bei",
        "smallestnz": "snz",
    }
    OPT_NAMES = {"tolerance", "tol", "maxiterations", "maxit",
                 "subspacedimension", "p", "display", "disp",
                 "startvector", "v0", "failuretreatment",
                 "isfunctonsymmetric", "isfunctionsymmetric",
                 "issym", "ischolesky", "choleskypermutation"}

    def maybe_real(arr):
        arr = np.asarray(arr)
        if np.iscomplexobj(arr) and arr.size:
            scale = max(1.0, float(np.max(np.abs(arr))))
            if float(np.max(np.abs(arr.imag))) <= 1e-12 * scale:
                return arr.real.copy()
        return arr

    def eigs(it, a):
        if not a or len(a) > 8:
            err("eigs یک تا چند ورودی می‌خواهد: d = eigs(A)، "
                "[V, D] = eigs(A, k, 'largestabs')، eigs(A, B, k) "
                "یا eigs(@afun, n, k)")
        rest = list(a[1:])
        bmat = None
        single, _cx = dtype_flags(a)
        if is_handle(a[0]):
            if not rest:
                err("eigs(@afun, n): اندازهٔ n باید داده شود")
            n = int(check_scalar("eigs", "n", rest.pop(0),
                                 integer=True))
            cols = []
            for j in range(n):
                e = np.zeros((n, 1))
                e[j, 0] = 1.0
                y = as_array(it.call_handle(a[0], [e], 1))
                if isinstance(y, str) or y.shape != (n, 1):
                    err("eigs: afun باید بردار ستونی هم‌اندازهٔ "
                        "ورودی برگرداند")
                cols.append(y)
            mat = np.hstack(cols) if cols else np.zeros((0, 0))
        else:
            mat = dense_matrix("eigs", a[0], square=True)
            n = mat.shape[0]
            if rest and is_empty(rest[0]):
                rest.pop(0)  # eigs(A, [], k): standard problem
            elif rest and not is_handle(rest[0]) \
                    and text_of(rest[0]) is None \
                    and not isinstance(rest[0], StructArray):
                cand_arr = as_array(rest[0])
                if not isinstance(cand_arr, str) \
                        and cand_arr.size > 1:
                    cand = dense_matrix("eigs", rest[0],
                                        square=True)
                    if cand.shape != mat.shape:
                        err("eigs(A, B): اندازهٔ A و B باید یکی "
                            "باشد")
                    bmat = cand
                    rest.pop(0)
        k = None
        sigma = "la"
        shift = None
        i = 0
        while i < len(rest):
            opt = rest[i]
            if isinstance(opt, StructArray):
                i += 1
                continue
            word = text_of(opt)
            if word is not None:
                key = word.strip().lower()
                if key in EIGS_SIGMAS:
                    sigma = EIGS_SIGMAS[key]
                    shift = None
                    i += 1
                    continue
                if key in OPT_NAMES:
                    i += 2  # name-value pair, accepted
                    continue
                err("eigs: sigma باید 'largestabs'، "
                    "'smallestabs'، 'largestreal'، "
                    "'smallestreal'، 'largestimag'، "
                    "'smallestimag'، 'bothendsreal'، "
                    "'bothendsimag'، 'smallestnz' یا یک عدد "
                    "(shift) باشد")
            if type(opt) is np.ndarray and opt.size == 1:
                if k is None:
                    k = int(check_scalar("eigs", "k", opt,
                                         integer=True))
                elif shift is None:
                    shift = complex(opt.ravel()[0])
                    sigma = None
                else:
                    err("eigs: ورودی عددی اضافی داده شد")
                i += 1
                continue
            if is_empty(opt):
                i += 1
                continue
            err("eigs: ورودی‌ها k، sigma و opts ساختاری‌اند: "
                "eigs(A, k, 'largestabs')")
        if n == 0:
            err("eigs: ماتریس خالی مقدار ویژه ندارد")
        if k is None:
            k = min(6, n)
        k = min(k, n)  # documented clamp (see docstring)
        from scipy import linalg as _sla
        sym = not np.iscomplexobj(mat) \
            and np.allclose(mat, mat.T)
        if bmat is not None:
            bsym = not np.iscomplexobj(bmat) \
                and np.allclose(bmat, bmat.T)
            posdef = False
            if sym and bsym:
                try:
                    np.linalg.cholesky(bmat)
                    posdef = True
                except np.linalg.LinAlgError:
                    pass
            if posdef:
                d, v = _sla.eigh(mat, bmat)
            else:
                d, v = _sla.eig(mat, bmat)
        elif sym:
            d, v = np.linalg.eigh(mat)
        else:
            d, v = np.linalg.eig(mat)
        d = np.asarray(d, dtype=complex)
        if shift is not None:
            order = np.argsort(np.abs(d - shift), kind="stable")
            sel = order[:k]
        elif sigma == "la":
            sel = np.argsort(-np.abs(d), kind="stable")[:k]
        elif sigma == "sa":
            sel = np.argsort(np.abs(d), kind="stable")[:k]
        elif sigma == "lr":
            sel = np.argsort(-d.real, kind="stable")[:k]
        elif sigma == "sr":
            sel = np.argsort(d.real, kind="stable")[:k]
        elif sigma == "li":
            sel = np.argsort(-d.imag, kind="stable")[:k]
        elif sigma == "si":
            sel = np.argsort(d.imag, kind="stable")[:k]
        elif sigma in ("ber", "bei"):
            key = d.real if sigma == "ber" else d.imag
            by = list(np.argsort(key, kind="stable"))
            n_high = (k + 1) // 2
            n_low = k - n_high
            high = by[len(by) - n_high:][::-1] if n_high else []
            low = by[:n_low]
            sel = []
            for j in range(max(n_high, n_low)):
                if j < n_high:
                    sel.append(high[j])
                if j < n_low:
                    sel.append(low[j])
            sel = np.array(sel, dtype=int)
        else:  # smallestnz
            scale = max(1.0, float(np.max(np.abs(d))))
            nz = np.abs(d) > 1e-12 * scale
            order = np.argsort(np.abs(d), kind="stable")
            sel = [j for j in order if nz[j]][:k]
            if len(sel) < k:
                sel += [j for j in order if not nz[j]][:k - len(sel)]
            sel = np.array(sel, dtype=int)
        dsel = maybe_real(d[sel])
        vsel = maybe_real(np.asarray(v)[:, sel])
        if single:
            dsel = dsel.astype(np.complex64
                               if np.iscomplexobj(dsel)
                               else np.float32)
            vsel = vsel.astype(np.complex64
                               if np.iscomplexobj(vsel)
                               else np.float32)
        requested = it._nout_stack[-1]
        if requested <= 1:
            return dsel.reshape(k, 1)
        return multi_out(it, [vsel, np.diag(dsel),
                              np.array([[0.0]])])

    # ----------------------------------------------------- svds
    def svds(it, a):
        if not a or len(a) > 7:
            err("svds یک تا چند ورودی می‌خواهد: s = svds(A)، "
                "[U, S, V] = svds(A, k, 'largest')، "
                "svds(@afun, [m n], k)")
        single, _cx = dtype_flags(a)
        rest = list(a[1:])
        bilinear = False
        if is_handle(a[0]):
            h = a[0]
            if not rest:
                err("svds(@afun, [m n]): اندازه باید داده شود")
            size_arg = as_array(rest[0])
            if not isinstance(size_arg, str) \
                    and size_arg.size == 2:
                dims = [int(check_scalar("svds", "m",
                                         np.array([[v]]),
                                         integer=True))
                        for v in size_arg.ravel()]
                m, n = dims
                rest = rest[1:]
            elif not isinstance(size_arg, str) \
                    and size_arg.size == 1 and len(rest) >= 2 \
                    and type(rest[1]) is np.ndarray \
                    and rest[1].size == 1:
                # m, n two-scalar spelling (extension)
                m = int(check_scalar("svds", "m", rest[0],
                                     integer=True))
                n = int(check_scalar("svds", "n", rest[1],
                                     integer=True))
                rest = rest[2:]
            else:
                err("svds(@afun, [m n]): اندازهٔ ماتریس "
                    "دوبردارهٔ [m n] است")
            cols = []
            for j in range(n):
                e = np.zeros((n, 1))
                e[j, 0] = 1.0
                cols.append(call_op(it, "svds", h, e, False, m))
            mat = np.column_stack(cols) if cols \
                else np.zeros((m, 0))
        else:
            mat = dense_matrix("svds", a[0])
            m, n = mat.shape
        k = None
        mode = "largest"
        shift = None
        i = 0
        while i < len(rest):
            opt = rest[i]
            if isinstance(opt, StructArray):
                i += 1
                continue
            word = text_of(opt)
            if word is not None:
                key = word.strip().lower()
                if key in ("largest", "largestabs", "la"):
                    mode, shift = "largest", None
                elif key in ("smallest", "smallestabs", "sa"):
                    mode, shift = "smallest", None
                elif key in OPT_NAMES:
                    i += 2
                    continue
                else:
                    err("svds: sigma باید 'largest'، 'smallest' "
                        "یا یک عدد (shift) باشد")
                i += 1
                continue
            if type(opt) is np.ndarray and opt.size == 1:
                if k is None:
                    k = int(check_scalar("svds", "k", opt,
                                         integer=True))
                elif shift is None and i == 1:
                    # svds(A, k, shift): numeric sigma position
                    shift = float(np.real(opt.ravel()[0]))
                    mode = None
                else:
                    err("svds: ورودی عددی اضافی داده شد؛ tol "
                        "جایگاهی نیست، opts ساختاری بده")
                i += 1
                continue
            err("svds: ورودی‌ها k، sigma و opts اند")
        if mat.size == 0:
            err("svds: ماتریس خالی مقدار تکین ندارد")
        if k is None:
            k = 6
        k = min(k, min(mat.shape))  # documented clamp
        u, s, vt = np.linalg.svd(mat, full_matrices=False)
        if shift is not None:
            order = np.argsort(np.abs(s - shift), kind="stable")
        elif mode == "smallest":
            order = np.argsort(s, kind="stable")
        else:
            order = np.argsort(-s, kind="stable")
        sel = order[:k]
        requested = it._nout_stack[-1]
        if requested <= 1:
            out = s[sel].reshape(k, 1)
            return out.astype(np.float32) if single else out
        U = u[:, sel]
        S = np.diag(s[sel])
        V = vt.conj().T[:, sel]
        if single:
            U = U.astype(np.complex64 if np.iscomplexobj(U)
                         else np.float32)
            S = S.astype(np.float32)
            V = V.astype(np.complex64 if np.iscomplexobj(V)
                         else np.float32)
        return multi_out(it, [U, S, V, np.array([[0.0]])])

    # ------------------------------------------------ ilu/ichol
    def sparse_square(name, v):
        if not isinstance(v, SparseArray):
            err(f"{name}: A ماتریس sparse می‌خواهد؛ "
                f"sparse(A) را بده")
        if v.shape[0] != v.shape[1] or v.shape[0] == 0:
            err(f"{name}: ماتریس باید مربعی و ناتهی باشد "
                f"(داده‌شده {v.shape[0]}x{v.shape[1]})")
        arr = v.full()
        if not np.all(np.isfinite(arr)):
            err(f"{name}: ماتریس NaN یا Inf دارد")
        return arr

    def ilu(it, a):
        if len(a) not in (1, 2):
            err("ilu یک یا دو ورودی می‌خواهد: "
                "[L, U, P] = ilu(A, opts)")
        A = sparse_square("ilu", a[0])
        n = A.shape[0]
        opts = {}
        if len(a) == 2:
            if not isinstance(a[1], StructArray) or a[1].size != 1:
                err("ilu: opts ساختار است: "
                    "struct('type', 'ilutp', 'droptol', 1e-3)")
            opts = a[1].data[0][0]
        known = {"type", "droptol", "milu", "udiag", "thresh"}
        unknown = set(opts) - known
        if unknown:
            err("ilu: گزینهٔ ناشناخته: "
                + "، ".join(sorted(unknown))
                + "؛ گزینه‌ها type و droptol و milu و udiag "
                "و thresh اند")
        typ = text_of(opts.get("type", "nofill"))
        if typ is None or typ.strip().lower() not in (
                "nofill", "crout", "ilutp"):
            err("ilu: opts.type یکی از 'nofill' و 'crout' و "
                "'ilutp' است")
        typ = typ.strip().lower()
        droptol = 0.0
        if "droptol" in opts:
            droptol = float(np.real(as_array(
                opts["droptol"]).ravel()[0]))
            if droptol < 0 or not math.isfinite(droptol):
                err("ilu: droptol نامنفی و متناهی است")
        milu = text_of(opts.get("milu", "off"))
        if milu is None or milu.strip().lower() not in (
                "off", "row", "col"):
            err("ilu: opts.milu یکی از 'off' و 'row' و 'col' است")
        milu = milu.strip().lower()
        udiag = 0
        if "udiag" in opts:
            udiag = int(np.real(as_array(
                opts["udiag"]).ravel()[0]))
            if udiag not in (0, 1):
                err("ilu: opts.udiag صفر یا یک است")
        thresh = 1.0
        if "thresh" in opts:
            thresh = float(np.real(as_array(
                opts["thresh"]).ravel()[0]))
            if not (0.0 <= thresh <= 1.0):
                err("ilu: opts.thresh در [0,1] است")

        dtype = complex if np.iscomplexobj(A) else float
        M = np.asarray(A, dtype=dtype).copy()
        perm = list(range(n))  # column permutation for ilutp
        if typ == "nofill":
            pattern = M != 0
            if not np.all(np.diag(pattern)) and not udiag:
                err("ilu: قطر اصلی صفر دارد؛ ILU(0) بدون "
                    "محورگیری نمی‌شود (opts.udiag را یک کن)")
            for i in range(1, n):
                for k in range(i):
                    if not pattern[i, k]:
                        continue
                    if M[k, k] == 0:
                        if udiag:
                            M[k, k] = droptol if droptol else \
                                np.finfo(float).eps
                        else:
                            err("ilu: محور صفر در تجزیه؛ ماتریس "
                                "برای ILU(0) مناسب نیست")
                    M[i, k] /= M[k, k]
                    cols = pattern[i] & pattern[k]
                    cols[:k + 1] = False
                    upd = M[i, k] * M[k]
                    if milu == "row":
                        dropped = np.where(cols, 0.0, upd)
                        dropped[:k + 1] = 0.0
                        M[i, i] -= np.sum(dropped)
                    elif milu == "col":
                        dropped = np.where(cols, 0.0, upd)
                        dropped[:k + 1] = 0.0
                        M[i, i] -= np.sum(dropped)
                    M[i, cols] -= upd[cols]
            if udiag:
                for i in range(n):
                    if M[i, i] == 0:
                        M[i, i] = droptol if droptol else \
                            np.finfo(float).eps
            L = np.tril(M, -1) + np.eye(n, dtype=dtype)
            U = np.triu(M)
            # keep only the original pattern in each factor
            L = np.where(np.tril(pattern) | np.eye(n, dtype=bool),
                         L, 0.0)
            U = np.where(np.triu(pattern), U, 0.0)
            if udiag:
                np.fill_diagonal(U, np.diag(np.triu(M)))
        else:
            # threshold dropping (crout/ilutp), row-wise IKJ;
            # ilutp may swap columns when the pivot is weak.
            row_norm = np.linalg.norm(M, axis=1)
            row_norm[row_norm == 0] = 1.0
            for i in range(n):
                if typ == "ilutp":
                    # pivot search over remaining columns of
                    # the current row segment
                    seg = np.abs(M[i, i:])
                    j = int(np.argmax(seg)) + i
                    if j != i and abs(M[i, i]) < thresh * seg[j - i]:
                        M[:, [i, j]] = M[:, [j, i]]
                        perm[i], perm[j] = perm[j], perm[i]
                for k in range(i):
                    if M[i, k] == 0:
                        continue
                    if M[k, k] == 0:
                        if udiag:
                            M[k, k] = droptol if droptol else \
                                np.finfo(float).eps
                        else:
                            err("ilu: محور صفر در تجزیه")
                    M[i, k] /= M[k, k]
                    if abs(M[i, k]) < droptol * row_norm[i] \
                            and droptol > 0:
                        if milu != "off":
                            M[i, i] -= M[i, k] * M[k, i]
                        M[i, k] = 0.0
                        continue
                    upd = M[i, k] * M[k, k + 1:]
                    seg = M[i, k + 1:] - upd
                    if droptol > 0:
                        small = np.abs(seg) < droptol * row_norm[i]
                        small[-1] = False  # keep diagonal entry
                        if milu == "row":
                            M[i, i] -= np.sum(
                                np.where(small, seg, 0.0)) \
                                - (seg[-1] if small[-1] else 0.0)
                        seg = np.where(small, 0.0, seg)
                    M[i, k + 1:] = seg
                if M[i, i] == 0 and udiag:
                    M[i, i] = droptol if droptol else \
                        np.finfo(float).eps
            L = np.tril(M, -1) + np.eye(n, dtype=dtype)
            U = np.triu(M)
        P = np.zeros((n, n))
        for j, src in enumerate(perm):
            P[src, j] = 1.0
        from scipy import sparse as _sp
        Ls = SparseArray(_sp.csc_matrix(L))
        Us = SparseArray(_sp.csc_matrix(U))
        Ps = SparseArray(_sp.csc_matrix(P))
        requested = it._nout_stack[-1]
        if requested <= 1:
            W = L + U - np.eye(n, dtype=dtype)
            return SparseArray(_sp.csc_matrix(W))
        return multi_out(it, [Ls, Us, Ps])

    def ichol(it, a):
        if len(a) not in (1, 2):
            err("ichol یک یا دو ورودی می‌خواهد: "
                "L = ichol(A, opts)")
        sparse_square("ichol", a[0])
        L = ORIG["ichol"](it, a)
        from scipy import sparse as _sp
        return SparseArray(_sp.csc_matrix(np.asarray(L)))

    # -------------------------------------------------- numgrid
    def numgrid(it, args):
        if len(args) != 2:
            err("numgrid: دو ورودی می‌خواهد: numgrid(region,n)")
        region = text_of(args[0])
        if region is None or len(region) != 1:
            err("numgrid: region یک حرف باشد")
        n_arr = as_array(args[1])
        if isinstance(n_arr, str) or n_arr.size != 1 \
                or n_arr.ravel()[0] != int(n_arr.ravel()[0]) \
                or n_arr.ravel()[0] < 2:
            err("numgrid: n عدد صحیح دست‌کم 2 باشد")
        n = int(n_arr.ravel()[0])
        if region not in "SLCBHAND":
            err(f"numgrid: ناحیهٔ ناشناختهٔ '{region}'")
        if region == "N":
            G = numgrid(it, ["S", args[1]])
            D = ORIG["delsq"](it, [G])
            p = np.asarray(ORIG["dissect"](it, [D])).ravel()
            p = p.astype(int)
            out = np.zeros_like(G)
            # point p(j) (S-numbering) receives number j
            inv = np.zeros(len(p) + 1, dtype=int)
            for j, src in enumerate(p, start=1):
                inv[src] = j
            mask = G > 0
            out[mask] = inv[G[mask].astype(int)]
            return out
        t = np.linspace(-1.0, 1.0, n)
        x = np.outer(np.ones(n), t)
        y = np.flipud(x.T)
        if region == "S":
            mask = (x > -1) & (x < 1) & (y > -1) & (y < 1)
        elif region == "L":
            mask = (x > -1) & (x < 1) & (y > -1) & (y < 1) \
                & ((x > 0) | (y > 0))
        elif region == "C":
            mask = (x > -1) & (x < 1) & (y > -1) & (y < 1) \
                & ((x + 1) ** 2 + (y + 1) ** 2 > 1)
        elif region == "D":
            mask = x ** 2 + y ** 2 < 1
        elif region == "A":
            r2 = x ** 2 + y ** 2
            mask = (r2 < 1) & (r2 > 1.0 / 3.0)
        elif region == "H":
            r2 = x ** 2 + y ** 2
            mask = r2 * (r2 - 0.75 * y) < 0.75 * x ** 2
        else:  # B, exterior of a butterfly
            th = np.arctan2(y, x)
            r = np.sqrt(x ** 2 + y ** 2)
            mask = (r >= np.sin(2.0 * th)
                    + 0.2 * np.sin(8.0 * th)) \
                & (x > -1) & (x < 1) & (y > -1) & (y < 1)
        G = np.zeros((n, n))
        # column-major numbering, as MATLAB logical indexing
        idx = np.flatnonzero(mask.ravel(order="F"))
        flat = np.zeros(n * n)
        flat[idx] = np.arange(1, len(idx) + 1)
        return flat.reshape((n, n), order="F")

    note_solver = ("صورت afun(x,'transp'/'notransp') و حساب مختلط "
                   "و single نیز هست؛ tol و maxit مثبت و صحیح "
                   "سخت‌گیرانه وارسی می‌شوند.")
    return {
        "pcg": entry("pcg", pcg, note_solver),
        "gmres": entry("gmres", gmres, note_solver),
        "bicgstab": entry("bicgstab", bicgstab, note_solver),
        "bicg": entry("bicg", bicg, note_solver
                      + " شکست سایه با بازنشانی سایه ادامه "
                      "می‌یابد، نه flag 4."),
        "cgs": entry("cgs", cgs, note_solver
                     + " شکست سایه با بازنشانی سایه ادامه "
                     "می‌یابد، نه flag 4."),
        "qmr": entry("qmr", qmr, note_solver
                     + " شکست جدی لانچوس با بازنشانی ادامه "
                     "می‌یابد، نه flag 4."),
        "tfqmr": entry("tfqmr", tfqmr, note_solver
                       + " شکست سایه با بازنشانی سایه ادامه "
                       "می‌یابد، نه flag 4."),
        "minres": entry("minres", minres, note_solver),
        "symmlq": entry("symmlq", symmlq, note_solver),
        "lsqr": entry(
            "lsqr", lsqr,
            "[x, flag, relres, iter, resvec, lsvec] = "
            "lsqr(A, b, tol, maxit, M1, M2, x0)\n"
            "شش خروجی دارد: [x,flag,relres,iter,resvec,lsvec]؛ "
            "lsvec برآورد خطای معادلهٔ نرمال مقیاس‌شده در هر "
            "تکرار است. حداکثر هفت ورودی؛ damp مستند نیست و رد "
            "می‌شود. دستگیره afun(x,'transp'/'notransp') است.\n"
            "مثال: [x, flag] = lsqr([1 0; 0 1; 1 1], "
            "[1; 2; 3], 1e-10, 50);",
            arity=(-1, 6), replace=True),
        "eigs": entry(
            "eigs", eigs,
            "sigmaهای 'bothendsreal' و 'bothendsimag' و "
            "'smallestnz' نیز هست؛ 'bothends' مستند نیست و رد "
            "می‌شود. k بزرگ‌تر از n به n بریده می‌شود، چنان‌که "
            "MathWorks مستند کرده است."),
        "svds": entry(
            "svds", svds,
            "صورت دستگیره svds(@afun,[m n],k,sigma) با "
            "afun(x,'transp'/'notransp') نیز هست؛ tol جایگاهی "
            "مستند نیست. k بزرگ‌تر از min(size(A)) بریده "
            "می‌شود، چنان‌که MathWorks مستند کرده است."),
        "ilu": entry(
            "ilu", ilu,
            "[L,U,P] = ilu(A,opts) با A تنک و opts ساختاری "
            "(type برابر 'nofill' و 'crout' و 'ilutp'، droptol، "
            "milu، udiag، thresh)؛ L و U و P تنک‌اند و خروجی "
            "تک W = L+U-speye است.\n"
            "مثال: [L, U, P] = ilu(sparse([4 2; 1 3]), "
            "struct('type', 'ilutp'));",
            arity=(-1, 3), replace=True),
        "ichol": entry(
            "ichol", ichol,
            "L = ichol(A, opts)\n"
            "چولسکی ناقص IC(0)/ICT؛ A باید sparse و متقارن "
            "باشد و L تنک برمی‌گردد. opts ساختاری با type و "
            "droptol و diagcomp و michol است.\n"
            "مثال: L = ichol(sparse([4 1 0; 1 4 1; 0 1 4]));",
            replace=True),
        "numgrid": entry(
            "numgrid", numgrid,
            "G = numgrid(region,n)\n"
            "ناحیه‌های 'S' و 'L' و 'C' و 'B' و 'H' و 'A' و "
            "'N' و 'D'؛ شماره‌گذاری ستون‌محور و 'N' ترتیب برش "
            "تو‌در‌توی مربع است.\n"
            "مثال: G = numgrid('L',12); D = delsq(G)",
            replace=True),
    }
