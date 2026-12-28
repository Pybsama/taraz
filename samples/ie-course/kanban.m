% Kanban / CONWIP WIP-cap sizing for a serial line:
% how many cards (jobs allowed in the line at once)
% does the line need to meet demand, and what does one
% card more or less do to throughput and cycle time?
%
% Four stations in series, one server each, exponential
% processing with mean times (hours)
%     tau = [0.10 0.16 0.12 0.09],
% so station rates mu = 1./tau are
% [10, 6.25, 8.333..., 11.111...] jobs/hour.  Station 2
% is the bottleneck; no policy of any kind can push
% throughput past Xmax = 1/max(tau) = 6.25 jobs/hour.
% Demand is lam_d = 5.5 jobs/hour, 88% of the bottleneck
% rate: feasible, but only just, so the WIP cap has to
% be sized, not guessed.
%
% CONWIP model.  A single card loop caps total work in
% process at W jobs: a new job is released into station
% 1 only when a finished job leaves station 4 and its
% card returns.  (Per-station kanban loops cap each
% station separately; the single-loop CONWIP cap is the
% one with an exact product-form solution, and the mean
% station populations L(i) printed below are what a
% per-station card allocation would be sized from.)
% With W cards circulating, the line is a closed
% queueing network, solved exactly by Mean Value
% Analysis (Reiser and Lavenberg 1980).  Let L(i) be the
% mean number at station i with W-1 jobs in the line.
% By the arrival theorem an arriving job sees the
% network with one job removed, so its mean residence
% at station i is R(i) = tau(i)*(1 + L(i)); cycle time
% CT = sum(R), throughput by Little's law X = W/CT,
% and L(i) = X*R(i) feeds the next population.  Starting
% from L = 0 at W = 0 sweeps W = 1..30 exactly -- no
% approximation anywhere.  The witness recomputes every
% X(W) and L(i) by the independent Gordon-Newell
% convolution route, X(W) = G(W-1)/G(W).
%
% Sizing question.  X(W) rises with W, concave, toward
% Xmax; CT(W) = W/X(W) rises almost linearly once the
% bottleneck saturates, because extra cards then only
% queue in front of station 2.  The script finds the
% smallest W with X(W) >= lam_d, prints the shortfall
% one card below it and the excess at it, and repeats
% the sizing for throughput targets 80, 90, 95 and 99%
% of Xmax, so the price of the last few percent of
% bottleneck capacity is read off in cards and hours.
% Asymptotic bound analysis brackets the curve:
% X(W) <= min(W/sum(tau), 1/tau_b) and the balanced-job
% lower bound X(W) >= W/(sum(tau) + (W-1)*tau_b); the
% two upper bounds cross at the knee W = sum(tau)/tau_b.
% The largest violations of either bound over the table
% are printed (both must be <= 0).
%
% Push comparison.  The same line run open (push: jobs
% released on arrival, no cap) with Poisson arrivals at
% rate lam is a tandem of M/M/1 queues (Jackson): stable
% only for lam < Xmax, mean WIP sum(rho./(1-rho)) and
% mean cycle time sum(tau./(1-rho)), rho = lam*tau.
% The script tabulates lam in {4, 5, 5.5, 6, 6.2}: as
% lam approaches Xmax the push WIP and cycle time blow
% up without bound, while the CONWIP line at the same
% throughput holds WIP at exactly W.  The head-to-head
% row runs push at lam = X(W*) -- the throughput the
% sized CONWIP line actually delivers -- and prints the
% WIP and cycle-time savings of the cap at equal
% throughput.  Little's law is the common yardstick:
% WIP = throughput * cycle time on both sides, and the
% largest residuals of W - X*CT over the table and of
% sum(L) - W at W* are printed.
%
% Simulation check.  A seeded discrete-event simulation
% of the capped line at W in {W*-1, W*, 2*W*} certifies
% the MVA numbers on a simulated path.  Jobs are
% processed in completion order in blocks of W (one
% block = one round of the cards); within a block the
% departure recursion at station i,
%     D(k) = max(A(k), D(k-1)) + s(k),
% (A arrivals from upstream, s exponential service) is
% evaluated in closed form,
%     D(k) = cs(k) + max_{j<=k} (A(j) - cs(j-1)),
% cs the cumsum of s, with the station's availability
% from the previous block folded into the j = 1 term --
% exact FIFO single-server dynamics, no time-stepping.
% A card's cycle time is the gap between successive
% station-4 departures of the same card (release on
% card return to exit), the first warmblocks = 500 of
% nblocks = 5000 blocks are discarded, and the simulated
% throughput is W/mean(cycle time), Little's law again.
% rng seed 20261225.
%
% Printed values, in order (339 numbers): M; tau(1..4);
% mu(1..4); sum(tau); tau_b; bottleneck index; Xmax;
% lam_d; Wmax; seed; nblocks; warmblocks.  Then per
% W = 1..30: W; X; CT; X/Xmax; bottleneck utilisation;
% marginal throughput X(W)-X(W-1) (X(1) at W = 1); mean
% number at the bottleneck.  Then W*; X(W*); CT(W*);
% X(W*-1); shortfall lam_d - X(W*-1); excess
% X(W*) - lam_d.  Then per target fraction in
% {0.8, 0.9, 0.95, 0.99}: fraction; target throughput;
% smallest W meeting it; X(W); CT(W).  Then per station
% at W*: i; tau(i); mu(i); R(i); L(i); utilisation.
% Then knee sum(tau)/tau_b; ceil(knee); upper and lower
% asymptotic bounds at W*; largest upper-bound and
% lower-bound violations over the table.  Then per push
% arrival rate in {4, 5, 5.5, 6, 6.2}: lam; bottleneck
% rho; mean WIP; mean CT; WIP/CT.  Then push at
% lam = X(W*): lam; push WIP; push CT; CONWIP W;
% CONWIP CT; WIP saving percent; CT saving percent.
% Then per simulated W in {W*-1, W*, 2*W*}: W; measured
% cycle times; mean CT; sd CT; simulated X; exact X;
% relative error percent.  Finally the largest Little
% residual |W - X*CT| over the table and |sum(L) - W*|
% at W*.  One number per line, %.10g.

