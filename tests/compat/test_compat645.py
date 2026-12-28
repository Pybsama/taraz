#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""نگهبان گام ۶۴۵ — نقص‌های Bluetooth ‏D1 تا D8 گام ۶۴۲.

شاهدها: شمار نمونه‌های IQ مشخصات CTE ‏(guard چهار و
reference هشت میکروثانیه و یک نمونه در هر جفت اسلات)،
ساخت DV مشخصات Baseband ‏(صدای ۸۰بیتی و میدان دادهٔ
همینگ)، قالب CONNECT_IND ‏(InitA و AdvA و LLData
۲۲بایتی و CRC-24)، قالب‌های opcode مشخصات ATT،
الگوی PRBS9 و طول ثابت بستهٔ آزمون BR/EDR، حساسیت
مرجع مشخصات برای PHY کدشده (‎-75 و ‎-82 dBm)، بودجهٔ
ReceivedSignalPower مستند MathWorks ‏(پیش‌فرض ‎-79 و
FSPLDistance نزدیک 87.165 با تلفات کابل صفر)، و شاهد
هندسی مصنوعی زاویهٔ آرایهٔ سفارشی. سنجاق‌های
expectedFailure فقط زیرموردهای وارسی‌نشده‌اند و در
compat645-fa.md نام برده شده‌اند. پین D3 گام ۶۴۲
(288 بیت) CRC سه‌بایتی را جا انداخته بود: طول درست
312 بیت است.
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
    return np.asarray(e[key], dtype=complex)


def hexlist(e, key="p"):
    return [int(r[0], 16) for r in e[key].data]


def lit_col(vals):
    return "[" + ";".join(repr(float(v)) for v in vals) + "]"


def clit(vals):
    return "[" + ";".join(
        f"({v.real!r}{v.imag:+.17g}i)" for v in vals) + "]"


def ref_crc24_reg(bits, init=0x555555):
    n = len(bits)
    msg = 0
    for b in bits:
        msg = (msg << 1) | int(b)
    val = (init << n) | msg
    mod = (1 << 24) | 0x65B
    for k in range(val.bit_length() - 25, -1, -1):
        if (val >> (k + 24)) & 1:
            val ^= mod << k
    return val & 0xFFFFFF


def ref_prbs9(n):
    reg = [1] * 9
    out = []
    for _ in range(n):
        out.append(reg[-1])
        fb = reg[8] ^ reg[4]
        reg = [fb] + reg[:-1]
    return np.array(out, dtype=int)


class D1CteSlot1(unittest.TestCase):
    def test_slot1_bits_and_iq_count(self):
        e = env("w=bleWaveformGenerator(ones(80,1),"
                "'DFPacketType','ConnectionCTE'); "
                "[b,a,iq]=bleIdealReceiver(w,"
                "'DFPacketType','ConnectionCTE',"
                "'SlotDuration',1); "
                "s=[sum(b) length(iq)];")
        # 8 reference + (16-12)/(2*1) = 10
        np.testing.assert_allclose(arr(e).ravel(),
                                   [80, 10])

    def test_slot2_unchanged_and_longer_cte(self):
        e = env("w=bleWaveformGenerator(ones(80,1),"
                "'DFPacketType','ConnectionCTE',"
                "'CTELength',20); "
                "[b,a,iq]=bleIdealReceiver(w,"
                "'DFPacketType','ConnectionCTE',"
                "'CTELength',20,'SlotDuration',1); "
                "[b2,a2,iq2]=bleIdealReceiver(w,"
                "'DFPacketType','ConnectionCTE',"
                "'CTELength',20,'SlotDuration',2); "
                "s=[length(iq) length(iq2) sum(b)];")
        # slot1: 8+(20-12)/2=12; slot2: 8+(20-12)/4=10
        np.testing.assert_allclose(arr(e).ravel(),
                                   [12, 10, 80])

    def test_le2m_slot1(self):
        e = env("w=bleWaveformGenerator(ones(80,1),"
                "'Mode','LE2M','DFPacketType',"
                "'ConnectionCTE'); "
                "[b,a,iq]=bleIdealReceiver(w,'Mode',"
                "'LE2M','DFPacketType','ConnectionCTE',"
                "'SlotDuration',1); "
                "s=[sum(b) length(iq)];")
        np.testing.assert_allclose(arr(e).ravel(),
                                   [80, 10])

    @unittest.expectedFailure
    def test_reference_tone_phase_step(self):
        # CTE is an unmodulated tone at +250 kHz for
        # h=0.5: reference IQ phase step pi/2 per us.
        # The 642 alternating-bit CTE does not produce
        # it; exact MathWorks IQ phase is unverified.
        e = env("w=bleWaveformGenerator(ones(80,1),"
                "'DFPacketType','ConnectionCTE'); "
                "[b,a,iq]=bleIdealReceiver(w,"
                "'DFPacketType','ConnectionCTE',"
                "'SlotDuration',1); s=iq;")
        iq = carr(e).ravel()
        steps = np.angle(iq[1:8] * np.conj(iq[:7]))
        self.assertAlmostEqual(float(np.mean(steps)),
                               math.pi / 2, delta=0.05)


