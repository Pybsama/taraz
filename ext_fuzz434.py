"""گام ۴۳۴ — نام‌های نبودهٔ خانوادهٔ Robotics System Toolbox،
تبدیل‌های چرخش و همگن (Lane 2).

شاهد (fuzz434_robot.py، سه بذر 434434 و 2718 و 42): فازینگ
دیفرانسیلی گذر نخست این خانواده در برابر قرارداد مستند
MathWorks (ترتیب کواترنیون [w x y z]، محور واحد در axang
‏n-by-4 با زاویهٔ رادیانی، eul ‏n-by-3، rotm ‏3-by-3-by-n،
tform ‏4-by-4-by-n در صورت premultiply، صورت‌های دوبعدی
trvec و rotm و tform، مثال‌های عددی axang2quat و axang2rotm
و quat2axang و rotm2axang و trvec2tform) و مرجع مستقل
scipy.spatial.transform.Rotation. مجموعهٔ توالی مستند:
'ZYX' (پیش‌فرض) و 'ZYZ' و 'XYZ' برای eul2rotm و rotm2eul
و eul2quat، و هر ۱۲ توالی برای quat2eul از R2024b (یادداشت
انتشار Navigation Toolbox)؛ از این رو quat2eul هر ۱۲ توالی
را می‌پذیرد و سه تای دیگر مثلاً 'ZXY' را رد می‌کنند. پیش
از این گام هر ۱۴ نام زیر غایب بودند (exist صفر، builtin
۳۲۹۰) و این ماژول همان‌ها را واقعی می‌سازد و نام موجودی را
override نمی‌کند: eul2rotm و rotm2eul و axang2rotm و
rotm2axang و quat2rotm و rotm2quat و eul2quat و quat2eul و
axang2quat و quat2axang و trvec2tform و tform2trvec و
rotm2tform و tform2rotm. نام‌های کواترنیون Aerospace
(quatmultiply و مانندش) از پیش بودند و دست نخوردند؛
quatrotate آن‌ها چرخش پسیو است و quat2rotm این‌جا فعال.

پیاده‌سازی این‌جا ضرب ماتریس‌های محوری، فرمول Rodrigues،
استخراج شاخه‌ای کواترنیون و استخراج اویلر با atan2 است،
نه الگوریتم scipy فازر. قرارداد شاخه: قسمت اسکالر
rotm2quat نامنفی (در تساوی، نخستین قسمت برداری ناصفر
مثبت)؛ زاویهٔ axang در [0, pi] با همان قاعدهٔ علامت محور
در pi و محور [1 0 0] در زاویهٔ صفر؛ زاویهٔ میانی اویلر در
[-pi/2, pi/2] (Tait-Bryan) یا [0, pi] (proper) و زاویه‌های
بیرونی در (-pi, pi] و زاویهٔ سوم صفر در قفل گیمبال.
کواترنیون و محور غیر واحد نرمال می‌شوند (ورودی مستند واحد
است؛ رفتار جز آن ماندهٔ صادقانه است). rotm2eul ماتریس
اندکی ناعمود را نخست به نزدیک‌ترین ماتریس چرخش تصویر
می‌کند (رفتار مستند). مانده‌ها در fuzz434-fa.md است:
تبدیل‌های tform دیگر (axang2tform و eul2tform و quat2tform
و tform2axang و tform2quat و tform2eul) و شیءهای
quaternion و se3 و so3 ساخته نشده‌اند.
"""

