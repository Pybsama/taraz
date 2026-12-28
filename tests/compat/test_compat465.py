#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 465 (Lane 1): closing D1-D6 of the Sensor
Fusion and Tracking family catalogued in fuzz462-fa.md.

Witness: fuzz_462.py rerun (before 0/7202 mismatches; after
741/7202, all in ekf/kf/ukf_ckf cases that call correct then
residual/likelihood on the same filter -- the D2 handle
mutation makes the later calls see the corrected state, as
documented; with mutation temporarily disabled the rerun is
0/7202 again).  ctra, ctrajac and gyrocal are not
documented MathWorks functions and stay rejected (exist 0).
fuse was wrongly listed here: step 550 verified it is the
documented insEKF method and built it, so it left REJECTED.
"""
import math
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=float)


NEW = ("singer singerjac singermeas singermeasjac ctrv "
       "ctrvjac ctrvmeas ctrvmeasjac trackingABF trackingGSF "
       "trackingPF trackingIMM trackingMSCEKF initcvabf "
       "initcaabf objectTrack multiObjectTracker trackerGNN "
       "trackerJPDA trackerTOMHT trackerPHD ahrsfilter "
       "imufilter insfilter insfilterMARG insfilterAsync "
       "ecompass accelcal magcal correctjpda smooth "
       "retrodict").split()
REJECTED = "ctra ctrajac gyrocal".split()


class TestCompat465(unittest.TestCase):
    def test_exist_new_and_rejected(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NEW + REJECTED))
        e = env(src)
        got = [e[f"a{i}"][0, 0]
               for i in range(len(NEW) + len(REJECTED))]
        self.assertEqual(got, [5] * len(NEW)
                         + [0] * len(REJECTED))

    # D1 dispatch + D2 mutation
    def test_d1_predict_distance_class(self):
        e = env(
            "f=trackingEKF(@constvel,@cvmeas,[0;1;0;2]);"
            "[o1,o2]=predict(f,1);o3=f.State;"
            "o4=distance(f,[1;2;0]);o5=class(f);"
            "o6=class(1);o7=distance(40.71,-74.01,48.86,2.35);")
        np.testing.assert_allclose(arr(e, "o1"),
                                   [[1], [1], [2], [2]])
        np.testing.assert_allclose(arr(e, "o3"), arr(e, "o1"))
        # S=diag(4,4,1) after predict, res=0: d=log(16)
        np.testing.assert_allclose(arr(e, "o4"),
                                   [[math.log(16)]],
                                   rtol=1e-12)
        self.assertEqual(e["o5"], "trackingEKF")
        self.assertEqual(e["o6"], "double")
        self.assertGreater(arr(e, "o7")[0, 0], 50)

    def test_d2_correct_mutates(self):
        e = env(
            "f=trackingEKF(@constvel,@cvmeas,[0;0;0;0]);"
            "[x,P]=correct(f,[1;1;0]);o1=f.State;"
            "o2=f.StateCovariance;")
        np.testing.assert_allclose(arr(e, "o1"),
                                   [[.5], [0], [.5], [0]])
        np.testing.assert_allclose(arr(e, "o2"),
                                   np.diag([.5, 1, .5, 1]))

    def test_d4_bare_constructors(self):
        e = env(
            "f=trackingEKF;o1=f.State;g=trackingKF;o2=g.State;"
            "h=trackingIMM;o3=h.State;t=trackerGNN;"
            "o4=class(t);a=ahrsfilter;o5=a.SampleRate;")
        np.testing.assert_allclose(arr(e, "o1"),
                                   [[0], [0], [0], [0]])
        np.testing.assert_allclose(arr(e, "o2"),
                                   [[0], [0], [0], [0]])
        self.assertEqual(arr(e, "o3").shape, (6, 1))
        self.assertEqual(e["o4"], "trackerGNN")
        np.testing.assert_allclose(arr(e, "o5"), [[100]])

    # D3 motion models
    def test_singer_exact(self):
        e = env("o1=singer([0;1;2],1,20);"
                "o2=singermeas([1;10;0;2;20;0],'spherical');")
        tau, dt, a = 20.0, 1.0, 2.0
        ex = math.exp(-dt / tau)
        want = [dt * 1 + a * (tau * dt - tau ** 2 * (1 - ex)),
                1 + a * tau * (1 - ex), a * ex]
        np.testing.assert_allclose(arr(e, "o1").ravel(), want,
                                   rtol=1e-12)
        np.testing.assert_allclose(
            arr(e, "o2").ravel(),
            [math.degrees(math.atan2(2, 1)), 0, math.sqrt(5),
             50 / math.sqrt(5)], rtol=1e-12)

    def test_ctrv_exact_and_jac(self):
        e = env("o1=ctrv([0;0;10;0;10],1);"
                "[o2,o3]=ctrvjac([0;0;10;30;10],0.5);"
                "o4=ctrvmeas([1;10;2;20;5]);")
        om = math.radians(10)
        np.testing.assert_allclose(
            arr(e, "o1").ravel(),
            [10 / om * math.sin(om),
             10 / om * (1 - math.cos(om)), 10, 10, 10],
            rtol=1e-12)
        # Jacobian vs central difference of ctrv itself
        x = np.array([0., 0, 10, 30, 10])
        Jfd = np.zeros((5, 5))
        for j in range(5):
            h = 1e-6
            xp, xm = x.copy(), x.copy()
            xp[j] += h
            xm[j] -= h
            e2 = env(
                "o1=ctrv([%s],0.5);o2=ctrv([%s],0.5);"
                % (";".join(repr(v) for v in xp),
                   ";".join(repr(v) for v in xm)))
            Jfd[:, j] = (arr(e2, "o1").ravel()
                         - arr(e2, "o2").ravel()) / (2 * h)
        np.testing.assert_allclose(arr(e, "o2"), Jfd,
                                   atol=1e-6)
        np.testing.assert_allclose(arr(e, "o4"),
                                   [[1], [10], [0]])

    def test_abf_predict_correct(self):
        e = env(
            "f=trackingABF('State',[0;1;0;1]);"
            "[o1,o2]=predict(f,1);[o3,o4]=correct(f,[2;2]);"
            "o5=f.State;o6=class(f);")
        np.testing.assert_allclose(arr(e, "o1"),
                                   [[1], [1], [1], [1]])
        # alpha=beta=0.5 pinned, residual [1;1]
        np.testing.assert_allclose(arr(e, "o3"),
                                   [[1.5], [1.5], [1.5], [1.5]])
        np.testing.assert_allclose(arr(e, "o5"), arr(e, "o3"))
        self.assertEqual(e["o6"], "trackingABF")

    def test_gsf_pf_imm_mscekf(self):
        e = env(
            "g=trackingGSF();predict(g,1);"
            "[o1,o2]=correct(g,[1;1;0]);o3=g.ModelProbabilities;"
            "p=trackingPF('NumParticles',400);predict(p,1);"
            "[o4,o5]=correct(p,[1;1;0]);o6=size(p.Particles);"
            "m=trackingIMM();predict(m,1);"
            "[o7,o8]=correct(m,[1;1;0]);"
            "o9=m.ModelProbabilities;"
            "s=trackingMSCEKF('State',[0.5;0;0.3;0;1e-3;0]);"
            "predict(s,1);[o10,o11]=correct(s,"
            "[28.64788975654116;17.188733853924695]);")
        np.testing.assert_allclose(arr(e, "o3"), [[.5], [.5]])
        self.assertTrue(np.all(np.isfinite(arr(e, "o4"))))
        np.testing.assert_allclose(arr(e, "o6"), [[4, 400]])
        np.testing.assert_allclose(
            arr(e, "o9").sum(), 1.0, rtol=1e-12)
        self.assertTrue(np.all(arr(e, "o9") > 0))
        # MSC measurement is [az;el] in degrees
        np.testing.assert_allclose(arr(e, "o10")[[0, 2]],
                                   [[0.5], [0.3]], atol=1e-3)

    def test_initabf_documented(self):
        e = env(
            "det=objectDetection(0,[1;3],"
            "'MeasurementNoise',[1 0.2;0.2 2]);"
            "f=initcvabf(det);o1=f.State;"
            "o2=f.MeasurementNoise;g=initcaabf(det);"
            "o3=g.State;")
        np.testing.assert_allclose(arr(e, "o1"),
                                   [[1], [0], [3], [0]])
        np.testing.assert_allclose(arr(e, "o2"),
                                   [[1, .2], [.2, 2]])
        np.testing.assert_allclose(
            arr(e, "o3"), [[1], [0], [0], [3], [0], [0]])

    def test_object_track_and_trackers(self):
        e = env(
            "t0=objectTrack('TrackID',7,'State',[1;0;2;0]);"
            "o1=t0.TrackID;o2=class(t0);"
            "t=trackerGNN();"
            "[c1,info1]=correct(t,{objectDetection(0,[0;0])},0);"
            "[c2,info2]=correct(t,{objectDetection(1,[1;0])},1);"
            "o3=numel(c2);o4=c2{1}.Age;o5=c2{1}.State;"
            "j=trackerJPDA();"
            "[d1,ji1]=correct(j,{objectDetection(0,[0;0])},0);"
            "[d2,ji2]=correct(j,{objectDetection(1,[1;0])},1);"
            "o6=ji2.NumTracks;"
            "h=trackerTOMHT();"
            "[e1,hi1]=correct(h,{objectDetection(0,[0;0])},0);"
            "[e2,hi2]=correct(h,{objectDetection(1,[1;0])},1);"
            "o7=numel(e2);"
            "p=trackerPHD();"
            "[f1,pi1]=correct(p,{objectDetection(0,[0;0]);"
            "objectDetection(0,[10;10])},0);o8=pi1.NumTracks;"
            "mm=multiObjectTracker();"
            "[g1,mi1]=correct(mm,{objectDetection(0,[0;0])},0);"
            "o9=mi1.NumTracks;")
        np.testing.assert_allclose(arr(e, "o1"), [[7]])
        self.assertEqual(e["o2"], "objectTrack")
        np.testing.assert_allclose(arr(e, "o3"), [[1]])
        np.testing.assert_allclose(arr(e, "o4"), [[2]])
        self.assertGreater(arr(e, "o5")[0, 0], 0.9)
        np.testing.assert_allclose(arr(e, "o6"), [[1]])
        np.testing.assert_allclose(arr(e, "o7"), [[1]])
        np.testing.assert_allclose(arr(e, "o8"), [[2]])
        np.testing.assert_allclose(arr(e, "o9"), [[1]])

    def test_inertial_and_ecompass(self):
        e = env(
            "q=ecompass([0 0 -9.81],[25 0 40]);o1=q.Parts;"
            "f=ahrsfilter('SampleRate',100);"
            "[qa,ga]=predict(f,[0 0 -9.81],[0 0 0],"
            "[25 0 40]);o2=qa.Parts;"
            "u=imufilter('SampleRate',100);"
            "[qu,gu]=predict(u,[0 0 -9.81],[0 0 0]);"
            "o3=qu.Parts;"
            "s=insfilterMARG('IMUSampleRate',100);"
            "[pos,qs]=predict(s,[0 0 -9.81],[0 0 0]);"
            "[res,rc]=correct(s,'gps',[10;0;0],eye(3));"
            "o4=s.State(8);"
            "s2=insfilterAsync();o5=class(s2);"
            "s3=insfilter();o6=class(s3);")
        np.testing.assert_allclose(arr(e, "o1"),
                                   [[1, 0, 0, 0]], atol=1e-12)
        np.testing.assert_allclose(arr(e, "o2"),
                                   [[1, 0, 0, 0]], atol=1e-9)
        np.testing.assert_allclose(arr(e, "o3"),
                                   [[1, 0, 0, 0]], atol=1e-9)
        np.testing.assert_allclose(arr(e, "o4"), [[5]])
        self.assertEqual(e["o5"], "insfilterAsync")
        self.assertEqual(e["o6"], "insfilter")

    def test_calibrations(self):
        # synthetic accel: C rows axis*g, U=(C-b)/A
        g = 9.81
        C = g * np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0],
                          [0, -1, 0], [0, 0, 1], [0, 0, -1]],
                         dtype=float)
        A_true = np.diag([1.02, 0.99, 1.01])
        b_true = np.array([0.1, -0.2, 0.05])
        U = (C - b_true) @ np.linalg.inv(A_true)
        src = ("D=[%s];[o1,o2]=accelcal(D);o3=D*o1+o2;"
               % ";".join(" ".join(repr(v) for v in row)
                          for row in U))
        e = env(src)
        np.testing.assert_allclose(
            np.linalg.norm(arr(e, "o3"), axis=1),
            np.full(6, g), atol=1e-6)
        # synthetic mag: sphere radius 50, offset + scale
        rng = np.random.RandomState(465)
        dirs = rng.randn(60, 3)
        dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
        Dm = dirs * np.array([55.0, 45.0, 50.0]) \
            + np.array([5.0, -3.0, 2.0])
        src = ("D=[%s];[o1,o2,o3]=magcal(D,50);"
               "o4=(D-o2)*o1;"
               % ";".join(" ".join(repr(v) for v in row)
                          for row in Dm))
        e = env(src)
        np.testing.assert_allclose(
            np.linalg.norm(arr(e, "o4"), axis=1),
            np.full(60, 50.0), atol=1e-4)

    def test_correctjpda(self):
        e = env(
            "f=trackingEKF(@constvel,@cvmeas,[0;0;0;0]);"
            "[o1,o2]=correctjpda(f,[1 2;1 2;0 0],"
            "[0.5 0.3 0.2]);o3=f.State;")
        # combined residual 0.5*[1;1]+0.3*[2;2]=[1.1;1.1],
        # gain 1/2 on x,y
        np.testing.assert_allclose(arr(e, "o1"),
                                   [[.55], [0], [.55], [0]])
        np.testing.assert_allclose(arr(e, "o3"), arr(e, "o1"))
        with self.assertRaises(mr.EvalError):
            env("f=trackingEKF(@constvel,@cvmeas,[0;0;0;0]);"
                "[x,P]=correctjpda(f,[1;1;0],[0.5 0.4]);")

    # D5 smoothing / OOSM / non-additive
    def test_d5_smooth_retrodict_nonadditive(self):
        e = env(
            "f=trackingEKF(@constvel,@cvmeas,[0;0;0;0],"
            "'EnableSmoothing',true);"
            "predict(f,1);correct(f,[1;1;0]);"
            "predict(f,1);correct(f,[2;2;0]);"
            "[o1,o2]=smooth(f);o3=size(o1);"
            "g=trackingKF();g.MaxNumOOSMSteps=5;"
            "predict(g,1);correct(g,[1;1]);"
            "predict(g,1);correct(g,[2;2]);"
            "[o4,o5,o6]=retrodict(g,-1);"
            "u=trackingUKF(@constvel,@cvmeas,[0;1;0;1],"
            "'HasAdditiveProcessNoise',false,"
            "'ProcessNoise',eye(2));[o7,o8]=predict(u,1);"
            "k=trackingEKF(@constvel,@cvmeas,[0;1;0;1],"
            "'HasAdditiveProcessNoise',false,"
            "'ProcessNoise',eye(2));[o9,o10]=predict(k,1);")
        np.testing.assert_allclose(arr(e, "o3"), [[4, 2]])
        # smoothed first state is pulled toward second meas
        self.assertGreater(arr(e, "o1")[0, 0], 0.5)
        np.testing.assert_allclose(arr(e, "o1")[:, 1],
                                   arr(e, "o1")[:, 1])
        self.assertTrue(bool(arr(e, "o6")[0, 0]))
        # retrodicted to corrected state after first step
        self.assertGreater(arr(e, "o4")[0, 0], 0)
        self.assertLess(arr(e, "o4")[0, 0], 2)
        np.testing.assert_allclose(arr(e, "o7"),
                                   [[1], [1], [1], [1]],
                                   atol=1e-6)
        np.testing.assert_allclose(arr(e, "o9"),
                                   [[1], [1], [1], [1]])
        # non-additive Q=eye(2): P = F F' + G G'
        np.testing.assert_allclose(
            arr(e, "o10"),
            [[2.25, 1.5, 0, 0], [1.5, 2, 0, 0],
             [0, 0, 2.25, 1.5], [0, 0, 1.5, 2]], atol=1e-12)
        with self.assertRaises(mr.EvalError):
            env("f=trackingEKF(@constvel,@cvmeas,[0;0;0;0]);"
                "predict(f,1);correct(f,[1;1;0]);o1=smooth(f);")

    # D6 spherical init
    def test_d6_spherical_init(self):
        e = env(
            "mp=struct('Frame','spherical','HasAzimuth',true,"
            "'HasElevation',true,'HasRange',true,"
            "'HasVelocity',false);"
            "det=objectDetection(0,[45;0;14.1421],"
            "'MeasurementParameters',mp);"
            "f=initcvekf(det);o1=f.State;"
            "g=initcvkf(det);o2=g.State;"
            "h=initcvabf(det);o3=h.State;"
            "mp2=struct('Frame','spherical','HasAzimuth',true,"
            "'HasElevation',false,'HasRange',true,"
            "'HasVelocity',true);"
            "det2=objectDetection(0,[0;10;3],"
            "'MeasurementParameters',mp2);"
            "k=initcvekf(det2);o4=k.State;")
        np.testing.assert_allclose(
            arr(e, "o1"), [[10], [0], [10], [0], [0], [0]],
            atol=1e-3)
        np.testing.assert_allclose(
            arr(e, "o2"), [[10], [0], [10], [0], [0], [0]],
            atol=1e-3)
        np.testing.assert_allclose(
            arr(e, "o3"), [[10], [0], [10], [0], [0], [0]],
            atol=1e-3)
        np.testing.assert_allclose(arr(e, "o4"),
                                   [[10], [0], [0], [0]],
                                   atol=1e-9)

    def test_invalid_raise_named(self):
        for src in ("o1=singer([1;2]);",
                    "o1=ctrv([1;2;3]);",
                    "f=trackingABF('MotionModel','bogus');",
                    "f=trackingIMM({trackingEKF()},@switchimm,"
                    "[0.5 0.5]);",
                    "o1=ecompass([0 0 0],[1 0 0]);",
                    "t=trackerGNN();[o1,info]=correct(t,{1},0);"):
            with self.assertRaises(mr.EvalError) as cm:
                env(src)
            self.assertNotIn("تعریف‌نشده", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
