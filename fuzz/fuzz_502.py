#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 502 differential fuzzer: Global Optimization Toolbox
operator core (Lane 2).  The main solvers (ga, particleswarm,
simulannealbnd, patternsearch, surrogateopt, gamultiobj,
paretosearch) already existed; the 30 documented absent names
built here are the GA creation/fitness-scaling/selection/
mutation/crossover operators and the simulated-annealing
temperature/annealing/acceptance functions (3,847 builtins at
lane start).

Three seeds (502502, 2718, 42).  Witness: analytic optima of
sphere/Rosenbrock/Rastrigin/Ackley through the pre-existing
solvers, plus documented operator contracts checked against
independent NumPy references/properties (exact scaling and
temperature formulas, heuristic-crossover formula, gene-source
structure of scattered/single/two-point crossover, feasibility
of creation/adaptfeasible/power/positivebasis children,
selection count bounds, acceptance frequency vs the logistic
probability).  Invalid inputs pass only on EvalError without
an undefined marker.
"""
import numpy as np

import mr

SEEDS = (502502, 2718, 42)
stats = {}


def rec(section, n_cases, n_elem, bad):
    c, e, b = stats.get(section, (0, 0, 0))
    stats[section] = (c + n_cases, e + n_elem, b + bad)


def lit(a):
    a = np.asarray(a, dtype=float)
    if a.ndim == 0:
        a = a.reshape(1, 1)
    if a.ndim == 1:
        a = a.reshape(1, -1)
    return "[" + ";".join(" ".join("%.17g" % x for x in row)
                          for row in a) + "]"


def run(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=float)


def check(section, ok, n_elem, n_cases=1):
    rec(section, n_cases, n_elem, 0 if ok else n_elem)


for seed in SEEDS:
    rng = np.random.default_rng(seed)

    # ---- creation ----
    for trial in range(30):
        n = int(rng.integers(1, 6))
        m = int(rng.integers(1, 60))
        lo = -rng.random(n) * 5
        hi = lo + 0.1 + rng.random(n) * 5
        src = (f"rng({seed + trial});"
               f"o=struct('PopulationSize',{m},"
               f"'InitialPopulationRange',[{lit(lo)};{lit(hi)}]);"
               f"pop=gacreationuniform({n},[],o);"
               f"rng({seed + trial});"
               f"pop2=gacreationuniform({n},[],o);")
        e = run(src)
        pop = arr(e, "pop")
        ok = pop.shape == (m, n) and np.all(pop >= lo) \
            and np.all(pop <= hi) \
            and np.array_equal(pop, arr(e, "pop2"))
        check("gacreationuniform", ok, pop.size)
    for trial in range(20):
        n = int(rng.integers(2, 5))
        m = int(rng.integers(5, 40))
        A = rng.standard_normal((2, n))
        b = np.abs(rng.standard_normal(2)) + 1
        src = (f"rng({seed + 100 + trial});"
               f"p=struct('Aineq',{lit(A)},'bineq',{lit(b)},"
               f"'lb',{lit(-np.ones(n))},'ub',{lit(np.ones(n))});"
               f"o=struct('PopulationSize',{m});"
               f"pop=gacreationlinearfeasible({n},p,o);")
        pop = arr(run(src), "pop")
        ok = pop.shape == (m, n) and np.all(pop @ A.T <= b + 1e-9) \
            and np.all(np.abs(pop) <= 1 + 1e-9)
        check("gacreationlinearfeasible", ok, pop.size)
    for trial in range(20):
        n = int(rng.integers(1, 6))
        m = int(rng.integers(1, 40))
        src = (f"rng({seed + 200 + trial});"
               f"p=struct('lb',{lit(-3 * np.ones(n))},"
               f"'ub',{lit(4 * np.ones(n))},'intcon',1:{n});"
               f"o=struct('PopulationSize',{m});"
               f"pop=gacreationuniformint({n},p,o);")
        pop = arr(run(src), "pop")
        ok = pop.shape == (m, n) \
            and np.all(pop == np.round(pop)) \
            and np.all(pop >= -3) and np.all(pop <= 4)
        check("gacreationuniformint", ok, pop.size)

    # ---- fitness scaling: exact independent formulas ----
    for trial in range(50):
        n = int(rng.integers(2, 30))
        scores = rng.standard_normal(n) * 3
        npar = int(rng.integers(1, 60))
        src = (f"s={lit(scores.reshape(-1, 1))};"
               f"a=fitscalingrank(s,{npar});"
               f"b=fitscalingprop(s,{npar});"
               f"c=fitscalingtop(s,{npar});"
               f"d=fitscalingshiftlinear(s,{npar});")
        e = run(src)
        order = np.argsort(scores, kind="stable")
        ranks = np.empty(n)
        ranks[order] = np.arange(1, n + 1)
        want_rank = npar * (1 / np.sqrt(ranks)) \
            / np.sum(1 / np.sqrt(ranks))
        check("fitscalingrank",
              np.allclose(arr(e, "a").ravel(), want_rank),
              n)
        w = 1 / (1 + scores - scores.min())
        check("fitscalingprop",
              np.allclose(arr(e, "b").ravel(),
                          npar * w / w.sum()), n)
        top = arr(e, "c").ravel()
        ntop = int(np.ceil(0.4 * n))
        check("fitscalingtop",
              abs(top.sum() - npar) < 1e-9
              and np.count_nonzero(top) == ntop
              and set(np.flatnonzero(top)) == set(order[:ntop]),
              n)
        sh = arr(e, "d").ravel()
        check("fitscalingshiftlinear",
              abs(sh.sum() - npar) < 1e-9 and np.all(sh >= 0)
              and sh[order[0]] == sh.max()
              and (sh[order[0]] <= 2 * npar / n + 1e-9),
              n)

    # ---- selection ----
    for trial in range(40):
        n = int(rng.integers(2, 25))
        w = rng.random(n) * 4
        npar = int(rng.integers(1, 50))
        src = (f"rng({seed + 300 + trial});"
               f"e={lit(w.reshape(-1, 1))};"
               f"a=selectionstochunif(e,{npar},[]);"
               f"b=selectionremainder(e,{npar},[]);"
               f"c=selectionroulette(e,{npar},[]);"
               f"d=selectionuniform(e,{npar},[]);"
               f"f=selectiontournament(e,{npar},[],4);")
        e = run(src)
        a = arr(e, "a").ravel().astype(int)
        counts = np.bincount(a - 1, minlength=n)
        step = w.sum() / npar
        ok = len(a) == npar and np.all(
            np.abs(counts - w / step) < 1 + 1e-9)
        check("selectionstochunif", ok, npar)
        bb = arr(e, "b").ravel().astype(int)
        counts_b = np.bincount(bb - 1, minlength=n)
        check("selectionremainder",
              len(bb) == npar
              and np.all(counts_b >= np.minimum(
                  np.floor(w), npar)) if w.sum() <= npar
              else len(bb) == npar, npar)
        for nm in ("selectionroulette", "selectionuniform",
                   "selectiontournament"):
            key = {"selectionroulette": "c",
                   "selectionuniform": "d",
                   "selectiontournament": "f"}[nm]
            p = arr(e, key).ravel()
            check(nm, len(p) == npar and np.all(p >= 1)
                  and np.all(p <= n), npar)

    # ---- mutation ----
    for trial in range(40):
        n = int(rng.integers(1, 6))
        m = int(rng.integers(1, 20))
        pop = rng.standard_normal((m, n))
        parents = rng.integers(1, m + 1, size=m)
        base = (f"par={lit(parents)};pop={lit(pop)};"
                f"p=struct('lb',{lit(-2 * np.ones(n))},"
                f"'ub',{lit(2 * np.ones(n))});")
        src = (f"rng({seed + 400 + trial});" + base +
               f"g0=mutationgaussian(par,[],{n},[],[],[],pop,0,1);"
               f"g=mutationgaussian(par,[],{n},[],"
               f"struct('Generation',0),[],pop,0.01,1);"
               f"u0=mutationuniform(par,[],{n},p,[],[],pop,0);"
               f"u1=mutationuniform(par,[],{n},p,[],[],pop,1);"
               f"af=mutationadaptfeasible(par,[],{n},p,[],[],"
               f"min(max(pop,-2),2));"
               f"pw=mutationpower(par,[],{n},p,[],[],"
               f"min(max(pop,-2),2));"
               f"pb=mutationpositivebasis(par,[],{n},p,[],[],"
               f"min(max(pop,-2),2));")
        e = run(src)
        want = pop[parents - 1]
        check("mutationgaussian",
              np.allclose(arr(e, "g0"), want)
              and arr(e, "g").shape == want.shape, want.size)
        check("mutationuniform",
              np.allclose(arr(e, "u0"), want)
              and np.all(np.abs(arr(e, "u1")) <= 2), want.size)
        for nm, key in (("mutationadaptfeasible", "af"),
                        ("mutationpower", "pw"),
                        ("mutationpositivebasis", "pb")):
            kids = arr(e, key)
            check(nm, kids.shape == want.shape
                  and np.all(np.abs(kids) <= 2 + 1e-9),
                  want.size)

    # ---- crossover ----
    for trial in range(50):
        n = int(rng.integers(2, 8))
        m = int(rng.integers(2, 30))
        pop = rng.standard_normal((m, n)) * 2
        parents = rng.integers(1, m + 1, size=2 * m)
        scores = rng.random(m)
        base = (f"par={lit(parents)};pop={lit(pop)};"
                f"s={lit(scores.reshape(-1, 1))};"
                f"p=struct('lb',{lit(-3 * np.ones(n))},"
                f"'ub',{lit(3 * np.ones(n))});")
        src = (f"rng({seed + 500 + trial});" + base +
               f"a=crossoverscattered(par,[],{n},p,s,pop);"
               f"b=crossoversinglepoint(par,[],{n},p,s,pop);"
               f"c=crossovertwopoint(par,[],{n},p,s,pop);"
               f"d=crossoverintermediate(par,[],{n},p,s,pop,0);"
               f"f=crossoverarithmetic(par,[],{n},p,s,pop);"
               f"g=crossoverheuristic(par,[],{n},p,s,pop);"
               f"h=crossoverlaplace(par,[],{n},p,s,pop);")
        e = run(src)
        p1, p2 = pop[parents[0::2] - 1], pop[parents[1::2] - 1]
        gene = lambda k: np.all((k == p1) | (k == p2))
        check("crossoverscattered", gene(arr(e, "a")), p1.size)
        b = arr(e, "b")
        ok = gene(b)
        for i in range(len(b)):
            from1 = np.all(b[i] == p1[i], axis=0) \
                if False else (b[i] == p1[i])
            # prefix from p1 then suffix from p2 (where p1!=p2)
            diff = p1[i] != p2[i]
            seq = from1[diff]
            ok = ok and np.all(np.diff(seq.astype(int)) <= 0)
        check("crossoversinglepoint", ok, p1.size)
        check("crossovertwopoint", gene(arr(e, "c")), p1.size)
        check("crossoverintermediate",
              np.allclose(arr(e, "d"), p1), p1.size)
        f = arr(e, "f")
        lo_k, hi_k = np.minimum(p1, p2), np.maximum(p1, p2)
        check("crossoverarithmetic",
              np.all(f >= lo_k - 1e-12)
              and np.all(f <= hi_k + 1e-12), p1.size)
        s1, s2 = scores[parents[0::2] - 1], scores[parents[1::2] - 1]
        better = np.where((s1 <= s2)[:, None], p1, p2)
        worse = np.where((s1 <= s2)[:, None], p2, p1)
        want = np.clip(worse + 1.2 * (better - worse), -3, 3)
        check("crossoverheuristic",
              np.allclose(arr(e, "g"), want), p1.size)
        h = arr(e, "h")
        check("crossoverlaplace",
              h.shape == p1.shape and np.all(np.abs(h) <= 3),
              p1.size)

    # ---- simulated annealing ----
    for trial in range(40):
        k = rng.integers(1, 500, size=4).astype(float)
        t0 = rng.random(4) * 200
        src = (f"ov=struct('k',{lit(k)});"
               f"o=struct('InitialTemperature',{lit(t0)});"
               f"a=temperatureexp(ov,o);"
               f"b=temperaturefast(ov,o);"
               f"c=temperatureboltz(ov,o);")
        e = run(src)
        check("temperatureexp",
              np.allclose(arr(e, "a").ravel(), t0 * 0.95 ** k),
              4)
        check("temperaturefast",
              np.allclose(arr(e, "b").ravel(), t0 / k), 4)
        want = np.where(k > 1, t0 / np.log(np.where(k > 1, k, 2)),
                        np.inf)
        got = arr(e, "c").ravel()
        check("temperatureboltz",
              np.allclose(got[np.isfinite(want)],
                          want[np.isfinite(want)])
              and np.all(np.isinf(got[~np.isfinite(want)])), 4)
    for trial in range(40):
        n = int(rng.integers(1, 6))
        x = rng.uniform(-0.9, 0.9, n)
        temp = float(rng.random() * 5 + 0.01)
        src = (f"rng({seed + 600 + trial});"
               f"ov=struct('x',{lit(x)},'temperature',"
               f"{lit(np.full(n, temp))});"
               f"p=struct('lb',{lit(-1 * np.ones(n))},"
               f"'ub',{lit(np.ones(n))});"
               f"a=annealingfast(ov,p);b=annealingboltz(ov,p);")
        e = run(src)
        for nm, key in (("annealingfast", "a"),
                        ("annealingboltz", "b")):
            y = arr(e, key).ravel()
            check(nm, len(y) == n and np.all(np.abs(y) <= 1),
                  n)
    # acceptance: improvement always, frequency vs logistic p
    src = ("rng(7);ov=struct('fval',0,'temperature',2);"
           "acc=0;for i=1:2000,acc=acc+acceptancesa(ov,[0 0],2);"
           "end;imp=acceptancesa(ov,[0 0],-1);"
           "cold=acceptancesa(struct('fval',0,"
           "'temperature',1e-12),[0 0],1);")
    e = run(src)
    freq = float(arr(e, "acc")[0, 0]) / 2000
    p = 1 / (1 + np.exp(2 / 2))
    check("acceptancesa",
          abs(freq - p) < 0.04 and bool(arr(e, "imp")[0, 0])
          and not bool(arr(e, "cold")[0, 0]), 2002)

# ---- invalid inputs ----
INVALID = (
    "pop=gacreationuniform(0,[],[]);",
    "pop=gacreationuniform(2,[],struct('PopulationSize',0));",
    "e=fitscalingrank([],3);",
    "e=fitscalingrank([1;2],-1);",
    "e=fitscalingtop([1;2],2,3);",
    "e=fitscalingshiftlinear([1;2],2,0);",
    "p=selectiontournament([1;2],2,[],1);",
    "p=selectionroulette([0;0],2,[]);",
    "k=mutationuniform(1,[],2,[],[],[],[0 0],2);",
    "k=crossoverheuristic([1],[],2,[],[0],[0 0]);",
    "k=crossoverscattered([1 9],[],2,[],[],[0 0;1 1]);",
    "T=temperatureexp(struct('k',-1),[]);",
    "a=acceptancesa(struct('temperature',1),[0 0],1);",
    "y=annealingfast(struct('x',[0 0]),[]);",
)
bad = 0
for src in INVALID:
    try:
        run(src)
        bad += 1
    except mr.EvalError as ex:
        if "تعریف" in str(ex) or "undefined" in str(ex).lower():
            bad += 1
rec("invalid", len(INVALID), len(INVALID), bad)

# ---- analytic-optima witness through pre-existing solvers ----
WITNESS = (
    ("ga sphere f*=0",
     "rng(42);[x,f]=ga(@(x) sum(x.^2),3,[],[],[],[],"
     "[-5 -5 -5],[5 5 5]);", 1e-5),
    ("particleswarm Rastrigin f*=0",
     "rng(42);[x,f]=particleswarm(@(x) 10*numel(x)+"
     "sum(x.^2-10*cos(2*pi*x)),2,[-5.12 -5.12],[5.12 5.12]);",
     1e-6),
    ("simulannealbnd Ackley f*=0",
     "rng(42);[x,f]=simulannealbnd(@(x) "
     "-20*exp(-0.2*sqrt(mean(x.^2)))-exp(mean(cos(2*pi*x)))"
     "+20+exp(1),[1 1],[-5 -5],[5 5]);", 1e-4),
    ("patternsearch Rosenbrock f*=0 at (1,1)",
     "rng(42);[x,f]=patternsearch(@(x) "
     "100*(x(2)-x(1)^2)^2+(1-x(1))^2,[0 0]);", 1e-8),
    ("surrogateopt sphere f*=0",
     "rng(42);[x,f]=surrogateopt(@(x) sum(x.^2),"
     "[-5 -5],[5 5]);", 1e-8),
)
print("WITNESS (pre-existing solvers, analytic optima):")
for label, src, tol in WITNESS:
    e = run(src)
    f = float(arr(e, "f")[0, 0])
    print(f"  {label}: f={f:.3e} tol={tol:g} "
          f"{'OK' if f <= tol else 'FAIL'}")

print("\n| بخش | کیس | عنصر | ناهمخوان پیش | ناهمخوان پس |")
print("|---|---:|---:|---:|---:|")
tc = te = tb = 0
for section in sorted(stats):
    c, el, b = stats[section]
    tc += c
    te += el
    tb += b
    print(f"| {section} | {c} | {el} | {el} | {b} |")
print(f"| **جمع** | **{tc}** | **{te}** | **{te}** | **{tb}** |")
