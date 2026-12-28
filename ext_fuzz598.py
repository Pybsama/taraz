"""گام ۵۹۸ — هستهٔ محاسباتی Aerospace Toolbox، گذر دوم (لاین ۲).

در آغاز این لاین ۴٬۷۴۸ builtin بود و هر سی‌وچهار نام این گام
غایب بودند (`exist` صفر؛ نام‌های گذر نخست گام ۴۲۲ از پیش
بودند و دست نخوردند). این گام می‌سازد: atmoslapse و
atmoscoesa و atmospalt و correctairspeed و alphabeta و
dpressure و rrdelta و rrsigma و rrtheta و angle2quat و
quat2angle و quatdivide و quatmod و quatexp و quatlog و
quatinterp و angle2rod و rod2angle و dcm2rod و rod2dcm و
quat2rod و rod2quat و gravityzonal و gravitycentrifugal و
geocradius و geoc2geod و geod2geoc و lla2ned و ned2lla و
lla2enu و enu2lla و lla2flat و flat2lla و mjuliandate.

قراردادها از صفحه‌های رسمی MathWorks خوانده شد: جو COESA
۱۹۷۶ تا ارتفاع ژئوپتانسیل ۸۴۸۵۲ متر با action پیش‌فرض
Warning و برون‌یابی دمای خطی و فشار لگاریتمی بیرون بازه؛
atmoslapse با ده ورودی موقعیتی و height0 اختیاری و نگهداشت
دما و فشار زیر height0 و بالای تروپوپاز؛ atmospalt وارون
COESA با بازهٔ فشار ۰٫۳۹۶۱ تا ۱۰۱۳۲۵ پاسکال؛
correctairspeed میان TAS و CAS و EAS با روش Equation
(روش TableLookup نقص D1 است)؛ alphabeta و dpressure و
نسبت‌های نسبی rrdelta و rrsigma و rrtheta با مخرج‌های
سطح دریا ۱۰۱۳۲۵ پاسکال و ۱٫۲۲۵ و ۲۸۸٫۱۵ کلوین و فشار و
چگالی و دمای کل ایزنتروپیک؛ کواترنیون اسکالرنخست پسیو
هم‌قرارداد گام ۴۲۲ با دوازده توالی چرخش و quatdivide برابر
q در وارون r و quatmod ریشهٔ جمع مربع‌ها و quatinterp با
slerp و lerp و nlerp؛ بردار اویلر–رودریگز برابر بخش
برداری کواترنیون بر بخش اسکالرش؛ gravityzonal زمین با
درجهٔ پیش‌فرض ۴ و صورت Custom و gravitycentrifugal با
امگای زمین؛ geocradius و geoc2geod و geod2geoc با WGS84
پیش‌فرض و صورت سفارشی (flattening,Re)؛ تبدیل‌های lla و
ned و enu با روش flat یا ellipsoid و lla2flat و flat2lla
با psio درجهٔ ساعت‌گرد از شمال و href مثبت رو به پایین؛ و
mjuliandate از مؤلفه‌های تقویمی یا بردار تاریخ. انحراف‌ها
در fuzz598-fa.md کاتالوگ D1 تا D8 دارند. ثبت با glob
خودکار ext_*.py در mr.py است؛ mr.py و aot.py دست نخوردند
و هیچ نام موجودی override نمی‌شود.
"""

