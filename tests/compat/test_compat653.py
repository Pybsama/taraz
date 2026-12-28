#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 653 Database Toolbox compat.

D1-D8 of step 650 (fuzz650-fa.md) addressed in
ext_compat653.py: 19 overrides, no new names.  Witnesses:
documented MathWorks contracts (rowfilter property syntax
rf.Price > 100 and compound &/|/~ conditions, close(conn),
sqlupdate cell array of filters with one filter per data
row and an error for a single filter with multi-row data,
datainsert/fastinsert into an existing table,
splitsqlquery OFFSET/FETCH NEXT paging syntax, string
text columns with <missing> for NULL), independent sqlite3
re-reads of written files, and the step-650 fuzz basket
reassembling through translated paging queries.  One
expectedFailure pin per defect for the unverified remainder.
Note: the step-650 D8 pin expectation (pairwise update
from a single filter) and D7 pin form (d.c{1} == '<missing>')
are not the documented contract; the documented forms are
pinned green here instead.
"""
import os
import sqlite3
import tempfile
import unittest

import numpy as np

import mr

OVERRIDES = ("rowfilter close execute exec fetch "
             "fetchmulti executeSQLScript sqlread sqlwrite "
             "datainsert fastinsert sqlupdate sqlfind "
             "sqlinnerjoin sqlouterjoin "
             "databaseImportOptions "
             "databaseConnectionOptions testConnection "
             "splitsqlquery").split()

PRE = ("conn=sqlite(':memory:'); "
       "execute(conn,'CREATE TABLE t (a REAL, c TEXT)'); "
       "sqlwrite(conn,'t',table([1;2;3],{'x';'y';'x'},"
       "'VariableNames',{'a','c'})); ")


def env(src):
    return mr.run_source(src).env


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


class TestCompat653(unittest.TestCase):
    def test_overrides_present_no_new_names(self):
        for n in OVERRIDES:
            self.assertIn(n, mr.BUILTINS)
        for n in ("odbc", "ormread", "ormwrite",
                  "ormupdate", "runstoredprocedure"):
            self.assertNotIn(n, mr.BUILTINS)

    def test_help_examples_run(self):
        for n in OVERRIDES:
            help_text = mr.BUILTIN_HELP[n]
            self.assertIn("مثال:", help_text, n)
            example = help_text.split("مثال:", 1)[1].strip()
            mr.run_source(example)

    # ----- D1: RowFilter operator form / compound -----
    def test_d1_operator_and_compound(self):
        e = env(PRE + "rf=rowfilter({'a','c'}); "
                "d=sqlread(conn,'t','RowFilter',"
                "(rf.a>1)&(rf.c=='x')); s=d.a; "
                "d2=sqlread(conn,'t','RowFilter',"
                "(rf.a==1)|(rf.a==3)); u=d2.a; "
                "d3=sqlread(conn,'t','RowFilter',"
                "~(rf.c=='x')); v=d3.a; "
                "d4=fetch(conn,'SELECT a FROM t',"
                "'RowFilter',rf.a>=2); w=d4.a;")
        np.testing.assert_allclose(get(e).ravel(), [3])
        np.testing.assert_allclose(get(e, "u").ravel(),
                                   [1, 3])
        np.testing.assert_allclose(get(e, "v").ravel(), [2])
        np.testing.assert_allclose(get(e, "w").ravel(),
                                   [2, 3])
        # opts.RowFilter property pattern
        e = env(PRE + "o=databaseImportOptions(conn,'t'); "
                "o.RowFilter=o.RowFilter.a>2; "
                "d=sqlread(conn,'t',o); s=d.a;")
        np.testing.assert_allclose(get(e).ravel(), [3])
        # legacy single-condition form still delegates
        e = env(PRE + "d=sqlread(conn,'t','RowFilter',"
                "rowfilter('a','>',1)); s=d.a;")
        np.testing.assert_allclose(get(e).ravel(), [2, 3])
        # column vs column
        e = env("conn=sqlite(':memory:'); "
                "execute(conn,'CREATE TABLE t "
                "(a REAL, b REAL)'); "
                "sqlwrite(conn,'t',table([1;2],[1;3],"
                "'VariableNames',{'a','b'})); "
                "rf=rowfilter({'a','b'}); "
                "d=sqlread(conn,'t','RowFilter',"
                "rf.a<rf.b); s=d.a;")
        np.testing.assert_allclose(get(e).ravel(), [2])

    @unittest.expectedFailure
    def test_d1_ismissing_rowfilter_pin(self):
        e = env(PRE + "rf=rowfilter('c'); "
                "d=sqlread(conn,'t','RowFilter',"
                "ismissing(rf.c)); s=height(d);")
        np.testing.assert_allclose(get(e).ravel(), [0])

    # ----- D2: close(conn) -----
    def test_d2_close(self):
        e = env("conn=sqlite(':memory:'); "
                "s=isopen(conn); close(conn); "
                "t=isopen(conn); u=testConnection(conn);")
        self.assertTrue(bool(np.asarray(e["s"]).ravel()[0]))
        self.assertFalse(bool(np.asarray(e["t"]).ravel()[0]))
        self.assertFalse(bool(np.asarray(e["u"]).ravel()[0]))
        with self.assertRaises(Exception):
            env("conn=sqlite(':memory:'); close(conn); "
                "d=sqlread(conn,'t'); s=height(d);")
        # graphics close still delegates (no figures open)
        env("close('all'); s=1;")

    @unittest.expectedFailure
    def test_d2_isopen_field_pin(self):
        # struct copy is not a handle: IsOpen field is stale
        e = env("conn=sqlite(':memory:'); close(conn); "
                "s=conn.IsOpen;")
        np.testing.assert_allclose(get(e).ravel(), [0])

    # ----- D3: jdbc/odbc options, SQLite vendor test -----
    def test_d3_sqlite_vendor_test(self):
        e = env("o=databaseConnectionOptions('jdbc',"
                "'Vendor','SQLite','DatabaseName',"
                "':memory:'); s=testConnection(o);")
        self.assertTrue(bool(np.asarray(e["s"]).ravel()[0]))
        with tempfile.TemporaryDirectory() as td:
            db = os.path.join(td, "x.db")
            sqlite3.connect(db).execute(
                "CREATE TABLE t (a REAL)")
            e = env("o=databaseConnectionOptions('odbc',"
                    "'Vendor','SQLite','DatabaseName',"
                    f"'{db}'); s=testConnection(o);")
            self.assertTrue(
                bool(np.asarray(e["s"]).ravel()[0]))
            # missing file does not test true
            e = env("o=databaseConnectionOptions('jdbc',"
                    "'Vendor','SQLite','DatabaseName',"
                    f"'{td}/missing.db'); "
                    "s=testConnection(o);")
            self.assertFalse(
                bool(np.asarray(e["s"]).ravel()[0]))
        with self.assertRaises(Exception):
            env("o=databaseConnectionOptions('carrier',"
                "'Vendor','SQLite'); s=1;")

    @unittest.expectedFailure
    def test_d3_orm_pin(self):
        self.assertIn("ormread", mr.BUILTINS)

    # ----- D4: string / datetime / categorical / logical
    def test_d4_typed_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            db = os.path.join(td, "x.db")
            e = env(
                f"conn=sqlite('{db}','create'); "
                "sqlwrite(conn,'t',table("
                "datetime(2024,1,[1;2]),"
                "categorical({'b';'a'}),[true;false],"
                "string({'x';'y'}),"
                "'VariableNames',{'d','c','l','s'})); "
                "d=sqlread(conn,'t'); "
                "s=[strcmp(class(d.d),'datetime') "
                "strcmp(class(d.c),'categorical') "
                "strcmp(class(d.l),'logical') "
                "strcmp(class(d.s),'string')]; "
                "u=datenum(d.d); v=d.l; w=d.c;")
            np.testing.assert_allclose(get(e).ravel(),
                                       [1, 1, 1, 1])
            np.testing.assert_allclose(
                get(e, "u").ravel(),
                [739252, 739253])
            self.assertEqual(
                [bool(x) for x in
                 np.asarray(e["v"]).ravel()], [True, False])
            self.assertEqual(
                [row[0] for row in e["w"].data], ["b", "a"])
            # independent re-read of the file itself
            raw = sqlite3.connect(db).execute(
                "SELECT d,c,l,s FROM t ORDER BY rowid"
            ).fetchall()
            self.assertEqual(raw[0][1:], ("b", 1, "x"))
            self.assertTrue(raw[0][0].startswith(
                "2024-01-01"))
            decl = [r[2] for r in sqlite3.connect(
                db).execute("PRAGMA table_info(t)")]
            self.assertEqual(
                decl, ["DATETIME", "TEXT_CATEGORICAL",
                       "BOOLEAN", "TEXT"])
        # ColumnType on plain numeric/text data
        e = env("conn=sqlite(':memory:'); "
                "sqlwrite(conn,'t',table([739252;739253],"
                "[1;0],'VariableNames',{'d','l'}),"
                "'ColumnType',{'datetime','logical'}); "
                "d=sqlread(conn,'t'); "
                "s=[strcmp(class(d.d),'datetime') "
                "strcmp(class(d.l),'logical')]; "
                "u=datenum(d.d);")
        np.testing.assert_allclose(get(e).ravel(), [1, 1])
        np.testing.assert_allclose(get(e, "u").ravel(),
                                   [739252, 739253])
        # VariableTypes through import options
        e = env("conn=sqlite(':memory:'); "
                "execute(conn,'CREATE TABLE t (d TEXT)'); "
                "execute(conn,'INSERT INTO t VALUES "
                "(''2024-01-15'')'); "
                "o=databaseImportOptions(conn,'t'); "
                "o.VariableTypes={'datetime'}; "
                "d=sqlread(conn,'t',o); "
                "s=strcmp(class(d.d),'datetime'); "
                "u=datenum(d.d);")
        np.testing.assert_allclose(get(e).ravel(), [1])
        np.testing.assert_allclose(get(e, "u").ravel(),
                                   [739266])

    @unittest.expectedFailure
    def test_d4_categorical_order_pin(self):
        # category order is not stored in the table
        e = env("conn=sqlite(':memory:'); "
                "sqlwrite(conn,'t',table("
                "categorical({'b';'a'}),"
                "'VariableNames',{'c'})); "
                "d=sqlread(conn,'t'); s=categories(d.c);")
        self.assertEqual(
            [row[0] for row in e["s"].data], ["b", "a"])

    # ----- D5: OFFSET/FETCH NEXT paging -----
    def test_d5_fetch_next_syntax(self):
        e = env("conn=sqlite(':memory:'); "
                "execute(conn,'CREATE TABLE t (a REAL)'); "
                "sqlwrite(conn,'t',table([1;2;3],"
                "'VariableNames',{'a'})); "
                "q=splitsqlquery(conn,"
                "'SELECT * FROM t ORDER BY a',"
                "'SplitSize',2); s=numel(q); t=q;")
        np.testing.assert_allclose(get(e).ravel(), [2])
        queries = [row[0] for row in e["t"].data]
        for q in queries:
            self.assertIn("FETCH NEXT", q)
            self.assertIn("OFFSET", q)
        # pages reassemble through fetch translation
        got = []
        for q in queries:
            ee = env("conn=sqlite(':memory:'); "
                     "execute(conn,'CREATE TABLE t "
                     "(a REAL)'); "
                     "sqlwrite(conn,'t',table([1;2;3],"
                     "'VariableNames',{'a'})); "
                     f"d=fetch(conn,'{q}'); s=d.a;")
            got += list(get(ee).ravel())
        self.assertEqual(got, [1.0, 2.0, 3.0])

    @unittest.expectedFailure
    def test_d5_raw_sqlite_pin(self):
        # emitted paging syntax is not raw SQLite; the
        # documented SQLite interface does not support
        # splitsqlquery at all
        con = sqlite3.connect(":memory:")
        con.execute("CREATE TABLE t (a REAL)")
        con.execute(
            "SELECT * FROM (SELECT * FROM t) OFFSET 0 "
            "ROWS FETCH NEXT 1 ROWS ONLY").fetchall()

    # ----- D6: stored procedures -----
    def test_d6_parameterized_execute(self):
        e = env("conn=sqlite(':memory:'); "
                "execute(conn,'CREATE TABLE t (a REAL)'); "
                "execute(conn,'INSERT INTO t VALUES (?)',"
                "{7}); d=sqlread(conn,'t'); s=d.a;")
        np.testing.assert_allclose(get(e).ravel(), [7])

    @unittest.expectedFailure
    def test_d6_runstoredprocedure_pin(self):
        self.assertIn("runstoredprocedure", mr.BUILTINS)

    # ----- D7: NULL text is <missing> -----
    def test_d7_missing_text(self):
        e = env("conn=sqlite(':memory:'); "
                "execute(conn,'CREATE TABLE t "
                "(a REAL, c TEXT)'); "
                "execute(conn,'INSERT INTO t VALUES "
                "(NULL,NULL),(2,''x''),(3,'''')'); "
                "d=sqlread(conn,'t'); "
                "s=ismissing(d.c); t=class(d.c); "
                "u=d.a; v=d.c(3);")
        self.assertEqual(
            [bool(x) for x in np.asarray(e["s"]).ravel()],
            [True, False, False])
        self.assertEqual(e["t"], "string")
        self.assertTrue(np.isnan(get(e, "u").ravel()[0]))
        self.assertEqual(e["v"].data, [[""]])
        # string missing writes back as NULL
        with tempfile.TemporaryDirectory() as td:
            db = os.path.join(td, "x.db")
            env(f"conn=sqlite('{db}','create'); "
                "sqlwrite(conn,'t',table("
                "[string('x');missing],"
                "'VariableNames',{'c'})); s=1;")
            raw = sqlite3.connect(db).execute(
                "SELECT c FROM t ORDER BY rowid").fetchall()
            self.assertEqual(raw, [("x",), (None,)])

    @unittest.expectedFailure
    def test_d7_metadata_shape_pin(self):
        e = env(PRE + "r=fetchmulti(conn,"
                "'SELECT a FROM t'); "
                "s=r(1).Metadata.VariableTypes;")
        self.assertTrue(e["s"])

    # ----- D8: sqlupdate filters / existing-table insert
    def test_d8_documented_update_and_insert(self):
        # cell array of filters, one per data row
        e = env("conn=sqlite(':memory:'); "
                "execute(conn,'CREATE TABLE t "
                "(id REAL, a REAL)'); "
                "sqlwrite(conn,'t',table([1;2],[0;0],"
                "'VariableNames',{'id','a'})); "
                "rf=rowfilter('id'); "
                "sqlupdate(conn,'t',table([10;20],"
                "'VariableNames',{'a'}),"
                "{rf.id==1;rf.id==2}); "
                "d=sqlread(conn,'t'); s=d.a;")
        np.testing.assert_allclose(get(e).ravel(),
                                   [10, 20])
        # single filter with multi-row data errors
        with self.assertRaises(Exception):
            env(PRE + "sqlupdate(conn,'t',"
                "table([10;20],'VariableNames',{'a'}),"
                "rowfilter('c','=','x')); s=1;")
        # single filter with one row broadcasts (step 650)
        e = env(PRE + "sqlupdate(conn,'t',table(9,"
                "'VariableNames',{'a'}),"
                "rowfilter('c','=','x')); "
                "d=sqlread(conn,'t'); s=d.a;")
        np.testing.assert_allclose(get(e).ravel(),
                                   [9, 2, 9])
        # datainsert/fastinsert require an existing table
        for fn in ("datainsert", "fastinsert"):
            with self.assertRaises(Exception):
                env("conn=sqlite(':memory:'); "
                    f"{fn}(conn,'nope',{{'a'}},[1]); s=1;")
        # sqlwrite still creates
        e = env("conn=sqlite(':memory:'); "
                "sqlwrite(conn,'newt',table(5,"
                "'VariableNames',{'a'})); "
                "d=sqlread(conn,'newt'); s=d.a;")
        np.testing.assert_allclose(get(e).ravel(), [5])

    @unittest.expectedFailure
    def test_d8_single_filter_pairwise_pin(self):
        # step-650 pin form; documented contract errors
        # instead (see green test above)
        e = env("conn=sqlite(':memory:'); "
                "execute(conn,'CREATE TABLE t "
                "(a REAL, c TEXT)'); "
                "sqlwrite(conn,'t',table([1;2],{'x';'x'},"
                "'VariableNames',{'a','c'})); "
                "sqlupdate(conn,'t',table([10;20],"
                "'VariableNames',{'a'}),"
                "rowfilter('c','=','x')); "
                "d=sqlread(conn,'t'); s=d.a;")
        np.testing.assert_allclose(get(e).ravel(),
                                   [10, 20])


if __name__ == "__main__":
    unittest.main()