class D2DvPacket(unittest.TestCase):
    def test_dv10_length_and_roundtrip(self):
        e = env("c=bluetoothWaveformConfig('Mode','BR',"
                "'PacketType','DV','PayloadLength',10); "
                "w=bluetoothWaveformGenerator"
                "(ones(80,1),c); "
                "[rx,i]=bluetoothIdealReceiver(w,c); "
                "[d,n]=bluetoothPacketDuration"
                "('BR','DV',10); "
                "s=[length(w) sum(rx) n d];")
        # 72+54+80+45 = 251 symbols at sps 8
        np.testing.assert_allclose(
            arr(e).ravel(), [251 * 8, 80, 251, 251e-6])

    def test_dv18_and_dv19(self):
        for plen, nsym in ((18, 341), (19, 356)):
            tx = (np.arange(plen * 8) % 2)
            e = env(
                "c=bluetoothWaveformConfig('Mode','BR',"
                f"'PacketType','DV','PayloadLength',"
                f"{plen},'SamplesPerSymbol',4); "
                f"tx={lit_col(tx)}; "
                "w=bluetoothWaveformGenerator(tx,c); "
                "[rx,i]=bluetoothIdealReceiver(w,c); "
                "[d,n]=bluetoothPacketDuration"
                f"('BR','DV',{plen}); "
                "s=[length(w) n sum(abs(rx-tx))];")
            np.testing.assert_allclose(
                arr(e).ravel(), [nsym * 4, nsym, 0])

    def test_dv_payload_length_range(self):
        with self.assertRaises(Exception):
            env("c=bluetoothWaveformConfig('Mode','BR',"
                "'PacketType','DV','PayloadLength',9); "
                "s=length(bluetoothWaveformGenerator"
                "(ones(72,1),c));")

    @unittest.expectedFailure
    def test_spec_bch_access_code(self):
        # Bluetooth Core Spec 6.3.3.1 sync word for the
        # default LAP 0x6789AB; the 642 deterministic
        # LAP expansion does not reproduce it.
        lap = 0x6789AB
        a = [(lap >> j) & 1 for j in range(24)]
        barker = [0, 0, 1, 1, 0, 1] if a[23] == 0 \
            else [1, 1, 0, 0, 1, 0]
        x = a + barker
        p_hex = "3F2A33DD69B121C1"
        p = []
        for ch in p_hex:
            v = int(ch, 16)
            p += [(v >> (3 - j)) & 1 for j in range(4)]
        xt = [x[j] ^ p[34 + j] for j in range(30)]
        # c = D^34 x~ mod g, g = 0x585713DA9
        val = 0
        for j, bit in enumerate(xt):
            val |= bit << (34 + j)
        g = 0x585713DA9
        for k in range(val.bit_length() - 35, -1, -1):
            if (val >> (k + 34)) & 1:
                val ^= g << k
        sync = []
        for j in range(64):
            bit = xt[j - 34] if j >= 34 else \
                (val >> j) & 1
            sync.append(bit ^ p[j])
        pre = [1, 0, 1, 0] if sync[0] else [0, 1, 0, 1]
        trail = [0, 1, 0, 1] if sync[-1] else [1, 0, 1, 0]
        want = np.array(pre + sync + trail)
        e = env("c=bluetoothWaveformConfig('Mode','BR',"
                "'PacketType','DV','PayloadLength',10,"
                "'WhitenStatus','Off',"
                "'SamplesPerSymbol',8); "
                "s=bluetoothWaveformGenerator"
                "(ones(80,1),c);")
        w = carr(e).ravel()
        ext = np.concatenate([w, w[-1:]])
        inst = np.angle(ext[1:] * np.conj(ext[:-1]))
        steps = inst[:72 * 8].reshape(72, 8).sum(axis=1)
        got = (steps > 0).astype(int)
        np.testing.assert_array_equal(got, want)


