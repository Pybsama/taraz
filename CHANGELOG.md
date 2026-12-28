# Changelog

All notable changes to Taraz are recorded here. Versions follow
semantic versioning; pre-release builds carry an `-alpha.N` suffix.

## Unreleased

- rows2vars (step 245), control-system differential fuzz
  (step 246: 9,102 cases, 3,300 -> 1,879 mismatches;
  pidstd family + norm/bandwidth/gram/gensig/margin/c2d
  fixes, remainder catalogued as expected failures),
  AOT circshift compile (step 247: 4,000 bitwise cases,
  120.3x hot loop), M/G/1 Pollaczek-Khinchine IE workflow
  (step 248: witness PASS 103/103); builtins 2,723,
  core 1,865 green.
- groupbins scheme in groupcounts/grouptransform/groupfilter
  (step 241): groupbins is a binning-scheme argument, not a
  standalone function; edges/nbins/cell schemes, IncludedEdge,
  table disc_ columns; guard 15 tests (12 red before),
  builtins 2,712 unchanged, core 1,865 green.
- Hypothesis-test differential fuzz (step 242): 5,537 cases
  x 3 seeds, 1,612 mismatches in 8 classes -> 0 (chi2gof
  CDF/Ctrs/Frequency/NParams/EMin pooling, anova1 displayopt
  + cellstr group, lillietest Distr/ev/MCTol, kstest NaN +
  CDF cell, vartest2 Ratio, kstest2 asymptotic p, documented
  ranksum/signrank default method + one-sided continuity
  correction); guard 10 tests, core 1,865 green.
- AOT unique compile (step 243): sorted/stable, first/last,
  [C,ia,ic], NaN/+0/-0 bitwise; 4,000 seeded cases bitwise
  equal to interpreter, hot loop 256.3x coordinator-measured.
- UFLP facility-location IE workflow (step 244): optimum
  133350.3719 open {1,3,8}, LP gap 0.4758%, greedy +1.8675%,
  local search optimal; witness PASS 855/855.

- discretize/groupsummary documented contract (step 189):
  values/categorical discretize with IncludedEdge; array and
  table groupsummary, 12 methods, groupbins, [B,BG,BC];
  guard 26 tests (20 red before), core 1,866 green,
  builtins 2,627 (overrides, not additions).
- Descriptive-statistics differential fuzz (step 190):
  19,769 cases x 3 seeds, 4,012 mismatches in 9 classes -> 0
  (weighted var/std, NaN removal defaults, mode third output
  and complex mode/median, empty shapes, ND quantile, cov
  scalar w, skewness singleton dim, single-nonfinite
  std/var, rms trailing singletons); guard 14 tests, core
  1,866 green; AOT single-nonfinite parity fixed.
- AOT movmean/movsum compile (step 191): fixed literal
  window, dim, omitnan/includenan, bitwise pairwise
  long-double order; 4,000 seeded cases bitwise equal to
  interpreter, hot loop 146x; AOT suite 264 green.
- LP sensitivity IE workflow (step 192): optimum
  2391.176471, shadow prices and b/c ranges, five re-solved
  what-ifs incl. the 100% rule; witness PASS 141/141.
- unique table/timetable and string 'rows' (step 193):
  documented MathWorks remainder (legacy+missing rejection,
  string flags, table/timetable rows, string/datetime/
  duration/categorical 'rows'); guard 16 tests (13 red
  before), core 1,866 green.
- accumarray differential fuzz (step 194): 5,100 cases x 3
  seeds, 910 mismatches in 8 classes -> 0 (row-vector subs,
  complex sum crash, fsum extremes, trailing singletons,
  empty multi-column subs, logical @min/@max, ND cell
  output, error contract); guard test_fuzz_194, core 1,866.
- AOT movstd/movvar compile (step 195): fixed literal
  window, weight, dim, omitnan/includenan, bitwise pairwise
  long-double order; 4,000 seeded cases bitwise equal,
  hot loop 180.5x; guard 10 tests.
- Machine-maintenance MDP IE workflow (step 196): exact
  policy iteration, optimal policy [1;2;2;3;3],
  V(1)=579.3345009, two re-solved what-ifs; witness
  PASS 184/184 (value iteration + all 243 policies).
- rmmissing/ismissing/standardizeMissing documented contract
  (step 197): positional dim, MinNumMissing, table
  DataVariables, cellstr/datetime/duration, ismissing
  indicator, complex preserved; guard 21 tests (18 red
  before), core 1,866 green.
- FFT family differential fuzz (step 198): 5,100 cases x 3
  seeds, 1,898 mismatches in 10 classes -> 0 (n=0 empty,
  ifft real on conjugate-symmetric input, 'symmetric'
  ignoring second half, ifft2/ifftn symflag, dim beyond
  ndims returns X, trailing singletons trimmed, empty-input
  default dim, logical fftshift, short fftn siz rejected,
  Inf/complex error contract); guard 11 tests, core 1,866.
- AOT movmin/movmax compile (step 199): fixed literal
  window, dim, default-omitnan/includenan, tie and
  signed-zero order preserved; 4,000 seeded cases bitwise
  equal, hot loop 687.2x; guard test_aot_199.
- DEA IE workflow (step 200): CCR input-oriented, 10 DMUs,
  efficient set {1,2,3}, mean theta 0.8452369852, re-solved
  what-if; witness PASS 281/281 (HiGHS + multiplier form).
- calendarDuration/dateshift/between documented contract
  (step 201): real calendarDuration type with month-end
  clamping, caldays/calweeks/calmonths/calquarters/calyears,
  dateshift, between/caldiff, isbetween, eomday, etime;
  guard 23 tests (23 red before), builtins 2,627 -> 2,640,
  core 1,866 green. holidays/busdayoffset not built: no
  verified documented contract this run.
- Polynomial-family differential fuzz (step 202): 5,086
  cases x 3 seeds, 1,125 mismatches in 10 classes -> 0
  (polyder constant/product/quotient, conv valid/empty,
  deconv NaN/Inf propagation, roots zero polynomial,
  residue e output and empty inverse, polyfit degree
  crash); guard 11 tests, core 1,866 green.
- AOT movmedian/movmad compile (step 203): fixed literal
  window, dim, default-includenan/omitnan, long-double
  two-middle mean; 4,000 seeded cases bitwise equal, hot
  loop 63.6x; guard test_aot_203, AOT suite 294 green.
- Epsilon-constraint multi-objective IE workflow (step
  204): 4 products, 3 objectives, payoff table, 6x6 grid,
  21 non-dominated points, compromise profit 1799.058824;
  witness PASS 310/310 (HiGHS from raw data).
- Table/timetable set operations and table join (step 205):
  intersect/union/setdiff/setxor/ismember/join documented
  MathWorks contract (variables matched by name, row names
  ignored, missing rows never match, Keys/LeftKeys/RightKeys/
  KeepOneCopy, _Tleft/_Tright suffixes); guard 19 tests
  (16 red before), builtins 2,640 unchanged, core 1,866.
- Optimisation-solver differential fuzz (step 206):
  fzero/fminbnd/fminsearch/fsolve/optimset, 6,030 cases x 3
  seeds, 1,893 mismatches in 10 classes -> 0 (fzero scalar
  failure NaN/-3/-4/-6, intervaliterations, singular -5,
  fminbnd reversed []/[]/-2, matrix fsolve, stepsize,
  problem-struct syntax, optimset(@solver)/lsqnonneg, Inf
  budgets, FunValCheck Inf); guard 13 tests, core 1,866.
- AOT movprod compile (step 207): last mov* form, fixed
  literal window, dim, default-includenan/omitnan, scaled
  product and cross-slice Inf plain switch replicated;
  4,000 seeded cases bitwise equal, hot loop 347.3x;
  guard test_aot_207, 9 tests.
- Open Jackson queueing-network IE workflow (step 208):
  4 stations with rework feedback, bottleneck rho 0.795249,
  Wsys 1.128380446 h, bottleneck upgrade net +28.07119828/h;
  witness PASS 170/170 (NumPy from raw data).
- Table stack/unstack/rowfun/varfun (step 209): documented
  MathWorks contract, all four previously undefined; guard
  25 tests (21 red before), builtins 2,640 -> 2,644, core
  1,865 green.
- Linear-algebra differential fuzz (step 210):
  eig/svd/qr/lu/chol/pinv/rank/cond, 6,180 cases x 3 seeds,
  1,597 mismatches in 16 classes -> 0 (eig chol/qz and
  matrix form, exact Hermitian detection, Inf errors, svd
  vector/matrix and svd(A,0) wide rule, qr matrix/vector
  permutation, NaN factors, lu empty shapes, pinv/rank
  MATLAB tolerances, cond empty/nonfinite/tiny-sv, string
  options); guard 21 tests, core 1,865 green.
- AOT trapz/cumtrapz compile (step 211): Y, X/Y and h/Y
  forms, literal dim, bitwise long-double summation order;
  4,000 seeded cases bitwise equal to interpreter, hot
  loop 66.3x; guard 10 tests.
- Workforce shift-scheduling IE workflow (step 212):
  exact set-covering optimum 1840.8, LP bound 1818.2
  (1.2277% integrality gap), greedy +2.9987%, demand-surge
  re-solve 2647.6; witness PASS 578/578.
- Table groupfilter/table2timetable/timetable2table/
  movevars/convertvars/splitvars/mergevars/vartype
  (step 213): documented MathWorks contract, all
  previously undefined; timerange/withtol and the
  vartype subscript form rejected by name; guard 26
  tests (21 red before), builtins 2,644 -> 2,654,
  core 1,865 green.
- Sorting-family differential fuzz (step 214):
  sort/sortrows/issorted/issortedrows/topkrows/mink/
  maxk, 6,120 cases x 3 seeds, 1,280 mismatches in
  16 classes -> 0 (string options, string/categorical/
  datetime inputs, table name-values, empty issorted,
  rows-mode arguments, cell direction and
  ComparisonMethod, NaN row keys, abs phase ties and
  -pi normalisation, k=0 and direction-cell errors,
  datetime mink/maxk, sparse input, empty cell/string
  shapes and empty concatenation, topkrows text
  descending); guard 21 tests, core 1,865 green.
- AOT gradient/del2 compile (step 215): scalar step,
  coordinate vector and hx/hy forms, bitwise double
  operations; 4,000 seeded cases bitwise equal to
  interpreter, hot loop 65.5x; guard 8 tests.
- Clarke-Wright VRP IE workflow (step 216): depot +
  14 customers, CW total 294.6613042 with 4 vehicles,
  nearest neighbour +13.0962%, exact optimum
  283.8171928 (HiGHS witness), true CW gap +3.82081%;
  witness PASS 688/688.
- Text compose/matches/extract/eraseBetween/
  replaceBetween/isStringScalar/convertCharsToStrings/
  convertStringsToChars/convertContainedStringsToChars
  (step 217): documented MathWorks contract, all
  previously undefined; pattern objects rejected by
  name; guard 17 tests (14 red before), builtins
  2,654 -> 2,663, core 1,865 green.
- String-family differential fuzz (step 218):
  7,020 cases x 3 seeds, 3,229 mismatches in 9
  classes -> 0 (kind preservation, split orientation/
  dim/match output, join dim/delimiter array/per-slice
  missing, count single scan, erase IgnoreCase,
  extract/insert positions/Boundaries/missing, pad
  forms, reverse missing, error contract); strjust
  added; guard 13 tests, builtins 2,664, core 1,865.
- AOT interp1 compile (step 219): linear/nearest/
  next/previous, extrap/fill, two-argument form,
  unsorted x, matrix v, exact interpreter semantics;
  4,000 seeded cases bitwise equal, hot loop 47.0x;
  guard 9 tests.
- PERT probabilistic scheduling IE workflow
  (step 220): critical path A-C-E-G-I-J, mean 25.5 wk,
  sd 1.848422751, P(<=27 wk)=0.7914614702, 90% date
  27.86884907 wk, 200k Monte Carlo merge-bias gap
  0.035936; witness PASS 159/159.
- is* predicate family (step 221): isnumeric/isfloat/
  isinteger/issymmetric/ishermitian/isbanded/isdiag/
  istril/istriu/isfile/isfolder/isvarname/iskeyword/
  namelengthmax, documented MathWorks contract, all
  previously undefined; guard 10 tests (9 red before),
  core 1,865 green.
- Logical/bitwise/integer-class differential fuzz
  (step 222): 5,340 cases x 3 seeds, 1,391 mismatches
  -> 0; uint8..int64/single conversions, cast, intmin,
  swapbytes, typecast added; coordinator fixed four
  core classes in mr.py (all/any 'all'/vecdim/empty
  shape, typed intmax/intmin, dtype-aware class/isa
  with float/integer targets); COMPAT D11 updated
  (typed arithmetic still widens to double); guard
  9 tests, builtins 2,664 -> 2,691, core 1,865.
- AOT polyval compile (step 223): plain/[]/mu forms,
  in-place, x shape preserved, exact interpreter
  semantics; 4,000 seeded cases bitwise equal, hot
  loop 16.6x in coordinator measurement; guard 8.
- Acceptance-sampling IE workflow (step 224):
  minimum-n plan n=110 c=3, Pa(0.01)=0.9749618536,
  Pa(0.06)=0.09803038075, AOQL 0.01669208872,
  cheapest feasible n=215 c=8 saving 7.328%;
  independent SciPy witness PASS 127/127.

- Character-classification family (step 225):
  isletter/isspace/isstrprop, all 11 isstrprop categories,
  documented MathWorks contract; guard 11 (9 red before),
  builtins 2,691 -> 2,694, core 1,865 green.
- Special-functions differential fuzz (step 226):
  14,229 cases x 3 seeds vs SciPy/MathWorks, 1,061
  mismatches in 6 classes -> 0 (erfinv/erfcinv domain NaN,
  complex gammaln/beta/betaln/polygamma, besselh default
  kind, bessely negative order, scaled Bessel at 0,
  besseli at Inf, gammainc scaledlower extreme, real NaN
  stays real); guard 14, core 1,865 green.
- AOT conv (step 227): full/same/valid, in-place, scalar
  and empty forms, exact interpreter semantics; 4,000
  seeded cases bitwise equal, hot loop 38.2x in
  coordinator measurement; guard 8.
- M/M/c staffing IE workflow (step 228): cost-optimal
  c=10 at 192.9343209/h but SL=0.7993692991 under the
  0.80 target, service rule c=11 costing 10.36416489/h
  more; independent witness PASS 289/289.
- cdf/pdf family inventory (step 229): 48 of 52 names
  already existed (binomcdf is not a MATLAB name; binocdf
  existed, wbl* is the Weibull family); binostat and
  weibpdf/weibcdf/weibinv added, discrete-quantile exact-
  boundary defect fixed in core (binoinv at cdf==prob);
  guard 16, builtins 2,694 -> 2,698.
- Interpolation differential fuzz (step 230): 1,028 cases
  x 3 seeds, 1,430 mismatches -> 0; interp3/interpn/
  makima/griddatan implemented, five core classes fixed
  (interp2 spline/makima default extrapolation, nearest
  tie to larger coordinate, exact knot beside NaN, 3-D
  griddata and [xq,yq,vq], spline/pchip NaN-y); guard 16,
  builtins 2,702.
- AOT filter (step 231): filter(b,a,x[,zi]) and [y,zf],
  first multi-output compiled form, exact interpreter
  semantics; 4,000 seeded cases bitwise equal, hot loop
  814.7x in coordinator measurement under load; guard 9.
- Assembly-line balancing IE workflow (step 232): SALBP
  optimum 6 stations at 80.83333333% efficiency, RPW gap
  +16.66666667%, SALBP-2 min cycle 21 min on 5 stations,
  demand +30% optimum 8 stations; witness PASS 210/210.
- Saturating integer arithmetic (step 233): typed integer
  arithmetic stays in class and saturates (uint8(255)+1 is
  255), scalar-double mixing rounds half away from zero,
  documented scalar matrix-operator forms only; COMPAT D11
  closed, guard 13 tests, core 1,865 green.
