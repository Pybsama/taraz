#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 818 Financial Instruments Toolbox (Lane 2).

Financial Instruments Toolbox had zero mentions in
PHASES-fa.md and DOCS-fa.md and was never built.
Rejected candidates, honestly: Database, Instrument
Control, Image Acquisition, Data Acquisition and Risk
Management Toolboxes (one mention each in PHASES-fa.md,
so the zero-mention condition fails); OPC Toolbox (zero
mentions, but of 27 documented names checked only
opcroot, dagroup, daitem and opcDataAccessExplorer were
absent, fewer than eight); Trading Toolbox (zero
mentions, but its core names bloombergEMSX, emsx,
xtrader and createOrder are the D8 remainders of step
814 Datafeed and its current official documentation
sits under Datafeed, so building them here would double
count).  From the official MathWorks Financial
Instruments Toolbox constructor list at least twenty-nine
plain documented names were counted and their absence
verified against mr.BUILTINS before building (total 6465
at the check, moving with parallel lanes; this file adds
exactly 8).  This step builds the eight instrument
constructors instbond, instcbond, instcap, instfloor,
instfixed, instfloat, instswap, instcf.  Twenty-one more
documented plain names remain absent and unbuilt:
instasian, instbarrier, instoptbnd, instcompound,
instoptstock, instswaption, instadd, instaddfield,
instdisp, instfind, instselect, intenvset, intenvget,
asianbycrr, barrierbybls, instoptembnd, instoptfloat,
instrangefloat, bondbyzero, swapbyzero, intenvprice;
cfamounts and cfdates were already present.  Contracts
from official MathWorks documentation:
instbond(CouponRate,Settle,Maturity) a Bond set;
instcbond(CouponRate,Settle,Maturity,ConvRatio) a CBond
set; instcap(Strike,Settle,Maturity) a Cap set with
Settle earlier than Maturity; instfloor(Strike,Settle,
Maturity) a Floor set; instfixed(CouponRate,Settle,
Maturity) a Fixed set; instfloat(Spread,Settle,Maturity)
a Float set, Spread in basis points;
instswap(LegRate,Settle,Maturity) a Swap set;
instcf(CFlowAmounts,CFlowDates,Settle) a CashFlow set.
No real pricing engine: no price is computed, no
sensitivity taken; Priced/Hedged are always 0 and no
success is faked.  A real in-memory state/registry core:
each constructor really stores in this process's registry
(Stored 1; NumInstruments counts that date pair,
NumType that type for the pair) and TenorDays/Checksum
are recomputed from the inputs, Simulated 1.  Seeded fuzz
(three seeds) compares against the independent
closed-form reference below.  Deviations D1-D8 in
fuzz818-fa.md, all pinned expectedFailure.
"""
import random
import unittest

import numpy as np

import mr

NAMES = ("instbond instcbond instcap instfloor "
         "instfixed instfloat instswap instcf").split()
REJECTED = ("instbonds instcbonds instcaps instfloors "
            "instfixeds instfloats instswaps instcfs "
            "Instbond Instcap Instswap Instcf").split()


def env(src):
    return mr.run_source(src).env


def val(e, k="s"):
    return np.asarray(e[k], dtype=float).ravel()


FIELDS = ("TypeCode NumArgs Rate Settle Maturity "
          "TenorDays Extra Checksum Stored "
          "NumInstruments NumType Basis Priced Hedged "
          "Simulated").split()


def row(code, nargs, rate, settle, maturity, extra,
        count):
    return [code, nargs, rate, settle, maturity,
            maturity - settle, extra,
            code * 100000 + round(rate * 10000)
            + settle + maturity + round(extra * 100),
            1, count, 1, 0, 0, 0, 1]


class TestFuzz818(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NAMES), 8)
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        self.assertEqual(len(REJECTED), 12)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS)

    def test_help_examples_run(self):
        for n in NAMES:
            ex = [l for l in mr.BUILTIN_HELP[n].splitlines()
                  if l.startswith("مثال:")]
            self.assertEqual(len(ex), 1, n)
            e = env(ex[0][len("مثال:"):].strip())
            self.assertIn("s", e, n)

    def test_documented_examples(self):
        fields = " ".join(
            f"{v}.{f}" for v in "abcdefgh"
            for f in FIELDS[:-1])
        e = env(
            "a=instbond(0.04,738100,739100);"
            " b=instcbond(0.03,738100,739100,1.5);"
            " c=instcap(0.035,738100,739100);"
            " d=instfloor(0.03,738100,739100);"
            " e=instfixed(0.03,738100,739100);"
            " f=instfloat(2,738100,739100);"
            " g=instswap(0.025,738100,739100);"
            " h=instcf([5 105],[738600 739100],738100);"
            f" s=[{fields}];")
        np.testing.assert_allclose(
            val(e),
            [1, 3, 0.04, 738100, 739100, 1000, 0,
             1577600, 1, 1, 1, 0, 0, 0,
             2, 4, 0.03, 738100, 739100, 1000, 1.5,
             1677650, 1, 2, 1, 0, 0, 0,
             3, 3, 0.035, 738100, 739100, 1000, 0,
             1777550, 1, 3, 1, 0, 0, 0,
             4, 3, 0.03, 738100, 739100, 1000, 0,
             1877500, 1, 4, 1, 0, 0, 0,
             5, 3, 0.03, 738100, 739100, 1000, 0,
             1977500, 1, 5, 1, 0, 0, 0,
             6, 3, 2, 738100, 739100, 1000, 0,
             2097200, 1, 6, 1, 0, 0, 0,
             7, 3, 0.025, 738100, 739100, 1000, 0,
             2177450, 1, 7, 1, 0, 0, 0,
             8, 3, 110, 738100, 739100, 1000, 2,
             3377400, 1, 8, 1, 0, 0, 0],
            rtol=1e-12, atol=1e-12)
        for src in (
                "h=instbond(-0.01,738000,739000);"
                " s=h.Stored;",
                "h=instbond(0.04,739000,738000);"
                " s=h.Stored;",
                "h=instcbond(0.03,738000,739000);"
                " s=h.Stored;",
                "h=instcbond(0.03,738000,739000,0);"
                " s=h.Stored;",
                "h=instcap(-0.01,738000,739000);"
                " s=h.Stored;",
                "h=instcap(0.03,738000,738000);"
                " s=h.Stored;",
                "h=instfloor(0.03,0,739000);"
                " s=h.Stored;",
                "h=instfloor([0.03 0.04],738000,739000);"
                " s=h.Stored;",
                "h=instfixed(0.03,738000); s=h.Stored;",
                "h=instfixed(-0.03,738000,739000);"
                " s=h.Stored;",
                "h=instfloat(2,739000,738000);"
                " s=h.Stored;",
                "h=instfloat(2,738000,739000,4);"
                " s=h.Stored;",
                "h=instswap(0.02,738000,737000);"
                " s=h.Stored;",
                "h=instswap(0.02,-1,739000);"
                " s=h.Stored;",
                "h=instcf([5 105],[738500],738000);"
                " s=h.Stored;",
                "h=instcf([5 105],[737500 739000],738000);"
                " s=h.Stored;"):
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_fuzz_three_seeds(self):
        cases = elements = mismatches = 0

        def check(got, want, tol=1e-9):
            nonlocal elements, mismatches
            g = np.asarray(got, dtype=float).ravel()
            w = np.asarray(want, dtype=float).ravel()
            elements += w.size
            if g.shape != w.shape or not np.allclose(
                    g, w, rtol=tol, atol=1e-10):
                mismatches += 1
                if mismatches <= 3:
                    print("mismatch", g, w)

        mk = row

        for seed in (818, 1818, 2818):
            rng = random.Random(seed)
            for case in range(90):
                # fresh date pair per case: instruments
                # accumulate 1..8 across types
                settle = 700000 + seed * 1000 + case * 7
                tenor = rng.randint(30, 3650)
                maturity = settle + tenor
                mid = settle + tenor // 2
                r1 = rng.randint(0, 900) / 10000
                r2 = rng.randint(0, 900) / 10000
                r3 = rng.randint(0, 900) / 10000
                r4 = rng.randint(0, 900) / 10000
                r5 = rng.randint(0, 900) / 10000
                spread = rng.randint(-200, 400)
                r7 = rng.randint(-500, 900) / 10000
                conv = rng.randint(1, 400) / 100
                amt1 = rng.randint(1, 50)
                amt2 = rng.randint(50, 150)
                want = (
                    mk(1, 3, r1, settle, maturity, 0, 1)
                    + mk(2, 4, r2, settle, maturity,
                         conv, 2)
                    + mk(3, 3, r3, settle, maturity, 0, 3)
                    + mk(4, 3, r4, settle, maturity, 0, 4)
                    + mk(5, 3, r5, settle, maturity, 0, 5)
                    + mk(6, 3, spread, settle, maturity,
                         0, 6)
                    + mk(7, 3, r7, settle, maturity, 0, 7)
                    + mk(8, 3, amt1 + amt2, settle,
                         maturity, 2, 8))
                fields = " ".join(
                    f"{v}.{f}" for v in "abcdefgh"
                    for f in FIELDS)
                src_code = (
                    f"a=instbond({r1},{settle},"
                    f"{maturity});"
                    f" b=instcbond({r2},{settle},"
                    f"{maturity},{conv});"
                    f" c=instcap({r3},{settle},"
                    f"{maturity});"
                    f" d=instfloor({r4},{settle},"
                    f"{maturity});"
                    f" e=instfixed({r5},{settle},"
                    f"{maturity});"
                    f" f=instfloat({spread},{settle},"
                    f"{maturity});"
                    f" g=instswap({r7},{settle},"
                    f"{maturity});"
                    f" h=instcf([{amt1} {amt2}],"
                    f"[{mid} {maturity}],{settle});"
                    f" s=[{fields}];")
                e = env(src_code)
                check(val(e), want)
                cases += 1
        print(f"fuzz818 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 250)
        self.assertGreaterEqual(elements, 10000)

    # ---- D1-D8 pins (expectedFailure) ----

    @unittest.expectedFailure
    def test_d1_return_shape(self):
        # documented constructors return an InstSet
        # structure with FinObj/IndexTable/Type fields;
        # registry core Priced is 0
        e = env("h=instbond(0.04,738000,739000);"
                " s=h.Priced;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d2_bond_pricing(self):
        # documented Bond instruments price through
        # intenvprice/bondbyzero; Priced is 0
        e = env("h=instbond(0.04,738000,739000);"
                " s=h.Priced;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d3_cbond_pricing(self):
        # documented CBond instruments price with
        # conversion; Priced is 0
        e = env("h=instcbond(0.03,738000,739000,1.5);"
                " s=h.Priced;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d4_cap_floor_pricing(self):
        # documented Cap/Floor instruments price from
        # rate trees; Priced is 0
        e = env("h=instcap(0.035,738000,739000);"
                " s=h.Priced;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d5_fixed_float_pricing(self):
        # documented Fixed/Float instruments price by
        # zero curves; Priced is 0
        e = env("h=instfloat(2,738000,739000);"
                " s=h.Priced;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d6_swap_sensitivities(self):
        # documented Swap instruments carry sensitivities
        # and hedging; Hedged is 0
        e = env("h=instswap(0.025,738000,739000);"
                " s=h.Hedged;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d7_cashflow_pricing(self):
        # documented CashFlow instruments price by
        # discounting; Priced is 0
        e = env("h=instcf([5 105],[738500 739000],"
                "738000); s=h.Priced;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d8_unbuilt_names(self):
        # documented instasian/instadd/intenvset etc.
        # remain unbuilt and nothing is priced;
        # Priced is 0
        e = env("h=instfixed(0.03,738000,739000);"
                " s=h.Priced;")
        self.assertEqual(val(e)[0], 1)


if __name__ == "__main__":
    unittest.main()
