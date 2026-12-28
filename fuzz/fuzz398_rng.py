#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 398 Lane 2: differential fuzz of the core RNG family
(rand/randn/randi/randperm/rng, legacy rand('seed'/'state'),
RandStream, sobolset/haltonset/net/scramble, lhsnorm).

Why this family: catalogue headers fuzz274-fuzz394 were checked;
polynomials were step 294 and interpolation step 298, distribution
pdf/cdf/inv/*rnd steps 274/342 and randsample/datasample step 174,
but the core generators and rng seeding contract appear in none of
them.  This is their first pass.

References: the documented MathWorks contract plus probability
theory and SciPy.  rand is uniform on (0,1), randn standard normal,
randi uniform integers on [imin,imax], randperm a uniform random
permutation (row vector, k-subset form unique); sizes come as n,
m,n,..., or a size vector, zero dimensions allowed; a datatype
argument 'single'/'double' (randi also integer classes) or
'like',p sets the class; arrays fill in column-major stream order,
so rand(2,3) equals reshape(rand(1,6),2,3) under the same seed;
rng(seed) with 0 <= seed < 2^32, rng(seed,generator) for the
documented generators, rng('default') is twister seed 0,
rng('shuffle') seeds from the clock, every rng form returns the
PREVIOUS settings structure with fields Type/Seed/State, and
rng(s) restores the exact stream position saved in s.  Halton
points are radical inverses in prime bases (defaults Skip=1000,
Leap=100); Sobol points form a (t,s)-sequence in [0,1)^d with
first point zero and dyadic stratification (defaults Skip=0,
Leap=0).  lhsnorm(mu,sigma,n) is a Latin-hypercube sample from
the multivariate normal; with 'smooth','off' and d=1 the values
are exactly mu+sigma*norminv((k+0.5)/n), k=0..n-1.

Counting: one element = one compared scalar (value, shape entry,
field, class, moment or bin check); an error instead of a value
mismatches every expected element; invalid inputs must raise
EvalError, a raw Python leak is a mismatch.  Distribution checks
use 6-sigma bounds on seeded samples.  The generator algorithm
itself is NOT compared with MATLAB's twister values: Taraz
documents its own stream, so only contract properties count.
"""
import math
import random
import sys

import numpy as np
from scipy.stats import norm as sp_norm

import mr

SEEDS = [398398, 2718, 42]
STATS = {}
EXAMPLES = []
NEW_PASS = [0]  # passing elements that need ext_fuzz398 names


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


def invalid(section, src):
    try:
        run(src)
    except mr.EvalError:
        record(section, [True], src)
    except Exception as exc:
        record(section, [False], src + f" RAW {type(exc).__name__}")
    else:
        record(section, [False], src + " accepted")


def arr_ok(env, name, shape, pred):
    if env is None:
        n = int(np.prod(shape)) if shape else 1
        return [False] * (n + len(shape))
    v = env[name]
    if not isinstance(v, np.ndarray):
        return [False] * (int(np.prod(shape)) + len(shape))
    want = tuple(shape)
    while len(want) > 2 and want[-1] == 1:
        want = want[:-1]  # MATLAB drops trailing singletons
    oks = [v.shape == want] * len(shape)
    oks += [bool(pred(x)) for x in v.ravel()]
    if v.size != int(np.prod(shape)):
        oks += [False] * abs(v.size - int(np.prod(shape)))
    return oks


def main():
    for seed in SEEDS:
        R = random.Random(seed)

        # ---- 1. size forms and support ----
        for trial in range(60):
            m, n = R.randint(0, 6), R.randint(0, 6)
            form = R.choice(["mn", "vec", "sq", "nd"])
            if form == "mn":
                src, shape = f"rand({m},{n})", (m, n)
            elif form == "vec":
                src, shape = f"rand([{m} {n}])", (m, n)
            elif form == "sq":
                src, shape = f"rand({m})", (m, m)
            else:
                p = R.randint(1, 3)
                src, shape = f"rand({m},{n},{p})", (m, n, p)
            case("rand-shapes", f"rng({seed + trial});x={src};",
                 lambda e, s=shape: arr_ok(
                     e, "x", s, lambda v: 0.0 < v < 1.0))
            case("randn-shapes",
                 f"rng({seed + trial});x=randn({m},{n});",
                 lambda e, s=(m, n): arr_ok(
                     e, "x", s, lambda v: math.isfinite(v)))
            lo, hi = R.randint(-20, 0), R.randint(1, 30)
            case("randi-shapes",
                 f"rng({seed + trial});x=randi([{lo} {hi}],{m},{n});",
                 lambda e, s=(m, n), lo=lo, hi=hi: arr_ok(
                     e, "x", s,
                     lambda v: v == int(v) and lo <= v <= hi))

        # ---- 2. reproducibility and stream order ----
        for trial in range(40):
            s = R.randint(0, 10 ** 6)
            gen = R.choice(["rand(3,4)", "randn(3,4)",
                            "randi(50,3,4)", "randperm(12)"])
            case("repro", f"rng({s});a={gen};rng({s});b={gen};",
                 lambda e: [bool(np.array_equal(e["a"], e["b"]))]
                 * 12 if e else [False] * 12)
            case("repro-diff",
                 f"rng({s});a=rand(1,8);rng({s + 1});b=rand(1,8);",
                 lambda e: [not np.array_equal(e["a"], e["b"])] * 8
                 if e else [False] * 8)
            # scalar-by-scalar equals one vector draw
            g = R.choice(["rand", "randn"])
            case("scalar-stream",
                 f"rng({s});a=[{g} {g} {g}];rng({s});b={g}(1,3);",
                 lambda e: [bool(np.array_equal(e["a"], e["b"]))]
                 * 3 if e else [False] * 3)
            # column-major fill: rand(2,3) == reshape(rand(1,6),2,3)
            g = R.choice(["rand", "randn", "randi(99,"])
            if g.endswith(","):
                a, b = "randi(99,2,3)", "reshape(randi(99,1,6),2,3)"
            else:
                a, b = f"{g}(2,3)", f"reshape({g}(1,6),2,3)"
            case("fill-order", f"rng({s});a={a};rng({s});b={b};",
                 lambda e: [bool(np.array_equal(e["a"], e["b"]))]
                 * 6 if e else [False] * 6, label=f"fill {a}")

        # ---- 3. distributions (6-sigma bounds) ----
        N = 20000
        case("dist-rand", f"rng({seed});x=rand(1,{N});",
             lambda e: dist_uniform(e, N))
        case("dist-randn", f"rng({seed});x=randn(1,{N});",
             lambda e: dist_normal(e, N))
        case("dist-randi", f"rng({seed});x=randi(6,1,{N});",
             lambda e: dist_randi(e, N))
        for trial in range(30):
            n = R.randint(2, 30)
            k = R.randint(0, n)
            case("randperm",
                 f"rng({seed + trial});x=randperm({n},{k});",
                 lambda e, n=n, k=k: perm_ok(e, n, k))
        case("dist-randperm-pos",
             f"rng({seed});x=zeros(1,8);"
             "for t=1:4000; p=randperm(8); x(p(1))=x(p(1))+1; end",
             lambda e: freq_ok(e, 4000, 8))

        # ---- 4. rng contract ----
        rng_contract(seed, R)

        # ---- 5. datatype forms ----
        for form, dt in [("'single'", np.float32),
                         ("'double'", np.float64)]:
            for g in ["rand", "randn"]:
                case("datatype",
                     f"rng({seed});x={g}(2,3,{form});",
                     lambda e, dt=dt: class_ok(e, dt, 6),
                     label=f"{g}(2,3,{form})")
                case("datatype",
                     f"rng({seed});x={g}({form});",
                     lambda e, dt=dt: class_ok(e, dt, 1),
                     label=f"{g}({form})")
            case("datatype", f"rng({seed});x=randi(9,2,3,{form});",
                 lambda e, dt=dt: class_ok(e, dt, 6),
                 label=f"randi(9,2,3,{form})")
        for cls, dt in [("'int32'", np.int32), ("'uint8'", np.uint8),
                        ("'int16'", np.int16)]:
            case("datatype", f"rng({seed});x=randi(9,2,3,{cls});",
                 lambda e, dt=dt: class_ok(e, dt, 6),
                 label=f"randi(9,2,3,{cls})")
        for g in ["rand", "randn"]:
            case("datatype",
                 f"rng({seed});x={g}(2,2,'like',single(1));",
                 lambda e: class_ok(e, np.float32, 4),
                 label=f"{g} like single")
            case("datatype", f"rng({seed});x={g}('like',1);",
                 lambda e: class_ok(e, np.float64, 1),
                 label=f"{g} like double scalar")
        case("datatype", f"rng({seed});x=randi(9,'like',int32(1));",
             lambda e: class_ok(e, np.int32, 1),
             label="randi like int32")

        # ---- 6. legacy forms ----
        case("legacy", f"rand('seed',{seed});a=rand(1,4);"
                       f"rand('seed',{seed});b=rand(1,4);",
             lambda e: [bool(np.array_equal(e["a"], e["b"]))] * 4
             if e else [False] * 4)
        case("legacy", "x=rand('state');",
             lambda e: [isinstance(e["x"], np.ndarray)
                        and e["x"].size > 0] * 4
             if e else [False] * 4, label="rand('state') query")
        case("legacy", "x=randn('state');",
             lambda e: [isinstance(e["x"], np.ndarray)
                        and e["x"].size > 0] * 4
             if e else [False] * 4, label="randn('state') query")

        # ---- 7. new names (ext_fuzz398) ----
        new_names(seed, R)

        # ---- 8. stream-argument forms (core, catalogue) ----
        # Reference corrected at step 401: randperm(s,9) is a
        # permutation of 1:9 (size 9, as perm_ok above already
        # requires shape (1,k)), not a 3-element draw; the
        # original generic size==3 check was a harness error,
        # not a Taraz defect.  Element count is unchanged.
        for src in ["s=RandStream('mt19937ar','Seed',1);x=rand(s,1,3);",
                    "s=RandStream('mt19937ar','Seed',1);x=randn(s,1,3);",
                    "s=RandStream('mt19937ar','Seed',1);x=randi(s,9,1,3);"]:
            case("stream-arg", src,
                 lambda e: [isinstance(e["x"], np.ndarray)
                            and e["x"].size == 3] * 3
                 if e else [False] * 3, label=src.split(";")[1])
        case("stream-arg",
             "s=RandStream('mt19937ar','Seed',1);x=randperm(s,9);",
             lambda e: [isinstance(e["x"], np.ndarray)
                        and e["x"].shape == (1, 9),
                        sorted(np.asarray(e["x"]).ravel()
                               .tolist()) == list(range(1, 10)),
                        len(set(np.asarray(e["x"]).ravel()
                                .tolist())) == 9]
             if e else [False] * 3, label="x=randperm(s,9)")

        # ---- 9. invalid inputs ----
        for src in ["x=rand(-1);", "x=rand(2.5);", "x=rand([2 -1]);",
                    "x=randn(-2,3);", "x=randi(0);", "x=randi([5 3]);",
                    "x=randi(5.5);", "x=randi([1.5 5]);",
                    "x=randi([1 5 9]);", "x=randperm(-3);",
                    "x=randperm(5.5);", "x=randperm(5,6);",
                    "x=randperm(5,-1);", "rng(-1);", "rng(1.5);",
                    "rng(4294967296);", "rng('bogus');",
                    "rng(1,'bogus');", "x=rand('bogus');",
                    "x=rand(2,'bogus');", "x=randi(5,2,'bogus');"]:
            invalid("invalid", src)
        for src in ["x=RandStream('bogus');",
                    "x=RandStream('mt19937ar','Seed',-1);",
                    "x=RandStream('mt19937ar','Seed',4294967296);",
                    "x=RandStream('mt19937ar','NumStreams',2,"
                    "'StreamIndex',3);",
                    "x=RandStream('mt19937ar','Bogus',1);",
                    "x=sobolset(0);", "x=sobolset(2.5);",
                    "x=haltonset(-1);", "x=net(sobolset(2),-1);",
                    "x=net(3,4);", "x=scramble(sobolset(2),"
                    "'ReverseHalton');",
                    "x=scramble(haltonset(2),'MatousekAffineOwen');",
                    "x=lhsnorm([0 0],[1 2;2 1],10);",
                    "x=lhsnorm([0 0],eye(3),10);",
                    "x=lhsnorm(0,1,0);",
                    "x=lhsnorm(0,1,10,'smooth','bogus');"]:
            invalid("invalid-new", src)

    total = sum(v[1] for v in STATS.values())
    bad = sum(v[2] for v in STATS.values())
    cases = sum(v[0] for v in STATS.values())
    print(f"cases={cases} elements={total} mismatch={bad}")
    print(f"before ext_fuzz398 mismatch={bad + NEW_PASS[0]} "
          f"(delta {NEW_PASS[0]} = passing new-name elements)")
    for sec in sorted(STATS):
        c, e, b = STATS[sec]
        print(f"  {sec}: cases={c} elements={e} mismatch={b}")
    for sec, label, b, n in EXAMPLES:
        print(f"  EX {sec}: {b}/{n} {label[:110]}")
    return 0


def class_ok(env, dt, n):
    if env is None:
        return [False] * (n + 1)
    v = env["x"]
    return [isinstance(v, np.ndarray) and v.dtype == dt] \
        + [bool(np.isfinite(x)) for x in np.asarray(v).ravel()][:n]


def perm_ok(env, n, k):
    if env is None:
        return [False] * (k + 2)
    v = env["x"]
    vals = [float(x) for x in np.asarray(v).ravel()]
    return [np.asarray(v).shape == (1, k), len(set(vals)) == k] \
        + [1 <= x <= n and x == int(x) for x in vals]


def freq_ok(env, trials, bins):
    if env is None:
        return [False] * bins
    counts = env["x"].ravel()
    p = 1.0 / bins
    sd = math.sqrt(trials * p * (1 - p))
    return [abs(c - trials * p) < 6 * sd for c in counts]


def dist_uniform(env, n):
    if env is None:
        return [False] * (n + 12)
    x = env["x"].ravel()
    oks = [bool(0.0 < v < 1.0) for v in x]
    oks.append(abs(x.mean() - 0.5) < 6 * math.sqrt(1 / 12 / n))
    oks.append(abs(x.var() - 1 / 12)
               < 6 * math.sqrt((1 / 80 - 1 / 144) / n))
    counts, _ = np.histogram(x, bins=10, range=(0, 1))
    sd = math.sqrt(n * 0.1 * 0.9)
    oks += [abs(c - n / 10) < 6 * sd for c in counts]
    return oks


def dist_normal(env, n):
    if env is None:
        return [False] * (n + 6)
    x = env["x"].ravel()
    oks = [bool(math.isfinite(v)) for v in x]
    oks.append(abs(x.mean()) < 6 / math.sqrt(n))
    oks.append(abs(x.var() - 1) < 6 * math.sqrt(2 / n))
    z = (x - x.mean()) / x.std()
    oks.append(abs((z ** 3).mean()) < 6 * math.sqrt(6 / n))
    oks.append(abs((z ** 4).mean() - 3) < 6 * math.sqrt(24 / n))
    oks.append(abs((np.abs(x) < 1).mean() - 0.6826894921370859)
               < 6 * math.sqrt(0.6827 * 0.3173 / n))
    oks.append(abs((x > 2).mean() - 0.0227501319481792)
               < 6 * math.sqrt(0.02275 * 0.97725 / n))
    return oks


def dist_randi(env, n):
    if env is None:
        return [False] * (n + 7)
    x = env["x"].ravel()
    oks = [bool(1 <= v <= 6 and v == int(v)) for v in x]
    counts = np.array([(x == k).sum() for k in range(1, 7)],
                      dtype=float)
    sd = math.sqrt(n * (1 / 6) * (5 / 6))
    oks += [abs(c - n / 6) < 6 * sd for c in counts]
    oks.append(abs(x.mean() - 3.5)
               < 6 * math.sqrt(35 / 12 / n))
    return oks


def struct_field(env, var, field):
    v = env[var]
    if not hasattr(v, "fields") or field not in v.fields:
        return None
    return v.data[0][0][field]


def rng_contract(seed, R):
    # settings structure: Type/Seed/State, previous-settings return
    case("rng-struct", "rng(11);s=rng(22);",
         lambda e: [struct_field(e, "s", "Seed") is not None
                    and float(np.asarray(
                        struct_field(e, "s", "Seed")).ravel()[0])
                    == 11,
                    struct_field(e, "s", "Type") is not None,
                    struct_field(e, "s", "State") is not None]
         if e else [False] * 3,
         label="rng(seed) returns previous, has State")
    case("rng-struct", "rng('default');s=rng;",
         lambda e: [float(np.asarray(
                        struct_field(e, "s", "Seed")).ravel()[0])
                    == 0,
                    struct_field(e, "s", "State") is not None,
                    str(struct_field(e, "s", "Type")).lower()
                    in ("twister", "mt19937ar")]
         if e else [False] * 3,
         label="rng('default') seed 0 twister with State")
    # rng(s) restores exact position
    case("rng-restore",
         "rng(42);a=rand;s=rng;b=rand(1,3);rng(s);c=rand(1,3);",
         lambda e: [bool(np.array_equal(e["b"], e["c"]))] * 3
         if e else [False] * 3, label="rng(s) restores position")
    case("rng-restore",
         "rng(7);a=randn(1,2);s=rng;b=[randn randperm(9)];"
         "rng(s);c=[randn randperm(9)];",
         lambda e: [bool(np.array_equal(e["b"], e["c"]))] * 10
         if e else [False] * 10,
         label="rng(s) restores randn/randperm position")
    # shuffle: numeric seed recorded, previous returned
    case("rng-shuffle", "rng(5);s=rng('shuffle');t=rng;",
         lambda e: [float(np.asarray(
                        struct_field(e, "s", "Seed")).ravel()[0])
                    == 5,
                    math.isfinite(float(np.asarray(
                        struct_field(e, "t", "Seed")).ravel()[0]))]
         if e else [False] * 2,
         label="rng('shuffle') prev + recorded seed")
    # documented generators
    for gen in ["twister", "simdTwister", "combRecursive",
                "multFibonacci", "philox", "threefry",
                "v5uniform", "v4"]:
        case("rng-generator", f"rng(42,'{gen}');x=rand(1,4);"
                              f"rng(42,'{gen}');y=rand(1,4);",
             lambda e: [bool(np.array_equal(e["x"], e["y"]))
                        and bool(np.all((e["x"] > 0)
                                        & (e["x"] < 1)))] * 4
             if e else [False] * 4, label=f"rng(42,'{gen}')")
    # seed boundary
    case("rng-seed-max", "rng(4294967295);x=rand(1,3);",
         lambda e: arr_ok(e, "x", (1, 3), lambda v: 0 < v < 1))


def radical_inverse(index, base):
    f, r, i = 1.0 / base, 0.0, index
    while i > 0:
        r += f * (i % base)
        i //= base
        f /= base
    return r


def new_names(seed, R):
    # RandStream properties and options
    case("randstream",
         "s=RandStream('mt19937ar','Seed',7,'NumStreams',4,"
         "'StreamIndex',2,'Antithetic',true);"
         "x=[s.Seed s.NumStreams s.StreamIndex];y=s.Type;",
         lambda e: [list(np.asarray(e["x"]).ravel()) == [7, 4, 2],
                    e["y"] == "mt19937ar",
                    struct_field(e, "s", "State") is not None,
                    bool(np.asarray(struct_field(
                        e, "s", "Antithetic")).ravel()[0])]
         if e else [False] * 4, label="RandStream props",
         new_name=True)
    for typ in ["dsfmt19937", "mrg32k3a", "philox4x32_10",
                "threefry4x64_20"]:
        case("randstream", f"s=RandStream('{typ}');x=s.Type;",
             lambda e, t=typ: [e["x"] == t] if e else [False],
             label=f"RandStream('{typ}')", new_name=True)
    # sobol: exact first points, stratification, skip/leap
    case("sobol", "x=net(sobolset(2),4);",
         lambda e: exact_pts(e, [[0, 0], [0.5, 0.5],
                                 [0.75, 0.25], [0.25, 0.75]]),
         label="net(sobolset(2),4)", new_name=True)
    case("sobol", "p=sobolset(3);x=[p.Dimension p.Skip p.Leap];",
         lambda e: [list(np.asarray(e["x"]).ravel()) == [3, 0, 0]]
         if e else [False], label="sobol defaults", new_name=True)
    for d in (2, 3, 5):
        case("sobol", f"x=net(sobolset({d}),64);",
             lambda e, d=d: sobol_strata(e, d),
             label=f"sobol strata d={d}", new_name=True)
    case("sobol", "p=sobolset(2);p.Skip=4;x=net(p,4);"
                  "y=net(sobolset(2),8);",
         lambda e: [bool(np.array_equal(e["x"], e["y"][4:]))] * 8
         if e else [False] * 8, label="sobol Skip", new_name=True)
    case("sobol", "p=sobolset(2);p.Leap=1;x=net(p,4);"
                  "y=net(sobolset(2),8);",
         lambda e: [bool(np.array_equal(e["x"], e["y"][::2]))] * 8
         if e else [False] * 8, label="sobol Leap", new_name=True)
    # halton: exact radical inverses with documented defaults
    exp = [[radical_inverse(1001 + 101 * i, b) for b in (2, 3)]
           for i in range(6)]
    case("halton", "x=net(haltonset(2),6);",
         lambda e: exact_pts(e, exp),
         label="net(haltonset(2),6) defaults", new_name=True)
    case("halton", "p=haltonset(2);p.Skip=0;p.Leap=0;x=net(p,4);",
         lambda e: exact_pts(e, [[radical_inverse(i, b)
                                  for b in (2, 3)]
                                 for i in range(1, 5)]),
         label="halton Skip=0 Leap=0", new_name=True)
    case("halton", "p=haltonset(3);x=[p.Dimension p.Skip p.Leap];",
         lambda e: [list(np.asarray(e["x"]).ravel())
                    == [3, 1000, 100]] if e else [False],
         label="halton defaults", new_name=True)
    # scramble: property set, range, stratification preserved
    for src, meth in [("scramble(sobolset(2),'RR2')", "RR2"),
                      ("scramble(sobolset(2),"
                       "'MatousekAffineOwen')",
                       "MatousekAffineOwen"),
                      ("scramble(haltonset(2),'ReverseHalton')",
                       "ReverseHalton"),
                      ("scramble(haltonset(2),'RR2')", "RR2")]:
        case("scramble", f"p={src};x=net(p,64);y=p.ScrambleMethod;",
             lambda e, m=meth: scramble_ok(e, m),
             label=src, new_name=True)
    # lhsnorm: exact 1-D smooth-off strata, moments, correlation
    n = 50
    exp = sorted(2.0 + 3.0 * sp_norm.ppf((k + 0.5) / n)
                 for k in range(n))
    case("lhsnorm", f"rng({seed});x=lhsnorm(2,9,{n},"
                    "'smooth','off');",
         lambda e: [bool(np.allclose(sorted(
                        np.asarray(e["x"]).ravel()), exp,
                        atol=1e-9))] * n if e else [False] * n,
         label="lhsnorm 1d smooth off exact", new_name=True)
    case("lhsnorm",
         f"rng({seed});x=lhsnorm([1 -2],[4 1.2;1.2 9],4000);",
         lambda e: lhsnorm_moments(e), label="lhsnorm moments",
         new_name=True)
    case("lhsnorm",
         f"rng({seed});a=lhsnorm([0 0],eye(2),30);"
         f"rng({seed});b=lhsnorm([0 0],eye(2),30);",
         lambda e: [bool(np.array_equal(e["a"], e["b"]))] * 60
         if e else [False] * 60, label="lhsnorm rng repro",
         new_name=True)


def exact_pts(env, exp):
    exp = np.asarray(exp, dtype=float)
    if env is None:
        return [False] * exp.size
    v = np.asarray(env["x"], dtype=float)
    if v.shape != exp.shape:
        return [False] * exp.size
    return [bool(abs(a - b) < 1e-12)
            for a, b in zip(v.ravel(), exp.ravel())]


def sobol_strata(env, d):
    if env is None:
        return [False] * (64 * d)
    v = np.asarray(env["x"], dtype=float)
    oks = []
    for j in range(d):
        bins = np.floor(v[:, j] * 64).astype(int)
        oks += [sorted(bins.tolist()) == list(range(64))] * 64
    return oks


def scramble_ok(env, meth):
    if env is None:
        return [False] * 129
    v = np.asarray(env["x"], dtype=float)
    oks = [env["y"] == meth]
    oks += [bool(0.0 <= x < 1.0) for x in v.ravel()]
    return oks


def lhsnorm_moments(env):
    if env is None:
        return [False] * 7
    v = np.asarray(env["x"], dtype=float)
    oks = [v.shape == (4000, 2),
           bool(np.all(np.isfinite(v)))]
    mu, sd = v.mean(axis=0), v.std(axis=0)
    corr = np.corrcoef(v, rowvar=False)[0, 1]
    oks += [abs(mu[0] - 1) < 0.15, abs(mu[1] + 2) < 0.25,
            abs(sd[0] - 2) < 0.15, abs(sd[1] - 3) < 0.25,
            abs(corr - 0.2) < 0.08]
    return oks


if __name__ == "__main__":
    sys.exit(main())
