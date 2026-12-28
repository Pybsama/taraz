import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 394 cell/struct fuzz (first pass).

fuzz394_cellstruct.py: 2,961 cases, 15,723 elements, three seeds
(394394, 2718, 42) vs independent Python semantics and the
MathWorks contract; 3,858 mismatched before, 3,783 after adding
the two missing documented names celldisp and cellplot (builtins
3052 -> 3054, delta exactly their 75 elements).  Remaining
catalogue D1-D15 in fuzz394-fa.md was pinned here as
expectedFailure; step 397 (ext_compat397) closed all of
D1-D15, the pins are removed, and the fuzzer now reads
0/15723.
"""
import unittest

import mr


def env(src):
    return mr.run_source(src).env


def val(src):
    return env(src)["x"]


class TestCelldispCellplot394(unittest.TestCase):
    def test_exist_and_output(self):
        e = env("a=exist('celldisp');b=exist('cellplot');")
        self.assertEqual(e["a"][0, 0], 5)
        self.assertEqual(e["b"][0, 0], 5)
        out = "\n".join(mr.run_source(
            "C={69,'ab'};celldisp(C);").output)
        self.assertIn("69", out)
        self.assertIn("ab", out)
        out = "\n".join(mr.run_source(
            "celldisp({1},'mycell');").output)
        self.assertIn("mycell{1}", out)
        # nested cells recurse with chained labels
        out = "\n".join(mr.run_source(
            "celldisp({{7}});").output)
        self.assertIn("7", out)

    def test_cellplot_and_invalid(self):
        self.assertEqual(val("cellplot({1,2});x=1;")[0, 0], 1)
        for src in ("celldisp(1);", "cellplot(1);",
                    "celldisp({1},2);", "cellplot();"):
            with self.assertRaises(mr.EvalError):
                env(src)

    def test_family_spot(self):
        self.assertEqual(
            val("x=cellfun(@(v) v*2,{1,2,3});").ravel().tolist(),
            [2.0, 4.0, 6.0])
        e = env("x=structfun(@(v) v*2,struct('a',1,'b',3),"
                "'UniformOutput',false);")
        self.assertEqual(e["x"].data[0][0]["b"][0, 0], 6.0)
        e = env("[a,b]=deal(7);")
        self.assertEqual((e["a"][0, 0], e["b"][0, 0]), (7.0, 7.0))
        e = env("s=orderfields(struct('b',1,'a',2));"
                "x=fieldnames(s);")
        self.assertEqual([r[0] for r in e["x"].data], ["a", "b"])
        self.assertEqual(
            val("x=full(spfun(@(v) v.^2,sparse([2 0;0 3])));")
            .tolist(), [[4.0, 0.0], [0.0, 9.0]])
        self.assertTrue(val("x=iscellstr({'a','b'});")[0, 0])
        self.assertEqual(
            val("x=cell2mat({[1 2],[3 4]});").ravel().tolist(),
            [1.0, 2.0, 3.0, 4.0])


class TestDefects394(unittest.TestCase):
    def test_d1_cellfun_string_names(self):
        self.assertEqual(
            val("x=cellfun('prodofsize',{[1 2;3 4],[]});")
            .ravel().tolist(), [4.0, 0.0])
        self.assertEqual(
            val("x=cellfun('size',{[1 2;3 4]},1);")[0, 0], 2.0)
        self.assertEqual(
            val("x=cellfun('isclass',{1,'a'},'double');")
            .ravel().tolist(), [True, False])
        self.assertTrue(val("x=cellfun('isreal',{'a',1});")[0, 0])

    def test_d2_error_handler(self):
        self.assertEqual(
            val("x=cellfun(@(v) v*2,{1,'t',3},'ErrorHandler',"
                "@(s,v) -s.index);").ravel().tolist(),
            [2.0, -2.0, 6.0])
        self.assertEqual(
            val("x=structfun(@(v) v*2,struct('a',1),"
                "'ErrorHandler',@(s,v) 0);")[0, 0], 2.0)
        self.assertEqual(
            val("w=[10 20 30];x=arrayfun(@(v) w(v),[1 9],"
                "'ErrorHandler',@(s,v) -s.index);")
            .ravel().tolist(), [10.0, -2.0])

    def test_d3_multiple_outputs(self):
        e = env("[a,b]=cellfun(@size,{[1 2],[1;2;3]});")
        self.assertEqual(e["a"].ravel().tolist(), [1.0, 3.0])
        self.assertEqual(e["b"].ravel().tolist(), [2.0, 1.0])
        e = env("[a,b]=arrayfun(@(v) deal(v,v*2),[1 2]);")
        self.assertEqual(e["b"].ravel().tolist(), [2.0, 4.0])
        e = env("[a,b]=structfun(@size,struct('a',[1 2]));")
        self.assertEqual(e["b"][0, 0], 2.0)

    def test_d4_structfun_column(self):
        x = val("x=structfun(@(v) v*2,struct('a',1,'b',3));")
        self.assertEqual(x.shape, (2, 1))
        self.assertEqual(x.ravel().tolist(), [2.0, 6.0])

    def test_d5_arrayfun_struct_input(self):
        self.assertEqual(
            val("x=arrayfun(@(s) mean(s.f),"
                "struct('f',{[1 2],[3]}));").ravel().tolist(),
            [1.5, 3.0])

    def test_d6_num2cell_forms(self):
        e = env("x=num2cell([1 2;3 4],[1 2]);")
        self.assertEqual(e["x"].shape, (1, 1))
        e = env("x=num2cell('abc');")
        self.assertEqual([c for c in e["x"].data[0]],
                         ["a", "b", "c"])
        e = env("x=num2cell(struct('a',{1,2}));")
        self.assertEqual(e["x"].shape, (1, 2))

    def test_d7_cellstr_size_and_trim(self):
        e = env("x=cellstr({'a','bb'});")
        self.assertEqual(e["x"].shape, (1, 2))
        e = env("x=cellstr(string({'a','bb'}));")
        self.assertEqual(e["x"].shape, (1, 2))
        e = env("x=cellstr('ab   ');")
        self.assertEqual(e["x"].data[0][0], "ab")

    def test_d8_getfield_setfield_indexed(self):
        self.assertEqual(
            val("x=getfield(struct('a',{10,20}),{2},'a');")[0, 0],
            20.0)
        self.assertEqual(
            val("s=setfield(struct('a',{10,20}),{2},'a',99);"
                "x=s(2).a;")[0, 0], 99.0)
        self.assertEqual(
            val("x=getfield(struct('a',{{10,20}}),'a',{2});")[0, 0],
            20.0)

    def test_d9_isfield_string_array(self):
        self.assertEqual(
            val("x=isfield(struct('a',1),string({'a','z'}));")
            .ravel().tolist(), [True, False])

    def test_d10_struct2cell_mxn(self):
        e = env("s=struct('a',{1,2;3,4},'b',{5,6;7,8});"
                "x=struct2cell(s);y=size(x);")
        self.assertEqual(e["y"].ravel().tolist(), [2.0, 2.0, 2.0])

    def test_d11_cell_nd(self):
        self.assertEqual(
            val("x=size(cell(2,2,2));").ravel().tolist(),
            [2.0, 2.0, 2.0])
        self.assertEqual(
            val("x=size(cell([2 3 2]));").ravel().tolist(),
            [2.0, 3.0, 2.0])

    def test_d12_empty_shapes(self):
        self.assertEqual(
            val("x=size(fieldnames(struct()));").ravel().tolist(),
            [0.0, 1.0])
        self.assertEqual(
            val("x=size(cellfun(@(v) v,cell(0,3)));")
            .ravel().tolist(), [0.0, 3.0])
        self.assertEqual(
            val("x=size(struct2cell(struct()));").ravel().tolist(),
            [0.0, 1.0])
        self.assertEqual(
            val("x=size(mat2cell(zeros(0,3),[],[1 2]));")
            .ravel().tolist(), [0.0, 2.0])

    def test_d13_spfun_all_zero(self):
        self.assertEqual(
            val("x=full(spfun(@(v) 0,sparse([1 0;0 3])));")
            .tolist(), [[0.0, 0.0], [0.0, 0.0]])

    def test_d14_cellfun_char_output(self):
        self.assertEqual(val("x=cellfun(@(v) 'a',{1,2});"), "aa")

    def test_d15_cell2mat_empty_and_leak(self):
        self.assertEqual(
            val("x=size(cell2mat({[],[]}));").ravel().tolist(),
            [0.0, 0.0])
        with self.assertRaises(mr.EvalError):
            env("x=cell2mat({'a',1});")


if __name__ == "__main__":
    unittest.main()
