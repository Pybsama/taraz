"""Plan-2 step 302 (Lane 2): FFT/spectral-family fuzz.

Witness: fuzz302_scratch.py, seeds 302302/2718/42, 6,884
elementwise cases against NumPy/SciPy adapted to the
documented MathWorks contract (first non-singleton dimension,
n pad/truncate, ifft 'symmetric' first-half conjugate mirror
with real output, fftn sz length at least ndims, unitary
dct/idct Type 1..4, czt contour definition, goertzel DFT
bins, hilbert analytic signal, rceps definition).  222
mismatches before this module; the one missing documented
core name fixed here is fftw (21 elements).  Remaining 201
are core defects catalogued in fuzz302-fa.md (dct/idct []
placeholders with 'Type', hilbert(row,n) orientation,
goertzel non-integer index), which an ext module cannot
override.

fftw controls how the FFT functions choose their algorithm:
fftw('planner') returns the current method ('estimate' by
default), fftw('planner',method) sets it ('estimate',
'measure', 'patient', 'exhaustive', 'hybrid') and returns
the previous method.  fftw('dwisdom') / fftw('swisdom')
return the saved double/single-precision transform
parameters (empty until set); fftw(wisdom,fftinfo) applies
saved parameters ([] clears them) and returns the previous
ones.  Taraz's FFT always uses the same pocketfft backend,
so the planner/wisdom state is recorded and reported
faithfully but does not change transform results.
"""

_STATE = {"planner": "estimate", "dwisdom": "", "swisdom": ""}
_METHODS = ("estimate", "measure", "patient", "exhaustive", "hybrid")


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    cat = "سیگنال و FFT"

    def err(msg):
        raise EvalError(msg)

    def fftw(it, a):
        if len(a) not in (1, 2):
            err("fftw یک یا دو ورودی می‌خواهد: "
                "fftw('planner'[, method]) یا "
                "fftw('dwisdom'|'swisdom'[, fftinfo])")
        key = text_of(a[0])
        if key is None:
            err("fftw: ورودی نخست رشته است: 'planner' یا "
                "'dwisdom' یا 'swisdom'")
        key = key.strip().lower()
        if key == "planner":
            if len(a) == 1:
                return _STATE["planner"]
            method = text_of(a[1])
            if method is None or method.strip().lower() not in _METHODS:
                err("fftw: روش planner یکی از 'estimate' و "
                    "'measure' و 'patient' و 'exhaustive' و "
                    "'hybrid' است")
            previous = _STATE["planner"]
            _STATE["planner"] = method.strip().lower()
            return previous
        if key in ("dwisdom", "swisdom"):
            if len(a) == 1:
                return _STATE[key]
            info = text_of(a[1])
            if info is None:
                try:
                    arr = np.asarray(H["as_array"](a[1]))
                except Exception:
                    err("fftw: fftinfo رشتهٔ پارامترهای ذخیره‌شده "
                        "یا [] است")
                if arr.size != 0:
                    err("fftw: fftinfo رشتهٔ پارامترهای ذخیره‌شده "
                        "یا [] است")
                info = ""
            previous = _STATE[key]
            _STATE[key] = info
            return previous
        err("fftw: ورودی نخست 'planner' یا 'dwisdom' یا "
            "'swisdom' است")

    return {
        "fftw": (
            fftw,
            "method = fftw('planner')  یا  "
            "previous = fftw('planner', method)  یا  "
            "fftinfo = fftw('dwisdom')\n"
            "روش تعیین الگوریتم FFT را می‌خواند یا می‌نشاند "
            "('estimate' پیش‌فرض، 'measure'، 'patient'، "
            "'exhaustive'، 'hybrid') و پارامترهای ذخیرهٔ "
            "دقت مضاعف و تکی ('dwisdom' و 'swisdom') را "
            "برمی‌گرداند یا اعمال می‌کند؛ [] آن‌ها را پاک "
            "می‌کند.\n"
            "مثال: fftw('planner', 'measure')",
            (1, 2), cat),
    }
