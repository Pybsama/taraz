"""گام ۴۳۷ (Lane 1) — بستن نقص‌های D1 تا D3 خانوادهٔ
Robotics در fuzz434-fa.md.

D1: شش تبدیل tform دیگر — axang2tform و eul2tform و
quat2tform و tform2axang و tform2quat و tform2eul.
D2: چرخش‌های محوری درجه‌ای rotx و roty و rotz.
D3: سازنده‌های quaternion و se3 و so3 با صورت‌های ساخت
مستند، و تابع‌های استخراج مستند آن‌ها: compact و parts و
euler و eulerd و rotmat و rotvec و rotvecd برای
quaternion، و rotm و quat و eul و axang و trvec و tform و
xyzquat برای se3 و so3.

شاهد: قرارداد مستند MathWorks خوانده‌شده در همین گام
(صفحه‌های se3 و so3 و quaternion و rotmat و euler و
tform2eul؛ مثال‌های عددی tform2eul و se3 با اویلر و
انتقال و rotmat نقطه‌ای/قابی و قسمت‌های quaternion) و
مرجع مستقل scipy.spatial.transform.Rotation در نگهبان
test_compat437.py. قراردادهای کلیدی مستند: eul2tform و
tform2eul فقط توالی‌های 'ZYX' و 'ZYZ' و 'XYZ' را
می‌پذیرند، ولی سازنده‌های se3 و so3 و euler کواترنیون هر
۱۲ توالی را؛ کواترنیون ورودی se3 و so3 نرمال می‌شود؛ در
quaternion اویلری، صورت 'frame' ضرب مستقیم q1*q2*q3
(همان eul2quat) و صورت 'point' ضرب معکوس q3*q2*q1 است و
rotmat نقطه‌ای quat2rotm و قابی ترانهادهٔ آن است — هر دو
با مثال عددی مستند rotmat پین شده‌اند. تبدیل‌های D1 به
نام‌های گام ۴۳۴ واگذار می‌شوند تا شاخه‌ها (قسمت اسکالر
نامنفی، زاویهٔ axang در [0, pi]) یکسان بمانند.

نمایش شیءها الگوی خانه است (ext_compat433): StructArray
اسکالر با میدان Type و دادهٔ عددی (Parts برای quaternion،
Rotm برای so3، Tform برای se3). مانده‌های صادقانه:
class(obj) همچنان 'struct' می‌گوید؛ عملگرهای شیئی
(ضرب و تقسیم se3 و so3 و quaternion، interp و dist و
normalize و transform) ساخته نشده‌اند؛ مثال مستند
tform2eul با 'ZYZ' برای diag(1,-1,-1) شاخهٔ [0 -pi pi]
می‌دهد و شاخهٔ این‌جا (scipy، پین‌شده در گام ۴۳۴) چرخش
همان را با زاویه‌های دیگر می‌دهد؛ عمودبودن ماتریس چرخش
ورودی se3 و so3 وارسی نمی‌شود؛ آرایهٔ شیئی چندبعدی و
شکل ماتریسی زاویه در se3(angle,axis) به پشتهٔ تخت
فروکاسته می‌شود.
"""

