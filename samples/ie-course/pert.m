% PERT probabilistic project scheduling: ten activities
% A..J, each with optimistic (a), most-likely (m) and
% pessimistic (b) durations in weeks. cpm.m is the
% deterministic version and crashing.m the time-cost
% tradeoff; this script is the probabilistic one. The
% classic PERT beta approximation gives each activity
%   te  = (a + 4*m + b) / 6          (expected duration)
%   var = ((b - a) / 6)^2            (duration variance)
% A forward/backward CPM pass on te finds the critical
% path; the project duration is then approximated as
% normal with mean = sum of te over the critical path
% and variance = sum of var over the critical path
% (activities assumed independent). From that normal:
% the probability of finishing by each deadline in
% deadlines, and the date that meets each confidence
% level in confs. Finally the all-optimistic and
% all-pessimistic CPM durations bracket the mean.
% Known limitation, stated plainly: the normal
% approximation follows ONE path, so near-critical
% parallel paths (merge bias) make the true completion
% probability lower than printed; pert_witness.py
% quantifies that gap by Monte Carlo simulation of the
% beta-PERT distributions.
%   A: -     B: A     C: A     D: B     E: C
%   F: C     G: D,E   H: F     I: G,H   J: I
a = [2 3 4 2 3 2 4 3 2 1];
m = [3 5 6 4 4 3 6 5 3 2];
b = [4 7 11 6 8 4 8 10 7 3];
pred = [0 0;
        1 0;
        1 0;
        2 0;
        3 0;
        3 0;
        4 5;
        6 0;
        7 8;
        9 0];
deadlines = [24 25 26 27 28];
confs = [0.5 0.8 0.9 0.95];
n = length(a);

te = (a + 4 * m + b) / 6;
var = ((b - a) / 6) .^ 2;

% Forward pass on te.
ES = zeros(1, n); EF = zeros(1, n);
for i = 1:n
    es = 0;
    for j = 1:2
        p = pred(i, j);
        if p > 0
            es = max(es, EF(p));
        end
    end
    ES(i) = es;
    EF(i) = es + te(i);
end
Tmean = max(EF);
% Backward pass on te.
LF = Tmean * ones(1, n); LS = zeros(1, n);
for i = n:-1:1
    lf = Tmean;
    for k = 1:n
        for j = 1:2
            if pred(k, j) == i
                lf = min(lf, LS(k));
            end
        end
    end
    LF(i) = lf;
    LS(i) = lf - te(i);
end
slack = LS - ES;
crit = abs(slack) < 1e-9;

% Project variance: critical activities only.
Tvar = sum(var .* crit);
Tsd = sqrt(Tvar);

% Bracket: CPM duration with every activity at a, then at b.
Ea = zeros(1, n);
for i = 1:n
    es = 0;
    for j = 1:2
        p = pred(i, j);
        if p > 0
            es = max(es, Ea(p));
        end
    end
    Ea(i) = es + a(i);
end
Eb = zeros(1, n);
for i = 1:n
    es = 0;
    for j = 1:2
        p = pred(i, j);
        if p > 0
            es = max(es, Eb(p));
        end
    end
    Eb(i) = es + b(i);
end

% Printed values, in order: n; per activity a, m, b, te,
% var, ES, EF, LS, LF, slack, critical flag (1/0), and
% variance share percent (100*var/Tvar if critical, else
% 0); project mean, variance, sd; all-optimistic and
% all-pessimistic durations; per deadline: deadline, z,
% P(finish by deadline); per confidence level: level, z,
% date meeting it.
fprintf('%.10g\n', n);
for i = 1:n
    fprintf('%.10g\n', a(i));
    fprintf('%.10g\n', m(i));
    fprintf('%.10g\n', b(i));
    fprintf('%.10g\n', te(i));
    fprintf('%.10g\n', var(i));
    fprintf('%.10g\n', ES(i));
    fprintf('%.10g\n', EF(i));
    fprintf('%.10g\n', LS(i));
    fprintf('%.10g\n', LF(i));
    fprintf('%.10g\n', slack(i));
    fprintf('%.10g\n', crit(i));
    fprintf('%.10g\n', 100 * var(i) * crit(i) / Tvar);
end
fprintf('%.10g\n', Tmean);
fprintf('%.10g\n', Tvar);
fprintf('%.10g\n', Tsd);
fprintf('%.10g\n', max(Ea));
fprintf('%.10g\n', max(Eb));
for k = 1:length(deadlines)
    z = (deadlines(k) - Tmean) / Tsd;
    fprintf('%.10g\n', deadlines(k));
    fprintf('%.10g\n', z);
    fprintf('%.10g\n', normcdf(z));
end
for k = 1:length(confs)
    z = norminv(confs(k));
    fprintf('%.10g\n', confs(k));
    fprintf('%.10g\n', z);
    fprintf('%.10g\n', Tmean + z * Tsd);
end
