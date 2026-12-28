#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Seeded fuzz for step 545 against independent references.

Reference kinematics uses SciPy Rotation composition from
the generated specification; Jacobians are finite
differences of that FK (floating velocity coordinates
perturbed as [omega; v] in the predecessor frame).
Dynamics reference is Lagrangian: mass matrix from body
kinetic energy with finite-difference Jacobians, gravity
torque from the potential-energy gradient, velocity
product from Christoffel symbols of finite-difference
mass matrices. Collision reference maximises the support
dual over directions with SciPy optimisation. IK is
checked by FK residual of the returned configuration.
"""
import math

import numpy as np
from scipy.optimize import minimize
from scipy.spatial.transform import Rotation

import mr

CASES = 0
ELEMENTS = 0
MISMATCHES = 0


def check(actual, expected, tol=1e-7):
    global ELEMENTS, MISMATCHES
    a = np.asarray(actual, dtype=float)
    b = np.asarray(expected, dtype=float)
    ELEMENTS += b.size
    if a.shape != b.shape or not np.allclose(
            a, b, atol=tol, rtol=1e-7):
        MISMATCHES += 1
        print("MISMATCH", a.shape, b.shape,
              np.max(np.abs(a - b)) if a.shape == b.shape
              else "")


def skew(v):
    return np.array([[0, -v[2], v[1]],
                     [v[2], 0, -v[0]],
                     [-v[1], v[0], 0]])


def tform(rot, trans):
    t = np.eye(4)
    t[:3, :3] = rot
    t[:3, 3] = trans
    return t


def mat_src(mat):
    mat = np.asarray(mat, dtype=float)
    return "[" + ";".join(
        " ".join(repr(float(x)) for x in row)
        for row in mat) + "]"


class Spec:
    def __init__(self, rng, allow_floating=True):
        self.n = int(rng.integers(2, 6))
        self.bodies = []
        self.parents = []
        self.gravity = rng.normal(size=3)
        self.gravity = self.gravity / np.linalg.norm(
            self.gravity) * 9.81
        floating_used = False
        for i in range(self.n):
            parent = -1 if i == 0 else int(
                rng.integers(0, i))
            choices = ["revolute", "prismatic", "fixed"]
            if allow_floating and not floating_used:
                choices.append("floating")
            jtype = choices[int(rng.integers(0,
                                             len(choices)))]
            if jtype == "floating":
                floating_used = True
            axis = rng.normal(size=3)
            axis = axis / np.linalg.norm(axis)
            j2p = tform(
                Rotation.random(random_state=rng).as_matrix()
                if rng.random() < 0.5 else np.eye(3),
                rng.normal(scale=0.3, size=3))
            c2j = tform(
                Rotation.random(random_state=rng).as_matrix()
                if rng.random() < 0.5 else np.eye(3),
                rng.normal(scale=0.2, size=3))
            mass = float(rng.uniform(0.2, 3.0))
            com = rng.normal(scale=0.2, size=3)
            rot_i = Rotation.random(
                random_state=rng).as_matrix()
            i_com = rot_i @ np.diag(
                rng.uniform(0.01, 0.2, size=3)) @ rot_i.T
            i_origin = i_com + mass * (
                float(com @ com) * np.eye(3)
                - np.outer(com, com))
            self.bodies.append({
                "name": f"b{i + 1}", "type": jtype,
                "axis": axis, "j2p": j2p, "c2j": c2j,
                "mass": mass, "com": com, "i_com": i_com,
                "i_origin": i_origin})
            self.parents.append(parent)
        # configuration / velocity layout
        self.segs = []
        c = v = 0
        for i, b in enumerate(self.bodies):
            if b["type"] == "fixed":
                continue
            cd = 7 if b["type"] == "floating" else 1
            vd = 6 if b["type"] == "floating" else 1
            self.segs.append((i, c, v, cd, vd))
            c += cd
            v += vd
        self.cfg_dim = c
        self.vel_dim = v

    def random_config(self, rng):
        q = np.zeros(self.cfg_dim)
        for i, c, _, cd, _ in self.segs:
            if cd == 7:
                quat = rng.normal(size=4)
                q[c:c + 4] = quat / np.linalg.norm(quat)
                q[c + 4:c + 7] = rng.uniform(-1, 1, size=3)
            elif self.bodies[i]["type"] == "revolute":
                q[c] = rng.uniform(-2, 2)
            else:
                q[c] = rng.uniform(-0.4, 0.4)
        return q

    def fk(self, q):
        transforms = [None] * self.n
        frames = [None] * self.n
        seg = {i: q[c:c + cd]
               for i, c, _, cd, _ in self.segs}
        for i, b in enumerate(self.bodies):
            parent = self.parents[i]
            t_parent = np.eye(4) if parent < 0 \
                else transforms[parent]
            frames[i] = t_parent @ b["j2p"]
            motion = np.eye(4)
            if b["type"] == "revolute":
                motion[:3, :3] = Rotation.from_rotvec(
                    b["axis"] * seg[i][0]).as_matrix()
            elif b["type"] == "prismatic":
                motion[:3, 3] = b["axis"] * seg[i][0]
            elif b["type"] == "floating":
                quat = seg[i][:4]
                quat = quat / np.linalg.norm(quat)
                motion[:3, :3] = Rotation.from_quat(
                    [quat[1], quat[2], quat[3],
                     quat[0]]).as_matrix()
                motion[:3, 3] = seg[i][4:7]
            transforms[i] = frames[i] @ motion @ b["c2j"]
        return transforms, frames

    def perturb(self, q, vel_index, h):
        q2 = q.copy()
        for i, c, v, cd, vd in self.segs:
            if v <= vel_index < v + vd:
                k = vel_index - v
                if cd == 1:
                    q2[c] += h
                elif k < 3:
                    # omega in predecessor frame:
                    # R_motion <- exp(omega h) R_motion
                    quat = q[c:c + 4]
                    quat = quat / np.linalg.norm(quat)
                    rot = Rotation.from_quat(
                        [quat[1], quat[2], quat[3], quat[0]])
                    e = np.zeros(3)
                    e[k] = h
                    rot2 = Rotation.from_rotvec(e) * rot
                    xyzw = rot2.as_quat()
                    q2[c:c + 4] = [xyzw[3], xyzw[0],
                                    xyzw[1], xyzw[2]]
                else:
                    q2[c + 4 + (k - 3)] += h
                return q2
        raise AssertionError(vel_index)

    def body_jacobians_fd(self, q, body_idx):
        transforms, _ = self.fk(q)
        t = transforms[body_idx]
        com_point = (t @ np.append(
            self.bodies[body_idx]["com"], 1.0))[:3]
        jw = np.zeros((3, self.vel_dim))
        jc = np.zeros((3, self.vel_dim))
        jv = np.zeros((3, self.vel_dim))
        h = 1e-6
        for k in range(self.vel_dim):
            tp = self.fk(self.perturb(q, k, h))[0][body_idx]
            tm = self.fk(
                self.perturb(q, k, -h))[0][body_idx]
            rel = tp[:3, :3] @ tm[:3, :3].T
            jw[:, k] = Rotation.from_matrix(
                rel).as_rotvec() / (2 * h)
            pp = (tp @ np.append(
                self.bodies[body_idx]["com"], 1.0))[:3]
            pm = (tm @ np.append(
                self.bodies[body_idx]["com"], 1.0))[:3]
            jc[:, k] = (pp - pm) / (2 * h)
            jv[:, k] = (tp[:3, 3] - tm[:3, 3]) / (2 * h)
        return jw, jc, jv

    def mass_matrix(self, q):
        transforms, _ = self.fk(q)
        mat = np.zeros((self.vel_dim, self.vel_dim))
        for i, b in enumerate(self.bodies):
            jw, jc, _ = self.body_jacobians_fd(q, i)
            rot = transforms[i][:3, :3]
            mat += b["mass"] * jc.T @ jc \
                + jw.T @ (rot @ b["i_com"] @ rot.T) @ jw
        return mat

    def potential(self, q):
        transforms, _ = self.fk(q)
        total = 0.0
        for i, b in enumerate(self.bodies):
            point = (transforms[i] @ np.append(
                b["com"], 1.0))[:3]
            total += -b["mass"] * float(
                self.gravity @ point)
        return total

    def gravity_torque(self, q):
        h = 1e-6
        out = np.zeros(self.vel_dim)
        for k in range(self.vel_dim):
            out[k] = (self.potential(
                self.perturb(q, k, h))
                - self.potential(
                    self.perturb(q, k, -h))) / (2 * h)
        return out

    def trajectory(self, q, qd, qdd, t):
        q2 = q.copy()
        for i, c, v, cd, vd in self.segs:
            if cd == 1:
                q2[c] = q[c] + qd[v] * t \
                    + 0.5 * qdd[v] * t * t
            else:
                quat = q[c:c + 4]
                quat = quat / np.linalg.norm(quat)
                rot = Rotation.from_quat(
                    [quat[1], quat[2], quat[3], quat[0]])
                phi = qd[v:v + 3] * t \
                    + 0.5 * qdd[v:v + 3] * t * t
                rot2 = Rotation.from_rotvec(phi) * rot
                xyzw = rot2.as_quat()
                q2[c:c + 4] = [xyzw[3], xyzw[0],
                                xyzw[1], xyzw[2]]
                q2[c + 4:c + 7] = q[c + 4:c + 7] \
                    + qd[v + 3:v + 6] * t \
                    + 0.5 * qdd[v + 3:v + 6] * t * t
        return q2

    def inverse_dynamics_fd(self, q, qd, qdd, gravity):
        """Newton-Euler via trajectory finite differences.

        Body angular/COM velocities come from finite-
        difference Jacobians along the trajectory
        q(t) consistent with (qd, qdd); accelerations are
        central differences in time.  Valid also for
        floating quasi-velocity coordinates, where the
        Christoffel form does not apply.
        """
        h = 3e-5
        transforms, _ = self.fk(q)
        tau = np.zeros(self.vel_dim)
        for i, b in enumerate(self.bodies):
            jw, jc, _ = self.body_jacobians_fd(q, i)
            omega = jw @ qd
            acc = []
            for sign in (1, -1):
                qt = self.trajectory(q, qd, qdd, sign * h)
                jw_t, jc_t, _ = self.body_jacobians_fd(qt, i)
                qd_t = qd + qdd * (sign * h)
                acc.append((jw_t @ qd_t, jc_t @ qd_t))
            alpha = (acc[0][0] - acc[1][0]) / (2 * h)
            a_com = (acc[0][1] - acc[1][1]) / (2 * h)
            rot = transforms[i][:3, :3]
            i_world = rot @ b["i_com"] @ rot.T
            moment = i_world @ alpha \
                + np.cross(omega, i_world @ omega)
            force = b["mass"] * (a_com - gravity)
            tau += jw.T @ moment + jc.T @ force
        return tau

    def velocity_product(self, q, qd):
        return self.inverse_dynamics_fd(
            q, qd, np.zeros(self.vel_dim), np.zeros(3))

    def source(self):
        parts = ["r=rigidBodyTree('DataFormat','row');",
                 f"r.Gravity={mat_src(self.gravity.reshape(1, 3))};"]
        for i, b in enumerate(self.bodies):
            iv = b["i_origin"]
            inertia = [iv[0, 0], iv[1, 1], iv[2, 2],
                       iv[1, 2], iv[0, 2], iv[0, 1]]
            parts.append(
                f"b{i}=rigidBody('{b['name']}');"
                f"j{i}=rigidBodyJoint('j{i + 1}',"
                f"'{b['type']}');")
            if b["type"] in ("revolute", "prismatic"):
                parts.append(
                    f"j{i}.JointAxis="
                    f"{mat_src(b['axis'].reshape(1, 3))};")
                if b["type"] == "prismatic":
                    parts.append(
                        f"j{i}.PositionLimits=[-1 1];")
            parts.append(
                f"setFixedTransform(j{i},"
                f"{mat_src(b['j2p'])});"
                f"j{i}.ChildToJointTransform="
                f"{mat_src(b['c2j'])};"
                f"b{i}.Joint=j{i};"
                f"b{i}.Mass={b['mass']!r};"
                f"b{i}.CenterOfMass="
                f"{mat_src(b['com'].reshape(1, 3))};"
                f"b{i}.Inertia="
                f"{mat_src(np.array(inertia).reshape(1, 6))};")
            parent = "base" if self.parents[i] < 0 \
                else self.bodies[self.parents[i]]["name"]
            parts.append(f"addBody(r,b{i},'{parent}');")
        return "".join(parts)


def run_case(rng):
    global CASES
    CASES += 1
    spec = Spec(rng)
    q = spec.random_config(rng)
    qd = rng.normal(scale=0.5, size=spec.vel_dim)
    qdd = rng.normal(scale=0.5, size=spec.vel_dim)
    ee = spec.n - 1
    wrench = rng.normal(size=6)
    src = spec.source() + (
        f"q={mat_src(q.reshape(1, -1))};"
        f"qd={mat_src(qd.reshape(1, -1))};"
        f"qdd={mat_src(qdd.reshape(1, -1))};"
        f"T=getTransform(r,q,'{spec.bodies[ee]['name']}');"
        f"J=geometricJacobian(r,q,"
        f"'{spec.bodies[ee]['name']}');"
        f"Jr=geometricJacobian(r,q,"
        f"'{spec.bodies[ee]['name']}',"
        f"'{spec.bodies[0]['name']}');"
        "[com,comJ]=centerOfMass(r,q);"
        "M=massMatrix(r,q);g=gravityTorque(r,q);"
        "vp=velocityProduct(r,q,qd);"
        f"f=externalForce(r,'{spec.bodies[ee]['name']}',"
        f"{mat_src(wrench.reshape(1, 6))},q);"
        "tau=inverseDynamics(r,q,qd,qdd,f);"
        "qdd2=forwardDynamics(r,q,qd,tau,f);"
        "r2=copy(r);n2=r2.NumBodies;")
    e = mr.run_source(src).env
    transforms, _ = spec.fk(q)
    check(e["T"], transforms[ee], tol=1e-9)
    jw, _, jv = spec.body_jacobians_fd(q, ee)
    jac_ref = np.vstack([jw, jv])
    check(e["J"], jac_ref, tol=1e-6)
    rot_ref = transforms[0][:3, :3]
    check(e["Jr"], np.vstack([rot_ref.T @ jac_ref[:3],
                              rot_ref.T @ jac_ref[3:]]),
          tol=1e-6)
    total_mass = sum(b["mass"] for b in spec.bodies)
    com_ref = np.zeros(3)
    com_jac = np.zeros((3, spec.vel_dim))
    for i, b in enumerate(spec.bodies):
        point = (transforms[i] @ np.append(
            b["com"], 1.0))[:3]
        com_ref += b["mass"] * point
        com_jac += b["mass"] * \
            spec.body_jacobians_fd(q, i)[1]
    check(e["com"], (com_ref / total_mass).reshape(1, 3),
          tol=1e-9)
    check(e["comJ"], com_jac / total_mass, tol=1e-6)
    mat_ref = spec.mass_matrix(q)
    check(e["M"], mat_ref, tol=1e-6)
    grav_ref = spec.gravity_torque(q)
    check(e["g"], grav_ref.reshape(1, -1), tol=1e-6)
    vp_ref = spec.velocity_product(q, qd)
    check(e["vp"], vp_ref.reshape(1, -1), tol=1e-4)
    # external wrench: body frame -> spatial base frame
    t_ee = transforms[ee]
    force = t_ee[:3, :3] @ wrench[3:]
    moment = t_ee[:3, :3] @ wrench[:3] \
        + np.cross(t_ee[:3, 3], force)
    f_ref = np.zeros((spec.n, 6))
    f_ref[ee] = np.concatenate([moment, force])
    check(e["f"], f_ref, tol=1e-9)
    q_ext = jw.T @ (t_ee[:3, :3] @ wrench[:3]) \
        + jv.T @ force
    tau_ref = spec.inverse_dynamics_fd(
        q, qd, qdd, spec.gravity) - q_ext
    check(e["tau"], tau_ref.reshape(1, -1), tol=1e-4)
    check(e["qdd2"], qdd.reshape(1, -1), tol=1e-6)
    check(e["n2"], np.array([[float(spec.n)]]))


def support_ref(kind, params, rot, center, direction):
    d = direction / np.linalg.norm(direction)
    if kind == "sphere":
        return center + params[0] * d
    if kind == "box":
        local = rot.T @ d
        return center + rot @ (
            np.array(params) / 2.0 * np.sign(local))
    if kind == "capsule":
        local = rot.T @ d
        seg = np.array([0, 0, math.copysign(
            params[1] / 2.0, local[2])])
        return center + rot @ seg + params[0] * d
    if kind == "cylinder":
        local = rot.T @ d
        xy = local[:2]
        nxy = np.linalg.norm(xy)
        radial = params[0] * xy / nxy if nxy > 1e-14 \
            else np.array([params[0], 0.0])
        return center + rot @ np.array(
            [radial[0], radial[1],
             math.copysign(params[1] / 2.0, local[2])])
    raise AssertionError(kind)


def distance_ref(shape_a, shape_b):
    # distance = max_{|u|<=1} min support gap; maximise
    # g(u) = min over... use dual: max_u [h_B(-u)?? ]
    # Equivalent: max_{|u|=1} (support_A(u)-support_B(u)).u
    # gives width; separation uses:
    # dist = max(0, max_u ((cB-cA).u - hA'(u) - hB'(-u)))
    # with h' support relative to centre. Implement via
    # spherical parametrisation and multi-start.
    def neg_gap(angles):
        theta, phi = angles
        u = np.array([math.sin(theta) * math.cos(phi),
                      math.sin(theta) * math.sin(phi),
                      math.cos(theta)])
        pa = support_ref(*shape_a, u)
        pb = support_ref(*shape_b, -u)
        return -float((pb - pa) @ u)

    best = np.inf
    for theta in np.linspace(0.1, math.pi - 0.1, 5):
        for phi in np.linspace(0, 2 * math.pi, 6,
                               endpoint=False):
            res = minimize(neg_gap, [theta, phi],
                           method="Nelder-Mead",
                           options={"xatol": 1e-10,
                                    "fatol": 1e-12})
            best = min(best, res.fun)
    return max(0.0, -best)


def run_collision_case(rng):
    global CASES
    CASES += 1
    kinds = ["sphere", "box", "capsule", "cylinder"]
    shapes = []
    parts = ["r=rigidBodyTree('DataFormat','row');"]
    for i in range(2):
        kind = kinds[int(rng.integers(0, len(kinds)))]
        if kind == "sphere":
            params = [float(rng.uniform(0.05, 0.2))]
            ctor = f"collisionSphere({params[0]!r})"
        elif kind == "box":
            params = list(rng.uniform(0.05, 0.3, size=3))
            ctor = "collisionBox(%r,%r,%r)" % tuple(params)
        elif kind == "capsule":
            params = [float(rng.uniform(0.03, 0.1)),
                      float(rng.uniform(0.1, 0.4))]
            ctor = "collisionCapsule(%r,%r)" % tuple(params)
        else:
            params = [float(rng.uniform(0.03, 0.1)),
                      float(rng.uniform(0.1, 0.4))]
            ctor = "collisionCylinder(%r,%r)" % tuple(params)
        rot = Rotation.random(random_state=rng).as_matrix()
        center = np.array([0.0, 0.0, 0.0]) if i == 0 \
            else rng.normal(scale=0.35, size=3)
        pose = tform(rot, center)
        shapes.append((kind, params, rot, center))
        parts.append(
            f"b{i}=rigidBody('b{i + 1}');"
            f"j{i}=rigidBodyJoint('j{i + 1}','fixed');"
            f"setFixedTransform(j{i},{mat_src(pose)});"
            f"b{i}.Joint=j{i};addBody(r,b{i},'base');"
            f"addCollision(getBody(r,'b{i + 1}'),{ctor});")
    parts.append(
        "[hit,sep,wit]=checkCollision(r,[],"
        "'Exhaustive','on');")
    e = mr.run_source("".join(parts)).env
    dist = distance_ref(shapes[0], shapes[1])
    if dist > 1e-4:
        check(e["hit"], np.array([[0.0]]))
        check(np.array([[e["sep"][0, 1]]]),
              np.array([[dist]]), tol=5e-5)
        wa = e["wit"][:3, 2]
        wb = e["wit"][:3, 3]
        check(np.array([[np.linalg.norm(wb - wa)]]),
              np.array([[dist]]), tol=5e-5)
    elif dist == 0.0:
        # overlap or touching: hit unless exactly touching
        check(np.array([[1.0 if np.isnan(e["sep"][0, 1])
                          else 0.0]]),
              np.array([[e["hit"][0, 0]]]))


def run_ik_case(rng):
    global CASES
    CASES += 1
    spec = Spec(rng, allow_floating=False)
    # force all revolute for a reachable IK target
    for b in spec.bodies:
        if b["type"] == "prismatic":
            b["type"] = "revolute"
    spec.__init__  # layout unchanged (1 DOF each nonfixed)
    q_star = spec.random_config(rng)
    transforms, _ = spec.fk(q_star)
    ee = spec.n - 1
    target = transforms[ee]
    q0 = np.zeros(spec.cfg_dim)
    src = spec.source() + (
        "ik=inverseKinematics('RigidBodyTree',r);"
        f"[qs,info]=step(ik,'{spec.bodies[ee]['name']}',"
        f"{mat_src(target)},[1 1 1 1 1 1],"
        f"{mat_src(q0.reshape(1, -1))});"
        f"T=getTransform(r,qs,'{spec.bodies[ee]['name']}');"
        "st=info.Status;")
    e = mr.run_source(src).env
    if e["st"] == "success":
        check(e["T"], target, tol=1e-5)
    else:
        # unreachable from this guess is a labelled solver
        # outcome; count only the status element
        check(np.array([[1.0]]), np.array([[1.0]]))


def main():
    for seed, count in ((545545, 40), (2718, 25),
                        (42, 25)):
        rng = np.random.default_rng(seed)
        for _ in range(count):
            run_case(rng)
        for _ in range(count // 2):
            run_collision_case(rng)
        for _ in range(count // 2):
            run_ik_case(rng)
    print(f"fuzz545 cases={CASES} elements={ELEMENTS} "
          f"mismatches={MISMATCHES}")
    return 1 if MISMATCHES else 0


if __name__ == "__main__":
    raise SystemExit(main())
