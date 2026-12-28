#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 561: D1-D8 Vehicle Network Toolbox
catalogue of step 558.

Contracts read from the official MathWorks pages (see
ext_compat561.py docstring). D1, D2, D4, D6, D7 closed;
D3 and D5 semi-closed with labelled remainders (real
hardware, XCP/CCP, LIN channel, j1939ParameterGroupImport
pinned); D8 partially addressed (CAN FD start bit 0-511,
MultiplexorName, VFrameFormat). Twenty-one new names and
twenty-seven overrides, all in ext_compat561.py; mr.py
untouched. Pins for D1, D2, D4-D7 removed from
test_fuzz558.py; its D3 pin stays (real Vector hardware).
"""
import contextlib
import io
import os
import random
import tempfile
import unittest

import numpy as np

import mr

NEW = ("transmitPeriodic transmitEvent "
       "transmitConfiguration replay discard "
       "filterBlockOnly j1939Channel j1939ParameterGroup "
       "j1939ParameterGroupTimetable j1939SignalTimetable "
       "canMessageTimetable canFDMessageTimetable "
       "canSignalTimetable canMessageImport "
       "canSignalImport blfread blfwrite blfinfo "
       "arxmlDatabase linDatabase "
       "linMessageTimetable").split()
REJECTED = ("xcpA2L xcpChannel ccpChannel linChannel "
            "j1939ParameterGroupImport canBus canFrame "
            "canSignal dbcDatabase vehicleChannel").split()

DBC = (
    "f=fopen('g561.dbc','w'); "
    "fprintf(f,'VERSION \"\"\\nBU_: ECU\\n"
    "BO_ 2566844416 PG1: 8 ECU\\n"
    " SG_ Speed : 0|16@1+ (0.5,0) [0|100] \"km/h\" ECU\\n"
    "BO_ 512 MuxMsg: 8 ECU\\n"
    " SG_ M M : 0|4@1+ (1,0) [0|15] \"\" ECU\\n"
    " SG_ A m1 : 8|8@1+ (1,0) [0|255] \"\" ECU\\n"
    " SG_ B m2 : 8|8@1+ (1,0) [0|255] \"\" ECU\\n'); "
    "fclose(f); db=canDatabase('g561.dbc'); ")


def env(src):
    return mr.run_source(src).env


class TestCompat561(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cwd = os.getcwd()
        os.chdir(self.tmp.name)

    def tearDown(self):
        os.chdir(self.cwd)
        self.tmp.cleanup()

    def test_exist_built_and_rejected(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NEW + REJECTED))
        e = env(src)
        vals = [e[f"a{i}"][0, 0]
                for i in range(len(NEW + REJECTED))]
        self.assertEqual(vals[:len(NEW)], [5] * len(NEW))
        self.assertEqual(vals[len(NEW):],
                         [0] * len(REJECTED))

    def test_d1_signals_data_sync_both_ways(self):
        e = env(DBC +
                "m=canMessage(419360768,true,8); "
                "attachDatabase(m,db); "
                "m.Signals.Speed=10; d1=m.Data(1)+0; "
                "m.Data=uint8([40 0 0 0 0 0 0 0]); "
                "s=m.Signals.Speed+0; "
                "msgs=[m m]; msgs(1).Signals.Speed=10; "
                "d2=msgs(1).Data(1)+0;")
        self.assertEqual(float(e["d1"][0, 0]), 20.0)
        self.assertEqual(float(e["s"][0, 0]), 20.0)
        self.assertEqual(float(e["d2"][0, 0]), 20.0)

    def test_d2_class_isa_fieldnames(self):
        e = env("m=canMessage(100,false,8); c=class(m); "
                "i1=isa(m,'can.Message'); "
                "i2=isa(m,'handle'); o=isobject(m); "
                "fn=fieldnames(m); "
                "ch=canChannel('MathWorks','Virtual 1',1); "
                "cc=class(ch);")
        self.assertEqual(e["c"], "can.Message")
        self.assertEqual(float(e["i1"][0, 0]), 1.0)
        self.assertEqual(float(e["i2"][0, 0]), 1.0)
        self.assertEqual(float(e["o"][0, 0]), 1.0)
        self.assertEqual(e["cc"], "can.Channel")
        names = [row[0] for row in e["fn"].data]
        self.assertIn("Data", names)
        self.assertNotIn("VNTClass558", names)
        self.assertNotIn("Db558", names)

    def test_d3_periodic_event_configuration_replay(self):
        e = env(
            "tx=canChannel('MathWorks','Virtual 1',1); "
            "rx=canChannel('MathWorks','Virtual 1',2); "
            "start(rx); start(tx); "
            "m=canMessage(100,false,8); "
            "transmitPeriodic(tx,m,'On',0.05); pause(0.32); "
            "transmitPeriodic(tx,m,'Off'); "
            "n=rx.MessagesAvailable; discard(rx); "
            "transmitEvent(tx,m,'On'); "
            "m.Data=uint8([250 100 0 0 20 0 0 0]); "
            "n2=rx.MessagesAvailable; "
            "msgs=receive(rx); d=msgs(1).Data; "
            "replay(tx,canMessage(101,false,8)); "
            "n3=rx.MessagesAvailable;")
        self.assertGreaterEqual(float(e["n"][0, 0]), 4)
        self.assertEqual(float(e["n2"][0, 0]), 1.0)
        self.assertEqual([int(x) for x in e["d"].ravel()],
                         [250, 100, 0, 0, 20, 0, 0, 0])
        self.assertEqual(float(e["n3"][0, 0]), 1.0)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            env("tx=canChannel('MathWorks','Virtual 1',1); "
                "m=canMessage(100,false,8); "
                "transmitPeriodic(tx,m,'On',0.25); "
                "transmitConfiguration(tx);")
        out = buf.getvalue()
        self.assertIn("Periodic Messages", out)
        self.assertIn("0.250", out)
        self.assertIn("Event Messages", out)

    def test_d4_receive_timetable_and_fd_default(self):
        e = env(
            "tx=canChannel('MathWorks','Virtual 1',1); "
            "rx=canChannel('MathWorks','Virtual 1',2); "
            "start(rx); start(tx); "
            "transmit(tx,canMessage(1200,true,8)); "
            "tt=receive(rx,'OutputFormat','timetable'); "
            "c=class(tt); h=height(tt); ids=tt.ID; "
            "vn=tt.Properties.VariableNames; "
            "txf=canFDChannel('MathWorks','Virtual 1',1); "
            "rxf=canFDChannel('MathWorks','Virtual 1',2); "
            "start(rxf); start(txf); "
            "transmit(txf,canFDMessage(100,false,16)); "
            "ttf=receive(rxf); cf=class(ttf); hf=height(ttf);")
        self.assertEqual(e["c"], "timetable")
        self.assertEqual(float(e["h"][0, 0]), 1.0)
        self.assertEqual(float(e["ids"][0, 0]), 1200.0)
        self.assertEqual(e["cf"], "timetable")
        self.assertEqual(float(e["hf"][0, 0]), 1.0)

    def test_d5_j1939_roundtrip_and_filter(self):
        e = env(DBC +
                "pg=j1939ParameterGroup(db,'PG1'); "
                "pgn=pg.PGN; pr=pg.Priority; c=class(pg); "
                "tx=j1939Channel(db,'MathWorks','Virtual 1',1); "
                "rx=j1939Channel(db,'MathWorks','Virtual 1',2); "
                "start(rx); start(tx); "
                "pg.Signals.Speed=60; transmit(tx,pg); "
                "n=rx.ParameterGroupsAvailable; "
                "got=receive(rx); s=got(1).Signals.Speed; "
                "filterBlockOnly(rx,'PG1'); transmit(tx,pg); "
                "n2=rx.ParameterGroupsAvailable; "
                "tt=j1939ParameterGroupTimetable(pg); "
                "h=height(tt); "
                "st=j1939SignalTimetable(tt,'PG1'); "
                "sv=st.Speed;")
        # ID 0x18FEF000: PF=254, PS=240 -> PGN 65264,
        # priority 6 (documented 29-bit layout).
        self.assertEqual(float(e["pgn"][0, 0]), 65264.0)
        self.assertEqual(float(e["pr"][0, 0]), 6.0)
        self.assertEqual(e["c"], "j1939.ParameterGroup")
        self.assertEqual(float(e["n"][0, 0]), 1.0)
        self.assertEqual(float(e["s"][0, 0]), 60.0)
        self.assertEqual(float(e["n2"][0, 0]), 0.0)
        self.assertEqual(float(e["h"][0, 0]), 1.0)
        self.assertEqual(float(e["sv"][0, 0]), 60.0)

    def test_d5_import_export_arxml_lin(self):
        e = env(DBC +
                "f=fopen('g561.asc','w'); "
                "fprintf(f,'0.100000 1 64 Rx d 8 2A F8 00 00 "
                "00 00 00 00\\n'); fclose(f); "
                "msgs=canMessageImport('g561.asc','Vector'); "
                "mid=msgs(1).ID; d=msgs(1).Data; "
                "tt=canMessageTimetable(msgs); h=height(tt); "
                "blfwrite('g561.blf',tt,1,'CAN'); "
                "back=blfread('g561.blf',1); hb=height(back); "
                "info=blfinfo('g561.blf'); o=info.Objects;")
        self.assertEqual(float(e["mid"][0, 0]), 100.0)
        self.assertEqual([int(x) for x in e["d"].ravel()][:2],
                         [42, 248])
        self.assertEqual(float(e["h"][0, 0]), 1.0)
        self.assertEqual(float(e["hb"][0, 0]), 1.0)
        self.assertEqual(float(e["o"][0, 0]), 1.0)
        with self.assertRaises(Exception):
            env("tt=canMessageTimetable("
                "canMessage(100,false,8)); "
                "blfwrite('g561.blf',tt,1,'CAN');")
        e = env(
            "f=fopen('g561.arxml','w'); "
            "fprintf(f,'<AUTOSAR><CAN-FRAME><SHORT-NAME>"
            "Engine</SHORT-NAME><FRAME-LENGTH>8"
            "</FRAME-LENGTH><CAN-IDENTIFIER>100"
            "</CAN-IDENTIFIER><I-SIGNAL-TO-I-PDU-MAPPING>"
            "<SHORT-NAME>Speed</SHORT-NAME>"
            "<START-POSITION>0</START-POSITION>"
            "</I-SIGNAL-TO-I-PDU-MAPPING></CAN-FRAME>"
            "<I-SIGNAL><SHORT-NAME>Speed</SHORT-NAME>"
            "<LENGTH>16</LENGTH></I-SIGNAL></AUTOSAR>'); "
            "fclose(f); db=arxmlDatabase('g561.arxml'); "
            "m=canMessage(100,false,8); attachDatabase(m,db); "
            "m.Data=uint8([42 248 0 0 0 0 0 0]); "
            "s=m.Signals.Speed;")
        self.assertEqual(float(e["s"][0, 0]), 42 + 248 * 256)
        e = env(
            "f=fopen('g561.ldf','w'); "
            "fprintf(f,'Signals { Speed: 16, 0, ECU; }\\n"
            "Frames { Engine: 16, ECU, 8 { Speed, 0; } }'); "
            "fclose(f); db=linDatabase('g561.ldf'); "
            "tt=linMessageTimetable(canMessageTimetable("
            "canMessage(16,false,8)),db); h=height(tt); "
            "nm=tt.Name;")
        self.assertEqual(float(e["h"][0, 0]), 1.0)
        self.assertEqual(e["nm"].data[0][0], "Engine")

    def test_d6_multiplexed_nan(self):
        e = env(DBC +
                "m=canMessage(512,false,8); "
                "attachDatabase(m,db); "
                "m.Data=uint8([2 77 0 0 0 0 0 0]); "
                "a=m.Signals.A+0; b=m.Signals.B+0; "
                "m.Signals.M=1; m.Signals.A=55; d=m.Data;")
        self.assertTrue(np.isnan(float(e["a"][0, 0])))
        self.assertEqual(float(e["b"][0, 0]), 77.0)
        self.assertEqual([int(x) for x in e["d"].ravel()][:2],
                         [1, 55])

    def test_d7_counters_callback_timestamp(self):
        e = env(
            "rx=canChannel('MathWorks','Virtual 1',2); "
            "tx=canChannel('MathWorks','Virtual 1',1); "
            "rx.MessageReceivedFcn=@(c) discard(c); "
            "c0=class(rx.InitialTimestamp); "
            "start(rx); start(tx); "
            "c1=class(rx.InitialTimestamp); "
            "transmit(tx,canMessage(100,false,8)); "
            "n=rx.MessagesAvailable; "
            "r=rx.MessagesReceived; t=tx.MessagesTransmitted;")
        self.assertEqual(e["c0"], "datetime")
        self.assertEqual(e["c1"], "datetime")
        self.assertEqual(float(e["n"][0, 0]), 0.0)
        self.assertEqual(float(e["r"][0, 0]), 1.0)
        self.assertEqual(float(e["t"][0, 0]), 1.0)

    def test_d8_signal_message_info_fields(self):
        e = env(DBC +
                "si=signalInfo(db,'PG1','Speed'); "
                "mn=si.MultiplexorName; "
                "mi=messageInfo(db,'PG1'); vf=mi.VFrameFormat;")
        self.assertEqual(e["mn"], "")
        self.assertEqual(e["vf"], "ExtendedCAN")

    def test_invalid_inputs_error(self):
        bad = [
            "transmitPeriodic(canChannel('MathWorks',"
            "'Virtual 1',1),canMessage(1,false,8),'Maybe')",
            "j1939Channel(canDatabase('nope.dbc'),'Vector',"
            "'CANcaseXL 1',1)",
            "blfread('nope.blf',1)",
            "arxmlDatabase('nope.txt')",
            "linDatabase('nope.dbc')",
            "canMessageImport('nope.asc','Vector')",
            "filterBlockOnly(canChannel('MathWorks',"
            "'Virtual 1',1),'PG1')",
            "m=canMessage(1,false,8); m.Data=uint8([1 2]);",
            "ch=canChannel('MathWorks','Virtual 1',1); "
            "ch.Running=true;",
        ]
        for src in bad:
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_help_examples_run(self):
        for name in NEW:
            help_text = mr.BUILTIN_HELP[name]
            self.assertIn("مثال:", help_text, name)
            example = help_text.split("مثال:", 1)[1].strip()
            with contextlib.redirect_stdout(io.StringIO()):
                env(example)

    def test_seeded_fuzz(self):
        rng = random.Random(561)
        cases = 0
        elements = 0
        mismatches = 0
        # signal pack oracle: little-endian signals in one
        # DBC message, random physical values
        for trial in range(60):
            sigs = []
            bit = 0
            for k in range(rng.randint(1, 4)):
                size = rng.choice([4, 8, 12, 16])
                if bit + size > 64:
                    break
                factor = rng.choice([1.0, 0.5, 2.0])
                sigs.append((f"S{k}", bit, size, factor))
                bit += size
            lines = "".join(
                f" SG_ {n} : {b}|{s}@1+ ({f},0) [0|10000] "
                f"\"\" ECU\\n" for n, b, s, f in sigs)
            src = ("f=fopen('fz561.dbc','w'); "
                   "fprintf(f,'VERSION \"\"\\nBU_: ECU\\n"
                   "BO_ 256 Fz: 8 ECU\\n" + lines + "'); "
                   "fclose(f); db=canDatabase('fz561.dbc'); "
                   "m=canMessage(256,false,8); "
                   "attachDatabase(m,db); ")
            raw_total = 0
            for n, b, s, f in sigs:
                raw = rng.randint(0, (1 << s) - 1)
                raw_total |= raw << b
                src += f"m.Signals.{n}={raw * f}; "
            src += "d=m.Data;"
            e = env(src)
            want = [(raw_total >> (8 * i)) & 0xFF
                    for i in range(8)]
            got = [int(x) for x in e["d"].ravel()]
            cases += 1
            elements += 8
            mismatches += sum(1 for a, b in zip(got, want)
                              if a != b)
        # transmit -> timetable oracle
        for trial in range(40):
            count = rng.randint(1, 5)
            ids = [rng.randint(0, 2047) for _ in range(count)]
            src = ("tx=canChannel('MathWorks','Virtual 1',1); "
                   "rx=canChannel('MathWorks','Virtual 1',2); "
                   "start(rx); start(tx); ")
            for mid in ids:
                src += (f"transmit(tx,canMessage({mid},"
                        f"false,8)); ")
            src += ("tt=receive(rx,'OutputFormat',"
                    "'timetable'); got=tt.ID;")
            e = env(src)
            got = [float(x) for x in e["got"].ravel()]
            cases += 1
            elements += count
            mismatches += sum(1 for a, b in zip(got, ids)
                              if a != b) + abs(len(got) - count)
        print(f"fuzz561: cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)

    @unittest.expectedFailure
    def test_pin_real_hardware(self):
        e = env("ch=canChannel('Vector','CANcaseXL 1',1); "
                "c=class(ch);")
        self.assertEqual(e["c"], "can.Channel")

    @unittest.expectedFailure
    def test_pin_xcp_ccp_lin_channel(self):
        src = "".join(
            f"a{i}=exist('{n}');" for i, n in enumerate(
                ("xcpA2L", "linChannel",
                 "j1939ParameterGroupImport")))
        e = env(src)
        self.assertEqual([e[f"a{i}"][0, 0] for i in range(3)],
                         [5, 5, 5])


if __name__ == "__main__":
    unittest.main()
