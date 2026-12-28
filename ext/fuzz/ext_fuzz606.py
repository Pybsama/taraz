"""گام ۶۰۶ — ماندهٔ مستند Model Predictive Control Toolbox (لاین ۲).

هستهٔ MPC در گام ۴۸۶ و سازنده و تخمین‌گر در گام ۴۸۹ ساخته شد؛
این گام ماندهٔ مستند و غایب را می‌سازد (۲۴ نام): حل‌گرهای QP
‏(mpcActiveSetSolver و mpcInteriorPointSolver و گزینه‌هایشان و
صورت کهنهٔ mpcqpsolver با Ax>=b و Linv و setCustomSolver)،
حرکت‌های mpcmoveAdaptive و mpcmoveMultiple و mpcmoveExplicit،
MPC صریح (generateExplicitRange و generateExplicitOptions و
generateExplicitMPC)، دادهٔ تولید کد (getCodeGenerationData و
mpcmoveCodeGeneration و nlmpcmoveCodeGeneration)، MPC غیرخطی
‏(nlmpc و nlmpcmove و nlmpcmoveopt و validateFcns و
nlmpcMultistage و getSimulationData) و تحلیل (cloffset و
review). قراردادها از صفحه‌های رسمی MathWorks خوانده شد؛
حرکت خطی به هستهٔ mpcmove موجود واگذار می‌شود و QP و NLP با
SciPy حل و با KKT پالایش می‌شوند. انحراف‌ها D1 تا D8 در
fuzz606-fa.md کاتالوگ دارند. ثبت با glob خودکار ext_*.py است؛
mr.py دست نخورد و هیچ نام موجودی override نمی‌شود.
"""

