"""Plan-2 step 297 (Lane 1): poly/special defects D1-D2.

Witness: fuzz294_scratch.py (seeds 294294/2718/42, NumPy/SciPy
reference adapted to the documented MathWorks contract)
recorded 8 mismatches / 6,234 elements after ext_fuzz294,
exactly the two classes catalogued in fuzz294-fa.md and
pinned as expectedFailure in test_fuzz294.py:

D1  polyarea of a self-intersecting polygon returns the
    absolute shoelace sum (was: "self-intersecting" error
    from the phase-191 polyshape path).  The bowtie
    polyarea([0 1 1 0],[0 1 0 1]) is 0: the two lobes
    cancel in the signed sum.  Only the plain numeric
    vector / Nx2-vertex forms are intercepted; NaN-separated
    boundaries (hole/island classification, step 269),
    matrix columns (step 266) and polyshape operands keep
    delegating to the captured original.
D2  size(legendre(2,[])) is [3 0] (was [3 0 0]: the core
    stacks one (0,0) row per order into a 3-D array).  The
    empty column-vector form legendre(n, zeros(0,1)) is
    likewise reshaped to (n+1)-by-0; matrix empties such as
    zeros(0,3) keep the documented (n+1)-by-size(X) shape.
    Validation (n, X domain, normalization) still happens in
    the original; this wrapper only reshapes its empty
    result.

The CLI singular-backslash defect and the [cand x] empty
append gap from the same catalogue are fixed in mr.py
(sys.modules alias before _load_extensions; 0x0 [] dropped
in bracket concatenation), guarded by test_compat297.py.
"""


def register(H):
    np = H["np"]
    as_array = H["as_array"]
    import mr as _mr
    ORIG = dict(_mr.BUILTINS)
    HELP = dict(_mr.BUILTIN_HELP)
    ARITY = dict(_mr.BUILTIN_ARITY)
    CATEGORY = {}
    for title, names in _mr._HELP_CATEGORIES:
        for name in names:
            CATEGORY[name] = title

    def numeric(v):
        """Real 2-D numeric view, else None (delegate)."""
        if type(v) is not np.ndarray or v.ndim != 2:
            return None
        if v.dtype.kind not in "fiub":
            return None
        return v.astype(float)

    def shoelace(x, y):
        cross = x * np.roll(y, -1) - np.roll(x, -1) * y
        return np.array([[abs(cross.sum()) / 2.0]])

    # ---- D1: polyarea ----------------------------------------

    def polyarea(it, a):
        a = list(a)
        if len(a) == 2:
            X, Y = numeric(a[0]), numeric(a[1])
            if X is not None and Y is not None \
                    and X.shape == Y.shape \
                    and (min(X.shape) == 1
                         or X.shape == (0, 0)) \
                    and not (np.isnan(X).any()
                             or np.isnan(Y).any()):
                return shoelace(X.ravel(), Y.ravel())
        elif len(a) == 1:
            V = numeric(a[0])
            if V is not None and V.shape[1] == 2 \
                    and not np.isnan(V).any():
                return shoelace(V[:, 0], V[:, 1])
        return ORIG["polyarea"](it, a)

    # ---- D2: legendre empty shape -----------------------------

    def legendre(it, a):
        out = ORIG["legendre"](it, list(a))
        if len(a) >= 2 and type(out) is np.ndarray \
                and out.ndim == 3 and out.size == 0:
            x = as_array(a[1])
            if type(x) is np.ndarray \
                    and x.shape in ((0, 0), (0, 1)):
                return out.reshape(out.shape[0], 0)
        return out

    def entry(name, fn):
        return (fn, HELP.get(name, name),
                ARITY.get(name, (-1, 1)),
                CATEGORY.get(name, "ریاضیات"))

    return {
        "polyarea": entry("polyarea", polyarea),
        "legendre": entry("legendre", legendre),
    }
