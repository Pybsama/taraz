"""Plan-2 step 194 (Lane 2): accumarray differential fuzz -- no
new builtin; accumarray is a core builtin in mr.py
(_accumarray_builtin, step 38) and the extension loader raises
on a name collision, so an ext module cannot override it.  This
module therefore registers nothing; it records the defect
classes the fuzz found in the core implementation, with a
minimal repro and the exact fix each needs in mr.py, for the
coordinator (Lane 1 owns mr.py this run).

Witness: fuzz_194.py, seeded differential fuzz against an
independent Python reference written from the documented
MathWorks/Octave contract (subs rows are subscripts, one column
per dimension; scalar val reused; sz row vector / [n 1] / [1 n]
linear form; fun on the group's column vector in input order,
scalar or 1x1-cell result; @min/@max default fill sign rule and
logical false/true; min/max omit NaN, complex by magnitude then
phase; issparse needs fillval 0): 1,700 cases per seed,
mismatches 285 (seed 194194), 314 (seed 2718), 311 (seed 42)
-- 910/5,100 in total.  The ordinary contract is exact:
core_1d, core_2d, fun_handles (@sum/@mean/@min/@max/@prod),
fillval, sparse and custom funs (order, numel, cell result in
2-D) have 0 mismatches on every seed.  Excluded as unverified:
scalar sz, sz longer than the subs column count, fun as a char
name (Taraz extension), char/cell val, extreme-cancellation
summation order, issparse numeric values other than 0/1.
Harness bugs found and fixed during the run (sparse with the
@min/@max NaN default fill is an error, logical class only
when the fill is logical, single-row subs isolated into the
row_subs class) are not counted.

Defect classes (counts per seed 194194/2718/42, minimal repro,
expected MATLAB behaviour, exact mr.py patch):

1. A row-vector subs is read as a 1-D subscript list
   (row_subs 99/99, 82/82, 115/115 -- every case).
   accumarray([1 2], 10) is [0 10] (one subscript (1,2)),
   not [10;10]; accumarray([1 2], [10 20]) is an error
   (val has one element per subs ROW, here 1), not [10;20].
   Cause: _accumarray_builtin (mr.py:80046) treats any subs
   with 1 in its shape as a vector of 1-D subscripts.
   Patch: the vector branch applies only when
   sarr.shape[1] == 1 (column vector or scalar); a 1-by-k
   subs with k > 1 falls into the matrix branch (nd = k,
   one row).  test_arrayforms38.py::
   test_scalar_val_counts_and_row_subs pins the wrong
   behaviour and must be updated with the fix.

2. Summing complex values crashes (complex 15/19/20, plus
   the default-sum case in scalar_result).
   accumarray([1;1], [1+2i; 3]) and the same with @sum are
   4+2i, not TypeError: float() argument ... 'complex'.
   Cause: the fsum branch (80150) returns a Python complex
   scalar, and the result handling (80169) runs it through
   as_array, which forces dtype=float.
   Patch: in the result handling, accept a Python scalar
   directly (results[row] = out when isinstance(out,
   (int, float, complex, bool))) before the as_array path;
   that also fixes a custom fun returning a logical scalar
   losing its class (accumarray([1;2],[10;20],[],@(v) true)
   is logical [true;true], currently double [1;1]) when
   combined with class 6's dtype rule.

3. The fsum sum crashes or errors at the extremes
   (extreme_sum 22/33, 34/42, 23/35; nan_inf 3/5/5).
   accumarray([1;1], [1e308;1e308]) is Inf, not an uncaught
   OverflowError; accumarray([1;1;1], [Inf;-Inf;1]) is NaN,
   not EvalError "-inf + inf in fsum" (@(v) sum(v) already
   gives Inf/NaN correctly).
   Patch: wrap the math.fsum calls (80154-80158):
   OverflowError -> copysign(Inf, the overflowing part),
   ValueError (inf + -inf) -> NaN, per real/imag part.

4. Trailing singleton dimensions survive in the output
   (core_nd 18/34/25, cell_subs 15/5/6, sz_forms 2/3/4 --
   every mismatch in those classes is this shape defect).
   accumarray([1 1 1;2 2 1], [10;20]) is 2-by-2, not
   2-by-2-by-1; likewise cell subs with a singleton last
   dimension and an explicit sz ending in 1.
   Patch: return _trim_nd(out) for the dense result
   (9316 already does exactly this elsewhere); the sparse
   path is 2-D by construction.

5. Empty subs lose their column count (empty_subs 36/72,
   39/63, 39/67; zeros(0,1) cases pass).
   accumarray(zeros(0,2), [], [2 3]) is zeros(2,3), not a
   sz-length error; accumarray(zeros(0,3), 1, [2 3 4])
   likewise.  Cause: sarr.size == 0 sets nd = 1 (80044)
   regardless of the column count.
   Patch: when sarr.shape[0] == 0 and sarr.shape[1] > 0,
   nd = sarr.shape[1] with rows = [] (the 0-by-0 [] case
   keeps nd = 1).

6. Logical val with @min/@max loses class and fill
   (logical 12/48, 18/58, 16/63).
   accumarray([1;3], [true;true], [3 1], @min) is logical
   [true;false;true], not double [1;NaN;1];
   accumarray([1;3], [true;false], [3 1], @max) is logical
   [true;true;false], not double [1;0;0].
   Patch: track varr.dtype == bool; the @min/@max default
   fill for logical val is False/True (before the sign
   rule), and the output dtype is bool when fun is
   min/max, val is logical and the fill is default or
   logical (an explicit numeric fillval promotes to
   double, as now).

7. A cell-returning fun is rejected beyond 2-D
   (cell_nd 16/16, 24/24, 19/19 -- every case).
   accumarray([1 1 1;2 2 2], [10;20], [], @(v) {v}) is a
   2-by-2-by-2 cell array, not EvalError.  Cause: the
   cell_mode branch (80176) raises for len(shape) > 2, and
   CellArray itself is 2-D only.
   Patch: CellArray gains ND storage (shape tuple +
   column-major flat data, 2-D behaviour unchanged), then
   the cell branch builds the ND grid the same way the
   dense branch indexes results (unravel_index order="F").

8. Error contract: invalid inputs accepted or crashing
   (error_contract 29/100, 26/90, 25/103; the other 24 of
   32 probed forms already error correctly).
   Accepted today, errors in MATLAB: complex subs
   (accumarray([1+2i;2],[1;2]) silently drops the imaginary
   part), a matrix val whose numel matches the row count
   (accumarray([1;2;1;2],[10 30;20 40]) -- val must be a
   vector), a column-vector sz ([2;1] -- sz is a row
   vector), complex sz ([2+1i 1], imaginary part dropped),
   issparse as char ('yes') or non-scalar ([true true]).
   Crashing instead of EvalError: a cell fillval with a
   numeric fun (accumarray([1;3],[1;3],[3 1],[],{99}) ->
   TypeError from np.full).
   Patch: reject complex subs/sz in _af_int_vector's
   callers (check np.iscomplexobj before the float cast),
   require val to be scalar or a vector (min(shape) == 1),
   require sz to be a row vector, require issparse to be a
   logical/numeric scalar, and validate fillval is a
   numeric/logical scalar unless the fun result is a cell
   (then any scalar fill is placed as-is).

Guard: test_fuzz_194.py (green pins for the exact ordinary
contract; TestCoreDefects194 one test per class above).
Coordinator applied the mr.py patches same run: fuzz re-run
5,100 cases, 910 -> 0 mismatches on all three seeds, guard
green.  ND CellArray storage added (shape + column-major
flat, first page in data; 2-D behaviour unchanged).
"""


def register(H):
    # No new names: accumarray is a core builtin and the
    # loader forbids redefining one.  See the module docstring.
    return {}
