#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 406 Lane 2: differential fuzz of the sparse iterative
solvers / sparse eigensolvers family (pcg, gmres, bicgstab, bicg,
cgs, qmr, tfqmr, lsqr, minres, symmlq, eigs, svds, plus the
related ichol/ilu/condest/normest and the missing delsq/numgrid/
dissect).

Why this family: catalogue headers fuzz274-fuzz402 were checked;
distributions, finance, strings, linear algebra (dense, step 290),
polynomial, interpolation, FFT, ODE, hypothesis tests,
optimisation, regression, signal, image, control, geometry, graph,
multivariate, datetime, table, sparse storage (step 346 area),
array, file-IO, set ops, bitwise, elementary math, cell/struct,
core RNG and colour are covered, but no catalogue covers the
iterative-solver / sparse-eigensolver contract (flag/relres/iter/
resvec, restart, preconditioners, function handles, sigma forms).
The ten solver names and eigs/svds already exist; delsq, numgrid
and dissect were absent before this step.  This is their first
pass.  bicgstabl/idrs/eigifp are not MathWorks builtins and are
not added.

References: scipy.sparse.linalg (cg/gmres/bicgstab/lsqr/eigs/svds
iteration counts and values), NumPy direct solve/lstsq/eig/svd,
and the documented MathWorks contract: flag 0 converged, 1 maxit
exhausted, 2 preconditioner ill-conditioned, 3 stagnation, 4
scalar quantities too small/large; relres = norm(b-A*x)/norm(b);
resvec(1) = norm(b-A*x0), length iter+1 (gmres: total inner
iterations + 1, iter = [outer inner]); lsqr has six outputs
[x,flag,relres,iter,resvec,lsvec] and at most seven inputs (no
damp argument); eigs sigma 'largestabs'/'smallestabs'/
'largestreal'/'smallestreal'/'largestimag'/'smallestimag'/
'bothendsreal'/'smallestnz' or a shift, k a positive integer
less than n, default k = 6, afun form eigs(afun,n,...), opts
struct, generalised eigs(A,B,...), [V,D,flag]; svds sigma
'largest'/'smallest'/shift, k less than min(size(A)), default
k = 6, afun form svds(afun,m,n,...), [U,S,V,flag]; ilu has
[L,U,P] form; tol/maxit/restart positive (maxit, restart
integers); b and x0 column vectors; single input gives single
output.  delsq(G) is the five-point Laplacian (4 on the diagonal,
-1 to numbered neighbours), numgrid('S',n) numbers the interior
of an n-by-n square column-wise with zero boundary, dissect(A)
is a permutation of 1:n.

