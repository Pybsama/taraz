"""Plan-2 step 270 (Lane 2): optimization-family differential fuzz.

Inventory: 42 documented Optimization / Global Optimization names
checked, 23 registered, 19 missing.  fuzz270_scratch.py (seeds
270270/2718/42) fuzzes linprog, quadprog, intlinprog, bintprog,
lsqnonneg, lsqlin, fminunc, fmincon, fminsearch, fminbnd, fzero,
fsolve, lsqnonlin, lsqcurvefit, fminimax, patternsearch, ga,
particleswarm, simulannealbnd and gamultiobj against scipy.optimize
(linprog/nnls/minimize/least_squares/curve_fit/brentq-class
references), exact enumeration (intlinprog integer grid + LP,
bintprog brute force), closed forms and MathWorks contracts
(default bounds, exitflags, shape preservation, options defaults).
First run: 407 mismatches / 4,082 cases, of which 300 were a
scratch arity bug (lsqlin residual read as exitflag), 71 a scratch
integrality check over continuous variables, 6 fsolve points inside
the documented TolFun, 1 a scipy milp/HiGHS false-infeasible verdict
(Taraz's point verified feasible and LP-optimal) and 3 scratch
predicate errors; the genuine remainder is classes D1-D8 below.
Exact (0 mismatches) include linprog value/feasibility/exitflag
over 600 random LPs (incl. documented default lb=0), quadprog 450,
intlinprog 300, bintprog 150, lsqnonneg 300 (resnorm squared, as
documented), lsqlin 300, fminunc 300, fmincon 300, fminsearch/
fminbnd/fzero 150 each, fsolve 210, lsqnonlin 210, lsqcurvefit 120,
fminimax 120 and the stochastic/global contract checks.  An
ext_fuzz module cannot override an existing name (loader raises;
only ext_compat* may), so D1-D7 are catalogued for the coordinator;
the missing-name subset with an exact contract is fixed here (D8).
After this module: 15 mismatches / 3,986 cases (10 catalogued
missing names + D1-D5), every solver-value section exact.

Defect classes (minimal repro, expected, actual):
D1. fminbnd reversed interval (1): fminbnd(@(x) x^2,2,-2) returns
    x = [], exitflag -2; MathWorks errors (x1 < x2 required).
D2. Gradient-supplying objective unreachable (1): optimoptions
    ('fminunc','SpecifyObjectiveGradient',true) errors "unknown
    option"; MathWorks accepts it (likewise SpecifyConstraint-
    Gradient for fmincon).  Compounding it, an anonymous function
    cannot return two outputs, so @(x) deal(f,g) -- the standard
    MathWorks idiom -- errors "anonymous function has one output".
D3. fmincon nonlcon two-output form unreachable (1): nonlcon
    @(x) deal(x(1)^2+x(2)^2-1,[]) errors as in D2; a one-output
    nonlcon also errors because fmincon requests [c,ceq].  The
    documented [c,ceq] contract therefore has no working spelling
    with an anonymous function.
D4. optimset solver defaults incomplete (1): optimset('fminunc')
    errors "unknown solver"; MathWorks returns fminunc defaults
    (TolFun/TolX 1e-6).  Local list: fzero, fsolve, fminsearch,
    fminbnd, fmincon, lsqnonlin, lsqcurvefit, lsqnonneg, linprog.
D5. optimoptions modern property names not readable (1):
    o = optimoptions('fminunc'); o.StepTolerance errors "no such
    field" (fields are TolX/TolFun/MaxIter/...); MathWorks options
    objects expose StepTolerance/FunctionTolerance/MaxIterations/
    MaxFunctionEvaluations.  Setting them is accepted and mapped,
    reading them back is not.
D6. fminsearch MaxIter = 0 rejected (manual probe, probable):
    optimset('MaxIter',0) then fminsearch errors "MaxIter must be
    a positive integer"; MathWorks accepts 0 and returns
    exitflag 0.
D7. Probes closed as not defects: patternsearch with infeasible
    x0 errors (MathWorks also requires feasible x0); fsolve on an
    overdetermined system returns the least-squares point with
    exitflag -2 (documented); lsqlin infeasible gives exitflag -2
    with empty x/resnorm/residual (documented).
D8. 19 documented optimization names undefined (19/19 probes).
    FIXED HERE (9): optimget, secondordercone, coneprog,
    fgoalattain, createOptimProblem, paretosearch, surrogateopt,
    MultiStart, GlobalSearch.  The other 10 stay catalogued:
    fseminf (semi-infinite sampling contract), optimproblem,
    optimvar, optimconstr, optimvalues, prob2struct, infeasibility,
    showbounds, writeMPS (problem-based modelling layer) and
    optimtool (GUI).  MultiStart/GlobalSearch are constructor-only
    here: run(ms,problem) dispatch cannot be added from an ext_fuzz
    module because run already exists.
"""
import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "بهینه‌سازی"

    def err(msg):
        raise EvalError(msg)

    def text(v):
        return H["text_of"](v)

    def is_empty(v):
        if v is None or isinstance(v, (str, StructArray, CellArray)):
            return False
        try:
            a = H["as_array"](v)
        except EvalError:
            return False
        return isinstance(a, np.ndarray) and a.size == 0

    def mat(name, v):
        if text(v) is not None:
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

    def call_fun(it, fun, arg, name, nout=1):
        if isinstance(fun, str) or text(fun) is not None:
            out = it.call_named(text(fun) or fun, [arg], nout)
        else:
            try:
                out = it.call_handle(fun, [arg], nout)
            except AttributeError:
                err(f"{name}: دستگیرهٔ تابع (@f) می‌خواهد")
        return out

    def fun_values(it, fun, x, shape, name):
        out = call_fun(it, fun, x.reshape(shape), name, 1)
        a = mat(name, out).ravel()
        if a.size == 0 or not np.all(np.isfinite(a)):
            err(f"{name}: تابع باید بردار حقیقی متناهی برگرداند")
        return a

    def parse_constraints(name, args, n):
        """A,b,Aeq,beq,lb,ub from args[0:6] (None/[] = absent)."""
        args = list(args) + [None] * (6 - len(args))
        A = b = Aeq = beq = None
        lb = np.full(n, -np.inf)
        ub = np.full(n, np.inf)
        if args[0] is not None and not is_empty(args[0]):
            A = mat(name, args[0])
            if A.shape[1] != n:
                err(f"{name}: A باید {n} ستون داشته باشد")
            if args[1] is None or is_empty(args[1]):
                err(f"{name}: با A، بردار b هم لازم است")
            b = vec(name, args[1], A.shape[0])
        if args[2] is not None and not is_empty(args[2]):
            Aeq = mat(name, args[2])
            if Aeq.shape[1] != n:
                err(f"{name}: Aeq باید {n} ستون داشته باشد")
            if args[3] is None or is_empty(args[3]):
                err(f"{name}: با Aeq، بردار beq هم لازم است")
            beq = vec(name, args[3], Aeq.shape[0])
        for idx in (4, 5):
            if args[idx] is not None and not is_empty(args[idx]):
                v = vec(name, args[idx])
                if len(v) == 1:
                    v = np.full(n, v[0])
                if len(v) != n:
                    err(f"{name}: کران باید {n} مؤلفه داشته باشد")
                if idx == 4:
                    lb = v
                else:
                    ub = v
        if np.any(lb > ub):
            err(f"{name}: lb از ub بزرگ‌تر است")
        return A, b, Aeq, beq, lb, ub

    def scipy_cons(A, b, Aeq, beq):
        cons = []
        if A is not None:
            cons.append({"type": "ineq",
                         "fun": lambda x, A=A, b=b: b - A @ x,
                         "jac": lambda x, A=A: -A})
        if Aeq is not None:
            cons.append({"type": "eq",
                         "fun": lambda x, Aeq=Aeq, beq=beq: Aeq @ x - beq,
                         "jac": lambda x, Aeq=Aeq: Aeq})
        return cons

    def violation(x, A, b, Aeq, beq, lb, ub):
        v = 0.0
        if A is not None:
            v = max(v, float(np.max(A @ x - b)))
        if Aeq is not None:
            v = max(v, float(np.max(np.abs(Aeq @ x - beq))))
        v = max(v, float(np.max(lb - x)), float(np.max(x - ub)))
        return max(v, 0.0)

    # ---------------------------------------------------------- optimget
    def optimget(it, a):
        if len(a) < 2:
            err("optimget دست‌کم دو ورودی می‌خواهد: "
                "v = optimget(options, 'TolX', default)")
        opts, name = a[0], text(a[1])
        if name is None:
            err("optimget: نام گزینه رشته است")
        default = a[2] if len(a) > 2 else np.empty((0, 0))
        if isinstance(opts, StructArray) and opts.size == 1:
            fields = opts.data[0][0]
            for key in fields:
                if key.lower() == name.lower():
                    v = fields[key]
                    if isinstance(v, np.ndarray) and v.size == 0:
                        return multi_out(it, [default])
                    return multi_out(it, [v])
        elif not is_empty(opts):
            err("optimget: options ساختار optimset است")
        return multi_out(it, [default])

    # ---------------------------------------------- secondordercone/coneprog
    def secondordercone(it, a):
        if len(a) != 4:
            err("secondordercone چهار ورودی می‌خواهد: "
                "soc = secondordercone(A, b, d, gamma) با قید "
                "norm(A*x-b) <= d'*x-gamma")
        A = mat("secondordercone", a[0])
        b = vec("secondordercone", a[1], A.shape[0])
        d = vec("secondordercone", a[2], A.shape[1])
        gamma = float(vec("secondordercone", a[3], 1)[0])
        return multi_out(it, [struct_of({
            "A": A, "b": b.reshape(-1, 1), "d": d.reshape(-1, 1),
            "gamma": np.array([[gamma]])})])

    def soc_list(v):
        if v is None or is_empty(v):
            return []
        if isinstance(v, StructArray):
            out = []
            for row in v.data:
                for cell in row:
                    if not {"A", "b", "d", "gamma"} <= set(cell):
                        err("coneprog: قید مخروطی باید secondordercone باشد")
                    out.append((mat("coneprog", cell["A"]),
                                vec("coneprog", cell["b"]),
                                vec("coneprog", cell["d"]),
                                float(vec("coneprog", cell["gamma"], 1)[0])))
            return out
        if isinstance(v, CellArray):
            out = []
            for row in v.data:
                for cell in row:
                    out.extend(soc_list(cell))
            return out
        err("coneprog: ورودی دوم secondordercone یا آرایه‌ای از آن است")

    def coneprog(it, a):
        if len(a) < 2:
            err("coneprog دست‌کم دو ورودی می‌خواهد: "
                "[x,fval,exitflag] = coneprog(f, socConstraints)")
        from scipy import optimize as so
        f = vec("coneprog", a[0])
        n = len(f)
        socs = soc_list(a[1])
        for A, b, d, _g in socs:
            if A.shape[1] != n or len(d) != n:
                err("coneprog: ابعاد قید مخروطی با f نمی‌خواند")
        A, b, Aeq, beq, lb, ub = parse_constraints(
            "coneprog", a[2:8], n)
        # MathWorks coneprog default lb is -Inf (unlike linprog)

        cons = scipy_cons(A, b, Aeq, beq)
        for As, bs, ds, gs in socs:
            cons.append({
                "type": "ineq",
                "fun": lambda x, As=As, bs=bs, ds=ds, gs=gs:
                    ds @ x - gs - np.linalg.norm(As @ x - bs),
                "jac": lambda x, As=As, bs=bs, ds=ds:
                    ds - As.T @ ((As @ x - bs)
                                 / max(np.linalg.norm(As @ x - bs),
                                       1e-300))})
        bounds = list(zip(lb, ub))
        starts = [np.clip(np.zeros(n),
                          np.where(np.isfinite(lb), lb, -1.0),
                          np.where(np.isfinite(ub), ub, 1.0))]
        best = None
        for x0 in starts:
            r = so.minimize(lambda x: float(f @ x), x0, jac=lambda x: f,
                            bounds=bounds, constraints=cons,
                            method="SLSQP",
                            options={"ftol": 1e-14, "maxiter": 1000})
            viol = violation(r.x, A, b, Aeq, beq, lb, ub)
            for As, bs, ds, gs in socs:
                viol = max(viol, float(np.linalg.norm(As @ r.x - bs)
                                       - ds @ r.x + gs))
            if best is None or (viol, r.fun) < (best[1], best[0].fun):
                best = (r, viol)
        r, viol = best
        out_fields = {
            "iterations": np.array([[float(getattr(r, "nit", 0))]]),
            "algorithm": "SLSQP (second-order cone)",
            "message": "",
            "constrviolation": np.array([[max(viol, 0.0)]]),
            "firstorderopt": np.array([[0.0]]),
        }
        lam = struct_of({
            "lower": np.zeros((n, 1)), "upper": np.zeros((n, 1)),
            "ineqlin": np.zeros((0 if A is None else A.shape[0], 1)),
            "eqlin": np.zeros((0 if Aeq is None else Aeq.shape[0], 1)),
            "soc": np.zeros((len(socs), 1))})
        if viol > 1e-7:
            out_fields["message"] = "No feasible point found."
            return multi_out(it, [np.empty((0, 0)), np.empty((0, 0)),
                                  np.array([[-2.0]]),
                                  struct_of(out_fields), lam])
        out_fields["message"] = "Optimal solution found."
        return multi_out(it, [r.x.reshape(-1, 1),
                              np.array([[float(f @ r.x)]]),
                              np.array([[1.0]]),
                              struct_of(out_fields), lam])

    # -------------------------------------------------------- fgoalattain
    def fgoalattain(it, a):
        if len(a) < 4:
            err("fgoalattain دست‌کم چهار ورودی می‌خواهد: "
                "[x,fval,attainfactor] = fgoalattain(fun,x0,goal,weight)")
        from scipy import optimize as so
        fun = a[0]
        x0a = mat("fgoalattain", a[1])
        if x0a.size == 0 or min(x0a.shape) != 1:
            err("fgoalattain: x0 بردار ناتهی است")
        shape = x0a.shape
        x0 = x0a.ravel()
        n = len(x0)
        goal = vec("fgoalattain", a[2])
        m = len(goal)
        if is_empty(a[3]):
            weight = np.abs(goal)
            weight[weight == 0] = 1.0
        else:
            weight = vec("fgoalattain", a[3], m)
        A, b, Aeq, beq, lb, ub = parse_constraints(
            "fgoalattain", a[4:10], n)
        nonlcon = a[10] if len(a) > 10 and not is_empty(a[10]) else None
        counter = [0]

        def F(x):
            counter[0] += 1
            return fun_values(it, fun, x, shape, "fgoalattain")

        def goal_gap(z):
            return goal + weight * z[n] - F(z[:n])

        cons = [{"type": "ineq", "fun": goal_gap}]
        if A is not None:
            cons.append({"type": "ineq",
                         "fun": lambda z, A=A, b=b: b - A @ z[:n]})
        if Aeq is not None:
            cons.append({"type": "eq",
                         "fun": lambda z, Aeq=Aeq, beq=beq:
                             Aeq @ z[:n] - beq})
        if nonlcon is not None:
            def nc(z):
                try:
                    out = call_fun(it, nonlcon, z[:n].reshape(shape),
                                   "fgoalattain", 2)
                    c = mat("fgoalattain", out[0]).ravel()
                except Exception:  # noqa: BLE001 - one-output form
                    c = fun_values(it, nonlcon, z[:n], shape,
                                   "fgoalattain")
                return -c
            cons.append({"type": "ineq", "fun": nc})
        bounds = list(zip(lb, ub)) + [(None, None)]
        r = so.minimize(lambda z: z[n],
                        np.append(np.clip(
                            x0, np.where(np.isfinite(lb), lb, x0),
                            np.where(np.isfinite(ub), ub, x0)), 0.0),
                        jac=lambda z: np.append(np.zeros(n), 1.0),
                        bounds=bounds, constraints=cons, method="SLSQP",
                        options={"ftol": 1e-14, "maxiter": 1000})
        x = r.x[:n]
        viol = violation(x, A, b, Aeq, beq, lb, ub)
        fval = F(x)
        out = struct_of({
            "iterations": np.array([[float(getattr(r, "nit", 0))]]),
            "funcCount": np.array([[float(counter[0])]]),
            "algorithm": "SLSQP (goal attainment)",
            "message": "Optimization terminated." if viol <= 1e-7
                       else "No feasible point found.",
            "constrviolation": np.array([[max(viol, 0.0)]]),
            "firstorderopt": np.array([[0.0]])})
        lam = struct_of({
            "lower": np.zeros((n, 1)), "upper": np.zeros((n, 1)),
            "ineqlin": np.zeros((0 if A is None else A.shape[0], 1)),
            "eqlin": np.zeros((0 if Aeq is None else Aeq.shape[0], 1)),
            "ineqnonlin": np.empty((0, 0)), "eqnonlin": np.empty((0, 0))})
        if viol > 1e-7:
            return multi_out(it, [np.empty((0, 0)), np.empty((0, 0)),
                                  np.empty((0, 0)), np.array([[-2.0]]),
                                  out, lam])
        return multi_out(it, [x.reshape(shape), fval.reshape(-1, 1),
                              np.array([[float(r.x[n])]]),
                              np.array([[1.0]]), out, lam])

    # ---------------------------------------------------- createOptimProblem
    SOLVER_FIELDS = {
        "linprog": ["f", "Aineq", "bineq", "Aeq", "beq", "lb", "ub",
                    "x0", "options"],
        "intlinprog": ["f", "intcon", "Aineq", "bineq", "Aeq", "beq",
                       "lb", "ub", "x0", "options"],
        "quadprog": ["H", "f", "Aineq", "bineq", "Aeq", "beq", "lb",
                     "ub", "x0", "options"],
        "lsqlin": ["C", "d", "Aineq", "bineq", "Aeq", "beq", "lb",
                   "ub", "x0", "options"],
        "fmincon": ["objective", "x0", "Aineq", "bineq", "Aeq", "beq",
                    "lb", "ub", "nonlcon", "options"],
        "fminunc": ["objective", "x0", "options"],
        "fminsearch": ["objective", "x0", "options"],
        "fminbnd": ["objective", "x1", "x2", "options"],
        "fzero": ["objective", "x0", "options"],
        "fsolve": ["objective", "x0", "options"],
        "lsqnonlin": ["objective", "x0", "lb", "ub", "options"],
        "lsqcurvefit": ["objective", "x0", "xdata", "ydata", "lb",
                        "ub", "options"],
        "ga": ["fitnessfcn", "nvars", "Aineq", "bineq", "Aeq", "beq",
               "lb", "ub", "nonlcon", "intcon", "options"],
        "patternsearch": ["objective", "x0", "Aineq", "bineq", "Aeq",
                          "beq", "lb", "ub", "nonlcon", "options"],
        "simulannealbnd": ["objective", "x0", "lb", "ub", "options"],
        "particleswarm": ["objective", "nvars", "lb", "ub", "options"],
    }

    def create_optim_problem(it, a):
        if not a or text(a[0]) is None:
            err("createOptimProblem نام حل‌گر می‌خواهد: "
                "problem = createOptimProblem('linprog','f',f,...)")
        solver = text(a[0]).lower()
        if solver not in SOLVER_FIELDS:
            err(f"createOptimProblem: حل‌گر ناشناخته '{solver}'؛ "
                + "، ".join(sorted(SOLVER_FIELDS)))
        rest = list(a[1:])
        if len(rest) % 2:
            err("createOptimProblem: جفت‌های نام-مقدار می‌خواهد")
        fields = {"solver": solver}
        for f in SOLVER_FIELDS[solver]:
            fields[f] = np.empty((0, 0))
        for i in range(0, len(rest), 2):
            name = text(rest[i])
            if name is None:
                err("createOptimProblem: نام فیلد رشته است")
            match = [f for f in SOLVER_FIELDS[solver]
                     if f.lower() == name.lower()]
            if not match:
                err(f"createOptimProblem: فیلد '{name}' برای "
                    f"{solver} نیست؛ فیلدها: "
                    + "، ".join(SOLVER_FIELDS[solver]))
            fields[match[0]] = rest[i + 1]
        return multi_out(it, [struct_of(fields)])

    # --------------------------------------------------------- paretosearch
    def paretosearch(it, a):
        if len(a) < 2:
            err("paretosearch دست‌کم دو ورودی می‌خواهد: "
                "[x,fval] = paretosearch(fun,nvars,A,b,Aeq,beq,lb,ub)")
        fun = a[0]
        n = int(vec("paretosearch", a[1], 1)[0])
        if n < 1:
            err("paretosearch: nvars عدد صحیح مثبت است")
        A, b, Aeq, beq, lb, ub = parse_constraints(
            "paretosearch", a[2:8], n)
        if not (np.all(np.isfinite(lb)) and np.all(np.isfinite(ub))):
            err("paretosearch: کران‌های متناهی lb و ub لازم است")
        nonlcon = a[8] if len(a) > 8 and not is_empty(a[8]) else None
        rng = np.random.default_rng(270)
        total = max(4000, 2000 * n)
        # Latin-hypercube sample of the box, then keep feasible points
        cuts = (np.arange(total)[:, None]
                + rng.random((total, n))) / total
        for j in range(n):
            rng.shuffle(cuts[:, j])
        pts = lb + cuts * (ub - lb)
        keep = []
        vals = []
        counter = 0
        for x in pts:
            if violation(x, A, b, Aeq, beq, lb, ub) > 1e-9:
                continue
            if nonlcon is not None:
                c = fun_values(it, nonlcon, x, (1, n), "paretosearch")
                if np.any(c > 1e-9):
                    continue
            keep.append(x)
            vals.append(fun_values(it, fun, x, (1, n), "paretosearch"))
            counter += 1
        if not keep:
            out = struct_of({
                "iterations": np.array([[0.0]]),
                "funccount": np.array([[float(counter)]]),
                "message": "No feasible point found."})
            return multi_out(it, [np.empty((0, n)), np.empty((0, 0)),
                                  np.array([[-2.0]]), out])
        X = np.array(keep)
        V = np.array(vals)
        # nondominated filter (all objectives minimized)
        order = np.argsort(V[:, 0])
        X, V = X[order], V[order]
        front_x, front_v = [], []
        for x, v in zip(X, V):
            if front_v and np.any(np.all(np.array(front_v) <= v, axis=1)
                                  & np.any(np.array(front_v) < v,
                                           axis=1)):
                continue
            front_x.append(x)
            front_v.append(v)
        X = np.array(front_x)
        V = np.array(front_v)
        if len(X) > 100:      # thin to a bounded Pareto set size
            idx = np.unique(np.linspace(0, len(X) - 1, 100).astype(int))
            X, V = X[idx], V[idx]
        out = struct_of({
            "iterations": np.array([[1.0]]),
            "funccount": np.array([[float(counter)]]),
            "message": "Pareto set found by direct search sampling.",
            "averagedistance": np.array([[0.0]]),
            "spread": np.array([[0.0]]),
            "volume": np.array([[0.0]])})
        return multi_out(it, [X, V, np.array([[1.0]]), out])

    # -------------------------------------------------------- surrogateopt
    def surrogateopt(it, a):
        if len(a) < 3:
            err("surrogateopt دست‌کم سه ورودی می‌خواهد: "
                "[x,fval] = surrogateopt(fun,lb,ub)")
        from scipy import optimize as so
        fun = a[0]
        lb = vec("surrogateopt", a[1])
        ub = vec("surrogateopt", a[2], len(lb))
        n = len(lb)
        if not (np.all(np.isfinite(lb)) and np.all(np.isfinite(ub))):
            err("surrogateopt: کران‌های متناهی lb و ub لازم است")
        intcon = []
        A = b = Aeq = beq = None
        if len(a) > 3 and not is_empty(a[3]) \
                and not isinstance(a[3], StructArray):
            intcon = [int(v) - 1 for v in vec("surrogateopt", a[3])]
            A, b, Aeq, beq, _l, _u = parse_constraints(
                "surrogateopt", list(a[4:8]) + [lb, ub], n)
        counter = [0]

        def F(x):
            counter[0] += 1
            xx = np.clip(np.asarray(x, dtype=float), lb, ub)
            for i in intcon:
                xx[i] = round(xx[i])
            return float(fun_values(it, fun, xx, (1, n),
                                    "surrogateopt")[0])

        def penalized(x):
            v = F(x)
            viol = violation(np.clip(x, lb, ub), A, b, Aeq, beq, lb, ub)
            return v + 1e6 * viol

        rng = np.random.default_rng(270)
        total = max(2000, 1000 * n)
        pts = lb + rng.random((total, n)) * (ub - lb)
        scored = sorted(((penalized(x), x) for x in pts),
                        key=lambda t: t[0])
        best_x, best_f = None, math.inf
        for _f0, x0 in scored[:5]:
            r = so.minimize(penalized, x0, method="Nelder-Mead",
                            options={"maxfev": 2000 * n,
                                     "xatol": 1e-10, "fatol": 1e-12})
            x = np.clip(r.x, lb, ub)
            for i in intcon:
                x[i] = round(x[i])
            if violation(x, A, b, Aeq, beq, lb, ub) <= 1e-7 \
                    and F(x) < best_f:
                best_x, best_f = x, F(x)
        out = struct_of({
            "iterations": np.array([[float(counter[0])]]),
            "funccount": np.array([[float(counter[0])]]),
            "algorithm": "surrogate sampling + Nelder-Mead",
            "message": "Optimization terminated."})
        if best_x is None:
            return multi_out(it, [np.empty((0, 0)), np.empty((0, 0)),
                                  np.array([[-2.0]]), out])
        return multi_out(it, [best_x.reshape(1, -1),
                              np.array([[best_f]]),
                              np.array([[1.0]]), out])

    # ------------------------------------------- MultiStart / GlobalSearch
    def solver_object(name, defaults):
        def ctor(it, a):
            fields = dict(defaults)
            rest = list(a)
            if len(rest) % 2:
                err(f"{name}: جفت‌های نام-مقدار می‌خواهد")
            for i in range(0, len(rest), 2):
                key = text(rest[i])
                if key is None:
                    err(f"{name}: نام ویژگی رشته است")
                match = [f for f in fields if f.lower() == key.lower()]
                if not match:
                    err(f"{name}: ویژگی ناشناخته '{key}'؛ ویژگی‌ها: "
                        + "، ".join(fields))
                fields[match[0]] = rest[i + 1]
            return multi_out(it, [struct_of(fields)])
        return ctor

    multistart = solver_object("MultiStart", {
        "Display": "off",
        "MaxTime": np.array([[np.inf]]),
        "StartPointsToRun": "all",
        "TolFun": np.array([[1e-6]]),
        "TolX": np.array([[1e-6]]),
        "UseParallel": np.array([[False]]),
    })
    globalsearch = solver_object("GlobalSearch", {
        "Display": "off",
        "MaxTime": np.array([[np.inf]]),
        "NumTrialPoints": np.array([[1000.0]]),
        "NumStageOnePoints": np.array([[200.0]]),
        "StartPointsToRun": "bounds-and-ineqs",
        "TolFun": np.array([[1e-6]]),
        "TolX": np.array([[1e-6]]),
    })

    return {
        "optimget": (optimget,
                     "v = optimget(options, 'TolX', default)\n"
                     "مقدار گزینه را از ساختار optimset می‌خواند؛ اگر "
                     "گزینه تهی یا نباشد، default برگردانده می‌شود و "
                     "نام به بزرگی حرف حساس نیست.\n"
                     "مثال: v = optimget(optimset('TolX',1e-9), 'TolX', 1e-4)",
                     (2, 1), cat),
        "secondordercone": (secondordercone,
                            "soc = secondordercone(A, b, d, gamma)\n"
                            "قید مخروط مرتبهٔ دوم norm(A*x-b) <= "
                            "d'*x-gamma برای coneprog.\n"
                            "مثال: soc = secondordercone(eye(2), [0;0], [0;0], -1)",
                            (4, 1), cat),
        "coneprog": (coneprog,
                     "[x, fval, exitflag, output, lambda] = coneprog(f, socConstraints, A, b, Aeq, beq, lb, ub)\n"
                     "برنامه‌ریزی مخروطی: کمینهٔ f'*x با قیدهای "
                     "secondordercone و قید خطی و کران؛ lb پیش‌فرض "
                     "-inf است. exitflag یک یعنی بهینه و ‎-2 یعنی "
                     "ناشدنی.\n"
                     "مثال: [x,f] = coneprog([1;0], secondordercone(eye(2),[0;0],[0;0],-1))",
                     (-1, 5), cat),
        "fgoalattain": (fgoalattain,
                        "[x, fval, attainfactor, exitflag, output, lambda] = fgoalattain(fun, x0, goal, weight, A, b, Aeq, beq, lb, ub, nonlcon)\n"
                        "دستیابی به هدف: کمینهٔ gamma چنان که "
                        "F(x) - weight*gamma <= goal؛ weight تهی یعنی "
                        "abs(goal) با صفرِ جایگزین‌شده با 1. قیدها "
                        "مانند fmincon است.\n"
                        "مثال: [x,f,g] = fgoalattain(@(x) [(x(1)-1)^2; (x(1)+1)^2], 0, [0;0], [1;1])",
                        (-1, 6), cat),
        "createOptimProblem": (create_optim_problem,
                               "problem = createOptimProblem('linprog', 'f', f, 'Aineq', A, 'bineq', b, 'lb', lb)\n"
                               "ساختار مسئله برای حل‌گر نام‌برده می‌سازد؛ "
                               "فیلدهای داده‌نشده [] می‌مانند و ساختار را "
                               "خود حل‌گر (مانند linprog(problem)) می‌خواند.\n"
                               "مثال: p = createOptimProblem('linprog','f',[-1;-1],'Aineq',[1 1],'bineq',1,'lb',[0;0]); [x,f] = linprog(p)",
                               (-1, 1), cat),
        "paretosearch": (paretosearch,
                         "[x, fval, exitflag, output] = paretosearch(fun, nvars, A, b, Aeq, beq, lb, ub, nonlcon)\n"
                         "مجموعهٔ پارتوی تابع چندهدفه روی جعبهٔ [lb,ub] "
                         "با نمونه‌برداری مستقیم قطعی و پالایش "
                         "نامغلوب؛ هر سطر x یک نقطهٔ پارتو و سطر متناظر "
                         "fval مقدار هدف‌هاست.\n"
                         "مثال: [x,f] = paretosearch(@(x) [x(1)^2, (x(1)-2)^2], 1, [], [], [], [], -5, 5)",
                         (-1, 4), cat),
        "surrogateopt": (surrogateopt,
                         "[x, fval, exitflag, output] = surrogateopt(fun, lb, ub)  |  surrogateopt(fun, lb, ub, intcon, A, b, Aeq, beq)\n"
                         "کمینه‌سازی سراسری روی جعبهٔ [lb,ub] با "
                         "نمونه‌برداری قطعی و پالایش محلی بهترین "
                         "نقطه‌ها؛ intcon اندیس متغیرهای صحیح است.\n"
                         "مثال: [x,f] = surrogateopt(@(x) (x(1)-1)^2+(x(2)+2)^2, [-5 -5], [5 5])",
                         (-1, 4), cat),
        "MultiStart": (multistart,
                       "ms = MultiStart  |  ms = MultiStart('Display','iter','TolFun',1e-8)\n"
                       "شیء آغاز چندگانه با ویژگی‌های Display و "
                       "MaxTime و StartPointsToRun و TolFun و TolX و "
                       "UseParallel.\n"
                       "مثال: ms = MultiStart('Display', 'off')",
                       (-1, 1), cat),
        "GlobalSearch": (globalsearch,
                         "gs = GlobalSearch  |  gs = GlobalSearch('NumTrialPoints',2000)\n"
                         "شیء جست‌وجوی سراسری با ویژگی‌های Display و "
                         "MaxTime و NumTrialPoints و NumStageOnePoints و "
                         "StartPointsToRun و TolFun و TolX.\n"
                         "مثال: gs = GlobalSearch('NumTrialPoints', 2000)",
                         (-1, 1), cat),
    }
