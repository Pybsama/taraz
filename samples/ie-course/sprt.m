% Wald sequential probability ratio test (SPRT) for
% lot acceptance: inspect one unit at a time and stop
% as soon as the evidence decides, against the fixed
% single-sampling plan of acceptsamp.m.
%
% A lot is good at fraction defective p0 = 0.01 and
% bad at p1 = 0.06.  The producer risk is alpha =
% 0.05 (reject a good lot) and the consumer risk is
% beta = 0.10 (accept a bad lot), the same risks as
% the fixed plan in acceptsamp.m, so the two designs
% are directly comparable.  After n units with d
% defectives the log likelihood ratio of bad against
% good is
%   LLR(n, d) = d * log(p1/p0)
%             + (n - d) * log((1-p1)/(1-p0)).
% Wald's rule continues while log(B) < LLR < log(A)
% with A = (1-beta)/alpha and B = beta/(1-alpha);
% LLR <= log(B) accepts, LLR >= log(A) rejects.  In
% the (n, d) plane the boundaries are the parallel
% lines d = hB + s*n (accept at or below) and
% d = hA + s*n (reject at or above), where
% s = -log((1-p1)/(1-p0)) / (log(p1/p0)
%     - log((1-p1)/(1-p0))) is the indifference
% fraction defective at which the expected LLR step
% is zero.  The test is truncated at cap = 300 units:
% a lot still undecided there is accepted when
% LLR < 0 and rejected otherwise, and the truncation
% probability is reported, not hidden.
%
% Exact operating characteristic and average sample
% number (ASN) come from propagating the probability
% distribution of d over the continuation region one
% unit at a time until absorption or truncation --
% no Wald approximation.  Beside them stand Wald's
% own approximations: with h the nonzero root of
%   p*(p1/p0)^h + (1-p)*((1-p1)/(1-p0))^h = 1,
% Pa(p) ~ (A^h - 1)/(A^h - B^h) and
% ASN(p) ~ (Pa*log(B) + (1-Pa)*log(A))
%          / (p*log(p1/p0) + (1-p)*log((1-p1)/(1-p0))).
% The gap between exact and Wald is the overshoot:
% the LLR crosses a boundary by a jump, it does not
% land on it, so the achieved risks are more
% conservative than the nominal alpha and beta.
%
% The fixed rival is the smallest-n single-sampling
% plan (n, c) with Pa(p0) >= 1-alpha and
% Pa(p1) <= beta under the exact binomial, found by
% search; it always inspects n units.  Inspection
% costs ci = 2 per unit.  Three observed lots are
% run through the rule by their defective positions:
% a good lot (one defective, at unit 30), a bad lot
% (defectives at 5 and 14) and a borderline lot
% (defectives at 25, 55 and 90).  Sensitivity redoes
% the exact risks and ASN for four (alpha, beta)
% pairs and for p1 in {0.04, 0.06, 0.08}.
%
% Note: Taraz has no binomcdf, so the binomial tail
% uses the pmf recurrence of acceptsamp.m.
%
% Printed values, in order, one per line, %.10g:
%   p0; p1; alpha; beta; cap; ci; A; B; log(A);
%   log(B); log(p1/p0); log((1-p1)/(1-p0)); s; hA;
%   hB; smallest n accepting with zero defectives;
%   then per boundary n in [10 20 40 60 80 100 150
%   200 300]: n; largest accepting d; smallest
%   rejecting d; then the fixed plan: n; c; Pa(p0);
%   Pa(p1); achieved producer risk; achieved
%   consumer risk; inspection cost ci*n; then per
%   grid p in [0.005 0.01 0.02 0.03 0.04 0.05 0.06
%   0.08 0.10]: p; exact Pa; exact ASN; truncation
%   probability; Wald h; Wald Pa; Wald ASN; fixed
%   plan Pa; ASN saving against fixed n in percent;
%   exact expected inspection cost; fixed inspection
%   cost; then achieved alpha (1 - exact Pa(p0));
%   achieved beta (exact Pa(p1)); exact ASN at p0;
%   exact ASN at p1; largest exact ASN on the grid;
%   the p attaining it; smallest ASN saving percent
%   on the grid; then per observed lot: lot id;
%   defective positions (5 values, zero padded);
%   stopping n; defectives at stopping; LLR at
%   stopping; LLR one unit before stopping; decision
%   code (1 accept, -1 reject, 0 truncated);
%   inspection cost; units saved against fixed n in
%   percent; then per sensitivity (alpha, beta) in
%   [(0.05,0.10) (0.01,0.10) (0.05,0.05)
%   (0.10,0.20)]: alpha; beta; A; B; exact Pa(p0);
%   exact ASN(p0); exact Pa(p1); exact ASN(p1);
%   exact ASN(0.03); then per sensitivity p1 in
%   [0.04 0.06 0.08]: p1; s; exact Pa(p0); exact
%   ASN(p0); exact Pa(p1); exact ASN(p1).

