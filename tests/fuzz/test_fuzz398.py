import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 398 core-RNG fuzz (first pass).

fuzz398_rng.py: 1,416 cases, 195,312 elements, three seeds
(398398, 2718, 42) vs the documented MathWorks contract,
probability theory and SciPy; 5,178 mismatched before, 1,197
after adding the six missing documented names RandStream,
sobolset, haltonset, net, scramble and lhsnorm (builtins
3054 -> 3060, delta exactly their 3,981 elements).  Catalogue
D1-D7 in fuzz398-fa.md was closed at step 401
(ext_compat401, guard test_compat401): the harness now reads
0/195312, with one harness reference corrected there
(randperm(s,9) has size 9, not 3).
"""
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


def val(src):
    return env(src)["x"]


class TestNewNames398(unittest.TestCase):
    def test_exist_and_stream_props(self):
        e = env("a=exist('RandStream');b=exist('sobolset');"
                "c=exist('haltonset');d=exist('net');"
                "f=exist('scramble');g=exist('lhsnorm');")
        for k in "abcdfg":
            self.assertEqual(e[k][0, 0], 5, k)
        e = env("s=RandStream('mt19937ar','Seed',7,"
                "'NumStreams',4,'StreamIndex',2);"
                "x=[s.Seed s.NumStreams s.StreamIndex];")
        self.assertEqual(e["x"].ravel().tolist(), [7.0, 4.0, 2.0])
        self.assertEqual(env("s=RandStream('philox4x32_10');"
                             "x=s.Type;")["x"], "philox4x32_10")

    def test_sobol_halton_net(self):
        x = val("x=net(sobolset(2),4);")
        self.assertEqual(x.tolist(),
                         [[0.0, 0.0], [0.5, 0.5],
                          [0.75, 0.25], [0.25, 0.75]])
        e = env("p=haltonset(2);x=[p.Skip p.Leap];")
        self.assertEqual(e["x"].ravel().tolist(), [1000.0, 100.0])
        x = val("p=haltonset(2);p.Skip=0;p.Leap=0;x=net(p,3);")
        self.assertAlmostEqual(x[0, 0], 0.5)
        self.assertAlmostEqual(x[0, 1], 1.0 / 3.0)
        self.assertAlmostEqual(x[2, 1], 1.0 / 9.0)
        x = val("x=net(scramble(sobolset(2),'RR2'),64);")
        self.assertTrue(np.all((x >= 0) & (x < 1)))
        self.assertEqual(sorted(np.floor(x[:, 0] * 64)
                                .astype(int).tolist()),
                         list(range(64)))

    def test_lhsnorm(self):
        from scipy.stats import norm
        x = val("rng(3);x=lhsnorm(2,9,50,'smooth','off');")
        exp = sorted(2.0 + 3.0 * norm.ppf((k + 0.5) / 50)
                     for k in range(50))
        np.testing.assert_allclose(sorted(x.ravel()), exp,
                                   atol=1e-9)
        e = env("rng(3);a=lhsnorm([0 0],eye(2),30);"
                "rng(3);b=lhsnorm([0 0],eye(2),30);")
        self.assertTrue(np.array_equal(e["a"], e["b"]))

    def test_invalid_new(self):
        for src in ("x=RandStream('bogus');",
                    "x=RandStream('mt19937ar','Seed',-1);",
                    "x=sobolset(0);", "x=net(3,4);",
                    "x=scramble(sobolset(2),'ReverseHalton');",
                    "x=lhsnorm([0 0],[1 2;2 1],10);"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)

    def test_family_spot(self):
        e = env("rng(42);a=rand(2,3);rng(42);b=rand(2,3);")
        self.assertTrue(np.array_equal(e["a"], e["b"]))
        self.assertTrue(np.all((e["a"] > 0) & (e["a"] < 1)))
        x = val("rng(1);x=randperm(10,4);")
        self.assertEqual(len(set(x.ravel().tolist())), 4)
        x = val("rng(1);x=randi([3 7],1,50);")
        self.assertTrue(np.all((x >= 3) & (x <= 7)))


class TestDefects398(unittest.TestCase):
    # D1-D7 closed at step 401 (ext_compat401); these were
    # expectedFailure pins until then.
    def test_d1_fill_order(self):
        e = env("rng(42);a=rand(2,3);rng(42);"
                "b=reshape(rand(1,6),2,3);")
        self.assertTrue(np.array_equal(e["a"], e["b"]))

    def test_d2_datatype(self):
        self.assertEqual(val("x=rand(2,3,'single');").dtype,
                         np.float32)
        self.assertEqual(val("x=randi(9,2,3,'int32');").dtype,
                         np.int32)

    def test_d3_rng_generator(self):
        x = val("rng(42,'twister');x=rand(1,3);")
        self.assertEqual(x.shape, (1, 3))

    def test_d4_rng_settings(self):
        e = env("rng(11);s=rng(22);x=s.Seed;")
        self.assertEqual(e["x"][0, 0], 11.0)
        e = env("rng(42);a=rand;s=rng;b=rand;rng(s);c=rand;")
        self.assertEqual(e["c"][0, 0], e["b"][0, 0])

    def test_d5_stream_arg(self):
        x = val("s=RandStream('mt19937ar','Seed',1);"
                "x=rand(s,1,3);")
        self.assertEqual(x.shape, (1, 3))

    def test_d6_legacy_state(self):
        x = val("x=rand('state');")
        self.assertGreater(x.size, 0)

    def test_d7_seed_bound(self):
        with self.assertRaises(mr.EvalError):
            env("rng(4294967296);")
