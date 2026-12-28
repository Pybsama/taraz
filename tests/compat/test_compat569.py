#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 569 (lane 1, compatibility): addressing
the Computer Vision D1-D8 catalogue of step 566
(fuzz566-fa.md).

Contracts verified from official MathWorks documentation
on 2026-12-26: point-object methods selectStrongest /
selectUniform(points,N,imageSize) / selectMetricThreshold;
estimateCameraParameters(imagePoints,worldPoints) mono
M-by-2-by-numImages and stereo M-by-2-by-numPairs-by-2,
NaN partial patterns, ImageSize/WorldUnits/EstimateSkew/
EstimateTangentialDistortion/
NumRadialDistortionCoefficients; stereoParameters(cp1,
cp2,poseCamera2) with PoseCamera2/FundamentalMatrix/
EssentialMatrix; rectifyStereoImages interp linear/
nearest/cubic, OutputView valid (default)/full,
FillValues, reprojectionMatrix; fisheyeIntrinsics /
undistortFisheyeImage (Scaramuzza model, OutputView,
ScaleFactor, FillValues); detectCheckerboardPoints file
and cell-of-files input, PartialDetections default true
with [NaN NaN] fill; triangulateMultiview(pointTracks,
cameraPoses,intrinsics); bundleAdjustment(xyzPoints,
pointTracks,cameraPoses,intrinsics); reconstructScene
(disparityMap,reprojectionMatrix) M-by-N-by-3;
extractFeatures Method Auto/SIFT/SURF/KAZE/BRISK/ORB/
FREAK/Block, BlockSize 11, FeatureSize 64/128;
insertObjectAnnotation rectangle/circle/line;
acfObjectDetector(classifier,trainingOptions) built by
trainACFObjectDetector and used via detect(detector,I);
peopleDetector pretrained deep model (weights not in
Taraz, detect errors honestly); vision.CascadeObject
Detector is the documented cascade name, the bare
cascadeObjectDetector is not; estimateStereoParameters
is absent from current MathWorks documentation and stays
rejected.

