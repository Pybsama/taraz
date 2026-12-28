"""Plan-2 step 298 (Lane 2): interpolation-family fuzz.

Witness: fuzz298_scratch.py, seeds 298298/2718/42, 5,154
elementwise cases against SciPy (CubicSpline not-a-knot,
PchipInterpolator, RegularGridInterpolator, LinearND/
NearestNDInterpolator) adapted to the documented MathWorks
contract (interp1 default extrapolation NaN except
pchip/spline/makima; nearest tie to the larger sample;
next/previous half-open; modified-Akima makima, not scipy
Akima; cubic/v5cubic Keys convolution on uniform grids;
interp2/interp3/interpn spline/makima extrapolate by
default, interpn pchip does not; pp coefs per piece in
descending powers; natural griddata judged by linear
reproduction).  342 mismatches before this module; the one
missing documented core name fixed here is interpft
(327 elements).  Remaining 15 are core defects catalogued
in fuzz298-fa.md (griddedInterpolant 1-D/3-D/V-only forms,
scatteredInterpolant 3-D), which an ext module cannot
override.

interpft(x, n[, dim]) is trigonometric (FFT) interpolation:
the spectrum of x along dim is zero-padded (n > length,
Nyquist bin split in half for even length) or truncated
(n < length, the two Nyquist-side bins summed for even n),
then inverse-transformed and scaled by n/length.  Real x
gives real y; a vector keeps its orientation; dim defaults
to the first non-singleton dimension.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    cat = "درون‌یابی و برازش"

    def err(msg):
        raise EvalError(msg)

    def interpft(it, a):
        if len(a) not in (2, 3):
            err("interpft دو یا سه ورودی می‌خواهد: "
                "y = interpft(x, n[, dim])")
        if text_of(a[0]) is not None or text_of(a[1]) is not None:
            err("interpft: x و n عددی‌اند، نه رشته")
        try:
            x = np.asarray(H["as_array"](a[0]), dtype=complex)
            nv = np.asarray(H["as_array"](a[1]), dtype=complex)
        except Exception:
            err("interpft: x و n عددی‌اند")
        if x.ndim != 2 or x.size == 0:
            err("interpft: x آرایهٔ عددی ناتهی است")
        if nv.size != 1:
            err("interpft: n عدد صحیح مثبت اسکالر است")
        nval = nv.ravel()[0]
        if nval.imag or nval.real != int(nval.real) or nval.real < 1:
            err("interpft: n عدد صحیح مثبت اسکالر است")
        n = int(nval.real)
        if len(a) == 3:
            if text_of(a[2]) is not None:
                err("interpft: dim عدد صحیح مثبت اسکالر است")
            try:
                dv = np.asarray(H["as_array"](a[2]), dtype=complex)
            except Exception:
                err("interpft: dim عدد صحیح مثبت اسکالر است")
            if dv.size != 1:
                err("interpft: dim عدد صحیح مثبت اسکالر است")
            dval = dv.ravel()[0]
            if dval.imag or dval.real != int(dval.real) \
                    or dval.real not in (1, 2):
                err("interpft: dim یک یا دو است")
            dim = int(dval.real) - 1
        else:
            dim = 0 if x.shape[0] != 1 else 1
        m = x.shape[dim]
        if n == m:
            return x.real if np.max(np.abs(x.imag), initial=0) == 0 else x
        X = np.fft.fft(x, axis=dim)
        shape = list(x.shape)
        shape[dim] = n
        Y = np.zeros(shape, dtype=complex)

        def put(dst, src):
            idx = [slice(None)] * 2
            idx[dim] = dst
            jdx = [slice(None)] * 2
            jdx[dim] = src
            Y[tuple(idx)] = X[tuple(jdx)]

        def put_half(dst, src):
            idx = [slice(None)] * 2
            idx[dim] = dst
            jdx = [slice(None)] * 2
            jdx[dim] = src
            Y[tuple(idx)] = X[tuple(jdx)] / 2

        if n >= m:
            if m % 2 == 0:
                h = m // 2
                put(slice(0, h), slice(0, h))
                put_half(h, h)
                put_half(n - h, h)
                put(slice(n - h + 1, n), slice(h + 1, m))
            else:
                h = (m - 1) // 2
                put(slice(0, h + 1), slice(0, h + 1))
                put(slice(n - h, n), slice(h + 1, m))
        else:
            if n % 2 == 0:
                h = n // 2
                put(slice(0, h), slice(0, h))
                idx = [slice(None)] * 2
                idx[dim] = h
                lo = [slice(None)] * 2
                lo[dim] = h
                hi = [slice(None)] * 2
                hi[dim] = m - h
                Y[tuple(idx)] = X[tuple(lo)] + X[tuple(hi)]
                put(slice(h + 1, n), slice(m - h + 1, m))
            else:
                h = (n - 1) // 2
                put(slice(0, h + 1), slice(0, h + 1))
                put(slice(h + 1, n), slice(m - h, m))
        y = np.fft.ifft(Y, axis=dim) * (n / m)
        if np.max(np.abs(x.imag), initial=0) == 0:
            y = y.real
        return y

    return {
        "interpft": (
            interpft,
            "y = interpft(x, n[, dim])\n"
            "درون‌یابی مثلثاتی با FFT: طیف x در راستای dim "
            "با صفر پر یا بریده می‌شود تا طول n شود؛ x حقیقی "
            "خروجی حقیقی می‌دهد و جهت بردار حفظ می‌شود.\n"
            "مثال: interpft([1 2 3 4], 8)",
            (2, 3), cat),
    }