class D3ConnectInd(unittest.TestCase):
    def test_default_length_312_and_crc(self):
        e = env("c=bleLLAdvertisingChannelPDUConfig"
                "('PDUType','Connection indication'); "
                "p=bleLLAdvertisingChannelPDU(c); "
                "[st,cd]=bleLLAdvertisingChannelPDUDecode"
                "(p); s=[length(p) st p.'];")
        v = arr(e).ravel()
        # header 2 + payload 34 + CRC 3 = 39 bytes
        self.assertEqual(v[0], 312)
        self.assertEqual(v[1], 0)
        bits = v[2:].astype(int)
        reg = ref_crc24_reg(bits[:-24])
        tail = [(reg >> (23 - j)) & 1 for j in range(24)]
        self.assertEqual(list(bits[-24:]), tail)
        # header byte: type 5, TxAdd=RxAdd=1 (Random)
        hdr = sum(int(bits[j]) << j for j in range(8))
        self.assertEqual(hdr, 5 | (1 << 6) | (1 << 7))
        length = sum(int(bits[8 + j]) << j
                     for j in range(8))
        self.assertEqual(length, 34)

    def test_lldata_subfields_roundtrip(self):
        e = env("c=bleLLAdvertisingChannelPDUConfig"
                "('PDUType','Connection indication',"
                "'InitiatorAddress','112233445566',"
                "'AccessAddress','89ABCDEF',"
                "'CRCInitialization','123456',"
                "'WinSize',3,'WinOffset',5,'Interval',24,"
                "'Latency',2,'Timeout',100,"
                "'ChannelMap','1FFFFFFFFF','Hop',7,"
                "'SCA',2); "
                "p=bleLLAdvertisingChannelPDU(c); "
                "[st,cd]=bleLLAdvertisingChannelPDUDecode"
                "(p); "
                "s=[st cd.WinSize cd.WinOffset "
                "cd.Interval cd.Latency cd.Timeout "
                "cd.Hop cd.SCA "
                "strcmp(cd.InitiatorAddress,"
                "'112233445566') "
                "strcmp(cd.AccessAddress,'89ABCDEF') "
                "strcmp(cd.CRCInitialization,'123456') "
                "strcmp(cd.ChannelMap,'1FFFFFFFFF')];")
        np.testing.assert_allclose(
            arr(e).ravel(),
            [0, 3, 5, 24, 2, 100, 7, 2, 1, 1, 1, 1])

    @unittest.expectedFailure
    def test_default_hop_in_spec_range(self):
        # Spec: Hop is a random value in [5,16].
        # MathWorks default LLData is unverified; the
        # 645 default is all-zero LLData.
        e = env("c=bleLLAdvertisingChannelPDUConfig"
                "('PDUType','Connection indication'); "
                "p=bleLLAdvertisingChannelPDU(c); "
                "[st,cd]=bleLLAdvertisingChannelPDUDecode"
                "(p); s=cd.Hop;")
        hop = float(arr(e).ravel()[0])
        self.assertTrue(5 <= hop <= 16)


