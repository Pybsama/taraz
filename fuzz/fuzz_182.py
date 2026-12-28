#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Lane-2 seeded differential fuzz, Plan-2 step 182: the mov*
family (movmean, movsum, movmedian, movstd, movvar, movmin,
movmax, movprod).

Oracle: the MathWorks documented contract, implemented
independently below in NumPy (per-element window extraction,
long-double accumulation so the reference itself does not
overflow where the true statistic is finite):

  - window k odd centres on the current element, k even on the
    current and previous elements (kb = k//2 back, kf = k-1-kb
    forward); [kb kf] reaches kb back and kf forward.
  - dim defaults to the first dimension whose size does not
    equal 1 (size 0 counts); dim beyond ndims operates on a
    size-1 dimension and the result keeps A's size (trailing
    singleton dimensions are not materialised), except that
    'discard' with a window wider than that size-1 dimension
    yields length 0 along it.
  - 'Endpoints' shrink (default) truncates the window at the
    edges; discard keeps only full windows (output length
    max(n-kb-kf, 0) along dim, also for empty A); fill replaces
    outside elements with NaN (+Inf for movmin, -Inf for
    movmax); a numeric scalar (complex allowed) replaces them
    with that value and the statistic runs over the full width.
  - nanflag: 'includenan' is the default except movmin/movmax,
    which omit NaN by default.  Includenan poisons any window
    containing a NaN (a NaN fill value included).  Omitnan drops
    NaN elements; a window with nothing left yields 0 for
    movsum, 1 for movprod and NaN for the rest (a movmin 'fill'
    window whose real elements are all NaN still holds the +Inf
    fill, so it yields +Inf, and movmax -Inf).
  - movstd/movvar take w (0: divide by count-1, a single counted
    element yields 0; 1: divide by count) before dim.
  - complex values: mean/sum/prod are complex, var/std are the
    real mean squared distance from the window mean, and
    median/min/max order by magnitude then phase.
  - documented forms beyond the count window: 'SamplePoints'
    (window length in sample-point units) and datetime/duration
    input are part of the MathWorks contract and are fuzzed as
    their own classes; specifying both 'omitnan' and
    'includenan' is an error.

The mov* names are core builtins in mr.py and an ext module
cannot override a core builtin (the loader raises on a name
collision), so mismatches found here are core defects for the
coordinator; see ext_fuzz182.py for the classified list with
minimal repros and test_fuzz_182.py for the guard.

    python3 fuzz_182.py [seed]

Exit 0 = 0 mismatches; prints case/mismatch counts by class.
"""
import sys
import warnings

import numpy as np

import mr

warnings.filterwarnings("ignore")

SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 182182
rng = np.random.default_rng(SEED)

FNS = ("movmean", "movsum", "movmedian", "movstd", "movvar",
       "movmin", "movmax", "movprod")
OMIT_DEFAULT = ("movmin", "movmax")

cases = {}
mismatches = []


def case(cls, ok, detail=""):
    cases[cls] = cases.get(cls, 0) + 1
    if not ok:
        mismatches.append((cls, detail))


# ----------------------------------------------------- reference
def stat(name, vals, weight):
    """Statistic of one window's counted values (1-D array)."""
    if vals.size == 0:
        return {"movsum": 0.0, "movprod": 1.0}.get(name, np.nan)
    cx = np.iscomplexobj(vals)
    if name in ("movsum", "movmean"):
        wide = np.clongdouble if cx else np.longdouble
        total = np.sum(vals.astype(wide))
        if name == "movmean":
            total = total / vals.size
        return complex(total) if cx else float(total)
    if name == "movprod":
        if cx:
            return complex(np.prod(vals.astype(np.clongdouble)))
        if not np.all(np.isfinite(vals)):
            return float(np.prod(vals))
        mant, expo = np.frexp(vals)
        m = np.prod(mant.astype(np.longdouble))
        return float(np.ldexp(m, int(np.sum(expo))))
    if name in ("movmedian", "movmin", "movmax"):
        if cx:
            order = np.lexsort((np.angle(vals), np.abs(vals)))
            srt = vals[order]
        else:
            srt = np.sort(vals)
        if name == "movmin":
            return srt[0]
        if name == "movmax":
            return srt[-1]
        mid = srt.size // 2
        if srt.size % 2:
            return srt[mid]
        return (srt[mid - 1].astype(np.clongdouble if cx
                                     else np.longdouble)
                + srt[mid]) / 2
    # movvar / movstd, scaled through long double
    wide = np.clongdouble if cx else np.longdouble
    v = vals.astype(wide)
    dev = v - np.sum(v) / vals.size
    ss = np.sum((dev.real ** 2 + dev.imag ** 2)
                if cx else dev ** 2)
    var = ss / (vals.size if weight
                else max(vals.size - 1, 1))
    return float(np.sqrt(var) if name == "movstd" else var)