- ODE/BVP/DDE differential fuzz (step 234): 477 cases x 3
  seeds, 720 mismatches -> 0; ode113/ode78/ode89/odeget/
  odextend/bvp5c/bvpget/bvpxtend added and ten core defect
  classes fixed (odeset/bvpset fields, sol event fields and
  extdata, deval idx, Mass, ode15s OutputFcn, bvp unknown
  parameters, NonNegative, ode15s t0 event, implicit-solver
  complex part); guard 18 tests, builtins 2,710.
- AOT rms/rssq/peak2peak/peak2rms compile (step 235):
  literal dim, 'all', omitnan/includenan, exact interpreter
  semantics; guard 10 tests, rms hot loop 36.1x.
- Cutting-stock IE workflow (step 236): Gilmore-Gomory
  column generation, LP bound 104.2777778, integer optimum
  105 bars (= ceil of bound), rounding 107, FFD 110;
  witness PASS 577/577 over the full pattern set.
- timerange/withtol/synchronize documented contract
  (step 237): interval row selectors, deletion keeps
  timetable, synchronize grids and fill methods;
  guard 21 tests, core 1,865 green.
- Sparse-matrix differential fuzz (step 238): 1,515 cases
  x 3 seeds vs SciPy sparse, 487 mismatches -> 0;
  spy/spparms added, eleven core defect classes closed
  (sparse power crash, nzmax allocation, logical sparse
  class, lu/chol/inv storage and extra outputs, spdiags
  alignment/forms, sprand rc, unary/columnwise and
  binary storage rules); guard 15 tests, builtins 2,712.
- AOT flip/fliplr/flipud/flipdim/rot90 compile
  (step 239): literal dim/k, exact interpreter semantics;
  guard 9 tests, rot90 hot loop 125.3x.
- Aggregate production planning IE workflow (step 240):
  12-month exact intlinprog optimum 1,848,330, LP bound
  1,848,246.988 (gap 0.004491%), chase +6.4745%, level
  +4.1481%; witness PASS 554/554 (HiGHS from raw data).

- movfun added (step 177): full MathWorks window contract
  ([kb kf], dim, Endpoints, omitnan/includenan); guard 14 tests
  (12 undefined-function errors before), core 1,866 green.
  Flag: normalize is materially incomplete.
- gradient/del2/trapz/cumtrapz differential fuzz (step 178):
  1,763 cases x 3 seeds, 858 mismatches -> 0. del2 implemented;
  core fixes: MATLAB central interior on nonuniform grids, N-D
  gradient (one output per dim, nargout -1), empty gradient
  shape kept, trapz(h,Y) scalar spacing, dim beyond ndims gives
  zeros of Y's size, integrated dim reduced to 1 not dropped,
  trapz([]) scalar 0; guard 17 tests, core 1,866 green,
  builtins 2,624.
- AOT cummax compiles (step 179): 4,000 seeded cases bitwise
  equal to interpreter, hot loop 165.2x; AOT suite 227 green.
- Knapsack capital-budgeting IE workflow (step 180): optimum
  NPV 99 of 4,096 subsets, LP bound 99.4 (+0.404%), best greedy
  97 (-2.020%), witness PASS 227/227.
- normalize MathWorks contract (step 181): zscore/norm/scale/
  center/range/medianiqr, any dim, numeric [N,C,S] outputs;
  guard 12 tests (10 red before), core 1,866 green.
- mov* family differential fuzz (step 182): 4,570 cases x 3
  seeds, 1,562 mismatches -> 0 (dim beyond ndims, empty
  discard, extreme-scale long-double, complex fill,
  conflicting nanflags, SamplePoints, datetime/duration,
  movstd/movvar mu output); guard 16 tests, core 1,866 green.
- AOT cummin compiles (step 183): 4,000 seeded cases bitwise
  equal to interpreter, hot loop 170x; AOT suite 245 green.
- Newsvendor IE workflow (step 184): normal Q*=108.614546,
  empirical optimum Q=100, budget-constrained 3-product
  lambda 0.321364807; witness PASS 246/246.
- splitapply/grouptransform/findgroups added (step 185):
  documented group workflow, array forms; guard 18 tests
  (17 red before), core 1,866 green, builtins 2,627.
  Table/timetable and groupbins forms rejected by name.
- Set-operations differential fuzz (step 186): 6,229 cases
  x 3 seeds, 1,301/1,305/1,311 mismatches -> 0 (complex
  truncation to real part, unique TreatMissingAsDistinct,
  ismembertol NaN-poisoned default scale and ND input,
  complex(a,b) part placement); guard 13 tests, core
  1,866 green.
- AOT 'omitnan' cumsum/cumprod compiles (step 187): 4,000
  seeded cases bitwise equal to interpreter, hot loop
  ~13x; AOT suite 254 green.
- Wagner-Whitin note (step 188): workflow existed since
  step 168, not duplicated; lotsize-fa.md added, optimum
  2572.5, witness re-run PASS 381/381.

- histcounts MathWorks contract (step 173): third output is the
  per-element bin index, all seven Normalization forms,
  BinLimits/NumBins/BinMethod; guard 14 tests (12 red before).
- randsample/datasample added (step 174): 2,884-case fuzz x 3
  seeds, 2,845 mismatches before, 0 after; guard 15 tests.
- AOT sort compiles (step 175): 4,000 seeded cases bitwise equal
  to interpreter, hot loop 10.6x; AOT suite 225 green.
- Reliability redundancy-allocation IE workflow (step 176):
  optimum R=0.9134338339 over 1,024 allocations, independent
  witness PASS 238/238 (brute force + SciPy MILP).

- Set-operation `'legacy'` + `TreatMissingAsDistinct`
  (step 165): union/intersect/setdiff/setxor legacy row
  indices with last occurrence; TreatMissingAsDistinct=false
  keys NaNs equal in all four plus ismember; guard
  `test_compat165.py` (13 tests, 12 errors before), core
  1,866 green.
- Quantile family corrected to MathWorks contract (step 166):
  Hazen plotting positions in prctile/quantile/iqr (was
  type-7), NaN removed by default in prctile/quantile/iqr/
  mad, `quantile(A,n)` integer form, `'Method'`
  midpoint/exact/inclusive/exclusive, output orientation
  follows p, mad flag 0 exact at opposite-sign extremes;
  seeded fuzz 27,432 cases, 19,221 mismatches to 0; guard
  `test_fuzz_166.py`, core 1,866 green.
- AOT `cumprod` compiles (step 167): dim 1/2,
  reverse/forward/includenan, exact scaled-cumprod semantics
  incl. overflow/underflow recovery and signed zero; 8,000
  seeded cases bitwise equal to interpreter, hot loop
  36.1x; AOT suite 204 green.
- IE course dynamic lot-sizing workflow (step 168,
  `samples/ie-course/lotsize.m`): Wagner-Whitin optimum
  2572.5 vs six heuristics (Silver-Meal best +10.20%, EOQ
  +47.46%), setup/holding sensitivity; witness PASS
  381/381, brute force over 2,048 subsets agrees.
- `sort`/`sortrows` `'ComparisonMethod'` (step 169):
  auto/real/abs, complex order by magnitude then angle,
  NaN in either part is missing, sortrows direction cell
  arity exact; guard `test_compat169.py` (12 tests, 9 red
  before), core 1,866 green.
- `corrcoef`/`cov` corrected (step 170): unit P/RL/RU
  diagonals, includenan/partialrows nanflags, complex
  corrcoef, Alpha endpoints 0 and 1, `cov([])` scalar NaN,
  pair size check, duplicate name-value error; seeded fuzz
  5,958 cases, 2,853 mismatches to 0; guard
  `test_fuzz_170.py`, core 1,866 green.
- AOT `diff` compiles (step 171): literal n/dim, exact
  repeated-subtraction semantics, verified fallbacks;
  4,000 seeded cases bitwise equal to interpreter, hot
  loop 52.3x; AOT suite 215 green.
- IE course TSP workflow (step 172,
  `samples/ie-course/tsp.m`): Held-Karp optimum
  194.0081048 vs six heuristics (best 2-opt +1.631%, depot
  NN +11.68%), MST bound 29.51% below optimum; witness
  PASS 240/240, brute force over 362,880 tours agrees.
- `unique` ic shape + `'legacy'` (step 161): ic is always a
  column vector per MathWorks contract (matrix/N-D/cellstr/
  empty 0x1); `'legacy'` gives row ia/ic, last occurrence;
  guard `test_compat161.py` (12 tests, 10 red before), core
  1,866 green.
- `ksdensity` (step 162): univariate + bivariate KDE, four
  kernels, pdf/cdf/icdf/survivor/cumhazard, weights, censoring,
  boundary correction; seeded differential fuzz vs SciPy
  2,320 cases, mismatches 2,320 to 0; guard `test_fuzz_162.py`;
  builtins 2,620.
- AOT `cumsum` compiles (step 163): dim 1/2, reverse/forward/
  includenan flags, verified fallbacks; 3,000 cases bitwise
  equal to interpreter, hot loop 26.9x; AOT suite 192 green.
- IE course multi-level MRP workflow (step 164,
  `samples/ie-course/mrp.m`): three-level BOM, shared
  component, LFL/FOQ/POQ lot sizing; POQ best 3584.4 vs LFL
  4384 (18.24% saving); witness PASS 742/742 + 374 invariants.
- `linspace`/`logspace` documented contract (step 157):
  `logspace` default back to 50 points, n<=0 returns empty
  1x0, non-integer n floors, n=1 is the end point (pi itself
  for `logspace(a,pi,1)`), complex endpoints in both,
  datetime/duration endpoints in `linspace`, complex/Inf/NaN
  n is a deliberate error; guard `test_compat157.py`
  (6 tests, 5 red before), core 1,866 green.
- `adtest`/`jbtest` differential fuzz vs SciPy (step 158,
  2,737 cases, three seeds): 1,923 mismatches to 0 —
  name-value `'Alpha'` no longer read as a distribution,
  `'Distribution'` families exp/ev/logn/weibull with Stephens
  factors and critical tables, NaN ignored in both tests,
  extreme-scale (1e-300..1e300) overflow/underflow closed by
  scale normalisation, `MCTol`/`Asymptotic` forms accepted,
  duplicate Alpha is a deliberate error; guard
  `test_fuzz_158.py`.
- AOT `norm` reduction compiles (step 159): vector with
  literal p 1/2/inf/-inf, `'fro'` any 2-D shape, scalar;
  exact `_scaled_pnorm` semantics, verified fallback outside
  the subset; 3,500 cases bitwise-equal to the interpreter,
  hot loop 98.0 ms to 12.10 ms (8.1x); AOT suite 181 green.
- IE course exact (s,S) inventory workflow (step 160,
  `samples/ie-course/ssinv.m`): Poisson lambda=10, K=30,
  h=1, p=19, all 1,350 (s,S) pairs by renewal recursion;
  optimum (9,31) at 26.39639192/period vs best base-stock
  37.06821153 (+40.43%) and EOQ heuristic (15,39) at
  30.14908273 (+14.22%); 60/60 independently recomputed
  (Markov stationary distribution over 2,295 wider pairs).

- Partial name matching for `arguments` name-value options
  (step 153, MathWorks contract): unambiguous prefixes resolve,
  exact name wins, ambiguous prefix is a named error, optional
  text positional does not shield a partial name, required text
  positional is never read as a name; guard
  `test_partialmatch153.py` (20 tests, 12 red before), core
  1,866 green.
- `kstest`/`kstest2` differential fuzz vs SciPy (step 154,
  3,839 cases, three seeds): 1,102 mismatches to 0 — one-sided
  `Tail` larger/smaller with exact p/cv implemented, name-value
  pairs parse in any order, non-finite parameters and holed CDF
  tables and out-of-range samples are deliberate errors, no
  RuntimeWarning leaks; guard `test_fuzz_kstest154.py`.
- AOT `range` reduction compiles (step 155): vector, `'all'`,
  dim 1/2, scalar, exact interpreter semantics, verified
  fallback outside the subset; 50,000 reductions bitwise-equal
  to the interpreter, hot loop 83.5 ms to 1.65 ms (50.7x),
  n=100000 611.5x; AOT suite 170 green.
- IE course single-machine weighted-tardiness workflow
  (step 156, `samples/ie-course/wtard.m`): 10 jobs, positional
  lower bound 114, EDD 246, WSPT 222, ATC 176, exact optimum
  150 by subset DP over 1,024 subsets; 158/158 printed values
  independently recomputed.
- `histcounts`/`histogram` Inf contract and `discretize`
  `'categorical'` form (step 149): Inf outside the range is
  ignored, explicit ±Inf edges bin ±Inf, NaN always ignored,
  auto edges from finite values only; categorical output is
  ordinal with `<undefined>` for NaN/out-of-range. Seeded fuzz
  21,390 cases: 617 mismatches to 0; guard
  `test_histcounts149.py`; core 1,866 and NIST 65 green.
- Filter differential fuzz vs SciPy (step 150, 5,475 cases,
  three seeds): 628 mismatches to 0 — `cheby1` tiny-Rp silent
  NaN is now a deliberate error, `freqz2` empty frequency
  vector returns empty, `freqz2` n capped at 10,000,000;
  guard `test_fuzz_filters150.py`.
- AOT `median` reduction compiles (step 151): vector, `'all'`,
  dim 1/2, scalar, verified fallback outside the subset;
  2,319 compiled samples bitwise-equal to the interpreter,
  hot loop 106.0 ms to 7.72 ms (13.7x), n=100000 127x;
  AOT suite 159 green.
- IE course assembly-line balancing workflow (step 152,
  `samples/ie-course/linebalance.m`): RPW 7 stations, LCR 6,
  exact optimum 6 by subset DP over 4,096 subsets;
  89/89 printed values independently recomputed.
- `interp1` contract fixes (step 145): unsorted distinct `x` is
  sorted with `v` rows permuted; `'cubic'`/`'v5cubic'` are cubic
  convolution (R2020b) with spline fallback on irregular spacing;
  `pchip`/`spline`/`makima` extrapolate by default; scalar fill
  lands outside even with NaN in `v`. Seeded fuzz 2,800 cases:
  1,214 mismatches to 0; guard `test_interp1_145.py` (13 tests).
- `discretize`/`discretize2` hardened by seeded fuzzing (step
  146, 35,520 element cases): ±Inf binning against Inf edges,
  `withinSS` consistent with the actual assignment, complex and
  non-finite `nbins` rejected cleanly; mismatches to 0.
- AOT `std`/`var` reductions compile (step 147): vector, `'all'`,
  dim 1/2, `w` flags, bitwise-equal to the interpreter on
  1,000/1,000 fuzz checks; hot loop 209.1 ms to 38.63 ms (5.4x);
  AOT suite 148 green.
- IE course flow-shop workflow (step 148,
  `samples/ie-course/flowshop.m`): Johnson/CDS/NEH against the
  exact optimum 116 min over all 40,320 permutations; 198/198
  printed values independently recomputed.
- MATLAB `name=value` call syntax (step 137, R2021a+): in call
  contexts `Name=value` desugars at parse time to the
  `('Name', value)` pair, exactly MathWorks' contract, so
  option-taking builtins, `varargin` (a pair counts as two
  inputs) and `arguments` blocks work unchanged; name-value
  never binds positional parameters, must follow positional and
  comma-pair arguments, duplicates are last-wins, indexing is
  untouched. Guard `test_namevalue137.py` (24 tests, 17 parse
  errors before); core 1,866 green.
- `shortestpath` hardened by seeded differential fuzzing
  against SciPy `csgraph` (step 138, 5,600 cases over two seeds
  and seven weight regimes, paths and predecessors validated
  independently): 94 mismatches before — a 1e-12 relaxation
  epsilon swallowed finer improvements and hid negative cycles
  below it, and a `-Inf` edge silently meant "no edge" — 0 in
  11,200 cases after. Guard `test_fuzz_graph138.py`.
