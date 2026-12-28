#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Lane-2 seeded differential fuzzing: linear algebra (step 126).

Taraz driven through mr.run_source; every expected value recomputed
independently with NumPy (never via Taraz). Areas: det, inv, rank,
norm (1/2/inf/fro, vector p incl. 3 and -inf), eig (symmetric and
general/complex), svd singular values, chol (upper/lower), qr and lu
reconstruction, pinv (incl. explicit tol), cond (1/2/inf/fro), trace,
diag (extract/insert, k offsets), tril/triu (k offsets), kron, blkdiag.
Shapes: 1x1, square, tall, wide, singular (exact), ill-conditioned
(rotated logspace spectrum), integer-valued, scaled 1e8/1e-8, zero,
identity, complex, empty.

    python3 fuzz_lane2_126.py [seed]

Exit 0 = 0 mismatches; prints case/mismatch counts and every mismatch.
Known divergences excluded from mismatch counting (deliberate Persian
errors, not silent wrong values): inv of singular, trace of
rectangular, chol of non-PD single-output. Empty-matrix rank/qr are
counted: they leak raw NumPy/LAPACK errors where MATLAB returns
rank([])=0 and qr([]) 0x0 factors, and sibling functions (det, trace,
norm, cond, svd, eig, pinv, lu, chol) all handle empty.
"""
import sys

import numpy as np

import mr

SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 126126
rng = np.random.default_rng(SEED)

cases = 0
mismatches = []


def fmt(A):
    A = np.atleast_2d(np.asarray(A))
    rows = []
    for row in A:
        cells = []
        for z in row:
            if np.iscomplexobj(A) and z.imag != 0:
                cells.append(f"({z.real:.17g}{z.imag:+.17g}i)")
            else:
                cells.append(f"{float(np.real(z)):.17g}")
        rows.append(" ".join(cells))
    return "[" + "; ".join(rows) + "]"


def run(src):
    return mr.run_source(src).env


def check(name, got, exp, tol):
    """tol: absolute tolerance already scaled by caller."""
    global cases
    cases += 1
    got = np.asarray(got, dtype=complex)
    exp = np.asarray(exp, dtype=complex)
    if got.shape != exp.shape:
        mismatches.append(f"{name}: shape {got.shape} != {exp.shape}")
        return
    if got.size == 0:
        return
    err = np.max(np.abs(got - exp))
    if not np.isfinite(err) or err > tol:
        mismatches.append(f"{name}: maxerr={err:.3e} tol={tol:.3e} "
                          f"got={got.ravel()[:4]} exp={exp.ravel()[:4]}")


def check_err_free(name, src, exp, tol):
    """Single-output probe where an exception itself is the mismatch."""
    global cases
    try:
        got = run(src)["y"]
    except Exception as e:  # noqa: BLE001 - exception is the finding
        cases += 1
        mismatches.append(f"{name}: raised {type(e).__name__}: {e}")
        return
    check(name, got, exp, tol)


def scale(A):
    return max(1.0, float(np.linalg.norm(np.asarray(A, dtype=float), "fro"))
               if np.size(A) else 1.0)


def gen_matrices():
    mats = []
    for n in (1, 2, 3, 4, 5, 6):
        mats.append((f"rand{n}", rng.standard_normal((n, n))))
        mats.append((f"int{n}", rng.integers(-5, 6, (n, n)).astype(float)))
    for (m, n) in ((1, 4), (4, 1), (2, 5), (5, 2), (3, 6), (6, 3), (1, 1)):
        mats.append((f"rect{m}x{n}", rng.standard_normal((m, n))))
        mats.append((f"rectint{m}x{n}",
                     rng.integers(-4, 5, (m, n)).astype(float)))
    for n in (2, 3, 5):
        B = rng.standard_normal((n, n))
        mats.append((f"pd{n}", B @ B.T + n * np.eye(n)))
        mats.append((f"sym{n}", (B + B.T) / 2))
        u, v = rng.standard_normal(n), rng.standard_normal(n)
        mats.append((f"rank1_{n}", np.outer(u, v)))
        C = rng.standard_normal((n, n))
        C[-1] = C[0] + 2 * C[1] if n > 2 else C[0]
        mats.append((f"sing{n}", C))
        Q, _ = np.linalg.qr(rng.standard_normal((n, n)))
        mats.append((f"ill{n}", Q @ np.diag(np.logspace(0, -11, n)) @ Q.T))
        mats.append((f"hilb{n}", 1.0 / (np.add.outer(np.arange(n),
                                                      np.arange(n)) + 1)))
    mats.append(("zero3", np.zeros((3, 3))))
    mats.append(("eye4", np.eye(4)))
    mats.append(("big", rng.standard_normal((3, 3)) * 1e8))
    mats.append(("small", rng.standard_normal((3, 3)) * 1e-8))
    mats.append(("cplx3", rng.standard_normal((3, 3))
                 + 1j * rng.standard_normal((3, 3))))
    mats.append(("rot", np.array([[0.0, -1.0], [1.0, 0.0]])))
    mats.append(("perm", np.array([[0., 0, 1], [1, 0, 0], [0, 1, 0]])))
    return mats


def fuzz_matrix(name, A):
    m, n = A.shape
    s = scale(np.abs(A))
    src = f"A={fmt(A)};\n"
    env = run(src + """
        ysvd = svd(A); yrank = rank(A); ypinv = pinv(A);
        yn1 = norm(A,1); yninf = norm(A,inf); ynfro = norm(A,'fro');
        ytril = tril(A); ytriu = triu(A); ytril1 = tril(A,-1); ytriu1 = triu(A,1);
        [Q,R] = qr(A); yqr = Q*R; yqq = Q'*Q; yR = R;
        ydiag = diag(A);
    """)
    check(f"{name} svd", env["ysvd"].ravel(),
          np.linalg.svd(A, compute_uv=False), 1e-9 * s)
    check(f"{name} rank", env["yrank"], [[np.linalg.matrix_rank(A)]], 0)
    check(f"{name} pinv", env["ypinv"], np.linalg.pinv(A),
          1e-7 * max(1.0, np.linalg.norm(np.linalg.pinv(A))))
    if m == 1 or n == 1:  # MATLAB vector semantics, not matrix norms
        exp1, expinf = np.sum(np.abs(A)), np.max(np.abs(A))
    else:
        exp1, expinf = np.linalg.norm(A, 1), np.linalg.norm(A, np.inf)
    check(f"{name} norm1", env["yn1"], [[exp1]], 1e-9 * s)
    check(f"{name} norminf", env["yninf"], [[expinf]], 1e-9 * s)
    check(f"{name} normfro", env["ynfro"], [[np.linalg.norm(A, "fro")]],
          1e-9 * s)
    if m == 1 or n == 1:  # vector 2-norm; matrix 2-norm = largest sv
        check(f"{name} norm2vec", run(src + "y=norm(A);")["y"],
              [[np.linalg.norm(A.ravel())]], 1e-9 * s)
    else:
        check(f"{name} norm2", run(src + "y=norm(A,2);")["y"],
              [[np.linalg.norm(A, 2)]], 1e-9 * s)
    check(f"{name} tril", env["ytril"], np.tril(A), 0)
    check(f"{name} triu", env["ytriu"], np.triu(A), 0)
    check(f"{name} tril-1", env["ytril1"], np.tril(A, -1), 0)
    check(f"{name} triu+1", env["ytriu1"], np.triu(A, 1), 0)
    check(f"{name} qr-recon", env["yqr"], A, 1e-9 * s)
    q = env["yqq"]
    check(f"{name} qr-orth", q, np.eye(q.shape[0]), 1e-9)
    R = np.asarray(env["yR"], dtype=complex)
    check(f"{name} qr-Rupper", np.tril(R, -1),
          np.zeros_like(np.tril(R, -1)), 1e-9 * s)
    if m == 1 or n == 1:  # MATLAB: diag(vector) inserts
        check(f"{name} diag", env["ydiag"], np.diag(A.ravel()), 0)
        for k in (-2, 1, 2):
            check(f"{name} diag{k:+d}",
                  run(src + f"y=diag(A,{k});")["y"],
                  np.diag(A.ravel(), k), 0)
    else:
        check(f"{name} diag", env["ydiag"].ravel(), np.diag(A), 0)
        for k in (-2, 1, 2):
            if -m < k < n:
                check(f"{name} diag{k:+d}",
                      run(src + f"y=diag(A,{k});")["y"].ravel(),
                      np.diag(A, k), 0)
    # cond variants (2-norm cond of singular = inf, checked separately)
    sv = np.linalg.svd(A, compute_uv=False)
    if sv.size and sv[-1] > 1e-12 * sv[0]:
        # p != 2 needs inv(A): square only, as in MATLAB.
        if m == n:
            env2 = run(src + "yc2=cond(A); yc1=cond(A,1); yci=cond(A,inf);"
                             "ycf=cond(A,'fro');")
            variants = (("yc2", 2), ("yc1", 1), ("yci", np.inf),
                        ("ycf", "fro"))
        else:
            env2 = run(src + "yc2=cond(A);")
            variants = (("yc2", 2),)
        for key, p in variants:
            exp = np.linalg.cond(A, p)
            check(f"{name} cond-{p}", env2[key], [[exp]], 1e-7 * exp)
    if m == n:
        env3 = run(src + "ydet=det(A); ytrace=trace(A); yeig=eig(A);"
                         "[L,U]=lu(A); ylu=L*U; [L2,U2,P]=lu(A); ylu2=P*A-L2*U2;")
        exp_det = np.linalg.det(A)
        check(f"{name} det", env3["ydet"], [[exp_det]],
              1e-8 * max(1.0, abs(exp_det), s ** n * 1e-3))
        check(f"{name} trace", env3["ytrace"], [[np.trace(A)]], 1e-9 * s)
        got_e = np.sort_complex(np.asarray(env3["yeig"]).ravel())
        exp_e = np.sort_complex(np.linalg.eigvals(A))
        check(f"{name} eig", got_e, exp_e, 1e-7 * s)
        check(f"{name} lu-recon", env3["ylu"], A, 1e-9 * s)
        check(f"{name} lu-P", env3["ylu2"], np.zeros_like(A, dtype=float),
              1e-9 * s)
        if sv[-1] > 1e-9 * sv[0]:  # inv only where well-posed
            exp_inv = np.linalg.inv(A)
            check(f"{name} inv", run(src + "y=inv(A);")["y"], exp_inv,
                  1e-7 * max(1.0, np.linalg.norm(exp_inv)))
        if np.allclose(A, A.conj().T) and np.all(np.linalg.eigvalsh(
                np.real(A)) > 1e-9):  # PD: chol unique
            env4 = run(src + "y=chol(A); yl=chol(A,'lower');")
            exp_r = np.linalg.cholesky(np.real(A)).T
            check(f"{name} chol", env4["y"], exp_r, 1e-9 * s)
            check(f"{name} chol-lower", env4["yl"], exp_r.T, 1e-9 * s)


def fuzz_vectors_and_ops():
    for i in range(30):
        n = int(rng.integers(1, 8))
        v = rng.standard_normal(n) * float(rng.choice([1, 1e6, 1e-6]))
        if i % 5 == 0:
            v[0] = 0.0
        src = f"v={fmt(v.reshape(1, -1))};\n"
        env = run(src + "y1=norm(v,1); y2=norm(v,2); yi=norm(v,inf);"
                        "ym=norm(v,-inf); y3=norm(v,3); yd=diag(v);"
                        "yd1=diag(v,1); ydm=diag(v,-2);")
        s = max(1.0, np.linalg.norm(v))
        check(f"vec{i} norm1", env["y1"], [[np.sum(np.abs(v))]], 1e-9 * s)
        check(f"vec{i} norm2", env["y2"], [[np.linalg.norm(v)]], 1e-9 * s)
        check(f"vec{i} norminf", env["yi"], [[np.max(np.abs(v))]], 1e-9 * s)
        check(f"vec{i} norm-inf", env["ym"], [[np.min(np.abs(v))]], 1e-9 * s)
        check(f"vec{i} norm3", env["y3"],
              [[np.sum(np.abs(v) ** 3) ** (1 / 3)]], 1e-9 * s)
        check(f"vec{i} diag-insert", env["yd"], np.diag(v), 0)
        check(f"vec{i} diag-insert+1", env["yd1"], np.diag(v, 1), 0)
        check(f"vec{i} diag-insert-2", env["ydm"], np.diag(v, -2), 0)
    for i in range(25):
        A = rng.standard_normal((int(rng.integers(1, 4)),
                                 int(rng.integers(1, 4))))
        B = rng.standard_normal((int(rng.integers(1, 4)),
                                 int(rng.integers(1, 4))))
        C = rng.integers(-3, 4, (2, 2)).astype(float)
        env = run(f"y=kron({fmt(A)},{fmt(B)});"
                  f"z=blkdiag({fmt(A)},{fmt(B)},{fmt(C)});")
        check(f"kron{i}", env["y"], np.kron(A, B), 1e-12)
        exp = np.zeros((A.shape[0] + B.shape[0] + 2,
                        A.shape[1] + B.shape[1] + 2))
        exp[:A.shape[0], :A.shape[1]] = A
        exp[A.shape[0]:A.shape[0] + B.shape[0],
            A.shape[1]:A.shape[1] + B.shape[1]] = B
        exp[-2:, -2:] = C
        check(f"blkdiag{i}", env["z"], exp, 0)
    for i in range(15):  # pinv explicit tolerance vs manual SVD threshold
        A = rng.standard_normal((4, 3))
        U, sv, Vt = np.linalg.svd(A, full_matrices=False)
        tol = float(sv[1] * 1.5)  # absolute cutoff (MATLAB semantics)
        keep = sv > tol
        exp = (Vt.T[:, keep] * (1.0 / sv[keep])) @ U.T[keep, :]
        check(f"pinvtol{i}", run(f"y=pinv({fmt(A)},{tol:.17g});")["y"],
              exp, 1e-9)


def fuzz_empty():
    check_err_free("rank([])", "y=rank([]);", [[0.0]], 0)
    check_err_free("rank(zeros(0,3))", "y=rank(zeros(0,3));", [[0.0]], 0)
    check_err_free("rank(zeros(3,0))", "y=rank(zeros(3,0));", [[0.0]], 0)
    check_err_free("qr([]) Q size", "[Q,R]=qr([]); y=size(Q);",
                   [[0.0, 0.0]], 0)
    check_err_free("qr(zeros(0,3)) recon",
                   "[Q,R]=qr(zeros(0,3)); y=size(Q*R);", [[0.0, 3.0]], 0)
    check_err_free("det([])", "y=det([]);", [[1.0]], 0)
    check_err_free("cond([])", "y=cond([]);", [[1.0]], 0)
    check_err_free("norm([])", "y=norm([]);", [[0.0]], 0)
    check_err_free("trace([])", "y=trace([]);", [[0.0]], 0)


def main():
    for name, A in gen_matrices():
        fuzz_matrix(name, A)
    fuzz_vectors_and_ops()
    fuzz_empty()
    print(f"seed={SEED} cases={cases} mismatches={len(mismatches)}")
    for mm in mismatches:
        print("MISMATCH", mm)
    return 1 if mismatches else 0


if __name__ == "__main__":
    sys.exit(main())
