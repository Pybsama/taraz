% One-dimensional bin packing: first fit, first fit
% decreasing and best fit decreasing against the volume
% bound L1 and the Martello-Toth bound L2. Twenty-eight
% items with sizes s(i), identical bins of capacity
% cap = 100, every item in exactly one bin, no bin loaded
% above cap, and the number of bins the objective.
% cutstock.m studies the related cutting-stock problem,
% where a pattern LP decides how many rolls of each
% pattern to cut; here every item is distinct and the
% question is purely combinatorial: how many bins do the
% textbook heuristics use, how many must any packing use,
% and -- answered by the witness, which solves the full
% instance exactly by branch and bound -- how far the
% heuristics stand from the true optimum.
%
% Instance. Sizes run from 19 to 85 against cap 100 and
% sum to 1384, so the volume bound alone allows
% ceil(1384 / 100) = 14 bins. Ten items exceed cap / 2 and
% no two of them share a bin. The instance is chosen so
% that the bounds separate: L1 says 14, L2 says 15, and
% the decreasing heuristics use 16, so every claim in the
% chain needs its own argument.
%
% Heuristics. First fit (FF) takes the items in input
% order and puts each into the earliest opened bin with
% room, opening a new bin only when none fits. First fit
% decreasing (FFD) is the same rule on the items sorted
% by decreasing size, ties by smaller item id. Best fit
% decreasing (BFD) uses the same decreasing order but
% puts each item into the bin whose leftover space after
% placement is smallest, ties by earliest opened bin.
% Sorting first is the whole point of the decreasing
% variants: large items claim their bins while the bins
% are still empty, and small items fill the gaps.
%
% Lower bounds. (a) L1, the volume bound:
% ceil(sum(s) / cap). (b) The counting bound: items with
% s(i) > cap / 2 pairwise exclude each other, so their
% count bounds the bins. (c) L2 of Martello and Toth.
% For a parameter alpha with 0 < alpha <= cap / 2 split
% the items into N1 = {i : s(i) > cap - alpha},
% N2 = {i : cap - alpha >= s(i) > cap / 2} and
% N3 = {i : cap / 2 >= s(i) >= alpha}. Every N1 and N2
% item needs its own bin: two N2 items exceed cap, an
% N1 item with anything in N2 or N3 exceeds cap (above
% cap - alpha plus at least alpha), and an N1 item
% leaves less than alpha of room, so no N3 item fits
% beside it. The N3 items therefore live in the residual
% space of the N2 bins, |N2| * cap - sum(N2), or in
% further bins, giving
%   L2(alpha) = |N1| + |N2| +
%     max(0, ceil((sum(N3) - residual) / cap)).
% L2 is the maximum of L2(alpha) over the distinct item
% sizes alpha <= cap / 2, the values at which the split
% can change. The reported bound is the largest of the
% three. A heuristic gap over the bound is a ceiling on
% its distance from the optimum, not the distance
% itself; the witness closes that question exactly.
%
% Printed values, in order: n; cap; the sizes s(1..n);
% total size; smallest size; largest size; count of
% items above cap / 2; the decreasing order (item ids);
% the sizes in decreasing order. Then for FF, FFD and
% BFD in that order: bin count; wasted space
% bins * cap - total; fill percent
% 100 * total / (bins * cap); per bin its item count,
% its item ids in placement order, its load and its
% slack cap - load; feasibility summary (items served,
% distinct items served, bins above cap). Then the
% bounds: L1; the counting bound; the number of alpha
% values tried; per alpha in increasing order alpha,
% |N1|, |N2|, |N3|, sum(N3), residual of the N2 bins,
% the extra bins term and L2(alpha); L2; the first alpha
% attaining L2; the best bound. Finally, per heuristic
% in FF, FFD, BFD order, bins minus best bound and the
% gap percent 100 * (bins / best bound - 1).
% One number per line, %.10g.

s = [35 63 49 74 29 78 82 42 85 30 63 72 19 45 42 45 ...
     37 68 29 33 39 50 75 58 31 26 35 50];
cap = 100;
n = length(s);
total = sum(s);
big = sum(s > cap / 2);

[desc_sizes, desc_order] = sort(s, 'descend');
input_order = 1:n;

fprintf('%.10g\n', n);
fprintf('%.10g\n', cap);
for i = 1:n
    fprintf('%.10g\n', s(i));
