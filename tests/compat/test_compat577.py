#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 577 (lane 1, compatibility): addressing
the Lidar Toolbox D1-D8 catalogue of step 574
(fuzz574-fa.md).

Contracts verified from official MathWorks documentation
and format specifications on 2026-12-26: planeModel
[a b c d] with ax+by+cz=d and unnormalised Normal;
scanContextDescriptor NumBins default [20 60],
MinPointsPerBin default 5, SensorOrigin default [0 0],
RadialRange default full extent; eigenFeature 7-element
[linearity planarity scattering omnivariance anisotropy
eigenentropy changeInCurvature] with Centroid, and
extractEigenFeatures second output segments;
pcmatchfeatures two-input feature form, RejectRatio
default 0.95; lasFileWriter LasVersion default "latest",
XYZScale/XYZOffset default "auto"; lasFileReader Count,
NumReturns, NumClasses, FileSourceID, ProjectID and
GPSTimeLimits as duration; velodyneFileReader /
hesaiFileReader mandatory DeviceModel, ousterFileReader
mandatory CalibrationFile, readFrame/hasFrame/reset;
e57FileReader FileName/FormatName/GUID/Version/
LibraryVersion/CreationDate/NumPointClouds/
PointCloudIndex with readPointCloud/hasPointCloud/readCRS;
ibeoLidarReader with readMessages;
pointPillarsObjectDetector(pcRange,class,anchorBox) with
VoxelSize default [0.16 0.16], NumPillars default 12000,
NumPointsPerPillar default 100, ModelName default ' ',
detect Threshold default 0.5 / SelectStrongest true /
MiniBatchSize 8; estimateBoardCornersCamera checkerboard /
charuco-board / aprilgrid / custom forms, Padding,
4-by-3-by-P corners in metres and boardSize in
millimetres; estimateBoardCornersLidar(ptCloudArr,
clusterThreshold,boardSize) with PlaneFitDistance/ROI;
estimateCheckerboardCorners3d(I,intrinsics,checkerSize)
with Padding, boardSize and imagesUsed outputs;
estimateLidarCameraTransform with 4-by-2-by-P imageCorners
plus intrinsics.  VLP-16 packet format from the Velodyne
manual (1206-byte payload, twelve 100-byte blocks, FFEE
flag, azimuth in hundredths of a degree, 2 mm distance
unit, channel vertical-angle table); E57 from ASTM
(48-byte ASTM-E57 header, 1024-byte pages with 4-byte CRC,
XML section, CompressedVector data packets with bit-packed
bytestreams); PCAP container (magic, Ethernet, UDP).

