#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 410 Lane 2: differential fuzz of the Fuzzy Logic Toolbox
numeric core (membership functions, mamfis/sugfis construction,
addInput/addOutput/addMF/addRule and legacy addvar/addmf/addrule,
evalfis, evalmf, defuzz, showrule/getfis/setfis/plotmf/gensurf).

Why this family: catalogue headers fuzz274-fuzz406 were read;
distributions, finance, strings, dense/sparse linear algebra,
polynomial, interpolation, FFT, ODE, hypothesis tests,
optimisation, regression, signal, image, control, geometry,
graph, multivariate, datetime, table, sparse storage and
iterative solvers, array, file-IO, set ops, bitwise, elementary
math, cell/struct, RNG and colour are covered, but no catalogue
covers the Fuzzy Logic Toolbox.  Evidence of non-coverage: every
probed documented name (trimf..gensurf, 33 names) was absent from
BUILTINS before this step (exist == 0); only the unrelated custom
single-input fuzzycontrol (phase 438) existed.  This is the first
pass.

Reference: the documented MathWorks contract encoded independently
here -- MF closed forms (scipy.special.expit for sigmf), Mamdani
inference by fine-grid (20001-point) numerical integration with
min/prod AND, max/probor OR, min/prod implication, max/sum/probor
aggregation and centroid/bisector/mom/som/lom defuzzification,
Sugeno weighted average / weighted sum in exact arithmetic, and
the documented defaults (mamdani: min/max/min/max/centroid;
sugeno: prod/probor/prod/sum/wtaver).  Rule antecedent 0 is
don't-care, negative is NOT (1-mu), connection 1 = AND, 2 = OR.

