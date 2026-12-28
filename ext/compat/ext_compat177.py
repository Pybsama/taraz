"""Plan-2 step 177 (Lane 1): movfun -- apply a function handle
to a sliding window.  movfun was undefined in Taraz while every
mov* sibling (movmean/movsum/movprod/movmedian/movmin/movmax/
movstd/movvar/movmad) existed, so a documented MATLAB script
with a custom moving statistic failed at the first call.
Semantics follow the MathWorks movfun contract, in the scope
implemented here:

- B = movfun(func, A, k): func applied to a sliding window of
  length k along the first nonsingleton dimension of A; func
  must return a scalar per window.  Odd k centres on the
  current element, even k on the current and previous (the
  same centring as movmean).
- B = movfun(func, A, [kb kf]): window reaches kb elements
  backward and kf forward.
- B = movfun(func, A, k, dim): operate along dim.
- 'Endpoints': 'shrink' (default), 'discard' (full windows
  only, output shortened along dim), 'fill' (pad with NaN),
  or a numeric scalar fill value.
- 'includenan' (default): NaNs stay in the window passed to
  func.  'omitnan': NaNs are removed before func is applied.
- 'SamplePoints' is documented in MATLAB but out of scope
  here; it is rejected by name rather than silently misread,
  the same decision the mov* siblings already made.

Deliberate decisions where MathWorks is silent: the window
keeps the orientation of the slice of A it came from (row
window for a row vector, column window along dim=1); with
'omitnan' an all-NaN window calls func on an empty vector, so
@mean yields NaN and @sum yields 0, matching movmean/movsum;
a nonscalar or non-numeric func result is an error; logical
results stay logical, numeric results are double (complex if
any window result is complex); sparse A is read dense, as the
mov* siblings do.

Witness: test_compat177.py -- 12 of 14 guard tests errored
with "movfun undefined" before this module (the error-contract
and sibling-sanity tests passed trivially); independent
NumPy sliding-window reference and movmean/movsum cross-checks
inside the guard.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    scalar = H["scalar"]

    def err(msg):
        raise EvalError(f"movfun: {msg}")

    def window_of(arg):
        """(kb, kf) from a scalar k or a [kb kf] pair, exactly
        the mov* siblings' rule."""
        if text_of(arg) is not None or type(arg) is not np.ndarray:
            err("پنجره k عدد صحیح مثبت یا [kb kf] است")
        vals = np.asarray(as_array(arg), dtype=float).ravel()
        if vals.size == 1:
            k = vals[0]
            if not np.isfinite(k) or k != int(k) or k < 1:
                err("پنجره k عدد صحیح مثبت می‌خواهد")
            kb = int(k) // 2
            return kb, int(k) - 1 - kb
        if vals.size == 2:
            if not np.all(np.isfinite(vals)) \
                    or np.any(vals != np.floor(vals)) \
                    or np.any(vals < 0):
                err("[kb kf] دو عدد صحیح نامنفی می‌خواهد")
            return int(vals[0]), int(vals[1])
        err("پنجره k عدد صحیح مثبت یا [kb kf] است")

    def movfun(it, a):
        if len(a) < 3:
            err("دستگیرهٔ تابع، آرایه و پنجره می‌خواهد: "
                "movfun(func, A, k)")
        fun, data, karg = a[0], a[1], a[2]
        if type(fun).__name__ != "FunctionHandle":
            err("نخستین ورودی دستگیرهٔ تابع است: @mean یا @(x) ...")
        if text_of(data) is not None:
            err("A آرایهٔ عددی یا منطقی است، نه متن")
        # keep a logical A logical in the window (as_array would
        # densify it to double); sparse reads dense, like mov*
        arr = data if type(data) is np.ndarray \
            else np.asarray(as_array(data))
        if not isinstance(arr, np.ndarray) \
                or arr.dtype.kind not in "biufc":
            err("A آرایهٔ عددی یا منطقی است")
        kb, kf = window_of(karg)

        dim, omitnan, endpoints = None, False, "shrink"
        rest = list(a[3:])
        i = 0
        while i < len(rest):
            text = text_of(rest[i])
            if text is None:
                if dim is not None:
                    err("dim دوبار داده شده است")
                d = scalar(rest[i])
                if isinstance(d, complex) or d != int(d) or d < 1:
                    err("dim باید عدد صحیح مثبت باشد")
                dim = int(d)
                i += 1
                continue
            key = text.strip().lower()
            if key in ("omitnan", "omitmissing"):
                omitnan = True
            elif key in ("includenan", "includemissing"):
                omitnan = False
            elif key == "endpoints":
                if i + 1 >= len(rest):
                    err("'Endpoints' مقدار می‌خواهد")
                value = rest[i + 1]
                vtext = text_of(value)
                if vtext is not None:
                    if vtext.strip().lower() not in (
                            "shrink", "discard", "fill"):
                        err("'Endpoints' یکی از 'shrink' و "
                            "'discard' و 'fill' یا یک عدد است")
                    endpoints = vtext.strip().lower()
                else:
                    endpoints = scalar(value)
                    if isinstance(endpoints, bool):
                        endpoints = float(endpoints)
                i += 1
            elif key == "samplepoints":
                err("'SamplePoints' پشتیبانی نمی‌شود؛ پنجرهٔ "
                    "شمارشی k یا [kb kf] بده")
            else:
                err(f"گزینهٔ {text!r} شناخته نیست؛ dim یا "
                    "'omitnan' یا 'Endpoints' بده")
            i += 1

        if arr.size == 0:
            return arr.copy()
        if dim is None:
            dim = next((j + 1 for j, n in enumerate(arr.shape)
                        if n > 1), 1)
        axis = dim - 1
        work = arr if axis < arr.ndim else \
            arr.reshape(arr.shape + (1,) * (axis + 1 - arr.ndim))
        mat = np.moveaxis(work, axis, -1)
        lead, n = mat.shape[:-1], mat.shape[-1]
        rows = mat.reshape(-1, n)

        if endpoints == "discard":
            positions = range(kb, n - kf)
        else:
            positions = range(n)
        fill_value = np.nan if endpoints in ("shrink", "fill") \
            else endpoints

        # window slice orientation: extent w along dim, 1 else
        nd = max(arr.ndim, dim)

        def call_window(vals):
            shape = [1] * nd
            shape[axis] = vals.size
            win = np.array(vals, copy=True).reshape(shape)
            out = it.call_handle(fun, [win], 1)
            if type(out) is not np.ndarray or out.size != 1 \
                    or out.dtype.kind not in "biufc":
                err("func باید برای هر پنجره یک اسکالر عددی یا "
                    "منطقی برگرداند")
            return out.ravel()[0]

        cols = []
        for pos in positions:
            lo, hi = pos - kb, pos + kf + 1
            col = []
            for r in range(rows.shape[0]):
                if endpoints == "shrink":
                    vals = rows[r, max(lo, 0):min(hi, n)]
                elif endpoints == "discard":
                    vals = rows[r, lo:hi]
                else:
                    dtype = complex if np.iscomplexobj(rows) \
                        or isinstance(fill_value, complex) \
                        else float
                    vals = np.full(kb + kf + 1, fill_value,
                                   dtype=dtype)
                    src_lo, src_hi = max(lo, 0), min(hi, n)
                    vals[src_lo - lo:src_lo - lo
                         + (src_hi - src_lo)] = \
                        rows[r, src_lo:src_hi]
                if omitnan and vals.dtype.kind in "fc":
                    vals = vals[~np.isnan(vals)]
                col.append(call_window(vals))
            cols.append(col)

        if not cols:
            out = np.empty((rows.shape[0], 0), dtype=float)
        else:
            flat = [v for col in cols for v in col]
            if all(isinstance(v, (bool, np.bool_)) for v in flat):
                dtype = bool
            elif any(isinstance(v, complex)
                     or (isinstance(v, np.generic)
                         and np.iscomplexobj(v)) for v in flat):
                dtype = complex
            else:
                dtype = float
            out = np.array(cols, dtype=dtype).T
            if out.shape != (rows.shape[0], len(cols)):
                out = out.reshape(rows.shape[0], len(cols))
        out = out.reshape(lead + (out.shape[-1],))
        result = np.moveaxis(out, -1, axis)
        # a dim past ndims is a trailing singleton: the output
        # keeps A's own shape, as in MATLAB
        shape = list(arr.shape)
        if axis < len(shape):
            shape[axis] = result.shape[axis]
        return np.array(result.reshape(shape), copy=True)

    return {
        "movfun": (movfun,
                   "B = movfun(func, A, k)  یا  "
                   "movfun(func, A, [kb kf], dim, 'omitnan')\n"
                   "func را روی پنجرهٔ لغزان kتایی A اعمال "
                   "می‌کند؛ k فرد مرکز روی عنصر جاری و k زوج "
                   "مرکز روی جاری و پیشین است و [kb kf] "
                   "به‌اندازهٔ kb پس و kf پیش می‌رود. سرها "
                   "پیش‌فرض کوچک می‌شوند ('Endpoints' با "
                   "'discard' یا 'fill' یا عدد هم هست) و NaN "
                   "پیش‌فرض در پنجره می‌ماند مگر 'omitnan'. "
                   "func برای هر پنجره یک اسکالر برمی‌گرداند.\n"
                   "مثال: B = movfun(@(x) max(x)-min(x), "
                   "[1 5 2 8], 3)",
                   (-1, 1), "ماتریس و عدد"),
    }
