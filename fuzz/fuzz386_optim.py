#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 386 Lane 2: differential fuzz of the OPTIMIZATION SOLVERS,
third pass (270 broad values, 314 output lists/KKT/options; this
pass: large random problems vs SciPy/exact references plus the
global solvers 314 excluded).

References: scipy.optimize linprog(HiGHS)/nnls/lsq_linear/
minimize_scalar; exact active-set enumeration (quadprog bounds),
brute force (intlinprog, incl. fractional bounds); analytic optima
(quadratics, known roots/parameters); MathWorks documented contract
(exitflags -2 infeasible / -3 unbounded, x shape = x0 shape,
optimizableVariable properties, bayesopt(fun,vars) form).
One element = one compared scalar/property; a wrong shape or an
error instead of a value mismatches every expected element.
"""
import itertools
import math
import random
import sys

import numpy as np
from scipy.optimize import linprog as sp_linprog, lsq_linear, \
    minimize_scalar, nnls

import mr

SEEDS = [386386, 2718, 42]
STATS = {}
EXAMPLES = []


def record(section, oks, label):
    st = STATS.setdefault(section, [0, 0, 0])  # cases, elems, bad
    st[0] += 1
    st[1] += len(oks)
    bad = sum(1 for o in oks if not o)
    st[2] += bad
    if bad and sum(1 for e in EXAMPLES if e[0] == section) < 4:
        EXAMPLES.append((section, label, bad, len(oks)))


def run(src):
    return mr.run_source(src).env


def mat(a):
    a = np.atleast_2d(np.asarray(a, float))
    return "[" + ";".join(" ".join(repr(float(v)) for v in row)
                           for row in a) + "]"


def col(a):
    return mat(np.asarray(a, float).reshape(-1, 1))


def quad_expr(a, w):
    return "+".join(f"{w[i]!r}*(x({i+1})-{a[i]!r})^2"
                    for i in range(len(a)))


def close(got, want, tol):
    got = np.asarray(got, float).ravel()
    want = np.asarray(want, float).ravel()
    if got.shape != want.shape:
        return [False] * len(want)
    return [bool(abs(g - w) <= tol * (1 + abs(w)))
            for g, w in zip(got, want)]


def solver_case(section, src, checks, label):
    """checks: list of (envkey, want, tol) or ('ef', want, 0)."""
    try:
        env = run(src)
    except Exception as e:  # noqa: BLE001 - counted, not hidden
        record(section, [False] * sum(len(np.atleast_1d(w))
                                      for _, w, _ in checks),
               f"{label} ERR {type(e).__name__}: {e}")
        return
    oks = []
    for key, want, tol in checks:
        if key not in env:
            oks += [False] * len(np.atleast_1d(want))
        elif tol == -1:  # positive exitflag property
            oks += [bool(np.asarray(env[key]).size and
                         np.asarray(env[key]).ravel()[0] > 0)]
        elif tol == 0:
            oks += [bool(np.asarray(env[key]).ravel()[0] == want)] \
                if np.asarray(env[key]).size else [False]
        else:
            oks += close(env[key], want, tol)
    if not all(oks):
        label += " got=" + ",".join(
            f"{k}={np.asarray(env[k]).ravel().tolist()}"
            for k, _, _ in checks if k in env)
        label += " want=" + ",".join(
            f"{k}={np.asarray(w).ravel().tolist()}"
            for k, w, _ in checks)
    record(section, oks, label)


def invalid(section, src, label):
    try:
        run(src)
        record(section, [False], label + " accepted")
    except mr.EvalError:
        record(section, [True], label)
    except Exception as e:  # noqa: BLE001
        record(section, [False], f"{label} raw {type(e).__name__}")


def per_seed(rng):
    # ---- linprog vs HiGHS
    for t in range(40):
        n = rng.randint(2, 5)
        m = rng.randint(1, 6)
        A = np.round(rng.normal(size=(m, n)), 3) if False else \
            np.array([[round(rng.gauss(0, 1), 3) for _ in range(n)]
                      for _ in range(m)])
        x0 = np.array([rng.uniform(-1, 2) for _ in range(n)])
        b = A @ x0 + np.array([rng.uniform(0, 2) for _ in range(m)])
        c = np.array([round(rng.gauss(0, 1), 3) for _ in range(n)])
        lb, ub = -2.0, 3.0
        ref = sp_linprog(c, A_ub=A, b_ub=b,
                         bounds=[(lb, ub)] * n, method="highs")
        src = (f"[x,f,ef]=linprog({col(c)},{mat(A)},{col(b)},[],[],"
               f"{col([lb]*n)},{col([ub]*n)});")
        solver_case("linprog", src,
                    [("x", ref.x, 1e-6), ("f", ref.fun, 1e-7),
                     ("ef", 1, 0)], f"lp{t}")
    # ---- quadprog bounds, exact enumeration
    for t in range(30):
        n = rng.randint(2, 3)
        Q = np.array([[rng.gauss(0, 1) for _ in range(n)]
                      for _ in range(n)])
        H = Q.T @ Q + 0.5 * np.eye(n)
        a = np.array([rng.uniform(-2, 2) for _ in range(n)])
        f = -H @ a
        lb = np.array([rng.uniform(-2, 0.5) for _ in range(n)])
        ub = lb + np.array([rng.uniform(0.5, 3) for _ in range(n)])
        best = None
        for state in itertools.product([-1, 0, 1], repeat=n):
            x = np.where(np.array(state) < 0, lb, ub)
            free = [i for i in range(n) if state[i] == 0]
            if free:
                rhs = -f[free] - H[np.ix_(free,
                                    [i for i in range(n)
                                     if state[i] != 0])] @ \
                    x[[i for i in range(n) if state[i] != 0]] \
                    if len(free) < n else -f[free]
                try:
                    x[free] = np.linalg.solve(
                        H[np.ix_(free, free)], rhs)
                except np.linalg.LinAlgError:
                    continue
            g = H @ x + f
            if all(lb[i] - 1e-9 <= x[i] <= ub[i] + 1e-9 and
                   (state[i] == 0 and abs(g[i]) < 1e-7 or
                    state[i] < 0 and g[i] >= -1e-7 or
                    state[i] > 0 and g[i] <= 1e-7)
                   for i in range(n)):
                val = 0.5 * x @ H @ x + f @ x
                if best is None or val < best[0]:
                    best = (val, x.copy())
        src = (f"[x,fv,ef]=quadprog({mat(H)},{col(f)},[],[],[],[],"
               f"{col(lb)},{col(ub)});")
        solver_case("quadprog", src,
                    [("x", best[1], 1e-6), ("fv", best[0], 1e-7),
                     ("ef", 1, 0)], f"qp{t}")
    # ---- intlinprog brute force (some fractional bounds)
    for t in range(30):
        n = 3
        c = np.array([rng.randint(-5, 5) for _ in range(n)], float)
        A = np.array([[rng.randint(0, 3) for _ in range(n)]
                      for _ in range(2)], float)
        ub = np.array([rng.choice([3, 4, 2.5, 3.5])
                       for _ in range(n)])
        b = np.array([rng.randint(2, 8) for _ in range(2)], float)
        best = None
        for xs in itertools.product(
                *[range(0, int(math.floor(u)) + 1) for u in ub]):
            x = np.array(xs, float)
            if np.all(A @ x <= b + 1e-9):
                v = c @ x
                if best is None or v < best[0] - 1e-9:
                    best = (v, x)
        src = (f"[x,f,ef]=intlinprog({col(c)},[1;2;3],{mat(A)},"
               f"{col(b)},[],[],[0;0;0],{col(ub)});")
        if best is None:
            solver_case("intlinprog", src, [("ef", -2, 0)], f"ilp{t}")
        else:
            # x may tie; f + ef + integrality/feasibility via f only
            solver_case("intlinprog", src,
                        [("f", best[0], 1e-7), ("ef", 1, 0)],
                        f"ilp{t} ub={ub.tolist()}")
    # ---- lsqnonneg / lsqlin
    for t in range(30):
        n = rng.randint(2, 4); m = n + rng.randint(2, 4)
        C = np.array([[rng.gauss(0, 1) for _ in range(n)]
                      for _ in range(m)])
        d = np.array([rng.gauss(0, 1) for _ in range(m)])
        xr, rn = nnls(C, d)
        solver_case("lsqnonneg",
                    f"[x,rn,res,ef]=lsqnonneg({mat(C)},{col(d)});",
                    [("x", xr, 1e-7), ("rn", rn ** 2, 1e-7),
                     ("res", d - C @ xr, 1e-7), ("ef", 1, 0)],
                    f"nn{t}")
        lb = np.array([rng.uniform(-2, 0) for _ in range(n)])
        ub = lb + np.array([rng.uniform(0.5, 3) for _ in range(n)])
        ref = lsq_linear(C, d, bounds=(lb, ub))
        solver_case("lsqlin",
                    f"[x,rn,res,ef]=lsqlin({mat(C)},{col(d)},[],[],"
                    f"[],[],{col(lb)},{col(ub)});",
                    [("x", ref.x, 1e-6),
                     ("rn", float(np.sum((d - C @ ref.x) ** 2)), 1e-6),
                     ("ef", 1, 0)], f"lsqlin{t}")
    # ---- fminsearch / fminunc / fmincon quadratics
    for t in range(25):
        n = rng.randint(1, 3)
        a = [rng.uniform(-3, 3) for _ in range(n)]
        w = [rng.uniform(0.3, 4) for _ in range(n)]
        x0 = [rng.uniform(-2, 2) for _ in range(n)]
        expr = quad_expr(a, w)
        row = t % 3 == 0
        x0s = mat([x0]) if row else col(x0)
        for name, tol in (("fminsearch", 2e-3), ("fminunc", 1e-6)):
            solver_case(name,
                        f"[x,f,ef]= {name}(@(x){expr},{x0s});"
                        f"s=size(x);",
                        [("x", a, tol), ("f", 0.0, 1e-5),
                         ("ef", 1, 0),
                         ("s", [1, n] if row else [n, 1], 1e-9)],
                        f"{name}{t}")
        lb = [ai - rng.uniform(0, 2) for ai in a]
        ub = [ai + rng.uniform(0, 2) for ai in a]
        if t % 2:
            ub[0] = a[0] - rng.uniform(0.2, 1.5)  # active bound
            lb[0] = ub[0] - rng.uniform(0.5, 2)
        xc = [min(max(a[i], lb[i]), ub[i]) for i in range(n)]
        fv = sum(w[i] * (xc[i] - a[i]) ** 2 for i in range(n))
        solver_case("fmincon",
                    f"[x,f,ef]=fmincon(@(x){expr},{col(x0)},[],[],"
                    f"[],[],{col(lb)},{col(ub)});",
                    [("x", xc, 1e-5), ("f", fv, 1e-7), ("ef", 1, 0)],
                    f"fmc{t}")
    # ---- fminbnd vs minimize_scalar
    for t in range(40):
        a, c, k = (rng.uniform(-2, 2), rng.uniform(0, 0.6),
                   rng.uniform(1, 4))
        lo, hi = a - rng.uniform(1, 3), a + rng.uniform(1, 3)
        ref = minimize_scalar(
            lambda x: (x - a) ** 2 + c * math.sin(k * x),
            bounds=(lo, hi), method="bounded",
            options={"xatol": 1e-12})
        solver_case("fminbnd",
                    f"[x,f,ef]=fminbnd(@(x)(x-{a!r})^2+{c!r}*"
                    f"sin({k!r}*x),{lo!r},{hi!r});",
                    [("x", ref.x, 2e-3), ("f", ref.fun, 1e-5),
                     ("ef", 1, 0)], f"bnd{t}")
    # ---- fsolve / fzero known roots
    for t in range(25):
        a = [rng.uniform(-2, 2) for _ in range(2)]
        src = (f"[x,f,ef]=fsolve(@(x)[(x(1)-{a[0]!r})+"
               f"0.3*(x(2)-{a[1]!r})^2;(x(2)-{a[1]!r})-"
               f"0.2*(x(1)-{a[0]!r})^2],[0;0]);")
        solver_case("fsolve", src,
                    [("x", a, 1e-5), ("f", [0, 0], 1e-5),
                     ("ef", 1, 0)], f"fs{t}")
        r = rng.uniform(-3, 3)
        solver_case("fzero",
                    f"[x,f,ef]=fzero(@(x)(x-{r!r})*exp(0.3*x),"
                    f"[{r-2!r} {r+2!r}]);",
                    [("x", r, 1e-9), ("ef", 1, 0)], f"fz{t}")
    # ---- lsqnonlin / lsqcurvefit known parameters
    for t in range(20):
        a = [rng.uniform(-2, 2) for _ in range(2)]
        src = (f"[x,rn,res,ef]=lsqnonlin(@(x)[x(1)-{a[0]!r};"
               f"2*(x(2)-{a[1]!r});x(1)+x(2)-{a[0]+a[1]!r}],"
               f"[0;0]);")
        solver_case("lsqnonlin", src,
                    [("x", a, 1e-7), ("rn", 0.0, 1e-9),
                     ("ef", 1, -1)], f"lsqn{t}")
        p = [rng.uniform(0.5, 3), rng.uniform(-1, 1)]
        tt = np.linspace(0, 2, 6)
        y = p[0] * np.exp(p[1] * tt)
        solver_case("lsqcurvefit",
                    f"[x,rn,res,ef]=lsqcurvefit(@(q,t)q(1)*"
                    f"exp(q(2)*t),[1;0],{col(tt)},{col(y)});",
                    [("x", p, 1e-6), ("rn", 0.0, 1e-9),
                     ("ef", 1, -1)], f"lscf{t}")
    # ---- global solvers (known optimum, loose fval gate)
    for t in range(6):
        a = [rng.uniform(-3, 3) for _ in range(2)]
        expr = quad_expr(a, [1.0, 2.0])
        for name, call, ftol in (
                ("ga", f"ga(@(x){expr},2,[],[],[],[],[-5;-5],[5;5])",
                 1e-4),
                ("particleswarm",
                 f"particleswarm(@(x){expr},2,[-5;-5],[5;5])", 1e-3),
                ("patternsearch",
                 f"patternsearch(@(x){expr},[0;0],[],[],[],[],"
                 f"[-5;-5],[5;5])", 1e-8),
                ("simulannealbnd",
                 f"simulannealbnd(@(x){expr},[0;0],[-5;-5],[5;5])",
                 1e-4),
                ("surrogateopt",
                 f"surrogateopt(@(x){expr},[-5;-5],[5;5])", 1e-6)):
            try:
                env = run(f"[x,f,ef]={call};")
                xv = np.asarray(env["x"], float).ravel()
                fv = float(np.asarray(env["f"]).ravel()[0])
                ef = float(np.asarray(env["ef"]).ravel()[0])
                oks = [fv <= ftol, ef in (0, 1) if name == 'ga' else ef == 1,
                       bool(np.all(np.abs(xv) <= 5 + 1e-9)),
                       abs(fv - ((xv[0]-a[0])**2 +
                                 2*(xv[1]-a[1])**2)) < 1e-9]
                record(name, oks, f"{name}{t} f={fv:.3g} ef={ef}")
            except Exception as e:  # noqa: BLE001
                record(name, [False] * 4, f"{name}{t} ERR {e}")
    # paretosearch / gamultiobj: nondomination + f consistency
    for name, call in (
            ("paretosearch",
             "paretosearch(@(x)[(x-1)^2;(x+1)^2],1,[],[],[],[],-5,5)"),
            ("gamultiobj",
             "gamultiobj(@(x)[(x-1)^2;(x+1)^2],1,[],[],[],[],-5,5)")):
        try:
            env = run(f"[x,f,ef]={call};")
            xv = np.asarray(env["x"], float).ravel()
            fv = np.asarray(env["f"], float)
            ef = float(np.asarray(env["ef"]).ravel()[0])
            expect = np.column_stack([(xv - 1) ** 2, (xv + 1) ** 2])
            oks = [ef in (0, 1), fv.shape == expect.shape,
                   bool(np.all(np.abs(fv - expect) < 1e-6)),
                   bool(np.all(np.abs(xv) <= 5 + 1e-9)),
                   bool(np.min(np.abs(xv - 1)) < 0.05),
                   bool(np.min(np.abs(xv + 1)) < 0.05)]
            # nondominated: no point dominates another
            dom = any(np.all(fv[j] <= fv[i] - 1e-9)
                      for i in range(len(xv))
                      for j in range(len(xv)) if i != j)
            oks.append(not dom)
            record(name, oks, f"{name} ef={ef} n={len(xv)}")
        except Exception as e:  # noqa: BLE001
            record(name, [False] * 7, f"{name} ERR {e}")
    # ---- infeasible / unbounded exitflags (documented)
    for label, src, ef in (
            ("lp-infeas", "[x,f,ef]=linprog([1;1],[1 1],-1,[],[],"
             "[0;0],[]);", -2),
            ("lp-unbdd", "[x,f,ef]=linprog([-1],[],[],[],[],[0],[]);",
             -3),
            ("qp-infeas", "[x,f,ef]=quadprog(eye(2),[0;0],[1 1],-1,"
             "[],[],[0;0],[]);", -2),
            ("ilp-infeas", "[x,f,ef]=intlinprog([1],1,[1],-1,[],[],"
             "[0],[5]);", -2),
            ("fs-noroot", "[x,f,ef]=fsolve(@(x)x^2+1,0);", -2)):
        solver_case("exitflags", src, [("ef", ef, 0)], label)
    # ---- optimizableVariable (documented name) + bayesopt form
    for label, src, checks in (
            ("ov-real",
             "v=optimizableVariable('alpha',[0 5]);"
             "nm=v.Name; rg=v.Range; tp=v.Type; tr=v.Transform;"
             "op=v.Optimize;",
             [("nm", "alpha"), ("rg", [0, 5]), ("tp", "real"),
              ("tr", "none"), ("op", True)]),
            ("ov-int",
             "v=optimizableVariable('n',[1 10],'Type','integer');"
             "tp=v.Type; rg=v.Range;",
             [("tp", "integer"), ("rg", [1, 10])]),
            ("ov-cat",
             "v=optimizableVariable('c',{'red','blue'},'Type',"
             "'categorical'); tp=v.Type;",
             [("tp", "categorical")])):
        try:
            env = run(src)
            oks = []
            for key, want in checks:
                got = env.get(key)
                if isinstance(want, str):
                    oks.append(got == want)
                elif isinstance(want, bool):
                    oks.append(bool(np.asarray(got).ravel()[0])
                               == want if got is not None else False)
                else:
                    oks += close(got, want, 1e-12) \
                        if got is not None else [False] * len(want)
            record("optimizableVariable", oks, label)
        except Exception as e:  # noqa: BLE001
            record("optimizableVariable",
                   [False] * sum(len(w) if isinstance(w, list) else 1
                                 for _, w in checks),
                   f"{label} ERR {e}")
    # MATLAB bayesopt(fun, vars): acceptance is one element
    try:
        run("v=optimizableVariable('x',[0 5]);"
            "r=bayesopt(@(t)(t.x-2)^2,v,'MaxObjectiveEvaluations',"
            "10,'Verbose',0,'PlotFcn',[]);")
        record("bayesopt-vars", [True], "bayesopt-vars accepted")
    except Exception as e:  # noqa: BLE001
        record("bayesopt-vars", [False], f"bayesopt-vars ERR {e}")
    # ---- intlinprog fractional bounds, empty A (exact by hand)
    for t in range(10):
        n = rng.randint(1, 3)
        c = [-rng.randint(1, 5) for _ in range(n)]
        ub = [rng.choice([1.5, 2.5, 3.5, 4]) for _ in range(n)]
        fv = sum(c[i] * math.floor(ub[i]) for i in range(n))
        intcon = mat([[i + 1] for i in range(n)])
        solver_case("intlinprog-frac",
                    f"[x,f,ef]=intlinprog({col(c)},{intcon},[],[],"
                    f"[],[],{col([0]*n)},{col(ub)});",
                    [("x", [math.floor(u) for u in ub], 1e-9),
                     ("f", fv, 1e-9), ("ef", 1, 0)], f"ilpf{t}")
    # ---- optimoptions documented solver names
    for name in ("gamultiobj", "paretosearch", "surrogateopt",
                 "lsqlin", "coneprog", "fgoalattain", "fseminf"):
        try:
            run(f"o=optimoptions('{name}');")
            record("optimoptions-names", [True], name)
        except Exception as e:  # noqa: BLE001
            record("optimoptions-names", [False], f"{name} ERR {e}")
    # ---- invalid inputs must raise EvalError
    for label, src in (
            ("fminbnd-rev", "[x,f,ef]=fminbnd(@(x)x^2,5,0);"),
            ("fzero-nosc", "[x,f,ef]=fzero(@(x)x^2+1,[0 2]);"),
            ("lp-dim", "[x,f,ef]=linprog([1;1],[1 1 1],1);"),
            ("qp-nonsq", "[x,f,ef]=quadprog([1 2 3;4 5 6],[0;0]);"),
            ("ilp-intcon", "[x,f,ef]=intlinprog([1;1],[3],[1 1],1);"),
            ("nnls-dim", "[x,rn]=lsqnonneg([1 2;3 4],[1;2;3]);"),
            ("ga-nvars0", "[x,f]=ga(@(x)x^2,0);"),
            ("ga-lbub", "[x,f]=ga(@(x)(x-1)^2,1,[],[],[],[],5,-5);"),
            ("pso-lbub", "[x,f]=particleswarm(@(x)(x-1)^2,1,5,-5);"),
            ("ov-badtype",
             "v=optimizableVariable('x',[0 5],'Type','bogus');"),
            ("ov-badrange", "v=optimizableVariable('x',[5 0]);"),
            ("optimoptions-badsolver", "o=optimoptions('bogus');"),
            ("fmincon-badalgo",
             "[x,f]=fmincon(@(x)x^2,0,[],[],[],[],[],[],[],"
             "optimoptions('fmincon','Algorithm','bogus'));")):
        invalid("invalid", src, label)


def main():
    for seed in SEEDS:
        per_seed(random.Random(seed))
        print(f"seed {seed} done", flush=True)
    tc = sum(s[0] for s in STATS.values())
    te = sum(s[1] for s in STATS.values())
    tb = sum(s[2] for s in STATS.values())
    for name in sorted(STATS):
        c, e, b = STATS[name]
        print(f"{name:22s} cases={c:4d} elems={e:5d} bad={b}")
    print(f"TOTAL cases={tc} elems={te} bad={tb}")
    for sec, label, bad, n in EXAMPLES:
        print(f"EX {sec}: {label} ({bad}/{n} bad)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
