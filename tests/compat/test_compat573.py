#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 573 (lane 1, compatibility): addressing
the Medical Imaging D1-D8 catalogue of step 570
(fuzz570-fa.md).

Contracts verified from official MathWorks documentation
and format specifications on 2026-12-26:
updateOrientation(medVol,direction) with coronal =
[inferior left posterior], sagittal = [inferior posterior
left], transverse = [posterior left inferior], and the
3-word orientationCode form; medicalImage(filename) with
Pixels/Colormap/SpatialUnits/FrameTime/NumFrames/
PixelSpacing/Modality/WindowCenter/WindowWidth and
extractFrame; volshow(V)/volshow(medVol,OverlayData=...)
returning a Volume object; labelvolshow removed in
current MATLAB (replacement volshow with OverlayData),
kept here as the legacy form; medicalImageLabeler app;
dicomContours(info) ROIs table Number/Name/ContourData/
GeometricType/Color with plotContour/addContour/
deleteContour/convertToInfo/createMask(imref3d or
medicalref3d); dicomfind Location/Value table with dot
locations; dicomupdate attribute and table forms;
dicomdisp structure listing; encapsulated DICOM (PS3.5)
RLE Lossless 1.2.840.10008.1.2.5 and JPEG Baseline
1.2.840.10008.1.2.4.50, deflated 1.2.840.10008.1.2.1.99;
activecontour edge defaults SmoothFactor 1 and
ContractionBias 0.3 (Chan-Vese 0 and 0); dicomCollection
StudyDateTime datetime, SeriesDateTime cell of datetime,
row names s1..; superpixels3 Method slic0 default /
slic, Compactness 0.001 / 0.05; edge3 approxcanny
low = 0.4*high, Sobel thinning default; regionprops3
basic = Volume/Centroid/BoundingBox, all = 18 shape
properties, documented 3x3x3 cube anchors Volume 27,
Centroid [5 5 2], BoundingBox [3.5 3.5 0.5 3 3 3],
EquivDiameter 3.7221, PrincipalAxisLength 3.873,
ConvexVolume 27, Solidity 1, SurfaceArea 41.07
(Crofton); grabcut(A,L,ROI) Connectivity 8 (2-D) / 26
(3-D); NIfTI-2 540-byte header, magic n+2 / ni2, int64
dim at 16, double pixdim at 104, vox_offset 544;
NRRD (Teem) header fields and encodings; Interfile
header keys.

