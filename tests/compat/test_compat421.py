import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 421 (Lane 1): Communications D1-D5.

Independent references: documented MathWorks contract
(genqammod direct mapping const(x+1) with no symorder
argument; bit input groups log2(M) ROWS per column channel,
first bit MSB, output rows divided by log2(M); qammod any
power-of-two M, rectangle k=1/3, cross odd k>3, custom
order down column-wise from the upper-left; biterr third
output individual, the per-element bit-difference matrix)
plus brute force (constellation sets, nearest-neighbour
Hamming distances, popcount counting).  Catalogue claims
rejected on that evidence: D2/D3 row-wise bit input and
D5 biterr error indices.  fuzz418_comm.py mismatch
1,658 -> 506 of 32,526 elements; the 506 remainder is
exactly those rejected fuzzer references (pskmod-bit 84,
qammod-bit 111, biterr-ind 311).  No new builtin names.
"""
import math
import unittest
from collections import Counter

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


def val(src):
    return env(src)["x"]


def gray(p):
    return p ^ (p >> 1)


def graydecode(g):
    x, s = g, 1
    while (g >> s) > 0:
        x ^= g >> s
        s += 1
    return x


class TestGenqam421(unittest.TestCase):
    def test_direct_mapping(self):
        const = [1 + 1j, -1 + 1j, -1 - 1j, 1 - 1j]
        e = env("x=genqammod([2 3 0 1],[1+1i -1+1i -1-1i "
                "1-1i]);y=genqamdemod(x,[1+1i -1+1i -1-1i "
                "1-1i]);z=genqammod([2 3],[1+1i -1+1i -1-1i "
                "1-1i],'bin');")
        np.testing.assert_allclose(
            e["x"], [[const[i] for i in (2, 3, 0, 1)]])
        np.testing.assert_array_equal(e["y"], [[2, 3, 0, 1]])
        np.testing.assert_allclose(e["z"], e["x"][:, :2])

    def test_gray_is_explicit_extension_only(self):
        # labels by position gray(p): symbol 2 sits at
        # position 3, symbol 3 at position 2
        x = val("x=genqammod([2 3],[10 20 30 40],'gray');")
        np.testing.assert_allclose(x, [[40, 30]])

    def test_bit_channels(self):
        # columns are channels: col bits 01,10 -> symbols
        # 1,2 -> const(2), const(3); demod bits restore x
        e = env("b=[0 1;1 0];x=genqammod(b,[10 20 30 40],"
                "'InputType','bit');"
                "y=genqamdemod(x,[10 20 30 40],"
                "'OutputType','bit');")
        np.testing.assert_allclose(e["x"], [[20, 30]])
        np.testing.assert_array_equal(e["y"], [[0, 1], [1, 0]])


class TestBitInput421(unittest.TestCase):
    def test_psk_bit_column_channels_brute(self):
        rng = np.random.default_rng(421)
        for M in (4, 8, 16):
            k = round(math.log2(M))
            bits = rng.integers(0, 2, (4 * k, 3))
            lit = "[" + ";".join(
                " ".join(str(int(v)) for v in row)
                for row in bits) + "]"
            x = val(f"x=pskmod({lit},{M},0,'gray',"
                    f"'InputType','bit');")
            self.assertEqual(x.shape, (4, 3))
            want = np.empty((4, 3), dtype=complex)
            for c in range(3):
                for r in range(4):
                    sym = 0
                    for j in range(k):
                        sym = 2 * sym + bits[r * k + j, c]
                    want[r, c] = np.exp(
                        2j * np.pi * graydecode(sym) / M)
            np.testing.assert_allclose(x, want, atol=1e-12)

    def test_qam_bit_column_channels(self):
        # catalogue D3 input, documented reading: symbols
        # 3,1,1,5 in one row of four channels
        x = val("x=qammod([0 0 0 0;0 0 0 1;1 0 0 0;"
                "1 1 1 1],16,'gray','InputType','bit');")
        np.testing.assert_allclose(
            x, [[-3 - 1j, -3 + 1j, -3 + 1j, -1 + 1j]])
        # single column keeps the classic grouping
        y = val("x=qammod([0;0;0;1;1;1;1;1],16,"
                "'InputType','bit');")
        np.testing.assert_allclose(
            y.ravel(), [-3 + 1j, 1 - 1j])

    def test_bit_output_channels_and_roundtrip(self):
        e = env("b=[0 1 1;1 0 0;1 1 0;0 0 1;1 0 1;0 1 1];"
                "x=pskmod(b,8,0,'gray','InputType','bit');"
                "y=pskdemod(x,8,0,'gray','OutputType','bit');"
                "q=qammod(b,8,'InputType','bit');"
                "r=qamdemod(q,8,'OutputType','bit');")
        self.assertEqual(e["x"].shape, (2, 3))
        np.testing.assert_array_equal(
            e["y"], [[0, 1, 1], [1, 0, 0], [1, 1, 0],
                     [0, 0, 1], [1, 0, 1], [0, 1, 1]])
        np.testing.assert_array_equal(e["r"], e["y"])

    def test_pam_bit_channels(self):
        x = val("x=pammod([0 1;1 0;1 1;0 0],4,0,'bin',"
                "'InputType','bit');")
        # col symbols 1,2 and 2,2 -> levels -1,1 and 1,1
        np.testing.assert_allclose(x, [[-1, 1], [1, 1]])

    def test_bit_rows_must_be_multiple(self):
        for src in ("x=pskmod([0 1 1],4,0,'gray',"
                    "'InputType','bit');",
                    "x=qammod([0;1;1],16,'InputType','bit');",
                    "x=pskmod([0 2;1 0],4,0,'gray',"
                    "'InputType','bit');"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestCrossQam421(unittest.TestCase):
    def test_rectangle8_bin_and_gray(self):
        e = env("x=qammod(0:7,8,'bin');y=qammod(0:7,8);"
                "z=qamdemod(y,8);")
        np.testing.assert_allclose(
            e["x"].ravel(),
            [-3 + 1j, -3 - 1j, -1 + 1j, -1 - 1j,
             1 + 1j, 1 - 1j, 3 + 1j, 3 - 1j])
        # gray: label gray(col)<<1|gray(row)
        want = [None] * 8
        for col in range(4):
            for row in range(2):
                want[(gray(col) << 1) | gray(row)] = \
                    complex(2 * col - 3, 1 - 2 * row)
        np.testing.assert_allclose(e["y"].ravel(), want)
        np.testing.assert_array_equal(e["z"].ravel(),
                                      np.arange(8))

    def test_cross_sets_brute(self):
        for M, L, cut in ((32, 6, 1), (128, 12, 2)):
            pts = val(f"x=qammod(0:{M-1},{M},'bin');").ravel()
            want = set()
            for col in range(L):
                for row in range(L):
                    if (col < cut or col >= L - cut) and \
                            (row < cut or row >= L - cut):
                        continue
                    want.add((2 * col - (L - 1),
                              (L - 1) - 2 * row))
            got = {(round(z.real), round(z.imag)) for z in pts}
            self.assertEqual(got, want)
            self.assertEqual(len(pts), M)
            # bin order: down the first column first
            first_col = [complex(-(L - 1), (L - 1) - 2 * r)
                         for r in range(cut, L - cut)]
            np.testing.assert_allclose(
                pts[:len(first_col)], first_col)
            # roundtrip and unit average power
            e = env(f"x=qammod(0:{M-1},{M});"
                    f"y=qamdemod(x,{M});"
                    f"u=qammod(0:{M-1},{M},"
                    f"'UnitAveragePower',true);")
            np.testing.assert_array_equal(e["y"].ravel(),
                                          np.arange(M))
            self.assertAlmostEqual(
                float(np.mean(np.abs(e["u"]) ** 2)), 1.0,
                places=12)

    def test_cross_gray_neighbour_hamming_brute(self):
        # documented property: nearest pairs differ in one
        # or two bits; exact counts pin the recorded
        # labelling
        for M, want in ((32, Counter({1: 44, 2: 8})),
                        (128, Counter({1: 216, 2: 16})),
                        (512, Counter({1: 944, 2: 32}))):
            pts = val(f"x=qammod(0:{M-1},{M});").ravel()
            hs = Counter()
            for i, p in enumerate(pts):
                for j, q in enumerate(pts):
                    if j > i and abs(abs(p - q) - 2) < 1e-9:
                        hs[bin(i ^ j).count("1")] += 1
            self.assertEqual(hs, want, msg=f"M={M}")

    def test_square_gray_neighbour_one_bit(self):
        pts = val("x=qammod(0:15,16);").ravel()
        for i, p in enumerate(pts):
            for j, q in enumerate(pts):
                if j > i and abs(abs(p - q) - 2) < 1e-9:
                    self.assertEqual(bin(i ^ j).count("1"), 1)

    def test_cross_custom_order_and_m2(self):
        e = env("x=qammod(0:7,8,[7 6 5 4 3 2 1 0]);"
                "y=qammod([0 1],2);z=qamdemod(y,2);")
        # custom label 7 at upper-left position, 0 at last
        np.testing.assert_allclose(e["x"].ravel()[7],
                                   -3 + 1j)
        np.testing.assert_allclose(e["x"].ravel()[0],
                                   3 - 1j)
        np.testing.assert_allclose(e["y"], [[-1, 1]])
        np.testing.assert_array_equal(e["z"], [[0, 1]])


class TestBiterr421(unittest.TestCase):
    def test_individual_matrix(self):
        e = env("[x,y,z]=biterr([0 1;1 0],[0 0;1 1]);")
        self.assertEqual(e["x"][0, 0], 2)
        self.assertEqual(e["y"][0, 0], 0.5)
        np.testing.assert_array_equal(e["z"],
                                      [[0, 1], [0, 1]])

    def test_k_default_and_explicit(self):
        # largest element 3 needs k=2: 0^3 is 2 bits,
        # 1^1 is 0; ratio over 2 elements * 2 bits
        e = env("[x,y,z]=biterr([0 1],[3 1]);"
                "[a,b]=biterr([0 1],[3 1],4);")
        self.assertEqual(e["x"][0, 0], 2)
        self.assertEqual(e["y"][0, 0], 0.5)
        np.testing.assert_array_equal(e["z"], [[2, 0]])
        self.assertEqual(e["b"][0, 0], 0.25)
        with self.assertRaises(mr.EvalError):
            env("x=biterr([0 4],[0 0],2);")

    def test_broadcast_and_flags_brute(self):
        rng = np.random.default_rng(421)
        a = rng.integers(0, 2, (4, 3))
        col = rng.integers(0, 2, (4, 1))
        row = rng.integers(0, 2, (1, 3))
        lit = lambda m: "[" + ";".join(
            " ".join(str(int(v)) for v in r) for r in m) + "]"
        e = env(f"[x,y,z]=biterr({lit(a)},{lit(col)});"
                f"[p,q,r]=biterr({lit(a)},{lit(row)});"
                f"[s,t]=biterr({lit(a)},{lit(col)},[],"
                f"'overall');")
        ind_c = (a != np.tile(col, (1, 3))).astype(float)
        ind_r = (a != np.tile(row, (4, 1))).astype(float)
        np.testing.assert_array_equal(e["z"], ind_c)
        np.testing.assert_array_equal(
            e["x"], ind_c.sum(axis=0, keepdims=True))
        np.testing.assert_allclose(
            e["y"], ind_c.sum(axis=0, keepdims=True) / 4)
        np.testing.assert_array_equal(e["r"], ind_r)
        np.testing.assert_array_equal(
            e["p"], ind_r.sum(axis=1, keepdims=True))
        np.testing.assert_allclose(
            e["q"], ind_r.sum(axis=1, keepdims=True) / 3)
        self.assertEqual(e["s"][0, 0], ind_c.sum())
        self.assertAlmostEqual(e["t"][0, 0],
                               ind_c.sum() / 12)

    def test_symerr_individual(self):
        e = env("[x,y,z]=symerr([1 2;3 4],[1 9;3 4]);")
        self.assertEqual(e["x"][0, 0], 1)
        np.testing.assert_array_equal(e["z"],
                                      [[0, 1], [0, 0]])

    def test_invalid(self):
        for src in ("x=biterr([0 1],[0]);",
                    "x=biterr([-1],[0]);",
                    "x=biterr([0 1],[0 1],2,'bogus');",
                    "x=qammod(0,6);",
                    "x=genqammod(4,[1 2 3 4]);"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


if __name__ == "__main__":
    unittest.main()
