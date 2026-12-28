#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 214 guard: sorting family (sort, sortrows,
issorted, issortedrows, topkrows, mink, maxk).

Witness: fuzz_214.py, seeded differential fuzz against
NumPy stable argsort + documented MathWorks contract --
2,040 cases on each of seeds 214214/2718/42, mismatches
441/425/415 (1,280/6,120).  The ordinary numeric/text
contract is exact (sort real 0/660, sort complex 0/540,
sortrows numeric 0/600, ties stable, NaN placement,
ComparisonMethod, dim, empty numeric shapes, error
contract: 0 mismatches); every mismatch is a core mr.py
defect an ext module cannot override (the loader raises
on a name collision), classified in ext_fuzz214.py.

TestSortingGreen pins the correct behaviour.
TestCoreDefects214 encodes the correct MATLAB behaviour
per defect class (red until the coordinator patches
mr.py):
  1. String-scalar options in sort/sortrows.
  2. sortrows string/categorical/datetime input.
  3. sortrows table MissingPlacement/ComparisonMethod.
  4. issorted string/categorical/datetime/duration.
  5. issorted empty input.
  6. issorted 'rows' column/direction/name-values.
  7. issortedrows cell direction, ComparisonMethod.
  8. issortedrows cellstr/string/categorical/table/
     datetime input.
  9. issortedrows missing key with several missing.
 10. mink/maxk/topkrows 'abs' phase tie-break.
 11. Phase -pi normalised to pi.
 12. k = 0, topkrows cell broadcast, issortedrows
     negative column + direction, sort dim Inf.
 13. mink/maxk datetime/duration.
 14. Sparse sort/sortrows/topkrows.
 15. Empty cell/string shape preserved.
 16. topkrows text descending with missing first row.