end
fprintf('%.10g\n', total);
fprintf('%.10g\n', min(s));
fprintf('%.10g\n', max(s));
fprintf('%.10g\n', big);
for i = 1:n
    fprintf('%.10g\n', desc_order(i));
end
for i = 1:n
    fprintf('%.10g\n', desc_sizes(i));
end

ff_bins = pack(input_order, s, cap, 1);
ffd_bins = pack(desc_order, s, cap, 1);
bfd_bins = pack(desc_order, s, cap, 2);
print_packing(ff_bins, s, cap, total, n);
print_packing(ffd_bins, s, cap, total, n);
print_packing(bfd_bins, s, cap, total, n);

l1 = ceil(total / cap);
alphas = sort(unique(s(s <= cap / 2)));
fprintf('%.10g\n', l1);
fprintf('%.10g\n', big);
fprintf('%.10g\n', length(alphas));
l2 = 0;
l2_alpha = alphas(1);
for a = 1:length(alphas)
    alpha = alphas(a);
    n1 = 0;
    n2 = 0;
    n3 = 0;
    sum2 = 0;
    sum3 = 0;
    for i = 1:n
        if s(i) > cap - alpha
            n1 = n1 + 1;
        elseif s(i) > cap / 2
            n2 = n2 + 1;
            sum2 = sum2 + s(i);
        elseif s(i) >= alpha
            n3 = n3 + 1;
            sum3 = sum3 + s(i);
        end
    end
    residual = n2 * cap - sum2;
    extra = ceil((sum3 - residual) / cap);
    if extra < 0
        extra = 0;
    end
    bound_a = n1 + n2 + extra;
    fprintf('%.10g\n', alpha);
    fprintf('%.10g\n', n1);
    fprintf('%.10g\n', n2);
    fprintf('%.10g\n', n3);
    fprintf('%.10g\n', sum3);
    fprintf('%.10g\n', residual);
    fprintf('%.10g\n', extra);
    fprintf('%.10g\n', bound_a);
    if bound_a > l2
        l2 = bound_a;
        l2_alpha = alpha;
    end
end
best_bound = max([l1 big l2]);
fprintf('%.10g\n', l2);
fprintf('%.10g\n', l2_alpha);
fprintf('%.10g\n', best_bound);

counts = [length(ff_bins) length(ffd_bins) length(bfd_bins)];
for h = 1:3
    fprintf('%.10g\n', counts(h) - best_bound);
    fprintf('%.10g\n', 100 * (counts(h) / best_bound - 1));
end

function bins = pack(order, s, cap, mode)
    % mode 1: first fit (earliest bin with room).
    % mode 2: best fit (smallest leftover after placing,
    % ties by earliest bin). Bins are cell arrays of item
    % ids in placement order; loads tracks each bin load.
    bins = {};
    loads = [];
    for t = 1:length(order)
        i = order(t);
        choice = 0;
        if mode == 1
            for b = 1:length(bins)
                if loads(b) + s(i) <= cap
                    choice = b;
                    break;
                end
            end
        else
            best_left = cap + 1;
            for b = 1:length(bins)
                left = cap - loads(b) - s(i);
                if left >= 0 && left < best_left
                    best_left = left;
                    choice = b;
                end
            end
        end
        if choice == 0
            bins{length(bins) + 1} = [i];
            loads = [loads s(i)];
        else
            bins{choice} = [bins{choice} i];
            loads(choice) = loads(choice) + s(i);
        end
    end
end

function print_packing(bins, s, cap, total, n)
    nb = length(bins);
    fprintf('%.10g\n', nb);
    fprintf('%.10g\n', nb * cap - total);
    fprintf('%.10g\n', 100 * total / (nb * cap));
    for b = 1:nb
        items = bins{b};
        load = 0;
        for k = 1:length(items)
            load = load + s(items(k));
        end
        fprintf('%.10g\n', length(items));
        for k = 1:length(items)
            fprintf('%.10g\n', items(k));
        end
        fprintf('%.10g\n', load);
        fprintf('%.10g\n', cap - load);
    end
    seen = zeros(1, n);
    served = 0;
    cap_viol = 0;
    for b = 1:nb
        items = bins{b};
        served = served + length(items);
        load = 0;
        for k = 1:length(items)
            seen(items(k)) = seen(items(k)) + 1;
            load = load + s(items(k));
        end
        if load > cap
            cap_viol = cap_viol + 1;
        end
    end
    fprintf('%.10g\n', served);
    fprintf('%.10g\n', sum(seen > 0));
    fprintf('%.10g\n', cap_viol);
end
