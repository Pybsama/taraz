#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 690 Data Acquisition Toolbox core (Lane 2).

"Data Acquisition" appears zero times in PHASES-fa.md
(Instrument Control was step 686).  Builtins 5425 at lane
start; absence of all 24 names verified against mr.BUILTINS
before building; this file adds exactly 24.  Contracts from
official MathWorks pages: daq(vendor) creates a
DataAcquisition, default Rate 1000 scans/s, read(d) one scan,
read(d,n) n scans, read(d,seconds(1)) timetable of height =
scans and width = channels; addinput/addoutput add channels,
readwrite writes and reads simultaneously, preload queues
output, daqlist/daqvendorlist/daqreset/addtrigger/addclock/
addbidirectional/removechannel as documented; legacy
session names (inputSingleScan, outputSingleScan,
queueOutputData, startBackground, getscandata,
addAnalogInputChannel...) documented but superseded since
R2020a.  Core: state registry, vendor/channel/measurement
validation, deterministic analytic signal instead of
hardware (input channel j, scan i, t=i/Rate: analog
sin(2*pi*(j+1)*t), digital square wave, counter i*(j+1),
temperature 25+5sin), readwrite loopback, preload queue,
scan counter.  Seeded fuzz (three seeds) against an
independent pure-Python analytic reference plus planted
loopback truth.  Nineteen undocumented names rejected.
Deviations D1-D8 in fuzz690-fa.md, D1-D7 pinned
expectedFailure.  Step 693 closed the D2 (read
 dispatch) and D7 (range validation) pins and made
