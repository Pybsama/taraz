#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 758 Simulink 3D Animation (Lane 2).

Candidates: MATLAB Support Package for Raspberry Pi
Hardware had 18 absent documented plain names, Image
Processing Toolbox 8, Simulink Design Verifier 15,
Simulink Coder 11, HDL Verifier 8, LEGO MINDSTORMS EV3
12, Signal Integrity Toolbox 6, Motor Control
Blockset 7, Simscape Multibody 8, Financial Instruments
Toolbox 12, Spreadsheet Link 10, ThingSpeak 8,
Parrot/Ryze Drone 11, BeagleBone Black 15 and Datafeed
Toolbox 7; MATLAB Coder, Simulink Test and the current
sim3d API are dotted (coder.*, sltest.*, sim3d.*).  All
seventeen groups were rejected and Simulink 3D
Animation (legacy VRML/X3D interface) was chosen, never
fuzzed before: 32 absent documented plain names, absence
verified against mr.BUILTINS before building (total 6061
at the check, moving with parallel lanes); this file
adds exactly 32.  Contracts from the official MathWorks
reference: the R2023b VRML/X3D function list (vredit to
vrview); vrworld('robot_scene','new');
[node,W,tforms]=vrinsertrobot(w,RBT);
vrupdaterobot(RBT,tforms,config);
vrphysmod('my world.wrl','my model');
vrsetpref('DefaultViewer','web'/'factory');
vrview('filename','-internal'/'-web'); r=vrrotmat2vec(m)
and m=vrrotvec2mat(r) with options.epsilon default
1e-12; coordinate relation [xm,ym,zm]=[xv,-zv,yv];
vrworld properties Clients/Figures/Nodes/Viewpoints.
No real Simulink/Unreal engine: a simulated struct scene
with an analytic core (permutation coordinate transform,
Rodrigues axis-angle and its inverse, rotation between
vectors, view direction from default [0 0 -1], parent/
child node transform composition, IndexedFaceSet/patch
with 0-based indices and -1 separators, mesh volume/area
by the divergence theorem, CAD cleanup removing duplicate
vertices and degenerate faces, planar robot forward
kinematics, joystick/SpaceMouse clipping and deadzone).
Seeded fuzz (three seeds) compares against independent
references below (SciPy Rotation, closed forms).
Deviations D1-D8 in fuzz758-fa.md; D1-D5 were closed
by step 761 (ext_compat761.py) and their pins removed,
D6-D8 remain pinned expectedFailure.
"""
import math
import random
import unittest

import numpy as np
from scipy.spatial.transform import Rotation

import mr

NAMES = ("vredit vrgetpref vrsetpref vrcadcleanup "
         "vrimport vrphysmod vrinsertrobot vrupdaterobot "
         "vrlib vrjoystick vrspacemouse vrcoordm2vr "
         "vrcoordvr2m vrrotmat2vec vrrotvec2mat vrworld "
         "vrdrawnow vrnode vrclear vrwho vrwhos vrfigure "
         "vrgcf vrgcbf vrclose vrdir2ori vrori2dir "
         "vrrotvec vrifs2patch vrpatch2ifs vrplay "
         "vrview").split()
REJECTED = ("vrWorld vrNode vrFigure vrDrawNow vrWho "
            "vrClear vrClose vrRotVec vrCoordM2VR "
            "vrgetprefs vrworlds vrjoysticks").split()


def env(src):
    return mr.run_source(src).env


def val(e, k="s"):
    return np.asarray(e[k], dtype=float).ravel()


def fmt(v):
    return "[" + " ".join(repr(float(x)) for x in v) + "]"


def fmt_mat(m):
    return "[" + ";".join(
        " ".join(repr(float(x)) for x in row)
        for row in np.asarray(m, dtype=float)) + "]"


def rot_between_ref(a, b):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    a = a / np.linalg.norm(a)
    b = b / np.linalg.norm(b)
    cross = np.cross(a, b)
    s = np.linalg.norm(cross)
    return np.array([*(cross / s),
                     math.atan2(s, float(np.dot(a, b)))])


def mesh_ref(verts, faces):
    verts = np.asarray(verts, dtype=float)
    idx = np.asarray(faces, dtype=int) - 1
    v0, v1, v2 = (verts[idx[:, 0]], verts[idx[:, 1]],
                  verts[idx[:, 2]])
    vol = abs(float(np.sum(np.einsum(
        "ij,ij->i", v0, np.cross(v1, v2))))) / 6.0
    area = float(np.sum(np.linalg.norm(
        np.cross(v1 - v0, v2 - v0), axis=1))) / 2.0
    return vol, area


class TestFuzz758(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NAMES), 32)
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        self.assertEqual(len(REJECTED), 12)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS)

    def test_help_examples_run(self):
        for n in NAMES:
            ex = [l for l in mr.BUILTIN_HELP[n].splitlines()
                  if l.startswith("مثال:")]
            self.assertEqual(len(ex), 1, n)
            e = env(ex[0][len("مثال:"):].strip())
            self.assertIn("s", e, n)

    def test_documented_examples(self):
        # documented robot flow: empty world, insert robot,
        # update pose, draw; coordinate relation
        # [xm,ym,zm]=[xv,-zv,yv]
        e = env("w=vrworld('robot_scene','new');"
                " [node,w2,tf]=vrinsertrobot(w,[1 1]);"
                " node=vrupdaterobot(node,tf,[0 pi/2]);"
                " fig=vrfigure(w2);"
                " pref=vrsetpref('DefaultViewer','web');"
                " p=vrphysmod('my world.wrl','my model');"
                " m=vrcoordvr2m([1 2 3]);"
                " v=vrcoordm2vr(m);"
                " s=[node.EndPosition tf.NumTransforms"
                " w2.NumNodes fig.ViewpointPosition"
                " strcmp(vrgetpref(pref,'DefaultViewer'),"
                "'web') p.Associated m v];")
        np.testing.assert_allclose(val(e), [
            1, 1, 0, 2, 1, 0, 0, 10, 1, 1,
            1, -3, 2, 1, 2, 3], rtol=1e-12, atol=1e-12)
        # validation errors
        for src in (
                "r=vrrotvec([0 0 0],[1 0 0]); s=r(4);",
                "m=vrrotvec2mat([0 0 0 1]); s=m(1,1);",
                "r=vrrotmat2vec(2*eye(3)); s=r(4);",
                "v=vrcoordm2vr([1 2]); s=v(1);",
                "p=vrsetpref('DefaultViewer','bogus'); s=1;",
                "w=vrimport('part.xyz'); s=w.Open;",
                "f=vrview('scene.wrl','-bogus'); s=f.Open;",
                "node=vrinsertrobot(vrworld('s.wrl'),[1 -1]);"
                " s=1;",
                "node=vrinsertrobot(vrworld('s.wrl'),[1 1]);"
                " node=vrupdaterobot(node,[0]); s=1;",
                "p=vrifs2patch([0 1 9 -1],"
                "[0 0 0;1 0 0;0 1 0]); s=p.NumFaces;"):
            with self.assertRaises(Exception, msg=src):
                env(src)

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

        faces = np.array([[1, 3, 2], [1, 2, 4], [1, 4, 3],
                          [2, 3, 4], [1, 5, 6], [2, 6, 5]])
        for seed in (758, 1758, 2758):
            rng = random.Random(seed)
            for case in range(90):
                p = np.array([rng.uniform(-5, 5)
                              for _ in range(3)])
                m_ref = np.array([p[0], -p[2], p[1]])
                # rotation: SciPy Rotation reference
                axis = np.array([rng.gauss(0, 1)
                                 for _ in range(3)])
                axis = axis / np.linalg.norm(axis)
                ang = rng.uniform(0.1, 3.0)
                r = np.array([*axis, ang])
                mat_ref = Rotation.from_rotvec(
                    axis * ang).as_matrix()
                a = np.array([rng.gauss(0, 1)
                              for _ in range(3)])
                b = np.array([rng.gauss(0, 1)
                              for _ in range(3)])
                rv_ref = rot_between_ref(a, b)
                direction = np.array([rng.gauss(0, 1)
                                      for _ in range(3)])
                direction = direction / np.linalg.norm(
                    direction)
                ori_ref = rot_between_ref([0, 0, -1],
                                          direction)
                # node chain reference
                tp = np.array([rng.uniform(-3, 3)
                               for _ in range(3)])
                rp_axis = np.array([rng.gauss(0, 1)
                                    for _ in range(3)])
                rp_axis = rp_axis / np.linalg.norm(rp_axis)
                rp_ang = rng.uniform(-2, 2)
                rp = np.array([*rp_axis, rp_ang])
                sp = np.array([rng.uniform(0.5, 2)
                               for _ in range(3)])
                tc = np.array([rng.uniform(-3, 3)
                               for _ in range(3)])
                rp_mat = Rotation.from_rotvec(
                    rp_axis * rp_ang).as_matrix()
                world_pos = rp_mat @ (sp * tc) + tp
                # mesh reference
                verts = np.array([[rng.uniform(-2, 2)
                                   for _ in range(3)]
                                  for _ in range(6)])
                vol, area = mesh_ref(verts, faces)
                verts2 = np.vstack([verts, verts[0]])
                faces2 = np.vstack([faces, [1, 1, 2]])
                faces2[0] = [7, 3, 2]
                # robot FK reference (complex plane)
                lengths = np.array([rng.uniform(0.2, 2)
                                    for _ in range(3)])
                angles = np.array([rng.uniform(-2, 2)
                                   for _ in range(3)])
                cum = np.cumsum(angles)
                steps = lengths * np.exp(1j * cum)
                joints = np.concatenate(
                    [[0j], np.cumsum(steps)])
                joint_pos = np.column_stack(
                    [joints.real, joints.imag,
                     np.zeros(4)])
                # devices reference
                joy_axes = np.array([rng.uniform(-2, 2)
                                     for _ in range(4)])
                dz = rng.uniform(0, 0.4)
                clipped = np.clip(joy_axes, -1, 1)
                joy_ref = np.sign(clipped) * np.maximum(
                    0, np.abs(clipped) - dz) / (1 - dz)
                sm_axes = np.array([rng.uniform(-1, 1)
                                    for _ in range(6)])
                sens = rng.uniform(0.5, 3)
                frames = rng.randint(30, 300)
                fps = rng.choice([24, 30, 60])
                src = (
                    f"m=vrcoordvr2m({fmt(p)});"
                    f"v=vrcoordm2vr(m);"
                    f"mm=vrrotvec2mat({fmt(r)});"
                    "r2=vrrotmat2vec(mm);"
                    f"rv=vrrotvec({fmt(a)},{fmt(b)});"
                    f"ori=vrdir2ori({fmt(direction)});"
                    "dir2=vrori2dir(ori);"
                    "w=vrworld('scene.wrl','new');"
                    f"par=vrnode(w,'P','Transform',"
                    f"'Translation',{fmt(tp)},"
                    f"'Rotation',{fmt(rp)},"
                    f"'Scale',{fmt(sp)});"
                    f"child=vrnode(par,'C','Transform',"
                    f"'Translation',{fmt(tc)});"
                    "draw=vrdrawnow(child);"
                    f"imp=vrimport('part.stl','Vertices',"
                    f"{fmt_mat(verts)},'Faces',"
                    f"{fmt_mat(faces)});"
                    f"cln=vrcadcleanup({fmt_mat(verts2)},"
                    f"{fmt_mat(faces2)});"
                    "patch=vrifs2patch("
                    "[0 1 2 -1 0 2 3 -1],"
                    f"{fmt_mat(verts[:4])});"
                    "ifs=vrpatch2ifs(patch);"
                    f"[node,w2,tf]=vrinsertrobot(w,"
                    f"{fmt(lengths)});"
                    f"node=vrupdaterobot(node,tf,"
                    f"{fmt(angles)});"
                    f"joy=vrjoystick(1,'Axes',"
                    f"{fmt(joy_axes)},'Deadzone',{dz!r});"
                    f"sm=vrspacemouse(1,'Axes',"
                    f"{fmt(sm_axes)},'Sensitivity',"
                    f"{sens!r});"
                    f"play=vrplay('anim.wrl','Frames',"
                    f"{frames},'FrameRate',{fps});"
                    "lib=vrlib(); who=vrwho(w);"
                    "s=[m v mm(1,:) mm(2,:) mm(3,:) r2 rv"
                    " ori dir2 draw.WorldPosition"
                    " imp.Volume imp.Area imp.BBoxMin"
                    " imp.BBoxMax cln.Volume"
                    " cln.NumRemovedVertices"
                    " cln.NumRemovedFaces"
                    " patch.Faces(1,:) patch.Faces(2,:)"
                    " ifs.CoordIndex node.EndPosition"
                    " node.JointPositions(1,:)"
                    " node.JointPositions(2,:)"
                    " node.JointPositions(3,:)"
                    " node.JointPositions(4,:)"
                    " joy.Axes sm.Translation"
                    " sm.RotationAxes play.Duration"
                    " lib.NumBlocks who.NumWorlds];")
                e = env(src)
                check(val(e), [
                    *m_ref, *p, *mat_ref.ravel(), *r,
                    *rv_ref, *ori_ref, *direction,
                    *world_pos, vol, area,
                    *verts.min(axis=0), *verts.max(axis=0),
                    vol, 1, 1,
                    1, 2, 3, 1, 3, 4,
                    0, 1, 2, -1, 0, 2, 3, -1,
                    *joint_pos[-1], *joint_pos.ravel(),
                    *joy_ref, *(sm_axes * sens),
                    frames / fps, 17, 1])
                cases += 1
        print(f"fuzz758 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 250)
        self.assertGreaterEqual(elements, 3000)

    # ---- D1-D5 closed by step 761; D6-D8 pins ----

    def test_d1_world_class(self):
        # documented vrworld returns a vrworld object for a
        # VRML/X3D file; simulated core returns a struct
        e = env("w=vrworld('scene.wrl'); s=class(w);")
        self.assertEqual(e["s"], "vrworld")

    def test_d2_node_handle_mutation(self):
        # documented vrnode fields write through to the
        # world; simulated core node is a detached struct
        e = env("w=vrworld('scene.wrl','new');"
                " n=vrnode(w,'Arm','Transform');"
                " n.Translation=[1 2 3];"
                " n2=vrnode(w,'Arm');"
                " s=n2.Translation(1);")
        self.assertEqual(val(e)[0], 1)

    def test_d3_figure_window(self):
        # documented vrfigure opens a viewer window;
        # simulated core returns a struct, no window
        e = env("f=vrfigure(vrworld('scene.wrl','new'));"
                " s=class(f);")
        self.assertEqual(e["s"], "vrfigure")

    def test_d4_preferences_persistent(self):
        # documented vrsetpref persists the preference;
        # simulated core returns a struct and vrgetpref()
        # still reports the factory default
        e = env("vrsetpref('DefaultViewer','web');"
                " s=strcmp(vrgetpref('DefaultViewer'),"
                "'web');")
        self.assertEqual(val(e)[0], 1)

    def test_d5_robot_update_in_place(self):
        # documented vrupdaterobot updates the robot pose
        # in place; simulated core returns a new struct
        e = env("node=vrinsertrobot("
                "vrworld('scene.wrl','new'),[1 1]);"
                " vrupdaterobot(node,[0 pi/2]);"
                " s=node.EndPosition(2);")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d6_ifs_node_input(self):
        # documented vrifs2patch takes an IndexedFaceSet
        # node; simulated core takes coordIndex/coord
        e = env("w=vrworld('scene.wrl','new');"
                " n=vrnode(w,'Mesh','IndexedFaceSet');"
                " p=vrifs2patch(n); s=p.NumFaces;")
        self.assertGreater(val(e)[0], 0)

    @unittest.expectedFailure
    def test_d7_device_hardware(self):
        # documented vrjoystick reads a real device;
        # simulated core reports the supplied axes only,
        # so a fresh device has no hardware axes
        e = env("j=vrjoystick(1); s=j.NumAxes;")
        self.assertGreater(val(e)[0], 4)

    @unittest.expectedFailure
    def test_d8_sim3d_unreal(self):
        # documented current API is sim3d.World (Unreal);
        # simulated core has no sim3d classes at all
        e = env("s=sim3dWorld();")
        self.assertIn("s", e)


if __name__ == "__main__":
    unittest.main()
