"""گام ۳۳۰ — همراهان مستندِ سامانه‌های کنترل که در هسته نبودند.

شاهد (fuzz330_scratch.py، سه بذر 330330 و 2718 و 42): 36465
عنصر؛ پیش از این ماژول 3469 ناهمخوانی، پس از آن 3122؛ دلتا
347 دقیقاً عنصرهای نه نام تازه است و هیچ بخش پیشین بدتر نشد.
مرجع‌ها: scipy.signal و فرمول‌های بسته و قرارداد مستند
MathWorks.

نام‌های تازه (۹): filt و getGainCrossover و rss و drss و
prescale و normcov و c2dOptions و stepDataOptions و
impulseDataOptions.

نقص‌های هسته که ماندند در fuzz330-fa.md فهرست‌اند (D1..D13):
عملگرهای سامانه و فرم s/z و نام-مقدار و MIMO و ناسره و
Ts=-1، پاسخ زمانی گسسته که پیوسته شمرده می‌شود و فرم Tfinal
و خروجی حالت step/impulse/lsim و زمان منفی، پاسخ فرکانسی
گسسته در bode/nichols/margin و پیچش فاز در فرکانس تنک و
margin، آرگومان dB در bandwidth و بازهٔ getPeakGain و
evalfr در بی‌نهایت و dcgain مدل frd، فرم‌های sys در
lqr/lqg/kalman/estim و pid گسسته و pidtune بی‌جسم pid و
pade(sys) و گزینه‌های c2d/step که هسته نمی‌پذیرد،
stepinfo (PeakTime و شبکهٔ قله و فرم سه‌آرگومانی)،
gensig مربعی و پالسی، و pole روی عدد.
"""

import numpy as np


