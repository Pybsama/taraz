"""Plan-2 step 389 (Lane 1): optimization defects D1-D4 of
fuzz386-fa.md (631/5898 elements mismatched before).  Each
defect checked against the documented MathWorks contract
catalogued there; forms already exact delegate to the captured
original (ext_compat317's wrappers where they exist).

- D1 lsqnonneg residual sign: MathWorks documents
  residual = d - C*x for lsqnonneg (the opposite of lsqlin,
  whose residual is C*x - d); Taraz returned C*x - d.  The
  third output is negated; x, resnorm, exitflag, output and
  lambda are untouched.  nnls is the documented alias with
  the same residual meaning, so it is negated too.
- D2 intlinprog fractional ub with empty A returned x = 0
  with exitflag 1 (536+83 fuzz elements with D1).  Root
  cause, isolated against SciPy directly: HiGHS via
  scipy.optimize.milp with presolve off (the core's setting,
  kept for an older wrong-optimum case) and no constraint
  rows returns 0 for a fractional bound, while the same
  problem with any constraint row, an integer bound, or
  presolve on is exact.  The fix here is exact arithmetic,
  not a solver switch: integer variables get their bounds
  tightened to ceil(lb)/floor(ub) before delegating, which
  changes no feasible integer point and leaves continuous
  bounds untouched.  An integer variable with no integer
  between its bounds delegates as an explicitly infeasible
  problem, so exitflag -2 and the output struct come from
  the original path.  The problem-struct form is expanded
  the same way ext_compat317 expands it.
- D3 optimoptions('gamultiobj'/'paretosearch'/
  'surrogateopt') errored "unknown solver".  Following the
  ext_compat317 NEW_SOLVERS pattern, each builds on a proxy
  global solver's struct (gamultiobj/surrogateopt on ga,
  paretosearch on patternsearch, so Display 'off' and
  MeshTolerance 1e-6 follow the house defaults) plus the
  solver's own documented fields (ParetoFraction 0.35 and
  CrossoverFraction 0.8 and MaxStallGenerations 50 are the
  core _GA_DEFAULTS values; PopulationSize 50 and
  FunctionTolerance 1e-6 likewise).  Name-value pairs are
  validated against the solver's documented option set,
  the @solver and optimoptions(solver, oldoptions, ...)
  forms work, and optimoptions(old, ...) preserves the
  extra fields.  gamultiobj itself rejects unknown option
  fields, so its wrapper strips the struct to the fields
  its option parser accepts: the documented workflow
  options = optimoptions('gamultiobj', ...);
  gamultiobj(..., options) runs.  paretosearch and
  surrogateopt already ignore an options argument.
- D4 bayesopt(fun, vars): the documented form with
  optimizableVariable vars.  The objective receives a
  one-row table whose columns are the variable names
  (categorical columns are categorical arrays, so
  t.c == 'blue' works); Range, Type real/integer/
  categorical, Transform 'log' (searched in log space) and
  Optimize false (fixed at the first Range value, in every
  trace row) are respected.  Options: MaxObjectiveEvaluations
  (default 30), NumSeedPoints (default 4),
  AcquisitionFunctionName (expected-improvement and its
  plus/per-second variants, lower-confidence-bound,
  probability-of-improvement), IsObjectiveDeterministic,
  ExplorationRatio, Verbose, PlotFcn/OutputFcn (accepted,
  not drawn), UseParallel (accepted, run serially),
  MaxTime, InitialX (table) and InitialObjective.
  XConstraintFcn, ConditionalVariableFcn and SaveFileName
  raise an explicit unsupported error instead of being
  silently ignored.  The result is a struct with the
  documented BayesianOptimization properties XAtMinObjective
  (table), MinObjective, XTrace (table), ObjectiveTrace,
  ObjectiveMinimumTrace, IndexOfMinimumTrace,
  NumObjectiveEvaluations, VariableDescriptions, Options
  and TotalElapsedTime.  The search is the phase-693 GP
  (RBF kernel, marginal-likelihood grid, Halton candidate
  pool) over the unit cube of the optimized variables,
  deterministic; decoded duplicates of integer/categorical
  points are not re-evaluated while unseen candidates
  remain.  The legacy Taraz form bayesopt(fun, lb, ub, ...)
  delegates unchanged.  No new builtin names.
"""
import math
import re
import time


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    TableArray = H["TableArray"]
    CategoricalArray = H["CategoricalArray"]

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

    def struct_rebuild(s, updates):
        fields = list(s.fields)
        row = dict(s.data[0][0])
        for k, v in updates.items():
            if k not in fields:
                fields.append(k)
            row[k] = v
        return StructArray(fields, [[row]])

    def entry(name, fn, note):
        help_text = HELP.get(name)
        help_text = help_text + "\n" + note if help_text else note
        return (fn, help_text, ARITY.get(name, (-1, 1)),
                CATEGORY.get(name, "بهینه‌سازی"))

    # ------------------------------------------------ D1 lsqnonneg
    def make_lsqnonneg(name):
        def run(it, a):
            outs = call_orig(name, it, a, 6)
            if len(outs) > 2 and isinstance(outs[2], np.ndarray):
                # documented residual = d - C*x; the core
                # returns C*x - d (the lsqlin convention)
                outs[2] = -outs[2]
            return multi_out(it, outs)
        return run

    # ------------------------------------------------ D2 intlinprog
    def expand_intlinprog_problem(a):
        """Positional args for intlinprog(problem), else None
        (delegate: the original raises its own error)."""
        if len(a) != 1 or not isinstance(a[0], StructArray):
            return None
        prob = a[0]
        if prob.size != 1:
            err("intlinprog", "ساختار مسئله اسکالر است")
        fields = {f.lower(): prob.data[0][0][f]
                  for f in prob.fields}
        if "solver" not in fields and "f" not in fields:
            return None
        solver = fields.get("solver")
        if isinstance(solver, str) and solver.strip():
            if solver.strip().lower() != "intlinprog":
                err("intlinprog",
                    "problem.solver باید 'intlinprog' باشد، نه "
                    f"{solver!r}")
        elif solver is not None and not is_empty(solver):
            err("intlinprog",
                "problem.solver نام حل‌گر است، مثل 'intlinprog'")
        if "f" not in fields:
            err("intlinprog", "ساختار مسئله فیلد f می‌خواهد")
        out = [fields.get(f.lower(), np.empty((0, 0))) for f in
               ("f", "intcon", "Aineq", "bineq", "Aeq", "beq",
                "lb", "ub", "x0", "options")]
        while len(out) > 1 and is_empty(out[-1]):
            out.pop()
        return out

    def parse_bound(v, n, default):
        """Bound vector, or None to delegate (the original
        validates and errors)."""
        if v is None or is_empty(v):
            return np.full(n, default)
        if text_of(v) is not None:
            return None
        try:
            vec = np.asarray(H["as_array"](v), dtype=float)
        except (EvalError, TypeError, ValueError):
            return None
        if vec.ndim != 2 or min(vec.shape) != 1 \
                or np.iscomplexobj(vec):
            return None
        vec = vec.ravel()
        if np.any(np.isnan(vec)):
            return None
        if len(vec) == 1:
            return np.full(n, vec[0])
        if len(vec) != n:
            return None
        return vec

    def intlinprog(it, a):
        a = list(a)
        expanded = expand_intlinprog_problem(a)
        if expanded is not None:
            a = expanded
        if len(a) < 2:
            return ORIG["intlinprog"](it, a)
        try:
            f = np.asarray(H["as_array"](a[0]), dtype=float)
        except (EvalError, TypeError, ValueError):
            return ORIG["intlinprog"](it, a)
        if f.ndim != 2 or min(f.shape) != 1 or f.size == 0 \
                or np.iscomplexobj(f):
            return ORIG["intlinprog"](it, a)
        n = f.size
        intcon_text = text_of(a[1])
        if intcon_text is not None:
            if intcon_text.strip().lower() != "all":
                return ORIG["intlinprog"](it, a)
            int_idx = list(range(n))
        elif is_empty(a[1]):
            int_idx = []
        else:
            try:
                raw = np.asarray(H["as_array"](a[1]),
                                 dtype=float).ravel()
            except (EvalError, TypeError, ValueError):
                return ORIG["intlinprog"](it, a)
            if np.any(raw != np.round(raw)) or np.any(raw < 1) \
                    or np.any(raw > n):
                return ORIG["intlinprog"](it, a)
            int_idx = sorted({int(v) - 1 for v in raw})
        if not int_idx:
            return ORIG["intlinprog"](it, a)
        padded = a + [np.empty((0, 0))] * max(0, 8 - len(a))
        lo = parse_bound(padded[6], n, 0.0)
        hi = parse_bound(padded[7], n, np.inf)
        if lo is None or hi is None or np.any(lo > hi):
            return ORIG["intlinprog"](it, a)
        new_lo, new_hi = lo.copy(), hi.copy()
        for i in int_idx:
            if np.isfinite(new_lo[i]):
                new_lo[i] = math.ceil(new_lo[i])
            if np.isfinite(new_hi[i]):
                new_hi[i] = math.floor(new_hi[i])
        if np.any(new_lo > new_hi):
            # no integer between the bounds: delegate an
            # explicitly infeasible problem (0*x <= -1) so
            # exitflag -2 and output come from the original
            args = list(padded)
            args[2] = np.zeros((1, n))
            args[3] = np.array([[-1.0]])
            args[4] = np.empty((0, 0))
            args[5] = np.empty((0, 0))
            args[6] = lo.reshape(-1, 1)
            args[7] = hi.reshape(-1, 1)
            return ORIG["intlinprog"](it, args)
        if np.array_equal(new_lo, lo) and np.array_equal(new_hi, hi):
            return ORIG["intlinprog"](it, a)
        args = list(padded)
        args[6] = new_lo.reshape(-1, 1)
        args[7] = new_hi.reshape(-1, 1)
        return ORIG["intlinprog"](it, args)

    # ------------------------------------------------ D3 optimoptions
    EMPTY = lambda: np.empty((0, 0))  # noqa: E731
    GLOBAL_SOLVERS = {
        "gamultiobj": {
            "proxy": "ga",
            "overrides": {"PopulationSize": np.array([[50.0]]),
                          "FunctionTolerance":
                          np.array([[1e-6]])},
            "extra": {
                "ParetoFraction": np.array([[0.35]]),
                "CrossoverFraction": np.array([[0.8]]),
                "MaxStallGenerations": np.array([[50.0]]),
                "HybridFcn": EMPTY(),
                "InitialPopulation": EMPTY(),
                "PlotFcn": EMPTY(),
                "OutputFcn": EMPTY(),
                "UseParallel": np.array([[False]]),
            },
            "allowed": {"populationsize", "paretofraction",
                        "crossoverfraction", "maxgenerations",
                        "maxstallgenerations",
                        "functiontolerance", "display",
                        "constrainttolerance", "hybridfcn",
                        "initialpopulation", "plotfcn",
                        "outputfcn", "useparallel"},
            "aliases": {"tolfun": "FunctionTolerance",
                        "generations": "MaxGenerations",
                        "stallgenlimit": "MaxStallGenerations"},
        },
        "paretosearch": {
            "proxy": "patternsearch",
            "overrides": {},
            "extra": {
                "ParetoSetSize": EMPTY(),
                "InitialPoints": EMPTY(),
                "PlotFcn": EMPTY(),
                "OutputFcn": EMPTY(),
                "UseParallel": np.array([[False]]),
            },
            "allowed": {"display", "maxiterations",
                        "maxfunctionevaluations",
                        "meshtolerance", "paretosetsize",
                        "initialpoints", "plotfcn", "outputfcn",
                        "useparallel"},
            "aliases": {},
        },
        "surrogateopt": {
            "proxy": "ga",
            "overrides": {},
            "extra": {
                "MinSurrogatePoints": EMPTY(),
                "MinSampleDistance": EMPTY(),
                "CheckpointFile": EMPTY(),
                "PlotFcn": EMPTY(),
                "OutputFcn": EMPTY(),
                "UseParallel": np.array([[False]]),
            },
            "allowed": {"display", "maxfunctionevaluations",
                        "minsurrogatepoints",
                        "minsampledistance", "checkpointfile",
                        "plotfcn", "outputfcn", "useparallel"},
            "aliases": {},
        },
    }
    ALL_EXTRA = {}
    for _spec in GLOBAL_SOLVERS.values():
        for _f in _spec["extra"]:
            ALL_EXTRA.setdefault(_f.lower(), _f)

    def parse_pairs(name, rest):
        if len(rest) % 2:
            err(name, "گزینه‌ها جفت نام-مقدارند")
        pairs = []
        for i in range(0, len(rest), 2):
            k = text_of(rest[i])
            if k is None:
                err(name, "نام گزینه رشته است")
            pairs.append((k.strip(), rest[i + 1]))
        return pairs

    def build_global_options(it, solver, old, pairs):
        spec = GLOBAL_SOLVERS[solver]
        extra = dict(spec["extra"])
        base_pairs = []
        for k, v in pairs:
            canon = spec["aliases"].get(k.lower())
            if canon is None:
                if k.lower() not in spec["allowed"]:
                    err("optimoptions",
                        f"گزینهٔ ناشناخته {k!r} برای {solver}؛ "
                        "گزینه‌ها: "
                        + "، ".join(sorted(spec["allowed"])))
                canon = ALL_EXTRA.get(k.lower(), k)
            if canon in extra:
                extra[canon] = v
            else:
                base_pairs.append((canon, v))
        base = call_orig("optimoptions", it, [spec["proxy"]], 1)[0]
        if spec["overrides"]:
            base = struct_rebuild(base, spec["overrides"])
        if old is not None:
            if not isinstance(old, StructArray) or old.size != 1:
                err("optimoptions",
                    "oldoptions ساختار گزینه است")
            base_fields = {f.lower(): f for f in base.fields}
            updates = {}
            for f in old.fields:
                v = old.data[0][0][f]
                if is_empty(v):
                    continue
                if f in extra:
                    extra[f] = v
                elif f.lower() in base_fields:
                    updates[base_fields[f.lower()]] = v
            if updates:
                base = struct_rebuild(base, updates)
        if base_pairs:
            flat = [x for pair in base_pairs for x in pair]
            base = call_orig("optimoptions", it,
                             [base] + flat, 1)[0]
        return struct_rebuild(base, extra)

    def optimoptions(it, a):
        a = list(a)
        if not a:
            return ORIG["optimoptions"](it, a)
        solver = text_of(a[0])
        if solver is None:
            solver = getattr(a[0], "name", None)
        if solver is not None \
                and solver.strip().lower() in GLOBAL_SOLVERS:
            solver = solver.strip().lower()
            rest = a[1:]
            old = None
            if rest and isinstance(rest[0], StructArray):
                old, rest = rest[0], rest[1:]
            pairs = parse_pairs("optimoptions", rest)
            return multi_out(it, [build_global_options(
                it, solver, old, pairs)])
        if isinstance(a[0], StructArray) and a[0].size == 1 \
                and any(f.lower() in ALL_EXTRA
                        for f in a[0].fields):
            # optimoptions(old, ...) where old carries a
            # global-solver field: preserve it (the original
            # struct path would drop it and reject its name)
            old = a[0]
            pairs = parse_pairs("optimoptions", a[1:])
            extra = {ALL_EXTRA[f.lower()]: old.data[0][0][f]
                     for f in old.fields
                     if f.lower() in ALL_EXTRA}
            kept_fields = [f for f in old.fields
                           if f.lower() not in ALL_EXTRA]
            kept_row = {f: old.data[0][0][f]
                        for f in kept_fields}
            base_pairs = []
            for k, v in pairs:
                canon = ALL_EXTRA.get(k.lower())
                if canon is not None:
                    extra[canon] = v
                else:
                    base_pairs.append((k, v))
            flat = [x for pair in base_pairs for x in pair]
            base = call_orig(
                "optimoptions", it,
                [StructArray(kept_fields, [[kept_row]])] + flat,
                1)[0]
            return multi_out(it, [struct_rebuild(base, extra)])
        return ORIG["optimoptions"](it, a)

    GA_FIELDS = {"populationsize", "elitecount",
                 "crossoverfraction", "paretofraction",
                 "maxgenerations", "maxstallgenerations",
                 "functiontolerance", "display", "hybridfcn",
                 "initialpopulation", "tolfun", "generations",
                 "stallgenlimit", "initialpopulationmatrix"}

    def gamultiobj(it, a):
        a = list(a)
        if len(a) >= 10 and isinstance(a[9], StructArray) \
                and a[9].size == 1:
            opts = a[9]
            kept = [f for f in opts.fields
                    if f.lower() in GA_FIELDS]
            if len(kept) != len(opts.fields):
                row = {f: opts.data[0][0][f] for f in kept}
                a[9] = StructArray(kept, [[row]])
        return ORIG["gamultiobj"](it, a)

    # ------------------------------------------------ D4 bayesopt
    def parse_vars(v):
        if not isinstance(v, StructArray) or v.size == 0:
            err("bayesopt",
                "vars آرایه‌ای از optimizableVariable است")
        cells = [cell for row in v.data for cell in row]
        vars_ = []
        seen = set()
        for cell in cells:
            fields = {f.lower(): cell[f] for f in cell}
            if "name" not in fields or "range" not in fields:
                err("bayesopt",
                    "vars آرایه‌ای از optimizableVariable است")
            name = text_of(fields["name"])
            if name is None or not re.fullmatch(
                    r"[A-Za-z][A-Za-z0-9_]*", name.strip()):
                err("bayesopt",
                    "نام متغیر شناسهٔ معتبر متلب است")
            name = name.strip()
            if name in seen:
                err("bayesopt", f"نام متغیر {name!r} تکراری است")
            seen.add(name)
            vtype = text_of(fields.get("type")) or "real"
            vtype = vtype.strip().lower()
            if vtype not in ("real", "integer", "categorical"):
                err("bayesopt",
                    "Type یکی از real و integer و categorical است")
            transform = text_of(fields.get("transform")) \
                or "none"
            transform = transform.strip().lower()
            if transform not in ("none", "log") or \
                    (transform == "log" and vtype != "real"):
                err("bayesopt",
                    "Transform یا 'none' است یا 'log' برای "
                    "Type=real")
            optimize = True
            if "optimize" in fields:
                ov = np.asarray(fields["optimize"])
                if ov.size != 1:
                    err("bayesopt", "Optimize اسکالر منطقی است")
                optimize = bool(ov.ravel()[0])
            var = {"name": name, "type": vtype,
                   "transform": transform, "optimize": optimize}
            if vtype == "categorical":
                raw = fields["range"]
                if isinstance(raw, CellArray):
                    cats = [text_of(c) for row in raw.data
                            for c in row]
                else:
                    cats = [text_of(raw)]
                if not cats or any(c is None or not c
                                   for c in cats) \
                        or len(set(cats)) != len(cats):
                    err("bayesopt",
                        "Range برای categorical سلول رشتهٔ "
                        "رده‌های یکتاست")
                var["cats"] = cats
                var["fixed"] = cats[0]
            else:
                try:
                    rng = np.asarray(
                        H["as_array"](fields["range"]),
                        dtype=float).ravel()
                except (EvalError, TypeError, ValueError):
                    err("bayesopt",
                        "Range بردار [lo hi] عددی است")
                if rng.size != 2 or not np.all(np.isfinite(rng)) \
                        or not rng[0] < rng[1]:
                    err("bayesopt",
                        "Range بردار [lo hi] متناهی با lo<hi است")
                if transform == "log" and rng[0] <= 0:
                    err("bayesopt",
                        "Transform=log بازهٔ مثبت می‌خواهد")
                var["lo"], var["hi"] = float(rng[0]), float(rng[1])
                if vtype == "integer":
                    var["ilo"] = math.ceil(var["lo"])
                    var["ihi"] = math.floor(var["hi"])
                    if var["ilo"] > var["ihi"]:
                        err("bayesopt",
                            "Range برای integer عدد صحیح دارد")
                    var["fixed"] = float(var["ilo"])
                else:
                    var["fixed"] = var["lo"]
            vars_.append(var)
        return vars_

    def decode(var, u):
        if var["type"] == "categorical":
            k = len(var["cats"])
            return var["cats"][min(k - 1, int(u * k))]
        if var["type"] == "integer":
            count = var["ihi"] - var["ilo"] + 1
            return float(min(var["ihi"],
                             var["ilo"] + int(u * count)))
        if var["transform"] == "log":
            return math.exp(math.log(var["lo"]) + u
                            * (math.log(var["hi"])
                               - math.log(var["lo"])))
        return var["lo"] + u * (var["hi"] - var["lo"])

    def encode(var, value):
        """Unit coordinate of a value (InitialX), validated."""
        if var["type"] == "categorical":
            if value not in var["cats"]:
                err("bayesopt",
                    f"InitialX برای {var['name']} ردهٔ معتبر "
                    "می‌خواهد")
            return (var["cats"].index(value) + 0.5) \
                / len(var["cats"])
        v = float(value)
        if not var["lo"] - 1e-9 <= v <= var["hi"] + 1e-9:
            err("bayesopt",
                f"InitialX برای {var['name']} در Range است")
        if var["type"] == "integer":
            if v != round(v):
                err("bayesopt",
                    f"InitialX برای {var['name']} عدد صحیح است")
            count = var["ihi"] - var["ilo"] + 1
            return (v - var["ilo"] + 0.5) / count
        if var["transform"] == "log":
            return (math.log(v) - math.log(var["lo"])) / (
                math.log(var["hi"]) - math.log(var["lo"]))
        return (v - var["lo"]) / (var["hi"] - var["lo"])

    def make_table(vars_, rows):
        names = [v["name"] for v in vars_]
        cols = []
        for j, var in enumerate(vars_):
            if var["type"] == "categorical":
                cols.append(CategoricalArray(
                    [[row[j]] for row in rows], var["cats"]))
            else:
                cols.append(np.array(
                    [[float(row[j])] for row in rows]))
        return TableArray(names, cols)

    def bayesopt_vars(it, fun, vars_arg, rest):
        vars_ = parse_vars(vars_arg)
        opts = {
            "maxobjectiveevaluations": 30,
            "numseedpoints": 4,
            "acquisitionfunctionname": "expected-improvement",
            "isobjectivedeterministic": True,
            "explorationratio": 0.5,
            "verbose": 1,
            "useparallel": False,
            "maxtime": math.inf,
            "initialx": None,
            "initialobjective": None,
        }
        accepted_ignored = {"plotfcn", "outputfcn"}
        unsupported = {"xconstraintfcn",
                       "conditionalvariablefcn", "savefilename"}
        pairs = parse_pairs("bayesopt", rest)
        for k, v in pairs:
            key = k.lower()
            if key in unsupported:
                if not is_empty(v):
                    err("bayesopt",
                        f"گزینهٔ {k} پشتیبانی نمی‌شود")
                continue
            if key in accepted_ignored:
                continue
            if key not in opts:
                err("bayesopt",
                    f"گزینهٔ ناشناخته {k!r}؛ گزینه‌ها: "
                    "MaxObjectiveEvaluations، NumSeedPoints، "
                    "AcquisitionFunctionName، Verbose، PlotFcn، "
                    "InitialX، InitialObjective، MaxTime")
            opts[key] = v

        def num_opt(key, what):
            try:
                arr = np.asarray(H["as_array"](opts[key]),
                                 dtype=float)
            except (EvalError, TypeError, ValueError):
                err("bayesopt", f"{what} عدد اسکالر است")
            if arr.size != 1 or np.iscomplexobj(arr):
                err("bayesopt", f"{what} عدد اسکالر است")
            return float(arr.ravel()[0])

        max_eval = num_opt("maxobjectiveevaluations",
                           "MaxObjectiveEvaluations")
        if max_eval != int(max_eval) or not 1 <= max_eval <= 10000:
            err("bayesopt",
                "MaxObjectiveEvaluations عدد صحیح مثبت است")
        max_eval = int(max_eval)
        seed_pts = num_opt("numseedpoints", "NumSeedPoints")
        if seed_pts != int(seed_pts) or seed_pts < 0 \
                or seed_pts > max_eval:
            err("bayesopt",
                "NumSeedPoints عدد صحیح میان 0 و "
                "MaxObjectiveEvaluations است")
        seed_pts = int(seed_pts)
        acq = text_of(opts["acquisitionfunctionname"])
        acq = acq.strip().lower() if acq else ""
        if acq in ("expected-improvement",
                   "expected-improvement-plus",
                   "expected-improvement-per-second",
                   "expected-improvement-per-second-plus"):
            acq_kind = "ei"
        elif acq == "lower-confidence-bound":
            acq_kind = "lcb"
        elif acq == "probability-of-improvement":
            acq_kind = "pi"
        else:
            err("bayesopt",
                "AcquisitionFunctionName یکی از "
                "'expected-improvement' و "
                "'lower-confidence-bound' و "
                "'probability-of-improvement' است")
        verbose = num_opt("verbose", "Verbose")
        if verbose not in (0, 1, 2):
            err("bayesopt", "Verbose صفر یا 1 یا 2 است")
        exploration = num_opt("explorationratio",
                              "ExplorationRatio")
        if not 0 <= exploration <= 1:
            err("bayesopt", "ExplorationRatio میان 0 و 1 است")
        max_time = num_opt("maxtime", "MaxTime")
        if not max_time > 0:
            err("bayesopt", "MaxTime مثبت است")
        for key in ("isobjectivedeterministic", "useparallel"):
            ov = np.asarray(opts[key])
            if ov.size != 1:
                err("bayesopt", f"{key} اسکالر منطقی است")
            opts[key] = bool(ov.ravel()[0])

        optimized = [v for v in vars_ if v["optimize"]]
        d = len(optimized)

        # InitialX rows -> unit points + full value rows
        initial_u, initial_rows = [], []
        if opts["initialx"] is not None \
                and not is_empty(opts["initialx"]):
            table = opts["initialx"]
            if not isinstance(table, TableArray):
                err("bayesopt", "InitialX جدول است")
            col_of = {nm: j for j, nm in enumerate(table.names)}
            for var in vars_:
                if var["name"] not in col_of:
                    err("bayesopt",
                        f"InitialX ستون {var['name']} می‌خواهد")
            for r in range(table.height):
                row, u = [], []
                for var in vars_:
                    col = table.cols[col_of[var["name"]]]
                    if var["type"] == "categorical":
                        if isinstance(col, CategoricalArray):
                            value = col.data[r][0]
                        elif isinstance(col, CellArray):
                            value = text_of(col.data[r][0])
                        else:
                            value = text_of(col)
                    else:
                        value = float(np.asarray(
                            col, dtype=float).ravel()[r])
                    row.append(value)
                    if var["optimize"]:
                        u.append(encode(var, value))
                initial_rows.append(row)
                initial_u.append(np.array(u))
            if len(initial_rows) > max_eval:
                err("bayesopt",
                    "InitialX بیش از MaxObjectiveEvaluations "
                    "سطر دارد")
        initial_y = None
        if opts["initialobjective"] is not None \
                and not is_empty(opts["initialobjective"]):
            try:
                initial_y = np.asarray(
                    H["as_array"](opts["initialobjective"]),
                    dtype=float).ravel()
            except (EvalError, TypeError, ValueError):
                err("bayesopt", "InitialObjective بردار عددی است")
            if len(initial_y) != len(initial_rows) \
                    or not np.all(np.isfinite(initial_y)):
                err("bayesopt",
                    "InitialObjective هم‌اندازهٔ سطرهای "
                    "InitialX و متناهی است")

        def full_row(u):
            row, j = [], 0
            for var in vars_:
                if var["optimize"]:
                    row.append(decode(var, float(u[j])))
                    j += 1
                else:
                    row.append(var["fixed"])
            return row

        def evaluate_row(row):
            table = make_table(vars_, [row])
            if isinstance(fun, str):
                out = it.call_named(fun, [table], 1)
            else:
                try:
                    out = it.call_handle(fun, [table], 1)
                except AttributeError:
                    err("bayesopt",
                        "fun دستگیرهٔ تابع (@f) می‌خواهد")
            violation = 0.0
            if isinstance(out, StructArray) and out.size == 1:
                fields = {f.lower(): out.data[0][0][f]
                          for f in out.fields}
                if "objective" not in fields:
                    err("bayesopt",
                        "تابع اسکالر یا ساختار با فیلد "
                        "Objective می‌دهد")
                out = fields["objective"]
                if "constraintviolations" in fields:
                    cv = np.asarray(
                        H["as_array"](
                            fields["constraintviolations"]),
                        dtype=float).ravel()
                    violation = float(np.sum(np.maximum(cv, 0)))
            try:
                arr = np.asarray(H["as_array"](out), dtype=float)
            except (EvalError, TypeError, ValueError):
                err("bayesopt", "تابع مقدار عددی اسکالر می‌دهد")
            if arr.size != 1 or np.iscomplexobj(arr) \
                    or not np.isfinite(arr.ravel()[0]):
                err("bayesopt", "تابع مقدار متناهی اسکالر می‌دهد")
            value = float(arr.ravel()[0])
            if violation > 0:
                value += 1e6 * (1.0 + violation)
            return value

        def halton(count, dim, skip):
            primes = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29,
                      31, 37, 41, 43, 47, 53, 59, 61, 67, 71]
            pts = np.zeros((count, dim))
            for j in range(dim):
                base = primes[j]
                for i in range(count):
                    idx, f, val = i + 1 + skip, 1.0, 0.0
                    while idx > 0:
                        f /= base
                        val += f * (idx % base)
                        idx //= base
                    pts[i, j] = val
            return pts

        start = time.monotonic()
        U, rows, Y = [], [], []

        def add_point(u, row=None, y=None):
            row = full_row(u) if row is None else row
            if y is None:
                y = evaluate_row(row)
            U.append(np.asarray(u, dtype=float))
            rows.append(row)
            Y.append(float(y))

        for i, u in enumerate(initial_u):
            add_point(u, initial_rows[i],
                      None if initial_y is None
                      else float(initial_y[i]))
        if d == 0:
            if not rows:
                add_point(np.zeros(0))
        else:
            n_seed = min(max_eval,
                         max(seed_pts, len(initial_u), 1))
            if len(U) < n_seed:
                seed = halton(n_seed - len(U), d, 10)
                for u in seed:
                    add_point(u)
            rng = np.random.default_rng(0)
            length_scale = 0.3

            def fit_gp(Uarr, ystd):
                best = None
                sq = ((Uarr[:, None, :]
                       - Uarr[None, :, :]) ** 2).sum(2)
                for ls in (0.05, 0.1, 0.2, 0.35, 0.6, 1.0):
                    K0 = np.exp(-0.5 * sq / ls ** 2)
                    for noise in (1e-8, 1e-6, 1e-4, 1e-2):
                        K = K0 + noise * np.eye(len(Uarr))
                        try:
                            L = np.linalg.cholesky(K)
                        except np.linalg.LinAlgError:
                            continue
                        alpha_v = np.linalg.solve(
                            L.T, np.linalg.solve(L, ystd))
                        ll = -0.5 * ystd @ alpha_v \
                            - np.log(np.diag(L)).sum() \
                            - 0.5 * len(Uarr) \
                            * math.log(2 * math.pi)
                        if best is None or ll > best[0]:
                            best = (ll, ls, noise, L, alpha_v)
                return best

            while len(Y) < max_eval:
                if time.monotonic() - start > max_time:
                    break
                Uarr = np.array(U)
                yarr = np.array(Y)
                mu_y, sd_y = yarr.mean(), yarr.std() or 1.0
                ystd = (yarr - mu_y) / sd_y
                _, length_scale, noise, L, alpha_v = fit_gp(
                    Uarr, ystd)
                pool = halton(4000, d, 1000 + 37 * len(Y))
                incumbent = Uarr[np.argmin(yarr)]
                local = np.clip(incumbent + rng.normal(
                    0, 0.05, (1000, d)), 0, 1)
                cand = np.vstack([pool, local])
                sq = ((cand[:, None, :]
                       - Uarr[None, :, :]) ** 2).sum(2)
                Ks = np.exp(-0.5 * sq / length_scale ** 2)
                mean = Ks @ alpha_v
                V = np.linalg.solve(L, Ks.T)
                var = np.maximum(1.0 + noise - (V ** 2).sum(0),
                                 0.0)
                sd = np.sqrt(var)
                best_std = ystd.min()
                if acq_kind == "lcb":
                    score = -(mean - 2.0 * sd)
                else:
                    imp = best_std - mean
                    z = np.where(
                        sd > 1e-12,
                        imp / np.maximum(sd, 1e-12), 0.0)
                    cdf = 0.5 * (1 + np.vectorize(math.erf)(
                        z / math.sqrt(2)))
                    if acq_kind == "pi":
                        score = cdf
                    else:
                        pdf = np.exp(-0.5 * z ** 2) \
                            / math.sqrt(2 * math.pi)
                        score = np.where(
                            sd > 1e-12, imp * cdf + sd * pdf,
                            np.maximum(imp, 0.0))
                # best candidate whose decoded point is unseen
                seen = {tuple(row) for row in rows}
                order = np.argsort(-score)
                chosen = cand[int(order[0])]
                for idx in order[:500]:
                    if tuple(full_row(cand[int(idx)])) \
                            not in seen:
                        chosen = cand[int(idx)]
                        break
                add_point(chosen)

        yarr = np.array(Y)
        best_i = int(np.argmin(yarr))
        cummin = np.minimum.accumulate(yarr)
        index_min = np.array(
            [int(np.argmin(yarr[:i + 1])) + 1
             for i in range(len(yarr))], dtype=float)
        options_struct = StructArray(
            ["MaxObjectiveEvaluations", "NumSeedPoints",
             "AcquisitionFunctionName", "Verbose",
             "IsObjectiveDeterministic", "UseParallel",
             "ExplorationRatio", "MaxTime"],
            [[{
                "MaxObjectiveEvaluations":
                np.array([[float(max_eval)]]),
                "NumSeedPoints": np.array([[float(seed_pts)]]),
                "AcquisitionFunctionName": acq,
                "Verbose": np.array([[float(verbose)]]),
                "IsObjectiveDeterministic": np.array(
                    [[opts["isobjectivedeterministic"]]],
                    dtype=bool),
                "UseParallel": np.array(
                    [[opts["useparallel"]]], dtype=bool),
                "ExplorationRatio":
                np.array([[float(exploration)]]),
                "MaxTime": np.array([[float(max_time)]])
                if np.isfinite(max_time) else EMPTY(),
            }]])
        fields = ["XAtMinObjective", "MinObjective", "XTrace",
                  "ObjectiveTrace", "ObjectiveMinimumTrace",
                  "IndexOfMinimumTrace",
                  "NumObjectiveEvaluations",
                  "VariableDescriptions", "Options",
                  "TotalElapsedTime"]
        result = StructArray(fields, [[{
            "XAtMinObjective": make_table(vars_, [rows[best_i]]),
            "MinObjective": np.array([[float(yarr[best_i])]]),
            "XTrace": make_table(vars_, rows),
            "ObjectiveTrace": yarr.reshape(-1, 1),
            "ObjectiveMinimumTrace": cummin.reshape(-1, 1),
            "IndexOfMinimumTrace": index_min.reshape(-1, 1),
            "NumObjectiveEvaluations":
            np.array([[float(len(Y))]]),
            "VariableDescriptions": vars_arg,
            "Options": options_struct,
            "TotalElapsedTime": np.array(
                [[time.monotonic() - start]]),
        }]])
        return multi_out(it, [result])

    def bayesopt(it, a):
        a = list(a)
        if len(a) >= 2 and isinstance(a[1], StructArray):
            return bayesopt_vars(it, a[0], a[1], a[2:])
        return ORIG["bayesopt"](it, a)

    return {
        "lsqnonneg": entry(
            "lsqnonneg", make_lsqnonneg("lsqnonneg"),
            "residual همان d - C*x است (بر خلاف lsqlin که "
            "C*x - d می‌دهد)."),
        "nnls": entry(
            "nnls", make_lsqnonneg("nnls"),
            "residual همان d - C*x است، هم‌معنای lsqnonneg."),
        "intlinprog": entry(
            "intlinprog", intlinprog,
            "کران کسری متغیر صحیح سفت می‌شود (ceil کران پایین و "
            "floor کران بالا)، پس intlinprog([-1],1,[],[],[],[],"
            "[0],[2.5]) جواب x=2 و f=-2 می‌دهد؛ صورت ساختار "
            "مسئله هم همین است."),
        "optimoptions": entry(
            "optimoptions", optimoptions,
            "حل‌گرهای سراسری gamultiobj و paretosearch و "
            "surrogateopt هم پذیرفته‌اند، با جفت‌های نام-مقدار "
            "خودشان (مانند ParetoFraction و ParetoSetSize و "
            "MinSurrogatePoints) و صورت‌های @solver و "
            "optimoptions(solver, oldoptions)."),
        "gamultiobj": entry(
            "gamultiobj", gamultiobj,
            "ساختار optimoptions('gamultiobj') را به‌عنوان "
            "options می‌پذیرد."),
        "bayesopt": entry(
            "bayesopt", bayesopt,
            "صورت مستند bayesopt(fun, vars) با vars از "
            "optimizableVariable هم می‌شود: تابع جدول یک‌سطری "
            "می‌گیرد و نتیجه ساختاری با XAtMinObjective و "
            "MinObjective و XTrace و ObjectiveTrace است؛ "
            "گزینه‌ها MaxObjectiveEvaluations و NumSeedPoints و "
            "AcquisitionFunctionName و Verbose و PlotFcn و "
            "InitialX است. صورت bayesopt(fun, lb, ub) هم "
            "می‌ماند.\nنمونه: v = optimizableVariable('x', "
            "[0 5]); r = bayesopt(@(t) (t.x-2)^2, v)"),
    }
