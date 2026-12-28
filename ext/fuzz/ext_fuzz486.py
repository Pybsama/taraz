"""گام ۴۸۶ — هستهٔ Model Predictive Control Toolbox (لاین ۲).

نام ``mpc`` از پیش با امضای نامتلبی نه‌ورودی (گام ۴۳۱) اشغال است و
ثبت ext_fuzz نمی‌تواند آن را بازتعریف کند؛ پس سازندهٔ مستند
``mpc(plant,ts,P,M,...)`` نقص کاتالوگ‌شدهٔ D1 است و کنترلر اینجا
ساختاری با همان ویژگی‌های مستند (Model.Plant و Ts و
PredictionHorizon و ControlHorizon و Weights و MV و OV) است.
هشت همسایهٔ مستند غایب ساخته شد: setmpcsignals و mpcstate و
mpcmove و mpcmoveopt و mpcverbosity و getoutdist و getindist و
setoutdist/setindist در شمار نیستند (handle می‌خواهند، D).
هزینهٔ QP وزن‌های مربع‌شده دارد — مثال مستند MathWorks
(Plant=ss(0.8,0.5,0.25,0,2)، افق ۱۰، بلوک [2 3 5]، قید MV
[-2,2] و نرخ [-1,1]، Plant=2.8 و LastMove=0.85 و r=1) هزینهٔ
منتشرشدهٔ 0.0793 و حرکت نخست 1.85 می‌دهد و شاهد fuzz_486.py
(سه بذر، مرجع شمارش مجموعهٔ فعال مستقل) آن را پین می‌کند.
جزئیات و نقص‌ها در fuzz486-fa.md.
"""

