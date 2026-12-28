#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Independent witness for samples/ie-course/evm.m (earned value
management with earned schedule: 8 work packages,
BAC 1,200,000, PD 12 months, status at month 7;
per-package and total PV/EV/CV/SV/CPI/SPI, three EAC
variants with ETC/VAC, TCPI to BAC and to EAC, IEAC
range, earned schedule ES/SV(t)/SPI(t) off the
cumulative PV S-curve, duration forecasts, a future
cost-efficiency scenario table, and per-package
variance shares).

Independent routes, deliberately different from the .m:
(1) The instance arrays are parsed out of evm.m and
    cross-checked against constants below, and against
    hand totals: BAC 1,200,000, PV 705,000, EV 659,000,
    AC 712,000, CV -53,000, SV -46,000.
(2) All money/index quantities are recomputed with
    exact rational arithmetic (fractions.Fraction) from
    the decimal instance, and again vectorised with
    numpy; the two routes must agree, and every number
    the .m prints is checked against them.
(3) Earned schedule is recomputed with numpy.interp on
    the S-curve (the .m loops and interpolates by
    hand), and bracketed: cum PV at floor(ES) <= EV <=
    cum PV at ceil(ES).
(4) Structural identities: EAC = AC + ETC,
    VAC = BAC - EAC, TCPI(BAC) inverts to BAC exactly
    (AC + (BAC-EV)/TCPI = BAC), variance shares sum to
    100, scenario EAC decreases in f, the S-curve is
    increasing with cum_pv[AT] = PV and cum_pv[PD] =
    BAC, PV interpolated at ES returns EV, and the
    verdict flags match the indices they summarise.
    A Monte Carlo sanity route also simulates the
    remaining work at the observed CPI with lognormal
    efficiency noise (seeded, 200,000 draws) and checks
    the median simulated final cost sits near the
    CPI-based EAC, within 1 percent.

