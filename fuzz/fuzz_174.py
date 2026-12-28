#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Lane-2 seeded differential fuzz, step 174: randsample / datasample.

Family chosen because both names were absent from Taraz entirely
(every documented call died "undefined function") while being
core Statistics Toolbox sampling entry points, and because they
are fixable in an ext_*.py module (ext modules cannot override a
core mr.py builtin; they can add absent names).

Oracle: the MathWorks contract (randsample/datasample pages read
2026-12-24) plus probability theory, never Taraz itself:
  - randsample(n,k): k unique integers in 1..n, k-by-1, without
    replacement by default; replacement=true allows repeats;
    randsample(population,k): values from population, k-by-1 for
    numeric/logical, row char vector for char population;
    weights w (length n / length population, nonnegative, at
    least one positive, no NaN) only with replacement=true,
    P(i) = w(i)/sum(w), zero-weight entries never drawn.
  - datasample(data,k[,dim],'Replace',tf,'Weights',w): with
    replacement by default, first nonsingleton dimension by
    default; y keeps data's shape with the sampled dimension
    replaced by k (vector orientation preserved); [y,idx] with
    y == data(idx) / data(idx,:) / data(:,idx); weighted
    sampling without replacement supported; NaN observations
    are sampled like any other value.
  - Distribution checks: seeded large-k frequencies against the
    theoretical probabilities (5-sigma binomial bound), for
    weighted with-replacement, unweighted, and weighted
    without-replacement first draws (k=1).
  - Deterministic oracles: a single positive weight forces every
    draw; k == n without replacement is a permutation of the
    population; rng(seed) reproducibility.
  - Error contract: non-positive-integer k/n/dim, k > n without
    replacement, matrix population, bad weights (wrong length,
    negative, NaN, all zero), weights with replacement=false in
    randsample, unknown/duplicate name-value, non-logical
    'Replace', empty data, k above the positive-weight count
    without replacement.  A silent value or a leaked Python
    exception counts as a mismatch; only a deliberate EvalError
    passes.

Deliberate Taraz decisions where MathWorks is silent (encoded
here, documented in ext_fuzz174.py): idx is a k-by-1 column;
string/categorical population keeps its orientation; k must be
a positive integer (k=0 errors); zero-weight entries are never
selected, so k above the positive-weight count without
replacement errors; RandStream first argument is unsupported
(Taraz has no RandStream class at all).

    python3 fuzz_174.py [seed]

