import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 402 colour/colormap fuzz (first pass).

fuzz402_colour.py: 1,008 cases, 45,418 elements, three seeds
(402402, 2718, 42) vs the documented MathWorks contract, closed-form
constructions, matplotlib turbo and published parula anchors;
45,358 mismatched before, 48 after adding the 34 missing documented
names (18 predefined colormaps + white + colormap/colororder/
brighten/contrast/spinmap/rgbplot/colorbar/clim/caxis/grayslice/
cmunique/cmpermute/cmap2gray/rgb2hex/colormaplist, builtins
3060 -> 3094).  Remaining catalogue D1-D2 in fuzz402-fa.md is
closed in step 405 (ext_compat405); glow palette values remain undocumented.
"""
import unittest

import numpy as np

import mr

NAMES = ["parula", "turbo", "hsv", "hot", "cool", "spring",
         "summer", "autumn", "winter", "gray", "bone", "copper",
         "pink", "jet", "lines", "colorcube", "prism", "flag",
         "white", "colormap", "colororder", "brighten", "contrast",
         "spinmap", "rgbplot", "colorbar", "clim", "caxis",
         "grayslice", "cmunique", "cmpermute", "cmap2gray",
         "rgb2hex", "colormaplist"]


def env(src):
    return mr.run_source(src).env


def val(src):
    return env(src)["x"]


class TestNewNames402(unittest.TestCase):
    def test_exist_all(self):
        src = ";".join(f"v{i}=exist('{n}')"
                       for i, n in enumerate(NAMES))
        e = env(src)
        for i, n in enumerate(NAMES):
            self.assertEqual(e[f"v{i}"][0, 0], 5, n)

    def test_generator_spot(self):
        np.testing.assert_allclose(
            val("x=gray(5);"),
            [[v, v, v] for v in (0, 0.25, 0.5, 0.75, 1)])
        np.testing.assert_allclose(val("x=jet(64);")[0],
                                   [0, 0, 0.5625])
        np.testing.assert_allclose(val("x=hsv(4);"),
                                   [[1, 0, 0], [0.5, 1, 0],
                                    [0, 1, 1], [0.5, 0, 1]])
        np.testing.assert_allclose(val("x=lines(2);"),
                                   [[0, 0.4470, 0.7410],
                                    [0.85, 0.3250, 0.0980]])
        np.testing.assert_allclose(
            val("x=parula(256);")[0], [0.2422, 0.1504, 0.6603],
            atol=5e-4)
        self.assertEqual(val("x=turbo;").shape, (256, 3))
        self.assertEqual(val("x=white(3);").shape, (3, 3))

    def test_state(self):
        e = env("a=colormap;colormap(jet(64));b=gray;"
                "colormap('default');c=colormap;d=colororder;")
        self.assertEqual(e["a"].shape, (256, 3))
        self.assertEqual(e["b"].shape, (64, 3))
        self.assertEqual(e["c"].shape, (256, 3))
        self.assertEqual(e["d"].shape, (7, 3))
        e = env("clim([0 10]);x=clim;")
        np.testing.assert_allclose(e["x"], [[0, 10]])

    def test_helpers(self):
        e = env("a=brighten(jet(16),0.5);"
                "b=brighten(a,-0.5);c=jet(16);")
        np.testing.assert_allclose(e["b"], e["c"], atol=1e-12)
        x = val("x=grayslice([0.1 0.9;0.5 0.3],4);")
        self.assertEqual(x.dtype, np.uint8)
        self.assertEqual(x.tolist(), [[0, 4], [2, 1]])
        e = env("[y,nm]=cmunique([1 2 3],[1 0 0;1 0 0;0 1 0]);"
                "[z,pm]=cmpermute([1 2],jet(4),[4 3 2 1]);")
        self.assertEqual(e["nm"].shape, (2, 3))
        self.assertEqual(e["y"].ravel().tolist(), [1.0, 1.0, 2.0])
        np.testing.assert_allclose(e["pm"][0], val("x=jet(4);")[3])
        self.assertEqual(val("x=rgb2hex([1 0 0]);").data,
                         [["#FF0000"]])
        np.testing.assert_allclose(
            val("x=cmap2gray([1 0 0]);"),
            [[0.298936021293775] * 3])

    def test_invalid_new(self):
        for src in ("x=jet(-1);", "x=jet(2.5);",
                    "colormap('bogus');", "colormap([2 0 0]);",
                    "x=brighten(jet(4),1);", "x=grayslice([0.5],0);",
                    "x=rgb2hex([2 0 0]);", "clim([5 1]);"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestDefects402(unittest.TestCase):
    def test_d1_axes_object_forms(self):
        e = env("ax=gca;colormap(ax,'jet');x=colormap;")
        self.assertEqual(e["x"].shape, (256, 3))

    def test_d2_palette_and_theme_names(self):
        x = val("x=colororder('gem');")
        self.assertEqual(x.shape[1], 3)
        env("x=theme;")
