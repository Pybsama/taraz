"""گام ۵۴۲ — هستهٔ Robotics System Toolbox (لاین ۲).

هستهٔ درخت جسم صلب در تراز غایب بود: rigidBodyTree و
rigidBody و rigidBodyJoint و addBody و getBody و
replaceJoint و replaceBody و removeBody و subtree و
addSubtree و setFixedTransform و homeConfiguration و
randomConfiguration و getTransform و geometricJacobian و
centerOfMass هیچ‌یک builtin نبودند (۴٬۱۶۲ نام در آغاز
لاین؛ جست‌وجو در PHASES-fa.md و ext_*.py برای خانواده
هیچ ساختی نشان نداد). قراردادها از صفحه‌های رسمی
MathWorks خوانده شد: rigidBodyTree با BaseName پیش‌فرض
'base' و Gravity پیش‌فرض [0 0 0] و DataFormat پیش‌فرض
'struct' و صورت نام-مقدار MaxNumBodies و DataFormat؛
rigidBody(name) با مفصل fixed پیش‌فرض و Mass برابر 1 و
CenterOfMass برابر [0 0 0] و Inertia برابر
[1 1 1 0 0 0]؛ rigidBodyJoint(jname) fixed و
(jname,jtype) با jtype از fixed و revolute و prismatic،
PositionLimits پیش‌فرض [NaN NaN] و [-pi pi] و
[-0.5 0.5]، HomePosition پیش‌فرض 0 و JointAxis پیش‌فرض
[0 0 1] برای مفصل‌های متحرک و [NaN NaN NaN] برای fixed؛
setFixedTransform(joint,tform) تبدیل JointToParent را
می‌نشاند و ChildToJoint همانی می‌شود، صورت 'dh' با
[a alpha d theta] تبدیل ChildToJoint را از پارامترهای
Denavit-Hartenberg می‌سازد (theta برای revolute و d
برای prismatic نادیده) و صورت 'mdh' تبدیل
JointToParent را؛ homeConfiguration فهرست مرتب
HomePosition مفصل‌های غیرfixed است (ساختار JointName و
JointPosition یا بردار سطری/ستونی به DataFormat)؛
randomConfiguration پیکربندی درون PositionLimits
می‌سازد؛ getTransform(robot,config,body) نقطه‌های قاب
بدن را به قاب پایه می‌برد و صورت چهارآرگومانی از بدنهٔ
مبدأ به مقصد؛ geometricJacobian ماتریس 6-by-n با
[omega; v] نسبت به پایه است؛ centerOfMass با DataFormat
سطری یا ستونی مرکز جرم [x y z] و ژاکوبین 3-by-n
می‌دهد؛ removeBody و subtree زیر‌درخت را با BaseName
برابر نام والد برمی‌گردانند و addSubtree پایهٔ زیر‌درخت
را نمی‌افزاید. شیءها ساختار خانه‌اند با میدان کلاس
درونی RobClass542؛ جهش‌ها درجا روی همان شیء انجام
می‌شود. ثبت با glob خودکار ext_*.py است و mr.py دست
نخورده و هیچ نام موجودی override نمی‌شود (copy موجود
دست نمی‌خورد). شاهد فازینگ بذردار در test_fuzz542.py و
گزارش fuzz542-fa.md است.
"""


