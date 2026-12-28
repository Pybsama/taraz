#!/usr/bin/env python3
"""Independent witness for staffing.m (M/M/c staffing).

The instance constants are parsed out of staffing.m and
cross-checked against the constants below. Every printed
number is then recomputed by routes independent of the
.m script's Erlang C sum:

  * Erlang C via the Erlang B recursion
    B(0)=1, B(k)=a*B(k-1)/(k+a*B(k-1)), then
    Pw = B(c)/(1-rho+rho*B(c)) -- no factorials, no sum;
  * the birth-death stationary distribution of the M/M/c
    queue, built state by state (weights a^n/n! up to c,
    geometric tail beyond) and truncated at 20000 states,
    giving Pw = P(N>=c) and Lq = E[max(N-c,0)] directly
    from the definition -- asserted against the recursion
    route for every printed row;
  * a brute-force scan of total cost and service level
    over a wider grid (cMin..cMin+40) certifying that the
    printed cost optimum and service-target staffing are
    global, not artefacts of the printed cMin..cMax grid,
    and that total cost is convex on the grid (successive
    differences increasing), so the marginal test printed
    by the script really certifies the optimum.

The .m script is run through Taraz (mr.run_source); every
printed number is compared, integers and raw inputs
exactly, the rest to 1e-6 relative (the script prints
%.10g).
"""
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

MU, CS, T0SEC, SL_TARGET = 6.0, 18.0, 20.0, 0.80
SCENARIOS = [(42.0, 25.0), (50.4, 25.0), (42.0, 60.0)]


def parse_m_constants(source):
    code = "\n".join(line.split("%")[0]
                     for line in source.splitlines())

    def scalar(name):
        return float(re.search(rf"\b{name}\s*=\s*([\d.]+);",
                               code).group(1))

    def vector(name):
        body = re.search(rf"\b{name}\s*=\s*\[(.*?)\];",
                         code).group(1)
        return [float(v) for v in body.replace(",", " ").split()]

    return (scalar("mu"), scalar("cs"), scalar("t0sec"),
            scalar("slTarget"), vector("lams"), vector("cws"))


def erlang_c_recursion(a, c):
    """Pw by the Erlang B recursion (no factorials/sums)."""
    b = 1.0
    for k in range(1, c + 1):
        b = a * b / (k + a * b)
    rho = a / c
    return b / (1.0 - rho + rho * b)


def birth_death(a, c, n_max=20000):
    """Pw and Lq from the stationary distribution itself."""
    weights = [1.0]
    for n in range(1, n_max + 1):
        rate = a / n if n <= c else a / c
        weights.append(weights[-1] * rate)
        if n > c and weights[-1] < 1e-18:
            break
    total = sum(weights)
    pw = sum(weights[c:]) / total
    lq = sum((n - c) * w for n, w in enumerate(weights)
             if n > c) / total
    return pw, lq


def row(lam, cw, c):
    a = lam / MU
    rho = a / c
    pw = erlang_c_recursion(a, c)
    pw_bd, lq_bd = birth_death(a, c)
    lq = pw * rho / (1.0 - rho)
    assert abs(pw - pw_bd) < 1e-12, (lam, c, pw, pw_bd)
    assert abs(lq - lq_bd) < 1e-10, (lam, c, lq, lq_bd)
    asa_sec = lq / lam * 3600.0
    sl = 1.0 - pw * math.exp(-(c * MU - lam) * T0SEC / 3600.0)
    agent = c * CS
    wait = cw * lq
    return dict(c=c, rho=rho, pw=pw, lq=lq, asa=asa_sec, sl=sl,
                agent=agent, wait=wait, total=agent + wait)


