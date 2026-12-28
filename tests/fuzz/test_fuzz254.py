#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 254 guard: GRAPH family.

Witness: fuzz254_scratch.py -- seeded differential fuzz
(seeds 254254/2718/42) vs scipy.sparse.csgraph, brute-force
enumeration, NumPy eigensolvers and the documented MathWorks
contract.  Before ext_fuzz254: 132/8,928 mismatches, all in
classes D1-D9 catalogued in ext_fuzz254.py.  After: 42/15,184
(the scratch gains the new-function sections), every remaining
mismatch a catalogued D2-D8 defect in core/phase files that an
ext_fuzz module cannot override; coordinator closes via
ext_compat254 or the phase files.  TestGraphGreen pins exact
behaviour (including the 30 names D1 added);
TestCoreDefects254 encodes the documented behaviour per
catalogued class as expectedFailure until closed.
"""
import unittest

import numpy as np

import mr


def val(src, var="x"):
    return np.asarray(mr.run_source(src).env[var])


class TestGraphGreen(unittest.TestCase):
    def test_builders_and_degree(self):
        np.testing.assert_allclose(
            val("A=graph([1 2],[2 3],[5 7]);x=A;"),
            [[0, 5, 0], [5, 0, 7], [0, 7, 0]])
        np.testing.assert_allclose(
            val("A=digraph([1 2],[2 3],[5 7]);x=A;"),
            [[0, 5, 0], [0, 0, 7], [0, 0, 0]])
        # self-loop counts twice (undirected), once in/out
        np.testing.assert_allclose(
            val("x=degree([1 1 0;1 0 1;0 1 0]);").ravel(), [3, 2, 1])
        np.testing.assert_allclose(
            val("x=indegree([1 1 0;0 0 1;0 0 0]);").ravel(), [1, 1, 1])
        np.testing.assert_allclose(
            val("x=outdegree([1 1 0;0 0 1;0 0 0]);").ravel(), [2, 1, 0])
        np.testing.assert_allclose(
            val("x=degree([0 1 0;1 0 1;0 1 0],2);").ravel(), [2])

    def test_distances_nearest(self):
        np.testing.assert_allclose(
            val("x=distances([0 2 9;2 0 1;9 1 0]);"),
            [[0, 2, 3], [2, 0, 1], [3, 1, 0]])
        np.testing.assert_allclose(
            val("x=distances([0 2 9;2 0 1;9 1 0],1,3);").ravel(), [3])
        np.testing.assert_allclose(
            val("x=distances([0 2 9;2 0 1;9 1 0],'Method',"
                "'unweighted');"),
            [[0, 1, 1], [1, 0, 1], [1, 1, 0]])
        # negative edges, no negative cycle
        np.testing.assert_allclose(
            val("x=distances([0 1 0;0 0 -2;0 0 0],1,3);").ravel(), [-1])
        with self.assertRaises(Exception):
            val("x=distances([0 1;0 0],'Method','positive');"
                "x=distances([0 -1;0 0],'Method','positive');")
        np.testing.assert_allclose(
            val("[nd,dd]=nearest([0 1 9;1 0 1;9 1 0],1,2);x=nd;")
            .ravel(), [2, 3])

    def test_traversal_and_neighbours(self):
        A = "[0 1 1 0;0 0 1 0;0 0 0 1;0 0 0 0]"
        np.testing.assert_allclose(
            val(f"x=bfsearch({A},1);").ravel(), [1, 2, 3, 4])
        np.testing.assert_allclose(
            val(f"x=dfsearch({A},1);").ravel(), [1, 2, 3, 4])
        np.testing.assert_allclose(
            val(f"x=successors({A},1);").ravel(), [2, 3])
        np.testing.assert_allclose(
            val(f"x=predecessors({A},3);").ravel(), [1, 2])
        np.testing.assert_allclose(
            val("x=neighbors([0 1 0;1 0 1;0 1 0],2);").ravel(), [1, 3])
        np.testing.assert_allclose(
            val("x=bfsearch([0 1 0 0;0 0 0 0;0 0 0 1;0 0 0 0],1,"
                "'Restart',true);").ravel(), [1, 2, 3, 4])

    def test_structure(self):
        np.testing.assert_allclose(val("x=numnodes(eye(4));").ravel(), [4])
        np.testing.assert_allclose(
            val("x=numedges([0 1 0;1 0 1;0 1 0]);").ravel(), [2])
        np.testing.assert_allclose(
            val("x=numedges([0 1 1;0 0 1;0 0 0]);").ravel(), [3])
        np.testing.assert_allclose(
            val("x=adjacency([0 5;0 0]);"), [[0, 1], [0, 0]])
        np.testing.assert_allclose(
            val("x=adjacency([0 5;0 0],'weighted');"), [[0, 5], [0, 0]])
        np.testing.assert_allclose(
            val("x=incidence([0 1 0;1 0 1;0 1 0]);"),
            [[1, 0], [1, 1], [0, 1]])
        np.testing.assert_allclose(
            val("x=laplacian([0 1 0;1 0 1;0 1 0]);"),
            [[1, -1, 0], [-1, 2, -1], [0, -1, 1]])
        np.testing.assert_allclose(
            val("x=subgraph([0 1 9;1 0 1;9 1 0],[1 3]);"),
            [[0, 9], [9, 0]])
        np.testing.assert_allclose(
            val("[C,bins,sizes]=condensation([0 1 0;1 0 1;0 0 0]);"
                "x=[C(1,2) bins sizes];").ravel(),
            [1, 1, 1, 2, 2, 1])

    def test_paths_cut_cycles_iso(self):
        np.testing.assert_allclose(
            val("p=allpaths([0 1 1;0 0 1;0 0 0],1,3);x=numel(p);")
            .ravel(), [2])
        np.testing.assert_allclose(
            val("[mf,cs,ct]=mincut([0 3 2;3 0 2;2 2 0],1,3);x=mf;")
            .ravel(), [4])
        np.testing.assert_allclose(
            val("c=cyclebasis([0 1 1;1 0 1;1 1 0]);x=numel(c);")
            .ravel(), [1])
        self.assertTrue(bool(val(
            "x=isisomorphic([0 1 0;1 0 1;0 1 0],"
            "[0 0 1;0 0 1;1 1 0]);").ravel()[0]))
        self.assertFalse(bool(val(
            "x=isisomorphic([0 1 1;1 0 1;1 1 0],"
            "[0 1 0;1 0 1;0 1 0]);").ravel()[0]))

    def test_mutators(self):
        np.testing.assert_allclose(
            val("B=addedge(zeros(3),1,3,7);x=B(1,3)+B(3,1);").ravel(),
            [14])
        np.testing.assert_allclose(
            val("B=rmedge([0 1;1 0],1,2);x=sum(B(:));").ravel(), [0])
        np.testing.assert_allclose(
            val("B=addnode([0 1;1 0],2);x=size(B,1);").ravel(), [4])
        np.testing.assert_allclose(
            val("B=rmnode([0 1 9;1 0 1;9 1 0],2);x=B;"),
            [[0, 9], [9, 0]])
        np.testing.assert_allclose(
            val("x=findedge([0 5;0 0],1,2);").ravel(), [1])  # step 341: documented edge ID, was weight
        np.testing.assert_allclose(
            val("E=inedges([0 1 1;0 0 1;0 0 0],3);x=E;"),
            [[1, 3], [2, 3]])
        np.testing.assert_allclose(
            val("E=outedges([0 1 1;0 0 1;0 0 0],1);x=E;"),
            [[1, 2], [1, 3]])

    def test_existing_family_exact(self):
        # pins from the fuzz green sections
        np.testing.assert_allclose(
            val("[d,p]=shortestpath([0 1 5;1 0 1;5 1 0],1,3);x=[d p];"),
            [[0, 1, 2, 1, 2, 3]])
        np.testing.assert_allclose(
            val("[b,s]=conncomp([0 1 0;0 0 0;0 0 0]);x=[b s];").ravel(),
            [1, 1, 2, 2, 1])
        np.testing.assert_allclose(
            val("x=centrality([0 1 0;1 0 1;0 1 0],'betweenness');")
            .ravel(), [0, 1, 0])
        np.testing.assert_allclose(
            val("[T,total]=minspantree([0 1 4;1 0 2;4 2 0]);x=total;")
            .ravel(), [3])
        np.testing.assert_allclose(
            val("x=maxflow([0 3 2;0 0 2;0 0 0],1,3);").ravel(), [4])


class TestCoreDefects254(unittest.TestCase):
    def test_d2_centrality_degree_selfloop(self):
        np.testing.assert_allclose(
            val("x=centrality([1 1 0;1 0 1;0 1 0],'degree');").ravel(),
            [3, 2, 1])

    def test_d3_centrality_kinds(self):
        for kind in ("indegree", "outdegree", "hubs", "authorities"):
            val(f"x=centrality([0 1 1;0 0 1;0 0 0],'{kind}',"
                "'Directed',true);")

    @unittest.expectedFailure  # D4, mr.py ie_mst / ext_phase193/256
    def test_d4_mst_zero_negative(self):
        np.testing.assert_allclose(
            val("[T,total]=minspantree([0 0 5;0 0 1;5 1 0]);x=total;")
            .ravel(), [1])
        np.testing.assert_allclose(
            val("[T,total]=minspantree([0 -4 5;-4 0 1;5 1 0]);x=total;")
            .ravel(), [-3])

    def test_d5_floyd_negative_selfloop(self):
        with self.assertRaises(Exception):
            val("x=floyd([-2 1;1 0]);")

    @unittest.expectedFailure  # D6, ext_phase339
    def test_d6_astar_inconsistent_heuristic(self):
        np.testing.assert_allclose(
            val("[d,p]=astarpath([0 1 3 inf;inf 0 1 12;"
                "inf inf 0 10;inf inf inf 0],1,4,[12 11 0 0]);x=d;")
            .ravel(), [12])

    def test_d7_daglongestpath_zero_diagonal(self):
        np.testing.assert_allclose(
            val("[d,p]=daglongestpath([0 3;inf 0]);x=d;").ravel(), [3])

    def test_d8_toposort_negative_entry(self):
        np.testing.assert_allclose(
            val("x=toposort([0 -1;0 0]);").ravel(), [1, 2])


if __name__ == "__main__":
    unittest.main()