_VERBOSITY = ["on"]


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

    # ---------- plant / controller parsing ----------
    def plant_of(name, v):
        d = sdict(name, v, "plant")
        for f in ("A", "B", "C", "D"):
            if f not in d:
                err(name, "plant مدل ss با A و B و C و D است")
        A = mat(name, d["A"], "A")
        B = mat(name, d["B"], "B")
        C = mat(name, d["C"], "C")
        D = mat(name, d["D"], "D")
        nx = A.shape[0]
        if A.shape[1] != nx or B.shape[0] != nx or \
                C.shape[1] != nx or D.shape != (C.shape[0], B.shape[1]):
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
            a = mat(name, v, names[0]).ravel()
            return [int(x) - 1 for x in a]

        mv = idx(igd, ("ManipulatedVariables", "MV"),
                 range(nu))
        md = idx(igd, ("MeasuredDisturbances", "MD"), [])
        ud = idx(igd, ("UnmeasuredDisturbances", "UD"), [])
        mo = idx(ogd, ("MeasuredOutputs", "MO"), range(ny))
        uo = idx(ogd, ("UnmeasuredOutputs", "UO"), [])
        return {"raw": d, "A": A, "B": B, "C": C, "D": D,
                "Ts": ts, "nx": nx, "nu": nu, "ny": ny,
                "mv": mv, "md": md, "ud": ud, "mo": mo, "uo": uo}

    def controller(name, v):
        d = sdict(name, v, "mpcobj")
        model = field(d, "Model")
        if model is None:
            err(name, "mpcobj.Model.Plant لازم است (سازندهٔ "
                      "mpc(plant) در این گام نیست؛ D1)")
        md = sdict(name, model, "Model")
        if "Plant" not in md:
            err(name, "mpcobj.Model.Plant لازم است")
        pl = plant_of(name, md["Plant"])
        if not pl["mv"]:
            err(name, "دست‌کم یک MV لازم است")
        if np.any(np.abs(pl["D"][:, pl["mv"]]) > 0):
            err(name, "feedthrough مستقیم MV به خروجی پشتیبانی "
                      "نمی‌شود (مستند)")
        ts = scalar(name, d["Ts"], "Ts", positive=True) \
            if "Ts" in d else pl["Ts"]
        if ts <= 0:
            err(name, "Ts مثبت لازم است")
        p = int(scalar(name, d["PredictionHorizon"],
                       "PredictionHorizon", positive=True)) \
            if "PredictionHorizon" in d else 10
        if "ControlHorizon" in d:
            ch = mat(name, d["ControlHorizon"],
                     "ControlHorizon").ravel()
            if np.any(ch < 1) or np.any(ch != np.round(ch)):
                err(name, "ControlHorizon عدد صحیح مثبت یا بردار "
                          "بلوک‌هاست")
            ch = [int(x) for x in ch]
            if len(ch) == 1:
                if ch[0] > p:
                    err(name, "ControlHorizon از PredictionHorizon "
                              "بزرگ‌تر نیست")
                blocks = [1] * ch[0]
                if ch[0] < p:
                    blocks.append(p - ch[0])
            else:
                blocks = []
                s = 0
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
                if k in nd.data[0][0]:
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
                return np.tile(np.asarray(default, dtype=float),
                               (p, 1))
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
                a = np.vstack([a, np.tile(a[-1], (p - a.shape[0], 1))])
            return a

        if ny <= nmv:
            ov_def = np.ones(ny)
        else:
            ov_def = np.zeros(ny)
            pref = list(pl["mo"]) + list(pl["uo"])
            for j in pref[:nmv]:
                ov_def[j] = 1.0
        w_ov = weights(("OutputVariables", "OV", "Output"), ny,
                       ov_def)
        w_mv = weights(("ManipulatedVariables", "MV", "Input"),
                       nmv, np.zeros(nmv))
        w_rate = weights(
            ("ManipulatedVariablesRate", "MVRate", "InputRate"),
            nmv, np.full(nmv, 0.1))

        def var_struct(names, n):
            v = field(d, *names)
            rows = []
            if isinstance(v, StructArray):
                flat = [v.data[i][j] for i in range(v.shape[0])
                        for j in range(v.shape[1])]
                rows = flat[:n]
            while len(rows) < n:
                rows.append({})
            return rows

        def bounds(rows, key, default):
            out = np.full((p, len(rows)), default, dtype=float)
            for j, row in enumerate(rows):
                if key in row and not is_empty(row[key]):
                    a = mat(name, row[key], key, finite=False).ravel()
                    if a.size > p:
                        err(name, f"{key} حداکثر {p} عنصر دارد")
                    out[:a.size, j] = a
                    if a.size < p:
                        out[a.size:, j] = a[-1]
                for sf in ("ScaleFactor",):
                    if sf in row and scalar(name, row[sf], sf) != 1:
                        err(name, "ScaleFactor غیر از ۱ پشتیبانی "
                                  "نمی‌شود (D)")
                for ecr in ("MinECR", "MaxECR", "RateMinECR",
                            "RateMaxECR"):
                    if ecr in row and np.any(
                            mat(name, row[ecr], ecr).ravel() > 0):
                        err(name, "قید نرم (ECR) پشتیبانی نمی‌شود (D)")
            return out

        mv_rows = var_struct(("ManipulatedVariables", "MV"), nmv)
        ov_rows = var_struct(("OutputVariables", "OV"), ny)
        target = nom["U"][pl["mv"]].copy()
        for j, row in enumerate(mv_rows):
            if "Target" in row and not is_empty(row["Target"]):
                t = text_of(row["Target"])
                if t is None:
                    target[j] = scalar(name, row["Target"], "Target")
                elif t.strip().lower() != "nominal":
                    err(name, "MV.Target عدد یا 'nominal' است")
        return {"raw": d, "model": md, "plant": pl, "Ts": ts,
                "p": p, "blocks": blocks, "nom": nom,
                "w_ov": w_ov, "w_mv": w_mv, "w_rate": w_rate,
                "mv_min": bounds(mv_rows, "Min", -np.inf),
                "mv_max": bounds(mv_rows, "Max", np.inf),
                "rate_min": bounds(mv_rows, "RateMin", -np.inf),
                "rate_max": bounds(mv_rows, "RateMax", np.inf),
                "ov_min": bounds(ov_rows, "Min", -np.inf),
                "ov_max": bounds(ov_rows, "Max", np.inf),
                "target": target}

    # ---------- setmpcsignals ----------
    def b_setmpcsignals(it, args):
        name = "setmpcsignals"
        if len(args) < 3 or len(args) % 2 == 0:
            err(name, "setmpcsignals(plant,'MV',idx,...) است")
        pl = plant_of(name, args[0])
        aliases = {
            "mv": "mv", "manipulatedvariables": "mv",
            "manipulated": "mv", "input": "mv",
            "md": "md", "measureddisturbances": "md",
            "ud": "ud", "unmeasureddisturbances": "ud",
            "unmeasured": "ud",
            "mo": "mo", "measuredoutputs": "mo",
            "uo": "uo", "unmeasuredoutputs": "uo",
        }
        given = {}
        for i in range(1, len(args), 2):
            t = text_of(args[i])
            if t is None or t.strip().lower() not in aliases:
                err(name, "نوع سیگنال MV/MD/UD/MO/UO است")
            key = aliases[t.strip().lower()]
            if key in given:
                err(name, f"نوع {t} تکراری است")
            a = mat(name, args[i + 1], t).ravel() \
                if not is_empty(args[i + 1]) else np.array([])
            if np.any(a != np.round(a)):
                err(name, "اندیس‌ها عدد صحیح‌اند")
            given[key] = [int(x) - 1 for x in a]
        for keys, n, what in ((("mv", "md", "ud"), pl["nu"], "ورودی"),
                              (("mo", "uo"), pl["ny"], "خروجی")):
            seen = []
            for k in keys:
                for j in given.get(k, []):
                    if j < 0 or j >= n:
                        err(name, f"اندیس {what} بیرون از بازه است")
                    if j in seen:
                        err(name, f"اندیس {what} تکراری/هم‌پوشان است")
                    seen.append(j)
            rest = [j for j in range(n) if j not in seen]
            first = keys[0]
            if first not in given:
                given[first] = rest
            elif rest and given[first]:
                # unspecified signals keep the documented default
                # class (MV for inputs, MO for outputs); an
                # explicitly empty MV/MO is not refilled
                given[first] = sorted(given[first] + rest)
            for k in keys[1:]:
                given.setdefault(k, [])
        if not given["mv"]:
            err(name, "دست‌کم یک MV لازم است")
        d = dict(pl["raw"])

        def idx_arr(v):
            return np.array([v], dtype=float) + 1 if v \
                else np.zeros((0, 0))

        d["InputGroup"] = struct({
            "ManipulatedVariables": idx_arr(given["mv"]),
            "MeasuredDisturbances": idx_arr(given["md"]),
            "UnmeasuredDisturbances": idx_arr(given["ud"])})
        d["OutputGroup"] = struct({
            "MeasuredOutputs": idx_arr(given["mo"]),
            "UnmeasuredOutputs": idx_arr(given["uo"])})
        return struct(d)

    # ---------- mpcstate ----------
    def b_mpcstate(it, args):
        name = "mpcstate"
        if not 1 <= len(args) <= 6:
            err(name, "mpcstate(mpcobj,plant,disturbance,noise,"
                      "lastMove,covariance) است")
        c = controller(name, args[0])
        pl, nom = c["plant"], c["nom"]
        vals = [None] * 5
        for i, v in enumerate(args[1:]):
            if not is_empty(v):
                vals[i] = v
        plant = vec(name, vals[0], pl["nx"], "Plant") \
            if vals[0] is not None else nom["X"].copy()
        nmo = len(pl["mo"])
        dist = vec(name, vals[1], nmo, "Disturbance") \
            if vals[1] is not None else np.zeros(nmo)
        noise = mat(name, vals[2], "Noise").ravel() \
            if vals[2] is not None else np.array([])
        last = vec(name, vals[3], len(pl["mv"]), "LastMove") \
            if vals[3] is not None else nom["U"][pl["mv"]].copy()
        cov = mat(name, vals[4], "Covariance") \
            if vals[4] is not None else np.zeros((0, 0))
        return struct({
            "Plant": plant.reshape(-1, 1),
            "Disturbance": dist.reshape(-1, 1) if nmo
            else np.zeros((1, 0)),
            "Noise": noise.reshape(1, -1),
            "LastMove": last.reshape(-1, 1),
            "Covariance": cov})

    # ---------- mpcmoveopt / mpcverbosity ----------
    OPT_FIELDS = ("OutputWeights", "MVWeights", "MVRateWeights",
                  "ECRWeight", "OutputMin", "OutputMax", "MVMin",
                  "MVMax", "MVRateMin", "MVRateMax", "MVTarget")

    def b_mpcmoveopt(it, args):
        if args:
            err("mpcmoveopt", "mpcmoveopt بی‌ورودی است؛ ویژگی‌ها "
                              "با نقطه تنظیم می‌شوند")
        return struct({f: np.zeros((0, 0)) for f in OPT_FIELDS})

    def b_mpcverbosity(it, args):
        name = "mpcverbosity"
        if len(args) > 1:
            err(name, "mpcverbosity('on'|'off') است")
        old = _VERBOSITY[0]
        if args:
            t = text_of(args[0])
            if t is None or t.strip().lower() not in ("on", "off"):
                err(name, "mpcverbosity('on'|'off') است")
            _VERBOSITY[0] = t.strip().lower()
        return old

    # ---------- getoutdist / getindist ----------
    def dist_model(name, args, kind):
        if len(args) != 1:
            err(name, f"{name}(mpcobj) است")
        c = controller(name, args[0])
        custom = field(c["model"],
                       "Disturbance" if kind == "in" else "OutDist")
        if custom is not None:
            return custom
        n = len(c["plant"]["ud"]) if kind == "in" \
            else len(c["plant"]["mo"])
        if n == 0:
            return struct({"A": np.zeros((0, 0)),
                           "B": np.zeros((0, 0)),
                           "C": np.zeros((0, 0)),
                           "D": np.zeros((0, 0)),
                           "Ts": np.array([[c["Ts"]]])})
        return struct({"A": np.eye(n), "B": np.eye(n),
                       "C": np.eye(n), "D": np.zeros((n, n)),
                       "Ts": np.array([[c["Ts"]]])})

    def b_getoutdist(it, args):
        return dist_model("getoutdist", args, "out")

    def b_getindist(it, args):
        return dist_model("getindist", args, "in")

    # ---------- mpcmove ----------
    def b_mpcmove(it, args):
        name = "mpcmove"
        if not 2 <= len(args) <= 6:
            err(name, "mpcmove(mpcobj,xc,ym,r,v,options) است")
        c = controller(name, args[0])
        pl, p, nom = c["plant"], c["p"], c["nom"]
        nmv, nmd, nmo, ny = (len(pl["mv"]), len(pl["md"]),
                             len(pl["mo"]), pl["ny"])
        xc = sdict(name, args[1], "xc")
        x0 = vec(name, xc["Plant"], pl["nx"], "xc.Plant") \
            if "Plant" in xc else nom["X"].copy()
        dist = np.zeros(nmo)
        if "Disturbance" in xc and not is_empty(xc["Disturbance"]):
            dist = vec(name, xc["Disturbance"], nmo,
                       "xc.Disturbance")
        last = vec(name, xc["LastMove"], nmv, "xc.LastMove") \
            if "LastMove" in xc else nom["U"][pl["mv"]].copy()

        def opt_arg(i):
            return args[i] if len(args) > i and \
                not is_empty(args[i]) else None

        ym = opt_arg(2)
        if ym is not None:
            vec(name, ym, nmo, "ym")  # validated; estimator D
        r_in = opt_arg(3)
        if r_in is None:
            r = np.tile(nom["Y"], (p, 1))
        else:
            r = mat(name, r_in, "r")
            if r.shape[1] != ny and r.size == ny:
                r = r.reshape(1, ny)
            if r.shape[1] != ny or r.shape[0] > p:
                err(name, f"r ماتریس حداکثر {p}×{ny} است")
            if r.shape[0] < p:
                r = np.vstack([r, np.tile(r[-1], (p - r.shape[0], 1))])
        v_in = opt_arg(4)
        if nmd == 0:
            if v_in is not None:
                err(name, "گیاه MD ندارد؛ v باید [] باشد")
            v = np.zeros((p + 1, 0))
        elif v_in is None:
            v = np.tile(nom["U"][pl["md"]], (p + 1, 1))
        else:
            v = mat(name, v_in, "v")
            if v.shape[1] != nmd and v.size == nmd:
                v = v.reshape(1, nmd)
            if v.shape[1] != nmd or v.shape[0] > p + 1:
                err(name, f"v ماتریس حداکثر {p + 1}×{nmd} است")
            if v.shape[0] < p + 1:
                v = np.vstack([v, np.tile(v[-1],
                                           (p + 1 - v.shape[0], 1))])

        # runtime options override
        mv_min, mv_max = c["mv_min"].copy(), c["mv_max"].copy()
        rate_min, rate_max = c["rate_min"].copy(), \
            c["rate_max"].copy()
        ov_min, ov_max = c["ov_min"].copy(), c["ov_max"].copy()
        w_ov, w_mv, w_rate = c["w_ov"].copy(), c["w_mv"].copy(), \
            c["w_rate"].copy()
        target = c["target"].copy()
        if len(args) > 5 and not is_empty(args[5]):
            od = sdict(name, args[5], "options")

            def override(key, cur, n, what):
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
                    a = np.vstack([a, np.tile(
                        a[-1], (p - a.shape[0], 1))])
                return a

            mv_min = override("MVMin", mv_min, nmv, "MVMin")
            mv_max = override("MVMax", mv_max, nmv, "MVMax")
            rate_min = override("MVRateMin", rate_min, nmv, "r")
            rate_max = override("MVRateMax", rate_max, nmv, "r")
            ov_min = override("OutputMin", ov_min, ny, "o")
            ov_max = override("OutputMax", ov_max, ny, "o")
            w_ov = override("OutputWeights", w_ov, ny, "w")
            w_mv = override("MVWeights", w_mv, nmv, "w")
            w_rate = override("MVRateWeights", w_rate, nmv, "w")
            if "MVTarget" in od and not is_empty(od["MVTarget"]):
                target = vec(name, od["MVTarget"], nmv, "MVTarget")
            if np.any(w_ov < 0) or np.any(w_mv < 0) or \
                    np.any(w_rate < 0):
                err(name, "وزن‌ها نامنفی‌اند")

        # condensed prediction in deviation variables
        A, B, C, D = pl["A"], pl["B"], pl["C"], pl["D"]
        Bmv, Bmd = B[:, pl["mv"]], B[:, pl["md"]]
        Dmd = D[:, pl["md"]]
        blocks = c["blocks"]
        nb = len(blocks)
        expand = np.zeros((p, nb))
        s = 0
        for j, b in enumerate(blocks):
            expand[s:s + b, j] = 1.0
            s += b
        # free response (u = nominal MV) and MV sensitivity
        x = x0 - nom["X"]
        y_free = np.zeros((p, ny))
        sens = np.zeros((p, ny, nb, nmv))
        x_sens = np.zeros((pl["nx"], nb, nmv))
        xs = [x0.copy()]
        for i in range(p):
            dv = v[i] - nom["U"][pl["md"]] if nmd else np.zeros(0)
            x = A @ x + (Bmd @ dv if nmd else 0.0)
            x_sens = np.einsum("ab,bjk->ajk", A, x_sens)
            for j in range(nb):
                if expand[i, j]:
                    x_sens[:, j, :] += Bmv
            y_free[i] = nom["Y"] + C @ x + \
                (Dmd @ dv if nmd else 0.0)
            sens[i] = np.einsum("ab,bjk->ajk", C, x_sens)
            if nmd:
                pass
            y_free[i, pl["mo"]] += dist
            sens[i, pl["mo"], :, :] += 0.0
        # decision z (nb*nmv), u_i = expand_i z + nominal MV dev 0:
        # z holds absolute MV values; deviation = z - nomU_mv
        nom_mv = nom["U"][pl["mv"]]
        # y = y_free + S (z - nom_mv repeated)
        S = sens.reshape(p * ny, nb * nmv)
        y0 = y_free.ravel() - S @ np.tile(nom_mv, nb)
        E = np.kron(expand, np.eye(nmv))          # u = E z
        # cost: sum w^2 (y-r)^2 + w_mv^2 (u-target)^2
        #       + w_rate^2 (u_i-u_{i-1})^2
        Wy = np.diag((w_ov ** 2).ravel())
        Hess = S.T @ Wy @ S
        grad = S.T @ Wy @ (y0 - r.ravel())
        Wm = np.diag((w_mv ** 2).ravel())
        Hess += E.T @ Wm @ E
        grad += E.T @ Wm @ (-np.tile(target, p))
        # rate: du = R E z - e0*last
        Rr = np.eye(p * nmv)
        for i in range(1, p):
            Rr[i * nmv:(i + 1) * nmv,
               (i - 1) * nmv:i * nmv] -= np.eye(nmv)
        Wr = np.diag((w_rate ** 2).ravel())
        RE = Rr @ E
        Hess += RE.T @ Wr @ RE
        last_vec = np.zeros(p * nmv)
        last_vec[:nmv] = last
        grad += RE.T @ Wr @ (-last_vec)
        Hess = (Hess + Hess.T) / 2
        const = float((y0 - r.ravel()) @ Wy @ (y0 - r.ravel())
                      + np.tile(target, p) @ Wm @ np.tile(target, p)
                      + last_vec @ Wr @ last_vec)

        # inequality constraints G z <= h
        Gs, hs = [], []

        def add(G, h):
            Gs.append(G)
            hs.append(h)

        add(E, mv_max.ravel())
        add(-E, -mv_min.ravel())
        add(RE, rate_max.ravel() + last_vec)
        add(-RE, -rate_min.ravel() - last_vec)
        add(S, ov_max.ravel() - y0)
        add(-S, -ov_min.ravel() + y0)
        G = np.vstack(Gs)
        h = np.concatenate(hs)
        finite = np.isfinite(h)
        G, h = G[finite], h[finite]

        from scipy.optimize import LinearConstraint, minimize
        z0 = np.tile(np.clip(last, np.nan_to_num(
            mv_min[0], nan=-1e9, posinf=1e9, neginf=-1e9),
            np.nan_to_num(mv_max[0], nan=1e9, posinf=1e9,
                          neginf=-1e9)), nb)
        fun = lambda z: float(z @ Hess @ z + 2 * grad @ z)
        jac = lambda z: 2 * Hess @ z + 2 * grad
        # trust-constr on the condensed QP; SLSQP as fallback.
        # Feasibility is judged by the constraint violation of the
        # returned point, not by a solver success flag (SLSQP
        # reports failure on some feasible blocked problems).
        cands = []
        try:
            res = minimize(
                fun, z0, jac=jac, hess=lambda z: 2 * Hess,
                constraints=[LinearConstraint(G, -np.inf, h)]
                if h.size else [],
                method="trust-constr",
                options={"gtol": 1e-12, "xtol": 1e-14,
                         "maxiter": 1000})
            cands.append(res.x)
        except Exception:
            pass
        try:
            res = minimize(
                fun, z0, jac=jac, method="SLSQP",
                constraints=[{"type": "ineq",
                              "fun": lambda z: h - G @ z,
                              "jac": lambda z: -G}] if h.size else [],
                options={"ftol": 1e-14, "maxiter": 500})
            cands.append(res.x)
        except Exception:
            pass
        z, feasible = z0, False
        for cand in cands:
            viol = np.max(G @ cand - h) if h.size else -np.inf
            if viol <= 1e-7 and (not feasible or fun(cand) < fun(z)):
                z, feasible = cand, True
        if not feasible:
            info = struct({
                "Uopt": np.vstack([np.tile(last, (p, 1)),
                                   last.reshape(1, -1)]),
                "Yopt": np.zeros((p + 1, ny)),
                "Xopt": np.zeros((p + 1, pl["nx"])),
                "Topt": (c["Ts"] * np.arange(p + 1)).reshape(-1, 1),
                "Slack": np.array([[0.0]]),
                "Iterations": np.array([[-1.0]]),
                "QPCode": "infeasible",
                "Cost": np.array([[0.0]])})
            return multi_out(it, [last.reshape(-1, 1), info])
        U = (E @ z).reshape(p, nmv)
        Y = (y0 + S @ z).reshape(p, ny)
        cost = float(z @ Hess @ z + 2 * grad @ z + const)
        # state sequence with optimal moves
        x = x0 - nom["X"]
        Xopt = [x0.copy()]
        for i in range(p):
            dv = v[i] - nom["U"][pl["md"]] if nmd else np.zeros(0)
            x = A @ x + Bmv @ (U[i] - nom_mv) + \
                (Bmd @ dv if nmd else 0.0)
            Xopt.append(x + nom["X"])
        y_now = nom["Y"] + C @ (x0 - nom["X"]) + \
            (Dmd @ (v[0] - nom["U"][pl["md"]]) if nmd else 0.0)
        y_now = y_now.copy()
        y_now[pl["mo"]] += dist
        info = struct({
            "Uopt": np.vstack([U, U[-1]]),
            "Yopt": np.vstack([y_now, Y]),
            "Xopt": np.array(Xopt),
            "Topt": (c["Ts"] * np.arange(p + 1)).reshape(-1, 1),
            "Slack": np.array([[0.0]]),
            "Iterations": np.array([[1.0]]),
            "QPCode": "feasible",
            "Cost": np.array([[max(cost, 0.0)]])})
        return multi_out(it, [U[0].reshape(-1, 1), info])

    S = {}

    def add(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    add("setmpcsignals", b_setmpcsignals,
        "plant = setmpcsignals(plant,'MV',1,'MD',2,'UD',3,'MO',1,"
        "'UO',2)\nنوع سیگنال‌های گیاه MPC را در InputGroup و "
        "OutputGroup می‌نشاند؛ نامشخص‌ها پیش‌فرض MV/MO می‌مانند.\n"
        "مثال: p = setmpcsignals(ss(0.8,[0.5 0.1],0.25,[0 0],2),"
        "'MV',1,'MD',2)", (-1, 1))
    add("mpcstate", b_mpcstate,
        "xc = mpcstate(mpcobj,plant,disturbance,noise,lastMove,"
        "covariance)\nحالت کنترلر MPC با Plant و Disturbance و "
        "Noise و LastMove و Covariance؛ [] یعنی پیش‌فرض.\n"
        "مثال: plant=ss(0.8,0.5,0.25,0,2);obj=struct();obj.Model.Plant=plant;obj.Ts=2;xc=mpcstate(obj)", (-1, 1))
    add("mpcmove", b_mpcmove,
        "[mv,info] = mpcmove(mpcobj,xc,ym,r,v,options)\nحرکت "
        "بهینهٔ MPC از حل QP افق پیش‌بینی با وزن‌های مربع‌شده و "
        "قیدهای MV و نرخ و OV؛ info شامل Uopt و Yopt و Xopt و "
        "Topt و Slack و Iterations و QPCode و Cost است.\n"
        "مثال: plant=ss(0.8,0.5,0.25,0,2);obj=struct();obj.Model.Plant=plant;obj.Ts=2;xc=mpcstate(obj);[u,info]=mpcmove(obj,xc,0,1)", (-1, 2))
    add("mpcmoveopt", b_mpcmoveopt,
        "options = mpcmoveopt\nگزینه‌های زمان‌اجرای mpcmove "
        "(MVMin و MVMax و OutputMin و وزن‌ها و ...)؛ همه [] تا "
        "با نقطه تنظیم شوند.\nمثال: o = mpcmoveopt(); o.MVMax = 1",
        (0, 1))
    add("mpcverbosity", b_mpcverbosity,
        "old = mpcverbosity('off')\nپیام‌های خط فرمان MPC را "
        "روشن/خاموش می‌کند و وضعیت پیشین را برمی‌گرداند.\n"
        "مثال: old = mpcverbosity('off')", (-1, 1))
    add("getoutdist", b_getoutdist,
        "model = getoutdist(mpcobj)\nمدل اغتشاش خروجی؛ پیش‌فرض "
        "انتگرال‌گیر روی هر خروجی اندازه‌گیری‌شده است.\n"
        "مثال: plant=ss(0.8,0.5,0.25,0,2);obj=struct();obj.Model.Plant=plant;obj.Ts=2;d=getoutdist(obj)", (1, 1))
    add("getindist", b_getindist,
        "model = getindist(mpcobj)\nمدل اغتشاش ورودی اندازه‌گیری‌"
        "نشده؛ پیش‌فرض انتگرال‌گیر روی هر UD است.\n"
        "مثال: plant=ss(0.8,0.5,0.25,0,2);obj=struct();obj.Model.Plant=plant;obj.Ts=2;d=getindist(obj)", (1, 1))
    return S
