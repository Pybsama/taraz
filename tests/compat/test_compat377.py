#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 377 guard: file-I/O defects D1-D11 of fuzz374-fa.md,
closed in ext_compat377.py.  The fuzz374 differential went
1351/18111 -> 6/18111; the six are the fopen-query permission
('rb' documented, 'r' in the fuzz reference).  No new builtin
names (3049 before and after).
"""
import os
import shutil
import struct
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import mr  # noqa: E402

NAMES = ("fopen", "fread", "fwrite", "writematrix",
         "writecell", "writetable", "readtable", "readmatrix",
         "load", "save", "delete", "exist", "fileparts",
         "mkdir")


def env(src):
    return mr.run_source(src).env


def val(src, var="x"):
    return np.asarray(env(src)[var], dtype=float)


class FileCase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="taraz377_")
        self.addCleanup(shutil.rmtree, self.dir, True)

    def path(self, name="data.txt", text=None, raw=None):
        p = os.path.join(self.dir, name)
        if text is not None:
            with open(p, "w", newline="") as f:
                f.write(text)
        if raw is not None:
            with open(p, "wb") as f:
                f.write(raw)
        return p

    def read(self, p):
        with open(p, newline="") as f:
            return f.read().replace("\r\n", "\n")


class TestBinaryIO377(FileCase):
    def test_names_exist(self):
        for name in NAMES:
            self.assertEqual(
                val("x=exist('%s');" % name)[0, 0], 5, name)

    def test_d1_fread_inf_and_count(self):
        p = self.path("b.bin", raw=bytes([1, 2, 3, 4, 5]))
        e = env("fid=fopen('%s','r'); [x,n]=fread(fid,Inf,"
                "'uint8'); fclose(fid);" % p)
        self.assertEqual(np.asarray(e["x"]).ravel().tolist(),
                         [1, 2, 3, 4, 5])
        self.assertEqual(float(np.asarray(e["n"]).ravel()[0]), 5)
        e = env("fid=fopen('%s','r'); x=fread(fid,[2 Inf],"
                "'uint8'); fclose(fid);" % p)
        self.assertEqual(np.asarray(e["x"]).tolist(),
                         [[1, 3, 5], [2, 4, 0]])
        e = env("fid=fopen('%s','r'); [x,n]=fread(fid,99);"
                " fclose(fid);" % p)
        self.assertEqual(float(np.asarray(e["n"]).ravel()[0]), 5)

    def test_d2_precisions_roundtrip(self):
        cases = [
            ("int8", [-128, 0, 127]), ("uint8", [0, 255]),
            ("int16", [-32768, 258, 32767]),
            ("uint16", [0, 65535]),
            ("int32", [-2147483648, 70000]),
            ("uint32", [0, 4294967295]),
            ("int64", [-5000000000, 5000000000]),
            ("uint64", [0, 5000000000]),
            ("single", [1.5, -2.25]),
            ("double", [1.5, -2.25]),
            ("short", [-5, 5]), ("ushort", [5, 60000]),
            ("int", [-70000, 70000]), ("uint", [70000]),
            ("schar", [-5]), ("uchar", [250]),
            ("float32", [1.5]), ("float64", [1.5]),
            ("integer*2", [-258]), ("real*4", [1.5]),
        ]
        for precision, values in cases:
            p = self.path("b.bin")
            lit = "[" + " ".join(repr(v) for v in values) + "]"
            e = env("fid=fopen('%s','w'); n=fwrite(fid,%s,'%s');"
                    " fclose(fid); fid=fopen('%s','r');"
                    " x=fread(fid,Inf,'%s'); fclose(fid);"
                    % (p, lit, precision, p, precision))
            self.assertEqual(
                float(np.asarray(e["n"]).ravel()[0]),
                len(values), precision)
            self.assertEqual(
                np.asarray(e["x"], dtype=float).ravel().tolist(),
                [float(v) for v in values], precision)

    def test_d2_star_and_arrow_classes(self):
        p = self.path("b.bin",
                      raw=struct.pack("<3h", 1, -2, 3))
        e = env("fid=fopen('%s','r'); x=fread(fid,3,'*int16');"
                " c=class(x); fclose(fid);" % p)
        self.assertEqual(e["c"], "int16")
        self.assertEqual(np.asarray(e["x"]).ravel().tolist(),
                         [1, -2, 3])
        e = env("fid=fopen('%s','r'); x=fread(fid,3,"
                "'int16=>single'); c=class(x); fclose(fid);" % p)
        self.assertEqual(e["c"], "single")
        e = env("fid=fopen('%s','r'); x=fread(fid,3,"
                "'int16=>char'); fclose(fid);" % p)
        self.assertEqual(e["x"], "\x01\x00\x03")

    def test_d2_repeat_skip_and_machinefmt(self):
        p = self.path("b.bin",
                      raw=struct.pack("<9H", *range(1, 10)))
        # documented example: 2*uint16 with skip 2
        e = env("fid=fopen('%s','r'); x=fread(fid,[2 3],"
                "'2*uint16',2); fclose(fid);" % p)
        self.assertEqual(np.asarray(e["x"]).tolist(),
                         [[1, 4, 7], [2, 5, 8]])
        p2 = self.path("be.bin", raw=struct.pack(">2h", 258, -1))
        e = env("fid=fopen('%s','r','b'); x=fread(fid,2,"
                "'int16'); fclose(fid);" % p2)
        self.assertEqual(np.asarray(e["x"]).ravel().tolist(),
                         [258, -1])
        e = env("fid=fopen('%s','r'); x=fread(fid,2,'int16',"
                "0,'ieee-be'); fclose(fid);" % p2)
        self.assertEqual(np.asarray(e["x"]).ravel().tolist(),
                         [258, -1])
        p3 = self.path("be2.bin")
        env("fid=fopen('%s','w','ieee-be');"
            " fwrite(fid,[258 -1],'int16'); fclose(fid);" % p3)
        with open(p3, "rb") as f:
            self.assertEqual(f.read(),
                             struct.pack(">2h", 258, -1))

    def test_d2_bit_precisions_documented_example(self):
        # MathWorks fread example: BCD bytes AB CD EF FA;
        # ubit4 little-endian reads B A D C..., big-endian
        # reads A B C D...
        p = self.path("bcd.bin",
                      raw=bytes([0xAB, 0xCD, 0xEF, 0xFA]))
        e = env("fid=fopen('%s','r'); x=fread(fid,8,'*ubit4');"
                " fclose(fid);" % p)
        self.assertEqual(np.asarray(e["x"]).ravel().tolist(),
                         [0xB, 0xA, 0xD, 0xC, 0xF, 0xE, 0xA, 0xF])
        e = env("fid=fopen('%s','r'); x=fread(fid,8,'*ubit4',"
                "'ieee-be'); fclose(fid);" % p)
        self.assertEqual(np.asarray(e["x"]).ravel().tolist(),
                         [0xA, 0xB, 0xC, 0xD, 0xE, 0xF, 0xF, 0xA])
        p2 = self.path("bits.bin")
        env("fid=fopen('%s','w'); fwrite(fid,[171 205],"
            "'ubit8'); fclose(fid);" % p2)
        with open(p2, "rb") as f:
            self.assertEqual(f.read(), bytes([0xAB, 0xCD]))
        e = env("fid=fopen('%s','r'); x=fread(fid,2,'bit8');"
                " fclose(fid);" % p2)
        self.assertEqual(np.asarray(e["x"]).ravel().tolist(),
                         [-85, -51])

    def test_d2_fwrite_saturates(self):
        p = self.path("b.bin")
        env("fid=fopen('%s','w'); fwrite(fid,[300 -5 1.6],"
            "'uint8'); fclose(fid);" % p)
        with open(p, "rb") as f:
            self.assertEqual(f.read(), bytes([255, 0, 2]))

    def test_binary_io_errors_are_eval_errors(self):
        p = self.path("b.bin", raw=b"\x01\x02")
        for src in ("x=fread(99,1,'uint8');",
                    "fid=fopen('%s','r'); x=fread(fid,1,"
                    "'bogus9'); fclose(fid);" % p,
                    "fid=fopen('%s','r'); x=fread(fid,-1);"
                    " fclose(fid);" % p,
                    "fid=fopen('%s','r'); x=fread(fid,[Inf 2]);"
                    " fclose(fid);" % p,
                    "x=fwrite(99,[1],'uint8');"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)

    def test_d3_fopen_query(self):
        p = self.path(text="q\n")
        e = env("fid=fopen('%s','r'); [fn,perm,mf,enc]="
                "fopen(fid); fclose(fid);" % p)
        self.assertEqual(e["fn"], p)
        self.assertEqual(e["perm"], "rb")  # documented
        self.assertEqual(e["mf"], "ieee-le")
        self.assertEqual(e["enc"], "UTF-8")
        e = env("fid=fopen('%s','rt'); [fn,perm]=fopen(fid);"
                " fclose(fid);" % p)
        self.assertEqual(e["perm"], "rt")
        e = env("[fn,perm,mf,enc]=fopen(99);")
        self.assertEqual((e["fn"], e["perm"], e["mf"],
                          e["enc"]), ("", "", "", ""))
        e = env("fid=fopen('%s','w','b','ISO-8859-1');"
                " [fn,perm,mf,enc]=fopen(fid); fclose(fid);"
                % self.path("o.txt"))
        self.assertEqual((e["perm"], e["mf"], e["enc"]),
                         ("wb", "ieee-be", "ISO-8859-1"))
        with self.assertRaises(mr.EvalError):
            env("fid=fopen('%s','r','bogus');" % p)


class TestWriters377(FileCase):
    def test_d4_writematrix_append_text_and_xlsx(self):
        p = self.path("w.csv")
        env("writematrix([1 2],'%s'); writematrix([3 4],'%s',"
            "'WriteMode','append');" % (p, p))
        self.assertEqual(self.read(p), "1.0,2.0\n3.0,4.0\n")
        # append creates a missing file; overwrite truncates
        env("writematrix([9 9],'%s','WriteMode','append');"
            " writematrix([7 7],'%s','WriteMode','overwrite');"
            % (self.path("new.csv"), p))
        self.assertEqual(self.read(p), "7.0,7.0\n")
        x = self.path("w.xlsx")
        e = env("writematrix([1 2],'%s'); writematrix([3 4],"
                "'%s','WriteMode','append'); x=readmatrix('%s');"
                % (x, x, x))
        self.assertEqual(np.asarray(e["x"]).tolist(),
                         [[1, 2], [3, 4]])
        with self.assertRaises(mr.EvalError):
            env("writematrix([1],'%s','WriteMode','bogus');" % p)

    def test_d4_writecell_writetable_append(self):
        p = self.path("c.csv")
        env("writecell({1,'a'},'%s'); writecell({2,'b'},'%s',"
            "'WriteMode','append');" % (p, p))
        self.assertEqual(self.read(p), "1.0,a\n2.0,b\n")
        t = self.path("t.csv")
        env("T=table([1;2],'VariableNames',{'n'});"
            " writetable(T,'%s');"
            " U=table([3],'VariableNames',{'n'});"
            " writetable(U,'%s','WriteMode','append');" % (t, t))
        self.assertEqual(self.read(t), "n\n1.0\n2.0\n3.0\n")
        env("T=table([1],'VariableNames',{'n'});"
            " writetable(T,'%s','WriteVariableNames',false);"
            % t)
        self.assertEqual(self.read(t), "1.0\n")


class TestReaders377(FileCase):
    def test_d5_readtable_header_detection(self):
        p = self.path("t.csv", "1,2\n3,4\n")
        e = env("t=readtable('%s'); x=height(t); y=t.Var2;" % p)
        self.assertEqual(float(np.asarray(e["x"]).ravel()[0]), 2)
        self.assertEqual(np.asarray(e["y"]).ravel().tolist(),
                         [2, 4])
        p = self.path("h.csv", "name,val\nalpha,1\nbeta,2\n")
        e = env("t=readtable('%s'); x=t.val;" % p)
        self.assertEqual(np.asarray(e["x"]).ravel().tolist(),
                         [1, 2])
        # text data column without a header stays data
        p = self.path("d.csv", "alpha,1\nbeta,2\n")
        e = env("t=readtable('%s'); x=height(t); y=t.Var2;" % p)
        self.assertEqual(float(np.asarray(e["x"]).ravel()[0]), 2)
        self.assertEqual(np.asarray(e["y"]).ravel().tolist(),
                         [1, 2])
        # explicit ReadVariableNames still wins
        p = self.path("t.csv", "1,2\n3,4\n")
        e = env("t=readtable('%s','ReadVariableNames',true);"
                " x=height(t);" % p)
        self.assertEqual(float(np.asarray(e["x"]).ravel()[0]), 1)
        # NumHeaderLines for text
        p = self.path("n.csv", "junk line\na,b\n1,2\n")
        e = env("t=readtable('%s','NumHeaderLines',1);"
                " x=t.a;" % p)
        self.assertEqual(np.asarray(e["x"]).ravel().tolist(),
                         [1])
        # spreadsheet without a header
        x = self.path("t.xlsx")
        e = env("writematrix([1 2;3 4],'%s');"
                " t=readtable('%s'); y=t.Var1; h=height(t);"
                % (x, x))
        self.assertEqual(np.asarray(e["y"]).ravel().tolist(),
                         [1, 3])
        self.assertEqual(float(np.asarray(e["h"]).ravel()[0]), 2)

    def test_d6_readmatrix_range_file_rows(self):
        p = self.path("r.csv", "a,b\n1,2\n4,5\n")
        self.assertEqual(
            val("x=readmatrix('%s','Range',[2 1 3 2]);" % p)
            .tolist(), [[1, 2], [4, 5]])
        self.assertEqual(
            val("x=readmatrix('%s','Range',[1 1 3 2]);" % p)
            .tolist(), [[1, 2], [4, 5]])
        self.assertEqual(
            val("x=readmatrix('%s','Range','A2:B3');" % p)
            .tolist(), [[1, 2], [4, 5]])
        self.assertEqual(
            val("x=readmatrix('%s','Range',[3 2 3 2]);" % p)
            .tolist(), [[5]])
        with self.assertRaises(mr.EvalError):
            env("x=readmatrix('%s','Range',[9 1 9 1]);" % p)
        with self.assertRaises(mr.EvalError):
            env("x=readmatrix('%s','Range',[3 1 2 2]);" % p)
        # no-header file: file rows are the data rows
        p = self.path("g.csv", "1,2,3\n4,5,6\n7,8,9\n")
        self.assertEqual(
            val("x=readmatrix('%s','Range',[2 2 3 3]);" % p)
            .tolist(), [[5, 6], [8, 9]])


class TestLoadSave377(FileCase):
    def test_d7_load_ascii(self):
        p = self.path("mydata.txt", "1 2\n3 4\n")
        self.assertEqual(val("x=load('%s');" % p).tolist(),
                         [[1, 2], [3, 4]])
        e = env("load('%s'); x=mydata;" % p)
        self.assertEqual(np.asarray(e["x"]).tolist(),
                         [[1, 2], [3, 4]])
        # '-ascii' forces text reading whatever the extension
        q = self.path("data.mat", "5 6\n7 8\n")
        self.assertEqual(
            val("x=load('%s','-ascii');" % q).tolist(),
            [[5, 6], [7, 8]])
        # comma/semicolon delimiters and comments
        r = self.path("c.txt", "% heading\n1,2;3\n4,5;6\n")
        self.assertEqual(val("x=load('%s');" % r).tolist(),
                         [[1, 2, 3], [4, 5, 6]])
        with self.assertRaises(mr.EvalError):
            env("x=load('%s');" % self.path("rag.txt",
                                            "1 2\n3\n"))
        with self.assertRaises(mr.EvalError):
            env("x=load('%s');" % self.path("nope.txt"))

    def test_d7_save_ascii(self):
        p = self.path("a.txt")
        env("a=[1 2;3 4]; save('%s','a','-ascii');" % p)
        self.assertEqual(val("x=load('%s');" % p).tolist(),
                         [[1, 2], [3, 4]])
        # default: 8 significant digits; '-double': 16
        env("a=1/3; save('%s','a','-ascii');" % p)
        self.assertAlmostEqual(
            float(val("x=load('%s');" % p)[0, 0]), 1 / 3,
            places=7)
        self.assertNotAlmostEqual(
            float(val("x=load('%s');" % p)[0, 0]), 1 / 3,
            places=12)
        env("a=1/3; save('%s','a','-ascii','-double');" % p)
        self.assertAlmostEqual(
            float(val("x=load('%s');" % p)[0, 0]), 1 / 3,
            places=15)
        env("a=[1 2]; save('%s','a','-ascii','-tabs');" % p)
        self.assertIn("\t", self.read(p))
        # several variables stack their rows
        env("a=[1 2]; b=[3 4;5 6]; save('%s','a','b',"
            "'-ascii');" % p)
        self.assertEqual(val("x=load('%s');" % p).tolist(),
                         [[1, 2], [3, 4], [5, 6]])
        with self.assertRaises(mr.EvalError):
            env("save('%s','undefined_var','-ascii');" % p)
        with self.assertRaises(mr.EvalError):
            env("a=1; save('%s','a','-v7.3');" % p)


class TestFileOps377(FileCase):
    def test_d8_delete_missing_warns(self):
        result = mr.run_source(
            "delete('%s'); x=1; [m,id]=lastwarn;"
            % self.path("nope.txt"))
        self.assertEqual(
            float(np.asarray(result.env["x"]).ravel()[0]), 1)
        self.assertIn("not found", result.env["m"])
        self.assertEqual(result.env["id"],
                         "MATLAB:DELETE:FileNotFound")
        self.assertTrue(any("Warning" in line
                            for line in result.output))
        # several files, one missing, execution continues
        p = self.path("gone.txt", "x\n")
        env("delete('%s','%s'); x=2;"
            % (p, self.path("nope2.txt")))
        self.assertFalse(os.path.exists(p))
        with self.assertRaises(mr.EvalError):
            env("delete('%s');" % self.dir)

    def test_d9_exist_class_and_folder_file(self):
        for name in ("double", "string", "table", "int16",
                     "datetime", "containers.Map"):
            self.assertEqual(
                val("x=exist('%s','class');" % name)[0, 0], 8,
                name)
        self.assertEqual(
            val("x=exist('no_such_class_xyz','class');")[0, 0],
            0)
        self.assertEqual(
            val("classdef Widget377; properties; v=1; end; end;"
                " x=exist('Widget377','class');")[0, 0], 8)
        self.assertEqual(
            val("x=exist('%s','file');" % self.dir)[0, 0], 7)
        p = self.path(text="x\n")
        self.assertEqual(val("x=exist('%s','file');" % p)[0, 0],
                         2)
        self.assertEqual(val("x=exist('%s','dir');" % p)[0, 0],
                         0)
        self.assertEqual(val("x=exist('sin','builtin');")[0, 0],
                         5)
        self.assertEqual(val("y=3; x=exist('y','var');")[0, 0],
                         1)
        with self.assertRaises(mr.EvalError):
            env("x=exist('sin','bogus');")

    def test_d10_fileparts_trailing_slash(self):
        e = env("[p,n,x]=fileparts('/a/b/');")
        self.assertEqual((e["p"], e["n"], e["x"]),
                         ("/a", "b", ""))
        e = env("[p,n,x]=fileparts('/a/b.txt/');")
        self.assertEqual((e["p"], e["n"], e["x"]),
                         ("/a", "b", ".txt"))
        e = env("[p,n,x]=fileparts('archive.tar.gz');")
        self.assertEqual((e["p"], e["n"], e["x"]),
                         ("", "archive.tar", ".gz"))
        e = env("[p,n,x]=fileparts('/');")
        self.assertEqual((e["p"], e["n"], e["x"]),
                         ("/", "", ""))

    def test_d11_mkdir_existing_message(self):
        e = env("[s,m,id]=mkdir('%s');" % self.dir)
        self.assertEqual(float(np.asarray(e["s"]).ravel()[0]),
                         1)
        self.assertEqual(e["m"], "Directory already exists.")
        self.assertEqual(e["id"],
                         "MATLAB:MKDIR:DirectoryExists")
        # without the message output it warns instead
        result = mr.run_source("mkdir('%s');" % self.dir)
        self.assertTrue(any("already exists" in line
                            for line in result.output))
        # mkdir(parent, name)
        e = env("[s,m]=mkdir('%s','sub377');" % self.dir)
        self.assertEqual(float(np.asarray(e["s"]).ravel()[0]),
                         1)
        self.assertTrue(os.path.isdir(
            os.path.join(self.dir, "sub377")))
        self.assertEqual(e["m"], "")


if __name__ == "__main__":
    unittest.main()