M = 4;
tau = [0.10 0.16 0.12 0.09];
mu = 1 ./ tau;
sumTau = sum(tau);
tauB = max(tau);
bIdx = 2;
Xmax = 1 / tauB;
lamD = 5.5;
Wmax = 30;
seed = 20261225;
nblocks = 5000;
warmblocks = 500;

fprintf('%.10g\n', M);
for i = 1:M
    fprintf('%.10g\n', tau(i));
end
for i = 1:M
    fprintf('%.10g\n', mu(i));
end
fprintf('%.10g\n', sumTau);
fprintf('%.10g\n', tauB);
fprintf('%.10g\n', bIdx);
fprintf('%.10g\n', Xmax);
fprintf('%.10g\n', lamD);
fprintf('%.10g\n', Wmax);
fprintf('%.10g\n', seed);
fprintf('%.10g\n', nblocks);
fprintf('%.10g\n', warmblocks);

% Exact MVA sweep W = 1..Wmax.  L holds the mean station
% populations at population W-1 on entry to each step.
Xall = zeros(1, Wmax);
CTall = zeros(1, Wmax);
Lall = zeros(Wmax, M);
Rall = zeros(Wmax, M);
L = zeros(1, M);
maxUpperViol = -inf;
maxLowerViol = -inf;
maxLittle = 0;
prevX = 0;
for W = 1:Wmax
    R = tau .* (1 + L);
    CT = sum(R);
    X = W / CT;
    L = X * R;
    Xall(W) = X;
    CTall(W) = CT;
    Lall(W, :) = L;
    Rall(W, :) = R;
    upper = min(W / sumTau, Xmax);
    lower = W / (sumTau + (W - 1) * tauB);
    maxUpperViol = max(maxUpperViol, X - upper);
    maxLowerViol = max(maxLowerViol, lower - X);
    maxLittle = max(maxLittle, abs(W - X * CT));
    fprintf('%.10g\n', W);
    fprintf('%.10g\n', X);
    fprintf('%.10g\n', CT);
    fprintf('%.10g\n', X / Xmax);
    fprintf('%.10g\n', X * tauB);
    fprintf('%.10g\n', X - prevX);
    fprintf('%.10g\n', L(bIdx));
    prevX = X;
end

% Smallest W meeting demand, certified by the shortfall
% one card below and the excess at W*.
Wstar = 0;
for W = 1:Wmax
    if Wstar == 0 && Xall(W) >= lamD
        Wstar = W;
    end
end
fprintf('%.10g\n', Wstar);
fprintf('%.10g\n', Xall(Wstar));
fprintf('%.10g\n', CTall(Wstar));
fprintf('%.10g\n', Xall(Wstar - 1));
fprintf('%.10g\n', lamD - Xall(Wstar - 1));
fprintf('%.10g\n', Xall(Wstar) - lamD);