def main():
    with open(os.path.join(HERE, "staffing.m")) as fh:
        source = fh.read()
    mu, cs, t0sec, sl_t, lams, cws = parse_m_constants(source)
    assert (mu, cs, t0sec, sl_t) == (MU, CS, T0SEC, SL_TARGET)
    assert list(zip(lams, cws)) == SCENARIOS

    expected = []

    def add(label, value, exact=False):
        expected.append((label, float(value), exact))

    add("mu", MU, True)
    add("cs", CS, True)
    add("t0 seconds", T0SEC, True)
    add("slTarget", SL_TARGET, True)

    summaries = []
    for si, (lam, cw) in enumerate(SCENARIOS, 1):
        a = lam / MU
        c_min = math.floor(a) + 1
        c_max = math.floor(a) + 9
        rows = [row(lam, cw, c) for c in range(c_min, c_max + 1)]
        # Wider brute-force grid: global optimality and
        # convexity of total cost in c.
        wide = [row(lam, cw, c)
                for c in range(c_min, c_min + 41)]
        diffs = [wide[i + 1]["total"] - wide[i]["total"]
                 for i in range(len(wide) - 1)]
        assert all(diffs[i + 1] >= diffs[i] - 1e-9
                   for i in range(len(diffs) - 1)), si
        best_wide = min(wide, key=lambda r: r["total"])
        sl_wide = next(r for r in wide if r["sl"] >= SL_TARGET)
        best = min(rows, key=lambda r: r["total"])
        sl_row = next(r for r in rows if r["sl"] >= SL_TARGET)
        assert best["c"] == best_wide["c"], si
        assert sl_row["c"] == sl_wide["c"], si
        # Service level strictly increasing, Pw and Lq
        # strictly decreasing in c.
        assert all(rows[i + 1]["sl"] > rows[i]["sl"]
                   for i in range(len(rows) - 1))
        assert all(rows[i + 1]["pw"] < rows[i]["pw"]
                   for i in range(len(rows) - 1))
        bi = best["c"] - c_min
        summaries.append((lam, cw, best, sl_row))

        add(f"s{si} lam", lam, True)
        add(f"s{si} cw", cw, True)
        add(f"s{si} a", a)
        add(f"s{si} cMin", c_min, True)
        add(f"s{si} cMax", c_max, True)
        for r in rows:
            add(f"s{si} c={r['c']} c", r["c"], True)
            add(f"s{si} c={r['c']} rho", r["rho"])
            add(f"s{si} c={r['c']} Pw", r["pw"])
            add(f"s{si} c={r['c']} Lq", r["lq"])
            add(f"s{si} c={r['c']} ASA sec", r["asa"])
            add(f"s{si} c={r['c']} SL", r["sl"])
            add(f"s{si} c={r['c']} agent cost", r["agent"], True)
            add(f"s{si} c={r['c']} waiting cost", r["wait"])
            add(f"s{si} c={r['c']} total cost", r["total"])
        add(f"s{si} cost-optimal c", best["c"], True)
        add(f"s{si} cost-optimal total", best["total"])
        add(f"s{si} SL at cost optimum", best["sl"])
        add(f"s{si} service-target c", sl_row["c"], True)
        add(f"s{si} service-target total", sl_row["total"])
        add(f"s{si} SL at service target", sl_row["sl"])
        add(f"s{si} extra cost of service target",
            sl_row["total"] - best["total"])
        add(f"s{si} marginal before optimum",
            rows[bi]["total"] - rows[bi - 1]["total"])
        add(f"s{si} marginal beyond optimum",
            rows[bi + 1]["total"] - rows[bi]["total"])

    # Instance claims the .m header makes.
    base_best, base_sl = summaries[0][2], summaries[0][3]
    assert base_best["c"] == 10 and base_sl["c"] == 11
    assert base_best["sl"] < SL_TARGET  # a hair below: 0.7994
    assert summaries[1][2]["c"] == 11
    assert summaries[1][3]["c"] == 12
    assert summaries[2][2]["c"] == 11
    assert summaries[2][3]["c"] == 11

    printed = [float(v) for v in run_source(source).output]
    assert len(printed) == len(expected), \
        (len(printed), len(expected))
    for i, ((label, want, exact), got) in enumerate(
            zip(expected, printed)):
        if exact:
            assert got == want, \
                f"row {i + 1} {label}: {got} != {want}"
        else:
            assert math.isclose(got, want, rel_tol=1e-6,
                                abs_tol=1e-9), \
                f"row {i + 1} {label}: {got} != {want}"

    print(f"PASS {len(expected)}/{len(expected)}: printed "
          f"values match the independent recomputation "
          f"(Erlang C by the Erlang B recursion, Pw and Lq "
          f"asserted against the birth-death stationary "
          f"distribution for every row, optima certified "
          f"global on a 41-point grid with convex total "
          f"cost; integers and inputs exact, other values "
          f"rel. tol. 1e-6).")
    for lam, cw, best, sl_row in summaries:
        print(f"lam={lam:g} cw={cw:g}: cost-optimal "
              f"c={best['c']} total={best['total']:.10g} "
              f"SL={best['sl']:.10g} ASA={best['asa']:.10g}s; "
              f"service-target c={sl_row['c']} "
              f"total={sl_row['total']:.10g} "
              f"SL={sl_row['sl']:.10g} "
              f"extra={sl_row['total'] - best['total']:.10g}.")


if __name__ == "__main__":
    main()
