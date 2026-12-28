#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 814 Datafeed Toolbox (Lane 2).

Datafeed Toolbox had zero mentions in PHASES-fa.md and
DOCS-fa.md and was never built.  Rejected candidates,
honestly: MATLAB Coder, Simulink Compiler, DDS
Blockset, Simulink Check and Simulink Design
Optimization (dotted APIs coder.*, compiler.build.*,
dds.*, ModelAdvisor.*, sdo.*; fewer than eight plain
documented names); Simscape Multibody (five plain
sm* names); Spreadsheet Link (Excel-side ML*
functions, fewer than eight plain MATLAB names).  From
the official MathWorks Datafeed Toolbox function list
at least twenty-five plain documented names were
counted and their absence verified against mr.BUILTINS
before building (total 6449 at the check, moving with
parallel lanes; this file adds exactly 8).  This step
builds the eight connection constructors bloomberg,
blp, bloombergHypermedia, fredrs, haver, haverview,
datastreamws, cqg.  Seventeen more documented plain
names remain absent and unbuilt: bloombergEMSX, emsx,
haverdirect, xtrader, wds, datascopeSelect, quandl,
bpipe, blpsrv, history, realtime, createOrder,
createInstrument, createNotifier, startUp, currencies,
databases; fetch, getdata, series and category were
already present.  Contracts from official MathWorks
documentation: bloomberg/blp create Bloomberg Desktop
connections; bloombergHypermedia(credentials) a
Hypermedia connection; fredrs a FRED REST connection;
haver(path) a local Haver Analytics connection;
haverview(user,password) a HaverView cloud connection;
datastreamws(user,password) a Datastream Web Services
connection; cqg a CQG connection.  No real engine: no
provider is contacted, no data fetched, no order
placed; Connected/Fetched/Ordered are always 0 and no
success is faked.  A real in-memory state/registry
core: each constructor really stores in this process's
registry (Stored 1; NumConnections counts that label,
NumProvider that provider for the label) and secrets
are measured by length/checksum only, never stored,
Simulated 1.  Seeded fuzz (three seeds) compares
against the independent closed-form reference below.
Deviations D1-D8 in fuzz814-fa.md, all pinned
expectedFailure.
"""
import random
import unittest

import numpy as np

import mr

NAMES = ("bloomberg blp bloombergHypermedia fredrs "
         "haver haverview datastreamws cqg").split()
REJECTED = ("bloombergs blps bloombergHypermedias "
            "fredr havers haverviews datastreamw cqgs "
            "Bloomberg Fredrs Haver CQG").split()


def env(src):
    return mr.run_source(src).env


def val(e, k="s"):
    return np.asarray(e[k], dtype=float).ravel()


def csum(s):
    return sum(ord(c) for c in s)


FIELDS = ("ProviderCode NumArgs LabelLength LeafLength "
          "PathDepth ValueLength Port Checksum Stored "
          "NumConnections NumProvider Connected Fetched "
          "Ordered Simulated").split()


def row(code, name, nargs, label, texts, port, conn):
    leaf = label.rsplit("/", 1)[-1]
    return [code, nargs, len(label), len(leaf),
            label.count("/"),
            sum(len(t) for t in texts), port,
            csum(name) + sum(csum(t) for t in texts)
            + port,
            1, conn, 1, 0, 0, 0, 1]


class TestFuzz814(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NAMES), 8)
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        self.assertEqual(len(REJECTED), 12)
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
        fields = " ".join(
            f"{v}.{f}" for v in "abcdefgh"
            for f in FIELDS[:-1])
        e = env(
            "a=bloomberg('conn814doc',8194);"
            " b=blp('conn814doc',8194);"
            " c=bloombergHypermedia('conn814doc');"
            " d=fredrs('conn814doc');"
            " e=haver('data814/conn814doc');"
            " f=haverview('conn814doc','pw814');"
            " g=datastreamws('conn814doc','pw814');"
            " h=cqg('conn814doc',1234);"
            f" s=[{fields}];")
        np.testing.assert_allclose(
            val(e),
            [1, 2, 10, 10, 0, 10, 8194, 10044, 1, 1, 1,
             0, 0, 0,
             2, 2, 10, 10, 0, 10, 8194, 9409, 1, 2, 1,
             0, 0, 0,
             3, 1, 10, 10, 0, 10, 0, 2882, 1, 3, 1,
             0, 0, 0,
             4, 1, 10, 10, 0, 10, 0, 1543, 1, 4, 1,
             0, 0, 0,
             5, 1, 18, 10, 1, 18, 0, 2045, 1, 5, 1,
             0, 0, 0,
             6, 2, 10, 10, 0, 15, 0, 2262, 1, 6, 1,
             0, 0, 0,
             7, 2, 10, 10, 0, 15, 0, 2581, 1, 7, 1,
             0, 0, 0,
             8, 2, 10, 10, 0, 10, 1234, 2446, 1, 8, 1,
             0, 0, 0],
            rtol=1e-12, atol=1e-12)
        for src in (
                "h=bloomberg(42); s=h.Stored;",
                "h=bloomberg('c814',0); s=h.Stored;",
                "h=bloomberg('c814',65536); s=h.Stored;",
                "h=blp('c814','port814'); s=h.Stored;",
                "h=bloombergHypermedia(); s=h.Stored;",
                "h=bloombergHypermedia(''); s=h.Stored;",
                "h=fredrs(42); s=h.Stored;",
                "h=fredrs('k814','x814'); s=h.Stored;",
                "h=haver(); s=h.Stored;",
                "h=haver(42); s=h.Stored;",
                "h=haverview('u814'); s=h.Stored;",
                "h=haverview('u814',''); s=h.Stored;",
                "h=datastreamws('u814',42); s=h.Stored;",
                "h=datastreamws('','p814'); s=h.Stored;",
                "h=cqg('c814',-1); s=h.Stored;",
                "h=cqg('c814',1.5); s=h.Stored;"):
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

        mk = row

        for seed in (814, 1814, 2814):
            rng = random.Random(seed)
            for case in range(90):
                word = "w" + "".join(
                    rng.choice("abcXYZ09")
                    for _ in range(rng.randint(1, 8)))
                label = f"conn{seed}_{case}_{word}"
                pw = "pw" + word
                port1 = rng.randint(1, 65535)
                port2 = rng.randint(1, 65535)
                prefix = rng.choice(
                    ["", "data814/", "a/b814/"])
                hpath = prefix + label
                # independent closed-form reference;
                # fresh label per case: connections
                # accumulate 1..8 across providers
                want = (
                    mk(1, "bloomberg", 2, label,
                       [label], port1, 1)
                    + mk(2, "blp", 2, label,
                         [label], port1, 2)
                    + mk(3, "bloombergHypermedia", 1,
                         label, [label], 0, 3)
                    + mk(4, "fredrs", 1, label,
                         [label], 0, 4)
                    + mk(5, "haver", 1, hpath,
                         [hpath], 0, 5)
                    + mk(6, "haverview", 2, label,
                         [label, pw], 0, 6)
                    + mk(7, "datastreamws", 2, label,
                         [label, pw], 0, 7)
                    + mk(8, "cqg", 2, label,
                         [label], port2, 8))
                fields = " ".join(
                    f"{v}.{f}" for v in "abcdefgh"
                    for f in FIELDS)
                src_code = (
                    f"a=bloomberg('{label}',{port1});"
                    f" b=blp('{label}',{port1});"
                    f" c=bloombergHypermedia('{label}');"
                    f" d=fredrs('{label}');"
                    f" e=haver('{hpath}');"
                    f" f=haverview('{label}','{pw}');"
                    f" g=datastreamws('{label}','{pw}');"
                    f" h=cqg('{label}',{port2});"
                    f" s=[{fields}];")
                e = env(src_code)
                check(val(e), want)
                cases += 1
        print(f"fuzz814 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 250)
        self.assertGreaterEqual(elements, 10000)

    # ---- D1-D8 pins (expectedFailure) ----

    @unittest.expectedFailure
    def test_d1_return_shape(self):
        # documented constructors return a live
        # connection object; registry core Connected 0
        e = env("h=bloomberg('conn814');"
                " s=h.Connected;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d2_bloomberg_desktop(self):
        # documented blp connects to Bloomberg Desktop;
        # Connected is 0
        e = env("h=blp('conn814',8194);"
                " s=h.Connected;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d3_hypermedia_fetch(self):
        # documented Hypermedia connection fetches
        # data; Fetched is 0
        e = env("h=bloombergHypermedia('cred814');"
                " s=h.Fetched;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d4_fred_fetch(self):
        # documented fredrs retrieves FRED series;
        # Fetched is 0
        e = env("h=fredrs('key814'); s=h.Fetched;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d5_haver_local(self):
        # documented haver opens the local database;
        # Connected is 0
        e = env("h=haver('data814/conn814');"
                " s=h.Connected;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d6_cloud_connections(self):
        # documented haverview/datastreamws connect to
        # cloud services; Connected is 0
        e = env("h=datastreamws('u814','p814');"
                " s=h.Connected;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d7_cqg_orders(self):
        # documented cqg can place orders; Ordered 0
        e = env("h=cqg('conn814',1234); s=h.Ordered;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d8_unbuilt_names(self):
        # documented history/realtime/createOrder etc.
        # remain unbuilt and no data is fetched;
        # Fetched is 0
        e = env("h=haverview('u814','p814');"
                " s=h.Fetched;")
        self.assertEqual(val(e)[0], 1)


if __name__ == "__main__":
    unittest.main()
