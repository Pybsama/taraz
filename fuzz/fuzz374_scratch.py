#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 374 Lane 2: differential fuzz of the FILE I/O (text) family.

Reference: Python file semantics + the documented MathWorks
contract; where they differ MathWorks wins, namely: fopen failure
is fid -1 with a message, not an error; fread/fwrite fill and
drain column-major; fscanf recycles its format, fills sizeA
column-major, %d/%f skip leading whitespace while %c does not,
%*d suppresses assignment, and [A,count] counts elements read;
textscan returns one cell per format specifier (numeric columns
double, %s a cellstr column) and CollectOutput merges adjacent
same-type columns; readlines skips empty lines by default
(EmptyLineRule 'skip') and returns a string column; copyfile /
movefile / fileattrib report [status,msg] with status 0 on
failure instead of erroring; dlmread/csvread offsets R1,C1 are
zero-based; delete of a missing file warns and continues;
exist returns 2 file / 7 folder / 5 builtin / 1 variable and
exist(folder,'file') is 7; load of an ASCII numeric file returns
the matrix; save '-ascii' writes plain text.  An element is one
compared token: a shape/kind token or one numeric/logical/char
entry.  Invalid inputs are one element and must raise EvalError
(never a raw Python error).
"""
import math
import os
import random
import shutil
import struct as _struct
import sys

import numpy as np

import mr

SEEDS = [374374, 2718, 42]
CASES = []
BASE = "/tmp/taraz_fuzz374"
_ctr = [0]


def case(section, src, expect=None, invalid=False):
    CASES.append(dict(section=section, src=src,
                      expect=expect or {}, invalid=invalid))


def uniq(ext="txt"):
    _ctr[0] += 1
    return "%s/u%04d.%s" % (BASE, _ctr[0], ext)


def write(path, text):
    with open(path, "w", newline="") as f:
        f.write(text)
    return path


def writeb(path, raw):
    with open(path, "wb") as f:
        f.write(raw)
    return path


# ---------------- canonical forms ----------------
def mshape(shape):
    shape = list(shape)
    while len(shape) < 2:
        shape.append(1)
    while len(shape) > 2 and shape[-1] == 1:
        shape.pop()
    return tuple(shape)


def _r(x):
    if math.isnan(x):
        return "nan"
    if math.isinf(x):
        return "inf" if x > 0 else "-inf"
    return round(x, 9)


def canon(v):
    if isinstance(v, str):
        return [("char", len(v))] + [("c", ch) for ch in v]
    if isinstance(v, mr.StringArray):
        out = [("string",) + tuple(v.shape)]
        for row in v.data:
            for x in row:
                out += [("missing",)] if x is None else \
                    [("s", len(x))] + [("c", ch) for ch in x]
        return out
    if isinstance(v, mr.CellArray):
        out = [("cell",) + tuple(v.shape)]
        for row in v.data:
            for x in row:
                out += canon(x)
        return out
    if isinstance(v, mr.StructArray):
        out = [("struct",) + tuple(v.shape),
               ("fields",) + tuple(v.fields)]
        for row in v.data:
            for d in row:
                for f in v.fields:
                    out += canon(d[f])
        return out
    if isinstance(v, np.ndarray):
        kind = "logical" if v.dtype == bool else "double"
        out = [("shape",) + mshape(v.shape), ("kind", kind)]
        for x in np.asarray(v).ravel(order="F"):
            if kind == "logical":
                out.append(("bool", bool(x)))
            elif np.iscomplexobj(v) or isinstance(x, complex):
                x = complex(x)
                out.append(("num", _r(x.real), _r(x.imag)))
            else:
                out.append(("num", _r(float(x)), 0.0))
        return out
    return [("other", type(v).__name__, str(v)[:40])]


def E(mat):
    return canon(np.asarray(mat, dtype=float))


def Ebool(mat):
    return canon(np.asarray(mat, dtype=bool))


def Estr(s):
    return canon(s)


def Ecell(rows):
    return canon(mr.CellArray(rows))


def Estring(rows):
    return canon(mr.StringArray(rows))


def num(x):
    return repr(float(x)) if float(x) != int(x) else str(int(x))


def lit(A):
    A = np.asarray(A, dtype=float)
    if A.size == 0:
        return "zeros(%s)" % ",".join(
            str(d) for d in mshape(A.shape))
    vals = " ".join(num(x) for x in A.ravel(order="F"))
    s = mshape(A.shape)
    if s == (1, 1):
        return vals
    return "reshape([%s],%s)" % (vals, ",".join(str(d) for d in s))


def q(s):
    return "'" + s.replace("'", "''") + "'"


def rand_mat(rng, shape, lo=-99, hi=99):
    n = int(np.prod(shape))
    vals = [rng.randint(lo, hi) + rng.choice([0, 0, 0.25, 0.5])
            for _ in range(n)]
    return np.array(vals, dtype=float).reshape(shape, order="F")


def fmt_mat(A, delim=",", fmt="%.10g"):
    return "\n".join(delim.join(fmt % x for x in row)
                     for row in np.asarray(A)) + "\n"


WORDS = ["alpha", "beta", "gamma", "delta", "omega", "kappa",
         "sigma", "theta", "lambda", "mu", "nu", "xi"]


def build():
    if os.path.isdir(BASE):
        shutil.rmtree(BASE)
    os.makedirs(BASE + "/sub/inner")
    write(BASE + "/sub/one.txt", "one\n")
    write(BASE + "/sub/two.csv", "1,2\n")
    write(BASE + "/sub/inner/three.txt", "three\n")

    for seed in SEEDS:
        rng = random.Random(seed)
        tag = "s%d" % seed

        # ---- fileread (missing name) + readlines/writelines
        for trial in range(6):
            lines = [" ".join(rng.choice(WORDS)
                              for _ in range(rng.randint(1, 4)))
                     for _ in range(rng.randint(1, 8))]
            text = "\n".join(lines) + rng.choice(["\n", ""])
            p = write(uniq(), text)
            case("fileread", "x=fileread(%s);" % q(p),
                 {"x": Estr(text)})
            case("readlines", "x=readlines(%s);" % q(p),
                 {"x": Estring([[ln] for ln in lines])})
        # empty lines: default skip, 'read' keeps (as "")
        lines = ["first", "", "third", "", "", "sixth"]
        p = write(uniq(), "\n".join(lines) + "\n")
        case("readlines-empty", "x=readlines(%s);" % q(p),
             {"x": Estring([["first"], ["third"], ["sixth"]])})
        case("readlines-read",
             "x=readlines(%s,'EmptyLineRule','read');" % q(p),
             {"x": Estring([[ln] for ln in lines])})
        case("readlines-ws",
             "x=readlines(%s,'WhitespaceRule','preserve');"
             % q(write(uniq(), "  pad  \n\ttab\n")),
             {"x": Estring([["  pad  "], ["\ttab"]])})
        for trial in range(4):
            ws = [rng.choice(WORDS) + str(rng.randint(0, 99))
                  for _ in range(rng.randint(1, 6))]
            p = uniq()
            cell = "{" + ";".join(q(w) for w in ws) + "}"
            case("writelines",
                 "writelines(%s,%s); x=readlines(%s);"
                 % (cell, q(p), q(p)),
                 {"x": Estring([[w] for w in ws])})
            case("writelines-append",
                 "writelines(%s,%s); writelines({'tail'},%s,"
                 "'WriteMode','append'); x=readlines(%s);"
                 % (cell, q(p), q(p), q(p)),
                 {"x": Estring([[w] for w in ws] + [["tail"]])})
            sarr = "[" + ";".join('"%s"' % w for w in ws) + "]"
            case("writelines-string",
                 "writelines(%s,%s); x=fileread(%s);"
                 % (sarr, q(p), q(p)),
                 {"x": Estr("\n".join(ws) + "\n")})

        # ---- fscanf (missing name)
        for trial in range(6):
            vals = [rng.randint(-999, 999)
                    for _ in range(rng.randint(3, 20))]
            p = write(uniq(), " ".join(map(str, vals)) + "\n")
            case("fscanf-d",
                 "fid=fopen(%s,'r'); [x,n]=fscanf(fid,'%%d');"
                 " fclose(fid);" % q(p),
                 {"x": E(np.array(vals, float).reshape(-1, 1)),
                  "n": E([[len(vals)]])})
            k = rng.randint(1, len(vals))
            case("fscanf-d-n",
                 "fid=fopen(%s,'r'); x=fscanf(fid,'%%d',%d);"
                 " fclose(fid);" % (q(p), k),
                 {"x": E(np.array(vals[:k], float).reshape(-1, 1))})
            if len(vals) >= 6:
                case("fscanf-d-mat",
                     "fid=fopen(%s,'r'); x=fscanf(fid,'%%d',[2 3]);"
                     " fclose(fid);" % q(p),
                     {"x": E(np.array(vals[:6], float)
                             .reshape(2, 3, order="F"))})
        for trial in range(4):
            pairs = [(rng.randint(-99, 99),
                      round(rng.uniform(-99, 99), 3))
                     for _ in range(rng.randint(2, 8))]
            p = write(uniq(), "\n".join("%d %.3f" % pr
                                        for pr in pairs) + "\n")
            flat = [v for pr in pairs for v in pr]
            case("fscanf-mixed",
                 "fid=fopen(%s,'r'); [x,n]=fscanf(fid,'%%d %%f');"
                 " fclose(fid);" % q(p),
                 {"x": E(np.array(flat, float).reshape(-1, 1)),
                  "n": E([[len(flat)]])})
            p2 = write(uniq(), "\n".join("%d,%.3f" % pr
                                         for pr in pairs) + "\n")
            case("fscanf-literal",
                 "fid=fopen(%s,'r'); x=fscanf(fid,'%%d,%%f');"
                 " fclose(fid);" % q(p2),
                 {"x": E(np.array(flat, float).reshape(-1, 1))})
            p3 = write(uniq(), " ".join("%x" % (v & 0xFF)
                                        for v, _ in pairs) + "\n")
            case("fscanf-x",
                 "fid=fopen(%s,'r'); x=fscanf(fid,'%%x');"
                 " fclose(fid);" % q(p3),
                 {"x": E(np.array([v & 0xFF for v, _ in pairs],
                                  float).reshape(-1, 1))})
            p4 = write(uniq(), " ".join("%d %d" % (v, v + 1)
                                        for v, _ in pairs) + "\n")
            case("fscanf-suppress",
                 "fid=fopen(%s,'r'); x=fscanf(fid,'%%*d %%d');"
                 " fclose(fid);" % q(p4),
                 {"x": E(np.array([v + 1 for v, _ in pairs],
                                  float).reshape(-1, 1))})
        ws = [rng.choice(WORDS) for _ in range(5)]
        p = write(uniq(), " ".join(ws) + "\n")
        case("fscanf-s",
             "fid=fopen(%s,'r'); x=fscanf(fid,'%%s',1);"
             " fclose(fid);" % q(p), {"x": Estr(ws[0])})
        case("fscanf-c",
             "fid=fopen(%s,'r'); x=fscanf(fid,'%%c',4);"
             " fclose(fid);" % q(write(uniq(), "a b c d\n")),
             {"x": Estr("a b ")})
        case("fscanf-width",
             "fid=fopen(%s,'r'); x=fscanf(fid,'%%3d');"
             " fclose(fid);" % q(write(uniq(), "123456\n")),
             {"x": E([[123.0], [456.0]])})

        # ---- textscan (missing name)
        for trial in range(5):
            rows = [(round(rng.uniform(-99, 99), 2),
                     rng.choice(WORDS), rng.randint(-99, 99))
                    for _ in range(rng.randint(2, 9))]
            p = write(uniq(), "\n".join("%.2f %s %d" % r
                                        for r in rows) + "\n")
            case("textscan",
                 "fid=fopen(%s,'r'); x=textscan(fid,'%%f %%s %%d');"
                 " fclose(fid);" % q(p),
                 {"x": Ecell([[np.array([r[0] for r in rows])
                               .reshape(-1, 1),
                               mr.CellArray([[r[1]] for r in rows]),
                               np.array([r[2] for r in rows],
                                        float).reshape(-1, 1)]])})
            p2 = write(uniq(), "h1,h2\n" + "\n".join(
                "%.2f,%d" % (r[0], r[2]) for r in rows) + "\n")
            case("textscan-delim",
                 "fid=fopen(%s,'r'); x=textscan(fid,'%%f %%d',"
                 "'Delimiter',',','HeaderLines',1); fclose(fid);"
                 % q(p2),
                 {"x": Ecell([[np.array([r[0] for r in rows])
                               .reshape(-1, 1),
                               np.array([r[2] for r in rows],
                                        float).reshape(-1, 1)]])})
            case("textscan-collect",
                 "fid=fopen(%s,'r'); x=textscan(fid,'%%f %%d',"
                 "'Delimiter',',','HeaderLines',1,"
                 "'CollectOutput',true); fclose(fid);" % q(p2),
                 {"x": Ecell([[np.array([[r[0], r[2]]
                                         for r in rows],
                                        dtype=float)]])})
            txt = " ".join("%d" % r[2] for r in rows)
            case("textscan-char",
                 "x=textscan(%s,'%%d');" % q(txt),
                 {"x": Ecell([[np.array([r[2] for r in rows],
                                        float).reshape(-1, 1)]])})
            case("textscan-n",
                 "fid=fopen(%s,'r'); x=textscan(fid,'%%f %%s %%d',2);"
                 " fclose(fid);" % q(p),
                 {"x": Ecell([[np.array([r[0] for r in rows[:2]])
                               .reshape(-1, 1),
                               mr.CellArray([[r[1]]
                                             for r in rows[:2]]),
                               np.array([r[2] for r in rows[:2]],
                                        float).reshape(-1, 1)]])})

        # ---- readvars / importdata / detectImportOptions
        for trial in range(4):
            A = rand_mat(rng, (rng.randint(2, 7), 3))
            names = ["alpha", "beta", "gamma"]
            p = write(uniq("csv"), ",".join(names) + "\n"
                      + fmt_mat(A))
            case("readvars",
                 "[a,b,c]=readvars(%s);" % q(p),
                 {"a": E(A[:, [0]]), "b": E(A[:, [1]]),
                  "c": E(A[:, [2]])})
            case("importdata-header",
                 "s=importdata(%s); x=s.data; h=s.colheaders;"
                 % q(p),
                 {"x": E(A),
                  "h": Ecell([names])})
            case("detectopts",
                 "o=detectImportOptions(%s); x=o.VariableNames;"
                 " d=o.Delimiter;" % q(p),
                 {"x": Ecell([names]), "d": Ecell([[","]])})
            p2 = write(uniq("csv"), fmt_mat(A))
            case("importdata-numeric", "x=importdata(%s);" % q(p2),
                 {"x": E(A)})
            case("readvars-noheader",
                 "[a,b,c]=readvars(%s);" % q(p2),
                 {"a": E(A[:, [0]]), "b": E(A[:, [1]]),
                  "c": E(A[:, [2]])})
        rows = [(rng.choice(WORDS), rng.randint(0, 99))
                for _ in range(5)]
        p = write(uniq("csv"), "name,val\n" + "\n".join(
            "%s,%d" % r for r in rows) + "\n")
        case("readvars-text", "[a,b]=readvars(%s);" % q(p),
             {"a": Estring([[r[0]] for r in rows]),
              "b": E(np.array([r[1] for r in rows],
                              float).reshape(-1, 1))})
        case("delimopts",
             "o=delimitedTextImportOptions('NumVariables',3,"
             "'Delimiter',';'); x=o.NumVariables; d=o.Delimiter;",
             {"x": E([[3.0]]), "d": Ecell([[";"]])})

        # ---- dlm/csv (missing names)
        for trial in range(5):
            A = rand_mat(rng, (rng.randint(2, 6), rng.randint(2, 5)))
            p = write(uniq("csv"), fmt_mat(A))
            case("dlmread", "x=dlmread(%s,',');" % q(p),
                 {"x": E(A)})
            case("csvread", "x=csvread(%s);" % q(p), {"x": E(A)})
            if A.shape[0] > 2 and A.shape[1] > 2:
                case("dlmread-offset",
                     "x=dlmread(%s,',',1,1);" % q(p),
                     {"x": E(A[1:, 1:])})
                case("csvread-offset",
                     "x=csvread(%s,1,2);" % q(p),
                     {"x": E(A[1:, 2:])})
                case("dlmread-range",
                     "x=dlmread(%s,',',[0 1 1 2]);" % q(p),
                     {"x": E(A[0:2, 1:3])})
            p2 = uniq("csv")
            case("dlmwrite",
                 "dlmwrite(%s,%s,';'); x=dlmread(%s,';');"
                 % (q(p2), lit(A), q(p2)), {"x": E(A)})
            case("dlmwrite-prec",
                 "dlmwrite(%s,%s,'delimiter',',',"
                 "'precision','%%0.1f'); x=dlmread(%s,',');"
                 % (q(p2), lit(A), q(p2)),
                 {"x": E(np.round(A, 1))})
            case("dlmwrite-append",
                 "dlmwrite(%s,%s,','); dlmwrite(%s,%s,',',"
                 "'-append'); x=dlmread(%s,',');"
                 % (q(p2), lit(A), q(p2), lit(A[:1]), q(p2)),
                 {"x": E(np.vstack([A, A[:1]]))})
            case("csvwrite",
                 "csvwrite(%s,%s); x=csvread(%s);"
                 % (q(p2), lit(A), q(p2)), {"x": E(A)})
            case("csvwrite-offset",
                 "csvwrite(%s,%s,1,2); x=csvread(%s);"
                 % (q(p2), lit(A), q(p2)),
                 {"x": E(np.block([[np.zeros((1, 2 + A.shape[1]))],
                                   [np.zeros((A.shape[0], 2)), A]]))})

        # ---- copyfile / movefile / fileattrib / type / setenv
        for trial in range(4):
            text = "payload %s %d\n" % (rng.choice(WORDS),
                                        rng.randint(0, 999))
            src = write(uniq(), text)
            dst = uniq()
            case("copyfile",
                 "[s,m]=copyfile(%s,%s); x=fileread(%s);"
                 % (q(src), q(dst), q(dst)),
                 {"s": Ebool([[True]]), "m": Estr(""),
                  "x": Estr(text)})
            dst2 = uniq()
            case("movefile",
                 "[s,m]=movefile(%s,%s); e=exist(%s,'file');"
                 " x=fileread(%s);"
                 % (q(src), q(dst2), q(src), q(dst2)),
                 {"s": Ebool([[True]]), "m": Estr(""),
                  "e": E([[0.0]]), "x": Estr(text)})
            case("fileattrib",
                 "[s,a]=fileattrib(%s); n=a.Name; d=a.directory;"
                 " r=a.UserRead;" % q(dst),
                 {"s": Ebool([[True]]), "n": Estr(dst),
                  "d": Ebool([[False]]), "r": Ebool([[True]])})
        case("copyfile-missing",
             "[s,m]=copyfile(%s,%s); e=isempty(m);"
             % (q(BASE + "/nope374.txt"), q(uniq())),
             {"s": Ebool([[False]]), "e": Ebool([[False]])})
        case("movefile-missing",
             "[s,m]=movefile(%s,%s); e=isempty(m);"
             % (q(BASE + "/nope374.txt"), q(uniq())),
             {"s": Ebool([[False]]), "e": Ebool([[False]])})
        case("fileattrib-missing",
             "[s,a]=fileattrib(%s);" % q(BASE + "/nope374.txt"),
             {"s": Ebool([[False]])})
        case("fileattrib-dir",
             "[s,a]=fileattrib(%s); d=a.directory;" % q(BASE + "/sub"),
             {"s": Ebool([[True]]), "d": Ebool([[True]])})
        p = write(uniq(), "typed line\n")
        case("type", "type(%s); x=1;" % q(p), {"x": E([[1.0]])})
        var = "TARAZ374_" + tag.upper()
        case("setenv",
             "setenv(%s,'v%d'); x=getenv(%s);"
             % (q(var), seed % 100, q(var)),
             {"x": Estr("v%d" % (seed % 100))})

        # ---- core fopen/fprintf/fgetl/fgets/feof/ftell/fseek
        for trial in range(5):
            lines = ["%s %d" % (rng.choice(WORDS),
                                rng.randint(0, 999))
                     for _ in range(rng.randint(2, 6))]
            p = write(uniq(), "\n".join(lines) + "\n")
            case("fgetl",
                 "fid=fopen(%s,'r'); a=fgetl(fid); b=fgetl(fid);"
                 " fclose(fid);" % q(p),
                 {"a": Estr(lines[0]), "b": Estr(lines[1])})
            case("fgets",
                 "fid=fopen(%s,'r'); a=fgets(fid); fclose(fid);"
                 % q(p), {"a": Estr(lines[0] + "\n")})
            case("ftell-fseek",
                 "fid=fopen(%s,'r'); a=fgetl(fid); p=ftell(fid);"
                 " fseek(fid,0,-1); b=fgetl(fid); frewind(fid);"
                 " c=fgetl(fid); fclose(fid);" % q(p),
                 {"a": Estr(lines[0]), "b": Estr(lines[0]),
                  "c": Estr(lines[0]),
                  "p": E([[len(lines[0]) + 1.0]])})
            case("feof",
                 "fid=fopen(%s,'r'); e1=feof(fid);"
                 " while ~feof(fid), fgetl(fid); end;"
                 " e2=feof(fid); fclose(fid);" % q(p),
                 {"e1": Ebool([[False]]), "e2": Ebool([[True]])})
            vals = [rng.randint(-99, 99) for _ in range(6)]
            p2 = uniq()
            case("fprintf-recycle",
                 "fid=fopen(%s,'w'); n=fprintf(fid,'%%d ',%s);"
                 " fclose(fid); fid=fopen(%s,'r'); x=fgetl(fid);"
                 " fclose(fid);"
                 % (q(p2), lit(np.array([vals], float)), q(p2)),
                 {"x": Estr(" ".join(map(str, vals)) + " "),
                  "n": E([[len(" ".join(map(str, vals))) + 1.0]])})
            w = rng.choice(WORDS)
            case("fprintf-formats",
                 "fid=fopen(%s,'w'); fprintf(fid,"
                 "'%%05d|%%.2f|%%s|%%%%\\n',%d,%.10g,%s);"
                 " fclose(fid); fid=fopen(%s,'r'); x=fgetl(fid);"
                 " fclose(fid);"
                 % (q(p2), vals[0], vals[1] / 7.0, q(w), q(p2)),
                 {"x": Estr("%05d|%.2f|%s|%%"
                            % (vals[0], vals[1] / 7.0, w))})
        case("fopen-missing",
             "[fid,m]=fopen(%s,'r'); e=isempty(m);"
             % q(BASE + "/nope374.txt"),
             {"fid": E([[-1.0]]), "e": Ebool([[False]])})
        p = write(uniq(), "query\n")
        case("fopen-query",
             "fid=fopen(%s,'r'); [fn,perm]=fopen(fid);"
             " fclose(fid);" % q(p),
             {"fn": Estr(p), "perm": Estr("r")})
        case("fopen-all",
             "a=fopen(%s,'r'); b=fopen(%s,'r'); x=fopen('all');"
             " fclose('all');" % (q(p), q(p)),
             {"x": E([[3.0], [4.0]])})
        case("fclose-bad", "x=fclose(99);", {"x": E([[-1.0]])})

        # ---- fread/fwrite precisions
        for trial in range(4):
            raw = bytes(rng.randint(0, 255) for _ in range(24))
            p = writeb(uniq("bin"), raw)
            case("fread-uint8",
                 "fid=fopen(%s,'r'); x=fread(fid,10,'uint8');"
                 " fclose(fid);" % q(p),
                 {"x": E(np.array(list(raw[:10]), float)
                         .reshape(-1, 1))})
            case("fread-inf",
                 "fid=fopen(%s,'r'); x=fread(fid,Inf,'uint8');"
                 " fclose(fid);" % q(p),
                 {"x": E(np.array(list(raw), float)
                         .reshape(-1, 1))})
            case("fread-mat",
                 "fid=fopen(%s,'r'); x=fread(fid,[3 4],'uint8');"
                 " fclose(fid);" % q(p),
                 {"x": E(np.array(list(raw[:12]), float)
                         .reshape(3, 4, order="F"))})
            case("fread-char",
                 "fid=fopen(%s,'r'); x=fread(fid,5,'*char')';"
                 " fclose(fid);"
                 % q(write(uniq(), "abcdefghij\n")),
                 {"x": Estr("abcde")})
            i16 = [rng.randint(-30000, 30000) for _ in range(8)]
            p2 = writeb(uniq("bin"),
                        _struct.pack("<%dh" % len(i16), *i16))
            case("fread-int16",
                 "fid=fopen(%s,'r'); x=fread(fid,8,'int16');"
                 " fclose(fid);" % q(p2),
                 {"x": E(np.array(i16, float).reshape(-1, 1))})
            p3 = uniq("bin")
            case("fwrite-int16",
                 "fid=fopen(%s,'w'); n=fwrite(fid,%s,'int16');"
                 " fclose(fid); fid=fopen(%s,'r');"
                 " x=fread(fid,8,'int16'); fclose(fid);"
                 % (q(p3), lit(np.array([i16], float)), q(p3)),
                 {"n": E([[8.0]]),
                  "x": E(np.array(i16, float).reshape(-1, 1))})
            dbl = [round(rng.uniform(-99, 99), 6) for _ in range(5)]
            case("fwrite-double",
                 "fid=fopen(%s,'w'); fwrite(fid,%s,'double');"
                 " fclose(fid); fid=fopen(%s,'r');"
                 " x=fread(fid,5,'double'); fclose(fid);"
                 % (q(p3), lit(np.array([dbl])), q(p3)),
                 {"x": E(np.array(dbl).reshape(-1, 1))})

        # ---- readmatrix/writematrix/readcell/writecell/table
        for trial in range(5):
            A = rand_mat(rng, (rng.randint(2, 7), rng.randint(2, 5)))
            p = write(uniq("csv"), fmt_mat(A))
            case("readmatrix", "x=readmatrix(%s);" % q(p),
                 {"x": E(A)})
            ph = write(uniq("csv"), "a,b,c\n" + fmt_mat(A[:, :3])
                       if A.shape[1] >= 3 else fmt_mat(A))
            if A.shape[1] >= 3:
                case("readmatrix-header", "x=readmatrix(%s);"
                     % q(ph), {"x": E(A[:, :3])})
                case("readmatrix-numheader",
                     "x=readmatrix(%s,'NumHeaderLines',1);"
                     % q(ph), {"x": E(A[:, :3])})
                case("readmatrix-range",
                     "x=readmatrix(%s,'Range',[2 1 3 2]);" % q(ph),
                     {"x": E(A[0:2, 0:2])})
                case("readtable-header",
                     "t=readtable(%s); x=t.a; y=t.c;" % q(ph),
                     {"x": E(A[:, [0]]), "y": E(A[:, [2]])})
            case("readtable-noheader",
                 "t=readtable(%s); x=height(t); y=t.Var1;" % q(p),
                 {"x": E([[A.shape[0]]]), "y": E(A[:, [0]])})
            p2 = uniq("csv")
            case("writematrix",
                 "writematrix(%s,%s); x=readmatrix(%s);"
                 % (lit(A), q(p2), q(p2)), {"x": E(A)})
            case("writematrix-delim",
                 "writematrix(%s,%s,'Delimiter',';');"
                 " x=readmatrix(%s,'Delimiter',';');"
                 % (lit(A), q(p2), q(p2)), {"x": E(A)})
            case("writematrix-append",
                 "writematrix(%s,%s); writematrix(%s,%s,"
                 "'WriteMode','append'); x=readmatrix(%s);"
                 % (lit(A), q(p2), lit(A[:1]), q(p2), q(p2)),
                 {"x": E(np.vstack([A, A[:1]]))})
            case("readcell", "x=readcell(%s);" % q(p),
                 {"x": Ecell([[np.array([[A[i, j]]])
                               for j in range(A.shape[1])]
                              for i in range(A.shape[0])])})
            case("writecell",
                 "writecell({1,'a';2,'b'},%s); x=readcell(%s);"
                 % (q(p2), q(p2)),
                 {"x": Ecell([[np.array([[1.0]]), "a"],
                              [np.array([[2.0]]), "b"]])})

        # ---- path tools / exist / dir
        for trial in range(6):
            parts = [rng.choice(WORDS) for _ in range(3)]
            case("fullfile",
                 "x=fullfile(%s,%s,%s);"
                 % (q(parts[0]), q(parts[1]), q(parts[2] + ".txt")),
                 {"x": Estr("/".join(parts[:2] + [parts[2]
                                                  + ".txt"]))})
            case("fullfile-slash",
                 "x=fullfile(%s,%s);"
                 % (q(parts[0] + "/"), q("/" + parts[1])),
                 {"x": Estr(parts[0] + "/" + parts[1])})
            fp = "/%s/%s/%s.tar.gz" % tuple(parts)
            case("fileparts", "[p,n,e]=fileparts(%s);" % q(fp),
                 {"p": Estr("/" + parts[0] + "/" + parts[1]),
                  "n": Estr(parts[2] + ".tar"), "e": Estr(".gz")})
            case("fileparts-bare", "[p,n,e]=fileparts(%s);"
                 % q(parts[0]),
                 {"p": Estr(""), "n": Estr(parts[0]),
                  "e": Estr("")})
        case("fileparts-trail",
             "[p,n,e]=fileparts('/a/b/');",
             {"p": Estr("/a"), "n": Estr("b"), "e": Estr("")})
        case("filesep-pathsep", "x=filesep; y=pathsep;",
             {"x": Estr("/"), "y": Estr(":")})
        case("tempdir", "x=tempdir;", {"x": Estr("/tmp")})
        case("tempname-dir",
             "x=tempname(%s); y=startsWith(x,%s);"
             % (q(BASE + "/sub"), q(BASE + "/sub/")),
             {"y": Ebool([[True]])})
        pf = write(uniq(), "x\n")
        case("exist-codes",
             "a=exist(%s); b=exist(%s); c=exist('sin');"
             " d=exist(%s,'file'); e=exist(%s,'dir');"
             " f=exist('sin','builtin'); g=exist(%s,'file');"
             % (q(pf), q(BASE + "/sub"), q(pf), q(BASE + "/sub"),
                q(BASE + "/sub")),
             {"a": E([[2.0]]), "b": E([[7.0]]), "c": E([[5.0]]),
              "d": E([[2.0]]), "e": E([[7.0]]), "f": E([[5.0]]),
              "g": E([[7.0]])})
        case("exist-class", "x=exist('double','class');",
             {"x": E([[8.0]])})
        case("isfile-isfolder",
             "a=isfile(%s); b=isfolder(%s); c=isfile(%s);"
             " d=isfolder(%s);"
             % (q(pf), q(BASE + "/sub"), q(BASE + "/sub"), q(pf)),
             {"a": Ebool([[True]]), "b": Ebool([[True]]),
              "c": Ebool([[False]]), "d": Ebool([[False]])})
        case("dir-pattern",
             "d=dir(%s); n=numel(d); a=d(1).name; b=d(1).bytes;"
             " c=d(1).isdir;" % q(BASE + "/sub/*.txt"),
             {"n": E([[1.0]]), "a": Estr("one.txt"),
              "b": E([[4.0]]), "c": Ebool([[False]])})
        case("dir-folder",
             "d=dir(%s); n=numel(d);" % q(BASE + "/sub"),
             {"n": E([[5.0]])})  # . .. one.txt two.csv inner

        # ---- mkdir/rmdir/delete/cd/pwd
        d1 = uniq("dir")
        case("mkdir-rmdir",
             "[s,m]=mkdir(%s); e=isfolder(%s); [s2,m2]=rmdir(%s);"
             " e2=isfolder(%s);" % (q(d1), q(d1), q(d1), q(d1)),
             {"s": E([[1.0]]), "e": Ebool([[True]]),
              "s2": E([[1.0]]), "e2": Ebool([[False]])})
        case("mkdir-existing",
             "[s,m]=mkdir(%s); e=isempty(m);" % q(BASE + "/sub"),
             {"s": E([[1.0]]), "e": Ebool([[False]])})
        case("rmdir-nonempty",
             "[s,m]=rmdir(%s); e=isempty(m);" % q(BASE + "/sub"),
             {"s": E([[0.0]]), "e": Ebool([[False]])})
        pf2 = write(uniq(), "gone\n")
        case("delete-file",
             "delete(%s); x=exist(%s,'file');" % (q(pf2), q(pf2)),
             {"x": E([[0.0]])})
        case("delete-missing",
             "delete(%s); x=1;" % q(BASE + "/nope374.txt"),
             {"x": E([[1.0]])})
        case("cd-pwd",
             "cd(%s); x=pwd; cd(%s);"
             % (q(BASE + "/sub"), q(os.getcwd())),
             {"x": Estr(BASE + "/sub")})

        # ---- save/load
        A = rand_mat(rng, (3, 4))
        pm = uniq("mat")
        case("save-load",
             "a=%s; save(%s,'a'); clear a; load(%s); x=a;"
             % (lit(A), q(pm), q(pm)), {"x": E(A)})
        case("load-struct",
             "a=%s; b=7; save(%s,'a','b'); s=load(%s); x=s.a;"
             " y=s.b;" % (lit(A), q(pm), q(pm)),
             {"x": E(A), "y": E([[7.0]])})
        pa = write(uniq("txt"), fmt_mat(A, delim=" "))
        case("load-ascii", "x=load(%s);" % q(pa), {"x": E(A)})
        case("save-ascii",
             "a=%s; save(%s,'a','-ascii'); x=load(%s);"
             % (lit(A), q(pa), q(pa)), {"x": E(A)})

    # ---- invalid inputs (one element each, EvalError required)
    nope = q(BASE + "/nope374.txt")
    for src in [
            "x=fileread(%s);" % nope,
            "x=readlines(%s);" % nope,
            "x=readvars(%s);" % nope,
            "x=importdata(%s);" % nope,
            "x=dlmread(%s,',');" % nope,
            "x=csvread(%s);" % nope,
            "x=detectImportOptions(%s);" % nope,
            "type(%s);" % nope,
            "x=fscanf(99,'%%d');",
            "x=textscan(99,'%%f');",
            "x=textscan('1 2','%%z');",
            "fid=fopen(%s,'r'); x=fscanf(fid,'%%z'); fclose(fid);"
            % q(write(uniq(), "1 2\n")),
            "writelines({'a'},%s,'Bogus',1);" % q(uniq()),
            "readlines(%s,'EmptyLineRule','bogus');"
            % q(write(uniq(), "a\n")),
            "x=dlmread(%s,',',-1,0);"
            % q(write(uniq("csv"), "1,2\n")),
            "copyfile();",
            "x=fileattrib();",
            "setenv('ONLYNAME');",
            "x=readmatrix(%s);" % nope,
            "fid=fopen(%s,'bogus');" % q(write(uniq(), "a\n")),
            "x=fread(99,1,'uint8');",
            "x=fgetl(99);",
            "cd(%s);" % nope,
            "x=load(%s);" % nope,
    ]:
        case("invalid", src, invalid=True)




def run():
    build()
    total = bad = 0
    by_section, examples = {}, {}
    for c in CASES:
        if c["invalid"]:
            total += 1
            try:
                mr.run_source(c["src"])
                ok = False
            except mr.EvalError:
                ok = True
            except Exception:
                ok = False
            if not ok:
                bad += 1
                by_section[c["section"]] = \
                    by_section.get(c["section"], 0) + 1
                examples.setdefault(c["section"], c["src"])
            continue
        err = ""
        try:
            env = mr.run_source(c["src"]).env
            got = {k: canon(env[k]) for k in c["expect"]}
        except Exception as e:
            got, err = None, "%s: %s" % (type(e).__name__, e)
        for k, want in c["expect"].items():
            total += len(want)
            if got is None:
                miss = len(want)
            else:
                g = got[k]
                miss = sum(1 for a, b in zip(g, want) if a != b) \
                    + abs(len(g) - len(want))
            if miss:
                bad += miss
                by_section[c["section"]] = \
                    by_section.get(c["section"], 0) + miss
                examples.setdefault(
                    c["section"],
                    "%s var %s %s" % (c["src"][:130], k, err))
    print("fileio fuzz374: %d/%d elements mismatched, %d cases"
          % (bad, total, len(CASES)))
    for s in sorted(by_section):
        print("  %-22s %6d  e.g. %s" % (s, by_section[s],
                                        examples[s][:220]))
    return bad, total


if __name__ == "__main__":
    sys.exit(0 if run()[0] == 0 else 1)