def reference(name, A, kb, kf, dim, endpoints, nanflag, weight):
    """Expected result array for one documented call.

    endpoints: 'shrink' | 'discard' | 'fill' | numeric scalar.
    nanflag: None (default) | 'omitnan' | 'includenan'.
    dim: None (default) or 1-based int.
    """
    A = np.asarray(A)
    if A.dtype == bool:
        A = A.astype(float)
    # trailing singleton dimensions past the second are not
    # materialised (MATLAB size rule, and Taraz stores it so)
    shape = list(A.shape)
    while len(shape) > 2 and shape[-1] == 1:
        shape.pop()
    shape = tuple(shape)
    A = A.reshape(shape)
    if dim is None:
        dim = next((j + 1 for j, s in enumerate(shape) if s != 1), 1)
    axis = dim - 1
    # operating length; a dimension beyond ndims has size 1
    n = shape[axis] if axis < A.ndim else 1
    virtual = axis >= A.ndim
    omit = (name in OMIT_DEFAULT) if nanflag is None \
        else nanflag == "omitnan"
    if endpoints == "discard":
        out_len = max(n - kb - kf, 0)
        positions = list(range(kb, kb + out_len))
    else:
        out_len = n
        positions = list(range(n))
    if endpoints == "fill":
        fill = np.inf if name == "movmin" else \
            -np.inf if name == "movmax" else np.nan
    elif endpoints in ("shrink", "discard"):
        fill = None
    else:
        fill = endpoints
    cx = np.iscomplexobj(A) or (fill is not None
                                and np.iscomplexobj(fill))
    if virtual:
        lead = shape
        rows = A.reshape(-1, 1)
    else:
        mat = np.moveaxis(A, axis, -1)
        lead = mat.shape[:-1]
        rows = mat.reshape(int(np.prod(lead, dtype=int))
                           if lead else 1, n)
    out = np.empty((rows.shape[0], out_len),
                   dtype=complex if cx else float)
    for r in range(rows.shape[0]):
        for j, pos in enumerate(positions):
            window = []
            for idx in range(pos - kb, pos + kf + 1):
                if 0 <= idx < n:
                    window.append(rows[r, idx])
                elif fill is not None:
                    window.append(fill)
            window = np.asarray(window,
                                dtype=complex if cx else float)
            isnan = np.isnan(window.real) | np.isnan(window.imag) \
                if cx else np.isnan(window)
            if not omit and np.any(isnan):
                out[r, j] = np.nan
            else:
                out[r, j] = stat(name, window[~isnan], weight)
    if virtual:
        # trailing singleton dimensions past A's own are not
        # materialised, unless discard made one of them length 0
        if out_len == 1:
            return out.reshape(shape)
        return out.reshape(shape + (1,) * (axis - A.ndim)
                           + (out_len,))
    return np.moveaxis(out.reshape(lead + (out_len,)), -1, axis)


# ------------------------------------------------------- calling
def num(v):
    v = complex(v)
    if np.isnan(v.real) or np.isnan(v.imag):
        base = "NaN"
        return base if v.imag == 0 or np.isnan(v.imag) else \
            f"(NaN+{v.imag!r}*1i)"
    if np.isinf(v.real):
        base = "Inf" if v.real > 0 else "-Inf"
    else:
        base = repr(float(v.real))
    if v.imag == 0:
        return base
    if np.isinf(v.imag):
        imag = "Inf" if v.imag > 0 else "-Inf"
    else:
        imag = repr(float(v.imag))
    return f"({base}+{imag}*1i)"


