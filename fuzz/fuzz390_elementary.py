#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 390 Lane 2: differential fuzz of the ELEMENTARY MATH family
(trig/hyperbolic in rad+deg, exp/log/power, complex parts, rounding,
rem/mod, gcd/lcm/factor/primes/isprime, rat/rats, coordinate
transforms, unwrap, floating-point constants eps/spacing/realmax...).

Why this family: every Lane-2 catalogue header steps 274-386 and
every test_fuzz guard header steps 206-386 was checked; the
candidate families were already fuzzed (linear algebra 290,
polynomial+special 294, interpolation 298, signal 322, control 330,
graph pass 2 338) and elementary math appears in none of them.

References: NumPy (independent implementation) adapted to the
documented MathWorks contract -- degree trig exact at multiples,
round ties away from zero, mod sign of divisor / rem sign of
dividend, mod(x,0)=x and rem(x,0)=NaN, [f,e]=log2 frexp form,
eps(x) distance from |x| to next larger magnitude (eps(0) is the
smallest denormal), spacing(x)=eps(|x|) with spacing(0) denormal,
eps/realmax/realmin/flintmax 'single' forms, round(x,n,
'significant'|'decimals'), gcd Bezout identity, rat continued
fraction within absolute tol.  Integer references: math.gcd/lcm and an
independent sieve.  One element = one compared scalar (complex
entries count once, compared as a whole); wrong shape or an error
instead of a value mismatches every expected element; invalid
inputs must raise EvalError, a raw Python leak is a mismatch.
"""
import math
import random
import sys
from fractions import Fraction

import numpy as np

import mr

SEEDS = [390390, 2718, 42]
STATS = {}
EXAMPLES = []


def record(section, oks, label):
    st = STATS.setdefault(section, [0, 0, 0])
    st[0] += 1
    st[1] += len(oks)
    bad = sum(1 for o in oks if not o)
    st[2] += bad
    if bad and sum(1 for e in EXAMPLES if e[0] == section) < 4:
        EXAMPLES.append((section, label, bad, len(oks)))


def run(src):
    return mr.run_source(src).env


def vec(a):
    return "[" + " ".join(repr(float(v)) for v in np.ravel(a)) + "]"


def close(got, want, tol=1e-12):
    got = np.asarray(got).ravel()
    want = np.asarray(want).ravel()
    if got.shape != want.shape:
        return [False] * len(want)
    oks = []
    for g, w in zip(got, want):
        g, w = complex(g), complex(w)
        if math.isnan(w.real) or math.isnan(w.imag):
            oks.append(math.isnan(g.real) or math.isnan(g.imag))
        elif math.isinf(w.real) or math.isinf(w.imag):
            oks.append(g == w)
        elif tol == 0:
            oks.append(g == w)
        else:
            oks.append(abs(g - w) <= tol * (1 + abs(w)))
    return oks


def case(section, src, checks, label, tol=1e-12):
    """checks: list of (envkey, want_array)."""
    try:
        env = run(src)
    except Exception as e:  # noqa: BLE001 - counted, not hidden
        record(section,
               [False] * sum(len(np.ravel(w)) for _, w in checks),
               f"{label} ERR {type(e).__name__}: {e}")
        return
    oks = []
    for key, want in checks:
        if key not in env:
            oks += [False] * len(np.ravel(want))
        elif isinstance(want, str):
            oks.append(env[key] == want)
        else:
            oks += close(env[key], want, tol)
    if not all(oks):
        label += " got=" + ",".join(
            f"{k}={np.asarray(env[k]).ravel().tolist()}"
            if k in env else f"{k}=MISSING" for k, _ in checks)
        label += " want=" + ",".join(
            f"{k}={np.asarray(w).ravel().tolist()}"
            if not isinstance(w, str) else f"{k}={w!r}"
            for k, w in checks)
    record(section, oks, label)


def unary(section, fn, x, want, label, tol=1e-12):
    x = np.asarray(x, float).ravel()
    case(section, f"y={fn}({vec(x)});", [("y", want)], label, tol)


def unary_c(section, fn, z, want, label, tol=1e-12):
    z = np.asarray(z, complex).ravel()
    src = (f"y={fn}(complex({vec(z.real)},{vec(z.imag)}));")
    case(section, src, [("y", want)], label, tol)


def invalid(section, src, label):
    try:
        run(src)
        record(section, [False], label + " accepted")
    except mr.EvalError:
        record(section, [True], label)
    except Exception as e:  # noqa: BLE001
        record(section, [False], f"{label} raw {type(e).__name__}: {e}")


def sieve(n):
    bs = [True] * (n + 1)
    bs[0:2] = [False, False]
    for i in range(2, int(n ** 0.5) + 1):
        if bs[i]:
            bs[i * i::i] = [False] * len(bs[i * i::i])
    return [i for i, b in enumerate(bs) if b]


PRIMES = sieve(100000)
PRIME_SET = set(PRIMES)


def round_away(x, n=0):
    p = 10.0 ** n
    return np.sign(x) * np.floor(np.abs(x) * p + 0.5) / p


def per_seed(rng):
    U = lambda a, b, n=25: np.array(  # noqa: E731
        [rng.uniform(a, b) for _ in range(n)])
    # ---- trig / hyperbolic, radians, real + complex
    rad = {
        "sin": np.sin, "cos": np.cos, "tan": np.tan,
        "sec": lambda x: 1 / np.cos(x),
        "csc": lambda x: 1 / np.sin(x),
        "cot": lambda x: 1 / np.tan(x),
        "sinh": np.sinh, "cosh": np.cosh, "tanh": np.tanh,
        "sech": lambda x: 1 / np.cosh(x),
        "csch": lambda x: 1 / np.sinh(x),
        "coth": lambda x: 1 / np.tanh(x),
    }
    for fn, ref in rad.items():
        for t in range(4):
            x = U(-3, 3)
            x = x[np.abs(np.abs(x) - 0) > 0.05]
            unary("trig-rad", fn, x, ref(x), f"{fn}{t}")
            z = U(-2, 2) + 1j * U(-2, 2)
            unary_c("trig-rad-c", fn, z, ref(z), f"{fn}c{t}")
    inv = {
        "asin": (np.arcsin, -0.99, 0.99),
        "acos": (np.arccos, -0.99, 0.99),
        "atan": (np.arctan, -10, 10),
        "asinh": (np.arcsinh, -10, 10),
        "acosh": (np.arccosh, 1.01, 10),
        "atanh": (np.arctanh, -0.99, 0.99),
        "asech": (lambda x: np.arccosh(
                (1 / np.real(x)) + 0j), 0.05, 0.99),
        "acsch": (lambda x: np.arcsinh(1 / x), 0.1, 10),
        "acoth": (lambda x: np.arctanh(1 / x), 1.01, 10),
    }
    for fn, (ref, a, b) in inv.items():
        for t in range(4):
            x = U(a, b)
            unary("trig-inv", fn, x, ref(x), f"{fn}{t}")
            # outside the real domain: complex principal value
            xo = U(1.05, 3) * rng.choice([-1, 1])
            unary("trig-inv-out", fn, xo,
                  ref(xo.astype(complex)), f"{fn}out{t}")
    for t in range(6):
        y, x = U(-5, 5), U(-5, 5)
        case("atan2", f"y=atan2({vec(y)},{vec(x)});",
             [("y", np.arctan2(y, x))], f"atan2-{t}")
        case("atan2d", f"y=atan2d({vec(y)},{vec(x)});",
             [("y", np.degrees(np.arctan2(y, x)))], f"atan2d-{t}")
    # ---- degree trig: random + exact multiples (documented exact)
    deg = {"sind": np.sin, "cosd": np.cos, "tand": np.tan,
           "secd": lambda x: 1 / np.cos(x),
           "cscd": lambda x: 1 / np.sin(x),
           "cotd": lambda x: 1 / np.tan(x)}
    for fn, ref in deg.items():
        for t in range(4):
            x = U(-720, 720)
            unary("trig-deg", fn, x, ref(np.radians(x)), f"{fn}{t}",
                  tol=1e-11)
    exact = [
        ("sind", [0, 30, 90, 180, 270, 360, -90, 450],
         [0, 0.5, 1, 0, -1, 0, -1, 1]),
        ("cosd", [0, 60, 90, 180, 270, 360], [1, 0.5, 0, -1, 0, 1]),
        ("tand", [0, 45, 90, 180, 270], [0, 1, np.inf, 0, -np.inf]),
        ("cotd", [0, 45, 90, 180], [np.inf, 1, 0, -np.inf]),
        ("secd", [0, 60, 90, 180], [1, 2, np.inf, -1]),
        ("cscd", [0, 30, 90, 180], [np.inf, 2, 1, np.inf]),
        ("asind", [0, 0.5, 1, -1], [0, 30, 90, -90]),
        ("acosd", [1, 0.5, 0, -1], [0, 60, 90, 180]),
        ("atand", [0, 1, np.inf, -np.inf], [0, 45, 90, -90]),
    ]
    for fn, x, want in exact:
        xs = "[" + " ".join("inf" if v == np.inf else
                            "-inf" if v == -np.inf else repr(float(v))
                            for v in x) + "]"
        case("trig-deg-exact", f"y={fn}({xs});",
             [("y", np.array(want, float))], fn, tol=1e-12)
    for fn, ref in (("asind", np.arcsin), ("acosd", np.arccos),
                    ("atand", np.arctan)):
        for t in range(3):
            x = U(-0.99, 0.99) if fn != "atand" else U(-10, 10)
            unary("trig-deg-inv", fn, x, np.degrees(ref(x)),
                  f"{fn}{t}", tol=1e-11)
    # ---- exp / log / power
    explog = {
        "exp": (np.exp, -5, 5), "expm1": (np.expm1, -2, 2),
        "log": (np.log, 0.01, 100), "log2": (np.log2, 0.01, 100),
        "log10": (np.log10, 0.01, 100),
        "log1p": (np.log1p, -0.9, 10),
        "sqrt": (np.sqrt, 0, 100), "realsqrt": (np.sqrt, 0, 100),
        "reallog": (np.log, 0.01, 100),
        "pow2": (lambda x: 2.0 ** x, -10, 10),
    }
    for fn, (ref, a, b) in explog.items():
        for t in range(4):
            x = U(a, b)
            unary("exp-log", fn, x, ref(x), f"{fn}{t}")
    for t in range(4):  # tiny arguments: expm1/log1p accuracy
        x = np.array([rng.uniform(-1, 1) * 10 ** rng.randint(-17, -8)
                      for _ in range(25)])
        unary("exp-log-tiny", "expm1", x, np.expm1(x), f"expm1t{t}",
              tol=1e-13)
        unary("exp-log-tiny", "log1p", x, np.log1p(x), f"log1pt{t}",
              tol=1e-13)
    for t in range(4):  # negative log/sqrt: complex principal
        x = -U(0.01, 100)
        unary("exp-log-neg", "log", x, np.log(x.astype(complex)),
              f"logneg{t}")
        unary("exp-log-neg", "sqrt", x, np.sqrt(x.astype(complex)),
              f"sqrtneg{t}")
        z = U(-3, 3) + 1j * U(-3, 3)
        unary_c("exp-log-c", "exp", z, np.exp(z), f"expc{t}")
        unary_c("exp-log-c", "log", z, np.log(z), f"logc{t}")
    for t in range(4):
        x = U(0.01, 1000)
        f, e = np.frexp(x)
        case("log2-frexp", f"[f,e]=log2({vec(x)});",
             [("f", f), ("e", e.astype(float))], f"log2f{t}")
        a, b = U(-5, 5), np.array(
            [rng.randint(-5, 5) for _ in range(25)], float)
        case("pow2-2arg", f"y=pow2({vec(a)},{vec(b)});",
             [("y", a * 2.0 ** b)], f"pow2-{t}")
        x = U(0.01, 10000) * np.array(
            [rng.choice([-1, 1]) for _ in range(25)])
        want = np.ceil(np.log2(np.abs(x)))
        want = np.where(np.abs(x) == 2.0 ** want, want, want)
        case("nextpow2", f"y=nextpow2({vec(x)});",
             [("y", want)], f"np2-{t}")
    case("nextpow2-edge", "y=nextpow2([0 1 2 3 4 5 8 9 0.5 0.25]);",
         [("y", [0, 0, 1, 2, 2, 3, 3, 4, -1, -2])], "np2edge")
    for t in range(4):
        n = rng.choice([2, 3, 4, 5, -2, -3])
        x = U(0.1, 100)
        case("nthroot", f"y=nthroot({vec(x)},{n});",
             [("y", x ** (1.0 / n))], f"nthroot{t}n{n}")
        xo = -U(0.1, 100)
        case("nthroot-odd-neg", f"y=nthroot({vec(xo)},3);",
             [("y", -np.abs(xo) ** (1 / 3))], f"nthrootneg{t}")
        a = U(-5, 5)
        p = np.array([rng.randint(-3, 4) for _ in range(25)], float)
        case("realpow", f"y=realpow({vec(a)},{vec(p)});",
             [("y", np.sign(a) ** p * np.abs(a) ** p)],
             f"realpow{t}")
    # ---- complex parts / hypot / sign
    for t in range(6):
        z = U(-5, 5) + 1j * U(-5, 5)
        for fn, ref in (("abs", np.abs), ("angle", np.angle),
                        ("conj", np.conj), ("real", np.real),
                        ("imag", np.imag),
                        ("sign", lambda w: np.where(
                            w == 0, 0, w / np.abs(w)))):
            unary_c("complex-parts", fn, z, ref(z), f"{fn}{t}")
        a, b = U(-5, 5), U(-5, 5)
        case("complex-ctor", f"y=complex({vec(a)},{vec(b)});",
             [("y", a + 1j * b)], f"complex{t}")
        case("hypot", f"y=hypot({vec(a)},{vec(b)});",
             [("y", np.hypot(a, b))], f"hypot{t}")
        big = U(1, 2) * 1e200
        case("hypot-big", f"y=hypot({vec(big)},{vec(big)});",
             [("y", np.hypot(big, big))], f"hypotbig{t}")
        x = U(-5, 5)
        unary("sign-real", "sign", x, np.sign(x), f"sign{t}")
        unary("abs-real", "abs", x, np.abs(x), f"abs{t}")
    # ---- rounding / rem / mod
    for fn, ref in (("ceil", np.ceil), ("floor", np.floor),
                    ("fix", np.trunc), ("round", round_away)):
        for t in range(4):
            x = U(-100, 100)
            unary("rounding", fn, x, ref(x), f"{fn}{t}")
            z = U(-10, 10) + 1j * U(-10, 10)
            unary_c("rounding-c", fn, z,
                    ref(z.real) + 1j * ref(z.imag), f"{fn}c{t}")
    for t in range(4):
        x = U(-1000, 1000)
        for n in (-2, -1, 1, 2, 3):
            case("round-n", f"y=round({vec(x)},{n});",
                 [("y", round_away(x, n))], f"roundn{t}n{n}")
        a, b = U(-20, 20), U(-5, 5)
        b = np.where(np.abs(b) < 0.5, 0.5, b)
        case("mod", f"y=mod({vec(a)},{vec(b)});",
             [("y", np.mod(a, b))], f"mod{t}")
        case("rem", f"y=rem({vec(a)},{vec(b)});",
             [("y", np.fmod(a, b))], f"rem{t}")
        ai = np.array([rng.randint(-100, 100) for _ in range(25)],
                      float)
        bi = np.array([rng.choice([-7, -3, -1, 1, 2, 3, 7])
                       for _ in range(25)], float)
        case("mod-int", f"y=mod({vec(ai)},{vec(bi)});",
             [("y", np.mod(ai, bi))], f"modi{t}")
        case("rem-int", f"y=rem({vec(ai)},{vec(bi)});",
             [("y", np.fmod(ai, bi))], f"remi{t}")
    case("mod-rem-zero", "a=mod([5 -5 0],0); b=rem([5 -5 0],0);",
         [("a", [5, -5, 0]), ("b", [np.nan] * 3)], "modrem0")
    # round significant/decimals: documented 3-arg form
    for t in range(3):
        x = U(1, 10000)
        for n in (1, 2, 3):
            want = np.array([
                float(f"{v:.{n - 1}e}") if v != 0 else 0.0
                for v in x])
            # ties: python format is banker's; nudge off ties is
            # unnecessary at random doubles
            case("round-significant",
                 f"y=round({vec(x)},{n},'significant');",
                 [("y", want)], f"roundsig{t}n{n}", tol=1e-9)
            case("round-decimals",
                 f"y=round({vec(x)},{n},'decimals');",
                 [("y", round_away(x, n))], f"rounddec{t}n{n}")
    # ---- gcd / lcm / factor / primes / isprime
    for t in range(6):
        a = np.array([rng.randint(-5000, 5000) for _ in range(25)])
        b = np.array([rng.randint(-5000, 5000) for _ in range(25)])
        g = np.array([math.gcd(int(i), int(j)) for i, j in zip(a, b)],
                     float)
        case("gcd", f"y=gcd({vec(a)},{vec(b)});", [("y", g)],
             f"gcd{t}")
        case("gcd-bezout",
             f"[g,c,d]=gcd({vec(a)},{vec(b)});"
             f"y={vec(a)}.*c+{vec(b)}.*d;",
             [("g", g), ("y", g)], f"gcdbez{t}")
        l = np.array([math.lcm(int(i), int(j)) for i, j in zip(a, b)],
                     float)
        case("lcm", f"y=lcm({vec(a)},{vec(b)});", [("y", l)],
             f"lcm{t}")
        n = np.array([rng.randint(0, 100000) for _ in range(25)],
                     float)
        unary("isprime", "isprime", n,
              np.array([int(v) in PRIME_SET for v in n], float),
              f"isprime{t}")
    for t in range(10):
        n = rng.randint(2, 100000)
        f = []
        m = n
        for p in PRIMES:
            if p * p > m:
                break
            while m % p == 0:
                f.append(p)
                m //= p
        if m > 1:
            f.append(m)
        case("factor", f"y=factor({n});",
             [("y", np.array(f, float))], f"factor{n}")
        lim = rng.randint(2, 5000)
        want = [p for p in PRIMES if p <= lim]
        case("primes", f"y=primes({lim});",
             [("y", np.array(want, float))], f"primes{lim}")
    case("factor-one", "y=factor(1);", [("y", [1])], "factor1")
    # ---- rat / rats
    for t in range(6):
        x = U(-10, 10, 10)
        for tol in (1e-6, 1e-4):
            want_n, want_d = [], []
            for v in x:
                fr = Fraction(v).limit_denominator(
                    int(1 / max(tol, 1e-12)) ** 2)
                # MATLAB: |x - n/d| <= tol*|x| approx; exact n/d is
                # algorithm-dependent, so compare the value only
                want_n.append(fr.numerator)
                want_d.append(fr.denominator)
            try:
                env = run(f"[n,d]=rat({vec(x)},{tol!r});")
                got = (np.asarray(env["n"], float).ravel() /
                       np.asarray(env["d"], float).ravel())
                oks = [bool(abs(g - v) <= tol + 1e-12)
                       for g, v in zip(got, x)]
                record("rat", oks, f"rat{t}tol{tol}")
            except Exception as e:  # noqa: BLE001
                record("rat", [False] * len(x),
                       f"rat{t} ERR {type(e).__name__}: {e}")
    for num, den in ((3, 4), (-3, 4), (1, 3), (22, 7), (0, 1),
                     (5, 1), (-7, 2)):
        case("rat-exact", f"[n,d]=rat({num}/{den});",
             [("n", [num]), ("d", [den])], f"rat{num}/{den}")
    # ---- coordinate transforms / deg-rad / unwrap
    for t in range(6):
        x, y = U(-5, 5), U(-5, 5)
        case("cart2pol", f"[t,r]=cart2pol({vec(x)},{vec(y)});",
             [("t", np.arctan2(y, x)), ("r", np.hypot(x, y))],
             f"c2p{t}")
        th, r = U(-np.pi, np.pi), U(0, 5)
        case("pol2cart", f"[x,y]=pol2cart({vec(th)},{vec(r)});",
             [("x", r * np.cos(th)), ("y", r * np.sin(th))],
             f"p2c{t}")
        z = U(-5, 5)
        case("cart2sph",
             f"[t,p,r]=cart2sph({vec(x)},{vec(y)},{vec(z)});",
             [("t", np.arctan2(y, x)),
              ("p", np.arctan2(z, np.hypot(x, y))),
              ("r", np.sqrt(x ** 2 + y ** 2 + z ** 2))], f"c2s{t}")
        ph = U(-1.4, 1.4)
        case("sph2cart",
             f"[x,y,z]=sph2cart({vec(th)},{vec(ph)},{vec(r)});",
             [("x", r * np.cos(ph) * np.cos(th)),
              ("y", r * np.cos(ph) * np.sin(th)),
              ("z", r * np.sin(ph))], f"s2c{t}")
        d = U(-720, 720)
        unary("deg2rad", "deg2rad", d, np.radians(d), f"d2r{t}")
        unary("rad2deg", "rad2deg", th, np.degrees(th), f"r2d{t}")
        ph2 = np.cumsum(U(-2.5, 2.5, 30))
        wrapped = (ph2 + np.pi) % (2 * np.pi) - np.pi
        case("unwrap", f"y=unwrap({vec(wrapped)});",
             [("y", np.unwrap(wrapped))], f"unwrap{t}")
    # ---- floating-point constants / eps / spacing
    for t in range(4):
        x = np.array([rng.choice([-1, 1]) * 10 ** rng.uniform(-300, 300)
                      for _ in range(25)])
        want = np.spacing(np.abs(x))
        unary("eps-x", "eps", x, want, f"eps{t}", tol=0)
        unary("spacing", "spacing", x, want, f"spacing{t}",
              tol=0)
    case("eps-edge", "y=eps([0 0.5 1 2 -1]);",
         [("y", [5e-324, 2 ** -53, 2 ** -52, 2 ** -51, 2 ** -52])],
         "epsedge", tol=0)
    case("spacing-edge", "y=spacing([0 0.5 1 2 -1]);",
         [("y", [5e-324, 2 ** -53, 2 ** -52, 2 ** -51, 2 ** -52])],
         "spacingedge", tol=0)
    case("constants",
         "a=eps; b=eps('double'); c=realmax; d=realmin;"
         "e=flintmax; f=intmax('int8'); g=intmin('int8');"
         "h=intmax('uint16'); i2=intmin('uint64');",
         [("a", [2 ** -52]), ("b", [2 ** -52]),
          ("c", [np.finfo(float).max]), ("d", [np.finfo(float).tiny]),
          ("e", [2.0 ** 53]), ("f", [127]), ("g", [-128]),
          ("h", [65535]), ("i2", [0])], "constants", tol=1e-12)
    for nm, want in (("eps", 2 ** -23),
                     ("realmax", float(np.finfo(np.float32).max)),
                     ("realmin", float(np.finfo(np.float32).tiny)),
                     ("flintmax", 2.0 ** 24)):
        case("constants-single", f"a={nm}('single');",
             [("a", [want])], f"{nm}-single", tol=1e-6)
    x = np.array([1, np.inf, -np.inf, np.nan, 0])
    xs = "[1 inf -inf nan 0]"
    case("isfinite", f"y=isfinite({xs});",
         [("y", np.isfinite(x).astype(float))], "isfinite")
    case("isinf", f"y=isinf({xs});",
         [("y", np.isinf(x).astype(float))], "isinf")
    case("isnan", f"y=isnan({xs});",
         [("y", np.isnan(x).astype(float))], "isnan")
    # ---- invalid inputs must raise EvalError (no raw leak)
    for label, src in (
            ("sin-str", "y=sin('a');"), ("sind-str", "y=sind('a');"),
            ("round-str", "y=round('a');"),
            ("abs-str", "y=abs('a');"), ("mod-str", "y=mod('a',2);"),
            ("rem-str", "y=rem('a',2);"),
            ("floor-str", "y=floor('a');"),
            ("hypot-str", "y=hypot('a',1);"),
            ("hypot-arity", "y=hypot(1);"),
            ("atan2-arity", "y=atan2(1);"),
            ("mod-arity", "y=mod(1);"),
            ("factor-arity", "y=factor();"),
            ("nthroot-even-neg", "y=nthroot(-16,2);"),
            ("nthroot-zero-n", "y=nthroot(8,0);"),
            ("realpow-neg-frac", "y=realpow(-2,0.5);"),
            ("reallog-neg", "y=reallog(-1);"),
            ("realsqrt-neg", "y=realsqrt(-1);"),
            ("gcd-nonint", "y=gcd(1.5,1);"),
            ("lcm-nonint", "y=lcm(1.5,1);"),
            ("factor-zero", "y=factor(0);"),
            ("factor-neg", "y=factor(-12);"),
            ("factor-nonint", "y=factor(2.5);"),
            ("eps-bogus", "y=eps('bogus');"),
            ("intmax-bogus", "y=intmax('bogus');"),
            ("spacing-str", "y=spacing('a');"),
            ("round-badopt", "y=round(1.234,2,'bogus');"),
            ("unwrap-str", "y=unwrap('a');"),
            ("primes-str", "y=primes('a');")):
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
