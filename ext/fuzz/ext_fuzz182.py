"""Plan-2 step 182 (Lane 2): mov* family differential fuzz --
no new builtin; the eight names (movmean, movsum, movmedian,
movstd, movvar, movmin, movmax, movprod) are core builtins in
mr.py (_mov_builtin, step 37) and the extension loader raises
on a name collision, so an ext module cannot override them.
This module therefore registers nothing; it records the defect
classes the fuzz found in the core implementation, with a
minimal repro and the fix each needs in mr.py, for the
coordinator (Lane 1 owns mr.py this run).

Witness: fuzz_182.py, seeded differential fuzz against the
MathWorks contract implemented independently in the harness
(per-element window extraction, long-double reference):
4570 cases per seed, mismatches 523 (seed 182182), 526
(seed 2718), 513 (seed 42) -- 1562/13710 in total, unchanged
after this step because no ext-side fix is possible.  The
ordinary contract is otherwise exact: core 7707/7707, complex
1350/1350, logical 360/360, scalar 406/406, error contract
480/480 across the three seeds (odd/even centring, [kb kf],
dim, Endpoints shrink/discard/fill/numeric, omitnan/
includenan and the movmin/movmax omit-by-default rule, NaN/Inf
windows, all-NaN identities, orientation, movstd/movvar w).

Defect classes (counts over the three seeds, minimal repro,
expected MATLAB behaviour):

1. dim beyond ndims materialises trailing singleton
   dimensions, and a very large dim errors (732 mismatches).
   movmean([1 2;3 4],3,3) is 2x2x1, not 2x2;
   movmean([1 2;3 4],3,50) errors ("dimensions do not
   agree"), not [1 2;3 4].  Fix: when dim > ndims the
   operating length is 1; compute without reshaping A to
   dim dimensions and return A's size, except that
   'discard' with a window wider than 1 yields length 0
   along that dimension (2x2x0 for k=3, dim=3 -- already
   correct) while k=1 discard returns A's size.
2. Empty input returns A unchanged even under 'discard'
   (71).  movmean(zeros(0,3),3,2,'Endpoints','discard') is
   0x3, not 0x1; movmean(zeros(3,0),3,'Endpoints','discard')
   is 3x0, not 1x0.  Fix: drop the arr.size == 0 early
   return and let the general path run (it already handles
   zero rows once the output length is computed from the
   operating dimension, default dim included).
3. Extreme-scale overflow/underflow in the statistic itself
   (34: movmean 7, movmedian 2, movstd 25).
   movmean([1e308 1e308],2) is [1e308 Inf], not
   [1e308 1e308] -- the window sum overflows before the
   division, although _accurate_sum already takes a divide
   argument for exactly this.  movmedian([1.2e308 8e307],2)
   ends in Inf, not 1e308 -- the even-count average
   (a+b)/2 overflows.  movstd([1e200 2e200],2) is [0 Inf],
   not [0 7.071e199], and movstd([1e-200 2e-200],2) is
   [0 0], not [0 7.071e-201] -- the squared deviations
   overflow/underflow in double although the standard
   deviation is finite (movvar is correct: its true value
   really does overflow/underflow).  Fix: divide in long
   double for movmean, average the two middle values in
   long double for movmedian, and accumulate movstd's
   squared deviations in long double (or scale by the
   window maximum) before the square root.
4. A complex 'Endpoints' fill value is silently truncated
   to its real part (149/192).  movmean([1 2 3],3,
   'Endpoints',1+2i) is [1.333 2 2] real, not
   [1.333+0.667i 2 2+0.667i].  The padded array is built
   with dtype=float whenever A is real, so the fill's
   imaginary part is discarded (and with it the complex
   magnitude ordering for movmin/movmax/movmedian).
   Fix: promote to complex when the fill value is complex.
5. 'omitnan' and 'includenan' together are accepted, last
   one wins (96/96).  movmean([1 NaN 3],3,'omitnan',
   'includenan') should error, as in MATLAB.  Fix: track
   whether a nanflag was already given and error on the
   conflicting pair (aliases omitmissing/includemissing
   included).
6. 'SamplePoints' is rejected by name (144/144), although
   it is documented MathWorks syntax: the window length is
   then in sample-point units, [kb kf] reaching kb units
   back and kf forward from each sample point and a scalar
   k covering [t(i)-k/2, t(i)+k/2].  movmean([1 2 3 4],2,
   'SamplePoints',[0 1 3 6]) should be [1.5 2 3 4].
   (Step 37 rejected it deliberately rather than misread
   it; this records the gap with a count.)
7. datetime and duration input is rejected (24 + 24).
   movmean(seconds([1 2 4 8]),3) and
   movmean(datetime(2024,1,[1 2 4 8]),3) both error;
   MATLAB returns a duration/datetime moving mean (and
   likewise for the siblings).  Table/timetable input is
   likewise documented and likewise rejected (not fuzzed).
8. The documented second output of movstd/movvar is
   missing (288/288).  [s,mu] = movstd([1 2 3],3) errors
   ("1 output"); MATLAB also returns the moving mean mu =
   [1.5 2 2.5] of the elements used, under the same
   window/Endpoints/nanflag.  Fix: arity (-1, 2) for
   movstd/movvar and a multi_out return.

Uncounted observations: the padded window array is
O(rows * (kb+kf+n)), so a huge count window on a short
vector allocates O(k) memory where MATLAB needs O(n)
(movmean([1 2 3],100000000) pads to ~1e8 doubles);
duplicate 'Endpoints' pairs, a dim after the nanflag,
logical k/dim/w and a column [kb;kf] are accepted where
the documented syntax is stricter -- unverified against
MATLAB, so not counted as mismatches.

Guard: test_fuzz_182.py (green pins for the exact ordinary
contract; TestCoreDefects182 one test per class above).

Coordinator resolution (same run): all eight classes fixed in
mr.py (_mov_builtin/_mov_stat: dim beyond ndims, empty discard
shape, long-double extremes, complex fill, conflicting
nanflags, SamplePoints, datetime/duration, movstd/movvar
second output mu).  Re-run: 4,570 cases x 3 seeds
(182182/2718/42), mismatches 1,562 -> 0; guard 16/16 green;
core 1,866 green.  One guard arithmetic slip corrected
(datetime movmean third value 11/3, not 10/3).
"""


def register(H):
    # No new names: every mov* name is a core builtin and the
    # loader forbids redefining one.  See the module docstring.
    return {}