- AOT min/max reduction (step 139): `min(a)`/`max(a)` on a
  vector, `'all'` forms, and `min(a,[],dim)` array assignment
  compile with the same discipline as sum/mean/prod, NaN
  omitted by default as in MATLAB; matrix-no-dim, empty,
  explicit nan flags, elementwise and two-output forms fall
  back, each verified. 71 exact compiled==interpreter checks;
  hot reduction loop median 1,555.38 ms interpreter ->
  27.12 ms binary (57.3x). Guard `test_aot_minmax139.py`
  (8 tests); AOT suite 128 green.
- RCPSP course workflow (step 140, `samples/ie-course/rcpsp.m`):
  11 activities, two renewable resources; unconstrained CPM 17
  days, serial SGS makespans LFT 24 / MTSLK 26 / GRPW 25 /
  LPT 23 against a proven exact optimum of 22 (time-indexed
  MILP/HiGHS agreed by activity-list enumeration). All 117
  printed values match independent recomputation (PASS 117/117).
- `arguments` blocks with all-defaulted positionals (step 141):
  a function such as `rect(X=3, Y=4, opts.LineWidth=1)` can now
  be called name-value-only (`rect(LineWidth=2)`), partial plus
  options, comma-pair and options-struct forms; before, the
  first option name landed in the first omitted positional and
  died with a misleading char-validation error. Unknown options
  error by name; text positionals are never reclassified.
  Guard `test_arguments141.py` (21 tests, 11 failing before);
  core 1,866 green. Partial option-name matching still errors.
- `fillmissing` hardened by seeded differential fuzzing against
  an independent MathWorks-contract reference (step 142, 2,068
  cases, two seeds, 10 methods): 1,734 mismatches before, 0
  after — `EndValues` defaults to `'extrap'`, `MaxGap` is a
  SamplePoints distance (not an entry count), `'spline'` is
  not-a-knot and `'pchip'` Fritsch-Carlson via SciPy, `'makima'`
  added, nearest ties go to the next value, even moving windows
  span `[t-w/2, t+w/2)`, positional `dim`, per-column
  `'constant'` and `'MissingLocations'` supported. MathWorks
  worked examples reproduced exactly. Guard
  `test_fuzz_interp142.py` (19 tests); core 1,866 green. A
  diagnostic fuzz of `interp1` (2,800 cases, 824 mismatches:
  unsorted distinct x, `'cubic'` semantics, pchip/spline/makima
  extrapolation default, fill value with NaN in v) is recorded
  for the next step.
- AOT logical reduction (step 143): `any`/`all` on vectors,
  empty forms and `any(a,dim)` assignment compile with exact
  interpreter semantics (NaN/Inf true, -0 false, any([])=0,
  all([])=1, early exit); `'all'` form, non-literal dim,
  complex input and shadowing fall back. A pre-existing crash
  on complex literals in `transpile` now falls back instead.
  75 exact compiled==interpreter checks; full-scan hot loop
  median 671.84 ms interpreter -> 68.63 ms binary (9.8x).
  Guard `test_aot_lane143.py` (9 tests); AOT suite 137 green.
- VRPTW course workflow (step 144, `samples/ie-course/vrptw.m`):
  9 customers, 3 vehicles capacity 50, time windows and
  10-minute service; Clarke-Wright savings 191.37 km (6.93%
  gap), best-improvement local search reaches 178.97 km, the
  proven exact optimum (subset enumeration over 195 feasible
  subsets agreed by vehicle-indexed MILP/HiGHS), final gap 0%,
  zero window/capacity violations. All 80 printed values match
  independent recomputation (PASS 80/80).
- `area`/`perimeter`/`centroid` on `polyshape` implemented
  (step 129): numeric area (holes subtracted, disjoint regions
  summed, polyshape arrays elementwise), total boundary
  perimeter, and 1x2 centroid; numeric `area(y)`/`area(x,y)`
  delegates to `plot` (filled region not rendered, stated in
  help). Witness: independent Python shoelace/edge/centroid
  oracle over 5 polygons incl. holed (area 12, perimeter 24,
  centroid (2,2)) at 1e-12. Guard `test_polyshape_area129.py`
  (11 tests, 10 errors before). Builtins 2616 -> 2619.
- Filter design hardened by seeded differential fuzzing
  against SciPy (step 130, 2,875 cases/seed over
  `butter2`/`cheby1`/`freqz2`): `freqz2` no longer silently
  reinterprets contradictory argument forms (the six
  documented MATLAB forms are enforced), and extreme designs
  raise a deliberate error instead of leaking SciPy
  `OverflowError`. 13 mismatches before, 0 after on three
  seeds. Guard `test_fuzz_lane2_129.py` (4 tests).
- FFT speed (step 131): transform engine moved to lazy
  `scipy.fft` (import paid once on first transform, `np.fft`
  fallback, single-threaded) and tiny-part snapping made
  in-place single-mask. Paired interleaved medians: 1e6 FFT
  1.73-2.12x faster, 1000x1000 fft2 1.96-1.99x, ifft no
  measured gain. 40-case before/after battery: 34 bit-exact,
  6 within ulps (max rel. diff 9.3e-16), zero/NaN patterns
  exact in all 40. Guard `test_fft_speed129.py` (15 tests).
- IE course sample: aggregate production planning
  (`samples/ie-course/aggregate.m`, step 132) — chase
  1,140,000, level (W=90) 1,124,000, mixed (base W=83, 700
  overtime units) 1,101,800; all 17 printed values matched by
  independent recomputation and an exact MILP optimum of
  1,096,500 (mixed plan 0.483% above optimum), PASS 17/17.
- Weighted mean (step 133), closing deviation D14 with a
  documented premise correction: MATLAB `mean` has no weight
  argument, so weights enter only where vecdim cannot be meant
  (non-integer/zero/repeated second vector) or explicitly via
  `mean(A,w,dim)` / `mean(A,w,'all')`; `mean(A,[1 2])` stays
  vecdim. Witness: independent `np.average` at 1e-12
  (`mean([1 2 3],[1 1 2])` 2 -> 2.25). Guard
  `test_weighted_mean133.py` (5 tests); core 1866, NIST 65.
- xcorr/conv2 hardened by seeded differential fuzzing against
  SciPy + MathWorks contract (step 134, 2,539 + 2,532 cases,
  two seeds): 1,028/1,025 mismatches before, 0/0 after. Fixed
  even-kernel `conv2 'same'` crop offset, oversized-kernel
  `'valid'` empty result, scaled unequal-length `xcorr` now an
  error, `'normalized'` alias, and multichannel matrix `xcorr`.
  Guard `test_fuzz_xcorr133.py`.
- AOT elementwise array assignment (step 135): `b = sqrt(a)`
  and the other whitelisted scalar calls compile instead of
  falling back; hot loop 79.55 ms interpreter -> 5.80 ms
  binary (13.7x, output identical), complex-domain programs
  still fall back for exact complex results. Guard
  `test_aot_expand133.py` (6 tests), AOT suite 114 green.
- IE course sample: project crashing
  (`samples/ie-course/crashing.m`, step 136) — 8-activity
  network, normal 27 weeks, added cost to 24/21/18 weeks
  650/1,500/3,050, overall optimum 20 weeks at total 17,650
  with 400/week indirect; all 32 printed values matched by
  path enumeration + exact MILP/HiGHS optima, PASS 32/32.

- `rectint` and `polyxpoly` implemented, the documented
  intersection-geometry family missing beside `polyarea`/
  `inpolygon`/`convhull`: rectangle-pair intersection areas
  (m x n broadcast, edge/corner contact 0, NaN per pair) and
  polyline intersection points with segment indices
  (NaN-separated parts, no auto-closing, shared-vertex touch
  counted once, collinear overlap returns both endpoints).
  Witnesses: documented `rectint` example = 1, matrix form
  [1; 4], independent NumPy recomputation over seeded random
  7x5 pairs; polyxpoly diagonals (0.5, 0.5), independent
  parametric-solve recomputation over seeded random polylines.
  Guard `test_rectpoly.py` (14 tests, 12 red before).
  Builtins 2614 -> 2616.
- `finv` upper-tail saturation fixed: for p > 0.5 the
  complementary beta quantile is used, since (1 - z) with
  z -> 1 destroyed precision for small d2. Found by seeded
  differential fuzzing against SciPy (831 cases, 54
  distribution functions, `fuzz_dist_lane2.py`): before,
  `finv(0.999,5,0.3)` = 5.40432e14 against SciPy 1.99430e19;
  after, exact agreement and the full fuzz run is 0
  mismatches. Guard `test_fuzz_dist_lane2_guard.py` (3 tests,
  2 red before).
- AOT subset: `mean` reduction compiles (scalar vector mean,
  `'all'`, dim-1/dim-2 assignment), mirroring `sum` with
  long-double accumulation divided before rounding; matrix
  mean, `'omitnan'` and dim 3 stay on the interpreter.
  Witnesses: compiled == interpreter exactly on 17 checks
  including `[1e308 1e308]` -> 1e308; hot loop
  `r=r+mean(ones(1,1000))` x2000 compiled 8.08 ms vs
  interpreter 84.3 ms median (10.4x). Guard
  `test_aot_mean.py` (5 tests, 4 red before).
- New IE course workflow `samples/ie-course/facility.m`:
  facility location (centre of gravity, Weiszfeld geometric
  median, exhaustive 1-median and 2-median over candidate
  sites). All 16 printed values match an independent Python
  recomputation (`check_facility.py`, PASS 16/16); best pair
  sites (1,3) load-distance 1773.209188, 30.26% below the
  best single site.