p0 = 0.01;
p1 = 0.06;
alpha = 0.05;
beta = 0.10;
cap = 300;
ci = 2;
A = (1 - beta) / alpha;
B = beta / (1 - alpha);
logA = log(A);
logB = log(B);
L1 = log(p1 / p0);
L0 = log((1 - p1) / (1 - p0));
s = -L0 / (L1 - L0);
hA = logA / (L1 - L0);
hB = logB / (L1 - L0);

fprintf('%.10g\n', p0);
fprintf('%.10g\n', p1);
fprintf('%.10g\n', alpha);
fprintf('%.10g\n', beta);
fprintf('%.10g\n', cap);
fprintf('%.10g\n', ci);
fprintf('%.10g\n', A);
fprintf('%.10g\n', B);
fprintf('%.10g\n', logA);
fprintf('%.10g\n', logB);
fprintf('%.10g\n', L1);
fprintf('%.10g\n', L0);
fprintf('%.10g\n', s);
fprintf('%.10g\n', hA);
fprintf('%.10g\n', hB);
fprintf('%.10g\n', ceil(logB / L0));

bnd_n = [10 20 40 60 80 100 150 200 300];
for i = 1:length(bnd_n)
    n = bnd_n(i);
    fprintf('%.10g\n', n);
    fprintf('%.10g\n', floor(hB + s * n));
    fprintf('%.10g\n', ceil(hA + s * n));
end

% Smallest-n fixed single-sampling plan, exact
% binomial, same risks.
fixed_n = 0;
fixed_c = 0;
for n = 1:300
    if fixed_n == 0
        for c = 0:20
            if fixed_n == 0 ...
                    && binom_cdf(n, c, p0) >= 1 - alpha ...
                    && binom_cdf(n, c, p1) <= beta
                fixed_n = n;
                fixed_c = c;
            end
        end
    end
end
fprintf('%.10g\n', fixed_n);
fprintf('%.10g\n', fixed_c);
fprintf('%.10g\n', binom_cdf(fixed_n, fixed_c, p0));
fprintf('%.10g\n', binom_cdf(fixed_n, fixed_c, p1));
fprintf('%.10g\n', 1 - binom_cdf(fixed_n, fixed_c, p0));
fprintf('%.10g\n', binom_cdf(fixed_n, fixed_c, p1));
fprintf('%.10g\n', ci * fixed_n);

