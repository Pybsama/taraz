#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 541: closing the D1-D8 catalogue of the
step-538 Navigation Toolbox core (Lane 1).

Contracts read from the official MathWorks pages before
building (see ext_compat541.py docstring).  D1-D7 are
semi-closed with the labelled remainders in the module
docstring; D8 keeps its labelled interpretations.  The
catalogue name `stateValidatorOccupancyMap` is not
documented by MathWorks (the documented object is
`validatorOccupancyMap`), so it was rejected, the
documented name built, and the D1 pin in test_fuzz538
stays; the D2-D7 pins were lifted.  System objects run
through the documented step(obj,...) form because direct
obj(x) is struct indexing in this interpreter; bare
constructors without parentheses are likewise unavailable
(mr.py whitelist, untouched).  Thirty-three new names and
twenty-eight overrides, all in ext_compat541.py; mr.py
untouched.

Anchors asserted verbatim: insertRay 0.7000 then 0.8448,
pure-pursuit lookahead [0.7071 0.7071], plannerRRT
defaults (MaxNumTreeNodes/MaxIterations 1e4,
MaxConnectionDistance 0.1, GoalBias 0.05),
validatorOccupancyMap defaults (ValidationDistance Inf,
XYIndices [1 2]), occupancyMap3D defaults (Resolution 1,
FreeThreshold 0.2, OccupiedThreshold 0.65,
ProbabilitySaturation [0.001 0.999]), stateSpaceSE3
defaults (Name 'SE3', WeightXYZ 1, WeightQuaternion 0.1),
navPath empty States/NumStates 0/MaxNumStates Inf, and
the resampled GridSize [50 50].  Seeded fuzz against
independent references lives in fuzz541_compat.py.
"""
import math
import unittest

import numpy as np

import mr

NEW = ("plannerRRT plannerAStarGrid validatorOccupancyMap "
       "controllerPurePursuit controllerVFH mobileRobotPRM "
       "rangeSensor lidarSensor occupancyMap3D "
       "signedDistanceMap mapLayer multiLayerMap raycast "
       "rayIntersection insertRay updateOccupancy buildMap "
       "move syncWith navPath stateSpaceSE3 sampleUniform "
       "sampleGaussian plan isStateValid isMotionValid "
       "findpath update getMapData setMapData "
       "closestBoundary insertPointCloud getLayer").split()
REJECTED = ("stateValidatorOccupancyMap rrtPlanner "
            "astarPlanner purePursuitController vfhController "
            "prmPlanner occupancyMap3d signedDistance "
            "rayCast insertray navpath sampleuniform").split()


def env(src):
    return mr.run_source(src).env


class TestCompat541(unittest.TestCase):
    def test_exist_new_and_rejected(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NEW))
        src += "".join(f"b{i}=exist('{n}');"
                       for i, n in enumerate(REJECTED))
        e = env(src)
        self.assertEqual([e[f"a{i}"][0, 0]
                          for i in range(len(NEW))],
                         [5] * len(NEW))
        self.assertEqual([e[f"b{i}"][0, 0]
                          for i in range(len(REJECTED))],
                         [0] * len(REJECTED))

    def test_d1_validator_and_planners(self):
        e = env(
            "v=validatorOccupancyMap();"
            "vd=v.ValidationDistance;xy=v.XYIndices;"
            "ok=isStateValid(v,[1 1 0;5 5 0;20 20 0]);"
            "m=binaryOccupancyMap(10,10);"
            "setOccupancy(m,[5 5],1);v.Map=m;"
            "ok2=isStateValid(v,[5 5 0]);"
            "v.ValidationDistance=0.1;"
            "[mok,last]=isMotionValid(v,[1 1 0],[9 9 0]);")
        self.assertTrue(math.isinf(e["vd"][0, 0]))
        self.assertTrue(np.allclose(e["xy"], [[1, 2]]))
        self.assertEqual(e["ok"].ravel().tolist(),
                         [True, True, False])
        self.assertEqual(e["ok2"].ravel().tolist(), [False])
        self.assertEqual(bool(e["mok"][0, 0]), False)

        e = env(
            "ss=stateSpaceSE2([0 10;0 10;-pi pi]);"
            "sv=validatorOccupancyMap(ss);"
            "map=occupancyMap(0.1*ones(100,100),10);"
            "sv.Map=map;sv.ValidationDistance=0.1;"
            "planner=plannerRRT(ss,sv,"
            "'MaxConnectionDistance',0.3);"
            "d1=planner.MaxNumTreeNodes;"
            "d2=planner.MaxIterations;"
            "d3=planner.MaxConnectionDistance;"
            "d4=planner.GoalBias;"
            "rng(100);"
            "[pth,info]=plan(planner,[0.5 0.5 0],"
            "[2.5 0.2 0]);found=info.IsPathFound;"
            "flag=info.ExitFlag;first=pth.States(1,:);"
            "last=pth.States(end,:);")
        self.assertEqual(e["d1"][0, 0], 1e4)
        self.assertEqual(e["d2"][0, 0], 1e4)
        self.assertEqual(e["d3"][0, 0], 0.3)
        self.assertEqual(e["d4"][0, 0], 0.05)
        self.assertTrue(bool(e["found"][0, 0]))
        self.assertEqual(e["flag"][0, 0], 1.0)
        self.assertTrue(np.allclose(e["first"],
                                    [[0.5, 0.5, 0]]))
        self.assertTrue(np.allclose(e["last"],
                                    [[2.5, 0.2, 0]]))

        e = env(
            "p=plannerAStarGrid();g=p.GCost;h=p.HCost;"
            "tb=p.TieBreaker;ds=p.DiagonalSearch;"
            "[path,dbg]=plan(p,[1 1],[10 10]);"
            "cost=dbg.PathCost;first=path(1,:);"
            "last=path(end,:);"
            "[wpath,wdbg]=plan(p,[0.5 0.5],[9.5 9.5],"
            "'world');wlast=wpath(end,:);")
        self.assertEqual(e["g"], "Euclidean")
        self.assertEqual(e["h"], "Euclidean")
        self.assertEqual(e["tb"], "off")
        self.assertEqual(e["ds"], "on")
        self.assertAlmostEqual(e["cost"][0, 0],
                               9 * math.sqrt(2), places=9)
        self.assertTrue(np.allclose(e["first"], [[1, 1]]))
        self.assertTrue(np.allclose(e["last"], [[10, 10]]))
        self.assertTrue(np.allclose(e["wlast"],
                                    [[9.5, 9.5]]))

    def test_d1_controllers_prm_sensors(self):
        e = env(
            "pp=controllerPurePursuit();"
            "pp.Waypoints=[0 0;1 1];"
            "[v,k,la]=step(pp,[0 0 0]);"
            "inf=info(pp);lp=inf.LookaheadPoint;"
            "vel=pp.DesiredLinearVelocity;"
            "look=pp.LookaheadDistance;")
        self.assertTrue(np.allclose(
            e["la"], [[0.7071067811865476,
                       0.7071067811865476]], atol=1e-12))
        self.assertTrue(np.allclose(e["lp"], e["la"]))
        self.assertEqual(e["vel"][0, 0], 0.1)
        self.assertEqual(e["look"][0, 0], 1.0)

        e = env(
            "v=controllerVFH();"
            "s=step(v,10*ones(1,500),"
            "linspace(-pi,pi,500),0);"
            "ranges=10*ones(1,500);ranges(225:275)=1.0;"
            "v2=controllerVFH();"
            "s2=step(v2,ranges,linspace(-pi,pi,500),0);")
        self.assertLess(abs(e["s"][0, 0]), 0.1)
        self.assertGreater(abs(e["s2"][0, 0]), 0.1)

        e = env(
            "prm=mobileRobotPRM(binaryOccupancyMap(10,10),"
            "40);rng(7);path=findpath(prm,[1 1],[9 9]);"
            "first=path(1,:);last=path(end,:);"
            "n=size(path,1);")
        self.assertTrue(np.allclose(e["first"], [[1, 1]]))
        self.assertTrue(np.allclose(e["last"], [[9, 9]]))
        self.assertGreaterEqual(e["n"][0, 0], 2)

        e = env(
            "r=rangeSensor('Range',[0 5],"
            "'HorizontalAngle',[0 0],"
            "'HorizontalAngleResolution',0.1);"
            "m=binaryOccupancyMap(10,10);"
            "setOccupancy(m,[8 5.5],1);"
            "[ranges,angles]=step(r,[5 5.5 0],m);"
            "v=ranges(1);nr=r.NumReadings;"
            "lid=lidarSensor();mr_=lid.MaxRange;"
            "pos=lid.Position;")
        self.assertAlmostEqual(e["v"][0, 0], 2.25, places=9)
        self.assertEqual(e["nr"][0, 0], 1.0)
        self.assertEqual(e["mr_"][0, 0], 120.0)
        self.assertTrue(np.allclose(e["pos"],
                                    [[1.5, 0, 1.6]]))

    def test_d2_map_variants(self):
        e = env(
            "m=occupancyMap3D();r=m.Resolution;"
            "ft=m.FreeThreshold;ot=m.OccupiedThreshold;"
            "sat=m.ProbabilitySaturation;"
            "setOccupancy(m,[1 1 1],0.9);"
            "v=getOccupancy(m,[1 1 1]);"
            "c=checkOccupancy(m,[1 1 1]);"
            "u=getOccupancy(m,[9 9 9]);"
            "updateOccupancy(m,[1 1 1],0.7);"
            "v2=getOccupancy(m,[1 1 1]);"
            "inflate(m,1);"
            "near=getOccupancy(m,[2 1 1]);")
        self.assertEqual(e["r"][0, 0], 1.0)
        self.assertEqual(e["ft"][0, 0], 0.2)
        self.assertEqual(e["ot"][0, 0], 0.65)
        self.assertTrue(np.allclose(e["sat"],
                                    [[0.001, 0.999]]))
        self.assertAlmostEqual(e["v"][0, 0], 0.9)
        self.assertEqual(e["c"][0, 0], 1.0)
        self.assertAlmostEqual(e["u"][0, 0], 0.5)
        lo = math.log(0.9 / 0.1) + math.log(0.7 / 0.3)
        self.assertAlmostEqual(
            e["v2"][0, 0], 1 / (1 + math.exp(-lo)),
            places=9)
        self.assertGreater(e["near"][0, 0], 0.65)

        e = env(
            "sdm=signedDistanceMap([0 0 0 1;0 0 0 1;"
            "0 0 0 1]);d=distance(sdm,[1.5 1.5]);"
            "dall=distance(sdm);"
            "b=closestBoundary(sdm,[1.5 1.5]);"
            "g=gradient(sdm,[1.5 1.5]);"
            "sdm2=signedDistanceMap(10,10);"
            "gs=sdm2.GridSize;")
        self.assertAlmostEqual(e["d"][0, 0], 2.0, places=9)
        self.assertTrue(np.allclose(
            e["dall"], [[3, 2, 1, -1]] * 3))
        self.assertTrue(np.allclose(e["b"],
                                    [[[3.5, 1.5]]]))
        self.assertAlmostEqual(e["g"][0, 0, 0], -1.0,
                               places=9)
        self.assertTrue(np.allclose(e["gs"], [[10, 10]]))

        e = env(
            "l=mapLayer(zeros(5,10),'LayerName','dXY');"
            "vals=repmat(reshape([-50,100],[1 1 2]),5,10);"
            "l2=mapLayer(vals,'Resolution',1,"
            "'LayerName','v');"
            "setMapData(l2,[0 0],vals);"
            "got=getMapData(l2);"
            "ml=multiLayerMap({l,l2});n=ml.NumLayers;"
            "names=ml.LayerNames;"
            "d=getMapData(ml,'dXY');"
            "layer=getLayer(ml,'v');cl=class(layer);")
        self.assertEqual(e["n"][0, 0], 2.0)
        self.assertEqual(e["names"].data[0],
                         ["dXY", "v"])
        self.assertTrue(np.allclose(e["d"],
                                    np.zeros((5, 10))))
        self.assertEqual(e["cl"], "mapLayer")

    def test_d3_ray_and_update(self):
        e = env(
            "map=occupancyMap(10,10,20);"
            "pose=[5,5,0];ranges=3*ones(100,1);"
            "angles=linspace(-pi/2,pi/2,100);"
            "scan=lidarScan(ranges,angles');"
            "insertRay(map,pose,scan,20);"
            "v=getOccupancy(map,[8 5]);"
            "insertRay(map,pose,scan,20);"
            "v2=getOccupancy(map,[8 5]);")
        self.assertAlmostEqual(e["v"][0, 0], 0.7000,
                               places=9)
        self.assertAlmostEqual(e["v2"][0, 0], 0.8448,
                               places=4)

        e = env(
            "m=occupancyMap(10,10,10);"
            "x=[1.2;2.3;3.4;4.5;5.6];"
            "y=[5.0;4.0;3.0;2.0;1.0];"
            "updateOccupancy(m,[x y],[0.2;0.4;0.6;0.8;1]);"
            "v=getOccupancy(m,[1.2 5.0]);"
            "[ep,mid]=raycast(m,[1 1],[5 5]);"
            "[pts,hit]=rayIntersection(m,[5 5 0],0,3);"
            "scan=lidarScan(3*ones(50,1),"
            "linspace(-pi/2,pi/2,50)');"
            "built=buildMap({scan},[5 5 0],10,20);"
            "bv=getOccupancy(built,[8 5]);")
        self.assertAlmostEqual(e["v"][0, 0], 0.2, places=9)
        self.assertEqual(e["ep"].shape, (1, 2))
        self.assertGreater(len(e["mid"]), 0)
        self.assertEqual(e["hit"][0, 0], 0.0)
        self.assertGreater(e["bv"][0, 0], 0.65)

        e = env(
            "a=binaryOccupancyMap(10,10);"
            "b=binaryOccupancyMap(10,10);"
            "setOccupancy(b,[7.5 5.5],1);syncWith(a,b);"
            "v=getOccupancy(a,[7.5 5.5]);"
            "move(a,[5 0]);loc=a.GridLocationInWorld;"
            "v2=getOccupancy(a,[7.5 5.5]);")
        self.assertEqual(e["v"][0, 0], 1.0)
        self.assertTrue(np.allclose(e["loc"], [[5, 0]]))
        self.assertEqual(e["v2"][0, 0], 1.0)

    def test_d4_path_sampling_distance(self):
        e = env(
            "dubinsSpace=stateSpaceDubins("
            "[0 25;0 25;-pi pi]);"
            "pathobj=navPath(dubinsSpace);"
            "n0=pathobj.NumStates;"
            "mx=pathobj.MaxNumStates;"
            "sz=size(pathobj.States);"
            "append(pathobj,[8 10 pi/2;7 14 pi/4;"
            "10 17 pi/2;10 10 -pi]);"
            "n=pathobj.NumStates;"
            "interpolate(pathobj,7);n2=pathobj.NumStates;"
            "first=pathobj.States(1,:);"
            "last=pathobj.States(end,:);")
        self.assertEqual(e["n0"][0, 0], 0.0)
        self.assertTrue(math.isinf(e["mx"][0, 0]))
        self.assertTrue(np.allclose(e["sz"], [[0, 3]]))
        self.assertEqual(e["n"][0, 0], 4.0)
        self.assertEqual(e["n2"][0, 0], 7.0)
        self.assertTrue(np.allclose(
            e["first"], [[8, 10, math.pi / 2]]))
        self.assertTrue(np.allclose(
            e["last"], [[10, 10, -math.pi]]))

        e = env(
            "ss=stateSpaceSE3();nm=ss.Name;"
            "nv=ss.NumStateVariables;"
            "wxyz=ss.WeightXYZ;wq=ss.WeightQuaternion;"
            "b=ss.StateBounds;"
            "d=distance(ss,[0 0 0 1 0 0 0],[3 4 0 1 0 0 0]);"
            "m=interpolate(ss,[0 0 0 1 0 0 0],"
            "[2 0 0 0 1 0 0],0.5);"
            "rng(3);s=sampleUniform(stateSpaceSE2(),5);"
            "g=sampleGaussian(stateSpaceSE2(),[0 0 0],"
            "0.1,4);"
            "dse2=distance(stateSpaceSE2(),[0 0 0],"
            "[3 4 0]);")
        self.assertEqual(e["nm"], "SE3")
        self.assertEqual(e["nv"][0, 0], 7.0)
        self.assertEqual(e["wxyz"][0, 0], 1.0)
        self.assertEqual(e["wq"][0, 0], 0.1)
        self.assertTrue(np.allclose(
            e["b"][:3], [[-100, 100]] * 3))
        self.assertTrue(np.all(np.isinf(e["b"][3:])))
        self.assertAlmostEqual(e["d"][0, 0], 5.0, places=9)
        self.assertAlmostEqual(e["m"][0, 0], 1.0, places=9)
        self.assertAlmostEqual(
            float(np.linalg.norm(e["m"][0, 3:])), 1.0,
            places=9)
        self.assertEqual(e["s"].shape, (5, 3))
        self.assertEqual(e["g"].shape, (4, 3))
        self.assertAlmostEqual(e["dse2"][0, 0], 5.0,
                               places=9)

    def test_d5_curve_interpolate(self):
        e = env(
            "ss=stateSpaceDubins();"
            "s=interpolate(ss,[0 0 0],[2 0 pi],0.5);"
            "a=interpolate(ss,[0 0 0],[4 0 0],0.5);"
            "d=distance(ss,[0 0 0],[4 0 0]);"
            "rs=stateSpaceReedsShepp();"
            "r=interpolate(rs,[0 0 0],[-2 0 0],0.5);"
            "dr=distance(rs,[0 0 0],[-2 0 0]);")
        self.assertEqual(e["s"].shape, (1, 3))
        self.assertTrue(np.all(np.isfinite(e["s"])))
        self.assertTrue(np.allclose(e["a"], [[2, 0, 0]],
                                    atol=1e-9))
        self.assertAlmostEqual(e["d"][0, 0], 4.0, places=9)
        self.assertTrue(np.allclose(e["r"], [[-1, 0, 0]],
                                    atol=1e-9))
        self.assertAlmostEqual(e["dr"][0, 0], 2.0, places=9)

    def test_d6_default_ctor_and_resample(self):
        e = env(
            "m=binaryOccupancyMap();g=m.GridSize;"
            "r=m.Resolution;"
            "m2=occupancyMap(binaryOccupancyMap(10,10,2),5);"
            "g2=m2.GridSize;"
            "src=binaryOccupancyMap(10,10);"
            "setOccupancy(src,[5.5 5.5],1);"
            "up=occupancyMap(src,2);"
            "v=getOccupancy(up,[5.5 5.5]);"
            "occ=occupancyMap();go=occ.GridSize;")
        self.assertTrue(np.allclose(e["g"], [[10, 10]]))
        self.assertEqual(e["r"][0, 0], 1.0)
        self.assertTrue(np.allclose(e["g2"], [[50, 50]]))
        self.assertGreater(e["v"][0, 0], 0.65)
        self.assertTrue(np.allclose(e["go"], [[10, 10]]))

    def test_d7_handle_alias_and_class(self):
        e = env(
            "m=binaryOccupancyMap(10,10);m2=m;"
            "setOccupancy(m2,[5 5],1);"
            "v=getOccupancy(m,[5 5]);c=class(m);"
            "a=isa(m,'binaryOccupancyMap');"
            "b=isa(m,'occupancyMap');o=isobject(m);"
            "f=fieldnames(m);p=properties(m);"
            "c2=class(audioOscillator());"
            "cp=copy(m);setOccupancy(cp,[1 1],1);"
            "vorig=getOccupancy(m,[1 1]);")
        self.assertEqual(e["v"][0, 0], 1.0)
        self.assertEqual(e["c"], "binaryOccupancyMap")
        self.assertTrue(bool(e["a"][0, 0]))
        self.assertFalse(bool(e["b"][0, 0]))
        self.assertTrue(bool(e["o"][0, 0]))
        names = [row[0] for row in e["f"].data]
        self.assertNotIn("Grid538", names)
        self.assertNotIn("NavClass538", names)
        self.assertIn("Resolution", names)
        self.assertEqual(e["c2"], "audioOscillator")
        self.assertEqual(e["vorig"][0, 0], 0.0)

    def test_invalid_inputs(self):
        bad = [
            "plannerRRT(stateSpaceSE2(),42);",
            "validatorOccupancyMap(42);",
            "p=plannerAStarGrid();plan(p,[0 0],[5 5]);",
            "m=binaryOccupancyMap(5,5);"
            "updateOccupancy(m,[1 1],0.7);",
            "ss=stateSpaceDubins();"
            "interpolate(ss,[0 0 0],[1 1 0],1.5);",
            "p=navPath(stateSpaceSE2());"
            "append(p,[0 0]);",
            "stateSpaceSE3([0 1;0 1]);",
            "sampleUniform(42);",
            "occupancyMap3D(-1);",
            "signedDistanceMap([0 2;1 0]);",
            "insertRay(occupancyMap(5,5),[1 1 0],42,5);",
            "lid=lidarSensor();step(lid);",
        ]
        for src in bad:
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_existing_surfaces_unchanged(self):
        # step-538 anchors and Mapping distance delegation
        e = env(
            "p=0.5*ones(20,20);"
            "p(11:20,11:20)=0.75*ones(10,10);"
            "map=occupancyMap(p,10);"
            "v=getOccupancy(map,[1.5 1]);"
            "c=checkOccupancy(map,[5 5],'grid');"
            "ss=stateSpaceSE2();"
            "m=interpolate(ss,[2 10 -pi],[0 -2.5 -pi/4],"
            "0.5);")
        self.assertAlmostEqual(e["v"][0, 0], 0.75)
        self.assertEqual(e["c"][0, 0], -1.0)
        self.assertTrue(np.allclose(
            e["m"], [[1, 3.75, -1.9634954084936207]],
            atol=1e-9))


if __name__ == "__main__":
    unittest.main()
