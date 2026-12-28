#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 338 guard: graph family, second pass.

Witness: fuzz338_scratch.py -- seeds 338338/2718/42 vs
scipy.sparse.csgraph, brute force and the documented MathWorks
contract; 37444 mismatches / 94085 elements before ext_fuzz338,
21519 / 94085 after (the 6 missing documented names added there,
15925 elements).  The catalogued core defects D1-D13 were
closed in step 341 (ext_compat341.py; scratch re-run
108 / 94085, of which 90 is the rejected minspantree
zero-edge claim pinned below and 18 is the empty
'edgetonew' edge matrix from an isolated start).
"""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import mr  # noqa: E402


def env(src):
    return mr.run_source(src).env


class TestGraphGreen338(unittest.TestCase):
    # ---------------------------------------------------- new names
    def test_new_findnode_ismultigraph(self):
        e = env("x=findnode([0 1 0;1 0 1;0 1 0],[1 3 9 0]);"
                "t=ismultigraph([0 1;1 0]);")
        np.testing.assert_array_equal(e['x'], [[1, 3, 0, 0]])
        self.assertFalse(bool(np.asarray(e['t']).ravel()[0]))
        with self.assertRaises(mr.EvalError):
            env("x=findnode([0 1;1 0],'zzz');")
        with self.assertRaises(mr.EvalError):
            env("x=ismultigraph([0 1 0;1 0 1]);")

    def test_new_reorder_flip_simplify(self):
        e = env("A=[0 5 0;0 0 7;1 0 0]; x=reordernodes(A,[3 1 2]);"
                "y=flipedge(A,1,2); z=simplify([2 5;5 3]);"
                "w=simplify([2 5;5 3],'keepselfloops');")
        np.testing.assert_array_equal(
            e['x'], [[0, 1, 0], [0, 0, 5], [7, 0, 0]])
        np.testing.assert_array_equal(
            e['y'], [[0, 0, 0], [5, 0, 7], [1, 0, 0]])
        np.testing.assert_array_equal(e['z'], [[0, 5], [5, 0]])
        np.testing.assert_array_equal(e['w'], [[2, 5], [5, 3]])
        with self.assertRaises(mr.EvalError):
            env("x=reordernodes([0 1;1 0],[1 1]);")
        with self.assertRaises(mr.EvalError):
            env("x=flipedge([0 0;0 0],1,2);")
        with self.assertRaises(mr.EvalError):
            env("x=simplify([0 1;1 0],'bogus');")

    def test_new_shortestpathtree(self):
        e = env("[T,d,p]=shortestpathtree("
                "[0 1 4 0;0 0 1 5;0 0 0 1;0 0 0 0],1);")
        np.testing.assert_array_equal(e['d'], [[0], [1], [2], [3]])
        self.assertEqual(np.count_nonzero(np.asarray(e['T'])), 3)
        path = np.asarray(e['p'].data[3][0], float).ravel()
        np.testing.assert_array_equal(path, [1, 2, 3, 4])
        e = env("[T,d]=shortestpathtree([0 9 1;0 0 1;0 0 0],1,"
                "'Method','unweighted');")
        np.testing.assert_array_equal(e['d'], [[0], [1], [1]])
        with self.assertRaises(mr.EvalError):
            env("[T,d]=shortestpathtree([0 1;0 0],9);")

    # ------------------------------------------------- clean families
    def test_clean_distances_degree_conncomp(self):
        e = env("A=[0 2 0;0 0 3;1 0 0]; D=distances(A);"
                "g=degree([1 1 0;1 0 1;0 1 0]);"
                "c=conncomp(A,'Type','strong');")
        np.testing.assert_array_equal(
            e['D'], [[0, 2, 5], [4, 0, 3], [1, 3, 0]])
        np.testing.assert_array_equal(e['g'], [[3], [2], [1]])
        self.assertEqual(len(set(np.asarray(e['c']).ravel())), 1)

    def test_clean_mst_maxflow_toposort(self):
        e = env("[T,tot]=minspantree([0 1 4;1 0 2;4 2 0]);"
                "mf=maxflow([0 3 0;0 0 2;0 0 0],1,3);"
                "o=toposort([0 1 0;0 0 1;0 0 0]);")
        self.assertEqual(float(np.asarray(e['tot']).ravel()[0]), 3)
        self.assertEqual(float(np.asarray(e['mf']).ravel()[0]), 2)
        np.testing.assert_array_equal(
            np.asarray(e['o']).ravel(), [1, 2, 3])


class TestGraphDefects338(unittest.TestCase):
    """D1-D13 in fuzz338-fa.md; closed step 341 except the
    rejected D13 zero-edge claim, still pinned."""

    def test_d1_centrality_kinds_options_selfloop(self):
        e = env("x=centrality([1 1 0;1 0 1;0 1 0],'degree');")
        np.testing.assert_array_equal(e['x'], [[3], [2], [1]])
        e = env("x=centrality([0 1;0 0],'indegree');"
                "y=centrality([0 1;1 0],'pagerank',"
                "'FollowProbability',0.5);")
        np.testing.assert_array_equal(e['x'], [[0], [1]])

    def test_d2_degree_vector(self):
        e = env("x=degree([0 1 0;1 0 1;0 1 0],[1 3]);"
                "y=indegree([0 1 0;0 0 1;1 0 0],[1 2]);")
        np.testing.assert_array_equal(e['x'], [[1], [1]])
        np.testing.assert_array_equal(e['y'], [[1], [1]])

    def test_d3_conncomp_cell(self):
        e = env("x=conncomp([0 1 0;0 0 0;0 0 0],"
                "'OutputForm','cell'); n=numel(x);")
        self.assertEqual(float(np.asarray(e['n']).ravel()[0]), 2)

    def test_d4_shortestpath_method_order(self):
        e = env("[p,d]=shortestpath([0 5 1;0 0 1;0 0 0],1,2,"
                "'Method','unweighted');")
        np.testing.assert_array_equal(
            np.asarray(e['p']).ravel(), [1, 2])
        self.assertEqual(float(np.asarray(e['d']).ravel()[0]), 1)

    def test_d5_search_events(self):
        e = env("x=bfsearch([0 1 1;0 0 1;0 0 0],1,'edgetonew');"
                "y=dfsearch([0 1 1;0 0 1;0 0 0],1,'finishnode');")
        self.assertGreaterEqual(np.asarray(e['x']).size, 1)

    def test_d6_graph_upper_lower(self):
        e = env("x=graph([0 1 2;0 0 0;0 0 0],'upper');")
        np.testing.assert_array_equal(
            e['x'], [[0, 1, 2], [1, 0, 0], [2, 0, 0]])

    def test_d7_findedge_index_rmedge_id(self):
        e = env("x=findedge([0 5 0;0 0 7;0 0 0],2,3);"
                "y=rmedge([0 5;5 0],1);")
        self.assertEqual(float(np.asarray(e['x']).ravel()[0]), 2)
        np.testing.assert_array_equal(e['y'], [[0, 0], [0, 0]])

    def test_d8_subgraph_logical(self):
        e = env("x=subgraph([0 1 0;1 0 1;0 1 0],"
                "[true false true]);")
        np.testing.assert_array_equal(e['x'], [[0, 0], [0, 0]])

    def test_d9_nearest_method(self):
        e = env("[x,d]=nearest([0 1 5;0 0 1;0 0 0],1,1,"
                "'Method','unweighted');")
        np.testing.assert_array_equal(
            np.asarray(e['x']).ravel(), [2, 3])

    def test_d10_minspantree_type_pred(self):
        e = env("[T,p]=minspantree([0 1 0;1 0 0;0 0 0],"
                "'Type','forest');")
        self.assertEqual(np.asarray(e['p']).size, 3)

    def test_d11_toposort_order_negative(self):
        e = env("x=toposort([0 1;0 0],'Order','stable');"
                "y=toposort([0 -1;0 0]);")
        np.testing.assert_array_equal(
            np.asarray(e['y']).ravel(), [1, 2])

    def test_d12_isisomorphic_perm(self):
        e = env("[tf,p]=isisomorphic([0 1;1 0],[0 1;1 0]);")
        self.assertEqual(np.asarray(e['p']).size, 2)

    def test_d13_old_catalogue(self):
        with self.assertRaises(mr.EvalError):
            env("x=floyd([-2 1;1 0]);")
        e = env("x=daglongestpath([0 3;inf 0]);")
        self.assertEqual(float(np.asarray(e['x']).ravel()[0]), 3)

    @unittest.expectedFailure  # rejected step 341: 0 is no edge
    def test_d13_mst_zero_edge_rejected(self):
        e = env("[T,tot]=minspantree([0 0 5;0 0 1;5 1 0]);")
        self.assertEqual(float(np.asarray(e['tot']).ravel()[0]), 1)


if __name__ == '__main__':
    unittest.main()
