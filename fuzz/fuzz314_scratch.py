#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 314 Lane-2 fuzz: optimization family, second pass.

Step 270 fuzzed solver values broadly; this pass targets the
contracts it did not: full output lists (grad/hessian/jacobian/
lambda/output fields), KKT stationarity of the multipliers,
algorithm and options defaults (optimoptions/optimset/optimget),
gradient-supplying objectives, problem-structure input forms,
exitflags for infeasible/unbounded/limit cases, and the
documented names still missing after step 270 (fseminf,
checkGradients, resetoptions; the problem-based layer
optimproblem/optimvar/... and optimtool are catalogued, not
counted).  Seeds 314314/2718/42 against SciPy (linprog/nnls/
lsq_linear/least_squares), exact enumeration (intlinprog) and
analytic references (quadratics with known optimum, gradient,
Hessian and KKT multipliers) adapted to the documented
MathWorks contract: fminunc [x,fval,exitflag,output,grad,
hessian], fmincon [x,fval,exitflag,output,lambda,grad,hessian]
with lambda lower/upper/ineqlin/eqlin/ineqnonlin/eqnonlin,
fminimax [x,fval,maxfval,exitflag,output,lambda], intlinprog
output relativegap/absolutegap/numfeaspoints/numnodes/
constrviolation/message, coneprog lambda.soc, fseminf
[x,fval,exitflag,output,lambda] with seminfcon returning
[c,ceq,K1,...,Kntheta,s], checkGradients [valid,err] with
err.Objective / err.Inequality / err.Equality and IsConstraint/
Tolerance/Display name-values, resetoptions(options,name).
Element counting as in fuzz310: shape error / error instead of
value counts all reference elements, a string or property
result counts 1, invalid input counts 1 and must raise
mr.EvalError (raw leak = mismatch).  Tolerances: solver values
1e-6 relative, multipliers 1e-5, Hessian/Jacobian 1e-4.
"""
import itertools

import numpy as np
from scipy import optimize as so

import mr

SEEDS = [314314, 2718, 42]
stats = {}
examples = {}


def fmt(a):
    a = np.asarray(a, dtype=float)
    if a.ndim == 0:
        return repr(float(a))
    if a.ndim == 1:
        return "[" + " ".join(fmt(v) for v in a) + "]"
    return "[" + ";".join(" ".join(fmt(v) for v in row)
                          for row in a) + "]"


def run(src):
    return mr.run_source(src).env["x"]


def _ok(g, r, tol):
    if np.isnan(r):
        return np.isnan(g)
    if np.isinf(r):
        return g == r
    return np.isfinite(g) and abs(g - r) <= tol * max(1.0, abs(r))


def check(sec, src, ref, tol=1e-6):
    ref = np.asarray(ref, dtype=complex)
    s = stats.setdefault(sec, [0, 0])
    s[1] += max(ref.size, 1)
    try:
        got = np.asarray(run(src), dtype=complex)
    except Exception as e:
        s[0] += max(ref.size, 1)
        examples.setdefault(
            sec, f"{src} -> {type(e).__name__}: {e}")
        return
    if got.shape != ref.shape:
        if got.size == ref.size == 1:
            got = got.reshape(ref.shape)
        else:
            s[0] += max(ref.size, 1)
            examples.setdefault(
                sec, f"{src} shape {got.shape} ref {ref.shape}")
            return
    bad = sum(0 if ((np.isnan(r.real) and np.isnan(g.real))
                    or (_ok(g.real, r.real, tol)
                        and _ok(g.imag, r.imag, tol))) else 1
              for g, r in zip(got.ravel(), ref.ravel()))
    s[0] += bad
    if bad:
        examples.setdefault(sec, f"{src} got={got} ref={ref}")


def check_err(sec, src):
    s = stats.setdefault(sec, [0, 0])
    s[1] += 1
    try:
        run(src)
        s[0] += 1
        examples.setdefault(sec, f"{src} -> no error")
    except mr.EvalError:
        pass
    except Exception as e:
        s[0] += 1
        examples.setdefault(
            sec, f"{src} -> raw leak {type(e).__name__}: {e}")


def check_pred(sec, src, pred, what):
    s = stats.setdefault(sec, [0, 0])
    s[1] += 1
    try:
        got = np.asarray(run(src), dtype=float)
    except Exception as e:
        s[0] += 1
        examples.setdefault(sec, f"{src} -> {type(e).__name__}: {e}")
        return
    if not pred(got):
        s[0] += 1
        examples.setdefault(sec, f"{src} got={got} want {what}")


def check_str(sec, src, want):
    s = stats.setdefault(sec, [0, 0])
    s[1] += 1
    try:
        got = run(src)
    except Exception as e:
        s[0] += 1
        examples.setdefault(sec, f"{src} -> {type(e).__name__}: {e}")
        return
    if got != want:
        s[0] += 1
        examples.setdefault(sec, f"{src} got={got!r} want {want!r}")


for seed in SEEDS:
    rng = np.random.default_rng(seed)
    n = 3
    R = rng.normal(size=(n, n))
    Q = R.T @ R + np.eye(n)
    c = rng.normal(size=n)
    x0 = c + rng.normal(size=n)
    quad = (f"@(x) (x-{fmt(c.reshape(-1, 1))})'*{fmt(Q)}"
            f"*(x-{fmt(c.reshape(-1, 1))})")
    grad = (f"@(x) deal((x-{fmt(c.reshape(-1, 1))})'*{fmt(Q)}"
            f"*(x-{fmt(c.reshape(-1, 1))}),"
            f"{fmt(2 * Q)}*(x-{fmt(c.reshape(-1, 1))}))")

    # --- fminunc: x, fval, exitflag, grad, hessian, output ---
    check("fminunc",
          f"[x,f,ef,o,g,h]=fminunc({quad},{fmt(x0.reshape(-1, 1))});"
          " x=[x' f ef g'];",
          [[*c, 0.0, 1.0, *np.zeros(n)]])
    check("fminunc-hessian",
          f"[x,f,ef,o,g,h]=fminunc({quad},{fmt(x0.reshape(-1, 1))});"
          " x=h;", 2 * Q, tol=1e-4)
    check_pred("fminunc-output",
               f"[x,f,ef,o]=fminunc({quad},"
               f"{fmt(x0.reshape(-1, 1))});"
               " x=[o.iterations o.funcCount o.firstorderopt];",
               lambda g: g[0, 0] >= 1 and g[0, 1] >= g[0, 0]
               and g[0, 2] < 1e-4, "iterations/funcCount/firstorderopt")
    check_pred("fminunc-output-stepsize",
               f"[x,f,ef,o]=fminunc({quad},"
               f"{fmt(x0.reshape(-1, 1))}); x=o.stepsize;",
               lambda g: np.isfinite(g).all() and (g >= 0).all(),
               "documented output.stepsize")
    check("fminunc-gradobj",
          f"[x,f,ef]=fminunc({grad},{fmt(x0.reshape(-1, 1))},"
          "optimoptions('fminunc','SpecifyObjectiveGradient',true,"
          "'Display','off')); x=[x' f ef];",
          [[*c, 0.0, 1.0]])
    check("fminunc-maxiter",
          f"[x,f,ef]=fminunc({quad},{fmt(x0.reshape(-1, 1))},"
          "optimoptions('fminunc','MaxIterations',1,"
          "'Display','off')); x=ef;", [[0.0]])

    # --- fmincon: active linear constraint, analytic KKT ---
    ssum = float(c.sum() - rng.uniform(0.5, 1.5))
    Qi1 = np.linalg.solve(Q, np.ones(n))
    lam = 2 * (c.sum() - ssum) / Qi1.sum()
    xs = c - 0.5 * lam * Qi1
    fs = float((xs - c) @ Q @ (xs - c))
    check("fmincon-lin",
          f"[x,f,ef,o,l,g,h]=fmincon({quad},"
          f"{fmt(x0.reshape(-1, 1))},{fmt(np.ones((1, n)))},"
          f"{ssum!r}); x=[x' f ef l.ineqlin' g'];",
          [[*xs, fs, 1.0, lam, *(2 * Q @ (xs - c))]], tol=1e-5)
    check("fmincon-hessian",
          f"[x,f,ef,o,l,g,h]=fmincon({quad},"
          f"{fmt(x0.reshape(-1, 1))},{fmt(np.ones((1, n)))},"
          f"{ssum!r}); x=h;", 2 * Q, tol=1e-4)
    for algo in ("interior-point", "sqp", "active-set",
                 "trust-region-reflective"):
        check("fmincon-algos",
              f"[x,f,ef]=fmincon({quad},{fmt(x0.reshape(-1, 1))},"
              f"{fmt(np.ones((1, n)))},{ssum!r},[],[],[],[],[],"
              f"optimoptions('fmincon','Algorithm','{algo}',"
              "'Display','off')); x=[x' f ef];",
              [[*xs, fs, 1.0]], tol=1e-5)
    # diagonal Q, bound-active: lambda upper/lower analytic
    d = rng.uniform(0.5, 3.0, n)
    Qd = np.diag(d)
    quadd = (f"@(x) (x-{fmt(c.reshape(-1, 1))})'*{fmt(Qd)}"
             f"*(x-{fmt(c.reshape(-1, 1))})")
    ub = c - rng.uniform(0.3, 1.0, n)
    lb = c + rng.uniform(0.3, 1.0, n)
    check("fmincon-ub",
          f"[x,f,ef,o,l]=fmincon({quadd},{fmt(c.reshape(-1, 1))},"
          f"[],[],[],[],[],{fmt(ub.reshape(-1, 1))});"
          " x=[x' l.upper' l.lower'];",
          [[*ub, *(-2 * d * (ub - c)), *np.zeros(n)]], tol=1e-5)
    check("fmincon-lb",
          f"[x,f,ef,o,l]=fmincon({quadd},{fmt(c.reshape(-1, 1))},"
          f"[],[],[],[],{fmt(lb.reshape(-1, 1))},[]);"
          " x=[x' l.lower' l.upper'];",
          [[*lb, *(2 * d * (lb - c)), *np.zeros(n)]], tol=1e-5)
    # nonlinear constraint: unit ball, centre outside
    cc = np.array([2.0, 0.0, 0.0]) + rng.normal(scale=0.1, size=n)
    xb = cc / np.linalg.norm(cc)
    check("fmincon-nonlcon",
          f"[x,f,ef]=fmincon(@(x) sum((x-{fmt(cc.reshape(-1, 1))})"
          ".^2),[0;0;0],[],[],[],[],[],[],"
          "@(x) deal(x'*x-1,[]),"
          "optimoptions('fmincon','Display','off'));"
          " x=[x' f ef];",
          [[*xb, float(((xb - cc) ** 2).sum()), 1.0]], tol=1e-5)
    check("fmincon-gradobj",
          f"[x,f,ef]=fmincon({grad},{fmt(x0.reshape(-1, 1))},"
          f"{fmt(np.ones((1, n)))},{ssum!r},[],[],[],[],[],"
          "optimoptions('fmincon','SpecifyObjectiveGradient',true,"
          "'Display','off')); x=[x' f ef];",
          [[*xs, fs, 1.0]], tol=1e-5)

    # --- fminsearch / fminbnd ---
    check("fminsearch",
          f"[x,f,ef,o]=fminsearch({quad},{fmt(x0.reshape(-1, 1))});"
          " x=[x' f ef];", [[*c, 0.0, 1.0]], tol=1e-4)
    check("fminsearch-limits",
          f"[x,f,ef]=fminsearch({quad},{fmt(x0.reshape(-1, 1))},"
          "optimset('MaxIter',0)); x=ef;", [[0.0]])
    a1 = float(rng.normal())
    check("fminbnd",
          f"[x,f,ef,o]=fminbnd(@(x) (x-{a1!r})^2,{a1 - 2!r},"
          f"{a1 + 3!r}); x=[x f ef];", [[a1, 0.0, 1.0]], tol=1e-4)
    check("fminbnd-endpoint",
          f"[x,f,ef]=fminbnd(@(x) (x-{a1 + 5!r})^2,{a1!r},"
          f"{a1 + 1!r}); x=[x ef];", [[a1 + 1, 1.0]], tol=1e-4)

    # --- linprog: value vs HiGHS, KKT stationarity of lambda ---
    m = 5
    A = rng.normal(size=(m, n))
    xf = rng.uniform(0.2, 1.5, n)
    b = A @ xf + rng.uniform(0.1, 1.0, m)
    fvec = rng.normal(size=n)
    ubv = np.full(n, 3.0)
    ref = so.linprog(fvec, A_ub=A, b_ub=b,
                     bounds=[(0, 3.0)] * n, method="highs")
    check("linprog",
          f"[x,f,ef]=linprog({fmt(fvec.reshape(-1, 1))},{fmt(A)},"
          f"{fmt(b.reshape(-1, 1))},[],[],{fmt(np.zeros((n, 1)))},"
          f"{fmt(ubv.reshape(-1, 1))}); x=[f ef];",
          [[ref.fun, 1.0]], tol=1e-7)
    check_pred("linprog-kkt",
               f"[x,f,ef,o,l]=linprog({fmt(fvec.reshape(-1, 1))},"
               f"{fmt(A)},{fmt(b.reshape(-1, 1))},[],[],"
               f"{fmt(np.zeros((n, 1)))},{fmt(ubv.reshape(-1, 1))});"
               " x=[x' l.ineqlin' l.lower' l.upper'];",
               lambda g: np.linalg.norm(
                   fvec + A.T @ g[0, n:n + m] - g[0, n + m:n + m + n]
                   + g[0, n + m + n:]) < 1e-6
               and (g[0, n:] >= -1e-9).all(),
               "stationarity + lambda signs")
    check("linprog-exitflags",
          "[x,f,ef]=linprog([1],[1],-1,[],[],0,[]); x=ef;",
          [[-2.0]])
    check("linprog-exitflags",
          "[x,f,ef]=linprog([-1],[],[],[],[],0,[]); x=ef;",
          [[-3.0]])
    check("linprog-problem",
          f"p=createOptimProblem('linprog','f',"
          f"{fmt(fvec.reshape(-1, 1))},'Aineq',{fmt(A)},'bineq',"
          f"{fmt(b.reshape(-1, 1))},'lb',{fmt(np.zeros((n, 1)))},"
          f"'ub',{fmt(ubv.reshape(-1, 1))});"
          " [x,f,ef]=linprog(p); x=[f ef];",
          [[ref.fun, 1.0]], tol=1e-7)

    # --- quadprog: KKT, exitflags, x0+options, problem form ---
    H = 2 * Q
    fv = -2 * Q @ c
    check_pred("quadprog-kkt",
               f"[x,f,ef,o,l]=quadprog({fmt(H)},{fmt(fv.reshape(-1, 1))},"
               f"{fmt(np.ones((1, n)))},{ssum!r},[],[],"
               f"{fmt(np.full((n, 1), -5.0))},[]);"
               " x=[x' l.ineqlin' l.lower'];",
               lambda g: np.linalg.norm(
                   H @ g[0, :n] + fv + g[0, n] - g[0, n + 1:]) < 1e-5
               and abs(g[0, :n].sum() - ssum) < 1e-6,
               "stationarity + active constraint")
    check("quadprog-exitflags",
          "[x,f,ef]=quadprog(2,0,[1],-1,[],[],0,[]); x=ef;",
          [[-2.0]])
    check("quadprog-exitflags",
          "[x,f,ef]=quadprog(0,-1,[],[],[],[],0,[]); x=ef;",
          [[-3.0]])
    check("quadprog-x0options",
          f"[x,f,ef]=quadprog({fmt(H)},{fmt(fv.reshape(-1, 1))},"
          "[],[],[],[],[],[],[],optimoptions('quadprog',"
          "'Algorithm','interior-point-convex','Display','off'));"
          " x=[x' ef];", [[*c, 1.0]], tol=1e-6)
    check("quadprog-problem",
          f"p=createOptimProblem('quadprog','H',{fmt(H)},'f',"
          f"{fmt(fv.reshape(-1, 1))}); [x,f,ef]=quadprog(p);"
          " x=[x' ef];", [[*c, 1.0]], tol=1e-6)

    # --- intlinprog: enumeration reference, output fields ---
    Ai = rng.integers(-2, 4, size=(4, n)).astype(float)
    bi = Ai @ np.ones(n) + rng.uniform(0, 3, 4)
    fi = rng.normal(size=n)
    best = min((fi @ np.array(g) for g in
                itertools.product(range(4), repeat=n)
                if (Ai @ np.array(g) <= bi + 1e-9).all()),
               default=np.inf)
    check("intlinprog",
          f"[x,f,ef]=intlinprog({fmt(fi.reshape(-1, 1))},[1 2 3],"
          f"{fmt(Ai)},{fmt(bi.reshape(-1, 1))},[],[],"
          f"{fmt(np.zeros((n, 1)))},{fmt(np.full((n, 1), 3.0))});"
          " x=[f ef];", [[best, 1.0]], tol=1e-7)
    check("intlinprog-output",
          f"[x,f,ef,o]=intlinprog({fmt(fi.reshape(-1, 1))},[1 2 3],"
          f"{fmt(Ai)},{fmt(bi.reshape(-1, 1))},[],[],"
          f"{fmt(np.zeros((n, 1)))},{fmt(np.full((n, 1), 3.0))});"
          " x=[o.relativegap o.absolutegap o.constrviolation];",
          [[0.0, 0.0, 0.0]], tol=1e-9)
    check_pred("intlinprog-output-nodes",
               f"[x,f,ef,o]=intlinprog({fmt(fi.reshape(-1, 1))},"
               f"[1 2 3],{fmt(Ai)},{fmt(bi.reshape(-1, 1))},[],[],"
               f"{fmt(np.zeros((n, 1)))},"
               f"{fmt(np.full((n, 1), 3.0))});"
               " x=[o.numnodes o.numfeaspoints];",
               lambda g: (g >= 0).all() and g[0, 1] >= 1,
               "documented numnodes/numfeaspoints")
    check("intlinprog-exitflags",
          "[x,f,ef]=intlinprog([1],1,[1],-1,[],[],0,[]); x=ef;",
          [[-2.0]])
    check("intlinprog-exitflags",
          "[x,f,ef]=intlinprog([-1],1,[],[],[],[],0,[]); x=ef;",
          [[-3.0]])

    # --- lsqnonneg / lsqlin ---
    Cm = rng.normal(size=(6, n))
    dv = rng.normal(size=6)
    xr, rn = so.nnls(Cm, dv)
    lam_ref = Cm.T @ (Cm @ xr - dv)
    check("lsqnonneg",
          f"[x,rn,r,ef,o,l]=lsqnonneg({fmt(Cm)},"
          f"{fmt(dv.reshape(-1, 1))}); x=[x' rn ef l'];",
          [[*xr, float(((Cm @ xr - dv) ** 2).sum()), 1.0,
            *lam_ref]], tol=1e-6)
    lbv = np.full(n, -0.5)
    ub2 = np.full(n, 0.5)
    rl = so.lsq_linear(Cm, dv, bounds=(lbv, ub2))
    check("lsqlin",
          f"[x,rn,r,ef]=lsqlin({fmt(Cm)},{fmt(dv.reshape(-1, 1))},"
          f"[],[],[],[],{fmt(lbv.reshape(-1, 1))},"
          f"{fmt(ub2.reshape(-1, 1))}); x=[x' rn ef];",
          [[*rl.x, float(((Cm @ rl.x - dv) ** 2).sum()), 1.0]],
          tol=1e-6)
    check_pred("lsqlin-kkt",
               f"[x,rn,r,ef,o,l]=lsqlin({fmt(Cm)},"
               f"{fmt(dv.reshape(-1, 1))},[],[],[],[],"
               f"{fmt(lbv.reshape(-1, 1))},{fmt(ub2.reshape(-1, 1))});"
               " x=[x' l.lower' l.upper'];",
               lambda g: np.linalg.norm(
                   Cm.T @ (Cm @ g[0, :n] - dv)
                   - g[0, n:n + n] + g[0, n + n:]) < 1e-5
               and (g[0, n:] >= -1e-9).all(),
               "stationarity + lambda signs")

    # --- lsqnonlin / lsqcurvefit ---
    aa, bb = rng.uniform(0.5, 2.5, 2)
    c1, c2 = rng.normal(size=2)
    Jref = np.array([[aa, 0.0], [0.0, bb], [1.0, 1.0]])
    check("lsqnonlin",
          f"[x,rn,r,ef,o,l,j]=lsqnonlin(@(x) [{aa!r}*(x(1)-{c1!r});"
          f"{bb!r}*(x(2)-{c2!r});(x(1)-{c1!r})+(x(2)-{c2!r})],"
          "[0;0]); x=[x' rn ef];",
          [[c1, c2, 0.0, 1.0]], tol=1e-7)
    check("lsqnonlin-jacobian",
          f"[x,rn,r,ef,o,l,j]=lsqnonlin(@(x) [{aa!r}*(x(1)-{c1!r});"
          f"{bb!r}*(x(2)-{c2!r});(x(1)-{c1!r})+(x(2)-{c2!r})],"
          "[0;0]); x=j;", Jref, tol=1e-5)
    check_pred("lsqnonlin-lambda-bound",
               f"[x,rn,r,ef,o,l]=lsqnonlin(@(x) [x(1)-{c1 + 3!r};"
               f"x(2)-{c2 - 3!r}],[0;0],[{c1!r};{c2!r}],"
               f"[{c1 + 1!r};{c2 + 1!r}]);"
               " x=[x' l.lower' l.upper'];",
               lambda g: abs(g[0, 0] - (c1 + 1)) < 1e-6
               and abs(g[0, 1] - c2) < 1e-6
               and abs((g[0, 0] - (c1 + 3)) - g[0, 2] + g[0, 4]) < 1e-5
               and abs((g[0, 1] - (c2 - 3)) - g[0, 3] + g[0, 5]) < 1e-5,
               "bound solution + lambda stationarity")
    check("lsqnonlin-gradobj",
          f"[x,rn,r,ef]=lsqnonlin(@(x) deal([{aa!r}*(x(1)-{c1!r});"
          f"{bb!r}*(x(2)-{c2!r})],diag([{aa!r} {bb!r}])),[0;0],"
          "[],[],optimoptions('lsqnonlin',"
          "'SpecifyObjectiveGradient',true,'Display','off'));"
          " x=[x' rn];", [[c1, c2, 0.0]], tol=1e-7)
    check_pred("lsqnonlin-gradobj-exitflag",
               f"[x,rn,r,ef]=lsqnonlin(@(x) deal("
               f"[{aa!r}*(x(1)-{c1!r});{bb!r}*(x(2)-{c2!r})],"
               f"diag([{aa!r} {bb!r}])),[0;0],[],[],"
               "optimoptions('lsqnonlin',"
               "'SpecifyObjectiveGradient',true,'Display','off'));"
               " x=ef;",
               lambda g: g[0, 0] > 0, "positive exitflag")
    tdat = np.linspace(0, 1, 7)
    p1, p2 = rng.uniform(0.5, 2.0, 2)
    ydat = p1 * np.exp(p2 * tdat)
    check("lsqcurvefit",
          f"[x,rn,r,ef]=lsqcurvefit(@(x,xd) x(1)*exp(x(2)*xd),"
          f"[1;0],{fmt(tdat)},{fmt(ydat)}); x=[x' rn];",
          [[p1, p2, 0.0]], tol=1e-6)
    check_pred("lsqcurvefit-exitflag",
               f"[x,rn,r,ef]=lsqcurvefit(@(x,xd) x(1)*exp(x(2)*xd),"
               f"[1;0],{fmt(tdat)},{fmt(ydat)}); x=ef;",
               lambda g: g[0, 0] > 0, "positive exitflag")
    check_pred("lsqcurvefit-residual-shape",
               f"[x,rn,r,ef]=lsqcurvefit(@(x,xd) x(1)*exp(x(2)*xd),"
               f"[1;0],{fmt(tdat.reshape(-1, 1))},"
               f"{fmt(ydat.reshape(-1, 1))}); x=size(r);",
               lambda g: list(g.ravel()) == [7.0, 1.0],
               "residual has ydata shape")

    # --- fsolve / fzero ---
    va, vb = rng.uniform(0.5, 3.0, 2)
    check("fsolve",
          f"[x,f,ef,o,j]=fsolve(@(x) [x(1)^2-{va ** 2!r};"
          f"x(2)^3-{vb ** 3!r}],[1;1]); x=[x' ef];",
          [[va, vb, 1.0]], tol=1e-6)
    check("fsolve-jacobian",
          f"[x,f,ef,o,j]=fsolve(@(x) [x(1)^2-{va ** 2!r};"
          f"x(2)^3-{vb ** 3!r}],[1;1]); x=j;",
          [[2 * va, 0.0], [0.0, 3 * vb ** 2]], tol=1e-4)
    for algo in ("trust-region-dogleg", "trust-region-reflective",
                 "levenberg-marquardt"):
        check("fsolve-algos",
              f"[x,f,ef]=fsolve(@(x) [x(1)^2-{va ** 2!r};"
              f"x(2)-{vb!r}],[1;0],optimoptions('fsolve',"
              f"'Algorithm','{algo}','Display','off'));"
              " x=[x' ef];", [[va, vb, 1.0]], tol=1e-6)
    check("fsolve-gradobj",
          f"[x,f,ef]=fsolve(@(x) deal([x(1)^2-{va ** 2!r};"
          f"x(2)-{vb!r}],[2*x(1) 0;0 1]),[1;0],"
          "optimoptions('fsolve','SpecifyObjectiveGradient',true,"
          "'Display','off')); x=[x' ef];",
          [[va, vb, 1.0]], tol=1e-6)
    check("fzero",
          f"[x,f,ef,o]=fzero(@(x) x^3-{va ** 3!r},[0 {va + 1!r}]);"
          " x=[x f ef];", [[va, 0.0, 1.0]], tol=1e-8)
    check("fzero-guess",
          f"[x,f,ef]=fzero(@(x) x^3-{va ** 3!r},1); x=[x ef];",
          [[va, 1.0]], tol=1e-8)

    # --- fminimax / fgoalattain / coneprog ---
    lo, hi = sorted(rng.normal(size=2))
    mid = 0.5 * (lo + hi)
    check("fminimax",
          f"[x,f,mx,ef,o]=fminimax(@(x) [(x-{lo!r})^2;"
          f"(x-{hi!r})^2],{lo!r}); x=[x mx ef];",
          [[mid, (0.5 * (hi - lo)) ** 2, 1.0]], tol=1e-6)
    check("fminimax-lambda",
          f"[x,f,mx,ef,o,l]=fminimax(@(x) [(x-{lo!r})^2;"
          f"(x-{hi!r})^2],{lo!r}); x=[x mx ef];",
          [[mid, (0.5 * (hi - lo)) ** 2, 1.0]], tol=1e-6)
    check("fgoalattain",
          f"[x,f,g,ef,o,l]=fgoalattain(@(x) [x-{lo!r};{hi!r}-x],"
          f"{lo!r},[0;0],[1;1]); x=[x g ef];",
          [[mid, 0.5 * (hi - lo), 1.0]], tol=1e-6)
    fdir = rng.normal(size=2)
    rad = rng.uniform(0.5, 2.0)
    xc = -rad * fdir / np.linalg.norm(fdir)
    check("coneprog",
          f"[x,f,ef,o,l]=coneprog({fmt(fdir.reshape(-1, 1))},"
          f"secondordercone(eye(2),[0;0],[0;0],{-rad!r}));"
          " x=[x' f ef l.soc];",
          [[*xc, float(fdir @ xc), 1.0,
            float(np.linalg.norm(fdir))]], tol=1e-5)

    # --- problem-structure forms ---
    check("problem-fmincon",
          f"p=createOptimProblem('fmincon','objective',{quad},"
          f"'x0',{fmt(x0.reshape(-1, 1))},'Aineq',"
          f"{fmt(np.ones((1, n)))},'bineq',{ssum!r});"
          " [x,f,ef]=fmincon(p); x=[x' f ef];",
          [[*xs, fs, 1.0]], tol=1e-5)
    check("problem-fminunc",
          f"p=createOptimProblem('fminunc','objective',{quad},"
          f"'x0',{fmt(x0.reshape(-1, 1))});"
          " [x,f,ef]=fminunc(p); x=[x' ef];",
          [[*c, 1.0]], tol=1e-6)
    check("problem-lsqnonlin",
          f"p=createOptimProblem('lsqnonlin','objective',"
          f"@(x) [x(1)-{c1!r};x(2)-{c2!r}],'x0',[0;0]);"
          " [x,rn,r,ef]=lsqnonlin(p); x=[x' ef];",
          [[c1, c2, 1.0]], tol=1e-7)
    check("problem-intlinprog",
          f"p=createOptimProblem('intlinprog','f',"
          f"{fmt(fi.reshape(-1, 1))},'intcon',[1 2 3],'Aineq',"
          f"{fmt(Ai)},'bineq',{fmt(bi.reshape(-1, 1))},'lb',"
          f"{fmt(np.zeros((n, 1)))},'ub',"
          f"{fmt(np.full((n, 1), 3.0))});"
          " [x,f,ef]=intlinprog(p); x=[f ef];",
          [[best, 1.0]], tol=1e-7)
    check("problem-lsqlin",
          f"p=createOptimProblem('lsqlin','C',{fmt(Cm)},'d',"
          f"{fmt(dv.reshape(-1, 1))},'lb',"
          f"{fmt(lbv.reshape(-1, 1))},'ub',"
          f"{fmt(ub2.reshape(-1, 1))});"
          " [x,rn,r,ef]=lsqlin(p); x=[x' ef];",
          [[*rl.x, 1.0]], tol=1e-6)
    check("problem-create-solvers",
          "p=createOptimProblem('fminimax','objective',"
          "@(x) [(x-1)^2;(x+1)^2],'x0',0);"
          " [x,f,mx,ef]=fminimax(p); x=[x mx ef];",
          [[0.0, 1.0, 1.0]], tol=1e-6)
    check("problem-create-solvers",
          "p=createOptimProblem('fgoalattain','objective',"
          "@(x) [x;-x],'x0',0,'goal',[1;1],'weight',[1;1]);"
          " [x,f,g,ef]=fgoalattain(p); x=[x g ef];",
          [[0.0, 1.0, 1.0]], tol=1e-6)

    # --- fseminf (missing name): x <= a-(t-0.5)^2 for all t ---
    aval = float(rng.uniform(0.5, 1.5))
    cval = aval + rng.uniform(0.5, 1.5)
    seminf_src = (
        "function [c,ceq,K,s]=seminfcon314(x,s)\n"
        " c=[]; ceq=[];\n"
        " if isnan(s(1,1)), s=[0.01 0]; end\n"
        " t=0:s(1):1;\n"
        f" K=x-({aval!r}-(t-0.5).^2);\n"
        "end\n")
    check("fseminf",
          seminf_src
          + f"[x,f,ef,o,l]=fseminf(@(x) (x-{cval!r})^2,0,1,"
            "@seminfcon314); x=[x f ef];",
          [[aval - 0.25, (aval - 0.25 - cval) ** 2, 1.0]],
          tol=1e-5)
    check("fseminf-bounds",
          seminf_src
          + f"[x,f,ef]=fseminf(@(x) (x-{cval!r})^2,0,1,"
            f"@seminfcon314,[],[],[],[],{aval - 1!r},{aval + 1!r});"
            " x=[x ef];",
          [[aval - 0.25, 1.0]], tol=1e-5)

    # --- checkGradients (missing name) ---
    check("checkgradients",
          f"[v,e]=checkGradients({grad},{fmt(x0.reshape(-1, 1))});"
          " x=[v max(abs(e.Objective(:)))];",
          [[1.0, 0.0]], tol=1e-3)
    check("checkgradients-wrong",
          f"v=checkGradients(@(x) deal((x-{fmt(c.reshape(-1, 1))})'"
          f"*{fmt(Q)}*(x-{fmt(c.reshape(-1, 1))}),"
          f"{fmt(Q)}*(x-{fmt(c.reshape(-1, 1))})),"
          f"{fmt(x0.reshape(-1, 1))}); x=v;", [[0.0]])
    check("checkgradients-jacobian",
          f"v=checkGradients(@(x) deal([{aa!r}*(x(1)-{c1!r});"
          f"{bb!r}*(x(2)-{c2!r})],diag([{aa!r} {bb!r}])),[0.3;-0.2]);"
          " x=v;", [[1.0]])
    check("checkgradients-constraint",
          "function [c,ceq,gc,gceq]=con314(x)\n"
          " c=x(1)^2+x(2)^2-1; ceq=x(1)-x(2);\n"
          " gc=[2*x(1);2*x(2)]; gceq=[1;-1];\n"
          "end\n"
          "[v,e]=checkGradients(@con314,[0.3;0.4],"
          "'IsConstraint',true); x=[v max(abs(e.Inequality(:))) "
          "max(abs(e.Equality(:)))];",
          [[1.0, 1.0, 0.0, 0.0]], tol=1e-3)
    check("checkgradients-tolerance",
          f"v=checkGradients(@(x) deal((x-{fmt(c.reshape(-1, 1))})'"
          f"*{fmt(Q)}*(x-{fmt(c.reshape(-1, 1))}),"
          f"{fmt(Q)}*(x-{fmt(c.reshape(-1, 1))})),"
          f"{fmt(x0.reshape(-1, 1))},'Tolerance',0.9); x=v;",
          [[1.0]])
    check("checkgradients-lsqcurvefit",
          f"v=checkGradients(@(x,xd) deal(x(1)*exp(x(2)*xd),"
          f"[exp(x(2)*xd) x(1)*xd.*exp(x(2)*xd)]),"
          f"{{[{p1!r} {p2!r}] {fmt(tdat.reshape(-1, 1))}}}); x=v;",
          [[1.0]])

    # --- resetoptions (missing name) ---
    check("resetoptions",
          "o=resetoptions(optimoptions('fminunc',"
          "'StepTolerance',1e-9),'StepTolerance');"
          " x=o.StepTolerance;", [[1e-6]], tol=1e-9)
    check("resetoptions",
          "o=resetoptions(optimoptions('fmincon','Algorithm',"
          "'sqp','MaxIterations',20000),'MaxIterations');"
          " x=o.MaxIterations;", [[400.0]])
    check("resetoptions-cell",
          "o=resetoptions(optimoptions('fminunc',"
          "'StepTolerance',1e-9,'FunctionTolerance',1e-9),"
          "{'StepTolerance','FunctionTolerance'});"
          " x=[o.StepTolerance o.FunctionTolerance];",
          [[1e-6, 1e-6]], tol=1e-9)

# --- options defaults / forms (once; documented defaults) ---
for solver, algo in (("fmincon", "interior-point"),
                     ("fminunc", "quasi-newton"),
                     ("fsolve", "trust-region-dogleg"),
                     ("lsqnonlin", "trust-region-reflective"),
                     ("lsqcurvefit", "trust-region-reflective"),
                     ("linprog", "dual-simplex"),
                     ("quadprog", "interior-point-convex"),
                     ("fminimax", "sqp")):
    check_str("optimoptions-algorithm",
              f"o=optimoptions('{solver}'); x=o.Algorithm;", algo)
for solver in ("lsqlin", "fgoalattain", "coneprog", "fseminf"):
    check_pred("optimoptions-solvers",
               f"o=optimoptions('{solver}'); x=1;",
               lambda g: g[0, 0] == 1.0,
               f"optimoptions('{solver}') documented")
check("optimoptions-defaults",
      "o=optimoptions('fmincon'); x=[o.MaxIterations "
      "o.MaxFunctionEvaluations o.ConstraintTolerance "
      "o.OptimalityTolerance o.StepTolerance];",
      [[1000.0, 3000.0, 1e-6, 1e-6, 1e-10]], tol=1e-9)
check("optimoptions-defaults",
      "o=optimoptions('fminunc'); x=[o.MaxIterations "
      "o.StepTolerance o.FunctionTolerance o.OptimalityTolerance];",
      [[400.0, 1e-6, 1e-6, 1e-6]], tol=1e-9)
check("optimoptions-defaults",
      "o=optimoptions('lsqnonlin'); x=[o.MaxIterations "
      "o.StepTolerance o.FunctionTolerance];",
      [[400.0, 1e-6, 1e-6]], tol=1e-9)
check_str("optimoptions-display",
          "o=optimoptions('fmincon'); x=o.Display;", "final")
check_str("optimoptions-display",
          "o=optimoptions('fminunc'); x=o.Display;", "final")
check_str("optimoptions-display",
          "o=optimoptions('linprog'); x=o.Display;", "off")
check_str("optimoptions-fd",
          "o=optimoptions('fmincon','FiniteDifferenceType',"
          "'central'); x=o.FiniteDifferenceType;", "central")
check("optimoptions-handle",
      "o=optimoptions(@fmincon,'Display','off');"
      " x=o.MaxIterations;", [[1000.0]])
check("optimoptions-merge",
      "o=optimoptions('fminunc',optimoptions('fminunc',"
      "'StepTolerance',1e-9)); x=o.StepTolerance;",
      [[1e-9]], tol=1e-12)
check("optimset-defaults",
      "o=optimset('fminsearch'); x=[o.TolFun o.TolX];",
      [[1e-4, 1e-4]], tol=1e-12)
check("optimset-tolcon",
      "o=optimset('fmincon'); x=[o.TolFun o.TolX o.TolCon];",
      [[1e-6, 1e-10, 1e-6]], tol=1e-12)
check("optimget",
      "x=optimget(optimoptions('fminunc','StepTolerance',1e-9),"
      "'StepTolerance');", [[1e-9]], tol=1e-12)
check_str("optimget",
          "x=optimget(optimset('Display','iter'),'Display');",
          "iter")

# --- invalid inputs (once) ---
for src in [
        "x=fminunc(@(x) x^2,[0;0],optimoptions('fminunc',"
        "'Algorithm','bogus'));",
        "x=fmincon(@(x) x^2,0,[],[],[],[],[],[],[],"
        "optimoptions('fmincon','Algorithm','bogus'));",
        "x=linprog([1;1],[1 1 1],1);",
        "x=quadprog([2 0;0 2],[1;1;1]);",
        "x=intlinprog([1;1],[3],[1 1],1);",
        "x=intlinprog([1;1],[1.5],[1 1],1);",
        "x=lsqnonneg(eye(2),[1;1;1]);",
        "x=lsqlin(eye(2),[1;1],[1 1 1],1);",
        "x=fminbnd(@(x) x^2,2,-2);",
        "x=fzero(@(x) x-2,[0 1]);",
        "x=optimoptions('nosuchsolver');",
        "x=optimoptions('fminunc','NoSuchOption',1);",
        "x=optimset('nosuchsolver');",
        "x=optimget(optimset(),'NoSuchOption');",
        "x=checkGradients(@(x) deal(x^2,2*x),[0;0]);",
        "x=checkGradients(@(x) deal(x^2,2*x),0,'Tolerance',-1);",
        "x=checkGradients(@(x) deal(x^2,2*x),0,'Bogus',1);",
        "x=resetoptions(optimoptions('fminunc'),'NoSuchOption');",
        "x=fseminf(@(x) x^2,0,0,@(x,s) deal([],[],x,s));",
        "x=fseminf(@(x) x^2,0,1.5,@(x,s) deal([],[],x,s));",
        "x=fgoalattain(@(x) [x;-x],0,[1;1],[1;1;1]);",
        "x=fminimax(@(x) [x;-x],0,[],[],[],[],2,1);",
        "x=coneprog([1;0],secondordercone(eye(3),[0;0],[0;0],-1));",
        "x=createOptimProblem('nosuchsolver');",
]:
    check_err("invalid", src)

tot_bad = tot = 0
for sec in sorted(stats):
    bad, n = stats[sec]
    tot_bad += bad
    tot += n
    flag = "" if bad == 0 else "  <-- " + examples.get(sec, "")
    print(f"{sec:34s} {bad:4d} / {n:4d}{flag}")
print(f"TOTAL {tot_bad} / {tot}")
