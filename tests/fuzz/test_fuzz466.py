#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 466 Lidar/point-cloud core fuzz (Lane 2).

Differential fuzz (three seeds 466466, 2718, 42) vs documented
MathWorks contracts and independent references in fuzz_466.py
(voxel means, kNN denoise rule, PCA normals, generating-geometry
plane/sphere/cylinder ground truth, Euclidean clustering, rigid
transforms, PLY/PCD ascii round-trip): 674 cases, 14,322
elements, 14,322 mismatches before (all 17 names absent,
exist=0) to 0 after.  organizePointCloud, lidarPointCloud and
pcFitPlane are not documented names and were rejected (exist
stays 0; documented forms are pcorganize, pointCloud,
pcfitplane).  Struct-not-class, organized clouds, random/
nonuniform sampling fidelity, absent documented neighbours,
binary IO, and RANSAC option surface were catalogued D1-D6 in
fuzz466-fa.md and closed at step 469 (ext_compat469.py); the
D1-D6 tests below now pass as regular tests.
"""
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=float)


NAMES = ("pointCloud pcdownsample pcdenoise pcnormals pcfitplane "
         "pcfitsphere pcfitcylinder pcsegdist pcmerge pctransform "
         "rigidtform3d affinetform3d pcwrite pcread "
         "removeInvalidPoints findPointsInROI select").split()

NEIGHBOURS = ("pcshow pcregistericp pcregisterndt pcregistercpd "
              "pcorganize lidarParameters pc2scan pcfitcuboid "
              "segmentGroundFromLidarData pccat pcalign pcmedian "
              "pcbin blockedPointCloud lidarScan").split()

GRID = ("pc=pointCloud([0 0 2;1 0 2;0 1 2;1 1 2;2 0 2;0 2 2;"
        "2 2 2;1 2 2;2 1 2]);")


class TestNewNames466(unittest.TestCase):
    def test_exist_all_and_rejected(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NAMES))
        src += ("x=exist('organizePointCloud');"
                "y=exist('lidarPointCloud');"
                "z=exist('pcFitPlane');")
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(NAMES))],
            [5] * len(NAMES))
        self.assertEqual([e[k][0, 0] for k in "xyz"], [0, 0, 0])

    def test_props_and_grid(self):
        e = env(GRID + "c=pc.Count;xl=pc.XLimits;"
                       "q=pcdownsample(pc,'gridAverage',2);o=q.Location;")
        self.assertEqual(arr(e, "c")[0, 0], 9)
        np.testing.assert_allclose(arr(e, "xl"), [[0, 2]])
        np.testing.assert_allclose(
            arr(e, "o"), [[0.5, 0.5, 2], [0.5, 2, 2],
                          [2, 0.5, 2], [2, 2, 2]])

    def test_plane_sphere_segdist(self):
        e = env(GRID + "[m,inl,out]=pcfitplane(pc,0.01);"
                       "par=m.Parameters;"
                       "[lab,nc]=pcsegdist(pc,1.5);")
        np.testing.assert_allclose(np.abs(arr(e, "par").ravel()),
                                   [0, 0, 1, 2], atol=1e-9)
        self.assertEqual(len(arr(e, "inl")), 9)
        self.assertEqual(arr(e, "nc")[0, 0], 1)
        th = np.linspace(0, 2 * np.pi, 13)[:-1]
        pts = np.c_[np.cos(th), np.sin(th), np.zeros(12)]
        pts = np.vstack([pts, [[0, 0, 1], [0, 0, -1],
                               [1, 0, 0], [-1, 0, 0]]])
        lit = "[" + ";".join(" ".join("%.17g" % x for x in r)
                             for r in pts) + "]"
        e = env(f"pc=pointCloud({lit});"
                "[m,inl,out]=pcfitsphere(pc,0.01);"
                "cc=m.Center;rr=m.Radius;")
        np.testing.assert_allclose(arr(e, "cc"), [[0, 0, 0]],
                                   atol=1e-9)
        np.testing.assert_allclose(arr(e, "rr"), [[1]], atol=1e-9)

    def test_transform_roi_select_invalid(self):
        e = env(GRID + "tf=rigidtform3d(eye(3),[10 0 0]);"
                       "q=pctransform(pc,tf);o=q.Location;"
                       "idx=findPointsInROI(pc,[0 1 0 1 0 3]);"
                       "s=select(pc,[1 9]);so=s.Location;")
        np.testing.assert_allclose(arr(e, "o")[0], [10, 0, 2])
        np.testing.assert_array_equal(arr(e, "idx").ravel(),
                                      [1, 2, 3, 4])
        np.testing.assert_allclose(arr(e, "so"),
                                   [[0, 0, 2], [2, 1, 2]])
        with self.assertRaises(mr.EvalError):
            env(GRID + "q=pcdownsample(pc,'gridAverage',-1);")
        with self.assertRaises(mr.EvalError):
            env("t=rigidtform3d([2 0 0;0 1 0;0 0 1],[0 0 0]);")

    # D1 closed at 469: class dispatch says pointCloud
    def test_d1_class(self):
        e = env(GRID + "c=class(pc);")
        self.assertEqual(e["c"], "pointCloud")

    # D2 closed at 469: organized M-by-N-by-3 / IsOrganized
    def test_d2_organized(self):
        e = env("pc=pointCloud(cat(3,[0 1;2 3],[0 0;0 0],"
                "[1 1;1 1]));o=pc.IsOrganized;")
        self.assertTrue(bool(arr(e, "o")[0, 0]))

    # D3 closed at 469: 'random' draws from the house RNG
    # stream; two calls return different subsets
    def test_d3_random_stream(self):
        e = env(GRID + "a=pcdownsample(pc,'random',0.5);"
                       "b=pcdownsample(pc,'random',0.5);"
                       "x=a.Location;y=b.Location;")
        self.assertFalse(np.array_equal(arr(e, "x"), arr(e, "y")))

    # D4 closed at 469: documented neighbours exist
    def test_d4_neighbours(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NEIGHBOURS))
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(NEIGHBOURS))],
            [5] * len(NEIGHBOURS))

    # D5 closed at 469: binary PLY/PCD encoding
    def test_d5_binary_io(self):
        env(GRID + "pcwrite(pc,'/tmp/fuzz466_bin.ply',"
                   "'Encoding','binary');")

    # D6 closed at 469: RANSAC Confidence option
    def test_d6_ransac_options(self):
        env(GRID + "m=pcfitplane(pc,0.01,'Confidence',99);")


if __name__ == "__main__":
    unittest.main()
