"""گام ۵۴۶ — هستهٔ SLAM لایدار (لاین ۲).

هستهٔ SLAM لایدار در تراز غایب بود: lidarSLAM و addScan و
scansAndPoses و poseGraph و addRelativePose و
addPointLandmark و nodeEstimates و edgeNodePairs و
edgeConstraints و findEdgeID و removeEdges و
edgeResidualErrors و optimizePoseGraph و matchScans و
matchScansGrid و transformScan هیچ‌یک builtin نبودند
(۴٬۲۱۱ نام در آغاز لاین؛ buildMap و lidarScan و
occupancyMap و edges از پیش builtin بودند و دست نخوردند).
قراردادها از صفحه‌های رسمی MathWorks خوانده شد:
lidarSLAM با MapResolution پیش‌فرض 20 و MaxLidarRange
پیش‌فرض 8 و صورت (mapResolution,maxLidarRange) و
(mapResolution,maxLidarRange,maxNumScans)؛ addScan با
relPoseEst اختیاری و خروجی isAccepted و loopClosureInfo
با EdgeIDs و Edges و Scores و optimInfo با IsPerformed و
IsAccepted و ResidualError و LoopClosureRemoved، و رد
اسکن زیر MovementThreshold (پیش‌فرض همه پذیرفته)؛
scansAndPoses اسکن‌ها و پوزهای n-by-3 را می‌دهد و صورت
nodeIDs دارد؛ poseGraph با NumNodes پیش‌فرض 1 و NumEdges
و NumLoopClosureEdges پیش‌فرض 0 و گزینه‌های MaxNumEdges
و MaxNumNodes؛ addRelativePose اندازهٔ [x y theta] را به
آخرین گرهٔ پوز یا fromNodeID می‌چسباند و صورت پنج‌آرگومانی
یال بستن حلقه میان گره‌های موجود است و infoMat شش‌عضوی
مثلث بالای ماتریس اطلاعات با پیش‌فرض [1 0 0 1 0 1] است و
[nodePair,edgeID] برمی‌گرداند؛ addPointLandmark اندازهٔ
[x y] و infoMat سه‌عضوی با پیش‌فرض [1 1 0] دارد؛
nodeEstimates و edgeNodePairs و edgeConstraints فهرست
n-by-3 و n-by-2 و n-by-3/n-by-6 می‌دهند (theta و سه عضو
پایانی infoMat نشانهٔ زمین NaN است)؛ findEdgeID و
removeEdges (فقط یال بستن حلقه و نشانه و تکراری) و
edgeResidualErrors؛ optimizePoseGraph با حل‌گر پیش‌فرض
'builtin-trust-region' و 'g2o-levenberg-marquardt' و
گزینه‌های MaxIterations و MaxTime و GradientTolerance و
FunctionTolerance و StepTolerance و VerboseOutput و
LoopClosuresToIgnore و FirstNodePose و solutionInfo با
Iterations و ResidualError و ExitFlag؛ matchScans با
InitialPose پیش‌فرض [0 0 0] و CellSize پیش‌فرض 1 و
MaxIterations پیش‌فرض 400 و ScoreTolerance پیش‌فرض 1e-6 و
stats با Score و Hessian؛ matchScansGrid با InitialPose
پیش‌فرض [0 0 0] و Resolution پیش‌فرض 20 و MaxRange
پیش‌فرض 8 و TranslationSearchRange پیش‌فرض [4 4] و
RotationSearchRange پیش‌فرض pi/4 و stats با Score و
Covariance؛ transformScan نقطه‌ها را با R(theta)p+[x y]
می‌برد و صورت ranges/angles هم دارد. بهینه‌سازی گراف
کمترین مربعات وزن‌دار با ماتریس اطلاعات است و گره نخست
ثابت می‌ماند (FirstNodePose). شیءها ساختار خانه‌اند با
میدان کلاس درونی SlamClass546؛ جهش‌ها درجا انجام می‌شود.
ثبت با glob خودکار ext_*.py است و mr.py دست نخورده و هیچ
نام موجودی override نمی‌شود. شاهد فازینگ بذردار در
test_fuzz546.py و گزارش fuzz546-fa.md است.
"""


