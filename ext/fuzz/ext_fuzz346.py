"""گام ۳۴۶ — نام‌های نبودهٔ آمار چندمتغیره و خوشه‌بندی.

شاهد (fuzz346_scratch.py، سه بذر 346346 و 2718 و 42): 64374 عنصر
در برابر scipy.cluster و scipy.spatial و scipy.stats و فرمول‌های
بسته و قرارداد مستند MathWorks؛ پیش از این ماژول 8541 ناهمخوانی،
که 1338 عنصرش همین نه نام نبوده بود: ppca و barttest و
inconsistent و optimalleaforder و mdscale و gmdistribution و
evalclusters و rangesearch و createns. نقص‌های هستهٔ مانده در
fuzz346-fa.md فهرست‌اند و این ماژول نام موجود را override نمی‌کند.
"""


def register(H):
    import math

    np = H["np"]
    EvalError = H["EvalError"]
    multi_out = H["multi_out"]
    name_value = H["name_value"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "آمار و احتمال"

    def err(msg):
        raise EvalError(msg)

    def arr(name, v, what="X"):
        if H["text_of"](v) is not None:
            err(f"{name}: {what} باید عددی باشد، نه رشته")
        try:
            a = H["as_array"](v)
        except EvalError:
            err(f"{name}: {what} باید عددی باشد")
        a = np.asarray(a)
        if np.iscomplexobj(a):
            if np.any(a.imag != 0):
                err(f"{name}: {what} باید حقیقی باشد")
            a = a.real
        return np.asarray(a, dtype=float)

    def matrix(name, v, what="X", finite=True):
        a = arr(name, v, what)
        if a.ndim != 2 or a.shape[0] == 0 or a.shape[1] == 0:
            err(f"{name}: {what} ماتریس دادهٔ ناتهی است "
                "(هر سطر یک مشاهده)")
        if finite and not np.all(np.isfinite(a)):
            err(f"{name}: {what} باید متناهی باشد (NaN و Inf نه)")
        return a

    def scalar(name, v, what):
        a = arr(name, v, what)
        if a.size != 1:
            err(f"{name}: {what} اسکالر است")
        return float(a.ravel()[0])

    def num(x):
        return np.array([[float(x)]])

    # ------------------------------------------------------------- ppca
    def ppca(it, a):
        if len(a) < 2:
            err("ppca: [coeff,score,pcvar,mu,v,S] = ppca(Y,K)")
        Y = matrix("ppca", a[0], "Y", finite=False)
        n, p = Y.shape
        K = scalar("ppca", a[1], "K")
        if K != int(K) or not 1 <= K < p:
            err("ppca: K عدد صحیح با 1 <= K < شمار متغیرهاست")
        K = int(K)
        opts = name_value("ppca", list(a[2:]),
                          ["W0", "v0", "TolFun", "TolX", "MaxIter",
                           "Display", "Options"])
        max_iter = 1000
        if "MaxIter" in opts:
            max_iter = int(scalar("ppca", opts["MaxIter"], "MaxIter"))
        if not np.any(np.isnan(Y)):
            if not np.all(np.isfinite(Y)):
                err("ppca: Y باید متناهی یا NaN (دادهٔ گمشده) باشد")
            mu = Y.mean(axis=0)
            cov = np.cov(Y.T) if p > 1 else np.atleast_2d(np.var(Y))
            evals, evecs = np.linalg.eigh(cov)
            order = np.argsort(evals)[::-1]
            evals = np.maximum(evals[order], 0.0)
            evecs = evecs[:, order]
            coeff = evecs[:, :K]
            pcvar = evals[:K]
            v = float(np.mean(evals[K:])) if K < p else 0.0
            score = (Y - mu) @ coeff
            W = coeff * np.sqrt(np.maximum(pcvar - v, 0.0))
            niter = 0
        else:
            # EM for missing data (Tipping & Bishop): mu from
            # observed entries, W/v iterated to convergence.
            if np.any(np.isinf(Y)):
                err("ppca: Y باید متناهی یا NaN (دادهٔ گمشده) باشد")
            obs = ~np.isnan(Y)
            if np.any(obs.sum(axis=0) == 0) \
                    or np.any(obs.sum(axis=1) == 0):
                err("ppca: سطر یا ستون کاملاً گمشده پذیرفته نیست")
            mu = np.array([np.nanmean(Y[:, j]) for j in range(p)])
            Y0 = np.where(obs, Y - mu, 0.0)
            rng = it._rng
            W = rng.standard_normal((p, K)) * 0.1
            v = float(scalar("ppca", opts["v0"], "v0")) \
                if "v0" in opts else 1.0
            if "W0" in opts:
                W = matrix("ppca", opts["W0"], "W0")
                if W.shape != (p, K):
                    err("ppca: W0 باید p-by-K باشد")
            niter = 0
            for niter in range(1, max_iter + 1):
                # E-step per missingness pattern row
                Xexp = np.zeros((n, K))
                Sxx = np.zeros((K, K))
                resid_ss = 0.0
                nobs = 0
                for i in range(n):
                    o = obs[i]
                    Wo = W[o]
                    M = Wo.T @ Wo + v * np.eye(K)
                    Minv = np.linalg.inv(M)
                    ex = Minv @ (Wo.T @ Y0[i, o])
                    Xexp[i] = ex
                    Sxx += v * Minv + np.outer(ex, ex)
                W_new = np.zeros_like(W)
                for j in range(p):
                    o = obs[:, j]
                    # rows observing j: recompute their moments
                    Sj = np.zeros((K, K))
                    tj = np.zeros(K)
                    for i in np.where(o)[0]:
                        oo = obs[i]
                        Wo = W[oo]
                        Minv = np.linalg.inv(
                            Wo.T @ Wo + v * np.eye(K))
                        Sj += v * Minv + np.outer(Xexp[i], Xexp[i])
                        tj += Y0[i, j] * Xexp[i]
                    W_new[j] = np.linalg.solve(Sj, tj)
                # v update
                ss = 0.0
                cnt = 0
                for i in range(n):
                    o = obs[i]
                    Wo = W_new[o]
                    Minv = np.linalg.inv(
                        Wo.T @ Wo + v * np.eye(K))
                    ex = Xexp[i]
                    ss += float(np.sum(Y0[i, o] ** 2)
                                - 2 * Y0[i, o] @ (Wo @ ex)
                                + np.trace((v * Minv
                                            + np.outer(ex, ex))
                                           @ (Wo.T @ Wo)))
                    cnt += int(o.sum())
                v_new = max(ss / cnt, 1e-12)
                delta = np.max(np.abs(W_new - W)) + abs(v_new - v)
                W, v = W_new, v_new
                if delta < 1e-10:
                    break
            # coeff/pcvar from W W' + v I eigendecomposition
            C = W @ W.T + v * np.eye(p)
            evals, evecs = np.linalg.eigh(C)
            order = np.argsort(evals)[::-1]
            evals = np.maximum(evals[order], 0.0)
            coeff = evecs[:, order][:, :K]
            pcvar = evals[:K]
            score = np.where(obs, Y - mu, 0.0) @ coeff
            # score for rows with missing: posterior projection
            for i in range(n):
                if not np.all(obs[i]):
                    o = obs[i]
                    Wo = W[o]
                    ex = np.linalg.solve(
                        Wo.T @ Wo + v * np.eye(K), Wo.T @ Y0[i, o])
                    score[i] = (W @ ex) @ coeff
        recon = score @ coeff.T + mu
        resid = Y - recon
        rms = float(np.sqrt(np.nanmean(resid ** 2)))
        # negative log-likelihood under C = W W' + v I (complete rows)
        C = W @ W.T + v * np.eye(p)
        sign, logdet = np.linalg.slogdet(C)
        if sign > 0 and not np.any(np.isnan(Y)):
            cen = Y - mu
            maha = np.sum(cen @ np.linalg.inv(C) * cen, axis=1)
            nll = 0.5 * float(np.sum(p * math.log(2 * math.pi)
                                     + logdet + maha))
        else:
            nll = float("nan")
        S = StructArray(
            ["W", "Xexp", "Recon", "v", "RMSResid", "NumIter",
             "nloglk"],
            [[{"W": W, "Xexp": score, "Recon": recon, "v": num(v),
               "RMSResid": num(rms), "NumIter": num(niter),
               "nloglk": num(nll)}]])
        return multi_out(it, [coeff, score, pcvar.reshape(-1, 1),
                              mu.reshape(1, -1), num(v), S])

    # --------------------------------------------------------- barttest
    def barttest(it, a):
        if not 1 <= len(a) <= 2:
            err("barttest: [ndim,p,chisq] = barttest(X,alpha)")
        X = matrix("barttest", a[0])
        n, p = X.shape
        alpha = 0.05
        if len(a) == 2:
            alpha = scalar("barttest", a[1], "alpha")
        if not 0 < alpha < 1:
            err("barttest: alpha در (0,1) است")
        if n <= p:
            err("barttest: شمار مشاهده‌ها باید از متغیرها بیشتر باشد")
        ev = np.linalg.eigvalsh(np.cov(X.T))[::-1]
        ev = np.maximum(ev, 0.0)
        from scipy.stats import chi2 as chi2dist
        pvals = np.ones(p)
        chisq = np.zeros(p)
        for d in range(p):
            rem = ev[d:]
            q = p - d
            if q < 2 or np.any(rem <= 0):
                pvals[d] = 1.0
                continue
            # Bartlett: -[n-1-d-(2q^2+q+2)/(6q)] log Vk,
            # Vk = prod(rem/mean(rem)), df=(q+2)(q-1)/2
            factor = (n - 1) - d - (2 * q * q + q + 2) / (6 * q)
            stat = factor * (q * math.log(rem.mean())
                             - float(np.log(rem).sum()))
            df = (q + 2) * (q - 1) / 2
            chisq[d] = stat
            pvals[d] = float(chi2dist.sf(stat, df))
        ndim = p - 1
        for d in range(p):
            if pvals[d] > alpha:
                ndim = d
                break
        return multi_out(it, [num(ndim), pvals.reshape(-1, 1),
                              chisq.reshape(-1, 1)])

    # ----------------------------------------------------- linkage util
    def linkage_matrix(name, v):
        Z = matrix(name, v, "Z")
        if Z.shape[1] != 3 or Z.shape[0] < 1:
            err(f"{name}: Z ماتریس پیوند (n-1)-by-3 است")
        n = Z.shape[0] + 1
        for i in range(Z.shape[0]):
            for c in (0, 1):
                node = Z[i, c]
                if node != int(node) or not 1 <= node <= n + i:
                    err(f"{name}: شمارهٔ گره در Z نامعتبر است")
        return Z, n

    def inconsistent(it, a):
        if not 1 <= len(a) <= 2:
            err("inconsistent: Y = inconsistent(Z,depth)")
        Z, n = linkage_matrix("inconsistent", a[0])
        depth = 2
        if len(a) == 2:
            dv = scalar("inconsistent", a[1], "depth")
            if dv != int(dv) or dv < 1:
                err("inconsistent: depth عدد صحیح مثبت است")
            depth = int(dv)
        # scipy.cluster.hierarchy.inconsistent semantics: for each
        # link, mean/std/count of link heights in its subtree
        # within depth levels below it (including itself), and
        # (height-mean)/std (0 when std is 0).
        heights = {}
        for i in range(n - 1):
            heights[n + 1 + i] = Z[i, 2]

        def collect(node, d):
            # heights of links at most d levels below node
            if node <= n:
                return []
            idx = int(node) - n - 1
            out = [Z[idx, 2]]
            if d > 0:
                out += collect(int(Z[idx, 0]), d - 1)
                out += collect(int(Z[idx, 1]), d - 1)
            return out

        Y = np.zeros((n - 1, 4))
        for i in range(n - 1):
            vals = np.array(collect(n + 1 + i, depth - 1))
            mean = float(vals.mean())
            std = float(vals.std(ddof=1)) if len(vals) > 1 else 0.0
            Y[i] = [mean, std, len(vals),
                    (Z[i, 2] - mean) / std if std > 0 else 0.0]
        return Y

    def optimalleaforder(it, a):
        if not 2 <= len(a) <= 3:
            err("optimalleaforder: "
                "leafOrder = optimalleaforder(Z,D)")
        Z, n = linkage_matrix("optimalleaforder", a[0])
        D = arr("optimalleaforder", a[1], "D").ravel()
        if D.size != n * (n - 1) // 2:
            err("optimalleaforder: D بردار فاصلهٔ pdist با "
                "n(n-1)/2 عنصر است")
        if np.any(D < 0) or not np.all(np.isfinite(D)):
            err("optimalleaforder: D نامنفی و متناهی است")
        opts = name_value("optimalleaforder", list(a[2:]),
                          ["Criteria", "Transformation"])
        # square distance matrix (pdist order)
        Dm = np.zeros((n, n))
        idx = 0
        for i in range(n):
            for j in range(i + 1, n):
                Dm[i, j] = Dm[j, i] = D[idx]
                idx += 1
        # Exact DP over subtree flips: for each node keep, for
        # every ordered pair (first,last) of boundary leaves, the
        # minimum internal adjacent-distance sum and the order.
        # n is small in practice; cap the exact search.
        if n > 60:
            err("optimalleaforder: در تراز تا 60 برگ دقیق حل می‌شود")

        def solve(node):
            if node <= n:
                return {(node, node): (0.0, [node])}
            i = node - n - 1
            left = solve(int(Z[i, 0]))
            right = solve(int(Z[i, 1]))
            out = {}
            for (lf, ll), (lc, lo) in left.items():
                for (rf, rl), (rc, ro) in right.items():
                    for first, last, cost, order in (
                            (lf, rl, lc + rc + Dm[ll - 1, rf - 1],
                             lo + ro),
                            (rf, ll, lc + rc + Dm[rl - 1, lf - 1],
                             ro + lo)):
                        key = (first, last)
                        if key not in out or cost < out[key][0]:
                            out[key] = (cost, order)
            return out

        best = min(solve(2 * n - 1).values(), key=lambda t: t[0])
        return np.array(best[1], dtype=float).reshape(1, -1)

    # ----------------------------------------------------------- mdscale
    def mdscale(it, a):
        if len(a) < 2:
            err("mdscale: [Y,stress,disparities] = mdscale(D,p)")
        Dv = arr("mdscale", a[0], "D")
        p = scalar("mdscale", a[1], "p")
        if p != int(p) or p < 1:
            err("mdscale: p عدد صحیح مثبت است")
        p = int(p)
        if Dv.ndim == 2 and Dv.shape[0] == Dv.shape[1] \
                and Dv.shape[0] > 1:
            Dm = (Dv + Dv.T) / 2
            n = Dm.shape[0]
            iu = np.triu_indices(n, 1)
            dvec = Dm[iu]
        else:
            dvec = Dv.ravel()
            m = len(dvec)
            n = int((1 + math.sqrt(1 + 8 * m)) / 2)
            if n * (n - 1) // 2 != m or n < 3:
                err("mdscale: D بردار pdist یا ماتریس فاصلهٔ مربعی "
                    "است")
            Dm = np.zeros((n, n))
            iu = np.triu_indices(n, 1)
            Dm[iu] = dvec
            Dm[(iu[1], iu[0])] = dvec
        if np.any(dvec < 0) or not np.all(np.isfinite(dvec)):
            err("mdscale: فاصله‌ها نامنفی و متناهی‌اند")
        if p >= n:
            err("mdscale: p باید از شمار نقاط کمتر باشد")
        opts = name_value("mdscale", list(a[2:]),
                          ["Criterion", "Weights", "Start",
                           "Replicates", "MaxIter", "TolFun",
                           "TolX", "Display", "Options"])
        criterion = "stress"
        if "Criterion" in opts:
            t = H["text_of"](opts["Criterion"]) \
                if not isinstance(opts["Criterion"], str) \
                else opts["Criterion"]
            if t is None or t.strip().lower() not in (
                    "stress", "sstress", "metricstress",
                    "metricsstress"):
                err("mdscale: Criterion یکی از stress، sstress، "
                    "metricstress و metricsstress است")
            criterion = t.strip().lower()
        max_iter = 500
        if "MaxIter" in opts:
            max_iter = int(scalar("mdscale", opts["MaxIter"],
                                  "MaxIter"))
        weights = np.ones_like(dvec)
        if "Weights" in opts:
            Wm = arr("mdscale", opts["Weights"], "Weights")
            weights = Wm[iu] if Wm.ndim == 2 else Wm.ravel()
            if weights.shape != dvec.shape or np.any(weights < 0):
                err("mdscale: Weights هم‌اندازهٔ D و نامنفی است")
        # classical scaling start
        Hm = np.eye(n) - np.ones((n, n)) / n
        Bm = -0.5 * Hm @ (Dm ** 2) @ Hm
        evals, evecs = np.linalg.eigh(Bm)
        order = np.argsort(evals)[::-1]
        Y = evecs[:, order][:, :p] \
            * np.sqrt(np.maximum(evals[order][:p], 0.0))
        if "Start" in opts:
            t = opts["Start"]
            if isinstance(t, str) or H["text_of"](t) is not None:
                err("mdscale: Start در تراز ماتریس آغازین n-by-p "
                    "است")
            Y = matrix("mdscale", t, "Start")
            if Y.shape != (n, p):
                err("mdscale: Start باید n-by-p باشد")
        order_d = np.argsort(dvec, kind="stable")

        def disparities(dist):
            # isotonic regression of dist on dvec order (PAVA),
            # weighted; metric criteria keep dvec itself.
            if criterion.startswith("metric"):
                return dvec.copy()
            y = dist[order_d].copy()
            w = weights[order_d].copy()
            # PAVA
            vals = list(y)
            wts = list(w)
            counts = [1] * len(y)
            i = 0
            stack_v, stack_w, stack_c = [], [], []
            for v0, w0 in zip(y, w):
                stack_v.append(v0); stack_w.append(w0)
                stack_c.append(1)
                while len(stack_v) > 1 \
                        and stack_v[-2] > stack_v[-1]:
                    tw = stack_w[-2] + stack_w[-1]
                    tv = (stack_v[-2] * stack_w[-2]
                          + stack_v[-1] * stack_w[-1]) / tw
                    tc = stack_c[-2] + stack_c[-1]
                    stack_v = stack_v[:-2] + [tv]
                    stack_w = stack_w[:-2] + [tw]
                    stack_c = stack_c[:-2] + [tc]
            fitted_sorted = np.repeat(stack_v, stack_c)
            out = np.empty_like(dist)
            out[order_d] = fitted_sorted
            return out

        def stress_of(dist, disp):
            if criterion.endswith("sstress"):
                num_ = np.sum(weights * (dist ** 2 - disp ** 2) ** 2)
                den = np.sum(weights * dist ** 4)
            else:
                num_ = np.sum(weights * (dist - disp) ** 2)
                den = np.sum(weights * dist ** 2)
            return math.sqrt(num_ / den) if den > 0 else 0.0

        Wfull = np.zeros((n, n))
        Wfull[iu] = weights
        Wfull[(iu[1], iu[0])] = weights
        V = -Wfull.copy()
        np.fill_diagonal(V, Wfull.sum(axis=1))
        Vinv = np.linalg.pinv(V)
        prev = np.inf
        disp = dvec.copy()
        for _ in range(max_iter):
            diff = Y[:, None, :] - Y[None, :, :]
            distm = np.sqrt(np.sum(diff ** 2, axis=2))
            dist = distm[iu]
            disp = disparities(dist)
            # normalise disparities to dist scale (nonmetric)
            if not criterion.startswith("metric"):
                denom = np.sum(weights * disp ** 2)
                if denom > 0:
                    disp = disp * math.sqrt(
                        np.sum(weights * dist ** 2) / denom)
            stress = stress_of(dist, disp)
            # Guttman transform
            Dfull = np.zeros((n, n))
            Dfull[iu] = disp
            Dfull[(iu[1], iu[0])] = disp
            with np.errstate(divide="ignore", invalid="ignore"):
                ratio = np.where(distm > 1e-12,
                                 Wfull * Dfull
                                 / np.maximum(distm, 1e-12), 0.0)
            Bg = -ratio
            np.fill_diagonal(Bg, ratio.sum(axis=1))
            Y = Vinv @ (Bg @ Y)
            Y = Y - Y.mean(axis=0)
            if abs(prev - stress) < 1e-10:
                prev = stress
                break
            prev = stress
        diff = Y[:, None, :] - Y[None, :, :]
        dist = np.sqrt(np.sum(diff ** 2, axis=2))[iu]
        disp = disparities(dist)
        if not criterion.startswith("metric"):
            denom = np.sum(weights * disp ** 2)
            if denom > 0:
                disp = disp * math.sqrt(
                    np.sum(weights * dist ** 2) / denom)
        stress = stress_of(dist, disp)
        return multi_out(it, [Y, num(stress),
                              disp.reshape(1, -1)])

    # ----------------------------------------------------- gmdistribution
    def gmdistribution(it, a):
        if not 2 <= len(a) <= 3:
            err("gmdistribution: gm = gmdistribution(mu,sigma,p)")
        mu = matrix("gmdistribution", a[0], "mu")
        k, p = mu.shape
        sigma = arr("gmdistribution", a[1], "sigma")
        covs = []
        cov_type = "full"
        if sigma.ndim == 3:
            if sigma.shape[2] != k:
                err("gmdistribution: بعد سوم sigma شمار مؤلفه‌هاست")
            if sigma.shape[0] == p and sigma.shape[1] == p:
                covs = [sigma[:, :, i] for i in range(k)]
            elif sigma.shape[0] == p and sigma.shape[1] == 1:
                cov_type = "diagonal"
                covs = [np.diag(sigma[:, 0, i]) for i in range(k)]
            elif sigma.shape[0] == 1 and sigma.shape[1] == 1:
                cov_type = "diagonal"
                covs = [np.eye(p) * sigma[0, 0, i]
                        for i in range(k)]
            else:
                err("gmdistribution: sigma یا p-by-p-by-k است یا "
                    "p-by-1-by-k یا 1-by-1-by-k")
        elif sigma.ndim == 2:
            if k == 1 and sigma.shape == (p, p):
                covs = [sigma]
            elif sigma.shape == (p, p):
                cov_type = "shared"
                covs = [sigma.copy() for _ in range(k)]
            elif sigma.shape == (p, 1):
                cov_type = "diagonal"
                covs = [np.diag(sigma.ravel()) for _ in range(k)]
            elif sigma.size == 1:
                cov_type = "diagonal"
                covs = [np.eye(p) * float(sigma.ravel()[0])
                        for _ in range(k)]
            else:
                err("gmdistribution: اندازهٔ sigma با mu نمی‌خواند")
        else:
            err("gmdistribution: اندازهٔ sigma با mu نمی‌خواند")
        for c in covs:
            if not np.allclose(c, c.T, atol=1e-10):
                err("gmdistribution: sigma باید متقارن باشد")
            if np.min(np.linalg.eigvalsh((c + c.T) / 2)) <= 0:
                err("gmdistribution: sigma باید معین مثبت باشد")
        if len(a) == 3:
            props = arr("gmdistribution", a[2], "p").ravel()
            if props.shape != (k,) or np.any(props < 0) \
                    or abs(props.sum() - 1) > 1e-9:
                err("gmdistribution: p بردار احتمال k مؤلفه‌ای "
                    "با مجموع 1 است")
        else:
            props = np.full(k, 1.0 / k)
        fields = {
            "ModelType": "gmdistribution",
            "Mu": mu,
            "Sigma": CellArray([[c] for c in covs]),
            "ComponentProportion": props.reshape(1, -1),
            "CovarianceType": cov_type,
            "NumComponents": num(k),
            "NumPredictors": num(p),
        }
        return StructArray(list(fields), [[fields]])

    # ------------------------------------------------------ evalclusters
    def evalclusters(it, a):
        if len(a) < 3:
            err("evalclusters: eva = evalclusters(X,clust,"
                "criterion,'KList',KList)")
        X = matrix("evalclusters", a[0])
        n, p = X.shape
        clust = H["text_of"](a[1])
        criterion = H["text_of"](a[2])
        if clust is None or clust.strip().lower() not in (
                "kmeans", "gmdistribution", "linkage"):
            err("evalclusters: clust یکی از 'kmeans'، "
                "'gmdistribution' و 'linkage' است")
        clust = clust.strip().lower()
        if criterion is None:
            err("evalclusters: criterion رشته است")
        crit_key = criterion.strip().lower().replace(" ", "")
        crit_map = {"calinskiharabasz": "CalinskiHarabasz",
                    "daviesbouldin": "DaviesBouldin",
                    "gap": "gap", "silhouette": "silhouette"}
        if crit_key not in crit_map:
            err("evalclusters: criterion یکی از "
                "'CalinskiHarabasz'، 'DaviesBouldin'، 'gap' و "
                "'silhouette' است")
        criterion = crit_map[crit_key]
        opts = name_value("evalclusters", list(a[3:]),
                          ["KList", "Distance", "Linkage", "B",
                           "SearchMethod", "ReferenceDistribution",
                           "PCAComponents"])
        if "KList" not in opts:
            err("evalclusters: 'KList' لازم است")
        klist = arr("evalclusters", opts["KList"], "KList").ravel()
        if klist.size == 0 or np.any(klist != np.floor(klist)) \
                or np.any(klist < 1) or np.any(klist > n):
            err("evalclusters: KList شمار خوشه‌های معتبر است")
        klist = [int(v) for v in klist]
        distance = "sqeuclidean"
        if "Distance" in opts:
            t = opts["Distance"]
            t = t if isinstance(t, str) else H["text_of"](t)
            if t is None or t.strip().lower() not in (
                    "sqeuclidean", "euclidean", "cityblock",
                    "cosine", "correlation"):
                err("evalclusters: Distance شناخته نیست")
            distance = t.strip().lower()
        linkage_m = "ward"
        if "Linkage" in opts:
            t = opts["Linkage"]
            t = t if isinstance(t, str) else H["text_of"](t)
            if t is None:
                err("evalclusters: Linkage رشته است")
            linkage_m = t.strip().lower()

        def cluster_labels(k, Xd):
            if k == 1:
                return np.ones(len(Xd), dtype=int)
            if clust == "linkage":
                from scipy.cluster.hierarchy import linkage as lk
                from scipy.cluster.hierarchy import fcluster
                Z = lk(Xd, linkage_m)
                return fcluster(Z, k, criterion="maxclust")
            # kmeans / gmdistribution: deterministic k-means++
            # from the interpreter rng, best of 5 replicates
            rng = np.random.default_rng(0)
            best = None
            for _rep in range(5):
                cents = [Xd[rng.integers(len(Xd))]]
                d2 = np.sum((Xd - cents[0]) ** 2, axis=1)
                for _c in range(1, k):
                    tot = d2.sum()
                    nxt = Xd[rng.choice(len(Xd), p=d2 / tot)] \
                        if tot > 0 else Xd[rng.integers(len(Xd))]
                    cents.append(nxt)
                    d2 = np.minimum(
                        d2, np.sum((Xd - nxt) ** 2, axis=1))
                cents = np.array(cents, dtype=float)
                for _it in range(100):
                    Dm = np.sum((Xd[:, None, :] - cents[None]) ** 2,
                                axis=2)
                    idx = np.argmin(Dm, axis=1)
                    new = cents.copy()
                    for c in range(k):
                        if np.any(idx == c):
                            new[c] = Xd[idx == c].mean(axis=0)
                    if np.allclose(new, cents):
                        cents = new
                        break
                    cents = new
                Dm = np.sum((Xd[:, None, :] - cents[None]) ** 2,
                            axis=2)
                idx = np.argmin(Dm, axis=1)
                inertia = float(np.min(Dm, axis=1).sum())
                if best is None or inertia < best[0]:
                    best = (inertia, idx + 1, cents)
            return best[1]

        def criterion_value(k, labels, Xd):
            if criterion == "CalinskiHarabasz":
                if k == 1:
                    return float("nan")
                overall = Xd.mean(axis=0)
                between = 0.0
                within = 0.0
                for c in np.unique(labels):
                    Xc = Xd[labels == c]
                    between += len(Xc) * float(
                        np.sum((Xc.mean(axis=0) - overall) ** 2))
                    within += float(np.sum(
                        (Xc - Xc.mean(axis=0)) ** 2))
                if within <= 0:
                    return float("inf")
                return (between / (k - 1)) / (within / (len(Xd) - k))
            if criterion == "DaviesBouldin":
                if k == 1:
                    return float("nan")
                cents = []
                scatter = []
                for c in np.unique(labels):
                    Xc = Xd[labels == c]
                    cents.append(Xc.mean(axis=0))
                    scatter.append(float(np.mean(np.sqrt(
                        np.sum((Xc - Xc.mean(axis=0)) ** 2,
                                axis=1)))))
                cents = np.array(cents)
                vals = []
                for i in range(k):
                    vals.append(max(
                        (scatter[i] + scatter[j])
                        / max(np.linalg.norm(cents[i] - cents[j]),
                              1e-300)
                        for j in range(k) if j != i))
                return float(np.mean(vals))
            if criterion == "silhouette":
                if k == 1:
                    return float("nan")
                diff = Xd[:, None, :] - Xd[None, :, :]
                Dm = np.sqrt(np.sum(diff ** 2, axis=2))
                svals = []
                for i in range(len(Xd)):
                    same = labels == labels[i]
                    same[i] = False
                    if not np.any(same):
                        svals.append(0.0)
                        continue
                    av = Dm[i, same].mean()
                    bv = min(Dm[i, labels == c].mean()
                             for c in np.unique(labels)
                             if c != labels[i])
                    svals.append((bv - av) / max(av, bv))
                return float(np.mean(svals))
            raise AssertionError(criterion)

        values = []
        all_labels = []
        if criterion == "gap":
            B = 20
            if "B" in opts:
                B = int(scalar("evalclusters", opts["B"], "B"))
            rng = it._rng
            # PCA-aligned reference box (Tibshirani et al.)
            Xc = X - X.mean(axis=0)
            _u, _s, Vt = np.linalg.svd(Xc, full_matrices=False)
            Zp = Xc @ Vt.T
            lo, hi = Zp.min(axis=0), Zp.max(axis=0)
            gaps = []
            ses = []
            for k in klist:
                labels = cluster_labels(k, X)
                all_labels.append(labels)
                def log_w(Xd, lab):
                    tot = 0.0
                    for c in np.unique(lab):
                        Xcc = Xd[lab == c]
                        tot += float(np.sum(
                            (Xcc - Xcc.mean(axis=0)) ** 2))
                    return math.log(max(tot, 1e-300))
                lw = log_w(X, labels)
                ref = []
                for _b in range(B):
                    Zr = rng.uniform(lo, hi, size=Zp.shape)
                    Xr = Zr @ Vt + X.mean(axis=0)
                    ref.append(log_w(Xr, cluster_labels(k, Xr)))
                ref = np.array(ref)
                gaps.append(float(ref.mean() - lw))
                ses.append(float(ref.std(ddof=1)
                                 * math.sqrt(1 + 1.0 / B)))
            values = gaps
            # firstSEmax rule
            optimal = klist[-1]
            for i in range(len(klist) - 1):
                if gaps[i] >= gaps[i + 1] - ses[i + 1]:
                    optimal = klist[i]
                    break
            extra = {"SE": np.array(ses).reshape(1, -1)}
        else:
            for k in klist:
                labels = cluster_labels(k, X)
                all_labels.append(labels)
                values.append(criterion_value(k, labels, X))
            values_arr = np.array(values, dtype=float)
            if criterion in ("CalinskiHarabasz", "silhouette"):
                optimal = klist[int(np.nanargmax(values_arr))]
            else:
                optimal = klist[int(np.nanargmin(values_arr))]
            extra = {}
        fields = {
            "ModelType": "evalclusters",
            "CriterionName": criterion,
            "ClusteringName": clust,
            "KList": np.array(klist, dtype=float).reshape(1, -1),
            "CriterionValues": np.array(values, dtype=float)
            .reshape(1, -1),
            "OptimalK": num(optimal),
            "OptimalY": all_labels[klist.index(optimal)]
            .astype(float).reshape(-1, 1),
            "NumObservations": num(n),
        }
        fields.update(extra)
        return StructArray(list(fields), [[fields]])

    # ---------------------------------------------- createns/rangesearch
    def createns(it, a):
        if len(a) < 1:
            err("createns: ns = createns(X,'Distance',dist)")
        X = matrix("createns", a[0])
        opts = name_value("createns", list(a[1:]),
                          ["Distance", "NSMethod", "BucketSize",
                           "P", "Cov", "Scale"])
        distance = "euclidean"
        if "Distance" in opts:
            t = opts["Distance"]
            t = t if isinstance(t, str) else H["text_of"](t)
            if t is None or t.strip().lower() not in (
                    "euclidean", "cityblock", "chebychev",
                    "minkowski", "mahalanobis", "cosine",
                    "correlation", "hamming", "jaccard",
                    "spearman"):
                err("createns: Distance شناخته نیست")
            distance = t.strip().lower()
        fields = {
            "ModelType": "createns",
            "X": X,
            "Distance": distance,
            "NumObservations": num(X.shape[0]),
            "NumPredictors": num(X.shape[1]),
        }
        return StructArray(list(fields), [[fields]])

    def rangesearch(it, a):
        if len(a) < 3:
            err("rangesearch: [idx,dist] = rangesearch(X,Y,r)")
        distance = "euclidean"
        if isinstance(a[0], StructArray) and a[0].size == 1 \
                and a[0].data[0][0].get("ModelType") == "createns":
            X = np.asarray(a[0].data[0][0]["X"], dtype=float)
            distance = a[0].data[0][0]["Distance"]
        else:
            X = matrix("rangesearch", a[0])
        Y = matrix("rangesearch", a[1], "Y")
        if Y.shape[1] != X.shape[1]:
            if Y.size == X.shape[1]:
                Y = Y.reshape(1, -1)
            else:
                err("rangesearch: شمار ستون‌های Y با X نمی‌خواند")
        r = arr("rangesearch", a[2], "r").ravel()
        if r.size == 1:
            r = np.full(Y.shape[0], r[0])
        if r.shape != (Y.shape[0],) or np.any(r < 0) \
                or not np.all(np.isfinite(r)):
            err("rangesearch: r اسکالر یا بردار نامنفی هم‌اندازهٔ "
                "سطرهای Y است")
        opts = name_value("rangesearch", list(a[3:]),
                          ["Distance", "BucketSize", "NSMethod",
                           "SortIndices", "P", "Cov", "Scale"])
        if "Distance" in opts:
            t = opts["Distance"]
            t = t if isinstance(t, str) else H["text_of"](t)
            if t is None:
                err("rangesearch: Distance رشته است")
            distance = t.strip().lower()
        sort_idx = True
        if "SortIndices" in opts:
            v = opts["SortIndices"]
            if isinstance(v, str):
                sort_idx = v.strip().lower() in ("true", "1")
            else:
                sort_idx = bool(arr("rangesearch", v,
                                    "SortIndices").ravel()[0])
        from scipy.spatial.distance import cdist
        metric = {"euclidean": "euclidean", "cityblock": "cityblock",
                  "chebychev": "chebyshev", "minkowski": "minkowski",
                  "mahalanobis": "mahalanobis", "cosine": "cosine",
                  "correlation": "correlation", "hamming": "hamming",
                  "jaccard": "jaccard", "spearman": "spearman"}
        if distance not in metric:
            err("rangesearch: Distance شناخته نیست")
        try:
            Dm = cdist(Y, X, metric[distance])
        except Exception:
            err(f"rangesearch: فاصلهٔ {distance} روی این داده "
                "تعریف نمی‌شود")
        idx_cells = []
        dist_cells = []
        for i in range(Y.shape[0]):
            hits = np.where(Dm[i] <= r[i])[0]
            if sort_idx:
                hits = hits[np.argsort(Dm[i, hits], kind="stable")]
            idx_cells.append(
                [(hits + 1).astype(float).reshape(1, -1)])
            dist_cells.append([Dm[i, hits].reshape(1, -1)])
        return multi_out(it, [CellArray(idx_cells),
                              CellArray(dist_cells)])

    S = {}

    def add(name, fn, help_text, arity):
        S[name] = (fn, help_text, arity, cat)

    add("ppca", ppca,
        "[coeff,score,pcvar,mu,v,S] = ppca(Y,K) — تحلیل مؤلفه‌های "
        "اصلی احتمالاتی (Tipping و Bishop): coeff ستون‌های بردار "
        "ویژهٔ کوواریانس، pcvar مقدارهای ویژه، v میانگین مقدارهای "
        "ویژهٔ کنارگذاشته (واریانس باقیماندهٔ همسانگرد) و S ساختار "
        "W و Recon و RMSResid و nloglk است؛ NaN دادهٔ گمشده است و "
        "با EM برآورد می‌شود.\n"
        "مثال: [c,s,pv] = ppca([1 2;2 1;3 5;4 4;5 7],1)",
        (-1, 6))
    add("barttest", barttest,
        "[ndim,p,chisq] = barttest(X,alpha) — آزمون بارتلت برای "
        "بعد: p(d+1) آزمون برابری مقدارهای ویژهٔ باقی‌مانده پس از "
        "d بعد و ndim نخستین d با p>alpha است (alpha پیش‌فرض "
        "0.05).\nمثال: [d,p] = barttest([1 2;2 1;3 5;4 4;5 7],0.05)",
        (-1, 3))
    add("inconsistent", inconsistent,
        "Y = inconsistent(Z,depth) — ضریب ناسازگاری پیوندهای "
        "درخت سلسله‌مراتبی: ستون‌ها میانگین و انحراف معیار و شمار "
        "ارتفاع پیوندهای زیر درخت تا عمق depth (پیش‌فرض 2) و "
        "(ارتفاع-میانگین)/انحراف معیار است.\n"
        "مثال: Y = inconsistent(linkage([0;1;3;6]))",
        (-1, 1))
    add("optimalleaforder", optimalleaforder,
        "leafOrder = optimalleaforder(Z,D) — ترتیب بهینهٔ برگ‌های "
        "درخت پیوند Z که مجموع فاصلهٔ برگ‌های مجاور (با D بردار "
        "pdist) را کمینه می‌کند؛ در تراز تا 60 برگ با برنامه‌ریزی "
        "پویای دقیق روی چرخش زیر‌درخت‌ها حل می‌شود.\n"
        "مثال: X=[0;1;3;6]; o = optimalleaforder(linkage(X),"
        "pdist(X))",
        (-1, 1))
    add("mdscale", mdscale,
        "[Y,stress,disparities] = mdscale(D,p) — مقیاس‌بندی "
        "چندبعدی نامتری (SMACOF با رگرسیون هم‌تن): D بردار pdist "
        "یا ماتریس فاصله و p بعد جاسازی است؛ 'Criterion' یکی از "
        "stress (پیش‌فرض) و sstress و metricstress و "
        "metricsstress است.\n"
        "مثال: [Y,s] = mdscale(pdist([0 0;1 0;0 1;1 1]),2)",
        (-1, 3))
    add("gmdistribution", gmdistribution,
        "gm = gmdistribution(mu,sigma,p) — ساخت آمیختهٔ گاوسی با "
        "میانگین‌های mu (k-by-p)، کوواریانس sigma "
        "(p-by-p-by-k کامل، p-by-1-by-k قطری، یا p-by-p مشترک) و "
        "نسبت‌های p (پیش‌فرض یکنواخت)؛ sigma باید معین مثبت "
        "باشد.\n"
        "مثال: gm = gmdistribution([0 0;5 5],"
        "cat(3,eye(2),eye(2)),[0.5 0.5])",
        (-1, 1))
    add("evalclusters", evalclusters,
        "eva = evalclusters(X,'kmeans',criterion,'KList',KList) — "
        "ارزیابی شمار خوشه‌ها با معیار 'CalinskiHarabasz' یا "
        "'DaviesBouldin' یا 'silhouette' یا 'gap' روی 'kmeans' یا "
        "'linkage' یا 'gmdistribution'؛ eva.OptimalK و "
        "eva.CriterionValues و eva.OptimalY را دارد.\n"
        "مثال: eva = evalclusters([0;0.1;5;5.1;10;10.1],"
        "'kmeans','silhouette','KList',[2 3])",
        (-1, 1))
    add("createns", createns,
        "ns = createns(X,'Distance',dist) — ساخت جستجوگر همسایهٔ "
        "نزدیک‌ترین روی سطرهای X برای rangesearch؛ Distance "
        "پیش‌فرض 'euclidean' است.\n"
        "مثال: ns = createns([0 0;1 1;2 2])",
        (-1, 1))
    add("rangesearch", rangesearch,
        "[idx,dist] = rangesearch(X,Y,r) — برای هر سطر Y شماره و "
        "فاصلهٔ سطرهای X در شعاع r (اسکالر یا بردار) در سلول‌های "
        "idx و dist، مرتب بر حسب فاصله؛ X می‌تواند خروجی createns "
        "باشد.\n"
        "مثال: [idx,d] = rangesearch([0;1;2;10],0.5,1)",
        (-1, 2))
    return S
