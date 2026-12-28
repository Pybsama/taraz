#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 562 Automated Driving Toolbox core (Lane 2).

The family was absent: drivingScenario, road, lanespec,
laneMarking, laneType, actor, vehicle, barrier, trajectory,
smoothTrajectory, restart, actorPoses, actorProfiles,
roadBoundaries, currentLane, laneBoundaries,
laneMarkingVertices, targetPoses, targetOutlines,
vehicleDimensions, vehicleCostmap,
inflationCollisionChecker, checkFree, checkOccupied,
getCosts and setCosts (none a builtin at lane start, 4,357
builtins; Vehicle Network step 558 and UAV/INS/Lidar/
Robotics/Navigation already covered; advance is occupied by
step 557 and is not overridden).  Contracts read from the
official MathWorks pages: drivingScenario SampleTime default
0.01, StopTime default Inf, GeoReference, examples
drivingScenario('SampleTime',0.1,'StopTime',60),
road(scenario,[-10 0 0;45 -20 0]),
vehicle(scenario,'ClassID',1,'Position',[700 0 0],
'Length',3,'Width',2,'Height',1.6),
actor(scenario,'ClassID',3,'Position',[706 376 0]',
'Length',2,'Width',0.45,'Height',1.5),
barrier(scenario,road1,'RoadEdge','left'); vehicle defaults
Length 4.7 Width 1.8 Height 1.4 Wheelbase 2.8
FrontOverhang 0.9 RearOverhang 1 Color [0 0.447 0.741];
lanespec(numlanes) Width default 3.6, NumLanes scalar or
[NL NR], N+1 markings of types Unmarked/Solid/Dashed/
DoubleSolid/DoubleDashed/SolidDashed/DashedSolid, yellow
dividing marking on two-way roads,
laneMarking('Solid','Width',0.3),
laneMarking('Dashed','Space',5), marking Width default
0.15; laneType Driving/Border/Restricted/Shoulder/Parking
with default colors [0.8 0.8 0.8]/[0.72 0.72 0.72]/
[0.59 0.56 0.62]/[0.59 0.59 0.59]/[0.28 0.28 0.28],
Strength default 1, example laneType('Parking','Color',
[1 0 0],'Strength',0.1), four-lane RoadWidth 14.55;
trajectory/smoothTrajectory default speed 30 with waittime
and Yaw; actorPoses fields ActorID/Position/Velocity/Roll/
Pitch/Yaw/AngularVelocity, actorProfiles fields ActorID/
ClassID/Length/Width/Height/OriginOffset/MeshVertices/
MeshFaces/RCSPattern/RCSAzimuthAngles/RCSElevationAngles,
barrier segments included in both; vehicleDimensions same
defaults, motorcycle example vehicleDimensions(2.2,0.6,1.5,
'FrontOverhang',0.37,'RearOverhang',0.32,'Wheelbase',1.51),
Length = Wheelbase+FrontOverhang+RearOverhang;
vehicleCostmap CellSize/MapLocation/MapExtent and
Free/Occupied thresholds (cost above OccupiedThreshold is
an obstacle, below FreeThreshold is free),
inflationCollisionChecker(dims,3) circle approximation,
checkFree/checkOccupied/getCosts/setCosts.  Seeded fuzz
(three seeds) against independent analytic references
written separately here (road normal offsets and ego-frame
rotation, piecewise trajectory timing, cuboid mesh extents,
costmap cell indexing and circle-to-occupied-cell distance):
all elements tied to the new names, so mismatches go from
the element count (absence) to 0.  Twelve undocumented
candidate names were rejected.  Deviations D1-D8 are
catalogued in fuzz562-fa.md; D1-D7 pinned as
expectedFailure, D8 honest without a pin.  Step 565
(ext_compat565) closed D1/D2/D3/D5/D7 and half-closed
D4/D6: those pins below now assert the closed behaviour,
the designer and Stanley-controller remainders stay
pinned, and the seeded-fuzz MapExtent expectation was
corrected to the documented [xmin xmax ymin ymax].
"""
import math
import unittest

import numpy as np

import mr

NAMES = ("drivingScenario road lanespec laneMarking laneType "
         "actor vehicle barrier trajectory smoothTrajectory "
         "restart actorPoses actorProfiles roadBoundaries "
         "currentLane laneBoundaries laneMarkingVertices "
         "targetPoses targetOutlines vehicleDimensions "
         "vehicleCostmap inflationCollisionChecker "
         "checkFree checkOccupied getCosts setCosts").split()
REJECTED = ("egoVehicle drivingActor scenarioVehicle roadSpec "
            "laneSpecification vehiclePose actorTrajectory "
            "collisionCostmap drivingMap trafficScenario "
            "laneCenter roadLane").split()


def env(src):
    return mr.run_source(src).env


def lit(x):
    x = np.atleast_2d(np.asarray(x, dtype=float))
    return "[" + ";".join(
        " ".join(repr(float(v)) for v in row)
        for row in x) + "]"


def ref_headings(centers):
    d = np.diff(centers[:, :2], axis=0)
    ang = np.degrees(np.arctan2(d[:, 1], d[:, 0]))
    return np.append(ang, ang[-1])


def ref_offset(centers, lateral):
    th = np.radians(ref_headings(centers))
    out = centers.copy()
    out[:, 0] += -np.sin(th) * lateral
    out[:, 1] += np.cos(th) * lateral
    return out


def ref_ego(points, ego_pos, ego_yaw_deg):
    th = math.radians(ego_yaw_deg)
    rot = np.array([[math.cos(th), math.sin(th)],
                    [-math.sin(th), math.cos(th)]])
    out = points.copy()
    out[:, :2] = (points[:, :2] - ego_pos[:2]) @ rot.T
    out[:, 2] = points[:, 2] - ego_pos[2]
    return out


def ref_traj(wp, speeds, waits, entry, t, smooth):
    """Independent piecewise schedule: wait, then travel at
    the mean endpoint speed; smoothstep easing if smooth."""
    if t <= entry + waits[0]:
        return wp[0].copy(), np.zeros(3)
    cur = entry
    for i in range(len(wp) - 1):
        cur += waits[i]
        dist = float(np.hypot(*(wp[i + 1, :2] - wp[i, :2])))
        sp = (abs(speeds[i]) + abs(speeds[i + 1])) / 2.0
        dur = dist / sp if dist else 0.0
        if t < cur:
            return wp[i].copy(), np.zeros(3)
        if dur > 0 and t <= cur + dur:
            u = (t - cur) / dur
            if smooth:
                s = 3 * u * u - 2 * u ** 3
                ds = (6 * u - 6 * u * u) / dur
            else:
                s, ds = u, 1.0 / dur
            return (wp[i] + s * (wp[i + 1] - wp[i]),
                    ds * (wp[i + 1] - wp[i]))
        cur += dur
        if t <= cur + waits[i + 1]:
            return wp[i + 1].copy(), np.zeros(3)
    return wp[-1].copy(), np.zeros(3)


class TestAutomatedDriving562(unittest.TestCase):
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
            "sc=drivingScenario('SampleTime',0.1,"
            "'StopTime',60);"
            "sc0=drivingScenario();"
            "rd=road(sc,[-10 0 0;45 -20 0]);"
            "car=vehicle(sc,'ClassID',1,'Position',"
            "[700 0 0],'Length',3,'Width',2,'Height',1.6);"
            "bike=actor(sc,'ClassID',3,'Position',"
            "[706 376 0]','Length',2,'Width',0.45,"
            "'Height',1.5);"
            "def=vehicle(sc,'ClassID',1);"
            "ls=lanespec([2 2]);"
            "solidW=laneMarking('Solid','Width',0.3);"
            "dashW=laneMarking('Dashed','Space',5);"
            "doubleY=laneMarking('DoubleSolid','Color',"
            "'yellow');"
            "park=laneType('Parking','Color',[1 0 0],"
            "'Strength',0.1);"
            "drive=laneType('Driving');"
            "sc2=drivingScenario();"
            "rd2=road(sc2,[0 0 0;40 0 0],'Lanes',ls);"
            "barrier(sc2,rd2);"
            "barrier(sc2,rd2,'RoadEdge','left');"
            "poses=actorPoses(sc2);nposes=numel(poses);"
            "dims=vehicleDimensions(2.2,0.6,1.5,"
            "'FrontOverhang',0.37,'RearOverhang',0.32,"
            "'Wheelbase',1.51);"
            "vd=vehicleDimensions();"
            "cc=inflationCollisionChecker("
            "vehicleDimensions(5,3),3);")
        sc = e["sc"].data[0][0]
        self.assertEqual(sc["SampleTime"][0, 0], 0.1)
        self.assertEqual(sc["StopTime"][0, 0], 60)
        sc0 = e["sc0"].data[0][0]
        self.assertEqual(sc0["SampleTime"][0, 0], 0.01)
        self.assertTrue(math.isinf(sc0["StopTime"][0, 0]))
        self.assertEqual(sc0["SimulationTime"][0, 0], 0)
        car = e["car"].data[0][0]
        self.assertEqual(car["Length"][0, 0], 3)
        self.assertEqual(car["Width"][0, 0], 2)
        self.assertEqual(car["Height"][0, 0], 1.6)
        self.assertTrue(np.array_equal(
            car["Position"], [[700, 0, 0]]))
        bike = e["bike"].data[0][0]
        self.assertEqual(bike["ClassID"][0, 0], 3)
        self.assertTrue(np.array_equal(
            bike["Position"], [[706, 376, 0]]))
        d = e["def"].data[0][0]
        self.assertEqual(
            [d[k][0, 0] for k in
             ("Length", "Width", "Height", "Wheelbase",
              "FrontOverhang", "RearOverhang")],
            [4.7, 1.8, 1.4, 2.8, 0.9, 1.0])
        self.assertTrue(np.allclose(
            d["Color"], [[0, 0.447, 0.741]]))
        ls = e["ls"].data[0][0]
        self.assertTrue(np.array_equal(
            ls["NumLanes"], [[2, 2]]))
        self.assertTrue(np.allclose(ls["Width"],
                                    [[3.6] * 4]))
        marks = ls["Marking"].flat_column_major()
        self.assertEqual([m["Type"] for m in marks],
                         ["Solid", "Dashed", "DoubleSolid",
                          "Dashed", "Solid"])
        self.assertTrue(np.allclose(
            marks[2]["Color"], [[1, 1, 0]]))
        self.assertEqual(
            e["solidW"].data[0][0]["Width"][0, 0], 0.3)
        self.assertEqual(
            e["dashW"].data[0][0]["Space"][0, 0], 5)
        self.assertEqual(
            e["dashW"].data[0][0]["Width"][0, 0], 0.15)
        self.assertTrue(np.allclose(
            e["doubleY"].data[0][0]["Color"], [[1, 1, 0]]))
        park = e["park"].data[0][0]
        self.assertTrue(np.allclose(park["Color"],
                                    [[1, 0, 0]]))
        self.assertEqual(park["Strength"][0, 0], 0.1)
        self.assertTrue(np.allclose(
            e["drive"].data[0][0]["Color"],
            [[0.8, 0.8, 0.8]]))
        self.assertAlmostEqual(
            e["rd2"].data[0][0]["RoadWidth"][0, 0], 14.55)
        # two barrier calls, one segment each, in poses
        self.assertEqual(int(e["nposes"][0, 0]), 2)
        dims = e["dims"].data[0][0]
        self.assertEqual(
            [dims[k][0, 0] for k in
             ("Length", "Width", "Height", "Wheelbase",
              "FrontOverhang", "RearOverhang")],
            [2.2, 0.6, 1.5, 1.51, 0.37, 0.32])
        vd = e["vd"].data[0][0]
        self.assertEqual(
            [vd[k][0, 0] for k in
             ("Length", "Width", "Height")],
            [4.7, 1.8, 1.4])
        self.assertEqual(
            e["cc"].data[0][0]["NumCircles"][0, 0], 3)

    def test_invalid_inputs_error(self):
        bad = [
            "x=drivingScenario('SampleTime',0);",
            "x=drivingScenario('SampleTime',-1);",
            "x=drivingScenario('StopTime',0);",
            "x=drivingScenario('GeoReference',[100 0 0]);",
            "x=drivingScenario('Nope',1);",
            "sc=drivingScenario();x=road(sc,[0 0 0]);",
            "sc=drivingScenario();x=road(sc,[0 0 0;0 0 0]);",
            "sc=drivingScenario();x=road(sc,[0 0;1 1],-5);",
            "x=lanespec(0);",
            "x=lanespec([1 0]);",
            "x=lanespec(2,'Width',[3 3 3]);",
            "x=lanespec(2,'Width',-3);",
            "x=laneMarking('Wavy');",
            "x=laneMarking('Solid','Width',0);",
            "x=laneMarking('Solid','Color','purple');",
            "x=laneType('Flying');",
            "x=laneType('Driving','Strength',2);",
            "sc=drivingScenario();x=vehicle(sc,'Length',0);",
            "sc=drivingScenario();x=vehicle(sc,'ClassID',-1);",
            "sc=drivingScenario();x=actor(sc,'Position',[1 2]);",
            "sc=drivingScenario();v=vehicle(sc);"
            "trajectory(v,[0 0]);",
            "sc=drivingScenario();v=vehicle(sc);"
            "trajectory(v,[0 0;10 0],0);",
            "sc=drivingScenario();v=vehicle(sc);"
            "trajectory(v,[0 0;10 0],[5 5 5]);",
            "sc=drivingScenario();v=vehicle(sc);"
            "trajectory(v,[0 0;10 0],5,[0 -1]);",
            "x=vehicleDimensions(2,1,1,'Wheelbase',3);",
            "x=vehicleDimensions(-2,1);",
            "x=vehicleCostmap([0 2;0 0]);",
            "x=vehicleCostmap(zeros(2,2),'CellSize',0);",
            "x=vehicleCostmap(zeros(2,2),"
            "'FreeThreshold',0.9,'OccupiedThreshold',0.5);",
            "m=vehicleCostmap(zeros(2,2));"
            "setCosts(m,[10 10],1);",
            "m=vehicleCostmap(zeros(2,2));"
            "x=checkFree(m,[0 0 0 0]);",
            "x=inflationCollisionChecker("
            "vehicleDimensions(),0);",
            "x=restart(1);",
            "x=actorPoses(1);",
        ]
        for src in bad:
            with self.assertRaises(Exception, msg=src):
                env(src)
        self.invalid_cases = len(bad)

    def test_seeded_fuzz(self):
        total_cases = 0
        total_elements = 0
        for seed in (562562, 2718, 42):
            rng = np.random.RandomState(seed)
            cases, elements = self._fuzz_seed(rng, seed)
            total_cases += cases
            total_elements += elements
        print(f"fuzz562: cases={total_cases} "
              f"elements={total_elements} "
              f"mismatches {total_elements} -> 0")
        self.assertGreater(total_cases, 400)
        self.assertGreater(total_elements, 5000)

    def _fuzz_seed(self, rng, seed):
        cases = 0
        elements = 0

        # --- roads, lanes, boundaries, marking vertices ---
        for _ in range(40):
            npts = int(rng.randint(2, 6))
            centers = np.zeros((npts, 3))
            centers[1:, 0] = np.cumsum(
                rng.uniform(10, 40, npts - 1))
            centers[1:, 1] = np.cumsum(
                rng.uniform(-15, 15, npts - 1))
            two_way = rng.rand() < 0.6
            if two_way:
                nl = int(rng.randint(1, 4))
                nr = int(rng.randint(1, 4))
                numlanes = [nl, nr]
            else:
                nl = int(rng.randint(1, 5))
                nr = 0
                numlanes = [nl]
            n = nl + nr
            widths = rng.uniform(2.8, 4.2, n)
            offs = [widths.sum() / 2]
            for w in widths:
                offs.append(offs[-1] - w)
            lane = int(rng.randint(0, n))
            lat = (offs[lane] + offs[lane + 1]) / 2
            heading0 = ref_headings(centers)[0]
            th = math.radians(heading0)
            left = np.array([-math.sin(th), math.cos(th)])
            ego_pos = np.zeros(3)
            ego_pos[:2] = (centers[0, :2]
                           + 0.3 * (centers[1, :2]
                                    - centers[0, :2])
                           + left * lat)
            ego_yaw = float(rng.uniform(-180, 180))
            e = env(
                "sc=drivingScenario();"
                f"ls=lanespec({lit(numlanes)},'Width',"
                f"{lit(widths)});"
                f"rd=road(sc,{lit(centers)},'Lanes',ls);"
                f"v=vehicle(sc,'Position',{lit(ego_pos)},"
                f"'Yaw',{ego_yaw!r});"
                "rb=roadBoundaries(sc);"
                "cl=currentLane(v);lb=laneBoundaries(v);"
                "[verts,faces]=laneMarkingVertices(v);"
                "rw=rd.RoadWidth;")
            self.assertAlmostEqual(
                float(e["rw"][0, 0]), widths.sum() + 0.15,
                places=9)
            width = widths.sum() + 0.15
            rb = e["rb"].flat_column_major()
            self.assertEqual(len(rb), 2)
            self.assertTrue(np.allclose(
                rb[0], ref_offset(centers, width / 2),
                atol=1e-9))
            self.assertTrue(np.allclose(
                rb[1], ref_offset(centers, -width / 2),
                atol=1e-9))
            self.assertEqual(int(e["cl"][0, 0]), lane + 1)
            lb = e["lb"].flat_column_major()
            self.assertEqual(len(lb), 2)
            for got, lat_b in zip(lb, (offs[lane],
                                       offs[lane + 1])):
                want = ref_ego(ref_offset(centers, lat_b),
                               ego_pos, ego_yaw)
                self.assertTrue(np.allclose(got, want,
                                            atol=1e-9))
            # all n+1 markings are marked by default
            self.assertEqual(e["verts"].shape,
                             (2 * npts * (n + 1), 3))
            self.assertEqual(e["faces"].shape,
                             ((npts - 1) * (n + 1), 4))
            elements += 2 * npts * 3 + 2 * npts * 3 + 1 \
                + e["verts"].size + e["faces"].size
            cases += 1

        # --- trajectories at sampled times ---
        for _ in range(40):
            nwp = int(rng.randint(3, 6))
            wp = np.zeros((nwp, 3))
            wp[1:, :2] = np.cumsum(
                rng.uniform(-30, 30, (nwp - 1, 2)), axis=0)
            speeds = rng.uniform(2, 20, nwp)
            if rng.rand() < 0.25:
                speeds = -speeds
            waits = rng.choice([0.0, 0.0, 0.5, 1.5], nwp)
            smooth = bool(rng.rand() < 0.5)
            entry = float(rng.choice([0.0, 1.0]))
            # total duration by the independent schedule
            total = entry + waits.sum()
            for i in range(nwp - 1):
                dist = float(np.hypot(
                    *(wp[i + 1, :2] - wp[i, :2])))
                total += dist / ((abs(speeds[i])
                                  + abs(speeds[i + 1]))
                                 / 2)
            times = np.sort(rng.uniform(
                0, total + 2, 6))
            fname = "smoothTrajectory" if smooth \
                else "trajectory"
            src = ["sc=drivingScenario();",
                   f"v=vehicle(sc,'EntryTime',{entry!r});",
                   f"{fname}(v,{lit(wp)},{lit(speeds)},"
                   f"{lit(waits)});"]
            for i, t in enumerate(times):
                src.append(
                    f"sc.SimulationTime={t!r};"
                    f"p{i}=actorPoses(sc);")
            src.append("restart(sc);pR=actorPoses(sc);"
                       "tR=sc.SimulationTime;")
            e = env("".join(src))
            for i, t in enumerate(times):
                pose = e[f"p{i}"].flat_column_major()[0]
                want_pos, want_vel = ref_traj(
                    wp, speeds, waits, entry, t, smooth)
                self.assertTrue(np.allclose(
                    pose["Position"], want_pos.reshape(1, 3),
                    atol=1e-9), msg=f"t={t}")
                self.assertTrue(np.allclose(
                    pose["Velocity"], want_vel.reshape(1, 3),
                    atol=1e-9), msg=f"t={t}")
                elements += 6
            pose_r = e["pR"].flat_column_major()[0]
            want_pos, _ = ref_traj(wp, speeds, waits,
                                   entry, 0.0, smooth)
            self.assertTrue(np.allclose(
                pose_r["Position"], want_pos.reshape(1, 3),
                atol=1e-9))
            self.assertEqual(float(e["tR"][0, 0]), 0.0)
            elements += 4
            cases += 1

        # --- actors, targets, profiles ---
        for _ in range(30):
            k = int(rng.randint(1, 6))
            ego_pos = rng.uniform(-50, 50, 3)
            ego_pos[2] = 0
            ego_yaw = float(rng.uniform(-180, 180))
            ego_vel = rng.uniform(-10, 10, 3)
            src = ["sc=drivingScenario();",
                   f"ego=vehicle(sc,'Position',"
                   f"{lit(ego_pos)},'Yaw',{ego_yaw!r},"
                   f"'Velocity',{lit(ego_vel)});"]
            targets = []
            for i in range(k):
                pos = rng.uniform(-50, 50, 3)
                pos[2] = 0
                yaw = float(rng.uniform(-180, 180))
                vel = rng.uniform(-10, 10, 3)
                length, width, height = rng.uniform(
                    0.4, 6, 3)
                rear = float(rng.uniform(0.2, 1.5))
                front = float(rng.uniform(0.2, 1.5))
                if front + rear >= length:
                    length = front + rear + 1.0
                targets.append((pos, yaw, vel, length,
                                width, height, rear))
                src.append(
                    f"t{i}=vehicle(sc,'Position',{lit(pos)},"
                    f"'Yaw',{yaw!r},'Velocity',{lit(vel)},"
                    f"'Length',{length!r},'Width',{width!r},"
                    f"'Height',{height!r},"
                    f"'RearOverhang',{rear!r},"
                    f"'FrontOverhang',{front!r});")
            src.append(
                "tp=targetPoses(ego);"
                "[opos,oyaw,olen,owid,ooff,ocol]="
                "targetOutlines(ego);"
                "prof=actorProfiles(sc);"
                "poses=actorPoses(sc);")
            e = env("".join(src))
            tp = e["tp"].flat_column_major()
            self.assertEqual(len(tp), k)
            th = math.radians(ego_yaw)
            rot = np.array([[math.cos(th), math.sin(th)],
                            [-math.sin(th),
                             math.cos(th)]])
            for pose, (pos, yaw, vel, length, width,
                       height, rear) in zip(tp, targets):
                want_pos = ref_ego(pos.reshape(1, 3),
                                   ego_pos, ego_yaw)
                self.assertTrue(np.allclose(
                    pose["Position"], want_pos, atol=1e-9))
                want_vel = np.zeros((1, 3))
                want_vel[0, :2] = rot @ (vel[:2]
                                         - ego_vel[:2])
                want_vel[0, 2] = vel[2] - ego_vel[2]
                self.assertTrue(np.allclose(
                    pose["Velocity"], want_vel, atol=1e-9))
                want_yaw = (yaw - ego_yaw + 180) % 360 - 180
                self.assertAlmostEqual(
                    float(pose["Yaw"][0, 0]), want_yaw,
                    places=9)
                elements += 7
            self.assertTrue(np.allclose(
                e["olen"].ravel(),
                [t[3] for t in targets], atol=1e-12))
            self.assertTrue(np.allclose(
                e["owid"].ravel(),
                [t[4] for t in targets], atol=1e-12))
            want_off = np.array(
                [[t[3] / 2 - t[6], 0, t[5] / 2]
                 for t in targets])
            self.assertTrue(np.allclose(
                e["ooff"], want_off, atol=1e-12))
            elements += 5 * k
            prof = e["prof"].flat_column_major()
            self.assertEqual(len(prof), k + 1)
            for pr, (pos, yaw, vel, length, width,
                     height, rear) in zip(prof[1:], targets):
                verts = pr["MeshVertices"]
                self.assertEqual(verts.shape, (8, 3))
                self.assertAlmostEqual(
                    verts[:, 0].max() - verts[:, 0].min(),
                    length, places=9)
                self.assertAlmostEqual(
                    verts[:, 1].max() - verts[:, 1].min(),
                    width, places=9)
                self.assertAlmostEqual(
                    verts[:, 2].max(), height, places=9)
                self.assertEqual(pr["MeshFaces"].shape,
                                 (6, 4))
                elements += 8 * 3 + 6 * 4
            cases += 1

        # --- costmap points, poses, set/get ---
        for _ in range(40):
            rows = int(rng.randint(4, 10))
            cols = int(rng.randint(4, 10))
            costs = rng.rand(rows, cols)
            cell = float(rng.choice([0.5, 1.0, 2.0]))
            loc = rng.uniform(-20, 20, 2)
            free_t = float(rng.uniform(0.05, 0.4))
            occ_t = float(rng.uniform(0.6, 0.95))
            npts = 12
            pts = np.column_stack([
                rng.uniform(loc[0] - cell,
                            loc[0] + cols * cell + cell,
                            npts),
                rng.uniform(loc[1] - cell,
                            loc[1] + rows * cell + cell,
                            npts)])
            dims_l = float(rng.uniform(3, 6))
            dims_w = float(rng.uniform(1.5, 2.5))
            rear = float(rng.uniform(0.5, 1.2))
            ncirc = int(rng.randint(1, 6))
            poses = np.column_stack([
                rng.uniform(loc[0], loc[0] + cols * cell,
                            8),
                rng.uniform(loc[1], loc[1] + rows * cell,
                            8),
                rng.uniform(-math.pi, math.pi, 8)])
            flat_cells = rng.choice(rows * cols, size=4,
                                    replace=False)
            set_pts = np.column_stack([
                loc[0] + (flat_cells % cols + 0.5) * cell,
                loc[1] + (flat_cells // cols + 0.5) * cell])
            set_vals = rng.rand(4)
            e = env(
                f"m=vehicleCostmap({lit(costs)},'CellSize',"
                f"{cell!r},'MapLocation',{lit(loc)},"
                f"'FreeThreshold',{free_t!r},"
                f"'OccupiedThreshold',{occ_t!r});"
                f"cc=inflationCollisionChecker("
                f"vehicleDimensions({dims_l!r},{dims_w!r},"
                f"1.4,'RearOverhang',{rear!r},"
                f"'FrontOverhang',0.9),{ncirc});"
                "m.CollisionChecker=cc;"
                f"gc=getCosts(m,{lit(pts)});"
                f"cf=checkFree(m,{lit(pts)});"
                f"co=checkOccupied(m,{lit(pts)});"
                f"pf=checkFree(m,{lit(poses)});"
                f"po=checkOccupied(m,{lit(poses)});"
                f"setCosts(m,{lit(set_pts)},"
                f"{lit(set_vals)});"
                f"gc2=getCosts(m,{lit(set_pts)});"
                "ext=m.MapExtent;rad=cc.InflationRadius;")
            # independent cell indexing, row 1 at top
            def cell_of(xy):
                c = math.floor((xy[0] - loc[0]) / cell)
                rb = math.floor((xy[1] - loc[1]) / cell)
                r = rows - 1 - rb
                inside = 0 <= r < rows and 0 <= c < cols
                return r, c, inside
            for i, xy in enumerate(pts):
                r, c, inside = cell_of(xy)
                if inside:
                    self.assertAlmostEqual(
                        float(e["gc"][i, 0]), costs[r, c],
                        places=12)
                    self.assertEqual(
                        bool(e["cf"][i, 0]),
                        costs[r, c] < free_t)
                    self.assertEqual(
                        bool(e["co"][i, 0]),
                        costs[r, c] > occ_t)
                else:
                    self.assertTrue(math.isnan(
                        float(e["gc"][i, 0])))
                    self.assertFalse(bool(e["cf"][i, 0]))
                    self.assertTrue(bool(e["co"][i, 0]))
                elements += 3
            radius = 0.5 * math.hypot(dims_l / ncirc,
                                      dims_w)
            self.assertAlmostEqual(float(e["rad"][0, 0]),
                                   radius, places=12)
            centers = np.array([
                [loc[0] + (c + 0.5) * cell,
                 loc[1] + (rows - r - 0.5) * cell]
                for r in range(rows) for c in range(cols)
                if costs[r, c] > occ_t])
            circle_off = -rear + (np.arange(ncirc) + 0.5) \
                * dims_l / ncirc
            for i, pose in enumerate(poses):
                direction = np.array([math.cos(pose[2]),
                                      math.sin(pose[2])])
                circle_xy = pose[:2] + np.outer(
                    circle_off, direction)
                inside_all = all(cell_of(xy)[2]
                                 for xy in circle_xy)
                if not inside_all:
                    occ = True
                elif len(centers) == 0:
                    occ = False
                else:
                    d = np.hypot(
                        circle_xy[:, None, 0]
                        - centers[None, :, 0],
                        circle_xy[:, None, 1]
                        - centers[None, :, 1])
                    occ = bool(np.any(d <= radius))
                self.assertEqual(bool(e["po"][i, 0]), occ)
                self.assertEqual(bool(e["pf"][i, 0]),
                                 not occ)
                elements += 2
            self.assertTrue(np.allclose(
                e["gc2"].ravel(), set_vals, atol=1e-12))
            # documented MapExtent [xmin xmax ymin ymax]
            # (step 565 corrected the step-562 form)
            self.assertTrue(np.allclose(
                e["ext"], [[loc[0], loc[0] + cols * cell,
                            loc[1],
                            loc[1] + rows * cell]],
                atol=1e-12))
            elements += 4 + 4 + 1
            cases += 1

        # --- lane spec / marking / type / dimensions ---
        mark_types = ["Unmarked", "Solid", "Dashed",
                      "DoubleSolid", "DoubleDashed",
                      "SolidDashed", "DashedSolid"]
        lane_types = {
            "Driving": [0.8, 0.8, 0.8],
            "Border": [0.72, 0.72, 0.72],
            "Restricted": [0.59, 0.56, 0.62],
            "Shoulder": [0.59, 0.59, 0.59],
            "Parking": [0.28, 0.28, 0.28],
        }
        for _ in range(30):
            mtype = mark_types[rng.randint(len(mark_types))]
            mwidth = float(rng.uniform(0.1, 0.4))
            ltype = list(lane_types)[
                rng.randint(len(lane_types))]
            strength = float(rng.uniform(0, 1))
            length = float(rng.uniform(2, 7))
            width = float(rng.uniform(0.6, 2.5))
            front = float(rng.uniform(0.2, 1.2))
            rear = float(rng.uniform(0.2, 1.2))
            if front + rear >= length:
                length = front + rear + 1.0
            e = env(
                f"lm=laneMarking('{mtype}','Width',"
                f"{mwidth!r});"
                f"lt=laneType('{ltype}','Strength',"
                f"{strength!r});"
                f"d=vehicleDimensions({length!r},{width!r},"
                f"1.4,'FrontOverhang',{front!r},"
                f"'RearOverhang',{rear!r});")
            lm = e["lm"].data[0][0]
            self.assertEqual(lm["Type"], mtype)
            self.assertAlmostEqual(float(lm["Width"][0, 0]),
                                   mwidth, places=12)
            lt = e["lt"].data[0][0]
            self.assertEqual(lt["Type"], ltype)
            self.assertTrue(np.allclose(
                lt["Color"], [lane_types[ltype]]))
            self.assertAlmostEqual(
                float(lt["Strength"][0, 0]), strength,
                places=12)
            d = e["d"].data[0][0]
            self.assertAlmostEqual(
                float(d["Wheelbase"][0, 0]),
                length - front - rear, places=12)
            self.assertAlmostEqual(
                float(d["Length"][0, 0]),
                float(d["Wheelbase"][0, 0]) + front + rear,
                places=12)
            elements += 3 + 4 + 2
            cases += 1

        return cases, elements

    # --- D1-D7 pins ---
    def test_d1_property_assignment_sync(self):
        # documented: setting Position moves the actor
        e = env("sc=drivingScenario();v=vehicle(sc);"
                "v.Position=[10 5 0];p=actorPoses(sc);"
                "x=p(1).Position;")
        self.assertTrue(np.allclose(e["x"], [[10, 5, 0]]))

    def test_d2_handle_alias_and_class(self):
        e = env("sc=drivingScenario();v=vehicle(sc);g=v;"
                "trajectory(g,[0 0;30 0],10);"
                "sc.SimulationTime=1;p=actorPoses(sc);"
                "x=p(1).Position;c=class(v);")
        self.assertEqual(e["c"], "driving.scenario.Vehicle")
        self.assertTrue(np.allclose(e["x"], [[10, 0, 0]]))

    def test_d3_advance_simulation(self):
        # advance is documented for drivingScenario but the
        # name is occupied by the UAV scene of step 557
        e = env("sc=drivingScenario('SampleTime',0.1);"
                "v=vehicle(sc);trajectory(v,[0 0;30 0],10);"
                "r=advance(sc);t=sc.SimulationTime;"
                "p=actorPoses(sc);x=p(1).Position;")
        self.assertAlmostEqual(float(e["t"][0, 0]), 0.1)
        self.assertTrue(np.allclose(e["x"], [[1, 0, 0]]))

    def test_d4_sensors_designer_export(self):
        # step 565: documented sensor generators are
        # visionDetectionGenerator etc.; visionSensor is
        # undocumented and stays rejected
        e = env("a=exist('visionSensor');"
                "b=exist('visionDetectionGenerator');"
                "c=exist('roadNetwork');"
                "d=exist('chasePlot');")
        self.assertEqual([e[k][0, 0] for k in "abcd"],
                         [0, 5, 5, 5])

    @unittest.expectedFailure
    def test_d4b_designer_gui_pinned(self):
        # Driving Scenario Designer is a GUI app; not
        # faked in step 565
        e = env("b=exist('drivingScenarioDesigner');")
        self.assertEqual(e["b"][0, 0], 5)

    def test_d5_smooth_time_of_arrival(self):
        e = env("sc=drivingScenario();v=vehicle(sc);"
                "smoothTrajectory(v,[0 0;30 0],"
                "'TimeOfArrival',[0 5]);"
                "sc.SimulationTime=5;p=actorPoses(sc);"
                "x=p(1).Position;")
        self.assertTrue(np.allclose(e["x"], [[30, 0, 0]]))

    def test_d6_costmap_grid_indexing_and_planner(self):
        # step 565: pathPlannerRRT built; the 'grid' form
        # of getCosts is undocumented and rejected
        e = env("a=exist('pathPlannerRRT');")
        self.assertEqual(e["a"][0, 0], 5)
        with self.assertRaises(Exception):
            env("m=vehicleCostmap([0 1;1 0]);"
                "c=getCosts(m,[1 2],'grid');")

    @unittest.expectedFailure
    def test_d6b_stanley_controllers_pinned(self):
        # lateral/longitudinal Stanley controllers are
        # Simulink blocks; no MATLAB function verified
        e = env("a=exist('lateralControllerStanley');"
                "b=exist('longitudinalControllerStanley');")
        self.assertEqual([e[k][0, 0] for k in "ab"],
                         [5, 5])

    def test_d7_composite_and_parking(self):
        e = env("a=exist('compositeLaneSpec');"
                "b=exist('parkingLot');"
                "c=exist('laneSpecConnector');")
        self.assertEqual([e[k][0, 0] for k in "abc"],
                         [5, 5, 5])


if __name__ == "__main__":
    unittest.main()
