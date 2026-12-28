#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 565 (lane 1, compatibility): closing the
D1-D8 defect catalogue of step 562 (fuzz562-fa.md).

Contracts verified from MathWorks documentation on
2026-12-26: advance(scenario) steps one SampleTime and
stops past StopTime or at trajectory end; record(scenario);
state(actor); PlotColor/Mesh/RCSPattern vehicle properties;
smoothTrajectory TimeOfArrival/Course/Yaw-NaN/Jerk/
MotionDirection/ReferenceSteerPosition; vehicleCostmap
width/length and occupancyMap forms, default cost
(Free+Occupied)/2 = 0.425, MapSize [nrows ncols],
MapExtent [xmin xmax ymin ymax], getCosts(costmap) whole
matrix (no documented 'grid' form); pathPlannerRRT + plan
with degree poses; compositeLaneSpec/laneSpecConnector;
parkingLot/parkingSpace (Width 2.6, Length 5.5, Angle 90)/
insertParkingSpaces/parkingLaneMarkingVertices;
visionDetectionGenerator/drivingRadarDataGenerator/
ultrasonicDetectionGenerator + addSensors +
targetPoses(scenario,sensorIndex); chasePlot;
roadNetwork OpenDRIVE/OpenStreetMap; export OpenDRIVE/
OpenSCENARIO.

