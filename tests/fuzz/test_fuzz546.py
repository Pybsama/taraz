#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 546 lidar SLAM core (Lane 2).

The lidar SLAM core was absent: lidarSLAM, addScan,
scansAndPoses, poseGraph, addRelativePose,
addPointLandmark, nodeEstimates, edgeNodePairs,
edgeConstraints, findEdgeID, removeEdges,
edgeResidualErrors, optimizePoseGraph, matchScans,
matchScansGrid and transformScan (none a builtin at lane
start, 4,211 builtins, +16 from this lane; buildMap,
lidarScan, occupancyMap and edges already existed and are
not overridden; registration is the automatic ext_*.py
glob, mr.py untouched).  Contracts read from the official
MathWorks pages: lidarSLAM MapResolution 20 /
MaxLidarRange 8 by default and (mapResolution,
maxLidarRange[,maxNumScans]) construction; addScan with
optional relPoseEst, isAccepted / loopClosureInfo
(EdgeIDs, Edges, Scores) / optimInfo (IsPerformed,
IsAccepted, ResidualError, LoopClosureRemoved) outputs,
rejection below MovementThreshold (all accepted by
default); scansAndPoses scans plus n-by-3 poses with
optional nodeIDs; poseGraph NumNodes 1, NumEdges 0,
NumLoopClosureEdges 0, MaxNumEdges/MaxNumNodes options;
addRelativePose [x y theta] to the last pose node or
fromNodeID, five-argument loop-closure edge between
existing nodes, six-element compact information matrix
default [1 0 0 1 0 1], [nodePair,edgeID] output;
addPointLandmark [x y] with three-element information
default [1 1 0]; nodeEstimates / edgeNodePairs /
edgeConstraints n-by-3 / n-by-2 / n-by-3+n-by-6 (landmark
theta and info tail NaN); findEdgeID; removeEdges for
loop-closure, landmark and duplicate edges;
edgeResidualErrors; optimizePoseGraph solver
'builtin-trust-region' (default) or
'g2o-levenberg-marquardt', MaxIterations / MaxTime /
tolerances / VerboseOutput / LoopClosuresToIgnore /
FirstNodePose options, solutionInfo Iterations /
ResidualError / ExitFlag; matchScans InitialPose
[0 0 0], CellSize 1, MaxIterations 400, ScoreTolerance
1e-6, stats Score/Hessian; matchScansGrid InitialPose
[0 0 0], Resolution 20, MaxRange 8,
TranslationSearchRange [4 4], RotationSearchRange pi/4,
stats Score/Covariance; transformScan maps points by
R(theta)p+[x y], ranges/angles form included.
Documented anchors asserted verbatim: the nodeEstimates
example (poses [0 0 0; 1 1 1.5708; -1 3 2.6180;
-2.3660 2.6340 NaN]), lidarSLAM(10,19.2) with
LoopClosureThreshold 360 / LoopClosureSearchRadius 8,
the 5*ones(1,300) arc scan translated by [0.5 0.2 0]
and matched back, and scansAndPoses feeding the existing
buildMap.  Seeded fuzz (three seeds) against independent
references written separately here (SciPy least_squares
pose-graph optimisation, rigid-transform scan geometry):
all elements tied to the new names, so mismatches go
from the element count (absence) to 0.  Twelve
undocumented candidate names were rejected.  Deviations
D1-D8 are catalogued in fuzz546-fa.md; D1-D7 pinned as
expectedFailure (D1 and D4-D7 pins lifted at step 549;
D2 and D3 remain), D8 honest without a pin.
"""
import math
import unittest

import numpy as np
from scipy.optimize import least_squares

import mr

NAMES = ("lidarSLAM addScan scansAndPoses poseGraph "
         "addRelativePose addPointLandmark nodeEstimates "
         "edgeNodePairs edgeConstraints findEdgeID "
         "removeEdges edgeResidualErrors "
         "optimizePoseGraph matchScans matchScansGrid "
         "transformScan").split()
REJECTED = ("lidarSLAMObject poseGraph2D addPoseNode "
            "getNodeEstimates getEdgeConstraints "
            "optimizeGraph removeLoopClosure "
            "addLoopClosureEdge matchScan "
            "transformLidarScan scansAndPose "
            "buildOccupancyGrid").split()


def env(src):
    return mr.run_source(src).env


def lit(x):
    x = np.atleast_2d(np.asarray(x, dtype=float))
    return "[" + ";".join(
        " ".join(repr(float(v)) for v in row)
        for row in x) + "]"


# ---- independent reference (SE(2), SciPy least squares) ----
def wrap(th):
    return (th + math.pi) % (2 * math.pi) - math.pi


def compose(p, q):
    c, s = math.cos(p[2]), math.sin(p[2])
    return np.array([p[0] + c * q[0] - s * q[1],
                     p[1] + s * q[0] + c * q[1],
                     wrap(p[2] + q[2])])


def relative(p, q):
    d = q[:2] - p[:2]
    c, s = math.cos(p[2]), math.sin(p[2])
    return np.array([c * d[0] + s * d[1],
                     -s * d[0] + c * d[1],
                     wrap(q[2] - p[2])])


def omega_of(info, landmark):
    if landmark:
        return np.array([[info[0], info[2]],
                         [info[2], info[1]]])
    return np.array([[info[0], info[1], info[2]],
                     [info[1], info[3], info[4]],
                     [info[2], info[4], info[5]]])


def ref_residuals(poses, edges):
    out = []
    for frm, to, meas, info, landmark in edges:
        p, q = poses[frm - 1], poses[to - 1]
        if landmark:
            d = q[:2] - p[:2]
            c, s = math.cos(p[2]), math.sin(p[2])
            pred = np.array([c * d[0] + s * d[1],
                             -s * d[0] + c * d[1]])
            e = pred - meas[:2]
        else:
            e = relative(p, q) - meas
            e[2] = wrap(e[2])
        out.append(float(e @ omega_of(info, landmark) @ e))
    return np.array(out)


def ref_optimize(poses, edges, landmarks):
    poses = [np.array(p, dtype=float) for p in poses]
    var = [(i, 2 if landmarks[i] else 3)
           for i in range(1, len(poses))]
    if not var:
        return poses, float(np.sum(
            ref_residuals(poses, edges)))

    def unpack(x):
        out = [np.array(p, dtype=float) for p in poses]
        k = 0
        for i, s in var:
            out[i][:s] = x[k:k + s]
            k += s
        return out

    def fun(x):
        ps = unpack(x)
        rows = []
        for frm, to, meas, info, landmark in edges:
            p, q = ps[frm - 1], ps[to - 1]
            if landmark:
                d = q[:2] - p[:2]
                c, s = math.cos(p[2]), math.sin(p[2])
                e = np.array([c * d[0] + s * d[1],
                              -s * d[0] + c * d[1]]) \
                    - meas[:2]
            else:
                e = relative(p, q) - meas
                e[2] = wrap(e[2])
            rows.append(np.linalg.cholesky(
                omega_of(info, landmark)).T @ e)
        return np.concatenate(rows)

    x0 = np.concatenate([poses[i][:s] for i, s in var])
    sol = least_squares(fun, x0, xtol=1e-14, ftol=1e-14,
                        gtol=1e-14, max_nfev=2000)
    return unpack(sol.x), float(sol.fun @ sol.fun)


def scan_src(pts):
    ranges = np.hypot(pts[:, 0], pts[:, 1])
    angles = np.arctan2(pts[:, 1], pts[:, 0])
    return (f"lidarScan({lit(ranges)},{lit(angles)})")


class TestLidarSlam546(unittest.TestCase):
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
            # official nodeEstimates example, verbatim
            "pg=poseGraph();"
            "nn0=pg.NumNodes;ne0=pg.NumEdges;"
            "nlc0=pg.NumLoopClosureEdges;"
            "addRelativePose(pg,[1 1 pi/2]);"
            "addRelativePose(pg,[2 2 pi/3]);"
            "addPointLandmark(pg,[1 1]);"
            "poses=nodeEstimates(pg);"
            "pairs=edgeNodePairs(pg);"
            "[meas,info]=edgeConstraints(pg);"
            "lmids=pg.LandmarkNodeIDs;"
            "fid=findEdgeID(pg,[2 3]);"
            # official lidarSLAM example parameters
            "maxRange=19.2;resolution=10;"
            "slamObj=lidarSLAM(resolution,maxRange);"
            "slamObj.LoopClosureThreshold=360;"
            "slamObj.LoopClosureSearchRadius=8;"
            "mapres=slamObj.MapResolution;"
            "maxrng=slamObj.MaxLidarRange;"
            "thr=slamObj.LoopClosureThreshold;"
            "rad=slamObj.LoopClosureSearchRadius;"
            "defSlam=lidarSLAM();"
            "defres=defSlam.MapResolution;"
            "defrng=defSlam.MaxLidarRange;"
            # official arc scan example
            "refRanges=5*ones(1,300);"
            "refAngles=linspace(-pi/2,pi/2,300);"
            "refScan=lidarScan(refRanges,refAngles);"
            "currScan=transformScan(refScan,[0.5 0.2 0]);"
            "[pose,stats]=matchScans(currScan,refScan);"
            "score=stats.Score;hess=stats.Hessian;"
            "[gpose,gstats]=matchScansGrid(currScan,"
            "refScan,'InitialPose',[-0.5 -0.2 0],"
            "'TranslationSearchRange',[0.2 0.2],"
            "'RotationSearchRange',0.1);"
            "gscore=gstats.Score;gcov=gstats.Covariance;"
            "[tr,ta]=transformScan([5 5],[0 pi/2],"
            "[1 0 0]);")
        self.assertEqual(e["nn0"][0, 0], 1.0)
        self.assertEqual(e["ne0"][0, 0], 0.0)
        self.assertEqual(e["nlc0"][0, 0], 0.0)
        want = np.array([
            [0, 0, 0],
            [1.0, 1.0, 1.5708],
            [-1.0, 3.0, 2.6180],
            [-2.3660, 2.6340, np.nan]])
        self.assertTrue(np.allclose(
            e["poses"], want, atol=5e-5, equal_nan=True))
        self.assertTrue(np.allclose(
            e["pairs"], [[1, 2], [2, 3], [3, 4]]))
        self.assertTrue(np.allclose(
            e["info"][:2],
            [[1, 0, 0, 1, 0, 1]] * 2))
        self.assertTrue(np.allclose(
            e["info"][2, :3], [1, 1, 0]))
        self.assertTrue(np.all(np.isnan(e["info"][2, 3:])))
        self.assertTrue(np.isnan(e["meas"][2, 2]))
        self.assertTrue(np.allclose(e["lmids"], [[4]]))
        self.assertTrue(np.allclose(e["fid"], [[2]]))
        self.assertEqual(e["mapres"][0, 0], 10.0)
        self.assertEqual(e["maxrng"][0, 0], 19.2)
        self.assertEqual(e["thr"][0, 0], 360.0)
        self.assertEqual(e["rad"][0, 0], 8.0)
        self.assertEqual(e["defres"][0, 0], 20.0)
        self.assertEqual(e["defrng"][0, 0], 8.0)
        # arc match recovers the offset approximately
        self.assertTrue(np.allclose(
            e["pose"], [[-0.5, -0.2, 0]], atol=0.04))
        self.assertGreater(e["score"][0, 0], 0)
        self.assertEqual(e["hess"].shape, (3, 3))
        self.assertTrue(np.allclose(
            e["gpose"], [[-0.5, -0.2, 0]], atol=0.08))
        self.assertGreater(e["gscore"][0, 0], 0)
        self.assertEqual(e["gcov"].shape, (3, 3))
        # ranges/angles transform: (5,0)->(6,0),
        # (0,5)->(1,5)
        self.assertTrue(np.allclose(
            e["tr"], [[6.0, math.hypot(1, 5)]]))
        self.assertTrue(np.allclose(
            e["ta"], [[0.0, math.atan2(5, 1)]]))

    def test_square_loop_optimize_anchor(self):
        # Square loop with a 0.8 closing edge; published
        # optimised nodes for this graph (MathWorks
        # Answers poseGraph example) to four decimals.
        e = env(
            "pg=poseGraph();"
            "addRelativePose(pg,[1 0 pi/2]);"
            "addRelativePose(pg,[1 0 pi/2]);"
            "addRelativePose(pg,[1 0 pi/2]);"
            "[pair,eid]=addRelativePose(pg,[0.8 0 pi/2],"
            "[],4,1);"
            "old=nodeEstimates(pg);"
            "nlc=pg.NumLoopClosureEdges;"
            "lcids=pg.LoopClosureEdgeIDs;"
            "[upd,info]=optimizePoseGraph(pg);"
            "new=nodeEstimates(upd);"
            "resid=info.ResidualError;"
            "iters=info.Iterations;flag=info.ExitFlag;"
            "removeEdges(pg,eid);"
            "after=pg.NumEdges;")
        self.assertTrue(np.allclose(e["pair"], [[4, 1]]))
        self.assertTrue(np.allclose(e["eid"], [[4]]))
        self.assertTrue(np.allclose(e["old"][:2],
                                    [[0, 0, 0],
                                     [1, 0, math.pi / 2]]))
        self.assertEqual(e["nlc"][0, 0], 1.0)
        self.assertTrue(np.allclose(e["lcids"], [[4]]))
        self.assertTrue(np.allclose(e["new"], [
            [0, 0, 0],
            [1.0008, -0.0400, 1.5908],
            [0.9816, 0.9198, -3.1016],
            [-0.0168, 0.8398, -1.5509]], atol=5e-4))
        self.assertGreater(e["resid"][0, 0], 0)
        self.assertGreaterEqual(e["iters"][0, 0], 1)
        self.assertEqual(e["flag"][0, 0], 1.0)
        self.assertEqual(e["after"][0, 0], 3.0)

    def test_slam_buildmap_integration(self):
        # scansAndPoses feeds the existing buildMap, as in
        # the official example.
        rng = np.random.default_rng(7)
        world = rng.uniform(-4, 4, (90, 2))
        world = world[np.hypot(world[:, 0],
                               world[:, 1]) > 1.0]
        poses_true = [np.array([0.0, 0.0, 0.0]),
                      np.array([0.6, 0.1, 0.1]),
                      np.array([1.1, 0.4, 0.2])]
        src = ("slamObj=lidarSLAM(10,19.2);"
               "slamObj.LoopClosureThreshold=360;"
               "slamObj.LoopClosureSearchRadius=8;")
        prev = None
        for pose in poses_true:
            c, s = math.cos(pose[2]), math.sin(pose[2])
            rot = np.array([[c, s], [-s, c]])
            pts = (world - pose[:2]) @ rot.T
            rel = np.zeros(3) if prev is None \
                else relative(prev, pose)
            src += (f"scan={scan_src(pts)};"
                    f"ok=addScan(slamObj,scan,"
                    f"{lit(rel)});")
            prev = pose
        src += ("[scans,poses]=scansAndPoses(slamObj);"
                "occMap=buildMap(scans,poses,10,19.2);"
                "grid=occupancyMatrix(occMap);"
                "nscans=numel(scans);"
                "pg=slamObj.PoseGraph;nn=pg.NumNodes;")
        e = env(src)
        self.assertEqual(e["nscans"][0, 0], 3.0)
        self.assertEqual(e["nn"][0, 0], 3.0)
        self.assertTrue(np.allclose(
            e["poses"], poses_true, atol=1e-6))
        self.assertGreater(e["grid"].size, 0)
        self.assertGreater(np.max(e["grid"]), 0.5)

    def test_invalid_inputs_error(self):
        for src in (
                "pg=poseGraph('MaxNumNodes',0);",
                "pg=poseGraph();addRelativePose(pg,[1 0]);",
                "pg=poseGraph();"
                "addRelativePose(pg,[1 0 0],[1 0 0]);",
                "pg=poseGraph();"
                "addRelativePose(pg,[1 0 0],[],9);",
                "pg=poseGraph();"
                "addRelativePose(pg,[1 0 0],[],1,1);",
                "pg=poseGraph();addPointLandmark(pg,[1]);",
                "pg=poseGraph();"
                "addPointLandmark(pg,[1 1],[1 0]);",
                "pg=poseGraph();poses=nodeEstimates(pg,9);",
                "pg=poseGraph();pairs=edgeNodePairs(pg,1);",
                "pg=poseGraph();"
                "addRelativePose(pg,[1 0 0]);"
                "removeEdges(pg,1);",
                "pg=poseGraph();removeEdges(pg,9);",
                "pg=poseGraph();"
                "upd=optimizePoseGraph(pg,'bogus');",
                "pg=poseGraph();"
                "upd=optimizePoseGraph(pg,"
                "'MaxIterations',0);",
                "slamObj=lidarSLAM(0,8);",
                "slamObj=lidarSLAM(20,-8);",
                "slamObj=lidarSLAM(20);",
                "slamObj=lidarSLAM(20,8);"
                "ok=addScan(slamObj,[1 2]);",
                "ref=lidarScan([5 5],[0 0.1]);"
                "pose=matchScans(ref,[1 2]);",
                "ref=lidarScan([5 5],[0 0.1]);"
                "pose=matchScansGrid(ref,ref,"
                "'Resolution',0);",
                "ref=lidarScan([5 5],[0 0.1]);"
                "moved=transformScan(ref,[1 0]);",
                "ref=lidarScan([5 5],[0 0.1]);"
                "pose=matchScans(ref,ref,'Bogus',1);",
        ):
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_seeded_fuzz(self):
        cases = elements = mismatches = 0

        def count(got, want, tol=1e-8):
            nonlocal elements, mismatches
            got = np.asarray(got, dtype=float)
            want = np.asarray(want, dtype=float)
            elements += want.size
            ok = np.isclose(got, want, rtol=tol, atol=tol,
                            equal_nan=True)
            mismatches += int(np.sum(~ok))

        def count_pose(got, want, tol=1e-6):
            got = np.array(got, dtype=float)
            want = np.array(want, dtype=float)
            if got.shape == want.shape and got.shape[1] == 3:
                got = got.copy()
                got[:, 2] = want[:, 2] + np.array(
                    [wrap(g - w) for g, w in
                     zip(got[:, 2], want[:, 2])])
            count(got, want, tol=tol)

        for seed in (546546, 2718, 42):
            rng = np.random.default_rng(seed)

            # --- random pose graphs + optimisation ---
            for trial in range(30):
                n = int(rng.integers(3, 8))
                poses = [np.zeros(3)]
                landmarks = [False]
                edges = []
                src = "pg=poseGraph();"
                for i in range(2, n + 1):
                    meas = np.array([
                        rng.uniform(-1.5, 1.5),
                        rng.uniform(-1.5, 1.5),
                        rng.uniform(-1.2, 1.2)])
                    a = rng.normal(size=(3, 3)) * 0.4
                    omega = a @ a.T + np.eye(3)
                    info = np.array([omega[0, 0], omega[0, 1],
                                     omega[0, 2], omega[1, 1],
                                     omega[1, 2], omega[2, 2]])
                    src += (f"addRelativePose(pg,{lit(meas)},"
                            f"{lit(info)});")
                    poses.append(compose(poses[-1], meas))
                    landmarks.append(False)
                    edges.append((i - 1, i, meas, info,
                                  False))
                # loop closures with perturbed truth
                for _ in range(int(rng.integers(1, 4))):
                    frm = int(rng.integers(1, n))
                    to = int(rng.integers(frm + 2, n + 1)) \
                        if frm + 2 <= n else n
                    if to - frm < 2:
                        continue
                    meas = relative(poses[frm - 1],
                                    poses[to - 1]) \
                        + rng.normal(scale=0.05, size=3)
                    info = np.array([2., 0., 0., 2., 0., 1.])
                    src += (f"addRelativePose(pg,{lit(meas)},"
                            f"{lit(info)},{frm},{to});")
                    edges.append((frm, to, meas, info,
                                  False))
                # landmarks
                for _ in range(int(rng.integers(0, 3))):
                    frm = int(rng.integers(1, n + 1))
                    meas2 = rng.uniform(-2, 2, 2)
                    info3 = np.array([1.5, 0.8, 0.1])
                    src += (f"addPointLandmark(pg,"
                            f"{lit(meas2)},{lit(info3)},"
                            f"{frm});")
                    c, s = math.cos(poses[frm - 1][2]), \
                        math.sin(poses[frm - 1][2])
                    xy = poses[frm - 1][:2] + np.array(
                        [c * meas2[0] - s * meas2[1],
                         s * meas2[0] + c * meas2[1]])
                    poses.append(np.array(
                        [xy[0], xy[1], np.nan]))
                    landmarks.append(True)
                    edges.append((frm, len(poses),
                                  np.array([meas2[0],
                                            meas2[1],
                                            np.nan]),
                                  info3, True))
                src += ("poses=nodeEstimates(pg);"
                        "pairs=edgeNodePairs(pg);"
                        "[meas,info]=edgeConstraints(pg);"
                        "res=edgeResidualErrors(pg);"
                        "nn=pg.NumNodes;ne=pg.NumEdges;"
                        "nlc=pg.NumLoopClosureEdges;"
                        "[upd,sinfo]=optimizePoseGraph(pg);"
                        "newposes=nodeEstimates(upd);"
                        "resid=sinfo.ResidualError;")
                e = env(src)
                cases += 1
                count_pose(e["poses"], np.array(poses))
                count(e["pairs"],
                      [[a, b] for a, b, *_ in edges])
                count(e["meas"],
                      [m for _, _, m, _, _ in edges])
                want_info = []
                for _, _, _, info, lm in edges:
                    want_info.append(
                        np.array([info[0], info[1], info[2],
                                  np.nan, np.nan, np.nan])
                        if lm else info)
                count(e["info"], want_info)
                count(e["res"],
                      [ref_residuals(poses, edges)])
                count(e["nn"], [[len(poses)]])
                count(e["ne"], [[len(edges)]])
                loops = sum(1 for a, b, _, _, lm in edges
                            if not lm and abs(b - a) > 1)
                count(e["nlc"], [[loops]])
                want_poses, want_resid = ref_optimize(
                    poses, edges, landmarks)
                count_pose(e["newposes"],
                           np.array(want_poses), tol=1e-5)
                count(e["resid"], [[want_resid]], tol=1e-5)

            # --- scan matching against rigid truth ---
            for trial in range(30):
                m = int(rng.integers(50, 110))
                ang = rng.uniform(-math.pi, math.pi, m)
                rad = rng.uniform(1.5, 6.0, m)
                world = np.column_stack(
                    [rad * np.cos(ang), rad * np.sin(ang)])
                pose_true = np.array([
                    rng.uniform(-0.8, 0.8),
                    rng.uniform(-0.8, 0.8),
                    rng.uniform(-0.5, 0.5)])
                c, s = math.cos(pose_true[2]), \
                    math.sin(pose_true[2])
                rot = np.array([[c, s], [-s, c]])
                curr_pts = (world - pose_true[:2]) @ rot.T
                init = pose_true + rng.normal(
                    scale=0.03, size=3)
                src = (f"ref={scan_src(world)};"
                       f"curr={scan_src(curr_pts)};"
                       f"[pose,stats]=matchScans(curr,ref,"
                       f"'InitialPose',{lit(init)});"
                       "score=stats.Score;"
                       f"[gpose,gstats]=matchScansGrid("
                       f"curr,ref,'InitialPose',"
                       f"{lit(pose_true)},"
                       "'TranslationSearchRange',"
                       "[0.15 0.15],"
                       "'RotationSearchRange',0.08);"
                       "gscore=gstats.Score;"
                       f"moved=transformScan(curr,"
                       f"{lit(pose_true)});"
                       "cart=moved.Cartesian;"
                       "[tr,ta]=transformScan("
                       "curr.Ranges,curr.Angles,"
                       f"{lit(pose_true)});")
                e = env(src)
                cases += 1
                count_pose(e["pose"], [pose_true], tol=1e-6)
                elements += 1
                if not e["score"][0, 0] > 0:
                    mismatches += 1
                count_pose(e["gpose"], [pose_true], tol=0.09)
                elements += 1
                if not e["gscore"][0, 0] > 0:
                    mismatches += 1
                count(e["cart"], world, tol=1e-9)
                count(e["tr"].ravel(),
                      np.hypot(world[:, 0], world[:, 1]),
                      tol=1e-9)
                count(e["ta"].ravel(),
                      np.arctan2(world[:, 1], world[:, 0]),
                      tol=1e-9)

            # --- lidarSLAM trajectory + loop closure ---
            for trial in range(20):
                m = 90
                ang = rng.uniform(-math.pi, math.pi, m)
                rad = rng.uniform(1.5, 6.0, m)
                world = np.column_stack(
                    [rad * np.cos(ang), rad * np.sin(ang)])
                step = rng.uniform(0.7, 1.1)
                poses_true = [
                    np.array([0.0, 0.0, 0.0]),
                    np.array([step, 0.0, 0.1]),
                    np.array([step, step, 0.2]),
                    np.array([0.0, step, 0.1]),
                    np.array([0.15, 0.1, 0.05])]
                src = ("slamObj=lidarSLAM(20,8);"
                       "slamObj.LoopClosureThreshold=10;"
                       "slamObj.LoopClosureSearchRadius="
                       "0.5;")
                prev = None
                for k, pose in enumerate(poses_true):
                    c, s = math.cos(pose[2]), \
                        math.sin(pose[2])
                    rot = np.array([[c, s], [-s, c]])
                    pts = (world - pose[:2]) @ rot.T
                    rel = np.zeros(3) if prev is None \
                        else relative(prev, pose)
                    src += (f"scan={scan_src(pts)};"
                            f"[ok{k},lc{k},oi{k}]="
                            f"addScan(slamObj,scan,"
                            f"{lit(rel)});")
                    prev = pose
                src += ("[scans,poses]=scansAndPoses("
                        "slamObj);"
                        "pg=slamObj.PoseGraph;"
                        "nn=pg.NumNodes;ne=pg.NumEdges;"
                        "nlc=pg.NumLoopClosureEdges;"
                        "lcids=pg.LoopClosureEdgeIDs;"
                        "performed=oi4.IsPerformed;"
                        "lcscores=lc4.Scores;")
                e = env(src)
                cases += 1
                for k in range(5):
                    count(e[f"ok{k}"].astype(float), [[1.0]])
                count_pose(e["poses"],
                           np.array(poses_true), tol=1e-5)
                count(e["nn"], [[5]])
                count(e["ne"], [[5]])
                count(e["nlc"], [[1]])
                count(e["lcids"], [[5]])
                count(e["performed"].astype(float), [[1.0]])
                elements += 1
                if not (e["lcscores"].size == 1
                        and e["lcscores"][0, 0] > 10):
                    mismatches += 1

            # --- invalid inputs, 40 cases ---
            invalid = []
            for i in range(10):
                invalid.append(
                    f"pg=poseGraph();"
                    f"addRelativePose(pg,[{i} 0]);")
                invalid.append(
                    "pg=poseGraph();"
                    f"addRelativePose(pg,[1 0 0],[],{i+3});")
                invalid.append(
                    f"slamObj=lidarSLAM({i},8);"
                    if i == 0 else
                    f"slamObj=lidarSLAM(20,{-i});")
                invalid.append(
                    "ref=lidarScan([5 5],[0 0.1]);"
                    f"pose=matchScansGrid(ref,ref,"
                    f"'Resolution',{-i});")
            for src in invalid:
                cases += 1
                elements += 1
                try:
                    env(src)
                    mismatches += 1
                except Exception:
                    pass

        print(f"fuzz546 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(cases, 3 * (30 + 30 + 20 + 40))
        self.assertEqual(elements, ELEMENTS)
        self.assertEqual(mismatches, 0)

    def test_d1_3d_trim_lidarscanmap(self):
        names = ("poseGraph3D trimLoopClosures "
                 "poseGraphSolverOptions lidarscanmap "
                 "detectLoopClosure addLoopClosure "
                 "deleteLoopClosure addLandmarkPose").split()
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(names))
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(names))],
            [5] * len(names))

    @unittest.expectedFailure
    def test_d2_bare_constructors(self):
        e = env("pg=poseGraph;n=pg.NumNodes;"
                "slamObj=lidarSLAM;"
                "r=slamObj.MapResolution;")
        self.assertEqual(e["n"][0, 0], 1.0)
        self.assertEqual(e["r"][0, 0], 20.0)

    @unittest.expectedFailure
    def test_d3_method_syntax(self):
        e = env("pg=poseGraph();"
                "pg.addRelativePose([1 0 0]);"
                "n=pg.NumNodes;")
        self.assertEqual(e["n"][0, 0], 2.0)

    def test_d4_copy_and_show(self):
        e = env(
            "pg=poseGraph();addRelativePose(pg,[1 0 0]);"
            "pg2=copy(pg);addRelativePose(pg2,[1 0 0]);"
            "n=pg.NumNodes;")
        self.assertEqual(e["n"][0, 0], 2.0)

    def test_d5_phase_correlation(self):
        e = env(
            "slamObj=lidarSLAM(20,8);"
            "slamObj.ScanRegistrationMethod="
            "'PhaseCorrelation';"
            "scan=lidarScan([5 5 5],[-0.1 0 0.1]);"
            "ok1=addScan(slamObj,scan);"
            "ok2=addScan(slamObj,scan,[0.1 0 0]);")
        self.assertTrue(bool(e["ok2"][0, 0]))

    def test_d6_old_names_nodes_edges(self):
        e = env("pg=poseGraph();"
                "addRelativePose(pg,[1 0 0]);"
                "nd=nodes(pg);ed=edges(pg);")
        self.assertEqual(e["nd"].shape, (2, 3))
        self.assertEqual(e["ed"].shape, (1, 2))

    def test_d7_handle_alias_and_class(self):
        e = env(
            "pg=poseGraph();pg2=pg;"
            "addRelativePose(pg2,[1 0 0]);"
            "n=pg.NumNodes;c=class(pg);")
        self.assertEqual(e["n"][0, 0], 2.0)
        self.assertEqual(e["c"], "poseGraph")


ELEMENTS = 42790

if __name__ == "__main__":
    unittest.main()
