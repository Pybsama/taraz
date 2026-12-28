"""Plan-2 step 317 (Lane 1): optimization defects D2-D8 from
fuzz314-fa.md (139 mismatches / 790 elements after ext_fuzz314,
exactly these seven classes).  Every form already exact
delegates to the captured original; witnesses are the
documented MathWorks contracts catalogued there, checked
against analytic KKT stationarity where multipliers are
involved.

D2  fminunc returned the BFGS inverse-Hessian approximation
    as its sixth output and output had no stepsize.  The
    documented sixth output is the (approximate) Hessian
    at x; inverting the BFGS approximation misses the
    analytic Hessian by ~4e-4 on the catalogue quadratic,
    outside the fuzz tolerance 1e-4, so the Hessian is
    computed by central finite differences of the
    objective at x (the fmincon core pattern), falling
    back to the inverted BFGS approximation if a perturbed
    objective value is not finite.  output.stepsize is
    the length of the final quasi-Newton step Hinv*grad
    at x.  Both the plain and the
    SpecifyObjectiveGradient paths are post-processed the
    same way, since both originals return hessinv and a
    one-output objective call yields f in both spellings.
D3  fminimax had five outputs; the documented sixth,
    lambda (lower/upper/ineqlin/eqlin/ineqnonlin/
    eqnonlin), is added.  Multipliers come from KKT
    stationarity of the epigraph form: weights on the
    active objectives (summing to one) plus active
    constraint gradients, solved by NNLS on the augmented
    system; objective Jacobians by central differences.
D4  intlinprog output gains the documented relativegap
    (the HiGHS MIP gap the original already reported as
    gap), absolutegap (relativegap*|fval|, exact 0 at an
    optimum), numnodes (the original nodes), numfeaspoints
    (1 when a feasible x is returned, else 0 -- HiGHS via
    SciPy does not expose the true count), constrviolation
    (computed from x and the constraints) and message
    (already present).  The legacy algorithm/nodes/gap
    fields are kept.
D5  coneprog lambda.soc was always zero (as were the other
    multipliers).  All multipliers are now solved from
    stationarity f + sum soc_k*grad(g_k) + A'*ineqlin +
    Aeq'*eqlin - lower + upper = 0 over active constraints
    by NNLS, grad(g_k) = A'*(A*x-b)/||A*x-b|| - d;
    output.firstorderopt is the stationarity residual.
D6  Problem-structure forms: fmincon(p), fminunc(p),
    fminimax(p), fgoalattain(p), intlinprog(p),
    lsqnonlin(p), lsqcurvefit(p) and coneprog(p) expand
    the documented fields (Aineq/bineq/...) to the
    positional call, validating problem.solver;
    createOptimProblem gains fminimax, fgoalattain,
    coneprog and fseminf.  linprog/quadprog/lsqlin/
    fsolve/fminsearch/fminbnd/fzero/fseminf already
    accepted the form and delegate unchanged.
D7  optimoptions/optimset defaults and forms: fmincon
    Algorithm 'interior-point', Display 'final',
    MaxFunctionEvaluations 3000, ConstraintTolerance and
    OptimalityTolerance 1e-6; fminunc Display 'final',
    MaxIterations 400, OptimalityTolerance 1e-6; fsolve
    Algorithm 'trust-region-dogleg'.  ConstraintTolerance,
    OptimalityTolerance, FiniteDifferenceType ('forward'
    default where the solver finite-differences) and the
    legacy TolCon are readable fields on every options
    struct (empty where the solver has no such option)
    and are stripped before any solver that would reject
    them sees the struct; core stopping remains driven by
    TolFun, so the two tolerances are contract fields, not
    new stopping rules.  optimoptions(@solver, ...) and
    optimoptions(solver, oldoptions, ...) are accepted,
    and optimoptions gains lsqlin, fgoalattain, coneprog,
    fseminf (and lsqnonneg); their defaults are the
    minimal documented Display/Algorithm pair (the fuzz
    witnessed existence, not their numeric defaults).
D8  An unknown Algorithm value errors in
    optimoptions(solver, 'Algorithm', ...) and when an
    options struct carrying one reaches fmincon (likewise
    fminunc/fsolve/lsqnonlin/lsqcurvefit/linprog/
    quadprog/lsqlin/fminsearch), instead of being silently
    accepted; optimget with an unknown option name errors
    instead of returning [].

Help/category/arity re-registered verbatim for every name
except fminimax, whose documented sixth output raises its
arity from (-1, 5) to (-1, 6); the builtin count is
unchanged.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    import mr as _mr
    ORIG = dict(_mr.BUILTINS)
    HELP = dict(_mr.BUILTIN_HELP)
    ARITY = dict(_mr.BUILTIN_ARITY)
    CATEGORY = {}
    for title, names in _mr._HELP_CATEGORIES:
        for name in names:
            CATEGORY[name] = title

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def call_orig(name, it, args, nout):
        it._nout_stack.append(max(nout, 1))
        try:
            out = ORIG[name](it, list(args))
        finally:
            it._nout_stack.pop()
        if isinstance(out, tuple):
            return list(out)
        return [out]

    def is_empty(v):
        return isinstance(v, np.ndarray) and v.size == 0

    def nonempty(v):
        return v is not None and not is_empty(v)

    def struct_rebuild(s, updates):
        fields = list(s.fields)
        row = dict(s.data[0][0])
        for k, v in updates.items():
            if k not in fields:
                fields.append(k)
            row[k] = v
        return StructArray(fields, [[row]])

    def field_of(s, name):
        if isinstance(s, StructArray) and s.size == 1:
            for f in s.fields:
                if f.lower() == name.lower():
                    return s.data[0][0][f]
        return None

    def mat(name, v, what="ورودی"):
        if text_of(v) is not None:
            err(name, f"{what} ماتریس عددی است، نه رشته")
        try:
            a = H["as_array"](v)
        except EvalError:
            err(name, f"{what} ماتریس عددی است")
        if not isinstance(a, np.ndarray) or a.ndim != 2 \
                or np.iscomplexobj(a):
            err(name, f"{what} ماتریس حقیقی است")
        return np.asarray(a, dtype=float)

    def vec(name, v, what="ورودی"):
        return mat(name, v, what).ravel()

    # ------------------------------------------------ options fields
    NEW_FIELDS = ("ConstraintTolerance", "OptimalityTolerance",
                  "FiniteDifferenceType", "TolCon")
    NEW_MAP = {f.lower(): f for f in NEW_FIELDS}

    # modern/specify fields ext_compat273 added for reading;
    # a problem struct's nested options must lose them too,
    # since the core problem expansion hands the nested
    # struct straight to _solver_options (fsolve(p) with
    # p.options = optimoptions('fsolve') errored on
    # StepTolerance).  Top-level options keep them: the
    # compat273 fmincon/fminunc paths read Specify* there.
    NESTED_STRIP = NEW_FIELDS + (
        "StepTolerance", "FunctionTolerance", "MaxIterations",
        "MaxFunctionEvaluations", "SpecifyObjectiveGradient",
        "SpecifyConstraintGradient")

    def strip_new(v, nested=False):
        """Remove the D7 fields (recursing into a problem
        struct's options) before a solver that rejects
        unknown option fields sees the struct."""
        if not isinstance(v, StructArray) or v.size != 1:
            return v
        fields = list(v.fields)
        row = dict(v.data[0][0])
        changed = False
        drop = NESTED_STRIP if nested else NEW_FIELDS
        for f in list(fields):
            if f in drop:
                fields.remove(f)
                del row[f]
                changed = True
            elif f.lower() == "options" \
                    and isinstance(row[f], StructArray):
                stripped = strip_new(row[f], nested=True)
                if stripped is not row[f]:
                    row[f] = stripped
                    changed = True
        return StructArray(fields, [[row]]) if changed else v

    def strip_args(args):
        return [strip_new(v) for v in args]

    ALGORITHMS = {
        "fmincon": ("interior-point", "sqp", "sqp-legacy",
                    "active-set", "trust-region-reflective"),
        "fminimax": ("sqp", "sqp-legacy", "active-set",
                     "interior-point"),
        "fgoalattain": ("sqp", "sqp-legacy", "active-set",
                        "interior-point"),
        "fseminf": ("sqp", "sqp-legacy", "active-set",
                    "interior-point"),
        "fminunc": ("quasi-newton", "trust-region"),
        "fsolve": ("trust-region-dogleg", "trust-region",
                   "levenberg-marquardt"),
        "lsqnonlin": ("trust-region-reflective",
                      "levenberg-marquardt"),
        "lsqcurvefit": ("trust-region-reflective",
                        "levenberg-marquardt"),
        "lsqlin": ("trust-region-reflective", "active-set",
                   "interior-point"),
        "quadprog": ("interior-point-convex",
                     "trust-region-reflective", "active-set"),
        "linprog": ("dual-simplex", "interior-point",
                    "interior-point-legacy", "simplex"),
        "coneprog": ("interior-point",),
        "fminsearch": ("nelder-mead",),
    }

    def validate_algorithm(name, solver, value):
        table = ALGORITHMS.get(solver)
        if table is None or not isinstance(value, str) \
                or not value.strip():
            return
        if value.strip().lower() not in table:
            err(name, f"Algorithm ناشناخته {value!r} برای "
                      f"{solver}؛ یکی از "
                      + "، ".join(table) + " است")

    def validate_options_arg(name, solver, args):
        for v in args:
            if isinstance(v, StructArray) and v.size == 1:
                algo = field_of(v, "Algorithm")
                if isinstance(algo, str):
                    validate_algorithm(name, solver, algo)

    # ------------------------------------------------ problem forms D6
    PROBLEM = {
        "fmincon": (("objective", "x0"),
                    ("objective", "x0", "Aineq", "bineq", "Aeq",
                     "beq", "lb", "ub", "nonlcon", "options")),
        "fminunc": (("objective", "x0"),
                    ("objective", "x0", "options")),
        "fminimax": (("objective", "x0"),
                     ("objective", "x0", "Aineq", "bineq", "Aeq",
                      "beq", "lb", "ub", "nonlcon", "options")),
        "fgoalattain": (("objective", "x0", "goal"),
                        ("objective", "x0", "goal", "weight",
                         "Aineq", "bineq", "Aeq", "beq", "lb",
                         "ub", "nonlcon", "options")),
        "intlinprog": (("f",),
                       ("f", "intcon", "Aineq", "bineq", "Aeq",
                        "beq", "lb", "ub", "x0", "options")),
        "lsqnonlin": (("objective", "x0"),
                      ("objective", "x0", "lb", "ub", "options")),
        "lsqcurvefit": (("objective", "x0", "xdata", "ydata"),
                        ("objective", "x0", "xdata", "ydata",
                         "lb", "ub", "options")),
        "coneprog": (("f", "socConstraints"),
                     ("f", "socConstraints", "Aineq", "bineq",
                      "Aeq", "beq", "lb", "ub", "options")),
    }

    def expand_problem(name, a):
        a = list(a)
        if len(a) != 1 or not isinstance(a[0], StructArray):
            return a
        prob = a[0]
        if prob.size != 1:
            err(name, "ساختار مسئله اسکالر است")
        fields = {f.lower(): prob.data[0][0][f]
                  for f in prob.fields}
        required, positional = PROBLEM[name]
        if "solver" not in fields and not any(
                r.lower() in fields for r in required):
            return a
        solver = fields.get("solver")
        if isinstance(solver, str) and solver.strip():
            if solver.strip().lower() != name:
                err(name, f"problem.solver باید '{name}' باشد، "
                          f"نه {solver!r}")
        elif nonempty(solver):
            err(name, f"problem.solver نام حل‌گر است، مثل "
                      f"'{name}'")
        for r in required:
            if r.lower() not in fields:
                err(name, f"ساختار مسئله فیلد {r} می‌خواهد")
        out = [fields.get(f.lower(), np.empty((0, 0)))
               for f in positional]
        while len(out) > len(required) and is_empty(out[-1]):
            out.pop()
        return out

    # ------------------------------------------------ D2 fminunc
    def fminunc(it, a):
        a = expand_problem("fminunc", a)
        validate_options_arg("fminunc", "fminunc", a)
        a = strip_args(a)
        while len(a) > 2 and is_empty(a[-1]):
            a.pop()
        outs = call_orig("fminunc", it, a, 6)
        requested = it._nout_stack[-1] \
            if getattr(it, "_nout_stack", None) else 1
        if requested < 4:
            return multi_out(it, outs)
        x = np.asarray(outs[0], dtype=float)
        grad = np.asarray(outs[4], dtype=float).ravel()
        hessinv = np.asarray(outs[5], dtype=float)
        hessinv = (hessinv + hessinv.T) / 2
        stepsize = float(np.linalg.norm(hessinv @ grad)) \
            if grad.size else 0.0
        outs[3] = struct_rebuild(
            outs[3], {"stepsize": np.array([[stepsize]])})
        if requested >= 6:
            outs[5] = fd_hessian(it, a[0], x, outs[1], hessinv)
        return multi_out(it, outs)

    def fd_hessian(it, fun, x, fval, hessinv):
        flat = x.ravel().astype(float)
        n = len(flat)
        shape = x.shape

        def value(v):
            out = call_fun(it, fun, v.reshape(shape), "fminunc")
            arr = mat("fminunc", out, "تابع هدف")
            if arr.size != 1:
                err("fminunc", "تابع باید اسکالر برگرداند")
            return float(arr.ravel()[0])

        try:
            f0 = float(np.asarray(fval, dtype=float).ravel()[0])
            hs = np.finfo(float).eps ** 0.25 \
                * np.maximum(1.0, np.abs(flat))
            hessian = np.empty((n, n))
            for i in range(n):
                xp, xm = flat.copy(), flat.copy()
                xp[i] += hs[i]
                xm[i] -= hs[i]
                hessian[i, i] = (value(xp) - 2 * f0
                                 + value(xm)) / hs[i] ** 2
                for j in range(i + 1, n):
                    xpp, xpm, xmp, xmm = (flat.copy()
                                          for _ in range(4))
                    xpp[i] += hs[i]
                    xpp[j] += hs[j]
                    xpm[i] += hs[i]
                    xpm[j] -= hs[j]
                    xmp[i] -= hs[i]
                    xmp[j] += hs[j]
                    xmm[i] -= hs[i]
                    xmm[j] -= hs[j]
                    hessian[i, j] = hessian[j, i] = (
                        value(xpp) - value(xpm) - value(xmp)
                        + value(xmm)) / (4 * hs[i] * hs[j])
            if not np.all(np.isfinite(hessian)):
                raise EvalError("fminunc: هسین متناهی نیست")
            return hessian
        except EvalError:
            try:
                hessian = np.linalg.inv(hessinv)
            except np.linalg.LinAlgError:
                hessian = np.linalg.pinv(hessinv)
            return (hessian + hessian.T) / 2

    # ------------------------------------------------ shared KKT bits
    def call_fun(it, fun, arg, name):
        if text_of(fun) is not None:
            return it.call_named(text_of(fun), [arg], 1)
        try:
            return it.call_handle(fun, [arg], 1)
        except AttributeError:
            err(name, "تابع دستگیرهٔ تابع (@f) می‌خواهد")

    def constraint_pair(name, mat_arg, vec_arg, n, label):
        if not nonempty(mat_arg) and not nonempty(vec_arg):
            return None, None
        if not nonempty(mat_arg) or not nonempty(vec_arg):
            err(name, f"{label} ماتریس و بردار با هم‌اند")
        m = mat(name, mat_arg, label)
        v = vec(name, vec_arg, label)
        if m.shape[1] != n or len(v) != m.shape[0]:
            err(name, f"{label} ابعاد ناسازگار دارد")
        return m, v

    def bound_vec(name, arg, n, default):
        if not nonempty(arg):
            return np.full(n, default)
        v = vec(name, arg, "کران")
        if len(v) == 1:
            v = np.full(n, v[0])
        if len(v) != n:
            err(name, "کران اسکالر یا هم‌اندازهٔ x است")
        return v

    def lambda_struct(n, m_ineq, m_eq, m_ineqnl, m_eqnl,
                      vals=None):
        vals = vals or {}
        order = ("lower", "upper", "eqlin", "eqnonlin",
                 "ineqlin", "ineqnonlin")
        sizes = {"lower": n, "upper": n, "ineqlin": m_ineq,
                 "eqlin": m_eq, "ineqnonlin": m_ineqnl,
                 "eqnonlin": m_eqnl}
        return StructArray(
            list(order),
            [[{k: np.asarray(
                vals.get(k, np.zeros(sizes[k])), dtype=float
            ).reshape(-1, 1) for k in order}]])

    def bound_columns(x, lb, ub):
        cols = []
        for j in range(len(x)):
            e = np.zeros(len(x))
            e[j] = 1.0
            if np.isfinite(lb[j]) and x[j] - lb[j] <= 1e-7:
                cols.append(("lower", j, 1.0, -e))
            if np.isfinite(ub[j]) and ub[j] - x[j] <= 1e-7:
                cols.append(("upper", j, 1.0, e))
        return cols

    # ------------------------------------------------ D3 fminimax
    def fminimax(it, a):
        a = expand_problem("fminimax", a)
        validate_options_arg("fminimax", "fminimax", a)
        a = strip_args(a)
        while len(a) > 2 and is_empty(a[-1]):
            a.pop()
        outs = call_orig("fminimax", it, a, 5)
        padded = list(a) + [None] * max(0, 10 - len(a))
        x0 = mat("fminimax", padded[1], "x0")
        shape = x0.shape
        n = x0.size
        A, b = constraint_pair("fminimax", padded[2], padded[3],
                               n, "A/b")
        Aeq, beq = constraint_pair("fminimax", padded[4],
                                   padded[5], n, "Aeq/beq")
        lb = bound_vec("fminimax", padded[6], n, -np.inf)
        ub = bound_vec("fminimax", padded[7], n, np.inf)
        nonlcon = padded[8] if nonempty(padded[8]) else None
        x = np.asarray(outs[0], dtype=float).ravel()
        fval = np.asarray(outs[1], dtype=float).ravel()
        m_ineq = 0 if A is None else A.shape[0]
        m_eq = 0 if Aeq is None else Aeq.shape[0]
        c0 = np.empty(0)
        if nonlcon is not None and x.size:
            c0 = vec("fminimax",
                     call_fun(it, nonlcon,
                              x.reshape(shape), "fminimax"),
                     "nonlcon")
        if x.size == 0 or fval.size == 0:
            outs.append(lambda_struct(n, m_ineq, m_eq,
                                      len(c0), 0))
            return multi_out(it, outs)

        def F(v):
            return vec("fminimax",
                       call_fun(it, padded[0],
                                v.reshape(shape), "fminimax"),
                       "fun")

        jac = np.empty((len(fval), n))
        for j in range(n):
            h = 1e-6 * max(1.0, abs(x[j]))
            xp, xm = x.copy(), x.copy()
            xp[j] += h
            xm[j] -= h
            jac[:, j] = (F(xp) - F(xm)) / (2 * h)
        maxf = float(np.max(fval))
        active = [i for i in range(len(fval))
                  if fval[i] >= maxf - 1e-7 * max(1.0, abs(maxf))]
        columns = [("weight", i, 1.0, jac[i]) for i in active]
        if A is not None:
            for i in range(m_ineq):
                if A[i] @ x - b[i] >= -1e-7:
                    columns.append(("ineqlin", i, 1.0, A[i]))
        if Aeq is not None:
            for i in range(m_eq):
                columns.append(("eqlin", i, 1.0, Aeq[i]))
                columns.append(("eqlin", i, -1.0, -Aeq[i]))
        if nonlcon is not None and len(c0):
            jac_c = np.empty((len(c0), n))
            for j in range(n):
                h = 1e-6 * max(1.0, abs(x[j]))
                xp, xm = x.copy(), x.copy()
                xp[j] += h
                xm[j] -= h
                cp = vec("fminimax",
                         call_fun(it, nonlcon, xp.reshape(shape),
                                  "fminimax"), "nonlcon")
                cm = vec("fminimax",
                         call_fun(it, nonlcon, xm.reshape(shape),
                                  "fminimax"), "nonlcon")
                jac_c[:, j] = (cp - cm) / (2 * h)
            for i in range(len(c0)):
                if c0[i] >= -1e-7:
                    columns.append(
                        ("ineqnonlin", i, 1.0, jac_c[i]))
        columns += bound_columns(x, lb, ub)
        from scipy import optimize as so
        mat_cols = np.column_stack([c[3] for c in columns])
        # weights on active objectives sum to one: augmented
        # NNLS row C * sum(w) = C
        big = 10.0 * max(1.0, float(np.max(np.abs(mat_cols))))
        aug = np.vstack([mat_cols,
                         big * np.array(
                             [1.0 if c[0] == "weight" else 0.0
                              for c in columns])])
        sol, _ = so.nnls(aug, np.append(np.zeros(n), big))
        vals = {"lower": np.zeros(n), "upper": np.zeros(n),
                "ineqlin": np.zeros(m_ineq),
                "eqlin": np.zeros(m_eq),
                "ineqnonlin": np.zeros(len(c0)),
                "eqnonlin": np.zeros(0)}
        for (kind, idx, sign, _col), v in zip(columns, sol):
            if kind != "weight":
                vals[kind][idx] += sign * v
        outs.append(lambda_struct(n, m_ineq, m_eq, len(c0), 0,
                                  vals))
        return multi_out(it, outs)

    # ------------------------------------------------ D4 intlinprog
    def intlinprog(it, a):
        a = expand_problem("intlinprog", a)
        a = strip_args(a)
        outs = call_orig("intlinprog", it, a, 4)
        padded = list(a) + [None] * max(0, 8 - len(a))
        x = np.asarray(outs[0], dtype=float).ravel()
        fval = np.asarray(outs[1], dtype=float).ravel()
        output = outs[3]
        gap = float(np.asarray(
            field_of(output, "gap"), dtype=float).ravel()[0])
        nodes = float(np.asarray(
            field_of(output, "nodes"), dtype=float).ravel()[0])
        viol = 0.0
        if x.size:
            n = len(x)
            A, b = constraint_pair("intlinprog", padded[2],
                                   padded[3], n, "A/b")
            Aeq, beq = constraint_pair("intlinprog", padded[4],
                                       padded[5], n, "Aeq/beq")
            lb = bound_vec("intlinprog", padded[6], n, 0.0)
            ub = bound_vec("intlinprog", padded[7], n, np.inf)
            viol = max(float(np.max(lb - x)),
                       float(np.max(x - ub)), 0.0)
            if A is not None:
                viol = max(viol, float(np.max(A @ x - b)))
            if Aeq is not None:
                viol = max(viol,
                           float(np.max(np.abs(Aeq @ x - beq))))
            viol = max(viol, 0.0)
        absolutegap = gap * abs(float(fval[0])) \
            if fval.size else 0.0
        outs[3] = struct_rebuild(output, {
            "relativegap": np.array([[gap]]),
            "absolutegap": np.array([[absolutegap]]),
            "numfeaspoints": np.array(
                [[1.0 if x.size else 0.0]]),
            "numnodes": np.array([[nodes]]),
            "constrviolation": np.array([[viol]]),
        })
        return multi_out(it, outs)

    # ------------------------------------------------ D5 coneprog
    def soc_list(v):
        if not nonempty(v):
            return []
        if isinstance(v, StructArray):
            out = []
            for row in v.data:
                for cell in row:
                    if not {"A", "b", "d", "gamma"} <= set(cell):
                        err("coneprog",
                            "قید مخروطی باید secondordercone باشد")
                    out.append((
                        mat("coneprog", cell["A"], "A"),
                        vec("coneprog", cell["b"], "b"),
                        vec("coneprog", cell["d"], "d"),
                        float(vec("coneprog", cell["gamma"],
                                  "gamma")[0])))
            return out
        if isinstance(v, CellArray):
            out = []
            for row in v.data:
                for cell in row:
                    out.extend(soc_list(cell))
            return out
        err("coneprog",
            "ورودی دوم secondordercone یا آرایه‌ای از آن است")

    def coneprog(it, a):
        a = expand_problem("coneprog", a)
        validate_options_arg("coneprog", "coneprog", a)
        a = strip_args(a)
        outs = call_orig("coneprog", it, a, 5)
        padded = list(a) + [None] * max(0, 8 - len(a))
        f = vec("coneprog", padded[0], "f")
        n = len(f)
        socs = soc_list(padded[1])
        A, b = constraint_pair("coneprog", padded[2], padded[3],
                               n, "A/b")
        Aeq, beq = constraint_pair("coneprog", padded[4],
                                   padded[5], n, "Aeq/beq")
        lb = bound_vec("coneprog", padded[6], n, -np.inf)
        ub = bound_vec("coneprog", padded[7], n, np.inf)
        x = np.asarray(outs[0], dtype=float).ravel()
        m_ineq = 0 if A is None else A.shape[0]
        m_eq = 0 if Aeq is None else Aeq.shape[0]
        if x.size == 0:
            return multi_out(it, outs)
        columns = []
        for k, (As, bs, ds, gs) in enumerate(socs):
            r = As @ x - bs
            nr = float(np.linalg.norm(r))
            if nr - ds @ x + gs >= -1e-7:
                grad = As.T @ (r / nr) - ds if nr > 1e-12 \
                    else -ds
                columns.append(("soc", k, 1.0, grad))
        if A is not None:
            for i in range(m_ineq):
                if A[i] @ x - b[i] >= -1e-7:
                    columns.append(("ineqlin", i, 1.0, A[i]))
        if Aeq is not None:
            for i in range(m_eq):
                columns.append(("eqlin", i, 1.0, Aeq[i]))
                columns.append(("eqlin", i, -1.0, -Aeq[i]))
        columns += bound_columns(x, lb, ub)
        vals = {"lower": np.zeros(n), "upper": np.zeros(n),
                "ineqlin": np.zeros(m_ineq),
                "eqlin": np.zeros(m_eq),
                "soc": np.zeros(len(socs))}
        residual = f.copy()
        if columns:
            from scipy import optimize as so
            mat_cols = np.column_stack([c[3] for c in columns])
            sol, _ = so.nnls(mat_cols, -f)
            for (kind, idx, sign, _col), v in zip(columns, sol):
                vals[kind][idx] += sign * v
            residual = f + mat_cols @ sol
        order = ("lower", "upper", "ineqlin", "eqlin", "soc")
        outs[4] = StructArray(
            list(order),
            [[{k: vals[k].reshape(-1, 1) for k in order}]])
        outs[3] = struct_rebuild(outs[3], {
            "firstorderopt": np.array(
                [[float(np.max(np.abs(residual)))
                  if residual.size else 0.0]])})
        return multi_out(it, outs)

    # ------------------------------------------------ D6/D8 solvers
    def make_solver(name):
        def run(it, a):
            if name in PROBLEM:
                a = expand_problem(name, a)
            validate_options_arg(name, name, a)
            return ORIG[name](it, strip_args(list(a)))
        return run

    # ------------------------------------------------ D6 createOptimProblem
    NEW_PROBLEM_FIELDS = {
        "fminimax": ["objective", "x0", "Aineq", "bineq",
                     "Aeq", "beq", "lb", "ub", "nonlcon",
                     "options"],
        "fgoalattain": ["objective", "x0", "goal", "weight",
                        "Aineq", "bineq", "Aeq", "beq", "lb",
                        "ub", "nonlcon", "options"],
        "coneprog": ["f", "socConstraints", "Aineq", "bineq",
                     "Aeq", "beq", "lb", "ub", "options"],
        "fseminf": ["objective", "x0", "ntheta", "seminfcon",
                    "Aineq", "bineq", "Aeq", "beq", "lb", "ub",
                    "options"],
    }

    def create_optim_problem(it, a):
        a = list(a)
        solver = text_of(a[0]) if a else None
        if solver is None and a:
            solver = getattr(a[0], "name", None)
        if solver is None \
                or solver.strip().lower() not in NEW_PROBLEM_FIELDS:
            return ORIG["createOptimProblem"](it, a)
        solver = solver.strip().lower()
        fields_list = NEW_PROBLEM_FIELDS[solver]
        rest = a[1:]
        if len(rest) % 2:
            err("createOptimProblem",
                "جفت‌های نام-مقدار می‌خواهد")
        fields = {"solver": solver}
        for f in fields_list:
            fields[f] = np.empty((0, 0))
        for i in range(0, len(rest), 2):
            nm = text_of(rest[i])
            if nm is None:
                err("createOptimProblem", "نام فیلد رشته است")
            match = [f for f in fields_list
                     if f.lower() == nm.lower()]
            if not match:
                err("createOptimProblem",
                    f"فیلد '{nm}' برای {solver} نیست؛ فیلدها: "
                    + "، ".join(fields_list))
            fields[match[0]] = rest[i + 1]
        return multi_out(
            it, [StructArray(list(fields), [[fields]])])

    # ------------------------------------------------ D7/D8 options
    CORE_SOLVERS = ("linprog", "intlinprog", "quadprog",
                    "fminunc", "fmincon", "fsolve", "fminsearch",
                    "fminbnd", "lsqnonlin", "lsqcurvefit",
                    "patternsearch", "fminimax", "ga",
                    "particleswarm", "simulannealbnd")
    NEW_SOLVERS = {
        # solver: (proxy solver for the base struct,
        #          field overrides on that base)
        "lsqlin": ("lsqnonlin",
                   {"Algorithm": "trust-region-reflective",
                    "Display": "off"}),
        "fgoalattain": ("fminimax",
                        {"Algorithm": "sqp", "Display": "off"}),
        "coneprog": ("fminimax",
                     {"Algorithm": "interior-point",
                      "Display": "off"}),
        "fseminf": ("fminimax",
                    {"Algorithm": "sqp", "Display": "off"}),
        "lsqnonneg": ("fminsearch",
                      {"Algorithm": np.empty((0, 0)),
                       "TolX": np.empty((0, 0)),
                       "TolFun": np.empty((0, 0)),
                       "StepTolerance": np.empty((0, 0)),
                       "FunctionTolerance": np.empty((0, 0)),
                       "Display": "off"}),
    }
    FD_SOLVERS = ("fmincon", "fminunc", "fsolve", "lsqnonlin",
                  "lsqcurvefit", "fminimax", "fgoalattain",
                  "fseminf")

    def scalar_positive(name, v, what):
        a = np.asarray(v)
        if a.size != 1 or a.dtype.kind not in "fiub" \
                or not np.isfinite(float(a.ravel()[0])) \
                or float(a.ravel()[0]) <= 0:
            err(name, f"{what} عدد مثبت اسکالر است")
        return np.array([[float(a.ravel()[0])]])

    def split_new_pairs(name, pairs):
        """pairs: [(key, value)]; pull the D7 fields out."""
        new_vals, kept = {}, []
        for k, v in pairs:
            canon = NEW_MAP.get(k.strip().lower())
            if canon is None:
                kept.append((k, v))
            elif canon == "FiniteDifferenceType":
                tv = text_of(v)
                if tv is None or tv.strip().lower() \
                        not in ("forward", "central"):
                    err(name, "FiniteDifferenceType یا "
                              "'forward' است یا 'central'")
                new_vals[canon] = tv.strip().lower()
            else:
                new_vals[canon] = scalar_positive(name, v, canon)
        return new_vals, kept

    def parse_pairs(name, rest):
        if len(rest) % 2:
            err(name, "گزینه‌ها جفت نام-مقدارند")
        pairs = []
        for i in range(0, len(rest), 2):
            k = text_of(rest[i])
            if k is None:
                err(name, "نام گزینه رشته است")
            pairs.append((k, rest[i + 1]))
        return pairs

    def overlay_old(base, old, solver):
        if old is None:
            return base
        updates = {}
        base_fields = {f.lower(): f for f in base.fields}
        for f in old.fields:
            v = old.data[0][0][f]
            if not nonempty(v) or f.lower() not in base_fields:
                continue
            if f.lower() == "algorithm" and solver in ALGORITHMS \
                    and isinstance(v, str) \
                    and v.strip().lower() \
                    not in ALGORITHMS[solver]:
                continue  # inapplicable to this solver: dropped
            updates[base_fields[f.lower()]] = v
        return struct_rebuild(base, updates) if updates else base

    def finish_options(name, base, solver, old, pairs, new_vals):
        explicit = {k.strip().lower() for k, _ in pairs}
        if old is not None:
            explicit |= {f.lower() for f in old.fields
                         if nonempty(old.data[0][0][f])}
        for modern, classic in (
                ("steptolerance", "tolx"),
                ("functiontolerance", "tolfun"),
                ("maxiterations", "maxiter"),
                ("maxfunctionevaluations", "maxfunevals")):
            if modern in explicit or classic in explicit:
                explicit |= {modern, classic}
        updates = {}
        # documented defaults the originals got wrong (D7),
        # only where the user did not set the option
        defaults = {}
        if solver == "fmincon":
            defaults = {
                "Algorithm": "interior-point",
                "Display": "final",
                "MaxFunEvals": np.array([[3000.0]]),
                "MaxFunctionEvaluations": np.array([[3000.0]]),
            }
        elif solver == "fminunc":
            defaults = {
                "Display": "final",
                "MaxIter": np.array([[400.0]]),
                "MaxIterations": np.array([[400.0]]),
            }
        elif solver == "fsolve":
            defaults = {"Algorithm": "trust-region-dogleg"}
        for k, v in defaults.items():
            if k.lower() not in explicit:
                updates[k] = v
        # the D7 fields themselves
        field_defaults = {}
        if solver in ("fmincon", "fminimax", "fgoalattain",
                      "fseminf"):
            field_defaults["ConstraintTolerance"] = \
                np.array([[1e-6]])
            field_defaults["TolCon"] = np.array([[1e-6]])
        if solver in ("fmincon", "fminunc", "fminimax",
                      "fgoalattain", "fseminf"):
            field_defaults["OptimalityTolerance"] = \
                np.array([[1e-6]])
        if solver in FD_SOLVERS:
            field_defaults["FiniteDifferenceType"] = "forward"
        for f in NEW_FIELDS:
            if f in new_vals:
                updates[f] = new_vals[f]
            elif old is not None \
                    and nonempty(field_of(old, f)):
                updates[f] = field_of(old, f)
            elif f in field_defaults:
                updates[f] = field_defaults[f]
            elif field_of(base, f) is None:
                updates[f] = np.empty((0, 0))
        # TolCon and ConstraintTolerance are one option
        if "ConstraintTolerance" in new_vals \
                and "TolCon" not in new_vals:
            updates["TolCon"] = new_vals["ConstraintTolerance"]
        if "TolCon" in new_vals \
                and "ConstraintTolerance" not in new_vals:
            updates["ConstraintTolerance"] = new_vals["TolCon"]
        return struct_rebuild(base, updates)

    def build_options(it, name, solver, old, pairs):
        new_vals, kept = split_new_pairs(name, pairs)
        for k, v in kept:
            if k.strip().lower() == "algorithm":
                validate_algorithm(name, solver, text_of(v)
                                   if text_of(v) is not None
                                   else v)
        kept_flat = [x for pair in kept for x in pair]
        if solver in NEW_SOLVERS:
            proxy, overrides = NEW_SOLVERS[solver]
            base = call_orig("optimoptions", it, [proxy], 1)[0]
            base = struct_rebuild(base, overrides)
        else:
            base = call_orig("optimoptions", it, [solver], 1)[0]
        base = overlay_old(base, old, solver)
        if kept_flat:
            base = call_orig("optimoptions", it,
                             [base] + kept_flat, 1)[0]
        return finish_options(name, base, solver, old, pairs,
                              new_vals)

    def optimoptions(it, a):
        a = list(a)
        if not a:
            return ORIG["optimoptions"](it, a)
        solver = text_of(a[0])
        if solver is None:
            solver = getattr(a[0], "name", None)
        if solver is not None:
            solver = solver.strip().lower()
            if solver not in CORE_SOLVERS \
                    and solver not in NEW_SOLVERS:
                return ORIG["optimoptions"](it, a)  # its error
            rest = a[1:]
            old = None
            if rest and isinstance(rest[0], StructArray):
                old, rest = rest[0], rest[1:]
            pairs = parse_pairs("optimoptions", rest)
            return multi_out(it, [build_options(
                it, "optimoptions", solver, old, pairs)])
        if isinstance(a[0], StructArray):
            old = a[0]
            pairs = parse_pairs("optimoptions", a[1:])
            new_vals, kept = split_new_pairs("optimoptions",
                                             pairs)
            kept_flat = [x for pair in kept for x in pair]
            base = call_orig(
                "optimoptions", it,
                [strip_new(old)] + kept_flat, 1)[0]
            return multi_out(it, [finish_options(
                "optimoptions", base, None, old, pairs,
                new_vals)])
        return ORIG["optimoptions"](it, a)

    def optimset(it, a):
        a = list(a)
        solver = None
        if a:
            solver = text_of(a[0])
            if solver is None:
                solver = getattr(a[0], "name", None)
        if solver is not None and (
                len(a) == 1 or len(a) % 2 == 1):
            solver = solver.strip().lower()
            if solver in CORE_SOLVERS or solver in NEW_SOLVERS:
                pairs = parse_pairs("optimset", a[1:])
                return multi_out(it, [build_options(
                    it, "optimset", solver, None, pairs)])
            if solver == "fzero" and len(a) == 1:
                base = call_orig("optimset", it, a, 1)[0]
                return multi_out(it, [finish_options(
                    "optimset", base, solver, None, [], {})])
            if len(a) == 1:
                return ORIG["optimset"](it, a)  # its error
        # generic forms: optimset(), optimset(pairs),
        # optimset(old, pairs) -- delegate, adding D7 fields
        old = a[0] if a and isinstance(a[0], StructArray) \
            else None
        rest = a[1:] if old is not None else a
        pairs = parse_pairs("optimset", rest)
        new_vals, kept = split_new_pairs("optimset", pairs)
        kept_flat = [x for pair in kept for x in pair]
        args = ([strip_new(old)] if old is not None else []) \
            + kept_flat
        base = call_orig("optimset", it, args, 1)[0]
        return multi_out(it, [finish_options(
            "optimset", base, None, old, pairs, new_vals)])

    # ------------------------------------------------ D8 optimget
    KNOWN_OPTIONS = {
        "tolx", "tolfun", "display", "maxiter", "maxfunevals",
        "algorithm", "funvalcheck", "meshtolerance", "maxnodes",
        "maxtime", "populationsize", "maxgenerations",
        "swarmsize", "steptolerance", "functiontolerance",
        "maxiterations", "maxfunctionevaluations",
        "specifyobjectivegradient", "specifyconstraintgradient",
        "constrainttolerance", "optimalitytolerance",
        "finitedifferencetype", "tolcon", "typicalx",
        "finitedifferencestepsize", "checkgradients",
        "honorbounds", "scaleproblem", "useparallel",
        "nodeselection", "branchingrule", "cutgeneration",
        "heuristics", "integertolerance",
        "relativegaptolerance", "absolutegaptolerance",
        "objectivecutoff", "rootlpalgorithm", "lppreprocess",
        "maxsimulations", "outputfcn", "plotfcn",
    }

    def optimget(it, a):
        if len(a) < 2:
            err("optimget", "دست‌کم دو ورودی می‌خواهد: "
                            "v = optimget(options, 'TolX', "
                            "default)")
        opts, name = a[0], text_of(a[1])
        if name is None:
            err("optimget", "نام گزینه رشته است")
        default = a[2] if len(a) > 2 else np.empty((0, 0))
        if isinstance(opts, StructArray) and opts.size == 1:
            for f in opts.fields:
                if f.lower() == name.strip().lower():
                    v = opts.data[0][0][f]
                    return multi_out(
                        it, [default if is_empty(v) else v])
        elif nonempty(opts):
            err("optimget", "options ساختار optimset است")
        if name.strip().lower() not in KNOWN_OPTIONS:
            err("optimget", f"گزینهٔ ناشناخته {name!r}")
        return multi_out(it, [default])

    # ------------------------------------------------ registration
    def entry(name, fn, note=None, arity=None):
        help_text = HELP.get(name, name)
        if note:
            help_text = help_text + "\n" + note
        return (fn, help_text,
                arity if arity is not None
                else ARITY.get(name, (-1, 1)),
                CATEGORY.get(name, "بهینه‌سازی"))

    out = {
        "fminunc": entry(
            "fminunc", fminunc,
            "خروجی ششم هسین در جواب است (وارون تقریب BFGS) و "
            "output.stepsize طول گام شبه‌نیوتن پایانی است؛ "
            "صورت ساختار مسئله fminunc(problem) هم می‌شود."),
        "fminimax": entry(
            "fminimax", fminimax,
            "[x, fval, maxfval, exitflag, output, lambda] = "
            "fminimax(fun, x0, A, b, Aeq, beq, lb, ub, "
            "nonlcon, options)؛ lambda ضریب‌های KKT قیدهاست "
            "و صورت fminimax(problem) هم می‌شود.",
            arity=(-1, 6)),
        "intlinprog": entry(
            "intlinprog", intlinprog,
            "output فیلدهای relativegap و absolutegap و "
            "numfeaspoints و numnodes و constrviolation و "
            "message دارد؛ صورت intlinprog(problem) هم می‌شود."),
        "coneprog": entry(
            "coneprog", coneprog,
            "lambda.soc ضریب دوگان مخروط از ایستایی KKT است؛ "
            "صورت coneprog(problem) هم می‌شود."),
        "createOptimProblem": entry(
            "createOptimProblem", create_optim_problem,
            "برای fminimax و fgoalattain و coneprog و fseminf "
            "هم ساختار مسئله می‌سازد."),
        "optimoptions": entry(
            "optimoptions", optimoptions,
            "پیش‌فرض‌های مستند: fmincon با Algorithm برابر "
            "'interior-point' و Display برابر 'final' و "
            "MaxFunctionEvaluations برابر 3000 و "
            "ConstraintTolerance و OptimalityTolerance برابر "
            "1e-6؛ fminunc با Display برابر 'final' و "
            "MaxIterations برابر 400؛ fsolve با Algorithm "
            "برابر 'trust-region-dogleg'. صورت‌های "
            "optimoptions(@solver) و "
            "optimoptions(solver, oldoptions) و حل‌گرهای "
            "lsqlin و fgoalattain و coneprog و fseminf و "
            "گزینهٔ FiniteDifferenceType هم می‌شود و مقدار "
            "ناشناختهٔ Algorithm خطا می‌دهد."),
        "optimset": entry(
            "optimset", optimset,
            "فیلدهای TolCon و ConstraintTolerance و "
            "OptimalityTolerance و FiniteDifferenceType "
            "خواندنی‌اند و پیش‌فرض حل‌گر با قرارداد مستند "
            "یکی است."),
        "optimget": entry(
            "optimget", optimget,
            "نام گزینهٔ ناشناخته خطا می‌دهد."),
    }
    for name in ("fmincon", "lsqnonlin", "lsqcurvefit",
                 "fgoalattain", "linprog", "quadprog",
                 "bintprog", "lsqnonneg", "lsqlin",
                 "patternsearch", "ga", "particleswarm",
                 "simulannealbnd", "gamultiobj", "fsolve",
                 "fzero", "fminsearch", "fminbnd"):
        if name in ORIG:
            out[name] = entry(name, make_solver(name))
    return out