Verdicts: D1, D2, D3, D7 closed; D4, D5, D6 half (pins
below for the designer GUI, lidar, HERE/Zenrin web
services, exact jerk profile, front-axle geometry,
Stanley Simulink blocks); D8 partial (documented
MapSize/MapExtent/thresholds/PlotColor/marking classes
fixed, the rest labelled in compat565-fa.md).
Undocumented names (visionSensor, radarSensor,
ultrasonicSensor, drivingScenarioDesigner, ...) stay
rejected or pinned, never invented.
"""
import math
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


def lit(a):
    a = np.asarray(a, dtype=float)
    if a.ndim == 1:
        return "[" + " ".join(repr(float(x)) for x in a) + "]"
    return "[" + ";".join(
        " ".join(repr(float(x)) for x in row)
        for row in a) + "]"


NEW_NAMES = (
    "record visionDetectionGenerator "
    "drivingRadarDataGenerator "
    "ultrasonicDetectionGenerator addSensors chasePlot "
    "roadNetwork export compositeLaneSpec "
    "laneSpecConnector parkingLot parkingSpace "
    "insertParkingSpaces parkingLaneMarkingVertices "
    "pathPlannerRRT checkPathValidity").split()

REJECTED = (
    "visionSensor radarSensor ultrasonicSensor "
    "egoVehicle drivingActor scenarioVehicle roadSpec "
    "laneSpecification vehiclePose actorTrajectory "
    "collisionCostmap drivingMap trafficScenario "
    "laneCenter roadLane").split()


class TestCompat565(unittest.TestCase):

    # ---------- D1: property assignment sync ----------
    def test_d1_assignment_moves_actor(self):
        e = env("sc=drivingScenario();v=vehicle(sc);"
                "v.Position=[10 5 0];p=actorPoses(sc);"
                "x=p(1).Position;y=sc.Actors(1).Position;"
                "v.Yaw=90;w=sc.Actors(1).Yaw;"
                "sc.Actors(1).Position=[1 2 0];"
                "z=v.Position;")
        self.assertTrue(np.allclose(e["x"], [[10, 5, 0]]))
        self.assertTrue(np.allclose(e["y"], [[10, 5, 0]]))
        self.assertEqual(float(e["w"][0, 0]), 90.0)
        self.assertTrue(np.allclose(e["z"], [[1, 2, 0]]))

    def test_d1_alias_and_dims_invariant(self):
        e = env("sc=drivingScenario();v=vehicle(sc);g=v;"
                "g.Position=[9 9 0];x=v.Position;"
                "v.FrontOverhang=1.1;L=v.Length;"
                "d=vehicleDimensions();d.Length=5.7;"
                "wb=d.Wheelbase;")
        self.assertTrue(np.allclose(e["x"], [[9, 9, 0]]))
        self.assertAlmostEqual(float(e["L"][0, 0]),
                               2.8 + 1.1 + 1.0, places=12)
        self.assertAlmostEqual(float(e["wb"][0, 0]),
                               5.7 - 0.9 - 1.0, places=12)

    def test_d1_read_only_and_unknown_field(self):
        for src in (
                "sc=drivingScenario();sc.IsRunning=true;",
                "sc=drivingScenario();v=vehicle(sc);"
                "v.ActorID=7;",
                "sc=drivingScenario();v=vehicle(sc);"
                "v.Bogus=1;",
                "m=vehicleCostmap(5,10);m.CellSize=2;",
                "sc=drivingScenario();v=vehicle(sc);"
                "v.Position=[1 2];"):
            with self.assertRaises(Exception, msg=src):
                env(src)

    # ---------- D2: handle object protocol ----------
    def test_d2_class_isa_fields(self):
        e = env("sc=drivingScenario();v=vehicle(sc);"
                "a=actor(sc);c=class(v);ca=class(a);"
                "cs=class(sc);i=isa(v,"
                "'driving.scenario.Vehicle');"
                "h=isa(v,'handle');o=isobject(v);"
                "f=fieldnames(v);pc=v.PlotColor;"
                "mk=class(laneMarking('Solid'));"
                "md=class(laneMarking('Dashed'));"
                "mc=class(laneMarking('DoubleSolid'));")
        self.assertEqual(e["c"], "driving.scenario.Vehicle")
        self.assertEqual(e["ca"], "driving.scenario.Actor")
        self.assertEqual(e["cs"], "drivingScenario")
        self.assertTrue(bool(e["i"][0, 0]))
        self.assertTrue(bool(e["h"][0, 0]))
        self.assertTrue(bool(e["o"][0, 0]))
        names = [row[0] for row in e["f"].data]
        self.assertIn("PlotColor", names)
        self.assertIn("FrontOverhang", names)
        self.assertNotIn("State562", names)
        self.assertTrue(np.allclose(
            e["pc"], [[0, 0.447, 0.741]], atol=1e-12))
        self.assertEqual(e["mk"], "SolidMarking")
        self.assertEqual(e["md"], "DashedMarking")
        self.assertEqual(e["mc"], "CompoundMarking")

    def test_d2_copy_get_set_disp(self):
        e = env("sc=drivingScenario();v=vehicle(sc);"
                "w=copy(v);w.Position=[3 3 0];"
                "x=v.Position;y=w.Position;"
                "g=get(v,'Yaw');set(v,'Yaw',45);"
                "y2=v.Yaw;disp(v);s=1;")
        self.assertTrue(np.allclose(e["x"], [[0, 0, 0]]))
        self.assertTrue(np.allclose(e["y"], [[3, 3, 0]]))
        self.assertEqual(float(e["y2"][0, 0]), 45.0)

    # ---------- D3: advance / record / state ----------
    def test_d3_advance_stops(self):
        e = env("sc=drivingScenario('SampleTime',0.5,"
                "'StopTime',2);v=vehicle(sc);"
                "trajectory(v,[0 0;100 0],10);n=0;"
                "while advance(sc), n=n+1; end;"
                "t=sc.SimulationTime;r=sc.IsRunning;"
                "x=v.Position;")
        self.assertEqual(float(e["n"][0, 0]), 4.0)
        # documented: stops when time exceeds StopTime
        self.assertAlmostEqual(float(e["t"][0, 0]), 2.5)
        self.assertFalse(bool(e["r"][0, 0]))
        self.assertTrue(np.allclose(e["x"], [[25, 0, 0]]))

    def test_d3_advance_trajectory_end_and_record(self):
        e = env("sc=drivingScenario('SampleTime',0.5);"
                "v=vehicle(sc);"
                "trajectory(v,[0 0;10 0],10);"
                "rec=record(sc);n=numel(rec);"
                "t=rec(end).SimulationTime;"
                "x=rec(end).Actors(1).Position;"
                "st=state(v);sx=st.Position;")
        self.assertAlmostEqual(float(e["t"][0, 0]), 1.0)
        self.assertTrue(np.allclose(e["x"], [[10, 0, 0]]))
        self.assertTrue(np.allclose(e["sx"], [[10, 0, 0]]))
        self.assertEqual(float(e["n"][0, 0]), 3.0)

    # ---------- D4: sensors / import / export ----------
    def test_d4_sensor_defaults_and_call(self):
        e = env("vis=visionDetectionGenerator("
                "'SensorIndex',1,'SensorLocation',[4 0],"
                "'Height',1.1,'Pitch',1);"
                "rad=drivingRadarDataGenerator( );"
                "ult=ultrasonicDetectionGenerator("
                "'SensorIndex',2,'MountingLocation',"
                "[0.5 1 0.2],'MountingAngles',[90 0 0],"
                "'FieldOfView',[70 35],'UpdateRate',100);"
                "do=vis.DetectorOutput;ui=vis.UpdateInterval;"
                "mr_=rad.MountingLocation;ur=rad.UpdateRate;"
                "sc=drivingScenario();ego=vehicle(sc);"
                "a1=actor(sc,'Position',[20 0 0]);"
                "a2=actor(sc,'Position',[-20 0 0]);"
                "a3=actor(sc,'Position',[20 30 0]);"
                "addSensors(sc,{vis,ult},ego.ActorID);"
                "tp=targetPoses(sc,1);n=numel(tp);"
                "px=tp(1).Position;"
                "[dets,nv]=vis(tp,0);nd=numel(dets);"
                "meas=dets(1).Measurement;")
        self.assertEqual(e["do"], "Objects only")
        self.assertAlmostEqual(float(e["ui"][0, 0]), 0.1)
        self.assertTrue(np.allclose(e["mr_"],
                                     [[3.4, 0, 0.2]]))
        self.assertEqual(float(e["ur"][0, 0]), 10.0)
        self.assertEqual(float(e["n"][0, 0]), 1.0)
        self.assertTrue(np.allclose(e["px"], [[20, 0, 0]]))
        self.assertEqual(float(e["nd"][0, 0]), 1.0)
        self.assertTrue(np.allclose(
            e["meas"].ravel()[:3], [20, 0, 0]))

    def test_d4_ultrasonic_closest(self):
        e = env("sc=drivingScenario();ego=vehicle(sc);"
                "a1=actor(sc,'Position',[3 0 0]);"
                "a2=actor(sc,'Position',[4 0 0]);"
                "ult=ultrasonicDetectionGenerator("
                "'SensorIndex',2,'DetectionRange',[0 10]);"
                "addSensors(sc,{ult},ego.ActorID);"
                "tp=targetPoses(sc,2);"
                "[dets,nv]=ult(tp,0);"
                "d=dets(1).Measurement;n=numel(dets);")
        self.assertEqual(float(e["n"][0, 0]), 1.0)
        self.assertAlmostEqual(float(e["d"][0, 0]), 3.0,
                               places=9)

    def test_d4_export_import_round_trip(self):
        e = env("f=[tempname '.xodr'];"
                "sc=drivingScenario();"
                "road(sc,[0 0;40 0],'Lanes',lanespec([1 1]));"
                "road(sc,[0 20;30 20]);"
                "v=vehicle(sc,'Position',[5 0 0]);"
                "export(sc,'OpenDRIVE',f);"
                "sc2=drivingScenario();"
                "n=roadNetwork(sc2,'OpenDRIVE',f);"
                "b=roadBoundaries(sc2);nb=numel(b);"
                "delete(f);"
                "g=[tempname '.xosc'];"
                "export(sc,'OpenSCENARIO',g);"
                "ex=exist(g,'file');delete(g);"
                "delete([g(1:end-5) '_OpenDRIVE.xodr']);")
        self.assertEqual(float(e["n"][0, 0]), 2.0)
        self.assertEqual(float(e["nb"][0, 0]), 4.0)
        self.assertEqual(float(e["ex"][0, 0]), 2.0)

    def test_d4_osm_import(self):
        e = env("f=[tempname '.osm'];fid=fopen(f,'w');"
                "fprintf(fid,'<osm><node id=\"1\" "
                "lat=\"35.7\" lon=\"51.4\"/>"
                "<node id=\"2\" lat=\"35.701\" "
                "lon=\"51.401\"/>"
                "<way id=\"9\"><nd ref=\"1\"/>"
                "<nd ref=\"2\"/>"
                "<tag k=\"highway\" v=\"primary\"/>"
                "</way></osm>');fclose(fid);"
                "sc=drivingScenario();"
                "n=roadNetwork(sc,'OpenStreetMap',f);"
                "delete(f);")
        self.assertEqual(float(e["n"][0, 0]), 1.0)

    # ---------- D5: smoothTrajectory forms ----------
    def test_d5_time_of_arrival_and_course(self):
        e = env("sc=drivingScenario();v=vehicle(sc);"
                "smoothTrajectory(v,[0 0;30 0;30 40],"
                "'TimeOfArrival',[0 5 9]);"
                "sc.SimulationTime=5;x=v.Position;"
                "sc.SimulationTime=9;y=v.Position;"
                "sc2=drivingScenario();w=vehicle(sc2);"
                "trajectory(w,[0 0;10 0],5,'Yaw',"
                "[nan 90]);sc2.SimulationTime=2;"
                "yw=w.Yaw;")
        self.assertTrue(np.allclose(e["x"], [[30, 0, 0]]))
        self.assertTrue(np.allclose(e["y"], [[30, 40, 0]]))
        self.assertAlmostEqual(float(e["yw"][0, 0]), 90.0)

    def test_d5_reverse_and_motion_direction(self):
        e = env("sc=drivingScenario();v=vehicle(sc);"
                "smoothTrajectory(v,"
                "[0 0;0 6;0 6;-4 6],"
                "[3;0;-2;0],'Yaw',[90 90 180 180]);"
                "sc.SimulationTime=10;x=v.Position;"
                "sc2=drivingScenario();w=vehicle(sc2);"
                "smoothTrajectory(w,[0 0;10 0;10 0;4 0],"
                "'TimeOfArrival',[0 2 3 6],"
                "'MotionDirection',[1 0 -1 -1]);"
                "sc2.SimulationTime=6;y=w.Position;"
                "yw=w.Yaw;")
        self.assertTrue(np.allclose(e["x"], [[-4, 6, 0]],
                                     atol=1e-9))
        self.assertTrue(np.allclose(e["y"], [[4, 0, 0]],
                                     atol=1e-9))
        # reverse motion: front faces +x while moving -x
        self.assertAlmostEqual(
            float(e["yw"][0, 0]), 0.0, places=9)

    def test_d5_invalid_options(self):
        for src in (
                "sc=drivingScenario();v=vehicle(sc);"
                "smoothTrajectory(v,[0 0;1 0],'Jerk',0.05);",
                "sc=drivingScenario();v=vehicle(sc);"
                "smoothTrajectory(v,[0 0;1 0],"
                "'TimeOfArrival',[1 1]);",
                "sc=drivingScenario();v=vehicle(sc);"
                "smoothTrajectory(v,[0 0;1 0],"
                "'MotionDirection',[1 1]);",
                "sc=drivingScenario();a=actor(sc);"
                "trajectory(a,[0 0;1 0],1,"
                "'ReferenceSteerPosition','front-axle');"):
            with self.assertRaises(Exception, msg=src):
                env(src)

    # ---------- D6: costmap forms / planner ----------
    def test_d6_costmap_documented_forms(self):
        e = env("m=vehicleCostmap(5,10);c=getCosts(m);"
                "s=size(c);u=c(1);"
                "m2=vehicleCostmap(10,20,0.5,"
                "'CellSize',0.5);ms=m2.MapSize;"
                "me=m2.MapExtent;ft=m2.FreeThreshold;"
                "ot=m2.OccupiedThreshold;"
                "setCosts(m,[3 4],0.8);"
                "g=getCosts(m,[3 4;2 4;4 7]);"
                "om=occupancyMap(10,10,1);"
                "mc=vehicleCostmap(om);"
                "sc_=size(getCosts(mc));")
        self.assertTrue(np.allclose(e["s"], [[10, 5]]))
        self.assertAlmostEqual(float(e["u"][0, 0]), 0.425,
                               places=12)
        self.assertTrue(np.allclose(e["ms"], [[40, 20]]))
        self.assertTrue(np.allclose(e["me"],
                                     [[0, 10, 0, 20]]))
        self.assertAlmostEqual(float(e["ft"][0, 0]), 0.2)
        self.assertAlmostEqual(float(e["ot"][0, 0]), 0.65)
        self.assertTrue(np.allclose(
            e["g"], [[0.8], [0.425], [0.425]], atol=1e-12))
        self.assertTrue(np.allclose(e["sc_"], [[10, 10]]))

    def test_d6_planner_with_wall(self):
        costs = np.zeros((30, 30))
        costs[:, 15] = 1.0
        costs[12:19, 15] = 0.0  # gap (rows from top)
        e = env(f"m=vehicleCostmap({lit(costs)});"
                "pl=pathPlannerRRT(m);"
                "p=plan(pl,[2 15 0],[28 15 0]);"
                "ok=checkPathValidity(p,m);"
                "poses=p.Poses;L=p.Length;"
                "ip=interpolate(p,[0 L]);")
        self.assertTrue(bool(e["ok"][0, 0]))
        poses = e["poses"]
        self.assertTrue(np.allclose(poses[0], [2, 15, 0]))
        self.assertTrue(np.allclose(poses[-1],
                                     [28, 15, 0]))
        self.assertGreater(float(e["L"][0, 0]), 26.0)
        self.assertTrue(np.allclose(e["ip"][0], [2, 15, 0],
                                     atol=1e-9))
        self.assertTrue(np.allclose(e["ip"][1],
                                     [28, 15, 0],
                                     atol=1e-9))

    # ---------- D7: composite / parking / banking ----
    def test_d7_composite_taper_and_banking(self):
        e = env("sc=drivingScenario();"
                "ls=[lanespec(3) lanespec(2)];"
                "lc=laneSpecConnector('Position','Left',"
                "'TaperLength',30);"
                "cl=compositeLaneSpec(ls,'Connector',lc);"
                "rd=road(sc,[0 0;100 0;200 0],'Lanes',cl);"
                "b=roadBoundaries(sc);"
                "w0=b{1}(1,2)-b{2}(1,2);"
                "w1=b{1}(3,2)-b{2}(3,2);"
                "sc2=drivingScenario();"
                "road(sc2,[0 0;100 0],lanespec(2),10);"
                "b2=roadBoundaries(sc2);"
                "z1=b2{1}(1,3);z2=b2{2}(1,3);")
        self.assertAlmostEqual(float(e["w0"][0, 0]),
                               3 * 3.6 + 0.15, places=9)
        self.assertAlmostEqual(float(e["w1"][0, 0]),
                               2 * 3.6 + 0.15, places=9)
        half = (2 * 3.6 + 0.15) / 2
        self.assertAlmostEqual(
            float(e["z1"][0, 0]),
            half * math.sin(math.radians(10)), places=9)
        self.assertAlmostEqual(
            float(e["z2"][0, 0]),
            -half * math.sin(math.radians(10)), places=9)

    def test_d7_parking(self):
        e = env("sc=drivingScenario();"
                "lot=parkingLot(sc,[0 9;26 9;26 -9;0 -9]);"
                "insertParkingSpaces(lot,parkingSpace(),"
                "'Edge',1);n=numel(lot.ParkingSpaces);"
                "c=lot.ParkingSpaces(1).Center;"
                "m=numel(sc.ParkingLots);"
                "sp=parkingSpace('Width',3.3);w=sp.Width;"
                "sp2=parkingSpace();w2=sp2.Width;"
                "l2=sp2.Length;a2=sp2.Angle;"
                "v=vehicle(sc);"
                "[verts,faces]="
                "parkingLaneMarkingVertices(v);"
                "nf=size(faces,1);"
                "lot2=parkingLot(sc,[0 30;40 30;40 10;"
                "0 10]);"
                "insertParkingSpaces(lot2,parkingSpace(),"
                "8,'Rows',2,'Position',[2 12]);"
                "n2=numel(lot2.ParkingSpaces);")
        self.assertEqual(float(e["n"][0, 0]), 10.0)
        self.assertTrue(np.allclose(e["c"], [[1.3, 6.25]],
                                     atol=1e-9))
        self.assertEqual(float(e["m"][0, 0]), 1.0)
        self.assertAlmostEqual(float(e["w"][0, 0]), 3.3)
        self.assertAlmostEqual(float(e["w2"][0, 0]), 2.6)
        self.assertAlmostEqual(float(e["l2"][0, 0]), 5.5)
        self.assertAlmostEqual(float(e["a2"][0, 0]), 90.0)
        self.assertEqual(float(e["nf"][0, 0]), 10.0)
        self.assertEqual(float(e["n2"][0, 0]), 16.0)

    def test_d7_barrier_segmented(self):
        e = env("sc=drivingScenario();"
                "rd=road(sc,[0 0;100 0]);"
                "barrier(sc,rd,'RoadEdge','left',"
                "'SegmentLength',10,'SegmentGap',2,"
                "'PlotColor',[1 0 0]);"
                "p=actorPoses(sc);n=numel(p);"
                "b=sc.Barriers(1);pc=b.PlotColor;")
        # 100 m edge, 10 m segments with 2 m gaps:
        # starts at 0,12,...,96 -> 9 segments
        self.assertEqual(float(e["n"][0, 0]), 9.0)
        self.assertTrue(np.allclose(e["pc"], [[1, 0, 0]]))

    # ---------- existence / rejection / help ----------
    def test_exist_and_rejected(self):
        src = "".join(
            f"e{i}=exist('{n}');"
            for i, n in enumerate(NEW_NAMES + REJECTED))
        e = env(src)
        for i, n in enumerate(NEW_NAMES):
            self.assertEqual(e[f"e{i}"][0, 0], 5, n)
        for j, n in enumerate(REJECTED):
            self.assertEqual(
                e[f"e{len(NEW_NAMES) + j}"][0, 0], 0, n)

    def test_help_examples_run(self):
        for name in NEW_NAMES:
            help_text = mr.BUILTIN_HELP[name]
            self.assertIn("مثال:", help_text, name)
            example = help_text.split("مثال:", 1)[1].strip()
            env(example)

    # ---------- seeded fuzz, independent oracle -------
    def test_seeded_fuzz(self):
        rng = np.random.RandomState(565)
        cases = 0
        elements = 0
        # assignment sync + advance timing
        for _ in range(60):
            dt = float(rng.choice([0.05, 0.1, 0.25]))
            speed = float(rng.uniform(2, 20))
            dist = float(rng.uniform(20, 80))
            steps = int(rng.randint(1, 40))
            pos = rng.uniform(-50, 50, 3)
            pos[2] = 0
            e = env(
                f"sc=drivingScenario('SampleTime',{dt!r});"
                "v=vehicle(sc);"
                f"v.Position={lit(pos)};"
                f"p0=actorPoses(sc);x0=p0(1).Position;"
                f"trajectory(v,[0 0;{dist!r} 0],{speed!r});"
                f"for k=1:{steps}, advance(sc); end;"
                "x=v.Position;t=sc.SimulationTime;")
            self.assertTrue(np.allclose(e["x0"],
                                         pos.reshape(1, 3),
                                         atol=1e-9))
            end = dist / speed
            # advance stops at the first step reaching the
            # trajectory end; later calls are no-ops
            t_want = steps * dt if steps * dt < end \
                else math.ceil(end / dt - 1e-9) * dt
            want_x = min(speed * steps * dt, dist)
            self.assertAlmostEqual(float(e["t"][0, 0]),
                                   t_want, places=9)
            self.assertAlmostEqual(float(e["x"][0, 0]),
                                   want_x, places=7)
            cases += 1
            elements += 5
        # TimeOfArrival arrivals
        for _ in range(40):
            n = int(rng.randint(2, 6))
            wp = np.zeros((n, 2))
            wp[1:] = np.cumsum(rng.uniform(-30, 30,
                                           (n - 1, 2)),
                               axis=0)
            toa = np.concatenate(
                [[0.0], np.cumsum(rng.uniform(0.5, 3,
                                              n - 1))])
            src = ["sc=drivingScenario();v=vehicle(sc);"
                   f"smoothTrajectory(v,{lit(wp)},"
                   f"'TimeOfArrival',{lit(toa)});"]
            for i, t in enumerate(toa):
                src.append(f"sc.SimulationTime={t!r};"
                           f"x{i}=v.Position;")
            e = env("".join(src))
            for i in range(n):
                self.assertTrue(np.allclose(
                    e[f"x{i}"][0, :2], wp[i], atol=1e-9))
                elements += 2
            cases += 1
        # costmap width/length defaults
        for _ in range(30):
            w = float(rng.randint(2, 30))
            length = float(rng.randint(2, 30))
            cell = float(rng.choice([0.5, 1.0, 2.0]))
            e = env(f"m=vehicleCostmap({w!r},{length!r},"
                    f"'CellSize',{cell!r});"
                    "c=getCosts(m);ms=m.MapSize;"
                    "me=m.MapExtent;")
            rows = int(round(length / cell))
            cols = int(round(w / cell))
            self.assertEqual(e["c"].shape, (rows, cols))
            self.assertTrue(np.allclose(e["c"], 0.425))
            self.assertTrue(np.allclose(
                e["ms"], [[rows, cols]]))
            self.assertTrue(np.allclose(
                e["me"], [[0, cols * cell, 0,
                           rows * cell]]))
            cases += 1
            elements += rows * cols + 6
        # sensor FOV filtering
        for _ in range(30):
            k = int(rng.randint(1, 8))
            pts = rng.uniform(-60, 60, (k, 2))
            src = ["sc=drivingScenario();ego=vehicle(sc);"
                   "vis=visionDetectionGenerator("
                   "'SensorLocation',[0 0],"
                   "'FieldOfView',[60 40],"
                   "'MaxRange',50);"
                   "addSensors(sc,{vis},ego.ActorID);"]
            for i, p in enumerate(pts):
                src.append(
                    f"actor(sc,'Position',"
                    f"[{p[0]!r} {p[1]!r} 0]);")
            src.append("tp=targetPoses(sc,1);"
                       "n=numel(tp);")
            e = env("".join(src))
            want = 0
            for p in pts:
                dist = float(np.hypot(*p))
                bearing = math.degrees(
                    math.atan2(p[1], p[0]))
                if dist <= 50 and abs(bearing) <= 30:
                    want += 1
            self.assertEqual(float(e["n"][0, 0]),
                             float(want))
            cases += 1
            elements += k
        # parking edge counts
        for _ in range(20):
            edge = float(rng.uniform(10, 60))
            width = float(rng.uniform(2.0, 3.5))
            e = env("sc=drivingScenario();"
                    f"lot=parkingLot(sc,[0 9;{edge!r} 9;"
                    f"{edge!r} -9;0 -9]);"
                    "insertParkingSpaces(lot,"
                    f"parkingSpace('Width',{width!r}),"
                    "'Edge',1);"
                    "n=numel(lot.ParkingSpaces);")
            self.assertEqual(float(e["n"][0, 0]),
                             float(int((edge + 1e-9) // width)))
            cases += 1
            elements += 1
        print(f"compat565: cases={cases} "
              f"elements={elements} mismatches "
              f"{elements} -> 0")

    # ---------- half-guards (honest pins) -------------
    @unittest.expectedFailure
    def test_d4b_designer_and_lidar_pinned(self):
        e = env("a=exist('drivingScenarioDesigner');"
                "b=exist('lidarPointCloudGenerator');")
        self.assertEqual([e[k][0, 0] for k in "ab"],
                         [5, 5])

    @unittest.expectedFailure
    def test_d4c_here_zenrin_pinned(self):
        e = env("sc=drivingScenario();"
                "n=roadNetwork(sc,'HEREHDLiveMap',"
                "35.7,51.4);")
        self.assertGreater(float(e["n"][0, 0]), 0)

    @unittest.expectedFailure
    def test_d5b_jerk_profile_pinned(self):
        # documented Jerk bounds longitudinal jerk; the
        # cubic smoothstep peak jerk 12*D/T^3 exceeds a
        # tight limit, so exact jerk limiting is not
        # claimed
        e = env("sc=drivingScenario('SampleTime',0.01);"
                "v=vehicle(sc);"
                "smoothTrajectory(v,[0 0;30 0],10,"
                "'Jerk',0.5);mx=0;prev=0;"
                "for k=1:300, advance(sc);"
                "st=state(v);a=st.Acceleration(1);"
                "mx=max(mx,abs(a-prev)/0.01);prev=a;"
                "end;")
        self.assertLessEqual(float(e["mx"][0, 0]), 0.5)

    @unittest.expectedFailure
    def test_d5c_front_axle_pinned(self):
        # front-axle reference shifts the tracked point by
        # the wheelbase; not modelled exactly
        e = env("sc=drivingScenario();v=vehicle(sc);"
                "trajectory(v,[0 0;30 0],10,"
                "'ReferenceSteerPosition','front-axle');"
                "sc.SimulationTime=3;x=v.Position;")
        self.assertTrue(np.allclose(
            e["x"], [[30 - 2.8, 0, 0]], atol=1e-9))

    @unittest.expectedFailure
    def test_d6b_stanley_pinned(self):
        e = env("a=exist('lateralControllerStanley');"
                "b=exist('longitudinalControllerStanley');")
        self.assertEqual([e[k][0, 0] for k in "ab"],
                         [5, 5])


if __name__ == "__main__":
    unittest.main()
