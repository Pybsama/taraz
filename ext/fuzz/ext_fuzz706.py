"""گام ۷۰۶ — ماندهٔ Sensor Fusion and Tracking Toolbox (لاین ۲).

Sensor Fusion در PHASES-fa.md دو بار آمده است (گام‌های
۴۶۲ و ۴۶۵: مدل‌های حرکتی و فیلترها)؛ هستهٔ تخصیص و
همجوشی کوواریانس و متریک و منطق رد و سناریو غایب بود.
غیبت هر ۲۴ نام زیر پیش از ساخت در برابر mr.BUILTINS
راستی‌آزمایی شد (جمع کل هنگام بررسی ۵۵۶۹ و با لاین‌های
موازی در حرکت؛ افزودهٔ این فایل دقیقاً ۲۴ است). قراردادها
از فهرست رسمی MathWorks Sensor Fusion and Tracking
Toolbox و صفحات رسمی خوانده شد: assignmunkres و assignjv
و assignauction و assignkbest با costmatrix و
costofnonassignment و مثال مستند assignmunkres (دو رد و
سه آشکارسازی، آشکارسازی سوم بی‌تخصیص) و مثال assignkbest
(ماتریس ۵×۴ با Inf و k=5)؛ assignsd و assignkbestsd با
شاخص ساختگی ۱ و خروجی assignments و cost و solutionGap
و مثال assignkbestsd با هزینه‌های ‎-34.7 تا ‎-28؛
fusecovunion با مثال مستند سه رد؛ trackHistoryLogic با
پیش‌فرض [2 3] و [6 6] و trackScoreLogic با 20 و ‎-5؛
trackAssignmentMetrics با آستانه‌های 1 و 2؛
trackingScenario با UpdateRate برابر 10 و
geoTrajectory با مثال مستند راه‌نقطه‌ها. شیءهای سیستمی
ساختارند و موتور گام و سناریو نیست (مرز صریح D6 و D8).
انحراف‌ها D1 تا D8 در fuzz706-fa.md. ثبت با glob خودکار
ext_*.py؛ mr.py دست نخورد.
"""
import itertools
import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "Sensor Fusion and Tracking Toolbox"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def need(name, a, lo, hi=None):
        if len(a) < lo or (hi is not None and len(a) > hi):
            err(name, "شمار ورودی نادرست است")

    def mat(name, v, what="ورودی", ndim=2):
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} عددی لازم است")
        if a.ndim == 0:
            a = a.reshape(1, 1)
        if ndim is not None and a.ndim != ndim:
            err(name, f"{what} باید {ndim}بعدی باشد")
        if np.any(np.isnan(a)):
            err(name, f"{what} NaN نمی‌پذیرد")
        return a

    def scalar(name, v, what, positive=False,
               nonnegative=False):
        a = mat(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر لازم است")
        x = float(a.ravel()[0])
        if not math.isfinite(x):
            err(name, f"{what} متناهی است")
        if positive and not x > 0:
            err(name, f"{what} مثبت است")
        if nonnegative and x < 0:
            err(name, f"{what} نامنفی است")
        return x

    def text(name, v, what, allowed=None):
        t = text_of(v)
        if t is None:
            err(name, f"{what} رشته لازم است")
        t = t.strip()
        if allowed is not None:
            for a in allowed:
                if t.lower() == a.lower():
                    return a
            err(name, f"{what} یکی از "
                + " و ".join(allowed) + " است")
        return t

    def nv(name, args, allowed):
        if len(args) % 2:
            err(name, "جفت نام-مقدار لازم است")
        out = {}
        for i in range(0, len(args), 2):
            k = text_of(args[i])
            if k is None or k.strip() not in allowed:
                err(name, f"گزینهٔ ناشناخته {k}")
            out[k.strip()] = args[i + 1]
        return out

    def struct_of(d):
        return StructArray(list(d.keys()), [[dict(d)]])

    def col(v):
        v = list(v)
        if not v:
            return np.zeros((0, 1))
        return np.asarray(v, dtype=float).reshape(-1, 1)

    # ---------- 2-D assignment core ----------
    # Minimise assigned cost + row/col non-assignment costs.
    # Augmented square: rows M+N, cols N+M; top-right diag =
    # row non-assignment, bottom-left diag = column
    # non-assignment, bottom-right 0.  Inf entries prohibited.
    def nonassign(name, v, m, n):
        if isinstance(v, CellArray):
            cells = [c for row in v.data for c in row]
            if len(cells) != 2:
                err(name, "costofnonassignment سلول دوعضوی است")
            r = mat(name, cells[0], "costofnonassignment")
            c = mat(name, cells[1], "costofnonassignment")
            if r.size != m or c.size != n:
                err(name, "بردارهای costofnonassignment "
                    "به‌ترتیب طول M و N دارند")
            return r.ravel().astype(float), \
                c.ravel().astype(float)
        a = mat(name, v, "costofnonassignment")
        if a.size == 1:
            x = float(a.ravel()[0])
            return np.full(m, x), np.full(n, x)
        if a.size == 2:
            r, c = a.ravel()
            return np.full(m, float(r)), np.full(n, float(c))
        err(name, "costofnonassignment اسکالر یا [رد ستون] "
            "یا سلول {برداررد بردارستون} است")

    def augmented(cost, rcost, ccost, forbidden=()):
        m, n = cost.shape
        big = 1e12 + 10.0 * (np.abs(cost[np.isfinite(cost)]).max()
                             if np.any(np.isfinite(cost))
                             else 0.0)
        aug = np.full((m + n, n + m), big)
        aug[:m, :n] = np.where(np.isfinite(cost), cost, big)
        for i in range(m):
            aug[i, n + i] = rcost[i]
        for j in range(n):
            aug[m + j, j] = ccost[j]
        aug[m:, n:] = 0.0
        for (i, j) in forbidden:
            aug[i, j] = big
        return aug, big

    def solve_aug(aug, forced=()):
        """Optimal augmented assignment; forced pairs fixed.
        Returns (pairs list over augmented indices, total)."""
        from scipy.optimize import linear_sum_assignment
        size = aug.shape[0]
        rows = [i for i in range(size)
                if i not in {p[0] for p in forced}]
        cols = [j for j in range(size)
                if j not in {p[1] for p in forced}]
        pairs = list(forced)
        total = sum(float(aug[i, j]) for i, j in forced)
        if rows:
            sub = aug[np.ix_(rows, cols)]
            ri, ci = linear_sum_assignment(sub)
            for a, b in zip(ri, ci):
                pairs.append((rows[a], cols[b]))
                total += float(sub[a, b])
        return pairs, total

    def assign2d(name, a, kbest=1):
        need(name, a, 2)
        cost = mat(name, a[0], "costmatrix")
        m, n = cost.shape
        rcost, ccost = nonassign(name, a[1], m, n)
        if np.any(~np.isfinite(rcost)) or \
                np.any(~np.isfinite(ccost)):
            err(name, "costofnonassignment متناهی است")
        aug, big = augmented(cost, rcost, ccost)
        sols = murty(aug, kbest, m, n)
        out = []
        for pairs, total in sols:
            if total >= big / 2:
                err(name, "تخصیص شدنی نیست")
            asg = sorted((i + 1, j + 1) for i, j in pairs
                         if i < m and j < n)
            ur = [i + 1 for i in range(m)
                  if all(p[0] != i or p[1] >= n
                         for p in pairs)]
            uc = [j + 1 for j in range(n)
                  if all(p[1] != j or p[0] >= m
                         for p in pairs)]
            # recompute cost from original entries
            tot = sum(float(cost[i - 1, j - 1])
                      for i, j in asg)
            tot += sum(float(rcost[i - 1]) for i in ur)
            tot += sum(float(ccost[j - 1]) for j in uc)
            out.append((asg, ur, uc, tot))
        return out

    def murty(aug, k, m, n):
        """Murty k-best; partition over row decisions only
        (each row: a column, or its own dummy column), so
        dummy-dummy permutations never duplicate a solution.
        Children inherit the parent's forbidden decisions."""
        import heapq
        pairs, total = solve_aug(aug)
        sols = [(pairs, total)]
        seen = {tuple(sorted(p for p in pairs if p[0] < m))}
        heap = []
        counter = itertools.count()
        big = 1e15

        def children(pairs, forbidden):
            ordered = sorted(p for p in pairs if p[0] < m)
            for t in range(len(ordered)):
                forced = ordered[:t]
                forb = forbidden + (ordered[t],)
                aug2 = aug.copy()
                for (i, j) in forb:
                    aug2[i, j] = big
                try:
                    p2, tot2 = solve_aug(aug2, forced)
                except Exception:
                    continue
                if tot2 >= big / 2:
                    continue
                key = tuple(sorted(p for p in p2
                                   if p[0] < m))
                if key in seen:
                    continue
                seen.add(key)
                heapq.heappush(
                    heap, (tot2, next(counter), p2, forb))

        children(pairs, ())
        while len(sols) < k and heap:
            tot, _, p, forb = heapq.heappop(heap)
            sols.append((p, tot))
            children(p, forb)
        return sols

    def asg_mat(asg):
        if not asg:
            return np.zeros((0, 2))
        return np.asarray(asg, dtype=float)

    def make_assign2d(name):
        def fn(it, a):
            need(name, a, 2, 2)
            asg, ur, uc, _tot = assign2d(name, a)[0]
            return multi_out(it, [asg_mat(asg), col(ur),
                                  col(uc)])
        return fn

    def b_assignkbest(it, a):
        need("assignkbest", a, 2, 4)
        k = 1
        if len(a) >= 3:
            k = int(scalar("assignkbest", a[2], "k",
                           positive=True))
        if len(a) >= 4:
            text("assignkbest", a[3], "algorithm",
                 ["jv", "munkres", "auction", "matchpair"])
        sols = assign2d("assignkbest", a[:2], kbest=k)
        asg_cell = CellArray([[asg_mat(s[0])] for s in sols])
        ur_cell = CellArray([[col(s[1])] for s in sols])
        uc_cell = CellArray([[col(s[2])] for s in sols])
        costs = col([s[3] for s in sols])
        return multi_out(it, [asg_cell, ur_cell, uc_cell,
                              costs])

    # ---------- S-D assignment (exact cover) ----------
    def sd_solutions(name, cost, k):
        if cost.ndim < 2:
            err(name, "costmatrix دست‌کم دوبعدی است")
        dims = cost.shape
        entities = [(d, i) for d in range(len(dims))
                    for i in range(1, dims[d])]
        if len(entities) > 20:
            err(name, "costmatrix برای حل دقیق بزرگ است "
                "(مرز D2)")
        tuples = []
        for idx in itertools.product(
                *[range(s) for s in dims]):
            if all(i == 0 for i in idx):
                continue
            c = float(cost[idx])
            if not math.isfinite(c):
                continue
            cover = frozenset((d, idx[d])
                              for d in range(len(dims))
                              if idx[d] > 0)
            tuples.append((idx, cover, c))
        full = frozenset(entities)
        by_entity = {e: [t for t in tuples if e in t[1]]
                     for e in entities}
        sols = []

        def rec(uncovered, chosen, total):
            if len(sols) >= 20000:
                return
            if not uncovered:
                sols.append((list(chosen), total))
                return
            e = min(uncovered)
            for idx, cover, c in by_entity[e]:
                if cover <= uncovered:
                    chosen.append(idx)
                    rec(uncovered - cover, chosen, total + c)
                    chosen.pop()

        rec(full, [], 0.0)
        if not sols:
            err(name, "تخصیص S-D شدنی نیست")
        sols.sort(key=lambda s: s[1])
        # distinct coverings only
        uniq, seen = [], set()
        for chosen, total in sols:
            key = tuple(sorted(chosen))
            if key in seen:
                continue
            seen.add(key)
            uniq.append((sorted(chosen), total))
            if len(uniq) >= k:
                break
        return uniq

    def sd_args(name, a, kpos):
        cost = mat(name, a[0], "costmatrix", ndim=None)
        rest = list(a[1:])
        k = 1
        if kpos and rest:
            k = int(scalar(name, rest.pop(0), "k",
                           positive=True))
        if rest:
            scalar(name, rest.pop(0), "desiredGap",
                   nonnegative=True)
        if rest:
            scalar(name, rest.pop(0), "maxIterations",
                   positive=True)
        if rest:
            text(name, rest.pop(0), "algorithm",
                 ["munkres", "jv", "auction"])
        if rest:
            err(name, "شمار ورودی نادرست است")
        return cost, k

    def b_assignsd(it, a):
        need("assignsd", a, 1, 4)
        cost, _k = sd_args("assignsd", a, kpos=False)
        chosen, total = sd_solutions("assignsd", cost, 1)[0]
        asg = np.asarray(chosen, dtype=float) + 1.0
        return multi_out(it, [asg,
                              np.array([[total]]),
                              np.array([[0.0]])])

    def b_assignkbestsd(it, a):
        need("assignkbestsd", a, 1, 5)
        cost, k = sd_args("assignkbestsd", a, kpos=True)
        sols = sd_solutions("assignkbestsd", cost, k)
        cell = CellArray(
            [[np.asarray(ch, dtype=float) + 1.0]
             for ch, _t in sols])
        return multi_out(it, [cell,
                              col([t for _c, t in sols]),
                              col([0.0] * len(sols))])

    # ---------- covariance fusion ----------
    def fuse_inputs(name, a, cross=False):
        need(name, a, 3 if cross else 2, 3 if cross else 2)
        x = mat(name, a[0], "trackState")
        n, m = x.shape
        p = mat(name, a[1], "trackCov", ndim=None)
        if p.ndim == 2:
            if n == 1 and p.size == m:
                p = p.reshape(1, 1, m)
            elif m != 1 or p.shape != (n, n):
                err(name, "trackCov باید N×N×M باشد")
            else:
                p = p.reshape(n, n, 1)
        if p.ndim != 3 or p.shape != (n, n, m):
            err(name, "trackCov باید N×N×M باشد")
        covs = []
        for i in range(m):
            c = (p[:, :, i] + p[:, :, i].T) / 2
            if np.linalg.eigvalsh(c).min() <= 0:
                err(name, "trackCov معین مثبت است")
            covs.append(c)
        return x, covs

    def simplex_opt(objective, m):
        """Minimise objective(w) over the simplex."""
        from scipy.optimize import minimize
        best = None
        starts = [np.full(m, 1.0 / m)]
        starts += [np.eye(m)[i] for i in range(m)]
        for s in starts:
            r = minimize(objective, s, method="SLSQP",
                         bounds=[(0.0, 1.0)] * m,
                         constraints=[{
                             "type": "eq",
                             "fun": lambda w: w.sum() - 1.0}])
            w = np.clip(r.x, 0.0, None)
            if w.sum() <= 0:
                continue
            w = w / w.sum()
            val = objective(w)
            if best is None or val < best[0]:
                best = (val, w)
        return best[1]

    def b_fusecovint(it, a):
        x, covs = fuse_inputs("fusecovint", a)
        n, m = x.shape
        if m == 1:
            return multi_out(it, [x.copy(), covs[0].copy()])
        invs = [np.linalg.inv(c) for c in covs]

        def fused(w):
            prec = sum(wi * iv for wi, iv in zip(w, invs))
            return np.linalg.inv(prec)

        def obj(w):
            sign, ld = np.linalg.slogdet(fused(w))
            return ld if sign > 0 else 1e18

        w = simplex_opt(obj, m)
        p = fused(w)
        state = p @ sum(wi * iv @ x[:, i]
                        for i, (wi, iv)
                        in enumerate(zip(w, invs)))
        return multi_out(it, [state.reshape(n, 1), p])

    def b_fusecovunion(it, a):
        # Covariance union: minimise det(P) over mean and P
        # subject to P >= Pi + (xi-mean)(xi-mean)' for all i,
        # so every individual mean/covariance is bounded.
        from scipy.optimize import minimize
        x, covs = fuse_inputs("fusecovunion", a)
        n, m = x.shape
        if m == 1:
            return multi_out(it, [x.copy(), covs[0].copy()])
        tril = [(i, j) for i in range(n)
                for j in range(i + 1)]

        def unpack(v):
            mean = v[:n]
            chol = np.zeros((n, n))
            for t, (i, j) in enumerate(tril):
                chol[i, j] = v[n + t]
            return mean, chol @ chol.T + 1e-12 * np.eye(n)

        def obj(v):
            _mean, p = unpack(v)
            sign, ld = np.linalg.slogdet(p)
            return ld if sign > 0 else 1e18

        def make_con(i):
            def con(v):
                mean, p = unpack(v)
                d = (x[:, i] - mean).reshape(n, 1)
                return np.linalg.eigvalsh(
                    p - covs[i] - d @ d.T).min()
            return {"type": "ineq", "fun": con}

        cons = [make_con(i) for i in range(m)]
        best = None
        starts = [x.mean(axis=1)] + [x[:, i]
                                     for i in range(m)]
        p0 = sum(covs) + np.eye(n)
        chol0 = np.linalg.cholesky(p0)
        tail = [chol0[i, j] for (i, j) in tril]
        for s in starts:
            v0 = np.concatenate([s, tail])
            r = minimize(obj, v0, method="SLSQP",
                         constraints=cons,
                         options={"maxiter": 500,
                                  "ftol": 1e-12})
            mean, p = unpack(r.x)
            feas = min(
                np.linalg.eigvalsh(
                    p - covs[i]
                    - np.outer(x[:, i] - mean,
                               x[:, i] - mean)).min()
                for i in range(m))
            if feas < 0:
                # repair: shift P up to restore the bound
                p = p + (-feas + 1e-10) * np.eye(n)
            val = np.linalg.slogdet(p)[1]
            if best is None or val < best[0]:
                best = (val, mean, p)
        # feasible fallback candidate: centroid mean and
        # P = sum of Pi + di di' bounds every track; never
        # return worse than it
        cmean = x.mean(axis=1)
        cp = np.zeros((n, n))
        for i in range(m):
            d = (x[:, i] - cmean).reshape(n, 1)
            cp += covs[i] + d @ d.T
        cval = np.linalg.slogdet(cp)[1]
        if best is None or cval < best[0]:
            best = (cval, cmean, cp)
        _val, mean, p = best
        return multi_out(it, [mean.reshape(n, 1), p])

    def b_fusexcov(it, a):
        need("fusexcov", a, 2, 3)
        x, covs = fuse_inputs("fusexcov", a[:2])
        n, m = x.shape
        if m == 1:
            return multi_out(it, [x.copy(), covs[0].copy()])
        cross = {}
        if len(a) == 3:
            c = mat("fusexcov", a[2], "crossCov", ndim=None)
            if c.ndim == 2 and c.shape == (n, n) and m == 2:
                cross[(0, 1)] = c
            elif c.ndim == 4 and c.shape == (n, n, m, m):
                for i in range(m):
                    for j in range(m):
                        if i != j:
                            cross[(i, j)] = c[:, :, i, j]
            else:
                err("fusexcov", "crossCov باید N×N (دو رد) "
                    "یا N×N×M×M باشد")
        state, p = x[:, 0].copy(), covs[0].copy()
        for i in range(1, m):
            pab = cross.get((0, i), np.zeros((n, n))) \
                if i == 1 else np.zeros((n, n))
            s = p + covs[i] - pab - pab.T
            gain = (p - pab) @ np.linalg.inv(s)
            state = state + gain @ (x[:, i] - state)
            p = p - gain @ (p - pab.T)
            p = (p + p.T) / 2
        return multi_out(it, [state.reshape(n, 1), p])

    # ---------- System-object constructors (structs) ----------
    def ctor(name, defaults, allowed, numeric=(),
             texts=None, vectors=()):
        texts = texts or {}

        def fn(it, a):
            opts = nv(name, a, allowed)
            d = {"FilterClass": name}
            d.update(defaults)
            for k, v in opts.items():
                if k in numeric:
                    d[k] = np.array([[scalar(name, v, k)]])
                elif k in texts:
                    d[k] = text(name, v, k, texts[k])
                elif k in vectors:
                    d[k] = mat(name, v, k)
                else:
                    d[k] = v
            return struct_of(d)
        return fn

    def b_trackhistorylogic(it, a):
        opts = nv("trackHistoryLogic", a,
                  ["ConfirmationThreshold",
                   "DeletionThreshold"])
        def thr(key, default):
            if key not in opts:
                return np.array([default], dtype=float)
            v = mat("trackHistoryLogic", opts[key], key)
            if v.size == 1:
                x = float(v.ravel()[0])
                return np.array([[x, x]])
            if v.size != 2:
                err("trackHistoryLogic",
                    f"{key} اسکالر یا [M N] است")
            return v.reshape(1, 2).astype(float)
        conf = thr("ConfirmationThreshold", [2, 3])
        dele = thr("DeletionThreshold", [6, 6])
        hist = int(max(conf[0, 1], dele[0, 1]))
        return struct_of({
            "FilterClass": "trackHistoryLogic",
            "ConfirmationThreshold": conf,
            "DeletionThreshold": dele,
            "History": np.zeros((1, hist))})

    def b_platform(it, a):
        need("platform", a, 1)
        scene = a[0]
        if not isinstance(scene, StructArray) or \
                scene.data[0][0].get("FilterClass") != \
                "trackingScenario":
            err("platform", "platform(scene,...) صحنهٔ "
                "trackingScenario می‌خواهد")
        opts = nv("platform", a[1:],
                  ["Trajectory", "Sensors", "PlatformID",
                   "ClassID", "Dimensions", "Signatures"])
        d = {"FilterClass": "Platform",
             "Sensors": CellArray([])}
        d.update(opts)
        return struct_of(d)

    def b_geotrajectory(it, a):
        if a and text_of(a[0]) is None:
            need("geoTrajectory", a, 1, 2)
            wp = mat("geoTrajectory", a[0], "waypoints")
            if wp.shape[1] != 3:
                err("geoTrajectory",
                    "waypoints ماتریس N×3 [lat lon alt] است")
            d = {"FilterClass": "geoTrajectory",
                 "Waypoints": wp}
            if len(a) == 2:
                d["TimeOfArrival"] = mat(
                    "geoTrajectory", a[1], "timeOfArrival")
            return struct_of(d)
        opts = nv("geoTrajectory", a,
                  ["Waypoints", "TimeOfArrival",
                   "Course", "GroundSpeed", "ClimbRate"])
        d = {"FilterClass": "geoTrajectory"}
        d.update(opts)
        return struct_of(d)

    def b_fusionradarsensor(it, a):
        need("fusionRadarSensor", a, 1)
        idx = scalar("fusionRadarSensor", a[0],
                     "sensorIndex", positive=True)
        opts = nv("fusionRadarSensor", a[1:],
                  ["UpdateRate", "MountingLocation",
                   "MountingAngles", "FieldOfView",
                   "ReferenceRange", "ReferenceRCS",
                   "DetectionProbability", "FalseAlarmRate",
                   "RangeLimits", "AzimuthResolution",
                   "ElevationResolution", "RangeResolution",
                   "HasRangeRate", "HasElevation",
                   "HasNoise", "HasFalseAlarms"])
        d = {"FilterClass": "fusionRadarSensor",
             "SensorIndex": np.array([[idx]])}
        d.update(opts)
        return struct_of(d)

    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("assignmunkres", make_assign2d("assignmunkres"),
        "assignments = assignmunkres(costmatrix,"
        "costofnonassignment)\nتخصیص بهینهٔ Munkres ردها "
        "به آشکارسازی‌ها.\nمثال: [a,u,v]=assignmunkres("
        "[0.1414 1.5563 2.0616;1.2728 0.1414 1.1180],0.2);"
        " s=a(2,2)", (-1, 3))
    reg("assignjv", make_assign2d("assignjv"),
        "assignments = assignjv(costmatrix,"
        "costofnonassignment)\nتخصیص بهینهٔ Jonker-Volgenant."
        "\nمثال: [a,u,v]=assignjv([4 1 3;2 0 5;3 2 2],10);"
        " s=a(1,2)", (-1, 3))
    reg("assignauction", make_assign2d("assignauction"),
        "assignments = assignauction(costmatrix,"
        "costofnonassignment)\nتخصیص Auction (اینجا بهینهٔ "
        "دقیق، D1).\nمثال: [a,u,v]=assignauction("
        "[4 1 3;2 0 5;3 2 2],10); s=a(2,2)", (-1, 3))
    reg("assignkbest", b_assignkbest,
        "[assignments,unassignedrows,unassignedcolumns,cost]"
        " = assignkbest(costmatrix,costofnonassignment,k)\n"
        "k تخصیص برتر Murty.\nمثال: [a,u,v,c]=assignkbest("
        "[10 5 8 9;7 Inf 20 Inf;Inf 21 Inf Inf;"
        "Inf 15 17 Inf;Inf Inf 16 22],100,5); s=c(1)",
        (-1, 4))
    reg("assignsd", b_assignsd,
        "[assignments,cost,solutionGap] = "
        "assignsd(costmatrix)\nتخصیص S-D با شاخص ساختگی ۱ "
        "(اینجا دقیق، D2).\nمثال: cm=zeros(3,3,3); "
        "cm(2,2,2)=1; cm(3,3,3)=2; cm(2,3,3)=9; "
        "cm(3,2,2)=9; [a,c,g]=assignsd(cm); s=c", (-1, 3))
    reg("assignkbestsd", b_assignkbestsd,
        "[assignments,cost,solutionGap] = "
        "assignkbestsd(costmatrix,k)\nk جواب برتر S-D.\n"
        "مثال: cm=9*ones(3,3,3); cm(1,1,1)=0; "
        "cm(2,2,2)=1; cm(3,3,3)=2; [a,c,g]="
        "assignkbestsd(cm,2); s=c(1)", (-1, 3))
    reg("fusecovint", b_fusecovint,
        "[fusedState,fusedCov] = fusecovint(trackState,"
        "trackCov)\nهمجوشی تقاطع کوواریانس.\nمثال: "
        "p=zeros(1,1,2); p(:,:,1)=1; p(:,:,2)=4; "
        "[x,fp]=fusecovint([0 2],p); s=x+1",
        (-1, 2))
    reg("fusecovunion", b_fusecovunion,
        "[fusedState,fusedCov] = fusecovunion(trackState,"
        "trackCov)\nهمجوشی اجتماع کوواریانس.\nمثال: "
        "x=[1 2 2;2 2 3;0 0 0]; p=zeros(3,3,3); "
        "p(:,:,1)=[10 5 0;5 10 0;0 0 1]; "
        "p(:,:,2)=[10 -5 0;-5 10 0;0 0 1]; "
        "p(:,:,3)=[12 9 0;9 12 0;0 0 1]; "
        "[f,fp]=fusecovunion(x,p); s=f(1)", (-1, 2))
    reg("fusexcov", b_fusexcov,
        "[fusedState,fusedCov] = fusexcov(trackState,"
        "trackCov,crossCov)\nهمجوشی با کوواریانس متقاطع.\n"
        "مثال: x=[0 2;0 0]; p=zeros(2,2,2); "
        "p(:,:,1)=eye(2); p(:,:,2)=eye(2); "
        "[f,fp]=fusexcov(x,p,zeros(2)); s=f(1)", (-1, 2))
    reg("staticDetectionFuser", ctor(
        "staticDetectionFuser", {},
        ["AssignmentThreshold", "StateFusion",
         "MeasurementFusion", "SensorConfigurations"],
        numeric=["AssignmentThreshold"],
        texts={"StateFusion": ["Cross", "Intersection",
                               "Union"]}),
        "fuser = staticDetectionFuser(Name,Value)\nهمجوشی "
        "ایستای آشکارسازی‌های همزمان (ساختار، D6).\nمثال: "
        "o=staticDetectionFuser('AssignmentThreshold',30);"
        " s=o.AssignmentThreshold")
    reg("trackFuser", ctor(
        "trackFuser",
        {"Assignment": "MatchPairs",
         "AssignmentThreshold": np.array([[30.0, np.inf]])},
        ["Assignment", "AssignmentThreshold",
         "CustomAssignmentFcn", "StateFusion",
         "SourceConfigurations"],
        texts={"Assignment": ["MatchPairs", "Munkres",
                              "Jonker-Volgenant", "Auction",
                              "Custom"],
               "StateFusion": ["Cross", "Intersection",
                               "Union"]},
        vectors=["AssignmentThreshold"]),
        "fuser = trackFuser(Name,Value)\nهمجوشی ردبه‌رد "
        "(ساختار، D6).\nمثال: o=trackFuser('Assignment',"
        "'Munkres'); s=o.AssignmentThreshold(1)")
    reg("fuserSourceConfiguration", ctor(
        "fuserSourceConfiguration", {},
        ["SourceIndex", "IsInitializingCentralTracks",
         "StateParameters", "TrackLogic"]),
        "config = fuserSourceConfiguration(Name,Value)\n"
        "پیکربندی منبع همجوشی رد (ساختار، D6).\nمثال: "
        "o=fuserSourceConfiguration('SourceIndex',1); s=1")
    reg("trackHistoryLogic", b_trackhistorylogic,
        "logic = trackHistoryLogic(Name,Value)\nمنطق تأیید "
        "و حذف تاریخچه‌ای.\nمثال: o=trackHistoryLogic("
        "'ConfirmationThreshold',[3 5],'DeletionThreshold',"
        "6); s=o.ConfirmationThreshold(1)")
    reg("trackScoreLogic", ctor(
        "trackScoreLogic",
        {"ConfirmationThreshold": np.array([[20.0]]),
         "DeletionThreshold": np.array([[-5.0]]),
         "Score": np.array([[0.0]]),
         "MaxScore": np.array([[0.0]])},
        ["ConfirmationThreshold", "DeletionThreshold"],
        numeric=["ConfirmationThreshold",
                 "DeletionThreshold"]),
        "logic = trackScoreLogic(Name,Value)\nمنطق تأیید و "
        "حذف امتیازی.\nمثال: o=trackScoreLogic("
        "'ConfirmationThreshold',25); "
        "s=o.ConfirmationThreshold")
    reg("trackAssignmentMetrics", ctor(
        "trackAssignmentMetrics",
        {"AssignmentThreshold": np.array([[1.0]]),
         "DivergenceThreshold": np.array([[2.0]]),
         "DistanceFunctionFormat": "built-in",
         "MotionModel": "constvel",
         "MaxUnreportedPeriod": np.array([[0.0]])},
        ["AssignmentThreshold", "DivergenceThreshold",
         "AssignmentDistance", "DivergenceDistance",
         "DistanceFunctionFormat", "MotionModel",
         "MaxUnreportedPeriod"],
        numeric=["AssignmentThreshold",
                 "DivergenceThreshold",
                 "MaxUnreportedPeriod"],
        texts={"AssignmentDistance":
               ["posnees", "velnees", "posabserr",
                "velabserr"],
               "DivergenceDistance":
               ["posnees", "velnees", "posabserr",
                "velabserr"],
               "DistanceFunctionFormat":
               ["built-in", "custom"],
               "MotionModel": ["constvel", "constacc",
                               "constturn", "singer"]}),
        "metrics = trackAssignmentMetrics(Name,Value)\n"
        "متریک برقراری و نگهداری و حذف رد (ساختار، D6).\n"
        "مثال: o=trackAssignmentMetrics("
        "'AssignmentThreshold',5); s=o.AssignmentThreshold")
    reg("trackErrorMetrics", ctor(
        "trackErrorMetrics",
        {"ErrorFunctionFormat": "built-in",
         "MotionModel": "constvel"},
        ["ErrorFunctionFormat", "MotionModel"],
        texts={"ErrorFunctionFormat": ["built-in",
                                       "custom"],
               "MotionModel": ["constvel", "constacc",
                               "constturn", "singer"]}),
        "metrics = trackErrorMetrics(Name,Value)\nمتریک "
        "خطا و NEES رد (ساختار، D6).\nمثال: "
        "o=trackErrorMetrics(); s=1")
    reg("trackOSPAMetric", ctor(
        "trackOSPAMetric",
        {"LabelingError": np.array([[0.0]])},
        ["CutoffDistance", "Order", "LabelingError",
         "Distance", "MotionModel"],
        numeric=["CutoffDistance", "Order",
                 "LabelingError"],
        texts={"Distance": ["posnees", "velnees",
                            "posabserr", "velabserr",
                            "custom"],
               "MotionModel": ["constvel", "constacc",
                               "constturn", "singer"]}),
        "metric = trackOSPAMetric(Name,Value)\nمتریک OSPA "
        "(ساختار، D6).\nمثال: o=trackOSPAMetric('Distance',"
        "'posabserr','CutoffDistance',1,'LabelingError',"
        "0.25); s=o.CutoffDistance")
    reg("trackGOSPAMetric", ctor(
        "trackGOSPAMetric",
        {"SwitchingPenalty": np.array([[0.0]])},
        ["CutoffDistance", "Order", "Alpha",
         "SwitchingPenalty", "Distance", "MotionModel"],
        numeric=["CutoffDistance", "Order", "Alpha",
                 "SwitchingPenalty"],
        texts={"Distance": ["posnees", "velnees",
                            "posabserr", "velabserr",
                            "custom"],
               "MotionModel": ["constvel", "constacc",
                               "constturn", "singer"]}),
        "metric = trackGOSPAMetric(Name,Value)\nمتریک "
        "GOSPA (ساختار، D6).\nمثال: o=trackGOSPAMetric("
        "'CutoffDistance',5); s=o.CutoffDistance")
    reg("trackingScenario", ctor(
        "trackingScenario",
        {"IsEarthCentered": np.array([[0.0]]),
         "StopTime": np.array([[np.inf]]),
         "UpdateRate": np.array([[10.0]]),
         "SimulationTime": np.array([[0.0]])},
        ["IsEarthCentered", "StopTime", "UpdateRate"],
        numeric=["IsEarthCentered", "StopTime",
                 "UpdateRate"]),
        "scene = trackingScenario(Name,Value)\nصحنهٔ "
        "ردیابی (ساختار، D8).\nمثال: o=trackingScenario("
        "'UpdateRate',10); s=o.UpdateRate")
    reg("platform", b_platform,
        "plat = platform(scene,Name,Value)\nسکوی صحنهٔ "
        "ردیابی (صحنه را تغییر نمی‌دهد، D8).\nمثال: "
        "scene=trackingScenario(); o=platform(scene); s=1")
    reg("kinematicTrajectory", ctor(
        "kinematicTrajectory", {},
        ["Position", "Velocity", "Acceleration",
         "AngularVelocity", "Orientation"],
        vectors=["Position", "Velocity", "Acceleration",
                 "AngularVelocity", "Orientation"]),
        "traj = kinematicTrajectory(Name,Value)\nمسیر "
        "سینماتیکی سکو (ساختار، D8).\nمثال: "
        "o=kinematicTrajectory('Position',[0 0 0],"
        "'Velocity',[1 0 0]); s=o.Velocity(1)")
    reg("geoTrajectory", b_geotrajectory,
        "traj = geoTrajectory(waypoints,timeOfArrival)\n"
        "مسیر ژئودتیک سکو (ساختار، D8).\nمثال: "
        "o=geoTrajectory([-12.338 -71.349 10600;"
        "42.390 -71.349 0],[0 36000]); s=o.Waypoints(1,3)")
    reg("fusionRadarSensor", b_fusionradarsensor,
        "sensor = fusionRadarSensor(sensorIndex,Name,Value)"
        "\nحسگر راداری همجوشی (ساختار، D8).\nمثال: "
        "o=fusionRadarSensor(1,'UpdateRate',10); "
        "s=o.SensorIndex")
    reg("theaterPlot", ctor(
        "theaterPlot", {},
        ["XLim", "YLim", "ZLim"],
        vectors=["XLim", "YLim", "ZLim"]),
        "tp = theaterPlot(Name,Value)\nنمایش صحنهٔ ردیابی "
        "(ساختار، بی‌رندر D8).\nمثال: o=theaterPlot("
        "'XLim',[-10 10],'YLim',[-10 10],'ZLim',[-10 10]);"
        " s=o.XLim(2)")
    return S
