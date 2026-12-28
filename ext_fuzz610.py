"""گام ۶۱۰ — ماندهٔ مستند System Identification Toolbox (لاین ۲).

هسته در گام ۴۳۸ و بستن D1 تا D4 در گام ۴۴۱ ساخته شد؛ این گام
ماندهٔ مستند و غایب را می‌سازد (۲۴ نام): سازنده‌های idproc و
idgrey و idnlgrey و idnlhw، برآوردگرهای greyest و nlgreyest و
nlhw، ابزار پارامتر init و getpar و setpar، حالت آغازین
findstates و data2state، دادهٔ merge و getexp و idresamp و
مجموعه‌گزینه‌های *Options. قراردادها از صفحه‌های رسمی
MathWorks (R2026b) خوانده شد؛ برآورد با کمینه‌سازی خطای
شبیه‌سازی (SciPy least_squares) است. انحراف‌ها D1 تا D8 در
fuzz610-fa.md کاتالوگ دارند. ثبت با glob خودکار ext_*.py است؛
mr.py دست نخورد و هیچ نام موجودی override نمی‌شود.
"""

import copy
import math
import re


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    CellArray = H["CellArray"]
    StructArray = H["StructArray"]
    StringArray = H["StringArray"]
    multi_out = H["multi_out"]
    cat = "شناسایی سیستم"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def struct(d):
        return StructArray(list(d.keys()), [[dict(d)]])

    def is_empty(v):
        return isinstance(v, np.ndarray) and v.size == 0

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

    def cell_items(v):
        if isinstance(v, CellArray):
            return [x for row in v.data for x in row]
        return None

    def nv_pairs(name, args, allowed):
        out = {}
        if len(args) % 2:
            err(name, "جفت‌های نام-مقدار لازم است")
        for i in range(0, len(args), 2):
            k = text_of(args[i])
            if k is None:
                err(name, "نام گزینه رشته است")
            match = [x for x in allowed
                     if x.lower() == k.lower()]
            if not match:
                err(name, f"گزینهٔ ناشناخته {k}")
            out[match[0]] = args[i + 1]
        return out

    def type_of(v):
        if isinstance(v, StructArray) and v.shape == (1, 1):
            return v.data[0][0].get("Type")
        return None

    def fields(name, v, *types):
        if type_of(v) not in types:
            err(name, "شیء " + " یا ".join(types) + " لازم است")
        return v.data[0][0]

    def fnum(d, key, default=0.0):
        if key not in d:
            return default
        return float(np.asarray(d[key], dtype=float).ravel()[0])

    # ---------- data ----------
    def parse_data(name, v):
        d = fields(name, v, "iddata")
        y = mat(name, d["y"], "OutputData")
        u = mat(name, d["u"], "InputData") \
            if not is_empty(d.get("u", np.zeros((0, 0)))) \
            else np.zeros((len(y), 0))
        if len(u) != len(y):
            err(name, "طول ورودی و خروجی برابر است")
        return d, y, u, fnum(d, "Ts", 1.0)

    def make_data(y, u, ts, experiments=None):
        d = {"Type": "iddata", "y": y, "u": u,
             "OutputData": y, "InputData": u,
             "Ts": np.array([[float(ts)]])}
        if experiments is not None:
            d["Experiments"] = CellArray([list(experiments)])
        return struct(d)

    def experiments_of(name, v):
        d = fields(name, v, "iddata")
        if "Experiments" in d:
            items = cell_items(d["Experiments"])
            if items:
                return items
        return [v]

    # ---------- parameters ----------
    def param_struct(values, names=None, fixed=None,
                     minimum=None, maximum=None):
        vals = np.asarray(values, dtype=float).ravel()
        n = len(vals)
        if names is None:
            names = [f"p{i + 1}" for i in range(n)]
        return struct({
            "Value": vals.reshape(-1, 1),
            "Name": CellArray([[str(x) for x in names]]),
            "Fixed": (np.zeros((n, 1)) if fixed is None
                      else np.asarray(fixed, float)
                      .ravel().reshape(-1, 1)),
            "Minimum": (np.full((n, 1), -np.inf)
                        if minimum is None
                        else np.asarray(minimum, float)
                        .ravel().reshape(-1, 1)),
            "Maximum": (np.full((n, 1), np.inf)
                        if maximum is None
                        else np.asarray(maximum, float)
                        .ravel().reshape(-1, 1))})

    def parse_params(name, v, what="Parameters"):
        """Vector, cell of scalars, Nx2 name/value cell, or
        struct (scalar with Value vector, or struct array)."""
        if isinstance(v, StructArray):
            if v.shape == (1, 1) and "Value" in v.data[0][0]:
                d = v.data[0][0]
                vals = mat(name, d["Value"], what).ravel()
                names = cell_items(d["Name"]) \
                    if "Name" in d else None
                fixed = mat(name, d["Fixed"], what).ravel() \
                    if "Fixed" in d else None
                return vals, names, fixed
            vals, names, fixed = [], [], []
            for row in v.data:
                for d in row:
                    vals.append(scalar(name, d["Value"], what))
                    names.append(str(d.get("Name", "")))
                    fixed.append(fnum(d, "Fixed", 0.0))
            return np.array(vals), names, np.array(fixed)
        items = cell_items(v)
        if items is not None:
            if items and len(items) % 2 == 0 and all(
                    text_of(items[i]) is not None
                    for i in range(0, len(items), 2)):
                names = [text_of(items[i])
                         for i in range(0, len(items), 2)]
                vals = [scalar(name, items[i], what)
                        for i in range(1, len(items), 2)]
                return np.array(vals), names, None
            vals = [scalar(name, x, what) for x in items]
            return np.array(vals), None, None
        return mat(name, v, what).ravel(), None, None

    def call_fcn(it, name, fcn, args, nout):
        if text_of(fcn) is not None:
            err(name, "تابع مدل باید function handle باشد؛ "
                      "نام فایل مدل اجرا نمی‌شود")
        try:
            out = it.call_handle(fcn, list(args), nout)
        except EvalError:
            raise
        except Exception as exc:
            err(name, f"اجرای تابع مدل ناکام: {exc}")
        if nout <= 1:
            return [out]
        if isinstance(out, (list, tuple)):
            return list(out)
        return [out]

    def unpack_fcn_out(name, out):
        if len(out) == 1:
            v = out[0]
            items = cell_items(v)
            if items is not None:
                return items
            if isinstance(v, StructArray) and v.shape == (1, 1):
                d = v.data[0][0]
                return [d[k] for k in
                        ("A", "B", "C", "D", "K", "x0")
                        if k in d]
            return [v]
        return out

    # ---------- linear simulation ----------
    def discretize(A, B, ts):
        from scipy.linalg import expm
        nx, nu = A.shape[0], B.shape[1]
        if nx == 0:
            return A, B
        M = np.zeros((nx + nu, nx + nu))
        M[:nx, :nx] = A
        M[:nx, nx:] = B
        E = expm(M * ts)
        return E[:nx, :nx], E[:nx, nx:]

    def sim_ss(A, B, C, D, u, x0, ts_model, ts_data):
        if ts_model == 0:
            if ts_data <= 0:
                err("sim", "Ts دادهٔ پیوسته لازم است")
            A, B = discretize(A, B, ts_data)
        x = np.asarray(x0, dtype=float).ravel().copy()
        ys = []
        for k in range(len(u)):
            uk = u[k] if u.shape[1] else np.zeros(0)
            ys.append(C @ x + (D @ uk if u.shape[1]
                               else np.zeros(C.shape[0])))
            x = A @ x + (B @ uk if u.shape[1]
                         else np.zeros(A.shape[0]))
        return np.array(ys) if ys else np.zeros((0, C.shape[0]))

    def least_squares(resid, x0, bounds=None):
        from scipy.optimize import least_squares as ls
        x0 = np.asarray(x0, dtype=float)
        if len(x0) == 0:
            r = resid(x0)
            return x0, float(r @ r)
        lo = np.full(len(x0), -np.inf)
        hi = np.full(len(x0), np.inf)
        if bounds is not None:
            lo, hi = bounds
            x0 = np.clip(x0, lo + 1e-12, hi - 1e-12) \
                if np.all(np.isfinite(lo)) and \
                np.all(np.isfinite(hi)) else \
                np.where(np.isfinite(lo),
                         np.maximum(x0, lo + 1e-12), x0)
            x0 = np.where(np.isfinite(hi),
                          np.minimum(x0, hi - 1e-12), x0)
        res = ls(resid, x0, bounds=(lo, hi), method="trf",
                 xtol=1e-14, ftol=1e-14, gtol=1e-14,
                 max_nfev=2000)
        return res.x, float(res.fun @ res.fun)

    # ---------- idproc ----------
    PROC_RE = re.compile(r"^P([0-3])([ZDU I]*)$")

    def proc_params(structure):
        m = PROC_RE.match(structure)
        k, flags = int(m.group(1)), m.group(2).replace(" ", "")
        names = ["Kp"]
        if "U" in flags:
            names += ["Tw", "Zeta"] + \
                [f"Tp{j + 1}" for j in range(k - 2)]
        else:
            names += [f"Tp{j + 1}" for j in range(k)]
        if "Z" in flags:
            names.append("Tz")
        if "D" in flags:
            names.append("Td")
        return k, flags, names

    def check_proc(name, structure):
        if not isinstance(structure, str):
            err(name, "ساختار رشته‌ای چون 'P1D' لازم است")
        structure = structure.strip().upper()
        m = PROC_RE.match(structure)
        if not m or len(set(m.group(2).replace(" ", ""))) != \
                len(m.group(2).replace(" ", "")):
            err(name, "ساختار Pk با پرچم‌های Z و D و U و I")
        k, flags = int(m.group(1)), m.group(2)
        if "U" in flags and k < 2:
            err(name, "U دست‌کم دو قطب می‌خواهد")
        if "Z" in flags and k < 1:
            err(name, "Z دست‌کم یک قطب می‌خواهد")
        return structure.replace(" ", "")

    def b_idproc(it, a):
        name = "idproc"
        if not a:
            err(name, "sys = idproc('P1D','Kp',0.2,'Tp1',2)")
        structure = check_proc(name, text_of(a[0]))
        _k, flags, names = proc_params(structure)
        opts = nv_pairs(name, a[1:],
                        names + ["Name", "Ts", "NoiseVariance"])
        d = {"Type": "idproc", "Structure": structure,
             "Ts": np.array([[0.0]]),
             "NoiseVariance": np.array([[1.0]]),
             "Integrator": np.array(
                 [[1.0 if "I" in flags else 0.0]]),
             "Name": ""}
        for n in names:
            d[n] = np.array([[np.nan]])
        for k, v in opts.items():
            if k == "Name":
                d["Name"] = text_of(v) or err(name, "Name رشته")
            elif k == "Ts":
                if scalar(name, v, "Ts") != 0:
                    err(name, "idproc پیوسته است؛ Ts صفر")
            else:
                d[k] = np.array([[scalar(name, v, k)]])
        return struct(d)

    # ---------- idgrey / idnlgrey ----------
    def grey_matrices(it, name, d, params):
        args = [np.array([[float(p)]]) for p in params]
        extra = cell_items(d.get("ExtraArgs")) or []
        args += list(extra)
        if d.get("FunctionType") == "cd":
            args.append(np.array([[fnum(d, "Ts", 0.0)]]))
        out = None
        for nout in (6, 5, 4, 3):
            try:
                cand = call_fcn(it, name, d["OdeFcn"], args, nout)
            except EvalError:
                continue
            cand = unpack_fcn_out(name, cand)
            if len(cand) >= 3:
                out = cand
                break
        if out is None:
            err(name, "odefun باید [A,B,C] تا [A,B,C,D,K,x0] "
                      "برگرداند")
        A = mat(name, out[0], "A")
        B = mat(name, out[1], "B")
        C = mat(name, out[2], "C")
        nx, ny, nu = A.shape[0], C.shape[0], B.shape[1]
        if A.shape != (nx, nx) or B.shape[0] != nx \
                or C.shape[1] != nx:
            err(name, "ابعاد A و B و C سازگار نیست")
        D = mat(name, out[3], "D") if len(out) > 3 \
            else np.zeros((ny, nu))
        K = mat(name, out[4], "K") if len(out) > 4 \
            else np.zeros((nx, ny))
        x0 = mat(name, out[5], "x0").ravel() if len(out) > 5 \
            else np.zeros(nx)
        if D.shape != (ny, nu) or K.shape != (nx, ny) \
                or len(x0) != nx:
            err(name, "ابعاد D و K و x0 سازگار نیست")
        return A, B, C, D, K, x0

    def b_idgrey(it, a):
        name = "idgrey"
        if len(a) < 3:
            err(name, "sys = idgrey(odefun,parameters,'c')")
        vals, names, fixed = parse_params(name, a[1])
        ftype = text_of(a[2])
        if ftype not in ("c", "d", "cd"):
            err(name, "fcn_type یکی از 'c' و 'd' و 'cd' است")
        rest = list(a[3:])
        extra = []
        ts = 0.0
        if rest and cell_items(rest[0]) is not None:
            extra = cell_items(rest.pop(0))
        if rest and text_of(rest[0]) is None:
            ts = scalar(name, rest.pop(0), "Ts")
        opts = nv_pairs(name, rest, ["Name", "Ts"])
        if "Ts" in opts:
            ts = scalar(name, opts["Ts"], "Ts")
        if ftype == "c" and ts != 0:
            err(name, "مدل پیوسته Ts صفر دارد")
        if ftype == "d" and ts <= 0:
            ts = 1.0
        d = {"Type": "idgrey", "OdeFcn": a[0],
             "Parameters": param_struct(vals, names, fixed),
             "FunctionType": ftype,
             "ExtraArgs": CellArray([list(extra)]),
             "Ts": np.array([[ts]]),
             "NoiseVariance": np.array([[1.0]]),
             "Name": text_of(opts.get("Name")) or ""}
        A, B, C, D, K, x0 = grey_matrices(it, name, d, vals)
        d.update({"A": A, "B": B, "C": C, "D": D, "K": K,
                  "Order": np.array([[C.shape[0], B.shape[1],
                                       A.shape[0]]], float),
                  "InitialStates": param_struct(
                      x0, [f"x{i + 1}" for i in range(len(x0))],
                      fixed=np.ones(len(x0)))})
        return struct(d)

    def b_idnlgrey(it, a):
        name = "idnlgrey"
        if len(a) < 3:
            err(name, "sys = idnlgrey(FileName,Order,Parameters)")
        order = mat(name, a[1], "Order").ravel()
        if len(order) != 3 or np.any(order < 0) \
                or np.any(order != np.round(order)) \
                or order[0] < 1:
            err(name, "Order بردار [ny nu nx] است")
        ny, nu, nx = (int(x) for x in order)
        vals, names, fixed = parse_params(name, a[2])
        rest = list(a[3:])
        x0 = np.zeros(nx)
        xfixed = np.ones(nx)
        if rest and text_of(rest[0]) is None:
            if not is_empty(rest[0]):
                x0, _n, xf = parse_params(
                    name, rest[0], "InitialStates")
                if len(x0) != nx:
                    err(name, "InitialStates باید nx درایه داشته باشد")
                if xf is not None:
                    xfixed = xf
            rest.pop(0)
        ts = 0.0
        if rest and text_of(rest[0]) is None:
            ts = scalar(name, rest.pop(0), "Ts")
        opts = nv_pairs(name, rest, ["Name", "Ts"])
        if "Ts" in opts:
            ts = scalar(name, opts["Ts"], "Ts")
        if ts < 0:
            err(name, "Ts نامنفی است")
        fname = text_of(a[0])
        d = {"Type": "idnlgrey",
             "FileName": fname if fname is not None else "",
             "OdeFcn": a[0],
             "Order": np.array([[ny, nu, nx]], float),
             "Parameters": param_struct(vals, names, fixed),
             "InitialStates": param_struct(
                 x0, [f"x{i + 1}" for i in range(nx)],
                 fixed=xfixed),
             "Ts": np.array([[ts]]),
             "NoiseVariance": np.array([[1.0]]),
             "Name": text_of(opts.get("Name")) or ""}
        return struct(d)

    def nl_grey_step(it, name, d, t, x, u, params, ts_data):
        args = [np.array([[t]]), x.reshape(-1, 1),
                u.reshape(-1, 1)] + \
            [np.array([[float(p)]]) for p in params]
        out = None
        for nout in (2, 1):
            try:
                cand = call_fcn(it, name, d["OdeFcn"], args, nout)
            except EvalError:
                continue
            cand = unpack_fcn_out(name, cand)
            if len(cand) >= 2:
                out = cand
                break
        if out is None:
            err(name, "تابع مدل باید [dx,y] برگرداند")
        dx = mat(name, out[0], "dx").ravel()
        y = mat(name, out[1], "y").ravel()
        return dx, y

    def sim_nlgrey(it, name, d, params, x0, u, ts_data):
        ts_model = fnum(d, "Ts", 0.0)
        x = np.asarray(x0, float).ravel().copy()
        ys = []
        for k in range(len(u)):
            uk = u[k] if u.shape[1] else np.zeros(0)
            if ts_model > 0:
                dx, y = nl_grey_step(it, name, d, k * ts_data,
                                     x, uk, params, ts_data)
                ys.append(y)
                x = dx
            else:
                if ts_data <= 0:
                    err(name, "Ts داده لازم است")
                _dx, y = nl_grey_step(it, name, d, k * ts_data,
                                      x, uk, params, ts_data)
                ys.append(y)
                sub = 10
                h = ts_data / sub
                for s in range(sub):
                    tt = (k + s / sub) * ts_data

                    def f(xx, ttt=tt):
                        return nl_grey_step(
                            it, name, d, ttt, xx, uk, params,
                            ts_data)[0]
                    k1 = f(x)
                    k2 = f(x + h / 2 * k1, tt + h / 2)
                    k3 = f(x + h / 2 * k2, tt + h / 2)
                    k4 = f(x + h * k3, tt + h)
                    x = x + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        return np.array(ys)

    # ---------- idnlhw ----------
    NL_ALIASES = {
        "": "idUnitGain", "unitgain": "idUnitGain",
        "idunitgain": "idUnitGain",
        "saturation": "idSaturation",
        "idsaturation": "idSaturation",
        "deadzone": "idDeadZone", "iddeadzone": "idDeadZone",
        "piecewiselinear": "idPiecewiseLinear",
        "idpiecewiselinear": "idPiecewiseLinear",
        "pwlinear": "idPiecewiseLinear",
    }

    def nl_spec(name, v):
        if v is None or is_empty(v):
            return struct({"Type": "idUnitGain"})
        t = text_of(v)
        if t is not None:
            key = t.strip().lower()
            if key not in NL_ALIASES:
                err(name, f"غیرخطی‌ساز ناشناخته {t}")
            kind = NL_ALIASES[key]
            if kind == "idSaturation":
                return struct({"Type": kind,
                               "LinearInterval":
                               np.array([[-1.0, 1.0]])})
            if kind == "idDeadZone":
                return struct({"Type": kind,
                               "ZeroInterval":
                               np.array([[-1.0, 1.0]])})
            if kind == "idPiecewiseLinear":
                return struct({"Type": kind,
                               "BreakPoints":
                               np.array([[-1.0, 0.0, 1.0]]),
                               "Values":
                               np.array([[-1.0, 0.0, 1.0]])})
            return struct({"Type": kind})
        if isinstance(v, StructArray) and v.shape == (1, 1):
            d = dict(v.data[0][0])
            kind = NL_ALIASES.get(
                str(d.get("Type", "")).strip().lower())
            if kind is None:
                err(name, "ساختار غیرخطی‌ساز Type معتبر می‌خواهد")
            d["Type"] = kind
            return struct(d)
        err(name, "غیرخطی‌ساز رشته یا ساختار یا [] است")

    def nl_apply(spec, x, params=None):
        d = spec.data[0][0]
        kind = d["Type"]
        x = np.asarray(x, float)
        if kind == "idUnitGain":
            return x
        if kind == "idSaturation":
            lo, hi = (params if params is not None else
                      np.asarray(d["LinearInterval"],
                                 float).ravel())
            return np.clip(x, min(lo, hi), max(lo, hi))
        if kind == "idDeadZone":
            lo, hi = (params if params is not None else
                      np.asarray(d["ZeroInterval"],
                                 float).ravel())
            lo, hi = min(lo, hi), max(lo, hi)
            return np.where(x < lo, x - lo,
                            np.where(x > hi, x - hi, 0.0))
        if kind == "idPiecewiseLinear":
            bp = np.asarray(d["BreakPoints"], float).ravel()
            vals = (params if params is not None else
                    np.asarray(d["Values"], float).ravel())
            return np.interp(x, bp, vals)
        err("nlhw", f"غیرخطی‌ساز {kind} اجرا نمی‌شود")

    def nl_param_count(spec):
        kind = spec.data[0][0]["Type"]
        if kind in ("idSaturation", "idDeadZone"):
            return 2
        if kind == "idPiecewiseLinear":
            return len(np.asarray(
                spec.data[0][0]["Values"], float).ravel())
        return 0

    def b_idnlhw(it, a):
        name = "idnlhw"
        if not a:
            err(name, "sys = idnlhw([nb nf nk],InputNL,OutputNL)")
        orders = mat(name, a[0], "Orders").ravel()
        if len(orders) != 3 or np.any(orders < 0) \
                or np.any(orders != np.round(orders)) \
                or orders[0] < 1:
            err(name, "Orders بردار [nb nf nk] با nb>=1 است")
        nb, nf, nk = (int(x) for x in orders)
        rest = list(a[1:])
        in_nl = out_nl = None
        if rest and text_of(rest[0]) is None or \
                (rest and (text_of(rest[0]) or '').lower() in NL_ALIASES) or \
                (rest and isinstance(rest[0], StructArray)):
            if rest and not (text_of(rest[0]) in
                             ("B", "F", "Ts", "Name")):
                in_nl = rest.pop(0)
        if rest and not (text_of(rest[0]) in
                         ("B", "F", "Ts", "Name")):
            out_nl = rest.pop(0)
        opts = nv_pairs(name, rest, ["B", "F", "Ts", "Name"])
        def bf(key, default):
            if key not in opts:
                return default
            v = opts[key]
            items = cell_items(v)
            if items:
                v = items[0]
            return mat(name, v, key).ravel()
        B = bf("B", np.zeros(nb))
        F = bf("F", np.r_[1.0, np.zeros(nf)])
        if len(B) != nb or len(F) != nf + 1 or F[0] == 0:
            err(name, "طول B برابر nb و F برابر nf+1 با F(1)~=0")
        ts = scalar(name, opts["Ts"], "Ts") if "Ts" in opts \
            else 1.0
        if ts <= 0:
            err(name, "idnlhw گسسته است؛ Ts مثبت")
        return struct({
            "Type": "idnlhw",
            "Orders": np.array([[nb, nf, nk]], float),
            "B": CellArray([[B.reshape(1, -1)]]),
            "F": CellArray([[F.reshape(1, -1)]]),
            "InputNonlinearity": nl_spec(name, in_nl),
            "OutputNonlinearity": nl_spec(name, out_nl),
            "Ts": np.array([[ts]]),
            "NoiseVariance": np.array([[1.0]]),
            "Name": text_of(opts.get("Name")) or ""})

    def hw_sim(d, theta, u):
        nb, nf, nk = (int(x) for x in
                      np.asarray(d["Orders"], float).ravel())
        B = theta[:nb]
        F = np.r_[1.0, theta[nb:nb + nf]]
        rest = theta[nb + nf:]
        nin = nl_param_count(d["InputNonlinearity"])
        in_p = rest[:nin] if nin else None
        out_p = rest[nin:] if len(rest) > nin else None
        w = nl_apply(d["InputNonlinearity"],
                     u.ravel(), in_p)
        x = np.zeros(len(w))
        for k in range(len(w)):
            acc = 0.0
            for j in range(nb):
                src = k - nk - j
                if src >= 0:
                    acc += B[j] * w[src]
            for j in range(1, nf + 1):
                if k - j >= 0:
                    acc -= F[j] * x[k - j]
            x[k] = acc
        return nl_apply(d["OutputNonlinearity"], x, out_p)

    # ---------- estimators ----------
    def opt_struct_of(name, args):
        """Trailing options struct or name-value pairs."""
        opts = {}
        args = list(args)
        if args and type_of(args[-1]) is not None and \
                str(type_of(args[-1])).endswith("Options"):
            d = args.pop().data[0][0]
            opts = {k: v for k, v in d.items() if k != "Type"}
        if args:
            opts.update(nv_pairs(
                name, args,
                ["Focus", "Display", "InitialState",
                 "SearchMethod"]))
        return opts

    def b_greyest(it, a):
        name = "greyest"
        if len(a) < 2:
            err(name, "sys = greyest(data,init_sys)")
        _dd, y, u, ts_data = parse_data(name, a[0])
        d = dict(fields(name, a[1], "idgrey"))
        opt_struct_of(name, a[2:])
        vals, names, fixed = parse_params(
            name, d["Parameters"])
        pd = d["Parameters"].data[0][0]
        lo_all = np.asarray(pd["Minimum"], float).ravel()
        hi_all = np.asarray(pd["Maximum"], float).ravel()
        free = np.where((fixed is None) | (np.asarray(
            fixed if fixed is not None else 0) == 0))[0] \
            if fixed is not None else np.arange(len(vals))
        x0 = np.asarray(
            d["InitialStates"].data[0][0]["Value"],
            float).ravel()

        def resid(theta):
            p = vals.copy()
            p[free] = theta
            try:
                A, B, C, D, _K, xx0 = grey_matrices(
                    it, name, d, p)
                yh = sim_ss(A, B, C, D, u, x0, fnum(d, "Ts"),
                            ts_data)
            except Exception:
                return np.full(y.size, 1e6)
            return (y - yh).ravel()

        theta, cost = least_squares(
            resid, vals[free],
            (lo_all[free], hi_all[free]))
        vals = vals.copy()
        vals[free] = theta
        A, B, C, D, K, _xx = grey_matrices(it, name, d, vals)
        d.update({"Parameters": param_struct(
            vals, names, fixed, lo_all, hi_all),
            "A": A, "B": B, "C": C, "D": D, "K": K,
            "NoiseVariance": np.array(
                [[cost / max(y.size, 1)]])})
        return struct(d)

    def b_nlgreyest(it, a):
        name = "nlgreyest"
        if len(a) < 2:
            err(name, "sys = nlgreyest(data,init_sys)")
        _dd, y, u, ts_data = parse_data(name, a[0])
        d = dict(fields(name, a[1], "idnlgrey"))
        opt_struct_of(name, a[2:])
        if text_of(d["OdeFcn"]) is not None:
            err(name, "نام فایل مدل اجرا نمی‌شود؛ handle بده")
        vals, names, fixed = parse_params(name, d["Parameters"])
        pd = d["Parameters"].data[0][0]
        lo_all = np.asarray(pd["Minimum"], float).ravel()
        hi_all = np.asarray(pd["Maximum"], float).ravel()
        fixed = np.zeros(len(vals)) if fixed is None else fixed
        x0, _xn, xfixed = parse_params(
            name, d["InitialStates"], "InitialStates")
        xfixed = np.ones(len(x0)) if xfixed is None else xfixed
        free_p = np.where(fixed == 0)[0]
        free_x = np.where(xfixed == 0)[0]
        theta0 = np.r_[vals[free_p], x0[free_x]]
        lo = np.r_[lo_all[free_p], np.full(len(free_x), -np.inf)]
        hi = np.r_[hi_all[free_p], np.full(len(free_x), np.inf)]

        def resid(theta):
            p = vals.copy()
            p[free_p] = theta[:len(free_p)]
            xx = x0.copy()
            xx[free_x] = theta[len(free_p):]
            try:
                yh = sim_nlgrey(it, name, d, p, xx, u, ts_data)
            except Exception:
                return np.full(y.size, 1e6)
            if yh.shape != y.shape:
                return np.full(y.size, 1e6)
            return (y - yh).ravel()

        theta, cost = least_squares(resid, theta0, (lo, hi))
        vals = vals.copy()
        vals[free_p] = theta[:len(free_p)]
        x0 = x0.copy()
        x0[free_x] = theta[len(free_p):]
        d.update({"Parameters": param_struct(
            vals, names, fixed, lo_all, hi_all),
            "InitialStates": param_struct(
                x0, [f"x{i + 1}" for i in range(len(x0))],
                fixed=xfixed),
            "NoiseVariance": np.array(
                [[cost / max(y.size, 1)]])})
        return struct(d)

    def b_nlhw(it, a):
        name = "nlhw"
        if len(a) < 2:
            err(name, "sys = nlhw(data,Orders,InputNL,OutputNL)")
        _dd, y, u, ts_data = parse_data(name, a[0])
        if y.shape[1] != 1 or u.shape[1] != 1:
            err(name, "nlhw این‌جا SISO است")
        rest = list(a[2:])
        if type_of(a[1]) == "idnlhw":
            sys0 = a[1]
        elif type_of(a[1]) in ("idpoly", "idtf"):
            md = a[1].data[0][0]
            if type_of(a[1]) == "idpoly":
                B = np.asarray(md["B"], float).ravel()
                F = np.asarray(md["F"], float).ravel()
                nk = 0
                while len(B) > 1 and B[0] == 0:
                    B = B[1:]
                    nk += 1
            else:
                B = np.asarray(md["Numerator"], float).ravel()
                F = np.asarray(md["Denominator"], float).ravel()
                nk = int(fnum(md, "InputDelay", 0))
            in_nl = rest.pop(0) if rest and \
                type_of(rest[0]) is None else None
            out_nl = rest.pop(0) if rest and \
                type_of(rest[0]) is None else None
            sys0 = b_idnlhw(it, [np.array(
                [[len(B), len(F) - 1, nk]], float),
                in_nl, out_nl, "B", B.reshape(1, -1),
                "F", F.reshape(1, -1), "Ts", ts_data])
        else:
            in_nl = rest.pop(0) if rest and \
                type_of(rest[0]) is None else None
            out_nl = rest.pop(0) if rest and \
                type_of(rest[0]) is None else None
            sys0 = b_idnlhw(it, [a[1], in_nl, out_nl,
                                 "Ts", ts_data])
        opt_struct_of(name, rest)
        d = dict(sys0.data[0][0])
        nb, nf, nk = (int(x) for x in
                      np.asarray(d["Orders"], float).ravel())
        B0 = np.asarray(cell_items(d["B"])[0], float).ravel()
        F0 = np.asarray(cell_items(d["F"])[0], float).ravel()
        if not np.any(B0):
            # OE-style initialization by linear least squares
            w = nl_apply(d["InputNonlinearity"], u.ravel())
            rows, rhs = [], []
            for k in range(len(y)):
                row = [w[k - nk - j] if k - nk - j >= 0 else 0.0
                       for j in range(nb)] + \
                    [-y[k - j, 0] if k - j >= 0 else 0.0
                     for j in range(1, nf + 1)]
                rows.append(row)
                rhs.append(y[k, 0])
            sol, *_ = np.linalg.lstsq(np.array(rows),
                                      np.array(rhs),
                                      rcond=None)
            B0, F0 = sol[:nb], np.r_[1.0, sol[nb:]]
        theta0 = list(B0) + list(F0[1:])
        for spec in (d["InputNonlinearity"],
                     d["OutputNonlinearity"]):
            sd = spec.data[0][0]
            if sd["Type"] in ("idSaturation", "idDeadZone"):
                key = "LinearInterval" if sd["Type"] == \
                    "idSaturation" else "ZeroInterval"
                theta0 += list(np.asarray(
                    sd[key], float).ravel())
            elif sd["Type"] == "idPiecewiseLinear":
                theta0 += list(np.asarray(
                    sd["Values"], float).ravel())
        theta0 = np.array(theta0, float)

        def resid(theta):
            try:
                yh = hw_sim(d, theta, u)
            except Exception:
                return np.full(len(y), 1e6)
            if not np.all(np.isfinite(yh)):
                return np.full(len(y), 1e6)
            return y.ravel() - yh

        best = None
        for scale in (1.0, 0.5, 2.0):
            th, cost = least_squares(resid, theta0 * scale)
            if best is None or cost < best[1]:
                best = (th, cost)
        theta, cost = best
        d["B"] = CellArray([[theta[:nb].reshape(1, -1)]])
        d["F"] = CellArray(
            [[np.r_[1.0, theta[nb:nb + nf]].reshape(1, -1)]])
        pos = nb + nf
        for field in ("InputNonlinearity",
                      "OutputNonlinearity"):
            sd = dict(d[field].data[0][0])
            cnt = nl_param_count(d[field])
            if cnt:
                vals = theta[pos:pos + cnt]
                pos += cnt
                if sd["Type"] == "idSaturation":
                    sd["LinearInterval"] = np.sort(
                        vals).reshape(1, -1)
                elif sd["Type"] == "idDeadZone":
                    sd["ZeroInterval"] = np.sort(
                        vals).reshape(1, -1)
                else:
                    sd["Values"] = vals.reshape(1, -1)
                d[field] = struct(sd)
        d["NoiseVariance"] = np.array([[cost / len(y)]])
        return struct(d)

    # ---------- init / getpar / setpar ----------
    def model_param_vector(name, d):
        t = d.get("Type")
        if t in ("idgrey", "idnlgrey"):
            vals, names, _f = parse_params(name, d["Parameters"])
            return vals, names
        if t == "idproc":
            _k, _fl, names = proc_params(d["Structure"])
            return np.array([fnum(d, n, np.nan) for n in names]), \
                names
        if t == "idnlhw":
            B = np.asarray(cell_items(d["B"])[0], float).ravel()
            F = np.asarray(cell_items(d["F"])[0], float).ravel()
            return np.r_[B, F[1:]], \
                [f"B{i + 1}" for i in range(len(B))] + \
                [f"F{i + 1}" for i in range(1, len(F))]
        if t == "idss":
            return np.r_[np.asarray(d["A"], float).ravel(order="F"),
                         np.asarray(d["B"], float).ravel(order="F"),
                         np.asarray(d["C"], float).ravel(order="F"),
                         np.asarray(d["D"], float).ravel(order="F")], \
                None
        if t == "idpoly":
            return np.r_[[np.asarray(d[k], float).ravel()
                          for k in ("A", "B", "C", "D", "F")]], None
        if t == "idtf":
            return np.r_[np.asarray(d["Numerator"], float).ravel(),
                         np.asarray(d["Denominator"],
                                    float).ravel()], None
        err(name, "مدل شناسایی سیستم لازم است")

    def set_model_params(name, d, vals):
        d = dict(d)
        t = d.get("Type")
        if t in ("idgrey", "idnlgrey"):
            _v, names, fixed = parse_params(name, d["Parameters"])
            pd = d["Parameters"].data[0][0]
            d["Parameters"] = param_struct(
                vals, names, fixed,
                np.asarray(pd["Minimum"], float).ravel(),
                np.asarray(pd["Maximum"], float).ravel())
        elif t == "idproc":
            _k, _fl, names = proc_params(d["Structure"])
            for n, v in zip(names, vals):
                d[n] = np.array([[float(v)]])
        elif t == "idnlhw":
            nb, nf, _nk = (int(x) for x in
                           np.asarray(d["Orders"], float).ravel())
            d["B"] = CellArray([[vals[:nb].reshape(1, -1)]])
            d["F"] = CellArray(
                [[np.r_[1.0, vals[nb:nb + nf]].reshape(1, -1)]])
        elif t == "idss":
            pos = 0
            for k in ("A", "B", "C", "D"):
                shape = np.asarray(d[k], float).shape
                cnt = int(np.prod(shape))
                d[k] = vals[pos:pos + cnt].reshape(
                    shape, order="F")
                pos += cnt
        elif t == "idpoly":
            pos = 0
            for k in ("A", "B", "C", "D", "F"):
                shape = np.asarray(d[k], float).shape
                cnt = int(np.prod(shape))
                d[k] = vals[pos:pos + cnt].reshape(shape)
                pos += cnt
        elif t == "idtf":
            n1 = np.asarray(d["Numerator"], float).size
            d["Numerator"] = vals[:n1].reshape(1, -1)
            d["Denominator"] = vals[n1:].reshape(1, -1)
        else:
            err(name, "مدل شناسایی سیستم لازم است")
        return d

    def b_init(it, a):
        name = "init"
        if not a:
            err(name, "m = init(m0) یا init(m0,R,pars,sp)")
        d = fields(name, a[0], "idgrey", "idnlgrey", "idproc",
                   "idnlhw", "idss", "idpoly", "idtf")
        vals, _names = model_param_vector(name, d)
        if len(a) == 1:
            # documented randomization; deterministic default
            # seed here so runs are reproducible (D-catalogue)
            rng = np.random.default_rng(610610)
            base = np.where(np.isfinite(vals), vals, 1.0)
            new = base + rng.normal(size=len(vals)) * \
                np.maximum(np.abs(base), 1.0) * 0.1
        elif len(a) >= 2:
            R = mat(name, a[1], "R").ravel()
            pars = mat(name, a[2], "pars").ravel() \
                if len(a) > 2 else vals
            if len(R) == 1:
                R = np.full(len(vals), R[0])
            if len(R) != len(vals) or len(pars) != len(vals):
                err(name, "R و pars هم‌طول پارامترها هستند")
            if np.all(R == 0):
                new = pars.copy()
            else:
                if np.any(R < 0):
                    err(name, "R واریانس نامنفی است")
                rng = np.random.default_rng(610610)
                new = pars + rng.normal(size=len(vals)) * \
                    np.sqrt(R)
        return struct(set_model_params(name, d, new))

    def b_getpar(it, a):
        name = "getpar"
        if not a:
            err(name, "p = getpar(sys) یا getpar(sys,'Value')")
        d = fields(name, a[0], "idgrey", "idnlgrey", "idproc",
                   "idnlhw", "idss", "idpoly", "idtf")
        vals, names = model_param_vector(name, d)
        if len(a) > 1:
            prop = text_of(a[1])
            if prop is None:
                err(name, "نام ویژگی رشته است")
            if prop.lower() == "value":
                return vals.reshape(-1, 1)
            if prop.lower() == "name":
                if names is None:
                    names = [f"p{i + 1}"
                             for i in range(len(vals))]
                return CellArray([[list(names)]])
            err(name, f"ویژگی {prop} نیست")
        return param_struct(vals, names)

    def b_setpar(it, a):
        name = "setpar"
        if len(a) < 2:
            err(name, "sys = setpar(sys,'Value',vals)")
        d = fields(name, a[0], "idgrey", "idnlgrey", "idproc",
                   "idnlhw", "idss", "idpoly", "idtf")
        vals, _names = model_param_vector(name, d)
        if text_of(a[1]) is not None:
            opts = nv_pairs(name, a[1:],
                            ["Value", "Fixed", "Minimum",
                             "Maximum"])
            if "Value" in opts:
                new = mat(name, opts["Value"],
                          "Value").ravel()
                if len(new) != len(vals):
                    err(name, "Value هم‌طول پارامترهاست")
                d = set_model_params(name, d, new)
            if d.get("Type") in ("idgrey", "idnlgrey") and \
                    any(k in opts for k in
                        ("Fixed", "Minimum", "Maximum")):
                cur, names, fixed = parse_params(
                    name, d["Parameters"])
                pd = d["Parameters"].data[0][0]
                lo = np.asarray(pd["Minimum"], float).ravel()
                hi = np.asarray(pd["Maximum"], float).ravel()
                for k in ("Fixed", "Minimum", "Maximum"):
                    if k in opts:
                        v = opts[k]
                        items = cell_items(v)
                        arr = np.array(
                            [scalar(name, x, k) for x in items]) \
                            if items is not None else \
                            mat(name, v, k).ravel()
                        if len(arr) != len(cur):
                            err(name, f"{k} هم‌طول پارامترهاست")
                        if k == "Fixed":
                            fixed = arr
                        elif k == "Minimum":
                            lo = arr
                        else:
                            hi = arr
                d = dict(d)
                d["Parameters"] = param_struct(
                    cur, names, fixed, lo, hi)
            return struct(d)
        new = mat(name, a[1], "Value").ravel()
        if len(new) != len(vals):
            err(name, "مقدارها هم‌طول پارامترهاست")
        return struct(set_model_params(name, d, new))

    # ---------- findstates / data2state ----------
    def model_ss(name, d):
        t = d.get("Type")
        if t == "idss":
            return (np.asarray(d["A"], float),
                    np.asarray(d["B"], float),
                    np.asarray(d["C"], float),
                    np.asarray(d["D"], float),
                    fnum(d, "Ts", 1.0))
        if t == "idgrey":
            return (np.asarray(d["A"], float),
                    np.asarray(d["B"], float),
                    np.asarray(d["C"], float),
                    np.asarray(d["D"], float),
                    fnum(d, "Ts", 0.0))
        if t == "idpoly":
            A = np.asarray(d["A"], float).ravel()
            B = np.asarray(d["B"], float).ravel()
            F = np.asarray(d["F"], float).ravel()
            den = np.convolve(A, F)
            return poly_ss(B, den, fnum(d, "Ts", 1.0))
        if t == "idtf":
            return poly_ss(
                np.asarray(d["Numerator"], float).ravel(),
                np.asarray(d["Denominator"], float).ravel(),
                fnum(d, "Ts", 0.0))
        err(name, "مدل فضای حالت یا چندجمله‌ای لازم است")

    def poly_ss(num_, den, ts):
        num_ = num_ / den[0]
        den = den / den[0]
        n = len(den) - 1
        if n == 0:
            return (np.zeros((0, 0)), np.zeros((0, 1)),
                    np.zeros((1, 0)),
                    np.array([[num_[0] / den[0]]]), ts)
        b = np.zeros(n + 1)
        b[:min(len(num_), n + 1)] = num_[:n + 1]
        A = np.zeros((n, n))
        A[0] = -den[1:]
        if n > 1:
            A[1:, :-1] = np.eye(n - 1)
        B = np.zeros((n, 1))
        B[0, 0] = 1.0
        C = (b[1:] - b[0] * den[1:]).reshape(1, -1)
        D = np.array([[b[0]]])
        return A, B, C, D, ts

    def b_findstates(it, a):
        name = "findstates"
        if len(a) < 2:
            err(name, "x0 = findstates(sys,data,Horizon)")
        d = fields(name, a[0], "idss", "idgrey", "idnlgrey",
                   "idnlhw", "idpoly", "idtf")
        _dd, y, u, ts_data = parse_data(name, a[1])
        horizon = np.inf
        rest = list(a[2:])
        if rest and text_of(rest[0]) is None and \
                type_of(rest[0]) is None:
            horizon = float(mat(name, rest.pop(0), "Horizon",
                                finite=False).ravel()[0])
            if horizon <= 0:
                err(name, "Horizon مثبت یا Inf است")
        opt_struct_of(name, rest)
        if d["Type"] == "idnlgrey":
            vals, _n, _f = parse_params(name, d["Parameters"])
            x0g, _xn, xfixed = parse_params(
                name, d["InitialStates"], "InitialStates")
            free = np.where(np.asarray(xfixed) == 0)[0] \
                if xfixed is not None else np.arange(len(x0g))

            def resid(theta):
                xx = x0g.copy()
                xx[free] = theta
                try:
                    yh = sim_nlgrey(it, name, d, vals, xx, u,
                                    ts_data)
                except Exception:
                    return np.full(y.size, 1e6)
                return (y - yh).ravel()

            theta, cost = least_squares(resid, x0g[free])
            x0 = x0g.copy()
            x0[free] = theta
        elif d["Type"] == "idnlhw":
            err(name, "findstates برای idnlhw این‌جا نیست")
        else:
            A, B, C, D, ts_model = model_ss(name, d)
            if ts_model == 0:
                A, B = discretize(A, B, ts_data)
            nx = A.shape[0]
            # linear least squares in x0 (simulation horizon)
            base = sim_ss(A, B, C, D, u, np.zeros(nx), 1.0,
                          ts_data)
            cols = []
            for j in range(nx):
                e = np.zeros(nx)
                e[j] = 1.0
                cols.append((sim_ss(A, B, C, D, u, e, 1.0,
                                    ts_data) - base).ravel())
            M = np.array(cols).T if nx else np.zeros((y.size, 0))
            rhs = (y - base).ravel()
            x0, *_ = np.linalg.lstsq(M, rhs, rcond=None) \
                if nx else (np.zeros(0),)
            cost = float(np.sum((rhs - M @ x0) ** 2)) if nx \
                else float(rhs @ rhs)
        report = struct({
            "Horizon": np.array([[horizon]]),
            "Cost": np.array([[cost]]),
            "FitPercent": np.array([[
                100.0 * (1.0 - math.sqrt(cost) /
                         max(np.linalg.norm(
                             y - np.mean(y, axis=0)), 1e-300))]])})
        return multi_out(it, [np.asarray(x0).reshape(-1, 1),
                              report])

    def b_data2state(it, a):
        name = "data2state"
        if len(a) < 2:
            err(name, "x0 = data2state(sys,data)")
        d = fields(name, a[0], "idss", "idgrey", "idpoly",
                   "idtf")
        _dd, y, u, ts_data = parse_data(name, a[1])
        A, B, C, D, ts_model = model_ss(name, d)
        if ts_model == 0:
            A, B = discretize(A, B, ts_data)
        nx = A.shape[0]
        base = sim_ss(A, B, C, D, u, np.zeros(nx), 1.0, ts_data)
        cols = []
        for j in range(nx):
            e = np.zeros(nx)
            e[j] = 1.0
            cols.append((sim_ss(A, B, C, D, u, e, 1.0, ts_data)
                         - base).ravel())
        M = np.array(cols).T if nx else np.zeros((y.size, 0))
        x_start, *_ = np.linalg.lstsq(
            M, (y - base).ravel(), rcond=None) if nx \
            else (np.zeros(0),)
        x = x_start
        for k in range(len(u)):
            uk = u[k] if u.shape[1] else np.zeros(0)
            x = A @ x + (B @ uk if u.shape[1]
                         else np.zeros(nx))
        return np.asarray(x).reshape(-1, 1)

    # ---------- merge / getexp / idresamp ----------
    def b_merge(it, a):
        name = "merge"
        if len(a) < 2:
            err(name, "data = merge(data1,data2,...)")
        exps = []
        for v in a:
            exps.extend(experiments_of(name, v))
        d0, y0, u0, ts0 = parse_data(name, exps[0])
        for v in exps[1:]:
            _d, y, u, ts = parse_data(name, v)
            if y.shape[1] != y0.shape[1] \
                    or u.shape[1] != u0.shape[1] \
                    or ts != ts0:
                err(name, "ابعاد و Ts آزمایش‌ها برابر است")
        return make_data(y0, u0, ts0, experiments=exps)

    def b_getexp(it, a):
        name = "getexp"
        if len(a) != 2:
            err(name, "data2 = getexp(data,2)")
        exps = experiments_of(name, a[0])
        idx = mat(name, a[1], "index").ravel()
        if np.any(idx != np.round(idx)) or np.any(idx < 1) \
                or np.any(idx > len(exps)):
            err(name, "شاخص آزمایش بیرون از بازه است")
        chosen = [exps[int(i) - 1] for i in idx]
        if len(chosen) == 1:
            return chosen[0]
        _d, y, u, ts = parse_data(name, chosen[0])
        return make_data(y, u, ts, experiments=chosen)

    def b_idresamp(it, a):
        name = "idresamp"
        if len(a) < 2:
            err(name, "datar = idresamp(data,[P Q])")
        _d, y, u, ts = parse_data(name, a[0])
        if ts <= 0:
            err(name, "دادهٔ زمان‌دامنه با Ts مثبت لازم است")
        rest = list(a[1:])
        opt = {}
        if rest and str(type_of(rest[-1])).endswith("Options"):
            opt = rest.pop().data[0][0]
        if len(rest) != 1:
            err(name, "نسبت نمونه‌برداری لازم است")
        r = mat(name, rest[0], "ratio").ravel()
        if len(r) == 2:
            P, Q = r
            if P != int(P) or Q != int(Q) or P < 1 or Q < 1:
                err(name, "[P Q] صحیح مثبت است")
            P, Q = int(P), int(Q)
            factor = Q / P
        elif len(r) == 1:
            if r[0] <= 0:
                err(name, "R مثبت است")
            from fractions import Fraction
            frac = Fraction(r[0]).limit_denominator(1000)
            # R = new Ts / old Ts = Q/P
            Q, P = frac.numerator, frac.denominator
            factor = float(r[0])
        else:
            err(name, "نسبت اسکالر یا [P Q] است")
        from scipy.signal import resample_poly
        # rate multiplier P/Q; zero-phase polyphase filtering
        def rs(x):
            if x.shape[1] == 0:
                n = int(round(len(x) * P / Q))
                return np.zeros((n, 0))
            return resample_poly(x, P, Q, axis=0)
        yr, ur = rs(y), rs(u)
        n = min(len(yr), len(ur)) if u.shape[1] else len(yr)
        out = make_data(yr[:n], ur[:n] if u.shape[1]
                        else np.zeros((n, 0)), ts * Q / P)
        return multi_out(it, [out, np.array([[factor]])])

    # ---------- options ----------
    OPTION_SPECS = {
        "arxOptions": {
            "InitialCondition": "auto",
            "InputOffset": np.zeros((0, 0)),
            "OutputOffset": np.zeros((0, 0)),
            "Regularization": None},
        "n4sidOptions": {
            "InitialState": "auto", "Focus": "prediction",
            "Display": "off", "N4Weight": "auto",
            "N4Horizon": np.array([[0.0]]),
            "InputOffset": np.zeros((0, 0)),
            "OutputOffset": np.zeros((0, 0))},
        "ssestOptions": {
            "InitialState": "auto", "Focus": "prediction",
            "Display": "off", "SearchMethod": "auto",
            "DisturbanceModel": "estimate",
            "InputOffset": np.zeros((0, 0)),
            "OutputOffset": np.zeros((0, 0))},
        "tfestOptions": {
            "InitialCondition": "auto", "Focus": "prediction",
            "Display": "off", "SearchMethod": "auto",
            "InitializeMethod": "all",
            "DisturbanceModel": "estimate",
            "InputOffset": np.zeros((0, 0)),
            "OutputOffset": np.zeros((0, 0))},
        "procestOptions": {
            "InitialCondition": "auto", "Focus": "prediction",
            "Display": "off", "SearchMethod": "auto",
            "DisturbanceModel": "estimate",
            "InputOffset": np.zeros((0, 0)),
            "OutputOffset": np.zeros((0, 0))},
        "greyestOptions": {
            "InitialState": "auto", "Focus": "prediction",
            "Display": "off", "SearchMethod": "auto",
            "DisturbanceModel": "estimate"},
        "nlgreyestOptions": {
            "Display": "off", "SearchMethod": "auto"},
        "nlhwOptions": {
            "Focus": "prediction", "Display": "off",
            "SearchMethod": "auto",
            "InitialCondition": "auto"},
        "idresampOptions": {
            "FilterOrder": np.array([[0.0]]),
            "InputInterSample": "zoh"},
    }
    SEARCH_OPTIONS = struct({
        "MaxIterations": np.array([[20.0]]),
        "Tolerance": np.array([[1e-5]]),
        "AutoInitThreshold": np.array([[1.05]])})

    def options_fn(opt_name):
        def fn(it, a):
            spec = copy.deepcopy(OPTION_SPECS[opt_name])
            if "Regularization" in spec:
                spec["Regularization"] = struct({
                    "Lambda": np.array([[0.0]]),
                    "R": np.zeros((0, 0))})
            if "SearchMethod" in spec:
                spec["SearchOptions"] = copy.deepcopy(
                    SEARCH_OPTIONS)
            allowed = list(spec.keys())
            opts = nv_pairs(opt_name, a, allowed)
            for k, v in opts.items():
                cur = spec[k]
                if isinstance(cur, str):
                    t = text_of(v)
                    if t is None:
                        err(opt_name, f"{k} رشته است")
                    spec[k] = t
                elif isinstance(cur, StructArray):
                    if not isinstance(v, StructArray):
                        err(opt_name, f"{k} ساختار است")
                    spec[k] = v
                else:
                    spec[k] = mat(opt_name, v, k, finite=False)
            # validate enumerated values that are documented
            if spec.get("Focus") not in (None, "prediction",
                                         "simulation"):
                err(opt_name, "Focus prediction یا simulation")
            if spec.get("Display") not in (None, "off", "on"):
                err(opt_name, "Display off یا on")
            if spec.get("SearchMethod") not in (
                    None, "auto", "lm", "gn", "gna", "grad",
                    "lsqnonlin"):
                err(opt_name, "SearchMethod ناشناخته")
            d = {"Type": opt_name}
            d.update(spec)
            return struct(d)
        return fn

    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("idproc", b_idproc,
        "sys = idproc('P1D','Kp',0.2,'Tp1',2,'Td',1.57)\n"
        "مدل فرایندی پیوسته؛ پارامترها پیش‌فرض NaN.\n"
        "مثال: m=idproc('P1','Kp',2,'Tp1',3); s=m.Kp", (-1, 1))
    reg("idgrey", b_idgrey,
        "sys = idgrey(odefun,parameters,'c',extra,Ts)\n"
        "odefun پارامترها را می‌گیرد و [A,B,C,D] می‌دهد.\n"
        "مثال: m=idgrey(@(tau) deal(-1/tau,1/tau,1,0),2,'c');"
        " s=m.A", (-1, 1))
    reg("idnlgrey", b_idnlgrey,
        "sys = idnlgrey(FileName,Order,Parameters,"
        "InitialStates,Ts)\nOrder برابر [ny nu nx] است.\n"
        "مثال: m=idnlgrey(@(t,x,u,p) deal(-p*x+u,x),[1 1 1],"
        "[0.5],[0],0); s=m.Parameters.Value", (-1, 1))
    reg("idnlhw", b_idnlhw,
        "sys = idnlhw([nb nf nk],InputNL,OutputNL)\n"
        "هامرشتاین-وینر؛ غیرخطی‌سازها چون 'idSaturation'.\n"
        "مثال: m=idnlhw([2 2 0],[],'idSaturation');"
        " s=m.Orders(1)", (-1, 1))
    reg("greyest", b_greyest,
        "sys = greyest(data,init_sys,opt)\n"
        "برآورد پارامترهای مدل خاکستری خطی.\n"
        "مثال: z=iddata([0;0.4;0.64],ones(3,1),1);"
        " m=greyest(z,idgrey(@(a) deal(a,1-a,1,0),0.5,'d',{},1));"
        " s=m.Parameters.Value", (-1, 1))
    reg("nlgreyest", b_nlgreyest,
        "sys = nlgreyest(data,init_sys,opt)\n"
        "برآورد پارامترهای مدل خاکستری غیرخطی.\n"
        "مثال: z=iddata([0;0.5;0.75],ones(3,1),1);"
        " m=nlgreyest(z,idnlgrey(@(t,x,u,p) deal(p*x+(1-p)*u,x),"
        "[1 1 1],[0.4],[0],1)); s=m.Parameters.Value", (-1, 1))
    reg("nlhw", b_nlhw,
        "sys = nlhw(data,[nb nf nk],InputNL,OutputNL,opt)\n"
        "برآورد مدل هامرشتاین-وینر.\n"
        "مثال: z=iddata([0;1;1.5;1.75],ones(4,1),1);"
        " m=nlhw(z,[1 1 1],[],[]); s=m.B{1}", (-1, 1))
    reg("init", b_init,
        "m = init(m0) | init(m0,R,pars,sp)\n"
        "تصادفی‌سازی پارامترهای آغازین؛ R صفر یعنی pars دقیق.\n"
        "مثال: m=init(idproc('P1','Kp',2,'Tp1',3),0,[2 3]);"
        " s=m.Kp", (-1, 1))
    reg("getpar", b_getpar,
        "p = getpar(sys) | getpar(sys,'Value')\n"
        "مقادیر و ویژگی‌های پارامترهای مدل.\n"
        "مثال: s=getpar(idproc('P1','Kp',2,'Tp1',3),'Value');"
        " s=s(1)", (-1, 1))
    reg("setpar", b_setpar,
        "sys = setpar(sys,'Value',vals,'Fixed',fixed)\n"
        "نشاندن مقادیر آغازین پارامترها.\n"
        "مثال: m=setpar(idproc('P1'),[2 3]); s=m.Tp1", (-1, 1))
    reg("findstates", b_findstates,
        "[x0,Report] = findstates(sys,data,Horizon,Options)\n"
        "برآورد حالت‌های آغازین برای بهترین برازش.\n"
        "مثال: x0=findstates(idss(0.5,1,1,0),"
        "iddata([2;2;2],zeros(3,1),1),inf); s=x0", (-1, 2))
    reg("data2state", b_data2state,
        "x0 = data2state(sys,data)\n"
        "نگاشت دادهٔ گذشته به حالت مدل فضای حالت.\n"
        "مثال: s=data2state(idss(0.5,1,1,0),"
        "iddata([2;1;0.5],zeros(3,1),1))", (-1, 1))
    reg("merge", b_merge,
        "data = merge(data1,data2,data3)\n"
        "ادغام مجموعه‌داده‌ها در دادهٔ چندآزمایشی.\n"
        "مثال: z=merge(iddata([1;2],[1;1],0.1),"
        "iddata([3;4],[1;1],0.1)); s=z.Ts", (-1, 1))
    reg("getexp", b_getexp,
        "data2 = getexp(data,2)\n"
        "استخراج آزمایش از دادهٔ چندآزمایشی.\n"
        "مثال: z=merge(iddata([1;2],[1;1],0.1),"
        "iddata([3;4],[1;1],0.1)); s=getexp(z,2).y(1)", (-1, 1))
    reg("idresamp", b_idresamp,
        "[datar,res_fact] = idresamp(data,[P Q],opt)\n"
        "بازنمونه‌برداری با نرخ P/Q برابر؛ R ضریب Ts تازه.\n"
        "مثال: [z,r]=idresamp(iddata([1;2;3;4],ones(4,1),0.2),"
        "[1 2]); s=z.Ts", (-1, 2))
    for opt_name in OPTION_SPECS:
        reg(opt_name, options_fn(opt_name),
            f"opt = {opt_name}(Name,Value)\n"
            f"مجموعه‌گزینهٔ برآورد/پردازش متناظر.\n"
            f"مثال: o={opt_name}; s=1", (0, 1))
    return S