class D4AttOpcodes(unittest.TestCase):
    def test_write_request_and_command(self):
        for opcode, first in (("Write request", 0x12),
                              ("Write command", 0x52)):
            e = env(f"c=bleATTPDUConfig('Opcode',"
                    f"'{opcode}'); p=bleATTPDU(c); "
                    "[st,cd]=bleATTPDUDecode(p); s=st;")
            self.assertEqual(hexlist(e),
                             [first, 0x01, 0x00, 0x00])
            self.assertEqual(float(arr(e).ravel()[0]), 0)

    def test_write_custom_value(self):
        e = env("c=bleATTPDUConfig('Opcode',"
                "'Write request','AttributeHandle',"
                "'002A','AttributeValue','AABB'); "
                "p=bleATTPDU(c); "
                "[st,cd]=bleATTPDUDecode(p); "
                "s=[st strcmp(cd.AttributeHandle,"
                "'002A') strcmp(cd.AttributeValue,"
                "'AABB')];")
        self.assertEqual(hexlist(e),
                         [0x12, 0x2A, 0x00, 0xAA, 0xBB])
        np.testing.assert_allclose(arr(e).ravel(),
                                   [0, 1, 1])

    def test_read_response(self):
        e = env("c=bleATTPDUConfig('Opcode',"
                "'Read response','AttributeValue',"
                "'0102'); p=bleATTPDU(c); "
                "[st,cd]=bleATTPDUDecode(p); "
                "s=[st strcmp(cd.AttributeValue,"
                "'0102')];")
        self.assertEqual(hexlist(e), [0x0B, 0x01, 0x02])
        np.testing.assert_allclose(arr(e).ravel(),
                                   [0, 1])

    def test_information_response(self):
        e = env("c=bleATTPDUConfig('Opcode',"
                "'Information response'); "
                "p=bleATTPDU(c); "
                "[st,cd]=bleATTPDUDecode(p); "
                "s=[st cd.Format "
                "strcmp(cd.AttributeHandle,'0001') "
                "strcmp(cd.AttributeType,'2800')];")
        self.assertEqual(
            hexlist(e), [0x05, 0x01, 0x01, 0x00,
                         0x00, 0x28])
        np.testing.assert_allclose(arr(e).ravel(),
                                   [0, 1, 1, 1])

    def test_information_response_128bit(self):
        uuid = "00112233445566778899AABBCCDDEEFF"
        e = env("c=bleATTPDUConfig('Opcode',"
                "'Information response','Format',2,"
                f"'AttributeType','{uuid}'); "
                "p=bleATTPDU(c); "
                "[st,cd]=bleATTPDUDecode(p); "
                "s=[length(p) st "
                f"strcmp(cd.AttributeType,'{uuid}')];")
        np.testing.assert_allclose(arr(e).ravel(),
                                   [20, 0, 1])

    @unittest.expectedFailure
    def test_information_response_two_pairs(self):
        # Spec allows a list of handle-UUID pairs; the
        # 645 config holds a single pair.
        e = env('[st,cd]=bleATTPDUDecode'
                '(["05";"01";"01";"00";"00";"28";'
                '"02";"00";"01";"28"]); '
                'p=bleATTPDU(cd); s=length(p);')
        self.assertEqual(float(arr(e).ravel()[0]), 10)


class D5TestWaveformBrEdr(unittest.TestCase):
    def test_br_dh1_fixed_length(self):
        e = env("c=bluetoothTestWaveformConfig"
                "('Mode','BR','PacketType','DH1'); "
                "s=[c.FixedPayloadLength "
                "length(bluetoothTestWaveform(c))];")
        # DH1 max payload 27; 366 symbols at sps 8
        np.testing.assert_allclose(arr(e).ravel(),
                                   [27, 366 * 8])

    def test_br_payload_pattern_recovered(self):
        e = env("c=bluetoothTestWaveformConfig"
                "('Mode','BR','PacketType','DH1',"
                "'PayloadType',0); "
                "w=bluetoothTestWaveform(c); "
                "cfg=bluetoothWaveformConfig('Mode','BR',"
                "'PacketType','DH1','PayloadLength',27,"
                "'WhitenStatus','Off'); "
                "[rx,i]=bluetoothIdealReceiver(w,cfg); "
                "s=rx.';")
        np.testing.assert_array_equal(
            arr(e).ravel().astype(int), ref_prbs9(27 * 8))

    def test_edr_test_waveform_length(self):
        e = env("c=bluetoothTestWaveformConfig"
                "('Mode','EDR2M','PacketType','2-DH1'); "
                "[d,n]=bluetoothPacketDuration"
                "('EDR2M','2-DH1',c.FixedPayloadLength); "
                "s=[c.FixedPayloadLength "
                "length(bluetoothTestWaveform(c)) n*8];")
        v = arr(e).ravel()
        self.assertEqual(v[0], 54)
        self.assertEqual(v[1], v[2])

    @unittest.expectedFailure
    def test_le_test_access_address(self):
        # LE direct-test-mode access address 0x71764129
        # (LSB first per byte); the 642 LE test packet
        # uses the advertising access address.
        e = env("c=bluetoothTestWaveformConfig"
                "('PacketType','ConnectionCTE'); "
                "w=bluetoothTestWaveform(c); "
                "[b,a,iq]=bleIdealReceiver(w,"
                "'DFPacketType','ConnectionCTE'); s=a.';")
        want = np.array(
            [(b >> j) & 1
             for b in (0x29, 0x41, 0x76, 0x71)
             for j in range(8)])
        np.testing.assert_array_equal(
            arr(e).ravel().astype(int), want)


