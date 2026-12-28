# -*- coding: utf-8 -*-
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""نگهبان گام ۶۴۱ — نقص‌های LTE ‏D1 تا D8 گام ۶۳۸.

شاهدها: جدول‌های مستند MathWorks (lteOFDMInfo برای
MBSFN و Nfft سفارشی، lteSCFDMAInfo برای NB-IoT،
اندازه‌های نرم lteSymbolDemodulate، مثال
lteCellRSIndices و lteDLPrecode)، جایگاه همگام‌سازی
TS 36.211 6.11، دنبالهٔ SSS از ساخت m-sequence
TS 36.211 6.11.2، کتاب‌کد Householder جدول
6.3.4.2.3-2 و رفت‌وبرگشت‌های عددی. سنجاق‌های
expectedFailure فقط زیرموردهای وارسی‌نشده‌اند و در
گزارش compat641-fa.md نام برده شده‌اند.
"""

import math
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


def arr(e, key="s"):
    return np.asarray(e[key], dtype=float)


def carr(e, key="s"):
    a = np.asarray(e[key], dtype=complex)
    return a[:, :, 0] if a.ndim == 3 else a


def lit_col(vals):
    return "[" + ";".join(repr(float(v)) for v in vals) + "]"


class D1Mbsfn(unittest.TestCase):
    def info(self, scs, nrb=50):
        e = env(
            "i=lteOFDMInfo(struct('NDLRB',%d,"
            "'CyclicPrefix','Extended',"
            "'SubcarrierSpacing',%s));"
            "s=[i.Nfft i.NSCPRB i.SamplingRate];"
            "c=i.CyclicPrefixLengths;" % (nrb, scs))
        return arr(e).ravel(), arr(e, "c").ravel()

    def test_documented_table_50rb(self):
        # MathWorks lteOFDMInfo, 10 MHz MBSFN table
        cases = [
            ("7.5", 2048, 24, [512] * 6),
            ("2.5", 6144, 72, [1536] * 2),
            ("1.25", 12288, 144, [3072]),
            ("0.37", 41472, 486, [4608]),
        ]
        for scs, nfft, nscprb, cps in cases:
            head, got_cps = self.info(scs)
            self.assertEqual(head[0], nfft, scs)
            self.assertEqual(head[1], nscprb, scs)
            self.assertAlmostEqual(head[2], 15360000,
                                   places=3, msg=scs)
            self.assertEqual(list(got_cps), cps, scs)

    def test_other_bandwidth_scales(self):
        # 6 RB base Nfft 128; 7.5 kHz doubles it
        head, cps = self.info("7.5", nrb=6)
        self.assertEqual(head[0], 256)
        self.assertEqual(list(cps), [64] * 6)
        self.assertAlmostEqual(head[2], 1920000, places=3)

    def test_grid_size(self):
        e = env("s=lteDLResourceGridSize(struct("
                "'NDLRB',50,'CyclicPrefix','Extended',"
                "'SubcarrierSpacing',7.5,'CellRefP',2));")
        self.assertEqual(list(arr(e).ravel()),
                         [1200, 6, 2])

    def test_modulate_demodulate_roundtrip(self):
        rng = np.random.default_rng(641)
        grid = rng.standard_normal((144, 6)) \
            + 1j * rng.standard_normal((144, 6))
        lit = "[" + ";".join(
            " ".join("(%r+%rj)" % (z.real, z.imag)
                     for z in row) for row in grid) + "]"
        e = env(
            "e=struct('NDLRB',6,'CyclicPrefix',"
            "'Extended','SubcarrierSpacing',7.5);"
            "g=%s; w=lteOFDMModulate(e,g);"
            "s=lteOFDMDemodulate(e,w); n=length(w);"
            % lit)
        self.assertEqual(arr(e, "n").ravel()[0],
                         6 * (256 + 64))
        np.testing.assert_allclose(carr(e), grid,
                                   atol=1e-9)

    def test_normal_cp_spacing_rejected(self):
        with self.assertRaises(Exception):
            env("lteOFDMInfo(struct('NDLRB',50,"
                "'SubcarrierSpacing',7.5));")


class D1NbIot(unittest.TestCase):
    def test_info_15khz(self):
        e = env("i=lteSCFDMAInfo(struct("
                "'NBULSubcarrierSpacing','15kHz'));"
                "s=[i.SamplingRate i.Nfft "
                "i.NBULGapSamples]; c=i.CyclicPrefixLengths;")
        self.assertEqual(list(arr(e).ravel()),
                         [1920000, 128, 0])
        self.assertEqual(
            list(arr(e, "c").ravel()),
            [10, 9, 9, 9, 9, 9, 9,
             10, 9, 9, 9, 9, 9, 9])

    def test_info_375khz_documented_example(self):
        # MathWorks example: NULRB=50 then NB field
        e = env("ue=struct('NULRB',50,"
                "'NBULSubcarrierSpacing','3.75kHz');"
                "i=lteSCFDMAInfo(ue);"
                "s=[i.SamplingRate i.Nfft "
                "i.NBULGapSamples]; c=i.CyclicPrefixLengths;")
        self.assertEqual(list(arr(e).ravel()),
                         [1920000, 512, 144])
        self.assertEqual(list(arr(e, "c").ravel()),
                         [16] * 14)

    def _roundtrip(self, scs, rows):
        rng = np.random.default_rng(642)
        grid = rng.standard_normal((rows, 7)) \
            + 1j * rng.standard_normal((rows, 7))
        lit = "[" + ";".join(
            " ".join("(%r+%rj)" % (z.real, z.imag)
                     for z in row) for row in grid) + "]"
        e = env(
            "ue=struct('NBULSubcarrierSpacing','%s');"
            "g=%s; w=lteSCFDMAModulate(ue,g);"
            "s=lteSCFDMADemodulate(ue,w); n=length(w);"
            % (scs, lit))
        np.testing.assert_allclose(carr(e), grid,
                                   atol=1e-9)
        return arr(e, "n").ravel()[0]

    def test_roundtrip_15khz_slot_length(self):
        # 7 symbols, CPs 10+9*6=64, 7*128=896 -> 960
        self.assertEqual(
            self._roundtrip("15kHz", 12), 960)

    def test_roundtrip_375khz_slot_length(self):
        # 7*(512+16)+144 gap = 3840 (2 ms at 1.92 MHz)
        self.assertEqual(
            self._roundtrip("3.75kHz", 48), 3840)


class D2TddSync(unittest.TestCase):
    def indices(self, sf, which, duplex="TDD",
                extra=""):
        e = env(
            "e=struct('NDLRB',6,'NCellID',0,"
            "'NSubframe',%d,'DuplexMode','%s');"
            "s=lte%sIndices(e%s);" % (sf, duplex, which,
                                      extra))
        return arr(e).ravel()

    def test_tdd_pss_third_symbol_sf1_sf6(self):
        # k=72 rows; symbol 2 -> indices 2*72+5 .. +66
        for sf in (1, 6):
            ind = self.indices(sf, "PSS")
            self.assertEqual(len(ind), 62, sf)
            self.assertEqual(ind[0], 2 * 72 + 5 + 1)
            self.assertEqual(ind[-1], 2 * 72 + 66 + 1)
        for sf in (0, 2, 5, 9):
            self.assertEqual(
                len(self.indices(sf, "PSS")), 0, sf)

    def test_tdd_sss_last_symbol_sf0_sf5(self):
        for sf in (0, 5):
            ind = self.indices(sf, "SSS")
            self.assertEqual(len(ind), 62, sf)
            self.assertEqual(ind[0], 13 * 72 + 5 + 1)
        for sf in (1, 6):
            self.assertEqual(
                len(self.indices(sf, "SSS")), 0, sf)

    def test_tdd_extended_cp(self):
        e = env("e=struct('NDLRB',6,'NCellID',0,"
                "'NSubframe',0,'DuplexMode','TDD',"
                "'CyclicPrefix','Extended');"
                "s=lteSSSIndices(e);")
        ind = arr(e).ravel()
        self.assertEqual(ind[0], 11 * 72 + 5 + 1)

    def test_fdd_regression(self):
        ind = self.indices(0, "PSS", duplex="FDD")
        self.assertEqual(ind[0], 6 * 72 + 5 + 1)
        ind = self.indices(5, "SSS", duplex="FDD")
        self.assertEqual(ind[0], 12 * 72 + 5 + 1)

    def test_sub_port_column(self):
        e = env("e=struct('NDLRB',6,'NCellID',0,"
                "'NSubframe',1,'DuplexMode','TDD');"
                "s=ltePSSIndices(e,2,'sub 0based');")
        sub = arr(e)
        self.assertEqual(sub.shape, (62, 3))
        self.assertEqual(list(sub[0]), [5, 2, 2])
        self.assertEqual(list(sub[-1]), [66, 2, 2])

    def test_sss_sequence_ts_reference(self):
        # independent m-sequence construction,
        # TS 36.211 6.11.2
        def mseq(init, taps, n=31):
            x = list(init)
            while len(x) < n:
                x.append(sum(x[len(x) - 5 + t]
                             for t in taps) % 2)
            return x[:n]

        xs = mseq([0, 0, 0, 0, 1], [0, 2])
        xc = mseq([0, 0, 0, 0, 1], [0, 3])
        xz = mseq([0, 0, 0, 0, 1], [0, 1, 2, 4])

        def s_tilde(m):
            return [1 - 2 * xs[(i + m) % 31]
                    for i in range(31)]

        def c_tilde(shift):
            return [1 - 2 * xc[(i + shift) % 31]
                    for i in range(31)]

        def z_tilde(m):
            return [1 - 2 * xz[(i + m) % 31]
                    for i in range(31)]

        for nid in (0, 1, 10, 167, 503):
            nid1, nid2 = nid // 3, nid % 3
            q_prime = nid1 // 30
            q = (nid1 + q_prime * (q_prime + 1) // 2) // 30
            m_prime = nid1 + q * (q + 1) // 2
            m0 = m_prime % 31
            m1 = (m0 + m_prime // 31 + 1) % 31
            c0, c1 = c_tilde(nid2), c_tilde(nid2 + 3)
            for sf in (0, 5):
                d = [0] * 62
                for n in range(31):
                    if sf == 0:
                        d[2 * n] = s_tilde(m0)[n] * c0[n]
                        d[2 * n + 1] = s_tilde(m1)[n] \
                            * c1[n] * z_tilde(m0 % 8)[n]
                    else:
                        d[2 * n] = s_tilde(m1)[n] * c0[n]
                        d[2 * n + 1] = s_tilde(m0)[n] \
                            * c1[n] * z_tilde(m1 % 8)[n]
                e = env(
                    "e=struct('NDLRB',6,'NCellID',%d,"
                    "'NSubframe',%d);"
                    "s=real(lteSSS(e)).';"
                    % (nid, sf))
                np.testing.assert_array_equal(
                    arr(e).ravel(), d,
                    err_msg=f"nid={nid} sf={sf}")


class D3CustomNfft(unittest.TestCase):
    def test_documented_sampling_rate(self):
        e = env("i=lteOFDMInfo(struct('NDLRB',75),1536);"
                "s=[i.SamplingRate i.Nfft];"
                "c=i.CyclicPrefixLengths;")
        self.assertEqual(list(arr(e).ravel()),
                         [23040000, 1536])
        self.assertEqual(
            list(arr(e, "c").ravel()),
            [120] + [108] * 6 + [120] + [108] * 6)

    def test_modulate_length_and_roundtrip(self):
        rng = np.random.default_rng(643)
        grid = rng.standard_normal((900, 14)) \
            + 1j * rng.standard_normal((900, 14))
        lit = "[" + ";".join(
            " ".join("(%r+%rj)" % (z.real, z.imag)
                     for z in row) for row in grid) + "]"
        e = env(
            "e=struct('NDLRB',75); g=%s;"
            "w=lteOFDMModulate(e,g,0,1536);"
            "e2=struct('NDLRB',75,'Nfft',1536);"
            "s=lteOFDMDemodulate(e2,w); n=length(w);"
            % lit)
        self.assertEqual(arr(e, "n").ravel()[0],
                         14 * 1536 + 2 * 120 + 12 * 108)
        np.testing.assert_allclose(carr(e), grid,
                                   atol=1e-9)


class D4SoftDemod(unittest.TestCase):
    MODS = [("BPSK", 1, [1.0]),
            ("QPSK", 2, [1 / math.sqrt(2)]),
            ("16QAM", 4, [1 / math.sqrt(10),
                          3 / math.sqrt(10)]),
            ("64QAM", 6, [x / math.sqrt(42)
                          for x in (1, 3, 5, 7)]),
            ("256QAM", 8, [x / math.sqrt(170)
                           for x in range(1, 16, 2)]),
            ("1024QAM", 10, [x / math.sqrt(682)
                             for x in range(1, 32, 2)])]

    def test_documented_magnitudes_all_points(self):
        for mod, qm, mags in self.MODS:
            bits = np.array(
                [[(c >> (qm - 1 - j)) & 1
                  for j in range(qm)]
                 for c in range(2 ** qm)], float)
            e = env(
                "y=lteSymbolModulate(%s,'%s');"
                "s=lteSymbolDemodulate(y,'%s','Soft');"
                % (lit_col(bits.ravel()), mod, mod))
            llr = arr(e).ravel().reshape(-1, qm)
            np.testing.assert_array_equal(
                np.sign(llr), 2 * bits - 1,
                err_msg=mod)
            got = sorted(set(np.round(
                np.abs(llr).ravel(), 9)))
            want = sorted(set(np.round(mags, 9)))
            # every documented magnitude occurs and no
            # other magnitude occurs at the points
            self.assertEqual(got, want, mod)

    def test_corrected_outer_16qam(self):
        # D4 pin correction: sign bits 3/sqrt(10),
        # magnitude bits 1/sqrt(10)
        e = env("s=lteSymbolDemodulate("
                "(3+3i)/sqrt(10),'16QAM','Soft').';")
        a = 1 / math.sqrt(10)
        np.testing.assert_allclose(
            arr(e).ravel(), [-3 * a, -3 * a, a, a],
            atol=1e-12)

    def test_boundary_zero(self):
        # I axis on the magnitude boundary 2/sqrt(10)
        e = env("s=lteSymbolDemodulate("
                "(2+1i)/sqrt(10),'16QAM','Soft').';")
        llr = arr(e).ravel()
        self.assertAlmostEqual(llr[2], 0.0, places=12)
        self.assertLess(llr[0], 0)


class D5ShortConvolutional(unittest.TestCase):
    GEN = (0o133, 0o171, 0o165)

    def reference(self, bits):
        k = len(bits)
        streams = [[] for _ in range(3)]
        for i in range(k):
            reg = [bits[(i - j) % k] for j in range(7)]
            for s, g in enumerate(self.GEN):
                streams[s].append(sum(
                    reg[j] for j in range(7)
                    if (g >> (6 - j)) & 1) % 2)
        return streams[0] + streams[1] + streams[2]

    def test_encode_all_short_patterns(self):
        for k in range(1, 6):
            for code in range(2 ** k):
                bits = [(code >> (k - 1 - j)) & 1
                        for j in range(k)]
                e = env("s=lteConvolutionalEncode(%s).';"
                        % lit_col(bits))
                self.assertEqual(
                    list(arr(e).ravel()),
                    self.reference(bits),
                    f"k={k} bits={bits}")

    def test_decode_short_noiseless_and_noisy(self):
        rng = np.random.default_rng(644)
        for k in range(1, 6):
            for _ in range(20):
                bits = rng.integers(0, 2, k)
                e = env(
                    "b=%s; c=lteConvolutionalEncode(b);"
                    "s=lteConvolutionalDecode"
                    "(2*c-1+0.3*%s).';"
                    % (lit_col(bits),
                       lit_col(rng.standard_normal(3 * k))))
                np.testing.assert_array_equal(
                    arr(e).ravel(), bits)

    def test_length_pin(self):
        e = env("s=length(lteConvolutionalEncode"
                "([1;0;1;1]));")
        self.assertEqual(arr(e).ravel()[0], 12)


class D6Precoding(unittest.TestCase):
    def test_documented_4ant_example(self):
        # MathWorks lteDLPrecode example, PMI 1 rank 3
        e = env("s=lteDLPrecode(eye(3),4,"
                "'SpatialMux',1).';")
        a = 1 / math.sqrt(12)
        want = a * np.array(
            [[1, -1j, -1],
             [1j, 1, 1j],
             [-1, -1j, 1],
             [-1j, 1, -1j]], dtype=complex)
        np.testing.assert_allclose(carr(e), want,
                                   atol=1e-12)

    def test_codebook4_orthonormal_all(self):
        for idx in range(16):
            for v in range(1, 5):
                e = env(
                    "s=lteDLPrecode(eye(%d),4,"
                    "'SpatialMux',%d);" % (v, idx))
                w = carr(e)          # v x 4 = W^T
                gram = w.conj() @ w.T
                np.testing.assert_allclose(
                    gram, np.eye(v) / v, atol=1e-12,
                    err_msg=f"idx={idx} v={v}")

    def test_codebook2_rank2_corrected(self):
        cases = {
            0: [[1, 0], [0, 1]],
            1: [[1, 1], [1, -1]],
            2: [[1, 1], [1j, -1j]],
        }
        for idx, want in cases.items():
            e = env("s=lteDLPrecode(eye(2),2,"
                    "'SpatialMux',%d);" % idx)
            # eye input gives W^T
            np.testing.assert_allclose(
                carr(e),
                np.array(want, dtype=complex).T
                / math.sqrt(2), atol=1e-12)

    def test_cdd2_formula(self):
        # y(i)=W D(i) U x, W=codebook0 rank2,
        # U=DFT2/sqrt(2), D(i)=diag(1,(-1)^i)
        rng = np.random.default_rng(645)
        x = rng.standard_normal((6, 2)) \
            + 1j * rng.standard_normal((6, 2))
        lit = "[" + ";".join(
            " ".join("(%r+%rj)" % (z.real, z.imag)
                     for z in row) for row in x) + "]"
        e = env("s=lteDLPrecode(%s,2,'CDD',0);" % lit)
        umat = np.array([[1, 1], [1, -1]],
                        dtype=complex) / math.sqrt(2)
        want = np.empty_like(x)
        for i in range(6):
            d = np.diag([1, (-1) ** i])
            want[i] = (d @ umat @ x[i]) / math.sqrt(2)
        np.testing.assert_allclose(carr(e), want,
                                   atol=1e-12)

    def test_cdd4_power_and_period(self):
        rng = np.random.default_rng(646)
        x = rng.standard_normal((16, 2)) \
            + 1j * rng.standard_normal((16, 2))
        lit = "[" + ";".join(
            " ".join("(%r+%rj)" % (z.real, z.imag)
                     for z in row) for row in x) + "]"
        e = env("s=lteDLPrecode(%s,4,'CDD',0);" % lit)
        y = carr(e)
        self.assertEqual(y.shape, (16, 4))
        # codebook cycles every v=2 symbols through
        # 12..15, so rows repeat with period 8 for
        # identical input rows
        e = env("s=lteDLPrecode(ones(16,2),4,'CDD',0);")
        y1 = carr(e)
        np.testing.assert_allclose(y1[:8], y1[8:],
                                   atol=1e-12)

    def test_txdiversity4_matrix(self):
        e = env("s=lteDLPrecode([1 2 3 4],4,"
                "'TxDiversity',0);")
        a = 1 / math.sqrt(2)
        want = a * np.array(
            [[1, 0, -2, 0],
             [2, 0, 1, 0],
             [0, 3, 0, -4],
             [0, 4, 0, 3]], dtype=complex)
        np.testing.assert_allclose(carr(e), want,
                                   atol=1e-12)

    def test_osfbc4_known_channel_recovery(self):
        rng = np.random.default_rng(647)
        x = rng.standard_normal(8) \
            + 1j * rng.standard_normal(8)
        h = rng.standard_normal((8, 1, 4)) \
            + 1j * rng.standard_normal((8, 1, 4))
        # transmit: pairs (0,2) then (1,3), 1/sqrt(2)
        rx = np.zeros(8, dtype=complex)
        for base in (0, 4):
            a, b, c, d = x[base:base + 4]
            ha = h[base:base + 4, 0, :]
            rx[base] = (ha[0, 0] * a
                        - ha[0, 2] * np.conj(b)) \
                / math.sqrt(2)
            rx[base + 1] = (ha[1, 0] * b
                            + ha[1, 2] * np.conj(a)) \
                / math.sqrt(2)
            rx[base + 2] = (ha[2, 1] * c
                            - ha[2, 3] * np.conj(d)) \
                / math.sqrt(2)
            rx[base + 3] = (ha[3, 1] * d
                            + ha[3, 3] * np.conj(c)) \
                / math.sqrt(2)
        # constant channel within each pair for exact
        # inversion (decoder averages hest rows)
        h2 = h.copy()
        for base in (0, 4):
            h2[base + 1] = h2[base]
            h2[base + 3] = h2[base + 2]
        rx = np.zeros(8, dtype=complex)
        for base in (0, 4):
            a, b, c, d = x[base:base + 4]
            ha = h2[base:base + 4, 0, :]
            rx[base] = (ha[0, 0] * a
                        - ha[0, 2] * np.conj(b)) \
                / math.sqrt(2)
            rx[base + 1] = (ha[1, 0] * b
                            + ha[1, 2] * np.conj(a)) \
                / math.sqrt(2)
            rx[base + 2] = (ha[2, 1] * c
                            - ha[2, 3] * np.conj(d)) \
                / math.sqrt(2)
            rx[base + 3] = (ha[3, 1] * d
                            + ha[3, 3] * np.conj(c)) \
                / math.sqrt(2)
        rx_lit = "[" + ";".join(
            "(%r+%rj)" % (z.real, z.imag) for z in rx) + "]"
        h_lit = "cat(3,%s,%s,%s,%s)" % tuple(
            lit_col([])[:-1] + ";".join(
                "(%r+%rj)" % (z.real, z.imag)
                for z in h2[:, 0, p]) + "]"
            for p in range(4))
        e = env("s=lteTransmitDiversityDecode(%s,%s).';"
                % (rx_lit, h_lit))
        np.testing.assert_allclose(carr(e).ravel(), x,
                                   atol=1e-9)

    def test_chs_scalar_pmi(self):
        e = env("enb=struct('CellRefP',4);"
                "chs=struct('TxScheme','SpatialMux',"
                "'PMI',1);"
                "s=lteDLPrecode(enb,chs,eye(3)).';")
        self.assertAlmostEqual(
            abs(carr(e)[0, 0]), 1 / math.sqrt(12),
            places=12)


class D7SubAntennaColumn(unittest.TestCase):
    def test_documented_example_0based(self):
        # MathWorks lteCellRSIndices example rows
        e = env("enb=struct('NDLRB',6,'NCellID',10,"
                "'CellRefP',4);"
                "i=lteCellRSIndices(enb,2,{'0based','sub'});"
                "s=i(1:4,:);")
        np.testing.assert_array_equal(
            arr(e), [[4, 1, 2], [10, 1, 2],
                     [16, 1, 2], [22, 1, 2]])

    def test_1based_port2_column_3(self):
        e = env("enb=struct('NDLRB',6,'NCellID',0,"
                "'CellRefP',4);"
                "i=lteCellRSIndices(enb,2,'sub');"
                "s=i(1,3);")
        self.assertEqual(arr(e).ravel()[0], 3)

    def test_space_separated_opts(self):
        e = env("enb=struct('NDLRB',6,'NCellID',10,"
                "'CellRefP',4);"
                "i=lteCellRSIndices(enb,2,'sub 0based');"
                "s=i(1,:);")
        np.testing.assert_array_equal(
            arr(e).ravel(), [4, 1, 2])


class D8DefaultPort0(unittest.TestCase):
    def test_default_length_62_with_cellrefp2(self):
        for which in ("PSS", "SSS"):
            e = env("e=struct('NDLRB',6,'NCellID',0,"
                    "'CellRefP',2,'NSubframe',0);"
                    "s=length(lte%sIndices(e));" % which)
            self.assertEqual(arr(e).ravel()[0], 62,
                             which)

    def test_explicit_port_offset(self):
        e = env("e=struct('NDLRB',6,'NCellID',0,"
                "'CellRefP',2,'NSubframe',0);"
                "a=ltePSSIndices(e); b=ltePSSIndices(e,1);"
                "s=[b(1)-a(1) length(b)];")
        # one port page = 72 rows x 14 symbols
        self.assertEqual(list(arr(e).ravel()),
                         [72 * 14, 62])


class UnverifiedPins(unittest.TestCase):
    """زیرموردهای وارسی‌نشده؛ هر سنجاق فرضیه‌ای صریح
    است، نه ادعای مستند."""

    @unittest.expectedFailure
    def test_sss_sequence_outside_sf05(self):
        # فرضیه: MathWorks بیرون ۰/۵ خطا می‌دهد
        with self.assertRaises(Exception):
            env("e=struct('NDLRB',6,'NCellID',0,"
                "'NSubframe',1); lteSSS(e);")

    @unittest.expectedFailure
    def test_custom_nfft_demod_without_field(self):
        # فرضیه: دمدولاسیون Nfft سفارشی بدون فیلد
        # enb.Nfft از طول موج بازیابی می‌شود
        e = env("e=struct('NDLRB',75);"
                "g=ones(900,14);"
                "w=lteOFDMModulate(e,g,0,1536);"
                "s=lteOFDMDemodulate(e,w);")
        np.testing.assert_allclose(carr(e),
                                   np.ones((900, 14)))

    @unittest.expectedFailure
    def test_csi_scale(self):
        # فرضیه: CSI برابر مجموع توان کانال است، نه
        # نصف آن
        e = env("[o,c]=lteTransmitDiversityDecode("
                "[1;1],cat(3,[1;1],[0;0])); s=c(1);")
        self.assertEqual(arr(e).ravel()[0], 1.0)

    @unittest.expectedFailure
    def test_subband_pmiset(self):
        # PMISet چندمقداری زیرباند ساخته نشده است
        env("enb=struct('CellRefP',4);"
            "chs=struct('TxScheme','SpatialMux',"
            "'PMISet',[1 2]);"
            "lteDLPrecode(enb,chs,eye(3));")

    @unittest.expectedFailure
    def test_nb_375_single_tone_grid_rows(self):
        # فرضیه: شبکهٔ 3.75kHz دوازده‌سطری پذیرفته
        # می‌شود (شکل دقیق شبکه وارسی نشده است)
        env("ue=struct('NBULSubcarrierSpacing',"
            "'3.75kHz');"
            "lteSCFDMAModulate(ue,ones(12,7));")

    @unittest.expectedFailure
    def test_absolute_waveform_scale(self):
        # فرضیه: مقیاس مطلق موج 1/sqrt(Nfft) است
        e = env("e=struct('NDLRB',6); g=zeros(72,14);"
                "g(37,1)=1; w=lteOFDMModulate(e,g,0);"
                "s=max(abs(w));")
        self.assertAlmostEqual(arr(e).ravel()[0],
                               1 / math.sqrt(128),
                               places=12)


if __name__ == "__main__":
    unittest.main(verbosity=2)
