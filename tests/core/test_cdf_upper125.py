#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for plan-2 step 125 (Lane 1): MATLAB 'upper' option on the
distribution cdf builtins, recorded as a gap at step 122 (all eight
probed cdfs raised an argument error with 'upper').

Witness: independent SciPy survival functions (scipy.stats *.sf),
recomputed here, never 1-cdf.  Extreme-tail cases are chosen where
the plain cdf saturates to exactly 1.0 in double precision, so a
naive 1-cdf implementation returns 0 while the true upper tail is
still representable; those cases are the point of MATLAB's option.

MATLAB supports 'upper' on all 23 distribution cdfs below.
mvncdf/copulacdf/ecdf have no 'upper' form in MATLAB and are out.
"""
import unittest

import numpy as np
from scipy import stats

import mr


def val(src):
    return float(mr.run_source(src).env["y"][0, 0])


# (taraz call, scipy sf value) -- moderate points, one per cdf.
MODERATE = [
    ("normcdf(1.3,0.5,2,'upper')", stats.norm.sf(1.3, 0.5, 2)),
    ("tcdf(1.3,7,'upper')", stats.t.sf(1.3, 7)),
    ("chi2cdf(9,4,'upper')", stats.chi2.sf(9, 4)),
    ("fcdf(2.5,3,12,'upper')", stats.f.sf(2.5, 3, 12)),
    ("gamcdf(3,2,1.5,'upper')", stats.gamma.sf(3, 2, scale=1.5)),
    ("betacdf(0.7,2,3,'upper')", stats.beta.sf(0.7, 2, 3)),
    ("poisscdf(6,3,'upper')", stats.poisson.sf(6, 3)),
    ("binocdf(7,12,0.4,'upper')", stats.binom.sf(7, 12, 0.4)),
    ("expcdf(2.5,1.5,'upper')", stats.expon.sf(2.5, scale=1.5)),
    ("logncdf(2.5,0.3,0.7,'upper')",
     stats.lognorm.sf(2.5, 0.7, scale=np.exp(0.3))),
    ("wblcdf(1.8,2,1.5,'upper')",
     stats.weibull_min.sf(1.8, 1.5, scale=2)),
    ("unifcdf(0.7,0,2,'upper')", stats.uniform.sf(0.7, 0, 2)),
    ("geocdf(4,0.3,'upper')", 0.7 ** 5),
    ("hygecdf(4,50,15,12,'upper')",
     stats.hypergeom.sf(4, 50, 15, 12)),
    ("nbincdf(6,3,0.4,'upper')", stats.nbinom.sf(6, 3, 0.4)),
    ("unidcdf(7,20,'upper')", 13 / 20),
    ("raylcdf(1.8,1.2,'upper')", stats.rayleigh.sf(1.8, scale=1.2)),
    ("evcdf(0.8,0.2,1.3,'upper')",
     stats.gumbel_l.sf(0.8, loc=0.2, scale=1.3)),
    ("gevcdf(1.2,0.15,1.3,0.2,'upper')",
     stats.genextreme.sf(1.2, -0.15, loc=0.2, scale=1.3)),
    ("gevcdf(1.2,-0.2,1.3,0.2,'upper')",
     stats.genextreme.sf(1.2, 0.2, loc=0.2, scale=1.3)),
    ("gpcdf(1.5,0.2,1.1,0.3,'upper')",
     stats.genpareto.sf(1.5, 0.2, loc=0.3, scale=1.1)),
    ("gpcdf(1.5,-0.2,1.1,0.3,'upper')",
     stats.genpareto.sf(1.5, -0.2, loc=0.3, scale=1.1)),
    ("nctcdf(1.3,7,1.5,'upper')", stats.nct.sf(1.3, 7, 1.5)),
    ("ncfcdf(2.5,3,12,2,'upper')", stats.ncf.sf(2.5, 3, 12, 2)),
    ("ncx2cdf(12,4,3,'upper')", stats.ncx2.sf(12, 4, 3)),
]

# Extreme upper tails: plain cdf == 1.0 exactly in double, so
# 1-cdf == 0, while the true tail below is representable.
EXTREME = [
    ("normcdf(10,0,1,'upper')", stats.norm.sf(10)),
    ("tcdf(200,5,'upper')", stats.t.sf(200, 5)),
    ("chi2cdf(300,3,'upper')", stats.chi2.sf(300, 3)),
    ("fcdf(10000,5,10,'upper')", stats.f.sf(10000, 5, 10)),
    ("gamcdf(200,2,1,'upper')", stats.gamma.sf(200, 2)),
    ("betacdf(0.9999999,2,3,'upper')", stats.beta.sf(0.9999999, 2, 3)),
    ("poisscdf(80,2,'upper')", stats.poisson.sf(80, 2)),
    ("binocdf(99,100,0.5,'upper')", stats.binom.sf(99, 100, 0.5)),
    ("expcdf(100,1,'upper')", stats.expon.sf(100)),
    ("logncdf(22026.465794806718,0,1,'upper')",
     stats.lognorm.sf(np.exp(10), 1)),
    ("wblcdf(10,1,2,'upper')", stats.weibull_min.sf(10, 2)),
    ("geocdf(200,0.5,'upper')", 0.5 ** 201),
    ("hygecdf(11,50,15,12,'upper')",
     stats.hypergeom.sf(11, 50, 15, 12)),
    ("nbincdf(200,3,0.5,'upper')", stats.nbinom.sf(200, 3, 0.5)),
    ("raylcdf(12,1,'upper')", stats.rayleigh.sf(12)),
    ("evcdf(5,0,1,'upper')", stats.gumbel_l.sf(5)),
    ("gevcdf(30,0.1,1,0,'upper')", stats.genextreme.sf(30, -0.1)),
    ("gpcdf(50,0.2,1,0,'upper')", stats.genpareto.sf(50, 0.2)),
    ("nctcdf(200,5,1,'upper')", stats.nct.sf(200, 5, 1)),
    ("ncfcdf(10000,5,10,2,'upper')", stats.ncf.sf(10000, 5, 10, 2)),
    ("ncx2cdf(300,3,2,'upper')", stats.ncx2.sf(300, 3, 2)),
]


class TestCdfUpperModerate(unittest.TestCase):
    def test_all_23_cdfs_moderate(self):
        for call, want in MODERATE:
            with self.subTest(call=call):
                got = val(f"y={call};")
                self.assertAlmostEqual(got / want, 1.0, delta=1e-10)

    def test_cdf_plus_upper_is_one(self):
        for plain, upper in [
                ("normcdf(0.7,0,1)", "normcdf(0.7,0,1,'upper')"),
                ("tcdf(-0.4,9)", "tcdf(-0.4,9,'upper')"),
                ("poisscdf(3,2)", "poisscdf(3,2,'upper')"),
                ("gevcdf(0.5,-0.1,1,0)",
                 "gevcdf(0.5,-0.1,1,0,'upper')")]:
            self.assertAlmostEqual(val(f"y={plain};")
                                   + val(f"y={upper};"), 1.0,
                                   delta=1e-12)

    def test_defaults_and_case_insensitive(self):
        self.assertAlmostEqual(val("y=normcdf(1,'upper');"),
                               stats.norm.sf(1), delta=1e-14)
        self.assertAlmostEqual(val("y=normcdf(1,0,1,'UPPER');"),
                               stats.norm.sf(1), delta=1e-14)
        self.assertAlmostEqual(val("y=gpcdf(1.5,0.2,1.1,'upper');"),
                               stats.genpareto.sf(1.5, 0.2, scale=1.1),
                               delta=1e-12)

    def test_broadcast_array(self):
        r = mr.run_source("y=normcdf([0 1 2],0,1,'upper');")
        got = np.asarray(r.env["y"], dtype=float).ravel()
        np.testing.assert_allclose(got, stats.norm.sf([0, 1, 2]),
                                   rtol=1e-13)

    def test_support_edges(self):
        self.assertEqual(val("y=expcdf(-1,1,'upper');"), 1.0)
        self.assertEqual(val("y=binocdf(10,10,0.5,'upper');"), 0.0)
        self.assertEqual(val("y=binocdf(-1,10,0.5,'upper');"), 1.0)
        self.assertEqual(val("y=unidcdf(20,20,'upper');"), 0.0)
        self.assertEqual(val("y=unifcdf(3,0,2,'upper');"), 0.0)
        # gev with k<0 has a finite upper endpoint mu-sigma/k = 5
        self.assertEqual(val("y=gevcdf(6,-0.2,1,0,'upper');"), 0.0)
        # gp with k<0 ends at theta-sigma/k = 5
        self.assertEqual(val("y=gpcdf(6,-0.2,1,0,'upper');"), 0.0)


class TestCdfUpperExtreme(unittest.TestCase):
    def test_extreme_tails_do_not_saturate(self):
        for call, want in EXTREME:
            with self.subTest(call=call):
                got = val(f"y={call};")
                self.assertGreater(got, 0.0)
                self.assertAlmostEqual(got / want, 1.0, delta=1e-8)


class TestCdfUpperSeeded(unittest.TestCase):
    def test_seeded_against_scipy(self):
        rng = np.random.default_rng(125)
        cases = []
        for _ in range(12):
            x = rng.normal(0, 3)
            cases.append((f"normcdf({x!r},0.5,1.7,'upper')",
                          stats.norm.sf(x, 0.5, 1.7)))
            nu = rng.uniform(0.5, 30)
            t = rng.normal(0, 4)
            cases.append((f"tcdf({t!r},{nu!r},'upper')",
                          stats.t.sf(t, nu)))
            a, b = rng.uniform(0.3, 8, 2)
            cases.append((f"gamcdf({abs(x) + 0.1!r},{a!r},{b!r},"
                          f"'upper')",
                          stats.gamma.sf(abs(x) + 0.1, a, scale=b)))
            lam = rng.uniform(0.2, 20)
            k = int(rng.integers(0, 40))
            cases.append((f"poisscdf({k},{lam!r},'upper')",
                          stats.poisson.sf(k, lam)))
            d1, d2 = rng.uniform(0.5, 20, 2)
            fv = abs(rng.normal(0, 5)) + 0.01
            cases.append((f"fcdf({fv!r},{d1!r},{d2!r},'upper')",
                          stats.f.sf(fv, d1, d2)))
            u = rng.uniform(0.01, 0.99)
            cases.append((f"betacdf({u!r},{a!r},{b!r},'upper')",
                          stats.beta.sf(u, a, b)))
        for call, want in cases:
            with self.subTest(call=call):
                got = val(f"y={call};")
                self.assertAlmostEqual(got, want, delta=1e-10)


class TestCdfUpperRejected(unittest.TestCase):
    def test_unknown_option_errors(self):
        with self.assertRaises(Exception):
            val("y=normcdf(1,0,1,'lower');")

    def test_upper_only_on_cdf(self):
        with self.assertRaises(Exception):
            val("y=normpdf(1,0,1,'upper');")
        with self.assertRaises(Exception):
            val("y=norminv(0.9,0,1,'upper');")


if __name__ == "__main__":
    unittest.main()