"""
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


class TestSortingGreen(unittest.TestCase):
    def test_sort_numeric(self):
        e = env("[B,I]=sort([3 NaN 1 3],'descend');")
        self.assertTrue(np.isnan(e["B"][0, 0]))
        self.assertTrue(np.allclose(e["B"][0, 1:], [3, 3, 1]))
        self.assertTrue(np.allclose(e["I"], [[2, 1, 4, 3]]))
        e = env("[B,I]=sort([3 1;2 4],2,'MissingPlacement',"
                "'first');")
        self.assertTrue(np.allclose(e["B"], [[1, 3], [2, 4]]))
        e = env("[B,I]=sort([-2 2],'ComparisonMethod','abs');")
        self.assertTrue(np.allclose(e["B"], [[2, -2]]))
        e = env("[B,I]=sort([1+2i 2+1i -1i]);")
        self.assertTrue(np.allclose(e["I"], [[3, 2, 1]]))
        e = env("[B,I]=sort([3 1],3);")
        self.assertTrue(np.allclose(e["B"], [[3, 1]]))
        self.assertTrue(np.allclose(e["I"], [[1, 1]]))

    def test_sort_text(self):
        e = env("[B,I]=sort({'b','a','b'},'descend');")
        self.assertTrue(np.allclose(e["I"], [[1, 3, 2]]))
        e = env('[B,I]=sort(["b";missing;"a"],'
                "'MissingPlacement','first');")
        self.assertTrue(np.allclose(e["I"], [[2], [3], [1]]))
        e = env("C=categorical({'b';'a';'x'},{'a','b'});"
                "[B,I]=sort(C);")
        self.assertTrue(np.allclose(e["I"], [[2], [1], [3]]))
        e = env("[B,I]=sort([true false true],'descend');")
        self.assertTrue(np.allclose(e["I"], [[1, 3, 2]]))

    def test_sortrows_issortedrows(self):
        e = env("[B,I]=sortrows([2 1;1 9;2 0],[1 2],"
                "{'ascend','descend'});")
        self.assertTrue(np.allclose(e["I"], [[2], [1], [3]]))
        e = env("[B,I]=sortrows([NaN 1;2 3],-1);")
        self.assertTrue(np.allclose(e["I"], [[1], [2]]))
        self.assertTrue(env("x=issortedrows([1 9;2 0]);")
                        ["x"][0, 0])
        self.assertTrue(env("x=issorted([1;2;NaN]);")
                        ["x"][0, 0])
        self.assertFalse(env("x=issorted([1;1],"
                             "'strictascend');")["x"][0, 0])
        self.assertTrue(env("x=issorted([3;2;1],"
                            "'monotonic');")["x"][0, 0])

    def test_mink_maxk_topkrows(self):
        e = env("[B,I]=mink([3 NaN 1],3);")
        self.assertTrue(np.allclose(e["I"], [[3, 1, 2]]))
        e = env("[B,I]=maxk([3 1;2 4],5);")
        self.assertTrue(np.allclose(e["B"], [[3, 4], [2, 1]]))
        e = env("[B,I]=topkrows([1 9;3 0;2 5],2);")
        self.assertTrue(np.allclose(e["I"], [[2], [3]]))
        e = env("[B,I]=topkrows([NaN 1;2 3],2,1,'ascend');")
        self.assertTrue(np.allclose(e["I"], [[2], [1]]))

    def test_errors(self):
        for src in ("[B,I]=sort([3 1],0);",
                    "[B,I]=sort([3 1],'bogus');",
                    "[B,I]=sortrows([3 1;1 2],-1,'descend');",
                    "[B,I]=sortrows([3 1;1 2],[1 2],"
                    "{'descend'});",
                    "x=issorted([1;2],0);",
                    "[B,I]=mink([3 1],-1);",
                    "[B,I]=topkrows([3 1;1 2],1,-1);"):
            with self.assertRaises(mr.EvalError, msg=src):
                mr.run_source(src)


class TestCoreDefects214(unittest.TestCase):
    def test_1_string_options_sort_sortrows(self):
        e = env('[B,I]=sort([3 1],"descend");')
        self.assertTrue(np.allclose(e["B"], [[3, 1]]))
        e = env('[B,I]=sort([3 NaN 1],\'MissingPlacement\','
                '"first");')
        self.assertTrue(np.isnan(e["B"][0, 0]))
        e = env('[B,I]=sortrows([3 1;1 2],"descend");')
        self.assertTrue(np.allclose(e["I"], [[1], [2]]))
        e = env('[B,I]=sortrows([3 1;1 2],1,{"descend"});')
        self.assertTrue(np.allclose(e["I"], [[1], [2]]))

    def test_2_sortrows_typed_input(self):
        e = env('[B,I]=sortrows(["b";"a"]);')
        self.assertTrue(np.allclose(e["I"], [[2], [1]]))
        e = env("C=categorical({'b';'a'},{'a','b'});"
                "[B,I]=sortrows(C);")
        self.assertTrue(np.allclose(e["I"], [[2], [1]]))
        e = env("[B,I]=sortrows(datetime(2024,1,[3;1]));")
        self.assertTrue(np.allclose(e["I"], [[2], [1]]))

    def test_3_sortrows_table_name_values(self):
        e = env("T=table([NaN;1;2]);[B,I]=sortrows(T,"
                "'MissingPlacement','first');")
        self.assertTrue(np.allclose(e["I"], [[1], [2], [3]]))
        e = env("T=table([-2;1]);[B,I]=sortrows(T,'Var1',"
                "'ascend','ComparisonMethod','abs');")
        self.assertTrue(np.allclose(e["I"], [[2], [1]]))

    def test_4_issorted_typed_input(self):
        self.assertTrue(env('x=issorted(["a";"b"]);')
                        ["x"][0, 0])
        self.assertTrue(env(
            "x=issorted(categorical({'a';'b'},{'a','b'}));")
            ["x"][0, 0])
        self.assertTrue(env(
            "x=issorted(datetime(2024,1,[1;3]));")["x"][0, 0])
        self.assertFalse(env("x=issorted(hours([3;1]));")
                         ["x"][0, 0])

    def test_5_issorted_empty(self):
        self.assertTrue(env("x=issorted(zeros(0,1));")
                        ["x"][0, 0])
        self.assertTrue(env("x=issorted([]);")["x"][0, 0])
        self.assertTrue(env("x=issorted(zeros(1,0),2);")
                        ["x"][0, 0])

    def test_6_issorted_rows_mode(self):
        self.assertTrue(env("x=issorted([2 1;1 2],'rows',2);")
                        ["x"][0, 0])
        self.assertTrue(env(
            "x=issorted([2 2;1 1],'rows',1,'descend');")
            ["x"][0, 0])
        self.assertTrue(env(
            "x=issorted([NaN;1],'rows','MissingPlacement',"
            "'first');")["x"][0, 0])

    def test_7_issortedrows_cell_and_comparison(self):
        self.assertTrue(env(
            "x=issortedrows([3;1],1,{'descend'});")["x"][0, 0])
        self.assertTrue(env(
            "x=issortedrows([1+2i;2+1i],'ComparisonMethod',"
            "'real');")["x"][0, 0])
        self.assertFalse(env(
            "x=issortedrows([1+2i;2+1i],'ComparisonMethod',"
            "'abs');")["x"][0, 0])

    def test_8_issortedrows_typed_input(self):
        self.assertTrue(env("x=issortedrows({'a';'b'});")
                        ["x"][0, 0])
        self.assertTrue(env('x=issortedrows(["a";"b"]);')
                        ["x"][0, 0])
        self.assertTrue(env(
            "x=issortedrows(categorical({'a';'b'},"
            "{'a','b'}));")["x"][0, 0])
        self.assertTrue(env(
            "T=table([1;2]);x=issortedrows(T);")["x"][0, 0])
        self.assertTrue(env(
            "x=issortedrows(datetime(2024,1,[1;3]));")
            ["x"][0, 0])

    def test_9_issortedrows_missing_key(self):
        self.assertTrue(env(
            "x=issortedrows([NaN NaN;NaN 1;2 0],"
            "'MissingPlacement','first');")["x"][0, 0])

    def test_10_abs_phase_tie(self):
        e = env("[B,I]=mink([-2 2],2,'ComparisonMethod',"
                "'abs');")
        self.assertTrue(np.allclose(e["B"], [[2, -2]]))
        e = env("[B,I]=maxk([-2 2],2,'ComparisonMethod',"
                "'abs');")
        self.assertTrue(np.allclose(e["B"], [[-2, 2]]))
        e = env("[B,I]=topkrows([-2;2],2,1,'ascend',"
                "'ComparisonMethod','abs');")
        self.assertTrue(np.allclose(e["I"], [[2], [1]]))

    def test_11_neg_pi_phase(self):
        e = env("[B,I]=mink([complex(-1,-0) exp(3i) 0],3);")
        self.assertTrue(np.allclose(e["I"], [[3, 2, 1]]))
        self.assertTrue(env(
            "x=issorted([exp(3i);complex(-1,-0)]);")
            ["x"][0, 0])

    def test_12_k_zero_and_friends(self):
        for src in ("[B,I]=mink([3 1],0);",
                    "[B,I]=maxk([3 1],0);",
                    "[B,I]=topkrows([3 1;1 2],0);",
                    "[B,I]=topkrows([3 1;1 2],1,[1 2],"
                    "{'descend'});",
                    "x=issortedrows([1;3],-1,'descend');",
                    "[B,I]=sort([3 1],Inf);"):
            with self.assertRaises(mr.EvalError, msg=src):
                mr.run_source(src)

    def test_13_mink_datetime_duration(self):
        e = env("[B,I]=mink(datetime(2024,1,[3;1]),1);")
        self.assertTrue(np.allclose(e["I"], [[2]]))
        e = env("[B,I]=maxk(hours([3;1]),1);")
        self.assertTrue(np.allclose(e["I"], [[1]]))

    def test_14_sparse_input(self):
        e = env("[B,I]=sort(sparse([3 0 1]));")
        self.assertTrue(np.allclose(e["I"], [[2, 3, 1]]))
        e = env("[B,I]=sortrows(sparse([2 1;1 9]));")
        self.assertTrue(np.allclose(e["I"], [[2], [1]]))
        e = env("[B,I]=topkrows(sparse([2 1;1 9]),1);")
        self.assertTrue(np.allclose(e["I"], [[1]]))

    def test_15_empty_grid_shape(self):
        e = env("[B,I]=sort(cell(0,2));")
        self.assertEqual(e["B"].shape, (0, 2))
        self.assertEqual(e["I"].shape, (0, 2))
        e = env("[B,I]=topkrows(strings(0,2),1,[1]);")
        self.assertEqual(e["B"].shape, (0, 2))

    def test_16_topkrows_text_descend_missing(self):
        e = env('[B,I]=topkrows([missing "z";"a" "y";'
                '"c" "x"],3);')
        self.assertTrue(np.allclose(e["I"], [[3], [2], [1]]))


if __name__ == "__main__":
    unittest.main()
