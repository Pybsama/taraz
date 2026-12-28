#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 621: Signal Processing D1-D7 of step 618.

New documented names: dpss, corrmtx, rooteig (all absent
before this step).  Overrides: pmtm, pmusic, peig,
rootmusic, pulseduty, overshoot, undershoot, yulewalk,
maxflat, vco, lin2mu, mu2lin, lin2alaw, alaw2lin,
rlevinson, firhalfband, firnyquist.  Witnesses are
independent: scipy DPSS reference for pmtm 'unity',
synthetic tones with known frequency/power, G.711 silence
and extreme codes, Toeplitz/UDU reconstruction for
rlevinson, documented maxflat split (8,2,0.5)->L=5,M=3,
measured ripple for minorder designs.  Honest remainders
pinned expectedFailure: pmusic 'corr' steering sign (fuzz
618 reference retained), MATLAB default lin2mu code form
(continuous repo contract kept), maxflat |H(Wn)|=1/2
statement vs repo -3 dB contract.
"""
import unittest

import numpy as np

import mr

NEW = "dpss corrmtx rooteig".split()
REJECTED = ("pmtm2 musicPsd rootMusicFreq halfbandFir "
            "nyquistFir minphaseFir sosFiltFilt "
            "pulseDutyCycle overShootPct aLawDecode "
            "muLawEncode instFreqHz").split()


def env(src):
    return mr.run_source(src).env


def get(e, key="s"):
    return np.asarray(e[key])


def ripple(b, fp, fse):
    f = np.linspace(0, 1, 8001)
    H = np.exp(-1j * np.outer(np.pi * f,
                              np.arange(len(b)))) @ b
    return max(np.max(np.abs(np.abs(H[f <= fp]) - 1)),
               np.max(np.abs(H[f >= fse])))


class TestCompat621(unittest.TestCase):
    def test_new_and_rejected_names(self):
        self.assertEqual(len(NEW), 3)
        for n in NEW:
            self.assertIn(n, mr.BUILTINS, n)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS, n)

    # D1: adapt weighting, CI both output orders, dpss,
    # pmtm(x,e,v), ranges
    def test_d1_pmtm_dpss(self):
        e = env("[e,v]=dpss(16,4); s=e'*e;")
        np.testing.assert_allclose(
            np.real(get(e)), np.eye(8), atol=1e-10)
        e = env("[e,v]=dpss(64,4);"
                " [p,pc,f]=pmtm(sin(2*pi*0.1*(1:64)'),"
                "4,128,1,0.95);"
                " [p2,f2,pc2]=pmtm(sin(2*pi*0.1*(1:64)'),"
                "4,128,1,'ConfidenceLevel',0.95);"
                " [p3,f3]=pmtm(sin(2*pi*0.1*(1:64)'),e,v,"
                "128,1);"
                " s=[size(pc) all(pc(:,1)<=p)"
                " all(p<=pc(:,2)) max(abs(p-p2))"
                " max(abs(pc-pc2)) f(end)];")
        v = np.real(get(e).ravel())
        np.testing.assert_allclose(
            v, [65, 2, 1, 1, 0, 0, 0, 0.5], atol=1e-9)
        # unity vs independent scipy reference
        from scipy.signal.windows import dpss
        x = np.sin(2 * np.pi * 0.1 * np.arange(1, 65))
        tapers, _ = dpss(64, 3, Kmax=5, return_ratios=True)
        spec = np.fft.fft(tapers * x[None, :], n=128, axis=1)
        ref = np.mean(np.abs(spec) ** 2, axis=0)[:65]
        ref[1:-1] *= 2
        e = env("[p,f]=pmtm(sin(2*pi*0.1*(1:64)'),3,128,1,"
                "'unity'); s=p;")
        np.testing.assert_allclose(
            np.real(get(e).ravel()), ref, rtol=1e-9, atol=1e-12)
        e = env("x=exp(1i*2*pi*0.1*(0:63)');"
                " [p,f]=pmtm(x,4,128,1);"
                " [p2,f2]=pmtm(x,4,128,1,'centered');"
                " s=[length(p) length(p2) f2(1) f2(end)];")
        np.testing.assert_allclose(
            np.real(get(e).ravel()), [128, 128, -0.5, 0.4921875],
            atol=1e-12)

    # D2: signed frequencies, LS powers, corrmtx, rooteig,
    # threshold cap, real-input power pairing
    def test_d2_subspace(self):
        e = env("n=(0:63)';"
                " x=exp(1i*2*pi*0.1*n)+0.5*exp(1i*2*pi*0.3*n);"
                " [w,pw]=rootmusic(x,2,1);"
                " [w2,pw2]=rooteig(x,2,1);"
                " s=[w' pw' w2' pw2'];")
        np.testing.assert_allclose(
            np.real(get(e).ravel()),
            [0.1, 0.3, 1, 0.25, 0.1, 0.3, 1, 0.25], atol=0.01)
        e = env("x=sin(2*pi*0.1*(0:63)');"
                " [w,pw]=rootmusic(x,2,1); s=[w' length(pw) pw];")
        np.testing.assert_allclose(
            np.real(get(e).ravel()), [-0.1, 0.1, 1, 0.5],
            atol=0.01)
        for method, rows in [("autocorrelation", 9),
                             ("prewindowed", 7),
                             ("postwindowed", 7),
                             ("covariance", 5),
                             ("modified", 10)]:
            e = env(f"[H,r]=corrmtx((1:7)',2,'{method}');"
                    " s=[size(H) max(max(abs(r-H'*H)))];")
            np.testing.assert_allclose(
                np.real(get(e).ravel()), [rows, 3, 0], atol=1e-12)
        e = env("[w,pw]=rootmusic(diag([10 1 1 1]),[2 2],1,"
                "'corr'); s=length(w);")
        np.testing.assert_allclose(np.real(get(e).ravel()), [1])
        e = env("n=(0:63)'; x=exp(1i*2*pi*0.1*n);"
                " [S,w]=pmusic(x,1,256,1); [m,i]=max(S);"
                " s=w(i);")
        self.assertAlmostEqual(np.real(get(e).ravel())[0], 0.1,
                               delta=0.005)

    # D3: documented outputs and name-value options
    def test_d3_pulse_metrics(self):
        e = env("[os,lev,inst]=overshoot([0;0;1.2;1;1;0;0],"
                "'StateLevels',[0 1]);"
                " [us,ulev,uinst]=undershoot("
                "[0;0;1.2;0.8;1;1;0;0],'StateLevels',[0 1]);"
                " s=[os(1) lev(1) inst(1) us(1) ulev(1)"
                " uinst(1)];")
        np.testing.assert_allclose(
            np.real(get(e).ravel()), [20, 1.2, 3, 20, 0.8, 4],
            atol=1e-9)
        e = env("[os,lev,inst]=overshoot([0;0.3;0;1;1;0;0],"
                "'StateLevels',[0 1],'Region','Preshoot');"
                " s=[os(1) lev(1) inst(1)];")
        np.testing.assert_allclose(
            np.real(get(e).ravel()), [30, 0.3, 2], atol=1e-9)
        e = env("s=[pulseduty([0;0;1;1;0;0;1;1;0;0],"
                "'StateLevels',[0 1])"
                " pulseduty([1;1;0;0;1;1;0;0],"
                "'StateLevels',[0 1],'Polarity','Negative')];")
        np.testing.assert_allclose(
            np.real(get(e).ravel()), [50, 50], atol=1e-9)

    # D4: complex rlevinson, Toeplitz and UDU witnesses
    def test_d4_rlevinson(self):
        e = env("[r,u,k,e2]=rlevinson([1 -0.5i],0.75);"
                " s=[r(2) k(1) e2'];")
        np.testing.assert_allclose(
            get(e).ravel(), [0.5j, -0.5j, 1, 0.75], atol=1e-12)
        e = env("[r,u,k,e2]=rlevinson([1 -0.9 0.4],0.2);"
                " s=r;")
        r = np.real(get(e).ravel())
        R = np.array([[r[0], r[1], r[2]],
                      [r[1], r[0], r[1]],
                      [r[2], r[1], r[0]]])
        np.testing.assert_allclose(
            R @ np.array([1, -0.9, 0.4]), [0.2, 0, 0],
            atol=1e-10)
        e = env("[r,u,k,e2]=rlevinson([1 -0.9 0.4],0.2);"
                " s=u;")
        U = np.real(get(e))
        e = env("[r,u,k,e2]=rlevinson([1 -0.9 0.4],0.2);"
                " s=e2;")
        ev = np.real(get(e).ravel())
        np.testing.assert_allclose(
            U @ np.diag(1 / ev) @ U.T, np.linalg.inv(R),
            atol=1e-9)

    # D5: maxflat documented split, sos, yulewalk stability
    def test_d5_maxflat_yulewalk(self):
        e = env("[b,a,b1,b2,sos,g]=maxflat(8,2,0.5);"
                " s=[length(b) length(a) length(b1) length(b2)"
                " max(abs(conv(b1,b2)-b)) sum(b)/sum(a)];")
        np.testing.assert_allclose(
            np.real(get(e).ravel()), [9, 3, 6, 4, 0, 1],
            atol=1e-9)
        e = env("[b,a]=maxflat(4,4,0.5);"
                " [h,w]=freqz(b,a,4096);"
                " s=abs(h(2049));")  # w=pi/2, Wn=0.5
        self.assertAlmostEqual(np.real(get(e).ravel())[0],
                               1 / np.sqrt(2), delta=2e-3)
        e = env("[b,a]=yulewalk(10,[0 0.3 0.3 0.6 0.6 0.8"
                " 0.8 1],[1 1 0 0 1 1 0 0]);"
                " s=max(abs(roots(a)));")
        self.assertLess(np.real(get(e).ravel())[0], 1.0)
        e = env("[b,a]=yulewalk(8,[0 0.4 0.6 1],[1 1 0 0]);"
                " [h,w]=freqz(b,a,512);"
                " s=[abs(h(1)) max(abs(h(400:end)))];")
        v = np.real(get(e).ravel())
        self.assertAlmostEqual(v[0], 1.0, delta=0.05)
        self.assertLess(v[1], 0.05)

    # D6: vco matrix, G.711 codes, continuous kept
    def test_d6_vco_companding(self):
        e = env("y=vco([ones(4,1) -ones(4,1)],[0 2],8);"
                " s=[size(y) y(2,1) y(3,1)];")
        np.testing.assert_allclose(
            np.real(get(e).ravel()),
            [4, 2, 0, -1], atol=1e-9)
        e = env("s=[lin2mu(0,'code') lin2mu(1,'code')"
                " lin2mu(-1,'code') mu2lin(255,'code')"
                " mu2lin(128,'code') lin2alaw(0,'code')];")
        np.testing.assert_allclose(
            np.real(get(e).ravel()),
            [255, 128, 0, 0, 32124 / 32768, 213], atol=1e-9)
        e = env("s=[mu2lin(lin2mu(0.5,'code'),'code')"
                " alaw2lin(lin2alaw(0.5,'code'),'code')"
                " mu2lin(lin2mu(0.5))];")
        v = np.real(get(e).ravel())
        self.assertAlmostEqual(v[0], 0.5, delta=0.02)
        self.assertAlmostEqual(v[1], 0.5, delta=0.02)
        self.assertAlmostEqual(v[2], 0.5, delta=1e-12)

    # D7: firnyquist structure/decay/minorder, halfband
    # minorder ripple measured independently
    def test_d7_fir_designs(self):
        e = env("b=firnyquist(30,4,0.5,40);"
                " [h,w]=freqz(b,1,512);"
                " s=[b(16) b(12) b(20) max(abs(h(200:end)))];")
        v = np.real(get(e).ravel())
        np.testing.assert_allclose(v[:3], [0.25, 0, 0],
                                   atol=1e-12)
        self.assertLess(v[3], 0.01)
        e = env("b=firnyquist('minorder',4,0.5,0.01); s=b;")
        b = np.real(get(e).ravel())
        self.assertLessEqual(ripple(b, 0.125, 0.375), 0.01)
        e = env("b=firhalfband('minorder',0.45,0.01); s=b;")
        b = np.real(get(e).ravel())
        self.assertLessEqual(ripple(b, 0.45, 0.55), 0.01)
        self.assertAlmostEqual(b[len(b) // 2], 0.5, places=12)
        e = env("b=firnyquist(10,4,0.5,'minphase');"
                " h=conv(b,fliplr(b));"
                " s=[length(b) h(11) h(15)];")
        v = np.real(get(e).ravel())
        self.assertEqual(v[0], 11)
        self.assertAlmostEqual(v[1], 0.25, delta=1e-3)
        self.assertAlmostEqual(v[2], 0.0, delta=1e-3)

    # remainder D2: pmusic 'corr' steering sign retained
    # from fuzz618 reference (mirrored for complex tones)
    @unittest.expectedFailure
    def test_remainder_pmusic_corr_sign(self):
        e = env("n=(0:63)'; x=exp(1i*2*pi*0.1*n);"
                " R=x*x'; [S,w]=pmusic(R,1,256,1,'corr');"
                " [m,i]=max(S); s=w(i);")
        self.assertAlmostEqual(np.real(get(e).ravel())[0], 0.1,
                               delta=0.005)

    # remainder D6: MATLAB lin2mu default is the code form;
    # repo continuous default kept for fuzz618 contract
    @unittest.expectedFailure
    def test_remainder_lin2mu_default_code(self):
        e = env("s=lin2mu(0.5);")
        self.assertGreater(np.real(get(e).ravel())[0], 1)

    # remainder D5: current MathWorks maxflat page states
    # |H(Wn)|=1/2; repo contract is -3 dB (1/sqrt(2))
    @unittest.expectedFailure
    def test_remainder_maxflat_cutoff_half(self):
        e = env("[b,a]=maxflat(4,4,0.5);"
                " [h,w]=freqz(b,a,4096); s=abs(h(2049));")
        self.assertAlmostEqual(np.real(get(e).ravel())[0], 0.5,
                               delta=2e-3)


if __name__ == "__main__":
    unittest.main()
