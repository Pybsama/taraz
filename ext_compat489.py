"""گام ۴۸۹ (Lane 1) — بستن/داوری نقص‌های D1 تا D8 در fuzz486-fa.md.

سند هر حکم صفحه‌های رسمی MathWorks خوانده‌شده در ۲۰۲۶-۱۲-۲۶
است: mpc و mpcmove و mpcstate/mpcmoveopt و mpcprops و
getEstimator و setEstimator و mpcsimopt و Specify Constraints و
Specify Scale Factors و مثال‌های Design MPC Controller at the
Command Line و MISO. ثبت خودکار ext_compat است؛ پس از
ext_fuzz486 و ext_compat485 بار می‌شود و mr.py دست نخورد.

حکم‌ها: D1 بسته شد (dispatch بر شمار/نوع ورودی: نه ورودی عددی
همان mpc گام ۴۳۱، یک تا هشت ورودی با گیاه ساختاری سازندهٔ
مستند mpc(plant,ts,P,M,W,MV,OV,DV) با پیش‌فرض‌های افق ۱۰ و ۲).
D2 بسته شد (mpcmove حالت xc را درجا به‌روز می‌کند: LastMove و
Plant پیش‌بینی گام بعد؛ class و isa برای mpc و mpcstate و
mpcmoveopt و mpcsimopt درست است؛ شیء همچنان ساختار-پشتوانه با
فیلد نشانهٔ MpcClass است — ماندهٔ صادقانه). D3 بسته شد
(تخمین‌گر کالمن ماندگار روی حالت گسترش‌یافتهٔ گیاه+اغتشاش
خروجی انتگرال‌گیر، نویز سفید واریانس واحد و نویز اندازه‌گیری
بهرهٔ واحد مستند، بهره از DARE و L=A*M مستند و Covariance
ماتریس nx+nmo؛ اغتشاش ورودی UD در حالت گسترش‌یافته نیست —
مانده). D4 نیمه‌بسته (setoutdist و setindist و getEstimator و
setEstimator و mpcprops و mpcsimopt ساخته شد؛ review و
cloffset و mpcmoveAdaptive و mpcmoveMultiple و
mpcmoveExplicit غایب ماندند). D5 نیمه‌بسته (قید نرم با یک
متغیر شل ε و گسترش کران‌ها به اندازهٔ ECR*ε و هزینهٔ
(Weights.ECR*ε)^2 — مربع‌بودن وزن شل استنباط از قاعدهٔ وزن‌های
مربع‌شده است — و ScaleFactor با تقسیم وزن‌ها بر مقیاس مستند؛
پین D5 با ECR=0.01 و وزن پیش‌فرض 1e5*max عملاً سخت می‌ماند و
expectedFailure می‌ماند). D6 رد شد چون پین خلاف سند است
(mv ستون Nmv مستند است). D7 رد شد چون پین خلاف سند است
(سطر نخست v جاری است و گذار حالت همان را می‌خواند؛ جملهٔ D
خروجی گام بعد در پیاده‌سازی سطر جاری را می‌خواند نه سطر بعد —
ماندهٔ ثبت‌شده). D8 بسته شد (mpcmoveopt برهنه و class آن و
mpcverbosity برهنه).
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    CellArray = H["CellArray"]
    StructArray = H["StructArray"]
    StringArray = H["StringArray"]
    multi_out = H["multi_out"]
    cat = "کنترل و سیستم"

    import mr as _mr
    ORIG = {n: _mr.BUILTINS[n] for n in (
        "mpc", "mpcmove", "mpcstate", "mpcmoveopt",
        "mpcverbosity", "class", "isa") if n in _mr.BUILTINS}
    ORIG_HELP = {n: _mr.BUILTIN_HELP.get(n, "") for n in ORIG}

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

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
        if a.ndim != 2 or (finite and not np.all(np.isfinite(a))):
            err(name, f"{what} ماتریس عددی حقیقی متناهی است")
        return a

    def is_empty(v):
        return isinstance(v, np.ndarray) and v.size == 0

    def struct(d):
        return StructArray(list(d.keys()), [[dict(d)]])

    def sdict(name, v, what):
        if not isinstance(v, StructArray) or v.shape != (1, 1):
            err(name, f"{what} ساختار اسکالر است")
        return v.data[0][0]

    def field(d, *names, default=None):
        for n in names:
            if n in d:
                return d[n]
        return default

    def scalar(name, v, what, positive=False):
        a = mat(name, v, what)
        if a.size != 1 or (positive and a.ravel()[0] <= 0):
            err(name, f"{what} اسکالر {'مثبت ' if positive else ''}است")
        return float(a.ravel()[0])

    def vec(name, v, n, what):
        a = mat(name, v, what)
        if a.size == 1 and n != 1:
            return np.full(n, a.ravel()[0])
        if a.size != n or min(a.shape) != 1:
            err(name, f"{what} بردار {n} عنصری است")
        return a.ravel().copy()

    def rows_of(v, n):
        rows = []
        if isinstance(v, StructArray):
            rows = [dict(v.data[i][j])
                    for i in range(v.shape[0])
                    for j in range(v.shape[1])][:n]
        while len(rows) < n:
            rows.append({})
        return rows

    def struct_array(rows):
        fields = []
        for r in rows:
            for k in r:
                if k not in fields:
                    fields.append(k)
        data = [[{k: r.get(k, np.zeros((0, 0))) for k in fields}
                 for r in rows]]
        return StructArray(fields, data)

    # ---------- plant parsing (mirrors ext_fuzz486) ----------
    def plant_of(name, v):
        d = sdict(name, v, "plant")
        for f in ("A", "B", "C", "D"):
            if f not in d:
                err(name, "plant مدل ss با A و B و C و D است")
        A, B = mat(name, d["A"], "A"), mat(name, d["B"], "B")
        C, D = mat(name, d["C"], "C"), mat(name, d["D"], "D")
        nx, nu, ny = A.shape[0], B.shape[1], C.shape[0]
        if A.shape[1] != nx or B.shape[0] != nx or \
                C.shape[1] != nx or D.shape != (ny, nu):
            err(name, "اندازه‌های A و B و C و D نمی‌خوانند")
        ts = scalar(name, d["Ts"], "Ts") if "Ts" in d else 0.0

        def group(key):
            g = field(d, key)
            return g.data[0][0] if isinstance(g, StructArray) \
                and g.shape == (1, 1) else {}

        def idx(g, names, default):
            v = field(g, *names)
            if v is None or is_empty(v):
                return list(default)
            return [int(x) - 1
                    for x in mat(name, v, names[0]).ravel()]

        ig, og = group("InputGroup"), group("OutputGroup")
        return {"raw": d, "A": A, "B": B, "C": C, "D": D,
                "Ts": ts, "nx": nx, "nu": nu, "ny": ny,
                "mv": idx(ig, ("ManipulatedVariables", "MV"),
                          range(nu)),
                "md": idx(ig, ("MeasuredDisturbances", "MD"), []),
                "ud": idx(ig, ("UnmeasuredDisturbances", "UD"), []),
                "mo": idx(og, ("MeasuredOutputs", "MO"), range(ny)),
                "uo": idx(og, ("UnmeasuredOutputs", "UO"), [])}

    def controller_dict(name, v):
        d = sdict(name, v, "mpcobj")
        model = field(d, "Model")
        if model is None:
            err(name, "mpcobj.Model.Plant لازم است")
        md = sdict(name, model, "Model")
        if "Plant" not in md:
            err(name, "mpcobj.Model.Plant لازم است")
        return d, md, plant_of(name, md["Plant"])

    def nominal(name, md, pl):
        nom = {"X": np.zeros(pl["nx"]), "U": np.zeros(pl["nu"]),
               "Y": np.zeros(pl["ny"])}
        nd = field(md, "Nominal")
        if isinstance(nd, StructArray) and nd.shape == (1, 1):
            for k in nom:
                if k in nd.data[0][0] and \
                        not is_empty(nd.data[0][0][k]):
                    nom[k] = vec(name, nd.data[0][0][k],
                                 len(nom[k]), f"Nominal.{k}")
        return nom

    # ---------- estimator (D3) ----------
    def estimator(name, d, md, pl, force=False):
        """Extended plant+output-disturbance steady-state Kalman.

        Documented defaults: integrator output disturbance on
        each measured output driven by unit-variance white
        noise, measurement noise of unity gain; gains from the
        discrete algebraic Riccati equation, L = A*M.
        Returns dict or None for custom estimation.
        """
        if text_of(field(d, "EstimatorMode", default="")) == \
                "custom":
            return None
        # A hand-built struct controller (the step-486 shim) has
        # no estimator configuration: its xc is taken as given,
        # like custom estimation.  The Kalman estimator belongs
        # to objects from the mpc constructor (EstimatorMode
        # present) or an explicit setEstimator call.
        if not force and "EstimatorMode" not in d and \
                "EstimatorM" not in d:
            return None
        nx, nmo = pl["nx"], len(pl["mo"])
        A = np.zeros((nx + nmo, nx + nmo))
        A[:nx, :nx] = pl["A"]
        A[nx:, nx:] = np.eye(nmo)
        Cm = np.zeros((nmo, nx + nmo))
        if nmo:
            Cm[:, :nx] = pl["C"][pl["mo"]]
            Cm[:, nx:] = np.eye(nmo)
        Bu = np.vstack([pl["B"][:, pl["mv"]],
                        np.zeros((nmo, len(pl["mv"])))])
        Bv = np.vstack([pl["B"][:, pl["md"]],
                        np.zeros((nmo, len(pl["md"])))])
        Dvm = pl["D"][np.ix_(pl["mo"], pl["md"])] \
            if nmo and pl["md"] else np.zeros((nmo, len(pl["md"])))
        stored_m = field(d, "EstimatorM")
        if stored_m is not None and not is_empty(stored_m):
            M = mat(name, stored_m, "M")
            stored_l = field(d, "EstimatorL")
            L = mat(name, stored_l, "L") \
                if stored_l is not None and not is_empty(stored_l) \
                else A @ M
            return {"A": A, "Cm": Cm, "Bu": Bu, "Bv": Bv,
                    "Dvm": Dvm, "L": L, "M": M, "P": None}
        P = np.zeros((nx + nmo, nx + nmo))
        M = np.zeros((nx + nmo, nmo))
        if nmo:
            try:
                from scipy.linalg import solve_discrete_are
                Q = np.zeros_like(A)
                Q[nx:, nx:] = np.eye(nmo)
                P = solve_discrete_are(A.T, Cm.T, Q, np.eye(nmo))
                S = Cm @ P @ Cm.T + np.eye(nmo)
                M = P @ Cm.T @ np.linalg.inv(S)
            except Exception:
                P = np.zeros_like(A)
                M = np.zeros((nx + nmo, nmo))
        return {"A": A, "Cm": Cm, "Bu": Bu, "Bv": Bv,
                "Dvm": Dvm, "L": A @ M, "M": M, "P": P}

    # ---------- D1: mpc constructor dispatch ----------
    def default_weights(pl):
        nmv, ny = len(pl["mv"]), pl["ny"]
        if ny <= nmv:
            ov = np.ones((1, ny))
        else:
            ov = np.zeros((1, ny))
            for j in (list(pl["mo"]) + list(pl["uo"]))[:nmv]:
                ov[0, j] = 1.0
        return {"MV": np.zeros((1, nmv)),
                "MVRate": np.full((1, nmv), 0.1),
                "OV": ov,
                "ECR": np.array([[1e5 * max(1.0, float(
                    np.max(ov)) if ov.size else 1.0)]])}

    def b_mpc(it, args):
        name = "mpc"
        # step-431 signature: nine numeric arguments
        if len(args) == 9 and not isinstance(args[0], StructArray):
            return ORIG["mpc"](it, args)
        if not 1 <= len(args) <= 8:
            err(name, "mpc(plant,ts,P,M,W,MV,OV,DV) است؛ صورت "
                      "نه‌ورودی عددی گام ۴۳۱ نیز هست")
        first = sdict(name, args[0], "plant")
        if "Plant" in first and "A" not in first:
            model = dict(first)
            plant_raw = model["Plant"]
        else:
            plant_raw = args[0]
            model = {"Plant": plant_raw}
        pl = plant_of(name, plant_raw)
        if not pl["mv"]:
            err(name, "دست‌کم یک MV لازم است")
        if np.any(np.abs(pl["D"][:, pl["mv"]]) > 0):
            err(name, "feedthrough مستقیم MV به خروجی پشتیبانی "
                      "نمی‌شود (مستند)")
        ts = pl["Ts"]
        if len(args) > 1 and not is_empty(args[1]):
            ts = scalar(name, args[1], "ts", positive=True)
        if ts <= 0:
            err(name, "Ts مثبت لازم است؛ plant.Ts نامثبت است و "
                      "ts داده نشده (مستند)")
        p = 10
        if len(args) > 2 and not is_empty(args[2]):
            p = int(scalar(name, args[2], "P", positive=True))
            if float(args[2].ravel()[0]) != p \
                    if isinstance(args[2], np.ndarray) else False:
                err(name, "P عدد صحیح مثبت است")
        ch = np.array([[2.0]]) if p >= 2 else np.array([[1.0]])
        if len(args) > 3 and not is_empty(args[3]):
            ch = mat(name, args[3], "M")
            if np.any(ch < 1) or np.any(ch != np.round(ch)):
                err(name, "M عدد صحیح مثبت یا بردار بلوک‌هاست")
            if ch.size == 1 and ch.ravel()[0] > p:
                err(name, "ControlHorizon از PredictionHorizon "
                          "بزرگ‌تر نیست")
            ch = ch.reshape(1, -1)
        weights = default_weights(pl)
        if len(args) > 4 and not is_empty(args[4]):
            wd = sdict(name, args[4], "W")
            for k, aliases in (
                    ("MV", ("ManipulatedVariables", "MV")),
                    ("MVRate",
                     ("ManipulatedVariablesRate", "MVRate")),
                    ("OV", ("OutputVariables", "OV")),
                    ("ECR", ("ECR",))):
                v = field(wd, *aliases)
                if v is not None and not is_empty(v):
                    weights[k] = v
        nmv, ny = len(pl["mv"]), pl["ny"]
        ndv = len(pl["md"]) + len(pl["ud"])

        def var_rows(idx, n, defaults):
            if len(args) > idx and not is_empty(args[idx]):
                return struct_array(rows_of(args[idx], n))
            return struct_array([dict(defaults)
                                 for _ in range(n)])

        mv = var_rows(5, nmv, {
            "Min": np.array([[-np.inf]]),
            "Max": np.array([[np.inf]]),
            "RateMin": np.array([[-np.inf]]),
            "RateMax": np.array([[np.inf]]),
            "MinECR": np.array([[0.0]]),
            "MaxECR": np.array([[0.0]]),
            "RateMinECR": np.array([[0.0]]),
            "RateMaxECR": np.array([[0.0]]),
            "Target": "nominal",
            "ScaleFactor": np.array([[1.0]])})
        ov = var_rows(6, ny, {
            "Min": np.array([[-np.inf]]),
            "Max": np.array([[np.inf]]),
            "MinECR": np.array([[0.0]]),
            "MaxECR": np.array([[0.0]]),
            "ScaleFactor": np.array([[1.0]])})
        dv = var_rows(7, ndv, {"ScaleFactor": np.array([[1.0]])})
        if "Nominal" not in model:
            model["Nominal"] = struct({
                "X": np.zeros((pl["nx"], 1)),
                "U": np.zeros((pl["nu"], 1)),
                "Y": np.zeros((pl["ny"], 1))})
        return struct({
            "MpcClass": "mpc",
            "Ts": np.array([[ts]]),
            "PredictionHorizon": np.array([[float(p)]]),
            "ControlHorizon": ch,
            "Model": struct(model),
            "Weights": struct(weights),
            "MV": mv, "OV": ov, "DV": dv,
            "EstimatorMode": "default"})

    # ---------- mpcstate / mpcmoveopt / mpcverbosity ----------
    def mark(v, cls):
        if isinstance(v, StructArray) and v.shape == (1, 1):
            d = v.data[0][0]
            if "MpcClass" not in d:
                d["MpcClass"] = cls
                v.fields.append("MpcClass")
        return v

    def sanitized(v):
        # ext_fuzz486 controller() rejects ECR/ScaleFactor;
        # strip them in a copy for state/dist-model calls
        try:
            d, md, pl = controller_dict("mpc", v)
        except EvalError:
            return v
        d2, _soft = transform_obj("mpc", d, pl)
        return struct(d2) if d2 is not None else v

    def b_mpcstate(it, args):
        if args:
            args = [sanitized(args[0])] + list(args[1:])
        xc = mark(ORIG["mpcstate"](it, args), "mpcstate")
        supplied = len(args) > 5 and not is_empty(args[5])
        if not supplied and args:
            try:
                d, md, pl = controller_dict("mpcstate", args[0])
                est = estimator("mpcstate", d, md, pl)
                xc.data[0][0]["Covariance"] = \
                    est["P"] if est is not None and \
                    est["P"] is not None else np.zeros((0, 0))
            except EvalError:
                pass
        return xc

    def b_mpcmoveopt(it, args):
        return mark(ORIG["mpcmoveopt"](it, args), "mpcmoveopt")

    def b_mpcverbosity(it, args):
        return ORIG["mpcverbosity"](it, args)

    # ---------- D5: scale factors and soft constraints ----------
    def transform_obj(name, d, pl):
        """Return (obj_struct, soft) with ScaleFactor folded into
        weights and ECR stripped into a soft-bound list.

        soft entries: (kind, row_index, bound_key, ecr_vector,
        sign) with sign +1 for upper bounds (relax upward) and
        -1 for lower bounds.
        """
        nmv, ny = len(pl["mv"]), pl["ny"]
        mv_rows = rows_of(field(d, "ManipulatedVariables", "MV"),
                          nmv)
        ov_rows = rows_of(field(d, "OutputVariables", "OV"), ny)
        sf_mv = np.ones(nmv)
        sf_ov = np.ones(ny)
        soft = []
        for rows, sf, kind in ((mv_rows, sf_mv, "MV"),
                               (ov_rows, sf_ov, "OV")):
            for j, row in enumerate(rows):
                if "ScaleFactor" in row and \
                        not is_empty(row["ScaleFactor"]):
                    sf[j] = scalar(name, row["ScaleFactor"],
                                   "ScaleFactor", positive=True)
                    row["ScaleFactor"] = np.array([[1.0]])
                for bkey, ekey, sign in (
                        ("Min", "MinECR", -1), ("Max", "MaxECR", 1),
                        ("RateMin", "RateMinECR", -1),
                        ("RateMax", "RateMaxECR", 1)):
                    if ekey in row and not is_empty(row[ekey]):
                        ecr = mat(name, row[ekey], ekey).ravel()
                        if np.any(ecr < 0):
                            err(name, f"{ekey} نامنفی است")
                        if np.any(ecr > 0):
                            soft.append((kind, j, bkey, ecr, sign))
                        row[ekey] = np.array([[0.0]])
        scaled = np.any(sf_mv != 1) or np.any(sf_ov != 1)
        if not scaled and not soft:
            return None, []
        d2 = dict(d)
        if scaled:
            wd = {}
            w = field(d, "Weights", "W")
            if isinstance(w, StructArray) and w.shape == (1, 1):
                wd = dict(w.data[0][0])
            defaults = default_weights(pl)
            for key, aliases, sf in (
                    ("MV", ("ManipulatedVariables", "MV"), sf_mv),
                    ("MVRate",
                     ("ManipulatedVariablesRate", "MVRate"), sf_mv),
                    ("OV", ("OutputVariables", "OV"), sf_ov)):
                v = field(wd, *aliases)
                a = mat(name, v, key) if v is not None and \
                    not is_empty(v) else defaults[key]
                if a.size == 1:
                    a = np.full((1, len(sf)), a.ravel()[0])
                elif a.shape[1] == 1 and len(sf) > 1:
                    a = np.tile(a, (1, len(sf)))
                for alias in aliases:
                    wd.pop(alias, None)
                wd[key] = a / sf
            d2["Weights"] = struct(wd)
        d2["MV"] = struct_array(mv_rows)
        d2.pop("ManipulatedVariables", None)
        d2["OV"] = struct_array(ov_rows)
        d2.pop("OutputVariables", None)
        return d2, soft

    def relaxed_obj(d2, soft, eps):
        if eps == 0 or not soft:
            return struct(d2)
        d3 = dict(d2)
        for kind in ("MV", "OV"):
            rows = rows_of(d2[kind],
                           d2[kind].shape[1] if isinstance(
                               d2[kind], StructArray) else 0)
            changed = False
            for k, j, bkey, ecr, sign in soft:
                if k != kind or j >= len(rows):
                    continue
                row = rows[j]
                if bkey not in row or is_empty(row[bkey]):
                    continue
                bound = mat("mpcmove", row[bkey], bkey,
                            finite=False).ravel().copy()
                e = ecr if ecr.size == bound.size else \
                    np.full(bound.size, ecr.ravel()[-1])
                finite = np.isfinite(bound)
                bound[finite] += sign * e[finite] * eps
                row[bkey] = bound.reshape(1, -1)
                changed = True
            if changed:
                d3[kind] = struct_array(rows)
        return struct(d3)

    def call_orig_move(it, args):
        stack = getattr(it, "_nout_stack", None)
        if stack:
            old = stack[-1]
            stack[-1] = 2
            try:
                out = ORIG["mpcmove"](it, args)
            finally:
                stack[-1] = old
        else:
            out = ORIG["mpcmove"](it, args)
        return out[0], out[1]

    # ---------- mpcmove wrapper (D2/D3/D5) ----------
    def b_mpcmove(it, args):
        name = "mpcmove"
        if not 2 <= len(args) <= 6:
            return ORIG["mpcmove"](it, args)
        try:
            d, md, pl = controller_dict(name, args[0])
            xc = sdict(name, args[1], "xc")
        except EvalError:
            return ORIG["mpcmove"](it, args)
        nom = nominal(name, md, pl)
        nx, nmo = pl["nx"], len(pl["mo"])
        # D3: measurement update before the QP
        ym = args[2] if len(args) > 2 and not is_empty(args[2]) \
            else None
        if ym is not None and nmo:
            est = estimator(name, d, md, pl)
            if est is not None:
                x0 = vec(name, xc["Plant"], nx, "xc.Plant") \
                    if "Plant" in xc else nom["X"].copy()
                dist = vec(name, xc["Disturbance"], nmo,
                           "xc.Disturbance") \
                    if "Disturbance" in xc and \
                    not is_empty(xc["Disturbance"]) \
                    else np.zeros(nmo)
                v0 = np.zeros(len(pl["md"]))
                if len(args) > 4 and not is_empty(args[4]) \
                        and pl["md"]:
                    va = mat(name, args[4], "v")
                    if va.shape[1] == len(pl["md"]):
                        v0 = va[0]
                    elif va.size == len(pl["md"]):
                        v0 = va.ravel()
                y_pred = nom["Y"][pl["mo"]] + \
                    pl["C"][pl["mo"]] @ (x0 - nom["X"]) + dist
                if pl["md"]:
                    y_pred = y_pred + pl["D"][np.ix_(
                        pl["mo"], pl["md"])] @ \
                        (v0 - nom["U"][pl["md"]])
                innov = vec(name, ym, nmo, "ym") - y_pred
                corr = est["M"] @ innov
                xc["Plant"] = (x0 + corr[:nx]).reshape(-1, 1)
                xc["Disturbance"] = (dist + corr[nx:]) \
                    .reshape(-1, 1)
        # D5: scale / soft transform
        d2, soft = transform_obj(name, d, pl)
        obj_arg = struct(d2) if d2 is not None else args[0]
        rest = list(args[1:])
        if not soft:
            mv, info = call_orig_move(it, [obj_arg] + rest)
            slack = 0.0
        else:
            w_ecr = None
            if len(args) > 5 and not is_empty(args[5]):
                od = sdict(name, args[5], "options")
                if "ECRWeight" in od and \
                        not is_empty(od["ECRWeight"]):
                    w_ecr = scalar(name, od["ECRWeight"],
                                   "ECRWeight", positive=True)
            if w_ecr is None:
                wd = {}
                w = field(d, "Weights", "W")
                if isinstance(w, StructArray) and \
                        w.shape == (1, 1):
                    wd = w.data[0][0]
                if "ECR" in wd and not is_empty(wd["ECR"]):
                    w_ecr = scalar(name, wd["ECR"], "Weights.ECR",
                                   positive=True)
                else:
                    wmax = 0.0
                    for v in wd.values():
                        try:
                            wmax = max(wmax, float(np.max(
                                np.abs(mat(name, v, "Weights")))))
                        except EvalError:
                            pass
                    w_ecr = 1e5 * max(wmax, 1.0)

            def evaluate(eps):
                mv_e, info_e = call_orig_move(
                    it, [relaxed_obj(d2, soft, eps)] + rest)
                idict = info_e.data[0][0]
                if idict.get("QPCode") != "feasible":
                    return np.inf, mv_e, info_e
                return float(idict["Cost"].ravel()[0]) + \
                    (w_ecr * eps) ** 2, mv_e, info_e

            best_eps, best = 0.0, evaluate(0.0)
            try:
                from scipy.optimize import minimize_scalar
                hi = 1.0
                for _ in range(8):
                    if evaluate(hi)[0] > best[0]:
                        break
                    hi *= 4.0
                res = minimize_scalar(
                    lambda e: evaluate(e)[0], bounds=(0.0, hi),
                    method="bounded",
                    options={"xatol": 1e-10})
                cand = evaluate(float(res.x))
                if cand[0] < best[0]:
                    best_eps, best = float(res.x), cand
            except Exception:
                pass
            _, mv, info = best
            slack = best_eps
            idict = info.data[0][0]
            if idict.get("QPCode") == "feasible":
                idict["Cost"] = np.array([[best[0]]])
                idict["Slack"] = np.array([[slack]])
        # D2: handle update in place
        idict = info.data[0][0] if isinstance(info, StructArray) \
            else {}
        xc["LastMove"] = np.asarray(mv, dtype=float) \
            .reshape(-1, 1)
        if idict.get("QPCode") == "feasible" and \
                "Xopt" in idict and idict["Xopt"].shape[0] > 1:
            xc["Plant"] = idict["Xopt"][1].reshape(-1, 1)
        return multi_out(it, [mv, info])

    # ---------- D4 neighbours ----------
    def b_setdist(kind):
        def fn(it, args):
            name = "setoutdist" if kind == "out" else "setindist"
            if len(args) not in (2, 3):
                err(name, f"{name}(mpcobj,'model',model) است")
            d, md, pl = controller_dict(name, args[0])
            key = "OutDist" if kind == "out" else "Disturbance"
            if len(args) == 3:
                t = text_of(args[1])
                if t is None or t.strip().lower() != "model":
                    err(name, f"{name}(mpcobj,'model',model) است")
                model = args[2]
            else:
                t = text_of(args[1])
                if t is not None and t.strip().lower() in (
                        "default", "integrator"):
                    md.pop(key, None)
                    return args[0]
                model = args[1]
            if is_empty(model):
                md.pop(key, None)
                return args[0]
            plant_of(name, model)  # validate ss shape
            md[key] = model
            return args[0]
        return fn

    def b_getestimator(it, args):
        name = "getEstimator"
        if len(args) not in (1, 2):
            err(name, "getEstimator(mpcobj) یا "
                      "getEstimator(mpcobj,'sys') است")
        d, md, pl = controller_dict(name, args[0])
        est = estimator(name, d, md, pl, force=True)
        if est is None:
            err(name, "تخمین‌گر custom است؛ بهره‌ای نیست")
        if len(args) == 2:
            t = text_of(args[1])
            if t is None or t.strip().lower() != "sys":
                err(name, "getEstimator(mpcobj,'sys') است")
            ts = scalar(name, d["Ts"], "Ts", positive=True) \
                if "Ts" in d else pl["Ts"]
            model = struct({
                "A": est["A"],
                "B": np.hstack([est["Bu"], est["Bv"]]),
                "C": est["Cm"],
                "D": np.hstack([np.zeros(
                    (len(pl["mo"]), len(pl["mv"]))), est["Dvm"]]),
                "Ts": np.array([[ts]])})
            index = struct({
                "ManipulatedVariables":
                    np.array([np.array(pl["mv"]) + 1], dtype=float),
                "MeasuredDisturbances":
                    np.array([np.array(pl["md"]) + 1], dtype=float)
                    if pl["md"] else np.zeros((0, 0)),
                "MeasuredOutputs":
                    np.array([np.array(pl["mo"]) + 1], dtype=float)})
            return multi_out(it, [est["L"], est["M"], model,
                                  index])
        return multi_out(it, [est["L"], est["M"], est["A"],
                              est["Cm"], est["Bu"], est["Bv"],
                              est["Dvm"]])

    def b_setestimator(it, args):
        name = "setEstimator"
        if len(args) not in (2, 3):
            err(name, "setEstimator(mpcobj,'default'|'custom') یا "
                      "setEstimator(mpcobj,L,M) است")
        d, md, pl = controller_dict(name, args[0])
        t = text_of(args[1])
        if t is not None:
            mode = t.strip().lower()
            if mode not in ("default", "custom"):
                err(name, "setEstimator(mpcobj,'default'|'custom') "
                          "است")
            d["EstimatorMode"] = mode
            d.pop("EstimatorL", None)
            d.pop("EstimatorM", None)
            if "EstimatorMode" not in args[0].fields:
                args[0].fields.append("EstimatorMode")
            return args[0]
        nx_ext = pl["nx"] + len(pl["mo"])
        nmo = len(pl["mo"])
        M = np.zeros((nx_ext, nmo))
        if len(args) == 3 and not is_empty(args[2]):
            M = mat(name, args[2], "M")
            if M.shape != (nx_ext, nmo):
                err(name, f"M ماتریس {nx_ext}×{nmo} است")
        if is_empty(args[1]):
            est = estimator(name, d, md, pl, force=True)
            L = est["A"] @ M
        else:
            L = mat(name, args[1], "L")
            if L.shape != (nx_ext, nmo):
                err(name, f"L ماتریس {nx_ext}×{nmo} است")
        d["EstimatorMode"] = "default"
        d["EstimatorL"] = L
        d["EstimatorM"] = M
        for k in ("EstimatorMode", "EstimatorL", "EstimatorM"):
            if k not in args[0].fields:
                args[0].fields.append(k)
        return args[0]

    def b_mpcprops(it, args):
        if len(args) > 1:
            err("mpcprops", "mpcprops یا mpcprops(mpcobj) است")
        return ("Ts: نمونه‌برداری مثبت؛ PredictionHorizon "
                "پیش‌فرض 10؛ ControlHorizon پیش‌فرض 2 یا بردار "
                "بلوک؛ Model.Plant و Model.Nominal؛ "
                "Weights.ManipulatedVariables پیش‌فرض 0، "
                "ManipulatedVariablesRate پیش‌فرض 0.1، "
                "OutputVariables پیش‌فرض 1 (با قاعدهٔ Ny>Nu)، "
                "ECR پیش‌فرض 1e5*max(Weights)؛ MV/OV با Min و "
                "Max و RateMin و RateMax و MinECR و MaxECR "
                "(پیش‌فرض 0، سخت) و Target پیش‌فرض 'nominal' و "
                "ScaleFactor پیش‌فرض 1")

    def b_mpcsimopt(it, args):
        if len(args) > 1:
            err("mpcsimopt", "mpcsimopt یا mpcsimopt(mpcobj) است")
        empty = np.zeros((0, 0))
        return struct({
            "MpcClass": "mpcsimopt",
            "PlantInitialState": empty,
            "ControllerInitialState": empty,
            "UnmeasuredDisturbance": empty,
            "OutputNoise": empty,
            "RefLookAhead": empty,
            "MDLookAhead": empty,
            "Model": empty,
            "MVSignal": empty,
            "OpenLoop": "off"})

    # ---------- class / isa (D2/D8) ----------
    def mpc_class(v):
        if isinstance(v, StructArray) and v.shape == (1, 1):
            cls = v.data[0][0].get("MpcClass")
            if cls in ("mpc", "mpcstate", "mpcmoveopt",
                       "mpcsimopt"):
                return cls
        return None

    def b_class(it, a):
        if len(a) == 1 and mpc_class(a[0]):
            return mpc_class(a[0])
        return ORIG["class"](it, a)

    def b_isa(it, a):
        if len(a) == 2 and mpc_class(a[0]) and \
                text_of(a[1]) is not None:
            return np.array([[text_of(a[1]).strip() ==
                              mpc_class(a[0])]])
        return ORIG["isa"](it, a)

    S = {}

    def add(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    add("mpc", b_mpc,
        "mpcobj = mpc(plant,ts,P,M,W,MV,OV,DV)\nسازندهٔ مستند "
        "کنترلر MPC: افق پیش‌بینی پیش‌فرض 10 و افق کنترل "
        "پیش‌فرض 2؛ [] یعنی پیش‌فرض. صورت نه‌ورودی عددی گام "
        "۴۳۱ ([U,X,info]=mpc(A,B,x0,Q,R,N,umin,umax,steps)) "
        "نیز با dispatch بر شمار ورودی می‌ماند.\n"
        "مثال: obj = mpc(ss(0.8,0.5,0.25,0,2),2,10,[2 3 5])",
        (-1, 3))
    add("mpcmove", b_mpcmove, ORIG_HELP.get("mpcmove", ""),
        (-1, 2))
    add("mpcstate", b_mpcstate, ORIG_HELP.get("mpcstate", ""),
        (-1, 1))
    add("mpcmoveopt", b_mpcmoveopt,
        ORIG_HELP.get("mpcmoveopt", ""), (0, 1))
    add("mpcverbosity", b_mpcverbosity,
        ORIG_HELP.get("mpcverbosity", ""), (0, 1))
    add("setoutdist", b_setdist("out"),
        "setoutdist(mpcobj,'model',model)\nمدل اغتشاش خروجی "
        "کنترلر را می‌نشاند؛ 'default' به انتگرال‌گیر "
        "برمی‌گرداند.\n"
        "مثال: obj=mpc(ss(0.8,0.5,0.25,0,2));"
        "setoutdist(obj,'model',ss(1,1,1,0,2));"
        "d=getoutdist(obj)", (-1, 1))
    add("setindist", b_setdist("in"),
        "setindist(mpcobj,'model',model)\nمدل اغتشاش ورودی "
        "اندازه‌گیری‌نشده را می‌نشاند؛ 'default' به "
        "انتگرال‌گیر برمی‌گرداند.\n"
        "مثال: plant=setmpcsignals(ss(0.8,[0.5 0.1],0.25,"
        "[0 0],1),'MV',1,'UD',2);obj=mpc(plant);"
        "setindist(obj,'model',ss(1,1,1,0,1));"
        "d=getindist(obj)", (-1, 1))
    add("getEstimator", b_getestimator,
        "[L,M,A,Cm,Bu,Bv,Dvm] = getEstimator(mpcobj)\nبهره‌های "
        "کالمن تخمین‌گر پیش‌فرض و ماتریس‌های سیستم گسترش‌یافته؛ "
        "L=A*M.\n"
        "مثال: [L,M]=getEstimator(mpc(ss(0.8,0.5,0.25,0,2)))",
        (-1, 7))
    add("setEstimator", b_setestimator,
        "setEstimator(mpcobj,'custom')\nتخمین‌گر را custom یا "
        "default می‌کند یا بهره‌های L و M را می‌نشاند.\n"
        "مثال: obj=mpc(ss(0.8,0.5,0.25,0,2));"
        "setEstimator(obj,'custom')", (-1, 1))
    add("mpcprops", b_mpcprops,
        "mpcprops\nویژگی‌های کنترلر MPC و پیش‌فرض‌هایشان را "
        "برمی‌گرداند.\nمثال: s = mpcprops", (0, 1))
    add("mpcsimopt", b_mpcsimopt,
        "options = mpcsimopt\nگزینه‌های شبیه‌سازی MPC "
        "(PlantInitialState و UnmeasuredDisturbance و "
        "OutputNoise و Model و OpenLoop و ...).\n"
        "مثال: o = mpcsimopt; o.OpenLoop = 'on'", (0, 1))
    def b_getdist(orig):
        def fn(it, args):
            if args:
                args = [sanitized(args[0])] + list(args[1:])
            return orig(it, args)
        return fn

    add("getoutdist", b_getdist(_mr.BUILTINS["getoutdist"]),
        _mr.BUILTIN_HELP.get("getoutdist", ""), (1, 1))
    add("getindist", b_getdist(_mr.BUILTINS["getindist"]),
        _mr.BUILTIN_HELP.get("getindist", ""), (1, 1))
    add("class", b_class, ORIG_HELP.get("class", ""), (1, 1))
    add("isa", b_isa, ORIG_HELP.get("isa", ""), (2, 1))
    return S
