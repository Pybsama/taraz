#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 469 (Lane 1): closing D1-D6 of the Lidar /
point-cloud family catalogued in fuzz466-fa.md.

Witness: fuzz_466.py rerun stays 0/14,322 mismatches and
test_fuzz466.py passes 10/10 with the D1-D6 expectedFailures
removed.  All 15 catalogued neighbours are documented
MathWorks functions and were built, plus documented getblock;
organizePointCloud, lidarPointCloud and pcFitPlane stay
rejected (exist 0).  Numeric witnesses below use generating
geometry (known rotation/translation, cuboid, ground plane)
and documented lidarParameters example values
(HorizontalAngResolution 360/512, gradient-example FoV).
"""
import math
import os
import tempfile
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=float)


def lit(a):
    a = np.asarray(a, dtype=float)
    return "[" + ";".join(" ".join("%.17g" % x for x in row)
                          for row in a) + "]"


def lit3(a):
    a = np.asarray(a, dtype=float)
    return "cat(3," + ",".join(lit(a[:, :, k])
                               for k in range(3)) + ")"


NEW = ("pcshow pcregistericp pcregisterndt pcregistercpd "
       "pcorganize lidarParameters pc2scan pcfitcuboid "
       "segmentGroundFromLidarData pccat pcalign pcmedian "
       "pcbin blockedPointCloud lidarScan getblock").split()

GRID = ("pc=pointCloud([0 0 2;1 0 2;0 1 2;1 1 2;2 0 2;0 2 2;"
        "2 2 2;1 2 2;2 1 2]);")


class TestCompat469(unittest.TestCase):
    def test_exist_new_and_rejected(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NEW))
        src += ("x=exist('organizePointCloud');"
                "y=exist('lidarPointCloud');"
                "z=exist('pcFitPlane');")
        e = env(src)
        self.assertEqual([e[f"a{i}"][0, 0] for i in range(len(NEW))],
                         [5] * len(NEW))
        self.assertEqual([e[k][0, 0] for k in "xyz"], [0, 0, 0])

    def test_d1_method_and_class_dispatch(self):
        e = env(GRID + "c=class(pc);i=isa(pc,'pointCloud');"
                       "j=isa(pc,'struct');"
                       "q=pc.select([1 9]);o=q.Location;"
                       "idx=pc.findPointsInROI([0 1 0 1 0 3]);"
                       "[r,keep]=pc.removeInvalidPoints();"
                       "s=struct('a',1);d=class(s);"
                       "f=trackingKF;fc=class(f);")
        self.assertEqual(e["c"], "pointCloud")
        self.assertTrue(bool(arr(e, "i")[0, 0]))
        self.assertFalse(bool(arr(e, "j")[0, 0]))
        np.testing.assert_allclose(arr(e, "o"),
                                   [[0, 0, 2], [2, 1, 2]])
        np.testing.assert_array_equal(arr(e, "idx").ravel(),
                                      [1, 2, 3, 4])
        self.assertEqual(len(arr(e, "keep")), 9)
        self.assertEqual(e["d"], "struct")
        self.assertEqual(e["fc"], "trackingKF")

    def test_d2_organized_and_params(self):
        org = np.zeros((2, 3, 3))
        org[:, :, 0] = [[0, 1, 2], [3, 4, 5]]
        org[0, 1] = np.nan
        e = env(f"pc=pointCloud({lit3(org)});o=pc.IsOrganized;"
                "s=size(pc.Location);c=pc.Count;"
                "[q,keep]=removeInvalidPoints(pc);"
                "qo=q.IsOrganized;qc=q.Count;"
                "f=select(pc,[1 6],'OutputSize','full');"
                "fo=f.Location;")
        self.assertTrue(bool(arr(e, "o")[0, 0]))
        np.testing.assert_array_equal(arr(e, "s"), [[2, 3, 3]])
        self.assertEqual(arr(e, "c")[0, 0], 6)
        self.assertFalse(bool(arr(e, "qo")[0, 0]))
        self.assertEqual(arr(e, "qc")[0, 0], 5)
        fo = arr(e, "fo")
        self.assertEqual(fo[0, 0, 0], 0)
        self.assertEqual(fo[1, 2, 0], 5)
        self.assertTrue(np.isnan(fo[0, 1, 0]))
        # documented lidarParameters examples
        e = env("p=lidarParameters(32,[2 -24.69],512);"
                "hr=p.HorizontalResolution;"
                "har=p.HorizontalAngResolution;"
                "hba=p.HorizontalBeamAngles;"
                "q=lidarParameters([15 3 1.5 0.8333 0.1667 -0.5 "
                "-1.1667 -1.8333 -2.5 -3.1667 -3.8333 -4.5 -5.1667 "
                "-5.8333 -9 -13],512);"
                "vr=q.VerticalResolution;vf=q.VerticalFoV;"
                "c=class(p);")
        self.assertEqual(arr(e, "hr")[0, 0], 512)
        self.assertAlmostEqual(arr(e, "har")[0, 0], 360 / 512)
        self.assertAlmostEqual(arr(e, "hba").ravel()[1], 360 / 512)
        self.assertEqual(arr(e, "vr")[0, 0], 16)
        np.testing.assert_allclose(arr(e, "vf"), [[15, -13]])
        self.assertEqual(e["c"], "lidarParameters")
        # pcorganize: azimuth 0 -> col 1, azimuth 90 -> col 7
        # (clockwise sweep from 0, 8 columns of 45 degrees)
        e = env("pc=pointCloud([10 0 0;0 10 0]);"
                "q=pcorganize(pc,lidarParameters(2,[10 -10],8));"
                "o=q.Location;g=q.IsOrganized;c=q.Count;")
        self.assertTrue(bool(arr(e, "g")[0, 0]))
        self.assertEqual(arr(e, "c")[0, 0], 16)
        np.testing.assert_allclose(arr(e, "o")[0, 0], [10, 0, 0])
        np.testing.assert_allclose(arr(e, "o")[0, 6], [0, 10, 0])

    def test_d3_rng_stream_and_nonuniform(self):
        e = env("rng(42);pc=pointCloud(rand(40,3));"
                "a=pcdownsample(pc,'random',0.5);x=a.Location;"
                "b=pcdownsample(pc,'random',0.5);y=b.Location;")
        self.assertFalse(np.array_equal(arr(e, "x"), arr(e, "y")))
        e2 = env("rng(42);pc=pointCloud(rand(40,3));"
                 "a=pcdownsample(pc,'random',0.5);x=a.Location;")
        np.testing.assert_array_equal(arr(e, "x"), arr(e2, "x"))
        e = env("rng(7);pc=pointCloud(rand(200,3));"
                "q=pcdownsample(pc,'nonuniformGridSample',25);"
                "c=q.Count;o=q.Location;lo=pc.Location;")
        self.assertLessEqual(arr(e, "c")[0, 0], 25)
        for p in arr(e, "o"):
            self.assertTrue(np.any(
                np.all(np.isclose(arr(e, "lo"), p), axis=1)))

    def test_d4_registration_known_transform(self):
        rng = np.random.default_rng(1)
        pts = rng.normal(scale=2, size=(60, 3))
        th = math.radians(10)
        R = np.array([[math.cos(th), -math.sin(th), 0],
                      [math.sin(th), math.cos(th), 0], [0, 0, 1]])
        mov = pts @ R.T + np.array([1.0, -2, 0.5])
        base = (f"mov=pointCloud({lit(mov)});"
                f"fix=pointCloud({lit(pts)});")
        for call in ("pcregistericp(mov,fix)",
                     "pcregistericp(mov,fix,'Metric','pointToPoint')",
                     "pcregistercpd(mov,fix)"):
            e = env(base + f"[tf,reg,rmse]={call};o=reg.Location;")
            self.assertLess(arr(e, "rmse")[0, 0], 1e-9, call)
            self.assertLess(np.abs(arr(e, "o") - pts).max(), 1e-9,
                            call)
        grid = np.array([[x, y, z] for x in np.arange(0, 4, 0.5)
                         for y in np.arange(0, 4, 0.5)
                         for z in np.arange(0, 2, 0.5)], float)
        grid = grid + rng.normal(scale=0.05, size=grid.shape)
        e = env(f"mov=pointCloud({lit(grid + [0.3, -0.2, 0.1])});"
                f"fix=pointCloud({lit(grid)});"
                "[tf,reg,rmse]=pcregisterndt(mov,fix,1.5);"
                "tr=tf.Translation;")
        np.testing.assert_allclose(arr(e, "tr"),
                                   [[-0.3, 0.2, -0.1]], atol=0.01)

    def test_d4_scan_cuboid_ground(self):
        e = env("s=lidarScan([1 2],[0 pi/2]);c=s.Cartesian;"
                "cl=class(s);"
                "pc=pointCloud([10 0 0;0 10 0]);"
                "sc=pc2scan(pc,'ScanAngleLimits',[-180 180],"
                "'ScanAngleResolution',90);r=sc.Ranges;")
        np.testing.assert_allclose(arr(e, "c"), [[1, 0], [0, 2]],
                                   atol=1e-12)
        self.assertEqual(e["cl"], "lidarScan")
        r = arr(e, "r").ravel()
        self.assertTrue(np.isinf(r[0]) and np.isinf(r[1]))
        np.testing.assert_allclose(r[2:], [10, 10])
        # cuboid: centre (1,2,0.5), dims 4x2x1, z-rot 30 deg
        th = math.radians(30)
        Rz = np.array([[math.cos(th), -math.sin(th), 0],
                       [math.sin(th), math.cos(th), 0], [0, 0, 1]])
        corners = np.array([[x, y, z] for x in (-2, 2)
                            for y in (-1, 1) for z in (-0.5, 0.5)])
        pts = corners @ Rz.T + np.array([1.0, 2, 0.5])
        e = env(f"pc=pointCloud({lit(pts)});m=pcfitcuboid(pc);"
                "p=m.Parameters;")
        np.testing.assert_allclose(
            arr(e, "p"), [[1, 2, 0.5, 4, 2, 1, 0, 0, 30]],
            atol=1e-6)
        # ground: z=-2 plane, one obstacle point above
        org = np.zeros((3, 4, 3))
        for i in range(3):
            for j, x in enumerate((10, 15, 20, 25)):
                org[i, j] = [x, 0, -2]
        org[0, 1] = [15, 0, 3]
        e = env(f"pc=pointCloud({lit3(org)});"
                "g=segmentGroundFromLidarData(pc);")
        g = np.asarray(e["g"], dtype=bool)
        self.assertEqual(g.shape, (3, 4))
        self.assertFalse(g[0, 1])
        self.assertEqual(int(g.sum()), 11)

    def test_d4_cat_align_median_bin_blocked_show(self):
        e = env(GRID + "q=pccat([pc pc]);c=q.Count;"
                       "a=pcalign([pc pc],[rigidtform3d() "
                       "rigidtform3d(eye(3),[10 0 0])]);"
                       "ao=a.Location;"
                       "b=pcbin(pc,[2 2 1]);"
                       "bpc=blockedPointCloud(pc,[1 1]);"
                       "sb=bpc.SizeInBlocks;"
                       "g=gather(bpc);gc=g.Count;"
                       "blk=getblock(bpc,[1 1 1]);bc=blk.Count;"
                       "t=rigidtform3d;ta=t.A;")
        self.assertEqual(arr(e, "c")[0, 0], 18)
        self.assertEqual(arr(e, "ao")[:, 0].max(), 12)
        self.assertEqual(e["b"].shape, (2, 2, 1))
        np.testing.assert_array_equal(arr(e, "sb"), [[2, 2, 1]])
        self.assertEqual(arr(e, "gc")[0, 0], 9)
        self.assertGreaterEqual(arr(e, "bc")[0, 0], 1)
        np.testing.assert_array_equal(arr(e, "ta"), np.eye(4))
        org = np.zeros((5, 5, 3))
        org[:, :, 0] = np.arange(5)[None, :]
        org[:, :, 1] = np.arange(5)[:, None]
        org[2, 2, 2] = 10
        e = env(f"pc=pointCloud({lit3(org)});"
                "q=pcmedian(pc,'Dimensions',3,'FilterSize',3);"
                "o=q.Location;")
        self.assertEqual(arr(e, "o")[2, 2, 2], 0)
        r = mr.run_source(GRID + "ax=pcshow(pc);")
        self.assertGreater(len(r.output), 5)
        self.assertEqual(type(r.env["ax"]).__name__, "UIObject")

    def test_d5_binary_io(self):
        rng = np.random.default_rng(3)
        pts = rng.normal(size=(50, 3))
        col = rng.integers(0, 256, (50, 3)).astype(float)
        inten = rng.random((50, 1)) * 10
        with tempfile.TemporaryDirectory() as td:
            for ext, enc in (("ply", "binary"), ("pcd", "binary"),
                             ("pcd", "compressed")):
                p = os.path.join(td, f"c.{ext}")
                e = env(f"pc=pointCloud({lit(pts)},'Color',"
                        f"{lit(col)},'Intensity',{lit(inten)});"
                        f"pcwrite(pc,'{p}','Encoding','{enc}');"
                        f"q=pcread('{p}');o=q.Location;"
                        "c=q.Color;i=q.Intensity;")
                # binary stores float32
                self.assertLess(np.abs(arr(e, "o") - pts).max(),
                                1e-6, (ext, enc))
                np.testing.assert_array_equal(arr(e, "c"), col)
                self.assertLess(np.abs(arr(e, "i") - inten).max(),
                                1e-6, (ext, enc))
            org = rng.normal(size=(4, 6, 3))
            p = os.path.join(td, "o.pcd")
            e = env(f"pc=pointCloud({lit3(org)});"
                    f"pcwrite(pc,'{p}','Encoding','binary');"
                    f"q=pcread('{p}');o=q.Location;"
                    "g=q.IsOrganized;s=size(o);")
            self.assertTrue(bool(arr(e, "g")[0, 0]))
            np.testing.assert_array_equal(arr(e, "s"), [[4, 6, 3]])
            self.assertLess(np.abs(arr(e, "o") - org).max(), 1e-6)
            with self.assertRaises(mr.EvalError) as cm:
                env(f"pc=pcread('{td}/x.las');")
            self.assertIn("lasFileReader", str(cm.exception))

    def test_d6_ransac_options(self):
        e = env(GRID + "pc2=pointCloud([0 0 2;1 0 2;0 1 2;1 1 2;"
                       "5 5 9]);"
                       "[m,inl,out]=pcfitplane(pc2,0.01,[0 0 1],5,"
                       "'Confidence',99.9,'MaxNumTrials',10);"
                       "p=m.Parameters;"
                       "[m2,i2]=pcfitplane(pc2,0.01,"
                       "'MaxNumTrials',1,'sampleIndices',[1 2 3]);"
                       "p2=m2.Parameters;")
        np.testing.assert_allclose(np.abs(arr(e, "p").ravel()),
                                   [0, 0, 1, 2], atol=1e-9)
        np.testing.assert_allclose(np.abs(arr(e, "p2").ravel()),
                                   [0, 0, 1, 2], atol=1e-9)
        self.assertEqual(len(arr(e, "inl")), 4)
        with self.assertRaises(mr.EvalError):
            env(GRID + "m=pcfitplane(pc,0.01,'Confidence',100);")
        with self.assertRaises(mr.EvalError):
            env(GRID + "m=pcfitsphere(pc,0.01,'MaxNumTrials',0);")


if __name__ == "__main__":
    unittest.main()