class D6SensitivityPerMode(unittest.TestCase):
    def test_coded_mode_sensitivity(self):
        e = env("c1=bluetoothRangeConfig('Mode',"
                "'LE125K'); "
                "c2=bluetoothRangeConfig('Mode',"
                "'LE500K'); "
                "c3=bluetoothRangeConfig('Mode','LE1M'); "
                "s=[c1.ReceiverSensitivity "
                "c1.FSPLDistance "
                "c2.ReceiverSensitivity "
                "c3.ReceiverSensitivity "
                "c3.FSPLDistance];")
        v = arr(e).ravel()
        self.assertEqual(v[0], -82)
        # budget 64.5 dB -> FSPL distance
        self.assertAlmostEqual(v[1], 16.4142, delta=0.01)
        self.assertEqual(v[2], -75)
        self.assertEqual(v[3], -73)
        self.assertAlmostEqual(v[4], 5.8256, delta=0.01)

    def test_explicit_sensitivity(self):
        e = env("c=bluetoothRangeConfig('Mode',"
                "'LE125K','ReceiverSensitivity',-90); "
                "s=c.ReceiverSensitivity;")
        self.assertEqual(float(arr(e).ravel()[0]), -90)
        with self.assertRaises(Exception):
            env("c=bluetoothRangeConfig('Mode','LE125K',"
                "'ReceiverSensitivity',-73); s=1;")

    @unittest.expectedFailure
    def test_home_path_loss_model_name(self):
        # Current MathWorks mapping: Home/Office use
        # NISTPAP02Task6; 642 uses LogNormalShadowing
        # and its fuzz pins that formula.
        e = env("c=bluetoothRangeConfig('Environment',"
                "'Home'); "
                "s=strcmp(c.PathLossModel,"
                "'NISTPAP02Task6');")
        self.assertEqual(float(arr(e).ravel()[0]), 1)

    @unittest.expectedFailure
    def test_mode_setter_updates_sensitivity(self):
        # Struct configs have no property setters.
        e = env("c=bluetoothRangeConfig(); "
                "c.Mode='LE125K'; "
                "s=c.ReceiverSensitivity;")
        self.assertLess(float(arr(e).ravel()[0]), -73)


class D7ReceivedSignalPower(unittest.TestCase):
    def test_default_and_fspl(self):
        e = env("c=bluetoothRangeConfig"
                "('SignalPowerType',"
                "'ReceivedSignalPower',"
                "'TransmitterCableLoss',0,"
                "'ReceiverCableLoss',0); "
                "s=[c.ReceivedSignalPower "
                "c.FSPLDistance bluetoothRange(c)];")
        v = arr(e).ravel()
        self.assertEqual(v[0], -79)
        # documented FSPLDistance 87.1650 (budget 79 dB)
        self.assertAlmostEqual(v[1], 87.1650, delta=0.1)
        self.assertGreater(v[2], 0)

    def test_range_inverts_path_loss(self):
        e = env("c=bluetoothRangeConfig"
                "('SignalPowerType',"
                "'ReceivedSignalPower'); "
                "r=bluetoothRange(c); "
                "s=[r bluetoothPathLoss(r,c)];")
        v = arr(e).ravel()
        self.assertGreater(v[0], 0)
        # budget: 0 -1.25 -1.25 - (-79) = 76.5 dB,
        # LinkMargin does not enter
        self.assertAlmostEqual(v[1], 76.5, delta=1e-6)

    @unittest.expectedFailure
    def test_range_output_is_two_element(self):
        # MathWorks bluetoothRange returns a 1-by-2
        # distance; 642 fuzz pins the scalar contract.
        e = env("c=bluetoothRangeConfig"
                "('SignalPowerType',"
                "'ReceivedSignalPower'); "
                "s=length(bluetoothRange(c));")
        self.assertEqual(float(arr(e).ravel()[0]), 2)