The .m is run twice through mr.run_source; the two
printed streams must be identical and every printed
number is checked. Prints PASS n/n.
"""
import os
import re
import sys
from fractions import Fraction as F

import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROOT = HERE
SRC = open(os.path.join(ROOT, "samples", "ie-course", "evm.m"),
           encoding="utf-8").read()
sys.path.insert(0, ROOT)

N, PD, AT = 8, 12, 7
BAC_C = [120000, 180000, 90000, 240000, 150000, 200000,
         80000, 140000]
PLAN_C = [F(100, 100), F(90, 100), F(80, 100), F(60, 100),
          F(50, 100), F(40, 100), F(30, 100), F(20, 100)]
EARN_C = [F(100, 100), F(85, 100), F(75, 100), F(55, 100),
          F(45, 100), F(35, 100), F(35, 100), F(15, 100)]
AC_C = [128000, 165000, 70000, 145000, 72000, 78000,
        30000, 24000]
CUM_C = [40000, 110000, 205000, 320000, 445000, 575000,
         705000, 825000, 935000, 1030000, 1110000, 1200000]

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def close(a, b, tol=1e-7):
    return abs(a - b) <= tol * max(1.0, abs(b))


# --- instance parsed from the .m -------------------------
def parse_array(name):
    body = re.search(rf"^{name} = \[(.*?)\];", SRC,
                     re.M | re.S).group(1)
    body = body.replace("...", " ")
    return [float(v) for v in
            re.findall(r"-?[0-9]+(?:\.[0-9]+)?", body)]


bac_p = parse_array("BAC")
plan_p = parse_array("plan_pct")
earn_p = parse_array("earn_pct")
ac_p = parse_array("AC")
cum_p = parse_array("cum_pv")
for got, want, lab in [
        (bac_p, BAC_C, "BAC"), (ac_p, AC_C, "AC"),
        (cum_p, CUM_C, "cum_pv")]:
    check(len(got) == len(want), f"{lab} length in .m")
    for i, (g, w) in enumerate(zip(got, want)):
        check(g == w, f"{lab}[{i}] in .m")
for got, want, lab in [(plan_p, PLAN_C, "plan_pct"),
                       (earn_p, EARN_C, "earn_pct")]:
    check(len(got) == N, f"{lab} length in .m")
    for i, (g, w) in enumerate(zip(got, want)):
        check(close(g, float(w), 1e-12), f"{lab}[{i}] in .m")

# --- exact rational recomputation ------------------------
PV = [F(b) * p for b, p in zip(BAC_C, PLAN_C)]
EV = [F(b) * e for b, e in zip(BAC_C, EARN_C)]
CV = [ev - ac for ev, ac in zip(EV, AC_C)]
SV = [ev - pv for ev, pv in zip(EV, PV)]
CPI = [ev / ac for ev, ac in zip(EV, AC_C)]
SPI = [ev / pv for ev, pv in zip(EV, PV)]
BAC_t, PV_t, EV_t, AC_t = (sum(BAC_C), sum(PV), sum(EV),
                           sum(AC_C))
CV_t, SV_t = EV_t - AC_t, EV_t - PV_t
CPI_t, SPI_t = EV_t / AC_t, EV_t / PV_t

# hand totals
for got, want, lab in [(BAC_t, 1200000, "BAC hand"),
                       (PV_t, 705000, "PV hand"),
                       (EV_t, 659000, "EV hand"),
                       (AC_t, 712000, "AC hand"),
                       (CV_t, -53000, "CV hand"),
                       (SV_t, -46000, "SV hand")]:
    check(got == want, lab)

totals = [BAC_t, PV_t, EV_t, AC_t, CV_t, SV_t, CPI_t,
          SPI_t, 100 * CV_t / EV_t, 100 * SV_t / PV_t,
          100 * EV_t / BAC_t, 100 * AC_t / BAC_t,
          100 * PV_t / BAC_t]
EAC = [AC_t + (BAC_t - EV_t), F(BAC_t) / CPI_t,
       AC_t + (BAC_t - EV_t) / (CPI_t * SPI_t)]
ETC = [e - AC_t for e in EAC]
VAC = [BAC_t - e for e in EAC]
VAC_pct = [100 * v / BAC_t for v in VAC]
TCPI_BAC = (BAC_t - EV_t) / (BAC_t - AC_t)
TCPI_EAC = (BAC_t - EV_t) / (EAC[1] - AC_t)
IEAC = [min(EAC), max(EAC)]

# earned schedule via numpy.interp (different route)
months = np.arange(0, PD + 1, dtype=float)
curve = np.array([0] + CUM_C, dtype=float)
ES = float(np.interp(float(EV_t), curve, months))
SVt = ES - AT
SPIt = ES / AT
dur_spi = PD / float(SPI_t)
dur_spit = PD / SPIt
PV_at_ES = float(np.interp(ES, months, curve))

flags = [float(CPI_t < 1), float(SPI_t < 1),
         float(TCPI_BAC > F(110, 100)), float(VAC[1] < 0)]
f_scen = [F(8, 10), F(9, 10), F(1), F(11, 10)]
EAC_scen = [AC_t + (BAC_t - EV_t) / f for f in f_scen]
VAC_scen = [BAC_t - e for e in EAC_scen]
CV_share = [100 * c / CV_t for c in CV]
SV_share = [100 * s / SV_t for s in SV]

expected = ([N, PD, AT] + BAC_C
            + [float(p) for p in PLAN_C]
            + [float(e) for e in EARN_C] + AC_C
            + [float(x) for x in PV + EV + CV + SV
               + CPI + SPI]
            + [float(x) for x in totals]
            + [float(x) for x in EAC + ETC + VAC
               + VAC_pct]
            + [float(TCPI_BAC), float(TCPI_EAC)]
            + [float(x) for x in IEAC] + CUM_C
            + [ES, SVt, SPIt, dur_spi, dur_spit] + flags
            + [float(f) for f in f_scen]
            + [float(x) for x in EAC_scen + VAC_scen]
            + [float(x) for x in CV_share + SV_share]
            + [PV_at_ES])

# numpy vectorised cross-route for the package block
bac_n = np.array(BAC_C, float)
pv_n = bac_n * np.array([float(p) for p in PLAN_C])
ev_n = bac_n * np.array([float(e) for e in EARN_C])
for i in range(N):
    check(close(pv_n[i], float(PV[i]), 1e-12),
          f"numpy PV[{i}] vs exact")
    check(close(ev_n[i], float(EV[i]), 1e-12),
          f"numpy EV[{i}] vs exact")
    check(close(ev_n[i] / AC_C[i], float(CPI[i]), 1e-12),
          f"numpy CPI[{i}] vs exact")
    check(close(ev_n[i] / pv_n[i], float(SPI[i]), 1e-12),
          f"numpy SPI[{i}] vs exact")

# --- structural identities -------------------------------
for k in range(3):
    check(EAC[k] == AC_t + ETC[k], f"EAC=AC+ETC [{k}]")
    check(VAC[k] == BAC_t - EAC[k], f"VAC=BAC-EAC [{k}]")
check(AC_t + (BAC_t - EV_t) / TCPI_BAC == BAC_t,
      "TCPI(BAC) inverts to BAC")
check(AC_t + (BAC_t - EV_t) / TCPI_EAC == EAC[1],
      "TCPI(EAC) inverts to EAC_CPI")
check(sum(CV_share) == 100, "CV shares sum to 100")
check(sum(SV_share) == 100, "SV shares sum to 100")
check(all(EAC_scen[k] > EAC_scen[k + 1] for k in range(3)),
      "scenario EAC decreasing in f")
check(EAC_scen[2] == EAC[0],
      "scenario f=1 equals atypical EAC")
check(all(CUM_C[k] < CUM_C[k + 1] for k in range(PD - 1)),
      "S-curve strictly increasing")
check(CUM_C[AT - 1] == PV_t, "cum_pv[AT] = PV total")
check(CUM_C[PD - 1] == BAC_t, "cum_pv[PD] = BAC")
check(close(PV_at_ES, float(EV_t), 1e-9),
      "PV at ES returns EV")
lo = int(np.floor(ES))
check(curve[lo] <= float(EV_t) <= curve[lo + 1],
      "ES bracketed by S-curve")
check(ES < AT and SVt < 0 and SPIt < 1,
      "behind schedule in time units")
check(IEAC[0] == EAC[0] and IEAC[1] == EAC[2],
      "IEAC range is atypical..composite")
check(CPI_t < 1 and SPI_t < 1 and VAC[1] < 0,
      "over budget and behind schedule verdicts")
check(SPI[6] > 1 and all(SPI[i] <= 1 for i in range(N)
                         if i != 6),
      "only package 7 ahead of schedule")
check(all(c < 0 for c in CV), "every package over cost")

# Monte Carlo sanity: remaining work at noisy CPI
rng = np.random.default_rng(384)
eff = float(CPI_t) * np.exp(rng.normal(0.0, 0.05, 200000)
                            - 0.5 * 0.05 ** 2)
final = float(AC_t) + float(BAC_t - EV_t) / eff
check(abs(np.median(final) - float(EAC[1]))
      <= 0.01 * float(EAC[1]),
      "MC median final cost near CPI EAC")

# --- run the .m twice ------------------------------------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
check(len(v) == len(expected),
      f"printed {len(v)} values, expected {len(expected)}")
for i, (g, w) in enumerate(zip(v, expected)):
    check(close(g, w), f"printed[{i}] {g} != {w}")

print(f"EVM: BAC {BAC_t}, PV {PV_t}, EV {EV_t}, "
      f"AC {AC_t}, CPI {float(CPI_t):.6f}, "
      f"SPI {float(SPI_t):.6f}, EAC(CPI) "
      f"{float(EAC[1]):.2f}, TCPI(BAC) "
      f"{float(TCPI_BAC):.6f}, ES {ES:.6f} mo, "
      f"SPI(t) {SPIt:.6f}")
if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for lab in failures[:20]:
        print("  -", lab)
    sys.exit(1)
print(f"PASS {checks}/{checks}")
