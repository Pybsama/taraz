#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 697 Image Acquisition Toolbox compat.

D1-D8 of step 694 (fuzz694-fa.md) addressed in
ext_compat697.py: 41 overrides and 0 new names (candidate
names ispreviewing/imaqdisp/setverify had no documented
MathWorks contract and were verified absent from
mr.BUILTINS, 5493 names, before building), mr.py
untouched.  Witnesses are documented MathWorks contracts:
videoinput/imaqhwinfo/imaqfind/imaqreset/imaqregister/
start/stop/delete (device-connection page),
getdata/peekdata/getsnapshot/set/islogging/isrunning/
isvalid/wait/flushdata/obj2mfile/imaqmontage/trigger/
triggerconfig/triggerinfo (acquisition page), and
preview/closepreview/stoppreview/propinfo/
getselectedsource/imaqhelp (preview page).  No hardware
is faked: Transport is 'simulated-analytic' and only the
simulated DeviceID 1 is accepted.  One expectedFailure
pin per defect for the unverified remainder.  The
step-694 fuzz basket still reports mismatches=0; its
D2/D4/D5/D7 pins were removed because those contracts
now pass, D1/D3/D6/D8 stay.
"""
import random
import unittest

import numpy as np

import mr

OVERRIDES = ("imaqhwinfo imaqfind videoinput getsnapshot "
             "stoppreview closepreview triggerconfig "
             "triggerinfo imaqreset imaqmem getdata peekdata "
             "flushdata islogging isrunning getselectedsource "
             "imaqmontage imaqregister "
             "imageAcquisitionExplorer imaqhelp imaqcallback "
             "chunkDataInfo commands imaqsupport preview "
             "start stop trigger wait propinfo obj2mfile get "
             "set class isa isvalid isobject properties "
             "methods fieldnames delete").split()
NEW = []


def env(src):
    return mr.run_source(src).env


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


def ref_frame(roi, bands, k):
    x, y, w, h = roi
    img = np.zeros((h, w, bands))
    for r in range(h):
        for c in range(w):
            for b in range(bands):
                img[r, c, b] = (3 * (y + r + 1)
                                + 5 * (x + c + 1)
                                + 7 * b + 11 * k) % 256
    return img[:, :, 0] if bands == 1 else img


def ref_stack(roi, bands, ks):
    imgs = [ref_frame(roi, bands, k) for k in ks]
    axis = 2 if bands == 1 else 3
    return np.stack(imgs, axis=axis)


class TestCompat697(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(OVERRIDES), 41)
        self.assertEqual(len(NEW), 0)
        for n in OVERRIDES:
            self.assertIn(n, mr.BUILTINS, n)
        for n in ("ispreviewing", "imaqdisp", "setverify"):
            self.assertNotIn(n, mr.BUILTINS, n)

    def test_help_examples_run_twice(self):
        for _trial in (1, 2):
            for n in OVERRIDES:
                ex = [l for l in mr.BUILTIN_HELP[n].splitlines()
                      if l.startswith("مثال:")]
                self.assertEqual(len(ex), 1, n)
                e = env(ex[0][len("مثال:"):].strip())
                self.assertIn("s", e, n)

    # ----- D1: property sync, live get/set, protocol -----
    def test_d1_property_sync_and_protocol(self):
        e = env("v=videoinput('winvideo',1,'RGB24_8x6'); "
                "v.FramesPerTrigger=3; "
                "v.ReturnedColorSpace='grayscale'; "
                "a=getsnapshot(v); "
                "s=[size(a,1) size(a,2) ndims(a) "
                "get(v,'FramesAcquired') "
                "get(v,'FramesPerTrigger')];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [6, 8, 2, 1, 3])
        e = env("v=set(videoinput('winvideo'),"
                "'FramesPerTrigger',5,'Timeout',3); "
                "s=[get(v,'FramesPerTrigger') "
                "get(v,'Timeout') isa(v,'videoinput') "
                "isa(v,'handle') isobject(v) isvalid(v) "
                "strcmp(class(v),'videoinput') "
                "numel(properties(v))>0 "
                "numel(methods(v))>0 "
                "numel(fieldnames(v))>0 "
                "strcmp(get(v,'Transport'),"
                "'simulated-analytic')];")
        np.testing.assert_allclose(
            get(e).ravel(), [5, 3] + [1] * 9)
        with self.assertRaises(Exception):
            env("v=videoinput('winvideo'); "
                "v.FramesAcquired=9; s=1;")
        with self.assertRaises(Exception):
            env("v=videoinput('winvideo'); "
                "v.NoSuchProp=3; s=1;")
        # stale snapshot never reverts the registry (D1)
        e = env("v=videoinput('winvideo'); old=v; "
                "v.FramesPerTrigger=7; "
                "s=get(old,'FramesPerTrigger');")
        np.testing.assert_allclose(get(e).ravel(), [7])

    @unittest.expectedFailure
    def test_d1_pin_live_field_read(self):
        # Engine boundary: no field-read hook, so the direct
        # field is still a snapshot (get is live).
        e = env("v=videoinput('winvideo',1,'Mono8_8x6'); "
                "getsnapshot(v); s=v.FramesAcquired;")
        np.testing.assert_allclose(get(e).ravel(), [1])

    # ----- D2: preview/start/stop/trigger/wait dispatch --
    def test_d2_dispatch(self):
        e = env("v=videoinput('winvideo',1,'Mono8_8x6'); "
                "p=preview(v); q=stoppreview(v); "
                "preview(v); r=closepreview(v); "
                "s=[p q r];")
        np.testing.assert_allclose(get(e).ravel(), [1, 1, 1])
        e = env("v=videoinput('winvideo',1,'Mono8_8x6'); "
                "v.FramesPerTrigger=2; start(v); "
                "s=[isrunning(v) islogging(v) "
                "get(v,'FramesAvailable')]; wait(v); "
                "s=[s isrunning(v)]; f=getdata(v,2); "
                "s=[s size(f,3)];")
        np.testing.assert_allclose(
            get(e).ravel(), [1, 1, 2, 0, 2])
        e = env("v=videoinput('winvideo'); "
                "p=propinfo(v,'FramesPerTrigger'); "
                "code=obj2mfile(v,'vid.m'); "
                "s=[numel(p.Type)>0 numel(code)>0];")
        np.testing.assert_allclose(get(e).ravel(), [1, 1])
        # non-imaq meanings preserved (DAQ neighbour, 693)
        e = env("d=daq('ni'); d.Rate=4; "
                "addinput(d,'Dev1','ai0','Voltage'); "
                "start(d,8); s=get(d,'NumScansAvailable'); "
                "stop(d);")
        np.testing.assert_allclose(get(e).ravel(), [8])

    @unittest.expectedFailure
    def test_d2_pin_preview_handle(self):
        # preview returns a numeric flag, not a graphics
        # handle; the window itself is the boundary.
        e = env("v=videoinput('winvideo'); "
                "s=strcmp(class(preview(v)),'handle');")
        np.testing.assert_allclose(get(e).ravel(), [1])

    # ----- D3: honest simulated transport -----
    def test_d3_honest_simulation(self):
        e = env("info=imaqhwinfo(); "
                "d=imaqhwinfo('winvideo',1); "
                "s=[numel(info.InstalledAdaptors) "
                "strcmp(info.Transport,"
                "'simulated-analytic') "
                "strcmp(d.Transport,'simulated-analytic') "
                "numel(d.VideoInputConstructor)>0];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [6, 1, 1, 1])
        with self.assertRaises(Exception):
            env("v=videoinput('winvideo',2); s=1;")
        with self.assertRaises(Exception):
            env("v=videoinput('winvideo',1,'Bogus_8x6'); "
                "s=1;")

    @unittest.expectedFailure
    def test_d3_pin_system_hardware_list(self):
        # imaqhwinfo lists labelled simulated adaptors, not
        # system hardware; no hardware is faked.
        e = env("info=imaqhwinfo(); "
                "s=numel(info.InstalledAdaptors);")
        np.testing.assert_allclose(get(e).ravel(), [0])

    # ----- D4: struct/uint8/multi-output shapes -----
    def test_d4_output_shapes(self):
        e = env("v=videoinput('winvideo',1,'Mono8_8x6'); "
                "info=triggerinfo(v); "
                "s=[numel(info) "
                "strcmp(info(1).TriggerType,'immediate') "
                "strcmp(info(2).TriggerType,'manual')];")
        np.testing.assert_allclose(get(e).ravel(), [3, 1, 1])
        e = env("v=videoinput('winvideo',1,'Mono8_8x6'); "
                "objs=imaqfind('Type','videoinput'); "
                "[f,t,m]=getdata(v,3); "
                "s=[numel(objs)>=1 strcmp(class(f),'uint8') "
                "t' m(1).FrameNumber m(3).FrameNumber "
                "m(2).RelativeFrame];")
        np.testing.assert_allclose(
            get(e).ravel(), [1, 1, 0, 1, 2, 1, 3, 2])
        e = env("v=videoinput('winvideo',1,'Mono8_8x6'); "
                "f=getdata(v,4); mm=imaqmontage(f); "
                "s=[size(mm,1) size(mm,2) "
                "strcmp(class(mm),'uint8')];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [12, 16, 1])

    @unittest.expectedFailure
    def test_d4_pin_flushdata_no_output(self):
        # MATLAB flushdata returns nothing; the numeric
        # return stays for the engine, so this is pinned.
        with self.assertRaises(Exception):
            env("v=videoinput('winvideo',1,'Mono8_8x6'); "
                "s=flushdata(v);")

    # ----- D5: manual trigger waits, callbacks fire -----
    def test_d5_trigger_and_callbacks(self):
        with self.assertRaises(Exception):
            env("v=videoinput('winvideo',1,'Mono8_8x6'); "
                "triggerconfig(v,'manual'); getdata(v,2); "
                "s=1;")
        e = env("v=videoinput('winvideo',1,'Mono8_8x6'); "
                "triggerconfig(v,'manual'); "
                "v.FramesPerTrigger=4; "
                "v.FramesAcquiredFcnCount=2; "
                "v.StartFcn=@(src,evt) 1; "
                "v.TriggerFcn=@(src,evt) 1; "
                "v.FramesAcquiredFcn=@(src,evt) 1; "
                "start(v); "
                "s=[isrunning(v) islogging(v) "
                "get(v,'FramesAvailable')]; trigger(v); "
                "s=[s islogging(v) "
                "get(v,'FramesAvailable') "
                "get(v,'CallbackCount')]; "
                "f=getdata(v,4); "
                "s=[s size(f,3) isrunning(v)];")
        # callbacks: Start 1 + FramesAcquired 2 + Trigger 1
        np.testing.assert_allclose(
            get(e).ravel(), [1, 0, 0, 1, 4, 4, 4, 0])
        with self.assertRaises(Exception):
            env("v=videoinput('winvideo'); trigger(v); s=1;")

    @unittest.expectedFailure
    def test_d5_pin_hardware_trigger_event(self):
        # Hardware triggering has no event source here:
        # start alone produces no data (boundary).
        e = env("v=videoinput('winvideo',1,'Mono8_8x6'); "
                "triggerconfig(v,'hardware','ext','rising'); "
                "start(v); f=getdata(v,2); s=size(f,3);")
        np.testing.assert_allclose(get(e).ravel(), [2])

    # ----- D6: source properties, logging mode -----
    def test_d6_source_and_logging(self):
        e = env("v=videoinput('gige',1,'Mono8_8x6'); "
                "src=getselectedsource(v); "
                "src.Exposure=-4; src.Gain=12; "
                "s=[get(src,'Exposure') get(src,'Gain') "
                "strcmp(class(src),'videosource') "
                "numel(commands(v)) "
                "chunkDataInfo(v).Enabled];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [-4, 12, 1, 2, 0])
        e = env("v=set(videoinput('winvideo'),"
                "'LoggingMode','memory&disk',"
                "'DiskLogger','log.avi'); "
                "s=[strcmp(get(v,'LoggingMode'),"
                "'memory&disk') "
                "strcmp(get(v,'DiskLogger'),'log.avi')];")
        np.testing.assert_allclose(get(e).ravel(), [1, 1])
        with self.assertRaises(Exception):
            env("v=videoinput('winvideo'); "
                "src=getselectedsource(v); "
                "src.NoSuchProp=1; s=1;")

    @unittest.expectedFailure
    def test_d6_pin_dotted_videodevice(self):
        e = env("s=imaq.VideoDevice('winvideo'); s=1;")
        np.testing.assert_allclose(get(e).ravel(), [1])

    # ----- D7: memory limit, grab interval, ROI -----
    def test_d7_memory_interval_roi(self):
        try:
            with self.assertRaises(Exception):
                env("imaqmem(10); "
                    "v=videoinput('winvideo',1,"
                    "'RGB24_640x480'); peekdata(v,5); s=1;")
        finally:
            env("imaqmem(536870912); s=1;")
        e = env("imaqreset(); "
                "v=videoinput('winvideo',1,'Mono8_8x6'); "
                "peekdata(v,2); m=imaqmem(); "
                "s=[m.FrameMemoryUsed m.MemoryLoad>0 "
                "imaqmem('FrameMemoryUsed')]; flushdata(v);")
        np.testing.assert_allclose(get(e).ravel(),
                                   [96, 1, 96])
        # FrameGrabInterval steps the frame index by 3:
        # snapshot frames 0 then 3, pixel (1,1)=8+11k
        e = env("v=videoinput('winvideo',1,'Mono8_8x6'); "
                "v.FrameGrabInterval=3; a=getsnapshot(v); "
                "b=getsnapshot(v); s=[a(1,1) b(1,1)];")
        np.testing.assert_allclose(get(e).ravel(), [8, 41])
        with self.assertRaises(Exception):
            env("v=videoinput('winvideo',1,'RGB24_8x6'); "
                "v.ROIPosition=[7 0 4 3]; s=1;")

    @unittest.expectedFailure
    def test_d7_pin_wall_clock_wait(self):
        # Production is synchronous/deterministic, not a
        # wall-clock thread: wait on a pending manual
        # trigger raises instead of blocking.
        e = env("v=videoinput('winvideo',1,'Mono8_8x6'); "
                "triggerconfig(v,'manual'); start(v); "
                "wait(v); s=1;")
        np.testing.assert_allclose(get(e).ravel(), [1])

    # ----- D8: delete tombstones, imaqreset -----
    def test_d8_delete_and_reset(self):
        e = env("v=videoinput('winvideo'); delete(v); "
                "s=isvalid(v);")
        np.testing.assert_allclose(get(e).ravel(), [0])
        with self.assertRaises(Exception):
            env("v=videoinput('winvideo',1,'Mono8_8x6'); "
                "delete(v); f=getdata(v,1); s=1;")
        e = env("v=videoinput('gige'); n=imaqreset(); "
                "s=[n>=1 isvalid(v)];")
        np.testing.assert_allclose(get(e).ravel(), [1, 0])

    @unittest.expectedFailure
    def test_d8_pin_dotted_method(self):
        # Engine boundary: dotted method names do not reach
        # BUILTINS (v.getsnapshot).
        e = env("v=videoinput('winvideo',1,'Mono8_8x6'); "
                "img=v.getsnapshot(); s=size(img,1);")
        np.testing.assert_allclose(get(e).ravel(), [6])

    # ----- fuzz vs independent analytic reference -----
    def test_fuzz_three_seeds(self):
        cases = elements = mismatches = 0
        for seed in (697, 1697, 2697):
            rng = random.Random(seed)
            for case in range(120):
                adaptor = rng.choice(
                    ["winvideo", "linuxvideo", "gige",
                     "gentl", "dcam", "macvideo"])
                mono = rng.random() < 0.5
                w = rng.randint(4, 16)
                h = rng.randint(3, 12)
                fmt = (f"Mono8_{w}x{h}" if mono
                       else f"RGB24_{w}x{h}")
                bands = 1 if mono else 3
                roi_w = rng.randint(1, w)
                roi_h = rng.randint(1, h)
                roi = [rng.randint(0, w - roi_w),
                       rng.randint(0, h - roi_h),
                       roi_w, roi_h]
                fpt = rng.randint(1, 5)
                rep = rng.randint(0, 1)
                interval = rng.randint(1, 3)
                count = rng.choice([1, 2, 3])
                manual = rng.random() < 0.5
                m = rng.randint(1, 3)
                total = fpt * (rep + 1)
                head = (
                    f"v=videoinput('{adaptor}',1,'{fmt}'); "
                    f"v.ROIPosition=[{roi[0]} {roi[1]} "
                    f"{roi[2]} {roi[3]}]; "
                    f"v.FramesPerTrigger={fpt}; "
                    f"v.TriggerRepeat={rep}; "
                    f"v.FrameGrabInterval={interval}; "
                    f"v.FramesAcquiredFcnCount={count}; "
                    "v.FramesAcquiredFcn=@(src,evt) 1; ")
                if manual:
                    body = ("triggerconfig(v,'manual'); "
                            "start(v); trigger(v); "
                            f"[f,t,md]=getdata(v,{fpt}); ")
                    if rep:
                        body += ("trigger(v); "
                                 f"[g,t2,md2]=getdata(v,{fpt}); ")
                    else:
                        body += "g=f; t2=t; md2=md; "
                    body += ("q=flushdata(v); "
                             "b=getsnapshot(v); "
                             "s=[q get(v,'CallbackCount')];")
                else:
                    body = ("start(v); "
                            f"[f,t,md]=getdata(v,{total}); "
                            "g=f; t2=t; md2=md; "
                            f"p=peekdata(v,{m}); "
                            "q=flushdata(v); "
                            "b=getsnapshot(v); "
                            "s=[q get(v,'CallbackCount')];")
                e = env(head + body)
                cases += 1
                ks = [i * interval for i in range(total)]
                # relative times restart at each trigger batch
                want_t = [float((i % fpt) * interval)
                          for i in range(total)]
                want_cb = (rep + 1) * (fpt // count)
                snap_k = total * interval
                if manual:
                    checks = [
                        (get(e, "f"),
                         ref_stack(roi, bands, ks[:fpt])),
                        (get(e, "t").ravel(),
                         np.array(want_t[:fpt])),
                    ]
                    if rep:
                        checks += [
                            (get(e, "g"),
                             ref_stack(roi, bands,
                                       ks[fpt:])),
                            (get(e, "t2").ravel(),
                             np.array(want_t[fpt:])),
                        ]
                    want_q = 0
                else:
                    checks = [
                        (get(e, "f"),
                         ref_stack(roi, bands, ks)),
                        (get(e, "t").ravel(),
                         np.array(want_t)),
                        (get(e, "p"),
                         ref_stack(
                             roi, bands,
                             [snap_k + i * interval
                              for i in range(m)])),
                    ]
                    want_q = m
                    want_cb += m // count
                    snap_k += m * interval
                checks.append(
                    (get(e, "b"),
                     ref_frame(roi, bands, snap_k)))
                for got, want in checks:
                    elements += want.size
                    if got.shape != want.shape or \
                            not np.allclose(got, want):
                        mismatches += 1
                elements += 2
                if not np.allclose(get(e).ravel(),
                                   [want_q, want_cb]):
                    mismatches += 1
        print(f"fuzz697 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 300)
        self.assertGreaterEqual(elements, 3000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
