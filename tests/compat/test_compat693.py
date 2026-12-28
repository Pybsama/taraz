#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 693 Data Acquisition Toolbox compat.

D1-D8 of step 690 (fuzz690-fa.md) addressed in
ext_compat693.py: 38 overrides and 4 new names (daqhelp,
daqsupport, resetcounters, startForeground), mr.py
untouched.  Witnesses are documented MathWorks contracts:
read(d)/read(d,span) timetable with Time and
Device_channel variables and OutputFormat='Matrix' with
timestamps, daqlist/daqvendorlist tables with documented
columns, DataAcquisition properties (Rate, Running,
NumScansAvailable/Acquired/Queued/OutputByHardware,
RateLimit, ScansAvailableFcn(+Count), ScansRequiredFcn,
ErrorOccurredFcn, DigitalTriggerTimeout, UserData),
start Continuous/finite/RepeatOutput with callbacks that
actually fire and can read/stop, channel Range/Coupling/
TerminalConfig/Name with range validation on write, and
delete tombstones.  No hardware is faked: Transport is
'simulated-analytic' and daqlist labels its simulated
Dev1.  One expectedFailure pin per defect for the
unverified remainder.  The step-690 fuzz basket still
reports mismatches=0; its D2/D7 pins were removed because
those contracts now pass, D1/D3/D4/D5/D6 stay.
"""
import math
import random
import unittest

import numpy as np

import mr

OVERRIDES = ("daq daqlist daqvendorlist daqreset addinput "
             "addoutput addbidirectional addtrigger addclock "
             "removechannel readwrite preload getscandata "
             "inputSingleScan outputSingleScan "
             "queueOutputData startBackground trigger "
             "addAnalogInputChannel addAnalogOutputChannel "
             "addDigitalChannel addCounterInputChannel "
             "addAudioInputChannel read write start stop "
             "flush get set class isa isvalid isobject "
             "properties methods fieldnames delete").split()
NEW = "daqhelp daqsupport resetcounters startForeground" \
    .split()


def env(src):
    return mr.run_source(src).env


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


def ref_sample(j, meas, i, rate):
    t = i / rate
    if meas == "Digital":
        return float(int(math.floor(t * (j + 1) * 2)) % 2)
    if meas == "Counter":
        return float(i * (j + 1))
    s = math.sin(2 * math.pi * (j + 1) * t)
    if meas in ("Thermocouple", "RTD"):
        return 25.0 + 5.0 * s
    if meas == "Current":
        return 0.001 * s
    return s


class TestCompat693(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(OVERRIDES), 38)
        self.assertEqual(len(NEW), 4)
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
        e = env("d=daq('ni'); d.Rate=4; "
                "addinput(d,'Dev1','ai0','Voltage'); "
                "r=read(d,4,'OutputFormat','Matrix'); "
                "s=[r' get(d,'Rate') get(d,'NumScansAcquired')];")
        np.testing.assert_allclose(
            get(e).ravel(), [0, 1, 0, -1, 4, 4], atol=1e-12)
        e = env("d=set(daq('ni'),'Rate',250,"
                "'DigitalTriggerTimeout',3); "
                "s=[get(d,'Rate') "
                "get(d,'DigitalTriggerTimeout') "
                "isa(d,'daq.interfaces.DataAcquisition') "
                "isa(d,'handle') isobject(d) isvalid(d) "
                "strcmp(class(d),"
                "'daq.interfaces.DataAcquisition') "
                "numel(properties(d))>0 "
                "numel(methods(d))>0 "
                "numel(fieldnames(d))>0 "
                "strcmp(get(d,'Transport'),"
                "'simulated-analytic')];")
        np.testing.assert_allclose(
            get(e).ravel(), [250, 3] + [1] * 9)
        with self.assertRaises(Exception):
            env("d=daq('ni'); d.Running=1; s=1;")
        with self.assertRaises(Exception):
            env("d=daq('ni'); d.NoSuchProp=3; s=1;")
        # stale snapshot never reverts Rate (registry wins)
        e = env("d=daq('ni'); old=d; d.Rate=4; "
                "addinput(old,'Dev1','ai0','Voltage'); "
                "s=get(old,'Rate');")
        np.testing.assert_allclose(get(e).ravel(), [4])
        # channel properties
        e = env("d=daq('ni'); "
                "ch=addinput(d,'Dev1','ai1','Voltage'); "
                "ch.Range=[-5 5]; ch.Coupling='AC'; "
                "s=[get(ch,'Range') "
                "strcmp(get(ch,'Name'),'Dev1_ai1') "
                "strcmp(get(ch,'Coupling'),'AC') "
                "numel(get(d,'Channels'))];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [-5, 5, 1, 1, 1])

    @unittest.expectedFailure
    def test_d1_pin_live_field_read(self):
        # Engine boundary: no field-read hook, so the direct
        # field is still a snapshot (get is live).
        e = env("d=daq('ni'); addinput(d,'Dev1','ai0',"
                "'Voltage'); getscandata(d,7); "
                "s=d.NumScansAcquired;")
        np.testing.assert_allclose(get(e).ravel(), [7])

    # ----- D2: read/write/start/stop/flush dispatch -----
    def test_d2_dispatch(self):
        e = env("d=daq('ni'); d.Rate=4; "
                "addinput(d,'Dev1','ai0','Voltage'); "
                "r=read(d); s=[height(r) width(r) "
                "istimetable(r) r.Dev1_ai0]; "
                "r2=read(d,seconds(1)); "
                "s=[s height(r2)];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [1, 1, 1, 0, 4])
        e = env("d=daq('ni'); d.Rate=4; "
                "addinput(d,'Dev1','ai0','Voltage'); "
                "[r,ts]=read(d,4,'OutputFormat','Matrix'); "
                "s=[r' ts'];")
        np.testing.assert_allclose(
            get(e).ravel(),
            [0, 1, 0, -1, 0, 0.25, 0.5, 0.75], atol=1e-12)
        e = env("d=daq('ni'); addoutput(d,'Dev1','ao0',"
                "'Voltage'); n=write(d,[1;2;3]); "
                "s=[n get(d,'NumScansOutputByHardware') "
                "get(d,'NumScansQueued')];")
        np.testing.assert_allclose(get(e).ravel(), [3, 3, 0])
        e = env("d=daq('ni'); d.Rate=100; "
                "addinput(d,'Dev1','ai0','Voltage'); "
                "start(d,25); "
                "s=[get(d,'NumScansAvailable') "
                "get(d,'Running')]; "
                "r=read(d,'all','OutputFormat','Matrix'); "
                "s=[s size(r,1) get(d,'NumScansAvailable')]; "
                "start(d,'Continuous'); "
                "s=[s get(d,'Running')]; stop(d); "
                "s=[s get(d,'Running') flush(d) "
                "get(d,'NumScansAvailable')];")
        np.testing.assert_allclose(
            get(e).ravel(), [25, 0, 25, 0, 1, 0, 10, 0])
        # non-DAQ meanings preserved
        e = env("v=visadev('COM693'); write(v,[7 8]); "
                "s=read(v,2);")
        np.testing.assert_allclose(get(e).ravel(), [7, 8])

    @unittest.expectedFailure
    def test_d2_pin_write_no_output(self):
        # MATLAB write returns nothing; the numeric return
        # stays for the engine, so this remains pinned.
        with self.assertRaises(Exception):
            env("d=daq('ni'); addoutput(d,'Dev1','ao0',"
                "'Voltage'); s=write(d,1);")

    # ----- D3: honest simulated transport -----
    def test_d3_honest_simulation(self):
        e = env("s=[height(daqlist()) width(daqlist()) "
                "height(daqlist('ni')) width(daqlist('ni'))];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [3, 5, 1, 4])
        self.assertIsInstance(env("s=daqlist();")["s"],
                              mr.TableArray)
        e = env("d=daq('ni'); "
                "s=strcmp(get(d,'Transport'),"
                "'simulated-analytic');")
        np.testing.assert_allclose(get(e).ravel(), [1])

    @unittest.expectedFailure
    def test_d3_pin_system_hardware_list(self):
        # daqlist lists the labelled simulated Dev1, not
        # system hardware; no hardware is faked.
        e = env("s=height(daqlist());")
        np.testing.assert_allclose(get(e).ravel(), [0])

    # ----- D4: timetable / table output shapes -----
    def test_d4_output_shapes(self):
        e = env("d=daq('ni'); d.Rate=4; "
                "addinput(d,'Dev1','ai0','Voltage'); "
                "addinput(d,'Dev1','ai1','Voltage'); "
                "r=read(d,4); "
                "s=[height(r) width(r) r.Dev1_ai0(2) "
                "seconds(r.Time(2))];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [4, 2, 1, 0.25], atol=1e-12)
        self.assertIsInstance(env("s=daqvendorlist();")["s"],
                              mr.TableArray)
        e = env("s=[height(daqvendorlist()) "
                "width(daqvendorlist())];")
        np.testing.assert_allclose(get(e).ravel(), [3, 4])
        e = env("d=daq('ni'); addinput(d,'Dev1','ai0',"
                "'Voltage'); addoutput(d,'Dev1','ao0',"
                "'Voltage'); "
                "r=readwrite(d,[1;2],'OutputFormat',"
                "'Timetable'); s=r.Dev1_ai0';")
        np.testing.assert_allclose(get(e).ravel(), [1, 2])

    @unittest.expectedFailure
    def test_d4_pin_getscandata_timetable(self):
        # getscandata/inputSingleScan/readwrite default stay
        # matrix: the fuzz690 basket pins that shape.
        e = env("d=daq('ni'); addinput(d,'Dev1','ai0',"
                "'Voltage'); r=getscandata(d,3); "
                "s=r.Dev1_ai0(1);")
        np.testing.assert_allclose(get(e).ravel(), [0])

    # ----- D5: callbacks fire, background buffer -----
    def test_d5_callback_and_background(self):
        # callback drains via read: 30 scans, count 10
        e = env("d=daq('ni'); d.Rate=100; "
                "addinput(d,'Dev1','ai0','Voltage'); "
                "d.ScansAvailableFcnCount=10; "
                "d.ScansAvailableFcn=@(src,evt) "
                "read(src,10,'OutputFormat','Matrix'); "
                "start(d,30); "
                "s=[get(d,'CallbackCount') "
                "get(d,'NumScansAvailable') "
                "get(d,'NumScansAcquired')];")
        np.testing.assert_allclose(get(e).ravel(), [3, 0, 30])
        # callback that does not drain still fires per count
        e = env("d=daq('ni'); d.Rate=100; "
                "addinput(d,'Dev1','ai0','Voltage'); "
                "d.ScansAvailableFcnCount=10; "
                "d.ScansAvailableFcn=@(src,evt) 1; "
                "start(d,30); "
                "s=[get(d,'CallbackCount') "
                "get(d,'NumScansAvailable')];")
        np.testing.assert_allclose(get(e).ravel(), [3, 30])
        # callback stops continuous acquisition
        e = env("d=daq('ni'); d.Rate=100; "
                "addinput(d,'Dev1','ai0','Voltage'); "
                "d.ScansAvailableFcnCount=10; "
                "d.ScansAvailableFcn=@(src,evt) stop(src); "
                "start(d,'Continuous'); "
                "s=[get(d,'Running') get(d,'CallbackCount') "
                "get(d,'NumScansAvailable')];")
        np.testing.assert_allclose(get(e).ravel(), [0, 1, 10])
        # ScansRequiredFcn in RepeatOutput
        e = env("d=daq('ni'); addoutput(d,'Dev1','ao0',"
                "'Voltage'); preload(d,[1;2]); "
                "d.ScansRequiredFcn=@(src,evt) "
                "preload(src,[3;4]); "
                "start(d,'RepeatOutput'); "
                "s=[get(d,'NumScansOutputByHardware') "
                "get(d,'NumScansQueued') "
                "get(d,'CallbackCount')]; stop(d);")
        np.testing.assert_allclose(get(e).ravel(), [4, 0, 1])
        # ErrorOccurredFcn receives callback errors
        e = env("d=daq('ni'); d.Rate=100; "
                "addinput(d,'Dev1','ai0','Voltage'); "
                "d.ScansAvailableFcnCount=5; "
                "d.ScansAvailableFcn=@(src,evt) "
                "error('boom693'); "
                "d.ErrorOccurredFcn=@(src,evt) stop(src); "
                "start(d,10); "
                "s=[get(d,'CallbackCount') "
                "numel(get(d,'LastCallbackError'))>0];")
        np.testing.assert_allclose(get(e).ravel(), [1, 1])

    @unittest.expectedFailure
    def test_d5_pin_wall_clock_background(self):
        # Production is synchronous/deterministic, not a
        # wall-clock thread: after startBackground(d) the
        # snapshot field is still the creation snapshot.
        e = env("d=daq('ni'); addinput(d,'Dev1','ai0',"
                "'Voltage'); startBackground(d); "
                "s=d.NumScansAvailable;")
        np.testing.assert_allclose(get(e).ravel(), [1000])

    # ----- D6: new names, audio vendor -----
    def test_d6_new_names_and_audio(self):
        e = env("d=daq('audio'); "
                "ch=addinput(d,'Audio0','ai0','Audio'); "
                "s=[ch.Index numel(daqhelp())>0 "
                "numel(daqsupport()) "
                "numel(daqsupport('ni'))];")
        np.testing.assert_allclose(get(e).ravel(), [1, 1, 5, 1])
        e = env("d=daq('ni'); addinput(d,'Dev1','ctr0',"
                "'Counter'); r=getscandata(d,3); "
                "resetcounters(d); b=inputSingleScan(d); "
                "s=[r' b];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [0, 1, 2, 0])
        e = env("d=daq('ni'); addinput(d,'Dev1','ai0',"
                "'Voltage'); n=startForeground(d,5); "
                "s=[n get(d,'NumScansAcquired')];")
        np.testing.assert_allclose(get(e).ravel(), [5, 5])

    @unittest.expectedFailure
    def test_d6_pin_dotted_create_session(self):
        e = env("s=daq.createSession('ni'); s=1;")
        np.testing.assert_allclose(get(e).ravel(), [1])

    # ----- D7: range validation, queue semantics -----
    def test_d7_range_and_queue(self):
        with self.assertRaises(Exception):
            env("d=daq('ni'); addoutput(d,'Dev1','ao0',"
                "'Voltage'); outputSingleScan(d,99);")
        with self.assertRaises(Exception):
            env("d=daq('ni'); addoutput(d,'Dev1','ao0',"
                "'Voltage'); write(d,[1;99]);")
        # narrowed channel range is enforced
        with self.assertRaises(Exception):
            env("d=daq('ni'); "
                "ch=addoutput(d,'Dev1','ao0','Voltage'); "
                "ch.Range=[-5 5]; write(d,7); s=1;")
        e = env("d=daq('ni'); addoutput(d,'Dev1','ao0',"
                "'Voltage'); preload(d,[1;2;3]); "
                "s=[get(d,'NumScansQueued') "
                "get(d,'NumScansAvailable') "
                "numel(get(d,'RateLimit'))]; flush(d); "
                "s=[s get(d,'NumScansQueued')];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [3, 0, 0, 0])

    @unittest.expectedFailure
    def test_d7_pin_rate_limit_bound(self):
        # RateLimit is empty (unknown); no hardware bound
        # is invented, so an absurd Rate still passes.
        with self.assertRaises(Exception):
            env("d=daq('ni'); d.Rate=1e12; s=1;")

    # ----- D8: delete tombstones, daqreset -----
    def test_d8_delete_and_reset(self):
        e = env("d=daq('ni'); addinput(d,'Dev1','ai0',"
                "'Voltage'); delete(d); s=isvalid(d);")
        np.testing.assert_allclose(get(e).ravel(), [0])
        with self.assertRaises(Exception):
            env("d=daq('ni'); addinput(d,'Dev1','ai0',"
                "'Voltage'); delete(d); r=read(d,1); s=1;")
        e = env("d=daq('mcc'); n=daqreset(); "
                "s=[n>=1 isvalid(d)];")
        np.testing.assert_allclose(get(e).ravel(), [1, 0])

    @unittest.expectedFailure
    def test_d8_pin_dotted_method(self):
        # Engine boundary: dotted method names do not reach
        # BUILTINS (d.read).
        self.assertIn("daq.read", mr.BUILTINS)

    # ----- fuzz vs independent analytic reference -----
    def test_fuzz_three_seeds(self):
        cases = elements = mismatches = 0
        meas_pool = [("ai", "Voltage"), ("ai", "Current"),
                     ("ai", "Thermocouple"),
                     ("port", "Digital"), ("ctr", "Counter")]
        for seed in (693, 1693, 2693):
            rng = random.Random(seed)
            for case in range(120):
                vendor = rng.choice(["ni", "mcc", "digilent"])
                rate = rng.choice([4, 10, 100, 1000])
                n_in = rng.randint(1, 4)
                chans, used = [], set()
                for j in range(n_in):
                    kind, meas = meas_pool[
                        rng.randrange(len(meas_pool))]
                    while (kind, j) in used:
                        j += 10
                    used.add((kind, j))
                    if kind == "port":
                        cid = f"port0/line{j % 8}"
                        if cid in [c[0] for c in chans]:
                            cid = f"port1/line{j % 8}"
                    else:
                        cid = f"{kind}{j}"
                    chans.append((cid, meas))
                n = rng.randint(1, 12)
                bg = rng.randint(1, 30)
                count = rng.choice([1, 5, 10])
                adds = "".join(
                    f"addinput(d,'Dev1','{cid}','{meas}'); "
                    for cid, meas in chans)
                e = env(
                    f"d=daq('{vendor}'); d.Rate={rate}; "
                    + adds
                    + f"[a,ts]=read(d,{n},'OutputFormat',"
                      "'Matrix'); "
                    + f"d.ScansAvailableFcnCount={count}; "
                    + "d.ScansAvailableFcn=@(src,evt) 1; "
                    + f"start(d,{bg}); "
                    + "avail=get(d,'NumScansAvailable'); "
                    + "cbs=get(d,'CallbackCount'); "
                    + "b=read(d,'all','OutputFormat',"
                      "'Matrix'); "
                    + "s=[avail cbs get(d,"
                      "'NumScansAvailable')];")
                cases += 1
                want_a = [[ref_sample(j, meas, i, rate)
                           for j, (_, meas)
                           in enumerate(chans)]
                          for i in range(n)]
                elements += n * n_in
                if not np.allclose(get(e, "a"), want_a,
                                   atol=1e-12):
                    mismatches += 1
                want_ts = [i / rate for i in range(n)]
                elements += n
                if not np.allclose(get(e, "ts").ravel(),
                                   want_ts, atol=1e-12):
                    mismatches += 1
                # background buffer: scans n..n+bg-1
                want_b = [[ref_sample(j, meas, n + i, rate)
                           for j, (_, meas)
                           in enumerate(chans)]
                          for i in range(bg)]
                elements += bg * n_in
                if not np.allclose(get(e, "b"), want_b,
                                   atol=1e-12):
                    mismatches += 1
                elements += 3
                if not np.allclose(get(e).ravel(),
                                   [bg, bg // count, 0]):
                    mismatches += 1
        print(f"fuzz693 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 300)
        self.assertGreaterEqual(elements, 3000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
