# -*- coding: utf-8 -*-
"""گام ۶۰۹ — سازگاری Model Predictive Control: نقص‌های D1 تا
D7 گام ۶۰۶ (fuzz606-fa.md).

overrideها (نام تازه‌ای نیست): generateExplicitMPC و
mpcmoveExplicit (شمارش واقعی ناحیه‌های چندوجهی mpQP برای
ابعاد کوچک و ارزیابی قانون ناحیه‌ای)، mpcmoveAdaptive
(آرایهٔ گیاه LTV)، nlmpcmove (هزینه و قید سفارشی، ژاکوبین
تحلیلی، تلرانس حل‌گر، انتگرال پیوستهٔ تطبیقی RK45 و اجرای
nlmpcMultistage با توابع مرحله‌ای)، nlmpcMultistage و
getSimulationData (Stages و simdata)، getCodeGenerationData
و mpcmoveCodeGeneration (ماتریس‌های متراکم QP در configData
و وزن و مدل آنلاین)، cloffset و mpcmove (مدل اغتشاش خروجی
غیرانتگرال‌گیر در تخمین‌گر و پیش‌بینی و بهرهٔ DC حلقه‌بستهٔ
خطی‌شدهٔ دقیق)، و سه حل‌گر QP (مجموعهٔ فعال KWIKمانند با
MaxIterations و شروع گرم iA0، نقطهٔ درونی اولیه–دوگان
Mehrotra با تلرانس‌ها، و صورت کهنهٔ mpcqpsolver).

هرجا ورودی در قلمرو گام ۶۰۶ باشد کار عیناً به نسخهٔ پیشین
(ORIG) سپرده می‌شود تا شاهد فازینگ آن گام دست‌نخورده بماند:
گیاه یگانهٔ mpcmoveAdaptive، nlmpc گسستهٔ بی‌سفارشی،
mpcmove بی‌مدل اغتشاش غیرانتگرال‌گیر و MPC صریح بزرگ‌تر از
سقف شمارش. باقی‌مانده‌ها در compat609-fa.md ثبت‌اند.
"""
import copy
import itertools


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    lazy_import = H["lazy_import"]

    import mr as _mr

    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    ORIG_CAT = {}
    for _t, _ns in _mr._HELP_CATEGORIES:
        for _n in _ns:
            ORIG_CAT[_n] = _t
    CAT = "کنترل و سیستم"
    S = {}

    def override(name, fn, note, arity=None):
        help_text = ORIG_HELP.get(name, name)
        if "مثال:" in help_text:
            head, tail = help_text.split("مثال:", 1)
            help_text = (head.rstrip() + "\nگام ۶۰۹: " + note +
                         "\nمثال:" + tail)
        else:
            help_text = help_text + "\nگام ۶۰۹: " + note
        S[name] = (fn, help_text,
                   ORIG_ARITY.get(name, (-1, 1))
                   if arity is None else arity,
                   ORIG_CAT.get(name, CAT))

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def call_orig(name, it, args, nout=1):
        it._nout_stack.append(max(nout, 1))
        try:
            out = ORIG[name](it, list(args))
        finally:
            it._nout_stack.pop()
        if nout <= 1:
            return out
        return list(out)

    def delegate(name, it, args):
        stack = getattr(it, "_nout_stack", None)
        n = stack[-1] if stack else 1
        if n <= 1:
            return call_orig(name, it, args, 1)
        return multi_out(it, call_orig(name, it, args, n))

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

    def is_empty(v):
        return isinstance(v, np.ndarray) and v.size == 0

    def sdict(name, v, what="ورودی"):
        if not isinstance(v, StructArray) or v.shape != (1, 1):
            err(name, f"{what} ساختار اسکالر است")
        return v.data[0][0]

    def mat(name, v, what="ورودی", finite=True):
        if text_of(v) is not None or isinstance(
                v, (CellArray, StructArray)):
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

    def vec(name, v, n, what):
        a = mat(name, v, what).ravel()
        if len(a) != n:
            err(name, f"{what} باید {n} مؤلفه داشته باشد")
        return a

    def field(d, *names, default=None):
        for n in names:
            if isinstance(d, dict) and n in d:
                return d[n]
        return default

    def call_fcn(it, name, fcn, args, nout=1):
        if text_of(fcn) is not None:
            return it.call_named(text_of(fcn), args, nout)
        try:
            return it.call_handle(fcn, args, nout)
        except AttributeError:
            err(name, "دستگیرهٔ تابع (@f) لازم است")

    def fcn_arity(fcn):
        params = getattr(fcn, "params", None)
        return len(params) if params is not None else None

    def call_adapt(it, name, fcn, pool, nout=1):
        k = fcn_arity(fcn)
        args = pool if k is None else pool[:k]
        return call_fcn(it, name, fcn, args, nout)

    # ---------- controller parsing (step-486 semantics) ----------
    def plant_of(name, v):
        d = v if isinstance(v, dict) else sdict(name, v, "plant")
        for f in ("A", "B", "C", "D"):
            if f not in d:
                err(name, "plant مدل ss با A و B و C و D است")
        A = mat(name, d["A"], "A")
        B = mat(name, d["B"], "B")
        C = mat(name, d["C"], "C")
        D = mat(name, d["D"], "D")
        nx = A.shape[0]
        if A.shape[1] != nx or B.shape[0] != nx or \
                C.shape[1] != nx or D.shape != (C.shape[0],
                                                B.shape[1]):
            err(name, "اندازه‌های A و B و C و D نمی‌خوانند")
        ts = scalar(name, d["Ts"], "Ts") if "Ts" in d else 0.0
        nu, ny = B.shape[1], C.shape[0]
        ig = field(d, "InputGroup")
        og = field(d, "OutputGroup")
        igd = ig.data[0][0] if isinstance(ig, StructArray) \
            and ig.shape == (1, 1) else {}
        ogd = og.data[0][0] if isinstance(og, StructArray) \
            and og.shape == (1, 1) else {}

        def idx(group, names, default):
            v = field(group, *names)
            if v is None or is_empty(v):
                return list(default)
            return [int(x) - 1 for x in mat(name, v, names[0]).ravel()]

        return {"raw": d, "A": A, "B": B, "C": C, "D": D,
                "Ts": ts, "nx": nx, "nu": nu, "ny": ny,
                "mv": idx(igd, ("ManipulatedVariables", "MV"),
                          range(nu)),
                "md": idx(igd, ("MeasuredDisturbances", "MD"), []),
                "mo": idx(ogd, ("MeasuredOutputs", "MO"),
                          range(ny)),
                "uo": idx(ogd, ("UnmeasuredOutputs", "UO"), [])}

    def is_mpc_obj(v):
        return isinstance(v, StructArray) and v.shape == (1, 1) \
            and "Model" in v.data[0][0] \
            and isinstance(v.data[0][0]["Model"], StructArray) \
            and "Plant" in v.data[0][0]["Model"].data[0][0]

    def controller(name, v):
        d = sdict(name, v, "mpcobj")
        md = sdict(name, field(d, "Model"), "Model")
        if "Plant" not in md:
            err(name, "mpcobj.Model.Plant لازم است")
        pl = plant_of(name, md["Plant"])
        if not pl["mv"]:
            err(name, "دست‌کم یک MV لازم است")
        p = int(scalar(name, d["PredictionHorizon"],
                       "PredictionHorizon")) \
            if "PredictionHorizon" in d else 10
        if p < 1:
            err(name, "PredictionHorizon مثبت است")
        if "ControlHorizon" in d:
            ch = [int(x) for x in
                  mat(name, d["ControlHorizon"],
                      "ControlHorizon").ravel()]
            if len(ch) == 1:
                blocks = [1] * ch[0]
                if ch[0] < p:
                    blocks.append(p - ch[0])
            else:
                blocks, s = [], 0
                for b in ch:
                    if s + b >= p:
                        blocks.append(p - s)
                        s = p
                        break
                    blocks.append(b)
                    s += b
                if s < p:
                    blocks.append(p - s)
        else:
            blocks = [1, 1, p - 2] if p > 2 else [1] * p
        nom = {"X": np.zeros(pl["nx"]), "U": np.zeros(pl["nu"]),
               "Y": np.zeros(pl["ny"])}
        nd = field(md, "Nominal")
        if isinstance(nd, StructArray) and nd.shape == (1, 1):
            for k in nom:
                if k in nd.data[0][0] and \
                        not is_empty(nd.data[0][0][k]):
                    nom[k] = vec(name, nd.data[0][0][k],
                                 len(nom[k]), f"Nominal.{k}")
        wd = {}
        w = field(d, "Weights", "W")
        if isinstance(w, StructArray) and w.shape == (1, 1):
            wd = w.data[0][0]
        nmv, ny = len(pl["mv"]), pl["ny"]

        def weights(names, n, default):
            v = field(wd, *names)
            if v is None or is_empty(v):
                return np.tile(np.asarray(default, float), (p, 1))
            a = mat(name, v, names[0])
            if np.any(a < 0):
                err(name, f"{names[0]} نامنفی است")
            if a.size == 1:
                a = np.full((1, n), a.ravel()[0])
            elif a.shape[1] == 1 and n > 1 and a.shape[0] == 1:
                a = np.tile(a, (1, n))
            if a.shape[1] != n or a.shape[0] > p:
                err(name, f"{names[0]} ماتریس حداکثر {p}×{n} است")
            if a.shape[0] < p:
                a = np.vstack([a, np.tile(a[-1],
                                          (p - a.shape[0], 1))])
            return a

        if ny <= nmv:
            ov_def = np.ones(ny)
        else:
            ov_def = np.zeros(ny)
            for j in (list(pl["mo"]) + list(pl["uo"]))[:nmv]:
                ov_def[j] = 1.0
        soft = [False]

        def var_rows(names, n):
            v = field(d, *names)
            rows = []
            if isinstance(v, StructArray):
                rows = [v.data[i][j] for i in range(v.shape[0])
                        for j in range(v.shape[1])][:n]
            while len(rows) < n:
                rows.append({})
            return rows

        def bounds(rows, key, default):
            out = np.full((p, len(rows)), default, float)
            for j, row in enumerate(rows):
                if key in row and not is_empty(row[key]):
                    a = mat(name, row[key], key,
                            finite=False).ravel()
                    if a.size > p:
                        err(name, f"{key} حداکثر {p} عنصر دارد")
                    out[:a.size, j] = a
                    if a.size < p:
                        out[a.size:, j] = a[-1]
                if "ScaleFactor" in row and \
                        scalar(name, row["ScaleFactor"],
                               "ScaleFactor") != 1:
                    soft[0] = True
                for ecr in ("MinECR", "MaxECR", "RateMinECR",
                            "RateMaxECR"):
                    if ecr in row and np.any(
                            mat(name, row[ecr], ecr).ravel() > 0):
                        soft[0] = True
            return out

        mv_rows = var_rows(("ManipulatedVariables", "MV"), nmv)
        ov_rows = var_rows(("OutputVariables", "OV"), ny)
        target = nom["U"][pl["mv"]].copy()
        for j, row in enumerate(mv_rows):
            if "Target" in row and not is_empty(row["Target"]):
                t = text_of(row["Target"])
                if t is None:
                    target[j] = scalar(name, row["Target"],
                                       "Target")
                elif t.strip().lower() != "nominal":
                    err(name, "MV.Target عدد یا 'nominal' است")
        ts = scalar(name, d["Ts"], "Ts") if "Ts" in d \
            else pl["Ts"]
        return {"raw": d, "model": md, "plant": pl, "Ts": ts,
                "p": p, "blocks": blocks, "nom": nom,
                "w_ov": weights(("OutputVariables", "OV",
                                 "Output"), ny, ov_def),
                "w_mv": weights(("ManipulatedVariables", "MV",
                                 "Input"), nmv, np.zeros(nmv)),
                "w_rate": weights(
                    ("ManipulatedVariablesRate", "MVRate",
                     "InputRate"), nmv, np.full(nmv, 0.1)),
                "mv_min": bounds(mv_rows, "Min", -np.inf),
                "mv_max": bounds(mv_rows, "Max", np.inf),
                "rate_min": bounds(mv_rows, "RateMin", -np.inf),
                "rate_max": bounds(mv_rows, "RateMax", np.inf),
                "ov_min": bounds(ov_rows, "Min", -np.inf),
                "ov_max": bounds(ov_rows, "Max", np.inf),
                "target": target, "soft": soft[0]}

    def nominal_of(name, v, pl):
        nom = {"X": np.zeros(pl["nx"]), "U": np.zeros(pl["nu"]),
               "Y": np.zeros(pl["ny"])}
        if isinstance(v, StructArray) and v.shape == (1, 1):
            nd = v.data[0][0]
            for k in nom:
                if k in nd and not is_empty(nd[k]):
                    nom[k] = vec(name, nd[k], len(nom[k]),
                                 f"Nominal.{k}")
        return nom

    # Condensed QP, affine in theta =
    # [x0; dist_theta; r; last; md].  plants/noms are per-step
    # lists (length >= p, last repeated); dist_maps[i] maps
    # dist_theta to the output disturbance added on measured
    # outputs at step i (default identity = constant dist).
    def condensed(name, c, plants=None, noms=None,
                  dist_maps=None, ntheta_dist=None,
                  w_ov=None, w_mv=None, w_rate=None,
                  mv_min=None, mv_max=None, rate_min=None,
                  rate_max=None, ov_min=None, ov_max=None,
                  target=None):
        pl0 = c["plant"]
        p, blocks = c["p"], c["blocks"]
        nmv, nmd, nmo, ny, nx = (len(pl0["mv"]), len(pl0["md"]),
                                 len(pl0["mo"]), pl0["ny"],
                                 pl0["nx"])
        if plants is None:
            plants = [pl0] * p
        plants = [plants[min(i, len(plants) - 1)]
                  for i in range(p)]
        if noms is None:
            noms = [c["nom"]] * (p + 1)
        noms = [noms[min(i, len(noms) - 1)] for i in range(p + 1)]
        if ntheta_dist is None:
            ntheta_dist = nmo
        if dist_maps is None:
            dist_maps = [np.eye(nmo)] * p
        nb = len(blocks)
        nz = nb * nmv
        nth = nx + ntheta_dist + ny + nmv + nmd
        ix = slice(0, nx)
        idist = slice(nx, nx + ntheta_dist)
        ir = slice(nx + ntheta_dist, nx + ntheta_dist + ny)
        ilast = slice(nx + ntheta_dist + ny,
                      nx + ntheta_dist + ny + nmv)
        imd = slice(nx + ntheta_dist + ny + nmv, nth)
        expand = np.zeros((p, nb))
        s = 0
        for j, b in enumerate(blocks):
            expand[s:s + b, j] = 1.0
            s += b
        E = np.kron(expand, np.eye(nmv))
        # e_i = x_i - Xnom_i = Eth_i theta + e0_i + Ez_i z
        Eth = np.zeros((nx, nth))
        Eth[:, ix] = np.eye(nx)
        e0 = -noms[0]["X"].copy()
        Ez = np.zeros((nx, nz))
        Yth = np.zeros((p * ny, nth))
        Y0 = np.zeros(p * ny)
        S = np.zeros((p * ny, nz))
        Xth = [Eth.copy()]
        X0c = [e0.copy() + noms[0]["X"]]
        Xz = [Ez.copy()]
        for i in range(p):
            pl = plants[i]
            A, B, C, D = pl["A"], pl["B"], pl["C"], pl["D"]
            if np.any(np.abs(D[:, pl["mv"]]) > 0):
                err(name, "feedthrough مستقیم MV پشتیبانی "
                          "نمی‌شود (مستند)")
            nom, nom_next = noms[i], noms[i + 1]
            # e_{i+1} first: step-486 semantics put y_i on
            # the state after move i, y_i = C x_{i+1} + dist
            Eth = A @ Eth
            Ez = A @ Ez
            e0 = A @ e0 + (A @ nom["X"] + B @ nom["U"]
                           - nom_next["X"]) \
                - B[:, pl["mv"]] @ nom["U"][pl["mv"]]
            if nmd:
                Eth[:, imd] += B[:, pl["md"]]
                e0 = e0 - B[:, pl["md"]] @ nom["U"][pl["md"]]
            for j in range(nb):
                if expand[i, j]:
                    Ez[:, j * nmv:(j + 1) * nmv] += B[:, pl["mv"]]
            yth = C @ Eth
            y0 = nom_next["Y"] + C @ e0
            if nmd:
                yth[:, imd] += D[:, pl["md"]]
                y0 = y0 - D[:, pl["md"]] @ nom["U"][pl["md"]]
            if nmo:
                yth[np.ix_(pl["mo"],
                           range(nx, nx + ntheta_dist))] += \
                    dist_maps[min(i, len(dist_maps) - 1)]
            Yth[i * ny:(i + 1) * ny] = yth
            Y0[i * ny:(i + 1) * ny] = y0
            S[i * ny:(i + 1) * ny] = C @ Ez
            Xth.append(Eth.copy())
            X0c.append(e0.copy() + nom_next["X"])
            Xz.append(Ez.copy())
        w_ov = c["w_ov"] if w_ov is None else w_ov
        w_mv = c["w_mv"] if w_mv is None else w_mv
        w_rate = c["w_rate"] if w_rate is None else w_rate
        mv_min = c["mv_min"] if mv_min is None else mv_min
        mv_max = c["mv_max"] if mv_max is None else mv_max
        rate_min = c["rate_min"] if rate_min is None else rate_min
        rate_max = c["rate_max"] if rate_max is None else rate_max
        ov_min = c["ov_min"] if ov_min is None else ov_min
        ov_max = c["ov_max"] if ov_max is None else ov_max
        target = c["target"] if target is None else target
        Wy = np.diag((w_ov ** 2).ravel())
        Wm = np.diag((w_mv ** 2).ravel())
        Wr = np.diag((w_rate ** 2).ravel())
        Rr = np.eye(p * nmv)
        for i in range(1, p):
            Rr[i * nmv:(i + 1) * nmv,
               (i - 1) * nmv:i * nmv] -= np.eye(nmv)
        RE = Rr @ E
        Hess = S.T @ Wy @ S + E.T @ Wm @ E + RE.T @ Wr @ RE
        Hess = (Hess + Hess.T) / 2
        # cost = z'Hess z + 2 g(theta)'z + const(theta)
        Rth = np.zeros((p * ny, nth))
        for i in range(p):
            Rth[i * ny:(i + 1) * ny, ir] = np.eye(ny)
        Gm = S.T @ Wy @ (Yth - Rth)
        g0 = S.T @ Wy @ Y0 - E.T @ Wm @ np.tile(target, p)
        Lth = np.zeros((p * nmv, nth))
        Lth[:nmv, ilast] = np.eye(nmv)
        Gm = Gm - RE.T @ Wr @ Lth
        # constraints G z <= W theta + w0 (finite rows only)
        Gs, Ws, w0s = [], [], []

        def add(G, W, w0, finite_mask):
            for i in range(G.shape[0]):
                if finite_mask[i]:
                    Gs.append(G[i])
                    Ws.append(W[i])
                    w0s.append(w0[i])

        Z = np.zeros((p * nmv, nth))
        add(E, Z, mv_max.ravel(), np.isfinite(mv_max.ravel()))
        add(-E, Z, -mv_min.ravel(), np.isfinite(mv_min.ravel()))
        add(RE, Lth, rate_max.ravel(),
            np.isfinite(rate_max.ravel()))
        add(-RE, -Lth, -rate_min.ravel(),
            np.isfinite(rate_min.ravel()))
        add(S, -Yth, ov_max.ravel(),
            np.isfinite(ov_max.ravel()))
        add(-S, Yth, -ov_min.ravel(),
            np.isfinite(ov_min.ravel()))
        G = np.array(Gs) if Gs else np.zeros((0, nz))
        W = np.array(Ws) if Ws else np.zeros((0, nth))
        w0 = np.array(w0s) if w0s else np.zeros(0)
        return {"Hess": Hess, "Gm": Gm, "g0": g0, "G": G,
                "W": W, "w0": w0, "S": S, "Yth": Yth,
                "Y0": Y0, "E": E, "nz": nz, "nth": nth,
                "Xth": Xth, "X0c": X0c, "Xz": Xz,
                "slices": (ix, idist, ir, ilast, imd),
                "Wy": Wy, "Wm": Wm, "Wr": Wr, "RE": RE,
                "Rth": Rth, "Lth": Lth, "target": target}

    def solve_qp_exact(Hess, g, G, h):
        """min z'Hz+2g'z, Gz<=h. Returns (z, feasible)."""
        nz = len(g)
        m = G.shape[0]
        best = None
        if nz <= 7 and m <= 30:
            for r in range(min(nz, m) + 1):
                for act in itertools.combinations(range(m), r):
                    rows = G[list(act)] if act else \
                        np.zeros((0, nz))
                    rhs = h[list(act)] if act else np.zeros(0)
                    KKT = np.block(
                        [[2 * Hess, rows.T],
                         [rows, np.zeros((len(act), len(act)))]])
                    try:
                        sol = np.linalg.solve(
                            KKT, np.r_[-2 * g, rhs])
                    except np.linalg.LinAlgError:
                        continue
                    z, lam = sol[:nz], sol[nz:]
                    if m and np.max(G @ z - h) > 1e-8:
                        continue
                    if act and np.min(lam) < -1e-8:
                        continue
                    cost = z @ Hess @ z + 2 * g @ z
                    if best is None or cost < best[0] - 1e-12:
                        best = (cost, z)
            if best is not None:
                return best[1], True
            # enumeration found nothing: infeasible or
            # degenerate; confirm with linprog below
        opt = lazy_import("scipy.optimize")
        if m:
            lp = opt.linprog(np.zeros(nz), A_ub=G, b_ub=h,
                             bounds=[(None, None)] * nz,
                             method="highs")
            if not lp.success:
                return np.zeros(nz), False
            z0 = lp.x
        else:
            z0 = np.zeros(nz)
        cons = [{"type": "ineq", "fun": lambda z: h - G @ z,
                 "jac": lambda z: -G}] if m else []
        res = opt.minimize(
            lambda z: float(z @ Hess @ z + 2 * g @ z), z0,
            jac=lambda z: 2 * Hess @ z + 2 * g,
            constraints=cons, method="SLSQP",
            options={"maxiter": 1000, "ftol": 1e-14})
        z = res.x
        if m and np.max(G @ z - h) > 1e-6:
            return z, False
        return z, True

    def move_info(c, cond, theta, z, feasible, last):
        pl, p = c["plant"], c["p"]
        nmv, ny = len(pl["mv"]), pl["ny"]
        if not feasible:
            return struct({
                "Uopt": np.vstack([np.tile(last, (p, 1)),
                                   last.reshape(1, -1)]),
                "Yopt": np.zeros((p + 1, ny)),
                "Xopt": np.zeros((p + 1, pl["nx"])),
                "Topt": (c["Ts"] * np.arange(p + 1)).reshape(-1, 1),
                "Slack": np.array([[0.0]]),
                "Iterations": np.array([[-1.0]]),
                "QPCode": "infeasible",
                "Cost": np.array([[0.0]])})
        U = (cond["E"] @ z).reshape(p, nmv)
        Y = (cond["Y0"] + cond["Yth"] @ theta
             + cond["S"] @ z).reshape(p, ny)
        X = np.array([cond["X0c"][i] + cond["Xth"][i] @ theta
                      + cond["Xz"][i] @ z
                      for i in range(p + 1)])
        g = cond["Gm"] @ theta + cond["g0"]
        yerr = (cond["Y0"] + cond["Yth"] @ theta
                + cond["S"] @ z
                - cond["Rth"] @ theta)
        du = cond["RE"] @ z - cond["Lth"] @ theta
        cost = float(yerr @ cond["Wy"] @ yerr
                     + (cond["E"] @ z
                        - np.tile(cond["target"], p))
                     @ cond["Wm"]
                     @ (cond["E"] @ z
                        - np.tile(cond["target"], p))
                     + du @ cond["Wr"] @ du)
        y_now = Y[0].copy()
        info = struct({
            "Uopt": np.vstack([U, U[-1]]),
            "Yopt": np.vstack([y_now, Y]),
            "Xopt": X,
            "Topt": (c["Ts"] * np.arange(p + 1)).reshape(-1, 1),
            "Slack": np.array([[0.0]]),
            "Iterations": np.array([[1.0]]),
            "QPCode": "feasible",
            "Cost": np.array([[max(cost, 0.0)]])})
        return info

    # ---------- D7: QP solvers ----------
    def qp_parse(name, a, legacy=False):
        if len(a) < 2 or len(a) > 8:
            err(name, "امضا (H,f,A,b,Aeq,beq,iA0/x0,options) است")
        Hm = mat(name, a[0], "H/Linv")
        f = mat(name, a[1], "f").ravel()
        n = len(f)
        if Hm.shape != (n, n):
            err(name, "H مربعی هم‌اندازهٔ f باشد")
        A = np.zeros((0, n))
        b = np.zeros(0)
        Aeq = np.zeros((0, n))
        beq = np.zeros(0)
        opts = {}
        if len(a) > 7 and isinstance(a[7], StructArray) \
                and a[7].shape == (1, 1):
            opts = a[7].data[0][0]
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
        integrity = True
        if "IntegrityChecks" in opts:
            v = np.asarray(opts["IntegrityChecks"],
                           dtype=float).ravel()
            integrity = bool(v.size and v[0] != 0)
        if legacy:
            try:
                L = np.linalg.inv(Hm)
            except np.linalg.LinAlgError:
                err(name, "Linv وارون‌پذیر باشد")
            Hm = L @ L.T
            A, b = -A, -b
        elif "UseHessianAsInput" in opts:
            u = np.asarray(opts["UseHessianAsInput"],
                           dtype=float).ravel()
            if u.size and u[0] == 0:
                try:
                    L = np.linalg.inv(Hm)
                except np.linalg.LinAlgError:
                    err(name, "Linv وارون‌پذیر باشد")
                Hm = L @ L.T
        if integrity:
            if np.max(np.abs(Hm - Hm.T)) > 1e-8 * max(
                    1.0, np.max(np.abs(Hm)) if Hm.size else 1.0):
                err(name, "H متقارن باشد")
            if np.min(np.linalg.eigvalsh(
                    0.5 * (Hm + Hm.T))) <= 0:
                err(name, "H مثبت‌معین باشد (مستند)")
        Hm = 0.5 * (Hm + Hm.T)
        return Hm, f, A, b, Aeq, beq, opts

    def opt_num(opts, key, default):
        if key in opts and not is_empty(opts[key]):
            v = np.asarray(opts[key], dtype=float).ravel()
            if v.size:
                return float(v[0])
        return default

    def active_set_qp(Hm, f, A, b, Aeq, beq, iA0, maxiter,
                      tol):
        """Primal active set (KWIK-style working set).

        Each add/drop is one iteration; exitflag 1 optimal,
        0 iteration cap, -2 infeasible.  A repeated working
        set (degenerate cycling) falls back to the exact
        enumeration/SLSQP core so the returned point stays
        optimal; the iteration count is then not MATLAB's.
        """
        n, m = len(f), A.shape[0]
        neq = Aeq.shape[0]
        W = [i for i in range(m) if i < len(iA0) and iA0[i]]
        seen = set()
        x = np.linalg.solve(Hm, -f) if n else np.zeros(0)
        lam_i = np.zeros(m)
        lam_e = np.zeros(neq)
        iters = 0
        while True:
            key = tuple(sorted(W))
            if key in seen:
                z, feas = solve_qp_exact(
                    0.5 * Hm, 0.5 * f,
                    np.vstack([A, Aeq, -Aeq]) if neq else A,
                    np.r_[b, beq, -beq] if neq else b)
                if not feas:
                    return (np.zeros(n), -2, np.zeros(m, bool),
                            np.zeros(m), np.zeros(neq))
                x = z
                act = np.zeros(m, bool)
                if m:
                    act = (b - A @ x) <= 1e-6 * np.maximum(
                        1.0, np.abs(b))
                idx = np.where(act)[0]
                rows = [A[i] for i in idx] + list(Aeq)
                lam_i = np.zeros(m)
                lam_e = np.zeros(neq)
                if rows:
                    lam = np.linalg.lstsq(
                        np.array(rows).T, -(Hm @ x + f),
                        rcond=None)[0]
                    lam_i[idx] = np.maximum(lam[:len(idx)], 0)
                    lam_e = lam[len(idx):]
                return x, 1, act, lam_i, lam_e
            seen.add(key)
            rows = [A[i] for i in W] + list(Aeq)
            rhs = [b[i] for i in W] + list(beq)
            if rows:
                M = np.array(rows)
                KKT = np.block(
                    [[Hm, M.T],
                     [M, np.zeros((len(rows), len(rows)))]])
                sol, *_ = np.linalg.lstsq(
                    KKT, np.r_[-f, rhs], rcond=None)
                x, lam = sol[:n], sol[n:]
                resid = np.max(np.abs(M @ x - rhs)) \
                    if len(rhs) else 0.0
                if resid > 1e-7 * max(1.0, np.max(np.abs(rhs))):
                    # working set inconsistent: infeasible
                    # problem or dependent rows
                    opt = lazy_import("scipy.optimize")
                    lp = opt.linprog(
                        np.zeros(n),
                        A_ub=A if m else None,
                        b_ub=b if m else None,
                        A_eq=Aeq if neq else None,
                        b_eq=beq if neq else None,
                        bounds=[(None, None)] * n,
                        method="highs")
                    if not lp.success:
                        return (np.zeros(n), -2,
                                np.zeros(m, bool), np.zeros(m),
                                np.zeros(neq))
                    # drop the last added row and retry
                    if W:
                        W.pop()
                        iters += 1
                        if iters > maxiter:
                            return (x, 0, np.zeros(m, bool),
                                    lam_i, lam_e)
                        continue
                    return (np.zeros(n), -2, np.zeros(m, bool),
                            np.zeros(m), np.zeros(neq))
            else:
                x = np.linalg.solve(Hm, -f)
                lam = np.zeros(0)
            lam_w = lam[:len(W)]
            viol = A @ x - b if m else np.zeros(0)
            cand = [i for i in range(m)
                    if i not in W and viol[i] > tol]
            neg = [k for k in range(len(W))
                   if lam_w[k] < -tol]
            if not cand and not neg:
                lam_i = np.zeros(m)
                if W:
                    lam_i[W] = lam_w
                lam_e = lam[len(W):] if neq else np.zeros(0)
                act = np.zeros(m, bool)
                if m:
                    act = (b - A @ x) <= 1e-6 * np.maximum(
                        1.0, np.abs(b))
                return x, 1, act, lam_i, lam_e
            if iters >= maxiter:
                lam_i = np.zeros(m)
                if W:
                    lam_i[W] = lam_w
                lam_e = lam[len(W):] if neq else np.zeros(0)
                act = np.zeros(m, bool)
                act[W] = True
                return x, 0, act, lam_i, lam_e
            iters += 1
            if cand:
                # add most violated (smallest index on ties)
                W.append(max(cand, key=lambda i: (viol[i], -i)))
            else:
                # drop most negative multiplier
                k = min(neg, key=lambda k: (lam_w[k], W[k]))
                W.pop(k)

    def interior_point_qp(Hm, f, A, b, Aeq, beq, x0, maxiter,
                          opt_tol, comp_tol, step_tol):
        """Mehrotra predictor-corrector primal-dual IPM for
        min .5x'Hx+f'x, Ax<=b, Aeq x=beq.  Stops on the
        documented optimality/complementarity tolerances;
        exitflag 0 when the iteration cap binds, -2 when
        infeasibility is detected by the phase-I LP."""
        n, m = len(f), A.shape[0]
        neq = Aeq.shape[0]
        if m == 0:
            rows = Aeq
            if neq:
                KKT = np.block(
                    [[Hm, rows.T],
                     [rows, np.zeros((neq, neq))]])
                sol, *_ = np.linalg.lstsq(
                    KKT, np.r_[-f, beq], rcond=None)
                return (sol[:n], 1, np.zeros(0, bool),
                        np.zeros(0), sol[n:])
            return (np.linalg.solve(Hm, -f), 1,
                    np.zeros(0, bool), np.zeros(0), np.zeros(0))
        opt = lazy_import("scipy.optimize")
        lp = opt.linprog(np.zeros(n), A_ub=A, b_ub=b,
                         A_eq=Aeq if neq else None,
                         b_eq=beq if neq else None,
                         bounds=[(None, None)] * n,
                         method="highs")
        if not lp.success:
            return (np.zeros(n), -2, np.zeros(m, bool),
                    np.zeros(m), np.zeros(neq))
        x = x0.copy() if x0 is not None and len(x0) == n \
            else lp.x.copy()
        s = np.maximum(b - A @ x, 1e-4)
        lam = np.maximum(1.0 / np.maximum(s, 1e-4), 1e-4)
        y = np.zeros(neq)
        flag = 0
        for _ in range(int(maxiter)):
            rd = Hm @ x + f + A.T @ lam
            if neq:
                rd = rd + Aeq.T @ y
            rp = A @ x + s - b
            re = Aeq @ x - beq if neq else np.zeros(0)
            mu = float(s @ lam) / m
            if np.max(np.abs(rd)) <= opt_tol and \
                    np.max(np.abs(rp)) <= opt_tol and \
                    (not neq or np.max(np.abs(re)) <= opt_tol) \
                    and mu <= comp_tol:
                flag = 1
                break

            def solve_step(rhs_c):
                # eliminate ds, dlam; solve for dx, dy
                D = lam / s
                M = Hm + A.T @ (D[:, None] * A)
                rhs = -rd - A.T @ (rhs_c / s + D * rp)
                if neq:
                    KKT = np.block(
                        [[M, Aeq.T],
                         [Aeq, np.zeros((neq, neq))]])
                    sol = np.linalg.solve(
                        KKT, np.r_[rhs, -re])
                    dx, dy = sol[:n], sol[n:]
                else:
                    dx = np.linalg.solve(M, rhs)
                    dy = np.zeros(0)
                ds = -rp - A @ dx
                dlam = (rhs_c - lam * ds) / s
                return dx, dy, ds, dlam

            def step_len(v, dv):
                neg = dv < 0
                if not np.any(neg):
                    return 1.0
                return min(1.0, float(np.min(-v[neg] / dv[neg])))

            dx, dy, ds, dlam = solve_step(-s * lam)
            ap = step_len(s, ds)
            ad = step_len(lam, dlam)
            mu_aff = float((s + ap * ds) @ (lam + ad * dlam)) / m
            sigma = (mu_aff / mu) ** 3 if mu > 0 else 0.0
            rhs_c = -s * lam - ds * dlam + sigma * mu
            dx, dy, ds, dlam = solve_step(rhs_c)
            eta = max(0.99, 1.0 - mu)
            ap = min(1.0, eta * step_len(s, ds))
            ad = min(1.0, eta * step_len(lam, dlam))
            if max(ap, ad) < step_tol and mu > comp_tol:
                break
            x = x + ap * dx
            s = s + ap * ds
            lam = lam + ad * dlam
            y = y + ad * dy
        else:
            rd = Hm @ x + f + A.T @ lam
            if neq:
                rd = rd + Aeq.T @ y
            if np.max(np.abs(rd)) <= max(opt_tol, 1e-7) and \
                    float(s @ lam) / m <= max(comp_tol, 1e-9):
                flag = 1
        feas = A @ x <= b + 1e-6
        lam = np.maximum(lam, 0.0)
        lam[~feas] = lam[~feas]
        return x, flag, feas, lam, y

    def b_qp_solver(kind):
        def fn(it, a):
            name = kind
            Hm, f, A, b, Aeq, beq, opts = qp_parse(
                name, a, legacy=(kind == "mpcqpsolver"))
            m = A.shape[0]
            if kind == "mpcInteriorPointSolver":
                x0 = None
                if len(a) > 6 and not is_empty(a[6]):
                    x0 = mat(name, a[6], "x0").ravel()
                x, flag, feas, lam_i, lam_e = \
                    interior_point_qp(
                        Hm, f, A, b, Aeq, beq, x0,
                        opt_num(opts, "MaxIterations", 50),
                        opt_num(opts, "OptimalityTolerance",
                                1e-6),
                        opt_num(opts, "ComplementarityTolerance",
                                1e-8),
                        opt_num(opts, "StepTolerance", 1e-8))
                third = feas.reshape(-1, 1)
            else:
                iA0 = np.zeros(m, bool)
                if len(a) > 6 and not is_empty(a[6]):
                    v = np.asarray(as_array(a[6]),
                                   dtype=float).ravel()
                    if len(v) == m:
                        iA0 = v != 0
                if kind == "mpcqpsolver":
                    maxiter = opt_num(opts, "MaxIter", 200)
                    tol = opt_num(opts, "FeasibilityTol", 1e-6)
                else:
                    maxiter = opt_num(opts, "MaxIterations", 200)
                    tol = opt_num(opts, "ConstraintTolerance",
                                  1e-6)
                x, flag, act, lam_i, lam_e = active_set_qp(
                    Hm, f, A, b, Aeq, beq, iA0, int(maxiter),
                    max(tol, 1e-10))
                third = act.reshape(-1, 1)
            lam = struct({"ineqlin": lam_i.reshape(-1, 1),
                          "eqlin": lam_e.reshape(-1, 1)})
            return multi_out(it, [x.reshape(-1, 1),
                                  np.array([[float(flag)]]),
                                  third, lam])
        return fn

    # ---------- D1: explicit MPC regions ----------
    def enumerate_regions(name, c, cond, lo, hi):
        Hess, Gm, g0 = cond["Hess"], cond["Gm"], cond["g0"]
        G, W, w0 = cond["G"], cond["W"], cond["w0"]
        nz, nth, m = cond["nz"], cond["nth"], G.shape[0]
        regions = []
        seen = set()
        opt = lazy_import("scipy.optimize")
        for r in range(min(nz, m) + 1):
            for act in itertools.combinations(range(m), r):
                rows = G[list(act)] if act else np.zeros((0, nz))
                KKT = np.block(
                    [[2 * Hess, rows.T],
                     [rows, np.zeros((r, r))]])
                # z(theta), lam(theta): KKT [z;lam] =
                # [-2(Gm theta+g0); W_act theta + w0_act]
                rhs_th = np.vstack([-2 * Gm,
                                    W[list(act)] if act
                                    else np.zeros((0, nth))])
                rhs_0 = np.r_[-2 * g0,
                              w0[list(act)] if act else np.zeros(0)]
                try:
                    sol_th = np.linalg.solve(KKT, rhs_th)
                    sol_0 = np.linalg.solve(KKT, rhs_0)
                except np.linalg.LinAlgError:
                    continue
                Fz, gz = sol_th[:nz], sol_0[:nz]
                Fl, gl = sol_th[nz:], sol_0[nz:]
                # region: inactive Gz<=h, lam>=0, lo<=theta<=hi
                Areg, breg = [], []
                inact = [i for i in range(m) if i not in act]
                if inact:
                    Areg.append(G[inact] @ Fz - W[inact])
                    breg.append(w0[inact] - G[inact] @ gz)
                if r:
                    Areg.append(-Fl)
                    breg.append(gl)
                Areg.append(np.eye(nth))
                breg.append(hi)
                Areg.append(-np.eye(nth))
                breg.append(-lo)
                Areg = np.vstack(Areg)
                breg = np.concatenate(breg)
                # strict interior: maximize margin t with
                # row-normalized inequalities
                norms = np.linalg.norm(Areg, axis=1)
                keep = norms > 1e-12
                if np.any(breg[~keep] < -1e-9):
                    continue
                An = Areg[keep] / norms[keep, None]
                bn = breg[keep] / norms[keep]
                lp = opt.linprog(
                    np.r_[np.zeros(nth), -1.0],
                    A_ub=np.hstack([An, np.ones((len(bn), 1))]),
                    b_ub=bn,
                    bounds=[(None, None)] * nth
                    + [(None, None)],
                    method="highs")
                if not lp.success or lp.x[-1] <= 1e-9:
                    continue
                key = (np.round(Fz, 9).tobytes(),
                       np.round(gz, 9).tobytes(),
                       np.round(Areg, 9).tobytes(),
                       np.round(breg, 9).tobytes())
                if key in seen:
                    continue
                seen.add(key)
                regions.append({"A": Areg, "B": breg.reshape(-1, 1),
                                "Fz": Fz, "gz": gz})
        return regions

    def b_generate_explicit(it, a):
        name = "generateExplicitMPC"
        if len(a) < 2 or len(a) > 3 or not is_mpc_obj(a[0]) \
                or not isinstance(a[1], StructArray):
            return delegate(name, it, a)
        try:
            c = controller(name, a[0])
        except EvalError:
            return delegate(name, it, a)
        pl = c["plant"]
        nx, nmo, ny = pl["nx"], len(pl["mo"]), pl["ny"]
        nmv, nmd = len(pl["mv"]), len(pl["md"])
        rd = a[1].data[0][0] if a[1].shape == (1, 1) else {}

        def rng(key, n):
            v = rd.get(key)
            if not isinstance(v, StructArray) or v.shape != (1, 1):
                return None
            d = v.data[0][0]
            if "Min" not in d or "Max" not in d:
                return None
            lo = np.asarray(d["Min"], float).ravel()
            hi = np.asarray(d["Max"], float).ravel()
            if len(lo) != n or len(hi) != n:
                return None
            return lo, hi

        parts = [rng("State", nx + nmo), rng("Reference", ny),
                 rng("ManipulatedVariable", nmv),
                 rng("MeasuredDisturbance", nmd)]
        if c["soft"] or any(p is None for p in parts):
            return delegate(name, it, a)
        lo = np.concatenate([p[0] for p in parts])
        hi = np.concatenate([p[1] for p in parts])
        cond = condensed(name, c)
        nz, m = cond["nz"], cond["G"].shape[0]
        nsub = sum(1 for r in range(min(nz, m) + 1)
                   for _ in itertools.combinations(range(m), r))
        if nz > 6 or m > 26 or nsub > 30000 or \
                np.min(np.linalg.eigvalsh(cond["Hess"])) <= 0:
            return delegate(name, it, a)
        regions = enumerate_regions(name, c, cond, lo, hi)
        if not regions:
            return delegate(name, it, a)
        opt = a[2] if len(a) > 2 else call_orig(
            "generateExplicitOptions", it, [a[0]], 1)
        if isinstance(opt, StructArray) and opt.shape == (1, 1):
            maxreg = opt_num(opt.data[0][0], "MaxRegions",
                             100000)
            if len(regions) > maxreg:
                err(name, "شمار ناحیه‌ها از MaxRegions گذشت")
        sol = struct_array([{
            "A": r["A"], "B": r["B"],
            "F": r["Fz"][:nmv], "G": r["gz"][:nmv].reshape(-1, 1)}
            for r in regions])
        return struct({
            "MpcClass": "explicitMPC",
            "MPC": a[0],
            "Range": a[1],
            "OptimizationOptions": opt,
            "PiecewiseAffineSolution": sol,
            "IsSimplified": np.array([[0.0]])})

    def theta_of(name, c, xc, r_in, v_in, dist_vec=None):
        pl = c["plant"]
        nx, nmo, ny = pl["nx"], len(pl["mo"]), pl["ny"]
        nmv, nmd = len(pl["mv"]), len(pl["md"])
        xd = sdict(name, xc, "xc")
        x0 = vec(name, xd["Plant"], nx, "xc.Plant") \
            if "Plant" in xd and not is_empty(xd["Plant"]) \
            else c["nom"]["X"].copy()
        if dist_vec is None:
            dist_vec = vec(name, xd["Disturbance"], nmo,
                           "xc.Disturbance") \
                if "Disturbance" in xd and \
                not is_empty(xd["Disturbance"]) \
                else np.zeros(nmo)
        last = vec(name, xd["LastMove"], nmv, "xc.LastMove") \
            if "LastMove" in xd and not is_empty(xd["LastMove"]) \
            else c["nom"]["U"][pl["mv"]].copy()
        if r_in is None or is_empty(r_in):
            r = c["nom"]["Y"].copy()
        else:
            rm = mat(name, r_in, "r")
            r = rm[0] if rm.shape[1] == ny else \
                vec(name, r_in, ny, "r")
        if nmd == 0:
            md = np.zeros(0)
        elif v_in is None or is_empty(v_in):
            md = c["nom"]["U"][pl["md"]].copy()
        else:
            vm = mat(name, v_in, "v")
            md = vm[0] if vm.shape[1] == nmd else \
                vec(name, v_in, nmd, "v")
        return np.r_[x0, dist_vec, r, last, md], last

    def b_move_explicit(it, a):
        name = "mpcmoveExplicit"
        if len(a) < 3 or not isinstance(a[0], StructArray) \
                or a[0].shape != (1, 1):
            return delegate(name, it, a)
        d = a[0].data[0][0]
        sol = d.get("PiecewiseAffineSolution")
        if d.get("MpcClass") != "explicitMPC" or "MPC" not in d \
                or not isinstance(sol, StructArray):
            return delegate(name, it, a)
        rows = [sol.data[i][j] for i in range(sol.shape[0])
                for j in range(sol.shape[1])]
        if not rows or np.asarray(rows[0].get("F", []),
                                  float).size == 0:
            return delegate(name, it, a)
        c = controller(name, d["MPC"])
        r_in = a[3] if len(a) > 3 else None
        v_in = a[4] if len(a) > 4 else None
        theta, last = theta_of(name, c, a[1], r_in, v_in)
        best, best_slack = None, -np.inf
        for i, row in enumerate(rows):
            Areg = np.asarray(row["A"], float)
            breg = np.asarray(row["B"], float).ravel()
            if Areg.shape[1] != len(theta):
                return delegate(name, it, a)
            slack = np.min(breg - Areg @ theta)
            if slack > best_slack:
                best, best_slack = i, slack
        out = call_orig(name, it, a, 3)
        if best is None or best_slack < -1e-7:
            # outside the enumerated range: exact QP law,
            # region 0 marks "no region"
            return multi_out(it, [out[0], out[1],
                                  np.array([[0.0]])])
        row = rows[best]
        mv = (np.asarray(row["F"], float) @ theta
              + np.asarray(row["G"], float).ravel())
        return multi_out(it, [mv.reshape(-1, 1), out[1],
                              np.array([[float(best + 1)]])])

    # ---------- estimator with output-disturbance model ----
    def outdist_model(name, c):
        """(Ad,Bd,Cd,Dd) or None for the default integrator."""
        model = field(c["model"], "OutDist")
        if model is None or is_empty(model):
            return None
        d = sdict(name, model, "OutDist")
        Ad = mat(name, d["A"], "OutDist.A")
        Bd = mat(name, d["B"], "OutDist.B")
        Cd = mat(name, d["C"], "OutDist.C")
        Dd = mat(name, d["D"], "OutDist.D")
        nmo = len(c["plant"]["mo"])
        if Cd.shape[0] != nmo:
            err(name, "مدل اغتشاش خروجی باید nmo خروجی داشته "
                      "باشد")
        if np.allclose(Ad, np.eye(len(Ad))) and \
                np.allclose(Cd, np.eye(nmo)) and \
                np.allclose(Dd, 0):
            return None  # integrator-equivalent: ORIG path
        return Ad, Bd, Cd, Dd

    def estimator_gain(name, c, dist):
        """Steady-state Kalman correction gain M for the
        augmented plant + output-disturbance state.  dist is
        (Ad,Bd,Cd,Dd); documented defaults: disturbance
        driven by unit white noise, measurement noise unity.
        Returns (M, nd)."""
        pl = c["plant"]
        nx, nmo = pl["nx"], len(pl["mo"])
        if dist is None:
            Ad, Bd, Cd, Dd = (np.eye(nmo), np.eye(nmo),
                              np.eye(nmo), np.zeros((nmo, nmo)))
        else:
            Ad, Bd, Cd, Dd = dist
        nd = Ad.shape[0]
        A = np.zeros((nx + nd, nx + nd))
        A[:nx, :nx] = pl["A"]
        A[nx:, nx:] = Ad
        Cm = np.hstack([pl["C"][pl["mo"]], Cd]) if nmo \
            else np.zeros((0, nx + nd))
        M = np.zeros((nx + nd, nmo))
        if nmo:
            stored = field(c["raw"], "EstimatorM")
            if stored is not None and not is_empty(stored) \
                    and dist is None:
                M = mat(name, stored, "M")
                return M, nd
            try:
                from scipy.linalg import solve_discrete_are
                Q = np.zeros_like(A)
                Q[nx:, nx:] = Bd @ Bd.T
                R = np.eye(nmo) + Dd @ Dd.T
                P = solve_discrete_are(A.T, Cm.T, Q, R)
                M = P @ Cm.T @ np.linalg.inv(
                    Cm @ P @ Cm.T + R)
            except Exception:
                M = np.zeros((nx + nd, nmo))
        return M, nd

    def dist_maps_of(dist, p, nmo):
        if dist is None:
            return None, nmo
        Ad, Bd, Cd, Dd = dist
        maps, Ak = [], np.eye(Ad.shape[0])
        for _ in range(p):
            maps.append(Cd @ Ak)
            Ak = Ad @ Ak
        return maps, Ad.shape[0]

    # ---------- D2: LTV mpcmoveAdaptive ----------
    def runtime_overrides(name, c, opts_v):
        """mpcmoveopt overrides like step 486; returns kwargs
        for condensed()."""
        kw = {}
        if opts_v is None or is_empty(opts_v):
            return kw
        od = sdict(name, opts_v, "options")
        pl, p = c["plant"], c["p"]
        nmv, ny = len(pl["mv"]), pl["ny"]

        def override(key, cur, n):
            if key not in od or is_empty(od[key]):
                return cur
            a = mat(name, od[key], key, finite=False)
            if a.size == 1:
                a = np.full((1, n), a.ravel()[0])
            elif a.shape[1] == 1 and n > 1 and a.shape[0] == 1:
                a = np.tile(a, (1, n))
            if a.shape[1] != n or a.shape[0] > p:
                err(name, f"{key} ماتریس حداکثر {p}×{n} است")
            if a.shape[0] < p:
                a = np.vstack([a, np.tile(a[-1],
                                          (p - a.shape[0], 1))])
            return a

        kw["mv_min"] = override("MVMin", c["mv_min"], nmv)
        kw["mv_max"] = override("MVMax", c["mv_max"], nmv)
        kw["rate_min"] = override("MVRateMin", c["rate_min"], nmv)
        kw["rate_max"] = override("MVRateMax", c["rate_max"], nmv)
        kw["ov_min"] = override("OutputMin", c["ov_min"], ny)
        kw["ov_max"] = override("OutputMax", c["ov_max"], ny)
        kw["w_ov"] = override("OutputWeights", c["w_ov"], ny)
        kw["w_mv"] = override("MVWeights", c["w_mv"], nmv)
        kw["w_rate"] = override("MVRateWeights", c["w_rate"], nmv)
        if "MVTarget" in od and not is_empty(od["MVTarget"]):
            kw["target"] = vec(name, od["MVTarget"], nmv,
                               "MVTarget")
        return kw

    def b_move_adaptive(it, a):
        name = "mpcmoveAdaptive"
        if len(a) < 6 or len(a) > 9 or not is_mpc_obj(a[0]):
            return delegate(name, it, a)
        plant = a[2]
        if not isinstance(plant, StructArray) \
                or plant.shape == (1, 1):
            return delegate(name, it, a)
        # LTV plant array: one LTI model per prediction step
        # (last repeated when shorter than the horizon)
        c = controller(name, a[0])
        pl0 = c["plant"]
        plants = []
        for i in range(plant.shape[0]):
            for j in range(plant.shape[1]):
                plants.append(plant_of(name, plant.data[i][j]))
        for pl in plants:
            if pl["nx"] != pl0["nx"] or pl["ny"] != pl0["ny"] \
                    or pl["nu"] != pl0["nu"]:
                err(name, "مدل‌های LTV هم‌اندازهٔ گیاه باشند")
        nominal = a[3]
        if isinstance(nominal, StructArray) \
                and nominal.shape != (1, 1):
            noms = [nominal_of(
                name,
                StructArray(nominal.fields,
                            [[nominal.data[i][j]]]), pl0)
                for i in range(nominal.shape[0])
                for j in range(nominal.shape[1])]
        else:
            noms = [nominal_of(name, nominal, pl0)]
        ym = a[4] if len(a) > 4 else None
        r_in = a[5] if len(a) > 5 else None
        v_in = a[6] if len(a) > 6 else None
        opts_v = a[7] if len(a) > 7 else None
        xc = sdict(name, a[1], "xc")
        nx, nmo = pl0["nx"], len(pl0["mo"])
        x0 = vec(name, xc["Plant"], nx, "xc.Plant") \
            if "Plant" in xc and not is_empty(xc["Plant"]) \
            else noms[0]["X"].copy()
        dist = vec(name, xc["Disturbance"], nmo,
                   "xc.Disturbance") \
            if "Disturbance" in xc and \
            not is_empty(xc["Disturbance"]) else np.zeros(nmo)
        # measurement update with the first plant's estimator,
        # unless custom estimation (step-489 semantics)
        if ym is not None and not is_empty(ym) and nmo and \
                text_of(field(c["raw"], "EstimatorMode",
                              default="")) != "custom" and \
                "EstimatorMode" in c["raw"]:
            c1 = dict(c)
            c1["plant"] = plants[0]
            M, _ = estimator_gain(name, c1, None)
            y_pred = noms[0]["Y"][pl0["mo"]] \
                + plants[0]["C"][pl0["mo"]] @ (x0 - noms[0]["X"]) \
                + dist
            innov = vec(name, ym, nmo, "ym") - y_pred
            corr = M @ innov
            x0 = x0 + corr[:nx]
            dist = dist + corr[nx:]
            xc["Plant"] = x0.reshape(-1, 1)
            xc["Disturbance"] = dist.reshape(-1, 1)
        theta, last = theta_of(name, c, a[1], r_in, v_in,
                               dist_vec=dist)
        theta[:nx] = x0
        kw = runtime_overrides(name, c, opts_v)
        cond = condensed(name, c, plants=plants, noms=noms,
                         **kw)
        g = cond["Gm"] @ theta + cond["g0"]
        h = cond["W"] @ theta + cond["w0"]
        z, feas = solve_qp_exact(cond["Hess"], g, cond["G"], h)
        mv = z[:len(pl0["mv"])] if feas else last
        info = move_info(c, cond, theta, z, feas, last)
        xc["LastMove"] = np.asarray(mv, float).reshape(-1, 1)
        if feas:
            xc["Plant"] = info.data[0][0]["Xopt"][1] \
                .reshape(-1, 1)
        return multi_out(it, [np.asarray(mv, float)
                              .reshape(-1, 1), info])

    # ---------- D6: OutDist-aware mpcmove + cloffset -------
    def b_mpcmove(it, a):
        name = "mpcmove"
        if not 2 <= len(a) <= 6 or not is_mpc_obj(a[0]):
            return delegate(name, it, a)
        try:
            c = controller(name, a[0])
            dist = outdist_model(name, c)
        except EvalError:
            return delegate(name, it, a)
        if dist is None or c["soft"]:
            return delegate(name, it, a)
        Ad, Bd, Cd, Dd = dist
        pl = c["plant"]
        nx, nmo = pl["nx"], len(pl["mo"])
        nd = Ad.shape[0]
        xc = sdict(name, a[1], "xc")
        x0 = vec(name, xc["Plant"], nx, "xc.Plant") \
            if "Plant" in xc and not is_empty(xc["Plant"]) \
            else c["nom"]["X"].copy()
        xd_hat = np.zeros(nd)
        if "Disturbance" in xc and not is_empty(xc["Disturbance"]):
            dv = np.asarray(xc["Disturbance"], float).ravel()
            if len(dv) == nd:
                xd_hat = dv
            elif len(dv) == nmo and nd == nmo:
                xd_hat = np.linalg.lstsq(Cd, dv, rcond=None)[0] \
                    if np.linalg.matrix_rank(Cd) == nd \
                    else np.zeros(nd)
        ym = a[2] if len(a) > 2 else None
        r_in = a[3] if len(a) > 3 else None
        v_in = a[4] if len(a) > 4 else None
        opts_v = a[5] if len(a) > 5 else None
        if ym is not None and not is_empty(ym) and nmo and \
                text_of(field(c["raw"], "EstimatorMode",
                              default="")) != "custom":
            M, _ = estimator_gain(name, c, dist)
            y_pred = c["nom"]["Y"][pl["mo"]] \
                + pl["C"][pl["mo"]] @ (x0 - c["nom"]["X"]) \
                + Cd @ xd_hat
            innov = vec(name, ym, nmo, "ym") - y_pred
            corr = M @ innov
            x0 = x0 + corr[:nx]
            xd_hat = xd_hat + corr[nx:]
        maps, ndth = dist_maps_of(dist, c["p"], nmo)
        theta, last = theta_of(name, c, a[1], r_in, v_in,
                               dist_vec=xd_hat)
        theta[:nx] = x0
        kw = runtime_overrides(name, c, opts_v)
        cond = condensed(name, c, dist_maps=maps,
                         ntheta_dist=ndth, **kw)
        g = cond["Gm"] @ theta + cond["g0"]
        h = cond["W"] @ theta + cond["w0"]
        z, feas = solve_qp_exact(cond["Hess"], g, cond["G"], h)
        mv = z[:len(pl["mv"])] if feas else last
        info = move_info(c, cond, theta, z, feas, last)
        xc["LastMove"] = np.asarray(mv, float).reshape(-1, 1)
        # disturbance state propagates to the next interval
        xc["Disturbance"] = (Ad @ xd_hat).reshape(-1, 1)
        if feas:
            xc["Plant"] = info.data[0][0]["Xopt"][1] \
                .reshape(-1, 1)
        else:
            xc["Plant"] = x0.reshape(-1, 1)
        return multi_out(it, [np.asarray(mv, float)
                              .reshape(-1, 1), info])

    def b_cloffset(it, a):
        name = "cloffset"
        if len(a) != 1 or not is_mpc_obj(a[0]):
            return delegate(name, it, a)
        c = controller(name, a[0])
        if c["soft"] or text_of(field(
                c["raw"], "EstimatorMode", default="")) \
                == "custom":
            return delegate(name, it, a)
        pl = c["plant"]
        nx, nmo, ny = pl["nx"], len(pl["mo"]), pl["ny"]
        nmv, nmd = len(pl["mv"]), len(pl["md"])
        if nmo == 0:
            return np.zeros((0, 0))
        dist = outdist_model(name, c)
        if dist is None:
            Ad, Bd, Cd, Dd = (np.eye(nmo), np.eye(nmo),
                              np.eye(nmo), np.zeros((nmo, nmo)))
            maps, ndth = None, nmo
        else:
            Ad, Bd, Cd, Dd = dist
            maps, ndth = dist_maps_of(dist, c["p"], nmo)
        nd = Ad.shape[0]
        cond = condensed(name, c, dist_maps=maps,
                         ntheta_dist=ndth)
        # unconstrained law u = K theta + k0 (gain only:
        # constants drop out of the DC derivative)
        try:
            Fz = -np.linalg.solve(cond["Hess"], cond["Gm"])
        except np.linalg.LinAlgError:
            Fz = -np.linalg.pinv(cond["Hess"]) @ cond["Gm"]
        Fu = Fz[:nmv]
        ix, idist, ir, ilast, imd = cond["slices"]
        Kx = Fu[:, ix]
        Kd = Fu[:, idist]
        Kl = Fu[:, ilast]
        M, _ = estimator_gain(name, c, dist)
        Mx, Md = M[:nx], M[nx:]
        Cmo = pl["C"][pl["mo"]]
        A, Bmv = pl["A"], pl["B"][:, pl["mv"]]
        # state s = [x; xhat; xd_hat; last]; input d (constant
        # additive output disturbance on measured outputs).
        # innov = Cmo x + d - Cmo xhat - Cd xd_hat
        # xhat+ = xhat + Mx innov; xd+ = xd_hat + Md innov
        # u = Kx xhat+ + Kd xd+ + Kl last
        # x' = A x + Bmv u; xhat' = A xhat+ + Bmv u
        # xd' = Ad xd+; last' = u
        ns = nx + nx + nd + nmv
        Acl = np.zeros((ns, ns))
        Bcl = np.zeros((ns, nmo))
        # innov coefficients
        innov_s = np.hstack([Cmo, -Cmo, -Cd,
                             np.zeros((nmo, nmv))])
        xhatp_s = np.hstack([np.zeros((nx, nx)), np.eye(nx),
                             np.zeros((nx, nd)),
                             np.zeros((nx, nmv))]) + Mx @ innov_s
        xdp_s = np.hstack([np.zeros((nd, 2 * nx)), np.eye(nd),
                           np.zeros((nd, nmv))]) + Md @ innov_s
        u_s = Kx @ xhatp_s + Kd @ xdp_s + np.hstack(
            [np.zeros((nmv, 2 * nx + nd)), Kl])
        u_d = (Kx @ Mx + Kd @ Md)
        Acl[:nx] = np.hstack([A, np.zeros((nx, nx + nd + nmv))]) \
            + Bmv @ u_s
        Acl[nx:2 * nx] = A @ xhatp_s + Bmv @ u_s
        Acl[2 * nx:2 * nx + nd] = Ad @ xdp_s
        Acl[2 * nx + nd:] = u_s
        Bcl[:nx] = Bmv @ u_d
        Bcl[nx:2 * nx] = A @ Mx + Bmv @ u_d
        Bcl[2 * nx:2 * nx + nd] = Ad @ Md
        Bcl[2 * nx + nd:] = u_d
        try:
            s_ss = np.linalg.solve(np.eye(ns) - Acl, Bcl)
        except np.linalg.LinAlgError:
            s_ss = np.linalg.lstsq(np.eye(ns) - Acl, Bcl,
                                   rcond=None)[0]
        ym_ss = Cmo @ s_ss[:nx] + np.eye(nmo)
        return ym_ss

    # ---------- D5: code-generation data ----------
    def b_get_codegen(it, a):
        name = "getCodeGenerationData"
        if not a or not isinstance(a[0], StructArray) \
                or a[0].shape != (1, 1):
            return delegate(name, it, a)
        d0 = a[0].data[0][0]
        if d0.get("MpcClass") in ("nlmpc", "nlmpcMultistage"):
            core, online = call_orig(name, it, a, 2)
            dims = d0["Dimensions"].data[0][0]
            nx = int(np.asarray(dims["States"], float).ravel()[0])
            p = int(float(np.asarray(
                d0["PredictionHorizon"], float).ravel()[0]))
            cd = core.data[0][0]
            cd["Ts"] = np.asarray(d0.get("Ts", 0.1), float)
            cd["PredictionHorizon"] = np.asarray(
                d0["PredictionHorizon"], float)
            cd["ControlHorizon"] = np.asarray(
                d0["ControlHorizon"], float)
            cd["Dimensions"] = d0["Dimensions"]
            od = online.data[0][0]
            x0 = np.asarray(od.get("x0", np.zeros((nx, 1))),
                            float).ravel()
            X0 = np.zeros((p + 1, nx))
            if len(x0) == nx:
                X0[:] = x0
            od["X0"] = X0
            if "X0" not in online.fields:
                online.fields.append("X0")
            for k in ("Ts", "PredictionHorizon",
                      "ControlHorizon", "Dimensions"):
                if k not in core.fields:
                    core.fields.append(k)
            return multi_out(it, [core, online])
        obj = a[0]
        if d0.get("MpcClass") == "explicitMPC":
            obj = d0["MPC"]
        if not is_mpc_obj(obj):
            return delegate(name, it, a)
        config, state, online = call_orig(name, it, a, 3)
        c = controller(name, obj)
        if c["soft"]:
            return multi_out(it, [config, state, online])
        cond = condensed(name, c)
        cd = config.data[0][0]
        # QP in documented solver form: min .5 z'Hz + f'z,
        # f = F theta + f0, A z <= W theta + w0 with
        # theta = [plant state; disturbance; reference;
        # last move; measured disturbance]
        cd["H"] = 2 * cond["Hess"]
        cd["F"] = 2 * cond["Gm"]
        cd["f0"] = (2 * cond["g0"]).reshape(-1, 1)
        cd["A"] = cond["G"]
        cd["W"] = cond["W"]
        cd["w0"] = cond["w0"].reshape(-1, 1)
        for k in ("H", "F", "f0", "A", "W", "w0"):
            if k not in config.fields:
                config.fields.append(k)
        od = online.data[0][0]
        wd = od["weights"].data[0][0]
        wd["ywt"] = c["w_ov"][:1].copy()
        wd["uwt"] = c["w_mv"][:1].copy()
        wd["duwt"] = c["w_rate"][:1].copy()
        lim = od["limits"].data[0][0]
        lim["umin"] = c["mv_min"][:1].copy()
        lim["umax"] = c["mv_max"][:1].copy()
        lim["dumin"] = c["rate_min"][:1].copy()
        lim["dumax"] = c["rate_max"][:1].copy()
        lim["ymin"] = c["ov_min"][:1].copy()
        lim["ymax"] = c["ov_max"][:1].copy()
        return multi_out(it, [config, state, online])

    def b_move_codegen(it, a):
        name = "mpcmoveCodeGeneration"
        if len(a) != 3 or not isinstance(a[0], StructArray) \
                or a[0].shape != (1, 1) \
                or "Controller" not in a[0].data[0][0] \
                or not isinstance(a[2], StructArray) \
                or a[2].shape != (1, 1):
            return delegate(name, it, a)
        od = a[2].data[0][0]
        obj = a[0].data[0][0]["Controller"]
        if not is_mpc_obj(obj):
            return delegate(name, it, a)
        c = controller(name, obj)
        changed = False
        obj2 = copy.deepcopy(obj)
        d2 = obj2.data[0][0]
        wd = od.get("weights")
        if isinstance(wd, StructArray) and wd.shape == (1, 1):
            w = wd.data[0][0]
            new_w = {}
            for src, dst, cur in (
                    ("ywt", "OV", c["w_ov"]),
                    ("uwt", "MV", c["w_mv"]),
                    ("duwt", "MVRate", c["w_rate"])):
                v = w.get(src)
                if v is not None and not is_empty(v):
                    va = mat(name, v, src)
                    new_w[dst] = va
                    if va.shape != cur[:1].shape or \
                            not np.allclose(va, cur[:1]):
                        changed = True
            if changed and new_w:
                base = {"OV": c["w_ov"][:1], "MV": c["w_mv"][:1],
                        "MVRate": c["w_rate"][:1]}
                base.update(new_w)
                d2["Weights"] = struct(base)
        md = od.get("model")
        if isinstance(md, StructArray) and md.shape == (1, 1):
            m = md.data[0][0]
            pl = c["plant"]
            if all(k in m and not is_empty(m[k])
                   for k in "ABCD"):
                if not (np.allclose(mat(name, m["A"], "A"),
                                    pl["A"])
                        and np.allclose(mat(name, m["B"], "B"),
                                        pl["B"])
                        and np.allclose(mat(name, m["C"], "C"),
                                        pl["C"])
                        and np.allclose(mat(name, m["D"], "D"),
                                        pl["D"])):
                    plant2 = copy.deepcopy(
                        d2["Model"].data[0][0]["Plant"])
                    pd = plant2.data[0][0]
                    for k in "ABCD":
                        pd[k] = mat(name, m[k], k)
                    d2["Model"].data[0][0]["Plant"] = plant2
                    changed = True
        if not changed:
            return delegate(name, it, a)
        cfg2 = copy.deepcopy(a[0])
        cfg2.data[0][0]["Controller"] = obj2
        return delegate(name, it, [cfg2, a[1], a[2]])

    # ---------- D3/D4: nonlinear MPC ----------
    def nl_parts(name, v):
        d = sdict(name, v, "nlobj")
        if d.get("MpcClass") not in ("nlmpc", "nlmpcMultistage"):
            err(name, "nlobj از nlmpc/nlmpcMultistage لازم است")
        dims = d["Dimensions"].data[0][0]
        return (d,) + tuple(
            int(np.asarray(dims[k], float).ravel()[0])
            for k in ("States", "Outputs",
                      "ManipulatedVariables",
                      "MeasuredDisturbances"))

    def nl_rows(v, n):
        rows = []
        if isinstance(v, StructArray):
            rows = [v.data[i][j] for i in range(v.shape[0])
                    for j in range(v.shape[1])]
        while len(rows) < n:
            rows.append({})
        return rows[:n]

    def nl_bound(rows, key, default):
        out = []
        for r in rows:
            v = r.get(key)
            out.append(float(np.asarray(v, float).ravel()[0])
                       if v is not None and not is_empty(v)
                       else default)
        return np.array(out, float)

    def nl_model(name, d):
        model = d["Model"].data[0][0]
        sf = model.get("StateFcn")
        if sf is None or is_empty(sf):
            err(name, "Model.StateFcn تنظیم نشده است")
        of = model.get("OutputFcn")
        cont = float(np.asarray(
            model.get("IsContinuousTime", 1.0), float).ravel()[0])
        return sf, of, bool(cont)

    def nl_weights(name, d, keys, n, default, p):
        w = d.get("Weights")
        wd = w.data[0][0] if isinstance(w, StructArray) \
            and w.shape == (1, 1) else {}
        v = None
        for k in keys:
            if k in wd and not is_empty(wd[k]):
                v = wd[k]
                break
        if v is None:
            a = np.tile(np.asarray(default, float), (1, 1))
        else:
            a = mat(name, v, keys[0])
            if np.any(a < 0):
                err(name, "وزن‌ها نامنفی‌اند")
            if a.size == 1:
                a = np.full((1, n), a.ravel()[0])
            if a.shape[1] != n:
                err(name, f"وزن {keys[0]} باید {n} ستون داشته "
                          "باشد")
        if a.shape[0] >= p:
            return a[:p]
        return np.vstack([a, np.tile(a[-1], (p - a.shape[0], 1))])

    def nl_sim(it, name, d, x0, U, md_seq, params, sens=False):
        """Simulate; returns X (p+1,nx), Y (p,ny) and, when
        sens, dX/dUfull and dY/dUfull via the analytic
        Jacobian functions (discrete variational / RK45
        augmented).  Ufull is U.ravel() (p*nmv)."""
        _, nx, ny, nmv, nmd = nl_parts(name, struct(d)) \
            if False else (None, *tuple(
                int(np.asarray(
                    d["Dimensions"].data[0][0][k], float)
                    .ravel()[0])
                for k in ("States", "Outputs",
                          "ManipulatedVariables",
                          "MeasuredDisturbances")))
        sf, of, cont = nl_model(name, d)
        Ts = float(np.asarray(d.get("Ts", 0.1), float).ravel()[0])
        if Ts <= 0:
            err(name, "Ts مثبت باشد")
        p = U.shape[0]
        jac = d.get("Jacobian")
        jd = jac.data[0][0] if isinstance(jac, StructArray) \
            and jac.shape == (1, 1) else {}
        sjac = jd.get("StateFcn")
        ojac = jd.get("OutputFcn")

        def f_args(x, u, md):
            args = [x.reshape(-1, 1), u.reshape(-1, 1)]
            if nmd:
                args.append(md.reshape(-1, 1))
            return args + list(params)

        def state_f(x, u, md):
            v = call_adapt(it, name, sf, f_args(x, u, md))
            return mat(name, v, "خروجی StateFcn").ravel()

        def out_f(x, u, md):
            if of is None or is_empty(of):
                return x[:ny].copy()
            v = call_adapt(it, name, of, f_args(x, u, md))
            return mat(name, v, "خروجی OutputFcn").ravel()

        def state_jac(x, u, md):
            out = call_multi(it, name, sjac, f_args(x, u, md))
            if not isinstance(out, (list, tuple)):
                out = [out]
            A = mat(name, out[0], "ژاکوبین حالت")
            B = mat(name, out[1], "ژاکوبین MV") \
                if len(out) > 1 else np.zeros((nx, nmv))
            return A, B

        def out_jac(x, u, md):
            if ojac is None or is_empty(ojac):
                C = np.zeros((ny, nx))
                C[:min(ny, nx), :min(ny, nx)] = np.eye(min(ny, nx))
                return C, np.zeros((ny, nmv))
            out = call_multi(it, name, ojac, f_args(x, u, md))
            if not isinstance(out, (list, tuple)):
                out = [out]
            C = mat(name, out[0], "ژاکوبین خروجی")
            D = mat(name, out[1], "ژاکوبین خروجی MV") \
                if len(out) > 1 else np.zeros((ny, nmv))
            return C, D

        X = np.zeros((p + 1, nx))
        Y = np.zeros((p, ny))
        X[0] = x0
        nz = p * nmv
        dX = np.zeros((p + 1, nx, nz)) if sens else None
        dY = np.zeros((p, ny, nz)) if sens else None
        for k in range(p):
            u = U[k]
            md = md_seq[k] if md_seq is not None \
                else np.zeros(nmd)
            if cont:
                from scipy.integrate import solve_ivp
                if sens:
                    Sk = dX[k]
                    x_start = X[k].copy()

                    def rhs(t, w):
                        x = w[:nx]
                        S = w[nx:].reshape(nx, nz)
                        A, B = state_jac(x, u, md)
                        dS = A @ S
                        dS[:, k * nmv:(k + 1) * nmv] += B
                        return np.r_[state_f(x, u, md),
                                     dS.ravel()]
                    w0 = np.r_[x_start, Sk.ravel()]
                else:
                    def rhs(t, w):
                        return state_f(w, u, md)
                    w0 = X[k].copy()
                sol = solve_ivp(rhs, (0, Ts), w0, method="RK45",
                                rtol=1e-9, atol=1e-11,
                                max_step=Ts)
                if not sol.success:
                    err(name, "انتگرال پیوسته ناکام ماند")
                X[k + 1] = sol.y[:nx, -1]
                if sens:
                    dX[k + 1] = sol.y[nx:, -1].reshape(nx, nz)
            else:
                X[k + 1] = state_f(X[k], u, md)
                if sens:
                    A, B = state_jac(X[k], u, md)
                    dX[k + 1] = A @ dX[k]
                    dX[k + 1][:, k * nmv:(k + 1) * nmv] += B
            if len(X[k + 1]) != nx:
                err(name, "StateFcn باید nx مؤلفه بدهد")
            y = out_f(X[k + 1], u, md)
            if len(y) != ny:
                err(name, "OutputFcn باید ny مؤلفه بدهد")
            Y[k] = y
            if sens:
                C, D = out_jac(X[k + 1], u, md)
                dY[k] = C @ dX[k + 1]
                dY[k][:, k * nmv:(k + 1) * nmv] += D
        if sens:
            return X, Y, dX, dY
        return X, Y

    def call_multi(it, name, fcn, pool):
        # Jacobian functions return [A,Bmv] or [A,Bmv,Bmd]
        for nout in (3, 2, 1):
            try:
                out = call_adapt(it, name, fcn, pool, nout=nout)
                break
            except EvalError:
                if nout == 1:
                    raise
        return out if isinstance(out, (list, tuple)) else [out]

    def expand_rows(a, p):
        if a.shape[0] >= p:
            return a[:p]
        return np.vstack([a, np.tile(a[-1], (p - a.shape[0], 1))])

    def nl_solver_opts(d):
        od = {}
        opt = d.get("Optimization")
        if isinstance(opt, StructArray) and opt.shape == (1, 1):
            od = opt.data[0][0]
        so = od.get("SolverOptions")
        sd = so.data[0][0] if isinstance(so, StructArray) \
            and so.shape == (1, 1) else {}
        merged = dict(od)
        merged.update(sd)
        return merged

    def nl_custom(d):
        opt = d.get("Optimization")
        od = opt.data[0][0] if isinstance(opt, StructArray) \
            and opt.shape == (1, 1) else {}
        cf = od.get("CustomCostFcn")
        cc = od.get("CustomConstraintFcn")
        jac = d.get("Jacobian")
        jd = jac.data[0][0] if isinstance(jac, StructArray) \
            and jac.shape == (1, 1) else {}
        sj = jd.get("StateFcn")
        return (cf if cf is not None and not is_empty(cf)
                else None,
                cc if cc is not None and not is_empty(cc)
                else None,
                sj if sj is not None and not is_empty(sj)
                else None)

    def b_nlmpcmove(it, a):
        name = "nlmpcmove"
        if len(a) < 3 or len(a) > 6 or not isinstance(
                a[0], StructArray) or a[0].shape != (1, 1) \
                or a[0].data[0][0].get("MpcClass") not in (
                    "nlmpc", "nlmpcMultistage"):
            return delegate(name, it, a)
        d, nx, ny, nmv, nmd = nl_parts(name, a[0])
        if d.get("MpcClass") == "nlmpcMultistage":
            return multistage_move(it, a, d, nx, ny, nmv, nmd)
        cf, cc, sj = nl_custom(d)
        sopts = nl_solver_opts(d)
        has_tol = any(k in sopts and not is_empty(sopts[k])
                       for k in ("MaxIterations",
                                 "OptimalityTolerance",
                                 "ConstraintTolerance",
                                 "StepTolerance"))
        _, _, cont = nl_model(name, d) \
            if d["Model"].data[0][0].get("StateFcn") is not None \
            and not is_empty(d["Model"].data[0][0]["StateFcn"]) \
            else (None, None, False)
        if cf is None and cc is None and sj is None \
                and not has_tol and not cont:
            return delegate(name, it, a)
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
        wy = nl_weights(name, d, ("OutputVariables", "OV"), ny,
                        np.ones(ny), p)
        wu = nl_weights(name, d, ("ManipulatedVariables", "MV"),
                        nmv, np.zeros(nmv), p)
        wdu = nl_weights(
            name, d, ("ManipulatedVariablesRate", "MVRate"), nmv,
            0.1 * np.ones(nmv), p)
        mv_rows = nl_rows(d.get("MV"), nmv)
        ov_rows = nl_rows(d.get("OV"), ny)
        st_rows = nl_rows(d.get("States"), nx)
        umin = nl_bound(mv_rows, "Min", -np.inf)
        umax = nl_bound(mv_rows, "Max", np.inf)
        dumin = nl_bound(mv_rows, "RateMin", -np.inf)
        dumax = nl_bound(mv_rows, "RateMax", np.inf)
        ymin = nl_bound(ov_rows, "Min", -np.inf)
        ymax = nl_bound(ov_rows, "Max", np.inf)
        xmin = nl_bound(st_rows, "Min", -np.inf)
        xmax = nl_bound(st_rows, "Max", np.inf)
        target = nl_bound(mv_rows, "Target", 0.0)
        if "MVTarget" in opts and not is_empty(opts["MVTarget"]):
            target = vec(name, opts["MVTarget"], nmv, "MVTarget")
        nb = len(blocks)
        expand = np.zeros((p, nb))
        s = 0
        for i, bb in enumerate(blocks):
            expand[s:s + bb, i] = 1.0
            s += bb
        E = np.kron(expand, np.eye(nmv))  # U.ravel() = E z

        def unpack(z):
            return (E @ z).reshape(p, nmv)

        data = struct({
            "PredictionHorizon": np.array([[float(p)]]),
            "NumOfStates": np.array([[float(nx)]]),
            "NumOfOutputs": np.array([[float(ny)]]),
            "NumOfInputs": np.array([[float(nmv + nmd)]]),
            "Ts": np.asarray(d.get("Ts", 0.1), float),
            "ref": ref,
            "md": md_seq if md_seq is not None
            else np.zeros((p, 0)),
            "lastMV": lastmv.reshape(1, -1),
            "MVTarget": target.reshape(1, -1),
            "Parameters": opts.get("Parameters",
                                   CellArray([], (0, 0)))})

        def full_U(U):
            if nmd:
                mdv = md_seq if md_seq is not None \
                    else np.zeros((p, nmd))
                return np.hstack([U, mdv])
            return U

        def cost_and_grad(z):
            U = unpack(z)
            if sj is not None:
                X, Y, dX, dY = nl_sim(it, name, d, x0, U,
                                      md_seq, params, sens=True)
            else:
                X, Y = nl_sim(it, name, d, x0, U, md_seq, params)
                dX = dY = None
            du = np.diff(np.vstack([lastmv, U]), axis=0)
            if cf is not None:
                J = scalar(name, call_adapt(
                    it, name, cf,
                    [X, full_U(U), np.array([[0.0]]), data]),
                    "CustomCostFcn")
                if sj is None:
                    return J, None
                # gradient via sensitivities + finite
                # differences of the custom function in X, U
                grad = np.zeros(nb * nmv)
                eps = 1e-7
                for i in range(p + 1):
                    for j in range(nx):
                        Xp = X.copy()
                        Xp[i, j] += eps
                        Jp = scalar(name, call_adapt(
                            it, name, cf,
                            [Xp, full_U(U), np.array([[0.0]]),
                             data]), "CustomCostFcn")
                        grad += ((Jp - J) / eps) * (
                            dX[i, j] @ E)
                for i in range(p):
                    for j in range(nmv):
                        Up = U.copy()
                        Up[i, j] += eps
                        Jp = scalar(name, call_adapt(
                            it, name, cf,
                            [X, full_U(Up), np.array([[0.0]]),
                             data]), "CustomCostFcn")
                        grad += ((Jp - J) / eps) * E[i * nmv + j]
                return J, grad
            J = float(np.sum((wy * (Y - ref)) ** 2)
                      + np.sum((wu * (U - target)) ** 2)
                      + np.sum((wdu * du) ** 2))
            if sj is None:
                return J, None
            grad_full = np.zeros(p * nmv)
            for k in range(p):
                grad_full += 2 * dY[k].T @ (
                    (wy[k] ** 2) * (Y[k] - ref[k]))
            grad_full += 2 * (wu ** 2 * (U - target)).ravel()
            Rr = np.eye(p * nmv)
            for i in range(1, p):
                Rr[i * nmv:(i + 1) * nmv,
                   (i - 1) * nmv:i * nmv] -= np.eye(nmv)
            grad_full += 2 * Rr.T @ (
                (wdu ** 2).ravel() * du.ravel())
            return J, E.T @ grad_full

        cons = []
        if np.any(np.isfinite(ymin)) or np.any(np.isfinite(ymax)):
            def y_ineq(z):
                _, Y = nl_sim(it, name, d, x0, unpack(z),
                              md_seq, params)
                return np.r_[(Y - ymin).ravel(),
                             (ymax - Y).ravel()]
            cons.append({"type": "ineq", "fun": y_ineq})
        if np.any(np.isfinite(xmin)) or np.any(np.isfinite(xmax)):
            def x_ineq(z):
                X, _ = nl_sim(it, name, d, x0, unpack(z),
                              md_seq, params)
                return np.r_[(X[1:] - xmin).ravel(),
                             (xmax - X[1:]).ravel()]
            cons.append({"type": "ineq", "fun": x_ineq})
        if cc is not None:
            def custom_cons(z):
                U = unpack(z)
                X, _ = nl_sim(it, name, d, x0, U, md_seq,
                              params)
                pool = [X, full_U(U), np.array([[0.0]]), data]
                try:
                    out = call_adapt(it, name, cc, pool, nout=2)
                except Exception:
                    out = call_adapt(it, name, cc, pool, nout=1)
                if isinstance(out, (list, tuple)):
                    cineq = mat(name, out[0],
                                "CustomConstraintFcn").ravel() \
                        if not is_empty(out[0]) else np.zeros(0)
                    ceq = mat(name, out[1],
                              "CustomConstraintFcn").ravel() \
                        if len(out) > 1 and not is_empty(out[1]) \
                        else np.zeros(0)
                else:
                    cineq = mat(name, out,
                                "CustomConstraintFcn").ravel() \
                        if not is_empty(out) else np.zeros(0)
                    ceq = np.zeros(0)
                return cineq, ceq
            cons.append({"type": "ineq",
                         "fun": lambda z: -custom_cons(z)[0]})
            cons.append({"type": "eq",
                         "fun": lambda z: custom_cons(z)[1]})
        rows, rhs = [], []
        for i in range(nb):
            for j in range(nmv):
                for sign, lim in ((1, dumax[j]), (-1, -dumin[j])):
                    if not np.isfinite(lim):
                        continue
                    row = np.zeros(nb * nmv)
                    row[i * nmv + j] = sign
                    cst = lim
                    if i == 0:
                        cst = lim + sign * lastmv[j]
                    else:
                        row[(i - 1) * nmv + j] = -sign
                    rows.append(row)
                    rhs.append(cst)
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
        maxiter = int(opt_num(sopts, "MaxIterations", 500))
        ftol = opt_num(sopts, "OptimalityTolerance", 1e-12)
        opt = lazy_import("scipy.optimize")
        if sj is not None:
            res = opt.minimize(
                lambda z: cost_and_grad(z)[0], z0,
                jac=lambda z: cost_and_grad(z)[1],
                method="SLSQP", bounds=bnds, constraints=cons,
                options={"maxiter": maxiter, "ftol": ftol})
        else:
            res = opt.minimize(
                lambda z: cost_and_grad(z)[0], z0,
                method="SLSQP", bounds=bnds, constraints=cons,
                options={"maxiter": maxiter, "ftol": ftol})
        z = res.x
        U = unpack(z)
        X, Y = nl_sim(it, name, d, x0, U, md_seq, params)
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
            "Cost": np.array([[cost_and_grad(z)[0]]]),
            "ExitFlag": np.array([[flag]]),
            "Iterations": np.array([[float(res.nit)]])})
        new_opts = struct({
            "MpcClass": "nlmpcmoveopt",
            "InitialGuess": z.reshape(1, -1),
            "MVTarget": target.reshape(1, -1),
            "Parameters": opts.get("Parameters",
                                   CellArray([], (0, 0)))})
        return multi_out(it, [mv, new_opts, info])

    def multistage_move(it, a, d, nx, ny, nmv, nmd):
        name = "nlmpcmove"
        x0 = mat(name, a[1], "x").ravel()
        lastmv = mat(name, a[2], "lastmv").ravel()
        if len(x0) != nx or len(lastmv) != nmv:
            err(name, "x و lastmv اندازهٔ درست داشته باشند")
        p = int(float(np.asarray(
            d["PredictionHorizon"], float).ravel()[0]))
        if len(a) < 4 or not isinstance(a[3], StructArray) \
                or a[3].shape != (1, 1):
            err(name, "امضا (msobj,x,lastmv,simdata) است؛ "
                      "simdata از getSimulationData")
        simdata = a[3].data[0][0]
        params = []
        if isinstance(simdata.get("Parameters"), CellArray):
            ca = simdata["Parameters"]
            params = [ca.data[i][j] for i in range(ca.shape[0])
                      for j in range(ca.shape[1])]
        md_seq = None
        if "md" in simdata and not is_empty(simdata["md"]) \
                and nmd:
            md_seq = expand_rows(mat(name, simdata["md"], "md"),
                                 p)
        stages = nl_rows(d.get("Stages"), p + 1)
        mv_rows = nl_rows(d.get("MV"), nmv)
        umin = nl_bound(mv_rows, "Min", -np.inf)
        umax = nl_bound(mv_rows, "Max", np.inf)
        dumin = nl_bound(mv_rows, "RateMin", -np.inf)
        dumax = nl_bound(mv_rows, "RateMax", np.inf)
        st_rows = nl_rows(d.get("States"), nx)
        xmin = nl_bound(st_rows, "Min", -np.inf)
        xmax = nl_bound(st_rows, "Max", np.inf)

        def stage_pool(k, X, U):
            # stage k is 1-based; terminal stage p+1 sees
            # X[p] and the last move
            x = X[min(k - 1, p)]
            u = U[min(k - 1, p - 1)]
            md = md_seq[min(k - 1, p - 1)] \
                if md_seq is not None else np.zeros(nmd)
            pcell = CellArray([[params]], (1, len(params))) \
                if params else CellArray([], (0, 0))
            return [np.array([[float(k)]]), x.reshape(-1, 1),
                    u.reshape(-1, 1), md.reshape(-1, 1), pcell]

        def stage_cost(k, X, U):
            fcn = stages[k - 1].get("CostFcn")
            if fcn is None or is_empty(fcn):
                # default stage cost (documented remainder:
                # MathWorks requires CostFcn; the step-606
                # pin expects a move without one)
                x = X[min(k - 1, p)]
                if k <= p:
                    prev = lastmv if k == 1 else U[k - 2]
                    du = U[k - 1] - prev
                    return float(x @ x + 0.1 * du @ du)
                return float(x @ x)
            return scalar(name, call_adapt(
                it, name, fcn, stage_pool(k, X, U)), "CostFcn")

        def cost(z):
            U = z.reshape(p, nmv)
            X, _ = nl_sim(it, name, d, x0, U, md_seq, params)
            return float(sum(stage_cost(k, X, U)
                             for k in range(1, p + 2)))

        cons = []
        for key, typ, sign in (("InequalityConFcn", "ineq", -1),
                               ("EqualityConFcn", "eq", 1)):
            if any(stages[k].get(key) is not None
                   and not is_empty(stages[k].get(key))
                   for k in range(p + 1)):
                def make(key=key, sign=sign):
                    def fun(z):
                        U = z.reshape(p, nmv)
                        X, _ = nl_sim(it, name, d, x0, U,
                                      md_seq, params)
                        vals = []
                        for k in range(1, p + 2):
                            fcn = stages[k - 1].get(key)
                            if fcn is None or is_empty(fcn):
                                continue
                            v = call_adapt(
                                it, name, fcn,
                                stage_pool(k, X, U))
                            vals.extend(mat(name, v, key)
                                        .ravel())
                        return sign * np.array(vals)
                    return fun
                cons.append({"type": typ, "fun": make()})
        if np.any(np.isfinite(xmin)) or np.any(np.isfinite(xmax)):
            def x_ineq(z):
                X, _ = nl_sim(it, name, d, x0, z.reshape(p, nmv),
                              md_seq, params)
                return np.r_[(X[1:] - xmin).ravel(),
                             (xmax - X[1:]).ravel()]
            cons.append({"type": "ineq", "fun": x_ineq})
        rows, rhs = [], []
        for i in range(p):
            for j in range(nmv):
                for sign, lim in ((1, dumax[j]), (-1, -dumin[j])):
                    if not np.isfinite(lim):
                        continue
                    row = np.zeros(p * nmv)
                    row[i * nmv + j] = sign
                    cst = lim
                    if i == 0:
                        cst = lim + sign * lastmv[j]
                    else:
                        row[(i - 1) * nmv + j] = -sign
                    rows.append(row)
                    rhs.append(cst)
        if rows:
            Rm, rv = np.array(rows), np.array(rhs)
            cons.append({"type": "ineq",
                         "fun": lambda z: rv - Rm @ z,
                         "jac": lambda z: -Rm})
        z0 = np.tile(np.clip(lastmv, umin, umax), p)
        ig = simdata.get("InitialGuess")
        if isinstance(ig, StructArray) and ig.shape == (1, 1):
            U0 = ig.data[0][0].get("U")
            if U0 is not None and not is_empty(U0):
                g = mat(name, U0, "InitialGuess.U").ravel()
                if len(g) == p * nmv:
                    z0 = g.copy()
        elif ig is not None and not is_empty(ig):
            g = mat(name, ig, "InitialGuess").ravel()
            if len(g) == p * nmv:
                z0 = g.copy()
        bnds = [(umin[j], umax[j]) for _ in range(p)
                for j in range(nmv)]
        sopts = nl_solver_opts(d)
        opt = lazy_import("scipy.optimize")
        res = opt.minimize(
            cost, z0, method="SLSQP", bounds=bnds,
            constraints=cons,
            options={"maxiter": int(opt_num(
                sopts, "MaxIterations", 500)),
                "ftol": opt_num(sopts, "OptimalityTolerance",
                                1e-12)})
        z = res.x
        U = z.reshape(p, nmv)
        X, Y = nl_sim(it, name, d, x0, U, md_seq, params)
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
        new_sim = copy.deepcopy(a[3]) if len(a) > 3 \
            and isinstance(a[3], StructArray) else struct({})
        if isinstance(new_sim, StructArray) \
                and new_sim.shape == (1, 1):
            nd = new_sim.data[0][0]
            nd["InitialGuess"] = struct({
                "X": X, "U": U, "Slack": np.array([[0.0]])})
            if "InitialGuess" not in new_sim.fields:
                new_sim.fields.append("InitialGuess")
        return multi_out(it, [mv, new_sim, info])

    def b_multistage_ctor(it, a):
        name = "nlmpcMultistage"
        obj = call_orig(name, it, a, 1)
        d = obj.data[0][0]
        p = int(float(np.asarray(
            d["PredictionHorizon"], float).ravel()[0]))
        d["Stages"] = struct_array([{
            "CostFcn": np.zeros((0, 0)),
            "InequalityConFcn": np.zeros((0, 0)),
            "EqualityConFcn": np.zeros((0, 0))}
            for _ in range(p + 1)])
        if "Stages" not in obj.fields:
            obj.fields.append("Stages")
        return obj

    def b_sim_data(it, a):
        name = "getSimulationData"
        if len(a) != 1 or not isinstance(a[0], StructArray) \
                or a[0].data[0][0].get("MpcClass") not in (
                    "nlmpc", "nlmpcMultistage"):
            return delegate(name, it, a)
        d, nx, ny, nmv, nmd = nl_parts(name, a[0])
        p = int(float(np.asarray(
            d["PredictionHorizon"], float).ravel()[0]))
        return struct({
            "InitialGuess": struct({
                "X": np.zeros((p + 1, nx)),
                "U": np.zeros((p, nmv)),
                "Slack": np.array([[0.0]])}),
            "ref": np.zeros((p, ny)),
            "md": np.zeros((p, nmd)),
            "Parameters": CellArray([], (0, 0))})

    override("mpcActiveSetSolver", b_qp_solver("mpcActiveSetSolver"),
             "مجموعهٔ فعال واقعی با MaxIterations و شروع گرم "
             "iA0 و exitflag صفر هنگام سقف تکرار (D7).")
    override("mpcInteriorPointSolver",
             b_qp_solver("mpcInteriorPointSolver"),
             "نقطهٔ درونی اولیه–دوگان Mehrotra با تلرانس‌های "
             "بهینه‌گی و مکملیت و سقف تکرار (D7).")
    override("mpcqpsolver", b_qp_solver("mpcqpsolver"),
             "مجموعهٔ فعال با MaxIter و FeasibilityTol (D7).")
    override("generateExplicitMPC", b_generate_explicit,
             "شمارش ناحیه‌های چندوجهی mpQP برای ابعاد کوچک؛ "
             "بزرگ‌تر از سقف به جای‌نگهدار پیشین می‌رود (D1).")
    override("mpcmoveExplicit", b_move_explicit,
             "ارزیابی قانون ناحیه‌ای F*theta+G و شمارهٔ ناحیه؛ "
             "بیرون بازه قانون دقیق QP با ناحیهٔ صفر (D1).")
    override("mpcmoveAdaptive", b_move_adaptive,
             "آرایهٔ گیاه LTV، یک مدل در هر گام پیش‌بینی؛ گیاه "
             "یگانه به نسخهٔ پیشین (D2).")
    override("nlmpcmove", b_nlmpcmove,
             "هزینه و قید سفارشی و ژاکوبین تحلیلی و تلرانس "
             "حل‌گر و انتگرال تطبیقی RK45 و اجرای چندمرحله‌ای "
             "(D3 و D4)؛ صورت گسستهٔ استاندارد به نسخهٔ پیشین.")
    override("nlmpcMultistage", b_multistage_ctor,
             "Stages با CostFcn و InequalityConFcn و "
             "EqualityConFcn برای p+1 مرحله (D4).")
    override("getSimulationData", b_sim_data,
             "simdata با InitialGuess و ref و md و Parameters "
             "(D4).")
    override("getCodeGenerationData", b_get_codegen,
             "configData با H و F و A متراکم QP و وزن و کران "
             "واقعی در onlineData (D5).")
    override("mpcmoveCodeGeneration", b_move_codegen,
             "وزن و مدل آنلاین onlineData در حرکت اثر دارند "
             "(D5).")
    override("mpcmove", b_mpcmove,
             "مدل اغتشاش خروجی غیرانتگرال‌گیر در تخمین‌گر و "
             "پیش‌بینی؛ در غیر این صورت نسخهٔ پیشین (D6).")
    override("cloffset", b_cloffset,
             "بهرهٔ DC حلقه‌بستهٔ خطی‌شده با تخمین‌گر و قانون "
             "نامقید، برای هر مدل اغتشاش (D6).")

    return S
