"""Plan-2 step 273 (Lane 1): optimization defects D1-D6.

Closes the classes catalogued in ext_fuzz270.py by overriding
fminbnd / optimset / optimoptions / fminunc / fmincon /
fminsearch (ext_compat* may override; every form already exact
delegates to the captured original).  Witnesses are the
MathWorks reference contracts named there:

- D1: fminbnd(@(x) x^2, 2, -2) errors -- x1 < x2 is required
  (was x = [], exitflag -2).
- D2: optimoptions('fminunc', 'SpecifyObjectiveGradient', true)
  is accepted and readable, and fminunc then takes the gradient
  from the objective's second output, spelled
  @(x) deal(f, g) or a named two-output function.  Likewise
  'SpecifyConstraintGradient' for fmincon, whose nonlcon then
  returns [c, ceq, gradc, gradceq].
- D3: fmincon nonlcon @(x) deal(c, ceq) works (the documented
  [c, ceq] contract previously had no anonymous spelling).
- D4: optimset('fminunc') (and @fminunc, quadprog, intlinprog,
  fminimax, ga, patternsearch, particleswarm, simulannealbnd)
  returns that solver's defaults; fminunc TolFun/TolX are 1e-6.
- D5: optimoptions / optimset values expose the modern names
  StepTolerance / FunctionTolerance / MaxIterations /
  MaxFunctionEvaluations for reading, kept in sync with
  TolX / TolFun / MaxIter / MaxFunEvals.  The extra fields are
  stripped before any other solver sees the struct, so feeding
  the options to linprog / fminsearch / ... is unchanged.
- D6 (probable in the catalogue): fminsearch with MaxIter 0
  returns x0 with exitflag 0 instead of erroring.

Left catalogued, not faked: fseminf, the problem-based layer
(optimproblem / optimvar / optimconstr / optimvalues /
prob2struct / infeasibility / showbounds / writeMPS) and
optimtool (GUI).
"""
import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    multi_out = H["multi_out"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    import mr as _mr
    ORIG = dict(_mr.BUILTINS)
    HELP = dict(_mr.BUILTIN_HELP)
    ARITY = dict(_mr.BUILTIN_ARITY)
    CATEGORY = {}
    for title, names in _mr._HELP_CATEGORIES:
        for name in names:
            CATEGORY[name] = title

    CLASSIC = ("TolX", "TolFun", "Display", "MaxIter",
               "MaxFunEvals", "Algorithm", "FunValCheck",
               "MeshTolerance", "MaxNodes", "MaxTime",
               "PopulationSize", "MaxGenerations", "SwarmSize")
    MODERN = {"StepTolerance": "TolX",
              "FunctionTolerance": "TolFun",
              "MaxIterations": "MaxIter",
              "MaxFunctionEvaluations": "MaxFunEvals"}
    SPECIFY = ("SpecifyObjectiveGradient",
               "SpecifyConstraintGradient")
    EXTRA = tuple(MODERN) + SPECIFY

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def nout_of(it):
        stack = getattr(it, "_nout_stack", [1])
        return stack[-1] if stack else 1

    def is_empty(v):
        return isinstance(v, np.ndarray) and v.size == 0

    def truthy(name, v):
        try:
            a = H["as_array"](v)
        except EvalError:
            err(name, "مقدار باید منطقی (true/false) باشد")
        if not isinstance(a, np.ndarray) or a.size != 1:
            err(name, "مقدار باید منطقی (true/false) باشد")
        return bool(a.ravel()[0])

    # ---------------------------------------------- options struct shape
    def augment(struct, specify=None):
        """Classic options struct + readable modern/specify fields."""
        if not isinstance(struct, StructArray) or struct.size != 1:
            return struct
        row = dict(struct.data[0][0])
        keep = {f: row[f] for f in struct.fields if f not in EXTRA}
        fields = [f for f in struct.fields if f not in EXTRA]
        for modern, classic in MODERN.items():
            keep[modern] = keep.get(classic, np.empty((0, 0)))
            fields.append(modern)
        specify = specify or {}
        for name in SPECIFY:
            if name in specify:
                keep[name] = np.array([[bool(specify[name])]])
            elif name in row:
                keep[name] = row[name]
            else:
                keep[name] = np.array([[False]])
            fields.append(name)
        return StructArray(fields, [[keep]])

    def strip(struct):
        if not isinstance(struct, StructArray) or struct.size != 1 \
                or not any(f in struct.fields for f in EXTRA) \
                or "TolX" not in struct.fields:
            return struct
        fields = [f for f in struct.fields if f not in EXTRA]
        row = {f: struct.data[0][0][f] for f in fields}
        return StructArray(fields, [[row]])

    def strip_args(args):
        return [strip(v) if isinstance(v, StructArray) else v
                for v in args]

    def specify_of(struct):
        out = {}
        if isinstance(struct, StructArray) and struct.size == 1:
            row = struct.data[0][0]
            for name in SPECIFY:
                if name in row and not is_empty(row[name]):
                    out[name] = truthy("optimoptions", row[name])
        return out

    def options_of(struct):
        out = {}
        if isinstance(struct, StructArray) and struct.size == 1:
            for k, v in struct.data[0][0].items():
                if not is_empty(v):
                    out[k.lower()] = v
        return out

    def split_pairs(name, rest):
        """Pull Specify*/modern pairs out; return (specify, rest)."""
        specify, kept = {}, []
        if len(rest) % 2:
            return specify, list(rest)  # original raises the error
        for i in range(0, len(rest), 2):
            key = text_of(rest[i])
            canon = next((s for s in SPECIFY
                          if key and s.lower() == key.strip().lower()),
                         None)
            if canon:
                specify[canon] = truthy(name, rest[i + 1])
            else:
                kept.extend(rest[i:i + 2])
        return specify, kept

    # ------------------------------------------------------ optimset D4
    EXTRA_SOLVERS = ("fminunc", "quadprog", "intlinprog", "fminimax",
                     "ga", "patternsearch", "particleswarm",
                     "simulannealbnd")

    def optimset(it, a):
        a = list(a)
        if len(a) == 1:
            solver = text_of(a[0])
            if solver is None and getattr(a[0], "name", None):
                solver = a[0].name
            if solver and solver.strip().lower() in EXTRA_SOLVERS:
                base = ORIG["optimoptions"](
                    it, [solver.strip().lower()])
                return augment(base)
        specify = {}
        if a and isinstance(a[0], StructArray):
            specify = specify_of(a[0])
            a = [strip(a[0])] + a[1:]
            more, rest = split_pairs("optimset", a[1:])
            specify.update(more)
            a = a[:1] + rest
        else:
            specify, a = split_pairs("optimset", a)
        return augment(ORIG["optimset"](it, a), specify)

    # --------------------------------------------------- optimoptions D2/D5
    def optimoptions(it, a):
        a = list(a)
        specify = {}
        if a and isinstance(a[0], StructArray):
            specify = specify_of(a[0])
            a = [strip(a[0])] + a[1:]
            more, rest = split_pairs("optimoptions", a[1:])
            specify.update(more)
            a = a[:1] + rest
        elif len(a) >= 1:
            more, rest = split_pairs("optimoptions", a[1:])
            specify.update(more)
            a = a[:1] + rest
        return augment(ORIG["optimoptions"](it, a), specify)

    # ------------------------------------------------------ call helpers
    def deal_parts(fun, count):
        """Sub-handles for @(x) deal(...) with `count` parts, else
        None.  The anonymous body AST is ('call', 'deal', [nodes])."""
        body = getattr(fun, "body", None)
        if getattr(fun, "name", None) is not None \
                or getattr(fun, "nested", None) is not None \
                or not isinstance(body, tuple) or len(body) != 3 \
                or body[0] != "call" or body[1] != "deal" \
                or len(body[2]) != count:
            return None
        return [_mr.FunctionHandle(
            params=fun.params, body=node, captured=fun.captured,
            nested_scope=fun.nested_scope, class_ctx=fun.class_ctx,
            imports=fun.imports,
            import_wildcards=fun.import_wildcards)
            for node in body[2]]

    def call_multi(it, fun, arg, count, name, what):
        parts = deal_parts(fun, count)
        if parts is not None:
            return [it.call_handle(p, [arg], 1) for p in parts]
        if isinstance(fun, str) or text_of(fun) is not None:
            out = it.call_named(text_of(fun) or fun, [arg], count)
        elif getattr(fun, "name", None) is not None \
                or getattr(fun, "nested", None) is not None:
            out = it.call_handle(fun, [arg], count)
        else:
            err(name, f"{what} باید {count} خروجی بدهد؛ "
                      f"مثل @(x) deal({', '.join(['...'] * count)}) "
                      "یا تابع نام‌دار چندخروجی")
        if type(out).__name__ == "MultiOut":
            return list(out)
        return [out] + [np.empty((0, 0))] * (count - 1)

    def call_one(it, fun, arg, name):
        if isinstance(fun, str) or text_of(fun) is not None:
            return it.call_named(text_of(fun) or fun, [arg], 1)
        try:
            return it.call_handle(fun, [arg], 1)
        except AttributeError:
            err(name, "تابع دستگیرهٔ تابع (@f) یا نام تابع است")

    def numeric(name, v):
        try:
            a = H["as_array"](v)
        except EvalError:
            err(name, "خروجی تابع باید عددی باشد")
        if not isinstance(a, np.ndarray) or np.iscomplexobj(a):
            err(name, "خروجی تابع باید حقیقی باشد")
        return np.asarray(a, dtype=float)

    def scalar_of(name, v):
        a = numeric(name, v)
        if a.size != 1 or not np.isfinite(a.ravel()[0]):
            err(name, "تابع باید اسکالر متناهی برگرداند")
        return float(a.ravel()[0])

    def vec_of(name, v, n=None):
        a = numeric(name, v).ravel(order="F")
        if n is not None and len(a) != n:
            err(name, f"بردار باید {n} مؤلفه داشته باشد")
        if not np.all(np.isfinite(a)):
            err(name, "بردار باید متناهی باشد")
        return a

    def x0_of(name, v):
        a = numeric(name, v)
        if a.size == 0 or min(a.shape) != 1 \
                or not np.all(np.isfinite(a)):
            err(name, "x0 بردار حقیقی متناهی ناتهی است")
        return a.shape, a.ravel(order="F").copy()

    def opt_num(opts, key, default):
        if key in opts:
            return float(H["scalar"](opts[key]))
        return default

    # ------------------------------------------------------ fminbnd D1
    def fminbnd(it, a):
        a = list(a)
        lo = hi = None
        if len(a) >= 3 and not isinstance(a[0], StructArray):
            try:
                lo_a, hi_a = H["as_array"](a[1]), H["as_array"](a[2])
            except EvalError:
                lo_a = hi_a = None
            if isinstance(lo_a, np.ndarray) \
                    and isinstance(hi_a, np.ndarray) \
                    and lo_a.size == 1 and hi_a.size == 1 \
                    and not np.iscomplexobj(lo_a) \
                    and not np.iscomplexobj(hi_a):
                lo, hi = float(lo_a.ravel()[0]), float(hi_a.ravel()[0])
        elif a and isinstance(a[0], StructArray) and a[0].size == 1:
            row = a[0].data[0][0]
            if "x1" in row and "x2" in row \
                    and not is_empty(row["x1"]) \
                    and not is_empty(row["x2"]):
                lo = float(np.asarray(row["x1"], dtype=float)
                           .ravel()[0])
                hi = float(np.asarray(row["x2"], dtype=float)
                           .ravel()[0])
        if lo is not None and math.isfinite(lo) \
                and math.isfinite(hi) and not lo < hi:
            err("fminbnd", "بازه باید x1 < x2 داشته باشد "
                           f"(x1 = {lo:g}، x2 = {hi:g})")
        return ORIG["fminbnd"](it, strip_args(a))

    # --------------------------------------------------- fminsearch D6
    def fminsearch(it, a):
        a = list(a)
        if len(a) >= 3 and isinstance(a[2], StructArray):
            opts = options_of(a[2])
            zero = any(key in opts
                       and float(H["scalar"](opts[key])) == 0
                       for key in ("maxiter", "maxfunevals"))
            if zero:
                shape, x0 = x0_of("fminsearch", a[1])
                fval = scalar_of(
                    "fminsearch",
                    call_one(it, a[0],
                             x0.reshape(shape, order="F"),
                             "fminsearch"))
                output = StructArray(
                    ["iterations", "funcCount", "algorithm",
                     "message"],
                    [[{"iterations": np.array([[0.0]]),
                       "funcCount": np.array([[1.0]]),
                       "algorithm":
                           "Nelder-Mead simplex direct search",
                       "message":
                           "شمار تکرار یا ارزیابی تابع تمام شد"}]])
                return multi_out(it, [x0.reshape(shape, order="F"),
                                      np.array([[fval]]),
                                      np.array([[0.0]]), output])
        return ORIG["fminsearch"](it, strip_args(a))

    # ------------------------------------------------------ fminunc D2
    def fminunc(it, a):
        a = list(a)
        if len(a) < 3 or not isinstance(a[2], StructArray) \
                or not specify_of(a[2]).get(
                    "SpecifyObjectiveGradient"):
            return ORIG["fminunc"](it, strip_args(a))
        from scipy import optimize as so
        shape, x0 = x0_of("fminunc", a[1])
        n = len(x0)
        opts = options_of(a[2])
        maxiter = int(opt_num(opts, "maxiter", 400 * n))
        tol = max(opt_num(opts, "tolfun", 1e-6),
                  opt_num(opts, "tolx", 1e-6))
        counter = [0]

        def fg(v):
            counter[0] += 1
            f_raw, g_raw = call_multi(
                it, a[0], np.asarray(v, dtype=float)
                .reshape(shape, order="F"), 2, "fminunc",
                "تابع هدف با SpecifyObjectiveGradient")
            return (scalar_of("fminunc", f_raw),
                    vec_of("fminunc", g_raw, n))

        r = so.minimize(fg, x0, jac=True, method="BFGS",
                        options={"maxiter": maxiter, "gtol": tol})
        x = np.asarray(r.x, dtype=float)
        fval, grad = fg(x)
        gnorm = float(np.max(np.abs(grad))) if n else 0.0
        if gnorm <= tol or r.success:
            flag, message = 1, "همگرا شد: بهینگی مرتبهٔ نخست برقرار است"
        elif int(getattr(r, "nit", 0)) >= maxiter:
            flag, message = 0, "به MaxIter رسید"
        else:
            flag, message = -2, "جست‌وجوی خطی پیشرفتی نیافت"
        output = StructArray(
            ["iterations", "funcCount", "algorithm",
             "firstorderopt", "message"],
            [[{"iterations": np.array(
                   [[float(getattr(r, "nit", 0))]]),
               "funcCount": np.array([[float(counter[0])]]),
               "algorithm": "BFGS (supplied gradient)",
               "firstorderopt": np.array([[gnorm]]),
               "message": message}]])
        hessinv = np.asarray(getattr(r, "hess_inv", np.eye(n)),
                             dtype=float)
        return multi_out(it, [x.reshape(shape, order="F"),
                              np.array([[fval]]),
                              np.array([[float(flag)]]), output,
                              grad.reshape(shape, order="F"),
                              hessinv])

    # ------------------------------------------------------ fmincon D2/D3
    def fmincon(it, a):
        a = list(a)
        padded = a + [None] * max(0, 10 - len(a))
        specify = specify_of(padded[9]) \
            if isinstance(padded[9], StructArray) else {}
        nonlcon = padded[8]
        if nonlcon is not None and is_empty(nonlcon):
            nonlcon = None
        deal_nonlcon = nonlcon is not None and (
            deal_parts(nonlcon, 2) is not None
            or deal_parts(nonlcon, 4) is not None)
        if not deal_nonlcon and not any(specify.values()):
            return ORIG["fmincon"](it, strip_args(a))
        from scipy import optimize as so
        if len(a) < 2:
            err("fmincon", "دست‌کم دو ورودی می‌خواهد")
        shape, x0 = x0_of("fmincon", a[1])
        n = len(x0)
        opts = options_of(padded[9]) \
            if isinstance(padded[9], StructArray) else {}
        maxiter = int(opt_num(opts, "maxiter", 1000))

        def pair(mat_arg, vec_arg, label):
            if (mat_arg is None or is_empty(mat_arg)) \
                    and (vec_arg is None or is_empty(vec_arg)):
                return None, None
            if mat_arg is None or is_empty(mat_arg) \
                    or vec_arg is None or is_empty(vec_arg):
                err("fmincon", f"{label} ماتریس و بردار با هم‌اند")
            mat = numeric("fmincon", mat_arg)
            vec = vec_of("fmincon", vec_arg)
            if mat.ndim != 2 or mat.shape[1] != n \
                    or len(vec) != mat.shape[0]:
                err("fmincon", f"{label} ابعاد ناسازگار دارد")
            return mat, vec

        A, b = pair(padded[2], padded[3], "A/b")
        Aeq, beq = pair(padded[4], padded[5], "Aeq/beq")

        def bound(arg, default):
            if arg is None or is_empty(arg):
                return np.full(n, default)
            v = vec_of("fmincon", arg)
            if len(v) == 1:
                v = np.full(n, v[0])
            if len(v) != n:
                err("fmincon", "کران باید اسکالر یا هم‌اندازهٔ x0 باشد")
            return v

        lb = bound(padded[6], -np.inf)
        ub = bound(padded[7], np.inf)
        if np.any(lb > ub):
            err("fmincon", "در هر مؤلفه باید lb <= ub باشد")
        x0 = np.minimum(np.maximum(x0, lb), ub)
        counter = [0]
        grad_obj = bool(specify.get("SpecifyObjectiveGradient"))
        grad_con = bool(specify.get("SpecifyConstraintGradient"))

        def objective(v):
            counter[0] += 1
            arg = np.asarray(v, dtype=float).reshape(shape, order="F")
            if grad_obj:
                f_raw, g_raw = call_multi(
                    it, a[0], arg, 2, "fmincon",
                    "تابع هدف با SpecifyObjectiveGradient")
                return (scalar_of("fmincon", f_raw),
                        vec_of("fmincon", g_raw, n))
            return scalar_of("fmincon",
                             call_one(it, a[0], arg, "fmincon"))

        def nonlcon_values(v):
            arg = np.asarray(v, dtype=float).reshape(shape, order="F")
            if grad_con:
                c, ceq, gc, gceq = call_multi(
                    it, nonlcon, arg, 4, "fmincon",
                    "nonlcon با SpecifyConstraintGradient")
                return (vec_of("fmincon", c), vec_of("fmincon", ceq),
                        numeric("fmincon", gc),
                        numeric("fmincon", gceq))
            c, ceq = call_multi(it, nonlcon, arg, 2, "fmincon",
                                "nonlcon")
            return (vec_of("fmincon", c), vec_of("fmincon", ceq),
                    None, None)

        nc = nceq = 0
        if nonlcon is not None:
            c0, ceq0, _, _ = nonlcon_values(x0)
            nc, nceq = len(c0), len(ceq0)
        cons = []
        if A is not None:
            cons.append({"type": "ineq",
                         "fun": lambda v: b - A @ v,
                         "jac": lambda v: -A})
        if Aeq is not None:
            cons.append({"type": "eq",
                         "fun": lambda v: Aeq @ v - beq,
                         "jac": lambda v: Aeq})
        if nc:
            entry = {"type": "ineq",
                     "fun": lambda v: -nonlcon_values(v)[0]}
            if grad_con:
                entry["jac"] = lambda v: -np.atleast_2d(
                    nonlcon_values(v)[2]).T.reshape(nc, n) \
                    if nc > 1 else -vec_of(
                        "fmincon", nonlcon_values(v)[2], n)
            cons.append(entry)
        if nceq:
            entry = {"type": "eq",
                     "fun": lambda v: nonlcon_values(v)[1]}
            if grad_con:
                entry["jac"] = lambda v: np.atleast_2d(
                    nonlcon_values(v)[3]).T.reshape(nceq, n) \
                    if nceq > 1 else vec_of(
                        "fmincon", nonlcon_values(v)[3], n)
            cons.append(entry)
        bounds = [(None if lo == -np.inf else float(lo),
                   None if hi == np.inf else float(hi))
                  for lo, hi in zip(lb, ub)]
        r = so.minimize(objective, x0, jac=grad_obj, method="SLSQP",
                        bounds=bounds, constraints=cons,
                        options={"maxiter": maxiter, "ftol": 1e-14})
        x = np.minimum(np.maximum(np.asarray(r.x, dtype=float), lb),
                       ub)
        if grad_obj:
            fval, grad = objective(x)
        else:
            fval = objective(x)
            grad = np.empty(n)
            for j in range(n):
                h = np.sqrt(np.finfo(float).eps) * max(abs(x[j]), 1.0)
                xp, xm = x.copy(), x.copy()
                xp[j] += h
                xm[j] -= h
                grad[j] = (objective(xp) - objective(xm)) / (2 * h)
        viol = max(float(np.max(lb - x)), float(np.max(x - ub)), 0.0)
        if A is not None:
            viol = max(viol, float(np.max(A @ x - b)))
        if Aeq is not None:
            viol = max(viol, float(np.max(np.abs(Aeq @ x - beq))))
        if nonlcon is not None:
            c, ceq, _, _ = nonlcon_values(x)
            if len(c):
                viol = max(viol, float(np.max(c)))
            if len(ceq):
                viol = max(viol, float(np.max(np.abs(ceq))))
        viol = max(viol, 0.0)
        iters = int(getattr(r, "nit", 0))
        # KKT multipliers by NNLS over active constraint
        # gradients, as the original fmincon estimates them;
        # firstorderopt is the KKT residual, not |grad|
        columns = []
        if A is not None:
            for i in range(len(b)):
                if A[i] @ x - b[i] >= -1e-7:
                    columns.append(("ineqlin", i, 1.0, A[i]))
        if Aeq is not None:
            for i in range(len(beq)):
                columns.append(("eqlin", i, 1.0, Aeq[i]))
                columns.append(("eqlin", i, -1.0, -Aeq[i]))
        if nonlcon is not None and (nc or nceq):
            c0, ceq0, gc0, gceq0 = nonlcon_values(x)
            if grad_con:
                jac_c = np.atleast_2d(gc0).T.reshape(nc, n) \
                    if nc else np.empty((0, n))
                jac_ceq = np.atleast_2d(gceq0).T.reshape(nceq, n) \
                    if nceq else np.empty((0, n))
            else:
                jac_c = np.empty((nc, n))
                jac_ceq = np.empty((nceq, n))
                for j in range(n):
                    h = np.sqrt(np.finfo(float).eps) \
                        * max(abs(x[j]), 1.0)
                    xp = x.copy()
                    xp[j] += h
                    cp, ceqp, _, _ = nonlcon_values(xp)
                    if nc:
                        jac_c[:, j] = (cp - c0) / h
                    if nceq:
                        jac_ceq[:, j] = (ceqp - ceq0) / h
            for i in range(nc):
                if c0[i] >= -1e-7:
                    columns.append(("ineqnonlin", i, 1.0, jac_c[i]))
            for i in range(nceq):
                columns.append(("eqnonlin", i, 1.0, jac_ceq[i]))
                columns.append(("eqnonlin", i, -1.0, -jac_ceq[i]))
        for j in range(n):
            e = np.zeros(n)
            e[j] = 1.0
            if np.isfinite(lb[j]) and x[j] - lb[j] <= 1e-7:
                columns.append(("lower", j, 1.0, -e))
            if np.isfinite(ub[j]) and ub[j] - x[j] <= 1e-7:
                columns.append(("upper", j, 1.0, e))
        lam_vals = {"lower": np.zeros(n), "upper": np.zeros(n),
                    "ineqlin": np.zeros(
                        0 if A is None else A.shape[0]),
                    "eqlin": np.zeros(
                        0 if Aeq is None else Aeq.shape[0]),
                    "ineqnonlin": np.zeros(nc),
                    "eqnonlin": np.zeros(nceq)}
        if columns:
            mat = np.column_stack([c[3] for c in columns])
            sol, _res = so.nnls(mat, -grad)
            for (kind, idx, sign, _col), v in zip(columns, sol):
                lam_vals[kind][idx] += sign * v
            first_order = float(np.max(np.abs(grad + mat @ sol)))
        else:
            first_order = float(np.max(np.abs(grad))) if n else 0.0
        tolfun = opt_num(opts, "tolfun", 1e-6)
        if viol > 1e-6:
            flag, message = -2, "نقطهٔ شدنی پیدا نشد"
        elif r.success or first_order <= max(1e-6, 100 * tolfun):
            flag, message = 1, "شرایط مرتبهٔ اول برقرار است"
        elif iters >= maxiter:
            flag, message = 0, "شمار تکرار یا ارزیابی تابع تمام شد"
        else:
            flag, message = 2, "تغییر x از TolX کوچک‌تر شد"
        output = StructArray(
            ["iterations", "funcCount", "algorithm",
             "firstorderopt", "constrviolation", "message"],
            [[{"iterations": np.array([[float(iters)]]),
               "funcCount": np.array([[float(counter[0])]]),
               "algorithm": "sequential quadratic programming",
               "firstorderopt": np.array([[first_order]]),
               "constrviolation": np.array([[viol]]),
               "message": message}]])
        lam = StructArray(
            ["lower", "upper", "eqlin", "eqnonlin", "ineqlin",
             "ineqnonlin"],
            [[{k: lam_vals[k].reshape(-1, 1) for k in
               ("lower", "upper", "eqlin", "eqnonlin", "ineqlin",
                "ineqnonlin")}]])
        hessian = np.empty((0, 0))
        if nout_of(it) >= 7:
            def f_only(v):
                out = objective(v)
                return out[0] if grad_obj else out
            hessian = np.empty((n, n))
            hs = [np.finfo(float).eps ** 0.25 * max(abs(x[j]), 1.0)
                  for j in range(n)]
            for i in range(n):
                for j in range(n):
                    xpp, xpm, xmp, xmm = (x.copy() for _ in range(4))
                    xpp[i] += hs[i]; xpp[j] += hs[j]
                    xpm[i] += hs[i]; xpm[j] -= hs[j]
                    xmp[i] -= hs[i]; xmp[j] += hs[j]
                    xmm[i] -= hs[i]; xmm[j] -= hs[j]
                    hessian[i, j] = (f_only(xpp) - f_only(xpm)
                                     - f_only(xmp) + f_only(xmm)) \
                        / (4 * hs[i] * hs[j])
            hessian = (hessian + hessian.T) / 2
        return multi_out(it, [x.reshape(shape, order="F"),
                              np.array([[fval]]),
                              np.array([[float(flag)]]), output, lam,
                              grad.reshape(shape, order="F"),
                              hessian])

    # --------------------------------- strip-only wrappers for the rest
    def stripped(name):
        orig = ORIG[name]

        def fn(it, a):
            return orig(it, strip_args(list(a)))
        return fn

    def entry(name, fn, help_text=None):
        return (fn, help_text if help_text is not None
                else HELP.get(name, name),
                ARITY.get(name, (-1, 1)),
                CATEGORY.get(name, "بهینه‌سازی"))

    out = {
        "fminbnd": entry("fminbnd", fminbnd),
        "fminsearch": entry("fminsearch", fminsearch),
        "fminunc": entry(
            "fminunc", fminunc,
            HELP.get("fminunc", "fminunc")
            + "\nبا optimoptions('fminunc',"
              "'SpecifyObjectiveGradient',true) گرادیان از خروجی "
              "دوم تابع هدف می‌آید: @(x) deal(f, g)."),
        "fmincon": entry(
            "fmincon", fmincon,
            HELP.get("fmincon", "fmincon")
            + "\nnonlcon به صورت @(x) deal(c, ceq) و با "
              "'SpecifyConstraintGradient' به صورت "
              "@(x) deal(c, ceq, gradc, gradceq) و تابع هدف با "
              "'SpecifyObjectiveGradient' به صورت @(x) deal(f, g) "
              "پذیرفته است."),
        "optimset": entry(
            "optimset", optimset,
            HELP.get("optimset", "optimset")
            + "\noptimset('fminunc') پیش‌فرض‌های fminunc را "
              "می‌دهد (TolFun و TolX برابر 1e-6)؛ نام‌های نو "
              "StepTolerance و FunctionTolerance و MaxIterations "
              "و MaxFunctionEvaluations خواندنی‌اند."),
        "optimoptions": entry(
            "optimoptions", optimoptions,
            HELP.get("optimoptions", "optimoptions")
            + "\n'SpecifyObjectiveGradient' و "
              "'SpecifyConstraintGradient' پذیرفته و خواندنی‌اند "
              "و نام‌های نو StepTolerance و FunctionTolerance و "
              "MaxIterations و MaxFunctionEvaluations خواندنی‌اند."),
    }
    for name in ("linprog", "quadprog", "intlinprog", "bintprog",
                 "lsqnonneg", "lsqlin", "fminimax", "patternsearch",
                 "ga", "particleswarm", "simulannealbnd", "fsolve",
                 "fzero", "lsqnonlin", "lsqcurvefit", "coneprog",
                 "fgoalattain", "gamultiobj"):
        if name in ORIG:
            out[name] = entry(name, stripped(name))
    return out
