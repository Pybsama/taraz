#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 202 (Lane 2): polynomial family differential fuzz.

Family: polyval, polyder, polyint, conv, deconv, poly, roots,
polyfit (low degree), residue (forward, inverse, tol, e output).

Reference: NumPy for values (np.polyval / np.poly / np.roots /
np.polyfit / np.convolve, coefficient order descending, same as
MATLAB), the documented MathWorks contract around them, and --
for residue, whose Taraz implementation is scipy.signal.residue
-- an independent reconstruction identity (b/a must equal
sum r_i/(s-p_i)^e_i + k(s) at sample points, poles must be the
roots of the trimmed denominator), never scipy itself.

Documented MATLAB behaviour where NumPy differs (judged by
MathWorks, not NumPy):
  - polyder of a constant is 0 (1-by-1); np.polyder([5]) is [].
  - polyder(a,b) is the derivative of the product a*b (one
    output) and [q,d] = polyder(a,b) the derivative of the
    quotient a/b, q = a'b - ab', d = b^2 (leading zeros of q
    trimmed).
  - conv 'valid' length is max(length(u)-length(v)+1, 0),
    except length(v)=0 gives length(w)=length(u); 'same' is
    the central part the same size as u (start floor(n/2) in
    the full convolution).  np.convolve has no shape argument
    and rejects empty inputs.
  - deconv with length(v) > length(u) returns q = 0, r = u.
  - poly([]) is 1; roots of a constant (and, leading zeros
    stripped, of the zero polynomial) is the empty column.
  - residue [r,p,k,e]: r, p, e columns, k a row (empty 0-by-0
    when deg b < deg a); inverse [b,a] = residue(r,p,k[,e]).
  - polyfit p is a row vector; mu = [mean(x); std(x)] column.
  - NaN/Inf propagate arithmetically through polyval, polyder,
    polyint, conv and the long division in deconv.

