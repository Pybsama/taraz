"""Plan-2 step 178 (Lane 2): del2 -- discrete Laplacian.
The name was absent from Taraz entirely (every documented call
died with "undefined function"), beside gradient/trapz/cumtrapz.
Semantics follow the MathWorks contract (del2 page read
2026-12-24):

- L = del2(U): U a vector, matrix or N-D array; L the same size.
  del2 is (sum of the second derivatives over the dimensions)
  divided by 2*ndims, with a vector counting as two-dimensional
  (divisor 4): for a vector 4*del2(U) approximates U'', for a
  matrix 4*del2(U) approximates Uxx+Uyy, for a 3-D array
  6*del2(U) approximates Uxx+Uyy+Uzz.  Anchored by the
  MathWorks example p = [1 3 6 10 16 18 29],
  4*del2(p) = [1 1 1 2 -4 9 22], and by U = x.^2+y.^2 giving
  del2(U) = 1 at every point.
- L = del2(U, h): scalar uniform spacing h in all dimensions.
  L = del2(U, hx, hy, ..., hN): one spacing per dimension --
  hx for the columns (dim 2), hy for the rows (dim 1), then
  dim 3, 4, ... -- each a scalar step or a coordinate vector
  whose length matches that dimension.  A vector U takes a
  single spacing (scalar or coordinate vector), as in the
  MathWorks cosine example L = 4*del2(U, x).
- Interior second derivative on a nonuniform grid is the
  3-point formula 2*(hL*U(i+1) - (hL+hR)*U(i) + hR*U(i-1)) /
  (hL*hR*(hL+hR)); edge values come from linearly extrapolating
  the interior second differences (MathWorks Algorithms).
  Complex and logical U are supported (logical as double);
  NaN/Inf propagate.

Deliberate decisions where MathWorks is silent: at least 3
points are needed along every summed dimension (Octave's rule),
so del2 of a scalar, an empty array, a 2-vector or a 2xN matrix
is a deliberate error; a singleton dimension of an N-D array
contributes 0 and does not error; edge extrapolation is linear
in the coordinate (uniform grids reduce to 2*L(2)-L(3)), and a
3-point axis takes its single interior value at both edges;
spacing must be real, finite and nonzero and coordinates
distinct (repeated coordinates error, decreasing ones work).

Witness: fuzz_178.py, seeded differential fuzz of the whole
gradient/del2/trapz/cumtrapz family against the MathWorks
contract implemented independently in the harness: 861/1647
mismatches before (462 of them del2 undefined), del2 classes
0 after; the remaining mismatches are core mr.py defects
reported to the coordinator (gradient nonuniform interior,
gradient N-D/empty, trapz scalar spacing, trapz dim>ndims and
N-D shape), which an ext module cannot override.
Guard: test_fuzz_178.py.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]

    def err(msg):
        raise EvalError(f"del2: {msg}")

    def numeric(v, what):
        if text_of(v) is not None or type(v) is not np.ndarray:
            err(f"{what} آرایهٔ عددی است")
        return v

    def spacing(v, count, what):
        """Scalar step or coordinate vector -> coordinate vector."""
        mat = numeric(v, what)
        if np.iscomplexobj(mat):
            err(f"{what} باید حقیقی باشد")
        if mat.size == 1:
            h = float(mat.ravel()[0])
            if h == 0 or not np.isfinite(h):
                err(f"گام {what} صفر یا نامتناهی نمی‌شود")
            return np.arange(count, dtype=float) * h
        if min(mat.shape) != 1 or mat.size != count:
            err(f"بردار مختصات {what} باید {count} عنصر داشته "
                f"باشد (این یکی {mat.size} دارد)")
        coords = mat.ravel().astype(float)
        if not np.all(np.isfinite(coords)) \
                or np.any(np.diff(coords) == 0):
            err(f"مختصات {what} باید متناهی و بی‌تکرار باشد")
        return coords

    def second_axis(F, x, axis):
        n = F.shape[axis]
        G = np.zeros_like(F)
        sl = lambda a, b: tuple(
            slice(a, b) if i == axis else slice(None)
            for i in range(F.ndim))
        hL = x[1:-1] - x[:-2]
        hR = x[2:] - x[1:-1]
        sh = [1] * F.ndim
        sh[axis] = n - 2
        with np.errstate(all="ignore"):
            G[sl(1, n - 1)] = (
                2.0 * (hL.reshape(sh) * F[sl(2, n)]
                       - (hL + hR).reshape(sh) * F[sl(1, n - 1)]
                       + hR.reshape(sh) * F[sl(0, n - 2)])
                / (hL * hR * (hL + hR)).reshape(sh))
            if n == 3:
                G[sl(0, 1)] = G[sl(1, 2)]
                G[sl(2, 3)] = G[sl(1, 2)]
            else:
                G[sl(0, 1)] = (G[sl(1, 2)]
                               + (G[sl(1, 2)] - G[sl(2, 3)])
                               * ((x[0] - x[1]) / (x[1] - x[2])))
                G[sl(n - 1, n)] = (
                    G[sl(n - 2, n - 1)]
                    + (G[sl(n - 2, n - 1)] - G[sl(n - 3, n - 2)])
                    * ((x[-1] - x[-2]) / (x[-2] - x[-3])))
        return G

    def del2(it, a):
        if not a:
            err("L = del2(U) یا del2(U, h) یا "
                "del2(U, hx, hy, ...)")
        U = numeric(a[0], "U")
        if U.size == 0:
            err("U ناتهی است و هر بعدِ جمع‌شونده دست‌کم ۳ نقطه "
                "می‌خواهد")
        # summed dimensions: all of them, except that a vector
        # sums only along its length; singleton dims contribute 0
        if U.ndim == 2 and min(U.shape) == 1:
            axes = [0] if U.shape[1] == 1 else [1]
            nd = 2
        else:
            axes = list(range(U.ndim))
            nd = max(2, U.ndim)
        for axis in axes:
            if U.shape[axis] == 2 or (U.shape[axis] == 1
                                      and len(axes) == 1):
                err("هر بعدِ جمع‌شونده دست‌کم ۳ نقطه می‌خواهد")
        rest = a[1:]
        # coordinate vector per array dimension
        coords = [np.arange(s, dtype=float) for s in U.shape]
        if len(rest) == 1:
            only = numeric(rest[0], "h")
            if only.size == 1:
                for axis in axes:
                    coords[axis] = spacing(
                        rest[0], U.shape[axis], "h")
            elif len(axes) == 1:
                axis = axes[0]
                coords[axis] = spacing(
                    rest[0], U.shape[axis], "بردار")
            else:
                err("برای ماتریس یا آرایهٔ چندبعدی، گام هر بعد "
                    "جدا داده می‌شود: del2(U, hx, hy, ...)")
        elif rest:
            if len(rest) != nd:
                err(f"شمار گام‌ها ({len(rest)}) با شمار بعدهای "
                    f"U ({nd}) یکی نیست")
            # hx -> dim 2, hy -> dim 1, then dim 3, 4, ...
            order = [1, 0] + list(range(2, nd))
            names = ["x", "y"] + [str(i + 1) for i in range(2, nd)]
            for arg, axis, name in zip(rest, order, names):
                coords[axis] = spacing(arg, U.shape[axis], name)
        F = U.astype(complex if np.iscomplexobj(U) else float)
        total = np.zeros_like(F)
        for axis in axes:
            if U.shape[axis] == 1:
                continue
            total = total + second_axis(F, coords[axis], axis)
        return total / (2.0 * nd)

    return {
        "del2": (del2,
                 "L = del2(U)  یا  L = del2(U, h)  یا  "
                 "L = del2(U, hx, hy, ...)\n"
                 "لاپلاسین گسستهٔ U را برمی‌گرداند؛ هم‌اندازهٔ "
                 "خود U. برای بردار 4*del2(U) تقریب مشتق دوم "
                 "است و برای ماتریس تقریب Uxx+Uyy. h گام "
                 "یکنواخت اسکالر است و hx و hy گام یا بردار "
                 "مختصات هر بعدند (hx برای ستون‌ها، hy برای "
                 "سطرها). مقدارهای لبه از برون‌یابی خطی "
                 "تفاضل‌های دوم درونی می‌آیند و هر بعد "
                 "دست‌کم ۳ نقطه می‌خواهد.\n"
                 "مثال: L = 4*del2([1 3 6 10 16 18 29])",
                 (-1, 1), "حساب عددی"),
    }
