% Single-machine scheduling theory, 1||gamma: twelve jobs,
% all released at zero, no preemption, no idle time. Job j
% has processing time p(j), weight w(j), due date d(j)
% (hours). Four classical rules, each provably optimal for
% a DIFFERENT objective, are applied to the same instance
% and every sequence is scored on every objective, so the
% price of optimising the wrong criterion is visible:
%
%   SPT   shortest p first        optimal for sum C_j
%   WSPT  smallest p(j)/w(j)      optimal for sum w_j C_j
%         (Smith's rule, 1956)
%   EDD   earliest d first        optimal for L_max and
%                                 T_max (Jackson, 1955)
%   MH    Moore-Hodgson (1968)    optimal for sum U_j,
%         the number of tardy jobs: scan in EDD order,
%         keep a set of scheduled jobs; whenever adding a
%         job makes it late (cumulative time > its due
%         date), reject the scheduled job with the largest
%         processing time (ties: larger id). Rejected jobs
%         run last, in EDD order. The kept set is a largest
%         subset that can all meet their due dates.
%
% Note wtard.m treats 1||sum w_j T_j (NP-hard, ATC + exact
% DP); here every objective has a polynomial optimal rule,
% and the workflow is the theorem map itself.
%
% Printed values, in order, one per line: n; total p;
% p row; w row; d row. Then for SPT, WSPT, EDD, MH in that
% order: sequence (ids); completion-time row; sum C;
% sum wC; L_max; T_max; sum T; sum U (tardy count).
% Then MH on-time count; MH rejected count; rejected ids
% in rejection order. Finally twelve optimality gaps,
% each >= 0 by the corresponding theorem: excess sumC
% of WSPT, EDD, MH over SPT (3);
% excess sumwC of SPT, EDD, MH over WSPT (3); excess
% L_max of SPT, WSPT, MH over EDD (3); excess sumU of
% SPT, WSPT, EDD over MH (3). Twelve gaps in all.
p = [3 5 2 6 4 7 3 5 8 4 6 2];
w = [2 5 1 4 3 2 6 3 5 1 4 2];
d = [10 18 7 25 14 30 12 20 35 9 28 6];
n = 12;

fprintf('%.10g\n', n);
fprintf('%.10g\n', sum(p));
print_row(p);
print_row(w);
print_row(d);

% SPT: increasing p, ties by smaller id.
spt = select_seq(p, n);
% WSPT: increasing p/w (Smith), ties by smaller id.
wspt = select_seq(p ./ w, n);
% EDD: increasing d, ties by smaller id.
edd = select_seq(d, n);

% Moore-Hodgson.
kept = zeros(1, n);
nkept = 0;
rej = zeros(1, n);
nrej = 0;
t_now = 0;
for pos = 1:n
    j = edd(pos);
    nkept = nkept + 1;
    kept(nkept) = j;
    t_now = t_now + p(j);
    if t_now > d(j)
        % Reject largest-p job among kept (ties larger id).
        worst = 1;
        for i = 2:nkept
            if p(kept(i)) > p(kept(worst)) || ...
                    (p(kept(i)) == p(kept(worst)) && ...
                     kept(i) > kept(worst))
                worst = i;
            end
        end
        nrej = nrej + 1;
        rej(nrej) = kept(worst);
        t_now = t_now - p(kept(worst));
        for i = worst:nkept - 1
            kept(i) = kept(i + 1);
        end
        nkept = nkept - 1;
    end
end
% MH sequence: kept (EDD order) then rejected in EDD order.
mh = zeros(1, n);
for i = 1:nkept
    mh(i) = kept(i);
end
rej_edd = zeros(1, nrej);
used = zeros(1, n);
for pos = 1:nrej
    pick = 0;
    for i = 1:nrej
        cand = rej(i);
        if used(cand) == 0 && (pick == 0 || d(cand) < d(pick))
            pick = cand;
        end
    end
    rej_edd(pos) = pick;
    used(pick) = 1;
    mh(nkept + pos) = pick;
end

m_spt = print_result(spt, p, w, d, n);
m_wspt = print_result(wspt, p, w, d, n);
m_edd = print_result(edd, p, w, d, n);
m_mh = print_result(mh, p, w, d, n);

fprintf('%.10g\n', nkept);
fprintf('%.10g\n', nrej);
for i = 1:nrej
    fprintf('%.10g\n', rej(i));
end

% Twelve optimality gaps (metrics order per print_result:
% sumC, sumwC, Lmax, Tmax, sumT, sumU).
fprintf('%.10g\n', m_wspt(1) - m_spt(1));
fprintf('%.10g\n', m_edd(1) - m_spt(1));
fprintf('%.10g\n', m_mh(1) - m_spt(1));
fprintf('%.10g\n', m_spt(2) - m_wspt(2));
fprintf('%.10g\n', m_edd(2) - m_wspt(2));
fprintf('%.10g\n', m_mh(2) - m_wspt(2));
fprintf('%.10g\n', m_spt(3) - m_edd(3));
fprintf('%.10g\n', m_wspt(3) - m_edd(3));
fprintf('%.10g\n', m_mh(3) - m_edd(3));
fprintf('%.10g\n', m_spt(6) - m_mh(6));
fprintf('%.10g\n', m_wspt(6) - m_mh(6));
fprintf('%.10g\n', m_edd(6) - m_mh(6));

function seq = select_seq(key, n)
    seq = zeros(1, n);
    used = zeros(1, n);
    for pos = 1:n
        pick = 0;
        for j = 1:n
            if used(j) == 0 && (pick == 0 || key(j) < key(pick))
                pick = j;
            end
        end
        seq(pos) = pick;
        used(pick) = 1;
    end
end

function print_row(v)
    for i = 1:length(v)
        fprintf('%.10g\n', v(i));
    end
end

function m = print_result(seq, p, w, d, n)
    comp = zeros(1, n);
    t = 0;
    sum_c = 0;
    sum_wc = 0;
    l_max = -Inf;
    t_max = 0;
    sum_t = 0;
    sum_u = 0;
    for pos = 1:n
        j = seq(pos);
        t = t + p(j);
        comp(pos) = t;
        sum_c = sum_c + t;
        sum_wc = sum_wc + w(j) * t;
        l_max = max(l_max, t - d(j));
        tard = max(0, t - d(j));
        t_max = max(t_max, tard);
        sum_t = sum_t + tard;
        if tard > 0
            sum_u = sum_u + 1;
        end
    end
    print_row(seq);
    print_row(comp);
    fprintf('%.10g\n', sum_c);
    fprintf('%.10g\n', sum_wc);
    fprintf('%.10g\n', l_max);
    fprintf('%.10g\n', t_max);
    fprintf('%.10g\n', sum_t);
    fprintf('%.10g\n', sum_u);
    m = [sum_c sum_wc l_max t_max sum_t sum_u];
end
