# -*- coding: utf-8 -*-
"""گام ۵۴۵ — رسیدگی به کاتالوگ D1 تا D8 رباتیک گام ۵۴۲.

قراردادها و مثال‌ها از صفحه‌های رسمی MathWorks خوانده شد
(inverseKinematics/generalizedInverseKinematics و قیدهایش،
forwardDynamics/inverseDynamics/massMatrix/gravityTorque/
velocityProduct/externalForce، rigidBodyJoint شناور،
geometricJacobian با قاب مرجع، addVisual/addCollision/
clearCollision و collisionBox/Cylinder/Sphere/Capsule/Mesh،
checkCollision، copy، writeAsFunction، showdetails،
loadrobot، importrobot). ثبت با glob خودکار ext_*.py است و
این ماژول پس از ext_fuzz542 بار می‌شود؛ overrideها برای
حالت‌های غیررباتیکی به پیاده‌سازی پیشین واگذار می‌کنند و
mr.py دست نخورده است. شیءها struct نشانگردار RobClass542
گام ۵۴۲‌اند؛ فراخوانی مستقیم obj(x) در مفسر نمایه‌سازی
struct است، پس اجرای حل‌کننده‌ها با step(obj,...) انجام
می‌شود (نیمه‌بستهٔ صادقانه، الگوی گام ۵۴۱).

D1 نیمه: هر دوازده نام ساخته شد. مانده‌ها: فراخوانی مستقیم
ik(...)/gik(...)؛ مقدارهای پیش‌فرض SolverParameters و
کدهای ExitFlag از سند استخراج نشد و مقدارهای این پیاده‌سازی
برچسب‌خورده‌اند؛ قیدهای distance و حلقهٔ بستهٔ GIK ساخته
نشد؛ loadrobot فقط puma560 را از پارامترهای DH مستند
گام ۵۴۲ می‌سازد و نام‌های دیگر کتابخانه خطای صریح می‌دهند
(دادهٔ جرمی/هندسی آن‌ها در صفحه‌های خوانده‌شده نبود و ساخته
نشد)؛ importrobot زیرمجموعهٔ URDF است و SDF/Xacro/Simscape
خطای صریح می‌دهد؛ show بدون رندر گرافیکی است.
D2 نیمه: مفصل floating با پیکربندی [qw qx qy qz x y z]،
حدود و HomePosition مستند، در سینماتیک/ژاکوبین/جرم‌مرکز/
دینامیک/برخورد هست و IK/GIK برایش طبق سند خطا می‌دهد.
ترتیب سرعت/شتاب شش‌درجه‌ای [omega; v] در قاب پیشین و
JointAxis نان‌مانند fixed انتخاب برچسب‌خورده است، چون سند
خوانده‌شده آن را تصریح نکرد.
D3 نیمه: ژاکوبین نسبت به قاب مرجع پایه/بدن با بازبیان
مختصات پیچ در قاب مرجع؛ قاب افزودهٔ addFrame ساخته نشد.
D4 نیمه: هندسهٔ تصویری/برخوردی اولیه‌ها و checkCollision
با فاصلهٔ GJK محدب؛ Mesh فقط از رأس‌ها، و
RegularExtrusion/GeneralExtrusion/Ellipsoid/RevolvedSolid
فقط ذخیرهٔ تصویری‌اند و در برخورد نیستند. Visuals/
Collisions سلولِ شیء هندسی است، نه رشتهٔ توصیفی MATLAB.
D5 نیمه: copy ژرف برای شیءهای رباتیک و writeAsFunction
برای درخت (بدون بازسازی Mesh فایل‌محور).
D6 پین می‌ماند: سازندهٔ بی‌پرانتز rigidBodyTree بدون تغییر
mr.py ممکن نیست.
D7 نیمه: class/isa/isobject/fieldnames/properties/disp
درست شد و snapshotهای Parent/Children/FrameNames/Base.Name
در هر فراخوانی رباتیک تازه می‌شوند؛ انتساب ویژگی از راه
alias و حفاظت خواندنی‌بودن ویژگی‌ها در مفسر ممکن نیست و
می‌ماند.
D8 جزئی: addSubtree با ReplaceBase ساخته شد؛ ابهام شکل
fext (ردیف به‌ازای بدن در برابر درجهٔ سرعت) با پذیرش هر دو
شکل در دینامیک و خروجی ردیف‌به‌ازای‌بدن برچسب خورد؛ باقی
ابهام‌های گام ۵۴۲ سر جایشان‌اند.
"""


