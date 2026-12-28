"""Plan-2 step 198 (Lane 2): FFT family differential fuzz -- no
new builtin; fft/ifft/fft2/ifft2/fftn/ifftn/fftshift/ifftshift
are core builtins in mr.py (_fft_builtin 30487, _fft2_builtin
30544, _fftn_builtin 30569, _fftshift_builtin 30610) and the
extension loader raises on a name collision, so an ext module
cannot override them.  This module registers nothing; it records
the defect classes for the coordinator (Lane 1 owns mr.py).

Witness: fuzz_198.py, seeded differential fuzz, NumPy for values
and the documented MathWorks contract around them (n [] or
nonnegative, n=0 empty; dim positive scalar, dim>ndims with n=[]
returns X; ifft conjugate-symmetry test gives real output,
'symmetric' ignores the second half, ifft2/ifftn take symflag;
fftn sz positive with length(sz)>=ndims; fftshift preserves
logical; no trailing singleton dims): 1,700 cases per seed,
mismatches 632 (seed 198198), 645 (2718), 621 (42) --
1,898/5,100.  Exact today: shift (non-logical) 0 mismatches on
every seed; core transform values, pad/truncate, row/column/ND
orientation, complex and NaN/Inf propagation are exact wherever
the classes below do not bite.  Excluded as unverified: fft2
m-only / [] m,n, single class, sparse input, arbitrary
non-Hermitian ifft2/ifftn 'symmetric' input, empty-result dtype.

Defect classes (minimal repro, expected, actual, exact patch):

1. n=0 rejected (zero_length 60/60, 84/84, 76/76 -- every case;
   also part of empty).  n is documented [] or a NONNEGATIVE
   integer; n=0 returns an empty matrix, size 0 along dim:
   fft([1 2 3],0) is 1-by-0, fft([1;2],0) 0-by-1,
   fft([1 2;3 4],0,2) 2-by-0.  Actual: EvalError from
   _fft_length (30470, n<1).  Patch: _fft_length gains
   allow_zero (fft/ifft only; fft2 m/n stay positive); the
   n==0 path returns zeros with shape[dim]=0 (complex).

2. ifft family never returns real on conjugate-symmetric input
   (ifft_autoreal 122/136, 156/174, 150/165; most of core_ifft,
   fft2, fftn, nan_inf mismatches are this).  Documented: ifft
   tests conjugate symmetry (v(k)=conj(v(-k)), DC/Nyquist real)
   and symmetric input gives REAL output; same for ifft2/ifftn.
   ifft(fft([1 2 3])) is real [1 2 3], ifft([4 0 0]) real,
   ifft(5) real 5, ifft2(fft2([1 2;3 4])) real.  Actual: always
   complex (zero imaginary parts, isreal false).
   Patch: after pad/truncate, exact Hermitian test over the
   transform axes (all vectors/pages); if symmetric and
   symflag != 'nonsymmetric', return out.real (snap tiny as the
   symmetric branch already does).

3. 'symmetric' uses the whole input instead of ignoring the
   second half (symmetric_flag 93/151, 90/168, 89/151; the rest
   pass only when the input already is symmetric).
   ifft([1 10 2 99],'symmetric') treats the input as
   [1 10 2 10] and is [5.75 -0.25 -4.25 -0.25]; actual
   real(ifft(X)) = [28 -0.25 -26.5 -0.25].  DC/Nyquist
   imaginary parts are likewise ignored:
   ifft([1+5i 10 2+7i 99],'symmetric') is the same vector.
   Patch: before the inverse transform, symmetrize along dim:
   keep indices 0..floor(N/2) (drop imag at 0 and at N/2 for
   even N), replace k>floor(N/2) with conj(index N-k).

4. ifft2/ifftn reject symflag (52 of the ifft_autoreal
   mismatches on seed 198198).  Documented syntaxes
   ifft2(___,symflag) / ifftn(___,symflag):
   ifft2(fft2([1 2;3 4]),'symmetric') is real [1 2;3 4],
   ifft2(Y,2,2,'symmetric'), ifftn(Y,'nonsymmetric') likewise.
   Actual: EvalError (string treated as m / sz).
   Patch: pop a trailing 'symmetric'/'nonsymmetric' string in
   _fft2_builtin/_fftn_builtin for the ifft names (error for
   fft2/fftn, as fft already does), thread into class 2/3.

5. dim beyond ndims mishandled (dim_beyond 27/54, 31/60, 30/73;
   also core_fft/core_ifft dim-3 cases).  Documented:
   fft(X,[],dim) with dim>ndims returns X itself --
   fft([1 2],[],3) is real [1 2], fft([true false],[],3)
   logical.  Actual: complex 1-by-2-by-1.  With n=1 the result
   is complex but trimmed: fft([1 2],1,3) is 1-by-2, actual
   1-by-2-by-1.  Patch: dim>=ndim and n absent/[] -> return the
   input as-is (before _numeric_arg conversion, to keep
   logical); otherwise _trim_nd the output (class 6).

6. Trailing singleton dimensions survive (fftn sz ending in 1,
   dim-beyond n=1, empty dim-3: fftn([1 2;3 4],[2 2 1]) is
   2-by-2, actual 2-by-2-by-1).  Patch: return _trim_nd(out)
   (9346) from all four builtins.

7. Empty input: default dim is always 1 (part of empty
   22/71, 23/68, 31/79; the rest is class 1/5/6).  A 0 size is
   non-singleton, so fft(zeros(1,0),2) transforms along dim 2
   and is 1-by-2 zeros; actual 2-by-0.  fft(reshape([],1,0,2),4)
   is 1-by-4-by-2, actual 4-by-0-by-2.  Cause: mat.size==0
   forces dim=0 (30519).  Patch: dim =
   _first_nonsingleton(mat.shape) for empty too (0 size != 1;
   the all-singleton scalar still defaults to dim 1).

8. fftshift/ifftshift drop the logical class (logical_shift
   95/95, 71/71, 76/76 -- every case).  fftshift([true false
   true]) is logical [true true false]; actual double [1 1 0]
   (_numeric_arg converts).  Patch: in _fftshift_builtin, if
   the input array dtype is bool, shift it directly without
   _numeric_arg (dim validation unchanged).

9. fftn/ifftn accept short sz (fftn_short_sz 21/21, 20/20,
   14/14 -- every case).  Documented: length(sz) must be at
   least ndims(X), sz positive integers.  fftn([1 2;3 4],[2])
   and fftn([1 2;3 4],[]) are errors; actual: computed with
   trailing dims at natural length.  Patch: raise EvalError
   when len(siz) < ndims (trimmed) or sz is [].

10. Error contract: crashes and an accepted [] dim
    (error_contract 24/146, 24/162, 17/157; the rest already
    error correctly).  Crashing instead of EvalError:
    fft([1 2],Inf), fft([1 2],2,Inf), fftshift([1 2],Inf),
    fft2([1 2],Inf,2), fftn([1 2],[Inf 2]) -> OverflowError;
    fft([1 2],2,1+1i) -> TypeError (also fftshift complex dim).
    Patch: finite/complex checks in _fft_length, the fftn sz
    loop, and _dim_arg (27154 -- shared, check its other
    callers).  Correction at integration: the lane also claimed
    an explicit [] dim (fft([1 2],2,[])) is a documented error;
    that was unverified and contradicts the core contract
    ifft(X,[],[],'symmetric'), so [] dim keeps the default
    dimension and the two cases left the fuzz error list.

Coordinator integration: all ten classes fixed in mr.py;
fuzz_198.py re-run 0 mismatches on all three seeds (5,100
cases), guard test_fuzz_198 green.

Guard: test_fuzz_198.py (green pins for the exact ordinary
contract; TestCoreDefects198 one test per class above).
"""


def register(H):
    # No new names: the FFT family is core builtins and the
    # loader forbids redefining one.  See the module docstring.
    return {}
