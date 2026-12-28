"""Plan-2 step 262 (Lane 2): SPARSE family differential fuzz.

Inventory: 55 sparse-family names checked, 49 registered;
6 missing (etreeplot, gplot, symbfact, treelayout, treeplot,
unmesh).  fuzz262_scratch.py (seeds 262262/2718/42) fuzzes
sparse/full/spdiags/speye/nnz/nonzeros/find/spones/spfun/
issparse, sparse+dense arithmetic and sparse A\\b against
scipy.sparse, numpy dense arithmetic and MathWorks contracts.
Before this module:
2,677 mismatches / 13,080 cases, every one in classes
D1-D13 below.  After: 2,668/13,080 (symbfact, treelayout
and unmesh now registered).  Exact (0 mismatches) include
sparse(A)/full/issparse roundtrips, nnz/nonzeros column-major
order, find linear and [i,j] forms, spones, spfun, spdiags
extract/build/replace alignment for distinct in-range offsets,
speye(m,n), triplet duplicate summation (logical any, double
sum, explicit zeros dropped), nzmax allocation, arithmetic
values and storage propagation for +,-,.*,./,.^,*,comparisons,
&,| in sparse/sparse, sparse/dense, dense/sparse and scalar
forms, and A\\b values for square/overdetermined systems and
basic solutions for underdetermined ones (sparse b gives
sparse x, dense b dense x).  An ext_fuzz module cannot
override an existing name (loader raises; only ext_compat*
may), so D1-D12 are catalogued for the coordinator; the
missing-name subset with an exact contract is fixed here
(symbfact, treelayout, unmesh).

Defect classes (minimal repro, expected, actual):
D1. sparse scalar i or j does not expand (259 cases;
    scalar v expands except against empty i/j): sparse(1,[1 2],[3 4])
    and sparse([1 2],1,[3 4]) error "count of i,j,v must be
    one"; MathWorks: v and/or one of i,j may be scalar.
D2. find(X,0) errors (780/780): find(sparse([0 2;3 0]),0)
    errors "n must be positive"; MathWorks returns an empty
    0-by-1 index vector.
D3. spdiags duplicate offsets in build leak a raw scipy
    error (90/90): spdiags([1 2;3 4],[0 0],2,2) raises
    ValueError "offset array contains duplicate values"
    (not an EvalError); the two columns should sum onto the
    diagonal (extract with duplicate d works).  Duplicate
    offsets in replace form take the same path.
D4. spdiags logical Bin crashes (90/90):
    spdiags([true;false],0,2,2) raises TypeError "can't get
    common type for non-numeric array"; expected sparse
    logical diag(true,false).  Extract from a logical matrix
    works and stays logical.
D5. spdiags out-of-range offset build leaks raw scipy
    ValueError (90/90): spdiags([1;1],5,2,2) raises
    "Offset 5 out of bounds"; an offset with no diagonal in
    an m-by-n matrix should contribute nothing (extract form
    already returns zero columns for it).
D6. speye documented forms missing (694/720): speye([2 3])
    errors "expected scalar", speye() errors (MathWorks:
    sparse scalar 1), speye(-2)/speye(2,-3) error (negative
    treated as 0), speye(2,'logical') errors (typename form,
    R2025a).  speye(m,n) itself is exact.
D7. sparse(m,n,typename) crashes with raw AttributeError
    (3/3) and negative sizes error (6/6):
    sparse(2,3,'logical') -> "'str' object has no attribute
    'ravel'"; sparse(-1,3) errors instead of 0-by-3.
D8. xor storage: xor(sparse logical, sparse logical) and
    xor(sparse, dense) return full (6/6); & and | in the
    same forms correctly stay sparse, and xor is
    structurally sparse in the same way.
D9. Sparse A\\b on a singular square matrix silently returns
    the least-squares/min-norm answer (6/6) and the empty
    system crashes raw (3/3): sparse([1 1;1 1])\\[1;2] =
    [0.75;0.75] and sparse([1 0;0 0])\\[1;1] = [1;0] with no
    singularity signal; MathWorks square mldivide warns
    "singular to working precision" and returns Inf/NaN
    entries.  sparse(zeros(0,0))\\zeros(0,1) raises a raw
    ValueError from a max reduction.  Rectangular and
    nonsingular square solves are exact.
D10. bandwidth forms broken (360/360): [lower,upper] =
    bandwidth(A) errors "bandwidth has 1 output, 2 asked"
    although its own help text promises [lower, upper], and
    bandwidth(A,'lower')/('upper') error "one input".
    Single-output bandwidth(A) returns max(lower,upper).
D11. Six documented sparse names undefined (18/18 probes):
    etreeplot, gplot, symbfact, treelayout, treeplot,
    unmesh.  FIXED HERE (3): symbfact (symbolic Cholesky/
    QR column counts, elimination-tree height/parent/
    postorder and factor pattern by the elimination game),
    treelayout (unit-square layout, height, separator size),
    unmesh (edge matrix to sparse Laplacian + sorted vertex
    coordinates, MathWorks square example exact).  The
    three plot names stay catalogued (display).
D12. Unary/columnwise storage propagation drops sparsity
    (27/27): sort, cumsum, diff, isnan, double, mean, prod,
    any, all on a sparse matrix all return full; the
    general MathWorks rule is that unary matrix-to-matrix
    and columnwise functions preserve storage (sum/max/min/
    diag already do).  Values are correct.
D13. find [i,j,v] on a complex matrix discards imaginary
    parts (245/780 ijv cases, every complex case with a
    nonzero imaginary part): [i,j,v] =
    find(sparse([1+2i 0;0 3-1i])) gives v = [1;3] instead
    of [1+2i;3-1i], with a ComplexWarning.  Linear find and
    [i,j] are exact.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    multi_out = H["multi_out"]
    SparseArray = H["SparseArray"]

    def dense(name, v):
        if isinstance(v, SparseArray):
            return v.full()
        if H["text_of"](v) is not None:
            raise EvalError(f"{name}: ورودی عددی می‌خواهد، نه رشته")
        try:
            A = H["as_array"](v)
        except EvalError:
            raise EvalError(f"{name}: ورودی عددی می‌خواهد") from None
        A = np.asarray(A)
        if A.ndim > 2:
            raise EvalError(f"{name}: ماتریس دوبعدی می‌خواهد")
        return A

    def num(x):
        return np.array([[float(x)]])

    # ---------------------------------------------------------- symbfact
    def filled_pattern(pat):
        """Elimination game on a symmetric boolean pattern with
        diagonal forced: returns (L pattern rows per column,
        parent, postorder, height)."""
        n = pat.shape[0]
        adj = [set(np.flatnonzero(pat[i]).tolist()) | {i}
               for i in range(n)]
        cols = []
        for j in range(n):
            higher = sorted(i for i in adj[j] if i >= j)
            cols.append(higher)
            nbrs = [i for i in higher if i > j]
            for i in nbrs:
                adj[i] |= set(nbrs)
                adj[i].discard(j)
            adj[j] = set()
        parent = [0] * n
        for j in range(n):
            higher = [i for i in cols[j] if i > j]
            parent[j] = higher[0] + 1 if higher else 0
        children = [[] for _ in range(n)]
        roots = []
        for j, p in enumerate(parent):
            if p:
                children[p - 1].append(j)
            else:
                roots.append(j)
        post = []
        depth = [0] * n

        def walk(j, d):
            depth[j] = d
            for c in children[j]:
                walk(c, d + 1)
            post.append(j + 1)

        for r in roots:
            walk(r, 1)
        height = max(depth) if n else 0
        return cols, parent, post, height

    def symbfact(it, a):
        if not 1 <= len(a) <= 3:
            raise EvalError(
                "symbfact: [count,h,parent,post,R] = "
                "symbfact(A, typ, mode)")
        A = dense("symbfact", a[0])
        typ = "sym"
        if len(a) >= 2:
            typ = H["text_of"](a[1])
            if typ is None or typ.strip().lower() not in (
                    "sym", "col", "row"):
                raise EvalError(
                    "symbfact: typ یکی از 'sym' و 'col' و 'row' است")
            typ = typ.strip().lower()
        mode = "lower"
        if len(a) == 3:
            mode = H["text_of"](a[2])
            if mode is None or mode.strip().lower() not in (
                    "lower", "upper"):
                raise EvalError(
                    "symbfact: mode یکی از 'lower' و 'upper' است")
            mode = mode.strip().lower()
        pat = A != 0
        if typ == "sym":
            if A.shape[0] != A.shape[1]:
                raise EvalError("symbfact: در حالت 'sym' ماتریس مربعی است")
            gram = pat | pat.T
        elif typ == "col":
            gram = (pat.T.astype(float) @ pat.astype(float)) > 0
        else:
            gram = (pat.astype(float) @ pat.T.astype(float)) > 0
        cols, parent, post, height = filled_pattern(gram)
        n = gram.shape[0]
        count = np.array([len(c) for c in cols],
                         dtype=float).reshape(1, -1)
        # factor pattern R (upper) / L (lower, sym mode only)
        F = np.zeros((n, n), bool)
        for j, rows in enumerate(cols):
            for i in rows:
                F[i, j] = True
        if typ == "sym" and mode == "upper":
            F = F.T
        elif typ != "sym":
            F = F.T  # R is upper triangular
        return multi_out(it, [
            count, num(height),
            np.array(parent, dtype=float).reshape(1, -1),
            np.array(post, dtype=float).reshape(1, -1),
            SparseArray(F)])

    # ---------------------------------------------------------- treelayout
    def treelayout(it, a):
        if not 1 <= len(a) <= 2:
            raise EvalError(
                "treelayout: [x,y,h,s] = treelayout(parent, post)")
        parent = np.asarray(dense("treelayout", a[0]), float).ravel()
        n = parent.size
        if np.any(parent != np.floor(parent)) or np.any(parent < 0) \
                or np.any(parent > n):
            raise EvalError("treelayout: parent بردار اشاره‌گر معتبر است")
        parent = parent.astype(int)
        children = [[] for _ in range(n)]
        roots = []
        for j, p in enumerate(parent):
            if p == 0:
                roots.append(j)
            elif p - 1 == j:
                raise EvalError("treelayout: گره پدر خودش نمی‌شود")
            else:
                children[p - 1].append(j)
        # postorder (given or computed, children in index order)
        if len(a) == 2:
            post = np.asarray(dense("treelayout", a[1]),
                              float).ravel().astype(int) - 1
            if sorted(post.tolist()) != list(range(n)):
                raise EvalError("treelayout: post جایگشت گره‌هاست")
        else:
            post = []

            def walk(j):
                for c in children[j]:
                    walk(c)
                post.append(j)

            for r in roots:
                walk(r)
            if len(post) != n:
                raise EvalError("treelayout: درخت چرخه دارد")
            post = np.array(post)
        depth = np.zeros(n, int)
        for j in post[::-1]:
            for c in children[j]:
                depth[c] = depth[j] + 1
        height = int(depth.max()) + 1 if n else 0
        # leaves equally spaced in postorder; internal node x is
        # the mean of its children; scale into the unit square
        x = np.zeros(n)
        leaf = 0
        for j in post:
            if not children[j]:
                x[j] = leaf
                leaf += 1
            else:
                x[j] = np.mean([x[c] for c in children[j]])
        if leaf > 1:
            x = x / (leaf - 1)
        elif n:
            x[:] = 0.5
        if height > 1:
            y = 1.0 - depth / (height - 1)
        else:
            y = np.ones(n)
        return multi_out(it, [
            x.reshape(1, -1), y.reshape(1, -1),
            num(height), num(len(roots))])

    # ---------------------------------------------------------- unmesh
    def unmesh(it, a):
        if len(a) != 1:
            raise EvalError("unmesh: [L,XY] = unmesh(E)")
        E = np.asarray(dense("unmesh", a[0]), float)
        if E.ndim != 2 or E.shape[1] != 4:
            raise EvalError("unmesh: E ماتریس لبهٔ m در 4 است")
        ends = np.vstack([E[:, :2], E[:, 2:]])
        XY = np.unique(ends, axis=0)
        index = {tuple(p): k for k, p in enumerate(XY)}
        nv = len(XY)
        L = np.zeros((nv, nv))
        for row in E:
            u = index[tuple(row[:2])]
            v = index[tuple(row[2:])]
            if u == v:
                continue
            L[u, u] += 1
            L[v, v] += 1
            L[u, v] -= 1
            L[v, u] -= 1
        return multi_out(it, [SparseArray(L), XY])

    cat = "ماتریس تنک"
    return {
        "symbfact": (symbfact,
                     "[count,h,parent,post,R] = symbfact(A, typ, mode)\n"
                     "تحلیل نمادین تجزیه: count شمار ناصفرهای هر "
                     "ستون عامل (شامل قطر)، h بلندی درخت حذف، "
                     "parent و post درخت حذف و R الگوی تنک عامل. "
                     "typ برابر 'sym' پیش‌فرض (Cholesky ماتریس "
                     "مربعی متقارن) یا 'col' (QR ستونی) یا 'row'؛ "
                     "mode در حالت sym برابر 'lower' یا 'upper'.\n"
                     "مثال: c = symbfact(sparse([2 1; 1 2]))",
                     (-1, 5), cat),
        "treelayout": (treelayout,
                       "[x,y,h,s] = treelayout(parent, post)\n"
                       "چیدمان درخت یا جنگل در مربع واحد: parent "
                       "بردار اشاره‌گر پدر با 0 برای ریشه و post "
                       "جایگشت پس‌ترتیب اختیاری؛ برگ‌ها به فاصلهٔ "
                       "برابر و هر گره میانگین فرزندانش است، ریشه "
                       "بالاست (y=1). h بلندی درخت و s شمار "
                       "ریشه‌های جداکنندهٔ سطح بالاست.\n"
                       "مثال: [x,y] = treelayout([0 1 1])",
                       (-1, 4), cat),
        "unmesh": (unmesh,
                   "[L,XY] = unmesh(E)\n"
                   "ماتریس لبهٔ m در 4 (هر سطر [x1 y1 x2 y2]) به "
                   "لاپلاسین تنک گراف L و مختصات رأس‌ها XY: "
                   "رأس‌ها یکتا و مرتب‌اند و L قطر درجه و "
                   "بیرون قطر منفی شمار لبه‌هاست.\n"
                   "مثال: [L,XY] = unmesh([0 0 1 0; 1 0 1 1])",
                   (1, 2), cat),
    }
