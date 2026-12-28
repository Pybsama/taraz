"""Plan-2 step 214 (Lane 2): sorting family differential
fuzz -- no new builtin; sort/sortrows/issorted/
issortedrows/topkrows/mink/maxk are core builtins in
mr.py (_sort_options 23087, _sort_builtin 23140,
_sortrows_builtin 23288, _af_sort_key 81215,
_af_slice_sorted 81221, _issorted_parse 81254,
_issorted_builtin 81298, _issortedrows_builtin 81342,
_k42_key/_k42_order 83323, _k42_minkmaxk 83357,
_k42_topkrows 83495) and the extension loader raises on
a name collision for ext_fuzz* modules, so an ext module
cannot override them.  This module registers nothing; it
records the defect classes for the coordinator (Lane 1
owns mr.py), exactly as steps 198/202/206/210 did.

Witness: fuzz_214.py, seeded differential fuzz against
NumPy stable argsort judged through the documented
MathWorks contract (directions, MissingPlacement,
ComparisonMethod real/abs with phase tie-break in
(-pi, pi], stable ties, dim, empty shapes, logical/
char/cellstr/string/categorical/datetime/duration/
table/sparse inputs, error contract): 2,040 cases on
each of seeds 214214 / 2718 / 42, mismatches 441 / 425 /
415 -- 1,280 / 6,120.  Exact today (0 mismatches on
every seed): sort real (0/660) and complex (0/540)
values+indices incl. NaN/Inf, dim beyond ndims, ND,
MissingPlacement and ComparisonMethod; sort logical/
char/cellstr/string/categorical; sortrows numeric
(0/600) incl. signed columns, direction scalar/cell,
MissingPlacement, ComparisonMethod, and cellstr/char;
issorted numeric ordinary, cellstr and char;
issortedrows numeric ordinary (1/292, class 9);
topkrows numeric/complex/table ordinary, datetime
sort/topkrows, sparse mink/issortedrows; string-scalar
options in issorted/issortedrows/topkrows.  Excluded as
unverified: single/int class preservation, option
case/whitespace, repeated options, empty column spec,
logical dim/k, mink/maxk on string/categorical/char,
issorted on tables, name-values on text inputs,
monotonic with auto missing placement, char matrices.

Defect classes (counts summed over the three seeds,
minimal repro, expected, actual, exact patch):

1. String-scalar options rejected by sort/sortrows
   (string_options_sort 60/60, string_options_sortrows
   42/42; issorted/issortedrows/topkrows/mink accept).
   [B,I] = sort([3 1],"descend") and sortrows(A,1,
   {"descend"}) are documented; actual EvalError,
   because _sort_options and the sortrows trailing-arg
   parse test isinstance(arg, str).  Patch: read every
   option through _text_of (char and scalar string) in
   _sort_options (23087) and _sortrows_builtin (23288),
   including name-value values and cell-direction
   entries.

2. sortrows rejects string/categorical/datetime input
   (sortrows_string 47/47, sortrows_categorical 47/47,
   datetime_sortrows 18/18).  [B,I] = sortrows(["b";"a"])
   wants I = [2;1]; actual EvalError "input must be
   numeric/logical, cellstr or char".  Patch in
   _sortrows_builtin: accept _GRID inputs like the
   topkrows _k42_row_keys path (string/categorical by
   value/category order with undefined missing,
   datetime/duration by value), honouring column,
   direction, MissingPlacement.

3. sortrows table name-values rejected
   (sortrows_table_missing 59/59, sortrows_table
   ComparisonMethod subset 16 mismatches).
   sortrows(T,'Var1','descend','MissingPlacement',
   'first') and 'ComparisonMethod','abs' are
   documented; actual EvalError "variable
   'MissingPlacement' is not in the table".  Patch in
   the TableArray branch of _sortrows_builtin: parse
   the two name-value pairs out of the argument list
   and apply them in compare_rows (missing placement
   pin; abs/real key for numeric columns).

4. issorted rejects string/categorical/datetime/
   duration input (issorted_string 42/42,
   issorted_categorical 35/35, issorted_datetime
   38/38, issorted_duration 52/52).  issorted(["a";"b"])
   is true; actual EvalError from the _TYPED branch.
   Patch in _issorted_builtin (81298): _GRID inputs
   slice like sort's grid path (string/categorical
   with missing placement, datetime/duration by
   value), directions incl. strict/monotonic.

5. issorted crashes on empty input along the operating
   dimension (issorted_num 20/540, every one an empty
   slice; empty_shapes subset).  issorted(zeros(0,1))
   and issorted([]) are true; actual EvalError
   "cannot reshape array of size 0 into shape
   (0,newaxis)" from slices.reshape(moved.shape[0], -1)
   at 81337.  Patch: reshape(moved.shape[0],
   prod(moved.shape[1:])) with an explicit product.

6. issorted 'rows' mode drops/rejects its arguments
   (issorted_rows_mode 44/150).  issorted([2 1;1 2],
   'rows',2) is true (rows sorted by column 2);
   actual false -- the column is parsed as dim and
   discarded, negative columns error, and
   MissingPlacement/ComparisonMethod are ignored.
   Patch in _issorted_builtin: when rows_mode, forward
   the remaining arguments (column, direction,
   name-values) to _issortedrows_builtin instead of
   [a[0]] alone; _issorted_parse must not consume the
   column as dim after 'rows'.

7. issortedrows cell direction and ComparisonMethod
   missing (issortedrows_cell_direction 66/66,
   issortedrows_comparison 92/92).
   issortedrows([3;1],1,{'descend'}) is true and
   issortedrows([1+2i;2+1i],'ComparisonMethod','real')
   is true; actual EvalError (cell fed to the numeric
   column parser; 'ComparisonMethod' likewise).
   Patch in _issortedrows_builtin (81342): accept a
   direction cell with one entry per column (as
   sortrows does) and the ComparisonMethod name-value,
   threading the method into row_key/_af_sort_key.

8. issortedrows rejects cellstr/string/categorical/
   table/datetime input (29/29, 36/36, 32/32, 23/23,
   30/30).  issortedrows({'a';'b'}) is true; actual
   EvalError "numeric matrix required".  Patch in
   _issortedrows_builtin: row keys for CellArray,
   _GRID (string/categorical/datetime/duration) and
   TableArray (variable name/index/direction forms,
   as sortrows table), reusing the sortrows table
   cell_key logic.

9. issortedrows missing key poisons tuple comparison
   (issortedrows_num 1/292).
   issortedrows([NaN NaN;NaN 1;2 0],'MissingPlacement',
   'first') is true; actual false, because row_key
   pairs the missing rank with _af_sort_key(NaN) =
   (nan, nan) and NaN tuple comparisons are false.
   Patch: missing entries carry value (0.0, 0.0), as
   _order_indices already does.

10. mink/maxk/topkrows 'abs' tie-break is by value,
    not phase (mink_maxk_abs_tie 21/83, mink_maxk
    abs subset, string_options mink/maxk subset,
    topkrows abs subset).  mink([-2 2],2,
    'ComparisonMethod','abs') wants [2 -2] (phase 0
    before pi, as sort gives); actual [-2 2], and
    maxk gives [2 -2] where sort descend gives
    [-2 2].  _k42_key returns (abs(f), f) for real f.
    Patch in _k42_key (83323): real abs key is
    (abs(f), 0.0 if f >= 0 else pi).

11. Phase -pi not normalised in mink/maxk/issorted
    (mink_maxk_neg_pi 97/97).  mink([complex(-1,-0)
    exp(3i) 0],3) wants I = [3 2 1] (phase of -1-0i
    is pi in (-pi, pi]); actual [3 1 2], and
    issorted([exp(3i);complex(-1,-0)]) is false
    instead of true.  _k42_key uses atan2 and
    _af_sort_key (81215) uses np.angle, neither
    mapping -pi to pi as _order_indices does.
    Patch both: if angle == -pi: angle = pi.

12. k = 0, direction-cell broadcast, negative column
    with direction, sort dim Inf (errors 32/300).
    mink([3 1],0), maxk([3 1],0) and topkrows(A,0)
    succeed (k is a positive integer: error);
    topkrows(A,1,[1 2],{'descend'}) broadcasts the
    single cell entry (cell direction is per column:
    error, as sortrows already enforces);
    issortedrows([1;3],-1,'descend') returns true by
    silently flipping the column sign (error, as
    sortrows); sort([3 1],Inf) raises a raw
    OverflowError instead of EvalError.  Patch:
    _k42_int(..., lo=1) for the three k arguments;
    track cell directions in _k42_topkrows and require
    len == len(cols); issortedrows direction after a
    negative column is an EvalError; _sort_options dim
    must be finite before int().

13. mink/maxk reject datetime/duration
    (mink_maxk_datetime 91/91, duration_mink 30/30).
    mink(datetime(2024,1,[3;1]),1) is 01-Jan-2024;
    actual EvalError from as_array.  Patch in
    _k42_minkmaxk (83357): _GRID ordered inputs
    (datetime/duration) slice and order by value like
    sort's grid path, missing last.

14. Sparse input rejected by sort/sortrows/topkrows
    (sparse_sort 34/34, sparse_sortrows 26/26,
    sparse_topkrows 24/24; sparse mink/issortedrows
    already work).  sort(sparse([3 0 1])) is [0 1 3];
    actual EvalError.  Patch: SparseArray -> .full()
    at the top of _sort_builtin, _sortrows_builtin
    and _k42_row_keys (values judged; whether the
    result stays sparse was not judged).

15. Empty cell/string shape lost, breaking sorting
    shapes (empty_shapes 36/210, topkrows empty
    cell/string subset).  sort(cell(0,2)) wants B and
    I 0-by-2; actual both 0-by-0, because cell(0,2)
    and strings(0,3) themselves carry shape (0,0),
    and topkrows(cell(0,2),1,[1]) then reports
    column 1 out of range.  Patch at the CellArray/
    StringArray constructors (outside the sorting
    family): preserve the requested empty shape.

16. topkrows text descending breaks when the first
    row in the current order is missing in the sort
    column (topkrows_string non-empty subset).
    topkrows([missing "z";"a" "y";"c" "x"],3) wants
    I = [3;2;1]; actual [2;3;1] (ascending), because
    _k42_order decides "text" from values[0] only and
    a missing first value has a numeric key.  Patch
    in _k42_order (83343): text if any present value
    is a string.

Coordinator integration: apply the sixteen patches in
mr.py, re-run fuzz_214.py -- expected 0 mismatches on
all three seeds (6,120 cases) -- and test_fuzz214.py
green.

Guard: test_fuzz214.py (green pins for the exact
ordinary contract; TestCoreDefects214 one test per
class above, red until the coordinator applies the
mr.py patches).
"""


def register(H):
    # No new names: the sorting family is core builtins
    # and the loader forbids redefining one.  See the
    # docstring.
    return {}