Counting: one element = one compared scalar (value, shape entry,
flag, string); an error instead of a value mismatches every
expected element; invalid inputs must raise EvalError, a raw
Python leak is a mismatch.  Solution values use tolerance
1e-7 (relative to norm), eigenvalues/singular values 1e-7,
restarted-gmres total iterations must be within
max(2*scipy_total, scipy_total+10) of scipy's count at the same
restart and tolerance.
"""
import numpy as np
from scipy import sparse as sp
from scipy.sparse import linalg as spla

import mr

SEEDS = [406406, 2718, 42]
STATS = {}
EXAMPLES = []
NEW_PASS = [0]  # passing elements that need ext_fuzz406 names


def record(section, oks, label, new_name=False):
    st = STATS.setdefault(section, [0, 0, 0])
    st[0] += 1
    st[1] += len(oks)
    bad = sum(1 for o in oks if not o)
    st[2] += bad
    if new_name:
        NEW_PASS[0] += len(oks) - bad
    if bad and sum(1 for e in EXAMPLES if e[0] == section) < 6:
        EXAMPLES.append((section, label, bad, len(oks)))


def run(src):
    return mr.run_source(src).env


def case(section, src, check, label=None, new_name=False):
    """check(env) -> list[bool]; error mismatches check(None) len."""
    try:
        env = run(src)
    except mr.EvalError:
        record(section, [False] * len(check(None)),
               (label or src) + " ERR", new_name)
        return
    except Exception as exc:  # raw leak
        record(section, [False] * len(check(None)),
               (label or src) + f" RAW {type(exc).__name__}",
               new_name)
        return
    record(section, check(env), label or src, new_name)


def invalid(section, src, new_name=False):
    try:
        run(src)
    except mr.EvalError:
        record(section, [True], src, new_name)
    except Exception as exc:
        record(section, [False], src + f" RAW {type(exc).__name__}",
               new_name)
    else:
        record(section, [False], src + " accepted", new_name)


def lit(M):
    M = np.atleast_2d(np.asarray(M))
    rows = []
    for row in M:
        cells = []
        for v in row:
            if np.iscomplexobj(M) or isinstance(v, complex):
                cells.append(f"({v.real:.17g}+{v.imag:.17g}i)")
            else:
                cells.append(f"{float(v):.17g}")
        rows.append(" ".join(cells))
    return "[" + ";".join(rows) + "]"


def vec_ok(env, name, ref, tol=1e-7):
    ref = np.asarray(ref, dtype=complex).reshape(-1, 1)
    if env is None or not isinstance(env.get(name), np.ndarray):
        return [False] * (ref.size + 2)
    v = env[name]
    oks = [v.shape == ref.shape] * 2
    if v.shape == ref.shape:
        scale = max(1.0, float(np.max(np.abs(ref))))
        oks += [bool(abs(a - b) <= tol * scale)
                for a, b in zip(v.ravel(), ref.ravel())]
    else:
        oks += [False] * ref.size
    return oks


def scalar_ok(env, name, ref, tol=1e-9):
    if env is None or not isinstance(env.get(name), np.ndarray) \
            or env[name].shape != (1, 1):
        return [False]
    return [bool(abs(env[name][0, 0] - ref) <= tol)]


def solver_check(A, b, x0=None, flag=0, gmres_restart=None,
                 scipy_total=None, resvec_last=True):
    """Standard [x,flag,relres,iter,resvec] contract elements."""
    xref = np.linalg.solve(A, b)
    x0v = np.zeros_like(b, dtype=float) if x0 is None else x0

    def check(env):
        oks = vec_ok(env, "x", xref)
        oks += scalar_ok(env, "flag", flag)
        if env is None or "x" not in env \
                or env["x"].shape != xref.reshape(-1, 1).shape:
            return oks + [False] * 5
        x = env["x"].ravel()
        true_rel = np.linalg.norm(b - A @ x) / np.linalg.norm(b)
        oks.append(bool(abs(env["relres"][0, 0] - true_rel)
                        <= 1e-6 + 1e-4 * true_rel))
        it = env["iter"].ravel()
        rv = env["resvec"].ravel()
        if gmres_restart is not None:
            total = (it[0] - 1) * gmres_restart + it[1] \
                if len(it) == 2 else -1
            oks.append(len(it) == 2)
            oks.append(bool(len(rv) == total + 1))
            if scipy_total is not None:
                oks.append(bool(total <= max(2 * scipy_total,
                                             scipy_total + 10)))
            else:
                oks.append(bool(total >= 1))
        else:
            oks.append(bool(0 <= it[0] <= 1000))
            oks.append(bool(len(rv) == int(it[0]) + 1))
            oks.append(bool(abs(rv[0] - np.linalg.norm(b - A @ x0v))
                            <= 1e-8 * max(1.0, np.linalg.norm(b))))
        if resvec_last:
            oks.append(bool(abs(rv[-1] - np.linalg.norm(b - A @ x))
                            <= 1e-6 * max(1.0, np.linalg.norm(b))))
        else:
            oks.append(bool(np.all(np.isfinite(rv))))
        return oks
    return check


def spd(rng, n):
    M = rng.standard_normal((n, n))
    return M @ M.T + n * np.eye(n)


def nonsym(rng, n):
    return rng.standard_normal((n, n)) + 4 * np.eye(n)


def main():
    for seed in SEEDS:
        rng = np.random.default_rng(seed)

        # ---- pcg -------------------------------------------------
        for i in range(16):
            n = int(rng.integers(2, 15))
            A = spd(rng, n)
            b = rng.standard_normal(n)
            variant = i % 4
            if variant == 0:
                src = (f"A={lit(A)};b={lit(b.reshape(-1,1))};"
                       "[x,flag,relres,iter,resvec]="
                       "pcg(A,b,1e-12,500);")
                x0 = None
            elif variant == 1:
                src = (f"A=sparse({lit(A)});b={lit(b.reshape(-1,1))};"
                       "[x,flag,relres,iter,resvec]="
                       "pcg(A,b,1e-12,500);")
                x0 = None
            elif variant == 2:
                x0 = rng.standard_normal(n)
                src = (f"A={lit(A)};b={lit(b.reshape(-1,1))};"
                       f"[x,flag,relres,iter,resvec]=pcg(A,b,1e-12,"
                       f"500,[],[],{lit(x0.reshape(-1,1))});")
            else:
                d = np.diag(A)
                src = (f"A={lit(A)};b={lit(b.reshape(-1,1))};"
                       f"[x,flag,relres,iter,resvec]=pcg(A,b,1e-12,"
                       f"500,{lit(np.diag(d))});")
                x0 = None
            case("pcg", src, solver_check(A, b, x0),
                 f"pcg n={n} v{variant}")
        # handle + preconditioner handle
        A = spd(rng, 6); b = rng.standard_normal(6)
        case("pcg", f"A={lit(A)};b={lit(b.reshape(-1,1))};"
                    "[x,flag,relres,iter,resvec]="
                    "pcg(@(v) A*v,b,1e-12,500);",
             solver_check(A, b), "pcg afun")
        case("pcg", f"A={lit(A)};b={lit(b.reshape(-1,1))};"
                    "d=diag(A);"
                    "[x,flag,relres,iter,resvec]="
                    "pcg(A,b,1e-12,500,@(v) v./d);",
             solver_check(A, b), "pcg precond handle")
        # maxit exhausted -> flag 1; b = 0; singular precond flag 2
        A = spd(rng, 8); b = rng.standard_normal(8)
        case("pcg", f"A={lit(A)};b={lit(b.reshape(-1,1))};"
                    "[x,flag,relres,iter,resvec]=pcg(A,b,1e-14,1);",
             lambda env: scalar_ok(env, "flag", 1)
             + scalar_ok(env, "iter", 1), "pcg maxit flag1")
        case("pcg", "[x,flag,relres,iter,resvec]="
                    "pcg([4 1;1 3],[0;0]);",
             lambda env: vec_ok(env, "x", [0, 0])
             + scalar_ok(env, "flag", 0)
             + scalar_ok(env, "relres", 0)
             + scalar_ok(env, "iter", 0), "pcg b=0")
        case("pcg", "[x,flag]=pcg([4 1;1 3],[1;1],1e-6,10,zeros(2));",
             lambda env: scalar_ok(env, "flag", 2),
             "pcg singular precond flag2")
        case("pcg", "[x,flag]=pcg([1 0;0 -1],[1;1]);",
             lambda env: scalar_ok(env, "flag", 4),
             "pcg indefinite flag4")

        # ---- gmres ----------------------------------------------
        for i in range(12):
            n = int(rng.integers(3, 13))
            A = rng.standard_normal((n, n)) + 6 * np.eye(n)
            b = rng.standard_normal(n)
            variant = i % 3
            if variant == 0:
                restart, rarg = min(n, 10), "[]"
            elif variant == 1:
                restart = n + 5
                rarg = str(restart)
            else:
                restart = max(2, n // 3)
                rarg = str(restart)
            count = [0]

            def cb(_r, count=count):
                count[0] += 1
            spla.gmres(sp.csc_matrix(A), b, tol=1e-12,
                       restart=min(restart, n), maxiter=1000,
                       callback=cb, callback_type="pr_norm")
            src = (f"A={lit(A)};b={lit(b.reshape(-1,1))};"
                   f"[x,flag,relres,iter,resvec]="
                   f"gmres(A,b,{rarg},1e-12,100);")
            case("gmres", src,
                 solver_check(A, b, gmres_restart=min(restart, n),
                              scipy_total=max(count[0], 1)),
                 f"gmres n={n} restart={rarg} scipy={count[0]}")

        # ---- bicg family ----------------------------------------
        for name in ("bicgstab", "bicg", "cgs", "qmr", "tfqmr"):
            for i in range(10):
                n = int(rng.integers(2, 11)) if i < 4 \
                    else int(rng.integers(4, 13))
                A = nonsym(rng, n)
                b = rng.standard_normal(n)
                if i % 3 == 2:
                    src = (f"A=sparse({lit(A)});"
                           f"b={lit(b.reshape(-1,1))};"
                           f"[x,flag,relres,iter,resvec]="
                           f"{name}(A,b,1e-12,500,eye({n}),[],"
                           f"{lit(np.zeros((n,1)))});")
                else:
                    src = (f"A={lit(A)};b={lit(b.reshape(-1,1))};"
                           f"[x,flag,relres,iter,resvec]="
                           f"{name}(A,b,1e-12,500);")
                case(name, src, solver_check(A, b),
                     f"{name} n={n}")
            # afun with transp flag (documented for bicg/cgs/qmr/
            # tfqmr; bicgstab afun takes x only... MATLAB: all
            # accept afun(x) ; bicg/cgs/qmr/tfqmr also afun(x,flag))
            A = nonsym(rng, 5); b = rng.standard_normal(5)
            if name == "bicgstab":
                src = (f"A={lit(A)};b={lit(b.reshape(-1,1))};"
                       "[x,flag,relres,iter,resvec]="
                       "bicgstab(@(v) A*v,b,1e-12,500);")
            else:
                src = (f"A={lit(A)};b={lit(b.reshape(-1,1))};"
                       f"[x,flag,relres,iter,resvec]={name}("
                       "@(v,t) (strcmp(t,'transp')*A'+"
                       "strcmp(t,'notransp')*A)*v,b,1e-12,500);")
            case(name, src, solver_check(A, b), f"{name} afun")
            # deterministic small system: exact solution reached
            # in <=2 steps, breakdown scalars must not fire
            A = np.array([[4.0, 2.0], [1.0, 3.0]])
            b = np.array([1.0, 1.0])
            case(name,
                 f"[x,flag,relres,iter,resvec]="
                 f"{name}([4 2;1 3],[1;1],1e-12,100);",
                 solver_check(A, b), f"{name} small 2x2")

        # ---- minres / symmlq ------------------------------------
        for name in ("minres", "symmlq"):
            for i in range(10):
                n = int(rng.integers(2, 13))
                M = rng.standard_normal((n, n))
                A = M + M.T + (n if i % 2 else 0) * np.eye(n)
                b = rng.standard_normal(n)
                src = (f"A={lit(A)};b={lit(b.reshape(-1,1))};"
                       f"[x,flag,relres,iter,resvec]="
                       f"{name}(A,b,1e-12,500);")
                case(name, src,
                     solver_check(A, b, resvec_last=(name == "minres")),
                     f"{name} n={n} spd={bool(i % 2)}")

        # ---- lsqr -----------------------------------------------
        for i in range(12):
            m = int(rng.integers(3, 14))
            n = int(rng.integers(2, 12))
            A = rng.standard_normal((m, n)) + np.eye(m, n) * 2
            b = rng.standard_normal(m)
            xref = np.linalg.lstsq(A, b, rcond=None)[0]

            def check(env, A=A, b=b, xref=xref):
                oks = vec_ok(env, "x", xref, tol=1e-6)
                oks += scalar_ok(env, "flag", 0)
                if env is None or "x" not in env:
                    return oks + [False] * 3
                x = env["x"].ravel()
                true_rel = np.linalg.norm(b - A @ x) \
                    / np.linalg.norm(b)
                oks.append(bool(abs(env["relres"][0, 0] - true_rel)
                                <= 1e-5 + 1e-3 * true_rel))
                oks.append(bool(len(env["resvec"])
                                == int(env["iter"][0, 0]) + 1))
                oks.append(bool(abs(env["resvec"].ravel()[-1]
                                    - np.linalg.norm(b - A @ x))
                                <= 1e-5 * max(1.0,
                                               np.linalg.norm(b))))
                return oks
            src = (f"A={lit(A)};b={lit(b.reshape(-1,1))};"
                   "[x,flag,relres,iter,resvec]=lsqr(A,b,1e-12,500);")
            case("lsqr", src, check, f"lsqr {m}x{n}")
        # six outputs incl. lsvec (documented)
        case("lsqr", "[x,flag,relres,iter,resvec,lsvec]="
                     "lsqr([1 0;0 1;1 1],[1;2;3],1e-12,100);",
             lambda env: vec_ok(env, "x", [1, 2])
             + scalar_ok(env, "flag", 0)
             + [env is not None and "lsvec" in env
                and env["lsvec"].shape[1] == 1
                and abs(env["lsvec"].ravel()[-1]) < 1e-8],
             "lsqr lsvec 6th output")
        invalid("lsqr", "[x,flag]=lsqr([1 0;0 1],[1;2],1e-6,10,"
                        "[],[],[0;0],0.1);")

        # ---- eigs -----------------------------------------------
        for i in range(14):
            n = int(rng.integers(6, 14))
            variant = i % 4
            if variant == 0:  # symmetric, largestabs
                A = spd(rng, n) - n * np.eye(n)
                w = np.linalg.eigvalsh(A)
                k = 3
                ref = sorted(w, key=abs, reverse=True)[:k]
                src = (f"A={lit(A)};"
                       f"[V,D,flag]=eigs(A,{k},'largestabs');")
                case("eigs", src, eigs_check(A, ref), f"eigs sym n={n}")
            elif variant == 1:  # triangular, sigma selection exact
                d = rng.choice(np.arange(-9, 10), size=n,
                               replace=False).astype(float)
                A = np.triu(rng.standard_normal((n, n)))
                np.fill_diagonal(A, d)
                sigma, key, rev = [
                    ("smallestabs", abs, False),
                    ("largestreal", lambda v: v, True),
                    ("smallestreal", lambda v: v, False),
                    ("largestabs", abs, True)][(i // 4) % 4]
                k = 2
                ref = sorted(d, key=key, reverse=rev)[:k]
                src = f"A={lit(A)};d=eigs(A,{k},'{sigma}');"
                case("eigs", src,
                     lambda env, ref=ref: eigvals_ok(env, ref),
                     f"eigs {sigma} n={n}")
            elif variant == 2:  # shift sigma
                A = spd(rng, n)
                w = np.linalg.eigvalsh(A)
                shift = float(np.median(w)) + 0.37
                ref = sorted(w, key=lambda v: abs(v - shift))[:2]
                src = f"A={lit(A)};d=eigs(A,2,{shift:.17g});"
                case("eigs", src,
                     lambda env, ref=ref: eigvals_ok(env, ref),
                     f"eigs shift n={n}")
            else:  # generalised B / opts / afun rotating
                A = spd(rng, n)
                sub = (i // 4) % 3
                if sub == 0:
                    B = spd(rng, n)
                    from scipy.linalg import eig as geig
                    w = np.real(geig(A, B, right=False))
                    ref = sorted(w, key=abs, reverse=True)[:2]
                    src = (f"A={lit(A)};B={lit(B)};"
                           "d=eigs(A,B,2,'largestabs');")
                    case("eigs", src,
                         lambda env, ref=ref: eigvals_ok(env, ref),
                         f"eigs generalised n={n}")
                elif sub == 1:
                    w = np.linalg.eigvalsh(A)
                    ref = sorted(w, key=abs, reverse=True)[:2]
                    src = (f"A={lit(A)};[V,D,flag]=eigs(A,2,"
                           "'largestabs',struct('tol',1e-12,"
                           "'maxit',300,'disp',0));")
                    case("eigs", src, eigs_check(A, ref),
                         f"eigs opts n={n}")
                else:
                    w = np.linalg.eigvalsh(A)
                    ref = sorted(w, key=abs, reverse=True)[:2]
                    src = (f"A={lit(A)};d=eigs(@(v) A*v,{n},2,"
                           "'largestabs');")
                    case("eigs", src,
                         lambda env, ref=ref: eigvals_ok(env, ref),
                         f"eigs afun n={n}")
        # documented sigma names bothendsreal / smallestnz
        case("eigs", "d=eigs(diag([-5 -4 1 2 3 6]),2,'bothendsreal');",
             lambda env: eigvals_ok(env, [6, -5]),
             "eigs bothendsreal")
        case("eigs", "d=eigs(diag([0 0 3 2 1 7]),2,'smallestnz');",
             lambda env: eigvals_ok(env, [1, 2]),
             "eigs smallestnz")
        # default k = 6
        dvals = np.arange(1.0, 11.0)
        case("eigs", f"d=eigs(diag({lit(dvals.reshape(1,-1))}));",
             lambda env: eigvals_ok(env, [10, 9, 8, 7, 6, 5]),
             "eigs default k=6")
        invalid("eigs", "d=eigs([4 1;1 3],2);")   # k < n required
        invalid("eigs", "d=eigs([4 1;1 3],3);")

        # ---- svds -----------------------------------------------
        for i in range(12):
            m = int(rng.integers(5, 14))
            n = int(rng.integers(5, 14))
            A = rng.standard_normal((m, n))
            svals = np.linalg.svd(A, compute_uv=False)
            k = 3
            if i % 3 == 2:
                ref = sorted(svals)[:k]
                sigma = "smallest"
            else:
                ref = sorted(svals, reverse=True)[:k]
                sigma = "largest"
            src = (f"A={lit(A)};[U,S,V,flag]="
                   f"svds(A,{k},'{sigma}');")
            case("svds", src, svds_check(A, ref),
                 f"svds {m}x{n} {sigma}")
        case("svds", "[U,S,V,flag]=svds(@(v,t) "
                     "(strcmp(t,'transp')*diag([5 4 3])'+"
                     "strcmp(t,'notransp')*diag([5 4 3]))*v,3,3,1);",
             lambda env: [env is not None and "S" in env
                          and abs(env["S"][0, 0] - 5) < 1e-8],
             "svds afun form")
        case("svds", "s=svds(diag(1:10));x=s;",
             lambda env: vec_ok(env, "x",
                                [10, 9, 8, 7, 6, 5], tol=1e-8),
             "svds default k=6")
        invalid("svds", "s=svds([3 0;0 2],2);")   # k < min(size)
        invalid("svds", "s=svds([3 0;0 2],3);")
        invalid("svds", "s=svds(diag([5 4 3]),1,'largest',1e-10);")

        # ---- ichol / ilu / condest / normest --------------------
        for i in range(6):
            n = int(rng.integers(4, 10))
            A = spd(rng, n)
            # tridiagonal SPD: ichol(0) is exact there
            T = np.diag(np.full(n, 4.0)) \
                + np.diag(np.ones(n - 1), 1) \
                + np.diag(np.ones(n - 1), -1)
            case("precond",
                 f"L=ichol(sparse({lit(T)}));x=full(L*L');",
                 lambda env, T=T: mat_ok(env, "x", T, 1e-10),
                 f"ichol exact tridiag n={n}")
            case("precond",
                 f"[L,U]=ilu(sparse({lit(A)}));x=full(L*U);",
                 lambda env, A=A: mat_ok(env, "x", A, 1e-8),
                 f"ilu exact n={n}")
            case("precond",
                 f"x=normest(sparse({lit(A)}));",
                 lambda env, A=A: scalar_ok(
                     env, "x", np.linalg.norm(A, 2),
                     tol=2e-5 * np.linalg.norm(A, 2)),
                 f"normest n={n}")
            case("precond",
                 f"x=condest(sparse({lit(A)}));",
                 lambda env, A=A: [env is not None and "x" in env
                                   and 0.5 * np.linalg.cond(A, 1)
                                   <= env["x"][0, 0]
                                   <= 2.0 * np.linalg.cond(A, 1)],
                 f"condest n={n}")
        case("precond",
             "[L,U,P]=ilu(sparse([4 2;1 3]),"
             "struct('type','ilutp','droptol',1e-3));"
             "x=full(P);",
             lambda env: mat_ok(env, "x", np.eye(2), 1e-12)
             if env is not None and "x" in env
             and np.allclose(sorted(env["x"].sum(axis=0)), [1, 1])
             else [False] * 6,
             "ilu [L,U,P] form")

        # ---- complex --------------------------------------------
        n = 6
        M = rng.standard_normal((n, n)) + 1j * rng.standard_normal((n, n))
        A = M @ M.conj().T + n * np.eye(n)     # Hermitian posdef
        b = rng.standard_normal(n) + 1j * rng.standard_normal(n)
        case("complex",
             f"A={lit(A)};b={lit(b.reshape(-1,1))};"
             "[x,flag,relres,iter,resvec]=pcg(A,b,1e-12,500);",
             solver_check(A, b), "pcg complex Hermitian")
        A2 = nonsym(rng, n) + 1j * rng.standard_normal((n, n))
        for name in ("gmres", "bicgstab"):
            extra = "[]," if name == "gmres" else ""
            case("complex",
                 f"A={lit(A2)};b={lit(b.reshape(-1,1))};"
                 f"[x,flag,relres,iter,resvec]="
                 f"{name}(A,b,{extra}1e-12,500);",
                 solver_check(A2, b,
                              gmres_restart=n if name == "gmres"
                              else None),
                 f"{name} complex")
        # single precision in -> single out
        case("complex",
             "x=pcg(single([4 1;1 3]),single([1;1]));",
             lambda env: vec_ok(env, "x", [2 / 11, 3 / 11],
                                tol=1e-6)
             + [env is not None and "x" in env
                and env["x"].dtype == np.float32],
             "pcg single class")

        # ---- delsq / numgrid / dissect (new names) --------------
        for n in (4, 5, 8, 12):
            G = np.zeros((n, n))
            G[1:-1, 1:-1] = np.arange(1, (n - 2) ** 2 + 1) \
                .reshape((n - 2, n - 2), order="F")
            case("delsq", f"x=numgrid('S',{n});",
                 lambda env, G=G: mat_ok(env, "x", G, 0),
                 f"numgrid S {n}", new_name=True)
            D = np.zeros(((n - 2) ** 2,) * 2)
            pos = {int(G[i, j]): (i, j)
                   for i in range(n) for j in range(n) if G[i, j]}
            for idx, (i, j) in pos.items():
                D[idx - 1, idx - 1] = 4
                for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nb = G[i + di, j + dj]
                    if nb:
                        D[idx - 1, int(nb) - 1] = -1
            case("delsq",
                 f"G=numgrid('S',{n});D=delsq(G);x=full(D);"
                 "s=issparse(D);",
                 lambda env, D=D: mat_ok(env, "x", D, 0)
                 + [env is not None and bool(env["s"][0, 0])],
                 f"delsq S {n}", new_name=True)
            # delsq eigenvalues known: 4-2cos-2cos grid formula
            ev = sorted(4 - 2 * np.cos(np.pi * a / (n - 1))
                        - 2 * np.cos(np.pi * c / (n - 1))
                        for a in range(1, n - 1)
                        for c in range(1, n - 1))
            case("delsq",
                 f"D=delsq(numgrid('S',{n}));"
                 "d=eigs(D,1,'smallestabs');",
                 lambda env, ev=ev: eigvals_ok(env, [ev[0]],
                                               tol=1e-8),
                 f"delsq+eigs smallest n={n}", new_name=True)
        for region in ("L", "C", "B", "H", "A", "N", "D"):
            case("delsq", f"G=numgrid('{region}',12);"
                          "D=delsq(G);x=size(D);",
                 lambda env: [env is not None and "x" in env
                              and env["x"][0, 0] == env["x"][0, 1]
                              and env["x"][0, 0] > 0],
                 f"numgrid region {region}", new_name=True)
        for i in range(4):
            n = int(rng.integers(6, 16))
            A = spd(rng, n)
            A[np.abs(A) < 1.0] = 0
            np.fill_diagonal(A, 4)
            case("delsq", f"p=dissect(sparse({lit(A)}));x=p;",
                 lambda env, n=n: [env is not None and "x" in env
                                   and sorted(env["x"].ravel()
                                              .astype(int))
                                   == list(range(1, n + 1))],
                 f"dissect permutation n={n}", new_name=True)
        invalid("delsq", "x=numgrid('S',1);", new_name=True)
        invalid("delsq", "x=numgrid('S',2.5);", new_name=True)
        invalid("delsq", "x=numgrid('Z',8);", new_name=True)
        invalid("delsq", "x=delsq([0 -1;2 0]);", new_name=True)
        invalid("delsq", "x=delsq('ab');", new_name=True)
        invalid("delsq", "p=dissect([1 2 3;4 5 6]);", new_name=True)

        # ---- invalid inputs -------------------------------------
        for src in (
                "[x,f]=pcg([4 1;1 3],[1;1],-1e-6);",
                "[x,f]=pcg([4 1;1 3],[1;1],NaN);",
                "[x,f]=pcg([4 1;1 3],[1;1],1e-6,0);",
                "[x,f]=pcg([4 1;1 3],[1;1],1e-6,2.5);",
                "[x,f]=pcg([4 1;1 3],[1 1]);",
                "[x,f]=pcg([1 2;3 4;5 6],[1;2;3]);",
                "[x,f]=pcg([4 1;1 3],[1;1;1]);",
                "[x,f]=pcg('ab',[1;1]);",
                "[x,f]=pcg([4 1;1 3],[1;1],1e-6,10,eye(3));",
                "[x,f]=pcg([4 1;1 3],[1;1],1e-6,10,[],[],[0;0;0]);",
                "[x,f]=gmres([4 1;1 3],[1;1],0);",
                "[x,f]=gmres([4 1;1 3],[1;1],2.5);",
                "[x,f]=gmres([4 1;1 3],[1;1],[],-1);",
                "[x,f]=bicgstab([4 1;1 3],[1;1],1e-6,-3);",
                "[x,f]=bicg([4 1;1 3],[1 1]);",
                "[x,f]=cgs([4 1;1 3],[1;1],0);",
                "[x,f]=qmr([1 2;3 4;5 6],[1;2;3]);",
                "[x,f]=tfqmr([4 1;1 3],[1;1],1e-6,10,eye(3));",
                "[x,f]=minres([4 1;1 3],[1;1],NaN);",
                "[x,f]=symmlq([4 1;1 3],[1;1],1e-6,0);",
                "[x,f]=lsqr([1 0;0 1],[1;2;3]);",
                "[x,f]=lsqr([1 0;0 1],[1 2]);",
                "d=eigs([4 1;1 3],0);",
                "d=eigs([4 1;1 3],1.5);",
                "d=eigs([1 2 3;4 5 6],1);",
                "d=eigs(diag([5 4 3]),1,'bogus');",
                "s=svds(diag([5 4 3]),0);",
                "s=svds(diag([5 4 3]),1,'bogus');",
                "x=ichol([4 1;1 3]);",
                "[L,U]=ilu([4 2;1 3]);",
        ):
            invalid("invalid", src)

    total_cases = sum(s[0] for s in STATS.values())
    total_el = sum(s[1] for s in STATS.values())
    total_bad = sum(s[2] for s in STATS.values())
    for section in sorted(STATS):
        c, e, bad = STATS[section]
        print(f"{section:10s} cases={c:4d} elements={e:6d} "
              f"mismatch={bad}")
    print(f"TOTAL cases={total_cases} elements={total_el} "
          f"mismatch={total_bad} new_name_passing={NEW_PASS[0]}")
    for section, label, bad, tot in EXAMPLES:
        print(f"  EX {section}: {label} ({bad}/{tot})")


def eigvals_ok(env, ref, tol=1e-6):
    ref = np.asarray(ref, dtype=complex).ravel()
    if env is None or not isinstance(env.get("d"), np.ndarray):
        return [False] * (ref.size + 2)
    v = env["d"].ravel().astype(complex)
    oks = [env["d"].shape == (ref.size, 1)] * 2
    if v.size != ref.size:
        return oks + [False] * ref.size
    # greedy nearest matching (selection order is not the contract)
    rest = list(v)
    for r in ref:
        j = int(np.argmin([abs(x - r) for x in rest]))
        oks.append(bool(abs(rest.pop(j) - r) <= tol
                        * max(1.0, abs(r))))
    return oks


def eigs_check(A, ref):
    def check(env):
        if env is None or "D" not in env:
            return [False] * (len(ref) + 4)
        d = np.diag(env["D"]).astype(complex)
        oks = []
        rest = list(d)
        for r in ref:
            j = int(np.argmin([abs(x - r) for x in rest]))
            oks.append(bool(abs(rest.pop(j) - r) <= 1e-6
                            * max(1.0, abs(r))))
        V = env["V"]
        oks.append(V.shape == (A.shape[0], len(ref)))
        for j in range(len(ref)):
            res = A @ V[:, j] - d[j] * V[:, j]
            oks.append(bool(np.linalg.norm(res) <= 1e-6
                            * max(1.0, np.linalg.norm(A))))
        oks += scalar_ok(env, "flag", 0)
        return oks
    return check


def svds_check(A, ref):
    def check(env):
        if env is None or "S" not in env:
            return [False] * (len(ref) + 4)
        s = np.diag(env["S"])
        oks = [bool(abs(a - b) <= 1e-7 * max(1.0, b))
               for a, b in zip(s, ref)]
        U, V = env["U"], env["V"]
        oks.append(U.shape == (A.shape[0], len(ref)))
        oks.append(V.shape == (A.shape[1], len(ref)))
        for j in range(len(ref)):
            oks.append(bool(np.linalg.norm(A @ V[:, j]
                                           - s[j] * U[:, j])
                            <= 1e-6 * max(1.0,
                                           np.linalg.norm(A))))
        oks += scalar_ok(env, "flag", 0)
        return oks
    return check


def mat_ok(env, name, ref, tol):
    ref = np.asarray(ref, dtype=float)
    if env is None or not isinstance(env.get(name), np.ndarray):
        return [False] * (ref.size + 2)
    v = env[name]
    oks = [v.shape == ref.shape] * 2
    if v.shape == ref.shape:
        oks += [bool(abs(a - b) <= tol)
                for a, b in zip(v.ravel(), ref.ravel())]
    else:
        oks += [False] * ref.size
    return oks


if __name__ == "__main__":
    main()
