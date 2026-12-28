#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Lane-2 seeded differential fuzz, Plan-2 step 190: the
descriptive-statistics family (cov, corrcoef, std, var,
skewness, kurtosis, mad, iqr, quantile, prctile, mode, median,
mean, geomean, harmmean, trimmean, rms -- all present as core
builtins in mr.py).

Oracle: NumPy/SciPy where the mapping is exact, adjusted to
the MathWorks documented contract where it differs:

  - Reduction is along the first nonsingleton dimension by
    default, or dim / vecdim / 'all'; the operating dimensions
    collapse to length 1.  An empty 0-by-0 input gives NaN
    (mode frequency 0); other empty shapes keep the collapsed
    shape (std(zeros(0,3)) is 1-by-3 NaN, std(zeros(3,0),0,2)
    is 3-by-1 NaN).
  - NaN policy: mean/median/std/var/geomean/harmmean/rms
    include NaN by default ('omitnan' drops it);
    skewness/kurtosis/mad/iqr/quantile/prctile/trimmean and
    mode treat NaN as missing and remove it by default
    (MathWorks: "treats NaN values in X as missing values and
    removes them").
  - std/var w=0 normalises by N-1 (one observation gives 0),
    w=1 by N; w may also be a nonnegative weight vector whose
    length equals the operating dimension, giving
    sum(w.*abs(A-mu_w).^2)/sum(w) with mu_w the weighted mean
    (var's second output).  Complex var/std use |dev|^2 and
    stay real; the mean output stays complex.
  - skewness/kurtosis flag=1 (default) is the biased form
    (scipy bias=True, kurtosis Fisher=False so normal=3),
    flag=0 the bias-corrected form, which requires at least
    3 (skewness) / 4 (kurtosis) elements.  An explicit dim
    that is singleton or past ndims returns NaNs the same
    size as X.  Constant data gives NaN.
  - quantile/prctile use Hazen plotting positions (sorted
    element k at (k-0.5)/n; numpy method='hazen'), 'inclusive'
    (k-1)/(n-1) and 'exclusive' k/(n+1) under 'Method';
    quantile(A,n) for integer n>1 is probabilities k/(n+1).
    iqr is the 75th minus 25th percentile.  mad flag 0 is
    mean(abs(X-mean(X))), flag 1 median(abs(X-median(X))).
  - mode returns the smallest most-frequent value (complex:
    first in magnitude/phase sorted order), its frequency,
    and [M,F,C] a cell array of sorted vectors of all values
    tied at that frequency.  median of complex data sorts by
    magnitude (phase breaks ties) and averages the two middle
    values for even counts.
  - geomean is exp(mean(log(X))) (principal log, so negative
    and complex data keep their complex answer), harmmean is
    n/sum(1./X); trimmean trims k=n*(percent/100)/2 from each
    end, k rounded to nearest by default, 'floor' down,
    'weighted' by fractional boundary weights.
  - cov(A) treats columns as variables (a vector gives its
    variance), cov(A,B) the pair as two variables; w=0/1 as
    var; nanflag 'includenan' (default) / 'omitrows' /
    'partialrows'; complex data gives the Hermitian form.
    corrcoef adds P (two-sided t p-value), RL/RU (Fisher-z
    bounds, 'Alpha'), 'Rows' all/complete/pairwise; the
    P/RL/RU diagonals are 1, a constant or NaN column has
    NaN diagonal in R.
  - rms is sqrt(mean(abs(X).^2)) along the operating
    dimension, 'omitnan' dropping NaNs.

Documented differences / Taraz extensions NOT counted:
mean(A,w,...) and cov weight vectors (Taraz extensions, no
MATLAB syntax), 'omitnan'/'includenan' accepted by
skewness/kurtosis/mad/iqr/quantile/trimmean (MATLAB removes
NaN unconditionally there), quantile 'Method'
midpoint/inclusive/exclusive names (step 166), corrcoef of a
single constant/NaN variable and skewness/kurtosis of a
single element under flag=1 (unverified), complex
skewness/kurtosis/mad/iqr/quantile/trimmean (unverified).

Every name is a core builtin in mr.py and an ext module cannot
override a core builtin (the loader raises on a name
collision), so mismatches are core defects for the
coordinator; see ext_fuzz190.py and test_fuzz_190.py.

    python3 fuzz_190.py [seed]

Exit 0 = 0 mismatches; prints case/mismatch counts by class.
"""
import itertools
import math
import sys
import warnings

import numpy as np
from scipy import stats

import mr

warnings.filterwarnings("ignore")

SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 190190
rng = np.random.default_rng(SEED)

cases = {}
mismatches = []


def case(cls, ok, detail=""):
    cases[cls] = cases.get(cls, 0) + 1
    if not ok:
        mismatches.append((cls, detail))


# ------------------------------------------------------- calling
def num(v):
    was_complex = isinstance(v, complex)
    v = complex(v)

    def part(x):
        if math.isnan(x):
            return "NaN"
        if math.isinf(x):
            return "Inf" if x > 0 else "-Inf"
        return repr(float(x))

    if v.imag == 0 and not was_complex:
        return part(v.real)
    return f"complex({part(v.real)},{part(v.imag)})"


def lit(A):
    A = np.asarray(A)
    if A.size == 0:
        if A.shape == (0, 0):
            return "complex([],[])" if np.iscomplexobj(A) else "[]"
        z = f"zeros({A.shape[0]},{A.shape[1]})"
        return f"complex({z},{z})" if np.iscomplexobj(A) else z
    if A.ndim > 2:
        flat = A.ravel(order="F")
        return (f"reshape({lit(flat.reshape(1, -1))},"
                f"{','.join(map(str, A.shape))})")
    rows = [" ".join(num(x.item()) for x in row) for row in A]
    return "[" + ";".join(rows) + "]"


def close(got, exp):
    if not isinstance(got, np.ndarray):
        return False
    if got.shape != exp.shape:
        return False
    if np.iscomplexobj(got) != np.iscomplexobj(exp):
        # a purely real result may come back real where the
        # reference is complex only if every imag part is 0
        if not (np.iscomplexobj(exp)
                and np.all(np.imag(exp) == 0)):
            return False
    g = got.astype(complex).ravel()
    e = np.asarray(exp, dtype=complex).ravel()
    for x, y in zip(g, e):
        for a, b in ((x.real, y.real), (x.imag, y.imag)):
            if math.isnan(a) or math.isnan(b):
                if not (math.isnan(a) and math.isnan(b)):
                    return False
                continue
            if math.isinf(a) or math.isinf(b):
                if a != b:
                    return False
                continue
            if abs(a - b) > 1e-9 * max(1.0, abs(a), abs(b)):
                return False
    return True


def check(cls, src, expected):
    try:
        env = mr.run_source(src).env
    except Exception as exc:             # noqa: BLE001
        case(cls, False, f"{src} -> ERROR {exc}")
        return
    bad = []
    for k, exp in expected.items():
        if isinstance(exp, list):        # mode cell output
            got = env.get(k)
            try:
                flat = [got.data[i][j]
                        for j in range(got.shape[1])
                        for i in range(got.shape[0])]
                ok = got.shape == exp[0] and len(flat) == len(exp[1]) \
                    and all(close(np.asarray(c), np.asarray(w))
                            for c, w in zip(flat, exp[1]))
            except Exception:            # noqa: BLE001
                ok = False
            if not ok:
                bad.append(k)
        elif k not in env or not close(env[k], np.asarray(exp)):
            bad.append(k)
    case(cls, not bad,
         f"{src} -> bad {bad} got "
         + ", ".join(f"{k}={env.get(k)!r}"[:110] for k in bad)
         + " want "
         + ", ".join(f"{k}={expected[k]!r}"[:110] for k in bad))


def check_err(cls, src):
    try:
        mr.run_source(src)
    except mr.EvalError:
        case(cls, True)
    except Exception as exc:             # noqa: BLE001
        case(cls, False, f"{src} -> wrong error {exc!r}")
    else:
        case(cls, False, f"{src} -> no error")


# ----------------------------------------------------- reference
def first_nonsingleton(shape):
    for i, n in enumerate(shape):
        if n != 1:
            return i
    return 0


def slices_of(A, dim):
    """(slices, out_shape) in column-major output order.
    dim: None (default), 'all', or tuple of 0-based axes."""
    A = np.asarray(A)
    if dim == "all":
        return [A.ravel(order="F")], (1, 1)
    if dim is None:
        if A.shape == (0, 0):
            return [A.ravel()], (1, 1)
        dim = (first_nonsingleton(A.shape),)
    nd = max(A.ndim, max(dim) + 1)
    shape = A.shape + (1,) * (nd - A.ndim)
    full_shape = tuple(1 if i in dim else shape[i]
                       for i in range(nd))
    out_shape = full_shape
    while len(out_shape) > 2 and out_shape[-1] == 1:
        out_shape = out_shape[:-1]     # trailing singleton
    padded = A.reshape(shape)
    slices = []
    for idx in itertools.product(
            *[range(n) for n in full_shape[::-1]]):
        idx = idx[::-1]
        key = tuple(slice(None) if i in dim else idx[i]
                    for i in range(nd))
        slices.append(padded[key].ravel(order="F"))
    # product over reversed axes = column-major order
    return slices, out_shape


def assemble(vals, shape, dtype=float):
    return np.array(vals, dtype=dtype).reshape(shape, order="F")


def drop_nan(x):
    x = np.asarray(x)
    if np.iscomplexobj(x):
        return x[~(np.isnan(x.real) | np.isnan(x.imag))]
    return x[~np.isnan(x)]


def has_nan(x):
    x = np.asarray(x)
    if np.iscomplexobj(x):
        return bool(np.any(np.isnan(x.real) | np.isnan(x.imag)))
    return bool(np.any(np.isnan(x)))


def ref_mean(x, omit):
    if omit:
        x = drop_nan(x)
    if x.size == 0:
        return np.nan + 0j if np.iscomplexobj(x) else np.nan
    if np.iscomplexobj(x):
        # MATLAB averages real and imaginary parts separately;
        # an Inf real part does not poison the imaginary mean
        return complex(np.mean(x.real), np.mean(x.imag))
    return np.mean(x)


def ref_var(x, w, omit):
    """(var, mean) for scalar w in {0,1} or a weight vector."""
    x = np.asarray(x)
    if isinstance(w, np.ndarray):
        ww = w.astype(float)
        if omit:
            keep = ~np.isnan(x.real) & ~np.isnan(x.imag) \
                if np.iscomplexobj(x) else ~np.isnan(x)
            x, ww = x[keep], ww[keep]
        if x.size == 0 or np.sum(ww) == 0:
            return np.nan, (np.nan + 0j if np.iscomplexobj(x)
                            else np.nan)
        mu = np.sum(ww * x.real) / np.sum(ww) \
            + 1j * np.sum(ww * x.imag) / np.sum(ww) \
            if np.iscomplexobj(x) else \
            np.sum(ww * x) / np.sum(ww)
        var = np.sum(ww * np.abs(x - mu) ** 2) / np.sum(ww)
        return float(var), mu
    if omit:
        x = drop_nan(x)
    if x.size == 0:
        return np.nan, (np.nan + 0j if np.iscomplexobj(x)
                        else np.nan)
    mu = ref_mean(x, False)
    if x.size == 1:
        # one observation: 0, unless it is NaN/Inf (missing
        # values stay missing, per the std/var dim contract)
        return (0.0 if np.isfinite(x[0]) else np.nan), mu
    denom = x.size if w == 1 else x.size - 1
    return float(np.sum(np.abs(x - mu) ** 2) / denom), mu


def sort_complex(x):
    return sorted(x, key=lambda z: (abs(z),
                                    math.atan2(z.imag, z.real)
                                    if not (z.imag == 0
                                            and z.real < 0)
                                    else math.pi))


def ref_median(x, omit):
    if omit:
        x = drop_nan(x)
    if x.size == 0 or has_nan(x):
        return np.nan + 0j if np.iscomplexobj(x) else np.nan
    if np.iscomplexobj(x):
        xs = sort_complex([complex(v) for v in x])
    else:
        xs = sorted(float(v) for v in x)
    n = len(xs)
    if n % 2:
        return xs[n // 2]
    return (xs[n // 2 - 1] + xs[n // 2]) / 2


def ref_mode(x):
    """(mode, freq, tied column) -- NaN is missing, removed."""
    x = drop_nan(np.asarray(x))
    if x.size == 0:
        return np.nan, 0.0, None
    vals, counts = {}, {}
    for v in x:
        key = complex(v) if np.iscomplexobj(x) else float(v)
        if key == 0:
            key = type(key)(0)          # -0 groups with 0
        vals[key] = v
        counts[key] = counts.get(key, 0) + 1
    freq = max(counts.values())
    tied = [k for k, c in counts.items() if c == freq]
    if np.iscomplexobj(x):
        tied = sort_complex(tied)
    else:
        tied = sorted(tied)
    col = np.array(tied, dtype=complex if np.iscomplexobj(x)
                   else float).reshape(-1, 1)
    return tied[0], float(freq), col


def quantile1(x, probs, method="midpoint"):
    """Hazen / inclusive / exclusive, NaN removed."""
    x = drop_nan(np.asarray(x, dtype=float))
    if x.size == 0:
        return np.full(len(probs), np.nan)
    xs = np.sort(x)
    if xs.size == 1:
        return np.full(len(probs), xs[0])
    p = np.asarray(probs, float)
    if method == "inclusive":
        pos = p * (xs.size - 1)
    elif method == "exclusive":
        pos = np.clip(p * (xs.size + 1) - 1.0, 0, xs.size - 1)
    else:
        pos = np.clip(p * xs.size - 0.5, 0, xs.size - 1)
    lo = np.floor(pos).astype(int)
    hi = np.minimum(lo + 1, xs.size - 1)
    frac = pos - lo
    with np.errstate(all="ignore"):
        out = np.where(frac == 0, xs[lo],
                       (1.0 - frac) * xs[lo] + frac * xs[hi])
    return out


def ref_skew_kurt(name, x, flag):
    x = drop_nan(np.asarray(x, dtype=float))   # removed default
    n = x.size
    if n == 0 or np.any(np.isinf(x)):
        # Inf data: centred moments are NaN in MATLAB too
        if n and np.all(np.isinf(x)) and len(set(x.tolist())) == 1:
            return np.nan
        if n == 0:
            return np.nan
        return np.nan
    if np.all(x == x[0]):
        return np.nan                    # constant, n >= 2 here
    if name == "skewness":
        if flag == 0 and n < 3:
            return np.nan
        return float(stats.skew(x, bias=(flag == 1)))
    if flag == 0 and n < 4:
        return np.nan
    return float(stats.kurtosis(x, fisher=False,
                                 bias=(flag == 1)))


def ref_mad(x, flag):
    x = drop_nan(np.asarray(x, dtype=float))
    if x.size == 0:
        return np.nan
    if flag == 1:
        med = ref_median(x, False)
        return float(ref_median(np.abs(x - med), False))
    with np.errstate(all="ignore"):
        return float(np.mean(np.abs(x - np.mean(x))))


def ref_geomean(x, omit):
    if omit:
        x = drop_nan(x)
    if x.size == 0 or has_nan(x):
        return np.nan + 0j if np.iscomplexobj(x) else np.nan
    with np.errstate(all="ignore"):
        out = np.exp(np.mean(np.log(x.astype(complex))))
    if not np.iscomplexobj(x) and np.all(np.asarray(x) >= 0):
        return float(out.real)
    return complex(out)


def ref_harmmean(x, omit):
    if omit:
        x = drop_nan(x)
    if x.size == 0 or has_nan(x):
        return np.nan + 0j if np.iscomplexobj(x) else np.nan
    with np.errstate(all="ignore"):
        if np.iscomplexobj(x):
            return complex(x.size / np.sum(1.0 / x.astype(complex)))
        return float(x.size / np.sum(1.0 / x.astype(float)))


def ref_trimmean(x, percent, flag):
    x = drop_nan(np.asarray(x, dtype=float))   # removed default
    n = x.size
    if n == 0:
        return np.nan
    xs = np.sort(x)
    k = n * (percent / 100.0) / 2.0
    if flag == "weighted":
        idx = np.arange(1, n + 1, dtype=float)
        w = np.minimum(np.clip(idx - k, 0, 1),
                       np.clip(n - idx + 1 - k, 0, 1))
        if np.sum(w) == 0:
            return np.nan
        with np.errstate(all="ignore"):
            return float(np.sum(w * xs) / np.sum(w))
    k = int(math.floor(k)) if flag == "floor" \
        else int(math.floor(k + 0.5))
    if 2 * k >= n:
        return np.nan
    kept = xs[k:n - k] if k else xs
    with np.errstate(all="ignore"):
        return float(np.mean(kept))


def ref_rms(x, omit):
    if omit:
        x = drop_nan(x)
    if x.size == 0:
        return np.nan
    with np.errstate(all="ignore"):
        return float(np.sqrt(np.mean(np.abs(x) ** 2)))


# ------------------------------------------------------- generators
POOL = [0.0, -0.0, 1.0, 2.0, 3.0, -1.0, 2.5, -4.0, 10.0,
        np.nan, np.inf, -np.inf, 1.0, 2.0, 0.5]
CPOOL = [0j, 1 + 1j, 1 - 1j, 2 + 0j, -1j, 3j, 2 - 2j, 1 + 1j,
         complex(np.nan, 1), complex(np.inf, 1), -2 + 0j, 0.5j]
SHAPES = [(1, 1), (1, 5), (6, 1), (3, 4), (4, 3), (2, 2),
          (1, 9), (8, 1), (2, 3, 2), (3, 1, 2), (5, 5)]


def rand_mat(shape, pool=POOL, dtype=float):
    if rng.random() < 0.55:
        # continuous data: the ordinary contract
        A = np.round(rng.normal(0, 3, shape), 3)
        if dtype == complex:
            A = A + 1j * np.round(rng.normal(0, 3, shape), 3)
        r = rng.random(shape)
        A = A.astype(dtype)
        A[r < 0.07] = np.nan
        A[(r >= 0.07) & (r < 0.10)] = np.inf
        return A
    vals = [pool[int(rng.integers(len(pool)))]
            for _ in range(int(np.prod(shape)))]
    return np.array(vals, dtype=dtype).reshape(shape)


def dim_arg(dim):
    if dim is None:
        return ""
    if dim == "all":
        return ",'all'"
    if len(dim) == 1:
        return f",{dim[0] + 1}"
    return ",[" + " ".join(str(d + 1) for d in dim) + "]"


def rand_dim(A, allow_all=True):
    r = rng.random()
    if r < 0.45:
        return None
    if allow_all and r < 0.55:
        return "all"
    if r < 0.85 or A.ndim < 3:
        return (int(rng.integers(0, A.ndim + 1)),)
    dims = tuple(sorted(rng.choice(A.ndim, size=2,
                                    replace=False).tolist()))
    return dims


# ---- mean/median/std/var/mode/iqr/mad/geomean/harmmean/rms
REDUCE = ["mean", "median", "std", "var", "mode", "iqr", "mad",
          "geomean", "harmmean", "rms"]
for _ in range(2400):
    name = str(rng.choice(REDUCE))
    A = rand_mat(SHAPES[int(rng.integers(len(SHAPES)))])
    dim = rand_dim(A)
    omit = bool(rng.random() < 0.4)
    nanflag = ""
    # functions that remove NaN by default take no nanflag in
    # MATLAB; the includenan extension is not fuzzed
    if name in ("mean", "median", "std", "var", "geomean",
                "harmmean", "rms"):
        nanflag = ",'omitnan'" if omit else \
            (",'includenan'" if rng.random() < 0.3 else "")
    else:
        omit = True                      # removed by default
    slices, shape = slices_of(A, dim)
    if name == "mean" and dim not in (None, "all") \
            and len(dim) == 1 and (dim[0] >= A.ndim
                                   or A.shape[dim[0]] == 1):
        # mean returns A itself there, omitnan notwithstanding
        nanflag2 = ",'omitnan'" if omit else ""
        check("reduce_real",
              f"c=mean({lit(A)}{dim_arg(dim)}{nanflag2});",
              {"c": A})
        continue
    if name == "mean":
        vals = [ref_mean(x, omit) for x in slices]
        src = f"c=mean({lit(A)}{dim_arg(dim)}{nanflag});"
        exp = {"c": assemble(vals, shape)}
    elif name == "median":
        vals = [ref_median(x, omit) for x in slices]
        src = f"c=median({lit(A)}{dim_arg(dim)}{nanflag});"
        exp = {"c": assemble(vals, shape)}
    elif name in ("std", "var"):
        w = int(rng.integers(0, 2))
        show_w = rng.random() < 0.85 or dim is not None
        pairs = [ref_var(x, w if show_w else 0, omit)
                 for x in slices]
        warg = f",{w}" if show_w else ""
        if name == "var" and rng.random() < 0.5:
            src = (f"[c,m]=var({lit(A)}{warg}{dim_arg(dim)}"
                   f"{nanflag});")
            exp = {"c": assemble([p[0] for p in pairs], shape),
                   "m": assemble([p[1] for p in pairs], shape)}
        else:
            src = f"c={name}({lit(A)}{warg}{dim_arg(dim)}{nanflag});"
            vals = [math.sqrt(p[0]) if name == "std" else p[0]
                    for p in pairs]
            exp = {"c": assemble(vals, shape)}
    elif name == "mode":
        pairs = [ref_mode(x) for x in slices]
        src = f"[c,f]=mode({lit(A)}{dim_arg(dim)});"
        exp = {"c": assemble([p[0] for p in pairs], shape),
               "f": assemble([p[1] for p in pairs], shape)}
    elif name == "iqr":
        vals = [quantile1(x, [0.75])[0] - quantile1(x, [0.25])[0]
                for x in slices]
        src = f"c=iqr({lit(A)}{dim_arg(dim)});"
        exp = {"c": assemble(vals, shape)}
    elif name == "mad":
        flag = int(rng.integers(0, 2))
        show = rng.random() < 0.85 or dim is not None
        vals = [ref_mad(x, flag if show else 0) for x in slices]
        src = (f"c=mad({lit(A)}"
               + (f",{flag}" if show else "")
               + f"{dim_arg(dim)});")
        exp = {"c": assemble(vals, shape)}
    elif name == "geomean":
        vals = [ref_geomean(x, omit) for x in slices]
        src = f"c=geomean({lit(A)}{dim_arg(dim)}{nanflag});"
        dtype = complex if any(isinstance(v, complex)
                               for v in vals) else float
        exp = {"c": assemble(vals, shape, dtype)}
    elif name == "harmmean":
        vals = [ref_harmmean(x, omit) for x in slices]
        src = f"c=harmmean({lit(A)}{dim_arg(dim)}{nanflag});"
        exp = {"c": assemble(vals, shape)}
    else:                                # rms
        vals = [ref_rms(x, omit) for x in slices]
        src = f"c=rms({lit(A)}{dim_arg(dim)}{nanflag});"
        exp = {"c": assemble(vals, shape)}
    check("reduce_real", src, exp)

# ---- skewness / kurtosis (NaN removed by default)
for _ in range(700):
    name = str(rng.choice(["skewness", "kurtosis"]))
    A = rand_mat(SHAPES[int(rng.integers(len(SHAPES)))])
    dim = rand_dim(A)
    flag = int(rng.integers(0, 2))
    show = rng.random() < 0.85 or dim is not None
    slices, shape = slices_of(A, dim)
    # explicit singleton/past-ndims dim has its own class below;
    # single-element slices under flag=1 are unverified
    if dim not in (None, "all") and len(dim) == 1 and (
            dim[0] >= A.ndim or A.shape[dim[0]] == 1):
        continue
    if any(len(drop_nan(x)) == 1 for x in slices):
        continue
    vals = [ref_skew_kurt(name, x, flag if show else 1)
            for x in slices]
    src = (f"c={name}({lit(A)}"
           + (f",{flag}" if show else "")
           + f"{dim_arg(dim)});")
    check("skew_kurt", src, {"c": assemble(vals, shape)})

# explicit singleton / past-ndims dim: NaNs the same size as X
for _ in range(120):
    name = str(rng.choice(["skewness", "kurtosis"]))
    A = rand_mat(SHAPES[int(rng.integers(8))])
    dim = int(rng.choice([d for d in range(3)
                          if d >= A.ndim or A.shape[d] == 1]
                         or [2]))
    flag = int(rng.integers(0, 2))
    src = f"c={name}({lit(A)},{flag},{dim + 1});"
    check("skew_kurt_dim_singleton", src,
          {"c": np.full(A.shape, np.nan)})

# ---- trimmean (NaN removed by default)
for _ in range(500):
    A = rand_mat(SHAPES[int(rng.integers(len(SHAPES)))])
    dim = rand_dim(A)
    percent = float(rng.choice([0, 10, 25, 33, 50, 80, 100]))
    flag = str(rng.choice(["round", "floor", "weighted"]))
    show_flag = rng.random() < 0.7
    slices, shape = slices_of(A, dim)
    vals = [ref_trimmean(x, percent, flag if show_flag else "round")
            for x in slices]
    src = (f"c=trimmean({lit(A)},{percent:g}"
           + (f",'{flag}'" if show_flag else "")
           + f"{dim_arg(dim)});")
    check("trimmean", src, {"c": assemble(vals, shape)})

# ---- weighted var/std (weight vector)
for _ in range(450):
    name = str(rng.choice(["var", "std"]))
    A = rand_mat(SHAPES[int(rng.integers(8))])
    dim = None if rng.random() < 0.5 else \
        (int(rng.integers(0, A.ndim)),)
    axis = first_nonsingleton(A.shape) if dim is None else dim[0]
    n = A.shape[axis]
    w = np.round(rng.random(n) * 2, 3)
    if rng.random() < 0.3 and n > 1:
        w[int(rng.integers(n))] = 0.0
    if np.sum(w) == 0:
        w[0] = 1.0
    omit = bool(rng.random() < 0.4)
    slices, shape = slices_of(A, dim)
    pairs = [ref_var(x, w, omit) for x in slices]
    wlit = "[" + " ".join(repr(float(v)) for v in w) + "]"
    nanflag = ",'omitnan'" if omit else ""
    if name == "var" and rng.random() < 0.5:
        src = f"[c,m]=var({lit(A)},{wlit}{dim_arg(dim)}{nanflag});"
        exp = {"c": assemble([p[0] for p in pairs], shape),
               "m": assemble([p[1] for p in pairs], shape)}
    else:
        src = f"c={name}({lit(A)},{wlit}{dim_arg(dim)}{nanflag});"
        vals = [math.sqrt(p[0]) if name == "std" else p[0]
                for p in pairs]
        exp = {"c": assemble(vals, shape)}
    check("weighted_var_std", src, exp)

# ---- quantile / prctile
for _ in range(700):
    name = str(rng.choice(["quantile", "prctile"]))
    A = rand_mat(SHAPES[int(rng.integers(len(SHAPES)))])
    dim = rand_dim(A)
    method = str(rng.choice(["midpoint", "inclusive",
                              "exclusive"]))
    show_method = rng.random() < 0.4
    scale = 100.0 if name == "prctile" else 1.0
    if name == "quantile" and rng.random() < 0.15:
        nq = int(rng.integers(2, 6))
        probs = [(k + 1) / (nq + 1) for k in range(nq)]
        parg = str(nq)
        pshape = (1, nq)
    else:
        k = int(rng.integers(1, 5))
        probs = sorted(rng.choice(
            [0.0, 0.1, 0.25, 0.5, 0.75, 0.9, 1.0], size=k,
            replace=True).tolist())
        if k == 1:
            parg = repr(probs[0] * scale)
            pshape = (1, 1)
        elif rng.random() < 0.5:
            parg = "[" + " ".join(repr(p * scale)
                                   for p in probs) + "]"
            pshape = (1, k)
        else:
            parg = "[" + ";".join(repr(p * scale)
                                   for p in probs) + "]"
            pshape = (k, 1)
    slices, shape = slices_of(A, dim)
    cols = [quantile1(x, probs, method if show_method
                      else "midpoint") for x in slices]
    block = np.array(cols, float).T if cols else \
        np.empty((len(probs), 0))
    if dim == "all":
        exp_c = block.reshape(-1, 1)
    elif dim is None and A.ndim == 2 and min(A.shape) == 1:
        exp_c = block.ravel(order="F").reshape(pshape, order="F")
    else:
        axis = dim[0] if isinstance(dim, tuple) else \
            first_nonsingleton(A.shape)
        out_shape = list(shape)
        while len(out_shape) <= axis:
            out_shape.append(1)
        out_shape[axis] = len(probs)
        red = [s for i, s in enumerate(shape) if i != axis] \
            if axis < len(shape) else list(shape)
        moved = block.reshape([len(probs)] + red, order="F") \
            if red else block.reshape(len(probs), 1)
        if axis == 0:
            exp_c = moved
        else:
            perm, src_it = [], iter(range(1, moved.ndim))
            for i in range(moved.ndim):
                perm.append(0 if i == axis else next(src_it))
            exp_c = np.transpose(moved, perm)
        # trailing singleton dims are not observable
        while exp_c.ndim > 2 and exp_c.shape[-1] == 1:
            exp_c = exp_c[..., 0]
    src = (f"c={name}({lit(A)},{parg}{dim_arg(dim)}"
           + (f",'Method','{method}'" if show_method else "")
           + ");")
    check("quantile_prctile", src, {"c": exp_c})

# ---- cov
def ref_cov(mat, w, nanflag):
    mat = np.asarray(mat)
    p = mat.shape[1]
    dtype = complex if np.iscomplexobj(mat) else float
    if nanflag == "partialrows":
        C = np.empty((p, p), dtype=dtype)
        nanmask = np.isnan(mat)
        for i in range(p):
            for j in range(p):
                ok = ~nanmask[:, i] & ~nanmask[:, j]
                x, y = mat[ok, i], mat[ok, j]
                if len(x) == 0:
                    C[i, j] = np.nan
                elif len(x) == 1:
                    C[i, j] = 0.0
                else:
                    denom = len(x) if w == 1 else len(x) - 1
                    C[i, j] = np.sum(np.conj(x - np.mean(x))
                                     * (y - np.mean(y))) / denom
        return C
    if nanflag == "omitrows":
        mat = mat[~np.any(np.isnan(mat), axis=1)]
    n = mat.shape[0]
    if n == 0:
        return np.full((p, p), np.nan, dtype=dtype)
    if n == 1:
        return np.zeros((p, p), dtype=dtype)
    xc = mat - np.mean(mat, axis=0)
    denom = n if w == 1 else n - 1
    return xc.conj().T @ xc / denom


def obs_matrix(A):
    A = np.asarray(A)
    if A.shape[0] == 1 and A.shape[1] != 1:
        return A.T
    return A


for _ in range(600):
    cx = rng.random() < 0.25
    pool, dtype = (CPOOL, complex) if cx else (POOL, float)
    pair = rng.random() < 0.4
    w = int(rng.integers(0, 2))
    show_w = rng.random() < 0.6
    nanflag = str(rng.choice(["includenan", "omitrows",
                               "partialrows"]))
    show_nf = rng.random() < 0.6
    if pair:
        shape = SHAPES[int(rng.integers(8))]
        A = rand_mat(shape, pool, dtype)
        B = rand_mat(shape, pool, dtype)
        if A.size == 1 and B.size == 1 and not cx \
                and float(B.ravel()[0]) in (0.0, 1.0):
            # cov(scalar,0/1) is the w form, not a pair; the
            # syntax cannot express a scalar pair with B in
            # {0,1} (step 190 class 6), so skip generation.
            continue
        mat = np.column_stack([A.ravel(order="F"),
                               B.ravel(order="F")])
        src = f"c=cov({lit(A)},{lit(B)}"
    else:
        A = rand_mat(SHAPES[int(rng.integers(8))], pool, dtype)
        mat = obs_matrix(A)
        src = f"c=cov({lit(A)}"
    if show_w:
        src += f",{w}"
    if show_nf:
        src += f",'{nanflag}'"
    src += ");"
    exp = ref_cov(mat, w if show_w else 0,
                  nanflag if show_nf else "includenan")
    check("cov", src, {"c": exp})

# ---- corrcoef
def ref_corrcoef(mat, rows, alpha):
    mat = np.asarray(mat)
    if rows == "complete":
        mat = mat[~np.any(np.isnan(mat), axis=1)]
    p = mat.shape[1]
    dtype = complex if np.iscomplexobj(mat) else float
    R = np.empty((p, p), dtype=dtype)
    P = np.ones((p, p))
    RL = np.ones((p, p))
    RU = np.ones((p, p))
    for i in range(p):
        for j in range(p):
            if rows == "pairwise":
                ok = ~np.isnan(mat[:, i]) & ~np.isnan(mat[:, j])
                x, y = mat[ok, i], mat[ok, j]
            else:
                x, y = mat[:, i], mat[:, j]
            n = len(x)
            if i == j:
                good = n >= 2 and np.all(np.isfinite(x)) \
                    and np.any(x != x[0])
                R[i, j] = 1.0 if good else np.nan
                continue
            if n < 2 or has_nan(x) or has_nan(y) \
                    or not np.all(np.isfinite(x)) \
                    or not np.all(np.isfinite(y)) \
                    or np.all(x == x[0]) or np.all(y == y[0]):
                R[i, j] = np.nan
                P[i, j] = RL[i, j] = RU[i, j] = np.nan
                continue
            if np.iscomplexobj(mat):
                xc, yc = x - np.mean(x), y - np.mean(y)
                r = np.sum(np.conj(xc) * yc) / np.sqrt(
                    np.sum(np.abs(xc) ** 2)
                    * np.sum(np.abs(yc) ** 2))
                R[i, j] = r
                P[i, j] = RL[i, j] = RU[i, j] = np.nan
                continue
            r = float(np.corrcoef(x, y)[0, 1])
            r = min(1.0, max(-1.0, r))
            R[i, j] = r
            if n == 2:
                # 0 degrees of freedom: p and bounds undefined
                # (alpha endpoints aside, step 170)
                P[i, j] = np.nan
                if alpha == 0:
                    RL[i, j], RU[i, j] = -1.0, 1.0
                elif alpha == 1:
                    RL[i, j] = RU[i, j] = r
                else:
                    RL[i, j] = RU[i, j] = np.nan
            elif abs(r) == 1:
                P[i, j] = 0.0
                RL[i, j] = RU[i, j] = r
            else:
                t = r * math.sqrt((n - 2) / (1 - r ** 2))
                P[i, j] = 2 * stats.t.sf(abs(t), n - 2)
                if alpha == 0:
                    RL[i, j], RU[i, j] = -1.0, 1.0
                elif alpha == 1:
                    RL[i, j] = RU[i, j] = r
                elif n == 3:
                    RL[i, j], RU[i, j] = -1.0, 1.0
                else:
                    z = math.atanh(r)
                    half = stats.norm.ppf(1 - alpha / 2) \
                        / math.sqrt(n - 3)
                    RL[i, j] = math.tanh(z - half)
                    RU[i, j] = math.tanh(z + half)
    return R, P, RL, RU


for _ in range(600):
    cx = rng.random() < 0.2
    pool, dtype = (CPOOL, complex) if cx else (POOL, float)
    pair = rng.random() < 0.35
    rows = str(rng.choice(["all", "complete", "pairwise"]))
    alpha = float(rng.choice([0.05, 0.01, 0.1, 0.5]))
    show_rows = rng.random() < 0.6
    show_alpha = rng.random() < 0.4
    if pair:
        shape = SHAPES[int(rng.integers(8))]
        if min(shape) > 1 and rng.random() < 0.5:
            shape = (shape[0], 1)
        A = rand_mat(shape, pool, dtype)
        B = rand_mat(shape, pool, dtype)
        if A.size == 1:
            continue
        mat = np.column_stack([A.ravel(order="F"),
                               B.ravel(order="F")])
        src = f"corrcoef({lit(A)},{lit(B)}"
    else:
        A = rand_mat(SHAPES[int(rng.integers(8))], pool, dtype)
        if min(A.shape) == 1:
            continue            # single variable: unverified
        mat = A
        src = f"corrcoef({lit(A)}"
    opts = ""
    if show_alpha:
        opts += f",'Alpha',{alpha}"
    if show_rows:
        opts += f",'Rows','{rows}'"
    R, P, RL, RU = ref_corrcoef(
        mat, rows if show_rows else "all",
        alpha if show_alpha else 0.05)
    off = R[~np.eye(R.shape[0], dtype=bool)] if R.size > 1 \
        else np.empty(0)
    if cx or np.any(np.abs(off) > 1 - 1e-9):
        # P/RL/RU with complex R is an error in MATLAB; near
        # |r|=1 the p-value/bounds are ill-conditioned (a
        # 1e-16 change in r moves p by ~1e-8), so only R is
        # compared there
        check("corrcoef", f"c={src}{opts});", {"c": R})
    else:
        check("corrcoef", f"[c,p,rl,ru]={src}{opts});",
              {"c": R, "p": P, "rl": RL, "ru": RU})

# ---- complex reductions (median/mode documented complex)
for _ in range(500):
    name = str(rng.choice(["mean", "median", "std", "var",
                            "mode", "geomean", "harmmean", "rms"]))
    A = rand_mat(SHAPES[int(rng.integers(8))], CPOOL, complex)
    dim = rand_dim(A)
    omit = bool(rng.random() < 0.4)
    nanflag = ",'omitnan'" if omit else ""
    slices, shape = slices_of(A, dim)
    if name == "mean" and dim not in (None, "all") \
            and len(dim) == 1 and (dim[0] >= A.ndim
                                   or A.shape[dim[0]] == 1):
        # mean returns A itself there, omitnan notwithstanding
        nanflag2 = ",'omitnan'" if omit else ""
        check("complex_reduce",
              f"c=mean({lit(A)}{dim_arg(dim)}{nanflag2});",
              {"c": A})
        continue
    if name == "mean":
        if omit and any(len(drop_nan(x)) == 0 for x in slices):
            continue
        vals = [ref_mean(x, omit) for x in slices]
        src = f"c=mean({lit(A)}{dim_arg(dim)}{nanflag});"
        exp = {"c": assemble(vals, shape, complex)}
    elif name == "median":
        if not omit and has_nan(A):
            continue            # complex NaN median unverified
        vals = [ref_median(x, omit) for x in slices]
        src = f"c=median({lit(A)}{dim_arg(dim)}{nanflag});"
        exp = {"c": assemble(vals, shape, complex)}
    elif name in ("std", "var"):
        if omit and any(len(drop_nan(x)) == 0 for x in slices):
            continue
        w = int(rng.integers(0, 2))
        pairs = [ref_var(x, w, omit) for x in slices]
        if name == "var":
            src = f"[c,m]=var({lit(A)},{w}{dim_arg(dim)}{nanflag});"
            exp = {"c": assemble([p[0] for p in pairs], shape),
                   "m": assemble([p[1] for p in pairs], shape,
                                 complex)}
        else:
            src = f"c=std({lit(A)},{w}{dim_arg(dim)}{nanflag});"
            exp = {"c": assemble([math.sqrt(p[0]) for p in pairs],
                                 shape)}
    elif name == "mode":
        pairs = [ref_mode(x) for x in slices]
        src = f"[c,f]=mode({lit(A)}{dim_arg(dim)});"
        exp = {"c": assemble([p[0] for p in pairs], shape, complex),
               "f": assemble([p[1] for p in pairs], shape)}
    elif name == "geomean":
        vals = [ref_geomean(x, omit) for x in slices]
        src = f"c=geomean({lit(A)}{dim_arg(dim)}{nanflag});"
        exp = {"c": assemble(vals, shape, complex)}
    elif name == "harmmean":
        vals = [ref_harmmean(x, omit) for x in slices]
        src = f"c=harmmean({lit(A)}{dim_arg(dim)}{nanflag});"
        exp = {"c": assemble(vals, shape, complex)}
    else:
        vals = [ref_rms(x, omit) for x in slices]
        src = f"c=rms({lit(A)}{dim_arg(dim)}{nanflag});"
        exp = {"c": assemble(vals, shape)}
    check("complex_reduce", src, exp)

# ---- mode third output [M,F,C]
for _ in range(250):
    A = rand_mat(SHAPES[int(rng.integers(8))])
    dim = rand_dim(A)
    slices, shape = slices_of(A, dim)
    pairs = [ref_mode(x) for x in slices]
    if any(p[2] is None for p in pairs):
        continue                # empty/all-NaN cell unverified
    src = f"[c,f,cc]=mode({lit(A)}{dim_arg(dim)});"
    check("mode_third", src,
          {"c": assemble([p[0] for p in pairs], shape),
           "f": assemble([p[1] for p in pairs], shape),
           "cc": [shape, [p[2] for p in pairs]]})

# ---- empty shapes (deterministic grid)
EMPTY = [(0, 0), (0, 3), (3, 0), (1, 0), (0, 1)]
for shape in EMPTY:
    A = np.zeros(shape)
    for dim in (None, "all", (0,), (1,)):
        slices, out_shape = slices_of(A, dim)
        for name in ("mean", "median", "iqr", "mad", "geomean",
                     "harmmean", "rms", "skewness", "kurtosis"):
            pre = {"mad": ",0", "skewness": ",1",
                   "kurtosis": ",1"}.get(name, "")
            src = f"c={name}({lit(A)}{pre}{dim_arg(dim)});"
            check("empty_shapes", src,
                  {"c": np.full(out_shape, np.nan)})
        for name in ("std", "var"):
            src = f"c={name}({lit(A)},0{dim_arg(dim)});"
            check("empty_shapes", src,
                  {"c": np.full(out_shape, np.nan)})
        src = f"[c,f]=mode({lit(A)}{dim_arg(dim)});"
        check("empty_shapes", src,
              {"c": np.full(out_shape, np.nan),
               "f": np.zeros(out_shape)})
        src = f"c=trimmean({lit(A)},10{dim_arg(dim)});"
        check("empty_shapes", src,
              {"c": np.full(out_shape, np.nan)})
# quantile/prctile empty: operating axis takes length(p)
for src, exp_shape in [
        ("c=quantile(zeros(0,3),0.5);", (1, 3)),
        ("c=quantile(zeros(0,3),[0.25 0.5]);", (2, 3)),
        ("c=quantile(zeros(3,0),[0.25 0.5]);", (2, 0)),
        ("c=quantile(zeros(3,0),0.5,2);", (3, 1)),
        ("c=quantile([],0.5);", (1, 1)),
        ("c=quantile([],[0.25 0.5]);", (2, 1)),
        ("c=prctile(zeros(0,3),[25 50]);", (2, 3)),
        ("c=quantile(zeros(1,0),0.5);", (1, 1)),
        ("c=quantile(zeros(0,1),0.5);", (1, 1)),
]:
    check("empty_shapes", src,
          {"c": np.full(exp_shape, np.nan)})
for src, exp in [
        ("c=cov([]);", np.array([[np.nan]])),
        ("c=cov(zeros(0,3));", np.full((3, 3), np.nan)),
        ("c=cov(zeros(3,0));", np.empty((0, 0))),
        ("c=cov(zeros(0,1));", np.array([[np.nan]])),
        ("c=corrcoef(zeros(0,3));", np.full((3, 3), np.nan)),
        ("c=corrcoef(zeros(3,0));", np.empty((0, 0))),
]:
    check("empty_shapes", src, {"c": exp})

# ---- error contract
for src in [
        "c=mean();", "c=std();", "c=var();", "c=median();",
        "c=mode();", "c=cov();", "c=corrcoef();", "c=rms();",
        "c=skewness();", "c=trimmean([1 2]);",
        "c=quantile([1 2]);", "c=prctile([1 2]);",
        "c=std([1 2],2);", "c=var([1 2],-1);",
        "c=var([1 2 3],[1 -1 1]);", "c=var([1 2 3],[1 1]);",
        "c=std([1 2;3 4],[1 1 1]);",
        "c=skewness([1 2 3],2);", "c=kurtosis([1 2 3],-1);",
        "c=mad([1 2],2);", "c=trimmean([1 2],101);",
        "c=trimmean([1 2],-5);", "c=trimmean([1 2],10,'bogus');",
        "c=quantile([1 2],1.5);", "c=quantile([1 2],-0.1);",
        "c=prctile([1 2],101);", "c=prctile([1 2],-1);",
        "c=quantile([1 2],0.5,'Method','bogus');",
        "c=mean([1 2],0);", "c=median([1 2],0);",
        "c=mode([1 2],0);", "c=mean([1 2],'bogus');",
        "c=cov([1 2;3 4],'bogus');", "c=cov([1 2],[1 2 3]);",
        "c=corrcoef([1 2;3 4],'Rows','bogus');",
        "c=corrcoef([1 2;3 4],'Alpha',2);",
        "c=corrcoef([1 2],[1 2 3]);",
        "c=geomean([1 2],'bogus');", "c=rms([1 2],'bogus');",
        "c=iqr([1 2],'bogus');",
]:
    check_err("errors", src)

# -------------------------------------------------------- report
total = sum(cases.values())
print(f"seed={SEED} cases={total} mismatches={len(mismatches)}")
for cls in sorted(cases):
    bad = sum(1 for c, _ in mismatches if c == cls)
    print(f"  {cls}: {cases[cls] - bad}/{cases[cls]} ok"
          f" ({bad} mismatches)")
seen = set()
for cls, detail in mismatches:
    if cls not in seen:
        seen.add(cls)
        print(f"FIRST {cls}: {detail[:340]}")
# breakdown by function name inside each class
import collections
import re
by_fn = collections.Counter()
for cls, detail in mismatches:
    m = re.search(r"(?:=|\[c[^\]]*\]=)([a-z]+)\(", detail)
    by_fn[(cls, m.group(1) if m else "?")] += 1
for (cls, fn), n in sorted(by_fn.items()):
    print(f"  mismatch {cls}/{fn}: {n}")
sys.exit(1 if mismatches else 0)