Verdicts: D1 half (class/isa/isobject/fieldnames/
properties/methods/disp/length/isempty/size protocol,
updateOrientation both forms, DataDimensionMeaning;
dot syntax mv.updateOrientation(...) needs an mr.py
hook and stays pinned, objects remain struct-based);
D2 half (medicalImage, extractFrame, volshow,
labelvolshow legacy, medicalImageLabeler object,
NRRD and Interfile reading; interactive rendering and
the labelling GUI pinned, viewer objects store data
and options headlessly); D3 half (edge activecontour
rewritten as geodesic active contour with advection
and documented defaults, planted square exact 121;
k-means stays deterministic with sorted labels where
MATLAB is nondeterministic, no live MATLAB numerical
equality claimed); D4 half (dicomContours family,
dicomfind, dicomupdate, dicomdisp, nested sequences
defined/undefined length, encapsulated RLE and JPEG
Baseline, deflated transfer syntax, expanded
dictionary; JPEG2000/JPEG-LS/JPEG-lossless pinned,
dictionary still a documented subset); D5 closed
(real NIfTI-2 write/read/info/medicalVolume, combined
and pair, both endians); D6 closed (datetime study
column, cell-datetime series column, row names,
Filenames cell of string arrays); D7 half
(superpixels3 SLIC, edge3 approxcanny/Sobel,
regionprops3 basic/all, grabcut graph cut over label
regions; exact Crofton SurfaceArea pinned, exact
Orientation convention and MATLAB numerical equality
not claimed); D8 partial (verified defaults listed
above; remaining unverified semantics in
compat573-fa.md).
"""
import contextlib
import gzip
import io
import math
import os
import struct
import tempfile
import unittest
import zlib

import numpy as np

import mr


def env(src):
    with contextlib.redirect_stdout(io.StringIO()):
        return mr.run_source(src).env


def env_out(src):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        e = mr.run_source(src).env
    return e, buf.getvalue()


def q(path):
    return "'" + path.replace("'", "''") + "'"


def lit3(x):
    x = np.asarray(x, dtype=float)
    vals = " ".join(repr(float(v))
                    for v in x.ravel(order="F"))
    return (f"reshape([{vals}],{x.shape[0]},{x.shape[1]},"
            f"{x.shape[2]})")


NEW_NAMES = (
    "updateOrientation medicalImage extractFrame volshow "
    "labelvolshow medicalImageLabeler dicomContours "
    "plotContour addContour deleteContour convertToInfo "
    "createMask dicomfind dicomupdate dicomdisp "
    "superpixels3 edge3 regionprops3 grabcut").split()

REJECTED = ("dicomVolume niftiVolume niftiSave "
            "analyze75write medicalVolumeReader "
            "segmentMedicalVolume dicomSeries "
            "volumeSegmentation grayconnected3 "
            "activecontour3 imsegkmeans2 watershed3").split()


# --- hand-built DICOM (independent byte writer) ---
def elem(g, e, vr, val):
    if isinstance(val, str):
        val = val.encode()
    if len(val) % 2:
        val += b"\x00" if vr == "UI" else b" "
    if vr in ("OB", "OW", "OF", "SQ", "UC", "UR", "UT",
              "UN"):
        return struct.pack("<HH", g, e) + vr.encode() \
            + b"\x00\x00" + struct.pack("<I", len(val)) + val
    return struct.pack("<HH", g, e) + vr.encode() \
        + struct.pack("<H", len(val)) + val


def item(data, undefined=False):
    if undefined:
        return struct.pack("<HHI", 0xFFFE, 0xE000,
                           0xFFFFFFFF) + data \
            + struct.pack("<HHI", 0xFFFE, 0xE00D, 0)
    return struct.pack("<HHI", 0xFFFE, 0xE000,
                       len(data)) + data


def seq(g, e, items, undefined=False):
    body = b"".join(items)
    if undefined:
        return struct.pack("<HH", g, e) + b"SQ\x00\x00" \
            + struct.pack("<I", 0xFFFFFFFF) + body \
            + struct.pack("<HHI", 0xFFFE, 0xE0DD, 0)
    return elem(g, e, "SQ", body)


def dicom_file(path, dataset,
               transfer="1.2.840.10008.1.2.1",
               sop="1.2.840.10008.5.1.4.1.1.2"):
    meta = elem(2, 1, "OB", b"\x00\x01") \
        + elem(2, 2, "UI", sop) \
        + elem(2, 3, "UI", "1.2.3.4") \
        + elem(2, 0x10, "UI", transfer)
    meta = elem(2, 0, "UL",
                struct.pack("<I", len(meta))) + meta
    with open(path, "wb") as fh:
        fh.write(b"\x00" * 128 + b"DICM" + meta + dataset)


def encapsulated(frag):
    if len(frag) % 2:
        frag += b"\x00"
    return struct.pack("<HH", 0x7FE0, 0x10) + b"OB\x00\x00" \
        + struct.pack("<I", 0xFFFFFFFF) + item(b"") \
        + item(frag) \
        + struct.pack("<HHI", 0xFFFE, 0xE0DD, 0)


def image_dataset(rows, cols, bits, pixel_elem):
    return elem(8, 0x60, "CS", "CT") \
        + elem(0x28, 2, "US", struct.pack("<H", 1)) \
        + elem(0x28, 4, "CS", "MONOCHROME2") \
        + elem(0x28, 0x10, "US", struct.pack("<H", rows)) \
        + elem(0x28, 0x11, "US", struct.pack("<H", cols)) \
        + elem(0x28, 0x100, "US",
               struct.pack("<H", bits)) \
        + pixel_elem


class TestCompat573(unittest.TestCase):
    # ---------- D1 ----------
    def test_d1_class_protocol(self):
        with tempfile.TemporaryDirectory() as td:
            f = os.path.join(td, "v.nii")
            e, out = env_out(
                f"niftiwrite(ones(2,3,4),{q(f)});"
                f"mv=medicalVolume({q(f)});"
                "c=class(mv);i1=isa(mv,'medicalVolume');"
                "i2=isobject(mv);l=length(mv);"
                "ie=isempty(mv);sz=size(mv);"
                "fn=fieldnames(mv);m=methods(mv);"
                "p=properties(mv);"
                "g=class(mv.VolumeGeometry);disp(mv);")
            self.assertEqual(e["c"], "medicalVolume")
            self.assertTrue(bool(e["i1"][0, 0]))
            self.assertTrue(bool(e["i2"][0, 0]))
            self.assertEqual(e["l"][0, 0], 1)
            self.assertFalse(bool(e["ie"][0, 0]))
            self.assertEqual(list(e["sz"][0]), [1, 1])
            self.assertEqual(e["g"], "medicalref3d")
            fields = [c[0] for c in e["fn"].data]
            self.assertIn("Voxels", fields)
            self.assertIn("DataDimensionMeaning", fields)
            self.assertNotIn("MedClass570", fields)
            self.assertNotIn("Affine570", fields)
            methods = [c[0] for c in e["m"].data]
            self.assertIn("updateOrientation", methods)
            self.assertIn("medicalVolume with properties",
                          out)

    def test_d1_update_orientation(self):
        with tempfile.TemporaryDirectory() as td:
            f = os.path.join(td, "v.nii")
            V = np.arange(1, 25).reshape(2, 3, 4,
                                          order="F")
            e = env(
                f"niftiwrite({lit3(V)},{q(f)});"
                f"mv=medicalVolume({q(f)});"
                "mvT=updateOrientation(mv,'transverse');"
                "mvC=updateOrientation(mvT,'coronal');"
                "mvS=updateOrientation(mvT,'sagittal');"
                "mvT2=updateOrientation(mvC,'transverse');"
                "same=isequal(mvT.Voxels,mvT2.Voxels);"
                "idem=isequal(mvC.Voxels,"
                "updateOrientation(mvC,'coronal').Voxels);"
                "dmC=mvC.DataDimensionMeaning;"
                "pmC=mvC.PlaneMapping;"
                "szC=size(mvC.Voxels);"
                "sumC=sum(mvC.Voxels(:));"
                'code=updateOrientation(mv,'
                '["left" "anterior" "superior"]);'
                "dmCode=code.DataDimensionMeaning;"
                "[sl,pos,sp]=extractSlice(mvC,1,'coronal');"
                "szSl=size(sl);"
                "[xl,yl,zl]=sliceLimits(mvC,1,'coronal');"
                "cor=sliceCorners(mvC,1,'coronal');"
                "szCor=size(cor);")
            self.assertTrue(bool(e["same"][0, 0]))
            self.assertTrue(bool(e["idem"][0, 0]))
            self.assertEqual(
                [c for c in e["dmC"].data[0]],
                ["inferior", "left", "posterior"])
            self.assertEqual(e["pmC"].data[0][2], "coronal")
            self.assertEqual(sorted(e["szC"][0]),
                             [2, 3, 4])
            self.assertEqual(e["sumC"][0, 0], V.sum())
            self.assertEqual(
                [c for c in e["dmCode"].data[0]],
                ["left", "anterior", "superior"])
            self.assertEqual(e["szSl"][0, 0]
                             * e["szSl"][0, 1], 12)
            self.assertEqual(list(e["szCor"][0]), [4, 3])
            for lim in ("xl", "yl", "zl"):
                self.assertEqual(e[lim].shape, (1, 2))
                self.assertLess(e[lim][0, 0], e[lim][0, 1])

    # ---------- D2 ----------
    def test_d2_medical_image_and_viewers(self):
        with tempfile.TemporaryDirectory() as td:
            dcm = os.path.join(td, "a.dcm")
            nii = os.path.join(td, "v.nii")
            e = env(
                f"dicomwrite(uint8(ones(4,5)*7),{q(dcm)},"
                "'Modality','MR');"
                f"mi=medicalImage({q(dcm)});"
                "c=class(mi);nf=mi.NumFrames;mod=mi.Modality;"
                "fr=extractFrame(mi,1);s=sum(fr(:));"
                f"niftiwrite(ones(4,5,3),{q(nii)});"
                f"mi2=medicalImage({q(nii)});"
                "nf2=mi2.NumFrames;"
                "v=volshow(ones(3,3,3),'OverlayData',"
                "ones(3,3,3));vc=class(v);"
                "lv=labelvolshow(ones(3,3,3),ones(3,3,3));"
                "ls=sum(lv.OverlayData(:));"
                "app=medicalImageLabeler;"
                "ac=class(app);")
            self.assertEqual(e["c"], "medicalImage")
            self.assertEqual(e["nf"][0, 0], 1)
            self.assertEqual(e["mod"], "MR")
            self.assertEqual(e["s"][0, 0], 140)
            self.assertEqual(e["nf2"][0, 0], 3)
            self.assertEqual(e["vc"], "Volume")
            self.assertEqual(e["ls"][0, 0], 27)
            self.assertEqual(e["ac"], "medicalImageLabeler")

    def test_d2_nrrd_and_interfile(self):
        with tempfile.TemporaryDirectory() as td:
            V = np.arange(24, dtype="<u2").reshape(
                3, 2, 4, order="F")  # x, y, z
            nf = os.path.join(td, "v.nrrd")
            hdr = ("NRRD0004\ntype: unsigned short\n"
                   "dimension: 3\nsizes: 3 2 4\n"
                   "encoding: raw\nendian: little\n"
                   "space: left-posterior-superior\n"
                   "space directions: (2,0,0) (0,3,0) "
                   "(0,0,5)\nspace origin: (10,20,30)\n\n")
            with open(nf, "wb") as fh:
                fh.write(hdr.encode()
                         + V.tobytes(order="F"))
            gz = os.path.join(td, "v2.nrrd")
            hdr_gz = hdr.replace("encoding: raw",
                                 "encoding: gzip")
            with open(gz, "wb") as fh:
                fh.write(hdr_gz.encode()
                         + gzip.compress(
                             V.tobytes(order="F")))
            imgf = os.path.join(td, "x.img")
            hdrf = os.path.join(td, "x.hdr")
            with open(imgf, "wb") as fh:
                fh.write(V.tobytes(order="F"))
            with open(hdrf, "w") as fh:
                fh.write(
                    "!INTERFILE :=\n"
                    "number of dimensions := 3\n"
                    "matrix size [1] := 3\n"
                    "matrix size [2] := 2\n"
                    "matrix size [3] := 4\n"
                    "number of bytes per pixel := 2\n"
                    "number format := unsigned integer\n"
                    "scaling factor (mm/pixel) [1] := 2\n"
                    "scaling factor (mm/pixel) [2] := 3\n"
                    "scaling factor (mm/pixel) [3] := 5\n"
                    "name of data file := x.img\n"
                    "modality := NM\n")
            e = env(
                f"mv=medicalVolume({q(nf)});"
                "sz=size(mv.Voxels);sp=mv.VoxelSpacing;"
                "sm=sum(mv.Voxels(:));"
                "v12=mv.Voxels(1,2,1);"
                f"mv2=medicalVolume({q(gz)});"
                "sm2=sum(mv2.Voxels(:));"
                f"mv3=medicalVolume({q(hdrf)});"
                "sz3=size(mv3.Voxels);mod3=mv3.Modality;"
                f"mi=medicalImage({q(nf)});nf=mi.NumFrames;")
            self.assertEqual(list(e["sz"][0]), [2, 3, 4])
            self.assertEqual(list(e["sp"][0]), [2, 3, 5])
            self.assertEqual(e["sm"][0, 0], 276)
            self.assertEqual(e["v12"][0, 0], V[1, 0, 0])
            self.assertEqual(e["sm2"][0, 0], 276)
            self.assertEqual(list(e["sz3"][0]), [2, 3, 4])
            self.assertEqual(e["mod3"], "NM")
            self.assertEqual(e["nf"][0, 0], 4)

    # ---------- D3 ----------
    def test_d3_edge_activecontour_exact_square(self):
        e = env("A=zeros(40,40);A(15:25,15:25)=1;"
                "m=zeros(40,40);m(8:32,8:32)=1;"
                "BW=activecontour(A,m,300,'edge');"
                "s=sum(BW(:));"
                "inter=sum(BW(15:25,15:25)(:));")
        self.assertEqual(e["s"][0, 0], 121)
        self.assertEqual(e["inter"][0, 0], 121)
        # disk: Dice against planted truth
        e = env("[X,Y]=meshgrid(1:41,1:41);"
                "A=double((X-21).^2+(Y-21).^2<=64);"
                "m=(X-21).^2+(Y-21).^2<=196;"
                "BW=activecontour(A,m,300,'edge');"
                "dice=2*sum(BW(:)&A(:)>0)/"
                "(sum(BW(:))+sum(A(:)));")
        self.assertGreater(e["dice"][0, 0], 0.9)
        # k-means determinism (labelled: MATLAB is
        # nondeterministic; equality with MATLAB is not
        # claimed)
        e = env("A=zeros(20,20);A(1:10,:)=1;"
                "L1=imsegkmeans(A,2);L2=imsegkmeans(A,2);"
                "same=isequal(L1,L2);")
        self.assertTrue(bool(e["same"][0, 0]))

    # ---------- D4 ----------
    def _rtstruct(self, td):
        roi_item = elem(0x3006, 0x22, "IS", "1") \
            + elem(0x3006, 0x26, "LO", "GTV")
        contour_item = \
            elem(0x3006, 0x42, "CS", "CLOSED_PLANAR") \
            + elem(0x3006, 0x46, "IS", "4") \
            + elem(0x3006, 0x50, "DS",
                   "1\\1\\1\\4\\1\\1\\4\\4\\1\\1\\4\\1")
        rc_item = elem(0x3006, 0x84, "IS", "1") \
            + elem(0x3006, 0x2A, "IS", "255\\0\\0") \
            + seq(0x3006, 0x40,
                  [item(contour_item, undefined=True)],
                  undefined=True)
        ds = elem(8, 0x16, "UI",
                  "1.2.840.10008.5.1.4.1.1.481.3") \
            + elem(8, 0x18, "UI", "1.2.3.5") \
            + elem(8, 0x60, "CS", "RTSTRUCT") \
            + seq(0x3006, 0x20, [item(roi_item)],
                  undefined=True) \
            + seq(0x3006, 0x39, [item(rc_item)])
        f = os.path.join(td, "rt.dcm")
        dicom_file(f, ds,
                   sop="1.2.840.10008.5.1.4.1.1.481.3")
        return f

    def test_d4_contours_find_update_disp(self):
        with tempfile.TemporaryDirectory() as td:
            f = self._rtstruct(td)
            e, out = env_out(
                f"info=dicominfo({q(f)});"
                "mod=info.Modality;"
                "c=dicomContours(info);h=height(c.ROIs);"
                "num=c.ROIs.Number;"
                "R=imref3d([5 5 3]);"
                "m=createMask(c,1,R);ms=sum(m(:));"
                "t=dicomfind(info,'ROINumber');"
                "th=height(t);"
                "info2=dicomupdate(info,'ROINumber',9);"
                "t2=dicomfind(info2,'ROINumber');"
                "c2=addContour(c,2,'CTV',"
                "{[1 1 2;3 1 2;3 3 2;1 3 2]});"
                "h2=height(c2.ROIs);"
                "c3=deleteContour(c2,1);h3=height(c3.ROIs);"
                "info3=convertToInfo(c2);"
                "t3=dicomfind(info3,'ROIName');th3=height(t3);"
                "hnd=plotContour(c,1);"
                f"dicomdisp({q(f)});")
            self.assertEqual(e["mod"], "RTSTRUCT")
            self.assertEqual(e["h"][0, 0], 1)
            self.assertEqual(e["num"][0, 0], 1)
            self.assertEqual(e["ms"][0, 0], 9)
            self.assertEqual(e["th"][0, 0], 1)
            loc = e["t"].cols[0].data[0][0]
            self.assertEqual(
                loc,
                "StructureSetROISequence.Item_1.ROINumber")
            val = e["t2"].cols[1].data[0][0]
            self.assertEqual(float(np.asarray(val).ravel()[0]),
                             9)
            self.assertEqual(e["h2"][0, 0], 2)
            self.assertEqual(e["h3"][0, 0], 1)
            self.assertEqual(e["th3"][0, 0], 2)
            self.assertIn("Transfer syntax", out)
            self.assertIn("StructureSetROISequence", out)
            self.assertIn("(3006,0020)", out)

    def test_d4_compressed_and_deflated(self):
        with tempfile.TemporaryDirectory() as td:
            # RLE Lossless, uint16, hi plane then lo plane
            img = (np.arange(20).reshape(4, 5) * 1000
                   + 7).astype(np.uint16)

            def packbits(data):
                out = b""
                for i in range(0, len(data), 128):
                    chunk = data[i:i + 128]
                    out += bytes([len(chunk) - 1]) + chunk
                return out

            hi = packbits((img >> 8).astype(np.uint8)
                          .ravel().tobytes())
            lo = packbits((img & 0xFF).astype(np.uint8)
                          .ravel().tobytes())
            frag = struct.pack("<16I", 2, 64, 64 + len(hi),
                               *([0] * 13)) + hi + lo
            f = os.path.join(td, "rle.dcm")
            dicom_file(f, image_dataset(
                4, 5, 16, encapsulated(frag)),
                transfer="1.2.840.10008.1.2.5")
            # deflated explicit VR little endian
            pix = np.arange(20, dtype="<u2").reshape(4, 5)
            ds = image_dataset(
                4, 5, 16,
                elem(0x7FE0, 0x10, "OW", pix.tobytes()))
            comp = zlib.compressobj(9, zlib.DEFLATED, -15)
            raw = comp.compress(ds) + comp.flush()
            f2 = os.path.join(td, "def.dcm")
            meta = elem(2, 1, "OB", b"\x00\x01") \
                + elem(2, 2, "UI", "1.2.3") \
                + elem(2, 3, "UI", "1.2.3.4") \
                + elem(2, 0x10, "UI",
                       "1.2.840.10008.1.2.1.99")
            meta = elem(2, 0, "UL",
                        struct.pack("<I", len(meta))) + meta
            with open(f2, "wb") as fh:
                fh.write(b"\x00" * 128 + b"DICM" + meta + raw)
            # JPEG Baseline encapsulated
            jpg = os.path.join(td, "x.jpg")
            env(f"A=uint8(reshape(0:63,8,8)*3);"
                f"imageio('write',{q(jpg)},A);")
            with open(jpg, "rb") as fh:
                blob = fh.read()
            f3 = os.path.join(td, "jpg.dcm")
            dicom_file(f3, image_dataset(
                8, 8, 8, encapsulated(blob)),
                transfer="1.2.840.10008.1.2.4.50")
            e = env(f"X=dicomread({q(f)});s=sum(X(:));"
                    f"Y=dicomread({q(f2)});s2=sum(Y(:));"
                    f"Z=dicomread({q(f3)});"
                    "s3=sum(double(Z(:)));sz3=size(Z);"
                    f"[B,inf]=imageio('read',{q(jpg)});"
                    "s4=sum(B(:));")
            self.assertEqual(e["s"][0, 0], img.sum())
            self.assertEqual(e["s2"][0, 0], pix.sum())
            self.assertEqual(list(e["sz3"][0]), [8, 8])
            self.assertEqual(e["s3"][0, 0], e["s4"][0, 0])
            # JPEG2000 errors honestly (pinned below)
            f4 = os.path.join(td, "j2k.dcm")
            dicom_file(f4, image_dataset(
                8, 8, 8, encapsulated(b"\x00" * 32)),
                transfer="1.2.840.10008.1.2.4.90")
            with self.assertRaises(Exception):
                env(f"X=dicomread({q(f4)});")

    # ---------- D5 ----------
    def test_d5_nifti2(self):
        with tempfile.TemporaryDirectory() as td:
            f = os.path.join(td, "v.nii")
            V = np.arange(24).reshape(2, 3, 4, order="F")
            e = env(
                f"niftiwrite({lit3(V)},{q(f)},"
                "'Version','NIfTI2');"
                f"info=niftiinfo({q(f)});fmt=info.Format;"
                f"W=niftiread({q(f)});s=sum(W(:));"
                f"mv=medicalVolume({q(f)});"
                "sz=size(mv.Voxels);")
            self.assertEqual(e["fmt"], "NIfTI2")
            self.assertEqual(e["s"][0, 0], V.sum())
            self.assertEqual(list(e["sz"][0]), [2, 3, 4])
            # independent header parse
            with open(f, "rb") as fh:
                data = fh.read()
            self.assertEqual(
                struct.unpack_from("<i", data, 0)[0], 540)
            self.assertEqual(data[4:7], b"n+2")
            dim = struct.unpack_from("<8q", data, 16)
            self.assertEqual(dim[:4], (3, 2, 3, 4))
            self.assertEqual(
                struct.unpack_from("<q", data, 168)[0], 544)
            # pair and big endian
            e = env(
                f"niftiwrite(ones(2,3,4)*5,"
                f"{q(os.path.join(td, 'p.hdr'))},"
                "'Version','NIfTI2','Combined',false);"
                f"W=niftiread({q(os.path.join(td, 'p.hdr'))});"
                "s=sum(W(:));"
                f"niftiwrite(ones(2,3,4)*5,"
                f"{q(os.path.join(td, 'b.nii'))},"
                "'Version','NIfTI2','Endian','big');"
                f"W2=niftiread({q(os.path.join(td, 'b.nii'))});"
                "s2=sum(W2(:));")
            self.assertEqual(e["s"][0, 0], 120)
            self.assertEqual(e["s2"][0, 0], 120)

    # ---------- D6 ----------
    def test_d6_collection_datetime(self):
        with tempfile.TemporaryDirectory() as td:
            f = os.path.join(td, "a.dcm")
            e = env(
                f"dicomwrite(uint16(ones(4,5)),{q(f)},"
                "'StudyDate','20260101',"
                "'StudyTime','123045',"
                "'SeriesDate','20260102',"
                "'SeriesTime','010203');"
                f"c=dicomCollection({q(td)});"
                "cls=class(c.StudyDateTime);"
                "cls2=class(c.SeriesDateTime);"
                "rn=c.Properties.RowNames;"
                "dv=datenum(2026,1,1,12,30,45);"
                "got=datenum(c.StudyDateTime(1));")
            self.assertEqual(e["cls"], "datetime")
            self.assertEqual(e["cls2"], "cell")
            self.assertAlmostEqual(e["got"][0, 0],
                                   e["dv"][0, 0], places=6)
            names = [c[0] for c in e["rn"].data]
            self.assertEqual(names, ["s1"])
            series_cell = e["c"].cols[
                e["c"].names.index("SeriesDateTime")] \
                .data[0][0]
            self.assertEqual(type(series_cell).__name__,
                             "DateTimeArray")
            files_cell = e["c"].cols[
                e["c"].names.index("Filenames")].data[0][0]
            self.assertEqual(type(files_cell).__name__,
                             "StringArray")

    # ---------- D7 ----------
    def test_d7_superpixels3_edge3(self):
        e = env("A=zeros(12,12,12);A(1:6,:,:)=1;"
                "[L,n]=superpixels3(A,16);"
                "V=zeros(7,7,7);V(3:5,3:5,3:5)=1;"
                "BW=edge3(V,'approxcanny',0.2);"
                "s=sum(BW(:));"
                "BWf=edge3(ones(5,5,5),'approxcanny',0.2);"
                "sf=sum(BWf(:));"
                "BWs=edge3(V,'Sobel',0.2);ss=sum(BWs(:));"
                "BWn=edge3(V,'Sobel',0.2,'nothinning');"
                "sn=sum(BWn(:));")
        L = np.asarray(e["L"], dtype=float)
        self.assertGreaterEqual(e["n"][0, 0], 8)
        self.assertLessEqual(e["n"][0, 0], 32)
        truth = np.zeros((12, 12, 12), dtype=bool)
        truth[:6] = True
        purity = 0
        for lab in np.unique(L):
            member = L == lab
            purity += max((member & truth).sum(),
                          (member & ~truth).sum())
        self.assertGreater(purity / L.size, 0.9)
        self.assertGreater(e["s"][0, 0], 0)
        self.assertEqual(e["sf"][0, 0], 0)
        self.assertGreater(e["ss"][0, 0], 0)
        self.assertGreaterEqual(e["sn"][0, 0],
                                e["ss"][0, 0])

    def test_d7_regionprops3(self):
        e = env("BW=false(9,9,3);BW(4:6,4:6,1:3)=true;"
                "st=regionprops3(BW);"
                "v=st.Volume;cen=st.Centroid;bb=st.BoundingBox;"
                "st2=regionprops3(BW,'all');"
                "eq=st2.EquivDiameter;ex=st2.Extent;"
                "pa=st2.PrincipalAxisLength;"
                "cv=st2.ConvexVolume;so=st2.Solidity;"
                "orv=st2.Orientation;"
                "L=zeros(9,9,3);L(4:6,4:6,1:3)=2;"
                "L(1:2,1:2,1)=1;"
                "st3=regionprops3(L);v3=st3.Volume;"
                "G=ones(9,9,3)*4;"
                "st4=regionprops3(BW,G,'MeanIntensity',"
                "'MaxIntensity');mi=st4.MeanIntensity;")
        self.assertEqual(e["v"][0, 0], 27)
        self.assertEqual(list(e["cen"][0]), [5, 5, 2])
        self.assertEqual(list(e["bb"][0]),
                         [3.5, 3.5, 0.5, 3, 3, 3])
        self.assertAlmostEqual(e["eq"][0, 0], 3.7221,
                               places=3)
        self.assertEqual(e["ex"][0, 0], 1)
        for x in e["pa"][0]:
            self.assertAlmostEqual(x, 3.873, places=2)
        self.assertEqual(e["cv"][0, 0], 27)
        self.assertEqual(e["so"][0, 0], 1)
        self.assertEqual(list(np.abs(e["orv"][0])),
                         [0, 0, 0])
        self.assertEqual(sorted(e["v3"].ravel()), [4, 27])
        self.assertEqual(e["mi"][0, 0], 4)

    def test_d7_grabcut(self):
        e = env("A=zeros(20,20);A(7:14,7:14)=1;"
                "L=kron(reshape(1:100,10,10),ones(2,2));"
                "ROI=false(20,20);ROI(5:16,5:16)=true;"
                "BW=grabcut(A,L,ROI);s=sum(BW(:));"
                "inter=sum(BW(7:14,7:14)(:));"
                "L2=ones(10,10);L2(4:7,4:7)=2;"
                "A2=zeros(10,10);A2(4:7,4:7)=1;"
                "ROI2=false(10,10);ROI2(3:8,3:8)=true;"
                "BW2=grabcut(A2,L2,ROI2,1,55);"
                "corner=BW2(1,1);s2=sum(BW2(:));")
        self.assertGreater(e["inter"][0, 0], 50)
        self.assertLess(e["s"][0, 0], 200)
        self.assertFalse(bool(e["corner"][0, 0]))
        self.assertEqual(e["s2"][0, 0], 16)

    # ---------- names / help / invalid ----------
    def test_exist_and_rejected(self):
        for n in NEW_NAMES:
            self.assertIn(n, mr.BUILTINS, n)
            e = env(f"s=exist('{n}')")
            self.assertEqual(e["s"][0, 0], 5, n)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS, n)
            e = env(f"s=exist('{n}')")
            self.assertEqual(e["s"][0, 0], 0, n)

    def test_help_examples_run(self):
        for n in NEW_NAMES:
            help_text = mr.BUILTIN_HELP[n]
            self.assertIn("مثال:", help_text, n)
            example = help_text.split("مثال:", 1)[1].strip()
            env(example)

    def test_invalid_inputs(self):
        bad = [
            "mv=volshow(ones(3,3,3),'OverlayData',"
            "ones(2,2,2));",
            "[L,n]=superpixels3(ones(4,4,4),0);",
            "BW=edge3(ones(4,4,4),'laplacian',0.2);",
            "st=regionprops3(true(3,3,3),'NoSuchProp');",
            "c=dicomContours(struct('Modality','CT'));",
            "info=struct('ROINumber',1);"
            "info2=dicomupdate(info,'NoSuchAttr',2);",
        ]
        for src in bad:
            with self.assertRaises(Exception, msg=src):
                env(src)
        with tempfile.TemporaryDirectory() as td:
            f = os.path.join(td, "v.nii")
            with self.assertRaises(Exception):
                env(f"niftiwrite(ones(2,2,2),{q(f)});"
                    f"mv=medicalVolume({q(f)});"
                    "mv2=updateOrientation(mv,'diagonal');")

    # ---------- seeded fuzz ----------
    def test_seeded_fuzz(self):
        rng = np.random.default_rng(573)
        cases = 0
        elements = 0
        mismatches = 0
        codes = [["inferior", "left", "posterior"],
                 ["inferior", "posterior", "left"],
                 ["posterior", "left", "inferior"],
                 ["left", "anterior", "superior"],
                 ["superior", "right", "anterior"]]
        with tempfile.TemporaryDirectory() as td:
            for trial in range(12):
                shape = tuple(int(x) for x in
                              rng.integers(2, 6, size=3))
                V = rng.integers(0, 50, size=shape) \
                    .astype(float)
                f = os.path.join(td, "v.nii")
                code = codes[trial % len(codes)]
                code_lit = "[" + " ".join(
                    f"'{w}'" for w in code) + "]"
                # string array literal via concatenation
                code_src = '["' + '" "'.join(code) + '"]' 
                e = env(
                    f"niftiwrite({lit3(V)},{q(f)});"
                    f"mv=medicalVolume({q(f)});"
                    f"mv2=updateOrientation(mv,{code_src});"
                    "dm=mv2.DataDimensionMeaning;"
                    "sm=sum(mv2.Voxels(:));"
                    "idem=isequal(mv2.Voxels,"
                    f"updateOrientation(mv2,{code_src})"
                    ".Voxels);")
                got = [c for c in e["dm"].data[0]]
                if got != code:
                    mismatches += 1
                if e["sm"][0, 0] != V.sum():
                    mismatches += 1
                if not bool(e["idem"][0, 0]):
                    mismatches += 1
                cases += 1
                elements += int(V.size) + 3
            for trial in range(10):
                shape = tuple(int(x) for x in
                              rng.integers(2, 7, size=3))
                V = rng.integers(0, 200, size=shape) \
                    .astype(float)
                f = os.path.join(td, "w.nii")
                endian = "big" if trial % 2 else "little"
                e = env(
                    f"niftiwrite({lit3(V)},{q(f)},"
                    "'Version','NIfTI2',"
                    f"'Endian','{endian}');"
                    f"W=niftiread({q(f)});s=sum(W(:));")
                if e["s"][0, 0] != V.sum():
                    mismatches += 1
                cases += 1
                elements += int(V.size)
            for trial in range(10):
                # random box regionprops vs analytic truth
                r0, c0, s0 = (int(x) for x in
                              rng.integers(1, 4, size=3))
                dr, dc, ds = (int(x) for x in
                              rng.integers(1, 5, size=3))
                e = env(
                    "BW=false(12,12,12);"
                    f"BW({r0}:{r0 + dr - 1},"
                    f"{c0}:{c0 + dc - 1},"
                    f"{s0}:{s0 + ds - 1})=true;"
                    "st=regionprops3(BW);"
                    "v=st.Volume;cen=st.Centroid;"
                    "bb=st.BoundingBox;")
                vol = dr * dc * ds
                cen = [c0 + (dc - 1) / 2, r0 + (dr - 1) / 2,
                       s0 + (ds - 1) / 2]
                if e["v"][0, 0] != vol:
                    mismatches += 1
                if not np.allclose(e["cen"][0], cen):
                    mismatches += 1
                if not np.allclose(
                        e["bb"][0],
                        [c0 - 0.5, r0 - 0.5, s0 - 0.5,
                         dc, dr, ds]):
                    mismatches += 1
                cases += 1
                elements += vol + 9
        print(f"compat573 fuzz: {cases} cases, "
              f"{elements} elements, "
              f"{mismatches} mismatches")
        self.assertEqual(mismatches, 0)

    # --- pins: honest remainders ---
    @unittest.expectedFailure
    def test_d1b_dot_syntax_pinned(self):
        with tempfile.TemporaryDirectory() as td:
            f = os.path.join(td, "v.nii")
            e = env(f"niftiwrite(ones(2,3,4),{q(f)});"
                    f"mv=medicalVolume({q(f)});"
                    "mv2=mv.updateOrientation('coronal');"
                    "c=class(mv2);")
            self.assertEqual(e["c"], "medicalVolume")

    @unittest.expectedFailure
    def test_d2b_interactive_rendering_pinned(self):
        e = env("v=volshow(ones(3,3,3));"
                "c=class(v.Parent);")
        self.assertIn("Figure", e["c"])

    @unittest.expectedFailure
    def test_d4b_jpeg2000_pinned(self):
        with tempfile.TemporaryDirectory() as td:
            f = os.path.join(td, "j2k.dcm")
            dicom_file(f, image_dataset(
                8, 8, 8, encapsulated(b"\x00" * 32)),
                transfer="1.2.840.10008.1.2.4.90")
            e = env(f"X=dicomread({q(f)});s=sum(X(:));")
            self.assertGreaterEqual(e["s"][0, 0], 0)

    @unittest.expectedFailure
    def test_d7b_crofton_surface_area_pinned(self):
        e = env("BW=false(9,9,3);BW(4:6,4:6,1:3)=true;"
                "st=regionprops3(BW,'SurfaceArea');"
                "sa=st.SurfaceArea;")
        self.assertAlmostEqual(e["sa"][0, 0], 41.07,
                               places=2)


if __name__ == "__main__":
    unittest.main()
