#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 526 Deep Learning core (Lane 2).

The Deep Learning custom-training-loop core was untouched by
the fuzz lane (no fuzz406-fuzz522 report covers it) and none
of relu, leakyrelu, gelu, sigmoid, softmax, crossentropy,
l1loss, l2loss, huber, adamupdate, rmspropupdate or
sgdmupdate was a builtin (4,037 builtins at lane start, +12
from this lane; registration is the automatic ext_*.py glob,
mr.py untouched).  Contracts and defaults read from the
official MathWorks pages before building.  Seeded fuzz (three
seeds) against independent analytic references (scipy.special
expit/erf, loop-written loss reductions, textbook optimizer
recurrences): all elements tied to the new names, so
mismatches go from the element count (absence) to 0.  Ten
undocumented candidate names were rejected.  Deviations
D1-D8 are catalogued in fuzz526-fa.md; D1-D7 were pinned
as expectedFailure and were addressed in step 529
(ext_compat529.py, compat529-fa.md): the pins are removed,
with the D4 assertion read through extractdata (the output
is a dlarray object) and the D7 pin corrected to the
documented TargetCategories form ('exclusive' default /
'independent'; the numeric [1;2] form was undocumented).
D8 remains honest without a pin.
"""
import math
import unittest

import numpy as np
from scipy import special

import mr

NAMES = ("relu leakyrelu gelu sigmoid softmax crossentropy "
         "l1loss l2loss huber adamupdate rmspropupdate "
         "sgdmupdate").split()
REJECTED = ("elu swish silu softplus prelu adam rmsprop "
            "sgdm crossEntropy huberLoss").split()


def env(src):
    return mr.run_source(src).env


def lit(x):
    x = np.atleast_2d(np.asarray(x, dtype=float))
    return "[" + ";".join(
        " ".join(repr(float(v)) for v in row)
        for row in x) + "]"


class TestDeep526(unittest.TestCase):
    def test_exist_built_and_rejected(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NAMES))
        src += "".join(f"b{i}=exist('{n}');"
                       for i, n in enumerate(REJECTED))
        e = env(src)
        self.assertEqual([e[f"a{i}"][0, 0]
                          for i in range(len(NAMES))],
                         [5] * len(NAMES))
        self.assertEqual(
            [e[f"b{i}"][0, 0] for i in range(len(REJECTED))],
            [0] * len(REJECTED))

    def test_documented_defaults_and_examples(self):
        e = env(
            "a=leakyrelu([-100 2]);"
            "b=gelu([0 1]);c=sigmoid(0);d=softmax([0;0]);"
            "l1=l1loss([1 2],[1 4]);l2=l2loss([1 2],[1 4]);"
            "lh=huber([0 3],[0 0]);"
            "lc=crossentropy([0.8;0.2],[1;0]);"
            "[p,m,v]=adamupdate(1,0.5,[],[],1);"
            "[p2,v2]=rmspropupdate(1,0.5,[]);"
            "[p3,v3]=sgdmupdate(1,0.5,[]);")
        self.assertAlmostEqual(e["a"][0, 0], -1.0)  # 0.01
        self.assertAlmostEqual(e["b"][0, 1],
                               special.ndtr(1.0), places=12)
        self.assertAlmostEqual(e["c"][0, 0], 0.5)
        self.assertTrue(np.allclose(e["d"], 0.5))
        # batch-size default: batch = 2 columns (CB)
        self.assertAlmostEqual(e["l1"][0, 0], 2 / 2)
        self.assertAlmostEqual(e["l2"][0, 0], 4 / 2)
        self.assertAlmostEqual(e["lh"][0, 0], 2.5 / 2)
        self.assertAlmostEqual(e["lc"][0, 0],
                               -math.log(0.8))  # batch 1
        # Adam first step: mhat=g, vhat=g^2 -> lr*sign(g)
        self.assertAlmostEqual(e["p"][0, 0], 1 - 0.001,
                               places=9)
        self.assertAlmostEqual(e["m"][0, 0], 0.05)
        self.assertAlmostEqual(e["v"][0, 0], 0.00025)
        # RMSProp first step: v=0.1*g^2
        self.assertAlmostEqual(
            e["p2"][0, 0],
            1 - 0.001 * 0.5 / math.sqrt(0.1 * 0.25),
            places=9)
        # SGDM: vel=-0.01*0.5
        self.assertAlmostEqual(e["p3"][0, 0], 0.995)
        self.assertAlmostEqual(e["v3"][0, 0], -0.005)

    def test_invalid_inputs_error(self):
        for src in (
                "y=relu('x');",
                "y=leakyrelu([1],0.1,0.2);",
                "y=gelu([1],'Approximation','sigmoid');",
                "y=softmax([1;2],'DataFormat','BU');",
                "l=l2loss([1 2],[1]);",
                "l=l1loss([1],[1],'Reduction','mean');",
                "l=huber([1],[1],'TransitionPoint',0);",
                "l=crossentropy([2],[1]);",
                "l=crossentropy([0.5],[1],"
                "'ClassificationMode','binary');",
                "[p,m,v]=adamupdate(1,0.5,[],[],0);",
                "[p,m,v]=adamupdate(1,0.5,[],[],1,-0.1);",
                "[p,v]=rmspropupdate(1,0.5,[],0.01,1.5);",
                "[p,v]=sgdmupdate([1 2],[0.5],[]);",
                "[p,v]=sgdmupdate(1,0.5,[],0.01,1);",
        ):
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_seeded_fuzz(self):
        cases = elements = mismatches = 0

        def count(got, want):
            nonlocal elements, mismatches
            got = np.asarray(got, dtype=float)
            want = np.asarray(want, dtype=float)
            elements += want.size
            mismatches += int(np.sum(
                ~np.isclose(got, want, rtol=1e-9,
                            atol=1e-12)))

        for seed in (526526, 2718, 42):
            rng = np.random.default_rng(seed)

            # --- activations, 200 draws ---
            for i in range(200):
                c, b = int(rng.integers(2, 7)), \
                    int(rng.integers(1, 6))
                x = rng.normal(0, 3, (c, b))
                scale = float(rng.uniform(0, 0.5))
                e = env(
                    f"x={lit(x)};r=relu(x);"
                    f"k=leakyrelu(x);k2=leakyrelu(x,"
                    f"{scale!r});g=gelu(x);"
                    f"gt=gelu(x,'Approximation','tanh');"
                    f"s=sigmoid(x);sm=softmax(x);"
                    f"sm2=softmax(x','DataFormat','BC');")
                cases += 1
                count(e["r"], np.maximum(x, 0))
                count(e["k"], np.where(x >= 0, x, 0.01 * x))
                count(e["k2"],
                      np.where(x >= 0, x, scale * x))
                count(e["g"], x * special.ndtr(x))
                count(e["gt"], 0.5 * x * (1 + np.tanh(
                    math.sqrt(2 / math.pi)
                    * (x + 0.044715 * x ** 3))))
                count(e["s"], special.expit(x))
                z = np.exp(x - x.max(axis=0, keepdims=True))
                count(e["sm"], z / z.sum(axis=0,
                                         keepdims=True))
                count(e["sm2"].T, z / z.sum(axis=0,
                                            keepdims=True))
                # softmax columns are distributions
                elements += b
                mismatches += int(np.sum(~np.isclose(
                    e["sm"].sum(axis=0), 1.0)))

            # --- losses, 200 draws ---
            for i in range(200):
                c, b = int(rng.integers(2, 6)), \
                    int(rng.integers(1, 7))
                y = rng.uniform(0.05, 0.95, (c, b))
                t = np.zeros((c, b))
                t[rng.integers(0, c, b), np.arange(b)] = 1
                w = rng.uniform(0.5, 2, (c, b))
                mask = (rng.uniform(size=(c, b)) > 0.3)
                delta = float(rng.uniform(0.2, 2))
                norm = ["batch-size", "all-elements",
                        "none"][i % 3]
                denom = {"batch-size": b,
                         "all-elements": c * b,
                         "none": 1}[norm]
                e = env(
                    f"y={lit(y)};t={lit(t)};w={lit(w)};"
                    f"m={lit(mask.astype(float))};"
                    f"ce=crossentropy(y,t,w,'Mask',m,"
                    f"'NormalizationFactor','{norm}');"
                    f"cem=crossentropy(y,t,"
                    f"'ClassificationMode','multilabel',"
                    f"'Reduction','none');"
                    f"l1=l1loss(y,t,w,'Mask',m,"
                    f"'NormalizationFactor','{norm}');"
                    f"l2=l2loss(y,t,'Reduction','none');"
                    f"hb=huber(y,t,'TransitionPoint',"
                    f"{delta!r},'NormalizationFactor',"
                    f"'{norm}');")
                cases += 1
                mw = mask * w
                count(e["ce"], np.sum(
                    mw * (-t * np.log(y))) / denom)
                count(e["cem"], -(t * np.log(y)
                                  + (1 - t)
                                  * np.log(1 - y)))
                count(e["l1"], np.sum(
                    mw * np.abs(y - t)) / denom)
                count(e["l2"], (y - t) ** 2)
                d = np.abs(y - t)
                count(e["hb"], np.sum(np.where(
                    d <= delta, 0.5 * d ** 2,
                    delta * (d - 0.5 * delta))) / denom)

            # --- optimizers, 200 draws ---
            for i in range(200):
                c, b = int(rng.integers(1, 5)), \
                    int(rng.integers(1, 5))
                p = rng.normal(size=(c, b))
                g = rng.normal(size=(c, b))
                m0 = rng.normal(0, 0.1, (c, b))
                v0 = rng.uniform(0, 0.1, (c, b))
                itn = int(rng.integers(1, 50))
                lr = float(rng.uniform(0.0005, 0.05))
                b1 = float(rng.uniform(0.5, 0.99))
                b2 = float(rng.uniform(0.9, 0.9999))
                mom = float(rng.uniform(0.1, 0.99))
                empty = i % 4 == 0
                m_src = "[]" if empty else lit(m0)
                v_src = "[]" if empty else lit(v0)
                mm = np.zeros_like(p) if empty else m0
                vv = np.zeros_like(p) if empty else v0
                e = env(
                    f"p={lit(p)};g={lit(g)};"
                    f"[pa,ma,va]=adamupdate(p,g,{m_src},"
                    f"{v_src},{itn},{lr!r},{b1!r},"
                    f"{b2!r});"
                    f"[pr,vr]=rmspropupdate(p,g,{v_src},"
                    f"{lr!r},{b2!r});"
                    f"[ps,vs]=sgdmupdate(p,g,{m_src},"
                    f"{lr!r},{mom!r});")
                cases += 1
                m_new = b1 * mm + (1 - b1) * g
                v_new = b2 * vv + (1 - b2) * g ** 2
                count(e["ma"], m_new)
                count(e["va"], v_new)
                count(e["pa"], p - lr
                      * (m_new / (1 - b1 ** itn))
                      / (np.sqrt(v_new
                                 / (1 - b2 ** itn))
                         + 1e-8))
                vr = b2 * vv + (1 - b2) * g ** 2
                count(e["vr"], vr)
                count(e["pr"],
                      p - lr * g / (np.sqrt(vr) + 1e-8))
                vel = mom * mm - lr * g
                count(e["vs"], vel)
                count(e["ps"], p + vel)

            # --- cell/struct params, 20 draws ---
            for i in range(20):
                p1, p2 = rng.normal(size=(2, 2)), \
                    rng.normal(size=(1, 3))
                g1, g2 = rng.normal(size=(2, 2)), \
                    rng.normal(size=(1, 3))
                e = env(
                    f"pc={{{lit(p1)},{lit(p2)}}};"
                    f"gc={{{lit(g1)},{lit(g2)}}};"
                    f"[pc2,mc,vc]=adamupdate(pc,gc,[],[],1);"
                    f"s.W={lit(p1)};s.b={lit(p2)};"
                    f"gs.W={lit(g1)};gs.b={lit(g2)};"
                    f"[s2,vs]=sgdmupdate(s,gs,[]);")
                cases += 1
                count(e["pc2"].data[0][0],
                      p1 - 0.001 * np.sign(g1)
                      * np.abs(g1)
                      / (np.abs(g1) + 1e-8))
                count(e["pc2"].data[0][1],
                      p2 - 0.001 * g2
                      / (np.abs(g2) + 1e-8))
                count(e["s2"].data[0][0]["W"],
                      p1 - 0.01 * g1)
                count(e["s2"].data[0][0]["b"],
                      p2 - 0.01 * g2)

            # --- invalid inputs, 40 cases ---
            invalid = []
            for i in range(10):
                invalid.append(
                    f"[p,m,v]=adamupdate(1,0.5,[],[],{-i});")
                invalid.append(
                    f"l=huber([1],[1],'TransitionPoint',"
                    f"{-i});")
                invalid.append(
                    f"l=l2loss([1 2],[1 2],'Reduction',"
                    f"'mean{i}');")
                invalid.append(
                    f"[p,v]=sgdmupdate(1,0.5,[],{-0.01*i},"
                    f"0.9);")
            for src in invalid:
                cases += 1
                elements += 1
                try:
                    env(src)
                    mismatches += 1
                except Exception:
                    pass

        print(f"fuzz526 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(cases, 3 * (200 + 200 + 200 + 20
                                     + 40))
        self.assertEqual(elements, 104530)
        self.assertEqual(mismatches, 0)

    def test_d1_dlarray_object(self):
        e = env("a=exist('dlarray');")
        self.assertEqual(e["a"][0, 0], 5)

    def test_d2_autodiff(self):
        e = env("a=exist('dlgradient');b=exist('dlfeval');")
        self.assertEqual((e["a"][0, 0], e["b"][0, 0]),
                         (5, 5))

    def test_d3_catalog_remainder(self):
        names = ("dlnetwork trainNetwork layerGraph "
                 "trainingOptions reluLayer softmaxLayer "
                 "fullyconnect batchnorm").split()
        src = "".join(f"a{i}=exist('{n}');" for i, n
                      in enumerate(names))
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(names))],
            [5] * len(names))

    def test_d4_formatted_dlarray_permute(self):
        # step 529: y is a dlarray object; read its data
        e = env("x=dlarray([1 2;3 4],'CB');y=softmax(x);"
                "z=extractdata(y);")
        self.assertTrue(np.allclose(
            e["z"].sum(axis=0), 1.0))

    def test_d5_table_params(self):
        e = env("p=table({[1 2]});g=table({[0.5 0.5]});"
                "[p2,v]=sgdmupdate(p,g,[]);")
        self.assertEqual(e["p2"].shape[0], 1)

    def test_d6_weights_format_vector(self):
        # channel weights [10 20] with WeightsFormat 'UC'
        e = env("l=l2loss([1 1 1;2 2 2],zeros(2,3),"
                "[10 20],'WeightsFormat','UC',"
                "'NormalizationFactor','none');")
        self.assertAlmostEqual(e["l"][0, 0],
                               10 * 3 * 1 + 20 * 3 * 4)

    def test_d7_target_categories(self):
        # step 529: documented form is 'exclusive' (default)
        # / 'independent'; the numeric form was undocumented
        e = env("l=crossentropy([0.8;0.2],[1;0],"
                "'TargetCategories','exclusive');")
        self.assertAlmostEqual(e["l"][0, 0],
                               -math.log(0.8))


if __name__ == "__main__":
    unittest.main()