def lit(A):
    A = np.asarray(A)
    if A.size == 0:
        return f"zeros({A.shape[0]},{A.shape[1]})" \
            if A.ndim == 2 else "[]"
    if A.ndim > 2:
        flat = A.ravel(order="F")
        return (f"reshape({lit(flat.reshape(1, -1))},"
                f"{','.join(map(str, A.shape))})")
    if A.dtype == bool:
        rows = [" ".join("true" if x else "false" for x in row)
                for row in A]
    else:
        rows = [" ".join(num(x) for x in row) for row in A]
    return "[" + ";".join(rows) + "]"


def build_call(name, A, kb, kf, pair, dim, endpoints, nanflag,
               weight, alias=False):
    win = f"[{kb} {kf}]" if pair else str(kb + kf + 1)
    args = [lit(A), win]
    if name in ("movstd", "movvar") and weight is not None:
        args.append(str(weight))
    if dim is not None:
        args.append(str(dim))
    if nanflag is not None:
        flag = nanflag
        if alias:
            flag = {"omitnan": "omitmissing",
                    "includenan": "includemissing"}[flag]
        args.append(f"'{flag}'")
    if endpoints != "shrink":
        if isinstance(endpoints, str):
            args.append(f"'Endpoints','{endpoints}'")
        else:
            args.append(f"'Endpoints',{num(endpoints)}")
    return f"y={name}({','.join(args)});"


def check(cls, src, expected):
    try:
        got = mr.run_source(src).env["y"]
    except Exception as exc:  # noqa: BLE001 - report any failure
        case(cls, False, f"{src} -> ERROR {exc}")
        return
    got = np.asarray(got)
    exp = np.asarray(expected)
    ok = got.shape == exp.shape and np.allclose(
        got.astype(complex), exp.astype(complex),
        rtol=1e-9, atol=1e-9, equal_nan=True)
    tag = "SHAPE" if got.shape != exp.shape else "VALUE"
    case(cls, ok,
         f"{tag} {src} -> shape {got.shape} {got!r} != "
         f"shape {exp.shape} {exp!r}")


def check_err(cls, src):
    try:
        mr.run_source(src)
    except mr.EvalError:
        case(cls, True)
    except Exception as exc:  # noqa: BLE001
        case(cls, False, f"{src} -> wrong error {exc!r}")
    else:
        case(cls, False, f"{src} -> no error")


def run_case(cls, name, A, kb, kf, pair, dim, endpoints,
             nanflag, weight, alias=False):
    # movstd/movvar: w must be specified when dim is (the third
    # argument is always w, never dim)
    if name in ("movstd", "movvar") and dim is not None \
            and weight is None:
        weight = 0
    # a dim past the (trailing-singleton-normalised) ndims is
    # its own defect class wherever it occurs
    nd = len(np.asarray(A).shape)
    while nd > 2 and np.asarray(A).shape[nd - 1] == 1:
        nd -= 1
    if dim is not None and dim > nd and cls in ("core", "scalar"):
        cls = cls + "_dim_beyond"
    src = build_call(name, A, kb, kf, pair, dim, endpoints,
                     nanflag, weight, alias)
    exp = reference(name, A, kb, kf, dim, endpoints, nanflag,
                    weight or 0)
    check(cls, src, exp)


def rand_values(shape, complex_=False, nan_p=0.15, inf_p=0.05):
    A = rng.normal(0, 3, shape)
    if rng.random() < 0.4:
        A = np.round(A)
    if complex_:
        A = A + 1j * rng.normal(0, 3, shape)
    mask = rng.random(shape)
    A = np.where(mask < nan_p, np.nan, A)
    mask = rng.random(shape)
    A = np.where((mask < inf_p) & ~np.isnan(
        A.real if complex_ else A),
        np.inf * rng.choice([-1, 1], shape), A)
    return A


def rand_window():
    if rng.random() < 0.45:
        return int(rng.integers(0, 4)), int(rng.integers(0, 4)), True
    k = int(rng.integers(1, 8))
    kb = k // 2
    return kb, k - 1 - kb, False


def rand_endpoints(numeric_ok=True):
    r = rng.random()
    if r < 0.4:
        return "shrink"
    if r < 0.6:
        return "discard"
    if r < 0.8:
        return "fill"
    if numeric_ok:
        return float(rng.choice([0, -2.5, 10, np.nan, np.inf,
                                 -np.inf]))
    return "shrink"


