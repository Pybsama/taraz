#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 686 Instrument Control Toolbox core (Lane 2).

Candidates measured in PHASES-fa.md first: Simulink Real-Time,
Powertrain, Vehicle Dynamics, Instrument Control, Data
Acquisition, Image Acquisition, DSP System, RF PCB,
Mixed-Signal, SerDes, Signal Integrity, Motor Control,
Battery, Hydro and Aerospace Blockset all appear zero times,
while Simscape, Automated Driving, ROS, OPC, Audio,
Communications, Antenna, Mapping, Lidar and Radar are in
PHASES; Instrument Control was taken (builtins 5387 at lane
start; this file adds exactly 34).  Contracts from the official
MathWorks pages: visadev(resourceName) creates a VISA
connection and visadevlist lists resources; readline reads to
the first terminator and strips it, writeline appends the
terminator automatically, default LF, configureTerminator
(v,"CR/LF") is the documented form; serialport(port,baudrate,
Name,Value) defaults DataBits 8 and Terminator "LF" (or "CR",
"CR/LF", 0..255); spi(vendor,boardIndex,port) with vendor
aardvark/ni845x and full-duplex writeAndRead; i2c(vendor,
boardIndex,remoteAddress) with address 0..127 or hex '50h';
binblock is IEEE 488.2 definite-length #N<D><bytes>.  The core
is a real state registry with terminator framing, binblock
encode/decode with precision and ByteOrder, SCPI *IDN? reply
plus loopback echo, and serial pin loopback logic.  Seeded
fuzz (three seeds) against an independent pure-Python
reference for line echo, manually framed binblocks in both
byte orders, writebinblock round-trips, SPI writeAndRead,
pin status and I2C address parsing.  Twenty-three undocumented
wrong-case names rejected.  Deviations D1-D8 in fuzz686-fa.md,
D1/D3/D4 pinned expectedFailure; D2/D5/D6/D7 pins
removed at step 689 (ext_compat689) because those
contracts now pass.
"""
import random
import string
import struct as pystruct
import unittest

import numpy as np

import mr

NAMES = ("visadev visadevlist visadevfind visastatus "
         "visatrigger tcpclient tcpserver tcpclientfind "
         "udpport udpportfind serialport serialportlist "
         "serialportfind writeline readline write "
         "writebinblock readbinblock writeread "
         "configureTerminator configureCallback flush spi "
         "i2c aardvark ni845x device instrhwinfo instrfind "
         "getpinstatus setDTR setRTS serialbreak "
         "writeAndRead").split()
REJECTED = ("VisaDev visadevList VISASTATUS tcpClient "
            "tcpServer udpPort serialPort serialportList "
            "writeLine readLine writeBinBlock readBinBlock "
            "configureterminator ConfigureTerminator Flush "
            "SPI I2C Aardvark NI845x instrHwInfo "
            "getPinStatus setRts setDtr").split()


def env(src):
    return mr.run_source(src).env


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


# ---- independent pure-Python reference ----
FMT = {"uint8": "B", "int16": "h", "uint32": "I",
       "single": "f", "double": "d"}


def ref_binblock_bytes(vals, prec, byteorder):
    endian = "<" if byteorder == "little-endian" else ">"
    payload = b"".join(pystruct.pack(endian + FMT[prec], v)
                       for v in vals)
    size = str(len(payload))
    return list(("#" + str(len(size)) + size).encode()
                + payload)


def ref_vals(rng, prec, n):
    if prec == "uint8":
        return [rng.randint(0, 255) for _ in range(n)]
    if prec == "int16":
        return [rng.randint(-30000, 30000) for _ in range(n)]
    if prec == "uint32":
        return [rng.randint(0, 4000000000) for _ in range(n)]
    return [rng.randint(-200, 200) / 2 for _ in range(n)]


class TestFuzz686(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NAMES), 34)
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        self.assertEqual(len(REJECTED), 23)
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
        # VISA resource parsing: GPIB board/address, COM alias
        e = env("v=visadev('GPIB0::2::INSTR'); "
                "w=visadev('COM4'); "
                "s=[v.BoardIndex v.PrimaryAddress "
                "strcmp(v.Interface,'GPIB') "
                "strcmp(w.Interface,'ASRL') "
                "w.PrimaryAddress];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [0, 2, 1, 1, 4])
        # readline strips terminator; CR/LF documented form
        e = env("v=visadev('COM30'); "
                "configureTerminator(v,'CR/LF'); "
                "n=writeline(v,'MEAS?'); "
                "s=[n strcmp(readline(v),'MEAS?')];")
        np.testing.assert_allclose(get(e).ravel(), [7, 1])
        # *IDN? SCPI reply through writeread
        e = env("v=visadev('TCPIP0::192.168.1.5::5025::"
                "SOCKET'); r=writeread(v,'*IDN?'); "
                "s=[strcmp(v.Address,'192.168.1.5') v.Port "
                "numel(r)>10];")
        np.testing.assert_allclose(get(e).ravel(), [1, 5025, 1])
        # serialport defaults and name-values
        e = env("p=serialport('COM31',115200,'DataBits',7,"
                "'Parity','even','StopBits',2); "
                "s=[p.DataBits p.StopBits "
                "strcmp(p.Parity,'even') "
                "strcmp(p.Terminator,'LF')];")
        np.testing.assert_allclose(get(e).ravel(), [7, 2, 1, 1])
        # binblock header shape: [1 2 3] uint8 -> #13 + 3 bytes
        e = env("v=visadev('COM32'); "
                "n=writebinblock(v,[1 2 3]); "
                "d=readbinblock(v); s=[n d];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [6, 1, 2, 3])
        # i2c hex address '50h' = 80; spi writeAndRead echo
        e = env("d=i2c('Aardvark',0,'50h'); "
                "p=spi('ni845x',0,0); "
                "r=writeAndRead(p,[3 0 0 0]); "
                "s=[d.RemoteAddress r];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [80, 3, 0, 0, 0])
        # pin loopback: CTS follows RTS, DSR/DCD follow DTR
        e = env("p=serialport('COM33',9600); setRTS(p,1); "
                "g=getpinstatus(p); "
                "s=[g.ClearToSend g.DataSetReady "
                "g.CarrierDetect g.RingIndicator];")
        np.testing.assert_allclose(get(e).ravel(), [1, 0, 0, 0])
        # flush clears the input buffer
        e = env("v=visadev('COM34'); writeline(v,'ABC'); "
                "s=flush(v);")
        np.testing.assert_allclose(get(e).ravel(), [0])
        # discovery lists see created objects
        e = env("v=visadev('COM35'); p=serialport('COM36',"
                "9600); s=[numel(visadevfind())>=1 "
                "numel(serialportlist())>=1 "
                "numel(instrfind())>=2 "
                "instrhwinfo().NumObjects>=2];")
        np.testing.assert_allclose(get(e).ravel(), [1, 1, 1, 1])

    def test_fuzz_three_seeds(self):
        cases = elements = mismatches = 0
        terms = [("LF", 1), ("CR", 1), ("CR/LF", 2)]
        precs = ["uint8", "int16", "uint32", "single",
                 "double"]
        for seed in (686, 1686, 2686):
            rng = random.Random(seed)
            for case in range(120):
                token = "".join(rng.choice(
                    string.ascii_uppercase + string.digits)
                    for _ in range(rng.randint(3, 10)))
                term, term_len = terms[case % 3]
                prec = precs[rng.randrange(len(precs))]
                byteorder = rng.choice(
                    ["little-endian", "big-endian"])
                vals = ref_vals(rng, prec, rng.randint(1, 6))
                framed = ref_binblock_bytes(vals, prec,
                                            byteorder)
                spi_vals = [rng.randint(0, 255)
                            for _ in range(rng.randint(1, 5))]
                dtr, rts = rng.randint(0, 1), rng.randint(0, 1)
                addr = rng.randint(0, 127)
                vals_txt = " ".join(repr(v) for v in vals)
                framed_txt = " ".join(str(b) for b in framed)
                spi_txt = " ".join(str(b) for b in spi_vals)
                e = env(
                    "t=tcpclient('127.0.0.1',"
                    f"{20000 + case},'ByteOrder',"
                    f"'{byteorder}'); "
                    f"configureTerminator(t,'{term}'); "
                    f"nw=writeline(t,'{token}'); "
                    "line=readline(t); "
                    f"write(t,[{framed_txt}]); "
                    f"d1=readbinblock(t,'{prec}'); "
                    f"nb=writebinblock(t,[{vals_txt}],"
                    f"'{prec}'); "
                    f"d2=readbinblock(t,'{prec}'); "
                    "p=serialport('COM40',9600); "
                    f"setDTR(p,{dtr}); setRTS(p,{rts}); "
                    "g=getpinstatus(p); "
                    "sp=spi('aardvark',0,0); "
                    f"sr=writeAndRead(sp,[{spi_txt}]); "
                    f"ic=i2c('NI845x',0,{addr}); "
                    "s=[nw nb g.ClearToSend g.DataSetReady "
                    "g.CarrierDetect g.RingIndicator "
                    "ic.RemoteAddress];")
                cases += 1
                # line echo + written count (token + terminator)
                elements += len(token) + 1
                if e["line"] != token:
                    mismatches += 1
                want_s = [len(token) + term_len,
                          len(framed), rts, dtr, dtr, 0, addr]
                elements += len(want_s)
                if get(e).ravel().tolist() != \
                        [float(x) for x in want_s]:
                    mismatches += 1
                # manually framed binblock vs reference bytes
                elements += len(vals)
                if get(e, "d1").ravel().tolist() != \
                        [float(v) for v in vals]:
                    mismatches += 1
                # writebinblock round-trip
                elements += len(vals)
                if get(e, "d2").ravel().tolist() != \
                        [float(v) for v in vals]:
                    mismatches += 1
                # SPI full-duplex loopback
                elements += len(spi_vals)
                if get(e, "sr").ravel().tolist() != \
                        [float(v) for v in spi_vals]:
                    mismatches += 1
        print(f"fuzz686 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 300)
        self.assertGreaterEqual(elements, 3000)

    # ---- D1-D7: D2/D5/D6/D7 fixed at step 689; ----
    # ---- D1/D3/D4 pins remain ----
    @unittest.expectedFailure
    def test_d1_handle_property_live(self):
        # NumBytesAvailable is live on a handle object
        e = env("v=visadev('COM41'); writeline(v,'abc'); "
                "s=v.NumBytesAvailable;")
        np.testing.assert_allclose(get(e).ravel(), [4])

    def test_d2_read_dispatch(self):
        e = env("v=visadev('COM42'); write(v,[7 8 9]); "
                "s=read(v,3);")
        np.testing.assert_allclose(get(e).ravel(), [7, 8, 9])

    @unittest.expectedFailure
    def test_d3_real_hardware_list(self):
        # visadevlist lists system hardware, not created objs
        e = env("s=numel(visadevlist());")
        np.testing.assert_allclose(get(e).ravel(), [0])

    @unittest.expectedFailure
    def test_d4_writeline_no_output(self):
        # MATLAB writeline returns nothing; assigning errors
        with self.assertRaises(Exception):
            env("v=visadev('COM43'); s=writeline(v,'X');")

    def test_d5_callback_fires(self):
        e = env("p=serialport('COM44',9600); "
                "configureCallback(p,'byte',2,'cb686'); "
                "writeline(p,'abcd'); "
                "s=p.BytesAvailableFcnCount; "
                "g=getpinstatus(p); s=g.CallbackCount;")
        np.testing.assert_allclose(get(e).ravel(), [1])

    def test_d6_icdevice_driver(self):
        e = env("d=icdevice('x.mdd','COM45'); s=1;")
        np.testing.assert_allclose(get(e).ravel(), [1])

    def test_d7_indefinite_binblock(self):
        # IEEE 488.2 indefinite block #0<bytes><terminator>
        e = env("v=visadev('COM46'); "
                "write(v,[35 48 1 2 3 10]); "
                "s=readbinblock(v);")
        np.testing.assert_allclose(get(e).ravel(), [1, 2, 3])


if __name__ == "__main__":
    unittest.main()
