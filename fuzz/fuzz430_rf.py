#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 430 Lane 2: differential fuzz of RF Toolbox network
parameters (first pass).

No earlier fuzz430-family pass exists: the catalogue titles
fuzz274..fuzz426 cover statistics, finance, strings, linear
algebra, polynomials, interpolation, FFT, ODE, hypothesis
tests, optimisation, regression, signal, image, control,
geometry, graph, multivariate, dates, tables, sparse, arrays,
file I/O, sets, bits, elementary math, cell/struct, random,
colour, sparse solvers, fuzzy, wavelet, communications,
aerospace and mapping -- no RF.  All 34 names below were absent
before this step (exist == 0): the 25 documented conversions
s2abcd s2h s2s s2t s2y s2z abcd2s abcd2h abcd2y abcd2z
z2abcd z2h z2s z2y y2abcd y2s y2z y2h h2g h2s h2y h2z
h2abcd g2h t2s, plus cascadesparams deembedsparams snp2smp
and the mixed-mode s2sdd s2scd s2sdc s2scc s2smm smm2s.

Reference: documented MathWorks contract (function list and
the s2y/s2abcd/s2h/s2t/s2s/abcd2s/abcd2h/h2s/h2g worked
examples, port restrictions, z0 default 50 and per-frequency
z0 vector, cascadesparams Kconn port ordering, snp2smp
termination forms, mixed-mode option 1/2/3 pairings, all read
from the MathWorks help pages in this step) plus independent
references coded here from definitions, deliberately not the
implementation's algorithms: explicit textbook formulas from a
canonical Z matrix (implementation: generic linear-relation
basis solving), cascade and snp2smp termination by Z-domain
connection / Schur complement (implementation: wave-domain
connection), de-embedding checked against the known DUT used
to construct the measurement, mixed-mode by explicit
per-pair scalar formulas (implementation: transform matrix).