def register(H):
    EvalError = H['EvalError']
    text_of = H['text_of']
    multi_out = H['multi_out']
    StructArray = H['StructArray']
    lazy_import = H['lazy_import']

    def vec(x, name, n=None):
        a = np.asarray(x, dtype=float).ravel()
        if n is not None and a.size != n:
            raise EvalError(f"{name}: بردار {n}تایی می‌خواهد")
        return a

    def scalar(x, name):
        return float(vec(x, name, 1)[0])

    def struct(fields):
        return StructArray(list(fields), [[fields]])

    def sys_fields(sysobj, name):
        fields = getattr(sysobj, 'fields', None)
        if fields is None:
            raise EvalError(f"{name}: سامانهٔ خطی می‌خواهد")
        return sysobj.data[0][0]

    def sys_tf(sysobj, name):
        """(num, den, Ts) for a SISO system struct."""
        row = sys_fields(sysobj, name)
        if 'Numerator' in row and 'Denominator' in row:
            num = np.asarray(row['Numerator'], float).ravel()
            den = np.asarray(row['Denominator'], float).ravel()
            ts = float(np.asarray(row.get('Ts', 0.0), float).ravel()[0])
            return num, den, ts
        if 'A' in row:
            A, B, C, D = (np.asarray(row[k], float)
                          for k in ('A', 'B', 'C', 'D'))
            if B.shape[1] != 1 or C.shape[0] != 1:
                raise EvalError(f"{name}: سامانهٔ SISO می‌خواهد")
            signal = lazy_import('scipy.signal')
            num, den = signal.ss2tf(A, B, C, D)
            ts = float(np.asarray(row.get('Ts', 0.0), float).ravel()[0])
            return np.real(num).ravel(), np.real(den).ravel(), ts
        raise EvalError(f"{name}: سامانهٔ خطی می‌خواهد")

    def sys_ss(sysobj, name):
        """(A, B, C, D, Ts) for a system struct."""
        row = sys_fields(sysobj, name)
        if 'A' in row:
            A, B, C, D = (np.asarray(row[k], float)
                          for k in ('A', 'B', 'C', 'D'))
            ts = float(np.asarray(row.get('Ts', 0.0), float).ravel()[0])
            return A, B, C, D, ts
        num, den, ts = sys_tf(sysobj, name)
        signal = lazy_import('scipy.signal')
        A, B, C, D = signal.tf2ss(num, den)
        return A, B, C, D, ts

    def make_ss(A, B, C, D, ts):
        fields = {'A': A, 'B': B, 'C': C, 'D': D,
                  'Ts': np.array([[ts]])}
        if B.shape[1] == 1 and C.shape[0] == 1:
            signal = lazy_import('scipy.signal')
            num, den = signal.ss2tf(A, B, C, D)
            num = np.real(num).ravel()
            while num.size > 1 and num[0] == 0:
                num = num[1:]
            fields['Numerator'] = num.reshape(1, -1)
            fields['Denominator'] = np.real(den).ravel().reshape(1, -1)
        return struct(fields)

    # ------------------------------------------------------------- filt
    def b_filt(it, args):
        if len(args) != 3:
            raise EvalError("filt: filt(num, den, Ts) می‌خواهد")
        num = vec(args[0], 'filt')
        den = vec(args[1], 'filt')
        ts = scalar(args[2], 'filt')
        if ts <= 0 or not np.isfinite(ts):
            raise EvalError("filt: Ts مثبت است")
        if num.size == 0 or den.size == 0 or np.all(den == 0) \
                or not np.all(np.isfinite(num)) \
                or not np.all(np.isfinite(den)):
            raise EvalError("filt: ضرایب حقیقی متناهی و مخرج ناصفر است")
        # coefficients are in z^-1: pad the shorter with trailing
        # zeros so both polynomials share the degree in z
        L = max(num.size, den.size)
        num = np.concatenate([num, np.zeros(L - num.size)])
        den = np.concatenate([den, np.zeros(L - den.size)])
        return struct({
            'Numerator': num.reshape(1, -1),
            'Denominator': den.reshape(1, -1),
            'Ts': np.array([[ts]]),
            'Variable': 'z^-1',
        })

    # ------------------------------------------------ getGainCrossover
    def b_get_gain_crossover(it, args):
        if not 1 <= len(args) <= 2:
            raise EvalError(
                "getGainCrossover: getGainCrossover(sys, gain)")
        num, den, ts = sys_tf(args[0], 'getGainCrossover')
        gain = scalar(args[1], 'getGainCrossover') \
            if len(args) == 2 else 1.0
        if gain <= 0 or not np.isfinite(gain):
            raise EvalError("getGainCrossover: gain مثبت است")

        def log_ratio(w):
            if ts > 0:
                z = np.exp(1j * w * ts)
                r = np.polyval(num, z) / np.polyval(den, z)
            else:
                r = np.polyval(num, 1j * w) / np.polyval(den, 1j * w)
            return np.log10(np.abs(r) / gain)

        if ts > 0:
            w = np.linspace(0, np.pi / ts, 20001)[1:]
        else:
            w = np.logspace(-8, 8, 40001)
        if ts > 0:
            zz = np.exp(1j * w * ts)
            g = np.log10(np.abs(np.polyval(num, zz)
                                / np.polyval(den, zz)) / gain)
        else:
            g = np.log10(np.abs(np.polyval(num, 1j * w)
                                / np.polyval(den, 1j * w)) / gain)
        out = []
        for i in range(len(w) - 1):
            if not (np.isfinite(g[i]) and np.isfinite(g[i + 1])):
                continue
            if g[i] == 0:
                out.append(w[i])
            elif g[i] * g[i + 1] < 0:
                lo, hi = w[i], w[i + 1]
                for _ in range(80):
                    mid = 0.5 * (lo + hi)
                    if log_ratio(lo) * log_ratio(mid) <= 0:
                        hi = mid
                    else:
                        lo = mid
                out.append(0.5 * (lo + hi))
        return np.array(out, float).reshape(-1, 1)

    # ------------------------------------------------------- rss / drss
    def _random_ss(it, args, name, discrete):
        if len(args) == 1:
            n = scalar(args[0], name)
            p = m = 1
        elif len(args) == 3:
            n, p, m = (scalar(a, name) for a in args)
        else:
            raise EvalError(f"{name}: {name}(n) یا {name}(n, p, m)")
        if any(v < 1 or v != int(v) for v in (n, p, m)):
            raise EvalError(f"{name}: اندازه‌ها صحیح مثبت‌اند")
        n, p, m = int(n), int(p), int(m)
        rng = getattr(it, '_rng', None) or np.random.default_rng()
        # real Schur-like block diagonal with stable eigenvalues,
        # rotated by a random orthogonal similarity
        T = np.zeros((n, n))
        i = 0
        while i < n:
            if n - i >= 2 and rng.random() < 0.5:
                if discrete:
                    r = rng.uniform(0.1, 0.95)
                    th = rng.uniform(0.2, np.pi - 0.2)
                    re, im = r * np.cos(th), r * np.sin(th)
                else:
                    re, im = -rng.uniform(0.1, 2.0), rng.uniform(0.2, 2.0)
                T[i:i + 2, i:i + 2] = [[re, im], [-im, re]]
                i += 2
            else:
                T[i, i] = rng.uniform(-0.95, 0.95) if discrete \
                    else -rng.uniform(0.1, 2.0)
                i += 1
        Q, _ = np.linalg.qr(rng.normal(size=(n, n)))
        A = Q @ T @ Q.T
        B = rng.normal(size=(n, m))
        C = rng.normal(size=(p, n))
        D = np.zeros((p, m))
        return make_ss(A, B, C, D, 1.0 if discrete else 0.0)

    def b_rss(it, args):
        return _random_ss(it, args, 'rss', False)

    def b_drss(it, args):
        return _random_ss(it, args, 'drss', True)

    # ---------------------------------------------------------- prescale
    def b_prescale(it, args):
        if len(args) != 1:
            raise EvalError("prescale: prescale(sys) می‌خواهد")
        A, B, C, D, ts = sys_ss(args[0], 'prescale')
        if A.size == 0:
            return make_ss(A, B, C, D, ts)
        # diagonal (Osborne) balancing: Ab = T^-1 A T with T
        # diagonal powers of two, row/column 1-norms equalised
        Ab = A.astype(float).copy()
        t = np.ones(A.shape[0])
        for _ in range(100):
            changed = False
            for i in range(A.shape[0]):
                r = np.sum(np.abs(Ab[i, :])) - abs(Ab[i, i])
                c = np.sum(np.abs(Ab[:, i])) - abs(Ab[i, i])
                if r == 0 or c == 0:
                    continue
                f = 2.0 ** round(0.5 * np.log2(r / c))
                if f != 1.0:
                    Ab[i, :] /= f
                    Ab[:, i] *= f
                    t[i] *= f
                    changed = True
            if not changed:
                break
        Bb = B / t.reshape(-1, 1)
        Cb = C * t.reshape(1, -1)
        return make_ss(Ab, Bb, Cb, D, ts)

    # ---------------------------------------------------------- normcov
    def b_normcov(it, args):
        if len(args) != 2:
            raise EvalError("normcov: normcov(sys, W) می‌خواهد")
        A, B, C, D, ts = sys_ss(args[0], 'normcov')
        W = np.asarray(args[1], dtype=float)
        if W.ndim < 2:
            W = W.reshape(1, 1) if W.size == 1 else W.reshape(-1, 1)
        if W.shape != (B.shape[1], B.shape[1]):
            raise EvalError("normcov: W هم‌اندازهٔ ورودی‌هاست")
        if not np.allclose(W, W.T, atol=1e-10) or \
                np.min(np.linalg.eigvalsh(W)) < -1e-10:
            raise EvalError("normcov: W متقارن و نیمه‌معین مثبت است")
        linalg = lazy_import('scipy.linalg')
        if A.size == 0:
            X = np.zeros((0, 0))
        elif ts > 0:
            X = linalg.solve_discrete_lyapunov(A, B @ W @ B.T)
        else:
            X = linalg.solve_lyapunov(A, -B @ W @ B.T)
        P = C @ X @ C.T + D @ W @ D.T
        norm = float(np.sqrt(max(np.trace(P), 0.0)))
        h2 = float(np.sqrt(max(np.trace(C @ X @ C.T), 0.0)))
        return multi_out(it, [np.array([[norm]]), np.array([[h2]])])

    # ------------------------------------------------------------ options
    def _options(args, name, defaults, validators):
        if len(args) % 2:
            raise EvalError(f"{name}: جفت نام-مقدار می‌خواهد")
        out = dict(defaults)
        for i in range(0, len(args), 2):
            key = text_of(args[i])
            match = [k for k in defaults
                     if k.lower() == key.lower()]
            if not match:
                raise EvalError(f"{name}: گزینهٔ ناشناخته '{key}'")
            out[match[0]] = validators[match[0]](args[i + 1])
        fields = {}
        for k, v in out.items():
            fields[k] = v if isinstance(v, str) \
                else np.array([[float(v)]])
        return struct(fields)

    def b_c2d_options(it, args):
        def method(v):
            m = text_of(v).lower()
            if m not in ('zoh', 'foh', 'impulse', 'tustin',
                         'matched', 'prewarp'):
                raise EvalError(f"c2dOptions: روش ناشناخته '{m}'")
            return m

        def nonneg(v):
            x = scalar(v, 'c2dOptions')
            if x < 0 or not np.isfinite(x):
                raise EvalError("c2dOptions: مقدار نامنفی است")
            return x
        return _options(
            args, 'c2dOptions',
            {'Method': 'zoh', 'PrewarpFrequency': 0.0,
             'FractDelayApproxOrder': 0.0},
            {'Method': method, 'PrewarpFrequency': nonneg,
             'FractDelayApproxOrder': nonneg})

    def b_step_data_options(it, args):
        return _options(
            args, 'stepDataOptions',
            {'StepAmplitude': 1.0, 'InputOffset': 0.0},
            {'StepAmplitude': lambda v: scalar(v, 'stepDataOptions'),
             'InputOffset': lambda v: scalar(v, 'stepDataOptions')})

    def b_impulse_data_options(it, args):
        return _options(
            args, 'impulseDataOptions',
            {'InputOffset': 0.0},
            {'InputOffset':
             lambda v: scalar(v, 'impulseDataOptions')})

    CAT = 'سامانهٔ خطی و کنترل'
    return {
        'filt': (b_filt,
                 "تابع تبدیل گسسته با ضرایب z^-1: "
                 "sys=filt(num,den,Ts)؛ num و den ضرایب توان‌های "
                 "z^-1 از صفر به بالا هستند\n"
                 "مثال: sys = filt([1 2],[1 0.5],0.1)",
                 (3, 1), CAT),
        'getGainCrossover': (b_get_gain_crossover,
                             "فرکانس‌های گذر بهره: "
                             "w=getGainCrossover(sys) فرکانس‌هایی "
                             "که |G|=1 است؛ آرگومان دوم بهرهٔ هدف\n"
                             "مثال: w = getGainCrossover(tf(10,[1 1]))",
                             (-1, 1), CAT),
        'rss': (b_rss,
                "سامانهٔ فضای حالت تصادفی پایدار پیوسته: "
                "sys=rss(n) یا rss(n,p,m) با p خروجی و m ورودی\n"
                "مثال: sys = rss(3,2,1)",
                (-1, 1), CAT),
        'drss': (b_drss,
                 "سامانهٔ فضای حالت تصادفی پایدار گسسته با "
                 "Ts=1: sys=drss(n) یا drss(n,p,m)\n"
                 "مثال: sys = drss(3)",
                 (-1, 1), CAT),
        'prescale': (b_prescale,
                     "مقیاس‌بندی حالت برای بهبود شرطی‌سازی: "
                     "sys=prescale(sys)؛ تابع تبدیل و قطب‌ها "
                     "نمی‌تغییرند\n"
                     "مثال: sys = prescale(ss([-100 0;0 -0.01],"
                     "[1;1],[1 1],0))",
                     (1, 1), CAT),
        'normcov': (b_normcov,
                    "نرم کوواریانس: [norm,h2norm]=normcov(sys,W)؛ "
                    "norm ریشهٔ رد کوواریانس خروجی زیر نویز سفید "
                    "با کوواریانس W و h2norm بخش بی‌تغذیهٔ مستقیم\n"
                    "مثال: [n,h] = normcov(ss(-1,1,1,0),1)",
                    (2, 2), CAT),
        'c2dOptions': (b_c2d_options,
                       "گزینه‌های c2d: c2dOptions('Method','tustin',"
                       "'PrewarpFrequency',w)؛ روش‌ها zoh و foh و "
                       "impulse و tustin و matched و prewarp\n"
                       "مثال: o = c2dOptions('Method','tustin')",
                       (-1, 1), CAT),
        'stepDataOptions': (b_step_data_options,
                            "گزینه‌های step: stepDataOptions("
                            "'StepAmplitude',a,'InputOffset',b)\n"
                            "مثال: o = stepDataOptions("
                            "'StepAmplitude',2)",
                            (-1, 1), CAT),
        'impulseDataOptions': (b_impulse_data_options,
                               "گزینه‌های impulse: "
                               "impulseDataOptions('InputOffset',b)\n"
                               "مثال: o = impulseDataOptions("
                               "'InputOffset',1)",
                               (-1, 1), CAT),
    }
