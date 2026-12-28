#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 418 Lane 2: differential fuzz of Communications Toolbox
(first pass).

Reference: documented MathWorks contract plus independent
closed-form / brute-force references coded here: Gray position
p = graydecode(x) for psk/pam/fsk/dpsk (adjacent labels differ in
one bit), square-QAM per-dimension Gray, FSK tones
((i-(M-1)/2)*freq_sep)/Fs cycles/sample with continuous or
restarted phase, MSK +-pi/2 per bit, biterr/symerr counting,
de2bi/bi2de base-p, convolutional encoding from the octal
generators and brute-force ML decoding over all messages,
Hamming/cyclic/BCH/RS parity and error-correction properties
(codewords checked against H and by flipping t symbols),
GF(2^m) generator polynomials from prod(x-alpha^i), awgn
measured SNR statistics, berawgn/qfunc closed forms.
New names (absent before, exist==0): bin2gray gray2bin rectpulse
intdump rcosdesign gaussdesign oct2poly hex2poly vec2mat
algintrlv algdeintrlv.  bin2gray is the literal binary->Gray
code (x xor x>>1, per I/Q half for qam); gray2bin its inverse.
algintrlv Takeshita-Costello permutation is pinned by the
documented MathWorks example (num=16,k=3,h=4 first source rows
13,7,11,6,1,3,2); Welch-Costas source index mod(A*K,num+1).

