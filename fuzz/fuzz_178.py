#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Lane-2 seeded differential fuzz, step 178: gradient / del2 /
trapz / cumtrapz (numerical differentiation & trapezoidal
integration family).

Oracle: MathWorks contract (gradient/del2/trapz pages read
2026-12-24) implemented independently here, cross-checked against
NumPy (np.trapz) where the semantics coincide:
  - gradient: central difference (F(i+1)-F(i-1))/(x(i+1)-x(i-1))
    interior -- NOT NumPy's weighted nonuniform formula -- and
    single-sided differences at the edges.  [FX,FY] for a matrix
    (FX across columns, FY down rows), [FX,FY,FZ,...] for N-D.
    Spacing: one scalar h for all dims, or hx,hy,... each scalar
    or a coordinate vector matching that dimension.
  - del2: (sum of second derivatives over dims) / (2*ndims),
    with a vector counting as 2-D (divisor 4, anchored by the
    MathWorks example p=[1 3 6 10 16 18 29],
    4*del2(p)=[1 1 1 2 -4 9 22]).  Interior second derivative on
    a nonuniform grid is the 3-point formula
    2*(hL*F(i+1)-(hL+hR)*F(i)+hR*F(i-1))/(hL*hR*(hL+hR));
    edges by linear extrapolation of the interior second
    differences (MathWorks Algorithms section).  del2 was absent
    from Taraz entirely before this step.
  - trapz/cumtrapz: trapezoidal rule; X a coordinate vector or a
    scalar spacing (trapz(h,Y) == h*trapz(Y)); dim optional,
    default first nonsingleton; trapz reduces dim to size 1
    (other dims unchanged, so N-D keeps its shape), cumtrapz
    preserves size; dim > ndims(Y) returns zeros of Y's size
    (MathWorks trapz page); trapz([]) == 0, cumtrapz([]) == [].

Deliberate Taraz decisions where MathWorks is silent (encoded
here, documented in ext_fuzz178.py): del2 needs >= 3 points along
every summed dimension (Octave's rule; a singleton dimension of
an N-D array contributes 0 and does not error); del2 edge
extrapolation is linear in the coordinate, and a 3-point axis
takes the single interior value at both edges; del2 spacing
must be real, finite, nonzero, coordinates distinct; gradient
of an empty array is empty of the same size (one output per
dimension when several are requested).

    python3 fuzz_178.py [seed]

