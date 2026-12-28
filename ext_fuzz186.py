"""Plan-2 step 186 (Lane 2): set-operations family differential
fuzz -- no new builtin; the seven names (unique, ismember,
intersect, union, setdiff, setxor, ismembertol) are core
builtins in mr.py and the extension loader raises on a name
collision, so an ext module cannot override them.  This module
therefore registers nothing; it records the defect classes the
fuzz found in the core implementation, with a minimal repro
and the exact fix each needs in mr.py, for the coordinator
(Lane 1 owns mr.py this run).

Witness: fuzz_186.py, seeded differential fuzz against the
MathWorks contract implemented independently in the harness
(column-major items, missing-distinct NaN, magnitude/phase
complex order, orientation and index rules, ismembertol
abs(u-v) <= tol*DS with DS = max(abs([A(:);B(:)]))):
6,229 cases per seed, mismatches 1,301 (seed 186186), 1,305
(seed 2718), 1,311 (seed 42) -- 3,917/18,687 in total,
after the coordinator applied the mr.py patches below (plus
complex(a,b) placing parts directly, CellArray keeping an
empty column count, and mixed real/complex sorted order by
magnitude/phase) the same fuzz re-ran to 0 mismatches on all
three seeds (6,229 x 3).
The ordinary contract is otherwise exact across the three
seeds: unique_real 710/710, unique_rows 350/350,
binary_real 900/900, binary_empty 196/196, binary_rows
400/400, ismember 450/450, ismember_rows 250/250, legacy
400/400, logical 120/120, cellstr 120/120, char 80/80, error
contract 33/33 (per seed; 'sorted'/'stable', 'first'/'last',
ia/ib/ic, NaN/Inf/-0, duplicates, row/column/matrix/ND,
empty orientations, TreatMissingAsDistinct=false on the
binary functions and ismember).

Defect classes (counts per seed 186186/2718/42, minimal repro,
expected MATLAB behaviour, exact mr.py patch):

1. Complex input is silently truncated to its real part in
   unique, union, intersect, setdiff, setxor and ismember
   (unique 300/300/300, binary 400/400/400, rows 224/227/238
   of 250, ismember 151/156/153 of 200).
   unique([1+2i 1-2i 1+2i 1i]) is [1i 1-2i 1+2i] (magnitude,
   then phase), not [0 1]; intersect([1+1i],[1-1i]) is empty
   1x0, not [1]; ismember(1i,[0 1]) is false, not true.
   Cause: _set_operand (mr.py:22415) runs float(x) over the
   numeric branch (rows and flat), and _set_result (22552)
   only ever builds bool/float arrays.
   Patch:
   - _set_operand numeric branch: cx = np.iscomplexobj(v);
     carry "complex": cx in both return dicts.  Values keep
     complex(x) when cx.  A value is missing when either part
     is NaN.  Grouping keys become (real, imag) pairs with
     -0 normalised to 0.0 in each part (real input: (x, 0.0);
     rows: tuple of pairs, _MISSING_KEY per missing element
     when missing_equal, whole-row key None otherwise).
     Sortkeys become 3-tuples: missing (1, 0.0, 0.0), complex
     (0, abs(z), angle(z) with -pi mapped to pi), real
     (0, x, 0.0); logical sortkey likewise (0, float(x), 0.0)
     so mixed real/complex/logical entries stay comparable;
     rows sortkey is the tuple of per-element sortkeys.
   - _set_result: add complex_=False parameter; dtype =
     complex if complex_ else bool/float as now (rows and
     vector paths, empty included).
   - _unique_builtin (22599): pass complex_=op.get("complex").
   - _set_binary_builtin (22652): complex_ = left or right
     complex; pass it to _set_result; the logical-widening
     conversion must map a logical key/value to the pair form
     ((float(x), 0.0) elementwise, tuple of pairs under
     'rows') instead of bare float(x), so it can meet a
     complex key.  ismember needs no change beyond
     _set_operand (keys only).

2. unique rejects TreatMissingAsDistinct (120/120/120),
   documented since R2026a: unique([1 NaN NaN 1],
   'TreatMissingAsDistinct',false) is [1 NaN] with ia [1;2]
   and ic [1;2;2;1], not an unknown-option error; likewise
   under 'rows'/'stable'/'last'.
   Patch: in _unique_builtin, _set_options(..., allow_legacy=
   True) gains allow_missing=True, and _set_operand gains
   missing_equal=not opts["treat_missing_distinct"] (the
   _MISSING_KEY grouping and ic mapping already handle it,
   as the binary functions prove).

3. ismembertol's default DataScale is poisoned by NaN
   (elementwise 28/20/22 of 560, ByRows 38/42/38 of 350).
   MATLAB max ignores NaN, so DS = max(abs([A(:);B(:)])) is
   the largest non-NaN magnitude; the code takes np.max over
   NaN-bearing data.  Elementwise the scale collapses
   (ismembertol([100 NaN],[60],0.5) is [true false], DS=100,
   not [false false]); ByRows a NaN in a column makes that
   column's scale NaN and _k42_within then passes everything
   in it (ismembertol([1 50],[1 NaN;1 5],0.1,'ByRows',true)
   is false, not true via row 2).
   Patch: in _k42_ismembertol (82708) compute both defaults
   ignoring NaN (nanmax with an all-NaN/empty guard giving
   0.0): per column over vstack([left, right]) under ByRows,
   and over both operands elementwise (replacing the
   max(peak, np.max(...)) loop, whose NaN also silently
   dropped the larger side).  The same np.max pattern in
   _k42_uniquetol's default scale (82636) has the same
   defect -- uniquetol([100 NaN 1],0.5) should be [1 100 NaN]
   -- noted here, not fuzzed (outside this family).

4. ismembertol rejects ND input (40/40/40).
   [l,loc] = ismembertol(reshape([1 2 3 4],2,1,2),[1 4],0.01,
   'DataScale',1) should return Lia/Locb the size of A
   (2x1x2), not an error; elementwise membership is defined
   for a numeric array A of any size, Locb indexing B in
   column-major linear order.
   Patch: _k42_real_matrix (82554) gains allow_nd=False and
   only raises the ndim>2 error when not allow_nd;
   _k42_ismembertol passes allow_nd=not by_rows for both
   operands (ByRows still requires matrices, and its column
   check then applies); the OutputAllIndices cell build must
   generalise from shape[0]/shape[1] to A's full shape
   (column-major cell order), as Lia/Locb already reshape
   with order="F".

Uncounted observations: ismembertol/uniquetol reject complex
input outright -- whether MATLAB accepts it is unverified
here, so not counted; a repeated TreatMissingAsDistinct pair
is accepted with the last value winning (binary functions and
ismember), likewise unverified; DataScale=Inf with a NaN in
the ignored column still returns false (the column is not
fully ignored), unverified; legacy C orientation for column
inputs to the binary functions was pinned only for both-row
inputs, the documented case.

Guard: test_fuzz_186.py (green pins for the exact ordinary
contract; TestCoreDefects186 one test per class above,
encoding the fixed behaviour -- red until the coordinator
applies the mr.py patch, then the fuzz must re-run to 0).
"""


def register(H):
    # No new names: every set-family name is a core builtin and
    # the loader forbids redefining one.  See the module
    # docstring.
    return {}
