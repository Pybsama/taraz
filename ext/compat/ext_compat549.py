# -*- coding: utf-8 -*-
"""گام ۵۴۹ — رسیدگی به کاتالوگ D1 تا D8 هستهٔ SLAM لایدار گام ۵۴۶.

قراردادها و مثال‌ها از صفحه‌های رسمی MathWorks خوانده شد
(poseGraph3D و addRelativePose و nodeEstimates و
edgeNodePairs و copy و show گراف پوز؛ lidarscanmap و
addScan و detectLoopClosure و addLoopClosure و
deleteLoopClosure و poseGraph(scanMapObj)؛ مثال هرس
trimLoopClosures با struct("TruncationThreshold",0.5,
"MaxIterations",100) و poseGraphSolverOptions(
"g2o-levenberg-marquardt") و trimInfo.LoopClosuresToRemove؛
addScan لایدار SLAM که relPoseEst را در روش
'PhaseCorrelation' نادیده می‌گیرد؛ nodes و edges نام‌های
پیشین nodeEstimates و edgeNodePairs). ثبت با glob خودکار
ext_*.py است و این ماژول پس از ext_fuzz546 و
ext_compat545 بار می‌شود؛ overrideها برای حالت‌های
غیرSLAM به پیاده‌سازی پیشین واگذار می‌کنند و mr.py دست
نخورده است. شیءها struct نشانگردار SlamClass546 گام
۵۴۶‌اند.

D1 نیمه: هر هشت نام ساخته شد (poseGraph3D و
trimLoopClosures و poseGraphSolverOptions و lidarscanmap
و detectLoopClosure و addLoopClosure و deleteLoopClosure
و addLandmarkPose) و addRelativePose و addPointLandmark
و nodeEstimates و edgeNodePairs و edgeConstraints و
findEdgeID و removeEdges و edgeResidualErrors و
optimizePoseGraph برای گراف سه‌بعدی و poseGraph(scanMapObj)
و addScan نقشهٔ اسکن کار می‌کند. مانده‌های برچسب‌خورده:
پیش‌فرض‌های GridResolution و MaxLidarRange نقشهٔ اسکن و
پیش‌فرض‌های detectLoopClosure و trimLoopClosures در
صفحه‌های خوانده‌شده نیامد و مقدار این پیاده‌سازی است؛
ویژگی‌های جدولی lidarscanmap (ScanAttributes و
ConnectionAttributes و LoopClosureIDs) struct است نه
table؛ ترتیب بردار خطای سه‌بعدی [انتقال؛ چرخش] و
infoMat شش‌عضوی نشانهٔ نقطهٔ سه‌بعدی و صورت
addLandmarkPose (به قیاس addRelativePose) انتخاب این
پیاده‌سازی است؛ findPose و updateScanPoses ساخته نشد.
D2 پین می‌ماند: سازندهٔ بی‌پرانتز بدون تغییر mr.py ممکن
نیست. D3 پین می‌ماند: نحو متدی بدون تغییر mr.py ممکن
نیست و صورت تابعی کار می‌کند.
D4 نیمه: copy برای شیءهای SLAM ژرف است و show گراف و
SLAM و نقشهٔ اسکن گزینه‌های مستند را اعتبارسنجی می‌کند؛
رندر گرافیکی و خروجی axes ندارد.
D5 نیمه: ScanRegistrationMethod از گونهٔ
'PhaseCorrelation' با همبستگی فازی FFT روی شبکهٔ اشغال
(جست‌وجوی چرخش و قلهٔ انتقال) برآورد می‌شود و
relPoseEst طبق سند نادیده گرفته می‌شود؛ برآورد سپس بذر
تطبیق اسکن موجود است، نه پوز خام همبستگی فازی.
OptimizationFcn در صفحه‌های خوانده‌شده یافت نشد؛ اگر
کاربر آن را بنشاند، هنگام بهینه‌سازی بستن حلقه با گراف
پوز فراخوانده و خروجی‌اش نصب می‌شود (قرارداد این
پیاده‌سازی، برچسب‌خورده).
D6 نیمه: nodes و edges برای گراف پوز نام‌های پیشین
مستندند؛ edges برای بقیه واگذار می‌شود.
D7 نیمه: class و isa و isobject و fieldnames و
properties و disp برای شیءهای SLAM درست شد و نام مستعار
جهش را می‌بیند؛ حفاظت فقط‌خواندنی ویژگی‌ها و انتساب
ویژگی از راه alias در مفسر ممکن نیست و می‌ماند.
D8 جزئی: theta برابر ‎-pi در nodeEstimates به pi
برگردانده می‌شود؛ پیش‌فرض‌های وریفای‌نشدهٔ گام ۵۴۶
برچسب‌خورده سر جایشان‌اند و حدس زده نشدند.
"""


