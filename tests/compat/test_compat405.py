import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 405 colour defects D1-D2 (fuzz402).

fuzz402_colour.py: 48/45418 mismatched before, 9/45418 after
ext_compat405; the 9 are exactly colororder('glow') x3 seeds
x3 elements.  'gem' uses the exact R2025a triplets from the
MathWorks colororder version-history table; 'glow' exact
triplets are not published in reachable MathWorks text (dots
image only), so it raises an honest EvalError instead of
inventing numbers -- pinned here as the documented remainder,
not an expectedFailure.  New names: gca, axes, theme,
fliplightness (builtins 3094 -> 3098); colormap/colororder
overridden, mr.py untouched.
"""
import unittest

import numpy as np

import mr

GEM = [[0.0660, 0.4430, 0.7450], [0.8660, 0.3290, 0.0000],
       [0.9290, 0.6940, 0.1250], [0.5210, 0.0860, 0.8190],
       [0.2310, 0.6660, 0.1960], [0.1840, 0.7450, 0.9370],
       [0.8190, 0.0150, 0.5450]]


def env(src):
    return mr.run_source(src).env


def val(src):
    return env(src)["x"]


class TestAxesForms405(unittest.TestCase):
    def test_exist_new_names(self):
        e = env("a=exist('gca');b=exist('axes');"
                "c=exist('theme');d=exist('fliplightness');")
        for k in "abcd":
            self.assertEqual(e[k][0, 0], 5, k)

    def test_gca_identity_and_props(self):
        e = env("a=gca;b=gca;x=a.ColorOrder;y=a.Colormap;"
                "p=a.Position;")
        self.assertIs(e["a"], e["b"])
        self.assertEqual(e["a"].kind, "axes")
        self.assertEqual(e["x"].shape, (7, 3))
        self.assertEqual(e["y"].shape, (256, 3))
        np.testing.assert_allclose(e["p"], [[0, 0, 1, 1]])

    def test_colormap_target_syncs_global(self):
        e = env("ax=gca;colormap(ax,'jet');x=colormap;"
                "y=colormap(ax);z=jet(256);")
        np.testing.assert_allclose(e["x"], e["z"])
        np.testing.assert_allclose(e["y"], e["z"])

    def test_colororder_target_syncs_global(self):
        e = env("colororder(gca,[1 0 0]);x=colororder;"
                "y=colororder(gca);")
        np.testing.assert_allclose(e["x"], [[1, 0, 0]])
        np.testing.assert_allclose(e["y"], [[1, 0, 0]])

    def test_noncurrent_axes_isolated(self):
        e = env("a=axes;b=axes;colormap(a,'hot');"
                "colororder(a,[0 1 0]);x=colormap;"
                "y=colororder;z=colormap(a);w=colororder(a);")
        self.assertIsNot(e["a"], e["b"])
        # global state still belongs to current axes b (parula /
        # default order), a keeps its own hot map and green
        self.assertEqual(e["x"].shape, (256, 3))
        self.assertFalse(np.allclose(e["x"], e["z"]))
        self.assertEqual(e["y"].shape, (7, 3))
        np.testing.assert_allclose(e["w"], [[0, 1, 0]])

    def test_axes_position_and_figure_target(self):
        e = env("ax=axes('Position',[0.1 0.2 0.3 0.4]);"
                "p=ax.Position;")
        np.testing.assert_allclose(e["p"], [[0.1, 0.2, 0.3, 0.4]])
        e = env("f=gcf;colormap(f,'cool');x=colormap(f);"
                "colororder(f,'gem');y=colororder(f);")
        self.assertEqual(e["x"].shape, (256, 3))
        np.testing.assert_allclose(e["y"], GEM)

    def test_target_invalid(self):
        for src in ("colormap(gca,'bogus');",
                    "colororder(gca,[2 0 0]);",
                    "colormap(1,'jet','extra');",
                    "ax=axes('Bogus',1);",
                    "ax=axes('Position',[0 0 -1 1]);",
                    "x=gca(1);"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestPalettes405(unittest.TestCase):
    def test_gem_exact_r2025a(self):
        np.testing.assert_allclose(val("x=colororder('gem');"),
                                   GEM)
        e = env("colororder('gem');x=colororder;")
        np.testing.assert_allclose(e["x"], GEM)
        e = env("ax=gca;colororder(ax,'gem');x=ax.ColorOrder;")
        np.testing.assert_allclose(e["x"], GEM)

    def test_glow_documented_remainder(self):
        # exact glow triplets unpublished in reachable docs;
        # honest error, never invented numbers
        with self.assertRaises(mr.EvalError):
            env("x=colororder('glow');")
        with self.assertRaises(mr.EvalError):
            env("colororder(gca,'glow');")

    def test_default_pinned_unchanged(self):
        # step-402 pinned pre-R2025a default stays untargeted
        # default; gem is the documented R2025a revision
        x = val("colororder('default');x=colororder;")
        np.testing.assert_allclose(x[0], [0.0, 0.4470, 0.7410])

    def test_colour_names_hex_cell(self):
        np.testing.assert_allclose(val("x=colororder('red');"),
                                   [[1, 0, 0]])
        np.testing.assert_allclose(val("x=colororder('#F80');"),
                                   [[1, 0x88 / 255, 0]])
        np.testing.assert_allclose(
            val("x=colororder({'red','magenta','blue'});"),
            [[1, 0, 0], [1, 0, 1], [0, 0, 1]])
        np.testing.assert_allclose(
            val('x=colororder(["#FF0000" "k"]);'),
            [[1, 0, 0], [0, 0, 0]])
        with self.assertRaises(mr.EvalError):
            env("x=colororder('bogus');")
        with self.assertRaises(mr.EvalError):
            env("x=colororder({'red','bogus'});")


class TestTheme405(unittest.TestCase):
    def test_theme_get_set_auto(self):
        e = env("x=theme;")
        self.assertEqual(e["x"].data[0][0]["BaseColorStyle"],
                         "light")
        self.assertEqual(e["x"].data[0][0]["Name"],
                         "Light Theme")
        e = env("theme('dark');x=theme;y=x.BaseColorStyle;")
        self.assertEqual(e["y"], "dark")
        self.assertEqual(e["x"].data[0][0]["Name"], "Dark Theme")
        e = env("theme('dark');theme('auto');x=theme;")
        self.assertEqual(e["x"].data[0][0]["BaseColorStyle"],
                         "light")
        e = env("f=gcf;theme(f,'dark');x=theme(f);")
        self.assertEqual(e["x"].data[0][0]["BaseColorStyle"],
                         "dark")

    def test_theme_invalid(self):
        for src in ("theme('bogus');", "theme(1,'bogus');",
                    "theme('dark','extra','more');"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestFliplightness405(unittest.TestCase):
    def test_anchors_and_involution(self):
        np.testing.assert_allclose(
            val("x=fliplightness([1 0 0;0 0 0;1 1 1]);"),
            [[1, 0, 0], [1, 1, 1], [0, 0, 0]])
        e = env("a=[0.1 0.2 0.8;0.9 0.7 0.1;0.3 0.3 0.3];"
                "b=fliplightness(a);x=fliplightness(b);")
        np.testing.assert_allclose(e["x"], e["a"], atol=1e-12)
        # dark blue becomes lighter, light green darker
        e = env("a=fliplightness([0 0 0.4]);"
                "b=fliplightness([0.6 1 0.6]);")
        self.assertGreater(e["a"][0, 2], 0.4)
        self.assertLess(e["b"][0, 1], 1.0)

    def test_truecolor_and_uint8(self):
        e = env("a=zeros(2,2,3);a(:,:,1)=1;"
                "x=fliplightness(a);")
        self.assertEqual(e["x"].shape, (2, 2, 3))
        np.testing.assert_allclose(e["x"][:, :, 0], 1.0)
        x = val("x=fliplightness(uint8([255 0 0;0 0 0]));")
        self.assertEqual(x.dtype, np.uint8)
        self.assertEqual(x.tolist(), [[255, 0, 0],
                                      [255, 255, 255]])

    def test_invalid(self):
        for src in ("x=fliplightness([2 0 0]);",
                    "x=fliplightness([1 0]);",
                    "x=fliplightness('red');",
                    "x=fliplightness([1 0 0],[0 1 0]);"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


if __name__ == "__main__":
    unittest.main()
