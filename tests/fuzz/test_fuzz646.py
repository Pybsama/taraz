#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 646 Satellite Communications core.

24 documented names, all absent at lane start (builtin
5106): satelliteScenario, satellite, groundStation, states,
aer, access, accessStatus, accessIntervals,
accessPercentage, conicalSensor, gimbal, transmitter,
receiver, link, ebno, p618Config, p618PropagationLosses,
p618SiteDiversityOutage, satelliteCNRConfig, satelliteCNR,
dvbs2WaveformGenerator, dvbs2xWaveformGenerator,
dvbsapskmod, dvbsapskdemod.  Contracts from official
MathWorks pages.  Seeded fuzz (three seeds) against
independent references written separately here: bisection
Kepler solver with explicit rotation matrices, ENU look
angles from geodetic coordinates, documented satelliteCNR
link-budget formulas, FSPL/EbNo chain, access geometry and
APSK ring geometry.  Twelve undocumented names rejected.
Deviations D1-D8 in fuzz646-fa.md; D2-D8 pins removed at
step 649 (compat649-fa.md), D1 pin remains.
"""
import math
import unittest

import numpy as np

import mr

NAMES = ("satelliteScenario satellite groundStation states "
         "aer access accessStatus accessIntervals "
         "accessPercentage conicalSensor gimbal "
         "transmitter receiver link ebno p618Config "
         "p618PropagationLosses p618SiteDiversityOutage "
         "satelliteCNRConfig satelliteCNR "
         "dvbs2WaveformGenerator dvbs2xWaveformGenerator "
         "dvbsapskmod dvbsapskdemod").split()
REJECTED = ("satcomLinkBudget satelliteLinkBudget "
            "linkBudget eirp gtRatio dopplerShift "
            "slantRange lookAngles orbitalPeriod "
            "keplerPropagate satellitePER "
            "rainAttenuation").split()

MU = 3.986004418e14
RE = 6378137.0
OMEGA = 7.2921150e-5
CLIGHT = 299792458.0
KB = 1.380649e-23


def env(src):
    return mr.run_source(src).env


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


def cget(e, key="s"):
    return np.asarray(e[key], dtype=complex)


# ----- independent references -----
def ref_state(a, e, inc, raan, argp, nu0, t):
    """Two-body state; Kepler by bisection, rotations
    built as three separate axis matrices."""
    inc, raan, argp, nu0 = [math.radians(x) for x in
                            (inc, raan, argp, nu0)]
    n = math.sqrt(MU / a ** 3)
    E0 = math.atan2(math.sqrt(1 - e * e) * math.sin(nu0),
                    e + math.cos(nu0))
    M = E0 - e * math.sin(E0) + n * t
    lo, hi = M - math.pi, M + math.pi
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if mid - e * math.sin(mid) < M:
            lo = mid
        else:
            hi = mid
    E = 0.5 * (lo + hi)
    nu = math.atan2(math.sqrt(1 - e * e) * math.sin(E),
                    math.cos(E) - e)
    r = a * (1 - e * math.cos(E))
    xp = np.array([r * math.cos(nu), r * math.sin(nu), 0.0])
    h = math.sqrt(MU * a * (1 - e * e))
    vp = np.array([-MU / h * math.sin(nu),
                   MU / h * (e + math.cos(nu)), 0.0])
    Rz = lambda th: np.array(
        [[math.cos(th), -math.sin(th), 0],
         [math.sin(th), math.cos(th), 0], [0, 0, 1]])
    Rx = lambda th: np.array(
        [[1, 0, 0], [0, math.cos(th), -math.sin(th)],
         [0, math.sin(th), math.cos(th)]])
    R = Rz(raan) @ Rx(inc) @ Rz(argp)
    return R @ xp, R @ vp


def ref_aer(lat, lon, alt, elem, t):
    """Look angles via spherical-trig ENU basis."""
    r_eci, _ = ref_state(*elem, t)
    th = OMEGA * t
    r_ecef = np.array([
        math.cos(th) * r_eci[0] + math.sin(th) * r_eci[1],
        -math.sin(th) * r_eci[0] + math.cos(th) * r_eci[1],
        r_eci[2]])
    la, lo = math.radians(lat), math.radians(lon)
    flat = 1 / 298.257223563
    e2 = flat * (2 - flat)
    N = RE / math.sqrt(1 - e2 * math.sin(la) ** 2)
    g = np.array([(N + alt) * math.cos(la) * math.cos(lo),
                  (N + alt) * math.cos(la) * math.sin(lo),
                  (N * (1 - e2) + alt) * math.sin(la)])
    d = r_ecef - g
    east = np.array([-math.sin(lo), math.cos(lo), 0])
    north = np.array([-math.sin(la) * math.cos(lo),
                      -math.sin(la) * math.sin(lo),
                      math.cos(la)])
    up = np.array([math.cos(la) * math.cos(lo),
                   math.cos(la) * math.sin(lo),
                   math.sin(la)])
    rng = np.linalg.norm(d)
    az = math.degrees(math.atan2(d @ east, d @ north)) % 360
    el = math.degrees(math.asin((d @ up) / rng))
    return az, el, rng


def ref_cnr(p):
    eirp = p[0] - p[1] + p[2]
    fspl = 20 * math.log10(4 * math.pi * p[3] * 1e3
                           * p[4] * 1e9 / CLIGHT)
    rip = eirp - fspl - p[5]
    cn0 = rip + p[6] - 10 * math.log10(KB) - p[7]
    return np.array([cn0 - 10 * math.log10(p[10]) - 60,
                     eirp, fspl, rip, cn0,
                     cn0 - 10 * math.log10(p[8]) - 60,
                     cn0 - 10 * math.log10(p[9]) - 60])


class TestFuzz646(unittest.TestCase):
    def test_names_and_rejected(self):
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS, n)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS, n)

    def test_documented_examples(self):
        # satelliteScenario default SampleTime 60 s
        e = env("c=satelliteScenario(); s=c.SampleTime;")
        self.assertEqual(float(get(e).ravel()[0]), 60)
        # groundStation documented defaults (Natick)
        e = env("sc=satelliteScenario(); "
                "gs=groundStation(sc); "
                "s=[gs.Latitude gs.Longitude gs.Altitude "
                "gs.MinElevationAngle];")
        np.testing.assert_allclose(
            get(e).ravel(), [42.3001, -71.3504, 0, 0])
        # p618Config documented defaults
        e = env("c=p618Config(); s=[c.Frequency "
                "c.ElevationAngle c.Latitude c.Longitude "
                "c.GasAnnualExceedance "
                "c.CloudAnnualExceedance "
                "c.RainAnnualExceedance "
                "c.ScintillationAnnualExceedance "
                "c.TotalAnnualExceedance "
                "c.PolarizationTiltAngle c.AntennaDiameter "
                "c.AntennaEfficiency];")
        np.testing.assert_allclose(
            get(e).ravel(),
            [14.25e9, 31.0769, 51.5, -0.14, 1, 1, 1, 1, 1,
             0, 1, 0.5])
        # satelliteCNRConfig documented defaults
        e = env("c=satelliteCNRConfig(); "
                "s=[c.TransmitterPower "
                "c.TransmitterSystemLoss "
                "c.TransmitterAntennaGain c.Distance "
                "c.Frequency c.MiscellaneousLoss "
                "c.ReceiverSystemLoss c.BitRate "
                "c.SymbolRate c.Bandwidth];")
        np.testing.assert_allclose(
            get(e).ravel(),
            [10, 0, 10, 3786, 14, 0, 0, 10, 10, 6])
        # satelliteCNR documented example, exact values
        e = env(
            "cfg=satelliteCNRConfig();"
            "cfg.TransmitterPower=17;"
            "cfg.TransmitterSystemLoss=9;"
            "cfg.TransmitterAntennaGain=38;"
            "cfg.Distance=40215; cfg.Frequency=11;"
            "cfg.MiscellaneousLoss=3.0103+2+1;"
            "cfg.GainToNoiseTemperatureRatio=25;"
            "cfg.ReceiverSystemLoss=2; cfg.BitRate=10;"
            "[cn,info]=satelliteCNR(cfg);"
            "s=[cn info.TransmitterEIRP info.FSPL "
            "info.ReceivedIsotropicPower "
            "info.CarrierToNoiseDensityRatio "
            "info.ReceivedEbNo info.ReceivedEsNo];")
        np.testing.assert_allclose(
            get(e).ravel(),
            [18.4440, 46, 205.3634, -165.3737, 86.2255,
             16.2255, 16.2255], atol=5e-5)
        # Keplerian satellite example elements + period
        e = env("sc=satelliteScenario(); "
                "sat=satellite(sc,10000000,0.01,0,0,0,0); "
                "s=[sat.SemiMajorAxis sat.Period];")
        want_period = 2 * math.pi * math.sqrt(1e7 ** 3 / MU)
        np.testing.assert_allclose(
            get(e).ravel(), [1e7, want_period], rtol=1e-12)
        # GEO-like overhead geometry: el 90 at equator
        e = env("sc=satelliteScenario(); "
                "sat=satellite(sc,42164000,0,0,0,0,0); "
                "gs=groundStation(sc,0,0); "
                "[az,el,r]=aer(gs,sat,0); s=[el r];")
        np.testing.assert_allclose(
            get(e).ravel(), [90, 42164000 - RE], rtol=1e-9)
        # ebno documented shape: below horizon -> -Inf
        e = env("sc=satelliteScenario(); "
                "sat=satellite(sc,7000000,0,0,0,0,180); "
                "gs=groundStation(sc,0,0); "
                "[e1,t]=ebno(link(transmitter(sat),"
                "receiver(gs)),0); s=e1;")
        self.assertTrue(np.isinf(get(e).ravel()[0])
                        and get(e).ravel()[0] < 0)
        # receiver RequiredEbNo default 10 (link example)
        e = env("sc=satelliteScenario(); "
                "gs=groundStation(sc,0,0); rx=receiver(gs); "
                "s=rx.RequiredEbNo;")
        self.assertEqual(float(get(e).ravel()[0]), 10)
        # DVB-S2 documented defaults
        e = env("g=dvbs2WaveformGenerator(); "
                "s=[g.NumInputStreams g.RolloffFactor "
                "g.FilterSpanInSymbols g.SamplesPerSymbol "
                "g.HasPilots];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [1, 0.35, 10, 4, 0])
        e = env("g=dvbs2xWaveformGenerator(); "
                "s=[g.RolloffFactor g.FilterSpanInSymbols "
                "g.SamplesPerSymbol];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [0.35, 10, 4])
        # APSK documented roundtrip shapes (32, s2, 4/5)
        e = env("x=(0:31)'; y=dvbsapskmod(x,32,'s2',"
                "'4/5'); z=dvbsapskdemod(y,32,'s2','4/5'); "
                "s=[max(abs(z-x)) mean(abs(y).^2)];")
        np.testing.assert_allclose(get(e).ravel(), [0, 1],
                                   atol=1e-12)

    def test_fuzz(self):
        cases = elements = mismatches = 0

        def cmp(got, want, tol=1e-6):
            nonlocal cases, elements, mismatches
            got = np.asarray(got, dtype=float).ravel()
            want = np.asarray(want, dtype=float).ravel()
            cases += 1
            elements += max(len(got), len(want))
            scale = np.maximum(1.0, np.abs(want))
            if len(got) != len(want) or not np.all(
                    np.abs(got - want) <= tol * scale):
                mismatches += 1
                print("MISMATCH case", cases, got, want)

        for seed in (646646, 2718, 42):
            rng = np.random.default_rng(seed)
            # Kepler propagation + look angles + access
            for _ in range(14):
                a = rng.uniform(6.8e6, 4.3e7)
                ecc = rng.uniform(0, 0.7)
                if a * (1 - ecc) < RE + 2e5:
                    ecc = max(0.0, 1 - (RE + 3e5) / a)
                inc = rng.uniform(0, 120)
                raan = rng.uniform(0, 360)
                argp = rng.uniform(0, 360)
                nu = rng.uniform(0, 360)
                lat = rng.uniform(-80, 80)
                lon = rng.uniform(-180, 180)
                alt = rng.uniform(0, 3000)
                minel = rng.uniform(0, 25)
                ts = rng.uniform(0, 20000, size=5)
                elem = (a, ecc, inc, raan, argp, nu)
                src = (
                    "sc=satelliteScenario();"
                    f"sat=satellite(sc,{a!r},{ecc!r},{inc!r},"
                    f"{raan!r},{argp!r},{nu!r});"
                    f"gs=groundStation(sc,{lat!r},{lon!r},"
                    f"'Altitude',{alt!r},"
                    f"'MinElevationAngle',{minel!r});"
                    f"t=[{' '.join(repr(float(x)) for x in ts)}];"
                    "[p,v]=states(sat,t);"
                    "[az,el,r]=aer(gs,sat,t);"
                    "acc=access(gs,sat);"
                    "st=accessStatus(acc,t);"
                    "pc=accessPercentage(acc,t);"
                    "s=[p(:)' v(:)' az el r st pc];")
                got = get(env(src)).ravel()
                want = []
                pos, vel, azs, els, rgs, sts = [], [], [], [], [], []
                for t in ts:
                    rp, rv = ref_state(*elem, t)
                    pos.extend(rp)
                    vel.extend(rv)
                    az, el, rg = ref_aer(lat, lon, alt,
                                         elem, t)
                    azs.append(az)
                    els.append(el)
                    rgs.append(rg)
                    sts.append(1.0 if el >= minel else 0.0)
                want = (pos + vel + azs + els + rgs + sts
                        + [100 * np.mean(sts)])
                cmp(got, want, tol=2e-7)
                # orbital energy / angular momentum invariants
                rp, rv = ref_state(*elem, ts[0])
                energy = 0.5 * rv @ rv - MU / np.linalg.norm(rp)
                cmp([energy], [-MU / (2 * a)], tol=1e-9)
            # satelliteCNR documented formulas
            for _ in range(16):
                p = [rng.uniform(0, 30), rng.uniform(0, 10),
                     rng.uniform(0, 45), rng.uniform(500, 45000),
                     rng.uniform(1, 40), rng.uniform(0, 10),
                     rng.uniform(-10, 35), rng.uniform(0, 5),
                     rng.uniform(0.1, 100),
                     rng.uniform(0.1, 100),
                     rng.uniform(0.1, 100)]
                src = ("cfg=satelliteCNRConfig("
                       f"'TransmitterPower',{p[0]!r},"
                       f"'TransmitterSystemLoss',{p[1]!r},"
                       f"'TransmitterAntennaGain',{p[2]!r},"
                       f"'Distance',{p[3]!r},"
                       f"'Frequency',{p[4]!r},"
                       f"'MiscellaneousLoss',{p[5]!r},"
                       "'GainToNoiseTemperatureRatio',"
                       f"{p[6]!r},"
                       f"'ReceiverSystemLoss',{p[7]!r},"
                       f"'BitRate',{p[8]!r},"
                       f"'SymbolRate',{p[9]!r},"
                       f"'Bandwidth',{p[10]!r});"
                       "[cn,info]=satelliteCNR(cfg);"
                       "s=[cn info.TransmitterEIRP info.FSPL "
                       "info.ReceivedIsotropicPower "
                       "info.CarrierToNoiseDensityRatio "
                       "info.ReceivedEbNo "
                       "info.ReceivedEsNo];")
                cmp(get(env(src)).ravel(), ref_cnr(p),
                    tol=1e-9)
            # ebno chain vs FSPL reference (overhead passes)
            for _ in range(10):
                a = rng.uniform(6.8e6, 2.0e7)
                freq = rng.uniform(1e9, 3e10)
                power = rng.uniform(0, 25)
                gain = rng.uniform(0, 30)
                gt = rng.uniform(-5, 30)
                bitrate = rng.uniform(0.1, 50)
                src = (
                    "sc=satelliteScenario();"
                    f"sat=satellite(sc,{a!r},0,0,0,0,0);"
                    "gs=groundStation(sc,0,0);"
                    f"tx=transmitter(sat,'Frequency',{freq!r},"
                    f"'Power',{power!r},'Gain',{gain!r},"
                    f"'BitRate',{bitrate!r});"
                    "rx=receiver(gs,"
                    f"'GainToNoiseTemperatureRatio',{gt!r});"
                    "[e1,t]=ebno(link(tx,rx),0); s=e1;")
                rng_m = a - RE
                fspl = 20 * math.log10(
                    4 * math.pi * rng_m * freq / CLIGHT)
                want = power + gain - fspl + gt \
                    - 10 * math.log10(KB) \
                    - 10 * math.log10(bitrate * 1e6)
                cmp(get(env(src)).ravel(), [want], tol=1e-9)
            # APSK roundtrip + ring radii + unit power
            for M, code, gammas in (
                    (16, "3/4", [1.0, 2.85]),
                    (16, "5/6", [1.0, 3.45]),
                    (32, "4/5", [1.0, 3.15, 5.54])):
                src = (f"x=(0:{M - 1})';"
                       f"y=dvbsapskmod(x,{M},'s2','{code}');"
                       f"z=dvbsapskdemod(y,{M},'s2','{code}');"
                       "s=[max(abs(z-x)) mean(abs(y).^2)];")
                cmp(get(env(src)).ravel(), [0, 1], tol=1e-12)
                e = env(f"y=dvbsapskmod((0:{M - 1})',{M},"
                        f"'s2','{code}'); s=y;")
                radii = sorted(set(np.round(
                    np.abs(cget(e).ravel()), 9)))
                counts = [4, 12, 16][:len(gammas)]
                norm = math.sqrt(sum(
                    c * g * g for c, g in
                    zip(counts, gammas)) / M)
                cmp(radii, [g / norm for g in gammas],
                    tol=1e-9)
            # p618 structure: total >= each part, sky temp
            for _ in range(8):
                f = rng.uniform(2e9, 4e10)
                el = rng.uniform(10, 80)
                src = (f"cfg=p618Config('Frequency',{f!r},"
                       f"'ElevationAngle',{el!r});"
                       "[pl,x,ts]=p618PropagationLosses(cfg);"
                       "s=[pl.Ag pl.Ac pl.Ar pl.As pl.At "
                       "x ts];")
                v = get(env(src)).ravel()
                cmp([v[4] >= max(v[:4]), 0 < v[6] < 295,
                     v[5] > 0], [1, 1, 1], tol=0)
                # independent re-derivation of stated model
                fg = f / 1e9
                slant = 1 / math.sin(math.radians(el))
                ag = (0.05 + 0.10 * math.exp(
                    -((fg - 22.2) / 6) ** 2)
                    + 0.002 * fg) * slant
                cmp([v[0]], [ag], tol=1e-9)
        print(f"fuzz646 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)

    @unittest.expectedFailure
    def test_d1_p618_documented_values(self):
        # Documented example needs ITU digital maps
        e = env("cfg=p618Config();"
                "cfg.RainAnnualExceedance=0.01;"
                "cfg.TotalAnnualExceedance=0.001;"
                "[pl,x,ts]=p618PropagationLosses(cfg);"
                "s=[pl.Ag pl.Ac pl.Ar pl.As pl.At x ts];")
        np.testing.assert_allclose(
            get(e).ravel(),
            [0.2269, 0.4552, 6.7981, 0.2633, 15.6091,
             32.8876, 267.4689], atol=5e-5)









if __name__ == "__main__":
    unittest.main()
