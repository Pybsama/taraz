#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 206 (Lane 2): optimisation-solver family differential
fuzz -- fzero, fminbnd, fminsearch, fsolve (the four core
solvers; fmincon/lsq* are separate families, not fuzzed here).

Reference: analytic roots/minima/solutions of the generated
families, cross-checked against SciPy (brentq / minimize_scalar
/ minimize Nelder-Mead / fsolve) where the analytic value is not
the whole story, and the documented MathWorks contract around
them (exitflags, output-struct fields, problem-struct syntax,
FunValCheck, matrix arguments).  MATLAB is judged over SciPy
where they differ:

  - fzero with a scalar guess that finds no sign change returns
    x = NaN, fval = NaN -- exitflag -3 (NaN/Inf encountered in
    the interval search), -4 (complex encountered), -6 (no sign
    change detected, e.g. a constant function); -5 when it
    converges to a singular point.  A bracket whose endpoint
    values do not differ in sign is an error, as is a NaN/Inf/
    complex value at the starting guess itself.
  - fzero output has intervaliterations (0 for a bracket).
  - fminbnd with x1 > x2 returns x = [], fval = [],
    exitflag = -2 (bounds inconsistent), not an error.
  - fsolve x0 is a real vector OR array; fun is passed x in
    x0's shape and may return a matrix F; x keeps x0's shape,
    fval keeps F's shape, jacobian is numel(F)-by-numel(x0).
    Its algorithm here is Levenberg-Marquardt, whose output
    struct carries stepsize.
  - x = solver(problem) with problem.objective / .x0 (fminbnd:
    .x1/.x2) / .options / .solver is documented syntax for all
    four; optimset(@fminsearch) (handle form) and
    optimset('lsqnonneg') are documented too.
  - FunValCheck 'on' errors on complex/NaN objective values,
    but NOT on Inf for fzero/fminbnd/fminsearch (they handle
    Inf); fsolve does error on Inf.
  - MaxIter/MaxFunEvals are positive integers; Inf/NaN/
    fractional values are an error, never a crash.

