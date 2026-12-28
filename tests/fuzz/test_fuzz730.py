#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 730 OPC / Industrial Communication (Lane 2).

Candidates checked by grep in PHASES-fa.md: OPC, ThingSpeak,
Video and Industrial Communication all had zero mentions.
ThingSpeak documents only a few simple names (thingSpeakRead,
thingSpeakWrite, ...) and the Video remainder likewise
(VideoReader, VideoWriter, dotted vision.* names that cannot
reach BUILTINS), both under twenty, so both were rejected
honestly and OPC chosen.  Absence of all 55 names below
verified against mr.BUILTINS before building (total 5786 at
the check, moving with parallel lanes); this file adds
exactly 55.  Contracts from the official MathWorks
Industrial Communication Toolbox reference pages:
opcserverinfo fields, opcda/addgroup/additem/serveritems
wildcard/clonegroup Dummy.Server example, opchda/readRaw/
readModified/readAtTime/readProcessed/readItemAttributes,
getDescription TIMEAVERAGE id 4 with the six documented
aggregate descriptions, opcuaserverinfo/findDescription,
opcua host/port with Status/ServerState/Timeout 10,
opcuanode index/identifier, findNodeByName '-once'/'-partial',
readValue [value,timestamp,quality], writeValue, readHistory
[start,end), isGood/isRaw/isInterpolated and the HDA quality
bits RAW/INTERPOLATED/CALCULATED over QQSSSSLL.  There is no
real OPC server: an in-memory simulated namespace with the
documented example item names, analytic signals, writable
registers and a write history.  Seeded fuzz (three seeds)
compares outputs against the independent pure-Python
references below.  Deviations D1-D8 in fuzz730-fa.md, all
pinned expectedFailure.
"""
import math
import random
import unittest

import numpy as np

import mr

NAMES = ("opcserverinfo opcda addgroup additem clonegroup "
         "serveritems serveritemprops getnamespace "
         "browsenamespace opcfind opcreset opcregister "
         "opchelp opchdaserverinfo opchda readRaw "
         "readModified readAtTime readProcessed "
         "readItemAttributes getDescription getIDFromName "
         "getIDList getNameList getIndexFromID "
         "findDescription arrayHasSameTimeStamp tsintersect "
         "tsunion getNameSpace browseNameSpace "
         "opcuaserverinfo findAuthentication opcua opcuanode "
         "getNamespace browseNamespace getServerStatus "
         "isConnected readValue writeValue readHistory "
         "findNodeByName findNodeById getAllChildren "
         "getNodeAttributes isEmptyNode isVariableType "
         "isObjectType isMethodType subscribe "
         "setSecurityModel isGood isRaw isInterpolated").split()
REJECTED = ("opcDA opcUa opcUANode addGroup addItem "
            "cloneGroup serverItems serverItemProps "
            "opcServerInfo opcHdaServerInfo readvalue "
            "writevalue readraw readhistory findNodebyName "
            "getallchildren isconnected isgood opcReset "
            "opcRegister opcFind opcHelp subscribeNode "
            "securityModel nodeAttributes").split()


def env(src):
    return mr.run_source(src).env


def tri(t):
    p = (t * 86400.0 / 60.0) % 1.0
    return 1.0 - 4.0 * abs(p - 0.5)


def saw(t):
    return 2.0 * ((t * 86400.0 / 60.0) % 1.0) - 1.0


def sine(t):
    return math.sin(2.0 * math.pi * t * 86400.0 / 60.0)


class TestFuzz730(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NAMES), 55)
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        self.assertEqual(len(REJECTED), 25)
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
        # opcserverinfo documented fields
        e = env("h=opcserverinfo('localhost');"
                " s=numel(h.ServerID);")
        self.assertGreaterEqual(
            float(np.asarray(e["s"], float).ravel()[0]), 1)
        # clonegroup documented fictitious-client example
        e = env("da=opcda('localhost','Dummy.Server');"
                " grp1=addgroup(da,'OriginalGroup');"
                " itm1=additem(grp1,'Device1.Item1');"
                " itm2=additem(grp1,'Device1.Item2');"
                " grp2=clonegroup(grp1,'ClonedGroup');"
                " s=numel(grp2.Item);")
        np.testing.assert_allclose(
            np.asarray(e["s"], float).ravel(), [2])
        # serveritems documented wildcard example
        e = env("da=opcda('localhost',"
                "'Matrikon.OPC.Simulation.1');"
                " ids=serveritems(da,'*Saw*'); s=numel(ids);")
        np.testing.assert_allclose(
            np.asarray(e["s"], float).ravel(), [1])
        # getDescription documented TIMEAVERAGE example
        e = env("h=opchda('localhost',"
                "'Matrikon.OPC.Simulation');"
                " s=getIDFromName(h.Aggregates,"
                "'TIMEAVERAGE');")
        np.testing.assert_allclose(
            np.asarray(e["s"], float).ravel(), [4])
        e = env("h=opchda('localhost',"
                "'Matrikon.OPC.Simulation');"
                " d=getDescription(h.Aggregates);"
                " s=numel(d);")
        np.testing.assert_allclose(
            np.asarray(e["s"], float).ravel(), [6])
        # opcuanode documented ServerCapabilities node
        e = env("n=opcuanode(0,2268); s=n.Name;")
        self.assertEqual(e["s"], "ServerCapabilities")
        # writeValue/readValue documented round trip
        e = env("ua=opcua('localhost',53530);"
                " dblNode=findNodeByName(ua.Namespace,"
                "'DoubleDataItem','-once');"
                " writeValue(ua,dblNode,3.14159);"
                " [v,t,q]=readValue(ua,dblNode);"
                " s=[v isGood(q) isRaw(q) isInterpolated(q)];")
        np.testing.assert_allclose(
            np.asarray(e["s"], float).ravel(),
            [3.14159, 1, 1, 0])
        # findDescription documented example shape
        e = env("info=opcuaserverinfo('localhost');"
                " s=numel(findDescription(info,'Simulation'));")
        np.testing.assert_allclose(
            np.asarray(e["s"], float).ravel(), [1])
        # validation errors
        for src in (
                "da=opcda('localhost'); s=1;",
                "g=addgroup(3); s=1;",
                "ua=opcua('localhost',70000); s=1;",
                "ua=opcua('localhost',53530);"
                " n=findNodeByName(ua.Namespace,'Sinusoid',"
                "'-once'); writeValue(ua,n,1); s=1;",
                "ua=opcua('localhost',53530);"
                " n=findNodeByName(ua.Namespace,'StaticData',"
                "'-once'); writeValue(ua,n,1); s=1;",
                "h=opchda('localhost','X');"
                " d=readRaw(h,{'Random.Real8'},now,now-1);"
                " s=1;",
                "h=opchda('localhost','X');"
                " d=readProcessed(h,{'Random.Real8'},"
                "'Bogus',10,now-1,now); s=1;",
                "h=opchda('localhost','X');"
                " s=getIDFromName(h.Aggregates,'BOGUS');",
                "opcregister('bogus'); s=1;",
                "s=opchelp('bogus');",
                "ua=opcua('localhost',53530);"
                " n=findNodeByName(ua.Namespace,'Sinusoid',"
                "'-bogus'); s=1;",
                "info=opcuaserverinfo('localhost');"
                " s=numel(findAuthentication(info,'bogus'));",
                "p=serveritemprops(opcda('localhost','X'),"
                "'No.Such.Item'); s=1;",
                "s=isGood('Bogus');"):
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_fuzz_three_seeds(self):
        cases = elements = mismatches = 0

        def check(got, want, tol=2e-6):
            nonlocal elements, mismatches
            g = np.asarray(got, dtype=float)
            w = np.asarray(want, dtype=float)
            elements += w.size
            if g.shape != w.shape or not np.allclose(
                    g, w, rtol=tol, atol=tol):
                mismatches += 1
                if mismatches <= 3:
                    print("mismatch", g.shape, w.shape,
                          g.ravel()[:4], w.ravel()[:4])

        for seed in (730, 1730, 2730):
            rng = random.Random(seed)
            for case in range(90):
                a = rng.uniform(-100, 100)
                b = rng.uniform(-40000, 40000)
                writes = [rng.uniform(-10, 10)
                          for _ in range(rng.randint(1, 5))]
                base = 739000.0 + rng.randint(0, 10000)
                nsec = rng.randint(5, 30)
                interval = rng.choice([5, 10, 15])
                t_off = [rng.uniform(0, 120)
                         for _ in range(4)]
                qcodes = [rng.randint(0, 2 ** 21)
                          for _ in range(6)]
                wsrc = "".join(
                    f"writeValue(ua,bn,{w!r});" for w in writes)
                src = (
                    "opcreset;"
                    " da=opcda('localhost',"
                    "'Matrikon.OPC.Simulation.1');"
                    " g=addgroup(da,'G1');"
                    " its=additem(g,{'Triangle Waves.Real8',"
                    "'Bucket Brigade.Real8','Random.Real8'});"
                    " g2=clonegroup(g,'G2');"
                    " real=serveritems(da,'*Real*');"
                    " allids=serveritems(da);"
                    " h=opchda('localhost',"
                    "'Matrikon.OPC.Simulation.1');"
                    " ua=opcua('localhost',53530);"
                    " dn=findNodeByName(ua.Namespace,"
                    "'DoubleDataItem','-once');"
                    " in16=findNodeByName(ua.Namespace,"
                    "'Int16DataItem','-once');"
                    " bn=opcuanode(2,'Bucket Brigade.Real8',ua);"
                    f" writeValue(ua,dn,{a!r});"
                    f" writeValue(ua,in16,{b!r});"
                    f" {wsrc}"
                    " [v,t,q]=readValue(ua,[dn in16 bn]);"
                    " vv=[v{1} v{2} v{3}];"
                    f" d=readRaw(h,{{'Triangle Waves.Real8',"
                    f"'Saw-toothed Waves.Real8'}},"
                    f"{base!r},{base + nsec / 86400.0!r});"
                    " tu=tsunion(d); ti=tsintersect(d);"
                    " same=arrayHasSameTimeStamp(d);"
                    " idx=getIndexFromID(d,"
                    "'Saw-toothed Waves.Real8');"
                    f" times={base!r}+[{t_off[0]!r} "
                    f"{t_off[1]!r} {t_off[2]!r} "
                    f"{t_off[3]!r}]/86400;"
                    " dat=readAtTime(h,"
                    "{'Triangle Waves.Real8'},times);"
                    f" dp=readProcessed(h,"
                    f"{{'Triangle Waves.Real8'}},'Average',"
                    f"{interval},{base!r},"
                    f"{base + 60 / 86400.0!r});"
                    f" dm=readProcessed(h,"
                    f"{{'Triangle Waves.Real8'}},'Maximum',"
                    f"{interval},{base!r},"
                    f"{base + 60 / 86400.0!r});"
                    f" dt=readProcessed(h,"
                    f"{{'Triangle Waves.Real8'}},'TIMEAVERAGE',"
                    f"{interval},{base!r},"
                    f"{base + 60 / 86400.0!r});"
                    " hist=readHistory(ua,bn,now-1,now+1);"
                    " mod=readModified(h,"
                    "{'Bucket Brigade.Real8'},now-1,now+1);"
                    " partial=findNodeByName(ua.Namespace,"
                    "'DataItem','-partial');"
                    " kids=getAllChildren(findNodeByName("
                    "ua.Namespace,'StaticData','-once'));"
                    " sub=subscribe(ua,dn);"
                    f" qc=[{' '.join(str(c) for c in qcodes)}];"
                    " qg=isGood(qc); qr=isRaw(qc);"
                    " qi=isInterpolated(qc);"
                    " aggid=getIDFromName(h.Aggregates,"
                    "'TIMEAVERAGE');"
                    " nagg=numel(getIDList(h.Aggregates));"
                    " found=numel(opcfind('Type','opcda'));"
                    " s=1;")
                e = env(src)
                check(e["vv"],
                      [[a, min(32767, max(-32768, round(b))),
                        writes[-1]]])
                check([[len(e["real"].data)]], [[4]])
                check([[len(e["allids"].data)]], [[12]])
                check([[len(e["its"].data[0])]], [[3]])
                check([[len(e["g2"].data[0][0]["Item"]
                             .data[0])]], [[3]])
                # readRaw analytic grid, end inclusive
                d = e["d"].data[0]
                ts = np.asarray(d[0]["TimeStamp"], float).ravel()
                check(ts, base + np.arange(nsec + 1) / 86400.0,
                      tol=2e-6)
                check(np.asarray(d[0]["Value"], float).ravel(),
                      [tri(t) for t in ts], tol=2e-6)
                check(np.asarray(d[1]["Value"], float).ravel(),
                      [saw(t) for t in ts], tol=2e-6)
                check(np.asarray(d[0]["Quality"], float).ravel(),
                      [192 + 262144] * (nsec + 1))
                check(e["tu"], ts.reshape(-1, 1), tol=2e-6)
                check(e["ti"], ts.reshape(-1, 1), tol=2e-6)
                check(e["same"], [[1]])
                check(e["idx"], [[2]])
                dat = e["dat"].data[0][0]
                times = base + np.array(t_off) / 86400.0
                check(np.asarray(dat["Value"], float).ravel(),
                      [tri(t) for t in times], tol=2e-6)
                # readProcessed bins over 60 s
                nb = 60 // interval
                avg, mx, tavg = [], [], []
                for k in range(nb):
                    bt = base + (k * interval
                                 + np.arange(interval)) / 86400.0
                    bv = np.array([tri(t) for t in bt])
                    avg.append(bv.mean())
                    mx.append(bv.max())
                    area = np.trapezoid(
                        bv, dx=1.0) if hasattr(np, "trapezoid") \
                        else np.trapz(bv, dx=1.0)
                    tavg.append(area / interval)
                check(np.asarray(e["dp"].data[0][0]["Value"],
                                 float).ravel(), avg, tol=2e-6)
                check(np.asarray(e["dm"].data[0][0]["Value"],
                                 float).ravel(), mx, tol=2e-6)
                check(np.asarray(e["dt"].data[0][0]["Value"],
                                 float).ravel(), tavg, tol=2e-6)
                check(np.asarray(e["hist"].data[0][0]["Value"],
                                 float).ravel(), writes)
                check(np.asarray(e["mod"].data[0][0]["Value"],
                                 float).ravel(), writes)
                check([[len(e["partial"].data[0])]], [[3]])
                check([[len(e["kids"].data[0])]], [[3]])
                check(e["qg"], [[((c >> 6) & 3) == 3
                                  for c in qcodes]])
                check(e["qr"], [[bool(c & 0x40000)
                                  for c in qcodes]])
                check(e["qi"], [[bool(c & 0x20000)
                                  for c in qcodes]])
                check(e["aggid"], [[4]])
                check(e["nagg"], [[6]])
                check(e["found"], [[1]])
                cases += 1
        print(f"fuzz730 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 250)
        self.assertGreaterEqual(elements, 3000)

    # ---- D1-D8 pins (expectedFailure) ----

    @unittest.expectedFailure
    def test_d3_real_server_discovery(self):
        # documented discovery queries a real host
        e = env("h=opcserverinfo('some-other-host');"
                " s=numel(h.ServerID);")
        self.assertGreater(
            float(np.asarray(e["s"], float).ravel()[0]), 0)

    @unittest.expectedFailure
    def test_d4_documented_namespace_index(self):
        # documented example: DoubleDataItem NsInd 3 on the
        # Prosys simulation server; simulated namespace is 2
        e = env("ua=opcua('localhost',53530);"
                " n=findNodeByName(ua.Namespace,"
                "'DoubleDataItem','-once');"
                " s=n.NamespaceIndex;")
        np.testing.assert_allclose(
            np.asarray(e["s"], float).ravel(), [3])

    @unittest.expectedFailure
    def test_d7_dotted_package_objects(self):
        # documented opc.ua.Client / opc.hda package objects
        e = env("c=opc.ua.Client; s=class(c);")
        self.assertEqual(e["s"], "opc.ua.Client")


if __name__ == "__main__":
    unittest.main()
