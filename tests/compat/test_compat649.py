#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 649 Satellite Communications compat.

D1-D8 of step 646 (fuzz646-fa.md) addressed in
ext_compat649.py: 16 overrides + 1 new documented name
(gaussianAntenna).  Witnesses: documented MathWorks
defaults/formulas (SampleTime (Stop-Start)/99, MODCOD=1,
DFL=15928/18448, MaskElevationAngle, MaxViewAngle access
condition, gaussian antenna D=1 eta=0.65), ITU-R P.838
rain specific-attenuation table, TLE fixed columns and
mod-10 checksum, J2 secular nodal regression, ETSI APSK
ring ratios, and independent geometry/link-budget
recomputation.  One expectedFailure pin per defect for
the unverified remainder.
"""
import math
import os
import tempfile
import unittest

import numpy as np

import mr

MU = 3.986004418e14
RE = 6378137.0
CLIGHT = 299792458.0
J2 = 1.08262668e-3

TLE_L1 = ("1 25544U 98067A   25352.21621920  .00008098"
          "  00000-0  15154-3 0  9994")
TLE_L2 = ("2 25544  51.6313 115.3593 0003170 265.6107"
          "  94.4519 15.49648163543704")


def env(src):
    return mr.run_source(src).env


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


def tle_src(extra=""):
    return ("sc=satelliteScenario();"
            f"l1='{TLE_L1}'; l2='{TLE_L2}';"
            "sat=satellite(sc,[l1 char(10) l2]);" + extra)


class TestCompat649(unittest.TestCase):
    def test_new_name(self):
        self.assertIn("gaussianAntenna", mr.BUILTINS)

    # ----- D1: P.838 rain + config ranges -----
    def test_d1_p838_gamma(self):
        # f=15 GHz table row: kH=0.0367 aH=1.154,
        # kV=0.0335 aV=1.128; el=90 -> mix term zero
        e = env("cfg=p618Config('Frequency',15e9,"
                "'ElevationAngle',90);"
                "[pl,x,ts]=p618PropagationLosses(cfg,"
                "'RainRate',10); s=[pl.GammaR pl.Ar];")
        kh, kv, ah, av = 0.0367, 0.0335, 1.154, 1.128
        k = (kh + kv) / 2
        alpha = (kh * ah + kv * av) / (2 * k)
        gamma = k * 10 ** alpha
        np.testing.assert_allclose(
            get(e).ravel(), [gamma, gamma], rtol=1e-12)
        # documented config range enforced
        with self.assertRaises(Exception):
            env("c=p618Config('Frequency',100e9);"
                "s=c.Frequency;")
        with self.assertRaises(Exception):
            env("c=p618Config('ElevationAngle',2);"
                "s=c.ElevationAngle;")

    # ----- D2: TLE -----
    def test_d2_tle(self):
        e = env(tle_src(
            "s=[sat.SemiMajorAxis sat.Eccentricity "
            "sat.Inclination sat.RAAN "
            "sat.ArgumentOfPeriapsis sat.MeanAnomaly "
            "sat.MeanMotion sat.CatalogNumber sat.Period];"))
        mm = 15.49648163
        n = mm * 2 * math.pi / 86400
        a_axis = (MU / n ** 2) ** (1 / 3)
        np.testing.assert_allclose(
            get(e).ravel(),
            [a_axis, 0.0003170, 51.6313, 115.3593,
             265.6107, 94.4519, mm, 25544,
             86400 / mm], rtol=1e-9)
        # propagator default for TLE is sgp4
        e = env(tle_src(
            "s=strcmp(sat.OrbitPropagator,'sgp4');"))
        self.assertTrue(bool(get(e).ravel()[0]))
        # bad checksum rejected
        bad = TLE_L2[:-1] + str((int(TLE_L2[-1]) + 1) % 10)
        with self.assertRaises(Exception):
            env("sc=satelliteScenario();"
                f"l1='{TLE_L1}'; l2='{bad}';"
                "sat=satellite(sc,[l1 char(10) l2]);"
                "s=sat.SemiMajorAxis;")
        # TLE from a real file
        with tempfile.NamedTemporaryFile(
                "w", suffix=".tle", delete=False) as fh:
            fh.write("ISS (ZARYA)\n" + TLE_L1 + "\n"
                     + TLE_L2 + "\n")
            path = fh.name
        try:
            e = env("sc=satelliteScenario();"
                    f"sat=satellite(sc,'{path}');"
                    "s=sat.CatalogNumber;")
            self.assertEqual(float(get(e).ravel()[0]),
                             25544)
        finally:
            os.unlink(path)

    # ----- D3: scenario sample time / datetime -----
    def test_d3_scenario(self):
        e = env("sc=satelliteScenario(0,9900);"
                "s=sc.SampleTime;")
        self.assertEqual(float(get(e).ravel()[0]), 100)
        e = env("sc=satelliteScenario(0,0);"
                "s=sc.SampleTime;")
        self.assertEqual(float(get(e).ravel()[0]), 60)
        e = env("sc=satelliteScenario(0,9900,7);"
                "s=sc.SampleTime;")
        self.assertEqual(float(get(e).ravel()[0]), 7)
        e = env("sc=satelliteScenario("
                "datetime(2020,1,1),datetime(2020,1,2));"
                "s=[sc.SampleTime sc.StopTime];")
        np.testing.assert_allclose(
            get(e).ravel(), [86400 / 99, 86400],
            rtol=1e-12)
        e = env("sc=satelliteScenario('StartTime',0,"
                "'StopTime',9900); s=sc.SampleTime;")
        self.assertEqual(float(get(e).ravel()[0]), 100)

    # ----- D4: propagator + J2 secular -----
    def test_d4_j2(self):
        e = env("sc=satelliteScenario();"
                "sat=satellite(sc,6793000,0.001,51.6,0,0,0);"
                "s=strcmp(sat.OrbitPropagator,"
                "'two-body-keplerian');")
        self.assertTrue(bool(get(e).ravel()[0]))
        e = env(
            "sc=satelliteScenario();"
            "a=satellite(sc,6793000,0.001,51.6,0,0,0);"
            "b=satellite(sc,6793000,0.001,51.6,0,0,0,"
            "'OrbitPropagator','sgp4');"
            "[p1,v1]=states(a,86400);"
            "[p2,v2]=states(b,86400);"
            "s=[norm(p2-p1) norm(p2)];")
        diff, radius = get(e).ravel()
        # nodal regression -1.5*J2*(Re/p)^2*n*cos(i):
        # about -5 deg/day for this orbit, so the one-day
        # position offset is hundreds of km, not zero and
        # not an orbit diameter
        a_axis, ecc, inc = 6793000, 0.001, math.radians(51.6)
        n = math.sqrt(MU / a_axis ** 3)
        p = a_axis * (1 - ecc ** 2)
        draan_deg_day = math.degrees(
            -1.5 * J2 * (RE / p) ** 2 * n
            * math.cos(inc)) * 86400
        self.assertTrue(-5.5 < draan_deg_day < -4.5,
                        draan_deg_day)
        self.assertTrue(1e5 < diff < 1e6, diff)
        self.assertTrue(
            a_axis * (1 - ecc) - 1 < radius
            < a_axis * (1 + ecc) + 1)

    # ----- D5: DVB-S2 defaults + waveform -----
    def test_d5_dvbs2(self):
        e = env("g=dvbs2WaveformGenerator();"
                "s=[g.MODCOD g.DFL g.RolloffFactor];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [1, 15928, 0.35])
        e = env("g=dvbs2xWaveformGenerator();"
                "s=[g.DFL g.DecimalCode];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [18448, 132])
        # normal FEC frame 64800 bits, QPSK -> 32400
        # symbols, sps=4 -> 129600 samples, unit power
        e = env("g=dvbs2WaveformGenerator();"
                "w=g(ones(100,1));"
                "s=[length(w) mean(abs(w).^2)];")
        length, power = get(e).ravel()
        self.assertEqual(length, 129600)
        self.assertTrue(0.9 < power < 1.1, power)
        # MODCOD 18 = 16APSK 2/3: 64800/4*4 samples
        e = env("g=dvbs2WaveformGenerator('MODCOD',18);"
                "w=g(ones(100,1)); s=length(w);")
        self.assertEqual(float(get(e).ravel()[0]), 64800)
        # short FEC frame 16200 bits QPSK sps=4
        e = env("g=dvbs2WaveformGenerator("
                "'FECFrame','short');"
                "w=g(ones(100,1)); s=length(w);")
        self.assertEqual(float(get(e).ravel()[0]), 32400)

    # ----- D6: APSK 8 / 64 -----
    def test_d6_apsk(self):
        for M in (8, 64):
            e = env(f"x=(0:{M - 1})';"
                    f"y=dvbsapskmod(x,{M},'s2x');"
                    f"z=dvbsapskdemod(y,{M},'s2x');"
                    "s=[max(abs(z-x)) mean(abs(y).^2)];")
            np.testing.assert_allclose(
                get(e).ravel(), [0, 1], atol=1e-12)
        # 64APSK ring radii ratios 1 : 2.4 : 4.3 : 7.0
        e = env("y=dvbsapskmod((0:63)',64,'s2x'); s=y;")
        radii = sorted(set(np.round(
            np.abs(np.asarray(e["s"], dtype=complex)
                   .ravel()), 9)))
        counts = [4, 12, 20, 28]
        gammas = [1.0, 2.4, 4.3, 7.0]
        norm = math.sqrt(sum(c * g * g for c, g in
                             zip(counts, gammas)) / 64)
        np.testing.assert_allclose(
            radii, [g / norm for g in gammas], rtol=1e-7)
        # 8APSK 100/180 ring ratios 1 : 5.32 : 6.8
        e = env("y=dvbsapskmod((0:7)',8,'s2x','100/180');"
                "s=y;")
        radii = sorted(set(np.round(
            np.abs(np.asarray(e["s"], dtype=complex)
                   .ravel()), 9)))
        counts = [2, 4, 2]
        gammas = [1.0, 5.32, 6.8]
        norm = math.sqrt(sum(c * g * g for c, g in
                             zip(counts, gammas)) / 8)
        np.testing.assert_allclose(
            radii, [g / norm for g in gammas], rtol=1e-7)
        # documented invalid combinations rejected
        with self.assertRaises(Exception):
            env("y=dvbsapskmod(0,64,'s2'); s=abs(y);")
        with self.assertRaises(Exception):
            env("y=dvbsapskmod(0,8,'s2x','short');"
                "s=abs(y);")

    # ----- D7: conical sensor access -----
    def test_d7_sensor_access(self):
        base = ("sc=satelliteScenario();"
                "sat=satellite(sc,7000000,0,0,0,0,0);")
        e = env(base + "gs=groundStation(sc,0,30);"
                "cs=conicalSensor(sat,'MaxViewAngle',5);"
                "s=accessStatus(access(cs,gs),0);")
        self.assertEqual(float(get(e).ravel()[0]), 0)
        e = env(base + "gs=groundStation(sc,0,0);"
                "cs=conicalSensor(sat,'MaxViewAngle',90);"
                "s=accessStatus(access(cs,gs),0);")
        self.assertEqual(float(get(e).ravel()[0]), 1)
        # narrow cone overhead still passes at t=0 and
        # fails once the satellite has moved on
        e = env(base + "gs=groundStation(sc,0,0);"
                "cs=conicalSensor(sat,'MaxViewAngle',10);"
                "s=accessStatus(access(cs,gs),[0 600]);")
        np.testing.assert_allclose(get(e).ravel(), [1, 0])
        with self.assertRaises(Exception):
            env(base + "cs=conicalSensor(sat,"
                "'MaxViewAngle',200); s=cs.MaxViewAngle;")

    # ----- D8: mask + gaussian antenna -----
    def test_d8_mask_and_antenna(self):
        base = ("sc=satelliteScenario();"
                "sat=satellite(sc,7000000,0,0,0,0,0);")
        # elevation at lon 5 is about 44 deg (aer)
        e = env(base + "gs=groundStation(sc,0,5,"
                "'MaskElevationAngle',80);"
                "s=[gs.MaskElevationAngle "
                "accessStatus(access(gs,sat),0)];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [80, 0])
        e = env(base + "gs=groundStation(sc,0,5,"
                "'MaskElevationAngle',10);"
                "s=accessStatus(access(gs,sat),0);")
        self.assertEqual(float(get(e).ravel()[0]), 1)
        # azimuth-dependent mask: az of sat from gs at
        # lon 5 is 270 (due west), mask 80 there
        e = env(base + "gs=groundStation(sc,0,5,"
                "'MaskElevationAngle',[0 80],"
                "'MaskAzimuthEdges',[0 180 360]);"
                "s=accessStatus(access(gs,sat),0);")
        self.assertEqual(float(get(e).ravel()[0]), 0)
        # gaussian antenna peak gain eta*(pi*D/lambda)^2
        e = env(base + "tx=transmitter(sat);"
                "ant=gaussianAntenna(tx);"
                "s=[ant.DishDiameter "
                "ant.ApertureEfficiency ant.PeakGain "
                "tx.Gain];")
        lam = CLIGHT / 2.5e9
        peak = 10 * math.log10(0.65 * (math.pi / lam) ** 2)
        np.testing.assert_allclose(
            get(e).ravel(), [1, 0.65, peak, peak],
            rtol=1e-12)
        # ebno overhead: default dish gain, no pointing
        # loss; equals explicit-Gain chain at peak gain
        e = env(base + "gs=groundStation(sc,0,0);"
                "[e1,t]=ebno(link(transmitter(sat),"
                "receiver(gs)),0);"
                f"[e2,t]=ebno(link(transmitter(sat,"
                f"'Gain',{peak!r}),receiver(gs)),0);"
                "s=[e1 e2];")
        v = get(e).ravel()
        self.assertAlmostEqual(v[0], v[1], places=9)
        # pointing loss at lon 0.5: independent geometry
        e = env(base + "gs=groundStation(sc,0,0.5);"
                "[e1,t]=ebno(link(transmitter(sat),"
                "receiver(gs)),0);"
                f"[e2,t]=ebno(link(transmitter(sat,"
                f"'Gain',{peak!r}),receiver(gs)),0);"
                "s=e2-e1;")
        flat = 1 / 298.257223563
        e2_ = flat * (2 - flat)
        lat, lon = 0.0, math.radians(0.5)
        N = RE / math.sqrt(1 - e2_ * math.sin(lat) ** 2)
        g = np.array([N * math.cos(lon), N * math.sin(lon),
                      0.0])
        r_sat = np.array([7000000.0, 0.0, 0.0])
        to_gs = g - r_sat
        off = math.degrees(math.acos(
            np.dot(-r_sat, to_gs)
            / (np.linalg.norm(r_sat)
               * np.linalg.norm(to_gs))))
        beamwidth = 70 * lam / 1.0
        want_loss = min(60.0, 12 * (off / beamwidth) ** 2)
        self.assertAlmostEqual(float(get(e).ravel()[0]),
                               want_loss, places=6)
        # mask cuts ebno to -Inf
        e = env(base + "gs=groundStation(sc,0,5,"
                "'MaskElevationAngle',80);"
                "[e1,t]=ebno(link(transmitter(sat),"
                "receiver(gs)),0); s=e1;")
        self.assertTrue(np.isinf(get(e).ravel()[0])
                        and get(e).ravel()[0] < 0)

    # ----- pins: unverified remainder, one per defect --
    @unittest.expectedFailure
    def test_pin_d1_site_diversity_correlation(self):
        # MathWorks P.618 site diversity is correlated;
        # ours is the independence product
        e = env("c=p618Config('TotalAnnualExceedance',1);"
                "s=p618SiteDiversityOutage(c,c);")
        self.assertGreater(float(get(e).ravel()[0]),
                           0.01 * 0.01)

    @unittest.expectedFailure
    def test_pin_d2_omm(self):
        e = env("sc=satelliteScenario();"
                "sat=satellite(sc,'sat.omm');"
                "s=sat.SemiMajorAxis;")
        self.assertGreater(float(get(e).ravel()[0]), 0)

    @unittest.expectedFailure
    def test_pin_d3_starttime_datetime(self):
        e = env("sc=satelliteScenario("
                "datetime(2020,1,1),datetime(2020,1,2));"
                "s=isdatetime(sc.StartTime);")
        self.assertEqual(float(get(e).ravel()[0]), 1)

    @unittest.expectedFailure
    def test_pin_d4_aer_sgp4_drift(self):
        # aer still uses Keplerian elements; with sgp4
        # the one-day look angle must move with J2 drift
        e = env(
            "sc=satelliteScenario();"
            "a=satellite(sc,6793000,0.001,51.6,0,0,0);"
            "b=satellite(sc,6793000,0.001,51.6,0,0,0,"
            "'OrbitPropagator','sgp4');"
            "gs=groundStation(sc,0,0);"
            "[az1,el1,r1]=aer(gs,a,86400);"
            "[az2,el2,r2]=aer(gs,b,86400);"
            "s=abs(el2-el1)+abs(az2-az1);")
        self.assertGreater(float(get(e).ravel()[0]), 0.01)

    @unittest.expectedFailure
    def test_pin_d5_pl_header(self):
        # DVB-S2 PL header (SOF+PLS, 90 symbols) is the
        # same for all-zero and all-one input; ours maps
        # input bits directly (no LDPC/PL framing)
        e = env("g=dvbs2WaveformGenerator();"
                "w0=g(zeros(100,1)); w1=g(ones(100,1));"
                "s=max(abs(w0(1:360)-w1(1:360)));")
        self.assertEqual(float(get(e).ravel()[0]), 0)

    @unittest.expectedFailure
    def test_pin_d6_apsk256(self):
        e = env("x=(0:255)'; y=dvbsapskmod(x,256,'s2x');"
                "z=dvbsapskdemod(y,256,'s2x');"
                "s=max(abs(z-x));")
        self.assertEqual(float(get(e).ravel()[0]), 0)

    @unittest.expectedFailure
    def test_pin_d7_point_at(self):
        self.assertIn("pointAt", mr.BUILTINS)

    @unittest.expectedFailure
    def test_pin_d8_gaussian_in_place(self):
        # MathWorks gaussianAntenna modifies trx in
        # place (handle); ours returns a struct only
        e = env("sc=satelliteScenario();"
                "sat=satellite(sc,7000000,0,0,0,0,0);"
                "tx=transmitter(sat);"
                "gaussianAntenna(tx,'DishDiameter',2);"
                "s=tx.DishDiameter;")
        self.assertEqual(float(get(e).ravel()[0]), 2)


if __name__ == "__main__":
    unittest.main()
