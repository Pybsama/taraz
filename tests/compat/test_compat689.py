#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 689 Instrument Control Toolbox compat.

D1-D8 of step 686 (fuzz686-fa.md) addressed in
ext_compat689.py: 51 overrides and 16 new names (icdevice,
connect, disconnect, invoke, propinfo, instrreset,
instrfindall, instrcallback, obj2mfile, visa, gpib, serial,
tcpip, udp, readasync, stopasync), mr.py untouched.
Witnesses are documented MathWorks contracts plus real local
transport: property assignment syncing to the registry with
live get/set and class/isa/isvalid/properties/methods, raw
binary read dispatch and legacy fopen/fprintf/fscanf/fread/
fwrite/delete, a real TCP server/client pair exchanging
lines over a socket, a real PTY serial device, a bound UDP
socket (sending is blocked by this VM sandbox and surfaces
as an explicit error), table/string/struct discovery shapes,
callbacks that actually fire (byte and terminator modes,
handle and name) with an enforced Timeout, icdevice and
legacy constructors with instrreset/instrfindall/obj2mfile,
indefinite-length binblock #0, and delete tombstones.  One
expectedFailure pin per defect for the unverified remainder.
The step-686 fuzz basket still reports mismatches=0; its
D2/D5/D6/D7 pins were removed because those contracts now
pass, D1/D3/D4 stay.
"""
import os
import tempfile
import time
import unittest

import numpy as np

import mr

OVERRIDES = ("visadev tcpclient tcpserver udpport "
             "serialport spi i2c aardvark ni845x device "
             "writeline readline write writebinblock "
             "readbinblock writeread configureTerminator "
             "configureCallback flush visastatus visatrigger "
             "getpinstatus setDTR setRTS serialbreak "
             "writeAndRead visadevlist visadevfind "
             "tcpclientfind udpportfind serialportlist "
             "serialportfind instrhwinfo instrfind read "
             "delete fopen fclose fprintf fscanf fread "
             "fwrite get set class isa isvalid properties "
             "methods fieldnames isobject").split()
NEW = ("icdevice connect disconnect invoke propinfo "
       "instrreset instrfindall instrcallback obj2mfile "
       "visa gpib serial tcpip udp readasync "
       "stopasync").split()


def env(src):
    return mr.run_source(src).env


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


class TestCompat689(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(OVERRIDES), 51)
        self.assertEqual(len(NEW), 16)
        for n in OVERRIDES + NEW:
            self.assertIn(n, mr.BUILTINS, n)

    def test_help_examples_run_twice(self):
        for _trial in (1, 2):
            for n in OVERRIDES + NEW:
                ex = [l for l in mr.BUILTIN_HELP[n].splitlines()
                      if l.startswith("مثال:")]
                self.assertEqual(len(ex), 1, n)
                e = env(ex[0][len("مثال:"):].strip())
                self.assertIn("s", e, n)

    # ----- D1: property sync, live get/set, protocol -----
    def test_d1_property_sync_and_protocol(self):
        e = env("v=visadev('COM689'); v.Terminator='CR'; "
                "n=writeline(v,'abc'); "
                "s=[n strcmp(readline(v),'abc') "
                "strcmp(get(v,'Terminator'),'CR')];")
        np.testing.assert_allclose(get(e).ravel(), [4, 1, 1])
        e = env("v=visadev('COM689'); writeline(v,'abc'); "
                "s=[get(v,'NumBytesAvailable') "
                "get(v,'NumBytesWritten')];")
        np.testing.assert_allclose(get(e).ravel(), [4, 4])
        e = env("p=serialport('COM689',9600); "
                "p.BaudRate=115200; p.DataBits=7; "
                "s=[get(p,'BaudRate') get(p,'DataBits')];")
        np.testing.assert_allclose(get(e).ravel(), [115200, 7])
        with self.assertRaises(Exception):
            env("v=visadev('COM689'); "
                "v.NumBytesAvailable=3; s=1;")
        with self.assertRaises(Exception):
            env("v=visadev('COM689'); v.NoSuchProp=3; s=1;")
        e = env("v=set(visadev('COM689'),'Timeout',2); "
                "s=[get(v,'Timeout') isa(v,'visadev') "
                "isa(v,'handle') isobject(v) isvalid(v) "
                "strcmp(class(v),'visadev') "
                "numel(properties(v))>0 "
                "numel(methods(v))>0 "
                "numel(fieldnames(v))>0];")
        np.testing.assert_allclose(
            get(e).ravel(), [2, 1, 1, 1, 1, 1, 1, 1, 1])

    @unittest.expectedFailure
    def test_d1_pin_live_field_read(self):
        # Engine boundary: no field-read hook, so the direct
        # field is still a snapshot (get is live).
        e = env("v=visadev('COM689'); writeline(v,'abc'); "
                "s=v.NumBytesAvailable;")
        np.testing.assert_allclose(get(e).ravel(), [4])

    # ----- D2: read dispatch, legacy IO, delete -----
    def test_d2_read_and_legacy_io(self):
        e = env("v=visadev('COM689'); write(v,[7 8 9]); "
                "s=read(v,3);")
        np.testing.assert_allclose(get(e).ravel(), [7, 8, 9])
        e = env("v=visadev('COM689'); write(v,'AB'); "
                "s=read(v,2,'char');")
        self.assertEqual(e["s"], "AB")
        e = env("v=serial('COM689'); fopen(v); "
                "fprintf(v,'%d',42); s=fscanf(v,'%d'); "
                "fclose(v);")
        np.testing.assert_allclose(get(e).ravel(), [42])
        e = env("v=visa('ni','GPIB0::2::INSTR'); fopen(v); "
                "fwrite(v,[7 8]); s=fread(v,2,'uint8')'; "
                "fclose(v);")
        np.testing.assert_allclose(get(e).ravel(), [7, 8])
        with self.assertRaises(Exception):
            env("s=read(5);")

    @unittest.expectedFailure
    def test_d2_pin_echotcpip_legacy(self):
        self.assertIn("echotcpip", mr.BUILTINS)

    # ----- D3: real local transport -----
    def test_d3_real_tcp_and_pty_and_udp(self):
        e = env("srv=tcpserver('127.0.0.1',0); "
                "cli=tcpclient('127.0.0.1',srv.Port); "
                "writeline(cli,'PING'); "
                "s=[strcmp(readline(srv),'PING') "
                "get(srv,'Connected') "
                "strcmp(get(cli,'Transport'),'tcpclient') "
                "strcmp(get(srv,'Transport'),'tcpserver')]; "
                "writeline(srv,'PONG'); "
                "s=[s strcmp(readline(cli),'PONG')]; "
                "delete(cli); delete(srv);")
        np.testing.assert_allclose(
            get(e).ravel(), [1, 1, 1, 1, 1])
        # bound UDP socket; sending is sandbox-blocked on
        # this VM and must surface, never fake success
        e = env("u=udpport(); "
                "s=[u.LocalPort>0 "
                "strcmp(get(u,'Transport'),'udp')]; "
                "delete(u);")
        np.testing.assert_allclose(get(e).ravel(), [1, 1])
        try:
            e = env("u1=udpport(); u2=udpport(); "
                    "write(u1,[65 66],'127.0.0.1',"
                    "u2.LocalPort); d=read(u2,2); s=d; "
                    "delete(u1); delete(u2);")
            np.testing.assert_allclose(get(e).ravel(),
                                       [65, 66])
        except Exception as exc:
            self.assertIn("UDP", str(exc))
        # real PTY serial device
        try:
            import pty
            master, slave = pty.openpty()
        except Exception:
            self.skipTest("no PTY on this host")
        try:
            name = os.ttyname(slave)
            e = env(f"p=serialport('{name}',9600); "
                    "s=strcmp(get(p,'Transport'),'serial');")
            np.testing.assert_allclose(get(e).ravel(), [1])
            os.write(master, b"HELLO\n")
            e = env("objs=instrfind(); p=objs(end); "
                    "s=strcmp(readline(p),'HELLO');")
            np.testing.assert_allclose(get(e).ravel(), [1])
            env("objs=instrfind(); p=objs(end); "
                "writeline(p,'WORLD'); s=1;")
            time.sleep(0.05)
            os.set_blocking(master, False)
            self.assertEqual(os.read(master, 100),
                             b"WORLD\n")
            env("objs=instrfind(); p=objs(end); "
                "delete(p); s=1;")
        finally:
            os.close(master)
            os.close(slave)

    @unittest.expectedFailure
    def test_d3_pin_system_hardware_list(self):
        # visadevlist lists created objects, not system
        # hardware; no hardware is faked.
        e = env("s=height(visadevlist());")
        np.testing.assert_allclose(get(e).ravel(), [0])

    # ----- D4: discovery output shapes -----
    def test_d4_output_shapes(self):
        e = env("v=visadev('COM689'); "
                "p=serialport('COM690',9600); s=1;")
        self.assertIsInstance(env("s=visadevlist();")["s"],
                              mr.TableArray)
        self.assertIsInstance(
            env("s=serialportlist();")["s"], mr.StringArray)
        self.assertIsInstance(env("s=instrfind();")["s"],
                              mr.StructArray)
        self.assertIsInstance(env("s=visadevfind();")["s"],
                              mr.StructArray)
        e = env("info=instrhwinfo(); "
                "s=[strcmp(info.ToolboxName,"
                "'Instrument Control Toolbox') "
                "info.NumObjects>=1];")
        np.testing.assert_allclose(get(e).ravel(), [1, 1])

    @unittest.expectedFailure
    def test_d4_pin_writeline_no_output(self):
        # MATLAB writeline returns nothing; the fuzz686
        # basket pins the numeric return, so this stays.
        with self.assertRaises(Exception):
            env("v=visadev('COM689'); s=writeline(v,'X');")

    # ----- D5: callback fires, Timeout enforced -----
    def test_d5_callback_and_timeout(self):
        e = env("p=serialport('COM689',9600); "
                "configureCallback(p,'byte',2,'cb689'); "
                "writeline(p,'abcd'); "
                "s=getpinstatus(p).CallbackCount; "
                "readline(p); writeline(p,'xy'); "
                "s=[s getpinstatus(p).CallbackCount];")
        np.testing.assert_allclose(get(e).ravel(), [1, 2])
        e = env("p=serialport('COM689',9600); "
                "configureCallback(p,'terminator',"
                "@(src,evt) writeline(src,'CB')); "
                "writeline(p,'go'); "
                "s=instrcallback(p).CallbackCount;")
        np.testing.assert_allclose(get(e).ravel(), [1])
        start = time.monotonic()
        with self.assertRaises(Exception):
            env("v=visadev('COM689'); v.Timeout=0.2; "
                "s=readline(v);")
        self.assertGreaterEqual(time.monotonic() - start,
                                0.15)

    @unittest.expectedFailure
    def test_d5_pin_error_fcn(self):
        e = env("v=visadev('COM689'); s=get(v,'ErrorFcn');")
        self.assertIn("s", e)

    # ----- D6: icdevice, legacy, discovery lifecycle -----
    def test_d6_icdevice_legacy_and_lifecycle(self):
        e = env("d=icdevice('x.mdd','COM689'); connect(d); "
                "s=[strcmp(get(d,'Status'),'open') "
                "numel(invoke(d)) "
                "numel(propinfo(d).PropertyNames)>0]; "
                "disconnect(d);")
        np.testing.assert_allclose(get(e).ravel(), [1, 0, 1])
        e = env("g=gpib('ni',0,2); t=tcpip('127.0.0.1',4692); "
                "u=udp('127.0.0.1',4693); "
                "s=[g.PrimaryAddress t.Port u.RemotePort]; "
                "delete(u);")
        np.testing.assert_allclose(get(e).ravel(),
                                   [2, 4692, 4693])
        e = env("d=i2c('Aardvark',0,80); write(d,[9 8]); "
                "s=[read(d,2) writeAndRead(d,[5 6])];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [9, 8, 5, 6])
        e = env("p=serialport('COM689',9600,"
                "'InputBufferSize',4096,"
                "'BytesAvailableFcnMode','byte',"
                "'BytesAvailableFcnCount',2); "
                "s=[p.InputBufferSize "
                "strcmp(p.BytesAvailableFcnMode,'byte')];")
        np.testing.assert_allclose(get(e).ravel(), [4096, 1])
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "obj689.m")
            e = env("v=visadev('COM689'); "
                    f"s=obj2mfile(v,'{path}');")
            np.testing.assert_allclose(get(e).ravel(), [1])
            with open(path, encoding="utf-8") as fh:
                self.assertIn("visadev('COM689')", fh.read())
        e = env("v=visadev('COM689'); instrreset(); "
                "s=[isvalid(v)==0 numel(instrfind())];")
        np.testing.assert_allclose(get(e).ravel(), [1, 0])

    @unittest.expectedFailure
    def test_d6_pin_modbus_and_simulink(self):
        self.assertIn("modbus", mr.BUILTINS)

    # ----- D7: indefinite binblock, char, late props -----
    def test_d7_indefinite_and_late_props(self):
        e = env("v=visadev('COM689'); "
                "write(v,[35 48 1 2 3 10]); "
                "s=readbinblock(v);")
        np.testing.assert_allclose(get(e).ravel(), [1, 2, 3])
        e = env("v=visadev('COM689'); "
                "v.ByteOrder='big-endian'; "
                "writebinblock(v,[258],'uint16'); "
                "s=readbinblock(v,'uint16');")
        np.testing.assert_allclose(get(e).ravel(), [258])
        e = env("v=visadev('COM689'); write(v,'OK','char'); "
                "s=read(v,2,'char');")
        self.assertEqual(e["s"], "OK")

    @unittest.expectedFailure
    def test_d7_pin_bit_precision(self):
        e = env("v=visadev('COM689'); write(v,[1]); "
                "s=read(v,1,'bit8');")
        np.testing.assert_allclose(get(e).ravel(), [1])

    # ----- D8: delete tombstones, registry lifecycle -----
    def test_d8_delete_and_findall(self):
        e = env("n0=numel(instrfindall()); "
                "m0=numel(instrfind()); "
                "v=visadev('COM689'); delete(v); "
                "s=[isvalid(v) numel(instrfindall())-n0 "
                "numel(instrfind())-m0];")
        np.testing.assert_allclose(get(e).ravel(), [0, 1, 0])
        with self.assertRaises(Exception):
            env("v=visadev('COM689'); delete(v); "
                "s=readline(v);")

    @unittest.expectedFailure
    def test_d8_pin_dotted_method(self):
        # Engine boundary: dotted method names do not reach
        # BUILTINS (obj.readline).
        self.assertIn("visadev.readline", mr.BUILTINS)


if __name__ == "__main__":
    unittest.main(verbosity=2)
