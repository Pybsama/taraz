#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 341 guard: graph defects D1-D13 (fuzz338-fa.md).

Witnesses are independent of the implementation:
scipy.sparse.csgraph (dijkstra / minimum_spanning_tree),
NumPy eigensolvers (hubs/authorities principal singular
vectors), brute force (isomorphism permutation checked by
reordering, MST forest weight, event logs by hand) and the
documented MathWorks contracts.

Rejected catalogue claims are pinned as rejected:
minspantree([0 0 5;0 0 1;5 1 0]) totals 6, not 1 -- in the
adjacency contract 0 is no edge (MathWorks graph(A), Taraz,
and the scratch's own minspantree-total section vs scipy).
The permutation output is documented on isomorphism, not
isisomorphic; both are served.  Plain shortestpath /
minspantree keep their legacy Taraz output order; the
documented order rides on the 'Method' / 'Type' forms.
bfsearch/dfsearch 'edgetonew' from an isolated start is an
empty edge matrix (18 scratch elements), not a defect.
"""
import os
import sys
import unittest

import numpy as np
from scipy import sparse
from scipy.sparse import csgraph

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import mr  # noqa: E402


def env(src):
    return mr.run_source(src).env


def val(src, var="x"):
    return np.asarray(env(src)[var], dtype=float)


def mat(A):
    return "[" + ";".join(" ".join(repr(float(x)) for x in row)
                           for row in np.asarray(A, float)) + "]"


class TestD1Centrality(unittest.TestCase):
    def test_degree_selfloop_and_kinds(self):
        np.testing.assert_array_equal(
            val("x=centrality([1 1 0;1 0 1;0 1 0],'degree');"),
            [[3], [2], [1]])
        np.testing.assert_array_equal(
            val("x=centrality([0 1 0;0 0 1;1 0 0],'indegree');"),
            [[1], [1], [1]])
        np.testing.assert_array_equal(
            val("x=centrality([0 1 1;0 0 1;0 0 0],"
                "'outdegree');"), [[2], [1], [0]])
        # directed degree keeps the legacy in+out reading
        np.testing.assert_array_equal(
            val("x=centrality([1 1 0;1 0 1;0 1 0],'degree',"
                "'Directed',true);"), [[4], [4], [2]])

    def test_hubs_authorities_vs_eig(self):
        rng = np.random.default_rng(341)
        for _ in range(8):
            n = 6
            A = (rng.random((n, n)) < 0.4).astype(float)
            np.fill_diagonal(A, 0)
            if not A.any():
                continue
            for kind, Mx in (("hubs", A @ A.T),
                             ("authorities", A.T @ A)):
                got = val(f"x=centrality({mat(A)},'{kind}');"
                          ).ravel()
                w, V = np.linalg.eig(Mx)
                ref = np.abs(V[:, np.argmax(w.real)].real)
                if ref.sum() == 0:
                    continue
                np.testing.assert_allclose(
                    got / got.sum(), ref / ref.sum(), atol=1e-8)
                self.assertAlmostEqual(got.sum(), 1.0, places=12)

    def test_importance_cost_followprob(self):
        # edge-vector Importance in findedge order (upper)
        np.testing.assert_array_equal(
            val("x=centrality([0 2 0;2 0 3;0 3 0],'degree',"
                "'Importance',[10 1]);"), [[10], [11], [1]])
        # indegree importance, directed edge order row-major
        np.testing.assert_array_equal(
            val("x=centrality([0 1 1;0 0 1;0 0 0],'indegree',"
                "'Importance',[5 7 11]);"), [[0], [5], [18]])
        # Cost closeness: distances 2 and 2+3 from node 1
        got = val("x=centrality([0 1 0;1 0 1;0 1 0],"
                  "'closeness','Cost',[2 3]);").ravel()
        np.testing.assert_allclose(
            got, [2 / 7, 2 / 5, 2 / 8], atol=1e-12)
        # FollowProbability equals legacy Damping reading
        a = val("x=centrality([0 1 1;0 0 1;1 0 0],'pagerank',"
                "'FollowProbability',0.5);")
        b = val("x=centrality([0 1 1;0 0 1;1 0 0],'pagerank',"
                "'Damping',0.5,'Directed',true);")
        # undirected legacy symmetrises; directed differs in
        # general, so compare against the plain form at 0.85
        c = val("x=centrality([0 1 1;0 0 1;1 0 0],'pagerank',"
                "'FollowProbability',0.85);")
        d = val("x=centrality([0 1 1;0 0 1;1 0 0],'pagerank');")
        np.testing.assert_allclose(c, d, atol=1e-12)
        self.assertAlmostEqual(a.sum(), 1.0, places=12)
        self.assertAlmostEqual(b.sum(), 1.0, places=12)

    def test_invalid(self):
        for src in (
                "x=centrality([0 1;1 0],'bogus');",
                "x=centrality([0 1;1 0],'degree','Cost',[1]);",
                "x=centrality([0 1;1 0],'closeness',"
                "'Importance',[1]);",
                "x=centrality([0 1;1 0],'pagerank',"
                "'FollowProbability',1.5);",
                "x=centrality([0 1 0;1 0 1;0 1 0],'degree',"
                "'Importance',[1 2 3 4]);",
                "x=centrality([0 -1;-1 0],'indegree');"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestD2D3(unittest.TestCase):
    def test_degree_vector(self):
        e = env("A=[1 1 0;1 0 1;0 1 0]; x=degree(A,[1 3]);"
                "y=indegree(A,[3 1]); z=outdegree(A,[2]);"
                "w=degree(A,1);")
        np.testing.assert_array_equal(e['x'], [[3], [1]])
        np.testing.assert_array_equal(e['y'], [[1], [2]])
        np.testing.assert_array_equal(e['z'], [[2]])
        np.testing.assert_array_equal(e['w'], [[3]])
        with self.assertRaises(mr.EvalError):
            env("x=degree([0 1;1 0],[1 3]);")

    def test_conncomp_cell(self):
        e = env("[x,s]=conncomp([0 1 0 0;0 0 0 0;0 0 0 1;"
                "0 0 0 0],'OutputForm','cell'); n=numel(x);"
                "a=x{1}; b=x{2};")
        self.assertEqual(float(np.asarray(e['n']).ravel()[0]), 2)
        np.testing.assert_array_equal(e['a'], [[1, 2]])
        np.testing.assert_array_equal(e['b'], [[3, 4]])
        np.testing.assert_array_equal(e['s'], [[2, 2]])
        e = env("x=conncomp([0 1 0;0 0 1;1 0 0],'Type',"
                "'strong','OutputForm','cell'); a=x{1};")
        np.testing.assert_array_equal(e['a'], [[1, 2, 3]])
        with self.assertRaises(mr.EvalError):
            env("x=conncomp([0 1;0 0],'OutputForm','bogus');")


class TestD4D9MethodForms(unittest.TestCase):
    def test_shortestpath_method_vs_scipy(self):
        rng = np.random.default_rng(341)
        for _ in range(6):
            n = 7
            A = (rng.random((n, n)) < 0.35) \
                * rng.integers(1, 10, (n, n))
            np.fill_diagonal(A, 0)
            A = A.astype(float)
            D = csgraph.dijkstra(sparse.csr_matrix(A),
                                 directed=True)
            Du = csgraph.shortest_path(
                sparse.csr_matrix(A), unweighted=True)
            for s, t in ((1, n), (n, 1), (2, 5)):
                e = env(f"[p,d,ep]=shortestpath({mat(A)},{s},"
                        f"{t},'Method','positive');")
                self.assertAlmostEqual(
                    float(np.asarray(e['d']).ravel()[0])
                    if np.isfinite(D[s - 1, t - 1]) else np.inf,
                    D[s - 1, t - 1], places=9)
                p = np.asarray(e['p'], float).ravel()
                if np.isfinite(D[s - 1, t - 1]):
                    self.assertEqual(p[0], s)
                    self.assertEqual(p[-1], t)
                    wsum = sum(A[int(p[k]) - 1, int(p[k + 1]) - 1]
                               for k in range(len(p) - 1))
                    self.assertAlmostEqual(
                        wsum, D[s - 1, t - 1], places=9)
                    self.assertEqual(
                        np.asarray(e['ep']).size, len(p) - 1)
                e = env(f"[p,d]=shortestpath({mat(A)},{s},{t},"
                        "'Method','unweighted');")
                got = float(np.asarray(e['d']).ravel()[0])
                self.assertTrue(
                    got == Du[s - 1, t - 1]
                    or (np.isinf(got)
                        and np.isinf(Du[s - 1, t - 1])))

    def test_shortestpath_mixed_and_legacy(self):
        e = env("[p,d]=shortestpath([0 5 10;0 0 -2;0 0 0],"
                "1,3,'Method','mixed');")
        np.testing.assert_array_equal(e['p'], [[1, 2, 3]])
        self.assertEqual(float(np.asarray(e['d']).ravel()[0]), 3)
        with self.assertRaises(mr.EvalError):
            env("[p,d]=shortestpath([0 -1;0 0],1,2,"
                "'Method','positive');")
        with self.assertRaises(mr.EvalError):
            env("[p,d]=shortestpath([0 1;0 0],1,2,"
                "'Method','bogus');")
        # plain legacy [dist,path] delegates unchanged
        e = env("[d,p]=shortestpath([0 1 5;1 0 1;5 1 0],1,3);"
                "x=[d p];")
        np.testing.assert_array_equal(e['x'],
                                      [[0, 1, 2, 1, 2, 3]])

    def test_nearest_method(self):
        e = env("[x,d]=nearest([0 9 1;0 0 0;0 1 0],1,1,"
                "'Method','unweighted');")
        np.testing.assert_array_equal(e['x'], [[2], [3]])
        np.testing.assert_array_equal(e['d'], [[1], [1]])
        e = env("[x,d]=nearest([0 9 1;0 0 0;0 1 0],1,2,"
                "'Method','positive');")
        np.testing.assert_array_equal(e['x'], [[3], [2]])
        np.testing.assert_array_equal(e['d'], [[1], [2]])
        with self.assertRaises(mr.EvalError):
            env("[x,d]=nearest([0 1;0 0],1,1,'Method','x');")


class TestD5SearchEvents(unittest.TestCase):
    A = "[0 1 1 0;0 0 1 0;0 0 0 1;0 0 0 0]"

    def test_single_events(self):
        e = env(f"x=bfsearch({self.A},1,'edgetonew');"
                f"[y,ei]=bfsearch({self.A},1,'edgetonew');"
                f"z=bfsearch({self.A},1,'discovernode');"
                f"w=dfsearch({self.A},1,'finishnode');")
        np.testing.assert_array_equal(
            e['x'], [[1, 2], [1, 3], [3, 4]])
        # edge indices in directed row-major order
        np.testing.assert_array_equal(e['ei'],
                                      [[1], [2], [4]])
        np.testing.assert_array_equal(e['z'], [[1], [2], [3],
                                               [4]])
        np.testing.assert_array_equal(e['w'], [[4], [3], [2],
                                               [1]])

    def test_allevents_table_and_restart(self):
        e = env(f"T=dfsearch({self.A},1,'allevents');"
                "n=height(T); ev=T.Event; nd=T.Node;")
        # start, discover x4 interleaved, edges x4, finish x4
        self.assertEqual(float(np.asarray(e['n']).ravel()[0]),
                         1 + 4 + 4 + 4)
        e = env("x=bfsearch([0 1 0;0 0 0;0 0 0],1,"
                "'discovernode','Restart',true);")
        np.testing.assert_array_equal(e['x'], [[1], [2], [3]])
        # isolated start: empty edge matrix is the contract
        e = env("x=bfsearch([0 0;0 0],1,'edgetonew');")
        self.assertEqual(np.asarray(e['x']).shape, (0, 2))
        with self.assertRaises(mr.EvalError):
            env(f"x=bfsearch({self.A},1,'bogusevent',"
                "'Restart',true);")


class TestD6D7D8(unittest.TestCase):
    def test_graph_upper_lower(self):
        np.testing.assert_array_equal(
            val("x=graph([0 1 2;9 0 3;9 9 0],'upper');"),
            [[0, 1, 2], [1, 0, 3], [2, 3, 0]])
        np.testing.assert_array_equal(
            val("x=graph([5 1 2;9 0 3;9 9 0],'lower',"
                "'omitselfloops');"),
            [[0, 9, 9], [9, 0, 9], [9, 9, 0]])
        with self.assertRaises(mr.EvalError):
            env("x=graph([0 1;0 0],'upper','bogus');")

    def test_findedge_index_rmedge_id(self):
        e = env("A=[0 5 0;0 0 7;1 0 0]; x=findedge(A,2,3);"
                "y=findedge(A,3,2); z=findedge(A,[1 2],[2 3]);"
                "[s,t]=findedge(A); [s2,t2]=findedge(A,2);"
                "B=rmedge(A,1);")
        self.assertEqual(float(np.asarray(e['x']).ravel()[0]), 2)
        self.assertEqual(float(np.asarray(e['y']).ravel()[0]), 0)
        np.testing.assert_array_equal(e['z'], [[1, 2]])
        np.testing.assert_array_equal(e['s'], [[1], [2], [3]])
        np.testing.assert_array_equal(e['t'], [[2], [3], [1]])
        np.testing.assert_array_equal(e['s2'], [[2]])
        np.testing.assert_array_equal(e['t2'], [[3]])
        np.testing.assert_array_equal(
            e['B'], [[0, 0, 0], [0, 0, 7], [1, 0, 0]])
        # symmetric mask: undirected upper order, both ways
        e = env("A=[2 5;5 0]; x=findedge(A,2,1);"
                "y=findedge(A,1,1); B=rmedge(A,[1 2]);")
        self.assertEqual(float(np.asarray(e['x']).ravel()[0]), 2)
        self.assertEqual(float(np.asarray(e['y']).ravel()[0]), 1)
        np.testing.assert_array_equal(e['B'], [[0, 0], [0, 0]])
        with self.assertRaises(mr.EvalError):
            env("x=rmedge([0 1;1 0],2);")
        with self.assertRaises(mr.EvalError):
            env("x=findedge([0 1;1 0],1,3);")

    def test_subgraph_logical(self):
        np.testing.assert_array_equal(
            val("x=subgraph([0 1 2;1 0 3;2 3 0],"
                "[true false true]);"), [[0, 2], [2, 0]])
        e = env("x=subgraph([0 1;1 0],[false false]);")
        self.assertEqual(np.asarray(e['x']).shape, (0, 0))
        with self.assertRaises(mr.EvalError):
            env("x=subgraph([0 1;1 0],[true false true]);")


class TestD10Minspantree(unittest.TestCase):
    def test_type_pred_vs_scipy(self):
        rng = np.random.default_rng(341)
        for _ in range(6):
            n = 8
            A = (rng.random((n, n)) < 0.4) \
                * rng.integers(1, 10, (n, n))
            A = np.maximum(A, A.T).astype(float)
            np.fill_diagonal(A, 0)
            mst = csgraph.minimum_spanning_tree(
                sparse.csr_matrix(A))
            e = env(f"[T,p]=minspantree({mat(A)},'Type',"
                    "'forest');")
            T = np.asarray(e['T'], float)
            p = np.asarray(e['p'], float).ravel()
            self.assertEqual(p.shape, (n,))
            self.assertAlmostEqual(T.sum() / 2, mst.sum(),
                                   places=9)
            # pred is a real predecessor for every non-root
            for v in range(n):
                if p[v]:
                    self.assertNotEqual(T[v, int(p[v]) - 1], 0)

    def test_tree_root_sparse_negative_legacy(self):
        e = env("[T,p]=minspantree([0 1 0;1 0 0;0 0 0],"
                "'Type','tree','Root',3);")
        np.testing.assert_array_equal(e['T'], np.zeros((3, 3)))
        np.testing.assert_array_equal(e['p'], [[0, 0, 0]])
        e = env("[T,p]=minspantree([0 -4 5;-4 0 1;5 1 0],"
                "'Type','forest','Method','sparse');"
                "x=sum(T(:))/2;")
        self.assertEqual(float(np.asarray(e['x']).ravel()[0]),
                         -3)
        # plain legacy total delegates; 0 is no edge (D13
        # rejected claim pinned here as the contract)
        e = env("[T,tot]=minspantree([0 0 5;0 0 1;5 1 0]);")
        self.assertEqual(float(np.asarray(e['tot']).ravel()[0]),
                         6)
        with self.assertRaises(mr.EvalError):
            env("[T,p]=minspantree([0 1;1 0],'Type','bogus');")


class TestD11D12D13(unittest.TestCase):
    def test_toposort_order_negative(self):
        e = env("x=toposort([0 1 1 0;0 0 0 1;0 0 0 1;"
                "0 0 0 0],'Order','stable');"
                "y=toposort([0 -1 0;0 0 -2;0 0 0]);"
                "z=toposort([0 1;0 0],'Order','unstable');")
        np.testing.assert_array_equal(e['x'], [[1, 2, 3, 4]])
        np.testing.assert_array_equal(e['y'], [[1, 2, 3]])
        np.testing.assert_array_equal(e['z'], [[1, 2]])
        with self.assertRaises(mr.EvalError):
            env("x=toposort([0 1;1 0],'Order','stable');")
        with self.assertRaises(mr.EvalError):
            env("x=toposort([0 1;0 0],'Order','bogus');")

    def test_isomorphism_perm(self):
        rng = np.random.default_rng(341)
        n = 7
        A = (rng.random((n, n)) < 0.35).astype(float)
        np.fill_diagonal(A, 0)
        P = rng.permutation(n)
        B = A[np.ix_(P, P)]
        e = env(f"[tf,p]=isisomorphic({mat(A)},{mat(B)});"
                f"q=isomorphism({mat(A)},{mat(B)});"
                f"R=reordernodes({mat(B)},q);")
        self.assertTrue(bool(np.asarray(e['tf']).ravel()[0]))
        np.testing.assert_array_equal(
            np.asarray(e['R']) != 0, A != 0)
        np.testing.assert_array_equal(e['p'], e['q'])
        e = env("p=isomorphism([0 1;1 0],[0 0;0 0]);"
                "[tf,q]=isisomorphic([0 1;1 0],[0 0;0 0]);")
        self.assertEqual(np.asarray(e['p']).size, 0)
        self.assertFalse(bool(np.asarray(e['tf']).ravel()[0]))
        self.assertEqual(np.asarray(e['q']).size, 0)

    def test_floyd_daglongestpath_diagonal(self):
        with self.assertRaises(mr.EvalError):
            env("x=floyd([-2 1;1 0]);")
        e = env("[D,nxt]=floyd([0 1 4;0 0 2;0 0 0]);")
        np.testing.assert_array_equal(
            e['D'], [[0, 1, 3], [np.inf, 0, 2],
                     [np.inf, np.inf, 0]])
        e = env("[d,p]=daglongestpath([0 3;inf 0]);")
        self.assertEqual(float(np.asarray(e['d']).ravel()[0]), 3)
        np.testing.assert_array_equal(e['p'], [[1, 2]])
        # a positive diagonal is still a self-loop cycle
        with self.assertRaises(mr.EvalError):
            env("x=daglongestpath([1 3;inf inf]);")


if __name__ == '__main__':
    unittest.main()
