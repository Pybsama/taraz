"""Plan-2 step 305 (Lane 1): FFT-family defects D1-D3 from
fuzz302-fa.md (fuzz302_scratch.py, seeds 302302/2718/42 vs
NumPy/SciPy adapted to the documented MathWorks contract;
201 mismatches / 6,884 elements after ext_fuzz302, exactly
these three classes).

D1  dct/idct [] placeholders: the documented
    dct(x, n, dim, 'Type', t) accepts [] for the n and dim
    defaults, but core raised "expected scalar" whenever dim
    was [] (87 elements).  The wrapper drops an empty dim
    placeholder before delegating, so the core default-dim
    path runs; an empty n placeholder was already handled by
    core and is passed through untouched.
D2  hilbert(rowVector, n) returned a column (111 elements);
    the documented contract preserves input orientation.
    The wrapper delegates to the captured ext_compat250
    hilbert (values and errors unchanged) and transposes
    only the row-vector-with-n result back to a row.
D3  goertzel accepted fractional indices (3 elements); the
    documented indices are integers from 1 to N.  The
    wrapper raises EvalError for a finite non-integer index
    and delegates everything else, so the existing range,
    complex, empty and shape errors stay core's.

Why an ext_compat override rather than an mr.py patch:
ext_compat* modules load after ext_phase* and may override
a builtin (mr.py _load_extensions, step 181), and hilbert
itself already lives in ext_compat250, so one delegating
module closes all three classes without touching core or
the other lanes' files.  Help text, arity and category are
re-registered verbatim from the captured tables, so the
builtin count and DOCS surface do not change.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    import mr as _mr
    ORIG = dict(_mr.BUILTINS)
    HELP = dict(_mr.BUILTIN_HELP)
    ARITY = dict(_mr.BUILTIN_ARITY)
    CATEGORY = {}
    for title, names in _mr._HELP_CATEGORIES:
        for name in names:
            CATEGORY[name] = title

    def is_empty(v):
        return isinstance(v, np.ndarray) and v.size == 0

    def make_dct(name):
        orig = ORIG[name]

        def dct(it, a):
            # dct(x, n, [], ...) -> dct(x, n, ...): core then
            # takes the default (first nonsingleton) dim, with
            # or without a following 'Type', t pair.  An empty
            # n placeholder is already core-handled.
            if len(a) >= 3 and is_empty(a[2]):
                a = [a[0], a[1]] + list(a[3:])
            return orig(it, a)

        return dct

    def hilbert(it, a):
        z = ORIG["hilbert"](it, a)
        if len(a) == 2:
            x = as_array(a[0])
            if isinstance(x, np.ndarray) and x.ndim == 2 \
                    and x.shape[0] == 1 and x.shape[1] > 1 \
                    and isinstance(z, np.ndarray) \
                    and z.ndim == 2 and z.shape[1] == 1:
                return z.T
        return z

    def goertzel(it, a):
        if len(a) >= 2:
            idx = a[1]
            if isinstance(idx, np.ndarray) \
                    and idx.dtype.kind == "f" and idx.size:
                v = idx.ravel()
                if np.all(np.isfinite(v)) \
                        and np.any(v != np.floor(v)):
                    raise EvalError(
                        "goertzel: i بردار اندیس صحیح است")
        return ORIG["goertzel"](it, a)

    return {
        name: (fn, HELP[name], ARITY[name], CATEGORY[name])
        for name, fn in (
            ("dct", make_dct("dct")),
            ("idct", make_dct("idct")),
            ("hilbert", hilbert),
            ("goertzel", goertzel),
        )
    }
