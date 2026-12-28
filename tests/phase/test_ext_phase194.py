import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Phase 194 tests: discretize + groupsummary, hand-computed."""
import numpy as np
from mr import run_source, EvalError


def env(src):
    return run_source(src).env


# [0,1)=1 [1,2)=2 [2,3]=3 (last edge included), outside -> NaN
e = env("b = discretize([0 0.5 1 1.5 2 3 3.5 -1 nan], [0 1 2 3]);")
got = e["b"][0]
assert list(got[:6]) == [1, 1, 2, 2, 3, 3]
assert np.isnan(got[6:]).all()

# IncludedEdge right: (0,1]=1 (1,2]=2 (2,3]=3, first edge -> 1
e = env("b = discretize([0 0.5 1 1.5 3], [0 1 2 3],"
        "'IncludedEdge', 'right');")
assert list(e["b"][0]) == [1, 1, 1, 2, 3]

# nbins: x in [0,10], 5 bins of width 2; 10 lands in bin 5
e = env("[b, edges] = discretize([0 1.9 2 9.9 10], 5);")
assert list(e["edges"][0]) == [0, 2, 4, 6, 8, 10]
assert list(e["b"][0]) == [1, 1, 2, 5, 5]

# matrix shape preserved; Inf -> NaN
e = env("b = discretize([0.5 1.5; inf 2.5], [0 1 2 3]);")
assert e["b"].shape == (2, 2)
assert e["b"][0, 0] == 1 and e["b"][0, 1] == 2
assert np.isnan(e["b"][1, 0]) and e["b"][1, 1] == 3

# Documented signature (step 189): groupsummary(A, groupvars,
# method) -- data first as a column, grouping variable second;
# [B, BG, BC] returns the summary, group combinations, counts.
# groupsummary mean: group1 (10+20)/2=15, group2 (30+50)/2=40
e = env("[s, g, n] = groupsummary([10; 20; 30; 50],"
        " [1; 1; 2; 2], 'mean');")
assert np.allclose(e["s"].ravel(), [15, 40])
assert np.allclose(e["g"].ravel(), [1, 2])
assert np.allclose(e["n"].ravel(), [2, 2])

# unsorted groups come back sorted (the array form has no
# default method -- method is required, step 189)
e = env("[s, g] = groupsummary([30; 10; 50; 20],"
        " [2; 1; 2; 1], 'mean');")
assert np.allclose(e["s"].ravel(), [15, 40])
assert np.allclose(e["g"].ravel(), [1, 2])

# sum/min/max/median/std on group [2 4 4 4 5 5 7 9] (mean 5, sample
# std sqrt(32/7)) plus a singleton group; counts come from the
# third output BC (there is no 'count' method)
e = env("g = [1; 1; 1; 1; 1; 1; 1; 1; 2];"
        "x = [2; 4; 4; 4; 5; 5; 7; 9; 100];"
        "su = groupsummary(x, g, 'sum');"
        "mn = groupsummary(x, g, 'min');"
        "mx = groupsummary(x, g, 'max');"
        "md = groupsummary(x, g, 'median');"
        "sd = groupsummary(x, g, 'std');"
        "[~, ~, ct] = groupsummary(x, g, 'mean');"
        "rg = groupsummary(x, g, 'range');")
assert np.allclose(e["su"].ravel(), [40, 100])
assert np.allclose(e["mn"].ravel(), [2, 100])
assert np.allclose(e["mx"].ravel(), [9, 100])
assert np.allclose(e["md"].ravel(), [4.5, 100])
assert abs(e["sd"][0, 0] - np.sqrt(32 / 7)) < 1e-12
assert e["sd"][1, 0] == 0
assert np.allclose(e["ct"].ravel(), [8, 1])
assert np.allclose(e["rg"].ravel(), [7, 0])

# two data columns at once; NaN ignored in the statistic
e = env("[s, g, n] = groupsummary([10 nan; 20 4; 30 6],"
        "[1; 1; 2], 'mean');")
assert np.allclose(e["s"], [[15, 4], [30, 6]])
assert np.allclose(e["g"].ravel(), [1, 2])
assert np.allclose(e["n"].ravel(), [2, 1])

# text groups (cellstr column), sorted alphabetically:
# a: 10+20=30, b: 1+3=4
e = env("[s, g, n] = groupsummary([1; 10; 3; 20],"
        "{'b'; 'a'; 'b'; 'a'}, 'sum');")
assert np.allclose(e["s"].ravel(), [30, 4])
assert [row[0] for row in e["g"].data] == ["a", "b"]
assert np.allclose(e["n"].ravel(), [2, 2])

# two-key grouping (groupvars matrix, one column per key):
# (1,1):10, (1,2):(20+40)/2=30, (2,1):30; BG is a cell array
# holding one column per grouping variable
e = env("[s, g, n] = groupsummary([10; 20; 30; 40],"
        "[1 1; 1 2; 2 1; 1 2], 'mean');")
assert np.allclose(np.column_stack(
    [c.ravel() for c in e["g"].flat_column_major()]),
    [[1, 1], [1, 2], [2, 1]])
assert np.allclose(e["s"].ravel(), [10, 30, 30])
assert np.allclose(e["n"].ravel(), [1, 2, 1])

errs = 0
for bad in ("b = discretize([1 2], [0 0 1]);",          # edges not incr
            "b = discretize([1 2], 0);",                # nbins < 1
            "b = discretize([1 2], [0 1], 'IncludedEdge', 'middle');",
            "[s, g] = groupsummary([10; 20], [1; 1; 2], 'mean');",
            "[s, g] = groupsummary([10; 20], [1; 2], 'count');"):
    try:
        run_source(bad)
    except EvalError:
        errs += 1
assert errs == 5, errs

print("phase194 discretize/groupsummary: all tests passed")
