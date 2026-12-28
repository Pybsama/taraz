"""Plan-2 step 266 (Lane 2 coordinator fix): geometry defects.

Closes classes D3, D4, D5, D8, D9, D10, D11 and D13 catalogued
in ext_fuzz266.py (seeded differential fuzz fuzz266_scratch.py,
seeds 266266/2718/42: 453 mismatches / 7,910 cases before
ext_fuzz266, 430 after its 23 new names) by overriding the
defective names; every override delegates to the captured
original for the forms the fuzz proved exact.  Witnesses are
the MathWorks reference contracts and scipy.spatial:

- D3 polyarea matrix form: each column is a polygon, the
  result a row of column areas; a 2-vertex polygon has area 0.
- D4 centroid two-output form [x, y] = centroid(p).
- D5 inpolygon preserves the query shape; NaN/Inf query
  points are in=false, on=false; an empty query is empty.
- D8 pdist/pdist2 'jaccard' counts nonzero coordinates that
  differ over nonzero coordinates in either row (MathWorks),
  not boolean-support intersection.
- D9 cosine/correlation of a zero/constant row is NaN, and
  NaN in X propagates to the affected distances only.
- D10 'seuclidean' (scale = std of the columns, or a given
  scale vector) and 'mahalanobis' (covariance of X, or a
  given covariance); pdist of a single row is empty 1-by-0.
- D11 squareform errors on an asymmetric matrix and accepts
  the 'tovector' / 'tomatrix' force forms.
- D13 rectint with an empty operand returns the empty
  intersection matrix of the documented shape.

Left catalogued, not faked: D1 (NaN-ring hole counted solid
in polyshape/polyarea), D2 (polyshape bowtie/empty/cell/
name-value forms), D6 (Qhull duplicate/collinear handling),
D7 (Qhull option arguments), D12 (pdist2 'Smallest'/
'Largest'), D14 (delaunayTriangulation/voronoiDiagram object
signatures) and the D15 remainder (20 object/search names).
"""
import copy


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    multi_out = H["multi_out"]
    text_of = H["text_of"]
    import mr as _mr
    ORIG = dict(_mr.BUILTINS)
    HELP = dict(_mr.BUILTIN_HELP)
    ARITY = dict(_mr.BUILTIN_ARITY)
    CATEGORY = {}
    for title, names in _mr._HELP_CATEGORIES:
        for name in names:
            CATEGORY[name] = title

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def shim(it, nout):
        c = copy.copy(it)
        c._nout_stack = [nout]
        return c

    def nout_of(it):
        stack = getattr(it, "_nout_stack", [1])
        return stack[-1] if stack else 1

    def raw(v):
        if isinstance(v, np.ndarray) and not np.iscomplexobj(v):
            return v.astype(float)
        return None

    # ---------------------------------------------------------- D3 polyarea
    def polyarea(it, a):
        a = list(a)
        if len(a) == 2:
            X, Y = raw(a[0]), raw(a[1])
            if X is not None and Y is not None \
                    and X.shape == Y.shape and X.ndim == 2:
                if X.shape[0] > 1 and X.shape[1] > 1:
                    # each column one polygon (MathWorks)
                    if np.isnan(X).any() or np.isnan(Y).any():
                        return ORIG["polyarea"](it, a)
                    cross = X * np.roll(Y, -1, axis=0) \
                        - np.roll(X, -1, axis=0) * Y
                    return (np.abs(cross.sum(axis=0)) / 2.0) \
                        .reshape(1, -1)
                if X.size < 3:
                    return np.zeros((1, 1))
        return ORIG["polyarea"](it, a)

    # ---------------------------------------------------------- D4 centroid
    def centroid(it, a):
        if nout_of(it) >= 2:
            C = np.asarray(ORIG["centroid"](shim(it, 1), list(a)),
                           dtype=float)
            if C.ndim != 2 or C.shape[1] != 2:
                return ORIG["centroid"](it, a)
            return multi_out(it, [C[:, [0]], C[:, [1]]])
        return ORIG["centroid"](it, a)

    # ---------------------------------------------------------- D5 inpolygon
    def inpolygon(it, a):
        a = list(a)
        if len(a) == 4:
            X, Y = raw(a[0]), raw(a[1])
            if X is not None and Y is not None \
                    and X.shape == Y.shape:
                if X.size == 0:
                    empty = np.zeros(X.shape, dtype=bool)
                    if nout_of(it) >= 2:
                        return multi_out(it, [empty, empty.copy()])
                    return empty
                finite = np.isfinite(X) & np.isfinite(Y)
                if not finite.all() or X.shape[0] != X.size:
                    # delegate the finite points in column
                    # order, then restore shape and the
                    # NaN/Inf answers (false/false)
                    xf = np.where(finite, X, 0.0)
                    yf = np.where(finite, Y, 0.0)
                    args = [xf.reshape(-1, 1), yf.reshape(-1, 1),
                            a[2], a[3]]
                    if nout_of(it) >= 2:
                        inn, on = ORIG["inpolygon"](
                            shim(it, 2), args)
                        inn = np.asarray(inn, dtype=bool) \
                            .reshape(X.shape, order="F") & finite
                        on = np.asarray(on, dtype=bool) \
                            .reshape(X.shape, order="F") & finite
                        return multi_out(it, [inn, on])
                    inn = ORIG["inpolygon"](shim(it, 1), args)
                    return np.asarray(inn, dtype=bool) \
                        .reshape(X.shape, order="F") & finite
        return ORIG["inpolygon"](it, a)

    # ------------------------------------------- D8/D9/D10 pdist family
    def pair_dist(X, Y, metric, p=2.0, extra=None):
        """MathWorks pairwise distances, NaN-propagating."""
        with np.errstate(all="ignore"):
            if metric == "euclidean":
                d = X[:, None, :] - Y[None, :, :]
                return np.sqrt(np.sum(d * d, axis=2))
            if metric == "squaredeuclidean":
                d = X[:, None, :] - Y[None, :, :]
                return np.sum(d * d, axis=2)
            if metric == "cityblock":
                return np.sum(np.abs(X[:, None, :]
                                     - Y[None, :, :]), axis=2)
            if metric == "chebyshev":
                return np.max(np.abs(X[:, None, :]
                                     - Y[None, :, :]), axis=2)
            if metric == "minkowski":
                return np.sum(np.abs(X[:, None, :]
                                     - Y[None, :, :]) ** p,
                              axis=2) ** (1.0 / p)
            if metric in ("cosine", "correlation"):
                A, B = X, Y
                if metric == "correlation":
                    A = X - X.mean(1, keepdims=True)
                    B = Y - Y.mean(1, keepdims=True)
                na = np.linalg.norm(A, axis=1)
                nb = np.linalg.norm(B, axis=1)
                cos = (A @ B.T) / np.outer(na, nb)
                return 1.0 - np.clip(cos, -1, 1)
            if metric == "hamming":
                return np.mean(X[:, None, :] != Y[None, :, :],
                               axis=2)
            if metric == "jaccard":
                # nonzero coordinates that differ, over
                # nonzero coordinates in either row
                diff = (X[:, None, :] != Y[None, :, :]) & \
                    ((X[:, None, :] != 0) | (Y[None, :, :] != 0))
                union = (X[:, None, :] != 0) | (Y[None, :, :] != 0)
                num = diff.sum(axis=2).astype(float)
                den = union.sum(axis=2).astype(float)
                return np.where(den == 0, 0.0, num / den)
            if metric == "spearman":
                from scipy.stats import rankdata
                return pair_dist(
                    np.apply_along_axis(rankdata, 1, X),
                    np.apply_along_axis(rankdata, 1, Y),
                    "correlation")
            if metric == "seuclidean":
                scale = extra
                if scale is None:
                    scale = np.std(X, axis=0, ddof=1) \
                        if X.shape[0] > 1 else np.ones(X.shape[1])
                d = (X[:, None, :] - Y[None, :, :]) / scale
                return np.sqrt(np.sum(d * d, axis=2))
            if metric == "mahalanobis":
                cov = extra
                if cov is None:
                    cov = np.cov(X, rowvar=False)
                    cov = np.atleast_2d(cov)
                inv = np.linalg.pinv(cov)
                d = X[:, None, :] - Y[None, :, :]
                return np.sqrt(np.maximum(
                    np.einsum("ijk,kl,ijl->ij", d, inv, d), 0))
        err("pdist", f"فاصلهٔ '{metric}' شناخته نیست")

    _METRICS = ("euclidean", "squaredeuclidean", "cityblock",
                "chebyshev", "minkowski", "cosine",
                "correlation", "hamming", "jaccard",
                "spearman", "seuclidean", "mahalanobis")

    def metric_arg(name, args):
        """(metric, p, extra) or None to delegate."""
        if not args:
            return "euclidean", 2.0, None
        m = text_of(args[0])
        if m is None:
            return None
        metric = m.strip().lower()
        if metric not in _METRICS:
            return None
        if len(args) == 1:
            return metric, 2.0, None
        if len(args) == 2:
            if metric == "minkowski":
                P = raw(args[1])
                if P is not None and P.size == 1:
                    return metric, float(P.ravel()[0]), None
                return None
            if metric in ("seuclidean", "mahalanobis"):
                E = raw(args[1])
                if E is None:
                    return None
                return metric, 2.0, E.ravel() \
                    if metric == "seuclidean" else E
            return None
        return None

    def pdist(it, a):
        a = list(a)
        if not 1 <= len(a) <= 3:
            return ORIG["pdist"](it, a)
        X = raw(a[0])
        parsed = metric_arg("pdist", a[1:])
        if X is None or X.ndim != 2 or parsed is None:
            return ORIG["pdist"](it, a)
        metric, p, extra = parsed
        if X.shape[0] < 2:
            if X.shape[0] == 1:
                return np.empty((1, 0))
            return ORIG["pdist"](it, a)
        # exact forms delegate: finite data, a metric the
        # original computes exactly, no extra argument
        if np.isfinite(X).all() and extra is None and metric \
                in ("euclidean", "squaredeuclidean", "cityblock",
                    "chebyshev", "minkowski", "hamming",
                    "spearman"):
            return ORIG["pdist"](it, a)
        if metric in ("cosine", "correlation") \
                and np.isfinite(X).all():
            A = X if metric == "cosine" \
                else X - X.mean(1, keepdims=True)
            if np.all(np.linalg.norm(A, axis=1) > 0):
                return ORIG["pdist"](it, a)
        D = pair_dist(X, X, metric, p, extra)
        iu = np.triu_indices(X.shape[0], 1)
        return D[iu].reshape(1, -1)

    def pdist2(it, a):
        a = list(a)
        if not 2 <= len(a) <= 4:
            return ORIG["pdist2"](it, a)
        X, Y = raw(a[0]), raw(a[1])
        parsed = metric_arg("pdist2", a[2:])
        if X is None or Y is None or X.ndim != 2 \
                or Y.ndim != 2 or X.shape[1] != Y.shape[1] \
                or parsed is None:
            return ORIG["pdist2"](it, a)
        metric, p, extra = parsed
        if np.isfinite(X).all() and np.isfinite(Y).all() \
                and extra is None and metric in (
                    "euclidean", "squaredeuclidean", "cityblock",
                    "chebyshev", "minkowski", "hamming",
                    "spearman"):
            return ORIG["pdist2"](it, a)
        if metric in ("cosine", "correlation") \
                and np.isfinite(X).all() \
                and np.isfinite(Y).all():
            A = X if metric == "cosine" \
                else X - X.mean(1, keepdims=True)
            B = Y if metric == "cosine" \
                else Y - Y.mean(1, keepdims=True)
            if np.all(np.linalg.norm(A, axis=1) > 0) \
                    and np.all(np.linalg.norm(B, axis=1) > 0):
                return ORIG["pdist2"](it, a)
        return pair_dist(X, Y, metric, p, extra)

    # ---------------------------------------------------------- D11 squareform
    def squareform(it, a):
        a = list(a)
        force = None
        if len(a) == 2:
            t = text_of(a[1])
            if t is None or t.strip().lower() not in (
                    "tovector", "tomatrix"):
                return ORIG["squareform"](it, a)
            force = t.strip().lower()
            a = a[:1]
        if len(a) != 1:
            return ORIG["squareform"](it, a)
        v = raw(a[0])
        if v is None or v.ndim != 2:
            return ORIG["squareform"](it, a)
        square = v.shape[0] == v.shape[1] and min(v.shape) > 1
        if force == "tovector" or (force is None and square):
            if v.shape[0] != v.shape[1]:
                err("squareform",
                    "'tovector' ماتریس مربعی می‌خواهد")
            if not np.allclose(v, v.T, rtol=0, atol=0,
                               equal_nan=True):
                err("squareform",
                    "ماتریس باید متقارن باشد؛ نامتقارن است")
            iu = np.triu_indices(v.shape[0], 1)
            return v[iu].reshape(1, -1)
        if force == "tomatrix" or force is None:
            return ORIG["squareform"](it, a) \
                if force is None else _to_matrix(v)
        return ORIG["squareform"](it, a)

    def _to_matrix(v):
        d = v.ravel()
        m = len(d)
        n = int((1 + (1 + 8 * m) ** 0.5) / 2)
        if n * (n - 1) // 2 != m:
            err("squareform",
                "درازای بردار فشرده باید n(n-1)/2 باشد")
        Z = np.zeros((n, n))
        iu = np.triu_indices(n, 1)
        Z[iu] = d
        return Z + Z.T

    # ---------------------------------------------------------- D13 rectint
    def rectint(it, a):
        a = list(a)
        if len(a) == 2:
            A, B = raw(a[0]), raw(a[1])
            if A is not None and B is not None \
                    and A.ndim == 2 and B.ndim == 2 \
                    and (A.shape[0] == 0 or B.shape[0] == 0):
                if A.shape[1] != 4 or B.shape[1] != 4:
                    return ORIG["rectint"](it, a)
                return np.empty((A.shape[0], B.shape[0])) \
                    if A.shape[0] and B.shape[0] else \
                    np.empty((max(A.shape[0], 0),
                              max(B.shape[0], 1))) \
                    if A.shape[0] == 0 else \
                    np.empty((A.shape[0], 0))
        return ORIG["rectint"](it, a)

    def entry(name, fn, help_text=None, arity=None):
        return (fn, help_text if help_text is not None
                else HELP.get(name, name),
                arity if arity is not None
                else ARITY.get(name, (-1, 1)),
                CATEGORY.get(name, "هندسهٔ محاسباتی"))

    return {
        "polyarea": entry("polyarea", polyarea),
        "centroid": entry("centroid", centroid, arity=(-1, 2)),
        "inpolygon": entry("inpolygon", inpolygon),
        "pdist": entry("pdist", pdist),
        "pdist2": entry("pdist2", pdist2),
        "squareform": entry("squareform", squareform),
        "rectint": entry("rectint", rectint),
    }