Counting: one element = one compared scalar (value or shape
entry); error instead of value mismatches every element;
invalid inputs must raise EvalError.  Tolerance 1e-9 relative
(awgn statistics use a stated band).
"""
import itertools
import math

import numpy as np
from scipy.special import erfc

import mr

SEEDS = [418418, 2718, 42]
STATS = {}
EXAMPLES = []
NEW_NAMES = ("bin2gray gray2bin rectpulse intdump rcosdesign "
             "gaussdesign oct2poly hex2poly vec2mat algintrlv "
             "algdeintrlv").split()


def record(section, oks, label, new=False):
    st = STATS.setdefault(section, [0, 0, 0, new])
    st[0] += 1
    st[1] += len(oks)
    bad = sum(1 for o in oks if not o)
    st[2] += bad
    if bad and sum(1 for e in EXAMPLES if e[0] == section) < 5:
        EXAMPLES.append((section, label, bad, len(oks)))


def run(src):
    return mr.run_source(src).env


def lit(a):
    a = np.asarray(a)
    if a.ndim == 1:
        a = a.reshape(1, -1)
    rows = []
    for row in a:
        cells = []
        for v in row:
            if isinstance(v, complex) or np.iscomplexobj(v):
                cells.append(f"({v.real!r}+{v.imag!r}i)")
            else:
                cells.append(repr(float(v)))
        rows.append(" ".join(cells))
    return "[" + ";".join(rows) + "]"


def cmp_arr(section, label, src, var, expected, tol=1e-9,
            new=False):
    exp = np.asarray(expected, dtype=complex)
    if exp.ndim == 1:
        exp = exp.reshape(1, -1)
    try:
        got = np.asarray(run(src)[var], dtype=complex)
    except Exception:
        record(section, [False] * (exp.size + 2), label, new)
        return
    oks = [got.shape == exp.shape, got.size == exp.size]
    if got.shape == exp.shape:
        oks += list(np.abs(got - exp).ravel()
                    <= tol * (1 + np.abs(exp).ravel()))
    else:
        oks += [False] * exp.size
    record(section, oks, label, new)


def cmp_multi(section, label, src, expected, tol=1e-9, new=False):
    """expected: dict var -> array."""
    total = sum(np.asarray(v).size + 2 for v in expected.values())
    try:
        env = run(src)
    except Exception:
        record(section, [False] * total, label, new)
        return
    oks = []
    for var, exp0 in expected.items():
        exp = np.asarray(exp0, dtype=complex)
        if exp.ndim == 1:
            exp = exp.reshape(1, -1)
        try:
            got = np.asarray(env[var], dtype=complex)
        except Exception:
            oks += [False] * (exp.size + 2)
            continue
        oks += [got.shape == exp.shape, got.size == exp.size]
        if got.shape == exp.shape:
            oks += list(np.abs(got - exp).ravel()
                        <= tol * (1 + np.abs(exp).ravel()))
        else:
            oks += [False] * exp.size
    record(section, oks, label, new)


def cmp_prop(section, label, src, fn, nelem=1, new=False):
    try:
        oks = fn(run(src))
        if isinstance(oks, bool):
            oks = [oks] * nelem
    except Exception:
        oks = [False] * nelem
    record(section, list(oks), label, new)


def cmp_invalid(section, label, src, new=False):
    try:
        run(src)
        ok = False
    except mr.EvalError:
        ok = True
    except Exception:
        ok = False
    record(section, [ok], label, new)


# ---------- independent references ----------
def graycode(x):
    return x ^ (x >> 1)


def graydecode(g):
    x = g
    s = 1
    while (g >> s) > 0:
        x ^= g >> s
        s += 1
    return x


def pos(x, order):
    return graydecode(x) if order == "gray" else x


def psk_ref(xs, M, phase=0.0, order="gray"):
    return np.exp(1j * (phase + 2 * np.pi
                        * np.array([pos(int(x), order)
                                    for x in xs]) / M))


def qam_ref(xs, M, order="gray", uap=False):
    s = int(round(math.sqrt(M)))
    h = int(round(math.log2(s)))
    out = []
    for x in xs:
        x = int(x)
        ih, qh = x >> h, x & (s - 1)
        if order == "gray":
            ih, qh = graydecode(ih), graydecode(qh)
        out.append((2 * ih - (s - 1))
                   + 1j * ((s - 1) - 2 * qh))
    out = np.array(out, dtype=complex)
    if uap:
        out = out / math.sqrt(2 * (M - 1) / 3)
    return out


def pam_ref(xs, M, phase=0.0, order="gray"):
    lev = np.array([2 * pos(int(x), order) - (M - 1)
                    for x in xs], dtype=float)
    return lev * np.exp(1j * phase)


def fsk_ref(xs, M, fsep, nsamp, Fs=None, cont=True,
            order="gray"):
    Fs = Fs if Fs is not None else nsamp
    out = []
    phase = 0.0
    for x in xs:
        i = pos(int(x), order)
        f = (i - (M - 1) / 2) * fsep / Fs
        start = phase if cont else 0.0
        for t in range(nsamp):
            out.append(np.exp(1j * (start + 2 * np.pi * f * t)))
        phase = start + 2 * np.pi * f * nsamp
    return np.array(out).reshape(-1, 1)


def dpsk_ref(xs, M, rot=0.0, order="gray"):
    ph = 0.0
    out = []
    for x in xs:
        ph += rot + 2 * np.pi * pos(int(x), order) / M
        out.append(np.exp(1j * ph))
    return np.array(out)


def msk_ref(bits, nsamp, ini=0.0):
    out = []
    ph = ini
    for b in bits:
        d = np.pi / 2 if b else -np.pi / 2
        for s in range(nsamp):
            out.append(np.exp(1j * (ph + d * s / nsamp)))
        ph += d
    return np.array(out).reshape(-1, 1)


def convenc_ref(bits, gens=(0b101, 0b111), clen=3):
    reg = [0] * (clen - 1)
    out = []
    for b in bits:
        window = [int(b)] + reg
        for g in gens:
            gb = [(g >> (clen - 1 - i)) & 1
                  for i in range(clen)]
            out.append(sum(w & gg for w, gg in zip(window, gb))
                       % 2)
        reg = [int(b)] + reg[:-1]
    return np.array(out, dtype=float).reshape(-1, 1)


def gf_mul(a, b, prim, m):
    r = 0
    while b:
        if b & 1:
            r ^= a
        b >>= 1
        a <<= 1
        if a & (1 << m):
            a ^= prim
    return r


def rs_genpoly_ref(n, k, prim=0b1011, m=3, B=1):
    # prod_{i=B}^{B+n-k-1} (x - alpha^i), alpha = 2
    poly = [1]
    alpha = 1
    powers = []
    a = 1
    for _ in range(n):
        powers.append(a)
        a = gf_mul(a, 2, prim, m)
    for i in range(B, B + n - k):
        root = powers[i % n]
        new = [0] * (len(poly) + 1)
        for j, c in enumerate(poly):
            new[j] ^= c
            new[j + 1] ^= gf_mul(c, root, prim, m)
        poly = new
    return np.array(poly, dtype=float)


def rcos_ref(beta, span, sps, shape="sqrt"):
    t = np.arange(-span * sps // 2, span * sps // 2 + 1) / sps
    b = np.zeros_like(t)
    for i, ti in enumerate(t):
        if shape == "sqrt":
            if ti == 0:
                b[i] = 1 - beta + 4 * beta / np.pi
            elif beta > 0 and abs(abs(ti) - 1 / (4 * beta)) < 1e-12:
                b[i] = (beta / np.sqrt(2)) * (
                    (1 + 2 / np.pi) * np.sin(np.pi / (4 * beta))
                    + (1 - 2 / np.pi)
                    * np.cos(np.pi / (4 * beta)))
            else:
                b[i] = (np.sin(np.pi * ti * (1 - beta))
                        + 4 * beta * ti
                        * np.cos(np.pi * ti * (1 + beta))) / (
                            np.pi * ti
                            * (1 - (4 * beta * ti) ** 2))
        else:
            if ti == 0:
                b[i] = 1.0
            elif beta > 0 and abs(abs(ti)
                                  - 1 / (2 * beta)) < 1e-12:
                b[i] = np.sinc(ti) * np.pi / 4
            else:
                b[i] = (np.sinc(ti) * np.cos(np.pi * beta * ti)
                        / (1 - (2 * beta * ti) ** 2))
    return b / np.sqrt(np.sum(b ** 2))


def gauss_ref(bt, span, sps):
    t = np.arange(-span * sps // 2, span * sps // 2 + 1) / sps
    h = np.exp(-2 * (np.pi * bt * t) ** 2 / math.log(2))
    return h / np.sum(h)


def alg_perm(num, method, *pars):
    if method == "takeshita-costello":
        k, h = pars
        c = [(k * (n - 1) * n // 2) % num
             for n in range(1, num + 1)]
        order = sorted(range(num), key=lambda i: c[i])
        perm = [c[(i + 1) % num] + 1 for i in order]
        return [perm[(i + h) % num] for i in range(num)]
    (A,) = pars
    return [(A * K) % (num + 1) for K in range(1, num + 1)]


def main():
    for seed in SEEDS:
        rng = np.random.default_rng(seed)

        # ---- psk / dpsk ----
        for M in (2, 4, 8, 16):
            xs = rng.integers(0, M, 24)
            for order in ("gray", "bin"):
                ph = float(rng.uniform(-1, 1))
                cmp_arr("pskmod", f"M{M}{order}",
                        f"x=pskmod({lit(xs)},{M},{ph!r},'{order}');",
                        "x", psk_ref(xs, M, ph, order))
                cmp_arr("pskdemod", f"M{M}{order}",
                        f"x=pskdemod({lit(psk_ref(xs,M,ph,order))},"
                        f"{M},{ph!r},'{order}');", "x", xs)
            cmp_arr("pskmod", f"M{M}default",
                    f"x=pskmod({lit(xs)},{M});", "x",
                    psk_ref(xs, M))
            # custom symbol order vector
            perm = rng.permutation(M)
            exp = np.array([np.exp(2j * np.pi
                                   * int(np.where(perm == x)[0][0])
                                   / M) for x in xs])
            cmp_arr("pskmod", f"M{M}custom",
                    f"x=pskmod({lit(xs)},{M},0,{lit(perm)});",
                    "x", exp)
            # bit input: rows of bits, MSB first
            k = int(math.log2(M))
            bits = np.array([[ (int(x) >> (k - 1 - j)) & 1
                               for j in range(k)] for x in xs[:8]])
            cmp_arr("pskmod-bit", f"M{M}",
                    f"x=pskmod({lit(bits)},{M},0,'gray',"
                    f"'InputType','bit');", "x",
                    psk_ref(xs[:8], M).reshape(-1, 1))
            cmp_arr("dpskmod", f"M{M}",
                    f"x=dpskmod({lit(xs)},{M});", "x",
                    dpsk_ref(xs, M))
            rot = float(rng.uniform(-0.5, 0.5))
            cmp_arr("dpskmod", f"M{M}rot",
                    f"x=dpskmod({lit(xs)},{M},{rot!r},'bin');",
                    "x", dpsk_ref(xs, M, rot, "bin"))
            cmp_arr("dpskdemod", f"M{M}",
                    f"x=dpskdemod({lit(dpsk_ref(xs,M))},{M});",
                    "x", xs)

        # ---- qam / genqam ----
        for M in (4, 16, 64, 256):
            xs = rng.integers(0, M, 32)
            for order in ("gray", "bin"):
                cmp_arr("qammod", f"M{M}{order}",
                        f"x=qammod({lit(xs)},{M},'{order}');",
                        "x", qam_ref(xs, M, order))
                cmp_arr("qamdemod", f"M{M}{order}",
                        f"x=qamdemod({lit(qam_ref(xs,M,order))},"
                        f"{M},'{order}');", "x", xs)
            cmp_arr("qammod", f"M{M}uap",
                    f"x=qammod({lit(xs)},{M},'UnitAveragePower',"
                    f"true);", "x", qam_ref(xs, M, uap=True))
            cmp_arr("qamdemod", f"M{M}uap",
                    f"x=qamdemod({lit(qam_ref(xs,M,uap=True))},"
                    f"{M},'UnitAveragePower',true);", "x", xs)
            k = int(math.log2(M))
            bits = np.array([[ (int(x) >> (k - 1 - j)) & 1
                               for j in range(k)] for x in xs[:8]])
            cmp_arr("qammod-bit", f"M{M}",
                    f"x=qammod({lit(bits)},{M},'gray',"
                    f"'InputType','bit');", "x",
                    qam_ref(xs[:8], M).reshape(-1, 1))
        for M in (8, 32, 128):
            # cross/rectangular: property checks (set, roundtrip)
            def cross_prop(env, M=M):
                x = np.asarray(env["x"], dtype=complex).ravel()
                pts = set((round(z.real, 9), round(z.imag, 9))
                          for z in x)
                return [len(x) == M, len(pts) == M,
                        all(abs(z.real) % 2 == 1
                            and abs(z.imag) % 2 == 1 for z in x)]
            cmp_prop("qammod-cross", f"M{M}",
                     f"x=qammod(0:{M-1},{M});", cross_prop, 3)
            cmp_arr("qamdemod-cross", f"M{M}",
                    f"x=qamdemod(qammod(0:{M-1},{M}),{M});",
                    "x", np.arange(M))
        for trial in range(6):
            M = int(rng.choice([4, 8, 16]))
            const = (rng.normal(size=M)
                     + 1j * rng.normal(size=M))
            xs = rng.integers(0, M, 20)
            cmp_arr("genqammod", f"t{trial}",
                    f"x=genqammod({lit(xs)},{lit(const)});",
                    "x", const[xs])
            cmp_arr("genqamdemod", f"t{trial}",
                    f"x=genqamdemod({lit(const[xs])},"
                    f"{lit(const)});", "x", xs)

        # ---- pam / fsk / msk ----
        for M in (2, 4, 8, 16):
            xs = rng.integers(0, M, 24)
            for order in ("gray", "bin"):
                ph = float(rng.uniform(-1, 1))
                cmp_arr("pammod", f"M{M}{order}",
                        f"x=pammod({lit(xs)},{M},{ph!r},'{order}');",
                        "x", pam_ref(xs, M, ph, order))
                cmp_arr("pamdemod", f"M{M}{order}",
                        f"x=pamdemod({lit(pam_ref(xs,M,ph,order))},"
                        f"{M},{ph!r},'{order}');", "x", xs)
        for M, fsep, nsamp, Fs in ((2, 2, 8, None), (4, 2, 4, 16),
                                   (4, 8, 8, 32), (8, 1, 4, 16)):
            xs = rng.integers(0, M, 12)
            for cont in (True, False):
                for order in ("gray", "bin"):
                    args = f"{M},{fsep},{nsamp}"
                    if Fs is not None:
                        args += f",{Fs}"
                    elif not cont or order != "gray":
                        args += f",{nsamp}"
                    if not cont or order != "gray":
                        args += (f",'{ 'cont' if cont else 'discont'}'"
                                 f",'{order}'")
                    cmp_arr("fskmod", f"M{M}{cont}{order}",
                            f"x=fskmod({lit(xs)},{args});", "x",
                            fsk_ref(xs, M, fsep, nsamp, Fs, cont,
                                    order))
            cmp_arr("fskdemod", f"M{M}",
                    f"x=fskdemod({lit(fsk_ref(xs,M,fsep,nsamp,Fs))},"
                    f"{M},{fsep},{nsamp}"
                    + (f",{Fs}" if Fs else "") + ");",
                    "x", xs.reshape(-1, 1))
        for nsamp in (2, 4, 8):
            bits = rng.integers(0, 2, 16)
            # default 'diff': e_i = x_i xor e_{i-1}, e_{-1}=0
            enc = np.bitwise_xor.accumulate(bits)
            cmp_arr("mskmod", f"ns{nsamp}diff",
                    f"x=mskmod({lit(bits)},{nsamp});", "x",
                    msk_ref(enc, nsamp))
            cmp_arr("mskmod", f"ns{nsamp}nondiff",
                    f"x=mskmod({lit(bits)},{nsamp},'nondiff');",
                    "x", msk_ref(bits, nsamp))
            cmp_arr("mskdemod", f"ns{nsamp}",
                    f"x=mskdemod({lit(msk_ref(enc,nsamp))},"
                    f"{nsamp});", "x", bits.reshape(-1, 1))
            ini = float(rng.integers(0, 4)) * np.pi / 2
            cmp_arr("mskmod", f"ns{nsamp}ini",
                    f"x=mskmod({lit(bits)},{nsamp},'nondiff',"
                    f"{ini!r});", "x", msk_ref(bits, nsamp, ini))

        # ---- biterr / symerr / de2bi / bi2de ----
        for trial in range(10):
            a = rng.integers(0, 2, (6, 5))
            b = a.copy()
            flips = rng.random((6, 5)) < 0.3
            b[flips] = 1 - b[flips]
            for fn in ("biterr", "symerr"):
                for scope in ("overall", "column-wise",
                              "row-wise"):
                    if scope == "overall":
                        num = np.array([[np.sum(a != b)]])
                        rat = num / a.size
                    elif scope == "column-wise":
                        num = np.sum(a != b, axis=0).reshape(1, -1)
                        rat = num / a.shape[0]
                    else:
                        num = np.sum(a != b, axis=1).reshape(-1, 1)
                        rat = num / a.shape[1]
                    cmp_multi(fn, f"{trial}{scope}",
                              f"[x,y]={fn}({lit(a)},{lit(b)},"
                              f"'{scope}');",
                              {"x": num, "y": rat})
            # third output: indices of errors (column-major)
            ind = np.where((a != b).ravel(order="F"))[0] + 1
            cmp_multi("biterr-ind", f"{trial}",
                      f"[x,y,z]=biterr({lit(a)},{lit(b)});",
                      {"x": [[np.sum(a != b)]],
                       "y": [[np.mean(a != b)]],
                       "z": ind.reshape(-1, 1) if len(ind)
                       else np.zeros((0, 1))})
            # k-ary biterr: bits per symbol
            sa = rng.integers(0, 16, 20)
            sb = rng.integers(0, 16, 20)
            nbits = sum(bin(int(u) ^ int(v)).count("1")
                        for u, v in zip(sa, sb))
            cmp_multi("biterr-kary", f"{trial}",
                      f"[x,y]=biterr({lit(sa)},{lit(sb)},4);",
                      {"x": [[nbits]], "y": [[nbits / 80]]})
        for trial in range(12):
            d = rng.integers(0, 64, 10)
            n = int(rng.integers(6, 10))
            ref = np.array([[ (int(v) >> j) & 1
                               for j in range(n)] for v in d],
                           dtype=float)
            cmp_arr("de2bi", f"{trial}",
                    f"x=de2bi({lit(d)},{n});", "x", ref)
            cmp_arr("de2bi", f"{trial}msb",
                    f"x=de2bi({lit(d)},{n},'left-msb');", "x",
                    ref[:, ::-1])
            cmp_arr("bi2de", f"{trial}",
                    f"x=bi2de({lit(ref)});", "x",
                    d.reshape(-1, 1))
            cmp_arr("bi2de", f"{trial}msb",
                    f"x=bi2de({lit(ref[:,::-1])},'left-msb');",
                    "x", d.reshape(-1, 1))
            # base-p
            p = int(rng.choice([3, 4, 8]))
            dd = rng.integers(0, p ** 4, 8)
            refp = np.array([[ (int(v) // p ** j) % p
                                for j in range(4)] for v in dd],
                            dtype=float)
            cmp_arr("de2bi-basep", f"{trial}p{p}",
                    f"x=de2bi({lit(dd)},4,{p});", "x", refp)
            cmp_arr("bi2de-basep", f"{trial}p{p}",
                    f"x=bi2de({lit(refp)},{p});", "x",
                    dd.reshape(-1, 1))
        cmp_arr("de2bi", "default-width", "x=de2bi([0 1 5 8]);",
                "x", [[0, 0, 0, 0], [1, 0, 0, 0],
                      [1, 0, 1, 0], [0, 0, 0, 1]])

        # ---- convolutional coding ----
        for trial in range(8):
            L = int(rng.integers(4, 10))
            msg = rng.integers(0, 2, L)
            code = convenc_ref(msg)
            cmp_arr("convenc", f"{trial}",
                    f"x=convenc({lit(msg.reshape(-1,1))},"
                    f"poly2trellis(3,[5 7]));", "x", code)
            cmp_arr("vitdec", f"{trial}clean",
                    f"x=vitdec({lit(code)},"
                    f"poly2trellis(3,[5 7]),{L},'trunc','hard');",
                    "x", msg.reshape(-1, 1))
            # noisy: decoded codeword must attain brute-force ML
            noisy = code.ravel().copy()
            flip = rng.random(len(noisy)) < 0.15
            noisy[flip] = 1 - noisy[flip]
            best = min(np.sum(convenc_ref(
                np.array([(m >> (L - 1 - j)) & 1
                          for j in range(L)])).ravel() != noisy)
                for m in range(2 ** L))
            def ml_prop(env, noisy=noisy, best=best):
                dec = np.asarray(env["x"]).ravel().astype(int)
                return [len(dec) == len(noisy) // 2,
                        np.sum(convenc_ref(dec).ravel()
                               != noisy) == best]
            cmp_prop("vitdec-ml", f"{trial}",
                     f"x=vitdec({lit(noisy.reshape(-1,1))},"
                     f"poly2trellis(3,[5 7]),{L},'trunc','hard');",
                     ml_prop, 2)
            # terminated: msg + 2 tail zeros
            tmsg = np.concatenate([msg, [0, 0]])
            tcode = convenc_ref(tmsg)
            cmp_arr("vitdec", f"{trial}term",
                    f"x=vitdec({lit(tcode)},"
                    f"poly2trellis(3,[5 7]),{L+2},'term','hard');",
                    "x", tmsg.reshape(-1, 1))
        # rate 1/3, constraint 4 (octal 13 15 17)
        msg = rng.integers(0, 2, 9)
        code = convenc_ref(msg, (0b1011, 0b1101, 0b1111), 4)
        cmp_arr("convenc", "rate13",
                f"x=convenc({lit(msg.reshape(-1,1))},"
                f"poly2trellis(4,[13 15 17]));", "x", code)
        cmp_arr("vitdec", "rate13",
                f"x=vitdec({lit(code)},"
                f"poly2trellis(4,[13 15 17]),9,'trunc','hard');",
                "x", msg.reshape(-1, 1))

        # ---- block codes ----
        for m in (3, 4):
            n, k = 2 ** m - 1, 2 ** m - 1 - m
            def hamm_prop(env, n=n, k=k, m=m):
                H = np.asarray(env["h"]) % 2
                G = np.asarray(env["g"]) % 2
                words = []
                for v in range(2 ** k):
                    msgv = np.array([(v >> j) & 1
                                     for j in range(k)])
                    words.append((msgv @ G) % 2)
                words = np.array(words)
                dmin = min(np.sum(w) for w in words[1:])
                return [H.shape == (m, n), G.shape == (k, n),
                        np.all((H @ G.T) % 2 == 0), dmin == 3,
                        len(set(map(tuple, words))) == 2 ** k]
            cmp_prop("hammgen", f"m{m}",
                     f"[h,g]=hammgen({m});", hamm_prop, 5)
        for n, k in ((7, 4), (15, 11), (15, 7)):
            def cycl_prop(env, n=n, k=k):
                H = np.asarray(env["h"]) % 2
                G = np.asarray(env["g"]) % 2
                return [H.shape == (n - k, n),
                        G.shape == (k, n),
                        np.all((H @ G.T) % 2 == 0)]
            cmp_prop("cyclgen", f"{n},{k}",
                     f"[h,g]=cyclgen({n},cyclpoly({n},{k}));",
                     cycl_prop, 3)
            msg = rng.integers(0, 2, k)
            cmp_arr("encode-cyclic", f"{n},{k}",
                    f"x=decode(encode({lit(msg)},{n},{k},"
                    f"'cyclic'),{n},{k},'cyclic');", "x", msg)
            msgh = rng.integers(0, 2, 4) if n == 7 else None
            if msgh is not None:
                cmp_arr("encode-hamming", "7,4",
                        f"x=decode(encode({lit(msgh)},7,4,"
                        f"'hamming'),7,4,'hamming');", "x", msgh)
        # BCH / RS: roundtrip + t-error correction by flipping
        for n, k, t in ((7, 4, 1), (15, 7, 2), (15, 5, 3)):
            msg = rng.integers(0, 2, k)
            cmp_arr("bchenc-dec", f"{n},{k}",
                    f"x=bchdec(bchenc({lit(msg)},{n},{k}),"
                    f"{n},{k});", "x", msg)
            pos = rng.choice(n, t, replace=False)
            flip = np.zeros(n); flip[pos] = 1
            cmp_arr("bchdec-err", f"{n},{k}",
                    f"c=bchenc({lit(msg)},{n},{k});"
                    f"x=bchdec(mod(c+{lit(flip)},2),{n},{k});",
                    "x", msg)
        for n, k in ((7, 3), (15, 9)):
            m = int(round(math.log2(n + 1)))
            msg = rng.integers(0, n + 1, k)
            cmp_arr("rsenc-dec", f"{n},{k}",
                    f"x=rsdec(rsenc({lit(msg)},{n},{k}),"
                    f"{n},{k});", "x", msg)
            t = (n - k) // 2
            pos = rng.choice(n, t, replace=False)
            err = np.zeros(n)
            err[pos] = rng.integers(1, n + 1, t)
            cmp_arr("rsdec-err", f"{n},{k}",
                    f"c=rsenc({lit(msg)},{n},{k});"
                    f"x=rsdec(mod(c+{lit(err)},{n+1}),{n},{k});",
                    "x", msg)
        cmp_arr("rsgenpoly", "7,3", "x=rsgenpoly(7,3);", "x",
                rs_genpoly_ref(7, 3))
        cmp_multi("rsgenpoly", "7,3t", "[x,y]=rsgenpoly(7,3);",
                  {"x": rs_genpoly_ref(7, 3), "y": [[2]]})
        cmp_arr("bchgenpoly", "7,4", "x=bchgenpoly(7,4);", "x",
                [1, 0, 1, 1])
        cmp_arr("bchgenpoly", "15,7", "x=bchgenpoly(15,7);", "x",
                [1, 1, 1, 0, 1, 0, 0, 0, 1])
        cmp_arr("cyclpoly", "7,4", "x=cyclpoly(7,4);", "x",
                [1, 0, 1, 1])
        # gen2par / syndtable properties
        P = rng.integers(0, 2, (4, 3)).astype(float)
        G = np.hstack([np.eye(4), P])
        Href = np.hstack([P.T, np.eye(3)])
        cmp_arr("gen2par", "std", f"x=gen2par({lit(G)});", "x",
                Href)
        cmp_arr("gen2par", "inv", f"x=gen2par({lit(Href)});",
                "x", G)
        def synd_prop(env, H=Href):
            T = np.asarray(env["x"]) % 2
            syns = set()
            ok = T.shape == (8, 7)
            for row in T:
                syns.add(tuple((H @ row) % 2))
            return [ok, len(syns) == 8,
                    np.all(T[0] == 0)]
        cmp_prop("syndtable", "std",
                 f"x=syndtable({lit(Href)});", synd_prop, 3)

        # ---- awgn / ber ----
        for snr in (-5, 0, 10, 20):
            # measured SNR of output noise, large N, band from
            # chi-square sd sqrt(2/N) in power (~0.045 -> 0.2dB)
            def awgn_prop(env, snr=snr):
                y = np.asarray(env["x"], dtype=complex).ravel()
                noise = y - 1
                meas = 10 * np.log10(1 / np.mean(
                    np.abs(noise) ** 2))
                return [abs(meas - snr) < 0.6,
                        abs(np.mean(noise)) < 0.05]
            cmp_prop("awgn", f"snr{snr}",
                     f"rng({seed});"
                     f"x=awgn(ones(1,4000),{snr},'measured');",
                     awgn_prop, 2)
            cmp_prop("awgn", f"snr{snr}cplx",
                     f"rng({seed+1});"
                     f"x=awgn((1+1i)*ones(1,4000),{snr},"
                     f"'measured');",
                     lambda env, snr=snr: [
                         abs(10 * np.log10(
                             2 / np.mean(np.abs(
                                 np.asarray(env["x"],
                                            dtype=complex)
                                 - (1 + 1j)) ** 2)) - snr) < 0.6],
                     1)
        xs = np.linspace(-2, 4, 13)
        cmp_arr("qfunc", "grid", f"x=qfunc({lit(xs)});", "x",
                0.5 * erfc(xs / math.sqrt(2)))
        cmp_arr("qfuncinv", "grid",
                f"x=qfuncinv({lit(0.5*erfc(xs/math.sqrt(2)))});",
                "x", xs, tol=1e-7)
        for ebn0 in (-2, 0, 4, 8):
            g = 10 ** (ebn0 / 10)
            cmp_arr("berawgn", f"psk4 {ebn0}",
                    f"x=berawgn({ebn0},'psk',4,'nondiff');", "x",
                    [[0.5 * erfc(math.sqrt(2 * 2 * g)
                                 * math.sin(math.pi / 4)
                                 / math.sqrt(2))]])
            cmp_arr("berawgn", f"psk2 {ebn0}",
                    f"x=berawgn({ebn0},'psk',2,'nondiff');", "x",
                    [[0.5 * erfc(math.sqrt(g))]])
            cmp_arr("berawgn", f"qam16 {ebn0}",
                    f"x=berawgn({ebn0},'qam',16);", "x",
                    [[(4 / 4) * (1 - 1 / 4) * 0.5 * erfc(
                        math.sqrt(3 * 4 * g / 15)
                        / math.sqrt(2))]])

        # ---- new names ----
        for mod, M in (("psk", 8), ("pam", 8), ("fsk", 8),
                       ("dpsk", 8), ("qam", 16), ("qam", 64)):
            xs = np.arange(M)
            if mod == "qam":
                h = int(math.log2(M)) // 2
                ref = np.array([ (graycode(int(x) >> h) << h)
                                 | graycode(int(x) & ((1 << h) - 1))
                                 for x in xs], dtype=float)
            else:
                ref = np.array([graycode(int(x)) for x in xs],
                               dtype=float)
            cmp_multi("bin2gray", f"{mod}{M}",
                      f"[x,y]=bin2gray({lit(xs)},'{mod}',{M});",
                      {"x": ref, "y": ref}, new=True)
            cmp_arr("gray2bin", f"{mod}{M}",
                    f"x=gray2bin({lit(ref)},'{mod}',{M});", "x",
                    xs, new=True)
        for trial in range(6):
            a = rng.normal(size=(7, 3)) + 1j * rng.normal(
                size=(7, 3))
            ns = int(rng.integers(1, 6))
            cmp_arr("rectpulse", f"{trial}",
                    f"x=rectpulse({lit(a)},{ns});", "x",
                    np.repeat(a, ns, axis=0), new=True)
            cmp_arr("intdump", f"{trial}",
                    f"x=intdump({lit(np.repeat(a,ns,axis=0))},"
                    f"{ns});", "x", a, new=True)
            v = rng.normal(size=(12, 2))
            cmp_arr("intdump", f"{trial}avg",
                    f"x=intdump({lit(v)},3);", "x",
                    np.array([v[0:3].mean(0), v[3:6].mean(0),
                              v[6:9].mean(0), v[9:12].mean(0)]), new=True)
        for beta, span, sps in ((0.25, 6, 4), (0.5, 4, 8),
                                (0.0, 6, 4), (1.0, 4, 4),
                                (0.3, 5, 6)):
            cmp_arr("rcosdesign", f"{beta},{span},{sps}",
                    f"x=rcosdesign({beta},{span},{sps});", "x",
                    rcos_ref(beta, span, sps), new=True)
            cmp_arr("rcosdesign", f"{beta},{span},{sps}n",
                    f"x=rcosdesign({beta},{span},{sps},"
                    f"'normal');", "x",
                    rcos_ref(beta, span, sps, "normal"),
                    new=True)
        for bt, span, sps in ((0.3, 4, 8), (0.5, 3, 4),
                              (0.25, 6, 4)):
            cmp_arr("gaussdesign", f"{bt},{span},{sps}",
                    f"x=gaussdesign({bt},{span},{sps});", "x",
                    gauss_ref(bt, span, sps), new=True)
        cmp_arr("gaussdesign", "defaults", "x=gaussdesign(0.3);",
                "x", gauss_ref(0.3, 3, 2), new=True)
        for octs in ([13, 15], [7], [35, 27], [123]):
            rows = []
            width = max(len(oct(int(o))[2:]) for o in octs)
            # octal digits as decimal-looking number
            def octval(o):
                return int(str(int(o)), 8)
            width = max(octval(o).bit_length() for o in octs)
            for o in octs:
                v = octval(o)
                rows.append([(v >> (width - 1 - j)) & 1
                             for j in range(width)])
            cmp_arr("oct2poly", f"{octs}",
                    f"x=oct2poly({lit(np.array(octs))});", "x",
                    np.array(rows, dtype=float), new=True)
        for hx, ref in (("D", [1, 1, 0, 1]),
                        ("1A", [1, 1, 0, 1, 0]),
                        ("FF", [1] * 8), ("0", [0])):
            cmp_arr("hex2poly", hx, f"x=hex2poly('{hx}');", "x",
                    [ref], new=True)
        for trial in range(6):
            v = rng.integers(0, 100, int(rng.integers(1, 20)))
            cols = int(rng.integers(1, 7))
            rows = math.ceil(len(v) / cols)
            pad = rows * cols - len(v)
            ref = np.concatenate([v, np.zeros(pad)]).reshape(
                rows, cols)
            cmp_multi("vec2mat", f"{trial}",
                      f"[x,y]=vec2mat({lit(v)},{cols});",
                      {"x": ref, "y": [[pad]]}, new=True)
            padv = rng.integers(0, 9, 3)
            ref2 = ref.copy()
            if pad:
                vals = [padv[min(i, 2)] for i in range(pad)]
                ref2.ravel()[len(v):] = vals
            cmp_arr("vec2mat", f"{trial}pad",
                    f"x=vec2mat({lit(v)},{cols},{lit(padv)});",
                    "x", ref2, new=True)
        for num, k, h in ((16, 3, 4), (8, 5, 0), (32, 7, 11)):
            data = rng.normal(size=(num, 2))
            perm = alg_perm(num, "takeshita-costello", k, h)
            cmp_arr("algintrlv", f"tc{num}",
                    f"x=algintrlv({lit(data)},{num},"
                    f"'takeshita-costello',{k},{h});", "x",
                    data[[p - 1 for p in perm]], new=True)
            cmp_arr("algdeintrlv", f"tc{num}",
                    f"x=algdeintrlv("
                    f"{lit(data[[p-1 for p in perm]])},{num},"
                    f"'takeshita-costello',{k},{h});", "x",
                    data, new=True)
        for num, A in ((10, 2), (10, 8), (6, 3), (12, 2)):
            data = rng.normal(size=(num, 2))
            perm = alg_perm(num, "welch-costas", A)
            cmp_arr("algintrlv", f"wc{num},{A}",
                    f"x=algintrlv({lit(data)},{num},"
                    f"'welch-costas',{A});", "x",
                    data[[p - 1 for p in perm]], new=True)
            cmp_arr("algdeintrlv", f"wc{num},{A}",
                    f"x=algdeintrlv("
                    f"{lit(data[[p-1 for p in perm]])},{num},"
                    f"'welch-costas',{A});", "x", data,
                    new=True)

        # ---- invalid inputs ----
        invalids = [
            "x=pskmod([0 4],4);", "x=pskmod([0 1],1);",
            "x=qammod([0 16],16);", "x=qammod([0 1],3);",
            "x=pammod([0 4],4);", "x=fskmod([0 2],2,2,4);",
            "x=fskmod([0 1],2,2,1);", "x=dpskmod([0 4],4);",
            "x=mskmod([0 2],4);", "x=genqammod([0 4],[1 2 3 4]);",
            "x=biterr([0 1],[0]);", "x=de2bi(-1,4);",
            "x=de2bi(16,4);", "x=bi2de([0 2]);",
            "x=convenc([0 2],poly2trellis(3,[5 7]));",
            "x=vitdec([0 1 1],poly2trellis(3,[5 7]),2,"
            "'trunc','hard');",
            "x=hammgen(1);", "x=cyclgen(7,[1 0 1]);",
            "x=rsenc([1 9 2],7,3);",
            "x=awgn([1 1],'x');", "x=qfuncinv(2);",
            "x=pskmod([0 1],4,0,'bogus');",
            "x=qammod([0 1],16,'bogus');",
        ]
        for src in invalids:
            cmp_invalid("invalid-existing", src, src)
        new_invalids = [
            "x=bin2gray([0 8],'psk',8);",
            "x=bin2gray([0 1],'bogus',8);",
            "x=gray2bin([0 1],'psk',3);",
            "x=rectpulse([1 2],0);", "x=intdump([1 2 3],2);",
            "x=rcosdesign(1.5,6,4);", "x=rcosdesign(0.25,5,3);",
            "x=gaussdesign(-0.3,4,8);",
            "x=gaussdesign(0.3,5,3);",
            "x=oct2poly(19);", "x=hex2poly('G');",
            "x=vec2mat([1 2 3],0);",
            "x=algintrlv([1 2 3],3,'takeshita-costello',1,0);",
            "x=algintrlv((1:16)',16,'takeshita-costello',4,0);",
            "x=algintrlv((1:10)',10,'welch-costas',3);",
            "x=algdeintrlv((1:10)',9,'welch-costas',2);",
        ]
        for src in new_invalids:
            cmp_invalid("invalid-new", src, src, new=True)

    total_cases = sum(s[0] for s in STATS.values())
    total_elem = sum(s[1] for s in STATS.values())
    total_bad = sum(s[2] for s in STATS.values())
    new_bad = sum(s[2] for s in STATS.values() if s[3])
    print(f"builtins={len(mr.BUILTINS)}")
    for name in sorted(STATS):
        c, e, b, new = STATS[name]
        print(f"{name:22s} cases={c:5d} elements={e:7d} "
              f"mismatch={b:7d}{' NEW' if new else ''}")
    print(f"TOTAL cases={total_cases} elements={total_elem} "
          f"mismatch={total_bad} new_mismatch={new_bad}")
    for ex in EXAMPLES:
        print("EX", ex)


if __name__ == "__main__":
    main()
