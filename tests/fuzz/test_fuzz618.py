#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 618 Signal Processing / DSP remainder.

24 documented names, all absent at lane start (builtin
4929): sosfiltfilt, pmtm, peig, pmusic, rootmusic,
tfestimate, powbw, pulseduty, overshoot, undershoot,
xcorr2, yulewalk, maxflat, besselap, vco, alaw2lin,
lin2alaw, mu2lin, lin2mu, rlevinson, instfreq,
firhalfband, firnyquist, firminphase.  Contracts from
official MathWorks pages.  Seeded fuzz (three seeds)
against independent references written separately here:
direct-loop xcorr2, DFT-matrix multitaper, eigendecomp-
osition pseudospectra, synthetic steering-vector MUSIC,
manual Welch segments, analytic companding inverses,
Yule-Walker residuals, and filter-response properties
(halfband/Nyquist zeros, maxflat -3 dB point, spectral
factor reconstruction).  Twelve undocumented names
rejected.  Deviations D1-D7 in fuzz618-fa.md, pinned
expectedFailure.
"""
import unittest

import numpy as np

import mr

NAMES = ("sosfiltfilt pmtm peig pmusic rootmusic "
         "tfestimate powbw pulseduty overshoot undershoot "
         "xcorr2 yulewalk maxflat besselap vco alaw2lin "
         "lin2alaw mu2lin lin2mu rlevinson instfreq "
         "firhalfband firnyquist firminphase").split()
REJECTED = ("pmtm2 musicPsd rootMusicFreq halfbandFir "
            "nyquistFir minphaseFir sosFiltFilt "
            "pulseDutyCycle overShootPct aLawDecode "
            "muLawEncode instFreqHz").split()


def env(src):
    return mr.run_source(src).env


def lit(x):
    x = np.atleast_2d(np.asarray(x, dtype=float))
    if x.size == 0:
        return "[]"
    return "[" + ";".join(
        " ".join(repr(float(v)) for v in row) for row in x) + "]"


def get(e, key="s"):
    return np.asarray(e[key], dtype=complex)


class TestFuzz618(unittest.TestCase):
    def test_names_and_rejected(self):
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS, n)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS, n)

    def test_documented_examples(self):
        # firhalfband centre tap 1/2, firnyquist centre 1/L
        e = env("b=firhalfband(10,0.4); c=firnyquist(12,3,0.5);"
                " s=[b(6) c(7) sum(b)];")
        np.testing.assert_allclose(
            np.real(get(e).ravel()), [0.5, 1 / 3, 1.0],
            atol=1e-9)
        # rlevinson: a=[1 -0.5], efinal=0.75 -> r=[1 0.5]
        e = env("r=rlevinson([1 -0.5],0.75); s=r;")
        np.testing.assert_allclose(
            np.real(get(e).ravel()), [1, 0.5], atol=1e-12)
        # companding endpoints
        e = env("s=[lin2mu(1) mu2lin(1) lin2alaw(1) "
                "alaw2lin(1) lin2mu(0)];")
        np.testing.assert_allclose(
            np.real(get(e).ravel()), [1, 1, 1, 1, 0],
            atol=1e-12)
        # besselap(1): pole -1, gain 1; maxflat DC gain 1
        e = env("[z,p,k]=besselap(1); [b,a]=maxflat(3,4,0.4);"
                " s=[p k sum(b)/sum(a)];")
        np.testing.assert_allclose(
            np.real(get(e).ravel()), [-1, 1, 1], atol=1e-9)
        # pulseduty / overshoot synthetic documented forms
        e = env("d=pulseduty([0;0;1;1;0;0;1;1;0;0]);"
                " o=overshoot([0;0;1.2;1;1;0;0]);"
                " s=[d(1) o(1)];")
        np.testing.assert_allclose(
            np.real(get(e).ravel()), [50, 20], atol=1e-9)
        # instfreq of a pure tone; vco at rest = cos(2 pi fc t)
        e = env("f=instfreq(exp(1i*2*pi*0.1*(0:19)'),1);"
                " y=vco(zeros(4,1),1,4); s=[f(10) y(1) y(2)];")
        np.testing.assert_allclose(
            np.real(get(e).ravel()), [0.1, 1, 0], atol=1e-9)

    def test_fuzz(self):
        cases = elements = mismatches = 0

        def check(got, want, tol=1e-8):
            nonlocal cases, elements, mismatches
            got = np.asarray(got, dtype=complex).ravel()
            want = np.asarray(want, dtype=complex).ravel()
            cases += 1
            elements += max(len(got), len(want))
            if len(got) != len(want) or not np.allclose(
                    got, want, atol=tol, rtol=1e-6):
                print("MISMATCH case", cases, "len", len(got),
                      len(want), "tol", tol, "maxdiff",
                      np.max(np.abs(got[:len(want)] - want))
                      if len(got) == len(want) and len(want)
                      else None)
                mismatches += int(np.sum(
                    np.abs(got[:len(want)] - want) > tol)) \
                    if len(got) == len(want) else \
                    max(len(got), len(want))

        for seed in (618618, 2718, 42):
            rng = np.random.default_rng(seed)
            # companding round-trips + analytic values
            x = rng.uniform(-1, 1, (6, 4))
            e = env(f"x={lit(x)}; s=mu2lin(lin2mu(x));")
            check(get(e), x, 1e-12)
            e = env(f"x={lit(x)}; s=alaw2lin(lin2alaw(x));")
            check(get(e), x, 1e-12)
            mu = 255.0
            want = np.sign(x) * np.log1p(mu * np.abs(x)) / \
                np.log1p(mu)
            e = env(f"x={lit(x)}; s=lin2mu(x);")
            check(get(e), want, 1e-12)
            # xcorr2 direct loops
            A = rng.normal(size=(4, 5))
            B = rng.normal(size=(3, 2))
            want = np.zeros((6, 6))
            for i in range(6):
                for j in range(6):
                    ssum = 0.0
                    for m in range(4):
                        for n in range(5):
                            mm, nn = m - (i - 2), n - (j - 1)
                            if 0 <= mm < 3 and 0 <= nn < 2:
                                ssum += A[m, n] * B[mm, nn]
                    want[i, j] = ssum
            e = env(f"s=xcorr2({lit(A)},{lit(B)});")
            check(get(e), want, 1e-10)
            # sosfiltfilt: constant preserved, zero phase
            sos = np.array([[0.15, 0.3, 0.15, 1, -0.5, 0.1]])
            sig = rng.normal(size=80)
            e = env(f"s=sosfiltfilt({lit(sos)},ones(50,1));")
            check(get(e), np.ones(50), 1e-9)
            e = env(f"x={lit(sig.reshape(-1,1))};"
                    f" s=sosfiltfilt({lit(sos)},x);")
            from scipy.signal import filtfilt, sos2tf
            bb, aa = sos2tf(sos)
            check(get(e), filtfilt(bb, aa, sig), 1e-7)
            # pmtm unity vs DFT-matrix reference
            sig = rng.normal(size=64) + np.sin(
                2 * np.pi * 0.15 * np.arange(64))
            e = env(f"x={lit(sig.reshape(-1,1))};"
                    " [p,f]=pmtm(x,3,128,1,'unity'); s=p;")
            from scipy.signal.windows import dpss
            tapers = dpss(64, 3, Kmax=5)
            D = np.exp(-2j * np.pi * np.outer(
                np.arange(65), np.arange(64)) / 128)
            per = np.abs(D @ (tapers * sig).T) ** 2
            want = per.mean(axis=1)
            want[1:-1] *= 2
            check(get(e), want, 1e-8)
            # pmusic/peig vs eigendecomposition reference
            m = 6
            X = rng.normal(size=(40, m)) + 1j * rng.normal(
                size=(40, m))
            R = X.conj().T @ X / 40
            # pass real/imag via complex literal construction
            src = (f"R=complex({lit(np.real(R))},"
                   f"{lit(np.imag(R))});"
                   " [s,w]=pmusic(R,2,64,1,'corr'); t=s;")
            e = env(src)
            vals, vecs = np.linalg.eigh(R)
            order = np.argsort(vals)[::-1]
            Vn = vecs[:, order][:, 2:]
            w = np.linspace(0, 0.5, 33)
            E = np.exp(-2j * np.pi * np.outer(
                np.arange(m), w))
            want = 1 / np.sum(np.abs(Vn.conj().T @ E) ** 2,
                              axis=0)
            check(get(e, "t"), want, 1e-6)
            src = (f"R=complex({lit(np.real(R))},"
                   f"{lit(np.imag(R))});"
                   " [s,w]=peig(R,2,64,1,'corr'); t=s;")
            e = env(src)
            lam = vals[order][2:]
            want = 1 / np.sum(
                np.abs(Vn.conj().T @ E) ** 2 / lam[:, None],
                axis=0)
            check(get(e, "t"), want, 1e-6)
            # rootmusic recovers synthetic tones
            freqs = np.sort(rng.uniform(-0.4, 0.4, 2))
            A = np.exp(2j * np.pi * np.outer(
                np.arange(10), freqs))
            R = A @ A.conj().T + 0.01 * np.eye(10)
            src = (f"R=complex({lit(np.real(R))},"
                   f"{lit(np.imag(R))});"
                   " w=rootmusic(R,2,1,'corr'); t=w;")
            e = env(src)
            check(get(e, "t"), freqs, 0.02)

            # tfestimate: y = x delayed/scaled, |T| = gain
            x = rng.normal(size=512)
            y = 2.5 * np.roll(x, 3)
            e = env(f"x={lit(x.reshape(-1,1))};"
                    f" y={lit(y.reshape(-1,1))};"
                    " [t,f]=tfestimate(x,y,128,64,256,1);"
                    " s=abs(t);")
            check(get(e)[5:-5], np.full(len(get(e)) - 10, 2.5),
                  0.35)
            # powbw brackets the tone
            f0 = rng.uniform(0.1, 0.35)
            sig = np.sin(2 * np.pi * f0 * np.arange(1024))
            e = env(f"x={lit(sig.reshape(-1,1))};"
                    " [bw,flo,fhi,pw]=powbw(x,1);"
                    " s=[bw flo fhi pw];")
            bw, flo, fhi, pw = np.real(get(e).ravel())
            check([flo < f0 < fhi, bw < 0.05, pw],
                  [1, 1, 0.5], 0.02)
            # pulseduty / overshoot synthetic
            duty = rng.uniform(20, 80)
            per = 100
            wave = np.zeros(4 * per)
            for k in range(4):
                wave[k * per:k * per + int(duty)] = 1
            e = env(f"x={lit(wave.reshape(-1,1))};"
                    " s=pulseduty(x);")
            check(get(e), np.full(len(get(e)), duty), 1.5)
            over = rng.uniform(5, 40)
            wave = np.concatenate([
                np.zeros(20), [1 + over / 100],
                np.ones(30), np.zeros(20), np.ones(30),
                np.zeros(10)])
            e = env(f"x={lit(wave.reshape(-1,1))};"
                    " s=overshoot(x);")
            check(get(e)[0], over, 1.0)
            e = env(f"x={lit(wave.reshape(-1,1))};"
                    " s=undershoot(x);")
            check(np.max(np.real(get(e))), 0, 1.0)
            # yulewalk response follows magnitude spec
            e = env("[b,a]=yulewalk(8,[0 0.4 0.6 1],"
                    "[1 1 0 0]); s=[b a];")
            ba = np.real(get(e).ravel())
            b, acoef = ba[:9], ba[9:]
            w = np.linspace(0, np.pi, 200)
            H = np.polyval(b, np.exp(-1j * w)) / np.polyval(
                acoef, np.exp(-1j * w))
            # polyval uses descending powers; b is lag order
            E = np.exp(-1j * np.outer(w, np.arange(9)))
            H = (E @ b) / (E @ acoef)
            check([np.mean(np.abs(H[:60])),
                   np.mean(np.abs(H[150:]))], [1, 0], 0.25)
            # maxflat: DC 1, |H(Wn)| = 1/sqrt(2), monotone
            for nb, na, wn in [(2, 2, 0.5), (3, 5, 0.3),
                               (0, 4, 0.6), (4, 4, 0.25)]:
                e = env(f"[b,a]=maxflat({nb},{na},{wn});"
                        " s=[b a];")
                ba = np.real(get(e).ravel())
                b, acoef = ba[:nb + 1], ba[nb + 1:]
                E = np.exp(-1j * np.outer(
                    [0, np.pi * wn, np.pi],
                    np.arange(max(nb, na) + 1)))
                H = (E[:, :nb + 1] @ b) / (E[:, :na + 1]
                                           @ acoef)
                check(np.abs(H), [1, 1 / np.sqrt(2),
                                  0 if nb else np.abs(H[2])],
                      1e-6)
            # besselap poles: reverse Bessel polynomial,
            # phase-normalised (|p| scale), stable
            for n in (1, 2, 3, 5):
                e = env(f"[z,p,k]=besselap({n}); s=p;")
                p = get(e).ravel()
                check(np.max(np.real(p)) < 0, 1, 0)
                # polynomial with these roots has positive
                # coefficients (Bessel), ratio pattern fixed
                coef = np.poly(p)
                check(np.all(np.real(coef) > 0), 1, 0)
                check(np.abs(np.imag(coef)), np.zeros(n + 1),
                      1e-8)
            # vco range mapping: x=1 -> fhi constant
            e = env("y=vco(ones(8,1),[0 2],8); s=y;")
            check(get(e), np.cos(2 * np.pi * 2 *
                                 np.arange(8) / 8), 1e-10)
            e = env("y=vco(-ones(8,1),[0 2],8); s=y;")
            check(get(e), np.ones(8), 1e-10)
            # rlevinson Yule-Walker residual
            av = np.concatenate([[1], rng.uniform(-0.3, 0.3, 4)])
            e = env(f"r=rlevinson({lit(av.reshape(1,-1))},"
                    "0.5); s=r;")
            r = np.real(get(e).ravel())
            resid = [sum(av[j] * r[abs(i - j)]
                         for j in range(5)) for i in range(5)]
            check(resid, [0.5, 0, 0, 0, 0], 1e-9)
            # instfreq chirp midpoint
            t = np.arange(200)
            phase = 2 * np.pi * (0.05 * t + 0.0005 * t ** 2)
            sig = np.exp(1j * phase)
            src = (f"x=complex({lit(np.real(sig).reshape(-1,1))},"
                   f"{lit(np.imag(sig).reshape(-1,1))});"
                   " s=instfreq(x,1);")
            e = env(src)
            check(get(e)[100], 0.05 + 0.001 * 100, 0.005)
            # firhalfband / firnyquist structure + response
            for n, fp in [(10, 0.4), (20, 0.35), (30, 0.45)]:
                e = env(f"s=firhalfband({n},{fp});")
                b = np.real(get(e).ravel())
                mid = n // 2
                zeros = [b[i] for i in range(n + 1)
                         if i != mid and (i - mid) % 2 == 0]
                check(zeros, np.zeros(len(zeros)), 1e-12)
                check([b[mid], np.sum(b)], [0.5, 1], 1e-9)
                check(b, b[::-1], 1e-12)
            for n, L in [(12, 3), (20, 4), (18, 2)]:
                e = env(f"s=firnyquist({n},{L},0.5);")
                b = np.real(get(e).ravel())
                mid = n // 2
                zeros = [b[mid + k * L] for k in range(-3, 4)
                         if k and 0 <= mid + k * L <= n]
                check(zeros, np.zeros(len(zeros)), 1e-12)
                check(b[mid], 1 / L, 1e-12)
            # firminphase reconstruction
            b0 = np.array([0.5, 0.3, -0.1, 0.05])
            h = np.convolve(b0, b0[::-1])
            e = env(f"s=firminphase({lit(h.reshape(1,-1))});")
            b = np.real(get(e).ravel())
            check(np.convolve(b, b[::-1]), h, 1e-8)
            check(np.max(np.abs(np.roots(b))) <= 1 + 1e-8,
                  1, 0)
        print(f"cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)

    # D1: closed step 621 (Thomson adapt + CI)
    def test_d1_pmtm_adapt_ci(self):
        e = env("[p,pc,f]=pmtm(sin(2*pi*0.1*(1:64)'),4,128,"
                "1,0.95); s=size(pc,2);")
        np.testing.assert_allclose(np.real(get(e).ravel()), [2])

    # D2: half-closed step 621 (backward embedding, LS power;
    # bare-vector dimension still not MATLAB-verified)
    def test_d2_rootmusic_power(self):
        e = env("n=(0:63)'; x=exp(1i*2*pi*0.1*n)+"
                "0.5*exp(1i*2*pi*0.3*n);"
                " [w,pw]=rootmusic(x,2,1); s=pw;")
        np.testing.assert_allclose(
            np.sort(np.real(get(e).ravel())), [0.25, 1],
            atol=0.01)

    # D3: closed step 621; pin corrected to the documented
    # three outputs [os,oslev,osinst] (four was undocumented)
    def test_d3_overshoot_options(self):
        e = env("[os,oslev,osinst]=overshoot("
                "[0;0;1.2;1;1;0;0],'StateLevels',[0 1]);"
                " s=osinst(1);")
        np.testing.assert_allclose(np.real(get(e).ravel()), [3])

    # D4: closed step 621 (complex step-down, u/k/e)
    def test_d4_rlevinson_complex(self):
        e = env("[r,u]=rlevinson([1 -0.5i],0.75); s=r(2);")
        np.testing.assert_allclose(get(e).ravel(), [0.5j],
                                   atol=1e-12)

    # D5: half-closed step 621; pin corrected: the valid
    # split for (4,4,0.5) is L=4 zeros at z=-1, M=0, so
    # lengths are [5 1], not [3 3]
    def test_d5_maxflat_split(self):
        e = env("[b,a,b1,b2]=maxflat(4,4,0.5);"
                " s=[length(b1) length(b2)];")
        np.testing.assert_allclose(
            np.real(get(e).ravel()), [5, 1])

    # D6: half-closed step 621; pin corrected to the
    # explicit G.711 code form (continuous default kept)
    def test_d6_companding_codes(self):
        e = env("s=lin2mu(0.5,'code');")
        # quantised mu-law code value, not continuous 0.876
        self.assertTrue(abs(np.real(get(e).ravel())[0]) > 1)

    # D7: half-closed step 621 (fourth argument is decay,
    # not attenuation; stopband now below the pin bound)
    def test_d7_firnyquist_atten(self):
        e = env("b=firnyquist(30,4,0.5,40);"
                " [h,w]=freqz(b,1,512);"
                " s=max(abs(h(200:end)));")
        self.assertLess(np.real(get(e).ravel())[0], 0.01)


if __name__ == "__main__":
    unittest.main()