Excluded as unverified: fminbnd x1 == x2; fzero reversed
bracket [b a]; exact iteration/funcCount values and message
text; NaN objective with FunValCheck off (fval Inf vs NaN);
fsolve rectangular-system exitflag semantics (values only);
fminsearch/fminbnd Display text; single/int classes;
OutputFcn/PlotFcns (absent from Taraz options entirely).
"""
import math
import random
import sys
from collections import Counter

import numpy as np
from scipy import optimize as sp_opt

import mr

MISM = []
CLASS_N = Counter()


def fmt(v):
    if isinstance(v, float):
        if math.isnan(v):
            return "NaN"
        if math.isinf(v):
            return "Inf" if v > 0 else "-Inf"
        return repr(v)
    return repr(v)


def vec_src(vals, col=False):
    body = ";".join(fmt(float(v)) for v in vals) if col else \
        " ".join(fmt(float(v)) for v in vals)
    return "[" + body + "]"


def mat_src(arr):
    rows = [" ".join(fmt(float(v)) for v in row)
            for row in np.atleast_2d(np.asarray(arr, float))]
    return "[" + ";".join(rows) + "]"


def check(cls, src, validator):
    """validator: 'error' or fn(env) -> None (ok) / why-string."""
    CLASS_N[cls] += 1
    try:
        env = mr.run_source(src).env
    except mr.EvalError as e:
        if validator != "error":
            MISM.append((cls, src, f"EvalError: {e}"))
        return
    except Exception as e:
        MISM.append((cls, src, f"CRASH {type(e).__name__}: {e}"))
        return
    if validator == "error":
        MISM.append((cls, src, "no error"))
        return
    why = validator(env)
    if why:
        MISM.append((cls, src, why))


def runiform(rng, lo, hi, shape):
    return np.array([rng.uniform(lo, hi)
                     for _ in range(int(np.prod(shape)))]).reshape(shape)


def scalar(env, name):
    v = env.get(name)
    if not isinstance(v, np.ndarray) or v.size != 1:
        return None
    return float(v.ravel()[0])


def near_x(root, tol, flag=1):
    def val(env):
        x, e = scalar(env, "x"), scalar(env, "e")
        if x is None or abs(x - root) > tol:
            return f"x={x} != {root} (tol {tol:g})"
        if flag is not None and e != flag:
            return f"exitflag={e} != {flag}"
        return None
    return val


# ------------------------------------------------------------ fzero
def gen_fzero_value(rng):
    kind = rng.choice(["cubic", "cubic", "sin", "exp", "extra",
                       "bracket", "tolx"])
    r = rng.uniform(-5, 5)
    if kind in ("cubic", "bracket", "extra", "tolx"):
        a = rng.uniform(0.5, 3) * rng.choice([-1, 1])
        b = rng.uniform(0, 1) * (1 if a > 0 else -1)
        # monotonic: a*(x-r) + b*(x-r)^3, root r (sign of a flips
        # the slope, root unchanged); scipy brentq cross-check
        f = lambda t: a * (t - r) + b * (t - r) ** 3
        lo, hi = r - rng.uniform(0.5, 3), r + rng.uniform(0.5, 3)
        ref = sp_opt.brentq(f, lo, hi, xtol=1e-14)
        assert abs(ref - r) < 1e-10
        fun = (f"@(x) {fmt(a)}*(x-{fmt(r)})"
               f"+{fmt(b)}*(x-{fmt(r)})^3")
        if kind == "bracket":
            src = (f"[x,f,e]=fzero({fun},"
                   f"[{fmt(lo)} {fmt(hi)}]);")
        elif kind == "extra":
            fun = (f"@(x,c) {fmt(a)}*(x-c)"
                   f"+{fmt(b)}*(x-c)^3")
            src = (f"[x,f,e]=fzero({fun},{fmt(r + 1.3)},[],"
                   f"{fmt(r)});")
        elif kind == "tolx":
            src = (f"[x,f,e]=fzero({fun},{fmt(r - 1.7)},"
                   f"optimset('TolX',1e-12));")
        else:
            src = f"[x,f,e]=fzero({fun},{fmt(r + rng.uniform(-2, 2))});"
        check("fzero_value", src, near_x(r, 1e-8))
    elif kind == "sin":
        k = rng.randint(-3, 3)
        root = k * math.pi
        guess = root + rng.uniform(-1, 1)
        src = f"[x,f,e]=fzero(@sin,{fmt(guess)});"
        check("fzero_value", src, near_x(root, 1e-10))
    else:  # exp(x) = c
        c = rng.uniform(0.2, 20)
        root = math.log(c)
        src = (f"[x,f,e]=fzero(@(x) exp(x)-{fmt(c)},"
               f"{fmt(root + rng.uniform(-2, 2))});")
        check("fzero_value", src, near_x(root, 1e-9))


def gen_fzero_output(rng):
    # output.intervaliterations: 0 for a bracket, >= 1 when the
    # scalar-guess interval search ran (guess is not the root)
    r = rng.uniform(-4, 4)
    if rng.random() < 0.5:
        src = (f"[x,f,e,o]=fzero(@(x) x-{fmt(r)},"
               f"[{fmt(r - 2)} {fmt(r + 2)}]);"
               f"y=o.intervaliterations;")
        want = lambda y: y == 0
    else:
        src = (f"[x,f,e,o]=fzero(@(x) x-{fmt(r)},{fmt(r + 3)});"
               f"y=o.intervaliterations;")
        want = lambda y: y >= 1
    def val(env, want=want):
        y = scalar(env, "y")
        if y is None or not want(y):
            return f"intervaliterations={y}"
        return None
    check("fzero_intervaliterations", src, val)


def gen_fzero_fail(rng):
    kind = rng.choice(["const", "quad", "sqrt", "exp"])
    if kind == "const":
        c = rng.choice([-1, 1]) * rng.uniform(0.5, 10)
        src = f"[x,f,e]=fzero(@(x) {fmt(c)},{fmt(rng.uniform(-3, 3))});"
        flag = -6
    elif kind == "quad":
        c = rng.uniform(0.5, 10)
        src = (f"[x,f,e]=fzero(@(x) x^2+{fmt(c)},"
               f"{fmt(rng.uniform(-3, 3))});")
        flag = -3  # expansion reaches Inf
    elif kind == "sqrt":
        c = rng.uniform(0.5, 5)
        src = (f"[x,f,e]=fzero(@(x) sqrt(x)+{fmt(c)},"
               f"{fmt(rng.uniform(0.5, 4))});")
        flag = -4  # expansion crosses into complex values
    else:
        c = rng.uniform(0.5, 5)
        src = (f"[x,f,e]=fzero(@(x) exp(x)+{fmt(c)},"
               f"{fmt(rng.uniform(-2, 2))});")
        flag = -3
    def val(env, flag=flag):
        x, f, e = scalar(env, "x"), scalar(env, "f"), \
            scalar(env, "e")
        if x is None or not math.isnan(x):
            return f"x={x} != NaN"
        if f is None or not math.isnan(f):
            return f"fval={f} != NaN"
        if e != flag:
            return f"exitflag={e} != {flag}"
        return None
    check("fzero_fail_" + kind, src, val)


def gen_fzero_singular(rng):
    if rng.random() < 0.7:
        c = rng.uniform(-3, 3)
        w = rng.uniform(0.5, 3)
        d = rng.choice([0.0, rng.uniform(-0.5, 0.5)])
        src = (f"[x,f,e]=fzero(@(x) 1/(x-{fmt(c)})+{fmt(d)},"
               f"[{fmt(c - w)} {fmt(c + w)}]);")
        root = c
    else:
        src = "[x,f,e]=fzero(@tan,2);"
        root = math.pi / 2
    def val(env, root=root):
        x, e = scalar(env, "x"), scalar(env, "e")
        if x is None or abs(x - root) > 1e-6:
            return f"x={x} != singular point {root}"
        if e != -5:
            return f"exitflag={e} != -5 (singular point)"
        return None
    check("fzero_singular", src, val)


def gen_fzero_error(rng):
    kind = rng.choice(["bracket_sign", "nan_guess",
                       "complex_guess", "vector_fun", "bad_guess",
                       "funvalcheck_nan"])
    r = rng.uniform(-3, 3)
    if kind == "bracket_sign":
        src = f"[x,f,e]=fzero(@(x) x^2+1,[{fmt(r)} {fmt(r + 2)}]);"
    elif kind == "nan_guess":
        src = "[x,f,e]=fzero(@(x) NaN,1);"
    elif kind == "complex_guess":
        src = "[x,f,e]=fzero(@(x) sqrt(x)-1,-1);"
    elif kind == "vector_fun":
        src = "[x,f,e]=fzero(@(x) [x-1;x-2],0);"
    elif kind == "bad_guess":
        g = rng.choice(["Inf", "NaN", "1+1i", "[1 2 3]", "[]"])
        src = f"[x,f,e]=fzero(@(x) x-1,{g});"
    else:
        src = ("[x,f,e]=fzero(@(x) (x<0)*NaN+(x>=0)*(x^2+1),1,"
               "optimset('FunValCheck','on'));")
    check("fzero_error", src, "error")


# ---------------------------------------------------------- fminbnd
def gen_fminbnd_value(rng):
    kind = rng.choice(["quad", "quad", "endpoint", "cos",
                       "abs", "tolx", "extra"])
    c = rng.uniform(-4, 4)
    if kind == "quad":
        lo, hi = c - rng.uniform(0.5, 4), c + rng.uniform(0.5, 4)
        src = (f"[x,f,e]=fminbnd(@(x) (x-{fmt(c)})^2,"
               f"{fmt(lo)},{fmt(hi)});")
        check("fminbnd_value", src, near_x(c, 3e-4))
    elif kind == "endpoint":
        # minimum outside: documented interior point within
        # 2*(TolX + 3*|x|*sqrt(eps)) of the endpoint
        lo, hi = c, c + rng.uniform(1, 5)
        side = rng.choice([-1, 1])
        target = lo if side < 0 else hi
        ctr = target + side * rng.uniform(1, 5)
        src = (f"[x,f,e]=fminbnd(@(x) (x-{fmt(ctr)})^2,"
               f"{fmt(lo)},{fmt(hi)});")
        check("fminbnd_value", src, near_x(target, 3e-4))
    elif kind == "cos":
        src = "[x,f,e]=fminbnd(@cos,3,4);"
        check("fminbnd_value", src, near_x(math.pi, 3e-4))
    elif kind == "abs":
        lo, hi = c - rng.uniform(0.5, 3), c + rng.uniform(0.5, 3)
        src = (f"[x,f,e]=fminbnd(@(x) abs(x-{fmt(c)}),"
               f"{fmt(lo)},{fmt(hi)});")
        check("fminbnd_value", src, near_x(c, 3e-4))
    elif kind == "tolx":
        lo, hi = c - 3, c + 3
        ref = sp_opt.minimize_scalar(
            lambda t: (t - c) ** 2, bounds=(lo, hi),
            method="bounded", options={"xatol": 1e-12})
        assert abs(ref.x - c) < 1e-9
        src = (f"[x,f,e]=fminbnd(@(x) (x-{fmt(c)})^2,"
               f"{fmt(lo)},{fmt(hi)},optimset('TolX',1e-10));")
        check("fminbnd_value", src, near_x(c, 1e-8))
    else:
        src = (f"[x,f,e]=fminbnd(@(x,c) (x-c)^2,{fmt(c - 3)},"
               f"{fmt(c + 3)},[],{fmt(c)});")
        check("fminbnd_value", src, near_x(c, 3e-4))


def gen_fminbnd_reversed(rng):
    a = rng.uniform(-5, 5)
    b = a - rng.uniform(0.1, 5)
    src = (f"[x,f,e,o]=fminbnd(@(x) (x-1)^2,{fmt(a)},{fmt(b)});")
    def val(env):
        x, f, e = env.get("x"), env.get("f"), scalar(env, "e")
        if not isinstance(x, np.ndarray) or x.size != 0:
            return f"x={x} != []"
        if not isinstance(f, np.ndarray) or f.size != 0:
            return f"fval={f} != []"
        if e != -2:
            return f"exitflag={e} != -2"
        return None
    check("fminbnd_reversed", src, val)


def gen_fminbnd_budget(rng):
    kind = rng.choice(["maxiter", "maxevals", "bigtolx"])
    c = rng.uniform(-3, 3)
    if kind == "bigtolx":
        src = (f"[x,f,e]=fminbnd(@(x) (x-{fmt(c)})^2,"
               f"{fmt(c - 1)},{fmt(c + 1)},"
               f"optimset('TolX',10));")
        check("fminbnd_budget", src,
              lambda env: None if scalar(env, "e") == 1
              else f"exitflag={scalar(env, 'e')} != 1")
    else:
        opt = "MaxIter" if kind == "maxiter" else "MaxFunEvals"
        src = (f"[x,f,e]=fminbnd(@(x) (x-{fmt(c)})^2,"
               f"{fmt(c - 4)},{fmt(c + 4)},"
               f"optimset('{opt}',{rng.randint(1, 3)}));")
        check("fminbnd_budget", src,
              lambda env: None if scalar(env, "e") == 0
              else f"exitflag={scalar(env, 'e')} != 0")


# ------------------------------------------------------- fminsearch
def gen_fminsearch_value(rng):
    kind = rng.choice(["quad", "quad", "quad", "matrix_x0",
                       "rosen", "extra"])
    if kind == "rosen":
        # scaled Rosenbrock, minimum (1,1); SciPy Nelder-Mead
        # cross-check of the reference point
        ref = sp_opt.minimize(
            lambda v: (1 - v[0]) ** 2 + 10 * (v[1] - v[0] ** 2) ** 2,
            [-1.0, 1.0], method="Nelder-Mead",
            options={"xatol": 1e-10, "fatol": 1e-12,
                     "maxiter": 5000})
        assert np.allclose(ref.x, [1, 1], atol=1e-5)
        src = ("[x,f,e]=fminsearch(@(x) (1-x(1))^2"
               "+10*(x(2)-x(1)^2)^2,[-1;1],"
               "optimset('TolX',1e-8,'TolFun',1e-10));")
        target, tol = np.array([[1.0], [1.0]]), 1e-4
    elif kind == "matrix_x0":
        T = np.round(runiform(rng, -3, 3, (2, 2)), 3)
        src = (f"[x,f,e]=fminsearch(@(x) sum(sum((x-"
               f"{mat_src(T)}).^2)),zeros(2),"
               f"optimset('TolX',1e-7,'TolFun',1e-9,'MaxFunEvals',5000,'MaxIter',5000));")
        target, tol = T, 1e-4
    elif kind == "extra":
        c = rng.uniform(-3, 3)
        src = (f"[x,f,e]=fminsearch(@(x,c) (x-c)^2,0,[],"
               f"{fmt(c)});")
        target, tol = np.array([[c]]), 1e-3
    else:
        n = rng.randint(1, 3)
        ctr = np.round(runiform(rng, -4, 4, n), 3)
        w = np.round(runiform(rng, 0.5, 4, n), 3)
        terms = "+".join(
            f"{fmt(w[i])}*(x({i + 1})-{fmt(ctr[i])})^2"
            for i in range(n))
        col = rng.random() < 0.5
        x0 = vec_src(np.zeros(n), col=col)
        src = (f"[x,f,e]=fminsearch(@(x) {terms},{x0},"
               f"optimset('TolX',1e-7,'TolFun',1e-9));")
        target = ctr.reshape(-1, 1) if col else ctr.reshape(1, -1)
        tol = 1e-4
    def val(env, target=target, tol=tol):
        x, e = env.get("x"), scalar(env, "e")
        if not isinstance(x, np.ndarray) \
                or x.shape != target.shape:
            return f"x shape {getattr(x, 'shape', None)} != " \
                   f"{target.shape}"
        if np.max(np.abs(x - target)) > tol:
            return f"x={x.tolist()} != {target.tolist()}"
        if e != 1:
            return f"exitflag={e} != 1"
        return None
    check("fminsearch_value", src, val)


def gen_fminsearch_budget(rng):
    opt = rng.choice(["MaxIter", "MaxFunEvals"])
    src = (f"[x,f,e]=fminsearch(@(x) (x(1)-1)^2+(x(2)+2)^2,"
           f"[0;0],optimset('{opt}',{rng.randint(1, 5)}));")
    check("fminsearch_budget", src,
          lambda env: None if scalar(env, "e") == 0
          else f"exitflag={scalar(env, 'e')} != 0")


# ----------------------------------------------------------- fsolve
def gen_fsolve_value(rng):
    kind = rng.choice(["linear", "linear", "diag", "coupled",
                       "extra", "rect_consistent"])
    if kind == "linear":
        n = rng.randint(1, 3)
        A = np.round(runiform(rng, -3, 3, (n, n)), 3) \
            + n * np.eye(n)
        sol = np.round(runiform(rng, -3, 3, n), 3)
        b = A @ sol
        col = rng.random() < 0.5
        x0 = vec_src(np.zeros(n), col=col)
        bsrc = vec_src(b, col=True)
        src = (f"[x,f,e]=fsolve(@(x) {mat_src(A)}*x(:)-{bsrc},"
               f"{x0});")
        target = sol.reshape(-1, 1) if col else sol.reshape(1, -1)
    elif kind == "diag":
        n = rng.randint(1, 3)
        c = np.round(runiform(rng, 0.5, 9, n), 3)
        terms = ";".join(f"x({i + 1})^2-{fmt(c[i])}"
                         for i in range(n))
        src = f"[x,f,e]=fsolve(@(x) [{terms}],ones({n},1));"
        target = np.sqrt(c).reshape(-1, 1)
    elif kind == "coupled":
        r = rng.uniform(0.5, 3)
        src = (f"[x,f,e]=fsolve(@(x) [x(1)^2+x(2)^2-{fmt(r * r)};"
               f"x(1)-x(2)],[{fmt(r)};0]);")
        target = np.array([[r / math.sqrt(2)],
                           [r / math.sqrt(2)]])
    elif kind == "extra":
        c = rng.uniform(-3, 3)
        src = f"[x,f,e]=fsolve(@(x,c) x-c,0,[],{fmt(c)});"
        target = np.array([[c]])
    else:  # overdetermined but consistent: values only
        a, b = rng.uniform(-3, 3), rng.uniform(-3, 3)
        src = (f"[x,f,e]=fsolve(@(x) [x(1)-{fmt(a)};"
               f"x(2)-{fmt(b)};x(1)+x(2)-{fmt(a + b)}],[0;0]);")
        target = np.array([[a], [b]])
    def val(env, target=target, kind=kind):
        x, f, e = env.get("x"), env.get("f"), scalar(env, "e")
        if not isinstance(x, np.ndarray) \
                or x.shape != target.shape:
            return f"x shape {getattr(x, 'shape', None)} != " \
                   f"{target.shape}"
        if np.max(np.abs(x - target)) > 2e-3:
            return f"x={x.tolist()} != {target.tolist()}"
        if not isinstance(f, np.ndarray) \
                or np.max(np.abs(f)) > 1e-4:
            return f"fval={getattr(f, 'tolist', f)} not ~0"
        if kind != "rect_consistent" and not (e and e > 0):
            return f"exitflag={e} <= 0"
        return None
    check("fsolve_value", src, val)


def gen_fsolve_matrix(rng):
    kind = rng.choice(["square_elem", "cube", "rect_shape"])
    if kind == "square_elem":
        C = np.round(runiform(rng, 0.5, 9, (2, 2)), 3)
        src = (f"[x,f,e]=fsolve(@(x) x.^2-{mat_src(C)},"
               f"ones(2));")
        target, tol = np.sqrt(C), 1e-4
    elif kind == "rect_shape":
        C = np.round(runiform(rng, 0.5, 9, (2, 3)), 3)
        src = (f"[x,f,e]=fsolve(@(x) x.^2-{mat_src(C)},"
               f"ones(2,3));")
        target, tol = np.sqrt(C), 1e-4
    else:  # documented MathWorks example: X*X*X = [1 2;3 4]
        C = np.array([[1.0, 2.0], [3.0, 4.0]])
        ref = sp_opt.fsolve(
            lambda v: (v.reshape(2, 2, order="F")
                       @ v.reshape(2, 2, order="F")
                       @ v.reshape(2, 2, order="F")
                       - C).ravel(order="F"),
            np.ones(4), full_output=True, xtol=1e-14)
        assert np.max(np.abs(ref[1]["fvec"])) < 1e-10
        src = "[x,f,e]=fsolve(@(x) x*x*x-[1 2;3 4],ones(2));"
        target, tol = None, None
    def val(env, target=target, tol=tol):
        x, f, e = env.get("x"), env.get("f"), scalar(env, "e")
        if not isinstance(x, np.ndarray):
            return "x not dense"
        if target is not None:
            if x.shape != target.shape:
                return f"x shape {x.shape} != {target.shape}"
            if np.max(np.abs(x - target)) > tol:
                return f"x={x.tolist()} != {target.tolist()}"
        else:
            if x.shape != (2, 2):
                return f"x shape {x.shape} != (2, 2)"
            resid = x @ x @ x - np.array([[1.0, 2.0], [3.0, 4.0]])
            if np.max(np.abs(resid)) > 1e-5:
                return f"residual {resid.tolist()}"
        if not isinstance(f, np.ndarray) or f.shape != x.shape:
            return f"fval shape {getattr(f, 'shape', None)} != " \
                   f"x shape {x.shape}"
        if not (e and e > 0):
            return f"exitflag={e} <= 0"
        return None
    check("fsolve_matrix_x0", src, val)


def gen_fsolve_jacobian(rng):
    # square system, analytic Jacobian at the solution
    a, b = rng.uniform(0.5, 4), rng.uniform(0.5, 4)
    src = (f"[x,f,e,o,j]=fsolve(@(x) [x(1)^2-{fmt(a)};"
           f"x(2)^2-{fmt(b)}],[1;1]);")
    target_j = np.diag([2 * math.sqrt(a), 2 * math.sqrt(b)])
    def val(env, target_j=target_j):
        j = env.get("j")
        if not isinstance(j, np.ndarray) or j.shape != (2, 2):
            return f"jacobian shape {getattr(j, 'shape', None)}"
        if np.max(np.abs(j - target_j)) > 1e-3:
            return f"jacobian={j.tolist()} != {target_j.tolist()}"
        return None
    check("fsolve_jacobian", src, val)


def gen_fsolve_stepsize(rng):
    a = rng.uniform(0.5, 9)
    src = (f"[x,f,e,o]=fsolve(@(x) x^2-{fmt(a)},1);"
           f"y=o.stepsize;")
    def val(env):
        y = scalar(env, "y")
        if y is None or y < 0 or not math.isfinite(y):
            return f"stepsize={y}"
        return None
    check("fsolve_output_stepsize", src, val)


# ---------------------------------------------- syntax and options
def gen_problem_struct(rng):
    solver = rng.choice(["fzero", "fminbnd", "fminsearch",
                         "fsolve"])
    c = rng.uniform(-3, 3)
    if solver == "fzero":
        src = (f"p.objective=@(x) x-{fmt(c)};p.x0={fmt(c + 2)};"
               f"p.solver='fzero';[x,f,e]=fzero(p);")
        target = c
    elif solver == "fminbnd":
        src = (f"p.objective=@(x) (x-{fmt(c)})^2;"
               f"p.x1={fmt(c - 3)};p.x2={fmt(c + 3)};"
               f"p.solver='fminbnd';[x,f,e]=fminbnd(p);")
        target = c
    elif solver == "fminsearch":
        src = (f"p.objective=@(x) (x-{fmt(c)})^2;p.x0=0;"
               f"p.solver='fminsearch';[x,f,e]=fminsearch(p);")
        target = c
    else:
        src = (f"p.objective=@(x) x-{fmt(c)};p.x0=0;"
               f"p.solver='fsolve';[x,f,e]=fsolve(p);")
        target = c
    if rng.random() < 0.4:
        src = src.replace("p.solver=",
                          "p.options=optimset('Display','off');"
                          "p.solver=")
    check("problem_struct", src, near_x(target, 1e-3))


def gen_optimset_handle(rng):
    solver, tolx = rng.choice(
        [("fzero", float(np.finfo(float).eps)),
         ("fminbnd", 1e-4), ("fminsearch", 1e-4),
         ("lsqnonneg", None)])
    if rng.random() < 0.5:
        src = f"o=optimset(@{solver});x=o.TolX;"
    else:
        src = f"o=optimset('{solver}');x=o.TolX;"
    def val(env, tolx=tolx):
        x = env.get("x")
        if tolx is None:
            return None  # lsqnonneg: must not error; value open
        v = scalar(env, "x")
        if v is None or abs(v - tolx) > tolx * 1e-9:
            return f"TolX={v} != {tolx}"
        return None
    check("optimset_handle", src, val)


def gen_options_bad(rng):
    # MaxIter/MaxFunEvals: positive integer or a clean error
    solver = rng.choice(["fminsearch", "fminbnd", "fsolve",
                         "fzero"])
    opt = rng.choice(["MaxIter", "MaxFunEvals"])
    bad = rng.choice(["Inf", "-Inf", "NaN", "2.5", "0", "-3"])
    call = {
        "fminsearch": "[x,f,e]=fminsearch(@(x)(x-1)^2,0,%s);",
        "fminbnd": "[x,f,e]=fminbnd(@(x)(x-1)^2,0,2,%s);",
        "fsolve": "[x,f,e]=fsolve(@(x) x-1,0,%s);",
        "fzero": "[x,f,e]=fzero(@(x) x-1,0,%s);",
    }[solver]
    src = call % f"optimset('{opt}',{bad})"
    check("options_bad_budget", src, "error")


def gen_funvalcheck(rng):
    kind = rng.choice(["inf_fminsearch", "inf_fminbnd",
                       "inf_fzero", "inf_fsolve_error",
                       "nan_error"])
    if kind == "inf_fminsearch":
        src = ("[x,f,e]=fminsearch(@(x) Inf,0,"
               "optimset('FunValCheck','on'));")
        check("funvalcheck_inf", src,
              lambda env: None
              if scalar(env, "f") == math.inf
              else f"fval={scalar(env, 'f')} != Inf")
    elif kind == "inf_fminbnd":
        src = ("[x,f,e]=fminbnd(@(x) Inf,0,1,"
               "optimset('FunValCheck','on'));")
        check("funvalcheck_inf", src,
              lambda env: None
              if scalar(env, "f") == math.inf
              else f"fval={scalar(env, 'f')} != Inf")
    elif kind == "inf_fzero":
        c = rng.uniform(0.5, 5)
        src = (f"[x,f,e]=fzero(@(x) x^2+{fmt(c)},0,"
               f"optimset('FunValCheck','on'));")
        def val(env):
            x, e = scalar(env, "x"), scalar(env, "e")
            if x is None or not math.isnan(x) or e != -3:
                return f"x={x} exitflag={e}, want NaN/-3"
            return None
        check("funvalcheck_inf", src, val)
    elif kind == "inf_fsolve_error":
        src = ("[x,f,e]=fsolve(@(x) Inf,0,"
               "optimset('FunValCheck','on'));")
        check("funvalcheck_inf", src, "error")
    else:
        solver = rng.choice(["fminsearch(@(x) NaN,0",
                              "fminbnd(@(x) NaN,0,1",
                              "fsolve(@(x) NaN,0"])
        src = (f"[x,f,e]={solver},"
               f"optimset('FunValCheck','on'));")
        check("funvalcheck_inf", src, "error")


def gen_output_fields(rng):
    solver = rng.choice(["fminbnd", "fminsearch", "fsolve"])
    if solver == "fminbnd":
        src = ("[x,f,e,o]=fminbnd(@(x)(x-1)^2,0,2);"
               "a=o.iterations;b=o.funcCount;c=o.algorithm;"
               "d=o.message;")
    elif solver == "fminsearch":
        src = ("[x,f,e,o]=fminsearch(@(x)(x-1)^2,0);"
               "a=o.iterations;b=o.funcCount;c=o.algorithm;"
               "d=o.message;")
    else:
        src = ("[x,f,e,o]=fsolve(@(x) x-1,0);"
               "a=o.iterations;b=o.funcCount;c=o.algorithm;"
               "d=o.message;g=o.firstorderopt;")
    def val(env):
        a, b = scalar(env, "a"), scalar(env, "b")
        if a is None or a < 0 or b is None or b < 1:
            return f"iterations={a} funcCount={b}"
        if not isinstance(env.get("c"), str) \
                or not isinstance(env.get("d"), str):
            return "algorithm/message not char"
        return None
    check("output_fields", src, val)


GENS = [
    (gen_fzero_value, 260),
    (gen_fzero_output, 70),
    (gen_fzero_fail, 110),
    (gen_fzero_singular, 50),
    (gen_fzero_error, 70),
    (gen_fminbnd_value, 240),
    (gen_fminbnd_reversed, 60),
    (gen_fminbnd_budget, 60),
    (gen_fminsearch_value, 220),
    (gen_fminsearch_budget, 50),
    (gen_fsolve_value, 240),
    (gen_fsolve_matrix, 90),
    (gen_fsolve_jacobian, 60),
    (gen_fsolve_stepsize, 50),
    (gen_problem_struct, 90),
    (gen_optimset_handle, 60),
    (gen_options_bad, 90),
    (gen_funvalcheck, 80),
    (gen_output_fields, 60),
]


def main():
    seeds = [int(s) for s in sys.argv[1:]] or [206206, 2718, 42]
    grand_cases = grand_mism = 0
    for seed in seeds:
        rng = random.Random(seed)
        MISM.clear()
        CLASS_N.clear()
        for gen, n in GENS:
            for _ in range(n):
                gen(rng)
        cases = sum(CLASS_N.values())
        grand_cases += cases
        grand_mism += len(MISM)
        print(f"seed {seed}: {cases} cases, "
              f"{len(MISM)} mismatches")
        by_class = Counter(c for c, _, _ in MISM)
        for cls in sorted(CLASS_N):
            print(f"  {cls}: {by_class.get(cls, 0)}/{CLASS_N[cls]}")
        shown = Counter()
        for cls, src, why in MISM:
            if shown[cls] < 2:
                print(f"    [{cls}] {src} -> {why}")
                shown[cls] += 1
    print(f"TOTAL: {grand_mism}/{grand_cases} mismatches")
    return 1 if grand_mism else 0


if __name__ == "__main__":
    sys.exit(main())