def rand_nanflag():
    return rng.choice([None, "omitnan", "includenan"],
                      p=[0.4, 0.3, 0.3])


# -------------------------------------------------- core random
SHAPES = [(1, 1), (1, 2), (1, 5), (1, 9), (2, 1), (6, 1),
          (3, 4), (5, 3), (2, 2), (4, 6), (1, 1, 4), (2, 3, 2),
          (3, 1, 3), (1, 4, 1)]
for _ in range(2600):
    name = str(rng.choice(FNS))
    shape = SHAPES[int(rng.integers(len(SHAPES)))]
    A = rand_values(shape)
    kb, kf, pair = rand_window()
    dim = None if rng.random() < 0.45 else \
        int(rng.integers(1, len(shape) + 1))
    weight = None
    if name in ("movstd", "movvar") and rng.random() < 0.7:
        weight = int(rng.integers(0, 2))
    run_case("core", name, A, kb, kf, pair, dim,
             rand_endpoints(), rand_nanflag(), weight,
             alias=rng.random() < 0.1)

# logical input (statistics over 0/1, double output)
for _ in range(120):
    name = str(rng.choice(FNS))
    shape = SHAPES[int(rng.integers(8))]
    A = rng.random(shape) < 0.5
    kb, kf, pair = rand_window()
    dim = None if rng.random() < 0.5 else \
        int(rng.integers(1, len(shape) + 1))
    weight = int(rng.integers(0, 2)) \
        if name in ("movstd", "movvar") else None
    run_case("logical", name, A, kb, kf, pair, dim,
             rand_endpoints(), rand_nanflag(), weight)

# ------------------------------------------------------ complex
for _ in range(450):
    name = str(rng.choice(FNS))
    shape = SHAPES[int(rng.integers(10))]
    A = rand_values(shape, complex_=True)
    kb, kf, pair = rand_window()
    dim = None if rng.random() < 0.5 else \
        int(rng.integers(1, len(shape) + 1))
    weight = int(rng.integers(0, 2)) \
        if name in ("movstd", "movvar") else None
    run_case("complex", name, A, kb, kf, pair, dim,
             rand_endpoints(), rand_nanflag(), weight)

# --------------------------------------- empty / scalar / orient
EMPTY_SHAPES = [(0, 0), (0, 3), (3, 0), (0, 1), (1, 0), (2, 0),
                (0, 2)]
for _ in range(320):
    name = str(rng.choice(FNS))
    shape = EMPTY_SHAPES[int(rng.integers(len(EMPTY_SHAPES)))]
    A = np.zeros(shape)
    kb, kf, pair = rand_window()
    dim = None if rng.random() < 0.4 else int(rng.integers(1, 4))
    weight = int(rng.integers(0, 2)) \
        if name in ("movstd", "movvar") else None
    run_case("empty", name, A, kb, kf, pair, dim,
             rand_endpoints(), rand_nanflag(), weight)
for _ in range(160):
    name = str(rng.choice(FNS))
    A = rand_values((1, 1), nan_p=0.2, inf_p=0.1)
    kb, kf, pair = rand_window()
    dim = None if rng.random() < 0.5 else int(rng.integers(1, 4))
    weight = int(rng.integers(0, 2)) \
        if name in ("movstd", "movvar") else None
    run_case("scalar", name, A, kb, kf, pair, dim,
             rand_endpoints(), rand_nanflag(), weight)

# dim beyond ndims on non-empty arrays
for _ in range(220):
    name = str(rng.choice(FNS))
    shape = SHAPES[int(rng.integers(10))]
    A = rand_values(shape)
    kb, kf, pair = rand_window()
    dim = len(shape) + int(rng.integers(1, 4))
    weight = int(rng.integers(0, 2)) \
        if name in ("movstd", "movvar") else None
    run_case("dim_beyond", name, A, kb, kf, pair, dim,
             rand_endpoints(), rand_nanflag(), weight)
# very large dim must still return A's size, not an error
for dim in (10, 50, 100):
    for name in FNS:
        A = np.array([[1.0, 2.0], [3.0, 4.0]])
        run_case("dim_beyond", name, A, 1, 1, False, dim,
                 "shrink", None,
                 0 if name in ("movstd", "movvar") else None)

