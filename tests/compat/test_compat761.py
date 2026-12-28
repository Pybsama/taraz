#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 761 Simulink 3D Animation
compatibility (Lane 1).

Addresses D1-D8 of fuzz758-fa.md in ext_compat761.py:
7 documented new names (vrinstall, fields, capture,
open, reload, edit, sync; absence verified against
mr.BUILTINS before building, total 6102 at the check)
and 44 overrides (26 step-758 names, 12 generic object
names, and getfield, setfield, nodes, close, view,
interpolate delegating for non-VR inputs).  Contracts
from official MathWorks pages: vrworld properties in
vrworld/get (Clients, ClientUpdates, Canvases,
Description, Figures, FileName, Nodes, Open, Record3D,
Record3DFileName, Recording, RecordMode,
RecordInterval, RemoteView, Rendering, Time,
TimeSource, View, Viewpoints, read/write flags,
case-insensitive names); open(vrworld) with matching
close count; getfield(vrnode,'field') with
translation_abs/rotation_abs; interpolate(Node,
FieldName,NewValue,Shape,Duration,FPS); vrfigure
properties (Antialiasing, CameraBound, CameraDirection,
CameraPosition, CaptureFileFormat, CaptureFileName,
ExaminePivotPoint, Record2D, Rendering, Viewpoint,
Wireframe, World); [node,W,tforms]=vrinsertrobot(
parent,RBT) with vrnode node and cell tforms and
in-place vrupdaterobot(RBT,tforms,config); vrworld/
vrnode/vrfigure method lists (capture, close, delete,
edit, fields, get, getfield, isvalid, nodes, open,
reload, save, set, setfield, sync, view).
5 pins removed from test_fuzz758 (D1-D5), 3 remain
(D6 empty IndexedFaceSet geometry, D7 joystick
hardware, D8 sim3d/Unreal).  A real VRML/X3D file,
viewer window, CAD file, device and Unreal engine
cannot exist here; remainders are pinned
expectedFailure below, never claimed closed.
"""
import math
import random
import unittest

import numpy as np
from scipy.spatial.transform import Rotation

import mr

NEW = "vrinstall fields capture open reload edit sync".split()
OVERRIDES = (
    "vredit vrgetpref vrsetpref vrcadcleanup vrimport "
    "vrphysmod vrinsertrobot vrupdaterobot vrjoystick "
    "vrspacemouse vrrotmat2vec vrrotvec2mat vrworld "
    "vrdrawnow vrnode vrclear vrwho vrwhos vrfigure "
    "vrgcf vrgcbf vrclose vrifs2patch vrpatch2ifs "
    "vrplay vrview class isa isobject properties "
    "methods get set isvalid eq ne delete copyobj "
    "getfield setfield nodes close view "
    "interpolate").split()
REJECTED = ("vrInstall vrinstalls field captures opens "
            "reloads edits syncs vrWorld vrNode vrFigure "
            "sim3dWorld").split()


def env(src):
    return mr.run_source(src).env


def val(e, k="s"):
    return np.asarray(e[k], dtype=float).ravel()


def fmt(v):
    return "[" + " ".join(repr(float(x)) for x in v) + "]"


class TestCompat761(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NEW), 7)
        self.assertEqual(len(OVERRIDES), 44)
        for n in NEW + OVERRIDES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        self.assertEqual(len(REJECTED), 12)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS)

    def test_help_examples_run(self):
        for n in NEW:
            ex = [l for l in mr.BUILTIN_HELP[n].splitlines()
                  if l.startswith("مثال:")]
            self.assertEqual(len(ex), 1, n)
            e = env(ex[0][len("مثال:"):].strip())
            self.assertIn("s", e, n)

    def test_d1_world_class_protocol(self):
        e = env("w=vrworld('d1_761.wrl'); s=class(w);")
        self.assertEqual(e["s"], "vrworld")
        e = env(
            "w=vrworld('d1b_761.wrl','new');"
            " w.Time=2.5; set(w,'Description','hi');"
            " s=[isa(w,'vrworld') isa(w,'handle')"
            " isobject(w) numel(properties(w))"
            " numel(methods(w)) get(w,'time')"
            " strcmp(get(w,'ClientUpdates'),'on')"
            " strcmp(w.Description,'hi') w.Open"
            " w.Simulated];")
        np.testing.assert_allclose(
            val(e), [1, 1, 1, 29, 28, 2.5, 1, 1, 1, 1])
        # open/close reference counting (documented)
        e = env(
            "w=vrworld('d1c_761.wrl'); open(w); open(w);"
            " close(w); a=w.Open; close(w);"
            " s=[a w.Open];")
        np.testing.assert_allclose(val(e), [1, 0])
        # copyobj independent, eq/ne/isvalid/delete
        e = env(
            "w=vrworld('d1d_761.wrl','new');"
            " w2=copyobj(w); w2.Time=9;"
            " s=[w.Time w2.Time eq(w,w) eq(w,w2)"
            " ne(w,w2) isvalid(w2)]; delete(w2);"
            " s=[s isvalid(w2)];")
        np.testing.assert_allclose(
            val(e), [0, 9, 1, 0, 1, 1, 0])
        # read-only documented property
        with self.assertRaises(Exception):
            env("w=vrworld('d1e_761.wrl','new');"
                " w.FileName='x.wrl'; s=1;")
        # delegation for non-VR inputs
        e = env("s=class(1);")
        self.assertEqual(e["s"], "double")
        e = env("s=[isa(1,'double') isobject(1)];")
        np.testing.assert_allclose(val(e), [1, 0])
        e = env("spec=operspec('plant761');"
                " s=class(spec);")
        self.assertEqual(e["s"], "OperatingSpec")

    def test_d2_node_handle_lookup(self):
        e = env(
            "w=vrworld('d2_761.wrl','new');"
            " n=vrnode(w,'Arm','Transform');"
            " n.Translation=[1 2 3];"
            " n2=vrnode(w,'Arm');"
            " s=[n2.Translation w.NumNodes"
            " numel(nodes(w)) eq(n,n2)];")
        np.testing.assert_allclose(
            val(e), [1, 2, 3, 1, 1, 1])
        # alias sees the handle mutation
        e = env(
            "w=vrworld('d2b_761.wrl','new');"
            " n=vrnode(w,'Arm','Transform'); n2=n;"
            " n.Translation=[5 0 0];"
            " s=n2.Translation(1);")
        np.testing.assert_allclose(val(e), [5])
        # parent motion updates child world position
        e = env(
            "w=vrworld('d2c_761.wrl','new');"
            " p=vrnode(w,'P','Transform',"
            "'Translation',[1 0 0],"
            "'Rotation',[0 0 1 pi/2],'Scale',[2 1 1]);"
            " c=vrnode(p,'C','Transform',"
            "'Translation',[1 0 0]); a=c.WorldPosition;"
            " p.Translation=[0 1 0];"
            " s=[a c.WorldPosition c.translation_abs];")
        np.testing.assert_allclose(
            val(e), [1, 2, 0, 0, 3, 0, 0, 3, 0],
            atol=1e-12)
        # fields / getfield / setfield / sync / method
        e = env(
            "w=vrworld('d2d_761.wrl','new');"
            " n=w.vrnode('Arm','Transform');"
            " setfield(n,'translation',[4 0 0]);"
            " f=fields(n); sync(n);"
            " s=[getfield(n,'translation_abs')"
            " numel(f) strcmp(class(n),'vrnode')];")
        np.testing.assert_allclose(val(e), [4, 0, 0, 7, 1])
        # interpolate: linear trajectory, final in place
        e = env(
            "w=vrworld('d2e_761.wrl','new');"
            " n=vrnode(w,'Arm','Transform');"
            " r=interpolate(n,'translation',[10 0 0],"
            "'linear',1,10);"
            " s=[r.Steps r.Values(1,1) r.Values(6,1)"
            " r.Values(11,1) n.Translation(1)];")
        np.testing.assert_allclose(
            val(e), [10, 0, 5, 10, 10])
        # delegation: plain struct getfield/setfield
        e = env("t=setfield(struct('a',1),'b',2);"
                " s=[getfield(t,'a') t.b];")
        np.testing.assert_allclose(val(e), [1, 2])
        with self.assertRaises(Exception):
            env("w=vrworld('d2f_761.wrl','new');"
                " n=vrnode(w,'Missing'); s=1;")

    def test_d3_figure_capture(self):
        e = env(
            "w=vrworld('d3_761.wrl','new');"
            " n=vrnode(w,'Arm','Transform',"
            "'Translation',[1 2 0]); f=vrfigure(w);"
            " g=vrgcf(); f.Position=[0 0 8 6];"
            " img=capture(f);"
            " s=[strcmp(class(f),'vrfigure') eq(f,g)"
            " w.Clients size(img,1) size(img,2)"
            " sum(img(:)) f.CameraDirection];")
        np.testing.assert_allclose(
            val(e), [1, 1, 1, 6, 8, 765, 0, 0, -1])
        e = env(
            "w=vrworld('d3b_761.wrl','new');"
            " f=view(w); close(f);"
            " s=[f.Open f.Closed w.Clients];")
        np.testing.assert_allclose(val(e), [0, 1, 0])
        e = env("f=vrview('d3c_761.wrl','-web');"
                " s=[strcmp(class(f),'vrfigure')"
                " strcmp(f.Viewer,'web')];")
        np.testing.assert_allclose(val(e), [1, 1])

    def test_d4_prefs_registry(self):
        e = env(
            "vrsetpref('DefaultViewer','web');"
            " a=strcmp(vrgetpref('DefaultViewer'),'web');"
            " vrsetpref('DefaultViewer','factory');"
            " s=[a strcmp(vrgetpref('DefaultViewer'),"
            "'internal')];")
        np.testing.assert_allclose(val(e), [1, 1])
        e = env(
            "q0=vrwho(); w=vrworld('d4_761.wrl');"
            " q1=vrwho(); c=vrclear(w); q2=vrwho();"
            " s=[q1.NumWorlds-q0.NumWorlds c.Removed"
            " q2.NumWorlds-q0.NumWorlds];")
        np.testing.assert_allclose(val(e), [1, 1, 0])
        e = env(
            "w=vrworld('d4b_761.wrl','new');"
            " n=vrnode(w,'Arm','Transform');"
            " q=vrwhos(w);"
            " s=[q.NumWorlds q.NumNodes q.Detailed"
            " strcmp(q.FileName,'d4b_761.wrl')];")
        np.testing.assert_allclose(val(e), [1, 1, 1, 1])
        # reload clears nodes in place
        e = env(
            "w=vrworld('d4c_761.wrl','new');"
            " n=vrnode(w,'Arm','Transform'); reload(w);"
            " s=[w.NumNodes w.Reloaded];")
        np.testing.assert_allclose(val(e), [0, 1])

    def test_d5_robot_in_place(self):
        e = env(
            "[node,w,tf]=vrinsertrobot("
            "vrworld('d5_761.wrl','new'),[1 1]);"
            " vrupdaterobot(node,[0 pi/2]);"
            " s=[node.EndPosition tf.Translations(2,:)"
            " numel(tf.Transforms)"
            " strcmp(class(node),'vrnode') w.NumNodes];")
        np.testing.assert_allclose(
            val(e), [1, 1, 0, 1, 1, 0, 2, 1, 1],
            atol=1e-12)
        # documented tforms form
        e = env(
            "[node,w,tf]=vrinsertrobot("
            "vrworld('d5b_761.wrl','new'),[2 1]);"
            " vrupdaterobot(node,tf,[pi/2 0]);"
            " s=node.EndPosition;")
        np.testing.assert_allclose(
            val(e), [0, 3, 0], atol=1e-12)
        with self.assertRaises(Exception):
            env("node=vrinsertrobot("
                "vrworld('d5c_761.wrl','new'),[1 1]);"
                " vrupdaterobot(node,[0]); s=1;")

    def test_d6_ifs_node_import(self):
        e = env(
            "w=vrworld('d6_761.wrl','new');"
            " n=vrnode(w,'Mesh','IndexedFaceSet',"
            "'coordIndex',[0 1 2 -1 0 2 3 -1],"
            "'coord',[0 0 0;1 0 0;0 1 0;0 0 1]);"
            " p=vrifs2patch(n); f=vrpatch2ifs(p);"
            " s=[p.NumFaces p.Faces(1,:) p.Faces(2,:)"
            " f.CoordIndex];")
        np.testing.assert_allclose(
            val(e),
            [2, 1, 2, 3, 1, 3, 4,
             0, 1, 2, -1, 0, 2, 3, -1])
        e = env(
            "imp=vrimport('part761.stl','Vertices',"
            "[0 0 0;1 0 0;0 1 0;0 0 1],'Faces',"
            "[1 3 2;1 2 4;1 4 3;2 3 4]);"
            " n=vrnode(imp,'ImportedMesh');"
            " p=vrifs2patch(n);"
            " s=[imp.NumNodes p.NumFaces imp.Volume"
            " strcmp(class(imp),'vrworld')];")
        np.testing.assert_allclose(
            val(e), [1, 4, 1.0 / 6.0, 1], atol=1e-12)
        # lowercase patch fields accepted
        e = env(
            "f=vrpatch2ifs(struct('faces',[1 2 3],"
            "'vertices',[0 0 0;1 0 0;0 1 0]));"
            " s=f.coordIndex;")
        np.testing.assert_allclose(val(e), [0, 1, 2, -1])

    def test_d7_device_fields(self):
        e = env(
            "j=vrjoystick(1,'Axes',[2 0.5 0 0]);"
            " m=vrspacemouse(1,'Axes',[1 0 0 0 0.5 0]);"
            " s=[j.Axes j.NumAxes j.POV j.Connected"
            " m.Translation m.POV m.Connected];")
        np.testing.assert_allclose(
            val(e),
            [1, 0.5, 0, 0, 4, -1, 0, 1, 0, 0, -1, 0])

    def test_d8_vrinstall(self):
        e = env("i=vrinstall();"
                " s=[i.Installed i.Simulated"
                " strcmp(i.Editor,'3D World Editor')];")
        np.testing.assert_allclose(val(e), [1, 1, 1])
        e = env("i=vrinstall('-uninstall');"
                " s=i.Installed;")
        np.testing.assert_allclose(val(e), [0])

    def test_fuzz_three_seeds(self):
        cases = elements = mismatches = 0

        def check(got, want, tol=1e-9):
            nonlocal elements, mismatches
            g = np.asarray(got, dtype=float).ravel()
            w = np.asarray(want, dtype=float).ravel()
            elements += w.size
            if g.shape != w.shape or not np.allclose(
                    g, w, rtol=tol, atol=1e-10):
                mismatches += 1
                if mismatches <= 3:
                    print("mismatch", g, w)

        for seed in (761, 1761, 2761):
            rng = random.Random(seed)
            for case in range(60):
                tp = np.array([rng.uniform(-3, 3)
                               for _ in range(3)])
                rp_axis = np.array([rng.gauss(0, 1)
                                    for _ in range(3)])
                rp_axis /= np.linalg.norm(rp_axis)
                rp_ang = rng.uniform(-2, 2)
                rp = np.array([*rp_axis, rp_ang])
                sp = np.array([rng.uniform(0.5, 2)
                               for _ in range(3)])
                tc = np.array([rng.uniform(-3, 3)
                               for _ in range(3)])
                rc_axis = np.array([rng.gauss(0, 1)
                                    for _ in range(3)])
                rc_axis /= np.linalg.norm(rc_axis)
                rc_ang = rng.uniform(-2, 2)
                rc = np.array([*rc_axis, rc_ang])
                rp_mat = Rotation.from_rotvec(
                    rp_axis * rp_ang).as_matrix()
                rc_mat = Rotation.from_rotvec(
                    rc_axis * rc_ang).as_matrix()
                child_pos = rp_mat @ (sp * tc) + tp
                child_rot = rp_mat @ rc_mat
                lengths = np.array([rng.uniform(0.2, 2)
                                    for _ in range(3)])
                angles = np.array([rng.uniform(-2, 2)
                                   for _ in range(3)])
                cum = np.cumsum(angles)
                end = np.array([
                    np.sum(lengths * np.cos(cum)),
                    np.sum(lengths * np.sin(cum)), 0.0])
                joy_axes = np.array([rng.uniform(-2, 2)
                                     for _ in range(4)])
                dz = rng.uniform(0, 0.4)
                clipped = np.clip(joy_axes, -1, 1)
                joy_ref = np.sign(clipped) * np.maximum(
                    0, np.abs(clipped) - dz) / (1 - dz)
                # capture reference: unique projected
                # pixels of parent/child/robot positions
                pts = np.array([tp, child_pos, end])
                lo, hi = pts.min(axis=0), pts.max(axis=0)
                span = np.where(hi > lo, hi - lo, 1.0)
                pixels = set()
                for p in pts:
                    col = int(round(
                        (p[0] - lo[0]) / span[0] * 15))
                    r_ = 11 - int(round(
                        (p[1] - lo[1]) / span[1] * 11))
                    pixels.add((r_, col))
                capture_sum = 765.0 * len(pixels)
                src = (
                    f"w=vrworld('fz761_{seed}_{case}.wrl',"
                    "'new');"
                    f"par=vrnode(w,'P','Transform',"
                    f"'Translation',{fmt(tp)},"
                    f"'Rotation',{fmt(rp)},"
                    f"'Scale',{fmt(sp)});"
                    f"child=vrnode(par,'C','Transform',"
                    f"'Translation',{fmt(tc)},"
                    f"'Rotation',{fmt(rc)});"
                    f"[node,w2,tf]=vrinsertrobot(w,"
                    f"{fmt(lengths)});"
                    f"vrupdaterobot(node,tf,{fmt(angles)});"
                    "fig=vrfigure(w);"
                    "fig.Position=[0 0 16 12];"
                    "img=capture(fig);"
                    "mesh=vrnode(w,'Mesh','IndexedFaceSet',"
                    "'coordIndex',[0 1 2 -1 0 2 3 -1],"
                    "'coord',[0 0 0;1 0 0;0 1 0;0 0 1]);"
                    "patch=vrifs2patch(mesh);"
                    "ifs=vrpatch2ifs(patch);"
                    f"joy=vrjoystick(1,'Axes',"
                    f"{fmt(joy_axes)},'Deadzone',{dz!r});"
                    "vrsetpref('DefaultViewer','web');"
                    "prefok=strcmp(vrgetpref("
                    "'DefaultViewer'),'web');"
                    "vrsetpref('DefaultViewer','factory');"
                    "cpos=child.WorldPosition;"
                    "cm=vrrotvec2mat(child.WorldRotation);"
                    f"target={fmt(tp + [2, 0, 0])};"
                    "r=interpolate(par,'translation',"
                    "target,'linear',1,10);"
                    "s=[cpos cm(1,:) cm(2,:)"
                    " cm(3,:) node.EndPosition"
                    " tf.Translations(3,:)"
                    " patch.Faces(1,:) patch.Faces(2,:)"
                    " ifs.CoordIndex sum(img(:))"
                    " r.Values(6,:) prefok w.NumNodes"
                    " joy.Axes];")
                e = env(src)
                check(val(e), [
                    *child_pos, *child_rot.ravel(), *end,
                    *end, 1, 2, 3, 1, 3, 4,
                    0, 1, 2, -1, 0, 2, 3, -1,
                    capture_sum, *(tp + [1, 0, 0]),
                    1, 4, *joy_ref])
                cases += 1
        print(f"fuzz761 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertEqual(cases, 180)
        self.assertGreaterEqual(elements, 3000)

    # ---- remainders (expectedFailure) ----

    @unittest.expectedFailure
    def test_pin_real_file_load(self):
        # documented vrworld loads a real VRML/X3D file;
        # a missing file errors there, simulated scene
        # opens anyway
        with self.assertRaises(Exception):
            env("w=vrworld('doesnotexist761.wrl'); s=1;")

    @unittest.expectedFailure
    def test_pin_open_string(self):
        # documented Open is 'on'/'off'; step-758 numeric
        # Open is kept for basket compatibility
        e = env("w=vrworld('pin761.wrl','new');"
                " s=strcmp(w.Open,'on');")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_native_window(self):
        # documented vrfigure opens a viewer window;
        # simulated figure has no native window
        e = env("f=vrfigure(vrworld('pin762.wrl','new'));"
                " s=f.NativeWindow;")
        self.assertGreater(val(e)[0], 0)

    @unittest.expectedFailure
    def test_pin_empty_ifs_geometry(self):
        # documented IndexedFaceSet node carries file
        # geometry; simulated empty node has none
        e = env("w=vrworld('pin763.wrl','new');"
                " n=vrnode(w,'Mesh','IndexedFaceSet');"
                " p=vrifs2patch(n); s=p.NumFaces;")
        self.assertGreater(val(e)[0], 0)

    @unittest.expectedFailure
    def test_pin_joystick_hardware(self):
        # documented vrjoystick reads a real device;
        # simulated core has no hardware axes
        e = env("j=vrjoystick(1); s=j.NumAxes;")
        self.assertGreater(val(e)[0], 4)

    @unittest.expectedFailure
    def test_pin_sim3d_unreal(self):
        # documented current API is sim3d.World (Unreal);
        # no sim3d classes exist here
        e = env("s=sim3dWorld();")
        self.assertIn("s", e)

    @unittest.expectedFailure
    def test_pin_edit_filename(self):
        # documented MATLAB edit(filename) opens the
        # editor; only edit(vrworld) is supported here
        e = env("edit('pin761.m'); s=1;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_delete_access(self):
        # documented property access after delete errors;
        # direct struct field read still succeeds here
        with self.assertRaises(Exception):
            env("w=vrworld('pin764.wrl','new');"
                " delete(w); s=w.FileName;")


if __name__ == "__main__":
    unittest.main()
