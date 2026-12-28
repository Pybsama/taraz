#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 530 Predictive Maintenance core (Lane 2).

The Predictive Maintenance Toolbox core was untouched by the
fuzz lane (no fuzz report mentions it) and none of
bearingFaultBands, gearMeshFaultBands, faultBands,
faultBandMetrics, gearConditionMetrics,
phaseSpaceReconstruction, approximateEntropy,
correlationDimension or lyapunovExponent was a builtin
(4,059 builtins at lane start, +9 from this lane;
registration is the automatic ext_*.py glob, mr.py
untouched).  Contracts and defaults read from the official
MathWorks pages before building; the documented examples
(bearing/gear/fault bands, approximateEntropy of the regular
signal) are asserted verbatim.  Seeded fuzz (three seeds)
against independent references (closed-form fault
frequencies, loop-written band metrics, SciPy kurtosis and
cdist-based nonlinear features): all elements tied to the
new names, so mismatches go from the element count
(absence) to 0.  Ten undocumented candidate names were
rejected.  Deviations D1-D8 are catalogued in
fuzz530-fa.md; D1-D7 were pinned as expectedFailure and
step 533 (ext_compat533.py) removed every pin; the D4 pin
was corrected to the documented table form, because named
spectrum/frequency columns on a matrix cell are not
documented.  D8 honest without a pin.
"""
import math
import unittest

import numpy as np
from scipy import stats
from scipy.spatial.distance import cdist

import mr

NAMES = ("bearingFaultBands gearMeshFaultBands faultBands "
         "faultBandMetrics gearConditionMetrics "
         "phaseSpaceReconstruction approximateEntropy "
         "correlationDimension lyapunovExponent").split()
REJECTED = ("gearMeshFrequencies bearingFrequencies "
            "faultFrequencies approxEntropy apEn lyapunov "
            "corrDim phaseSpace gearMetrics "
            "bearingBands").split()


def env(src):
    return mr.run_source(src).env


def lit(x):
    x = np.atleast_2d(np.asarray(x, dtype=float))
    return "[" + ";".join(
        " ".join(repr(float(v)) for v in row)
        for row in x) + "]"


def offsets(sidebands):
    out = []
    for k in sidebands:
        out.extend([0] if k == 0 else [-k, k])
    return sorted(set(out))


def ref_bearing(fr, nb, db, dp, beta, sidebands, width,
                scale):
    r = db / dp * math.cos(math.radians(beta))
    fo = nb / 2 * fr * (1 - r)
    fi = nb / 2 * fr * (1 + r)
    fb = dp / (2 * db) * fr * (1 - r ** 2)
    fc = fr / 2 * (1 - r)
    centers = [fo]
    centers += [fi + s * fr for s in offsets(sidebands)]
    centers += [fb + s * fc for s in offsets(sidebands)]
    centers.append(fc)
    centers = [c * scale for c in centers if c >= 0]
    return np.array([[c - width / 2, c + width / 2]
                     for c in centers])


def ref_gear(fr, ni, no, sidebands, width, scale):
    fi, fo = fr, ni / no * fr
    fm = ni * fr
    fa = fm / math.gcd(ni, no)
    centers = [fi, fo, fa]
    centers += [fm + s * fi for s in offsets(sidebands)]
    centers += [fm + s * fo for s in offsets(sidebands)]
    centers = [c * scale for c in centers if c >= 0]
    return np.array([[c - width / 2, c + width / 2]
                     for c in centers])


def ref_fault(f0, n0, f1, n1, width, typ):
    centers = []
    for h in n0:
        for s in offsets(n1):
            centers.append(h * f0 + s * f1
                           if typ == "additive"
                           else h * (f0 + s * f1))
    centers = [c for c in centers if c >= 0]
    return np.array([[c - width / 2, c + width / 2]
                     for c in centers])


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


def ref_gear_metrics(datasets):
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


def ref_embed(x, lag, dim):
    n = len(x) - (dim - 1) * lag
    return np.column_stack(
        [x[k * lag:k * lag + n] for k in range(dim)])


def ref_apen(x, lag, dim, radius):
    def phi(m):
        y = ref_embed(x, lag, m)
        d = cdist(y, y, "chebyshev")
        return np.mean(np.log(
            np.sum(d < radius, axis=1) / len(y)))
    return phi(dim) - phi(dim + 1)


def ref_corrdim(x, lag, dim, rmin, rmax, npoints):
    y = ref_embed(x, lag, dim)
    r = np.exp(np.linspace(math.log(rmin), math.log(rmax),
                           npoints))
    d = cdist(y, y)
    np.fill_diagonal(d, np.inf)
    cor = np.array([np.mean(np.sum(d < rr, axis=1)
                            / (len(y) - 1)) for rr in r])
    ok = cor > 0
    slope = np.polyfit(np.log(r[ok]), np.log(cor[ok]), 1)[0]
    return slope, r, cor


def ref_lyap(x, fs, lag, dim, min_sep, kmin, kmax):
    y = ref_embed(x, lag, dim)
    d = cdist(y, y)
    idx = np.arange(len(y))
    masked = np.where(np.abs(idx[:, None] - idx[None, :])
                      > min_sep, d, np.inf)
    nn = np.argmin(masked, axis=1)
    base = d[idx, nn]
    ldiv = []
    for k in range(kmin, kmax + 1):
        valid = (idx + k < len(y)) & (nn + k < len(y)) \
            & (base > 0)
        num = np.linalg.norm(y[idx[valid] + k]
                             - y[nn[valid] + k], axis=1)
        ok = num > 0
        ldiv.append(np.mean(np.log(
            num[ok] / base[valid][ok])))
    estep = np.arange(kmin, kmax + 1)
    slope = np.polyfit(estep / fs, ldiv, 1)[0]
    return slope, estep.astype(float), np.array(ldiv)


class TestPredMaint530(unittest.TestCase):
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
            "FB=bearingFaultBands(25,8,2,12,15);"
            "[FB2,info2]=bearingFaultBands(1800,11,7.5,34,"
            "0,'Domain','order','Sidebands',0:1);"
            "FB3=bearingFaultBands(25,10,0.5,12,0,"
            "'Sidebands',1:3);"
            "[G,gi]=gearMeshFaultBands(20,8,42);"
            "G2=gearMeshFaultBands(20,8,42,'Sidebands',1:3);"
            "F=faultBands(60,1:5);"
            "[F2,fi]=faultBands(60,1:2,3.6,1:3);"
            "m=faultBandMetrics([1;2;1],[0;1;2],[0 2]);"
            "v=approximateEntropy(repmat([1;0],50,1));"
            "XR=phaseSpaceReconstruction([1;2;3;4;5],1,2);"
            "[c,rr,ci]=correlationDimension("
            "sin(0.3*(1:200)'),1,2);"
            "[l,es,ld]=lyapunovExponent("
            "sin(0.3*(1:200)'),10,1,2);")
        # official bearing example, width 10% of FR
        self.assertTrue(np.allclose(e["FB"], [
            [82.6512, 85.1512], [114.8488, 117.3488],
            [71.8062, 74.3062], [9.2377, 11.7377]],
            atol=1e-4))
        self.assertTrue(np.allclose(e["FB2"], [
            [4.2368, 4.3368], [5.6632, 5.7632],
            [6.6632, 6.7632], [7.6632, 7.7632],
            [1.7167, 1.8167], [2.1064, 2.2064],
            [2.4961, 2.5961], [0.3397, 0.4397]],
            atol=1e-4))
        info2 = e["info2"].data[0][0]
        self.assertTrue(np.allclose(
            info2["Centers"],
            [[4.2868, 5.7132, 6.7132, 7.7132, 1.7667,
              2.1564, 2.5461, 0.3897]], atol=1e-4))
        self.assertEqual(info2["Labels"].data[0],
                         ["1Fo", "1Fi-1Fr", "1Fi", "1Fi+1Fr",
                          "1Fb-1Fc", "1Fb", "1Fb+1Fc",
                          "1Fc"])
        self.assertEqual(e["FB3"].shape, (14, 2))
        self.assertTrue(np.allclose(
            e["FB3"][0], [118.5417, 121.0417], atol=1e-4))
        self.assertTrue(np.allclose(
            e["FB3"][-1], [10.7292, 13.2292], atol=1e-4))
        # official gear examples
        self.assertTrue(np.allclose(e["G"], [
            [19, 21], [2.8095, 4.8095], [79, 81],
            [159, 161], [159, 161]], atol=1e-4))
        gi = e["gi"].data[0][0]
        self.assertEqual(gi["Labels"].data[0],
                         ["1Fi", "1Fo", "1Fa", "1Fm", "1Fm"])
        self.assertEqual(e["G2"].shape, (15, 2))
        self.assertTrue(np.allclose(
            e["G2"][-1], [170.4286, 172.4286], atol=1e-4))
        # official faultBands examples, width 5% of F0
        self.assertTrue(np.allclose(e["F"], [
            [58.5, 61.5], [118.5, 121.5], [178.5, 181.5],
            [238.5, 241.5], [298.5, 301.5]]))
        fi = e["fi"].data[0][0]
        self.assertTrue(np.allclose(
            fi["Centers"],
            [[49.2, 52.8, 56.4, 63.6, 67.2, 70.8, 109.2,
              112.8, 116.4, 123.6, 127.2, 130.8]]))
        self.assertEqual(fi["Labels"].data[0][0], "1F0-3F1")
        # metrics table shape and values
        self.assertEqual(e["m"].names,
                         ["PeakAmplitude1",
                          "PeakFrequency1", "BandPower1",
                          "TotalBandPower"])
        self.assertEqual([c[0, 0] for c in e["m"].cols],
                         [2.0, 1.0, 3.0, 3.0])
        # official approximateEntropy regular example
        self.assertAlmostEqual(e["v"][0, 0], 5.1016e-05,
                               delta=1e-9)
        self.assertTrue(np.array_equal(
            e["XR"], [[1, 2], [2, 3], [3, 4], [4, 5]]))
        # correlationDimension defaults: rRange endpoints
        x = np.sin(0.3 * np.arange(1, 201))
        rmax = 0.2 * np.std(x, ddof=1)
        self.assertAlmostEqual(e["rr"][-1, 0], rmax,
                               places=12)
        self.assertAlmostEqual(e["rr"][0, 0], rmax / 1000,
                               places=15)
        self.assertEqual(e["rr"].shape, (10, 1))
        # lyapunovExponent default ExpansionRange [1 5]
        self.assertTrue(np.array_equal(
            e["es"].ravel(), [1, 2, 3, 4, 5]))

    def test_invalid_inputs_error(self):
        for src in (
                "FB=bearingFaultBands(-25,8,2,12,15);",
                "FB=bearingFaultBands(25,8.5,2,12,15);",
                "FB=bearingFaultBands(25,8,2,12,-1);",
                "FB=bearingFaultBands(25,8,2,12,15,"
                "'Domain','rpm');",
                "FB=gearMeshFaultBands(20,0,42);",
                "FB=gearMeshFaultBands(20,8,42,'Width',0);",
                "FB=faultBands(60,0:2);",
                "FB=faultBands(60,1:2,'Type','geometric');",
                "m=faultBandMetrics([1;2],[0;1],[0 5]);",
                "m=faultBandMetrics([1;2;3],[0;1],[0 1]);",
                "g=gearConditionMetrics([1 2;3 4]);",
                "XR=phaseSpaceReconstruction([1;2;3],0,2);",
                "v=approximateEntropy([1;1;1;1]);",
                "v=approximateEntropy([1;2;3;4],1,2,"
                "'Radius',0);",
                "c=correlationDimension([1;2;3;4],1,2,"
                "'NumPoints',1);",
                "c=correlationDimension(sin((1:50)'),1,2,"
                "'MinRadius',2,'MaxRadius',1);",
                "l=lyapunovExponent(sin((1:50)'),0,1,2);",
                "l=lyapunovExponent(sin((1:50)'),10,1,2,"
                "'ExpansionRange',[5 1]);",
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

        for seed in (530530, 2718, 42):
            rng = np.random.default_rng(seed)

            # --- fault bands, 150 draws ---
            for i in range(150):
                fr = float(rng.uniform(5, 60))
                nb = int(rng.integers(6, 16))
                dp = float(rng.uniform(8, 40))
                db = float(rng.uniform(0.05, 0.3)) * dp
                beta = float(rng.uniform(0, 30))
                ni = int(rng.integers(6, 30))
                no = int(rng.integers(6, 60))
                side = [[0], [0, 1], [1, 2],
                        [1, 2, 3]][i % 4]
                order = i % 3 == 0
                width_b = 0.1 * (1 if order else fr)
                scale = 1 / fr if order else 1.0
                f0 = float(rng.uniform(20, 120))
                n0 = list(range(1, int(rng.integers(2, 5))))
                f1 = float(rng.uniform(0.02, 0.2)) * f0
                typ = "multiplicative" if i % 2 \
                    else "additive"
                side_src = "[" + " ".join(
                    str(s) for s in side) + "]"
                dom = ",'Domain','order'" if order else ""
                e = env(
                    f"FB=bearingFaultBands({fr!r},{nb},"
                    f"{db!r},{dp!r},{beta!r},'Sidebands',"
                    f"{side_src}{dom});"
                    f"G=gearMeshFaultBands({fr!r},{ni},{no},"
                    f"'Sidebands',{side_src}{dom});"
                    f"F=faultBands({f0!r},{lit(n0)},"
                    f"{f1!r},{side_src},'Type','{typ}');")
                cases += 1
                count(e["FB"], ref_bearing(
                    fr, nb, db, dp, beta, side, width_b,
                    scale))
                count(e["G"], ref_gear(
                    fr, ni, no, side, width_b, scale))
                count(e["F"], ref_fault(
                    f0, n0, f1, side, 0.05 * f0, typ))

            # --- metrics, 150 draws ---
            for i in range(150):
                nfreq = int(rng.integers(40, 90))
                freq = np.arange(nfreq) * 0.5
                psd = rng.uniform(0.01, 2, nfreq)
                nbands = int(rng.integers(1, 6))
                edges = np.sort(rng.choice(
                    nfreq, 2 * nbands, replace=False))
                fb = np.column_stack(
                    [freq[edges[0::2]], freq[edges[1::2]]])
                datasets = []
                cells = []
                for _ in range(3):
                    sig = [rng.normal(size=60)
                           + rng.normal()
                           for _ in range(4)]
                    datasets.append(sig)
                    cells.append(lit(np.column_stack(sig)))
                if i % 3 == 0:
                    m_src = (f"m=faultBandMetrics("
                             f"{{{lit(np.column_stack([psd, freq]))}}},"
                             f"{lit(fb)});")
                else:
                    m_src = (f"m=faultBandMetrics("
                             f"{lit(psd.reshape(-1, 1))},"
                             f"{lit(freq.reshape(-1, 1))},"
                             f"{lit(fb)});")
                e = env(m_src
                        + "g=gearConditionMetrics({"
                        + ",".join(cells) + "});")
                cases += 1
                count(np.array([c[0, 0]
                                for c in e["m"].cols]),
                      ref_metrics(psd, freq, fb))
                count(np.column_stack(
                    [c.ravel() for c in e["g"].cols]),
                    ref_gear_metrics(datasets))

            # --- nonlinear features, 100 draws ---
            for i in range(100):
                n = int(rng.integers(70, 130))
                t = np.arange(n)
                x = np.sin(rng.uniform(0.1, 0.6) * t
                           + rng.uniform(0, 6)) \
                    + 0.3 * rng.normal(size=n) \
                    + np.cumsum(rng.normal(0, 0.05, n))
                lag = int(rng.integers(1, 5))
                dim = int(rng.integers(2, 4))
                radius = float(rng.uniform(0.1, 0.6))
                rmax = float(rng.uniform(0.5, 1.5))
                rmin = rmax / 100
                npoints = int(rng.integers(5, 15))
                fs = float(rng.uniform(5, 50))
                min_sep = int(rng.integers(1, 8))
                kmax = int(rng.integers(3, 9))
                e = env(
                    f"x={lit(x.reshape(-1, 1))};"
                    f"XR=phaseSpaceReconstruction(x,{lag},"
                    f"{dim});"
                    f"v=approximateEntropy(x,{lag},{dim},"
                    f"'Radius',{radius!r});"
                    f"[c,rr,ci]=correlationDimension(x,{lag},"
                    f"{dim},'MinRadius',{rmin!r},"
                    f"'MaxRadius',{rmax!r},'NumPoints',"
                    f"{npoints});"
                    f"[l,es,ld]=lyapunovExponent(x,{fs!r},"
                    f"{lag},{dim},'MinSeparation',"
                    f"{min_sep},'ExpansionRange',"
                    f"[1 {kmax}]);")
                cases += 1
                count(e["XR"], ref_embed(x, lag, dim))
                count(e["v"], ref_apen(x, lag, dim, radius))
                slope, r, cor = ref_corrdim(
                    x, lag, dim, rmin, rmax, npoints)
                count(e["c"], slope)
                count(e["rr"].ravel(), r)
                count(e["ci"].ravel(), cor)
                slope, estep, ldiv = ref_lyap(
                    x, fs, lag, dim, min_sep, 1, kmax)
                count(e["l"], slope)
                count(e["es"].ravel(), estep)
                count(e["ld"].ravel(), ldiv)

            # --- invalid inputs, 40 cases ---
            invalid = []
            for i in range(10):
                invalid.append(
                    f"FB=bearingFaultBands({-i},8,2,12,15);")
                invalid.append(
                    f"FB=gearMeshFaultBands(20,{i},42,"
                    f"'Width',{-i});")
                invalid.append(
                    f"FB=faultBands(60,1:2,'Width',{-i});")
                invalid.append(
                    f"v=lyapunovExponent(sin((1:60)'),10,"
                    f"1,2,'MinSeparation',{-i});")
            for src in invalid:
                cases += 1
                elements += 1
                try:
                    env(src)
                    mismatches += 1
                except Exception:
                    pass

        print(f"fuzz530 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(cases, 3 * (150 + 150 + 100 + 40))
        self.assertEqual(elements, ELEMENTS)
        self.assertEqual(mismatches, 0)

    def test_d1_table_inputs(self):
        e = env("T=table({[1;2;1]},{[0;1;2]});"
                "m=faultBandMetrics(T,[0 2]);")
        self.assertEqual(e["m"].cols[0][0, 0], 2.0)

    def test_d2_signal_side_remainder(self):
        names = ("envspectrum tsa tsadifference tsaregular "
                 "tsaresidual ordertrack orderspectrum "
                 "tachorpm").split()
        src = "".join(f"a{i}=exist('{n}');" for i, n
                      in enumerate(names))
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(names))],
            [5] * len(names))

    def test_d3_extractor_objects(self):
        names = ("signalTimeFeatureExtractor "
                 "signalFrequencyFeatureExtractor "
                 "diagnosticFeatureDesigner").split()
        src = "".join(f"a{i}=exist('{n}');" for i, n
                      in enumerate(names))
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(names))],
            [5] * len(names))

    def test_d4_named_spectrum_column(self):
        # documented form (step 533): named columns live in
        # a table member selected by DataVariable; the
        # original pin put names on a matrix cell, which
        # MathWorks does not document
        e = env("S=table([0;1;2],[1;2;1],"
                "'VariableNames',{'F','Pxx'});"
                "T=table({S},'VariableNames',{'spectrum'});"
                "m=faultBandMetrics(T,[0 2],"
                "'SpectrumColumn','Pxx',"
                "'FrequencyColumn','F',"
                "'DataVariable','spectrum');")
        self.assertEqual(e["m"].cols[0][0, 0], 2.0)

    def test_d5_gear_sortby_table(self):
        e = env("T=table({[1;2;3;4]},{[0.5;0.1;0.2;0.3]},"
                "{[1;1;2;2]},{[0.2;0.3;0.1;0.4]},[1]);"
                "g=gearConditionMetrics(T,'SortBy',"
                "'Var5');")
        self.assertEqual(e["g"].names[0], "RMS")

    def test_d6_timetable_nonlinear(self):
        e = env("tt=timetable(seconds((1:100)'),"
                "sin(0.3*(1:100)'));"
                "v=approximateEntropy(tt);")
        self.assertTrue(np.isfinite(e["v"][0, 0]))

    def test_d7_ensemble_objects(self):
        names = ("fileEnsembleDatastore "
                 "workspaceEnsemble").split()
        src = "".join(f"a{i}=exist('{n}');" for i, n
                      in enumerate(names))
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(names))],
            [5] * len(names))


ELEMENTS = 122574

if __name__ == "__main__":
    unittest.main()
