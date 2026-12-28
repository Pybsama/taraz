"""گام ۵۰۷ — sinpi و cospi (لاین ۳، سرعت و AOT).

MathWorks (R2018b): Y = sinpi(X) computes sin(X*pi)
without explicitly computing X*pi, so sinpi(n) is
exactly zero for integers n and sinpi(m/2) is +1 or
-1 for odd integers m; cospi likewise, cospi(m/2)
exactly zero for odd m and cospi(n) +1 or -1 for
integers n. Both accept real and complex X,
elementwise. Neither name existed in the
interpreter or the AOT subset before this step
(3885 builtins).

Reduction is exact, never sin(pi*x) on the raw
argument: r = x - 2*rint(x/2) is the IEEE remainder
modulo 2 (ties to even, exact at every magnitude,
so a huge integer-valued double reduces to 0 or
+-1 by parity alone), then a quarter turn:
|r| <= 1/4 evaluates sin/cos(pi*r) directly,
1/4 < |r| < 3/4 shifts by the exact half
(sin(pi*r) = sign(r)*cos(pi*(|r|-1/2)),
cos(pi*r) = sin(pi*(1/2-|r|))), and |r| >= 3/4
folds to the exact distance from the integer
(sin(pi*r) = sign(r)*sin(pi*(1-|r|)),
cos(pi*r) = -cos(pi*(1-|r|))). Every shifted
argument is exact (Sterbenz) and at most 1/4, so
the pi approximation never meets a near-zero
result at full size. Integers answer the signed
zero of x for sinpi (the function is odd:
sinpi(-1) = -0, sinpi(3) = +0) and +-1 for cospi;
odd half-integers answer +-1 for sinpi and +0 for
cospi (even). +-Inf and NaN answer NaN. Complex
z = a+bi uses the exact real factors:
sinpi(z) = sinpi(a)*cosh(pi*b)
           + i*cospi(a)*sinh(pi*b),
cospi(z) = cospi(a)*cosh(pi*b)
           - i*sinpi(a)*sinh(pi*b),
so an integer or half-integer real part stays
exact there too. Logical input widens to double
as sind does; a string or wrong arity is the
interpreter's error, as sind's.

Witness (step 507, this machine): against mpmath
at 60 digits with the same exact reduction and
exact specials, on 301,100 seeded (50711) points
per function -- 100,000 uniform [-10, 10], 50,000
uniform [-1000, 1000], 60,000 within a signed
log-uniform [1e-16, 1e-1] of an integer or
half-integer, 50,000 signed log-uniform
[1e3, 1e15], 20,000 signed log-uniform
[1e15, 1e300], 20,000 signed log-uniform
[1e-300, 1e-1] and 1,100 nextafter neighbours of
the special points -- the interpreter differs on
49,815 sinpi and 44,019 cospi points by at most
2 ulp each, no NaN, Inf or sign mismatch. The
compiled form (aot.py, taraz_sinpi / taraz_cospi,
same reduction in C) is bit-exact against the
interpreter on the same points, 0 differing for
each; catalogued in test_aot_507.py.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    cat = "ماتریس و عدد"

    def _reduce(x):
        # IEEE remainder modulo 2, exact: x/2 is a
        # scaling, rint is exact, the subtraction is
        # exact (checked against math.remainder on
        # 50,000 random finite bit patterns, value
        # for value). r in [-1, 1]; r = +-1 exactly
        # at odd integers, r = 0 at even integers
        # (sign of the zero may differ from
        # remainder's; the integer cases below take
        # their sign from x itself).
        return x - 2.0 * np.rint(0.5 * x)

    def _sinpi_real(x):
        r = _reduce(x)
        a = np.abs(r)
        out = np.empty_like(x)
        m = a <= 0.25
        out[m] = np.sin(np.pi * r[m])
        m = (a > 0.25) & (a < 0.75)
        out[m] = np.sign(r[m]) * np.cos(
            np.pi * (a[m] - 0.5))
        m = a >= 0.75
        out[m] = np.sign(r[m]) * np.sin(
            np.pi * (1.0 - a[m]))
        m = (r == 0.0) | (a == 1.0)
        out[m] = np.copysign(0.0, x[m])
        out[~np.isfinite(x)] = np.nan
        return out

    def _cospi_real(x):
        r = _reduce(x)
        a = np.abs(r)
        out = np.empty_like(x)
        m = a <= 0.25
        out[m] = np.cos(np.pi * a[m])
        m = (a > 0.25) & (a < 0.75)
        out[m] = np.sin(np.pi * (0.5 - a[m]))
        m = a >= 0.75
        out[m] = -np.cos(np.pi * (1.0 - a[m]))
        out[~np.isfinite(x)] = np.nan
        return out

    def make(name):
        def run(it, args):
            if len(args) != 1:
                raise EvalError(
                    f"{name} یک ورودی می‌خواهد: "
                    f"y = {name}(x)")
            mat = as_array(args[0])
            if isinstance(mat, str):
                raise EvalError(
                    f"{name}: ماتریس عددی می‌خواهد، "
                    "نه رشته")
            with np.errstate(over="ignore",
                             invalid="ignore",
                             divide="ignore"):
                if np.iscomplexobj(mat):
                    z = np.asarray(mat, dtype=complex)
                    s = _sinpi_real(z.real)
                    c = _cospi_real(z.real)
                    ch = np.cosh(np.pi * z.imag)
                    sh = np.sinh(np.pi * z.imag)
                    if name == "sinpi":
                        return s * ch + 1j * (c * sh)
                    return c * ch - 1j * (s * sh)
                x = np.asarray(mat, dtype=float)
                if name == "sinpi":
                    return _sinpi_real(x)
                return _cospi_real(x)
        return run

    return {
        "sinpi": (
            make("sinpi"),
            "y = sinpi(x)\n"
            "سینوس x*pi، دقیق در عددهای صحیح و "
            "نیم‌صحیح: sinpi(n) برای n صحیح دقیقاً "
            "صفر و sinpi(m/2) برای m فرد ‎+1‎ یا ‎-1‎ "
            "است؛ ورودی مختلط هم پذیرفته است.\n"
            "مثال: y = sinpi([0 1/2 1 3/2 2])",
            (1, 1), cat),
        "cospi": (
            make("cospi"),
            "y = cospi(x)\n"
            "کسینوس x*pi، دقیق در عددهای صحیح و "
            "نیم‌صحیح: cospi(m/2) برای m فرد دقیقاً "
            "صفر و cospi(n) برای n صحیح ‎+1‎ یا ‎-1‎ "
            "است؛ ورودی مختلط هم پذیرفته است.\n"
            "مثال: y = cospi([0 1/2 1 3/2 2])",
            (1, 1), cat),
    }