class D8CustomArray(unittest.TestCase):
    POS = np.array([[0, 0, 0, 0],
                    [0, 0.5, 1, 0.5],
                    [0, -0.5, 0, 0.5]], dtype=float)

    def synth(self, az, el, sign=-1):
        slope = math.pi / 2
        u = np.array([
            math.cos(math.radians(el))
            * math.cos(math.radians(az)),
            math.cos(math.radians(el))
            * math.sin(math.radians(az)),
            math.sin(math.radians(el))])
        iq = [np.exp(1j * slope * (k + 0.5))
              for k in range(8)]
        for k in range(16):
            ant = k % 4
            t_us = 8 + k * 4 + 2
            phase = slope * t_us + sign * 2 * math.pi \
                * float(self.POS[:, ant] @ u)
            iq.append(np.exp(1j * phase))
        return iq

    def test_documented_example_two_angles(self):
        e = env("c=bleAngleEstimateConfig"
                "('EnableCustomArray',1); "
                "c.ElementPosition=[0 0 0 0;0 0.5 1 0.5;"
                "0 -0.5 0 0.5]; "
                "c.SwitchingPattern=[1 2 3 4]; "
                "a=bleAngleEstimate(exp(1i*(0:11)'),c); "
                "s=[length(a) all(isfinite(a))];")
        np.testing.assert_allclose(arr(e).ravel(),
                                   [2, 1])

    def test_synthetic_known_angle(self):
        iq = self.synth(30.0, 20.0)
        e = env("c=bleAngleEstimateConfig"
                "('EnableCustomArray',1,"
                "'ElementPosition',"
                "[0 0 0 0;0 0.5 1 0.5;0 -0.5 0 0.5],"
                "'SwitchingPattern',[1 2 3 4]); "
                f"s=bleAngleEstimate({clit(iq)},c);")
        np.testing.assert_allclose(arr(e).ravel(),
                                   [30.0, 20.0],
                                   atol=0.1)

    @unittest.expectedFailure
    def test_opposite_phase_sign_convention(self):
        # MathWorks antenna phase sign/origin is
        # unverified; 645 follows the 642 convention
        # phase = c - 2*pi*pos.u.
        iq = self.synth(30.0, 20.0, sign=+1)
        e = env("c=bleAngleEstimateConfig"
                "('EnableCustomArray',1,"
                "'ElementPosition',"
                "[0 0 0 0;0 0.5 1 0.5;0 -0.5 0 0.5],"
                "'SwitchingPattern',[1 2 3 4]); "
                f"s=bleAngleEstimate({clit(iq)},c);")
        np.testing.assert_allclose(arr(e).ravel(),
                                   [30.0, 20.0],
                                   atol=0.1)


class Regression642(unittest.TestCase):
    def test_documented_examples_unchanged(self):
        e = env("w=bleWaveformGenerator(ones(80,1)); "
                "c=bleLLAdvertisingChannelPDUConfig"
                "('PDUType','Scan response'); "
                "ca=bleATTPDUConfig('Opcode',"
                "'Information request'); "
                "[d,n]=bluetoothPacketDuration"
                "('BR','DM1',17); "
                "ct=bluetoothTestWaveformConfig(); "
                "s=[length(w) "
                "length(bleLLAdvertisingChannelPDU(c)) "
                "length(bleATTPDU(ca)) n "
                "ct.PayloadLength];")
        np.testing.assert_allclose(
            arr(e).ravel(), [960, 112, 5, 366, 37])

    def test_rejected_names_absent(self):
        for n in ("blePER bluetoothPER bleScramble "
                  "bleWhiten bluetoothWhitening "
                  "bleChannelHop bluetoothHop bleCRC "
                  "bleGFSKModulate bluetoothModulate "
                  "blePacketDuration "
                  "bluetoothRangeEstimate").split():
            self.assertNotIn(n, mr.BUILTINS, n)


if __name__ == "__main__":
    unittest.main()