def register(H):
    import math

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

    def compose(p, q):
        c, s = math.cos(p[2]), math.sin(p[2])
        return np.array([
            p[0] + c * q[0] - s * q[1],
            p[1] + s * q[0] + c * q[1],
            wrap(p[2] + q[2])])

    def compose_xy(p, q):
        c, s = math.cos(p[2]), math.sin(p[2])
        return np.array([p[0] + c * q[0] - s * q[1],
                         p[1] + s * q[0] + c * q[1]])

    def relative(p, q):
        """Pose of q in p frame: inv(p) o q."""
        d = q[:2] - p[:2]
        c, s = math.cos(p[2]), math.sin(p[2])
        return np.array([c * d[0] + s * d[1],
                         -s * d[0] + c * d[1],
                         wrap(q[2] - p[2])])

    def relative_xy(p, xy):
        d = xy - p[:2]
        c, s = math.cos(p[2]), math.sin(p[2])
        return np.array([c * d[0] + s * d[1],
                         -s * d[0] + c * d[1]])

    # ---------- pose graph core ----------
    def sync_pg(f):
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

    def make_pg(max_edges=None, max_nodes=None):
        pg = struct_of([
            ("NumNodes", np.array([[1.0]])),
            ("NumEdges", np.array([[0.0]])),
            ("NumLoopClosureEdges", np.array([[0.0]])),
            ("LoopClosureEdgeIDs", np.zeros((1, 0))),
            ("LandmarkNodeIDs", np.zeros((1, 0))),
            ("Nodes546", [{"pose": np.zeros(3),
                           "landmark": False}]),
            ("Edges546", []),
            ("MaxNumEdges546", max_edges),
            ("MaxNumNodes546", max_nodes),
            (CLS, "poseGraph"),
        ])
        sync_pg(fields_of(pg))
        return pg

    def pg_of(name, v):
        if cls_of(v) != "poseGraph":
            err(name, "ورودی poseGraph باشد")
        return fields_of(v)

    def copy_pg(f):
        pg = make_pg(f.get("MaxNumEdges546"),
                     f.get("MaxNumNodes546"))
        g = fields_of(pg)
        g["Nodes546"] = [{"pose": np.array(nd["pose"],
                                           dtype=float),
                          "landmark": nd["landmark"]}
                         for nd in f["Nodes546"]]
        g["Edges546"] = [dict(e, meas=np.array(e["meas"],
                                               dtype=float),
                              info=np.array(e["info"],
                                            dtype=float))
                         for e in f["Edges546"]]
        sync_pg(g)
        return pg

    def check_limits(name, f, add_nodes=0, add_edges=0):
        mn = f.get("MaxNumNodes546")
        if mn is not None \
                and len(f["Nodes546"]) + add_nodes > mn:
            err(name, "شمار گره‌ها از MaxNumNodes گذشته است")
        me = f.get("MaxNumEdges546")
        if me is not None \
                and len(f["Edges546"]) + add_edges > me:
            err(name, "شمار یال‌ها از MaxNumEdges گذشته است")

    def node_id(name, f, v, what, landmark=None):
        x = scalar_of(name, v, what)
        if x != int(x) or not 1 <= int(x) \
                <= len(f["Nodes546"]):
            err(name, f"{what} شناسهٔ گره موجود باشد")
        i = int(x)
        if landmark is not None and \
                f["Nodes546"][i - 1]["landmark"] != landmark:
            err(name, f"{what} گره "
                + ("نشانهٔ زمین" if landmark else "پوز")
                + " باشد")
        return i

    def info_pose(name, v):
        if v is None:
            return np.array([1., 0., 0., 1., 0., 1.])
        a = arr_of(name, v, "infoMat").ravel()
        if a.size == 0:
            return np.array([1., 0., 0., 1., 0., 1.])
        if a.size != 6:
            err(name, "infoMat شش‌عضوی باشد")
        omega = info_matrix(a)
        if np.min(np.linalg.eigvalsh(omega)) < -1e-9:
            err(name, "infoMat نیمه‌معین مثبت باشد")
        return a

    def info_matrix(c):
        return np.array([[c[0], c[1], c[2]],
                         [c[1], c[3], c[4]],
                         [c[2], c[4], c[5]]])

    def info_landmark(name, v):
        # Documented default [1 1 0]: [xx yy xy] ordering,
        # stored in edgeConstraints with NaN tail.
        if v is None:
            return np.array([1., 1., 0.])
        a = arr_of(name, v, "infoMat").ravel()
        if a.size == 0:
            return np.array([1., 1., 0.])
        if a.size != 3:
            err(name, "infoMat نشانه سه‌عضوی باشد")
        omega = np.array([[a[0], a[2]], [a[2], a[1]]])
        if np.min(np.linalg.eigvalsh(omega)) < -1e-9:
            err(name, "infoMat نیمه‌معین مثبت باشد")
        return a

    def last_pose_node(f):
        for i in range(len(f["Nodes546"]), 0, -1):
            if not f["Nodes546"][i - 1]["landmark"]:
                return i
        err("poseGraph", "گرهٔ پوز در گراف نیست")

    def add_edge(f, frm, to, meas, info, landmark, loop):
        f["Edges546"].append({
            "from": frm, "to": to,
            "meas": np.array(meas, dtype=float),
            "info": np.array(info, dtype=float),
            "landmark": landmark, "loop": loop})
        sync_pg(f)
        return len(f["Edges546"])

    def pose_graph(it, a):
        name = "poseGraph"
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
        return make_pg(limits.get("MaxNumEdges"),
                       limits.get("MaxNumNodes"))

    def add_relative_pose(it, a):
        name = "addRelativePose"
        if len(a) not in (2, 3, 4, 5):
            err(name, "addRelativePose(poseGraph,"
                "measurement[,infoMat,fromNodeID,"
                "toNodeID]) می‌خواهد")
        f = pg_of(name, a[0])
        meas = vec(name, a[1], "measurement", 3)
        info = info_pose(name, a[2] if len(a) >= 3 else None)
        if len(a) <= 4:
            frm = node_id(name, f, a[3], "fromNodeID",
                          landmark=False) if len(a) == 4 \
                else last_pose_node(f)
            check_limits(name, f, add_nodes=1, add_edges=1)
            pose = compose(f["Nodes546"][frm - 1]["pose"],
                           meas)
            f["Nodes546"].append({"pose": pose,
                                  "landmark": False})
            to = len(f["Nodes546"])
            eid = add_edge(f, frm, to, meas, info,
                           False, False)
        else:
            frm = node_id(name, f, a[3], "fromNodeID",
                          landmark=False)
            to = node_id(name, f, a[4], "toNodeID",
                         landmark=False)
            if frm == to:
                err(name, "fromNodeID و toNodeID متفاوت باشند")
            check_limits(name, f, add_edges=1)
            loop = abs(to - frm) > 1
            eid = add_edge(f, frm, to, meas, info,
                           False, loop)
        return multi_out(it, [np.array([[frm, to]],
                                       dtype=float),
                              np.array([[float(eid)]])])

    def add_point_landmark(it, a):
        name = "addPointLandmark"
        if len(a) not in (2, 3, 4, 5):
            err(name, "addPointLandmark(poseGraph,"
                "measurement[,infoMat,poseNodeID,"
                "pointNodeID]) می‌خواهد")
        f = pg_of(name, a[0])
        meas = vec(name, a[1], "measurement", 2)
        info = info_landmark(name,
                             a[2] if len(a) >= 3 else None)
        if len(a) <= 4:
            frm = node_id(name, f, a[3], "poseNodeID",
                          landmark=False) if len(a) == 4 \
                else last_pose_node(f)
            check_limits(name, f, add_nodes=1, add_edges=1)
            xy = compose_xy(f["Nodes546"][frm - 1]["pose"],
                            meas)
            f["Nodes546"].append({
                "pose": np.array([xy[0], xy[1], np.nan]),
                "landmark": True})
            to = len(f["Nodes546"])
        else:
            frm = node_id(name, f, a[3], "poseNodeID",
                          landmark=False)
            to = node_id(name, f, a[4], "pointNodeID",
                         landmark=True)
            check_limits(name, f, add_edges=1)
        eid = add_edge(f, frm, to,
                       np.array([meas[0], meas[1], np.nan]),
                       np.array([info[0], info[1], info[2],
                                 np.nan, np.nan, np.nan]),
                       True, False)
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

    def node_estimates(it, a):
        name = "nodeEstimates"
        if len(a) not in (1, 2):
            err(name, "nodeEstimates(poseGraph[,nodeIDs]) "
                "می‌خواهد")
        f = pg_of(name, a[0])
        ids = id_list(name, a[1], len(f["Nodes546"]),
                      "nodeIDs") if len(a) == 2 \
            else list(range(1, len(f["Nodes546"]) + 1))
        return np.array([f["Nodes546"][i - 1]["pose"]
                         for i in ids], dtype=float)

    def edge_node_pairs(it, a):
        name = "edgeNodePairs"
        if len(a) not in (1, 2):
            err(name, "edgeNodePairs(poseGraph[,edgeIDs]) "
                "می‌خواهد")
        f = pg_of(name, a[0])
        if len(a) == 2:
            ids = id_list(name, a[1], len(f["Edges546"]),
                          "edgeIDs")
        else:
            ids = list(range(1, len(f["Edges546"]) + 1))
        if not ids:
            return np.zeros((0, 2))
        return np.array([[f["Edges546"][i - 1]["from"],
                          f["Edges546"][i - 1]["to"]]
                         for i in ids], dtype=float)

    def edge_constraints(it, a):
        name = "edgeConstraints"
        if len(a) not in (1, 2):
            err(name, "edgeConstraints(poseGraph[,edgeIDs]) "
                "می‌خواهد")
        f = pg_of(name, a[0])
        if len(a) == 2:
            ids = id_list(name, a[1], len(f["Edges546"]),
                          "edgeIDs")
        else:
            ids = list(range(1, len(f["Edges546"]) + 1))
        if not ids:
            return multi_out(it, [np.zeros((0, 3)),
                                  np.zeros((0, 6))])
        meas = np.array([f["Edges546"][i - 1]["meas"]
                         for i in ids], dtype=float)
        info = np.array([f["Edges546"][i - 1]["info"]
                         for i in ids], dtype=float)
        return multi_out(it, [meas, info])

    def find_edge_id(it, a):
        name = "findEdgeID"
        if len(a) != 2:
            err(name, "findEdgeID(poseGraph,nodePairs) "
                "می‌خواهد")
        f = pg_of(name, a[0])
        pairs = arr_of(name, a[1], "nodePairs")
        if pairs.size == 2:
            pairs = pairs.reshape(1, 2)
        if pairs.ndim != 2 or pairs.shape[1] != 2:
            err(name, "nodePairs ماتریس n-by-2 باشد")
        out = []
        for row in pairs:
            if np.any(row != np.round(row)):
                err(name, "nodePairs شناسهٔ صحیح باشد")
            for i, e in enumerate(f["Edges546"]):
                if e["from"] == int(row[0]) \
                        and e["to"] == int(row[1]):
                    out.append(float(i + 1))
        if not out:
            return np.zeros((1, 0))
        return np.array([out], dtype=float)

    def removable(f, e):
        if e["loop"] or e["landmark"]:
            return True
        # duplicate incremental edge: another edge joins
        # the same ordered pair
        same = [x for x in f["Edges546"]
                if x["from"] == e["from"]
                and x["to"] == e["to"]]
        return len(same) > 1

    def remove_edges(it, a):
        name = "removeEdges"
        if len(a) != 2:
            err(name, "removeEdges(poseGraph,edgeIDs) "
                "می‌خواهد")
        f = pg_of(name, a[0])
        ids = id_list(name, a[1], len(f["Edges546"]),
                      "edgeIDs")
        if len(set(ids)) != len(ids):
            err(name, "edgeIDs تکراری نباشد")
        for i in ids:
            if not removable(f, f["Edges546"][i - 1]):
                err(name, "فقط یال بستن حلقه و نشانه و "
                    "تکراری برداشته می‌شود")
        drop = set(ids)
        f["Edges546"] = [e for i, e in
                         enumerate(f["Edges546"], 1)
                         if i not in drop]
        sync_pg(f)
        return np.zeros((0, 0))

    def edge_error(f, e, poses=None):
        nodes = f["Nodes546"]
        p = poses[e["from"] - 1] if poses is not None \
            else nodes[e["from"] - 1]["pose"]
        q = poses[e["to"] - 1] if poses is not None \
            else nodes[e["to"] - 1]["pose"]
        if e["landmark"]:
            pred = relative_xy(p, q[:2])
            return pred - e["meas"][:2]
        pred = relative(p, q)
        d = pred - e["meas"]
        d[2] = wrap(d[2])
        return d

    def edge_omega(e):
        if e["landmark"]:
            c = e["info"]
            return np.array([[c[0], c[2]], [c[2], c[1]]])
        return info_matrix(e["info"])

    def residual_of(f, poses=None, ignore=()):
        total = 0.0
        for i, e in enumerate(f["Edges546"], 1):
            if i in ignore:
                continue
            d = edge_error(f, e, poses)
            total += float(d @ edge_omega(e) @ d)
        return total

    def edge_residual_errors(it, a):
        name = "edgeResidualErrors"
        if len(a) != 1:
            err(name, "edgeResidualErrors(poseGraph) "
                "می‌خواهد")
        f = pg_of(name, a[0])
        out = []
        for e in f["Edges546"]:
            d = edge_error(f, e)
            out.append(float(d @ edge_omega(e) @ d))
        return np.array([out], dtype=float) if out \
            else np.zeros((1, 0))

    def optimize_pg(f, first_pose=None, ignore=(),
                    max_iter=100):
        """Weighted least squares over node poses; first
        pose node fixed. Returns (poses, residual, iters).
        Gauss-Newton with numeric Jacobian and damping."""
        nodes = f["Nodes546"]
        poses = [np.array(nd["pose"], dtype=float)
                 for nd in nodes]
        if first_pose is not None:
            poses[0] = np.array(first_pose, dtype=float)
        # variable layout: pose nodes 3, landmarks 2;
        # node 1 fixed
        var = []
        for i, nd in enumerate(nodes):
            if i == 0:
                continue
            var.append((i, 2 if nd["landmark"] else 3))
        if not var or not f["Edges546"]:
            return poses, residual_of(f, poses, ignore), 0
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
                d = edge_error(f, e, ps)
                omega = edge_omega(e)
                # Cholesky factor for whitening; fall back
                # to eigendecomposition for semidefinite
                try:
                    chol = np.linalg.cholesky(
                        omega + 1e-12 * np.eye(len(d)))
                    rows.append(chol.T @ d)
                except np.linalg.LinAlgError:
                    w, v = np.linalg.eigh(omega)
                    rows.append(
                        (v * np.sqrt(np.maximum(w, 0))).T @ d)
            return np.concatenate(rows) if rows \
                else np.zeros(0)

        x = np.concatenate([poses[i][:s] for i, s in var])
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
                        jac.T @ jac
                        + lam * np.eye(len(x)),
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
            if abs(cost - new_cost) < 1e-12 * (1 + cost) \
                    or np.linalg.norm(dx) < 1e-12:
                cost = new_cost
                break
            cost = new_cost
        return unpack(x), cost, iters

    def optimize_pose_graph(it, a):
        name = "optimizePoseGraph"
        if not a:
            err(name, "optimizePoseGraph(poseGraph) می‌خواهد")
        f = pg_of(name, a[0])
        rest = list(a[1:])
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
            v = opts["VerboseOutput"]
            t = text_of(v)
            if t is None or t not in ("off", "on"):
                err(name, "VerboseOutput از off و on باشد")
        ignore = ()
        if "LoopClosuresToIgnore" in opts:
            v = opts["LoopClosuresToIgnore"]
            arr = arr_of(name, v,
                         "LoopClosuresToIgnore").ravel()
            if arr.size:
                ignore = tuple(id_list(
                    name, v, len(f["Edges546"]),
                    "LoopClosuresToIgnore"))
        first = None
        if "FirstNodePose" in opts:
            first = vec(name, opts["FirstNodePose"],
                        "FirstNodePose", 3)
        poses, residual, iters = optimize_pg(
            f, first_pose=first, ignore=ignore,
            max_iter=max_iter)
        updated = copy_pg(f)
        g = fields_of(updated)
        for nd, pose in zip(g["Nodes546"], poses):
            nd["pose"] = np.array(pose, dtype=float)
        sync_pg(g)
        info = struct_of([
            ("Iterations", np.array([[float(iters)]])),
            ("ResidualError",
             np.array([[float(residual)]])),
            ("ExitFlag", np.array([[1.0]])),
        ])
        return multi_out(it, [updated, info])

    # ---------- scans ----------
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

    def make_scan(pts):
        ranges = np.hypot(pts[:, 0], pts[:, 1]) \
            if len(pts) else np.zeros(0)
        angles = np.arctan2(pts[:, 1], pts[:, 0]) \
            if len(pts) else np.zeros(0)
        return struct_of([
            ("Ranges", ranges.reshape(-1, 1)),
            ("Angles", angles.reshape(-1, 1)),
            ("Cartesian", np.asarray(pts, dtype=float)
             .reshape(-1, 2)),
            ("Count", np.array([[float(len(pts))]])),
            ("LidarScanClass", "lidarScan"),
        ])

    def transform_pts(pts, pose):
        c, s = math.cos(pose[2]), math.sin(pose[2])
        rot = np.array([[c, -s], [s, c]])
        return pts @ rot.T + pose[:2]

    def transform_scan(it, a):
        name = "transformScan"
        if len(a) == 2:
            f = fields_of(a[0])
            if f is None or f.get("LidarScanClass") \
                    != "lidarScan":
                err(name, "transformScan(scan,relPose) "
                    "می‌خواهد")
            pose = vec(name, a[1], "relPose", 3)
            ranges = np.asarray(f["Ranges"],
                                dtype=float).ravel()
            angles = np.asarray(f["Angles"],
                                dtype=float).ravel()
            pts = np.column_stack(
                [ranges * np.cos(angles),
                 ranges * np.sin(angles)])
            ok = np.isfinite(pts).all(axis=1)
            out = np.full_like(pts, np.nan)
            out[ok] = transform_pts(pts[ok], pose)
            return make_scan(out)
        if len(a) == 3:
            ranges = arr_of(name, a[0], "ranges",
                            finite=False).ravel()
            angles = arr_of(name, a[1], "angles",
                            finite=False).ravel()
            if ranges.size != angles.size:
                err(name, "ranges و angles هم‌طول‌اند")
            pose = vec(name, a[2], "relPose", 3)
            pts = np.column_stack(
                [ranges * np.cos(angles),
                 ranges * np.sin(angles)])
            ok = np.isfinite(pts).all(axis=1)
            out = np.full_like(pts, np.nan)
            out[ok] = transform_pts(pts[ok], pose)
            tr = np.hypot(out[:, 0], out[:, 1])
            ta = np.arctan2(out[:, 1], out[:, 0])
            return multi_out(it, [tr.reshape(1, -1),
                                  ta.reshape(1, -1)])
        err(name, "transformScan(scan,relPose) می‌خواهد")

    def nn_dist(pts, ref):
        # brute force; scan sizes here are modest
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

    def icp(curr, ref, init, max_iter):
        pose = np.array(init, dtype=float)
        for _ in range(max_iter):
            moved = transform_pts(curr, pose)
            _, idx = nn_dist(moved, ref)
            target = ref[idx]
            # Kabsch: rigid transform moved -> target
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
            # pose_new = delta o pose
            pose = compose(delta, pose)
            if np.linalg.norm(delta[:2]) < 1e-10 \
                    and abs(dth) < 1e-10:
                break
        return pose

    def parse_scan_pair(name, a, allowed):
        # returns curr_pts, ref_pts, opts; positional scan
        # objects or ranges/angles quadruples
        if len(a) >= 2 and fields_of(a[0]) is not None \
                and fields_of(a[1]) is not None:
            curr = scan_points(name, a[0])
            ref = scan_points(name, a[1])
            rest = list(a[2:])
        elif len(a) >= 4:
            def pts_of(rv, av):
                r = arr_of(name, rv, "ranges",
                           finite=False).ravel()
                an = arr_of(name, av, "angles",
                            finite=False).ravel()
                if r.size != an.size:
                    err(name, "ranges و angles هم‌طول‌اند")
                ok = np.isfinite(r) & np.isfinite(an) \
                    & (r > 0)
                return np.column_stack(
                    [r[ok] * np.cos(an[ok]),
                     r[ok] * np.sin(an[ok])])
            curr = pts_of(a[0], a[1])
            ref = pts_of(a[2], a[3])
            rest = list(a[4:])
        else:
            err(name, f"{name}(currScan,refScan) می‌خواهد")
        opts = name_value(name, rest, allowed) if rest \
            else {}
        if not len(curr) or not len(ref):
            err(name, "اسکن نقطهٔ معتبر ندارد")
        return curr, ref, opts

    def match_scans(it, a):
        name = "matchScans"
        curr, ref, opts = parse_scan_pair(name, a, [
            "InitialPose", "CellSize", "MaxIterations",
            "ScoreTolerance", "SolverAlgorithm"])
        init = vec(name, opts["InitialPose"],
                   "InitialPose", 3) \
            if "InitialPose" in opts else np.zeros(3)
        cell = scalar_of(name, opts["CellSize"],
                         "CellSize", positive=True) \
            if "CellSize" in opts else 1.0
        max_iter = 400
        if "MaxIterations" in opts:
            x = scalar_of(name, opts["MaxIterations"],
                          "MaxIterations", positive=True)
            if x != int(x):
                err(name, "MaxIterations صحیح مثبت باشد")
            max_iter = int(x)
        if "ScoreTolerance" in opts:
            scalar_of(name, opts["ScoreTolerance"],
                      "ScoreTolerance", positive=True)
        if "SolverAlgorithm" in opts:
            text_arg(name, opts["SolverAlgorithm"],
                     "SolverAlgorithm")
        pose = icp(curr, ref, init, max_iter)
        sigma = max(cell / 2.0, 1e-6)
        score = match_score(curr, ref, pose, sigma)
        # Hessian of sum of squared NN distances (numeric)
        def cost(p):
            d, _ = nn_dist(transform_pts(curr, p), ref)
            return float(d @ d)
        hess = np.zeros((3, 3))
        base = cost(pose)
        for i in range(3):
            hi = 1e-5
            pp = pose.copy(); pp[i] += hi
            pm = pose.copy(); pm[i] -= hi
            hess[i, i] = (cost(pp) - 2 * base
                          + cost(pm)) / hi ** 2
            for j in range(i + 1, 3):
                hj = 1e-5
                ppp = pose.copy(); ppp[i] += hi; ppp[j] += hj
                ppm = pose.copy(); ppm[i] += hi; ppm[j] -= hj
                pmp = pose.copy(); pmp[i] -= hi; pmp[j] += hj
                pmm = pose.copy(); pmm[i] -= hi; pmm[j] -= hj
                hess[i, j] = hess[j, i] = (
                    cost(ppp) - cost(ppm) - cost(pmp)
                    + cost(pmm)) / (4 * hi * hj)
        stats = struct_of([
            ("Score", np.array([[score]])),
            ("Hessian", hess),
        ])
        return multi_out(it, [pose.reshape(1, 3), stats])

    def grid_match(curr, ref, init, resolution, max_range,
                   trans_range, rot_range):
        sigma = 1.0 / resolution
        step = 1.0 / resolution
        # bound the search: coarsen if window is huge
        nx = int(2 * trans_range[0] / step) + 1
        ny = int(2 * trans_range[1] / step) + 1
        th_step = max(step / max(max_range, 1.0), 0.005)
        nth = int(2 * rot_range / th_step) + 1
        while nx * ny * nth > 400000 and step < 1.0:
            step *= 2
            nx = int(2 * trans_range[0] / step) + 1
            ny = int(2 * trans_range[1] / step) + 1
            th_step *= 2
            nth = int(2 * rot_range / th_step) + 1
        xs = init[0] + np.linspace(-trans_range[0],
                                   trans_range[0], nx)
        ys = init[1] + np.linspace(-trans_range[1],
                                   trans_range[1], ny)
        ths = init[2] + np.linspace(-rot_range, rot_range,
                                    nth)
        best_pose, best_score = np.array(init), -1.0
        for th in ths:
            rotated = transform_pts(
                curr, np.array([0.0, 0.0, th]))
            for x in xs:
                for y in ys:
                    pose = np.array([x, y, th])
                    d, _ = nn_dist(rotated + pose[:2], ref)
                    score = float(np.sum(np.exp(
                        -d ** 2 / (2 * sigma ** 2))))
                    if score > best_score:
                        best_score, best_pose = score, pose
        return best_pose, best_score

    def match_scans_grid(it, a):
        name = "matchScansGrid"
        if len(a) < 2 or fields_of(a[0]) is None \
                or fields_of(a[1]) is None:
            err(name, "matchScansGrid(currScan,refScan) "
                "می‌خواهد")
        opts = name_value(name, list(a[2:]), [
            "InitialPose", "Resolution", "MaxRange",
            "TranslationSearchRange",
            "RotationSearchRange"]) if len(a) > 2 else {}
        init = vec(name, opts["InitialPose"],
                   "InitialPose", 3) \
            if "InitialPose" in opts else np.zeros(3)
        resolution = 20.0
        if "Resolution" in opts:
            resolution = scalar_of(
                name, opts["Resolution"], "Resolution",
                positive=True)
            if resolution != int(resolution):
                err(name, "Resolution صحیح مثبت باشد")
        max_range = scalar_of(name, opts["MaxRange"],
                              "MaxRange", positive=True) \
            if "MaxRange" in opts else 8.0
        trans_range = vec(name,
                          opts["TranslationSearchRange"],
                          "TranslationSearchRange", 2) \
            if "TranslationSearchRange" in opts \
            else np.array([4.0, 4.0])
        if np.any(trans_range < 0):
            err(name, "TranslationSearchRange نامنفی باشد")
        rot_range = scalar_of(
            name, opts["RotationSearchRange"],
            "RotationSearchRange", positive=True) \
            if "RotationSearchRange" in opts \
            else math.pi / 4
        curr = scan_points(name, a[0], max_range)
        ref = scan_points(name, a[1], max_range)
        if not len(curr) or not len(ref):
            err(name, "اسکن نقطهٔ معتبر ندارد")
        pose, score = grid_match(
            curr, ref, init, resolution, max_range,
            trans_range, rot_range)
        cov = np.diag([1.0 / resolution ** 2,
                       1.0 / resolution ** 2,
                       (1.0 / (resolution * max_range)) ** 2])
        stats = struct_of([
            ("Score", np.array([[score]])),
            ("Covariance", cov),
        ])
        return multi_out(it, [pose.reshape(1, 3), stats])

    # ---------- lidarSLAM ----------
    def make_slam(resolution=20.0, max_range=8.0,
                  max_scans=None):
        return struct_of([
            ("PoseGraph", make_pg()),
            ("MapResolution",
             np.array([[float(resolution)]])),
            ("MaxLidarRange",
             np.array([[float(max_range)]])),
            ("LoopClosureThreshold",
             np.array([[100.0]])),
            ("LoopClosureSearchRadius",
             np.array([[1.0]])),
            ("LoopClosureMaxAttempts",
             np.array([[1.0]])),
            ("LoopClosureAutoRollback",
             np.array([[True]])),
            ("OptimizationInterval", np.array([[1.0]])),
            ("MovementThreshold", np.zeros((1, 2))),
            ("ScanRegistrationMethod", "BranchAndBound"),
            ("TranslationSearchRange",
             np.array([[2.0, 2.0]])),
            ("RotationSearchRange",
             np.array([[math.pi / 4]])),
            ("Scans546", []),
            ("MaxNumScans546", max_scans),
            ("LoopsSinceOpt546", 0),
            (CLS, "lidarSLAM"),
        ])

    def slam_of(name, v):
        if cls_of(v) != "lidarSLAM":
            err(name, "ورودی lidarSLAM باشد")
        return fields_of(v)

    def prop_scalar(name, f, key, default):
        v = f.get(key)
        if v is None:
            return default
        return scalar_of(name, v, key)

    def lidar_slam(it, a):
        name = "lidarSLAM"
        if len(a) not in (0, 2, 3):
            err(name, "lidarSLAM(mapResolution,"
                "maxLidarRange[,maxNumScans]) می‌خواهد")
        if not a:
            return make_slam()
        resolution = scalar_of(name, a[0],
                               "mapResolution",
                               positive=True)
        if resolution != int(resolution):
            err(name, "mapResolution صحیح مثبت باشد")
        max_range = scalar_of(name, a[1], "maxLidarRange",
                              positive=True)
        max_scans = None
        if len(a) == 3:
            x = scalar_of(name, a[2], "maxNumScans",
                          positive=True)
            if x != int(x):
                err(name, "maxNumScans صحیح مثبت باشد")
            max_scans = int(x)
        return make_slam(resolution, max_range, max_scans)

    def add_scan(it, a):
        name = "addScan"
        if len(a) not in (2, 3):
            err(name, "addScan(slamObj,currScan"
                "[,relPoseEst]) می‌خواهد")
        f = slam_of(name, a[0])
        scan_f = fields_of(a[1])
        if scan_f is None or scan_f.get("LidarScanClass") \
                != "lidarScan":
            err(name, "currScan از گونهٔ lidarScan باشد")
        rel_est = vec(name, a[2], "relPoseEst", 3) \
            if len(a) == 3 else np.zeros(3)
        method = f.get("ScanRegistrationMethod")
        if isinstance(method, str) \
                and method == "PhaseCorrelation":
            err(name, "ScanRegistrationMethod از گونهٔ "
                "PhaseCorrelation ساخته نشده است")
        pg_f = fields_of(f["PoseGraph"])
        scans = f["Scans546"]
        max_scans = f.get("MaxNumScans546")
        loop_info = struct_of([
            ("EdgeIDs", np.zeros((1, 0))),
            ("Edges", np.zeros((0, 2))),
            ("Scores", np.zeros((1, 0))),
        ])
        optim_info = struct_of([
            ("IsPerformed", np.array([[False]])),
            ("IsAccepted", np.array([[False]])),
            ("ResidualError", np.array([[0.0]])),
            ("LoopClosureRemoved", np.zeros((1, 0))),
        ])
        if max_scans is not None \
                and len(scans) >= max_scans:
            return multi_out(it, [np.array([[False]]),
                                  loop_info, optim_info])
        resolution = prop_scalar(name, f, "MapResolution",
                                 20.0)
        max_range = prop_scalar(name, f, "MaxLidarRange",
                                8.0)
        if not scans:
            scans.append(a[1])
            return multi_out(it, [np.array([[True]]),
                                  loop_info, optim_info])
        curr = scan_points(name, a[1], max_range)
        prev = scan_points(name, scans[-1], max_range)
        if not len(curr) or not len(prev):
            err(name, "اسکن نقطهٔ معتبر ندارد")
        rel = icp(curr, prev, rel_est, 400)
        thr = arr_of(name, f.get("MovementThreshold",
                                 np.zeros((1, 2))),
                     "MovementThreshold").ravel()
        if thr.size != 2:
            err(name, "MovementThreshold بردار دو عضوی "
                "[translation rotation] باشد")
        if math.hypot(rel[0], rel[1]) < thr[0] \
                and abs(wrap(rel[2])) < thr[1]:
            return multi_out(it, [np.array([[False]]),
                                  loop_info, optim_info])
        frm = last_pose_node(pg_f)
        pose = compose(pg_f["Nodes546"][frm - 1]["pose"],
                       rel)
        pg_f["Nodes546"].append({"pose": pose,
                                 "landmark": False})
        to = len(pg_f["Nodes546"])
        add_edge(pg_f, frm, to, rel,
                 np.array([1., 0., 0., 1., 0., 1.]),
                 False, False)
        scans.append(a[1])
        # loop closure search over earlier scans
        threshold = prop_scalar(
            name, f, "LoopClosureThreshold", 100.0)
        radius = prop_scalar(
            name, f, "LoopClosureSearchRadius", 1.0)
        attempts = int(prop_scalar(
            name, f, "LoopClosureMaxAttempts", 1.0))
        sigma = 1.0 / max(resolution, 1.0)
        added = []
        for cand in range(1, to - 1):
            if len(added) >= max(attempts, 0):
                break
            cand_pose = pg_f["Nodes546"][cand - 1]["pose"]
            if np.linalg.norm(cand_pose[:2]
                              - pose[:2]) > radius:
                continue
            cand_pts = scan_points(name, scans[cand - 1],
                                   max_range)
            if not len(cand_pts):
                continue
            init = relative(cand_pose, pose)
            meas = icp(curr, cand_pts, init, 400)
            score = match_score(curr, cand_pts, meas,
                                sigma)
            if score > threshold:
                eid = add_edge(
                    pg_f, cand, to, meas,
                    np.array([1., 0., 0., 1., 0., 1.]),
                    False, True)
                added.append((eid, cand, to, score))
        if added:
            loop_info = struct_of([
                ("EdgeIDs", np.array(
                    [[float(e[0]) for e in added]])),
                ("Edges", np.array(
                    [[e[1], e[2]] for e in added],
                    dtype=float)),
                ("Scores", np.array(
                    [[e[3] for e in added]])),
            ])
            f["LoopsSinceOpt546"] = \
                f.get("LoopsSinceOpt546", 0) + len(added)
            interval = int(prop_scalar(
                name, f, "OptimizationInterval", 1.0))
            if f["LoopsSinceOpt546"] >= max(interval, 1):
                poses, residual, _ = optimize_pg(pg_f)
                for nd, p in zip(pg_f["Nodes546"], poses):
                    nd["pose"] = np.array(p, dtype=float)
                sync_pg(pg_f)
                f["LoopsSinceOpt546"] = 0
                optim_info = struct_of([
                    ("IsPerformed", np.array([[True]])),
                    ("IsAccepted", np.array([[True]])),
                    ("ResidualError",
                     np.array([[float(residual)]])),
                    ("LoopClosureRemoved",
                     np.zeros((1, 0))),
                ])
        return multi_out(it, [np.array([[True]]),
                              loop_info, optim_info])

    def scans_and_poses(it, a):
        name = "scansAndPoses"
        if len(a) not in (1, 2):
            err(name, "scansAndPoses(slamObj[,nodeIDs]) "
                "می‌خواهد")
        f = slam_of(name, a[0])
        scans = f["Scans546"]
        pg_f = fields_of(f["PoseGraph"])
        if len(a) == 2:
            ids = id_list(name, a[1], len(scans),
                          "nodeIDs")
        else:
            ids = list(range(1, len(scans) + 1))
        cell = CellArray([[scans[i - 1] for i in ids]]) \
            if ids else CellArray([])
        poses = np.array(
            [pg_f["Nodes546"][i - 1]["pose"] for i in ids],
            dtype=float) if ids else np.zeros((0, 3))
        return multi_out(it, [cell, poses])

    S = {}

    def add(name, fn, help_text, arity):
        S[name] = (fn, help_text, arity, cat)

    add("lidarSLAM", lidar_slam,
        "slamObj = lidarSLAM(mapResolution,maxLidarRange)\n"
        "SLAM لایدار؛ MapResolution پیش‌فرض 20 و "
        "MaxLidarRange پیش‌فرض 8.\n"
        "مثال: slamObj = lidarSLAM(20,8); "
        "s = slamObj.MapResolution(1)", (-1, 1))
    add("addScan", add_scan,
        "[isAccepted,loopClosureInfo,optimInfo] = "
        "addScan(slamObj,currScan)\n"
        "افزودن اسکن لایدار به نقشهٔ SLAM با تطبیق اسکن و "
        "جست‌وجوی بستن حلقه.\n"
        "مثال: slamObj = lidarSLAM(20,8); "
        "scan = lidarScan([5 5 5],[-0.1 0 0.1]); "
        "ok = addScan(slamObj,scan); s = ok(1)", (-1, 3))
    add("scansAndPoses", scans_and_poses,
        "[scans,poses] = scansAndPoses(slamObj)\n"
        "اسکن‌ها و پوزهای [x y theta] متناظر از گراف پوز.\n"
        "مثال: slamObj = lidarSLAM(20,8); "
        "scan = lidarScan([5 5 5],[-0.1 0 0.1]); "
        "addScan(slamObj,scan); "
        "[scans,poses] = scansAndPoses(slamObj); "
        "s = poses(1,1)", (-1, 2))
    add("poseGraph", pose_graph,
        "pg = poseGraph()\n"
        "گراف پوز دوبعدی؛ NumNodes پیش‌فرض 1 و NumEdges "
        "پیش‌فرض 0.\n"
        "مثال: pg = poseGraph(); s = pg.NumNodes(1)",
        (-1, 1))
    add("addRelativePose", add_relative_pose,
        "[nodePair,edgeID] = addRelativePose(pg,measurement)\n"
        "افزودن پوز نسبی [x y theta]؛ صورت پنج‌آرگومانی "
        "یال بستن حلقه است و infoMat پیش‌فرض "
        "[1 0 0 1 0 1].\n"
        "مثال: pg = poseGraph(); "
        "addRelativePose(pg,[1 1 pi/2]); "
        "s = pg.NumNodes(1)", (-1, 2))
    add("addPointLandmark", add_point_landmark,
        "[nodePair,edgeID] = addPointLandmark(pg,"
        "measurement)\n"
        "افزودن نشانهٔ زمین نقطه‌ای [x y]؛ infoMat "
        "پیش‌فرض [1 1 0].\n"
        "مثال: pg = poseGraph(); "
        "addPointLandmark(pg,[1 1]); "
        "s = pg.NumNodes(1)", (-1, 2))
    add("nodeEstimates", node_estimates,
        "poses = nodeEstimates(pg)\n"
        "پوز گره‌ها به صورت n-by-3؛ theta نشانهٔ زمین "
        "NaN است.\n"
        "مثال: pg = poseGraph(); "
        "addRelativePose(pg,[1 1 pi/2]); "
        "poses = nodeEstimates(pg); s = poses(2,1)",
        (-1, 1))
    add("edgeNodePairs", edge_node_pairs,
        "nodePairs = edgeNodePairs(pg)\n"
        "جفت گره‌های هر یال به صورت n-by-2.\n"
        "مثال: pg = poseGraph(); "
        "addRelativePose(pg,[1 0 0]); "
        "pairs = edgeNodePairs(pg); s = pairs(1,2)",
        (-1, 1))
    add("edgeConstraints", edge_constraints,
        "[measurements,infoMats] = edgeConstraints(pg)\n"
        "قید یال‌ها n-by-3 و ماتریس‌های اطلاعات n-by-6.\n"
        "مثال: pg = poseGraph(); "
        "addRelativePose(pg,[1 0 0]); "
        "[meas,info] = edgeConstraints(pg); "
        "s = meas(1,1)", (-1, 2))
    add("findEdgeID", find_edge_id,
        "edgeID = findEdgeID(pg,nodePairs)\n"
        "شناسهٔ یال جفت گره داده‌شده.\n"
        "مثال: pg = poseGraph(); "
        "addRelativePose(pg,[1 0 0]); "
        "id = findEdgeID(pg,[1 2]); s = id(1)", (2, 1))
    add("removeEdges", remove_edges,
        "removeEdges(pg,edgeIDs)\n"
        "برداشتن یال بستن حلقه و نشانه و تکراری از گراف.\n"
        "مثال: pg = poseGraph(); "
        "addRelativePose(pg,[1 0 0]); "
        "addRelativePose(pg,[1 0 0]); "
        "addRelativePose(pg,[-2 0 0],[],3,1); "
        "removeEdges(pg,3); s = pg.NumEdges(1)", (2, 1))
    add("edgeResidualErrors", edge_residual_errors,
        "residuals = edgeResidualErrors(pg)\n"
        "خطای باقی‌ماندهٔ هر یال به ترتیب شناسهٔ یال.\n"
        "مثال: pg = poseGraph(); "
        "addRelativePose(pg,[1 0 0]); "
        "r = edgeResidualErrors(pg); s = r(1)", (1, 1))
    add("optimizePoseGraph", optimize_pose_graph,
        "[updatedGraph,solutionInfo] = "
        "optimizePoseGraph(pg)\n"
        "بهینه‌سازی گره‌ها با قید یال‌ها؛ حل‌گر پیش‌فرض "
        "builtin-trust-region.\n"
        "مثال: pg = poseGraph(); "
        "addRelativePose(pg,[1 0 0]); "
        "updated = optimizePoseGraph(pg); "
        "s = updated.NumNodes(1)", (-1, 2))
    add("matchScans", match_scans,
        "[pose,stats] = matchScans(currScan,refScan)\n"
        "برآورد پوز نسبی دو اسکن لایدار؛ InitialPose "
        "پیش‌فرض [0 0 0] و CellSize پیش‌فرض 1.\n"
        "مثال: ref = lidarScan([5 5 5],[-0.1 0 0.1]); "
        "pose = matchScans(ref,ref); s = pose(1)", (-1, 2))
    add("matchScansGrid", match_scans_grid,
        "[pose,stats] = matchScansGrid(currScan,refScan)\n"
        "برآورد پوز نسبی با جست‌وجوی شبکه‌ای؛ Resolution "
        "پیش‌فرض 20 و MaxRange پیش‌فرض 8.\n"
        "مثال: ref = lidarScan([5 5 5],[-0.1 0 0.1]); "
        "pose = matchScansGrid(ref,ref,"
        "'TranslationSearchRange',[0.1 0.1],"
        "'RotationSearchRange',0.05); s = pose(1)",
        (-1, 2))
    add("transformScan", transform_scan,
        "transScan = transformScan(scan,relPose)\n"
        "تبدیل اسکن لایدار با پوز نسبی [x y theta].\n"
        "مثال: scan = lidarScan([5 5],[-0.1 0.1]); "
        "moved = transformScan(scan,[0.5 0.2 0]); "
        "s = moved.Count(1)", (-1, 2))
    return S
