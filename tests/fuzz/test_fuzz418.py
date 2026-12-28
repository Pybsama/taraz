import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 418 Communications Toolbox fuzz (first pass).

fuzz418_comm.py: 1,461 cases, 32,526 elements, three seeds
(418418, 2718, 42) vs the documented MathWorks contract and
independent closed-form / brute-force references (Gray
constellation geometry, biterr/symerr counting, de2bi/bi2de,
convenc/vitdec vs brute-force ML, Hamming/cyclic/BCH/RS parity
and error correction, awgn measured SNR, berawgn/qfunc);
7,272 mismatched before, 1,658 after adding the 11 missing
documented names in ext_fuzz418.py (builtins 3180 -> 3191).
Catalogue D1-D5 in fuzz418-fa.md was closed in step 421
(ext_compat421.py, guard test_compat421.py); the D2/D3/D5
pins below carry the documented MathWorks contract, which
rejected the catalogue's row-wise bit input and biterr
error-index expectations.  Fuzz mismatch after step 421:
509/32,526, all in those three rejected references.
"""
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


def val(src):
    return env(src)["x"]


NAMES = ("bin2gray gray2bin rectpulse intdump rcosdesign "
         "gaussdesign oct2poly hex2poly vec2mat algintrlv "
         "algdeintrlv").split()


class TestNewNames418(unittest.TestCase):
    def test_exist_all(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NAMES))
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(NAMES))],
            [5] * len(NAMES))

    def test_bin2gray_gray2bin(self):
        e = env("[x,m]=bin2gray(0:7,'psk',8);"
                "y=gray2bin(x,'psk',8);"
                "q=bin2gray(0:15,'qam',16);")
        np.testing.assert_array_equal(
            e["x"], [[0, 1, 3, 2, 6, 7, 5, 4]])
        np.testing.assert_array_equal(e["m"], e["x"])
        np.testing.assert_array_equal(e["y"], [list(range(8))])
        np.testing.assert_array_equal(
            e["q"], [[0, 1, 3, 2, 4, 5, 7, 6,
                      12, 13, 15, 14, 8, 9, 11, 10]])

    def test_rectpulse_intdump_inverse(self):
        e = env("x=intdump(rectpulse([1+2i;3-1i],4),4);"
                "y=rectpulse([1 2],3);")
        np.testing.assert_allclose(e["x"], [[1 + 2j], [3 - 1j]])
        np.testing.assert_array_equal(
            e["y"], [[1, 1, 1, 2, 2, 2]])

    def test_rcosdesign_energy_and_symmetry(self):
        for shape in ("'sqrt'", "'normal'"):
            b = val(f"x=rcosdesign(0.25,6,4,{shape});").ravel()
            self.assertEqual(len(b), 25)
            self.assertAlmostEqual(np.sum(b ** 2), 1.0,
                                   places=12)
            np.testing.assert_allclose(b, b[::-1], atol=1e-15)

    def test_gaussdesign_gain(self):
        h = val("x=gaussdesign(0.3,4,8);").ravel()
        self.assertEqual(len(h), 33)
        self.assertAlmostEqual(np.sum(h), 1.0, places=12)
        self.assertEqual(np.argmax(h), 16)

    def test_oct2poly_hex2poly(self):
        e = env("x=oct2poly([13 15]);y=hex2poly('D');"
                "z=hex2poly('1A');")
        np.testing.assert_array_equal(
            e["x"], [[1, 0, 1, 1], [1, 1, 0, 1]])
        np.testing.assert_array_equal(e["y"], [[1, 1, 0, 1]])
        np.testing.assert_array_equal(
            e["z"], [[1, 1, 0, 1, 0]])

    def test_vec2mat_padding(self):
        e = env("[x,p]=vec2mat(1:5,3);"
                "y=vec2mat([10 20 30 40 50],4,[1 2;3 4;5 6]);")
        np.testing.assert_array_equal(
            e["x"], [[1, 2, 3], [4, 5, 0]])
        self.assertEqual(e["p"][0, 0], 1)
        np.testing.assert_array_equal(
            e["y"], [[10, 20, 30, 40], [50, 1, 3, 5]])

    def test_algintrlv_documented_example(self):
        # MathWorks algdeintrlv example: num=16,k=3,h=4 first
        # source rows 13,7,11,6,1,3,2
        x = val("x=algintrlv((1:16)',16,"
                "'takeshita-costello',3,4);").ravel()
        np.testing.assert_array_equal(
            x[:7], [13, 7, 11, 6, 1, 3, 2])
        y = val("x=algdeintrlv(algintrlv((1:16)',16,"
                "'takeshita-costello',3,4),16,"
                "'takeshita-costello',3,4);").ravel()
        np.testing.assert_array_equal(y, np.arange(1, 17))

    def test_algintrlv_welch_costas(self):
        e = env("x=algintrlv((1:10)',10,'welch-costas',2);"
                "y=algdeintrlv(x,10,'welch-costas',2);")
        np.testing.assert_array_equal(
            e["x"].ravel(),
            [(2 * K) % 11 for K in range(1, 11)])
        np.testing.assert_array_equal(
            e["y"].ravel(), np.arange(1, 11))

    def test_invalid_new(self):
        for src in ("x=bin2gray([0 8],'psk',8);",
                    "x=rectpulse([1 2],0);",
                    "x=intdump([1 2 3],2);",
                    "x=rcosdesign(0.25,5,3);",
                    "x=gaussdesign(-0.3,4,8);",
                    "x=oct2poly(19);",
                    "x=hex2poly('G');",
                    "x=vec2mat([1 2 3],0);",
                    "x=algintrlv((1:10)',10,'welch-costas',3);"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestExisting418(unittest.TestCase):
    def test_psk_qam_pam_geometry(self):
        e = env("a=pskmod(0:3,4);b=qammod(0:3,4);"
                "c=pammod(0:3,4);")
        np.testing.assert_allclose(
            e["a"], [[1, 1j, -1j, -1]], atol=1e-12)
        np.testing.assert_allclose(
            e["b"], [[-1 + 1j, -1 - 1j, 1 + 1j, 1 - 1j]])
        np.testing.assert_allclose(e["c"], [[-3, -1, 3, 1]])

    def test_convenc_vitdec_roundtrip(self):
        x = val("x=vitdec(convenc([1;0;1;1],"
                "poly2trellis(3,[5 7])),"
                "poly2trellis(3,[5 7]),4,'trunc','hard');")
        np.testing.assert_array_equal(
            x.ravel(), [1, 0, 1, 1])

    def test_bch_rs_correct(self):
        e = env("a=bchdec(mod(bchenc([1 0 1 0],7,4)"
                "+[0 0 1 0 0 0 0],2),7,4);"
                "b=rsdec(mod(rsenc([1 2 3],7,3)"
                "+[0 5 0 0 0 0 0],8),7,3);")
        np.testing.assert_array_equal(e["a"], [[1, 0, 1, 0]])
        np.testing.assert_array_equal(e["b"], [[1, 2, 3]])


class TestCatalogue418(unittest.TestCase):
    # Closed in step 421 (ext_compat421.py).  D1 and D4 as
    # catalogued; D2/D3/D5 expectations corrected to the
    # documented MathWorks contract (see test_compat421.py):
    # bit input groups rows per column channel, and biterr's
    # third output is the individual matrix, not indices.
    def test_d1_genqam_direct_mapping(self):
        e = env("x=genqammod([2 3],[1+1i -1+1i -1-1i 1-1i]);"
                "y=genqamdemod([-1-1i 1-1i],"
                "[1+1i -1+1i -1-1i 1-1i]);")
        np.testing.assert_allclose(e["x"], [[-1 - 1j, 1 - 1j]])
        np.testing.assert_array_equal(e["y"], [[2, 3]])

    def test_d2_pskmod_bit_input(self):
        # 4 rows / log2(4) = 2 rows out, 2 channels:
        # column bits 00,11 -> symbols 0,3; 01,01 -> 1,1
        x = val("x=pskmod([0 0;0 1;1 0;1 1],4,0,'gray',"
                "'InputType','bit');")
        np.testing.assert_allclose(
            x, [[1, 1j], [-1, 1j]], atol=1e-12)

    def test_d3_qammod_bit_input(self):
        # 4 rows / log2(16) = 1 row out, 4 channels:
        # column bits 0011,0001,0000,1001 -> symbols 3,1,1,5
        x = val("x=qammod([0 0 0 0;0 0 0 1;1 0 0 0;"
                "1 1 1 1],16,'gray','InputType','bit');")
        np.testing.assert_allclose(
            x, [[-3 - 1j, -3 + 1j, -3 + 1j, -1 + 1j]])

    def test_d4_qam_cross(self):
        x = val("x=qamdemod(qammod(0:7,8),8);")
        np.testing.assert_array_equal(x, [list(range(8))])

    def test_d5_biterr_third_output(self):
        e = env("[x,y,z]=biterr([0 1;1 0],[0 0;1 1]);")
        np.testing.assert_array_equal(
            e["z"], [[0, 1], [0, 1]])


if __name__ == "__main__":
    unittest.main()
