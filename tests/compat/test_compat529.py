#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 529: closing the D1-D8 catalogue of the
step-526 Deep Learning core (Lane 1).

Contracts read from the official MathWorks pages before
building (see compat529-fa.md).  D5, D6 and D7 are closed;
D1, D2, D3, D4 and D8 are semi-closed with the labelled
remainders in compat529-fa.md; no pin remains.  Twenty-one
new names and twenty-eight overrides, all in
ext_compat529.py; mr.py untouched.  Seeded fuzz against
independent references: closed forms for dlarray operations,
losses with WeightsFormat/mask-included/TargetCategories
and table optimizers, and central finite differences for
dlgradient (MLP, batchnorm and loss gradients).  The
step-526 fuzz was re-run after removing its seven pins:
1,980 cases, 104,530 elements, 0 mismatches.
"""
import math
import unittest

import numpy as np

import mr

NEW = ("dlarray extractdata dims stripdims finddim "
       "isdlarray dlgradient dlfeval fullyconnect batchnorm "
       "reluLayer softmaxLayer featureInputLayer "
       "fullyConnectedLayer classificationLayer "
       "regressionLayer layerGraph dlnetwork forward "
       "trainingOptions trainNetwork").split()
REJECTED = ("dlArray fullyConnect batchNorm "
            "trainingoptions dlgradients reluLayers").split()


def env(src):
    return mr.run_source(src).env


def lit(x):
    x = np.atleast_2d(np.asarray(x, dtype=float))
    return "[" + ";".join(
        " ".join(repr(float(v)) for v in row)
        for row in x) + "]"


class TestCompat529(unittest.TestCase):
    def test_exist_new_and_rejected(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NEW))
        src += "".join(f"b{i}=exist('{n}');"
                       for i, n in enumerate(REJECTED))
        e = env(src)
        self.assertEqual([e[f"a{i}"][0, 0]
                          for i in range(len(NEW))],
                         [5] * len(NEW))
        self.assertEqual(
            [e[f"b{i}"][0, 0] for i in range(len(REJECTED))],
            [0] * len(REJECTED))

    def test_d1_d4_dlarray_object_and_permute(self):
        e = env(
            "x=dlarray([1 2;3 4],'BC');"
            "a=dims(x);b=extractdata(x);c=class(x);"
            "d=isa(x,'dlarray');f=isobject(x);"
            "g=isdlarray(x);h=finddim(x,'B');"
            "i=finddim(x,'T');j=size(x);k=numel(x);"
            "y=stripdims(x);l=dims(y);"
            "z=dlarray([1 2 3],'C');m=dims(z);"
            "n=extractdata(z);"
            "p=extractdata(dlarray([1 2;3 4],'CB')');"
            "w=dlarray([1 2;3 4]);q=extractdata(w(2));"
            "r=fieldnames(x);")
        # 'BC' permutes to canonical 'CB': data transposed
        self.assertEqual(e["a"], "CB")
        self.assertTrue(np.allclose(e["b"], [[1, 3], [2, 4]]))
        self.assertEqual(e["c"], "dlarray")
        self.assertTrue(e["d"][0, 0] and e["f"][0, 0]
                        and e["g"][0, 0])
        self.assertEqual(e["h"][0, 0], 2)
        self.assertEqual(e["i"].size, 0)
        self.assertTrue(np.allclose(e["j"], [[2, 2]]))
        self.assertEqual(e["k"][0, 0], 4)
        self.assertEqual(e["l"], "")
        self.assertEqual(e["m"], "CU")
        self.assertTrue(np.allclose(e["n"], [[1], [2], [3]]))
        self.assertTrue(np.allclose(e["p"], [[1, 3], [2, 4]]))
        self.assertEqual(e["q"][0, 0], 3)
        names = [row[0] for row in e["r"].data]
        self.assertNotIn("DlKind", names)

    def test_d2_autodiff_anchors(self):
        # documented Rosenbrock example, gradient by hand:
        # f(-1,2)=104, grad=[396 200]
        e = env(
            "[f,g]=dlfeval(@(x) deal("
            "100*(x(2)-x(1).^2).^2+(1-x(1)).^2,"
            "dlgradient(100*(x(2)-x(1).^2).^2+(1-x(1)).^2,x)),"
            "dlarray([-1,2]));"
            "a=extractdata(f);b=extractdata(g);")
        self.assertAlmostEqual(e["a"][0, 0], 104.0)
        self.assertTrue(np.allclose(e["b"], [[396, 200]]))
        # untraced dlgradient and higher derivatives error
        for src in (
                "g=dlgradient(dlarray(1),dlarray(2));",
                "[f,g]=dlfeval(@(x) deal(sum(x.^2,'all'),"
                "dlgradient(sum(x.^2,'all'),x,"
                "'EnableHigherDerivatives',true)),"
                "dlarray([1 2]));",
                "[f,g]=dlfeval(@(x) deal(sum(x,'all'),"
                "dlgradient(sum(x,'all'),x)),[1 2]);"):
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_d3_catalog_and_training(self):
        e = env(
            "layers=[featureInputLayer(2);"
            "fullyConnectedLayer(3,'Name','fc');reluLayer;"
            "softmaxLayer;classificationLayer];"
            "net=dlnetwork(layers);"
            "a=height(net.Learnables);b=class(net);"
            "c=net.Initialized;"
            "y=forward(net,dlarray([1;0],'CB'));"
            "d=sum(extractdata(y));"
            "o1=trainingOptions('sgdm');"
            "o2=trainingOptions('adam');"
            "o3=trainingOptions('rmsprop');"
            "g=layerGraph(layers);h=height(g.Connections);")
        self.assertEqual(e["a"][0, 0], 2)
        self.assertEqual(e["b"], "dlnetwork")
        self.assertTrue(e["c"][0, 0])
        self.assertAlmostEqual(e["d"][0, 0], 1.0)
        self.assertEqual(e["h"][0, 0], 4)
        o1 = e["o1"].data[0][0]
        o2 = e["o2"].data[0][0]
        o3 = e["o3"].data[0][0]
        self.assertEqual(o1["InitialLearnRate"][0, 0], 0.01)
        self.assertEqual(o1["Momentum"][0, 0], 0.9)
        self.assertEqual(o1["MaxEpochs"][0, 0], 30)
        self.assertEqual(o1["MiniBatchSize"][0, 0], 128)
        self.assertEqual(o2["InitialLearnRate"][0, 0], 0.001)
        self.assertEqual(o2["GradientDecayFactor"][0, 0], 0.9)
        self.assertEqual(
            o2["SquaredGradientDecayFactor"][0, 0], 0.999)
        self.assertEqual(
            o3["SquaredGradientDecayFactor"][0, 0], 0.9)
        # trainNetwork actually learns two separable blobs
        e = env(
            "rng(7);"
            "X=[randn(20,2)-2;randn(20,2)+2];"
            "Y=[ones(20,1);2*ones(20,1)];"
            "layers=[featureInputLayer(2,"
            "'Normalization','zscore');"
            "fullyConnectedLayer(8);reluLayer;"
            "fullyConnectedLayer(2);softmaxLayer;"
            "classificationLayer];"
            "[net,info]=trainNetwork(X,Y,layers,"
            "trainingOptions('adam','MaxEpochs',30,"
            "'MiniBatchSize',10,'Verbose',false,"
            "'Shuffle','every-epoch'));"
            "a=info.TrainingAccuracy(end);"
            "b=info.TrainingLoss(1);"
            "c=info.TrainingLoss(end);")
        self.assertEqual(e["a"][0, 0], 1.0)
        self.assertLess(e["c"][0, 0], e["b"][0, 0])
        # fullyconnect / batchnorm anchors
        e = env(
            "y=fullyconnect(dlarray([1;2],'CB'),[1 1;2 0],"
            "[10;20]);a=extractdata(y);"
            "[y2,mu,v]=batchnorm(dlarray([1 3;2 4],'CB'),"
            "[0;0],[1;1]);b=extractdata(y2);"
            "[y3,mu2,v2]=batchnorm(dlarray([1 3],'CB'),0,1,"
            "0,1);c=mu2;d=v2;"
            "y4=batchnorm(dlarray([1 3],'CB'),0,1,2,4);"
            "f=extractdata(y4);")
        self.assertTrue(np.allclose(e["a"], [[13], [22]]))
        # channel means 2 and 3, population variances 1
        self.assertTrue(np.allclose(
            e["b"], np.array([[-1, 1], [-1, 1]], dtype=float)
            / math.sqrt(1 + 1e-5)))
        # running update: (1-0.1)*0+0.1*2, (1-0.1)*1+0.1*1
        self.assertAlmostEqual(e["c"][0, 0], 0.2)
        self.assertAlmostEqual(e["d"][0, 0], 1.0)
        # trained statistics: (x-2)/sqrt(4+1e-5)
        self.assertTrue(np.allclose(
            e["f"], np.array([[-1, 1]], dtype=float)
            / math.sqrt(4 + 1e-5)))

    def test_d5_table_params(self):
        e = env(
            "p=table({'fc';'fc'},{'Weights';'Bias'},"
            "{[1 2];[3]},'VariableNames',"
            "{'Layer','Parameter','Value'});"
            "g=table({'fc';'fc'},{'Weights';'Bias'},"
            "{[0.5 -0.5];[1]},'VariableNames',"
            "{'Layer','Parameter','Value'});"
            "[p2,v]=sgdmupdate(p,g,[]);"
            "[p3,m,v3]=adamupdate(p,g,[],[],1);"
            "a=height(p2);")
        self.assertEqual(e["a"][0, 0], 2)
        w = e["p2"].cols[2].data[0][0]
        self.assertTrue(np.allclose(w, [[0.995, 2.005]]))
        w3 = e["p3"].cols[2].data[0][0]
        self.assertTrue(np.allclose(
            w3, [[1 - 0.001, 2 + 0.001]], atol=1e-6))
        with self.assertRaises(Exception):
            env("p=table({'fc'},{'Weights'},{[1]},"
                "'VariableNames',{'Layer','Parameter',"
                "'Value'});"
                "g=table({'fc'},{'Bias'},{[1]},"
                "'VariableNames',{'Layer','Parameter',"
                "'Value'});[p2,v]=sgdmupdate(p,g,[]);")

    def test_d6_d7_d8_losses(self):
        e = env(
            "a=l2loss([1 1 1;2 2 2],zeros(2,3),[10 20],"
            "'WeightsFormat','UC',"
            "'NormalizationFactor','none');"
            "b=l2loss([1 1;2 2],zeros(2,2),[10;20],"
            "'WeightsFormat','BU',"
            "'NormalizationFactor','none');"
            "c=crossentropy([0.8;0.2],[1;0],"
            "'TargetCategories','exclusive');"
            "d=crossentropy([0.8;0.2],[1;0],"
            "'TargetCategories','independent',"
            "'NormalizationFactor','none');"
            "f=l1loss([1 2;3 4],zeros(2,2),"
            "'Mask',[1 0;1 1],"
            "'NormalizationFactor','mask-included');"
            "g=crossentropy([0;1],[1;0]);"
            "h=crossentropy([0;1],[0;1]);")
        self.assertAlmostEqual(e["a"][0, 0], 270.0)
        # BU: batch weights 10,20 over columns
        self.assertAlmostEqual(
            e["b"][0, 0], 10 * (1 + 4) + 20 * (1 + 4))
        self.assertAlmostEqual(e["c"][0, 0], -math.log(0.8))
        self.assertAlmostEqual(
            e["d"][0, 0],
            -math.log(0.8) - math.log(0.8))
        # mask-included: obs1 (1+3)/2, obs2 4/1
        self.assertAlmostEqual(e["f"][0, 0], 2 + 4)
        # D8 labelled limit: no log clipping
        self.assertTrue(math.isinf(e["g"][0, 0]))
        self.assertAlmostEqual(e["h"][0, 0], 0.0)
        for src in (
                "l=crossentropy([0.8;0.2],[1;0],"
                "'TargetCategories',[1;2]);",
                "l=l1loss([1],[1],"
                "'NormalizationFactor','mask-included');",
                "l=l2loss([1 2],[0 0],[1 2 3],"
                "'WeightsFormat','UC');"):
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_invalid_inputs_error(self):
        for src in (
                "x=dlarray([1 2],'CX');",
                "x=dlarray([1 2],'CC');",
                "x=extractdata([1 2]);",
                "y=fullyconnect(dlarray([1;2],'CB'),[1 1 1],0);",
                "y=batchnorm(dlarray([1 2],'CB'),[0;0],[1;1]);",
                "o=trainingOptions('sgdm','Momentum',2);",
                "o=trainingOptions('adam','Momentum',0.9);",
                "net=trainNetwork([1 2;3 4],[1;2],"
                "[reluLayer;softmaxLayer],"
                "trainingOptions('sgdm'));",
                "l=reluLayer('Name',1);",
                "g=dlgradient(dlarray([1 2]),dlarray([1 2]));",
        ):
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_seeded_fuzz(self):
        cases = elements = mismatches = 0

        def count(got, want, tol=1e-9):
            nonlocal elements, mismatches
            got = np.asarray(got, dtype=float)
            want = np.asarray(want, dtype=float)
            elements += want.size
            mismatches += int(np.sum(
                ~np.isclose(got, want, rtol=tol,
                            atol=tol)))

        rng = np.random.default_rng(529529)

        # --- dlarray ops, 150 draws ---
        for i in range(150):
            c, b = int(rng.integers(2, 6)), \
                int(rng.integers(1, 6))
            x = rng.normal(0, 2, (c, b))
            w = rng.normal(0, 1, (c, c))
            e = env(
                f"x=dlarray({lit(x)},'CB');"
                f"r=extractdata(relu(x));"
                f"s=extractdata(softmax(x));"
                f"t=extractdata(x.*x+1);"
                f"u=extractdata({lit(w)}*x);"
                f"v=extractdata(sum(x,2));"
                f"z=extractdata(dlarray({lit(x.T)},'BC'));")
            cases += 1
            count(e["r"], np.maximum(x, 0))
            zz = np.exp(x - x.max(axis=0, keepdims=True))
            count(e["s"], zz / zz.sum(axis=0, keepdims=True))
            count(e["t"], x * x + 1)
            count(e["u"], w @ x)
            count(e["v"], x.sum(axis=1, keepdims=True))
            count(e["z"], x)  # BC permutes back to CB data

        # --- autodiff vs finite differences, 60 draws ---
        for i in range(60):
            nin, nh, nout, b = 3, 4, 2, 3
            w1 = rng.normal(0, 0.7, (nh, nin))
            b1 = rng.normal(0, 0.3, (nh, 1))
            w2 = rng.normal(0, 0.7, (nout, nh))
            b2 = rng.normal(0, 0.3, (nout, 1))
            x = rng.normal(0, 1, (nin, b))
            t = np.zeros((nout, b))
            t[rng.integers(0, nout, b), np.arange(b)] = 1
            expr = ("crossentropy(softmax(fullyconnect("
                    "relu(fullyconnect(dlarray(X,'CB'),"
                    "p.W1,p.b1)),p.W2,p.b2)),T)")
            e = env(
                f"X={lit(x)};T={lit(t)};"
                f"p.W1=dlarray({lit(w1)});"
                f"p.b1=dlarray({lit(b1)});"
                f"p.W2=dlarray({lit(w2)});"
                f"p.b2=dlarray({lit(b2)});"
                f"[loss,grads]=dlfeval(@(p) deal({expr},"
                f"dlgradient({expr},p)),p);"
                f"gW1=extractdata(grads.W1);"
                f"gb1=extractdata(grads.b1);"
                f"gW2=extractdata(grads.W2);"
                f"gb2=extractdata(grads.b2);")
            cases += 1

            def loss_np(w1_, b1_, w2_, b2_):
                h = np.maximum(w1_ @ x + b1_, 0)
                z = w2_ @ h + b2_
                z = z - z.max(axis=0, keepdims=True)
                pr = np.exp(z) / np.exp(z).sum(
                    axis=0, keepdims=True)
                return float(np.sum(-t * np.log(pr)) / b)

            eps = 1e-6
            for got, base, which in (
                    (e["gW1"], w1, 0), (e["gb1"], b1, 1),
                    (e["gW2"], w2, 2), (e["gb2"], b2, 3)):
                fd = np.zeros_like(base)
                for idx in np.ndindex(base.shape):
                    args = [w1.copy(), b1.copy(),
                            w2.copy(), b2.copy()]
                    args[which][idx] += eps
                    lp = loss_np(*args)
                    args[which][idx] -= 2 * eps
                    fd[idx] = (lp - loss_np(*args)) / (2 * eps)
                count(got, fd, tol=1e-5)

        # --- batchnorm gradient vs finite differences ---
        for i in range(40):
            c, b = int(rng.integers(2, 5)), \
                int(rng.integers(3, 7))
            x = rng.normal(0, 2, (c, b))
            offset = rng.normal(0, 0.5, (c, 1))
            scale = rng.normal(1, 0.3, (c, 1))
            expr = ("sum(batchnorm(x,offset,scale).^2,"
                    "'all')")
            e = env(
                f"offset={lit(offset)};scale={lit(scale)};"
                f"[f,g]=dlfeval(@(x) deal({expr},"
                f"dlgradient({expr},x)),"
                f"dlarray({lit(x)},'CB'));"
                f"gx=extractdata(g);")
            cases += 1

            def bn_loss(x_):
                mu = x_.mean(axis=1, keepdims=True)
                var = x_.var(axis=1, keepdims=True)
                y = scale * (x_ - mu) / np.sqrt(var + 1e-5) \
                    + offset
                return float(np.sum(y ** 2))

            eps = 1e-6
            fd = np.zeros_like(x)
            for idx in np.ndindex(x.shape):
                xp = x.copy()
                xp[idx] += eps
                xm = x.copy()
                xm[idx] -= eps
                fd[idx] = (bn_loss(xp) - bn_loss(xm)) \
                    / (2 * eps)
            count(e["gx"], fd, tol=1e-5)

        # --- losses: WeightsFormat / mask-included / TC ---
        for i in range(150):
            c, b = int(rng.integers(2, 6)), \
                int(rng.integers(1, 7))
            y = rng.uniform(0.05, 0.95, (c, b))
            t = np.zeros((c, b))
            t[rng.integers(0, c, b), np.arange(b)] = 1
            wc = rng.uniform(0.5, 2, (1, c))
            wb = rng.uniform(0.5, 2, (b, 1))
            mask = (rng.uniform(size=(c, b)) > 0.3)
            e = env(
                f"y={lit(y)};t={lit(t)};"
                f"a=crossentropy(y,t,{lit(wc)},"
                f"'WeightsFormat','UC');"
                f"d=l2loss(y,t,{lit(wb)},"
                f"'WeightsFormat','BU',"
                f"'NormalizationFactor','none');"
                f"f=crossentropy(y,t,'Mask',"
                f"{lit(mask.astype(float))},"
                f"'NormalizationFactor','mask-included');"
                f"g=crossentropy(y,t,'TargetCategories',"
                f"'independent','Reduction','none');")
            cases += 1
            count(e["a"], np.sum(
                wc.T * (-t * np.log(y))) / b)
            count(e["d"], np.sum(wb.T * (y - t) ** 2))
            per = np.sum(mask * (-t * np.log(y)), axis=0)
            cnt = mask.sum(axis=0)
            count(e["f"], np.sum(np.where(
                cnt > 0, per / np.maximum(cnt, 1), 0.0)))
            count(e["g"], -(t * np.log(y)
                            + (1 - t) * np.log(1 - y)))

        # --- table optimizers, 100 draws ---
        for i in range(100):
            w = rng.normal(size=(2, 3))
            bv = rng.normal(size=(2, 1))
            gw = rng.normal(size=(2, 3))
            gb = rng.normal(size=(2, 1))
            tbl = ("table({'fc';'fc'},{'Weights';'Bias'},"
                   "{%s;%s},'VariableNames',"
                   "{'Layer','Parameter','Value'})")
            e = env(
                f"p={tbl % (lit(w), lit(bv))};"
                f"g={tbl % (lit(gw), lit(gb))};"
                f"[pa,ma,va]=adamupdate(p,g,[],[],3);"
                f"[ps,vs]=sgdmupdate(p,g,[]);")
            cases += 1
            for got_tbl, want_w, want_b in (
                    (e["pa"],
                     w - 0.001 * (0.1 * gw / (1 - 0.9 ** 3))
                     / (np.sqrt(0.001 * gw ** 2
                                / (1 - 0.999 ** 3)) + 1e-8),
                     bv - 0.001 * (0.1 * gb / (1 - 0.9 ** 3))
                     / (np.sqrt(0.001 * gb ** 2
                                / (1 - 0.999 ** 3)) + 1e-8)),
                    (e["ps"], w - 0.01 * gw, bv - 0.01 * gb)):
                count(got_tbl.cols[2].data[0][0], want_w)
                count(got_tbl.cols[2].data[1][0], want_b)

        # --- invalid inputs, 40 cases ---
        invalid = []
        for i in range(10):
            invalid.append(
                f"x=dlarray([1 2],'C{i}');")
            invalid.append(
                f"l=crossentropy([0.5;0.5],[1;0],"
                f"'TargetCategories','mode{i}');")
            invalid.append(
                f"o=trainingOptions('solver{i}');")
            invalid.append(
                f"y=batchnorm(dlarray([1 2],'CB'),0,1,"
                f"'Epsilon',{-i});")
        for src in invalid:
            cases += 1
            elements += 1
            try:
                env(src)
                mismatches += 1
            except Exception:
                pass

        print(f"compat529 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(cases, 150 + 60 + 40 + 150 + 100 + 40)
        self.assertEqual(mismatches, 0)


if __name__ == "__main__":
    unittest.main()
