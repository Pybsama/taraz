"""Plan-2 step 210 (Lane 2): linear-algebra family
differential fuzz -- no new builtin; eig/svd/qr/lu/chol/
pinv/rank/cond are core builtins in mr.py (_eig_builtin
24207, _svd_builtin 26015, _qr_builtin 26039, _lu_builtin
26110, _chol_builtin 26147, _rank_pinv_builtin 26256,
_cond_builtin 26283) and the extension loader raises on a
name collision for ext_fuzz* modules, so an ext module
cannot override them.  This module registers nothing; it
records the defect classes for the coordinator (Lane 1
owns mr.py), exactly as steps 198/202/206 did.

Witness: fuzz_210.py, seeded differential fuzz against
NumPy/SciPy values judged through the documented MathWorks
contract (outputForm/algorithm options, normalisation,
tol formulas, nonfinite behaviour): 2,060 cases on each of
seeds 210210 / 2718 / 42, mismatches 522 / 542 / 533 --
1,597 / 6,180.  Exact today (0 mismatches on every seed):
eig values (general/complex/symmetric/Hermitian/skew/
triangular/Jordan/scaled diag) and [V,D]/[V,D,W] residuals,
unit norms, symmetric orthonormality and W = V; svd values
and full/econ factors (descending nonnegative S, unitary
U/V, reconstruction, empty shapes); qr full/econ factors
and pivoted diag(R) decreasing; lu [L,U]/[L,U,P]/vector/
combined forms on rectangular, singular and complex input
(multiplier bound 1 real, sqrt(2) complex -- LAPACK
|re|+|im| pivoting); chol upper/lower/flag, named-triangle
reading, positive diagonal, failure flag and leading-block
factor (0/600 over the three chol classes); pinv/rank/cond
ordinary values incl. rectangular cond p=2, singular cond
Inf, explicit-tol rank; error contract for nonsquare,
bad options, too many inputs/outputs, char input, NaN in
eig/svd.  Excluded as unverified: sparse forms, single/int
classes, N-D forms, option case/whitespace, negative/NaN
tol, two-output svd, chol imaginary diagonal, exact
sign/pivot/order choices MATLAB does not document.

Defect classes (counts summed over the three seeds, minimal
repro, expected, actual, exact patch):

1. eig 'chol'/'qz' algorithm missing (eig_algorithm
   150/150).  [V,D] = eig(A,B,'qz') and eig(A,B,'chol')
   are documented, and outputForm combines with them:
   [V,d] = eig(A,B,'chol','vector') is four inputs.
   Actual EvalError for every form.  Patch in
   _eig_builtin (24207): allow up to 4 inputs; parse
   'chol'/'qz' into an algorithm variable beside
   balance/vector; the Hermitian-definite path of class 3
   runs unless algorithm == 'qz' (MATLAB: 'chol' is the
   default there, QZ otherwise and whenever A or B is not
   symmetric); other cases keep the SciPy QZ path.

2. eig one-output 'matrix' form ignored (eig_forms
   67/240; every other form exact).  D = eig(A,'matrix')
   is the diagonal eigenvalue matrix (documented
   example); actual is the column vector, because the
   requested <= 1 branch returns d.reshape(n,1)
   unconditionally.  Patch: track outputForm explicitly
   (None/'vector'/'matrix'); one output returns the
   diagonal matrix iff form == 'matrix', column otherwise;
   two/three outputs return column iff form == 'vector'.

3. eig symmetry detection is allclose-and-real-only
   (eig_near_symmetric 120/120, eig_generalized
   Hermitian-definite subset 60/300).  (a) d = eig([0
   1000;1000.005 0]) is +-1000.0025 (the true
   nonsymmetric eigenvalues; MATLAB symmetry detection is
   exact); actual +-1000.005, because np.allclose(rtol=
   1e-5) calls it symmetric and eigh reads one triangle.
   (b) [V,D] = eig([2 1i;-1i 3],[2 0;0 1]) (Hermitian A,
   Hermitian PD B, default 'chol' algorithm) has V
   B-orthonormal, V'*B*V = I; actual B-norms 1.83/1.05,
   because the symmetric-definite path requires real
   matrices and complex Hermitian falls to general QZ.
   Patch: exact detection -- herm = array_equal(mat,
   mat.conj().T), same for B; standard problem herm ->
   np.linalg.eigh (W = V); generalised herm A + herm PD
   B (Cholesky test) -> scipy.linalg.eigh(mat, bmat),
   W = V; drop both allclose checks.

4. Inf input to eig/svd/rank not an error (eig_edge_error
   18/180, svd_edge_error 9/120, errors_misc rank subset
   6/120; NaN already errors).  eig/svd document "Input
   must not contain NaN or Inf" and rank is built on svd.
   d = eig([Inf 0;0 1]) actual [NaN;NaN]; s = svd([Inf 1;
   2 3]) actual [NaN;NaN]; rank([Inf 1;2 3]) actual 0.
   Patch: in _eig_builtin/_svd_builtin/_rank_pinv_builtin
   (rank branch), raise EvalError unless np.all(
   np.isfinite(mat)) (and bmat for eig).  pinv/cond
   nonfinite are classes 13/15, qr/lu class 8.

5. svd outputForm 'vector'/'matrix' missing
   (svd_outputform 180/180).  [U,S,V] = svd(A,'vector')
   returns S as a column vector, S = svd(A,'matrix') the
   diagonal matrix, and both combine with 'econ'/0:
   svd(A,'econ','vector'), svd(A,0,'vector').  Actual
   EvalError.  Patch in _svd_builtin (26015): accept up
   to 3 inputs; parse 'econ', 0, 'vector', 'matrix' in
   any order; S is the column of singular values iff
   form == 'vector' or (one output and form != 'matrix'),
   else the diagonal matrix of the factorisation shape.

6. svd(A,0) is economy even when m <= n (svd_zero_form
   46/120, exactly the wide cases).  Documented: m > n
   svd(A,0) = svd(A,'econ'), m <= n svd(A,0) = svd(A)
   full.  [U,S,V] = svd([1 2 3;4 5 6],0) wants S 2-by-3,
   V 3-by-3; actual S 2-by-2, V 3-by-2.  Patch: the 0
   option sets econ = (m > n), not True.

7. qr 'matrix' outputForm missing and qr(A,0) permutation
   not a vector (qr_pivot 78/270 + qr_forms 72/150).
   [Q,R,P] = qr(A,'matrix') and qr(A,'econ','matrix') are
   documented (matrix is the default form); actual
   EvalError.  qr(A,0) is documented as exactly
   qr(A,'econ','vector'), so [Q,R,p] = qr(A,0) wants p a
   row permutation vector; actual P is the matrix.
   Patch in _qr_builtin (26039): accept 'matrix' (vector
   = False); the 0 option sets econ = True AND
   vector = True.

8. qr/lu reject nonfinite input instead of returning NaN
   factors (qr_edge 37/150, lu_edge nonfinite subset
   37/180).  MATLAB's LAPACK path propagates: [Q,R] =
   qr([NaN 1;2 3]) and [L,U] = lu([Inf 1;2 3]) return
   factors containing NaN, no error.  Actual EvalError
   "array must not contain infs or NaNs" (SciPy
   check_finite default).  Patch: pass check_finite=False
   to scipy.linalg.qr (both calls) and scipy.linalg.lu.

9. lu empty rectangular shapes all 0-by-0 (lu_edge empty
   subset 76/180).  Dimension formulas (k = min(m,n):
   L m-by-k, U k-by-n, P m-by-m, p length m, Y m-by-n):
   [L,U,P] = lu(zeros(3,0)) wants L 3-by-0, U 0-by-0,
   P = eye(3), p = [1 2 3] with 'vector'; lu(zeros(0,3))
   wants U 0-by-3 and Y = lu(zeros(0,3)) is 0-by-3.
   Actual every output 0-by-0.  Patch in _lu_builtin
   (26110): replace the m == 0 or n == 0 branch with the
   shape formulas (L zeros(m,k) with unit diagonal where
   it fits, U zeros(k,n), P eye(m), p arange row,
   combined Y zeros(m,n)), honouring requested/vector.

10. pinv with explicit tol conjugates complex results
    (pinv_values 61/270, exactly the complex-tol cases;
    real and default-tol ordinary cases exact).
    B = pinv([1+1i 2;3 4-1i],0.01) wants the inverse
    [-0.7-1.1i 0.2+0.6i;0.3+0.9i 0.2-0.4i]; actual is
    its conjugate.  Patch in _rank_pinv_builtin (26256):
    vt.T -> vt.conj().T and u.T -> u.conj().T in the tol
    branch (the class-11 rewrite subsumes this).

11. pinv default tolerance is NumPy's, not MATLAB's
    (pinv_default_tol 137/150).  Documented default tol =
    max(size(A))*eps(norm(A)); np.linalg.pinv uses
    rcond = 1e-15 relative.  pinv(diag([1 5e-16])) wants
    diag(1,2e15) (tol = 2*eps(1) = 4.44e-16 keeps
    5e-16); actual diag(1,0).  In the other direction a
    40-by-40 diag with one sv = 4.44e-15 wants that
    direction dropped (tol = 40*eps(1) = 8.88e-15);
    actual keeps it at 2.25e14.  Patch: always form pinv
    from the SVD (as the tol branch does) with
    tol = max(mat.shape)*np.spacing(sv[0]) when tol is
    not given; never call np.linalg.pinv.

12. pinv drops singular values equal to tol
    (pinv_boundary 41/60).  Documented: singular values
    SMALLER than tol are treated as zero, so sv == tol
    is kept: pinv(diag([2 0.5]),0.5) wants diag(0.5,2);
    actual diag(0.5,0) (keep = sv > tol).  Patch:
    keep = (sv >= tol) & (sv > 0).

13. pinv nonfinite input not NaN (pinv_nonfinite
    11/11).  Since R2021b pinv returns NaN values for
    NaN/Inf input: pinv([NaN 1;2 3]) is a 2-by-2 all-NaN
    matrix; actual EvalError (NaN) or zeros (Inf).
    Patch: nonfinite mat -> np.full((n,m), nan).

14. rank default tolerance uses smax*eps, not eps(smax)
    (rank_default_tol 120/120).  Documented tol =
    max(size(A))*eps(norm(A)); np.linalg.matrix_rank
    uses smax*max(m,n)*eps, larger by the factor smax
    inside a binade.  rank(diag([1.9 6e-16])) wants 2
    (tol = 2*eps(1.9) = 4.44e-16); actual 1.  Patch:
    rank branch counts sv > tol with tol defaulting to
    max(mat.shape)*np.spacing(sv[0]) (0 for empty/zero),
    explicit tol unchanged (sv > tol is correct there).

15. cond empty/nonfinite/tiny-singular-value
    (cond_edge 91/139; ordinary values exact).
    cond([]) is 0 by documented convention, actual 1.
    cond returns NaN for nonfinite input (R2021b):
    cond([NaN 1;2 3]) actual EvalError, cond([Inf 1;2 3],
    1) actual Inf.  The rank pre-check turns huge finite
    condition numbers into Inf: cond(diag([1 1e-17]))
    wants 1e17, actual Inf (same for p = 1).
    Patch in _cond_builtin (26283): empty -> 0;
    nonfinite -> NaN; drop the matrix_rank pre-check --
    p = 2: sv[0]/sv[-1] with sv[-1] == 0 -> Inf;
    p != 2 square: norm(A,p)*norm(inv(A),p) with a
    LinAlgError from inv -> Inf; rectangular p != 2
    stays an EvalError (already correct).

16. String-scalar options rejected family-wide
    (string_options 180/180).  Current MATLAB accepts
    "econ"/"vector"/"lower"/"fro" wherever 'econ' etc.
    work; actual EvalError from every builtin (isinstance
    str checks, cond falls into scalar()).  Patch: read
    options through _text_of (8542, already handles char
    and scalar string) in _eig_builtin, _svd_builtin,
    _qr_builtin, _lu_builtin, _chol_builtin and the
    'fro' branch of _cond_builtin.

Coordinator integration: apply the sixteen patches in
mr.py, re-run fuzz_210.py -- expected 0 mismatches on all
three seeds (6,180 cases) -- and test_fuzz210.py green.

Guard: test_fuzz210.py (green pins for the exact ordinary
contract; TestCoreDefects210 one test per class above,
red until the coordinator applies the mr.py patches).
"""


def register(H):
    # No new names: the linear-algebra family is core
    # builtins and the loader forbids redefining one.
    # See the docstring.
    return {}