grid = [0.005 0.01 0.02 0.03 0.04 0.05 0.06 0.08 0.10];
ng = length(grid);
pa_grid = zeros(1, ng);
asn_grid = zeros(1, ng);
save_grid = zeros(1, ng);
for i = 1:ng
    p = grid(i);
    [pa, asn, trunc] = sprt_exact(p, p0, p1, alpha, beta, cap);
    h = wald_h(p, p0, p1);
    pa_w = (A^h - 1) / (A^h - B^h);
    asn_w = (pa_w * logB + (1 - pa_w) * logA) ...
        / (p * L1 + (1 - p) * L0);
    pa_grid(i) = pa;
    asn_grid(i) = asn;
    save_grid(i) = 100 * (fixed_n - asn) / fixed_n;
    fprintf('%.10g\n', p);
    fprintf('%.10g\n', pa);
    fprintf('%.10g\n', asn);
    fprintf('%.10g\n', trunc);
    fprintf('%.10g\n', h);
    fprintf('%.10g\n', pa_w);
    fprintf('%.10g\n', asn_w);
    fprintf('%.10g\n', binom_cdf(fixed_n, fixed_c, p));
    fprintf('%.10g\n', save_grid(i));
    fprintf('%.10g\n', ci * asn);
    fprintf('%.10g\n', ci * fixed_n);
end

% Grid rows 2 and 7 are p0 and p1 themselves.
fprintf('%.10g\n', 1 - pa_grid(2));
fprintf('%.10g\n', pa_grid(7));
fprintf('%.10g\n', asn_grid(2));
fprintf('%.10g\n', asn_grid(7));
worst = 1;
for i = 2:ng
    if asn_grid(i) > asn_grid(worst)
        worst = i;
    end
end
fprintf('%.10g\n', asn_grid(worst));
fprintf('%.10g\n', grid(worst));
fprintf('%.10g\n', min(save_grid));

lots = [30 0 0 0 0; 5 14 0 0 0; 25 55 90 0 0];
for lot = 1:3
    pos = lots(lot, :);
    [stop_n, stop_d, llr, llr_prev, decision] = ...
        run_lot(pos, p0, p1, alpha, beta, cap);
    fprintf('%.10g\n', lot);
    for i = 1:5
        fprintf('%.10g\n', pos(i));
    end
    fprintf('%.10g\n', stop_n);
    fprintf('%.10g\n', stop_d);
    fprintf('%.10g\n', llr);
    fprintf('%.10g\n', llr_prev);
    fprintf('%.10g\n', decision);
    fprintf('%.10g\n', ci * stop_n);
    fprintf('%.10g\n', 100 * (fixed_n - stop_n) / fixed_n);
end

sens_ab = [0.05 0.10; 0.01 0.10; 0.05 0.05; 0.10 0.20];
for i = 1:4
    a2 = sens_ab(i, 1);
    b2 = sens_ab(i, 2);
    fprintf('%.10g\n', a2);
    fprintf('%.10g\n', b2);
    fprintf('%.10g\n', (1 - b2) / a2);
    fprintf('%.10g\n', b2 / (1 - a2));
    [pa, asn, trunc] = sprt_exact(p0, p0, p1, a2, b2, cap);
    fprintf('%.10g\n', pa);
    fprintf('%.10g\n', asn);
    [pa, asn, trunc] = sprt_exact(p1, p0, p1, a2, b2, cap);
    fprintf('%.10g\n', pa);
    fprintf('%.10g\n', asn);
    [pa, asn, trunc] = sprt_exact(0.03, p0, p1, a2, b2, cap);
    fprintf('%.10g\n', asn);
end

sens_p1 = [0.04 0.06 0.08];
for i = 1:3
    q1 = sens_p1(i);
    l1 = log(q1 / p0);
    l0 = log((1 - q1) / (1 - p0));
    fprintf('%.10g\n', q1);
    fprintf('%.10g\n', -l0 / (l1 - l0));
    [pa, asn, trunc] = sprt_exact(p0, p0, q1, alpha, beta, cap);
    fprintf('%.10g\n', pa);
    fprintf('%.10g\n', asn);
    [pa, asn, trunc] = sprt_exact(q1, p0, q1, alpha, beta, cap);
    fprintf('%.10g\n', pa);
    fprintf('%.10g\n', asn);
end

function cdf = binom_cdf(n, c, p)
    % P(X <= c), X ~ Bin(n, p), by the pmf recurrence.
    term = (1 - p)^n;
    cdf = term;
    for k = 0:c - 1
        term = term * (n - k) / (k + 1) * p / (1 - p);
        cdf = cdf + term;
    end
