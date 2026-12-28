"""Plan-2 step 190 (Lane 2): descriptive-statistics family
differential fuzz -- no new builtin; all sixteen names (cov,
corrcoef, std, var, skewness, kurtosis, mad, iqr, quantile,
prctile, mode, median, mean, geomean, harmmean, trimmean, rms)
are core builtins in mr.py and the extension loader raises on
a name collision, so an ext module cannot override them.  This
module therefore registers nothing; it records the defect
classes the fuzz found in the core implementation, with a
minimal repro and the exact fix each needs in mr.py, for the
coordinator (Lane 1 owns mr.py this run).

Witness: fuzz_190.py, seeded differential fuzz against
NumPy/SciPy adjusted to the MathWorks documented contract
(Hazen quantiles, NaN-removal defaults, bias flags, Hermitian
cov, Fisher-z corrcoef bounds): cases 6,607/6,593/6,569 on
seeds 190190/2718/42 (19,769 total), mismatches
1,355/1,351/1,306 (4,012 total).  The ordinary contract is
exact: corrcoef 322/353/313 with 0 mismatches, error contract
40/40, and mean/median/iqr/mad/geomean/harmmean/cov/corrcoef
values across row/column/matrix/ND, dim/vecdim/'all',
omitnan/includenan, w/flag, Rows/Alpha, complex cov/corrcoef
all match outside the classes below.  Harness bugs found and
fixed during the run (NaN comparison, trailing-singleton
shapes, harmmean of a zero, corrcoef n=2, complex-mean part
separation) are not counted; documented differences and
Taraz extensions excluded are listed in fuzz_190.py.

Defect classes (counts per seed 190190/2718/42, minimal repro,
expected MATLAB behaviour, exact mr.py patch):

1. var/std reject a weight vector (450/450/450, every case).
   var([5 -4 6;2 3 9;-1 1 2],[0.5 0.25 0.25]) is
   [6.1875 9.5 6.1875] with weighted mean [2.75 -1 5.75], not
   an error; likewise std(A,w[,dim][,'omitnan']) and complex
   data.  Cause: _stat_parse (mr.py:58456) accepts only a
   scalar 0/1 in the weighted slot.
   Patch: in _stat_parse, when weighted and name in
   ("std","var"), accept a real nonnegative vector w (length
   checked against the operating dimension once dim is
   known; 'all'/vecdim with a weight vector is an error, as
   in MATLAB) and return it; _var1 (58555) gains the weighted
   form mu = sum(w.*x)/sum(w) (real/imag parts separately),
   var = sum(w.*abs(x-mu).^2)/sum(w), omitnan dropping the
   NaN entries and their weights together.  skewness/
   kurtosis/mad keep the scalar-flag rule.

2. skewness/kurtosis/trimmean do not remove NaN by default
   (skew_kurt 133/124/107, trimmean 149/139/131; every
   mismatch in both classes contains NaN).
   skewness([1 NaN 3]) is 0, kurtosis([1 NaN 3]) is 1,
   trimmean([1 2 NaN 100],50) is 2 -- MathWorks: each
   "treats NaN values in X as missing values and removes
   them" (as mad/iqr/quantile already do here).  All three
   currently return NaN.
   Patch: in _descriptive_builtin (58668) extend the iqr
   omitnan-by-default rule to skewness/kurtosis; in
   _ds44_builtin (58931) do the same for trimmean (the
   'includenan' extension may stay, as for mad/iqr).

3. mode has no third output (232/229/223, every case), and
   mode/median reject complex data (complex_reduce mode
   56/58/58, median 49/59/58, all "data is real" errors).
   [M,F,C] = mode([1 1 2 2 3]) is M=1, F=2, C={[1;2]} (cell
   array the size of M, each cell the sorted column of all
   values tied at frequency F).  mode([1i 1i 2]) is 1i;
   median([1+10i 2 3]) is 3 (complex sorts by magnitude,
   phase breaking ties; even counts average the middle two).
   Patch: _stat_parse's complex rejection exempts median and
   mode; _mode1 (58627) counts complex values (NaN in either
   part is missing, -0 groups with 0), orders ties by
   magnitude/phase, and also returns the tied column;
   _descriptive_builtin's mode branch builds the cell array
   (CellArray, column-major like the other outputs) and
   returns three outputs; the arity table (84400) mode
   (-1,2) becomes (-1,3); median gets a complex path
   (sort by magnitude/phase, average middle pair, omitnan
   dropping NaN-part entries) instead of _quantile1.
   _mode1 currently also drops NaN via np.isnan on a real
   slice only -- keep that, generalised to either part.

4. Empty-shape reductions collapse or crash (empty_shapes
   94/94/94 of 275, 8 per reduce function plus quantile/
   prctile/rms).
   std(zeros(0,3)) is 1-by-3 NaN, not scalar NaN;
   median(zeros(3,0),2) is 3-by-1 NaN, not a crash;
   std([],0,1) is 1-by-0, not a reshape error;
   quantile(zeros(0,3),[0.25 0.5]) is 2-by-3 NaN and
   quantile(zeros(3,0),[0.25 0.5]) is 2-by-0;
   rms([]) is NaN, not 1-by-0.  Cause: _stat_slices
   (58508) special-cases any empty input with no dim to one
   scalar slice, and its reshape cannot infer a zero-size
   axis when dim is explicit; _prctile_builtin (58720)
   inherits both; _measure_reduce (32820) has no 0-by-0
   case.
   Patch: _stat_slices keeps the collapsed output shape for
   every empty shape except 0-by-0 with no dim (scalar NaN)
   and builds slices with explicit rest-size instead of
   reshape(k,-1) inference; _prctile_builtin's vector branch
   must not swallow empty matrices (see also class 5);
   _measure_reduce returns NaN for a 0-by-0 input with no
   dim/'all' (rms([],1) stays 1-by-0).

5. quantile/prctile crash on ND input with a singleton
   dimension (22/32/24, all reshape errors).
   quantile(reshape([1 2 3 10 20 30],3,1,2),0.5) is
   1-by-1-by-2 [2,20], not "cannot reshape array of size 2
   into shape (1,1)".  Cause: _prctile_builtin (58720)
   reads min(mat.shape)==1 as "vector" even for ND arrays.
   Patch: the p-shape branch applies only to a true 2-D
   vector (ndim==2 and min(shape)==1 and size>0); ND input
   goes through the general axis logic.

6. cov reads a scalar w as the pair operand B
   (31/41/41).  cov(10,0) and cov([10],1,'omitrows') are the
   scalar variance 0, not the 2-by-2 pair covariance
   zeros(2).  Cause: _cov_builtin (62304) refuses the w
   reading when A is a scalar.
   Patch: drop the A.size==1 exclusion -- a trailing scalar
   0/1 is w (cov(5,6) stays the pair form, B=6 not being
   0/1).

7. skewness along a singleton or past-ndims dim returns 0,
   not NaN (56/56/62; kurtosis already returns NaN).
   skewness([1;2],1,2) and skewness([1 2],1,3) are NaN
   arrays the same size as X (documented for both
   functions).  Cause: _skew_kurt1 (58638) special-cases a
   single element to 0 for skewness.
   Patch: in _descriptive_builtin, an explicit scalar dim
   with size(X,dim)==1 or dim>ndims(X) returns NaNs the
   same size as X for skewness/kurtosis before slicing
   (the single-element-slice rule itself is unverified for
   the default-dim scalar case and is not fuzzed).

8. std/var of a single NaN/Inf observation with w=0 return
   0 (reduce_real std/var and complex_reduce std/var,
   ~30 per seed), and var's complex mean output poisons the
   imaginary part (complex_reduce var 33/27/28).
   std([NaN],0), var([Inf],0) and std([0 NaN -4],0,1) at the
   NaN position are NaN (missing values stay missing; w=0
   with one observation is weight 1), not 0.  [v,m] =
   var([Inf+1i 2-2i]) has m = Inf-0.5i, not Inf+NaNi (mean
   averages the parts separately, as mean() already does).
   Cause: _var1 (58555) returns 0.0 whenever the w=0
   denominator is 0, and _accurate_dev (58533) takes
   np.mean over complex data.
   Patch: _var1's single-observation return is 0 only for a
   finite observation, NaN otherwise; the mean it returns
   for complex data is computed per part.

9. rms keeps trailing singleton dimensions
   (reduce_real rms 12/6/13).  rms(reshape(A,2,3,2),'all') is
   a scalar and rms(reshape(A,2,1,2),[2 3]) is 2-by-1, not
   1-by-1-by-1 / 2-by-1-by-1.  Cause: _measure_reduce
   (32820) reshapes to the full shape without _trim_nd.
   Patch: return _trim_nd(...) there (check rssq/peak2peak/
   peak2rms share the path -- same fix, not fuzzed here).

Guard: test_fuzz_190.py (green pins for the exact ordinary
contract; TestCoreDefects190 one test per class above,
encoding the fixed behaviour -- red until the coordinator
applies the mr.py patches, then the fuzz must re-run to 0).
"""


def register(H):
    # No new names: every descriptive-statistics name is a core
    # builtin and the loader forbids redefining one.  See the
    # module docstring.
    return {}
