import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 382 bitwise/base-conversion fuzz.

fuzz382_bitwise.py: 1,463 cases, 12,156 elements, three seeds;
568 mismatched before, 544 after adding the one missing documented
name bitmax (builtins 3049 -> 3050).  Step 385 (ext_compat385.py
plus bare bitmax in mr.py) closed catalogue D1-D5 and took the
differential to 72/12156; the 72 are the precision section,
whose reference expected dec2bin(2^64) = '1' + 64 zeros,
bitand(2^64,1) = 0 and bitcmp(2^64) = 2^64, while MathWorks
documents a double input below 2^64 / inside the uint64 range,
so all three are errors.  That sub-claim is rejected; see
test_compat385.py.
"""
import unittest

import mr


def env(src):
    return mr.run_source(src).env


def val(src):
    return env(src)["x"]


class TestBitmax382(unittest.TestCase):
    def test_bitmax(self):
        self.assertEqual(val("x=bitmax();")[0, 0], float(2 ** 53))
        self.assertEqual(val("x=bitmax('uint8');")[0, 0], 255)
        self.assertEqual(val("x=exist('bitmax');")[0, 0], 5)
        self.assertEqual(len(mr.BUILTINS), 3050)

    def test_pair_ops(self):
        self.assertEqual(val("x=bitand(12,10);").tolist(), [[8.0]])
        self.assertEqual(val("x=bitshift(1,4);").tolist(), [[16.0]])
        self.assertEqual(val("x=dec2bin(5);"), "101")


class TestDefects382(unittest.TestCase):
    def test_d1_typed_class_lost(self):
        self.assertEqual(val("x=bitshift(uint8(1),8);")[0, 0], 0)

    def test_d2_logical_class_lost(self):
        self.assertEqual(val("x=class(bitand(true,true));"),
                         "logical")

    def test_d3_bare_bitmax(self):
        self.assertEqual(val("x=bitmax;")[0, 0], float(2 ** 53))

    def test_d4_wrap_2_64(self):
        # documented bound is < 2^64, so an error, not '1'+zeros
        with self.assertRaises(mr.EvalError):
            env("x=dec2bin(2^64);")

    def test_d5_invalid_accepted(self):
        with self.assertRaises(mr.EvalError):
            env("x=bitcmp(5,2.5);")


if __name__ == "__main__":
    unittest.main()