# ------------------------------------------------ extreme scale
for _ in range(260):
    name = str(rng.choice(FNS))
    scale = float(rng.choice([1e150, 1e200, 1e308, 1e-150,
                              1e-200, 1e-300]))
    shape = (1, int(rng.integers(2, 7))) if rng.random() < 0.7 \
        else (int(rng.integers(2, 5)), 1)
    A = rng.normal(0, 1, shape) * scale
    if rng.random() < 0.3:
        A = np.abs(A)
    kb, kf, pair = rand_window()
    weight = int(rng.integers(0, 2)) \
        if name in ("movstd", "movvar") else None
    run_case(f"extreme_{name}", name, A, kb, kf, pair, None,
             rand_endpoints(numeric_ok=False), rand_nanflag(),
             weight)

# ------------------------------------------- complex fill value
for _ in range(64):
    name = str(rng.choice(FNS))
    A = rand_values((1, int(rng.integers(2, 7))), nan_p=0.1,
                    inf_p=0.0)
    kb, kf, pair = rand_window()
    fill = complex(rng.normal(), rng.normal())
    weight = int(rng.integers(0, 2)) \
        if name in ("movstd", "movvar") else None
    run_case(f"complex_fill_{name}", name, A, kb, kf, pair, None, fill,
             rand_nanflag(), weight)

# -------------------------------------- conflicting nanflag pair
for name in FNS:
    for order in (("'omitnan','includenan'"),
                  ("'includenan','omitnan'")):
        extra = ",0" if name in ("movstd", "movvar") else ""
        check_err("conflicting_nanflag",
                  f"y={name}([1 NaN 3],3{extra},{order});")
        check_err("conflicting_nanflag",
                  f"y={name}([1 NaN 3],3{extra},1,{order});")

# ------------------------------------------------- SamplePoints
# Window length in sample-point units: points t, window k keeps
# sample points within [t-k/2, t+k/2] for odd/even count windows
# is not the rule -- with SamplePoints the window is the set of
# points whose sample point lies in [t(i)-kb, t(i)+kf] for
# [kb kf], and for scalar k in [t(i)-k/2, t(i)+k/2] (MathWorks
# movmean page).  Endpoints shrink is the only mode fuzzed here.
for _ in range(48):
    name = str(rng.choice(FNS))
    n = int(rng.integers(4, 10))
    t = np.sort(rng.uniform(0, 10, n))
    A = rand_values((1, n), nan_p=0.1, inf_p=0.0)
    if rng.random() < 0.5:
        kb = float(rng.uniform(0, 3))
        kf = float(rng.uniform(0, 3))
        win = f"[{kb!r} {kf!r}]"
        lo = t - kb
        hi = t + kf
    else:
        k = float(rng.uniform(0.5, 6))
        win = repr(k)
        lo = t - k / 2
        hi = t + k / 2
    weight = int(rng.integers(0, 2)) \
        if name in ("movstd", "movvar") else None
    omit = name in OMIT_DEFAULT
    exp = np.empty((1, n))
    for i in range(n):
        sel = (t >= lo[i]) & (t <= hi[i])
        window = A[0, sel]
        isnan = np.isnan(window)
        exp[0, i] = np.nan if (not omit and np.any(isnan)) \
            else stat(name, window[~isnan], weight or 0)
    extra = f",{weight}" if weight is not None else ""
    src = (f"y={name}({lit(A)},{win}{extra},"
           f"'SamplePoints',{lit(t.reshape(1, -1))});")
    check("samplepoints", src, exp)

# ------------------------------------------- datetime / duration
for name in FNS:
    extra = ",0" if name in ("movstd", "movvar") else ""
    # duration input: statistic over seconds, duration output;
    # only success (not the value) is checked through seconds()
    src = (f"y=seconds({name}(seconds([1 2 4 8]),3{extra}));")
    exp = reference(name, np.array([[1.0, 2, 4, 8]]), 1, 1,
                    None, "shrink", None, 0)
    check("duration", src, exp)
    src = (f"y=datenum({name}("
           f"datetime(2024,1,[1 2 4 8]),3{extra}));")
    # datenum of the mean date; median/min/max pick a date, and
    # std/var of dates are durations, so only mean/sum are
    # value-checked, the rest only for success via a marker
    if name in ("movmean", "movsum"):
        base = 739252.0  # datenum(2024,1,1)
        exp = reference(name, base + np.array([[0.0, 1, 3, 7]]),
                        1, 1, None, "shrink", None, 0)
        check("datetime", src, exp)
    else:
        try:
            mr.run_source(
                f"y={name}(datetime(2024,1,[1 2 4 8]),3{extra});")
            case("datetime", True)
        except Exception as exc:  # noqa: BLE001
            case("datetime", False, f"{name} datetime -> {exc}")