daqlist/daqvendorlist tables (D4), so those two pins
were removed and the documented example uses height;
D1/D3/D4/D5/D6 pins stay.
"""
import math
import random
import unittest

import numpy as np

import mr

NAMES = ("daq daqlist daqvendorlist daqreset daqchannellist "
         "addinput addoutput addbidirectional addtrigger "
         "addclock removechannel readwrite preload "
         "getscandata inputSingleScan outputSingleScan "
         "queueOutputData startBackground trigger "
         "addAnalogInputChannel addAnalogOutputChannel "
         "addDigitalChannel addCounterInputChannel "
         "addAudioInputChannel").split()
REJECTED = ("DAQ Daq daqList daqVendorList daqReset "
            "addBidirectional addTrigger "
            "addClock removeChannel readWrite preLoad "
            "getScanData inputSinglescan outputSinglescan "
            "queueoutputdata startbackground createSession "
            "getDevices daqread").split()


def env(src):
    return mr.run_source(src).env


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


# ---- independent analytic reference ----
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


class TestFuzz690(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NAMES), 24)
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        self.assertEqual(len(REJECTED), 19)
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
        # default Rate 1000; vendor list; device list
        # step 693 (D4): daqlist/daqvendorlist are tables
        # now, so height replaces numel here
        e = env("d=daq('ni'); s=[d.Rate "
                "height(daqvendorlist()) height(daqlist()) "
                "height(daqlist('mcc'))];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [1000, 3, 3, 1])
        # one scan / n scans shape = scans x channels
        e = env("d=daq('ni'); addinput(d,'Dev1','ai0',"
                "'Voltage'); addinput(d,'Dev1','ai1',"
                "'Voltage'); a=inputSingleScan(d); "
                "b=getscandata(d,5); "
                "s=[size(a,1) size(a,2) size(b,1) size(b,2)];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [1, 2, 5, 2])
        # Rate set on struct syncs: rate 4, ai0 = sin(2 pi t)
        e = env("d=daq('ni'); d.Rate=4; "
                "addinput(d,'Dev1','ai0','Voltage'); "
                "r=getscandata(d,4); s=r';")
        np.testing.assert_allclose(get(e).ravel(),
                                   [0, 1, 0, -1], atol=1e-12)
        # readwrite loopback; preload queue grows
        e = env("d=daq('ni'); addinput(d,'Dev1','ai0',"
                "'Voltage'); addoutput(d,'Dev1','ao0',"
                "'Voltage'); r=readwrite(d,[1;2;3]); "
                "q=preload(d,[4;5]); s=[r' q];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [1, 2, 3, 2])
        # removechannel shrinks; trigger/clock register
        e = env("d=daq('ni'); addinput(d,'Dev1','ai0',"
                "'Voltage'); addinput(d,'Dev1','ai1',"
                "'Voltage'); w=removechannel(d,1); "
                "t=addtrigger(d,'Digital','StartTrigger',"
                "'Dev1/PFI0','External'); "
                "c=addclock(d,'Digital','ScanClock',"
                "'Dev1/PFI1','External'); "
                "s=[w.NumChannels t c];")
        np.testing.assert_allclose(get(e).ravel(), [1, 1, 1])
        # validation errors
        for src in ("d=daq('bogus');",
                    "d=daq('ni'); addinput(d,'Dev1','ao0',"
                    "'Voltage');",
                    "d=daq('ni'); addinput(d,'Dev1','ai0',"
                    "'Bogus');",
                    "d=daq('ni'); addinput(d,'Dev1','zz9',"
                    "'Voltage');",
                    "d=daq('ni'); addoutput(d,'Dev1',"
                    "'port0/line0','Digital'); "
                    "outputSingleScan(d,2);"):
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_fuzz_three_seeds(self):
        cases = elements = mismatches = 0
        meas_pool = [("ai", "Voltage"), ("ai", "Current"),
                     ("ai", "Thermocouple"),
                     ("port", "Digital"), ("ctr", "Counter")]
        for seed in (690, 1690, 2690):
            rng = random.Random(seed)
            for case in range(120):
                vendor = rng.choice(["ni", "mcc", "digilent"])
                rate = rng.choice([4, 10, 100, 1000])
                n_in = rng.randint(1, 4)
                chans = []
                used = set()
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
                n_out = rng.randint(1, 3)
                rows = rng.randint(1, 6)
                out = [[rng.randint(-50, 50) / 10
                        for _ in range(n_out)]
                       for _ in range(rows)]
                adds = "".join(
                    f"addinput(d,'Dev1','{cid}','{meas}'); "
                    for cid, meas in chans)
                adds += "".join(
                    f"addoutput(d,'Dev1','ao{k}','Voltage'); "
                    for k in range(n_out))
                out_txt = ";".join(
                    " ".join(repr(v) for v in r) for r in out)
                e = env(
                    f"d=daq('{vendor}'); d.Rate={rate}; "
                    + adds
                    + f"a=getscandata(d,{n}); "
                    + f"rw=readwrite(d,[{out_txt}]); "
                    + f"b=inputSingleScan(d); "
                    + "s=[d.Rate];")
                cases += 1
                # analytic acquisition, scans 0..n-1
                want_a = [[ref_sample(j, meas, i, rate)
                           for j, (_, meas)
                           in enumerate(chans)]
                          for i in range(n)]
                elements += n * n_in
                if not np.allclose(get(e, "a"), want_a,
                                   atol=1e-12):
                    mismatches += 1
                # readwrite loopback, input j reads output j
                want_rw = [[out[i][j % n_out]
                            for j in range(n_in)]
                           for i in range(rows)]
                elements += rows * n_in
                if not np.allclose(get(e, "rw"), want_rw,
                                   atol=1e-12):
                    mismatches += 1
                # single scan continues the scan counter
                i0 = n + rows
                want_b = [ref_sample(j, meas, i0, rate)
                          for j, (_, meas)
                          in enumerate(chans)]
                elements += n_in
                if not np.allclose(get(e, "b").ravel(), want_b,
                                   atol=1e-12):
                    mismatches += 1
                elements += 1
                if get(e).ravel()[0] != rate:
                    mismatches += 1
        print(f"fuzz690 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 300)
        self.assertGreaterEqual(elements, 3000)

    # ---- D1-D7 pins (documented ideal, currently failing) ----
    @unittest.expectedFailure
    def test_d1_handle_live_props(self):
        e = env("d=daq('ni'); addinput(d,'Dev1','ai0',"
                "'Voltage'); getscandata(d,7); "
                "s=d.NumScansAcquired;")
        np.testing.assert_allclose(get(e).ravel(), [7])


    @unittest.expectedFailure
    def test_d3_real_hardware_list(self):
        # daqlist lists system hardware, not a simulated Dev1
        e = env("s=numel(daqlist());")
        np.testing.assert_allclose(get(e).ravel(), [0])

    @unittest.expectedFailure
    def test_d4_timetable_output(self):
        # read returns a timetable with Time + channel vars
        e = env("d=daq('ni'); addinput(d,'Dev1','ai0',"
                "'Voltage'); r=getscandata(d,3); "
                "s=r.Dev1_ai0(1);")
        np.testing.assert_allclose(get(e).ravel(), [0])

    @unittest.expectedFailure
    def test_d5_background_callback(self):
        e = env("d=daq('ni'); addinput(d,'Dev1','ai0',"
                "'Voltage'); startBackground(d); "
                "s=d.NumScansAvailable;")
        np.testing.assert_allclose(get(e).ravel(), [1000])

    @unittest.expectedFailure
    def test_d6_dotted_create_session(self):
        e = env("s=daq.createSession('ni'); s=1;")
        np.testing.assert_allclose(get(e).ravel(), [1])



if __name__ == "__main__":
    unittest.main()