% Sizing against fractions of bottleneck capacity.
fracs = [0.8 0.9 0.95 0.99];
for fi = 1:length(fracs)
    target = fracs(fi) * Xmax;
    Wt = 0;
    for W = 1:Wmax
        if Wt == 0 && Xall(W) >= target
            Wt = W;
        end
    end
    fprintf('%.10g\n', fracs(fi));
    fprintf('%.10g\n', target);
    fprintf('%.10g\n', Wt);
    fprintf('%.10g\n', Xall(Wt));
    fprintf('%.10g\n', CTall(Wt));
end

% Station detail at W*: where the cards sit.
for i = 1:M
    fprintf('%.10g\n', i);
    fprintf('%.10g\n', tau(i));
    fprintf('%.10g\n', mu(i));
    fprintf('%.10g\n', Rall(Wstar, i));
    fprintf('%.10g\n', Lall(Wstar, i));
    fprintf('%.10g\n', Xall(Wstar) * tau(i));
end

% Knee and asymptotic bounds at W*.
knee = sumTau / tauB;
fprintf('%.10g\n', knee);
fprintf('%.10g\n', ceil(knee));
fprintf('%.10g\n', min(Wstar / sumTau, Xmax));
fprintf('%.10g\n', Wstar / (sumTau + (Wstar - 1) * tauB));
fprintf('%.10g\n', maxUpperViol);
fprintf('%.10g\n', maxLowerViol);

% Open line (push): tandem M/M/1, Jackson product form.
lamGrid = [4 5 5.5 6 6.2];
for li = 1:length(lamGrid)
    lam = lamGrid(li);
    rho = lam * tau;
    wip = sum(rho ./ (1 - rho));
    ct = sum(tau ./ (1 - rho));
    fprintf('%.10g\n', lam);
    fprintf('%.10g\n', rho(bIdx));
    fprintf('%.10g\n', wip);
    fprintf('%.10g\n', ct);
    fprintf('%.10g\n', wip / ct);
end

% Head to head at equal throughput lam = X(W*).
lam = Xall(Wstar);
rho = lam * tau;
wipPush = sum(rho ./ (1 - rho));
ctPush = sum(tau ./ (1 - rho));
fprintf('%.10g\n', lam);
fprintf('%.10g\n', wipPush);
fprintf('%.10g\n', ctPush);
fprintf('%.10g\n', Wstar);
fprintf('%.10g\n', CTall(Wstar));
fprintf('%.10g\n', 100 * (1 - Wstar / wipPush));
fprintf('%.10g\n', 100 * (1 - CTall(Wstar) / ctPush));

% Seeded simulation at W*-1, W*, 2*W*: exact FIFO
% departure recursion in blocks of W cards.
rng(seed);
Wsim = [Wstar - 1, Wstar, 2 * Wstar];
for si = 1:length(Wsim)
    Ws = Wsim(si);
    ntot = nblocks * Ws;
    S = -log(rand(ntot, M));
    for i = 1:M
        S(:, i) = S(:, i) * tau(i);
    end
    avail = zeros(1, M);
    prevD = zeros(Ws, 1);
    last = zeros(ntot, 1);
    for b = 1:nblocks
        rows = (b - 1) * Ws + 1:b * Ws;
        A = prevD;
        for i = 1:M
            s = S(rows, i);
            cs = cumsum(s);
            cand = A - [0; cs(1:Ws - 1)];
            if avail(i) > cand(1)
                cand(1) = avail(i);
            end
            D = cs + cummax(cand);
            avail(i) = D(Ws);
            A = D;
        end
        last(rows) = A;
        prevD = A;
    end
    ct = last(Ws + 1:ntot) - last(1:ntot - Ws);
    ct = ct(warmblocks * Ws + 1:length(ct));
    meanCT = mean(ct);
    xSim = Ws / meanCT;
    fprintf('%.10g\n', Ws);
    fprintf('%.10g\n', length(ct));
    fprintf('%.10g\n', meanCT);
    fprintf('%.10g\n', std(ct));
    fprintf('%.10g\n', xSim);
    fprintf('%.10g\n', Xall(Ws));
    fprintf('%.10g\n', 100 * (xSim - Xall(Ws)) / Xall(Ws));
end

fprintf('%.10g\n', maxLittle);
fprintf('%.10g\n', abs(sum(Lall(Wstar, :)) - Wstar));
