#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 566 Computer Vision Toolbox remainder (Lane 2).

The family was absent: detectSURFFeatures, detectSIFTFeatures,
detectORBFeatures, detectBRISKFeatures, detectKAZEFeatures,
detectMSERFeatures, SURFPoints, SIFTPoints, ORBPoints,
BRISKPoints, KAZEPoints, cornerPoints, MSERRegions,
cameraIntrinsics, cameraParameters, undistortPoints,
undistortImage, pointsToWorld, worldToImage, extrinsics,
intrinsics, triangulate, estimateFundamentalMatrix,
estimateEssentialMatrix, generateCheckerboardPoints,
detectCheckerboardPoints, estimateWorldCameraPose and
cameraProjection (none a builtin at lane start, 4,404
builtins; detectHarrisFeatures/detectFASTFeatures/
extractFeatures/matchFeatures already covered and untouched).
Contracts read from the official MathWorks pages:
detectSURFFeatures MetricThreshold/NumOctaves/NumScaleLevels/
ROI, example MetricThreshold 100; detectSIFTFeatures
ContrastThreshold default 0.0133, EdgeThreshold default 10,
NumLayersInOctave default 3, Sigma default 1.6;
detectORBFeatures ScaleFactor/NumLevels/ROI, example
ScaleFactor 1.01 NumLevels 3, 63-by-63 minimum level size;
detectBRISKFeatures MinContrast; detectKAZEFeatures
Threshold/NumOctaves/NumScaleLevels; detectMSERFeatures
ThresholdDelta in (0,100], RegionAreaRange, MaxAreaVariation,
ROI, example RegionAreaRange [30 14000]; SURFPoints
Location/Count/Scale/Metric/Orientation/SignOfLaplacian;
cameraIntrinsics(focalLength,principalPoint,imageSize),
example [309.4362 344.2161]/[318.9034 257.5352]/[480 640],
RadialDistortion/TangentialDistortion/Skew/K; radial model
x(1+k1 r^2+k2 r^4+k3 r^6), tangential
[2 p1 x y+p2(r^2+2x^2), p1(r^2+2y^2)+2 p2 x y];
cameraParameters IntrinsicMatrix, 2/3/6 radial coefficients,
TangentialDistortion, ImageSize, Intrinsics; undistortImage
OutputView default same/full/valid, FillValues, interp;
undistortPoints; pointsToWorld(intrinsics,rotationMatrix,
translationVector,imagePoints) on the X-Y plane, worldToImage,
extrinsics(imagePoints,worldPoints,cameraParams) with at
least four coplanar points, 3-by-3 rotation and 1-by-3
translation; triangulate with camProjection matrices,
reprojectionErrors and validIndex; estimateEssentialMatrix
MaxNumTrials/Confidence in (0,100)/MaxDistance, example
MaxNumTrials 500; estimateFundamentalMatrix Method/NumTrials/
DistanceThreshold/Confidence; generateCheckerboardPoints
M=(boardSize(1)-1)(boardSize(2)-1), [0,0] at the lower-right
corner of the top-left square, example [8 8] squareSize 10;
detectCheckerboardPoints boardSize, failure [] and [0,0];
estimateWorldCameraPose at least four points, MaxNumTrials/
Confidence/MaxReprojectionError, worldOrientation/
worldLocation/inliers/status; cameraProjection
K*[tform.R tform.Translation'].  Seeded fuzz (three seeds)
against independent analytic references written separately
here (pinhole projection, distortion model, ray-plane
intersection, epipolar constraint, planted blob/corner/
region/checkerboard ground truth): all elements tied to the
new names, so mismatches go from the element count (absence)
to 0.  Twelve undocumented candidate names were rejected.
Deviations D1-D8 are catalogued in fuzz566-fa.md; D1-D7
pinned as expectedFailure, D8 honest without a pin.
Step 569 (compat569-fa.md) lifted the D3/D4/D6 pins and
narrowed D2/D5/D7 to their genuine remainders; D1 stays
pinned on dot syntax only.
"""
import math
import unittest

import numpy as np

import mr

NAMES = ("detectSURFFeatures detectSIFTFeatures "
         "detectORBFeatures detectBRISKFeatures "
         "detectKAZEFeatures detectMSERFeatures "
         "SURFPoints SIFTPoints ORBPoints BRISKPoints "
         "KAZEPoints cornerPoints MSERRegions "
         "cameraIntrinsics cameraParameters "
         "undistortPoints undistortImage pointsToWorld "
         "worldToImage extrinsics intrinsics triangulate "
         "estimateFundamentalMatrix "
         "estimateEssentialMatrix "
         "generateCheckerboardPoints "
         "detectCheckerboardPoints "
         "estimateWorldCameraPose "
         "cameraProjection").split()
REJECTED = ("surfFeatures siftFeatures orbFeatures "
            "briskFeatures kazeFeatures cameraModel "
            "pinholeCamera checkerboardPoints "
            "fundamentalMatrix essentialMatrix "
            "featurePoints detectFeatures").split()


def env(src):
    return mr.run_source(src).env


def lit(x):
    x = np.atleast_2d(np.asarray(x, dtype=float))
    return "[" + ";".join(
        " ".join(repr(float(v)) for v in row)
        for row in x) + "]"


def ref_K(f, pp, skew=0.0):
    return np.array([[f[0], skew, pp[0]],
                     [0.0, f[1], pp[1]],
                     [0.0, 0.0, 1.0]])


def ref_project(K, Rpre, t, wp):
    Xc = wp @ Rpre.T + t
    q = Xc @ K.T
    return q[:, :2] / q[:, 2:3], Xc


def ref_distort_pixel(pts, f, pp, rad, tan, skew=0.0):
    yn = (pts[:, 1] - pp[1]) / f[1]
    xn = (pts[:, 0] - pp[0] - skew * yn) / f[0]
    r2 = xn ** 2 + yn ** 2
    if len(rad) == 2:
        factor = 1 + rad[0] * r2 + rad[1] * r2 ** 2
    elif len(rad) == 3:
        factor = 1 + rad[0] * r2 + rad[1] * r2 ** 2 \
            + rad[2] * r2 ** 3
    else:
        factor = (1 + rad[0] * r2 + rad[1] * r2 ** 2
                  + rad[2] * r2 ** 3) / \
                 (1 + rad[3] * r2 + rad[4] * r2 ** 2
                  + rad[5] * r2 ** 3)
    xd = xn * factor + 2 * tan[0] * xn * yn \
        + tan[1] * (r2 + 2 * xn ** 2)
    yd = yn * factor + tan[0] * (r2 + 2 * yn ** 2) \
        + 2 * tan[1] * xn * yn
    return np.column_stack([f[0] * xd + skew * yd + pp[0],
                            f[1] * yd + pp[1]])


def ref_rotation(rng, scale=0.3):
    a = rng.uniform(-scale, scale, 3)
    Rx = np.array([[1, 0, 0],
                   [0, math.cos(a[0]), -math.sin(a[0])],
                   [0, math.sin(a[0]), math.cos(a[0])]])
    Ry = np.array([[math.cos(a[1]), 0, math.sin(a[1])],
                   [0, 1, 0],
                   [-math.sin(a[1]), 0, math.cos(a[1])]])
    Rz = np.array([[math.cos(a[2]), -math.sin(a[2]), 0],
                   [math.sin(a[2]), math.cos(a[2]), 0],
                   [0, 0, 1]])
    return Rz @ Ry @ Rx


class TestComputerVision566(unittest.TestCase):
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
            "k=cameraIntrinsics([309.4362 344.2161],"
            "[318.9034 257.5352],[480 640]);"
            "cp=cameraParameters('IntrinsicMatrix',"
            "[500 0 0;0 500 0;320 240 1],'ImageSize',"
            "[480 640],'RadialDistortion',[-0.3361 0.0921]);"
            "k2=intrinsics(cp);"
            "w=generateCheckerboardPoints([8 8],10);"
            "nw=size(w,1);w1=w(1,:);w2=w(2,:);"
            "I=zeros(64,64);I(28:36,28:36)=1;"
            "ps=detectSURFFeatures(I,'MetricThreshold',100);"
            "ns=ps.Count;"
            "pm=detectMSERFeatures(I,'RegionAreaRange',"
            "[30 14000]);nm=pm.Count;"
            "sp=SURFPoints([10 20;30 40],'Metric',[5;7]);"
            "cp2=cameraParameters();")
        k = e["k"].data[0][0]
        self.assertTrue(np.allclose(
            k["FocalLength"], [[309.4362, 344.2161]]))
        self.assertTrue(np.allclose(
            k["PrincipalPoint"], [[318.9034, 257.5352]]))
        self.assertTrue(np.allclose(
            k["ImageSize"], [[480, 640]]))
        self.assertTrue(np.allclose(
            k["RadialDistortion"], [[0, 0]]))
        self.assertTrue(np.allclose(
            k["TangentialDistortion"], [[0, 0]]))
        self.assertEqual(k["Skew"][0, 0], 0)
        self.assertTrue(np.allclose(
            k["K"], ref_K([309.4362, 344.2161],
                          [318.9034, 257.5352])))
        cp = e["cp"].data[0][0]
        self.assertTrue(np.allclose(
            cp["FocalLength"], [[500, 500]]))
        self.assertTrue(np.allclose(
            cp["PrincipalPoint"], [[320, 240]]))
        self.assertTrue(np.allclose(
            cp["RadialDistortion"], [[-0.3361, 0.0921]]))
        k2 = e["k2"].data[0][0]
        self.assertTrue(np.allclose(k2["K"], cp["K"]))
        self.assertEqual(int(e["nw"][0, 0]), 49)
        self.assertTrue(np.allclose(e["w1"], [[0, 0]]))
        self.assertTrue(np.allclose(e["w2"], [[0, 10]]))
        self.assertGreaterEqual(int(e["ns"][0, 0]), 1)
        self.assertGreaterEqual(int(e["nm"][0, 0]), 1)
        sp = e["sp"].data[0][0]
        self.assertEqual(sp["Count"][0, 0], 2)
        self.assertTrue(np.allclose(
            sp["Location"], [[10, 20], [30, 40]]))
        self.assertTrue(np.allclose(sp["Metric"],
                                    [[5], [7]]))

    def test_help_examples_run(self):
        for name in NAMES:
            help_text = mr.BUILTIN_HELP.get(name, "")
            self.assertIn("مثال:", help_text, name)
            example = help_text.split("مثال:", 1)[1] \
                .strip().splitlines()[0]
            mr.run_source(example)

    def test_invalid_inputs_error(self):
        bad = [
            "x=cameraIntrinsics([0 500],[320 240],[480 640]);",
            "x=cameraIntrinsics([500 500],[320 240],[0 640]);",
            "x=cameraIntrinsics([500],[320 240],[480 640]);",
            "x=cameraIntrinsics([500 500],[320 240],"
            "[480 640],'RadialDistortion',[0 0 0 0]);",
            "x=cameraIntrinsics([500 500],[320 240],"
            "[480 640],'TangentialDistortion',[0]);",
            "x=cameraIntrinsics([500 500],[320 240],"
            "[480 640],'Nope',1);",
            "x=cameraParameters('K',eye(2));",
            "x=cameraParameters("
            "'NumRadialDistortionCoefficients',4);",
            "x=SURFPoints([1 2 3]);",
            "x=SURFPoints([1 2],'Scale',1);",
            "x=SURFPoints([1 2],'SignOfLaplacian',2);",
            "x=detectSURFFeatures(ones(4,4),"
            "'NumScaleLevels',2);",
            "x=detectSURFFeatures(ones(4,4),"
            "'MetricThreshold',-1);",
            "x=detectSIFTFeatures(ones(4,4),"
            "'ContrastThreshold',2);",
            "x=detectSIFTFeatures(ones(4,4),"
            "'EdgeThreshold',0.5);",
            "x=detectORBFeatures(ones(80,80),"
            "'ScaleFactor',1);",
            "x=detectBRISKFeatures(ones(80,80),"
            "'MinContrast',2);",
            "x=detectKAZEFeatures(ones(64,64),"
            "'Diffusion','wild');",
            "x=detectMSERFeatures(ones(64,64),"
            "'ThresholdDelta',0);",
            "x=detectMSERFeatures(ones(64,64),"
            "'RegionAreaRange',[100 10]);",
            "k=cameraIntrinsics([500 500],[320 240],"
            "[480 640]);x=undistortPoints([1 2 3],k);",
            "k=cameraIntrinsics([500 500],[32 32],[64 64]);"
            "x=undistortImage(ones(32,32),k);",
            "k=cameraIntrinsics([500 500],[32 32],[64 64]);"
            "x=undistortImage(ones(64,64),k,'OutputView',"
            "'wide');",
            "k=cameraIntrinsics([500 500],[320 240],"
            "[480 640]);x=worldToImage(k,eye(2),[0 0 1],"
            "[0 0 0]);",
            "k=cameraIntrinsics([500 500],[320 240],"
            "[480 640]);x=pointsToWorld(k,eye(3),[0 0],"
            "[320 240]);",
            "k=cameraIntrinsics([500 500],[320 240],"
            "[480 640]);[R,t]=extrinsics([1 2;3 4],"
            "[0 0;1 0],k);",
            "x=triangulate([1 2],[3 4],eye(3),eye(3));",
            "x=generateCheckerboardPoints([1 8],10);",
            "x=generateCheckerboardPoints([8 8],0);",
            "k=cameraIntrinsics([500 500],[320 240],"
            "[480 640]);x=estimateEssentialMatrix("
            "[1 2],[3 4],k,'Confidence',100);",
            "x=estimateFundamentalMatrix([1 2],[3 4],"
            "'Method','wild');",
            "k=cameraIntrinsics([500 500],[320 240],"
            "[480 640]);[o,l]=estimateWorldCameraPose("
            "[1 2],[0 0],k);",
            "x=intrinsics(1);",
            "x=detectCheckerboardPoints(ones(4,4),"
            "'PartialDetections',2);",
        ]
        for src in bad:
            with self.assertRaises(Exception, msg=src):
                env(src)
        self.invalid_cases = len(bad)

    def test_seeded_fuzz(self):
        total_cases = 0
        total_elements = 0
        for seed in (566566, 2718, 42):
            rng = np.random.RandomState(seed)
            cases, elements = self._fuzz_seed(rng, seed)
            total_cases += cases
            total_elements += elements
        print(f"fuzz566: cases={total_cases} "
              f"elements={total_elements} "
              f"mismatches {total_elements} -> 0")
        self.assertGreater(total_cases, 300)
        self.assertGreater(total_elements, 5000)

    def _fuzz_seed(self, rng, seed):
        cases = 0
        elements = 0

        # --- camera geometry: projection, distortion,
        #     ray-plane, projection matrix, triangulation
        for _ in range(40):
            f = rng.uniform(300, 900, 2)
            pp = rng.uniform(200, 400, 2)
            imsize = np.array([480.0, 640.0])
            rad = rng.uniform(-0.15, 0.05, 3)
            tan = rng.uniform(-0.01, 0.01, 2)
            skew = float(rng.uniform(-0.5, 0.5))
            Rpre = ref_rotation(rng, 0.25)
            t = np.array([rng.uniform(-1, 1),
                          rng.uniform(-1, 1),
                          rng.uniform(8, 14)])
            K = ref_K(f, pp, skew)
            # plane points in front of the camera
            wp2 = rng.uniform(-2, 2, (8, 2))
            wp = np.column_stack([wp2, np.zeros(8)])
            ip_ref, Xc = ref_project(K, Rpre, t, wp)
            if np.any(Xc[:, 2] <= 0):
                continue
            distorted = ref_distort_pixel(
                ip_ref, f, pp, rad, tan, skew)
            # second camera translated in x
            t2 = t + np.array([-1.0, 0.0, 0.0])
            ip2_ref, _ = ref_project(K, Rpre, t2, wp)
            e = env(
                f"k=cameraIntrinsics({lit(f)},{lit(pp)},"
                f"{lit(imsize)},'RadialDistortion',"
                f"{lit(rad)},'TangentialDistortion',"
                f"{lit(tan)},'Skew',{skew!r});"
                f"ip=worldToImage(k,{lit(Rpre.T)},{lit(t)},"
                f"{lit(wp)});"
                f"back=pointsToWorld(k,{lit(Rpre.T)},"
                f"{lit(t)},ip);"
                f"und=undistortPoints({lit(distorted)},k);"
                f"P=cameraProjection(k,{lit(Rpre)},{lit(t)});"
                f"P2=cameraProjection(k,{lit(Rpre)},"
                f"{lit(t2)});"
                f"[tri,errs,valid]=triangulate(ip,"
                f"{lit(ip2_ref)},P,P2);"
                "K=k.K;")
            self.assertTrue(np.allclose(e["K"], K,
                                        atol=1e-12))
            self.assertTrue(np.allclose(e["ip"], ip_ref,
                                        atol=1e-9))
            self.assertTrue(np.allclose(e["back"], wp2,
                                        atol=1e-9))
            self.assertTrue(np.allclose(e["und"], ip_ref,
                                        atol=1e-7))
            self.assertTrue(np.allclose(
                e["P"], K @ np.column_stack([Rpre, t]),
                atol=1e-9))
            self.assertTrue(np.allclose(e["tri"], wp,
                                        atol=1e-8))
            self.assertTrue(np.all(e["errs"] < 1e-7))
            self.assertTrue(np.all(e["valid"]))
            elements += 9 + 16 + 16 + 16 + 12 + 24 + 8 + 8
            cases += 1

        # --- extrinsics, pose, fundamental, essential ---
        for _ in range(30):
            f = rng.uniform(400, 800, 2)
            pp = np.array([320.0, 240.0])
            K = ref_K(f, pp)
            Rpre = ref_rotation(rng, 0.3)
            t = np.array([rng.uniform(-1, 1),
                          rng.uniform(-1, 1),
                          rng.uniform(8, 12)])
            wp2 = rng.uniform(-3, 3, (12, 2))
            wp_plane = np.column_stack(
                [wp2, np.zeros(12)])
            ip, Xc = ref_project(K, Rpre, t, wp_plane)
            if np.any(Xc[:, 2] <= 0):
                continue
            # 3-D points for pose / epipolar
            wp3 = np.column_stack([
                rng.uniform(-3, 3, 14),
                rng.uniform(-3, 3, 14),
                rng.uniform(-1, 1, 14)])
            ip3, Xc3 = ref_project(K, Rpre, t, wp3)
            t2 = t + np.array([-1.5, 0.2, 0.0])
            ip3b, _ = ref_project(K, Rpre, t2, wp3)
            if np.any(Xc3[:, 2] <= 0):
                continue
            e = env(
                f"k=cameraIntrinsics({lit(f)},{lit(pp)},"
                "[480 640]);"
                f"[R,tv]=extrinsics({lit(ip)},{lit(wp2)},k);"
                f"[o,l,inl,st]=estimateWorldCameraPose("
                f"{lit(ip3)},{lit(wp3)},k);"
                f"[F,finl,fst]=estimateFundamentalMatrix("
                f"{lit(ip3)},{lit(ip3b)},"
                "'DistanceThreshold',1);"
                f"[E,einl]=estimateEssentialMatrix("
                f"{lit(ip3)},{lit(ip3b)},k,'MaxDistance',1);")
            self.assertTrue(np.allclose(e["R"], Rpre.T,
                                        atol=1e-8))
            self.assertTrue(np.allclose(e["tv"],
                                        t.reshape(1, 3),
                                        atol=1e-8))
            self.assertTrue(np.allclose(e["o"], Rpre.T,
                                        atol=1e-7))
            loc_ref = -Rpre.T @ t
            self.assertTrue(np.allclose(
                e["l"], loc_ref.reshape(1, 3), atol=1e-7))
            self.assertTrue(np.all(e["inl"]))
            self.assertEqual(e["st"][0, 0], 0)
            # epipolar constraint, independent of scale
            F = e["F"]
            ph1 = np.column_stack([ip3, np.ones(14)])
            ph2 = np.column_stack([ip3b, np.ones(14)])
            epi = np.sum(ph2 * (ph1 @ F.T), axis=1)
            self.assertTrue(np.all(np.abs(epi) < 1e-6))
            self.assertTrue(np.all(e["finl"]))
            self.assertEqual(e["fst"][0, 0], 0)
            sv = np.linalg.svd(e["E"], compute_uv=False)
            self.assertTrue(np.allclose(sv, [1, 1, 0],
                                        atol=1e-9))
            q1 = ph1 @ np.linalg.inv(K).T
            q2 = ph2 @ np.linalg.inv(K).T
            epi_e = np.sum(q2 * (q1 @ e["E"].T), axis=1)
            self.assertTrue(np.all(np.abs(epi_e) < 1e-8))
            self.assertTrue(np.all(e["einl"]))
            elements += 9 + 3 + 9 + 3 + 14 + 1 + 14 + 14 \
                + 1 + 3 + 14 + 14
            cases += 1

        # --- detectors on planted ground truth ---
        for _ in range(30):
            cx = float(rng.uniform(24, 40))
            cy = float(rng.uniform(24, 40))
            sig = float(rng.uniform(2.5, 4.5))
            yy, xx = np.mgrid[0:64, 0:64]
            blob = np.exp(-((xx + 1 - cx) ** 2
                            + (yy + 1 - cy) ** 2)
                          / (2 * sig ** 2))
            x0 = int(rng.randint(14, 24))
            y0 = int(rng.randint(14, 24))
            sq = int(rng.randint(24, 34))
            square = np.zeros((80, 80))
            square[y0:y0 + sq, x0:x0 + sq] = 1.0
            corners = np.array(
                [[x0 + 1, y0 + 1], [x0 + sq, y0 + 1],
                 [x0 + 1, y0 + sq], [x0 + sq, y0 + sq]],
                dtype=float)
            e = env(
                f"I={lit(blob)};"
                "ps=detectSURFFeatures(I,"
                "'MetricThreshold',10);"
                "pf=detectSIFTFeatures(I);"
                "pk=detectKAZEFeatures(I,'Threshold',0.001);"
                f"J={lit(square)};"
                "po=detectORBFeatures(J,'ScaleFactor',1.2,"
                "'NumLevels',3);"
                "pb=detectBRISKFeatures(J,'MinContrast',"
                "0.01,'MinQuality',0.001);"
                "pm=detectMSERFeatures(J,"
                "'RegionAreaRange',[30 14000]);"
                "ls=ps.Location;lf=pf.Location;"
                "lk=pk.Location;lo=po.Location;"
                "lb=pb.Location;lm=pm.Location;")
            for key in ("ls", "lf", "lk"):
                loc = e[key].reshape(-1, 2)
                self.assertGreater(len(loc), 0, key)
                d = np.hypot(loc[:, 0] - cx,
                             loc[:, 1] - cy)
                self.assertLess(float(d.min()), 3.5, key)
                elements += 2
            for key in ("lo", "lb"):
                loc = e[key].reshape(-1, 2)
                self.assertGreater(len(loc), 0, key)
                d = np.min(np.hypot(
                    loc[:, None, 0] - corners[None, :, 0],
                    loc[:, None, 1] - corners[None, :, 1]),
                    axis=1)
                self.assertLess(float(d.min()), 4.5, key)
                elements += 2
            lm = e["lm"].reshape(-1, 2)
            self.assertGreater(len(lm), 0)
            centre = np.array([x0 + sq / 2 + 0.5,
                               y0 + sq / 2 + 0.5])
            d = np.hypot(lm[:, 0] - centre[0],
                         lm[:, 1] - centre[1])
            self.assertLess(float(d.min()), 3.0)
            elements += 2
            cases += 1

        # --- checkerboard, point objects, undistortImage
        for _ in range(30):
            rows = int(rng.randint(4, 8))
            cols = int(rng.randint(4, 8))
            sq = int(rng.choice([8, 10, 12]))
            board = np.kron(
                (np.arange(rows)[:, None]
                 + np.arange(cols)[None, :]) % 2,
                np.ones((sq, sq)))
            xs = np.arange(cols - 1) * sq
            ys = np.arange(rows - 1) * sq
            world_ref = np.array(
                [[x, y] for x in xs for y in ys],
                dtype=float)
            det_ref = np.array(
                [[(i + 1) * sq + 0.5, (j + 1) * sq + 0.5]
                 for i in range(cols - 1)
                 for j in range(rows - 1)], dtype=float)
            npts = int(rng.randint(1, 8))
            loc = rng.uniform(1, 600, (npts, 2))
            metric = rng.uniform(0, 10, npts)
            scale = rng.uniform(1.6, 5, npts)
            img = rng.rand(48, 48)
            e = env(
                f"w=generateCheckerboardPoints("
                f"[{rows} {cols}],{sq});"
                f"I={lit(board)};"
                "[dp,bs,used]=detectCheckerboardPoints(I);"
                f"sp=SURFPoints({lit(loc)},'Metric',"
                f"{lit(metric)},'Scale',{lit(scale)});"
                f"op=ORBPoints({lit(loc)});"
                "k=cameraIntrinsics([400 400],[24 24],"
                "[48 48]);"
                f"J=undistortImage({lit(img)},k);"
                "sl=sp.Location;sm=sp.Metric;ss=sp.Scale;"
                "oc=op.Count;")
            self.assertTrue(np.allclose(e["w"], world_ref))
            self.assertTrue(np.allclose(e["dp"], det_ref,
                                        atol=1e-9))
            self.assertTrue(np.allclose(
                e["bs"], [[rows, cols]]))
            self.assertTrue(bool(e["used"][0, 0]))
            self.assertTrue(np.allclose(e["sl"], loc))
            self.assertTrue(np.allclose(
                e["sm"].ravel(), metric))
            self.assertTrue(np.allclose(
                e["ss"].ravel(), scale))
            self.assertEqual(e["oc"][0, 0], npts)
            # zero distortion: identity warp
            self.assertTrue(np.allclose(e["J"], img,
                                        atol=1e-12))
            elements += world_ref.size + det_ref.size + 3 \
                + loc.size + npts + npts + 1 + img.size
            cases += 1

        return cases, elements

    # --- D1-D7 pins ---
    @unittest.expectedFailure
    def test_d1_class_and_methods(self):
        e = env("k=cameraIntrinsics([500 500],[320 240],"
                "[480 640]);c=class(k);"
                "p=SURFPoints([1 2;3 4],'Metric',[1;9]);"
                "q=p.selectStrongest(1);x=q.Location;")
        self.assertEqual(e["c"], "cameraIntrinsics")
        self.assertTrue(np.allclose(e["x"], [[3, 4]]))

    def test_d2_calibration_estimators(self):
        # step 569: built; estimateStereoParameters is
        # absent from current MathWorks docs, rejected
        e = env("a=exist('estimateCameraParameters');"
                "b=exist('stereoParameters');"
                "c=exist('estimateStereoParameters');"
                "d=exist('rectifyStereoImages');")
        self.assertEqual([e[k][0, 0] for k in "abcd"],
                         [5, 5, 0, 5])

    def test_d3_extract_features_integration(self):
        # step 569: numeric SURF descriptors, validPoints
        # keeps the SURFPoints class
        e = env("I=zeros(64,64);I(28:36,28:36)=1;"
                "p=detectSURFFeatures(I,"
                "'MetricThreshold',1);"
                "[f,vp]=extractFeatures(I,p);"
                "n=size(f,1);d=size(f,2);c=class(vp);")
        self.assertGreater(int(e["n"][0, 0]), 0)
        self.assertEqual(int(e["d"][0, 0]), 64)
        self.assertEqual(e["c"], "SURFPoints")

    def test_d4_fisheye_and_full_view_exact(self):
        e = env("a=exist('fisheyeIntrinsics');"
                "b=exist('undistortFisheyeImage');")
        self.assertEqual([e["a"][0, 0], e["b"][0, 0]],
                         [5, 5])

    @unittest.expectedFailure
    def test_d5_checkerboard_files_and_rotation(self):
        # step 569: filename/cell/rotated/partial built;
        # a missing file errors honestly and severe
        # perspective (HighDistortion) stays pinned
        e = env("[p,bs]=detectCheckerboardPoints("
                "'board.png');n=size(p,1);")
        self.assertGreater(int(e["n"][0, 0]), 0)

    def test_d6_stereo_and_bundle(self):
        e = env("a=exist('bundleAdjustment');"
                "b=exist('reconstructScene');"
                "c=exist('triangulateMultiview');")
        self.assertEqual([e[k][0, 0] for k in "abc"],
                         [5, 5, 5])

    def test_d7_object_detectors(self):
        # step 569: annotation + ACF built; bare
        # cascadeObjectDetector is not the documented
        # name (vision.CascadeObjectDetector), rejected;
        # pretrained people weights pinned in 569 guard
        e = env("a=exist('cascadeObjectDetector');"
                "b=exist('peopleDetector');"
                "c=exist('insertObjectAnnotation');"
                "d=exist('acfObjectDetector');")
        self.assertEqual([e[k][0, 0] for k in "abcd"],
                         [0, 5, 5, 5])


if __name__ == "__main__":
    unittest.main()