def register(H):
    import math
    import random as _random

    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    multi_out = H["multi_out"]
    name_value = H["name_value"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "رباتیک"
    CLS = "RobClass542"
    JOINT_TYPES = ("fixed", "revolute", "prismatic")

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
            # trvec2tform and kin return 4-by-4-by-1 here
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

    def vec3(name, v, what):
        a = finite(name, arr_of(name, v, what), what).ravel()
        if a.size != 3:
            err(name, f"{what} بردار سه‌عضوی باشد")
        return a

    def scalar_of(name, v, what):
        a = finite(name, arr_of(name, v, what), what)
        if a.size != 1:
            err(name, f"{what} اسکالر باشد")
        return float(a.ravel()[0])

    # ---------- joint / body / tree construction ----------
    def make_joint(jname, jtype):
        if jtype == "fixed":
            axis = np.array([[np.nan, np.nan, np.nan]])
            limits = np.array([[np.nan, np.nan]])
        elif jtype == "revolute":
            axis = np.array([[0.0, 0.0, 1.0]])
            limits = np.array([[-math.pi, math.pi]])
        else:
            axis = np.array([[0.0, 0.0, 1.0]])
            limits = np.array([[-0.5, 0.5]])
        return struct_of([
            ("Type", jtype),
            ("Name", jname),
            ("JointAxis", axis),
            ("PositionLimits", limits),
            ("HomePosition", np.array([[0.0]])),
            ("JointToParentTransform", np.eye(4)),
            ("ChildToJointTransform", np.eye(4)),
            (CLS, "rigidBodyJoint"),
        ])

    def make_body(bname):
        return struct_of([
            ("Name", bname),
            ("Joint", make_joint(bname, "fixed")),
            ("Mass", np.array([[1.0]])),
            ("CenterOfMass", np.zeros((1, 3))),
            ("Inertia",
             np.array([[1.0, 1.0, 1.0, 0.0, 0.0, 0.0]])),
            ("Parent", np.zeros((0, 0))),
            ("Children", CellArray([])),
            ("Visuals", CellArray([])),
            ("Collisions", CellArray([])),
            (CLS, "rigidBody"),
        ])

    def body_name(body):
        return fields_of(body).get("Name")

    def joint_of(body):
        return fields_of(body).get("Joint")

    def joint_fields(body):
        return fields_of(joint_of(body))

    def sync_tree(f):
        bodies = f["Bodies542"]
        f["NumBodies"] = np.array([[float(len(bodies))]])
        f["Bodies"] = CellArray([list(bodies)]) \
            if bodies else CellArray([])
        f["BodyNames"] = CellArray(
            [[body_name(b) for b in bodies]]) \
            if bodies else CellArray([])
        # Parent / Children snapshots (no reference cycles)
        parents = f["Parents542"]
        for body, parent in zip(bodies, parents):
            bf = fields_of(body)
            if parent is None:
                base = f.get("Base")
                bf["Parent"] = snapshot(base) \
                    if base is not None else np.zeros((0, 0))
            else:
                bf["Parent"] = snapshot(parent)
            kids = [b for b, p in zip(bodies, parents)
                    if p is body]
            bf["Children"] = CellArray(
                [[snapshot(k) for k in kids]]) \
                if kids else CellArray([])

    def snapshot(body):
        if body is None or cls_of(body) != "rigidBody":
            return np.zeros((0, 0))
        f = fields_of(body)
        pairs = []
        for k in body.fields:
            v = f[k]
            if k == "Parent":
                v = np.zeros((0, 0))
            elif k == "Children":
                v = CellArray([])
            pairs.append((k, v))
        return struct_of(pairs)

    def make_tree(base_name="base", data_format="struct",
                  gravity=None, max_bodies=None):
        base = make_body(base_name)
        f_pairs = [
            ("NumBodies", np.array([[0.0]])),
            ("Bodies", CellArray([])),
            ("Base", base),
            ("BodyNames", CellArray([])),
            ("BaseName", base_name),
            ("Gravity", np.zeros((1, 3))
             if gravity is None else gravity),
            ("DataFormat", data_format),
            ("Bodies542", []),
            ("Parents542", []),
            ("MaxNumBodies542", max_bodies),
            (CLS, "rigidBodyTree"),
        ]
        tree = struct_of(f_pairs)
        sync_tree(fields_of(tree))
        return tree

    def tree_of(name, v):
        if cls_of(v) != "rigidBodyTree":
            err(name, "ورودی rigidBodyTree باشد")
        return fields_of(v)

    def body_of(name, v):
        if cls_of(v) != "rigidBody":
            err(name, "ورودی rigidBody باشد")
        jf = joint_fields(v)
        if jf is None or jf.get(CLS) != "rigidBodyJoint":
            err(name, "Joint بدن rigidBodyJoint باشد")
        return v

    def joint_obj(name, v):
        if cls_of(v) != "rigidBodyJoint":
            err(name, "ورودی rigidBodyJoint باشد")
        return v

    def find_body(f, bname):
        for b in f["Bodies542"]:
            if body_name(b) == bname:
                return b
        return None

    def check_unique(name, f, body, skip=None):
        bname = body_name(body)
        jname = joint_fields(body).get("Name")
        for b in f["Bodies542"]:
            if b is skip:
                continue
            if body_name(b) == bname:
                err(name, f"نام بدن '{bname}' تکراری است")
            if joint_fields(b).get("Name") == jname:
                err(name, f"نام مفصل '{jname}' تکراری است")
        if bname == f.get("BaseName"):
            err(name, "نام بدن با BaseName یکی است")

    def rigid_body_tree(it, a):
        name = "rigidBodyTree"
        opts = name_value(name, a,
                          ["MaxNumBodies", "DataFormat"]) \
            if a else {}
        data_format = "struct"
        if "DataFormat" in opts:
            data_format = text_arg(
                name, opts["DataFormat"], "DataFormat")
            if data_format not in ("struct", "row",
                                   "column"):
                err(name, "DataFormat از struct و row و "
                    "column باشد")
        max_bodies = None
        if "MaxNumBodies" in opts:
            x = scalar_of(name, opts["MaxNumBodies"],
                          "MaxNumBodies")
            if x < 1 or x != int(x):
                err(name, "MaxNumBodies صحیح مثبت باشد")
            max_bodies = int(x)
        return make_tree(data_format=data_format,
                         max_bodies=max_bodies)

    def rigid_body(it, a):
        name = "rigidBody"
        if len(a) != 1:
            err(name, "rigidBody(name) می‌خواهد")
        return make_body(text_arg(name, a[0], "name"))

    def rigid_body_joint(it, a):
        name = "rigidBodyJoint"
        if len(a) not in (1, 2):
            err(name, "rigidBodyJoint(jname,jtype) "
                "می‌خواهد")
        jname = text_arg(name, a[0], "jname")
        jtype = "fixed"
        if len(a) == 2:
            jtype = text_arg(name, a[1], "jtype")
            if jtype == "floating":
                err(name, "مفصل floating ساخته نشده است")
            if jtype not in JOINT_TYPES:
                err(name, "jtype از fixed و revolute و "
                    "prismatic باشد")
        return make_joint(jname, jtype)

    # ---------- tree mutation ----------
    def add_body(it, a):
        name = "addBody"
        if len(a) != 3:
            err(name, "addBody(robot,body,parentname) "
                "می‌خواهد")
        f = tree_of(name, a[0])
        body = body_of(name, a[1])
        parent_name = text_arg(name, a[2], "parentname")
        if parent_name == f.get("BaseName"):
            parent = None
        else:
            parent = find_body(f, parent_name)
            if parent is None:
                err(name, f"بدن والد '{parent_name}' "
                    "در درخت نیست")
        check_unique(name, f, body)
        if any(b is body for b in f["Bodies542"]):
            err(name, "بدن از پیش در درخت است")
        limit = f.get("MaxNumBodies542")
        if limit is not None \
                and len(f["Bodies542"]) >= limit:
            err(name, "شمار بدن‌ها از MaxNumBodies "
                "گذشته است")
        f["Bodies542"].append(body)
        f["Parents542"].append(parent)
        sync_tree(f)
        return np.zeros((0, 0))

    def get_body(it, a):
        name = "getBody"
        if len(a) != 2:
            err(name, "getBody(robot,bodyname) می‌خواهد")
        f = tree_of(name, a[0])
        bname = text_arg(name, a[1], "bodyname")
        body = find_body(f, bname)
        if body is None:
            err(name, f"بدن '{bname}' در درخت نیست")
        return body

    def replace_joint(it, a):
        name = "replaceJoint"
        if len(a) != 3:
            err(name, "replaceJoint(robot,bodyname,joint) "
                "می‌خواهد")
        f = tree_of(name, a[0])
        bname = text_arg(name, a[1], "bodyname")
        body = find_body(f, bname)
        if body is None:
            err(name, f"بدن '{bname}' در درخت نیست")
        new_joint = joint_obj(name, a[2])
        old = joint_fields(body)
        nf = fields_of(new_joint)
        # Preserve the fixed transforms when the new joint
        # still carries the default identities, so the
        # downstream geometry is unaffected; an explicit
        # setFixedTransform on the new joint wins.
        if np.allclose(nf["JointToParentTransform"],
                       np.eye(4)) \
                and np.allclose(
                    nf["ChildToJointTransform"], np.eye(4)):
            nf["JointToParentTransform"] = np.array(
                old["JointToParentTransform"], dtype=float)
            nf["ChildToJointTransform"] = np.array(
                old["ChildToJointTransform"], dtype=float)
        for b in f["Bodies542"]:
            if b is not body and joint_fields(b).get(
                    "Name") == nf.get("Name"):
                err(name, "نام مفصل تکراری است")
        fields_of(body)["Joint"] = new_joint
        sync_tree(f)
        return np.zeros((0, 0))

    def replace_body(it, a):
        name = "replaceBody"
        if len(a) != 3:
            err(name, "replaceBody(robot,bodyname,body) "
                "می‌خواهد")
        f = tree_of(name, a[0])
        bname = text_arg(name, a[1], "bodyname")
        new_body = body_of(name, a[2])
        if body_name(new_body) != bname:
            err(name, "نام بدن تازه با bodyname یکی باشد")
        for i, b in enumerate(f["Bodies542"]):
            if body_name(b) == bname:
                check_unique(name, f, new_body, skip=b)
                f["Bodies542"][i] = new_body
                f["Parents542"] = [
                    new_body if p is b else p
                    for p in f["Parents542"]]
                sync_tree(f)
                return np.zeros((0, 0))
        err(name, f"بدن '{bname}' در درخت نیست")

    def descendants(f, root):
        out = [root]
        queue = [root]
        while queue:
            cur = queue.pop(0)
            for b, p in zip(f["Bodies542"],
                            f["Parents542"]):
                if p is cur and b not in out:
                    out.append(b)
                    queue.append(b)
        # keep tree order
        return [b for b in f["Bodies542"] if b in out]

    def copy_body(body):
        f = fields_of(body)
        jf = joint_fields(body)
        joint = struct_of([
            (k, np.array(jf[k], dtype=float)
             if isinstance(jf[k], np.ndarray) else jf[k])
            for k in joint_of(body).fields])
        pairs = []
        for k in body.fields:
            v = f[k]
            if k == "Joint":
                v = joint
            elif isinstance(v, np.ndarray):
                v = np.array(v, dtype=float)
            pairs.append((k, v))
        return struct_of(pairs)

    def extract_subtree(f, bname, remove):
        root = find_body(f, bname)
        if root is None:
            return None
        idx = f["Bodies542"].index(root)
        parent = f["Parents542"][idx]
        base_name = body_name(parent) if parent is not None \
            else f.get("BaseName")
        members = descendants(f, root)
        member_set = set(id(b) for b in members)
        sub = make_tree(
            base_name=base_name,
            data_format=f.get("DataFormat", "struct"),
            gravity=np.array(
                f.get("Gravity", np.zeros((1, 3))),
                dtype=float))
        sf = fields_of(sub)
        if remove:
            pairs = [(b, p) for b, p in zip(
                f["Bodies542"], f["Parents542"])
                if id(b) not in member_set]
            moved = [(b, None if b is root else p)
                     for b, p in zip(f["Bodies542"],
                                     f["Parents542"])
                     if id(b) in member_set]
            f["Bodies542"] = [b for b, _ in pairs]
            f["Parents542"] = [p for _, p in pairs]
            sf["Bodies542"] = [b for b, _ in moved]
            sf["Parents542"] = [p for _, p in moved]
            sync_tree(f)
        else:
            copies = {id(b): copy_body(b) for b in members}
            sf["Bodies542"] = [copies[id(b)]
                               for b in members]
            sf["Parents542"] = [
                None if b is root else copies[id(p)]
                for b, p in zip(f["Bodies542"],
                                f["Parents542"])
                if id(b) in member_set]
        sync_tree(sf)
        return sub

    def remove_body(it, a):
        name = "removeBody"
        if len(a) != 2:
            err(name, "removeBody(robot,bodyname) می‌خواهد")
        f = tree_of(name, a[0])
        bname = text_arg(name, a[1], "bodyname")
        sub = extract_subtree(f, bname, remove=True)
        if sub is None:
            err(name, f"بدن '{bname}' در درخت نیست")
        return sub

    def subtree(it, a):
        name = "subtree"
        if len(a) != 2:
            err(name, "subtree(robot,bodyname) می‌خواهد")
        f = tree_of(name, a[0])
        bname = text_arg(name, a[1], "bodyname")
        sub = extract_subtree(f, bname, remove=False)
        if sub is None:
            err(name, f"بدن '{bname}' در درخت نیست")
        return sub

    def add_subtree(it, a):
        name = "addSubtree"
        if len(a) != 3:
            err(name, "addSubtree(robot,bodyname,"
                "subtreerobot) می‌خواهد")
        f = tree_of(name, a[0])
        bname = text_arg(name, a[1], "bodyname")
        sf = tree_of(name, a[2])
        if bname == f.get("BaseName"):
            parent = None
        else:
            parent = find_body(f, bname)
            if parent is None:
                err(name, f"بدن '{bname}' در درخت نیست")
        for b in sf["Bodies542"]:
            check_unique(name, f, b)
        limit = f.get("MaxNumBodies542")
        if limit is not None and len(f["Bodies542"]) \
                + len(sf["Bodies542"]) > limit:
            err(name, "شمار بدن‌ها از MaxNumBodies "
                "گذشته است")
        for b, p in zip(sf["Bodies542"],
                        sf["Parents542"]):
            f["Bodies542"].append(b)
            f["Parents542"].append(parent if p is None
                                   else p)
        sync_tree(f)
        return np.zeros((0, 0))

    # ---------- fixed transform ----------
    def dh_matrix(a_, alpha, d, theta):
        ct, st = math.cos(theta), math.sin(theta)
        ca, sa = math.cos(alpha), math.sin(alpha)
        return np.array([
            [ct, -st * ca, st * sa, a_ * ct],
            [st, ct * ca, -ct * sa, a_ * st],
            [0.0, sa, ca, d],
            [0.0, 0.0, 0.0, 1.0]])

    def set_fixed_transform(it, a):
        name = "setFixedTransform"
        if len(a) not in (2, 3):
            err(name, "setFixedTransform(joint,tform) یا "
                "(joint,params,'dh'|'mdh') می‌خواهد")
        joint = joint_obj(name, a[0])
        jf = fields_of(joint)
        jtype = jf.get("Type")
        if len(a) == 2:
            t = finite(name, arr_of(name, a[1], "tform"),
                       "tform")
            if t.shape != (4, 4):
                err(name, "tform ماتریس 4-by-4 باشد")
            if not np.allclose(t[3], [0, 0, 0, 1],
                               atol=1e-9):
                err(name, "ردیف آخر tform برابر "
                    "[0 0 0 1] باشد")
            jf["JointToParentTransform"] = t
            jf["ChildToJointTransform"] = np.eye(4)
            return np.zeros((0, 0))
        mode = text_arg(name, a[2], "mode")
        if mode not in ("dh", "mdh"):
            err(name, "mode از 'dh' و 'mdh' باشد")
        p = finite(name, arr_of(name, a[1], "params"),
                   "params").ravel()
        if p.size != 4:
            err(name, "پارامترها [a alpha d theta] باشند")
        a_, alpha, d, theta = p
        if mode == "dh":
            # theta is the revolute position and d the
            # prismatic position; the fixed part drops the
            # configuration-dependent element.
            fixed_theta = 0.0 if jtype == "revolute" \
                else theta
            fixed_d = 0.0 if jtype == "prismatic" else d
            jf["ChildToJointTransform"] = dh_matrix(
                a_, alpha, fixed_d, fixed_theta)
            jf["JointToParentTransform"] = np.eye(4)
        else:
            # Modified DH: RotX(alpha) TransX(a) then the
            # joint motion, then TransZ(d); TransZ(d)
            # commutes with the revolute motion, so it
            # rides in JointToParentTransform.
            ca, sa = math.cos(alpha), math.sin(alpha)
            fixed_d = 0.0 if jtype == "prismatic" else d
            t = np.array([
                [1.0, 0.0, 0.0, a_],
                [0.0, ca, -sa, 0.0],
                [0.0, sa, ca, 0.0],
                [0.0, 0.0, 0.0, 1.0]])
            t[:3, 3] = t[:3, :3] @ np.array(
                [0.0, 0.0, fixed_d]) \
                + np.array([a_, 0.0, 0.0])
            jf["JointToParentTransform"] = t
            jf["ChildToJointTransform"] = np.eye(4)
        return np.zeros((0, 0))

    # ---------- configuration ----------
    def nonfixed(f):
        return [b for b in f["Bodies542"]
                if joint_fields(b).get("Type") != "fixed"]

    def joint_limits(name, body):
        jf = joint_fields(body)
        lim = arr_of(name, jf.get("PositionLimits"),
                     "PositionLimits").ravel()
        if lim.size != 2 or np.any(np.isnan(lim)) \
                or lim[0] > lim[1]:
            err(name, "PositionLimits بازهٔ [min max] "
                "باشد")
        return lim

    def home_position(name, body):
        jf = joint_fields(body)
        x = scalar_of(name, jf.get("HomePosition"),
                      "HomePosition")
        lim = joint_limits(name, body)
        if x < lim[0] or x > lim[1]:
            err(name, "HomePosition درون PositionLimits "
                "باشد")
        return x

    def format_config(f, bodies, values):
        fmt = f.get("DataFormat", "struct")
        if fmt == "row":
            return np.array([values], dtype=float) \
                if values else np.zeros((0, 0))
        if fmt == "column":
            return np.array(values, dtype=float) \
                .reshape(-1, 1) if values \
                else np.zeros((0, 0))
        if not bodies:
            return StructArray(
                ["JointName", "JointPosition"], [[]])
        return StructArray(
            ["JointName", "JointPosition"],
            [[{"JointName": joint_fields(b).get("Name"),
               "JointPosition": np.array([[v]])}
              for b, v in zip(bodies, values)]])

    def home_configuration(it, a):
        name = "homeConfiguration"
        if len(a) != 1:
            err(name, "homeConfiguration(robot) می‌خواهد")
        f = tree_of(name, a[0])
        bodies = nonfixed(f)
        return format_config(
            f, bodies,
            [home_position(name, b) for b in bodies])

    def random_configuration(it, a):
        name = "randomConfiguration"
        if len(a) != 1:
            err(name, "randomConfiguration(robot) می‌خواهد")
        f = tree_of(name, a[0])
        bodies = nonfixed(f)
        values = []
        for b in bodies:
            lim = joint_limits(name, b)
            if not np.all(np.isfinite(lim)):
                err(name, "PositionLimits متناهی باشد تا "
                    "پیکربندی تصادفی ساخته شود")
            values.append(_random.uniform(lim[0], lim[1]))
        return format_config(f, bodies, values)

    def parse_config(name, f, config):
        bodies = nonfixed(f)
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
                    given[jname] = scalar_of(
                        name, entry.get("JointPosition"),
                        "JointPosition")
            values = []
            for b in bodies:
                jname = joint_fields(b).get("Name")
                if jname not in given:
                    err(name, f"مفصل '{jname}' در "
                        "پیکربندی نیست")
                values.append(given[jname])
            return bodies, values
        if fmt == "struct":
            err(name, "پیکربندی برداری DataFormat سطری یا "
                "ستونی می‌خواهد")
        a = finite(name, arr_of(name, config,
                                "configuration"),
                   "configuration")
        if fmt == "row" and a.shape[0] != 1 \
                and a.size:
            err(name, "پیکربندی بردار سطری باشد")
        if fmt == "column" and a.shape[1] != 1 \
                and a.size:
            err(name, "پیکربندی بردار ستونی باشد")
        values = a.ravel().tolist()
        if len(values) != len(bodies):
            err(name, "طول پیکربندی برابر شمار مفصل‌های "
                "غیرfixed باشد")
        return bodies, values

    # ---------- kinematics ----------
    def axis_of(name, body):
        jf = joint_fields(body)
        axis = vec3(name, jf.get("JointAxis"), "JointAxis")
        n = float(np.linalg.norm(axis))
        if n == 0:
            err(name, "JointAxis ناصفر باشد")
        return axis / n

    def motion(name, body, q):
        jf = joint_fields(body)
        jtype = jf.get("Type")
        t = np.eye(4)
        if jtype == "fixed":
            return t
        axis = axis_of(name, body)
        if jtype == "prismatic":
            t[:3, 3] = axis * q
            return t
        k = np.array([[0.0, -axis[2], axis[1]],
                      [axis[2], 0.0, -axis[0]],
                      [-axis[1], axis[0], 0.0]])
        t[:3, :3] = np.eye(3) + math.sin(q) * k \
            + (1.0 - math.cos(q)) * (k @ k)
        return t

    def kinematics(name, f, config):
        """Return (transforms, joint_frames, qmap).

        transforms: body -> 4x4 base-from-body.
        joint_frames: body -> 4x4 base-from-joint
        predecessor frame (parent * JointToParent).
        """
        bodies, values = parse_config(name, f, config)
        qmap = {id(b): v for b, v in zip(bodies, values)}
        transforms = {}
        joint_frames = {}
        # parents are added before children, but resolve
        # recursively so order never matters
        def resolve(body):
            if id(body) in transforms:
                return transforms[id(body)]
            idx = f["Bodies542"].index(body)
            parent = f["Parents542"][idx]
            t_parent = resolve(parent) \
                if parent is not None else np.eye(4)
            jf = joint_fields(body)
            j2p = np.asarray(
                jf.get("JointToParentTransform"),
                dtype=float)
            c2j = np.asarray(
                jf.get("ChildToJointTransform"),
                dtype=float)
            if j2p.shape != (4, 4) or c2j.shape != (4, 4):
                err(name, "تبدیل‌های ثابت مفصل 4-by-4 "
                    "باشند")
            joint_frames[id(body)] = t_parent @ j2p
            t = joint_frames[id(body)] \
                @ motion(name, body, qmap.get(id(body), 0.0)) \
                @ c2j
            transforms[id(body)] = t
            return t
        for b in f["Bodies542"]:
            resolve(b)
        return transforms, joint_frames, qmap, bodies

    def path_to(f, body):
        chain = []
        cur = body
        while cur is not None:
            chain.append(cur)
            idx = f["Bodies542"].index(cur)
            cur = f["Parents542"][idx]
        return list(reversed(chain))

    def body_named(name, f, bname):
        if bname == f.get("BaseName"):
            return None
        body = find_body(f, bname)
        if body is None:
            err(name, f"بدن '{bname}' در درخت نیست")
        return body

    def get_transform(it, a):
        name = "getTransform"
        if len(a) not in (3, 4):
            err(name, "getTransform(robot,configuration,"
                "bodyname) می‌خواهد")
        f = tree_of(name, a[0])
        transforms, _, _, _ = kinematics(name, f, a[1])
        source = body_named(
            name, f, text_arg(name, a[2], "bodyname"))
        t_source = np.eye(4) if source is None \
            else transforms[id(source)]
        if len(a) == 3:
            return t_source
        target = body_named(
            name, f, text_arg(name, a[3], "targetbody"))
        t_target = np.eye(4) if target is None \
            else transforms[id(target)]
        return np.linalg.inv(t_target) @ t_source

    def point_jacobian(name, f, joint_frames, bodies,
                       chain_ids, point):
        """Linear-velocity Jacobian of a world point."""
        jac = np.zeros((3, len(bodies)))
        for j, b in enumerate(bodies):
            if id(b) not in chain_ids:
                continue
            jf = joint_fields(b)
            frame = joint_frames[id(b)]
            axis_world = frame[:3, :3] @ axis_of(name, b)
            if jf.get("Type") == "prismatic":
                jac[:, j] = axis_world
            else:
                jac[:, j] = np.cross(
                    axis_world, point - frame[:3, 3])
        return jac

    def geometric_jacobian(it, a):
        name = "geometricJacobian"
        if len(a) not in (3, 4):
            err(name, "geometricJacobian(robot,"
                "configuration,endeffectorname) می‌خواهد")
        f = tree_of(name, a[0])
        ee_name = text_arg(name, a[2], "endeffectorname")
        if len(a) == 4:
            ref = text_arg(name, a[3], "referenceframe")
            if ref != f.get("BaseName"):
                err(name, "ژاکوبین نسبت به قاب مرجع "
                    "غیرپایه ساخته نشده است")
        transforms, joint_frames, _, bodies = kinematics(
            name, f, a[1])
        ee = body_named(name, f, ee_name)
        if ee is None:
            return np.zeros((6, len(bodies)))
        chain_ids = {id(b) for b in path_to(f, ee)}
        point = transforms[id(ee)][:3, 3]
        jac = np.zeros((6, len(bodies)))
        jac[3:, :] = point_jacobian(
            name, f, joint_frames, bodies, chain_ids, point)
        for j, b in enumerate(bodies):
            if id(b) in chain_ids \
                    and joint_fields(b).get("Type") \
                    == "revolute":
                frame = joint_frames[id(b)]
                jac[:3, j] = frame[:3, :3] \
                    @ axis_of(name, b)
        return jac

    def center_of_mass(it, a):
        name = "centerOfMass"
        if len(a) not in (1, 2):
            err(name, "centerOfMass(robot,configuration) "
                "می‌خواهد")
        f = tree_of(name, a[0])
        if f.get("DataFormat", "struct") == "struct":
            err(name, "centerOfMass DataFormat سطری یا "
                "ستونی می‌خواهد")
        if len(a) == 1:
            bodies = nonfixed(f)
            values = [home_position(name, b)
                      for b in bodies]
            config = np.array([values], dtype=float) \
                if f.get("DataFormat") == "row" \
                else np.array(values, dtype=float) \
                .reshape(-1, 1)
            if not values:
                config = np.zeros((0, 0))
        else:
            config = a[1]
        transforms, joint_frames, _, bodies = kinematics(
            name, f, config)
        total = 0.0
        com = np.zeros(3)
        jac = np.zeros((3, len(bodies)))
        for b in f["Bodies542"]:
            bf = fields_of(b)
            mass = scalar_of(name, bf.get("Mass"), "Mass")
            if mass < 0:
                err(name, "Mass نامنفی باشد")
            local = vec3(name, bf.get("CenterOfMass"),
                         "CenterOfMass")
            point = (transforms[id(b)]
                     @ np.append(local, 1.0))[:3]
            total += mass
            com += mass * point
            chain_ids = {id(x) for x in path_to(f, b)}
            jac += mass * point_jacobian(
                name, f, joint_frames, bodies, chain_ids,
                point)
        if total == 0:
            err(name, "جرم کل ربات صفر است")
        return multi_out(it, [(com / total).reshape(1, 3),
                              jac / total])

    S = {}

    def add(name, fn, help_text, arity):
        S[name] = (fn, help_text, arity, cat)

    add("rigidBodyTree", rigid_body_tree,
        "robot = rigidBodyTree\n"
        "درخت جسم صلب ربات؛ BaseName پیش‌فرض 'base' و "
        "Gravity پیش‌فرض [0 0 0] و DataFormat پیش‌فرض "
        "'struct' و گزینه‌های MaxNumBodies و DataFormat "
        "مستند است.\n"
        "مثال: robot = rigidBodyTree(); "
        "s = robot.NumBodies(1)", (-1, 1))
    add("rigidBody", rigid_body,
        "body = rigidBody(name)\n"
        "جسم صلب با مفصل fixed پیش‌فرض و Mass برابر 1 و "
        "CenterOfMass برابر [0 0 0] و Inertia برابر "
        "[1 1 1 0 0 0].\n"
        "مثال: b = rigidBody('b1'); s = b.Mass(1)", (1, 1))
    add("rigidBodyJoint", rigid_body_joint,
        "joint = rigidBodyJoint(jname,jtype)\n"
        "مفصل fixed یا revolute یا prismatic؛ "
        "PositionLimits پیش‌فرض [NaN NaN] و [-pi pi] و "
        "[-0.5 0.5] و HomePosition برابر 0.\n"
        "مثال: j = rigidBodyJoint('jnt1','revolute'); "
        "s = j.HomePosition(1)", (-1, 1))
    add("addBody", add_body,
        "addBody(robot,body,parentname)\n"
        "افزودن بدن به درخت زیر والد نام‌برده یا پایه.\n"
        "مثال: robot = rigidBodyTree(); "
        "b = rigidBody('b1'); addBody(robot,b,'base'); "
        "s = robot.NumBodies(1)", (3, 1))
    add("getBody", get_body,
        "body = getBody(robot,bodyname)\n"
        "گرفتن بدن از درخت با نام.\n"
        "مثال: robot = rigidBodyTree(); "
        "b = rigidBody('b1'); addBody(robot,b,'base'); "
        "c = getBody(robot,'b1'); s = c.Mass(1)", (2, 1))
    add("replaceJoint", replace_joint,
        "replaceJoint(robot,bodyname,joint)\n"
        "جایگزینی مفصل بدن در درخت؛ تبدیل‌های ثابت مفصل "
        "پیشین می‌مانند مگر setFixedTransform روی مفصل "
        "تازه نشسته باشد.\n"
        "مثال: robot = rigidBodyTree(); "
        "b = rigidBody('b1'); addBody(robot,b,'base'); "
        "replaceJoint(robot,'b1',"
        "rigidBodyJoint('j1','revolute')); "
        "s = robot.NumBodies(1)", (3, 1))
    add("replaceBody", replace_body,
        "replaceBody(robot,bodyname,body)\n"
        "جایگزینی بدن هم‌نام در درخت با نگه‌داشتن والد و "
        "فرزندان.\n"
        "مثال: robot = rigidBodyTree(); "
        "b = rigidBody('b1'); addBody(robot,b,'base'); "
        "b.Mass = 2; replaceBody(robot,'b1',b); "
        "s = robot.NumBodies(1)", (3, 1))
    add("removeBody", remove_body,
        "subtree = removeBody(robot,bodyname)\n"
        "برداشتن بدن و زیر‌درختش؛ BaseName زیر‌درخت نام "
        "والد است.\n"
        "مثال: robot = rigidBodyTree(); "
        "b = rigidBody('b1'); addBody(robot,b,'base'); "
        "sub = removeBody(robot,'b1'); "
        "s = sub.NumBodies(1)", (2, 1))
    add("subtree", subtree,
        "newSubtree = subtree(robot,bodyname)\n"
        "ساخت زیر‌درخت از بدن نام‌برده و پیوستگانش با "
        "BaseName برابر نام والد.\n"
        "مثال: robot = rigidBodyTree(); "
        "b = rigidBody('b1'); addBody(robot,b,'base'); "
        "sub = subtree(robot,'b1'); "
        "s = sub.NumBodies(1)", (2, 1))
    add("addSubtree", add_subtree,
        "addSubtree(robot,bodyname,subtreerobot)\n"
        "چسباندن زیر‌درخت به بدن نام‌برده؛ پایهٔ زیر‌درخت "
        "افزوده نمی‌شود.\n"
        "مثال: robot = rigidBodyTree(); "
        "sub = rigidBodyTree(); b = rigidBody('b1'); "
        "addBody(sub,b,'base'); "
        "addSubtree(robot,'base',sub); "
        "s = robot.NumBodies(1)", (3, 1))
    add("setFixedTransform", set_fixed_transform,
        "setFixedTransform(joint,tform)\n"
        "نشاندن تبدیل ثابت مفصل؛ صورت tform تبدیل "
        "JointToParent و صورت‌های 'dh' و 'mdh' با "
        "[a alpha d theta] مستند است.\n"
        "مثال: j = rigidBodyJoint('j1','revolute'); "
        "setFixedTransform(j,[0 pi/2 0 0],'dh'); "
        "T = j.ChildToJointTransform; s = T(1,1)", (-1, 1))
    add("homeConfiguration", home_configuration,
        "configuration = homeConfiguration(robot)\n"
        "پیکربندی خانه: HomePosition مفصل‌های غیرfixed به "
        "ترتیب، ساختار یا بردار به DataFormat.\n"
        "مثال: robot = rigidBodyTree(); "
        "b = rigidBody('b1'); "
        "b.Joint = rigidBodyJoint('j1','revolute'); "
        "addBody(robot,b,'base'); "
        "c = homeConfiguration(robot); "
        "s = c(1).JointPosition(1)", (1, 1))
    add("randomConfiguration", random_configuration,
        "configuration = randomConfiguration(robot)\n"
        "پیکربندی تصادفی درون PositionLimits هر مفصل "
        "غیرfixed.\n"
        "مثال: robot = rigidBodyTree('DataFormat','row'); "
        "b = rigidBody('b1'); "
        "b.Joint = rigidBodyJoint('j1','revolute'); "
        "addBody(robot,b,'base'); "
        "c = randomConfiguration(robot); s = c(1)", (1, 1))
    add("getTransform", get_transform,
        "transform = getTransform(robot,configuration,"
        "bodyname)\n"
        "تبدیل همگن قاب بدن به قاب پایه؛ صورت "
        "چهارآرگومانی از بدنهٔ مبدأ به مقصد است.\n"
        "مثال: robot = rigidBodyTree('DataFormat','row'); "
        "b = rigidBody('b1'); "
        "b.Joint = rigidBodyJoint('j1','revolute'); "
        "addBody(robot,b,'base'); "
        "T = getTransform(robot,0,'b1'); s = T(1,1)",
        (-1, 1))
    add("geometricJacobian", geometric_jacobian,
        "jacobian = geometricJacobian(robot,configuration,"
        "endeffectorname)\n"
        "ژاکوبین هندسی 6-by-n نسبت به پایه با [omega; v].\n"
        "مثال: robot = rigidBodyTree('DataFormat','row'); "
        "b = rigidBody('b1'); "
        "b.Joint = rigidBodyJoint('j1','revolute'); "
        "addBody(robot,b,'base'); "
        "J = geometricJacobian(robot,0,'b1'); s = J(3,1)",
        (-1, 1))
    add("centerOfMass", center_of_mass,
        "com = centerOfMass(robot,configuration)\n"
        "مرکز جرم [x y z] نسبت به پایه و ژاکوبین آن؛ "
        "DataFormat سطری یا ستونی می‌خواهد.\n"
        "مثال: robot = rigidBodyTree('DataFormat','row'); "
        "b = rigidBody('b1'); addBody(robot,b,'base'); "
        "c = centerOfMass(robot); s = c(1)", (-1, 2))
    return S
