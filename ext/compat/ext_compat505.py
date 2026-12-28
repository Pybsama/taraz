# -*- coding: utf-8 -*-
"""گام ۵۰۵ تراز — بستن کاستی‌های D1 تا D8 هستهٔ Global
Optimization (فاز ۵۰۲).

سند: compat505-fa.md. هر حکم با صفحه‌های رسمی MathWorks
(Genetic Algorithm Options و Simulated Annealing Options و
Set Start Points for MultiStart و CustomStartPointSet)
سنجیده شده است؛ آن‌چه سند ندارد، با برچسب حدس در گزارش
می‌ماند. بارگذاری ext_compat* پس از ext_fuzz502 است، پس
بازنویسی gacreationlinearfeasible و class/isa این ماژول بر
آن می‌نشیند و class/isa برای بقیه به نسخهٔ پیشین واگذار
می‌شود.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    name_value = H["name_value"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    StringArray = H["StringArray"]
    logical_scalar = H["logical_scalar"]
    import mr as _mr

    CAT = "بهینه‌سازی سراسری"
    ORIG = {}
    ORIG_HELP = {}
    ORIG_ARITY = {}
    ORIG_CAT = {}
    for _t, _names in _mr._HELP_CATEGORIES:
        for _nm in _names:
            ORIG_CAT[_nm] = _t
    for _nm in ("gacreationlinearfeasible", "class", "isa",
                "plot", "histogram"):
        if _nm in _mr.BUILTINS:
            ORIG[_nm] = _mr.BUILTINS[_nm]
            ORIG_HELP[_nm] = _mr.BUILTIN_HELP.get(_nm, _nm)
            ORIG_ARITY[_nm] = _mr.BUILTIN_ARITY.get(_nm, (-1, 1))

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def num(x):
        return np.array([[float(x)]])

    def struct(d):
        return StructArray(list(d.keys()), [[dict(d)]])

    def mat(name, v, what="ورودی"):
        if text_of(v) is not None or isinstance(
                v, (CellArray, StructArray, StringArray)):
            err(name, f"{what} ماتریس عددی است")
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} ماتریس عددی است")
        if a.ndim == 0:
            a = a.reshape(1, 1)
        if a.ndim != 2:
            err(name, f"{what} ماتریس عددی است")
        return a

    def vec(name, v, what):
        return mat(name, v, what).ravel()

    def scalar(name, v, what):
        a = mat(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر است")
        return float(a.ravel()[0])

    def is_empty(v):
        if v is None:
            return True
        if isinstance(v, StructArray):
            return False
        try:
            return np.asarray(as_array(v)).size == 0
        except Exception:
            return False

    def field(v, *names):
        if not isinstance(v, StructArray) or not v.data:
            return None
        d = v.data[0][0]
        for n in names:
            if n in d and not is_empty(d[n]):
                return d[n]
        return None

    def field_num(name, v, names, default=None):
        f = field(v, *names)
        return default if f is None else scalar(name, f, names[0])

    def field_vec(name, v, names, n=None):
        f = field(v, *names)
        if f is None:
            return None
        a = vec(name, f, names[0])
        if n is not None:
            if a.size == 1:
                a = np.full(n, a[0])
            elif a.size != n:
                err(name, f"{names[0]} طول {n} دارد")
        return a

    def bounds(name, problem, n, artificial=10.0):
        lb = field_vec(name, problem, ("lb",), n)
        ub = field_vec(name, problem, ("ub",), n)
        lb = np.full(n, -np.inf) if lb is None else lb
        ub = np.full(n, np.inf) if ub is None else ub
        if np.any(lb > ub):
            err(name, "lb از ub بزرگ‌تر است")
        lo = np.where(np.isfinite(lb), lb,
                      np.where(np.isfinite(ub),
                               ub - 2 * artificial, -artificial))
        hi = np.where(np.isfinite(ub), ub,
                      np.where(np.isfinite(lb),
                               lb + 2 * artificial, artificial))
        return lb, ub, lo, hi

    def init_range(name, options, problem, n, artificial=10.0):
        f = field(options, "InitialPopulationRange",
                  "PopInitRange")
        lb, ub, lo, hi = bounds(name, problem, n, artificial)
        if f is None:
            return lo, hi
        a = mat(name, f, "InitialPopulationRange")
        if a.shape == (2, 1):
            a = np.repeat(a, n, axis=1)
        if a.shape != (2, n) or np.any(a[0] > a[1]):
            err(name, "InitialPopulationRange ماتریس 2xn است")
        return a[0].copy(), a[1].copy()

    def pop_size(name, options, n):
        ps = field_num(name, options, ("PopulationSize",), None)
        if ps is None:
            return 50 if n <= 5 else 200
        if ps != int(ps) or ps < 1:
            err(name, "PopulationSize عدد صحیح مثبت است")
        return int(ps)

    def lin_con(name, problem, n):
        A = field(problem, "Aineq", "A")
        b = field(problem, "bineq", "b")
        Aeq = field(problem, "Aeq")
        beq = field(problem, "beq")
        A = np.zeros((0, n)) if A is None else mat(name, A, "Aineq")
        b = np.zeros(0) if b is None else vec(name, b, "bineq")
        Aeq = np.zeros((0, n)) if Aeq is None \
            else mat(name, Aeq, "Aeq")
        beq = np.zeros(0) if beq is None else vec(name, beq, "beq")
        if A.shape[1] != n or A.shape[0] != b.size \
                or Aeq.shape[1] != n or Aeq.shape[0] != beq.size:
            err(name, "ابعاد قیدهای خطی ناسازگار است")
        return A, b, Aeq, beq

    def genome(name, a):
        if not a:
            err(name, "GenomeLength لازم است")
        g = scalar(name, a[0], "GenomeLength")
        if g != int(g) or g < 1:
            err(name, "GenomeLength عدد صحیح مثبت است")
        return int(g)

    def intcon_idx(name, problem, n):
        ic = field_vec(name, problem, ("intcon",))
        if ic is None:
            return np.empty(0, dtype=int)
        idx = np.asarray(ic, dtype=int) - 1
        if np.any(idx < 0) or np.any(idx >= n):
            err(name, "intcon بیرون از بازه است")
        return idx

    # ---------- D6: linear-feasible با linprog مرزی ----------
    def b_creation_linear(it, a):
        # سند: جمعیت شدنی، بسیاری روی مرز ناحیهٔ قید،
        # خوش‌پراکنده، با فراخوانی linprog و نادیده‌گرفتن
        # InitialPopulationRange. این‌جا دو سوم جمعیت
        # بهینهٔ linprog در جهت یک سطر قید با کران‌های
        # تنگ‌شدهٔ تصادفی است (پراکنده روی مرز همان قید) و
        # باقی hit-and-run از ترکیب محدب رأس‌های linprog که
        # نیمی از گام‌هایش به انتهای وتر شدنی می‌رود و نیمی
        # یکنواخت در وتر است؛ سهم‌های دقیق حدس‌اند
        # (D6 نیمه‌بسته).
        name = "gacreationlinearfeasible"
        n = genome(name, a)
        problem = a[1] if len(a) > 1 else None
        options = a[2] if len(a) > 2 else None
        m = pop_size(name, options, n)
        lb, ub, lo, hi = bounds(name, problem, n)
        A, b, Aeq, beq = lin_con(name, problem, n)
        from scipy.optimize import linprog

        def solve(c, blo=None, bhi=None):
            r = linprog(c, A_ub=A if A.shape[0] else None,
                        b_ub=b if b.size else None,
                        A_eq=Aeq if Aeq.shape[0] else None,
                        b_eq=beq if beq.size else None,
                        bounds=list(zip(
                            lo if blo is None else blo,
                            hi if bhi is None else bhi)),
                        method="highs")
            return None if not r.success \
                else np.asarray(r.x, float)

        x0 = solve(np.zeros(n))
        if x0 is None:
            err(name, "ناحیهٔ شدنی خالی است")
        if Aeq.shape[0]:
            _, _, vt = np.linalg.svd(Aeq)
            basis = vt[Aeq.shape[0]:].T
        else:
            basis = np.eye(n)
        span = np.maximum(hi - lo, 1.0)
        # pool of linprog vertices for fresh interior starts
        pool = [x0]
        for _ in range(min(10, m)):
            v = solve(it._rng.standard_normal(n))
            if v is not None:
                pool.append(v)
        pool = np.asarray(pool)
        pop = np.empty((m, n))
        for i in range(m):
            if i % 3 != 2:
                # boundary individual: linprog maximising a
                # chosen constraint row (random objective when
                # no inequality) over randomly tightened
                # bounds, so optima disperse along the
                # constraint boundary instead of repeating
                # vertices
                if A.shape[0]:
                    c = -A[int(it._rng.integers(A.shape[0]))]
                else:
                    c = it._rng.standard_normal(n)
                blo = lo + 0.6 * span * it._rng.random(n)
                bhi = hi - 0.6 * span * it._rng.random(n)
                blo = np.minimum(blo, bhi - 1e-9 * span)
                v = solve(c, blo, bhi)
                if v is None:
                    v = solve(c)
                pop[i] = np.clip(x0 if v is None else v, lo, hi)
                continue
            w = it._rng.random(len(pool))
            x = (w / w.sum()) @ pool
            if basis.shape[1]:
                d = basis @ it._rng.standard_normal(
                    basis.shape[1])
                if np.linalg.norm(d) > 0:
                    d = d / np.max(np.abs(d) / span)
                    tlo, thi = -np.inf, np.inf
                    for M, rhs in ((A, b), (np.eye(n), hi),
                                   (-np.eye(n), -lo)):
                        if M.shape[0] == 0:
                            continue
                        md = M @ d
                        slack = rhs - M @ x
                        pos, neg = md > 1e-12, md < -1e-12
                        if np.any(pos):
                            thi = min(thi, np.min(
                                slack[pos] / md[pos]))
                        if np.any(neg):
                            tlo = max(tlo, np.max(
                                slack[neg] / md[neg]))
                    if np.isfinite(tlo) and np.isfinite(thi) \
                            and thi > tlo:
                        if it._rng.random() < 0.5:
                            t = tlo if it._rng.random() < 0.5 \
                                else thi
                        else:
                            t = tlo + (thi - tlo) \
                                * it._rng.random()
                        x = x + t * d
            pop[i] = np.clip(x, lo, hi)
        return pop

    # ---------- D8: ساخت سوبول و غیرخطی‌شدنی ----------
    def b_creation_sobol(it, a):
        # سند: دنبالهٔ شبه‌تصادفی سوبول، جمعیت خوش‌پراکنده و
        # شدنی نسبت به کران و قید خطی و صحیح؛ پیش‌فرض
        # gamultiobj با قید صحیح. نامزدهای سوبول پالایش
        # می‌شوند و کمبود با جمعیت خطی‌شدنی پر می‌شود؛
        # درهم‌سازی و نقطهٔ آغاز سوبول متلب مستند نیست.
        name = "gacreationsobol"
        n = genome(name, a)
        problem = a[1] if len(a) > 1 else None
        options = a[2] if len(a) > 2 else None
        m = pop_size(name, options, n)
        lb, ub, lo, hi = bounds(name, problem, n,
                                artificial=10000.0)
        if intcon_idx(name, problem, n).size:
            lo = np.where(np.isfinite(lb), lb, -9999.0)
            hi = np.where(np.isfinite(ub), ub, 10001.0)
        A, b, Aeq, beq = lin_con(name, problem, n)
        idx = intcon_idx(name, problem, n)
        from scipy.stats.qmc import Sobol
        need = max(m * 8, 16)
        k = int(np.ceil(np.log2(need)))
        unit = Sobol(d=n, scramble=False).random_base2(k)
        cand = lo + (hi - lo) * unit
        if idx.size:
            cand[:, idx] = np.round(cand[:, idx])
            cand = np.clip(cand, lo, hi)
        ok = np.ones(len(cand), dtype=bool)
        if A.shape[0]:
            ok &= np.all(cand @ A.T <= b + 1e-9, axis=1)
        if Aeq.shape[0]:
            ok &= np.all(np.abs(cand @ Aeq.T - beq) <= 1e-7,
                         axis=1)
        pop = list(cand[ok][:m])
        if len(pop) < m:
            fill = b_creation_linear(it, a)
            pop.extend(list(fill[:m - len(pop)]))
        return np.asarray(pop[:m], dtype=float)

    def b_creation_nonlinear(it, a):
        # سند: پیش‌فرض الگوریتم penalty؛ fmincon از نقطه‌های
        # آغازین گوناگون درون کران‌های
        # InitialPopulationRange اجرا می‌شود و جمعیت همیشه
        # شدنی نیست؛ جفت‌های SolverOpts و UseParallel و
        # NumStartPts (عدد صحیح مثبت تا PopulationSize)
        # پذیرفته‌اند. این‌جا کمینه‌سازی مربع نقض قیدها با
        # SLSQP جای fmincon صفرهدف را می‌گیرد.
        name = "gacreationnonlinearfeasible"
        n = genome(name, a)
        problem = a[1] if len(a) > 1 else None
        options = a[2] if len(a) > 2 else None
        m = pop_size(name, options, n)
        opts = name_value(name, a[3:],
                          ["SolverOpts", "UseParallel",
                           "NumStartPts"]) if len(a) > 3 else {}
        nstart = m
        if "NumStartPts" in opts:
            v = scalar(name, opts["NumStartPts"], "NumStartPts")
            if v != int(v) or v < 1 or v > m:
                err(name, "NumStartPts عدد صحیح مثبت تا "
                          "PopulationSize است")
            nstart = int(v)
        if "UseParallel" in opts:
            t = text_of(opts["UseParallel"])
            if t is not None and t.lower() not in (
                    "auto", "true", "false", "on", "off"):
                err(name, "UseParallel نامعتبر است")
        lb, ub, lo, hi = bounds(name, problem, n)
        rlo, rhi = init_range(name, options, problem, n)
        rlo = np.maximum(rlo, lo)
        rhi = np.minimum(rhi, hi)
        A, b, Aeq, beq = lin_con(name, problem, n)
        nonlcon = field(problem, "nonlcon", "nonlconFcn")
        starts = rlo + (rhi - rlo) * it._rng.random((nstart, n))

        def violation(x):
            parts = []
            if A.shape[0]:
                parts.append(np.maximum(A @ x - b, 0.0))
            if Aeq.shape[0]:
                parts.append(Aeq @ x - beq)
            if nonlcon is not None and \
                    type(nonlcon).__name__ == "FunctionHandle":
                out = it.call_handle(
                    nonlcon, [np.asarray(x).reshape(1, -1)], 2)
                outs = list(out) if type(out).__name__ == \
                    "MultiOut" else [out]
                c = np.asarray(as_array(outs[0]), dtype=float) \
                    .ravel() if len(outs) > 0 else np.empty(0)
                ce = np.asarray(as_array(outs[1]), dtype=float) \
                    .ravel() if len(outs) > 1 else np.empty(0)
                if c.size:
                    parts.append(np.maximum(c, 0.0))
                if ce.size:
                    parts.append(ce)
            if not parts:
                return np.empty(0)
            return np.concatenate(parts)

        from scipy.optimize import minimize
        pop = np.empty((m, n))
        for i in range(m):
            x0 = starts[i % nstart]
            if nonlcon is None and not A.shape[0] \
                    and not Aeq.shape[0]:
                pop[i] = np.clip(x0, lo, hi)
                continue
            r = minimize(lambda x: float(
                np.sum(violation(x) ** 2)), x0,
                method="Nelder-Mead",
                options={"maxiter": 2000, "xatol": 1e-10,
                         "fatol": 1e-14})
            pop[i] = np.clip(r.x, lo, hi)
        return pop

    # ---------- D8: فاصلهٔ ازدحام ----------
    def b_distance_crowding(it, a):
        # سند: distance = distancecrowding(pop,score,options)
        # و گونهٔ {'phenotype'|'genotype'}؛ فاصلهٔ هر عضو از
        # همسایه‌ها در فضای هدف یا تصمیم. فرمول دقیق سند
        # نیست؛ فاصلهٔ ازدحام NSGA-II (مرجع Deb در سند
        # gamultiobj) پیاده شده است: مرزی‌ها Inf و درونی‌ها
        # جمع اختلاف همسایه‌های نرمال‌شده در هر بُعد.
        name = "distancecrowding"
        if len(a) < 2:
            err(name, "pop و score لازم است")
        pop = mat(name, a[0], "pop")
        score = mat(name, a[1], "score")
        if pop.shape[0] != score.shape[0]:
            err(name, "pop و score هم‌سطرند")
        kind = "phenotype"
        if len(a) > 3:
            t = text_of(a[3])
            if t is None or t.lower() not in (
                    "phenotype", "genotype"):
                err(name, "'phenotype' یا 'genotype' است")
            kind = t.lower()
        y = score if kind == "phenotype" else pop
        m = y.shape[0]
        dist = np.zeros(m)
        if m <= 2:
            return np.full((m, 1), np.inf)
        for j in range(y.shape[1]):
            order = np.argsort(y[:, j], kind="stable")
            span = y[order[-1], j] - y[order[0], j]
            dist[order[0]] = np.inf
            dist[order[-1]] = np.inf
            if span <= 0:
                continue
            for t in range(1, m - 1):
                if np.isfinite(dist[order[t]]):
                    dist[order[t]] += (
                        y[order[t + 1], j]
                        - y[order[t - 1], j]) / span
        return dist.reshape(-1, 1)

    # ---------- D8: شیءهای آغاز و جواب ----------
    KINDS = ("CustomStartPointSet", "RandomStartPointSet",
             "GlobalOptimSolution")

    def kind_of(v):
        if isinstance(v, StructArray) and v.shape == (1, 1):
            k = v.data[0][0].get("TarazKind")
            if k in KINDS:
                return k
        return None

    def b_custom_start(it, a):
        # سند: tpoints = CustomStartPointSet(ptmatrix)، هر
        # سطر یک نقطهٔ آغاز؛ ویژگی‌های NumStartPoints و
        # StartPointsDimension؛ list ماتریس را برمی‌گرداند.
        name = "CustomStartPointSet"
        if len(a) != 1:
            err(name, "CustomStartPointSet(ptmatrix) یک ورودی "
                      "می‌خواهد")
        pts = mat(name, a[0], "ptmatrix")
        if pts.shape[0] < 1 or pts.shape[1] < 1 \
                or not np.all(np.isfinite(pts)):
            err(name, "ptmatrix ماتریس متناهی ناتهی است")
        return struct({
            "TarazKind": name,
            "NumStartPoints": num(pts.shape[0]),
            "StartPointsDimension": num(pts.shape[1]),
            "StartPoints": pts,
        })

    def b_random_start(it, a):
        # سند: RandomStartPointSet با NumStartPoints پیش‌فرض
        # ۱۰ و ArtificialBound پیش‌فرض ۱۰۰۰؛ نقطه‌ای در شیء
        # ذخیره نیست و list از کران‌های problem می‌سازد.
        name = "RandomStartPointSet"
        opts = name_value(name, a,
                          ["NumStartPoints", "ArtificialBound"]) \
            if a else {}
        npts = 10
        if "NumStartPoints" in opts:
            v = scalar(name, opts["NumStartPoints"],
                       "NumStartPoints")
            if v != int(v) or v < 1:
                err(name, "NumStartPoints عدد صحیح مثبت است")
            npts = int(v)
        ab = 1000.0
        if "ArtificialBound" in opts:
            ab = scalar(name, opts["ArtificialBound"],
                        "ArtificialBound")
            if not np.isfinite(ab) or ab <= 0:
                err(name, "ArtificialBound اسکالر مثبت متناهی است")
        return struct({
            "TarazKind": name,
            "NumStartPoints": num(npts),
            "ArtificialBound": num(ab),
        })

    def b_global_solution(it, a):
        # سند: بردار GlobalOptimSolution خروجی run است با
        # ویژگی‌های X و Fval و Exitflag و Output و X0 و به
        # ترتیب صعودی Fval. سازندهٔ عمومی مستند نیست؛
        # صورت موقعیتی همین پنج ویژگی پذیرفته می‌شود.
        name = "GlobalOptimSolution"
        if len(a) > 5:
            err(name, "حداکثر پنج ورودی X و Fval و Exitflag و "
                      "Output و X0 است")
        vals = list(a) + [np.zeros((0, 0))] * (5 - len(a))
        return struct({
            "TarazKind": name,
            "X": vals[0], "Fval": vals[1],
            "Exitflag": vals[2], "Output": vals[3],
            "X0": vals[4],
        })

    def b_list(it, a):
        # سند: pts = list(tpoints) ماتریس آغاز سفارشی را
        # برمی‌گرداند؛ برای RandomStartPointSet، MultiStart
        # list را با problem صدا می‌زند و نقطه‌های یکنواخت
        # در کران‌ها (با ArtificialBound برای مؤلفهٔ
        # بی‌کران) ساخته می‌شوند.
        name = "list"
        if not a:
            err(name, "list(startpoints[,problem]) لازم است")
        k = kind_of(a[0])
        if k == "CustomStartPointSet":
            return a[0].data[0][0]["StartPoints"]
        if k == "RandomStartPointSet":
            if len(a) < 2:
                err(name, "list(RandomStartPointSet,problem) "
                          "problem می‌خواهد")
            d = a[0].data[0][0]
            npts = int(np.asarray(d["NumStartPoints"]).ravel()[0])
            ab = float(np.asarray(
                d["ArtificialBound"]).ravel()[0])
            x0 = field_vec(name, a[1], ("x0",))
            if x0 is None:
                err(name, "problem.x0 لازم است")
            n = len(x0)
            lb, ub, lo, hi = bounds(name, a[1], n,
                                    artificial=ab)
            return lo + (hi - lo) * it._rng.random((npts, n))
        err(name, "ورودی CustomStartPointSet یا "
                  "RandomStartPointSet است")

    def b_class(it, a):
        if a and kind_of(a[0]):
            return kind_of(a[0])
        return ORIG["class"](it, a)

    def b_isa(it, a):
        if a and kind_of(a[0]) and len(a) == 2:
            t = text_of(a[1])
            if t is not None:
                return logical_scalar(t == kind_of(a[0]))
        return ORIG["isa"](it, a)

    # ---------- D7: sahonorbounds ----------
    def b_sa_honor_bounds(it, a):
        # سند فقط نام و جای فراخوانی را می‌گوید: در تابع
        # تبرید سفارشی، فرمان پایانی برای ماندن در کران‌ها.
        # الگوریتم دقیق مستند نیست؛ مؤلفهٔ نقض‌کننده یکنواخت
        # میان کران و نقطهٔ جاری بازکشیده می‌شود (همان حدس
        # D7 در annealingfast/boltz).
        name = "sahonorbounds"
        if len(a) < 3:
            err(name, "sahonorbounds(newx,optimValues,problem) "
                      "لازم است")
        newx = mat(name, a[0], "newx")
        shape = newx.shape
        x = vec(name, field(a[1], "x"), "optimValues.x") \
            if field(a[1], "x") is not None else None
        if x is None or x.size != newx.size:
            err(name, "optimValues.x هم‌اندازهٔ newx است")
        lb = field_vec(name, a[2], ("lb",), newx.size)
        ub = field_vec(name, a[2], ("ub",), newx.size)
        lb = np.full(newx.size, -np.inf) if lb is None else lb
        ub = np.full(newx.size, np.inf) if ub is None else ub
        y = newx.ravel().copy()
        for i in range(len(y)):
            if y[i] < lb[i]:
                y[i] = lb[i] + (x[i] - lb[i]) * it._rng.random()
            elif y[i] > ub[i]:
                y[i] = ub[i] - (ub[i] - x[i]) * it._rng.random()
        return y.reshape(shape)

    # ---------- D8: توابع رسم (ASCII هسته) ----------
    def state_mat(state, *names):
        f = field(state, *names)
        if f is None:
            return None
        try:
            a = np.asarray(as_array(f), dtype=float)
        except Exception:
            return None
        if a.ndim == 0:
            a = a.reshape(1, 1)
        return a if a.ndim == 2 and a.size else None

    def draw(it, xs, ys):
        try:
            xs = np.asarray(xs, dtype=float).ravel()
            ys = np.asarray(ys, dtype=float)
            if ys.ndim == 1:
                ys = ys.reshape(-1, 1)
            ok = np.all(np.isfinite(ys), axis=1) \
                & np.isfinite(xs)
            if ok.sum() < 1:
                return
            ORIG["plot"](it, [xs[ok].reshape(1, -1),
                              ys[ok].T])
        except Exception:
            pass

    def draw_hist(it, vals):
        try:
            v = np.asarray(vals, dtype=float).ravel()
            v = v[np.isfinite(v)]
            if v.size:
                ORIG["histogram"](it, [v.reshape(1, -1)])
        except Exception:
            pass

    def ga_plot(kind):
        def fn(it, a):
            # سند: state = plotfun(options,state,flag)
            state = a[1] if len(a) > 1 else struct({})
            score = state_mat(state, "Score")
            pop = state_mat(state, "Population")
            best = state_mat(state, "Best")
            if kind == "gaplotbestf" or kind == "gaplotstopping":
                if best is not None:
                    draw(it, np.arange(1, best.size + 1),
                         best.ravel())
                elif score is not None:
                    draw(it, [1], [np.min(score)])
            elif kind == "gaplotrange":
                if score is not None:
                    s = score.ravel()
                    draw(it, [1, 2, 3],
                         [np.min(s), np.mean(s), np.max(s)])
            elif kind == "gaplotscores":
                if score is not None:
                    draw(it, np.arange(1, score.shape[0] + 1),
                         score)
            elif kind == "gaplotscorediversity":
                if score is not None:
                    draw_hist(it, score)
            elif kind == "gaplotdistance" or \
                    kind == "gaplotparetodistance":
                d = state_mat(state, "Distance")
                if d is not None:
                    draw(it, np.arange(1, d.size + 1), d.ravel())
                elif pop is not None and len(pop) > 1:
                    c = np.mean(pop, axis=0)
                    draw(it, [1],
                         [np.mean(np.linalg.norm(pop - c,
                                                  axis=1))])
            elif kind == "gaplotselection":
                sel = state_mat(state, "Selection")
                if sel is not None:
                    draw_hist(it, sel)
            elif kind == "gaplotexpectation":
                exp = state_mat(state, "Expectation")
                if score is not None and exp is not None:
                    s = score[:, 0]
                    order = np.argsort(s)
                    draw(it, s[order], exp.ravel()[order])
            elif kind == "gaplotbestindiv":
                if pop is not None and score is not None:
                    draw(it, np.arange(1, pop.shape[1] + 1),
                         pop[int(np.argmin(score[:, 0]))])
                elif pop is not None:
                    draw(it, np.arange(1, pop.shape[1] + 1),
                         pop[0])
            elif kind == "gaplotgenealogy":
                sel = state_mat(state, "Selection")
                if sel is not None:
                    draw(it, np.arange(1, sel.size + 1),
                         sel.ravel())
            elif kind == "gaplotmaxconstr":
                c = state_mat(state, "NonlinIneq")
                if c is not None:
                    draw(it, np.arange(1, c.shape[0] + 1),
                         np.max(c, axis=1))
            elif kind == "gaplotpareto":
                if score is not None and score.shape[1] >= 2:
                    draw(it, score[:, 0], score[:, 1])
            elif kind == "gaplotrankhist":
                r = state_mat(state, "Rank")
                if r is not None:
                    draw_hist(it, r)
            elif kind == "gaplotspread":
                sp = state_mat(state, "Spread")
                if sp is not None:
                    draw(it, np.arange(1, sp.size + 1),
                         sp.ravel())
            return state
        return fn

    def sa_plot(kind):
        def fn(it, a):
            # سند: stop = plotfun(options,optimvalues,flag)
            ov = a[1] if len(a) > 1 else None
            if kind == "saplotbestf":
                v = state_mat(ov, "bestfval")
                if v is not None:
                    draw(it, [1], v.ravel()[:1])
            elif kind == "saplotf":
                v = state_mat(ov, "fval")
                if v is not None:
                    draw(it, [1], v.ravel()[:1])
            elif kind in ("saplotbestx", "saplotx"):
                v = state_mat(ov, "bestx" if kind == "saplotbestx"
                              else "x")
                if v is not None:
                    draw(it, np.arange(1, v.size + 1), v.ravel())
            elif kind == "saplottemperature":
                v = state_mat(ov, "temperature")
                if v is not None:
                    draw(it, np.arange(1, v.size + 1), v.ravel())
            elif kind == "saplotstopping":
                f = state_mat(ov, "fval")
                bf = state_mat(ov, "bestfval")
                vals = [v.ravel()[0] for v in (f, bf)
                        if v is not None]
                if vals:
                    draw(it, np.arange(1, len(vals) + 1), vals)
            return logical_scalar(False)
        return fn

    # ---------- ثبت ----------
    S = {}

    def add(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, CAT)

    def override(name, fn, note, arity=None):
        help_text = ORIG_HELP.get(name, name)
        if note:
            help_text = help_text + "\n" + note
        S[name] = (fn, help_text,
                   arity or ORIG_ARITY.get(name, (-1, 1)),
                   ORIG_CAT.get(name, CAT))

    override("gacreationlinearfeasible", b_creation_linear,
             "بخشی از جمعیت بهینهٔ linprog با هدف تصادفی و "
             "گام‌های انتهای وتر روی مرز ناحیهٔ قید است و "
             "باقی hit-and-run درونی؛ سهم دقیق حدس است.")
    override("class", b_class,
             "class برای CustomStartPointSet و "
             "RandomStartPointSet و GlobalOptimSolution نام "
             "خود شیء است.")
    override("isa", b_isa,
             "isa برای شیءهای آغاز و جواب بهینه‌سازی سراسری "
             "نام خود شیء را می‌شناسد.")

    add("gacreationsobol", b_creation_sobol,
        "pop = gacreationsobol(GenomeLength,problem,options)\n"
        "جمعیت آغازین شبه‌تصادفی سوبول، شدنی نسبت به کران و "
        "قید خطی و صحیح.\n"
        "مثال: pop = gacreationsobol(2,[],[])", (-1, 1))
    add("gacreationnonlinearfeasible", b_creation_nonlinear,
        "pop = gacreationnonlinearfeasible(GenomeLength,"
        "problem,options[,Name,Value])\nجمعیت از حل مسئلهٔ "
        "شدنی‌سازی قیدهای غیرخطی از نقطه‌های آغازین در "
        "InitialPopulationRange؛ NumStartPts و UseParallel و "
        "SolverOpts پذیرفته‌اند.\n"
        "مثال: pop = gacreationnonlinearfeasible(2,[],[])",
        (-1, 1))
    add("distancecrowding", b_distance_crowding,
        "distance = distancecrowding(pop,score,options"
        "[,'phenotype'|'genotype'])\nفاصلهٔ ازدحام هر عضو در "
        "فضای هدف (پیش‌فرض) یا تصمیم؛ مرزی‌ها Inf.\n"
        "مثال: d = distancecrowding([0;1;2],[0;1;4],[])",
        (-1, 1))
    add("CustomStartPointSet", b_custom_start,
        "tpoints = CustomStartPointSet(ptmatrix)\nشیء نقطه‌های "
        "آغاز سفارشی MultiStart؛ هر سطر یک نقطه و list آن را "
        "برمی‌گرداند.\n"
        "مثال: t = CustomStartPointSet([0 0;1 1])", (-1, 1))
    add("RandomStartPointSet", b_random_start,
        "stpoints = RandomStartPointSet('NumStartPoints',10,"
        "'ArtificialBound',1000)\nشیء نقطه‌های آغاز تصادفی "
        "MultiStart؛ list آن با problem نقطه می‌سازد.\n"
        "مثال: r = RandomStartPointSet('NumStartPoints',5)",
        (-1, 1))
    add("GlobalOptimSolution", b_global_solution,
        "sol = GlobalOptimSolution(X,Fval,Exitflag,Output,X0)\n"
        "شیء جواب محلی GlobalSearch/MultiStart با ویژگی‌های X "
        "و Fval و Exitflag و Output و X0.\n"
        "مثال: s = GlobalOptimSolution([0 0],0,1,[],[1 1])",
        (-1, 1))
    add("list", b_list,
        "pts = list(tpoints) | pts = list(rpoints,problem)\n"
        "ماتریس نقطه‌های آغاز را از شیء آغاز برمی‌گرداند یا "
        "می‌سازد.\n"
        "مثال: pts = list(CustomStartPointSet([0 0;1 1]))",
        (-1, 1))
    add("sahonorbounds", b_sa_honor_bounds,
        "newx = sahonorbounds(newx,optimValues,problem)\nنقطهٔ "
        "تبرید را درون کران‌های problem نگه می‌دارد؛ فرمان "
        "پایانی تابع تبرید سفارشی.\n"
        "مثال: y = sahonorbounds([2 0],struct('x',[0 0]),"
        "struct('lb',[-1 -1],'ub',[1 1]))", (-1, 1))

    ga_plots = {
        "gaplotbestf": "بهترین و میانگین امتیاز برحسب نسل",
        "gaplotbestindiv": "بردار بهترین فرد هر نسل",
        "gaplotdistance": "میانگین فاصلهٔ افراد هر نسل",
        "gaplotexpectation": "امید فرزند در برابر امتیاز خام",
        "gaplotgenealogy": "تبار افراد",
        "gaplotmaxconstr": "بیشینهٔ نقض قید غیرخطی هر نسل",
        "gaplotpareto": "جبههٔ پارتو",
        "gaplotparetodistance": "فاصلهٔ هر فرد از همسایه‌ها",
        "gaplotrange": "کمینه و بیشینه و میانگین امتیاز",
        "gaplotrankhist": "هیستوگرام رتبه‌ها",
        "gaplotscorediversity": "هیستوگرام امتیازهای هر نسل",
        "gaplotscores": "امتیاز افراد هر نسل",
        "gaplotselection": "هیستوگرام والدها",
        "gaplotspread": "میانگین پراکندگی برحسب نسل",
        "gaplotstopping": "سطح معیارهای توقف",
    }
    for _nm, _desc in ga_plots.items():
        add(_nm, ga_plot(_nm),
            f"state = {_nm}(options,state,flag)\n{_desc} را "
            f"رسم ASCII می‌کند و state را برمی‌گرداند.\n"
            f"مثال: s = {_nm}([],struct('Score',[1;2],"
            f"'Population',[0 0;1 1],'Best',[2 1]),'iter')",
            (-1, 1))
    sa_plots = {
        "saplotbestf": "بهترین مقدار هدف",
        "saplotbestx": "بهترین نقطهٔ جاری",
        "saplotf": "مقدار هدف جاری",
        "saplotstopping": "سطح معیارهای توقف",
        "saplottemperature": "دما در هر تکرار",
        "saplotx": "نقطهٔ جاری",
    }
    for _nm, _desc in sa_plots.items():
        add(_nm, sa_plot(_nm),
            f"stop = {_nm}(options,optimvalues,flag)\n{_desc} "
            f"را رسم ASCII می‌کند و stop=false برمی‌گرداند.\n"
            f"مثال: stop = {_nm}([],struct('x',[0 0],"
            f"'fval',1,'bestx',[0 0],'bestfval',1,"
            f"'temperature',[1 1]),'iter')", (-1, 1))
    return S