Exit 0 = 0 mismatches; prints case/mismatch counts by class.
"""
import sys
import warnings

import numpy as np

import mr

warnings.filterwarnings("ignore")

SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 178178
rng = np.random.default_rng(SEED)

cases = {}
mismatches = []


def case(cls, ok, detail=""):
    cases[cls] = cases.get(cls, 0) + 1
    if not ok:
        mismatches.append((cls, detail))


def run(src):
    return mr.run_source(src).env


def lit(A):
    A = np.asarray(A)
    if A.ndim == 1:
        A = A.reshape(1, -1)
    if A.ndim > 2:
        flat = A.ravel(order="F")
        return (f"reshape({lit(flat)},{','.join(map(str, A.shape))})")
    rows = []
    for row in A:
        cells = []
        for v in row:
            if np.iscomplexobj(A):
                cells.append(f"({float(v.real)!r}+{float(v.imag)!r}i)")
            elif isinstance(v, (bool, np.bool_)):
                cells.append("true" if v else "false")
            elif np.isnan(v):
                cells.append("NaN")
            elif np.isinf(v):
                cells.append("Inf" if v > 0 else "-Inf")
            else:
                cells.append(repr(float(v)))
        rows.append(" ".join(cells))
    if not rows or rows == [""]:
        return "[]"
    return "[" + ";".join(rows) + "]"


def norm_shape(shape):
    # MATLAB has no trailing singleton dimensions: 5x1x1 is 5x1
    shape = list(shape)
    while len(shape) > 2 and shape[-1] == 1:
        shape.pop()
    return tuple(shape)


def close(got, ref):
    got = np.asarray(got)
    ref = np.asarray(ref)
    if norm_shape(got.shape) != norm_shape(ref.shape):
        return False
    got = got.reshape(norm_shape(got.shape))
    ref = ref.reshape(norm_shape(ref.shape))
    if got.size == 0:
        return True
    return bool(np.allclose(got.astype(complex), ref.astype(complex),
                            rtol=1e-9, atol=1e-9, equal_nan=True))


def check(cls, src, refs):
    """refs: {varname: reference array}."""
    try:
        env = run(src)
    except Exception as e:
        case(cls, False, f"{src} -> {type(e).__name__}: {e}")
        return
    for name, ref in refs.items():
        got = env.get(name)
        ok = got is not None and close(got, ref)
        case(cls, ok,
             f"{src} :: {name} got "
             f"{np.asarray(got) if got is not None else None!r} "
             f"ref {np.asarray(ref)!r}")


def check_err(cls, src):
    try:
        env = run(src)
        case(cls, False, f"{src} -> no error, y={env.get('y')!r}")
    except mr.EvalError:
        case(cls, True)
    except Exception as e:
        case(cls, False, f"{src} -> leaked {type(e).__name__}: {e}")


def rand_arr(shape, complex_=False, special=False):
    A = rng.normal(size=shape) * rng.choice([0.01, 1.0, 100.0])
    if complex_:
        A = A + 1j * rng.normal(size=shape)
    if special and A.size:
        flat = A.ravel()
        for _ in range(max(1, A.size // 4)):
            flat[rng.integers(0, A.size)] = rng.choice(
                [np.nan, np.inf, -np.inf, 0.0])
        A = flat.reshape(shape)
    return A


def coords(n, nonuniform=True):
    if nonuniform and n > 2:
        x = np.cumsum(rng.uniform(0.05, 3.0, size=n))
        x = x - x[0] + rng.normal()
    else:
        x = np.arange(n, dtype=float) * rng.uniform(0.1, 3.0)
    if rng.random() < 0.15:
        x = x[::-1].copy()          # decreasing coordinates
    return x


# ---------------- independent references ----------------
def ref_grad_axis(F, x, axis):
    F = np.asarray(F, dtype=complex if np.iscomplexobj(F) else float)
    n = F.shape[axis]
    G = np.zeros_like(F)
    if n == 1:
        return G
    sl = lambda a, b: tuple(
        slice(a, b) if i == axis else slice(None)
        for i in range(F.ndim))
    d = np.diff(x)
    sh = [1] * F.ndim
    sh[axis] = n - 1
    edge = np.diff(F, axis=axis) / d.reshape(sh)
    G[sl(0, 1)] = edge[sl(0, 1)]
    G[sl(n - 1, n)] = edge[sl(n - 2, n - 1)]
    if n > 2:
        sh2 = [1] * F.ndim
        sh2[axis] = n - 2
        G[sl(1, n - 1)] = ((F[sl(2, n)] - F[sl(0, n - 2)])
                           / (x[2:] - x[:-2]).reshape(sh2))
    return G


def ref_second_axis(F, x, axis):
    """Second derivative along axis, del2 edge rule."""
    F = np.asarray(F, dtype=complex if np.iscomplexobj(F) else float)
    n = F.shape[axis]
    G = np.zeros_like(F)
    sl = lambda a, b: tuple(
        slice(a, b) if i == axis else slice(None)
        for i in range(F.ndim))
    hL = (x[1:-1] - x[:-2])
    hR = (x[2:] - x[1:-1])
    sh = [1] * F.ndim
    sh[axis] = n - 2
    G[sl(1, n - 1)] = (2.0 * (hL.reshape(sh) * F[sl(2, n)]
                              - (hL + hR).reshape(sh)
                              * F[sl(1, n - 1)]
                              + hR.reshape(sh) * F[sl(0, n - 2)])
                       / (hL * hR * (hL + hR)).reshape(sh))
    if n == 3:
        G[sl(0, 1)] = G[sl(1, 2)]
        G[sl(2, 3)] = G[sl(1, 2)]
    else:
        G[sl(0, 1)] = (G[sl(1, 2)] + (G[sl(1, 2)] - G[sl(2, 3)])
                       * ((x[0] - x[1]) / (x[1] - x[2])))
        G[sl(n - 1, n)] = (G[sl(n - 2, n - 1)]
                           + (G[sl(n - 2, n - 1)]
                              - G[sl(n - 3, n - 2)])
                           * ((x[-1] - x[-2]) / (x[-2] - x[-3])))
    return G


def ref_del2(U, spacings):
    """spacings: list per array dim of coordinate vectors."""
    nd = max(2, U.ndim)
    total = np.zeros_like(
        np.asarray(U, dtype=complex if np.iscomplexobj(U) else float))
    for axis in range(U.ndim):
        if U.shape[axis] == 1:
            continue
        total = total + ref_second_axis(U, spacings[axis], axis)
    return total / (2.0 * nd)


def ref_trapz(Y, x, dim, cumulative):
    Y = np.asarray(Y, dtype=complex if np.iscomplexobj(Y) else float)
    if cumulative:
        seg = np.diff(x).reshape(
            [len(x) - 1 if i == dim else 1 for i in range(Y.ndim)]) \
            * (np.take(Y, range(Y.shape[dim] - 1), axis=dim)
               + np.take(Y, range(1, Y.shape[dim]), axis=dim)) / 2
        out = np.zeros_like(Y)
        dst = [slice(None)] * Y.ndim
        dst[dim] = slice(1, None)
        out[tuple(dst)] = np.cumsum(seg, axis=dim)
        return out
    out = np.trapz(Y, x, axis=dim)
    shape = list(Y.shape)
    shape[dim] = 1
    return np.asarray(out).reshape(shape)


def first_nonsingleton(shape):
    for i, s in enumerate(shape):
        if s != 1:
            return i
    return 0


# ---------------- gradient: vectors ----------------
for _ in range(220):
    n = int(rng.integers(2, 14))
    F = rand_arr((n,), complex_=rng.random() < 0.25,
                 special=rng.random() < 0.2)
    col = rng.random() < 0.4
    Fm = F.reshape(-1, 1) if col else F.reshape(1, -1)
    kind = rng.random()
    if kind < 0.35:
        h = float(rng.choice([-2.0, -0.5, 0.25, 1.0, 3.0]))
        x = np.arange(n) * h
        src = f"y=gradient({lit(Fm)},{h!r});"
    elif kind < 0.8:
        x = coords(n)
        src = f"y=gradient({lit(Fm)},{lit(x)});"
    else:
        x = np.arange(n, dtype=float)
        src = f"y=gradient({lit(Fm)});"
    check("grad_vec", src,
          {"y": ref_grad_axis(Fm, x, 0 if col else 1)})

# gradient: matrices, 1 and 2 outputs, spacing forms
for _ in range(220):
    r, c = int(rng.integers(2, 8)), int(rng.integers(2, 8))
    F = rand_arr((r, c), complex_=rng.random() < 0.2,
                 special=rng.random() < 0.15)
    kind = rng.random()
    if kind < 0.3:
        h = float(rng.choice([-1.5, 0.5, 2.0]))
        xs, ys = np.arange(c) * h, np.arange(r) * h
        args = f",{h!r}"
    elif kind < 0.55:
        hx = float(rng.choice([0.25, 1.0, 4.0]))
        hy = float(rng.choice([-2.0, 0.5, 1.0]))
        xs, ys = np.arange(c) * hx, np.arange(r) * hy
        args = f",{hx!r},{hy!r}"
    elif kind < 0.85:
        xs, ys = coords(c), coords(r)
        args = f",{lit(xs)},{lit(ys)}"
    else:
        xs = coords(c)
        hy = float(rng.choice([0.5, 2.0]))
        ys = np.arange(r) * hy
        args = f",{lit(xs)},{hy!r}"
    fx = ref_grad_axis(F, xs, 1)
    fy = ref_grad_axis(F, ys, 0)
    if rng.random() < 0.5:
        check("grad_mat2", f"[y,z]=gradient({lit(F)}{args});",
              {"y": fx, "z": fy})
    else:
        check("grad_mat1", f"y=gradient({lit(F)}{args});",
              {"y": fx})

# gradient: N-D (MathWorks: one output per dimension)
for _ in range(60):
    shape = tuple(int(rng.integers(2, 6)) for _ in range(3))
    F = rand_arr(shape)
    # spacing order hx, hy, hz -> dims 2, 1, 3
    xs = [coords(shape[1]), coords(shape[0]), coords(shape[2])]
    refs = {"y": ref_grad_axis(F, xs[0], 1),
            "z": ref_grad_axis(F, xs[1], 0),
            "w": ref_grad_axis(F, xs[2], 2)}
    check("grad_nd",
          f"[y,z,w]=gradient({lit(F)},{lit(xs[0])},{lit(xs[1])},"
          f"{lit(xs[2])});", refs)

# gradient: scalar / empty / length-2 edges
check("grad_edge", "y=gradient(5);", {"y": np.zeros((1, 1))})
check("grad_edge", "y=gradient(5,2);", {"y": np.zeros((1, 1))})
check("grad_edge", "y=gradient([]);", {"y": np.empty((0, 0))})
check("grad_edge", "y=gradient(zeros(0,3));",
      {"y": np.empty((0, 3))})
check("grad_edge", "y=gradient(zeros(3,0));",
      {"y": np.empty((3, 0))})
check("grad_edge", "[y,z]=gradient(zeros(0,3));",
      {"y": np.empty((0, 3)), "z": np.empty((0, 3))})
check("grad_edge", "y=gradient([3 7]);",
      {"y": np.array([[4.0, 4.0]])})
check("grad_edge", "y=gradient([true false true]);",
      {"y": np.array([[-1.0, 0.0, 1.0]])})

for src in ["y=gradient();",
            "y=gradient([1 2 3],0);",
            "y=gradient([1 2 3],Inf);",
            "y=gradient([1 2 3],[0 0 1]);",
            "y=gradient([1 2 3],[0 1]);",
            "y=gradient([1 2;3 4],[0 1 2],[0 1]);",
            "y=gradient([1 2;3 4],1,1,1);",
            "y=gradient('abc');",
            "y=gradient([1 2 3],[0 NaN 2]);"]:
    check_err("grad_err", src)

# ---------------- del2 ----------------
# MathWorks anchor example, exact
check("del2_anchor", "y=4*del2([1 3 6 10 16 18 29]);",
      {"y": np.array([[1., 1., 1., 2., -4., 9., 22.]])})

for _ in range(200):
    n = int(rng.integers(3, 15))
    U = rand_arr((n,), complex_=rng.random() < 0.25,
                 special=rng.random() < 0.15)
    col = rng.random() < 0.4
    Um = U.reshape(-1, 1) if col else U.reshape(1, -1)
    kind = rng.random()
    if kind < 0.35:
        h = float(rng.choice([-2.0, 0.5, 1.0, 3.0]))
        x = np.arange(n) * h
        src = f"y=del2({lit(Um)},{h!r});"
    elif kind < 0.8:
        x = coords(n)
        src = f"y=del2({lit(Um)},{lit(x)});"
    else:
        x = np.arange(n, dtype=float)
        src = f"y=del2({lit(Um)});"
    spacings = [x, np.arange(1.0)] if col else [np.arange(1.0), x]
    check("del2_vec", src, {"y": ref_del2(Um, spacings)})

for _ in range(200):
    r, c = int(rng.integers(3, 9)), int(rng.integers(3, 9))
    U = rand_arr((r, c), complex_=rng.random() < 0.2,
                 special=rng.random() < 0.15)
    kind = rng.random()
    if kind < 0.3:
        h = float(rng.choice([0.25, 1.0, 2.0]))
        xs, ys = np.arange(c) * h, np.arange(r) * h
        args = f",{h!r}"
    elif kind < 0.55:
        hx = float(rng.choice([0.5, 1.0, 4.0]))
        hy = float(rng.choice([0.25, 2.0]))
        xs, ys = np.arange(c) * hx, np.arange(r) * hy
        args = f",{hx!r},{hy!r}"
    elif kind < 0.85:
        xs, ys = coords(c), coords(r)
        args = f",{lit(xs)},{lit(ys)}"
    else:
        xs, ys = np.arange(c, dtype=float), np.arange(r, dtype=float)
        args = ""
    check("del2_mat", f"y=del2({lit(U)}{args});",
          {"y": ref_del2(U, [ys, xs])})

for _ in range(60):
    shape = tuple(int(rng.integers(3, 6)) for _ in range(3))
    U = rand_arr(shape)
    xs = [coords(shape[1]), coords(shape[0]), coords(shape[2])]
    check("del2_nd",
          f"y=del2({lit(U)},{lit(xs[0])},{lit(xs[1])},{lit(xs[2])});",
          {"y": ref_del2(U, [xs[1], xs[0], xs[2]])})

# del2 analytic witness: U=x^2+y^2 -> del2 = (2+2)/4 = 1 everywhere
check("del2_anchor",
      "[a,b]=meshgrid(-4:4,-3:3); y=del2(a.^2+b.^2);",
      {"y": np.ones((7, 9))})

for src in ["y=del2();",
            "y=del2(5);",
            "y=del2([]);",
            "y=del2([1 2]);",
            "y=del2([1 2;3 4]);",
            "y=del2([1 2 3],0);",
            "y=del2([1 2 3],[0 0 1]);",
            "y=del2([1 2 3],[0 1]);",
            "y=del2([1 2 3;4 5 6],[0 1 2]);",
            "y=del2([1 2 3;4 5 6],1,1,1);",
            "y=del2('abc');",
            "y=del2([1 2 3],Inf);"]:
    check_err("del2_err", src)

# ---------------- trapz / cumtrapz ----------------
for name, cum in [("trapz", False), ("cumtrapz", True)]:
    for _ in range(260):
        kind = rng.random()
        if kind < 0.35:
            n = int(rng.integers(1, 14))
            Y1 = rand_arr((n,), complex_=rng.random() < 0.25,
                          special=rng.random() < 0.15)
            col = rng.random() < 0.4
            Y = Y1.reshape(-1, 1) if col else Y1.reshape(1, -1)
            dim = 0 if col else 1
            if n == 1:
                dim = 0
        elif kind < 0.75:
            r, c = int(rng.integers(1, 8)), int(rng.integers(1, 8))
            Y = rand_arr((r, c), complex_=rng.random() < 0.2,
                         special=rng.random() < 0.15)
            dim = first_nonsingleton(Y.shape)
        else:
            shape = tuple(int(rng.integers(1, 6)) for _ in range(3))
            Y = rand_arr(shape)
            dim = first_nonsingleton(shape)
        form = rng.random()
        n_dim = Y.shape[dim]
        formname = ("plain" if form < 0.3 else
                    "dim" if form < 0.5 else
                    "xdim" if form < 0.7 else
                    "x" if form < 0.85 else "scalarh")
        if Y.ndim > 2:
            formname += "_nd"
        if form < 0.3:
            x = np.arange(n_dim, dtype=float)
            src = f"y={name}({lit(Y)});"
        elif form < 0.5:
            x = np.arange(n_dim, dtype=float)
            src = f"y={name}({lit(Y)},{dim + 1});"
        elif form < 0.7:
            x = coords(n_dim) if n_dim > 1 else np.array([0.0])
            src = f"y={name}({lit(x)},{lit(Y)},{dim + 1});"
        elif form < 0.85:
            x = coords(n_dim) if n_dim > 1 else np.array([0.0])
            src = f"y={name}({lit(x)},{lit(Y)});"
        else:
            h = float(rng.choice([-2.0, -0.5, 0.25, 2.0]))
            x = np.arange(n_dim) * h
            src = f"y={name}({h!r},{lit(Y)},{dim + 1});" \
                if rng.random() < 0.5 else f"y={name}({h!r},{lit(Y)});"
        if Y.size == 1 and form >= 0.7:
            # trapz(h, scalarY) is the dim form in MATLAB
            # (nargin==2 && isscalar(y)), not scalar spacing:
            # ambiguous, not fuzzed here
            continue
        if n_dim == 1:
            ref = np.zeros_like(Y) if cum else \
                np.zeros([1 if i == dim else s
                          for i, s in enumerate(Y.shape)])
        else:
            ref = ref_trapz(Y, x, dim, cum)
        check(f"{name}_{formname}", src, {"y": ref})

    # dim beyond ndims -> zeros of Y's size; empty; scalar
    check(f"{name}_edge", f"y={name}([1 2;3 4],3);",
          {"y": np.zeros((2, 2))})
    check(f"{name}_edge", f"y={name}(ones(2,3,4),5);",
          {"y": np.zeros((2, 3, 4))})
    check(f"{name}_edge", f"y={name}(5);",
          {"y": np.zeros((1, 1))})
    check(f"{name}_edge", f"y={name}([true true]);",
          {"y": np.array([[0.0, 1.0]]) if cum
           else np.array([[1.0]])})
    for src in [f"y={name}();",
                f"y={name}([0 1 2],[1 2]);",
                f"y={name}([1 2;3 4],0);",
                f"y={name}([1 2;3 4],-1);",
                f"y={name}([1 2;3 4],1.5);",
                f"y={name}([0 1;2 3],[1 2;3 4]);",
                f"y={name}([0 1],[1 2],1,2);",
                f"y={name}('abc');"]:
        check_err(f"{name}_err", src)

check("trapz_edge", "y=trapz([]);", {"y": np.zeros((1, 1))})
check("cumtrapz_edge", "y=cumtrapz([]);", {"y": np.empty((0, 0))})
check("trapz_edge", "y=trapz(zeros(0,3));",
      {"y": np.zeros((1, 3))})
check("trapz_edge", "y=trapz(zeros(3,0));",
      {"y": np.empty((1, 0))})

# ---------------- report ----------------
total = sum(cases.values())
print(f"seed={SEED} cases={total} mismatches={len(mismatches)}")
for cls in sorted(cases):
    bad = sum(1 for c, _ in mismatches if c == cls)
    print(f"  {cls}: {cases[cls] - bad}/{cases[cls]} ok")
seen = set()
for cls, detail in mismatches:
    if cls not in seen:
        seen.add(cls)
        print(f"FIRST {cls}: {detail[:300]}")
sys.exit(1 if mismatches else 0)
