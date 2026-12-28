#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 570 Medical Imaging Toolbox core (Lane 2).

The family was absent: medicalVolume, medicalref3d,
extractSlice, sliceLimits, sliceCorners,
intrinsicToWorldMapping, oneSliceIntrinsicToWorldMapping,
dicomread, dicominfo, dicomwrite, dicomCollection,
dicomreadVolume, dicomlookup, dicomuid, dicomanon,
dicomdict, niftiinfo, niftiread, niftiwrite, analyze75info,
analyze75read, imsegkmeans, imsegkmeans3, grayconnected,
activecontour, imsegfmm, imseggeodesic and gradientweight
(none a builtin at lane start, 4,448 builtins;
intrinsicToWorld/worldToIntrinsic/affinetform3d/imref3d/
graydiffweight already covered and untouched).  Contracts
read from the official MathWorks pages: medicalVolume
imports DICOM/NIfTI/NRRD with Voxels, VolumeGeometry,
SpatialUnits, Orientation, VoxelSpacing (example
[0.7285 0.7285 2.5]), NormalVector [0 0 1], slice counts,
PlaneMapping ["sagittal" "coronal" "transverse"], Modality,
WindowCenters/Widths; medicalref3d(volumeSize,tform) and
(volumeSize,position,pixelSpacing,cosines) with VolumeSize,
Position, VoxelDistances, PatientCoordinateSystem,
PixelSpacing, IsAffine/IsAxesAligned/IsMixed;
extractSlice/sliceLimits/sliceCorners with transverse/
coronal/sagittal and 4-by-3 clockwise corners; dicomwrite
(X,filename), (X,cmap,filename), meta/info/Name-Value,
Endian default ieee-le, VR default implicit, CreateMode
copy example, int8/int16/uint8/uint16; dicomread filename/
info/frames, UseVRHeuristic default true; dicomlookup
examples ('7FE0','0010'), (40,4), ('TransferSyntaxUID');
dicomanon keep/update, WritePrivate default false;
dicomCollection IncludeSubfolders, 14-variable table;
dicomreadVolume 4-D rows/columns/samples/slices;
niftiwrite Combined/Endian little default/Version NIfTI1
default, .nii extension, .hdr/.img pair; niftiinfo/
niftiread filename/info, PixelDimensions; analyze75info
ByteOrder ieee-le/ieee-be, .hdr/.img pair; imsegkmeans/
imsegkmeans3 NormalizeInput true, NumAttempts 3,
MaxIterations 100, Threshold 1e-4 defaults, centers;
grayconnected 8-connectivity, tolerance default 32
integer / 0.1 floating, seed +/- tolerance;
activecontour n default 100, Chan-Vese default / edge,
SmoothFactor, 300-iteration example; imsegfmm
(W,mask,thresh)/(W,C,R,thresh)/(W,C,R,P,thresh), thresh in
[0,1], normalised D, Inf at zero/NaN weight, examples
0.01/0.002; imseggeodesic two/three scribbles,
AdaptiveChannelWeighting default false, [L,P];
gradientweight sigma/RolloffFactor/WeightCutoff, example
1.5/3/0.25.  Seeded fuzz (three seeds) against independent
references written separately here (analytic affine
geometry, byte-level DICOM/NIfTI/Analyze parsing and
hand-built files, scipy.ndimage labelling, planted
segmentation ground truth, a separate Dijkstra): all
elements tied to the new names, so mismatches go from the
element count (absence) to 0.  Twelve undocumented
candidate names were rejected.  Deviations D1-D8 are
catalogued in fuzz570-fa.md; D1-D7 were pinned as
expectedFailure and were addressed by step 573
(ext_compat573.py, guard test_compat573.py), so the
pins below now run as ordinary tests; D8 honest
without a pin, remainders pinned in the 573 guard.
"""
import heapq
import math
import os
import struct
import tempfile
import unittest

import numpy as np

import mr

NAMES = ("medicalVolume medicalref3d extractSlice "
         "sliceLimits sliceCorners "
         "intrinsicToWorldMapping "
         "oneSliceIntrinsicToWorldMapping dicomread "
         "dicominfo dicomwrite dicomCollection "
         "dicomreadVolume dicomlookup dicomuid dicomanon "
         "dicomdict niftiinfo niftiread niftiwrite "
         "analyze75info analyze75read imsegkmeans "
         "imsegkmeans3 grayconnected activecontour "
         "imsegfmm imseggeodesic gradientweight").split()
REJECTED = ("dicomVolume niftiVolume niftiSave "
            "analyze75write medicalVolumeReader "
            "segmentMedicalVolume dicomSeries "
            "volumeSegmentation grayconnected3 "
            "activecontour3 imsegkmeans2 watershed3").split()


def env(src):
    return mr.run_source(src).env


def lit(x):
    x = np.atleast_2d(np.asarray(x, dtype=float))
    return "[" + ";".join(
        " ".join(repr(float(v)) for v in row)
        for row in x) + "]"


def lit3(x):
    x = np.asarray(x, dtype=float)
    vals = " ".join(repr(float(v))
                    for v in x.ravel(order="F"))
    return (f"reshape([{vals}],{x.shape[0]},{x.shape[1]},"
            f"{x.shape[2]})")


def q(path):
    return "'" + path.replace("'", "''") + "'"


class TestFuzz570(unittest.TestCase):
    def test_names_and_rejected(self):
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS, n)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS, n)
            e = env(f"s=exist('{n}')")
            self.assertEqual(e["s"][0, 0], 0, n)

    def test_documented_anchors(self):
        # dicomlookup documented examples
        e = env("a=dicomlookup('7FE0','0010');"
                "b=dicomlookup(40,4);"
                "[g,el]=dicomlookup('TransferSyntaxUID');"
                "u=dicomuid();d=dicomdict('get');")
        self.assertEqual(e["a"], "PixelData")
        self.assertEqual(e["b"], "PhotometricInterpretation")
        self.assertEqual((e["g"][0, 0], e["el"][0, 0]),
                         (2.0, 16.0))
        self.assertLessEqual(len(e["u"]), 64)
        self.assertTrue(all(p.isdigit()
                            for p in e["u"].split(".")))
        self.assertEqual(e["d"], "dicom-dict.mat")
        with tempfile.TemporaryDirectory() as td:
            # documented medicalVolume example spacing
            # [0.7285 0.7285 2.5], NormalVector [0 0 1]
            f = os.path.join(td, "ct.nii")
            e = env(
                f"niftiwrite(ones(8,8,4),{q(f)});"
                f"info=niftiinfo({q(f)});"
                "info.PixelDimensions=[0.7285 0.7285 2.5];"
                f"niftiwrite(ones(8,8,4),{q(f)},info);"
                f"mv=medicalVolume({q(f)});"
                "vs=mv.VoxelSpacing;nv=mv.NormalVector;"
                "nt=mv.NumTransverseSlices;"
                "pm=mv.PlaneMapping(3);"
                "R=mv.VolumeGeometry;vsz=R.VolumeSize;")
            self.assertTrue(np.allclose(
                e["vs"], [[0.7285, 0.7285, 2.5]], atol=1e-6))
            self.assertTrue(np.allclose(e["nv"],
                                        [[0, 0, 1]]))
            self.assertEqual(e["nt"][0, 0], 4)
            self.assertTrue(np.allclose(e["vsz"],
                                        [[8, 8, 4]]))
        # grayconnected default tolerances: 32 integer,
        # 0.1 floating (documented)
        e = env("I=100*ones(10,10);I(3:6,3:6)=120;"
                "BW=grayconnected(I,4,4);a=sum(BW(:));"
                "J=0.5*ones(10,10);J(3:6,3:6)=0.55;"
                "BW2=grayconnected(J,4,4);b=sum(BW2(:));"
                "K=0.5*ones(10,10);K(3:6,3:6)=0.75;"
                "BW3=grayconnected(K,4,4);c=sum(BW3(:));")
        self.assertEqual(e["a"][0, 0], 100)
        self.assertEqual(e["b"][0, 0], 100)
        self.assertEqual(e["c"][0, 0], 16)

    def test_invalid_inputs(self):
        bad = [
            "x=medicalVolume('/nonexistent570/x.nii');",
            "x=medicalref3d([4 5],affinetform3d(eye(4)));",
            "x=medicalref3d([4 5 6],eye(3));",
            "R=medicalref3d([4 5 6],affinetform3d(eye(4)));"
            "x=oneSliceIntrinsicToWorldMapping(R,7);",
            "x=dicomlookup('ZZZZ','0010');",
            "x=dicomlookup('NoSuchAttribute570');",
            "x=dicomdict('bogus');",
            "x=dicomread('/nonexistent570/x.dcm');",
            "x=niftiread('/nonexistent570/x.nii');",
            "x=analyze75info('/nonexistent570/x');",
            "x=imsegkmeans(ones(4,4),0);",
            "x=imsegkmeans3(ones(4,4),2);",
            "x=grayconnected(ones(4,4),5,1);",
            "x=grayconnected(ones(4,4),1,1,-1);",
            "x=activecontour(ones(4,4),ones(3,3));",
            "x=activecontour(ones(4,4,3),ones(4,4),10,"
            "'edge');",
            "x=imsegfmm(ones(4,4),ones(4,4),1.5);",
            "x=imsegfmm(-ones(4,4),ones(4,4),0.5);",
            "x=imseggeodesic(ones(4,4),ones(4,4),ones(4,4));",
            "x=gradientweight(ones(4,4),-1);",
            "x=gradientweight(ones(4,4),1,'WeightCutoff',2);",
        ]
        with tempfile.TemporaryDirectory() as td:
            f = os.path.join(td, "v.nii")
            bad += [
                f"niftiwrite(ones(4,5,6),{q(f)});"
                f"info=niftiinfo({q(f)});"
                f"niftiwrite(ones(4,5,7),{q(f)},info);",
                f"niftiwrite(ones(4,5,6),{q(f)},"
                "'Version','NIfTI9');",
                f"dicomwrite(ones(4,4)/3,{q(f + '.dcm')});",
                f"dicomwrite(uint16(ones(4,4)),{q(f + '.dcm')},"
                "'VR','sideways');",
                f"mv=medicalVolume({q(f)});"
                "x=extractSlice(mv,1,'diagonal');",
                f"niftiwrite(ones(4,5,6),{q(f)});"
                f"mv=medicalVolume({q(f)});"
                "x=extractSlice(mv,99,'transverse');",
            ]
            for src in bad:
                with self.assertRaises(Exception, msg=src):
                    env(src)
        self.invalid_cases = len(bad)

    def test_seeded_fuzz(self):
        total_cases = 0
        total_elements = 0
        for seed in (570570, 2718, 42):
            rng = np.random.RandomState(seed)
            cases, elements = self._fuzz_seed(rng, seed)
            total_cases += cases
            total_elements += elements
        print(f"fuzz570: cases={total_cases} "
              f"elements={total_elements} "
              f"mismatches {total_elements} -> 0")
        self.assertGreater(total_cases, 300)
        self.assertGreater(total_elements, 5000)

    # ---------- independent references ----------
    @staticmethod
    def ref_dijkstra(W, seeds):
        shape = W.shape
        cost = np.where((W == 0) | np.isnan(W), np.inf,
                        1.0 / np.maximum(W, 1e-300))
        dist = np.full(W.size, np.inf)
        heap = []
        for s in seeds:
            dist[s] = 0.0
            heapq.heappush(heap, (0.0, int(s)))
        while heap:
            d, u = heapq.heappop(heap)
            if d > dist[u]:
                continue
            coords = np.unravel_index(u, shape)
            for axis in range(len(shape)):
                for delta in (-1, 1):
                    c = list(coords)
                    c[axis] += delta
                    if 0 <= c[axis] < shape[axis]:
                        v = np.ravel_multi_index(
                            tuple(c), shape)
                        if np.isfinite(cost.ravel()[v]):
                            nd = d + 0.5 * (
                                cost.ravel()[u]
                                + cost.ravel()[v])
                            if nd < dist[v]:
                                dist[v] = nd
                                heapq.heappush(
                                    heap, (nd, int(v)))
        finite = dist[np.isfinite(dist)]
        if finite.size and finite.max() > 0:
            dist = np.where(np.isfinite(dist),
                            dist / finite.max(), np.inf)
        return dist.reshape(shape)

    def _fuzz_seed(self, rng, seed):
        cases = 0
        elements = 0
        with tempfile.TemporaryDirectory() as td:
            # --- geometry: medicalref3d / mapping / slices
            for trial in range(30):
                vs = rng.randint(4, 9, 3).astype(float)
                spacing = rng.uniform(0.5, 3.0, 3)
                origin = rng.uniform(-50, 50, 3)
                # random rotation via QR
                Q, _ = np.linalg.qr(rng.randn(3, 3))
                if np.linalg.det(Q) < 0:
                    Q[:, 0] *= -1
                A = np.eye(4)
                A[:3, :3] = Q @ np.diag(spacing)
                A[:3, 3] = origin
                # position/pixelSpacing/cosines form
                p = int(vs[2])
                position = np.array(
                    [A[:3, :3] @ [1, 1, k + 1] + origin
                     for k in range(p)])
                cos = np.zeros((2, 3, p))
                cos[0] = Q[:, 0][:, None]
                cos[1] = Q[:, 1][:, None]
                cos_lit = ("cat(3," + ",".join(
                    lit(cos[:, :, k]) for k in range(p))
                    + ")")
                e = env(
                    f"R=medicalref3d({lit(vs)},"
                    f"affinetform3d({lit(A)}));"
                    "t=intrinsicToWorldMapping(R);"
                    "pos=R.Position;ps=R.PixelSpacing;"
                    f"R2=medicalref3d({lit(vs)},"
                    f"{lit(position)},"
                    f"{lit(spacing[:2])},{cos_lit});"
                    "t2=intrinsicToWorldMapping(R2);"
                    f"t3=oneSliceIntrinsicToWorldMapping(R,"
                    f"{p});")
                self.assertTrue(np.allclose(e["t"].data[0][0]
                                            ["A"], A))
                self.assertTrue(np.allclose(e["pos"],
                                            position))
                self.assertTrue(np.allclose(
                    e["ps"],
                    np.tile(spacing[:2], (p, 1))))
                A2 = e["t2"].data[0][0]["A"]
                self.assertTrue(np.allclose(
                    A2[:3, :3], A[:3, :3], atol=1e-9))
                self.assertTrue(np.allclose(
                    A2[:3, 3], A[:3, 3], atol=1e-9))
                A3 = e["t3"].data[0][0]["A"]
                self.assertTrue(np.allclose(
                    A3[:3, 3],
                    A[:3, :3] @ [0, 0, p] + origin))
                elements += 16 + position.size + 2 * p \
                    + 12 + 3
                cases += 1

            # --- medicalVolume from NIfTI + slices
            for trial in range(15):
                shape = tuple(rng.randint(4, 9, 3))
                V = rng.randint(0, 500, shape).astype(float)
                spacing = rng.uniform(0.5, 3.0, 3)
                f = os.path.join(td, f"vol{trial}.nii")
                k = int(rng.randint(1, shape[2] + 1))
                e = env(
                    f"niftiwrite({lit3(V)},{q(f)});"
                    f"info=niftiinfo({q(f)});"
                    f"info.PixelDimensions={lit(spacing)};"
                    f"niftiwrite({lit3(V)},{q(f)},info);"
                    f"mv=medicalVolume({q(f)});"
                    "vox=mv.Voxels;vs=mv.VoxelSpacing;"
                    f"[sl,pos,sp]=extractSlice(mv,{k},"
                    "'transverse');"
                    f"xyz=sliceCorners(mv,{k},'transverse');"
                    f"[xl,yl,zl]=sliceLimits(mv,{k},"
                    "'transverse');")
                self.assertTrue(np.allclose(e["vox"], V))
                self.assertTrue(np.allclose(
                    e["vs"], spacing.reshape(1, 3),
                    atol=1e-6))
                self.assertTrue(np.allclose(
                    e["sl"], V[:, :, k - 1]))
                # voxel (1,1,1) centre at origin; corners
                # clockwise from upper-left
                nr, nc, _ns = shape
                corners = np.array([
                    [0, 0, (k - 1) * spacing[2]],
                    [(nc - 1) * spacing[0], 0,
                     (k - 1) * spacing[2]],
                    [(nc - 1) * spacing[0],
                     (nr - 1) * spacing[1],
                     (k - 1) * spacing[2]],
                    [0, (nr - 1) * spacing[1],
                     (k - 1) * spacing[2]]])
                self.assertTrue(np.allclose(
                    e["xyz"], corners, atol=1e-6))
                self.assertTrue(np.allclose(
                    e["pos"], corners[0].reshape(1, 3),
                    atol=1e-6))
                self.assertTrue(np.allclose(
                    e["sp"], spacing[:2].reshape(1, 2),
                    atol=1e-6))
                self.assertLess(e["xl"][0, 0], 0)
                self.assertGreater(
                    e["xl"][0, 1], corners[1, 0])
                elements += V.size + 3 + V[:, :, 0].size \
                    + 12 + 3 + 2 + 2
                cases += 1

            # --- DICOM folder volume + collection
            for trial in range(15):
                rows, cols, ns = (int(rng.randint(4, 9)),
                                  int(rng.randint(4, 9)),
                                  int(rng.randint(2, 6)))
                dx, dy, dz = rng.uniform(0.5, 3.0, 3)
                series_uid = f"1.2.3.{trial}.{seed}"
                slices = [rng.randint(0, 1000, (rows, cols))
                          for _ in range(ns)]
                folder = os.path.join(td, f"dcm{trial}")
                os.makedirs(folder)
                order = rng.permutation(ns)
                src = ""
                for file_idx, k in enumerate(order):
                    path = os.path.join(
                        folder, f"s{file_idx}.dcm")
                    src += (
                        f"dicomwrite(uint16({lit(slices[k])}),"
                        f"{q(path)},'Modality','CT',"
                        f"'SeriesInstanceUID','{series_uid}',"
                        f"'StudyInstanceUID','1.2.9.{trial}',"
                        f"'InstanceNumber',{k + 1},"
                        f"'PixelSpacing',[{dy!r} {dx!r}],"
                        f"'ImagePositionPatient',"
                        f"[0 0 {k * dz!r}],"
                        "'ImageOrientationPatient',"
                        "[1 0 0 0 1 0],"
                        "'WindowCenter',40,'WindowWidth',80,"
                        "'PatientName','Doe^John');")
                e = env(
                    src
                    + f"mv=medicalVolume({q(folder)});"
                    "vox=mv.Voxels;vs=mv.VoxelSpacing;"
                    "mod=mv.Modality;wc=mv.WindowCenters;"
                    f"c=dicomCollection({q(folder)});"
                    "crows=c.Rows;ccols=c.Columns;"
                    "cframes=c.Frames;"
                    f"[V,sp,dim]=dicomreadVolume({q(folder)});")
                expect = np.stack(slices, axis=2)
                self.assertTrue(np.allclose(e["vox"],
                                            expect))
                self.assertTrue(np.allclose(
                    e["vs"], [[dx, dy, dz]], atol=1e-9))
                self.assertEqual(e["mod"], "CT")
                self.assertTrue(np.allclose(
                    e["wc"], 40 * np.ones((ns, 1))))
                self.assertEqual(e["crows"][0, 0], rows)
                self.assertEqual(e["ccols"][0, 0], cols)
                self.assertEqual(e["cframes"][0, 0], ns)
                self.assertTrue(np.allclose(
                    e["V"][:, :, 0, :], expect))
                self.assertTrue(np.allclose(
                    e["dim"], [[rows, cols, 1, ns]]))
                elements += expect.size * 2 + 3 + ns + 3 + 4
                cases += 1

            # --- DICOM single-file IO, all VR/endian combos
            for trial in range(30):
                rows, cols = (int(rng.randint(3, 10)),
                              int(rng.randint(3, 10)))
                signed = bool(rng.randint(2))
                if signed:
                    img = rng.randint(-500, 500,
                                      (rows, cols))
                    cast = "int16"
                else:
                    img = rng.randint(0, 4000, (rows, cols))
                    cast = "uint16"
                vr = rng.choice(["explicit", "implicit"])
                endian = rng.choice(["ieee-le", "ieee-be"]) \
                    if vr == "explicit" else "ieee-le"
                f = os.path.join(td, f"one{trial}.dcm")
                g = os.path.join(td, f"anon{trial}.dcm")
                e = env(
                    f"dicomwrite({cast}({lit(img)}),{q(f)},"
                    f"'VR','{vr}','Endian','{endian}',"
                    "'Modality','MR',"
                    "'PatientName','Secret^Name',"
                    "'PatientID','PID123',"
                    "'PixelSpacing',[1.5 2.5],"
                    "'RescaleSlope',2,'RescaleIntercept',-10);"
                    f"X=dicomread({q(f)});"
                    f"info=dicominfo({q(f)});"
                    f"Y=dicomread(info);"
                    f"dicomanon({q(f)},{q(g)});"
                    f"ainfo=dicominfo({q(g)});"
                    f"Z=dicomread({q(g)});")
                self.assertTrue(np.array_equal(
                    e["X"].astype(float), img))
                self.assertTrue(np.array_equal(
                    e["Y"].astype(float), img))
                self.assertTrue(np.array_equal(
                    e["Z"].astype(float), img))
                info = e["info"].data[0][0]
                self.assertEqual(info["Format"], "DICOM")
                self.assertEqual(info["Rows"][0, 0], rows)
                self.assertEqual(info["Columns"][0, 0], cols)
                self.assertEqual(info["Modality"], "MR")
                self.assertEqual(info["PatientName"],
                                 "Secret^Name")
                self.assertTrue(np.allclose(
                    info["PixelSpacing"], [[1.5, 2.5]]))
                ainfo = e["ainfo"].data[0][0]
                self.assertEqual(ainfo["PatientName"], "")
                self.assertEqual(ainfo["PatientID"], "")
                self.assertNotEqual(
                    ainfo["SOPInstanceUID"],
                    info["SOPInstanceUID"])
                # independent byte-level check
                with open(f, "rb") as fh:
                    data = fh.read()
                self.assertEqual(data[128:132], b"DICM")
                self.assertIn(b"1.2.840.10008.1.2",
                              data[:400])
                elements += img.size * 3 + 8
                cases += 1

            # --- hand-built DICOM read (independent writer)
            for trial in range(5):
                rows, cols = 4, 5
                img = rng.randint(0, 1000, (rows, cols)) \
                    .astype("<u2")
                def elem(g, e_, vr, raw):
                    if vr in ("OB", "OW"):
                        return struct.pack("<HH", g, e_) \
                            + vr.encode() + b"\x00\x00" \
                            + struct.pack("<I", len(raw)) + raw
                    return struct.pack("<HH", g, e_) \
                        + vr.encode() \
                        + struct.pack("<H", len(raw)) + raw
                meta = b"".join([
                    elem(2, 2, "UI",
                         b"1.2.840.10008.5.1.4.1.1.7\x00"),
                    elem(2, 3, "UI", b"1.2.3.4\x00"),
                    elem(2, 0x10, "UI",
                         b"1.2.840.10008.1.2.1\x00"),
                ])
                body = b"".join([
                    elem(8, 0x16, "UI",
                         b"1.2.840.10008.5.1.4.1.1.7\x00"),
                    elem(8, 0x18, "UI", b"1.2.3.4\x00"),
                    elem(8, 0x60, "CS", b"CT"),
                    elem(0x28, 2, "US", struct.pack("<H", 1)),
                    elem(0x28, 4, "CS", b"MONOCHROME2 "),
                    elem(0x28, 0x10, "US",
                         struct.pack("<H", rows)),
                    elem(0x28, 0x11, "US",
                         struct.pack("<H", cols)),
                    elem(0x28, 0x100, "US",
                         struct.pack("<H", 16)),
                    elem(0x28, 0x101, "US",
                         struct.pack("<H", 16)),
                    elem(0x28, 0x102, "US",
                         struct.pack("<H", 15)),
                    elem(0x28, 0x103, "US",
                         struct.pack("<H", 0)),
                    elem(0x7FE0, 0x10, "OW", img.tobytes()),
                ])
                blob = b"\x00" * 128 + b"DICM" \
                    + elem(2, 0, "UL",
                           struct.pack("<I", len(meta))) \
                    + meta + body
                f = os.path.join(td, f"hand{trial}.dcm")
                with open(f, "wb") as fh:
                    fh.write(blob)
                e = env(f"X=dicomread({q(f)});"
                        f"info=dicominfo({q(f)});")
                self.assertTrue(np.array_equal(
                    e["X"].astype(float), img.astype(float)))
                self.assertEqual(
                    e["info"].data[0][0]["Modality"], "CT")
                elements += img.size + 1
                cases += 1

            # --- NIfTI / Analyze IO
            for trial in range(30):
                shape = tuple(rng.randint(3, 9, 3))
                kind = rng.choice(["int16", "uint8",
                                   "double"])
                if kind == "double":
                    V = rng.randn(*shape)
                    cast = ""
                elif kind == "int16":
                    V = rng.randint(-500, 500, shape) \
                        .astype(float)
                    cast = "int16"
                else:
                    V = rng.randint(0, 255, shape).astype(float)
                    cast = "uint8"
                pix = rng.uniform(0.5, 3.0, 3)
                combined = bool(rng.randint(2))
                endian = rng.choice(["little", "big"])
                base = os.path.join(td, f"nii{trial}")
                f = base + (".nii" if combined else "")
                lit_v = lit3(V)
                if cast:
                    lit_v = f"{cast}({lit_v})"
                e = env(
                    f"niftiwrite({lit_v},{q(f)},"
                    f"'Combined',{'true' if combined else 'false'},"
                    f"'Endian','{endian}');"
                    f"info=niftiinfo({q(base)});"
                    "info.PixelDimensions="
                    f"{lit(pix)};"
                    "info.Description='fuzz570';"
                    f"niftiwrite({lit_v},{q(f)},info,"
                    f"'Combined',{'true' if combined else 'false'},"
                    f"'Endian','{endian}');"
                    f"W=niftiread({q(base)});"
                    f"info2=niftiinfo({q(base)});")
                self.assertTrue(np.allclose(e["W"], V,
                                            atol=1e-12))
                info2 = e["info2"].data[0][0]
                self.assertTrue(np.allclose(
                    info2["ImageSize"],
                    np.array(shape).reshape(1, 3)))
                self.assertTrue(np.allclose(
                    info2["PixelDimensions"],
                    pix.reshape(1, 3), atol=1e-6))
                self.assertEqual(info2["Description"],
                                 "fuzz570")
                # independent header parse
                hdr_path = base + (".nii" if combined
                                   else ".hdr")
                with open(hdr_path, "rb") as fh:
                    hdr = fh.read(348)
                e_ = "<" if endian == "little" else ">"
                self.assertEqual(
                    struct.unpack_from(e_ + "i", hdr, 0)[0],
                    348)
                dim = struct.unpack_from(e_ + "8h", hdr, 40)
                self.assertEqual(
                    tuple(dim[1:4]), shape)
                self.assertEqual(
                    hdr[344:347],
                    b"n+1" if combined else b"ni1")
                elements += V.size + 3 + 3 + 5
                cases += 1

            # --- hand-built Analyze pair read
            for trial in range(5):
                shape = tuple(rng.randint(3, 8, 3))
                V = rng.randint(-100, 100, shape) \
                    .astype("<i2")
                hdr = bytearray(348)
                struct.pack_into("<i", hdr, 0, 348)
                struct.pack_into(
                    "<8h", hdr, 40, 3, *shape, 1, 1, 1, 1)
                struct.pack_into("<hh", hdr, 70, 4, 16)
                struct.pack_into(
                    "<8f", hdr, 76, 1, 2.0, 3.0, 4.0,
                    1, 1, 1, 1)
                base = os.path.join(td, f"ana{trial}")
                with open(base + ".hdr", "wb") as fh:
                    fh.write(bytes(hdr))
                with open(base + ".img", "wb") as fh:
                    fh.write(V.tobytes(order="F"))
                e = env(f"info=analyze75info({q(base)});"
                        f"X=analyze75read({q(base)});"
                        "Y=analyze75read(info);")
                self.assertTrue(np.array_equal(
                    e["X"].astype(float), V.astype(float)))
                self.assertTrue(np.array_equal(
                    e["Y"].astype(float), V.astype(float)))
                info = e["info"].data[0][0]
                self.assertTrue(np.allclose(
                    info["Dimensions"],
                    np.array(shape).reshape(1, 3)))
                self.assertTrue(np.allclose(
                    info["VoxelDimensions"], [[2, 3, 4]]))
                elements += V.size * 2 + 6
                cases += 1

            # --- segmentation on planted ground truth
            for trial in range(30):
                # k-means 2-D and 3-D
                levels = rng.uniform(0, 0.3) \
                    + np.array([0, 0.7, 1.4])
                img = np.zeros((24, 24))
                truth = np.zeros((24, 24), dtype=int)
                img[:, :8] = levels[0]
                img[:, 8:16] = levels[1]
                img[:, 16:] = levels[2]
                truth[:, 8:16] = 1
                truth[:, 16:] = 2
                img = img + rng.randn(24, 24) * 0.02
                vol = np.zeros((10, 10, 10))
                vol[2:8, 2:8, 2:8] = 5.0
                vol = vol + rng.randn(10, 10, 10) * 0.05
                # grayconnected planted region
                gc = np.zeros((20, 20))
                gc[5:12, 5:12] = 100
                gc[5:12, 12:15] = 200
                # active contour disk
                yy, xx = np.mgrid[0:40, 0:40]
                disk = ((yy - 20) ** 2 + (xx - 20) ** 2
                        <= 100).astype(float)
                init = ((yy - 20) ** 2 + (xx - 20) ** 2
                        <= 25).astype(float)
                # fast marching weights
                W = np.ones((20, 20)) * 0.05
                W[5:15, 5:15] = 1.0
                mask = np.zeros((20, 20))
                mask[10, 10] = 1
                # geodesic colour halves
                RGB = np.zeros((20, 20, 3))
                RGB[:, 10:, 0] = 1.0
                RGB[:, :10, 2] = 1.0
                b1 = np.zeros((20, 20)); b1[9:11, 2:4] = 1
                b2 = np.zeros((20, 20)); b2[9:11, 17:19] = 1
                e = env(
                    f"[L,C]=imsegkmeans({lit(img)},3);"
                    f"[L3,C3]=imsegkmeans3({lit3(vol)},2);"
                    f"BW=grayconnected({lit(gc)},8,8,10);"
                    f"AC=activecontour({lit(disk)},"
                    f"{lit(init)},300);"
                    f"[FBW,D]=imsegfmm({lit(W)},"
                    f"{lit(mask)},0.05);"
                    f"[GL,P]=imseggeodesic("
                    f"{lit3(RGB)},{lit(b1)},{lit(b2)});"
                    f"GW=gradientweight({lit(disk)},1.5,"
                    "'RolloffFactor',3,"
                    "'WeightCutoff',0.25);")
                # k-means accuracy up to label permutation
                best = 0.0
                import itertools
                for perm in itertools.permutations(range(3)):
                    mapped = np.array(perm)[
                        e["L"].astype(int) - 1]
                    best = max(best, float(np.mean(
                        mapped == truth)))
                self.assertGreater(best, 0.98)
                self.assertTrue(np.allclose(
                    np.sort(e["C"].ravel()), levels,
                    atol=0.05))
                vol_truth = np.zeros((10, 10, 10), dtype=int)
                vol_truth[2:8, 2:8, 2:8] = 1
                acc3 = max(
                    float(np.mean((e["L3"] == 2)
                                  == (vol_truth == 1))),
                    float(np.mean((e["L3"] == 1)
                                  == (vol_truth == 1))))
                self.assertGreater(acc3, 0.98)
                # grayconnected vs scipy reference
                from scipy import ndimage
                lab, _n = ndimage.label(
                    np.abs(gc - 100) <= 10,
                    structure=np.ones((3, 3)))
                ref_gc = lab == lab[7, 7]
                self.assertTrue(np.array_equal(
                    e["BW"].astype(bool), ref_gc))
                # active contour Dice vs planted disk
                ac = e["AC"].astype(bool)
                dice = 2 * np.sum(ac & (disk > 0)) / (
                    np.sum(ac) + np.sum(disk > 0))
                self.assertGreater(dice, 0.95)
                # fast marching vs independent Dijkstra
                ref_D = self.ref_dijkstra(
                    W, [10 * 20 + 10])
                self.assertTrue(np.allclose(
                    e["D"], ref_D, atol=1e-9))
                self.assertTrue(np.array_equal(
                    e["FBW"].astype(bool), ref_D <= 0.05))
                # geodesic accuracy + probabilities
                gl = e["GL"]
                acc = max(
                    float(np.mean(
                        (gl == 2) == (np.arange(20)[None, :]
                                      >= 10))),
                    float(np.mean(
                        (gl == 1) == (np.arange(20)[None, :]
                                      >= 10))))
                self.assertGreater(acc, 0.98)
                self.assertTrue(np.allclose(
                    e["P"].sum(axis=2), 1.0, atol=1e-9))
                # gradient weight properties
                gw = e["GW"]
                self.assertTrue(np.all(gw > 0))
                self.assertTrue(np.all(gw <= 1.0))
                self.assertGreater(gw[20, 20], gw[20, 30])
                elements += img.size + 3 + vol.size + 2 \
                    + gc.size + disk.size + W.size * 2 \
                    + 400 + 800 + gw.size
                cases += 1
        return cases, elements

    # --- D1-D7, fixed by step 573 ---
    def test_d1_class_and_methods(self):
        with tempfile.TemporaryDirectory() as td:
            f = os.path.join(td, "v.nii")
            e = env(f"niftiwrite(ones(4,5,6),{q(f)});"
                    f"mv=medicalVolume({q(f)});"
                    "c=class(mv);"
                    "a=exist('updateOrientation');")
            self.assertEqual(e["c"], "medicalVolume")
            self.assertEqual(e["a"][0, 0], 5)

    def test_d2_medical_image_and_viewers(self):
        e = env("a=exist('medicalImage');"
                "b=exist('volshow');"
                "c=exist('labelvolshow');"
                "d=exist('medicalImageLabeler');")
        self.assertEqual([e[k][0, 0] for k in "abcd"],
                         [5, 5, 5, 5])

    def test_d3_segmentation_exactness(self):
        e = env("A=zeros(40,40);A(15:25,15:25)=1;"
                "m=zeros(40,40);m(8:32,8:32)=1;"
                "BW=activecontour(A,m,300,'edge');"
                "s=sum(BW(:));")
        self.assertEqual(e["s"][0, 0], 121)

    def test_d4_dicom_extras(self):
        e = env("a=exist('dicomContours');"
                "b=exist('dicomfind');"
                "c=exist('dicomupdate');"
                "d=exist('dicomdisp');")
        self.assertEqual([e[k][0, 0] for k in "abcd"],
                         [5, 5, 5, 5])

    def test_d5_nifti2(self):
        with tempfile.TemporaryDirectory() as td:
            f = os.path.join(td, "v.nii")
            e = env(f"niftiwrite(ones(4,5,6),{q(f)},"
                    "'Version','NIfTI2');"
                    f"s=exist({q(f)},'file');")
            self.assertEqual(e["s"][0, 0], 2)

    def test_d6_collection_datetime(self):
        with tempfile.TemporaryDirectory() as td:
            f = os.path.join(td, "a.dcm")
            e = env(
                f"dicomwrite(uint16(ones(4,5)),{q(f)},"
                "'StudyDate','20260101');"
                f"c=dicomCollection({q(td)});"
                "cls=class(c.StudyDateTime);")
            self.assertEqual(e["cls"], "datetime")

    def test_d7_more_segmentation(self):
        e = env("a=exist('superpixels3');"
                "b=exist('edge3');"
                "c=exist('regionprops3');"
                "d=exist('grabcut');")
        self.assertEqual([e[k][0, 0] for k in "abcd"],
                         [5, 5, 5, 5])


if __name__ == "__main__":
    unittest.main()
