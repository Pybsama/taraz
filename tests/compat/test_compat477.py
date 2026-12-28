#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 477 bbox defect closure D1-D9 (Lane 1).

Contracts from MathWorks pages read 2026-12-26 (bboxwarp,
bboxcrop, bboxresize, bboxOverlapRatio,
selectStrongestBboxMulticlass, estimateAnchorBoxes, the Object
Detection function list for bboxerase/balanceBoxLabels, and the
large-satellite-imagery example for balanceBoxLabels).
D1: the four documented neighbours exist and work (bboxerase /
bboxwarp numeric cores; balanceBoxLabels / estimateAnchorBoxes
with house inputs because blockedImage/boxLabelDatastore are
absent).  D2: explicit NumStrongest=inf accepted.  D3:
categorical labels accepted and returned as categorical;
cellstr/string labels are undocumented and rejected.  D4: the
printed bboxcrop union formula contradicts the default
threshold 1, so intersect/area(box) stands.  D5: mixed
M-by-4/M-by-5 overlap retained (each input independently
documented, no same-type clause; unverified vs live MATLAB).
D6: bbox2points([]) returns 0-by-2 (house contract).  D7:
cuboid bboxcrop and 2-element cuboid scale.  D8: scalar
NumStrongest is a total cap; a per-category vector is
documented only with categorical labels.  D9: indices stay a
column vector (documented M-by-1 for the multiclass index).
"""
import unittest

import numpy as np

import mr

NEW = ("bboxerase bboxwarp balanceBoxLabels "
       "estimateAnchorBoxes").split()
REJECTED = ("points2bbox bboxiou bboxArea bboxCenter bboxwh2xyxy "
            "xyxy2bbox bbox2mask mask2bbox nms nonmaxsuppression "
            "anchorBoxes").split()
OVERRIDDEN = ("bboxOverlapRatio bbox2points bboxresize bboxcrop "
              "selectStrongestBbox "
              "selectStrongestBboxMulticlass").split()


def env(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=float)


class TestCompat477(unittest.TestCase):
    def test_exist_new_and_rejected(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NEW))
        src += "".join(f"b{i}=exist('{n}');"
                       for i, n in enumerate(REJECTED))
        e = env(src)
        self.assertEqual([e[f"a{i}"][0, 0] for i in range(len(NEW))],
                         [5] * len(NEW))
        self.assertEqual(
            [e[f"b{i}"][0, 0] for i in range(len(REJECTED))],
            [0] * len(REJECTED))

    def test_d1_bboxerase(self):
        e = env("[b,idx]=bboxerase([10 10 50 50;200 200 10 10;"
                "90 90 50 50],[0 0 100 100]);"
                "[c,j]=bboxerase([90 90 50 50],[0 0 100 100],"
                "'EraseThreshold',0.03);"
                "r=bboxerase([50 50 10 10 0],[0 0 100 100]);")
        # default threshold 1: only the fully-inside box erased
        np.testing.assert_allclose(
            arr(e, "b"), [[200, 200, 10, 10], [90, 90, 50, 50]])
        np.testing.assert_allclose(arr(e, "idx"), [[2], [3]])
        # 10x10 of 50x50 inside = 0.04 >= 0.03: erased
        self.assertEqual(arr(e, "c").shape, (0, 4))
        self.assertEqual(arr(e, "j").shape, (0, 1))
        self.assertEqual(arr(e, "r").shape, (0, 5))

    def test_d1_bboxwarp(self):
        e = env("[b,idx]=bboxwarp([10 10 50 50;150 150 100 100],"
                "affine2d([2 0 0;0 2 0;0 0 1]),"
                "imref2d([200 200]));"
                "[c,j]=bboxwarp([150 150 100 100],"
                "affine2d([1 0 0;0 1 0;0 0 1]),"
                "imref2d([200 200],[0 200],[0 200]),"
                "'OverlapThreshold',0.2);"
                "w=bboxwarp([50 50 10 10 0],"
                "affine2d([0 1 0;-1 0 0;100 0 1]),"
                "imref2d([200 200]));")
        # scaled box kept; second box lands outside the view
        np.testing.assert_allclose(arr(e, "b"), [[20, 20, 100, 100]])
        np.testing.assert_allclose(arr(e, "idx"), [[1]])
        # 50x50 of 100x100 inside = 0.25 >= 0.2: clipped
        np.testing.assert_allclose(arr(e, "c"), [[150, 150, 50, 50]])
        # 90-degree clockwise rotation about the view: yaw 0 -> 90
        np.testing.assert_allclose(arr(e, "w"),
                                   [[50, 50, 10, 10, 90]], atol=1e-9)

    def test_d1_estimate_anchor_boxes(self):
        e = env("[ab,m]=estimateAnchorBoxes("
                "{[0 0 10 20;0 0 12 18]},1);"
                "[ab2,m2]=estimateAnchorBoxes("
                "[0 0 10 10;0 0 10 10;0 0 100 20;"
                "0 0 100 20],2);")
        # [height width] mean of the single cluster
        np.testing.assert_allclose(arr(e, "ab"), [[19, 11]])
        self.assertGreater(float(arr(e, "m")[0, 0]), 0.8)
        np.testing.assert_allclose(arr(e, "ab2"),
                                   [[10, 10], [20, 100]])
        np.testing.assert_allclose(arr(e, "m2"), [[1.0]])

    def test_d1_balance_box_labels(self):
        e = env("s=balanceBoxLabels({[10 10 20 20]},"
                "[100 100],[50 50],1);"
                "t=balanceBoxLabels("
                "{[10 10 20 20],[60 60 20 20;10 60 20 20]},"
                "[100 100],[50 50],2);"
                "n1=s.ImageNumber;o1=s.BlockOrigin;"
                "n2=t.ImageNumber;o2=t.BlockOrigin;")
        np.testing.assert_allclose(arr(e, "n1"), [[1]])
        np.testing.assert_allclose(arr(e, "o1"), [[1, 1]])
        # rarest class first: one block per class
        np.testing.assert_allclose(arr(e, "n2"), [[1], [1]])
        self.assertEqual(arr(e, "o2").shape, (2, 2))

    def test_d2_numstrongest_inf(self):
        e = env("[b,s,idx]=selectStrongestBbox("
                "[0 0 10 10;100 100 10 10],[0.9;0.8],"
                "'NumStrongest',inf);"
                "[b2,s2,l2,i2]=selectStrongestBboxMulticlass("
                "[0 0 10 10;100 100 10 10],[0.9;0.8],[1;2],"
                "'NumStrongest',inf);")
        np.testing.assert_allclose(arr(e, "idx"), [[1], [2]])
        np.testing.assert_allclose(arr(e, "i2"), [[1], [2]])

    def test_d3_categorical_labels(self):
        e = env("[b,s,l,idx]=selectStrongestBboxMulticlass("
                "[0 0 10 10;1 1 10 10;100 100 10 10],"
                "[0.9;0.8;0.7],categorical({'a';'a';'b'}));")
        np.testing.assert_allclose(arr(e, "idx"), [[1], [3]])
        self.assertIsInstance(e["l"], mr.CategoricalArray)
        self.assertEqual(e["l"].data, [["a"], ["b"]])
        self.assertEqual(e["l"].cats, ("a", "b"))
        # cellstr/string labels are undocumented: rejected
        for src in ("[b,s,l,i]=selectStrongestBboxMulticlass("
                    "[0 0 10 10;100 100 10 10],[0.9;0.8],"
                    "{'a';'b'});",
                    "[b,s,l,i]=selectStrongestBboxMulticlass("
                    "[0 0 10 10;100 100 10 10],[0.9;0.8],"
                    '["a";"b"]);'):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)

    def test_d4_crop_definition_stands(self):
        # intersect/area(box): a small box fully inside a big
        # window survives threshold 0.5 (the printed union
        # formula would discard it and everything at default 1)
        e = env("[b,idx]=bboxcrop([0 0 10 10],[0 0 100 100],"
                "'OverlapThreshold',0.5);"
                "[c,j]=bboxcrop([10 10 50 50],[0 0 100 100]);")
        np.testing.assert_allclose(arr(e, "b"), [[0, 0, 10, 10]])
        np.testing.assert_allclose(arr(e, "c"), [[10, 10, 50, 50]])

    def test_d5_mixed_box_types_retained(self):
        e = env("r=bboxOverlapRatio([0 0 10 10],[10 5 10 10 0]);")
        # intersection 5x10, union 100+100-50
        np.testing.assert_allclose(arr(e, "r"), [[50 / 150]])

    def test_d6_empty_input(self):
        e = env("p=bbox2points([]);s=size(p);")
        self.assertEqual(arr(e, "p").shape, (0, 2))
        np.testing.assert_allclose(arr(e, "s"), [[0, 2]])

    def test_d7_cuboid_gaps(self):
        e = env("b=bboxresize([0 0 0 10 10 10 0 0 0],[2 3]);"
                "[c,idx]=bboxcrop([50 50 50 10 10 10 0 0 0;"
                "95 50 50 20 10 10 0 0 0],"
                "[0 0 0 100 100 100],'OverlapThreshold',0.4);"
                "[d,j]=bboxcrop([50 50 50 10 10 10 0 0 0],"
                "[10 10 10 100 100 100]);")
        # [height width]: ylen x2, xlen x3, zlen unchanged
        np.testing.assert_allclose(
            arr(e, "b"), [[0, 0, 0, 30, 20, 10, 0, 0, 0]])
        # second cuboid half inside (0.5 >= 0.4): clipped
        np.testing.assert_allclose(
            arr(e, "c"),
            [[50, 50, 50, 10, 10, 10, 0, 0, 0],
             [92.5, 50, 50, 15, 10, 10, 0, 0, 0]])
        np.testing.assert_allclose(arr(e, "idx"), [[1], [2]])
        np.testing.assert_allclose(
            arr(e, "d"), [[40, 40, 40, 10, 10, 10, 0, 0, 0]])

    def test_d8_numstrongest_scope(self):
        # scalar cap is total (documented), not per class
        e = env("[b,s,l,idx]=selectStrongestBboxMulticlass("
                "[0 0 10 10;100 100 10 10;200 200 10 10;"
                "300 300 10 10],[0.9;0.8;0.7;0.6],[1;1;2;2],"
                "'NumStrongest',1);")
        self.assertEqual(arr(e, "b").shape[0], 1)
        # per-category vector with categorical labels
        e = env("[b,s,l,idx]=selectStrongestBboxMulticlass("
                "[0 0 10 10;100 100 10 10;200 200 10 10;"
                "300 300 10 10],[0.9;0.8;0.7;0.6],"
                "categorical({'a';'a';'b';'b'}),"
                "'NumStrongest',[1 2]);")
        np.testing.assert_allclose(arr(e, "idx"), [[1], [3], [4]])
        self.assertEqual(e["l"].data, [["a"], ["b"], ["b"]])
        # vector cap with numeric labels is undocumented
        with self.assertRaises(mr.EvalError):
            env("[b,s,l,i]=selectStrongestBboxMulticlass("
                "[0 0 10 10;100 100 10 10],[0.9;0.8],[1;2],"
                "'NumStrongest',[1 1]);")

    def test_d9_index_orientation(self):
        e = env("[b,idx]=bboxcrop([10 10 50 50;20 20 10 10],"
                "[0 0 100 100]);")
        self.assertEqual(arr(e, "idx").shape, (2, 1))
        np.testing.assert_allclose(arr(e, "idx"), [[1], [2]])

    def test_invalid(self):
        for src in ("b=bboxerase([0 0 10 10],[0 0 100]);",
                    "b=bboxerase([0 0 10 10],[0 0 100 100],"
                    "'EraseThreshold',0);",
                    "b=bboxwarp([0 0 10 10],"
                    "affine2d([1 0 0;0 1 0;0 0 1]),[0 0 10 10]);",
                    "b=bboxwarp([50 50 10 10 0],"
                    "affine2d([1 0 0;1 1 0;0 0 1]),"
                    "imref2d([200 200]));",
                    "[ab,m]=estimateAnchorBoxes({[0 0 10 10]},2);",
                    "s=balanceBoxLabels({[10 10 20 20]},"
                    "[100 100],[50 50],0);",
                    "[b,s,i]=selectStrongestBbox([0 0 10 10],0.9,"
                    "'NumStrongest',-inf);",
                    "c=bboxcrop([50 50 50 10 10 10 30 0 0],"
                    "[0 0 0 100 100 100],'OverlapThreshold',0.5);"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)

    def test_help_examples_run(self):
        for nm in NEW + OVERRIDDEN:
            help_text = mr.BUILTIN_HELP[nm]
            examples = [ln.split("مثال:", 1)[1].strip()
                        for ln in help_text.splitlines()
                        if "مثال:" in ln]
            self.assertTrue(examples, nm)
            for ex in examples:
                env(ex + ";")


if __name__ == "__main__":
    unittest.main()
