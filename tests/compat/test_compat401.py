import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 401 RNG defects D1-D7 (fuzz398).

fuzz398_rng.py: 1197/195312 mismatched before, 0/195312
after ext_compat401 (one harness reference corrected: the
stream-arg check expected randperm(s,9) to have size 3, but
documented randperm(n) is a permutation of 1:n).  No new
builtin names, no mr.py hook.
"""
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


def val(src):
    return env(src)["x"]


class TestFillOrder401(unittest.TestCase):
    def test_d1_rand_randn_randi(self):
        for a, b in (("rand(2,3)", "reshape(rand(1,6),2,3)"),
                     ("randn(2,3)", "reshape(randn(1,6),2,3)"),
                     ("randi(99,2,3)",
                      "reshape(randi(99,1,6),2,3)"),
                     ("rand(2,2,2)", "reshape(rand(1,8),2,2,2)")):
            e = env(f"rng(42);a={a};rng(42);b={b};")
            self.assertTrue(np.array_equal(e["a"], e["b"]), a)

    def test_d1_pinned_stream_unchanged(self):
        # COMPAT-fa.md D05: rng(42) values are a pinned Taraz
        # contract; the twister identity keeps that stream.
        x = val("rng(42);x=rand(1,3);")
        np.testing.assert_allclose(
            x, [[0.7739560485559633, 0.4388784397520523,
                 0.8585979199113825]])
        e = env("rng(42,'twister');a=rand(1,3);"
                "rng(42);b=rand(1,3);")
        self.assertTrue(np.array_equal(e["a"], e["b"]))


class TestDatatype401(unittest.TestCase):
    def test_d2_rand_randn_classes(self):
        self.assertEqual(val("x=rand(2,3,'single');").dtype,
                         np.float32)
        self.assertEqual(val("x=rand('single');").shape, (1, 1))
        self.assertEqual(val("x=rand('single');").dtype,
                         np.float32)
        self.assertEqual(val("x=randn(1,2,'double');").dtype,
                         np.float64)
        self.assertEqual(
            val("x=rand([2 3],'single');").shape, (2, 3))
        self.assertEqual(
            val("x=rand(2,2,'like',single(1));").dtype,
            np.float32)
        self.assertEqual(val("x=rand('like',1);").dtype,
                         np.float64)
        self.assertEqual(
            val("x=randn(1,2,'like',single(1));").dtype,
            np.float32)

    def test_d2_randi_classes_and_saturation(self):
        self.assertEqual(val("x=randi(9,2,3,'int32');").dtype,
                         np.int32)
        self.assertEqual(val("x=randi(9,2,3,'uint8');").dtype,
                         np.uint8)
        self.assertEqual(val("x=randi(9,2,3,'single');").dtype,
                         np.float32)
        self.assertEqual(val("x=randi(9,'like',int32(1));").dtype,
                         np.int32)
        x = val("rng(1);x=randi(1000,1,50,'uint8');")
        self.assertLessEqual(int(x.max()), 255)
        x = val("x=randi([5 5],2,2,'int16');")
        self.assertTrue(np.all(x == 5))

    def test_d2_invalid_datatype(self):
        for src in ("x=rand(2,3,'int32');",
                    "x=randn('uint8');",
                    "x=rand(2,'bogus');",
                    "x=randi(9,2,3,'bogus');",
                    "x=rand('like');",
                    "x=rand(2,2,'like','a');",
                    "x=rand(2,2,'like',int32(1));"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestRngGenerators401(unittest.TestCase):
    def test_d3_eight_generators_reproducible(self):
        seen = []
        for gen in ("twister", "simdTwister", "combRecursive",
                    "multFibonacci", "philox", "threefry",
                    "v5uniform", "v4"):
            e = env(f"rng(42,'{gen}');a=rand(1,4);s=rng;"
                    f"rng(42,'{gen}');b=rand(1,4);")
            self.assertTrue(np.array_equal(e["a"], e["b"]), gen)
            self.assertTrue(np.all((e["a"] > 0)
                                   & (e["a"] < 1)), gen)
            seen.append(tuple(e["a"].ravel()))
        self.assertEqual(len(set(seen)), 8)

    def test_d3_type_and_default_reset(self):
        e = env("rng(1,'philox');s=rng;x=s.Type;")
        self.assertEqual(e["x"], "philox")
        e = env("rng(1,'philox');rng(2);s=rng;x=s.Type;")
        self.assertEqual(e["x"], "twister")
        e = env("rng('shuffle','threefry');s=rng;x=s.Type;")
        self.assertEqual(e["x"], "threefry")

    def test_d3_invalid_generator(self):
        for src in ("rng(1,'bogus');", "rng('shuffle','bogus');",
                    "rng(1,'twister',3);"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestRngSettings401(unittest.TestCase):
    def test_d4_previous_and_fields(self):
        e = env("rng(11);s=rng(22);")
        s = e["s"].data[0][0]
        self.assertEqual(s["Seed"][0, 0], 11.0)
        self.assertEqual(s["Type"], "twister")
        self.assertGreater(s["State"].size, 0)
        e = env("rng('default');s=rng;")
        s = e["s"].data[0][0]
        self.assertEqual(s["Seed"][0, 0], 0.0)
        self.assertEqual(s["Type"], "twister")
        self.assertGreater(s["State"].size, 0)

    def test_d4_restore_exact_position(self):
        e = env("rng(42);a=rand;s=rng;b=rand(1,3);"
                "rng(s);c=rand(1,3);")
        self.assertTrue(np.array_equal(e["b"], e["c"]))
        e = env("rng(7,'philox');a=randn(1,2);s=rng;"
                "b=[randn randperm(9)];rng(s);"
                "c=[randn randperm(9)];")
        self.assertTrue(np.array_equal(e["b"], e["c"]))

    def test_d4_restore_returns_previous(self):
        e = env("rng(11);s=rng;rng(22);t=rng(s);x=t.Seed;")
        self.assertEqual(e["x"][0, 0], 22.0)
        e = env("rng(11);a=rand(1,2);s=rng('default');"
                "x=s.Seed;")
        self.assertEqual(e["x"][0, 0], 11.0)

    def test_d4_shuffle_records_seed(self):
        e = env("rng(5);s=rng('shuffle');t=rng;")
        self.assertEqual(e["s"].data[0][0]["Seed"][0, 0], 5.0)
        seed = e["t"].data[0][0]["Seed"][0, 0]
        self.assertTrue(np.isfinite(seed))
        self.assertGreaterEqual(seed, 0)
        self.assertLess(seed, 2 ** 32)

    def test_d4_legacy_struct_reseeds(self):
        e = env("s=struct('Type','taraz-pcg64','Seed',42);"
                "rng(s);x=rand(1,3);")
        np.testing.assert_allclose(
            e["x"], [[0.7739560485559633, 0.4388784397520523,
                      0.8585979199113825]])

    def test_d7_seed_bound(self):
        x = val("rng(4294967295);x=rand(1,3);")
        self.assertTrue(np.all((x > 0) & (x < 1)))
        for src in ("rng(4294967296);", "rng(-1);", "rng(1.5);",
                    "rng('bogus');"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestStreamArg401(unittest.TestCase):
    def test_d5_four_forms(self):
        e = env("s=RandStream('mt19937ar','Seed',1);"
                "a=rand(s,1,3);b=randn(s,1,3);"
                "c=randi(s,9,1,3);d=randperm(s,9);")
        self.assertEqual(e["a"].shape, (1, 3))
        self.assertEqual(e["b"].shape, (1, 3))
        self.assertTrue(np.all((e["c"] >= 1) & (e["c"] <= 9)))
        self.assertEqual(sorted(e["d"].ravel().tolist()),
                         [float(i) for i in range(1, 10)])

    def test_d5_stream_advances_and_reproduces(self):
        e = env("s=RandStream('mt19937ar','Seed',1);"
                "a=rand(s,1,3);b=rand(s,1,3);"
                "t=RandStream('mt19937ar','Seed',1);"
                "c=rand(t,1,3);d=rand(t,1,3);")
        self.assertTrue(np.array_equal(e["a"], e["c"]))
        self.assertTrue(np.array_equal(e["b"], e["d"]))
        self.assertFalse(np.array_equal(e["a"], e["b"]))

    def test_d5_stream_independent_of_global(self):
        e = env("rng(9);a=rand(1,3);"
                "s=RandStream('philox4x32_10','Seed',2);"
                "x=rand(s,1,5);b=rand(1,3);"
                "rng(9);c=rand(1,3);d=rand(1,3);")
        self.assertTrue(np.array_equal(e["a"], e["c"]))
        self.assertTrue(np.array_equal(e["b"], e["d"]))

    def test_d5_antithetic_and_datatype(self):
        e = env("s=RandStream('mt19937ar','Seed',1,"
                "'Antithetic',true);a=rand(s,1,3);"
                "t=RandStream('mt19937ar','Seed',1);"
                "b=rand(t,1,3);")
        np.testing.assert_allclose(e["a"] + e["b"],
                                   np.ones((1, 3)))
        x = val("s=RandStream('mt19937ar','Seed',1);"
                "x=rand(s,2,2,'single');")
        self.assertEqual(x.dtype, np.float32)


class TestLegacyState401(unittest.TestCase):
    def test_d6_state_query_and_restore(self):
        x = val("x=rand('state');")
        self.assertGreater(x.size, 0)
        x = val("x=randn('state');")
        self.assertGreater(x.size, 0)
        e = env("rng(3);a=rand(1,2);st=rand('state');"
                "b=rand(1,2);rand('state',st);c=rand(1,2);")
        self.assertTrue(np.array_equal(e["b"], e["c"]))
        e = env("rng(3);a=randn(1,2);st=randn('state');"
                "b=randn(1,2);randn('state',st);c=randn(1,2);")
        self.assertTrue(np.array_equal(e["b"], e["c"]))

    def test_d6_seed_forms_kept(self):
        e = env("rand('seed',7);a=rand(1,3);"
                "rng(7);b=rand(1,3);")
        self.assertTrue(np.array_equal(e["a"], e["b"]))
        with self.assertRaises(mr.EvalError):
            env("x=rand('bogus');")


if __name__ == "__main__":
    unittest.main()