import copy


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    CellArray = H["CellArray"]
    StructArray = H["StructArray"]
    StringArray = H["StringArray"]
    multi_out = H["multi_out"]
    lazy_import = H["lazy_import"]
    cat = "کنترل و سیستم"

    import mr as _mr

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def is_empty(v):
        return isinstance(v, np.ndarray) and v.size == 0

    def struct(d):
        return StructArray(list(d.keys()), [[dict(d)]])

    def struct_array(rows):
        fields = []
        for r in rows:
            for k in r:
                if k not in fields:
                    fields.append(k)
        return StructArray(fields, [[{k: r.get(k, np.zeros((0, 0)))
                                      for k in fields}
                                     for r in rows]])

    def sdict(name, v, what="ورودی"):
        if not isinstance(v, StructArray) or v.shape != (1, 1):
            err(name, f"{what} ساختار اسکالر است")
        return v.data[0][0]

    def mat(name, v, what="ورودی", finite=True):
        if text_of(v) is not None or isinstance(
                v, (CellArray, StructArray, StringArray)):
            err(name, f"{what} ماتریس عددی حقیقی است")
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} ماتریس عددی حقیقی است")
        if a.ndim == 0:
            a = a.reshape(1, 1)
        if a.ndim != 2 or (finite
                           and not np.all(np.isfinite(a))):
            err(name, f"{what} ماتریس عددی حقیقی متناهی است")
        return a

    def scalar(name, v, what="ورودی"):
        a = mat(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر است")
        return float(a.ravel()[0])

    def call_builtin(it, name, args, nout):
        it._nout_stack.append(max(nout, 1))
        try:
            out = _mr.BUILTINS[name](it, list(args))
        finally:
            it._nout_stack.pop()
        if nout <= 1:
            return out
        return list(out)

    def plant_dims(objd):
        plant = objd["Model"].data[0][0]["Plant"].data[0][0]
        A = np.asarray(plant["A"], float)
        B = np.asarray(plant["B"], float)
        C = np.asarray(plant["C"], float)
        D = np.asarray(plant["D"], float)
        ig = plant.get("InputGroup")
        og = plant.get("OutputGroup")
        igd = ig.data[0][0] if isinstance(ig, StructArray) \
            and ig.shape == (1, 1) else {}
        ogd = og.data[0][0] if isinstance(og, StructArray) \
            and og.shape == (1, 1) else {}

        def idx(group, keys, default):
            for k in keys:
                if k in group and not is_empty(group[k]):
                    return [int(x) - 1 for x in
                            np.asarray(group[k], float).ravel()]
            return list(default)

        nu, ny = B.shape[1], C.shape[0]
        mv = idx(igd, ("ManipulatedVariables", "MV"), range(nu))
        md = idx(igd, ("MeasuredDisturbances", "MD"), [])
        mo = idx(ogd, ("MeasuredOutputs", "MO"), range(ny))
        return {"A": A, "B": B, "C": C, "D": D, "nx": A.shape[0],
                "nu": nu, "ny": ny, "mv": mv, "md": md, "mo": mo,
                "plant": plant}

    def is_mpc_obj(v):
        return isinstance(v, StructArray) and v.shape == (1, 1) \
            and "Model" in v.data[0][0] \
            and isinstance(v.data[0][0]["Model"], StructArray) \
            and "Plant" in v.data[0][0]["Model"].data[0][0]

    def need_mpc(name, v):
        if not is_mpc_obj(v):
            err(name, "mpcobj از mpc(plant,...) لازم است")
        return v.data[0][0]

    # ---------- QP core ----------
    def solve_qp(name, Hm, f, A, b, Aeq, beq):
        """min .5 x'Hx+f'x, Ax<=b, Aeq x=beq.
        Returns (x, exitflag, iA, lam_ineq, lam_eq)."""
        n = len(f)
        m = A.shape[0]
        if np.max(np.abs(Hm - Hm.T)) > 1e-8 * max(
                1.0, np.max(np.abs(Hm)) if Hm.size else 1.0):
            err(name, "H متقارن باشد")
        Hm = 0.5 * (Hm + Hm.T)
        try:
            np.linalg.cholesky(Hm + 1e-12 * np.eye(n))
            if np.min(np.linalg.eigvalsh(Hm)) <= 0:
                err(name, "H مثبت‌معین باشد (مستند)")
        except np.linalg.LinAlgError:
            err(name, "H مثبت‌معین باشد (مستند)")
        opt = lazy_import("scipy.optimize")
        # feasibility via linprog
        if m or Aeq.shape[0]:
            lp = opt.linprog(
                np.zeros(n),
                A_ub=A if m else None, b_ub=b if m else None,
                A_eq=Aeq if Aeq.shape[0] else None,
                b_eq=beq if Aeq.shape[0] else None,
                bounds=[(None, None)] * n, method="highs")
            if not lp.success:
                return (np.zeros(n), -2, np.zeros(m, bool),
                        np.zeros(m), np.zeros(Aeq.shape[0]))
            x0 = lp.x
        else:
            x0 = np.zeros(n)
        cons = []
        if m:
            cons.append({"type": "ineq",
                         "fun": lambda x: b - A @ x,
                         "jac": lambda x: -A})
        if Aeq.shape[0]:
            cons.append({"type": "eq",
                         "fun": lambda x: Aeq @ x - beq,
                         "jac": lambda x: Aeq})
        res = opt.minimize(
            lambda x: 0.5 * x @ Hm @ x + f @ x, x0,
            jac=lambda x: Hm @ x + f, constraints=cons,
            method="SLSQP",
            options={"maxiter": 1000, "ftol": 1e-14})
        x = res.x
        # active-set KKT polish: iterate adding violated /
        # dropping negative-multiplier constraints
        for _ in range(50):
            act = [i for i in range(m)
                   if A[i] @ x >= b[i] - 1e-7] if m else []
            rows = [A[i] for i in act] + list(Aeq)
            rhs = [b[i] for i in act] + list(beq)
            if rows:
                M = np.array(rows)
                KKT = np.block([[Hm, M.T],
                                [M, np.zeros((len(rows),
                                              len(rows)))]])
                try:
                    sol = np.linalg.solve(
                        KKT, np.r_[-f, rhs])
                except np.linalg.LinAlgError:
                    sol = np.linalg.lstsq(
                        KKT, np.r_[-f, rhs], rcond=None)[0]
                xn, lam = sol[:n], sol[n:]
            else:
                xn = np.linalg.solve(Hm, -f)
                lam = np.zeros(0)
            viol = (A @ xn - b) if m else np.zeros(0)
            if m and np.max(viol) > 1e-8:
                x = xn + 0.0
                # move back: resolve with SLSQP from xn
                res = opt.minimize(
                    lambda z: 0.5 * z @ Hm @ z + f @ z, xn,
                    jac=lambda z: Hm @ z + f, constraints=cons,
                    method="SLSQP",
                    options={"maxiter": 1000, "ftol": 1e-14})
                x = res.x
                continue
            x = xn
            break
        act = np.zeros(m, bool)
        lam_i = np.zeros(m)
        if m:
            act = (b - A @ x) <= 1e-6 * np.maximum(
                1.0, np.abs(b))
            idx = np.where(act)[0]
            rows = [A[i] for i in idx] + list(Aeq)
            if rows:
                M = np.array(rows)
                lam = np.linalg.lstsq(
                    M.T, -(Hm @ x + f), rcond=None)[0]
                lam_i[idx] = lam[:len(idx)]
                lam_e = lam[len(idx):]
            else:
                lam_e = np.zeros(Aeq.shape[0])
        elif Aeq.shape[0]:
            lam_e = np.linalg.lstsq(
                Aeq.T, -(Hm @ x + f), rcond=None)[0]
        else:
            lam_e = np.zeros(0)
        ok = (not m or np.max(A @ x - b) <= 1e-6) and (
            not Aeq.shape[0]
            or np.max(np.abs(Aeq @ x - beq)) <= 1e-6)
        return x, (1 if ok else 0), act, lam_i, lam_e

    def qp_args(name, a, legacy=False):
        if len(a) < 2 or len(a) > 8:
            err(name, "امضا (H,f,A,b,Aeq,beq,iA0/x0,options) است")
        Hm = mat(name, a[0], "H/Linv")
        f = mat(name, a[1], "f").ravel()
        n = len(f)
        if Hm.shape != (n, n):
            err(name, "H مربعی هم‌اندازهٔ f باشد")
        if legacy:
            try:
                L = np.linalg.inv(Hm)
            except np.linalg.LinAlgError:
                err(name, "Linv وارون‌پذیر باشد")
            Hm = L @ L.T
        A = np.zeros((0, n))
        b = np.zeros(0)
        Aeq = np.zeros((0, n))
        beq = np.zeros(0)
        opts = {}
        if len(a) > 2 and not is_empty(a[2]):
            A = mat(name, a[2], "A")
            if A.shape[1] != n:
                err(name, "A ستون هم‌شمار متغیرها داشته باشد")
        if len(a) > 3 and not is_empty(a[3]):
            b = mat(name, a[3], "b", finite=False).ravel()
            if len(b) != A.shape[0]:
                err(name, "b هم‌طول سطرهای A باشد")
        elif A.shape[0]:
            err(name, "b لازم است")
        if len(a) > 4 and not is_empty(a[4]):
            Aeq = mat(name, a[4], "Aeq")
            if Aeq.shape[1] != n:
                err(name, "Aeq ستون هم‌شمار متغیرها داشته باشد")
        if len(a) > 5 and not is_empty(a[5]):
            beq = mat(name, a[5], "beq").ravel()
            if len(beq) != Aeq.shape[0]:
                err(name, "beq هم‌طول سطرهای Aeq باشد")
        elif Aeq.shape[0]:
            err(name, "beq لازم است")
        if len(a) > 7 and isinstance(a[7], StructArray) \
                and a[7].shape == (1, 1):
            opts = a[7].data[0][0]
        if legacy:
            A, b = -A, -b
        elif opts.get("UseHessianAsInput") is not None:
            u = np.asarray(opts["UseHessianAsInput"],
                           dtype=float).ravel()
            if u.size and u[0] == 0:
                try:
                    L = np.linalg.inv(Hm)
                except np.linalg.LinAlgError:
                    err(name, "Linv وارون‌پذیر باشد")
                Hm = L @ L.T
        return Hm, f, A, b, Aeq, beq

    def b_qp_solver(kind):
        def fn(it, a):
            name = kind
            Hm, f, A, b, Aeq, beq = qp_args(
                name, a, legacy=(kind == "mpcqpsolver"))
            x, flag, act, lam_i, lam_e = solve_qp(
                name, Hm, f, A, b, Aeq, beq)
            lam = struct({"ineqlin": lam_i.reshape(-1, 1),
                          "eqlin": lam_e.reshape(-1, 1)})
            if kind == "mpcInteriorPointSolver":
                feas = (A @ x <= b + 1e-6).reshape(-1, 1) \
                    if A.shape[0] else np.zeros((0, 1), bool)
                return multi_out(it, [x.reshape(-1, 1),
                                      np.array([[float(flag)]]),
                                      feas, lam])
            return multi_out(it, [x.reshape(-1, 1),
                                  np.array([[float(flag)]]),
                                  act.reshape(-1, 1), lam])
        return fn

    def options_fn(kind):
        def fn(it, a):
            name = kind
            if len(a) > 1:
                err(name, "حداکثر یک ورودی نوع داده")
            dtype = "double"
            if a:
                t = text_of(a[0])
                if t is None or t.strip() not in ("double",
                                                  "single"):
                    err(name, "نوع 'double' یا 'single' باشد")
                dtype = t.strip()
            if kind == "mpcActiveSetOptions":
                d = {"DataType": dtype,
                     "MaxIterations": np.array([[200.0]]),
                     "ConstraintTolerance": np.array([[1e-6]]),
                     "UseHessianAsInput": np.array([[1.0]]),
                     "IntegrityChecks": np.array([[1.0]])}
            elif kind == "mpcInteriorPointOptions":
                d = {"DataType": dtype,
                     "MaxIterations": np.array([[50.0]]),
                     "ConstraintTolerance": np.array([[1e-6]]),
                     "OptimalityTolerance": np.array([[1e-6]]),
                     "ComplementarityTolerance":
                         np.array([[1e-8]]),
                     "StepTolerance": np.array([[1e-8]]),
                     "IntegrityChecks": np.array([[1.0]])}
            else:  # mpcqpsolverOptions (legacy field names)
                d = {"DataType": dtype,
                     "MaxIter": np.array([[200.0]]),
                     "FeasibilityTol": np.array([[1e-6]]),
                     "IntegrityChecks": np.array([[1.0]])}
            return struct(d)
        return fn

    def b_set_custom_solver(it, a):
        name = "setCustomSolver"
        if len(a) != 2:
            err(name, "امضا setCustomSolver(mpcobj,'quadprog')")
        d = need_mpc(name, a[0])
        t = text_of(a[1])
        if t is None or t.strip() != "quadprog":
            err(name, "فقط 'quadprog' مستند است")
        if "Optimizer" not in a[0].fields:
            a[0].fields.append("Optimizer")
        d["Optimizer"] = struct({
            "CustomSolver": np.array([[1.0]]),
            "CustomSolverCodeGen": np.array([[1.0]]),
            "Solver": "quadprog"})
        return a[0]

    # ---------- linear moves ----------
    def b_move_adaptive(it, a):
        name = "mpcmoveAdaptive"
        if len(a) < 6 or len(a) > 9:
            err(name, "امضا (mpcobj,xc,plant,nominal,ym,r[,v"
                      "[,options]]) است")
        d = need_mpc(name, a[0])
        plant = a[2]
        if not isinstance(plant, StructArray) \
                or "A" not in plant.data[0][0]:
            err(name, "plant مدل ss باشد")
        if plant.shape != (1, 1):
            err(name, "آرایهٔ گیاه LTV در این گام نیست (D2)")
        nominal = a[3]
        obj2 = copy.deepcopy(a[0])
        md = obj2.data[0][0]["Model"].data[0][0]
        md["Plant"] = copy.deepcopy(plant)
        if isinstance(nominal, StructArray) \
                and nominal.shape == (1, 1) \
                and nominal.data[0][0]:
            md["Nominal"] = copy.deepcopy(nominal)
        rest = list(a[4:])
        out = call_builtin(it, "mpcmove",
                           [obj2, a[1]] + rest, 2)
        return multi_out(it, out)

    def b_move_multiple(it, a):
        name = "mpcmoveMultiple"
        if len(a) < 5 or len(a) > 8:
            err(name, "امضا (mpcobjArray,index,xc,ym,r[,v"
                      "[,options]]) است")
        objs, index = a[0], int(scalar(name, a[1], "index"))
        if isinstance(objs, CellArray):
            flat = [objs.data[i][j]
                    for i in range(objs.shape[0])
                    for j in range(objs.shape[1])]
        elif isinstance(objs, StructArray):
            flat = []
            for i in range(objs.shape[0]):
                for j in range(objs.shape[1]):
                    cell = StructArray(
                        objs.fields, [[objs.data[i][j]]])
                    flat.append(cell)
        else:
            err(name, "آرایهٔ کنترلر یا cell آن لازم است")
        if not 1 <= index <= len(flat):
            err(name, "index بیرون از آرایه است")
        out = call_builtin(it, "mpcmove",
                           [flat[index - 1]] + list(a[2:]), 2)
        return multi_out(it, out)

    # ---------- explicit MPC ----------
    def b_explicit_range(it, a):
        name = "generateExplicitRange"
        if len(a) != 1:
            err(name, "یک ورودی mpcobj")
        d = need_mpc(name, a[0])
        dims = plant_dims(d)
        nx, nmv, nmo = dims["nx"], len(dims["mv"]), len(dims["mo"])
        nmd = len(dims["md"])
        # controller states: plant + disturbance (one per MO)
        nstate = nx + nmo

        def rng(n):
            return struct({"Min": -np.ones((n, 1)),
                           "Max": np.ones((n, 1))})
        return struct({
            "State": rng(nstate),
            "Reference": rng(dims["ny"]),
            "ManipulatedVariable": rng(nmv),
            "MeasuredDisturbance": rng(nmd)})

    def b_explicit_options(it, a):
        name = "generateExplicitOptions"
        if len(a) != 1:
            err(name, "یک ورودی mpcobj")
        need_mpc(name, a[0])
        return struct({
            "polyreduction": "simple",
            "MaxRegions": np.array([[100000.0]]),
            "Tolerance": np.array([[1e-6]])})

    def b_generate_explicit(it, a):
        name = "generateExplicitMPC"
        if len(a) < 2 or len(a) > 3:
            err(name, "امضا (mpcobj,range[,opt]) است")
        need_mpc(name, a[0])
        if not isinstance(a[1], StructArray):
            err(name, "range ساختار generateExplicitRange باشد")
        opt = a[2] if len(a) > 2 else b_explicit_options(it, [a[0]])
        # unconstrained affine gain region (D1: full PWA
        # enumeration is not reproduced; mpcmoveExplicit
        # evaluates the exact QP law)
        sol = struct_array([{
            "A": np.zeros((0, 0)), "B": np.zeros((0, 1)),
            "F": np.zeros((1, 0)), "G": np.zeros((1, 1))}])
        return struct({
            "MpcClass": "explicitMPC",
            "MPC": a[0],
            "Range": a[1],
            "OptimizationOptions": opt,
            "PiecewiseAffineSolution": sol,
            "IsSimplified": np.array([[0.0]])})

    def b_move_explicit(it, a):
        name = "mpcmoveExplicit"
        if len(a) < 3 or len(a) > 6:
            err(name, "امضا (empcobj,xc,ym[,r[,v]]) است")
        d = sdict(name, a[0], "empcobj")
        if d.get("MpcClass") != "explicitMPC" or "MPC" not in d:
            err(name, "empcobj از generateExplicitMPC لازم است")
        out = call_builtin(it, "mpcmove",
                           [d["MPC"]] + list(a[1:]), 2)
        return multi_out(it, out + [np.array([[1.0]])])

    # ---------- code generation data ----------
    def state_struct(name, obj, xc=None):
        d = obj.data[0][0]
        dims = plant_dims(d)
        if xc is not None and isinstance(xc, StructArray) \
                and xc.shape == (1, 1):
            xd = xc.data[0][0]
            return struct({
                "Plant": np.asarray(xd["Plant"], float),
                "Disturbance": np.asarray(
                    xd.get("Disturbance", np.zeros((0, 1))),
                    float),
                "Noise": np.asarray(
                    xd.get("Noise", np.zeros((0, 1))), float),
                "LastMove": np.asarray(xd["LastMove"], float),
                "Covariance": np.asarray(
                    xd.get("Covariance", np.zeros((0, 0))),
                    float)})
        return struct({
            "Plant": np.zeros((dims["nx"], 1)),
            "Disturbance": np.zeros((len(dims["mo"]), 1)),
            "Noise": np.zeros((0, 1)),
            "LastMove": np.zeros((len(dims["mv"]), 1)),
            "Covariance": np.zeros((0, 0))})

    def b_get_codegen(it, a):
        name = "getCodeGenerationData"
        if not a:
            err(name, "ورودی کنترلر لازم است")
        first = a[0]
        if isinstance(first, StructArray) and first.shape == (1, 1) \
                and first.data[0][0].get("MpcClass") in (
                    "nlmpc", "nlmpcMultistage"):
            nl = first.data[0][0]
            dims = nl["Dimensions"].data[0][0]
            nx = int(np.asarray(dims["States"], float).ravel()[0])
            nmv = int(np.asarray(
                dims["ManipulatedVariables"], float).ravel()[0])
            ny = int(np.asarray(dims["Outputs"], float).ravel()[0])
            x0 = mat(name, a[1], "x0").ravel() if len(a) > 1 \
                and not is_empty(a[1]) else np.zeros(nx)
            mv0 = mat(name, a[2], "mv0").ravel() if len(a) > 2 \
                and not is_empty(a[2]) else np.zeros(nmv)
            params = a[3] if len(a) > 3 else CellArray([], (0, 0))
            core = struct({"MpcClass": "nlmpcCodeGen",
                           "Controller": first})
            online = struct({
                "ref": np.zeros((1, ny)),
                "md": np.zeros((1, 0)),
                "X0": np.zeros((0, 1)),
                "MV0": mv0.reshape(-1, 1),
                "Slack0": np.array([[0.0]]),
                "Parameters": params,
                "x0": x0.reshape(-1, 1)})
            return multi_out(it, [core, online])
        # linear / explicit
        obj = first
        if isinstance(first, StructArray) \
                and first.shape == (1, 1) \
                and first.data[0][0].get("MpcClass") \
                == "explicitMPC":
            obj = first.data[0][0]["MPC"]
        d = need_mpc(name, obj)
        dims = plant_dims(d)
        xc = None
        i = 1
        while i + 1 < len(a) + 1 and i < len(a):
            t = text_of(a[i]) if i < len(a) else None
            if t is not None and t.strip() == "InitialState" \
                    and i + 1 < len(a):
                xc = a[i + 1]
                i += 2
            elif t is not None and t.strip() in (
                    "DataType", "UseVariableHorizon",
                    "UseOnlineConstraints", "UseOnlineWeights",
                    "UseOnlineModel", "UseOnlineMVTarget"):
                i += 2
            else:
                err(name, "گزینهٔ نام-مقدار ناشناخته")
        config = struct({
            "MpcClass": "mpcCodeGen",
            "Controller": obj,
            "Ts": np.asarray(d.get("Ts", 1.0), float),
            "PredictionHorizon": np.asarray(
                d.get("PredictionHorizon", 10.0), float),
            "ControlHorizon": np.asarray(
                d.get("ControlHorizon", 2.0), float)})
        state = state_struct(name, obj, xc)
        online = struct({
            "signals": struct({
                "ym": np.zeros((len(dims["mo"]), 1)),
                "ref": np.zeros((1, dims["ny"])),
                "md": np.zeros((1, len(dims["md"]))),
                "mvTarget": np.zeros((1, len(dims["mv"]))),
                "externalMV": np.zeros((len(dims["mv"]), 1))}),
            "limits": struct({
                "umin": np.full((1, len(dims["mv"])), -np.inf),
                "umax": np.full((1, len(dims["mv"])), np.inf),
                "dumin": np.full((1, len(dims["mv"])), -np.inf),
                "dumax": np.full((1, len(dims["mv"])), np.inf),
                "ymin": np.full((1, dims["ny"]), -np.inf),
                "ymax": np.full((1, dims["ny"]), np.inf)}),
            "weights": struct({
                "ywt": np.zeros((0, 0)), "uwt": np.zeros((0, 0)),
                "duwt": np.zeros((0, 0))}),
            "horizons": struct({
                "PredictionHorizon": np.asarray(
                    d.get("PredictionHorizon", 10.0), float),
                "ControlHorizon": np.asarray(
                    d.get("ControlHorizon", 2.0), float)}),
            "model": struct({
                "A": dims["A"], "B": dims["B"],
                "C": dims["C"], "D": dims["D"]})})
        return multi_out(it, [config, state, online])

    def b_move_codegen(it, a):
        name = "mpcmoveCodeGeneration"
        if len(a) != 3:
            err(name, "امضا (configData,stateData,onlineData)")
        cfg = sdict(name, a[0], "configData")
        if "Controller" not in cfg:
            err(name, "configData از getCodeGenerationData باشد")
        obj = cfg["Controller"]
        sd = sdict(name, a[1], "stateData")
        od = sdict(name, a[2], "onlineData")
        sig = od["signals"].data[0][0] \
            if isinstance(od.get("signals"), StructArray) else {}
        ym = sig.get("ym", np.zeros((0, 0)))
        ref = sig.get("ref", np.zeros((0, 0)))
        md = sig.get("md", np.zeros((0, 0)))
        xc = struct({
            "Plant": np.asarray(sd["Plant"], float),
            "Disturbance": np.asarray(
                sd.get("Disturbance", np.zeros((0, 1))), float),
            "Noise": np.asarray(
                sd.get("Noise", np.zeros((0, 1))), float),
            "LastMove": np.asarray(sd["LastMove"], float),
            "Covariance": np.asarray(
                sd.get("Covariance", np.zeros((0, 0))), float),
            "MpcClass": "mpcstate"})
        opts = call_builtin(it, "mpcmoveopt", [], 1)
        lim = od["limits"].data[0][0] \
            if isinstance(od.get("limits"), StructArray) else {}
        od2 = opts.data[0][0]
        for src, dst in (("umin", "MVMin"), ("umax", "MVMax"),
                         ("dumin", "MVRateMin"),
                         ("dumax", "MVRateMax"),
                         ("ymin", "OutputMin"),
                         ("ymax", "OutputMax")):
            if src in lim:
                v = np.asarray(lim[src], float)
                if np.all(np.isfinite(v)):
                    od2[dst] = v
        args = [obj, xc, ym, ref,
                md if isinstance(md, np.ndarray) and md.size
                else np.zeros((0, 0)), opts]
        out = call_builtin(it, "mpcmove", args, 2)
        new_state = state_struct(name, obj, xc)
        return multi_out(it, [out[0], new_state, out[1]])

    # ---------- nonlinear MPC ----------
    def var_rows(n, rate=False):
        rows = []
        for _ in range(n):
            r = {"Min": np.array([[-np.inf]]),
                 "Max": np.array([[np.inf]]),
                 "ScaleFactor": np.array([[1.0]]),
                 "Name": ""}
            if rate:
                r["RateMin"] = np.array([[-np.inf]])
                r["RateMax"] = np.array([[np.inf]])
                r["Target"] = np.array([[0.0]])
            rows.append(r)
        return struct_array(rows) if rows else struct_array([])

    def parse_nl_dims(name, a, multistage=False):
        # nlmpc(nx,ny,nu) | nlmpc(nx,ny,'MV',i,'MD',j)
        # nlmpcMultistage(p,nx,nu) | (p,nx,'MV',i,'MD',j)
        if len(a) < 2:
            err(name, "ابعاد لازم است")
        first = int(scalar(name, a[0], "nx/p"))
        second = int(scalar(name, a[1], "ny/nx"))
        if multistage:
            p, nx, ny = first, second, second
            rest = a[2:]
        else:
            nx, ny, p = first, second, 10
            rest = a[2:]
        mv_idx, md_idx = None, []
        if rest and text_of(rest[0]) is None:
            nu = int(scalar(name, rest[0], "nu"))
            mv_idx = list(range(nu))
            rest = rest[1:]
        i = 0
        while i < len(rest):
            t = text_of(rest[i])
            if t is None or i + 1 >= len(rest):
                err(name, "جفت نام-مقدار 'MV'/'MD' لازم است")
            vals = [int(x) - 1 for x in
                    mat(name, rest[i + 1], t).ravel()]
            if t.strip().upper() == "MV":
                mv_idx = vals
            elif t.strip().upper() == "MD":
                md_idx = vals
            else:
                err(name, "فقط 'MV' و 'MD' مستند است")
            i += 2
        if mv_idx is None:
            err(name, "شمار MV لازم است")
        if nx < 1 or ny < 1 or not mv_idx or p < 1:
            err(name, "ابعاد مثبت باشند")
        if set(mv_idx) & set(md_idx):
            err(name, "MV و MD هم‌پوشانی ندارند")
        return p, nx, ny, mv_idx, md_idx

    def b_nlmpc(kind):
        def fn(it, a):
            name = kind
            ms = kind == "nlmpcMultistage"
            p, nx, ny, mv_idx, md_idx = parse_nl_dims(
                name, a, multistage=ms)
            nmv, nmd = len(mv_idx), len(md_idx)
            d = {
                "MpcClass": kind,
                "Ts": np.array([[0.1]]),
                "PredictionHorizon": np.array([[float(p)]]),
                "ControlHorizon": np.array([[2.0]]),
                "Dimensions": struct({
                    "States": np.array([[float(nx)]]),
                    "Outputs": np.array([[float(ny)]]),
                    "ManipulatedVariables":
                        np.array([[float(nmv)]]),
                    "MeasuredDisturbances":
                        np.array([[float(nmd)]])}),
                "Model": struct({
                    "StateFcn": np.zeros((0, 0)),
                    "OutputFcn": np.zeros((0, 0)),
                    "IsContinuousTime": np.array([[1.0]]),
                    "NumberOfParameters": np.array([[0.0]])}),
                "States": var_rows(nx),
                "OutputVariables": var_rows(ny),
                "ManipulatedVariables": var_rows(nmv, rate=True),
                "MeasuredDisturbances": var_rows(nmd),
                "Weights": struct({
                    "OutputVariables": np.ones((1, ny)),
                    "ManipulatedVariables": np.zeros((1, nmv)),
                    "ManipulatedVariablesRate":
                        0.1 * np.ones((1, nmv)),
                    "ECR": np.array([[100000.0]])}),
                "Optimization": struct({
                    "Solver": "fmincon",
                    "CustomCostFcn": np.zeros((0, 0)),
                    "CustomConstraintFcn": np.zeros((0, 0)),
                    "UseSuboptimalSolution": np.array([[0.0]])}),
                "Jacobian": struct({
                    "StateFcn": np.zeros((0, 0)),
                    "OutputFcn": np.zeros((0, 0))}),
                "Passivity": struct({
                    "UsePassivity": np.array([[0.0]])}),
                "MVIndex": np.array([mv_idx], float) + 1,
                "MDIndex": np.array([md_idx], float) + 1
                if md_idx else np.zeros((0, 0)),
            }
            d["OV"] = d["OutputVariables"]
            d["MV"] = d["ManipulatedVariables"]
            d["MD"] = d["MeasuredDisturbances"]
            return struct(d)
        return fn

    def nl_parts(name, v):
        d = sdict(name, v, "nlobj")
        if d.get("MpcClass") not in ("nlmpc", "nlmpcMultistage"):
            err(name, "nlobj از nlmpc/nlmpcMultistage لازم است")
        dims = d["Dimensions"].data[0][0]
        nx = int(np.asarray(dims["States"], float).ravel()[0])
        ny = int(np.asarray(dims["Outputs"], float).ravel()[0])
        nmv = int(np.asarray(
            dims["ManipulatedVariables"], float).ravel()[0])
        nmd = int(np.asarray(
            dims["MeasuredDisturbances"], float).ravel()[0])
        return d, nx, ny, nmv, nmd

    def rows_list(v, n):
        rows = []
        if isinstance(v, StructArray):
            rows = [v.data[i][j] for i in range(v.shape[0])
                    for j in range(v.shape[1])]
        while len(rows) < n:
            rows.append({})
        return rows[:n]

    def bound(rows, key, default):
        out = []
        for r in rows:
            v = r.get(key)
            out.append(float(np.asarray(v, float).ravel()[0])
                       if v is not None and not is_empty(v)
                       else default)
        return np.array(out, float)

    def call_fcn(it, name, fcn, args):
        if text_of(fcn) is not None:
            return it.call_named(text_of(fcn), args, 1)
        try:
            return it.call_handle(fcn, args, 1)
        except AttributeError:
            err(name, "دستگیرهٔ تابع (@f) لازم است")

    def nl_model(name, d):
        model = d["Model"].data[0][0]
        sf = model.get("StateFcn")
        if sf is None or is_empty(sf):
            err(name, "Model.StateFcn تنظیم نشده است")
        of = model.get("OutputFcn")
        cont = float(np.asarray(
            model.get("IsContinuousTime", 1.0), float).ravel()[0])
        npar = int(float(np.asarray(
            model.get("NumberOfParameters", 0.0),
            float).ravel()[0]))
        return sf, of, bool(cont), npar

    def nl_simulate(it, name, d, x0, U, md_seq, params):
        """U: (p,nmv) moves; returns X (p+1,nx), Y (p,ny)."""
        _, nx, ny, nmv, nmd = nl_parts(name, d and struct(d)) \
            if False else (None, *nl_dims_of(d))
        sf, of, cont, npar = nl_model(name, d)
        Ts = float(np.asarray(d.get("Ts", 0.1), float).ravel()[0])
        if Ts <= 0:
            err(name, "Ts مثبت باشد")
        p = U.shape[0]
        X = np.zeros((p + 1, nx))
        Y = np.zeros((p, ny))
        X[0] = x0

        def f_args(x, u, md):
            args = [x.reshape(-1, 1), u.reshape(-1, 1)]
            if nmd:
                args.append(md.reshape(-1, 1))
            args += list(params)
            return args

        def state_f(x, u, md):
            v = call_fcn(it, name, sf, f_args(x, u, md))
            return mat(name, v, "خروجی StateFcn").ravel()

        def out_f(x, u, md):
            if of is None or is_empty(of):
                return x[:ny].copy()
            v = call_fcn(it, name, of, f_args(x, u, md))
            return mat(name, v, "خروجی OutputFcn").ravel()

        for k in range(p):
            u = U[k]
            md = md_seq[k] if md_seq is not None \
                else np.zeros(nmd)
            if cont:
                # RK4 with 4 substeps
                x = X[k].copy()
                h = Ts / 4.0
                for _ in range(4):
                    k1 = state_f(x, u, md)
                    k2 = state_f(x + h / 2 * k1, u, md)
                    k3 = state_f(x + h / 2 * k2, u, md)
                    k4 = state_f(x + h * k3, u, md)
                    x = x + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
                X[k + 1] = x
            else:
                X[k + 1] = state_f(X[k], u, md)
            if len(X[k + 1]) != nx:
                err(name, "StateFcn باید nx مؤلفه بدهد")
            y = out_f(X[k + 1], u, md)
            if len(y) != ny:
                err(name, "OutputFcn باید ny مؤلفه بدهد")
            Y[k] = y
        return X, Y

    def nl_dims_of(d):
        dims = d["Dimensions"].data[0][0]
        return tuple(int(np.asarray(dims[k], float).ravel()[0])
                     for k in ("States", "Outputs",
                               "ManipulatedVariables",
                               "MeasuredDisturbances"))

    def weights_of(name, d, key, n, default):
        w = d.get("Weights")
        wd = w.data[0][0] if isinstance(w, StructArray) \
            and w.shape == (1, 1) else {}
        v = None
        for k in key:
            if k in wd and not is_empty(wd[k]):
                v = wd[k]
                break
        if v is None:
            return np.tile(np.asarray(default, float), (1, 1))
        a = mat(name, v, key[0])
        if np.any(a < 0):
            err(name, "وزن‌ها نامنفی‌اند")
        if a.size == 1:
            a = np.full((1, n), a.ravel()[0])
        if a.shape[1] != n:
            err(name, f"وزن {key[0]} باید {n} ستون داشته باشد")
        return a

    def expand_rows(a, p):
        if a.shape[0] >= p:
            return a[:p]
        return np.vstack([a, np.tile(a[-1], (p - a.shape[0], 1))])

    def b_nlmpcmove(it, a):
        name = "nlmpcmove"
        if len(a) < 3 or len(a) > 6:
            err(name, "امضا (nlobj,x,lastmv[,ref[,md[,options]]])")
        d, nx, ny, nmv, nmd = nl_parts(name, a[0])
        if d.get("MpcClass") == "nlmpcMultistage":
            err(name, "هزینه/قید مرحله‌ای چندمرحله‌ای در این "
                      "گام نیست (D4)")
        x0 = mat(name, a[1], "x").ravel()
        lastmv = mat(name, a[2], "lastmv").ravel()
        if len(x0) != nx or len(lastmv) != nmv:
            err(name, "x و lastmv اندازهٔ درست داشته باشند")
        p = int(float(np.asarray(
            d["PredictionHorizon"], float).ravel()[0]))
        ch = mat(name, d["ControlHorizon"],
                 "ControlHorizon").ravel()
        if len(ch) == 1:
            m = int(ch[0])
            blocks = [1] * min(m, p)
            if m < p:
                blocks.append(p - m)
        else:
            blocks, s = [], 0
            for bb in ch:
                bb = int(bb)
                if s + bb >= p:
                    blocks.append(p - s)
                    s = p
                    break
                blocks.append(bb)
                s += bb
            if s < p:
                blocks.append(p - s)
        ref = np.zeros((p, ny))
        if len(a) > 3 and not is_empty(a[3]):
            r = mat(name, a[3], "ref")
            if r.shape[1] != ny:
                if r.size == ny:
                    r = r.reshape(1, ny)
                else:
                    err(name, "ref باید ny ستون داشته باشد")
            ref = expand_rows(r, p)
        md_seq = None
        if len(a) > 4 and not is_empty(a[4]):
            if not nmd:
                err(name, "MD تعریف نشده است")
            mdm = mat(name, a[4], "md")
            if mdm.shape[1] != nmd:
                err(name, "md باید Nmd ستون داشته باشد")
            md_seq = expand_rows(mdm, p)
        opts = {}
        if len(a) > 5 and isinstance(a[5], StructArray) \
                and a[5].shape == (1, 1):
            opts = a[5].data[0][0]
        params = []
        if "Parameters" in opts and isinstance(
                opts["Parameters"], CellArray):
            ca = opts["Parameters"]
            params = [ca.data[i][j] for i in range(ca.shape[0])
                      for j in range(ca.shape[1])]
        wy = expand_rows(weights_of(
            name, d, ("OutputVariables", "OV"), ny,
            np.ones(ny)), p)
        wu = expand_rows(weights_of(
            name, d, ("ManipulatedVariables", "MV"), nmv,
            np.zeros(nmv)), p)
        wdu = expand_rows(weights_of(
            name, d, ("ManipulatedVariablesRate", "MVRate"), nmv,
            0.1 * np.ones(nmv)), p)
        mv_rows = rows_list(d.get("MV"), nmv)
        ov_rows = rows_list(d.get("OV"), ny)
        st_rows = rows_list(d.get("States"), nx)
        umin = bound(mv_rows, "Min", -np.inf)
        umax = bound(mv_rows, "Max", np.inf)
        dumin = bound(mv_rows, "RateMin", -np.inf)
        dumax = bound(mv_rows, "RateMax", np.inf)
        ymin = bound(ov_rows, "Min", -np.inf)
        ymax = bound(ov_rows, "Max", np.inf)
        xmin = bound(st_rows, "Min", -np.inf)
        xmax = bound(st_rows, "Max", np.inf)
        target = bound(mv_rows, "Target", 0.0)
        nb = len(blocks)
        # decision z: nb x nmv blocked moves
        def unpack(z):
            Z = z.reshape(nb, nmv)
            U = np.zeros((p, nmv))
            s = 0
            for i, bb in enumerate(blocks):
                U[s:s + bb] = Z[i]
                s += bb
            return U

        def cost(z):
            U = unpack(z)
            X, Y = nl_simulate(it, name, d, x0, U, md_seq,
                               params)
            du = np.diff(np.vstack([lastmv, U]), axis=0)
            return float(np.sum((wy * (Y - ref)) ** 2)
                         + np.sum((wu * (U - target)) ** 2)
                         + np.sum((wdu * du) ** 2))

        cons = []
        if np.any(np.isfinite(ymin)) or np.any(np.isfinite(ymax)):
            def y_ineq(z):
                U = unpack(z)
                _, Y = nl_simulate(it, name, d, x0, U, md_seq,
                                   params)
                return np.r_[(Y - ymin).ravel(),
                             (ymax - Y).ravel()]
            cons.append({"type": "ineq", "fun": y_ineq})
        if np.any(np.isfinite(xmin)) or np.any(np.isfinite(xmax)):
            def x_ineq(z):
                U = unpack(z)
                X, _ = nl_simulate(it, name, d, x0, U, md_seq,
                                   params)
                return np.r_[(X[1:] - xmin).ravel(),
                             (xmax - X[1:]).ravel()]
            cons.append({"type": "ineq", "fun": x_ineq})
        # rate constraints as linear inequalities on z
        rows, rhs = [], []
        for i in range(nb):
            for j in range(nmv):
                prev = lastmv[j] if i == 0 else None
                for sign, lim in ((1, dumax[j]), (-1, -dumin[j])):
                    if not np.isfinite(lim):
                        continue
                    row = np.zeros(nb * nmv)
                    row[i * nmv + j] = sign
                    c = lim
                    if i == 0:
                        c = lim + sign * prev
                    else:
                        row[(i - 1) * nmv + j] = -sign
                    rows.append(row)
                    rhs.append(c)
        if rows:
            Rm, rv = np.array(rows), np.array(rhs)
            cons.append({"type": "ineq",
                         "fun": lambda z: rv - Rm @ z,
                         "jac": lambda z: -Rm})
        z0 = np.tile(np.clip(lastmv, umin, umax), nb)
        if "InitialGuess" in opts and not is_empty(
                opts["InitialGuess"]):
            g = mat(name, opts["InitialGuess"],
                    "InitialGuess").ravel()
            if len(g) == nb * nmv:
                z0 = g.copy()
        bnds = [(umin[j], umax[j]) for _ in range(nb)
                for j in range(nmv)]
        opt = lazy_import("scipy.optimize")
        res = opt.minimize(cost, z0, method="SLSQP",
                           bounds=bnds, constraints=cons,
                           options={"maxiter": 500,
                                    "ftol": 1e-12})
        z = res.x
        U = unpack(z)
        X, Y = nl_simulate(it, name, d, x0, U, md_seq, params)
        feas = np.all(U >= umin - 1e-7) and np.all(
            U <= umax + 1e-7)
        flag = 1.0 if (res.success and feas) else (
            0.0 if feas else -1.0)
        mv = U[0].reshape(-1, 1) if flag >= 0 \
            else lastmv.reshape(-1, 1)
        Ts = float(np.asarray(d.get("Ts", 0.1), float).ravel()[0])
        info = struct({
            "Xopt": X, "MVopt": U, "Yopt": Y,
            "Topt": (Ts * np.arange(p + 1)).reshape(-1, 1),
            "Cost": np.array([[cost(z)]]),
            "ExitFlag": np.array([[flag]]),
            "Iterations": np.array([[float(res.nit)]])})
        new_opts = struct({
            "MpcClass": "nlmpcmoveopt",
            "InitialGuess": z.reshape(1, -1),
            "MVTarget": target.reshape(1, -1),
            "Parameters": opts.get("Parameters",
                                   CellArray([], (0, 0)))})
        return multi_out(it, [mv, new_opts, info])

    def b_nlmpcmoveopt(it, a):
        name = "nlmpcmoveopt"
        if a:
            err(name, "بی‌ورودی است")
        return struct({
            "MpcClass": "nlmpcmoveopt",
            "InitialGuess": np.zeros((0, 0)),
            "MVTarget": np.zeros((0, 0)),
            "Parameters": CellArray([], (0, 0))})

    def b_validate(it, a):
        name = "validateFcns"
        if len(a) < 3 or len(a) > 5:
            err(name, "امضا (nlobj,x,u[,md[,params]])")
        d, nx, ny, nmv, nmd = nl_parts(name, a[0])
        x = mat(name, a[1], "x").ravel()
        u = mat(name, a[2], "u").ravel()
        if len(x) != nx or len(u) != nmv:
            err(name, "x و u اندازهٔ درست داشته باشند")
        md = np.zeros(nmd)
        if len(a) > 3 and not is_empty(a[3]):
            if isinstance(a[3], StructArray):
                md = np.zeros(nmd)  # simdata form
            else:
                md = mat(name, a[3], "md").ravel()
                if len(md) != nmd:
                    err(name, "md اندازهٔ درست داشته باشد")
        params = []
        if len(a) > 4:
            if isinstance(a[4], CellArray):
                ca = a[4]
                params = [ca.data[i][j]
                          for i in range(ca.shape[0])
                          for j in range(ca.shape[1])]
            elif not is_empty(a[4]):
                params = [a[4]]
        sf, of, cont, npar = nl_model(name, d)
        args = [x.reshape(-1, 1), u.reshape(-1, 1)]
        if nmd:
            args.append(md.reshape(-1, 1))
        args += params
        dx = mat(name, call_fcn(it, name, sf, args),
                 "خروجی StateFcn").ravel()
        if len(dx) != nx or not np.all(np.isfinite(dx)):
            err(name, "StateFcn باید nx مقدار متناهی بدهد")
        if of is not None and not is_empty(of):
            y = mat(name, call_fcn(it, name, of, args),
                    "خروجی OutputFcn").ravel()
            if len(y) != ny or not np.all(np.isfinite(y)):
                err(name, "OutputFcn باید ny مقدار متناهی بدهد")
        return struct({
            "StateFcn": "OK", "OutputFcn": "OK",
            "Valid": np.array([[1.0]])})

    def b_sim_data(it, a):
        name = "getSimulationData"
        if len(a) != 1:
            err(name, "یک ورودی msobj")
        d, nx, ny, nmv, nmd = nl_parts(name, a[0])
        return struct({"InitialGuess": np.zeros((0, 0))})

    def b_nl_move_codegen(it, a):
        name = "nlmpcmoveCodeGeneration"
        if len(a) != 4:
            err(name, "امضا (coreData,x,lastMV,onlineData)")
        core = sdict(name, a[0], "coreData")
        if "Controller" not in core:
            err(name, "coreData از getCodeGenerationData باشد")
        od = sdict(name, a[3], "onlineData")
        opts = struct({
            "MpcClass": "nlmpcmoveopt",
            "InitialGuess": np.zeros((0, 0)),
            "MVTarget": np.zeros((0, 0)),
            "Parameters": od.get("Parameters",
                                 CellArray([], (0, 0)))})
        ref = od.get("ref", np.zeros((0, 0)))
        md = od.get("md", np.zeros((0, 0)))
        out = b_nlmpcmove(it, [core["Controller"], a[1], a[2],
                               ref, md, opts])
        # b_nlmpcmove used multi_out with caller nout; rebuild
        if isinstance(out, tuple):
            mv, new_opts, info = out[0], out[1], out[2] \
                if len(out) > 2 else None
        else:
            mv, new_opts, info = out, opts, None
        new_online = copy.deepcopy(a[3])
        if isinstance(new_opts, StructArray):
            new_online.data[0][0]["X0"] = \
                new_opts.data[0][0].get("InitialGuess",
                                        np.zeros((0, 0)))
        return multi_out(it, [mv, new_online, info])

    # ---------- analysis ----------
    def b_cloffset(it, a):
        name = "cloffset"
        if len(a) != 1:
            err(name, "یک ورودی mpcobj")
        d = need_mpc(name, a[0])
        dims = plant_dims(d)
        nmo, nmv = len(dims["mo"]), len(dims["mv"])
        # default integrator output-disturbance model gives
        # zero steady-state offset on measured outputs when
        # the plant DC gain can reach them
        A, B, C = dims["A"], dims["B"], dims["C"]
        try:
            G = C @ np.linalg.solve(
                np.eye(dims["nx"]) - A, B[:, dims["mv"]]) \
                + dims["D"][:, dims["mv"]]
        except np.linalg.LinAlgError:
            G = np.zeros((dims["ny"], nmv))
        Gm = G[dims["mo"]]
        if np.linalg.matrix_rank(Gm, tol=1e-9) >= min(nmo, nmv) \
                and nmv >= 1:
            return np.zeros((nmo, nmo))
        # unreachable outputs: sensitivity of the steady
        # target problem min ||y-r||^2 s.t. y=Gm u + d
        P = Gm @ np.linalg.pinv(Gm)
        return np.eye(nmo) - P

    def b_review(it, a):
        name = "review"
        if len(a) != 1:
            err(name, "یک ورودی mpcobj")
        d = need_mpc(name, a[0])
        dims = plant_dims(d)
        poles = np.linalg.eigvals(dims["A"]) \
            if dims["nx"] else np.zeros(0)
        stable = bool(np.all(np.abs(poles) < 1.0)) \
            if len(poles) else True
        p = float(np.asarray(
            d.get("PredictionHorizon", 10.0), float).ravel()[0])
        issues = []
        if not stable:
            issues.append("plant unstable")
        if p < 1:
            issues.append("prediction horizon")
        mv_rows = rows_list(d.get("MV"), len(dims["mv"]))
        if np.any(bound(mv_rows, "Min", -np.inf)
                  > bound(mv_rows, "Max", np.inf)):
            issues.append("MV bounds")
        return struct({
            "Stable": np.array([[1.0 if stable else 0.0]]),
            "MaxPoleMagnitude": np.array(
                [[float(np.max(np.abs(poles))) if len(poles)
                  else 0.0]]),
            "Issues": "; ".join(issues),
            "Valid": np.array([[0.0 if issues else 1.0]])})

    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("mpcActiveSetSolver", b_qp_solver("mpcActiveSetSolver"),
        "[x,exitflag,iA,lambda] = mpcActiveSetSolver(H,f,A,b,"
        "Aeq,beq,iA0,options)\nQP با Ax<=b؛ H مثبت‌معین؛ با "
        "UseHessianAsInput=false ورودی Linv است.\n"
        "مثال: [x,flag]=mpcActiveSetSolver(2,-2,1,0.5,zeros(0,1),"
        "zeros(0,1),false,mpcActiveSetOptions)", (-1, 4))
    reg("mpcInteriorPointSolver",
        b_qp_solver("mpcInteriorPointSolver"),
        "[x,exitflag,feasible,lambda] = "
        "mpcInteriorPointSolver(H,f,A,b,Aeq,beq,x0,options)\n"
        "QP نقطهٔ درونی با Ax<=b و Aeq x=beq.\n"
        "مثال: [x,flag]=mpcInteriorPointSolver(2,-2,1,0.5,"
        "zeros(0,1),zeros(0,1),0,mpcInteriorPointOptions)",
        (-1, 4))
    reg("mpcActiveSetOptions", options_fn("mpcActiveSetOptions"),
        "options = mpcActiveSetOptions(type)\nپیش‌فرض: "
        "MaxIterations=200 و ConstraintTolerance=1e-6.\n"
        "مثال: o=mpcActiveSetOptions; s=o.MaxIterations", (0, 1))
    reg("mpcInteriorPointOptions",
        options_fn("mpcInteriorPointOptions"),
        "options = mpcInteriorPointOptions(type)\nپیش‌فرض: "
        "MaxIterations=50 و تلرانس‌های 1e-6/1e-8.\n"
        "مثال: o=mpcInteriorPointOptions; s=o.MaxIterations",
        (0, 1))
    reg("mpcqpsolver", b_qp_solver("mpcqpsolver"),
        "[x,exitflag,iA,lambda] = mpcqpsolver(Linv,f,A,b,Aeq,"
        "beq,iA0,options)\nصورت کهنه: Ax>=b و Linv وارون "
        "چولسکی پایینی H.\n"
        "مثال: [x,flag]=mpcqpsolver(1/sqrt(2),-2,-1,-0.5,[],[],"
        "false,mpcqpsolverOptions)", (-1, 4))
    reg("mpcqpsolverOptions", options_fn("mpcqpsolverOptions"),
        "options = mpcqpsolverOptions(type)\nپیش‌فرض کهنه: "
        "MaxIter=200 و FeasibilityTol=1e-6.\n"
        "مثال: o=mpcqpsolverOptions; s=o.MaxIter", (0, 1))
    reg("setCustomSolver", b_set_custom_solver,
        "setCustomSolver(mpcobj,'quadprog')\nحل‌گر سفارشی "
        "quadprog را برای شبیه‌سازی و تولید کد می‌نشاند.\n"
        "مثال: obj=mpc(ss(0.8,0.5,0.25,0,1)); "
        "setCustomSolver(obj,'quadprog'); s=1", (-1, 1))
    reg("mpcmoveAdaptive", b_move_adaptive,
        "[mv,info] = mpcmoveAdaptive(mpcobj,xc,plant,nominal,"
        "ym,r,v,options)\nمدل گیاه و نقطهٔ نامی به‌روز در هر "
        "بازه.\n"
        "مثال: plant=ss(0.8,0.5,0.25,0,1); obj=mpc(plant); "
        "xc=mpcstate(obj); u=mpcmoveAdaptive(obj,xc,plant,"
        "obj.Model.Nominal,0,1); s=u", (-1, 2))
    reg("mpcmoveMultiple", b_move_multiple,
        "[mv,info] = mpcmoveMultiple(mpcobjArray,index,xc,ym,"
        "r,v,options)\nکنترلر index از آرایهٔ زمان‌بندی‌شده.\n"
        "مثال: obj=mpc(ss(0.8,0.5,0.25,0,1)); xc=mpcstate(obj); "
        "u=mpcmoveMultiple({obj},1,xc,0,1); s=u", (-1, 2))
    reg("generateExplicitRange", b_explicit_range,
        "range = generateExplicitRange(mpcobj)\nکران پارامترهای "
        "MPC صریح: State و Reference و ManipulatedVariable و "
        "MeasuredDisturbance.\n"
        "مثال: r=generateExplicitRange(mpc(ss(0.8,0.5,0.25,0,1)));"
        " s=r.Reference.Max(1)", (1, 1))
    reg("generateExplicitOptions", b_explicit_options,
        "opt = generateExplicitOptions(mpcobj)\nگزینه‌های "
        "تولید MPC صریح.\n"
        "مثال: o=generateExplicitOptions(mpc(ss(0.8,0.5,0.25,0,1)));"
        " s=o.MaxRegions", (1, 1))
    reg("generateExplicitMPC", b_generate_explicit,
        "empcobj = generateExplicitMPC(mpcobj,range,opt)\n"
        "تبدیل MPC ضمنی به صریح.\n"
        "مثال: obj=mpc(ss(0.8,0.5,0.25,0,1)); "
        "e=generateExplicitMPC(obj,generateExplicitRange(obj));"
        " s=e.IsSimplified", (-1, 1))
    reg("mpcmoveExplicit", b_move_explicit,
        "[mv,info,region] = mpcmoveExplicit(empcobj,xc,ym,r,v)\n"
        "حرکت بهینهٔ MPC صریح.\n"
        "مثال: obj=mpc(ss(0.8,0.5,0.25,0,1)); "
        "e=generateExplicitMPC(obj,generateExplicitRange(obj));"
        " xc=mpcstate(obj); u=mpcmoveExplicit(e,xc,0,1); s=u",
        (-1, 3))
    reg("getCodeGenerationData", b_get_codegen,
        "[configData,stateData,onlineData] = "
        "getCodeGenerationData(mpcobj)\n[coreData,onlineData] = "
        "getCodeGenerationData(nlobj,x0,mv0,params)\n"
        "مثال: [c,s,o]=getCodeGenerationData(mpc(ss(0.8,0.5,0.25,"
        "0,1))); s2=o.signals.ref(1)", (-1, 3))
    reg("mpcmoveCodeGeneration", b_move_codegen,
        "[mv,newStateData,info] = mpcmoveCodeGeneration("
        "configData,stateData,onlineData)\nحرکت MPC با ساختارهای "
        "تولید کد.\n"
        "مثال: [c,s,o]=getCodeGenerationData(mpc(ss(0.8,0.5,0.25,"
        "0,1))); o.signals.ref=1; [u,s]=mpcmoveCodeGeneration"
        "(c,s,o); s2=u", (3, 3))
    reg("nlmpcmoveCodeGeneration", b_nl_move_codegen,
        "[mv,newOnlineData,info] = nlmpcmoveCodeGeneration("
        "coreData,x,lastMV,onlineData)\nحرکت NLMPC با ساختارهای "
        "تولید کد.\n"
        "مثال: nl=nlmpc(1,1,1); nl.Model.StateFcn=@(x,u) 0.8*x+u;"
        " nl.Model.IsContinuousTime=false; [c,o]="
        "getCodeGenerationData(nl,0,0); o.ref=1; [u,o]="
        "nlmpcmoveCodeGeneration(c,0,0,o); s=u", (4, 3))
    reg("nlmpc", b_nlmpc("nlmpc"),
        "nlobj = nlmpc(nx,ny,nu) | nlmpc(nx,ny,'MV',i,'MD',j)\n"
        "افق پیش‌بینی 10 و کنترل 2؛ Model.StateFcn/OutputFcn "
        "تنظیم شود.\n"
        "مثال: nl=nlmpc(2,1,1); s=nl.PredictionHorizon", (-1, 1))
    reg("nlmpcMultistage", b_nlmpc("nlmpcMultistage"),
        "msobj = nlmpcMultistage(p,nx,nu)\nMPC غیرخطی "
        "چندمرحله‌ای با p مرحله.\n"
        "مثال: ms=nlmpcMultistage(7,1,1); "
        "s=ms.PredictionHorizon", (-1, 1))
    reg("nlmpcmove", b_nlmpcmove,
        "[mv,nloptions,info] = nlmpcmove(nlobj,x,lastmv,ref,"
        "md,options)\nهزینهٔ استاندارد وزن‌های مربع‌شده و قیود "
        "MV/OV/States.\n"
        "مثال: nl=nlmpc(1,1,1); nl.Model.StateFcn=@(x,u) 0.8*x+u;"
        " nl.Model.IsContinuousTime=false; u=nlmpcmove(nl,0,0,1);"
        " s=u", (-1, 3))
    reg("nlmpcmoveopt", b_nlmpcmoveopt,
        "options = nlmpcmoveopt\nگزینه‌های nlmpcmove: "
        "InitialGuess و MVTarget و Parameters.\n"
        "مثال: o=nlmpcmoveopt; s=1", (0, 1))
    reg("validateFcns", b_validate,
        "validateFcns(nlobj,x,u,md,params)\nابعاده و متناهی‌بودن "
        "StateFcn/OutputFcn را وارسی می‌کند.\n"
        "مثال: nl=nlmpc(1,1,1); nl.Model.StateFcn=@(x,u) x+u; "
        "v=validateFcns(nl,0,0); s=v.Valid", (-1, 1))
    reg("getSimulationData", b_sim_data,
        "simdata = getSimulationData(msobj)\nساختار دادهٔ "
        "شبیه‌سازی چندمرحله‌ای با InitialGuess.\n"
        "مثال: d=getSimulationData(nlmpcMultistage(7,1,1)); s=1",
        (1, 1))
    reg("cloffset", b_cloffset,
        "dcgain = cloffset(mpcobj)\nبهرهٔ DC حلقه‌بسته از "
        "اغتشاش خروجی به خروجی اندازه‌گیری‌شده؛ مدل اغتشاش "
        "انتگرال‌گیر یعنی صفر.\n"
        "مثال: s=cloffset(mpc(ss(0.8,0.5,0.25,0,1)))", (1, 1))
    reg("review", b_review,
        "review(mpcobj)\nوارسی خطای طراحی و پایداری کنترلر.\n"
        "مثال: r=review(mpc(ss(0.8,0.5,0.25,0,1))); s=r.Stable",
        (1, 1))
    return S
