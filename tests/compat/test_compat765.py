#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 765 External Interfaces compatibility
(Lane 1).

Addresses D1-D8 of fuzz762-fa.md in ext_compat765.py:
4 documented new names (actxcontrol, actxcontrollist,
propedit, setdatatype; absence verified against
mr.BUILTINS before building, total 6149 at the check)
and 54 overrides (the 40 step-762 names, 12 generic
object names, and getfield/setfield delegating for
non-External-Interfaces inputs, including step-761 VR
objects).  Contracts from official MathWorks pages:
libisloaded(libname) sees a loaded library by name and
unloadlibrary(libname), calllib(libname,...) and
libfunctions(libname) accept the loaded name;
setdatatype(p,datatype[,dims]); javaaddpath(dpath,
'-end') persists in the dynamic class path,
javaclasspath('-dynamic') returns it,
javaclasspath(dpath) sets it and javarmpath removes;
java.util.ArrayList add/remove/clear/isEmpty/contains/
indexOf, java.lang.String toUpperCase/toLowerCase/
trim/substring/equals/startsWith/endsWith/replace and
java.lang.Math cbrt/log10/atan2/toRadians/toDegrees;
registerevent(h,'Open',handler) mutates the COM object
in place, actxcontrol(progID,position),
actxcontrollist, propedit(h); pyrun with import math;
mexhost creates a host process and terminate(pe) ends
the Python process.  7 pins removed from test_fuzz762
(D1-D7), 1 remains (D8 dotted NET.addAssembly / py.* /
matlab.mex.MexHost, plain addassembly not invented).
A real C library, JVM, COM/.NET runtime, Python
interpreter and MEX compiler cannot exist here;
remainders are pinned expectedFailure below, never
claimed closed.
"""
import math
import os
import random
import tempfile
import unittest

import numpy as np

import mr

NEW = "actxcontrol actxcontrollist propedit setdatatype".split()
OVERRIDES = (
    "loadlibrary unloadlibrary calllib libfunctions "
    "libfunctionsview libisloaded libpointer libstruct "
    "isjava javaaddpath javaArray javachk javaclasspath "
    "javaMethod javaMethodEDT javaObject javaObjectEDT "
    "javarmpath usejava jenv JavaEnvironment actxserver "
    "actxGetRunningServer eventlisteners registerevent "
    "unregisterevent iscom isevent isinterface "
    "dotnetenv NETEnvironment pyenv pyrun pyrunfile "
    "pyargs PythonEnvironment terminate mex mexext "
    "mexhost class isa isobject properties methods get "
    "set isvalid eq ne delete copyobj getfield "
    "setfield").split()
REJECTED = ("actxControl actxcontrolList propEdit "
            "setDataType addassembly actxcontrolselect "
            "LoadLibrary callLib javaobject pyEnv mexExt "
            "dotnetEnv").split()


def env(src):
    return mr.run_source(src).env


def val(e, k="s"):
    return np.asarray(e[k], dtype=float).ravel()


def fmt(v):
    return "[" + " ".join(repr(float(x)) for x in v) + "]"


def java_hash_ref(s):
    h = 0
    for c in s:
        h = (31 * h + ord(c)) & 0xFFFFFFFF
    return h - 2 ** 32 if h >= 2 ** 31 else h


def align_ref(sizes_aligns):
    offsets, offset, max_align, raw = [], 0, 1, 0
    for size, align in sizes_aligns:
        max_align = max(max_align, align)
        offset = math.ceil(offset / align) * align
        offsets.append(offset)
        raw += size
        offset += size
    total = math.ceil(offset / max_align) * max_align
    return offsets, total, total - raw


class TestCompat765(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NEW), 4)
        self.assertEqual(len(OVERRIDES), 54)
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

    def test_d1_object_class_protocol(self):
        e = env("lib=loadlibrary('d1_765');"
                " s=class(lib); unloadlibrary(lib);")
        self.assertEqual(e["s"], "ExtLibrary")
        e = env(
            "o=javaObject('java.util.ArrayList',1,2);"
            " h=actxserver('Excel.Application');"
            " p=libpointer('int16',[1 2]);"
            " s=[strcmp(class(o),'java.util.ArrayList')"
            " strcmp(class(h),'COM.Excel_Application')"
            " strcmp(class(p),'ExtLibPointer')"
            " isa(o,'java.util.ArrayList')"
            " isa(h,'COMObject') isobject(p)"
            " numel(properties(p))>5"
            " numel(methods(h))>10 eq(p,p) ne(p,h)"
            " isvalid(p) p.Simulated];")
        np.testing.assert_allclose(
            val(e), [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1])
        # copyobj independent, delete/isvalid
        e = env(
            "p=libpointer('int16',[1 2]); q=copyobj(p);"
            " q.Value=[9 9];"
            " s=[p.Value q.Value p.Address~=q.Address"
            " isvalid(q)]; delete(q);"
            " s=[s isvalid(q)];")
        np.testing.assert_allclose(
            val(e), [1, 2, 9, 9, 1, 1, 0])
        # get/set/getfield/setfield on a pointer
        e = env(
            "p=libpointer('int16',[1 2]);"
            " set(p,'Value',[5 6]);"
            " setfield(p,'Value',[7 8]);"
            " s=[get(p,'Value') getfield(p,'ByteSize')"
            " numel(set(p))];")
        np.testing.assert_allclose(val(e), [7, 8, 4, 1])
        with self.assertRaises(Exception):
            env("p=libpointer('int16',[1]);"
                " p.Address=1; s=1;")
        with self.assertRaises(Exception):
            env("p=libpointer('int16',[1]);"
                " p.Bogus=1; s=1;")

    def test_d2_library_registry(self):
        e = env(
            "lib=loadlibrary('d2_765','d2_765.h',"
            "'alias','d2alias');"
            " s=[libisloaded('d2_765')"
            " libisloaded('d2alias')"
            " calllib('d2alias','addDouble',2,3)"
            " libfunctions('d2_765').NumFunctions];"
            " unloadlibrary('d2alias');"
            " s=[s libisloaded('d2_765') lib.Loaded];")
        np.testing.assert_allclose(
            val(e), [1, 1, 5, 8, 0, 0])
        with self.assertRaises(Exception):
            env("s=calllib('never765','addDouble',1,2);")
        with self.assertRaises(Exception):
            env("unloadlibrary('never765'); s=1;")

    def test_d3_pointer_address_setdatatype(self):
        e = env(
            "p=libpointer('double',[40000 2]);"
            " st=libstruct('c_struct',"
            "struct('a',1,'b',2),"
            "'Types',{'int8','double'});"
            " s=[p.Address>0 st.Address>0"
            " p.Address~=st.Address];"
            " setdatatype(p,'int16');"
            " s=[s p.Value p.ByteSize];"
            " p.Value=[70000 1];"
            " s=[s p.Value];")
        np.testing.assert_allclose(
            val(e), [1, 1, 1, -25536, 2, 4, 4464, 1])
        # setdatatype dims, column-major reshape
        e = env(
            "p=libpointer('double',[1 2 3 4]);"
            " setdatatype(p,'double',[2 2]);"
            " s=[p.Value(2,1) p.Value(1,2)];")
        np.testing.assert_allclose(val(e), [2, 3])
        # addDoubleRef mutates the pointer in place
        e = env(
            "lib=loadlibrary('d3_765');"
            " p=libpointer('double',3);"
            " r=calllib(lib,'addDoubleRef',p);"
            " s=[r p.Value]; unloadlibrary(lib);")
        np.testing.assert_allclose(val(e), [6, 6])
        # null pointer stays null
        e = env("p=libpointer('double');"
                " s=[p.IsNull p.Address];"
                " p.Value=[1]; s=[s p.IsNull p.Address>0];")
        np.testing.assert_allclose(val(e), [1, 0, 0, 1])

    def test_d4_java_classpath_methods(self):
        e = env(
            "p0=javaclasspath('-dynamic');"
            " javaaddpath('d4_765.jar','-end');"
            " p1=javaclasspath('-dynamic');"
            " javarmpath('d4_765.jar');"
            " p2=javaclasspath('-dynamic');"
            " s=[p1.NumEntries-p0.NumEntries"
            " p2.NumEntries-p0.NumEntries];")
        np.testing.assert_allclose(val(e), [1, 0])
        # javaclasspath(dpath) sets the dynamic path
        e = env(
            "p0=javaclasspath('-dynamic');"
            " cp=javaclasspath({'d4a_765.jar',"
            "'d4b_765.jar'});"
            " p1=javaclasspath('-dynamic');"
            " s=[cp.NumEntries p1.NumEntries];"
            " javarmpath('d4a_765.jar');"
            " javarmpath('d4b_765.jar');")
        np.testing.assert_allclose(val(e), [2, 2])
        # ArrayList in-place methods + method syntax
        e = env(
            "lst=javaObject('java.util.ArrayList',1,2);"
            " lst.add(3); a=lst.size();"
            " r=javaMethod('remove',lst,0);"
            " s=[a r lst.Size lst.get(0)"
            " javaMethod('contains',lst,3)"
            " javaMethod('indexOf',lst,3)"
            " javaMethod('isEmpty',lst)];"
            " lst.clear(); s=[s lst.Size"
            " javaMethod('isEmpty',lst)];")
        np.testing.assert_allclose(
            val(e), [3, 1, 2, 2, 1, 1, 0, 0, 1])
        # String methods, zero-based substring
        e = env(
            "o=javaObject('java.lang.String',' AbC ');"
            " s=[strcmp(o.trim(),'AbC')"
            " strcmp(javaMethod('toUpperCase',o),' ABC ')"
            " strcmp(o.substring(1,4),'AbC')"
            " strcmp(javaMethod('replace',o,'b','X'),"
            "' AXC ')"
            " javaMethod('startsWith',o,' Ab')"
            " javaMethod('indexOf',o,'C')];")
        np.testing.assert_allclose(
            val(e), [1, 1, 1, 1, 1, 3])
        # Math expansion
        e = env(
            "s=[javaMethod('cbrt','java.lang.Math',27)"
            " javaMethod('log10','java.lang.Math',1000)"
            " javaMethod('atan2','java.lang.Math',1,1)"
            " javaMethod('toRadians','java.lang.Math',"
            "180)];")
        np.testing.assert_allclose(
            val(e), [3, 3, math.pi / 4, math.pi],
            rtol=1e-12, atol=1e-12)

    def test_d5_com_in_place_new_names(self):
        e = env(
            "h=actxserver('Excel.Application');"
            " registerevent(h,'Open','handler');"
            " a=h.NumEvents;"
            " registerevent(h,{'Close','handler';"
            "'Activate','handler'});"
            " b=h.NumEvents;"
            " unregisterevent(h,'Open');"
            " s=[a b h.NumEvents"
            " eventlisteners(h).NumEvents];")
        np.testing.assert_allclose(val(e), [1, 3, 2, 2])
        e = env(
            "c=actxcontrol('MSFlexGridLib.MSFlexGrid',"
            "[0 0 200 100]); c.Position=[1 2 3 4];"
            " l=actxcontrollist(); p=propedit(c);"
            " s=[c.IsControl c.Position l.NumControls"
            " p.Opened iscom(c)];")
        np.testing.assert_allclose(
            val(e), [1, 1, 2, 3, 4, 6, 1, 1])
        # running-server attach returns the same object
        e = env(
            "h1=actxserver('Acme765.Application');"
            " h2=actxGetRunningServer("
            "'Acme765.Application');"
            " s=[eq(h1,h2) h2.Attached];")
        np.testing.assert_allclose(val(e), [1, 1])
        with self.assertRaises(Exception):
            env("h=actxserver('Excel.Application');"
                " unregisterevent(h,'Open'); s=1;")

    def test_d6_pyrun_math_pyrunfile(self):
        e = env(
            "out=pyrun('import math; "
            "y = math.sqrt(4) + math.pi; "
            "z = sum([1, 2, 3]) + len([4, 5])',"
            "'y','z'); s=[out.y out.z];")
        np.testing.assert_allclose(
            val(e), [2 + math.pi, 8],
            rtol=1e-12, atol=1e-12)
        e = env(
            "out=pyrun('from math import hypot; "
            "y = hypot(3, 4); y += 1; "
            "w = max(2, 9) if y > 5 else 0','y','w');"
            " s=[out.y out.w];")
        np.testing.assert_allclose(val(e), [6, 9])
        for src in (
                "out=pyrun('import os; y = 1','y');"
                " s=out.y;",
                "out=pyrun('y = __import__(1)','y');"
                " s=out.y;",
                "out=pyrun('y = open(1)','y'); s=out.y;"):
            with self.assertRaises(Exception, msg=src):
                env(src)
        # pyrunfile really reads and runs an existing file
        fd, path = tempfile.mkstemp(suffix=".py")
        try:
            with os.fdopen(fd, "w") as fh:
                fh.write("import math\n"
                         "y = math.sqrt(16)\n"
                         "z = y + 1\n")
            e = env(f"r=pyrunfile('{path}','y','z');"
                    " s=[r.Executed r.y r.z];")
            np.testing.assert_allclose(val(e), [1, 4, 5])
        finally:
            os.unlink(path)
        # terminate in place
        e = env("pe=pyenv(); terminate(pe);"
                " s=[pe.Terminated"
                " strcmp(pe.Status,'terminated')];")
        np.testing.assert_allclose(val(e), [1, 1])

    def test_d7_mexhost_pid(self):
        e = env(
            "h1=mexhost(); h2=mexhost('worker');"
            " s=[h1.ProcessId>0 h2.ProcessId>0"
            " h1.ProcessId~=h2.ProcessId"
            " strcmp(h1.Status,'running')"
            " strcmp(class(h1),'MexHost') isvalid(h1)];"
            " delete(h1); s=[s isvalid(h1)];")
        np.testing.assert_allclose(
            val(e), [1, 1, 1, 1, 1, 1, 0])

    def test_d8_dotted_catalogue(self):
        # dotted APIs stay absent; no plain invention
        for n in ("addassembly", "actxcontrolselect"):
            self.assertNotIn(n, mr.BUILTINS)

    def test_delegation_non_ext(self):
        e = env("s=class(1);")
        self.assertEqual(e["s"], "double")
        e = env("s=[isa(1,'double') isobject(1)];")
        np.testing.assert_allclose(val(e), [1, 0])
        e = env("t=setfield(struct('a',1),'b',2);"
                " s=[getfield(t,'a') t.b];")
        np.testing.assert_allclose(val(e), [1, 2])
        # step-761 VR objects still route to their owner
        e = env("w=vrworld('d765.wrl','new');"
                " s=[strcmp(class(w),'vrworld')"
                " isa(w,'vrworld') isobject(w)];")
        np.testing.assert_allclose(val(e), [1, 1, 1])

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

        for seed in (765, 1765, 2765):
            rng = random.Random(seed)
            for case in range(60):
                libname = f"lib765_{seed}_{case}"
                alias = f"alias765_{seed}_{case}"
                jar = f"j765_{seed}_{case}.jar"
                ptr_vals = [rng.uniform(-70000, 70000)
                            for _ in range(3)]
                ptr_ref = np.trunc(ptr_vals) \
                    .astype(np.int16).astype(float)
                ptr8_ref = np.trunc(ptr_ref) \
                    .astype(np.int8).astype(float)
                a8 = rng.uniform(-200, 200)
                b64 = rng.uniform(-5, 5)
                c16 = [rng.uniform(-40000, 40000)
                       for _ in range(2)]
                offsets, total, padding = align_ref(
                    [(1, 1), (8, 8), (4, 2)])
                struct_vals = [
                    float(np.trunc([a8]).astype(np.int8)[0]),
                    b64,
                    *np.trunc(c16).astype(np.int16)
                    .astype(float)]
                word = "".join(rng.choice("abcXYZ09")
                               for _ in range(6))
                elems = [rng.uniform(-9, 9)
                         for _ in range(3)]
                extra = rng.uniform(-9, 9)
                alpha = rng.uniform(0.5, 5)
                beta = rng.uniform(-5, 5)
                gamma = rng.uniform(-5, 5)
                pos = [rng.uniform(0, 100)
                       for _ in range(4)]
                src = (
                    f"lib=loadlibrary('{libname}',"
                    f"'{libname}.h','alias','{alias}');"
                    f"p=libpointer('int16',"
                    f"{fmt(ptr_vals)});"
                    f"st=libstruct('c_struct',"
                    f"struct('a',{a8!r},'b',{b64!r},"
                    f"'c',{fmt(c16)}),"
                    f"'Types',{{'int8','double','int16'}});"
                    f"o=javaObject('java.lang.String',"
                    f"'{word}');"
                    f"lst=javaObject('java.util.ArrayList',"
                    f"{elems[0]!r},{elems[1]!r},"
                    f"{elems[2]!r});"
                    f"lst.add({extra!r});"
                    f"gone=javaMethod('remove',lst,0);"
                    f"p0=javaclasspath('-dynamic');"
                    f"javaaddpath('{jar}','-end');"
                    f"p1=javaclasspath('-dynamic');"
                    f"javarmpath('{jar}');"
                    f"p2=javaclasspath('-dynamic');"
                    f"h=actxserver('Excel.Application');"
                    f"registerevent(h,'Open','handler');"
                    f"ev1=h.NumEvents;"
                    f"unregisterevent(h,'Open');"
                    f"host=mexhost();"
                    f"ctl=actxcontrol("
                    f"'MSFlexGridLib.MSFlexGrid',"
                    f"{fmt(pos)});"
                    f"out=pyrun('import math; "
                    f"y = math.hypot({alpha!r}, {beta!r})"
                    f" + math.floor({gamma!r}); "
                    f"z = sum([{alpha!r}, {beta!r}, "
                    f"{gamma!r}])','y','z');"
                    f"setdatatype(p,'int8');"
                    f"s=[libisloaded('{libname}')"
                    f" libisloaded('{alias}')"
                    f" calllib('{alias}','addDouble',"
                    f"{alpha!r},{beta!r})"
                    f" strcmp(class(lib),'ExtLibrary')"
                    f" p.Value p.ByteSize p.Address>0"
                    f" st.FieldOffsets st.ByteSize"
                    f" st.PaddingBytes st.Values"
                    f" st.Address>0 p.Address~=st.Address"
                    f" o.HashCode o.Length"
                    f" strcmp(o.substring(1,4),"
                    f"'{word[1:4]}')"
                    f" strcmp(javaMethod('toUpperCase',o),"
                    f"'{word.upper()}')"
                    f" lst.Size lst.ArgSum lst.get(0) gone"
                    f" javaMethod('cbrt','java.lang.Math',"
                    f"{alpha ** 3!r})"
                    f" javaMethod('log10','java.lang.Math',"
                    f"{10 ** alpha!r})"
                    f" javaMethod('atan2','java.lang.Math',"
                    f"{beta!r},{alpha!r})"
                    f" p1.NumEntries-p0.NumEntries"
                    f" p2.NumEntries-p0.NumEntries"
                    f" ev1 h.NumEvents host.ProcessId>0"
                    f" ctl.Position out.y out.z];"
                    f"unloadlibrary('{alias}');"
                    f"s=[s libisloaded('{libname}')];")
                e = env(src)
                check(val(e), [
                    1, 1, alpha + beta, 1,
                    *ptr8_ref, 3, 1,
                    *offsets, total, padding,
                    *struct_vals, 1, 1,
                    java_hash_ref(word), len(word), 1, 1,
                    3, sum(elems[1:]) + extra, elems[1],
                    elems[0],
                    alpha, alpha, math.atan2(beta, alpha),
                    1, 0, 1, 0, 1,
                    *pos,
                    math.hypot(alpha, beta)
                    + math.floor(gamma),
                    alpha + beta + gamma,
                    0])
                cases += 1
        print(f"fuzz765 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertEqual(cases, 180)
        self.assertGreaterEqual(elements, 3000)

    # ---- remainders (expectedFailure) ----

    @unittest.expectedFailure
    def test_pin_real_c_library(self):
        # documented loadlibrary reads a real header and
        # errors on a missing library; simulated opens
        with self.assertRaises(Exception):
            env("lib=loadlibrary('doesnotexist765',"
                "'doesnotexist765.h'); s=1;")

    @unittest.expectedFailure
    def test_pin_notfound_first_output(self):
        # documented first output is the notfound struct;
        # simulated first output is the library object
        e = env("[nf,w]=loadlibrary('pin765lib');"
                " s=nf.NumFunctions;"
                " unloadlibrary('pin765lib');")
        self.assertEqual(val(e)[0], 0)

    @unittest.expectedFailure
    def test_pin_real_jvm_class(self):
        # documented javaObject errors on an unknown
        # class; simulated accepts any class name
        with self.assertRaises(Exception):
            env("o=javaObject('com.example.Nope765');"
                " s=1;")

    @unittest.expectedFailure
    def test_pin_com_native_handle(self):
        # documented COM object wraps a native Windows
        # handle; simulated object has none
        e = env("h=actxserver('Excel.Application');"
                " s=h.NativeHandle;")
        self.assertGreater(val(e)[0], 0)

    @unittest.expectedFailure
    def test_pin_pyrun_full_python(self):
        # documented pyrun executes full Python incl.
        # import os; simulated subset is math-only
        e = env("out=pyrun('import os; "
                "y = os.getpid()','y'); s=out.y;")
        self.assertGreater(val(e)[0], 0)

    @unittest.expectedFailure
    def test_pin_pyenv_persistent(self):
        # documented pyenv setting persists for the
        # session; simulated pyenv is stateless
        e = env("pyenv('ExecutionMode','OutOfProcess');"
                " s=strcmp(pyenv().ExecutionMode,"
                "'OutOfProcess');")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_mex_compile(self):
        # documented mex compiles a real binary file;
        # simulated build writes nothing
        e = env("b=mex('timestwo.c');"
                " s=b.NativeBinary;")
        self.assertGreater(val(e)[0], 0)

    @unittest.expectedFailure
    def test_pin_dotted_net_api(self):
        # documented .NET loading is NET.addAssembly
        # (dotted); no such API exists here (D8)
        e = env("s=addassembly('System');")
        self.assertIn("s", e)


if __name__ == "__main__":
    unittest.main()
