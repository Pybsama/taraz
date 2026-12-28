"""Plan-2 step 181 (Lane 1): normalize -- full MathWorks
contract, replacing the phase-578 Taraz-only form (dim argument,
'range' bounds and method types errored; arity was (-1, 2) and
the second output was an info struct, so [N,C,S] errored).

MathWorks semantics implemented (normalize page, R2023a):
- N = normalize(A): z-score (mean 0, sample std 1), vectorwise
  for a vector, per column for a matrix, along the first
  nonsingleton dimension for ND arrays.
- normalize(A, dim): any positive integer dim.
- Methods: 'zscore' ('std' default | 'robust' = median /
  unscaled MAD), 'norm' (p positive scalar, default 2, or Inf;
  divide by the p-norm along dim), 'scale' ('std' default |
  'mad' | 'first' | 'iqr' | numeric array), 'range' ([a b],
  default [0 1]; constant slice -> lower bound a), 'center'
  ('mean' default | 'median' | numeric array), 'medianiqr'
  (median / MATLAB IQR, plotting positions as in prctile).
- 'center' and 'scale' together in either order, types
  optional; numeric center/scale arrays reuse a previous
  [N,C,S] (implicit expansion against A).
- [N,C,S] (and [N,C]): C and S are arrays such that
  N = (A - C) ./ S; computed C,S have A's size with the
  operating dimension reduced to 1.  For 'range' [a b]:
  S = (max-min)/(b-a), C = min - a*S; a constant slice returns
  a with the effective C = value - a, S = 1 so the identity
  still holds.
- NaN is ignored in statistics and stays NaN.  Complex data
  works where the formula extends (zscore 'std', 'norm',
  'scale' std/first/numeric, 'center' mean/numeric); complex
  with median/MAD/IQR/range is rejected by name, never
  silently real-ified (phase 578 dropped imaginary parts).
- 'DataVariables' and 'ReplaceValues' are table-only and are
  rejected by name; table/timetable input is rejected by name.

Taraz legacy extensions kept (phase 578): 'robust' (median /
1.4826*MAD, distinct from 'zscore','robust'), 'minmax',
'maxabs', 'l1', 'l2', 'iqr' (median / NumPy-percentile IQR,
distinct from 'medianiqr'), 'mad', 'softmax' (single output
only -- it has no C,S), and 'Dim'/'Range' name-value pairs.
Deliberate breaks from phase 578, all toward MATLAB: the
second output is C (not the info struct), dim may exceed 2,
and a constant z-score slice is NaN by the documented
(x-mean)/std formula instead of zeros.

Registration: ext_compat* modules load after ext_phase* and
may override a phase builtin (mr.py _load_extensions, step
181); this module overrides phase 578's normalize.

Witness: test_compat181.py -- 10 of 12 guard tests red before
(8 errors, 2 failures); independent NumPy references from the
documented formulas inside the guard.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    CAT = "آمار و احتمال"
    NV_NAMES = ("dim", "range", "datavariables", "replacevalues")
    LEGACY = ("robust", "minmax", "maxabs", "l1", "l2", "iqr",
              "mad", "softmax")

    def err(msg):
        raise EvalError(f"normalize: {msg}")

    def numeric(arg, what):
        if text_of(arg) is not None:
            err(f"{what} عددی است، نه متن")
        if type(arg).__name__ in ("TableArray", "TimetableArray"):
            err(f"{what} جدول است؛ normalize روی جدول و "
                "timetable پشتیبانی نمی‌شود")
        try:
            return np.asarray(as_array(arg))
        except EvalError:
            raise
        except Exception:
            err(f"{what} آرایهٔ عددی است")

    def quantile_matlab(xs, p):
        # MathWorks plotting positions, as prctile in mr.py:
        # sorted element k sits at (k-0.5)/n.
        n = xs.size
        if n == 0:
            return np.nan
        if n == 1:
            return float(xs[0])
        pos = min(max(p * n - 0.5, 0.0), n - 1)
        lo = int(np.floor(pos))
        hi = min(lo + 1, n - 1)
        return float(xs[lo] + (pos - lo) * (xs[hi] - xs[lo]))

    def slice_stat(v, spec):
        """One statistic of one slice, NaN omitted.  spec is a
        name or ('norm', p)."""
        if spec == "first":
            return v[0] if v.size else np.nan
        f = v[~np.isnan(v)] if v.size else v
        if f.size == 0:
            return np.nan
        if spec == "mean":
            return np.mean(f)
        if spec == "std":
            if f.size == 1:
                return 0.0
            d = f - np.mean(f)
            return float(np.sqrt(np.sum(np.abs(d) ** 2)
                                 / (f.size - 1)))
        if spec == "median":
            return float(np.median(f.real))
        if spec in ("mad", "scaledmad"):
            med = np.median(f.real)
            mad = float(np.median(np.abs(f.real - med)))
            return mad * 1.4826 if spec == "scaledmad" else mad
        if spec == "iqr":                    # MATLAB IQR
            xs = np.sort(f.real)
            return quantile_matlab(xs, 0.75) \
                - quantile_matlab(xs, 0.25)
        if spec == "iqr_np":                 # legacy phase 578
            return float(np.percentile(f.real, 75)
                         - np.percentile(f.real, 25))
        if spec == "maxabs":
            return float(np.max(np.abs(f)))
        if isinstance(spec, tuple) and spec[0] == "norm":
            p = spec[1]
            mag = np.abs(f)
            top = float(np.max(mag))
            if top == 0 or not np.isfinite(top):
                return top
            if np.isinf(p):
                return top
            return float(top * np.sum((mag / top) ** p)
                         ** (1.0 / p))
        err(f"مشخصهٔ داخلی {spec!r} شناخته نیست")

    def parse_dim(arg):
        arr = numeric(arg, "dim")
        if arr.size != 1 or np.iscomplexobj(arr):
            err("dim اسکالر صحیح مثبت است")
        d = float(arr.ravel()[0])
        if not np.isfinite(d) or d != int(d) or d < 1:
            err("dim اسکالر صحیح مثبت است")
        return int(d)

    def parse_bounds(arg):
        arr = numeric(arg, "بازهٔ 'range'")
        if np.iscomplexobj(arr):
            err("بازهٔ 'range' حقیقی است")
        vals = np.asarray(arr, dtype=float).ravel()
        if vals.size != 2 or not np.all(np.isfinite(vals)) \
                or vals[1] <= vals[0]:
            err("'range' بازهٔ [a b] متناهی با a<b می‌خواهد")
        return float(vals[0]), float(vals[1])

    def normalize(it, a):
        if not a:
            err("[N, C, S] = normalize(A, dim, 'range', [0 1])")
        if type(a[0]).__name__ in ("TableArray",
                                   "TimetableArray"):
            err("جدول و timetable پشتیبانی نمی‌شود؛ ستون عددی "
                "را جدا بده ('DataVariables' مال جدول است)")
        A = numeric(a[0], "A")
        if A.dtype.kind not in "biufc":
            err("A آرایهٔ عددی است")
        A = A.astype(complex if np.iscomplexobj(A) else float)
        if A.ndim < 2:
            A = A.reshape(1, -1)
        rest = list(a[1:])
        i = 0
        dim = None
        # optional positional dim: a numeric scalar first
        if i < len(rest) and text_of(rest[i]) is None:
            dim = parse_dim(rest[i])
            i += 1

        # method specification -> center_spec / scale_spec /
        # special.  A spec is a stat name, ('norm', p),
        # ('array', arr) for user center/scale, or None for
        # the identity (center 0 / scale 1).
        center_spec, scale_spec, special = "mean", "std", None
        method_name = "zscore"
        if i < len(rest):
            text = text_of(rest[i])
            if text is None:
                err("پس از dim روش متنی می‌آید: 'zscore' و "
                    "'norm' و 'scale' و 'range' و 'center' و "
                    "'medianiqr'")
            m = text.strip().lower()
            if m in ("dim", "datavariables", "replacevalues"):
                pass                     # default zscore + pairs
                # ('range' here is the method, not the legacy
                # name-value pair, which only follows a method)
            elif m in ("center", "scale"):
                specs = {}
                while i < len(rest):
                    t = text_of(rest[i])
                    if t is None or t.strip().lower() \
                            not in ("center", "scale"):
                        break
                    kind = t.strip().lower()
                    if kind in specs:
                        err(f"'{kind}' دوبار آمده است")
                    i += 1
                    spec = "mean" if kind == "center" else "std"
                    if i < len(rest):
                        nt = text_of(rest[i])
                        if nt is None:
                            spec = ("array",
                                    numeric(rest[i],
                                            f"'{kind}'"))
                            i += 1
                        elif nt.strip().lower() not in \
                                ("center", "scale") + NV_NAMES:
                            spec = nt.strip().lower()
                            i += 1
                    specs[kind] = spec
                method_name = "+".join(sorted(specs))
                center_spec = specs.get("center")
                scale_spec = specs.get("scale")
                if isinstance(center_spec, str) and \
                        center_spec not in ("mean", "median"):
                    err("نوع 'center' یکی از 'mean' و 'median' "
                        "یا آرایهٔ عددی است")
                if isinstance(scale_spec, str) and \
                        scale_spec not in ("std", "mad",
                                           "first", "iqr"):
                    err("نوع 'scale' یکی از 'std' و 'mad' و "
                        "'first' و 'iqr' یا آرایهٔ عددی است")
            elif m == "zscore":
                i += 1
                ztype = "std"
                if i < len(rest) and text_of(rest[i]) is not None \
                        and text_of(rest[i]).strip().lower() \
                        not in NV_NAMES:
                    ztype = text_of(rest[i]).strip().lower()
                    i += 1
                if ztype == "std":
                    center_spec, scale_spec = "mean", "std"
                elif ztype == "robust":
                    center_spec, scale_spec = "median", "mad"
                else:
                    err("نوع 'zscore' یکی از 'std' و 'robust' است")
            elif m == "norm":
                method_name = "norm"
                i += 1
                p = 2.0
                if i < len(rest) and text_of(rest[i]) is None:
                    arr = numeric(rest[i], "توان 'norm'")
                    if arr.size != 1 or np.iscomplexobj(arr):
                        err("'norm' توان اسکالر مثبت یا Inf "
                            "می‌خواهد")
                    p = float(arr.ravel()[0])
                    i += 1
                if np.isnan(p) or p <= 0:
                    err("'norm' توان اسکالر مثبت یا Inf می‌خواهد")
                center_spec, scale_spec = None, ("norm", p)
            elif m in ("range", "minmax"):
                method_name = "range"
                i += 1
                bounds = (0.0, 1.0)
                if i < len(rest) and text_of(rest[i]) is None:
                    bounds = parse_bounds(rest[i])
                    i += 1
                special = ("range", bounds)
                center_spec = scale_spec = None
            elif m == "medianiqr":
                method_name = "medianiqr"
                i += 1
                center_spec, scale_spec = "median", "iqr"
            elif m in LEGACY:
                method_name = m
                i += 1
                if m == "robust":
                    center_spec, scale_spec = "median", \
                        "scaledmad"
                elif m == "maxabs":
                    center_spec, scale_spec = None, "maxabs"
                elif m == "l1":
                    center_spec, scale_spec = None, ("norm", 1.0)
                elif m == "l2":
                    center_spec, scale_spec = None, ("norm", 2.0)
                elif m == "iqr":
                    center_spec, scale_spec = "median", "iqr_np"
                elif m == "mad":
                    center_spec, scale_spec = "median", "mad"
                elif m == "softmax":
                    special = ("softmax", None)
                    center_spec = scale_spec = None
            else:
                err(f"روش {text!r} شناخته نیست؛ 'zscore' و "
                    "'norm' و 'scale' و 'range' و 'center' و "
                    "'medianiqr'")

        # legacy name-value pairs; table-only names rejected
        legacy_range = None
        while i < len(rest):
            text = text_of(rest[i])
            if text is None:
                err("ورودی اضافی؛ پس از روش فقط جفت نام-مقدار "
                    "می‌آید")
            key = text.strip().lower()
            if key in ("datavariables", "replacevalues"):
                err(f"'{text.strip()}' مال جدول و timetable "
                    "است و اینجا پشتیبانی نمی‌شود")
            if key not in ("dim", "range"):
                err(f"گزینهٔ {text!r} شناخته نیست")
            if i + 1 >= len(rest):
                err(f"'{text.strip()}' مقدار می‌خواهد")
            value = rest[i + 1]
            i += 2
            if key == "dim":
                if dim is not None:
                    err("dim دوبار داده شده است")
                dim = parse_dim(value)
            else:
                if special is None or special[0] != "range":
                    err("'Range' فقط با روش 'range' می‌آید")
                if legacy_range is not None:
                    err("'Range' دوبار آمده است")
                legacy_range = parse_bounds(value)
        if legacy_range is not None:
            special = ("range", legacy_range)

        if dim is None:
            dim = next((j + 1 for j, n in enumerate(A.shape)
                        if n > 1), 1)
        axis = dim - 1
        padded_shape = A.shape + (1,) * max(0, dim - A.ndim)
        work = A.reshape(padded_shape)
        moved = np.moveaxis(work, axis, 0)
        n = moved.shape[0]
        m_slices = 1
        for _s in moved.shape[1:]:
            m_slices *= _s
        rows = moved.reshape(n, m_slices)
        slice_shape = list(padded_shape)
        slice_shape[axis] = 1

        complex_data = np.iscomplexobj(A)
        median_based = center_spec == "median" or scale_spec \
            in ("mad", "scaledmad", "iqr", "iqr_np")
        if complex_data and (median_based or special is not None):
            err(f"روش '{method_name}' برای دادهٔ مختلط "
                "پشتیبانی نمی‌شود؛ 'zscore' یا 'norm' بده")

        requested = it._nout_stack[-1] \
            if getattr(it, "_nout_stack", None) else 1
        if special is not None and special[0] == "softmax" \
                and requested > 1:
            err("'softmax' مرکز و مقیاس C و S ندارد؛ یک خروجی "
                "بگیر")

        def user_array(spec, what):
            """User center/scale array broadcast against A
            (MATLAB implicit expansion: leading dims align)."""
            arr = np.asarray(spec[1])
            if arr.dtype.kind not in "biufc":
                err(f"'{what}' آرایهٔ عددی است")
            arr = arr.astype(complex if np.iscomplexobj(arr)
                             else float)
            given = arr
            while arr.ndim > A.ndim and arr.shape[-1] == 1:
                arr = arr.reshape(arr.shape[:-1])
            if arr.ndim < A.ndim:
                arr = arr.reshape(arr.shape
                                  + (1,) * (A.ndim - arr.ndim))
            try:
                full = np.broadcast_to(arr, A.shape)
            except ValueError:
                err(f"'{what}' با اندازهٔ A سازگار نیست")
            return np.array(full), given

        def computed(spec, identity):
            """(values-for-N broadcast against A, C/S output)
            for one side: identity, user array, or per-slice
            statistic."""
            if spec is None:
                return identity, np.array([[identity]],
                                          dtype=float)
            if isinstance(spec, tuple) and spec[0] == "array":
                return user_array(spec, "center/scale")
            vals = [slice_stat(rows[:, j], spec)
                    for j in range(rows.shape[1])]
            dtype = complex if any(isinstance(v, complex)
                                   for v in vals) else float
            out = np.array(vals, dtype=dtype) \
                .reshape(slice_shape)
            for_n = out.reshape(A.shape) if dim > A.ndim else out
            return for_n, out

        if special is not None and special[0] == "softmax":
            Y = np.full(rows.shape, np.nan)
            for j in range(rows.shape[1]):
                v = rows[:, j].real
                f = v[np.isfinite(v)]
                if f.size:
                    e = np.exp(v - f.max())
                    Y[:, j] = e / np.nansum(e)
            N = np.moveaxis(Y.reshape(moved.shape), 0, axis) \
                .reshape(A.shape)
            return N
        if special is not None and special[0] == "range":
            lo_b, hi_b = special[1]
            centers, scales = [], []
            for j in range(rows.shape[1]):
                v = rows[:, j].real
                f = v[~np.isnan(v)]
                if f.size == 0:
                    centers.append(np.nan)
                    scales.append(np.nan)
                    continue
                lo, hi = float(f.min()), float(f.max())
                if hi == lo:
                    # constant -> lower bound; effective C,S
                    # keep N = (A - C) ./ S exact
                    centers.append(lo - lo_b)
                    scales.append(1.0)
                else:
                    s = (hi - lo) / (hi_b - lo_b)
                    centers.append(lo - lo_b * s)
                    scales.append(s)
            C = np.array(centers, dtype=float) \
                .reshape(slice_shape)
            S = np.array(scales, dtype=float) \
                .reshape(slice_shape)
            c_n = C.reshape(A.shape) if dim > A.ndim else C
            s_n = S.reshape(A.shape) if dim > A.ndim else S
            with np.errstate(all="ignore"):
                N = (A - c_n) / s_n
            return H["multi_out"](it, [N, C, S])

        c_n, C = computed(center_spec, 0.0)
        s_n, S = computed(scale_spec, 1.0)
        with np.errstate(all="ignore"):
            N = (A - c_n) / s_n
        return H["multi_out"](it, [np.asarray(N), C, S])

    return {"normalize": (
        normalize,
        "[N, C, S] = normalize(A, dim, 'range', [0 1])\n"
        "نرمال‌سازی متلبی: پیش‌فرض zscore (میانگین صفر و "
        "انحراف معیار یک) در راستای نخستین بُعد ناتک‌عنصری یا "
        "dim داده‌شده؛ روش‌ها 'zscore' با نوع 'std' یا "
        "'robust'، 'norm' با توان مثبت یا Inf، 'scale' با "
        "'std' و 'mad' و 'first' و 'iqr' یا آرایه، 'range' "
        "به بازهٔ [a b]، 'center' با 'mean' و 'median' یا "
        "آرایه، 'medianiqr' و ترکیب 'center' و 'scale'. "
        "C و S چنان‌اند که N = (A - C) ./ S و برای دادهٔ تازه "
        "با 'center' و C و 'scale' و S بازبه‌کار می‌روند. NaN "
        "در آمار نادیده گرفته و خودش NaN می‌ماند؛ "
        "'DataVariables' مال جدول است و رد می‌شود.\n"
        "مثال: [N, C, S] = normalize([1; 2; 3])",
        (-1, 3), CAT)}
