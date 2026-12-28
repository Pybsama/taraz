"""گام ۷۵۸ — هستهٔ Simulink 3D Animation (لاین ۲).

نامزدها سنجیده شدند: MATLAB Support Package for
Raspberry Pi Hardware هجده نام سادهٔ مستند غایب داشت و
Image Processing Toolbox هشت و Simulink Design
Verifier پانزده و Simulink Coder یازده و HDL Verifier
هشت و LEGO MINDSTORMS EV3 دوازده و Signal Integrity
Toolbox شش و Motor Control Blockset هفت و Simscape
Multibody هشت و Financial Instruments Toolbox دوازده و
Spreadsheet Link ده و ThingSpeak هشت و Parrot/Ryze
Drone یازده و BeagleBone Black پانزده و Datafeed
Toolbox هفت نام سادهٔ مستند غایب داشتند و MATLAB
Coder و Simulink Test و API کنونی sim3d نقطه‌دارند
(coder.* و sltest.* و sim3d.*)؛ هر هفده گروه رد شدند و
Simulink 3D Animation (رابط قدیمی VRML/X3D) برگزیده شد
که در هیچ فاز پیشین فازینگ نشده بود: ۳۲ نام سادهٔ
مستند غایب پیش از ساخت در برابر mr.BUILTINS
راستی‌آزمایی شد (جمع کل هنگام بررسی ۶۰۶۱ بود و با
لاین‌های موازی در حرکت است؛ افزودهٔ این فایل دقیقاً
۳۲ است). قراردادها از صفحه‌های رسمی MathWorks خوانده
شد: فهرست تابع‌های VRML/X3D در یادداشت انتشار R2023b
(vredit تا vrview) و vrworld('robot_scene','new') و
[node,W,tforms]=vrinsertrobot(w,RBT) و
vrupdaterobot(RBT,tforms,config) و vrphysmod(
'my world.wrl','my model') و vrsetpref('DefaultViewer',
'web'/'factory') و vrview('filename','-internal'/'-web')
و r=vrrotmat2vec(m) و m=vrrotvec2mat(r) با options.epsilon
پیش‌فرض 1e-12 و رابطهٔ مختصات [xm,ym,zm]=[xv,-zv,yv] و
ویژگی‌های vrworld (Clients و Figures و Nodes و
Viewpoints). موتور واقعی Simulink/Unreal نیست: صحنهٔ
شبیه‌سازی‌شدهٔ struct با هستهٔ تحلیلی است (تبدیل
مختصات جایگشتی، چرخش محور-زاویهٔ رودریگز و وارونش،
چرخش میان دو بردار، جهت دید از پیش‌فرض [0 0 -1]،
ترکیب تبدیل گرهٔ والد و فرزند، IndexedFaceSet و patch
با شاخص صفرمبنا و جداکنندهٔ ‎-1، حجم و مساحت مش با
قضیهٔ واگرایی، پاک‌سازی CAD با حذف رأس تکراری و وجه
تبهگن، سینماتیک مستقیم زنجیرهٔ صفحه‌ای ربات، ناحیهٔ
مرده و برش محورهای جوی‌استیک و SpaceMouse) و هیچ
جهان VRML/X3D و بیننده و دستگاه واقعی در کار نیست؛
این مرز در D1 تا D8 ثبت است و هیچ عددی ساخته نشد.
سیم‌کشی با glob خودکار ext_*.py در mr.py است؛ mr.py
دست نخورد و وابستگی تازه‌ای افزوده نشد.
"""

