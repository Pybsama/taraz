"""گام ۵۰۲ — هستهٔ Global Optimization Toolbox (لاین ۲).

حل‌گرهای اصلی (ga و particleswarm و simulannealbnd و
patternsearch و surrogateopt و gamultiobj و paretosearch) از
پیش در هسته بودند؛ نام‌های مستند غایب، عملگرهای آن‌ها بودند:
ساخت جمعیت، مقیاس برازش، گزینش، جهش و تقاطع ژنتیک، و توابع
دما و گام و پذیرش تبرید شبیه‌سازی‌شده. سند هر نام پیش از
ساخت از صفحه‌های رسمی MathWorks خوانده شد (Genetic
Algorithm Options و Simulated Annealing Options)؛ قراردادها
و مثال‌های مستند در fuzz502-fa.md آمده است. شاهد fuzz_502.py
است: بهینه‌های تحلیلی توابع استاندارد (sphere و Rosenbrock
و Rastrigin و Ackley) با حل‌گرهای هسته، و خواص مستند
عملگرها در برابر مرجع مستقل NumPy. صورت‌های حدسی (فرم دقیق
fitscalingprop و selectionuniform و برنامهٔ shrink و توزیع
power و Laplace و گام positivebasis و سازگاری
adaptfeasible) در گزارش D1 تا D8 کاتالوگ شده‌اند.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    StringArray = H["StringArray"]
    cat = "بهینه‌سازی سراسری"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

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
        a = mat(name, v, what)
        return a.ravel()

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
        """Struct field by exact name, else None.  Empty []
        fields count as absent."""
        if not isinstance(v, StructArray) or not v.data:
            return None
        d = v.data[0][0]
        for n in names:
            if n in d and not is_empty(d[n]):
                return d[n]
        return None

    def field_num(name, v, names, default=None):
        f = field(v, *names)
        if f is None:
            return default
        return scalar(name, f, names[0])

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
        """InitialPopulationRange (2x1 or 2xn), default
        [-10;10] shifted/scaled to finite bounds."""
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
        ps = field_num(name, options,
                       ("PopulationSize",), None)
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

    def genome(name, a, lo_i=0):
        if len(a) <= lo_i:
            err(name, "آرگومان کم است")
        g = scalar(name, a[lo_i], "GenomeLength")
        if g != int(g) or g < 1:
            err(name, "GenomeLength عدد صحیح مثبت است")
        return int(g)

    # ---------- creation ----------
    def b_creation_uniform(it, a):
        name = "gacreationuniform"
        n = genome(name, a)
        problem = a[1] if len(a) > 1 else None
        options = a[2] if len(a) > 2 else None
        m = pop_size(name, options, n)
        ptype = field(options, "PopulationType")
        if ptype is not None and text_of(ptype) == "bitstring":
            return (it._rng.random((m, n)) < 0.5).astype(float)
        lo, hi = init_range(name, options, problem, n)
        return lo + (hi - lo) * it._rng.random((m, n))

    def feasible_point(name, A, b, Aeq, beq, lo, hi):
        """One feasible point via scipy linprog (zero cost),
        or None when infeasible."""
        from scipy.optimize import linprog
        r = linprog(np.zeros(len(lo)),
                    A_ub=A if A.shape[0] else None,
                    b_ub=b if b.size else None,
                    A_eq=Aeq if Aeq.shape[0] else None,
                    b_eq=beq if beq.size else None,
                    bounds=list(zip(lo, hi)), method="highs")
        return None if not r.success else np.asarray(r.x, float)

    def b_creation_linear(it, a):
        name = "gacreationlinearfeasible"
        n = genome(name, a)
        problem = a[1] if len(a) > 1 else None
        options = a[2] if len(a) > 2 else None
        m = pop_size(name, options, n)
        lb, ub, lo, hi = bounds(name, problem, n)
        A, b, Aeq, beq = lin_con(name, problem, n)
        x0 = feasible_point(name, A, b, Aeq, beq, lo, hi)
        if x0 is None:
            err(name, "ناحیهٔ شدنی خالی است")
        # hit-and-run from x0: random directions in null(Aeq),
        # uniform step along the feasible chord (well dispersed,
        # many boundary points are not reproduced; D6)
        if Aeq.shape[0]:
            _, _, vt = np.linalg.svd(Aeq)
            basis = vt[Aeq.shape[0]:].T
        else:
            basis = np.eye(n)
        pop = np.empty((m, n))
        x = x0.copy()
        span = np.maximum(hi - lo, 1.0)
        for i in range(m):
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
                        x = x + (tlo + (thi - tlo)
                                 * it._rng.random()) * d
            pop[i] = np.clip(x, lo, hi)
        return pop

    def b_creation_uniformint(it, a):
        name = "gacreationuniformint"
        n = genome(name, a)
        problem = a[1] if len(a) > 1 else None
        options = a[2] if len(a) > 2 else None
        m = pop_size(name, options, n)
        lb, ub, lo, hi = bounds(name, problem, n,
                                artificial=10000.0)
        lo = np.where(np.isfinite(lb), lb, -9999.0)
        hi = np.where(np.isfinite(ub), ub, 10001.0)
        pop = lo + (hi - lo) * it._rng.random((m, n))
        intcon = field_vec(name, problem, ("intcon",))
        idx = np.arange(n) if intcon is None else \
            np.asarray(intcon, int) - 1
        if np.any(idx < 0) or np.any(idx >= n):
            err(name, "intcon بیرون از بازه است")
        pop[:, idx] = np.round(pop[:, idx])
        return np.clip(pop, lo, hi)

    # ---------- fitness scaling ----------
    def scaling_args(name, a):
        if len(a) < 2:
            err(name, "scores و nParents لازم است")
        scores = vec(name, a[0], "scores")
        if scores.size == 0 or not np.all(np.isfinite(scores)):
            err(name, "scores بردار متناهی ناتهی است")
        np_ = scalar(name, a[1], "nParents")
        if np_ != int(np_) or np_ < 0:
            err(name, "nParents عدد صحیح نامنفی است")
        return scores, int(np_)

    def norm_exp(w, nparents):
        w = np.maximum(np.asarray(w, float), 0.0)
        s = w.sum()
        if s <= 0:
            return np.full(len(w), nparents / len(w)).reshape(-1, 1)
        return (nparents * w / s).reshape(-1, 1)

    def b_fit_rank(it, a):
        scores, npar = scaling_args("fitscalingrank", a)
        order = np.argsort(scores, kind="stable")
        ranks = np.empty(len(scores))
        i = 0
        while i < len(scores):
            j = i
            while j + 1 < len(scores) and \
                    scores[order[j + 1]] == scores[order[i]]:
                j += 1
            ranks[order[i:j + 1]] = (i + j) / 2 + 1
            i = j + 1
        return norm_exp(1 / np.sqrt(ranks), npar)

    def b_fit_prop(it, a):
        # documented only as proportional to raw fitness;
        # exact form is a guess (D1): 1/(1+score-min)
        scores, npar = scaling_args("fitscalingprop", a)
        return norm_exp(1 / (1 + scores - scores.min()), npar)

    def b_fit_top(it, a):
        name = "fitscalingtop"
        scores, npar = scaling_args(name, a)
        q = scalar(name, a[2], "quantity") if len(a) > 2 else 0.4
        n = len(scores)
        if q <= 0 or q > n or (q > 1 and q != int(q)):
            err(name, "quantity کسری از جمعیت یا شمار صحیح است")
        ntop = int(np.ceil(q * n)) if q <= 1 else int(q)
        w = np.zeros(n)
        w[np.argsort(scores, kind="stable")[:ntop]] = 1.0
        return norm_exp(w, npar)

    def b_fit_shift(it, a):
        name = "fitscalingshiftlinear"
        scores, npar = scaling_args(name, a)
        rate = scalar(name, a[2], "rate") if len(a) > 2 else 2.0
        if rate <= 0:
            err(name, "rate مثبت است")
        n = len(scores)
        # linear decreasing in score, mean expectation
        # npar/n, fittest = rate * mean; clip at 0, rescale
        avg = npar / n
        if scores.max() == scores.min():
            return np.full((n, 1), avg)
        # e = alpha - beta*score with e(best)=rate*avg and
        # mean(e)=avg before clipping
        beta = (rate - 1) * avg / (scores.mean() - scores.min()) \
            if scores.mean() > scores.min() else 0.0
        alpha = rate * avg + beta * scores.min()
        return norm_exp(alpha - beta * scores, npar)

    # ---------- selection ----------
    def selection_args(name, a):
        if len(a) < 2:
            err(name, "expectation و nParents لازم است")
        e = mat(name, a[0], "expectation")
        npar = scalar(name, a[1], "nParents")
        if npar != int(npar) or npar < 0:
            err(name, "nParents عدد صحیح نامنفی است")
        return e, int(npar)

    def roulette_pick(it, w, k):
        w = np.maximum(np.asarray(w, float), 0.0)
        if w.sum() <= 0:
            return it._rng.integers(0, len(w), k)
        cdf = np.cumsum(w) / w.sum()
        return np.searchsorted(cdf, it._rng.random(k),
                               side="right").clip(0, len(w) - 1)

    def b_sel_stochunif(it, a):
        e, npar = selection_args("selectionstochunif", a)
        w = np.maximum(e[:, 0], 0.0)
        if w.sum() <= 0:
            err("selectionstochunif", "expectation مثبت لازم است")
        step = w.sum() / npar if npar else 1.0
        pts = it._rng.random() * step + step * np.arange(npar)
        cdf = np.cumsum(w)
        idx = np.searchsorted(cdf, pts, side="right")
        return (idx.clip(0, len(w) - 1) + 1).reshape(1, -1).astype(float)

    def b_sel_remainder(it, a):
        e, npar = selection_args("selectionremainder", a)
        w = np.maximum(e[:, 0], 0.0)
        whole = np.floor(w).astype(int)
        parents = np.repeat(np.arange(len(w)), whole)
        rest = npar - len(parents)
        if rest > 0:
            parents = np.concatenate(
                [parents, roulette_pick(it, w - whole, rest)])
        elif rest < 0:
            parents = parents[:npar]
        it._rng.shuffle(parents)
        return (parents + 1).reshape(1, -1).astype(float)

    def b_sel_uniform(it, a):
        # documented only as using expectation/nParents;
        # uniform over the population is a guess (D2)
        e, npar = selection_args("selectionuniform", a)
        return (it._rng.integers(0, e.shape[0], npar) + 1) \
            .reshape(1, -1).astype(float)

    def b_sel_roulette(it, a):
        e, npar = selection_args("selectionroulette", a)
        if np.max(e[:, 0]) <= 0:
            err("selectionroulette", "expectation مثبت لازم است")
        return (roulette_pick(it, e[:, 0], npar) + 1) \
            .reshape(1, -1).astype(float)

    def b_sel_tournament(it, a):
        name = "selectiontournament"
        e, npar = selection_args(name, a)
        size = scalar(name, a[3], "size") if len(a) > 3 else 4
        if size != int(size) or size < 2:
            err(name, "size عدد صحیح دست‌کم ۲ است")
        players = it._rng.integers(0, e.shape[0],
                                   (npar, int(size)))
        parents = np.empty(npar, int)
        for i in range(npar):
            cand = players[i]
            # best = largest expectation; second column
            # (gamultiobj distance) breaks ties
            key = e[cand, 0] if e.shape[1] == 1 else \
                e[cand, 0] * 1e300 + e[cand, 1] \
                if np.all(np.isfinite(e[cand])) else e[cand, 0]
            parents[i] = cand[int(np.argmax(key))]
        return (parents + 1).reshape(1, -1).astype(float)

    # ---------- mutation / crossover common ----------
    def operator_args(name, a, pop_i=6):
        # mutation: (parents,options,nvars,problem,state,
        # thisScore,thisPopulation); crossover drops state
        if len(a) <= pop_i:
            err(name, "آرگومان‌های عملگر ناکامل است")
        parents = vec(name, a[0], "parents").astype(int)
        nvars = scalar(name, a[2], "nvars")
        if nvars != int(nvars) or nvars < 1:
            err(name, "nvars عدد صحیح مثبت است")
        pop = mat(name, a[pop_i], "thisPopulation")
        if pop.shape[1] != int(nvars) or np.any(parents < 1) \
                or np.any(parents > pop.shape[0]):
            err(name, "parents یا thisPopulation ناسازگار است")
        return parents - 1, a[1], int(nvars), a[3], a[4], pop

    def b_mut_gaussian(it, a):
        name = "mutationgaussian"
        parents, options, n, problem, state, pop = \
            operator_args(name, a)
        scale = scalar(name, a[7], "scale") if len(a) > 7 else 1.0
        shrink = scalar(name, a[8], "shrink") if len(a) > 8 else 1.0
        lo, hi = init_range(name, options, problem, n)
        gen = field_num(name, state, ("Generation",), 0.0)
        maxgen = field_num(name, options,
                           ("MaxGenerations", "Generations"),
                           100.0 * n)
        # linear shrink to (1-shrink) of initial at last
        # generation (documented endpoint; path guess, D3)
        frac = 1.0 if maxgen <= 1 else \
            1 - shrink * min(gen, maxgen - 1) / (maxgen - 1)
        sigma = scale * (hi - lo) * frac
        return pop[parents] + sigma * it._rng.standard_normal(
            (len(parents), n))

    def b_mut_uniform(it, a):
        name = "mutationuniform"
        parents, options, n, problem, state, pop = \
            operator_args(name, a)
        rate = scalar(name, a[7], "rate") if len(a) > 7 else 0.01
        if rate < 0 or rate > 1:
            err(name, "rate میان ۰ و ۱ است")
        kids = pop[parents].copy()
        mask = it._rng.random(kids.shape) < rate
        ptype = field(options, "PopulationType")
        if ptype is not None and text_of(ptype) == "bitstring":
            kids[mask] = 1 - kids[mask]
        else:
            lo, hi = init_range(name, options, problem, n)
            fresh = lo + (hi - lo) * it._rng.random(kids.shape)
            kids[mask] = fresh[mask]
        return kids

    def feasible_step(name, problem, n, x, d):
        """Largest t>=0 with x+t*d in bounds/linear constraints."""
        lb, ub, lo, hi = bounds(name, problem, n)
        A, b, Aeq, beq = lin_con(name, problem, n)
        t = np.inf
        for M, rhs in ((A, b), (np.eye(n), hi), (-np.eye(n), -lo)):
            if M.shape[0] == 0:
                continue
            md = M @ d
            slack = rhs - M @ x
            pos = md > 1e-12
            if np.any(pos):
                t = min(t, float(np.min(slack[pos] / md[pos])))
        return max(t, 0.0)

    def null_basis(name, problem, n):
        A, b, Aeq, beq = lin_con(name, problem, n)
        if Aeq.shape[0] == 0:
            return np.eye(n)
        _, _, vt = np.linalg.svd(Aeq)
        return vt[Aeq.shape[0]:].T

    def b_mut_adapt(it, a):
        name = "mutationadaptfeasible"
        parents, options, n, problem, state, pop = \
            operator_args(name, a)
        basis = null_basis(name, problem, n)
        kids = pop[parents].copy()
        for i, p in enumerate(parents):
            if basis.shape[1] == 0:
                break
            d = basis @ it._rng.standard_normal(basis.shape[1])
            nd = np.linalg.norm(d)
            if nd == 0:
                continue
            d /= nd
            # adaptive scale from state.Best improvement is a
            # guess (D4); step is a uniform fraction of the
            # feasible chord, so bounds/linear constraints hold
            t = feasible_step(name, problem, n, kids[i], d)
            t2 = feasible_step(name, problem, n, kids[i], -d)
            lo_t, hi_t = -t2, t
            kids[i] = kids[i] + (lo_t + (hi_t - lo_t)
                                 * it._rng.random()) * d
        lb, ub, lo, hi = bounds(name, problem, n)
        return np.clip(kids, lo, hi)

    def b_mut_power(it, a):
        name = "mutationpower"
        parents, options, n, problem, state, pop = \
            operator_args(name, a)
        lb, ub, lo, hi = bounds(name, problem, n)
        x = pop[parents].copy()
        span = hi - lo
        t = np.where(span > 0, (x - lo) / np.where(span > 0,
                                                   span, 1), 0.5)
        r = it._rng.random(x.shape)
        s = it._rng.random(x.shape) ** 2  # power law guess (D5)
        kids = np.where(t < r, x - s * (x - lo),
                        x + s * (hi - x))
        return np.clip(kids, lo, hi)

    def b_mut_positive(it, a):
        name = "mutationpositivebasis"
        parents, options, n, problem, state, pop = \
            operator_args(name, a)
        lb, ub, lo, hi = bounds(name, problem, n)
        basis = null_basis(name, problem, n)
        kids = pop[parents].copy()
        # orthogonal MADS-like steps; mesh size guess (D5)
        mesh = 0.1 * np.maximum(hi - lo, 1.0)
        for i in range(len(parents)):
            if basis.shape[1] == 0:
                break
            j = i % (2 * basis.shape[1])
            d = basis[:, j % basis.shape[1]] * \
                (1 if j < basis.shape[1] else -1)
            step = d * mesh
            t = feasible_step(name, problem, n, kids[i], step)
            kids[i] = kids[i] + min(1.0, t) * step
        return np.clip(kids, lo, hi)

    def crossover_pairs(name, a):
        parents, options, n, problem, state, pop = \
            operator_args(name, a, pop_i=5)
        if len(parents) % 2:
            err(name, "شمار parents زوج است")
        p1 = pop[parents[0::2]]
        p2 = pop[parents[1::2]]
        score = vec(name, a[4], "thisScore") \
            if not is_empty(a[4]) else np.zeros(pop.shape[0])
        return parents, options, n, problem, p1, p2, score

    def b_cross_scattered(it, a):
        _, _, _, _, p1, p2, _ = crossover_pairs(
            "crossoverscattered", a)
        mask = it._rng.random(p1.shape) < 0.5
        return np.where(mask, p1, p2)

    def b_cross_single(it, a):
        _, _, n, _, p1, p2, _ = crossover_pairs(
            "crossoversinglepoint", a)
        cut = it._rng.integers(1, n + 1, len(p1))
        cols = np.arange(n)[None, :]
        return np.where(cols < cut[:, None], p1, p2)

    def b_cross_two(it, a):
        _, _, n, _, p1, p2, _ = crossover_pairs(
            "crossovertwopoint", a)
        m = it._rng.integers(1, n + 1, len(p1))
        k = it._rng.integers(1, n + 1, len(p1))
        lo_c, hi_c = np.minimum(m, k), np.maximum(m, k)
        cols = np.arange(n)[None, :]
        mid = (cols >= lo_c[:, None]) & (cols < hi_c[:, None])
        return np.where(mid, p2, p1)

    def b_cross_intermediate(it, a):
        name = "crossoverintermediate"
        _, _, n, _, p1, p2, _ = crossover_pairs(name, a)
        ratio = vec(name, a[6], "ratio") if len(a) > 6 \
            else np.ones(1)
        if ratio.size not in (1, n):
            err(name, "ratio اسکالر یا بردار طول nvars است")
        return p1 + it._rng.random(p1.shape) * ratio * (p2 - p1)

    def b_cross_arithmetic(it, a):
        _, _, _, _, p1, p2, _ = crossover_pairs(
            "crossoverarithmetic", a)
        w = it._rng.random((len(p1), 1))
        return w * p1 + (1 - w) * p2

    def b_cross_heuristic(it, a):
        name = "crossoverheuristic"
        parents, _, n, problem, p1, p2, score = \
            crossover_pairs(name, a)
        ratio = scalar(name, a[6], "ratio") if len(a) > 6 else 1.2
        s1, s2 = score[parents[0::2]], score[parents[1::2]]
        better1 = (s1 <= s2)[:, None]
        better = np.where(better1, p1, p2)
        worse = np.where(better1, p2, p1)
        kids = worse + ratio * (better - worse)
        lb, ub, lo, hi = bounds(name, problem, n)
        return np.clip(kids, lo, hi)

    def b_cross_laplace(it, a):
        name = "crossoverlaplace"
        _, _, n, problem, p1, p2, _ = crossover_pairs(name, a)
        # Laplace(0,1) bl, base parent chosen at random;
        # location/scale guess (D5)
        bl = it._rng.laplace(0.0, 1.0, p1.shape)
        base = np.where(it._rng.random(p1.shape) < 0.5, p1, p2)
        kids = base + bl * np.abs(p1 - p2)
        lb, ub, lo, hi = bounds(name, problem, n)
        return np.clip(kids, lo, hi)

    # ---------- simulated annealing ----------
    def optim_field(name, v, names, what):
        f = field(v, *names)
        if f is None:
            err(name, f"optimValues.{names[0]} لازم است")
        return vec(name, f, what)

    def make_temperature(kind):
        def fn(it, a):
            name = "temperature" + kind
            if len(a) < 2:
                err(name, "optimValues و options لازم است")
            k = optim_field(name, a[0], ("k",), "k")
            t0 = field_vec(name, a[1],
                           ("InitialTemperature",), len(k))
            if t0 is None:
                t0 = np.full(len(k), 100.0)
            if np.any(k < 0) or np.any(t0 < 0):
                err(name, "k و InitialTemperature نامنفی‌اند")
            if kind == "exp":
                t = t0 * 0.95 ** k
            elif kind == "fast":
                t = np.where(k > 0, t0 / np.where(k > 0, k, 1),
                             np.inf)
            else:
                t = np.where(k > 1,
                             t0 / np.log(np.where(k > 1, k, 2)),
                             np.inf)
            return t.reshape(1, -1)
        return fn

    def make_annealing(kind):
        def fn(it, a):
            name = "annealing" + kind
            if len(a) < 2:
                err(name, "optimValues و problem لازم است")
            x = optim_field(name, a[0], ("x",), "x")
            temp = optim_field(name, a[0],
                               ("temperature",), "temperature")
            if temp.size == 1:
                temp = np.full(len(x), temp[0])
            if temp.size != len(x) or np.any(temp < 0):
                err(name, "temperature هم‌طول x و نامنفی است")
            scale = temp if kind == "fast" else np.sqrt(temp)
            d = it._rng.standard_normal(len(x))
            nd = np.linalg.norm(d)
            step = scale * (d / nd if nd else d)
            newx = x + step
            lb = field_vec(name, a[1], ("lb",), len(x))
            ub = field_vec(name, a[1], ("ub",), len(x))
            lb = np.full(len(x), -np.inf) if lb is None else lb
            ub = np.full(len(x), np.inf) if ub is None else ub
            # sahonorbounds: violated component redrawn
            # uniformly between bound and current point (D7)
            for i in range(len(x)):
                if newx[i] < lb[i]:
                    newx[i] = lb[i] + (x[i] - lb[i]) \
                        * it._rng.random()
                elif newx[i] > ub[i]:
                    newx[i] = ub[i] - (ub[i] - x[i]) \
                        * it._rng.random()
            return newx.reshape(1, -1)
        return fn

    def b_accept_sa(it, a):
        name = "acceptancesa"
        if len(a) < 3:
            err(name, "optimValues و newx و newfval لازم است")
        fval = scalar(name, field(a[0], "fval"), "fval") \
            if field(a[0], "fval") is not None else \
            err(name, "optimValues.fval لازم است")
        temp = optim_field(name, a[0], ("temperature",),
                           "temperature")
        newf = scalar(name, a[2], "newfval")
        if newf <= fval:
            return np.array([[True]])
        tmax = float(np.max(temp))
        z = (newf - fval) / tmax if tmax > 0 else np.inf
        p = 0.0 if z > 700 else 1 / (1 + np.exp(z))
        return np.array([[bool(it._rng.random() < p)]])

    S = {}

    def add(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    add("gacreationuniform", b_creation_uniform,
        "pop = gacreationuniform(GenomeLength,problem,options)"
        "\nجمعیت آغازین یکنواخت در InitialPopulationRange "
        "(پیش‌فرض ‎[-10;10]‎ هم‌مقیاس با کران‌ها)؛ اندازه از "
        "PopulationSize.\nمثال: pop = gacreationuniform(2,[],[])", (-1, 1))
    add("gacreationlinearfeasible", b_creation_linear,
        "pop = gacreationlinearfeasible(GenomeLength,problem,"
        "options)\nجمعیت آغازین شدنی نسبت به کران‌ها و قیدهای "
        "خطی problem (Aineq و Aeq).\n"
        "مثال: pop = gacreationlinearfeasible(2,[],[])", (-1, 1))
    add("gacreationuniformint", b_creation_uniformint,
        "pop = gacreationuniformint(GenomeLength,problem,"
        "options)\nجمعیت یکنواخت با مؤلفه‌های intcon صحیح؛ "
        "کران مصنوعی ‎[-9999,10001]‎ برای مؤلفهٔ بی‌کران.\n"
        "مثال: pop = gacreationuniformint(2,[],[])", (-1, 1))
    add("fitscalingrank", b_fit_rank,
        "expectation = fitscalingrank(scores,nParents)\n"
        "مقیاس رتبه‌ای: متناسب با 1/sqrt(rank)، رتبهٔ ۱ بهترین "
        "و جمع برابر nParents.\n"
        "مثال: e = fitscalingrank([3;1;2],6)", (-1, 1))
    add("fitscalingprop", b_fit_prop,
        "expectation = fitscalingprop(scores,nParents)\n"
        "مقیاس تناسبی با برازش خام؛ جمع برابر nParents.\n"
        "مثال: e = fitscalingprop([3;1;2],6)", (-1, 1))
    add("fitscalingtop", b_fit_top,
        "expectation = fitscalingtop(scores,nParents[,quantity])"
        "\nبرترین‌ها (پیش‌فرض ۰٫۴ جمعیت) برابر و بقیه صفر؛ جمع "
        "برابر nParents.\nمثال: e = fitscalingtop([3;1;2],6)",
        (-1, 1))
    add("fitscalingshiftlinear", b_fit_shift,
        "expectation = fitscalingshiftlinear(scores,nParents"
        "[,rate])\nمقیاس خطی جابه‌جاشده؛ امید بهترین برابر rate "
        "(پیش‌فرض ۲) برابر میانگین.\n"
        "مثال: e = fitscalingshiftlinear([3;1;2],6)", (-1, 1))
    add("selectionstochunif", b_sel_stochunif,
        "parents = selectionstochunif(expectation,nParents,"
        "options)\nگزینش یکنواخت تصادفی: گام‌های برابر روی خط "
        "تجمعی expectation.\n"
        "مثال: p = selectionstochunif([1;2;3],4,[])", (-1, 1))
    add("selectionremainder", b_sel_remainder,
        "parents = selectionremainder(expectation,nParents,"
        "options)\nبخش صحیح expectation قطعی و باقی‌مانده با "
        "رولت روی بخش کسری.\n"
        "مثال: p = selectionremainder([1.5;2.5],4,[])", (-1, 1))
    add("selectionuniform", b_sel_uniform,
        "parents = selectionuniform(expectation,nParents,"
        "options)\nگزینش یکنواخت از جمعیت.\n"
        "مثال: p = selectionuniform([1;2;3],4,[])", (-1, 1))
    add("selectionroulette", b_sel_roulette,
        "parents = selectionroulette(expectation,nParents,"
        "options)\nگزینش رولت با احتمال متناسب با expectation.\n"
        "مثال: p = selectionroulette([1;2;3],4,[])", (-1, 1))
    add("selectiontournament", b_sel_tournament,
        "parents = selectiontournament(expectation,nParents,"
        "options[,size])\nمسابقهٔ size بازیکن (پیش‌فرض ۴)؛ "
        "بهترین expectation برنده است.\n"
        "مثال: p = selectiontournament([1;2;3],4,[])", (-1, 1))
    add("mutationgaussian", b_mut_gaussian,
        "kids = mutationgaussian(parents,options,nvars,problem,"
        "state,thisScore,thisPopulation[,scale,shrink])\nجهش "
        "گاوسی با انحراف scale برابر پهنای بازهٔ آغازین، "
        "کاهنده با shrink.\n"
        "مثال: k = mutationgaussian(1,[],2,[],[],[],[0 0])",
        (-1, 1))
    add("mutationuniform", b_mut_uniform,
        "kids = mutationuniform(parents,options,nvars,problem,"
        "state,thisScore,thisPopulation[,rate])\nهر مؤلفه با "
        "احتمال rate (پیش‌فرض ۰٫۰۱) یکنواخت در بازه جایگزین "
        "می‌شود.\nمثال: k = mutationuniform(1,[],2,[],[],[],"
        "[0 0],1)", (-1, 1))
    add("mutationadaptfeasible", b_mut_adapt,
        "kids = mutationadaptfeasible(parents,options,nvars,"
        "problem,state,thisScore,thisPopulation)\nجهش در جهت "
        "تصادفی شدنی نسبت به کران‌ها و قیدهای خطی.\n"
        "مثال: k = mutationadaptfeasible(1,[],2,[],[],[],"
        "[0 0])", (-1, 1))
    add("mutationpower", b_mut_power,
        "kids = mutationpower(parents,options,nvars,problem,"
        "state,thisScore,thisPopulation)\nجهش توانی به سوی "
        "کران پایین یا بالا.\n"
        "مثال: k = mutationpower(1,[],2,[],[],[],[0 0])",
        (-1, 1))
    add("mutationpositivebasis", b_mut_positive,
        "kids = mutationpositivebasis(parents,options,nvars,"
        "problem,state,thisScore,thisPopulation)\nگام‌های پایهٔ "
        "مثبت متعامد، شدنی نسبت به کران‌ها و قیدها.\n"
        "مثال: k = mutationpositivebasis(1,[],2,[],[],[],"
        "[0 0])", (-1, 1))
    add("crossoverscattered", b_cross_scattered,
        "kids = crossoverscattered(parents,options,nvars,"
        "problem,thisScore,thisPopulation)\nتقاطع پراکنده با "
        "بردار دودویی تصادفی.\n"
        "مثال: k = crossoverscattered([1 2],[],2,[],[],"
        "[1 2;3 4])", (-1, 1))
    add("crossoversinglepoint", b_cross_single,
        "kids = crossoversinglepoint(parents,options,nvars,"
        "problem,thisScore,thisPopulation)\nتقاطع تک‌نقطه‌ای "
        "در نقطهٔ تصادفی ۱ تا nvars.\n"
        "مثال: k = crossoversinglepoint([1 2],[],2,[],[],"
        "[1 2;3 4])", (-1, 1))
    add("crossovertwopoint", b_cross_two,
        "kids = crossovertwopoint(parents,options,nvars,"
        "problem,thisScore,thisPopulation)\nتقاطع دونقطه‌ای.\n"
        "مثال: k = crossovertwopoint([1 2],[],3,[],[],"
        "[1 2 3;4 5 6])", (-1, 1))
    add("crossoverintermediate", b_cross_intermediate,
        "kids = crossoverintermediate(parents,options,nvars,"
        "problem,thisScore,thisPopulation[,ratio])\n"
        "child = parent1 + rand*ratio*(parent2-parent1)، "
        "ratio پیش‌فرض ۱.\n"
        "مثال: k = crossoverintermediate([1 2],[],2,[],[],"
        "[0 0;1 1])", (-1, 1))
    add("crossoverarithmetic", b_cross_arithmetic,
        "kids = crossoverarithmetic(parents,options,nvars,"
        "problem,thisScore,thisPopulation)\nمیانگین حسابی "
        "وزن‌دار دو والد؛ همیشه شدنی خطی.\n"
        "مثال: k = crossoverarithmetic([1 2],[],2,[],[],"
        "[0 0;1 1])", (-1, 1))
    add("crossoverheuristic", b_cross_heuristic,
        "kids = crossoverheuristic(parents,options,nvars,"
        "problem,thisScore,thisPopulation[,ratio])\n"
        "child = worse + ratio*(better-worse)، ratio پیش‌فرض "
        "۱٫۲.\nمثال: k = crossoverheuristic([1 2],[],2,[],"
        "[0;1],[1 1;0 0])", (-1, 1))
    add("crossoverlaplace", b_cross_laplace,
        "kids = crossoverlaplace(parents,options,nvars,"
        "problem,thisScore,thisPopulation)\nتقاطع لاپلاس: "
        "p + bl*abs(p1-p2) با bl از توزیع لاپلاس.\n"
        "مثال: k = crossoverlaplace([1 2],[],2,[],[],"
        "[0 0;1 1])", (-1, 1))
    add("temperatureexp", make_temperature("exp"),
        "T = temperatureexp(optimValues,options)\n"
        "T = InitialTemperature*0.95^k.\n"
        "مثال: T = temperatureexp(struct('k',2),[])", (-1, 1))
    add("temperaturefast", make_temperature("fast"),
        "T = temperaturefast(optimValues,options)\n"
        "T = InitialTemperature/k.\n"
        "مثال: T = temperaturefast(struct('k',2),[])", (-1, 1))
    add("temperatureboltz", make_temperature("boltz"),
        "T = temperatureboltz(optimValues,options)\n"
        "T = InitialTemperature/log(k).\n"
        "مثال: T = temperatureboltz(struct('k',2),[])", (-1, 1))
    add("annealingfast", make_annealing("fast"),
        "newx = annealingfast(optimValues,problem)\nگام با طول "
        "دما و جهت یکنواخت تصادفی، درون کران‌ها.\n"
        "مثال: y = annealingfast(struct('x',[0 0],"
        "'temperature',[1 1]),[])", (-1, 1))
    add("annealingboltz", make_annealing("boltz"),
        "newx = annealingboltz(optimValues,problem)\nگام با "
        "طول جذر دما و جهت یکنواخت تصادفی، درون کران‌ها.\n"
        "مثال: y = annealingboltz(struct('x',[0 0],"
        "'temperature',[1 1]),[])", (-1, 1))
    add("acceptancesa", b_accept_sa,
        "accept = acceptancesa(optimValues,newx,newfval)\n"
        "بهبود همیشه پذیرفته و بدترشدن با احتمال "
        "1/(1+exp(delta/max(T))).\n"
        "مثال: a = acceptancesa(struct('fval',1,"
        "'temperature',10),[0 0],0)", (-1, 1))
    return S
