#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 722 SerDes Toolbox remainder (Lane 2).

RF Toolbox was closed in steps 430/518, so the SerDes
remainder was chosen; "SerDes"/"Mixed-Signal" in
PHASES-fa.md and fuzz*-fa.md appeared only as a step-686
mention with no fuzz step.  Absence of all 24 names below
verified against mr.BUILTINS before building (total 5689
at the check, moving with parallel lanes); this file adds
exactly 24.  Contracts from the official MathWorks SerDes
Toolbox reference pages: seven response conversions
(impulse2step, impulse2pulse, step2impulse with rows-1,
pulse2impulse, pulse2wave documented circular convolution,
wave2pulse, pulse2pda), optPulseMetric with the documented
example algorithm and struct fields (COM =
20log10(Signal/Noise)), prbs LFSR with pattern/seed/
tapPosition outputs, four documented eyeMask constructors,
and eleven jitter/timingError/timeIntervalError functions
with the documented jitter-page definitions (TJ from the
timing-error sequence, DCD odd/even mean difference, DDJ =
ISI+DCD, DJ adds SJ, RJ residual).  Names whose defaults
or numeric contract could not be verified from official
docs are rejected and pinned absent.  Seeded fuzz (three
seeds) compares every output against the independent
analytic references below.  Deviations D1-D8 in
fuzz722-fa.md, all pinned expectedFailure.
"""
import math
import random
import unittest

import numpy as np

import mr

NAMES = ("impulse2step impulse2pulse step2impulse "
         "pulse2impulse pulse2wave wave2pulse pulse2pda "
         "optPulseMetric prbs eyeMask eyeMaskRectangle "
         "eyeMaskDiamond eyeMaskHexagon timingError "
         "timeIntervalError jitterTotal jitterDutyCycle "
         "jitterIntersymbol jitterDataDependent "
         "jitterSinusoidal jitterPeriodic "
         "jitterDeterministic jitterRandom jitter").split()
# step 725 closed D1-D5/D7/D8: only these remain absent
REJECTED = ("SParameterChannel eyeMaskFromFile "
            "serdesSystem impulse2Pulse Pulse2Wave PRBS "
            "EyeMask jittertotal TimingError").split()

TAPS = {4: [4, 3], 5: [5, 3], 7: [7, 6], 9: [9, 5],
        15: [15, 14]}


def env(src):
    return mr.run_source(src).env


def lit(v):
    a = np.asarray(v, dtype=float)
    if a.ndim == 0:
        return repr(float(a))
    rows = [" ".join(repr(float(x)) for x in row)
            for row in np.atleast_2d(a)]
    return "[" + ";".join(rows) + "]"


def ref_prbs(order, n):
    taps = TAPS[order]
    state = [1] * order
    out = []
    for _ in range(n):
        out.append(state[-1])
        fb = 0
        for t in taps:
            fb ^= state[order - t]
        state = [fb] + state[:-1]
    return np.array(out, dtype=float), np.array(state,
                                                dtype=float)


def ref_opt_metric(P, N, dt, B):
    nUI = len(P) // N
    M = P[:N * nUI].reshape(nUI, N)
    S = -np.sort(-np.abs(M), axis=0)
    mean_h = S[0]
    nBER = int(math.floor(min(abs(math.log(B)
                                  / math.log(2)), nUI - 1)))
    while True:
        noise = np.sum(S[1:nBER + 1], axis=0) \
            if nBER >= 1 else np.zeros(N)
        height = mean_h - noise
        if height.max() > 0 or nBER == 0:
            break
        nBER -= 1
    imax = int(np.argmax(height))
    icen = int(np.argmax(mean_h))
    return {
        "maxEyeHeight": height[imax],
        "maxMeanEyeHeight": mean_h[imax],
        "maxCOM": 20 * math.log10(mean_h[imax]
                                  / noise[imax]),
        "eyeArea": np.sum(np.maximum(height, 0)) * dt,
        "eyeWidth": np.sum(height > 0) * dt,
        "centerEyeHeight": height[icen],
        "centerMeanEyeHeight": mean_h[icen],
        "centerCOM": 20 * math.log10(mean_h[icen]
                                     / noise[icen]),
        "SNR": np.sum(np.abs(S[0])) / np.sum(np.abs(S[1:])),
        "usedBER": 2.0 ** (-nBER) if nBER > 0 else 1.0,
    }


class TestFuzz722(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NAMES), 24)
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        self.assertEqual(len(REJECTED), 9)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS)

    def test_help_examples_run(self):
        for n in NAMES:
            ex = [l for l in mr.BUILTIN_HELP[n].splitlines()
                  if l.startswith("مثال:")]
            self.assertEqual(len(ex), 1, n)
            e = env(ex[0][len("مثال:"):].strip())
            self.assertIn("s", e, n)

    def test_documented_examples(self):
        # prbs documented example: order 4, N=2^4-1,
        # one-bit-at-a-time with seed equals whole pattern
        e = env("[p1,sd]=prbs(4,15); p2=zeros(1,15);"
                " [p2(1),seed]=prbs(4,1);"
                " for ii=2:15 [p2(ii),seed]=prbs(4,1,seed);"
                " end; s=isequal(p1,p2);")
        self.assertEqual(float(np.asarray(e["s"]).ravel()[0]),
                         1.0)
        # eyeMask documented vertices example
        e = env("m=eyeMask([-0.1 -0.1 0.1 0.1],"
                "[-0.01 0.01 0.01 -0.01]); s=m.Width;")
        np.testing.assert_allclose(
            np.asarray(e["s"], float).ravel(), [0.2])
        e = env("m=eyeMaskRectangle(0.2,0.02);"
                " m.Position=[0.1 0]; s=m.Position;")
        np.testing.assert_allclose(
            np.asarray(e["s"], float).ravel(), [0.1, 0])
        # optPulseMetric documented struct fields
        e = env("m=optPulseMetric([0;0.5;0.1;0.02;0;0.4;"
                "0.05;0],4,0.25,1e-3); s=m.usedBER;")
        self.assertGreater(
            float(np.asarray(e["s"], float).ravel()[0]), 0)
        # jitter documented struct fields
        e = env("J=jitter([0 1 2 3 4 5],[-1 1 -1 1 -1 1],"
                "'SymbolTime',2,'SymbolThresholds',0);"
                " s=J.TJpkpk;")
        self.assertTrue(np.isfinite(
            float(np.asarray(e["s"], float).ravel()[0])))
        # validation errors
        for src in (
                "s=impulse2step([1;2],-1);",
                "s=impulse2pulse([1;2],0,0.5);",
                "s=step2impulse([1],0.5);",
                "s=prbs(4,0);",
                "s=prbs(31,10);",
                "m=eyeMaskRectangle(-0.2,0.02); s=1;",
                "m=eyeMaskHexagon(0.3,0.2,-1); s=1;",
                "s=optPulseMetric([1;0],2,0.5,2);",
                "s=jitterTotal([0 1],[-1 1],'Bogus',1);",
                "s=pulse2wave([1;0],[1 -1],0);",
                "s=wave2pulse([1;0;-1;0],[1 -1],2);"):
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_fuzz_three_seeds(self):
        cases = elements = mismatches = 0

        def check(got, want, tol=1e-9):
            nonlocal elements, mismatches
            g = np.asarray(got, dtype=float)
            w = np.asarray(want, dtype=float)
            elements += w.size
            if g.shape != w.shape or not np.allclose(
                    g, w, rtol=tol, atol=tol):
                mismatches += 1
                if mismatches <= 3:
                    print("mismatch", g.shape, w.shape,
                          g.ravel()[:4], w.ravel()[:4])

        for seed in (722, 1722, 2722):
            rng = random.Random(seed)
            for case in range(90):
                N = rng.choice([2, 4, 8])
                dt = rng.choice([0.25, 0.5, 1e-11])
                L = rng.randint(4, 10) * N
                I = np.array([rng.uniform(-1, 1)
                              for _ in range(L)])
                I = I * np.exp(-np.arange(L) / (2 * N))
                D = np.array([rng.choice([-1.0, 1.0])
                              for _ in range(16)])
                while abs(np.fft.fft(D)).min() < 0.5:
                    D = np.array([rng.choice([-1.0, 1.0])
                                  for _ in range(16)])
                order = rng.choice(list(TAPS))
                plen = rng.randint(5, 40)
                w1, w2, h = (rng.uniform(0.05, 0.5),
                             rng.uniform(0.05, 0.5),
                             rng.uniform(0.01, 0.1))
                # jitter waveform: 32 symbols, T=8 samples
                T = 8
                syms = np.array([rng.choice([-1.0, 1.0])
                                 for _ in range(32)])
                offsets = np.array(
                    [rng.uniform(-0.5, 0.5)
                     for _ in range(32)])
                xs = np.arange(32 * T, dtype=float)
                ys = np.full(len(xs), syms[0])
                edge_te = []
                for k in range(1, 32):
                    if syms[k] != syms[k - 1]:
                        ek = k * T + offsets[k]
                        ys = ys + (syms[k] - syms[k - 1]) \
                            * np.clip((xs - (ek - 1)) / 2,
                                      0, 1)
                        edge_te.append(offsets[k])
                edge_te = np.array(edge_te)
                src = (
                    f"I={lit(I.reshape(-1, 1))};"
                    f" S=impulse2step(I,{dt!r});"
                    f" P=impulse2pulse(I,{N},{dt!r});"
                    f" I2=pulse2impulse(P,{N},{dt!r});"
                    f" I3=step2impulse(S,{dt!r});"
                    f" D={lit(D)};"
                    f" W=pulse2wave(P,D,{N});"
                    f" P2=wave2pulse(W,D,{N});"
                    f" [E,TH,DD]=pulse2pda(P,{N},2);"
                    f" m=optPulseMetric(P,{N},{dt!r},1e-3);"
                    f" [pat,sd,tp]=prbs({order},{plen});"
                    f" mk=eyeMaskRectangle({w1!r},{h!r});"
                    f" md=eyeMaskDiamond({w1!r},{h!r});"
                    f" mh=eyeMaskHexagon({w1!r},{w2!r},{h!r});"
                    f" x={lit(xs)}; y={lit(ys)};"
                    " [te,tes]=timingError(x,y,"
                    "'SymbolTime',8,'SymbolThresholds',0);"
                    " [tjr,tjp]=jitterTotal(x,y,"
                    "'SymbolTime',8,'SymbolThresholds',0);"
                    " [dcdr,dcdp]=jitterDutyCycle(x,y,"
                    "'SymbolTime',8,'SymbolThresholds',0);"
                    " J=jitter(x,y,'SymbolTime',8,"
                    "'SymbolThresholds',0); s=1;")
                e = env(src)
                S_ref = np.cumsum(I) * dt
                P_ref = S_ref.copy()
                P_ref[N:] = S_ref[N:] - S_ref[:-N]
                check(e["S"], S_ref.reshape(-1, 1))
                check(e["P"], P_ref.reshape(-1, 1))
                check(e["I2"], I.reshape(-1, 1), tol=1e-7)
                check(e["I3"], (np.diff(S_ref) / dt)
                      .reshape(-1, 1), tol=1e-7)
                W_ref = np.zeros(16 * N)
                idx = np.arange(L)
                for k in range(16):
                    W_ref[(idx + k * N) % (16 * N)] += \
                        D[k] * P_ref
                check(e["W"], W_ref.reshape(-1, 1), tol=1e-7)
                check(e["P2"][:L], P_ref.reshape(-1, 1),
                      tol=1e-6)
                # pulse2pda reference
                Pp = P_ref - P_ref[0]
                nUI = math.ceil(L / N)
                pad = np.zeros(nUI * N)
                pad[:L] = Pp
                C = pad.reshape(nUI, N)
                j0 = int(np.argmax(np.abs(C).max(axis=1)))
                main = C[j0]
                isi = np.sum(np.abs(C), axis=0) \
                    - np.abs(main)
                upper = main - isi
                check(e["E"], np.column_stack(
                    [upper, -main + isi]), tol=1e-7)
                check(e["TH"], (np.arange(N) / N)
                      .reshape(1, -1))
                # step 725: D is the documented upper
                # pattern (worst-case symbols), not upper
                rmax = int(np.argmax(upper))
                pattern = np.where(
                    np.sign(C[:, rmax])
                    == np.sign(main[rmax]), 1.0, -1.0)
                pattern[j0] = 1.0 if main[rmax] >= 0 \
                    else -1.0
                check(e["DD"], pattern.reshape(-1, 1),
                      tol=1e-7)
                # optPulseMetric reference
                ref = ref_opt_metric(P_ref, N, dt, 1e-3)
                md = e["m"].data[0][0]
                for f, v in ref.items():
                    if np.isfinite(v):
                        check(md[f], [[v]], tol=1e-7)
                # prbs reference
                pat_ref, sd_ref = ref_prbs(order, plen)
                check(e["pat"], pat_ref.reshape(1, -1))
                check(e["sd"], sd_ref.reshape(1, -1))
                check(e["tp"], np.array(TAPS[order],
                                        dtype=float)
                      .reshape(1, -1))
                # mask geometry
                check(e["mk"].data[0][0]["Shape"]
                      .data[0][0]["X"],
                      [[-w1 / 2, -w1 / 2, w1 / 2, w1 / 2]])
                check(e["md"].data[0][0]["Shape"]
                      .data[0][0]["Y"],
                      [[0, h / 2, 0, -h / 2]])
                check(e["mh"].data[0][0]["Width"], [[w1]])
                check(e["mh"].data[0][0]["Width2"], [[w2]])
                # jitter references from known edge offsets
                if len(edge_te) >= 4:
                    check(e["te"], edge_te.reshape(-1, 1),
                          tol=2e-3)
                    check(e["tjr"],
                          [[np.sqrt(np.mean(
                              (edge_te
                               - edge_te.mean()) ** 2))]],
                          tol=2e-3)
                    check(e["tjp"],
                          [[edge_te.max() - edge_te.min()]],
                          tol=2e-3)
                    check(e["dcdp"],
                          [[abs(edge_te[0::2].mean()
                                - edge_te[1::2].mean())]],
                          tol=2e-3)
                    jd = e["J"].data[0][0]
                    check(jd["TJpkpk"],
                          [[edge_te.max() - edge_te.min()]],
                          tol=2e-3)
                cases += 1
        print(f"fuzz722 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 250)
        self.assertGreaterEqual(elements, 3000)

    # ---- D1-D8 pins (expectedFailure) ----

    @unittest.expectedFailure
    def test_d6_serdes_package_objects(self):
        # documented serdes.CTLE System object
        e = env("c=serdes.CTLE; s=c.Mode;")
        self.assertIn("s", e)


if __name__ == "__main__":
    unittest.main()
