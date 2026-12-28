#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 434 Lane 2: differential fuzz of Robotics System
Toolbox rotation/transform conversions (first pass).

No earlier pass covers this family: the catalogue titles
fuzz274..fuzz430 cover statistics, finance, strings, linear
algebra, polynomials, interpolation, FFT, ODE, hypothesis
tests, optimisation, regression, signal, image, control,
geometry, graph, multivariate, dates, tables, sparse, arrays,
file I/O, sets, bits, elementary math, cell/struct, random,
colour, sparse solvers, fuzzy, wavelet, communications,
aerospace, mapping and RF -- no robotics rotations (the
fuzz430 header lists the same families).  All 14 names below
were absent before this step (exist == 0, builtins 3290):
eul2rotm rotm2eul axang2rotm rotm2axang quat2rotm rotm2quat
eul2quat quat2eul axang2quat quat2axang trvec2tform
tform2trvec rotm2tform tform2rotm.  The Aerospace quaternion
names quatmultiply quatconj quatinv quatnorm quatnormalize
quatrotate already exist and are fuzzed here only as
regression surface.

Reference: documented MathWorks contract read in this step
(quaternion order [w x y z], unit axis in axang n-by-4 with
angle in radians, eul n-by-3, rotm 3-by-3-by-n, tform
4-by-4-by-n with premultiply form, 2-D trvec/rotm/tform
forms, worked examples of axang2quat, axang2rotm, quat2axang
and rotm2axang) plus scipy.spatial.transform.Rotation as the
independent algorithm (implementation: axis-matrix products,
Rodrigues, branch quaternion extraction and atan2 Euler
extraction coded in ext_fuzz434.py).  Documented sequence
sets: 'ZYX' (default), 'ZYZ' and 'XYZ' for eul2rotm,
rotm2eul and eul2quat; quat2eul additionally supports all
12 sequences since R2024b (Navigation Toolbox release
notes), so quat2eul is fuzzed over all 12 and the other
three must reject e.g. 'ZXY'.  Sign/branch conventions
pinned here: rotm2quat scalar part >= 0 (tie: first nonzero
vector part > 0); axang angle in [0, pi] with the same axis
sign rule at pi and axis [1 0 0] at angle 0; Euler middle
angle in [-pi/2, pi/2] (Tait-Bryan) or [0, pi] (proper),
outer angles in (-pi, pi], third angle 0 at gimbal lock
(scipy's branch; live MATLAB unverified, see fuzz434-fa.md).
Non-unit quaternions and axes are normalised (documented
inputs are unit; behaviour otherwise is a remainder).
rotm2eul of a slightly non-orthonormal matrix is compared
against the closest orthonormal matrix (documented
behaviour), computed here by SVD.

Counting: one element = one compared scalar (or shape
entry); error instead of value mismatches every element;
invalid inputs must raise EvalError with a message other
than "undefined function" (so the before-run cannot pass
spuriously).  Tolerance 1e-9 relative, documented rounded
examples 5e-5.
"""
import math
import warnings

import numpy as np
from scipy.spatial.transform import Rotation

import mr

warnings.filterwarnings("ignore")  # scipy gimbal-lock warning

SEEDS = [434434, 2718, 42]
STATS = {}
EXAMPLES = []
NEW_NAMES = ("eul2rotm rotm2eul axang2rotm rotm2axang "
             "quat2rotm rotm2quat eul2quat quat2eul "
             "axang2quat quat2axang trvec2tform tform2trvec "
             "rotm2tform tform2rotm").split()
SEQ3 = ["ZYX", "ZYZ", "XYZ"]
SEQ12 = ["ZYX", "ZYZ", "ZXY", "ZXZ", "YXY", "YZX", "YXZ",
         "YZY", "XYX", "XYZ", "XZX", "XZY"]


def record(section, oks, label):
    st = STATS.setdefault(section, [0, 0, 0])
    st[0] += 1
    st[1] += len(oks)
    bad = sum(1 for o in oks if not o)
    st[2] += bad
    if bad and sum(1 for e in EXAMPLES if e[0] == section) < 5:
        EXAMPLES.append((section, label, bad, len(oks)))


def run(src):
    return mr.run_source(src).env


def lit(a):
    a = np.asarray(a, dtype=float)
    if a.ndim == 2:
        rows = [" ".join(repr(float(v)) for v in row)
                for row in a]
        return "[" + ";".join(rows) + "]"
    if a.ndim == 3:
        pages = [lit(a[:, :, k]) for k in range(a.shape[2])]
        return "cat(3," + ",".join(pages) + ")"
    raise ValueError(a.shape)


def cmp_arr(section, label, src, var, expected, tol=1e-9):
    exp = np.asarray(expected, dtype=float)
    try:
        got = np.asarray(run(src)[var], dtype=float)
    except Exception:
        record(section, [False] * (exp.size + 2), label)
        return
    oks = [got.shape == exp.shape, got.size == exp.size]
    if got.shape == exp.shape:
        oks += list((np.abs(got - exp)
                     <= tol * (1 + np.abs(exp))).ravel())
    else:
        oks += [False] * exp.size
    record(section, oks, label)


def cmp_invalid(section, label, src):
    try:
        run(src)
        ok = False
    except mr.EvalError as e:
        ok = "تعریف‌نشده" not in str(e)
    except Exception:
        ok = False
    record(section, [ok], label)


# ---------- independent reference helpers (scipy) ----------

def wxyz(q_xyzw):
    q = np.asarray(q_xyzw, dtype=float)
    return q[..., [3, 0, 1, 2]]


def xyzw(q_wxyz):
    q = np.asarray(q_wxyz, dtype=float)
    return q[..., [1, 2, 3, 0]]


def canon_quat(q):
    """Scalar >= 0; tie: first nonzero vector part > 0."""
    q = np.array(q, dtype=float, copy=True)
    for row in q.reshape(-1, 4):
        flip = row[0] < 0 or (row[0] == 0 and next(
            (v for v in row[1:] if v != 0), 0) < 0)
        if flip:
            row *= -1
    return q


def axang_of(rot):
    """Angle in [0, pi]; axis [1 0 0] at 0; sign rule at pi."""
    rv = rot.as_rotvec().reshape(-1, 3)
    ang = np.linalg.norm(rv, axis=1)
    out = np.zeros((len(rv), 4))
    out[:, 0] = 1.0
    nz = ang > 0
    out[nz, :3] = rv[nz] / ang[nz, None]
    out[:, 3] = ang
    for row in out:
        if row[3] > math.pi - 1e-12 and next(
                (v for v in row[:3] if abs(v) > 1e-12),
                0) < 0:
            row[:3] *= -1
    return out


def stack_mats(mats):
    """(n,3,3) scipy stack -> MATLAB 3-by-3-by-n."""
    return np.asarray(mats).transpose(1, 2, 0)


def rand_quat(rng, n):
    q = rng.standard_normal((n, 4))
    return q / np.linalg.norm(q, axis=1, keepdims=True)


def main():
    # ---- documented examples (once) ----
    s2 = math.sqrt(0.5)
    cmp_arr("doc-examples", "axang2quat [1 0 0 pi/2]",
            "x=axang2quat([1 0 0 pi/2]);", "x",
            [[0.7071, 0.7071, 0, 0]], tol=5e-5)
    cmp_arr("doc-examples", "axang2rotm [0 1 0 pi/2]",
            "x=axang2rotm([0 1 0 pi/2]);", "x",
            np.array([[0, 0, 1], [0, 1, 0],
                      [-1, 0, 0.0]])[:, :, None], tol=5e-5)
    cmp_arr("doc-examples", "quat2axang [.7071 .7071 0 0]",
            "x=quat2axang([0.7071 0.7071 0 0]);", "x",
            [[1, 0, 0, 1.5708]], tol=5e-5)
    cmp_arr("doc-examples", "rotm2axang diag(1,-1,-1)",
            "x=rotm2axang([1 0 0;0 -1 0;0 0 -1]);", "x",
            [[1, 0, 0, 3.1416]], tol=5e-5)
    cmp_arr("doc-examples", "trvec2tform [0.5 6 100]",
            "x=trvec2tform([0.5 6 100]);", "x",
            np.array([[1, 0, 0, 0.5], [0, 1, 0, 6],
                      [0, 0, 1, 100], [0, 0, 0, 1.0]])
            [:, :, None])
    cmp_arr("doc-examples", "eul2rotm zero",
            "x=eul2rotm([0 0 0]);", "x", np.eye(3)[:, :, None])
    cmp_arr("doc-examples", "rotm2quat eye",
            "x=rotm2quat(eye(3));", "x", [[1, 0, 0, 0]])
    cmp_arr("doc-examples", "quat2rotm identity quat",
            "x=quat2rotm([1 0 0 0]);", "x",
            np.eye(3)[:, :, None])

    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        for batch in range(6):
            n = 8
            # --- Euler -> rotm / quat (3 documented seqs) ---
            for seq in SEQ3:
                eul = rng.uniform(-math.pi, math.pi, (n, 3))
                if batch == 5:
                    eul *= 4.0  # angles outside [-pi, pi]
                rot = Rotation.from_euler(seq, eul)
                arg = "" if (seq == "ZYX" and batch % 2 == 0) \
                    else f",'{seq}'"
                cmp_arr("eul2rotm", f"{seq} b{batch}",
                        f"x=eul2rotm({lit(eul)}{arg});", "x",
                        stack_mats(rot.as_matrix()))
                # sign of eul2quat follows the axis-quaternion
                # product; magnitudes from scipy
                q = wxyz(rot.as_quat())
                ref = np.array([1.0, 0, 0, 0])
                exp = []
                for row in eul:
                    p = np.array([1.0, 0, 0, 0])
                    for axis, ang in zip(seq, row):
                        v = np.zeros(3)
                        v["XYZ".index(axis)] = math.sin(ang / 2)
                        a = np.concatenate(
                            [[math.cos(ang / 2)], v])
                        p = np.array([
                            p[0] * a[0] - p[1:] @ a[1:],
                            *(p[0] * a[1:] + a[0] * p[1:]
                              + np.cross(p[1:], a[1:]))])
                    exp.append(p)
                exp = np.array(exp)
                flip = np.sum(exp * q, axis=1) < 0
                q[flip] *= -1
                cmp_arr("eul2quat", f"{seq} b{batch}",
                        f"x=eul2quat({lit(eul)}{arg});", "x", q)
            # --- rotm -> eul (3) / quat / axang ---
            rot = Rotation.random(n, random_state=rng)
            mats = stack_mats(rot.as_matrix())
            for seq in SEQ3:
                arg = "" if (seq == "ZYX" and batch % 2) \
                    else f",'{seq}'"
                cmp_arr("rotm2eul", f"{seq} b{batch}",
                        f"x=rotm2eul({lit(mats)}{arg});", "x",
                        rot.as_euler(seq))
            cmp_arr("rotm2quat", f"b{batch}",
                    f"x=rotm2quat({lit(mats)});", "x",
                    canon_quat(wxyz(rot.as_quat())))
            cmp_arr("rotm2axang", f"b{batch}",
                    f"x=rotm2axang({lit(mats)});", "x",
                    axang_of(rot))
            # --- quat -> rotm / eul (12) / axang ---
            q = rand_quat(rng, n)
            if batch % 2:
                q = q * rng.uniform(0.1, 10, (n, 1))  # non-unit
            rotq = Rotation.from_quat(xyzw(q))
            cmp_arr("quat2rotm", f"b{batch}",
                    f"x=quat2rotm({lit(q)});", "x",
                    stack_mats(rotq.as_matrix()))
            cmp_arr("quat2axang", f"b{batch}",
                    f"x=quat2axang({lit(q)});", "x",
                    axang_of(rotq))
            for seq in SEQ12:
                arg = "" if (seq == "ZYX" and batch % 2 == 0) \
                    else f",'{seq}'"
                cmp_arr("quat2eul", f"{seq} b{batch}",
                        f"x=quat2eul({lit(q)}{arg});", "x",
                        rotq.as_euler(seq))
            # --- axang -> rotm / quat ---
            axis = rng.standard_normal((n, 3))
            if batch % 2 == 0:
                axis = axis / np.linalg.norm(
                    axis, axis=1, keepdims=True)
            ang = rng.uniform(-4 * math.pi, 4 * math.pi, n)
            axang = np.column_stack([axis, ang])
            unit = axis / np.linalg.norm(
                axis, axis=1, keepdims=True)
            rota = Rotation.from_rotvec(unit * ang[:, None])
            cmp_arr("axang2rotm", f"b{batch}",
                    f"x=axang2rotm({lit(axang)});", "x",
                    stack_mats(rota.as_matrix()))
            qexp = np.column_stack([
                np.cos(ang / 2),
                unit * np.sin(ang / 2)[:, None]])
            qsc = wxyz(rota.as_quat())
            flip = np.sum(qexp * qsc, axis=1) < 0
            qsc[flip] *= -1
            cmp_arr("axang2quat", f"b{batch}",
                    f"x=axang2quat({lit(axang)});", "x", qsc)
            # --- tform family (3-D and 2-D) ---
            tr = rng.uniform(-100, 100, (n, 3))
            tform = np.tile(np.eye(4), (n, 1, 1))
            tform[:, :3, 3] = tr
            cmp_arr("trvec2tform", f"3d b{batch}",
                    f"x=trvec2tform({lit(tr)});", "x",
                    stack_mats(tform))
            cmp_arr("tform2trvec", f"3d b{batch}",
                    f"x=tform2trvec({lit(stack_mats(tform))});",
                    "x", tr)
            tr2 = rng.uniform(-100, 100, (n, 2))
            tform2 = np.tile(np.eye(3), (n, 1, 1))
            tform2[:, :2, 2] = tr2
            cmp_arr("trvec2tform", f"2d b{batch}",
                    f"x=trvec2tform({lit(tr2)});", "x",
                    stack_mats(tform2))
            cmp_arr("tform2trvec", f"2d b{batch}",
                    f"x=tform2trvec({lit(stack_mats(tform2))});",
                    "x", tr2)
            full = np.tile(np.eye(4), (n, 1, 1))
            full[:, :3, :3] = rot.as_matrix()
            full[:, :3, 3] = tr
            cmp_arr("rotm2tform", f"3d b{batch}",
                    f"x=rotm2tform({lit(mats)});", "x",
                    stack_mats(np.tile(np.eye(4), (n, 1, 1))
                               * 0 + np.concatenate([
                                   np.concatenate(
                                       [rot.as_matrix(),
                                        np.zeros((n, 3, 1))],
                                       axis=2),
                                   np.array([[[0, 0, 0, 1.0]]]
                                            * n)], axis=1)))
            cmp_arr("tform2rotm", f"3d b{batch}",
                    f"x=tform2rotm({lit(stack_mats(full))});",
                    "x", mats)
            th = rng.uniform(-math.pi, math.pi, n)
            r2 = np.zeros((n, 2, 2))
            r2[:, 0, 0] = np.cos(th)
            r2[:, 0, 1] = -np.sin(th)
            r2[:, 1, 0] = np.sin(th)
            r2[:, 1, 1] = np.cos(th)
            t2 = np.tile(np.eye(3), (n, 1, 1))
            t2[:, :2, :2] = r2
            t2[:, :2, 2] = tr2
            cmp_arr("rotm2tform", f"2d b{batch}",
                    f"x=rotm2tform({lit(stack_mats(r2))});",
                    "x", stack_mats(np.concatenate([
                        np.concatenate(
                            [r2, np.zeros((n, 2, 1))], axis=2),
                        np.array([[[0, 0, 1.0]]] * n)], axis=1)))
            cmp_arr("tform2rotm", f"2d b{batch}",
                    f"x=tform2rotm({lit(stack_mats(t2))});",
                    "x", stack_mats(r2))
            # --- existing quaternion regression surface ---
            q1 = rand_quat(rng, n) * rng.uniform(0.5, 3, (n, 1))
            q2 = rand_quat(rng, n)
            r1 = Rotation.from_quat(xyzw(q1))
            r2q = Rotation.from_quat(xyzw(q2))
            # quatmultiply is the Hamilton product, sign-exact
            prod = np.column_stack([
                q1[:, 0] * q2[:, 0]
                - np.sum(q1[:, 1:] * q2[:, 1:], axis=1),
                q1[:, 0:1] * q2[:, 1:] + q2[:, 0:1] * q1[:, 1:]
                + np.cross(q1[:, 1:], q2[:, 1:])])
            cmp_arr("quatmultiply", f"b{batch}",
                    f"x=quatmultiply({lit(q1)},{lit(q2)});",
                    "x", prod)
            cmp_arr("quatconj", f"b{batch}",
                    f"x=quatconj({lit(q1)});", "x",
                    q1 * [1, -1, -1, -1])
            cmp_arr("quatinv", f"b{batch}",
                    f"x=quatinv({lit(q1)});", "x",
                    (q1 * [1, -1, -1, -1])
                    / np.sum(q1 ** 2, axis=1, keepdims=True))
            cmp_arr("quatnorm", f"b{batch}",
                    f"x=quatnorm({lit(q1)});", "x",
                    np.sum(q1 ** 2, axis=1, keepdims=True))
            cmp_arr("quatnormalize", f"b{batch}",
                    f"x=quatnormalize({lit(q1)});", "x",
                    q1 / np.linalg.norm(q1, axis=1,
                                         keepdims=True))
            vec = rng.standard_normal((n, 3))
            # Aerospace quatrotate is the passive rotation
            cmp_arr("quatrotate", f"b{batch}",
                    f"x=quatrotate({lit(q1)},{lit(vec)});",
                    "x", r1.inv().apply(vec))
        # ---- edge / branch cases (per seed) ----
        edge_eul = []
        for seq in SEQ3:
            mids = [math.pi / 2, -math.pi / 2] \
                if seq != "ZYZ" else [0.0, math.pi]
            for mid in mids:
                eul = np.array([[0.3, mid, 0.7],
                                [-2.0, mid, 1.0],
                                [3.0, mid, -3.0]])
                rot = Rotation.from_euler(seq, eul)
                cmp_arr("rotm2eul-gimbal", f"{seq} {mid}",
                        f"x=rotm2eul({lit(stack_mats(rot.as_matrix()))},'{seq}');",
                        "x", rot.as_euler(seq))
                cmp_arr("quat2eul-gimbal", f"{seq} {mid}",
                        f"x=quat2eul({lit(wxyz(rot.as_quat()))},'{seq}');",
                        "x", rot.as_euler(seq))
        for seq in SEQ12:
            mids = [0.0, math.pi] if seq[0] == seq[2] \
                else [math.pi / 2, -math.pi / 2]
            for mid in mids:
                eul = np.array([[0.3, mid, 0.7],
                                [-2.0, mid, 1.0]])
                rot = Rotation.from_euler(seq, eul)
                cmp_arr("quat2eul-gimbal12", f"{seq} {mid}",
                        f"x=quat2eul({lit(wxyz(rot.as_quat()))},'{seq}');",
                        "x", rot.as_euler(seq))
        # identity / pi / tiny-angle axang and quat
        axes = np.array([[1, 0, 0], [-1, 0, 0], [0, -1, 0],
                         [0, 0, -1], [-0.6, -0.8, 0],
                         [0.6, -0.8, 0]], dtype=float)
        rotpi = Rotation.from_rotvec(axes * math.pi)
        cmp_arr("rotm2axang-edge", "pi rotations",
                f"x=rotm2axang({lit(stack_mats(rotpi.as_matrix()))});",
                "x", axang_of(rotpi))
        cmp_arr("rotm2quat-edge", "pi rotations",
                f"x=rotm2quat({lit(stack_mats(rotpi.as_matrix()))});",
                "x", canon_quat(wxyz(rotpi.as_quat())))
        cmp_arr("rotm2axang-edge", "identity",
                "x=rotm2axang(eye(3));", "x", [[1, 0, 0, 0]])
        cmp_arr("quat2axang-edge", "identity and negated",
                "x=quat2axang([1 0 0 0;-1 0 0 0;"
                "0 -1 0 0;0 0 0 -1]);", "x",
                [[1, 0, 0, 0], [1, 0, 0, 0],
                 [1, 0, 0, math.pi], [0, 0, 1, math.pi]])
        tiny = Rotation.from_rotvec(
            np.array([[1e-8, 0, 0], [0, -1e-6, 0],
                      [1e-4, 2e-4, -3e-4]]))
        cmp_arr("rotm2axang-edge", "tiny angles",
                f"x=rotm2axang({lit(stack_mats(tiny.as_matrix()))});",
                "x", axang_of(tiny), tol=1e-7)
        # slightly non-orthonormal rotm2eul -> closest rotation
        rot = Rotation.random(4, random_state=rng)
        pert = rot.as_matrix() + rng.normal(0, 1e-6, (4, 3, 3))
        proj = []
        for m in pert:
            u, _, vt = np.linalg.svd(m)
            p = u @ vt
            if np.linalg.det(p) < 0:
                u[:, -1] *= -1
                p = u @ vt
            proj.append(p)
        proj = Rotation.from_matrix(np.array(proj))
        for seq in SEQ3:
            cmp_arr("rotm2eul-perturbed", seq,
                    f"x=rotm2eul({lit(stack_mats(pert))},'{seq}');",
                    "x", proj.as_euler(seq), tol=1e-7)
        # single (non-stacked) shapes
        cmp_arr("shapes", "eul2rotm single",
                "x=eul2rotm([0.1 0.2 0.3]);", "x",
                Rotation.from_euler(
                    "ZYX", [0.1, 0.2, 0.3]).as_matrix()
                [:, :, None])
        cmp_arr("shapes", "rotm2eul single",
                "x=rotm2eul(eye(3));", "x", [[0, 0, 0]])
        cmp_arr("shapes", "trvec2tform single 2d",
                "x=trvec2tform([1 2]);", "x",
                np.array([[1, 0, 1], [0, 1, 2],
                          [0, 0, 1.0]])[:, :, None])
        cmp_arr("shapes", "lowercase sequence",
                "x=eul2rotm([0.1 0.2 0.3],'zyx');", "x",
                Rotation.from_euler(
                    "ZYX", [0.1, 0.2, 0.3]).as_matrix()
                [:, :, None])
        # ---- invalid inputs ----
        invalids = [
            "x=eul2rotm([0.1 0.2]);",
            "x=eul2rotm([0.1;0.2;0.3]);",
            "x=eul2rotm([0.1 0.2 0.3],'ZXY');",
            "x=eul2rotm([0.1 0.2 0.3],'ABC');",
            "x=eul2rotm([0.1 0.2 0.3],5);",
            "x=eul2rotm([0.1 0.2 nan]);",
            "x=eul2rotm('abc');",
            "x=eul2rotm();",
            "x=eul2rotm([0 0 0],'ZYX','extra');",
            "x=rotm2eul(eye(2));",
            "x=rotm2eul(ones(3,2));",
            "x=rotm2eul(eye(3),'YXZ');",
            "x=rotm2eul([1 0 0;0 1 0;0 0 inf]);",
            "x=axang2rotm([1 0 0]);",
            "x=axang2rotm([0 0 0 1]);",
            "x=axang2quat([0 0 0 0]);",
            "x=axang2rotm([1 0 0 nan]);",
            "x=rotm2axang(eye(4));",
            "x=quat2rotm([1 0 0]);",
            "x=quat2rotm([0 0 0 0]);",
            "x=quat2eul([0 0 0 0]);",
            "x=quat2axang([0 0 0 0]);",
            "x=quat2eul([1 0 0 0],'ZZZ');",
            "x=quat2rotm([1 0 0 0;0 1 0]);",
            "x=rotm2quat(ones(3,3,2,2));",
            "x=eul2quat([0.1 0.2 0.3],'ZXZ');",
            "x=trvec2tform([1 2 3 4]);",
            "x=trvec2tform([1;2;3]);",
            "x=trvec2tform([1 2 inf]);",
            "x=tform2trvec(eye(5));",
            "x=tform2trvec(eye(2));",
            "x=rotm2tform(eye(4));",
            "x=rotm2tform(ones(3,2));",
            "x=tform2rotm(eye(5));",
            "x=tform2rotm('abc');",
            "x=quatmultiply([1 0 0],[1 0 0 0]);",
            "x=quatnormalize([0 0 0 0]);",
            "x=quatrotate([1 0 0 0],[1 2]);",
        ]
        for src in invalids:
            cmp_invalid("invalid", src, src)

    total_cases = sum(s[0] for s in STATS.values())
    total_elem = sum(s[1] for s in STATS.values())
    total_bad = sum(s[2] for s in STATS.values())
    print(f"builtins={len(mr.BUILTINS)}")
    for name in sorted(STATS):
        c, e, b = STATS[name]
        print(f"{name:24s} cases={c:5d} elements={e:7d} "
              f"mismatch={b:7d}")
    print(f"TOTAL cases={total_cases} elements={total_elem} "
          f"mismatch={total_bad}")
    for ex in EXAMPLES:
        print("EX", ex)


if __name__ == "__main__":
    main()