import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    cat = "رباتیک و تبدیل چرخش"

    def err(msg):
        raise EvalError(msg)

    SEQ3 = ("ZYX", "ZYZ", "XYZ")
    SEQ12 = ("ZYX", "ZYZ", "ZXY", "ZXZ", "YXY", "YZX",
             "YXZ", "YZY", "XYX", "XYZ", "XZX", "XZY")
    AXIS = {"X": 0, "Y": 1, "Z": 2}

    # ---------- input parsing ----------

    def rows(v, name, what, cols):
        a = as_array(v)
        if isinstance(a, str) or not isinstance(a, np.ndarray) \
                or a.dtype == object or a.ndim != 2 \
                or a.shape[1] not in cols or a.shape[0] == 0 \
                or np.iscomplexobj(a) \
                or not np.all(np.isfinite(a)):
            err(f"{name}: {what} ماتریس عددی حقیقی متناهی "
                f"n-by-{' یا n-by-'.join(str(c) for c in cols)}"
                " باشد")
        return np.asarray(a, dtype=float)

    def stack(v, name, what, sizes):
        a = as_array(v)
        if isinstance(a, str) or not isinstance(a, np.ndarray) \
                or a.dtype == object or a.ndim not in (2, 3) \
                or a.shape[0] != a.shape[1] \
                or a.shape[0] not in sizes or a.size == 0 \
                or np.iscomplexobj(a) \
                or not np.all(np.isfinite(a)):
            err(f"{name}: {what} آرایهٔ "
                + " یا ".join(f"{s}-by-{s}-by-n" for s in sizes)
                + " حقیقی متناهی باشد")
        a = np.asarray(a, dtype=float)
        if a.ndim == 2:
            a = a[:, :, None]
        return a  # (s, s, n)

    def seq_arg(a, idx, name, allowed):
        if len(a) <= idx:
            return "ZYX"
        t = text_of(a[idx])
        if t is None:
            err(f"{name}: sequence رشته باشد")
        seq = t.strip().upper()
        if seq not in allowed:
            err(f"{name}: sequence یکی از "
                + " و ".join(f"'{s}'" for s in allowed)
                + " باشد")
        return seq

    def arity(a, name, lo, hi, sig):
        if not lo <= len(a) <= hi:
            err(f"{name}: {sig}")

    def unit_rows(q, name, what):
        n = np.linalg.norm(q, axis=1)
        if np.any(n == 0):
            err(f"{name}: {what} صفر مجاز نیست")
        return q / n[:, None]

    # ---------- core conversions (numpy only) ----------

    def axis_rotm(axis, ang):
        c, s = math.cos(ang), math.sin(ang)
        if axis == "X":
            return np.array([[1, 0, 0], [0, c, -s],
                             [0, s, c]], dtype=float)
        if axis == "Y":
            return np.array([[c, 0, s], [0, 1, 0],
                             [-s, 0, c]], dtype=float)
        return np.array([[c, -s, 0], [s, c, 0],
                         [0, 0, 1]], dtype=float)

    def eul_rotm(eul, seq):
        out = np.empty((3, 3, len(eul)))
        for n, row in enumerate(eul):
            r = np.eye(3)
            for axis, ang in zip(seq, row):
                r = r @ axis_rotm(axis, float(ang))
            out[:, :, n] = r
        return out

    def rotm_eul(mats, seq):
        """mats (3,3,n) -> (n,3); third angle 0 at gimbal."""
        i, j = AXIS[seq[0]], AXIS[seq[1]]
        proper = seq[0] == seq[2]
        k = 3 - i - j if proper else AXIS[seq[2]]
        perm = [i, j, k]
        eps = 1
        for x in range(3):
            for y in range(x + 1, 3):
                if perm[x] > perm[y]:
                    eps = -eps
        out = np.empty((mats.shape[2], 3))
        for n in range(mats.shape[2]):
            r = mats[:, :, n]
            if proper:
                sinb = math.hypot(r[j, i], r[k, i])
                b = math.atan2(sinb, r[i, i])
                if sinb > 1e-12:
                    a = math.atan2(r[j, i], -eps * r[k, i])
                    c = math.atan2(r[i, j], eps * r[i, k])
                else:
                    a = math.atan2(
                        -eps * math.cos(b) * r[j, k], r[j, j])
                    c = 0.0
            else:
                cosb = math.hypot(r[j, k], r[k, k])
                b = math.atan2(eps * r[i, k], cosb)
                if cosb > 1e-12:
                    a = math.atan2(-eps * r[j, k], r[k, k])
                    c = math.atan2(-eps * r[i, j], r[i, i])
                else:
                    a = math.atan2(
                        math.copysign(1.0, math.sin(b))
                        * r[j, i], r[j, j])
                    c = 0.0
            out[n] = [a, b, c]
        return out

    def quat_rotm(q):
        """Unit quats (n,4) [w x y z] -> (3,3,n) active."""
        w, x, y, z = q.T
        out = np.empty((3, 3, len(q)))
        out[0, 0] = 1 - 2 * (y * y + z * z)
        out[0, 1] = 2 * (x * y - w * z)
        out[0, 2] = 2 * (x * z + w * y)
        out[1, 0] = 2 * (x * y + w * z)
        out[1, 1] = 1 - 2 * (x * x + z * z)
        out[1, 2] = 2 * (y * z - w * x)
        out[2, 0] = 2 * (x * z - w * y)
        out[2, 1] = 2 * (y * z + w * x)
        out[2, 2] = 1 - 2 * (x * x + y * y)
        return out

    def canon_quat_row(q):
        if q[0] < 0 or (q[0] == 0 and next(
                (v for v in q[1:] if v != 0), 0) < 0):
            q = -q
        return q

    def rotm_quat(mats):
        out = np.empty((mats.shape[2], 4))
        for n in range(mats.shape[2]):
            m = mats[:, :, n]
            tr = np.trace(m)
            if tr > 0:
                s = math.sqrt(tr + 1.0) * 2
                q = np.array([0.25 * s,
                              (m[2, 1] - m[1, 2]) / s,
                              (m[0, 2] - m[2, 0]) / s,
                              (m[1, 0] - m[0, 1]) / s])
            else:
                diag = [m[0, 0], m[1, 1], m[2, 2]]
                i = int(np.argmax(diag))
                j, k = (i + 1) % 3, (i + 2) % 3
                s = math.sqrt(max(
                    0.0, 1.0 + diag[i] - diag[j] - diag[k])) * 2
                if s == 0:
                    err("rotm2quat: rotm ماتریس چرخش نیست")
                q = np.empty(4)
                q[0] = (m[k, j] - m[j, k]) / s
                q[i + 1] = 0.25 * s
                q[j + 1] = (m[j, i] + m[i, j]) / s
                q[k + 1] = (m[k, i] + m[i, k]) / s
            norm = np.linalg.norm(q)
            if norm == 0:
                err("rotm2quat: rotm ماتریس چرخش نیست")
            out[n] = canon_quat_row(q / norm)
        return out

    def quat_axang(q):
        """Unit quats -> axang, angle in [0, pi]."""
        q = np.array([canon_quat_row(row) for row in q])
        vec = q[:, 1:]
        s = np.linalg.norm(vec, axis=1)
        ang = 2 * np.arctan2(s, q[:, 0])
        out = np.zeros((len(q), 4))
        out[:, 0] = 1.0
        nz = s > 0
        out[nz, :3] = vec[nz] / s[nz, None]
        out[:, 3] = ang
        for row in out:
            if row[3] > math.pi - 1e-12 and next(
                    (v for v in row[:3] if abs(v) > 1e-12),
                    0) < 0:
                row[:3] *= -1
        return out

    def axang_parts(v, name):
        a = rows(v, name, "axang", (4,))
        axis = unit_rows(a[:, :3], name, "محور چرخش")
        return axis, a[:, 3]

    # ---------- the 14 names ----------

    def eul2rotm(it, a):
        arity(a, "eul2rotm", 1, 2,
              "rotm = eul2rotm(eul,sequence)")
        eul = rows(a[0], "eul2rotm", "eul", (3,))
        return eul_rotm(eul, seq_arg(a, 1, "eul2rotm", SEQ3))

    def rotm2eul(it, a):
        arity(a, "rotm2eul", 1, 2,
              "eul = rotm2eul(rotm,sequence)")
        mats = stack(a[0], "rotm2eul", "rotm", (3,))
        # documented: closest orthonormal matrix first
        proj = np.empty_like(mats)
        for n in range(mats.shape[2]):
            u, _, vt = np.linalg.svd(mats[:, :, n])
            p = u @ vt
            if np.linalg.det(p) < 0:
                u = u.copy()
                u[:, -1] *= -1
                p = u @ vt
            proj[:, :, n] = p
        return rotm_eul(proj, seq_arg(a, 1, "rotm2eul", SEQ3))

    def axang2rotm(it, a):
        arity(a, "axang2rotm", 1, 1, "rotm = axang2rotm(axang)")
        axis, ang = axang_parts(a[0], "axang2rotm")
        out = np.empty((3, 3, len(ang)))
        for n in range(len(ang)):
            x, y, z = axis[n]
            k = np.array([[0, -z, y], [z, 0, -x],
                          [-y, x, 0]], dtype=float)
            out[:, :, n] = (np.eye(3) + math.sin(ang[n]) * k
                            + (1 - math.cos(ang[n])) * (k @ k))
        return out

    def rotm2axang(it, a):
        arity(a, "rotm2axang", 1, 1,
              "axang = rotm2axang(rotm)")
        mats = stack(a[0], "rotm2axang", "rotm", (3,))
        return quat_axang(rotm_quat(mats))

    def quat2rotm(it, a):
        arity(a, "quat2rotm", 1, 1, "rotm = quat2rotm(quat)")
        q = unit_rows(rows(a[0], "quat2rotm", "quat", (4,)),
                      "quat2rotm", "کواترنیون")
        return quat_rotm(q)

    def rotm2quat(it, a):
        arity(a, "rotm2quat", 1, 1, "quat = rotm2quat(rotm)")
        return rotm_quat(stack(a[0], "rotm2quat", "rotm", (3,)))

    def eul2quat(it, a):
        arity(a, "eul2quat", 1, 2,
              "quat = eul2quat(eul,sequence)")
        eul = rows(a[0], "eul2quat", "eul", (3,))
        seq = seq_arg(a, 1, "eul2quat", SEQ3)
        out = np.empty((len(eul), 4))
        for n, row in enumerate(eul):
            p = np.array([1.0, 0, 0, 0])
            for axis, ang in zip(seq, row):
                v = np.zeros(3)
                v[AXIS[axis]] = math.sin(ang / 2)
                t = np.concatenate([[math.cos(ang / 2)], v])
                p = np.array([
                    p[0] * t[0] - p[1:] @ t[1:],
                    *(p[0] * t[1:] + t[0] * p[1:]
                      + np.cross(p[1:], t[1:]))])
            out[n] = p / np.linalg.norm(p)
        return out

    def quat2eul(it, a):
        arity(a, "quat2eul", 1, 2,
              "eul = quat2eul(quat,sequence)")
        q = unit_rows(rows(a[0], "quat2eul", "quat", (4,)),
                      "quat2eul", "کواترنیون")
        return rotm_eul(quat_rotm(q),
                        seq_arg(a, 1, "quat2eul", SEQ12))

    def axang2quat(it, a):
        arity(a, "axang2quat", 1, 1,
              "quat = axang2quat(axang)")
        axis, ang = axang_parts(a[0], "axang2quat")
        return np.column_stack([
            np.cos(ang / 2),
            axis * np.sin(ang / 2)[:, None]])

    def quat2axang(it, a):
        arity(a, "quat2axang", 1, 1,
              "axang = quat2axang(quat)")
        q = unit_rows(rows(a[0], "quat2axang", "quat", (4,)),
                      "quat2axang", "کواترنیون")
        return quat_axang(q)

    def trvec2tform(it, a):
        arity(a, "trvec2tform", 1, 1,
              "tform = trvec2tform(trvec)")
        tr = rows(a[0], "trvec2tform", "trvec", (2, 3))
        d = tr.shape[1]
        out = np.zeros((d + 1, d + 1, len(tr)))
        for n in range(len(tr)):
            out[:, :, n] = np.eye(d + 1)
            out[:d, d, n] = tr[n]
        return out

    def tform2trvec(it, a):
        arity(a, "tform2trvec", 1, 1,
              "trvec = tform2trvec(tform)")
        t = stack(a[0], "tform2trvec", "tform", (3, 4))
        d = t.shape[0] - 1
        return t[:d, d, :].T.copy()

    def rotm2tform(it, a):
        arity(a, "rotm2tform", 1, 1,
              "tform = rotm2tform(rotm)")
        r = stack(a[0], "rotm2tform", "rotm", (2, 3))
        d = r.shape[0]
        out = np.zeros((d + 1, d + 1, r.shape[2]))
        out[:d, :d, :] = r
        out[d, d, :] = 1.0
        return out

    def tform2rotm(it, a):
        arity(a, "tform2rotm", 1, 1,
              "rotm = tform2rotm(tform)")
        t = stack(a[0], "tform2rotm", "tform", (3, 4))
        d = t.shape[0] - 1
        return t[:d, :d, :].copy()

    # ---------- registration ----------

    S = {}

    def add(nm, fn, help_text, arity_):
        S[nm] = (fn, help_text, arity_, cat)

    add("eul2rotm", eul2rotm,
        "rotm = eul2rotm(eul,sequence)\n"
        "زوایای اویلر n-by-3 رادیانی به ماتریس چرخش "
        "3-by-3-by-n؛ sequence یکی از 'ZYX' (پیش‌فرض) و "
        "'ZYZ' و 'XYZ' است و چرخش‌ها ذاتی‌اند.\n"
        "مثال: x = eul2rotm([0.1 0.2 0.3])", (-1, 1))
    add("rotm2eul", rotm2eul,
        "eul = rotm2eul(rotm,sequence)\n"
        "ماتریس چرخش 3-by-3-by-n به زوایای اویلر n-by-3 "
        "رادیانی؛ sequence یکی از 'ZYX' (پیش‌فرض) و 'ZYZ' و "
        "'XYZ' است و ماتریس اندکی ناعمود نخست به نزدیک‌ترین "
        "چرخش تصویر می‌شود.\n"
        "مثال: x = rotm2eul(eye(3))", (-1, 1))
    add("axang2rotm", axang2rotm,
        "rotm = axang2rotm(axang)\n"
        "محور-زاویهٔ n-by-4 (محور واحد و زاویهٔ رادیانی) به "
        "ماتریس چرخش 3-by-3-by-n.\n"
        "مثال: x = axang2rotm([0 1 0 pi/2])", (1, 1))
    add("rotm2axang", rotm2axang,
        "axang = rotm2axang(rotm)\n"
        "ماتریس چرخش 3-by-3-by-n به محور-زاویهٔ n-by-4 با "
        "زاویه در [0, pi].\n"
        "مثال: x = rotm2axang(eye(3))", (1, 1))
    add("quat2rotm", quat2rotm,
        "rotm = quat2rotm(quat)\n"
        "کواترنیون n-by-4 با ترتیب [w x y z] به ماتریس چرخش "
        "فعال 3-by-3-by-n؛ کواترنیون نرمال می‌شود.\n"
        "مثال: x = quat2rotm([1 0 0 0])", (1, 1))
    add("rotm2quat", rotm2quat,
        "quat = rotm2quat(rotm)\n"
        "ماتریس چرخش 3-by-3-by-n به کواترنیون واحد n-by-4 "
        "با ترتیب [w x y z] و قسمت اسکالر نامنفی.\n"
        "مثال: x = rotm2quat(eye(3))", (1, 1))
    add("eul2quat", eul2quat,
        "quat = eul2quat(eul,sequence)\n"
        "زوایای اویلر n-by-3 رادیانی به کواترنیون واحد "
        "n-by-4 با ترتیب [w x y z]؛ sequence یکی از 'ZYX' "
        "(پیش‌فرض) و 'ZYZ' و 'XYZ' است.\n"
        "مثال: x = eul2quat([0.1 0.2 0.3])", (-1, 1))
    add("quat2eul", quat2eul,
        "eul = quat2eul(quat,sequence)\n"
        "کواترنیون n-by-4 با ترتیب [w x y z] به زوایای "
        "اویلر n-by-3 رادیانی؛ هر ۱۲ توالی مستند پذیرفته "
        "است و پیش‌فرض 'ZYX' است.\n"
        "مثال: x = quat2eul([1 0 0 0])", (-1, 1))
    add("axang2quat", axang2quat,
        "quat = axang2quat(axang)\n"
        "محور-زاویهٔ n-by-4 به کواترنیون واحد n-by-4 با "
        "ترتیب [w x y z].\n"
        "مثال: x = axang2quat([1 0 0 pi/2])", (1, 1))
    add("quat2axang", quat2axang,
        "axang = quat2axang(quat)\n"
        "کواترنیون n-by-4 با ترتیب [w x y z] به محور-زاویهٔ "
        "n-by-4 با زاویه در [0, pi].\n"
        "مثال: x = quat2axang([1 0 0 0])", (1, 1))
    add("trvec2tform", trvec2tform,
        "tform = trvec2tform(trvec)\n"
        "بردار انتقال n-by-3 (یا n-by-2 دوبعدی) به تبدیل "
        "همگن 4-by-4-by-n (یا 3-by-3-by-n).\n"
        "مثال: x = trvec2tform([0.5 6 100])", (1, 1))
    add("tform2trvec", tform2trvec,
        "trvec = tform2trvec(tform)\n"
        "استخراج بردار انتقال از تبدیل همگن 4-by-4-by-n "
        "(یا 3-by-3-by-n دوبعدی).\n"
        "مثال: x = tform2trvec(eye(4))", (1, 1))
    add("rotm2tform", rotm2tform,
        "tform = rotm2tform(rotm)\n"
        "ماتریس چرخش 3-by-3-by-n (یا 2-by-2-by-n دوبعدی) "
        "به تبدیل همگن 4-by-4-by-n (یا 3-by-3-by-n).\n"
        "مثال: x = rotm2tform(eye(3))", (1, 1))
    add("tform2rotm", tform2rotm,
        "rotm = tform2rotm(tform)\n"
        "استخراج ماتریس چرخش از تبدیل همگن 4-by-4-by-n "
        "(یا 3-by-3-by-n دوبعدی).\n"
        "مثال: x = tform2rotm(eye(4))", (1, 1))
    return S
