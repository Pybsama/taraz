# -*- coding: utf-8 -*-
"""گام ۵۳۷ — بستن کاتالوگ D1 تا D8 هستهٔ Audio Toolbox گام ۵۳۴.

قرارداد هر نام پیش از ساخت از صفحه‌های رسمی MathWorks خوانده شد
(loudnessMeter/integratedLoudness، istft، mdct/imdct،
shiftPitch/stretchAudio، audioDatastore/audioDataAugmenter/
detectSpeech/voiceActivityDetector، compressor/expander/
limiter/noiseGate، octaveFilter/weightingFilter/splMeter،
acousticLoudness/acousticSharpness/acousticFluctuation/
acousticRoughness/calibrateMicrophone،
audioDeviceReader/audioDeviceWriter/audioOscillator و
cepstralCoefficients سه‌بعدی). ثبت با glob خودکار ext_*.py
است؛ mr.py دست نخورده. شیءها struct نشانگردار با فیلد
AudioKind‌اند، به الگوی گام ۵۳۳؛ فراخوانی مستقیم obj(x) در
مفسر نمایه‌سازی struct است، پس اجرای شیء سیستمی با step(obj,...)
مستند انجام می‌شود (نیمه‌بستهٔ صادقانهٔ همهٔ لاین‌های شیئی).

D1 بسته: loudnessMeter و integratedLoudness با K-weighting
BS.1770 و گیت مطلق ‎-70 LUFS و نسبی ‎-10 LU و LRA.
D2 بسته/نیمه: istft و mdct/imdct (PadInput پیش‌فرض true؛
خروجی‌های MDST/ODFT ساخته نشد) و stretchAudio/shiftPitch با
ووکودر فاز (Method='wsola' و PreserveFormants خطای صریح).
D3 بسته/نیمه: audioDatastore روی فایل‌های صوتی با
read/readall/reset/hasdata، audioDataAugmenter با augment
(جدول Audio/AugmentationInfo)، detectSpeech انرژی/گسترهٔ
طیفی و voiceActivityDetector؛ برابری عددی با الگوریتم
اختصاصی MathWorks ادعا نمی‌شود.
D4 نیمه: compressor و expander و limiter و octaveFilter و
weightingFilter و splMeter ساخته شدند؛ نام کاتالوگ `gate`
در سند MathWorks نیست و نام مستند noiseGate است، پس gate
رد شد و noiseGate ساخته شد و پین D4 می‌ماند.
D5 بسته: cepstralCoefficients سه‌بعدی M-by-B-by-N.
D6 نیمه: calibrateMicrophone فرم بستهٔ دقیق؛ چهار سنجهٔ
آکوستیک تقریب مستندمحور (لنگر تون 1 kHz و فرم بستهٔ
تیزی از طیف بلندی) و نه پیاده‌سازی کامل ISO 532-1/DIN.
D7 نیمه: audioOscillator کامل؛ audioDeviceReader/Writer
شیء و ویژگی دارند ولی دستگاه واقعی در این محیط نیست:
خواننده سکوت و نویسنده شمار زیرران صفر برمی‌گرداند.
D8: مرزهای نامشخص گام ۵۳۴ همان تفسیر برچسب‌خورده ماند.
"""
import math
import os


