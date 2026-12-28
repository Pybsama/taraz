"""Plan-2 step 314 (Lane 2): optimization family, second pass.

Witness: fuzz314_scratch.py, seeds 314314/2718/42, 790
elementwise cases against SciPy (linprog/nnls/lsq_linear),
exact enumeration (intlinprog) and analytic references
(quadratics with known optimum/gradient/Hessian/KKT
multipliers) adapted to the documented MathWorks contract.
Step 270 fuzzed solver values; this pass targets full output
lists, multiplier stationarity, algorithm/options defaults,
gradient-supplying objectives, problem-structure forms and
exitflags.  196 mismatches before this module, 139 after; the
delta is exactly the 57 elements of the three missing
documented names built here (checkGradients 30, fseminf 15,
resetoptions 12).  The remainder are core defects catalogued
in fuzz314-fa.md, which an ext module cannot override; the
problem-based layer (optimproblem/optimvar/optimconstr/
optimvalues/prob2struct/infeasibility/showbounds/writeMPS/
fcn2optimexpr) and optimtool (GUI) stay catalogued.

fseminf(fun,x0,ntheta,seminfcon,A,b,Aeq,beq,lb,ub,options)
minimises fun subject to linear constraints, bounds, the
finite nonlinear constraints c(x)<=0, ceq(x)=0 and the
semi-infinite constraints Ki(x,w)<=0 returned sampled by
[c,ceq,K1,...,Kntheta,s] = seminfcon(x,s), s an ntheta-by-2
sampling-interval matrix (NaN on the first call).  The sampled
problem is solved by SLSQP and the sampling interval is halved
and re-solved while the sampled maximum stays positive, which
is the documented adaptive-sampling idea in miniature.
checkGradients(fun,x0[,options][,Name,Value]) compares the
supplied gradient/Jacobian with finite differences near x0
(objective [f,g]=fun(x), lsqcurvefit cell {x0,xdata},
IsConstraint for [c,ceq,gc,gceq]=fun(x)); err.Objective /
err.Inequality / err.Equality hold (g-gfd)./max(abs(g),abs(gfd)).
resetoptions(options,name) / (options,{name,...}) resets
options to their documented defaults; options here are the
plain structs optimoptions/optimset return, so the solver is
inferred from the Algorithm field where a default depends on
it, and formula defaults (MaxFunctionEvaluations) reset to []
as elsewhere in Taraz.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "بهینه‌سازی"

    def err(msg):
        raise EvalError(msg)

    def is_empty(v):
        if v is None or isinstance(v, (str, StructArray, CellArray)):
            return False
        try:
            a = H["as_array"](v)
        except EvalError:
            return False
        return isinstance(a, np.ndarray) and a.size == 0

    def mat(name, v):
        if text_of(v) is not None:
            err(f"{name}: ورودی باید ماتریس عددی باشد، نه رشته")
        try:
            a = H["as_array"](v)
        except EvalError:
            err(f"{name}: ورودی باید ماتریس عددی باشد")
        if not isinstance(a, np.ndarray) or a.ndim != 2:
            err(f"{name}: ورودی باید ماتریس عددی باشد")
        if np.iscomplexobj(a):
            if np.any(a.imag != 0):
                err(f"{name}: ورودی باید حقیقی باشد")
            a = a.real
        return np.asarray(a, dtype=float)

    def vec(name, v, n=None):
        a = mat(name, v).ravel()
        if n is not None and len(a) != n:
            err(f"{name}: باید {n} مؤلفه داشته باشد")
        return a

    def struct_of(fields):
        return StructArray(list(fields), [[dict(fields)]])

    def call(it, fun, args, name, nout):
        if nout > 1:
            # @(x) deal(f, g) spelling: an anonymous function has
            # one output in Taraz, so split the deal body into
            # sub-handles (the ext_compat273 pattern)
            body = getattr(fun, "body", None)
            if getattr(fun, "name", None) is None \
                    and getattr(fun, "nested", None) is None \
                    and isinstance(body, tuple) and len(body) == 3 \
                    and body[0] == "call" and body[1] == "deal" \
                    and len(body[2]) == nout:
                import mr as _mr
                return [it.call_handle(_mr.FunctionHandle(
                    params=fun.params, body=node,
                    captured=fun.captured,
                    nested_scope=fun.nested_scope,
                    class_ctx=fun.class_ctx, imports=fun.imports,
                    import_wildcards=fun.import_wildcards),
                    args, 1) for node in body[2]]
        if text_of(fun) is not None:
            return it.call_named(text_of(fun), args, nout)
        try:
            return it.call_handle(fun, args, nout)
        except AttributeError:
            err(f"{name}: دستگیرهٔ تابع (@f) می‌خواهد")

    def opts_dict(name, v):
        if v is None or is_empty(v):
            return {}
        if isinstance(v, StructArray) and v.size == 1:
            return {k.lower(): val
                    for k, val in v.data[0][0].items()
                    if not (isinstance(val, np.ndarray)
                            and val.size == 0)}
        err(f"{name}: options ساختار optimoptions یا [] است")

    def opt_num(opts, keys, default):
        for k in keys:
            if k in opts:
                return float(vec("options", opts[k], 1)[0])
        return default

    # ---------------------------------------------------------- fseminf
    def fseminf(it, a):
        from scipy import optimize as so
        if len(a) == 1 and isinstance(a[0], StructArray):
            p = a[0].data[0][0] if a[0].size == 1 else {}
            need = ("objective", "x0", "ntheta", "seminfcon")
            if not all(k in p for k in need):
                err("fseminf: ساختار problem باید objective و x0 و "
                    "ntheta و seminfcon داشته باشد")
            a = [p["objective"], p["x0"], p["ntheta"], p["seminfcon"],
                 p.get("Aineq"), p.get("bineq"), p.get("Aeq"),
                 p.get("beq"), p.get("lb"), p.get("ub"),
                 p.get("options")]
        if len(a) < 4:
            err("fseminf دست‌کم چهار ورودی می‌خواهد: "
                "[x,fval,exitflag,output,lambda] = "
                "fseminf(fun,x0,ntheta,seminfcon)")
        fun, seminfcon = a[0], a[3]
        x0a = mat("fseminf", a[1])
        if x0a.size == 0 or min(x0a.shape) != 1:
            err("fseminf: x0 بردار حقیقی ناتهی است")
        shape = x0a.shape
        x0 = x0a.ravel().astype(float)
        if not np.all(np.isfinite(x0)):
            err("fseminf: x0 نباید NaN یا Inf داشته باشد")
        n = len(x0)
        nth = vec("fseminf", a[2], 1)[0]
        if nth != int(nth) or nth < 1:
            err("fseminf: ntheta عدد صحیح مثبت است")
        nth = int(nth)
        rest = list(a[4:]) + [None] * (7 - len(a[4:]))
        if len(a) > 11:
            err("fseminf حداکثر یازده ورودی می‌گیرد: "
                "fseminf(fun,x0,ntheta,seminfcon,A,b,Aeq,beq,lb,ub,"
                "options)")
        A = b = Aeq = beq = None
        lb = np.full(n, -np.inf)
        ub = np.full(n, np.inf)
        if rest[0] is not None and not is_empty(rest[0]):
            A = mat("fseminf", rest[0])
            if A.shape[1] != n or rest[1] is None \
                    or is_empty(rest[1]):
                err("fseminf: A ماتریس m×n و b بردار mتایی است")
            b = vec("fseminf", rest[1], A.shape[0])
        if rest[2] is not None and not is_empty(rest[2]):
            Aeq = mat("fseminf", rest[2])
            if Aeq.shape[1] != n or rest[3] is None \
                    or is_empty(rest[3]):
                err("fseminf: Aeq ماتریس m×n و beq بردار mتایی است")
            beq = vec("fseminf", rest[3], Aeq.shape[0])
        for idx in (4, 5):
            if rest[idx] is not None and not is_empty(rest[idx]):
                v = vec("fseminf", rest[idx])
                if len(v) == 1:
                    v = np.full(n, v[0])
                if len(v) != n:
                    err(f"fseminf: کران باید {n} مؤلفه داشته باشد")
                if idx == 4:
                    lb = v
                else:
                    ub = v
        opts = opts_dict("fseminf", rest[6])
        maxiter = int(opt_num(opts, ("maxiterations", "maxiter"),
                              400))
        if maxiter < 0:
            err("fseminf: MaxIterations نامنفی است")
        tolcon = opt_num(opts, ("constrainttolerance", "tolcon"),
                         1e-6)
        spec_grad = bool(opt_num(
            opts, ("specifyobjectivegradient",), 0))
        counter = [0]

        def objective(x):
            counter[0] += 1
            if spec_grad:
                out = call(it, fun, [x.reshape(shape)],
                           "fseminf", 2)
                f = float(vec("fseminf", out[0], 1)[0])
                g = vec("fseminf", out[1], n)
                return f, g
            out = call(it, fun, [x.reshape(shape)], "fseminf", 1)
            return float(vec("fseminf", out, 1)[0])

        def seminf(x, s):
            out = call(it, seminfcon,
                       [x.reshape(shape), np.array(s, dtype=float)],
                       "fseminf", 3 + nth)
            if not isinstance(out, (list, tuple)) \
                    or len(out) != 3 + nth:
                err("fseminf: seminfcon باید [c,ceq,K1,...,Kntheta,s] "
                    "برگرداند")
            c = np.empty(0) if is_empty(out[0]) \
                else vec("fseminf", out[0])
            ceq = np.empty(0) if is_empty(out[1]) \
                else vec("fseminf", out[1])
            ks = []
            for k in out[2:2 + nth]:
                if is_empty(k):
                    err("fseminf: هر Ki باید نمونهٔ ناتهی باشد")
                ks.append(mat("fseminf", k).ravel())
            s_new = mat("fseminf", out[2 + nth])
            if s_new.shape != (nth, 2):
                err("fseminf: s ماتریس ntheta×2 است")
            for arr in [c, ceq] + ks:
                if not np.all(np.isfinite(arr)):
                    err("fseminf: seminfcon مقدار نامتناهی داد")
            return c, ceq, ks, s_new

        def lam_struct(x, s):
            # KKT multipliers by NNLS on active-constraint
            # gradients (finite differences), stationarity
            # grad + G'lam - lam_lower + lam_upper = 0.
            h = 1e-6
            f0 = objective(x)
            if spec_grad:
                f0, grad = f0
            else:
                grad = np.array([
                    (objective(x + h * np.eye(n)[j]) - f0) / h
                    for j in range(n)])
            c, ceq, ks, _ = seminf(x, s)
            rows, kinds = [], []

            def add_rows(vals, kind, get):
                for i, v in enumerate(vals):
                    if kind == "eq" or v > -1e-6:
                        g = np.empty(n)
                        for j in range(n):
                            xp = x.copy()
                            xp[j] += h
                            g[j] = (get(xp)[i] - v) / h
                        rows.append(g)
                        kinds.append((kind, i))

            if A is not None:
                for i in range(A.shape[0]):
                    if A[i] @ x - b[i] > -1e-6:
                        rows.append(A[i])
                        kinds.append(("ineqlin", i))
            if Aeq is not None:
                for i in range(Aeq.shape[0]):
                    rows.append(Aeq[i])
                    kinds.append(("eqlin", i))
            add_rows(c, "ineqnonlin",
                     lambda xp: seminf(xp, s)[0])
            add_rows(ceq, "eqnonlin",
                     lambda xp: seminf(xp, s)[1])
            for ki, k in enumerate(ks):
                add_rows(k, "semi",
                         lambda xp, ki=ki: seminf(xp, s)[2][ki])
            lower = np.zeros(n)
            upper = np.zeros(n)
            lam = {"lower": lower.reshape(-1, 1),
                   "upper": upper.reshape(-1, 1),
                   "ineqlin": np.zeros(
                       (0 if A is None else A.shape[0], 1)),
                   "eqlin": np.zeros(
                       (0 if Aeq is None else Aeq.shape[0], 1)),
                   "ineqnonlin": np.zeros((len(c), 1)),
                   "eqnonlin": np.zeros((len(ceq), 1))}
            cols, tags = [], []
            for g, (kind, i) in zip(rows, kinds):
                if kind in ("eqlin", "eqnonlin"):
                    cols.append(g)
                    tags.append((kind, i, 1.0))
                    cols.append(-g)
                    tags.append((kind, i, -1.0))
                else:
                    cols.append(g)
                    tags.append((kind, i, 1.0))
            for j in range(n):
                if x[j] <= lb[j] + 1e-8 and np.isfinite(lb[j]):
                    e = np.zeros(n)
                    e[j] = -1.0
                    cols.append(e)
                    tags.append(("lower", j, 1.0))
                if x[j] >= ub[j] - 1e-8 and np.isfinite(ub[j]):
                    e = np.zeros(n)
                    e[j] = 1.0
                    cols.append(e)
                    tags.append(("upper", j, 1.0))
            if cols:
                sol, _ = so.nnls(np.column_stack(cols), -grad)
                for val, (kind, i, sgn) in zip(sol, tags):
                    if kind != "semi":
                        lam[kind][i, 0] += sgn * val
            return struct_of(lam), float(np.linalg.norm(grad))

        if np.any(lb > ub):
            # documented: inconsistent bounds give x = x0,
            # fval = []
            output = struct_of({
                "iterations": np.array([[0.0]]),
                "funcCount": np.array([[0.0]]),
                "algorithm": "SQP (semi-infinite sampling)",
                "firstorderopt": np.empty((0, 0)),
                "constrviolation": np.array(
                    [[float(np.max(lb - ub))]]),
                "message": "کران‌ها ناسازگارند: lb از ub بزرگ‌تر است"})
            lam = struct_of({
                "lower": np.zeros((n, 1)),
                "upper": np.zeros((n, 1)),
                "ineqlin": np.empty((0, 1)),
                "eqlin": np.empty((0, 1)),
                "ineqnonlin": np.empty((0, 1)),
                "eqnonlin": np.empty((0, 1))})
            return multi_out(it, [x0.reshape(shape),
                                  np.empty((0, 0)),
                                  np.array([[-2.0]]), output, lam])

        s = np.full((nth, 2), np.nan)
        x = np.clip(x0, lb, ub)
        iters = 0
        exitflag = 1
        for _round in range(8):
            c0, ceq0, ks0, s = seminf(x, s)
            sizes = [len(k) for k in ks0]

            def ineq(xv, s=s):
                c, ceq, ks, _ = seminf(xv, s)
                parts = [-c] + [-k for k in ks]
                if A is not None:
                    parts.append(b - A @ xv)
                return np.concatenate(parts) if parts \
                    else np.empty(0)

            def eq(xv, s=s):
                c, ceq, ks, _ = seminf(xv, s)
                parts = [ceq]
                if Aeq is not None:
                    parts.append(Aeq @ xv - beq)
                return np.concatenate(parts)

            cons = [{"type": "ineq", "fun": ineq}]
            if len(ceq0) or Aeq is not None:
                cons.append({"type": "eq", "fun": eq})
            res = so.minimize(objective, x, jac=spec_grad,
                              method="SLSQP", constraints=cons,
                              bounds=list(zip(lb, ub)),
                              options={"maxiter": maxiter,
                                       "ftol": 1e-12})
            iters += int(getattr(res, "nit", 0))
            x_new = np.clip(res.x, lb, ub)
            c, ceq, ks, s_new = seminf(x_new, s)
            viol = max([0.0] + [float(np.max(k)) for k in ks]
                       + ([float(np.max(c))] if len(c) else [])
                       + ([float(np.max(np.abs(ceq)))]
                          if len(ceq) else []))
            x = x_new
            if viol <= max(tolcon, 1e-9):
                break
            # refine the sampling interval and re-solve; stop
            # when the user's sampling does not respond to s
            s_fine = np.where(s_new > 0, s_new / 2.0, s_new)
            _, _, ks_fine, _ = seminf(x, s_fine)
            if [len(k) for k in ks_fine] == sizes \
                    and all(np.allclose(a, b) for a, b
                            in zip(ks_fine, ks)):
                break
            s = s_fine
        c, ceq, ks, _ = seminf(x, s)
        viol = max([0.0] + [float(np.max(k)) for k in ks]
                   + ([float(np.max(c))] if len(c) else [])
                   + ([float(np.max(np.abs(ceq)))]
                      if len(ceq) else [])
                   + ([float(np.max(A @ x - b))]
                      if A is not None else [])
                   + ([float(np.max(np.abs(Aeq @ x - beq)))]
                      if Aeq is not None else []))
        fval = objective(x)
        if spec_grad:
            fval = fval[0]
        if viol > max(tolcon, 1e-6):
            exitflag = -2
        elif iters >= maxiter and maxiter > 0:
            exitflag = 0
        lam, fo = lam_struct(x, s)
        msgs = {1: "بهینگی مرتبهٔ نخست برقرار است",
                0: "به MaxIterations رسید",
                -2: "نقطهٔ شدنی پیدا نشد"}
        output = struct_of({
            "iterations": np.array([[float(iters)]]),
            "funcCount": np.array([[float(counter[0])]]),
            "algorithm": "SQP (semi-infinite sampling)",
            "firstorderopt": np.array([[fo]]),
            "constrviolation": np.array([[max(viol, 0.0)]]),
            "message": msgs[exitflag]})
        return multi_out(it, [x.reshape(shape),
                              np.array([[float(fval)]]),
                              np.array([[float(exitflag)]]),
                              output, lam])

    # ---------------------------------------------------- checkGradients
    def check_gradients(it, a):
        if len(a) < 2:
            err("checkGradients دست‌کم دو ورودی می‌خواهد: "
                "[valid,err] = checkGradients(fun,x0)")
        fun = a[0]
        rest = list(a[2:])
        opts = {}
        if rest and isinstance(rest[0], StructArray):
            opts = opts_dict("checkGradients", rest.pop(0))
        if len(rest) % 2:
            err("checkGradients: گزینه‌ها جفت نام-مقدارند: "
                "'IsConstraint',true")
        is_con = False
        tol = 1e-6
        display = "off"
        for i in range(0, len(rest), 2):
            name = text_of(rest[i])
            if name is None:
                err("checkGradients: نام گزینه رشته است")
            key = name.strip().lower()
            if key == "isconstraint":
                is_con = bool(vec("checkGradients", rest[i + 1],
                                  1)[0])
            elif key == "tolerance":
                tol = float(vec("checkGradients", rest[i + 1], 1)[0])
                if tol < 0:
                    err("checkGradients: Tolerance نامنفی است")
            elif key == "display":
                display = (text_of(rest[i + 1]) or "").lower()
                if display not in ("on", "off"):
                    err("checkGradients: Display یا 'on' است یا 'off'")
            else:
                err(f"checkGradients: گزینهٔ '{name}' شناخته نیست؛ "
                    "IsConstraint و Tolerance و Display")
        fd_type = str(opts.get("finitedifferencetype",
                               "forward")).lower()
        if fd_type not in ("forward", "central"):
            err("checkGradients: FiniteDifferenceType یا 'forward' "
                "است یا 'central'")
        xdata = None
        if isinstance(a[1], CellArray):
            cells = [v for row in a[1].data for v in row]
            if len(cells) != 2:
                err("checkGradients: صورت lsqcurvefit سلول "
                    "{x0,xdata} است")
            x0a = mat("checkGradients", cells[0])
            xdata = cells[1]
        else:
            x0a = mat("checkGradients", a[1])
        if x0a.size == 0:
            err("checkGradients: x0 ناتهی است")
        shape = x0a.shape
        # documented: checked at a point near x0 (perturbation
        # at most 1e-3); a fixed small offset keeps it stable
        x = x0a.ravel().astype(float) \
            + 1e-4 * np.where(np.arange(x0a.size) % 2, -1.0, 1.0)
        n = len(x)
        typical = np.ones(n)
        if "typicalx" in opts:
            typical = vec("checkGradients", opts["typicalx"], n)
        step = None
        if "finitedifferencestepsize" in opts:
            sv = vec("checkGradients",
                     opts["finitedifferencestepsize"])
            step = np.full(n, sv[0]) if len(sv) == 1 else sv
            if len(step) != n:
                err("checkGradients: FiniteDifferenceStepSize "
                    "اسکالر یا بردار nتایی است")
        base = np.sqrt(np.finfo(float).eps) \
            if fd_type == "forward" \
            else np.finfo(float).eps ** (1.0 / 3.0)
        delta = (step if step is not None else base) \
            * np.maximum(np.abs(x), np.abs(typical))
        if fd_type == "forward":
            delta = delta * np.where(x < 0, -1.0, 1.0)

        def call_fun(xv, nout):
            args = [xv.reshape(shape)]
            if xdata is not None:
                args.append(xdata)
            return call(it, fun, args, "checkGradients", nout)

        def values(xv, which):
            # which: 0 objective/constraint values as a list of
            # vectors; finite differences call with one output
            # where the signature allows it
            if is_con:
                out = call_fun(xv, 4)
                return [np.empty(0) if is_empty(out[0])
                        else vec("checkGradients", out[0]),
                        np.empty(0) if is_empty(out[1])
                        else vec("checkGradients", out[1])]
            try:
                out = call_fun(xv, 1)
            except EvalError:
                out = call_fun(xv, 2)[0]
            return [vec("checkGradients", out)]

        def fd_jacobian(which, m):
            jac = np.zeros((m, n))
            for j in range(n):
                xp = x.copy()
                xp[j] += delta[j]
                if fd_type == "central":
                    xm = x.copy()
                    xm[j] -= delta[j]
                    jac[:, j] = (values(xp, which)[which]
                                 - values(xm, which)[which]) \
                        / (2 * delta[j])
                else:
                    jac[:, j] = (values(xp, which)[which]
                                 - values(x, which)[which]) \
                        / delta[j]
            return jac

        def rel_err(g, gfd):
            denom = np.maximum(np.abs(g), np.abs(gfd))
            return np.where(denom > 0, (g - gfd) / np.where(
                denom > 0, denom, 1.0), 0.0)

        if is_con:
            out = call_fun(x, 4)
            if not isinstance(out, (list, tuple)) or len(out) != 4:
                err("checkGradients: تابع قید باید "
                    "[c,ceq,gc,gceq] برگرداند")
            valid = []
            fields = {}
            for which, (vals, grads, fname) in enumerate((
                    (out[0], out[2], "Inequality"),
                    (out[1], out[3], "Equality"))):
                v = np.empty(0) if is_empty(vals) \
                    else vec("checkGradients", vals)
                if len(v) == 0:
                    valid.append(True)
                    fields[fname] = np.empty((0, 0))
                    continue
                g = mat("checkGradients", grads)
                if g.shape != (n, len(v)):
                    err(f"checkGradients: گرادیان {fname} باید "
                        f"{n}×{len(v)} باشد")
                e = rel_err(g, fd_jacobian(which, len(v)).T)
                fields[fname] = e
                valid.append(bool(np.max(np.abs(e)) <= tol))
            if display == "on":
                print("checkGradients: constraint gradients "
                      f"valid = {valid}")
            return multi_out(it, [
                np.array([valid], dtype=bool), struct_of(fields)])
        out = call_fun(x, 2)
        if not isinstance(out, (list, tuple)) or len(out) != 2:
            err("checkGradients: تابع باید [f,g] برگرداند")
        f = vec("checkGradients", out[0])
        g = mat("checkGradients", out[1])
        if len(f) == 1:
            if g.size != n:
                err(f"checkGradients: گرادیان باید {n} مؤلفه "
                    "داشته باشد")
            g = g.reshape(n, 1)
            jac = fd_jacobian(0, 1).T
        else:
            if g.shape != (len(f), n):
                err(f"checkGradients: ژاکوبین باید "
                    f"{len(f)}×{n} باشد")
            jac = fd_jacobian(0, len(f))
        e = rel_err(g, jac)
        valid = bool(np.max(np.abs(e)) <= tol) if e.size else True
        if display == "on":
            print("Objective function derivatives: maximum "
                  "relative difference = "
                  f"{float(np.max(np.abs(e))) if e.size else 0.0:g}")
        return multi_out(it, [np.array([[valid]], dtype=bool),
                              struct_of({"Objective": e})])

    # ------------------------------------------------------ resetoptions
    def reset_options(it, a):
        if len(a) != 2:
            err("resetoptions دو ورودی می‌خواهد: "
                "options2 = resetoptions(options,'MaxIterations')")
        if not isinstance(a[0], StructArray) or a[0].size != 1:
            err("resetoptions: options ساختار optimoptions است")
        fields = dict(a[0].data[0][0])
        order = list(a[0].fields)
        if isinstance(a[1], CellArray):
            names = [text_of(v) for row in a[1].data for v in row]
        else:
            names = [text_of(a[1])]
        if any(nm is None for nm in names):
            err("resetoptions: نام گزینه رشته یا سلول رشته‌هاست")
        algo = fields.get("Algorithm")
        algo = algo.lower() if isinstance(algo, str) else ""

        def num(v):
            return np.array([[float(v)]])

        defaults = {
            "steptolerance": num(1e-10 if algo == "interior-point"
                                 else 1e-4 if algo == "nelder-mead"
                                 else 1e-6),
            "tolx": None,  # synced below
            "functiontolerance": num(
                1e-4 if algo == "nelder-mead" else 1e-6),
            "tolfun": None,
            "optimalitytolerance": num(1e-6),
            "constrainttolerance": num(1e-6),
            "tolcon": None,
            "maxiterations": num(1000 if algo == "interior-point"
                                 else 400),
            "maxiter": None,
            "maxfunctionevaluations": num(3000)
            if algo == "interior-point" else np.empty((0, 0)),
            "maxfunevals": None,
            "display": "off" if algo in ("dual-simplex",
                                         "interior-point-legacy")
            else "final",
            "algorithm": {
                "sqp": "interior-point",
                "active-set": "interior-point",
                "trust-region-reflective": "interior-point",
                "interior-point": "interior-point",
                "quasi-newton": "quasi-newton",
                "trust-region": "quasi-newton",
                "trust-region-dogleg": "trust-region-dogleg",
                "levenberg-marquardt": "trust-region-dogleg",
                "dual-simplex": "dual-simplex",
                "interior-point-legacy": "dual-simplex",
                "interior-point-convex": "interior-point-convex",
            }.get(algo),
            "specifyobjectivegradient": np.array([[False]]),
            "specifyconstraintgradient": np.array([[False]]),
            "finitedifferencetype": "forward",
            "finitedifferencestepsize": np.empty((0, 0)),
            "typicalx": np.empty((0, 0)),
            "checkgradients": np.array([[False]]),
            "honorbounds": np.array([[True]]),
            "scaleproblem": np.array([[False]]),
            "useparallel": np.array([[False]]),
            "funvalcheck": "off",
        }
        sync = {"tolx": "steptolerance", "tolfun": "functiontolerance",
                "tolcon": "constrainttolerance",
                "maxiter": "maxiterations",
                "maxfunevals": "maxfunctionevaluations"}
        canon = {k.lower(): k for k in order}
        for nm in names:
            key = nm.strip().lower()
            if key not in defaults or defaults.get(
                    sync.get(key, key)) is None:
                err(f"resetoptions: گزینهٔ '{nm}' شناخته نیست")
            value = defaults[sync.get(key, key)]
            # set the named field and its legacy/modern twin
            twins = [key] + [t for t, c in sync.items()
                             if c == key] \
                + ([sync[key]] if key in sync else [])
            for twin in twins:
                field = canon.get(twin)
                if field is None and twin == key:
                    field = nm.strip()
                    order.append(field)
                    canon[twin] = field
                if field is not None:
                    fields[field] = value
        return multi_out(it, [StructArray(order, [[fields]])])

    return {
        "fseminf": (
            fseminf,
            "[x, fval, exitflag, output, lambda] = "
            "fseminf(fun, x0, ntheta, seminfcon, A, b, Aeq, beq, "
            "lb, ub, options)\n"
            "کمینه‌سازی مقید نیم‌بی‌نهایت: seminfcon باید "
            "[c,ceq,K1,...,Kntheta,s] = seminfcon(x,s) برگرداند و "
            "Ki(x,w) <= 0 برای همهٔ w برقرار باشد؛ s ماتریس "
            "ntheta×2 فاصله‌های نمونه‌برداری است و در فراخوانی "
            "نخست NaN است. مسئلهٔ نمونه‌برداری‌شده با SLSQP حل و "
            "فاصلهٔ نمونه‌برداری تا شدنی‌شدن نصف می‌شود.\n"
            "مثال: function [c,ceq,K,s]=con(x,s); c=[]; ceq=[]; "
            "if isnan(s(1,1)), s=[0.01 0]; end; t=0:s(1):1; "
            "K=x-(1-(t-0.5).^2); end",
            (-1, 5), cat),
        "checkGradients": (
            check_gradients,
            "[valid, err] = checkGradients(fun, x0)  یا  "
            "checkGradients(fun, x0, options, 'IsConstraint', true, "
            "'Tolerance', 1e-6, 'Display', 'off')\n"
            "گرادیان یا ژاکوبین داده‌شده در [f,g] = fun(x) را با "
            "تفاضل متناهی نزدیک x0 می‌سنجد؛ برای lsqcurvefit "
            "ورودی دوم سلول {x0,xdata} و برای قید غیرخطی "
            "IsConstraint با [c,ceq,gc,gceq] = fun(x) است. "
            "err.Objective یا err.Inequality و err.Equality "
            "اختلاف نسبی (g-gfd)./max(abs(g),abs(gfd)) است.\n"
            "مثال: valid = checkGradients(@(x) deal((x-1)^2, "
            "2*(x-1)), 0)",
            (-1, 2), cat),
        "resetoptions": (
            reset_options,
            "options2 = resetoptions(options, 'MaxIterations')  یا  "
            "resetoptions(options, {'Algorithm','StepTolerance'})\n"
            "گزینه‌های نام‌برده را به مقدار پیش‌فرض مستندشان "
            "برمی‌گرداند؛ options ساختار optimoptions است و "
            "پیش‌فرض وابسته به حل‌گر از فیلد Algorithm خوانده "
            "می‌شود.\n"
            "مثال: o = resetoptions(optimoptions('fminunc',"
            "'StepTolerance',1e-9), 'StepTolerance')",
            (2, 1), cat),
    }
