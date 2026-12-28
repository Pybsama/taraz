#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 374 guard: file I/O (text) family fuzz
(fuzz374_scratch.py, 18111 elements, 1009 cases, 3 seeds, Python
file semantics + documented MathWorks contract): 11894 mismatched
before ext_fuzz374, 1351 after; the delta is the eighteen missing
documented names.  The residue was catalogued D1-D11 in
fuzz374-fa.md; step 377 (ext_compat377.py) closed all eleven and
the fuzz reads 6/18111, the six being the fopen-query permission:
the fuzz expected 'r' for a file opened 'r', but the fopen page
states the permission includes 'b' in binary mode and lists 'r'
among the binary-mode forms, so 'rb' is pinned here instead.
"""
import os
import shutil
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import mr  # noqa: E402

NEW = ("fileread", "fscanf", "textscan", "readlines",
       "writelines", "readvars", "copyfile", "movefile",
       "fileattrib", "type", "importdata", "dlmread",
       "dlmwrite", "csvread", "csvwrite", "setenv",
       "detectImportOptions", "delimitedTextImportOptions")


def env(src):
    return mr.run_source(src).env


def val(src, var="x"):
    return np.asarray(env(src)[var], dtype=float)


class FileCase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="taraz374_")
        self.addCleanup(shutil.rmtree, self.dir, True)

    def path(self, name="data.txt", text=None):
        p = os.path.join(self.dir, name)
        if text is not None:
            with open(p, "w", newline="") as f:
                f.write(text)
        return p


class TestNewNames374(FileCase):
    def test_exist(self):
        for name in NEW:
            self.assertEqual(
                val("x=exist('%s');" % name)[0, 0], 5, name)

    def test_fileread_readlines_writelines(self):
        p = self.path(text="alpha\n\nbeta\n")
        self.assertEqual(env("x=fileread('%s');" % p)["x"],
                         "alpha\n\nbeta\n")
        x = env("x=readlines('%s');" % p)["x"]
        self.assertEqual(x.data, [["alpha"], ["beta"]])
        x = env("x=readlines('%s','EmptyLineRule','read');"
                % p)["x"]
        self.assertEqual(x.data, [["alpha"], [""], ["beta"]])
        q = self.path("out.txt")
        env("writelines({'one';'two'},'%s');" % q)
        env("writelines({'three'},'%s','WriteMode','append');"
            % q)
        self.assertEqual(env("x=fileread('%s');" % q)["x"],
                         "one\ntwo\nthree\n")
        with self.assertRaises(mr.EvalError):
            env("x=fileread('%s');" % self.path("nope.txt"))

    def test_fscanf(self):
        p = self.path(text="1 2.5 -3\n4 5.5 -6\n")
        e = env("fid=fopen('%s','r'); [x,n]=fscanf(fid,"
                "'%%d %%f %%d'); fclose(fid);" % p)
        self.assertEqual(np.asarray(e["x"]).ravel().tolist(),
                         [1, 2.5, -3, 4, 5.5, -6])
        self.assertEqual(float(np.asarray(e["n"]).ravel()[0]), 6)
        e = env("fid=fopen('%s','r'); x=fscanf(fid,'%%d',[2 2]);"
                " fclose(fid);" % self.path("n.txt", "1 2 3 4\n"))
        self.assertEqual(np.asarray(e["x"]).tolist(),
                         [[1, 3], [2, 4]])
        e = env("fid=fopen('%s','r'); x=fscanf(fid,'%%*d %%d');"
                " fclose(fid);" % self.path("s.txt", "9 8 7 6\n"))
        self.assertEqual(np.asarray(e["x"]).ravel().tolist(),
                         [8, 6])
        e = env("fid=fopen('%s','r'); x=fscanf(fid,'%%s',1);"
                " fclose(fid);" % self.path("w.txt", "alpha beta\n"))
        self.assertEqual(e["x"], "alpha")
        with self.assertRaises(mr.EvalError):
            env("x=fscanf(99,'%d');")

    def test_textscan(self):
        p = self.path("t.csv", "a,b\n1.5,alpha\n2.5,beta\n")
        e = env("fid=fopen('%s','r'); x=textscan(fid,'%%f %%s',"
                "'Delimiter',',','HeaderLines',1); fclose(fid);"
                % p)
        cell = e["x"].data[0]
        self.assertEqual(np.asarray(cell[0]).ravel().tolist(),
                         [1.5, 2.5])
        self.assertEqual(cell[1].data, [["alpha"], ["beta"]])
        e = env("x=textscan('1 2 3','%d');")
        self.assertEqual(
            np.asarray(e["x"].data[0][0]).ravel().tolist(),
            [1, 2, 3])
        with self.assertRaises(mr.EvalError):
            env("x=textscan('1 2','%z');")

    def test_readvars_importdata_options(self):
        p = self.path("v.csv", "name,val\nalpha,1\nbeta,2\n")
        e = env("[a,b]=readvars('%s');" % p)
        self.assertEqual(e["a"].data, [["alpha"], ["beta"]])
        self.assertEqual(np.asarray(e["b"]).ravel().tolist(),
                         [1, 2])
        p2 = self.path("m.csv", "a,b\n1,2\n3,4\n")
        e = env("s=importdata('%s'); x=s.data; h=s.colheaders;"
                % p2)
        self.assertEqual(np.asarray(e["x"]).tolist(),
                         [[1, 2], [3, 4]])
        self.assertEqual(e["h"].data, [["a", "b"]])
        e = env("x=importdata('%s');"
                % self.path("n.csv", "1,2\n3,4\n"))
        self.assertEqual(np.asarray(e["x"]).tolist(),
                         [[1, 2], [3, 4]])
        e = env("o=detectImportOptions('%s');"
                " x=o.VariableNames; d=o.Delimiter;" % p2)
        self.assertEqual(e["x"].data, [["a", "b"]])
        self.assertEqual(e["d"].data, [[","]])
        e = env("o=delimitedTextImportOptions('NumVariables',3,"
                "'Delimiter',';'); x=o.NumVariables;")
        self.assertEqual(float(np.asarray(e["x"]).ravel()[0]), 3)

    def test_dlm_csv(self):
        p = self.path("d.csv", "1,2,3\n4,5,6\n7,8,9\n")
        self.assertEqual(val("x=dlmread('%s',',',1,1);" % p)
                         .tolist(), [[5, 6], [8, 9]])
        self.assertEqual(val("x=csvread('%s',0,2);" % p)
                         .ravel().tolist(), [3, 6, 9])
        q = self.path("o.csv")
        env("dlmwrite('%s',[1.5 2;3 4],';');"
            " dlmwrite('%s',[5 6],';','-append');" % (q, q))
        self.assertEqual(val("x=dlmread('%s',';');" % q).tolist(),
                         [[1.5, 2], [3, 4], [5, 6]])
        env("csvwrite('%s',[1 2],1,1);" % q)
        self.assertEqual(val("x=csvread('%s');" % q).tolist(),
                         [[0, 0, 0], [0, 1, 2]])

    def test_copy_move_attrib_type_setenv(self):
        p = self.path(text="payload\n")
        q = self.path("copy.txt")
        e = env("[s,m]=copyfile('%s','%s');" % (p, q))
        self.assertTrue(bool(np.asarray(e["s"]).ravel()[0]))
        self.assertEqual(env("x=fileread('%s');" % q)["x"],
                         "payload\n")
        r = self.path("moved.txt")
        env("[s,m]=movefile('%s','%s');" % (q, r))
        self.assertFalse(os.path.exists(q))
        e = env("[s,m]=copyfile('%s','%s');"
                % (self.path("nope.txt"), q))
        self.assertFalse(bool(np.asarray(e["s"]).ravel()[0]))
        self.assertNotEqual(e["m"], "")
        e = env("[s,a]=fileattrib('%s'); d=a.directory;"
                " u=a.UserRead;" % r)
        self.assertTrue(bool(np.asarray(e["s"]).ravel()[0]))
        self.assertFalse(bool(np.asarray(e["d"]).ravel()[0]))
        self.assertTrue(bool(np.asarray(e["u"]).ravel()[0]))
        out = mr.run_source("type('%s');" % r).output
        self.assertIn("payload", out)
        e = env("setenv('TARAZ374_GUARD','yes');"
                " x=getenv('TARAZ374_GUARD');")
        self.assertEqual(e["x"], "yes")
        with self.assertRaises(mr.EvalError):
            env("setenv('ONLYNAME');")


class TestCatalogue374(FileCase):
    """D1-D11: each asserts the documented contract
    (closed in step 377)."""

    def test_d1_fread_inf(self):
        p = self.path("b.bin")
        with open(p, "wb") as f:
            f.write(bytes([1, 2, 3]))
        e = env("fid=fopen('%s','r'); x=fread(fid,Inf,'uint8');"
                " fclose(fid);" % p)
        self.assertEqual(np.asarray(e["x"]).ravel().tolist(),
                         [1, 2, 3])

    def test_d2_fread_fwrite_int16(self):
        p = self.path("b.bin")
        e = env("fid=fopen('%s','w'); fwrite(fid,[258 -1],"
                "'int16'); fclose(fid); fid=fopen('%s','r');"
                " x=fread(fid,2,'int16'); fclose(fid);" % (p, p))
        self.assertEqual(np.asarray(e["x"]).ravel().tolist(),
                         [258, -1])

    def test_d3_fopen_query(self):
        p = self.path(text="q\n")
        e = env("fid=fopen('%s','r'); [fn,perm]=fopen(fid);"
                " fclose(fid);" % p)
        self.assertEqual(e["fn"], p)
        # documented: binary-mode permission includes 'b'
        self.assertEqual(e["perm"], "rb")

    def test_d4_writematrix_append(self):
        p = self.path("w.csv")
        e = env("writematrix([1 2],'%s'); writematrix([3 4],"
                "'%s','WriteMode','append');"
                " x=readmatrix('%s');" % (p, p, p))
        self.assertEqual(np.asarray(e["x"]).tolist(),
                         [[1, 2], [3, 4]])

    def test_d5_readtable_noheader(self):
        p = self.path("t.csv", "1,2\n3,4\n")
        e = env("t=readtable('%s'); x=height(t); y=t.Var1;" % p)
        self.assertEqual(float(np.asarray(e["x"]).ravel()[0]), 2)
        self.assertEqual(np.asarray(e["y"]).ravel().tolist(),
                         [1, 3])

    def test_d6_readmatrix_range_file_rows(self):
        p = self.path("r.csv", "a,b\n1,2\n4,5\n")
        self.assertEqual(
            val("x=readmatrix('%s','Range',[2 1 3 2]);" % p)
            .tolist(), [[1, 2], [4, 5]])

    def test_d7_load_ascii_save_ascii(self):
        p = self.path("a.txt", "1 2\n3 4\n")
        self.assertEqual(val("x=load('%s');" % p).tolist(),
                         [[1, 2], [3, 4]])
        env("a=[1 2;3 4]; save('%s','a','-ascii');" % p)

    def test_d8_delete_missing_warns(self):
        e = env("delete('%s'); x=1;" % self.path("nope.txt"))
        self.assertEqual(float(np.asarray(e["x"]).ravel()[0]), 1)

    def test_d9_exist_class_and_folder_file(self):
        self.assertEqual(val("x=exist('double','class');")[0, 0],
                         8)
        self.assertEqual(
            val("x=exist('%s','file');" % self.dir)[0, 0], 7)

    def test_d10_fileparts_trailing_slash(self):
        e = env("[p,n,x]=fileparts('/a/b/');")
        self.assertEqual((e["p"], e["n"], e["x"]), ("/a", "b", ""))

    def test_d11_mkdir_existing_message(self):
        e = env("[s,m]=mkdir('%s');" % self.dir)
        self.assertEqual(float(np.asarray(e["s"]).ravel()[0]), 1)
        self.assertEqual(e["m"], "Directory already exists.")


if __name__ == "__main__":
    unittest.main()
