#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 617: Communications D1-D7 of step 614.

New documented names: ldpcDecoderConfig, ldpcDecode,
ldpcQuasiCyclicMatrix (all absent before this step).
Overrides: class, isa, double, size, numel, sum, prod, inv,
det, ldpcEncoderConfig, semianalytic, berfit, gfrank,
gflineq, gfroots, plus gf operator hooks chained to the
previous hooks.  Witnesses are independent: brute-force
GF(2^3) arithmetic, the documented WLAN default dimensions
and quasi-cyclic shift example, encode/decode round trips
with H*c=0, berawgn analytic curves for the documented
semianalytic types, the documented berfit examples, and
brute-force field-format linear algebra.  Honest remainders
pinned expectedFailure: D2 legacy names kept by design, D7
exact optimizer iteration count, and ldpcPCM (documented
since R2025a but its IEEE 802.15.4ab matrix is unavailable,
so it was not invented).
"""
import unittest

import numpy as np

import mr

NEW = "ldpcDecoderConfig ldpcDecode ldpcQuasiCyclicMatrix".split()
REJECTED = ("freqoffset blockintrlv genintrlv par2gen "
            "gftuplechk crcGenerator crcDetector ldpcEncoder "
            "ldpcDecoder semianalyticBER").split()


def env(src):
    return mr.run_source(src).env


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


def gf8_mul(x, y):
    result = 0
    while y:
        if y & 1:
            result ^= x
        y >>= 1
        x <<= 1
        if x & 8:
            x ^= 11
    return result


class TestCompat617(unittest.TestCase):
    def test_new_and_rejected_names(self):
        self.assertEqual(len(NEW), 3)
        for n in NEW:
            self.assertIn(n, mr.BUILTINS, n)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS, n)

    # ldpcPCM is documented (R2025a) but its standard matrix
    # is unavailable here; not invented
    @unittest.expectedFailure
    def test_ldpcpcm_documented_but_absent(self):
        e = env("H=ldpcPCM(648,324); s=size(H);")
        np.testing.assert_allclose(get(e).ravel(), [324, 648])

    # D1: class names and Galois arithmetic vs brute force
    def test_d1_class_and_gf_arithmetic(self):
        e = env(
            "y=gf([1 2],3); c=crcConfig();"
            " e=ldpcEncoderConfig([1 1 0;0 1 1]);"
            " d=ldpcDecoderConfig([1 1 0;0 1 1]);"
            " s=[strcmp(class(y),'gf') "
            "strcmp(class(c),'crcConfig') "
            "strcmp(class(e),'ldpcEncoderConfig') "
            "strcmp(class(d),'ldpcDecoderConfig') "
            "isa(y,'gf') strcmp(class(3),'double') "
            "strcmp(class(struct('a',1)),'struct')];")
        np.testing.assert_allclose(get(e).ravel(), np.ones(7),
                                   atol=0)
        a = np.array([[3, 5], [6, 7]])
        b = np.array([[2, 1], [4, 6]])
        e = env("a=gf([3 5;6 7],3); b=gf([2 1;4 6],3);"
                " s=double(a+b); t=double(a.*b);"
                " u=double(a*b); v=double(a./b);")
        np.testing.assert_allclose(get(e), a ^ b, atol=0)
        np.testing.assert_allclose(
            get(e, "t"),
            [[gf8_mul(int(x), int(y)) for x, y in zip(ra, rb)]
             for ra, rb in zip(a, b)], atol=0)
        want = np.zeros((2, 2), dtype=int)
        for i in range(2):
            for j in range(2):
                acc = 0
                for k in range(2):
                    acc ^= gf8_mul(int(a[i, k]), int(b[k, j]))
                want[i, j] = acc
        np.testing.assert_allclose(get(e, "u"), want, atol=0)
        # (a./b).*b == a elementwise
        e = env("a=gf([3 5;6 7],3); b=gf([2 1;4 6],3);"
                " s=double((a./b).*b); t=double(a^2);"
                " u=double(a.^[1 2;0 3]); v=double(-a);")
        np.testing.assert_allclose(get(e), a, atol=0)
        np.testing.assert_allclose(get(e, "v"), a, atol=0)
        # solve and inverse: a*x = b, a*inv(a) = I
        e = env("a=gf([3 5;6 7],3); b=gf([1;2],3);"
                " x=a\\b; s=double(a*x);"
                " t=double(a*inv(a)); u=double(det(a));"
                " v=[size(a) numel(a) double(a(2,1)) "
                "double(sum(a))];")
        np.testing.assert_allclose(get(e).ravel(), [1, 2],
                                   atol=0)
        np.testing.assert_allclose(get(e, "t"), np.eye(2),
                                   atol=0)
        det = gf8_mul(3, 7) ^ gf8_mul(5, 6)
        np.testing.assert_allclose(get(e, "u").ravel(), [det],
                                   atol=0)
        np.testing.assert_allclose(
            get(e, "v").ravel(),
            [2, 2, 4, 6, 3 ^ 6, 5 ^ 7], atol=0)

    # D2: legacy names kept by design for legacy code
    @unittest.expectedFailure
    def test_d2_legacy_removed(self):
        e = env("s=[exist('oqpskmod') exist('oqpskdemod') "
                "exist('randint')];")
        np.testing.assert_allclose(get(e).ravel(), [0, 0, 0])

    def test_d2_legacy_default_phase(self):
        # zeroth Gray symbol at pi/4 (modern PhaseOffset 0);
        # even sample carries zero initial Q
        e = env("y=oqpskmod(0); s=[real(y) imag(y)];")
        np.testing.assert_allclose(
            get(e), [[np.sqrt(0.5), 0.0],
                     [np.sqrt(0.5), np.sqrt(0.5)]],
            atol=1e-12)

    # D3: quasi-cyclic documented shift, default WLAN config,
    # decoder round trips for every documented algorithm
    def test_d3_ldpc(self):
        e = env("H=ldpcQuasiCyclicMatrix(4,[0 1 2 3]); s=H;")
        want = np.zeros((4, 16))
        for block, shift in enumerate([0, 1, 2, 3]):
            for r in range(4):
                want[r, block * 4 + (r + shift) % 4] = 1
        np.testing.assert_allclose(get(e), want, atol=0)
        e = env("c=ldpcEncoderConfig(); d=ldpcDecoderConfig();"
                " s=[c.BlockLength c.NumInformationBits "
                "c.NumParityCheckBits c.CodeRate "
                "size(c.ParityCheckMatrix) "
                "sum(c.ParityCheckMatrix(:)) "
                "double(strcmp(d.Algorithm,'bp'))];")
        np.testing.assert_allclose(
            get(e).ravel(),
            [648, 540, 108, 5 / 6, 108, 648, 2376, 1],
            atol=1e-12)
        e = env("e=ldpcEncoderConfig(); d=ldpcDecoderConfig(e);"
                " msg=mod((1:540)',2); w=ldpcEncode(msg,e);"
                " llr=4*(1-2*w); llr(1)=-0.5; llr(100)=-0.5;"
                " [y,n,p]=ldpcDecode(llr,d,50);"
                " s=[sum(abs(y-msg)) n sum(p) "
                "sum(mod(e.ParityCheckMatrix*w,2))];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [0, 1, 0, 0], atol=0)
        for alg in ("bp", "layered-bp", "norm-min-sum",
                    "offset-min-sum"):
            e = env(
                f"e=ldpcEncoderConfig([1 1 0 1 0;0 1 1 0 1]);"
                f" c=ldpcDecoderConfig(e,'{alg}');"
                " w=ldpcEncode([1;0;1],e);"
                " llr=5*(1-2*w); llr(1)=-1;"
                " [y,n,p]=ldpcDecode(llr,c,20);"
                " [yw,nw,pw]=ldpcDecode(llr,c,20,"
                "'OutputFormat','whole',"
                "'DecisionType','soft');"
                " s=[y' sum(p) size(yw,1) sum(pw)];")
            np.testing.assert_allclose(
                get(e).ravel(), [1, 0, 1, 0, 5, 0], atol=0,
                err_msg=alg)
        with self.assertRaises(mr.EvalError):
            env("c=ldpcDecoderConfig([1 1 0;0 1 1],'banana');")
        with self.assertRaises(mr.EvalError):
            env("H=ldpcQuasiCyclicMatrix(2,[0 2]);")

    # D4: documented semianalytic types vs berawgn analytic
    def test_d4_semianalytic_documented_types(self):
        cases = [
            ("psk/nondiff", 4, "berawgn([0 4 8],'psk',4,"
             "'nondiff')", 0.05),
            ("psk/diff", 4, "berawgn([0 4 8],'psk',4,'diff')",
             0.05),
            ("dpsk", 2, "berawgn([0 4 8],'dpsk',2)", 1e-9),
            ("dpsk", 4, "berawgn([0 4 8],'dpsk',4)", 0.05),
            ("oqpsk", 4, "berawgn([0 4 8],'oqpsk')", 0.05),
            ("msk/nondiff", 2, "berawgn([0 4 8],'msk','on')",
             1e-9),
            ("msk/diff", 2, "berawgn([0 4 8],'msk','off')",
             1e-9),
        ]
        for modtype, m, reference, tol in cases:
            e = env(f"tx=pskmod((0:{m - 1})',{m});"
                    f" b=semianalytic(tx,tx,'{modtype}',{m},"
                    "1,1,1,[0 4 8]); s=b;"
                    f" t={reference};")
            np.testing.assert_allclose(
                get(e), get(e, "t"), rtol=tol, atol=1e-12,
                err_msg=modtype)
        # 'fsk' and plain 'msk' are not documented modtypes
        for bad in ("'fsk',2", "'msk',2", "'oqpsk',2",
                    "'dpsk',8"):
            with self.assertRaises(mr.EvalError, msg=bad):
                env(f"b=semianalytic([1;-1],[1;-1],{bad},"
                    "1,1,1,4);")

    # D5: berfit zero data, options caps, plotting forms
    def test_d5_berfit_zero_options_plot(self):
        e = env("f=berfit(0:4,[.2 .1 .05 .01 0]);"
                " s=[f(1) f(end) double(all(diff(f)<0))];")
        s = get(e).ravel()
        self.assertTrue(np.all(np.isfinite(s)))
        self.assertEqual(s[2], 1.0)
        e = env("options=optimset('MaxFunEvals',50,"
                "'MaxIter',20);"
                " [f,p]=berfit(0:4,[.2 .1 .05 .01 .002],[],"
                "options,'exp');"
                " s=[p.funcCount double(strcmp(p.exitState,"
                "'The maximum number of function evaluations "
                "was exceeded.'))];")
        s = get(e).ravel()
        self.assertLessEqual(s[0], 51)
        self.assertEqual(s[1], 1.0)
        # documented plotting forms run without error
        env("berfit(0:3,[.2 .1 .05 .01]);")
        env("berfit(-10:3:15,[0.3361 0.3076 0.2470 0.1878 "
            "0.1212 0.0845 0.0650 0.0540 0.0474],[],[],"
            "'all');")
        # documented best-fit example still selects polyRatio
        e = env("[f,p]=berfit(0:13,[.2 .15 .13 .12 .08 .09 "
                ".08 .07 .06 .04 .03 .02 .01 .004]);"
                " s=[double(strcmp(p.fitType,'polyRatio')) "
                "f(1) f(end) p.sumSqErr];")
        s = get(e).ravel()
        self.assertEqual(s[0], 1.0)
        self.assertAlmostEqual(s[1], 0.2, delta=0.01)
        self.assertAlmostEqual(s[2], 0.004, delta=0.001)

    # D6: field exponential format vs brute force
    def test_d6_field_format(self):
        e = env("field=gftuple((-1:6)',3);"
                " [x,tf]=gflineq([0 -inf;-inf 0],[1;2],field);"
                " s=[x' tf];"
                " [x2,tf2]=gflineq([0 0;0 0],[0;1],field);"
                " t=[isempty(x2) tf2];"
                " u=[gfrank([0 -inf;-inf 0],field) "
                "gfrank([-inf -inf;-inf -inf],field)];")
        np.testing.assert_allclose(get(e).ravel(), [1, 2, 1],
                                   atol=0)
        np.testing.assert_allclose(get(e, "t").ravel(), [1, 0],
                                   atol=0)
        np.testing.assert_allclose(get(e, "u").ravel(), [2, 0],
                                   atol=0)
        # polynomial alpha^0 + alpha^1 x + alpha^0 x^2 over
        # GF(8): roots by brute force with alpha=2
        coeffs = [1, 2, 1]
        roots = []
        for cand in range(8):
            value = 0
            for c in coeffs[::-1]:
                value = gf8_mul(value, cand) ^ c
            if value == 0:
                roots.append(cand)
        e = env("field=gftuple((-1:6)',3);"
                " r=gfroots([0 1 0],field); s=r';")
        # exponential format of each root (alpha=2)
        exp_of = {0: -np.inf}
        value = 1
        for exponent in range(7):
            exp_of[value] = float(exponent)
            value = gf8_mul(value, 2)
        np.testing.assert_allclose(
            sorted(get(e).ravel()),
            sorted(exp_of[r] for r in roots), atol=0)
        # odd characteristic field GF(3^2)
        e = env("field=gftuple((-1:7)',2,3);"
                " [x,tf]=gflineq([0 -inf;-inf 0],[3;5],field);"
                " s=[x' tf];")
        np.testing.assert_allclose(get(e).ravel(), [3, 5, 1],
                                   atol=0)

    # D7: exact documented optimizer path not reproduced
    @unittest.expectedFailure
    def test_d7_berfit_optimizer_path(self):
        e = env("M=8; EbN0=3:10;"
                " berdata=berfading(EbN0,'psk',M,2);"
                " noisydata=berdata.*"
                "[.93 .92 1 .59 .08 .15 .01 .01];"
                " [f,p]=berfit(EbN0,noisydata,EbN0,[],'exp');"
                " s=[p.funcCount p.iterations];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [10001, 6193])

    def test_d7_berfit_near_documented(self):
        e = env("M=8; EbN0=3:10;"
                " berdata=berfading(EbN0,'psk',M,2);"
                " noisydata=berdata.*"
                "[.93 .92 1 .59 .08 .15 .01 .01];"
                " [f,p]=berfit(EbN0,noisydata,EbN0,[],'exp');"
                " s=[p.funcCount p.iterations p.sumSqErr];"
                " t=f;")
        s = get(e).ravel()
        self.assertEqual(s[0], 10001)
        self.assertAlmostEqual(s[2], 2.7499, delta=0.02)
        np.testing.assert_allclose(
            get(e, "t").ravel(),
            [0.1247, 0.0727, 0.0376, 0.0168, 0.0064,
             0.0020, 0.0005, 0.0001],
            rtol=0.12, atol=2e-5)


if __name__ == "__main__":
    unittest.main()
