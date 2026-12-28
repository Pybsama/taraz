"""Plan-2 step 242 (Lane 2): hypothesis-test family
differential fuzz.  Inventory: ttest, ttest2, ztest,
vartest, vartest2, kstest, kstest2, chi2gof, ranksum,
signrank, anova1, jbtest and lillietest all exist in
mr.py -- nothing undefined, so this module registers no
new name (an ext module cannot override a core name; the
loader raises on a collision).  Every defect found is in
mr.py and catalogued below for the coordinator.

Witness: fuzz242_hypothesis.py, seeded differential fuzz
against SciPy (ttest_1samp/ttest_ind, norm, chi2/f cdf
and ppf, kstest exact, ks_2samp statistic, chisquare
bins, mannwhitneyu/wilcoxon with conditional-enumeration
exact references for tied ranks, f_oneway, jarque_bera)
and the documented MathWorks contract (pages read
2026-12-24): 1,846/1,844/1,847 cases on seeds
242242/2718/42 (5,537 total), 1,612 mismatches, every
one a defect class below.  Exact (0 mismatches): ttest
one-sample/paired/matrix (510+90), ttest2 equal/unequal
(510), ztest (330), vartest (330), vartest2 (330),
kstest all tails + 'CDF' table (315+105), ranksum exact
(190), signrank exact (209), anova1 matrix and numeric
group (84+84), jbtest statistic/critval/h (270),
lillietest norm/exp kstat via the core 'Distribution'
name, chi2gof default internal consistency (78), NaN
dropping except kstest/kstest2, constant-data and the
16-case error contract.  Definitional differences where
the documented behaviour wins over SciPy: exact
ranksum/signrank p by conditional enumeration over tied
ranks (SciPy exact ignores ties/zeros); jbtest and
lillietest p/critval are MATLAB table values, judged by
statistic exactness + h consistency, not chi2 sf.
Excluded as unverified: signrank all-zero differences,
jbtest/lillietest alpha outside the table range without
MCTol, kstest critval beyond h consistency.

Defect classes in mr.py (counts over the three seeds,
minimal repro, expected, actual):

1. chi2gof documented options and pooling
   (_chi2gof_builtin, mr.py:65416).  'CDF' (78/78),
   'Ctrs'/'Frequency'/'NParams' (78/78) and 'EMin'
   (78/78, via Edges+Expected+EMin) are rejected
   ("option unknown; options: Alpha, Edges, Expected,
   NBins").  Tail pooling absent: NBins with E<5 is not
   merged (14/78; n=30, NBins=8 keeps 8 bins df=5,
   documented EMin=5 pooling gives 6 bins df=3).
   'Expected' is silently rescaled to sum to n (60/60):
   chi2gof(1:10,'Edges',[-inf 5 inf],'Expected',[10 10])
   gives E=[5 5] chi2stat=0.4, documented E=[10 10]
   chi2stat=5.  'Edges' without 'Expected' uses
   equiprobable E (14/14) instead of the fitted-normal
   CDF at the edges: same call without Expected gives
   E=[5 5], documented E=[4.344 5.656].
2. anova1 documented forms (_anova1_builtin,
   mr.py:70178): displayopt rejected (81/81):
   anova1([1 2 3 4 5 6],[1 1 1 2 2 2],'off') and
   anova1(y,[],'off') error "one or two inputs";
   cellstr group rejected (81/81):
   anova1([1 2 3 4],{'a','a','b','b'}) dies in numeric
   conversion.  Matrix and numeric-group values exact.
3. lillietest option contract (_lillietest_builtin,
   mr.py:65832): documented name is 'Distr', core only
   accepts 'Distribution' (270/270 rejected); documented
   'ev' distribution missing (50/180 values class; core
   offers undocumented 'logn' instead); 'MCTol' missing.
   Repro: lillietest(1:8,'Distr','exp') errors;
   lillietest([1..8 20],'Distribution','ev') errors,
   documented kstat=0.14426.
4. kstest/kstest2 NaN and CDF cell: NaN rejected
   (3/3 + 3/3) though documented as missing-and-ignored:
   kstest([0.1 NaN 0.5]) and kstest2([1 NaN 3],[4 5 6])
   error "sample must be finite".  'CDF' cell form
   rejected (90/90): kstest(x,'CDF',{@normcdf,0,1})
   dies in numeric conversion; the [x F(x)] table form
   is exact.
5. vartest2 'Ratio' missing (120/120):
   vartest2([1 2 3 4],[1 3 5 7],'Ratio',2) rejected;
   documented fstat=(s1^2/s2^2)/2=0.125, p=0.12147
   two-sided.
6. kstest2 p-value method (330/360): core returns the
   exact p; documented p is asymptotic,
   lambda=(sqrt(n)+0.12+0.11/sqrt(n))*D with
   n=n1*n2/(n1+n2), two-sided series / one-sided
   exp(-2 lambda^2).  Repro: kstest2([1 2 3],[4 5 6])
   gives p=0.1 (exact), documented p=0.032622.
   Statistic D exact in all 360.  (Exact p is arguably
   better statistics; it is not the documented
   contract, and h flips near alpha.)
7. ranksum/signrank default method (52/55 + 43/43):
   core defaults to exact far beyond the documented
   thresholds (ranksum exact iff min(nx,ny)<10 and
   nx+ny<20; signrank exact iff n<=15).  Repro:
   ranksum(1:10,2:11) stats.method='exact' (documented
   'approximate'); signrank(1:20) method='exact'
   (documented 'approximate').  Exact p values
   themselves are correct.
8. ranksum/signrank one-sided approximate continuity
   correction (94/175 + 73/168): core applies the 0.5
   correction toward the mean for every tail; the
   documented/SciPy convention corrects by tail
   direction (right: W-mu-0.5, left: W-mu+0.5), so
   one-sided p is wrong whenever W lies opposite the
   tail.  Repro: signrank([-0.79 -0.19 0.95],'Tail',
   'right','method','approximate') gives p=0.5,
   documented p=0.605366; ranksum([1 2 3],[4 5 6 7],
   'Tail','right','method','approximate') gives
   p=0.974085, documented p=0.989222.  zval (toward-mean
   corrected) and two-sided p are exact.
"""


def register(H):
    return {}
