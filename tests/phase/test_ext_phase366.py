#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Phase 366 tests: inner/outer table joins, hand-checked rows."""
import math

from mr import run_source, EvalError


def val(src, var="x"):
    return run_source(src).env[var]


def num(src):
    return float(val(src)[0, 0])


def expect_error(src):
    try:
        run_source(src)
    except EvalError:
        return
    raise AssertionError(f"expected EvalError: {src}")

setup = ("A = table([1;2;3],[10;20;30],'VariableNames',{'id','v'}); "
         "B = table([2;3;4],[200;300;400],'VariableNames',{'id','w'}); ")
# inner: ids 2,3 with v and w paired
src = setup + "T = innerjoin(A,B); "
assert list(val(src + "x=T.id;").ravel()) == [2, 3]
assert list(val(src + "x=T.v;").ravel()) == [20, 30]
assert list(val(src + "x=T.w;").ravel()) == [200, 300]
# outer: ids 1,2,3,4; NaN where a side is missing.
# Step 361 documented contract: default outerjoin keeps the key
# split as id_Tleft/id_Tright; 'MergeKeys',true merges it.
src = setup + "T = outerjoin(A,B,'Keys','id','MergeKeys',true); "
assert list(val(src + "x=T.id;").ravel()) == [1, 2, 3, 4]
src = setup + "T = outerjoin(A,B,'Keys','id'); "
assert list(val(src + "x=T.id_Tleft;").ravel())[0] == 1
assert list(val(src + "x=T.id_Tright;").ravel())[3] == 4
v = val(src + "x=T.v;").ravel()
w = val(src + "x=T.w;").ravel()
assert v[0] == 10 and math.isnan(w[0])
assert v[1] == 20 and w[1] == 200
assert math.isnan(v[3]) and w[3] == 400
# duplicate keys multiply rows: 2 left x 2 right on id=1 -> 4 rows
setup2 = ("A = table([1;1],[1;2],'VariableNames',{'id','v'}); "
          "B = table([1;1],[3;4],'VariableNames',{'id','w'}); ")
src = setup2 + "T = innerjoin(A,B); "
assert num(src + "x=height(T);") == 4
assert list(val(src + "x=T.v;").ravel()) == [1, 1, 2, 2]
assert list(val(src + "x=T.w;").ravel()) == [3, 4, 3, 4]
# clashing non-key names get suffixes; text key + text fill
setup3 = ("A = table({'a';'b'},[1;2],'VariableNames',{'k','v'}); "
          "B = table({'b';'c'},[9;8],'VariableNames',{'k','v'}); ")
src = setup3 + "T = outerjoin(A,B,'Keys','k'); "
assert list(val(src + "x=T.v_Tleft;").ravel())[1] == 2
assert math.isnan(list(val(src + "x=T.v_Tleft;").ravel())[2])
assert list(val(src + "x=T.v_Tright;").ravel())[2] == 8
expect_error(setup + "T = innerjoin(A,B,'Keys','nope');")
expect_error("T = innerjoin([1 2],[3 4]);")
expect_error("A=table([1],'VariableNames',{'a'}); "
             "B=table([1],'VariableNames',{'b'}); T=innerjoin(A,B);")
print("phase 366 innerjoin/outerjoin: all tests passed")
