"""Plan-2 step 349 (Lane 1): multivariate/clustering argument
contract; defects D1-D8 of fuzz346-fa.md (7203 of 64460
elements), all verified against the MathWorks documentation.

D1 cluster: 'Criterion','distance'|'inconsistent' (+ 'Depth',
   vector Cutoff/MaxClust, MaxClust with 'inconsistent').
D2 cmdscale: Y is n-by-p, p = number of positive eigenvalues
   (the core zero-padded Y to n-by-n).
D3 dendrogram: H is a vector of line handles (one per displayed
   link), p argument (0 = all leaves; p < n collapses lower
   branches), T the displayed leaf-node number of each
   observation, perm the displayed leaf order.  Display
   name-values Reorder/Labels/Orientation/ColorThreshold/
   ShowCut are validated; Reorder is honoured in T/perm.
D4 factoran: 'Xtype','data'|'covariance' with 'Nobs'; a
   covariance input is fitted by the same EM on the given
   matrix, F is [] and chisq/p need Nobs.
D5 fitgmdist: 'SharedCovariance',true|false, including the
   shared-diagonal combination; the model gains a
   SharedCovariance field.
D6 pca: 'VariableWeights' (positive vector or 'variance') and
   'Rows','complete' (default) | 'pairwise' | 'all'; NaN rows
   re-enter score/tsquared as NaN rows under 'complete'.
D7 procrustes: 'Reflection'/'Scaling' logical options and the
   transform struct (T, b, c with Z = b*Y*T + c); Y may have
   fewer columns than X.
D8 silhouette: distance argument -- the documented metrics
   'euclidean', 'sqeuclidean', 'cityblock', 'cosine',
   'correlation', 'hamming', 'jaccard', a pdist vector, or a
   custom function handle with parameters; text/categorical
   labels and missing labels (NaN) are honoured.

Kept Taraz conventions (documented MathWorks defaults differ;
the fuzz346 reference and existing tests pin these, so they are
flagged for the coordinator, not silently changed here):
cluster plain 'Cutoff' cuts by distance (MathWorks default
criterion is 'inconsistent'); silhouette default metric is
'euclidean' and a singleton cluster scores 0 (MathWorks:
'sqEuclidean' default, singleton 1); dendrogram without p
shows all leaves (MathWorks default p = 30); silhouette's
second output h is the mean silhouette, not a figure handle;
pca returns all p components (no 'Economy' truncation).

Invalid input raises EvalError, never a raw Python error.
No new builtin names.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    name_value = H["name_value"]
    multi_out = H["multi_out"]
    scalar = H["scalar"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    logical_scalar = H["logical_scalar"]

    import mr as _mr
    ORIG = dict(_mr.BUILTINS)
    HELP = dict(_mr.BUILTIN_HELP)
    ARITY = dict(_mr.BUILTIN_ARITY)
    CATEGORY = {}
    for title, names in _mr._HELP_CATEGORIES:
        for name in names:
            CATEGORY[name] = title
    numeric_arg = _mr._numeric_arg

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def call_multi(it, fn, args, nout):
        it._nout_stack.append(nout)
        try:
            out = fn(it, list(args))
        finally:
            it._nout_stack.pop()
        if nout <= 1:
            return [out]
        return list(out)

    def bool_opt(name, key, v):
        t = text_of(v)
        if t is not None:
            s = t.strip().lower()
            if s in ("true", "on", "yes"):
                return True
            if s in ("false", "off", "no"):
                return False
            err(name, f"{key} منطقی است: true یا false")
        try:
            x = scalar(v)
        except EvalError:
            err(name, f"{key} منطقی است: true یا false")
        if isinstance(x, complex) or x not in (0, 1, True, False):
            err(name, f"{key} منطقی است: true یا false")
        return bool(x)

    def text_opt(name, key, v, allowed):
        t = text_of(v)
        if t is None or t.strip().lower() not in allowed:
            err(name, f"{key} یکی از "
                + "، ".join(f"'{x}'" for x in allowed) + " است")
        return t.strip().lower()

    def int_opt(name, key, v, lo, hi=None):
        try:
            x = float(scalar(v))
        except EvalError:
            err(name, f"{key} عدد صحیح اسکالر است")
        if x != int(x) or x < lo or (hi is not None and x > hi):
            err(name, f"{key} عدد صحیح "
                + (f"میان {lo} و {hi}" if hi is not None
                   else f"دست‌کم {lo}") + " است")
        return int(x)

    def data_matrix(name, v, min_rows=1):
        X = numeric_arg(name, v)
        if np.iscomplexobj(X) or X.ndim != 2 \
                or X.shape[0] < min_rows or X.shape[1] == 0:
            err(name, "X ماتریس دادهٔ حقیقی است (هر سطر یک مشاهده)")
        return np.asarray(X, dtype=float)

    def linkage_z(name, v):
        Z = numeric_arg(name, v)
        if np.iscomplexobj(Z) or Z.ndim != 2 or Z.shape[1] != 3 \
                or Z.shape[0] == 0 \
                or not np.all(np.isfinite(Z)):
            err(name, "Z خروجی linkage است: ماتریس (n-1) در 3 متناهی")
        Z = np.asarray(Z, dtype=float)
        n = Z.shape[0] + 1
        for r in range(n - 1):
            i, j = Z[r, 0], Z[r, 1]
            if i != int(i) or j != int(j) or i == j \
                    or not 1 <= i <= n + r \
                    or not 1 <= j <= n + r:
                err(name, "Z خروجی linkage است: شناسه‌های خوشه "
                    "در سطرها معتبر نیستند")
            if Z[r, 2] < 0:
                err(name, "ارتفاع پیوند در Z نامنفی است")
        return Z, n

    def scipy_z(Z, n):
        sizes = {i: 1 for i in range(n)}
        Z4 = np.zeros((n - 1, 4))
        for r in range(n - 1):
            i, j = int(Z[r, 0]) - 1, int(Z[r, 1]) - 1
            Z4[r] = [i, j, Z[r, 2], sizes[i] + sizes[j]]
            sizes[n + r] = sizes[i] + sizes[j]
        return Z4

    # ---------------- D1 cluster ----------------
    def cluster(it, a):
        name = "cluster"
        if len(a) < 3:
            err(name, "سه ورودی می‌خواهد: "
                "T = cluster(Z, 'Cutoff', c, 'Criterion', "
                "'distance')")
        Z, n = linkage_z(name, a[0])
        opts = name_value(name, list(a[1:]),
                          ["Cutoff", "MaxClust", "Criterion",
                           "Depth"])
        if ("Cutoff" in opts) == ("MaxClust" in opts):
            err(name, "دقیقاً یکی از 'Cutoff' و 'MaxClust' لازم است")
        criterion = "distance"
        if "Criterion" in opts:
            criterion = text_opt(name, "Criterion",
                                 opts["Criterion"],
                                 ("distance", "inconsistent"))
        depth = 2
        if "Depth" in opts:
            depth = int_opt(name, "Depth", opts["Depth"], 1)
        key = "Cutoff" if "Cutoff" in opts else "MaxClust"
        vals = numeric_arg(name, opts[key])
        if np.iscomplexobj(vals) or vals.size == 0 \
                or min(vals.shape) != 1 \
                or not np.all(np.isfinite(vals)):
            err(name, f"{key} اسکالر یا بردار متناهی است")
        vals = np.asarray(vals, dtype=float).ravel()
        from scipy.cluster.hierarchy import fcluster, inconsistent
        from scipy.cluster.hierarchy import maxinconsts
        Z4 = scipy_z(Z, n)
        cols = []
        for value in vals:
            if key == "MaxClust":
                if value != int(value) or not 1 <= value <= n:
                    err(name, "maxclust (MaxClust) عدد صحیح میان 1 و شمار "
                        "مشاهده‌هاست")
                if criterion == "inconsistent":
                    R = inconsistent(Z4, depth)
                    T = fcluster(Z4, t=int(value),
                                 criterion="maxclust_monocrit",
                                 monocrit=maxinconsts(Z4, R))
                else:
                    T = fcluster(Z4, t=int(value),
                                 criterion="maxclust")
            else:
                if value < 0:
                    err(name, "Cutoff نامنفی است")
                T = fcluster(Z4, t=float(value),
                             criterion=criterion, depth=depth)
            cols.append(np.asarray(T, dtype=float))
        return np.column_stack(cols)

    # ---------------- D2 cmdscale ----------------
    def cmdscale(it, a):
        Y, evals = call_multi(it, ORIG["cmdscale"], a, 2)
        Y = np.asarray(Y, dtype=float)
        ev = np.asarray(evals, dtype=float).ravel()
        n = Y.shape[0]
        tol = n * np.finfo(float).eps * max(
            1.0, abs(ev[0]) if ev.size else 0.0)
        p = int(np.sum(ev > tol))
        return multi_out(it, [Y[:, :p], evals])

    # ---------------- D3 dendrogram ----------------
    def dendrogram(it, a):
        name = "dendrogram"
        if len(a) < 1:
            err(name, "یک ورودی می‌خواهد: [H, T, perm] = "
                "dendrogram(Z, 0)")
        Z, n = linkage_z(name, a[0])
        rest = list(a[1:])
        p = 0
        if rest and text_of(rest[0]) is None:
            p = int_opt(name, "p", rest[0], 0)
            rest = rest[1:]
        opts = name_value(name, rest,
                          ["Reorder", "Labels", "Orientation",
                           "ColorThreshold", "ShowCut"])
        if "Orientation" in opts:
            text_opt(name, "Orientation", opts["Orientation"],
                     ("top", "bottom", "left", "right"))
        if "ColorThreshold" in opts:
            v = opts["ColorThreshold"]
            if text_of(v) is not None:
                text_opt(name, "ColorThreshold", v, ("default",))
            else:
                try:
                    float(scalar(v))
                except EvalError:
                    err(name, "ColorThreshold اسکالر یا "
                        "'default' است")
        if "ShowCut" in opts:
            bool_opt(name, "ShowCut", opts["ShowCut"])
        if "Labels" in opts:
            items = _mr._text_items(opts["Labels"])
            if items is None or len(items[1]) != n:
                err(name, "Labels یک برچسب برای هر مشاهده است")
        reorder = None
        if "Reorder" in opts:
            rv = numeric_arg(name, opts["Reorder"])
            if np.iscomplexobj(rv) or rv.size != n \
                    or min(rv.shape) != 1:
                err(name, "Reorder جایگشتی از 1 تا شمار "
                    "مشاهده‌هاست")
            reorder = np.asarray(rv, dtype=float).ravel()
            if sorted(reorder.astype(int)) != list(range(1, n + 1)) \
                    or not np.all(reorder == np.round(reorder)):
                err(name, "Reorder جایگشتی از 1 تا شمار "
                    "مشاهده‌هاست")
            reorder = reorder.astype(int) - 1
        children = {}
        height = {i: 0.0 for i in range(n)}
        for r in range(n - 1):
            i, j = int(Z[r, 0]) - 1, int(Z[r, 1]) - 1
            children[n + r] = (i, j)
            height[n + r] = float(Z[r, 2])

        def leaves(node):
            if node < n:
                return [node]
            i, j = children[node]
            return leaves(i) + leaves(j)

        shown = [2 * n - 2] if n > 1 else [0]
        target = n if p == 0 else min(p, n)
        while len(shown) < target:
            cand = [node for node in shown if node >= n]
            if not cand:
                break
            node = max(cand, key=lambda x: (height[x], x))
            i, j = children[node]
            at = shown.index(node)
            shown[at:at + 1] = [i, j]
        if reorder is not None:
            pos = {leaf: k for k, leaf in enumerate(reorder)}
            groups = [leaves(node) for node in shown]
            for g in groups:
                ps = sorted(pos[x] for x in g)
                if ps != list(range(ps[0], ps[0] + len(ps))):
                    err(name, "Reorder نباید گروه‌های برگ‌های "
                        "تاشده را جدا کند")
            order = sorted(range(len(shown)),
                           key=lambda k: min(pos[x]
                                             for x in groups[k]))
            shown = [shown[k] for k in order]
        T = np.zeros(n)
        for k, node in enumerate(shown):
            for leaf in leaves(node):
                T[leaf] = k + 1
        perm = np.array([node + 1 for node in shown], dtype=float)
        handles = np.arange(1, len(shown), dtype=float)
        requested = it._nout_stack[-1] if it._nout_stack else 1
        if requested <= 1:
            # Taraz has no figure window: the text tree prints,
            # H still returns the line handles.
            call_multi(it, ORIG["dendrogram"], [a[0]], 1)
        return multi_out(it, [handles.reshape(-1, 1),
                              T.reshape(-1, 1),
                              perm.reshape(-1, 1)])

    # ---------------- D4 factoran ----------------
    def factoran(it, a):
        name = "factoran"
        if len(a) < 2:
            err(name, "داده و شمار عامل می‌خواهد: "
                "[lambda, psi] = factoran(X, 1, 'Xtype', "
                "'covariance', 'Nobs', n)")
        opts = name_value(name, list(a[2:]),
                          ["Rotate", "Normalize", "Xtype", "Nobs"])
        xtype = "data"
        if "Xtype" in opts:
            xtype = text_opt(name, "Xtype", opts["Xtype"],
                             ("data", "covariance"))
        nobs = None
        if "Nobs" in opts:
            nobs = int_opt(name, "Nobs", opts["Nobs"], 1)
        if xtype == "data":
            rest = []
            for key in ("Rotate", "Normalize"):
                if key in opts:
                    rest += [key, opts[key]]
            return ORIG["factoran"](it, [a[0], a[1]] + rest)
        C = numeric_arg(name, a[0])
        if np.iscomplexobj(C) or C.ndim != 2 \
                or C.shape[0] != C.shape[1] or C.shape[0] == 0 \
                or not np.all(np.isfinite(C)):
            err(name, "با 'Xtype','covariance' ورودی ماتریس "
                "کوواریانس مربعی متناهی است")
        C = np.asarray(C, dtype=float)
        p = C.shape[0]
        if np.max(np.abs(C - C.T)) > 1e-9 * max(
                1.0, float(np.max(np.abs(C)))):
            err(name, "ماتریس کوواریانس متقارن است")
        C = (C + C.T) / 2
        if np.any(np.diag(C) <= 0):
            err(name, "قطر ماتریس کوواریانس مثبت است")
        if float(np.min(np.linalg.eigvalsh(C))) < -1e-9 * max(
                1.0, float(np.max(np.diag(C)))):
            err(name, "ماتریس کوواریانس نیمه‌معین مثبت است")
        try:
            mv = float(scalar(a[1]))
        except EvalError:
            err(name, "m شمار عامل صحیح مثبت است")
        if mv != int(mv) or mv < 1:
            err(name, "m شمار عامل صحیح مثبت است")
        m = int(mv)
        dfe = ((p - m) ** 2 - (p + m)) / 2
        if m >= p or dfe < 0:
            err(name, f"با p={p} متغیر، m={m} عامل شناسایی‌پذیر "
                "نیست (درجهٔ آزادی مدل منفی می‌شود)")
        method = "varimax"
        if "Rotate" in opts:
            method = text_opt(name, "Rotate", opts["Rotate"],
                              ("varimax", "quartimax", "none"))
        normalize = True
        if "Normalize" in opts:
            normalize = bool_opt(name, "Normalize",
                                 opts["Normalize"])
        S = C
        values, vectors = np.linalg.eigh(S)
        top = np.argsort(values)[::-1][:m]
        lam = vectors[:, top] * np.sqrt(
            np.maximum(values[top], 0))
        psi = np.maximum(np.diag(S) - np.sum(lam ** 2, axis=1),
                         0.05 * np.diag(S))

        def loglike(lam, psi, n):
            sigma = lam @ lam.T + np.diag(psi)
            sign, logdet = np.linalg.slogdet(sigma)
            if sign <= 0:
                return -np.inf
            return -0.5 * n * (p * np.log(2 * np.pi) + logdet
                               + np.trace(np.linalg.solve(
                                   sigma, S)))

        n_eff = nobs if nobs is not None else 1
        previous = loglike(lam, psi, n_eff)
        for _step in range(10000):
            sigma = lam @ lam.T + np.diag(psi)
            beta = np.linalg.solve(sigma, lam).T
            eff = np.eye(m) - beta @ lam + beta @ S @ beta.T
            lam = S @ beta.T @ np.linalg.inv(eff)
            psi = np.maximum(
                np.diag(S) - np.diag(lam @ beta @ S), 1e-6)
            current = loglike(lam, psi, n_eff)
            if abs(current - previous) < 1e-12 * (1 + abs(current)):
                previous = current
                break
            previous = current
        sigma = lam @ lam.T + np.diag(psi)
        sign, logdet = np.linalg.slogdet(sigma)
        sign_s, logdet_s = np.linalg.slogdet(S)
        if nobs is None:
            loglike_v = chisq = p_value = np.nan
        else:
            loglike_v = previous
            chisq = max(nobs * (logdet + np.trace(
                np.linalg.solve(sigma, S)) - logdet_s - p), 0.0) \
                if sign > 0 and sign_s > 0 else np.nan
            if dfe > 0 and np.isfinite(chisq):
                p_value = float(_mr._special().gammaincc(
                    dfe / 2, chisq / 2))
            else:
                p_value = 1.0 if chisq == 0 else np.nan
        rotated, T = _mr._rotate_loadings(name, lam, method,
                                          normalize)
        stats = StructArray(
            ["loglike", "dfe", "chisq", "p"],
            [[{"loglike": np.array([[float(loglike_v)]]),
               "dfe": np.array([[float(dfe)]]),
               "chisq": np.array([[float(chisq)]]),
               "p": np.array([[float(p_value)]])}]])
        return multi_out(it, [rotated, psi.reshape(-1, 1), T,
                              stats, np.zeros((0, 0))])

    # ---------------- D5 fitgmdist ----------------
    def fitgmdist(it, a):
        name = "fitgmdist"
        if len(a) < 1:
            err(name, "دست‌کم یک ورودی می‌خواهد: "
                "gm = fitgmdist(X, k, 'SharedCovariance', true)")
        rest = list(a[1:])
        k = None
        if rest and text_of(rest[0]) is None:
            k = rest[0]
            rest = rest[1:]
        opts = name_value(
            name, rest,
            ["NumComponents", "CovarianceType",
             "SharedCovariance", "RegularizationValue",
             "Replicates", "MaxIter", "Tol", "Seed", "Start"])
        cov_type = None
        if "CovarianceType" in opts:
            cov_type = text_opt(
                name, "CovarianceType", opts["CovarianceType"],
                ("full", "diagonal", "diag", "shared"))
            if cov_type == "diag":
                cov_type = "diagonal"
        shared = None
        if "SharedCovariance" in opts:
            shared = bool_opt(name, "SharedCovariance",
                              opts["SharedCovariance"])

        def delegate(new_opts, effective_shared):
            args = [a[0]]
            if k is not None:
                args.append(k)
            for key, value in new_opts:
                args += [key, value]
            gm = ORIG["fitgmdist"](it, args)
            if "SharedCovariance" not in gm.fields:
                gm.fields.append("SharedCovariance")
            gm.data[0][0]["SharedCovariance"] = logical_scalar(
                effective_shared)
            return gm

        plain = [(key, opts[key]) for key in opts
                 if key not in ("SharedCovariance",
                                "CovarianceType")]
        if shared is True and cov_type == "diagonal":
            return _fitgmdist_shared_diag(it, a[0], k, opts)
        if shared is True:
            return delegate(plain + [("CovarianceType", "shared")],
                            True)
        if shared is False and cov_type == "shared":
            err(name, "'SharedCovariance',false با "
                "'CovarianceType','shared' ناسازگار است")
        if cov_type is not None:
            plain = plain + [("CovarianceType", cov_type)]
        return delegate(plain, cov_type == "shared")

    def _fitgmdist_shared_diag(it, x_arg, k_arg, opts):
        name = "fitgmdist"
        X = data_matrix(name, x_arg)
        if not np.all(np.isfinite(X)):
            err(name, "X باید متناهی باشد (NaN و Inf نه)")
        n, p = X.shape
        if k_arg is not None and "NumComponents" in opts:
            err(name, "k یا جایگاهی داده می‌شود یا با "
                "NumComponents، نه هر دو")
        if k_arg is not None:
            k = int_opt(name, "k", k_arg, 1)
        elif "NumComponents" in opts:
            k = int_opt(name, "NumComponents",
                        opts["NumComponents"], 1)
        else:
            k = 1
        if k > n:
            err(name, "شمار مؤلفه‌ها از شمار مشاهده‌ها بیشتر نیست")
        reg = 1e-6
        if "RegularizationValue" in opts:
            try:
                reg = float(scalar(opts["RegularizationValue"]))
            except EvalError:
                err(name, "RegularizationValue عدد نامنفی است")
            if reg < 0 or not np.isfinite(reg):
                err(name, "RegularizationValue عدد نامنفی است")
        replicates = int_opt(name, "Replicates",
                             opts["Replicates"], 1) \
            if "Replicates" in opts else 3
        max_iter = int_opt(name, "MaxIter", opts["MaxIter"], 1) \
            if "MaxIter" in opts else 500
        tol = 1e-6
        if "Tol" in opts:
            try:
                tol = float(scalar(opts["Tol"]))
            except EvalError:
                err(name, "Tol عدد مثبت است")
            if not tol > 0:
                err(name, "Tol عدد مثبت است")
        seed = int_opt(name, "Seed", opts["Seed"], 0) \
            if "Seed" in opts else 0
        start = "plus"
        if "Start" in opts:
            start = text_opt(name, "Start", opts["Start"],
                             ("plus", "random"))
        rng = np.random.default_rng(seed)
        base_var = np.var(X, axis=0, ddof=1) if n > 1 \
            else np.ones(p)

        def e_step(mu, var, weights):
            logp = np.column_stack([
                np.log(weights[c])
                - 0.5 * np.sum(np.log(2 * np.pi * var)
                               + (X - mu[c]) ** 2 / var, axis=1)
                for c in range(k)])
            mx = logp.max(axis=1, keepdims=True)
            lse = mx.ravel() + np.log(
                np.sum(np.exp(logp - mx), axis=1))
            return np.exp(logp - lse[:, None]), float(np.sum(lse))

        def init_means():
            if start == "random" or k == 1:
                idx = rng.choice(n, size=k, replace=False)
                return X[idx].copy()
            centers = [X[rng.integers(n)]]
            d2 = np.sum((X - centers[0]) ** 2, axis=1)
            for _ in range(1, k):
                total = d2.sum()
                if total <= 0:
                    centers.append(X[rng.integers(n)])
                else:
                    centers.append(
                        X[rng.choice(n, p=d2 / total)])
                d2 = np.minimum(
                    d2, np.sum((X - centers[-1]) ** 2, axis=1))
            return np.array(centers)

        def run_em():
            mu = init_means()
            var = np.maximum(base_var, 0) + reg
            weights = np.full(k, 1.0 / k)
            resp, ll = e_step(mu, var, weights)
            converged = False
            iters = 0
            for iters in range(1, max_iter + 1):
                Nk = resp.sum(axis=0)
                if np.any(Nk < 1e-10):
                    worst = int(np.argmin(resp.max(axis=1)))
                    dead = int(np.argmin(Nk))
                    mu[dead] = X[worst]
                    Nk[dead] = 1.0
                weights = Nk / n
                mu = (resp.T @ X) / Nk[:, None]
                var = np.zeros(p)
                for c in range(k):
                    var += np.sum(
                        resp[:, c][:, None] * (X - mu[c]) ** 2,
                        axis=0)
                var = var / n + reg
                resp, ll_new = e_step(mu, var, weights)
                if abs(ll_new - ll) < tol * (1.0 + abs(ll_new)):
                    ll = ll_new
                    converged = True
                    break
                ll = ll_new
            return mu, var, weights, -ll, converged, iters

        best = None
        for _ in range(replicates):
            result = run_em()
            if best is None or result[3] < best[3]:
                best = result
        mu, var, weights, nll, converged, iters = best
        npar = k * p + (k - 1) + p
        cov = np.diag(var)
        fields = {
            "ModelType": "fitgmdist",
            "Mu": mu,
            "Sigma": CellArray([[cov.copy()] for _ in range(k)]),
            "ComponentProportion": weights.reshape(1, -1),
            "CovarianceType": "diagonal",
            "SharedCovariance": logical_scalar(True),
            "NumComponents": np.array([[float(k)]]),
            "NegativeLogLikelihood": np.array([[float(nll)]]),
            "AIC": np.array([[2.0 * nll + 2.0 * npar]]),
            "BIC": np.array([[2.0 * nll
                               + npar * np.log(n)]]),
            "Converged": logical_scalar(converged),
            "NumIterations": np.array([[float(iters)]]),
            "NumObservations": np.array([[float(n)]]),
            "NumPredictors": np.array([[float(p)]]),
        }
        return StructArray(list(fields), [[fields]])

    # ---------------- D6 pca ----------------
    def pca(it, a):
        name = "pca"
        if len(a) < 1:
            err(name, "یک ورودی می‌خواهد: [coeff, score, latent] "
                "= pca(X, 'VariableWeights', w, 'Rows', "
                "'complete')")
        X = data_matrix(name, a[0], min_rows=2)
        if np.any(np.isinf(X)):
            err(name, "داده‌ها متناهی یا NaN باشند (Inf نه)")
        n, dim = X.shape
        opts = name_value(name, list(a[1:]),
                          ["NumComponents", "Centered",
                           "Algorithm", "VariableWeights",
                           "Rows"])
        centered = True
        if "Centered" in opts:
            centered = bool_opt(name, "Centered", opts["Centered"])
        if "Algorithm" in opts:
            text_opt(name, "Algorithm", opts["Algorithm"],
                     ("svd", "eig"))
        rows = "complete"
        if "Rows" in opts:
            rows = text_opt(name, "Rows", opts["Rows"],
                            ("complete", "pairwise", "all"))
        num = dim
        if "NumComponents" in opts:
            num = int_opt(name, "NumComponents",
                          opts["NumComponents"], 1, dim)
        has_nan = np.isnan(X)
        if rows == "all" and np.any(has_nan):
            err(name, "با 'Rows','all' داده نباید NaN داشته باشد؛ "
                "'complete' یا 'pairwise' برگزین")
        complete = ~np.any(has_nan, axis=1)
        if rows == "complete":
            if int(np.sum(complete)) < 2:
                err(name, "دست‌کم دو سطر کامل (بی NaN) لازم است")
            X_used = X[complete]
            mu = X_used.mean(axis=0) if centered \
                else np.zeros(dim)
            Xc = X_used - mu if centered else X_used.copy()
            cov = (Xc.T @ Xc) / (len(X_used) - 1)
            var = np.var(X_used, axis=0, ddof=1)
        elif rows == "pairwise":
            mu = np.array([
                np.nanmean(X[:, j]) if np.any(~has_nan[:, j])
                else np.nan for j in range(dim)])
            if np.any(np.isnan(mu)):
                err(name, "ستونی سراسر NaN است")
            if not centered:
                mu_out = np.zeros(dim)
            else:
                mu_out = mu
            cov = np.zeros((dim, dim))
            for i in range(dim):
                for j in range(dim):
                    ok = ~has_nan[:, i] & ~has_nan[:, j]
                    if int(np.sum(ok)) < 2:
                        err(name, "برای هر جفت ستون دست‌کم دو "
                            "مشاهدهٔ کامل لازم است")
                    xi, xj = X[ok, i], X[ok, j]
                    if centered:
                        xi = xi - xi.mean()
                        xj = xj - xj.mean()
                    cov[i, j] = float(xi @ xj) / (int(np.sum(ok)) - 1)
            var = np.array([
                np.nanvar(X[:, j], ddof=1) for j in range(dim)])
            mu = mu_out
        else:
            mu = X.mean(axis=0) if centered else np.zeros(dim)
            Xc = X - mu if centered else X.copy()
            cov = (Xc.T @ Xc) / (n - 1)
            var = np.var(X, axis=0, ddof=1)
        weights = np.ones(dim)
        if "VariableWeights" in opts:
            v = opts["VariableWeights"]
            if text_of(v) is not None:
                text_opt(name, "VariableWeights", v, ("variance",))
                if np.any(var <= 0) or not np.all(np.isfinite(var)):
                    err(name, "'VariableWeights','variance' "
                        "واریانس مثبت هر ستون می‌خواهد")
                weights = 1.0 / var
            else:
                wv = numeric_arg(name, v)
                if np.iscomplexobj(wv) or wv.size != dim \
                        or min(wv.shape) != 1:
                    err(name, "VariableWeights برداری به درازای "
                        "شمار ستون‌های X است")
                weights = np.asarray(wv, dtype=float).ravel()
                if not np.all(np.isfinite(weights)) \
                        or np.any(weights <= 0):
                    err(name, "VariableWeights همه مثبت و "
                        "متناهی است")
        d = np.sqrt(weights)
        weighted = cov * np.outer(d, d)
        latent, V = np.linalg.eigh((weighted + weighted.T) / 2)
        order = np.argsort(latent)[::-1]
        latent, V = latent[order], V[:, order]
        if latent.size and latent[-1] < -1e-9 * max(
                1.0, float(latent[0])):
            err(name, "ماتریس کوواریانس نیمه‌معین مثبت نیست"
                + (" ('Rows','pairwise')" if rows == "pairwise"
                   else ""))
        latent = np.maximum(latent, 0)
        coeff = V / d[:, None]
        X_centred = X - mu if centered else X.copy()
        score = (X_centred * d) @ V
        if rows == "complete":
            score[~complete] = np.nan
        coeff, score = _mr._pca_sign(coeff, score)
        total = float(latent.sum())
        explained = 100.0 * latent / total if total > 0 \
            else np.zeros(dim)
        keep = latent > max(float(latent.max()) if dim else 0,
                            0) * 1e-12
        tsquared = np.sum(score[:, keep] ** 2 / latent[keep],
                          axis=1) if np.any(keep) else np.zeros(n)
        if rows == "complete":
            tsquared[~complete] = np.nan
        return multi_out(it, [
            coeff[:, :num], score[:, :num],
            latent[:num].reshape(-1, 1),
            tsquared.reshape(-1, 1),
            explained[:num].reshape(-1, 1),
            mu.reshape(1, -1)])

    # ---------------- D7 procrustes ----------------
    def procrustes(it, a):
        name = "procrustes"
        if len(a) < 2:
            err(name, "دو ورودی می‌خواهد: [d, Z, transform] = "
                "procrustes(X, Y, 'Reflection', false, "
                "'Scaling', false)")
        opts = name_value(name, list(a[2:]),
                          ["Reflection", "Scaling"])
        reflection = True
        scaling = True
        if "Reflection" in opts:
            reflection = bool_opt(name, "Reflection",
                                  opts["Reflection"])
        if "Scaling" in opts:
            scaling = bool_opt(name, "Scaling", opts["Scaling"])
        X = data_matrix(name, a[0], min_rows=2)
        Y = data_matrix(name, a[1], min_rows=2)
        if X.shape[0] != Y.shape[0] or Y.shape[1] > X.shape[1] \
                or not np.all(np.isfinite(X)) \
                or not np.all(np.isfinite(Y)):
            err(name, "X و Y ماتریس حقیقی متناهی با شمار سطر "
                "برابرند و ستون‌های Y از X بیشتر نیست")
        n, p = X.shape
        q = Y.shape[1]
        Y_pad = np.zeros((n, p))
        Y_pad[:, :q] = Y
        mu_x = X.mean(axis=0)
        mu_y = Y_pad.mean(axis=0)
        Xc, Yc = X - mu_x, Y_pad - mu_y
        ss_x = float(np.sum(Xc ** 2))
        ss_y = float(np.sum(Yc ** 2))
        if ss_x == 0 or ss_y == 0:
            err(name, "هیچ‌یک از X و Y ثابت نیست")
        U, svals, Vt = np.linalg.svd(Yc.T @ Xc)
        if not reflection and np.linalg.det(U @ Vt) < 0:
            U = U.copy()
            U[:, -1] *= -1
            svals = svals.copy()
            svals[-1] *= -1
        T_full = U @ Vt
        b = float(np.sum(svals)) / ss_y if scaling else 1.0
        c_row = mu_x - b * (mu_y @ T_full)
        Z = b * (Y_pad @ T_full) + c_row
        d = float(np.sum((X - Z) ** 2)) / ss_x
        transform = StructArray(
            ["T", "b", "c"],
            [[{"T": T_full[:q],
               "b": np.array([[b]]),
               "c": np.tile(c_row, (n, 1))}]])
        return multi_out(it, [np.array([[d]]), Z, transform])

    # ---------------- D8 silhouette ----------------
    def silhouette(it, a):
        name = "silhouette"
        if len(a) < 2:
            err(name, "دو ورودی می‌خواهد: s = silhouette(X, idx, "
                "'cityblock')")
        labels, missing = _silhouette_labels(a[1])
        n = len(labels)
        dist_arg = a[2] if len(a) > 2 else "euclidean"
        params = list(a[3:])
        metric = text_of(dist_arg)
        if isinstance(dist_arg, _mr.FunctionHandle):
            X = data_matrix(name, a[0])
            if X.shape[0] != n or not np.all(np.isfinite(X)):
                err(name, "X ماتریس دادهٔ متناهی با یک سطر برای "
                    "هر برچسب است")
            D = np.zeros((n, n))
            for i in range(n):
                out = it.call_handle(
                    dist_arg, [X[i:i + 1], X] + params, 1)
                col = numeric_arg(name, out)
                if np.iscomplexobj(col) or col.size != n:
                    err(name, "تابع فاصلهٔ سفارشی برداری به "
                        "درازای شمار مشاهده‌ها برمی‌گرداند")
                D[i] = np.asarray(col, dtype=float).ravel()
        elif metric is not None:
            if params:
                err(name, "پارامتر اضافه فقط با تابع فاصلهٔ "
                    "سفارشی می‌آید")
            metric = metric.strip().lower()
            allowed = ("euclidean", "sqeuclidean", "cityblock",
                       "cosine", "correlation", "hamming",
                       "jaccard")
            if metric not in allowed:
                err(name, "فاصله یکی از "
                    + "، ".join(f"'{x}'" for x in allowed)
                    + "، بردار pdist یا تابع سفارشی است")
            X = data_matrix(name, a[0])
            if X.shape[0] != n or not np.all(np.isfinite(X)):
                err(name, "X ماتریس دادهٔ متناهی با یک سطر برای "
                    "هر برچسب است")
            D = _silhouette_distances(X, metric)
        else:
            if params:
                err(name, "پارامتر اضافه فقط با تابع فاصلهٔ "
                    "سفارشی می‌آید")
            dv = numeric_arg(name, dist_arg)
            if np.iscomplexobj(dv) or min(dv.shape) != 1 \
                    or dv.size != n * (n - 1) // 2:
                err(name, "بردار فاصله خروجی pdist است: درازای "
                    "n(n-1)/2")
            D = np.zeros((n, n))
            iu = np.triu_indices(n, 1)
            D[iu] = np.asarray(dv, dtype=float).ravel()
            D = D + D.T
        if not np.all(np.isfinite(D)) or np.any(D < 0):
            err(name, "فاصله‌ها نامنفی و متناهی‌اند")
        used = ~missing
        labs = [x for x, u in zip(labels, used) if u]
        uniq = sorted(set(labs))
        if len(uniq) < 2:
            err(name, "دست‌کم دو خوشه لازم است")
        if len(uniq) >= int(np.sum(used)):
            err(name, "شمار خوشه‌ها کمتر از شمار مشاهده‌هاست")
        Du = D[np.ix_(used, used)]
        s_used = np.zeros(len(labs))
        for i in range(len(labs)):
            same = np.array([x == labs[i] for x in labs])
            same[i] = False
            if not np.any(same):
                s_used[i] = 0.0
                continue
            a_i = float(Du[i, same].mean())
            b_i = min(float(Du[i, np.array(
                [x == u for x in labs])].mean())
                for u in uniq if u != labs[i])
            denom = max(a_i, b_i)
            s_used[i] = (b_i - a_i) / denom if denom > 0 else 0.0
        s = np.full(n, np.nan)
        s[used] = s_used
        return multi_out(it, [s.reshape(-1, 1),
                              np.array([[float(s_used.mean())]])])

    def _silhouette_labels(v):
        name = "silhouette"
        if isinstance(v, _mr.CategoricalArray):
            flat = [x for row in v.data for x in row]
            return flat, np.array([x is None for x in flat])
        items = _mr._text_items(v)
        if items is not None and not isinstance(v, str):
            shape, flat = items
            if min(shape) != 1:
                err(name, "idx برداری با یک برچسب برای هر سطر X است")
            return flat, np.array([x is None for x in flat])
        if text_of(v) is not None:
            err(name, "idx بردار برچسب است، نه رشته")
        arr = numeric_arg(name, v)
        if np.iscomplexobj(arr) or arr.size == 0 \
                or min(arr.shape) != 1:
            err(name, "idx برداری با یک برچسب برای هر سطر X است")
        flat = np.asarray(arr, dtype=float).ravel()
        if np.any(np.isinf(flat)):
            err(name, "برچسب‌ها متناهی یا NaN (گمشده) هستند")
        return list(flat), np.isnan(flat)

    def _silhouette_distances(X, metric):
        name = "silhouette"
        if metric in ("euclidean", "sqeuclidean"):
            sq = np.sum(X ** 2, axis=1)
            d2 = np.maximum(sq[:, None] - 2 * X @ X.T
                            + sq[None, :], 0.0)
            return d2 if metric == "sqeuclidean" else np.sqrt(d2)
        if metric == "cityblock":
            return np.sum(np.abs(X[:, None, :] - X[None, :, :]),
                          axis=2)
        if metric in ("cosine", "correlation"):
            A = X - X.mean(axis=1, keepdims=True) \
                if metric == "correlation" else X
            norms = np.linalg.norm(A, axis=1)
            if np.any(norms == 0):
                err(name, f"سطر صفر (یا ثابت) فاصلهٔ {metric} ندارد")
            cos = (A @ A.T) / np.outer(norms, norms)
            return 1.0 - np.clip(cos, -1, 1)
        if metric == "hamming":
            return np.mean(X[:, None, :] != X[None, :, :], axis=2)
        # jaccard
        A = X != 0
        inter = (A[:, None, :] & A[None, :, :]).sum(axis=2)
        union = (A[:, None, :] | A[None, :, :]).sum(axis=2)
        return np.where(union == 0, 0.0,
                        1.0 - inter / np.maximum(union, 1))

    def entry(name, fn, note, arity=None, help_text=None):
        if help_text is None:
            help_text = HELP.get(name, name)
            if note:
                help_text = help_text + "\n" + note
        return (fn, help_text,
                arity if arity is not None
                else ARITY.get(name, (-1, 1)),
                CATEGORY.get(name, "آمار و احتمال"))

    return {
        "cluster": entry(
            "cluster", cluster,
            "گزینهٔ 'Criterion' با 'distance' یا 'inconsistent' "
            "و 'Depth' پذیرفته است؛ Cutoff و MaxClust می‌توانند "
            "بردار باشند (هر ستون خروجی یک مقدار)."),
        "cmdscale": entry(
            "cmdscale", cmdscale,
            "Y ماتریس n در p است که p شمار مقدارهای ویژهٔ مثبت "
            "است؛ eigvals همهٔ مقدارهای ویژهٔ نزولی است."),
        "dendrogram": entry(
            "dendrogram", dendrogram,
            "[H, T, perm] = dendrogram(Z, p): H دستهٔ خطوط "
            "(یکی برای هر پیوند نمایشی)، p بیشینهٔ برگ‌های "
            "نمایشی و 0 یعنی همهٔ برگ‌ها؛ T شمارهٔ برگ نمایشی "
            "هر مشاهده و perm ترتیب برگ‌های نمایشی است.",
            arity=(-1, 3),
            help_text="[H, T, perm] = dendrogram(Z, p)\n"
            "درخت خوشه‌بندی linkage: H دستهٔ خطوط (یکی برای هر "
            "پیوند نمایشی)، T شمارهٔ برگ نمایشی هر مشاهده و "
            "perm ترتیب برگ‌های نمایشی است. p بیشینهٔ برگ‌های "
            "نمایشی است و 0 یعنی همهٔ برگ‌ها؛ بی p همهٔ برگ‌ها "
            "نمایش داده می‌شوند و درخت متنی نیز چاپ می‌شود. "
            "گزینه‌های 'Reorder' و 'Labels' و 'Orientation' و "
            "'ColorThreshold' و 'ShowCut' پذیرفته‌اند.\n"
            "مثال: [H, T, perm] = dendrogram(linkage([0; 1; 4; "
            "9]), 0)"),
        "factoran": entry(
            "factoran", factoran,
            "گزینهٔ 'Xtype','covariance' با 'Nobs' ماتریس "
            "کوواریانس را برازش می‌کند؛ F در این صورت [] است و "
            "chisq و p به Nobs نیاز دارند."),
        "fitgmdist": entry(
            "fitgmdist", fitgmdist,
            "گزینهٔ 'SharedCovariance',true کوواریانس مشترک "
            "همهٔ مؤلفه‌هاست (با 'CovarianceType','diagonal' "
            "قطری مشترک)؛ مدل فیلد SharedCovariance دارد."),
        "pca": entry(
            "pca", pca,
            "گزینه‌های 'VariableWeights' (بردار مثبت یا "
            "'variance') و 'Rows' با 'complete' (پیش‌فرض) و "
            "'pairwise' و 'all' پذیرفته‌اند؛ سطرهای NaN در "
            "score و tsquared با NaN بازمی‌گردند."),
        "procrustes": entry(
            "procrustes", procrustes,
            "گزینه‌های منطقی 'Reflection' و 'Scaling' (پیش‌فرض "
            "هر دو true) و ساختار transform با T و b و c که "
            "Z = b*Y*T + c است.",
            arity=(-1, 3)),
        "silhouette": entry(
            "silhouette", silhouette,
            "s = silhouette(X, idx, dist): dist یکی از "
            "'euclidean' و 'sqeuclidean' و 'cityblock' و "
            "'cosine' و 'correlation' و 'hamming' و 'jaccard'، "
            "بردار pdist یا تابع فاصلهٔ سفارشی است.",
            arity=(-1, 2)),
    }
