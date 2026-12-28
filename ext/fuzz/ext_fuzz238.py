"""Plan-2 step 238 (Lane 2): sparse-matrix family
differential fuzz.  Inventory: sparse, full, issparse,
nnz, nzmax, nonzeros, find, spones, spdiags, speye,
sprand, sprandn, spfun, spalloc, spconvert, sprandsym,
spaugment, eigs and svds exist; spy and spparms were
undefined (every call died with "undefined function")
and are registered here.  An ext module cannot override
a core name (the loader raises on a collision; only
ext_compat* may), so every defect in the existing names
is catalogued below for the coordinator.

Registered here, per the documented MathWorks contract
(pages read 2026-12-24):

- spy(S[, LineSpec][, MarkerSize]) and spy(S, MarkerSize):
  sparsity pattern of a full or sparse matrix.  Taraz
  plots are text (as plot), so the pattern is printed as
  a character grid -- marker at every nonzero, blank at
  every zero -- followed by the documented "nz = nnz(S)"
  line.  LineSpec marker symbols o + * . x _ | s d ^ v
  > < p h and colour letters r g b c m y k w are
  validated (colour has no text effect, stated);
  MarkerSize must be a positive integer scalar (no text
  effect, stated).  Grids larger than 120x160 are binned
  (a cell shows the marker if any entry in its block is
  nonzero), stated; nz is always exact.
- spparms: tunable sparse-solver parameters.
  values = spparms() (12-by-1 column), [keys, values] =
  spparms() (keys a cellstr column -- Taraz has no
  multi-row char matrix, the established precedent),
  value = spparms('key'), spparms('key', value) sets one
  or more pairs, spparms(values) sets all twelve,
  spparms('default') and spparms('tight') restore the
  documented presets.  Keys and defaults (documented):
  spumoni 0, thr_rel 1.1, thr_abs 1, exact_d 0,
  supernd 3, rreduce 3, wh_frac 0.5, autommd 1,
  autoamd 1, piv_tol 0.1, bandden 0.5, umfpack 1;
  'tight' sets thr_rel 1, thr_abs 0, exact_d 1,
  supernd 1, rreduce 1, wh_frac 0.5 and leaves the rest.
  Stated limitation: the values are stored and reported
  exactly, but the core sparse solvers do not consult
  them (no autommd/spumoni effect), so setting a key
  changes no solve -- the contract judged is the
  parameter store itself.

Witness: fuzz_238.py, seeded differential fuzz against
SciPy sparse (csc_matrix), dense NumPy references for
eigs/svds values and the documented contract above:
505 cases on each of seeds 238238 / 2718 / 42 (1,515
total).  Mismatches BEFORE this module (run from a copy
of the tree without this file): 487/1,515 -- all 72
spy/spparms cases and 18 of their error cases died
undefined, plus the 397 core-defect mismatches below.
AFTER: 397/1,515, every remaining mismatch a defect in
mr.py below (D1-D11).  Exact before and after (0
mismatches): construction (triplets with duplicates,
scalar v, complex, inferred size), nnz/nzmax/nonzeros/
find (incl. 'last' orientation)/spones, speye/sprand/
sprandn shape+pattern contracts, spfun, spalloc size,
spconvert, sprandsym, arithmetic/concatenation/
transpose/kron/blkdiag/repmat/reshape storage rules,
indexing and assignment, mldivide/mrdivide (square,
sparse RHS, overdetermined), lu values, qr with E,
chol values, eigs/svds sorted values and flags,
det/rank/trace, and the error contract.  Excluded as
unverified: sprand exact nnz (the contract is
approximately density*m*n), eigs/svds eigenvector signs
and ordering, k >= n for eigs/svds, size-vector forms
speye([m n]) / sprand([m n], d), min/mean/prod/any/
all/sort/cumsum storage class, condest/normest.

Defect classes in existing code (counts summed over the
three seeds, minimal repro, expected, actual) -- all in
mr.py, recorded for the coordinator:

1. Matrix power of sparse crashes (27/27): S^p for
   p = 0, 2, 3 leaks a raw Python ImportError
   ("cannot import name 'matrix_power' from
   'scipy.sparse.linalg'") out of run_source.
   Repro: S=sparse([1 0;0 2]); x=S^2 -> ImportError;
   expected sparse diag(1,4).  S^-1 works but dense
   (see 4).
2. nzmax allocation ignored (27/27): nzmax(spalloc(3,4,5))
   -> 0, expected 5; nzmax(sparse(1,2,3,4,5,10)) -> 1,
   expected 10.  SparseArray drops explicit zeros and
   keeps no allocation capacity.
3. Logical sparse class (27/27): class(sparse(true)),
   class(sparse(logical([1 0;0 1]))) and
   class(sparse([1 2],[2 1],logical([1 1]))) all give
   'double' and islogical gives 0; expected 'logical'
   and 1 (issparse is correct).
4. lu/chol/inv storage + extra outputs (36/36):
   [L,U,P]=lu(S), lu(S), chol(S) and inv(S) return
   dense for sparse S; expected sparse factors (the
   MathWorks sparse-operations page names chol(S)
   sparse explicitly).  [L,U,P,Q]=lu(S) is rejected
   ("lu 3 outputs") though documented for sparse;
   [R,p,S]=chol(S) likewise ("chol 2 outputs").
5. spdiags alignment and forms (107/144): construction
   takes diagonal elements from the wrong end of each
   Bin column -- full(spdiags([1;2;3],1,3,3)) gives
   superdiagonal [1 2], documented (m>=n, super from
   the lower part) [2 3]; subdiagonal likewise [2 3]
   for documented [1 2].  Extraction pads Bout to
   max(m,n) rows, documented min(m,n):
   [B,d]=spdiags(sparse([1 2 3;0 4 5])) gives 3-by-3,
   expected 2-by-3 [[1 2 3],[4 5 0]].  d is a row,
   documented column.  The forms spdiags(A,d)
   (extract specified diagonals) and spdiags(B,d,A)
   (replace diagonals) are rejected/misread:
   spdiags(sparse([1 2;0 3]),1) errors on column
   counts; spdiags([1;2;3],0,sparse(zeros(3))) errors
   "one, two or four inputs".  The symmetric
   tridiagonal form spdiags([e -2e e],-1:1,n,n) is
   exact, which is why 37 cases pass.
6. sprand/sprandn reciprocal condition (24/24):
   sprand(m,n,density,rc) and sprandn(m,n,density,rc)
   are rejected ("three inputs"); documented fourth
   argument rc = approximate reciprocal condition.
7. Unary/columnwise storage (36/36): abs, sin, sqrt,
   real, conj, tril, triu, fliplr, flipud, rot90, sum
   and max return dense for sparse input; documented
   unary functions preserve storage and columnwise
   sum/max return sparse vectors.  Values are exact.
8. Binary sparse/sparse storage (27/27): S./S, S.^S and
   S==S return dense (values dense-consistent, incl.
   NaN at 0./0 and 1 at 0.^0); documented binary
   operators are sparse when both operands are sparse
   (MATLAB stores the Inf/NaN fill as sparse).
9. Sparse logical mask indexing (27/27):
   S=sparse([1 0;0 2]); x=S(S~=0) -> EvalError
   "index must be a positive integer"; expected the
   column [1;2].  A literal logical mask works; the
   mask produced by a sparse comparison does not.
10. Integer-literal ./ (18/18): 2./S and 2./[1 2] are
    misparsed (the '.' joins the literal, leaving /)
    and die with an mldivide dimension error;
    expected elementwise division [2 1] for the dense
    case.  "2 ./S" with a space works.  General
    parser defect, found through the sparse family.
11. qr(sparse) column permutation (41/45): [Q,R]=qr(S)
    returns factors of a column-permuted S, so Q*R
    != S (residual up to 5 in the fuzz); the
    permutation is only returned as E in the
    three-output form, which is exact.  Repro:
    [Q,R]=qr(sparse([1 2;3 4;5 6])); full(Q*R) gives
    [2 1;4 3;6 5], expected [1 2;3 4;5 6].  Dense qr
    is exact; Q and R are correctly sparse.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    CellArray = H["CellArray"]
    SparseArray = H["SparseArray"]
    multi_out = H["multi_out"]
    CAT = "جبر خطی"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    # ---------------- spy ----------------
    MARKERS = "o+*.x_|sd^v><ph"
    COLOURS = "rgbcmykw"

    def spy(it, a):
        if not 1 <= len(a) <= 3:
            err("spy", "یک تا سه ورودی می‌خواهد: spy(S) یا "
                "spy(S, 'r*') یا spy(S, 'r*', 2)")
        S = a[0]
        if isinstance(S, SparseArray):
            dense = S.full()
        elif isinstance(S, np.ndarray) and S.ndim == 2:
            dense = S
        else:
            err("spy", "ماتریس عددی یا sparse می‌خواهد: spy(S)")
        marker = "."
        rest = list(a[1:])
        if rest and isinstance(rest[0], str):
            spec = rest.pop(0)
            if not spec:
                err("spy", "LineSpec خالی است")
            seen_marker = seen_colour = False
            for ch in spec:
                if ch in MARKERS:
                    if seen_marker:
                        err("spy", f"LineSpec دو نشانگر دارد: {spec!r}")
                    marker, seen_marker = ch, True
                elif ch in COLOURS:
                    if seen_colour:
                        err("spy", f"LineSpec دو رنگ دارد: {spec!r}")
                    seen_colour = True
                else:
                    err("spy", f"LineSpec ناشناخته {spec!r}: نشانگر "
                        "o + * . x _ | s d ^ v > < p h و رنگ "
                        "r g b c m y k w")
        if rest:
            ms = rest.pop(0)
            if not isinstance(ms, np.ndarray) or ms.size != 1 \
                    or np.iscomplexobj(ms) \
                    or float(ms.ravel()[0]) < 1 \
                    or float(ms.ravel()[0]) != int(ms.ravel()[0]):
                err("spy", "MarkerSize عدد صحیح مثبت است")
        if rest:
            err("spy", "ورودی اضافه دارد")
        pat = dense != 0
        nz = int(np.count_nonzero(pat))
        m, n = pat.shape
        # Bin only beyond a readable text grid; nz stays exact.
        br = max(1, -(-m // 120))
        bc = max(1, -(-n // 160))
        rows = []
        for i0 in range(0, m, br):
            cells = []
            for j0 in range(0, n, bc):
                cells.append(marker if pat[i0:i0 + br,
                                           j0:j0 + bc].any()
                             else " ")
            rows.append("".join(cells).rstrip())
        it.output.extend(rows)
        it.output.append(f"nz = {nz}")
        return None

    # ---------------- spparms ----------------
    KEYS = ("spumoni", "thr_rel", "thr_abs", "exact_d",
            "supernd", "rreduce", "wh_frac", "autommd",
            "autoamd", "piv_tol", "bandden", "umfpack")
    DEFAULTS = (0.0, 1.1, 1.0, 0.0, 3.0, 3.0, 0.5, 1.0,
                1.0, 0.1, 0.5, 1.0)
    TIGHT = {"thr_rel": 1.0, "thr_abs": 0.0, "exact_d": 1.0,
             "supernd": 1.0, "rreduce": 1.0, "wh_frac": 0.5}
    state = dict(zip(KEYS, DEFAULTS))

    def scalar(name, v):
        if not isinstance(v, np.ndarray) or v.size != 1 \
                or np.iscomplexobj(v) \
                or not np.all(np.isfinite(v)):
            err(name, "مقدار اسکالر متناهی می‌خواهد")
        return float(v.ravel()[0])

    def spparms(it, a):
        if not a:
            vals = np.array([[state[k]] for k in KEYS])
            requested = it._nout_stack[-1] if getattr(
                it, "_nout_stack", None) else 1
            if requested >= 2:
                keys = CellArray(
                    np.array([[k] for k in KEYS], dtype=object))
                return multi_out(it, [keys, vals])
            return vals
        if len(a) == 1 and isinstance(a[0], np.ndarray):
            v = a[0]
            if v.size != len(KEYS) or np.iscomplexobj(v) \
                    or not np.all(np.isfinite(v)):
                err("spparms", f"بردار {len(KEYS)} مقداری "
                    "می‌خواهد: spparms(values)")
            for k, val in zip(KEYS, v.ravel()):
                state[k] = float(val)
            return None
        if len(a) % 2 == 1:
            if len(a) != 1 or not isinstance(a[0], str):
                err("spparms", "spparms یا spparms('key') یا "
                    "spparms('key', value) یا spparms('default')")
            key = a[0].strip().lower()
            if key in ("default", "defaults"):
                state.update(zip(KEYS, DEFAULTS))
                return None
            if key == "tight":
                state.update(TIGHT)
                return None
            if key not in state:
                err("spparms", f"کلید ناشناخته {a[0]!r}: "
                    + " ".join(KEYS))
            return np.array([[state[key]]])
        for i in range(0, len(a), 2):
            if not isinstance(a[i], str) \
                    or a[i].strip().lower() not in state:
                err("spparms", f"کلید ناشناخته {a[i]!r}: "
                    + " ".join(KEYS))
            state[a[i].strip().lower()] = scalar("spparms",
                                                 a[i + 1])
        return None

    return {
        "spy": (
            spy,
            "spy(S)  یا  spy(S, 'r*')  یا  spy(S, 'r*', 2)"
            "  یا  spy(S, 3)\n"
            "الگوی تنکی ماتریس را نشان می‌دهد: جای هر ناصفر "
            "نشانگر و جای صفر خالی است و در پایان nz = nnz(S) "
            "می‌آید؛ S می‌تواند sparse یا چگال باشد. در تراز "
            "نمودار متنی است و رنگ و اندازهٔ نشانگر اثری بر "
            "متن ندارند.\n"
            "مثال: spy(sparse([1 0; 0 2]))",
            (-1, 0), CAT),
        "spparms": (
            spparms,
            "values = spparms()  یا  [keys, values] = spparms()  یا  "
            "v = spparms('autommd')  یا  spparms('autommd', 0)"
            "  یا  spparms('default')\n"
            "پارامترهای حل‌گرهای sparse را می‌خواند و می‌نویسد: "
            "spumoni thr_rel thr_abs exact_d supernd rreduce "
            "wh_frac autommd autoamd piv_tol bandden umfpack؛ "
            "'default' و 'tight' پیش‌تنظیم مستندند. در تراز "
            "مقدارها دقیق نگه داشته می‌شوند ولی حل‌گر هسته "
            "هنوز آن‌ها را نمی‌خواند.\n"
            "مثال: v = spparms('autommd')",
            (-1, 2), CAT),
    }
