#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 482 differential fuzzer: mobile-robot kinematics objects
(bicycleKinematics, ackermannKinematics,
differentialDriveKinematics, unicycleKinematics) + derivative.

Three seeds (482482, 2718, 42). References are the independent
analytic kinematic equations from the MathWorks "Mobile Robot
Kinematics Equations" topic, written here from the equations and
arranged differently from the implementation (planar velocity via
the complex exponential v*exp(i*theta); heading rates from the
documented relations):
  bicycle steering : dx=v cos th, dy=v sin th, dth=(v/L) tan psi
  bicycle heading  : dth=omega
  ackermann        : state [x y th psi], cmds [v psiDot],
                     dth=(v/L) tan psi, dpsi=psiDot
  diff wheel speeds: v=r(wL+wR)/2, omega=r(wR-wL)/track
  diff/unicycle generalized: dth=omega; unicycle wheel: v=r*phiDot
Documented MathWorks example pinned: default bicycleKinematics,
states [0 0 0;1 1 0;2 2 0;3 3 0], cmds v=[0.1 1 5 9]', psi=pi/10
gives the published 3-by-4 stateDot (0.1000/1.0000/5.0000/9.0000,
zeros, 0.0325/0.3249/1.6246/2.9243), which also witnesses the
default WheelBase=1. Edge cases: zero and negative speed, steering
at exactly +/-MaxSteeringAngle, heading wrap (theta beyond +/-pi
and theta+2*pi invariance), spin-in-place diff drive (wL=-wR),
speed/wheel-speed range boundaries. Nothing here calls the Taraz
implementation; the Taraz side is driven only through
mr.run_source. Invalid inputs pass only on EvalError without an
undefined-name marker. Undocumented candidate names are rejected
and pinned in the guard, not fuzzed; documented neighbour
articulatedSteeringKinematics remains for a later step (D1).
"""
import math

import numpy as np

import mr

SEEDS = (482482, 2718, 42)
stats = {}


def rec(section, n_cases, n_elem, bad):
    c, e, b = stats.get(section, (0, 0, 0))
    stats[section] = (c + n_cases, e + n_elem, b + bad)


def lit(a):
    a = np.asarray(a, dtype=float)
    if a.ndim == 1:
        a = a.reshape(1, -1)
    return "[" + ";".join(" ".join("%.17g" % x for x in row)
                          for row in a) + "]"


def run(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=float)


def cmp(section, got, want, n_cases, tol=1e-9):
    got = np.asarray(got, dtype=float)
    want = np.asarray(want, dtype=float)
    if got.shape != want.shape:
        rec(section, n_cases, want.size, want.size)
        return
    bad = int(np.sum(np.abs(got - want) >
                     tol * np.maximum(1.0, np.abs(want))))
    rec(section, n_cases, want.size, bad)


def invalid(section, src):
    try:
        run(src)
        rec(section, 1, 1, 1)
    except mr.EvalError as e:
        rec(section, 1, 1, 1 if "تعریف‌نشده" in str(e) else 0)


# ---------- independent analytic references ----------
def planar(v, theta):
    """(dx, dy) as real/imag parts of v*exp(i*theta)."""
    z = np.asarray(v, dtype=float) * np.exp(
        1j * np.asarray(theta, dtype=float))
    return z.real, z.imag


def ref_bicycle_steer(state, cmds, wheel_base):
    dx, dy = planar(cmds[:, 0], state[:, 2])
    dth = cmds[:, 0] / wheel_base * np.tan(cmds[:, 1])
    return np.column_stack([dx, dy, dth]).T  # dim-by-N


def ref_heading(state, v, omega):
    dx, dy = planar(v, state[:, 2])
    return np.column_stack([dx, dy, np.asarray(omega, float)]).T


def ref_ackermann(state, cmds, wheel_base):
    dx, dy = planar(cmds[:, 0], state[:, 2])
    dth = cmds[:, 0] / wheel_base * np.tan(state[:, 3])
    return np.column_stack([dx, dy, dth, cmds[:, 1]]).T


def ref_diff_wheels(state, cmds, track, radius):
    v = radius * (cmds[:, 0] + cmds[:, 1]) / 2.0
    omega = radius * (cmds[:, 1] - cmds[:, 0]) / track
    return ref_heading(state, v, omega)


def batch(section, model_src, state, cmds, want):
    """One derivative call with N states/cmds; want is dim-by-N."""
    src = (model_src + f"sd=derivative(m,{lit(state)},{lit(cmds)});")
    try:
        got = arr(run(src), "sd")
    except Exception:
        rec(section, len(state), want.size, want.size)
        return
    cmp(section, got, want, len(state))


def main():
    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        for _ in range(24):
            n = 64
            theta = rng.uniform(-4 * np.pi, 4 * np.pi, n)
            xy = rng.uniform(-50, 50, (n, 2))
            state3 = np.column_stack([xy, theta])
            v = rng.uniform(-8, 8, n)
            v[0] = 0.0
            v[1] = -abs(v[1])
            # bicycle, steering-angle inputs (psi within max)
            wheel_base = float(rng.uniform(0.3, 4.0))
            max_steer = float(rng.uniform(0.2, 1.2))
            psi = rng.uniform(-max_steer, max_steer, n)
            psi[0], psi[1] = max_steer, -max_steer
            cmds = np.column_stack([v, psi])
            batch("bicycle_steer",
                  f"m=bicycleKinematics('WheelBase',{wheel_base!r},"
                  f"'MaxSteeringAngle',{max_steer!r});",
                  state3, cmds,
                  ref_bicycle_steer(state3, cmds, wheel_base))
            # bicycle, heading-rate inputs (implied psi in range:
            # |omega| <= |v|/L*tan(max) enforced by construction,
            # v=0 row gets omega=0)
            omega = (v / wheel_base * np.tan(
                rng.uniform(-max_steer, max_steer, n)))
            cmds_h = np.column_stack([v, omega])
            batch("bicycle_heading",
                  f"m=bicycleKinematics('WheelBase',{wheel_base!r},"
                  f"'MaxSteeringAngle',{max_steer!r},"
                  "'VehicleInputs','VehicleSpeedHeadingRate');",
                  state3, cmds_h,
                  ref_heading(state3, v, omega))
            # ackermann: psi is state, psiDot is command
            state4 = np.column_stack(
                [xy, theta, rng.uniform(-1.4, 1.4, n)])
            state4[0, 3] = math.pi / 4
            cmds_a = np.column_stack(
                [v, rng.uniform(-3, 3, n)])
            batch("ackermann",
                  f"m=ackermannKinematics('WheelBase',"
                  f"{wheel_base!r});",
                  state4, cmds_a,
                  ref_ackermann(state4, cmds_a, wheel_base))
            # differential drive, wheel speeds (incl. spin)
            track = float(rng.uniform(0.2, 2.0))
            radius = float(rng.uniform(0.05, 0.8))
            wheels = rng.uniform(-20, 20, (n, 2))
            wheels[0] = [5.0, -5.0]    # spin in place
            wheels[1] = [0.0, 0.0]
            wheels[2] = [-7.0, -7.0]   # straight reverse
            batch("diff_wheels",
                  f"m=differentialDriveKinematics('TrackWidth',"
                  f"{track!r},'WheelRadius',{radius!r});",
                  state3, wheels,
                  ref_diff_wheels(state3, wheels, track, radius))
            # differential drive, generalized (implied wheel
            # speeds kept inside a wide WheelSpeedRange)
            omega_d = rng.uniform(-2, 2, n)
            batch("diff_heading",
                  f"m=differentialDriveKinematics('TrackWidth',"
                  f"{track!r},'WheelRadius',{radius!r},"
                  "'VehicleInputs','VehicleSpeedHeadingRate',"
                  "'WheelSpeedRange',[-1e4 1e4]);",
                  state3, np.column_stack([v, omega_d]),
                  ref_heading(state3, v, omega_d))
            # unicycle, wheel speed + heading rate
            phi_dot = rng.uniform(-15, 15, n)
            phi_dot[0] = 0.0
            batch("unicycle_wheel",
                  f"m=unicycleKinematics('WheelRadius',"
                  f"{radius!r});",
                  state3, np.column_stack([phi_dot, omega_d]),
                  ref_heading(state3, radius * phi_dot, omega_d))
            # unicycle, vehicle speed + heading rate
            batch("unicycle_heading",
                  f"m=unicycleKinematics('WheelRadius',"
                  f"{radius!r},'VehicleInputs',"
                  "'VehicleSpeedHeadingRate',"
                  "'WheelSpeedRange',[-1e4 1e4]);",
                  state3, np.column_stack([v, omega_d]),
                  ref_heading(state3, v, omega_d))
            # heading wrap: theta and theta+2*pi give same dot
            wrapped = state3.copy()
            wrapped[:, 2] += 2 * np.pi
            batch("wrap",
                  f"m=bicycleKinematics('WheelBase',"
                  f"{wheel_base!r},'MaxSteeringAngle',"
                  f"{max_steer!r});",
                  wrapped, cmds,
                  ref_bicycle_steer(state3, cmds, wheel_base))
        # constructor properties + MinTurningRadius = L/tan(max)
        for _ in range(24):
            wheel_base = float(rng.uniform(0.3, 4.0))
            max_steer = float(rng.uniform(0.05, 1.5))
            track = float(rng.uniform(0.2, 2.0))
            radius = float(rng.uniform(0.05, 0.8))
            src = (f"b=bicycleKinematics('WheelBase',"
                   f"{wheel_base!r},'MaxSteeringAngle',"
                   f"{max_steer!r},'VehicleSpeedRange',[-3 9]);"
                   f"d=differentialDriveKinematics('TrackWidth',"
                   f"{track!r},'WheelRadius',{radius!r});"
                   "a=ackermannKinematics('WheelBase',"
                   f"{wheel_base!r});"
                   f"u=unicycleKinematics('WheelRadius',"
                   f"{radius!r});"
                   "x=[b.WheelBase b.MaxSteeringAngle "
                   "b.MinTurningRadius b.VehicleSpeedRange "
                   "d.TrackWidth d.WheelRadius a.WheelBase "
                   "u.WheelRadius];"
                   "s1=b.VehicleInputs;s2=d.VehicleInputs;"
                   "s3=u.VehicleInputs;")
            want = np.array([[wheel_base, max_steer,
                              wheel_base / math.tan(max_steer),
                              -3.0, 9.0, track, radius,
                              wheel_base, radius]])
            try:
                e = run(src)
                cmp("properties", arr(e, "x"), want, 1)
                ok = (e["s1"] == "VehicleSpeedSteeringAngle"
                      and e["s2"] == "WheelSpeeds"
                      and e["s3"] == "WheelSpeedHeadingRate")
                rec("properties", 1, 3, 0 if ok else 3)
            except Exception:
                rec("properties", 2, want.size + 3, want.size + 3)
        # broadcast: 1 state x N cmds and N states x 1 cmd
        for _ in range(12):
            n = 32
            cmds = np.column_stack(
                [rng.uniform(-5, 5, n),
                 rng.uniform(-0.7, 0.7, n)])
            state1 = np.array([[1.0, 2.0, 0.3]])
            want = ref_bicycle_steer(
                np.repeat(state1, n, axis=0), cmds, 2.0)
            try:
                got = arr(run("m=bicycleKinematics('WheelBase',2);"
                              f"sd=derivative(m,{lit(state1)},"
                              f"{lit(cmds)});"), "sd")
                cmp("broadcast", got, want, n)
            except Exception:
                rec("broadcast", n, want.size, want.size)
            states = np.column_stack(
                [rng.uniform(-9, 9, (n, 2)),
                 rng.uniform(-np.pi, np.pi, n)])
            cmd1 = np.array([[1.5, -0.4]])
            want = ref_bicycle_steer(
                states, np.repeat(cmd1, n, axis=0), 2.0)
            try:
                got = arr(run("m=bicycleKinematics('WheelBase',2);"
                              f"sd=derivative(m,{lit(states)},"
                              f"{lit(cmd1)});"), "sd")
                cmp("broadcast", got, want, n)
            except Exception:
                rec("broadcast", n, want.size, want.size)
    # documented MathWorks example (default bicycle, pi/10)
    state = np.array([[0, 0, 0], [1, 1, 0], [2, 2, 0], [3, 3, 0]],
                     dtype=float)
    cmds = np.column_stack([[0.1, 1.0, 5.0, 9.0],
                            [math.pi / 10] * 4])
    want = ref_bicycle_steer(state, cmds, 1.0)
    published = np.array([[0.1000, 1.0000, 5.0000, 9.0000],
                          [0, 0, 0, 0],
                          [0.0325, 0.3249, 1.6246, 2.9243]])
    assert np.allclose(want, published, atol=5e-5), want
    batch("example", "m=bicycleKinematics();", state, cmds, want)
    # single state/cmd orientation: column state -> column dot,
    # row state -> row dot (guess, catalogued D5)
    for state_src, want_sd in (
            ("[0;0;0]", np.array([[2.0], [0.0], [2.0]])),
            ("[0 0 0]", np.array([[2.0, 0.0, 2.0]]))):
        try:
            got = arr(run("m=bicycleKinematics();"
                          f"sd=derivative(m,{state_src},"
                          "[2 pi/4]);"), "sd")
            cmp("example", got, want_sd, 1)
        except Exception:
            rec("example", 1, want_sd.size, want_sd.size)
    # invalid inputs: EvalError without undefined-name marker
    for src in (
            "m=bicycleKinematics('WheelBase',-1);",
            "m=bicycleKinematics('WheelBase',0);",
            "m=bicycleKinematics('MaxSteeringAngle',0);",
            "m=bicycleKinematics('MaxSteeringAngle',2);",
            "m=bicycleKinematics('VehicleSpeedRange',[5 -5]);",
            "m=bicycleKinematics('VehicleInputs','WheelSpeeds');",
            "m=bicycleKinematics('TrackWidth',1);",
            "m=ackermannKinematics('TrackWidth',1);",
            "m=ackermannKinematics('MaxSteeringAngle',1);",
            "m=ackermannKinematics('MaxSteeringRate',1);",
            "m=differentialDriveKinematics('TrackWidth',0);",
            "m=differentialDriveKinematics('WheelRadius',-1);",
            "m=differentialDriveKinematics('VehicleInputs',"
            "'VehicleSpeedSteeringAngle');",
            "m=unicycleKinematics('VehicleInputs','WheelSpeeds');",
            "m=bicycleKinematics('WheelBase');",
            "m=bicycleKinematics('WheelBase',1,'WheelBase',2);",
            "m=bicycleKinematics();sd=derivative(m,[0 0],[1 0]);",
            "m=bicycleKinematics();sd=derivative(m,[0 0 0 0],[1 0]);",
            "m=ackermannKinematics();sd=derivative(m,[0 0 0],[1 0]);",
            "m=bicycleKinematics();sd=derivative(m,[0 0 0],[1]);",
            "m=bicycleKinematics();sd=derivative(m,[0 0 0;1 1 0],"
            "[1 0;1 0;1 0]);",
            # steering beyond MaxSteeringAngle (default pi/4)
            "m=bicycleKinematics();sd=derivative(m,[0 0 0],[1 1]);",
            "m=bicycleKinematics();sd=derivative(m,[0 0 0],[1 -1]);",
            # speed outside VehicleSpeedRange
            "m=bicycleKinematics('VehicleSpeedRange',[-1 2]);"
            "sd=derivative(m,[0 0 0],[3 0]);",
            "m=ackermannKinematics('VehicleSpeedRange',[-1 2]);"
            "sd=derivative(m,[0 0 0 0],[-2 0]);",
            # wheel speed outside WheelSpeedRange
            "m=differentialDriveKinematics('WheelSpeedRange',"
            "[-5 5]);sd=derivative(m,[0 0 0],[6 0]);",
            "m=unicycleKinematics('WheelSpeedRange',[-5 5]);"
            "sd=derivative(m,[0 0 0],[6 0]);",
            "sd=derivative([0 0 0],[0 0 0],[1 0]);",
            "m=bicycleKinematics();sd=derivative(m,[0 0 nan],[1 0]);",
            "m=bicycleKinematics();sd=derivative(m,[0 0 0],[inf 0]);",
    ):
        invalid("invalid", src)
    total = [0, 0, 0]
    for section in sorted(stats):
        c, e, b = stats[section]
        print(f"{section}: cases={c} elements={e} mismatches={b}")
        total[0] += c
        total[1] += e
        total[2] += b
    print(f"TOTAL: cases={total[0]} elements={total[1]} "
          f"mismatches={total[2]}")


if __name__ == "__main__":
    main()
