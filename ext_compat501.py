# -*- coding: utf-8 -*-
"""گام ۵۰۱ تراز — بستن کاستی‌های D1 تا D8 آرایهٔ فازی (فاز ۴۹۸).

سند: compat501-fa.md. هر حکم با مستندات رسمی MathWorks سنجیده شده
است؛ آن‌چه سند ندارد، با برچسب حدس در گزارش می‌ماند و این‌جا نیز
در یادداشت تابع گفته می‌شود. بارگذاری: ext_compat* پس از extهای
دیگر می‌آید، پس بازنویسی‌های این ماژول بر ext_fuzz498 می‌نشیند و
class/isa به نسخهٔ ext_compat497 واگذار می‌شود.
"""
import numpy as np


def register(H):
    np_ = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    name_value = H["name_value"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    StringArray = H["StringArray"]
    logical_scalar = H["logical_scalar"]
    import mr as _mr

    CAT = "رادار و آرایهٔ فازی"
    ORIG = {}
    ORIG_HELP = {}
    ORIG_ARITY = {}
    ORIG_CAT = {}
    for _t, _names in _mr._HELP_CATEGORIES:
        for _nm in _names:
            ORIG_CAT[_nm] = _t
    for _nm in ("steervec", "cbfweights", "mvdrweights",
                "lcmvweights", "sensorcov", "musicdoa",
                "espritdoa", "rootmusicdoa", "phasedelay",
                "class", "isa", "plot", "title", "xlabel",
                "ylabel"):
        if _nm in _mr.BUILTINS:
            ORIG[_nm] = _mr.BUILTINS[_nm]
            ORIG_HELP[_nm] = _mr.BUILTIN_HELP.get(_nm, _nm)
            ORIG_ARITY[_nm] = _mr.BUILTIN_ARITY.get(_nm, (-1, 1))

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def nout(it):
        return it._nout_stack[-1] if it._nout_stack else 1

    def num(x):
        return np.array([[float(x)]])

    def mat(name, v, what="ورودی"):
        if text_of(v) is not None or isinstance(
                v, (CellArray, StructArray, StringArray)):
            err(name, f"{what} ماتریس عددی است")
        try:
            a = np.asarray(as_array(v))
        except Exception:
            err(name, f"{what} ماتریس عددی است")
        if a.dtype == object:
            err(name, f"{what} ماتریس عددی است")
        a = a.astype(complex) if np.iscomplexobj(a) \
            else a.astype(float)
        if a.ndim == 0:
            a = a.reshape(1, 1)
        if a.ndim != 2:
            err(name, f"{what} ماتریس عددی است")
        return a

    def scalar(name, v, what):
        a = mat(name, v, what)
        if a.size != 1 or (np.iscomplexobj(a) and a.imag.any()):
            err(name, f"{what} اسکالر حقیقی است")
        return float(np.real(a.ravel()[0]))

    def pos_int(name, v, what):
        x = scalar(name, v, what)
        if x != int(x) or x < 1:
            err(name, f"{what} عدد صحیح مثبت است")
        return int(x)

    def struct(d):
        return StructArray(list(d.keys()), [[dict(d)]])

    # ---------- هندسه و هدایت (همان قرارداد فاز ۴۹۸) ----------
    def parse_pos(name, v):
        p = mat(name, v, "pos")
        if np.iscomplexobj(p) and p.imag.any():
            err(name, "pos حقیقی است")
        p = np.real(p)
        if p.shape[0] not in (1, 2, 3) or p.shape[1] < 1:
            err(name, "pos اندازهٔ ۱×N یا ۲×N یا ۳×N است")
        if p.shape[0] == 1:
            xyz = np.vstack([np.zeros_like(p), p,
                             np.zeros_like(p)])
        elif p.shape[0] == 2:
            xyz = np.vstack([np.zeros((1, p.shape[1])), p])
        else:
            xyz = p
        return xyz, p.shape[1]

    def parse_ang(name, v):
        a = mat(name, v, "ang")
        if np.iscomplexobj(a) and a.imag.any():
            err(name, "ang حقیقی است")
        a = np.real(a)
        if a.shape[0] not in (1, 2) or a.shape[1] < 1:
            err(name, "ang اندازهٔ ۱×M یا ۲×M است")
        if (np.abs(a[0]) > 180).any():
            err(name, "azimuth میان ‎-180 و 180 درجه است")
        if a.shape[0] == 2 and (np.abs(a[1]) > 90).any():
            err(name, "elevation میان ‎-90 و 90 درجه است")
        az = np.deg2rad(a[0])
        el = np.deg2rad(a[1]) if a.shape[0] == 2 \
            else np.zeros_like(az)
        return az, el

    def steering(name, pos_v, ang_v):
        xyz, n = parse_pos(name, pos_v)
        az, el = parse_ang(name, ang_v)
        u = np.vstack([np.cos(el) * np.cos(az),
                       np.cos(el) * np.sin(az),
                       np.sin(el)])
        return np.exp(2j * np.pi * (xyz.T @ u)), n

    def quantize(name, w, bits_v):
        """کوانتیزهٔ فاز با حفظ اندازه؛ تساوی از صفر دور می‌شود.

        سند steervec/mvdrweights جهت تساوی را نمی‌گوید؛ حکم از
        قرارداد مستند round در MATLAB است (تساوی دور از صفر)،
        نه از round زوج‌گرای NumPy فاز ۴۹۸.
        """
        bits = scalar(name, bits_v, "nqbits")
        if bits != int(bits) or bits < 0:
            err(name, "nqbits عدد صحیح نامنفی است")
        if bits == 0:
            return w
        step = 2 * np.pi / (2 ** int(bits))
        ph = np.angle(w)
        q = np.sign(ph) * np.floor(np.abs(ph) / step + 0.5) * step
        return np.abs(w) * np.exp(1j * q)

    def check_psd(name, m, what):
        """رد ماتریس نامعین (D8)؛ نیمه‌معین تکین پذیرفته می‌شود.

        سند musicdoa/espritdoa/rootmusicdoa/spsmooth ماتریس را
        «مثبت‌معین» می‌خواند و سند sensorcov/sensorsig برای ncov
        ماتریسی مثبت‌معین و برای scov ماتریسی نیمه‌معین می‌خواهد؛
        با این همه کوواریانس دقیقِ بی‌نویز و scov رتبه‌یکِ مثال‌های
        خود سند تکین‌اند، پس فقط نامعینی رد می‌شود.
        """
        h = (m + m.conj().T) / 2
        ev = np.linalg.eigvalsh(h)
        tol = 1e-9 * max(1.0, float(np.max(np.abs(ev))))
        if float(ev[0]) < -tol:
            err(name, f"{what} باید مثبت‌معین باشد؛ "
                      "ماتریس نامعین پذیرفته نیست")

    def cov_form(name, v, k, what):
        a = mat(name, v, what)
        if a.size == 1:
            x = scalar(name, v, what)
            if x < 0:
                err(name, f"{what} اسکالر نامنفی است")
            return x * np.eye(k, dtype=complex)
        if a.shape == (1, k) or a.shape == (k, 1):
            if np.iscomplexobj(a) and a.imag.any():
                err(name, f"{what} برداری حقیقی است")
            d = np.real(a.ravel())
            if (d < 0).any():
                err(name, f"{what} برداری نامنفی است")
            return np.diag(d.astype(complex))
        if a.shape == (k, k):
            check_psd(name, a.astype(complex), what)
            return a.astype(complex)
        err(name, f"{what} اسکالر یا بردار {k}تایی یا "
                  f"ماتریس {k}×{k} است")

    # ---------- D6: تساوی کوانتیزه ----------
    def b_steervec(it, a):
        if len(a) not in (2, 3):
            err("steervec", "steervec(pos,ang[,nqbits])")
        sv, _ = steering("steervec", a[0], a[1])
        if len(a) == 3:
            sv = quantize("steervec", sv, a[2])
        return sv

    def b_cbfweights(it, a):
        if len(a) not in (2, 3):
            err("cbfweights", "cbfweights(pos,ang[,nqbits])")
        sv, n = steering("cbfweights", a[0], a[1])
        if len(a) == 3:
            sv = quantize("cbfweights", sv, a[2])
        return sv / n

    def b_mvdrweights(it, a):
        if len(a) not in (3, 4):
            err("mvdrweights",
                "mvdrweights(pos,ang,cov[,nqbits])")
        sv, n = steering("mvdrweights", a[0], a[1])
        cov = mat("mvdrweights", a[2], "cov").astype(complex)
        if cov.shape != (n, n):
            err("mvdrweights", f"cov ماتریس {n}×{n} است")
        check_psd("mvdrweights", cov, "cov")
        try:
            x = np.linalg.solve(cov, sv)
        except np.linalg.LinAlgError:
            err("mvdrweights", "cov تکین است")
        den = np.sum(sv.conj() * x, axis=0)
        if np.any(np.abs(den) == 0):
            err("mvdrweights", "cov تکین است")
        w = x / den
        if len(a) == 4:
            w = quantize("mvdrweights", w, a[3])
        return w

    # ---------- D8: اعتبارسنجی مثبت‌معینی ----------
    def pd_wrap(name, cov_index):
        def body(it, a):
            if len(a) > cov_index:
                try:
                    m = mat(name, a[cov_index], "cov")
                except EvalError:
                    m = None
                if m is not None and m.shape[0] == m.shape[1] \
                        and m.size:
                    check_psd(name, m.astype(complex), "cov")
            return ORIG[name](it, a)
        return body

    def b_sensorcov(it, a):
        if not 2 <= len(a) <= 4:
            err("sensorcov",
                "sensorcov(pos,ang[,ncov[,scov]])")
        sv, n = steering("sensorcov", a[0], a[1])
        m = sv.shape[1]
        ncov = cov_form("sensorcov", a[2], n, "ncov") \
            if len(a) >= 3 else np.zeros((n, n), dtype=complex)
        scov = cov_form("sensorcov", a[3], m, "scov") \
            if len(a) >= 4 else np.eye(m, dtype=complex)
        return sv @ scov @ sv.conj().T + ncov

    # ---------- D7: خواهرهای مستندِ ساخته‌نشده ----------
    def b_sensorsig(it, a):
        if len(a) < 3:
            err("sensorsig",
                "sensorsig(pos,ns,ang[,ncov[,scov]]"
                "[,'Taper',taper])")
        pos = []
        for v in a:
            if text_of(v) is not None:
                break
            pos.append(v)
        opts = name_value("sensorsig", a[len(pos):], ["Taper"]) \
            if len(pos) < len(a) else {}
        if not 3 <= len(pos) <= 5:
            err("sensorsig",
                "sensorsig(pos,ns,ang[,ncov[,scov]]"
                "[,'Taper',taper])")
        sv, n = steering("sensorsig", pos[0], pos[2])
        m = sv.shape[1]
        ns = pos_int("sensorsig", pos[1], "ns")
        ncov = cov_form("sensorsig", pos[3], n, "ncov") \
            if len(pos) >= 4 else np.zeros((n, n), dtype=complex)
        scov = cov_form("sensorsig", pos[4], m, "scov") \
            if len(pos) >= 5 else np.eye(m, dtype=complex)
        taper = np.ones(n, dtype=complex)
        if "Taper" in opts:
            t = mat("sensorsig", opts["Taper"], "taper")
            if t.size == 1:
                taper = np.full(n, t.ravel()[0], dtype=complex)
            elif t.size == n:
                taper = t.ravel().astype(complex)
            else:
                err("sensorsig",
                    "taper اسکالر یا بردار N×1 است")
        rng = it._rng

        def factor(c):
            h = (c + c.conj().T) / 2
            w, v = np.linalg.eigh(h)
            return v * np.sqrt(np.clip(w, 0, None))

        # سیگنال‌ها ثابت‌اندازه با فاز تصادفی‌اند (سند)؛ برای
        # scov همبسته، عامل تجزیه همان کوواریانس را می‌سازد.
        z = np.exp(2j * np.pi * rng.random((ns, m)))
        s = z @ factor(scov).T
        x = (s @ sv.T) * taper
        if np.any(ncov):
            g = (rng.standard_normal((ns, n))
                 + 1j * rng.standard_normal((ns, n))) \
                / np.sqrt(2)
            x = x + g @ factor(ncov).T
        a_t = taper[:, None] * sv
        rt = a_t @ scov @ a_t.conj().T + ncov
        r = x.T @ x.conj() / ns
        return multi_out(it, [x, rt, r])

    def b_spsmooth(it, a):
        if len(a) not in (2, 3):
            err("spsmooth", "spsmooth(R,L[,'fb'])")
        r = mat("spsmooth", a[0], "R").astype(complex)
        if r.shape[0] != r.shape[1] or r.shape[0] < 2:
            err("spsmooth", "R ماتریس مربعی N×N با N≥2 است")
        check_psd("spsmooth", r, "R")
        n = r.shape[0]
        sub = pos_int("spsmooth", a[1], "L")
        if sub >= n:
            err("spsmooth", "L از N کوچک‌تر است")
        fb = False
        if len(a) == 3:
            t = text_of(a[2])
            if t is None or t.strip().lower() != "fb":
                err("spsmooth", "گزینهٔ سوم 'fb' است")
            fb = True
        m = n - sub + 1
        rsm = sum(r[i:i + m, i:i + m] for i in range(sub)) / sub
        if fb:
            # مقیاس fb در سند نیامده است؛ میانگین جلو-عقب حدس است.
            j = np.eye(m)[::-1]
            rsm = (rsm + j @ rsm.conj() @ j) / 2
        return rsm

    def _broadside_args(name, a):
        if len(a) not in (1, 2):
            err(name, f"{name}(ang[,el])")
        ang = mat(name, a[0], "ang")
        if np.iscomplexobj(ang) and ang.imag.any():
            err(name, "ang حقیقی است")
        ang = np.real(ang)
        if len(a) == 2:
            el = mat(name, a[1], "el")
            if np.iscomplexobj(el) and el.imag.any():
                err(name, "el حقیقی است")
            el = np.real(el)
            if el.size == 1:
                el = np.full(ang.shape, el.ravel()[0])
            elif el.shape != ang.shape:
                err(name, "el هم‌اندازهٔ ang است")
        else:
            el = np.zeros_like(ang)
        if (np.abs(el) > 90).any():
            err(name, "el در بازهٔ [-90,90] است")
        return ang, el

    def b_az2broadside(it, a):
        az, el = _broadside_args("az2broadside", a)
        if (np.abs(az) > 180).any():
            err("az2broadside", "az در بازهٔ [-180,180] است")
        return np.rad2deg(np.arcsin(
            np.sin(np.deg2rad(az)) * np.cos(np.deg2rad(el))))

    def b_broadside2az(it, a):
        bs, el = _broadside_args("broadside2az", a)
        ratio = np.sin(np.deg2rad(bs)) \
            / np.cos(np.deg2rad(el))
        if (np.abs(ratio) > 1 + 1e-12).any():
            # بیرون از دامنه، asind در MATLAB مختلط است.
            return np.rad2deg(np.arcsin(ratio.astype(complex)))
        return np.rad2deg(np.arcsin(np.clip(ratio, -1, 1)))

    def b_arrayfactor(it, a):
        if len(a) not in (2, 3):
            err("arrayfactor", "arrayfactor(pos,ang[,wts])")
        sv, n = steering("arrayfactor", a[0], a[1])
        if len(a) == 3:
            wts = mat("arrayfactor", a[2], "wts") \
                .astype(complex)
            if wts.shape[0] != n:
                err("arrayfactor", "wts اندازهٔ N×L است")
        else:
            wts = np.ones((n, 1), dtype=complex)
        return wts.conj().T @ sv

    def b_iaadoa(it, a):
        if len(a) < 2:
            err("iaadoa", "iaadoa(X,elempos[,...])")
        opts = name_value(
            "iaadoa", a[2:],
            ["NumSignals", "AzimuthScanAngles",
             "ElevationScanAngles", "NumIterations",
             "Tolerance"]) if len(a) > 2 else {}
        x = mat("iaadoa", a[0], "X").astype(complex)
        xyz, n = parse_pos("iaadoa", a[1])
        if x.shape[1] != n:
            err("iaadoa", "X اندازهٔ Ns×N است")
        nsig = pos_int("iaadoa", opts["NumSignals"],
                       "NumSignals") \
            if "NumSignals" in opts else 1
        if nsig >= n:
            err("iaadoa", "NumSignals از N کوچک‌تر است")
        # پیش‌فرض‌های پویش/تکرار/تلرانس در سند نیامده‌اند؛
        # مقادیر زیر حدس‌اند و در گزارش کاتالوگ شده‌اند.
        az_scan = np.arange(-90.0, 91.0)
        el_scan = np.array([0.0])
        if "AzimuthScanAngles" in opts:
            v = mat("iaadoa", opts["AzimuthScanAngles"],
                    "AzimuthScanAngles")
            if np.iscomplexobj(v) and v.imag.any():
                err("iaadoa", "AzimuthScanAngles حقیقی است")
            az_scan = np.real(v).ravel()
            if not az_scan.size or (np.abs(az_scan) > 180).any():
                err("iaadoa",
                    "AzimuthScanAngles در بازهٔ [-180,180] است")
        if "ElevationScanAngles" in opts:
            v = mat("iaadoa", opts["ElevationScanAngles"],
                    "ElevationScanAngles")
            if np.iscomplexobj(v) and v.imag.any():
                err("iaadoa", "ElevationScanAngles حقیقی است")
            el_scan = np.real(v).ravel()
            if not el_scan.size or (np.abs(el_scan) > 90).any():
                err("iaadoa",
                    "ElevationScanAngles در بازهٔ [-90,90] است")
        niter = pos_int("iaadoa", opts["NumIterations"],
                        "NumIterations") \
            if "NumIterations" in opts else 15
        tol = scalar("iaadoa", opts["Tolerance"], "Tolerance") \
            if "Tolerance" in opts else 1e-3
        if not 0 < tol <= 1:
            err("iaadoa", "Tolerance در بازهٔ (0,1] است")
        azg, elg = np.meshgrid(np.deg2rad(az_scan),
                               np.deg2rad(el_scan))
        azf, elf = azg.ravel(), elg.ravel()
        u = np.vstack([np.cos(elf) * np.cos(azf),
                       np.cos(elf) * np.sin(azf),
                       np.sin(elf)])
        grid = np.exp(2j * np.pi * (xyz.T @ u))
        rhat = x.T @ x.conj() / x.shape[0]
        p = np.real(np.sum(grid.conj() * (rhat @ grid), axis=0)) \
            / np.sum(np.abs(grid) ** 2, axis=0) ** 2
        p = np.clip(p, 0, None)
        if not np.any(p):
            err("iaadoa", "X صفر است")
        for _ in range(niter):
            r = (grid * p) @ grid.conj().T
            jitter = 1e-10 * max(1.0, float(np.trace(r).real)
                                 / n)
            try:
                b = np.linalg.solve(
                    r + jitter * np.eye(n), grid)
            except np.linalg.LinAlgError:
                b = np.linalg.lstsq(
                    r + jitter * np.eye(n), grid,
                    rcond=None)[0]
            den = np.real(np.sum(grid.conj() * b, axis=0))
            numr = np.real(np.sum(b.conj() * (rhat @ b), axis=0))
            p_new = np.where(np.abs(den) > 0,
                             numr / np.where(den == 0, 1, den)
                             ** 2, 0.0)
            p_new = np.clip(p_new, 0, None)
            rel = np.linalg.norm(p_new - p) \
                / max(np.linalg.norm(p), 1e-300)
            p = p_new
            if rel < tol:
                break
        spec2 = p.reshape(len(el_scan), len(az_scan))
        # قله‌های موضعی، به ترتیب توان نزولی.
        peaks = []
        for i in range(spec2.shape[0]):
            for j in range(spec2.shape[1]):
                v = spec2[i, j]
                ok = True
                for di in (-1, 0, 1):
                    for dj in (-1, 0, 1):
                        ii, jj = i + di, j + dj
                        if (di or dj) and 0 <= ii < spec2.shape[0] \
                                and 0 <= jj < spec2.shape[1] \
                                and spec2[ii, jj] > v:
                            ok = False
                if ok:
                    peaks.append((v, i, j))
        peaks.sort(reverse=True)
        chosen = peaks[:nsig]
        if len(chosen) < nsig:
            flat = np.argsort(p)[::-1]
            have = {(i, j) for _, i, j in chosen}
            for idx in flat:
                i, j = divmod(int(idx), len(az_scan))
                if (i, j) not in have:
                    chosen.append((p[idx], i, j))
                    have.add((i, j))
                if len(chosen) == nsig:
                    break
        ang = np.array([[az_scan[j] for _, _, j in chosen],
                        [el_scan[i] for _, i, _ in chosen]],
                       dtype=float)
        spec = spec2 if len(el_scan) > 1 \
            else spec2.reshape(1, -1)
        return multi_out(it, [ang, spec,
                              az_scan.reshape(1, -1),
                              el_scan.reshape(1, -1)])

    def b_gccphat(it, a):
        if not 1 <= len(a) <= 3:
            err("gccphat", "gccphat(sig[,refsig][,fs])")
        sig = mat("gccphat", a[0], "sig").astype(complex)
        if sig.shape[0] < 2:
            err("gccphat", "sig دست‌کم دو نمونه دارد")
        n_samp, m = sig.shape
        fs = 1.0
        pairs = None
        if len(a) >= 2:
            second = mat("gccphat", a[1], "refsig")
            if second.size == 1 and len(a) == 2:
                fs = scalar("gccphat", a[1], "fs")
            else:
                ref = second.astype(complex)
                if ref.shape[0] != n_samp:
                    err("gccphat",
                        "refsig هم‌طول sig است")
                if ref.shape[1] == 1:
                    pairs = [(sig[:, j], ref[:, 0])
                             for j in range(m)]
                elif ref.shape[1] == m:
                    pairs = [(sig[:, j], ref[:, j])
                             for j in range(m)]
                else:
                    err("gccphat",
                        "refsig اندازهٔ N×1 یا N×M است")
                if len(a) == 3:
                    fs = scalar("gccphat", a[2], "fs")
        if pairs is None:
            pairs = [(sig[:, j], sig[:, i])
                     for i in range(m) for j in range(m)]
        if fs <= 0:
            err("gccphat", "fs اسکالر مثبت است")
        nfft = 1 << int(np.ceil(np.log2(2 * n_samp - 1)))
        cols = []
        taus = []
        for s_col, r_col in pairs:
            cross = np.fft.fft(s_col, nfft) \
                * np.conj(np.fft.fft(r_col, nfft))
            mag = np.abs(cross)
            cross = np.where(mag > 0, cross / np.where(
                mag == 0, 1, mag), 0)
            corr = np.fft.ifft(cross)
            ext = np.concatenate(
                [corr[nfft - (n_samp - 1):], corr[:n_samp]])
            cols.append(ext)
            lag_peak = int(np.argmax(np.abs(ext))) \
                - (n_samp - 1)
            taus.append(lag_peak / fs)
        lag = (np.arange(-(n_samp - 1), n_samp) / fs) \
            .reshape(-1, 1)
        return multi_out(it, [np.array([taus], dtype=float),
                              np.column_stack(cols), lag])

    # ---------- D1: digitalFilter و phasedelay ----------
    def is_digital_filter(v):
        return isinstance(v, StructArray) and v.shape == (1, 1) \
            and v.data[0][0].get("TarazKind") == "digitalFilter"

    def b_digital_filter(it, a):
        if not a:
            err("digitalFilter", "digitalFilter(B,A)")
        pos = []
        for v in a:
            if text_of(v) is not None:
                break
            pos.append(v)
        opts = name_value("digitalFilter", a[len(pos):],
                          ["SampleRate"]) \
            if len(pos) < len(a) else {}
        if not 1 <= len(pos) <= 3:
            err("digitalFilter",
                "digitalFilter(B,A[,g][,'SampleRate',Fs])")
        b = mat("digitalFilter", pos[0], "B")
        den = mat("digitalFilter", pos[1], "A") \
            if len(pos) >= 2 else np.array([[1.0]])
        if b.shape[1] != 6 or b.shape[0] < 2:
            if b.shape[0] != 1:
                err("digitalFilter",
                    "B بردار سطری یا ماتریس SOS است")
        if den.shape[0] != 1:
            err("digitalFilter", "A بردار سطری است")
        g = mat("digitalFilter", pos[2], "g") \
            if len(pos) == 3 else np.array([[1.0]])
        sr = opts.get("SampleRate", "normalized")
        if text_of(sr) is not None:
            if text_of(sr).strip().lower() != "normalized":
                err("digitalFilter",
                    "SampleRate اسکالر مثبت یا 'normalized' است")
            sr_val = "normalized"
            normalized = True
        elif isinstance(sr, str):
            if sr.strip().lower() != "normalized":
                err("digitalFilter",
                    "SampleRate اسکالر مثبت یا 'normalized' است")
            sr_val = "normalized"
            normalized = True
        else:
            sr_val = num(scalar("digitalFilter", sr,
                                "SampleRate"))
            if sr_val[0, 0] <= 0:
                err("digitalFilter",
                    "SampleRate اسکالر مثبت است")
            normalized = False
        width = max(b.shape[1], den.shape[1]) \
            if b.shape[0] == 1 else 6
        coeff = np.zeros((2, width), dtype=b.dtype)
        if b.shape[0] == 1:
            coeff[0, :b.shape[1]] = b[0]
            coeff[1, :den.shape[1]] = den[0]
        else:
            coeff = b.copy()
        return struct({
            "TarazKind": "digitalFilter",
            "Numerator": b,
            "Denominator": den,
            "Coefficients": coeff,
            "ScaleValues": g,
            "SampleRate": sr_val,
            "NormalizedFrequency": logical_scalar(normalized),
        })

    def b_class(it, a):
        if a and is_digital_filter(a[0]):
            return "digitalFilter"
        return ORIG["class"](it, a)

    def b_isa(it, a):
        if a and is_digital_filter(a[0]) and len(a) == 2:
            t = text_of(a[1])
            if t is not None:
                return logical_scalar(t == "digitalFilter")
        return ORIG["isa"](it, a)

    def _polyval(coef, zinv):
        out = np.zeros_like(zinv, dtype=complex)
        for c in coef[::-1]:
            out = out * zinv + c
        return out

    def _group_delay0(sections):
        total = 0.0
        for b, den in sections:
            for coef, sgn in ((b, 1.0), (den, -1.0)):
                s0 = np.sum(coef)
                if s0 != 0:
                    total += sgn * float(np.real(
                        np.sum(np.arange(len(coef)) * coef) / s0))
        return total

    def b_phasedelay(it, a):
        if not a:
            err("phasedelay", "phasedelay(b,a) یا phasedelay(d)")
        sections = None
        fs_default = None
        rest = list(a[1:])
        if is_digital_filter(a[0]):
            d = a[0].data[0][0]
            b = np.asarray(d["Numerator"])
            den = np.asarray(d["Denominator"]).ravel()
            g = np.asarray(d["ScaleValues"]).ravel()
            if b.ndim == 2 and b.shape[1] == 6 \
                    and b.shape[0] >= 2:
                sections = [(row[:3].astype(complex),
                             row[3:].astype(complex))
                            for row in b]
            else:
                sections = [(np.asarray(b).ravel()
                             .astype(complex),
                             den.astype(complex))]
            if g.size:
                sections[0] = (sections[0][0]
                               * np.prod(g.astype(complex)),
                               sections[0][1])
            sr = d.get("SampleRate")
            if sr is not None and text_of(sr) is None \
                    and not isinstance(sr, str):
                fs_default = float(np.asarray(sr).ravel()[0])
        else:
            first = mat("phasedelay", a[0], "b")
            if first.shape[1] == 6 and first.shape[0] >= 2:
                sections = [(row[:3].astype(complex),
                             row[3:].astype(complex))
                            for row in first]
            else:
                if first.shape[0] != 1:
                    err("phasedelay",
                        "b بردار سطری یا ماتریس SOS است")
                den = np.array([1.0 + 0j])
                if rest:
                    nxt = rest[0]
                    if text_of(nxt) is None:
                        nxt_m = mat("phasedelay", nxt, "a")
                        if nxt_m.size == 0:
                            rest = rest[1:]
                        elif nxt_m.shape[0] == 1:
                            # phasedelay(b,w) در سند نیست؛
                            # آرگومان دوم a است (حکم D1).
                            den = nxt_m.ravel().astype(complex)
                            rest = rest[1:]
                        else:
                            err("phasedelay",
                                "a بردار سطری است")
                sections = [(first.ravel().astype(complex), den)]
        for b, den in sections:
            if den.size == 0 or den[0] == 0:
                err("phasedelay", "a(1) ناصفر است")
        n_pts = None
        whole = False
        fs = fs_default
        fs_explicit = False
        w_vec = None
        w_shape = None
        for v in rest:
            t = text_of(v)
            if t is not None:
                if t.strip().lower() == "whole" and not whole:
                    whole = True
                    continue
                err("phasedelay", f"گزینهٔ '{t}' شناخته نیست")
            m = mat("phasedelay", v, "ورودی")
            if m.size == 0:
                if n_pts is None and w_vec is None:
                    n_pts = 512
                    continue
                err("phasedelay", "ورودی خالی تکراری است")
            if m.size == 1:
                x = scalar("phasedelay", v, "ورودی")
                if n_pts is None and w_vec is None and not whole:
                    # نخستین اسکالر n است و باید صحیح مثبت باشد.
                    if x != int(x) or x < 1:
                        err("phasedelay",
                            "n عدد صحیح مثبت است")
                    n_pts = int(x)
                elif not fs_explicit:
                    if x <= 0:
                        err("phasedelay", "fs مثبت است")
                    fs = x
                    fs_explicit = True
                else:
                    err("phasedelay", "آرگومان اسکالر اضافی است")
            else:
                if w_vec is not None or n_pts is not None:
                    err("phasedelay",
                        "بردار فرکانس با n جمع نمی‌شود")
                if np.iscomplexobj(m) and m.imag.any():
                    err("phasedelay", "w حقیقی است")
                w_vec = np.real(m).ravel()
                w_shape = m.shape
                if w_vec.size < 2:
                    err("phasedelay",
                        "بردار w دست‌کم دو عنصر دارد")
        if w_vec is not None:
            if fs_explicit:
                w = 2 * np.pi * w_vec / fs
                freq = w_vec
            elif fs is not None:
                # d با SampleRate و بردار فرکانس: هرتز خوانده
                # می‌شود (حدس؛ سند صریح نیست).
                w = 2 * np.pi * w_vec / fs
                freq = w_vec
            else:
                w = w_vec
                freq = w_vec
        else:
            if n_pts is None:
                n_pts = 512
            if whole:
                w = np.arange(n_pts) * 2 * np.pi / n_pts
            else:
                w = np.arange(n_pts) * np.pi / n_pts
            freq = w * fs / (2 * np.pi) if fs is not None else w
        zinv = np.exp(-1j * w)
        h = np.ones_like(zinv)
        for b, den in sections:
            h = h * _polyval(b, zinv) / _polyval(den, zinv)
        with np.errstate(divide="ignore", invalid="ignore"):
            phi = -np.unwrap(np.angle(h)) / w
        zero = w == 0
        if zero.any():
            phi = np.where(zero, _group_delay0(sections), phi)
        # phi و فرکانس همیشه ستونی‌اند (خانوادهٔ freqz).
        phi_out = phi.reshape(-1, 1)
        freq_out = np.asarray(freq, dtype=float).reshape(-1, 1)
        if nout(it) == 0:
            if "plot" in ORIG:
                ORIG["plot"](it, [freq_out, phi_out])
                if "title" in ORIG:
                    ORIG["title"](it, ["Phase Delay"])
                if "xlabel" in ORIG:
                    ORIG["xlabel"](it, [
                        "Frequency (Hz)" if fs is not None
                        else "Normalized Frequency "
                             "(\\times\\pi rad/sample)"])
                if "ylabel" in ORIG:
                    ORIG["ylabel"](
                        it, ["Phase Delay (samples)"])
            return None
        # میدان‌های s از خانوادهٔ freqz حدس زده شده‌اند؛ سند
        # phasedelay فقط «ساختار اطلاعات رسم» می‌گوید.
        s = struct({
            "plot": "phasedelay",
            "fvflag": num(1 if w_vec is not None else 0),
            "yunits": "samples",
            "xunits": "Hz" if fs is not None else "rad/sample",
            "Fs": num(fs) if fs is not None
                  else np.zeros((0, 0)),
        })
        return multi_out(it, [phi_out, freq_out, s])

    # ---------- ثبت ----------
    S = {}

    def add(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, CAT)

    def override(name, fn, note, arity=None):
        help_text = ORIG_HELP.get(name, name)
        if note:
            help_text = help_text + "\n" + note
        S[name] = (fn, help_text,
                   arity or ORIG_ARITY.get(name, (-1, 1)),
                   ORIG_CAT.get(name, CAT))

    override("steervec", b_steervec,
             "تساوی کوانتیزهٔ فاز دور از صفر گرد می‌شود "
             "(قرارداد round در MATLAB).")
    override("cbfweights", b_cbfweights,
             "تساوی کوانتیزهٔ فاز دور از صفر گرد می‌شود.")
    override("mvdrweights", b_mvdrweights,
             "cov نامعین رد می‌شود؛ تساوی کوانتیزهٔ فاز دور "
             "از صفر گرد می‌شود و اندازه حفظ می‌شود.")
    override("lcmvweights", pd_wrap("lcmvweights", 2),
             "cov نامعین رد می‌شود.")
    override("sensorcov", b_sensorcov,
             "ncov و scov ماتریسی نامعین رد می‌شوند.")
    for _nm in ("musicdoa", "espritdoa", "rootmusicdoa"):
        override(_nm, pd_wrap(_nm, 0),
                 "ماتریس کوواریانس نامعین رد می‌شود.")
    override("phasedelay", b_phasedelay,
             "phasedelay(d) با digitalFilter، خروجی سوم s و "
             "رسم بی‌خروجی هست؛ phasedelay(b,w) در سند نیست و "
             "آرگومان دوم a خوانده می‌شود.",
             arity=(-1, 3))
    override("class", b_class,
             "class(digitalFilter) برابر 'digitalFilter' است.")
    override("isa", b_isa,
             "isa(d,'digitalFilter') درست است.")

    add("digitalFilter", b_digital_filter,
        "d = digitalFilter(B,A)\n"
        "شیء فیلتر دیجیتال با Numerator و Denominator و "
        "SampleRate می‌سازد؛ phasedelay(d) آن را می‌خواند.\n"
        "مثال: d = digitalFilter([1 0.5],1)", (-1, 1))
    add("sensorsig", b_sensorsig,
        "[x,rt,r] = sensorsig(pos,ns,ang,ncov,scov)\n"
        "سیگنال سنسور: موج‌های ثابت‌اندازه با فاز تصادفی و "
        "نویز گاوسی؛ rt کوواریانس نظری و r کوواریانس نمونه است.\n"
        "مثال: x = sensorsig([0 0.5 1],10,[30 60],0.1)",
        (-1, 3))
    add("spsmooth", b_spsmooth,
        "RSM = spsmooth(R,L)\n"
        "هموارسازی فضایی: میانگین L زیرآرایهٔ هم‌پوشان؛ "
        "spsmooth(R,L,'fb') جلو-عقب نیز هست.\n"
        "مثال: RSM = spsmooth(eye(4),2)", (-1, 1))
    add("az2broadside", b_az2broadside,
        "bsang = az2broadside(az,el)\n"
        "زاویهٔ آزیموت را به زاویهٔ برودساید بدل می‌کند.\n"
        "مثال: bs = az2broadside(45,45)", (-1, 1))
    add("broadside2az", b_broadside2az,
        "az = broadside2az(bsang,el)\n"
        "زاویهٔ برودساید را به آزیموت بدل می‌کند.\n"
        "مثال: az = broadside2az(45,20)", (-1, 1))
    add("arrayfactor", b_arrayfactor,
        "af = arrayfactor(pos,ang,wts)\n"
        "عامل آرایه در زاویه‌های ang با وزن‌های wts؛ "
        "خروجی L×M است.\n"
        "مثال: af = arrayfactor([0 0.5],[-90 0 90])", (-1, 1))
    add("iaadoa", b_iaadoa,
        "ang = iaadoa(X,elempos,'NumSignals',nsig)\n"
        "برآورد جهت ورود با رویکرد تطبیقی تکراری (IAA)؛ "
        "خروجی [آزیموت؛ ارتفاع] است.\n"
        "مثال: ang = iaadoa(steervec([0 0.5 1 1.5],30).',"
        "[0 0.5 1 1.5])", (-1, 4))
    add("gccphat", b_gccphat,
        "[tau,R,lag] = gccphat(sig,refsig,fs)\n"
        "تأخیر زمانی با همبستگی متقابل GCC-PHAT؛ بی‌refsig "
        "همهٔ جفت‌کانال‌ها سنجیده می‌شوند.\n"
        "مثال: tau = gccphat([0;0;1;0;0;0],[1;0;0;0;0;0])",
        (-1, 3))
    return S