Verdicts: D1 half (class/isa/isobject/fieldnames/
properties/methods/disp/length/isempty/size and the
function forms of the three selectors; dot syntax
p.selectStrongest(1) needs an mr.py field hook and stays
pinned); D2 half (mono+stereo calibration, stereo
Parameters, rectification; estimateStereoParameters
rejected as undocumented); D3 half (extractFeatures Auto
by point class, analytic descriptors, validPoints keeps
its class; no numerical equality with MATLAB/OpenCV
descriptors claimed); D4 half (fisheye intrinsics/
undistort image+points, real cubic interpolation,
border-curve full/valid canvas; exact MATLAB canvas not
claimed); D5 half (filename, cell of filenames, rotated
board, PartialDetections NaN; severe perspective and
HighDistortion pinned); D6 half (triangulate with
stereoParameters, pointTrack, triangulateMultiview,
bundleAdjustment, reconstructScene; imageviewset/
worldpointset not built); D7 half (insertObject
Annotation, trainACFObjectDetector + detect; pretrained
people/cascade weights pinned, never fabricated);
D8 partial (MSER PixelList/PixelIdxList added; unverified
defaults and conventions labelled in compat569-fa.md).
"""
import math
import os
import tempfile
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


def lit(a):
    a = np.asarray(a, dtype=float)
    if a.ndim == 1:
        return "[" + " ".join(repr(float(x)) for x in a) \
            + "]"
    return "[" + ";".join(
        " ".join(repr(float(x)) for x in row)
        for row in a) + "]"


NEW_NAMES = (
    "selectStrongest selectUniform selectMetricThreshold "
    "estimateCameraParameters stereoParameters "
    "rectifyStereoImages fisheyeIntrinsics "
    "undistortFisheyeImage undistortFisheyePoints "
    "pointTrack triangulateMultiview bundleAdjustment "
    "reconstructScene insertObjectAnnotation "
    "acfObjectDetector trainACFObjectDetector "
    "peopleDetector peopleDetectorACF detect "
    "binaryFeatures").split()

REJECTED = (
    "estimateStereoParameters cascadeObjectDetector "
    "surfFeatures siftFeatures orbFeatures briskFeatures "
    "kazeFeatures cameraModel pinholeCamera "
    "checkerboardPoints fundamentalMatrix essentialMatrix "
    "featurePoints detectFeatures imageviewset "
    "worldpointset").split()


def board_image(deg=0, rows=6, cols=7, sq=12, bg=0.5,
                shape=(160, 180)):
    board = np.kron(
        (np.arange(rows)[:, None]
         + np.arange(cols)[None, :]) % 2,
        np.ones((sq, sq)))
    h, w = shape
    th = math.radians(deg)
    img = np.full((h, w), bg)
    yy, xx = np.mgrid[0:h, 0:w]
    dx, dy = xx - w / 2, yy - h / 2
    u = math.cos(-th) * dx - math.sin(-th) * dy \
        + cols * sq / 2
    v = math.sin(-th) * dx + math.cos(-th) * dy \
        + rows * sq / 2
    m = (u >= 0) & (u < cols * sq) & (v >= 0) \
        & (v < rows * sq)
    img[m] = board[v[m].astype(int), u[m].astype(int)]
    return img


def calib_views(seed=1, nviews=6, stereo=False):
    rng = np.random.RandomState(seed)
    world = np.array([[x * 25, y * 25] for x in range(8)
                      for y in range(6)], dtype=float)
    f = np.array([700.0, 690.0])
    pp = np.array([320.0, 240.0])
    rad = np.array([-0.1, 0.02])

    def project(R, t):
        Xc = np.column_stack(
            [world, np.zeros(len(world))]) @ R.T + t
        xn, yn = Xc[:, 0] / Xc[:, 2], Xc[:, 1] / Xc[:, 2]
        r2 = xn ** 2 + yn ** 2
        fac = 1 + rad[0] * r2 + rad[1] * r2 ** 2
        return np.column_stack(
            [f[0] * xn * fac + pp[0],
             f[1] * yn * fac + pp[1]])

    views = []
    for _ in range(nviews):
        ang = rng.uniform(-0.3, 0.3, 3)
        Rx = np.array([[1, 0, 0],
                       [0, math.cos(ang[0]),
                        -math.sin(ang[0])],
                       [0, math.sin(ang[0]),
                        math.cos(ang[0])]])
        Ry = np.array([[math.cos(ang[1]), 0,
                        math.sin(ang[1])], [0, 1, 0],
                       [-math.sin(ang[1]), 0,
                        math.cos(ang[1])]])
        Rz = np.array([[math.cos(ang[2]),
                        -math.sin(ang[2]), 0],
                       [math.sin(ang[2]),
                        math.cos(ang[2]), 0], [0, 0, 1]])
        R = Rz @ Ry @ Rx
        t = np.array([-80.0, -60.0, 600.0])
        if stereo:
            # camera 2: Xc2 = Xc1 + [-100,0,0]
            views.append((project(R, t),
                          project(R, t + [-100, 0, 0])))
        else:
            views.append(project(R, t))
    return world, views, f, pp, rad


class TestCompat569(unittest.TestCase):

    # ---------- D1: class protocol + selectors ----------
    def test_d1_class_protocol(self):
        e = env(
            "k=cameraIntrinsics([500 500],[320 240],"
            "[480 640]);c=class(k);a=isa(k,"
            "'cameraIntrinsics');o=isobject(k);"
            "p=SURFPoints([1 2;3 4;5 6],'Metric',"
            "[1;9;5]);cp=class(p);n=length(p);"
            "s=size(p);em=isempty(p);"
            "fn=fieldnames(p);pr=properties(p);"
            "me=methods(p);")
        self.assertEqual(e["c"], "cameraIntrinsics")
        self.assertTrue(bool(e["a"][0, 0]))
        self.assertTrue(bool(e["o"][0, 0]))
        self.assertEqual(e["cp"], "SURFPoints")
        self.assertEqual(e["n"][0, 0], 3)
        self.assertTrue(np.allclose(e["s"], [[3, 1]]))
        self.assertFalse(bool(e["em"][0, 0]))
        names = [str(x) for x in
                 e["fn"].flat_column_major()]
        self.assertIn("Location", names)
        self.assertNotIn("CVClass566", names)
        meth = [str(x) for x in
                e["me"].flat_column_major()]
        self.assertIn("selectStrongest", meth)

    def test_d1_selectors(self):
        e = env(
            "p=SURFPoints([1 1;50 50;99 99;10 90],"
            "'Metric',[1;9;5;3]);"
            "[q,idx]=selectStrongest(p,2);"
            "ql=q.Location;qc=class(q);"
            "[r,ridx]=selectMetricThreshold(p,5);"
            "rn=r.Count;"
            "[u,uidx]=selectUniform(p,2,[100 100]);"
            "un=u.Count;")
        self.assertTrue(np.allclose(
            e["ql"], [[50, 50], [99, 99]]))
        self.assertEqual(e["qc"], "SURFPoints")
        self.assertTrue(np.allclose(e["idx"], [[2], [3]]))
        self.assertEqual(e["rn"][0, 0], 2)
        self.assertEqual(e["un"][0, 0], 2)

    # ---------- D2: calibration / stereo ----------
    def test_d2_mono_calibration_recovers_truth(self):
        world, views, f, pp, rad = calib_views()
        src = ("w=" + lit(world) + ";ip=cat(3,"
               + ",".join(lit(v) for v in views)
               + ");[cp,used,ee]=estimateCameraParameters"
                 "(ip,w,'ImageSize',[480 640]);"
                 "fl=cp.FocalLength;pr=cp.PrincipalPoint;"
                 "rd=cp.RadialDistortion;"
                 "me=cp.MeanReprojectionError;")
        e = env(src)
        self.assertTrue(np.allclose(e["fl"], [f],
                                    atol=1.0))
        self.assertTrue(np.allclose(e["pr"], [pp],
                                    atol=1.0))
        self.assertTrue(np.allclose(e["rd"], [rad],
                                    atol=0.01))
        self.assertLess(e["me"][0, 0], 0.01)
        self.assertTrue(np.all(e["used"]))

    def test_d2_stereo_calibration_and_rectify(self):
        world, pairs, f, pp, rad = calib_views(stereo=True)
        left = [p[0] for p in pairs]
        right = [p[1] for p in pairs]
        src = ("w=" + lit(world)
               + ";i1=cat(3," + ",".join(lit(v)
                                         for v in left)
               + ");i2=cat(3," + ",".join(lit(v)
                                          for v in right)
               + ");ip=cat(4,i1,i2);"
                 "[sp,used,ee]=estimateCameraParameters"
                 "(ip,w,'ImageSize',[480 640]);"
                 "t2=sp.TranslationOfCamera2;"
                 "fl=sp.CameraParameters1.FocalLength;"
                 "F=sp.FundamentalMatrix;"
                 "[J1,J2,Q]=rectifyStereoImages("
                 "ones(480,640),ones(480,640),sp);"
                 "qs=size(Q);")
        e = env(src)
        self.assertTrue(np.allclose(e["fl"], [f],
                                    atol=2.0))
        # planted baseline 100 along x (sign per the
        # Xc2 = R Xc1 + t convention)
        self.assertAlmostEqual(abs(e["t2"][0, 0]), 100.0,
                               delta=2.0)
        self.assertTrue(np.allclose(e["qs"], [[4, 4]]))
        self.assertTrue(np.all(np.isfinite(e["F"])))

    def test_d2_stereo_parameters_pose(self):
        e = env(
            "k=cameraIntrinsics([500 500],[320 240],"
            "[480 640]);"
            "cp=cameraParameters('Intrinsics',k);"
            "sp=stereoParameters(cp,cp,"
            "rigidtform3d(eye(3),[-100 0 0]));"
            "c=class(sp);t=sp.TranslationOfCamera2;"
            "E=sp.EssentialMatrix;")
        self.assertEqual(e["c"], "stereoParameters")
        self.assertTrue(np.allclose(e["t"],
                                    [[-100, 0, 0]]))
        self.assertTrue(np.allclose(
            e["E"], [[0, 0, 0], [0, 0, 100],
                     [0, -100, 0]], atol=1e-9))

    # ---------- D3: extractFeatures ----------
    def test_d3_extract_features_methods(self):
        e = env(
            "I=zeros(64,64);I(28:36,28:36)=1;"
            "I(10:14,44:50)=0.7;"
            "p=detectSURFFeatures(I,'MetricThreshold',1);"
            "[f,vp]=extractFeatures(I,p);"
            "fn=size(f,1);fd=size(f,2);vc=class(vp);"
            "vn=vp.Count;"
            "[f2,vp2]=extractFeatures(I,p,'Method',"
            "'SIFT');d2=size(f2,2);"
            "[f3,vp3]=extractFeatures(I,p,'Method',"
            "'ORB');c3=class(f3);n3=f3.NumFeatures;"
            "b3=size(f3.Features,2);"
            "[f4,vp4]=extractFeatures(I,p,'Method',"
            "'Block');d4=size(f4,2);")
        self.assertGreater(e["fn"][0, 0], 0)
        self.assertEqual(e["fd"][0, 0], 64)
        self.assertEqual(e["vc"], "SURFPoints")
        self.assertEqual(e["vn"][0, 0], e["fn"][0, 0])
        self.assertEqual(e["d2"][0, 0], 64)
        self.assertEqual(e["c3"], "binaryFeatures")
        self.assertEqual(e["b3"][0, 0], 32)
        self.assertGreater(e["d4"][0, 0], 0)

    # ---------- D4: fisheye + cubic + canvas ----------
    def test_d4_fisheye_and_cubic(self):
        e = env(
            "fi=fisheyeIntrinsics([300 0 -0.001 0],"
            "[320 240],[480 640]);c=class(fi);"
            "[p,cam]=undistortFisheyePoints([420 240],fi);"
            "J=undistortFisheyeImage(ones(64,64),"
            "fisheyeIntrinsics([32 0 0 0],[32 32],"
            "[64 64]));jc=J(32,32);"
            "k=cameraIntrinsics([100 100],[32 32],"
            "[64 64],'RadialDistortion',[-0.2 0]);"
            "I=zeros(64,64);I(30:34,:)=1;"
            "Jb=undistortImage(I,k,'bilinear');"
            "Jc=undistortImage(I,k,'cubic');"
            "d=max(max(abs(Jb-Jc)));"
            "Jf=undistortImage(I,k,'OutputView','full');"
            "sf=size(Jf);"
            "Jv=undistortImage(I,k,'OutputView','valid');"
            "sv=size(Jv);")
        self.assertEqual(e["c"], "fisheyeIntrinsics")
        self.assertGreater(e["p"][0, 0], 420)
        self.assertAlmostEqual(e["jc"][0, 0], 1.0,
                               places=9)
        self.assertGreater(e["d"][0, 0], 1e-4)
        self.assertGreaterEqual(e["sf"][0, 0], 64)
        self.assertLessEqual(e["sv"][0, 0], 64)

    # ---------- D5: checkerboard ----------
    def test_d5_rotated_and_partial(self):
        img = board_image(deg=-15)
        e = env("I=" + lit(img)
                + ";[p,bs,used]=detectCheckerboardPoints"
                  "(I);")
        self.assertTrue(np.allclose(e["bs"], [[6, 7]]))
        self.assertEqual(len(e["p"]), 30)
        self.assertFalse(np.isnan(e["p"]).any())
        # occlude one corner region: partial NaN fill
        img2 = board_image(deg=-15)
        img2[0:50, 100:180] = 0.5
        e2 = env("I=" + lit(img2)
                 + ";[p,bs]=detectCheckerboardPoints(I);")
        self.assertEqual(len(e2["p"]), 30)
        self.assertTrue(np.isnan(e2["p"]).any())

    def test_d5_filename_and_cell(self):
        img = board_image(deg=10)
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "board.pgm")
            with open(path, "wb") as fh:
                fh.write(b"P5\n180 160\n255\n")
                fh.write((img * 255).astype(np.uint8)
                         .tobytes())
            e = env("[p,bs,used]="
                    "detectCheckerboardPoints('"
                    + path + "');")
            self.assertTrue(np.allclose(e["bs"],
                                        [[6, 7]]))
            self.assertEqual(len(e["p"]), 30)
            e2 = env("[p,bs,used]="
                     "detectCheckerboardPoints({'" + path
                     + "'});")
            self.assertEqual(e2["p"].shape, (30, 2, 1))
            self.assertTrue(bool(e2["used"][0, 0]))

    # ---------- D6: multiview / bundle / scene ----------
    def test_d6_triangulate_stereo_and_multiview(self):
        e = env(
            "k=cameraIntrinsics([500 500],[320 240],"
            "[480 640]);"
            "cp=cameraParameters('Intrinsics',k);"
            "sp=stereoParameters(cp,cp,"
            "rigidtform3d(eye(3),[-1 0 0]));"
            "[w,err]=triangulate([320 240],[270 240],sp);"
            "t={pointTrack([1 2],[320 240;270 240])};"
            "poses=struct('ViewId',{1;2},'Orientation',"
            "{eye(3);eye(3)},'Location',"
            "{[0 0 0];[1 0 0]});"
            "[w2,e2,v2]=triangulateMultiview(t,poses,k);")
        self.assertTrue(np.allclose(e["w"], [[0, 0, 10]],
                                    atol=1e-6))
        self.assertTrue(np.allclose(e["w2"], [[0, 0, 10]],
                                    atol=1e-6))
        self.assertTrue(bool(e["v2"][0, 0]))

    def test_d6_bundle_adjustment_reduces_error(self):
        # two points, two cameras, perturbed start
        e = env(
            "k=cameraIntrinsics([500 500],[320 240],"
            "[480 640]);"
            "t={pointTrack([1 2],[320 240;270 240]);"
            "pointTrack([1 2],[370 240;320 240]);"
            "pointTrack([1 2],[320 290;270 290]);"
            "pointTrack([1 2],[420 190;370 190])};"
            "poses=struct('ViewId',{1;2},'Orientation',"
            "{eye(3);eye(3)},'Location',"
            "{[0 0 0];[1.05 0.02 0]});"
            "[w,rp,err]=bundleAdjustment("
            "[0.1 0.05 9.5;1.1 -0.05 10.5;"
            "0.05 1.05 9.6;2.05 -0.95 10.4],t,poses,k,"
            "'FixedViewId',1);")
        # scale gauge is free (camera-2 translation
        # magnitude), so assert ray directions and
        # reprojection error, not absolute scale
        truth = np.array([[0, 0, 10], [1, 0, 10],
                          [0, 1, 10], [2, -1, 10]],
                         dtype=float)
        self.assertTrue(np.allclose(
            e["w"] / e["w"][:, 2:3],
            truth / truth[:, 2:3], atol=0.01))
        self.assertLess(float(np.max(e["err"])), 0.01)

    def test_d6_reconstruct_scene(self):
        e = env(
            "Q=[1 0 0 -32;0 1 0 -32;0 0 0 5;"
            "0 0 0.01 0];"
            "xyz=reconstructScene(10*ones(4,4),Q);"
            "z=xyz(1,1,3);s=size(xyz);")
        self.assertAlmostEqual(e["z"][0, 0], 50.0,
                               places=9)
        self.assertTrue(np.allclose(e["s"], [[4, 4, 3]]))

    # ---------- D7: annotation + ACF ----------
    def test_d7_annotation_and_acf(self):
        e = env(
            "J=insertObjectAnnotation(zeros(60,60,3),"
            "'rectangle',[10 10 20 20],'obj','Color',"
            "'red');r=J(10,10,1);g=J(10,10,2);"
            "I=zeros(80,80);I(20:50,20:50)=1;"
            "I(24:28,24:46)=0;"
            "d=trainACFObjectDetector("
            "{I,[20 20 31 31]});c=class(d);"
            "[b,sc]=detect(d,I);n=size(b,1);")
        self.assertEqual(e["r"][0, 0], 1.0)
        self.assertEqual(e["g"][0, 0], 0.0)
        self.assertEqual(e["c"], "acfObjectDetector")
        self.assertGreaterEqual(e["n"][0, 0], 1)
        b = e["b"]
        ious = []
        for row in b:
            x0 = max(row[0], 20)
            y0 = max(row[1], 20)
            x1 = min(row[0] + row[2], 51)
            y1 = min(row[1] + row[3], 51)
            inter = max(x1 - x0, 0) * max(y1 - y0, 0)
            union = row[2] * row[3] + 31 * 31 - inter
            ious.append(inter / union)
        self.assertGreater(max(ious), 0.3)

    def test_d7_pretrained_detect_errors_honestly(self):
        with self.assertRaises(Exception):
            env("d=peopleDetector();[b,sc]=detect(d,"
                "zeros(64,64));")
        with self.assertRaises(Exception):
            env("d=peopleDetectorACF();[b,sc]=detect(d,"
                "zeros(64,64));")

    # ---------- D8: MSER PixelList ----------
    def test_d8_mser_pixel_list(self):
        e = env(
            "I=zeros(64,64);I(20:40,20:40)=1;"
            "[r,cc]=detectMSERFeatures(I);"
            "pl=r.PixelList;idx=cc.PixelIdxList;")
        self.assertTrue(len(e["pl"]) >= 1)
        self.assertTrue(len(e["idx"]) >= 1)

    # ---------- existence / rejection / help ----------
    def test_exist_and_rejected(self):
        src = "".join(
            f"a{i}=exist('{n}');"
            for i, n in enumerate(NEW_NAMES))
        src += "".join(
            f"b{i}=exist('{n}');"
            for i, n in enumerate(REJECTED))
        e = env(src)
        for i, n in enumerate(NEW_NAMES):
            self.assertEqual(e[f"a{i}"][0, 0], 5, n)
        for i, n in enumerate(REJECTED):
            self.assertEqual(e[f"b{i}"][0, 0], 0, n)

    def test_help_examples_run(self):
        for n in NEW_NAMES:
            h = mr.BUILTIN_HELP[n]
            self.assertIn("مثال:", h, n)
            ex = h.split("مثال:", 1)[1].strip() \
                .splitlines()[0]
            env(ex)

    def test_invalid_inputs(self):
        bad = [
            "p=SURFPoints([1 2],'Metric',[1]);"
            "q=selectStrongest(p,0);",
            "fi=fisheyeIntrinsics([300 0],[320 240],"
            "[480 640]);",
            "sp=stereoParameters(1,2,3);",
            "[p,bs]=detectCheckerboardPoints("
            "'/nonexistent/board.png');",
            "d=detect(1,zeros(8,8));",
            "xyz=reconstructScene(ones(4,4),eye(3));",
            "J=insertObjectAnnotation(zeros(8,8),"
            "'triangle',[1 1 2 2],'x');",
        ]
        for src in bad:
            with self.assertRaises(Exception, msg=src):
                env(src)

    # ---------- seeded fuzz vs analytic references ----
    def test_seeded_fuzz(self):
        rng = np.random.RandomState(569)
        cases = 0
        elements = 0
        mismatches = 0
        for trial in range(40):
            # selectors vs sorted-metric reference
            n = int(rng.randint(3, 12))
            loc = rng.uniform(0, 100, (n, 2))
            metric = rng.uniform(0, 10, n)
            k = int(rng.randint(1, n + 1))
            e = env(
                "p=SURFPoints(" + lit(loc)
                + ",'Metric'," + lit(metric.reshape(-1, 1))
                + f");[q,idx]=selectStrongest(p,{k});"
                  "ql=q.Location;")
            ref_idx = np.argsort(-metric,
                                 kind="stable")[:k]
            cases += 1
            elements += 2 * k + k
            if not np.allclose(e["ql"], loc[ref_idx]):
                mismatches += 1
            if not np.allclose(e["idx"].ravel(),
                               ref_idx + 1):
                mismatches += 1
            # stereo triangulate vs analytic depth
            f = float(rng.uniform(300, 800))
            base = float(rng.uniform(0.5, 2.0))
            z = float(rng.uniform(2, 20))
            x = float(rng.uniform(-1, 1))
            y = float(rng.uniform(-1, 1))
            u1 = f * x / z + 320
            v1 = f * y / z + 240
            u2 = f * (x - base) / z + 320
            e = env(
                f"k=cameraIntrinsics([{f} {f}],[320 240],"
                "[480 640]);"
                "cp=cameraParameters('Intrinsics',k);"
                f"sp=stereoParameters(cp,cp,"
                f"rigidtform3d(eye(3),[{-base} 0 0]));"
                f"w=triangulate([{u1} {v1}],[{u2} {v1}],"
                "sp);")
            cases += 1
            elements += 3
            if not np.allclose(e["w"], [[x, y, z]],
                               atol=1e-6):
                mismatches += 1
            # reconstructScene vs Q reference
            disp = rng.uniform(1, 50, (5, 6))
            Q = np.array([[1, 0, 0, -3], [0, 1, 0, -2],
                          [0, 0, 0, f],
                          [0, 0, -1.0 / base, 0]])
            e = env("xyz=reconstructScene(" + lit(disp)
                    + "," + lit(Q) + ");")
            ref = np.zeros((5, 6, 3))
            for r in range(5):
                for c in range(6):
                    vec = Q @ [c + 1, r + 1, disp[r, c], 1]
                    ref[r, c] = vec[:3] / vec[3]
            cases += 1
            elements += ref.size
            if not np.allclose(e["xyz"], ref, atol=1e-9):
                mismatches += 1
        print(f"compat569 fuzz: {cases} cases, "
              f"{elements} elements, "
              f"{mismatches} mismatches")
        self.assertEqual(mismatches, 0)

    # ---------- pinned remainders ----------
    @unittest.expectedFailure
    def test_d1b_dot_syntax_pinned(self):
        e = env("p=SURFPoints([1 2;3 4],'Metric',[1;9]);"
                "q=p.selectStrongest(1);x=q.Location;")
        self.assertTrue(np.allclose(e["x"], [[3, 4]]))

    @unittest.expectedFailure
    def test_d5b_high_distortion_pinned(self):
        # severe perspective board: documented
        # HighDistortion route is not built
        img = board_image(deg=40, sq=8, shape=(120, 140))
        e = env("I=" + lit(img)
                + ";[p,bs]=detectCheckerboardPoints(I,"
                  "'HighDistortion',true);")
        self.assertTrue(np.allclose(e["bs"], [[6, 7]]))
        self.assertFalse(np.isnan(e["p"]).any())

    @unittest.expectedFailure
    def test_d7b_pretrained_weights_pinned(self):
        e = env("d=peopleDetector();"
                "[b,sc]=detect(d,zeros(64,64));"
                "n=size(b,1);")
        self.assertGreaterEqual(e["n"][0, 0], 0)


if __name__ == "__main__":
    unittest.main()
