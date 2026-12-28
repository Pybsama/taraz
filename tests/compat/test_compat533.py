#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 533: closing the D1-D8 catalogue of the
step-530 Predictive Maintenance core (Lane 1).

Contracts read from the official MathWorks pages before
building (see compat533-fa.md).  D1, D4, D5, D6 and D7 are
closed; D2 and D3 are semi-closed with the labelled
remainders in compat533-fa.md; D8 keeps its labelled
interpretations with anchors here.  Eighteen new names and
fifteen overrides, all in ext_compat533.py; mr.py untouched.
The D4 pin of step 530 put named columns on a matrix cell,
which MathWorks does not document; it now errors explicitly
and the pin was corrected to the documented table form.
Seeded fuzz against independent references: loop-written
band/gear metrics, analytic sinusoid components for the
TSA filters, AM envelope, TSA phase grid, tachometer period
and order amplitude, closed-form time features and a
periodogram-written frequency reference.
"""
import math
import os
import tempfile
import unittest

import numpy as np
from scipy import stats

import mr

NEW = ("envspectrum tsa tachorpm tsaregular tsaresidual "
       "tsadifference orderspectrum ordertrack "
       "signalTimeFeatureExtractor "
       "signalFrequencyFeatureExtractor "
       "diagnosticFeatureDesigner fileEnsembleDatastore "
       "workspaceEnsemble readMember writeMember findIndex "
       "refresh writeToLastMemberRead").split()
REJECTED = ("envSpectrum tsaDifference orderSpectrum "
            "tachoRpm signalFeatureExtractor fileEnsemble "
            "workspaceEnsembleDatastore "
            "diagnosticDesigner").split()


def env(src):
    return mr.run_source(src).env


def lit(x):
    x = np.atleast_2d(np.asarray(x, dtype=float))
    return "[" + ";".join(
        " ".join(repr(float(v)) for v in row)
        for row in x) + "]"


def ref_metrics(psd, freq, fb):
    out = []
    for lo, hi in fb:
        seg = [(f, p) for f, p in zip(freq, psd)
               if lo <= f <= hi]
        peak_f, peak_p = max(seg, key=lambda t: t[1])
        power = sum((seg[i + 1][0] - seg[i][0])
                    * (seg[i + 1][1] + seg[i][1]) / 2
                    for i in range(len(seg) - 1))
        out.extend([peak_p, peak_f, power])
    out.append(sum(out[2::3]))
    return np.array(out)


def ref_gear(datasets):
    rows = []
    res_vars = []
    for tsa, dif, reg, res in datasets:
        rms = math.sqrt(np.mean(tsa ** 2))
        kurt = stats.kurtosis(tsa, bias=False) + 3
        crest = np.max(np.abs(tsa)) / rms
        c = dif - dif.mean()
        fm4 = len(dif) * np.sum(c ** 4) / np.sum(c ** 2) ** 2
        m6a = len(dif) ** 2 * np.sum(c ** 6) \
            / np.sum(c ** 2) ** 3
        m8a = len(dif) ** 3 * np.sum(c ** 8) \
            / np.sum(c ** 2) ** 4
        amp = np.sum(np.abs(np.fft.fft(reg))) / len(reg)
        fm0 = (np.max(tsa) - np.min(tsa)) / amp
        er = np.std(dif, ddof=1) / np.std(reg, ddof=1)
        res_vars.append(np.var(res, ddof=1))
        na4 = np.mean((res - res.mean()) ** 4) \
            / np.mean(res_vars) ** 2
        rows.append([rms, kurt, crest, fm4, m6a, m8a,
                     fm0, er, na4])
    return np.array(rows)


class TestCompat533(unittest.TestCase):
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

    def test_d1_d4_table_and_named_columns(self):
        e = env(
            "T=table({[1;2;1];[2;1;2]},{[0;1;2];[0;1;2]});"
            "[m,info]=faultBandMetrics(T,[0 2]);"
            "S=table([0;1;2],[1;2;1],'VariableNames',"
            "{'F','Pxx'});"
            "T2=table({S;S},'VariableNames',{'spectrum'});"
            "[m2,info2]=faultBandMetrics(T2,[0 2],"
            "'SpectrumColumn','Pxx','FrequencyColumn','F',"
            "'DataVariable','spectrum');"
            "m3=faultBandMetrics({S},[0 2],"
            "'SpectrumColumn','Pxx','FrequencyColumn','F');"
            "tt=timetable(seconds((0:2)'),[1;2;1],[0;1;2],"
            "'VariableNames',{'Pxx','F'});"
            "m4=faultBandMetrics(tt,[0 2],"
            "'SpectrumColumn','Pxx','FrequencyColumn','F');")
        self.assertTrue(np.allclose(
            np.column_stack([c.ravel()
                             for c in e["m"].cols]),
            [[2, 1, 3, 3], [2, 0, 3, 3]]))
        info = e["info"].data[0][0]
        self.assertEqual(info["SpectrumColumn"], "Var1")
        self.assertEqual(info["FrequencyColumn"], "Var2")
        self.assertTrue(np.allclose(
            np.column_stack([c.ravel()
                             for c in e["m2"].cols]),
            [[2, 1, 3, 3], [2, 1, 3, 3]]))
        info2 = e["info2"].data[0][0]
        self.assertEqual(info2["SpectrumColumn"], "Pxx")
        self.assertEqual(info2["FrequencyColumn"], "F")
        self.assertEqual(info2["DataVariable"], "spectrum")
        self.assertEqual(e["m3"].cols[0][0, 0], 2.0)
        self.assertEqual(e["m4"].cols[0][0, 0], 2.0)
        # undocumented pin form errors explicitly
        with self.assertRaises(Exception):
            env("m=faultBandMetrics({[1 0;2 1;1 2]},"
                "[0 2],'SpectrumColumn','Pxx',"
                "'FrequencyColumn','F');")

    def test_d5_gear_table_sortby_positional(self):
        sig = [np.array([1., 2, 3, 4]),
               np.array([2., 2, 3, 5])]
        dif = [np.array([.5, .1, .2, .3]),
               np.array([.1, .4, .2, .2])]
        reg = [np.array([1., 1, 2, 2]),
               np.array([1., 2, 2, 3])]
        res = [np.array([.2, .3, .1, .4]),
               np.array([.3, .1, .2, .2])]
        cells = lambda vs: "{" + ";".join(
            lit(v.reshape(-1, 1)) for v in vs) + "}"
        src = (f"T=table({cells(sig[::-1])},"
               f"{cells(dif[::-1])},{cells(reg[::-1])},"
               f"{cells(res[::-1])},[2;1],'VariableNames',"
               "{'TSA','Diff','Reg','Res','Order'});"
               "[g,info]=gearConditionMetrics(T,'SortBy',"
               "'Order');"
               "g2=gearConditionMetrics(T,'TSA','Diff',"
               "'Reg','Res','SortBy','Order');"
               "g3=gearConditionMetrics(T,'TSA',[],'Reg',"
               "[]);")
        e = env(src)
        want = ref_gear(list(zip(sig, dif, reg, res)))
        got = np.column_stack([c.ravel()
                               for c in e["g"].cols])
        self.assertTrue(np.allclose(got, want))
        self.assertTrue(np.allclose(
            np.column_stack([c.ravel()
                             for c in e["g2"].cols]), want))
        info = e["info"].data[0][0]
        self.assertEqual(info["SignalVariable"], "TSA")
        self.assertEqual(info["SortBy"], "Order")
        # skipped signals give NaN metrics (documented)
        g3 = np.column_stack([c.ravel()
                              for c in e["g3"].cols])
        self.assertTrue(np.isnan(g3[0, 3]))
        self.assertTrue(np.isnan(g3[0, 8]))
        self.assertTrue(np.isfinite(g3[0, 0]))

    def test_d2_signal_side_analytic(self):
        e = env(
            "fs=1000;t=(0:999)'/fs;"
            "x=(1+0.5*cos(2*pi*10*t)).*cos(2*pi*300*t);"
            "[es,f,ev,tt]=envspectrum(x,fs,'Band',"
            "[250 350]);"
            "[es2,f2]=envspectrum(x,fs,'Method','hilbert',"
            "'Band',[250 350],'FilterOrder',50);"
            "y=sin(2*pi*10*(0:9999)'/500);"
            "[ta,tta,p,r]=tsa(y,500,0:0.1:19.9);"
            "xq=double(mod((0:1999)',100)<50);"
            "[rq,tq,tp]=tachorpm(xq,1000,'FitType',"
            "'linear');"
            "X=sin(2*pi*3*t)+2*sin(2*pi*51*t)"
            "+sin(2*pi*30*t)+0.5*sin(2*pi*54*t);"
            "Yreg=tsaregular(X,fs,180,17);"
            "Yres=tsaresidual(X,fs,180,17);"
            "Ydif=tsadifference(X,fs,180,17);"
            "xo=2*sin(2*pi*30*(0:9999)'/1000);"
            "[sp,o]=orderspectrum(xo,1000,"
            "600*ones(10000,1));"
            "[mg,ro,to]=ordertrack(xo,1000,"
            "600*ones(10000,1),3);")
        j = int(np.argmax(e["es"]))
        self.assertEqual(e["f"][j, 0], 10.0)
        self.assertAlmostEqual(e["es"][j, 0], 0.5,
                               delta=0.01)
        j2 = int(np.argmax(e["es2"]))
        self.assertEqual(e["f2"][j2, 0], 10.0)
        self.assertAlmostEqual(e["es2"][j2, 0], 0.5,
                               delta=0.05)
        self.assertEqual(e["ta"].shape, (50, 1))
        self.assertTrue(np.allclose(
            e["ta"].ravel(),
            np.sin(2 * np.pi * np.arange(50) / 50),
            atol=1e-9))
        self.assertEqual(e["r"][0, 0], 600.0)
        self.assertTrue(np.allclose(e["rq"], 600.0))
        t = np.arange(1000) / 1000
        shaft = np.sin(2 * np.pi * 3 * t)
        mesh = 2 * np.sin(2 * np.pi * 51 * t)
        side = 0.5 * np.sin(2 * np.pi * 54 * t)
        other = np.sin(2 * np.pi * 30 * t)
        # regular keeps shaft+mesh+first sideband (54=51+3)
        self.assertTrue(np.allclose(
            e["Yreg"].ravel(), shaft + mesh + side,
            atol=1e-9))
        # residual removes shaft+mesh, keeps side+other
        self.assertTrue(np.allclose(
            e["Yres"].ravel(), other + side, atol=1e-9))
        # difference removes regular, keeps other
        self.assertTrue(np.allclose(
            e["Ydif"].ravel(), other, atol=1e-9))
        j3 = int(np.argmax(e["sp"]))
        self.assertEqual(e["o"][j3, 0], 3.0)
        self.assertAlmostEqual(e["sp"][j3, 0],
                               math.sqrt(2), delta=1e-6)
        self.assertTrue(np.allclose(e["mg"], math.sqrt(2),
                                    atol=1e-6))

    def test_d3_extractors_and_designer(self):
        e = env(
            "sFE=signalTimeFeatureExtractor('SampleRate',"
            "1000,'Mean',true,'RMS',true,'PeakValue',true,"
            "'CrestFactor',true);"
            "[f,info,lim]=extract(sFE,[1;2;3;4]);"
            "sFE2=signalTimeFeatureExtractor('FrameSize',2,"
            "'RMS',true,'FeatureFormat','table');"
            "f2=extract(sFE2,[1;2;3;4]);"
            "fFE=signalFrequencyFeatureExtractor("
            "'SampleRate',1000,'MeanFrequency',true,"
            "'MedianFrequency',true,'BandPower',true,"
            "'PeakLocation',true);"
            "x=sin(2*pi*100*(0:999)'/1000);"
            "ff=extract(fFE,x);"
            "app=diagnosticFeatureDesigner;"
            "c=class(app);io=isobject(app);"
            "ct=class(sFE);")
        self.assertTrue(np.allclose(
            e["f"], [[2.5, math.sqrt(7.5), 4,
                      4 / math.sqrt(7.5)]]))
        info = e["info"].data[0][0]
        self.assertEqual(info["RMS"][0, 0], 2)
        self.assertTrue(np.allclose(e["lim"], [[1, 4]]))
        self.assertEqual(e["f2"].names, ["RMS"])
        self.assertTrue(np.allclose(
            e["f2"].cols[0].ravel(),
            [math.sqrt(2.5), math.sqrt(12.5)]))
        self.assertAlmostEqual(e["ff"][0, 0], 100.0,
                               delta=1.0)
        self.assertAlmostEqual(e["ff"][0, 1], 100.0,
                               delta=1.0)
        self.assertAlmostEqual(e["ff"][0, 2], 0.5,
                               delta=0.01)
        self.assertEqual(e["ff"][0, 3], 100.0)
        self.assertEqual(e["c"], "diagnosticFeatureDesigner")
        self.assertTrue(e["io"][0, 0])
        self.assertEqual(e["ct"],
                         "signalTimeFeatureExtractor")

    def test_d6_timetable_nonlinear(self):
        e = env(
            "x=sin(0.3*(1:200)');"
            "tt=timetable(seconds((0:199)'),x);"
            "v1=approximateEntropy(x);"
            "v2=approximateEntropy(tt);"
            "c1=correlationDimension(x,1,2);"
            "c2=correlationDimension(tt,1,2);"
            "[l1,es1,ld1]=lyapunovExponent(x,1,1,2);"
            "[l2,es2,ld2]=lyapunovExponent(tt);"
            "XR=phaseSpaceReconstruction(tt,1,2);")
        self.assertAlmostEqual(e["v1"][0, 0], e["v2"][0, 0],
                               places=12)
        self.assertAlmostEqual(e["c1"][0, 0], e["c2"][0, 0],
                               places=12)
        self.assertAlmostEqual(e["l1"][0, 0], e["l2"][0, 0],
                               places=12)
        self.assertEqual(e["XR"].shape, (199, 2))

    def test_d7_ensembles(self):
        with tempfile.TemporaryDirectory(
                dir=os.path.dirname(
                    os.path.abspath(__file__))) as tmp:
            for i in range(3):
                with open(os.path.join(
                        tmp, f"member{i}.mat"), "w") as fh:
                    fh.write("x")
            rel = os.path.relpath(tmp)
            e = env(
                f"ens=fileEnsembleDatastore('{rel}','.mat');"
                "n=ens.NumMembers;"
                "ens.ReadFcn=@(fn,vars) table({[1;2;1]},"
                "{[0;1;2]},'VariableNames',"
                "{'Pxx','F'});"
                "ens.DataVariables={'spectrum'};"
                "ens.SelectedVariables={'Pxx','F'};"
                "d=read(ens);h=hasdata(ens);"
                "ens=reset(ens);all=readall(ens);"
                "T=table({[1;2];[3;4]},{[0;1];[0;1]},"
                "[10;20],'VariableNames',"
                "{'Data','Freq','Id'});"
                "w=workspaceEnsemble(T,'DataVariables',"
                "{'Data'});"
                "wn=w.NumMembers;idx=findIndex(w,'Id',20);"
                "m=readMember(w,2);"
                "writeMember(w,1,struct('Data',[9;9]));"
                "m2=readMember(w,1);"
                "cw=class(w);")
        self.assertEqual(e["n"][0, 0], 3)
        self.assertEqual(e["d"].names, ["Pxx", "F"])
        self.assertTrue(e["h"][0, 0])
        self.assertEqual(e["all"].cols[0].data.__len__(), 3)
        self.assertEqual(e["wn"][0, 0], 2)
        self.assertEqual(e["idx"][0, 0], 2)
        self.assertTrue(np.array_equal(
            e["m"].cols[0].data[0][0], [[3.], [4.]]))
        self.assertTrue(np.array_equal(
            e["m2"].cols[0].data[0][0], [[9.], [9.]]))
        self.assertEqual(e["cw"], "workspaceEnsemble")

    def test_invalid_inputs_error(self):
        for src in (
                "m=faultBandMetrics(table({[1;2]}),[0 5]);",
                "g=gearConditionMetrics(table({[1;2]}),"
                "'SortBy','Nope');",
                "es=envspectrum([1;2;3],0);",
                "es=envspectrum(sin((1:100)'),1000,"
                "'Method','fft');",
                "ta=tsa(sin((1:100)'),100,[0.5 0.4]);",
                "r=tachorpm(ones(100,1),1000);",
                "Y=tsaregular(sin((1:100)'),1000,180,-1);",
                "sp=orderspectrum(sin((1:100)'),1000,"
                "600*ones(50,1));",
                "mg=ordertrack(sin((1:1000)'),1000,"
                "600*ones(1000,1),100);",
                "sFE=signalTimeFeatureExtractor('SNR',true);"
                "f=extract(sFE,[1;2;3]);",
                "sFE=signalTimeFeatureExtractor;"
                "f=extract(sFE,[1;2;3]);",
                "ens=fileEnsembleDatastore("
                "'/nonexistent-dir-533','.mat');",
                "w=workspaceEnsemble(table([1;2]));"
                "d=readMember(w,5);",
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
                            atol=1e-9)))

        rng = np.random.default_rng(533533)

        # --- fault metrics table forms, 120 draws ---
        for i in range(120):
            nfreq = int(rng.integers(30, 70))
            freq = np.arange(nfreq) * 0.5
            psd = rng.uniform(0.01, 2, nfreq)
            nbands = int(rng.integers(1, 5))
            edges = np.sort(rng.choice(
                nfreq, 2 * nbands, replace=False))
            fb = np.column_stack(
                [freq[edges[0::2]], freq[edges[1::2]]])
            form = i % 5
            if form == 0:
                src = (f"T=table({{{lit(psd.reshape(-1,1))}}},"
                       f"{{{lit(freq.reshape(-1,1))}}});"
                       f"m=faultBandMetrics(T,{lit(fb)});")
            elif form == 1:
                src = (f"S=table({lit(freq.reshape(-1,1))},"
                       f"{lit(psd.reshape(-1,1))},"
                       "'VariableNames',{'F','Pxx'});"
                       "T=table({S},'VariableNames',"
                       "{'spectrum'});"
                       f"m=faultBandMetrics(T,{lit(fb)},"
                       "'SpectrumColumn','Pxx',"
                       "'FrequencyColumn','F',"
                       "'DataVariable','spectrum');")
            elif form == 2:
                src = (f"S=table({lit(psd.reshape(-1,1))},"
                       f"{lit(freq.reshape(-1,1))},"
                       "'VariableNames',{'Pxx','F'});"
                       f"m=faultBandMetrics({{S}},{lit(fb)},"
                       "'SpectrumColumn','Pxx',"
                       "'FrequencyColumn','F');")
            elif form == 3:
                src = (f"T=table({{{lit(psd.reshape(-1,1))}}},"
                       f"{{{lit(freq.reshape(-1,1))}}});"
                       "ens=workspaceEnsemble(T);"
                       f"m=faultBandMetrics(ens,{lit(fb)});")
                pass
            else:
                src = (f"tt=timetable(seconds("
                       f"(0:{nfreq - 1})'),"
                       f"{lit(psd.reshape(-1,1))},"
                       f"{lit(freq.reshape(-1,1))},"
                       "'VariableNames',{'Pxx','F'});"
                       f"m=faultBandMetrics(tt,{lit(fb)},"
                       "'SpectrumColumn','Pxx',"
                       "'FrequencyColumn','F');")
            e = env(src)
            cases += 1
            count(np.array([c[0, 0] for c in e["m"].cols]),
                  ref_metrics(psd, freq, fb))

        # --- gear table with SortBy, 80 draws ---
        for i in range(80):
            datasets = []
            for _ in range(3):
                datasets.append(
                    [rng.normal(size=50) + rng.normal()
                     for _ in range(4)])
            order = [2, 0, 1] if i % 2 else [1, 2, 0]
            shuffled = [datasets[k] for k in order]
            # member r holds datasets[order[r]]; SortBy
            # value = chronological rank of that dataset
            sort_col = [order[r] + 1 for r in range(3)]
            cells = lambda vs: "{" + ";".join(
                lit(v.reshape(-1, 1)) for v in vs) + "}"
            src = (
                f"T=table({cells([d[0] for d in shuffled])},"
                f"{cells([d[1] for d in shuffled])},"
                f"{cells([d[2] for d in shuffled])},"
                f"{cells([d[3] for d in shuffled])},"
                f"{lit(np.array(sort_col).reshape(-1,1))},"
                "'VariableNames',{'TSA','Diff','Reg',"
                "'Res','Order'});")
            if i % 3 == 0:
                src += ("g=gearConditionMetrics(T,'TSA',"
                        "'Diff','Reg','Res','SortBy',"
                        "'Order');")
            else:
                src += ("g=gearConditionMetrics(T,"
                        "'SignalVariable','TSA',"
                        "'DifferenceVariable','Diff',"
                        "'RegularVariable','Reg',"
                        "'ResidualVariable','Res',"
                        "'SortBy','Order');")
            e = env(src)
            cases += 1
            count(np.column_stack(
                [c.ravel() for c in e["g"].cols]),
                ref_gear(datasets))

        # --- signal side analytic, 120 draws ---
        for i in range(120):
            kind = i % 6
            if kind == 0:
                # TSA filters: exact-bin sinusoids
                shaft_hz = float(rng.choice([2, 3, 5]))
                rpm = shaft_hz * 60
                mesh_order = int(rng.integers(8, 25))
                a1, a2, a3 = rng.uniform(0.5, 2, 3)
                other_order = 3 * mesh_order + 11
                t = np.arange(1000) / 1000
                shaft = a1 * np.sin(
                    2 * np.pi * shaft_hz * t)
                mesh = a2 * np.sin(
                    2 * np.pi * mesh_order * shaft_hz * t)
                side = a3 * np.sin(
                    2 * np.pi * (mesh_order + 1)
                    * shaft_hz * t)
                other = 0.7 * np.sin(
                    2 * np.pi * other_order * shaft_hz * t)
                x = shaft + mesh + side + other
                e = env(
                    f"X={lit(x.reshape(-1,1))};"
                    f"Yr=tsaregular(X,1000,{rpm},"
                    f"{mesh_order});"
                    f"Ys=tsaresidual(X,1000,{rpm},"
                    f"{mesh_order});"
                    f"Yd=tsadifference(X,1000,{rpm},"
                    f"{mesh_order});")
                cases += 1
                count(e["Yr"].ravel(), shaft + mesh + side)
                count(e["Ys"].ravel(), side + other)
                count(e["Yd"].ravel(), other)
            elif kind == 1:
                # AM envelope spectrum peak
                fm = int(rng.integers(5, 30))
                fc = int(rng.integers(200, 400))
                mod = float(rng.uniform(0.2, 0.9))
                e = env(
                    "fs=1000;t=(0:999)'/fs;"
                    f"x=(1+{mod!r}*cos(2*pi*{fm}*t))"
                    f".*cos(2*pi*{fc}*t);"
                    f"[es,f]=envspectrum(x,fs,'Band',"
                    f"[{fc - 50} {fc + 50}]);")
                cases += 1
                j = int(np.argmax(e["es"]))
                count(e["f"][j, 0], fm)
                count(e["es"][j, 0], mod, tol=0.05)
            elif kind == 2:
                # TSA phase grid
                f0 = int(rng.choice([5, 10, 20]))
                amp = float(rng.uniform(0.5, 2))
                period = 1 / f0
                e = env(
                    f"y={amp!r}*sin(2*pi*{f0}*(0:9999)'"
                    "/500);"
                    f"[ta,tt,p,r]=tsa(y,500,"
                    f"0:{period!r}:19.9);")
                cases += 1
                n_per = int(round(500 / f0))
                count(e["ta"].ravel(),
                      amp * np.sin(2 * np.pi
                                   * np.arange(n_per)
                                   / n_per))
                count(e["r"][0, 0], f0 * 60)
            elif kind == 3:
                # tachorpm exact period
                period = int(rng.choice([50, 80, 100, 125]))
                e = env(
                    f"x=double(mod((0:3999)',{period})"
                    f"<{period // 2});"
                    "[r,tt,tp]=tachorpm(x,1000,"
                    "'FitType','linear');")
                cases += 1
                count(e["r"].ravel(),
                      np.full(4000, 60000 / period))
            elif kind == 4:
                # order spectrum / track amplitude
                q = int(rng.integers(1, 8))
                amp = float(rng.uniform(0.5, 3))
                shaft_hz = 10
                e = env(
                    f"x={amp!r}*sin(2*pi*{q * shaft_hz}"
                    "*(0:9999)'/1000);"
                    "[sp,o]=orderspectrum(x,1000,"
                    "600*ones(10000,1));"
                    f"[mg,ro,to]=ordertrack(x,1000,"
                    f"600*ones(10000,1),{q});")
                cases += 1
                j = int(np.argmax(e["sp"]))
                count(e["o"][j, 0], q)
                count(e["sp"][j, 0], amp / math.sqrt(2),
                      tol=1e-6)
                count(e["mg"].ravel(),
                      np.full(e["mg"].shape[1],
                              amp / math.sqrt(2)), tol=1e-6)
            else:
                # map forms of orderspectrum/ordertrack
                order = np.arange(0, 11, dtype=float)
                m = rng.uniform(0.1, 2, (11, 4))
                rpm_v = np.array([100., 200, 300, 400])
                time_v = np.array([0., 1, 2, 3])
                e = env(
                    f"[sp,o]=orderspectrum({lit(m)},"
                    f"{lit(order.reshape(1,-1))});"
                    f"[mg,ro,to]=ordertrack({lit(m)},"
                    f"{lit(order.reshape(1,-1))},"
                    f"{lit(rpm_v.reshape(-1,1))},"
                    f"{lit(time_v.reshape(-1,1))},[2 5]);")
                cases += 1
                count(e["sp"].ravel(),
                      np.sqrt(np.mean(m ** 2, axis=1)))
                count(e["mg"], m[[2, 5], :])

        # --- extractors / ensemble / nonlinear tt, 80 ---
        for i in range(80):
            kind = i % 4
            if kind == 0:
                x = rng.normal(size=60) + rng.normal()
                e = env(
                    "sFE=signalTimeFeatureExtractor("
                    "'Mean',true,'RMS',true,'PeakValue',"
                    "true,'StandardDeviation',true,"
                    "'ShapeFactor',true,'CrestFactor',true,"
                    "'ImpulseFactor',true,"
                    "'ClearanceFactor',true);"
                    f"f=extract(sFE,{lit(x.reshape(-1,1))});")
                cases += 1
                peak = np.max(np.abs(x))
                rms = math.sqrt(np.mean(x ** 2))
                count(e["f"].ravel(), [
                    np.mean(x), rms, peak,
                    np.std(x, ddof=1),
                    rms / np.mean(np.abs(x)), peak / rms,
                    peak / np.mean(np.abs(x)),
                    peak / np.mean(np.sqrt(np.abs(x))) ** 2])
            elif kind == 1:
                f0 = int(rng.integers(20, 200))
                e = env(
                    "fFE=signalFrequencyFeatureExtractor("
                    "'SampleRate',1000,'MeanFrequency',"
                    "true,'MedianFrequency',true,"
                    "'BandPower',true,'PeakLocation',true);"
                    f"x=sin(2*pi*{f0}*(0:999)'/1000);"
                    "f=extract(fFE,x);")
                cases += 1
                count(e["f"].ravel(),
                      [f0, f0, 0.5, f0], tol=0.02)
            elif kind == 2:
                vals = rng.uniform(0, 10, 4)
                e = env(
                    f"T=table({lit(vals.reshape(-1,1))},"
                    "'VariableNames',{'Id'});"
                    "w=workspaceEnsemble(T);"
                    "d1=read(w);d2=read(w);"
                    "w=reset(w);all=readall(w);"
                    f"idx=findIndex(w,'Id',{vals[2]!r});")
                cases += 1
                count(e["d1"].cols[0].ravel(), [vals[0]])
                count(e["d2"].cols[0].ravel(), [vals[1]])
                count(e["all"].cols[0].ravel(), vals)
                count(e["idx"].ravel(), [3])
            else:
                x = np.sin(rng.uniform(0.1, 0.5)
                           * np.arange(120)) \
                    + 0.2 * rng.normal(size=120)
                e = env(
                    f"x={lit(x.reshape(-1,1))};"
                    "tt=timetable(seconds((0:119)'),x);"
                    "v1=approximateEntropy(x);"
                    "v2=approximateEntropy(tt);"
                    "c1=correlationDimension(x,1,2);"
                    "c2=correlationDimension(tt,1,2);")
                cases += 1
                count(e["v2"], e["v1"])
                count(e["c2"], e["c1"])

        # --- invalid inputs, 40 cases ---
        invalid = []
        for i in range(10):
            invalid.append(
                f"es=envspectrum(sin((1:100)'),{-i});")
            invalid.append(
                f"Y=tsaregular(sin((1:100)'),1000,{-i},17);")
            invalid.append(
                f"r=tachorpm(sin((1:100)'),{-i});")
            invalid.append(
                "m=faultBandMetrics(table({[1;2]}),"
                f"[0 {5 + i}]);")
        for src in invalid:
            cases += 1
            elements += 1
            try:
                env(src)
                mismatches += 1
            except Exception:
                pass

        print(f"fuzz533 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(cases, 120 + 80 + 120 + 80 + 40)
        self.assertEqual(elements, ELEMENTS)
        self.assertEqual(mismatches, 0)


ELEMENTS = 147278

if __name__ == "__main__":
    unittest.main()