Exit 0 = 0 mismatches; prints case/mismatch counts by class.
"""
import sys
import warnings

import numpy as np

import mr

warnings.filterwarnings("ignore")

SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 174174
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
    return "[" + ";".join(rows) + "]"


def seed():
    return int(rng.integers(0, 2**31 - 1))


# ---------- randsample: n form ----------
for _ in range(300):
    n = int(rng.integers(1, 60))
    k = int(rng.integers(1, n + 1))
    try:
        y = np.asarray(run(f"rng({seed()}); y=randsample({n},{k});")["y"],
                       dtype=float)
        ok = (y.shape == (k, 1) and np.all(y == np.round(y))
              and y.min() >= 1 and y.max() <= n
              and len(np.unique(y)) == k)
        case("rs_n_norep", ok, f"n={n} k={k} y={y.ravel()[:8]}")
    except Exception as e:
        case("rs_n_norep", False, f"n={n} k={k}: {e}")

for _ in range(200):
    n = int(rng.integers(1, 30))
    k = int(rng.integers(1, 200))
    try:
        y = np.asarray(
            run(f"rng({seed()}); y=randsample({n},{k},true);")["y"],
            dtype=float)
        ok = (y.shape == (k, 1) and np.all(y == np.round(y))
              and y.min() >= 1 and y.max() <= n)
        case("rs_n_rep", ok, f"n={n} k={k}")
    except Exception as e:
        case("rs_n_rep", False, f"n={n} k={k}: {e}")

# k == n without replacement is a permutation (deterministic oracle)
for _ in range(60):
    n = int(rng.integers(1, 40))
    try:
        y = np.asarray(run(f"rng({seed()}); y=randsample({n},{n});")["y"],
                       dtype=float).ravel()
        case("rs_perm", sorted(y) == list(range(1, n + 1)), f"n={n}")
    except Exception as e:
        case("rs_perm", False, f"n={n}: {e}")

# ---------- randsample: population form ----------
for _ in range(300):
    n = int(rng.integers(2, 40))
    pop = rng.normal(size=n) * 10 ** rng.uniform(-3, 3) \
        + rng.integers(-100, 100)
    if rng.random() < 0.3:
        pop = pop + 1j * rng.normal(size=n)
    k = int(rng.integers(1, n + 1))
    col = rng.random() < 0.5
    src_pop = lit(pop.reshape(-1, 1) if col else pop)
    try:
        y = np.asarray(run(
            f"rng({seed()}); y=randsample({src_pop},{k});")["y"])
        ok = y.shape == (k, 1) and all(
            np.any(np.abs(pop - v) < 1e-12) for v in y.ravel()) \
            and len(np.unique(y)) == k
        case("rs_pop", ok, f"n={n} k={k} col={col} shape={y.shape}")
    except Exception as e:
        case("rs_pop", False, f"n={n} k={k}: {e}")

for _ in range(80):
    s = "".join(rng.choice(list("ABCDEFGH"), size=int(rng.integers(2, 9)),
                           replace=False))
    k = int(rng.integers(1, 60))
    try:
        y = run(f"rng({seed()}); y=randsample('{s}',{k},true);")["y"]
        ok = isinstance(y, str) and len(y) == k and set(y) <= set(s)
        case("rs_char", ok, f"s={s} k={k} y={y!r:.40}")
    except Exception as e:
        case("rs_char", False, f"s={s} k={k}: {e}")

for _ in range(60):
    words = [f"w{i}" for i in range(int(rng.integers(2, 8)))]
    k = int(rng.integers(1, len(words) + 1))
    col = rng.random() < 0.5
    sep = ";" if col else " "
    src = "[" + sep.join(f'"{w}"' for w in words) + "]"
    try:
        y = run(f"rng({seed()}); y=randsample({src},{k});")["y"]
        exp_shape = (k, 1) if col else (1, k)
        ok = getattr(y, "shape", None) == exp_shape and \
            set(np.asarray(y.data, dtype=object).ravel()) <= set(words) \
            and len(set(np.asarray(y.data, dtype=object).ravel())) == k
        case("rs_string", ok, f"words={words} k={k} col={col}")
    except Exception as e:
        case("rs_string", False, f"k={k}: {e}")

# ---------- randsample: weighted ----------
for _ in range(250):
    n = int(rng.integers(2, 30))
    w = rng.random(n) * rng.choice([1e-6, 1.0, 1e6])
    w[rng.random(n) < 0.4] = 0.0
    if not np.any(w > 0):
        w[0] = 1.0
    k = int(rng.integers(1, 300))
    pop = np.arange(n) * 7 - 20  # distinct, some negative
    try:
        y = np.asarray(run(
            f"rng({seed()}); y=randsample({lit(pop)},{k},true,"
            f"{lit(w)});")["y"], dtype=float).ravel()
        drawn_idx = ((y + 20) / 7).astype(int)
        ok = len(y) == k and np.all(w[drawn_idx] > 0)
        case("rs_weighted_zero", ok, f"n={n} k={k}")
    except Exception as e:
        case("rs_weighted_zero", False, f"n={n} k={k}: {e}")

# single positive weight forces every draw (deterministic oracle)
for _ in range(60):
    n = int(rng.integers(2, 30))
    j = int(rng.integers(0, n))
    w = np.zeros(n); w[j] = rng.uniform(0.01, 100)
    k = int(rng.integers(1, 100))
    try:
        y = np.asarray(run(
            f"rng({seed()}); y=randsample({n},{k},true,{lit(w)});"
        )["y"], dtype=float).ravel()
        case("rs_weighted_forced", np.all(y == j + 1),
             f"n={n} j={j} k={k}")
    except Exception as e:
        case("rs_weighted_forced", False, f"n={n} j={j}: {e}")

# ---------- datasample: vectors ----------
for _ in range(350):
    n = int(rng.integers(1, 40))
    data = rng.normal(size=n)
    if rng.random() < 0.25 and n > 2:
        data[rng.integers(0, n)] = np.nan  # NaN is sampled too
    replace = bool(rng.random() < 0.5)
    k = int(rng.integers(1, 80 if replace else n + 1))
    col = rng.random() < 0.5
    src_data = lit(data.reshape(-1, 1) if col else data)
    rep = "true" if replace else "false"
    try:
        e = run(f"rng({seed()}); [y,idx]=datasample({src_data},{k},"
                f"'Replace',{rep});")
        y = np.asarray(e["y"], dtype=float)
        idx = np.asarray(e["idx"], dtype=float)
        exp_shape = (k, 1) if col or n == 1 else (1, k)
        ok = y.shape == exp_shape and idx.shape == (k, 1) \
            and np.all(idx == np.round(idx)) \
            and idx.min() >= 1 and idx.max() <= n \
            and np.allclose(y.ravel(), data[idx.ravel().astype(int) - 1],
                            equal_nan=True) \
            and (replace or len(np.unique(idx)) == k)
        case("ds_vec", ok,
             f"n={n} k={k} col={col} rep={replace} yshape={y.shape}")
    except Exception as e:
        case("ds_vec", False, f"n={n} k={k} rep={replace}: {e}")

# explicit dim on a vector (dim=1 row vector -> rows; dim=2 col -> cols)
for _ in range(80):
    n = int(rng.integers(2, 30))
    data = rng.normal(size=n)
    k = int(rng.integers(1, n + 1))
    row = rng.random() < 0.5
    dim = 1 if row else 2
    src_data = lit(data if row else data.reshape(-1, 1))
    try:
        e = run(f"rng({seed()}); [y,idx]=datasample({src_data},{k},"
                f"{dim});")  # singleton dim: with replacement
        y = np.asarray(e["y"], dtype=float)
        idx = np.asarray(e["idx"], dtype=float).ravel().astype(int)
        exp_shape = (k, n) if row else (n, k)
        # sampling the singleton dimension: every slice is the data
        ref = np.tile(data, (k, 1)) if row \
            else np.tile(data.reshape(-1, 1), (1, k))
        ok = y.shape == exp_shape and np.all(idx == 1) \
            and np.allclose(y, ref)
        case("ds_vec_dim", ok, f"n={n} k={k} row={row} shape={y.shape}")
    except Exception as e:
        case("ds_vec_dim", False, f"n={n} k={k}: {e}")

# ---------- datasample: matrices and N-D ----------
for _ in range(300):
    r = int(rng.integers(1, 15)); c = int(rng.integers(1, 15))
    A = rng.normal(size=(r, c))
    dim = int(rng.choice([0, 1, 2]))  # 0 = default
    eff = dim if dim else (1 if r > 1 or c == 1 else 2)
    m = A.shape[eff - 1]
    replace = bool(rng.random() < 0.5)
    k = int(rng.integers(1, 40 if replace else m + 1))
    dimsrc = f",{dim}" if dim else ""
    rep = "true" if replace else "false"
    try:
        e = run(f"rng({seed()}); [y,idx]=datasample({lit(A)},{k}"
                f"{dimsrc},'Replace',{rep});")
        y = np.asarray(e["y"], dtype=float)
        idx = np.asarray(e["idx"], dtype=float).ravel().astype(int)
        exp = (k, c) if eff == 1 else (r, k)
        ref = A[idx - 1, :] if eff == 1 else A[:, idx - 1]
        ok = y.shape == exp and len(idx) == k \
            and np.allclose(y, ref) \
            and (replace or len(np.unique(idx)) == k)
        case("ds_mat", ok, f"{r}x{c} dim={dim} k={k} rep={replace}")
    except Exception as e:
        case("ds_mat", False, f"{r}x{c} dim={dim} k={k}: {e}")

for _ in range(120):
    shape = tuple(int(x) for x in rng.integers(1, 6, size=3))
    A = rng.normal(size=shape)
    dim = int(rng.choice([0, 1, 2, 3]))
    eff = dim if dim else next(
        (i + 1 for i, s in enumerate(shape) if s > 1), 1)
    m = shape[eff - 1]
    k = int(rng.integers(1, m + 1))
    flat = A.ravel(order="F")
    dimsrc = f",{dim}" if dim else ""
    try:
        e = run(f"rng({seed()}); A=reshape({lit(flat)},{shape[0]},"
                f"{shape[1]},{shape[2]}); [y,idx]=datasample(A,{k}"
                f"{dimsrc},'Replace',false);")
        y = np.asarray(e["y"], dtype=float)
        idx = np.asarray(e["idx"], dtype=float).ravel().astype(int)
        exp = list(shape); exp[eff - 1] = k
        while len(exp) > 2 and exp[-1] == 1:
            exp.pop()  # trailing singletons drop, as in MATLAB
        ref = np.take(A, idx - 1, axis=eff - 1).reshape(exp)
        yshape = list(y.shape)
        while len(yshape) > 2 and yshape[-1] == 1:
            yshape.pop()
        ok = yshape == exp and np.allclose(y.reshape(exp), ref) \
            and len(np.unique(idx)) == k
        case("ds_nd", ok, f"shape={shape} dim={dim} k={k}")
    except Exception as e:
        case("ds_nd", False, f"shape={shape} dim={dim} k={k}: {e}")

# ---------- datasample: weighted ----------
for _ in range(300):
    n = int(rng.integers(2, 30))
    data = np.arange(n) * 3 + 1
    w = rng.random(n)
    w[rng.random(n) < 0.4] = 0.0
    if not np.any(w > 0):
        w[0] = 1.0
    npos = int(np.sum(w > 0))
    replace = bool(rng.random() < 0.5)
    k = int(rng.integers(1, 200 if replace else npos + 1))
    rep = "true" if replace else "false"
    try:
        e = run(f"rng({seed()}); [y,idx]=datasample({lit(data)},{k},"
                f"'Replace',{rep},'Weights',{lit(w)});")
        idx = np.asarray(e["idx"], dtype=float).ravel().astype(int)
        y = np.asarray(e["y"], dtype=float).ravel()
        ok = len(idx) == k and np.all(w[idx - 1] > 0) \
            and np.allclose(y, data[idx - 1]) \
            and (replace or len(np.unique(idx)) == k)
        case("ds_weighted", ok, f"n={n} k={k} rep={replace}")
    except Exception as e:
        case("ds_weighted", False, f"n={n} k={k} rep={replace}: {e}")

for _ in range(60):
    n = int(rng.integers(2, 30))
    j = int(rng.integers(0, n))
    w = np.zeros(n); w[j] = 2.5
    k = int(rng.integers(1, 80))
    try:
        e = run(f"rng({seed()}); [y,idx]=datasample(1:{n},{k},"
                f"'Weights',{lit(w)});")
        idx = np.asarray(e["idx"], dtype=float).ravel()
        case("ds_weighted_forced", np.all(idx == j + 1),
             f"n={n} j={j} k={k}")
    except Exception as e:
        case("ds_weighted_forced", False, f"n={n} j={j}: {e}")

# ---------- datasample: char / string / cell / table ----------
for _ in range(80):
    s = "".join(rng.choice(list("ABCDEFGH"),
                           size=int(rng.integers(2, 9)), replace=False))
    k = int(rng.integers(1, 60))
    w = rng.random(len(s))
    try:
        y = run(f"rng({seed()}); y=datasample('{s}',{k},'Weights',"
                f"{lit(w)});")["y"]
        ok = isinstance(y, str) and len(y) == k and set(y) <= set(s)
        case("ds_char", ok, f"s={s} k={k}")
    except Exception as e:
        case("ds_char", False, f"s={s} k={k}: {e}")

for _ in range(80):
    r = int(rng.integers(2, 12))
    a = rng.normal(size=r); b = rng.normal(size=r)
    k = int(rng.integers(1, r + 1))
    try:
        e = run(f"rng({seed()}); T=table({lit(a.reshape(-1,1))},"
                f"{lit(b.reshape(-1,1))},'VariableNames',{{'a','b'}});"
                f" [y,idx]=datasample(T,{k},'Replace',false);")
        y, idx = e["y"], np.asarray(e["idx"], dtype=float) \
            .ravel().astype(int)
        ok = y.shape == (k, 2) and list(y.names) == ["a", "b"] \
            and np.allclose(np.asarray(y.cols[0]).ravel(), a[idx - 1]) \
            and np.allclose(np.asarray(y.cols[1]).ravel(), b[idx - 1]) \
            and len(np.unique(idx)) == k
        case("ds_table", ok, f"r={r} k={k}")
    except Exception as e:
        case("ds_table", False, f"r={r} k={k}: {e}")

for _ in range(60):
    r = int(rng.integers(2, 10))
    vals = [int(v) for v in rng.integers(0, 1000, size=r)]
    k = int(rng.integers(1, r + 1))
    src = "{" + ";".join(str(v) for v in vals) + "}"
    try:
        e = run(f"rng({seed()}); [y,idx]=datasample({src},{k},"
                f"'Replace',false);")
        y, idx = e["y"], np.asarray(e["idx"], dtype=float) \
            .ravel().astype(int)
        got = [float(np.asarray(c).ravel()[0])
               for c in np.asarray(y.data, dtype=object).ravel()]
        ok = y.shape == (k, 1) and got == [vals[i - 1] for i in idx] \
            and len(np.unique(idx)) == k
        case("ds_cell", ok, f"r={r} k={k}")
    except Exception as e:
        case("ds_cell", False, f"r={r} k={k}: {e}")

# ---------- distribution checks (5-sigma binomial) ----------
def dist_case(cls, counts, p):
    counts = np.asarray(counts, dtype=float)
    p = np.asarray(p, dtype=float)
    N = counts.sum()
    sd = np.sqrt(N * p * (1 - p))
    ok = np.all(np.abs(counts - N * p) <= 5 * sd + 1)
    case(cls, ok, f"counts={counts} p={p}")

for _ in range(25):
    n = int(rng.integers(2, 9))
    w = rng.random(n) + 0.05
    K = 20000
    try:
        y = np.asarray(run(
            f"rng({seed()}); y=randsample({n},{K},true,{lit(w)});"
        )["y"], dtype=float).ravel().astype(int)
        dist_case("dist_rs_weighted",
                  np.bincount(y - 1, minlength=n), w / w.sum())
    except Exception as e:
        case("dist_rs_weighted", False, str(e))

for _ in range(25):
    n = int(rng.integers(2, 11))
    K = 20000
    try:
        e = run(f"rng({seed()}); [y,idx]=datasample(1:{n},{K});")
        idx = np.asarray(e["idx"], dtype=float).ravel().astype(int)
        dist_case("dist_ds_uniform",
                  np.bincount(idx - 1, minlength=n), np.full(n, 1 / n))
    except Exception as e:
        case("dist_ds_uniform", False, str(e))

# weighted without replacement, k=1: P(i) = w(i)/sum(w)
for _ in range(15):
    n = int(rng.integers(2, 8))
    w = rng.random(n) + 0.05
    reps = 4000
    try:
        e = run(f"rng({seed()}); idx=zeros({reps},1); "
                f"for t=1:{reps}; [y,i]=datasample(1:{n},1,"
                f"'Replace',false,'Weights',{lit(w)}); idx(t)=i; end;")
        idx = np.asarray(e["idx"], dtype=float).ravel().astype(int)
        dist_case("dist_ds_weighted_norep_k1",
                  np.bincount(idx - 1, minlength=n), w / w.sum())
    except Exception as e:
        case("dist_ds_weighted_norep_k1", False, str(e))

# ---------- rng reproducibility ----------
for _ in range(40):
    s = seed()
    try:
        e = run(f"rng({s}); a=randsample(50,10); rng({s}); "
                f"b=randsample(50,10); rng({s}); "
                f"[c,ci]=datasample(1:50,10,'Replace',false); "
                f"rng({s}); [d,di]=datasample(1:50,10,'Replace',false);")
        ok = np.array_equal(np.asarray(e["a"]), np.asarray(e["b"])) \
            and np.array_equal(np.asarray(e["ci"]), np.asarray(e["di"]))
        case("rng_repro", ok, f"s={s}")
    except Exception as e:
        case("rng_repro", False, f"s={s}: {e}")

# ---------- error contract ----------
ERRORS = [
    "y=randsample(10,0);", "y=randsample(10,-1);",
    "y=randsample(10,2.5);", "y=randsample(10,NaN);",
    "y=randsample(10,[1 2]);", "y=randsample(0,1);",
    "y=randsample(-3,1);", "y=randsample(2.5,1);",
    "y=randsample(10,11);", "y=randsample([1 2;3 4],2);",
    "y=randsample([],1);", "y=randsample(10);",
    "y=randsample(10,2,false,[1 1 1 1 1 1 1 1 1 1]);",
    "y=randsample(10,2,true,[1 1 1]);",
    "y=randsample(10,2,true,[1 -1 1 1 1 1 1 1 1 1]);",
    "y=randsample(10,2,true,[1 NaN 1 1 1 1 1 1 1 1]);",
    "y=randsample(10,2,true,zeros(1,10));",
    "y=randsample(10,2,true,[1 Inf 1 1 1 1 1 1 1 1]);",
    "y=randsample('ABC',4);",
    "y=datasample([1 2 3],0);", "y=datasample([1 2 3],-2);",
    "y=datasample([1 2 3],1.5);", "y=datasample([],1);",
    "y=datasample([1 2 3],4,'Replace',false);",
    "y=datasample([1 2;3 4],3,'Replace',false);",
    "y=datasample([1 2 3],2,0);", "y=datasample([1 2 3],2,-1);",
    "y=datasample([1 2 3],2,1.5);",
    "y=datasample([1 2 3],2,'Replace',1);",
    "y=datasample([1 2 3],2,'Replace');",
    "y=datasample([1 2 3],2,'Bogus',true);",
    "y=datasample([1 2 3],2,'Replace',true,'Replace',false);",
    "y=datasample([1 2 3],2,'Weights',[1 1]);",
    "y=datasample([1 2 3],2,'Weights',[1 -1 1]);",
    "y=datasample([1 2 3],2,'Weights',[1 NaN 1]);",
    "y=datasample([1 2 3],2,'Weights',[0 0 0]);",
    "y=datasample([1 2 3],2,'Weights',[1 Inf 1]);",
    "y=datasample([1 2 3],2,'Replace',false,'Weights',[1 0 0]);",
    "y=datasample([1 2 3]);",
]
for src in ERRORS:
    try:
        run("rng(1); " + src)
        case("errors", False, f"no error: {src}")
    except mr.EvalError:
        case("errors", True)
    except Exception as e:
        case("errors", False, f"leaked {type(e).__name__}: {src}: {e}")

total = sum(cases.values())
print(f"seed={SEED} cases={total} mismatches={len(mismatches)}")
for cls in sorted(cases):
    bad = sum(1 for c, _ in mismatches if c == cls)
    print(f"  {cls}: {bad}/{cases[cls]}")
for cls, detail in mismatches[:25]:
    print(f"  MISMATCH {cls}: {detail}")
sys.exit(1 if mismatches else 0)
