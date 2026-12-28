"""Plan-2 step 250 (Lane 2): signal family differential fuzz.

Inventory: periodogram/pwelch/detrend/isoutlier/filloutliers/
smoothdata exist in mr.py; cpsd/mscohere in
ext_phase304_cpsd_mscohere.py; hilbert/envelope in
ext_phase306_xcov_hilbert.py.  Nothing in the family is
undefined, so this module registers no new name (an ext
module cannot override a core or phase name; the loader
raises on a collision -- only ext_compat* may override).
Every defect below was catalogued for the coordinator
and closed the same run in ext_compat250.py; the fuzz
re-run after integration is 0/9,129 on all three seeds
(was 3,156).  This module stays as the catalogue.

Witness: fuzz250_scratch.py, seeded differential fuzz
against independent references (Welch/periodogram encoding
with periodic Hamming, datawrap folding, onesided doubling
and psd/power scales; scipy.signal.hilbert; polynomial
lstsq for detrend; moving-window and MathWorks
plotting-position quantile definitions for smoothdata/
isoutlier/filloutliers; Grubbs/GESD critical values) and
the documented MathWorks contract (envelope, hilbert,
cpsd, periodogram, pwelch, detrend pages read 2026-12-24):
9,129 cases on seeds 250250/2718/42 (3,043 each),
mismatches 1,057 / 1,034 / 1,065 = 3,156, every one a
defect class below.  Exact (0 mismatches): periodogram
basic 300 (default rect window, window vector, fs/no-fs,
'power' scale 1/sum(w)^2, complex two-sided, 'centered',
matrix columns), pwelch basic 414 (default Hamming
8-segment, scalar/vector window, noverlap, 'power',
'twosided', matrix), hilbert vector 180, detrend basic
630 (degrees 0-3, matrix columns, omitnan, SamplePoints),
detrend breakpoints degree>=1 continuous/discontinuous/
logical 360 of 450, smoothdata movmean/movmedian 1,080
(windows incl. [b f], omit/includenan), smoothdata forms
450 (dim, SamplePoints span, winsize, gaussian/lowess
forms run), smoothdata sgolay vs scipy savgol 270,
smoothdata lowess/loess polynomial reproduction 180,
isoutlier methods 720 (median/mean/quartiles/percentiles
with L/U/C, ThresholdFactor, matrix), isoutlier moving
180, isoutlier grubbs/gesd 180, filloutliers 990 (center/
clip/previous/next/nearest/linear with end extrapolation,
scalar fill, clip+mean outputs, spline/pchip/makima forms
run), error contract 39.  Excluded as unverified:
smoothdata gaussian sigma and lowess/loess numeric values
beyond polynomial reproduction, envelope rms/peak numeric
values (forms only), grubbs/gesd L/U/C, filloutliers
spline/pchip/makima numeric values, periodogram/pwelch
confidence-interval numeric values (form only).

Defect classes (counts over the three seeds, minimal
repro, expected, actual):

1. cpsd/mscohere Welch core is SciPy's, not MATLAB's
   (ext_phase304): signal.csd/coherence with window='hann'
   and SciPy's default detrend='constant' per segment.
   MATLAB: periodic Hamming window, no detrending (as
   core pwelch already does).  Explicit-argument cases:
   cpsd 180/180, mscohere 90/90.
   [p,f]=cpsd(ones(256,1),ones(256,1),64,32,128,100); p(1)
   gives 0 (segment means removed), expected 0.46961248
   = sum(hamming64)^2/(100*sum(hamming64.^2)), the same
   value pwelch(ones(256,1),64,32,128,100) correctly
   returns.  Scalar window is Hann where MATLAB says
   Hamming; a vector window still gets detrended.
2. cpsd/mscohere defaults and frequency units
   (ext_phase304): default nperseg=min(256,n) Hann,
   nfft=nperseg, fs=1 so f is cycles/sample in [0,0.5].
   MATLAB: Hamming segments for eight 50%-overlap
   segments, nfft=max(256,nextpow2(segment)), and without
   fs f is rad/sample in [0,pi] with density per
   rad/sample.  cpsd-default 180/180, mscohere-default
   90/90.  [p,f]=cpsd(ones(256,1),ones(256,1)) gives
   f(end)=0.5, expected pi; mscohere of ones gives
   c(1)=NaN (detrended segments have zero power),
   expected 1.
3. cpsd/mscohere documented forms rejected
   (ext_phase304): [] placeholders, 'onesided'/'twosided'/
   'centered' freqrange, matrix x/y (column-by-column),
   frequency-vector form cpsd(x,y,window,noverlap,f,fs),
   and mscohere freqrange/[] forms.  cpsd-forms 450/450,
   mscohere-forms 180/180.  cpsd(x,y,[],[],[],100) errors
   "window ..."; cpsd(x,y,64,32,128,100,'twosided')
   errors on the seventh input.
4. envelope is not the documented envelope
   (ext_phase306): returns |hilbert(x)| for a vector only.
   MATLAB removes the mean, returns
   [yupper,ylower] = mean +/- |hilbert(x-mean)|, operates
   columnwise on matrices, and accepts
   envelope(x,fl,'analytic'|'rms'|'peak') (fl alone means
   'analytic').  envelope-analytic 90/90 (mean not
   removed), envelope-forms 540/540.
   envelope([1;2;3;4]+10) gives
   [11.045 12.042 13.038 14.036], expected
   [14.303 13.618 13.618 14.303] (mean 12.5 plus
   |hilbert(x-12.5)|).  [up,lo]=envelope(x) errors
   "1 output"; envelope(x,40,'rms') errors.
5. hilbert documented forms rejected (ext_phase306):
   hilbert(x,n) n-point FFT (zero-pad/truncate), matrix
   input columnwise, and complex input (imaginary part
   ignored) all error.  hilbert-forms 270/270.
   hilbert([1;2;3;4],8) errors "one input", expected
   length-8 analytic signal starting 1-1.6213i;
   hilbert([1 2;3 4]) errors "vector", expected
   columnwise analytic signal.
6. periodogram/pwelch frequency-vector form rejected
   (mr.py _spectral_args): periodogram(x,window,f,fs),
   periodogram(x,window,w), pwelch(x,window,noverlap,f,fs)
   are documented two-sided estimates at the specified
   frequencies (Goertzel); all die with "expected scalar"
   because the vector is parsed as nfft.
   periodogram-fvec 180/180, pwelch-fvec 90/90.
   [p,f]=periodogram([1;2;3;4],[],[0 1],4) errors.
7. periodogram/pwelch nfft shorter than the segment
   truncates instead of wrapping (mr.py
   _segment_spectra): MATLAB wraps the windowed segment
   modulo nfft and sums (datawrap).  periodogram-wrap
   330/330, pwelch-wrap 126/126.
   [p,f]=periodogram([1;2;3;4;5;6;7;8],[],4,8) gives
   p=[3.125 0.5 0.125], expected [20.25 1 0.5] (folded
   signal [6;8;10;12], rect window, fs=8).
8. periodogram 'reassigned' and confidence intervals
   absent (mr.py): periodogram(x,[],256,fs,'reassigned')
   errors "unknown option" (90/90);
   [pxx,f,pxxc]=periodogram(...) and
   [pxx,f,pxxc]=pwelch(...) error "2 outputs"
   (90/90 each).
9. detrend degree 0 with breakpoints fits a ramp
   (mr.py _ds48_detrend): the continuous hinge uses
   max(degree,1), so detrend(x,0,bp) removes a continuous
   piecewise-linear trend.  A continuous piecewise
   constant trend is a single constant; bp is then
   irrelevant.  detrend-bp 90/450 (the degree-0 third).
   detrend([0;0;10;10],0,3) gives
   [-3.333;-3.333;6.667;0], expected [-5;-5;5;5].
"""


def register(H):
    return {}