import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    multi_out = H["multi_out"]
    cat = "هوا و فضا"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def need(name, a, lo, hi=None):
        if len(a) < lo or (hi is not None and len(a) > hi):
            err(name, "شمار ورودی‌ها نادرست است")

    def arr(name, v, what="ورودی"):
        a = as_array(v)
        if isinstance(a, str) or not isinstance(a, np.ndarray) \
                or a.dtype == object or a.ndim != 2 \
                or a.size == 0 or np.iscomplexobj(a) \
                or not np.all(np.isfinite(a)):
            err(name, f"{what} آرایهٔ عددی حقیقی متناهی باشد")
        return np.asarray(a, dtype=float)

    def scalar(name, v, what="ورودی"):
        a = arr(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر باشد")
        return float(a.ravel()[0])

    def text_arg(name, v, what="ورودی"):
        t = text_of(v)
        if t is None:
            err(name, f"{what} رشته باشد")
        return t.strip()

    def broadcast(name, *vals):
        try:
            return np.broadcast_arrays(*vals)
        except ValueError:
            err(name, "اندازهٔ ورودی‌ها سازگار نیست")

    def rows3(name, v, what="ورودی"):
        a = arr(name, v, what)
        if a.shape[1] != 3:
            err(name, f"{what} ماتریس m-by-3 باشد")
        return a

    def action_arg(name, v):
        act = text_arg(name, v, "action")
        if act.lower() not in ("warning", "error", "none"):
            err(name, "action یکی از 'Warning' و 'Error' و "
                      "'None' باشد")
        return act.capitalize()

    # ---------- constants ----------
    R_AIR, G0, P_SEA = 287.05287, 9.80665, 101325.0
    RHO_SEA, T_SEA, GAMMA = 1.225, 288.15, 1.4
    A0_SOS = math.sqrt(GAMMA * R_AIR * T_SEA)
    WGS_A, WGS_F = 6378137.0, 1 / 298.257223563
    WGS_B = WGS_A * (1 - WGS_F)
    WGS_E2 = WGS_F * (2 - WGS_F)
    OMEGA_E = 7.292115e-5
    GM_E = 3.986004418e14

    # ---------- atmosphere ----------
    LAYERS = [(0.0, 288.15, -0.0065), (11000.0, 216.65, 0.0),
              (20000.0, 216.65, 0.001), (32000.0, 228.65, 0.0028),
              (47000.0, 270.65, 0.0), (51000.0, 270.65, -0.0028),
              (71000.0, 214.65, -0.002)]

    def coesa_one(h):
        if h < 0.0:
            t = T_SEA - 0.0065 * h
            p = P_SEA * (t / T_SEA) ** (G0 / (R_AIR * 0.0065))
            return t, p
        pb = P_SEA
        for i, (hb, tb, lapse) in enumerate(LAYERS):
            top = LAYERS[i + 1][0] if i + 1 < len(LAYERS) \
                else 84852.0
            hh = min(h, top)
            t = tb + lapse * (hh - hb)
            if lapse == 0.0:
                p = pb * math.exp(-G0 * (hh - hb) / (R_AIR * tb))
            else:
                p = pb * (t / tb) ** (-G0 / (R_AIR * lapse))
            if h <= top:
                return t, p
            pb = p
        # above 84852 m: temperature linear, pressure
        # logarithmic extrapolation of the top layer
        t_top, p_top = t, p
        t = t_top - 0.002 * (h - 84852.0)
        if t <= 0.0:
            t = max(t, 1.0)
        p = p_top * (t / t_top) ** (G0 / (R_AIR * 0.002))
        return t, p

    def atmoscoesa(it, a):
        name = "atmoscoesa"
        need(name, a, 1, 2)
        height = arr(name, a[0], "height")
        action = action_arg(name, a[1]) if len(a) == 2 \
            else "Warning"
        if action == "Error" and (np.any(height < 0.0)
                                  or np.any(height > 84852.0)):
            err(name, "height بیرون بازهٔ [0, 84852] متر است")
        t = np.empty_like(height)
        p = np.empty_like(height)
        for idx in np.ndindex(height.shape):
            t[idx], p[idx] = coesa_one(float(height[idx]))
        rho = p / (R_AIR * t)
        snd = np.sqrt(GAMMA * R_AIR * t)
        return multi_out(it, [t, snd, p, rho])

    def atmoslapse(it, a):
        name = "atmoslapse"
        need(name, a, 10, 11)
        height = arr(name, a[0], "height")
        g, gamma, r_gas, lapse, h_tropo, h_tropopause, \
            rho0, p0, t0 = (scalar(name, v, w) for v, w in zip(
                a[1:10],
                ("g", "heatRatio", "characteristicGasConstant",
                 "lapseRate", "heightTroposphere",
                 "heightTropopause", "density0", "pressure0",
                 "temperature0")))
        height0 = scalar(name, a[10], "height0") \
            if len(a) == 11 else 0.0
        if g <= 0 or gamma <= 1 or r_gas <= 0 or lapse < 0 \
                or rho0 <= 0 or p0 <= 0 or t0 <= 0:
            err(name, "پارامترهای فیزیکی مثبت و heatRatio "
                      "بزرگ‌تر از ۱ باشد")
        if not height0 <= h_tropo <= h_tropopause:
            err(name, "height0 <= heightTroposphere <= "
                      "heightTropopause باشد")

        def lapse_state(h):
            # state in the lapse region, h in [height0, h_tropo]
            t = t0 - lapse * (h - height0)
            if lapse == 0.0:
                p = p0 * math.exp(-g * (h - height0)
                                  / (r_gas * t0))
            else:
                p = p0 * (t / t0) ** (g / (r_gas * lapse))
            return t, p

        t_tropo, p_tropo = lapse_state(h_tropo)
        if t_tropo <= 0:
            err(name, "دمای تروپوسفر نامثبت می‌شود")
        t = np.empty_like(height)
        p = np.empty_like(height)
        for idx in np.ndindex(height.shape):
            h = float(height[idx])
            if h <= height0:
                t[idx], p[idx] = t0, p0
            elif h <= h_tropo:
                t[idx], p[idx] = lapse_state(h)
            elif h <= h_tropopause:
                t[idx] = t_tropo
                p[idx] = p_tropo * math.exp(
                    -g * (h - h_tropo) / (r_gas * t_tropo))
            else:
                t[idx] = t_tropo
                p[idx] = p_tropo * math.exp(
                    -g * (h_tropopause - h_tropo)
                    / (r_gas * t_tropo))
        rho = p / (r_gas * t)
        snd = np.sqrt(gamma * r_gas * t)
        return multi_out(it, [t, snd, p, rho])

    def atmospalt(it, a):
        name = "atmospalt"
        need(name, a, 1, 2)
        pressure = arr(name, a[0], "pressure")
        action = action_arg(name, a[1]) if len(a) == 2 \
            else "Warning"
        if np.any(pressure <= 0):
            err(name, "pressure مثبت باشد")
        if action == "Error" and (np.any(pressure > P_SEA)
                                  or np.any(pressure < 0.3961)):
            err(name, "pressure بیرون بازهٔ [0.3961, 101325] "
                      "پاسکال است")
        out = np.empty_like(pressure)
        for idx in np.ndindex(pressure.shape):
            target = float(pressure[idx])
            lo, hi = -20000.0, 200000.0
            for _ in range(200):
                mid = 0.5 * (lo + hi)
                if coesa_one(mid)[1] > target:
                    lo = mid
                else:
                    hi = mid
            out[idx] = 0.5 * (lo + hi)
        return out

    # ---------- flight parameters ----------
    def _impact_ratio(mach):
        # qc/p for subsonic and supersonic (Rayleigh pitot)
        g = GAMMA
        if mach <= 1.0:
            return (1 + (g - 1) / 2 * mach ** 2) ** (g / (g - 1)) \
                - 1.0
        return (((g + 1) ** 2 * mach ** 2)
                / (4 * g * mach ** 2 - 2 * (g - 1))) ** (g / (g - 1)) \
            * ((1 - g + 2 * g * mach ** 2) / (g + 1)) - 1.0

    def _mach_from_impact(ratio):
        lo, hi = 0.0, 20.0
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            if _impact_ratio(mid) < ratio:
                lo = mid
            else:
                hi = mid
        return 0.5 * (lo + hi)

    def correctairspeed(it, a):
        name = "correctairspeed"
        need(name, a, 5, 6)
        speed = arr(name, a[0], "inputAirspeed")
        sos = arr(name, a[1], "speedOfSound")
        pressure = arr(name, a[2], "pressure0")
        speed, sos, pressure = broadcast(name, speed, sos,
                                         pressure)
        in_type = text_arg(name, a[3],
                           "inputAirspeedType").upper()
        out_type = text_arg(name, a[4],
                            "outputAirspeedType").upper()
        for ty in (in_type, out_type):
            if ty not in ("TAS", "CAS", "EAS"):
                err(name, "نوع سرعت یکی از 'TAS' و 'CAS' و "
                          "'EAS' باشد")
        method = text_arg(name, a[5], "method") \
            if len(a) == 6 else "Equation"
        if method.lower() == "tablelookup":
            err(name, "روش TableLookup ساخته نشده است و عدد "
                      "ساخته نمی‌شود (نقص D1 در fuzz598-fa.md)")
        if method.lower() != "equation":
            err(name, "method یکی از 'Equation' و "
                      "'TableLookup' باشد")
        if np.any(speed < 0) or np.any(sos <= 0) \
                or np.any(pressure <= 0):
            err(name, "سرعت نامنفی و سرعت صوت و فشار مثبت باشد")
        out = np.empty_like(speed)
        for idx in np.ndindex(speed.shape):
            v = float(speed[idx])
            a_snd = float(sos[idx])
            p = float(pressure[idx])
            rho = GAMMA * p / a_snd ** 2
            if in_type == "TAS":
                tas = v
            elif in_type == "EAS":
                tas = v / math.sqrt(rho / RHO_SEA)
            else:
                qc = P_SEA * _impact_ratio(v / A0_SOS)
                tas = _mach_from_impact(qc / p) * a_snd
            if out_type == "TAS":
                out[idx] = tas
            elif out_type == "EAS":
                out[idx] = tas * math.sqrt(rho / RHO_SEA)
            else:
                qc = p * _impact_ratio(tas / a_snd)
                out[idx] = _mach_from_impact(qc / P_SEA) * A0_SOS
        return out

    def alphabeta(it, a):
        name = "alphabeta"
        need(name, a, 1, 1)
        vel = rows3(name, a[0], "velocities")
        speed = np.linalg.norm(vel, axis=1)
        if np.any(speed == 0):
            err(name, "بردار سرعت صفر زاویه ندارد")
        alpha = np.arctan2(vel[:, 2], vel[:, 0]).reshape(-1, 1)
        beta = np.arcsin(np.clip(vel[:, 1] / speed, -1, 1)) \
            .reshape(-1, 1)
        return multi_out(it, [alpha, beta])

    def dpressure(it, a):
        name = "dpressure"
        need(name, a, 2, 2)
        vel = rows3(name, a[0], "velocity")
        rho = arr(name, a[1], "rho").ravel()
        if np.any(rho < 0):
            err(name, "rho نامنفی باشد")
        speed2 = np.sum(vel ** 2, axis=1)
        if rho.size == 1:
            q = 0.5 * rho[0] * speed2
        elif vel.shape[0] == 1:
            q = 0.5 * rho * speed2[0]
        elif rho.size == vel.shape[0]:
            q = 0.5 * rho * speed2
        else:
            err(name, "شمار چگالی‌ها با شمار بردارهای سرعت "
                      "برابر یا یکی تک باشد")
        return q.reshape(-1, 1)

    def _rr(name, a, sea, exponent):
        need(name, a, 3, 3)
        base = arr(name, a[0], "staticValue")
        mach = arr(name, a[1], "mach")
        g = arr(name, a[2], "g")
        base, mach, g = broadcast(name, base, mach, g)
        if np.any(base < 0) or np.any(mach < 0) \
                or np.any(g <= 1):
            err(name, "مقدار ایستا و mach نامنفی و g "
                      "بزرگ‌تر از ۱ باشد")
        factor = 1 + (g - 1) / 2 * mach ** 2
        return (base / sea) * factor ** exponent(g)

    def rrdelta(it, a):
        return _rr("rrdelta", a, P_SEA, lambda g: g / (g - 1))

    def rrsigma(it, a):
        return _rr("rrsigma", a, RHO_SEA, lambda g: 1 / (g - 1))

    def rrtheta(it, a):
        return _rr("rrtheta", a, T_SEA, lambda g: np.ones_like(g))

    # ---------- rotations: angles / quaternions / Rodrigues ----------
    SEQS = ("ZYX", "ZYZ", "ZXY", "ZXZ", "YXZ", "YXY", "YZX",
            "YZY", "XYZ", "XYX", "XZY", "XZX")
    AXIS = {"X": 0, "Y": 1, "Z": 2}

    def seq_arg(name, v):
        seq = text_arg(name, v, "rotationSequence").upper()
        if seq not in SEQS:
            err(name, "rotationSequence یکی از "
                      + " و ".join(f"'{s}'" for s in SEQS)
                      + " باشد")
        return seq

    def passive(axis, ang):
        c, s = math.cos(ang), math.sin(ang)
        if axis == "X":
            return np.array([[1, 0, 0], [0, c, s], [0, -s, c]],
                            dtype=float)
        if axis == "Y":
            return np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]],
                            dtype=float)
        return np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]],
                        dtype=float)

    def dcm_from_angles(angs, seq):
        d = np.eye(3)
        for axis, v in zip(seq, angs):
            d = passive(axis, v) @ d
        return d

    def angles_from_dcm(d, seq):
        i, j = AXIS[seq[0]], AXIS[seq[1]]
        k = 3 - i - j
        perm = [i, j, k]
        eps = 1
        for x in range(3):
            for y in range(x + 1, 3):
                if perm[x] > perm[y]:
                    eps = -eps
        if seq[0] != seq[2]:
            return (math.atan2(-eps * d[k, j], d[k, k]),
                    math.asin(max(-1.0, min(1.0, eps * d[k, i]))),
                    math.atan2(-eps * d[j, i], d[i, i]))
        return (math.atan2(d[i, j], -eps * d[i, k]),
                math.acos(max(-1.0, min(1.0, d[i, i]))),
                math.atan2(d[j, i], eps * d[k, i]))

    def quats(name, v, what="q"):
        q = arr(name, v, what)
        if q.shape[1] != 4:
            err(name, f"{what} ماتریس m-by-4 باشد "
                      "(اسکالر در ستون نخست)")
        return q

    def broadcast_rows(name, x, y):
        if x.shape[0] == y.shape[0]:
            return x, y
        if x.shape[0] == 1:
            return np.repeat(x, y.shape[0], axis=0), y
        if y.shape[0] == 1:
            return x, np.repeat(y, x.shape[0], axis=0)
        err(name, "شمار سطرهای دو ورودی برابر یا یکی "
                  "تک‌سطر باشد")

    def qmul(q, r):
        return np.column_stack([
            q[:, 0] * r[:, 0] - np.sum(q[:, 1:] * r[:, 1:],
                                       axis=1),
            q[:, 0:1] * r[:, 1:] + r[:, 0:1] * q[:, 1:]
            + np.cross(q[:, 1:], r[:, 1:])])

    def qinv_rows(name, q):
        n2 = np.sum(q ** 2, axis=1)
        if np.any(n2 == 0):
            err(name, "کواترنیون صفر وارون ندارد")
        return (q * [1, -1, -1, -1]) / n2.reshape(-1, 1)

    def unit_quats(name, v, what="q"):
        q = quats(name, v, what)
        n = np.linalg.norm(q, axis=1)
        if np.any(n == 0):
            err(name, "کواترنیون صفر مجاز نیست")
        return q / n.reshape(-1, 1)

    def quat_dcm(qn):
        w, x, y, z = qn
        return np.array([
            [1 - 2 * (y * y + z * z), 2 * (x * y + w * z),
             2 * (x * z - w * y)],
            [2 * (x * y - w * z), 1 - 2 * (x * x + z * z),
             2 * (y * z + w * x)],
            [2 * (x * z + w * y), 2 * (y * z - w * x),
             1 - 2 * (x * x + y * y)]])

    def quat_from_dcm(d):
        m = d.T
        tr = np.trace(m)
        if tr > 0:
            s = math.sqrt(tr + 1.0) * 2
            q = np.array([0.25 * s, (m[2, 1] - m[1, 2]) / s,
                          (m[0, 2] - m[2, 0]) / s,
                          (m[1, 0] - m[0, 1]) / s])
        else:
            diag = [m[0, 0], m[1, 1], m[2, 2]]
            i = int(np.argmax(diag))
            j, k = (i + 1) % 3, (i + 2) % 3
            s = math.sqrt(max(0.0, 1.0 + diag[i] - diag[j]
                              - diag[k])) * 2
            if s == 0:
                return None
            q = np.empty(4)
            q[0] = (m[k, j] - m[j, k]) / s
            q[i + 1] = 0.25 * s
            q[j + 1] = (m[j, i] + m[i, j]) / s
            q[k + 1] = (m[k, i] + m[i, k]) / s
        q = q / np.linalg.norm(q)
        if q[0] < 0 or (q[0] == 0 and next(
                (v for v in q[1:] if v != 0), 0) < 0):
            q = -q
        return q

    def angle_inputs(name, a):
        need(name, a, 3, 4)
        angs = [arr(name, v, f"rotationAng{i + 1}")
                for i, v in enumerate(a[:3])]
        if any(v.shape[1] != 1 for v in angs):
            err(name, "هر زاویه بردار ستونی m-by-1 باشد")
        angs = list(broadcast(name, *angs))
        seq = seq_arg(name, a[3]) if len(a) == 4 else "ZYX"
        return angs, seq

    def quat_from_angles(vals, seq):
        # passive DCM P3 P2 P1 (step-422 angle2dcm order)
        # corresponds to q1 (x) q2 (x) q3 with
        # qi = [cos(ai/2), sin(ai/2) e_i]; no sign
        # canonicalisation, as in MATLAB angle2quat.
        qs = []
        for axis, v in zip(seq, vals):
            q = np.zeros((1, 4))
            q[0, 0] = math.cos(v / 2)
            q[0, 1 + AXIS[axis]] = math.sin(v / 2)
            qs.append(q)
        return qmul(qmul(qs[0], qs[1]), qs[2])[0]

    def angle2quat(it, a):
        name = "angle2quat"
        angs, seq = angle_inputs(name, a)
        m = angs[0].shape[0]
        out = np.empty((m, 4))
        for n in range(m):
            vals = [float(v[n, 0]) for v in angs]
            out[n] = quat_from_angles(vals, seq)
        return out

    def quat2angle(it, a):
        name = "quat2angle"
        need(name, a, 1, 2)
        q = unit_quats(name, a[0])
        seq = seq_arg(name, a[1]) if len(a) == 2 else "ZYX"
        out = [np.empty((q.shape[0], 1)) for _ in range(3)]
        for n in range(q.shape[0]):
            vals = angles_from_dcm(quat_dcm(q[n]), seq)
            for i in range(3):
                out[i][n, 0] = vals[i]
        return multi_out(it, out)

    def quatdivide(it, a):
        name = "quatdivide"
        need(name, a, 2, 2)
        q = quats(name, a[0])
        r = quats(name, a[1], "r")
        q, r = broadcast_rows(name, q, r)
        return qmul(q, qinv_rows(name, r))

    def quatmod(it, a):
        name = "quatmod"
        need(name, a, 1, 1)
        q = quats(name, a[0])
        return np.linalg.norm(q, axis=1).reshape(-1, 1)

    def quatexp(it, a):
        name = "quatexp"
        need(name, a, 1, 1)
        q = quats(name, a[0])
        v = q[:, 1:]
        theta = np.linalg.norm(v, axis=1)
        out = np.empty_like(q)
        scale = np.where(theta > 0,
                         np.sin(theta) / np.where(theta > 0,
                                                   theta, 1.0),
                         1.0)
        out[:, 0] = np.exp(q[:, 0]) * np.cos(theta)
        out[:, 1:] = np.exp(q[:, 0]).reshape(-1, 1) \
            * scale.reshape(-1, 1) * v
        return out

    def quatlog(it, a):
        name = "quatlog"
        need(name, a, 1, 1)
        q = quats(name, a[0])
        n = np.linalg.norm(q, axis=1)
        if np.any(n == 0):
            err(name, "کواترنیون صفر لگاریتم ندارد")
        v = q[:, 1:]
        vn = np.linalg.norm(v, axis=1)
        theta = np.arccos(np.clip(q[:, 0] / n, -1, 1))
        scale = np.where(vn > 0,
                         theta / np.where(vn > 0, vn, 1.0), 0.0)
        out = np.empty_like(q)
        out[:, 0] = np.log(n)
        out[:, 1:] = scale.reshape(-1, 1) * v
        return out

    def quatinterp(it, a):
        name = "quatinterp"
        need(name, a, 3, 4)
        p = unit_quats(name, a[0], "p")
        q = unit_quats(name, a[1], "q")
        p, q = broadcast_rows(name, p, q)
        f = arr(name, a[2], "f").ravel()
        if f.size == 1:
            f = np.full(p.shape[0], f[0])
        elif p.shape[0] == 1 and f.size > 1:
            p = np.repeat(p, f.size, axis=0)
            q = np.repeat(q, f.size, axis=0)
        elif f.size != p.shape[0]:
            err(name, "شمار f با شمار سطرهای p و q برابر "
                      "یا یکی تک باشد")
        method = text_arg(name, a[3], "method").lower() \
            if len(a) == 4 else "slerp"
        if method not in ("slerp", "lerp", "nlerp"):
            err(name, "method یکی از 'slerp' و 'lerp' و "
                      "'nlerp' باشد")
        out = np.empty_like(p)
        for n in range(p.shape[0]):
            pn, qn, fn = p[n], q[n].copy(), float(f[n])
            if method == "lerp":
                out[n] = (1 - fn) * pn + fn * qn
                continue
            dot = float(np.dot(pn, qn))
            if dot < 0:
                qn = -qn
                dot = -dot
            if method == "nlerp" or dot > 0.999999:
                r = (1 - fn) * pn + fn * qn
                rn = np.linalg.norm(r)
                if rn == 0:
                    err(name, "درون‌یابی به کواترنیون صفر "
                              "می‌رسد")
                out[n] = r / rn
            else:
                omega = math.acos(max(-1.0, min(1.0, dot)))
                out[n] = (math.sin((1 - fn) * omega) * pn
                          + math.sin(fn * omega) * qn) \
                    / math.sin(omega)
        return out

    def rods(name, v):
        r = arr(name, v, "rod")
        if r.shape[1] != 3:
            err(name, "rod ماتریس m-by-3 باشد")
        return r

    def rod_from_quat(name, q):
        if np.any(q[:, 0] == 0):
            err(name, "چرخش ۱۸۰ درجه بردار رودریگز متناهی "
                      "ندارد (نقص D4 در fuzz598-fa.md)")
        return q[:, 1:] / q[:, 0:1]

    def quat_from_rod(r):
        q = np.column_stack([np.ones(r.shape[0]), r])
        return q / np.linalg.norm(q, axis=1).reshape(-1, 1)

    def angle2rod(it, a):
        name = "angle2rod"
        angs, seq = angle_inputs(name, a)
        m = angs[0].shape[0]
        q = np.empty((m, 4))
        for n in range(m):
            vals = [float(v[n, 0]) for v in angs]
            q[n] = quat_from_angles(vals, seq)
        return rod_from_quat(name, q)

    def rod2angle(it, a):
        name = "rod2angle"
        need(name, a, 1, 2)
        q = quat_from_rod(rods(name, a[0]))
        seq = seq_arg(name, a[1]) if len(a) == 2 else "ZYX"
        out = [np.empty((q.shape[0], 1)) for _ in range(3)]
        for n in range(q.shape[0]):
            vals = angles_from_dcm(quat_dcm(q[n]), seq)
            for i in range(3):
                out[i][n, 0] = vals[i]
        return multi_out(it, out)

    def dcm_pages(name, v):
        raw = as_array(v)
        if isinstance(raw, str) \
                or not isinstance(raw, np.ndarray) \
                or raw.dtype == object or np.iscomplexobj(raw) \
                or not np.all(np.isfinite(raw)) \
                or raw.shape[:2] != (3, 3) \
                or raw.ndim not in (2, 3):
            err(name, "dcm ماتریس 3-by-3 یا 3-by-3-by-m "
                      "حقیقی متناهی باشد")
        d = np.asarray(raw, dtype=float)
        return d.reshape(3, 3, 1) if d.ndim == 2 else d

    def dcm2rod(it, a):
        name = "dcm2rod"
        need(name, a, 1, 1)
        d = dcm_pages(name, a[0])
        q = np.empty((d.shape[2], 4))
        for n in range(d.shape[2]):
            qq = quat_from_dcm(d[:, :, n])
            if qq is None:
                err(name, "dcm ماتریس چرخش نیست")
            q[n] = qq
        return rod_from_quat(name, q)

    def rod2dcm(it, a):
        name = "rod2dcm"
        need(name, a, 1, 1)
        q = quat_from_rod(rods(name, a[0]))
        out = np.empty((3, 3, q.shape[0]))
        for n in range(q.shape[0]):
            out[:, :, n] = quat_dcm(q[n])
        return out

    def quat2rod(it, a):
        name = "quat2rod"
        need(name, a, 1, 1)
        return rod_from_quat(name, quats(name, a[0]))

    def rod2quat(it, a):
        name = "rod2quat"
        need(name, a, 1, 1)
        return quat_from_rod(rods(name, a[0]))

    # ---------- gravity / geodesy ----------
    EARTH_J = [1.08262668e-3, -2.53265648e-6, -1.61962159e-6]

    def legendre(n, s):
        if n == 2:
            return 0.5 * (3 * s * s - 1), 3 * s
        if n == 3:
            return 0.5 * (5 * s ** 3 - 3 * s), \
                0.5 * (15 * s * s - 3)
        return (35 * s ** 4 - 30 * s * s + 3) / 8, \
            (140 * s ** 3 - 60 * s) / 8

    def gravityzonal(it, a):
        name = "gravityzonal"
        need(name, a, 1, 6)
        pos = rows3(name, a[0], "planetCoord")
        rest = list(a[1:])
        action = "Warning"
        if rest and text_of(rest[-1]) is not None \
                and text_of(rest[-1]).strip().lower() in (
                        "warning", "error", "none"):
            action = action_arg(name, rest.pop())
        re, gm, jvals = WGS_A, GM_E, list(EARTH_J)
        if rest and text_of(rest[0]) is not None:
            model = text_arg(name, rest.pop(0), "planetModel")
            if model.lower() == "custom":
                if len(rest) != 3:
                    err(name, "صورت Custom سه ورودی Re و GM و "
                              "zonalHarmonicCoeff می‌خواهد")
                re = scalar(name, rest[0], "Re")
                gm = scalar(name, rest[1], "planetaryGravitional")
                jvals = arr(name, rest[2],
                            "zonalHarmonicCoeff").ravel().tolist()
                if not 1 <= len(jvals) <= 3:
                    err(name, "zonalHarmonicCoeff یک تا سه "
                              "ضریب J2 تا J4 باشد")
                rest = []
            elif model.lower() == "earth":
                pass
            else:
                err(name, f"مدل سیاره‌ای «{model}» ساخته نشده "
                          "است و عدد ساخته نمی‌شود (نقص D2 در "
                          "fuzz598-fa.md)")
        if rest:
            degree = scalar(name, rest.pop(0),
                            "degreeGravityModel")
            if degree != int(degree) or not 2 <= degree <= 4:
                err(name, "degreeGravityModel یکی از ۲ و ۳ و "
                          "۴ باشد")
            jvals = jvals[:int(degree) - 1]
        if rest:
            err(name, "ورودی اضافه داده شده است")
        if re <= 0 or gm <= 0:
            err(name, "Re و GM مثبت باشد")
        r = np.linalg.norm(pos, axis=1)
        if np.any(r == 0):
            err(name, "planetCoord صفر نباشد")
        if action == "Error" and np.any(r < re):
            err(name, "planetCoord زیر سطح سیاره است")
        out = -gm * pos / (r ** 3).reshape(-1, 1)
        s = pos[:, 2] / r
        for k, jn in enumerate(jvals):
            n = k + 2
            pn, dpn = legendre(n, s)
            # U_n = -GM Jn Re^n r^-(n+1) Pn(z/r); gravity
            # is grad(U) with U_central = GM/r.
            coeff = -gm * jn * re ** n
            radial = coeff * (-(n + 1)) * pn \
                / r ** (n + 2)
            ds = coeff * dpn / r ** (n + 1)
            grad = radial.reshape(-1, 1) * (pos / r.reshape(-1, 1)) \
                + ds.reshape(-1, 1) * np.column_stack([
                    -pos[:, 2] * pos[:, 0] / r ** 3,
                    -pos[:, 2] * pos[:, 1] / r ** 3,
                    (r ** 2 - pos[:, 2] ** 2) / r ** 3])
            out = out + grad
        return multi_out(it, [out[:, 0:1], out[:, 1:2],
                              out[:, 2:3]])

    def gravitycentrifugal(it, a):
        name = "gravitycentrifugal"
        need(name, a, 1, 3)
        pos = rows3(name, a[0], "planetCoord")
        omega = OMEGA_E
        rest = list(a[1:])
        if rest and text_of(rest[-1]) is not None \
                and text_of(rest[-1]).strip().lower() in (
                        "warning", "error", "none"):
            action_arg(name, rest.pop())
        if rest:
            model = text_arg(name, rest.pop(0), "planetModel")
            if model.lower() == "custom":
                if len(rest) != 1:
                    err(name, "صورت Custom نرخ چرخش سیاره را "
                              "می‌خواهد")
                omega = scalar(name, rest.pop(0),
                               "planetRotationRate")
            elif model.lower() != "earth":
                err(name, f"مدل سیاره‌ای «{model}» ساخته نشده "
                          "است و عدد ساخته نمی‌شود (نقص D2 در "
                          "fuzz598-fa.md)")
        if rest:
            err(name, "ورودی اضافه داده شده است")
        out = omega ** 2 * np.column_stack(
            [pos[:, 0], pos[:, 1], np.zeros(pos.shape[0])])
        return multi_out(it, [out[:, 0:1], out[:, 1:2],
                              out[:, 2:3]])

    def ellipsoid_params(name, rest):
        # [] -> WGS84; ['WGS84'] -> WGS84; [f, Re] -> custom
        if not rest:
            return WGS_F, WGS_A
        if text_of(rest[0]) is not None:
            model = text_arg(name, rest[0], "model")
            if model.lower() != "wgs84" or len(rest) != 1:
                err(name, "مدل بیضوی فقط 'WGS84' یا صورت "
                          "سفارشی (flattening,Re) است")
            return WGS_F, WGS_A
        if len(rest) != 2:
            err(name, "صورت سفارشی flattening و Re می‌خواهد")
        f = scalar(name, rest[0], "flattening")
        re = scalar(name, rest[1], "Re")
        if not 0 <= f < 1 or re <= 0:
            err(name, "flattening در [0,1) و Re مثبت باشد")
        return f, re

    def geocradius(it, a):
        name = "geocradius"
        need(name, a, 1, 3)
        lat = arr(name, a[0], "geocentricLatitude")
        f, re = ellipsoid_params(name, list(a[1:]))
        b = re * (1 - f)
        phi = np.radians(lat)
        c, s = np.cos(phi), np.sin(phi)
        return np.sqrt(((re ** 2 * c) ** 2 + (b ** 2 * s) ** 2)
                       / ((re * c) ** 2 + (b * s) ** 2))

    def _ecef_from_geodetic(lat_deg, lon_deg, h, f, re):
        e2 = f * (2 - f)
        phi, lam = math.radians(lat_deg), math.radians(lon_deg)
        n = re / math.sqrt(1 - e2 * math.sin(phi) ** 2)
        return np.array([(n + h) * math.cos(phi) * math.cos(lam),
                         (n + h) * math.cos(phi) * math.sin(lam),
                         (n * (1 - e2) + h) * math.sin(phi)])

    def _geodetic_from_ecef(xyz, f, re):
        e2 = f * (2 - f)
        x, y, z = xyz
        lon = math.atan2(y, x)
        p = math.hypot(x, y)
        lat = math.atan2(z, p * (1 - e2)) if p > 0 \
            else math.copysign(math.pi / 2, z)
        for _ in range(100):
            n = re / math.sqrt(1 - e2 * math.sin(lat) ** 2)
            h = p / math.cos(lat) - n if abs(math.cos(lat)) > 1e-12 \
                else abs(z) - re * (1 - f)
            new = math.atan2(z, p * (1 - e2 * n / (n + h))) \
                if p > 0 else lat
            if abs(new - lat) < 1e-14:
                lat = new
                break
            lat = new
        n = re / math.sqrt(1 - e2 * math.sin(lat) ** 2)
        h = p / math.cos(lat) - n if abs(math.cos(lat)) > 1e-12 \
            else abs(z) - re * (1 - f)
        return math.degrees(lat), math.degrees(lon), h

    def geoc2geod(it, a):
        name = "geoc2geod"
        need(name, a, 2, 4)
        lat = arr(name, a[0], "geocentricLatitude")
        radii = arr(name, a[1], "radii")
        lat, radii = broadcast(name, lat, radii)
        if np.any(radii <= 0):
            err(name, "radii مثبت باشد")
        f, re = ellipsoid_params(name, list(a[2:]))
        gd = np.empty_like(lat)
        height = np.empty_like(lat)
        for idx in np.ndindex(lat.shape):
            phi_c = math.radians(float(lat[idx]))
            r = float(radii[idx])
            xyz = np.array([r * math.cos(phi_c), 0.0,
                            r * math.sin(phi_c)])
            gd[idx], _, height[idx] = _geodetic_from_ecef(
                xyz, f, re)
        return multi_out(it, [gd, height])

    def geod2geoc(it, a):
        name = "geod2geoc"
        need(name, a, 2, 4)
        lat = arr(name, a[0], "geodeticLatitude")
        height = arr(name, a[1], "height")
        lat, height = broadcast(name, lat, height)
        f, re = ellipsoid_params(name, list(a[2:]))
        gc = np.empty_like(lat)
        radii = np.empty_like(lat)
        for idx in np.ndindex(lat.shape):
            xyz = _ecef_from_geodetic(float(lat[idx]), 0.0,
                                      float(height[idx]),
                                      f, re)
            radii[idx] = np.linalg.norm(xyz)
            gc[idx] = math.degrees(math.atan2(
                xyz[2], math.hypot(xyz[0], xyz[1])))
        return multi_out(it, [gc, radii])

    # ---------- local coordinates ----------
    def radii_curvature(lat_deg):
        phi = math.radians(lat_deg)
        denom = 1 - WGS_E2 * math.sin(phi) ** 2
        rn = WGS_A / math.sqrt(denom)
        rm = WGS_A * (1 - WGS_E2) / denom ** 1.5
        return rm, rn

    def lla_rows(name, v, what):
        a = rows3(name, v, what)
        if np.any(np.abs(a[:, 0]) > 90):
            err(name, f"عرض جغرافیایی {what} در [-90, 90] "
                      "درجه باشد")
        return a

    def local_method(name, a, idx):
        need(name, a, idx + 1, idx + 1)
        method = text_arg(name, a[idx], "method").lower()
        if method not in ("flat", "ellipsoid"):
            err(name, "method یکی از 'flat' و 'ellipsoid' باشد")
        return method

    def _lla_to_local(name, a, enu):
        lla = lla_rows(name, a[0], "lla")
        lla0 = lla_rows(name, a[1], "lla0")
        lla, lla0 = broadcast_rows(name, lla, lla0)
        method = local_method(name, a, 2)
        out = np.empty_like(lla)
        for n in range(lla.shape[0]):
            lat, lon, alt = lla[n]
            lat0, lon0, alt0 = lla0[n]
            if method == "ellipsoid":
                d = _ecef_from_geodetic(lat, lon, alt,
                                        WGS_F, WGS_A) \
                    - _ecef_from_geodetic(lat0, lon0, alt0,
                                          WGS_F, WGS_A)
                phi, lam = math.radians(lat0), math.radians(lon0)
                north = np.array([-math.sin(phi) * math.cos(lam),
                                  -math.sin(phi) * math.sin(lam),
                                  math.cos(phi)])
                east = np.array([-math.sin(lam), math.cos(lam), 0])
                up = np.array([math.cos(phi) * math.cos(lam),
                               math.cos(phi) * math.sin(lam),
                               math.sin(phi)])
                n_e_u = np.array([d @ north, d @ east, d @ up])
            else:
                rm, rn = radii_curvature(lat0)
                dlon = (lon - lon0 + 180) % 360 - 180
                n_e_u = np.array([
                    math.radians(lat - lat0) * rm,
                    math.radians(dlon) * rn
                    * math.cos(math.radians(lat0)),
                    alt - alt0])
            out[n] = [n_e_u[1], n_e_u[0], n_e_u[2]] if enu \
                else [n_e_u[0], n_e_u[1], -n_e_u[2]]
        return out

    def _local_to_lla(name, a, enu):
        xyz = rows3(name, a[0], "xyz")
        lla0 = lla_rows(name, a[1], "lla0")
        xyz, lla0 = broadcast_rows(name, xyz, lla0)
        method = local_method(name, a, 2)
        out = np.empty_like(xyz)
        for n in range(xyz.shape[0]):
            lat0, lon0, alt0 = lla0[n]
            if enu:
                n_e_u = np.array([xyz[n, 1], xyz[n, 0], xyz[n, 2]])
            else:
                n_e_u = np.array([xyz[n, 0], xyz[n, 1], -xyz[n, 2]])
            if method == "ellipsoid":
                phi, lam = math.radians(lat0), math.radians(lon0)
                north = np.array([-math.sin(phi) * math.cos(lam),
                                  -math.sin(phi) * math.sin(lam),
                                  math.cos(phi)])
                east = np.array([-math.sin(lam), math.cos(lam), 0])
                up = np.array([math.cos(phi) * math.cos(lam),
                               math.cos(phi) * math.sin(lam),
                               math.sin(phi)])
                ecef = _ecef_from_geodetic(lat0, lon0, alt0,
                                           WGS_F, WGS_A) \
                    + n_e_u[0] * north + n_e_u[1] * east \
                    + n_e_u[2] * up
                out[n] = _geodetic_from_ecef(ecef, WGS_F, WGS_A)
            else:
                rm, rn = radii_curvature(lat0)
                lat = lat0 + math.degrees(n_e_u[0] / rm)
                lon = lon0 + math.degrees(
                    n_e_u[1] / (rn * math.cos(math.radians(lat0))))
                out[n] = [lat, lon, alt0 + n_e_u[2]]
        return out

    def lla2ned(it, a):
        return _lla_to_local("lla2ned", a, enu=False)

    def ned2lla(it, a):
        return _local_to_lla("ned2lla", a, enu=False)

    def lla2enu(it, a):
        return _lla_to_local("lla2enu", a, enu=True)

    def enu2lla(it, a):
        return _local_to_lla("enu2lla", a, enu=True)

    def flat_params(name, a, idx):
        # llo, psio, href, [model | flattening, Re]
        need(name, a, idx + 3, idx + 5)
        llo = arr(name, a[idx], "llo").ravel()
        if llo.size != 2 or abs(llo[0]) > 90:
            err(name, "llo بردار [lat0 lon0] درجه باشد")
        psio = scalar(name, a[idx + 1], "psio")
        href = scalar(name, a[idx + 2], "href")
        f, re = ellipsoid_params(name, list(a[idx + 3:]))
        return llo, math.radians(psio), href, f, re

    def lla2flat(it, a):
        name = "lla2flat"
        lla = lla_rows(name, a[0], "lla") if a else \
            err(name, "ورودی نیست")
        llo, psi, href, f, re = flat_params(name, a, 1)
        e2 = f * (2 - f)
        phi0 = math.radians(llo[0])
        denom = 1 - e2 * math.sin(phi0) ** 2
        rn = re / math.sqrt(denom)
        rm = re * (1 - e2) / denom ** 1.5
        out = np.empty_like(lla)
        for n in range(lla.shape[0]):
            lat, lon, alt = lla[n]
            dlon = (lon - llo[1] + 180) % 360 - 180
            north = math.radians(lat - llo[0]) * rm
            east = math.radians(dlon) * rn * math.cos(phi0)
            out[n] = [north * math.cos(psi) + east * math.sin(psi),
                      -north * math.sin(psi) + east * math.cos(psi),
                      -alt - href]
        return out

    def flat2lla(it, a):
        name = "flat2lla"
        pos = rows3(name, a[0], "flatearth_pos") if a else \
            err(name, "ورودی نیست")
        llo, psi, href, f, re = flat_params(name, a, 1)
        e2 = f * (2 - f)
        phi0 = math.radians(llo[0])
        denom = 1 - e2 * math.sin(phi0) ** 2
        rn = re / math.sqrt(denom)
        rm = re * (1 - e2) / denom ** 1.5
        out = np.empty_like(pos)
        for n in range(pos.shape[0]):
            x, y, z = pos[n]
            north = x * math.cos(psi) - y * math.sin(psi)
            east = x * math.sin(psi) + y * math.cos(psi)
            out[n] = [llo[0] + math.degrees(north / rm),
                      llo[1] + math.degrees(
                          east / (rn * math.cos(phi0))),
                      -z - href]
        return out

    # ---------- modified Julian date ----------
    def mjuliandate(it, a):
        name = "mjuliandate"
        need(name, a, 1, 6)
        if len(a) == 1:
            vec = arr(name, a[0], "dateVector")
            if vec.shape[1] not in (3, 6):
                err(name, "dateVector ماتریس m-by-3 یا m-by-6 "
                          "باشد (نقص D5 در fuzz598-fa.md)")
            cols = [vec[:, i] for i in range(vec.shape[1])]
        elif len(a) in (3, 6):
            cols = [arr(name, v, w).ravel() for v, w in zip(
                a, ("year", "month", "day", "hour", "minute",
                    "second"))]
        else:
            err(name, "سه یا شش مؤلفهٔ تقویمی یا یک بردار "
                      "تاریخ باشد")
        cols = list(broadcast(name, *[c.reshape(-1, 1)
                                      for c in cols]))
        cols = [c.ravel() for c in cols]
        while len(cols) < 6:
            cols.append(np.zeros_like(cols[0]))
        year, month, day, hour, minute, second = cols
        if np.any(year <= 0) or np.any(month < 1) \
                or np.any(month > 12) or np.any(day < 1) \
                or np.any(day > 31) or np.any(hour < 0) \
                or np.any(hour >= 24) or np.any(minute < 0) \
                or np.any(minute >= 60) or np.any(second < 0) \
                or np.any(second >= 60):
            err(name, "مؤلفه‌های تقویمی در بازهٔ معتبر باشند")
        out = np.empty_like(year)
        for n in range(year.size):
            y, m, d = int(year[n]), int(month[n]), int(day[n])
            if m <= 2:
                y -= 1
                m += 12
            aa = y // 100
            bb = 2 - aa + aa // 4
            jd = (math.floor(365.25 * (y + 4716))
                  + math.floor(30.6001 * (m + 1)) + d + bb
                  - 1524.5
                  + (hour[n] + minute[n] / 60
                     + second[n] / 3600) / 24)
            out[n] = jd - 2400000.5
        return out.reshape(-1, 1)

    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("atmoslapse", atmoslapse,
        "[T,a,P,rho] = atmoslapse(height,g,heatRatio,"
        "characteristicGasConstant,lapseRate,"
        "heightTroposphere,heightTropopause,density0,"
        "pressure0,temperature0)\nجو نرخ افت سفارشی؛ دما و "
        "فشار زیر height0 و بالای تروپوپاز نگه داشته می‌شود "
        "و چگالی و سرعت صوت از گاز کامل است.\n"
        "مثال: [T,a,P,rho]=atmoslapse(1000,9.80665,1.4,"
        "287.0531,0.0065,11000,20000,1.225,101325,288.15); "
        "s=T", (-1, 4))
    reg("atmoscoesa", atmoscoesa,
        "[T,a,P,rho] = atmoscoesa(height,action)\nجو "
        "COESA ۱۹۷۶ بر حسب ارتفاع ژئوپتانسیل متر تا ۸۴۸۵۲؛ "
        "action پیش‌فرض 'Warning' و 'Error' بیرون بازه خطا "
        "می‌دهد.\nمثال: [T,a,P,rho]=atmoscoesa(1000); s=T",
        (-1, 4))
    reg("atmospalt", atmospalt,
        "h = atmospalt(pressure,action)\nارتفاع فشاری "
        "COESA از فشار محیط پاسکال؛ action پیش‌فرض "
        "'Warning' است.\nمثال: s=atmospalt(101325)")
    reg("correctairspeed", correctairspeed,
        "out = correctairspeed(input,speedOfSound,pressure0,"
        "'TAS','EAS','Equation')\nتبدیل میان TAS و CAS و "
        "EAS با فشار ضربه‌ای ایزنتروپیک و پیتوت رایلی "
        "فراصوت؛ روش TableLookup نقص D1 است.\n"
        "مثال: s=correctairspeed(100,336.4,89874.6,'TAS',"
        "'EAS')")
    reg("alphabeta", alphabeta,
        "[alpha,beta] = alphabeta(velocities)\nزاویهٔ حمله "
        "و لغزش جانبی رادیان از بردار سرعت بدنه m-by-3.\n"
        "مثال: [alpha,beta]=alphabeta([84.3905 33.7562 "
        "10.1269]); s=alpha", (-1, 2))
    reg("dpressure", dpressure,
        "q = dpressure(velocity,rho)\nفشار دینامیکی "
        "نصف rho در مربع سرعت.\n"
        "مثال: s=dpressure([25.7222 10.2889 3.0867],1.225)")
    reg("rrdelta", rrdelta,
        "d = rrdelta(p0,mach,g)\nنسبت فشار کل به فشار "
        "سطح دریا ۱۰۱۳۲۵ پاسکال.\n"
        "مثال: s=rrdelta(101325,0.5,1.4)")
    reg("rrsigma", rrsigma,
        "s = rrsigma(rho,mach,g)\nنسبت چگالی کل به چگالی "
        "سطح دریا ۱٫۲۲۵.\nمثال: s=rrsigma(1.225,0.5,1.4)")
    reg("rrtheta", rrtheta,
        "th = rrtheta(t0,mach,g)\nنسبت دمای کل کلوین به "
        "دمای سطح دریا ۲۸۸٫۱۵.\n"
        "مثال: s=rrtheta(288.15,0.5,1.4)")
    reg("angle2quat", angle2quat,
        "q = angle2quat(ang1,ang2,ang3,sequence)\n"
        "کواترنیون اسکالرنخست پسیو از زاویه‌های چرخش "
        "رادیان؛ توالی پیش‌فرض 'ZYX' است.\n"
        "مثال: q=angle2quat(0.3,0.2,0.1); s=q(1)")
    reg("quat2angle", quat2angle,
        "[ang1,ang2,ang3] = quat2angle(q,sequence)\n"
        "زاویه‌های چرخش رادیان از کواترنیون اسکالرنخست؛ "
        "توالی پیش‌فرض 'ZYX' و ورودی نرمال می‌شود.\n"
        "مثال: [yaw,pitch,roll]=quat2angle([1 0 1 0]); "
        "s=pitch", (-1, 3))
    reg("quatdivide", quatdivide,
        "qd = quatdivide(q,r)\nتقسیم کواترنیون: q در "
        "وارون r.\nمثال: s=quatdivide([1 0 1 0],[1 0 0 0]); "
        "s=s(1)")
    reg("quatmod", quatmod,
        "m = quatmod(q)\nمدول کواترنیون، ریشهٔ جمع "
        "مربع‌ها.\nمثال: s=quatmod([1 2 2 4])")
    reg("quatexp", quatexp,
        "qe = quatexp(q)\nنمایی کواترنیون اسکالرنخست.\n"
        "مثال: q=quatexp([0 0.1 0.2 0.3]); s=q(1)")
    reg("quatlog", quatlog,
        "ql = quatlog(q)\nلگاریتم طبیعی کواترنیون "
        "اسکالرنخست.\nمثال: q=quatlog([1 0 1 0]); s=q(2)")
    reg("quatinterp", quatinterp,
        "qi = quatinterp(p,q,f,method)\nدرون‌یابی "
        "کواترنیون با method از 'slerp' (پیش‌فرض) و "
        "'lerp' و 'nlerp'.\n"
        "مثال: q=quatinterp([1 0 0 0],[0.7071 0 0 0.7071],"
        "0.5); s=q(1)")
    reg("angle2rod", angle2rod,
        "rod = angle2rod(ang1,ang2,ang3,sequence)\nبردار "
        "اویلر–رودریگز از زاویه‌های چرخش؛ توالی پیش‌فرض "
        "'ZYX' است.\nمثال: r=angle2rod(0.7854,0.1,0); s=r(3)")
    reg("rod2angle", rod2angle,
        "[ang1,ang2,ang3] = rod2angle(rod,sequence)\n"
        "زاویه‌های چرخش از بردار اویلر–رودریگز.\n"
        "مثال: [yaw,pitch,roll]=rod2angle([0.1 0.2 -0.1]); "
        "s=yaw", (-1, 3))
    reg("dcm2rod", dcm2rod,
        "rod = dcm2rod(dcm)\nبردار اویلر–رودریگز از "
        "ماتریس کسینوس جهت 3-by-3 یا 3-by-3-by-m.\n"
        "مثال: r=dcm2rod(eye(3)); s=r(1)")
    reg("rod2dcm", rod2dcm,
        "dcm = rod2dcm(rod)\nماتریس کسینوس جهت پسیو از "
        "بردار اویلر–رودریگز.\n"
        "مثال: d=rod2dcm([0.1 0.2 -0.1]); s=d(1,1)")
    reg("quat2rod", quat2rod,
        "rod = quat2rod(q)\nبردار اویلر–رودریگز: بخش "
        "برداری کواترنیون بر بخش اسکالر.\n"
        "مثال: r=quat2rod([-0.7071 0 0.7071 0]); s=r(2)")
    reg("rod2quat", rod2quat,
        "q = rod2quat(rod)\nکواترنیون اسکالرنخست از بردار "
        "اویلر–رودریگز.\n"
        "مثال: q=rod2quat([0.1 0.2 -0.1]); s=q(1)")
    reg("gravityzonal", gravityzonal,
        "[gx,gy,gz] = gravityzonal(planetCoord,planetModel,"
        "degree)\nگرانش هارمونیک منطقه‌ای زمین درجهٔ "
        "پیش‌فرض ۴ در مختصات مرکزثابت سیاره متر؛ صورت "
        "'Custom' با Re و GM و ضرایب J است و مدل‌های "
        "دیگر نقص D2 است.\n"
        "مثال: [gx,gy,gz]=gravityzonal([6378137 0 0]); s=gx",
        (-1, 3))
    reg("gravitycentrifugal", gravitycentrifugal,
        "[gx,gy,gz] = gravitycentrifugal(planetCoord)\n"
        "اثر گریزازمرکز چرخش زمین در مختصات مرکزثابت "
        "سیاره متر؛ مدل‌های دیگر نقص D2 است.\n"
        "مثال: [gx,gy,gz]=gravitycentrifugal([6378137 0 0]); "
        "s=gx", (-1, 3))
    reg("geocradius", geocradius,
        "r = geocradius(geocentricLatitude,model)\nشعاع "
        "ژئوسنتریک بیضوی WGS84 بر حسب عرض ژئوسنتریک "
        "درجه.\nمثال: s=geocradius(45)")
    reg("geoc2geod", geoc2geod,
        "[lat,height] = geoc2geod(geocentricLatitude,radii,"
        "model)\nعرض ژئودتیک درجه و ارتفاع بیضوی از عرض "
        "ژئوسنتریک و شعاع متر؛ صورت سفارشی (flattening,Re) "
        "نیز هست.\n"
        "مثال: [gd,h]=geoc2geod(45,6379136); s=gd", (-1, 2))
    reg("geod2geoc", geod2geoc,
        "[lat,radii] = geod2geoc(geodeticLatitude,height,"
        "model)\nعرض ژئوسنتریک درجه و شعاع متر از عرض "
        "ژئودتیک و ارتفاع بیضوی.\n"
        "مثال: [gc,r]=geod2geoc(45,1000); s=gc", (-1, 2))
    reg("lla2ned", lla2ned,
        "xyzNED = lla2ned(lla,lla0,method)\nتبدیل مختصات "
        "ژئودتیک [lat lon alt] درجه و متر به شمال-شرق-"
        "پایین محلی؛ method از 'flat' و 'ellipsoid' است.\n"
        "مثال: p=lla2ned([46 8 1000],[46 8 0],'ellipsoid'); "
        "s=p(3)")
    reg("ned2lla", ned2lla,
        "lla = ned2lla(xyzNED,lla0,method)\nتبدیل شمال-"
        "شرق-پایین محلی به مختصات ژئودتیک.\n"
        "مثال: p=ned2lla([0 0 -1000],[46 8 0],'ellipsoid'); "
        "s=p(3)")
    reg("lla2enu", lla2enu,
        "xyzENU = lla2enu(lla,lla0,method)\nتبدیل مختصات "
        "ژئودتیک به شرق-شمال-بالا محلی؛ method از 'flat' "
        "و 'ellipsoid' است (نقص D6).\n"
        "مثال: p=lla2enu([46 8 1000],[46 8 0],'ellipsoid'); "
        "s=p(3)")
    reg("enu2lla", enu2lla,
        "lla = enu2lla(xyzENU,lla0,method)\nتبدیل شرق-"
        "شمال-بالا محلی به مختصات ژئودتیک.\n"
        "مثال: p=enu2lla([0 0 1000],[46 8 0],'ellipsoid'); "
        "s=p(3)")
    reg("lla2flat", lla2flat,
        "p = lla2flat(lla,llo,psio,href)\nموقعیت زمین "
        "تخت از مختصات ژئودتیک؛ psio درجهٔ ساعت‌گرد از "
        "شمال و href مثبت رو به پایین است.\n"
        "مثال: p=lla2flat([0.1 44.95 1000],[0 45],5,-100); "
        "s=p(1)")
    reg("flat2lla", flat2lla,
        "lla = flat2lla(p,llo,psio,href)\nمختصات ژئودتیک "
        "از موقعیت زمین تخت.\n"
        "مثال: p=flat2lla([1000 2000 -1000],[0 45],5,-100); "
        "s=p(3)")
    reg("mjuliandate", mjuliandate,
        "mjd = mjuliandate(year,month,day,hour,minute,"
        "second)\nتاریخ ژولیانی اصلاح‌شده از مؤلفه‌های "
        "تقویمی یا بردار تاریخ؛ صورت رشته‌ای نقص D5 است.\n"
        "مثال: s=mjuliandate(2024,6,15,12,0,0)")
    return S