Excluded as unverified (not counted either way): deconv column
orientation and leading-zero / all-zero divisor (filter-based
MATLAB behaviour undocumented); roots/poly/residue with
NaN/Inf coefficients (finite-check error vs propagation
undocumented); polyval/polyder/polyint with empty p; conv
empty-result orientation beyond the documented lengths;
polyfit degree >= number of points (warning + non-unique fit),
weighted polyfit (Taraz extension), polyfit y matrix (Taraz
extension); single/int classes (none in Taraz); polyvalm
(absent from Taraz, outside this family list).
"""
import math
import random
import sys
from collections import Counter

import numpy as np

import mr

MISM = []
CLASS_N = Counter()
POOL = [-4.0, -2.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5, 2.0, 3.5]


def fmt(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, complex):
        return f"({fmt(v.real)}+{fmt(v.imag)}*1i)"
    if isinstance(v, float):
        if math.isnan(v):
            return "NaN"
        if math.isinf(v):
            return "Inf" if v > 0 else "-Inf"
        return repr(v)
    return repr(v)


def vec_src(vals, col=False):
    body = ";".join(fmt(v) for v in vals) if col else \
        " ".join(fmt(v) for v in vals)
    return "[" + body + "]"


def mat_src(arr):
    rows = [" ".join(fmt(complex(v) if np.iscomplexobj(arr)
                         else float(v)) for v in row)
            for row in np.atleast_2d(arr)]
    return "[" + ";".join(rows) + "]"


def part_eq(a, b, tol):
    if math.isnan(a) or math.isnan(b):
        return math.isnan(a) and math.isnan(b)
    if math.isinf(a) or math.isinf(b):
        return a == b
    return abs(a - b) <= tol


def values_eq(got, exp, tol_scale=1e-9):
    if tuple(got.shape) != tuple(exp.shape):
        return f"shape {got.shape} != {exp.shape}"
    scale = 1.0
    finite = np.abs(exp[np.isfinite(exp)]) if exp.size else []
    if len(finite):
        scale = max(1.0, float(np.max(finite)))
    tol = tol_scale * scale
    for a, b in zip(got.ravel(order="F"), exp.ravel(order="F")):
        a, b = complex(a), complex(b)
        if not (part_eq(a.real, b.real, tol)
                and part_eq(a.imag, b.imag, tol)):
            return (f"values {got.ravel(order='F').tolist()} "
                    f"!= {exp.ravel(order='F').tolist()}")
    return None


def check(cls, src, expected):
    """expected: 'error' or {name: (array, kind)} with kind in
    'float' (must be real), 'complex' (must be complex), 'any'."""
    CLASS_N[cls] += 1
    try:
        env = mr.run_source(src).env
    except mr.EvalError as e:
        if expected != "error":
            MISM.append((cls, src, f"EvalError: {e}"))
        return
    except Exception as e:
        MISM.append((cls, src, f"CRASH {type(e).__name__}: {e}"))
        return
    if expected == "error":
        MISM.append((cls, src, "no error"))
        return
    for name, (exp, kind) in expected.items():
        got = env.get(name)
        if not isinstance(got, np.ndarray):
            MISM.append((cls, src, f"{name} not dense"))
            return
        if kind == "float" and np.iscomplexobj(got):
            MISM.append((cls, src, f"{name} complex, expected real"))
            return
        if kind == "complex" and not np.iscomplexobj(got):
            MISM.append((cls, src, f"{name} real, expected complex"))
            return
        why = values_eq(got, np.asarray(exp))
        if why:
            MISM.append((cls, src, f"{name}: {why}"))
            return


def rand_poly(rng, lo=1, hi=6, kind="real", leading_zeros=False):
    n = rng.randint(lo, hi)
    if kind == "complex":
        vals = [complex(rng.choice(POOL), rng.choice(POOL))
                for _ in range(n)]
    elif kind == "nan_inf":
        pool = POOL + [float("nan"), float("inf"), float("-inf")]
        vals = [rng.choice(pool) for _ in range(n)]
    else:
        vals = [rng.choice(POOL) for _ in range(n)]
    if leading_zeros and rng.random() < 0.4:
        vals = [0.0] * rng.randint(1, 2) + vals
    return vals


def deriv(p):
    """MATLAB polyder of one polynomial (constant -> [0])."""
    p = np.asarray(p, dtype=complex) if any(
        isinstance(v, complex) for v in p) else np.asarray(p, float)
    if len(p) == 1:
        return np.zeros(1, dtype=p.dtype)
    n = len(p) - 1
    return p[:-1] * np.arange(n, 0, -1)


def integ(p, k=0.0):
    p = np.asarray(p, dtype=complex) if any(
        isinstance(v, complex) for v in p) else np.asarray(p, float)
    n = len(p)
    return np.concatenate([p / np.arange(n, 0, -1),
                           np.asarray([k], dtype=p.dtype)
                           if not isinstance(k, complex)
                           else np.asarray([k], dtype=complex)])


def kind_of(vals):
    return "complex" if any(isinstance(v, complex) and v.imag
                            for v in np.ravel(vals)) else "any"


# ------------------------------------------------------------ polyval
def gen_polyval(rng):
    cls = "polyval"
    kind = rng.choice(["real", "real", "complex", "nan_inf"])
    p = rand_poly(rng, kind=kind, leading_zeros=True)
    shape = rng.choice([(1, 1), (1, 3), (3, 1), (2, 2), (2, 3)])
    xkind = rng.choice(["real", "real", "complex"])
    if xkind == "complex":
        x = np.array([complex(rng.choice(POOL), rng.choice(POOL))
                      for _ in range(int(np.prod(shape)))],
                     dtype=complex).reshape(shape, order="F")
    else:
        x = np.array([rng.choice(POOL)
                      for _ in range(int(np.prod(shape)))],
                     dtype=float).reshape(shape, order="F")
    pcol = rng.random() < 0.25
    src = f"x = polyval({vec_src(p, pcol)}, {mat_src(x)});"
    exp = np.polyval(np.asarray(p), x)
    check(cls, src, {"x": (exp, kind_of(exp.ravel()))})


def gen_polyval_mu(rng):
    cls = "polyval_mu_delta"
    npts = rng.randint(5, 9)
    xs = sorted(rng.sample([i * 0.5 for i in range(-6, 13)], npts))
    deg = rng.randint(0, 3)
    coef = [rng.choice(POOL) for _ in range(deg + 1)]
    ys = [float(np.polyval(coef, v)) + rng.choice([0.0, 0.1, -0.2])
          for v in xs]
    xq = rng.choice(POOL)
    src = (f"[p, S, mu] = polyfit({vec_src(xs)}, {vec_src(ys)}, "
           f"{deg}); [y, d] = polyval(p, {fmt(xq)}, S, mu); "
           f"x = y; z = d; w = mu;")
    mu = np.array([[np.mean(xs)], [np.std(xs, ddof=1)]])
    p_ref = np.polyfit((np.array(xs) - mu[0, 0]) / mu[1, 0], ys, deg)
    y_ref = np.polyval(p_ref, (xq - mu[0, 0]) / mu[1, 0])
    # delta via the documented formula on the scaled Vandermonde
    vand = np.vander((np.array(xs) - mu[0, 0]) / mu[1, 0], deg + 1)
    resid = np.array(ys) - vand @ p_ref
    df = npts - deg - 1
    e = np.linalg.solve(np.linalg.qr(vand)[1].T,
                        np.vander([(xq - mu[0, 0]) / mu[1, 0]],
                                  deg + 1).T).T
    delta = np.linalg.norm(resid) / math.sqrt(df) * \
        math.sqrt(1 + float(np.sum(e ** 2)))
    check(cls, src, {"x": (np.array([[y_ref]]), "float"),
                     "z": (np.array([[delta]]), "float"),
                     "w": (mu, "float")})


# ------------------------------------------------------- polyder/int
def gen_polyder(rng):
    kind = rng.choice(["real", "real", "complex", "nan_inf"])
    p = rand_poly(rng, lo=2, kind=kind, leading_zeros=True)
    col = rng.random() < 0.25
    src = f"x = polyder({vec_src(p, col)});"
    exp = deriv(p).reshape(1, -1)
    check("polyder", src, {"x": (exp, kind_of(exp.ravel()))})


def gen_polyder_const(rng):
    c = rng.choice(POOL + [complex(1, 2)])
    src = f"x = polyder({vec_src([c])});"
    exp = np.zeros((1, 1), dtype=complex if isinstance(c, complex)
                   else float)
    check("polyder_const", src,
          {"x": (exp, "complex" if isinstance(c, complex)
                 else "float")})


def gen_polyder_two(rng):
    a = rand_poly(rng, lo=1, hi=5,
                  kind=rng.choice(["real", "real", "complex"]))
    b = rand_poly(rng, lo=1, hi=5,
                  kind=rng.choice(["real", "real", "complex"]))
    if rng.random() < 0.5:
        src = f"x = polyder({vec_src(a)}, {vec_src(b)});"
        exp = deriv(np.convolve(a, b).tolist()).reshape(1, -1)
        check("polyder_product", src,
              {"x": (exp, kind_of(exp.ravel()))})
    else:
        src = (f"[q, d] = polyder({vec_src(a)}, {vec_src(b)}); "
               f"x = q; y = d;")
        t1 = np.convolve(deriv(a), b)
        t2 = np.convolve(a, deriv(b))
        n = max(len(t1), len(t2))
        q = np.pad(t1, (n - len(t1), 0)) - np.pad(t2, (n - len(t2), 0))
        scale = max(1.0, float(np.max(np.abs(q))) if q.size else 1.0)
        while len(q) > 1 and abs(q[0]) <= 1e-9 * scale:
            q = q[1:]
        d = np.convolve(b, b)
        check("polyder_quotient", src,
              {"x": (q.reshape(1, -1), kind_of(q)),
               "y": (d.reshape(1, -1), kind_of(d))})


def gen_polyint(rng):
    kind = rng.choice(["real", "real", "complex", "nan_inf"])
    p = rand_poly(rng, kind=kind, leading_zeros=True)
    col = rng.random() < 0.25
    if rng.random() < 0.5:
        k = rng.choice(POOL + [2.0, 5.0, complex(1, -2)])
        src = f"x = polyint({vec_src(p, col)}, {fmt(k)});"
        exp = integ(p, k).reshape(1, -1)
    else:
        src = f"x = polyint({vec_src(p, col)});"
        exp = integ(p).reshape(1, -1)
    check("polyint", src, {"x": (exp, kind_of(exp.ravel()))})


# --------------------------------------------------------------- conv
def conv_ref(u, v, shape):
    full = np.convolve(u, v)
    if shape == "full":
        return full
    if shape == "same":
        start = len(v) // 2
        return full[start:start + len(u)]
    # valid: documented length max(m-n+1, 0)
    if len(u) < len(v):
        return np.empty(0, dtype=full.dtype)
    return full[len(v) - 1:len(v) - 1 + len(u) - len(v) + 1]


def gen_conv(rng):
    kind = rng.choice(["real", "real", "complex", "nan_inf"])
    u = rand_poly(rng, lo=1, hi=7, kind=kind)
    v = rand_poly(rng, lo=1, hi=7, kind=kind)
    shape = rng.choice(["full", "full", "same", "valid"])
    ucol, vcol = rng.random() < 0.3, rng.random() < 0.3
    parts = [vec_src(u, ucol), vec_src(v, vcol)]
    if shape != "full" or rng.random() < 0.3:
        parts.append(f"'{shape}'")
    src = f"x = conv({', '.join(parts)});"
    out = conv_ref(np.asarray(u), np.asarray(v), shape)
    both_col = (ucol or len(u) == 1) and (vcol or len(v) == 1) \
        and not (len(u) == 1 and len(v) == 1)
    if len(out) == 0:
        # empty valid result follows the both-column rule;
        # a column u longer than one is left unverified
        if ucol and len(u) > 1:
            return
        exp = out.reshape(0, 1) if both_col else out.reshape(1, 0)
    else:
        exp = out.reshape(-1, 1) if both_col else out.reshape(1, -1)
    cls = "conv_valid_longer" if shape == "valid" \
        and len(v) > len(u) else "conv"
    check(cls, src, {"x": (exp, kind_of(exp.ravel()))})


def gen_conv_empty(rng):
    u = rand_poly(rng, lo=1, hi=5)
    which = rng.choice(["same", "valid", "full_v", "full_u"])
    if which in ("same", "valid"):
        src = f"x = conv({vec_src(u)}, [], '{which}');"
        exp = np.zeros((1, len(u)))
        check("conv_empty", src, {"x": (exp, "float")})
    elif which == "full_v":
        src = f"x = conv({vec_src(u)}, []);"
        check("conv_empty", src,
              {"x": (np.empty((0, 0)), "any")})
    else:
        src = f"x = conv([], {vec_src(u)});"
        check("conv_empty", src,
              {"x": (np.empty((0, 0)), "any")})


# ------------------------------------------------------------- deconv
def deconv_ref(b, a):
    b = np.asarray(b, dtype=complex) if any(
        isinstance(v, complex) for v in b + a) else \
        np.asarray(b, float)
    a = np.asarray(a, dtype=b.dtype)
    if len(a) > len(b):
        return np.zeros(1, dtype=b.dtype), b.copy()
    q = np.zeros(len(b) - len(a) + 1, dtype=b.dtype)
    rem = b.copy()
    for i in range(len(q)):
        coef = rem[i] / a[0]
        q[i] = coef
        rem[i:i + len(a)] -= coef * a
    return q, rem


def gen_deconv(rng):
    kind = rng.choice(["real", "real", "complex"])
    b = rand_poly(rng, lo=1, hi=7, kind=kind, leading_zeros=True)
    a = rand_poly(rng, lo=1, hi=7, kind=kind)
    while a[0] == 0:
        a[0] = rng.choice([1.0, -2.0, 0.5])
    src = (f"[q, r] = deconv({vec_src(b)}, {vec_src(a)}); "
           f"x = q; y = r;")
    q, r = deconv_ref(b, a)
    check("deconv", src,
          {"x": (q.reshape(1, -1), kind_of(q)),
           "y": (r.reshape(1, -1), kind_of(r))})


def gen_deconv_nan_inf(rng):
    b = rand_poly(rng, lo=2, hi=5, kind="nan_inf")
    a = rand_poly(rng, lo=1, hi=3)
    while a[0] == 0 or not math.isfinite(a[0]):
        a[0] = 1.0
    if all(math.isfinite(v) for v in b):
        b[-1] = rng.choice([float("nan"), float("inf")])
    src = (f"[q, r] = deconv({vec_src(b)}, {vec_src(a)}); "
           f"x = q; y = r;")
    q, r = deconv_ref(b, a)
    check("deconv_nan_inf", src,
          {"x": (q.reshape(1, -1), "any"),
           "y": (r.reshape(1, -1), "any")})


# --------------------------------------------------------- poly/roots
def gen_poly(rng):
    which = rng.choice(["roots_real", "roots_conj", "roots_cplx",
                        "matrix", "empty"])
    if which == "empty":
        check("poly", "x = poly([]);",
              {"x": (np.array([[1.0]]), "float")})
        return
    if which == "matrix":
        n = rng.randint(1, 4)
        a = np.array([[rng.choice(POOL) for _ in range(n)]
                      for _ in range(n)], float)
        src = f"x = poly({mat_src(a)});"
        exp = np.poly(a).reshape(1, -1)
        check("poly", src, {"x": (exp, "float")})
        return
    if which == "roots_real":
        r = [rng.choice(POOL) for _ in range(rng.randint(1, 5))]
        kind = "float"
    elif which == "roots_conj":
        r = []
        for _ in range(rng.randint(1, 2)):
            re, im = rng.choice(POOL), rng.choice([0.5, 1.0, 2.0])
            r += [complex(re, im), complex(re, -im)]
        if rng.random() < 0.5:
            r.append(rng.choice(POOL))
        rng.shuffle(r)
        kind = "float"
    else:
        r = [complex(rng.choice(POOL), rng.choice([0.5, -1.0, 2.0]))
             for _ in range(rng.randint(1, 3))]
        kind = "complex"
    col = rng.random() < 0.3
    src = f"x = poly({vec_src(r, col)});"
    exp = np.poly(np.asarray(r)).reshape(1, -1)
    if kind == "float":
        exp = exp.real
    check("poly", src, {"x": (exp, kind)})


def sort_roots(r):
    return np.array(sorted((complex(v) for v in r),
                           key=lambda z: (round(z.real, 6),
                                          round(z.imag, 6))))


def gen_roots(rng):
    which = rng.choice(["real", "conj", "cplx", "const", "zero"])
    if which == "const":
        c = rng.choice([v for v in POOL if v != 0])
        check("roots", f"x = roots({vec_src([c])});",
              {"x": (np.empty((0, 1)), "any")})
        return
    if which == "zero":
        p = [0.0] * rng.randint(1, 4)
        check("roots_zero", f"x = roots({vec_src(p)});",
              {"x": (np.empty((0, 1)), "any")})
        return
    if which == "real":
        r = rng.sample([-3.0, -2.0, -1.0, -0.5, 0.0, 0.5, 1.0, 2.0,
                        3.0], rng.randint(1, 5))
    elif which == "conj":
        r = []
        for _ in range(rng.randint(1, 2)):
            re = rng.choice([-1.0, 0.0, 0.5, 1.0])
            im = rng.choice([0.5, 1.0, 2.0])
            r += [complex(re, im), complex(re, -im)]
        if rng.random() < 0.5:
            r.append(rng.choice(POOL))
    else:
        r = [complex(rng.choice(POOL), rng.choice([0.5, -1.0]))
             for _ in range(rng.randint(1, 3))]
    p = np.poly(np.asarray(r)) * rng.choice([1.0, 2.0, -3.0])
    p = [complex(v) if abs(v.imag) > 1e-12 else float(v.real)
         for v in p]
    if rng.random() < 0.3:
        p = [0.0] * rng.randint(1, 2) + p
    col = rng.random() < 0.25
    src = f"x = roots({vec_src(p, col)});"
    # order is not part of the contract: compare sorted sets by
    # checking through a sorted copy in the harness
    CLASS_N["roots"] += 1
    try:
        got = mr.run_source(src).env["x"]
    except mr.EvalError as e:
        MISM.append(("roots", src, f"EvalError: {e}"))
        return
    except Exception as e:
        MISM.append(("roots", src, f"CRASH {type(e).__name__}: {e}"))
        return
    if got.shape != (len(r), 1):
        MISM.append(("roots", src, f"shape {got.shape}"))
        return
    why = values_eq(sort_roots(got.ravel()).reshape(-1, 1),
                    sort_roots(r).reshape(-1, 1), tol_scale=1e-6)
    if why:
        MISM.append(("roots", src, why))


# ------------------------------------------------------------ polyfit
def gen_polyfit(rng):
    deg = rng.randint(0, 3)
    npts = deg + rng.randint(3, 7)
    xs = [rng.uniform(-2, 2) for _ in range(npts)]
    coef = [rng.choice(POOL) for _ in range(deg + 1)]
    ys = [float(np.polyval(coef, v)) + rng.uniform(-0.05, 0.05)
          for v in xs]
    if rng.random() < 0.1:
        ys[rng.randrange(npts)] = float("nan")
    xcol, ycol = rng.random() < 0.3, rng.random() < 0.3
    src = (f"x = polyfit({vec_src(xs, xcol)}, "
           f"{vec_src(ys, ycol)}, {deg});")
    with np.errstate(all="ignore"):
        exp = np.polyfit(xs, ys, deg).reshape(1, -1)
    check("polyfit", src, {"x": (exp, "any")})


# ------------------------------------------------------------ residue
def trim_poly(p):
    p = list(p)
    while len(p) > 1 and p[0] == 0:
        p = p[1:]
    return p


def gen_residue(rng):
    # build b/a from known poles (distinct or one repeated pair)
    poles = rng.sample([-3.0, -2.0, -1.0, -0.5, 0.5, 1.0, 2.0],
                       rng.randint(1, 3))
    if rng.random() < 0.3:
        poles = poles + [poles[0]]
    a = np.poly(poles)
    deg_b = rng.randint(0, len(a))  # proper or improper by one
    b = np.array([rng.choice(POOL) for _ in range(deg_b + 1)])
    if b[0] == 0:
        b[0] = 1.0
    b_list, a_list = b.tolist(), a.tolist()
    if rng.random() < 0.25:
        b_list = [0.0] + b_list
    if rng.random() < 0.25:
        a_list = [0.0] + a_list
    tol_arg = ", 0.001" if rng.random() < 0.2 else ""
    src = (f"[r, p, k] = residue({vec_src(b_list)}, "
           f"{vec_src(a_list)}{tol_arg}); x = r; y = p; z = k;")
    CLASS_N["residue"] += 1
    try:
        env = mr.run_source(src).env
    except mr.EvalError as e:
        MISM.append(("residue", src, f"EvalError: {e}"))
        return
    except Exception as e:
        MISM.append(("residue", src,
                     f"CRASH {type(e).__name__}: {e}"))
        return
    r, p, k = env["x"], env["y"], env["z"]
    deg_a = len(trim_poly(a_list)) - 1
    if r.shape != (deg_a, 1) or p.shape != (deg_a, 1):
        MISM.append(("residue", src,
                     f"r/p shape {r.shape} {p.shape}, deg_a {deg_a}"))
        return
    # pole multiset must be the denominator roots
    why = values_eq(sort_roots(p.ravel()).reshape(-1, 1),
                    sort_roots(poles).reshape(-1, 1), tol_scale=1e-6)
    if why:
        MISM.append(("residue", src, f"poles: {why}"))
        return
    # k: empty when proper, else row of deg_b-deg_a+1
    deg_b_t = len(trim_poly(b_list)) - 1
    if deg_b_t < deg_a:
        if k.shape != (0, 0):
            MISM.append(("residue", src, f"k shape {k.shape}"))
            return
    elif k.shape != (1, deg_b_t - deg_a + 1):
        MISM.append(("residue", src, f"k shape {k.shape}"))
        return
    # reconstruction identity, multiplicities inferred from
    # repeated poles in returned order (MATLAB/scipy order:
    # increasing power within a repeated group)
    e = []
    seen = {}
    for pole in p.ravel():
        key = round(complex(pole).real, 6)
        seen[key] = seen.get(key, 0) + 1
        e.append(seen[key])
    for s in (0.37 + 0.11j, -1.73 + 0.41j, 2.9 - 0.23j):
        lhs = np.polyval(trim_poly(b_list), s) / \
            np.polyval(trim_poly(a_list), s)
        rhs = sum(complex(ri) / (s - complex(pi)) ** ei
                  for ri, pi, ei in zip(r.ravel(), p.ravel(), e))
        if k.size:
            rhs += np.polyval(k.ravel(), s)
        if abs(lhs - rhs) > 1e-6 * max(1.0, abs(lhs)):
            MISM.append(("residue", src,
                         f"identity at {s}: {lhs} != {rhs}"))
            return


def gen_residue_e(rng):
    b = [1.0, 1.0, 1.0]
    a = [1.0, -5.0, 8.0, -4.0]  # poles 2 (double), 1
    if rng.random() < 0.5:
        b, a = [1.0], [1.0, 2.0, 1.0]  # pole -1 double
        exp_r = np.array([[0.0], [1.0]])
        exp_p = np.array([[-1.0], [-1.0]])
        exp_e = np.array([[1.0], [2.0]])
    else:
        exp_r = np.array([[-2.0], [7.0], [3.0]])
        exp_p = np.array([[2.0], [2.0], [1.0]])
        exp_e = np.array([[1.0], [2.0], [1.0]])
    if rng.random() < 0.3:
        # inverse form with explicit multiplicity vector e
        src = (f"[bb, aa] = residue({vec_src(exp_r.ravel().tolist(), True)}, "
               f"{vec_src(exp_p.ravel().tolist(), True)}, [], "
               f"{vec_src(exp_e.ravel().tolist(), True)}); "
               f"x = bb; y = aa;")
        check("residue_e", src,
              {"x": (np.array([b], float), "float"),
               "y": (np.array([a], float), "float")})
        return
    src = (f"[r, p, k, e] = residue({vec_src(b)}, {vec_src(a)}); "
           f"x = r; y = p; z = k; w = e;")
    check("residue_e", src,
          {"x": (exp_r, "float"), "y": (exp_p, "float"),
           "z": (np.empty((0, 0)), "any"), "w": (exp_e, "float")})


def gen_residue_inverse(rng):
    poles = rng.sample([-3.0, -2.0, -1.0, 0.5, 1.0, 2.0],
                       rng.randint(1, 3))
    r = [rng.choice([v for v in POOL if v != 0]) for _ in poles]
    k = [rng.choice(POOL)] if rng.random() < 0.5 else []
    src = (f"[b, a] = residue({vec_src(r, True)}, "
           f"{vec_src(poles, True)}, {vec_src(k)}); x = b; y = a;")
    CLASS_N["residue_inverse"] += 1
    try:
        env = mr.run_source(src).env
    except mr.EvalError as e:
        MISM.append(("residue_inverse", src, f"EvalError: {e}"))
        return
    except Exception as e:
        MISM.append(("residue_inverse", src,
                     f"CRASH {type(e).__name__}: {e}"))
        return
    b, a = env["x"], env["y"]
    if a.shape != (1, len(poles) + 1) or b.ndim != 2 \
            or b.shape[0] != 1:
        MISM.append(("residue_inverse", src,
                     f"shapes {b.shape} {a.shape}"))
        return
    for s in (0.37 + 0.11j, -1.73 + 0.41j):
        lhs = sum(ri / (s - pi) for ri, pi in zip(r, poles)) + \
            (np.polyval(k, s) if k else 0.0)
        rhs = np.polyval(b.ravel(), s) / np.polyval(a.ravel(), s)
        if abs(lhs - rhs) > 1e-6 * max(1.0, abs(lhs)):
            MISM.append(("residue_inverse", src,
                         f"identity at {s}: {lhs} != {rhs}"))
            return


def gen_residue_inverse_empty(rng):
    k = [rng.choice([1.0, 3.0, -2.0])]
    if rng.random() < 0.4:
        k = k + [rng.choice(POOL)]
    src = f"[b, a] = residue([], [], {vec_src(k)}); x = b; y = a;"
    check("residue_inverse_empty", src,
          {"x": (np.array([k], float), "float"),
           "y": (np.array([[1.0]]), "float")})


ERROR_CASES = [
    "x = polyval([1 2]);", "x = polyval([1 2;3 4], 2);",
    "x = polyval('ab', 2);", "x = polyder([1 2;3 4]);",
    "x = polyder();", "[q, d] = polyder([1 2]); x = q;",
    "x = polyint([1 2], [1 2]);", "x = polyint([1 2], 3, 4);",
    "x = conv([1 2;3 4], [1 1]);", "x = conv([1 2]);",
    "x = conv([1 2], [1 1], 'bogus');", "x = conv('ab', [1 1]);",
    "x = deconv([1 2;3 4], [1 1]);", "x = deconv([1 2]);",
    "x = roots([1 2;3 4]);", "x = roots('ab');",
    "x = poly(zeros(2, 3));", "x = polyfit([1 2 3], [2 4], 1);",
    "x = polyfit([1 2;3 4], [1 2 3 4], 1);",
    "x = polyfit([1 2 3], [2 4 6], -1);",
    "x = polyfit([1 2 3], [2 4 6], 1.5);",
    "x = polyfit([1 2 3], [2 4 6], Inf);",
    "x = polyfit([1 2 3], [2 4 6], NaN);",
    "x = polyfit([1 2 3], [2 4 6], 1+1i);",
    "[r, p, k] = residue([1], [1 1], -1); x = r;",
    "[r, p, k] = residue([1], [1 1], 0); x = r;",
    "[b, a] = residue([1 2], [-1], []); x = b;",
    "[y, d] = polyval([1 2], 2); x = y;",
]


def run(seed, n):
    global MISM, CLASS_N
    MISM, CLASS_N = [], Counter()
    rng = random.Random(seed)
    gens = ([lambda: gen_polyval(rng)] * 3
            + [lambda: gen_polyval_mu(rng)]
            + [lambda: gen_polyder(rng)] * 2
            + [lambda: gen_polyder_const(rng)]
            + [lambda: gen_polyder_two(rng)] * 2
            + [lambda: gen_polyint(rng)] * 2
            + [lambda: gen_conv(rng)] * 3
            + [lambda: gen_conv_empty(rng)]
            + [lambda: gen_deconv(rng)] * 2
            + [lambda: gen_deconv_nan_inf(rng)]
            + [lambda: gen_poly(rng)] * 2
            + [lambda: gen_roots(rng)] * 2
            + [lambda: gen_polyfit(rng)] * 2
            + [lambda: gen_residue(rng)] * 2
            + [lambda: gen_residue_e(rng)]
            + [lambda: gen_residue_inverse(rng)]
            + [lambda: gen_residue_inverse_empty(rng)]
            + [lambda: check("error_contract",
                             rng.choice(ERROR_CASES), "error")] * 2)
    for _ in range(n):
        rng.choice(gens)()
    by = Counter(c for c, _, _ in MISM)
    print(f"seed {seed}: cases {sum(CLASS_N.values())} "
          f"mismatches {len(MISM)}")
    for cls in sorted(CLASS_N):
        print(f"  {cls}: {by.get(cls, 0)}/{CLASS_N[cls]}")
    seen = Counter()
    for cls, src, why in MISM:
        if seen[cls] < 3:
            print(f"  [{cls}] {src}  -- {why}")
            seen[cls] += 1
    return len(MISM)


if __name__ == "__main__":
    seeds = [int(s) for s in sys.argv[1:]] or [202202, 2718, 42]
    total = sum(run(s, 1700) for s in seeds)
    print(f"TOTAL mismatches {total}")