Counting: one element = one compared complex scalar (or shape
entry); error instead of value mismatches every element;
invalid inputs must raise EvalError with a message other than
"undefined function" (so the before-run cannot pass
spuriously).  Tolerance 1e-9 relative, documented rounded
examples 5e-5 absolute-ish via tol*(1+|exp|).
"""
import math

import numpy as np

import mr

SEEDS = [430430, 2718, 42]
STATS = {}
EXAMPLES = []
NEW_NAMES = ("s2abcd s2h s2s s2t s2y s2z abcd2s abcd2h "
             "abcd2y abcd2z z2abcd z2h z2s z2y y2abcd y2s "
             "y2z y2h h2g h2s h2y h2z h2abcd g2h t2s "
             "cascadesparams deembedsparams snp2smp s2sdd "
             "s2scd s2sdc s2scc s2smm smm2s").split()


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


def clit(v):
    v = complex(v)
    sign = "+" if v.imag >= 0 else "-"
    return f"({v.real!r}{sign}{abs(v.imag)!r}i)"


def lit(a):
    a = np.asarray(a, dtype=complex)
    if a.ndim == 2:
        rows = [" ".join(clit(v) for v in row) for row in a]
        return "[" + ";".join(rows) + "]"
    if a.ndim == 3:
        pages = [lit(a[:, :, k]) for k in range(a.shape[2])]
        return "cat(3," + ",".join(pages) + ")"
    raise ValueError(a.shape)


def vlit(v):
    return "[" + " ".join(repr(float(x)) for x in v) + "]"


def cmp_arr(section, label, src, var, expected, tol=1e-9):
    exp = np.asarray(expected, dtype=complex)
    try:
        got = np.asarray(run(src)[var], dtype=complex)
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


def cmp_multi(section, label, src, expected, tol=1e-9):
    total = sum(np.asarray(v).size + 2
                for v in expected.values())
    try:
        env = run(src)
    except Exception:
        record(section, [False] * total, label)
        return
    oks = []
    for var, exp0 in expected.items():
        exp = np.asarray(exp0, dtype=complex)
        try:
            got = np.asarray(env[var], dtype=complex)
        except Exception:
            oks += [False] * (exp.size + 2)
            continue
        oks += [got.shape == exp.shape, got.size == exp.size]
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


def cmp_singular(section, label, src):
    """Documented-formula expectation: a 2x2 matrix whose
    entries are Inf/NaN (division by the vanishing
    denominator), not an error.  Catalogue D1."""
    try:
        got = np.asarray(run(src)["x"], dtype=complex)
    except Exception:
        record(section, [False] * 6, label)
        return
    oks = [got.shape == (2, 2), got.size == 4]
    oks += [not np.isfinite(v) for v in got.ravel()]
    record(section, oks, label)


# ---------- independent references (explicit formulas) ----------

def reps_from_z(Z, z0):
    """All representations of a network from its Z matrix, by
    explicit textbook formulas.  ABCD needs even port count
    (first half = input side), H/G/T need 2 ports."""
    Z = np.asarray(Z, dtype=complex)
    n = Z.shape[0]
    I = np.eye(n)
    reps = {"z": Z, "y": np.linalg.inv(Z),
            "s": (Z - z0 * I) @ np.linalg.inv(Z + z0 * I)}
    if n % 2 == 0:
        h = n // 2
        zaa, zab = Z[:h, :h], Z[:h, h:]
        zba, zbb = Z[h:, :h], Z[h:, h:]
        zba_inv = np.linalg.inv(zba)
        reps["abcd"] = np.block(
            [[zaa @ zba_inv, zaa @ zba_inv @ zbb - zab],
             [zba_inv, zba_inv @ zbb]])
    if n == 2:
        z11, z12, z21, z22 = Z.ravel()
        det = z11 * z22 - z12 * z21
        H = np.array([[det / z22, z12 / z22],
                      [-z21 / z22, 1 / z22]])
        reps["h"] = H
        reps["g"] = np.linalg.inv(H)
        S = reps["s"]
        s11, s12, s21, s22 = S.ravel()
        reps["t"] = np.array(
            [[1 / s21, -s22 / s21],
             [s11 / s21, -(s11 * s22 - s12 * s21) / s21]])
    return reps


def rand_z(rng, n, scale=30.0):
    A = (rng.standard_normal((n, n))
         + 1j * rng.standard_normal((n, n)))
    B = rng.standard_normal((n, n))
    Z = (A @ A.conj().T) * (scale / n) \
        + np.diag(rng.uniform(5, 40, n)) \
        + 1j * (B + B.T) * (scale / 2)
    return Z


# documented conversion pairs: name -> (from, to, z0 style)
# z0 style: 'z0' optional reference impedance, 'none', 's2s'
PAIRS = {
    "s2abcd": ("s", "abcd", "z0"), "s2h": ("s", "h", "z0"),
    "s2s": ("s", "s", "s2s"), "s2t": ("s", "t", "none"),
    "s2y": ("s", "y", "z0"), "s2z": ("s", "z", "z0"),
    "abcd2s": ("abcd", "s", "z0"),
    "abcd2h": ("abcd", "h", "none"),
    "abcd2y": ("abcd", "y", "none"),
    "abcd2z": ("abcd", "z", "none"),
    "z2abcd": ("z", "abcd", "none"), "z2h": ("z", "h", "none"),
    "z2s": ("z", "s", "z0"), "z2y": ("z", "y", "none"),
    "y2abcd": ("y", "abcd", "none"),
    "y2s": ("y", "s", "z0"), "y2z": ("y", "z", "none"),
    "y2h": ("y", "h", "none"),
    "h2g": ("h", "g", "none"), "h2s": ("h", "s", "z0"),
    "h2y": ("h", "y", "none"), "h2z": ("h", "z", "none"),
    "h2abcd": ("h", "abcd", "none"), "g2h": ("g", "h", "none"),
    "t2s": ("t", "s", "none"),
}


def conv_case(section, label, name, Z, z0, z0_new=None,
              explicit_z0=True):
    frm, to, style = PAIRS[name]
    reps = reps_from_z(Z, z0)
    src_in = lit(reps[frm])
    if style == "z0":
        args = src_in + (f",{z0!r}" if explicit_z0 else "")
        exp = reps[to]
    elif style == "s2s":
        zn = 50.0 if z0_new is None else z0_new
        args = src_in + f",{z0!r}" \
            + (f",{zn!r}" if z0_new is not None else "")
        exp = reps_from_z(Z, zn)["s"]
    else:
        args = src_in
        exp = reps[to]
    cmp_arr(section, label, f"x={name}({args});", "x", exp)


def z_of_s(S, z0=50.0):
    n = S.shape[0]
    return z0 * (np.eye(n) + S) @ np.linalg.inv(np.eye(n) - S)


def s_of_z(Z, z0=50.0):
    n = Z.shape[0]
    return (Z - z0 * np.eye(n)) @ np.linalg.inv(Z + z0 * np.eye(n))


def cascade_ref(s_list, kconn_list):
    """Cascade by Z-domain connection: connected ports share
    voltage, currents sum to zero; external ports keep order
    (unconnected ports of each network in order)."""
    Zs = [z_of_s(S) for S in s_list]
    sizes = [Z.shape[0] for Z in Zs]
    offsets = np.cumsum([0] + sizes)
    total = offsets[-1]
    Ztot = np.zeros((total, total), dtype=complex)
    for Z, off in zip(Zs, offsets):
        n = Z.shape[0]
        Ztot[off:off + n, off:off + n] = Z
    conns = []          # (global port a, global port b)
    ext = []
    for i, n in enumerate(sizes):
        k_in = kconn_list[i - 1] if i > 0 else 0
        k_out = kconn_list[i] if i < len(kconn_list) else 0
        for p in range(n):
            if p < k_in or p >= n - k_out:
                pass
            else:
                ext.append(offsets[i] + p)
    for i, k in enumerate(kconn_list):
        for j in range(k):
            a = offsets[i] + sizes[i] - k + j
            b = offsets[i + 1] + j
            conns.append((a, b))
    internal = [p for p in range(total) if p not in ext]
    # equations: V_a - V_b = 0 and I_a + I_b = 0
    rows = []
    for a, b in conns:
        r = Ztot[a] - Ztot[b]
        rows.append(r)
        r = np.zeros(total, dtype=complex)
        r[a] = 1
        r[b] = 1
        rows.append(r)
    A = np.array(rows) if rows else np.zeros((0, total))
    # I_int = -A_int^-1 A_ext I_ext ; V_ext = Z_ext I
    I_map = np.zeros((total, len(ext)), dtype=complex)
    for j, p in enumerate(ext):
        I_map[p, j] = 1
    if internal:
        I_map[internal] = -np.linalg.solve(
            A[:, internal], A[:, ext])
    Z_red = Ztot[np.ix_(ext, range(total))] @ I_map
    return s_of_z(Z_red)


def snp2smp_ref(S, z0, index, zt):
    """Termination by Z-domain Schur complement.  index is
    1-based kept ports in order; zt dict port->impedance."""
    Z = z_of_s(S, z0)
    keep = [i - 1 for i in index]
    term = [p for p in range(S.shape[0]) if p not in keep]
    if not term:
        return s_of_z(Z[np.ix_(keep, keep)], z0)
    Zkk = Z[np.ix_(keep, keep)]
    Zkt = Z[np.ix_(keep, term)]
    Ztk = Z[np.ix_(term, keep)]
    Ztt = Z[np.ix_(term, term)] \
        + np.diag([zt[p + 1] for p in term])
    return s_of_z(Zkk - Zkt @ np.linalg.inv(Ztt) @ Ztk, z0)


def mm_pairs(nports, option):
    """Mixed-mode pairs (0-based) per documented option."""
    if option == 1:
        # documented 8-port: (1,3),(5,7),(2,4),(6,8) 1-based
        pairs = []
        for base in (0, 1):
            p = base
            while p + 2 < nports + 1 and p < nports:
                if p + 2 < nports:
                    pairs.append((p, p + 2))
                p += 4
        return pairs
    if option == 2:
        return [(p, p + 1) for p in range(0, nports, 2)]
    if option == 3:
        h = nports // 2
        seq = list(range(h)) + list(range(nports - 1, h - 1, -1))
        return [(seq[p], seq[p + 1])
                for p in range(0, nports, 2)]
    raise ValueError(option)


def mm_blocks_ref(S, pairs):
    """Explicit per-pair scalar mixed-mode formulas."""
    m = len(pairs)
    dd = np.zeros((m, m), complex)
    dc = np.zeros((m, m), complex)
    cd = np.zeros((m, m), complex)
    cc = np.zeros((m, m), complex)
    for i, (pi, qi) in enumerate(pairs):
        for j, (pj, qj) in enumerate(pairs):
            pp, pq = S[pi, pj], S[pi, qj]
            qp, qq = S[qi, pj], S[qi, qj]
            dd[i, j] = (pp - pq - qp + qq) / 2
            dc[i, j] = (pp + pq - qp - qq) / 2
            cd[i, j] = (pp - pq + qp - qq) / 2
            cc[i, j] = (pp + pq + qp + qq) / 2
    return dd, dc, cd, cc


def documented_examples():
    def pol(mag, deg):
        return mag * np.exp(1j * deg * math.pi / 180)
    S = np.array([[pol(0.61, 165), pol(0.05, 42)],
                  [pol(3.72, 59), pol(0.45, -48)]])
    cases = [
        ("s2y", f"x=s2y({lit(S)},50);",
         [[0.0647 - 0.0059j, -0.0019 - 0.0025j],
          [-0.0826 - 0.2200j, 0.0037 + 0.0145j]]),
        ("s2abcd", f"x=s2abcd({lit(S)},50);",
         [[0.0633 + 0.0069j, 1.4958 - 3.9839j],
          [0.0022 - 0.0024j, 0.0732 - 0.2664j]]),
        ("s2h", f"x=s2h({lit(S)},50);",
         [[15.3381 + 1.4019j, 0.0260 + 0.0411j],
          [-0.9585 - 3.4902j, 0.0106 + 0.0054j]]),
        ("s2t", f"x=s2t({lit(S)});",
         [[0.1385 - 0.2304j, 0.0354 + 0.1157j],
          [-0.0452 + 0.1576j, -0.0019 - 0.0291j]]),
        ("s2s", f"x=s2s({lit(S)},50,40);",
         [[-0.5039 + 0.1563j, 0.0373 + 0.0349j],
          [1.8929 + 3.2940j, 0.4150 - 0.3286j]]),
    ]
    abcd = np.array(
        [[0.999884396265344 + 0.000129274757618717j,
          0.314079483671772 + 2.51935878310427j],
         [-6.56176712108866e-07 + 6.67455405306704e-06j,
          0.999806365547959 + 0.000247230611054075j]])
    cases += [
        ("abcd2s", f"x=abcd2s({lit(abcd)});",
         [[0.0038 + 0.0248j, 0.9961 - 0.0250j],
          [0.9964 - 0.0254j, 0.0037 + 0.0249j]]),
        ("abcd2h", f"x=abcd2h({lit(abcd)});",
         [[0.3148 + 2.5198j, 0.9999 + 0.0001j],
          [-1.0002 + 0.0002j, 0.0]]),
    ]
    h = np.array(
        [[0.314441556185771 + 2.51960941000598j,
          0.999823389146385 - 0.000246785162909241j],
         [-1.000115600382660 - 0.000129304649930592j,
          -6.55389515512306e-07 + 6.67541048071651e-06j]])
    cases += [
        ("h2s", f"x=h2s({lit(h)});",
         [[0.0037 + 0.0248j, 0.9961 - 0.0254j],
          [0.9964 - 0.0250j, 0.0038 + 0.0249j]]),
        ("h2g", f"x=h2g({lit(h)});",
         [[0.0, -0.9999 + 0.0001j],
          [1.0002 + 0.0002j, 0.3142 + 2.5198j]]),
    ]
    for name, src, exp in cases:
        cmp_arr("documented", name, src, "x", exp, tol=5e-5)


def main():
    documented_examples()
    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        # ---- 2-port conversions, all documented pairs ----
        for trial in range(6):
            Z = rand_z(rng, 2)
            z0 = float(rng.choice([50.0, 75.0, 37.5, 100.0]))
            for name in PAIRS:
                if name == "s2s":
                    conv_case("conv2", f"{name} {trial}", name,
                              Z, z0,
                              z0_new=float(rng.choice(
                                  [40.0, 50.0, 75.0])))
                elif PAIRS[name][2] == "z0" and z0 == 50.0 \
                        and trial % 2 == 0:
                    conv_case("conv2", f"{name} {trial} def",
                              name, Z, z0, explicit_z0=False)
                else:
                    conv_case("conv2", f"{name} {trial}", name,
                              Z, z0)
        # ---- N-port S/Y/Z and 4-port ABCD ----
        for n in (1, 3, 4):
            for trial in range(4):
                Z = rand_z(rng, n)
                z0 = float(rng.choice([50.0, 75.0]))
                names = ["s2y", "s2z", "y2s", "z2s", "y2z",
                         "z2y", "s2s"]
                if n == 4:
                    names += ["s2abcd", "abcd2s", "abcd2y",
                              "abcd2z", "y2abcd", "z2abcd"]
                for name in names:
                    if name == "s2s":
                        conv_case("convN", f"{name} n{n}",
                                  name, Z, z0, z0_new=60.0)
                    else:
                        conv_case("convN", f"{name} n{n}",
                                  name, Z, z0)
        # ---- 3-D stacks, scalar and per-frequency z0 ----
        for trial in range(3):
            m = 3
            Zs = [rand_z(rng, 2) for _ in range(m)]
            z0s = [50.0, 75.0, 37.5]
            for name in ("s2y", "s2z", "abcd2s", "h2s", "y2s"):
                frm, to, _ = PAIRS[name]
                stack = np.stack(
                    [reps_from_z(Z, z)[frm]
                     for Z, z in zip(Zs, z0s)], axis=2)
                exp = np.stack(
                    [reps_from_z(Z, z)[to]
                     for Z, z in zip(Zs, z0s)], axis=2)
                cmp_arr("stack3d", f"{name} z0vec",
                        f"x={name}({lit(stack)},{vlit(z0s)});",
                        "x", exp)
                stack50 = np.stack(
                    [reps_from_z(Z, 50.0)[frm] for Z in Zs],
                    axis=2)
                exp50 = np.stack(
                    [reps_from_z(Z, 50.0)[to] for Z in Zs],
                    axis=2)
                cmp_arr("stack3d", f"{name} z0def",
                        f"x={name}({lit(stack50)});", "x", exp50)
            # no-z0 conversion on a stack
            stack = np.stack([reps_from_z(Z, 50.0)["abcd"]
                              for Z in Zs], axis=2)
            exp = np.stack([reps_from_z(Z, 50.0)["y"]
                            for Z in Zs], axis=2)
            cmp_arr("stack3d", "abcd2y stack",
                    f"x=abcd2y({lit(stack)});", "x", exp)
        # ---- physical networks (closed-form Z) ----
        for trial in range(4):
            zs = rng.uniform(5, 90) + 1j * rng.uniform(-60, 60)
            yp = rng.uniform(0.001, 0.03) \
                + 1j * rng.uniform(-0.02, 0.02)
            # T network: series zs, shunt yp, series zs/2
            Zt = np.array([[zs + 1 / yp, 1 / yp],
                           [1 / yp, zs / 2 + 1 / yp]])
            # pi network via its Y
            Yp = np.array([[yp + 1 / zs, -1 / zs],
                           [-1 / zs, yp / 2 + 1 / zs]])
            for Z in (Zt, np.linalg.inv(Yp)):
                for name in ("z2s", "s2abcd", "y2h", "h2abcd",
                             "abcd2s", "s2t", "t2s"):
                    conv_case("physical", name, name, Z, 50.0)
            # transmission line ABCD, gamma*l and Zc known
            gl = rng.uniform(0.01, 0.4) \
                + 1j * rng.uniform(0.1, 2.5)
            zc = rng.uniform(30, 90)
            abcd = np.array([[np.cosh(gl), zc * np.sinh(gl)],
                             [np.sinh(gl) / zc, np.cosh(gl)]])
            # Z of the line from ABCD explicit formulas
            A, B, C, D = abcd.ravel()
            Zline = np.array([[A / C, (A * D - B * C) / C],
                              [1 / C, D / C]])
            cmp_arr("physical", "line abcd2s",
                    f"x=abcd2s({lit(abcd)},50);", "x",
                    reps_from_z(Zline, 50.0)["s"])
            cmp_arr("physical", "line s2abcd",
                    "x=s2abcd("
                    + lit(reps_from_z(Zline, 50.0)["s"])
                    + ",50);", "x", abcd)
        # ---- cascade / de-embed ----
        for trial in range(5):
            s1 = reps_from_z(rand_z(rng, 2), 50.0)["s"]
            s2 = reps_from_z(rand_z(rng, 2), 50.0)["s"]
            s3 = reps_from_z(rand_z(rng, 2), 50.0)["s"]
            cmp_arr("cascade", "2port x2",
                    f"x=cascadesparams({lit(s1)},{lit(s2)});",
                    "x", cascade_ref([s1, s2], [1]))
            cmp_arr("cascade", "2port x3",
                    "x=cascadesparams("
                    f"{lit(s1)},{lit(s2)},{lit(s3)});",
                    "x", cascade_ref([s1, s2, s3], [1, 1]))
            meas = cascade_ref([s1, s2, s3], [1, 1])
            cmp_arr("cascade", "deembed",
                    "x=deembedsparams("
                    f"{lit(meas)},{lit(s1)},{lit(s3)});",
                    "x", s2)
            # 4-port default (2 connections)
            s4a = reps_from_z(rand_z(rng, 4), 50.0)["s"]
            s4b = reps_from_z(rand_z(rng, 4), 50.0)["s"]
            cmp_arr("cascade", "4port default",
                    f"x=cascadesparams({lit(s4a)},{lit(s4b)});",
                    "x", cascade_ref([s4a, s4b], [2]))
            # Kconn=1: 3-port + 2-port, and scalar/vector forms
            s3p = reps_from_z(rand_z(rng, 3), 50.0)["s"]
            cmp_arr("cascade", "kconn1 3+2",
                    f"x=cascadesparams({lit(s3p)},{lit(s2)},1);",
                    "x", cascade_ref([s3p, s2], [1]))
            cmp_arr("cascade", "kconn vec",
                    "x=cascadesparams("
                    f"{lit(s3p)},{lit(s2)},{lit(s1)},[1 1]);",
                    "x", cascade_ref([s3p, s2, s1], [1, 1]))
            # stack cascade
            st1 = np.stack([s1, s2], axis=2)
            st2 = np.stack([s2, s3], axis=2)
            exp = np.stack([cascade_ref([s1, s2], [1]),
                            cascade_ref([s2, s3], [1])], axis=2)
            cmp_arr("cascade", "stack",
                    f"x=cascadesparams({lit(st1)},{lit(st2)});",
                    "x", exp)
        # ---- snp2smp ----
        for trial in range(5):
            S3 = reps_from_z(rand_z(rng, 3), 50.0)["s"]
            cmp_arr("snp2smp", "default [1 2] zt=z0",
                    f"x=snp2smp({lit(S3)});", "x",
                    snp2smp_ref(S3, 50.0, [1, 2], {3: 50.0}))
            cmp_arr("snp2smp", "reorder 231",
                    f"x=snp2smp({lit(S3)},50,[2 3 1]);", "x",
                    snp2smp_ref(S3, 50.0, [2, 3, 1], {}))
            cmp_arr("snp2smp", "keep 31 zt scalar",
                    f"x=snp2smp({lit(S3)},50,[3 1],100);", "x",
                    snp2smp_ref(S3, 50.0, [3, 1], {2: 100.0}))
            cmp_arr("snp2smp", "zt complex",
                    f"x=snp2smp({lit(S3)},75,[1 2],{clit(30+40j)});",
                    "x", snp2smp_ref(S3, 75.0, [1, 2],
                                     {3: 30 + 40j}))
            S4 = reps_from_z(rand_z(rng, 4), 50.0)["s"]
            cmp_arr("snp2smp", "4to2 cell zt",
                    f"x=snp2smp({lit(S4)},50,[1 4],"
                    "{50,100,25,50});", "x",
                    snp2smp_ref(S4, 50.0, [1, 4],
                                {2: 100.0, 3: 25.0}))
            # stack + ZT vector per frequency
            Sa = reps_from_z(rand_z(rng, 3), 50.0)["s"]
            stack = np.stack([S3, Sa], axis=2)
            exp = np.stack(
                [snp2smp_ref(S3, 50.0, [1, 2], {3: 50.0}),
                 snp2smp_ref(Sa, 50.0, [1, 2], {3: 100.0})],
                axis=2)
            cmp_arr("snp2smp", "stack zt vec",
                    f"x=snp2smp({lit(stack)},50,[1 2],[50 100]);",
                    "x", exp)
            # cell ZT with per-frequency vector entry
            exp = np.stack(
                [snp2smp_ref(S3, 50.0, [1, 2], {3: 50.0}),
                 snp2smp_ref(Sa, 50.0, [1, 2], {3: 100.0})],
                axis=2)
            cmp_arr("snp2smp", "stack zt cell vec",
                    f"x=snp2smp({lit(stack)},50,[1 2],"
                    "{50,50,[50 100]});", "x", exp)
        # ---- mixed mode ----
        for trial in range(4):
            for nports in (4, 8):
                S = reps_from_z(rand_z(rng, nports), 50.0)["s"]
                for option in (1, 2, 3):
                    pairs = mm_pairs(nports, option)
                    dd, dc, cd, cc = mm_blocks_ref(S, pairs)
                    src = lit(S) + (f",{option}"
                                    if option != 1 else "")
                    cmp_arr("mixed", f"s2sdd n{nports} o{option}",
                            f"x=s2sdd({src});", "x", dd)
                    cmp_arr("mixed", f"s2sdc n{nports} o{option}",
                            f"x=s2sdc({src});", "x", dc)
                    cmp_arr("mixed", f"s2scd n{nports} o{option}",
                            f"x=s2scd({src});", "x", cd)
                    cmp_arr("mixed", f"s2scc n{nports} o{option}",
                            f"x=s2scc({src});", "x", cc)
                    cmp_multi(
                        "mixed", f"s2smm n{nports} o{option}",
                        f"[a,b,c,d]=s2smm({src});",
                        {"a": dd, "b": dc, "c": cd, "d": cc})
                    cmp_arr(
                        "mixed", f"smm2s n{nports} o{option}",
                        "x=smm2s(" + ",".join(
                            [lit(dd), lit(dc), lit(cd),
                             lit(cc)])
                        + (f",{option}" if option != 1 else "")
                        + ");", "x", S)
            # odd ports: pairs sequential, last single-ended;
            # output ordering [d; c; single] (unverified
            # against live MATLAB, see fuzz430-fa.md)
            S5 = reps_from_z(rand_z(rng, 5), 50.0)["s"]
            pairs = [(0, 1), (2, 3)]
            dd, dc, cd, cc = mm_blocks_ref(S5, pairs)
            # single-ended port 5 (index 4) cross terms
            ds = np.array([[(S5[0, 4] - S5[1, 4]) / math.sqrt(2)],
                           [(S5[2, 4] - S5[3, 4]) / math.sqrt(2)]])
            cs = np.array([[(S5[0, 4] + S5[1, 4]) / math.sqrt(2)],
                           [(S5[2, 4] + S5[3, 4]) / math.sqrt(2)]])
            sd = np.array([[(S5[4, 0] - S5[4, 1]) / math.sqrt(2),
                            (S5[4, 2] - S5[4, 3]) / math.sqrt(2)]])
            sc = np.array([[(S5[4, 0] + S5[4, 1]) / math.sqrt(2),
                            (S5[4, 2] + S5[4, 3]) / math.sqrt(2)]])
            exp = np.block([[dd, dc, ds], [cd, cc, cs],
                            [sd, sc, S5[4:, 4:]]])
            cmp_arr("mixed", "s2smm odd 5", f"x=s2smm({lit(S5)});",
                    "x", exp)
        # ---- singular conversions: D1 ----
        cmp_singular("singular", "s2abcd s21=0",
                     "x=s2abcd([0.1 0.2;0 0.3],50);")
        cmp_singular("singular", "t2s t11=0",
                     "x=t2s([0 0.5;0.5 0]);")
        cmp_singular("singular", "abcd2z series",
                     "x=abcd2z([1 50;0 1]);")
        cmp_singular("singular", "y2z series Y",
                     "x=y2z([0.02 -0.02;-0.02 0.02]);")
        cmp_singular("singular", "z2y singular Z",
                     "x=z2y([50 50;50 50]);")
        cmp_singular("singular", "h2g singular H",
                     "x=h2g([50 1;1 0.02]);")
        # ---- invalid inputs ----
        invalids = [
            "x=s2y([1 2 3;4 5 6]);",
            "x=s2y('abc');",
            "x=s2y([0.1 0.2;0.3 0.4],-50);",
            "x=s2y([0.1 0.2;0.3 0.4],0);",
            "x=s2y([0.1 0.2;0.3 0.4],50+10i);",
            "x=s2h(eye(3));",
            "x=s2abcd(eye(3));",
            "x=abcd2s(eye(3));",
            "x=s2t(eye(4));",
            "x=h2g(eye(4));",
            "x=g2h(eye(3));",
            "x=s2s([0.1 0.2;0.3 0.4],50,-40);",
            "x=s2s([0.1 0.2;0.3 0.4],50,[40 60]);",
            "x=s2y(cat(3,eye(2),eye(2)),[50 75 100]);",
            "x=y2z();",
            "x=y2z(eye(2),50);",
            "x=cascadesparams(eye(3),eye(3));",
            "x=cascadesparams(eye(2),eye(4));",
            "x=cascadesparams(cat(3,eye(2),eye(2)),eye(2));",
            "x=cascadesparams(eye(2),eye(2),3);",
            "x=cascadesparams(eye(2),eye(2),0);",
            "x=cascadesparams(eye(2));",
            "x=deembedsparams(eye(2),eye(2));",
            "x=deembedsparams(eye(2),eye(4),eye(2));",
            "x=snp2smp(eye(3),50,[1 4]);",
            "x=snp2smp(eye(3),50,[1 1]);",
            "x=snp2smp(eye(3),50,[0 1]);",
            "x=snp2smp(eye(3),-50,[1 2]);",
            "x=snp2smp(eye(3),50,[1 2 3 1]);",
            "x=s2sdd(eye(3));",
            "x=s2sdd(eye(4),4);",
            "x=s2smm(eye(4),0);",
            "x=smm2s(eye(2),eye(2),eye(2));",
            "x=smm2s(eye(2),eye(3),eye(2),eye(2));",
        ]
        for src in invalids:
            cmp_invalid("invalid", src, src)

    total_cases = sum(s[0] for s in STATS.values())
    total_elem = sum(s[1] for s in STATS.values())
    total_bad = sum(s[2] for s in STATS.values())
    print(f"builtins={len(mr.BUILTINS)}")
    for name in sorted(STATS):
        c, e, b = STATS[name]
        print(f"{name:32s} cases={c:5d} elements={e:7d} "
              f"mismatch={b:7d}")
    print(f"TOTAL cases={total_cases} elements={total_elem} "
          f"mismatch={total_bad}")
    for ex in EXAMPLES:
        print("EX", ex)


if __name__ == "__main__":
    main()