- `x2fx`, `candgen`, `cordexch`, `rowexch`, `candexch` and
  `dcovary` implemented, the documented D-optimal design family
  still missing beside `ff2n`/`fracfact`/`ccdesign`/`bbdesign`:
  model matrix for linear/interaction/quadratic/purequadratic
  and term-matrix models, candidate sets (factorial corners,
  plus axial and centre for quadratic models, `'bounds'`
  rescaling), coordinate exchange over [-1,1]^n and row
  exchange over a candidate set maximising det(X'*X) with
  deterministic fixed-seed starts (`'tries'`/`'maxiter'`/
  `'init'`), and the coefficient covariance inv(X'*X).
  Witnesses: the 2^2 factorial optimum det = 64 (Hadamard bound
  attained, X'*X = 4I), interaction optimum det = 256,
  `candexch` matching exhaustive C(9,6) enumeration det = 256,
  `dcovary` of the 2^2 design exactly I/4. Guard
  `test_doptimal120.py` (8 tests, 7 red before); new external
  sample `doe/15_doptimal_design`. Builtins 2608 -> 2614.

- `ldl`, `condest`, `normest`, `cdf2rdf`, `ordqz` and
  `spaugment` implemented, the documented factorisation and
  estimate family still missing beside `chol`/`lu`/`qr`/
  `schur`/`qz`/`rsf2csf`: Bunch-Kaufman LDL with 1x1/2x2 pivot
  blocks (`P'*A*P = L*D*L'`, `'vector'` form, sparse in/out),
  Hager-Higham 1-norm condition estimate with the approximate
  null vector (singular gives `Inf`), power-iteration 2-norm
  estimate, complex-to-real Schur conversion preserving
  eigenvalue order, generalized Schur reordering by logical
  select or `'lhp'`/`'rhp'`/`'udi'`/`'udo'`, and the sparse
  augmented least-squares system. Witnesses: LDL inertia
  against NumPy eigenvalues including the `[0 1; 1 0]` 2x2
  pivot, `condest(hilb(6))` against the exact 1-norm condition
  2.9070279e7 from an explicit inverse, `normest` against the
  exact 2-norm 17.4508955846, `spaugment` against NumPy
  `lstsq`. Guard `test_ldl119.py` (9 tests, all red before);
  new external sample `numeric/19_ldl_condest_ordqz`.
  Builtins 2602 -> 2608.

- `amd`, `symamd`, `colamd`, `colperm`, `dmperm`, `sprank`,
  `etree`, `spconvert`, `spones`, `spalloc`, `spfun` and
  `sprandsym` implemented, the documented sparse ordering and
  structure family still missing beside `sparse`/`spdiags`/
  `symrcm`: exact minimum-degree ordering on the symmetrized
  pattern (dense rows last, `stats(4)` the exact Cholesky
  factor nonzero count), column ordering on the
  column-intersection graph, the full Dulmage-Mendelsohn
  decomposition `[p, q, r, s, cc, rr]` (maximum matching by
  Hopcroft-Karp, under/well/over-determined coarse blocks,
  fine blocks from the SCCs of the well-determined part),
  structural rank, elimination tree with postordering and
  `'col'` form, and the external-format/pattern utilities.
  Witnesses: arrow-matrix Cholesky fill 820 natural vs 79
  under `amd`, 12-by-12 grid Laplacian fill 1739 natural vs
  1026 under `symamd` and 1345 under `colamd` (counted by an
  independent elimination game), structural rank cross-checked
  against SciPy `maximum_bipartite_matching`, coarse/fine zero
  blocks verified entry by entry. Guard
  `test_sparseord118.py` (12 tests, all red before); new
  external sample `numeric/18_sparse_ordering_dmperm`.
  Builtins 2590 -> 2602.

- `bicg`, `cgs`, `qmr` and `tfqmr` implemented, the four
  documented MATLAB iterative solvers still missing beside
  `pcg`/`gmres`/`bicgstab`/`minres`/`symmlq`/`lsqr`:
  `[x, flag, relres, iter, resvec]` with flags 0-4, diagonal and
  split `M1*M2` preconditioners, function-handle operators
  (`bicg`/`qmr` handles receive `'transp'` for `A'`, as
  documented) and `x0`; on failure the iterate with the
  smallest true residual is returned. `qmr` is two-sided
  Lanczos with full re-biorthogonalization and a
  quasi-minimal subproblem each iteration; `tfqmr` is
  Freund's smoothing of the CGS sequences, judged on the true
  residual. Witness: a nonsymmetric tridiagonal system with
  known solution ones, cross-checked against SciPy's own
  `bicg`/`cgs`/`qmr`/`tfqmr` on the identical matrix. Guard
  `test_bicg117.py` (6 tests, all red before); new external
  sample `numeric/17_bicg_cgs_qmr_tfqmr`. Builtins
  2586 -> 2590.

- `minres` and `symmlq` implemented (Paige-Saunders Lanczos
  subproblems with full reorthogonalization in the preconditioner
  inner product), completing the documented iterative-solver family
  beside `pcg`/`gmres`/`bicgstab` for symmetric indefinite systems:
  `[x, flag, relres, iter, resvec, resveccg]` with flags 0-5
  (including 5 for a non-SPD preconditioner), diagonal and split
  `M1*M2` preconditioners, function-handle operators and `x0`.
  Witnesses: the documented MathWorks indefinite example
  `diag([20:-1:1,-1:-1:-20])` converges under `symmlq` at
  iteration 39, and the documented 400-by-400 tridiagonal
  `minres` example stops at iteration 20 by default
  (relres 0.017) and converges at iteration 200 with
  `tol=1e-4, maxit=250`. Guard `test_minres116.py` (10 tests, all
  red before); new external sample
  `numeric/16_minres_symmlq_indefinite`. Builtins 2584 -> 2586.

- Documented `lsim`/`initial` state-space contract implemented:
  `[y, t, x] = lsim(sys, u, t, x0, method)` with `x0` the state
  at `t(1)` (zero at `t(1)` by default -- the input history
  starts at `t(1)`, unlike `step`/`impulse` whose event is at
  0), `method` `'foh'` (default, linear input interpolation)
  or `'zoh'`, `[]` as the documented placeholder when only the
  method is given, MIMO `ss` models (one `u` column per input),
  and `[y, t, x] = initial(sys, x0, t)`.  `x0` and the state
  trajectory `x` are state-space only, as in MATLAB, and raise
  named errors for `tf`.  Witness: guard `test_lsim112.py`
  (5 errors before) checks analytic diagonal-`A` and `1/(s+1)`
  values; new external sample `control/14_lsim_x0_method`.
  Builtins 2584 unchanged.

- Distribution-fit `parmci` contracts fixed to the documented
  MathWorks forms: `[parmhat, parmci] = wblfit(data, alpha,
  censoring, freq)` returns the 2x2 confidence interval (the
  scalar mean life moved to a third, Taraz-only output; the
  legacy `wblfit(times, cens)` form still works),
  `[parmhat, parmci] = gevfit(data, alpha)` returns the 2x3
  interval instead of the scalar log-likelihood (loglik/stats
  stay as extra outputs, invented 10-observation floor removed),
  `gpfit` defaults `theta` to 0 (not `min(x)`) and returns a real
  interval, and `gamfit`/`betafit`/`evfit`/`raylfit`/`mle`
  interval positive parameters on the log scale so bounds cannot
  go negative.  `[h, p, jbstat, critval] = jbtest(x, alpha)` and
  `adtest` likewise return the scalar statistic with positional
  alpha, not a struct.  Witness: guard `test_parmci111.py`
  recomputes every interval from the likelihood with scipy;
  external reliability sample now prints the documented
  `parmci` bounds.  Builtins 2584 unchanged.

- Deviations D01/D02/D18 reversed: `sum`/`mean`/`prod`/`min`/`max`
  without a dimension now operate along the first non-singleton
  dimension (column-wise for a matrix), as in MATLAB, instead of
  reducing the whole matrix.  `'all'`, explicit dim/vecdim,
  vector and scalar forms are unchanged; `[M,I] = min(A)` gives
  the index within each column.  Grid types (datetime/duration/
  string/categorical) and tall reductions follow the same rule,
  and the AOT scalar `sum(a)` on a matrix falls back to the
  interpreter (the result is a row vector).  Witness: the
  external sample suite went 133/134 -> 134/134
  (`doe/13_mean_matrix_column_means` was the sole failure).
  COMPAT-fa.md and MIGRATION-fa.md updated with the probes.

- Cash-flow price/yield and discount-security price added:
  `cfprice`/`cfyield` (per-instrument rows, NaN padding,
  datenum/datetime/char dates, `Basis` 0-5 and
  `CompoundingFrequency`, semiannual by default) and
  `prdisc`/`discrate` (inverse pair, vector broadcast).
  All four were previously undefined. Witnesses are documented
  facts: the `cfprice` example ([30 40 30] on
  15-Jul-2004/05/06 at 5% from 01-Jul-2003) recomputed from
  calendar day counts, and `discrate` 12-Jan-2000 to
  25-Jun-2000, face 100, price 97.74, Basis 0 = 0.0501.
  Bases 6-13 are named errors, not approximations.
  Builtins 2580 -> 2584.

- Fractional factorial designs and stepwise regression
  added: `fracfact` (two-level design from generator words,
  sign reversal, `MaxInt`/`FactorNames` confounding cell),
  `fracfactgen` (smallest design for model terms at a given
  resolution, words or 0/1 term matrix), `stepwisefit`
  (documented add/remove algorithm with `InModel`, `Keep`,
  `PEnter`, `PRemove`, `MaxIter`, `Scale`, `Display`, NaN-row
  dropping, stats/nextstep/history outputs) and `stepwiselm`
  (BIC/AIC/R-squared stepwise linear model, fitlm-shaped).
  All four were previously undefined. Witnesses are documented
  facts: `fracfact("a b c abc")` is the documented 8x4 design
  with the documented 11x3 confounding pattern;
  `fracfactgen('a b c d',3,4)` is `{'a';'b';'c';'abc'}` and
  `fracfactgen('a b c d e f',4,4)` ends in `bcd`/`acd`;
  `stepwisefit` on the Hald cement data adds column 4 then
  column 1, final model 1 and 4, b `[1.4400; 0.4161; -0.4100;
  -0.6140]`. Builtins 2576 -> 2580.

- Odd-characteristic Galois field arithmetic added:
  `gfadd`/`gfsub`/`gfconv`/`gfdeconv` over GF(p) with
  ascending coefficients (char and string polynomial
  spellings included) and over GF(p^m) elements in
  exponent form, `gfmul`/`gfdiv` on exponents, `gftuple`
  format conversion and field lists, `gftrunc`,
  `gfpretty`, `gfprimdf` default primitive polynomials
  and `gfminpol` minimal polynomials. All eleven were
  previously undefined. Witnesses are documented facts:
  `gfadd([2 3 1],[4 2 3],5)` is `[1 0 4]`;
  `gfdeconv([0 1 0 1 1],[1 1],3)` gives q `[1 0 0 1]`,
  r 2; `gfprimdf(2,5)` is `[2 1 1]` and the GF(3^m)
  defaults for m=3..5 are `1+2X+X^3`, `2+X+X^4`,
  `1+2X+X^5`; `gfminpol(1,4,3)` is `[2 1 0 0 1]`; the
  documented `gftuple((-1:5^4-2)',4,5)` field list is
  625x4 with alpha^4 row `[3 3 4 0]`; `gfadd(2,4,field)`
  is 1 on the documented GF(3^2) field. Builtins
  2565 -> 2576.

- Distance spectrum and coded BER added: `distspec`
  (exact error-event enumeration by (state, output weight),
  with event counts and information-bit weights),
  `iscatastrophic` (zero-output-cycle graph criterion),
  `bercoding` ('conv' soft/hard from a distspec spectrum,
  'block' hard/soft, 'Hamming', extended 'Golay' 24 and
  'RS' hard, with an optional trailing modulation such as
  `'qam',16`) and `oct2dec`. All four were previously
  undefined, so the documented
  poly2trellis -> distspec -> bercoding workflow died at
  distspec. Witnesses are documented facts: the rate-2/3
  example `poly2trellis([5 4],[23 35 0;0 5 13])` with four
  components gives dfree 5, weight `[1 6 28 142]`, event
  `[1 2 8 25]`; the (5,7) code gives dfree 5 with event
  `[1 2 4 8]` and weight `[1 4 12 32]`; generators (6,5)
  octal are catastrophic and (5,7) are not; the documented
  (15,11) RS 16-QAM coded BER at EbNo 12 dB is 1.92e-6
  against 1.39e-4 uncoded. Builtins 2545 -> 2549.

- Source coding added: `huffmandict`/`huffmanenco`/
  `huffmandeco` (N-ary, 'max'/'min' variance, numeric and
  alphanumeric cell symbols), `arithenco`/`arithdeco`
  (exact rational interval, shortest binary fraction),
  `lloyds` (Lloyd scalar-quantizer optimization with
  distortion outputs) and `dpcmenco`/`dpcmdeco`/`dpcmopt`.
  All nine were previously undefined, so the documented
  source-coding workflows died at the first call.
  Witnesses are documented facts: `huffmandict([1 2 3],
  [.1 .1 .8])` is `{[1 1]; [1 0]; [0]}`,
  `huffmandict(1:5, [.3 .3 .2 .1 .1])` has avglen 2.2 and
  the ternary 'min' dictionary is
  `{[2]; [1]; [0 0]; [0 2]; [0 1]}`, the documented
  500-symbol arithmetic example with counts `[10 10 80]`
  round-trips in 459 bits, and the documented DPCM
  sawtooth example has distortion 0.0327 while `dpcmopt`
  on the same training signal reaches 0.00024. The
  `controlchart` help entry missing from the external
  campaign was also seated, so every builtin again has
  help. Builtins 2536 -> 2545.

- Reed-Solomon and BCH block codes added: `rsgenpoly`/
  `rsenc`/`rsdec`, `bchgenpoly`/`bchenc`/`bchdec`,
  `bchnumerr` and `primpoly` (plain numeric rows over
  GF(2^m) with the documented default primitive
  polynomials, systematic encoding, shortened codes,
  `paritypos` 'beginning', Berlekamp-Massey decoding with
  `cnumerr` -1 on more than t errors). All eight were
  previously undefined, so the documented error-correction
  workflows died at the first call. Witnesses are
  documented facts: `rsgenpoly(7,3)` is `[1 3 1 2 3]`,
  `rsenc([2 7 3; 4 0 6],7,3)` is
  `[2 7 3 3 6 7 6; 4 0 6 4 2 2 0]`, `bchgenpoly(15,5)`
  is x^10+x^8+x^5+x^4+x^2+x+1 with t=3, `bchgenpoly(15,11)`
  is `[1 0 0 1 1]` and `[1 1 0 0 1]` under
  `'D^4+D^3+1'`, and `primpoly(5,'all')` is
  `[37;41;47;55;59;61]`. Builtins 2526 -> 2534.

- Integer/bit conversion added: `int2bit`/`bit2int` (each
  element to `n` column-wise bits, MSB first unless
  `msbfirst` is false, output rows `n` times the input rows
  with other dimensions unchanged, only the `n` least
  significant bits kept; `bit2int` inverts groups of `n`
  bits and `'IsSigned', true` reads each group as two's
  complement). Both were previously undefined, so the
  documented symbol-mapping workflows died at the first
  call. Witnesses are documented and hand-known facts:
  `int2bit([12 5], 4)` has columns 1100 and 0101, the
  documented matrix example `[10 6 14; 11 5 9]` at `n=4`,
  `msbfirst=false` starts `0 0 0 / 1 1 1`, -1 in four bits
  is 1111, and values needing nine bits do not survive an
  eight-bit signed round trip but do at `n=9`. Builtins
  2524 -> 2526.

- APSK modulation added: `apskmod`/`apskdemod` (points per
  ring `M`, each a multiple of four with a power-of-two sum,
  increasing `radii`, per-ring `phaseoffset` defaulting to
  `pi./M`; default `'gray'` mapping for equal rings and
  `'contourwise-gray'` otherwise, custom `SymbolMapping`
  vectors, bit input/output with columns as channels,
  `UnitAveragePower`, and exact/approximate LLR soft output
  over `NoiseVariance`). Both were previously undefined.
  Witnesses are documented and hand-known facts: the
  documented default contourwise-gray mapping for
  `M=[4 12]`, `radii=[1 2]` is
  `[0 4 12 8 1 3 2 6 7 5 13 15 14 10 11 9]` over inner
  radius-1 points at `pi/4+k*pi/2` and outer radius-2 points
  at `pi/12+k*pi/6`, every ring's labels differ by one bit
  around the ring (checked also for the documented
  64-APSK rings `[8 12 16 28]`), equal-ring gray labels
  also differ by one bit radially, the documented 64-APSK
  custom-mapping bit example round-trips exactly, unscaled
  mean power for `[4 12]`/`[1 2]` is 3.25 and unit-average
  power makes it 1, and soft bits at an exact 32-APSK point
  match the nearest-distance formula. Builtins 2522 -> 2524.

- OFDM modulation added: `ofdmmod`/`ofdmdemod` (centred
  subcarrier ordering with index 1 the most negative
  frequency and `nfft/2+1` DC for even `nfft`, `1/nfft` IFFT
  normalisation, cyclic prefix from the last samples,
  scalar or per-symbol `cplen`, null and pilot packing,
  per-antenna 3-D input, `OversamplingFactor` zero-padding
  with power preserved, and `symOffset` FFT-window placement
  defaulting to `cplen`). Both were previously undefined.
  Witnesses are hand-known and documented facts: a DC-only
  height-8 grid at `nfft=8` modulates to all ones, subcarrier
  1 alternates +1/-1, subcarrier 8 sounds at frequency +3,
  the documented 64-FFT null/pilot packing (48 data carriers)
  and varying `cplen=[16 32]` examples round-trip exactly,
  oversampling by 2 and by 4/3 round-trips, and a symbol
  offset one sample early rotates frequency k by
  `exp(-2*pi*i*k/nfft)`. Builtins 2520 -> 2522.

- FSK and MSK modulation added: `fskmod`/`fskdemod` (centred
  tones at `(p-(M-1)/2)*freqsep`, Gray default or `'bin'`,
  `'cont'` phase continuity default or `'discont'`, `Fs`
  defaulting to `nsamp`; demodulation by largest tone
  correlation magnitude, immune to a constant phase rotation)
  and `mskmod`/`mskdemod` (phase advancing exactly +/-pi/2 per
  bit, `'diff'` differential encoding default or `'nondiff'`,
  `initphase` a multiple of pi/2 per channel, `phaseout` in
  {0, pi/2, pi, 3*pi/2}). All four were previously undefined.
  Witnesses are hand-known waveform facts: binary FSK at
  freqsep 2, Fs 8 steps phase by -/+pi/4 per sample, Gray
  symbol 2 of M=4 is the highest tone, `'cont'` is one unbroken
  phase ramp while `'discont'` restarts at phase 0, nondiff MSK
  [1;1] ends at phase pi and [1;0] at 0, and demodulation
  inverts modulation exactly per column. Builtins 2516 -> 2520.

- Theoretical BER analysis added: `qfunc`/`qfuncinv` (standard
  normal tail and its inverse), `berawgn` (uncoded BER/SER over
  AWGN for PAM, rectangular QAM, PSK/OQPSK with `'diff'`/
  `'nondiff'`, DPSK, orthogonal and binary nonorthogonal FSK
  coherent/noncoherent, and MSK precoded/conventional;
  `'cpfsk'` raises a named unsupported error), `berfading`
  (Rayleigh with maximal-ratio diversity, Rician via appended
  `K`, BPSK phase-error form), and `berconfint` (exact
  Clopper-Pearson interval). All five were previously undefined.
  Witnesses are hand-known values and identities: `qfunc(1)` =
  0.15865525393145707, BPSK/QPSK at 0 dB `qfunc(sqrt(2))` =
  0.07864960352514257, coherent BFSK `qfunc(1)`, noncoherent
  BFSK `(1/2)exp(-1/2)`, DPSK `(1/2)exp(-1)`, DQPSK
  0.16390753 at 0 dB (Marcum-Q value), 16-QAM BER
  `(3/4)qfunc(sqrt(4/5))` at 0 dB, Rayleigh BPSK
  `(1/2)(1 - 1/sqrt(2))` and DPSK `1/4` at 0 dB, Rician
  `K = 0` equal to Rayleigh, and `berconfint(100, 10^6)` =
  [8.1365e-05, 1.2163e-04]. Builtins 2511 -> 2516.

- Elliptic and integral special functions added: `ellipke`
  (complete K/E, parameter m in [0,1]), `ellipj` (Jacobi
  sn/cn/dn, degenerating to sin/cos/1 at m=0 and tanh/sech/sech
  at m=1), `ellipkinc`/`ellipeinc` (incomplete, amplitude first),
  `expint` (E1 with the negative-real branch cut,
  `expint(-1)` = -Ei(1)-i*pi), `sinint`/`cosint`,
  `fresnelc`/`fresnels`, `dawson`, `erfi`, and the inverses
  `betaincinv`/`gammaincinv` with `'lower'`/`'upper'` types.
  All thirteen were previously undefined. Witnesses are
  hand-known values and identities: K(0)=E(0)=pi/2, K(1)=Inf
  with E(1)=1, K(0.5)/E(0.5), sn^2+cn^2=1, `expint(1)` =
  0.21938393439552027, `sinint(1)`/`cosint(1)`,
  `fresnelc(1)`/`fresnels(1)` with 0.5 at Inf, `dawson(1)`,
  `erfi(1)` with `erfi(1i)` = i*erf(1),
  `betaincinv(0.6875,2,3)` = 0.5 and
  `gammaincinv(1-exp(-1),1)` = 1. Builtins 2498 -> 2511.

- Special functions added: `besselj`/`bessely`/`besseli`/
  `besselk`/`besselh` (real order, broadcasting with the
  documented nu-row/Z-column value table, `scale=1`
  exponential scaling so `besseli(0,1000,1)` stays finite,
  `ierr` second output), `airy` (Ai/Ai'/Bi/Bi' by k=0..3,
  scaled form), `legendre` (all orders m=0..n with the
  Condon-Shortley factor, `'sch'`/`'norm'` scalings),
  `betainc` (regularized incomplete beta, `'upper'`),
  `gammainc` (normalized incomplete gamma, `'upper'` and
  scaled forms) and `erfcx`. All ten were previously
  undefined. Witnesses are hand-known values and identities:
  J0(1)/Y0(1)/I0(1)/K0(1), the Bessel recurrence, Ai(0)/
  Ai'(0)/Bi(0)/Bi'(0) with Wronskian 1/pi, the documented
  `legendre(2,0:0.1:0.2)` matrix, `betainc(0.5,2,3)` =
  0.6875 exactly, `gammainc(1,1)` = 1-exp(-1) with
  `'scaledlower'` exp(1)-1, and `erfcx(1)` =
  0.427583576155807. Builtins 2488 -> 2498.

- Interleaving added: `intrlv`/`deintrlv` (permutation
  `data(elements)` per column), `matintrlv`/
  `matdeintrlv` (fill by rows, empty by columns, and the
  reverse), `randintrlv`/`randdeintrlv` (legacy integer
  state, repeatable and inverted by the same state),
  `convintrlv`/`convdeintrlv` (shift registers with
  delays `(k-1)*slope` against `(N-k)*slope`, pair delay
  `N*(N-1)*slope`, `state.value`/`state.index` for
  piecewise processing) and `helintrlv`/`heldeintrlv`
  (helical matrix, `state.value` cell of remaining
  symbols per column, pair delay
  `col*ngrp*ceil(stp*(col-1)/ngrp)`). All ten were
  previously undefined. Witnesses are the documented
  MathWorks examples: the `deintrlv` page permutation
  `[6 3 7 8 5 1 2 4 9 10]` on `10:10:100`, the
  `matintrlv` page matrices for (2,3) and (3,2), the
  `helintrlv` page blocks `[1:12]'`/`[13:24]'` with
  state `{[], 8, [11 12]}`, and the `heldeintrlv` page
  pair (col=4, ngrp=3, stp=2, delay 24, symbol error
  rate 0). Builtins 2478 -> 2488.

- Linear block coding added: `hammgen` (parity-check and
  `[P I]` generator matrices from a primitive polynomial,
  vector or text form), `cyclpoly` (`'min'`/`'max'`/`'all'`
  or a weight, coefficients in ascending powers),
  `cyclgen` (systematic and `'nonsys'` matrices),
  `gen2par` (both directions), `syndtable` (minimum-weight
  coset leaders, syndrome decimal value with the leftmost
  bit most significant), `gfweight` (exact minimum
  distance from generator/parity-check matrix or cyclic
  generator polynomial) and `encode`/`decode`
  (`'hamming'`/`'linear'`/`'cyclic'` with `'/binary'` or
  `'/decimal'`, matrix and vector and decimal formats,
  zero padding with `added`, syndrome decoding with an
  optional table, `err`/`ccode`/`cerr` outputs). All
  eight were previously undefined, so the documented
  `hammgen` -> `encode` -> `decode` and `cyclpoly` ->
  `cyclgen` -> `syndtable` -> `encode` -> `decode`
  workflows died at the first call. Witnesses are the
  documented MathWorks examples: `hammgen(3)` and
  `hammgen(4,'1+D+D^4')` matrices, `cyclpoly(15,4,'all')`
  rows and its `'max'` row, `cyclgen(7,cyclpoly(7,4))`
  matrices, the [6,4] cyclic example in binary matrix,
  binary vector and decimal formats ([9;5;13] ->
  [39;20;54]), and the `syndtable` syndrome example.
  Builtins 2470 -> 2478.

- Convolutional coding added: `poly2trellis` (octal
  generator/feedback polynomials, leftmost bit MSB, state
  is previous inputs most-recent-first, `outputs` as octal
  numbers), `istrellis`, `convenc` (puncture pattern,
  initial/final state for piecewise encoding) and `vitdec`
  (exact whole-frame Viterbi, `'trunc'`/`'term'`/`'cont'`,
  `'hard'`/`'soft'` with `nsdec`/`'unquant'` decisions,
  puncture pattern). All four were previously undefined,
  so the documented `poly2trellis` -> `convenc` -> `vitdec`
  workflow died at `poly2trellis`. Witnesses are the
  documented MathWorks examples: `poly2trellis(3,[6 7])`
  reproduces the reference page's manual trellis,
  `convenc(ones(3,1))` under `poly2trellis(7,[171 133])`
  is `[1;1;0;1;1;0]` and `[1;1;1;1]` punctured with
  `[1;1;0]`, and `poly2trellis(5,[37 33],37)` is
  systematic in its first output. Builtins 2466 -> 2470.

- General QAM, DPSK, AWGN channel and error counting
  added: `genqammod`/`genqamdemod` (symbol labels on a
  given constellation vector, `'gray'` default, `'bin'`,
  custom order, bit input/output), `dpskmod`/`dpskdemod`
  (phase increments `phaserot + 2*pi*pos/M` down each
  column, initial phase 0, so a constant channel phase
  shift hurts only the first symbol), `awgn` (0 dBW signal
  power by default, `'measured'` or a dBW value, noise
  from the rng stream), `biterr`/`symerr` (bit/symbol
  error counts and rates, `k` bits per symbol,
  row/column/overall) and `convertSNR` (Eb/No, Es/No and
  SNR conversion). All eight were previously undefined,
  so the documented `qammod` -> `awgn(x, snr, 'measured')`
  -> `qamdemod` -> `biterr` link workflow died at `awgn`.
  Witnesses are hand-computed: `dpskmod([0 1 1 0],4,0,
  'bin')` has phases 0, pi/2, pi, pi; measured AWGN at
  10 dB on a unit signal has noise variance 0.1;
  `biterr([0 1 1 0],[0 0 1 1])` is 2 errors, rate 0.5.
  Builtins 2458 -> 2466.

- Digital baseband modulation added: `pammod`/`pamdemod`
  (levels `2*m-M+1`, minimum distance 2, initial phase),
  `pskmod`/`pskdemod` (counter-clockwise from the phase
  offset), `qammod`/`qamdemod` (square QAM, minimum
  distance 2, `UnitAveragePower`, bit input/output;
  cross QAM not yet supported and errors by name) and
  `bi2de`/`de2bi` (base-p, `'right-msb'` default).
  Symbol order `'gray'` is the default (neighbours differ
  in one bit), `'bin'` is sequential (QAM down
  column-wise from the upper-left point) and a custom
  vector labels each position. All eight were previously
  undefined, so the documented bits -> `bi2de` ->
  `qammod` -> `qamdemod` -> `de2bi` link workflow died
  at the first call. Witnesses are hand-computed:
  `pammod(0:3,4,0,'bin')` is `[-3 -1 1 3]`, Gray PAM is
  `[-3 -1 3 1]`, `qammod(0,16,'bin')` is `-3+3i`, every
  adjacent 16-QAM Gray pair differs in exactly one bit,
  and `bi2de([1 1 0])` is 3 (6 with `'left-msb'`).
  Builtins 2450 -> 2458.

- Analog passband modulation added: `ammod`/`amdemod`
  (double-sideband, suppressed carrier unless `carramp`
  transmits it; the demodulator is the documented
  product detector with `butter(5, Fc*2/Fs)` through
  `filtfilt`, or a given `[num, den]`), `ssbmod`/
  `ssbdemod` (single sideband keeping the lower
  sideband, `x.*cos + imag(hilbert(x)).*sin`), `fmmod`/
  `fmdemod` (phase `2*pi*freqdev*cumsum(x)/Fs`, read
  back from the analytic-signal phase derivative) and
  `pmmod`/`pmdemod` (phase `phasedev*x`). All eight were
  previously undefined. Witnesses are hand-computed:
  ammod of a unit message at Fc = 25, Fs = 100 is the
  carrier [1 0 -1 0 1]; ssbmod of a 5 Hz cosine on a
  25 Hz carrier is a pure 20 Hz cosine; fmmod of a zero
  message is the bare carrier; round-trip interior
  errors are 3.4e-4 (AM), 4.5e-4 (SSB), 1.2e-12 (FM
  sine) and 8.8e-3 (PM two-tone). Builtins 2442 -> 2450.

- Waveform and quantization added: `sinc` and `diric`
  (normalized and periodic sinc), `gmonopuls` (unit
  Gaussian monopulse with `'cutoff'`), `buffer` (signal
  framing with overlap/underlap, remainder and
  carry-over outputs), `uencode`/`udecode` (2^n-level
  uniform codec over [-v, v] with saturation, signed
  codes and wrap), `compand` (mu-law and A-law
  compressor/expander) and `quantiz`
  (partition/codebook scalar quantization with
  distortion). All eight were previously undefined.
  Witnesses are hand-computed: sinc(0.5) = 2/pi,
  diric(pi/3, 3) = 2/3, gmonopuls peaks at 1 at
  t = 1/(2 pi fc), buffer(1:10, 4, 1) starts
  [0;1;2;3], uencode([-1 -0.5 0 0.5 1], 2) =
  [0 1 2 3 3], udecode([-1 1 2 -5], 3) =
  [-0.25 0.25 0.5 -1], compand round-trips, and
  quantiz([2 9 8], [3..9], codebook) index [0 7 6].
  Builtins 2434 -> 2442.

- System analysis leftovers added: `esort`/`dsort` (pole
  sorting by descending real part / magnitude, with the
  permutation index), `lsiminfo` (settling time in the
  2% band plus min/max characteristics of a response),
  `covar` (steady-state output covariance under
  white-noise input, continuous and discrete Lyapunov),
  `hinfnorm` and `l2gain` (peak frequency gain, `Inf`
  for an unstable system), `pade` (Pade approximation
  of a pure delay, coefficients or `tf`) and
  `getDelayMargin` (smallest phase-margin over gain
  crossover frequency). All eight were previously
  undefined. Witnesses are hand-computed:
  covar(ss(-1,1,1,0), 1) = 0.5 and the discrete
  ss(0.5,1,1,0,1) gives 4/3; hinfnorm/l2gain of
  1/(s^2+0.2s+1) peak 5.0252 at w = 0.98995;
  pade(1,1) = (2-s)/(2+s), pade(1,2) =
  (s^2-6s+12)/(s^2+6s+12); getDelayMargin of
  1/(s(s+1)) is 1.1507 s at w = 0.78615.
  Builtins 2426 -> 2434.

- Regulator/estimator design and Kalman decompositions
  added: `lqry` (output-weighted LQR, continuous or
  discrete), `lqrd` (discrete LQR gain for a continuous
  plant with exact Van Loan sampled cost), `lqi` (LQ
  integral action on the output error), `reg` (regulator
  from state-feedback K and estimator gain L), `lqe`
  (Kalman estimator gain, matrix form with cross term),
  `ctrbf`/`obsvf` (controllable/observable staircase
  decompositions) and `lyapchol` (upper Cholesky factor
  of the Lyapunov solution). All eight were previously
  undefined. Witnesses are hand-computed: ss(-1,1,1,0)
  with Q = R = 1 gives lqry/lqe gain sqrt(2)-1 and pole
  -sqrt(2); lqrd at Ts = 1 matches the scalar DARE with
  exact sampled weights Qd = (1-e^-2)/2; lqi integral
  gain is exactly -1 in u = -K[x; xi] form;
  reg(ss(-1,1,1,0), 2, 3) has pole -6 and DC gain -1;
  ctrbf/obsvf of diag(-1,-2) find one controllable /
  observable state; lyapchol(diag(-1,-2), I) =
  diag(1/sqrt(2), 1/2). Builtins 2418 -> 2426.

- Canonical forms, resampling and mode separation
  added: `canon` (`'modal'` eigenvector diagonalization
  with real 2x2 complex-pair blocks, `'companion'` SISO
  controller form, transformation `T` as second output),
  `ss2zp` (zeros/poles/gain from state space for a chosen
  input), `d2d` (discrete resampling, exact `'zoh'`
  through the continuous equivalent or `'tustin'`),
  `modsep` (split by a region handle, `region(p) < 0`
  to G1), `freqsep` (slow/fast split by pole magnitude
  against a cutoff), `sminreal` (states on no
  input-to-output sparsity path dropped), `issiso` and
  `order`. All eight were previously undefined. A real
  defect was found and fixed on the way: `dcgain` of a
  discrete model evaluated G(0) instead of G(z=1), so
  `dcgain(ss(0.5,0.5,1,0,1))` returned -1 instead of 1.
  Witnesses are hand-computed: A = diag(-1,-2),
  B = [1;1], C = [1 1] gives ss2zp zero -1.5, poles
  -1 and -2, gain 2; companion of 1/(s^2+3s+2) is
  A = [0 1; -2 -3], B = [0;1], C = [1 0];
  d2d(ss(0.5,0.5,1,0,1), 2) has pole 0.25 and B = 0.75
  with DC gain 1; freqsep at cutoff 5 splits poles -1
  and -10 with parallel sum the original; sminreal of
  diag(-1,-2,-3) with B = [1;0;1], C = [1 1 0] keeps
  only state 1. Builtin count is now 2,418.

- Balanced realization and model reduction added:
  `balreal` (square-root balancing of the stable part,
  both Gramians `diag(g)`, unstable modes kept with
  `g = Inf`), `hsvd` (Hankel singular values, `Inf`
  first), `modred` (state elimination by MatchDC
  residualization, the documented default, or
  `'Truncate'`; legacy `'mdc'`/`'del'` accepted,
  integrator elimination by MatchDC rejected by name),
  `xelim` (truncation), `balred` (balanced truncation
  to a given order, `'Elimination'` name-value),
  `stabsep` (stable/unstable split by ordered real
  Schur plus Sylvester block diagonalization, `D`
  carried by the stable part), `augstate` (state
  appended to the output) and `append`
  (block-diagonal interconnection). All eight were
  previously undefined, so the documented
  balreal -> modred/balred reduction workflow died at
  the first call although `tf`, `ss`, `gram` and
  `minreal` existed. Witnesses are hand-computed from
  the documented definitions: `hsvd(ss(-1,1,1,0))` is
  0.5; for `A = diag(-1,-2)`, `B = [1;1]`, `C = [1 1]`
  both Gramians are `[[1/2,1/3],[1/3,1/4]]` so the
  Hankel singular values are about 0.7310 and 0.0190,
  truncating state 2 gives DC gain 1 while MatchDC
  keeps the original 1.5 with `D = 0.5`; `stabsep` of
  `1/((s+1)(s-2))` splits poles -1 and 2 and the
  parallel sum is the original. Builtin count is now
  2,410.

- Model data extraction and property queries added:
  `ssdata` (stored A/B/C/D unchanged on an `ss` model,
  `tf2ss` realization otherwise, improper systems
  rejected by name), `tfdata` and `zpkdata` (MATLAB
  cell-array form by default, plain vectors with
  `'v'`, roots sorted real-then-imaginary), `frdata`
  (response/frequency/Ts columns, `frd` models only),
  `isct`/`isdt` (split on `Ts`), `isproper`
  (`deg(num) <= deg(den)`) and `tzero` (transmission
  zeros, empty 0-by-1 column when there are none).
  All eight were previously undefined, so the documented
  build -> interconnect -> extract-the-data-back workflow
  died at the first call although `tf`, `ss`, `zpk` and
  `frd` existed. Witnesses are hand-computed from the
  documented definitions: `tfdata(tf([2 6],[1 3 2]),'v')`
  is num `[2 6]`, den `[1 3 2]`; `zpkdata` of the same
  system is z `-3`, p `[-2;-1]`, k `2`;
  `ssdata(tf(1,[1 1]))` is A=-1, B=1, C=1, D=0;
  `frdata(frd(tf(1,[1 1]),[0 1]))` is resp
  `[1; 0.5-0.5i]` at freq `[0;1]`; `pid(0,0,1)` = s is
  improper. Builtin count is now 2,402.

- Frequency response, margins, peak gain, minimal
  realization and test signals added: `freqresp`
  (`H(jw)` continuous, `H(exp(j*w*Ts))` discrete, column
  output, stored points only on an `frd` model with
  off-grid frequencies rejected by name), `evalfr`
  (point evaluation in the s-plane, z-plane when
  discrete), `frd` (ResponseData/Frequency/Ts struct
  from a system or measured data), `getPeakGain`
  (log scan plus golden-section refinement, `w = 0`
  included), `allmargin` (every gain/phase crossover,
  delay margin `PM(rad)/Wcp`, unity negative-feedback
  `Stable`), `sigma` (SISO magnitude `|H(jw)|`),
  `minreal` (pole-zero cancellation within `tol`,
  default `sqrt(eps)`) and `gensig`
  (`'sin'`/`'square'`/`'pulse'` test signals for
  `lsim`). All eight were previously undefined, so the
  documented build -> interconnect -> measure workflow
  died at the first call although `tf`, `bode`, `margin`
  and `lsim` existed. Witnesses are hand-computed from
  the documented definitions: `freqresp(tf(1,[1 1]),1)`
  is `0.5-0.5i`, the resonant `1/(s^2+0.2s+1)` peaks at
  5.0252 at `w = 0.98995`, `1/(s(s+1))` has phase
  margin 51.83 deg at `w = 0.78615` and delay margin
  1.1507 s, and `minreal` reduces
  `feedback(pid(1,1), tf(1,[1 1]))` to the constant 1.
  Builtin count is now 2,394.

- Dynamic-system model forms and interconnection added:
  `ss` (A/B/C/D/Ts struct, SISO forms also carrying
  `Numerator`/`Denominator` by Leverrier-Faddeeva so
  `step`/`bode`/`feedback` accept them, `ss(sys)`
  conversion), `zpk` (Z/P/K/Ts, conjugate-pair roots
  only, `zpk(sys)`), `pid` (`Kp + Ki/s + Kd*s/(Tf*s+1)`,
  discrete `Ts > 0` rejected by name), `feedback`
  (negative by default, `+1` for positive, scalar sensor
  gain accepted, `Ts` must match), `series`, `parallel`
  (exact polynomial algebra, no pole-zero cancellation),
  `pole` and `zero` (columns sorted by real then
  imaginary part, empty 0-by-1 for a constant numerator),
  and `tf(sys)` conversion. All eight were previously
  undefined, so the documented build -> interconnect ->
  close-the-loop workflow died at the first call although
  `tf`, `step` and `dcgain` existed. Witnesses are
  hand-computed from the documented definitions:
  `feedback(tf(1,[1 1]),1)` is `1/(s+2)` with pole -2,
  `series` of `1/(s+1)` and `1/(s+2)` is
  `1/(s^2+3s+2)`, `parallel` of the same pair is
  `(2s+3)/(s^2+3s+2)`, `ss([0 1;-2 -3],[0;1],[1 0],0)`
  is `1/(s^2+3s+2)`, and `pid(1,1,1,0.1)` is
  `(1.1s^2+1.1s+1)/(0.1s^2+s)`. Builtin count is now
  2,386.

- Corner detection and feature matching added: `corner`
  (Harris by default, `'MinimumEigenvalue'`, at most 200
  corners, `QualityLevel` default 0.01,
  `SensitivityFactor` default 0.04, Gaussian
  `FilterCoefficients` length 5 sigma 1.5),
  `detectHarrisFeatures` and `detectMinEigenFeatures`
  (`FilterSize` default 5 with sigma `FilterSize/3`,
  `MinQuality` default 0.01, `ROI`), `detectFASTFeatures`
  (9-of-16 contiguous arc on the radius-3 circle,
  `MinContrast` default 0.2), `extractFeatures` (Block
  descriptor, `BlockSize` default 11, only blocks fully
  inside the image, mean-removed unit-norm patch; FREAK
  and the other binary descriptors are rejected by name)
  and `matchFeatures` (unit-normalised rows, SSD range
  [0,4], SAD [0, 2*sqrt(N)], `MatchThreshold` default
  1.0 percent of that range, `MaxRatio` default 0.6,
  `Unique` default false). All six were previously
  undefined, so the documented detect -> extract ->
  match workflow died at the first call although `edge`
  and `fitgeotrans` existed. Witnesses are
  hand-computed from the documented definitions: a
  white square rows/cols 6:16 on black gives exactly
  its four corners (6,6), (16,6), (6,16), (16,16) under
  Harris, minimum-eigenvalue at `FilterSize` 3 and FAST
  (11-pixel darker arc), a constant image and a straight
  edge give none, and the same square shifted by (3,2)
  matches all four corners at metric 0. Builtin count
  is now 2,378.

- Hough line and circle detection added: `hough`
  (`rho = x*cos(theta) + y*sin(theta)`, origin at the
  top-left pixel centre, theta default -90:89,
  `RhoResolution` default 1, legacy `ThetaResolution`
  accepted), `houghpeaks` (one peak by default,
  `Threshold` default `0.5*max(H(:))`, suppression
  neighbourhood the smallest odd values >= `size(H)/50`),
  `houghlines` (`FillGap` default 20, `MinLength` default
  40, struct array with `point1`/`point2`/`theta`/`rho`),
  and `imfindcircles` (gradient-direction circular Hough
  voting, `ObjectPolarity` default `'bright'`,
  `Sensitivity` default 0.85, Otsu `EdgeThreshold` by
  default, `'PhaseCode'`/`'TwoStage'` over the same
  accumulator). All four were previously undefined, so the
  documented edge -> hough -> houghpeaks -> houghlines
  workflow died at the first call although `edge` existed.
  Witnesses are hand-computed from the documented
  definitions: a vertical line in column 4 puts 10 votes
  in the theta 0, rho 3 bin, a horizontal line in row 5
  peaks at theta -90, rho -4, the main diagonal at
  theta -45, rho 0, a 9-pixel segment is discarded at the
  default `MinLength` 40 and kept at 7, and a synthetic
  bright disk of radius 6 at (21, 19) is recovered at
  centre (21, 19), radius 6.12, metric 0.424. Builtin
  count is now 2,372.

- Image deconvolution and PSF/OTF conversion added:
  `deconvlucy` (Lucy-Richardson, 10 iterations default,
  damping threshold, per-pixel weight, readout noise),
  `deconvwnr` (Wiener filter `conj(H)/(|H|^2+NSR)`, NSR
  default 0, scalar or spectral array), `deconvreg`
  (constrained least squares with Laplacian
  regularisation by default, Lagrange multiplier chosen
  so the residual power equals the noise power, scalar
  `lrange` taken as the multiplier itself), `edgetaper`
  (autocorrelation-weighted blend with the circularly
  blurred image, centre untouched, PSF at most half the
  image), and `psf2otf` / `otf2psf` (centre-shifted FFT
  pair with centre crop). All six were previously
  undefined, so a real MATLAB deblurring script died at
  the first call although `fspecial` and `imfilter`
  existed. Witnesses are hand-computed from the
  documented definitions: a delta PSF has OTF
  identically 1, Wiener filtering with NSR = 1 on a
  delta PSF halves the image, a constant image is
  untouched by `deconvreg` and `deconvlucy`, and
  `edgetaper` leaves the centre unchanged. Builtin
  count is now 2,368.

- Local and edge-preserving image filters added:
  `imgradientxy` (Sobel/Prewitt unnormalised, central and
  intermediate differences, replicate borders),
  `entropyfilt` (9-by-9 default, symmetric padding,
  256-bin entropy in bits), `ordfilt2` (order statistic
  with additive offsets `S`, zero or symmetric padding),
  `modefilt`, `integralImage` (zero-padded top and left)
  and `integralBoxFilter` (unpadded part only, mean by
  default, `NormalizationFactor` for sums),
  `imguidedfilter` (local linear model, `NeighborhoodSize`
  [5 5] and `DegreeOfSmoothing` 0.01 defaults),
  `imbilatfilt` (range variance 0.01 and spatial sigma 1
  defaults), `imdiffusefilt` (Perona-Malik exponential or
  quadratic conduction, 5 iterations, maximal
  connectivity, gradient threshold 0.1 default),
  `imhistmatch` (cumulative-histogram matching, 64 bins
  default, reference histogram output) and `adaptthresh`
  (local mean/median/Gaussian statistic scaled by
  1.6-sensitivity bright or 0.4+sensitivity dark). All
  eleven were previously undefined, so a real MATLAB
  directional-gradient, local-entropy, integral-image,
  edge-preserving-smoothing, histogram-matching or
  adaptive-threshold script died at the first call.
  Witnesses are hand-computed from the documented
  definitions: a unit x-ramp has Sobel Gx = 8 at the
  centre, a 3-by-3 window with six 0s and three 1s has
  entropy H(1/3) = 0.9183 bits, integralImage([1 2;3 4])
  ends at 10 and its 3-by-3 box mean is 5, diffusion
  across a unit step at threshold 0.01 conducts nothing,
  and adaptthresh on a constant 0.5 image gives 0.55
  bright and 0.45 dark. Builtin count is now 2,362.

- Geometric image transforms added: `affine2d` /
  `projective2d` (row-vector convention `[x y 1] * T`,
  translation in `T(3,1:2)`), `imref2d` (world/intrinsic
  limits and pixel extents), `imwarp` (inverse-mapping
  warp, nearest/linear/cubic, `OutputView` full/same/
  imref2d, `FillValues`, optional input reference),
  `fitgeotrans` (nonreflective similarity, similarity,
  affine and projective from control points, exact on
  exact points), `transformPointsForward` /
  `transformPointsInverse`, `invert`, `outputLimits`,
  `intrinsicToWorld` / `worldToIntrinsic`, and the
  legacy `maketform` / `tformfwd` / `tforminv` /
  `imtransform`. All fifteen were previously undefined,
  so a real MATLAB registration script died at the first
  call. Witnesses are hand-computed from the documented
  definitions: translation by (2,3) sends (1,1) to (3,4),
  a projective last column [0.1; 0; 1] sends (10,0) to
  (5,0), imref2d([4 5]) world limits are [0.5 5.5] and
  [0.5 4.5], and a fitted affine warps a bright pixel
  onto its match. Builtin count is now 2,351.

- Watershed segmentation and binary morphology added:
  `watershed` (Meyer priority flood from the regional
  minima, ridge pixels labelled 0, conn 4/8 or a
  connectivity matrix), `imimposemin` (markers set to
  -Inf, every other pixel raised to its lowest spill
  height to a marker), `bwboundaries` (object boundaries
  first, then hole boundaries, with label matrix, object
  count and sparse parent-child adjacency), `bwarea`
  (documented 2-by-2 pattern weights 0, 1/4, 1/2, 3/4,
  7/8, 1), `bwskel` (Zhang-Suen thinning preserving
  original endpoints, `MinBranchLength` pruning),
  `bwdistgeodesic` (Dijkstra inside the foreground,
  quasi-euclidean/cityblock/chessboard, seed coordinates
  or seed image), `bwlookup` / `makelut` / `applylut`
  (16- and 512-entry neighbourhood tables, column-major
  indexing), `conndef` (minimal/maximal connectivity
  matrices), `offsetstrel` (offset matrix or ball;
  `imdilate`/`imerode`/`imopen`/`imclose` honour the
  offsets) and `bwfill` (legacy `imfill`). All twelve
  were previously undefined. Witnesses are hand-computed
  from the documented definitions: watershed of
  [0 1 2 1 0] is [1 1 0 2 2], bwarea of a diagonal pair
  is 2.25, a cityblock geodesic detour around a wall is
  12, makelut of sum>=2 over 2-by-2 is the documented
  table, and offsetstrel('ball',1,2) has centre height
  2. Builtin count is now 2,336.

- Block processing added: `padarray` (numeric value or
  circular/replicate/symmetric, pre/post/both), `im2col` /
  `col2im` (distinct blocks zero-padded to a block multiple
  with exact round trip, sliding neighbourhoods with
  averaged overlap), `blockproc` (struct with data,
  blockSize, border, location and imageSize; BorderSize,
  PadPartialBlocks, PadMethod, TrimBorder), `nlfilter`
  (zero-padded neighbourhood handle), `colfilt` (handle
  applied to the whole column matrix, sliding or distinct)
  and `bestblk` (fewest near-equal blocks under a maximum).
  All seven were previously undefined. Witnesses are
  hand-computed from the documented definitions:
  padarray([1 2;3 4],[1 1]) frames with zeros, the 2-by-2
  block means of reshape(1:16,4,4) are 3.5/11.5/5.5/13.5,
  nlfilter sum over ones(3) is 4,6,4 / 6,9,6 / 4,6,4, and
  bestblk([100 100],50) is [50 50]. Builtin count is now
  2,324.

- Colour-space conversion, multilevel thresholding and
  quantization added: `rgb2lab` / `lab2rgb` (CIELAB, D65
  default, `WhitePoint` name or vector with Bradford
  adaptation), `rgb2xyz` / `xyz2rgb`, `rgb2ntsc` /
  `ntsc2rgb` (YIQ), `rgb2ind` (exact palette when the
  colour count allows, uniform quantization otherwise,
  Floyd-Steinberg dithering by default), `whitepoint`
  (icc/d50 default, d65, a, c, d55, d75), `im2uint16` /
  `im2int16` / `im2single` / `im2logical`, `multithresh`
  (multilevel Otsu by exact dynamic programming, one
  threshold agreeing with `graythresh`) and `imquantize`
  (labels and optional values). All fourteen were
  previously undefined. Witnesses are hand-computed from
  the documented definitions: whitepoint('d65') is
  [0.9504 1 1.0888], rgb2lab of white is [100 0 0],
  rgb2ntsc of pure red has Y = 0.299, im2uint16(0.5) is
  32768, and multithresh of three equiprobable levels
  thresholds midway between them. Builtin count is now
  2,317.

- Image geometry, noise and local filters added: `imcrop`
  (pixel-centre rect, so an integer rect returns height+1 by
  width+1 pixels), `imtranslate` (bilinear or nearest,
  `FillValues`, `OutputView` same/full), `imnoise`
  (gaussian, salt & pepper, speckle and poisson from the
  rng stream, reproducible under `rng(seed)`), `wiener2`
  (adaptive Wiener filter with noise-power estimate as
  second output), `entropy` (bits over the 256-bin
  histogram), `stdfilt` / `rangefilt` (local standard
  deviation and range, symmetric padding), `imboxfilt`
  (box mean with replicate/symmetric/circular/numeric
  padding), `im2gray`, `gray2ind` / `ind2gray` and
  `label2rgb` (label matrix to RGB with named or matrix
  colormap and background colour). All twelve were
  previously undefined. Witnesses are hand-computed from
  the documented definitions: imtranslate by [1 0] shifts
  right with zero fill, imnoise at zero variance or density
  is the identity, entropy of a half-black half-white image
  is exactly 1 bit, im2gray of pure red is 0.2989. Builtin
  count is now 2,303.

- Image arithmetic and threshold limits added: `imadd`,
  `imsubtract`, `immultiply`, `imdivide` (division by zero
  yields 0), `imabsdiff`, `imlincomb` (weighted combination
  with optional constant), `imcomplement`, `im2bw`
  (threshold strictly above the level, default 0.5, colour
  converted to gray first), `stretchlim` (contrast-stretch
  limits saturating the tol tail fraction, default 1% each)
  and `bwareafilt` (objects by inclusive area range or
  largest/smallest count). Double images are not truncated
  and two logical images saturate back to logical. All ten
  were previously undefined. Witnesses are hand-computed
  from the documented definitions: imadd([0.2 0.9], 0.3) =
  [0.5 1.2], imcomplement of 0.25 is 0.75, im2bw([0.4 0.6])
  = [false true], stretchlim with zero tolerance returns
  [min; max]. Builtin count is now 2,291.

- Binary-image analysis and morphological reconstruction
  added: `bwdist` (euclidean, cityblock, chessboard and
  quasi-euclidean distance to the nearest nonzero pixel,
  with the nearest-pixel linear index as second output),
  `bweuler` (objects minus holes, complementary connectivity
  for holes), `bwlabeln` (2-D 4/8 and 3-D 6/18/26 labelling),
  `bwconvhull` (`objects` per component or `union`),
  `bwpropfilt` (`Area`, `Extent` and `EquivalentDiameter`,
  by inclusive range or largest/smallest count), `bwselect`
  (objects under given points), `labelmatrix` (from a
  `bwconncomp` struct), `imreconstruct` (reconstruction by
  dilation, marker flooding under the mask), `imhmax` /
  `imhmin` (suppress maxima/minima of height/depth at most
  h) and `imextendedmax` / `imextendedmin`. All twelve were
  previously undefined. Witnesses are hand-computed from the
  documented definitions: one centre pixel in a 5x5 frame is
  sqrt(8) from a corner, a ring has Euler number 0, the
  convex hull of the triangle (1,1), (1,3), (3,1) contains
  (2,2) on its hypotenuse but not (3,3), reconstruction from
  a marker inside one of two objects recovers exactly that
  object, and a peak of height 1 beside a peak of height 3
  is suppressed with h = 1.5 but kept with h = 0.5. Builtin
  count is now 2,281.

- Morphological image operations added: `strel` (disk,
  diamond, octagon, square, rectangle, line, pair and
  arbitrary neighborhoods, returned as a struct with a
  logical `Neighborhood` field) with `getnhood`, `imerode` /
  `imdilate` (erosion pads with +Inf, dilation with -Inf, so
  border objects are not eaten by the frame; a bare logical
  neighborhood matrix is also accepted), `imopen` /
  `imclose`, `imtophat` / `imbothat`, `imfill` (binary holes
  and locations, grayscale holes by lowest spill height to
  the border), `imclearborder`, `bwperim`, `bwareaopen` and
  `imregionalmax` / `imregionalmin`. All fourteen were
  previously undefined. Witnesses are hand-computed from the
  documented definitions: dilating one pixel by a radius-1
  diamond gives the 3x3 cross, eroding a 3x3 block by a 3x3
  square leaves its centre, opening removes a one-pixel spur
  but keeps the block, and `bwperim` of a solid 3x3 block is
  its 8 border pixels. Builtin count is now 2,269.

- Colour-space conversion and thresholding added:
  `rgb2gray` (0.2989/0.5870/0.1140 weights, image and
  colormap forms), `rgb2hsv` / `hsv2rgb`, `rgb2ycbcr` /
  `ycbcr2rgb` (studio-swing limited range, exact round
  trip), `ind2rgb`, `mat2gray`, `im2double`, `im2uint8`
  (0..255 scaling; values return as double, Taraz has no
  integer image classes), `graythresh` (Otsu on a 256-bin
  histogram with effectiveness metric), `imbinarize`
  (Otsu or fixed threshold, colour input converted first),
  `immse` and `psnr` (with `peakval` and SNR second
  output). All thirteen were previously undefined.
  Witnesses are the MathWorks documented formulas:
  `rgb2hsv([1 0 0])` = `[0 1 1]`, `rgb2ycbcr([1 0 0])` =
  `[(16+65.481) (128-0.168736*224) 240]/255`, Otsu on a
  half-black/half-white image has effectiveness 1, and
  `psnr` at a constant 0.1 offset is exactly 20 dB.
  Builtin count is now 2,255.

- Cepstrum and Walsh/DCT transforms added: `cceps` (complex
  cepstrum of real data with the circular delay `nd` that
  removes the linear phase trend, optional zero-padding and
  the factorization cepstrum as third output), `icceps`
  (inverse with the same `nd`), `rceps` (real cepstrum per
  column with the minimum-phase reconstruction), `dct2` /
  `idct2` (2-D DCT with pad/truncate sizes), `dctmtx`
  (orthonormal DCT matrix) and `fwht` / `ifwht`
  (Walsh-Hadamard transform, `(1/N)*W*x` in sequency order,
  with `'dyadic'` and `'hadamard'` orderings). All eight
  were previously undefined. Witnesses are the MathWorks
  documented examples: `cceps(1:10)` gives `nd = 1` and
  `xhat(1) = 2.2428`, `icceps(xhat, 2)` =
  `[2 3 4 5 6 7 8 9 10 1]`, `rceps([4 1 5])` starts
  `1.6225`, and `fwht([19 -1 11 -9 -7 13 -15 5])` =
  `[2 3 0 4 0 0 10 0]`.
  Builtin count is now 2,242.

- Linear-prediction conversions added: `ac2poly` and `ac2rc`
  (autocorrelation sequence to prediction polynomial and to
  reflection coefficients, matrix columns as channels),
  `poly2rc` / `rc2poly` and `poly2ac` / `rc2ac` (Levinson
  recursion both ways, with `efinal`/`r0` carried through
  `efinal = r0*prod(1-|k|^2)`), `rc2lar` / `lar2rc`
  (`lar = log((1-k)/(1+k))`), `rc2is` / `is2rc`
  (`is = (2/pi)*asin(k)`) and `poly2lsf` / `lsf2poly`
  (line spectral frequencies in (0, pi) from the P/Q root
  pairs). All twelve were previously undefined. Witnesses
  are the MathWorks documented examples: `ac2poly` of
  `[5 -1.545 -3.9547 3.9331 1.4681 -4.75]` gives
  `efinal = 0.1791`, `lsf2poly([0.7842 1.5605 1.8776
  1.8984 2.3593])` gives `a(2) = 0.6148`, and
  `poly2lsf([1 0 0]) = [pi/3; 2*pi/3]`.
  Builtin count is now 2,234.

- Signal alignment and similarity added: `finddelay`
  (cross-correlation lag over -maxlag..maxlag, positive when
  y is delayed, column-wise for matrices), `alignsignals`
  (delays the earlier signal by prepending zeros, optional
  `'truncate'`), `dtw` (euclidean/absolute/squared/symmkl
  metrics, optional maxsamp band, warping path outputs),
  `edr` (edit distance with match tolerance) and
  `findsignal` (squared distance by default, `Metric`,
  `MaxNumSegments`, `MaxDistance`, `TimeAlignment`
  fixed/dtw/edr with `EDRTolerance`, local `Normalization`
  center/power/zscore). All five were previously undefined.
  Witnesses: `finddelay([1 2 3], [0 0 1 2 3]) = 2`,
  `dtw([1 2 3], [1 2 2 3]) = 0` on path ix [1 2 2 3],
  `edr([1 2 3], [1 3], 0.5) = 1`, and `findsignal` locates
  `[2 3]` inside `[0 1 2 3 2 1]` at samples 3..4.
  Builtin count is now 2,222.

- Digital filter analysis added: `filtord` (larger of the
  highest nonzero numerator and denominator powers; sos form
  sums section orders), `filternorm` (exact 2-norm from the
  discrete Lyapunov gramian, infinity-norm as peak
  frequency-response gain with golden-section refinement),
  `isfir`, `isminphase` and `ismaxphase` (poles inside and
  zeros strictly inside or outside the unit circle, zeros at
  the origin and infinity counted from the effective degrees,
  optional tolerance defaulting to eps^(2/3)), `isallpass`
  (numerator and denominator autocorrelation equality, so a
  pure delay qualifies), `islinphase` and `firtype` (types
  1-4). All eight were previously undefined. Witnesses:
  `[3 1]/[1 0.5]` is minimum phase, `[1 -2]` maximum phase,
  `[1 -2.5 1]` neither, `filternorm([3 4], 1) = 5`,
  `filternorm(1, [1 -0.5]) = 2/sqrt(3)` with infinity-norm 2.
  Builtin count is now 2,217.

- Bilevel pulse measurements added: `statelevels` (histogram
  method, 100 bins by default, `'mode'`/`'mean'`, optional
  bounds, histogram and bin-centre outputs), `midcross`,
  `risetime`, `falltime` and `slewrate` (10%-90% reference
  levels by default, `PercentReferenceLevels`, `StateLevels`
  and `Tolerance` name-values, sample-rate and time-vector
  forms), and `pulsewidth`, `pulseperiod`, `pulsesep` and
  `dutycycle` (mid-reference instants, `Polarity` positive or
  negative). A transition must cross both state tolerance
  boundaries, so a partial excursion is not counted, and
  reference instants are linearly interpolated. All nine were
  previously undefined. Witnesses are hand-computed on a
  trapezoidal 0-to-5 wave: mid-crossings at 4.5/11.5/18.5/25.5,
  width 7, period 14, separation 7, duty 1/2, rise and fall
  times 4, slew rates +1 and -1. Builtin count is now 2,209.

- Distortion measurements added: `snr` (including the
  two-signal `snr(x, y)` form), `thd`, `sinad`, `sfdr` (with
  minimum spur distance) and `toi`, each with signal, `'psd'`
  and `'power'` forms per the MathWorks algorithms (modified
  periodogram, Kaiser window beta = 38, fundamental as the
  largest nonzero component with central-moment frequency,
  harmonics at integer multiples, DC excluded, noise level
  from the median of the noise-only regions), plus `enbw`
  (equivalent noise bandwidth, normalised or in Hz). All six
  were previously undefined. Witnesses: the MathWorks `thd`
  example reproduces -45.0515 dBc (n = 3) and -44.8396 dBc
  (default), the `sfdr` spur of amplitude 3.16e-4 beside a
  unit carrier measures 70 dB at twice the carrier frequency,
  two unit tones with 0.01 intermodulation products give
  OIP3 = 16.9897 dB, and enbw([1 2 1]) = 1.125 bins exactly.
  Builtin count is now 2,200.

- Signal measurements added: `rssq`, `rms`, `peak2peak` and
  `peak2rms` reductions (dim/`'all'`/`'omitnan'`), and the
  spectral measurements `bandpower` (mean-square, Hamming
  periodogram band form, and `'psd'` form with multiple
  ranges), `obw` (occupied bandwidth, percent and
  `[bw,flo,fhi,power]`), `powerbw` (3-dB bandwidth, `r`
  form), `meanfreq` and `medfreq`, each with signal, PSD and
  power-spectrum (`rbw`) forms per the MathWorks algorithms
  (rectangular periodogram of length(x); no Fs means
  rad/sample). All nine were previously undefined.
  Witnesses: rssq([3 4]) = 5; for PSD [0 1 2 1 0] on f = 0:4,
  mean frequency 2, median frequency 1.5, bandpower 4 and
  50% occupied bandwidth [1, 2]. Builtin count is now 2,194.

- Parametric AR spectral estimation added: `aryule`
  (Yule-Walker), `arburg` (Burg forward-backward lattice,
  reflection coefficients inside the unit circle so the model
  is stable by construction), `arcov` (forward least-squares
  covariance) and `armcov` (modified covariance), with their
  PSD forms `pburg`/`pcov`/`pmcov` completing the family
  `pyulear` began. All seven were previously undefined.
  Witnesses: for x(n) = 0.5^n the Yule-Walker and covariance
  order-1 models are exactly [1 -0.5] while Burg and modified
  covariance give exactly [1 -0.8]; for a pure sinusoid the
  covariance models are exactly [1 -2cos(w) 1]. Builtin count
  is now 2,185.

- Equiripple FIR design and remaining design helpers added:
  `firpm` (Parks-McClellan minimax, solved as the weighted
  Chebyshev problem by linear programming on a dense grid, so
  sloped desired amplitudes and `hilbert`/`differentiator`
  forms work), `firpmord` and `kaiserord` (order searched /
  raised until the returned design meets the stated band
  deviations; `fs` and `cell` forms), `fir2`
  (frequency-sampling design with grid/ramp/window options),
  `chebwin` (Dolph-Chebyshev window, also through `window`)
  and `mag2db`/`db2mag`/`pow2db`/`db2pow`. All nine were
  previously undefined, so the standard firpmord-to-firpm
  script died at the first call. Builtin count is now 2,178.

- Second-order sections and remaining classical design forms
  added: `zp2sos`/`tf2sos`/`sos2tf`/`sos2zp` (gain kept
  separate, leading-zero delay kept in section numerators),
  `zp2ss`/`sos2ss`/`ss2sos`, `cheb2ord`, `besself` (analog
  Bessel, besselap group-delay normalisation) and `firls`
  (weighted least-squares FIR, with `hilbert`/`differentiator`
  antisymmetric forms). All ten were previously undefined, so
  a script converting a design to sections for the existing
  `sosfilt` died at the first call. Builtin count is now 2,169.

- Documented MATLAB filter analysis and conversion family added:
  `grpdelay`, `phasez`, `impz`, `stepz`, `freqs`, `tf2zp`,
  `zp2tf`, `tf2ss`, `ss2tf`, `bilinear` (coefficient and
  zero-pole-gain forms, with `fp` prewarping), `residuez` (with
  its inverse) and `cheby2` (inverse Chebyshev, `-Rs` dB exactly
  at the stopband edge). All twelve were previously undefined.
  Builtin count is now 2,159.

- Documented MATLAB window family added: `bartlett` (zero
  endpoints) and `triang` (nonzero endpoints), `rectwin`,
  `gausswin` (alpha, default 2.5), `tukeywin` (r, default 0.5;
  r=0 rectangular, r=1 Hann), `kaiser` (beta, default 0.5),
  `bohmanwin`, `flattopwin`, `nuttallwin`, `blackmanharris`,
  `barthannwin`, and the `window(@fun, n[, arg])` dispatcher.
  All twelve were previously undefined. Builtin count is now
  2,147.

- Resampling/multivariate tools added: `bootci` (BCa, percentile
  and corrected-percentile bootstrap intervals), `jackknife`
  (leave-one-out), `mahal` (squared Mahalanobis distance),
  `manova1` (one-way MANOVA with sequential Wilks p-values),
  `kmedoids` (PAM), `cmdscale` (classical MDS), `procrustes`
  (similarity alignment) and `clusterdata` (agglomerative
  clustering by cutoff/maxclust). All eight were previously
  undefined. Builtin count is now 2,135.

- Documented group/descriptive tools added: `ztest` (known-sigma
  mean test), `lbqtest` (Ljung-Box residual autocorrelation with
  `Lags`/`DOF`), `tabulate` (frequency table), `grp2idx`,
  `dummyvar` (one-hot blocks per grouping variable), `grpstats`
  (mean/sem/std/var/min/max/range/median/numel, `gname`, function
  handles) and `ecdf` (cdf/survivor/cumulative hazard, Greenwood
  bounds, Kaplan-Meier censoring). All seven were previously
  undefined. Builtin count is now 2,127.

- Documented hypothesis tests added: `vartest` / `vartest2` /
  `vartestn` (chi-square, F and Levene-family variance tests),
  `signtest` (exact binomial) and `runstest` (Wald-Wolfowitz
  runs), `lillietest` (Lilliefors table, not Kolmogorov),
  `friedman` (blocked ranks) and `fishertest` (exact 2x2 with
  conditional odds-ratio interval). All eight were previously
  undefined. Builtin count is now 2,120.

- Remaining discrete distributions and `frnd` added: `nbinpdf` /
  `nbincdf` / `nbininv` / `nbinrnd` (failures before r successes;
  r=1 is the geometric), `unidpdf` / `unidcdf` / `unidinv` /
  `unidrnd` (1/N on the integers 1..N), `mnpdf` / `mnrnd`
  (multinomial counts; rows sum to n), and `frnd` beside the
  existing `fpdf` / `fcdf` / `finv`. All eleven were previously
  undefined. Builtin count is now 2,112.

- Noncentral distributions added: `nctpdf` / `nctcdf` / `nctinv` /
  `nctrnd`, `ncfpdf` / `ncfcdf` / `ncfinv` / `ncfrnd`, and
  `ncx2pdf` / `ncx2cdf` / `ncx2inv` / `ncx2rnd` -- the
  power-analysis family; zero noncentrality collapses each onto
  its central form and T^2 for a noncentral t is a noncentral F.
  All twelve were previously undefined. Builtin count is now
  2,101.

- Rayleigh and extreme-value distributions added: `raylpdf` /
  `raylcdf` / `raylinv` / `raylrnd` / `raylfit` (closed-form fit
  with the exact chi-square pivot), `evpdf` / `evcdf` / `evinv` /
  `evrnd` / `evfit` (Gumbel-for-minima form), `gevpdf` / `gevcdf`
  / `gevinv` / `gevrnd` (k=0 is the Gumbel-for-maxima mirror;
  support ends at mu-sigma/k), and `gppdf` / `gpcdf` / `gpinv` /
  `gprnd` / `gpfit` (excess over a threshold, k=0 exponential).
  All nineteen were previously undefined. Builtin count is now
  2,089.

- Distribution fitting added: `normfit` / `lognfit` (sample
  mean and n-1 standard deviation, t and chi-square intervals,
  right censoring and frequency weights), `expfit` and
  `poissfit` (exact chi-square pivots), `unifit` (min/max with
  the exact range pivot), `gamfit` / `betafit` (MLE with
  asymptotic observed-information intervals), `binofit`
  (Clopper-Pearson interval), and `mle` (named distributions
  including Rayleigh, or a user `'pdf'` / `'nloglf'` from a
  `'start'` point, with censoring, frequency and bounds). All
  nine were previously undefined. Builtin count is now 2,070.

- Cosine / chirp-Z / Goertzel transforms, sample correlation
  and N-D convolution added: `dct` / `idct` (unitary, Types
  1-4, `n` pad/truncate, `dim`), `goertzel` (DFT at 1-based
  indices), `czt` (Z-transform at `a*w.^(-k)`, defaults give
  the DFT), `autocorr` (Box-Jenkins ACF scaled by `var(y,1)`,
  `NumLags` / `NumMA` / `NumSTD` bounds), `parcorr` (OLS AR
  fits, `'yw'` Durbin-Levinson option), `crosscorr` (peak at
  the lag by which the first series trails the second),
  `convn` (N-D convolution, `full` / `same` / `valid` with the
  `conv` crop convention), and `cconv` (modulo-n circular
  convolution). All nine were previously undefined. Builtin
  count is now 2,061.

- Waveform generation, sample-rate change and zero-phase
  filtering added: `chirp` (linear / quadratic / logarithmic
  sweep, phase offset in degrees), `square` (duty cycle) and
  `sawtooth` (rise width), both with period 2*pi, `gauspuls`
  (in-phase / quadrature / envelope outputs and the `'cutoff'`
  time), `rectpuls` and `tripuls` (skewed peak), `pulstran`
  (named, handle or sampled pulse trains with delayed scaled
  copies), `upsample` / `downsample` (phase offset, per
  column), `resample` (p/q rate change behind a Kaiser-windowed
  anti-aliasing FIR, `n` and `beta`), `filtfilt` (forward and
  backward filtering, Gustafsson initial conditions, so phase
  cancels and DC passes), and `filter2` (2-D correlation,
  `same` / `full` / `valid`). All twelve were previously
  undefined. Builtin count is now 2,052.

- Detrending and signal smoothing added: `detrend`
  (polynomial degree, breakpoints with continuous or
  discontinuous piecewise trend, `SamplePoints`, `omitnan`),
  `ischange` (mean / variance / linear abrupt changes by
  exact penalised segmentation, segment mean/variance or
  slope/intercept in `S1`/`S2`, `Threshold` /
  `MaxNumChanges` / `SamplePoints`), `hampel` (scaled-MAD
  outlier replacement with logical, median and sigma
  outputs), `medfilt1` (zero-padded sliding median, even
  order window, `truncate` / `omitnan`), and `sgolay` /
  `sgolayfilt` (weighted Savitzky-Golay design with
  derivative filters, and filtering whose fitted-order
  polynomial passes unchanged). All six were previously
  undefined. Builtin count is now 2,040.

- Peak finding and local extrema added: `findpeaks`
  (`[pks, locs, w, p]`, location vector or sample rate,
  `MinPeakHeight` / `MinPeakDistance` (tallest first) /
  `MinPeakProminence` / `MinPeakWidth` / `MaxPeakWidth` /
  `Threshold` / `NPeaks` / `SortStr` / `WidthReference`;
  flat peaks return their lowest index, non-`Inf` endpoints
  are excluded, width is at half prominence) and
  `islocalmax` / `islocalmin` / `islocalextrema` (dimension,
  `FlatSelection`, `MinProminence`, `MinSeparation`,
  `MaxNumExtrema`, `SamplePoints`, `ProminenceWindow`, and
  the prominence second output). All four were previously
  undefined. Builtin count is now 2,034.

- Angle wrapping, rational approximation and frequency/DFT
  spacing added: `wrapToPi` / `wrapTo2Pi` / `wrapTo180` /
  `wrapTo360` (closed intervals; 0 maps to 0 and 2*pi to 2*pi,
  positive odd multiples of pi to pi and negative to -pi),
  `rat` (nearest-integer continued fraction, default tolerance
  `1e-6*norm(X(:),1)`, `[N, D]` form) and `rats` (13-character
  rational field), `freqspace` (1-D, `'whole'`, documented
  odd/even 2-D vectors and `'meshgrid'`) and `dftmtx`
  (`dftmtx(n)*x'` equals `fft(x')`). All eight were previously
  undefined. Documented examples reproduce exactly:
  `wrapTo180(-220)` is 140, `rat(pi)` is
  `'3 + 1/(7 + 1/(16))'` = 355/113, `rat(pi, 1e-7)` adds the
  -294 term for 104348/33215, and `format rat` now shows pi
  as 355/113. Builtin count is now 2,030.

- Classic test matrices and legacy histogram counts added:
  `hilb` (`1/(i+j-1)`), `invhilb` (exact integer inverse from
  the closed-form binomial product), `rosser` (symmetric 8x8,
  eigenvalue cluster at 1000 and 1020), `wilkinson`
  (tridiagonal, diagonal 10..0..10 at n = 21), `peaks`
  (MathWorks' published surface formula, `[X, Y, Z]` form),
  `hist` (equal bins over [min, max] or explicit centers with
  open-ended outer bins, matrix counted column by column) and
  `histc` (`[edges(k), edges(k+1))` bins, last bin counts
  equality with the final edge only, `bin` 0 outside). All
  seven were previously undefined. `invhilb(3)` reproduces the
  exact integer inverse `[9 -36 30; -36 192 -180; 30 -180 180]`.
  Builtin count is now 2,022.

- Classic descriptive statistics added: `range` (max-min),
  `mad` (flag 0 mean / flag 1 median absolute deviation),
  `geomean` (`exp(mean(log(x)))`, extreme scale and negative
  pairs exact), `harmmean` (long-double reciprocal sum),
  `trimmean` (k = n*(percent/100)/2 trimmed per end, `'round'`
  default / `'floor'` / `'weighted'`), `zscore`
  (`[Z, mu, sigma]`, sample/population flag, constant data
  gives Z = 0) and `moment` (central moment, scaled
  deviations). All seven were previously undefined, so a real
  MATLAB statistics script died at the first call. The
  documented location example `x = [ones(1,6) 100]` reproduces
  exactly (geomean 1.9307, harmmean 1.1647, trimmean(x,25) 1).
  Builtin count is now 2,015.

- Outlier cleaning and smoothing added: `isoutlier` (default
  three scaled MAD from the median, plus `'mean'`, `'quartiles'`,
  `'percentiles'`, `'grubbs'`, `'gesd'` and moving-window
  `'movmedian'`/`'movmean'`, with `[TF, L, U, C]` thresholds),
  `filloutliers` (scalar/`'center'`/`'clip'`/`'previous'`/
  `'next'`/`'nearest'`/interpolation fills, `OutlierLocations`,
  table variables), `rmoutliers` (vector elements or matrix/table
  rows), `smoothdata` (`'movmean'`/`'movmedian'`/`'gaussian'`
  with sigma a fifth of the window, `'lowess'`/`'loess'` and
  robust forms, `'sgolay'` with `Degree`, `SamplePoints`,
  heuristic default window returned as `winsize`), `rescale`
  (clip to `InputMin`/`InputMax`, map to `[l, u]`, per-column
  bounds) and `standardizeMissing` (sentinels to NaN/`<missing>`/
  NaT). All six were previously undefined, so a real MATLAB
  data-cleaning script died at the first call. MathWorks'
  documented `isoutlier`/`filloutliers`/`rescale`/
  `standardizeMissing` examples reproduce exactly (the `magic(3)`
  column example via `min(A, [], 1)`, since plain `min(A)` is
  Taraz's documented D02 global-extremum deviation). Builtin
  count is now 2,008.

- k-extremes and tolerance sets added: `mink`/`maxk` (k smallest/
  largest along the first nonsingleton dimension or a given `dim`,
  indices, complex `ComparisonMethod`, NaN omitted unless k reaches
  past the non-NaN elements), `topkrows` (descending rows with
  later columns breaking ties, per-column direction, table
  variables by name, missing values last, all rows when k exceeds
  the row count), `uniquetol` (tolerance scaled by data magnitude,
  `lowest`/`highest`, `ByRows`, `DataScale` with `Inf` ignoring a
  column, `OutputAllIndices`, `PreserveRange`) and `ismembertol`
  (same scaling, `ByRows`, `OutputAllIndices`, nearest-match
  `LocB`). All five were previously undefined, so a real MATLAB
  script taking the k smallest/largest values, the top rows of a
  data set, or matching floating-point values within a tolerance
  died at the first call. MathWorks' documented `uniquetol`
  examples reproduce exactly. Builtin count is now 2,002.

- Classic char/string forms added: `strfind` (overlapping hits,
  cell array for cellstr/string input), `strrep`, `strncmp`/
  `strncmpi`, `strtok` (token/remainder chaining), `deblank`,
  `blanks`, `int2str`, `mat2str` (precision and `'class'`,
  `eval(mat2str(A))` round trip), `str2num` (whitelisted numeric
  expression in a clean workspace, `[]` on failure -- a deliberate
  narrowing of MATLAB's eval-based form), `hex2num`/`num2hex`
  (IEEE 754 bit-exact, `hex2num('400921fb54442d18')` is pi),
  `sscanf` (format recycling, `sizeA` column-major fill, `%*`
  suppression, field widths, count/errmsg/nextindex), `strsplit`
  (delimiter collapsing, `CollapseDelimiters`), `strjoin` and
  `iscellstr`. All 16 were previously undefined, so a real MATLAB
  script searching or replacing text, tokenising a line or parsing
  formatted text died at the first call. Builtin count is now
  1,997.

- Indexing / apply-to-array forms added: `sub2ind`/`ind2sub`
  (column-major linear indices, scalar subscript expansion, last
  `ind2sub` output combining remaining dimensions), `shiftdim`
  (positive/negative shifts and the leading-singleton form with
  shift count), `flipdim`, `bsxfun` (singleton expansion, scalar
  output required), `arrayfun` (same-size inputs, `UniformOutput`
  and `ErrorHandler`, multiple outputs), `mat2cell` and `pagefun`
  (page-wise application with page-dimension expansion), `colon`,
  and the operator functions themselves (`plus`, `minus`,
  `uminus`, `uplus`, `times`, `rdivide`, `ldivide`, `mtimes`,
  `mpower`, `power`, `eq`/`ne`/`lt`/`le`/`gt`/`ge`, `transpose`,
  `ctranspose`) delegating to the operator evaluator so
  `plus(A, B)` and `A + B` cannot disagree. All 27 were
  previously undefined, which is why `bsxfun(@plus, ...)` and
  `pagefun(@mtimes, ...)` could never run. Builtin count is now
  1,981.

- Elementary-math forms added: degree trigonometry
  (`sind`/`cosd`/`tand` exact at the special angles, reciprocal
  and inverse degree forms, `atan2d`), reciprocal
  trig/hyperbolic functions and their inverses (`sec`..`acot`,
  `coth`/`sech`/`csch`, `asinh`/`acosh`/`atanh` and reciprocals),
  `expm1`/`log1p`/`nthroot`/`realpow`/`reallog`/`realsqrt`,
  `deg2rad`/`rad2deg` and `cart2pol`/`pol2cart`/`cart2sph`/
  `sph2cart`, the discrete family (`factorial`, `nchoosek`
  scalar and combinations, `perms` in MATLAB order, `primes`,
  `isprime`, `factor`), and the special functions `gamma`/
  `gammaln`/`beta`/`betaln`/`erf`/`erfc`/`erfinv`/`erfcinv`/`psi`.
  All 55 were previously undefined. Builtin count is now 1,954.

- Core array forms added: `accumarray` (vector/matrix/cell
  subscripts, scalar `val`, `sz`, `fun` handle including cell
  output, `fillval` with the `@min`/`@max` NaN empty-bin rule,
  sparse output), `repelem` (vector and per-dimension counts,
  char/cell), `circshift` (scalar `K` on the first nonsingleton
  dimension, vector `K`, `dim`), `blkdiag` and `kron` (sparse
  stays sparse), `issorted`/`issortedrows` (directions,
  `MissingPlacement`, `ComparisonMethod`, negative key columns)
  and `bounds` (`dim`/`vecdim`/`'all'`, NaN flag). All were
  previously undefined. Builtin count is now 1,899.

- Moving-window and cumulative-extreme forms added: `movmean`,
  `movsum`, `movprod`, `movmedian`, `movmin`, `movmax`, `movstd`,
  `movvar` and `movmad` (scalar or `[kb kf]` window, `dim`,
  `omitnan`/`includenan`, `'Endpoints'` shrink/discard/fill or a
  numeric fill, weight `w` for `movstd`/`movvar`), plus
  `cummin`/`cummax` with index output, `dim`, `'reverse'` and the
  NaN flag. All were previously undefined. Builtin count is now
  1,891.

- `schur`/`hess` two-output order corrected to MATLAB
  (`[U, T] = schur(A)`, `[P, H] = hess(A)`; single output stays
  `T`/`H`), and the missing documented forms `orth`, `null`
  (including the rational `'r'` basis), `qz` (including `V`/`W`
  generalized eigenvectors) and `rcond` added. Builtin count is
  now 1,880.

- Documented elementary forms that were missing or rejected:
  `dot`/`cross` (with `dim`), `pow2`, the `[F, E] = log2(X)`
  dissection, the `[G, C, D] = gcd(A, B)` Bezout form, and
  complex `floor`/`ceil`/`fix` (real and imaginary parts
  independently). Builtin count is now 1,876.
- `taraz build file.m -o prog` compiles a script in the AOT numeric
  subset (real scalars and 2-D arrays, loops, user scalar functions,
  `disp`) to one native binary that needs no Python at run time.
  Outside the subset the build fails with the construct named and
  writes nothing; there is no silent fallback in a standalone
  binary. Measured 2026-12-22: a 10-million-iteration loop binary
  (16,056 bytes, libc/libm only) ran in 24.56 ms median against
  24,333.93 ms for the interpreter process, same output.
- Distribution renamed `taraz` -> `taraz-ie`: plain `taraz` on PyPI is
  an unrelated accounting engine (checked 2026-12-22). The installed
  command remains `taraz`.

## 2.0.0-alpha.1 — 2026-12-22

First alpha after the 1,000-phase development campaign.

- 1,873 builtins: MATLAB-like language (matrix-first, 1-based
  indexing, cell/struct/table/datetime/categorical/dictionary,
  classdef with handle/value classes, packages, arguments blocks)
  plus an Industrial Engineering / Operations Research toolbox
  (queueing, inventory, production planning, scheduling, quality
  control, reliability, simulation, optimization).
- External validation: all 58 NIST StRD reference datasets pass
  (9 univariate, 11 ANOVA, 11 linear regression, 27 nonlinear
  regression) against NIST certified values; worst nonlinear
  coefficient LRE 6.41. See `validation/nist_strd.py`.
- Packaging: wheel and sdist ship all 830 extension modules beside
  `mr.py`; a clean-venv install of each was verified to expose all
  1,873 builtins and run the `taraz` console command.
- Known differences from MATLAB are listed in `COMPAT-fa.md`, each
  pinned by a test probe.