def register(H):
    import copy as _copy
    import math
    import os
    import xml.etree.ElementTree as _ET

    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "رباتیک"
    CLS = "RobClass542"
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    ORIG_CAT = {}
    for _t, _ns in _mr._HELP_CATEGORIES:
        for _n in _ns:
            ORIG_CAT[_n] = _t

    ROB_CLASSES = (
        "rigidBodyTree", "rigidBody", "rigidBodyJoint",
        "inverseKinematics", "generalizedInverseKinematics",
        "constraintPositionTarget",
        "constraintOrientationTarget",
        "constraintCartesianBounds", "constraintAiming",
        "constraintJointBounds", "constraintPoseTarget",
        "collisionBox", "collisionCylinder",
        "collisionSphere", "collisionCapsule",
        "collisionMesh", "visualGeometry545")
    CONSTRAINT_CLASSES = (
        "constraintPositionTarget",
        "constraintOrientationTarget",
        "constraintCartesianBounds", "constraintAiming",
        "constraintJointBounds", "constraintPoseTarget")
    COLLISION_CLASSES = (
        "collisionBox", "collisionCylinder",
        "collisionSphere", "collisionCapsule",
        "collisionMesh")

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def struct_of(pairs):
        return StructArray([k for k, _ in pairs],
                           [[dict(pairs)]])

    def fields_of(v):
        if isinstance(v, StructArray) and v.shape == (1, 1):
            return v.data[0][0]
        return None

    def cls_of(v):
        f = fields_of(v)
        return f.get(CLS) if f is not None else None

    def text_arg(name, v, what):
        t = text_of(v)
        if t is None or not t.strip():
            err(name, f"{what} رشتهٔ ناتهی باشد")
        return t

    def arr_of(name, v, what):
        if text_of(v) is not None \
                or isinstance(v, (StructArray, CellArray)):
            err(name, f"{what} ماتریس عددی باشد")
        a = as_array(v)
        if isinstance(a, np.ndarray) and a.ndim > 2 \
                and all(d == 1 for d in a.shape[2:]):
            a = a.reshape(a.shape[0], a.shape[1])
        if not isinstance(a, np.ndarray) or a.ndim != 2:
            err(name, f"{what} ماتریس عددی باشد")
        if np.iscomplexobj(a):
            if np.any(a.imag != 0):
                err(name, f"{what} حقیقی باشد")
            a = a.real
        return a.astype(float)

    def finite(name, a, what):
        if np.any(~np.isfinite(a)):
            err(name, f"{what} متناهی باشد")
        return a

    def vec(name, v, what, n):
        a = finite(name, arr_of(name, v, what), what).ravel()
        if a.size != n:
            err(name, f"{what} بردار {n}عضوی باشد")
        return a

    def scalar_of(name, v, what):
        a = finite(name, arr_of(name, v, what), what)
        if a.size != 1:
            err(name, f"{what} اسکالر باشد")
        return float(a.ravel()[0])

    def bool_of(name, v, what):
        t = text_of(v)
        if t is not None:
            low = t.strip().lower()
            if low in ("on", "true"):
                return True
            if low in ("off", "false"):
                return False
            err(name, f"{what} از 'on' و 'off' باشد")
        return scalar_of(name, v, what) != 0.0

    def is_empty(v):
        if isinstance(v, (StructArray, CellArray)):
            return v.size == 0
        a = as_array(v)
        return isinstance(a, np.ndarray) and a.size == 0

    def split_nv(name, args, allowed):
        pos, opts, i = [], {}, 0
        low_map = {k.lower(): k for k in allowed}
        while i < len(args):
            t = text_of(args[i])
            if t is not None and t.strip().lower() in low_map:
                if i + 1 >= len(args):
                    err(name, f"مقدار گزینهٔ '{t}' نیست")
                opts[low_map[t.strip().lower()]] = args[i + 1]
                i += 2
            else:
                pos.append(args[i])
                i += 1
        return pos, opts

    def rng_of(it):
        r = getattr(it, "_rng", None)
        if r is None:
            r = np.random.default_rng()
            it._rng = r
        return r

    def body_name(body):
        return fields_of(body).get("Name")

    def joint_fields(body):
        return fields_of(fields_of(body).get("Joint"))

    def ensure_field(obj, key, value):
        f = fields_of(obj)
        if key not in obj.fields:
            obj.fields.append(key)
        f[key] = value
        return f

    def snapshot(body):
        if body is None or cls_of(body) != "rigidBody":
            return np.zeros((0, 0))
        f = fields_of(body)
        pairs = []
        for k in body.fields:
            v = f.get(k)
            if k == "Parent":
                v = np.zeros((0, 0))
            elif k == "Children":
                v = CellArray([])
            pairs.append((k, v))
        return struct_of(pairs)

    def sync545(f):
        bodies = f["Bodies542"]
        parents = f["Parents542"]
        base = f.get("Base")
        if base is not None and cls_of(base) == "rigidBody":
            fields_of(base)["Name"] = f.get("BaseName")
            ensure_field(base, "ParentFrame", "")
            ensure_field(base, "FrameNames",
                         CellArray([[f.get("BaseName")]]))
        f["NumBodies"] = np.array([[float(len(bodies))]])
        f["Bodies"] = CellArray([list(bodies)]) \
            if bodies else CellArray([])
        f["BodyNames"] = CellArray(
            [[body_name(b) for b in bodies]]) \
            if bodies else CellArray([])
        if "FrameNames" not in f:
            pass
        frame_names = [f.get("BaseName")] \
            + [body_name(b) for b in bodies]
        f["FrameNames"] = CellArray([frame_names])
        for body, parent in zip(bodies, parents):
            bf = fields_of(body)
            bf["Parent"] = snapshot(
                base if parent is None else parent)
            kids = [b for b, p in zip(bodies, parents)
                    if p is body]
            bf["Children"] = CellArray(
                [[snapshot(k) for k in kids]]) \
                if kids else CellArray([])
            ensure_field(
                body, "ParentFrame",
                f.get("BaseName") if parent is None
                else body_name(parent))
            ensure_field(body, "FrameNames",
                         CellArray([[body_name(body)]]))
        return f

    def tree_of(name, v):
        if cls_of(v) != "rigidBodyTree":
            err(name, "ورودی rigidBodyTree باشد")
        f = fields_of(v)
        if "FrameNames" not in v.fields:
            v.fields.append("FrameNames")
        return sync545(f)

    def body_of(name, v):
        if cls_of(v) != "rigidBody":
            err(name, "ورودی rigidBody باشد")
        jf = joint_fields(v)
        if jf is None or jf.get(CLS) != "rigidBodyJoint":
            err(name, "Joint بدن rigidBodyJoint باشد")
        return v

    def find_body(f, bname):
        for b in f["Bodies542"]:
            if body_name(b) == bname:
                return b
        return None

    def body_named(name, f, bname):
        if bname == f.get("BaseName"):
            return None
        body = find_body(f, bname)
        if body is None:
            err(name, f"بدن یا قاب '{bname}' در درخت نیست")
        return body

    def path_to(f, body):
        chain = []
        cur = body
        while cur is not None:
            chain.append(cur)
            idx = f["Bodies542"].index(cur)
            cur = f["Parents542"][idx]
        return list(reversed(chain))

    # ---------- configuration segments ----------
    def cfg_dim_of(jtype):
        return {"fixed": 0, "revolute": 1,
                "prismatic": 1, "floating": 7}[jtype]

    def vel_dim_of(jtype):
        return {"fixed": 0, "revolute": 1,
                "prismatic": 1, "floating": 6}[jtype]

    def segments(f):
        segs = []
        c = v = 0
        for b in f["Bodies542"]:
            jtype = joint_fields(b).get("Type")
            if jtype == "fixed":
                continue
            if jtype not in ("revolute", "prismatic",
                             "floating"):
                err("rigidBodyTree",
                    f"نوع مفصل '{jtype}' شناخته نیست")
            segs.append((b, jtype, c, v))
            c += cfg_dim_of(jtype)
            v += vel_dim_of(jtype)
        return segs

    def config_dim(f):
        return sum(cfg_dim_of(t) for _, t, _, _ in segments(f))

    def vel_dim(f):
        return sum(vel_dim_of(t) for _, t, _, _ in segments(f))

    def limits_of(name, body):
        jf = joint_fields(body)
        jtype = jf.get("Type")
        lim = arr_of(name, jf.get("PositionLimits"),
                     "PositionLimits")
        rows = cfg_dim_of(jtype)
        if lim.shape != (rows, 2):
            err(name, "PositionLimits ابعاد درست ندارد")
        if np.any(lim[:, 0] > lim[:, 1]):
            err(name, "PositionLimits بازهٔ [min max] باشد")
        return lim

    def home_values(name, f):
        vals = []
        for b, jtype, _, _ in segments(f):
            jf = joint_fields(b)
            home = finite(
                name,
                arr_of(name, jf.get("HomePosition"),
                       "HomePosition"),
                "HomePosition").ravel()
            if home.size != cfg_dim_of(jtype):
                err(name, "HomePosition ابعاد درست ندارد")
            lim = limits_of(name, b)
            for k in range(home.size):
                lo, hi = lim[k]
                if not np.isnan(lo) and home[k] < lo:
                    err(name, "HomePosition درون "
                        "PositionLimits باشد")
                if not np.isnan(hi) and home[k] > hi:
                    err(name, "HomePosition درون "
                        "PositionLimits باشد")
            if jtype == "floating":
                n = float(np.linalg.norm(home[:4]))
                if n == 0:
                    err(name, "کواترنیون HomePosition "
                        "ناصفر باشد")
                home = home.copy()
                home[:4] = home[:4] / n
            vals.extend(home.tolist())
        return np.array(vals, dtype=float)

    def format_config(f, values):
        values = np.asarray(values, dtype=float).ravel()
        fmt = f.get("DataFormat", "struct")
        if fmt == "row":
            return values.reshape(1, -1) if values.size \
                else np.zeros((0, 0))
        if fmt == "column":
            return values.reshape(-1, 1) if values.size \
                else np.zeros((0, 0))
        segs = segments(f)
        if not segs:
            return StructArray(
                ["JointName", "JointPosition"], [[]])
        entries = []
        for b, jtype, c, _ in segs:
            seg = values[c:c + cfg_dim_of(jtype)]
            entries.append({
                "JointName": joint_fields(b).get("Name"),
                "JointPosition": seg.reshape(1, -1)})
        return StructArray(
            ["JointName", "JointPosition"], [entries])

    def parse_config(name, f, config):
        segs = segments(f)
        dim = config_dim(f)
        fmt = f.get("DataFormat", "struct")
        if isinstance(config, StructArray):
            if fmt != "struct":
                err(name, "پیکربندی ساختاری با DataFormat "
                    "سطری یا ستونی نمی‌خواند")
            if "JointName" not in config.fields \
                    or "JointPosition" not in config.fields:
                err(name, "پیکربندی ساختار JointName و "
                    "JointPosition باشد")
            given = {}
            for row in config.data:
                for entry in row:
                    jname = text_of(entry.get("JointName"))
                    if jname is None:
                        err(name, "JointName رشته باشد")
                    given[jname] = finite(
                        name,
                        arr_of(name,
                               entry.get("JointPosition"),
                               "JointPosition"),
                        "JointPosition").ravel()
            values = np.zeros(dim)
            for b, jtype, c, _ in segs:
                jname = joint_fields(b).get("Name")
                if jname not in given:
                    err(name, f"مفصل '{jname}' در "
                        "پیکربندی نیست")
                seg = given[jname]
                if seg.size != cfg_dim_of(jtype):
                    err(name, f"JointPosition مفصل "
                        f"'{jname}' ابعاد درست ندارد")
                values[c:c + seg.size] = seg
            return values
        if fmt == "struct":
            err(name, "پیکربندی برداری DataFormat سطری یا "
                "ستونی می‌خواهد")
        a = finite(name, arr_of(name, config,
                                "configuration"),
                   "configuration")
        if fmt == "row" and a.shape[0] != 1 and a.size:
            err(name, "پیکربندی بردار سطری باشد")
        if fmt == "column" and a.shape[1] != 1 and a.size:
            err(name, "پیکربندی بردار ستونی باشد")
        values = a.ravel()
        if values.size != dim:
            err(name, "طول پیکربندی برابر شمار درایه‌های "
                "مفصل‌های غیرfixed باشد")
        return values.astype(float)

    def require_row_col(name, f):
        if f.get("DataFormat", "struct") not in ("row",
                                                 "column"):
            err(name, f"{name} DataFormat سطری یا ستونی "
                "می‌خواهد")

    def format_vector(f, values):
        values = np.asarray(values, dtype=float).ravel()
        if f.get("DataFormat") == "column":
            return values.reshape(-1, 1)
        return values.reshape(1, -1)

    def parse_vector(name, f, v, dim, what):
        a = finite(name, arr_of(name, v, what), what)
        fmt = f.get("DataFormat")
        if fmt == "row" and a.shape[0] != 1 and a.size:
            err(name, f"{what} بردار سطری باشد")
        if fmt == "column" and a.shape[1] != 1 and a.size:
            err(name, f"{what} بردار ستونی باشد")
        out = a.ravel()
        if out.size != dim:
            err(name, f"طول {what} برابر {dim} باشد")
        return out.astype(float)

    # ---------- kinematics ----------
    def axis_of(name, body):
        axis = vec(name, joint_fields(body).get("JointAxis"),
                   "JointAxis", 3)
        n = float(np.linalg.norm(axis))
        if n == 0:
            err(name, "JointAxis ناصفر باشد")
        return axis / n

    def quat_rot(name, q):
        n = float(np.linalg.norm(q))
        if n == 0:
            err(name, "کواترنیون پیکربندی ناصفر باشد")
        w, x, y, z = q / n
        return np.array([
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w),
             2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z),
             2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w),
             1 - 2 * (x * x + y * y)]])

    def motion545(name, body, seg):
        jtype = joint_fields(body).get("Type")
        t = np.eye(4)
        if jtype == "fixed":
            return t
        if jtype == "floating":
            t[:3, :3] = quat_rot(name, seg[:4])
            t[:3, 3] = seg[4:7]
            return t
        axis = axis_of(name, body)
        if jtype == "prismatic":
            t[:3, 3] = axis * seg[0]
            return t
        k = np.array([[0.0, -axis[2], axis[1]],
                      [axis[2], 0.0, -axis[0]],
                      [-axis[1], axis[0], 0.0]])
        t[:3, :3] = np.eye(3) + math.sin(seg[0]) * k \
            + (1.0 - math.cos(seg[0])) * (k @ k)
        return t

    def kinematics(name, f, values):
        values = np.asarray(values, dtype=float).ravel()
        seg_map = {}
        for b, jtype, c, _ in segments(f):
            seg_map[id(b)] = values[c:c + cfg_dim_of(jtype)]
        transforms = {}
        joint_frames = {}

        def resolve(body):
            if id(body) in transforms:
                return transforms[id(body)]
            idx = f["Bodies542"].index(body)
            parent = f["Parents542"][idx]
            t_parent = resolve(parent) \
                if parent is not None else np.eye(4)
            jf = joint_fields(body)
            j2p = np.asarray(
                jf.get("JointToParentTransform"), dtype=float)
            c2j = np.asarray(
                jf.get("ChildToJointTransform"), dtype=float)
            if j2p.shape != (4, 4) or c2j.shape != (4, 4):
                err(name, "تبدیل‌های ثابت مفصل 4-by-4 باشند")
            joint_frames[id(body)] = t_parent @ j2p
            seg = seg_map.get(id(body), np.zeros(0))
            t = joint_frames[id(body)] \
                @ motion545(name, body, seg) @ c2j
            transforms[id(body)] = t
            return t

        for b in f["Bodies542"]:
            resolve(b)
        return transforms, joint_frames

    def dofs_of(name, f, joint_frames, values=None):
        """Velocity DOFs: dict(body, kind, axis, origin).

        For a floating joint the rotation centre is the
        predecessor origin shifted by the configuration
        translation, because the motion transform is
        [R(q) t] with t fixed in the predecessor frame.
        """
        dofs = []
        for b, jtype, c, v in segments(f):
            frame = joint_frames[id(b)]
            rot = frame[:3, :3]
            origin = frame[:3, 3]
            if jtype == "floating" and values is not None:
                origin = origin + rot @ values[c + 4:c + 7]
            if jtype == "revolute":
                dofs.append({
                    "body": b, "kind": "ang",
                    "axis": rot @ axis_of(name, b),
                    "origin": origin, "rot": rot,
                    "jtype": jtype, "vel0": v})
            elif jtype == "prismatic":
                dofs.append({
                    "body": b, "kind": "lin",
                    "axis": rot @ axis_of(name, b),
                    "origin": origin, "rot": rot,
                    "jtype": jtype, "vel0": v})
            else:  # floating: [omega; v] in predecessor
                for k in range(3):
                    dofs.append({
                        "body": b, "kind": "ang",
                        "axis": rot[:, k].copy(),
                        "origin": origin, "rot": rot,
                        "jtype": jtype, "vel0": v})
                for k in range(3):
                    dofs.append({
                        "body": b, "kind": "lin",
                        "axis": rot[:, k].copy(),
                        "origin": origin, "rot": rot,
                        "jtype": jtype, "vel0": v})
        return dofs

    def point_jacobian(f, dofs, chain_ids, point):
        jac = np.zeros((3, len(dofs)))
        for j, d in enumerate(dofs):
            if id(d["body"]) not in chain_ids:
                continue
            if d["kind"] == "lin":
                jac[:, j] = d["axis"]
            else:
                jac[:, j] = np.cross(
                    d["axis"], point - d["origin"])
        return jac

    def angular_jacobian(dofs, chain_ids):
        jac = np.zeros((3, len(dofs)))
        for j, d in enumerate(dofs):
            if id(d["body"]) in chain_ids \
                    and d["kind"] == "ang":
                jac[:, j] = d["axis"]
        return jac

    def body_jacobians(name, f, values):
        transforms, joint_frames = kinematics(name, f, values)
        dofs = dofs_of(name, f, joint_frames, values)
        return transforms, joint_frames, dofs

    def geometric_jacobian545(it, a):
        name = "geometricJacobian"
        if len(a) not in (3, 4):
            err(name, "geometricJacobian(robot,configuration,"
                "endeffectorname[,referenceframe]) می‌خواهد")
        f = tree_of(name, a[0])
        values = parse_config(name, f, a[1])
        ee = body_named(name, f,
                        text_arg(name, a[2],
                                 "endeffectorname"))
        transforms, _, dofs = body_jacobians(name, f, values)
        if ee is None:
            jac = np.zeros((6, len(dofs)))
        else:
            chain = {id(b) for b in path_to(f, ee)}
            jac = np.vstack([
                angular_jacobian(dofs, chain),
                point_jacobian(
                    f, dofs, chain,
                    transforms[id(ee)][:3, 3])])
        if len(a) == 4:
            ref_name = text_arg(name, a[3], "referenceframe")
            ref = body_named(name, f, ref_name)
            if ref is not None:
                rot = transforms[id(ref)][:3, :3]
                jac = np.vstack([rot.T @ jac[:3],
                                 rot.T @ jac[3:]])
        return jac

    def get_transform545(it, a):
        name = "getTransform"
        if len(a) not in (3, 4):
            err(name, "getTransform(robot,configuration,"
                "bodyname[,targetbody]) می‌خواهد")
        f = tree_of(name, a[0])
        values = parse_config(name, f, a[1])
        transforms, _ = kinematics(name, f, values)
        source = body_named(name, f,
                            text_arg(name, a[2], "bodyname"))
        t_source = np.eye(4) if source is None \
            else transforms[id(source)]
        if len(a) == 3:
            return t_source
        target = body_named(name, f,
                            text_arg(name, a[3], "targetbody"))
        t_target = np.eye(4) if target is None \
            else transforms[id(target)]
        return np.linalg.inv(t_target) @ t_source

    def home_configuration545(it, a):
        name = "homeConfiguration"
        if len(a) != 1:
            err(name, "homeConfiguration(robot) می‌خواهد")
        f = tree_of(name, a[0])
        return format_config(f, home_values(name, f))

    def random_configuration545(it, a):
        name = "randomConfiguration"
        if len(a) != 1:
            err(name, "randomConfiguration(robot) می‌خواهد")
        f = tree_of(name, a[0])
        rng = rng_of(it)
        values = np.zeros(config_dim(f))
        for b, jtype, c, _ in segments(f):
            lim = limits_of(name, b)
            if jtype == "floating":
                q = rng.standard_normal(4)
                q = q / np.linalg.norm(q)
                values[c:c + 4] = q
                for k in range(3):
                    lo, hi = lim[4 + k]
                    if not (np.isfinite(lo)
                            and np.isfinite(hi)):
                        err(name, "حدود موقعیت مفصل شناور "
                            "متناهی باشد")
                    values[c + 4 + k] = rng.uniform(lo, hi)
            else:
                lo, hi = lim[0]
                if not (np.isfinite(lo) and np.isfinite(hi)):
                    err(name, "PositionLimits متناهی باشد تا "
                        "پیکربندی تصادفی ساخته شود")
                values[c] = rng.uniform(lo, hi)
        return format_config(f, values)

    def center_of_mass545(it, a):
        name = "centerOfMass"
        if len(a) not in (1, 2):
            err(name, "centerOfMass(robot[,configuration]) "
                "می‌خواهد")
        f = tree_of(name, a[0])
        require_row_col(name, f)
        values = home_values(name, f) if len(a) == 1 \
            else parse_config(name, f, a[1])
        transforms, _, dofs = body_jacobians(name, f, values)
        total = 0.0
        com = np.zeros(3)
        jac = np.zeros((3, len(dofs)))
        for b in f["Bodies542"]:
            bf = fields_of(b)
            mass = scalar_of(name, bf.get("Mass"), "Mass")
            if mass < 0:
                err(name, "Mass نامنفی باشد")
            local = vec(name, bf.get("CenterOfMass"),
                        "CenterOfMass", 3)
            point = (transforms[id(b)]
                     @ np.append(local, 1.0))[:3]
            total += mass
            com += mass * point
            chain = {id(x) for x in path_to(f, b)}
            jac += mass * point_jacobian(f, dofs, chain,
                                         point)
        if total == 0:
            err(name, "جرم کل ربات صفر است")
        return multi_out(it, [(com / total).reshape(1, 3),
                              jac / total])

    # ---------- dynamics ----------
    def gravity_of(name, f):
        return vec(name, f.get("Gravity"), "Gravity", 3)

    def inertia_com(name, body):
        bf = fields_of(body)
        mass = scalar_of(name, bf.get("Mass"), "Mass")
        if mass < 0:
            err(name, "Mass نامنفی باشد")
        com = vec(name, bf.get("CenterOfMass"),
                  "CenterOfMass", 3)
        iv = vec(name, bf.get("Inertia"), "Inertia", 6)
        i_origin = np.array([
            [iv[0], iv[5], iv[4]],
            [iv[5], iv[1], iv[3]],
            [iv[4], iv[3], iv[2]]])
        i_com = i_origin - mass * (
            float(com @ com) * np.eye(3)
            - np.outer(com, com))
        return mass, com, i_com

    def mass_matrix_calc(name, f, values):
        transforms, _, dofs = body_jacobians(name, f, values)
        n = len(dofs)
        mat = np.zeros((n, n))
        for b in f["Bodies542"]:
            mass, com, i_com = inertia_com(name, b)
            rot = transforms[id(b)][:3, :3]
            point = (transforms[id(b)]
                     @ np.append(com, 1.0))[:3]
            chain = {id(x) for x in path_to(f, b)}
            jc = point_jacobian(f, dofs, chain, point)
            jw = angular_jacobian(dofs, chain)
            mat += mass * (jc.T @ jc) \
                + jw.T @ (rot @ i_com @ rot.T) @ jw
        return 0.5 * (mat + mat.T)

    def inverse_dynamics_calc(name, f, values, qd, qdd,
                              gravity, fext_bodies):
        transforms, joint_frames, dofs = body_jacobians(
            name, f, values)
        n = len(dofs)
        # angular velocity of each body and of each
        # predecessor frame
        omega_body = {}
        for b in f["Bodies542"]:
            chain = {id(x) for x in path_to(f, b)}
            omega_body[id(b)] = \
                angular_jacobian(dofs, chain) @ qd
        tau = np.zeros(n)
        for b in f["Bodies542"]:
            mass, com, i_com = inertia_com(name, b)
            rot = transforms[id(b)][:3, :3]
            point = (transforms[id(b)]
                     @ np.append(com, 1.0))[:3]
            chain_bodies = path_to(f, b)
            chain = {id(x) for x in chain_bodies}
            jc = point_jacobian(f, dofs, chain, point)
            jw = angular_jacobian(dofs, chain)
            vc = jc @ qd
            omega = omega_body[id(b)]
            # Jacobian time derivatives, column by column
            jc_dot = np.zeros_like(jc)
            jw_dot = np.zeros_like(jw)
            for j, d in enumerate(dofs):
                if id(d["body"]) not in chain:
                    continue
                idx = f["Bodies542"].index(d["body"])
                parent = f["Parents542"][idx]
                omega_pred = np.zeros(3) if parent is None \
                    else omega_body[id(parent)]
                axis_dot = np.cross(omega_pred, d["axis"])
                if d["kind"] == "ang":
                    jw_dot[:, j] = axis_dot
                    parent_chain = set()
                    if parent is not None:
                        parent_chain = {
                            id(x) for x in path_to(f, parent)}
                    v_origin = point_jacobian(
                        f, dofs, parent_chain,
                        d["origin"]) @ qd
                    if d.get("jtype") == "floating":
                        v_origin = v_origin + d["rot"] @ qd[
                            d["vel0"] + 3:d["vel0"] + 6]
                    jc_dot[:, j] = np.cross(
                        axis_dot, point - d["origin"]) \
                        + np.cross(d["axis"], vc - v_origin)
                else:
                    jc_dot[:, j] = axis_dot
            alpha = jw @ qdd + jw_dot @ qd
            a_com = jc @ qdd + jc_dot @ qd
            i_world = rot @ i_com @ rot.T
            moment = i_world @ alpha \
                + np.cross(omega, i_world @ omega)
            force = mass * (a_com - gravity)
            tau += jw.T @ moment + jc.T @ force
            if fext_bodies is not None:
                wrench = fext_bodies.get(id(b))
                if wrench is not None \
                        and np.any(wrench != 0):
                    jv0 = point_jacobian(
                        f, dofs, chain, np.zeros(3))
                    tau -= jw.T @ wrench[:3] \
                        + jv0.T @ wrench[3:]
        return tau

    def parse_fext(name, f, v):
        bodies = f["Bodies542"]
        m = len(bodies)
        if v is None or is_empty(v):
            return None
        a = finite(name, arr_of(name, v, "fext"), "fext")
        fmt = f.get("DataFormat")
        out = {}
        if fmt == "row" and a.shape == (m, 6):
            rows = a
            for b, row in zip(bodies, rows):
                out[id(b)] = row.copy()
            return out
        if fmt == "column" and a.shape == (6, m):
            for k, b in enumerate(bodies):
                out[id(b)] = a[:, k].copy()
            return out
        # velocity-DOF-shaped matrix (documented output
        # wording): row/column per velocity DOF, mapped to
        # the body owning that DOF
        n = vel_dim(f)
        if fmt == "row" and a.shape == (n, 6):
            rows = a
        elif fmt == "column" and a.shape == (6, n):
            rows = a.T
        else:
            err(name, "fext ابعاد درست ندارد")
        segs = segments(f)
        for b, jtype, _, v0 in segs:
            acc = np.zeros(6)
            for k in range(vel_dim_of(jtype)):
                acc = acc + rows[v0 + k]
            out[id(b)] = acc
        return out

    def dyn_args(name, f, a, kinds):
        """Optional trailing config/vel/acc/torque/fext."""
        values = home_values(name, f)
        n = vel_dim(f)
        vecs = {k: np.zeros(n) for k in kinds}
        fext = None
        args = list(a[1:])
        if args:
            if not is_empty(args[0]):
                values = parse_config(name, f, args[0])
            args = args[1:]
        for kind in kinds:
            if not args:
                break
            v = args.pop(0)
            if kind == "fext":
                fext = parse_fext(name, f, v)
            elif not is_empty(v):
                vecs[kind] = parse_vector(
                    name, f, v, n, kind)
        if args:
            err(name, f"{name} آرگومان اضافی دارد")
        return values, vecs, fext

    def mass_matrix545(it, a):
        name = "massMatrix"
        if len(a) not in (1, 2):
            err(name, "massMatrix(robot[,configuration]) "
                "می‌خواهد")
        f = tree_of(name, a[0])
        require_row_col(name, f)
        values, _, _ = dyn_args(name, f, a, [])
        return mass_matrix_calc(name, f, values)

    def gravity_torque545(it, a):
        name = "gravityTorque"
        if len(a) not in (1, 2):
            err(name, "gravityTorque(robot[,configuration]) "
                "می‌خواهد")
        f = tree_of(name, a[0])
        require_row_col(name, f)
        values, _, _ = dyn_args(name, f, a, [])
        n = vel_dim(f)
        tau = inverse_dynamics_calc(
            name, f, values, np.zeros(n), np.zeros(n),
            gravity_of(name, f), None)
        return format_vector(f, tau)

    def velocity_product545(it, a):
        name = "velocityProduct"
        if len(a) not in (1, 2, 3):
            err(name, "velocityProduct(robot,configuration,"
                "jointVel) می‌خواهد")
        f = tree_of(name, a[0])
        require_row_col(name, f)
        values, vecs, _ = dyn_args(name, f, a, ["jointVel"])
        n = vel_dim(f)
        tau = inverse_dynamics_calc(
            name, f, values, vecs["jointVel"], np.zeros(n),
            np.zeros(3), None)
        return format_vector(f, tau)

    def inverse_dynamics545(it, a):
        name = "inverseDynamics"
        if not 1 <= len(a) <= 5:
            err(name, "inverseDynamics(robot,configuration,"
                "jointVel,jointAccel,fext) می‌خواهد")
        f = tree_of(name, a[0])
        require_row_col(name, f)
        values, vecs, fext = dyn_args(
            name, f, a, ["jointVel", "jointAccel", "fext"])
        tau = inverse_dynamics_calc(
            name, f, values, vecs["jointVel"],
            vecs["jointAccel"], gravity_of(name, f), fext)
        return format_vector(f, tau)

    def forward_dynamics545(it, a):
        name = "forwardDynamics"
        if not 1 <= len(a) <= 5:
            err(name, "forwardDynamics(robot,configuration,"
                "jointVel,jointTorq,fext) می‌خواهد")
        f = tree_of(name, a[0])
        require_row_col(name, f)
        values, vecs, fext = dyn_args(
            name, f, a, ["jointVel", "jointTorq", "fext"])
        n = vel_dim(f)
        if n == 0:
            return format_vector(f, np.zeros(0))
        bias = inverse_dynamics_calc(
            name, f, values, vecs["jointVel"], np.zeros(n),
            gravity_of(name, f), fext)
        mat = mass_matrix_calc(name, f, values)
        try:
            qdd = np.linalg.solve(
                mat, vecs["jointTorq"] - bias)
        except np.linalg.LinAlgError:
            err(name, "ماتریس جرم تکین است")
        return format_vector(f, qdd)

    def external_force545(it, a):
        name = "externalForce"
        if len(a) not in (3, 4):
            err(name, "externalForce(robot,bodyname,wrench"
                "[,configuration]) می‌خواهد")
        f = tree_of(name, a[0])
        require_row_col(name, f)
        bname = text_arg(name, a[1], "bodyname")
        body = find_body(f, bname)
        if body is None:
            err(name, f"بدن یا قاب '{bname}' در درخت نیست؛ "
                "قاب افزوده ساخته نشده است")
        wrench = vec(name, a[2], "wrench", 6)
        if len(a) == 4:
            values = parse_config(name, f, a[3])
            transforms, _ = kinematics(name, f, values)
            t = transforms[id(body)]
            force = t[:3, :3] @ wrench[3:]
            moment = t[:3, :3] @ wrench[:3] \
                + np.cross(t[:3, 3], force)
            wrench = np.concatenate([moment, force])
        bodies = f["Bodies542"]
        mat = np.zeros((len(bodies), 6))
        mat[bodies.index(body)] = wrench
        if f.get("DataFormat") == "column":
            return mat.T
        return mat

    # ---------- IK / GIK ----------
    def solver_params():
        # Defaults are this implementation's, labelled in
        # the module docstring: the exact MATLAB default
        # struct was not in the extracted official pages.
        return struct_of([
            ("AllowRandomRestart", np.array([[1.0]])),
            ("MaxIterations", np.array([[1000.0]])),
            ("MaxTime", np.array([[10.0]])),
            ("GradientTolerance", np.array([[1e-8]])),
            ("SolutionTolerance", np.array([[1e-6]])),
            ("StepTolerance", np.array([[1e-10]])),
        ])

    def make_solver(cls, args, name):
        pos, opts = split_nv(
            name, args,
            ["RigidBodyTree", "SolverAlgorithm",
             "SolverParameters", "ConstraintInputs"])
        if pos:
            err(name, f"{name} فقط گزینهٔ نام-مقدار می‌گیرد")
        tree = opts.get("RigidBodyTree")
        if tree is not None:
            tree_of(name, tree)
        algo = "BFGSGradientProjection"
        if "SolverAlgorithm" in opts:
            algo = text_arg(name, opts["SolverAlgorithm"],
                            "SolverAlgorithm")
            if algo not in ("BFGSGradientProjection",
                            "LevenbergMarquardt"):
                err(name, "SolverAlgorithm از "
                    "BFGSGradientProjection و "
                    "LevenbergMarquardt باشد")
        params = opts.get("SolverParameters",
                          solver_params())
        if not isinstance(params, StructArray):
            err(name, "SolverParameters ساختار باشد")
        pairs = [("RigidBodyTree", tree if tree is not None
                  else np.zeros((0, 0))),
                 ("SolverAlgorithm", algo),
                 ("SolverParameters", params)]
        if cls == "generalizedInverseKinematics":
            inputs = opts.get("ConstraintInputs",
                              CellArray([]))
            if not isinstance(inputs, CellArray):
                err(name, "ConstraintInputs سلول رشته باشد")
            kinds = []
            for row in inputs.data:
                for entry in row:
                    t = text_of(entry)
                    if t is None:
                        err(name, "ConstraintInputs سلول "
                            "رشته باشد")
                    kinds.append(t)
            allowed = {
                "position": "constraintPositionTarget",
                "orientation":
                    "constraintOrientationTarget",
                "pose": "constraintPoseTarget",
                "aiming": "constraintAiming",
                "cartesian": "constraintCartesianBounds",
                "jointbounds": "constraintJointBounds",
                "joint": "constraintJointBounds",
                "distance": None,
                "revolutejoint": None,
                "prismaticjoint": None,
                "fixedjoint": None,
            }
            for k in kinds:
                if k.lower() not in allowed:
                    err(name, f"نوع قید '{k}' شناخته نیست")
                if allowed[k.lower()] is None:
                    err(name, f"قید '{k}' ساخته نشده است")
            pairs = [("NumConstraints",
                      np.array([[float(len(kinds))]])),
                     ("ConstraintInputs", inputs)] + pairs
        pairs.append((CLS, cls))
        return struct_of(pairs)

    def inverse_kinematics_ctor(it, a):
        return make_solver("inverseKinematics", a,
                           "inverseKinematics")

    def generalized_ik_ctor(it, a):
        return make_solver("generalizedInverseKinematics",
                           a, "generalizedInverseKinematics")

    def solver_tree(name, obj):
        f = fields_of(obj)
        tree = f.get("RigidBodyTree")
        if cls_of(tree) != "rigidBodyTree":
            err(name, "RigidBodyTree حل‌کننده تنظیم نشده است")
        return tree, tree_of(name, tree)

    def check_no_floating(name, f):
        for _, jtype, _, _ in segments(f):
            if jtype == "floating":
                err(name, "مفصل floating در حل‌کنندهٔ "
                    "سینماتیک معکوس پشتیبانی نمی‌شود")

    def joint_bounds(name, f):
        lo = []
        hi = []
        for b, jtype, _, _ in segments(f):
            lim = limits_of(name, b)[0]
            lo.append(lim[0] if np.isfinite(lim[0])
                      else -np.inf)
            hi.append(lim[1] if np.isfinite(lim[1])
                      else np.inf)
        return np.array(lo), np.array(hi)

    def param_of(obj, key, default):
        params = fields_of(obj).get("SolverParameters")
        pf = fields_of(params)
        if pf is None or key not in pf:
            return default
        v = pf[key]
        t = text_of(v)
        if t is not None:
            return 1.0 if t.lower() in ("on", "true") else 0.0
        a = np.asarray(v, dtype=float)
        return float(a.ravel()[0]) if a.size else default

    def rotvec_of(rot):
        cosang = (np.trace(rot) - 1.0) / 2.0
        cosang = min(1.0, max(-1.0, cosang))
        ang = math.acos(cosang)
        if ang < 1e-12:
            return 0.5 * np.array([
                rot[2, 1] - rot[1, 2],
                rot[0, 2] - rot[2, 0],
                rot[1, 0] - rot[0, 1]])
        if math.pi - ang < 1e-6:
            diag = np.maximum(np.diag(rot) + 1.0, 0.0)
            axis = np.sqrt(diag / 2.0)
            if rot[2, 1] - rot[1, 2] < 0:
                axis[0] = -axis[0]
            if rot[0, 2] - rot[2, 0] < 0:
                axis[1] = -axis[1]
            if rot[1, 0] - rot[0, 1] < 0:
                axis[2] = -axis[2]
            n = np.linalg.norm(axis)
            if n == 0:
                axis = np.array([1.0, 0.0, 0.0])
            else:
                axis = axis / n
            return ang * axis
        scale = ang / (2.0 * math.sin(ang))
        return scale * np.array([
            rot[2, 1] - rot[1, 2],
            rot[0, 2] - rot[2, 0],
            rot[1, 0] - rot[0, 1]])

    def lm_solve(it, name, obj, f, residual_jac, q0):
        lo, hi = joint_bounds(name, f)
        max_iter = int(param_of(obj, "MaxIterations", 1000))
        tol = param_of(obj, "SolutionTolerance", 1e-6)
        allow_restart = param_of(
            obj, "AllowRandomRestart",
            param_of(obj, "AllowRandomRestarts", 1.0)) != 0
        rng = rng_of(it)

        def run(q):
            q = np.minimum(np.maximum(q, lo), hi)
            lam = 1e-6
            r, jac = residual_jac(q)
            cost = float(r @ r)
            iters = 0
            for iters in range(1, max_iter + 1):
                if math.sqrt(cost) <= tol:
                    break
                grad = jac.T @ r
                if np.max(np.abs(grad)) < param_of(
                        obj, "GradientTolerance", 1e-8) \
                        and lam > 1e-3:
                    break
                step = None
                for _ in range(50):
                    try:
                        dq = np.linalg.solve(
                            jac.T @ jac
                            + lam * np.eye(len(q)), -grad)
                    except np.linalg.LinAlgError:
                        lam *= 10.0
                        continue
                    q_new = np.minimum(
                        np.maximum(q + dq, lo), hi)
                    r_new, jac_new = residual_jac(q_new)
                    cost_new = float(r_new @ r_new)
                    if cost_new < cost:
                        step = (q_new, r_new, jac_new,
                                cost_new)
                        lam = max(lam / 3.0, 1e-12)
                        break
                    lam *= 10.0
                    if lam > 1e12:
                        break
                if step is None:
                    break
                q, r, jac, cost = step
            return q, math.sqrt(cost), iters

        q, err_norm, iters = run(q0.copy())
        restarts = 0
        while err_norm > tol and allow_restart \
                and restarts < 10:
            restarts += 1
            q_rand = np.where(
                np.isfinite(lo) & np.isfinite(hi),
                rng.uniform(
                    np.where(np.isfinite(lo), lo, -math.pi),
                    np.where(np.isfinite(hi), hi, math.pi)),
                rng.uniform(-math.pi, math.pi, size=len(q0)))
            q2, e2, i2 = run(q_rand)
            iters += i2
            if e2 < err_norm:
                q, err_norm = q2, e2
        success = err_norm <= tol
        info = struct_of([
            ("Iterations", np.array([[float(iters)]])),
            ("NumRandomRestarts",
             np.array([[float(restarts)]])),
            ("PoseErrorNorm", np.array([[err_norm]])),
            ("ExitFlag",
             np.array([[1.0 if success else 0.0]])),
            ("Status", "success" if success
             else "best available"),
        ])
        return q, info

    def run_ik(it, obj, a):
        name = "inverseKinematics"
        if len(a) != 4:
            err(name, "step(ik,endeffector,pose,weights,"
                "initialguess) می‌خواهد")
        _, f = solver_tree(name, obj)
        check_no_floating(name, f)
        ee = body_named(name, f,
                        text_arg(name, a[0], "endeffector"))
        pose = finite(name, arr_of(name, a[1], "pose"),
                      "pose")
        if pose.shape != (4, 4):
            err(name, "pose تبدیل همگن 4-by-4 باشد")
        weights = vec(name, a[2], "weights", 6)
        q0 = parse_config(name, f, a[3])

        def residual_jac(q):
            transforms, _, dofs = body_jacobians(name, f, q)
            t = np.eye(4) if ee is None \
                else transforms[id(ee)]
            e_o = rotvec_of(pose[:3, :3] @ t[:3, :3].T)
            e_p = pose[:3, 3] - t[:3, 3]
            r = np.concatenate([weights[:3] * e_o,
                                weights[3:] * e_p])
            if ee is None:
                jac = np.zeros((6, len(dofs)))
            else:
                chain = {id(b) for b in path_to(f, ee)}
                jac = np.vstack([
                    angular_jacobian(dofs, chain),
                    point_jacobian(f, dofs, chain,
                                   t[:3, 3])])
            jac_r = -np.diag(weights) @ jac
            return r, jac_r

        q, info = lm_solve(it, name, obj, f, residual_jac,
                           q0)
        return [format_config(f, q), info]

    # ---------- GIK constraints ----------
    def constraint_ctor(cls, allowed):
        def ctor(it, a):
            name = cls
            pos, opts = split_nv(name, a, allowed)
            if len(pos) != 1:
                err(name, f"{name}(endeffector) می‌خواهد")
            ee = text_arg(name, pos[0], "endeffector")
            defaults = {
                "ReferenceBody": "",
                "Weights": np.array([[1.0]]),
            }
            if cls == "constraintPositionTarget":
                defaults.update({
                    "TargetPosition": np.zeros((1, 3)),
                    "PositionTolerance":
                        np.array([[0.0]]),
                })
            elif cls == "constraintOrientationTarget":
                defaults.update({
                    "TargetOrientation":
                        np.array([[1.0, 0.0, 0.0, 0.0]]),
                    "OrientationTolerance":
                        np.array([[0.0]]),
                    "AngularTolerance": np.array([[0.0]]),
                })
            elif cls == "constraintCartesianBounds":
                defaults.update({
                    "TargetTransform": np.eye(4),
                    "Bounds": np.array(
                        [[-np.inf, np.inf]] * 3),
                    "Weights": np.ones((1, 3)),
                })
            elif cls == "constraintAiming":
                defaults.update({
                    "TargetPoint": np.zeros((1, 3)),
                    "AngularTolerance": np.array([[0.0]]),
                })
            elif cls == "constraintJointBounds":
                defaults.update({
                    "Bounds": np.zeros((0, 2)),
                })
            elif cls == "constraintPoseTarget":
                defaults.update({
                    "TargetTransform": np.eye(4),
                    "PositionTolerance":
                        np.array([[0.0]]),
                    "OrientationTolerance":
                        np.array([[0.0]]),
                    "Weights": np.ones((1, 2)),
                })
            pairs = [("EndEffector", ee)]
            for key in allowed:
                if key in opts:
                    pairs.append((key, opts[key]))
                elif key in defaults:
                    pairs.append((key, defaults[key]))
            pairs.append((CLS, cls))
            return struct_of(pairs)
        return ctor

    def rel_transform(name, f, transforms, cf):
        ee_name = cf.get("EndEffector")
        ee = body_named(name, f, ee_name)
        t_ee = np.eye(4) if ee is None \
            else transforms[id(ee)]
        ref_name = cf.get("ReferenceBody", "")
        if ref_name:
            ref = body_named(name, f, ref_name)
            t_ref = np.eye(4) if ref is None \
                else transforms[id(ref)]
            return np.linalg.inv(t_ref) @ t_ee
        return t_ee

    def deadzone(err_vec, tol):
        n = float(np.linalg.norm(err_vec))
        if n <= tol or n == 0:
            return np.zeros_like(err_vec)
        return err_vec * ((n - tol) / n)

    def constraint_residual(name, f, q, con):
        cf = fields_of(con)
        cls = cf.get(CLS)
        transforms, _ = kinematics(name, f, q)
        weights = np.asarray(
            cf.get("Weights", np.array([[1.0]])),
            dtype=float).ravel()
        if cls == "constraintJointBounds":
            bounds = np.asarray(cf.get("Bounds"),
                                dtype=float)
            if bounds.size == 0:
                return np.zeros(0)
            if bounds.shape != (len(q), 2):
                err(name, "Bounds قید مفصلی n-by-2 باشد")
            w = weights[0] if weights.size == 1 else None
            viol = np.maximum(bounds[:, 0] - q, 0.0) \
                + np.maximum(q - bounds[:, 1], 0.0)
            sign = np.where(q < bounds[:, 0], -1.0, 1.0)
            r = sign * viol
            return (w * r) if w is not None \
                else weights * r
        t = rel_transform(name, f, transforms, cf)
        if cls == "constraintPositionTarget":
            target = np.asarray(cf["TargetPosition"],
                                dtype=float).ravel()
            tol = float(np.asarray(
                cf.get("PositionTolerance", 0.0),
                dtype=float).ravel()[0])
            r = deadzone(target - t[:3, 3], tol)
            w = weights if weights.size == 3 \
                else np.full(3, weights[0])
            return w * r
        if cls == "constraintOrientationTarget":
            target_q = np.asarray(
                cf["TargetOrientation"], dtype=float).ravel()
            if target_q.size != 4:
                err(name, "TargetOrientation کواترنیون "
                    "چهارعضوی باشد")
            r_target = quat_rot(name, target_q)
            tol = float(np.asarray(
                cf.get("OrientationTolerance",
                       cf.get("AngularTolerance", 0.0)),
                dtype=float).ravel()[0])
            e = deadzone(
                rotvec_of(r_target @ t[:3, :3].T), tol)
            w = weights if weights.size == 3 \
                else np.full(3, weights[0])
            return w * e
        if cls == "constraintCartesianBounds":
            target = np.asarray(cf["TargetTransform"],
                                dtype=float).reshape(4, 4)
            bounds = np.asarray(cf["Bounds"], dtype=float)
            if bounds.shape != (3, 2):
                err(name, "Bounds دکارتی 3-by-2 باشد")
            rel = np.linalg.inv(target) @ t
            p = rel[:3, 3]
            viol = np.maximum(bounds[:, 0] - p, 0.0) \
                + np.maximum(p - bounds[:, 1], 0.0)
            sign = np.where(p < bounds[:, 0], -1.0, 1.0)
            w = weights if weights.size == 3 \
                else np.full(3, weights[0])
            return w * sign * viol
        if cls == "constraintAiming":
            target = np.asarray(cf["TargetPoint"],
                                dtype=float).ravel()
            tol = float(np.asarray(
                cf.get("AngularTolerance", 0.0),
                dtype=float).ravel()[0])
            z_axis = t[:3, 2]
            to_target = target - t[:3, 3]
            n = float(np.linalg.norm(to_target))
            if n == 0:
                return np.zeros(3)
            direction = to_target / n
            cross = np.cross(z_axis, direction)
            angle = math.asin(min(1.0, float(
                np.linalg.norm(cross))))
            if float(z_axis @ direction) < 0:
                angle = math.pi - angle
            if angle <= tol:
                return np.zeros(3)
            scale = (angle - tol) / max(angle, 1e-12)
            return weights[0] * cross * scale \
                if np.linalg.norm(cross) > 0 else \
                weights[0] * np.array([angle - tol, 0, 0])
        if cls == "constraintPoseTarget":
            target = np.asarray(cf["TargetTransform"],
                                dtype=float).reshape(4, 4)
            ptol = float(np.asarray(
                cf.get("PositionTolerance", 0.0),
                dtype=float).ravel()[0])
            otol = float(np.asarray(
                cf.get("OrientationTolerance", 0.0),
                dtype=float).ravel()[0])
            e_p = deadzone(target[:3, 3] - t[:3, 3], ptol)
            e_o = deadzone(
                rotvec_of(target[:3, :3] @ t[:3, :3].T),
                otol)
            w = weights if weights.size == 2 \
                else np.full(2, weights[0])
            return np.concatenate([w[1] * e_o, w[0] * e_p]) \
                if False else np.concatenate(
                    [w[0] * e_p, w[1] * e_o])
        err(name, f"قید '{cls}' شناخته نیست")

    def run_gik(it, obj, a):
        name = "generalizedInverseKinematics"
        if len(a) < 1:
            err(name, "step(gik,initialguess,constraints...)"
                " می‌خواهد")
        _, f = solver_tree(name, obj)
        check_no_floating(name, f)
        q0 = parse_config(name, f, a[0])
        cons = list(a[1:])
        declared = fields_of(obj).get("ConstraintInputs")
        declared_kinds = []
        if isinstance(declared, CellArray):
            for row in declared.data:
                for entry in row:
                    declared_kinds.append(text_of(entry))
        if declared_kinds and len(cons) \
                != len(declared_kinds):
            err(name, "شمار قیدها با ConstraintInputs "
                "نمی‌خواند")
        kind_map = {
            "position": "constraintPositionTarget",
            "orientation": "constraintOrientationTarget",
            "pose": "constraintPoseTarget",
            "aiming": "constraintAiming",
            "cartesian": "constraintCartesianBounds",
            "jointbounds": "constraintJointBounds",
            "joint": "constraintJointBounds",
        }
        for con, kind in zip(cons, declared_kinds):
            if cls_of(con) != kind_map.get(
                    (kind or "").lower()):
                err(name, "نوع قید با ConstraintInputs "
                    "نمی‌خواند")
        for con in cons:
            if cls_of(con) not in CONSTRAINT_CLASSES:
                err(name, "آرگومان قید شیء قید GIK باشد")

        def residual(q):
            parts = [constraint_residual(name, f, q, con)
                     for con in cons]
            return np.concatenate(parts) if parts \
                else np.zeros(0)

        def residual_jac(q):
            r = residual(q)
            jac = np.zeros((r.size, len(q)))
            for j in range(len(q)):
                h = 1e-7
                q2 = q.copy()
                q2[j] += h
                jac[:, j] = (residual(q2) - r) / h
            return r, jac

        q, info = lm_solve(it, name, obj, f, residual_jac,
                           q0)
        return [format_config(f, q), info]

    # ---------- collision / visual geometry ----------
    def collision_ctor(cls):
        def ctor(it, a):
            name = cls
            pos, opts = split_nv(name, a, ["Pose"])
            pose = np.eye(4)
            if "Pose" in opts:
                pose = finite(name, arr_of(
                    name, opts["Pose"], "Pose"), "Pose")
                if pose.shape != (4, 4):
                    err(name, "Pose تبدیل 4-by-4 باشد")
            pairs = []
            if cls == "collisionBox":
                if len(pos) != 3:
                    err(name, "collisionBox(x,y,z) می‌خواهد")
                dims = [scalar_of(name, v, "dimension")
                        for v in pos]
                if any(d <= 0 for d in dims):
                    err(name, "ابعاد جعبه مثبت باشند")
                pairs = [("X", np.array([[dims[0]]])),
                         ("Y", np.array([[dims[1]]])),
                         ("Z", np.array([[dims[2]]]))]
            elif cls in ("collisionCylinder",
                         "collisionCapsule"):
                if len(pos) != 2:
                    err(name, f"{cls}(radius,length) "
                        "می‌خواهد")
                radius = scalar_of(name, pos[0], "radius")
                length = scalar_of(name, pos[1], "length")
                if radius <= 0 or length <= 0:
                    err(name, "شعاع و طول مثبت باشند")
                pairs = [("Radius", np.array([[radius]])),
                         ("Height", np.array([[length]])),
                         ("Length", np.array([[length]]))]
            elif cls == "collisionSphere":
                if len(pos) != 1:
                    err(name, "collisionSphere(radius) "
                        "می‌خواهد")
                radius = scalar_of(name, pos[0], "radius")
                if radius <= 0:
                    err(name, "شعاع مثبت باشد")
                pairs = [("Radius", np.array([[radius]]))]
            elif cls == "collisionMesh":
                if len(pos) != 1:
                    err(name, "collisionMesh(vertices) "
                        "می‌خواهد")
                t = text_of(pos[0])
                if t is not None:
                    pairs = [("Filename", t),
                             ("Vertices", np.zeros((0, 3)))]
                else:
                    verts = finite(name, arr_of(
                        name, pos[0], "vertices"),
                        "vertices")
                    if verts.ndim != 2 \
                            or verts.shape[1] != 3 \
                            or verts.shape[0] < 1:
                        err(name, "vertices ماتریس N-by-3 "
                            "باشد")
                    pairs = [("Filename", ""),
                             ("Vertices", verts)]
            pairs += [("Pose", pose), (CLS, cls)]
            return struct_of(pairs)
        return ctor

    def geom_from_type(name, gtype, params, pose):
        low = gtype.strip().lower()
        p = params
        if low == "box":
            dims = vec(name, p, "parameters", 3)
            obj = collision_ctor("collisionBox")(
                None, [np.array([[d]]) for d in dims])
        elif low == "cylinder":
            dims = vec(name, p, "parameters", 2)
            obj = collision_ctor("collisionCylinder")(
                None, [np.array([[d]]) for d in dims])
        elif low == "capsule":
            dims = vec(name, p, "parameters", 2)
            obj = collision_ctor("collisionCapsule")(
                None, [np.array([[d]]) for d in dims])
        elif low == "sphere":
            radius = scalar_of(name, p, "parameters")
            obj = collision_ctor("collisionSphere")(
                None, [np.array([[radius]])])
        elif low == "mesh":
            obj = collision_ctor("collisionMesh")(
                None, [p])
        else:
            err(name, f"نوع هندسهٔ '{gtype}' برای برخورد "
                "ساخته نشده است")
        fields_of(obj)["Pose"] = pose
        return obj

    def parse_geom_args(name, a, allow_visual_types):
        pos, opts = split_nv(
            name, a, ["FaceColor", "FaceAlpha"])
        face_color = opts.get("FaceColor",
                              np.array([[0.0, 0.0, 1.0]]))
        face_alpha = opts.get("FaceAlpha",
                              np.array([[1.0]]))
        if len(pos) < 2:
            err(name, f"{name}(body,...) می‌خواهد")
        body = body_of(name, pos[0])
        rest = pos[1:]
        pose = np.eye(4)
        if cls_of(rest[0]) in COLLISION_CLASSES:
            if len(rest) != 1:
                err(name, f"{name}(body,collisionObject) "
                    "می‌خواهد")
            obj = _copy.deepcopy(rest[0])
        else:
            gtype = text_arg(name, rest[0], "type")
            if len(rest) not in (2, 3):
                err(name, f"{name}(body,type,parameters"
                    "[,tform]) می‌خواهد")
            if len(rest) == 3:
                if text_of(rest[2]) is not None:
                    err(name, "قاب افزوده ساخته نشده است")
                pose = finite(name, arr_of(
                    name, rest[2], "tform"), "tform")
                if pose.shape != (4, 4):
                    err(name, "tform تبدیل 4-by-4 باشد")
            if allow_visual_types and gtype.strip().lower() \
                    in ("regularextrusion",
                        "generalextrusion", "ellipsoid",
                        "revolvedsolid"):
                obj = struct_of([
                    ("Type", gtype),
                    ("Parameters", rest[1]),
                    ("Pose", pose),
                    (CLS, "visualGeometry545")])
            else:
                obj = geom_from_type(name, gtype, rest[1],
                                     pose)
        of = fields_of(obj)
        if "FaceColor" not in obj.fields:
            obj.fields.append("FaceColor")
        if "FaceAlpha" not in obj.fields:
            obj.fields.append("FaceAlpha")
        color = vec(name, face_color, "FaceColor", 3)
        alpha = scalar_of(name, face_alpha, "FaceAlpha")
        if alpha < 0:
            err(name, "FaceAlpha نامنفی باشد")
        of["FaceColor"] = color.reshape(1, 3)
        of["FaceAlpha"] = np.array([[alpha]])
        return body, obj

    def append_geom(body, field, obj):
        bf = fields_of(body)
        cell = bf.get(field)
        items = []
        if isinstance(cell, CellArray):
            for row in cell.data:
                items.extend(row)
        items.append(obj)
        bf[field] = CellArray([items])

    def add_collision545(it, a):
        body, obj = parse_geom_args("addCollision", a,
                                    False)
        append_geom(body, "Collisions", obj)
        return np.zeros((0, 0))

    def add_visual545(it, a):
        body, obj = parse_geom_args("addVisual", a, True)
        append_geom(body, "Visuals", obj)
        return np.zeros((0, 0))

    def clear_collision545(it, a):
        name = "clearCollision"
        if len(a) != 1:
            err(name, "clearCollision(body) می‌خواهد")
        body = body_of(name, a[0])
        fields_of(body)["Collisions"] = CellArray([])
        return np.zeros((0, 0))

    def geom_shape(name, obj, world_t):
        f = fields_of(obj)
        pose = np.asarray(f.get("Pose", np.eye(4)),
                          dtype=float).reshape(4, 4)
        t = world_t @ pose
        cls = f.get(CLS)
        shape = {"cls": cls, "t": t, "c": t[:3, 3],
                 "r": t[:3, :3]}
        if cls == "collisionSphere":
            shape["radius"] = float(
                np.asarray(f["Radius"]).ravel()[0])
        elif cls == "collisionBox":
            shape["half"] = np.array([
                float(np.asarray(f[k]).ravel()[0]) / 2.0
                for k in ("X", "Y", "Z")])
        elif cls in ("collisionCylinder",
                     "collisionCapsule"):
            shape["radius"] = float(
                np.asarray(f["Radius"]).ravel()[0])
            shape["half_len"] = float(
                np.asarray(f["Height"]).ravel()[0]) / 2.0
        elif cls == "collisionMesh":
            verts = np.asarray(f.get("Vertices"),
                               dtype=float)
            if verts.size == 0:
                err(name, "هندسهٔ Mesh فایل‌محور در "
                    "checkCollision ساخته نشده است")
            shape["verts"] = (t[:3, :3] @ verts.T).T \
                + t[:3, 3]
            shape["c"] = np.mean(shape["verts"], axis=0)
        else:
            err(name, f"هندسهٔ '{cls}' در برخورد نیست")
        return shape

    def support(shape, direction):
        d = np.asarray(direction, dtype=float)
        n = float(np.linalg.norm(d))
        if n == 0:
            d = np.array([1.0, 0.0, 0.0])
            n = 1.0
        d = d / n
        cls = shape["cls"]
        if cls == "collisionSphere":
            return shape["c"] + shape["radius"] * d
        if cls == "collisionBox":
            local = shape["r"].T @ d
            return shape["c"] + shape["r"] @ (
                shape["half"] * np.sign(local))
        if cls in ("collisionCylinder",
                   "collisionCapsule"):
            local = shape["r"].T @ d
            xy = local[:2]
            nxy = float(np.linalg.norm(xy))
            if nxy < 1e-14:
                radial = np.array([shape["radius"], 0.0])
            else:
                radial = shape["radius"] * xy / nxy
            if cls == "collisionCylinder":
                local_p = np.array([
                    radial[0], radial[1],
                    math.copysign(shape["half_len"],
                                  local[2])])
                return shape["c"] + shape["r"] @ local_p
            seg = np.array([0.0, 0.0,
                            math.copysign(
                                shape["half_len"],
                                local[2])])
            return shape["c"] + shape["r"] @ seg \
                + shape["radius"] * d
        if cls == "collisionMesh":
            idx = int(np.argmax(shape["verts"] @ d))
            return shape["verts"][idx]
        raise AssertionError(cls)

    def closest_in_simplex(simplex):
        best = None
        m = len(simplex)
        for mask in range(1, 1 << m):
            idx = [i for i in range(m) if mask & (1 << i)]
            pts = np.array([simplex[i][0] for i in idx])
            k = len(idx)
            if k == 1:
                lam = np.array([1.0])
            else:
                gram = pts @ pts.T
                kkt = np.zeros((k + 1, k + 1))
                kkt[:k, :k] = gram
                kkt[:k, k] = 1.0
                kkt[k, :k] = 1.0
                rhs = np.zeros(k + 1)
                rhs[k] = 1.0
                try:
                    sol = np.linalg.solve(kkt, rhs)
                except np.linalg.LinAlgError:
                    continue
                lam = sol[:k]
            if np.any(lam < -1e-9):
                continue
            lam = np.maximum(lam, 0.0)
            if lam.sum() == 0:
                continue
            lam = lam / lam.sum()
            point = lam @ pts
            dist = float(np.linalg.norm(point))
            if best is None or dist < best[0]:
                pa = lam @ np.array(
                    [simplex[i][1] for i in idx])
                pb = lam @ np.array(
                    [simplex[i][2] for i in idx])
                best = (dist, point, pa, pb,
                        [simplex[i] for i in idx])
        return best

    def gjk_distance(shape_a, shape_b):
        direction = shape_b["c"] - shape_a["c"]
        if np.linalg.norm(direction) == 0:
            direction = np.array([1.0, 0.0, 0.0])
        pa = support(shape_a, -direction)
        pb = support(shape_b, direction)
        simplex = [(pa - pb, pa, pb)]
        best = closest_in_simplex(simplex)
        for _ in range(128):
            dist, point, wa, wb, simplex = best
            if dist < 1e-11:
                return 0.0, wa, wb
            direction = -point
            pa = support(shape_a, direction)
            pb = support(shape_b, -direction)
            w = pa - pb
            progress = float(direction @ (w - point)) \
                / dist
            if progress < 1e-11:
                return dist, wa, wb
            if any(np.linalg.norm(w - s[0]) < 1e-13
                   for s in simplex):
                return dist, wa, wb
            simplex = simplex + [(w, pa, pb)]
            best = closest_in_simplex(simplex)
        dist, _, wa, wb, _ = best
        return dist, wa, wb

    def shapes_of_body(name, body, world_t):
        cell = fields_of(body).get("Collisions")
        shapes = []
        if isinstance(cell, CellArray):
            for row in cell.data:
                for obj in row:
                    if cls_of(obj) in COLLISION_CLASSES:
                        shapes.append(
                            geom_shape(name, obj, world_t))
        return shapes

    def check_collision545(it, a):
        name = "checkCollision"
        if len(a) < 2:
            err(name, "checkCollision(robot,config"
                "[,worldObjects]) می‌خواهد")
        f = tree_of(name, a[0])
        require_row_col(name, f)
        values = parse_config(name, f, a[1])
        rest = list(a[2:])
        world_objs = []
        if rest and not (text_of(rest[0]) is not None):
            w = rest.pop(0)
            if isinstance(w, CellArray):
                for row in w.data:
                    world_objs.extend(row)
            elif cls_of(w) in COLLISION_CLASSES:
                world_objs = [w]
            else:
                err(name, "worldObjects سلول شیء برخوردی "
                    "باشد")
        _, opts = split_nv(
            name, rest,
            ["Exhaustive", "IgnoreSelfCollision",
             "SkippedSelfCollisions"])
        exhaustive = bool_of(
            name, opts.get("Exhaustive", "off"),
            "Exhaustive")
        ignore_self = bool_of(
            name, opts.get("IgnoreSelfCollision", "off"),
            "IgnoreSelfCollision")
        skipped = text_of(opts.get("SkippedSelfCollisions",
                                   "parent")) or "parent"
        if skipped.lower() not in ("parent", "adjacent"):
            err(name, "SkippedSelfCollisions از 'parent' و "
                "'adjacent' باشد")
        transforms, _ = kinematics(name, f, values)
        bodies = f["Bodies542"]
        m = len(bodies)
        entries = []  # (label, shapes, body or None)
        for b in bodies:
            entries.append((body_name(b),
                            shapes_of_body(
                                name, b,
                                transforms[id(b)]), b))
        base = f.get("Base")
        entries.append((f.get("BaseName"),
                        shapes_of_body(name, base,
                                       np.eye(4)), None))
        world_shapes = []
        for obj in world_objs:
            if cls_of(obj) not in COLLISION_CLASSES:
                err(name, "worldObjects شیء برخوردی باشد")
            world_shapes.append(
                geom_shape(name, obj, np.eye(4)))
        n_self_cols = m + 1
        n_cols = n_self_cols + len(world_shapes)
        if ignore_self:
            sep = np.full((m + 1, len(world_shapes)),
                          np.inf)
            wit = np.full((3 * (m + 1),
                           2 * len(world_shapes)), np.nan)
            col_offset = 0
        else:
            sep = np.full((m + 1, n_cols), np.inf)
            wit = np.full((3 * (m + 1), 2 * n_cols),
                          np.nan)
            col_offset = n_self_cols
        parents = f["Parents542"]

        def is_parent_child(i, j):
            # entries m is base; body i parent index
            def parent_idx(k):
                if k >= m:
                    return None
                p = parents[k]
                return m if p is None else bodies.index(p)
            return parent_idx(i) == j or parent_idx(j) == i

        def is_adjacent(i, j):
            if abs(i - j) == 1:
                return True
            return is_parent_child(i, j)

        self_hit = False
        world_hit = False
        stopped = False

        def pair_distance(shapes_a, shapes_b):
            best = (np.inf, None, None)
            for sa in shapes_a:
                for sb in shapes_b:
                    dist, wa, wb = gjk_distance(sa, sb)
                    if dist < best[0]:
                        best = (dist, wa, wb)
            return best

        if not ignore_self:
            for i in range(m + 1):
                for j in range(m + 1):
                    if stopped:
                        continue
                    if i == j:
                        continue
                    if skipped.lower() == "parent" \
                            and is_parent_child(i, j):
                        continue
                    if skipped.lower() == "adjacent" \
                            and is_adjacent(i, j):
                        continue
                    dist, wa, wb = pair_distance(
                        entries[i][1], entries[j][1])
                    if dist == np.inf:
                        continue
                    if dist <= 1e-10:
                        self_hit = True
                        sep[i, j] = np.nan
                        wit[3 * i:3 * i + 3,
                            2 * j:2 * j + 2] = np.nan
                        if not exhaustive:
                            stopped = True
                    else:
                        sep[i, j] = dist
                        wit[3 * i:3 * i + 3, 2 * j] = wa
                        wit[3 * i:3 * i + 3,
                            2 * j + 1] = wb
        for i in range(m + 1):
            for k, ws in enumerate(world_shapes):
                if stopped:
                    continue
                j = col_offset + k
                dist, wa, wb = pair_distance(entries[i][1],
                                             [ws])
                if dist == np.inf:
                    continue
                if dist <= 1e-10:
                    world_hit = True
                    sep[i, j] = np.nan
                    wit[3 * i:3 * i + 3,
                        2 * j:2 * j + 2] = np.nan
                    if not exhaustive:
                        stopped = True
                else:
                    sep[i, j] = dist
                    wit[3 * i:3 * i + 3, 2 * j] = wa
                    wit[3 * i:3 * i + 3, 2 * j + 1] = wb
        if world_objs:
            is_colliding = np.array(
                [[1.0 if self_hit else 0.0,
                  1.0 if world_hit else 0.0]])
        else:
            is_colliding = np.array(
                [[1.0 if self_hit else 0.0]])
        return multi_out(it, [is_colliding, sep, wit])

    # ---------- display / copy / write ----------
    def showdetails545(it, a):
        name = "showdetails"
        if len(a) != 1:
            err(name, "showdetails(robot) می‌خواهد")
        f = tree_of(name, a[0])
        bodies = f["Bodies542"]
        parents = f["Parents542"]
        lines = ["--------------------",
                 f"Robot: ({len(bodies)} bodies)", "",
                 " Idx                Body Name"
                 "                         Joint Name"
                 "                         Joint Type"
                 "                Parent Name(Idx)"
                 "   Children Name(s)",
                 " ---                ---------"
                 "                         ----------"
                 "                         ----------"
                 "                ----------------"
                 "   ----------------"]
        for i, (b, p) in enumerate(zip(bodies, parents), 1):
            jf = joint_fields(b)
            if p is None:
                parent_text = f"{f.get('BaseName')}(0)"
            else:
                parent_text = (
                    f"{body_name(p)}"
                    f"({bodies.index(p) + 1})")
            kids = [body_name(x)
                    for x, xp in zip(bodies, parents)
                    if xp is b]
            lines.append(
                f"{i:4d} {body_name(b):>24s} "
                f"{jf.get('Name'):>34s} "
                f"{jf.get('Type'):>34s} "
                f"{parent_text:>26s}   "
                + "  ".join(
                    f"{k}({bodies.index(find_body(f, k)) + 1})"
                    for k in kids))
        lines.append("--------------------")
        print("\n".join(lines))
        return np.zeros((0, 0))

    def show545(it, a):
        if a and cls_of(a[0]) == "rigidBodyTree":
            name = "show"
            f = tree_of(name, a[0])
            rest = list(a[1:])
            if rest and text_of(rest[0]) is None:
                parse_config(name, f, rest.pop(0))
            _, opts = split_nv(
                name, rest,
                ["Collisions", "Visuals", "FrameSize",
                 "PreservePlot", "FastUpdate", "Parent",
                 "Position"])
            for key in ("Collisions", "Visuals",
                        "PreservePlot", "FastUpdate"):
                if key in opts:
                    bool_of(name, opts[key], key)
            # No graphics renderer: labelled semi-close.
            return np.zeros((0, 0))
        return ORIG["show"](it, a)

    def copy545(it, a):
        if a and cls_of(a[0]) in ROB_CLASSES:
            return _copy.deepcopy(a[0])
        return ORIG["copy"](it, a)

    def mat_literal(mat):
        mat = np.asarray(mat, dtype=float)
        rows = [" ".join(repr(float(x)) for x in row)
                for row in mat]
        return "[" + "; ".join(rows) + "]"

    def write_as_function545(it, a):
        name = "writeAsFunction"
        if len(a) != 2:
            err(name, "writeAsFunction(robot,filename) "
                "می‌خواهد")
        f = tree_of(name, a[0])
        filename = text_arg(name, a[1], "filename")
        path = filename if filename.endswith(".m") \
            else filename + ".m"
        func = os.path.splitext(os.path.basename(path))[0]
        if not func.isidentifier():
            err(name, "نام تابع از نام فایل ساخته نمی‌شود")
        bodies = f["Bodies542"]
        parents = f["Parents542"]
        lines = [
            f"function robot = {func}(dataFormat)",
            "% ساخته‌شده با writeAsFunction تراز (گام ۵۴۵)",
            "if nargin < 1",
            f"    dataFormat = '{f.get('DataFormat')}';",
            "end",
            "robot = rigidBodyTree('DataFormat', "
            "dataFormat);",
            f"robot.BaseName = '{f.get('BaseName')}';",
            f"robot.Gravity = "
            f"{mat_literal(np.asarray(f.get('Gravity')).reshape(1, 3))};",
        ]
        for i, (b, p) in enumerate(zip(bodies, parents), 1):
            bf = fields_of(b)
            jf = joint_fields(b)
            parent_name = f.get("BaseName") if p is None \
                else body_name(p)
            lines += [
                f"body{i} = rigidBody('{body_name(b)}');",
                f"joint{i} = rigidBodyJoint("
                f"'{jf.get('Name')}','{jf.get('Type')}');",
            ]
            if jf.get("Type") in ("revolute", "prismatic"):
                lines.append(
                    f"joint{i}.JointAxis = "
                    f"{mat_literal(np.asarray(jf.get('JointAxis')).reshape(1, 3))};")
            lines += [
                f"joint{i}.PositionLimits = "
                f"{mat_literal(np.asarray(jf.get('PositionLimits')))};",
                f"joint{i}.HomePosition = "
                f"{mat_literal(np.asarray(jf.get('HomePosition')).reshape(1, -1))};",
                f"setFixedTransform(joint{i}, "
                f"{mat_literal(np.asarray(jf.get('JointToParentTransform')))});",
                f"joint{i}.ChildToJointTransform = "
                f"{mat_literal(np.asarray(jf.get('ChildToJointTransform')))};",
                f"body{i}.Joint = joint{i};",
                f"body{i}.Mass = "
                f"{repr(float(np.asarray(bf.get('Mass')).ravel()[0]))};",
                f"body{i}.CenterOfMass = "
                f"{mat_literal(np.asarray(bf.get('CenterOfMass')).reshape(1, 3))};",
                f"body{i}.Inertia = "
                f"{mat_literal(np.asarray(bf.get('Inertia')).reshape(1, 6))};",
            ]
            for field, fn_name in (
                    ("Collisions", "addCollision"),
                    ("Visuals", "addVisual")):
                cell = bf.get(field)
                if isinstance(cell, CellArray):
                    for row in cell.data:
                        for obj in row:
                            lines.append(
                                geom_code(fn_name, i, obj))
            lines.append(
                f"addBody(robot, body{i}, '{parent_name}');")
        lines.append("end")
        try:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("\n".join(lines) + "\n")
        except OSError as exc:
            err(name, f"نوشتن فایل نشد: {exc}")
        return np.zeros((0, 0))

    def geom_code(fn_name, idx, obj):
        f = fields_of(obj)
        cls = f.get(CLS)
        pose = mat_literal(np.asarray(
            f.get("Pose", np.eye(4)),
            dtype=float).reshape(4, 4))
        if cls == "collisionBox":
            return (f"{fn_name}(body{idx}, 'box', "
                    f"[{float(np.asarray(f['X']).ravel()[0])!r} "
                    f"{float(np.asarray(f['Y']).ravel()[0])!r} "
                    f"{float(np.asarray(f['Z']).ravel()[0])!r}], "
                    f"{pose});")
        if cls in ("collisionCylinder",
                   "collisionCapsule"):
            gtype = "cylinder" if cls == \
                "collisionCylinder" else "capsule"
            return (f"{fn_name}(body{idx}, '{gtype}', "
                    f"[{float(np.asarray(f['Radius']).ravel()[0])!r} "
                    f"{float(np.asarray(f['Height']).ravel()[0])!r}], "
                    f"{pose});")
        if cls == "collisionSphere":
            return (f"{fn_name}(body{idx}, 'sphere', "
                    f"{float(np.asarray(f['Radius']).ravel()[0])!r}, "
                    f"{pose});")
        if cls == "collisionMesh":
            verts = np.asarray(f.get("Vertices"),
                               dtype=float)
            if verts.size:
                return (f"{fn_name}(body{idx}, 'mesh', "
                        f"{mat_literal(verts)}, {pose});")
            return (f"% mesh فایل‌محور بازسازی نشد: "
                    f"{f.get('Filename')}")
        return f"% هندسهٔ تصویری {f.get('Type')} بازسازی نشد"

    # ---------- loadrobot / importrobot ----------
    def build_tree(base_name, data_format, gravity):
        tree = ORIG["rigidBodyTree"](
            None, ["DataFormat", data_format])
        f = fields_of(tree)
        f["BaseName"] = base_name
        if gravity is not None:
            f["Gravity"] = np.asarray(
                gravity, dtype=float).reshape(1, 3)
        if "FrameNames" not in tree.fields:
            tree.fields.append("FrameNames")
        sync545(f)
        return tree

    def add_body_direct(tree, body, parent_name):
        ORIG["addBody"](None, [tree, body, parent_name])
        sync545(fields_of(tree))

    def make_body_joint(bname, jname, jtype):
        body = ORIG["rigidBody"](None, [bname])
        if jtype == "floating":
            joint = rigid_body_joint545(
                None, [jname, "floating"])
        else:
            joint = ORIG["rigidBodyJoint"](
                None, [jname, jtype])
        fields_of(body)["Joint"] = joint
        return body, joint

    # DH parameters of the documented Puma example of
    # step 542 (official getTransform example).
    PUMA_DH = [
        (0.0, math.pi / 2, 0.0, 0.0),
        (0.4318, 0.0, 0.0, 0.0),
        (0.0203, -math.pi / 2, 0.15005, 0.0),
        (0.0, math.pi / 2, 0.4318, 0.0),
        (0.0, -math.pi / 2, 0.0, 0.0),
        (0.0, 0.0, 0.0, 0.0),
    ]

    def loadrobot545(it, a):
        name = "loadrobot"
        pos, opts = split_nv(
            name, a, ["DataFormat", "Gravity"])
        if len(pos) != 1:
            err(name, "loadrobot(name) می‌خواهد")
        model = text_arg(name, pos[0], "name")
        data_format = "struct"
        if "DataFormat" in opts:
            data_format = text_arg(
                name, opts["DataFormat"], "DataFormat")
            if data_format not in ("struct", "row",
                                   "column"):
                err(name, "DataFormat از struct و row و "
                    "column باشد")
        gravity = None
        if "Gravity" in opts:
            gravity = vec(name, opts["Gravity"], "Gravity",
                          3)
        if model != "puma560":
            err(name, f"مدل '{model}' در کتابخانهٔ این "
                "پیاده‌سازی نیست؛ دادهٔ مستندش در صفحه‌های "
                "خوانده‌شده نبود و ساخته نشد (فقط puma560)")
        tree = build_tree("link1", data_format, gravity)
        parent = "link1"
        for i, dh in enumerate(PUMA_DH, 1):
            body, joint = make_body_joint(
                f"link{i + 1}", f"j{i}", "revolute")
            ORIG["setFixedTransform"](
                None, [joint, np.array([dh], dtype=float),
                       "dh"])
            add_body_direct(tree, body, parent)
            parent = f"link{i + 1}"
        data = struct_of([
            ("Name", model),
            ("Source", "DH مستند مثال رسمی (گام ۵۴۲)؛ "
             "جرم و هندسهٔ کتابخانه‌ای نیست"),
        ])
        return multi_out(it, [tree, data])

    def parse_xyz(text, default=(0.0, 0.0, 0.0)):
        if not text:
            return np.array(default, dtype=float)
        vals = [float(x) for x in text.split()]
        if len(vals) != 3:
            raise ValueError("xyz سه‌عضوی باشد")
        return np.array(vals, dtype=float)

    def rpy_rot(rpy):
        roll, pitch, yaw = rpy
        rx = np.array([
            [1, 0, 0],
            [0, math.cos(roll), -math.sin(roll)],
            [0, math.sin(roll), math.cos(roll)]])
        ry = np.array([
            [math.cos(pitch), 0, math.sin(pitch)],
            [0, 1, 0],
            [-math.sin(pitch), 0, math.cos(pitch)]])
        rz = np.array([
            [math.cos(yaw), -math.sin(yaw), 0],
            [math.sin(yaw), math.cos(yaw), 0],
            [0, 0, 1]])
        return rz @ ry @ rx

    def origin_tform(elem):
        t = np.eye(4)
        if elem is None:
            return t
        t[:3, 3] = parse_xyz(elem.get("xyz"))
        t[:3, :3] = rpy_rot(parse_xyz(elem.get("rpy")))
        return t

    def importrobot545(it, a):
        name = "importrobot"
        pos, opts = split_nv(
            name, a, ["DataFormat", "Gravity"])
        if len(pos) not in (1, 2):
            err(name, "importrobot(filename|text[,format]) "
                "می‌خواهد")
        source = text_arg(name, pos[0], "filename")
        fmt = None
        if len(pos) == 2:
            fmt = text_arg(name, pos[1], "format").lower()
            if fmt not in ("urdf", "sdf"):
                err(name, "format از 'urdf' و 'sdf' باشد")
        text = source
        if "<" not in source:
            if not os.path.isfile(source):
                err(name, f"فایل '{source}' نیست")
            with open(source, "r", encoding="utf-8",
                      errors="replace") as fh:
                text = fh.read()
            if fmt is None:
                low = source.lower()
                if low.endswith(".sdf"):
                    fmt = "sdf"
                elif low.endswith((".urdf", ".xml")):
                    fmt = "urdf"
        if fmt is None:
            fmt = "sdf" if "<sdf" in text else "urdf"
        if fmt == "sdf" or "<sdf" in text:
            err(name, "واردات SDF ساخته نشده است؛ فقط "
                "زیرمجموعهٔ URDF هست")
        if "<xacro" in text or "xacro:" in text:
            err(name, "Xacro ساخته نشده است")
        try:
            root = _ET.fromstring(text)
        except _ET.ParseError as exc:
            err(name, f"URDF خوانده نشد: {exc}")
        if root.tag != "robot":
            err(name, "ریشهٔ URDF برچسب robot باشد")
        data_format = "struct"
        if "DataFormat" in opts:
            data_format = text_arg(
                name, opts["DataFormat"], "DataFormat")
            if data_format not in ("struct", "row",
                                   "column"):
                err(name, "DataFormat از struct و row و "
                    "column باشد")
        gravity = None
        if "Gravity" in opts:
            gravity = vec(name, opts["Gravity"], "Gravity",
                          3)
        links = {}
        for link in root.findall("link"):
            lname = link.get("name")
            if not lname:
                err(name, "link بی‌نام در URDF هست")
            if lname in links:
                err(name, f"link تکراری '{lname}'")
            links[lname] = link
        joints = []
        child_of = {}
        for joint in root.findall("joint"):
            jname = joint.get("name")
            jtype = joint.get("type")
            parent_el = joint.find("parent")
            child_el = joint.find("child")
            if parent_el is None or child_el is None:
                err(name, "joint بدون parent/child هست")
            parent_name = parent_el.get("link")
            child_name = child_el.get("link")
            if parent_name not in links \
                    or child_name not in links:
                err(name, "joint به link ناشناخته اشاره "
                    "می‌کند")
            if child_name in child_of:
                err(name, f"link '{child_name}' دو والد "
                    "دارد")
            child_of[child_name] = joint
            joints.append((jname, jtype, parent_name,
                           child_name, joint))
        roots = [n for n in links if n not in child_of]
        if len(roots) != 1:
            err(name, "URDF دقیقاً یک link ریشه می‌خواهد")
        tree = build_tree(roots[0], data_format, gravity)
        apply_link_inertial(name, fields_of(tree)["Base"],
                            links[roots[0]])
        apply_link_geometry(name, fields_of(tree)["Base"],
                            links[roots[0]])
        pending = list(joints)
        added = {roots[0]}
        type_map = {"fixed": "fixed", "revolute": "revolute",
                    "continuous": "revolute",
                    "prismatic": "prismatic",
                    "floating": "floating"}
        while pending:
            progressed = False
            for entry in list(pending):
                jname, jtype, parent_name, child_name, \
                    joint = entry
                if parent_name not in added:
                    continue
                if jtype not in type_map:
                    err(name, f"نوع joint URDF '{jtype}' "
                        "ساخته نشده است")
                if joint.find("mimic") is not None:
                    err(name, "joint تقلیدی (mimic) ساخته "
                        "نشده است")
                body, rob_joint = make_body_joint(
                    child_name, jname or child_name,
                    type_map[jtype])
                jf = fields_of(rob_joint)
                jf["JointToParentTransform"] = origin_tform(
                    joint.find("origin"))
                jf["ChildToJointTransform"] = np.eye(4)
                if type_map[jtype] in ("revolute",
                                       "prismatic"):
                    axis_el = joint.find("axis")
                    if axis_el is not None:
                        jf["JointAxis"] = parse_xyz(
                            axis_el.get("xyz"),
                            (0.0, 0.0, 1.0)).reshape(1, 3)
                    limit_el = joint.find("limit")
                    if limit_el is not None:
                        lo = float(limit_el.get(
                            "lower", "-inf"))
                        hi = float(limit_el.get(
                            "upper", "inf"))
                        jf["PositionLimits"] = np.array(
                            [[lo, hi]])
                apply_link_inertial(name, body,
                                    links[child_name])
                apply_link_geometry(name, body,
                                    links[child_name])
                add_body_direct(tree, body, parent_name)
                added.add(child_name)
                pending.remove(entry)
                progressed = True
            if not progressed:
                err(name, "درخت URDF به ریشه نمی‌رسد")
        info = struct_of([
            ("Format", "urdf"),
            ("NumLinks", np.array([[float(len(links))]])),
        ])
        return multi_out(it, [tree, info])

    def apply_link_inertial(name, body, link):
        inertial = link.find("inertial")
        if inertial is None:
            return
        bf = fields_of(body)
        mass_el = inertial.find("mass")
        mass = 1.0
        if mass_el is not None:
            mass = float(mass_el.get("value", "1"))
            bf["Mass"] = np.array([[mass]])
        origin = origin_tform(inertial.find("origin"))
        com = origin[:3, 3]
        bf["CenterOfMass"] = com.reshape(1, 3)
        inertia_el = inertial.find("inertia")
        if inertia_el is not None:
            def iv(key):
                return float(inertia_el.get(key, "0"))
            i_com = np.array([
                [iv("ixx"), iv("ixy"), iv("ixz")],
                [iv("ixy"), iv("iyy"), iv("iyz")],
                [iv("ixz"), iv("iyz"), iv("izz")]])
            rot = origin[:3, :3]
            i_origin = rot @ i_com @ rot.T + mass * (
                float(com @ com) * np.eye(3)
                - np.outer(com, com))
            bf["Inertia"] = np.array([[
                i_origin[0, 0], i_origin[1, 1],
                i_origin[2, 2], i_origin[1, 2],
                i_origin[0, 2], i_origin[0, 1]]])

    def apply_link_geometry(name, body, link):
        for tag, field in (("visual", "Visuals"),
                           ("collision", "Collisions")):
            for elem in link.findall(tag):
                geom = elem.find("geometry")
                if geom is None:
                    continue
                pose = origin_tform(elem.find("origin"))
                obj = None
                box = geom.find("box")
                cyl = geom.find("cylinder")
                sph = geom.find("sphere")
                mesh = geom.find("mesh")
                if box is not None:
                    dims = parse_xyz(box.get("size"))
                    obj = geom_from_type(
                        name, "box",
                        dims.reshape(1, 3), pose)
                elif cyl is not None:
                    obj = geom_from_type(
                        name, "cylinder",
                        np.array([[float(cyl.get(
                            "radius", "0")),
                            float(cyl.get(
                                "length", "0"))]]), pose)
                elif sph is not None:
                    obj = geom_from_type(
                        name, "sphere",
                        np.array([[float(sph.get(
                            "radius", "0"))]]), pose)
                elif mesh is not None:
                    obj = geom_from_type(
                        name, "mesh",
                        mesh.get("filename", ""), pose)
                if obj is not None:
                    append_geom(body, field, obj)

    # ---------- object semantics / wrappers ----------
    def public_fields(obj):
        return [k for k in obj.fields
                if not k.endswith("542")
                and not k.endswith("545")]

    def class545(it, a):
        if a and cls_of(a[0]) in ROB_CLASSES:
            cls = cls_of(a[0])
            return cls if cls != "visualGeometry545" \
                else "rigidBodyVisual"
        return ORIG["class"](it, a)

    def isa545(it, a):
        if len(a) == 2 and cls_of(a[0]) in ROB_CLASSES:
            wanted = text_of(a[1])
            if wanted is not None:
                return np.array(
                    [[1.0 if wanted == cls_of(a[0])
                      else 0.0]])
        return ORIG["isa"](it, a)

    def isobject545(it, a):
        if a and cls_of(a[0]) in ROB_CLASSES:
            return np.array([[1.0]])
        return ORIG["isobject"](it, a)

    def fieldnames545(it, a):
        if a and cls_of(a[0]) in ROB_CLASSES:
            if cls_of(a[0]) == "rigidBodyTree":
                tree_of("fieldnames", a[0])
            return CellArray(
                [[n] for n in public_fields(a[0])])
        return ORIG["fieldnames"](it, a)

    def properties545(it, a):
        if a and cls_of(a[0]) in ROB_CLASSES:
            if cls_of(a[0]) == "rigidBodyTree":
                tree_of("properties", a[0])
            return CellArray(
                [[n] for n in public_fields(a[0])])
        return ORIG["properties"](it, a)

    def disp545(it, a):
        if a and cls_of(a[0]) in ROB_CLASSES:
            obj = a[0]
            if cls_of(obj) == "rigidBodyTree":
                tree_of("disp", obj)
            print(f"{cls_of(obj)} with properties:")
            f = fields_of(obj)
            for key in public_fields(obj):
                v = f.get(key)
                if isinstance(v, CellArray):
                    text = f"{{{v.shape[0]}x{v.shape[1]} cell}}"
                elif isinstance(v, StructArray):
                    text = f"[{v.shape[0]}x{v.shape[1]} struct]"
                elif isinstance(v, str):
                    text = f"'{v}'"
                else:
                    arr = np.asarray(v, dtype=float)
                    text = " ".join(
                        f"{x:g}" for x in arr.ravel()[:8])
                print(f"    {key}: {text}")
            return np.zeros((0, 0))
        return ORIG["disp"](it, a)

    def rigid_body_tree545(it, a):
        tree = ORIG["rigidBodyTree"](it, a)
        if "FrameNames" not in tree.fields:
            tree.fields.append("FrameNames")
        sync545(fields_of(tree))
        return tree

    def rigid_body545(it, a):
        name = "rigidBody"
        pos, opts = split_nv(
            name, a, ["MaxNumCollisions", "MaxNumVisuals"])
        body = ORIG["rigidBody"](it, pos)
        ensure_field(body, "ParentFrame", "")
        ensure_field(body, "FrameNames",
                     CellArray([[body_name(body)]]))
        return body

    def rigid_body_joint545(it, a):
        name = "rigidBodyJoint"
        if len(a) == 2:
            jtype = text_of(a[1])
            if jtype == "floating":
                jname = text_arg(name, a[0], "jname")
                limits = np.array(
                    [[np.nan, np.nan]] * 4
                    + [[-5.0, 5.0]] * 3)
                return struct_of([
                    ("Type", "floating"),
                    ("Name", jname),
                    ("JointAxis",
                     np.array([[np.nan, np.nan, np.nan]])),
                    ("PositionLimits", limits),
                    ("HomePosition",
                     np.array([[1.0, 0.0, 0.0, 0.0,
                                0.0, 0.0, 0.0]])),
                    ("JointToParentTransform", np.eye(4)),
                    ("ChildToJointTransform", np.eye(4)),
                    (CLS, "rigidBodyJoint"),
                ])
        return ORIG["rigidBodyJoint"](it, a)

    def tree_wrapper(orig_name):
        def fn(it, a):
            if a and cls_of(a[0]) == "rigidBodyTree":
                tree_of(orig_name, a[0])
            out = ORIG[orig_name](it, a)
            if a and cls_of(a[0]) == "rigidBodyTree":
                sync545(fields_of(a[0]))
            if cls_of(out) == "rigidBodyTree":
                if "FrameNames" not in out.fields:
                    out.fields.append("FrameNames")
                sync545(fields_of(out))
            return out
        return fn

    def add_subtree545(it, a):
        name = "addSubtree"
        pos, opts = split_nv(name, a, ["ReplaceBase"])
        if "ReplaceBase" not in opts:
            return tree_wrapper("addSubtree")(it, a)
        replace_base = bool_of(name, opts["ReplaceBase"],
                               "ReplaceBase")
        if replace_base:
            return tree_wrapper("addSubtree")(it, pos)
        if len(pos) != 3:
            err(name, "addSubtree(robot,bodyname,subtree) "
                "می‌خواهد")
        f = tree_of(name, pos[0])
        target_name = text_arg(name, pos[1], "bodyname")
        sub = pos[2]
        sub_f = tree_of(name, sub)
        base_body, _ = make_body_joint(
            sub_f.get("BaseName"),
            sub_f.get("BaseName") + "-joint545", "fixed")
        sub_base = sub_f.get("Base")
        if sub_base is not None:
            sbf = fields_of(sub_base)
            bf = fields_of(base_body)
            for key in ("Mass", "CenterOfMass", "Inertia",
                        "Visuals", "Collisions"):
                if key in sbf:
                    bf[key] = _copy.deepcopy(sbf[key])
        ORIG["addBody"](it, [pos[0], base_body, target_name])
        ORIG["addSubtree"](
            it, [pos[0], sub_f.get("BaseName"), sub])
        sync545(f)
        return np.zeros((0, 0))

    def step545(it, a):
        if a and cls_of(a[0]) == "inverseKinematics":
            return multi_out(it, run_ik(it, a[0], a[1:]))
        if a and cls_of(a[0]) == \
                "generalizedInverseKinematics":
            return multi_out(it, run_gik(it, a[0], a[1:]))
        return ORIG["step"](it, a)

    def release545(it, a):
        if a and cls_of(a[0]) in (
                "inverseKinematics",
                "generalizedInverseKinematics"):
            return np.zeros((0, 0))
        return ORIG["release"](it, a)

    def reset545(it, a):
        if a and cls_of(a[0]) in (
                "inverseKinematics",
                "generalizedInverseKinematics"):
            return np.zeros((0, 0))
        return ORIG["reset"](it, a)

    # ---------- registration ----------
    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    def override(name, fn, note, arity=None):
        S[name] = (fn, ORIG_HELP.get(name, name) + note,
                   arity or ORIG_ARITY.get(name, (-1, 1)),
                   ORIG_CAT.get(name, cat))

    note = "\nگام ۵۴۵: صورت Robotics System Toolbox کامل‌تر " \
        "شد (ext_compat545)."
    for _name, _fn in (
            ("rigidBodyTree", rigid_body_tree545),
            ("rigidBody", rigid_body545),
            ("rigidBodyJoint", rigid_body_joint545),
            ("addBody", tree_wrapper("addBody")),
            ("getBody", tree_wrapper("getBody")),
            ("removeBody", tree_wrapper("removeBody")),
            ("subtree", tree_wrapper("subtree")),
            ("replaceBody", tree_wrapper("replaceBody")),
            ("replaceJoint", tree_wrapper("replaceJoint")),
            ("homeConfiguration", home_configuration545),
            ("randomConfiguration",
             random_configuration545),
            ("getTransform", get_transform545),
            ("geometricJacobian", geometric_jacobian545),
            ("centerOfMass", center_of_mass545),
            ("class", class545),
            ("isa", isa545),
            ("isobject", isobject545),
            ("fieldnames", fieldnames545),
            ("properties", properties545),
            ("disp", disp545),
            ("copy", copy545),
            ("show", show545),
            ("step", step545),
            ("release", release545),
            ("reset", reset545)):
        override(_name, _fn, note)
    override("addSubtree", add_subtree545, note,
             arity=(-1, 1))

    R = ("r=rigidBodyTree('DataFormat','row'); "
         "b=rigidBody('b1'); "
         "b.Joint=rigidBodyJoint('j1','revolute'); "
         "addBody(r,b,'base'); ")
    reg("inverseKinematics", inverse_kinematics_ctor,
        "ik = inverseKinematics('RigidBodyTree',robot)\n"
        "حل‌کنندهٔ سینماتیک معکوس؛ اجرا با "
        "step(ik,endeffector,pose,weights,initialguess) و "
        "[config,solInfo] می‌دهد. مفصل floating پشتیبانی "
        "نمی‌شود.\nمثال: " + R
        + "ik=inverseKinematics('RigidBodyTree',r); "
        "[q,info]=step(ik,'b1',eye(4),[1 1 1 1 1 1],0); "
        "s=info.PoseErrorNorm")
    reg("generalizedInverseKinematics", generalized_ik_ctor,
        "gik = generalizedInverseKinematics("
        "'RigidBodyTree',robot,'ConstraintInputs',{...})\n"
        "سینماتیک معکوس تعمیم‌یافته با قیدها؛ اجرا با "
        "step(gik,initialguess,constraints...).\nمثال: " + R
        + "g=generalizedInverseKinematics("
        "'RigidBodyTree',r,'ConstraintInputs',"
        "{'position'}); c=constraintPositionTarget('b1'); "
        "[q,info]=step(g,0,c); s=info.PoseErrorNorm")
    reg("forwardDynamics", forward_dynamics545,
        "qdd = forwardDynamics(robot,configuration,"
        "jointVel,jointTorq,fext)\nشتاب مفصل‌ها از گشتاور و "
        "نیروی بیرونی؛ [] یعنی صفر و DataFormat سطری/ستونی "
        "می‌خواهد.\nمثال: " + R
        + "r.Gravity=[0 0 -9.81]; "
        "s=forwardDynamics(r,0,[],[],[]); s=s(1)")
    reg("inverseDynamics", inverse_dynamics545,
        "tau = inverseDynamics(robot,configuration,"
        "jointVel,jointAccel,fext)\nگشتاور لازم برای حرکت "
        "داده‌شده؛ [] یعنی صفر.\nمثال: " + R
        + "r.Gravity=[0 0 -9.81]; "
        "s=inverseDynamics(r,0,[],[],[]); s=s(1)")
    reg("massMatrix", mass_matrix545,
        "M = massMatrix(robot,configuration)\nماتریس جرم "
        "فضای مفصل.\nمثال: " + R
        + "M=massMatrix(r,0); s=M(1,1)")
    reg("gravityTorque", gravity_torque545,
        "tau = gravityTorque(robot,configuration)\nگشتاور "
        "گرانش لازم برای نگه‌داشتن پیکربندی.\nمثال: " + R
        + "r.Gravity=[0 0 -9.81]; "
        "s=gravityTorque(r,0); s=s(1)")
    reg("velocityProduct", velocity_product545,
        "tau = velocityProduct(robot,configuration,"
        "jointVel)\nحاصل سرعت کوریولیس و گریز از مرکز.\n"
        "مثال: " + R
        + "s=velocityProduct(r,0,1); s=s(1)")
    reg("externalForce", external_force545,
        "fext = externalForce(robot,bodyname,wrench"
        "[,configuration])\nماتریس نیروی بیرونی نسبت به پایه؛ "
        "wrench به صورت [Tx Ty Tz Fx Fy Fz] و با پیکربندی "
        "در قاب بدن است.\nمثال: " + R
        + "f=externalForce(r,'b1',[0 0 1 0 0 0]); s=f(1,3)")
    reg("checkCollision", check_collision545,
        "[isColliding,separationDist,witnessPts] = "
        "checkCollision(robot,config[,worldObjects])\n"
        "برخورد خودی و با جهان؛ گزینه‌های Exhaustive و "
        "IgnoreSelfCollision و SkippedSelfCollisions.\n"
        "مثال: " + R
        + "addCollision(getBody(r,'b1'),"
        "collisionSphere(0.1)); "
        "[hit,sep,wit]=checkCollision(r,0); s=hit(1)",
        (-1, 3))
    reg("showdetails", showdetails545,
        "showdetails(robot)\nجدول بدن‌ها، مفصل‌ها و والد و "
        "فرزندها را چاپ می‌کند.\nمثال: " + R
        + "showdetails(r); s=r.NumBodies(1)")
    reg("loadrobot", loadrobot545,
        "robot = loadrobot(name,DataFormat=...,"
        "Gravity=...)\nمدل کتابخانه‌ای؛ در این پیاده‌سازی "
        "puma560 از DH مستند ساخته می‌شود و نام‌های دیگر "
        "خطای صریح می‌دهند.\nمثال: "
        "robot=loadrobot('puma560','DataFormat','row'); "
        "s=robot.NumBodies(1)", (-1, 2))
    reg("importrobot", importrobot545,
        "robot = importrobot(filename|URDFtext[,format])\n"
        "واردات مدل URDF (زیرمجموعه)؛ SDF خطای صریح "
        "می‌دهد.\nمثال: robot=importrobot("
        "'<robot name=\"r\"><link name=\"L0\"/></robot>'); "
        "s=robot.NumBodies(1)", (-1, 2))
    reg("constraintPositionTarget",
        constraint_ctor(
            "constraintPositionTarget",
            ["ReferenceBody", "TargetPosition",
             "PositionTolerance", "Weights"]),
        "c = constraintPositionTarget(endeffector)\nقید "
        "موقعیت برای generalizedInverseKinematics.\n"
        "مثال: c=constraintPositionTarget('b1'); "
        "s=c.Weights(1)")
    reg("constraintOrientationTarget",
        constraint_ctor(
            "constraintOrientationTarget",
            ["ReferenceBody", "TargetOrientation",
             "OrientationTolerance", "AngularTolerance",
             "Weights"]),
        "c = constraintOrientationTarget(endeffector)\n"
        "قید جهت‌گیری با کواترنیون هدف.\n"
        "مثال: c=constraintOrientationTarget('b1'); "
        "s=c.TargetOrientation(1)")
    reg("constraintCartesianBounds",
        constraint_ctor(
            "constraintCartesianBounds",
            ["ReferenceBody", "TargetTransform", "Bounds",
             "Weights"]),
        "c = constraintCartesianBounds(endeffector)\nقید "
        "کران‌های دکارتی 3-by-2 نسبت به تبدیل هدف.\n"
        "مثال: c=constraintCartesianBounds('b1'); "
        "s=c.Bounds(3,2)")
    reg("constraintAiming",
        constraint_ctor(
            "constraintAiming",
            ["ReferenceBody", "TargetPoint",
             "AngularTolerance", "Weights"]),
        "c = constraintAiming(endeffector)\nقید نشانه‌روی "
        "محور z بدن به نقطهٔ هدف.\n"
        "مثال: c=constraintAiming('b1'); "
        "s=c.TargetPoint(1)")
    reg("constraintJointBounds",
        constraint_ctor(
            "constraintJointBounds",
            ["Bounds", "Weights"]),
        "c = constraintJointBounds(endeffector)\nقید "
        "کران‌های مفصلی n-by-2.\n"
        "مثال: c=constraintJointBounds('b1'); "
        "c.Bounds=[-1 1]; s=c.Bounds(1,2)")
    reg("constraintPoseTarget",
        constraint_ctor(
            "constraintPoseTarget",
            ["ReferenceBody", "TargetTransform",
             "PositionTolerance", "OrientationTolerance",
             "Weights"]),
        "c = constraintPoseTarget(endeffector)\nقید ژست "
        "کامل (موقعیت و جهت‌گیری).\n"
        "مثال: c=constraintPoseTarget('b1'); "
        "s=c.TargetTransform(1,1)")
    reg("addVisual", add_visual545,
        "addVisual(body,type,parameters[,tform],"
        "FaceColor=...,FaceAlpha=...)\nهندسهٔ تصویری به بدن "
        "می‌افزاید.\nمثال: b=rigidBody('b1'); "
        "addVisual(b,'Box',[0.1 0.1 0.1]); "
        "s=numel(b.Visuals)")
    reg("addCollision", add_collision545,
        "addCollision(body,collisionObject) یا "
        "addCollision(body,type,parameters[,tform])\n"
        "هندسهٔ برخوردی به بدن می‌افزاید.\n"
        "مثال: b=rigidBody('b1'); "
        "addCollision(b,'box',[0.1 0.1 0.1]); "
        "s=numel(b.Collisions)")
    reg("clearCollision", clear_collision545,
        "clearCollision(body)\nهمهٔ هندسه‌های برخوردی بدن "
        "را پاک می‌کند.\nمثال: b=rigidBody('b1'); "
        "addCollision(b,collisionSphere(0.1)); "
        "clearCollision(b); s=numel(b.Collisions)")
    reg("collisionBox", collision_ctor("collisionBox"),
        "box = collisionBox(x,y,z)\nجعبهٔ برخوردی با "
        "ویژگی‌های X و Y و Z و Pose.\n"
        "مثال: c=collisionBox(0.1,0.2,0.3); s=c.Z(1)")
    reg("collisionCylinder",
        collision_ctor("collisionCylinder"),
        "cyl = collisionCylinder(radius,length)\n"
        "استوانهٔ برخوردی در امتداد محور z محلی.\n"
        "مثال: c=collisionCylinder(0.05,0.25); "
        "s=c.Radius(1)")
    reg("collisionSphere", collision_ctor("collisionSphere"),
        "sph = collisionSphere(radius)\nکرهٔ برخوردی.\n"
        "مثال: c=collisionSphere(0.025); s=c.Radius(1)")
    reg("collisionCapsule",
        collision_ctor("collisionCapsule"),
        "cap = collisionCapsule(radius,length)\nکپسول "
        "برخوردی در امتداد محور z محلی.\n"
        "مثال: c=collisionCapsule(0.05,0.45); "
        "s=c.Radius(1)")
    reg("collisionMesh", collision_ctor("collisionMesh"),
        "mesh = collisionMesh(vertices)\nمش برخوردی از "
        "رأس‌های N-by-3 (پوستهٔ محدب در برخورد).\n"
        "مثال: c=collisionMesh([0 0 0;1 0 0;0 1 0]); "
        "s=size(c.Vertices,1)")
    reg("writeAsFunction", write_as_function545,
        "writeAsFunction(robot,filename)\nتابع سازندهٔ ربات "
        "را در فایل .m می‌نویسد؛ تابع ساخته‌شده آرگومان "
        "DataFormat می‌گیرد.\nمثال: " + R
        + "writeAsFunction(r,fullfile(tempdir,"
        "'tarazRobot545')); s=1")
    return S