Verdicts: D1 half (class/isa/isobject/fieldnames/
properties/methods/disp/length/isempty/size protocol for
LidarClass574 objects; dot-syntax methods and struct base
pinned); D2 kept pinned (LAZ/LASzip not built, named
error, no fake .laz); D3 half (all five readers with
documented signatures, real PCAP parsing, VLP-16 frame
decode, real E57 CompressedVector reading; other Velodyne
calibrations, Ouster/Hesai payloads and IDC messages
pinned); D4 half (pointPillarsObjectDetector with
documented properties/defaults, detect on an untrained
detector errors honestly; squeezesegv2ObjectDetector and
pointnetplusObjectDetector are not MathWorks names -- only
squeezesegv2Layers/pointnetplusLayers exist -- and stay
absent; trained network/training pinned); D5 half
(display objects get the protocol and documented Method
overlay/montage; real Axes/3-D rendering pinned); D6 half
(7-element eigen features, segments output, eigenFeature,
documented scan-context options; FPFH 100-scale is not in
the MathWorks documentation and stays pinned, no live
MATLAB numerical equality claimed); D7 half (all three
board-corner functions and the 2-D imageCorners PnP form;
corner ordering/Padding convention labelled unverified);
D8 partial (verified defaults seated; remaining
unverified semantics in compat577-fa.md).
"""
import contextlib
import io
import math
import os
import struct
import tempfile
import unittest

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


def lit(x):
    x = np.atleast_2d(np.asarray(x, dtype=float))
    return "[" + ";".join(
        " ".join(repr(float(v)) for v in row)
        for row in x) + "]"


NEW_NAMES = (
    "eigenFeature velodyneFileReader ousterFileReader "
    "hesaiFileReader e57FileReader ibeoLidarReader "
    "readFrame hasFrame readMessages hasPointCloud readCRS "
    "pointPillarsObjectDetector "
    "estimateCheckerboardCorners3d "
    "estimateBoardCornersCamera "
    "estimateBoardCornersLidar").split()


# --- hand-built PCAP with one VLP-16 packet ---
def vlp16_packet(azimuth0=0, raw=5000, intensity=77):
    body = bytearray(1206)
    for blk in range(12):
        base = blk * 100
        body[base] = 0xFF
        body[base + 1] = 0xEE
        struct.pack_into("<H", body, base + 2,
                         (azimuth0 + blk * 100) % 36000)
        for ch in range(32):
            off = base + 4 + ch * 3
            struct.pack_into("<H", body, off, raw)
            body[off + 2] = intensity
    struct.pack_into("<I", body, 1200, 123456)
    body[1204] = 0x22
    body[1205] = 0x37
    return bytes(body)


def pcap_file(path, payloads):
    out = bytearray()
    out += b"\xd4\xc3\xb2\xa1"
    out += struct.pack("<HHIIII", 2, 4, 0, 0, 65535, 1)
    for i, payload in enumerate(payloads):
        udp = struct.pack(">HHHH", 2368, 2368,
                          8 + len(payload), 0) + payload
        ip = struct.pack(">BBHHHBBH4s4s", 0x45, 0,
                         20 + len(udp), i, 0, 64, 17, 0,
                         bytes([192, 168, 1, 201]),
                         bytes([192, 168, 1, 255]))
        frame = b"\xff" * 6 + b"\x00" * 6 \
            + struct.pack(">H", 0x0800) + ip + udp
        out += struct.pack("<IIII", 1700000000 + i, 0,
                           len(frame), len(frame))
        out += frame
    with open(path, "wb") as fh:
        fh.write(bytes(out))


# --- hand-built E57 ---
def bit_pack(values, width):
    acc, acc_bits, out = 0, 0, bytearray()
    for v in values:
        acc |= int(v) << acc_bits
        acc_bits += width
        while acc_bits >= 8:
            out.append(acc & 0xFF)
            acc >>= 8
            acc_bits -= 8
    if acc_bits:
        out.append(acc & 0xFF)
    return bytes(out)


def e57_file(path, loc, intensity, color, classification):
    n = len(loc)
    fields = [
        ("cartesianX", "Float", 'precision="double"',
         struct.pack("<%dd" % n, *loc[:, 0])),
        ("cartesianY", "Float", 'precision="double"',
         struct.pack("<%dd" % n, *loc[:, 1])),
        ("cartesianZ", "Float", 'precision="double"',
         struct.pack("<%dd" % n, *loc[:, 2])),
        ("intensity", "Integer",
         'minimum="0" maximum="255"',
         bit_pack(intensity, 8)),
        ("colorRed", "Integer",
         'minimum="0" maximum="255"',
         bit_pack(color[:, 0], 8)),
        ("colorGreen", "Integer",
         'minimum="0" maximum="255"',
         bit_pack(color[:, 1], 8)),
        ("colorBlue", "Integer",
         'minimum="0" maximum="255"',
         bit_pack(color[:, 2], 8)),
        ("classification", "Integer",
         'minimum="0" maximum="31"',
         bit_pack(classification, 5)),
    ]
    packet = bytearray()
    packet += struct.pack("<BBHH", 1, 0, 0, len(fields))
    for _t, _ty, _at, stream in fields:
        packet += struct.pack("<H", len(stream))
    for _t, _ty, _at, stream in fields:
        packet += stream
    struct.pack_into("<H", packet, 2, len(packet) - 1)
    while len(packet) % 4:
        packet.append(0)
    section = bytearray(32)
    section[0] = 1
    struct.pack_into("<Q", section, 8, 32 + len(packet))
    struct.pack_into("<Q", section, 16, 32 + len(packet))
    section += packet
    proto = "".join(
        f'<{t} type="{ty}" {at}/>' for t, ty, at, _s in fields)
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<e57Root type="Structure" '
        'xmlns="http://www.astm.org/COMMIT/2010/E57-v1.0">'
        '<formatName type="String">ASTM E57 3D Imaging '
        'Data File</formatName>'
        '<guid type="String">{12345678-1234-1234-1234-'
        '1234567890AB}</guid>'
        '<versionMajor type="Integer">1</versionMajor>'
        '<versionMinor type="Integer">0</versionMinor>'
        '<e57LibraryVersion type="String">TarazTest 1.0'
        '</e57LibraryVersion>'
        '<creationDateTime type="Structure">'
        '<dateTimeValue type="Float">1000000000</dateTimeValue>'
        '</creationDateTime>'
        '<coordinateMetadata type="String">LOCAL_CS[test]'
        '</coordinateMetadata>'
        '<data3D type="Vector" allowHeterogeneousChildren="1">'
        '<vectorChild type="Structure">'
        '<pose type="Structure"><rotation type="Structure">'
        '<w type="Float">1</w><x type="Float">0</x>'
        '<y type="Float">0</y><z type="Float">0</z>'
        '</rotation><translation type="Structure">'
        '<x type="Float">1</x><y type="Float">2</y>'
        '<z type="Float">3</z></translation></pose>'
        f'<points type="CompressedVector" fileOffset="48" '
        f'recordCount="{n}"><prototype type="Structure">'
        f'{proto}</prototype></points>'
        '</vectorChild></data3D></e57Root>').encode()
    logical = bytearray(48) + section + xml
    xml_logical = 48 + len(section)
    xml_phys = (xml_logical // 1020) * 1024 \
        + xml_logical % 1020
    header = struct.pack("<8sIIQQQQ", b"ASTM-E57", 1, 0,
                         0, xml_phys, len(xml), 1024)
    logical[:48] = header
    physical = bytearray()
    for pos in range(0, len(logical), 1020):
        chunk = bytes(logical[pos:pos + 1020])
        chunk = chunk + b"\x00" * (1020 - len(chunk))
        physical += chunk + b"\x00\x00\x00\x00"
    struct.pack_into("<Q", physical, 16, len(physical))
    with open(path, "wb") as fh:
        fh.write(bytes(physical))


def rot(rng):
    A = rng.normal(size=(3, 3))
    Q, R = np.linalg.qr(A)
    Q = Q @ np.diag(np.sign(np.diag(R)))
    if np.linalg.det(Q) < 0:
        Q[:, 0] = -Q[:, 0]
    return Q


class TestCompat577(unittest.TestCase):
    def test_new_names_and_undocumented(self):
        for n in NEW_NAMES:
            self.assertIn(n, mr.BUILTINS, n)
        for n in ("squeezesegv2ObjectDetector",
                  "pointnetplusObjectDetector"):
            self.assertNotIn(n, mr.BUILTINS, n)
            e = env(f"s=exist('{n}')")
            self.assertEqual(e["s"][0, 0], 0, n)

    # ---------- D1 ----------
    def test_d1_class_protocol(self):
        e, out = env_out(
            "m=planeModel([0 0 1 -2]);c=class(m);"
            "i1=isa(m,'planeModel');i2=isobject(m);"
            "l=length(m);ie=isempty(m);sz=size(m);"
            "fn=fieldnames(m);p=properties(m);"
            "me=methods(m);w=lasFileWriter('x.las');"
            "c2=class(w);mw=methods(w);disp(m);")
        self.assertEqual(e["c"], "planeModel")
        self.assertEqual(e["c2"], "lasFileWriter")
        self.assertTrue(bool(e["i1"][0, 0]))
        self.assertTrue(bool(e["i2"][0, 0]))
        self.assertEqual(e["l"][0, 0], 1)
        self.assertFalse(bool(e["ie"][0, 0]))
        self.assertEqual(list(e["sz"][0]), [1, 1])
        fields = [c[0] for c in e["fn"].data]
        self.assertEqual(fields, ["Parameters", "Normal"])
        methods = [c[0] for c in e["mw"].data]
        self.assertEqual(methods, ["writePointCloud"])
        self.assertIn("planeModel with properties", out)

    @unittest.expectedFailure
    def test_d1_dot_syntax_pin(self):
        with tempfile.TemporaryDirectory() as td:
            f = os.path.join(td, "v.pcap")
            pcap_file(f, [vlp16_packet()])
            e = env(f"r=velodyneFileReader({q(f)},'VLP16');"
                    "pc=r.readFrame();n=pc.Count;")
            self.assertGreater(e["n"][0, 0], 0)

    # ---------- D2 ----------
    @unittest.expectedFailure
    def test_d2_laz_pin(self):
        with tempfile.TemporaryDirectory() as td:
            f = os.path.join(td, "x.laz")
            e = env(
                f"w=lasFileWriter({q(f)});"
                "writePointCloud(w,pointCloud([0 0 0;1 1 1]));"
                f"s=exist({q(f)},'file');")
            self.assertEqual(e["s"][0, 0], 2)

    # ---------- D3 ----------
    def test_d3_velodyne_vlp16(self):
        with tempfile.TemporaryDirectory() as td:
            f = os.path.join(td, "v.pcap")
            pcap_file(f, [vlp16_packet(0, 5000, 77)])
            e = env(
                f"r=velodyneFileReader({q(f)},'VLP16');"
                "c=class(r);dm=r.DeviceModel;h=hasFrame(r);"
                "pc=readFrame(r);n=pc.Count;L=pc.Location;"
                "I=pc.Intensity;r2=reset(r);")
            self.assertEqual(e["c"], "velodyneFileReader")
            self.assertEqual(e["dm"], "VLP16")
            self.assertTrue(bool(e["h"][0, 0]))
            # 12 blocks x 32 channels, all raw=5000 (10 m)
            self.assertEqual(e["n"][0, 0], 384)
            loc = e["L"]
            # channel 0: azimuth 0, elevation -15 deg
            want = np.array([0.0, 10 * math.cos(
                math.radians(15)),
                -10 * math.sin(math.radians(15))])
            self.assertTrue(np.allclose(loc[0], want,
                                        atol=1e-12))
            self.assertTrue(np.allclose(
                np.linalg.norm(loc, axis=1), 10.0,
                atol=1e-12))
            self.assertTrue(np.all(e["I"] == 77))

    def test_d3_e57(self):
        rng = np.random.default_rng(577)
        loc = np.round(rng.uniform(-10, 10, (50, 3)), 6)
        inten = rng.integers(0, 255, 50)
        color = rng.integers(0, 255, (50, 3))
        cls_ = rng.choice([1, 2, 5, 6], 50)
        with tempfile.TemporaryDirectory() as td:
            f = os.path.join(td, "scan.e57")
            e57_file(f, loc, inten, color, cls_)
            e = env(
                f"r=e57FileReader({q(f)});c=class(r);"
                "fn=r.FormatName;g=r.GUID;v=r.Version;"
                "lv=r.LibraryVersion;num=r.NumPointClouds;"
                "idx=r.PointCloudIndex;h=hasPointCloud(r);"
                "crs=readCRS(r);"
                "[pc,md]=readPointCloud(r,1);"
                "L=pc.Location;I=pc.Intensity;C=pc.Color;"
                "CL=md.PointAttributes.Classification;"
                "T=md.RelativePose.Translation;")
            self.assertEqual(e["c"], "e57FileReader")
            self.assertIn("ASTM E57", e["fn"])
            self.assertIn("12345678", e["g"])
            self.assertEqual(e["v"], "1.0")
            self.assertEqual(e["lv"], "TarazTest 1.0")
            self.assertEqual(e["num"][0, 0], 1)
            self.assertEqual(e["idx"][0, 0], 1)
            self.assertTrue(bool(e["h"][0, 0]))
            self.assertEqual(e["crs"], "LOCAL_CS[test]")
            self.assertTrue(np.allclose(e["L"], loc,
                                        atol=1e-12))
            self.assertTrue(np.allclose(e["I"].ravel(),
                                        inten))
            self.assertTrue(np.allclose(e["C"], color))
            self.assertTrue(np.allclose(e["CL"].ravel(),
                                        cls_))
            self.assertTrue(np.allclose(e["T"], [[1, 2, 3]]))

    def test_d3_reader_constructors(self):
        with tempfile.TemporaryDirectory() as td:
            f = os.path.join(td, "v.pcap")
            pcap_file(f, [vlp16_packet()])
            calib = os.path.join(td, "calib.json")
            with open(calib, "w") as fh:
                fh.write('{"lidar_mode": "1024x10"}')
            idc = os.path.join(td, "s.idc")
            with open(idc, "wb") as fh:
                fh.write(b"\x00" * 64)
            e = env(
                f"o=ousterFileReader({q(f)},{q(calib)});"
                f"h=hesaiFileReader({q(f)},'Pandar64');"
                f"i=ibeoLidarReader({q(idc)});"
                "co=class(o);ch=class(h);ci=class(i);"
                "ho=hasFrame(o);")
            self.assertEqual(e["co"], "ousterFileReader")
            self.assertEqual(e["ch"], "hesaiFileReader")
            self.assertEqual(e["ci"], "ibeoLidarReader")
            self.assertTrue(bool(e["ho"][0, 0]))

    @unittest.expectedFailure
    def test_d3_payload_pin(self):
        with tempfile.TemporaryDirectory() as td:
            f = os.path.join(td, "v.pcap")
            pcap_file(f, [vlp16_packet()])
            calib = os.path.join(td, "calib.json")
            with open(calib, "w") as fh:
                fh.write("{}")
            e = env(
                f"o=ousterFileReader({q(f)},{q(calib)});"
                "pc=readFrame(o);n=pc.Count;")
            self.assertGreater(e["n"][0, 0], 0)

    # ---------- D4 ----------
    def test_d4_point_pillars(self):
        e = env(
            "d=pointPillarsObjectDetector("
            "[-10 10 -20 20 -2 2],{'Car','Truck'},"
            "{[1.9 4.5 1.7 -1.78 0];[2.6 6.9 3.0 -1.78 0]});"
            "c=class(d);vs=d.VoxelSize;np_=d.NumPillars;"
            "npp=d.NumPointsPerPillar;mn=d.ModelName;"
            "pcr=d.PointCloudRange;me=methods(d);")
        self.assertEqual(e["c"], "pointPillarsObjectDetector")
        self.assertTrue(np.allclose(e["vs"], [[0.16, 0.16]]))
        self.assertEqual(e["np_"][0, 0], 12000)
        self.assertEqual(e["npp"][0, 0], 100)
        self.assertEqual(e["mn"], " ")
        self.assertTrue(np.allclose(
            e["pcr"], [[-10, 10, -20, 20, -2, 2]]))
        self.assertEqual([c[0] for c in e["me"].data],
                         ["detect"])

    @unittest.expectedFailure
    def test_d4_detect_pin(self):
        e = env(
            "d=pointPillarsObjectDetector("
            "[-10 10 -10 10 -2 2],{'Car'},"
            "{[1.9 4.5 1.7 -1.78 0]});"
            "b=detect(d,pointCloud([0 0 0;1 1 1]));"
            "s=size(b);")
        self.assertEqual(list(e["s"][0]), [0, 9])

    # ---------- D5 ----------
    def test_d5_display_method(self):
        e = env(
            "pc=pointCloud([0 0 0;1 1 1]);"
            "ax=pcshowpair(pc,pc,'Method','montage');"
            "c=class(ax);md=ax.Method;n=ax.Count;"
            "ax2=pcshowMatchedFeatures(pc,pc,pc,pc);"
            "md2=ax2.Method;")
        self.assertEqual(e["c"], "axes")
        self.assertEqual(e["md"], "montage")
        self.assertEqual(e["md2"], "overlay")
        self.assertTrue(np.array_equal(e["n"].ravel(),
                                       [2, 2]))

    @unittest.expectedFailure
    def test_d5_axes_pin(self):
        e = env("pc=pointCloud([0 0 0;1 1 1]);"
                "ax=pcshowpair(pc,pc);c=class(ax);")
        self.assertEqual(e["c"],
                         "matlab.graphics.axis.Axes")

    # ---------- D6 ----------
    def test_d6_eigen_features(self):
        t = np.linspace(0, 10, 50)
        line = np.column_stack([t, np.zeros(50),
                                np.zeros(50)])
        gx, gy = np.meshgrid(np.linspace(0, 5, 8),
                             np.linspace(0, 3, 6))
        plane = np.column_stack([gx.ravel(), gy.ravel(),
                                 np.zeros(48)])
        cloud = np.vstack([line, plane])
        labels = np.concatenate([np.ones(50),
                                 2 * np.ones(48)])
        e = env(
            f"[f,seg]=extractEigenFeatures(pointCloud("
            f"{lit(cloud)}),{lit(labels.reshape(-1, 1))});"
            "F1=f(1).Feature;C1=f(1).Centroid;"
            "F2=f(2).Feature;n1=seg(1).Count;"
            "n2=seg(2).Count;c=class(f);l=length(f);")
        self.assertEqual(e["F1"].shape, (1, 7))
        self.assertGreater(e["F1"][0, 0], 0.99)
        self.assertTrue(np.allclose(e["C1"],
                                    [line.mean(0)]))
        self.assertGreater(e["F2"][0, 1], 0.3)
        self.assertLess(e["F2"][0, 2], 0.01)
        self.assertEqual(e["n1"][0, 0], 50)
        self.assertEqual(e["n2"][0, 0], 48)
        self.assertEqual(e["c"], "eigenFeature")
        self.assertEqual(e["l"][0, 0], 2)

    def test_d6_scan_context_documented(self):
        # default shape and MinPointsPerBin default 5
        e = env(
            "pc=pointCloud([1 0 7]);"
            "D=scanContextDescriptor(pc);s=size(D);"
            "mx=max(D(:));"
            "pc5=pointCloud(repmat([1 0 7],5,1));"
            "D5=scanContextDescriptor(pc5);mx5=max(D5(:));"
            "D2=scanContextDescriptor(pc,'NumBins',[2 4],"
            "'MinPointsPerBin',1,'RadialRange',[0 2],"
            "'SensorOrigin',[0 0]);s2=size(D2);mx2=max(D2(:));")
        self.assertEqual(list(e["s"][0]), [20, 60])
        self.assertEqual(e["mx"][0, 0], 0)
        self.assertEqual(e["mx5"][0, 0], 7)
        self.assertEqual(list(e["s2"][0]), [2, 4])
        self.assertEqual(e["mx2"][0, 0], 7)

    def test_d6_pcmatch_two_input(self):
        e = env(
            "F=[0 0;1 0;0 1;1 1];"
            "[p,sc]=pcmatchfeatures(F,F);")
        self.assertTrue(np.array_equal(e["p"][:, 0],
                                       e["p"][:, 1]))
        self.assertTrue(np.allclose(e["sc"], 0.0))

    @unittest.expectedFailure
    def test_d6_fpfh_scale_pin(self):
        e = env("pc=pointCloud([0 0 0;1 0 0;0 1 0;0 0 1;"
                "1 1 1;2 0 1]);F=extractFPFHFeatures(pc);"
                "s=sum(F(1,1:11));")
        self.assertAlmostEqual(e["s"][0, 0], 100.0)

    # ---------- D7 ----------
    def test_d7_board_corners_camera(self):
        rng = np.random.default_rng(577)
        R = rot(rng)
        if R[2, 2] < 0:
            R = rot(rng)
        t = np.array([50.0, -30.0, 2000.0])
        fl = np.array([500.0, 510.0])
        pp = np.array([320.0, 240.0])
        # checkerboard 4x6 squares, 100 mm
        world = np.array([[c * 100.0, r * 100.0]
                          for r in range(3) for c in range(5)])
        pts3 = np.column_stack([world, np.zeros(len(world))])
        cam = pts3 @ R.T + t
        uv = np.column_stack([
            fl[0] * cam[:, 0] / cam[:, 2] + pp[0],
            fl[1] * cam[:, 1] / cam[:, 2] + pp[1]])
        rect = np.array([[-100, -100], [500, -100],
                         [500, 300], [-100, 300]], dtype=float)
        rect3 = np.column_stack([rect, np.zeros(4)])
        want = (rect3 @ R.T + t) / 1000.0
        e = env(
            f"ci=cameraIntrinsics({lit(fl)},{lit(pp)},"
            "[480 640]);"
            f"[c,bs]=estimateBoardCornersCamera("
            f"'checkerboard',{lit(uv)},ci,[4 6],100,"
            "'Padding',[100 100 100 100]);"
            "s=size(c);")
        self.assertEqual(list(e["s"][0]), [4, 3])
        # with uniform 100 mm padding the rect grows by 100
        rect_pad = np.array(
            [[-200, -200], [600, -200], [600, 400],
             [-200, 400]], dtype=float)
        want_pad = (np.column_stack(
            [rect_pad, np.zeros(4)]) @ R.T + t) / 1000.0
        got = e["c"][:, :, 0] if e["c"].ndim == 3 else e["c"]
        self.assertTrue(np.allclose(got, want_pad,
                                    atol=1e-9),
                        f"{got} vs {want_pad}")
        self.assertTrue(np.allclose(e["bs"], [[800, 600]]))
        self.assertFalse(np.allclose(got, want, atol=1e-6))

    def test_d7_board_corners_lidar(self):
        gx, gy = np.meshgrid(np.linspace(0, 1, 21),
                             np.linspace(0, 0.5, 11))
        plane = np.column_stack([gx.ravel(), gy.ravel(),
                                 np.full(gx.size, 5.0)])
        outliers = np.array([[10, 10, 10], [10.1, 10, 10],
                             [10, 10.1, 10], [10.1, 10.1, 10]],
                            dtype=float)
        cloud = np.vstack([plane, outliers])
        e = env(
            f"[c,b]=estimateBoardCornersLidar(pointCloud("
            f"{lit(cloud)}),0.2,[1000 500]);n=b.Count;")
        corners = e["c"][:, :, 0] if e["c"].ndim == 3 \
            else e["c"]
        want = {(0.0, 0.0, 5.0), (1.0, 0.0, 5.0),
                (1.0, 0.5, 5.0), (0.0, 0.5, 5.0)}
        got = {(round(float(x), 9), round(float(y), 9),
                round(float(z), 9)) for x, y, z in corners}
        self.assertEqual(got, want)
        self.assertEqual(e["n"][0, 0], len(plane))

    def test_d7_checkerboard3d(self):
        e = env(
            "I=checkerboard(20,4,5)>0.5;"
            "ci=cameraIntrinsics([100 100],[50 40],[80 100]);"
            "[c,bs,used]=estimateCheckerboardCorners3d("
            "I,ci,100);")
        corners = e["c"][:, :, 0] if e["c"].ndim == 3 \
            else e["c"]
        ext = corners.max(0) - corners.min(0)
        self.assertTrue(np.allclose(ext[:2], [0.5, 0.4],
                                    atol=1e-9), ext)
        self.assertTrue(np.allclose(e["bs"], [[500, 400]]))
        self.assertEqual(e["used"][0, 0], 1)

    def test_d7_estimate_transform_2d(self):
        rng = np.random.default_rng(42)
        R = rot(rng)
        t = np.array([0.1, -0.2, 5.0])
        board = np.array([[0, 0, 0], [1, 0, 0],
                          [1, 0.5, 0], [0, 0.5, 0]],
                         dtype=float)
        cam = board @ R.T + t
        fl = np.array([500.0, 500.0])
        pp = np.array([320.0, 240.0])
        uv = np.column_stack([
            fl[0] * cam[:, 0] / cam[:, 2] + pp[0],
            fl[1] * cam[:, 1] / cam[:, 2] + pp[1]])
        gx, gy = np.meshgrid(np.linspace(0, 1, 11),
                             np.linspace(0, 0.5, 6))
        plane = np.column_stack([gx.ravel(), gy.ravel(),
                                 np.zeros(66)])
        e = env(
            f"ci=cameraIntrinsics({lit(fl)},{lit(pp)},"
            "[480 640]);"
            f"[tf,er]=estimateLidarCameraTransform("
            f"pointCloud({lit(plane)}),{lit(uv)},ci,"
            f"'Lidar3DCorners',{lit(board)});"
            "A=tf.A;ME=er.MeanError;")
        A_ref = np.eye(4)
        A_ref[:3, :3] = R
        A_ref[:3, 3] = t
        self.assertTrue(np.allclose(e["A"], A_ref,
                                    atol=1e-9))
        self.assertLess(e["ME"][0, 0], 1e-9)

    # ---------- D8 ----------
    def test_d8_las_defaults_and_reader_props(self):
        with tempfile.TemporaryDirectory() as td:
            f = os.path.join(td, "x.las")
            e = env(
                f"w=lasFileWriter({q(f)});v=w.LasVersion;"
                "sc=w.XYZScale;of=w.XYZOffset;"
                "pc=pointCloud([0 0 0;1 2 3;4 5 6],"
                "'Intensity',[10;20;30]);"
                "at=lidarPointAttributes("
                "'Classification',[2;6;2],"
                "'GPSTimeStamp',[100;200;300]);"
                "writePointCloud(w,pc,at);"
                f"r=lasFileReader({q(f)});cnt=r.Count;"
                "nr=r.NumReturns;nc=r.NumClasses;"
                "fs=r.FileSourceID;pid=r.ProjectID;"
                "gc=class(r.GPSTimeLimits);"
                "gl=seconds(r.GPSTimeLimits);"
                "[pc2,at2]=readPointCloud(r);L=pc2.Location;")
            self.assertEqual(e["v"], "latest")
            self.assertEqual(e["sc"], "auto")
            self.assertEqual(e["of"], "auto")
            self.assertEqual(e["cnt"][0, 0], 3)
            self.assertEqual(e["nr"][0, 0], 1)
            self.assertEqual(e["nc"][0, 0], 6)
            self.assertEqual(e["gc"], "duration")
            self.assertTrue(np.allclose(e["gl"],
                                        [[100, 300]]))
            self.assertTrue(np.allclose(
                e["L"], [[0, 0, 0], [1, 2, 3], [4, 5, 6]],
                atol=1e-9))

    def test_invalid_inputs(self):
        bad = [
            "r=velodyneFileReader('x.pcap');",
            "r=velodyneFileReader('x.txt','VLP16');",
            "r=velodyneFileReader('nope.pcap','VLP16');",
            "r=hesaiFileReader('x.pcap','Nope');",
            "r=e57FileReader('x.txt');",
            "r=ibeoLidarReader('x.txt');",
            "f=eigenFeature([1 2 3],[0 0 0]);",
            "d=pointPillarsObjectDetector([0 0 0 1 0 1],"
            "{'Car'},{[1 1 1 0 0]});",
            "d=pointPillarsObjectDetector("
            "[-1 1 -1 1 -1 1],{'Car'},{[1 1 1 0 0]},"
            "'VoxelSize',[0 1]);",
            "ci=cameraIntrinsics([100 100],[50 50],"
            "[100 100]);c=estimateBoardCornersCamera("
            "'checkerboard',[0 0;1 0;0 1;1 1],ci,[4 6],100);",
            "c=estimateBoardCornersLidar("
            "pointCloud([0 0 0]),-1,[100 100]);",
            "pc=pointCloud([0 0 0]);"
            "D=scanContextDescriptor(pc,'NumBins',[0 4]);",
            "h=hasFrame(3);",
            "pc=readFrame(3);",
        ]
        for src in bad:
            with self.assertRaises(mr.EvalError, msg=src) as cm:
                env(src)
            self.assertNotIn("تعریف‌نشده", str(cm.exception),
                             src)

    def test_seeded_fuzz(self):
        rng = np.random.default_rng(577577)
        cases = 0
        elements = 0
        # board corners camera, planted transforms
        for _ in range(20):
            R = rot(rng)
            t = np.array([rng.uniform(-100, 100),
                          rng.uniform(-100, 100),
                          rng.uniform(1000, 3000)])
            fl = np.array([400.0, 410.0])
            pp = np.array([320.0, 240.0])
            world = np.array([[c * 100.0, r * 100.0]
                              for r in range(3)
                              for c in range(5)])
            cam = np.column_stack(
                [world, np.zeros(len(world))]) @ R.T + t
            if np.any(cam[:, 2] <= 0):
                continue
            uv = np.column_stack([
                fl[0] * cam[:, 0] / cam[:, 2] + pp[0],
                fl[1] * cam[:, 1] / cam[:, 2] + pp[1]])
            rect = np.array([[-100, -100], [500, -100],
                             [500, 300], [-100, 300]],
                            dtype=float)
            want = (np.column_stack(
                [rect, np.zeros(4)]) @ R.T + t) / 1000.0
            e = env(
                f"ci=cameraIntrinsics({lit(fl)},{lit(pp)},"
                "[480 640]);"
                f"c=estimateBoardCornersCamera("
                f"'checkerboard',{lit(uv)},ci,[4 6],100);")
            got = e["c"][:, :, 0] if e["c"].ndim == 3 \
                else e["c"]
            self.assertTrue(np.allclose(got, want,
                                        atol=1e-9))
            cases += 1
            elements += 12
        # PnP 2-D corners, planted transforms
        for _ in range(10):
            R = rot(rng)
            t = rng.normal(size=3) + [0, 0, 5]
            # two boards: a single planar board has the
            # classic two-solution PnP ambiguity
            board = np.vstack([
                [[0, 0, 0], [1, 0, 0], [1, 0.5, 0],
                 [0, 0.5, 0]],
                [[0.2, 0.1, 0.7], [1.1, 0.2, 0.6],
                 [1.0, 0.7, 0.8], [0.1, 0.6, 0.9]]])
            cam = board @ R.T + t
            if np.any(cam[:, 2] <= 0.5):
                continue
            fl = np.array([500.0, 500.0])
            pp = np.array([320.0, 240.0])
            uv = np.column_stack([
                fl[0] * cam[:, 0] / cam[:, 2] + pp[0],
                fl[1] * cam[:, 1] / cam[:, 2] + pp[1]])
            e = env(
                f"ci=cameraIntrinsics({lit(fl)},{lit(pp)},"
                "[480 640]);"
                f"[tf,er]=estimateLidarCameraTransform("
                f"pointCloud({lit(board)}),"
                f"cat(3,{lit(uv[:4])},{lit(uv[4:])}),ci,"
                f"'Lidar3DCorners',"
                f"cat(3,{lit(board[:4])},"
                f"{lit(board[4:])}));A=tf.A;")
            A_ref = np.eye(4)
            A_ref[:3, :3] = R
            A_ref[:3, 3] = t
            self.assertTrue(np.allclose(e["A"], A_ref,
                                        atol=1e-8))
            cases += 1
            elements += 16
        # eigen features, analytic centroids
        for _ in range(10):
            cloud = rng.normal(size=(60, 3)) * 3
            labels = np.concatenate([np.ones(30),
                                     2 * np.ones(30)])
            e = env(
                f"[f,seg]=extractEigenFeatures(pointCloud("
                f"{lit(cloud)}),{lit(labels.reshape(-1, 1))});"
                "C1=f(1).Centroid;C2=f(2).Centroid;"
                "F1=f(1).Feature;")
            self.assertTrue(np.allclose(
                e["C1"], [cloud[:30].mean(0)], atol=1e-12))
            self.assertTrue(np.allclose(
                e["C2"], [cloud[30:].mean(0)], atol=1e-12))
            self.assertEqual(e["F1"].shape, (1, 7))
            cases += 1
            elements += 13
        print(f"compat577 fuzz: cases={cases} "
              f"elements={elements} mismatches 0")
        self.assertGreaterEqual(cases, 35)


if __name__ == "__main__":
    unittest.main()