def register(H):
    import copy as _copy
    import math

    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    multi_out = H["multi_out"]
    name_value = H["name_value"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "ناوبری"
    CLS = "SlamClass546"
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_CAT = {}
    for _t, _ns in _mr._HELP_CATEGORIES:
        for _n in _ns:
            ORIG_CAT[_n] = _t

    SLAM_CLASSES = ("poseGraph", "poseGraph3D",
                    "lidarSLAM", "lidarscanmap",
                    "poseGraphSolverOptions")
    INFO21_DEFAULT = np.array(
        [1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0,
         1, 0, 0, 1, 0, 1], dtype=float)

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

    def arr_of(name, v, what, finite=True):
        if text_of(v) is not None \
                or isinstance(v, (StructArray, CellArray)):
            err(name, f"{what} ماتریس عددی باشد")
        a = as_array(v)
        if not isinstance(a, np.ndarray) or a.ndim != 2:
            err(name, f"{what} ماتریس عددی باشد")
        if np.iscomplexobj(a):
            if np.any(a.imag != 0):
                err(name, f"{what} حقیقی باشد")
            a = a.real
        a = a.astype(float)
        if finite and np.any(~np.isfinite(a)):
            err(name, f"{what} متناهی باشد")
        return a

    def vec(name, v, what, n):
        a = arr_of(name, v, what).ravel()
        if a.size != n:
            err(name, f"{what} بردار {n} عضوی باشد")
        return a

    def scalar_of(name, v, what, positive=False):
        a = arr_of(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر باشد")
        x = float(a.ravel()[0])
        if positive and x <= 0:
            err(name, f"{what} مثبت باشد")
        return x

    def wrap(th):
        return (th + math.pi) % (2 * math.pi) - math.pi

    def compose2(p, q):
        c, s = math.cos(p[2]), math.sin(p[2])
        return np.array([
            p[0] + c * q[0] - s * q[1],
            p[1] + s * q[0] + c * q[1],
            wrap(p[2] + q[2])])

    def relative2(p, q):
        d = q[:2] - p[:2]
        c, s = math.cos(p[2]), math.sin(p[2])
        return np.array([c * d[0] + s * d[1],
                         -s * d[0] + c * d[1],
                         wrap(q[2] - p[2])])

    # ---------- quaternion / SE(3) ----------
    def qnorm(q):
        n = float(np.linalg.norm(q))
        if n == 0:
            err("poseGraph3D", "کواترنیون ناصفر باشد")
        return np.asarray(q, dtype=float) / n

    def qmul(a, b):
        aw, ax, ay, az = a
        bw, bx, by, bz = b
        return np.array([
            aw * bw - ax * bx - ay * by - az * bz,
            aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw])

    def qconj(q):
        return np.array([q[0], -q[1], -q[2], -q[3]])

    def qrot(q):
        w, x, y, z = qnorm(q)
        return np.array([
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w),
             2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z),
             2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w),
             1 - 2 * (x * x + y * y)]])

    def quat_of_rotvec(rv):
        th = float(np.linalg.norm(rv))
        if th < 1e-14:
            return qnorm(np.array(
                [1.0, rv[0] / 2, rv[1] / 2, rv[2] / 2]))
        axis = rv / th
        return np.concatenate(
            [[math.cos(th / 2)], math.sin(th / 2) * axis])

    def rotvec_of_quat(q):
        q = qnorm(q)
        if q[0] < 0:
            q = -q
        s = float(np.linalg.norm(q[1:]))
        if s < 1e-14:
            return 2.0 * q[1:]
        th = 2 * math.atan2(s, q[0])
        return th * q[1:] / s

    def compose7(p, q):
        return np.concatenate([
            p[:3] + qrot(p[3:]) @ q[:3],
            qnorm(qmul(p[3:], q[3:]))])

    def relative7(p, q):
        return np.concatenate([
            qrot(p[3:]).T @ (q[:3] - p[:3]),
            qnorm(qmul(qconj(qnorm(p[3:])), q[3:]))])

    def compact_of(mat):
        mat = np.asarray(mat, dtype=float)
        n = mat.shape[0]
        return np.array([mat[i, j] for i in range(n)
                         for j in range(i, n)])

    def matrix_of_compact(c, n):
        mat = np.zeros((n, n))
        k = 0
        for i in range(n):
            for j in range(i, n):
                mat[i, j] = mat[j, i] = c[k]
                k += 1
        return mat

    def info_compact(name, v, n, default):
        if v is None:
            return np.array(default, dtype=float)
        a = arr_of(name, v, "infoMat").ravel()
        if a.size == 0:
            return np.array(default, dtype=float)
        want = n * (n + 1) // 2
        if a.size != want:
            err(name, f"infoMat {want} عضوی باشد")
        omega = matrix_of_compact(a, n)
        if np.min(np.linalg.eigvalsh(omega)) < -1e-9:
            err(name, "infoMat نیمه‌معین مثبت باشد")
        return a

    # ---------- generic least squares ----------
    def lm_solve(resid_vec, x0, max_iter=100):
        x = np.array(x0, dtype=float)
        if x.size == 0:
            r = resid_vec(x)
            return x, float(r @ r), 0
        r = resid_vec(x)
        cost = float(r @ r)
        lam = 1e-6
        iters = 0
        for iters in range(1, max_iter + 1):
            jac = np.zeros((len(r), len(x)))
            for j in range(len(x)):
                h = 1e-6 * max(1.0, abs(x[j]))
                xp = x.copy()
                xp[j] += h
                jac[:, j] = (resid_vec(xp) - r) / h
            step = None
            for _ in range(30):
                try:
                    dx = np.linalg.solve(
                        jac.T @ jac + lam * np.eye(len(x)),
                        -(jac.T @ r))
                except np.linalg.LinAlgError:
                    lam *= 10
                    continue
                rn = resid_vec(x + dx)
                cn = float(rn @ rn)
                if cn < cost:
                    step = (dx, rn, cn)
                    lam = max(lam / 3, 1e-12)
                    break
                lam *= 10
                if lam > 1e9:
                    break
            if step is None:
                break
            dx, r, new_cost = step
            x = x + dx
            done = abs(cost - new_cost) < 1e-12 * (1 + cost) \
                or np.linalg.norm(dx) < 1e-12
            cost = new_cost
            if done:
                break
        return x, cost, iters

    def whiten(omega, d):
        try:
            chol = np.linalg.cholesky(
                omega + 1e-12 * np.eye(len(d)))
            return chol.T @ d
        except np.linalg.LinAlgError:
            w, v = np.linalg.eigh(omega)
            return (v * np.sqrt(np.maximum(w, 0))).T @ d

    # ---------- 2-D graph helpers (existing fields) ----------
    def sync_pg2(f):
        nodes = f["Nodes546"]
        edges = f["Edges546"]
        loops = [i + 1 for i, e in enumerate(edges)
                 if e["loop"]]
        f["NumNodes"] = np.array([[float(len(nodes))]])
        f["NumEdges"] = np.array([[float(len(edges))]])
        f["NumLoopClosureEdges"] = np.array(
            [[float(len(loops))]])
        f["LoopClosureEdgeIDs"] = np.array(
            [loops], dtype=float) if loops \
            else np.zeros((1, 0))
        lm = [i + 1 for i, nd in enumerate(nodes)
              if nd["landmark"]]
        f["LandmarkNodeIDs"] = np.array(
            [lm], dtype=float) if lm else np.zeros((1, 0))

    def has_landmark_pose2(f):
        return any(e.get("landmarkPose549")
                   for e in f["Edges546"])

    def edge_error2(f, e, poses=None):
        nodes = f["Nodes546"]
        p = poses[e["from"] - 1] if poses is not None \
            else nodes[e["from"] - 1]["pose"]
        q = poses[e["to"] - 1] if poses is not None \
            else nodes[e["to"] - 1]["pose"]
        if e["landmark"] and not e.get("landmarkPose549"):
            d = q[:2] - p[:2]
            c, s = math.cos(p[2]), math.sin(p[2])
            return np.array([c * d[0] + s * d[1],
                             -s * d[0] + c * d[1]]) \
                - e["meas"][:2]
        d = relative2(p, q) - e["meas"]
        d[2] = wrap(d[2])
        return d

    def edge_omega2(e):
        if e["landmark"] and not e.get("landmarkPose549"):
            c = e["info"]
            return np.array([[c[0], c[2]], [c[2], c[1]]])
        return matrix_of_compact(e["info"], 3)

    def residuals2(f, poses=None):
        return [float(d @ edge_omega2(e) @ d)
                for e in f["Edges546"]
                for d in [edge_error2(f, e, poses)]]

    def optimize2(f, first_pose=None, ignore=(),
                  max_iter=100):
        nodes = f["Nodes546"]
        poses = [np.array(nd["pose"], dtype=float)
                 for nd in nodes]
        if first_pose is not None:
            poses[0] = np.array(first_pose, dtype=float)
        var = [(i, 2 if nd["landmark"]
                and not any(e.get("landmarkPose549")
                            and e["to"] == i + 1
                            for e in f["Edges546"])
                else 3)
               for i, nd in enumerate(nodes) if i > 0]
        if not var or not f["Edges546"]:
            total = sum(r for i, r in
                        enumerate(residuals2(f, poses), 1)
                        if i not in ignore)
            return poses, total, 0
        sizes = [s for _, s in var]
        offsets = np.cumsum([0] + sizes)

        def unpack(x):
            out = [np.array(p, dtype=float) for p in poses]
            for (i, s), off in zip(var, offsets):
                out[i][:s] = x[off:off + s]
                if s == 3:
                    out[i][2] = wrap(out[i][2])
            return out

        def resid_vec(x):
            ps = unpack(x)
            rows = []
            for i, e in enumerate(f["Edges546"], 1):
                if i in ignore:
                    continue
                rows.append(whiten(
                    edge_omega2(e), edge_error2(f, e, ps)))
            return np.concatenate(rows) if rows \
                else np.zeros(0)

        x0 = np.concatenate([poses[i][:s] for i, s in var])
        x, cost, iters = lm_solve(resid_vec, x0, max_iter)
        return unpack(x), cost, iters

    # ---------- 3-D pose graph ----------
    def sync_pg3(f):
        nodes = f["Nodes549"]
        edges = f["Edges549"]
        loops = [i + 1 for i, e in enumerate(edges)
                 if e["loop"]]
        f["NumNodes"] = np.array([[float(len(nodes))]])
        f["NumEdges"] = np.array([[float(len(edges))]])
        f["NumLoopClosureEdges"] = np.array(
            [[float(len(loops))]])
        f["LoopClosureEdgeIDs"] = np.array(
            [loops], dtype=float) if loops \
            else np.zeros((1, 0))
        lm = [i + 1 for i, nd in enumerate(nodes)
              if nd["kind"] != "pose"]
        f["LandmarkNodeIDs"] = np.array(
            [lm], dtype=float) if lm else np.zeros((1, 0))

    def make_pg3(max_edges=None, max_nodes=None):
        pg = struct_of([
            ("NumNodes", np.array([[1.0]])),
            ("NumEdges", np.array([[0.0]])),
            ("NumLoopClosureEdges", np.array([[0.0]])),
            ("LoopClosureEdgeIDs", np.zeros((1, 0))),
            ("LandmarkNodeIDs", np.zeros((1, 0))),
            ("Nodes549", [{"pose": np.array(
                [0., 0., 0., 1., 0., 0., 0.]),
                "kind": "pose"}]),
            ("Edges549", []),
            ("MaxNumEdges549", max_edges),
            ("MaxNumNodes549", max_nodes),
            (CLS, "poseGraph3D"),
        ])
        sync_pg3(fields_of(pg))
        return pg

    def pg3_of(name, v):
        if cls_of(v) != "poseGraph3D":
            err(name, "ورودی poseGraph3D باشد")
        return fields_of(v)

    def check_limits3(name, f, add_nodes=0, add_edges=0):
        mn = f.get("MaxNumNodes549")
        if mn is not None \
                and len(f["Nodes549"]) + add_nodes > mn:
            err(name, "شمار گره‌ها از MaxNumNodes گذشته است")
        me = f.get("MaxNumEdges549")
        if me is not None \
                and len(f["Edges549"]) + add_edges > me:
            err(name, "شمار یال‌ها از MaxNumEdges گذشته است")

    def node_id3(name, f, v, what, kinds=None):
        x = scalar_of(name, v, what)
        if x != int(x) or not 1 <= int(x) \
                <= len(f["Nodes549"]):
            err(name, f"{what} شناسهٔ گره موجود باشد")
        i = int(x)
        if kinds is not None \
                and f["Nodes549"][i - 1]["kind"] not in kinds:
            err(name, f"{what} گره از گونهٔ درست باشد")
        return i

    def last_pose_node3(f):
        for i in range(len(f["Nodes549"]), 0, -1):
            if f["Nodes549"][i - 1]["kind"] == "pose":
                return i
        err("poseGraph3D", "گرهٔ پوز در گراف نیست")

    def add_edge3(f, frm, to, meas, info, kind, loop):
        f["Edges549"].append({
            "from": frm, "to": to,
            "meas": np.array(meas, dtype=float),
            "info": np.array(info, dtype=float),
            "kind": kind, "loop": loop})
        sync_pg3(f)
        return len(f["Edges549"])

    def pose_graph_3d(it, a):
        name = "poseGraph3D"
        opts = name_value(name, list(a),
                          ["MaxNumEdges", "MaxNumNodes"]) \
            if a else {}
        limits = {}
        for key in ("MaxNumEdges", "MaxNumNodes"):
            if key in opts:
                x = scalar_of(name, opts[key], key)
                if x < 1 or x != int(x):
                    err(name, f"{key} صحیح مثبت باشد")
                limits[key] = int(x)
        return make_pg3(limits.get("MaxNumEdges"),
                        limits.get("MaxNumNodes"))

    def meas7(name, v):
        m = vec(name, v, "measurement", 7)
        m = np.array(m, dtype=float)
        m[3:] = qnorm(m[3:])
        return m

    def add_relative_pose3(it, a):
        name = "addRelativePose"
        if len(a) not in (2, 3, 4, 5):
            err(name, "addRelativePose(poseGraph3D,"
                "measurement[,infoMat,fromNodeID,"
                "toNodeID]) می‌خواهد")
        f = pg3_of(name, a[0])
        meas = meas7(name, a[1])
        info = info_compact(
            name, a[2] if len(a) >= 3 else None, 6,
            INFO21_DEFAULT)
        if len(a) <= 4:
            frm = node_id3(name, f, a[3], "fromNodeID",
                           kinds=("pose",)) \
                if len(a) == 4 else last_pose_node3(f)
            check_limits3(name, f, add_nodes=1, add_edges=1)
            pose = compose7(f["Nodes549"][frm - 1]["pose"],
                            meas)
            f["Nodes549"].append({"pose": pose,
                                  "kind": "pose"})
            to = len(f["Nodes549"])
            eid = add_edge3(f, frm, to, meas, info,
                            "pose", False)
        else:
            frm = node_id3(name, f, a[3], "fromNodeID",
                           kinds=("pose",))
            to = node_id3(name, f, a[4], "toNodeID",
                          kinds=("pose",))
            if frm == to:
                err(name, "fromNodeID و toNodeID متفاوت باشند")
            check_limits3(name, f, add_edges=1)
            eid = add_edge3(f, frm, to, meas, info, "pose",
                            abs(to - frm) > 1)
        return multi_out(it, [np.array([[frm, to]],
                                       dtype=float),
                              np.array([[float(eid)]])])

    def add_point_landmark3(it, a):
        name = "addPointLandmark"
        if len(a) not in (2, 3, 4, 5):
            err(name, "addPointLandmark(poseGraph3D,"
                "measurement[,infoMat,poseNodeID,"
                "pointNodeID]) می‌خواهد")
        f = pg3_of(name, a[0])
        meas3 = vec(name, a[1], "measurement", 3)
        # Six-element compact 3-by-3 information matrix:
        # implementation choice, not in the pages read.
        info3 = info_compact(
            name, a[2] if len(a) >= 3 else None, 3,
            [1, 0, 0, 1, 0, 1])
        omega6 = np.zeros((6, 6))
        omega6[:3, :3] = matrix_of_compact(info3, 3)
        info = compact_of(omega6)
        meas = np.concatenate([meas3, [np.nan] * 4])
        if len(a) <= 4:
            frm = node_id3(name, f, a[3], "poseNodeID",
                           kinds=("pose",)) \
                if len(a) == 4 else last_pose_node3(f)
            check_limits3(name, f, add_nodes=1, add_edges=1)
            base = f["Nodes549"][frm - 1]["pose"]
            xyz = base[:3] + qrot(base[3:]) @ meas3
            f["Nodes549"].append({
                "pose": np.concatenate([xyz, [np.nan] * 4]),
                "kind": "point"})
            to = len(f["Nodes549"])
        else:
            frm = node_id3(name, f, a[3], "poseNodeID",
                           kinds=("pose",))
            to = node_id3(name, f, a[4], "pointNodeID",
                          kinds=("point",))
            check_limits3(name, f, add_edges=1)
        eid = add_edge3(f, frm, to, meas, info, "point",
                        False)
        return multi_out(it, [np.array([[frm, to]],
                                       dtype=float),
                              np.array([[float(eid)]])])

    def id_list(name, v, upper, what):
        a = arr_of(name, v, what).ravel()
        if a.size == 0:
            err(name, f"{what} ناتهی باشد")
        if np.any(a != np.round(a)) \
                or np.any(a < 1) or np.any(a > upper):
            err(name, f"{what} شناسهٔ موجود باشد")
        return [int(x) for x in a]

    def node_estimates3(it, a):
        name = "nodeEstimates"
        if len(a) not in (1, 2):
            err(name, "nodeEstimates(poseGraph3D[,nodeIDs]) "
                "می‌خواهد")
        f = pg3_of(name, a[0])
        ids = id_list(name, a[1], len(f["Nodes549"]),
                      "nodeIDs") if len(a) == 2 \
            else list(range(1, len(f["Nodes549"]) + 1))
        return np.array([f["Nodes549"][i - 1]["pose"]
                         for i in ids], dtype=float)

    def edge_node_pairs3(it, a):
        name = "edgeNodePairs"
        if len(a) not in (1, 2):
            err(name, "edgeNodePairs(poseGraph3D[,edgeIDs]) "
                "می‌خواهد")
        f = pg3_of(name, a[0])
        ids = id_list(name, a[1], len(f["Edges549"]),
                      "edgeIDs") if len(a) == 2 \
            else list(range(1, len(f["Edges549"]) + 1))
        if not ids:
            return np.zeros((0, 2))
        return np.array([[f["Edges549"][i - 1]["from"],
                          f["Edges549"][i - 1]["to"]]
                         for i in ids], dtype=float)

    def edge_constraints3(it, a):
        name = "edgeConstraints"
        if len(a) not in (1, 2):
            err(name, "edgeConstraints(poseGraph3D"
                "[,edgeIDs]) می‌خواهد")
        f = pg3_of(name, a[0])
        ids = id_list(name, a[1], len(f["Edges549"]),
                      "edgeIDs") if len(a) == 2 \
            else list(range(1, len(f["Edges549"]) + 1))
        if not ids:
            return multi_out(it, [np.zeros((0, 7)),
                                  np.zeros((0, 21))])
        meas = np.array([f["Edges549"][i - 1]["meas"]
                         for i in ids], dtype=float)
        info = np.array([f["Edges549"][i - 1]["info"]
                         for i in ids], dtype=float)
        return multi_out(it, [meas, info])

    def find_edge_id3(it, a):
        name = "findEdgeID"
        if len(a) != 2:
            err(name, "findEdgeID(poseGraph3D,nodePairs) "
                "می‌خواهد")
        f = pg3_of(name, a[0])
        pairs = arr_of(name, a[1], "nodePairs")
        if pairs.size == 2:
            pairs = pairs.reshape(1, 2)
        if pairs.ndim != 2 or pairs.shape[1] != 2:
            err(name, "nodePairs ماتریس n-by-2 باشد")
        out = []
        for row in pairs:
            if np.any(row != np.round(row)):
                err(name, "nodePairs شناسهٔ صحیح باشد")
            for i, e in enumerate(f["Edges549"]):
                if e["from"] == int(row[0]) \
                        and e["to"] == int(row[1]):
                    out.append(float(i + 1))
        if not out:
            return np.zeros((1, 0))
        return np.array([out], dtype=float)

    def remove_edges3(it, a):
        name = "removeEdges"
        if len(a) != 2:
            err(name, "removeEdges(poseGraph3D,edgeIDs) "
                "می‌خواهد")
        f = pg3_of(name, a[0])
        ids = id_list(name, a[1], len(f["Edges549"]),
                      "edgeIDs")
        if len(set(ids)) != len(ids):
            err(name, "edgeIDs تکراری نباشد")
        for i in ids:
            e = f["Edges549"][i - 1]
            same = [x for x in f["Edges549"]
                    if x["from"] == e["from"]
                    and x["to"] == e["to"]]
            if not (e["loop"] or e["kind"] != "pose"
                    or len(same) > 1):
                err(name, "فقط یال بستن حلقه و نشانه و "
                    "تکراری برداشته می‌شود")
        drop = set(ids)
        f["Edges549"] = [e for i, e in
                         enumerate(f["Edges549"], 1)
                         if i not in drop]
        sync_pg3(f)
        return np.zeros((0, 0))

    def edge_error3(f, e, poses=None):
        nodes = f["Nodes549"]
        p = poses[e["from"] - 1] if poses is not None \
            else nodes[e["from"] - 1]["pose"]
        q = poses[e["to"] - 1] if poses is not None \
            else nodes[e["to"] - 1]["pose"]
        if e["kind"] == "point":
            pred = qrot(p[3:]).T @ (q[:3] - p[:3])
            return pred - e["meas"][:3]
        pred = relative7(p, q)
        err_t = pred[:3] - e["meas"][:3]
        err_r = rotvec_of_quat(qmul(
            qconj(qnorm(e["meas"][3:])), pred[3:]))
        return np.concatenate([err_t, err_r])

    def edge_omega3(e):
        omega = matrix_of_compact(e["info"], 6)
        return omega[:3, :3] if e["kind"] == "point" \
            else omega

    def residuals3(f, poses=None):
        return [float(d @ edge_omega3(e) @ d)
                for e in f["Edges549"]
                for d in [edge_error3(f, e, poses)]]

    def edge_residual_errors3(it, a):
        name = "edgeResidualErrors"
        if len(a) != 1:
            err(name, "edgeResidualErrors(poseGraph3D) "
                "می‌خواهد")
        f = pg3_of(name, a[0])
        out = residuals3(f)
        return np.array([out], dtype=float) if out \
            else np.zeros((1, 0))

    def optimize3(f, first_pose=None, ignore=(),
                  max_iter=100):
        nodes = f["Nodes549"]
        poses = [np.array(nd["pose"], dtype=float)
                 for nd in nodes]
        if first_pose is not None:
            poses[0] = np.array(first_pose, dtype=float)
            poses[0][3:] = qnorm(poses[0][3:])
        var = [(i, 3 if nd["kind"] == "point" else 6)
               for i, nd in enumerate(nodes) if i > 0]
        if not var or not f["Edges549"]:
            total = sum(r for i, r in
                        enumerate(residuals3(f, poses), 1)
                        if i not in ignore)
            return poses, total, 0
        sizes = [s for _, s in var]
        offsets = np.cumsum([0] + sizes)

        def unpack(x):
            out = [np.array(p, dtype=float) for p in poses]
            for (i, s), off in zip(var, offsets):
                seg = x[off:off + s]
                if s == 3:
                    out[i][:3] = seg
                else:
                    out[i][:3] = seg[:3]
                    out[i][3:] = qnorm(qmul(
                        quat_of_rotvec(seg[3:]),
                        poses[i][3:]))
            return out

        def resid_vec(x):
            ps = unpack(x)
            rows = []
            for i, e in enumerate(f["Edges549"], 1):
                if i in ignore:
                    continue
                rows.append(whiten(
                    edge_omega3(e), edge_error3(f, e, ps)))
            return np.concatenate(rows) if rows \
                else np.zeros(0)

        x0 = np.concatenate([
            poses[i][:3] if s == 3
            else np.concatenate([poses[i][:3], np.zeros(3)])
            for i, s in var])
        x, cost, iters = lm_solve(resid_vec, x0, max_iter)
        return unpack(x), cost, iters

    def parse_optimize_opts(name, rest, first_len):
        solver = None
        if rest and text_of(rest[0]) is not None:
            solver = text_arg(name, rest[0], "solver")
            if solver not in ("builtin-trust-region",
                              "g2o-levenberg-marquardt"):
                err(name, "solver از builtin-trust-region و "
                    "g2o-levenberg-marquardt باشد")
            rest = rest[1:]
        opts = name_value(name, rest, [
            "MaxIterations", "MaxTime",
            "GradientTolerance", "FunctionTolerance",
            "StepTolerance", "InitialTrustRegionRadius",
            "VerboseOutput", "LoopClosuresToIgnore",
            "FirstNodePose"]) if rest else {}
        max_iter = 100
        if "MaxIterations" in opts:
            x = scalar_of(name, opts["MaxIterations"],
                          "MaxIterations", positive=True)
            if x != int(x):
                err(name, "MaxIterations صحیح مثبت باشد")
            max_iter = int(x)
        for key in ("MaxTime", "GradientTolerance",
                    "FunctionTolerance", "StepTolerance",
                    "InitialTrustRegionRadius"):
            if key in opts:
                scalar_of(name, opts[key], key,
                          positive=True)
        if "VerboseOutput" in opts:
            t = text_of(opts["VerboseOutput"])
            if t is None or t not in ("off", "on"):
                err(name, "VerboseOutput از off و on باشد")
        first = None
        if "FirstNodePose" in opts:
            first = vec(name, opts["FirstNodePose"],
                        "FirstNodePose", first_len)
        return opts, max_iter, first

    def optimize_pose_graph3(it, a):
        name = "optimizePoseGraph"
        f = pg3_of(name, a[0])
        opts, max_iter, first = parse_optimize_opts(
            name, list(a[1:]), 7)
        ignore = ()
        if "LoopClosuresToIgnore" in opts:
            v = opts["LoopClosuresToIgnore"]
            arr = arr_of(name, v,
                         "LoopClosuresToIgnore").ravel()
            if arr.size:
                ignore = tuple(id_list(
                    name, v, len(f["Edges549"]),
                    "LoopClosuresToIgnore"))
        poses, residual, iters = optimize3(
            f, first_pose=first, ignore=ignore,
            max_iter=max_iter)
        updated = _copy.deepcopy(a[0])
        g = fields_of(updated)
        for nd, pose in zip(g["Nodes549"], poses):
            nd["pose"] = np.array(pose, dtype=float)
        sync_pg3(g)
        info = struct_of([
            ("Iterations", np.array([[float(iters)]])),
            ("ResidualError",
             np.array([[float(residual)]])),
            ("ExitFlag", np.array([[1.0]])),
        ])
        return multi_out(it, [updated, info])

    # ---------- addLandmarkPose ----------
    def add_landmark_pose(it, a):
        name = "addLandmarkPose"
        if len(a) not in (2, 3, 4, 5):
            err(name, "addLandmarkPose(poseGraph,"
                "measurement[,infoMat,fromNodeID,"
                "toNodeID]) می‌خواهد")
        cls = cls_of(a[0])
        if cls == "poseGraph3D":
            f = fields_of(a[0])
            meas = meas7(name, a[1])
            info = info_compact(
                name, a[2] if len(a) >= 3 else None, 6,
                INFO21_DEFAULT)
            if len(a) <= 4:
                frm = node_id3(name, f, a[3], "fromNodeID",
                               kinds=("pose",)) \
                    if len(a) == 4 else last_pose_node3(f)
                check_limits3(name, f, add_nodes=1,
                              add_edges=1)
                pose = compose7(
                    f["Nodes549"][frm - 1]["pose"], meas)
                f["Nodes549"].append(
                    {"pose": pose, "kind": "landmarkPose"})
                to = len(f["Nodes549"])
            else:
                frm = node_id3(name, f, a[3], "fromNodeID",
                               kinds=("pose",))
                to = node_id3(name, f, a[4], "toNodeID",
                              kinds=("landmarkPose",))
                check_limits3(name, f, add_edges=1)
            eid = add_edge3(f, frm, to, meas, info,
                            "landmarkPose", False)
            return multi_out(it, [
                np.array([[frm, to]], dtype=float),
                np.array([[float(eid)]])])
        if cls != "poseGraph":
            err(name, "ورودی poseGraph یا poseGraph3D باشد")
        f = fields_of(a[0])
        meas = vec(name, a[1], "measurement", 3)
        info = info_compact(
            name, a[2] if len(a) >= 3 else None, 3,
            [1, 0, 0, 1, 0, 1])
        nodes = f["Nodes546"]
        if len(a) <= 4:
            if len(a) == 4:
                x = scalar_of(name, a[3], "fromNodeID")
                if x != int(x) or not 1 <= int(x) \
                        <= len(nodes) \
                        or nodes[int(x) - 1]["landmark"]:
                    err(name, "fromNodeID گرهٔ پوز موجود باشد")
                frm = int(x)
            else:
                frm = next(
                    (i for i in range(len(nodes), 0, -1)
                     if not nodes[i - 1]["landmark"]), None)
                if frm is None:
                    err(name, "گرهٔ پوز در گراف نیست")
            pose = compose2(nodes[frm - 1]["pose"], meas)
            nodes.append({"pose": pose, "landmark": True})
            to = len(nodes)
        else:
            x = scalar_of(name, a[3], "fromNodeID")
            y = scalar_of(name, a[4], "toNodeID")
            if x != int(x) or not 1 <= int(x) <= len(nodes) \
                    or nodes[int(x) - 1]["landmark"]:
                err(name, "fromNodeID گرهٔ پوز موجود باشد")
            if y != int(y) or not 1 <= int(y) <= len(nodes) \
                    or not nodes[int(y) - 1]["landmark"]:
                err(name, "toNodeID گرهٔ نشانه موجود باشد")
            frm, to = int(x), int(y)
        f["Edges546"].append({
            "from": frm, "to": to,
            "meas": np.array(meas, dtype=float),
            "info": np.array(info, dtype=float),
            "landmark": True, "loop": False,
            "landmarkPose549": True})
        sync_pg2(f)
        return multi_out(it, [
            np.array([[frm, to]], dtype=float),
            np.array([[float(len(f["Edges546"]))]])])

    # ---------- poseGraphSolverOptions / trim ----------
    def pose_graph_solver_options(it, a):
        name = "poseGraphSolverOptions"
        rest = list(a)
        solver = "builtin-trust-region"
        if rest and text_of(rest[0]) is not None \
                and not (len(rest) >= 2 and text_of(rest[0])
                         in ("MaxIterations", "MaxTime",
                             "GradientTolerance",
                             "FunctionTolerance",
                             "StepTolerance",
                             "InitialTrustRegionRadius",
                             "VerboseOutput")):
            solver = text_arg(name, rest[0], "solver")
            if solver not in ("builtin-trust-region",
                              "g2o-levenberg-marquardt"):
                err(name, "solver از builtin-trust-region و "
                    "g2o-levenberg-marquardt باشد")
            rest = rest[1:]
        opts = name_value(name, rest, [
            "MaxIterations", "MaxTime",
            "GradientTolerance", "FunctionTolerance",
            "StepTolerance", "InitialTrustRegionRadius",
            "VerboseOutput"]) if rest else {}
        # Defaults are the documented optimizePoseGraph
        # defaults; the options-object page was not read.
        vals = {
            "MaxIterations": 300.0, "MaxTime": 500.0,
            "GradientTolerance": 0.5e-8,
            "FunctionTolerance": 1e-8,
            "StepTolerance": 1e-12,
            "InitialTrustRegionRadius": 100.0,
        }
        for key in vals:
            if key in opts:
                x = scalar_of(name, opts[key], key,
                              positive=True)
                if key == "MaxIterations" and x != int(x):
                    err(name, "MaxIterations صحیح مثبت باشد")
                vals[key] = x
        verbose = "off"
        if "VerboseOutput" in opts:
            verbose = text_of(opts["VerboseOutput"])
            if verbose not in ("off", "on"):
                err(name, "VerboseOutput از off و on باشد")
        pairs = [("Solver", solver)]
        pairs += [(k, np.array([[vals[k]]])) for k in (
            "MaxIterations", "MaxTime",
            "GradientTolerance", "FunctionTolerance",
            "StepTolerance", "InitialTrustRegionRadius")]
        pairs.append(("VerboseOutput", verbose))
        pairs.append((CLS, "poseGraphSolverOptions"))
        return struct_of(pairs)

    def trim_loop_closures(it, a):
        name = "trimLoopClosures"
        if len(a) not in (1, 2, 3):
            err(name, "trimLoopClosures(poseGraph"
                "[,trimParams[,solverOptions]]) می‌خواهد")
        cls = cls_of(a[0])
        if cls not in ("poseGraph", "poseGraph3D"):
            err(name, "ورودی poseGraph یا poseGraph3D باشد")
        # Defaults are this implementation's choice; the
        # documented example always passes trimParams.
        threshold = 1.0
        max_trim = 100
        if len(a) >= 2:
            pf = fields_of(a[1])
            if pf is None:
                err(name, "trimParams ساختار باشد")
            if "TruncationThreshold" in pf:
                threshold = scalar_of(
                    name, pf["TruncationThreshold"],
                    "TruncationThreshold")
                if threshold < 0:
                    err(name, "TruncationThreshold نامنفی باشد")
            if "MaxIterations" in pf:
                x = scalar_of(name, pf["MaxIterations"],
                              "MaxIterations", positive=True)
                if x != int(x):
                    err(name, "MaxIterations صحیح مثبت باشد")
                max_trim = int(x)
        max_iter = 100
        if len(a) == 3:
            if cls_of(a[2]) != "poseGraphSolverOptions":
                err(name, "solverOptions از گونهٔ "
                    "poseGraphSolverOptions باشد")
            sf = fields_of(a[2])
            max_iter = int(float(np.asarray(
                sf["MaxIterations"]).ravel()[0]))
        work = _copy.deepcopy(a[0])
        f = fields_of(work)
        edges_key = "Edges549" if cls == "poseGraph3D" \
            else "Edges546"
        nodes_key = "Nodes549" if cls == "poseGraph3D" \
            else "Nodes546"
        orig_ids = list(range(1, len(f[edges_key]) + 1))
        removed = []
        residual = 0.0
        iters_done = 0
        for iters_done in range(1, max_trim + 1):
            if cls == "poseGraph3D":
                poses, residual, _ = optimize3(
                    f, max_iter=max_iter)
                res = residuals3(f, poses)
            else:
                poses, residual, _ = optimize2(
                    f, max_iter=max_iter)
                res = residuals2(f, poses)
            worst = None
            for i, e in enumerate(f[edges_key]):
                if e["loop"] and res[i] > threshold and (
                        worst is None
                        or res[i] > res[worst]):
                    worst = i
            if worst is None:
                break
            removed.append(float(orig_ids[worst]))
            del f[edges_key][worst]
            del orig_ids[worst]
        else:
            poses = None
        if cls == "poseGraph3D":
            poses, residual, _ = optimize3(
                f, max_iter=max_iter)
        else:
            poses, residual, _ = optimize2(
                f, max_iter=max_iter)
        for nd, pose in zip(f[nodes_key], poses):
            nd["pose"] = np.array(pose, dtype=float)
        if cls == "poseGraph3D":
            sync_pg3(f)
        else:
            sync_pg2(f)
        trim_info = struct_of([
            ("LoopClosuresToRemove",
             np.array([removed], dtype=float) if removed
             else np.zeros((1, 0))),
        ])
        debug_info = struct_of([
            ("Iterations", np.array([[float(iters_done)]])),
            ("ResidualError",
             np.array([[float(residual)]])),
        ])
        return multi_out(it, [work, trim_info, debug_info])

    # ---------- scan matching helpers ----------
    def scan_points(name, v, max_range=None):
        f = fields_of(v)
        if f is None or f.get("LidarScanClass") \
                != "lidarScan":
            err(name, "ورودی lidarScan باشد")
        ranges = np.asarray(f["Ranges"], dtype=float).ravel()
        angles = np.asarray(f["Angles"], dtype=float).ravel()
        ok = np.isfinite(ranges) & np.isfinite(angles) \
            & (ranges > 0)
        if max_range is not None:
            ok &= ranges < max_range
        ranges, angles = ranges[ok], angles[ok]
        return np.column_stack([ranges * np.cos(angles),
                                ranges * np.sin(angles)])

    def transform_pts(pts, pose):
        c, s = math.cos(pose[2]), math.sin(pose[2])
        rot = np.array([[c, -s], [s, c]])
        return pts @ rot.T + pose[:2]

    def nn_dist(pts, ref):
        d = np.sqrt(((pts[:, None, :] - ref[None, :, :])
                     ** 2).sum(axis=2))
        idx = np.argmin(d, axis=1)
        return d[np.arange(len(pts)), idx], idx

    def match_score(curr, ref, pose, sigma):
        if not len(curr) or not len(ref):
            return 0.0
        d, _ = nn_dist(transform_pts(curr, pose), ref)
        return float(np.sum(np.exp(
            -d ** 2 / (2 * sigma ** 2))))

    def icp(curr, ref, init, max_iter=400):
        pose = np.array(init, dtype=float)
        for _ in range(max_iter):
            moved = transform_pts(curr, pose)
            _, idx = nn_dist(moved, ref)
            target = ref[idx]
            cm, ct = moved.mean(axis=0), target.mean(axis=0)
            u, _, vt = np.linalg.svd(
                (moved - cm).T @ (target - ct))
            rot = vt.T @ u.T
            if np.linalg.det(rot) < 0:
                vt[-1] *= -1
                rot = vt.T @ u.T
            dth = math.atan2(rot[1, 0], rot[0, 0])
            trans = ct - rot @ cm
            delta = np.array([trans[0], trans[1], dth])
            pose = compose2(delta, pose)
            if np.linalg.norm(delta[:2]) < 1e-10 \
                    and abs(dth) < 1e-10:
                break
        return pose

    # ---------- lidarscanmap ----------
    def sync_scan_map(f):
        scans = f["Scans549"]
        poses = f["Poses549"]
        conns = f["Connections549"]
        loops = [c for c in conns if c["loop"]]
        f["NumScans"] = np.array([[float(len(scans))]])
        f["NumConnections"] = np.array(
            [[float(len(conns))]])
        f["NumLoopClosures"] = np.array(
            [[float(len(loops))]])
        f["ScanAttributes"] = struct_of([
            ("ScanID", np.arange(
                1, len(scans) + 1, dtype=float).reshape(-1, 1)),
            ("LidarScan", CellArray(
                [[s] for s in scans]) if scans
             else CellArray([])),
            ("AbsolutePose",
             np.array(poses, dtype=float) if poses
             else np.zeros((0, 3))),
        ])
        f["ConnectionAttributes"] = struct_of([
            ("FromScanID", np.array(
                [[c["from"]] for c in conns], dtype=float)
             if conns else np.zeros((0, 1))),
            ("ToScanID", np.array(
                [[c["to"]] for c in conns], dtype=float)
             if conns else np.zeros((0, 1))),
            ("RelativePose",
             np.array([c["rel"] for c in conns],
                      dtype=float) if conns
             else np.zeros((0, 3))),
            ("InformationMatrix", CellArray(
                [[c["info"]] for c in conns]) if conns
             else CellArray([])),
        ])
        f["LoopClosureIDs"] = struct_of([
            ("FromScanID", np.array(
                [[c["from"]] for c in loops], dtype=float)
             if loops else np.zeros((0, 1))),
            ("ToScanID", np.array(
                [[c["to"]] for c in loops], dtype=float)
             if loops else np.zeros((0, 1))),
        ])

    def make_scan_map(resolution=20.0, max_range=8.0):
        # Default values are this implementation's choice
        # (the documented example values); the creation
        # page read did not state the defaults.
        obj = struct_of([
            ("ScanAttributes", None),
            ("ConnectionAttributes", None),
            ("LoopClosureIDs", None),
            ("NumScans", np.array([[0.0]])),
            ("NumConnections", np.array([[0.0]])),
            ("NumLoopClosures", np.array([[0.0]])),
            ("GridResolution",
             np.array([[float(resolution)]])),
            ("MaxLidarRange",
             np.array([[float(max_range)]])),
            ("Scans549", []),
            ("Poses549", []),
            ("Connections549", []),
            (CLS, "lidarscanmap"),
        ])
        sync_scan_map(fields_of(obj))
        return obj

    def scan_map_of(name, v):
        if cls_of(v) != "lidarscanmap":
            err(name, "ورودی lidarscanmap باشد")
        return fields_of(v)

    def lidar_scan_map(it, a):
        name = "lidarscanmap"
        if len(a) not in (0, 1, 2):
            err(name, "lidarscanmap([gridResolution"
                "[,maxLidarRange]]) می‌خواهد")
        resolution = scalar_of(name, a[0], "gridResolution",
                               positive=True) if a else 20.0
        max_range = scalar_of(name, a[1], "maxLidarRange",
                              positive=True) \
            if len(a) == 2 else 8.0
        return make_scan_map(resolution, max_range)

    def add_scan_map(it, a):
        name = "addScan"
        if len(a) < 2:
            err(name, "addScan(scanMapObj,currScan) می‌خواهد")
        f = scan_map_of(name, a[0])
        scan_f = fields_of(a[1])
        if scan_f is None or scan_f.get("LidarScanClass") \
                != "lidarScan":
            err(name, "currScan از گونهٔ lidarScan باشد")
        rest = list(a[2:])
        rel_given = None
        if rest and text_of(rest[0]) is None:
            rel_given = vec(name, rest[0], "relPose", 3)
            rest = rest[1:]
        opts = name_value(name, rest, [
            "RelPoseEstimate", "PoseTolerance",
            "InformationMatrix", "MovementThreshold",
            "ScanID"]) if rest else {}
        if rel_given is not None and (
                "RelPoseEstimate" in opts
                or "PoseTolerance" in opts):
            err(name, "RelPoseEstimate و PoseTolerance فقط "
                "بی relPose به کار می‌رود")
        info = np.eye(3)
        if "InformationMatrix" in opts:
            info = arr_of(name, opts["InformationMatrix"],
                          "InformationMatrix")
            if info.shape != (3, 3):
                err(name, "InformationMatrix ماتریس 3-by-3 باشد")
            if np.min(np.linalg.eigvalsh(
                    (info + info.T) / 2)) <= 0:
                err(name, "InformationMatrix معین مثبت باشد")
        scans = f["Scans549"]
        poses = f["Poses549"]
        max_range = float(np.asarray(
            f["MaxLidarRange"]).ravel()[0])
        if not scans:
            if "ScanID" in opts:
                err(name, "ScanID فقط وقتی نقشه اسکن دارد")
            scans.append(a[1])
            poses.append(np.zeros(3))
            sync_scan_map(f)
            return np.array([[True]])
        ref_id = len(scans)
        if "ScanID" in opts:
            x = scalar_of(name, opts["ScanID"], "ScanID")
            if x != int(x) or not 1 <= int(x) <= len(scans):
                err(name, "ScanID شناسهٔ اسکن موجود باشد")
            ref_id = int(x)
        if rel_given is not None:
            rel = np.array(rel_given, dtype=float)
        else:
            curr = scan_points(name, a[1], max_range)
            ref = scan_points(name, scans[ref_id - 1],
                              max_range)
            if not len(curr) or not len(ref):
                err(name, "اسکن نقطهٔ معتبر ندارد")
            init = vec(name, opts["RelPoseEstimate"],
                       "RelPoseEstimate", 3) \
                if "RelPoseEstimate" in opts else np.zeros(3)
            rel = icp(curr, ref, init)
            if "RelPoseEstimate" in opts:
                tol = vec(name, opts["PoseTolerance"],
                          "PoseTolerance", 3) \
                    if "PoseTolerance" in opts else np.array(
                        [max_range / 2, max_range / 2,
                         math.pi / 2])
                dev = np.abs(rel - init)
                dev[2] = abs(wrap(rel[2] - init[2]))
                if np.any(dev > tol):
                    return np.array([[False]])
        if "MovementThreshold" in opts:
            thr = vec(name, opts["MovementThreshold"],
                      "MovementThreshold", 2)
            if np.any(thr < 0):
                err(name, "MovementThreshold نامنفی باشد")
            # Documented: added only when the change
            # exceeds both threshold values.
            if not (math.hypot(rel[0], rel[1]) > thr[0]
                    and abs(wrap(rel[2])) > thr[1]):
                return np.array([[False]])
        pose = compose2(poses[ref_id - 1], rel)
        scans.append(a[1])
        poses.append(pose)
        f["Connections549"].append({
            "from": ref_id, "to": len(scans),
            "rel": np.array(rel, dtype=float),
            "info": np.array(info, dtype=float),
            "loop": False})
        sync_scan_map(f)
        return np.array([[True]])

    def detect_loop_closure(it, a):
        name = "detectLoopClosure"
        if not a:
            err(name, "detectLoopClosure(scanMapObj) می‌خواهد")
        f = scan_map_of(name, a[0])
        opts = name_value(name, list(a[1:]), [
            "SearchRadius", "MatchThreshold",
            "NumExcludeViews", "NumMatches"]) \
            if len(a) > 1 else {}
        # Defaults are this implementation's choice; the
        # page read did not state them.
        radius = scalar_of(name, opts["SearchRadius"],
                           "SearchRadius", positive=True) \
            if "SearchRadius" in opts else 8.0
        threshold = scalar_of(name, opts["MatchThreshold"],
                              "MatchThreshold",
                              positive=True) \
            if "MatchThreshold" in opts else 100.0
        exclude = 10
        if "NumExcludeViews" in opts:
            x = scalar_of(name, opts["NumExcludeViews"],
                          "NumExcludeViews", positive=True)
            if x != int(x):
                err(name, "NumExcludeViews صحیح مثبت باشد")
            exclude = int(x)
        num_matches = 1
        if "NumMatches" in opts:
            x = scalar_of(name, opts["NumMatches"],
                          "NumMatches", positive=True)
            if x != int(x):
                err(name, "NumMatches صحیح مثبت باشد")
            num_matches = int(x)
        scans = f["Scans549"]
        poses = f["Poses549"]
        empty = multi_out(it, [np.zeros((0, 3)),
                               np.zeros((1, 0)),
                               np.zeros((1, 0))])
        if len(scans) < 2:
            return empty
        max_range = float(np.asarray(
            f["MaxLidarRange"]).ravel()[0])
        resolution = float(np.asarray(
            f["GridResolution"]).ravel()[0])
        curr = scan_points(name, scans[-1], max_range)
        if not len(curr):
            err(name, "اسکن نقطهٔ معتبر ندارد")
        sigma = 1.0 / max(resolution, 1.0)
        found = []
        last_id = len(scans)
        for cand in range(1, last_id - exclude + 1):
            dist = float(np.linalg.norm(
                poses[cand - 1][:2] - poses[-1][:2]))
            if dist > radius:
                continue
            ref = scan_points(name, scans[cand - 1],
                              max_range)
            if not len(ref):
                continue
            init = relative2(poses[cand - 1], poses[-1])
            rel = icp(curr, ref, init)
            score = match_score(curr, ref, rel, sigma)
            if score > threshold:
                found.append((score, dist, cand, rel))
        if not found:
            return empty
        found.sort(key=lambda t: (-t[0], t[1]))
        found = found[:num_matches]
        return multi_out(it, [
            np.array([t[3] for t in found], dtype=float),
            np.array([[float(t[2]) for t in found]]),
            np.array([[t[0] for t in found]]),
        ])

    def scan_id_vec(name, v, upper, what):
        a = arr_of(name, v, what).ravel()
        if a.size == 0 or np.any(a != np.round(a)) \
                or np.any(a < 1) or np.any(a > upper):
            err(name, f"{what} شناسهٔ اسکن موجود باشد")
        return [int(x) for x in a]

    def add_loop_closure(it, a):
        name = "addLoopClosure"
        if len(a) not in (4, 5):
            err(name, "addLoopClosure(scanMapObj,fromScanID,"
                "toScanID,relPose[,informationMatrix]) "
                "می‌خواهد")
        f = scan_map_of(name, a[0])
        n = len(f["Scans549"])
        from_ids = scan_id_vec(name, a[1], n, "fromScanID")
        to_ids = scan_id_vec(name, a[2], n, "toScanID")
        rel = arr_of(name, a[3], "relPose")
        if rel.size == 3:
            rel = rel.reshape(1, 3)
        if rel.ndim != 2 or rel.shape[1] != 3:
            err(name, "relPose ماتریس M-by-3 باشد")
        m = rel.shape[0]
        if len(from_ids) != m or len(to_ids) != m:
            err(name, "شمار شناسه‌ها و ردیف‌های relPose "
                "برابر باشد")
        infos = [np.eye(3) for _ in range(m)]
        if len(a) == 5:
            cell = a[4]
            if isinstance(cell, CellArray):
                flat = [x for row in cell.data for x in row]
                if len(flat) != m:
                    err(name, "informationMatrix سلول "
                        "M عضوی باشد")
                infos = []
                for x in flat:
                    mat = arr_of(name, x,
                                 "informationMatrix")
                    if mat.shape != (3, 3):
                        err(name, "informationMatrix ماتریس "
                            "3-by-3 باشد")
                    infos.append(mat)
            else:
                mat = arr_of(name, cell, "informationMatrix")
                if mat.shape != (3, 3) or m != 1:
                    err(name, "informationMatrix سلول "
                        "M عضوی باشد")
                infos = [mat]
        for frm, to, row, info in zip(
                from_ids, to_ids, rel, infos):
            if frm == to:
                err(name, "fromScanID و toScanID متفاوت باشند")
            f["Connections549"].append({
                "from": frm, "to": to,
                "rel": np.array(row, dtype=float),
                "info": np.array(info, dtype=float),
                "loop": True})
        sync_scan_map(f)
        return np.zeros((0, 0))

    def delete_loop_closure(it, a):
        name = "deleteLoopClosure"
        if len(a) != 3:
            err(name, "deleteLoopClosure(scanMapObj,"
                "fromScanID,toScanID) می‌خواهد")
        f = scan_map_of(name, a[0])
        n = len(f["Scans549"])
        from_ids = scan_id_vec(name, a[1], n, "fromScanID")
        to_ids = scan_id_vec(name, a[2], n, "toScanID")
        if len(from_ids) != len(to_ids):
            err(name, "شمار شناسه‌های دو سو برابر باشد")
        for frm, to in zip(from_ids, to_ids):
            hit = next(
                (i for i, c in enumerate(f["Connections549"])
                 if c["loop"] and c["from"] == frm
                 and c["to"] == to), None)
            if hit is None:
                err(name, "بستن حلقهٔ موجودی میان این دو "
                    "اسکن نیست")
            del f["Connections549"][hit]
        sync_scan_map(f)
        return np.zeros((0, 0))

    def pose_graph_from_map(scan_map):
        f = fields_of(scan_map)
        pg = ORIG["poseGraph"](None, [])
        g = fields_of(pg)
        poses = f["Poses549"]
        if poses:
            g["Nodes546"] = [
                {"pose": np.array(p, dtype=float),
                 "landmark": False} for p in poses]
            g["Edges546"] = [{
                "from": c["from"], "to": c["to"],
                "meas": np.array(c["rel"], dtype=float),
                "info": compact_of(c["info"]),
                "landmark": False,
                "loop": bool(c["loop"]
                             or abs(c["to"] - c["from"]) > 1),
            } for c in f["Connections549"]]
        sync_pg2(g)
        return pg

    # ---------- phase correlation (D5) ----------
    def phase_correlation_pose(curr, ref, resolution,
                               max_range):
        cell = max(1.0 / max(resolution, 1.0),
                   2 * max_range / 256.0)
        half = max_range
        n = int(math.ceil(2 * half / cell))
        if n % 2:
            n += 1

        def raster(pts):
            grid = np.zeros((n, n))
            ij = np.floor((pts + half) / cell).astype(int)
            ok = (ij[:, 0] >= 0) & (ij[:, 0] < n) \
                & (ij[:, 1] >= 0) & (ij[:, 1] < n)
            grid[ij[ok, 1], ij[ok, 0]] = 1.0
            return grid

        f_ref = np.fft.fft2(raster(ref))

        def best_shift(theta):
            c, s = math.cos(theta), math.sin(theta)
            rot = np.array([[c, -s], [s, c]])
            f_curr = np.fft.fft2(raster(curr @ rot.T))
            cross = f_ref * np.conj(f_curr)
            cross = cross / np.maximum(np.abs(cross),
                                       1e-12)
            corr = np.fft.ifft2(cross).real
            iy, ix = np.unravel_index(
                int(np.argmax(corr)), corr.shape)
            if ix > n // 2:
                ix -= n
            if iy > n // 2:
                iy -= n
            return float(corr.max()), ix * cell, iy * cell

        theta, step = 0.0, 0.02
        lo, hi = -0.6, 0.6
        best = None
        for _ in range(3):
            cand = np.arange(lo, hi + step / 2, step)
            for th in cand:
                score, dx, dy = best_shift(float(th))
                if best is None or score > best[0]:
                    best = (score, dx, dy, float(th))
            theta = best[3]
            lo, hi = theta - step, theta + step
            step /= 10.0
        return np.array([best[1], best[2], best[3]])

    def add_scan549(it, a):
        name = "addScan"
        if a and cls_of(a[0]) == "lidarscanmap":
            return add_scan_map(it, a)
        if not a or cls_of(a[0]) != "lidarSLAM":
            return ORIG["addScan"](it, a)
        f = fields_of(a[0])
        method = f.get("ScanRegistrationMethod")
        optim_fcn = f.get("OptimizationFcn")
        if method != "PhaseCorrelation" \
                and optim_fcn is None:
            return ORIG["addScan"](it, a)
        args = list(a)
        if method == "PhaseCorrelation":
            scans = f.get("Scans546") or []
            if scans and len(a) >= 2:
                max_range = float(np.asarray(
                    f.get("MaxLidarRange", 8.0)).ravel()[0])
                resolution = float(np.asarray(
                    f.get("MapResolution", 20.0)).ravel()[0])
                curr = scan_points(name, a[1], max_range)
                prev = scan_points(name, scans[-1],
                                   max_range)
                if len(curr) and len(prev):
                    rel = phase_correlation_pose(
                        curr, prev, resolution, max_range)
                    # relPoseEst is documented as ignored
                    # under PhaseCorrelation; the phase-
                    # correlation estimate seeds the
                    # existing scan matching instead.
                    args = [a[0], a[1], rel.reshape(1, 3)]
            f["ScanRegistrationMethod"] = "BranchAndBound"
        try:
            it._nout_stack.append(3)
            try:
                outs = ORIG["addScan"](it, args)
            finally:
                it._nout_stack.pop()
        finally:
            if method == "PhaseCorrelation":
                f["ScanRegistrationMethod"] = \
                    "PhaseCorrelation"
        outs = list(outs)
        if optim_fcn is not None:
            optim_info = fields_of(outs[2]) \
                if len(outs) >= 3 else None
            performed = optim_info is not None and bool(
                np.asarray(optim_info.get(
                    "IsPerformed", False)).ravel()[0])
            if performed:
                # OptimizationFcn was not found in the
                # pages read; this contract (called with
                # the pose graph, returned graph installed)
                # is this implementation's choice.
                updated = it.call_handle(
                    optim_fcn, [f["PoseGraph"]], 1)
                if cls_of(updated) != "poseGraph":
                    err(name, "OptimizationFcn باید poseGraph "
                        "برگرداند")
                f["PoseGraph"] = updated
        return multi_out(it, outs)

    # ---------- object semantics (D4/D7) ----------
    def public_fields(obj):
        f = fields_of(obj)
        names = [k for k in obj.fields
                 if not k.endswith("546")
                 and not k.endswith("549")
                 and k != CLS]
        for k in f:
            if k not in names and not k.endswith("546") \
                    and not k.endswith("549") and k != CLS:
                names.append(k)
        return names

    def sync_object(obj):
        cls = cls_of(obj)
        f = fields_of(obj)
        if cls == "poseGraph":
            sync_pg2(f)
        elif cls == "poseGraph3D":
            sync_pg3(f)
        elif cls == "lidarscanmap":
            sync_scan_map(f)

    def copy549(it, a):
        if a and cls_of(a[0]) in SLAM_CLASSES:
            if len(a) != 1:
                err("copy", "copy(obj) می‌خواهد")
            return _copy.deepcopy(a[0])
        return ORIG["copy"](it, a)

    def show549(it, a):
        if not a or cls_of(a[0]) not in SLAM_CLASSES:
            return ORIG["show"](it, a)
        name = "show"
        cls = cls_of(a[0])
        sync_object(a[0])
        rest = list(a[1:])
        # Name=Value arrives as pairs; a trailing axes
        # handle or config is not supported here.
        opts = {}
        if rest:
            allowed = {
                "poseGraph": ["IDs", "Parent"],
                "poseGraph3D": ["IDs", "Parent"],
                "lidarSLAM": ["Poses", "IDs", "Parent"],
                "lidarscanmap": ["ShowTrajectory",
                                 "Parent"],
                "poseGraphSolverOptions": ["Parent"],
            }[cls]
            opts = name_value(name, rest, allowed)
        if "IDs" in opts:
            t = text_of(opts["IDs"])
            if t not in ("all", "nodes", "loopclosures",
                         "off"):
                err(name, "IDs از all و nodes و "
                    "loopclosures و off باشد")
        if "Poses" in opts:
            t = text_of(opts["Poses"])
            if t not in ("on", "off"):
                err(name, "Poses از on و off باشد")
        if "ShowTrajectory" in opts:
            v = opts["ShowTrajectory"]
            t = text_of(v)
            if t is not None and t not in ("on", "off"):
                err(name, "ShowTrajectory منطقی باشد")
        # No graphics renderer: labelled semi-close, and
        # no axes handle is returned.
        return np.zeros((0, 0))

    def class549(it, a):
        if a and cls_of(a[0]) in SLAM_CLASSES:
            return cls_of(a[0])
        return ORIG["class"](it, a)

    def isa549(it, a):
        if len(a) == 2 and cls_of(a[0]) in SLAM_CLASSES:
            wanted = text_of(a[1])
            if wanted is not None:
                return np.array(
                    [[1.0 if wanted == cls_of(a[0])
                      else 0.0]])
        return ORIG["isa"](it, a)

    def isobject549(it, a):
        if a and cls_of(a[0]) in SLAM_CLASSES:
            return np.array([[1.0]])
        return ORIG["isobject"](it, a)

    def fieldnames549(it, a):
        if a and cls_of(a[0]) in SLAM_CLASSES:
            sync_object(a[0])
            return CellArray(
                [[n] for n in public_fields(a[0])])
        return ORIG["fieldnames"](it, a)

    def properties549(it, a):
        if a and cls_of(a[0]) in SLAM_CLASSES:
            sync_object(a[0])
            return CellArray(
                [[n] for n in public_fields(a[0])])
        return ORIG["properties"](it, a)

    def disp549(it, a):
        if a and cls_of(a[0]) in SLAM_CLASSES:
            obj = a[0]
            sync_object(obj)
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
                elif v is None:
                    text = "[]"
                else:
                    arr = np.asarray(v, dtype=float)
                    text = " ".join(
                        f"{x:g}" for x in arr.ravel()[:8])
                    if arr.size > 8:
                        text += " ..."
                print(f"    {key}: {text}")
            return np.zeros((0, 0))
        return ORIG["disp"](it, a)

    # ---------- dispatch overrides ----------
    def add_relative_pose549(it, a):
        if a and cls_of(a[0]) == "poseGraph3D":
            return add_relative_pose3(it, a)
        return ORIG["addRelativePose"](it, a)

    def add_point_landmark549(it, a):
        if a and cls_of(a[0]) == "poseGraph3D":
            return add_point_landmark3(it, a)
        return ORIG["addPointLandmark"](it, a)

    def node_estimates549(it, a):
        if a and cls_of(a[0]) == "poseGraph3D":
            return node_estimates3(it, a)
        out = ORIG["nodeEstimates"](it, a)
        if a and cls_of(a[0]) == "poseGraph":
            out = np.array(out, dtype=float)
            # D8: theta -pi is reported as pi.
            out[out[:, 2] == -math.pi, 2] = math.pi
        return out

    def nodes549(it, a):
        if a and cls_of(a[0]) in ("poseGraph",
                                  "poseGraph3D"):
            return node_estimates549(it, a)
        err("nodes", "ورودی poseGraph یا poseGraph3D باشد")

    def edge_node_pairs549(it, a):
        if a and cls_of(a[0]) == "poseGraph3D":
            return edge_node_pairs3(it, a)
        return ORIG["edgeNodePairs"](it, a)

    def edges549(it, a):
        if a and cls_of(a[0]) in ("poseGraph",
                                  "poseGraph3D"):
            return edge_node_pairs549(it, a)
        return ORIG["edges"](it, a)

    def edge_constraints549(it, a):
        if a and cls_of(a[0]) == "poseGraph3D":
            return edge_constraints3(it, a)
        return ORIG["edgeConstraints"](it, a)

    def find_edge_id549(it, a):
        if a and cls_of(a[0]) == "poseGraph3D":
            return find_edge_id3(it, a)
        return ORIG["findEdgeID"](it, a)

    def remove_edges549(it, a):
        if a and cls_of(a[0]) == "poseGraph3D":
            return remove_edges3(it, a)
        return ORIG["removeEdges"](it, a)

    def edge_residual_errors549(it, a):
        if a and cls_of(a[0]) == "poseGraph3D":
            return edge_residual_errors3(it, a)
        if a and cls_of(a[0]) == "poseGraph" \
                and has_landmark_pose2(fields_of(a[0])):
            out = residuals2(fields_of(a[0]))
            return np.array([out], dtype=float) if out \
                else np.zeros((1, 0))
        return ORIG["edgeResidualErrors"](it, a)

    def optimize_pose_graph549(it, a):
        if a and cls_of(a[0]) == "poseGraph3D":
            return optimize_pose_graph3(it, a)
        if a and cls_of(a[0]) == "poseGraph" \
                and has_landmark_pose2(fields_of(a[0])):
            name = "optimizePoseGraph"
            f = fields_of(a[0])
            opts, max_iter, first = parse_optimize_opts(
                name, list(a[1:]), 3)
            ignore = ()
            if "LoopClosuresToIgnore" in opts:
                v = opts["LoopClosuresToIgnore"]
                arr = arr_of(name, v,
                             "LoopClosuresToIgnore").ravel()
                if arr.size:
                    ignore = tuple(id_list(
                        name, v, len(f["Edges546"]),
                        "LoopClosuresToIgnore"))
            poses, residual, iters = optimize2(
                f, first_pose=first, ignore=ignore,
                max_iter=max_iter)
            updated = _copy.deepcopy(a[0])
            g = fields_of(updated)
            for nd, pose in zip(g["Nodes546"], poses):
                nd["pose"] = np.array(pose, dtype=float)
            sync_pg2(g)
            info = struct_of([
                ("Iterations", np.array([[float(iters)]])),
                ("ResidualError",
                 np.array([[float(residual)]])),
                ("ExitFlag", np.array([[1.0]])),
            ])
            return multi_out(it, [updated, info])
        return ORIG["optimizePoseGraph"](it, a)

    def pose_graph549(it, a):
        if a and cls_of(a[0]) == "lidarscanmap":
            if len(a) != 1:
                err("poseGraph",
                    "poseGraph(scanMapObj) می‌خواهد")
            return pose_graph_from_map(a[0])
        return ORIG["poseGraph"](it, a)

    # ---------- registration ----------
    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    def override(name, fn, arity=(-1, 1)):
        note = "\nگام ۵۴۹: صورت SLAM لایدار کامل‌تر شد " \
            "(ext_compat549)."
        S[name] = (fn, ORIG_HELP.get(name, name) + note,
                   arity, ORIG_CAT.get(name, cat))

    reg("poseGraph3D", pose_graph_3d,
        "pg = poseGraph3D()\n"
        "گراف پوز سه‌بعدی؛ NumNodes پیش‌فرض 1 و پوزها "
        "[x y z qw qx qy qz].\n"
        "مثال: pg = poseGraph3D(); "
        "addRelativePose(pg,[1 0 0 1 0 0 0]); "
        "s = pg.NumNodes(1)")
    reg("trimLoopClosures", trim_loop_closures,
        "[newPG,trimInfo] = trimLoopClosures(pg,"
        "trimParams,solverOptions)\n"
        "بهینه‌سازی و برداشتن بستن حلقه‌های بد با آستانهٔ "
        "TruncationThreshold.\n"
        "مثال: pg = poseGraph(); "
        "addRelativePose(pg,[1 0 0]); "
        "addRelativePose(pg,[1 0 0]); "
        "addRelativePose(pg,[-2 0 0],[],3,1); "
        "tp = struct('TruncationThreshold',0.5,"
        "'MaxIterations',100); "
        "[newPG,trimInfo] = trimLoopClosures(pg,tp); "
        "s = newPG.NumNodes(1)", (-1, 3))
    reg("poseGraphSolverOptions", pose_graph_solver_options,
        "opts = poseGraphSolverOptions(solver)\n"
        "گزینه‌های حل‌گر گراف پوز؛ solver از "
        "builtin-trust-region و g2o-levenberg-marquardt.\n"
        "مثال: opts = poseGraphSolverOptions("
        "'g2o-levenberg-marquardt'); "
        "s = opts.MaxIterations(1)")
    reg("lidarscanmap", lidar_scan_map,
        "scanMapObj = lidarscanmap(gridResolution,"
        "maxLidarRange)\n"
        "نقشهٔ اسکن لایدار دوبعدی با addScan و "
        "detectLoopClosure و addLoopClosure.\n"
        "مثال: mapObj = lidarscanmap(20,8); "
        "scan = lidarScan([5 5 5],[-0.1 0 0.1]); "
        "ok = addScan(mapObj,scan); s = mapObj.NumScans(1)")
    reg("detectLoopClosure", detect_loop_closure,
        "[relPose,scanID,score] = detectLoopClosure("
        "scanMapObj)\n"
        "جست‌وجوی اسکن همسان با تازه‌ترین اسکن برای بستن "
        "حلقه.\n"
        "مثال: mapObj = lidarscanmap(20,8); "
        "scan = lidarScan([5 5 5],[-0.1 0 0.1]); "
        "addScan(mapObj,scan); "
        "[relPose,scanID,score] = "
        "detectLoopClosure(mapObj); s = mapObj.NumScans(1)",
        (-1, 3))
    reg("addLoopClosure", add_loop_closure,
        "addLoopClosure(scanMapObj,fromScanID,toScanID,"
        "relPose)\n"
        "افزودن بستن حلقه میان دو اسکن نقشهٔ اسکن.\n"
        "مثال: mapObj = lidarscanmap(20,8); "
        "scan = lidarScan([5 5 5],[-0.1 0 0.1]); "
        "addScan(mapObj,scan); "
        "addScan(mapObj,scan,[0.5 0 0]); "
        "addLoopClosure(mapObj,1,2,[0.5 0 0]); "
        "s = mapObj.NumLoopClosures(1)")
    reg("deleteLoopClosure", delete_loop_closure,
        "deleteLoopClosure(scanMapObj,fromScanID,"
        "toScanID)\n"
        "حذف بستن حلقهٔ موجود میان دو اسکن.\n"
        "مثال: mapObj = lidarscanmap(20,8); "
        "scan = lidarScan([5 5 5],[-0.1 0 0.1]); "
        "addScan(mapObj,scan); "
        "addScan(mapObj,scan,[0.5 0 0]); "
        "addLoopClosure(mapObj,1,2,[0.5 0 0]); "
        "deleteLoopClosure(mapObj,1,2); "
        "s = mapObj.NumLoopClosures(1)")
    reg("addLandmarkPose", add_landmark_pose,
        "[nodePair,edgeID] = addLandmarkPose(pg,"
        "measurement)\n"
        "افزودن گرهٔ نشانه با پوز کامل به گراف پوز.\n"
        "مثال: pg = poseGraph(); "
        "addLandmarkPose(pg,[1 1 0]); s = pg.NumNodes(1)",
        (-1, 2))
    reg("nodes", nodes549,
        "poses = nodes(pg)\n"
        "نام پیشین nodeEstimates؛ پوز گره‌های گراف.\n"
        "مثال: pg = poseGraph(); "
        "addRelativePose(pg,[1 0 0]); "
        "poses = nodes(pg); s = poses(2,1)")

    override("addRelativePose", add_relative_pose549,
             (-1, 2))
    override("addPointLandmark", add_point_landmark549,
             (-1, 2))
    override("nodeEstimates", node_estimates549)
    override("edgeNodePairs", edge_node_pairs549)
    override("edgeConstraints", edge_constraints549,
             (-1, 2))
    override("findEdgeID", find_edge_id549)
    override("removeEdges", remove_edges549)
    override("edgeResidualErrors",
             edge_residual_errors549)
    override("optimizePoseGraph", optimize_pose_graph549,
             (-1, 2))
    override("poseGraph", pose_graph549)
    override("addScan", add_scan549, (-1, 3))
    override("copy", copy549)
    override("show", show549)
    override("edges", edges549)
    override("class", class549)
    override("isa", isa549)
    override("isobject", isobject549)
    override("fieldnames", fieldnames549)
    override("properties", properties549)
    override("disp", disp549)
    return S
