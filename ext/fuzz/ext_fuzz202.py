"""Plan-2 step 202 (Lane 2): polynomial family differential
fuzz -- no new builtin; polyval/polyder/polyint/conv/deconv/
poly/roots/polyfit/residue are core builtins in mr.py
(_polyfit_builtin 26512, _polyval_builtin 26621,
_polyder_int_builtin 26668, _roots_builtin ~26698,
_poly_builtin 26715, _deconv_builtin ~26737,
_residue_builtin ~26771, _conv_builtin 30741) and the
extension loader raises on a name collision for ext_fuzz*
modules, so an ext module cannot override them.  This module
registers nothing; it records the defect classes for the
coordinator (Lane 1 owns mr.py), exactly as step 198 did.

Witness: fuzz_202.py, seeded differential fuzz, NumPy for
values (descending coefficients, as MATLAB), documented
MathWorks contract around them, residue checked by an
independent reconstruction identity (never scipy, which is
Taraz's own implementation): 1,698 / 1,693 / 1,695 cases on
seeds 202202 / 2718 / 42, mismatches 375 / 358 / 392 --
1,125 / 5,086.  Exact today (0 mismatches on every seed):
polyval (incl. leading zeros, column p, matrix x, complex,
NaN/Inf), polyval with S/mu/delta, polyder (degree >= 1),
polyint (incl. complex k), conv full/same/valid within
length, both-column orientation, deconv (incl. longer divisor
q=0/r=u, leading zeros in u), poly (roots, conjugate pairs
real, square matrix, poly([])=1), roots (well-conditioned,
leading zeros, constant -> 0-by-1), polyfit low degree
(row/column x/y, NaN y), residue forward (distinct and
repeated poles, proper/improper, leading zeros, tol) and
inverse.  Excluded as unverified: deconv column orientation
and leading-zero/all-zero divisor; roots/poly/residue with
NaN/Inf coefficients; empty p for polyval/polyder/polyint;
polyfit degree >= points, weighted polyfit and y-matrix
(Taraz extensions); single/int classes; polyvalm (absent,
outside the family list).

Documented-difference classes (MATLAB judged over NumPy --
these are defects in Taraz precisely because it follows
NumPy or drops the documented syntax):
  - np.polyder([5]) is []; MATLAB polyder([5]) is 0.
  - np.convolve has no shape and rejects empty inputs;
    MATLAB conv 'valid' length is max(m-n+1, 0) with the
    length(v)=0 exception length(w)=length(u), and 'same'
    is the same size as u even when v is empty.

Defect classes (counts summed over the three seeds, minimal
repro, expected, actual, exact patch):

1. polyder of a constant is empty (polyder_const 144/144).
   polyder([5]) is 0 (1-by-1); actual 1-by-0, inherited from
   np.polyder.  Patch: in _polyder_int_builtin, len(p)==1
   returns zeros(1, dtype) for polyder.

2. polyder(a,b) product syntax missing (polyder_product
   165/165).  polyder([1 3 5],[2 4 6]) is [8 30 56 38]
   (derivative of the product); actual EvalError "one input".
   Patch: split polyder out of _polyder_int_builtin; two
   inputs with one output return deriv(conv(a,b)) (class 1
   rule for a constant product); arity table polyder
   (1,1) -> (2,2).

3. [q,d] = polyder(a,b) quotient syntax missing
   (polyder_quotient 141/141).  [q,d] = polyder([1 3 5],
   [2 4 6]) is q=[-2 -8 -2], d=[4 16 40 48 36]
   (q = a'b - ab' with leading zeros trimmed, d = b^2);
   actual EvalError (arity caps polyder at one output).
   Patch: same split as class 2; two inputs with two outputs
   return q (padded subtraction, trim leading zeros keeping
   at least one coefficient) and conv(b,b); one input with
   two outputs stays an error.

4. conv 'valid' with length(v) > length(u) returns the
   symmetric overlap (conv_valid_longer 40/40).
   conv([1 2],[1 2 3 4],'valid') is 1-by-0 (documented
   length max(m-n+1,0)); actual [4 7 10].  Patch: in
   _conv_builtin, 'valid' length is max(u.size-v.size+1, 0),
   start v.size-1; empty result keeps the both-column
   orientation rule (0-by-1 when both column, else 1-by-0).

5. conv with empty v under 'same'/'valid' returns 0-by-0
   (conv_empty 88/163; the 'full' empty cases already match).
   conv([1 2],[],'same') is [0 0] (same size as u) and
   conv([1 2],[],'valid') is [0 0] (documented length(u)
   exception); actual 0-by-0 for both.  Patch: in
   _conv_builtin, v empty with shape same/valid returns
   zeros with the size/orientation of u; u empty with 'same'
   returns the size of u; 'full' with either empty stays
   0-by-0.

6. deconv rejects NaN/Inf coefficients instead of
   propagating them (deconv_nan_inf 138/138).
   [q,r] = deconv([1 NaN],[1 1]) is q=[1], r=[0 NaN]
   by long-division arithmetic (MATLAB deconv is filter-
   based and propagates); actual EvalError from the finite
   check in _poly_vec (26690).  Patch: deconv reads its
   vectors without the finite check (own helper or a flag on
   _poly_vec); roots/poly/residue keep the check (their
   NaN/Inf behaviour is unverified, see exclusions).

7. roots of the zero polynomial errors (roots_zero 69/69).
   roots([0 0]) is the empty column 0-by-1 (leading zeros
   stripped, as roots([0 0 1 -1]) already does, leaving the
   constant case roots([5]) already returns); actual
   EvalError.  Patch: in _roots_builtin, no nonzero
   coefficient returns np.empty((0,1)) instead of raising.

8. residue fourth output e (multiplicity) missing, and the
   inverse form residue(r,p,k,e) with it (residue_e 174/174).
   [r,p,k,e] = residue([1 1 1],[1 -5 8 -4]) is r=[-2;7;3],
   p=[2;2;1], k=[], e=[1;2;1]; actual EvalError (arity caps
   residue at three outputs, and a vector fourth argument is
   read as tol).  Patch: arity residue (-1,3) -> (-1,4);
   forward form computes e by grouping poles within tol in
   returned order (position within the repeated group);
   inverse form accepts a non-scalar fourth argument as e
   (scalar stays tol) -- with repeated poles already listed
   in p, invres(r,p,k) is unchanged; distinct p with e>1
   must be expanded before invres.

9. residue inverse with no poles errors
   (residue_inverse_empty 142/142).  [b,a] = residue([],[],
   [3]) is b=[3], a=[1]; actual EvalError "index out of
   range" from the b-trimming in the inverse branch.
   Patch: in _residue_builtin inverse branch, empty r/p
   returns b=k (row), a=[1] directly.

10. polyfit degree crashes instead of erroring
    (error_contract 24/342; the rest already error
    correctly).  polyfit([1 2 3],[2 4 6],Inf) raises
    OverflowError and degree 1+1i raises TypeError, both from
    int(deg) at 26533 before validation; MATLAB errors.
    Patch: validate deg is a finite real integer (reject
    complex, NaN, Inf) before int() in _polyfit_builtin.

Coordinator integration: apply the ten patches in mr.py
(arity table included), re-run fuzz_202.py -- expected
0 mismatches on all three seeds (5,086 cases) -- and
test_fuzz_202.py green.

Guard: test_fuzz_202.py (green pins for the exact ordinary
contract; TestCoreDefects202 one test per class above, red
until the coordinator applies the mr.py patches).
"""


def register(H):
    # No new names: the polynomial family is core builtins and
    # the loader forbids redefining one.  See the docstring.
    return {}
