# -*- coding: utf-8 -*-
"""گام ۷۶۱ — سازگاری Simulink 3D Animation (لاین ۱):
نقص‌های D1 تا D8 گام ۷۵۸ (fuzz758-fa.md). ثبت با glob
خودکار ext_compat* پس از ext_fuzz758 و ext_compat757؛
mr.py دست نخورد و وابستگی تازه‌ای افزوده نشد. اشیای
صحنهٔ شبیه‌سازی‌شدهٔ گام ۷۵۸ در رجیستری کناری این فایل
با IDهای بالای ۷۶۱۰۰۰۰۰۰ نگه داشته می‌شوند تا class و
هندل و نحو متدی و انتساب ویژگی و رجیستری جهان‌ها و
ترجیح ماندگار عدد واقعی داشته باشند؛ هستهٔ عددی مش و
ربات و دستگاه و تبدیل‌ها به پیاده‌سازی گام ۷۵۸ واگذار
می‌شود تا سبد فازینگ آن نشکند.
۷ نام تازهٔ مستند رسمی MathWorks (غیبت هر ۷ پیش از
ساخت در برابر mr.BUILTINS با جمع کل ۶۱۰۲ راستی‌آزمایی
شد و جمع با لاین‌های موازی در حرکت است): vrinstall و
fields و capture و open و reload و edit و sync.
overrideها ۴۴ تاست: ۲۶ نام گام ۷۵۸ (vredit و vrgetpref
و vrsetpref و vrcadcleanup و vrimport و vrphysmod و
vrinsertrobot و vrupdaterobot و vrjoystick و
vrspacemouse و vrrotmat2vec و vrrotvec2mat و vrworld و
vrdrawnow و vrnode و vrclear و vrwho و vrwhos و
vrfigure و vrgcf و vrgcbf و vrclose و vrifs2patch و
vrpatch2ifs و vrplay و vrview؛ شش نام vrlib و
vrcoordm2vr و vrcoordvr2m و vrdir2ori و vrori2dir و
vrrotvec دست‌نخورده ماندند)، ۱۲ نام عمومی class و isa
و isobject و properties و methods و get و set و
isvalid و eq و ne و delete و copyobj، و getfield و
setfield و nodes و close و view و interpolate با
واگذاری به رفتار پیشین برای ورودی غیر-VR.
قراردادها از صفحه‌های رسمی MathWorks خوانده شد:
ویژگی‌های vrworld در vrworld/get (Clients و
ClientUpdates و Canvases و Description و Figures و
FileName و Nodes و Open و Record3D و
Record3DFileName و Recording و RecordMode و
RecordInterval و RemoteView و Rendering و Time و
TimeSource و View و Viewpoints، با خواندنی/نوشتنی
بودن هر یک و بی‌حساسیت به حروف)، open(vrworld) با
شمارش باز و بستهٔ متناظر، getfield(vrnode,'field') و
translation_abs و rotation_abs گرهٔ Transform،
interpolate(Node,FieldName,NewValue,Shape,Duration,
FPS)، ویژگی‌های vrfigure (Antialiasing و CameraBound
و CameraDirection و CameraPosition و CaptureFileFormat
و CaptureFileName و ExaminePivotPoint و Record2D و
Rendering و Viewpoint و Wireframe و World)،
[node,W,tforms]=vrinsertrobot(parent,RBT) با node از
نوع vrnode و tforms سلولی و vrupdaterobot(RBT,tforms,
config) بی‌خروجی و درجا، و فهرست روش‌های vrworld و
vrnode و vrfigure (capture و close و delete و edit و
fields و get و getfield و isvalid و nodes و open و
reload و save و set و setfield و sync و view).
D1 نیمه‌بسته: class جهان vrworld و گره vrnode و شکل
vrfigure می‌دهد و ویژگی‌های مستند جهان و get و set و
properties و methods و isa و isobject و eq و ne و
isvalid و copyobj مستقل و delete و open و close با
شمارش و reload و edit و view و nodes برقرار است؛ فایل
VRML/X3D واقعی بارگذاری نمی‌شود و صحنه ثابت
شبیه‌سازی‌شده است و Open عددی گام ۷۵۸ ماند (مستند
'on'/'off' است) و هر دو سنجاق دارند.
D2 نیمه‌بسته: vrnode(world,name) گرهٔ موجود را از
رجیستری جهان می‌خواند و نوشتن Translation و Rotation
و Scale و translation و rotation و scale درجا در
جهان دیده می‌شود و موقعیت جهانی فرزند با حرکت والد
به‌روز می‌شود و fields و getfield و setfield و sync و
interpolate هست؛ خواندن مستقیم alias پیش از هر
فراخوانی کهنه می‌ماند و سنجاق دارد.
D3 نیمه‌بسته: vrfigure و vrview شیء vrfigure می‌دهند
و vrgcf و vrgcbf شکل کنونی رجیستری را می‌دهند و
capture تصویر RGB تحلیلی از موقعیت گره‌ها می‌سازد و
close و vrclose درجا می‌بندند؛ پنجره و بیننده و
پخش‌کننده و ویرایشگر واقعی باز نمی‌شود و سنجاق دارد.
D4 نیمه‌بسته: vrsetpref ترجیح را در رجیستری ماندگار
می‌نشاند و vrgetpref بی‌ورودی همان را می‌دهد و
'factory' به پیش‌فرض برمی‌گرداند و vrwho و vrwhos
رجیستری جهان‌ها را می‌شمارند و vrclear جهان‌های بسته
را از رجیستری برمی‌دارد؛ ماندگاری میان نشست‌ها نیست.
D5 نیمه‌بسته: vrupdaterobot حالت ربات را درجا روی
گره و tforms عوض می‌کند و فراخوانی بی‌تخصیص اثر دارد
و vrclose و vrsetpref نیز درجا اثر می‌گذارند؛ ربات
rigidBodyTree واقعی نیست و زنجیرهٔ صفحه‌ای حول محور
z است و طول لینک‌های RBT یک فرض شده و سنجاق دارد.
D6 نیمه‌بسته: vrifs2patch گرهٔ IndexedFaceSet با
coordIndex و coord و vrimport گرهٔ مش واردشده را
می‌گیرد و vrpatch2ifs نام‌های faces و vertices را هم
می‌پذیرد؛ فایل CAD واقعی خوانده نمی‌شود و گرهٔ خالی
هندسه ندارد و سنجاق دارد.
D7 نیمه‌بسته: vrjoystick و vrspacemouse میدان‌های
POV و Connected صادقانه (‎-1 و ۰، بی‌سخت‌افزار) دارند
و پردازش محور گام ۷۵۸ ماند؛ دستگاه واقعی خوانده
نمی‌شود و شمار محور پیش‌فرض چهار است و سنجاق دارد.
D8 نیمه‌بسته: vrinstall مستند هست و وضعیت نصب
شبیه‌سازی‌شده می‌دهد؛ sim3d.* و vr.canvas و
vr.utils.stereo3d و بلوک‌های VR Sink و VR Source و
هم‌شبیه‌سازی Unreal نیست و سنجاق دارد.
حدس‌های برچسب‌خورده در docstring فایل‌اند: یکتایی
جهان هم‌نام فایل، فهرست properties و methods هر
کلاس، پیش‌فرض‌های ویژگی vrfigure، تصویر capture و
فرافکنی آن، پیش‌فرض‌های interpolate و شکل smooth،
معنای sync، طول یک لینک‌های RBT، میدان‌های tforms
افزون بر سلول تبدیل‌ها، POV و Connected دستگاه،
وضعیت vrinstall، و خطای open و edit روی نام فایل
(در متلب ویرایشگر باز می‌شود). هیچ معنای ساختگی
تمام‌بسته اعلام نشد.
"""
import copy
import math

CLASS_OF = {"vrworld": "vrworld", "vrnode": "vrnode",
            "vrfigure": "vrfigure"}
PROPS = {
    "vrworld": ["Clients", "ClientUpdates", "Canvases",
                "Description", "Figures", "FileName",
                "Nodes", "Open", "Record3D",
                "Record3DFileName", "Recording",
                "RecordMode", "RecordInterval",
                "RemoteView", "Rendering", "Time",
                "TimeSource", "View", "Viewpoints",
                "NumNodes", "NodeNames", "Volume", "Area",
                "NumVertices", "NumFaces", "BBoxMin",
                "BBoxMax", "Format", "Simulated"],
    "vrnode": ["Name", "NodeType", "World", "ParentName",
               "Depth", "Translation", "Rotation",
               "Scale", "WorldPosition", "WorldRotation",
               "WorldScale", "translation", "rotation",
               "scale", "translation_abs",
               "rotation_abs", "center", "children",
               "coord", "coordIndex", "LinkLengths",
               "JointAngles", "BaseTranslation",
               "NumLinks", "JointPositions",
               "EndPosition", "Simulated"],
    "vrfigure": ["FileName", "Viewer", "Open", "Closed",
                 "NumNodes", "ViewpointPosition",
                 "ViewpointOrientation", "Position",
                 "CameraPosition", "CameraDirection",
                 "Viewpoint", "World", "Antialiasing",
                 "CameraBound", "CaptureFileFormat",
                 "CaptureFileName", "ExaminePivotPoint",
                 "Record2D", "Rendering", "Wireframe",
                 "Simulated"],
}
METHODS = {
    "vrworld": ("open", "close", "reload", "edit",
                "view", "nodes", "vrfigure", "vrnode",
                "vredit", "vrview", "vrdrawnow", "vrwho",
                "vrwhos", "vrclear", "vrclose",
                "vrinsertrobot", "get", "set", "delete",
                "isvalid", "properties", "methods",
                "class", "isa", "isobject", "copyobj",
                "eq", "ne"),
    "vrnode": ("fields", "getfield", "setfield", "sync",
               "interpolate", "vrnode", "vrifs2patch",
               "get", "set", "delete", "isvalid",
               "properties", "methods", "class", "isa",
               "isobject", "copyobj", "eq", "ne"),
    "vrfigure": ("capture", "close", "vrclose", "vrgcf",
                 "vrgcbf", "get", "set", "delete",
                 "isvalid", "properties", "methods",
                 "class", "isa", "isobject", "copyobj",
                 "eq", "ne"),
}
ONOFF = {"ClientUpdates", "Record3D", "Recording",
         "RemoteView", "Rendering", "View",
         "Antialiasing", "CameraBound", "Record2D",
         "Wireframe"}
