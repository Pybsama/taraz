# -*- coding: utf-8 -*-
"""گام ۷۰۹ — سازگاری Sensor Fusion and Tracking Toolbox:
نقص‌های D1 تا D8 گام ۷۰۶ (fuzz706-fa.md). ثبت با glob
خودکار ext_compat*.py پس از ext_fuzz706؛ mr.py دست
نخورد. ۸ نام تازهٔ مستند (checkConfirmation و
checkDeletion و hit و miss و output و pose و plotTrack و
trackPlotter؛ غیبت هر ۸ پیش از ساخت در برابر
mr.BUILTINS با جمع کل ۵۵۹۶ راستی‌آزمایی شد) و override
نام‌های موجود. قراردادها از صفحات رسمی MathWorks:
assignmunkres خروجی uint32 و L×2 و P×1
(https://www.mathworks.com/help/releases/R2022a/fusion/ref/assignmunkres.html)؛
assignsd با desiredGap و maxIterations و algorithm و
solutionGap و assignments از نوع uint32 در مثال رسمی
(https://www.mathworks.com/help/fusion/ref/assignsd.html)؛
fusexcov با crossCovFactor اسکالر، نه ماتریس
(https://www.mathworks.com/help/fusion/ref/fusexcov.html)؛
trackFuser با StateFusion پیش‌فرض Cross و
StateFusionParameters تهی و معیار Intersection از نوع
det یا trace؛ trackHistoryLogic با init و hit و miss و
output و checkConfirmation و checkDeletion و تاریخچهٔ
تازه‌ترین‌نخست (مثال رسمی [1 0 0] پس از init و
[1 1 0] پس از hit)؛ trackScoreLogic با init و Score
برابر log(pd*beta*volume/pfa) از دو عدد مستند 11.6699
و 4.6444؛ trackingScenario با UpdateRate پیش‌فرض 10 و
StopTime برابر Inf و InitialAdvance پیش‌فرض Zero و
platform که سکو را به Platforms می‌افزاید و advance که
نخستین فراخوان با Zero در زمان ۰ می‌ماند.
حدس‌های برچسب‌خورده: ترتیب شکست تساوی واژگانی (D1)،
معیار پیش‌فرض fusecovint برابر det (D4)، فرمول
crossCovFactor و پیش‌فرض آن (D5)، فرمول hit و miss
امتیازی و پیش‌فرض pd و pfa (D6)، پیش‌فرض‌های
trackGOSPAMetric از صفحهٔ بلوک سیمولینک (D7)،
درون‌یابی خطی geoTrajectory و pose سکوی جنبشی (D8).
D1 نیمه‌بسته: assignauction حراج واقعی Bertsekas با
epsilon-scaling است و پاسخش با بهینهٔ دقیق سنجیده و در
صورت نیاز اصلاح می‌شود؛ munkres و jv شکست تساوی
واژگانی قطعی دارند؛ ترتیب تساوی متلب زنده وریفای نشده
و سنجاقش ماند.
D2 بسته: assignsd و assignkbestsd پوشش دقیق MILP
(HiGHS از SciPy موجود) است، سقف ۲۰ موجودیت برداشته
شد و solutionGap شکاف واقعی حل‌گر است؛ آسایش لاگرانژی
متلب ساخته نشد و پاسخ ما بهینهٔ دقیق است.
D3 بسته: خروجی‌های تخصیص uint32 و تهی‌ها ۰×۰ است
(کاتالوگ D3؛ وریفای زنده نیست و سنجاق مانده در تست
۷۰۹ است).
D4 نیمه‌بسته: fusecovint آرگومان معیار det یا trace
می‌گیرد؛ پیش‌فرض det حدس برچسب‌خورده و سنجاق trace
ماند؛ fusecovunion همان SLSQP چندآغازهٔ ۷۰۶ است.
D5 بسته: fusexcov برای بیش از دو رد GLS مشترک با
کوواریانس متقاطع کامل است و صورت اسکالر مستند
crossCovFactor افزوده شد؛ فرمول عامل حدس است.
D6 نیمه‌بسته: روش‌های منطق رد init و hit و miss و
output و checkConfirmation و checkDeletion با جهش
درونی ساختار کار می‌کنند؛ فراخوان گام obj(...) و
detect حسگری مرز موتور و سنجاق‌اند.
D7 نیمه‌بسته: پیش‌فرض‌های وریفای‌شده افزوده شد
(InitialAdvance و Platforms و StateFusion و
StateFusionParameters و پیش‌فرض‌های بلوک GOSPA)؛
CutoffDistance پیش‌فرض trackOSPAMetric وریفای نشد و
غایب ماند و سنجاقش ماند.
D8 نیمه‌بسته: platform صحنه را تغییر می‌دهد و
Platforms نگه داشته می‌شود و advance و restart و
pose و lookupPose مسیرها و trackPlotter و plotTrack
ساختاری کار می‌کنند؛ آشکارسازی حسگر و رندر نیست.
"""
import itertools
import math


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "Sensor Fusion and Tracking Toolbox"
    ORIG = dict(_mr.BUILTINS)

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
            for cand in allowed:
                if t.lower() == cand.lower():
                    return cand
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

    def fields_of(v):
        if isinstance(v, StructArray) and v.data \
                and v.data[0]:
            return v.data[0][0]
        return None

    def fclass(v):
        d = fields_of(v)
        return d.get("FilterClass") if d else None

    def u32(rows, ncols):
        rows = [list(r) for r in rows]
        if not rows:
            return np.zeros((0, 0), dtype=np.uint32)
        return np.asarray(rows, dtype=np.uint32)

    def u32col(vals):
        vals = list(vals)
        if not vals:
            return np.zeros((0, 0), dtype=np.uint32)
        return np.asarray(vals, dtype=np.uint32).reshape(-1, 1)

    # ---------- D1/D3: 2-D assignment ----------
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

    def augmented(cost, rcost, ccost):
        m, n = cost.shape
        finite = [abs(float(x)) for x in cost.ravel()
                  if math.isfinite(x)]
        finite += [abs(float(x)) for x in rcost]
        finite += [abs(float(x)) for x in ccost]
        cmax = max(finite) if finite else 0.0
        # penalty: any forbidden use beats every feasible
        # total, so the optimum never uses a forbidden cell
        big = (m + n + 2) * (cmax + 1.0)
        aug = np.full((m + n, n + m), big)
        aug[:m, :n] = np.where(np.isfinite(cost), cost, big)
        for i in range(m):
            aug[i, n + i] = rcost[i]
        for j in range(n):
            aug[m + j, j] = ccost[j]
        aug[m:, n:] = 0.0
        return aug, big

    def solve_aug(aug, forced=()):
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
            for a_, b_ in zip(ri, ci):
                pairs.append((rows[a_], cols[b_]))
                total += float(sub[a_, b_])
        return pairs, total

    def lex_optimum(aug, m, n):
        """Optimal pairs with lexicographically smallest
        row decisions (real columns ascending, dummy last);
        deterministic tie-breaking, labelled guess vs
        MATLAB.  Bounded: caller caps the size."""
        _pairs, optimum = solve_aug(aug)
        tol = 1e-9 * max(1.0, abs(optimum))
        forced = []
        used = set()
        for i in range(m):
            cands = [j for j in range(n) if j not in used]
            cands.append(n + i)  # own dummy = unassigned
            for j in cands:
                if j in used:
                    continue
                trial = forced + [(i, j)]
                _p, tot = solve_aug(aug, trial)
                if tot <= optimum + tol:
                    forced = trial
                    used.add(j)
                    break
        pairs, total = solve_aug(aug, forced)
        return pairs, total

    def auction_pairs(aug, m, n):
        """Bertsekas forward auction with epsilon scaling
        on benefits = -cost.  Returns augmented pairs or
        None if the bid cap is hit (caller polishes)."""
        size = aug.shape[0]
        if size == 0:
            return []
        benefit = -aug
        prices = np.zeros(size)
        scale = max(1.0, float(np.abs(aug).max()))
        eps = scale / 4.0
        eps_final = 1e-10 * scale / max(1, size)
        assign = [-1] * size
        owner = [-1] * size
        while True:
            # unassign persons violating eps-CS at new eps
            for i in range(size):
                if assign[i] >= 0:
                    vals = benefit[i] - prices
                    if vals[assign[i]] < vals.max() - eps:
                        owner[assign[i]] = -1
                        assign[i] = -1
            bids = 0
            queue = [i for i in range(size) if assign[i] < 0]
            while queue:
                i = queue.pop(0)
                if assign[i] >= 0:
                    continue
                bids += 1
                if bids > 200 * size * size + 1000:
                    return None
                vals = benefit[i] - prices
                j = int(np.argmax(vals))
                rest = np.delete(vals, j)
                second = float(rest.max()) if rest.size \
                    else float(vals[j])
                prices[j] += float(vals[j]) - second + eps
                if owner[j] >= 0:
                    assign[owner[j]] = -1
                    queue.append(owner[j])
                owner[j] = i
                assign[i] = j
            if eps <= eps_final:
                break
            eps = max(eps_final, eps / 4.0)
        return [(i, assign[i]) for i in range(size)]

    def assign2d(name, a, kbest=1, method="exact"):
        need(name, a, 2)
        cost = mat(name, a[0], "costmatrix")
        m, n = cost.shape
        rcost, ccost = nonassign(name, a[1], m, n)
        if np.any(~np.isfinite(rcost)) or \
                np.any(~np.isfinite(ccost)):
            err(name, "costofnonassignment متناهی است")
        aug, big = augmented(cost, rcost, ccost)
        if kbest > 1 or method == "kbest":
            sols = murty(aug, kbest, m, n)
        elif method == "auction":
            pairs = auction_pairs(aug, m, n)
            exact_pairs, exact_total = (
                lex_optimum(aug, m, n)
                if aug.shape[0] <= 40 else solve_aug(aug))
            if pairs is None or sum(
                    float(aug[i, j]) for i, j in pairs) \
                    > exact_total + 1e-7 * max(
                        1.0, abs(exact_total)):
                pairs = exact_pairs  # labelled polish
            sols = [(pairs, sum(float(aug[i, j])
                                 for i, j in pairs))]
        else:
            sols = [lex_optimum(aug, m, n)
                    if aug.shape[0] <= 40
                    else solve_aug(aug)]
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
            tot = sum(float(cost[i - 1, j - 1])
                      for i, j in asg)
            tot += sum(float(rcost[i - 1]) for i in ur)
            tot += sum(float(ccost[j - 1]) for j in uc)
            out.append((asg, ur, uc, tot))
        if kbest > 1:
            out.sort(key=lambda s: (round(s[3], 9), s[0]))
        return out

    def murty(aug, k, m, n):
        import heapq
        pairs, total = solve_aug(aug)
        sols = [(pairs, total)]
        seen = {tuple(sorted(p for p in pairs if p[0] < m))}
        heap = []
        counter = itertools.count()
        big = float(np.abs(aug).max()) * 4 + 1e12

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

    def make_assign2d(name, method):
        def fn(it, a):
            need(name, a, 2, 2)
            asg, ur, uc, _tot = assign2d(
                name, a, method=method)[0]
            return multi_out(it, [u32(asg, 2), u32col(ur),
                                  u32col(uc)])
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
        asg_cell = CellArray(
            [[u32(s[0], 2)] for s in sols])
        ur_cell = CellArray([[u32col(s[1])] for s in sols])
        uc_cell = CellArray([[u32col(s[2])] for s in sols])
        costs = np.asarray([s[3] for s in sols],
                           dtype=float).reshape(-1, 1)
        return multi_out(it, [asg_cell, ur_cell, uc_cell,
                              costs])

    # ---------- D2: S-D assignment, exact MILP cover ----
    def sd_solutions(name, cost, k):
        if cost.ndim < 2:
            err(name, "costmatrix دست‌کم دوبعدی است")
        dims = cost.shape
        entities = [(d, i) for d in range(len(dims))
                    for i in range(1, dims[d])]
        tuples = []
        for idx in itertools.product(
                *[range(s) for s in dims]):
            if all(i == 0 for i in idx):
                continue
            c = float(cost[idx])
            if not math.isfinite(c):
                continue
            cover = [(d, idx[d]) for d in range(len(dims))
                     if idx[d] > 0]
            tuples.append((idx, cover, c))
        if len(tuples) > 200000:
            err(name, "costmatrix برای حل دقیق بزرگ است "
                "(مرز D2)")
        if not entities:
            return [([], 0.0, 0.0)]
        if not tuples:
            err(name, "تخصیص S-D شدنی نیست")
        from scipy.optimize import (Bounds, LinearConstraint,
                                    milp)
        from scipy import sparse
        ei = {e: t for t, e in enumerate(entities)}
        rows, cols = [], []
        for j, (_idx, cover, _c) in enumerate(tuples):
            for e in cover:
                rows.append(ei[e])
                cols.append(j)
        cover_mat = sparse.csr_matrix(
            (np.ones(len(rows)), (rows, cols)),
            shape=(len(entities), len(tuples)))
        costs = np.asarray([t[2] for t in tuples])
        cuts = []  # no-good cuts for k-best
        sols = []
        for _round in range(k):
            mats = [cover_mat]
            lo = [np.ones(len(entities))]
            hi = [np.ones(len(entities))]
            for cut in cuts:
                crow = sparse.csr_matrix(
                    (np.ones(len(cut)),
                     (np.zeros(len(cut), dtype=int),
                      np.asarray(cut))),
                    shape=(1, len(tuples)))
                mats.append(crow)
                lo.append(np.array([-np.inf]))
                hi.append(np.array([len(cut) - 1.0]))
            a_mat = sparse.vstack(mats).tocsr()
            res = milp(
                c=costs,
                integrality=np.ones(len(tuples)),
                bounds=Bounds(0, 1),
                constraints=LinearConstraint(
                    a_mat, np.concatenate(lo),
                    np.concatenate(hi)))
            if res.x is None or not res.success:
                if sols:
                    break
                err(name, "تخصیص S-D شدنی نیست")
            chosen = [j for j in range(len(tuples))
                      if res.x[j] > 0.5]
            total = float(sum(tuples[j][2] for j in chosen))
            gap = float(getattr(res, "mip_gap", 0.0) or 0.0)
            sols.append((sorted(tuples[j][0]
                                for j in chosen),
                         total, gap))
            cuts.append(chosen)
        return sols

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
        chosen, total, gap = sd_solutions(
            "assignsd", cost, 1)[0]
        asg = u32([tuple(v + 1 for v in idx)
                   for idx in chosen], cost.ndim)
        return multi_out(it, [asg, np.array([[total]]),
                              np.array([[gap]])])

    def b_assignkbestsd(it, a):
        need("assignkbestsd", a, 1, 5)
        cost, k = sd_args("assignkbestsd", a, kpos=True)
        sols = sd_solutions("assignkbestsd", cost, k)
        cell = CellArray(
            [[u32([tuple(v + 1 for v in idx)
                   for idx in ch], cost.ndim)]
             for ch, _t, _g in sols])
        return multi_out(it, [
            cell,
            np.asarray([t for _c, t, _g in sols],
                       dtype=float).reshape(-1, 1),
            np.asarray([g for _c, _t, g in sols],
                       dtype=float).reshape(-1, 1)])

    # ---------- D4/D5: covariance fusion ----------
    def fuse_inputs(name, a):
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
        from scipy.optimize import minimize, minimize_scalar
        if m == 2:
            r = minimize_scalar(
                lambda w: objective(np.array([w, 1.0 - w])),
                bounds=(0.0, 1.0), method="bounded",
                options={"xatol": 1e-14})
            return np.array([r.x, 1.0 - r.x])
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
        need("fusecovint", a, 2, 3)
        criterion = "det"  # labelled guess (D4)
        if len(a) == 3:
            criterion = text("fusecovint", a[2],
                             "criterion", ["det", "trace"])
        x, covs = fuse_inputs("fusecovint", a[:2])
        n, m = x.shape
        if m == 1:
            return multi_out(it, [x.copy(), covs[0].copy()])
        invs = [np.linalg.inv(c) for c in covs]

        def fused(w):
            prec = sum(wi * iv for wi, iv in zip(w, invs))
            return np.linalg.inv(prec)

        def obj(w):
            p = fused(w)
            if criterion == "trace":
                return float(np.trace(p))
            sign, ld = np.linalg.slogdet(p)
            return ld if sign > 0 else 1e18

        w = simplex_opt(obj, m)
        p = fused(w)
        state = p @ sum(wi * iv @ x[:, i]
                        for i, (wi, iv)
                        in enumerate(zip(w, invs)))
        return multi_out(it, [state.reshape(n, 1), p])

    def sqrtm_psd(c):
        vals, vecs = np.linalg.eigh((c + c.T) / 2)
        return (vecs * np.sqrt(np.clip(vals, 0, None))) \
            @ vecs.T

    def b_fusexcov(it, a):
        need("fusexcov", a, 2, 3)
        x, covs = fuse_inputs("fusexcov", a[:2])
        n, m = x.shape
        if m == 1:
            return multi_out(it, [x.copy(), covs[0].copy()])
        cross = {}
        if len(a) == 3 and text_of(a[2]) is None:
            c = mat("fusexcov", a[2], "crossCov", ndim=None)
            if c.size == 1:
                # documented scalar crossCovFactor;
                # formula labelled guess (D5)
                factor = float(c.ravel()[0])
                if not 0.0 <= factor <= 1.0:
                    err("fusexcov",
                        "crossCovFactor در [0,1] است")
                roots = [sqrtm_psd(cov) for cov in covs]
                for i in range(m):
                    for j in range(m):
                        if i != j:
                            cross[(i, j)] = factor \
                                * roots[i] @ roots[j]
            elif c.ndim == 2 and c.shape == (n, n) \
                    and m == 2:
                cross[(0, 1)] = c
                cross[(1, 0)] = c.T
            elif c.ndim == 4 and c.shape == (n, n, m, m):
                for i in range(m):
                    for j in range(m):
                        if i != j:
                            cross[(i, j)] = c[:, :, i, j]
            else:
                err("fusexcov", "crossCovFactor اسکالر یا "
                    "crossCov ماتریسی N×N (دو رد) یا "
                    "N×N×M×M است")
        elif len(a) == 3:
            err("fusexcov", "crossCovFactor اسکالر است")
        # joint GLS over all tracks (D5): Sigma blocks
        sigma = np.zeros((n * m, n * m))
        for i in range(m):
            for j in range(m):
                block = covs[i] if i == j else cross.get(
                    (i, j), np.zeros((n, n)))
                sigma[i * n:(i + 1) * n,
                      j * n:(j + 1) * n] = block
        sigma = (sigma + sigma.T) / 2
        if np.linalg.eigvalsh(sigma).min() <= 0:
            err("fusexcov", "کوواریانس مشترک معین مثبت نیست")
        h_mat = np.vstack([np.eye(n)] * m)
        prec = h_mat.T @ np.linalg.solve(sigma, h_mat)
        p = np.linalg.inv(prec)
        p = (p + p.T) / 2
        state = p @ h_mat.T @ np.linalg.solve(
            sigma, x.T.ravel())
        return multi_out(it, [state.reshape(n, 1), p])

    # ---------- D6: track logic methods ----------
    def logic_of(name, v):
        d = fields_of(v)
        if d is None or d.get("FilterClass") not in (
                "trackHistoryLogic", "trackScoreLogic"):
            err(name, "شیء trackHistoryLogic یا "
                "trackScoreLogic لازم است")
        return d

    def hist_shift(d, value):
        hist = np.asarray(d["History"], dtype=float).copy()
        hist[0, 1:] = hist[0, :-1]
        hist[0, 0] = value
        d["History"] = hist

    def score_bump(d, delta):
        score = float(np.asarray(d["Score"]).ravel()[0]) \
            + delta
        d["Score"] = np.array([[score]])
        d["MaxScore"] = np.array([[max(
            score,
            float(np.asarray(d["MaxScore"]).ravel()[0]))]])

    def b_init(it, a):
        if not a or fclass(a[0]) not in (
                "trackHistoryLogic", "trackScoreLogic"):
            return ORIG["init"](it, a)
        d = logic_of("init", a[0])
        if d["FilterClass"] == "trackHistoryLogic":
            need("init", a, 1, 1)
            hist_shift(d, 1.0)
        else:
            need("init", a, 3, 5)
            volume = scalar("init", a[1], "volume",
                            nonnegative=True)
            beta = scalar("init", a[2], "beta",
                          nonnegative=True)
            pd = scalar("init", a[3], "pd",
                        nonnegative=True) \
                if len(a) >= 4 else 0.9
            pfa = scalar("init", a[4], "pfa",
                         positive=True) \
                if len(a) >= 5 else 1e-6
            if pd <= 0 or beta <= 0 or volume <= 0:
                err("init", "volume و beta و pd مثبت است")
            # witnessed by two documented numbers:
            # log(0.9*0.1*1.3/1e-6) = 11.6699
            score = math.log(pd * beta * volume / pfa)
            d["Score"] = np.array([[score]])
            d["MaxScore"] = np.array([[score]])
        return a[0]

    def b_hit(it, a):
        need("hit", a, 1, 5)
        d = logic_of("hit", a[0])
        if d["FilterClass"] == "trackHistoryLogic":
            need("hit", a, 1, 1)
            hist_shift(d, 1.0)
        else:
            need("hit", a, 3, 5)
            volume = scalar("hit", a[1], "volume",
                            positive=True)
            like = mat("hit", a[2], "likelihood").ravel()
            if np.any(like <= 0):
                err("hit", "likelihood مثبت است")
            pd = scalar("hit", a[3], "pd",
                        nonnegative=True) \
                if len(a) >= 4 else 0.9
            pfa = scalar("hit", a[4], "pfa",
                         positive=True) \
                if len(a) >= 5 else 1e-6
            # labelled guess (D6); defaults pd/pfa too
            score_bump(d, float(np.sum(np.log(
                pd * like * volume / pfa))))
        return a[0]

    def b_miss(it, a):
        need("miss", a, 1, 2)
        d = logic_of("miss", a[0])
        if d["FilterClass"] == "trackHistoryLogic":
            need("miss", a, 1, 1)
            hist_shift(d, 0.0)
        else:
            pd = scalar("miss", a[1], "pd",
                        nonnegative=True) \
                if len(a) >= 2 else 0.9
            if not 0 <= pd < 1:
                err("miss", "pd در [0,1) است")
            score_bump(d, math.log(1.0 - pd))  # guess D6
        return a[0]

    def b_output(it, a):
        need("output", a, 1, 1)
        d = logic_of("output", a[0])
        if d["FilterClass"] == "trackHistoryLogic":
            return np.asarray(d["History"], dtype=float)
        return np.array([[
            float(np.asarray(d["Score"]).ravel()[0]),
            float(np.asarray(d["MaxScore"]).ravel()[0])]])

    def b_check_confirmation(it, a):
        need("checkConfirmation", a, 1, 1)
        d = logic_of("checkConfirmation", a[0])
        if d["FilterClass"] == "trackHistoryLogic":
            mc, nc = np.asarray(
                d["ConfirmationThreshold"],
                dtype=float).ravel()[:2]
            hist = np.asarray(d["History"],
                              dtype=float).ravel()
            hits = float(np.sum(hist[:int(nc)] > 0))
            return np.array([[1.0 if hits >= mc else 0.0]])
        score = float(np.asarray(d["Score"]).ravel()[0])
        thr = float(np.asarray(
            d["ConfirmationThreshold"]).ravel()[0])
        return np.array([[1.0 if score >= thr else 0.0]])

    def b_check_deletion(it, a):
        need("checkDeletion", a, 1, 3)
        d = logic_of("checkDeletion", a[0])
        if d["FilterClass"] == "trackScoreLogic":
            need("checkDeletion", a, 1, 1)
            score = float(np.asarray(d["Score"]).ravel()[0])
            top = float(np.asarray(
                d["MaxScore"]).ravel()[0])
            thr = float(np.asarray(
                d["DeletionThreshold"]).ravel()[0])
            return np.array(
                [[1.0 if score - top <= thr else 0.0]])
        md, nd = np.asarray(d["DeletionThreshold"],
                            dtype=float).ravel()[:2]
        hist = np.asarray(d["History"], dtype=float).ravel()
        misses = float(np.sum(hist[:int(nd)] <= 0))
        flag = misses >= md
        if len(a) >= 3:
            tentative = scalar("checkDeletion", a[1],
                               "tentativeTrack") != 0
            age = scalar("checkDeletion", a[2], "age",
                         nonnegative=True)
            if tentative:
                mc, nc = np.asarray(
                    d["ConfirmationThreshold"],
                    dtype=float).ravel()[:2]
                hits = float(np.sum(hist[:int(nc)] > 0))
                # labelled guess: cannot confirm in window
                if hits + max(0.0, nc - age) < mc:
                    flag = True
        return np.array([[1.0 if flag else 0.0]])

    # ---------- D7: verified constructor defaults -------
    def ctor(name, defaults, allowed, numeric=(),
             texts=None, vectors=()):
        texts = texts or {}

        def fn(it, a):
            opts = nv(name, a, allowed)
            d = {"FilterClass": name}
            for k, v in defaults.items():
                d[k] = v.copy() if hasattr(v, "copy") else v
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

    # CutoffDistance default unverified: absent (D7 pin).
    # Order/Alpha/Distance defaults from the official
    # Simulink block page, labelled inference for the
    # System object.
    b_trackgospa = ctor(
        "trackGOSPAMetric",
        {"Order": np.array([[2.0]]),
         "Alpha": np.array([[2.0]]),
         "SwitchingPenalty": np.array([[0.0]]),
         "Distance": "posnees"},
        ["CutoffDistance", "Order", "Alpha",
         "SwitchingPenalty", "Distance", "MotionModel",
         "HasAssignmentInput"],
        numeric=["CutoffDistance", "Order", "Alpha",
                 "SwitchingPenalty"],
        texts={"Distance": ["posnees", "velnees",
                            "posabserr", "velabserr",
                            "custom"],
               "MotionModel": ["constvel", "constacc",
                               "constturn", "singer"]})

    b_trackospa = ctor(
        "trackOSPAMetric",
        {"LabelingError": np.array([[0.0]])},
        ["CutoffDistance", "Order", "LabelingError",
         "Distance", "MotionModel", "HasAssignmentInput"],
        numeric=["CutoffDistance", "Order",
                 "LabelingError"],
        texts={"Distance": ["posnees", "velnees",
                            "posabserr", "velabserr",
                            "custom"],
               "MotionModel": ["constvel", "constacc",
                               "constturn", "singer"]})

    def b_trackfuser(it, a):
        opts = nv("trackFuser", a,
                  ["Assignment", "AssignmentThreshold",
                   "CustomAssignmentFcn", "StateFusion",
                   "StateFusionParameters",
                   "CustomStateFusionFcn",
                   "SourceConfigurations", "FuseCoasted"])
        d = {"FilterClass": "trackFuser",
             "Assignment": "MatchPairs",
             "AssignmentThreshold":
                 np.array([[30.0, np.inf]]),
             # documented defaults (trackFuser page)
             "StateFusion": "Cross",
             "StateFusionParameters": np.zeros((0, 0))}
        for k, v in opts.items():
            if k == "Assignment":
                d[k] = text("trackFuser", v, k,
                            ["MatchPairs", "Munkres",
                             "Jonker-Volgenant", "Auction",
                             "Custom"])
            elif k == "StateFusion":
                d[k] = text("trackFuser", v, k,
                            ["Cross", "Intersection",
                             "Custom"])
            elif k == "AssignmentThreshold":
                d[k] = mat("trackFuser", v, k)
            else:
                d[k] = v
        return struct_of(d)

    # ---------- D8: scenario, platform, trajectories ----
    def b_tracking_scenario(it, a):
        opts = nv("trackingScenario", a,
                  ["IsEarthCentered", "StopTime",
                   "UpdateRate", "InitialAdvance"])
        d = {"FilterClass": "trackingScenario",
             "IsEarthCentered": np.array([[0.0]]),
             "StopTime": np.array([[np.inf]]),
             "UpdateRate": np.array([[10.0]]),
             "InitialAdvance": "Zero",
             "SimulationTime": np.array([[0.0]]),
             "Platforms": CellArray([]),
             "Started709": np.array([[0.0]])}
        for k, v in opts.items():
            if k == "InitialAdvance":
                d[k] = text("trackingScenario", v, k,
                            ["Zero", "UpdateInterval"])
            elif k == "UpdateRate":
                d[k] = np.array([[scalar(
                    "trackingScenario", v, k,
                    nonnegative=True)]])
            elif k == "StopTime":
                d[k] = np.array([[scalar(
                    "trackingScenario", v, k,
                    positive=True)]])
            else:
                d[k] = np.array([[scalar(
                    "trackingScenario", v, k)]])
        return struct_of(d)

    def scene_of(name, v):
        d = fields_of(v)
        if d is None or d.get("FilterClass") != \
                "trackingScenario":
            err(name, "صحنهٔ trackingScenario لازم است")
        return d

    def b_platform(it, a):
        need("platform", a, 1)
        scene = scene_of("platform", a[0])
        opts = nv("platform", a[1:],
                  ["Trajectory", "Sensors", "PlatformID",
                   "ClassID", "Dimensions", "Signatures",
                   "Position", "Orientation", "Mesh",
                   "PoseEstimator"])
        plats = scene.get("Platforms")
        if not isinstance(plats, CellArray):
            plats = CellArray([])
            scene["Platforms"] = plats
        existing = [c for row in plats.data for c in row]
        pid = len(existing) + 1
        d = {"FilterClass": "Platform",
             "PlatformID": np.array([[float(pid)]]),
             "ClassID": np.array([[0.0]]),
             "Position": np.zeros((1, 3)),
             "Velocity": np.zeros((1, 3)),
             "Orientation": np.zeros((1, 3)),
             "Sensors": CellArray([]),
             "Signatures": CellArray([])}
        d.update(opts)
        plat = struct_of(d)
        if plats.data:
            plats.data[0].append(plat)
        else:
            plats.data = [[plat]]
        return plat

    def traj_pose_at(traj, t):
        """(position, velocity) rows at time t, or None.
        Kinematic: analytic constant-acceleration (body
        frame treated as scenario frame, labelled).
        Geo: linear waypoint interpolation (labelled;
        geodesic remainder)."""
        d = fields_of(traj)
        if d is None:
            return None
        kind = d.get("FilterClass")
        if kind == "kinematicTrajectory":
            def vec(key):
                v = d.get(key)
                if v is None:
                    return np.zeros(3)
                return np.asarray(as_array(v),
                                  dtype=float).ravel()[:3]
            pos = vec("Position") + vec("Velocity") * t \
                + 0.5 * vec("Acceleration") * t * t
            vel = vec("Velocity") + vec("Acceleration") * t
            return pos, vel
        if kind == "geoTrajectory" and "Waypoints" in d:
            wp = np.asarray(as_array(d["Waypoints"]),
                            dtype=float)
            toa = d.get("TimeOfArrival")
            if toa is None:
                return wp[0].copy(), np.zeros(3)
            times = np.asarray(as_array(toa),
                               dtype=float).ravel()
            if t < times[0] or t > times[-1]:
                return None
            pos = np.array([np.interp(t, times, wp[:, c])
                            for c in range(3)])
            vel = np.zeros(3)
            for c in range(3):
                vel[c] = np.interp(
                    t, times,
                    np.gradient(wp[:, c], times)) \
                    if len(times) > 1 else 0.0
            return pos, vel
        return None

    def refresh_platforms(scene, t):
        plats = scene.get("Platforms")
        if not isinstance(plats, CellArray):
            return
        for row in plats.data:
            for plat in row:
                d = fields_of(plat)
                if d is None or "Trajectory" not in d:
                    continue
                got = traj_pose_at(d["Trajectory"], t)
                if got is None:
                    continue
                pos, vel = got
                d["Position"] = pos.reshape(1, 3)
                d["Velocity"] = vel.reshape(1, 3)

    def b_advance(it, a):
        if not a or fclass(a[0]) != "trackingScenario":
            return ORIG["advance"](it, a)
        need("advance", a, 1, 1)
        d = scene_of("advance", a[0])
        rate = float(np.asarray(d["UpdateRate"]).ravel()[0])
        stop = float(np.asarray(d["StopTime"]).ravel()[0])
        t = float(np.asarray(
            d["SimulationTime"]).ravel()[0])
        started = float(np.asarray(
            d.get("Started709", np.zeros((1, 1))))
            .ravel()[0]) != 0
        if not started:
            d["Started709"] = np.array([[1.0]])
            if d.get("InitialAdvance") == "UpdateInterval" \
                    and rate > 0:
                t = t + 1.0 / rate
        elif rate > 0:
            t = t + 1.0 / rate
        else:
            # no sensor schedule modelled (D8 remainder)
            return np.array([[0.0]])
        if t > stop + 1e-12:
            return np.array([[0.0]])
        d["SimulationTime"] = np.array([[t]])
        refresh_platforms(d, t)
        return np.array([[1.0]])

    def b_restart(it, a):
        if not a or fclass(a[0]) != "trackingScenario":
            return ORIG["restart"](it, a)
        need("restart", a, 1, 1)
        d = scene_of("restart", a[0])
        d["SimulationTime"] = np.array([[0.0]])
        d["Started709"] = np.array([[0.0]])
        refresh_platforms(d, 0.0)
        return a[0]

    def b_pose(it, a):
        need("pose", a, 1, 2)
        d = fields_of(a[0])
        if d is None or d.get("FilterClass") != "Platform":
            err("pose", "شیء Platform لازم است")
        return struct_of({
            "Position": np.asarray(
                d.get("Position", np.zeros((1, 3))),
                dtype=float),
            "Velocity": np.asarray(
                d.get("Velocity", np.zeros((1, 3))),
                dtype=float),
            "Orientation": np.asarray(
                d.get("Orientation", np.zeros((1, 3))),
                dtype=float)})

    def b_lookup_pose(it, a):
        if not a or fclass(a[0]) not in (
                "kinematicTrajectory", "geoTrajectory"):
            return ORIG["lookupPose"](it, a)
        need("lookupPose", a, 2, 2)
        times = mat("lookupPose", a[1],
                    "sampleTimes").ravel()
        pos = np.full((len(times), 3), np.nan)
        vel = np.full((len(times), 3), np.nan)
        for r, t in enumerate(times):
            got = traj_pose_at(a[0], float(t))
            if got is not None:
                pos[r], vel[r] = got
        zeros = np.zeros((len(times), 3))
        return multi_out(it, [pos, zeros.copy(), vel,
                              zeros.copy(), zeros.copy()])

    def b_detect(it, a):
        if not a or fclass(a[0]) != "trackingScenario":
            return ORIG["detect"](it, a)
        need("detect", a, 1, 1)
        d = scene_of("detect", a[0])
        plats = d.get("Platforms")
        has_sensor = False
        if isinstance(plats, CellArray):
            for row in plats.data:
                for plat in row:
                    pd = fields_of(plat)
                    sensors = pd.get("Sensors") if pd \
                        else None
                    if isinstance(sensors, CellArray) \
                            and any(sensors.data):
                        has_sensor = True
        if has_sensor:
            err("detect", "مدل آشکارسازی حسگر ساخته نشد "
                "(مرز D8)")
        return multi_out(it, [CellArray([]), CellArray([])])

    def b_kinematic_trajectory(it, a):
        opts = nv("kinematicTrajectory", a,
                  ["Position", "Velocity", "Acceleration",
                   "AngularVelocity", "Orientation",
                   "SampleRate", "AccelerationSource",
                   "AngularVelocitySource"])
        d = {"FilterClass": "kinematicTrajectory",
             "Position": np.zeros((1, 3)),
             "Velocity": np.zeros((1, 3)),
             "Acceleration": np.zeros((1, 3)),
             "AngularVelocity": np.zeros((1, 3)),
             "Orientation": np.eye(3)}
        for k, v in opts.items():
            if k in ("AccelerationSource",
                     "AngularVelocitySource"):
                d[k] = text("kinematicTrajectory", v, k,
                            ["Property", "Input port"])
            elif k == "SampleRate":
                d[k] = np.array([[scalar(
                    "kinematicTrajectory", v, k,
                    positive=True)]])
            else:
                d[k] = mat("kinematicTrajectory", v, k)
        return struct_of(d)

    def b_geo_trajectory(it, a):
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
        for k, v in opts.items():
            d[k] = mat("geoTrajectory", v, k)
        return struct_of(d)

    def b_track_plotter(it, a):
        need("trackPlotter", a, 1)
        d = fields_of(a[0])
        if d is None or d.get("FilterClass") != \
                "theaterPlot":
            err("trackPlotter", "theaterPlot لازم است")
        opts = nv("trackPlotter", a[1:],
                  ["DisplayName", "MarkerFaceColor",
                   "MarkerEdgeColor", "HistoryDepth",
                   "ConnectHistory"])
        out = {"FilterClass": "trackPlotter",
               "Tracks709": CellArray([])}
        out.update(opts)
        return struct_of(out)

    def b_plot_track(it, a):
        need("plotTrack", a, 2, 3)
        d = fields_of(a[0])
        if d is None or d.get("FilterClass") != \
                "trackPlotter":
            err("plotTrack", "trackPlotter لازم است")
        positions = mat("plotTrack", a[1], "positions")
        entry = {"Position": positions}
        if len(a) == 3:
            entry["Covariance"] = mat(
                "plotTrack", a[2], "covariance",
                ndim=None)
        tracks = d.get("Tracks709")
        if not isinstance(tracks, CellArray):
            tracks = CellArray([])
            d["Tracks709"] = tracks
        item = struct_of(entry)
        if tracks.data:
            tracks.data[0].append(item)
        else:
            tracks.data = [[item]]
        return a[0]

    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("assignmunkres", make_assign2d("assignmunkres",
                                       "exact"),
        "assignments = assignmunkres(costmatrix,"
        "costofnonassignment)\nتخصیص بهینهٔ Munkres؛ خروجی "
        "uint32 و شکست تساوی واژگانی قطعی (D1 و D3).\n"
        "مثال: [a,u,v]=assignmunkres([0.1414 1.5563 "
        "2.0616;1.2728 0.1414 1.1180],0.2); s=a(2,2)",
        (-1, 3))
    reg("assignjv", make_assign2d("assignjv", "exact"),
        "assignments = assignjv(costmatrix,"
        "costofnonassignment)\nتخصیص بهینهٔ "
        "Jonker-Volgenant؛ خروجی uint32 (D3).\nمثال: "
        "[a,u,v]=assignjv([4 1 3;2 0 5;3 2 2],10); "
        "s=a(1,2)", (-1, 3))
    reg("assignauction", make_assign2d("assignauction",
                                       "auction"),
        "assignments = assignauction(costmatrix,"
        "costofnonassignment)\nتخصیص حراج Bertsekas با "
        "epsilon-scaling و سنجش بهینهٔ دقیق (D1).\nمثال: "
        "[a,u,v]=assignauction([4 1 3;2 0 5;3 2 2],10); "
        "s=a(2,2)", (-1, 3))
    reg("assignkbest", b_assignkbest,
        "[assignments,unassignedrows,unassignedcolumns,"
        "cost] = assignkbest(costmatrix,"
        "costofnonassignment,k)\nk تخصیص برتر Murty؛ "
        "خروجی uint32 (D3).\nمثال: [a,u,v,c]=assignkbest("
        "[10 5 8 9;7 Inf 20 Inf;Inf 21 Inf Inf;"
        "Inf 15 17 Inf;Inf Inf 16 22],100,5); s=c(1)",
        (-1, 4))
    reg("assignsd", b_assignsd,
        "[assignments,cost,solutionGap] = "
        "assignsd(costmatrix[,desiredGap,maxIterations,"
        "algorithm])\nتخصیص S-D دقیق MILP با شاخص ساختگی ۱ "
        "(D2).\nمثال: cm=zeros(3,3,3); cm(2,2,2)=1; "
        "cm(3,3,3)=2; cm(2,3,3)=9; cm(3,2,2)=9; "
        "[a,c,g]=assignsd(cm); s=c", (-1, 3))
    reg("assignkbestsd", b_assignkbestsd,
        "[assignments,cost,solutionGap] = "
        "assignkbestsd(costmatrix,k)\nk جواب برتر S-D "
        "دقیق (D2).\nمثال: cm=9*ones(3,3,3); "
        "cm(1,1,1)=0; cm(2,2,2)=1; cm(3,3,3)=2; "
        "[a,c,g]=assignkbestsd(cm,2); s=c(1)", (-1, 3))
    reg("fusecovint", b_fusecovint,
        "[fusedState,fusedCov] = fusecovint(trackState,"
        "trackCov[,criterion])\nهمجوشی تقاطع کوواریانس؛ "
        "criterion از نوع det یا trace (D4).\nمثال: "
        "p=zeros(1,1,2); p(:,:,1)=1; p(:,:,2)=4; "
        "[x,fp]=fusecovint([0 2],p,'trace'); s=x+1",
        (-1, 2))
    reg("fusexcov", b_fusexcov,
        "[fusedState,fusedCov] = fusexcov(trackState,"
        "trackCov[,crossCovFactor])\nهمجوشی کوواریانس "
        "متقاطع؛ GLS مشترک برای چند رد (D5).\nمثال: "
        "x=[0 2;0 0]; p=zeros(2,2,2); p(:,:,1)=eye(2); "
        "p(:,:,2)=eye(2); [f,fp]=fusexcov(x,p,0.5); "
        "s=f(1)", (-1, 2))
    reg("checkConfirmation", b_check_confirmation,
        "tf = checkConfirmation(logic)\nبررسی تأیید رد از "
        "منطق تاریخچه یا امتیاز (D6).\nمثال: "
        "o=trackHistoryLogic(); init(o); hit(o); "
        "s=checkConfirmation(o)")
    reg("checkDeletion", b_check_deletion,
        "tf = checkDeletion(logic[,tentativeTrack,age])\n"
        "بررسی حذف رد از منطق تاریخچه یا امتیاز (D6).\n"
        "مثال: o=trackHistoryLogic('ConfirmationThreshold',"
        "[2 3],'DeletionThreshold',[4 5]); init(o); "
        "s=checkDeletion(o)")
    reg("hit", b_hit,
        "hit(logic) | hit(scoreLogic,volume,likelihood"
        "[,pd,pfa])\nبه‌روزرسانی منطق رد با برخورد (D6).\n"
        "مثال: o=trackHistoryLogic(); init(o); hit(o); "
        "s=o.History(2)")
    reg("miss", b_miss,
        "miss(logic) | miss(scoreLogic[,pd])\n"
        "به‌روزرسانی منطق رد با عدم برخورد (D6).\nمثال: "
        "o=trackHistoryLogic(); init(o); miss(o); "
        "s=o.History(2)")
    reg("output", b_output,
        "state = output(logic)\nحالت منطق رد: تاریخچه یا "
        "[Score MaxScore] (D6).\nمثال: "
        "o=trackHistoryLogic(); init(o); h=output(o); "
        "s=h(1)")
    reg("init", b_init,
        "init(logic) | init(scoreLogic,volume,beta"
        "[,pd,pfa])\nآغاز منطق رد با نخستین برخورد (D6)؛ "
        "صورت‌های دیگر به پیاده‌سازی پیشین می‌رود.\nمثال: "
        "o=trackScoreLogic(); init(o,1.3,0.1,0.9,1e-6); "
        "s=o.Score")
    reg("trackOSPAMetric", b_trackospa,
        "metric = trackOSPAMetric(Name,Value)\nمتریک OSPA "
        "(ساختار؛ CutoffDistance پیش‌فرض وریفای‌نشده و "
        "غایب D7).\nمثال: o=trackOSPAMetric('Distance',"
        "'posabserr','CutoffDistance',1,'LabelingError',"
        "0.25); s=o.CutoffDistance")
    reg("trackGOSPAMetric", b_trackgospa,
        "metric = trackGOSPAMetric(Name,Value)\nمتریک "
        "GOSPA (ساختار؛ پیش‌فرض Order و Alpha برابر ۲ "
        "D7).\nمثال: o=trackGOSPAMetric('CutoffDistance',"
        "5); s=o.Order")
    reg("trackFuser", b_trackfuser,
        "fuser = trackFuser(Name,Value)\nهمجوشی ردبه‌رد "
        "(ساختار؛ StateFusion پیش‌فرض Cross D7).\nمثال: "
        "o=trackFuser('Assignment','Munkres'); "
        "s=o.AssignmentThreshold(1)")
    reg("trackingScenario", b_tracking_scenario,
        "scene = trackingScenario(Name,Value)\nصحنهٔ "
        "ردیابی با Platforms و InitialAdvance (D7 و D8).\n"
        "مثال: o=trackingScenario('UpdateRate',10); "
        "s=o.UpdateRate")
    reg("platform", b_platform,
        "plat = platform(scene,Name,Value)\nافزودن سکو به "
        "صحنهٔ ردیابی؛ صحنه تغییر می‌کند (D8).\nمثال: "
        "scene=trackingScenario(); o=platform(scene); "
        "s=numel(scene.Platforms)")
    reg("advance", b_advance,
        "tf = advance(scene)\nپیشروی صحنهٔ ردیابی یک گام؛ "
        "صورت‌های دیگر به پیاده‌سازی پیشین می‌رود (D8).\n"
        "مثال: scene=trackingScenario('UpdateRate',10,"
        "'StopTime',1); r=advance(scene); "
        "s=scene.SimulationTime+r")
    reg("restart", b_restart,
        "restart(scene)\nبازنشانی صحنهٔ ردیابی به زمان "
        "صفر (D8).\nمثال: scene=trackingScenario("
        "'UpdateRate',10,'StopTime',1); advance(scene); "
        "advance(scene); restart(scene); "
        "s=scene.SimulationTime+1")
    reg("pose", b_pose,
        "p = pose(plat)\nوضعیت کنونی سکوی صحنهٔ ردیابی "
        "(D8).\nمثال: scene=trackingScenario(); "
        "plat=platform(scene,'Position',[1 2 3]); "
        "p=pose(plat); s=p.Position(3)")
    reg("lookupPose", b_lookup_pose,
        "[position,orientation,velocity,acceleration,"
        "angularVelocity] = lookupPose(traj,times)\nحالت "
        "مسیر در زمان‌های نمونه (D8).\nمثال: "
        "traj=kinematicTrajectory('Position',[0 0 0],"
        "'Velocity',[1 0 0]); [p,o,v,a,w]="
        "lookupPose(traj,[0;2]); s=p(2,1)", (-1, 5))
    reg("detect", b_detect,
        "detections = detect(scene)\nآشکارسازی‌های صحنهٔ "
        "ردیابی؛ بی‌حسگر تهی و با حسگر مرز D8.\nمثال: "
        "scene=trackingScenario(); d=detect(scene); "
        "s=numel(d)+1", (-1, 2))
    reg("kinematicTrajectory", b_kinematic_trajectory,
        "traj = kinematicTrajectory(Name,Value)\nمسیر "
        "سینماتیکی سکو (D8).\nمثال: "
        "o=kinematicTrajectory('Position',[0 0 0],"
        "'Velocity',[1 0 0]); s=o.Velocity(1)")
    reg("geoTrajectory", b_geo_trajectory,
        "traj = geoTrajectory(waypoints,timeOfArrival)\n"
        "مسیر ژئودتیک سکو؛ درون‌یابی خطی برچسب‌خورده "
        "(D8).\nمثال: o=geoTrajectory([-12.338 -71.349 "
        "10600;42.390 -71.349 0],[0 36000]); "
        "s=o.Waypoints(1,3)")
    reg("trackPlotter", b_track_plotter,
        "plotter = trackPlotter(tp,Name,Value)\nرسم‌کنندهٔ "
        "رد روی theaterPlot (ساختاری، بی‌رندر D8).\n"
        "مثال: tp=theaterPlot('XLim',[-10 10]); "
        "o=trackPlotter(tp,'DisplayName','Tracks'); s=1")
    reg("plotTrack", b_plot_track,
        "plotTrack(plotter,positions[,covariances])\n"
        "ثبت رد روی trackPlotter (ساختاری، بی‌رندر D8).\n"
        "مثال: tp=theaterPlot('XLim',[-10 10]); "
        "o=trackPlotter(tp); plotTrack(o,[1 2 0]); s=1")
    return S