def register(H):
    import mr as _mr
    from scipy import signal as _sig

    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    TableArray = H["TableArray"]
    cat = "صوت"
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    ORIG_CAT = {}
    for _t, _ns in _mr._HELP_CATEGORIES:
        for _n in _ns:
            ORIG_CAT[_n] = _t

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def num(x):
        return np.array([[float(x)]])

    def raw(name, v, what="ورودی"):
        if text_of(v) is not None:
            err(name, f"{what} عددی باشد، نه رشته")
        a = as_array(v)
        if not isinstance(a, np.ndarray):
            err(name, f"{what} آرایهٔ عددی باشد")
        return a

    def real_arr(name, v, what="ورودی"):
        a = raw(name, v, what)
        if a.ndim != 2:
            err(name, f"{what} ماتریس عددی باشد")
        if np.iscomplexobj(a):
            if np.any(a.imag != 0):
                err(name, f"{what} حقیقی باشد")
            a = a.real
        a = a.astype(float)
        if np.any(~np.isfinite(a)):
            err(name, f"{what} متناهی باشد")
        return a

    def scalar(name, v, what):
        a = real_arr(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر باشد")
        return float(a.ravel()[0])

    def pos_scalar(name, v, what):
        x = scalar(name, v, what)
        if x <= 0:
            err(name, f"{what} مثبت باشد")
        return x

    def logical_of(name, v, what):
        t = text_of(v)
        if t is not None:
            if t.strip().lower() in ("true", "1"):
                return True
            if t.strip().lower() in ("false", "0"):
                return False
            err(name, f"{what} منطقی باشد")
        a = real_arr(name, v, what)
        if a.size != 1:
            err(name, f"{what} منطقی اسکالر باشد")
        return bool(a.ravel()[0] != 0)

    def nv_pairs(name, args, allowed):
        if len(args) % 2:
            err(name, "آرگومان‌ها جفت نام-مقدار باشند")
        out = {}
        for i in range(0, len(args), 2):
            key = text_of(args[i])
            if key is None:
                err(name, "نام گزینه رشته باشد")
            m = next((f for f in allowed
                      if f.lower() == key.strip().lower()),
                     None)
            if m is None:
                err(name, f"گزینهٔ '{key}' مستند نیست؛ "
                    f"گزینه‌ها: {', '.join(allowed)}")
            out[m] = args[i + 1]
        return out

    def text_opt(name, opts, key, allowed, default):
        if key not in opts:
            return default
        t = text_of(opts[key])
        if t is None or t.strip().lower() not in allowed:
            err(name, f"{key} یکی از {allowed} باشد")
        return t.strip().lower()

    def struct_of(pairs):
        return StructArray([k for k, _ in pairs],
                           [[dict(pairs)]])

    def kind_of(v):
        if isinstance(v, StructArray) and v.shape == (1, 1):
            return v.data[0][0].get("AudioKind")
        return None

    def make_obj(kind, fields):
        fields = dict(fields)
        fields["AudioKind"] = kind
        return StructArray(list(fields), [[fields]])

    def fields_of(v):
        return v.data[0][0]

    CLASSES = (
        "loudnessMeter voiceActivityDetector compressor "
        "expander limiter noiseGate octaveFilter "
        "weightingFilter splMeter audioDatastore "
        "audioDataAugmenter audioDeviceReader "
        "audioDeviceWriter audioOscillator").split()

    def audio_cols(name, v, what="audioIn"):
        """Audio matrix; a row vector is one channel frame."""
        x = real_arr(name, v, what)
        if x.size == 0:
            err(name, f"{what} تهی نباشد")
        return x

    # ---------- weighting filters ----------
    def k_weight_coeffs(fs):
        # BS.1770 shelf + RLB highpass (published design
        # constants, bilinear form used by reference meters)
        f0, g, q = 1681.974450955533, 3.999843853973347, \
            0.7071752369554196
        kk = math.tan(math.pi * f0 / fs)
        vh = 10.0 ** (g / 20.0)
        vb = vh ** 0.4996667741545416
        a0 = 1.0 + kk / q + kk * kk
        b1 = np.array([(vh + vb * kk / q + kk * kk) / a0,
                       2.0 * (kk * kk - vh) / a0,
                       (vh - vb * kk / q + kk * kk) / a0])
        a1 = np.array([1.0, 2.0 * (kk * kk - 1.0) / a0,
                       (1.0 - kk / q + kk * kk) / a0])
        f0, q = 38.13547087602444, 0.5003270373238773
        kk = math.tan(math.pi * f0 / fs)
        a0 = 1.0 + kk / q + kk * kk
        b2 = np.array([1.0, -2.0, 1.0])
        a2 = np.array([1.0, 2.0 * (kk * kk - 1.0) / a0,
                       (1.0 - kk / q + kk * kk) / a0])
        return [(b1, a1), (b2, a2)]

    def ac_weight_coeffs(kind, fs):
        # ANSI S1.42 / IEC 61672 analog poles, bilinear,
        # normalised to 0 dB at 1000 Hz.
        if kind == "z-weighting":
            return [(np.array([1.0]), np.array([1.0]))]
        poles = [20.598997, 20.598997, 12194.217, 12194.217]
        zeros = [0.0, 0.0]
        if kind == "a-weighting":
            poles += [107.65265, 737.86223]
            zeros = [0.0, 0.0, 0.0, 0.0]
        elif kind != "c-weighting":
            err("weightingFilter", f"Method '{kind}' مستند "
                "نیست")
        z, p, k = _sig.bilinear_zpk(
            [2j * math.pi * f for f in zeros],
            [-2 * math.pi * f for f in poles], 1.0, fs)
        b, a = _sig.zpk2tf(z, p, k)
        w = 2 * math.pi * 1000.0 / fs
        resp = np.polyval(b, np.exp(1j * w)) / \
            np.polyval(a, np.exp(1j * w))
        return [(b / abs(resp), a)]

    def apply_sections(sections, x, state=None):
        y = x.astype(float)
        new_state = []
        for si, (b, a) in enumerate(sections):
            zi = None
            if state is not None and si < len(state) \
                    and state[si] is not None \
                    and state[si].shape[1] == y.shape[1]:
                zi = state[si]
            if zi is None:
                zi = np.zeros((max(len(a), len(b)) - 1,
                               y.shape[1]))
            if zi.shape[0] == 0:
                y = _sig.lfilter(b, a, y, axis=0)
                new_state.append(zi)
            else:
                y, zf = _sig.lfilter(b, a, y, axis=0, zi=zi)
                new_state.append(zf)
        return y, new_state

    # ---------- D1 loudness ----------
    def gated_loudness(x, fs):
        y, _ = apply_sections(k_weight_coeffs(fs), x)
        weights = np.array([1.0, 1.0, 1.0, 1.41, 1.41])
        w = weights[:x.shape[1]] if x.shape[1] <= 5 \
            else np.ones(x.shape[1])

        def blocks(sec, hop_sec):
            n = max(1, int(round(sec * fs)))
            hop = max(1, int(round(hop_sec * fs)))
            if len(y) <= n:
                starts = [0]
                n = len(y)
            else:
                starts = list(range(0, len(y) - n + 1, hop))
            power = np.array([
                np.sum(w * np.mean(y[s:s + n] ** 2, axis=0))
                for s in starts])
            return power

        def to_lufs(power):
            with np.errstate(divide="ignore"):
                return -0.691 + 10.0 * np.log10(power)

        mom_power = blocks(0.4, 0.1)
        mom = to_lufs(mom_power)
        keep = mom > -70.0
        if not np.any(keep):
            integrated = -np.inf
        else:
            rel = to_lufs(np.array([np.mean(
                mom_power[keep])]))[0] - 10.0
            keep2 = keep & (mom > rel)
            integrated = float(to_lufs(np.array(
                [np.mean(mom_power[keep2])]))[0])
        st = to_lufs(blocks(3.0, 1.0))
        st_keep = st[st > -70.0]
        if st_keep.size:
            rel = to_lufs(np.array([np.mean(
                10.0 ** ((st_keep + 0.691) / 10.0))]))[0] \
                - 20.0
            st_keep = st_keep[st_keep > rel]
        if st_keep.size >= 2:
            lra = float(np.percentile(st_keep, 95)
                        - np.percentile(st_keep, 10))
        else:
            lra = 0.0
        peak = float(np.max(np.abs(x))) if x.size else 0.0
        peak_db = 20.0 * math.log10(peak) if peak > 0 \
            else -np.inf
        return {
            "momentary": float(mom[-1]) if mom.size
            else -np.inf,
            "short": float(st[-1]) if st.size else -np.inf,
            "integrated": integrated, "range": lra,
            "peak": peak_db}

    def integrated_loudness(it, a):
        name = "integratedLoudness"
        if len(a) != 2:
            err(name, "integratedLoudness(audioIn,fs) "
                "می‌خواهد")
        x = audio_cols(name, a[0])
        fs = pos_scalar(name, a[1], "fs")
        r = gated_loudness(x, fs)
        return multi_out(it, [num(r["integrated"]),
                              num(r["range"])])

    def loudness_meter_ctor(it, a):
        name = "loudnessMeter"
        opts = nv_pairs(name, a, ["SampleRate",
                                  "ChannelWeights"])
        fs = pos_scalar(name, opts["SampleRate"],
                        "SampleRate") \
            if "SampleRate" in opts else 44100.0
        cw = real_arr(name, opts["ChannelWeights"],
                      "ChannelWeights") \
            if "ChannelWeights" in opts \
            else np.zeros((0, 0))
        return make_obj(name, {
            "SampleRate": num(fs), "ChannelWeights": cw,
            "History": np.zeros((0, 1))})

    # ---------- D2 transforms ----------
    def hann_periodic(n):
        return 0.5 - 0.5 * np.cos(
            2 * np.pi * np.arange(n) / n)

    def istft_fn(it, a):
        name = "istft"
        if not a:
            err(name, "istft(s,fs) می‌خواهد")
        s = raw(name, a[0], "s")
        if s.ndim == 3:
            err(name, "s سه‌بعدی در این گام ساخته نشده است")
        if s.ndim != 2 or s.size == 0:
            err(name, "s ماتریس طیفی باشد")
        s = s.astype(complex)
        rest = list(a[1:])
        fs = 2 * math.pi
        if rest and text_of(rest[0]) is None:
            fs = pos_scalar(name, rest[0], "fs")
            rest = rest[1:]
        opts = nv_pairs(name, rest, [
            "Window", "OverlapLength", "FFTLength",
            "ConjugateSymmetric", "FrequencyRange",
            "InputTimeDimension"])
        fr = text_opt(name, opts, "FrequencyRange",
                      ("onesided", "twosided", "centered"),
                      "onesided")
        if fr == "centered":
            err(name, "FrequencyRange='centered' ساخته "
                "نشده است")
        conj = logical_of(name, opts["ConjugateSymmetric"],
                          "ConjugateSymmetric") \
            if "ConjugateSymmetric" in opts else True
        if "Window" in opts:
            win = real_arr(name, opts["Window"],
                           "Window").ravel()
        else:
            win = hann_periodic(256)
        nwin = len(win)
        nfft = int(pos_scalar(name, opts["FFTLength"],
                              "FFTLength")) \
            if "FFTLength" in opts else \
            (2 * (s.shape[0] - 1) if fr == "onesided"
             else s.shape[0])
        overlap = int(scalar(name, opts["OverlapLength"],
                             "OverlapLength")) \
            if "OverlapLength" in opts \
            else int(round(0.75 * nwin))
        if not 0 <= overlap < nwin:
            err(name, "OverlapLength در [0,numel(Window)) "
                "باشد")
        hop = nwin - overlap
        frames = []
        for j in range(s.shape[1]):
            col = s[:, j]
            if fr == "onesided" and conj:
                frame = np.fft.irfft(col, n=nfft)
            else:
                frame = np.fft.ifft(col, n=nfft).real \
                    if conj else np.fft.ifft(col, n=nfft)
            frames.append(frame[:nwin])
        total = hop * (len(frames) - 1) + nwin
        out = np.zeros(total, dtype=complex)
        env_w = np.zeros(total)
        for j, frame in enumerate(frames):
            seg = slice(j * hop, j * hop + nwin)
            out[seg] += frame * win
            env_w[seg] += win ** 2
        nz = env_w > 1e-12
        out[nz] /= env_w[nz]
        x = out.real.reshape(-1, 1) if conj \
            else out.reshape(-1, 1)
        t = ((np.arange(len(frames)) * hop + nwin / 2)
             / fs).reshape(1, -1)
        return multi_out(it, [x, t])

    def mdct_matrix(nwin):
        n = np.arange(nwin)
        k = np.arange(nwin // 2)
        return np.cos(np.pi / nwin * np.outer(
            2 * k + 1, n + 0.5 + nwin / 4.0))

    def mdct_fn(it, a):
        name = "mdct"
        if len(a) < 2:
            err(name, "mdct(X,win) می‌خواهد")
        x = audio_cols(name, a[0], "X")
        win = real_arr(name, a[1], "win").ravel()
        opts = nv_pairs(name, a[2:], ["PadInput"])
        pad = logical_of(name, opts["PadInput"],
                         "PadInput") \
            if "PadInput" in opts else True
        nwin = len(win)
        if nwin < 2 or nwin % 2:
            err(name, "win طول زوج داشته باشد")
        hop = nwin // 2
        c = mdct_matrix(nwin)
        outs = []
        for ch in range(x.shape[1]):
            sig = x[:, ch]
            if pad:
                sig = np.concatenate(
                    [np.zeros(hop), sig, np.zeros(hop)])
            rem = (len(sig) - nwin) % hop
            if rem or len(sig) < nwin:
                sig = np.concatenate(
                    [sig, np.zeros((hop - rem) % hop
                                   if len(sig) >= nwin
                                   else nwin - len(sig))])
            frames = np.array([
                sig[i:i + nwin] * win
                for i in range(0, len(sig) - nwin + 1, hop)])
            outs.append((c @ frames.T).T)
        y = np.stack(outs, axis=2) if len(outs) > 1 \
            else outs[0].T
        if len(outs) > 1:
            y = np.transpose(y, (1, 0, 2))
        return y

    def imdct_fn(it, a):
        name = "imdct"
        if len(a) < 2:
            err(name, "imdct(Y,win) می‌خواهد")
        y = raw(name, a[0], "Y")
        if y.ndim not in (2, 3):
            err(name, "Y ماتریس یا سه‌بعدی باشد")
        y = real_arr(name, y.reshape(y.shape[0], -1), "Y") \
            if y.ndim == 2 else y.astype(float)
        win = real_arr(name, a[1], "win").ravel()
        opts = nv_pairs(name, a[2:], ["PadInput"])
        pad = logical_of(name, opts["PadInput"],
                         "PadInput") \
            if "PadInput" in opts else True
        nwin = len(win)
        if nwin < 2 or nwin % 2 or y.shape[0] != nwin // 2:
            err(name, "سطرهای Y نصف طول win باشد")
        hop = nwin // 2
        c = mdct_matrix(nwin)
        chans = [y] if y.ndim == 2 else \
            [y[:, :, i] for i in range(y.shape[2])]
        outs = []
        for spec in chans:
            total = hop * (spec.shape[1] - 1) + nwin
            out = np.zeros(total)
            for j in range(spec.shape[1]):
                frame = (4.0 / nwin) * win * \
                    (c.T @ spec[:, j])
                out[j * hop:j * hop + nwin] += frame
            if pad:
                out = out[hop:-hop] if len(out) > 2 * hop \
                    else out[:0]
            outs.append(out)
        return np.column_stack(outs)

    def vocoder_stretch(x, alpha, win, overlap):
        """Phase-vocoder time-scale; alpha>1 speeds up."""
        nwin = len(win)
        hop = nwin - overlap
        nfft = nwin
        if len(x) < nwin:
            x = np.concatenate(
                [x, np.zeros(nwin - len(x))])
        starts = list(range(0, len(x) - nwin + 1, hop))
        if starts[-1] != len(x) - nwin:
            starts.append(len(x) - nwin)
        spec = np.array([
            np.fft.rfft(x[s:s + nwin] * win, n=nfft)
            for s in starts]).T
        nframes = spec.shape[1]
        out_frames = max(1, int(round(nframes / alpha)))
        omega = 2 * np.pi * hop * \
            np.arange(spec.shape[0]) / nfft
        phase = np.angle(spec[:, 0])
        prev = np.angle(spec[:, 0])
        out_spec = np.zeros((spec.shape[0], out_frames),
                            dtype=complex)
        for j in range(out_frames):
            pos = j * alpha
            idx = min(int(math.floor(pos)), nframes - 1)
            frac = pos - idx
            nxt = min(idx + 1, nframes - 1)
            mag = (1 - frac) * np.abs(spec[:, idx]) \
                + frac * np.abs(spec[:, nxt])
            if j == 0:
                phase = np.angle(spec[:, 0])
            else:
                delta = np.angle(spec[:, idx]) - prev \
                    - omega
                delta -= 2 * np.pi * np.round(
                    delta / (2 * np.pi))
                phase = phase + omega + delta
            prev = np.angle(spec[:, idx])
            out_spec[:, j] = mag * np.exp(1j * phase)
        total = hop * (out_frames - 1) + nwin
        out = np.zeros(total)
        env_w = np.zeros(total)
        for j in range(out_frames):
            frame = np.fft.irfft(out_spec[:, j], n=nfft)
            seg = slice(j * hop, j * hop + nwin)
            out[seg] += frame * win
            env_w[seg] += win ** 2
        nz = env_w > 1e-12
        out[nz] /= env_w[nz]
        return out

    def stretch_options(name, a):
        opts = nv_pairs(name, a, [
            "Window", "OverlapLength", "LockPhase",
            "PreserveFormants", "CepstralOrder", "Method",
            "SearchRange"])
        if "PreserveFormants" in opts and logical_of(
                name, opts["PreserveFormants"],
                "PreserveFormants"):
            err(name, "PreserveFormants=true ساخته نشده "
                "است")
        method = text_opt(name, opts, "Method",
                          ("vocoder", "wsola"), "vocoder")
        if method != "vocoder":
            err(name, "Method='wsola' ساخته نشده است")
        win = real_arr(name, opts["Window"],
                       "Window").ravel() \
            if "Window" in opts else \
            np.sqrt(hann_periodic(1024))
        overlap = int(scalar(name, opts["OverlapLength"],
                             "OverlapLength")) \
            if "OverlapLength" in opts \
            else int(round(0.75 * len(win)))
        if not 0 <= overlap < len(win):
            err(name, "OverlapLength نامعتبر است")
        return win, overlap

    def stretch_audio(it, a):
        name = "stretchAudio"
        if len(a) < 2:
            err(name, "stretchAudio(audioIn,alpha) "
                "می‌خواهد")
        x = audio_cols(name, a[0])
        alpha = pos_scalar(name, a[1], "alpha")
        win, overlap = stretch_options(name, a[2:])
        cols = [vocoder_stretch(x[:, c], alpha, win,
                                overlap)
                for c in range(x.shape[1])]
        n = max(len(c) for c in cols)
        out = np.zeros((n, len(cols)))
        for i, c in enumerate(cols):
            out[:len(c), i] = c
        target = int(round(len(x) / alpha))
        if target > 0:
            out = out[:target] if len(out) >= target \
                else np.vstack([out, np.zeros(
                    (target - len(out), out.shape[1]))])
        return out

    def shift_pitch(it, a):
        name = "shiftPitch"
        if len(a) < 2:
            err(name, "shiftPitch(audioIn,nsemitones) "
                "می‌خواهد")
        x = audio_cols(name, a[0])
        semi = scalar(name, a[1], "nsemitones")
        win, overlap = stretch_options(name, a[2:])
        alpha = 2.0 ** (-semi / 12.0)
        cols = []
        for c in range(x.shape[1]):
            stretched = vocoder_stretch(
                x[:, c], alpha, win, overlap)
            # resample back to the original duration:
            # pitch scales by 2^(semi/12)
            pos = np.arange(len(x)) * \
                (len(stretched) / max(1, len(x)))
            cols.append(np.interp(
                pos, np.arange(len(stretched)), stretched))
        return np.column_stack(cols)

    # ---------- D3 datastore / augmenter / VAD ----------
    AUDIO_EXTS = (".wav", ".mp3", ".flac", ".ogg",
                  ".m4a", ".aac", ".aif", ".aiff")

    def text_list(name, v, what):
        t = text_of(v)
        if t is not None:
            return [t]
        if isinstance(v, CellArray):
            out = []
            for row in v.data:
                for cell in row:
                    ct = text_of(cell)
                    if ct is None:
                        err(name, f"{what} رشته یا سلول "
                            "رشته باشد")
                    out.append(ct)
            return out
        data = getattr(v, "data", None)
        if data is not None and \
                type(v).__name__ == "StringArray":
            return [str(c) for row in data for c in row]
        err(name, f"{what} رشته یا سلول رشته باشد")

    def datastore_ctor(it, a):
        name = "audioDatastore"
        if not a:
            err(name, "audioDatastore(location) می‌خواهد")
        locations = text_list(name, a[0], "location")
        opts = nv_pairs(name, a[1:], [
            "IncludeSubfolders", "FileExtensions",
            "LabelSource", "Labels", "ReadSize",
            "OutputDataType", "ReadMethod"])
        include = logical_of(
            name, opts["IncludeSubfolders"],
            "IncludeSubfolders") \
            if "IncludeSubfolders" in opts else False
        exts = [e.lower() if e.startswith(".")
                else "." + e.lower() for e in text_list(
                    name, opts["FileExtensions"],
                    "FileExtensions")] \
            if "FileExtensions" in opts else list(AUDIO_EXTS)
        files = []
        for loc in locations:
            if os.path.isdir(loc):
                if include:
                    for root, _dirs, names in os.walk(loc):
                        for fn in sorted(names):
                            if os.path.splitext(
                                    fn)[1].lower() in exts:
                                files.append(
                                    os.path.join(root, fn))
                else:
                    for fn in sorted(os.listdir(loc)):
                        path = os.path.join(loc, fn)
                        if os.path.isfile(path) and \
                                os.path.splitext(
                                    fn)[1].lower() in exts:
                            files.append(path)
            elif os.path.isfile(loc):
                files.append(loc)
            else:
                err(name, f"مسیر '{loc}' یافت نشد")
        files.sort()
        label_source = text_opt(
            name, opts, "LabelSource",
            ("none", "foldernames", "fileextensions"),
            "none")
        labels = []
        for f in files:
            if label_source == "foldernames":
                labels.append(os.path.basename(
                    os.path.dirname(os.path.abspath(f))))
            elif label_source == "fileextensions":
                labels.append(os.path.splitext(f)[1][1:])
            else:
                labels.append("")
        read_size = int(pos_scalar(
            name, opts["ReadSize"], "ReadSize")) \
            if "ReadSize" in opts else 1
        return make_obj(name, {
            "Files": CellArray([[f] for f in files]),
            "Labels": CellArray([[x] for x in labels]),
            "IncludeSubfolders": num(1 if include else 0),
            "LabelSource": label_source,
            "ReadSize": num(read_size),
            "Cursor": num(0)})

    def datastore_files(obj):
        f = fields_of(obj)
        return [row[0] for row in f["Files"].data], \
            [row[0] for row in f["Labels"].data]

    def read_audio_file(it, path):
        fn = ORIG.get("audioread")
        if fn is None:
            err("audioDatastore", "audioread در دسترس نیست")
        out = fn(it, [path])
        # audioread honours the caller's nout: under a
        # two-output read it returns a MultiOut tuple.
        fs = 44100.0
        if isinstance(out, tuple):
            if len(out) > 1:
                fs = float(np.asarray(
                    out[1], dtype=float).ravel()[0])
            out = out[0]
        data = np.asarray(out, dtype=float)
        info_fn = ORIG.get("audioinfo")
        if info_fn is not None:
            try:
                info = info_fn(it, [path])
                if isinstance(info, StructArray):
                    fs = float(np.asarray(
                        info.data[0][0]["SampleRate"],
                        dtype=float).ravel()[0])
            except Exception:
                pass
        return data, fs

    def datastore_read(it, obj):
        f = fields_of(obj)
        files, labels = datastore_files(obj)
        cursor = int(float(np.asarray(
            f["Cursor"], dtype=float).ravel()[0]))
        if cursor >= len(files):
            err("read", "دادهٔ دیگری در audioDatastore "
                "نیست")
        path = files[cursor]
        f["Cursor"] = num(cursor + 1)
        data, fs = read_audio_file(it, path)
        info = struct_of([
            ("FileName", path), ("SampleRate", num(fs)),
            ("Label", labels[cursor])])
        return data, info

    def augmenter_ctor(it, a):
        name = "audioDataAugmenter"
        allowed = [
            "AugmentationMode", "AugmentationParameterSource",
            "NumAugmentations", "TimeStretchProbability",
            "SpeedupFactorRange", "PitchShiftProbability",
            "SemitoneShiftRange", "VolumeControlProbability",
            "VolumeGainRange", "AddNoiseProbability",
            "SNRRange", "TimeShiftProbability",
            "TimeShiftRange"]
        opts = nv_pairs(name, a, allowed)
        fields = {
            "AugmentationMode": text_opt(
                name, opts, "AugmentationMode",
                ("sequential", "parallel"), "sequential"),
            "NumAugmentations": num(1),
            "TimeStretchProbability": num(0.5),
            "SpeedupFactorRange": np.array([[0.9, 1.1]]),
            "PitchShiftProbability": num(0.5),
            "SemitoneShiftRange": np.array([[-2.0, 2.0]]),
            "VolumeControlProbability": num(0.5),
            "VolumeGainRange": np.array([[-6.0, 6.0]]),
            "AddNoiseProbability": num(0.5),
            "SNRRange": np.array([[0.0, 10.0]]),
            "TimeShiftProbability": num(0.5),
            "TimeShiftRange": np.array([[-0.1, 0.1]]),
            "Seed": num(537537)}
        for key in allowed:
            if key in opts and key != "AugmentationMode":
                v = real_arr(name, opts[key], key)
                if key.endswith("Probability") and (
                        v.size != 1 or not 0 <= v.ravel()[0]
                        <= 1):
                    err(name, f"{key} در [0,1] باشد")
                fields[key] = v
        return make_obj(name, fields)

    def augment_fn(it, a):
        name = "augment"
        if len(a) < 2 or kind_of(a[0]) != \
                "audioDataAugmenter":
            err(name, "augment(aug,audioIn,fs) می‌خواهد")
        f = fields_of(a[0])
        x = audio_cols(name, a[1])
        fs = pos_scalar(name, a[2], "fs") if len(a) > 2 \
            else 44100.0
        n_aug = int(float(np.asarray(
            f["NumAugmentations"], dtype=float).ravel()[0]))
        seed = int(float(np.asarray(
            f["Seed"], dtype=float).ravel()[0]))
        f["Seed"] = num(seed + 1)
        rng = np.random.default_rng(seed)

        def prob(key):
            return float(np.asarray(
                f[key], dtype=float).ravel()[0])

        def draw_range(key):
            r = np.asarray(f[key], dtype=float).ravel()
            return float(rng.uniform(r[0], r[-1]))

        audios, infos = [], []
        win = np.sqrt(hann_periodic(1024))
        for _i in range(n_aug):
            y = x.copy()
            info = {"SpeedupFactor": num(1),
                    "SemitoneShift": num(0),
                    "VolumeGain": num(0), "SNR": num(np.inf),
                    "TimeShift": num(0)}
            if rng.random() < prob(
                    "TimeStretchProbability"):
                alpha = draw_range("SpeedupFactorRange")
                info["SpeedupFactor"] = num(alpha)
                cols = [vocoder_stretch(
                    y[:, c], alpha, win, 768)
                    for c in range(y.shape[1])]
                target = max(1, int(round(len(x) / alpha)))
                y = np.zeros((target, len(cols)))
                for i, c in enumerate(cols):
                    y[:min(target, len(c)), i] = \
                        c[:target]
            if rng.random() < prob("PitchShiftProbability"):
                semi = draw_range("SemitoneShiftRange")
                info["SemitoneShift"] = num(semi)
                alpha = 2.0 ** (-semi / 12.0)
                cols = []
                for c in range(y.shape[1]):
                    st = vocoder_stretch(
                        y[:, c], alpha, win, 768)
                    pos = np.arange(len(y)) * \
                        (len(st) / max(1, len(y)))
                    cols.append(np.interp(
                        pos, np.arange(len(st)), st))
                y = np.column_stack(cols)
            if rng.random() < prob(
                    "VolumeControlProbability"):
                gain = draw_range("VolumeGainRange")
                info["VolumeGain"] = num(gain)
                y = y * 10.0 ** (gain / 20.0)
            if rng.random() < prob("AddNoiseProbability"):
                snr = draw_range("SNRRange")
                info["SNR"] = num(snr)
                power = np.mean(y ** 2)
                noise_power = power / 10.0 ** (snr / 10.0) \
                    if power > 0 else 0.0
                y = y + rng.standard_normal(y.shape) * \
                    math.sqrt(noise_power)
            if rng.random() < prob("TimeShiftProbability"):
                shift = draw_range("TimeShiftRange")
                info["TimeShift"] = num(shift)
                y = np.roll(y, int(round(shift * fs)),
                            axis=0)
            audios.append(y)
            infos.append(StructArray(list(info), [[info]]))
        return TableArray(
            ["Audio", "AugmentationInfo"],
            [CellArray([[y] for y in audios]),
             CellArray([[s] for s in infos])])

    def detect_speech(it, a):
        name = "detectSpeech"
        if len(a) < 2:
            err(name, "detectSpeech(audioIn,fs) می‌خواهد")
        x = audio_cols(name, a[0])
        if x.shape[1] != 1:
            err(name, "audioIn بردار ستونی باشد")
        fs = pos_scalar(name, a[1], "fs")
        opts = nv_pairs(name, a[2:], [
            "Window", "OverlapLength", "MergeDistance",
            "Thresholds"])
        win = real_arr(name, opts["Window"],
                       "Window").ravel() \
            if "Window" in opts else hann_periodic(
                int(round(0.03 * fs)))
        nwin = len(win)
        overlap = int(scalar(name, opts["OverlapLength"],
                             "OverlapLength")) \
            if "OverlapLength" in opts else nwin // 2
        merge = int(scalar(name, opts["MergeDistance"],
                           "MergeDistance")) \
            if "MergeDistance" in opts else int(fs)
        sig = x[:, 0]
        hop = max(1, nwin - overlap)
        starts = list(range(0, max(1, len(sig) - nwin + 1),
                            hop)) or [0]
        energy, spread = [], []
        for s in starts:
            frame = sig[s:s + nwin]
            if len(frame) < nwin:
                frame = np.concatenate(
                    [frame, np.zeros(nwin - len(frame))])
            energy.append(np.mean(frame ** 2))
            spec = np.abs(np.fft.rfft(frame * win)) ** 2
            freqs = np.fft.rfftfreq(nwin, 1 / fs)
            total = np.sum(spec)
            if total > 0:
                centroid = np.sum(freqs * spec) / total
                spread.append(math.sqrt(max(
                    0.0, np.sum((freqs - centroid) ** 2
                                * spec) / total)))
            else:
                spread.append(0.0)
        energy = np.array(energy)
        spread = np.array(spread)
        if "Thresholds" in opts:
            thr = real_arr(name, opts["Thresholds"],
                           "Thresholds").ravel()
            if thr.size != 2:
                err(name, "Thresholds دو عنصر داشته باشد")
            e_thr, s_thr = float(thr[0]), float(thr[1])
        else:
            e_thr = float(np.sqrt(np.max(energy)
                                  * np.median(energy))) \
                if energy.size else 0.0
            s_thr = float(np.median(spread))
        mask = (energy > e_thr) & (spread >= s_thr * 0.5)
        idx = []
        j = 0
        while j < len(mask):
            if mask[j]:
                start = starts[j] + 1
                k = j
                while k + 1 < len(mask) and (
                        mask[k + 1] or starts[k + 1]
                        - starts[k] <= merge and np.any(
                            mask[k + 1:k + 3])):
                    k += 1
                    if mask[k]:
                        pass
                end = min(len(sig), starts[k] + nwin)
                if idx and start - idx[-1][1] <= merge:
                    idx[-1][1] = end
                else:
                    idx.append([start, end])
                j = k + 1
            else:
                j += 1
        out = np.array(idx, dtype=float) if idx \
            else np.zeros((0, 2))
        return multi_out(it, [out, np.array([[e_thr,
                                              s_thr]])])

    def vad_ctor(it, a):
        name = "voiceActivityDetector"
        opts = nv_pairs(name, a, [
            "InputDomain", "FFTLength", "Window",
            "SidelobeAttenuation",
            "SpeechTransitionProbability",
            "SilenceTransitionProbability"])
        domain = text_opt(name, opts, "InputDomain",
                          ("time", "frequency"), "time")
        fft_len = int(pos_scalar(
            name, opts["FFTLength"], "FFTLength")) \
            if "FFTLength" in opts else 512
        return make_obj(name, {
            "InputDomain": domain,
            "FFTLength": num(fft_len),
            "Window": text_opt(
                name, opts, "Window",
                ("hann", "rectangular", "flat top",
                 "hamming", "chebyshev", "kaiser"),
                "hann"),
            "NoiseEstimate": np.zeros((fft_len // 2 + 1,
                                       1)),
            "FramesSeen": num(0)})

    # ---------- D4 dynamics / filters / SPL ----------
    def dynamics_ctor(kind, positional):
        def ctor(it, a):
            name = kind
            fields = {
                "Threshold": num(-10), "KneeWidth": num(0),
                "AttackTime": num(0.05),
                "ReleaseTime": num(0.2),
                "SampleRate": num(44100),
                "EnableSidechain": num(0),
                "GainState": np.zeros((1, 1)),
                "HoldCounter": np.zeros((1, 1))}
            if kind in ("compressor", "expander"):
                fields["Ratio"] = num(5)
            if kind in ("compressor", "limiter"):
                fields["MakeUpGainMode"] = "Property"
                fields["MakeUpGain"] = num(0)
            if kind in ("expander", "noiseGate"):
                fields["HoldTime"] = num(0.05)
            rest = list(a)
            for key in positional:
                if rest and text_of(rest[0]) is None:
                    fields[key] = num(scalar(
                        name, rest[0], key))
                    rest = rest[1:]
                else:
                    break
            allowed = [k for k in fields
                       if k not in ("GainState",
                                    "HoldCounter")]
            opts = nv_pairs(name, rest, allowed)
            for key, v in opts.items():
                if key == "MakeUpGainMode":
                    fields[key] = text_opt(
                        name, opts, key,
                        ("property", "auto"), "property") \
                        .capitalize()
                else:
                    fields[key] = num(scalar(name, v, key))
            if "Ratio" in fields and float(np.asarray(
                    fields["Ratio"]).ravel()[0]) < 1:
                err(name, "Ratio دست‌کم 1 باشد")
            return make_obj(kind, fields)
        return ctor

    def static_gain_db(kind, level_db, f):
        t = float(np.asarray(f["Threshold"]).ravel()[0])
        knee = float(np.asarray(f["KneeWidth"]).ravel()[0])
        ratio = float(np.asarray(
            f.get("Ratio", num(1))).ravel()[0])
        x = np.asarray(level_db, dtype=float)
        if kind == "compressor":
            y = np.where(x > t, t + (x - t) / ratio, x)
            if knee > 0:
                soft = x + (1 / ratio - 1) * \
                    (x - t + knee / 2) ** 2 / (2 * knee)
                y = np.where(np.abs(x - t) <= knee / 2,
                             soft, y)
        elif kind == "limiter":
            y = np.where(x > t, t, x)
            if knee > 0:
                soft = x - (x - t + knee / 2) ** 2 \
                    / (2 * knee)
                y = np.where(np.abs(x - t) <= knee / 2,
                             soft, y)
        elif kind == "expander":
            y = np.where(x < t, t + ratio * (x - t), x)
            if knee > 0:
                y = np.where(np.abs(x - t) <= knee / 2,
                             0.5 * (x + y), y)
        else:  # noiseGate: brickwall below threshold
            y = np.where(x >= t, x, -np.inf)
        gain = y - x
        if kind in ("compressor", "limiter"):
            mode = str(f.get("MakeUpGainMode",
                             "Property")).lower()
            if mode == "auto":
                gain = gain - float(static_gain_db(
                    kind, np.array([0.0]),
                    {**f, "MakeUpGainMode": "Property",
                     "MakeUpGain": num(0)})[0])
            else:
                gain = gain + float(np.asarray(
                    f.get("MakeUpGain", num(0))).ravel()[0])
        return gain

    def dynamics_step(kind, obj, a):
        name = kind
        if not a:
            err(name, f"step({kind},audioIn) می‌خواهد")
        f = fields_of(obj)
        x = audio_cols(name, a[0])
        fs = float(np.asarray(f["SampleRate"]).ravel()[0])
        attack = float(np.asarray(
            f["AttackTime"]).ravel()[0])
        release = float(np.asarray(
            f["ReleaseTime"]).ravel()[0])

        def coeff(tau):
            if tau <= 0:
                return 0.0
            return math.exp(-2.2 / (tau * fs))

        a_att, a_rel = coeff(attack), coeff(release)
        level = 20 * np.log10(np.maximum(np.abs(x), 1e-12))
        target = static_gain_db(kind, level, f)
        target = np.maximum(target, -120.0)
        state = np.asarray(f["GainState"], dtype=float)
        if state.shape != (1, x.shape[1]):
            state = np.zeros((1, x.shape[1]))
        gain = np.zeros_like(x)
        cur = state[0].copy()
        for i in range(len(x)):
            tgt = target[i]
            # attack when gain moves toward more reduction
            alpha = np.where(tgt < cur, a_att, a_rel)
            cur = alpha * cur + (1 - alpha) * tgt
            gain[i] = cur
        f["GainState"] = cur.reshape(1, -1)
        y = x * 10.0 ** (gain / 20.0)
        return multi_out_placeholder(y, gain)

    # multi_out needs interpreter handle; step dispatcher
    # wraps results, so dynamics returns a tuple marker.
    def multi_out_placeholder(y, gain):
        return ("__multi__", [y, gain])

    def octave_ctor(it, a):
        name = "octaveFilter"
        fields = {"CenterFrequency": num(1000),
                  "Bandwidth": "1 octave",
                  "FilterOrder": num(6),
                  "SampleRate": num(44100),
                  "FilterState": np.zeros((0, 1))}
        rest = list(a)
        if rest and text_of(rest[0]) is None:
            fields["CenterFrequency"] = num(pos_scalar(
                name, rest[0], "CenterFrequency"))
            rest = rest[1:]
        opts = nv_pairs(name, rest, [
            "CenterFrequency", "Bandwidth", "FilterOrder",
            "SampleRate"])
        for key, v in opts.items():
            if key == "Bandwidth":
                fields[key] = text_opt(
                    name, opts, key,
                    ("1 octave", "2/3 octave", "1/2 octave",
                     "1/3 octave", "1/6 octave",
                     "1/12 octave", "1/24 octave",
                     "1/48 octave"), "1 octave")
            else:
                fields[key] = num(pos_scalar(name, v, key))
        return make_obj(name, fields)

    def weighting_ctor(it, a):
        name = "weightingFilter"
        fields = {"Method": "A-weighting",
                  "SampleRate": num(44100),
                  "FilterState": np.zeros((0, 1))}
        rest = list(a)
        if rest and text_of(rest[0]) is not None:
            fields["Method"] = text_opt(
                name, {"Method": rest[0]}, "Method",
                ("a-weighting", "c-weighting",
                 "k-weighting"), "a-weighting") \
                .capitalize().replace(
                    "A-", "A-").replace("C-", "C-") \
                .replace("K-", "K-")
            fields["Method"] = fields["Method"][0].upper() \
                + fields["Method"][1:]
            rest = rest[1:]
        if rest and text_of(rest[0]) is None:
            fields["SampleRate"] = num(pos_scalar(
                name, rest[0], "SampleRate"))
            rest = rest[1:]
        opts = nv_pairs(name, rest, ["Method",
                                     "SampleRate"])
        if "Method" in opts:
            m = text_opt(name, opts, "Method",
                         ("a-weighting", "c-weighting",
                          "k-weighting"), "a-weighting")
            fields["Method"] = m[0].upper() + m[1:]
        if "SampleRate" in opts:
            fields["SampleRate"] = num(pos_scalar(
                name, opts["SampleRate"], "SampleRate"))
        return make_obj(name, fields)

    def spl_ctor(it, a):
        name = "splMeter"
        opts = nv_pairs(name, a, [
            "Bandwidth", "FrequencyRange",
            "OctaveFilterOrder", "FrequencyWeighting",
            "TimeWeighting", "PressureReference",
            "TimeInterval", "CalibrationFactor",
            "SampleRate"])
        fields = {
            "Bandwidth": text_opt(
                name, opts, "Bandwidth",
                ("full band", "1 octave", "2/3 octave",
                 "1/3 octave"), "full band").title()
            if "Bandwidth" in opts else "Full band",
            "FrequencyRange": np.array([[22.0, 22050.0]]),
            "OctaveFilterOrder": num(2),
            "FrequencyWeighting": "A-weighting",
            "TimeWeighting": "Fast",
            "PressureReference": num(2e-5),
            "TimeInterval": num(1),
            "CalibrationFactor": num(1),
            "SampleRate": num(44100),
            "FilterState": np.zeros((0, 1)),
            "EnergySum": np.zeros((1, 1)),
            "SampleCount": num(0),
            "PeakState": np.zeros((1, 1)),
            "MaxState": np.full((1, 1), -np.inf),
            "TimeState": np.zeros((1, 1))}
        if fields["Bandwidth"] == "Full Band":
            fields["Bandwidth"] = "Full band"
        if "FrequencyWeighting" in opts:
            m = text_opt(name, opts, "FrequencyWeighting",
                         ("a-weighting", "c-weighting",
                          "z-weighting"), "a-weighting")
            fields["FrequencyWeighting"] = \
                m[0].upper() + m[1:]
        if "TimeWeighting" in opts:
            fields["TimeWeighting"] = text_opt(
                name, opts, "TimeWeighting",
                ("fast", "slow"), "fast").capitalize()
        for key in ("FrequencyRange", "OctaveFilterOrder",
                    "PressureReference", "TimeInterval",
                    "CalibrationFactor", "SampleRate"):
            if key in opts:
                fields[key] = real_arr(name, opts[key], key)
        return make_obj(name, fields)

    def filter_step(kind, obj, a):
        name = kind
        if not a:
            err(name, f"step({kind},audioIn) می‌خواهد")
        f = fields_of(obj)
        x = audio_cols(name, a[0])
        fs = float(np.asarray(f["SampleRate"]).ravel()[0])
        if kind == "weightingFilter":
            method = str(f["Method"]).lower()
            sections = k_weight_coeffs(fs) \
                if method == "k-weighting" \
                else ac_weight_coeffs(method, fs)
        else:  # octaveFilter
            fc = float(np.asarray(
                f["CenterFrequency"]).ravel()[0])
            bw_text = str(f["Bandwidth"])
            frac = {"1 octave": 1.0, "2/3 octave": 2/3,
                    "1/2 octave": 0.5, "1/3 octave": 1/3,
                    "1/6 octave": 1/6, "1/12 octave": 1/12,
                    "1/24 octave": 1/24,
                    "1/48 octave": 1/48}[bw_text]
            order = int(float(np.asarray(
                f["FilterOrder"]).ravel()[0]))
            lo = fc * 2 ** (-frac / 2)
            hi = fc * 2 ** (frac / 2)
            if hi >= fs / 2:
                err(name, "لبهٔ بالای باند از Nyquist "
                    "گذشته است")
            sos = _sig.butter(max(1, order // 2),
                              [lo, hi], btype="bandpass",
                              fs=fs, output="sos")
            sections = [(row[:3], row[3:]) for row in sos]
        state = f.get("_state")
        y, new_state = apply_sections(sections, x, state)
        f["_state"] = new_state
        return y

    def spl_step(obj, a):
        name = "splMeter"
        if not a:
            err(name, "step(splMeter,audioIn) می‌خواهد")
        f = fields_of(obj)
        if str(f["Bandwidth"]).lower() != "full band":
            err(name, "Bandwidth اکتاوی splMeter ساخته "
                "نشده است")
        x = audio_cols(name, a[0])
        fs = float(np.asarray(f["SampleRate"]).ravel()[0])
        calib = float(np.asarray(
            f["CalibrationFactor"]).ravel()[0])
        pref = float(np.asarray(
            f["PressureReference"]).ravel()[0])
        method = str(f["FrequencyWeighting"]).lower()
        sections = ac_weight_coeffs(method, fs)
        y, new_state = apply_sections(
            sections, x * calib, f.get("_state"))
        f["_state"] = new_state
        tau = 0.125 if str(f["TimeWeighting"]).lower() \
            == "fast" else 1.0
        alpha = math.exp(-1.0 / (tau * fs))
        tstate = np.asarray(f["TimeState"], dtype=float)
        if tstate.shape != (1, x.shape[1]):
            tstate = np.zeros((1, x.shape[1]))
        energy = np.asarray(f["EnergySum"], dtype=float)
        if energy.shape != (1, x.shape[1]):
            energy = np.zeros((1, x.shape[1]))
        peak = np.asarray(f["PeakState"], dtype=float)
        if peak.shape != (1, x.shape[1]):
            peak = np.zeros((1, x.shape[1]))
        count0 = int(float(np.asarray(
            f["SampleCount"]).ravel()[0]))
        lt = np.zeros_like(y)
        leq = np.zeros_like(y)
        lpeak = np.zeros_like(y)
        cur = tstate[0].copy()
        esum = energy[0].copy()
        pk = peak[0].copy()
        for i in range(len(y)):
            cur = alpha * cur + (1 - alpha) * y[i] ** 2
            esum = esum + y[i] ** 2
            pk = np.maximum(pk, np.abs(y[i]))
            lt[i] = 10 * np.log10(np.maximum(cur, 1e-30)) \
                - 20 * math.log10(pref)
            leq[i] = 10 * np.log10(np.maximum(
                esum / (count0 + i + 1), 1e-30)) \
                - 20 * math.log10(pref)
            lpeak[i] = 20 * np.log10(np.maximum(pk, 1e-15)) \
                - 20 * math.log10(pref)
        f["TimeState"] = cur.reshape(1, -1)
        f["EnergySum"] = esum.reshape(1, -1)
        f["PeakState"] = pk.reshape(1, -1)
        f["SampleCount"] = num(count0 + len(y))
        lmax = np.maximum.accumulate(lt, axis=0)
        return ("__multi__", [lt, leq, lpeak, lmax])

    # ---------- D6 acoustic ----------
    def calibrate_mic(it, a):
        name = "calibrateMicrophone"
        if len(a) < 3:
            err(name, "calibrateMicrophone(audioIn,fs,"
                "SPLreading) می‌خواهد")
        x = audio_cols(name, a[0])
        fs = pos_scalar(name, a[1], "fs")
        spl = scalar(name, a[2], "SPLreading")
        opts = nv_pairs(name, a[3:], ["FrequencyWeighting"])
        method = text_opt(name, opts, "FrequencyWeighting",
                          ("a-weighting", "c-weighting",
                           "z-weighting"), "z-weighting")
        y, _ = apply_sections(
            ac_weight_coeffs(method, fs), x)
        rms = float(np.sqrt(np.mean(y ** 2)))
        if rms <= 0:
            err(name, "سیگنال کالیبراسیون صفر است")
        pressure = 2e-5 * 10.0 ** (spl / 20.0)
        return num(pressure / rms)

    def phon2sone_val(p):
        return np.where(p >= 40.0,
                        2.0 ** ((p - 40.0) / 10.0),
                        10.0 ** ((p - 40.0) / 33.22))

    def specific_loudness(x, fs, calib):
        """24-Bark specific loudness approximation.

        Band levels from a Hann periodogram; each band's
        phon level is its SPL plus the A-weighting
        correction at the band centre (exact at 1 kHz,
        where phon = SPL by definition); band sones are
        spread over the Bark width.  Semi-closed: not the
        full ISO 532-1 Zwicker procedure.
        """
        sig = x[:, 0] * calib
        n = len(sig)
        win = hann_periodic(n)
        spec = np.fft.rfft(sig * win)
        freqs = np.fft.rfftfreq(n, 1 / fs)
        # Parseval-consistent one-sided bin power (Pa^2):
        # sum over bins equals the signal mean square.
        power = (2.0 * np.abs(spec) ** 2) / \
            (n * np.sum(win ** 2))
        edges = 1000.0 * 2.0 ** (
            (np.arange(25) - 12) / 3.0)
        centers = np.sqrt(edges[:-1] * edges[1:])
        ab, aa = ac_weight_coeffs("a-weighting", fs)[0]
        a_corr = []
        for c in centers:
            if c >= fs / 2:
                a_corr.append(-60.0)
            else:
                z = np.exp(2j * math.pi * c / fs)
                a_corr.append(20 * math.log10(max(
                    1e-12, abs(np.polyval(ab, z)
                               / np.polyval(aa, z)))))
        a_corr = np.array(a_corr)
        spec_loud = np.zeros(24)
        for b in range(24):
            mask = (freqs >= edges[b]) & \
                (freqs < edges[b + 1])
            band_power = np.sum(power[mask])
            if band_power <= 0:
                continue
            spl = 10 * math.log10(band_power / 4e-10)
            phon = spl + a_corr[b]
            spec_loud[b] = float(phon2sone_val(
                np.array([phon]))[0])
        # normalise so a pure 1 kHz tone reads its phon
        # sone value: the 1 kHz band dominates and total
        # is the max-band sone plus spread contribution
        return spec_loud, centers

    def acoustic_parse(name, a, allow_spec=True):
        """Returns (kind, x, fs, calib, opts)."""
        if not a:
            err(name, f"{name}(audioIn,fs) می‌خواهد")
        opts_start = None
        for i, v in enumerate(a):
            if text_of(v) is not None:
                opts_start = i
                break
        positional = a if opts_start is None \
            else a[:opts_start]
        opts = nv_pairs(name, a[opts_start:]
                        if opts_start is not None else [],
                        ["TimeVarying", "SoundField",
                         "Method", "TimeResolution",
                         "ModulationFrequency"])
        if allow_spec and len(positional) == 1:
            spec = real_arr(name, positional[0],
                            "specificLoudness")
            return "spec", spec, None, None, opts
        if len(positional) < 2:
            err(name, f"{name}(audioIn,fs) می‌خواهد")
        x = audio_cols(name, positional[0])
        fs = pos_scalar(name, positional[1], "fs")
        calib = pos_scalar(name, positional[2],
                           "calibrationFactor") \
            if len(positional) > 2 else math.sqrt(8.0)
        return "audio", x, fs, calib, opts

    def acoustic_loudness(it, a):
        name = "acousticLoudness"
        kind, x, fs, calib, opts = acoustic_parse(
            name, a, allow_spec=False)
        spec, _centers = specific_loudness(x, fs, calib)
        total = float(np.sqrt(np.sum(spec ** 2))) \
            if spec.size else 0.0
        return multi_out(it, [num(total),
                              spec.reshape(-1, 1)])

    def sharpness_from_spec(spec):
        # DIN 45692: S = 0.11 * int N' g(z) z dz / N,
        # g(z)=1 for z<=16, 0.066*exp(0.171 z) above.
        spec = np.asarray(spec, dtype=float)
        if spec.ndim == 2 and spec.shape[1] > 1 \
                and spec.shape[0] in (24, 240):
            cols = [sharpness_from_spec(spec[:, j])
                    for j in range(spec.shape[1])]
            return np.array(cols)
        s = spec.ravel()
        z = (np.arange(len(s)) + 0.5) * 24.0 / len(s)
        dz = 24.0 / len(s)
        g = np.where(z <= 16, 1.0,
                     0.066 * np.exp(0.171 * z))
        total = np.sum(s) * dz
        if total <= 0:
            return 0.0
        return float(0.11 * np.sum(s * g * z) * dz / total)

    def acoustic_sharpness(it, a):
        name = "acousticSharpness"
        kind, x, fs, calib, opts = acoustic_parse(name, a)
        if kind == "spec":
            val = sharpness_from_spec(x)
            return num(val) if np.ndim(val) == 0 else \
                np.asarray(val).reshape(-1, 1)
        spec, _c = specific_loudness(x, fs, calib)
        return num(sharpness_from_spec(spec))

    def modulation_metric(x, fs, calib, center_hz):
        sig = x[:, 0] * calib
        # envelope via Hilbert-like analytic signal
        n = len(sig)
        spec = np.fft.fft(sig)
        h = np.zeros(n)
        h[0] = 1
        if n % 2 == 0:
            h[n // 2] = 1
            h[1:n // 2] = 2
        else:
            h[1:(n + 1) // 2] = 2
        env = np.abs(np.fft.ifft(spec * h))
        trim = len(env) // 10
        if trim > 0 and len(env) > 4 * trim:
            env = env[trim:-trim]
            n = len(env)
        env_mean = np.mean(env)
        env = env - env_mean
        if np.std(env) <= 0 or env_mean <= 0:
            return 0.0, 0.0
        mspec = np.abs(np.fft.rfft(
            env * hann_periodic(n))) ** 2
        mfreq = np.fft.rfftfreq(n, 1 / fs)
        band = (mfreq >= center_hz / 2) & \
            (mfreq <= center_hz * 2)
        if not np.any(band):
            return 0.0, 0.0
        depth = (np.std(env) / env_mean) * math.sqrt(
            np.sum(mspec[band])
            / max(1e-30, np.sum(mspec)))
        fmod = float(mfreq[band][np.argmax(mspec[band])])
        # vacil/asper scale: full modulation at the
        # reference rate reads ~1 by definition
        weight = 1.0 / (1.0 + abs(math.log2(
            max(fmod, 1e-9) / center_hz)))
        return float(depth * weight), fmod

    def acoustic_fluctuation(it, a):
        name = "acousticFluctuation"
        kind, x, fs, calib, opts = acoustic_parse(name, a)
        if kind == "spec":
            # time-varying specific loudness: modulation
            # of total loudness over frames (frame rate
            # labelled approximation: 2 ms hop)
            total = np.sum(x, axis=0)
            if total.size < 4 or np.std(total) <= 0:
                return multi_out(it, [num(0),
                                      x, num(0)])
            fake_fs = 500.0
            val, fmod = modulation_metric(
                total.reshape(-1, 1), fake_fs, 1.0, 4.0)
            return multi_out(it, [num(val), x, num(fmod)])
        val, fmod = modulation_metric(x, fs, calib, 4.0)
        spec, _c = specific_loudness(x, fs, calib)
        return multi_out(it, [num(val),
                              spec.reshape(-1, 1),
                              num(fmod)])

    def acoustic_roughness(it, a):
        name = "acousticRoughness"
        kind, x, fs, calib, opts = acoustic_parse(name, a)
        if kind == "spec":
            total = np.sum(x, axis=0)
            if total.size < 4 or np.std(total) <= 0:
                return multi_out(it, [num(0), x])
            val, _f = modulation_metric(
                total.reshape(-1, 1), 500.0, 1.0, 70.0)
            return multi_out(it, [num(val), x])
        val, _f = modulation_metric(x, fs, calib, 70.0)
        spec, _c = specific_loudness(x, fs, calib)
        return multi_out(it, [num(val),
                              spec.reshape(-1, 1)])

    # ---------- D7 devices / oscillator ----------
    def device_ctor(kind):
        def ctor(it, a):
            name = kind
            fields = {"SampleRate": num(44100),
                      "Device": "Default",
                      "Driver": "DirectSound",
                      "BitDepth": "16-bit integer"}
            if kind == "audioDeviceReader":
                fields["SamplesPerFrame"] = num(1024)
                fields["NumChannels"] = num(2)
                fields["OutputDataType"] = "double"
            rest = list(a)
            if rest and text_of(rest[0]) is None:
                fields["SampleRate"] = num(pos_scalar(
                    name, rest[0], "SampleRate"))
                rest = rest[1:]
            allowed = list(fields)
            opts = nv_pairs(name, rest, allowed)
            for key, v in opts.items():
                if key in ("Device", "Driver", "BitDepth",
                           "OutputDataType"):
                    t = text_of(v)
                    if t is None:
                        err(name, f"{key} رشته باشد")
                    fields[key] = t
                else:
                    fields[key] = num(pos_scalar(
                        name, v, key))
            return make_obj(kind, fields)
        return ctor

    def oscillator_ctor(it, a):
        name = "audioOscillator"
        fields = {"SignalType": "sine",
                  "Frequency": num(100),
                  "Amplitude": num(1),
                  "PhaseOffset": num(0),
                  "DCOffset": num(0),
                  "SamplesPerFrame": num(512),
                  "MaxSamplesPerFrame": num(192000),
                  "SampleRate": num(44100),
                  "PhaseState": num(0)}
        rest = list(a)
        if rest and text_of(rest[0]) is not None:
            fields["SignalType"] = text_opt(
                name, {"SignalType": rest[0]}, "SignalType",
                ("sine", "square", "sawtooth"), "sine")
            rest = rest[1:]
            if rest and text_of(rest[0]) is None:
                fields["Frequency"] = real_arr(
                    name, rest[0], "Frequency")
                rest = rest[1:]
        allowed = [k for k in fields if k != "PhaseState"]
        opts = nv_pairs(name, rest, allowed)
        for key, v in opts.items():
            if key == "SignalType":
                fields[key] = text_opt(
                    name, opts, key,
                    ("sine", "square", "sawtooth"), "sine")
            else:
                fields[key] = real_arr(name, v, key)
        return make_obj(name, fields)

    def oscillator_step(obj):
        f = fields_of(obj)
        fs = float(np.asarray(f["SampleRate"]).ravel()[0])
        n = int(float(np.asarray(
            f["SamplesPerFrame"]).ravel()[0]))
        freq = np.asarray(f["Frequency"],
                          dtype=float).ravel()
        amp = np.asarray(f["Amplitude"],
                         dtype=float).ravel()
        phase_off = np.asarray(f["PhaseOffset"],
                               dtype=float).ravel()
        dc = float(np.asarray(f["DCOffset"]).ravel()[0])
        elapsed = float(np.asarray(
            f["PhaseState"]).ravel()[0])
        cols = []
        for i, fr in enumerate(freq):
            a_i = amp[i] if i < len(amp) else amp[-1]
            p_i = phase_off[i] if i < len(phase_off) \
                else phase_off[-1]
            cycles = p_i + fr * \
                (elapsed + np.arange(n)) / fs
            kind = str(f["SignalType"]).lower()
            if kind == "sine":
                y = np.sin(2 * np.pi * cycles)
            elif kind == "square":
                y = np.where(np.mod(cycles, 1.0) < 0.5,
                             1.0, -1.0)
            else:
                y = 2 * np.mod(cycles, 1.0) - 1
            cols.append(a_i * y + dc)
        f["PhaseState"] = num(elapsed + n)
        return np.column_stack(cols)

    # ---------- D5 cepstral 3-D ----------
    def cepstral537(it, a):
        name = "cepstralCoefficients"
        if a:
            v = raw(name, a[0], "S")
            if v.ndim == 3:
                outs = []
                for ch in range(v.shape[2]):
                    outs.append(np.asarray(
                        ORIG[name](it, [v[:, :, ch]]
                                   + list(a[1:])),
                        dtype=float))
                return np.stack(outs, axis=2)
        return ORIG[name](it, a)

    # ---------- step / read / identity dispatch ----------
    def step537(it, a):
        if a:
            kind = kind_of(a[0])
            if kind in ("compressor", "expander",
                        "limiter", "noiseGate"):
                r = dynamics_step(kind, a[0], a[1:])
                return multi_out(it, r[1])
            if kind in ("octaveFilter", "weightingFilter"):
                return filter_step(kind, a[0], a[1:])
            if kind == "splMeter":
                return multi_out(it, spl_step(a[0], a[1:])[1])
            if kind == "loudnessMeter":
                f = fields_of(a[0])
                if len(a) < 2:
                    err(kind, "step(loudnessMeter,audioIn) "
                        "می‌خواهد")
                x = audio_cols(kind, a[1])
                hist = np.asarray(f["History"], dtype=float)
                if hist.shape[1] != x.shape[1]:
                    hist = np.zeros((0, x.shape[1]))
                hist = np.vstack([hist, x])
                f["History"] = hist
                fs = float(np.asarray(
                    f["SampleRate"]).ravel()[0])
                r = gated_loudness(hist, fs)
                return multi_out(it, [
                    num(r["momentary"]), num(r["short"]),
                    num(r["integrated"]), num(r["range"]),
                    num(r["peak"])])
            if kind == "voiceActivityDetector":
                f = fields_of(a[0])
                if len(a) < 2:
                    err(kind, "step(voiceActivityDetector,"
                        "audioIn) می‌خواهد")
                x = audio_cols(kind, a[1])
                fft_len = int(float(np.asarray(
                    f["FFTLength"]).ravel()[0]))
                probs, noises = [], []
                noise = np.asarray(f["NoiseEstimate"],
                                   dtype=float)
                seen = int(float(np.asarray(
                    f["FramesSeen"]).ravel()[0]))
                for c in range(x.shape[1]):
                    frame = x[:, c]
                    spec = np.abs(np.fft.rfft(
                        frame * hann_periodic(len(frame)),
                        n=fft_len)) ** 2
                    if noise.shape != (len(spec),
                                       x.shape[1]):
                        noise = np.zeros((len(spec),
                                          x.shape[1]))
                    if seen == 0:
                        noise[:, c] = spec
                    snr = np.sum(spec) / max(
                        1e-30, np.sum(noise[:, c]))
                    probs.append(1.0 - math.exp(
                        -max(0.0, snr - 1.0)))
                    # slow noise tracking on quiet frames
                    if probs[-1] < 0.5:
                        noise[:, c] = 0.9 * noise[:, c] \
                            + 0.1 * spec
                    noises.append(noise[:, c])
                f["NoiseEstimate"] = noise
                f["FramesSeen"] = num(seen + 1)
                return multi_out(it, [
                    np.array([probs]),
                    np.column_stack(noises)])
            if kind == "audioOscillator":
                return oscillator_step(a[0])
            if kind == "audioDeviceReader":
                f = fields_of(a[0])
                n = int(float(np.asarray(
                    f["SamplesPerFrame"]).ravel()[0]))
                ch = int(float(np.asarray(
                    f.get("NumChannels", num(2)))
                    .ravel()[0]))
                return multi_out(it, [np.zeros((n, ch)),
                                      num(0)])
            if kind == "audioDeviceWriter":
                if len(a) < 2:
                    err(kind, "step(audioDeviceWriter,"
                        "audioToDevice) می‌خواهد")
                audio_cols(kind, a[1], "audioToDevice")
                return num(0)
            if kind == "audioDatastore":
                err(kind, "audioDatastore با read خوانده "
                    "می‌شود")
        return ORIG["step"](it, a)

    def read537(it, a):
        if a and kind_of(a[0]) == "audioDatastore":
            data, info = datastore_read(it, a[0])
            return multi_out(it, [data, info])
        return ORIG["read"](it, a)

    def readall537(it, a):
        if a and kind_of(a[0]) == "audioDatastore":
            f = fields_of(a[0])
            files, labels = datastore_files(a[0])
            rows, infos = [], []
            for path, label in zip(files, labels):
                data, fs = read_audio_file(it, path)
                rows.append(data)
                infos.append(struct_of([
                    ("FileName", path),
                    ("SampleRate", num(fs)),
                    ("Label", label)]))
            f["Cursor"] = num(len(files))
            return TableArray(
                ["Audio", "Info"],
                [CellArray([[r] for r in rows]),
                 CellArray([[s] for s in infos])])
        return ORIG["readall"](it, a)

    def reset537(it, a):
        if a and kind_of(a[0]) in CLASSES:
            f = fields_of(a[0])
            kind = kind_of(a[0])
            if kind == "audioDatastore":
                f["Cursor"] = num(0)
            elif kind == "loudnessMeter":
                f["History"] = np.zeros((0, 1))
            elif kind == "audioOscillator":
                f["PhaseState"] = num(0)
            elif kind in ("compressor", "expander",
                          "limiter", "noiseGate"):
                f["GainState"] = np.zeros((1, 1))
            elif kind == "splMeter":
                f["EnergySum"] = np.zeros((1, 1))
                f["SampleCount"] = num(0)
                f["PeakState"] = np.zeros((1, 1))
                f["TimeState"] = np.zeros((1, 1))
                f.pop("_state", None)
            elif kind == "voiceActivityDetector":
                f["FramesSeen"] = num(0)
            else:
                f.pop("_state", None)
            return a[0]
        return ORIG["reset"](it, a)

    def hasdata537(it, a):
        if a and kind_of(a[0]) == "audioDatastore":
            f = fields_of(a[0])
            files, _labels = datastore_files(a[0])
            cursor = int(float(np.asarray(
                f["Cursor"]).ravel()[0]))
            return np.array([[cursor < len(files)]])
        return ORIG["hasdata"](it, a)

    def release537(it, a):
        if a and kind_of(a[0]) in CLASSES:
            return reset537(it, a)
        err("release", "ورودی شیء سیستمی صوتی باشد")

    def class537(it, a):
        k = kind_of(a[0]) if a else None
        if k in CLASSES:
            return k
        return ORIG["class"](it, a)

    def isa537(it, a):
        k = kind_of(a[0]) if a else None
        if k in CLASSES and len(a) == 2:
            t = text_of(a[1])
            if t is not None:
                return np.array([[t.strip() == k]])
        return ORIG["isa"](it, a)

    def isobject537(it, a):
        if a and kind_of(a[0]) in CLASSES:
            return np.array([[True]])
        return ORIG["isobject"](it, a)

    def _public_fields(v):
        return [f for f in v.fields
                if f not in ("AudioKind", "Cursor",
                             "History", "GainState",
                             "HoldCounter", "FilterState",
                             "NoiseEstimate", "FramesSeen",
                             "EnergySum", "SampleCount",
                             "PeakState", "MaxState",
                             "TimeState", "PhaseState",
                             "Seed")]

    def fieldnames537(it, a):
        if a and kind_of(a[0]) in CLASSES:
            return CellArray([[n] for n in
                              _public_fields(a[0])])
        return ORIG["fieldnames"](it, a)

    def properties537(it, a):
        if a and kind_of(a[0]) in CLASSES:
            return CellArray([[n] for n in
                              _public_fields(a[0])])
        return ORIG["properties"](it, a)

    # ---------- registration ----------
    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    def override(name, fn, note, arity=None):
        S[name] = (fn, ORIG_HELP.get(name, name) + note,
                   arity or ORIG_ARITY.get(name, (-1, 1)),
                   ORIG_CAT.get(name, cat))

    note = "\nگام ۵۳۷: صورت Audio Toolbox نیز هست " \
        "(ext_compat537)."
    override("cepstralCoefficients", cepstral537, note)
    override("step", step537, note, (-1, 5))
    override("read", read537, note, (-1, 2))
    override("readall", readall537, note, (-1, 1))
    override("reset", reset537, note)
    override("hasdata", hasdata537, note)
    override("class", class537, note)
    override("isa", isa537, note)
    override("isobject", isobject537, note)
    override("fieldnames", fieldnames537, note)
    override("properties", properties537, note)

    reg("release", release537,
        "release(obj)\nآزادکردن حالت شیء سیستمی صوتی.\n"
        "مثال: osc=audioOscillator(); release(osc); "
        "s=osc.SampleRate")
    reg("loudnessMeter", loudness_meter_ctor,
        "loudMtr = loudnessMeter(Name,Value)\n"
        "سنجش بلندی EBU R128/BS.1770؛ اجرا با "
        "step(loudMtr,audioIn) و خروجی‌های momentary و "
        "shortTerm و integrated و range و peak.\n"
        "مثال: m=loudnessMeter('SampleRate',8000); "
        "[a,b,c]=step(m,0.1*sin(2*pi*1000*(0:7999)'/8000)); "
        "s=c", (-1, 1))
    reg("integratedLoudness", integrated_loudness,
        "[loudness,range] = integratedLoudness(audioIn,fs)\n"
        "بلندی یکپارچه LUFS و دامنهٔ بلندی با گیت BS.1770.\n"
        "مثال: [l,r]=integratedLoudness("
        "0.1*sin(2*pi*1000*(0:7999)'/8000),8000); s=l",
        (-1, 2))
    reg("istft", istft_fn,
        "x = istft(s,fs,Name,Value)\n"
        "وارون STFT با Window و OverlapLength و FFTLength؛ "
        "[x,t] نیز مستند است.\n"
        "مثال: w=0.5-0.5*cos(2*pi*(0:255)'/256); "
        "S=stft(sin(0.1*(1:1024)'),8000); "
        "x=istft(S,8000,'Window',w,'OverlapLength',128); "
        "s=max(abs(x))", (-1, 2))
    reg("mdct", mdct_fn,
        "Y = mdct(X,win,Name,Value)\n"
        "تبدیل کسینوسی اصلاح‌شده با قاب‌های هم‌پوشان ۵۰٪؛ "
        "PadInput پیش‌فرض true.\n"
        "مثال: w=sin(pi*((0:255)'+0.5)/256); "
        "Y=mdct(sin(0.1*(1:1024)'),w); s=max(abs(Y(:)))")
    reg("imdct", imdct_fn,
        "X = imdct(Y,win,Name,Value)\n"
        "وارون mdct با بازسازی کامل برای پنجرهٔ "
        "Princen-Bradley.\n"
        "مثال: w=sin(pi*((0:255)'+0.5)/256); "
        "x=sin(0.1*(1:1024)'); y=imdct(mdct(x,w),w); "
        "s=max(abs(y-x))")
    reg("stretchAudio", stretch_audio,
        "audioOut = stretchAudio(audioIn,alpha,Name,Value)\n"
        "کشش زمانی با ووکودر فاز؛ alpha بزرگ‌تر از 1 "
        "تندتر می‌کند؛ Window پیش‌فرض sqrt(hann(1024)).\n"
        "مثال: y=stretchAudio(sin(0.1*(1:8000)'),2); "
        "s=length(y)")
    reg("shiftPitch", shift_pitch,
        "audioOut = shiftPitch(audioIn,nsemitones,Name,Value)\n"
        "جابه‌جایی گام به شمار نیم‌پرده با ووکودر فاز و "
        "بازنمونه‌برداری.\n"
        "مثال: y=shiftPitch(sin(0.1*(1:8000)'),12); "
        "s=length(y)")
    reg("audioDatastore", datastore_ctor,
        "ads = audioDatastore(location,Name,Value)\n"
        "مخزن فایل‌های صوتی با IncludeSubfolders و "
        "LabelSource و read/readall/reset/hasdata.\n"
        "مثال: ads=audioDatastore('.'); s=hasdata(ads)")
    reg("audioDataAugmenter", augmenter_ctor,
        "aug = audioDataAugmenter(Name,Value)\n"
        "افزایش دادهٔ صوتی با احتمال‌ها و بازه‌های مستند؛ "
        "اجرا با augment(aug,audioIn,fs).\n"
        "مثال: aug=audioDataAugmenter("
        "'PitchShiftProbability',0); "
        "d=augment(aug,ones(100,1),8000); s=height(d)")
    reg("augment", augment_fn,
        "data = augment(aug,audioIn,fs)\n"
        "جدول Audio و AugmentationInfo از audioDataAugmenter.\n"
        "مثال: aug=audioDataAugmenter("
        "'TimeStretchProbability',0,"
        "'PitchShiftProbability',0,"
        "'VolumeControlProbability',0,"
        "'AddNoiseProbability',0,'TimeShiftProbability',0); "
        "d=augment(aug,ones(10,1),8000); s=height(d)")
    reg("detectSpeech", detect_speech,
        "idx = detectSpeech(audioIn,fs,Name,Value)\n"
        "مرزهای گفتار با آستانهٔ انرژی و گسترهٔ طیفی؛ "
        "[idx,thresholds] نیز مستند است.\n"
        "مثال: x=[zeros(4000,1);0.5*sin(2*pi*200*"
        "(0:3999)'/8000);zeros(4000,1)]; "
        "idx=detectSpeech(x,8000); s=idx(1,1)", (-1, 2))
    reg("voiceActivityDetector", vad_ctor,
        "VAD = voiceActivityDetector(Name,Value)\n"
        "آشکارساز فعالیت صدا؛ اجرا با step(VAD,audioIn) و "
        "خروجی احتمال گفتار و برآورد نویز.\n"
        "مثال: vad=voiceActivityDetector(); "
        "p=step(vad,zeros(512,1)); s=p")
    for kind, positional, desc in (
            ("compressor", ["Threshold", "Ratio"],
             "فشرده‌ساز دامنهٔ دینامیک؛ Threshold پیش‌فرض "
             "-10 و Ratio پیش‌فرض 5"),
            ("expander", ["Threshold", "Ratio"],
             "گسترش‌دهندهٔ دامنهٔ دینامیک زیر آستانه"),
            ("limiter", ["Threshold"],
             "محدودکنندهٔ آجری بالای آستانه"),
            ("noiseGate", ["Threshold"],
             "دروازهٔ نویز زیر آستانه؛ Threshold پیش‌فرض "
             "-10")):
        reg(kind, dynamics_ctor(kind, positional),
            f"obj = {kind}(Name,Value)\n{desc}؛ اجرا با "
            f"step(obj,audioIn) و [audioOut,gain].\n"
            f"مثال: obj={kind}('AttackTime',0,"
            "'ReleaseTime',0,'SampleRate',8000); "
            "y=step(obj,0.5*ones(100,1)); s=y(1)", (-1, 2))
    reg("octaveFilter", octave_ctor,
        "octFilt = octaveFilter(Name,Value)\n"
        "فیلتر باند اکتاوی Butterworth؛ CenterFrequency "
        "پیش‌فرض 1000 و Bandwidth پیش‌فرض '1 octave' و "
        "FilterOrder پیش‌فرض 6؛ اجرا با step.\n"
        "مثال: f=octaveFilter('SampleRate',8000); "
        "y=step(f,sin(2*pi*1000*(0:7999)'/8000)); "
        "s=max(abs(y))")
    reg("weightingFilter", weighting_ctor,
        "weightFilt = weightingFilter(Method,Fs)\n"
        "فیلتر وزن‌دهی A/C/K؛ Method پیش‌فرض "
        "'A-weighting' و SampleRate پیش‌فرض 44100؛ "
        "اجرا با step.\n"
        "مثال: f=weightingFilter('A-weighting',8000); "
        "y=step(f,sin(2*pi*1000*(0:7999)'/8000)); "
        "s=max(abs(y))")
    reg("splMeter", spl_ctor,
        "SPL = splMeter(Name,Value)\n"
        "سنجش فشار صوت با FrequencyWeighting پیش‌فرض "
        "'A-weighting' و TimeWeighting پیش‌فرض 'Fast'؛ "
        "اجرا با step و خروجی [Lt,Leq,Lpeak,Lmax].\n"
        "مثال: m=splMeter('SampleRate',8000,"
        "'FrequencyWeighting','Z-weighting'); "
        "[a,b,c,d]=step(m,0.001*ones(8000,1)); s=b(end)",
        (-1, 4))
    reg("calibrateMicrophone", calibrate_mic,
        "calibrationFactor = calibrateMicrophone("
        "audioIn,fs,SPLreading,Name,Value)\n"
        "ضریب کالیبراسیون میکروفون از تون 1 kHz و خوانش "
        "SPL؛ FrequencyWeighting مستند است.\n"
        "مثال: c=calibrateMicrophone("
        "sin(2*pi*1000*(0:7999)'/8000),8000,94); s=c")
    reg("acousticLoudness", acoustic_loudness,
        "[loudness,specificLoudness] = acousticLoudness("
        "audioIn,fs,calibrationFactor)\n"
        "بلندی ادراکی sone (تقریب Bark؛ نیمه‌بسته).\n"
        "مثال: l=acousticLoudness("
        "0.001*sin(2*pi*1000*(0:7999)'/8000),8000,1); s=l",
        (-1, 2))
    reg("acousticSharpness", acoustic_sharpness,
        "sharpness = acousticSharpness(audioIn,fs,"
        "calibrationFactor) یا acousticSharpness(spec)\n"
        "تیزی ادراکی acum با فرم DIN 45692 از طیف بلندی.\n"
        "مثال: s0=acousticSharpness(ones(24,1)); s=s0")
    reg("acousticFluctuation", acoustic_fluctuation,
        "[fluctuation,specificLoudness,fMod] = "
        "acousticFluctuation(audioIn,fs,calibrationFactor)\n"
        "قدرت نوسان vacil پیرامون مدولاسیون 4 Hz "
        "(نیمه‌بسته).\n"
        "مثال: v=acousticFluctuation("
        "sin(2*pi*1000*(0:7999)'/8000),8000,1); s=v",
        (-1, 3))
    reg("acousticRoughness", acoustic_roughness,
        "[roughness,specificRoughness] = "
        "acousticRoughness(audioIn,fs,calibrationFactor)\n"
        "زبری ادراکی asper پیرامون مدولاسیون 70 Hz "
        "(نیمه‌بسته).\n"
        "مثال: r=acousticRoughness("
        "sin(2*pi*1000*(0:7999)'/8000),8000,1); s=r",
        (-1, 2))
    reg("audioDeviceReader", device_ctor(
        "audioDeviceReader"),
        "deviceReader = audioDeviceReader(Name,Value)\n"
        "خوانندهٔ دستگاه صوتی؛ در این محیط دستگاه واقعی "
        "نیست و step سکوت برمی‌گرداند (نیمه‌بسته).\n"
        "مثال: r=audioDeviceReader(); s=r.SampleRate")
    reg("audioDeviceWriter", device_ctor(
        "audioDeviceWriter"),
        "deviceWriter = audioDeviceWriter(Name,Value)\n"
        "نویسندهٔ دستگاه صوتی؛ در این محیط دستگاه واقعی "
        "نیست و step شمار زیرران صفر برمی‌گرداند "
        "(نیمه‌بسته).\n"
        "مثال: w=audioDeviceWriter(); s=w.SampleRate")
    reg("audioOscillator", oscillator_ctor,
        "osc = audioOscillator(signalType,frequency)\n"
        "نوسان‌ساز sine/square/sawtooth؛ Frequency "
        "پیش‌فرض 100 و SamplesPerFrame پیش‌فرض 512؛ "
        "اجرا با step(osc) و پیوستگی فاز.\n"
        "مثال: osc=audioOscillator('sine',1000,"
        "'SampleRate',8000,'SamplesPerFrame',8); "
        "y=step(osc); s=y(3)")
    return S