WRITABLE = {
    "vrworld": {"ClientUpdates", "Description",
                "Record3D", "Record3DFileName",
                "Recording", "RecordMode",
                "RecordInterval", "RemoteView",
                "Rendering", "Time", "TimeSource",
                "View", "Open"},
    "vrnode": {"Translation", "Rotation", "Scale",
               "translation", "rotation", "scale",
               "center", "coord", "coordIndex",
               "children", "JointAngles",
               "BaseTranslation", "LinkLengths"},
    "vrfigure": {"Position", "Viewer",
                 "ViewpointPosition",
                 "ViewpointOrientation",
                 "CameraPosition", "CameraDirection",
                 "Viewpoint", "Antialiasing",
                 "CameraBound", "CaptureFileFormat",
                 "CaptureFileName", "ExaminePivotPoint",
                 "Record2D", "Rendering", "Wireframe",
                 "Open", "Closed"},
}
NODE_FIELDS = {
    "Transform": ["translation", "rotation", "scale",
                  "center", "children", "translation_abs",
                  "rotation_abs"],
    "IndexedFaceSet": ["coord", "coordIndex", "color",
                       "normal", "solid", "ccw",
                       "creaseAngle"],
    "Coordinate": ["point"],
    "Viewpoint": ["position", "orientation",
                  "fieldOfView", "description"],
    "Shape": ["appearance", "geometry"],
    "Group": ["children"],
}


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "Simulink3DAnimation"
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    ORIG_CAT = {}
    for _t, _n in _mr._HELP_CATEGORIES:
        for _x in _n:
            ORIG_CAT.setdefault(_x, _t)
    PREV_ASSIGN = getattr(
        _mr, "_HANDLE_STRUCT_ASSIGN_HOOK", None)
    PREV_BINOP = getattr(_mr, "_SYS_BINOP_HOOK", None)

    S = {"objs": {}, "worlds": [], "figures": [],
         "current_figure": None,
         "prefs": {"DefaultViewer": "internal",
                   "DefaultEditor": "internal"},
         "installed": 0, "next": 761000001}

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def sc(x):
        return np.array([[float(x)]])

    def lg(x):
        return np.array([[bool(x)]])

    def empty():
        return np.empty((0, 0))

    def struct(d):
        return StructArray(list(d), [[d]])

    def is_struct(v):
        return isinstance(v, StructArray) and v.size == 1

    def fields(v):
        return v.data[0][0] if is_struct(v) else {}

    def num(d, k, default=0.0):
        if k not in d:
            return float(default)
        return float(np.asarray(d[k], dtype=float)
                     .ravel()[0])

    def row(d, k):
        return np.asarray(d[k], dtype=float).ravel()

    def cell_list(v):
        if isinstance(v, CellArray):
            return [c for r in v.data for c in r]
        return []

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

    def text_arg(name, v, what="متن", allow_empty=False):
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

    # ---------- rotation core (independent of 758) ----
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
        m = np.asarray(m, dtype=float)
        cosang = min(1.0, max(-1.0,
                              (float(np.trace(m)) - 1.0)
                              / 2.0))
        ang = math.acos(cosang)
        if ang < 1e-12:
            return np.array([0.0, 0.0, 1.0, 0.0])
        if math.pi - ang < 1e-7:
            axis = np.sqrt(np.maximum(
                0.0, (np.diag(m) + 1.0) / 2.0))
            if m[0, 1] + m[1, 0] < 0:
                axis[1] = -axis[1]
            if m[0, 2] + m[2, 0] < 0:
                axis[2] = -axis[2]
            n = float(np.linalg.norm(axis))
            if n < 1e-14:
                err(name, "محور چرخش pi یافت نشد")
            return np.array([*(axis / n), ang])
        axis = np.array([m[2, 1] - m[1, 2],
                         m[0, 2] - m[2, 0],
                         m[1, 0] - m[0, 1]]) \
            / (2.0 * math.sin(ang))
        return np.array([*axis, ang])

    # ---------- registry / object protocol ----------
    def id_of(v):
        if is_struct(v) and "Id" in v.fields:
            try:
                return int(np.asarray(
                    v.data[0][0]["Id"], dtype=float)
                    .ravel()[0])
            except Exception:
                return None
        return None

    def rec_of(v):
        rid = id_of(v)
        if rid is None:
            return None
        rec = S["objs"].get(rid)
        if rec is None:
            return None
        if text_of(fields(v).get("Type", "")) \
                != rec["kind"]:
            return None
        if v is not rec["obj"]:
            # alias copy: sync from the canonical dict
            v.fields = list(rec["obj"].fields)
            v.data[0][0].clear()
            v.data[0][0].update(rec["dict"])
        return rec

    def kind_of(v):
        rec = rec_of(v)
        return rec["kind"] if rec else None

    def inject(obj, kind):
        for m in METHODS[kind]:
            if m not in obj.fields:
                obj.fields.append(m)
            cur = obj.data[0][0].get(m)
            if isinstance(cur, _mr.FunctionHandle):
                continue
            body = ("call", m, [("var", "self761"),
                                ("cellindex",
                                 ("var", "varargin"),
                                 [("colon",)])])
            obj.data[0][0][m] = _mr.FunctionHandle(
                params=["varargin"], body=body,
                captured={"self761": obj})
        return obj

    def wrap(d, kind):
        d = dict(d)
        d["Type"] = kind
        rid = S["next"]
        S["next"] += 1
        d["Id"] = sc(float(rid))
        d["Simulated"] = sc(1.0)
        obj = inject(struct(d), kind)
        rec = {"id": rid, "kind": kind, "deleted": False,
               "obj": obj, "dict": obj.data[0][0],
               "world_id": None, "parent_id": None,
               "nodes": {}, "figures": [],
               "children": [], "open_count": 0}
        S["objs"][rid] = rec
        return obj

    def delegate(name, it, a):
        return ORIG[name](it, a)

    def plain_world(d):
        return struct({
            "Type": "vrWorldSim",
            "FileName": d.get("FileName", ""),
            "Description": d.get("Description", ""),
            "Open": sc(num(d, "Open")),
            "NumNodes": sc(num(d, "NumNodes")),
            "NodeNames": CellArray([[]]),
            "Clients": sc(0.0), "Figures": sc(0.0),
            "Volume": sc(num(d, "Volume")),
            "Area": sc(num(d, "Area")),
            "NumVertices": sc(num(d, "NumVertices")),
            "NumFaces": sc(num(d, "NumFaces")),
            "BBoxMin": np.zeros((1, 3)),
            "BBoxMax": np.zeros((1, 3))})

    def plain_robot(d):
        return struct({
            "Type": "vrRobotSim", "Name": "Robot",
            "LinkLengths": d["LinkLengths"],
            "JointAngles": d["JointAngles"],
            "BaseTranslation": d["BaseTranslation"],
            "NumLinks": d["NumLinks"],
            "JointPositions": d["JointPositions"],
            "EndPosition": d["EndPosition"]})

    # ---------- derived-state refresh ----------
    def refresh_world(rec):
        d = rec["dict"]
        nodes = [S["objs"][i] for i in rec["nodes"].values()
                 if not S["objs"][i]["deleted"]]
        figs = [S["objs"][i] for i in rec["figures"]
                if not S["objs"][i]["deleted"]
                and num(S["objs"][i]["dict"], "Open")]
        d["NumNodes"] = sc(float(len(nodes)))
        d["NodeNames"] = CellArray(
            [[r["dict"]["Name"] for r in nodes]])
        d["Nodes"] = CellArray([[r["obj"] for r in nodes]])
        d["Figures"] = CellArray(
            [[r["obj"] for r in figs]])
        d["Canvases"] = CellArray(
            [[r["obj"] for r in figs]])
        d["Clients"] = sc(float(len(figs)))
        d["Viewpoints"] = CellArray([[
            r["obj"] for r in nodes
            if r["dict"].get("NodeType") == "Viewpoint"]])
        d["Open"] = sc(1.0 if rec["open_count"] > 0
                       else 0.0)
        for k in d:
            if k not in rec["obj"].fields:
                rec["obj"].fields.append(k)
        return rec

    def node_world_transform(rec):
        d = rec["dict"]
        if rec["parent_id"] is None:
            p_pos = np.zeros(3)
            p_rot = np.eye(3)
            p_scale = np.ones(3)
        else:
            parent = S["objs"][rec["parent_id"]]
            p_pos, p_rot, p_scale = \
                node_world_transform(parent)
        local_t = row(d, "Translation")
        local_r = axis_mat("vrnode", row(d, "Rotation"))
        local_s = row(d, "Scale")
        pos = p_rot @ (p_scale * local_t) + p_pos
        rot = p_rot @ local_r
        scale = p_scale * local_s
        return pos, rot, scale

    def refresh_node(rec):
        d = rec["dict"]
        pos, rot, scale = node_world_transform(rec)
        if "EndPosition" in d:
            pos = row(d, "EndPosition")
        d["WorldPosition"] = pos.reshape(1, 3)
        d["translation_abs"] = pos.reshape(1, 3)
        wr = mat_axis("vrnode", rot)
        d["WorldRotation"] = wr.reshape(1, 4)
        d["rotation_abs"] = wr.reshape(1, 4)
        d["WorldScale"] = scale.reshape(1, 3)
        d["translation"] = d["Translation"]
        d["rotation"] = d["Rotation"]
        d["scale"] = d["Scale"]
        if rec["parent_id"] is not None:
            parent = S["objs"][rec["parent_id"]]
            pp, pr, ps = node_world_transform(parent)
            d["ParentTranslation"] = pp.reshape(1, 3)
            d["ParentRotation"] = mat_axis(
                "vrnode", pr).reshape(1, 4)
            d["ParentScale"] = ps.reshape(1, 3)
        for k in d:
            if k not in rec["obj"].fields:
                rec["obj"].fields.append(k)
        for cid in list(rec["children"]):
            child = S["objs"].get(cid)
            if child is not None and not child["deleted"]:
                refresh_node(child)
        return rec

    def refresh_figure(rec):
        d = rec["dict"]
        if rec["world_id"] is not None:
            wrec = S["objs"].get(rec["world_id"])
            if wrec is not None:
                d["NumNodes"] = sc(
                    float(len(wrec["nodes"])))
                d["World"] = wrec["obj"]
                d["FileName"] = wrec["dict"]["FileName"]
        d["CameraPosition"] = d["ViewpointPosition"]
        ori = axis_mat("vrfigure",
                       row(d, "ViewpointOrientation"))
        d["CameraDirection"] = (
            ori @ np.array([0.0, 0.0, -1.0])).reshape(1, 3)
        for k in d:
            if k not in rec["obj"].fields:
                rec["obj"].fields.append(k)
        return rec

    def refresh(rec):
        if rec["kind"] == "vrworld":
            return refresh_world(rec)
        if rec["kind"] == "vrnode":
            return refresh_node(rec)
        return refresh_figure(rec)

    def world_rec_of(rec):
        if rec["kind"] == "vrworld":
            return rec
        if rec["world_id"] is not None:
            return S["objs"].get(rec["world_id"])
        return None

    # ---------- world ----------
    def world_dict(filename, description=None):
        return {"FileName": filename,
                "Description": description
                if description is not None else filename,
                "Open": sc(0.0), "Closed": sc(0.0),
                "NumNodes": sc(0.0),
                "NodeNames": CellArray([[]]),
                "Nodes": CellArray([[]]),
                "Figures": CellArray([[]]),
                "Canvases": CellArray([[]]),
                "Clients": sc(0.0),
                "Viewpoints": CellArray([[]]),
                "ClientUpdates": "on", "Record3D": "off",
                "Record3DFileName": "%f_anim_%n.wrl",
                "Recording": "off", "RecordMode": "manual",
                "RecordInterval": np.zeros((1, 2)),
                "RemoteView": "off", "Rendering": "on",
                "Time": sc(0.0), "TimeSource": "external",
                "View": "on", "Volume": sc(0.0),
                "Area": sc(0.0), "NumVertices": sc(0.0),
                "NumFaces": sc(0.0),
                "BBoxMin": np.zeros((1, 3)),
                "BBoxMax": np.zeros((1, 3))}

    def find_world(filename):
        for wid in S["worlds"]:
            rec = S["objs"].get(wid)
            if rec is not None and not rec["deleted"] \
                    and rec["dict"]["FileName"] == filename:
                return rec
        return None

    def make_world(filename, open_=0, description=None,
                   extra=None):
        d = world_dict(filename, description)
        if extra:
            d.update(extra)
        obj = wrap(d, "vrworld")
        rec = rec_of(obj)
        rec["world_id"] = rec["id"]
        rec["open_count"] = 1 if open_ else 0
        S["worlds"].append(rec["id"])
        refresh_world(rec)
        return obj

    def vrworld(it, a):
        if len(a) < 1:
            err("vrworld", "filename لازم است")
        if rec_of(a[0]) is not None:
            return a[0]
        filename = text_arg("vrworld", a[0], "filename",
                            allow_empty=True)
        rest = list(a[1:])
        new = False
        if rest and text_of(rest[0]) == "new":
            new = True
            rest = rest[1:]
        opts = pairs("vrworld", rest)
        if not new and not opts:
            existing = find_world(filename)
            if existing is not None:
                refresh_world(existing)
                return existing["obj"]
        obj = make_world(filename, open_=1 if new else 0)
        rec = rec_of(obj)
        for k, v in opts.items():
            if k == "Description":
                rec["dict"][k] = text_arg(
                    "vrworld", v, k)
            elif k == "Open":
                rec["open_count"] = \
                    1 if scalar("vrworld", v, k) else 0
            else:
                err("vrworld", f"ویژگی ناشناخته: {k}")
        refresh_world(rec)
        return obj

    def as_world_rec(name, v):
        rec = rec_of(v)
        if rec is not None:
            wrec = world_rec_of(rec)
            if wrec is None:
                err(name, "جهان وابسته یافت نشد")
            return wrec
        if is_struct(v) and text_of(
                fields(v).get("Type", "")) == "vrWorldSim":
            filename = fields(v).get("FileName", "")
            existing = find_world(filename)
            if existing is not None:
                return existing
            return rec_of(make_world(
                filename,
                open_=1 if num(fields(v), "Open") else 0))
        filename = text_arg(name, v, "filename",
                            allow_empty=True)
        existing = find_world(filename)
        if existing is not None:
            return existing
        return rec_of(make_world(filename))

    # ---------- node ----------
    def make_node(wrec, parent_rec, name, node_type,
                  opts):
        d = {"Name": name, "NodeType": node_type,
             "World": wrec["dict"]["FileName"],
             "ParentName": parent_rec["dict"]["Name"]
             if parent_rec else "",
             "Depth": sc(float(
                 num(parent_rec["dict"], "Depth") + 1
                 if parent_rec else 1)),
             "Translation": np.zeros((1, 3)),
             "Rotation": np.array([[0.0, 0.0, 1.0, 0.0]]),
             "Scale": np.ones((1, 3)),
             "center": np.zeros((1, 3)),
             "children": CellArray([[]]),
             "ParentTranslation": np.zeros((1, 3)),
             "ParentRotation":
                 np.array([[0.0, 0.0, 1.0, 0.0]]),
             "ParentScale": np.ones((1, 3))}
        obj = wrap(d, "vrnode")
        rec = rec_of(obj)
        rec["world_id"] = wrec["id"]
        rec["parent_id"] = parent_rec["id"] \
            if parent_rec else None
        if parent_rec is not None:
            parent_rec["children"].append(rec["id"])
            pd = parent_rec["dict"]
            pd["children"] = CellArray([[
                S["objs"][c]["obj"]
                for c in parent_rec["children"]
                if c in S["objs"]]])
        wrec["nodes"][name] = rec["id"]
        for k, v in opts.items():
            apply_prop("vrnode", obj, k, v)
        refresh_node(rec)
        refresh_world(wrec)
        return obj

    def vrnode(it, a):
        if len(a) < 2:
            err("vrnode", "parent و name لازم است")
        name = text_arg("vrnode", a[1], "name")
        prec = rec_of(a[0])
        if prec is None:
            err("vrnode", "parent شیء vrworld/vrnode باشد")
        wrec = world_rec_of(prec)
        parent_rec = prec if prec["kind"] == "vrnode" \
            else None
        rest = list(a[2:])
        if not rest:
            # documented lookup of an existing named node
            nid = wrec["nodes"].get(name)
            if nid is None or S["objs"][nid]["deleted"]:
                err("vrnode",
                    f"گرهٔ نام‌دار یافت نشد: {name}")
            rec = S["objs"][nid]
            refresh_node(rec)
            return rec["obj"]
        node_type = "Transform"
        if text_of(rest[0]) is not None:
            node_type = text_arg("vrnode", rest[0],
                                 "NodeType")
            rest = rest[1:]
        opts = pairs("vrnode", rest)
        existing = wrec["nodes"].get(name)
        if existing is not None \
                and not S["objs"][existing]["deleted"] \
                and not opts:
            rec = S["objs"][existing]
            refresh_node(rec)
            return rec["obj"]
        return make_node(wrec, parent_rec, name,
                         node_type, opts)

    # ---------- figure ----------
    def figure_dict(filename, viewer="internal", open_=1):
        return {"FileName": filename, "Viewer": viewer,
                "Open": sc(float(open_)), "Closed": sc(0.0),
                "NumNodes": sc(0.0),
                "ViewpointPosition":
                    np.array([[0.0, 0.0, 10.0]]),
                "ViewpointOrientation":
                    np.array([[0.0, 0.0, 1.0, 0.0]]),
                "Position": np.array(
                    [[0.0, 0.0, 640.0, 480.0]]),
                "CameraPosition":
                    np.array([[0.0, 0.0, 10.0]]),
                "CameraDirection":
                    np.array([[0.0, 0.0, -1.0]]),
                "Viewpoint": "", "World": CellArray([[]]),
                "Antialiasing": "off",
                "CameraBound": "off",
                "CaptureFileFormat": "png",
                "CaptureFileName": "",
                "ExaminePivotPoint": np.zeros((1, 3)),
                "Record2D": "off", "Rendering": "on",
                "Wireframe": "off"}

    def make_figure(wrec, viewer="internal", open_=1,
                    opts=None):
        d = figure_dict(wrec["dict"]["FileName"] if wrec
                        else "", viewer, open_)
        obj = wrap(d, "vrfigure")
        rec = rec_of(obj)
        if wrec is not None:
            rec["world_id"] = wrec["id"]
            wrec["figures"].append(rec["id"])
            if wrec["open_count"] == 0:
                wrec["open_count"] = 1
        S["figures"].append(rec["id"])
        if open_:
            S["current_figure"] = rec["id"]
        for k, v in (opts or {}).items():
            apply_prop("vrfigure", obj, k, v)
        refresh_figure(rec)
        if wrec is not None:
            refresh_world(wrec)
        return obj

    def vrfigure(it, a):
        if len(a) < 1:
            err("vrfigure", "world لازم است")
        wrec = as_world_rec("vrfigure", a[0])
        opts = pairs("vrfigure", list(a[1:]))
        return make_figure(wrec, opts=opts)

    def vrview(it, a):
        filename, viewer = "", "internal"
        for v in a:
            if rec_of(v) is not None:
                filename = world_rec_of(
                    rec_of(v))["dict"]["FileName"]
                continue
            t = text_arg("vrview", v,
                         "filename/-internal/-web",
                         allow_empty=True)
            if t == "-internal":
                viewer = "internal"
            elif t == "-web":
                viewer = "web"
            elif t.startswith("-"):
                err("vrview", f"گزینهٔ ناشناخته: {t}")
            else:
                filename = t
        wrec = find_world(filename)
        if wrec is None:
            wrec = rec_of(make_world(filename, open_=1))
        return make_figure(wrec, viewer=viewer)

    def current_figure(name):
        def fn(it, a):
            if a and rec_of(a[0]) is not None \
                    and rec_of(a[0])["kind"] == "vrfigure":
                rec = rec_of(a[0])
                refresh_figure(rec)
                return rec["obj"]
            if a:
                return delegate(name, it, a) \
                    if name in ORIG else err(
                        name, "vrfigure لازم است")
            fid = S["current_figure"]
            if fid is not None:
                rec = S["objs"].get(fid)
                if rec is not None and not rec["deleted"] \
                        and num(rec["dict"], "Open"):
                    refresh_figure(rec)
                    return rec["obj"]
            return make_figure(None, open_=0)
        return fn

    def close_rec(rec):
        d = rec["dict"]
        if rec["kind"] == "vrfigure":
            d["Open"] = sc(0.0)
            d["Closed"] = sc(1.0)
            if S["current_figure"] == rec["id"]:
                S["current_figure"] = None
            wrec = world_rec_of(rec)
            if wrec is not None:
                refresh_world(wrec)
        elif rec["kind"] == "vrworld":
            rec["open_count"] = max(
                0, rec["open_count"] - 1)
            d["Closed"] = sc(
                1.0 if rec["open_count"] == 0 else 0.0)
            refresh_world(rec)
        return rec["obj"]

    def vrclose(it, a):
        if not a:
            closed = 0
            for fid in list(S["figures"]):
                rec = S["objs"].get(fid)
                if rec is not None and not rec["deleted"] \
                        and num(rec["dict"], "Open"):
                    close_rec(rec)
                    closed += 1
            return struct({"Type": "vrFigureSim",
                           "FileName": "",
                           "Viewer": "internal",
                           "Open": sc(0.0),
                           "Closed": sc(1.0),
                           "NumClosed": sc(float(closed)),
                           "NumNodes": sc(0.0)})
        rec = rec_of(a[0])
        if rec is None:
            err("vrclose", "شیء vrworld/vrfigure لازم است")
        if rec["kind"] == "vrworld":
            rec["open_count"] = 0
            rec["dict"]["Closed"] = sc(1.0)
            refresh_world(rec)
            return rec["obj"]
        return close_rec(rec)

    def close761(it, a):
        if a and rec_of(a[0]) is not None:
            return close_rec(rec_of(a[0]))
        return delegate("close", it, a)

    def view761(it, a):
        if a and rec_of(a[0]) is not None \
                and rec_of(a[0])["kind"] == "vrworld":
            return make_figure(rec_of(a[0]))
        return delegate("view", it, a)

    def nodes761(it, a):
        if a and rec_of(a[0]) is not None \
                and rec_of(a[0])["kind"] == "vrworld":
            rec = rec_of(a[0])
            refresh_world(rec)
            return rec["dict"]["Nodes"]
        return delegate("nodes", it, a)

    # ---------- new documented names ----------
    def open761(it, a):
        if len(a) != 1 or rec_of(a[0]) is None \
                or rec_of(a[0])["kind"] != "vrworld":
            err("open",
                "open(vrworld)؛ نام فایل پشتیبانی نمی‌شود")
        rec = rec_of(a[0])
        rec["open_count"] += 1
        rec["dict"]["Closed"] = sc(0.0)
        refresh_world(rec)
        return rec["obj"]

    def reload761(it, a):
        if len(a) != 1 or rec_of(a[0]) is None \
                or rec_of(a[0])["kind"] != "vrworld":
            err("reload", "reload(vrworld) لازم است")
        rec = rec_of(a[0])
        for nid in list(rec["nodes"].values()):
            nrec = S["objs"].get(nid)
            if nrec is not None:
                nrec["deleted"] = True
        rec["nodes"] = {}
        rec["dict"]["Reloaded"] = sc(
            num(rec["dict"], "Reloaded") + 1)
        if "Reloaded" not in rec["obj"].fields:
            rec["obj"].fields.append("Reloaded")
        refresh_world(rec)
        return rec["obj"]

    def edit761(it, a):
        if len(a) != 1 or rec_of(a[0]) is None \
                or rec_of(a[0])["kind"] != "vrworld":
            err("edit",
                "edit(vrworld)؛ نام فایل پشتیبانی نمی‌شود")
        rec = rec_of(a[0])
        return struct({"Type": "vrEditor",
                       "FileName": rec["dict"]["FileName"],
                       "Editor": "3D World Editor",
                       "Opened": sc(1.0),
                       "Simulated": sc(1.0)})

    def sync761(it, a):
        if len(a) != 1 or rec_of(a[0]) is None:
            err("sync", "sync(vrnode/vrworld) لازم است")
        rec = rec_of(a[0])
        if rec["kind"] == "vrworld":
            for nid in list(rec["nodes"].values()):
                nrec = S["objs"].get(nid)
                if nrec is not None \
                        and not nrec["deleted"] \
                        and nrec["parent_id"] is None:
                    refresh_node(nrec)
            refresh_world(rec)
        else:
            refresh(rec)
        return rec["obj"]

    def fields761(it, a):
        if len(a) != 1 or rec_of(a[0]) is None \
                or rec_of(a[0])["kind"] != "vrnode":
            err("fields", "fields(vrnode) لازم است")
        rec = rec_of(a[0])
        names = list(NODE_FIELDS.get(
            rec["dict"].get("NodeType", "Transform"),
            ["translation", "rotation", "scale"]))
        for extra in ("coord", "coordIndex"):
            if extra in rec["dict"] \
                    and extra not in names:
                names.append(extra)
        return CellArray([[n] for n in names])

    def capture761(it, a):
        if len(a) < 1 or rec_of(a[0]) is None \
                or rec_of(a[0])["kind"] != "vrfigure":
            err("capture", "capture(vrfigure) لازم است")
        rec = rec_of(a[0])
        refresh_figure(rec)
        pos = row(rec["dict"], "Position")
        width = int(min(1024, max(1, round(pos[2]))))
        height = int(min(1024, max(1, round(pos[3]))))
        img = np.zeros((height, width, 3))
        wrec = world_rec_of(rec)
        pts = []
        if wrec is not None:
            for nid in wrec["nodes"].values():
                nrec = S["objs"].get(nid)
                if nrec is not None \
                        and not nrec["deleted"]:
                    refresh_node(nrec)
                    pts.append(row(nrec["dict"],
                                   "WorldPosition"))
        if pts:
            pts = np.array(pts)
            lo = pts.min(axis=0)
            hi = pts.max(axis=0)
            span = np.where(hi > lo, hi - lo, 1.0)
            for p in pts:
                u = (p[0] - lo[0]) / span[0]
                v = (p[1] - lo[1]) / span[1]
                col = int(round(u * (width - 1)))
                r_ = height - 1 - int(
                    round(v * (height - 1)))
                img[r_, col, :] = 255.0
        return img

    def vrinstall(it, a):
        if a:
            t = text_arg("vrinstall", a[0], "option")
            if t in ("-uninstall", "uninstall"):
                S["installed"] = 0
            else:
                err("vrinstall", f"گزینهٔ ناشناخته: {t}")
        else:
            S["installed"] = 1
        return struct({"Type": "vrInstall",
                       "Installed": sc(
                           float(S["installed"])),
                       "Viewer": "Simulink 3D Animation "
                                 "Viewer",
                       "Editor": "3D World Editor",
                       "Simulated": sc(1.0)})

    # ---------- registry / preferences ----------
    def who(name, detailed):
        def fn(it, a):
            d = {"Type": "vrWho", "NumWorlds": sc(0.0),
                 "FileName": "", "NumNodes": sc(0.0),
                 "Open": sc(0.0),
                 "FileNames": CellArray([[]])}
            if a:
                wrec = as_world_rec(name, a[0])
                refresh_world(wrec)
                d["NumWorlds"] = sc(1.0)
                d["FileName"] = wrec["dict"]["FileName"]
                d["FileNames"] = CellArray(
                    [[wrec["dict"]["FileName"]]])
                d["NumNodes"] = sc(
                    float(len(wrec["nodes"])))
                d["Open"] = sc(num(wrec["dict"], "Open"))
                d["NumFigures"] = sc(float(len(
                    cell_list(wrec["dict"]["Figures"]))))
            else:
                worlds = [S["objs"][wid]
                          for wid in S["worlds"]
                          if wid in S["objs"]
                          and not S["objs"][wid]["deleted"]]
                d["NumWorlds"] = sc(float(len(worlds)))
                d["FileNames"] = CellArray([[
                    r["dict"]["FileName"] for r in worlds]])
                d["NumNodes"] = sc(float(sum(
                    len(r["nodes"]) for r in worlds)))
                d["Open"] = sc(float(sum(
                    1 for r in worlds
                    if r["open_count"] > 0)))
                d["NumFigures"] = sc(float(sum(
                    len(cell_list(r["dict"]["Figures"]))
                    for r in worlds)))
            if detailed:
                d["Detailed"] = sc(1.0)
            return struct(d)
        return fn

    def vrclear(it, a):
        removed = 0
        if a:
            wrec = as_world_rec("vrclear", a[0])
            if wrec["open_count"] == 0:
                wrec["deleted"] = True
                if wrec["id"] in S["worlds"]:
                    S["worlds"].remove(wrec["id"])
                removed = 1
        else:
            for wid in list(S["worlds"]):
                rec = S["objs"].get(wid)
                if rec is not None and not rec["deleted"] \
                        and rec["open_count"] == 0:
                    rec["deleted"] = True
                    S["worlds"].remove(wid)
                    removed += 1
        return struct({"Type": "vrClear",
                       "Removed": sc(float(removed))})

    def pref_struct():
        return struct({"Type": "vrPreferences",
                       "DefaultViewer":
                           S["prefs"]["DefaultViewer"],
                       "DefaultEditor":
                           S["prefs"]["DefaultEditor"]})

    def vrgetpref(it, a):
        rest = list(a)
        prefs = dict(S["prefs"])
        if rest and is_struct(rest[0]) and text_of(
                fields(rest[0]).get("Type", "")) \
                == "vrPreferences":
            d = fields(rest[0])
            prefs = {"DefaultViewer":
                     d.get("DefaultViewer", "internal"),
                     "DefaultEditor":
                     d.get("DefaultEditor", "internal")}
            rest = rest[1:]
        if rest:
            k = text_arg("vrgetpref", rest[0],
                         "preference")
            if k not in prefs:
                err("vrgetpref", f"ترجیح ناشناخته: {k}")
            return prefs[k]
        return struct({"Type": "vrPreferences", **prefs})

    def vrsetpref(it, a):
        rest = list(a)
        if rest and is_struct(rest[0]) and text_of(
                fields(rest[0]).get("Type", "")) \
                == "vrPreferences":
            rest = rest[1:]
        if not rest:
            err("vrsetpref", "جفت نام-مقدار لازم است")
        for k, v in pairs("vrsetpref", rest).items():
            if k not in S["prefs"]:
                err("vrsetpref", f"ترجیح ناشناخته: {k}")
            t = text_arg("vrsetpref", v, k)
            allowed = ("internal", "web", "factory") \
                if k == "DefaultViewer" else \
                ("internal", "text", "factory")
            if t not in allowed:
                err("vrsetpref", f"مقدار {k} نامعتبر: {t}")
            S["prefs"][k] = "internal" \
                if t == "factory" else t
        return pref_struct()

    # ---------- import / cleanup / physmod ----------
    def vrimport(it, a):
        result = delegate("vrimport", it, a)
        d = dict(fields(result))
        filename = d.pop("FileName", "")
        fmt = d.pop("Format", "")
        extra = {k: d[k] for k in
                 ("Volume", "Area", "NumVertices",
                  "NumFaces", "BBoxMin", "BBoxMax")
                 if k in d}
        extra["Format"] = fmt
        obj = make_world(filename, open_=1, extra=extra)
        wrec = rec_of(obj)
        opts = pairs("vrimport", list(a[1:]))
        if "Vertices" in opts and "Faces" in opts:
            faces = np.asarray(as_array(opts["Faces"]),
                               dtype=float)
            coord_index = []
            for f in faces:
                coord_index.extend(
                    [int(round(x)) - 1 for x in f] + [-1])
            make_node(wrec, None, "ImportedMesh",
                      "IndexedFaceSet",
                      {"coord": opts["Vertices"],
                       "coordIndex":
                           np.array(coord_index,
                                    dtype=float)
                           .reshape(1, -1)})
            refresh_world(wrec)
        return obj

    def vrcadcleanup(it, a):
        result = delegate("vrcadcleanup", it, a)
        d = fields(result)
        if "Faces" in d and np.asarray(
                d["Faces"]).size:
            faces = np.asarray(d["Faces"], dtype=float)
            coord_index = []
            for f in faces:
                coord_index.extend(
                    [int(round(x)) - 1 for x in f] + [-1])
            d["CoordIndex"] = np.array(
                coord_index, dtype=float).reshape(1, -1)
            d["Coord"] = d["Vertices"]
            for k in ("CoordIndex", "Coord"):
                if k not in result.fields:
                    result.fields.append(k)
        return result

    def vrphysmod(it, a):
        args = list(a)
        if args and rec_of(args[0]) is not None:
            wrec = world_rec_of(rec_of(args[0]))
            args[0] = wrec["dict"]["FileName"]
        return delegate("vrphysmod", it, args)

    def vredit(it, a):
        args = list(a)
        if args and rec_of(args[0]) is not None:
            wrec = world_rec_of(rec_of(args[0]))
            args[0] = wrec["dict"]["FileName"]
        result = delegate("vredit", it, args)
        fields(result)["Simulated"] = sc(1.0)
        if "Simulated" not in result.fields:
            result.fields.append("Simulated")
        return result

    def vrplay(it, a):
        args = list(a)
        if args and rec_of(args[0]) is not None:
            wrec = world_rec_of(rec_of(args[0]))
            args[0] = wrec["dict"]["FileName"]
        result = delegate("vrplay", it, args)
        fields(result)["Simulated"] = sc(1.0)
        if "Simulated" not in result.fields:
            result.fields.append("Simulated")
        return result

    def vrdrawnow(it, a):
        if not a:
            worlds = [S["objs"][wid] for wid in S["worlds"]
                      if wid in S["objs"]
                      and not S["objs"][wid]["deleted"]
                      and S["objs"][wid]["open_count"] > 0]
            if not worlds:
                return delegate("vrdrawnow", it, a)
            a = [worlds[-1]["obj"]]
        rec = rec_of(a[0])
        if rec is None:
            return delegate("vrdrawnow", it, a)
        d = {"Type": "vrDraw", "Drawn": sc(1.0),
             "NumNodes": sc(0.0),
             "WorldPosition": np.zeros((1, 3))}
        if rec["kind"] == "vrnode":
            refresh_node(rec)
            d["NumNodes"] = sc(1.0)
            d["WorldPosition"] = \
                rec["dict"]["WorldPosition"]
        else:
            wrec = world_rec_of(rec)
            refresh_world(wrec)
            d["NumNodes"] = sc(float(len(wrec["nodes"])))
        return struct(d)

    # ---------- robot ----------
    def robot_lengths(name, v):
        if is_struct(v):
            d = fields(v)
            if "NumBodies" in d:
                n = int(num(d, "NumBodies"))
                return np.ones(max(1, n)), np.zeros(
                    max(1, n)), np.zeros(3)
            if "LinkLengths" in d:
                lengths = row(d, "LinkLengths")
                return lengths, np.zeros(len(lengths)), \
                    np.zeros(3)
            err(name, "rigidBodyTree یا linkLengths لازم است")
        return vec(name, v, "linkLengths"), None, None

    def vrinsertrobot(it, a):
        if len(a) < 1:
            err("vrinsertrobot", "parent لازم است")
        if len(a) == 1:
            wrec = rec_of(make_world("", open_=1))
            parent_arg = ""
            lengths, angles, base = robot_lengths(
                "vrinsertrobot", a[0])
            rest = []
        else:
            prec = rec_of(a[0])
            if prec is not None:
                wrec = world_rec_of(prec)
                parent_arg = plain_world(wrec["dict"])
                parent_rec = prec \
                    if prec["kind"] == "vrnode" else None
            else:
                wrec = as_world_rec("vrinsertrobot", a[0])
                parent_arg = wrec["dict"]["FileName"]
                parent_rec = None
            lengths, angles, base = robot_lengths(
                "vrinsertrobot", a[1])
            rest = list(a[2:])
        if angles is None:
            angles = np.zeros(len(lengths))
            base = np.zeros(3)
        opts = pairs("vrinsertrobot", rest)
        for k, v in opts.items():
            if k == "JointAngles":
                angles = vec("vrinsertrobot", v, k)
            elif k == "BaseTranslation":
                base = vec("vrinsertrobot", v, k)
            else:
                err("vrinsertrobot",
                    f"ویژگی ناشناخته: {k}")
        # numeric core + validation from step 758
        result = delegate("vrinsertrobot", it, [
            parent_arg, lengths.reshape(1, -1),
            "JointAngles", angles.reshape(1, -1),
            "BaseTranslation", base.reshape(1, -1)])
        # multi_out packs outputs for the interpreter;
        # recompute the robot dict through vrupdaterobot
        # on a plain robot instead of unpacking it.
        plain = struct({
            "Type": "vrRobotSim", "Name": "Robot",
            "LinkLengths": lengths.reshape(1, -1),
            "JointAngles": np.zeros((1, len(lengths))),
            "BaseTranslation": base.reshape(1, -1),
            "NumLinks": sc(float(len(lengths))),
            "JointPositions": np.zeros(
                (len(lengths) + 1, 3)),
            "EndPosition": np.zeros((1, 3))})
        robot = fields(delegate(
            "vrupdaterobot", it,
            [plain, angles.reshape(1, -1)]))
        name = "Robot"
        suffix = 1
        while name in wrec["nodes"]:
            suffix += 1
            name = f"Robot{suffix}"
        node = make_node(
            wrec, parent_rec if len(a) > 1 else None,
            name, "Transform",
            {"Translation": base.reshape(1, 3)})
        nrec = rec_of(node)
        nd = nrec["dict"]
        for k in ("LinkLengths", "JointAngles",
                  "BaseTranslation", "NumLinks",
                  "JointPositions", "EndPosition"):
            nd[k] = robot[k]
            if k not in node.fields:
                node.fields.append(k)
        cum = np.cumsum(angles)
        nd["Rotation"] = np.array(
            [[0.0, 0.0, 1.0, float(cum[-1])
              if len(cum) else 0.0]])
        refresh_node(nrec)
        joints = np.asarray(robot["JointPositions"],
                            dtype=float)
        rotations = np.column_stack(
            [np.zeros(len(cum)), np.zeros(len(cum)),
             np.ones(len(cum)), cum])
        transforms = CellArray([[
            struct({"Translation": joints[i + 1]
                    .reshape(1, 3),
                    "Rotation": rotations[i]
                    .reshape(1, 4)})
            for i in range(len(cum))]])
        tforms = struct({
            "Type": "vrTransforms",
            "NumTransforms": sc(float(len(lengths))),
            "Translations": joints[1:],
            "Rotations": rotations,
            "Transforms": transforms,
            "RobotId": sc(float(nrec["id"])),
            "WorldId": sc(float(wrec["id"]))})
        nrec["tforms"] = tforms
        refresh_world(wrec)
        return multi_out(it, [node, wrec["obj"], tforms])

    def find_robot(name, a):
        for v in a:
            rec = rec_of(v)
            if rec is not None and rec["kind"] == "vrnode" \
                    and "LinkLengths" in rec["dict"]:
                return rec
            if is_struct(v) and "RobotId" in fields(v):
                rid = int(num(fields(v), "RobotId"))
                rec = S["objs"].get(rid)
                if rec is not None:
                    return rec
        err(name, "گرهٔ ربات یا tforms لازم است")

    def vrupdaterobot(it, a):
        if len(a) < 2:
            err("vrupdaterobot", "robot و config لازم است")
        rec = find_robot("vrupdaterobot", a)
        config = a[-1]
        if is_struct(config) and "JointPosition" \
                in fields(config):
            config = fields(config)["JointPosition"]
        angles = vec("vrupdaterobot", config, "config")
        robot = fields(delegate(
            "vrupdaterobot", it,
            [plain_robot(rec["dict"]),
             angles.reshape(1, -1)]))
        nd = rec["dict"]
        for k in ("JointAngles", "JointPositions",
                  "EndPosition"):
            nd[k] = robot[k]
        cum = np.cumsum(angles)
        nd["Rotation"] = np.array(
            [[0.0, 0.0, 1.0, float(cum[-1])
              if len(cum) else 0.0]])
        tforms = rec.get("tforms")
        if tforms is not None:
            td = fields(tforms)
            joints = np.asarray(robot["JointPositions"],
                                dtype=float)
            td["Translations"] = joints[1:]
            td["Rotations"] = np.column_stack(
                [np.zeros(len(cum)), np.zeros(len(cum)),
                 np.ones(len(cum)), cum])
            td["Transforms"] = CellArray([[
                struct({"Translation": joints[i + 1]
                        .reshape(1, 3),
                        "Rotation": td["Rotations"][i]
                        .reshape(1, 4)})
                for i in range(len(cum))]])
        refresh_node(rec)
        return rec["obj"]

    # ---------- devices ----------
    def device(name):
        def fn(it, a):
            result = delegate(name, it, a)
            d = fields(result)
            d["POV"] = sc(-1.0)
            d["Connected"] = sc(0.0)
            d["Simulated"] = sc(1.0)
            for k in ("POV", "Connected", "Simulated"):
                if k not in result.fields:
                    result.fields.append(k)
            return result
        return fn

    # ---------- rotation epsilon options ----------
    def epsilon_of(name, a):
        if len(a) < 2:
            return 1e-12
        v = a[1]
        if is_struct(v) and "epsilon" in fields(v):
            eps = scalar(name, fields(v)["epsilon"],
                         "epsilon")
        else:
            eps = scalar(name, v, "epsilon")
        if eps <= 0:
            err(name, "epsilon مثبت باشد")
        return eps

    def vrrotvec2mat(it, a):
        epsilon_of("vrrotvec2mat", a)
        return delegate("vrrotvec2mat", it, [a[0]])

    def vrrotmat2vec(it, a):
        eps = epsilon_of("vrrotmat2vec", a)
        r = np.asarray(delegate(
            "vrrotmat2vec", it, [a[0]]), dtype=float)
        if abs(r.ravel()[3]) < eps:
            return np.array([[0.0, 0.0, 1.0, 0.0]])
        return r

    # ---------- IndexedFaceSet <-> patch ----------
    def ifs_fields(name, v):
        rec = rec_of(v)
        d = rec["dict"] if rec is not None else \
            fields(v) if is_struct(v) else {}
        coord_index = d.get("coordIndex",
                            d.get("CoordIndex"))
        coord = d.get("coord", d.get("Coord"))
        if coord_index is None or coord is None \
                or np.asarray(coord).size == 0:
            err(name, "گرهٔ IndexedFaceSet هندسه ندارد")
        return coord_index, coord

    def vrifs2patch(it, a):
        if len(a) == 1:
            coord_index, coord = ifs_fields(
                "vrifs2patch", a[0])
            result = delegate("vrifs2patch", it,
                              [coord_index, coord])
        else:
            result = delegate("vrifs2patch", it, a)
        d = fields(result)
        d["faces"] = d["Faces"]
        d["vertices"] = d["Vertices"]
        for k in ("faces", "vertices"):
            if k not in result.fields:
                result.fields.append(k)
        return result

    def vrpatch2ifs(it, a):
        if len(a) == 1 and is_struct(a[0]):
            d = fields(a[0])
            faces = d.get("Faces", d.get("faces"))
            verts = d.get("Vertices", d.get("vertices"))
            if faces is None or verts is None:
                err("vrpatch2ifs",
                    "patch با Faces و Vertices لازم است")
            result = delegate("vrpatch2ifs", it,
                              [faces, verts])
        else:
            result = delegate("vrpatch2ifs", it, a)
        d = fields(result)
        d["coordIndex"] = d["CoordIndex"]
        d["coord"] = d["Coord"]
        for k in ("coordIndex", "coord"):
            if k not in result.fields:
                result.fields.append(k)
        return result

    # ---------- property application ----------
    def apply_prop(name, obj, prop, v):
        rec = rec_of(obj)
        kind = rec["kind"]
        d = rec["dict"]
        canon = {p.lower(): p for p in PROPS[kind]}
        prop = canon.get(prop.lower(), prop)
        if prop in ("translation", "rotation", "scale"):
            prop = prop.capitalize()
        if prop not in WRITABLE[kind]:
            err(name, f"ویژگی '{prop}' نوشتنی نیست")
        if prop in ONOFF:
            t = text_arg(name, v, prop)
            if t not in ("on", "off"):
                err(name, f"{prop} 'on'/'off' باشد")
            d[prop] = t
        elif prop in ("Description", "Record3DFileName",
                      "RecordMode", "TimeSource", "Viewer",
                      "Viewpoint", "CaptureFileFormat",
                      "CaptureFileName"):
            t = text_arg(name, v, prop, allow_empty=True)
            if prop == "RecordMode" and t not in (
                    "manual", "scheduled"):
                err(name, "RecordMode manual/scheduled")
            if prop == "TimeSource" and t not in (
                    "external", "freerun"):
                err(name, "TimeSource external/freerun")
            if prop == "Viewer" and t not in (
                    "internal", "web"):
                err(name, "Viewer internal/web")
            d[prop] = t
        elif prop in ("Time", "Open", "Closed"):
            x = scalar(name, v, prop)
            if prop == "Open" and kind == "vrworld":
                rec["open_count"] = 1 if x else 0
            elif prop in ("Open", "Closed"):
                d[prop] = sc(1.0 if x else 0.0)
                if prop == "Open" and x:
                    d["Closed"] = sc(0.0)
                if prop == "Closed" and x:
                    d["Open"] = sc(0.0)
            else:
                d[prop] = sc(x)
        elif prop == "RecordInterval":
            x = vec(name, v, prop)
            if x.size != 2:
                err(name, "RecordInterval دو عنصر دارد")
            d[prop] = x.reshape(1, 2)
        elif prop in ("Translation", "Scale", "center",
                       "ExaminePivotPoint",
                       "BaseTranslation"):
            x = vec(name, v, prop)
            if x.size != 3:
                err(name, f"{prop} سه‌عنصری باشد")
            if prop == "Scale" and np.any(x == 0):
                err(name, "Scale ناصفر باشد")
            d[prop] = x.reshape(1, 3)
            if prop == "BaseTranslation" \
                    and "LinkLengths" in d:
                robot = fields(delegate(
                    "vrupdaterobot", _FakeIt(),
                    [plain_robot(d),
                     d["JointAngles"]]))
                d["JointPositions"] = \
                    robot["JointPositions"]
                d["EndPosition"] = robot["EndPosition"]
                d["Translation"] = x.reshape(1, 3)
        elif prop == "Rotation":
            x = vec(name, v, prop)
            if x.size != 4:
                err(name, "Rotation چهارعنصری باشد")
            axis_mat(name, x)
            d[prop] = x.reshape(1, 4)
        elif prop == "Position":
            x = vec(name, v, prop)
            if x.size != 4 or x[2] <= 0 or x[3] <= 0:
                err(name, "Position [x y w h] مثبت باشد")
            d[prop] = x.reshape(1, 4)
        elif prop in ("ViewpointPosition",
                       "CameraPosition"):
            x = vec(name, v, prop)
            if x.size != 3:
                err(name, f"{prop} سه‌عنصری باشد")
            d["ViewpointPosition"] = x.reshape(1, 3)
            d["CameraPosition"] = x.reshape(1, 3)
        elif prop == "ViewpointOrientation":
            x = vec(name, v, prop)
            if x.size != 4:
                err(name,
                    "ViewpointOrientation چهارعنصری باشد")
            axis_mat(name, x)
            d[prop] = x.reshape(1, 4)
        elif prop == "CameraDirection":
            x = vec(name, v, prop)
            if x.size != 3 or np.linalg.norm(x) < 1e-14:
                err(name, "CameraDirection ناصفر باشد")
            d[prop] = (x / np.linalg.norm(x)).reshape(1, 3)
            # orientation rotating [0 0 -1] to x
            a0 = np.array([0.0, 0.0, -1.0])
            b0 = x / np.linalg.norm(x)
            cross = np.cross(a0, b0)
            s = float(np.linalg.norm(cross))
            if s < 1e-14:
                ori = np.array([0.0, 0.0, 1.0, 0.0]) \
                    if np.dot(a0, b0) > 0 else \
                    np.array([1.0, 0.0, 0.0, math.pi])
            else:
                ori = np.array(
                    [*(cross / s),
                     math.atan2(s, float(np.dot(a0, b0)))])
            d["ViewpointOrientation"] = ori.reshape(1, 4)
        elif prop == "coord":
            m = np.asarray(as_array(v), dtype=float)
            if m.ndim != 2 or m.shape[1] != 3:
                err(name, "coord Nx3 باشد")
            d[prop] = m
            if prop not in obj.fields:
                obj.fields.append(prop)
        elif prop == "coordIndex":
            x = vec(name, v, prop)
            d[prop] = x.reshape(1, -1)
            if prop not in obj.fields:
                obj.fields.append(prop)
        elif prop == "children":
            d[prop] = v
        elif prop in ("JointAngles", "LinkLengths"):
            x = vec(name, v, prop)
            if "LinkLengths" in d and x.size != len(
                    row(d, "LinkLengths")):
                err(name, f"{prop} هم‌اندازهٔ لینک‌ها باشد")
            if prop == "LinkLengths" \
                    and np.any(x <= 0):
                err(name, "طول لینک مثبت باشد")
            d[prop] = x.reshape(1, -1)
            robot = fields(delegate(
                "vrupdaterobot", _FakeIt(),
                [plain_robot(d), d["JointAngles"]]))
            d["JointPositions"] = robot["JointPositions"]
            d["EndPosition"] = robot["EndPosition"]
        else:
            d[prop] = v
        refresh(rec)
        wrec = world_rec_of(rec)
        if wrec is not None and wrec is not rec:
            refresh_world(wrec)
        return obj

    class _FakeIt:
        _nout_stack = [1]

    # ---------- generic object protocol ----------
    def class761(it, a):
        if len(a) == 1 and kind_of(a[0]):
            return CLASS_OF[kind_of(a[0])]
        return delegate("class", it, a)

    def isa761(it, a):
        if len(a) == 2 and kind_of(a[0]):
            t = text_of(a[1])
            if t is not None:
                return lg(t in (CLASS_OF[kind_of(a[0])],
                                "handle"))
        return delegate("isa", it, a)

    def isobject761(it, a):
        if len(a) == 1 and kind_of(a[0]):
            return lg(True)
        return delegate("isobject", it, a)

    def properties761(it, a):
        if len(a) == 1:
            k = kind_of(a[0])
            if k:
                return CellArray([[n] for n in PROPS[k]])
            t = text_of(a[0])
            for kind, cls in CLASS_OF.items():
                if t == cls:
                    return CellArray(
                        [[n] for n in PROPS[kind]])
        return delegate("properties", it, a)

    def methods761(it, a):
        if a:
            k = kind_of(a[0])
            if k:
                return CellArray(
                    [[n] for n in METHODS[k]])
            t = text_of(a[0])
            for kind, cls in CLASS_OF.items():
                if t == cls:
                    return CellArray(
                        [[n] for n in METHODS[kind]])
        return delegate("methods", it, a)

    def canon_prop(kind, prop):
        for p in PROPS[kind]:
            if p.lower() == prop.lower():
                return p
        return prop

    def get761(it, a):
        if a and kind_of(a[0]):
            rec = rec_of(a[0])
            if rec["deleted"]:
                err("get", "شیء حذف شده است")
            refresh(rec)
            d = rec["dict"]
            if len(a) == 1:
                keys = [k for k in PROPS[rec["kind"]]
                        if k in d]
                return StructArray(
                    keys, [[{k: d[k] for k in keys}]])
            t = canon_prop(rec["kind"],
                           text_arg("get", a[1],
                                    "نام ویژگی"))
            if t not in d or t in METHODS[rec["kind"]]:
                err("get", f"ویژگی ناشناخته: {t}")
            return d[t]
        return delegate("get", it, a)

    def set761(it, a):
        if a and kind_of(a[0]):
            rec = rec_of(a[0])
            if rec["deleted"]:
                err("set", "شیء حذف شده است")
            if len(a) == 1:
                return CellArray([[n] for n in sorted(
                    WRITABLE[rec["kind"]])])
            for k, v in pairs("set", a[1:]).items():
                apply_prop("set", rec["obj"],
                           canon_prop(rec["kind"], k), v)
            return rec["obj"]
        return delegate("set", it, a)

    def isvalid761(it, a):
        if len(a) == 1 and kind_of(a[0]):
            return lg(not rec_of(a[0])["deleted"])
        return delegate("isvalid", it, a)

    def eq761(it, a):
        if len(a) == 2 and (kind_of(a[0])
                            or kind_of(a[1])):
            return lg(bool(kind_of(a[0]))
                      and bool(kind_of(a[1]))
                      and id_of(a[0]) == id_of(a[1]))
        return delegate("eq", it, a)

    def ne761(it, a):
        if len(a) == 2 and (kind_of(a[0])
                            or kind_of(a[1])):
            return lg(not (bool(kind_of(a[0]))
                           and bool(kind_of(a[1]))
                           and id_of(a[0])
                           == id_of(a[1])))
        return delegate("ne", it, a)

    def delete761(it, a):
        if len(a) == 1 and kind_of(a[0]):
            rec = rec_of(a[0])
            rec["deleted"] = True
            if rec["kind"] == "vrworld":
                if rec["id"] in S["worlds"]:
                    S["worlds"].remove(rec["id"])
                for nid in list(rec["nodes"].values()):
                    if nid in S["objs"]:
                        S["objs"][nid]["deleted"] = True
                for fid in list(rec["figures"]):
                    if fid in S["objs"]:
                        S["objs"][fid]["deleted"] = True
            elif rec["kind"] == "vrnode":
                wrec = world_rec_of(rec)
                if wrec is not None:
                    wrec["nodes"].pop(
                        rec["dict"].get("Name"), None)
                    refresh_world(wrec)
            elif rec["kind"] == "vrfigure":
                if S["current_figure"] == rec["id"]:
                    S["current_figure"] = None
                wrec = world_rec_of(rec)
                if wrec is not None:
                    refresh_world(wrec)
            return empty()
        return delegate("delete", it, a)

    def copyobj761(it, a):
        if len(a) == 1 and kind_of(a[0]):
            rec = rec_of(a[0])
            d = copy.deepcopy(
                {k: v for k, v in rec["dict"].items()
                 if k not in METHODS[rec["kind"]]
                 and k not in ("Id", "Simulated",
                               "Nodes", "Figures",
                               "Canvases", "Viewpoints",
                               "World")})
            obj = wrap(d, rec["kind"])
            nrec = rec_of(obj)
            nrec["world_id"] = rec["world_id"] \
                if rec["kind"] != "vrworld" else nrec["id"]
            if rec["kind"] == "vrworld":
                S["worlds"].append(nrec["id"])
            refresh(nrec)
            return obj
        return delegate("copyobj", it, a)

    def getfield761(it, a):
        if a and kind_of(a[0]) == "vrnode" and len(a) >= 2:
            rec = rec_of(a[0])
            if rec["deleted"]:
                err("getfield", "شیء حذف شده است")
            refresh_node(rec)
            t = text_arg("getfield", a[1], "fieldname")
            d = rec["dict"]
            if t in d and t not in METHODS["vrnode"]:
                return d[t]
            canon = canon_prop("vrnode", t)
            if canon in d:
                return d[canon]
            err("getfield", f"میدان ناشناخته: {t}")
        if a and kind_of(a[0]) == "vrnode":
            rec = rec_of(a[0])
            refresh_node(rec)
            keys = [k for k in PROPS["vrnode"]
                    if k in rec["dict"]]
            return StructArray(
                keys, [[{k: rec["dict"][k]
                         for k in keys}]])
        return delegate("getfield", it, a)

    def setfield761(it, a):
        if a and kind_of(a[0]) == "vrnode" and len(a) >= 3:
            rec = rec_of(a[0])
            if rec["deleted"]:
                err("setfield", "شیء حذف شده است")
            t = text_arg("setfield", a[1], "fieldname")
            apply_prop("setfield", rec["obj"], t, a[2])
            return rec["obj"]
        return delegate("setfield", it, a)

    def interpolate761(it, a):
        if a and kind_of(a[0]) == "vrnode":
            if len(a) < 3:
                err("interpolate",
                    "Node و FieldName و NewValue لازم است")
            rec = rec_of(a[0])
            field = text_arg("interpolate", a[1],
                             "FieldName")
            canon = canon_prop("vrnode", field)
            if canon in ("translation", "rotation",
                         "scale"):
                canon = canon.capitalize()
            if canon not in rec["dict"]:
                err("interpolate",
                    f"میدان ناشناخته: {field}")
            start = np.asarray(
                rec["dict"][canon], dtype=float).ravel()
            target = vec("interpolate", a[2], "NewValue")
            if target.size != start.size:
                err("interpolate",
                    "NewValue هم‌اندازهٔ میدان باشد")
            shape = text_arg("interpolate", a[3], "Shape") \
                if len(a) > 3 else "linear"
            if shape not in ("linear", "smooth"):
                err("interpolate", f"Shape ناشناخته: {shape}")
            duration = scalar("interpolate", a[4],
                              "Duration") \
                if len(a) > 4 else 1.0
            fps = scalar("interpolate", a[5], "FPS") \
                if len(a) > 5 else 10.0
            if duration <= 0 or fps <= 0:
                err("interpolate",
                    "Duration و FPS مثبت باشند")
            steps = max(1, int(round(duration * fps)))
            ts = np.linspace(0.0, 1.0, steps + 1)
            if shape == "smooth":
                ts = ts * ts * (3.0 - 2.0 * ts)
            values = start + np.outer(ts, target - start)
            apply_prop("interpolate", rec["obj"], canon,
                       target.reshape(1, -1))
            return struct({
                "Type": "vrInterpolate", "Field": canon,
                "Shape": shape, "Duration": sc(duration),
                "FPS": sc(fps), "Steps": sc(float(steps)),
                "Values": values})
        return delegate("interpolate", it, a)

    # ---------- hooks ----------
    def assign_hook(value, prop, val):
        rec = rec_of(value)
        if rec is None:
            if PREV_ASSIGN is not None:
                return PREV_ASSIGN(value, prop, val)
            return None
        if rec["deleted"]:
            err("vrObject", "شیء حذف شده است")
        if prop in METHODS[rec["kind"]]:
            err("vrObject",
                f"روش '{prop}' فقط‌خواندنی است")
        canon = canon_prop(rec["kind"], prop)
        if canon in ("translation", "rotation", "scale"):
            canon = canon.capitalize()
        if canon in WRITABLE[rec["kind"]]:
            apply_prop("vrObject", rec["obj"], canon, val)
            # alias variable rebinds to canonical object
            return rec["obj"]
        if canon in PROPS[rec["kind"]] or prop in (
                "Type", "Id"):
            err("vrObject",
                f"ویژگی '{prop}' فقط‌خواندنی است")
        err("vrObject", f"ویژگی ناشناخته: {prop}")

    _mr._HANDLE_STRUCT_ASSIGN_HOOK = assign_hook

    def binop_hook(op, x, y):
        rx, ry = rec_of(x), rec_of(y)
        if op in ("==", "~=") and rx is not None \
                and ry is not None:
            same = id_of(x) == id_of(y)
            return lg(same if op == "==" else not same)
        if PREV_BINOP is not None:
            return PREV_BINOP(op, x, y)
        return None

    _mr._SYS_BINOP_HOOK = binop_hook

    # ---------- registration ----------
    NEW = {
        "vrinstall": vrinstall, "fields": fields761,
        "capture": capture761, "open": open761,
        "reload": reload761, "edit": edit761,
        "sync": sync761,
    }
    HELP_NEW = {
        "vrinstall": (
            "vrinstall\n"
            "نصب بیننده و ویرایشگر شبیه‌سازی‌شده؛ نصب "
            "واقعی انجام نمی‌شود.\n"
            "مثال: i=vrinstall(); s=i.Installed;"),
        "fields": (
            "f = fields(node)\n"
            "نام میدان‌های گرهٔ vrnode.\n"
            "مثال: w=vrworld('scene.wrl','new');"
            " n=vrnode(w,'Arm','Transform');"
            " f=fields(n); s=numel(f);"),
        "capture": (
            "img = capture(fig)\n"
            "تصویر RGB تحلیلی از موقعیت گره‌های جهان.\n"
            "مثال: w=vrworld('scene.wrl','new');"
            " n=vrnode(w,'Arm','Transform',"
            "'Translation',[1 2 0]); f=vrfigure(w);"
            " f.Position=[0 0 8 6]; img=capture(f);"
            " s=sum(img(:));"),
        "open": (
            "open(world)\n"
            "باز کردن جهان مجازی؛ شمار باز و بسته متناظر "
            "است.\n"
            "مثال: w=vrworld('scene.wrl'); open(w);"
            " s=w.Open;"),
        "reload": (
            "reload(world)\n"
            "بارگذاری دوبارهٔ جهان شبیه‌سازی‌شده؛ گره‌ها "
            "پاک می‌شوند.\n"
            "مثال: w=vrworld('scene.wrl','new');"
            " n=vrnode(w,'Arm','Transform'); reload(w);"
            " s=w.NumNodes;"),
        "edit": (
            "edit(world)\n"
            "ویرایشگر جهان شبیه‌سازی‌شده؛ ویرایشگر واقعی "
            "باز نمی‌شود.\n"
            "مثال: w=vrworld('scene.wrl','new');"
            " e=edit(w); s=e.Opened;"),
        "sync": (
            "sync(node)\n"
            "همگام‌سازی تبدیل جهانی گره با والدش.\n"
            "مثال: w=vrworld('scene.wrl','new');"
            " n=vrnode(w,'Arm','Transform',"
            "'Translation',[1 0 0]); sync(n);"
            " s=n.WorldPosition(1);"),
    }
    OVERRIDES = {
        "vredit": vredit, "vrgetpref": vrgetpref,
        "vrsetpref": vrsetpref,
        "vrcadcleanup": vrcadcleanup,
        "vrimport": vrimport, "vrphysmod": vrphysmod,
        "vrinsertrobot": vrinsertrobot,
        "vrupdaterobot": vrupdaterobot,
        "vrjoystick": device("vrjoystick"),
        "vrspacemouse": device("vrspacemouse"),
        "vrrotmat2vec": vrrotmat2vec,
        "vrrotvec2mat": vrrotvec2mat,
        "vrworld": vrworld, "vrdrawnow": vrdrawnow,
        "vrnode": vrnode, "vrclear": vrclear,
        "vrwho": who("vrwho", False),
        "vrwhos": who("vrwhos", True),
        "vrfigure": vrfigure,
        "vrgcf": current_figure("vrgcf"),
        "vrgcbf": current_figure("vrgcbf"),
        "vrclose": vrclose, "vrifs2patch": vrifs2patch,
        "vrpatch2ifs": vrpatch2ifs, "vrplay": vrplay,
        "vrview": vrview,
        "class": class761, "isa": isa761,
        "isobject": isobject761,
        "properties": properties761,
        "methods": methods761, "get": get761,
        "set": set761, "isvalid": isvalid761,
        "eq": eq761, "ne": ne761, "delete": delete761,
        "copyobj": copyobj761,
        "getfield": getfield761,
        "setfield": setfield761, "nodes": nodes761,
        "close": close761, "view": view761,
        "interpolate": interpolate761,
    }
    ARITY_FIX = {"close": (-1, 1)}
    out = {}
    for nm, fn in OVERRIDES.items():
        out[nm] = (fn, ORIG_HELP[nm],
                   ARITY_FIX.get(nm, ORIG_ARITY[nm]),
                   ORIG_CAT.get(nm, cat))
    for nm, fn in NEW.items():
        out[nm] = (fn, HELP_NEW[nm], (-1, 1), cat)
    return out