import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    StructArray = H["StructArray"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    cat = "رباتیک و تبدیل چرخش"

    import mr as _mr
    ORIG = dict(_mr.BUILTINS)

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    SEQ12 = ("ZYX", "ZYZ", "ZXY", "ZXZ", "YXY", "YZX",
             "YXZ", "YZY", "XYX", "XYZ", "XZX", "XZY")
    AXIS = {"X": 0, "Y": 1, "Z": 2}

    # ---------- input parsing ----------

    def numeric(v, name, what):
        a = as_array(v)
        if isinstance(a, str) or not isinstance(a, np.ndarray) \
                or a.dtype == object or np.iscomplexobj(a) \
                or not np.all(np.isfinite(a)):
            err(name, f"{what} عددی حقیقی متناهی باشد")
        return np.asarray(a, dtype=float)

    def rows(v, name, what, cols):
        a = numeric(v, name, what)
        if a.ndim != 2 or a.shape[1] not in cols \
                or a.shape[0] == 0:
            err(name, f"{what} ماتریس n-by-"
                + " یا n-by-".join(str(c) for c in cols)
                + " باشد")
        return a

    def stack(v, name, what, sizes):
        a = numeric(v, name, what)
        if a.ndim not in (2, 3) or a.shape[0] != a.shape[1] \
                or a.shape[0] not in sizes or a.size == 0:
            err(name, f"{what} آرایهٔ "
                + " یا ".join(f"{s}-by-{s}-by-n" for s in sizes)
                + " باشد")
        if a.ndim == 2:
            a = a[:, :, None]
        return a

    def text_arg(v, name, what, allowed):
        t = text_of(v)
        if t is None or t.strip().lower() not in allowed:
            err(name, f"{what} یکی از "
                + " و ".join(f"'{s}'" for s in allowed)
                + " باشد")
        return t.strip().lower()

    def seq12_arg(v, name):
        t = text_of(v)
        if t is None or t.strip().upper() not in SEQ12:
            err(name, "sequence یکی از ۱۲ توالی مستند "
                + " و ".join(f"'{s}'" for s in SEQ12)
                + " باشد")
        return t.strip().upper()

    def unit_rows(q, name, what):
        n = np.linalg.norm(q, axis=1)
        if np.any(n == 0):
            err(name, f"{what} صفر مجاز نیست")
        return q / n[:, None]

    # ---------- core conversions ----------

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
        """mats (3,3,n) -> (n,3); third angle 0 at gimbal
        (the step-434 scipy branch)."""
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

    def quat_mul(p, q):
        return np.array([
            p[0] * q[0] - p[1:] @ q[1:],
            *(p[0] * q[1:] + q[0] * p[1:]
              + np.cross(p[1:], q[1:]))])

    def axis_quat(axis, ang):
        v = np.zeros(3)
        v[AXIS[axis]] = math.sin(ang / 2)
        return np.concatenate([[math.cos(ang / 2)], v])

    def eul_quat(eul, seq, pf):
        """Documented: 'frame' is q1*q2*q3 (= eul2quat),
        'point' is the reverse product q3*q2*q1."""
        out = np.empty((len(eul), 4))
        for n, row in enumerate(eul):
            qs = [axis_quat(axis, float(ang))
                  for axis, ang in zip(seq, row)]
            if pf == "point":
                qs = qs[::-1]
            p = np.array([1.0, 0, 0, 0])
            for t in qs:
                p = quat_mul(p, t)
            out[n] = p / np.linalg.norm(p)
        return out

    def conj_rows(q):
        out = q.copy()
        out[:, 1:] *= -1
        return out

    # ---------- object representation ----------

    def make_obj(type_name, field, value, extra=None):
        fields = {"Type": type_name, field: value}
        if extra:
            fields.update(extra)
        return StructArray(list(fields), [[fields]])

    def obj_type(v):
        if isinstance(v, StructArray) and v.size == 1 \
                and "Type" in v.fields:
            return text_of(v.data[0][0]["Type"])
        return None

    def obj_field(v, field):
        return v.data[0][0][field]

    def quat_parts_of(v, name):
        if obj_type(v) != "quaternion" \
                or "Parts" not in v.fields:
            err(name, "شیء quaternion می‌خواهد")
        return np.asarray(obj_field(v, "Parts"), dtype=float)

    def rotm_stack_of(v, name):
        """3x3xN rotation stack of an so3/se3 object."""
        t = obj_type(v)
        if t == "so3" and "Rotm" in v.fields:
            return np.asarray(obj_field(v, "Rotm"),
                              dtype=float)
        if t == "se3" and "Tform" in v.fields:
            return np.asarray(obj_field(v, "Tform"),
                              dtype=float)[:3, :3, :].copy()
        err(name, "شیء so3 یا se3 می‌خواهد")

    def tform_stack_of(v, name):
        if obj_type(v) != "se3" or "Tform" not in v.fields:
            err(name, "شیء se3 می‌خواهد")
        return np.asarray(obj_field(v, "Tform"), dtype=float)

    # ---------- D1: the six tform conversions ----------
    # Delegated to the step-434 names so branch conventions
    # stay identical; only the 4-by-4 shape is enforced here
    # (tform2rotm also accepts the 2-D 3-by-3 form).

    def to_tform(it, rotm_stack):
        return ORIG["rotm2tform"](it, [rotm_stack])

    def axang2tform(it, a):
        if len(a) != 1:
            err("axang2tform", "tform = axang2tform(axang)")
        return to_tform(it, ORIG["axang2rotm"](it, a))

    def eul2tform(it, a):
        if not 1 <= len(a) <= 2:
            err("eul2tform",
                "tform = eul2tform(eul,sequence)")
        return to_tform(it, ORIG["eul2rotm"](it, a))

    def quat2tform(it, a):
        if len(a) != 1:
            err("quat2tform", "tform = quat2tform(quat)")
        return to_tform(it, ORIG["quat2rotm"](it, a))

    def tform_rotm_arg(v, name):
        t = stack(v, name, "tform", (4,))
        return t[:3, :3, :].copy()

    def tform2axang(it, a):
        if len(a) != 1:
            err("tform2axang",
                "axang = tform2axang(tform)")
        return ORIG["rotm2axang"](
            it, [tform_rotm_arg(a[0], "tform2axang")])

    def tform2quat(it, a):
        if len(a) != 1:
            err("tform2quat", "quat = tform2quat(tform)")
        return ORIG["rotm2quat"](
            it, [tform_rotm_arg(a[0], "tform2quat")])

    def tform2eul(it, a):
        if not 1 <= len(a) <= 2:
            err("tform2eul", "eul = tform2eul(tform,sequence)")
        rotm = tform_rotm_arg(a[0], "tform2eul")
        return ORIG["rotm2eul"](it, [rotm] + list(a[1:]))

    # ---------- D2: degree axis rotations ----------

    def axis_rotation(axis):
        def fn(it, a):
            name = "rot" + axis.lower()
            if len(a) != 1:
                err(name, f"R = {name}(ang) با ang درجه‌ای")
            ang = numeric(a[0], name, "ang")
            if ang.size != 1:
                err(name, "ang اسکالر درجه‌ای باشد")
            return axis_rotm(axis,
                             math.radians(float(ang.ravel()[0])))
        return fn

    # ---------- D3: quaternion ----------

    def make_quaternion(parts, shape):
        return make_obj(
            "quaternion", "Parts",
            np.asarray(parts, dtype=float),
            {"Shape": np.array([shape], dtype=float)})

    def quaternion(it, a):
        name = "quaternion"
        if len(a) == 0:
            return make_quaternion(np.zeros((0, 4)), (0, 0))
        if len(a) == 4 and text_of(a[1]) is None:
            parts = [numeric(v, name, "قسمت کواترنیون")
                     for v in a]
            if len({p.shape for p in parts}) != 1:
                err(name, "هر چهار قسمت هم‌اندازه باشند")
            shape = parts[0].shape
            cols = [p.ravel(order="F") for p in parts]
            return make_quaternion(
                np.column_stack(cols), shape)
        if len(a) == 1:
            m = rows(a[0], name, "matrix", (4,))
            return make_quaternion(m, (len(m), 1))
        if len(a) >= 2:
            kind = text_arg(
                a[1], name, "نوع ساخت",
                ("rotvec", "rotvecd", "rotmat",
                 "euler", "eulerd"))
            if kind in ("rotvec", "rotvecd"):
                if len(a) != 2:
                    err(name, "quat = quaternion(RV,'rotvec')")
                rv = rows(a[0], name, "RV", (3,))
                if kind == "rotvecd":
                    rv = np.radians(rv)
                ang = np.linalg.norm(rv, axis=1)
                parts = np.zeros((len(rv), 4))
                parts[:, 0] = np.cos(ang / 2)
                nz = ang > 0
                parts[nz, 1:] = (
                    rv[nz] / ang[nz, None]
                    * np.sin(ang[nz] / 2)[:, None])
                return make_quaternion(parts, (len(rv), 1))
            if kind == "rotmat":
                if len(a) != 3:
                    err(name, "quat = quaternion(RM,'rotmat',PF)"
                        " با PF از 'point' یا 'frame'")
                pf = text_arg(a[2], name, "PF",
                              ("point", "frame"))
                mats = stack(a[0], name, "RM", (3,))
                q = ORIG["rotm2quat"](it, [mats])
                if pf == "frame":
                    q = conj_rows(q)
                return make_quaternion(q, (len(q), 1))
            # euler / eulerd
            if len(a) != 4:
                err(name, "quat = quaternion(E,'euler',RS,PF)"
                    " با PF از 'point' یا 'frame'")
            eul = rows(a[0], name, "E", (3,))
            if kind == "eulerd":
                eul = np.radians(eul)
            seq = seq12_arg(a[2], name)
            pf = text_arg(a[3], name, "PF", ("point", "frame"))
            q = eul_quat(eul, seq, pf)
            return make_quaternion(q, (len(q), 1))
        err(name, "صورت ساخت مستند نیست")

    def compact(it, a):
        if len(a) != 1:
            err("compact", "m = compact(quat)")
        return quat_parts_of(a[0], "compact").copy()

    def parts(it, a):
        if len(a) != 1:
            err("parts", "[w,x,y,z] = parts(quat)")
        q = quat_parts_of(a[0], "parts")
        shape = tuple(int(v) for v in np.asarray(
            obj_field(a[0], "Shape"), dtype=float).ravel())
        if int(np.prod(shape)) != len(q):
            shape = (len(q), 1)
        return multi_out(it, [
            q[:, i].reshape(shape, order="F")
            for i in range(4)])

    def unit_quat_obj(v, name):
        return unit_rows(quat_parts_of(v, name), name,
                         "کواترنیون")

    def euler_impl(degrees):
        def fn(it, a):
            name = "eulerd" if degrees else "euler"
            if len(a) != 3:
                err(name, f"eul = {name}(quat,sequence,type)")
            q = unit_quat_obj(a[0], name)
            seq = seq12_arg(a[1], name)
            pf = text_arg(a[2], name, "type",
                          ("point", "frame"))
            mats = ORIG["quat2rotm"](it, [q])
            if pf == "frame":
                out = rotm_eul(mats, seq)
            else:
                # point construction is q3*q2*q1, so extract
                # with the reversed sequence and reverse back
                out = rotm_eul(mats, seq[::-1])[:, ::-1]
            return np.degrees(out) if degrees else out
        return fn

    def rotmat(it, a):
        if len(a) != 2:
            err("rotmat", "R = rotmat(quat,type)")
        q = unit_quat_obj(a[0], "rotmat")
        pf = text_arg(a[1], "rotmat", "type",
                      ("point", "frame"))
        mats = ORIG["quat2rotm"](it, [q])
        if pf == "frame":
            mats = np.transpose(mats, (1, 0, 2))
        return mats

    def rotvec_impl(degrees):
        def fn(it, a):
            name = "rotvecd" if degrees else "rotvec"
            if len(a) != 1:
                err(name, f"rv = {name}(quat)")
            q = unit_quat_obj(a[0], name)
            axang = ORIG["quat2axang"](it, [q])
            out = axang[:, :3] * axang[:, 3:]
            return np.degrees(out) if degrees else out
        return fn

    # ---------- D3: se3 / so3 ----------

    def rotation_from_args(it, a, name):
        """Parse a documented rotation specification.
        Returns (rotm 3x3xN, rest) where rest holds any
        trailing arguments (a translation for se3)."""
        if not a:
            err(name, "ورودی چرخش نیست")
        v = a[0]
        t = obj_type(v)
        if t in ("so3", "se3"):
            return rotm_stack_of(v, name), list(a[1:])
        if t == "quaternion":
            q = unit_quat_obj(v, name)
            return ORIG["quat2rotm"](it, [q]), list(a[1:])
        if len(a) >= 2 and text_of(a[1]) is not None:
            kind = text_arg(
                a[1], name, "نوع ساخت",
                ("eul", "quat", "axang",
                 "rotx", "roty", "rotz"))
            if kind == "eul":
                eul = rows(v, name, "euler", (3,))
                rest = list(a[2:])
                seq = "ZYX"
                if rest and text_of(rest[0]) is not None:
                    seq = seq12_arg(rest[0], name)
                    rest = rest[1:]
                return eul_rotm(eul, seq), rest
            if kind == "quat":
                q = unit_rows(rows(v, name, "quat", (4,)),
                              name, "کواترنیون")
                return ORIG["quat2rotm"](it, [q]), list(a[2:])
            if kind == "axang":
                axang = rows(v, name, "axang", (4,))
                return ORIG["axang2rotm"](it, [axang]), \
                    list(a[2:])
            axis = kind[-1].upper()
            ang = numeric(v, name, "angle")
            if ang.size == 0:
                err(name, "angle خالی نباشد")
            flat = ang.ravel(order="F")
            out = np.empty((3, 3, len(flat)))
            for n, value in enumerate(flat):
                out[:, :, n] = axis_rotm(axis, float(value))
            return out, list(a[2:])
        mats = stack(v, name, "rotation", (3, 4))
        if mats.shape[0] == 4:
            return mats[:3, :3, :].copy(), list(a[1:])
        return mats, list(a[1:])

    def broadcast_tform(rotm, tr, name):
        n_rot, n_tr = rotm.shape[2], len(tr)
        if n_rot != n_tr and 1 not in (n_rot, n_tr):
            err(name, "شمار چرخش و انتقال یکی یا برابر باشد")
        n = max(n_rot, n_tr)
        out = np.zeros((4, 4, n))
        for i in range(n):
            out[:3, :3, i] = rotm[:, :, min(i, n_rot - 1)]
            out[:3, 3, i] = tr[min(i, n_tr - 1)]
            out[3, 3, i] = 1.0
        return out

    def se3(it, a):
        name = "se3"
        if len(a) == 0:
            return make_obj("se3", "Tform",
                            np.eye(4)[:, :, None])
        if len(a) >= 2 and text_of(a[1]) is not None \
                and text_of(a[1]).strip().lower() \
                in ("trvec", "xyzquat"):
            kind = text_of(a[1]).strip().lower()
            if len(a) != 2:
                err(name, f"tf = se3(x,'{kind}')")
            if kind == "trvec":
                tr = rows(a[0], name, "translation", (3,))
                return make_obj(
                    "se3", "Tform",
                    broadcast_tform(np.eye(3)[:, :, None],
                                    tr, name))
            pose = rows(a[0], name, "pose", (7,))
            q = unit_rows(pose[:, 3:], name, "کواترنیون")
            rotm = ORIG["quat2rotm"](it, [q])
            return make_obj(
                "se3", "Tform",
                broadcast_tform(rotm, pose[:, :3], name))
        if obj_type(a[0]) == "se3" and len(a) == 1:
            return make_obj("se3", "Tform",
                            tform_stack_of(a[0], name).copy())
        rotm, rest = rotation_from_args(it, a, name)
        if len(rest) > 1:
            err(name, "ورودی اضافه است")
        if rest:
            tr = rows(rest[0], name, "translation", (3,))
        else:
            tr = np.zeros((1, 3))
        return make_obj("se3", "Tform",
                        broadcast_tform(rotm, tr, name))

    def so3(it, a):
        name = "so3"
        if len(a) == 0:
            return make_obj("so3", "Rotm",
                            np.eye(3)[:, :, None])
        rotm, rest = rotation_from_args(it, a, name)
        if rest:
            err(name, "ورودی اضافه است")
        return make_obj("so3", "Rotm", rotm)

    # ---------- D3: se3/so3 extraction ----------

    def rotm_fn(it, a):
        if len(a) != 1:
            err("rotm", "R = rotm(obj)")
        return rotm_stack_of(a[0], "rotm").copy()

    def tform_fn(it, a):
        if len(a) != 1:
            err("tform", "T = tform(tf)")
        return tform_stack_of(a[0], "tform").copy()

    def trvec_fn(it, a):
        if len(a) != 1:
            err("trvec", "tr = trvec(tf)")
        t = tform_stack_of(a[0], "trvec")
        return t[:3, 3, :].T.copy()

    def quat_fn(it, a):
        if len(a) != 1:
            err("quat", "q = quat(obj)")
        return ORIG["rotm2quat"](
            it, [rotm_stack_of(a[0], "quat")])

    def eul_fn(it, a):
        if not 1 <= len(a) <= 2:
            err("eul", "e = eul(obj,sequence)")
        seq = seq12_arg(a[1], "eul") if len(a) == 2 else "ZYX"
        return rotm_eul(rotm_stack_of(a[0], "eul"), seq)

    def axang_fn(it, a):
        if len(a) != 1:
            err("axang", "ax = axang(obj)")
        return ORIG["rotm2axang"](
            it, [rotm_stack_of(a[0], "axang")])

    def xyzquat_fn(it, a):
        if len(a) != 1:
            err("xyzquat", "pose = xyzquat(tf)")
        t = tform_stack_of(a[0], "xyzquat")
        q = ORIG["rotm2quat"](it, [t[:3, :3, :].copy()])
        return np.column_stack([t[:3, 3, :].T, q])

    # ---------- registration ----------

    S = {}

    def add(nm, fn, help_text, arity_):
        S[nm] = (fn, help_text, arity_, cat)

    add("axang2tform", axang2tform,
        "tform = axang2tform(axang)\n"
        "محور-زاویهٔ n-by-4 به تبدیل همگن 4-by-4-by-n "
        "بی‌انتقال.\n"
        "مثال: x = axang2tform([0 1 0 pi/2])", (1, 1))
    add("eul2tform", eul2tform,
        "tform = eul2tform(eul,sequence)\n"
        "زوایای اویلر n-by-3 رادیانی به تبدیل همگن "
        "4-by-4-by-n؛ sequence یکی از 'ZYX' (پیش‌فرض) و "
        "'ZYZ' و 'XYZ' است.\n"
        "مثال: x = eul2tform([0.1 0.2 0.3])", (-1, 1))
    add("quat2tform", quat2tform,
        "tform = quat2tform(quat)\n"
        "کواترنیون n-by-4 با ترتیب [w x y z] به تبدیل همگن "
        "4-by-4-by-n بی‌انتقال.\n"
        "مثال: x = quat2tform([1 0 0 0])", (1, 1))
    add("tform2axang", tform2axang,
        "axang = tform2axang(tform)\n"
        "استخراج محور-زاویهٔ n-by-4 از تبدیل همگن "
        "4-by-4-by-n؛ انتقال نادیده گرفته می‌شود.\n"
        "مثال: x = tform2axang(eye(4))", (1, 1))
    add("tform2quat", tform2quat,
        "quat = tform2quat(tform)\n"
        "استخراج کواترنیون واحد n-by-4 از تبدیل همگن "
        "4-by-4-by-n؛ انتقال نادیده گرفته می‌شود.\n"
        "مثال: x = tform2quat(eye(4))", (1, 1))
    add("tform2eul", tform2eul,
        "eul = tform2eul(tform,sequence)\n"
        "استخراج زوایای اویلر n-by-3 رادیانی از تبدیل همگن "
        "4-by-4-by-n؛ sequence یکی از 'ZYX' (پیش‌فرض) و "
        "'ZYZ' و 'XYZ' است.\n"
        "مثال: x = tform2eul(eye(4))", (-1, 1))
    for axis, fa in (("X", "x"), ("Y", "y"), ("Z", "z")):
        add("rot" + fa, axis_rotation(axis),
            f"R = rot{fa}(ang)\n"
            f"ماتریس چرخش 3-by-3 حول محور {fa} با زاویهٔ "
            "درجه‌ای ang.\n"
            f"مثال: x = rot{fa}(90)", (1, 1))
    add("quaternion", quaternion,
        "q = quaternion(A,B,C,D) یا quaternion(matrix) یا "
        "quaternion(RV,'rotvec') یا "
        "quaternion(RM,'rotmat',PF) یا "
        "quaternion(E,'euler',RS,PF)\n"
        "ساخت آرایهٔ کواترنیون با ترتیب [w x y z]؛ PF یکی "
        "از 'point' و 'frame' و RS یکی از ۱۲ توالی است و "
        "صورت‌های 'rotvecd' و 'eulerd' درجه‌ای‌اند.\n"
        "مثال: q = quaternion(1,0,0,0)", (-1, 1))
    add("se3", se3,
        "tf = se3 یا se3(rotation,translation) یا "
        "se3(tform) یا se3(euler,'eul',sequence,translation)"
        " یا se3(quat,'quat') یا se3(quaternion) یا "
        "se3(axang,'axang') یا se3(angle,'rotx') یا "
        "se3(translation,'trvec') یا se3(pose,'xyzquat')\n"
        "تبدیل همگن SE(3)؛ استخراج با tform و rotm و "
        "trvec و quat و eul و axang و xyzquat.\n"
        "مثال: tf = se3(rotz(90),[1 2 3])", (-1, 1))
    add("so3", so3,
        "R = so3 یا so3(rotation) یا so3(tform) یا "
        "so3(euler,'eul',sequence) یا so3(quat,'quat') یا "
        "so3(quaternion) یا so3(axang,'axang') یا "
        "so3(angle,'rotx')\n"
        "چرخش SO(3)؛ استخراج با rotm و quat و eul و "
        "axang.\n"
        "مثال: R = so3(rotz(90))", (-1, 1))
    add("compact", compact,
        "m = compact(q)\n"
        "کواترنیون به ماتریس n-by-4 با ترتیب [w x y z].\n"
        "مثال: x = compact(quaternion(1,0,0,0))", (1, 1))
    add("parts", parts,
        "[w,x,y,z] = parts(q)\n"
        "استخراج چهار قسمت کواترنیون.\n"
        "مثال: [w,x,y,z] = parts(quaternion(1,2,3,4))",
        (1, 4))
    add("euler", euler_impl(False),
        "eul = euler(q,sequence,type)\n"
        "کواترنیون به زوایای اویلر n-by-3 رادیانی؛ type "
        "یکی از 'point' و 'frame' است.\n"
        "مثال: x = euler(quaternion(1,0,0,0),'ZYX','point')",
        (3, 1))
    add("eulerd", euler_impl(True),
        "eul = eulerd(q,sequence,type)\n"
        "کواترنیون به زوایای اویلر n-by-3 درجه‌ای؛ type "
        "یکی از 'point' و 'frame' است.\n"
        "مثال: x = eulerd(quaternion(1,0,0,0),'ZYX','point')",
        (3, 1))
    add("rotmat", rotmat,
        "R = rotmat(q,type)\n"
        "کواترنیون به ماتریس چرخش 3-by-3-by-n؛ type یکی "
        "از 'point' و 'frame' است و صورت قابی ترانهادهٔ "
        "نقطه‌ای است.\n"
        "مثال: x = rotmat(quaternion(1,0,0,0),'point')",
        (2, 1))
    add("rotvec", rotvec_impl(False),
        "rv = rotvec(q)\n"
        "کواترنیون به بردار چرخش n-by-3 رادیانی.\n"
        "مثال: x = rotvec(quaternion(1,0,0,0))", (1, 1))
    add("rotvecd", rotvec_impl(True),
        "rv = rotvecd(q)\n"
        "کواترنیون به بردار چرخش n-by-3 درجه‌ای.\n"
        "مثال: x = rotvecd(quaternion(1,0,0,0))", (1, 1))
    add("rotm", rotm_fn,
        "R = rotm(obj)\n"
        "استخراج ماتریس چرخش 3-by-3-by-n از شیء so3 یا "
        "se3.\n"
        "مثال: x = rotm(so3())", (1, 1))
    add("quat", quat_fn,
        "q = quat(obj)\n"
        "تبدیل شیء so3 یا se3 به کواترنیون عددی n-by-4 با "
        "ترتیب [w x y z].\n"
        "مثال: x = quat(so3())", (1, 1))
    add("eul", eul_fn,
        "e = eul(obj,sequence)\n"
        "تبدیل شیء so3 یا se3 به زوایای اویلر n-by-3 "
        "رادیانی؛ sequence یکی از ۱۲ توالی و پیش‌فرض "
        "'ZYX' است.\n"
        "مثال: x = eul(so3())", (-1, 1))
    add("axang", axang_fn,
        "ax = axang(obj)\n"
        "تبدیل شیء so3 یا se3 به محور-زاویهٔ n-by-4.\n"
        "مثال: x = axang(so3())", (1, 1))
    add("trvec", trvec_fn,
        "tr = trvec(tf)\n"
        "استخراج بردار انتقال n-by-3 از شیء se3.\n"
        "مثال: x = trvec(se3())", (1, 1))
    add("tform", tform_fn,
        "T = tform(tf)\n"
        "استخراج تبدیل همگن 4-by-4-by-n از شیء se3.\n"
        "مثال: x = tform(se3())", (1, 1))
    add("xyzquat", xyzquat_fn,
        "pose = xyzquat(tf)\n"
        "تبدیل شیء se3 به پوز فشردهٔ n-by-7 با صورت "
        "[x y z qw qx qy qz].\n"
        "مثال: x = xyzquat(se3())", (1, 1))
    return S
