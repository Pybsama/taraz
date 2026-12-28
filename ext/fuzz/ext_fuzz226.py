"""Plan-2 step 226 (Lane 2): special-functions differential
fuzz.  Every name in the family (gamma/gammaln/beta/betaln,
gammainc/gammaincinv, betainc/betaincinv, erf/erfc/erfcx/
erfi/erfinv/erfcinv, psi, besselj/y/i/k/h, airy, legendre,
ellipke/ellipj, expint, factorial/nchoosek) already exists
as a core builtin in mr.py, so this module registers
nothing -- an ext module cannot override a core name (the
loader raises on a collision).  It exists to carry the
witness and the core-defect catalogue for the coordinator.

Witness: fuzz_226.py, seeded differential fuzz against
SciPy (mpmath for complex polygamma) plus the documented
MathWorks contract where the two differ (erfinv/erfcinv
out-of-domain NaN, besselh default kind 1, gammainc scaled
factor Gamma(a+1)*exp(x)/x^a, legendre sch/norm phase and
factors, expint negative-axis branch): 4,743 cases on each
of seeds 226226 / 2718 / 42, mismatches 348 / 343 / 370
(1,061 / 14,229), unchanged by this module (nothing to
register).  Exact on every seed (0 mismatches): gamma and
gammaln real (incl. negative and poles), gamma complex,
beta/betaln real, gammainc lower/upper/scaledupper,
gammaincinv and betainc/betaincinv both tails, erf/erfc/
erfcx real and complex, erfi, psi complex, polygamma real,
besselj/i/k unscaled and besselk scaled, besselh kinds
1/2 scaled and unscaled, airy k=0..3 scaled and unscaled,
legendre unnorm/sch/norm, ellipke/ellipj, expint (incl.
the -i*pi negative branch), factorial, nchoosek (scalar
and set form), shapes/broadcast/empty, and the 105-case
error contract.  Excluded as unverified: sign of exact
zeros, ierr outputs beyond spot values, single/logical
class preservation, sparse/table/datetime inputs, option
case variants, nchoosek vector k, dawson/sinint/cosint/
fresnelc/fresnels/ellipkinc/ellipeinc (in Taraz, not core
MATLAB).

Defect classes in existing code (counts summed over the
three seeds, minimal repro, expected, actual, root cause)
-- all in mr.py, recorded for the coordinator:

1. Raw host-language crashes (TypeError leaking out of
   run_source, never an EvalError):
   a. erfinv/erfcinv out of domain (erfinv 77/240,
      erfcinv 53/240; in-domain exact).  erfinv(2) wants
      NaN and erfcinv(-1) wants NaN (MathWorks pages:
      outside [-1,1] / [0,2] returns NaN; erfinv([-2 -1 1
      2]) = [NaN -Inf Inf NaN]); actual TypeError "ufunc
      'erfinv' not supported".  Cause: _el39_apply
      (mr.py 82022) retries any real NaN result on a
      complex copy, and scipy's erfinv/erfcinv ufuncs
      reject complex input.  Patch: in _el39_special,
      special-case erfinv/erfcinv -- real input only
      (EvalError on complex), NaN outside the domain,
      never the complex retry.
   b. Complex gammaln/beta/betaln (180/180, 120/120,
      120/120).  gammaln(1+1i) wants loggamma =
      -0.6509231993018592-0.30164032046753286i,
      beta(1+1i,2) wants 0.1-0.3i, betaln(1+1i,2) wants
      -1.1512925464970234-1.2490457723982542i; actual
      TypeError from scipy's real-only ufuncs, called
      directly in _el39_special (mr.py 82492).  MATLAB
      complex support for beta/gammaln is probable
      (gamma/psi are complex) but not page-verified; if
      the coordinator judges them real-only, the patch
      is an EvalError on complex input -- either way the
      TypeError leak is the defect.  Patch for values:
      complex branch via scipy.special.loggamma
      (beta = exp of the loggamma difference).
   c. Polygamma at complex z, incl. k=0 (150/150).
      psi(1,1+1i) wants 0.4630000966227638-
      0.7942335427593189i and psi(0,1+1i) wants the
      digamma value psi(1+1i) already returns; actual
      TypeError "ufunc '_zeta' not supported" because
      scipy.polygamma is real-only.  psi(0,-1) crashes
      the same way (real pole, complex retry).  Patch:
      k=0 routes to digamma; k>=1 complex via a series/
      recurrence implementation (mpmath is not a product
      dependency) or EvalError until then.

2. besselh two-argument form missing (210/210).
   besselh(1,2) wants hankel1 = 0.5767248077568734-
   0.1070324315409375i (MathWorks: K defaults to 1);
   actual EvalError "besselh سه یا چهار ورودی می‌خواهد".
   Patch: accept (nu, Z) as (nu, 1, Z); arity entry
   besselh (-4, 2) already allows 2 inputs.

3. bessely rejects negative order (bessely 25/270,
   bessely_scaled part of 66/270).  bessely(-1.5,2)
   wants -0.49129377868716273 (nu real, as for the other
   Bessel functions, which all accept negative nu);
   actual EvalError "bessely: nu نامنفی است" (mr.py
   46522).  Patch: drop the nu>=0 check; scipy yv
   handles negative nu directly.

4. Scaled Bessel at z=0 and besseli at Inf
   (bessely_scaled rest, besselj_scaled 6/270,
   besseli_scaled 6/270, bessel_inf_z 18/24).
   bessely(1,0,1) wants -Inf, besselj(-0.5,0,1) and
   besseli(-0.5,0,1) want Inf, besseli(1,Inf) wants Inf;
   actual NaN+NaNi in each case (scipy's *e ufuncs
   return NaN at the z=0 singularity where the scale
   factor is 1, and the Inf path overflows through the
   scaling).  besselj(1,Inf)/bessely(1,Inf) want real
   NaN, actual NaN+NaNi (see class 6).  Patch: where
   the scale factor is 1 or z is Inf, fall back to the
   unscaled value times the documented factor.

5. gammainc 'scaledlower' NaN at large a, small x
   (20/360; scaledupper exact).  gammainc(0.001,100,
   'scaledlower') wants 1.0000099010871684; actual NaN,
   because the scaled form multiplies the underflowed
   lower value by Gamma(a+1)*exp(x)/x^a in floating
   point (mr.py 46695).  Patch: log-domain or series
   evaluation when x < a+1 (scaledlower = a * series
   sum, no overflow).

6. Complex NaN for real input (psi_real 10/240 at the
   poles, plus the NaN cases in class 4).  psi(-1)
   wants real NaN; actual NaN+NaNi, so isreal(psi(-1))
   is false.  Cause: _el39_apply's complex retry keeps
   the complex result whenever any imaginary part is
   NaN.  Patch: if the complex retry's imaginary parts
   are all zero or NaN and the real result was NaN
   elementwise, keep the real result (promotion only
   where the imaginary part is genuinely nonzero).

Guard: test_fuzz226.py (green pins for the exact
contract; TestCoreDefects226 one test per class above,
red until the coordinator patches mr.py).
"""


def register(H):
    return {}
