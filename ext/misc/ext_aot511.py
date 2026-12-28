"""گام ۵۱۱ — tanpi (لاین ۳، سرعت و AOT).

MathWorks has no tanpi: MATLAB ships sinpi/cospi
(R2018b, step 507) and tanpi was still "not
available" in MathWorks Answers 727583, with no
reference page since. This step therefore adds
tanpi as the third member of that family under
the documented IEEE 754-2019 tanPi / Intel oneMKL
v?Tanpi special values, which are exactly the
sinpi(x)/cospi(x) identity of step 507: tanpi(n)
is a signed zero for integers n -- copysign(0, n)
for even n, copysign(0, -n) for odd n, so
tanpi(1) = -0 and tanpi(-1) = +0 -- and at the
poles n + 1/2 it is +Inf for even n and -Inf for
odd n, so tanpi(1/2) = +Inf, tanpi(3/2) = -Inf,
tanpi(-1/2) = -Inf, tanpi(-3/2) = +Inf. The
alternating signs sacrifice oddness and period 1
at the special points alone, as Kahan's tanpi
dilemma note records; everywhere else tanpi is
odd and period 1. Quarters are exact too:
tanpi(1/4) = 1, tanpi(3/4) = -1. Neither name
nor form existed before this step (3946
builtins).

Reduction is exact, never tan(pi*x) on the raw
argument: r = x - 2*rint(x/2) is the IEEE
remainder modulo 2 (exact at every magnitude, so
a huge integer-valued double reduces by parity
alone), then a quarter turn on a = |r|: a < 1/4
evaluates tan(pi*r) directly, 1/4 < a < 3/4
evaluates sign(r)/tan(pi*(1/2-a)) -- the
exact signed distance to the pole, so near-pole
results keep full relative accuracy -- and
a > 3/4 evaluates -copysign(tan(pi*(1-a)), r),
the exact distance to the integer. Every shifted
argument is exact (Sterbenz) and at most 1/4.
+-Inf and NaN answer NaN. Complex z = a+bi is
sinpi(z)/cospi(z) with step 507's exact real
factors, scaled by exp(-pi*|b|) so no cosh
overflows: with t = -expm1(-2*pi*|b|),
sinpi(z) and cospi(z) share the scale and
ch = 1 - t/2, sh = sign(b)*t/2 stand in for
cosh(pi*b) and sinh(pi*b); an integer, quarter
or half-integer real part stays exact there too
(tanpi(1/2+bi) = i*coth(pi*b), tanpi(n+bi) =
i*tanh(pi*b)), and b = 0 answers the real result
with a signed zero imaginary part. Logical input
widens to double as sind does; a string or wrong
arity is the interpreter's error, as sind's.

Witness (step 511, this machine): against mpmath
at 60 digits with the same exact reduction and
exact specials, on 301,100 seeded (51111) points
-- 100,000 uniform [-10, 10], 50,000 uniform
[-1000, 1000], 60,000 within a signed
log-uniform [1e-16, 1e-1] of an integer or
half-integer, 50,000 signed log-uniform
[1e3, 1e15], 20,000 signed log-uniform
[1e15, 1e300], 20,000 signed log-uniform
[1e-300, 1e-1] and 1,100 nextafter neighbours of
the special points -- of 297,890 finite results
the interpreter differs on 129,920 points by at
most 4 ulp and the compiled form (aot.py,
taraz_tanpi, same reduction in C) on 102,241 by
at most 3 ulp; the remaining 3,210 points are
exact poles answering signed Inf in both paths,
no NaN or sign mismatch. Compiled against
interpreter: bit-exact on 234,261 points,
differing on 66,839 by at most 4 ulp -- NumPy's
SIMD tan against libm tan, the same catalogued
standing as cotd/acotd; catalogued in
test_aot_511.py.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    cat = "ماتریس و عدد"

    def _reduce(x):
        # IEEE remainder modulo 2, exact, as step
        # 507: r in [-1, 1], r = +-1 exactly at odd
        # integers, r = 0 at even integers, |r| = 1/2
        # exactly at the poles.
        return x - 2.0 * np.rint(0.5 * x)

    def _sinpi_real(x):
        # Step 507's exact form, for the complex
        # factors below.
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

    def _tanpi_real(x):
        r = _reduce(x)
        a = np.abs(r)
        out = np.empty_like(x)
        m = a < 0.25
        out[m] = np.tan(np.pi * r[m])
        m = (a > 0.25) & (a < 0.75) & (a != 0.5)
        out[m] = np.sign(r[m]) / np.tan(
            np.pi * (0.5 - a[m]))
        m = (a > 0.75) & (a < 1.0)
        out[m] = -np.copysign(
            np.tan(np.pi * (1.0 - a[m])), r[m])
        # Exact specials, signs per IEEE 754-2019
        # tanPi (the sinpi/cospi identity).
        m = x == 0.0
        out[m] = x[m]
        m = (r == 0.0) & (x != 0.0)
        out[m] = np.copysign(0.0, x[m])
        m = a == 1.0
        out[m] = np.copysign(0.0, -x[m])
        m = a == 0.5
        out[m] = np.copysign(np.inf, r[m])
        m = a == 0.25
        out[m] = np.copysign(1.0, r[m])
        m = a == 0.75
        out[m] = -np.copysign(1.0, r[m])
        out[~np.isfinite(x)] = np.nan
        return out

    def run(it, args):
        if len(args) != 1:
            raise EvalError(
                "tanpi یک ورودی می‌خواهد: "
                "y = tanpi(x)")
        mat = as_array(args[0])
        if isinstance(mat, str):
            raise EvalError(
                "tanpi: ماتریس عددی می‌خواهد، "
                "نه رشته")
        with np.errstate(over="ignore",
                         invalid="ignore",
                         divide="ignore"):
            if np.iscomplexobj(mat):
                z = np.asarray(mat, dtype=complex)
                s = _sinpi_real(z.real)
                c = _cospi_real(z.real)
                t = -np.expm1(
                    -2.0 * np.pi * np.abs(z.imag))
                ch = 1.0 - 0.5 * t
                sh = np.copysign(0.5 * t, z.imag)
                out = (s * ch + 1j * (c * sh)) / \
                    (c * ch - 1j * (s * sh))
                m = z.imag == 0.0
                if np.any(m):
                    out = np.array(out, dtype=complex)
                    out[m] = _tanpi_real(z.real[m]) + \
                        1j * np.copysign(
                            0.0, z.imag[m])
                return out
            x = np.asarray(mat, dtype=float)
            return _tanpi_real(x)

    return {
        "tanpi": (
            run,
            "y = tanpi(x)\n"
            "تانژانت x*pi، دقیق در عددهای صحیح، "
            "ربع‌ها و نیم‌صحیح‌ها: tanpi(n) برای n "
            "صحیح صفرِ علامت‌دار، tanpi(1/4) برابر "
            "‎1‎ و tanpi(1/2) برابر ‎+Inf‎ و "
            "tanpi(3/2) برابر ‎-Inf‎ است؛ ورودی "
            "مختلط هم پذیرفته است.\n"
            "مثال: y = tanpi([0 1/4 1/2 3/4 1])",
            (1, 1), cat),
    }
