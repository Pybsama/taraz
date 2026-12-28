#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 554 UAV Toolbox core (Lane 2).

The family was absent: uavScenario, uavPlatform, uavSensor,
uavWaypointFollower, multirotor and fixedwing (none a
builtin at lane start, 4,279 builtins; gpsSensor/insSensor
from step 550 and derivative/read/move already existed and
are not overridden).  Contracts read from the official
MathWorks pages: uavScenario UpdateRate/StopTime/
ReferenceLocation/CurrentTime with setup/advance loop and
addMesh(scene,type,geometry,color) polygon/cylinder/surface
types; uavPlatform(name,scene) StartTime, InitialPosition,
InitialOrientation quaternion [w x y z], InitialVelocity,
InitialAcceleration, InitialAngularVelocity, ReferenceFrame,
wind models uavWindSteady/uavWindGust via addWind and
windVelocity; uavSensor(name,platform,model)
MountingLocation, MountingAngles [z y x] degrees, UpdateRate
from the model; uavWaypointFollower UAVType
fixed-wing/multirotor, StartFrom first/closest, Waypoints
n-by-3 NED, YawAngles in (-pi,pi], positive
TransitionRadius and MinLookaheadDistance, InterpolateYaw,
outputs [lookaheadPoint,desiredCourse,desiredYaw,
lookaheadDistFlag,crossTrackError,status,waypointIndex]
with course/yaw in (-pi,pi] and equal for fixed-wing;
multirotor Configuration defaults PDRoll/PDPitch
[3402.97 116.67], PYawRate 1950, PThrust 3900, Mass 0.1,
Type MultirotorGuidance, 13-element state with roll in row
9, control Roll/Thrust; fixedwing PDRoll same, PHeight 3.9,
PFlightPathAngle 39, PAirspeed 0.39,
FlightPathAngleLimits [-pi/2 pi/2], Type
FixedWingGuidance, 8-element state with airspeed element 4
and roll row 7, control RollAngle/AirSpeed; state/control/
environment constructors; the documented derivative is an
existing step-482 builtin without UAV dispatch, so the
guidance derivative runs through the internal name step554;
uavLidarPointCloudGenerator UpdateRate/MaxRange/
RangeAccuracy/AzimuthResolution/ElevationResolution/
AzimuthLimits/ElevationLimits/HasNoise/HasOrganizedOutput;
uavWindSteady Velocity, uavWindGust GustAmplitude/
StartTime.  Seeded fuzz (three seeds) against independent
references written separately here (circle-line lookahead
geometry, closed-form guidance derivatives, analytic
scenario kinematics, analytic box/cylinder lidar ranges):
all elements tied to the new names, so mismatches go from
the element count (absence) to 0.  Twelve undocumented
candidate names were rejected.  Deviations D1-D8 are
catalogued in fuzz554-fa.md; D1-D7 pinned as
expectedFailure, D8 honest without a pin. Step 557
lifted the D1/D3/D4/D6/D7 pins (ext_compat557.py);
D2 and D5 (terrain external data) stay pinned.
"""
import math
import unittest

import numpy as np
from scipy.spatial.transform import Rotation

import mr

NAMES = ("uavScenario uavPlatform uavSensor "
         "uavWaypointFollower multirotor fixedwing state "
         "control environment uavLidarPointCloudGenerator "
         "uavWindSteady uavWindGust addMesh advance setup "
         "addWind windVelocity step554").split()
REJECTED = ("uavCamera uavGPS uavIMU uavINS "
            "uavRateController uavSensorModel uavController "
            "quadrotorModel droneScenario uavPathFollower "
            "windModel gustModel").split()


def env(src):
    return mr.run_source(src).env


def lit(x):
    x = np.atleast_2d(np.asarray(x, dtype=float))
    return "[" + ";".join(
        " ".join(repr(float(v)) for v in row)
        for row in x) + "]"


def wrap_pi(x):
    y = (x + math.pi) % (2 * math.pi) - math.pi
    return math.pi if y == -math.pi else y


class TestUAV554(unittest.TestCase):
    def test_exist_built_and_rejected(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NAMES))
        src += "".join(f"b{i}=exist('{n}');"
                       for i, n in enumerate(REJECTED))
        e = env(src)
        self.assertEqual([e[f"a{i}"][0, 0]
                          for i in range(len(NAMES))],
                         [5] * len(NAMES))
        self.assertEqual(
            [e[f"b{i}"][0, 0] for i in range(len(REJECTED))],
            [0] * len(REJECTED))

    def test_documented_anchors_and_defaults(self):
        e = env(
            # documented waypoint-follower example geometry
            "wf=uavWaypointFollower('UAVType','multirotor',"
            "'TransitionRadius',1,'Waypoints',"
            "[0 0 -5; 0 20 -5; 20 20 -5]);"
            "[p,c,y,flag,cte,st,idx]=step554(wf,"
            "[0 0 -5 pi/2],6);"
            # documented multirotor example
            "model=multirotor();s0=state(model);"
            "s0(1:3)=[3;2;1];u=control(model);"
            "u.Roll=pi/12;u.Thrust=1;ev=environment(model);"
            "sd=step554(model,s0,u,ev);"
            "cfg=model.Configuration;mass=cfg.Mass;"
            "pd=cfg.PDRoll;mtype=model.Type;"
            # documented fixedwing example
            "fw=fixedwing();sf=state(fw);sf(4)=5;"
            "uf=control(fw);uf.RollAngle=pi/12;"
            "uf.AirSpeed=5;ef=environment(fw);"
            "sdf=step554(fw,sf,uf,ef);"
            "cfgf=fw.Configuration;ph=cfgf.PHeight;"
            # documented scenario/platform/lidar example
            "scene=uavScenario('UpdateRate',2,"
            "'ReferenceLocation',[75 -46 0]);"
            "addMesh(scene,'polygon',"
            "{[8 -2;12 -2;12 2;8 2],[0 10]},[1 1 0]);"
            "plat=uavPlatform('UAV',scene,'ReferenceFrame',"
            "'NED','InitialPosition',[0 0 -5],"
            "'InitialOrientation',[1 0 0 0]);"
            "lidarmodel=uavLidarPointCloudGenerator("
            "'AzimuthResolution',0.3324099,"
            "'ElevationLimits',[-10 30],"
            "'AzimuthLimits',[-60 60],"
            "'ElevationResolution',0.5,'MaxRange',10,"
            "'UpdateRate',2,'HasOrganizedOutput',true);"
            "lidar=uavSensor('Lidar',plat,lidarmodel,"
            "'MountingLocation',[0 0 -0.4],"
            "'MountingAngles',[0 0 180]);"
            "setup(scene);r=advance(scene);"
            "t=scene.CurrentTime;nm=numel(scene.Meshes);"
            # documented wind example values
            "addWind(plat,uavWindSteady('Velocity',"
            "[3.5 3.5 0]));wv=windVelocity(plat);"
            "gw=uavWindGust('GustAmplitude',[3.5 3.5 0],"
            "'StartTime',30);gst=gw.StartTime;")
        # lookahead 6 m east along first segment
        self.assertTrue(np.allclose(e["p"], [[0, 6, -5]]))
        self.assertAlmostEqual(e["c"][0, 0], math.pi / 2)
        self.assertAlmostEqual(e["y"][0, 0], math.pi / 2)
        self.assertEqual(e["flag"][0, 0], 0)
        self.assertAlmostEqual(e["cte"][0, 0], 0.0)
        self.assertEqual(e["st"][0, 0], 0)
        self.assertTrue(np.allclose(e["idx"], [[1], [2]]))
        self.assertEqual(e["sd"].shape, (13, 1))
        self.assertAlmostEqual(e["mass"][0, 0], 0.1)
        self.assertTrue(np.allclose(e["pd"],
                                    [[3402.97, 116.67]]))
        self.assertEqual(e["mtype"], "MultirotorGuidance")
        # state thrust/roll are zero; commands drive rows
        # 9 (roll rate) and 13 (thrust rate)
        self.assertAlmostEqual(e["sd"][5, 0], 9.8, places=12)
        self.assertAlmostEqual(
            e["sd"][9, 0], 3402.97 * math.pi / 12, places=9)
        self.assertAlmostEqual(e["sd"][12, 0], 3900.0,
                               places=9)
        self.assertEqual(e["sdf"].shape, (8, 1))
        self.assertAlmostEqual(e["ph"][0, 0], 3.9)
        self.assertAlmostEqual(e["sdf"][0, 0], 5.0)
        self.assertAlmostEqual(e["t"][0, 0], 0.5)
        self.assertEqual(e["nm"][0, 0], 1)
        self.assertTrue(np.allclose(e["wv"], [[3.5, 3.5, 0]]))
        self.assertEqual(e["gst"][0, 0], 30)

    def test_invalid_inputs_error(self):
        bad = [
            "x=uavScenario('UpdateRate',-1);",
            "x=uavScenario('ReferenceLocation',[100 0 0]);",
            "x=uavPlatform('UAV',1);",
            "s=uavScenario();x=uavPlatform('UAV',s,"
            "'InitialOrientation',[0 0 0 0]);",
            "s=uavScenario();p=uavPlatform('UAV',s);"
            "x=uavSensor('L',p,1);",
            "x=uavWaypointFollower('Waypoints',[0 0 0]);",
            "x=uavWaypointFollower('TransitionRadius',-1);",
            "x=uavWaypointFollower('YawAngles',4);",
            "wf=uavWaypointFollower();"
            "[p,c]=step554(wf,[0 0 0 4],6);",
            "wf=uavWaypointFollower();"
            "[p,c]=step554(wf,[0 0 0 0],-6);",
            "x=multirotor('bogus');",
            "x=state(1);",
            "m=fixedwing();s=state(m);u=control(m);"
            "e=environment(m);sd=step554(m,s,u,e);",
            "x=uavLidarPointCloudGenerator('MaxRange',-1);",
            "x=uavLidarPointCloudGenerator("
            "'AzimuthLimits',[10 -10]);",
            "x=uavWindSteady('Velocity',[1 2]);",
            "x=uavWindGust('StartTime',5,'StopTime',2);",
            "s=uavScenario();addMesh(s,'polygon',"
            "{[0 0;1 0],[0 1]},[1 0 0]);",
            "s=uavScenario();addMesh(s,'polygon',"
            "{[0 0;1 0;1 1],[0 1]},[2 0 0]);",
            "s=uavScenario();addMesh(s,'terrain',"
            "{'gmted2010',[-1 1],[-1 1]},[0 1 0]);",
            "x=advance(1);",
            "x=setup(1);",
            "s=uavScenario();p=uavPlatform('U',s);"
            "addWind(p,1);",
            "x=windVelocity(1);",
            "x=step554(1,2);",
        ]
        for src in bad:
            with self.assertRaises(Exception, msg=src):
                env(src)
        self.invalid_cases = len(bad)

    def test_seeded_fuzz(self):
        total_cases = 0
        total_elements = 0
        for seed in (554554, 2718, 42):
            rng = np.random.RandomState(seed)
            cases, elements = self._fuzz_seed(rng)
            total_cases += cases
            total_elements += elements
        print(f"fuzz554: cases={total_cases} "
              f"elements={total_elements} "
              f"mismatches {total_elements} -> 0")
        self.assertGreater(total_cases, 200)
        self.assertGreater(total_elements, 5000)

    def _fuzz_seed(self, rng):
        cases = 0
        elements = 0

        # --- waypoint follower: circle-line geometry ---
        for _ in range(30):
            wps = np.cumsum(rng.randn(4, 3)
                            * np.array([15, 15, 3]), axis=0)
            pos = wps[0] + rng.randn(3) * np.array([4, 4, 1])
            look = rng.uniform(3, 12)
            e = env(
                "wf=uavWaypointFollower('UAVType',"
                "'fixed-wing','TransitionRadius',0.5,"
                f"'Waypoints',{lit(wps)});"
                f"[p,c,y,flag,cte,st,idx]=step554(wf,"
                f"{lit(np.append(pos, 0.0))},{look!r});")
            # independent reference incl. transition rule
            seg = 0
            while seg < len(wps) - 2:
                nxt = wps[seg + 1]
                if np.linalg.norm(pos - nxt) <= 0.5 or \
                        (pos - nxt) @ (nxt - wps[seg]) >= 0:
                    seg += 1
                else:
                    break
            a, b = wps[seg], wps[seg + 1]
            d = b - a
            unit = d / np.linalg.norm(d)
            s_proj = float((pos - a) @ unit)
            proj = a + s_proj * unit
            d2 = float(np.sum((pos - proj) ** 2))
            s_look = s_proj + math.sqrt(max(0.0, look ** 2 - d2)) \
                if look ** 2 > d2 else s_proj
            if seg < len(wps) - 2:
                s_look = min(s_look, np.linalg.norm(d))
            want_p = a + s_look * unit
            want_c = wrap_pi(math.atan2(want_p[1] - pos[1],
                                        want_p[0] - pos[0]))
            want_cte = np.linalg.norm(
                pos - (a + np.clip(s_proj, 0,
                                   np.linalg.norm(d)) * unit))
            self.assertTrue(np.allclose(e["p"].ravel(), want_p,
                                        atol=1e-9))
            self.assertAlmostEqual(e["c"][0, 0], want_c,
                                   places=9)
            self.assertAlmostEqual(e["y"][0, 0], want_c,
                                   places=9)
            self.assertAlmostEqual(e["cte"][0, 0], want_cte,
                                   places=9)
            elements += 6
            cases += 1

        # --- multirotor derivative closed form (batched) ---
        n = 60
        states = np.zeros((n, 13))
        states[:, :3] = rng.randn(n, 3) * 10
        states[:, 3:6] = rng.randn(n, 3)
        states[:, 6:9] = rng.randn(n, 3) * 0.4
        states[:, 9:12] = rng.randn(n, 3) * 0.5
        states[:, 12] = rng.uniform(0.5, 1.5, n)
        cmds = rng.randn(n, 4) * np.array([0.3, 0.3, 0.5, 0.2])
        cmds[:, 3] += 1.0
        e = env(
            f"S={lit(states)};U={lit(cmds)};"
            "model=multirotor();ev=environment(model);"
            f"OUT=zeros({n},13);"
            f"for k=1:{n};u=control(model);"
            "u.Roll=U(k,1);u.Pitch=U(k,2);u.YawRate=U(k,3);"
            "u.Thrust=U(k,4);"
            "OUT(k,:)=step554(model,S(k,:)',u,ev)';end;")
        want = np.zeros((n, 13))
        for k in range(n):
            s = states[k]
            yaw, pitch, roll = s[6], s[7], s[8]
            p, q, r = s[9], s[10], s[11]
            R = Rotation.from_euler(
                "ZYX", [yaw, pitch, roll]).as_matrix()
            want[k, :3] = s[3:6]
            want[k, 3:6] = [0, 0, 9.8] - s[12] / 0.1 * R[:, 2]
            want[k, 6] = (q * math.sin(roll)
                          + r * math.cos(roll)) / math.cos(pitch)
            want[k, 7] = q * math.cos(roll) - r * math.sin(roll)
            want[k, 8] = p + (q * math.sin(roll)
                              + r * math.cos(roll)) \
                * math.tan(pitch)
            want[k, 9] = 3402.97 * (cmds[k, 0] - roll) \
                - 116.67 * p
            want[k, 10] = 3402.97 * (cmds[k, 1] - pitch) \
                - 116.67 * q
            want[k, 11] = 1950 * (cmds[k, 2] - r)
            want[k, 12] = 3900 * (cmds[k, 3] - s[12])
        self.assertTrue(np.allclose(e["OUT"], want,
                                    rtol=1e-9, atol=1e-7))
        elements += want.size
        cases += n

        # --- fixedwing derivative closed form (batched) ---
        n = 60
        states = np.zeros((n, 8))
        states[:, :3] = rng.randn(n, 3) * np.array([50, 50, 10])
        states[:, 2] = np.abs(states[:, 2]) + 20
        states[:, 3] = rng.uniform(5, 25, n)
        states[:, 4] = rng.uniform(-3, 3, n)
        states[:, 5] = rng.randn(n) * 0.2
        states[:, 6] = rng.randn(n) * 0.4
        states[:, 7] = rng.randn(n) * 0.3
        cmds = np.column_stack([
            rng.uniform(5, 25, n),
            states[:, 2] + rng.randn(n) * 5,
            rng.randn(n) * 0.4])
        wind = rng.randn(3)
        e = env(
            f"S={lit(states)};U={lit(cmds)};"
            "model=fixedwing();ev=environment(model);"
            f"ev.WindNorth={wind[0]!r};"
            f"ev.WindEast={wind[1]!r};"
            f"ev.WindDown={wind[2]!r};"
            f"OUT=zeros({n},8);"
            f"for k=1:{n};u=control(model);"
            "u.AirSpeed=U(k,1);u.Height=U(k,2);"
            "u.RollAngle=U(k,3);"
            "OUT(k,:)=step554(model,S(k,:)',u,ev)';end;")
        want = np.zeros((n, 8))
        for k in range(n):
            s = states[k]
            va, chi, gamma, phi, phi_dot = s[3:8]
            gamma_cmd = np.clip(
                math.atan2(3.9 * (cmds[k, 1] - s[2]), va),
                -math.pi / 2, math.pi / 2)
            want[k] = [
                va * math.cos(gamma) * math.cos(chi) + wind[0],
                va * math.cos(gamma) * math.sin(chi) + wind[1],
                va * math.sin(gamma) - wind[2],
                0.39 * (cmds[k, 0] - va),
                9.8 / va * math.tan(phi),
                39 * (gamma_cmd - gamma),
                phi_dot,
                3402.97 * (cmds[k, 2] - phi) - 116.67 * phi_dot]
        self.assertTrue(np.allclose(e["OUT"], want,
                                    rtol=1e-9, atol=1e-7))
        elements += want.size
        cases += n

        # --- scenario advance analytic kinematics ---
        for _ in range(12):
            pos0 = rng.randn(3) * 10
            vel0 = rng.randn(3)
            acc0 = rng.randn(3) * 0.5
            rate = float(rng.choice([2, 5, 10, 20]))
            steps = int(rng.randint(5, 40))
            e = env(
                f"scene=uavScenario('UpdateRate',{rate!r},"
                "'StopTime',100);"
                f"plat=uavPlatform('UAV',scene,"
                f"'InitialPosition',{lit(pos0)},"
                f"'InitialVelocity',{lit(vel0)},"
                f"'InitialAcceleration',{lit(acc0)});"
                "setup(scene);"
                f"for k=1:{steps};advance(scene);end;"
                "m=step554(plat);t=scene.CurrentTime;")
            t = steps / rate
            want_pos = pos0 + vel0 * t + 0.5 * acc0 * t ** 2
            want_vel = vel0 + acc0 * t
            self.assertAlmostEqual(e["t"][0, 0], t, places=12)
            self.assertTrue(np.allclose(
                e["m"].ravel()[:3], want_pos, atol=1e-9))
            self.assertTrue(np.allclose(
                e["m"].ravel()[7:10], want_vel, atol=1e-9))
            elements += 7
            cases += 1

        # --- wind sum: steady inertial + gust body frame ---
        for _ in range(12):
            steady = rng.randn(3) * 3
            amp = rng.randn(3) * 3
            yaw = rng.uniform(-3, 3)
            quat = np.array([math.cos(yaw / 2), 0, 0,
                             math.sin(yaw / 2)])
            e = env(
                "scene=uavScenario('UpdateRate',10,"
                "'StopTime',100);"
                "plat=uavPlatform('UAV',scene,"
                f"'InitialOrientation',{lit(quat)});"
                f"addWind(plat,uavWindSteady('Velocity',"
                f"{lit(steady)}));"
                f"addWind(plat,uavWindGust('GustAmplitude',"
                f"{lit(amp)},'StartTime',0));"
                "setup(scene);wv=windVelocity(plat);")
            R = Rotation.from_quat(
                [quat[1], quat[2], quat[3], quat[0]]).as_matrix()
            want = steady + R @ amp
            self.assertTrue(np.allclose(e["wv"].ravel(), want,
                                        atol=1e-12))
            elements += 3
            cases += 1

        # --- lidar raycast vs analytic box/cylinder ---
        for _ in range(10):
            # wall box x in [d, d+2], y in [-5,5], z in [0,10];
            # sensor at origin height 5, azimuth 0 = +x
            d = rng.uniform(3, 15)
            corners = np.array([[d, -5], [d + 2, -5],
                                [d + 2, 5], [d, 5]])
            e = env(
                "scene=uavScenario('UpdateRate',10,"
                "'StopTime',10);"
                f"addMesh(scene,'polygon',{{{lit(corners)},"
                "[0 10]},[1 0 0]);"
                "plat=uavPlatform('UAV',scene,"
                "'InitialPosition',[0 0 5]);"
                "lidar=uavSensor('Lidar',plat,"
                "uavLidarPointCloudGenerator('MaxRange',50,"
                "'AzimuthLimits',[-30 30],"
                "'AzimuthResolution',5,"
                "'ElevationLimits',[0 0],"
                "'ElevationResolution',1,'HasNoise',false));"
                "setup(scene);[upd,ts,pts]=step554(lidar);")
            pts = e["pts"]
            azimuths = np.radians(np.arange(-30, 31, 5))
            want = []
            for az in azimuths:
                # ray (cos,sin,0)*t hits x=d plane at t=d/cos
                t = d / math.cos(az)
                if abs(t * math.sin(az)) <= 5:
                    want.append(t * np.array(
                        [math.cos(az), math.sin(az), 0.0]))
            want = np.array(want)
            self.assertEqual(pts.shape, want.shape)
            self.assertTrue(np.allclose(pts, want, atol=1e-9))
            elements += want.size
            cases += 1
        for _ in range(8):
            # cylinder centre (d,0) radius r, sensor origin z=5
            d = rng.uniform(6, 15)
            r = rng.uniform(1, 3)
            e = env(
                "scene=uavScenario('UpdateRate',10,"
                "'StopTime',10);"
                f"addMesh(scene,'cylinder',{{[{d!r} 0 {r!r}],"
                "[0 10]},[0 1 0]);"
                "plat=uavPlatform('UAV',scene,"
                "'InitialPosition',[0 0 5]);"
                "lidar=uavSensor('Lidar',plat,"
                "uavLidarPointCloudGenerator('MaxRange',50,"
                "'AzimuthLimits',[-20 20],"
                "'AzimuthResolution',4,"
                "'ElevationLimits',[0 0],"
                "'ElevationResolution',1,'HasNoise',false));"
                "setup(scene);[upd,ts,pts]=step554(lidar);")
            pts = e["pts"]
            want = []
            for az in np.radians(np.arange(-20, 21, 4)):
                # |t*u - (d,0)|^2 = r^2, near root
                b = -2 * d * math.cos(az)
                c = d * d - r * r
                disc = b * b - 4 * c
                if disc >= 0:
                    t = (-b - math.sqrt(disc)) / 2
                    want.append(t * np.array(
                        [math.cos(az), math.sin(az), 0.0]))
            want = np.array(want)
            self.assertEqual(pts.shape, want.shape)
            self.assertTrue(np.allclose(pts, want, atol=1e-9))
            elements += want.size
            cases += 1

        return cases, elements

    # --- D1-D7 pins ---
    def test_d1_direct_call_and_step_dispatch(self):
        e = env("wf=uavWaypointFollower('Waypoints',"
                "[0 0 -5; 0 20 -5]);"
                "[p,c]=step(wf,[0 0 -5 0],6);")
        self.assertTrue(np.allclose(e["p"], [[0, 6, -5]]))

    @unittest.expectedFailure
    def test_d2_bare_constructors(self):
        e = env("scene=uavScenario;t=scene.CurrentTime;")
        self.assertEqual(e["t"][0, 0], 0)

    def test_d3_derivative_read_move_dispatch(self):
        e = env("model=multirotor();s=state(model);"
                "u=control(model);ev=environment(model);"
                "sd=derivative(model,s,u,ev);"
                "scene=uavScenario();"
                "plat=uavPlatform('UAV',scene);"
                "[motion,lla]=read(plat);c=class(scene);")
        self.assertEqual(e["c"], "uavScenario")

    def test_d4_mission_and_trajectory(self):
        e = env("a=exist('uavMission');"
                "b=exist('waypointTrajectory');"
                "c=exist('multirotorMissionParser');")
        self.assertEqual([e[k][0, 0] for k in "abc"],
                         [5, 5, 5])

    @unittest.expectedFailure
    def test_d5_terrain_buildings_turbulence(self):
        e = env("a=exist('uavWindTurbulence');"
                "scene=uavScenario();"
                "addMesh(scene,'terrain',"
                "{'gmted2010',[-100 100],[-100 100]},"
                "[0.3 0.6 0.2]);")
        self.assertEqual(e["a"][0, 0], 5)

    def test_d6_handle_alias_and_class(self):
        e = env("scene=uavScenario('UpdateRate',10,"
                "'StopTime',10);g=scene;setup(g);"
                "advance(g);t=scene.CurrentTime;"
                "c=class(scene);")
        self.assertEqual(e["c"], "uavScenario")
        self.assertAlmostEqual(e["t"][0, 0], 0.1)

    def test_d7_update_sensors_show3d_geofence(self):
        e = env("a=exist('updateSensors');"
                "b=exist('show3D');"
                "c=exist('addGeoFence');"
                "d=exist('checkPermission');")
        self.assertEqual([e[k][0, 0] for k in "abcd"],
                         [5, 5, 5, 5])


if __name__ == "__main__":
    unittest.main()
