#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 817 Datafeed Toolbox compat (Lane 1).

D1-D8 from fuzz814-fa.md, half-closed honestly in
ext_compat817.py: 8 new documented MathWorks plain
names (from the seventeen unbuilt documented names
catalogued in step 814; absence of all seventeen
verified against mr.BUILTINS before building)
bloombergEMSX, haverdirect, wds, datascopeSelect,
quandl, history, realtime, createOrder, plus 8
overrides of the step-814 names; this file adds exactly
8 names.  Nine documented names stay in the labelled
remainder, unbuilt: emsx, xtrader, bpipe, blpsrv,
createInstrument, createNotifier, startUp, currencies,
databases.  The step-814 fuzz basket is preserved
exactly and only real measurable behaviour and honest
fields were added.  No success is faked:
Connected/Fetched/Ordered/Created/Subscribed are
always 0, no provider is contacted, no data is fetched
and no order is placed.  The setters really store in
this process's compat registry (Stored 1) and the
readers read it (HasCompatConn, NumCompatSettings,
TotalNumConnections).  Passwords, keys and credentials
never appear in output fields and are never stored in
the compat registry; only their lengths and checksums
are measured, and the compat key for fredrs,
bloombergHypermedia and quandl is the checksum, not
the secret value.
D1 half: Message plus real label/user/path texts,
on-disk existence and secret lengths; single outputs
stay registry structs (pinned).  D2 half: real Label
text and compat store; no Desktop connection (pinned).
D3 half: Message, CredentialLength and checksum-keyed
compat store, credential text absent from output;
nothing fetched (pinned).  D4 half: Message,
ApiKeyLength and checksum-keyed compat store, key text
absent from output; nothing fetched (pinned).  D5
half: real Path text and on-disk existence plus compat
store; no local database opened (pinned).  D6 half:
real User text and SecretLength plus compat store,
password absent; no cloud connection (pinned).  D7
half: real Label text, compat store and a really
stored order intent; no order placed (pinned).  D8
half: eight plain documented names built and
storing/reading the compat registry, nine documented
names still absent; nothing connected, fetched or
ordered (pinned).
Labelled guesses are in the ext_compat817.py docstring.
"""
import random
import unittest

import numpy as np

import mr

NEW = ("bloombergEMSX haverdirect wds "
       "datascopeSelect quandl history realtime "
       "createOrder").split()
OVERRIDES = ("bloomberg blp bloombergHypermedia "
             "fredrs haver haverview datastreamws "
             "cqg").split()
REMAINING = ("emsx xtrader bpipe blpsrv "
             "createInstrument createNotifier startUp "
             "currencies databases").split()
REJECTED = ("bloombergEMSXs haverdirects wdss "
            "datascopeSelects quandls historys "
            "realtimes createOrders BloombergEMSX "
            "HaverDirect Quandl CreateOrder").split()


def env(src):
    return mr.run_source(src).env


def val(e, k="s"):
    return np.asarray(e[k], dtype=float).ravel()


def csum(s):
    return sum(ord(c) for c in s)


def string_values(struct):
    return [v for v in struct.data[0][0].values()
            if isinstance(v, str)]


class TestCompat817(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NEW), 8)
        self.assertEqual(len(OVERRIDES), 8)
        for n in NEW + OVERRIDES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        self.assertEqual(len(REJECTED), 12)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS)

    def test_help_examples_run(self):
        for n in NEW:
            ex = [l for l in mr.BUILTIN_HELP[n].splitlines()
                  if l.startswith("مثال:")]
            self.assertEqual(len(ex), 1, n)
            e = env(ex[0][len("مثال:"):].strip())
            self.assertIn("s", e, n)

    def test_d1_message_and_texts(self):
        e = env(
            "a=bloomberg('conn817d1',8194);"
            " c=bloombergHypermedia('cred817d1');"
            " s=[length(a.Message)>0 a.Connected"
            " length(a.Label) a.HasCompatConn"
            " a.NumCompatSettings"
            " a.TotalNumConnections"
            " length(c.Message)>0 c.Fetched"
            " c.CredentialLength c.HasCompatConn"
            " c.NumCompatSettings"
            " c.TotalNumConnections];")
        np.testing.assert_allclose(
            val(e), [1, 0, 9, 1, 1, 2,
                     1, 0, 9, 1, 1, 2],
            rtol=1e-12, atol=1e-12)
        self.assertNotIn("Label", e["c"].fields)
        self.assertNotIn("cred817d1",
                         string_values(e["c"]))

    def test_d2_bloomberg_desktop_fields(self):
        e = env(
            "a=bloomberg('conn817d2',8194);"
            " b=blp('conn817d2',8194);"
            " s=[a.ProviderCode a.Port a.Connected"
            " length(a.Label) a.NumCompatSettings"
            " a.TotalNumConnections b.ProviderCode"
            " b.Connected length(b.Label)"
            " b.NumConnections b.NumCompatSettings"
            " b.TotalNumConnections];")
        np.testing.assert_allclose(
            val(e), [1, 8194, 0, 9, 1, 2,
                     2, 0, 9, 2, 2, 4],
            rtol=1e-12, atol=1e-12)

    def test_d3_hypermedia_fields(self):
        e = env(
            "c=bloombergHypermedia('cred817d3');"
            " s=[c.ProviderCode c.NumArgs c.Fetched"
            " c.Connected c.CredentialLength"
            " c.HasCompatConn c.NumCompatSettings"
            " c.TotalNumConnections"
            " length(c.Message)>0];")
        np.testing.assert_allclose(
            val(e), [3, 1, 0, 0, 9, 1, 1, 2, 1],
            rtol=1e-12, atol=1e-12)
        self.assertNotIn("cred817d3",
                         string_values(e["c"]))

    def test_d4_fred_fields(self):
        e = env(
            "d=fredrs('key817d4');"
            " s=[d.ProviderCode d.NumArgs d.Fetched"
            " d.Connected d.ApiKeyLength"
            " d.HasCompatConn d.NumCompatSettings"
            " d.TotalNumConnections"
            " length(d.Message)>0];")
        np.testing.assert_allclose(
            val(e), [4, 1, 0, 0, 8, 1, 1, 2, 1],
            rtol=1e-12, atol=1e-12)
        self.assertNotIn("key817d4",
                         string_values(e["d"]))

    def test_d5_haver_local_fields(self):
        e = env(
            "f=haver('data817/conn817d5');"
            " s=[f.ProviderCode f.LabelLength"
            " f.LeafLength f.PathDepth f.Connected"
            " length(f.Path) f.PathExists"
            " f.HasCompatConn f.NumCompatSettings"
            " f.TotalNumConnections];")
        np.testing.assert_allclose(
            val(e), [5, 17, 9, 1, 0, 17, 0, 1, 1, 2],
            rtol=1e-12, atol=1e-12)

    def test_d6_cloud_fields(self):
        e = env(
            "g=haverview('conn817d6','pw817d6x');"
            " h=datastreamws('conn817d6','pw817d6x');"
            " s=[g.ProviderCode g.Connected"
            " length(g.User) g.SecretLength"
            " g.NumCompatSettings"
            " g.TotalNumConnections h.ProviderCode"
            " h.Connected length(h.User)"
            " h.SecretLength h.NumConnections"
            " h.NumCompatSettings"
            " h.TotalNumConnections];")
        np.testing.assert_allclose(
            val(e), [6, 0, 9, 8, 1, 2,
                     7, 0, 9, 8, 2, 2, 4],
            rtol=1e-12, atol=1e-12)
        self.assertNotIn("pw817d6x",
                         string_values(e["g"]))
        self.assertNotIn("pw817d6x",
                         string_values(e["h"]))

    def test_d7_cqg_order_fields(self):
        e = env(
            "i=cqg('conn817d7',1234);"
            " o=createOrder('conn817d7','sec817');"
            " s=[i.ProviderCode i.Port i.Ordered"
            " i.Connected length(i.Label)"
            " i.NumCompatSettings"
            " i.TotalNumConnections o.Stored"
            " o.Ordered o.Created o.Connected"
            " o.Fetched length(o.Security)"
            " o.NumCompatSettings];")
        np.testing.assert_allclose(
            val(e), [8, 1234, 0, 0, 9, 1, 2,
                     1, 0, 0, 0, 0, 6, 2],
            rtol=1e-12, atol=1e-12)

    def test_d8_plain_names_work(self):
        self.assertEqual(len(REMAINING), 9)
        for n in REMAINING:
            self.assertNotIn(n, mr.BUILTINS)
        e = env(
            "a=bloombergEMSX('conn817d8',8194);"
            " b=haverdirect('data817/conn817d8');"
            " c=wds('conn817d8','pw817');"
            " d=datascopeSelect('conn817d8','pw817');"
            " q=quandl('key817d8');"
            " h=history('conn817d8','sec817');"
            " r=realtime('conn817d8','sec817');"
            " o=createOrder('conn817d8','sec817');"
            " s=[a.Stored a.NumCompatSettings"
            " a.Connected a.Port length(a.Label)"
            " b.Stored b.NumCompatSettings"
            " b.Connected length(b.Path) b.PathExists"
            " c.Stored c.NumCompatSettings"
            " c.Connected length(c.User)"
            " c.SecretLength d.Stored"
            " d.NumCompatSettings d.Connected"
            " q.Stored q.NumCompatSettings q.Fetched"
            " q.ApiKeyLength h.HasCompatConn"
            " h.NumCompatSettings h.Fetched"
            " length(h.Security) r.HasCompatConn"
            " r.NumCompatSettings r.Fetched"
            " r.Subscribed o.Stored"
            " o.NumCompatSettings o.Ordered"
            " o.Created];")
        np.testing.assert_allclose(
            val(e),
            [1, 1, 0, 8194, 9, 1, 2, 0, 17, 0,
             1, 3, 0, 9, 5, 1, 4, 0,
             1, 1, 0, 8, 1, 4, 0, 6,
             1, 4, 0, 0, 1, 5, 0, 0],
            rtol=1e-12, atol=1e-12)
        self.assertNotIn("key817d8",
                         string_values(e["q"]))
        self.assertNotIn("pw817", string_values(e["c"]))

    def test_documented_errors(self):
        for src in (
                "h=bloombergEMSX('a817',0);"
                " s=h.Stored;",
                "h=bloombergEMSX('a817',65536);"
                " s=h.Stored;",
                "h=bloombergEMSX(42); s=h.Stored;",
                "h=haverdirect(); s=h.Stored;",
                "h=haverdirect(42); s=h.Stored;",
                "h=wds('u817'); s=h.Stored;",
                "h=wds('u817',''); s=h.Stored;",
                "h=datascopeSelect('','p817');"
                " s=h.Stored;",
                "h=quandl(); s=h.Stored;",
                "h=quandl(42); s=h.Stored;",
                "h=history('conn817'); s=h.Fetched;",
                "h=history('conn817',42); s=h.Fetched;",
                "h=realtime(42,'sec817'); s=h.Fetched;",
                "h=createOrder('conn817','');"
                " s=h.Ordered;",
                "h=bloomberg('c817',0); s=h.Stored;",
                "h=haverview('u817'); s=h.Stored;"):
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_fuzz_three_seeds(self):
        cases = elements = mismatches = 0

        def check(got, want, tol=1e-9):
            nonlocal elements, mismatches
            g = np.asarray(got, dtype=float).ravel()
            w = np.asarray(want, dtype=float).ravel()
            elements += w.size
            if g.shape != w.shape or not np.allclose(
                    g, w, rtol=tol, atol=1e-10):
                mismatches += 1
                if mismatches <= 3:
                    print("mismatch", g, w)

        for seed in (817, 1817, 2817):
            rng = random.Random(seed)
            for case in range(60):
                word = "w" + "".join(
                    rng.choice("abcXYZ09")
                    for _ in range(rng.randint(1, 8)))
                label = f"conn{seed}_{case}_{word}"
                cred = f"cred{seed}_{case}_{word}"
                key = f"key{seed}_{case}_{word}"
                pw = "pw" + word
                sec = "sec" + word
                port1 = rng.randint(1, 65535)
                port2 = rng.randint(1, 65535)
                prefix = rng.choice(
                    ["", "data817/", "a/b817/"])
                hpath = prefix + label
                ln = len(label)
                depth = hpath.count("/")
                # independent closed-form reference;
                # fresh label per case: the original
                # registry counts connections for the
                # label 1..6 (hypermedia/fredrs use
                # their own credential/key leaves, 1
                # each) and the compat registry counts
                # settings for the label 1..6 across
                # the overrides, then 7..10 across the
                # new connection names, history and
                # realtime read 10 and createOrder
                # stores the eleventh; quandl is
                # checksum-keyed on its own, 1
                want = [
                    # bloomberg override
                    1, 2, ln, ln, 0, ln, port1,
                    csum("bloomberg") + csum(label)
                    + port1, 1, 1, 1, 0, 0, 0, 1,
                    ln, 1, 1, 2, 1,
                    # blp override
                    2, 2, ln, ln, 0, ln, port1,
                    csum("blp") + csum(label) + port1,
                    1, 2, 1, 0, 0, 0, 1,
                    ln, 1, 2, 4, 1,
                    # bloombergHypermedia override
                    3, 1, len(cred), len(cred), 0,
                    len(cred), 0,
                    csum("bloombergHypermedia")
                    + csum(cred), 1, 1, 1, 0, 0, 0, 1,
                    len(cred), 1, 1, 2, 1,
                    # fredrs override
                    4, 1, len(key), len(key), 0,
                    len(key), 0,
                    csum("fredrs") + csum(key),
                    1, 1, 1, 0, 0, 0, 1,
                    len(key), 1, 1, 2, 1,
                    # haver override
                    5, 1, len(hpath), ln, depth,
                    len(hpath), 0,
                    csum("haver") + csum(hpath),
                    1, 3, 1, 0, 0, 0, 1,
                    len(hpath), 0, 1, 3, 6, 1,
                    # haverview override
                    6, 2, ln, ln, 0, ln + len(pw), 0,
                    csum("haverview") + csum(label)
                    + csum(pw), 1, 4, 1, 0, 0, 0, 1,
                    ln, len(pw), 1, 4, 8, 1,
                    # datastreamws override
                    7, 2, ln, ln, 0, ln + len(pw), 0,
                    csum("datastreamws") + csum(label)
                    + csum(pw), 1, 5, 1, 0, 0, 0, 1,
                    ln, len(pw), 1, 5, 10, 1,
                    # cqg override
                    8, 2, ln, ln, 0, ln, port2,
                    csum("cqg") + csum(label) + port2,
                    1, 6, 1, 0, 0, 0, 1,
                    ln, 1, 6, 12, 1,
                    # bloombergEMSX (new)
                    2, ln, ln, 0, ln, port1,
                    csum("bloombergEMSX") + csum(label)
                    + port1, 1, 1, 7, 0, 0, 0, 1, 1, ln,
                    # haverdirect (new)
                    1, len(hpath), ln, depth, len(hpath),
                    0, csum("haverdirect") + csum(hpath),
                    1, 1, 8, 0, 0, 0, 1, 1,
                    len(hpath), 0,
                    # wds (new)
                    2, ln, ln, 0, ln + len(pw), 0,
                    csum("wds") + csum(label) + csum(pw),
                    1, 1, 9, 0, 0, 0, 1, 1, ln, len(pw),
                    # datascopeSelect (new)
                    2, ln, ln, 0, ln + len(pw), 0,
                    csum("datascopeSelect")
                    + csum(label) + csum(pw),
                    1, 1, 10, 0, 0, 0, 1, 1, ln, len(pw),
                    # quandl (new)
                    1, len(key), len(key), 0, len(key),
                    0, csum("quandl") + csum(key),
                    1, 1, 1, 0, 0, 0, 1, 1, len(key),
                    # history (new)
                    2, ln, len(sec),
                    csum("history" + label + sec),
                    1, 10, 0, 0, 0, 1, len(sec), 1,
                    # realtime (new)
                    2, ln, len(sec),
                    csum("realtime" + label + sec),
                    1, 10, 0, 0, 0, 0, 1, len(sec), 1,
                    # createOrder (new)
                    2, ln, len(sec),
                    csum("createOrder" + label + sec),
                    1, 1, 11, 0, 0, 0, 0, 1, len(sec), 1,
                ]
                src_code = (
                    f"a=bloomberg('{label}',{port1});"
                    f" b=blp('{label}',{port1});"
                    f" c=bloombergHypermedia('{cred}');"
                    f" d=fredrs('{key}');"
                    f" e=haver('{hpath}');"
                    f" f=haverview('{label}','{pw}');"
                    f" g=datastreamws('{label}','{pw}');"
                    f" h=cqg('{label}',{port2});"
                    f" i=bloombergEMSX('{label}',{port1});"
                    f" j=haverdirect('{hpath}');"
                    f" k=wds('{label}','{pw}');"
                    f" l=datascopeSelect('{label}','{pw}');"
                    f" m=quandl('{key}');"
                    f" n=history('{label}','{sec}');"
                    f" o=realtime('{label}','{sec}');"
                    f" p=createOrder('{label}','{sec}');"
                    " s=[a.ProviderCode a.NumArgs"
                    " a.LabelLength a.LeafLength"
                    " a.PathDepth a.ValueLength a.Port"
                    " a.Checksum a.Stored"
                    " a.NumConnections a.NumProvider"
                    " a.Connected a.Fetched a.Ordered"
                    " a.Simulated length(a.Label)"
                    " a.HasCompatConn a.NumCompatSettings"
                    " a.TotalNumConnections"
                    " length(a.Message)>0"
                    " b.ProviderCode b.NumArgs"
                    " b.LabelLength b.LeafLength"
                    " b.PathDepth b.ValueLength b.Port"
                    " b.Checksum b.Stored"
                    " b.NumConnections b.NumProvider"
                    " b.Connected b.Fetched b.Ordered"
                    " b.Simulated length(b.Label)"
                    " b.HasCompatConn b.NumCompatSettings"
                    " b.TotalNumConnections"
                    " length(b.Message)>0"
                    " c.ProviderCode c.NumArgs"
                    " c.LabelLength c.LeafLength"
                    " c.PathDepth c.ValueLength c.Port"
                    " c.Checksum c.Stored"
                    " c.NumConnections c.NumProvider"
                    " c.Connected c.Fetched c.Ordered"
                    " c.Simulated c.CredentialLength"
                    " c.HasCompatConn c.NumCompatSettings"
                    " c.TotalNumConnections"
                    " length(c.Message)>0"
                    " d.ProviderCode d.NumArgs"
                    " d.LabelLength d.LeafLength"
                    " d.PathDepth d.ValueLength d.Port"
                    " d.Checksum d.Stored"
                    " d.NumConnections d.NumProvider"
                    " d.Connected d.Fetched d.Ordered"
                    " d.Simulated d.ApiKeyLength"
                    " d.HasCompatConn d.NumCompatSettings"
                    " d.TotalNumConnections"
                    " length(d.Message)>0"
                    " e.ProviderCode e.NumArgs"
                    " e.LabelLength e.LeafLength"
                    " e.PathDepth e.ValueLength e.Port"
                    " e.Checksum e.Stored"
                    " e.NumConnections e.NumProvider"
                    " e.Connected e.Fetched e.Ordered"
                    " e.Simulated length(e.Path)"
                    " e.PathExists e.HasCompatConn"
                    " e.NumCompatSettings"
                    " e.TotalNumConnections"
                    " length(e.Message)>0"
                    " f.ProviderCode f.NumArgs"
                    " f.LabelLength f.LeafLength"
                    " f.PathDepth f.ValueLength f.Port"
                    " f.Checksum f.Stored"
                    " f.NumConnections f.NumProvider"
                    " f.Connected f.Fetched f.Ordered"
                    " f.Simulated length(f.User)"
                    " f.SecretLength f.HasCompatConn"
                    " f.NumCompatSettings"
                    " f.TotalNumConnections"
                    " length(f.Message)>0"
                    " g.ProviderCode g.NumArgs"
                    " g.LabelLength g.LeafLength"
                    " g.PathDepth g.ValueLength g.Port"
                    " g.Checksum g.Stored"
                    " g.NumConnections g.NumProvider"
                    " g.Connected g.Fetched g.Ordered"
                    " g.Simulated length(g.User)"
                    " g.SecretLength g.HasCompatConn"
                    " g.NumCompatSettings"
                    " g.TotalNumConnections"
                    " length(g.Message)>0"
                    " h.ProviderCode h.NumArgs"
                    " h.LabelLength h.LeafLength"
                    " h.PathDepth h.ValueLength h.Port"
                    " h.Checksum h.Stored"
                    " h.NumConnections h.NumProvider"
                    " h.Connected h.Fetched h.Ordered"
                    " h.Simulated length(h.Label)"
                    " h.HasCompatConn h.NumCompatSettings"
                    " h.TotalNumConnections"
                    " length(h.Message)>0"
                    " i.NumArgs i.LabelLength"
                    " i.LeafLength i.PathDepth"
                    " i.ValueLength i.Port i.Checksum"
                    " i.Stored i.HasCompatConn"
                    " i.NumCompatSettings i.Connected"
                    " i.Fetched i.Ordered i.Simulated"
                    " length(i.Message)>0 length(i.Label)"
                    " j.NumArgs j.LabelLength"
                    " j.LeafLength j.PathDepth"
                    " j.ValueLength j.Port j.Checksum"
                    " j.Stored j.HasCompatConn"
                    " j.NumCompatSettings j.Connected"
                    " j.Fetched j.Ordered j.Simulated"
                    " length(j.Message)>0 length(j.Path)"
                    " j.PathExists"
                    " k.NumArgs k.LabelLength"
                    " k.LeafLength k.PathDepth"
                    " k.ValueLength k.Port k.Checksum"
                    " k.Stored k.HasCompatConn"
                    " k.NumCompatSettings k.Connected"
                    " k.Fetched k.Ordered k.Simulated"
                    " length(k.Message)>0 length(k.User)"
                    " k.SecretLength"
                    " l.NumArgs l.LabelLength"
                    " l.LeafLength l.PathDepth"
                    " l.ValueLength l.Port l.Checksum"
                    " l.Stored l.HasCompatConn"
                    " l.NumCompatSettings l.Connected"
                    " l.Fetched l.Ordered l.Simulated"
                    " length(l.Message)>0 length(l.User)"
                    " l.SecretLength"
                    " m.NumArgs m.LabelLength"
                    " m.LeafLength m.PathDepth"
                    " m.ValueLength m.Port m.Checksum"
                    " m.Stored m.HasCompatConn"
                    " m.NumCompatSettings m.Connected"
                    " m.Fetched m.Ordered m.Simulated"
                    " length(m.Message)>0 m.ApiKeyLength"
                    " n.NumArgs n.LabelLength"
                    " n.SecurityLength n.Checksum"
                    " n.HasCompatConn n.NumCompatSettings"
                    " n.Connected n.Fetched n.Ordered"
                    " n.Simulated length(n.Security)"
                    " length(n.Message)>0"
                    " o.NumArgs o.LabelLength"
                    " o.SecurityLength o.Checksum"
                    " o.HasCompatConn o.NumCompatSettings"
                    " o.Connected o.Fetched o.Ordered"
                    " o.Subscribed o.Simulated"
                    " length(o.Security)"
                    " length(o.Message)>0"
                    " p.NumArgs p.LabelLength"
                    " p.SecurityLength p.Checksum"
                    " p.Stored p.HasCompatConn"
                    " p.NumCompatSettings p.Connected"
                    " p.Fetched p.Ordered p.Created"
                    " p.Simulated length(p.Security)"
                    " length(p.Message)>0];")
                e = env(src_code)
                check(val(e), want)
                cases += 1
        print(f"fuzz817 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertEqual(cases, 180)
        self.assertGreaterEqual(elements, 10000)

    # ---- remainders (expectedFailure) ----

    @unittest.expectedFailure
    def test_pin_d1_return_shape(self):
        e = env("h=bloomberg('conn817pin1');"
                " s=h.Connected;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_d2_bloomberg_desktop(self):
        e = env("h=blp('conn817pin2',8194);"
                " s=h.Connected;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_d3_hypermedia_fetch(self):
        e = env("h=bloombergHypermedia('cred817pin3');"
                " s=h.Fetched;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_d4_fred_fetch(self):
        e = env("h=fredrs('key817pin4'); s=h.Fetched;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_d5_haver_local(self):
        e = env("h=haver('data817/conn817pin5');"
                " s=h.Connected;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_d6_cloud_connections(self):
        e = env("h=datastreamws('u817pin6','p817');"
                " s=h.Connected;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_d7_cqg_orders(self):
        e = env("h=createOrder('conn817pin7','sec817');"
                " s=h.Ordered;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_d8_remainder_and_engine(self):
        e = env("h=history('conn817pin8','sec817');"
                " s=h.Fetched;")
        self.assertEqual(val(e)[0], 1)


if __name__ == "__main__":
    unittest.main()
