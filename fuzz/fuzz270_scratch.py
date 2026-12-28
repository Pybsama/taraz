#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 270 Lane-2 scratch: optimization-family differential fuzz.

Seeds 270270/2718/42.  References: scipy.optimize (linprog/milp/
nnls/lsq_linear/minimize/least_squares/root/brentq/minimize_scalar),
brute-force enumeration (bintprog), closed forms, and MathWorks
contracts (default bounds, exitflags, shape preservation, options
defaults, documented argument forms).  Every expected value comes
from SciPy / enumeration / documented contract, never from Taraz.
Prints per-section cases/mismatches and first repro per class.
"""
import collections
import itertools
import math

import numpy as np
from scipy import optimize as so

import mr

SEEDS = [270270, 2718, 42]
counts = collections.Counter()
bad = collections.Counter()
repro = {}


def check(section, cls, ok, detail=""):
    counts[section] += 1
    if not ok:
        bad[cls] += 1
        repro.setdefault(cls, detail)


def lit(a):
    a = np.asarray(a, dtype=float)
    if a.size == 0:
        return "[]"
    if a.ndim == 0:
        return repr(float(a))
    if a.ndim == 1:
        a = a.reshape(1, -1)
    return "[" + ";".join(
        " ".join(repr(float(v)) for v in row) for row in a) + "]"


def col(v):
    return lit(np.asarray(v, dtype=float).reshape(-1, 1))


def run(src):
    """(ok, env-or-exception)"""
    try:
        return True, mr.run_source(src).env
    except Exception as e:  # noqa: BLE001
        return False, e


def gv(env, name):
    v = env[name]
    return np.asarray(v, dtype=float)


def scalar(env, name):
    return float(gv(env, name).ravel()[0])


INVENTORY = (
    "fminbnd fminsearch fzero fminunc fmincon linprog intlinprog "
    "quadprog coneprog secondordercone lsqnonlin lsqcurvefit fsolve "
    "fminimax fgoalattain fseminf lsqnonneg lsqlin optimset "
    "optimget optimoptions createOptimProblem optimproblem "
    "optimvar optimconstr optimvalues prob2struct infeasibility "
    "showbounds writeMPS optimtool patternsearch ga particleswarm "
    "simulannealbnd gamultiobj paretosearch surrogateopt MultiStart "
    "GlobalSearch gaoptimset saoptimset").split()

for name in INVENTORY:
    check("inventory", "D-missing", name in mr.BUILTINS, name)

# ---------------------------------------------------------------- linprog
for seed in SEEDS:
    rng = np.random.default_rng(seed)
    for trial in range(200):
        n = int(rng.integers(2, 6))
        m = int(rng.integers(0, 7))
        f = rng.normal(size=n)
        A = rng.normal(size=(m, n)) if m else np.empty((0, n))
        xfeas = rng.uniform(0, 2, n)
        b = A @ xfeas + rng.uniform(0, 2, m) if m else np.empty(0)
        mode = trial % 5
        Aeq = beq = None
        lb = np.zeros(n)
        ub = np.full(n, np.inf)
        if mode == 1:
            ub = rng.uniform(0.5, 3, n)
        elif mode == 2:
            lb = rng.uniform(-2, 0, n)
            ub = lb + rng.uniform(0.5, 3, n)
        elif mode == 3 and n >= 2:
            Aeq = rng.normal(size=(1, n))
            beq = Aeq @ xfeas
            ub = np.full(n, 5.0)
        elif mode == 4:  # infeasible: x1 <= -1 with lb 0
            A = np.vstack([A, np.eye(1, n, 0)])
            b = np.append(b, -1.0)
        ref = so.linprog(f, A_ub=A if len(A) else None,
                         b_ub=b if len(b) else None, A_eq=Aeq,
                         b_eq=beq,
                         bounds=list(zip(lb, ub)), method="highs")
        if mode == 0:
            # documented default lb = 0, ub = Inf: omit bounds
            src = (f"[x,fv,ef]=linprog({col(f)},{lit(A)},{col(b)});")
        else:
            src = (f"[x,fv,ef]=linprog({col(f)},{lit(A)},{col(b)},"
                   f"{lit(Aeq) if Aeq is not None else '[]'},"
                   f"{col(beq) if beq is not None else '[]'},"
                   f"{col(lb)},{col(ub)});")
        ok, env = run(src)
        if not ok:
            check("linprog", "D-linprog-error", False,
                  f"{src} -> {env}")
            continue
        ef = scalar(env, "ef")
        if ref.status == 0:
            x = gv(env, "x").ravel()
            good = (ef == 1 and len(x) == n
                    and abs(scalar(env, "fv") - ref.fun)
                    <= 1e-6 * (1 + abs(ref.fun))
                    and np.all(x >= lb - 1e-7)
                    and np.all(x <= ub + 1e-7)
                    and (not len(A) or np.all(A @ x <= b + 1e-7)))
            check("linprog", "D-linprog-value", good,
                  f"{src} ef={ef} fv={scalar(env,'fv')} ref={ref.fun}")
        elif ref.status == 2:
            check("linprog", "D-linprog-infeasible", ef == -2,
                  f"{src} ef={ef} ref infeasible")
        elif ref.status == 3:
            check("linprog", "D-linprog-unbounded", ef == -3,
                  f"{src} ef={ef} ref unbounded")
        else:
            check("linprog", "D-linprog-ref", True)

# --------------------------------------------------------------- quadprog
for seed in SEEDS:
    rng = np.random.default_rng(seed + 1)
    for trial in range(150):
        n = int(rng.integers(2, 5))
        M = rng.normal(size=(n, n))
        H = M @ M.T + 0.5 * np.eye(n)
        f = rng.normal(size=n)
        mode = trial % 4
        A = b = Aeq = beq = None
        lb = np.full(n, -np.inf)
        ub = np.full(n, np.inf)
        if mode == 1:
            lb = rng.uniform(-2, 0, n)
            ub = lb + rng.uniform(0.5, 3, n)
        elif mode == 2:
            A = rng.normal(size=(3, n))
            b = A @ rng.uniform(-1, 1, n) + rng.uniform(0, 1, 3)
            lb = np.full(n, -3.0)
            ub = np.full(n, 3.0)
        elif mode == 3:
            Aeq = rng.normal(size=(1, n))
            beq = np.array([rng.normal()])
        cons = []
        if A is not None:
            cons.append({"type": "ineq", "fun": lambda x, A=A, b=b: b - A @ x})
        if Aeq is not None:
            cons.append({"type": "eq",
                         "fun": lambda x, Aeq=Aeq, beq=beq: Aeq @ x - beq})
        ref = so.minimize(lambda x: 0.5 * x @ H @ x + f @ x,
                          np.zeros(n), jac=lambda x: H @ x + f,
                          bounds=list(zip(lb, ub)), constraints=cons,
                          method="SLSQP",
                          options={"ftol": 1e-14, "maxiter": 500})
        src = (f"[x,fv,ef]=quadprog({lit(H)},{col(f)},"
               f"{lit(A) if A is not None else '[]'},"
               f"{col(b) if b is not None else '[]'},"
               f"{lit(Aeq) if Aeq is not None else '[]'},"
               f"{col(beq) if beq is not None else '[]'},"
               f"{col(lb)},{col(ub)});")
        ok, env = run(src)
        if not ok:
            check("quadprog", "D-quadprog-error", False, f"{src} -> {env}")
            continue
        x = gv(env, "x").ravel()
        good = (scalar(env, "ef") == 1 and len(x) == n
                and abs(scalar(env, "fv") - ref.fun)
                <= 1e-6 * (1 + abs(ref.fun)))
        check("quadprog", "D-quadprog-value", good,
              f"{src} fv={scalar(env,'fv')} ref={ref.fun} ef={scalar(env,'ef')}")

# ------------------------------------------------------------- intlinprog
for seed in SEEDS:
    rng = np.random.default_rng(seed + 2)
    for trial in range(100):
        n = int(rng.integers(2, 5))
        m = int(rng.integers(1, 5))
        f = rng.normal(size=n)
        A = rng.normal(size=(m, n))
        b = A @ rng.uniform(0, 2, n) + rng.uniform(0, 2, m)
        lb = np.zeros(n)
        ub = rng.integers(2, 6, n).astype(float)
        intcon = list(range(1, n + 1)) if trial % 2 else [1]
        # exact reference: enumerate integer vars, LP for the rest
        # (scipy milp/HiGHS falsely reported one feasible case
        # infeasible in the first run; enumeration cannot)
        class Ref: pass
        ref = Ref(); ref.status = 2; ref.fun = None
        int_idx = [i - 1 for i in intcon]
        cont_idx = [i for i in range(n) if i not in int_idx]
        grids = [range(int(lb[i]), int(ub[i]) + 1) for i in int_idx]
        for combo in itertools.product(*grids):
            rhs = b - A[:, int_idx] @ np.array(combo, dtype=float)
            base = float(f[int_idx] @ np.array(combo, dtype=float))
            if cont_idx:
                lp = so.linprog(f[cont_idx],
                                A_ub=A[:, cont_idx], b_ub=rhs,
                                bounds=list(zip(lb[cont_idx],
                                                ub[cont_idx])),
                                method="highs")
                if lp.status != 0:
                    continue
                val = base + lp.fun
            else:
                if np.any(rhs < -1e-12):
                    continue
                val = base
            if ref.fun is None or val < ref.fun:
                ref.fun = val; ref.status = 0
        src = (f"[x,fv,ef]=intlinprog({col(f)},{lit(intcon)},"
               f"{lit(A)},{col(b)},[],[],{col(lb)},{col(ub)});")
        ok, env = run(src)
        if not ok:
            check("intlinprog", "D-intlinprog-error", False,
                  f"{src} -> {env}")
            continue
        if ref.status == 0:
            x = gv(env, "x").ravel()
            good = (scalar(env, "ef") == 1
                    and abs(scalar(env, "fv") - ref.fun)
                    <= 1e-6 * (1 + abs(ref.fun))
                    and np.allclose(x[[i - 1 for i in intcon]],
                                    np.round(x[[i - 1 for i in intcon]]),
                                    atol=1e-6))
            check("intlinprog", "D-intlinprog-value", good,
                  f"{src} fv={scalar(env,'fv')} ref={ref.fun}")
        else:
            check("intlinprog", "D-intlinprog-infeasible",
                  scalar(env, "ef") == -2, f"{src} ef={scalar(env,'ef')}")

# --------------------------------------------------------------- bintprog
for seed in SEEDS:
    rng = np.random.default_rng(seed + 3)
    for trial in range(50):
        n = int(rng.integers(3, 9))
        f = rng.normal(size=n)
        A = rng.normal(size=(3, n))
        b = A @ (rng.random(n) > 0.5) + rng.uniform(0, 1, 3)
        best = min((f @ np.array(v) for v in itertools.product([0, 1], repeat=n)
                    if np.all(A @ np.array(v) <= b + 1e-12)),
                   default=None)
        src = f"[x,fv,ef]=bintprog({col(f)},{lit(A)},{col(b)});"
        ok, env = run(src)
        if not ok:
            check("bintprog", "D-bintprog-error", False, f"{src} -> {env}")
            continue
        if best is None:
            check("bintprog", "D-bintprog-infeasible",
                  scalar(env, "ef") == -2, src)
        else:
            check("bintprog", "D-bintprog-value",
                  scalar(env, "ef") == 1
                  and abs(scalar(env, "fv") - best) < 1e-8,
                  f"{src} fv={scalar(env,'fv')} ref={best}")

# -------------------------------------------------------------- lsqnonneg
for seed in SEEDS:
    rng = np.random.default_rng(seed + 4)
    for trial in range(100):
        m = int(rng.integers(2, 9))
        n = int(rng.integers(1, 7))
        C = rng.normal(size=(m, n))
        d = rng.normal(size=m)
        xref, rnorm = so.nnls(C, d)
        src = f"[x,rn,r,ef]=lsqnonneg({lit(C)},{col(d)});"
        ok, env = run(src)
        if not ok:
            check("lsqnonneg", "D-lsqnonneg-error", False, f"{src} -> {env}")
            continue
        x = gv(env, "x").ravel()
        # MathWorks resnorm = ||C x - d||^2 (squared), scipy rnorm not
        good = (len(x) == n and np.all(x >= -1e-10)
                and abs(scalar(env, "rn") - rnorm ** 2)
                <= 1e-8 * (1 + rnorm ** 2)
                and np.allclose(x, xref, atol=1e-7))
        check("lsqnonneg", "D-lsqnonneg-value", good,
              f"{src} rn={scalar(env,'rn')} ref={rnorm**2} x={x} xref={xref}")

# ----------------------------------------------------------------- lsqlin
for seed in SEEDS:
    rng = np.random.default_rng(seed + 5)
    for trial in range(100):
        m = int(rng.integers(3, 9))
        n = int(rng.integers(2, 5))
        C = rng.normal(size=(m, n))
        d = rng.normal(size=m)
        mode = trial % 3
        A = b = Aeq = beq = None
        lb = np.full(n, -np.inf)
        ub = np.full(n, np.inf)
        cons = []
        if mode == 0:
            lb = rng.uniform(-2, 0, n)
            ub = lb + rng.uniform(0.5, 3, n)
        elif mode == 1:
            A = rng.normal(size=(3, n))
            b = A @ rng.uniform(-1, 1, n) + rng.uniform(0, 1, 3)
            cons.append({"type": "ineq",
                         "fun": lambda x, A=A, b=b: b - A @ x})
        else:
            Aeq = rng.normal(size=(1, n))
            beq = np.array([rng.normal()])
            cons.append({"type": "eq",
                         "fun": lambda x, Aeq=Aeq, beq=beq: Aeq @ x - beq})
        ref = so.minimize(lambda x: 0.5 * np.sum((C @ x - d) ** 2),
                          np.zeros(n),
                          jac=lambda x: C.T @ (C @ x - d),
                          bounds=list(zip(lb, ub)), constraints=cons,
                          method="SLSQP",
                          options={"ftol": 1e-15, "maxiter": 500})
        src = (f"[x,rn,r,ef]=lsqlin({lit(C)},{col(d)},"
               f"{lit(A) if A is not None else '[]'},"
               f"{col(b) if b is not None else '[]'},"
               f"{lit(Aeq) if Aeq is not None else '[]'},"
               f"{col(beq) if beq is not None else '[]'},"
               f"{col(lb)},{col(ub)});")
        ok, env = run(src)
        if not ok:
            check("lsqlin", "D-lsqlin-error", False, f"{src} -> {env}")
            continue
        good = (scalar(env, "ef") == 1
                and abs(scalar(env, "rn") - 2 * ref.fun)
                <= 1e-6 * (1 + 2 * ref.fun))
        check("lsqlin", "D-lsqlin-value", good,
              f"{src} rn={scalar(env,'rn')} ref={2*ref.fun} ef={scalar(env,'ef')}")

# ---------------------------------------------------------------- fminunc
for seed in SEEDS:
    rng = np.random.default_rng(seed + 6)
    for trial in range(100):
        n = int(rng.integers(1, 5))
        M = rng.normal(size=(n, n))
        H = M @ M.T + 0.3 * np.eye(n)
        c = rng.normal(size=n)          # minimizer
        x0 = c + rng.normal(size=n)
        # objective (x-c)' H (x-c) written with literal H, c via sum
        terms = "+".join(
            f"{H[i,j]!r}*(x({i+1})-{c[i]!r})*(x({j+1})-{c[j]!r})"
            for i in range(n) for j in range(n))
        src = f"[x,fv,ef]=fminunc(@(x) {terms},{col(x0)});"
        ok, env = run(src)
        if not ok:
            check("fminunc", "D-fminunc-error", False, f"{src} -> {env}")
            continue
        x = gv(env, "x").ravel()
        good = (len(x) == n and np.allclose(x, c, atol=1e-5)
                and abs(scalar(env, "fv")) < 1e-10)
        check("fminunc", "D-fminunc-value", good,
              f"n={n} x={x} c={c} fv={scalar(env,'fv')} ef={scalar(env,'ef')}")

# ---------------------------------------------------------------- fmincon
for seed in SEEDS:
    rng = np.random.default_rng(seed + 7)
    for trial in range(100):
        n = int(rng.integers(2, 4))
        c = rng.uniform(-2, 2, n)
        mode = trial % 4
        A = b = Aeq = beq = None
        lb = np.full(n, -np.inf)
        ub = np.full(n, np.inf)
        cons = []
        if mode == 0:
            lb = c - rng.uniform(0, 1, n)
            ub = c + rng.uniform(0, 1, n)
            if trial % 8 == 0:
                lb[0] = c[0] + 0.5     # bound active
                ub[0] = c[0] + 2.0
        elif mode == 1:
            A = rng.normal(size=(2, n))
            b = A @ c - rng.uniform(0, 0.5, 2)   # may cut optimum
            cons.append({"type": "ineq",
                         "fun": lambda x, A=A, b=b: b - A @ x})
        elif mode == 2:
            Aeq = rng.normal(size=(1, n))
            beq = Aeq @ c + np.array([rng.uniform(-0.5, 0.5)])
            cons.append({"type": "eq",
                         "fun": lambda x, Aeq=Aeq, beq=beq: Aeq @ x - beq})
        else:
            lb = np.full(n, -3.0)
            ub = np.full(n, 3.0)
        x0 = np.clip(c + rng.normal(size=n),
                     np.where(np.isfinite(lb), lb, -3),
                     np.where(np.isfinite(ub), ub, 3))
        ref = so.minimize(lambda x: np.sum((x - c) ** 2), x0,
                          jac=lambda x: 2 * (x - c),
                          bounds=list(zip(lb, ub)), constraints=cons,
                          method="SLSQP",
                          options={"ftol": 1e-15, "maxiter": 500})
        obj = "+".join(f"(x({i+1})-{c[i]!r})^2" for i in range(n))
        src = (f"[x,fv,ef]=fmincon(@(x) {obj},{col(x0)},"
               f"{lit(A) if A is not None else '[]'},"
               f"{col(b) if b is not None else '[]'},"
               f"{lit(Aeq) if Aeq is not None else '[]'},"
               f"{col(beq) if beq is not None else '[]'},"
               f"{col(lb)},{col(ub)});")
        ok, env = run(src)
        if not ok:
            check("fmincon", "D-fmincon-error", False, f"{src} -> {env}")
            continue
        good = abs(scalar(env, "fv") - ref.fun) <= 1e-6 * (1 + ref.fun)
        check("fmincon", "D-fmincon-value", good,
              f"{src} fv={scalar(env,'fv')} ref={ref.fun} ef={scalar(env,'ef')}")

# ---------------------------------------------------- fminsearch/fminbnd
for seed in SEEDS:
    rng = np.random.default_rng(seed + 8)
    for trial in range(50):
        n = int(rng.integers(1, 4))
        c = rng.uniform(-3, 3, n)
        x0 = c + rng.uniform(-2, 2, n)
        obj = "+".join(f"(x({i+1})-{c[i]!r})^2" for i in range(n))
        src = f"[x,fv,ef]=fminsearch(@(x) {obj},{col(x0)});"
        ok, env = run(src)
        if not ok:
            check("fminsearch", "D-fminsearch-error", False,
                  f"{src} -> {env}")
        else:
            x = gv(env, "x").ravel()
            check("fminsearch", "D-fminsearch-value",
                  np.allclose(x, c, atol=1e-3)
                  and scalar(env, "fv") < 1e-6,
                  f"x={x} c={c} fv={scalar(env,'fv')}")
    for trial in range(50):
        c = rng.uniform(-5, 5)
        a, bb = c - rng.uniform(0.1, 5), c + rng.uniform(0.1, 5)
        if trial % 5 == 4:
            a, bb = c + 1, c + 3       # minimizer at left endpoint
        src = f"[x,fv,ef]=fminbnd(@(x) (x-{c!r})^2,{a!r},{bb!r});"
        ok, env = run(src)
        ref = so.minimize_scalar(lambda t: (t - c) ** 2,
                                 bounds=(a, bb), method="bounded",
                                 options={"xatol": 1e-14})
        if not ok:
            check("fminbnd", "D-fminbnd-error", False, f"{src} -> {env}")
        else:
            # documented default TolX = 1e-4
            check("fminbnd", "D-fminbnd-value",
                  abs(scalar(env, "x") - ref.x) < 5e-4,
                  f"{src} x={scalar(env,'x')} ref={ref.x}")
    for trial in range(50):
        c = rng.uniform(-5, 5)
        k = rng.uniform(0.5, 3)
        src = f"[x,fv,ef]=fzero(@(x) {k!r}*(x-{c!r}),{c + rng.uniform(-3,3)!r});"
        ok, env = run(src)
        if not ok:
            check("fzero", "D-fzero-error", False, f"{src} -> {env}")
        else:
            check("fzero", "D-fzero-value",
                  abs(scalar(env, "x") - c) < 1e-10
                  and scalar(env, "ef") == 1,
                  f"{src} x={scalar(env,'x')} c={c}")

# ----------------------------------------------------------------- fsolve
for seed in SEEDS:
    rng = np.random.default_rng(seed + 9)
    for trial in range(70):
        n = int(rng.integers(1, 4))
        c = rng.uniform(-2, 2, n)
        M = rng.normal(size=(n, n)) + n * np.eye(n)
        # F(x) = M (x-c) + 0.1 (x-c).^2 componentwise; root at c
        rows = []
        for i in range(n):
            lin = "+".join(f"{M[i,j]!r}*(x({j+1})-{c[j]!r})"
                           for j in range(n))
            rows.append(f"{lin}+0.1*(x({i+1})-{c[i]!r})^2")
        x0 = c + rng.uniform(-0.5, 0.5, n)
        src = (f"[x,fv,ef]=fsolve(@(x) [{';'.join(rows)}],"
               f"{col(x0)});")
        ok, env = run(src)
        if not ok:
            check("fsolve", "D-fsolve-error", False, f"{src} -> {env}")
            continue
        x = gv(env, "x").ravel()
        resid = M @ (x - c) + 0.1 * (x - c) ** 2
        check("fsolve", "D-fsolve-value",
              np.max(np.abs(resid)) < 1e-5 and scalar(env, "ef") > 0,
              f"x={x} c={c} resid={resid} ef={scalar(env,'ef')}")

# -------------------------------------------------------------- lsqnonlin
for seed in SEEDS:
    rng = np.random.default_rng(seed + 10)
    for trial in range(70):
        n = int(rng.integers(1, 4))
        m = n + int(rng.integers(0, 4))
        c = rng.uniform(-2, 2, n)
        M = rng.normal(size=(m, n))
        d = rng.normal(size=m) * 0.1
        rows = []
        for i in range(m):
            rows.append("+".join(f"{M[i,j]!r}*(x({j+1})-{c[j]!r})"
                                 for j in range(n)) + f"-{d[i]!r}")
        lb = np.full(n, -np.inf)
        ub = np.full(n, np.inf)
        if trial % 3 == 2:
            lb = c - rng.uniform(0, 0.5, n)
            ub = c + rng.uniform(0, 0.5, n)
        ref = so.least_squares(lambda x: M @ (x - c) - d, c.copy(),
                               bounds=(lb, ub), xtol=1e-15, ftol=1e-15,
                               gtol=1e-15)
        src = (f"[x,rn,r,ef]=lsqnonlin(@(x) [{';'.join(rows)}],"
               f"{col(c)},{col(lb)},{col(ub)});")
        ok, env = run(src)
        if not ok:
            check("lsqnonlin", "D-lsqnonlin-error", False, f"{src} -> {env}")
            continue
        check("lsqnonlin", "D-lsqnonlin-value",
              abs(scalar(env, "rn") - 2 * ref.cost)
              <= 1e-7 * (1 + 2 * ref.cost),
              f"rn={scalar(env,'rn')} ref={2*ref.cost} ef={scalar(env,'ef')}")

# ------------------------------------------------------------ lsqcurvefit
for seed in SEEDS:
    rng = np.random.default_rng(seed + 11)
    for trial in range(40):
        a, bb = rng.uniform(0.5, 3), rng.uniform(-1, 1)
        xd = np.linspace(0, 2, 12)
        yd = a * np.exp(bb * xd) + rng.normal(scale=0.01, size=12)
        ref = so.curve_fit(lambda t, p, q: p * np.exp(q * t), xd, yd,
                           p0=[1, 0])[0]
        src = (f"[x,rn]=lsqcurvefit(@(x,xd) x(1)*exp(x(2)*xd),"
               f"[1;0],{lit(xd)},{lit(yd)});")
        ok, env = run(src)
        if not ok:
            check("lsqcurvefit", "D-lsqcurvefit-error", False,
                  f"{src} -> {env}")
            continue
        x = gv(env, "x").ravel()
        check("lsqcurvefit", "D-lsqcurvefit-value",
              np.allclose(x, ref, atol=1e-5),
              f"x={x} ref={ref}")

# --------------------------------------------------------------- fminimax
for seed in SEEDS:
    rng = np.random.default_rng(seed + 12)
    for trial in range(40):
        c1 = rng.uniform(-2, 2, 2)
        c2 = rng.uniform(-2, 2, 2)
        # min max(|x-c1|^2, |x-c2|^2): optimum midpoint, value |c1-c2|^2/4
        src = ("[x,fv,mx,ef]=fminimax(@(x) ["
               f"(x(1)-{c1[0]!r})^2+(x(2)-{c1[1]!r})^2;"
               f"(x(1)-{c2[0]!r})^2+(x(2)-{c2[1]!r})^2],[0;0]);")
        ok, env = run(src)
        if not ok:
            check("fminimax", "D-fminimax-error", False, f"{src} -> {env}")
            continue
        want = float(np.sum((c1 - c2) ** 2)) / 4
        check("fminimax", "D-fminimax-value",
              abs(scalar(env, "mx") - want) < 1e-6 * (1 + want),
              f"mx={scalar(env,'mx')} want={want}")

# ------------------------------------------- global / stochastic solvers
for seed in SEEDS:
    rng = np.random.default_rng(seed + 13)
    for trial in range(10):
        c = rng.uniform(-3, 3, 2)
        obj = f"(x(1)-{c[0]!r})^2+(x(2)-{c[1]!r})^2"
        src = (f"[x,fv,ef]=patternsearch(@(x) {obj},[0;0],[],[],[],[],"
               f"[-5;-5],[5;5]);")
        ok, env = run(src)
        if not ok:
            check("patternsearch", "D-patternsearch-error", False,
                  f"{src} -> {env}")
        else:
            check("patternsearch", "D-patternsearch-value",
                  scalar(env, "fv") < 1e-6, f"fv={scalar(env,'fv')} c={c}")
    for trial in range(6):
        c = rng.uniform(-3, 3, 2)
        obj = f"(x(1)-{c[0]!r})^2+(x(2)-{c[1]!r})^2"
        for name, src in (
            ("ga", f"rng(7);[x,fv,ef]=ga(@(x) {obj},2,[],[],[],[],"
                   f"[-5 -5],[5 5]);"),
            ("particleswarm",
             f"[x,fv,ef]=particleswarm(@(x) {obj},2,[-5 -5],[5 5]);"),
            ("simulannealbnd",
             f"rng(7);[x,fv,ef]=simulannealbnd(@(x) {obj},[0 0],"
             f"[-5 -5],[5 5]);"),
        ):
            ok, env = run(src)
            if not ok:
                check(name, f"D-{name}-error", False, f"{src} -> {env}")
            else:
                x = gv(env, "x").ravel()
                check(name, f"D-{name}-value",
                      np.all(np.abs(x) <= 5 + 1e-9)
                      and scalar(env, "fv") < 0.05,
                      f"x={x} fv={scalar(env,'fv')} c={c}")
    for trial in range(4):
        src = ("rng(7);[x,fv,ef]=gamultiobj(@(x) [x(1)^2,(x(1)-2)^2],"
               "1,[],[],[],[],-5,5);")
        ok, env = run(src)
        if not ok:
            check("gamultiobj", "D-gamultiobj-error", False,
                  f"{src} -> {env}")
        else:
            x = gv(env, "x")
            fv = gv(env, "fv")
            # Pareto set of (t^2,(t-2)^2) is t in [0,2]
            check("gamultiobj", "D-gamultiobj-value",
                  x.shape[0] >= 2 and fv.shape == (x.shape[0], 2)
                  and np.all(x >= -0.2) and np.all(x <= 2.2),
                  f"x range {x.min()}..{x.max()} shape {x.shape}")

# ------------------------------------------------------- documented forms
FORMS = [
    # (section, class, src, predicate-name) -- predicate in FORM_OK
    ("forms", "D-shape-row-x0",
     "[x,fv]=fminunc(@(x)(x(1)-1)^2+(x(2)-2)^2,[0 0]);",
     "shape_row"),
    ("forms", "D-shape-row-x0",
     "[x,fv]=fminsearch(@(x)(x(1)-1)^2+(x(2)-2)^2,[0 0]);",
     "shape_row"),
    ("forms", "D-shape-row-x0",
     "[x,fv]=fsolve(@(x)[x(1)-1;x(2)-2],[0 0]);", "shape_row"),
    ("forms", "D-shape-row-x0",
     "[x,rn]=lsqnonlin(@(x)[x(1)-1;x(2)-2],[0 0]);", "shape_row"),
    ("forms", "D-shape-row-x0",
     "[x,fv]=fmincon(@(x)(x(1)-1)^2,[0 0],[],[],[],[],[-5 -5],[5 5]);",
     "shape_row"),
    ("forms", "D-linprog-row-f",
     "[x,fv,ef]=linprog([-1 -1],[1 1],1,[],[],[0 0],[1 1]);",
     "linprog_row"),
    ("forms", "D-linprog-scalar-bounds",
     "[x,fv,ef]=linprog([-1;-2],[],[],[],[],0,1);", "fv_m3"),
    ("forms", "D-quadprog-default-lb",
     "[x,fv,ef]=quadprog(2,2);", "quad_default"),   # min x^2+2x -> -1
    ("forms", "D-quadprog-infeasible",
     "[x,fv,ef]=quadprog(2,0,1,-1,[],[],0,[]);", "ef_m2"),
    ("forms", "D-quadprog-unbounded",
     "[x,fv,ef]=quadprog(0,-1);", "ef_m3"),
    ("forms", "D-lsqlin-infeasible",
     "[x,rn,r,ef]=lsqlin(1,0,1,-1,[],[],0,[]);", "ef_m2"),
    ("forms", "D-intlinprog-default-lb",
     "[x,fv,ef]=intlinprog([-1],1,[],[],[],[],[],[]);", "ef_m3"),
    ("forms", "D-fzero-bracket",
     "[x,fv,ef]=fzero(@(x) x^2-2,[0 2]);", "sqrt2"),
    ("forms", "D-fzero-nosign",
     "[x,fv,ef]=fzero(@(x) x^2+1,[0 2]);", "error"),
    ("forms", "D-fzero-endpoint-root",
     "[x,fv,ef]=fzero(@(x) x,[0 2]);", "x_zero"),
    ("forms", "D-fminbnd-reversed",
     "[x,fv,ef]=fminbnd(@(x) x^2,2,-2);", "error"),
    ("forms", "D-fminunc-gradfun",
     "[x,fv,ef,o,g]=fminunc(@(x) deal((x(1)-1)^2,2*(x(1)-1)),0,"
     "optimoptions('fminunc','SpecifyObjectiveGradient',true));",
     "gradfun"),
    ("forms", "D-fmincon-nonlcon",
     "[x,fv,ef]=fmincon(@(x)(x(1)-2)^2+(x(2)-2)^2,[0;0],[],[],[],[],"
     "[],[],@(x) deal(x(1)^2+x(2)^2-1,[]));", "nonlcon"),
    ("forms", "D-fmincon-lambda",
     "[x,fv,ef,o,lam]=fmincon(@(x)(x(1)+1)^2,0,[],[],[],[],0,[]);",
     "lambda_lower"),
    ("forms", "D-linprog-lambda",
     "[x,fv,ef,o,lam]=linprog(1,[],[],[],[],0,[]);", "lambda_lower1"),
    ("forms", "D-linprog-problem-struct",
     "p=struct('f',[-1;-1],'Aineq',[1 1],'bineq',1,'Aeq',[],'beq',[],"
     "'lb',[0;0],'ub',[],'solver','linprog');[x,fv,ef]=linprog(p);",
     "fv_m1"),
    ("forms", "D-quadprog-problem-struct",
     "p=struct('H',2,'f',2,'Aineq',[],'bineq',[],'Aeq',[],'beq',[],"
     "'lb',[],'ub',[],'x0',[],'solver','quadprog');[x,fv,ef]=quadprog(p);",
     "quad_default"),
    ("forms", "D-options-optimset-solver",
     "o=optimset('fminbnd');x=o.TolX;", "tolx_1e4"),
    ("forms", "D-options-optimset-solver",
     "o=optimset('fzero');x=o.TolX;", "tolx_eps"),
    ("forms", "D-options-optimset-solver",
     "o=optimset('fminsearch');x=o.TolFun;", "tolx_1e4"),
    ("forms", "D-options-optimset-fminunc",
     "o=optimset('fminunc');x=o.TolFun;", "tolx_1e6"),
    ("forms", "D-options-optimset-case",
     "o=optimset('tolx',1e-9);x=o.TolX;", "tolx_1e9"),
    ("forms", "D-options-optimset-unknown",
     "o=optimset('NoSuchOption',1);x=1;", "error"),
    ("forms", "D-options-optimoptions-defaults",
     "o=optimoptions('fminunc');x=o.StepTolerance;", "tolx_1e6"),
    ("forms", "D-options-optimoptions-defaults",
     "o=optimoptions('linprog');x=o.Algorithm;", "algo_str"),
    ("forms", "D-options-optimoptions-unknown-solver",
     "o=optimoptions('nosuchsolver');x=1;", "error"),
    ("forms", "D-options-namevalue-fminunc",
     "[x,fv]=fminunc(@(x)(x-1)^2,0,'MaxIter',50);", "x_one"),
    ("forms", "D-fminsearch-maxiter0",
     "[x,fv,ef]=fminsearch(@(x)100*(x(2)-x(1)^2)^2+(1-x(1))^2,"
     "[-1;1],optimset('MaxIter',1));",
     "ef_zero"),
    ("forms", "D-ga-intcon",
     "rng(7);[x,fv,ef]=ga(@(x)(x(1)-1.4)^2,1,[],[],[],[],0,5,[],1);",
     "ga_int"),
    ("forms", "D-lsqnonneg-lambda",
     "[x,rn,r,ef,o,lam]=lsqnonneg(eye(2),[3;-1]);", "nnls_lambda"),
    ("forms", "D-fsolve-overdetermined",
     "[x,fv,ef]=fsolve(@(x)[x-1;x-3],0);", "fsolve_over"),
    ("forms", "D-lsqcurvefit-bounds",
     "[x,rn]=lsqcurvefit(@(x,xd) x*xd,0,[1 2 3],[2 4 6],0,1);",
     "x_one"),
    ("forms", "D-patternsearch-infeasible-x0",
     "[x,fv,ef]=patternsearch(@(x) x^2,10,[],[],[],[],-5,5);",
     "error"),
]

FORM_OK = {
    "shape_row": lambda env: gv(env, "x").shape == (1, 2),
    "linprog_row": lambda env: abs(scalar(env, "fv") + 1) < 1e-9,
    "fv_m3": lambda env: abs(scalar(env, "fv") + 3) < 1e-9,
    "fv_m1": lambda env: abs(scalar(env, "fv") + 1) < 1e-9,
    "quad_default": lambda env: abs(scalar(env, "x") + 1) < 1e-8,
    "ef_m2": lambda env: scalar(env, "ef") == -2,
    "ef_m3": lambda env: scalar(env, "ef") == -3,
    "sqrt2": lambda env: abs(scalar(env, "x") - math.sqrt(2)) < 1e-12,
    "x_zero": lambda env: scalar(env, "x") == 0,
    "gradfun": lambda env: abs(scalar(env, "x") - 1) < 1e-6,
    "nonlcon": lambda env: abs(scalar(env, "fv")
                                - 2 * (2 - 1 / math.sqrt(2)) ** 2) < 1e-6,
    "lambda_lower": lambda env: abs(
        float(np.asarray(env["lam"].data[0][0]["lower"],
                         dtype=float).ravel()[0]) - 2) < 1e-6,
    "lambda_lower1": lambda env: abs(
        float(np.asarray(env["lam"].data[0][0]["lower"],
                         dtype=float).ravel()[0]) - 1) < 1e-6,
    "tolx_1e4": lambda env: scalar(env, "x") == 1e-4,
    "tolx_eps": lambda env: scalar(env, "x") == np.finfo(float).eps,
    "tolx_1e6": lambda env: scalar(env, "x") == 1e-6,
    "tolx_1e9": lambda env: scalar(env, "x") == 1e-9,
    "algo_str": lambda env: isinstance(env["x"], str) and bool(env["x"]),
    "x_one": lambda env: abs(scalar(env, "x") - 1) < 1e-4,
    "ef_zero": lambda env: scalar(env, "ef") == 0,
    "ga_int": lambda env: abs(scalar(env, "x") - 1) < 1e-9,
    "nnls_lambda": lambda env: np.allclose(
        np.asarray(env["lam"], dtype=float).ravel(), [0, 1], atol=1e-9),
    "fsolve_over": lambda env: abs(scalar(env, "x") - 2) < 1e-8,
    "error_or_efneg": lambda env: scalar(env, "ef") < 0,
}

for section, cls, src, pred in FORMS:
    ok, env = run(src)
    if pred == "error":
        check(section, cls, not ok, f"{src} -> ok")
    elif not ok:
        check(section, cls, False, f"{src} -> {env}")
    else:
        try:
            good = bool(FORM_OK[pred](env))
        except Exception as e:  # noqa: BLE001
            good = False
            env = e
        check(section, cls, good, f"{src} pred={pred} env={env if not good else ''}")

total = sum(counts.values())
print(f"TOTAL cases={total} mismatches={sum(bad.values())}")
for section in sorted(counts):
    print(f"  {section}: {counts[section]}")
for cls in sorted(bad, key=lambda c: -bad[c]):
    print(f"BAD {cls}: {bad[cls]}  e.g. {repro[cls][:300]}")