Counting: one element = one compared scalar (value, shape entry,
string, class name); an error instead of a value mismatches every
expected element; invalid inputs must raise EvalError, a raw
Python leak is a mismatch.  MF values tol 1e-12, Sugeno 1e-9,
Mamdani centroid 5e-3 of output range (grid discretisation),
bisector/mom/som/lom 2e-2 of range.
"""
import numpy as np
from scipy.special import expit

import mr

SEEDS = [410410, 2718, 42]
STATS = {}
EXAMPLES = []
NEW_PASS = [0]


def record(section, oks, label, new_name=True):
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


def case(section, src, check, label=None):
    try:
        env = run(src)
    except mr.EvalError:
        record(section, [False] * len(check(None)),
               (label or src) + " ERR")
        return
    except Exception as exc:
        record(section, [False] * len(check(None)),
               (label or src) + f" RAW {type(exc).__name__}")
        return
    record(section, check(env), label or src)


def invalid(section, src):
    try:
        run(src)
    except mr.EvalError:
        record(section, [True], src)
    except Exception as exc:
        record(section, [False], src + f" RAW {type(exc).__name__}")
    else:
        record(section, [False], src + " accepted")


def lit(v):
    v = np.asarray(v, dtype=float)
    if v.ndim == 0:
        return f"{float(v):.17g}"
    if v.ndim == 1:
        return "[" + " ".join(f"{x:.17g}" for x in v) + "]"
    return "[" + ";".join(
        " ".join(f"{x:.17g}" for x in row) for row in v) + "]"


def arr_ok(env, name, ref, tol=1e-9):
    ref = np.asarray(ref, dtype=float)
    if env is None or not isinstance(env.get(name), np.ndarray):
        return [False] * (ref.size + 2)
    v = env[name]
    oks = [v.shape == ref.shape] * 2
    if v.shape == ref.shape:
        oks += [bool(abs(a - b) <= tol) if np.isfinite(b)
                else bool(not np.isfinite(a))
                for a, b in zip(v.ravel(), ref.ravel())]
    else:
        oks += [False] * ref.size
    return oks


def scal_ok(env, name, ref, tol=1e-9):
    return arr_ok(env, name, [[ref]], tol)


def str_ok(env, name, ref):
    if env is None:
        return [False]
    v = env.get(name)
    if hasattr(v, "data"):  # StringArray
        v = v.data[0][0] if v.size == 1 else None
    return [v == ref]


# ---- independent MF reference (documented MathWorks formulas) ----
def ref_mf(kind, x, p):
    x = np.asarray(x, dtype=float)
    if kind == "trimf":
        a, b, c = p
        y = np.zeros_like(x)
        if a < b:
            m = (a < x) & (x < b)
            y[m] = (x[m] - a) / (b - a)
        if b < c:
            m = (b < x) & (x < c)
            y[m] = (c - x[m]) / (c - b)
        y[x == b] = 1.0
        if a == b:
            y[x <= b] = np.where(x[x <= b] == b, 1.0, y[x <= b])
            y[(x < b)] = 0.0
            y[x == b] = 1.0
        if b == c:
            y[x == b] = 1.0
        return y
    if kind == "trapmf":
        a, b, c, d = p
        y = np.zeros_like(x)
        if a < b:
            m = (a < x) & (x < b)
            y[m] = (x[m] - a) / (b - a)
        y[(b <= x) & (x <= c)] = 1.0
        if c < d:
            m = (c < x) & (x < d)
            y[m] = (d - x[m]) / (d - c)
        return y
    if kind == "gaussmf":
        s, c = p
        return np.exp(-(x - c) ** 2 / (2 * s ** 2))
    if kind == "gauss2mf":
        s1, c1, s2, c2 = p
        y = np.ones_like(x)
        y[x < c1] = np.exp(-(x[x < c1] - c1) ** 2 / (2 * s1 ** 2))
        y[x > c2] = np.exp(-(x[x > c2] - c2) ** 2 / (2 * s2 ** 2))
        return y
    if kind == "gbellmf":
        a, b, c = p
        return 1.0 / (1.0 + np.abs((x - c) / a) ** (2 * b))
    if kind == "sigmf":
        a, c = p
        return expit(a * (x - c))
    if kind == "dsigmf":
        return ref_mf("sigmf", x, p[:2]) - ref_mf("sigmf", x, p[2:])
    if kind == "psigmf":
        return ref_mf("sigmf", x, p[:2]) * ref_mf("sigmf", x, p[2:])
    if kind == "smf":
        a, b = p
        y = np.zeros_like(x)
        mid = (a + b) / 2
        m = (a <= x) & (x <= mid)
        y[m] = 2 * ((x[m] - a) / (b - a)) ** 2
        m = (mid <= x) & (x <= b)
        y[m] = 1 - 2 * ((x[m] - b) / (b - a)) ** 2
        y[x >= b] = 1.0
        return y
    if kind == "zmf":
        return 1.0 - ref_mf("smf", x, p)
    if kind == "pimf":
        return ref_mf("smf", x, p[:2]) * ref_mf("zmf", x, p[2:])
    raise ValueError(kind)


MF_KINDS = ["trimf", "trapmf", "gaussmf", "gauss2mf", "gbellmf",
            "sigmf", "dsigmf", "psigmf", "pimf", "smf", "zmf"]


def rand_params(rng, kind):
    c = rng.uniform(-3, 3)
    w = rng.uniform(0.3, 2.5, size=4)
    if kind == "trimf":
        return [c - w[0], c, c + w[1]]
    if kind == "trapmf":
        return [c - w[0] - w[1], c - w[1], c + w[2],
                c + w[2] + w[3]]
    if kind == "gaussmf":
        return [w[0], c]
    if kind == "gauss2mf":
        return [w[0], c - w[1], w[2], c + w[3]]
    if kind == "gbellmf":
        return [w[0], rng.uniform(0.5, 4), c]
    if kind == "sigmf":
        return [rng.uniform(0.5, 4) * rng.choice([-1, 1]), c]
    if kind in ("dsigmf", "psigmf"):
        return [rng.uniform(0.5, 4), c - w[0],
                rng.uniform(0.5, 4), c + w[1]]
    if kind == "pimf":
        return [c - w[0] - w[1], c - w[1], c + w[2],
                c + w[2] + w[3]]
    return [c - w[0], c + w[1]]  # smf / zmf


def fuzz_mfs(rng):
    for kind in MF_KINDS:
        for _ in range(14):
            p = rand_params(rng, kind)
            x = rng.uniform(-6, 6, size=40)
            src = f"y={kind}({lit(x)},{lit(p)});"
            case("mf_formulas", src,
                 lambda e, x=x, p=p, k=kind: arr_ok(
                     e, "y", ref_mf(k, x, p).reshape(1, -1), 1e-12),
                 f"{kind} {p}")
        # matrix shape preservation + column input
        p = rand_params(rng, kind)
        x = rng.uniform(-6, 6, size=(3, 4))
        case("mf_formulas",
             f"y={kind}({lit(x)},{lit(p)});",
             lambda e, x=x, p=p, k=kind: arr_ok(
                 e, "y", ref_mf(k, x, p), 1e-12), f"{kind} matrix")
        xc = rng.uniform(-6, 6, size=7)
        case("mf_formulas",
             f"y={kind}({lit(xc.reshape(-1, 1))},{lit(p)});",
             lambda e, x=xc, p=p, k=kind: arr_ok(
                 e, "y", ref_mf(k, x, p).reshape(-1, 1), 1e-12),
             f"{kind} column")
    # documented edge / shoulder cases (exact values)
    edges = [
        ("trimf", [0, 0, 5], [-1, 0, 2.5, 5, 6],
         [0, 1, 0.5, 0, 0]),
        ("trimf", [0, 5, 5], [0, 2.5, 5, 6], [0, 0.5, 1, 0]),
        ("trapmf", [0, 0, 5, 10], [-1, 0, 5, 7.5, 10],
         [0, 1, 1, 0.5, 0]),
        ("trapmf", [0, 5, 10, 10], [2.5, 10, 11], [0.5, 1, 0]),
        ("gaussmf", [1, 0], [0], [1]),
        ("sigmf", [2, 0], [0], [0.5]),
        ("smf", [0, 10], [0, 5, 10], [0, 0.5, 1]),
        ("zmf", [0, 10], [0, 5, 10], [1, 0.5, 0]),
        ("gbellmf", [2, 2, 0], [0, 2], [1, 0.5]),
        ("gauss2mf", [1, 0, 1, 4], [0, 2, 4], [1, 1, 1]),
        ("pimf", [0, 5, 10, 15], [5, 7.5, 10], [1, 1, 1]),
    ]
    for kind, p, x, y in edges:
        case("mf_edges", f"y={kind}({lit(x)},{lit(p)});",
             lambda e, y=y: arr_ok(e, "y", [y], 1e-12),
             f"{kind} edge {p}")
    for src in ("y=trimf([1 2],[0 1]);", "y=gaussmf([1 2],[1]);",
                "y=trapmf([1 2],[0 1 2]);",
                "y=smf([1 2],[0 1 2]);",
                "y=evalmf([1 2],[0 1 2],'nosuchmf');",
                "y=evalmf([1 2],[0 1],'trimf');"):
        invalid("invalid", src)
    # evalmf documented order evalmf(x, params, type)
    for kind in MF_KINDS:
        p = rand_params(rng, kind)
        x = rng.uniform(-6, 6, size=20)
        case("evalmf",
             f"y=evalmf({lit(x)},{lit(p)},'{kind}');",
             lambda e, x=x, p=p, k=kind: arr_ok(
                 e, "y", ref_mf(k, x, p).reshape(1, -1), 1e-12),
             f"evalmf {kind}")


def fuzz_defaults(rng):
    case("fis_defaults",
         "f=mamfis();n=f.Name;t=f.Type;a=f.AndMethod;o=f.OrMethod;"
         "i=f.ImpMethod;g=f.AggMethod;d=f.DefuzzificationMethod;"
         "ni=numel(f.Inputs);no=numel(f.Outputs);"
         "nr=numel(f.Rules);c=class(f);",
         lambda e: str_ok(e, "t", "mamdani")
         + str_ok(e, "a", "min") + str_ok(e, "o", "max")
         + str_ok(e, "i", "min") + str_ok(e, "g", "max")
         + str_ok(e, "d", "centroid")
         + scal_ok(e, "ni", 0) + scal_ok(e, "no", 0)
         + scal_ok(e, "nr", 0) + str_ok(e, "c", "mamfis")
         + [isinstance(e.get("n"), str) and len(e["n"]) > 0]
         if e else [False] * 17, "mamfis defaults")
    case("fis_defaults",
         "f=sugfis();t=f.Type;a=f.AndMethod;o=f.OrMethod;"
         "i=f.ImpMethod;g=f.AggMethod;d=f.DefuzzificationMethod;"
         "c=class(f);",
         lambda e: str_ok(e, "t", "sugeno")
         + str_ok(e, "a", "prod") + str_ok(e, "o", "probor")
         + str_ok(e, "i", "prod") + str_ok(e, "g", "sum")
         + str_ok(e, "d", "wtaver") + str_ok(e, "c", "sugfis")
         if e else [False] * 7, "sugfis defaults")
    case("fis_defaults",
         "f=mamfis('Name','tipper','AndMethod','prod',"
         "'DefuzzificationMethod','bisector');n=f.Name;"
         "a=f.AndMethod;d=f.DefuzzificationMethod;",
         lambda e: str_ok(e, "n", "tipper")
         + str_ok(e, "a", "prod") + str_ok(e, "d", "bisector")
         if e else [False] * 3, "mamfis name-value")
    case("fis_defaults",
         "f=mamfis();f.AndMethod='prod';a=f.AndMethod;"
         "f.Name='mine';n=f.Name;",
         lambda e: str_ok(e, "a", "prod") + str_ok(e, "n", "mine")
         if e else [False] * 2, "property assignment")
    for src in ("f=mamfis('AndMethod','nosuch');",
                "f=mamfis('DefuzzificationMethod','wtaver');",
                "f=sugfis('DefuzzificationMethod','centroid');",
                "f=mamfis('NosuchOption',1);"):
        invalid("invalid", src)


# ---- FIS spec -> MATLAB source + independent reference ----
def fis_source(spec):
    ctor = "mamfis" if spec["type"] == "mamdani" else "sugfis"
    opts = []
    for k in ("AndMethod", "OrMethod", "ImpMethod", "AggMethod",
              "DefuzzificationMethod"):
        if k in spec:
            opts.append(f"'{k}','{spec[k]}'")
    src = f"f={ctor}({','.join(opts)});"
    for i, (lo, hi, mfs) in enumerate(spec["inputs"]):
        src += f"f=addInput(f,[{lo} {hi}],'Name','in{i+1}');"
        for j, (kind, p) in enumerate(mfs):
            src += (f"f=addMF(f,'in{i+1}','{kind}',{lit(p)},"
                    f"'Name','m{j+1}');")
    lo, hi, mfs = spec["output"]
    src += f"f=addOutput(f,[{lo} {hi}],'Name','out1');"
    for j, (kind, p) in enumerate(mfs):
        src += (f"f=addMF(f,'out1','{kind}',{lit(p)},"
                f"'Name','o{j+1}');")
    rules = np.array(spec["rules"], dtype=float)
    src += f"f=addrule(f,{lit(rules)});"
    return src


def ref_eval(spec, X):
    """Independent inference; X rows are data points."""
    X = np.atleast_2d(np.asarray(X, dtype=float))
    out = []
    lo, hi, omfs = spec["output"]
    grid = np.linspace(lo, hi, 20001)
    for row in X:
        # antecedent degrees per input per MF
        degs = []
        for i, (_, _, mfs) in enumerate(spec["inputs"]):
            degs.append([float(ref_mf(k, np.array([row[i]]), p)[0])
                         for k, p in mfs])
        firing, cons_idx, weights = [], [], []
        for rule in spec["rules"]:
            ni = len(spec["inputs"])
            ant, con, w, conn = rule[:ni], rule[ni], rule[ni + 1], \
                rule[ni + 2]
            vals = []
            for i, a in enumerate(ant):
                if a == 0:
                    continue
                d = degs[i][abs(int(a)) - 1]
                vals.append(1 - d if a < 0 else d)
            if not vals:
                fire = 1.0
            elif conn == 2:  # OR
                if spec.get("OrMethod",
                            "max" if spec["type"] == "mamdani"
                            else "probor") == "probor":
                    fire = 1 - np.prod([1 - v for v in vals])
                else:
                    fire = max(vals)
            else:  # AND
                if spec.get("AndMethod",
                            "min" if spec["type"] == "mamdani"
                            else "prod") == "prod":
                    fire = float(np.prod(vals))
                else:
                    fire = min(vals)
            firing.append(fire * w)
            cons_idx.append(int(con) - 1)
            weights.append(w)
        firing = np.array(firing)
        if spec["type"] == "sugeno":
            z = []
            for ci in cons_idx:
                kind, p = omfs[ci]
                if kind == "constant":
                    z.append(p[0])
                else:  # linear
                    z.append(float(np.dot(p[:-1], row) + p[-1]))
            z = np.array(z)
            if spec.get("DefuzzificationMethod", "wtaver") == "wtsum":
                out.append(float(np.sum(firing * z)))
            else:
                out.append(float(np.sum(firing * z)
                                 / np.sum(firing))
                           if np.sum(firing) > 0 else np.nan)
            continue
        agg = np.zeros_like(grid)
        for fire, ci in zip(firing, cons_idx):
            kind, p = omfs[ci]
            mu = ref_mf(kind, grid, p)
            if spec.get("ImpMethod", "min") == "prod":
                implied = fire * mu
            else:
                implied = np.minimum(fire, mu)
            m = spec.get("AggMethod", "max")
            if m == "sum":
                agg = agg + implied
            elif m == "probor":
                agg = agg + implied - agg * implied
            else:
                agg = np.maximum(agg, implied)
        if np.max(agg) <= 0:
            out.append(np.nan)
            continue
        d = spec.get("DefuzzificationMethod", "centroid")
        if d == "centroid":
            out.append(float(np.sum(grid * agg) / np.sum(agg)))
        elif d == "bisector":
            cum = np.cumsum(agg)
            out.append(float(grid[np.searchsorted(
                cum, cum[-1] / 2)]))
        else:
            peak = grid[agg >= np.max(agg) - 1e-12]
            out.append(float({"mom": np.mean(peak),
                              "som": peak[0],
                              "lom": peak[-1]}[d]))
    return np.array(out).reshape(-1, 1)


def rand_spec(rng, ftype):
    ni = int(rng.integers(1, 3))
    inputs = []
    for _ in range(ni):
        nmf = int(rng.integers(2, 4))
        centers = np.linspace(0, 10, nmf)
        mfs = []
        for c in centers:
            kind = rng.choice(["trimf", "trapmf", "gaussmf"])
            if kind == "trimf":
                p = [c - 5, c, c + 5]
            elif kind == "trapmf":
                p = [c - 5, c - 1.5, c + 1.5, c + 5]
            else:
                p = [2.0, c]
            mfs.append((kind, [float(v) for v in p]))
        inputs.append((0.0, 10.0, mfs))
    if ftype == "mamdani":
        omfs = [("trimf", [-5.0, 0.0, 5.0]),
                ("trimf", [0.0, 5.0, 10.0]),
                ("trapmf", [5.0, 8.0, 12.0, 15.0])]
        spec = {"type": ftype, "inputs": inputs,
                "output": (0.0, 15.0, omfs)}
        if rng.random() < 0.5:
            spec["AndMethod"] = str(rng.choice(["min", "prod"]))
            spec["ImpMethod"] = str(rng.choice(["min", "prod"]))
            spec["AggMethod"] = str(rng.choice(
                ["max", "sum", "probor"]))
            spec["OrMethod"] = str(rng.choice(["max", "probor"]))
    else:
        omfs = [("constant", [float(rng.uniform(-5, 5))]),
                ("linear", [float(v) for v in
                            rng.uniform(-1, 1, size=ni + 1)]),
                ("constant", [float(rng.uniform(5, 15))])]
        spec = {"type": ftype, "inputs": inputs,
                "output": (0.0, 15.0, omfs)}
        if rng.random() < 0.4:
            spec["DefuzzificationMethod"] = "wtsum"
            spec["AndMethod"] = str(rng.choice(["min", "prod"]))
    nr = int(rng.integers(2, 6))
    rules = []
    for _ in range(nr):
        ant = []
        for i in range(ni):
            a = int(rng.integers(0, len(inputs[i][2]) + 1))
            if a and rng.random() < 0.15:
                a = -a
            ant.append(a)
        if all(a == 0 for a in ant):
            ant[0] = 1
        rules.append(ant + [int(rng.integers(1, 4)),
                            float(rng.choice([1.0, 1.0, 0.5, 0.25])),
                            int(rng.choice([1, 1, 2]))])
    spec["rules"] = rules
    return spec


def fuzz_evalfis(rng):
    for ftype in ("mamdani", "sugeno"):
        for _ in range(16):
            spec = rand_spec(rng, ftype)
            ni = len(spec["inputs"])
            X = rng.uniform(0, 10, size=(5, ni))
            src = fis_source(spec) + f"y=evalfis(f,{lit(X)});"
            tol = 5e-3 * 15 if ftype == "mamdani" else 1e-9
            case(f"evalfis_{ftype}", src,
                 lambda e, s=spec, X=X, t=tol: arr_ok(
                     e, "y", ref_eval(s, X), t),
                 f"{ftype} ni={ni} rules={len(spec['rules'])}")
    # defuzzification methods on a fixed mamdani FIS
    base = {"type": "mamdani",
            "inputs": [(0.0, 10.0, [("trimf", [0.0, 0.0, 10.0]),
                                    ("trimf", [0.0, 10.0, 10.0])])],
            "output": (0.0, 15.0, [("trimf", [0.0, 5.0, 10.0]),
                                   ("trapmf",
                                    [5.0, 8.0, 12.0, 15.0])]),
            "rules": [[1, 1, 1, 1], [2, 2, 1, 1]]}
    for d in ("centroid", "bisector", "mom", "som", "lom"):
        spec = dict(base, DefuzzificationMethod=d)
        X = np.linspace(0, 10, 6).reshape(-1, 1)
        tol = 5e-3 * 15 if d == "centroid" else 2e-2 * 15
        case("evalfis_defuzz",
             fis_source(spec) + f"y=evalfis(f,{lit(X)});",
             lambda e, s=spec, X=X, t=tol: arr_ok(
                 e, "y", ref_eval(s, X), t), f"defuzz {d}")
    # analytic: single symmetric rule, full firing -> centre
    spec = {"type": "mamdani",
            "inputs": [(0.0, 10.0, [("trimf", [0.0, 5.0, 10.0])])],
            "output": (0.0, 10.0, [("trimf", [2.0, 5.0, 8.0])]),
            "rules": [[1, 1, 1, 1]]}
    case("evalfis_mamdani",
         fis_source(spec) + "y=evalfis(f,5);",
         lambda e: scal_ok(e, "y", 5.0, 1e-9), "symmetric centre")
    # no rule fires -> NaN (both types)
    for ftype, omfs in (("mamdani", [("trimf", [0.0, 5.0, 10.0])]),
                        ("sugeno", [("constant", [3.0])])):
        spec = {"type": ftype,
                "inputs": [(0.0, 10.0,
                            [("trimf", [0.0, 5.0, 10.0])])],
                "output": (0.0, 10.0, omfs),
                "rules": [[1, 1, 1, 1]]}
        case("evalfis_nofire",
             fis_source(spec) + "y=evalfis(f,20);",
             lambda e: scal_ok(e, "y", np.nan), f"{ftype} no fire")
    # string rules: &, |, weight; and legacy addvar/addmf equivalence
    src = ("f=mamfis();f=addInput(f,[0 10],'Name','service');"
           "f=addMF(f,'service','trimf',[0 0 5],'Name','poor');"
           "f=addMF(f,'service','trimf',[5 10 10],'Name','great');"
           "f=addInput(f,[0 10],'Name','food');"
           "f=addMF(f,'food','trimf',[0 0 5],'Name','rancid');"
           "f=addMF(f,'food','trimf',[5 10 10],'Name','delicious');"
           "f=addOutput(f,[0 30],'Name','tip');"
           "f=addMF(f,'tip','trimf',[0 5 10],'Name','cheap');"
           "f=addMF(f,'tip','trimf',[10 15 20],'Name','average');"
           "f=addMF(f,'tip','trimf',[20 25 30],'Name','generous');"
           "f=addRule(f,\"service==poor | food==rancid => "
           "tip=cheap\");"
           "f=addRule(f,\"service==great & food==delicious => "
           "tip=generous (0.5)\");"
           "nr=numel(f.Rules);y=evalfis(f,[0 0;10 10;5 5]);")
    spec = {"type": "mamdani",
            "inputs": [(0.0, 10.0, [("trimf", [0.0, 0.0, 5.0]),
                                    ("trimf", [5.0, 10.0, 10.0])]),
                       (0.0, 10.0, [("trimf", [0.0, 0.0, 5.0]),
                                    ("trimf", [5.0, 10.0, 10.0])])],
            "output": (0.0, 30.0, [("trimf", [0.0, 5.0, 10.0]),
                                   ("trimf", [10.0, 15.0, 20.0]),
                                   ("trimf", [20.0, 25.0, 30.0])]),
            "rules": [[1, 1, 1, 1, 2], [2, 2, 3, 0.5, 1]]}
    X = np.array([[0.0, 0.0], [10.0, 10.0], [5.0, 5.0]])
    case("string_rules", src,
         lambda e: (scal_ok(e, "nr", 2)
                    + arr_ok(e, "y", ref_eval(spec, X), 5e-3 * 30))
         if e else [False] * 8, "tipper string rules")
    legacy = ("f=mamfis();f=addvar(f,'input','service',[0 10]);"
              "f=addmf(f,'input',1,'poor','trimf',[0 0 5]);"
              "f=addmf(f,'input',1,'great','trimf',[5 10 10]);"
              "f=addvar(f,'output','tip',[0 30]);"
              "f=addmf(f,'output',1,'cheap','trimf',[0 5 10]);"
              "f=addmf(f,'output',1,'generous','trimf',[20 25 30]);"
              "f=addrule(f,[1 1 1 1;2 2 1 1]);"
              "y=evalfis(f,[0;10;2.5]);"
              "n=f.Inputs(1).Name;r=f.Inputs(1).Range;"
              "m=f.Inputs(1).MembershipFunctions(2).Name;"
              "p=f.Inputs(1).MembershipFunctions(2).Parameters;")
    spec2 = {"type": "mamdani",
             "inputs": [(0.0, 10.0, [("trimf", [0.0, 0.0, 5.0]),
                                     ("trimf", [5.0, 10.0, 10.0])])],
             "output": (0.0, 30.0, [("trimf", [0.0, 5.0, 10.0]),
                                    ("trimf", [20.0, 25.0, 30.0])]),
             "rules": [[1, 1, 1, 1], [2, 2, 1, 1]]}
    case("legacy_api", legacy,
         lambda e: (arr_ok(e, "y",
                           ref_eval(spec2,
                                    [[0.0], [10.0], [2.5]]),
                           5e-3 * 30)
                    + str_ok(e, "n", "service")
                    + arr_ok(e, "r", [[0, 10]])
                    + str_ok(e, "m", "great")
                    + arr_ok(e, "p", [[5, 10, 10]]))
         if e else [False] * 16, "legacy addvar/addmf/addrule")
    # build-API bookkeeping: counts, rm* functions
    case("build_api",
         "f=mamfis();f=addInput(f,[0 10],'Name','a');"
         "f=addInput(f,[0 1],'Name','b');"
         "f=addMF(f,'a','trimf',[0 5 10],'Name','mid');"
         "f=addMF(f,'a','gaussmf',[2 5],'Name','g');"
         "f=addOutput(f,[0 1],'Name','o');"
         "f=addMF(f,'o','trimf',[0 0.5 1],'Name','half');"
         "ni=numel(f.Inputs);nm=numel(f.Inputs(1)."
         "MembershipFunctions);"
         "f=rmMF(f,'a','g');nm2=numel(f.Inputs(1)."
         "MembershipFunctions);"
         "f=rmInput(f,'b');ni2=numel(f.Inputs);"
         "f=addRule(f,\"a==mid => o=half\");"
         "nr=numel(f.Rules);f=rmRule(f,1);nr2=numel(f.Rules);"
         "f=rmOutput(f,'o');no=numel(f.Outputs);",
         lambda e: sum((scal_ok(e, k, v) for k, v in
                        [("ni", 2), ("nm", 2), ("nm2", 1),
                         ("ni2", 1), ("nr", 1), ("nr2", 0),
                         ("no", 0)]), [])
         if e else [False] * 21, "add/rm bookkeeping")
    for src in (
            "f=mamfis();f=addInput(f,[10 0],'Name','a');",
            "f=mamfis();f=addInput(f,[0 10],'Name','a');"
            "f=addMF(f,'nosuch','trimf',[0 5 10],'Name','m');",
            "f=mamfis();f=addInput(f,[0 10],'Name','a');"
            "f=addMF(f,'a','nosuchmf',[0 5 10],'Name','m');",
            "f=mamfis();f=addInput(f,[0 10],'Name','a');"
            "f=addMF(f,'a','trimf',[0 5],'Name','m');",
            "f=mamfis();f=addInput(f,[0 10],'Name','a');"
            "f=addMF(f,'a','constant',[3],'Name','m');",
            "f=mamfis();f=addInput(f,[0 10],'Name','a');"
            "f=addMF(f,'a','trimf',[0 5 10],'Name','m');"
            "f=addOutput(f,[0 1],'Name','o');"
            "f=addMF(f,'o','trimf',[0 0.5 1],'Name','h');"
            "f=addRule(f,\"a==nosuch => o=h\");",
            "f=mamfis();f=addInput(f,[0 10],'Name','a');"
            "f=addMF(f,'a','trimf',[0 5 10],'Name','m');"
            "f=addOutput(f,[0 1],'Name','o');"
            "f=addMF(f,'o','trimf',[0 0.5 1],'Name','h');"
            "y=evalfis(f,[1 2]);",
            "f=mamfis();f=addvar(f,'input','a',[0 10]);"
            "f=addmf(f,'input',2,'m','trimf',[0 5 10]);",
            "x=defuzz([0 1 2],[0 1 0],'nosuch');",
            "x=defuzz([0 1],[0 1 0],'centroid');"):
        invalid("invalid", src)


def fuzz_defuzz_misc(rng):
    for _ in range(10):
        x = np.sort(rng.uniform(0, 10, size=101))
        mu = ref_mf("trapmf", x, [2, 4, 6, 8]) \
            * rng.uniform(0.5, 1)
        # add a second bump so mom/som/lom are nontrivial
        mu = np.maximum(mu, 0.8 * ref_mf("trimf", x, [7, 8.5, 10]))
        cent = np.sum(x * mu) / np.sum(mu)
        cum = np.cumsum(mu)
        bis = x[np.searchsorted(cum, cum[-1] / 2)]
        peak = x[mu >= np.max(mu) - 1e-12]
        refs = {"centroid": cent, "bisector": bis,
                "mom": np.mean(peak), "som": peak[0],
                "lom": peak[-1]}
        for d, ref in refs.items():
            case("defuzz",
                 f"y=defuzz({lit(x)},{lit(mu)},'{d}');",
                 lambda e, r=ref: scal_ok(e, "y", r, 0.15),
                 f"defuzz {d}")
    # showrule / getfis / setfis / plotmf / gensurf numeric core
    base = ("f=mamfis('Name','tip');"
            "f=addInput(f,[0 10],'Name','service');"
            "f=addMF(f,'service','trimf',[0 0 5],'Name','poor');"
            "f=addMF(f,'service','trimf',[5 10 10],'Name','great');"
            "f=addOutput(f,[0 30],'Name','tip');"
            "f=addMF(f,'tip','trimf',[0 5 10],'Name','cheap');"
            "f=addMF(f,'tip','trimf',[20 25 30],'Name','generous');"
            "f=addrule(f,[1 1 1 1;2 2 1 1]);")
    case("misc_api", base + "r=showrule(f);n=numel(r);",
         lambda e: scal_ok(e, "n", 2) if e else [False] * 3,
         "showrule count")
    case("misc_api",
         base + "n=getfis(f,'name');f=setfis(f,'name','newtip');"
         "n2=getfis(f,'name');a=getfis(f,'andmethod');",
         lambda e: str_ok(e, "n", "tip") + str_ok(e, "n2", "newtip")
         + str_ok(e, "a", "min") if e else [False] * 3,
         "getfis/setfis")
    case("misc_api",
         base + "[x,y]=plotmf(f,'input',1);nx=numel(x);"
         "mx=max(max(y));lo=min(min(y));",
         lambda e: [e["nx"][0, 0] >= 10] + scal_ok(e, "mx", 1, 1e-9)
         + scal_ok(e, "lo", 0, 1e-9) if e else [False] * 7,
         "plotmf data")
    spec = {"type": "mamdani",
            "inputs": [(0.0, 10.0, [("trimf", [0.0, 0.0, 5.0]),
                                    ("trimf", [5.0, 10.0, 10.0])]),
                       (0.0, 10.0, [("trimf", [0.0, 0.0, 5.0]),
                                    ("trimf", [5.0, 10.0, 10.0])])],
            "output": (0.0, 30.0, [("trimf", [0.0, 5.0, 10.0]),
                                   ("trimf", [20.0, 25.0, 30.0])]),
            "rules": [[1, 1, 1, 1, 1], [2, 2, 2, 1, 1]]}
    src = fis_source(spec) + "[X,Y,Z]=gensurf(f);sz=size(Z);"
    case("gensurf", src,
         lambda e: arr_ok(e, "sz", [[15, 15]]) if e
         else [False] * 4, "gensurf default 15x15")
    src = fis_source(spec) + "[X,Y,Z]=gensurf(f,[1 2],1,5);"
    # Z(i,j) = eval at (X(i,j), Y(i,j)); check corners vs reference
    pts = np.array([[0.0, 0.0], [10.0, 10.0], [10.0, 0.0],
                    [0.0, 10.0]])
    refs = ref_eval(spec, pts).ravel()
    case("gensurf", src + "a=Z(1,1);b=Z(5,5);c=Z(1,5);d=Z(5,1);",
         lambda e, r=refs: sum(
             (scal_ok(e, k, v, 5e-3 * 30)
              for k, v in zip("abcd", r)), [])
         if e else [False] * 12, "gensurf corners")
    case("bare_ctor", "f=mamfis;t=f.Type;",
         lambda e: str_ok(e, "t", "mamdani"), "bare mamfis")
    case("bare_ctor", "f=sugfis;t=f.Type;",
         lambda e: str_ok(e, "t", "sugeno"), "bare sugfis")
    # documented names not built in this step (catalogue probes)
    for name in ("anfis", "genfis", "fcm", "subclust",
                 "mamfistype2", "writefis", "readfis"):
        case("not_built", f"x=exist('{name}');",
             lambda e: scal_ok(e, "x", 5), f"exist {name}")


def main():
    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        fuzz_mfs(rng)
        fuzz_defaults(rng)
        fuzz_evalfis(rng)
        fuzz_defuzz_misc(rng)
    tot_cases = sum(v[0] for v in STATS.values())
    tot_el = sum(v[1] for v in STATS.values())
    tot_bad = sum(v[2] for v in STATS.values())
    for sec in sorted(STATS):
        c, el, bad = STATS[sec]
        print(f"{sec}: cases={c} elements={el} mismatched={bad}")
    print(f"TOTAL cases={tot_cases} elements={tot_el} "
          f"mismatched={tot_bad} new_pass={NEW_PASS[0]}")
    for sec, label, bad, el in EXAMPLES:
        print(f"  EX {sec} [{bad}/{el}] {label[:160]}")


if __name__ == "__main__":
    main()