# --------------------------------- movstd/movvar second output
# [S,mu] = movstd(...) / [V,mu] = movvar(...) also return the
# moving mean of the elements used (MathWorks movstd page).
for _ in range(96):
    name = str(rng.choice(["movstd", "movvar"]))
    shape = SHAPES[int(rng.integers(10))]
    A = rand_values(shape)
    kb, kf, pair = rand_window()
    dim = None if rng.random() < 0.5 else \
        int(rng.integers(1, len(shape) + 1))
    weight = int(rng.integers(0, 2))
    endpoints = rand_endpoints()
    nanflag = rand_nanflag()
    src = build_call(name, A, kb, kf, pair, dim, endpoints,
                     nanflag, weight)
    src = "[y,z]=" + src[2:]
    exp_mu = reference("movmean", A, kb, kf, dim, endpoints,
                       nanflag, 0)
    try:
        env = mr.run_source(src).env
        got = np.asarray(env["z"])
        ok = got.shape == exp_mu.shape and np.allclose(
            got.astype(complex), exp_mu.astype(complex),
            rtol=1e-9, atol=1e-9, equal_nan=True)
        case("second_output", ok,
             f"{src} -> mu shape {got.shape} {got!r} != {exp_mu!r}")
    except Exception as exc:  # noqa: BLE001
        case("second_output", False, f"{src} -> ERROR {exc}")

# ------------------------------------------------ error contract
for name in FNS:
    extra = ",0" if name in ("movstd", "movvar") else ""
    for src in [
            f"y={name}();",
            f"y={name}([1 2 3]);",
            f"y={name}([1 2 3],0);",
            f"y={name}([1 2 3],-2);",
            f"y={name}([1 2 3],2.5);",
            f"y={name}([1 2 3],Inf);",
            f"y={name}([1 2 3],NaN);",
            f"y={name}([1 2 3],[1 1 1]);",
            f"y={name}([1 2 3],[-1 2]);",
            f"y={name}([1 2 3],[1.5 1]);",
            f"y={name}('abc',3);",
            f"y={name}([1 2 3],3{extra},0);",
            f"y={name}([1 2 3],3{extra},-1);",
            f"y={name}([1 2 3],3{extra},1.5);",
            f"y={name}([1 2 3],3{extra},'bogus');",
            f"y={name}([1 2 3],3{extra},'Endpoints');",
            f"y={name}([1 2 3],3{extra},'Endpoints','bogus');",
            f"y={name}([1 2 3],3{extra},'Endpoints',[0 0]);",
            f"y={name}([1 2 3],3{extra},1,1);",
    ]:
        check_err("errors", src)
for name in ("movstd", "movvar"):
    for w in ("2", "-1", "0.5", "NaN"):
        check_err("errors", f"y={name}([1 2 3],3,{w});")

# -------------------------------------------------------- report
total = sum(cases.values())
print(f"seed={SEED} cases={total} mismatches={len(mismatches)}")
for cls in sorted(cases):
    bad = sum(1 for c, _ in mismatches if c == cls)
    print(f"  {cls}: {cases[cls] - bad}/{cases[cls]} ok"
          f" ({bad} mismatches)")
from collections import Counter
tags = Counter((cls, detail.split(" ", 1)[0]
                if detail.split(" ", 1)[0] in
                ("SHAPE", "VALUE") else "OTHER")
               for cls, detail in mismatches)
for (cls, tag), count in sorted(tags.items()):
    print(f"  mismatch {cls}/{tag}: {count}")
seen = set()
for cls, detail in mismatches:
    tag = detail.split(" ", 1)[0]
    key = (cls, tag if tag in ("SHAPE", "VALUE") else "OTHER")
    if key not in seen:
        seen.add(key)
        print(f"FIRST {cls}: {detail[:320]}")
sys.exit(1 if mismatches else 0)