end

function [pa, asn, trunc] = sprt_exact(p, p0, p1, alpha, beta, cap)
    % Exact Pa, ASN and truncation probability at
    % fraction defective p, by propagating the
    % distribution of the defective count d over the
    % continuation region.  dist(d + 1) is the
    % probability of still running with d defectives
    % after the units inspected so far.
    logA = log((1 - beta) / alpha);
    logB = log(beta / (1 - alpha));
    L1 = log(p1 / p0);
    L0 = log((1 - p1) / (1 - p0));
    % A still-running state has d below the reject
    % line hA + s*n, hence below hA + s*cap; states
    % past that bound carry zero probability and are
    % not visited.
    dmax = ceil(logA / (L1 - L0) ...
        + (-L0 / (L1 - L0)) * cap) + 1;
    dist = zeros(1, cap + 2);
    dist(1) = 1;
    pa = 0;
    asn = 0;
    trunc = 0;
    for n = 1:cap
        ndist = zeros(1, cap + 2);
        for d = 0:min(n - 1, dmax)
            prob = dist(d + 1);
            if prob > 0
                for branch = 0:1
                    dd = d + branch;
                    if branch == 1
                        q = prob * p;
                    else
                        q = prob * (1 - p);
                    end
                    llr = dd * L1 + (n - dd) * L0;
                    if llr <= logB
                        pa = pa + q;
                        asn = asn + q * n;
                    elseif llr >= logA
                        asn = asn + q * n;
                    elseif n == cap
                        trunc = trunc + q;
                        asn = asn + q * n;
                        if llr < 0
                            pa = pa + q;
                        end
                    else
                        ndist(dd + 1) = ndist(dd + 1) + q;
                    end
                end
            end
        end
        dist = ndist;
    end
end

function h = wald_h(p, p0, p1)
    % Nonzero root of p*(p1/p0)^h + (1-p)*((1-p1)/
    % (1-p0))^h = 1 by bisection.  The root is
    % positive below the indifference fraction and
    % negative above it; h = 0 is the trivial root
    % and is excluded by starting away from it.
    r1 = p1 / p0;
    r0 = (1 - p1) / (1 - p0);
    lo = 0.000001;
    hi = 8;
    flo = p * r1^lo + (1 - p) * r0^lo - 1;
    if flo > 0
        lo = -8;
        hi = -0.000001;
        flo = p * r1^lo + (1 - p) * r0^lo - 1;
    end
    for it = 1:200
        mid = (lo + hi) / 2;
        fmid = p * r1^mid + (1 - p) * r0^mid - 1;
        if flo * fmid <= 0
            hi = mid;
        else
            lo = mid;
            flo = fmid;
        end
    end
    h = (lo + hi) / 2;
end

function [stop_n, stop_d, llr, llr_prev, decision] = ...
        run_lot(pos, p0, p1, alpha, beta, cap)
    % One observed lot: pos lists the units that are
    % defective (zero padded); inspect until the SPRT
    % boundary is crossed or the cap forces a call.
    logA = log((1 - beta) / alpha);
    logB = log(beta / (1 - alpha));
    L1 = log(p1 / p0);
    L0 = log((1 - p1) / (1 - p0));
    d = 0;
    llr = 0;
    llr_prev = 0;
    stop_n = cap;
    stop_d = 0;
    decision = 0;
    for n = 1:cap
        llr_prev = llr;
        for i = 1:length(pos)
            if pos(i) == n
                d = d + 1;
            end
        end
        llr = d * L1 + (n - d) * L0;
        if llr <= logB
            stop_n = n;
            stop_d = d;
            decision = 1;
            break;
        elseif llr >= logA
            stop_n = n;
            stop_d = d;
            decision = -1;
            break;
        elseif n == cap
            stop_n = n;
            stop_d = d;
            decision = 0;
        end
    end
end