import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "Simulink3DAnimation"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def sc(x):
        return np.array([[x]])

    def struct(d):
        return StructArray(list(d), [[d]])

    def scalar(name, v, what="مقدار"):
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} عددی لازم است")
        if a.size != 1 or not np.isfinite(a.ravel()[0]):
            err(name, f"{what} اسکالر متناهی باشد")
        return float(a.ravel()[0])

    def vec(name, v, what="بردار"):
        try:
            a = np.asarray(as_array(v), dtype=float).ravel()
        except Exception:
            err(name, f"{what} عددی لازم است")
        if a.size == 0 or not np.all(np.isfinite(a)):
            err(name, f"{what} متناهی و ناتهی باشد")
        return a

    def mat(name, v, what="ماتریس"):
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} عددی لازم است")
        if a.ndim != 2 or a.size == 0 \
                or not np.all(np.isfinite(a)):
            err(name, f"{what} دوبعدی متناهی و ناتهی باشد")
        return a

    def text(name, v, what="متن", allow_empty=False):
        t = text_of(v)
        if t is None or (not t and not allow_empty):
            err(name, f"{what} متن لازم است")
        return t

    def pairs(name, a):
        if len(a) % 2:
            err(name, "جفت نام-مقدار لازم است")
        out = {}
        for i in range(0, len(a), 2):
            k = text_of(a[i])
            if k is None:
                err(name, "جفت نام-مقدار لازم است")
            out[k] = a[i + 1]
        return out

    def fields_of(name, v, types=None):
        if not (isinstance(v, StructArray) and v.size == 1
                and "Type" in v.fields):
            err(name, "شیء Simulink 3D Animation لازم است")
        d = v.data[0][0]
        if types and d["Type"] not in types:
            err(name, f"نوع {d['Type']} اینجا مجاز نیست")
        return d

    def num(d, k, default=0.0):
        if k not in d:
            return default
        return float(np.asarray(d[k], dtype=float).ravel()[0])

    def row(d, k):
        return np.asarray(d[k], dtype=float).ravel()

    def cell_list(v):
        if isinstance(v, CellArray):
            return [c for row_ in v.data for c in row_]
        return []

    # ---------- analytic rotation core ----------
    def axis_mat(name, r):
        r = vec(name, r, "چرخش محور-زاویه")
        if r.size != 4:
            err(name, "چرخش چهارعنصری [axis angle] باشد")
        axis, ang = r[:3], r[3]
        n = float(np.linalg.norm(axis))
        if n < 1e-14:
            if abs(ang) > 1e-12:
                err(name, "محور چرخش ناصفر باشد")
            return np.eye(3)
        axis = axis / n
        K = np.array([[0.0, -axis[2], axis[1]],
                      [axis[2], 0.0, -axis[0]],
                      [-axis[1], axis[0], 0.0]])
        return (np.eye(3) + math.sin(ang) * K
                + (1.0 - math.cos(ang)) * (K @ K))

    def mat_axis(name, m):
        m = mat(name, m, "ماتریس چرخش")
        if m.shape != (3, 3):
            err(name, "ماتریس چرخش 3x3 باشد")
        if np.max(np.abs(m @ m.T - np.eye(3))) > 1e-6 \
                or abs(np.linalg.det(m) - 1.0) > 1e-6:
            err(name, "ماتریس چرخش متعامد با دترمینان ۱ باشد")
        cosang = min(1.0, max(-1.0,
                              (float(np.trace(m)) - 1.0) / 2.0))
        ang = math.acos(cosang)
        if ang < 1e-12:
            return np.array([0.0, 0.0, 1.0, 0.0])
        if math.pi - ang < 1e-7:
            axis = np.sqrt(np.maximum(
                0.0, (np.diag(m) + 1.0) / 2.0))
            # signs from off-diagonal sums
            if m[0, 1] + m[1, 0] < 0:
                axis[1] = -axis[1]
            if m[0, 2] + m[2, 0] < 0:
                axis[2] = -axis[2]
            if m[1, 2] + m[2, 1] < 0 and axis[1] != 0:
                axis[2] = -axis[2] if axis[1] > 0 else axis[2]
            n = float(np.linalg.norm(axis))
            if n < 1e-14:
                err(name, "محور چرخش pi یافت نشد")
            return np.array([*(axis / n), ang])
        axis = np.array([m[2, 1] - m[1, 2],
                         m[0, 2] - m[2, 0],
                         m[1, 0] - m[0, 1]]) / (2.0 * math.sin(ang))
        return np.array([*axis, ang])

    def rot_between(name, a, b):
        a = vec(name, a, "بردار نخست")
        b = vec(name, b, "بردار دوم")
        if a.size != 3 or b.size != 3:
            err(name, "هر دو بردار سه‌عنصری باشند")
        na, nb = np.linalg.norm(a), np.linalg.norm(b)
        if na < 1e-14 or nb < 1e-14:
            err(name, "بردار ناصفر لازم است")
        a, b = a / na, b / nb
        cross = np.cross(a, b)
        s = float(np.linalg.norm(cross))
        c = float(np.dot(a, b))
        ang = math.atan2(s, c)
        if s < 1e-14:
            if c > 0:
                return np.array([0.0, 0.0, 1.0, 0.0])
            # opposite: deterministic orthogonal axis
            basis = np.eye(3)[int(np.argmin(np.abs(a)))]
            axis = np.cross(a, basis)
            axis = axis / np.linalg.norm(axis)
            return np.array([*axis, math.pi])
        return np.array([*(cross / s), ang])

    def coord_rows(name, v):
        a = mat(name, v, "مختصات")
        if a.shape[1] != 3:
            # a single 3-vector may arrive as a row
            flat = a.ravel()
            if flat.size == 3:
                a = flat.reshape(1, 3)
            else:
                err(name, "مختصات Nx3 باشد")
        return a

    # ---------- mesh core ----------
    def mesh_stats(name, verts, faces):
        verts = mat(name, verts, "Vertices")
        faces = mat(name, faces, "Faces")
        if verts.shape[1] != 3 or faces.shape[1] != 3:
            err(name, "Vertices و Faces هر دو Nx3 باشند")
        idx = np.rint(faces).astype(int)
        if np.max(np.abs(faces - idx)) > 1e-9 \
                or idx.min() < 1 or idx.max() > len(verts):
            err(name, "شاخص وجه در بازهٔ رأس‌ها باشد")
        v0 = verts[idx[:, 0] - 1]
        v1 = verts[idx[:, 1] - 1]
        v2 = verts[idx[:, 2] - 1]
        vol = abs(float(np.sum(
            np.einsum("ij,ij->i", v0, np.cross(v1, v2))))) / 6.0
        area = float(np.sum(np.linalg.norm(
            np.cross(v1 - v0, v2 - v0), axis=1))) / 2.0
        return verts, idx, vol, area

    def clean_mesh(name, verts, faces):
        verts, idx, _, _ = mesh_stats(name, verts, faces)
        # exact-duplicate vertex removal, first occurrence kept
        seen = {}
        remap = np.zeros(len(verts), dtype=int)
        kept = []
        for i, v in enumerate(verts):
            key = tuple(v)
            if key not in seen:
                seen[key] = len(kept)
                kept.append(v)
            remap[i] = seen[key]
        new_faces = remap[idx - 1]
        good = []
        removed_faces = 0
        kept_arr = np.array(kept)
        for f in new_faces:
            if len(set(f.tolist())) < 3:
                removed_faces += 1
                continue
            a, b, c = kept_arr[f[0]], kept_arr[f[1]], kept_arr[f[2]]
            if np.linalg.norm(np.cross(b - a, c - a)) < 1e-14:
                removed_faces += 1
                continue
            good.append(f)
        if not good:
            err(name, "پس از پاک‌سازی وجهی نمی‌ماند")
        good = np.array(good)
        used = sorted(set(good.ravel().tolist()))
        final_remap = {old: i for i, old in enumerate(used)}
        final_verts = kept_arr[used]
        final_faces = np.vectorize(final_remap.get)(good) + 1
        _, _, vol, area = mesh_stats(name, final_verts,
                                     final_faces)
        return (final_verts, final_faces.astype(float),
                len(verts) - len(final_verts), removed_faces,
                vol, area)

    # ---------- simulated scene ----------
    def world_dict(filename="", description=None, open_=0):
        return {"Type": "vrWorldSim", "FileName": filename,
                "Description": description
                if description is not None else filename,
                "Open": sc(float(open_)), "NumNodes": sc(0.0),
                "NodeNames": CellArray([[]]),
                "Clients": sc(0.0), "Figures": sc(0.0),
                "Volume": sc(0.0), "Area": sc(0.0),
                "NumVertices": sc(0.0), "NumFaces": sc(0.0),
                "BBoxMin": np.zeros((1, 3)),
                "BBoxMax": np.zeros((1, 3))}

    def as_world(name, v):
        if isinstance(v, StructArray):
            return dict(fields_of(name, v, ("vrWorldSim",)))
        return world_dict(text(name, v, "filename",
                                allow_empty=True))

    def node_world_pos(d):
        rp = axis_mat("vrnode", row(d, "ParentRotation"))
        local = row(d, "ParentScale") * row(d, "Translation")
        return rp @ local + row(d, "ParentTranslation")

    def node_world_rot(d):
        rp = axis_mat("vrnode", row(d, "ParentRotation"))
        rl = axis_mat("vrnode", row(d, "Rotation"))
        return mat_axis("vrnode", rp @ rl)

    # ---------- world / node / figure ----------
    def vrworld(it, a):
        if len(a) < 1:
            err("vrworld", "filename لازم است")
        d = world_dict(text("vrworld", a[0], "filename",
                            allow_empty=True))
        rest = list(a[1:])
        if rest and text_of(rest[0]) == "new":
            d["Open"] = sc(1.0)
            rest = rest[1:]
        for k, v in pairs("vrworld", rest).items():
            if k == "Description":
                d[k] = text("vrworld", v, k)
            elif k == "Open":
                d[k] = sc(1.0 if scalar("vrworld", v, k)
                          else 0.0)
            else:
                err("vrworld", f"ویژگی ناشناخته: {k}")
        return struct(d)

    def vrnode(it, a):
        if len(a) < 2:
            err("vrnode", "parent و name لازم است")
        name = text("vrnode", a[1], "name")
        rest = list(a[2:])
        node_type = "Transform"
        if rest and text_of(rest[0]) is not None:
            node_type = text("vrnode", rest[0], "NodeType")
            rest = rest[1:]
        parent = fields_of("vrnode", a[0],
                           ("vrWorldSim", "vrNodeSim"))
        if parent["Type"] == "vrWorldSim":
            p_trans = np.zeros(3)
            p_rot = np.array([0.0, 0.0, 1.0, 0.0])
            p_scale = np.ones(3)
            depth, world_file, parent_name = 1, \
                parent["FileName"], ""
        else:
            p_trans = node_world_pos(parent)
            p_rot = node_world_rot(parent)
            p_scale = row(parent, "ParentScale") \
                * row(parent, "Scale")
            depth = int(num(parent, "Depth")) + 1
            world_file = parent["World"]
            parent_name = parent["Name"]
        d = {"Type": "vrNodeSim", "Name": name,
             "NodeType": node_type, "World": world_file,
             "ParentName": parent_name,
             "Depth": sc(float(depth)),
             "Translation": np.zeros((1, 3)),
             "Rotation": np.array([[0.0, 0.0, 1.0, 0.0]]),
             "Scale": np.ones((1, 3)),
             "ParentTranslation": p_trans.reshape(1, 3),
             "ParentRotation": p_rot.reshape(1, 4),
             "ParentScale": p_scale.reshape(1, 3)}
        for k, v in pairs("vrnode", rest).items():
            if k in ("Translation", "Scale"):
                x = vec("vrnode", v, k)
                if x.size != 3:
                    err("vrnode", f"{k} سه‌عنصری باشد")
                if k == "Scale" and np.any(x == 0):
                    err("vrnode", "Scale ناصفر باشد")
                d[k] = x.reshape(1, 3)
            elif k == "Rotation":
                x = vec("vrnode", v, k)
                if x.size != 4:
                    err("vrnode", "Rotation چهارعنصری باشد")
                axis_mat("vrnode", x)
                d[k] = x.reshape(1, 4)
            else:
                err("vrnode", f"ویژگی ناشناخته: {k}")
        d["WorldPosition"] = node_world_pos(d).reshape(1, 3)
        return struct(d)

    def figure_dict(filename, num_nodes=0, viewer="internal",
                    open_=1):
        return {"Type": "vrFigureSim", "FileName": filename,
                "Viewer": viewer, "Open": sc(float(open_)),
                "Closed": sc(0.0),
                "NumNodes": sc(float(num_nodes)),
                "ViewpointPosition":
                    np.array([[0.0, 0.0, 10.0]]),
                "ViewpointOrientation":
                    np.array([[0.0, 0.0, 1.0, 0.0]]),
                "Position": np.array([[0.0, 0.0, 640.0, 480.0]])}

    def vrfigure(it, a):
        if len(a) < 1:
            err("vrfigure", "world لازم است")
        w = as_world("vrfigure", a[0])
        d = figure_dict(w["FileName"],
                        int(num(w, "NumNodes")))
        for k, v in pairs("vrfigure", list(a[1:])).items():
            if k == "Position":
                x = vec("vrfigure", v, k)
                if x.size != 4 or x[2] <= 0 or x[3] <= 0:
                    err("vrfigure",
                        "Position [x y w h] مثبت باشد")
                d[k] = x.reshape(1, 4)
            elif k == "Viewer":
                t = text("vrfigure", v, k)
                if t not in ("internal", "web"):
                    err("vrfigure", "Viewer internal/web باشد")
                d[k] = t
            else:
                err("vrfigure", f"ویژگی ناشناخته: {k}")
        return struct(d)

    def current_figure(name):
        def fn(it, a):
            if a:
                d = dict(fields_of(name, a[0],
                                   ("vrFigureSim",)))
                return struct(d)
            return struct(figure_dict("", 0, open_=0))
        return fn

    def vrclose(it, a):
        if not a:
            return struct({"Type": "vrFigureSim",
                           "FileName": "", "Viewer": "internal",
                           "Open": sc(0.0), "Closed": sc(1.0),
                           "NumNodes": sc(0.0)})
        d = dict(fields_of("vrclose", a[0],
                           ("vrWorldSim", "vrFigureSim")))
        d["Open"] = sc(0.0)
        d["Closed"] = sc(1.0)
        return struct(d)

    def vrclear(it, a):
        removed = 0
        if a:
            w = as_world("vrclear", a[0])
            removed = 0 if num(w, "Open") else 1
        return struct({"Type": "vrClear",
                       "Removed": sc(float(removed))})

    def who(name, detailed):
        def fn(it, a):
            d = {"Type": "vrWho", "NumWorlds": sc(0.0),
                 "FileName": "", "NumNodes": sc(0.0),
                 "Open": sc(0.0)}
            if a:
                w = as_world(name, a[0])
                d["NumWorlds"] = sc(1.0)
                d["FileName"] = w["FileName"]
                d["NumNodes"] = sc(num(w, "NumNodes"))
                d["Open"] = sc(num(w, "Open"))
            if detailed:
                d["Detailed"] = sc(1.0)
            return struct(d)
        return fn

    def vrdrawnow(it, a):
        d = {"Type": "vrDraw", "Drawn": sc(1.0),
             "NumNodes": sc(0.0),
             "WorldPosition": np.zeros((1, 3))}
        if a:
            src = fields_of("vrdrawnow", a[0],
                            ("vrWorldSim", "vrFigureSim",
                             "vrNodeSim"))
            if src["Type"] == "vrNodeSim":
                d["NumNodes"] = sc(1.0)
                d["WorldPosition"] = \
                    node_world_pos(src).reshape(1, 3)
            else:
                d["NumNodes"] = sc(num(src, "NumNodes"))
        return struct(d)

    def vrview(it, a):
        filename, viewer = "", "internal"
        for v in a:
            t = text("vrview", v, "filename/-internal/-web",
                     allow_empty=True)
            if t == "-internal":
                viewer = "internal"
            elif t == "-web":
                viewer = "web"
            elif t.startswith("-"):
                err("vrview", f"گزینهٔ ناشناخته: {t}")
            else:
                filename = t
        return struct(figure_dict(filename, 0, viewer))

    def vrplay(it, a):
        if len(a) < 1:
            err("vrplay", "filename لازم است")
        d = {"Type": "vrPlayer",
             "FileName": text("vrplay", a[0], "filename"),
             "Frames": sc(0.0), "FrameRate": sc(30.0),
             "Playing": sc(1.0)}
        for k, v in pairs("vrplay", list(a[1:])).items():
            if k in ("Frames", "FrameRate"):
                x = scalar("vrplay", v, k)
                if x <= 0:
                    err("vrplay", f"{k} مثبت باشد")
                d[k] = sc(x)
            else:
                err("vrplay", f"ویژگی ناشناخته: {k}")
        d["Duration"] = sc(num(d, "Frames")
                           / num(d, "FrameRate"))
        return struct(d)

    def vredit(it, a):
        filename = text("vredit", a[0], "filename") if a else ""
        return struct({"Type": "vrEditor",
                       "FileName": filename,
                       "Editor": "3D World Editor",
                       "Opened": sc(1.0)})

    BLOCKS = ("VR RigidBodyTree|VR Source|VR Sink|"
              "VR To Video|VR Tracer|VR Placeholder|"
              "VR Signal Expander|Joystick Input|"
              "Space Mouse Input|Cross Product|"
              "Normalize Vector|Rotation Between 2 Vectors|"
              "Rotation Matrix to VR Rotation|"
              "VR Rotation to Rotation Matrix|"
              "VR to MATLAB Coordinates|"
              "MATLAB to VR Coordinates|"
              "Viewpoint Direction to VR Orientation"
              ).split("|")

    def vrlib(it, a):
        if a:
            err("vrlib", "ورودی نمی‌گیرد")
        return struct({"Type": "vrLibrary", "Name": "vrlib",
                       "NumBlocks": sc(float(len(BLOCKS))),
                       "Blocks": CellArray([BLOCKS])})

    # ---------- preferences ----------
    def pref_dict():
        return {"Type": "vrPreferences",
                "DefaultViewer": "internal",
                "DefaultEditor": "internal"}

    def vrgetpref(it, a):
        d = pref_dict()
        rest = list(a)
        if rest and isinstance(rest[0], StructArray):
            d = dict(fields_of("vrgetpref", rest[0],
                               ("vrPreferences",)))
            rest = rest[1:]
        if rest:
            k = text("vrgetpref", rest[0], "preference")
            if k not in ("DefaultViewer", "DefaultEditor"):
                err("vrgetpref", f"ترجیح ناشناخته: {k}")
            return d[k]
        return struct(d)

    def vrsetpref(it, a):
        d = pref_dict()
        rest = list(a)
        if rest and isinstance(rest[0], StructArray):
            d = dict(fields_of("vrsetpref", rest[0],
                               ("vrPreferences",)))
            rest = rest[1:]
        if not rest:
            err("vrsetpref", "جفت نام-مقدار لازم است")
        for k, v in pairs("vrsetpref", rest).items():
            if k not in ("DefaultViewer", "DefaultEditor"):
                err("vrsetpref", f"ترجیح ناشناخته: {k}")
            t = text("vrsetpref", v, k)
            allowed = ("internal", "web", "factory") \
                if k == "DefaultViewer" else \
                ("internal", "text", "factory")
            if t not in allowed:
                err("vrsetpref", f"مقدار {k} نامعتبر: {t}")
            d[k] = "internal" if t == "factory" else t
        return struct(d)

    # ---------- import / cleanup / physmod ----------
    FORMATS = ("stl", "step", "stp", "iges", "igs", "wrl",
               "x3d", "x3dv", "fbx", "obj", "dae")

    def vrimport(it, a):
        if len(a) < 1:
            err("vrimport", "filename لازم است")
        filename = text("vrimport", a[0], "filename")
        fmt = filename.rsplit(".", 1)[-1].lower() \
            if "." in filename else ""
        if fmt not in FORMATS:
            err("vrimport", f"قالب پشتیبانی‌نشده: {filename}")
        d = world_dict(filename, open_=1)
        d["Format"] = fmt
        d["NumNodes"] = sc(1.0)
        opts = pairs("vrimport", list(a[1:]))
        for k in opts:
            if k not in ("Vertices", "Faces"):
                err("vrimport", f"ویژگی ناشناخته: {k}")
        if opts:
            if set(opts) != {"Vertices", "Faces"}:
                err("vrimport", "Vertices و Faces با هم باشند")
            verts, idx, vol, area = mesh_stats(
                "vrimport", opts["Vertices"], opts["Faces"])
            d["Volume"] = sc(vol)
            d["Area"] = sc(area)
            d["NumVertices"] = sc(float(len(verts)))
            d["NumFaces"] = sc(float(len(idx)))
            d["BBoxMin"] = verts.min(axis=0).reshape(1, 3)
            d["BBoxMax"] = verts.max(axis=0).reshape(1, 3)
        return struct(d)

    def vrcadcleanup(it, a):
        if len(a) == 1 and text_of(a[0]) is not None:
            return struct({"Type": "vrCadCleanup",
                           "FileName": text("vrcadcleanup",
                                            a[0], "filename"),
                           "Cleaned": sc(1.0),
                           "Vertices": np.zeros((0, 3)),
                           "Faces": np.zeros((0, 3)),
                           "NumRemovedVertices": sc(0.0),
                           "NumRemovedFaces": sc(0.0),
                           "Volume": sc(0.0), "Area": sc(0.0)})
        if len(a) != 2:
            err("vrcadcleanup", "filename یا Vertices و Faces")
        verts, faces, rv, rf, vol, area = clean_mesh(
            "vrcadcleanup", a[0], a[1])
        return struct({"Type": "vrCadCleanup", "FileName": "",
                       "Cleaned": sc(1.0),
                       "Vertices": verts, "Faces": faces,
                       "NumRemovedVertices": sc(float(rv)),
                       "NumRemovedFaces": sc(float(rf)),
                       "Volume": sc(vol), "Area": sc(area)})

    def vrphysmod(it, a):
        if len(a) < 2:
            err("vrphysmod", "virtualWorldFile و system لازم است")
        if isinstance(a[0], StructArray):
            filename = as_world("vrphysmod", a[0])["FileName"]
        else:
            filename = text("vrphysmod", a[0],
                            "virtualWorldFile")
        associated = 1
        if isinstance(a[1], CellArray):
            names = cell_list(a[1])
            system = ""
            associated = len(names)
        else:
            system = text("vrphysmod", a[1], "system")
            if len(a) > 2 and isinstance(a[2], CellArray):
                associated = len(cell_list(a[2]))
        return struct({"Type": "vrPhysMod",
                       "FileName": filename,
                       "System": system,
                       "Associated": sc(float(associated)),
                       "NumBodies": sc(float(associated))})

    # ---------- robot ----------
    def robot_fk(lengths, angles, base):
        pos = [np.array(base, dtype=float)]
        cum = 0.0
        for length, ang in zip(lengths, angles):
            cum += ang
            pos.append(pos[-1] + length * np.array(
                [math.cos(cum), math.sin(cum), 0.0]))
        return np.array(pos)

    def robot_dict(lengths, angles, base):
        joints = robot_fk(lengths, angles, base)
        return {"Type": "vrRobotSim", "Name": "Robot",
                "LinkLengths": np.asarray(lengths).reshape(1, -1),
                "JointAngles": np.asarray(angles).reshape(1, -1),
                "BaseTranslation":
                    np.asarray(base).reshape(1, 3),
                "NumLinks": sc(float(len(lengths))),
                "JointPositions": joints,
                "EndPosition": joints[-1].reshape(1, 3)}

    def vrinsertrobot(it, a):
        if len(a) < 2:
            err("vrinsertrobot", "parent و linkLengths لازم است")
        lengths = vec("vrinsertrobot", a[1], "linkLengths")
        if np.any(lengths <= 0):
            err("vrinsertrobot", "طول لینک مثبت باشد")
        angles = np.zeros(len(lengths))
        base = np.zeros(3)
        for k, v in pairs("vrinsertrobot",
                          list(a[2:])).items():
            if k == "JointAngles":
                angles = vec("vrinsertrobot", v, k)
                if angles.size != lengths.size:
                    err("vrinsertrobot",
                        "JointAngles هم‌اندازهٔ لینک‌ها باشد")
            elif k == "BaseTranslation":
                base = vec("vrinsertrobot", v, k)
                if base.size != 3:
                    err("vrinsertrobot",
                        "BaseTranslation سه‌عنصری باشد")
            else:
                err("vrinsertrobot", f"ویژگی ناشناخته: {k}")
        robot = robot_dict(lengths, angles, base)
        if isinstance(a[0], StructArray) \
                and fields_of("vrinsertrobot", a[0])["Type"] \
                == "vrWorldSim":
            world = dict(fields_of("vrinsertrobot", a[0]))
            world["NumNodes"] = sc(num(world, "NumNodes") + 1)
        elif isinstance(a[0], StructArray):
            node = fields_of("vrinsertrobot", a[0],
                             ("vrNodeSim",))
            world = world_dict(node["World"], open_=1)
            world["NumNodes"] = sc(1.0)
        else:
            world = world_dict(text("vrinsertrobot", a[0],
                                    "parent"), open_=1)
            world["NumNodes"] = sc(1.0)
        joints = robot["JointPositions"]
        cum = np.cumsum(angles)
        rotations = np.column_stack(
            [np.zeros(len(cum)), np.zeros(len(cum)),
             np.ones(len(cum)), cum])
        tforms = {"Type": "vrTransforms",
                  "NumTransforms": sc(float(len(lengths))),
                  "Translations": joints[1:],
                  "Rotations": rotations}
        return multi_out(it, [struct(robot), struct(world),
                              struct(tforms)])

    def vrupdaterobot(it, a):
        if len(a) < 2:
            err("vrupdaterobot", "robot و config لازم است")
        robot = fields_of("vrupdaterobot", a[0],
                          ("vrRobotSim",))
        config = a[-1]
        angles = vec("vrupdaterobot", config, "config")
        lengths = row(robot, "LinkLengths")
        if angles.size != lengths.size:
            err("vrupdaterobot",
                "config هم‌اندازهٔ لینک‌ها باشد")
        return struct(robot_dict(
            lengths, angles, row(robot, "BaseTranslation")))

    # ---------- input devices ----------
    def process_axes(name, axes, deadzone):
        if not 0.0 <= deadzone < 1.0:
            err(name, "Deadzone در [0,1) باشد")
        x = np.clip(axes, -1.0, 1.0)
        mag = np.maximum(0.0, np.abs(x) - deadzone) \
            / (1.0 - deadzone)
        return np.sign(x) * mag

    def device(name, a, default_axes, kind):
        rest = list(a)
        dev_id = 1.0
        if rest and text_of(rest[0]) is None \
                and not isinstance(rest[0], StructArray):
            try:
                dev_id = scalar(name, rest[0], "id")
                rest = rest[1:]
            except Exception:
                pass
        if dev_id < 1 or dev_id != int(dev_id):
            err(name, "id عدد صحیح مثبت باشد")
        axes = np.zeros(default_axes)
        buttons = np.zeros(8 if kind == "joystick" else 2)
        deadzone, sensitivity = 0.0, 1.0
        for k, v in pairs(name, rest).items():
            if k == "Axes":
                axes = vec(name, v, k)
            elif k == "Buttons":
                buttons = (vec(name, v, k) > 0).astype(float)
            elif k == "Deadzone":
                deadzone = scalar(name, v, k)
            elif k == "Sensitivity":
                sensitivity = scalar(name, v, k)
                if sensitivity <= 0:
                    err(name, "Sensitivity مثبت باشد")
            else:
                err(name, f"ویژگی ناشناخته: {k}")
        if kind == "spacemouse" and axes.size != 6:
            err(name, "Axes شش‌عنصری باشد")
        processed = process_axes(name, axes, deadzone) \
            * sensitivity
        d = {"Type": "vrJoystickSim" if kind == "joystick"
             else "vrSpaceMouseSim",
             "ID": sc(dev_id),
             "Axes": processed.reshape(1, -1),
             "Buttons": buttons.reshape(1, -1),
             "NumAxes": sc(float(axes.size)),
             "NumButtons": sc(float(buttons.size)),
             "Magnitude": sc(float(np.linalg.norm(processed)))}
        if kind == "spacemouse":
            d["Translation"] = processed[:3].reshape(1, 3)
            d["RotationAxes"] = processed[3:].reshape(1, 3)
        return struct(d)

    # ---------- coordinate / rotation functions ----------
    def vrcoordvr2m(it, a):
        if len(a) != 1:
            err("vrcoordvr2m", "یک ورودی لازم است")
        v = coord_rows("vrcoordvr2m", a[0])
        return np.column_stack([v[:, 0], -v[:, 2], v[:, 1]])

    def vrcoordm2vr(it, a):
        if len(a) != 1:
            err("vrcoordm2vr", "یک ورودی لازم است")
        v = coord_rows("vrcoordm2vr", a[0])
        return np.column_stack([v[:, 0], v[:, 2], -v[:, 1]])

    def vrrotvec2mat(it, a):
        if len(a) not in (1, 2):
            err("vrrotvec2mat", "r و options اختیاری")
        return axis_mat("vrrotvec2mat", a[0])

    def vrrotmat2vec(it, a):
        if len(a) not in (1, 2):
            err("vrrotmat2vec", "m و options اختیاری")
        return mat_axis("vrrotmat2vec", a[0]).reshape(1, 4)

    def vrrotvec(it, a):
        if len(a) != 2:
            err("vrrotvec", "دو بردار لازم است")
        return rot_between("vrrotvec", a[0], a[1]).reshape(1, 4)

    def vrdir2ori(it, a):
        if len(a) != 1:
            err("vrdir2ori", "direction لازم است")
        return rot_between("vrdir2ori", [0.0, 0.0, -1.0],
                           a[0]).reshape(1, 4)

    def vrori2dir(it, a):
        if len(a) != 1:
            err("vrori2dir", "orientation لازم است")
        d = axis_mat("vrori2dir", a[0]) @ np.array(
            [0.0, 0.0, -1.0])
        return d.reshape(1, 3)

    # ---------- IndexedFaceSet <-> patch ----------
    def vrifs2patch(it, a):
        if len(a) == 1 and isinstance(a[0], StructArray):
            src = fields_of("vrifs2patch", a[0],
                            ("vrIndexedFaceSet",))
            coord_index = row(src, "CoordIndex")
            coord = np.asarray(src["Coord"], dtype=float)
        elif len(a) == 2:
            coord_index = vec("vrifs2patch", a[0],
                              "coordIndex")
            coord = mat("vrifs2patch", a[1], "coord")
        else:
            err("vrifs2patch", "coordIndex و coord لازم است")
        if coord.shape[1] != 3:
            err("vrifs2patch", "coord Nx3 باشد")
        idx = np.rint(coord_index).astype(int)
        if np.max(np.abs(coord_index - idx)) > 1e-9:
            err("vrifs2patch", "coordIndex صحیح باشد")
        faces, current = [], []
        for i in idx:
            if i == -1:
                if current:
                    faces.append(current)
                    current = []
            elif 0 <= i < len(coord):
                current.append(i + 1)
            else:
                err("vrifs2patch",
                    "شاخص coordIndex بیرون از coord است")
        if current:
            faces.append(current)
        if not faces or any(len(f) < 3 for f in faces):
            err("vrifs2patch", "هر وجه دست‌کم سه رأس داشته باشد")
        width = max(len(f) for f in faces)
        face_mat = np.full((len(faces), width), np.nan)
        for i, f in enumerate(faces):
            face_mat[i, :len(f)] = f
        return struct({"Type": "vrPatch", "Faces": face_mat,
                       "Vertices": coord,
                       "NumFaces": sc(float(len(faces))),
                       "NumVertices": sc(float(len(coord)))})

    def vrpatch2ifs(it, a):
        if len(a) == 1 and isinstance(a[0], StructArray):
            src = fields_of("vrpatch2ifs", a[0], ("vrPatch",))
            faces = np.asarray(src["Faces"], dtype=float)
            verts = np.asarray(src["Vertices"], dtype=float)
        elif len(a) == 2:
            faces = mat("vrpatch2ifs", a[0], "Faces")
            verts = mat("vrpatch2ifs", a[1], "Vertices")
        else:
            err("vrpatch2ifs", "Faces و Vertices لازم است")
        if verts.shape[1] != 3:
            err("vrpatch2ifs", "Vertices Nx3 باشد")
        coord_index = []
        for f in faces:
            row_idx = [int(round(x)) - 1 for x in f
                       if np.isfinite(x)]
            if len(row_idx) < 3 or min(row_idx) < 0 \
                    or max(row_idx) >= len(verts):
                err("vrpatch2ifs", "وجه نامعتبر است")
            coord_index.extend(row_idx + [-1])
        return struct({"Type": "vrIndexedFaceSet",
                       "CoordIndex":
                           np.array(coord_index,
                                    dtype=float).reshape(1, -1),
                       "Coord": verts,
                       "NumFaces": sc(float(len(faces))),
                       "NumVertices": sc(float(len(verts)))})

    DESC = {}
    EX = {}

    def reg(name, fn, desc, ex, arity=(-1, 1)):
        DESC[name] = desc
        EX[name] = ex
        return fn, arity

    FNS = {}
    FNS["vredit"] = reg(
        "vredit", vredit,
        "ویرایشگر جهان شبیه‌سازی‌شده؛ ویرایشگر واقعی باز نمی‌شود.",
        "e=vredit('scene.wrl'); s=e.Opened;", (-1, 1))
    FNS["vrgetpref"] = reg(
        "vrgetpref", vrgetpref,
        "ترجیح‌های بیننده و ویرایشگر شبیه‌سازی‌شده.",
        "p=vrgetpref(); s=strcmp(p.DefaultViewer,'internal');",
        (-1, 1))
    FNS["vrsetpref"] = reg(
        "vrsetpref", vrsetpref,
        "تنظیم ترجیح؛ ساختار تازه برمی‌گردد و ماندگار نیست.",
        "p=vrsetpref('DefaultViewer','web');"
        " s=strcmp(p.DefaultViewer,'web');", (-1, 1))
    FNS["vrcadcleanup"] = reg(
        "vrcadcleanup", vrcadcleanup,
        "پاک‌سازی مش: رأس تکراری و وجه تبهگن حذف می‌شود.",
        "c=vrcadcleanup([0 0 0;1 0 0;0 1 0;0 0 1;0 0 0],"
        "[1 2 3;1 3 4;1 4 2;2 4 3]); s=c.NumRemovedVertices;",
        (-1, 1))
    FNS["vrimport"] = reg(
        "vrimport", vrimport,
        "درون‌ریزی مدل شبیه‌سازی‌شده با حجم و مساحت مش.",
        "w=vrimport('part.stl','Vertices',"
        "[0 0 0;1 0 0;0 1 0;0 0 1],'Faces',"
        "[1 3 2;1 2 4;1 4 3;2 3 4]); s=w.Volume;", (-1, 1))
    FNS["vrphysmod"] = reg(
        "vrphysmod", vrphysmod,
        "پیوند جهان مجازی و سامانهٔ مکانیکی شبیه‌سازی‌شده.",
        "p=vrphysmod('my world.wrl','my model');"
        " s=p.Associated;", (-1, 1))
    FNS["vrinsertrobot"] = reg(
        "vrinsertrobot", vrinsertrobot,
        "[node,world,tforms] زنجیرهٔ صفحه‌ای ربات در صحنه.",
        "[node,w,tf]=vrinsertrobot(vrworld('scene.wrl','new'),"
        "[1 1]); s=node.EndPosition(1);", (-1, 3))
    FNS["vrupdaterobot"] = reg(
        "vrupdaterobot", vrupdaterobot,
        "به‌روزرسانی حالت ربات؛ ساختار تازه برمی‌گردد.",
        "node=vrinsertrobot(vrworld('scene.wrl','new'),[1 1]);"
        " node=vrupdaterobot(node,[0 pi/2]);"
        " s=node.EndPosition(2);", (-1, 1))
    FNS["vrlib"] = reg(
        "vrlib", vrlib,
        "کتابخانهٔ بلوک‌های مستند Simulink 3D Animation.",
        "lib=vrlib(); s=lib.NumBlocks;", (0, 1))
    FNS["vrjoystick"] = reg(
        "vrjoystick", lambda it, a: device(
            "vrjoystick", a, 4, "joystick"),
        "جوی‌استیک شبیه‌سازی‌شده با برش و ناحیهٔ مرده.",
        "j=vrjoystick(1,'Axes',[2 0.5 0 0]); s=j.Axes(1);",
        (-1, 1))
    FNS["vrspacemouse"] = reg(
        "vrspacemouse", lambda it, a: device(
            "vrspacemouse", a, 6, "spacemouse"),
        "SpaceMouse شبیه‌سازی‌شدهٔ شش‌محوره.",
        "m=vrspacemouse(1,'Axes',[1 0 0 0 0.5 0]);"
        " s=m.Translation(1);", (-1, 1))
    FNS["vrcoordm2vr"] = reg(
        "vrcoordm2vr", vrcoordm2vr,
        "مختصات MATLAB به VR: [x z -y].",
        "v=vrcoordm2vr([1 2 3]); s=v(2);", (1, 1))
    FNS["vrcoordvr2m"] = reg(
        "vrcoordvr2m", vrcoordvr2m,
        "مختصات VR به MATLAB: [x -z y].",
        "m=vrcoordvr2m([1 2 3]); s=m(3);", (1, 1))
    FNS["vrrotmat2vec"] = reg(
        "vrrotmat2vec", vrrotmat2vec,
        "ماتریس چرخش به محور-زاویهٔ چهارعنصری.",
        "r=vrrotmat2vec([0 -1 0;1 0 0;0 0 1]); s=r(4);",
        (-1, 1))
    FNS["vrrotvec2mat"] = reg(
        "vrrotvec2mat", vrrotvec2mat,
        "محور-زاویهٔ چهارعنصری به ماتریس چرخش رودریگز.",
        "m=vrrotvec2mat([0 0 1 pi/2]); s=m(2,1);", (-1, 1))
    FNS["vrworld"] = reg(
        "vrworld", vrworld,
        "جهان مجازی شبیه‌سازی‌شدهٔ struct.",
        "w=vrworld('scene.wrl','new'); s=w.Open;", (-1, 1))
    FNS["vrdrawnow"] = reg(
        "vrdrawnow", vrdrawnow,
        "ترسیم صحنهٔ شبیه‌سازی‌شده و موقعیت جهانی گره.",
        "w=vrworld('scene.wrl','new');"
        " n=vrnode(w,'Arm','Transform','Translation',[1 2 3]);"
        " d=vrdrawnow(n); s=d.WorldPosition(2);", (-1, 1))
    FNS["vrnode"] = reg(
        "vrnode", vrnode,
        "گرهٔ صحنه با تبدیل والد و فرزند.",
        "w=vrworld('scene.wrl','new');"
        " n=vrnode(w,'Arm','Transform','Translation',[1 0 0]);"
        " s=n.WorldPosition(1);", (-1, 1))
    FNS["vrclear"] = reg(
        "vrclear", vrclear,
        "حذف جهان بستهٔ شبیه‌سازی‌شده از حافظه.",
        "w=vrworld('scene.wrl'); c=vrclear(w); s=c.Removed;",
        (-1, 1))
    FNS["vrwho"] = reg(
        "vrwho", who("vrwho", False),
        "فهرست جهان‌های شبیه‌سازی‌شده.",
        "w=vrworld('scene.wrl','new'); q=vrwho(w);"
        " s=q.NumWorlds;", (-1, 1))
    FNS["vrwhos"] = reg(
        "vrwhos", who("vrwhos", True),
        "فهرست تفصیلی جهان‌های شبیه‌سازی‌شده.",
        "w=vrworld('scene.wrl','new'); q=vrwhos(w);"
        " s=q.Detailed;", (-1, 1))
    FNS["vrfigure"] = reg(
        "vrfigure", vrfigure,
        "بینندهٔ جهان شبیه‌سازی‌شده؛ پنجره‌ای باز نمی‌شود.",
        "f=vrfigure(vrworld('scene.wrl','new'));"
        " s=f.ViewpointPosition(3);", (-1, 1))
    FNS["vrgcf"] = reg(
        "vrgcf", current_figure("vrgcf"),
        "شکل VR کنونی شبیه‌سازی‌شده.",
        "f=vrfigure(vrworld('scene.wrl','new'));"
        " g=vrgcf(f); s=g.Open;", (-1, 1))
    FNS["vrgcbf"] = reg(
        "vrgcbf", current_figure("vrgcbf"),
        "شکل VR فراخوان شبیه‌سازی‌شده.",
        "f=vrfigure(vrworld('scene.wrl','new'));"
        " g=vrgcbf(f); s=g.Open;", (-1, 1))
    FNS["vrclose"] = reg(
        "vrclose", vrclose,
        "بستن جهان یا شکل شبیه‌سازی‌شده؛ ساختار تازه برمی‌گردد.",
        "w=vrclose(vrworld('scene.wrl','new')); s=w.Closed;",
        (-1, 1))
    FNS["vrdir2ori"] = reg(
        "vrdir2ori", vrdir2ori,
        "جهت دید به جهت‌گیری محور-زاویه از پیش‌فرض [0 0 -1].",
        "o=vrdir2ori([0 0 -1]); s=o(4);", (1, 1))
    FNS["vrori2dir"] = reg(
        "vrori2dir", vrori2dir,
        "جهت‌گیری محور-زاویه به جهت دید.",
        "d=vrori2dir([0 0 1 0]); s=d(3);", (1, 1))
    FNS["vrrotvec"] = reg(
        "vrrotvec", vrrotvec,
        "چرخش محور-زاویه میان دو بردار.",
        "r=vrrotvec([1 0 0],[0 1 0]); s=r(4);", (2, 1))
    FNS["vrifs2patch"] = reg(
        "vrifs2patch", vrifs2patch,
        "IndexedFaceSet صفرمبنا به patch یک‌مبنا.",
        "p=vrifs2patch([0 1 2 -1],[0 0 0;1 0 0;0 1 0]);"
        " s=p.Faces(3);", (-1, 1))
    FNS["vrpatch2ifs"] = reg(
        "vrpatch2ifs", vrpatch2ifs,
        "patch یک‌مبنا به IndexedFaceSet صفرمبنا با ‎-1.",
        "f=vrpatch2ifs([1 2 3],[0 0 0;1 0 0;0 1 0]);"
        " s=f.CoordIndex(4);", (-1, 1))
    FNS["vrplay"] = reg(
        "vrplay", vrplay,
        "پخش‌کنندهٔ پویانمایی شبیه‌سازی‌شده با مدت قاب‌ها.",
        "p=vrplay('anim.wrl','Frames',90,'FrameRate',30);"
        " s=p.Duration;", (-1, 1))
    FNS["vrview"] = reg(
        "vrview", vrview,
        "نمایش جهان شبیه‌سازی‌شده در بینندهٔ داخلی یا وب.",
        "f=vrview('scene.wrl','-web');"
        " s=strcmp(f.Viewer,'web');", (-1, 1))

    out = {}
    for nm, (fn, arity) in FNS.items():
        help_text = f"{nm}\n{DESC[nm]}\nمثال: {EX[nm]}"
        out[nm] = (fn, help_text, arity, cat)
    return out
