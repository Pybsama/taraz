"""Plan-2 step 365 (Lane 1): sparse defects D1-D4 of
fuzz362-fa.md (61 of 25775 elements), checked claim by claim
against the documented MathWorks contract.  Three of the four
catalogue claims do not survive that check and are rejected,
not implemented; after this module the fuzz scratch reads
38/25775 and every residue element is a rejected claim
(D1 11 + D2 6 + D4 alignment 21), because its reference
encodes those claims.  The 23-element delta is D3 (3) plus
the real Bin-truncation defect under D4 (20 of its 29
spdiags-make elements).

- D1 (11 elements) full*sparse stays sparse: the only
  mismatched cases are a 1-by-1 (scalar) full operand, e.g.
  [0]*sparse([0 1 0]).  The mtimes page states that with a
  scalar input A*B is equivalent to A.*B, and the sparse
  operations contract keeps a mixed operation sparse when the
  result is structurally sparse (S.*F is the named example),
  so scalar*sparse and sparse*scalar are sparse.  A nonscalar
  full operand already returns full in both orders
  (issparse([2 0;0 2]*sparse([0 1;1 0])) is false), which is
  the documented mixed-operand rule.  Nothing to change.
- D2 (6 elements) negative sizes accepted: the speye page
  states explicitly "If n or m is negative, then it is
  treated as 0" (likewise for the size-vector form), and
  sparse(m,n) follows the same size convention as zeros and
  speye (step 262 pinned this).  sparse(-1,3) is 0-by-3 and
  speye(-2) is 0-by-0 by contract, not by defect.  spalloc
  is a different contract and keeps its error.  Nothing to
  change.
- D4 (41 elements) rectangular spdiags alignment: the fuzz
  reference applied the square alignment to every shape.
  The spdiags page states the alignment reverses with the
  shape: for m >= n superdiagonals are taken from the lower
  part of the Bin column and subdiagonals from the upper
  part, while for m < n superdiagonals come from the upper
  part and subdiagonals from the lower part; extraction
  pads the same way (the documented 5-by-6 example pads
  subdiagonals at the top and superdiagonals at the bottom).
  The core already implements exactly this, so
  spdiags(sparse([0 1 0.5;0 0 0]),1) is [1;0] and
  spdiags([4;0],-1,2,3) is the zero matrix (the 4 is in the
  discarded upper part).  That part of the claim is rejected.
  The documented Bin example exposed a real defect on the
  same surface, though: Bin rows past min(m,n) are not
  referenced (the page feeds a 6-row Bin into a 5-by-6
  output and only the first five rows appear), while the
  core took the aligned part from the full column length,
  shifting every diagonal when Bin was longer than min(m,n)
  -- which the fuzz always fed (min(m,n)+2 rows).  The
  spdiags override below truncates Bin to min(m,n) rows
  before delegating, in both the build and replace forms;
  the guard test pins the documented examples verbatim and
  recomputes the documented alignment over a shape grid.

Implemented: D3 (3 elements) nnz on a char array counts the
nonzero code points, so nnz('abc') is 3 and only char(0)
counts as zero; the core counted the whole string as one
element.  The same char surface leaked raw Python errors in
the two sibling queries, so nonzeros('abc') now returns the
nonzero code points as a column (length(nonzeros(A)) ==
nnz(A), the documented invariant; a char column cannot be
represented in the core, where char is a row string) and
nzmax('abc') returns numel, as for any full array.  Every
non-char form delegates to the captured original unchanged.

Invalid input raises EvalError, never a raw Python error.
No new builtin names.
"""


def register(H):
    np = H["np"]
    SparseArray = H["SparseArray"]

    import mr as _mr
    ORIG = dict(_mr.BUILTINS)
    HELP = dict(_mr.BUILTIN_HELP)
    ARITY = dict(_mr.BUILTIN_ARITY)
    CATEGORY = {}
    for title, names in _mr._HELP_CATEGORIES:
        for name in names:
            CATEGORY[name] = title

    def char_codes(v):
        """Code points of a char row, or None if not char."""
        if isinstance(v, str):
            return [ord(c) for c in v]
        return None

    def nnz(it, a):
        if len(a) == 1:
            codes = char_codes(a[0])
            if codes is not None:
                return np.array(
                    [[float(sum(1 for c in codes if c != 0))]])
        return ORIG["nnz"](it, a)

    def nonzeros(it, a):
        if len(a) == 1:
            codes = char_codes(a[0])
            if codes is not None:
                nz = [float(c) for c in codes if c != 0]
                return np.array(nz, dtype=float).reshape(-1, 1)
        return ORIG["nonzeros"](it, a)

    def nzmax(it, a):
        if len(a) == 1:
            codes = char_codes(a[0])
            if codes is not None:
                return np.array([[float(len(codes))]])
        return ORIG["nzmax"](it, a)

    def spdiags(it, a):
        a = list(a)
        if len(a) in (3, 4):
            B = a[0].full() if isinstance(a[0], SparseArray) \
                else a[0]
            if isinstance(B, np.ndarray) and B.ndim == 2:
                if len(a) == 4:
                    dims = []
                    for v in a[2:4]:
                        if isinstance(v, np.ndarray) \
                                and v.size == 1 \
                                and v.dtype != bool \
                                and not np.iscomplexobj(v):
                            dims.append(int(v.ravel()[0]))
                    shape = tuple(dims) if len(dims) == 2 else None
                elif isinstance(a[2], SparseArray) or (
                        isinstance(a[2], np.ndarray)
                        and a[2].ndim == 2):
                    shape = a[2].shape
                else:
                    shape = None
                if shape is not None and min(shape) >= 0 \
                        and B.shape[0] > min(shape):
                    # rows past min(m,n) are not referenced
                    a[0] = B[:min(shape)]
        return ORIG["spdiags"](it, a)

    def entry(name, fn, note):
        return (fn, HELP.get(name, name) + "\n" + note,
                ARITY.get(name, (-1, 1)),
                CATEGORY.get(name, "ماتریس تنک"))

    return {
        "nnz": entry(
            "nnz", nnz,
            "روی آرایهٔ char شمار کدهای ناصفر است: "
            "nnz('abc') برابر 3 است و فقط char(0) صفر شمرده "
            "می‌شود."),
        "nonzeros": entry(
            "nonzeros", nonzeros,
            "روی آرایهٔ char کدهای ناصفر را ستونی می‌دهد و "
            "length(nonzeros(A)) برابر nnz(A) است."),
        "nzmax": entry(
            "nzmax", nzmax,
            "برای آرایهٔ پر، از جمله char، برابر numel است."),
        "spdiags": entry(
            "spdiags", spdiags,
            "سطرهای Bin پس از min(m,n) خوانده نمی‌شوند؛ "
            "هم‌ترازی قطرها با شکل برمی‌گردد: در m<n قطرهای "
            "بالا از بخش بالای ستون و قطرهای پایین از بخش "
            "پایین آن گرفته می‌شوند."),
    }
