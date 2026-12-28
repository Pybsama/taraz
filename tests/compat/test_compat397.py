import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 397 cell/struct defects D1-D15 (fuzz394).

fuzz394_cellstruct.py: 3783/15723 mismatched before,
0/15723 after ext_compat397 (plus the two mr.py hooks:
anonymous multi-output bodies and ND cell contents).
No new builtin names from this lane.
"""
import unittest

import mr


def env(src):
    return mr.run_source(src).env


def val(src):
    return env(src)["x"]


class TestCellfunNames397(unittest.TestCase):
    def test_d1_string_names(self):
        self.assertEqual(
            val("x=cellfun('prodofsize',{[1 2;3 4],[]});")
            .ravel().tolist(), [4.0, 0.0])
        self.assertEqual(
            val("x=cellfun('size',{[1 2;3 4]},1);")[0, 0], 2.0)
        self.assertEqual(
            val("x=cellfun('size',{[1 2;3 4]},2);")[0, 0], 2.0)
        self.assertEqual(
            val("x=cellfun('isclass',{1,'a'},'double');")
            .ravel().tolist(), [True, False])
        self.assertEqual(
            val("x=cellfun('isclass',{1,'a'},'char');")
            .ravel().tolist(), [False, True])
        self.assertEqual(
            val("x=cellfun('isreal',{'a',1,1i});")
            .ravel().tolist(), [True, True, False])
        self.assertEqual(
            val("x=cellfun('length',{'','abc',[]});")
            .ravel().tolist(), [0.0, 3.0, 0.0])
        self.assertEqual(
            val("x=cellfun('ndims',{[1 2],zeros(2,2,2)});")
            .ravel().tolist(), [2.0, 3.0])

    def test_d1_isreal_text(self):
        self.assertTrue(val("x=isreal('a');")[0, 0])
        self.assertTrue(val("x=isreal({1});")[0, 0])
        self.assertFalse(val("x=isreal(1i);")[0, 0])


class TestErrorHandler397(unittest.TestCase):
    def test_d2_cellfun(self):
        self.assertEqual(
            val("x=cellfun(@(v) v*2,{1,'t',3},'ErrorHandler',"
                "@(s,v) -s.index);").ravel().tolist(),
            [2.0, -2.0, 6.0])

    def test_d2_structfun(self):
        x = val("x=structfun(@(v) v*2,struct('a',1,'b','t'),"
                "'ErrorHandler',@(s,v) -s.index);")
        self.assertEqual(x.shape, (2, 1))
        self.assertEqual(x.ravel().tolist(), [2.0, -2.0])

    def test_d2_arrayfun_index_error(self):
        self.assertEqual(
            val("w=[10 20 30];x=arrayfun(@(v) w(v),[1 9],"
                "'ErrorHandler',@(s,v) -s.index);")
            .ravel().tolist(), [10.0, -2.0])

    def test_d2_handler_info(self):
        e = env("x=cellfun(@(v) error('my:id','boom'),{1},"
                "'ErrorHandler',@(s,v) s.identifier,"
                "'UniformOutput',false);y=x{1};")
        self.assertEqual(e["y"], "my:id")
        e = env("x=cellfun(@(v) error('boom'),{1},"
                "'ErrorHandler',@(s,v) s.message,"
                "'UniformOutput',false);y=x{1};")
        self.assertIn("boom", e["y"])

    def test_d2_unknown_option(self):
        with self.assertRaises(mr.EvalError):
            env("x=cellfun(@(v) v,{1},'Bogus',true);")


class TestMultipleOutputs397(unittest.TestCase):
    def test_d3_cellfun_size(self):
        e = env("[a,b]=cellfun(@size,{[1 2],[1;2;3]});")
        self.assertEqual(e["a"].ravel().tolist(), [1.0, 3.0])
        self.assertEqual(e["b"].ravel().tolist(), [2.0, 1.0])

    def test_d3_arrayfun_deal(self):
        e = env("[a,b]=arrayfun(@(v) deal(v,v*2),[1 2]);")
        self.assertEqual(e["a"].ravel().tolist(), [1.0, 2.0])
        self.assertEqual(e["b"].ravel().tolist(), [2.0, 4.0])

    def test_d3_structfun_size(self):
        e = env("[a,b]=structfun(@size,"
                "struct('a',[1 2],'b',[1;2;3]));")
        self.assertEqual(e["a"].ravel().tolist(), [1.0, 3.0])
        self.assertEqual(e["b"].ravel().tolist(), [2.0, 1.0])

    def test_d3_nonuniform_and_anon_direct(self):
        e = env("[a,b]=cellfun(@(v) deal(v,v*2),{1,2},"
                "'UniformOutput',false);x=b{2};")
        self.assertEqual(e["x"][0, 0], 4.0)
        e = env("f=@(v) deal(v,v*2);[a,b]=f(3);x=a+b;")
        self.assertEqual(e["x"][0, 0], 9.0)
        with self.assertRaises(mr.EvalError):
            env("f=@(v) v*2;[a,b]=f(3);")


class TestStructfunArrayfun397(unittest.TestCase):
    def test_d4_column(self):
        x = val("x=structfun(@(v) v*2,struct('a',1,'b',3));")
        self.assertEqual(x.shape, (2, 1))
        self.assertEqual(x.ravel().tolist(), [2.0, 6.0])
        x = val("x=structfun(@(v) v>0,struct('a',1,'b',-2));")
        self.assertEqual(x.ravel().tolist(), [True, False])
        self.assertEqual(
            val("x=size(structfun(@(v) v,struct()));")
            .ravel().tolist(), [0.0, 1.0])

    def test_d5_arrayfun_struct(self):
        self.assertEqual(
            val("x=arrayfun(@(s) mean(s.f),"
                "struct('f',{[1 2],[3]}));").ravel().tolist(),
            [1.5, 3.0])


class TestNum2cellCellstr397(unittest.TestCase):
    def test_d6_dims_vector(self):
        e = env("x=num2cell([1 2;3 4],[1 2]);y=x{1};")
        self.assertEqual(e["x"].shape, (1, 1))
        self.assertEqual(e["y"].tolist(), [[1.0, 2.0],
                                           [3.0, 4.0]])

    def test_d6_classes(self):
        e = env("x=num2cell('abc');")
        self.assertEqual([c for c in e["x"].data[0]],
                         ["a", "b", "c"])
        e = env("x=num2cell(string({'a','b'}));y=x{2};")
        self.assertEqual(e["x"].shape, (1, 2))
        self.assertEqual(e["y"].data[0][0], "b")
        e = env("x=num2cell({'a','b'});y=x{1};z=y{1};")
        self.assertEqual(e["z"], "a")
        e = env("x=num2cell(struct('a',{1,2}));y=x{2}.a;")
        self.assertEqual(e["x"].shape, (1, 2))
        self.assertEqual(e["y"][0, 0], 2.0)

    def test_d6_empty_and_dim(self):
        self.assertEqual(
            val("x=size(num2cell(zeros(0,3)));")
            .ravel().tolist(), [0.0, 3.0])
        e = env("x=num2cell(zeros(0,3),1);y=size(x);"
                "z=size(x{1});")
        self.assertEqual(e["y"].ravel().tolist(), [1.0, 3.0])
        self.assertEqual(e["z"].ravel().tolist(), [0.0, 1.0])
        with self.assertRaises(mr.EvalError):
            env("x=num2cell([1 2],0);")

    def test_d7_cellstr(self):
        self.assertEqual(env("x=cellstr({'a','bb'});")
                         ["x"].shape, (1, 2))
        self.assertEqual(
            env("x=cellstr(string({'a','bb'}));")["x"].shape,
            (1, 2))
        self.assertEqual(env("x=cellstr({'a';'bb'});")
                         ["x"].shape, (2, 1))
        self.assertEqual(env("x=cellstr('ab   ');")
                         ["x"].data[0][0], "ab")


class TestFieldOps397(unittest.TestCase):
    def test_d8_indexed(self):
        self.assertEqual(
            val("x=getfield(struct('a',{10,20}),{2},'a');")
            [0, 0], 20.0)
        self.assertEqual(
            val("s=setfield(struct('a',{10,20}),{2},'a',99);"
                "x=s(2).a;")[0, 0], 99.0)
        self.assertEqual(
            val("x=getfield(struct('a',{{10,20}}),'a',{2});")
            [0, 0], 20.0)
        self.assertEqual(
            val("S=struct('a',{{10,20}});"
                "T=setfield(S,'a',{2},99);x=T.a{2};")[0, 0],
            99.0)
        self.assertEqual(
            val("S=struct('a',{10,20;30,40});"
                "x=getfield(S,{2,2},'a');")[0, 0], 40.0)

    def test_d9_isfield_string(self):
        self.assertEqual(
            val("x=isfield(struct('a',1),string({'a','z'}));")
            .ravel().tolist(), [True, False])
        x = val("x=isfield(struct('a',1),"
                "string({'a','z';'a','a'}));")
        self.assertEqual(x.shape, (2, 2))

    def test_d10_struct2cell_mxn(self):
        e = env("s=struct('a',{1,2;3,4},'b',{5,6;7,8});"
                "x=struct2cell(s);y=size(x);"
                "a=x{1,1,1};b=x{2,2,2};c=x{1,2,1};")
        self.assertEqual(e["y"].ravel().tolist(),
                         [2.0, 2.0, 2.0])
        self.assertEqual(e["a"][0, 0], 1.0)
        self.assertEqual(e["b"][0, 0], 8.0)
        self.assertEqual(e["c"][0, 0], 3.0)

    def test_d11_cell_nd(self):
        self.assertEqual(
            val("x=size(cell(2,2,2));").ravel().tolist(),
            [2.0, 2.0, 2.0])
        self.assertEqual(
            val("x=size(cell([2 3 2]));").ravel().tolist(),
            [2.0, 3.0, 2.0])
        e = env("C=cell(2,2,2);C{2,1,2}=7;x=C{2,1,2};"
                "z=C{6};")
        self.assertEqual(e["x"][0, 0], 7.0)
        self.assertEqual(e["z"][0, 0], 7.0)
        e = env("C=cell(2,2,2);C{1,1,3}=9;y=size(C);")
        self.assertEqual(e["y"].ravel().tolist(),
                         [2.0, 2.0, 3.0])


class TestEmptyAndMisc397(unittest.TestCase):
    def test_d12_empty_shapes(self):
        self.assertEqual(
            val("x=size(fieldnames(struct()));")
            .ravel().tolist(), [0.0, 1.0])
        self.assertEqual(
            val("S=rmfield(struct('a',1),'a');"
                "x=size(fieldnames(S));").ravel().tolist(),
            [0.0, 1.0])
        self.assertEqual(
            val("x=size(struct2cell(struct()));")
            .ravel().tolist(), [0.0, 1.0])
        self.assertEqual(
            val("x=size(cellfun(@(v) v,cell(0,3)));")
            .ravel().tolist(), [0.0, 3.0])
        self.assertEqual(
            val("x=size(cellfun(@(v) v,cell(0,3),"
                "'UniformOutput',false));").ravel().tolist(),
            [0.0, 3.0])
        self.assertEqual(
            val("x=size(mat2cell(zeros(0,3),[],[1 2]));")
            .ravel().tolist(), [0.0, 2.0])
        self.assertEqual(
            val("x=size(mat2cell(zeros(3,0),[1 2],[]));")
            .ravel().tolist(), [2.0, 0.0])

    def test_d13_spfun_all_zero(self):
        self.assertEqual(
            val("x=full(spfun(@(v) 0,sparse([1 0;0 3])));")
            .tolist(), [[0.0, 0.0], [0.0, 0.0]])
        self.assertEqual(
            val("x=full(spfun(@(v) 5,sparse([1 0;0 3])));")
            .tolist(), [[5.0, 0.0], [0.0, 5.0]])

    def test_d14_cellfun_char(self):
        self.assertEqual(val("x=cellfun(@(v) 'a',{1,2});"),
                         "aa")
        self.assertEqual(
            val("x=cellfun(@(v) 'a',{1,2;3,4});"), "aa\naa")

    def test_d15_cell2mat(self):
        self.assertEqual(
            val("x=size(cell2mat({[],[]}));").ravel().tolist(),
            [0.0, 0.0])
        with self.assertRaises(mr.EvalError):
            env("x=cell2mat({'a',1});")


if __name__ == "__main__":
    unittest.main()
