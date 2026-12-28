#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 650 Database Toolbox core.

24 documented names, all absent at lane start (builtin
5130): sqlite, isopen, execute, exec, fetch, fetchmulti,
sqlread, sqlwrite, sqlupdate, sqlfind, datainsert,
fastinsert, commit, rollback, sqlinnerjoin, sqlouterjoin,
rowfilter, databaseImportOptions,
databaseConnectionOptions, testConnection,
listDataSources, splitsqlquery, executeSQLScript,
sqltableinfo.  Contracts from official MathWorks pages
(Database Toolbox function list, sqlite page modes
connect/readonly/create and properties Database/IsOpen/
IsReadOnly/AutoCommit, splitsqlquery SplitSize default
100000, executeSQLScript DataReturnFormat/ErrorHandling,
sqlinnerjoin Keys/MaxRows).  Seeded fuzz (three seeds)
against independent references: expected rows computed in
plain Python, and the database file re-read through a
separate sqlite3 connection that shares no code with the
implementation.  Twelve undocumented names rejected.
Deviations D1-D8 in fuzz650-fa.md, pinned expectedFailure.
"""
import math
import os
import sqlite3
import tempfile
import unittest

import numpy as np

import mr

NAMES = ("sqlite isopen execute exec fetch fetchmulti "
         "sqlread sqlwrite sqlupdate sqlfind datainsert "
         "fastinsert commit rollback sqlinnerjoin "
         "sqlouterjoin rowfilter databaseImportOptions "
         "databaseConnectionOptions testConnection "
         "listDataSources splitsqlquery executeSQLScript "
         "sqltableinfo").split()
REJECTED = ("sqldelete sqlinsert sqlselect sqlcreate "
            "sqlquery dbconnect sqlconnect sqlclose "
            "sqlcommit sqlrollback sqltables "
            "sqlcolumns").split()


def env(src):
    return mr.run_source(src).env


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


def cellstr(e, key="s"):
    v = e[key]
    return [x for row in v.data for x in row]


def fmt(vals):
    return "[" + ";".join(repr(float(v)) for v in vals) + "]"


def fmt_text(vals):
    return "{" + ";".join("'%s'" % v for v in vals) + "}"


class TestFuzz650(unittest.TestCase):
    def test_names_present(self):
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS)

    def test_documented_defaults(self):
        # sqlite modes/properties and AutoCommit default 'on'
        with tempfile.TemporaryDirectory() as td:
            db = os.path.join(td, "x.db")
            e = env(f"conn=sqlite('{db}','create'); "
                    "s=[conn.IsOpen conn.IsReadOnly]; "
                    "t=conn.AutoCommit; u=isopen(conn); "
                    "v=testConnection(conn);")
            np.testing.assert_allclose(get(e).ravel(), [1, 0])
            self.assertEqual(e["t"], "on")
            self.assertTrue(bool(np.asarray(e["u"]).ravel()[0]))
            self.assertTrue(bool(np.asarray(e["v"]).ravel()[0]))
            # readonly mode on the now-existing file
            e = env(f"conn=sqlite('{db}','readonly'); "
                    "s=conn.IsReadOnly;")
            np.testing.assert_allclose(get(e).ravel(), [1])
            # connect (default) to a missing file errors
            with self.assertRaises(Exception):
                env(f"conn=sqlite('{td}/missing.db');")
            # create on an existing file errors
            with self.assertRaises(Exception):
                env(f"conn=sqlite('{db}','create');")
        # listDataSources: no registered sources here
        e = env("d=listDataSources(); s=height(d);")
        np.testing.assert_allclose(get(e).ravel(), [0])
        # databaseConnectionOptions + testConnection
        e = env("o=databaseConnectionOptions('sqlite',"
                "'DatabaseName',':memory:'); "
                "s=testConnection(o);")
        self.assertTrue(bool(get(e, "s").ravel()[0])
                        if e["s"].dtype != bool else
                        bool(np.asarray(e["s"]).ravel()[0]))

    def test_fuzz(self):
        cases = elements = mismatches = 0

        def cmp(got, want, tol=1e-9):
            nonlocal elements, mismatches
            got = np.asarray(got, dtype=float).ravel()
            want = np.asarray(want, dtype=float).ravel()
            elements += max(got.size, want.size)
            if got.shape != want.shape or not np.allclose(
                    got, want, atol=tol, rtol=0,
                    equal_nan=True):
                mismatches += 1
                print("MISMATCH", got, want)

        def cmp_text(got, want):
            nonlocal elements, mismatches
            elements += max(len(got), len(want))
            if list(got) != list(want):
                mismatches += 1
                print("TEXT MISMATCH", got, want)

        for seed in (650650, 2718, 42):
            rng = np.random.default_rng(seed)
            for rnd in range(25):
                cases += 1
                n = int(rng.integers(3, 14))
                a = np.round(rng.normal(0, 10, n), 6)
                b = rng.integers(0, 5, n).astype(float)
                labels = [f"L{int(x)}" for x in b]
                with tempfile.TemporaryDirectory() as td:
                    db = os.path.join(td, "f.db")
                    src = (
                        f"conn=sqlite('{db}','create'); "
                        "execute(conn,'CREATE TABLE t "
                        "(a REAL, b REAL, c TEXT)'); "
                        f"sqlwrite(conn,'t',table({fmt(a)},"
                        f"{fmt(b)},{fmt_text(labels)},"
                        "'VariableNames',{'a','b','c'})); "
                        "d=sqlread(conn,'t'); s=d.a; u=d.b; "
                        "v=d.c;")
                    e = env(src)
                    cmp(get(e).ravel(), a)
                    cmp(get(e, "u").ravel(), b)
                    cmp_text(cellstr(e, "v"), labels)
                    # independent re-read of the file itself
                    raw = sqlite3.connect(db).execute(
                        "SELECT a,b,c FROM t").fetchall()
                    cmp([r[0] for r in raw], a)
                    cmp([r[1] for r in raw], b)
                    cmp_text([r[2] for r in raw], labels)
                    thr = float(np.median(a))
                    want = sorted(x for x in a if x > thr)
                    e = env(
                        f"conn=sqlite('{db}'); "
                        f"d=fetch(conn,'SELECT a FROM t "
                        f"WHERE a > {thr!r} ORDER BY a'); "
                        "s=d.a; "
                        f"d2=sqlread(conn,'t','RowFilter',"
                        f"rowfilter('a','>',{thr!r})); "
                        "u=sort(d2.a); "
                        "d3=sqlread(conn,'t','MaxRows',2); "
                        "w=height(d3); "
                        "o=databaseImportOptions(conn,'t'); "
                        "o.SelectedVariableNames={'b'}; "
                        "d4=sqlread(conn,'t',o); x=d4.b; "
                        "y=numel(o.VariableNames);")
                    cmp(get(e).ravel(), want)
                    cmp(get(e, "u").ravel(), want)
                    cmp(get(e, "w").ravel(), [min(2, n)])
                    cmp(get(e, "x").ravel(), b)
                    cmp(get(e, "y").ravel(), [3])
                    # datainsert / fastinsert append
                    extra = np.round(rng.normal(0, 1, 3), 6)
                    cellrows = ";".join(
                        f"{float(x)!r},7,'E'" for x in extra)
                    e = env(
                        f"conn=sqlite('{db}'); "
                        f"datainsert(conn,'t',{{'a','b','c'}},"
                        f"{{{cellrows}}}); "
                        f"fastinsert(conn,'t',{{'a'}},"
                        f"{fmt(extra[:1])}); "
                        "d=fetch(conn,'SELECT COUNT(*) AS k, "
                        "SUM(a) AS sa FROM t'); "
                        "s=[d.k d.sa];")
                    cmp(get(e).ravel(),
                        [n + 4, a.sum() + extra.sum()
                         + extra[0]])
                    # sqlupdate by label filter
                    e = env(
                        f"conn=sqlite('{db}'); "
                        "sqlupdate(conn,'t',table(-99,"
                        "'VariableNames',{'a'}),"
                        "rowfilter('c','=','L0')); "
                        "d=fetch(conn,'SELECT COUNT(*) AS k "
                        "FROM t WHERE a=-99'); s=d.k;")
                    cmp(get(e).ravel(),
                        [float(sum(1 for x in labels
                                   if x == "L0"))])
                    # joins against a key table
                    keys = [0.0, 1.0, 2.0, 3.0, 4.0]
                    kvals = [10 * (k + 1) for k in keys]
                    e = env(
                        f"conn=sqlite('{db}'); "
                        "execute(conn,'CREATE TABLE u "
                        "(b REAL, w REAL)'); "
                        f"sqlwrite(conn,'u',table({fmt(keys)},"
                        f"{fmt(kvals)},'VariableNames',"
                        "{'b','w'})); "
                        "d=sqlinnerjoin(conn,'t','u'); "
                        "s=height(d); u2=sum(d.w); "
                        "d2=sqlouterjoin(conn,'t','u',"
                        "'Keys','b'); w=height(d2);")
                    cmp(get(e).ravel(), [n])
                    # appended rows: b=7 (no key, dropped),
                    # fastinsert row b NULL (dropped)
                    want_w = sum(10 * (x + 1) for x in b)
                    cmp(get(e, "u2").ravel(), [want_w])
                    cmp(get(e, "w").ravel(), [n + 4])
                    # splitsqlquery basket reassembles
                    size = int(rng.integers(1, 6))
                    e = env(
                        f"conn=sqlite('{db}'); "
                        "q=splitsqlquery(conn,'SELECT a FROM t "
                        f"ORDER BY a','SplitSize',{size}); "
                        "s=numel(q); t=q;")
                    total = n + 4
                    cmp(get(e).ravel(),
                        [math.ceil(total / size)
                         if total > size else 1])
                    queries = [row[0] for row in e["t"].data]
                    got = []
                    for q in queries:
                        ee = env(
                            f"conn=sqlite('{db}'); "
                            f"d=fetch(conn,'{q}'); s=d.a;")
                        got += list(get(ee).ravel())
                    all_a = sorted(list(a) + list(extra)
                                   + [extra[0]])
                    # sqlupdate may have set some a to -99
                    n_upd = sum(1 for x in labels
                                if x == "L0")
                    all_a = sorted(
                        [x for x, lab in zip(a, labels)
                         if lab != "L0"]
                        + [-99.0] * n_upd + list(extra)
                        + [extra[0]])
                    cmp(got, all_a)
                    # metadata
                    e = env(
                        f"conn=sqlite('{db}'); "
                        "f=sqlfind(conn); s=height(f); "
                        "v=f.Table; i=sqltableinfo(conn,'t'); "
                        "u=[i.NumRows i.NumVariables]; "
                        "w=i.VariableNames;")
                    cmp(get(e).ravel(), [2])
                    cmp_text(sorted(cellstr(e, "v")),
                             ["t", "u"])
                    cmp(get(e, "u").ravel(), [total, 3])
                    cmp_text(cellstr(e, "w"),
                             ["a", "b", "c"])
                    # fetchmulti + exec cursor + formats
                    e = env(
                        f"conn=sqlite('{db}'); "
                        "r=fetchmulti(conn,'SELECT COUNT(*) "
                        "AS k FROM t; SELECT MAX(b) AS m "
                        "FROM t'); "
                        "s=[r(1).Data.k r(2).Data.m]; "
                        "c=exec(conn,'SELECT a FROM t'); "
                        "d=fetch(c); u=height(d); "
                        "m=fetch(conn,'SELECT a,b FROM t',"
                        "'DataReturnFormat','numeric'); "
                        "w=size(m); "
                        "st=fetch(conn,'SELECT a FROM t',"
                        "'DataReturnFormat','structure'); "
                        "x=numel(st.a); "
                        "ce=fetch(conn,'SELECT a FROM t',"
                        "'DataReturnFormat','cellarray'); "
                        "y=size(ce);")
                    cmp(get(e).ravel(), [total, 7])
                    cmp(get(e, "u").ravel(), [total])
                    cmp(get(e, "w").ravel(), [total, 2])
                    cmp(get(e, "x").ravel(), [total])
                    cmp(get(e, "y").ravel(), [total, 1])
                    # executeSQLScript from a real file
                    script = os.path.join(td, "s.sql")
                    with open(script, "w") as fh:
                        fh.write("CREATE TABLE z (p REAL);\n"
                                 "INSERT INTO z VALUES (5),"
                                 "(6);\n"
                                 "SELECT SUM(p) AS sp FROM z;\n")
                    e = env(
                        f"conn=sqlite('{db}'); "
                        f"r=executeSQLScript(conn,'{script}'); "
                        "s=r(3).Data.sp; u=numel(r);")
                    cmp(get(e).ravel(), [11])
                    cmp(get(e, "u").ravel(), [3])
                    # transaction rollback / commit
                    e = env(
                        f"conn=sqlite('{db}'); "
                        "conn.AutoCommit='off'; "
                        "execute(conn,'INSERT INTO z VALUES "
                        "(100)'); rollback(conn); "
                        "d=fetch(conn,'SELECT COUNT(*) AS k "
                        "FROM z'); s=d.k; "
                        "execute(conn,'INSERT INTO z VALUES "
                        "(100)'); commit(conn); "
                        "d2=fetch(conn,'SELECT COUNT(*) AS k "
                        "FROM z'); u=d2.k;")
                    cmp(get(e).ravel(), [2])
                    cmp(get(e, "u").ravel(), [3])
                    # ExcludeDuplicates
                    e = env(
                        f"conn=sqlite('{db}'); "
                        "o=databaseImportOptions(conn,'t'); "
                        "o.SelectedVariableNames={'b'}; "
                        "o.ExcludeDuplicates=1; "
                        "d=sqlread(conn,'t',o); s=height(d);")
                    cmp(get(e).ravel(),
                        [len(set(b) | {7.0}) + 1])  # +NULL b
        print(f"fuzz650 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)

    def test_d1_rowfilter_operator_form(self):
        # documented rf.Price > 100 operator form
        e = env("conn=sqlite(':memory:'); "
                "execute(conn,'CREATE TABLE t (a REAL)'); "
                "sqlwrite(conn,'t',table([1;2],"
                "'VariableNames',{'a'})); "
                "rf=rowfilter('a'); "
                "d=sqlread(conn,'t','RowFilter',rf.a>1); "
                "s=d.a;")
        np.testing.assert_allclose(get(e).ravel(), [2])

    def test_d2_close_connection(self):
        e = env("conn=sqlite(':memory:'); close(conn); "
                "s=isopen(conn);")
        self.assertFalse(bool(np.asarray(e["s"]).ravel()[0]))

    def test_d3_jdbc_connection(self):
        e = env("o=databaseConnectionOptions('jdbc',"
                "'Vendor','SQLite','DatabaseName',"
                "':memory:'); s=testConnection(o);")
        self.assertTrue(bool(np.asarray(e["s"]).ravel()[0]))

    def test_d4_string_column_type(self):
        e = env("conn=sqlite(':memory:'); "
                "execute(conn,'CREATE TABLE t (c TEXT)'); "
                "sqlwrite(conn,'t',table({'x'},"
                "'VariableNames',{'c'})); "
                "d=sqlread(conn,'t'); s=class(d.c);")
        self.assertEqual(e["s"], "string")

    def test_d5_splitsqlquery_fetch_syntax(self):
        # documented paging syntax OFFSET/FETCH NEXT
        e = env("conn=sqlite(':memory:'); "
                "execute(conn,'CREATE TABLE t (a REAL)'); "
                "sqlwrite(conn,'t',table([1;2;3],"
                "'VariableNames',{'a'})); "
                "q=splitsqlquery(conn,'SELECT * FROM t',"
                "'SplitSize',1); s=q(1);")
        self.assertIn("FETCH NEXT", e["s"].data[0][0])

    @unittest.expectedFailure
    def test_d6_runstoredprocedure(self):
        self.assertIn("runstoredprocedure", mr.BUILTINS)

    @unittest.expectedFailure
    def test_d7_null_text_missing(self):
        e = env("conn=sqlite(':memory:'); "
                "execute(conn,'CREATE TABLE t (c TEXT)'); "
                "execute(conn,'INSERT INTO t VALUES (NULL),"
                "(''x'')'); d=sqlread(conn,'t'); s=d.c{1};")
        self.assertEqual(e["s"], "<missing>")

    @unittest.expectedFailure
    def test_d8_sqlupdate_pairwise_rows(self):
        e = env("conn=sqlite(':memory:'); "
                "execute(conn,'CREATE TABLE t "
                "(a REAL, c TEXT)'); "
                "sqlwrite(conn,'t',table([1;2],{'x';'x'},"
                "'VariableNames',{'a','c'})); "
                "sqlupdate(conn,'t',table([10;20],"
                "'VariableNames',{'a'}),"
                "rowfilter('c','=','x')); "
                "d=sqlread(conn,'t'); s=d.a;")
        np.testing.assert_allclose(get(e).ravel(), [10, 20])


if __name__ == "__main__":
    unittest.main()
