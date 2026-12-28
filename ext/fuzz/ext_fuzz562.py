"""گام ۵۶۲ — هستهٔ Automated Driving Toolbox (لاین ۲).

خانواده در تراز غایب بود: drivingScenario و road و lanespec و
laneMarking و laneType و actor و vehicle و barrier و trajectory
و smoothTrajectory و restart و actorPoses و actorProfiles و
roadBoundaries و currentLane و laneBoundaries و targetPoses و
targetOutlines و laneMarkingVertices و vehicleDimensions و
vehicleCostmap و inflationCollisionChecker و checkFree و
checkOccupied و getCosts و setCosts هیچ‌یک builtin نبودند
(۴٬۳۵۷ نام در آغاز لاین؛ Vehicle Network گام ۵۵۸ و UAV و
INS/GPS و Lidar و Robotics و Navigation پیش‌تر پوشش یافته
بودند). نام advance از گام ۵۵۷ اشغال است و override نمی‌شود.
قراردادها از صفحه‌های رسمی MathWorks خوانده شد:
drivingScenario با SampleTime پیش‌فرض 0.01 و StopTime پیش‌فرض
Inf و GeoReference و مثال drivingScenario('SampleTime',0.1,
'StopTime',60) و road(scenario,[-10 0 0;45 -20 0]) و
vehicle(scenario,'ClassID',1,'Position',[700 0 0],'Length',3,
'Width',2,'Height',1.6) و actor(scenario,'ClassID',3,
'Position',[706 376 0]','Length',2,'Width',0.45,'Height',1.5)
و barrier(scenario,road1,'RoadEdge','left')؛ پیش‌فرض خودرو
Length برابر 4.7 و Width برابر 1.8 و Height برابر 1.4 و
Wheelbase برابر 2.8 و FrontOverhang برابر 0.9 و RearOverhang
برابر 1 و Color برابر [0 0.447 0.741]؛ lanespec(numlanes)
با Width پیش‌فرض 3.6 و NumLanes اسکالر یا [NL NR] و Marking
به شمار N+1 و گونه‌های Unmarked و Solid و Dashed و
DoubleSolid و DoubleDashed و SolidDashed و DashedSolid و
رنگ زرد خط جداکننده در جادهٔ دوطرفه و laneMarking('Solid',
'Width',0.3) و laneMarking('Dashed','Space',5) و Width
پیش‌فرض نشانه 0.15؛ laneType با گونه‌های Driving و Border
و Restricted و Shoulder و Parking و رنگ‌های پیش‌فرض
[0.8 0.8 0.8] و [0.72 0.72 0.72] و [0.59 0.56 0.62] و
[0.59 0.59 0.59] و [0.28 0.28 0.28] و Strength پیش‌فرض 1 و
مثال laneType('Parking','Color',[1 0 0],'Strength',0.1) و
جادهٔ چهارخطه با RoadWidth برابر 14.55؛ trajectory و
smoothTrajectory با سرعت پیش‌فرض 30 و waittime و Yaw؛
actorPoses با میدان‌های ActorID و Position و Velocity و
Roll و Pitch و Yaw و AngularVelocity و actorProfiles با
ActorID و ClassID و Length و Width و Height و OriginOffset
و MeshVertices و MeshFaces و RCSPattern و RCSAzimuthAngles
و RCSElevationAngles و شمول قطعه‌های barrier در هر دو؛
vehicleDimensions با همان پیش‌فرض‌های خودرو و مثال موتور
vehicleDimensions(2.2,0.6,1.5,'FrontOverhang',0.37,
'RearOverhang',0.32,'Wheelbase',1.51) و ناوردای Length برابر
Wheelbase+FrontOverhang+RearOverhang؛ vehicleCostmap با
CellSize و MapLocation و MapExtent و آستانه‌های Free و
Occupied (خانهٔ بزرگ‌تر از OccupiedThreshold مانع و کوچک‌تر
از FreeThreshold آزاد) و inflationCollisionChecker(dims,3)
با دایره‌های تقریب بدنه و checkFree و checkOccupied و
getCosts و setCosts. شیءها ساختار خانه‌اند با میدان کلاس
درونی ADTClass562 و حالت مشترک در State562؛ زمان سناریو از
میدان SimulationTime خوانده می‌شود چون advance اشغال است.
ثبت با glob خودکار ext_*.py در mr.py است؛ mr.py دست نخورده
و هیچ نام موجودی override نمی‌شود. شاهد فازینگ در
test_fuzz562.py و گزارش fuzz562-fa.md است.
"""

import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    multi_out = H["multi_out"]
    name_value = H["name_value"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "رانندگی خودکار"
    CLS = "ADTClass562"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def struct_of(pairs):
        return StructArray([k for k, _ in pairs],
                           [[dict(pairs)]])

    def struct_col(field_names, dicts):
        if not dicts:
            return StructArray(field_names, [])
        return StructArray(field_names,
                           [[d] for d in dicts])

    def fields_of(v):
        if isinstance(v, StructArray) and v.shape == (1, 1):
            return v.data[0][0]
        return None

    def cls_of(v):
        f = fields_of(v)
        return f.get(CLS) if f is not None else None

    def arr_of(name, v, what):
        if text_of(v) is not None or isinstance(
                v, (StructArray, CellArray)):
            err(name, f"{what} ماتریس عددی باشد")
        a = as_array(v)
        if not isinstance(a, np.ndarray) or a.ndim != 2:
            err(name, f"{what} ماتریس عددی باشد")
        if np.iscomplexobj(a):
            if np.any(a.imag != 0):
                err(name, f"{what} حقیقی باشد")
            a = a.real
        return a.astype(float)

    def scalar_of(name, v, what):
        a = arr_of(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر باشد")
        return float(a.ravel()[0])

    def pos_of(name, v, what, allow_inf=False):
        x = scalar_of(name, v, what)
        if math.isnan(x) or x <= 0 or \
                (math.isinf(x) and not allow_inf):
            err(name, f"{what} مثبت متناهی باشد")
        return x

    def vec_of(name, v, what, n=None):
        a = arr_of(name, v, what).ravel()
        if n is not None and a.size != n:
            err(name, f"{what} بردار {n}تایی باشد")
        if not np.all(np.isfinite(a)):
            err(name, f"{what} متناهی باشد")
        return a

    def opts_of(name, a, keys):
        return name_value(name, list(a), keys) if a else {}

    def text_arg(name, v, what, allowed=None):
        t = text_of(v)
        if t is None or not t.strip():
            err(name, f"{what} رشتهٔ ناتهی باشد")
        t = t.strip()
        if allowed is not None:
            for a in allowed:
                if t.lower() == a.lower():
                    return a
            err(name, f"{what} یکی از "
                + " و ".join(allowed) + " باشد")
        return t

    COLORS = {
        "white": (1.0, 1.0, 1.0), "w": (1.0, 1.0, 1.0),
        "yellow": (1.0, 1.0, 0.0), "y": (1.0, 1.0, 0.0),
        "red": (1.0, 0.0, 0.0), "r": (1.0, 0.0, 0.0),
        "green": (0.0, 1.0, 0.0), "g": (0.0, 1.0, 0.0),
        "blue": (0.0, 0.0, 1.0), "b": (0.0, 0.0, 1.0),
        "black": (0.0, 0.0, 0.0), "k": (0.0, 0.0, 0.0),
        "cyan": (0.0, 1.0, 1.0), "c": (0.0, 1.0, 1.0),
        "magenta": (1.0, 0.0, 1.0), "m": (1.0, 0.0, 1.0),
    }

    def color_of(name, v, what="Color"):
        t = text_of(v)
        if t is not None:
            key = t.strip().lower()
            if key not in COLORS:
                err(name, f"{what} نام رنگ یا سه‌تایی RGB باشد")
            return np.array([COLORS[key]], dtype=float)
        a = vec_of(name, v, what, 3)
        if np.any(a < 0) or np.any(a > 1):
            err(name, f"{what} در بازهٔ 0 تا 1 باشد")
        return a.reshape(1, 3)

    def wrap_deg(x):
        return (x + 180.0) % 360.0 - 180.0

    # ---------- lane marking / type / spec ----------
    MARK_TYPES = ["Unmarked", "Solid", "Dashed",
                  "DoubleSolid", "DoubleDashed",
                  "SolidDashed", "DashedSolid"]

    def marking_dict(mtype, width=0.15, length=3.0,
                     space=9.0, color=None, strength=1.0):
        if color is None:
            color = np.array([[1.0, 1.0, 1.0]])
        return {
            "Type": mtype,
            "Width": np.array([[float(width)]]),
            "Length": np.array([[float(length)]]),
            "Space": np.array([[float(space)]]),
            "Color": np.array(color, dtype=float),
            "Strength": np.array([[float(strength)]]),
            CLS: "laneMarking",
        }

    MARK_FIELDS = ["Type", "Width", "Length", "Space",
                   "Color", "Strength", CLS]

    def lane_marking(it, a):
        name = "laneMarking"
        if not a:
            err(name, "laneMarking(type) می‌خواهد")
        if cls_of(a[0]) == "laneMarking" or (
                isinstance(a[0], StructArray)
                and a[0].size > 1 and all(
                    d.get(CLS) == "laneMarking"
                    for d in a[0].flat_column_major())):
            # composite marking from an array
            dicts = a[0].flat_column_major()
            opts = opts_of(name, a[1:], ["SegmentRange"])
            n = len(dicts)
            if "SegmentRange" in opts:
                rng = vec_of(name, opts["SegmentRange"],
                             "SegmentRange", n)
                if np.any(rng <= 0) or np.any(rng > 1) or \
                        abs(rng.sum() - 1.0) > 1e-9:
                    err(name, "SegmentRange مثبت با مجموع 1 "
                        "باشد")
            else:
                rng = np.full(n, 1.0 / n)
            out = dict(dicts[0])
            out["Type"] = "Composite"
            out["SegmentRange"] = rng.reshape(1, n)
            out["Marking562"] = [dict(d) for d in dicts]
            return struct_of(list(out.items()))
        mtype = text_arg(name, a[0], "type", MARK_TYPES)
        opts = opts_of(name, a[1:], ["Width", "Length",
                                     "Space", "Color",
                                     "Strength"])
        width = pos_of(name, opts["Width"], "Width") \
            if "Width" in opts else 0.15
        length = pos_of(name, opts["Length"], "Length") \
            if "Length" in opts else 3.0
        space = pos_of(name, opts["Space"], "Space") \
            if "Space" in opts else 9.0
        color = color_of(name, opts["Color"]) \
            if "Color" in opts else None
        strength = scalar_of(name, opts["Strength"],
                             "Strength") \
            if "Strength" in opts else 1.0
        if not 0.0 <= strength <= 1.0:
            err(name, "Strength در بازهٔ 0 تا 1 باشد")
        return struct_of(list(marking_dict(
            mtype, width, length, space, color,
            strength).items()))

    LANE_TYPES = {
        "Driving": (0.8, 0.8, 0.8),
        "Border": (0.72, 0.72, 0.72),
        "Restricted": (0.59, 0.56, 0.62),
        "Shoulder": (0.59, 0.59, 0.59),
        "Parking": (0.28, 0.28, 0.28),
    }

    def lane_type_dict(ltype, color=None, strength=1.0):
        if color is None:
            color = np.array([LANE_TYPES[ltype]], dtype=float)
        return {
            "Type": ltype,
            "Color": np.array(color, dtype=float),
            "Strength": np.array([[float(strength)]]),
            CLS: "laneType",
        }

    TYPE_FIELDS = ["Type", "Color", "Strength", CLS]

    def lane_type(it, a):
        name = "laneType"
        if not a:
            err(name, "laneType(type) می‌خواهد")
        ltype = text_arg(name, a[0], "type",
                         list(LANE_TYPES))
        opts = opts_of(name, a[1:], ["Color", "Strength"])
        color = color_of(name, opts["Color"]) \
            if "Color" in opts else None
        strength = scalar_of(name, opts["Strength"],
                             "Strength") \
            if "Strength" in opts else 1.0
        if not 0.0 <= strength <= 1.0:
            err(name, "Strength در بازهٔ 0 تا 1 باشد")
        return struct_of(list(lane_type_dict(
            ltype, color, strength).items()))

    def default_markings(nl, nr):
        n = nl + nr
        out = []
        for i in range(n + 1):  # leftmost to rightmost
            if nr and nl and i == nl:
                out.append(marking_dict(
                    "DoubleSolid",
                    color=np.array([[1.0, 1.0, 0.0]])))
            elif i == 0:
                col = np.array([[1.0, 1.0, 0.0]]) if not nr \
                    else np.array([[1.0, 1.0, 1.0]])
                out.append(marking_dict("Solid", color=col))
            elif i == n:
                out.append(marking_dict("Solid"))
            else:
                out.append(marking_dict("Dashed"))
        return out

    def spec_state_of(name, v):
        f = fields_of(v)
        if f is None or f.get(CLS) != "lanespec":
            err(name, "مشخصات خط باشد (lanespec)")
        return f["State562"]

    def lanespec(it, a):
        name = "lanespec"
        if not a:
            err(name, "lanespec(numlanes) می‌خواهد")
        nl_arg = vec_of(name, a[0], "numlanes")
        if nl_arg.size == 1:
            nl, nr = int(nl_arg[0]), 0
            if nl_arg[0] != nl or nl < 1:
                err(name, "numlanes عدد صحیح مثبت باشد")
            numlanes = np.array([[float(nl)]])
        elif nl_arg.size == 2:
            nl, nr = int(nl_arg[0]), int(nl_arg[1])
            if list(nl_arg) != [nl, nr] or nl < 1 or nr < 1:
                err(name, "numlanes دو عدد صحیح مثبت باشد")
            numlanes = np.array([[float(nl), float(nr)]])
        else:
            err(name, "numlanes اسکالر یا [NL NR] باشد")
        n = nl + nr
        opts = opts_of(name, a[1:], ["Width", "Marking",
                                     "Type"])
        if "Width" in opts:
            w = vec_of(name, opts["Width"], "Width")
            if w.size == 1:
                widths = np.full(n, w[0])
            elif w.size == n:
                widths = w.copy()
            else:
                err(name, "Width اسکالر یا به شمار خط‌ها باشد")
            if np.any(widths <= 0):
                err(name, "Width مثبت باشد")
        else:
            widths = np.full(n, 3.6)
        if "Marking" in opts:
            mv = opts["Marking"]
            if isinstance(mv, StructArray) and mv.size >= 1 \
                    and all(d.get(CLS) == "laneMarking"
                            for d in mv.flat_column_major()):
                mdicts = [dict(d) for d in
                          mv.flat_column_major()]
                if len(mdicts) == 1:
                    markings = [dict(mdicts[0])
                                for _ in range(n + 1)]
                elif len(mdicts) == n + 1:
                    markings = mdicts
                else:
                    err(name, "Marking یکی یا N+1 نشانه باشد")
            else:
                err(name, "Marking از laneMarking باشد")
        else:
            markings = default_markings(nl, nr)
        if "Type" in opts:
            tv = opts["Type"]
            if isinstance(tv, StructArray) and tv.size >= 1 \
                    and all(d.get(CLS) == "laneType"
                            for d in tv.flat_column_major()):
                tdicts = [dict(d) for d in
                          tv.flat_column_major()]
                if len(tdicts) == 1:
                    types = [dict(tdicts[0])
                             for _ in range(n)]
                elif len(tdicts) == n:
                    types = tdicts
                else:
                    err(name, "Type یکی یا به شمار خط‌ها باشد")
            else:
                err(name, "Type از laneType باشد")
        else:
            types = [lane_type_dict("Driving")
                     for _ in range(n)]
        state = {"nl": nl, "nr": nr, "widths": widths,
                 "markings": markings, "types": types}
        return struct_of([
            ("NumLanes", numlanes),
            ("Width", widths.reshape(1, n)),
            ("Marking", struct_col(MARK_FIELDS, markings)),
            ("Type", struct_col(TYPE_FIELDS, types)),
            ("State562", state),
            (CLS, "lanespec"),
        ])

    # ---------- scenario ----------
    def scenario_state(name, v):
        f = fields_of(v)
        if f is None or f.get(CLS) != "drivingScenario":
            err(name, "سناریوی رانندگی باشد "
                "(drivingScenario)")
        # time may be set through the SimulationTime field
        t = f.get("SimulationTime")
        if t is not None:
            try:
                tv = float(np.asarray(t, dtype=float)
                           .ravel()[0])
                if math.isfinite(tv) and tv >= 0:
                    f["State562"]["time"] = tv
            except (TypeError, ValueError, IndexError):
                pass
        return f, f["State562"]

    ACTOR_FIELDS = ["ActorID", "ClassID", "Name", "Position",
                    "Velocity", "Yaw", "Pitch", "Roll",
                    "AngularVelocity", "Length", "Width",
                    "Height", "EntryTime", "ExitTime",
                    "Color", CLS]

    def actor_snapshot(st):
        return {
            "ActorID": np.array([[float(st["id"])]]),
            "ClassID": np.array([[float(st["classid"])]]),
            "Name": st["name"],
            "Position": st["pos"].reshape(1, 3).copy(),
            "Velocity": st["vel"].reshape(1, 3).copy(),
            "Yaw": np.array([[st["yaw"]]]),
            "Pitch": np.array([[st["pitch"]]]),
            "Roll": np.array([[st["roll"]]]),
            "AngularVelocity": st["angvel"].reshape(1, 3)
            .copy(),
            "Length": np.array([[st["length"]]]),
            "Width": np.array([[st["width"]]]),
            "Height": np.array([[st["height"]]]),
            "EntryTime": np.array([[st["entry"]]]),
            "ExitTime": np.array([[st["exit"]]]),
            "Color": st["color"].reshape(1, 3).copy(),
            CLS: st["kind"],
        }

    def sync_scenario(f):
        st = f["State562"]
        f["SampleTime"] = np.array([[st["sample_time"]]])
        f["StopTime"] = np.array([[st["stop_time"]]])
        f["SimulationTime"] = np.array([[st["time"]]])
        f["IsRunning"] = np.array(
            [[1.0 if st["running"] else 0.0]])
        f["Actors"] = struct_col(
            ACTOR_FIELDS,
            [actor_snapshot(a) for a in st["actors"]])
        f["Barriers"] = struct_col(
            ACTOR_FIELDS,
            [actor_snapshot(b) for b in st["barriers"]])
        f["GeoReference"] = st["geo"].reshape(1, -1).copy() \
            if st["geo"].size else np.zeros((0, 0))

    def driving_scenario(it, a):
        name = "drivingScenario"
        opts = opts_of(name, a, ["SampleTime", "StopTime",
                                 "GeoReference"])
        sample = pos_of(name, opts["SampleTime"],
                        "SampleTime") \
            if "SampleTime" in opts else 0.01
        stop = pos_of(name, opts["StopTime"], "StopTime",
                      allow_inf=True) \
            if "StopTime" in opts else math.inf
        geo = vec_of(name, opts["GeoReference"],
                     "GeoReference", 3) \
            if "GeoReference" in opts else np.zeros(0)
        if geo.size:
            if not -90 <= geo[0] <= 90 or \
                    not -180 <= geo[1] <= 180:
                err(name, "GeoReference به صورت "
                    "[lat lon alt] باشد")
        state = {"sample_time": sample, "stop_time": stop,
                 "time": 0.0, "running": True, "geo": geo,
                 "roads": [], "actors": [], "barriers": [],
                 "next_id": 1}
        sc = struct_of([
            ("SampleTime", np.array([[sample]])),
            ("StopTime", np.array([[stop]])),
            ("SimulationTime", np.array([[0.0]])),
            ("IsRunning", np.array([[1.0]])),
            ("Actors", struct_col(ACTOR_FIELDS, [])),
            ("Barriers", struct_col(ACTOR_FIELDS, [])),
            ("ParkingLots", struct_col(["Name"], [])),
            ("GeoReference", geo.reshape(1, -1)
             if geo.size else np.zeros((0, 0))),
            ("State562", state),
            (CLS, "drivingScenario"),
        ])
        return sc

    def restart(it, a):
        name = "restart"
        if len(a) != 1:
            err(name, "restart(scenario) می‌خواهد")
        f, st = scenario_state(name, a[0])
        st["time"] = 0.0
        st["running"] = True
        for ac in st["actors"]:
            apply_trajectory(ac, 0.0)
        sync_scenario(f)
        return np.zeros((0, 0))

    # ---------- roads ----------
    def road_headings(centers):
        d = np.diff(centers[:, :2], axis=0)
        ang = np.degrees(np.arctan2(d[:, 1], d[:, 0]))
        return np.append(ang, ang[-1]) if len(ang) \
            else np.zeros(len(centers))

    def road_fn(it, a):
        name = "road"
        if len(a) < 2:
            err(name, "road(scenario,roadcenters) می‌خواهد")
        f, st = scenario_state(name, a[0])
        centers = arr_of(name, a[1], "roadcenters")
        if centers.shape[1] == 2:
            centers = np.hstack(
                [centers, np.zeros((len(centers), 1))])
        if centers.shape[1] != 3 or len(centers) < 2:
            err(name, "roadcenters ماتریس N-by-2 یا N-by-3 "
                "با دست‌کم دو نقطه باشد")
        if not np.all(np.isfinite(centers)):
            err(name, "roadcenters متناهی باشد")
        seg = np.diff(centers[:, :2], axis=0)
        if np.any(np.hypot(seg[:, 0], seg[:, 1]) == 0):
            err(name, "نقطه‌های پیاپی جاده یکی نباشند")
        rest = list(a[2:])
        numeric = None
        if rest and text_of(rest[0]) is None and \
                cls_of(rest[0]) != "lanespec":
            numeric = arr_of(name, rest[0],
                             "roadwidth/bankingangle")
            rest = rest[1:]
        opts = opts_of(name, rest, ["Lanes", "Heading",
                                    "Name"])
        spec = None
        banking = np.zeros(len(centers))
        if "Lanes" in opts:
            spec = spec_state_of(name, opts["Lanes"])
            width = float(spec["widths"].sum()) + 0.15
            if numeric is not None:
                b = numeric.ravel()
                if b.size == 1:
                    banking = np.full(len(centers), b[0])
                elif b.size == len(centers):
                    banking = b.copy()
                else:
                    err(name, "bankingangle اسکالر یا به "
                        "شمار نقطه‌ها باشد")
        elif numeric is not None:
            w = numeric.ravel()
            if w.size == 1:
                width = float(w[0])
            elif w.size == len(centers):
                width = float(w[0])
                # per-center width kept in state
                spec = {"widths_per_center": w.copy()}
            else:
                err(name, "roadwidth اسکالر یا به شمار "
                    "نقطه‌ها باشد")
            if np.any(w <= 0):
                err(name, "roadwidth مثبت باشد")
        else:
            width = 2 * 3.6 + 0.15
            spec = {"nl": 1, "nr": 1,
                    "widths": np.array([3.6, 3.6]),
                    "markings": default_markings(1, 1),
                    "types": [lane_type_dict("Driving")
                              for _ in range(2)]}
        if "Heading" in opts:
            heading = vec_of(name, opts["Heading"],
                             "Heading", len(centers))
        else:
            heading = road_headings(centers)
        rname = text_arg(name, opts["Name"], "Name") \
            if "Name" in opts else ""
        road_st = {"centers": centers, "width": width,
                   "banking": banking, "heading": heading,
                   "spec": spec, "name": rname,
                   "scenario": st}
        st["roads"].append(road_st)
        lanes_field = opts.get("Lanes", np.zeros((0, 0)))
        return struct_of([
            ("RoadCenters", centers.copy()),
            ("RoadWidth", np.array([[width]])),
            ("BankAngle", banking.reshape(-1, 1).copy()),
            ("Heading", heading.reshape(-1, 1).copy()),
            ("Lanes", lanes_field),
            ("Name", rname),
            ("State562", road_st),
            (CLS, "road"),
        ])

    def road_state_of(name, v):
        f = fields_of(v)
        if f is None or f.get(CLS) != "road":
            err(name, "جاده باشد (road)")
        return f["State562"]

    def offset_polyline(centers, heading, lateral):
        th = np.radians(heading)
        left = np.column_stack([-np.sin(th), np.cos(th)])
        out = centers.copy()
        out[:, :2] += left * lateral
        return out

    def lane_offsets(spec):
        """Boundary lateral offsets, leftmost first."""
        widths = spec["widths"]
        total = float(widths.sum())
        offs = [total / 2.0]
        for w in widths:
            offs.append(offs[-1] - float(w))
        return offs

    def to_ego(points, ego):
        th = math.radians(ego["yaw"])
        rel = points[:, :2] - ego["pos"][:2]
        rot = np.array([[math.cos(th), math.sin(th)],
                        [-math.sin(th), math.cos(th)]])
        out = points.copy()
        out[:, :2] = rel @ rot.T
        out[:, 2] = points[:, 2] - ego["pos"][2]
        return out

    def actor_state_of(name, v):
        f = fields_of(v)
        if f is None or f.get(CLS) not in (
                "actor", "vehicle", "barrier"):
            err(name, "بازیگر یا خودرو باشد "
                "(actor/vehicle)")
        return f, f["State562"]

    def road_boundaries(it, a):
        name = "roadBoundaries"
        if len(a) != 1:
            err(name, "roadBoundaries(scenario|actor) "
                "می‌خواهد")
        if cls_of(a[0]) == "drivingScenario":
            _, st = scenario_state(name, a[0])
            ego = None
            roads = st["roads"]
        else:
            _, ego = actor_state_of(name, a[0])
            roads = ego["scenario"]["roads"]
            apply_trajectory(ego, ego["scenario"]["time"])
        cells = []
        for rd in roads:
            for lat in (rd["width"] / 2.0,
                        -rd["width"] / 2.0):
                pts = offset_polyline(rd["centers"],
                                      rd["heading"], lat)
                if ego is not None:
                    pts = to_ego(pts, ego)
                cells.append(pts)
        return CellArray([[c] for c in cells]) if cells \
            else CellArray([], ncols=1)

    def nearest_road(ego):
        best = None
        for rd in ego["scenario"]["roads"]:
            centers = rd["centers"]
            for i in range(len(centers) - 1):
                p0 = centers[i, :2]
                p1 = centers[i + 1, :2]
                d = p1 - p0
                L2 = float(d @ d)
                u = float(np.clip(
                    (ego["pos"][:2] - p0) @ d / L2, 0, 1))
                proj = p0 + u * d
                dist = float(np.hypot(
                    *(ego["pos"][:2] - proj)))
                th = math.atan2(d[1], d[0])
                left = np.array([-math.sin(th),
                                 math.cos(th)])
                lateral = float((ego["pos"][:2] - proj)
                                @ left)
                if best is None or dist < best[0]:
                    best = (dist, rd, lateral, i, u)
        return best

    def current_lane(it, a):
        name = "currentLane"
        if len(a) != 1:
            err(name, "currentLane(actor) می‌خواهد")
        _, ego = actor_state_of(name, a[0])
        apply_trajectory(ego, ego["scenario"]["time"])
        best = nearest_road(ego)
        if best is None:
            return np.array([[0.0]])
        _, rd, lateral, _, _ = best
        spec = rd["spec"]
        if not spec or "widths" not in spec:
            return np.array([[0.0]])
        offs = lane_offsets(spec)
        for i in range(len(offs) - 1):
            if offs[i + 1] <= lateral <= offs[i]:
                return np.array([[float(i + 1)]])
        return np.array([[0.0]])

    def lane_boundaries(it, a):
        name = "laneBoundaries"
        if len(a) != 1:
            err(name, "laneBoundaries(actor) می‌خواهد")
        _, ego = actor_state_of(name, a[0])
        apply_trajectory(ego, ego["scenario"]["time"])
        best = nearest_road(ego)
        if best is None:
            return CellArray([], ncols=1)
        _, rd, lateral, _, _ = best
        spec = rd["spec"]
        if not spec or "widths" not in spec:
            return CellArray([], ncols=1)
        offs = lane_offsets(spec)
        lane = None
        for i in range(len(offs) - 1):
            if offs[i + 1] <= lateral <= offs[i]:
                lane = i
                break
        if lane is None:
            return CellArray([], ncols=1)
        cells = []
        for lat in (offs[lane], offs[lane + 1]):
            pts = offset_polyline(rd["centers"],
                                  rd["heading"], lat)
            cells.append(to_ego(pts, ego))
        return CellArray([[c] for c in cells])

    def lane_marking_vertices(it, a):
        name = "laneMarkingVertices"
        if len(a) != 1:
            err(name, "laneMarkingVertices(actor) می‌خواهد")
        _, ego = actor_state_of(name, a[0])
        apply_trajectory(ego, ego["scenario"]["time"])
        best = nearest_road(ego)
        if best is None:
            return multi_out(it, [np.zeros((0, 3)),
                                  np.zeros((0, 4))])
        _, rd, _, _, _ = best
        spec = rd["spec"]
        if not spec or "widths" not in spec:
            return multi_out(it, [np.zeros((0, 3)),
                                  np.zeros((0, 4))])
        offs = lane_offsets(spec)
        verts = []
        faces = []
        for mi, lat in enumerate(offs):
            mk = spec["markings"][mi]
            if mk["Type"] == "Unmarked":
                continue
            half = float(mk["Width"][0, 0]) / 2.0
            left = to_ego(offset_polyline(
                rd["centers"], rd["heading"], lat + half),
                ego)
            right = to_ego(offset_polyline(
                rd["centers"], rd["heading"], lat - half),
                ego)
            base = len(verts)
            for i in range(len(left)):
                verts.append(left[i])
                verts.append(right[i])
            for i in range(len(left) - 1):
                faces.append([base + 2 * i + 1,
                              base + 2 * i + 2,
                              base + 2 * i + 4,
                              base + 2 * i + 3])
        return multi_out(it, [
            np.array(verts).reshape(-1, 3),
            np.array(faces, dtype=float).reshape(-1, 4)])

    # ---------- actors ----------
    def make_actor(kind):
        def fn(it, a):
            name = kind
            if not a:
                err(name, f"{name}(scenario) می‌خواهد")
            f, st = scenario_state(name, a[0])
            keys = ["ClassID", "Name", "Position",
                    "Velocity", "Yaw", "Pitch", "Roll",
                    "AngularVelocity", "Length", "Width",
                    "Height", "EntryTime", "ExitTime",
                    "Color", "PlotColor"]
            if kind == "vehicle":
                keys += ["FrontOverhang", "RearOverhang",
                         "Wheelbase"]
            opts = opts_of(name, a[1:], keys)
            if kind == "vehicle":
                length, width, height = 4.7, 1.8, 1.4
                front, rear, wheelbase = 0.9, 1.0, 2.8
            else:
                length, width, height = 4.7, 1.8, 1.4
                front = rear = wheelbase = 0.0
            if "Length" in opts:
                length = pos_of(name, opts["Length"],
                                "Length")
            if "Width" in opts:
                width = pos_of(name, opts["Width"], "Width")
            if "Height" in opts:
                height = pos_of(name, opts["Height"],
                                "Height")
            if kind == "vehicle":
                if "FrontOverhang" in opts:
                    front = scalar_of(
                        name, opts["FrontOverhang"],
                        "FrontOverhang")
                if "RearOverhang" in opts:
                    rear = scalar_of(name, opts["RearOverhang"],
                                     "RearOverhang")
                if "Wheelbase" in opts:
                    wheelbase = pos_of(name, opts["Wheelbase"],
                                       "Wheelbase")
                elif any(k in opts for k in
                         ("Length", "FrontOverhang",
                          "RearOverhang")):
                    wheelbase = length - front - rear
                if wheelbase <= 0:
                    err(name, "Wheelbase مثبت باشد؛ Length "
                        "برابر مجموع سه جزء است")
            classid = 1
            if "ClassID" in opts:
                cv = scalar_of(name, opts["ClassID"],
                               "ClassID")
                if cv != int(cv) or cv < 0:
                    err(name, "ClassID صحیح نامنفی باشد")
                classid = int(cv)
            pos = vec_of(name, opts["Position"], "Position",
                         3) if "Position" in opts \
                else np.zeros(3)
            vel = vec_of(name, opts["Velocity"], "Velocity",
                         3) if "Velocity" in opts \
                else np.zeros(3)
            angvel = vec_of(name, opts["AngularVelocity"],
                            "AngularVelocity", 3) \
                if "AngularVelocity" in opts else np.zeros(3)
            entry = scalar_of(name, opts["EntryTime"],
                              "EntryTime") \
                if "EntryTime" in opts else 0.0
            if entry < 0 or not math.isfinite(entry):
                err(name, "EntryTime نامنفی متناهی باشد")
            exit_t = scalar_of(name, opts["ExitTime"],
                               "ExitTime") \
                if "ExitTime" in opts else math.inf
            if exit_t <= entry:
                err(name, "ExitTime پس از EntryTime باشد")
            color = color_of(
                name, opts.get("Color",
                               opts.get("PlotColor"))) \
                if ("Color" in opts or "PlotColor" in opts) \
                else np.array([[0.0, 0.447, 0.741]])
            ac = {
                "id": st["next_id"], "classid": classid,
                "name": text_arg(name, opts["Name"], "Name")
                if "Name" in opts else "",
                "pos": pos.copy(), "vel": vel.copy(),
                "yaw": scalar_of(name, opts["Yaw"], "Yaw")
                if "Yaw" in opts else 0.0,
                "pitch": scalar_of(name, opts["Pitch"],
                                   "Pitch")
                if "Pitch" in opts else 0.0,
                "roll": scalar_of(name, opts["Roll"], "Roll")
                if "Roll" in opts else 0.0,
                "angvel": angvel.copy(),
                "length": length, "width": width,
                "height": height, "entry": entry,
                "exit": exit_t, "color": color.ravel(),
                "kind": kind, "front": front, "rear": rear,
                "wheelbase": wheelbase, "traj": None,
                "scenario": st, "initial_pos": pos.copy(),
            }
            st["next_id"] += 1
            st["actors"].append(ac)
            sync_scenario(f)
            snap = actor_snapshot(ac)
            pairs = list(snap.items())
            if kind == "vehicle":
                pairs = [("FrontOverhang",
                          np.array([[front]])),
                         ("RearOverhang",
                          np.array([[rear]])),
                         ("Wheelbase",
                          np.array([[wheelbase]]))] + pairs
            pairs.append(("State562", ac))
            return struct_of(pairs)
        return fn

    def barrier_fn(it, a):
        name = "barrier"
        if len(a) < 2:
            err(name, "barrier(scenario,road) می‌خواهد")
        f, st = scenario_state(name, a[0])
        rd = road_state_of(name, a[1])
        opts = opts_of(name, a[2:], ["RoadEdge", "Length",
                                     "Width", "Height",
                                     "Name"])
        edge = text_arg(name, opts["RoadEdge"], "RoadEdge",
                        ["left", "right"]) \
            if "RoadEdge" in opts else "right"
        lat = rd["width"] / 2.0 if edge == "left" \
            else -rd["width"] / 2.0
        width = pos_of(name, opts["Width"], "Width") \
            if "Width" in opts else 0.5
        height = pos_of(name, opts["Height"], "Height") \
            if "Height" in opts else 0.8
        centers = rd["centers"]
        made = []
        for i in range(len(centers) - 1):
            mid = (centers[i] + centers[i + 1]) / 2.0
            th = math.radians(rd["heading"][i])
            left = np.array([-math.sin(th), math.cos(th)])
            pos = mid.copy()
            pos[:2] += left * lat
            seg_len = float(np.hypot(
                *(centers[i + 1, :2] - centers[i, :2])))
            b = {
                "id": st["next_id"], "classid": 0,
                "name": text_arg(name, opts["Name"], "Name")
                if "Name" in opts else "",
                "pos": pos, "vel": np.zeros(3),
                "yaw": float(rd["heading"][i]),
                "pitch": 0.0, "roll": 0.0,
                "angvel": np.zeros(3),
                "length": seg_len, "width": width,
                "height": height, "entry": 0.0,
                "exit": math.inf,
                "color": np.array([0.5, 0.5, 0.5]),
                "kind": "barrier", "front": 0.0,
                "rear": 0.0, "wheelbase": 0.0,
                "traj": None, "scenario": st,
                "initial_pos": pos.copy(), "edge": edge,
            }
            st["next_id"] += 1
            st["barriers"].append(b)
            made.append(b)
        sync_scenario(f)
        dicts = []
        for b in made:
            d = actor_snapshot(b)
            d["RoadEdge"] = edge
            d["State562"] = b
            dicts.append(d)
        fields = ACTOR_FIELDS + ["RoadEdge", "State562"]
        return struct_col(fields, dicts)

    # ---------- trajectory ----------
    def build_traj(name, ac, a, smooth):
        if len(a) < 2:
            err(name, f"{name}(actor,waypoints) می‌خواهد")
        wp = arr_of(name, a[1], "waypoints")
        if wp.shape[1] == 2:
            wp = np.hstack([wp, np.zeros((len(wp), 1))])
        if wp.shape[1] != 3 or len(wp) < 2:
            err(name, "waypoints ماتریس N-by-2 یا N-by-3 "
                "با دست‌کم دو نقطه باشد")
        if not np.all(np.isfinite(wp)):
            err(name, "waypoints متناهی باشد")
        rest = list(a[2:])
        speed = None
        wait = None
        # positional speed then waittime, unless name-value
        positional = []
        while rest and text_of(rest[0]) is None:
            positional.append(rest[0])
            rest = rest[1:]
        if len(positional) > 2:
            err(name, f"{name}(actor,waypoints,speed,"
                "waittime) می‌خواهد")
        if positional:
            speed = vec_of(name, positional[0], "speed")
        if len(positional) == 2:
            wait = vec_of(name, positional[1], "waittime")
        opts = opts_of(name, rest, ["Yaw"])
        n = len(wp)
        if speed is None:
            speeds = np.full(n, 30.0)
        elif speed.size == 1:
            speeds = np.full(n, speed[0])
        elif speed.size == n:
            speeds = speed.copy()
        else:
            err(name, "speed اسکالر یا به شمار نقطه‌ها باشد")
        if wait is None:
            waits = np.zeros(n)
        elif wait.size == 1:
            waits = np.full(n, wait[0])
        elif wait.size == n:
            waits = wait.copy()
        else:
            err(name, "waittime اسکالر یا به شمار "
                "نقطه‌ها باشد")
        if np.any(waits < 0):
            err(name, "waittime نامنفی باشد")
        yaw = None
        if "Yaw" in opts:
            yaw = vec_of(name, opts["Yaw"], "Yaw")
            if yaw.size == 1:
                yaw = np.full(n, yaw[0])
            elif yaw.size != n:
                err(name, "Yaw اسکالر یا به شمار نقطه‌ها "
                    "باشد")
        # segment schedule: wait at waypoint i, then travel
        starts = []
        durations = []
        t = ac["entry"]
        for i in range(n - 1):
            t += waits[i]
            dist = float(np.hypot(*(wp[i + 1, :2]
                                    - wp[i, :2])))
            sp = (abs(speeds[i]) + abs(speeds[i + 1])) / 2.0
            if dist == 0:
                dur = 0.0
            else:
                if sp == 0:
                    err(name, "سرعت قطعهٔ ناصفر صفر نباشد")
                dur = dist / sp
            starts.append(t)
            durations.append(dur)
            t += dur
        total = t + waits[-1]
        ac["traj"] = {
            "wp": wp, "speeds": speeds, "waits": waits,
            "yaw": yaw, "starts": np.array(starts),
            "durations": np.array(durations),
            "total": total, "smooth": smooth,
        }
        apply_trajectory(ac, ac["scenario"]["time"])
        return ac

    def apply_trajectory(ac, t):
        traj = ac.get("traj")
        if traj is None:
            return
        wp = traj["wp"]
        if t <= ac["entry"] + traj["waits"][0]:
            ac["pos"] = wp[0].copy()
            ac["vel"] = np.zeros(3)
            if traj["yaw"] is not None:
                ac["yaw"] = float(traj["yaw"][0])
            return
        for i in range(len(wp) - 1):
            start = traj["starts"][i]
            dur = traj["durations"][i]
            wait_next = traj["waits"][i + 1] \
                if i + 1 < len(wp) else 0.0
            if t < start:
                ac["pos"] = wp[i].copy()
                ac["vel"] = np.zeros(3)
                return
            if dur > 0 and t <= start + dur:
                u = (t - start) / dur
                if traj["smooth"]:
                    s = 3 * u * u - 2 * u * u * u
                    ds = (6 * u - 6 * u * u) / dur
                else:
                    s = u
                    ds = 1.0 / dur
                ac["pos"] = wp[i] + s * (wp[i + 1] - wp[i])
                ac["vel"] = ds * (wp[i + 1] - wp[i])
                if traj["yaw"] is not None:
                    ac["yaw"] = float(
                        traj["yaw"][i]
                        + s * wrap_deg(traj["yaw"][i + 1]
                                       - traj["yaw"][i]))
                else:
                    d = wp[i + 1, :2] - wp[i, :2]
                    if np.hypot(*d) > 0:
                        ac["yaw"] = float(np.degrees(
                            np.arctan2(d[1], d[0])))
                        if traj["speeds"][i] < 0:
                            ac["yaw"] = wrap_deg(
                                ac["yaw"] + 180.0)
                return
            if t <= start + dur + wait_next:
                ac["pos"] = wp[i + 1].copy()
                ac["vel"] = np.zeros(3)
                if traj["yaw"] is not None:
                    ac["yaw"] = float(traj["yaw"][i + 1])
                return
        ac["pos"] = wp[-1].copy()
        ac["vel"] = np.zeros(3)
        if traj["yaw"] is not None:
            ac["yaw"] = float(traj["yaw"][-1])

    def trajectory_fn(smooth):
        def fn(it, a):
            name = "smoothTrajectory" if smooth \
                else "trajectory"
            if not a:
                err(name, f"{name}(actor,waypoints) "
                    "می‌خواهد")
            f, ac = actor_state_of(name, a[0])
            build_traj(name, ac, a, smooth)
            snap = actor_snapshot(ac)
            for k, v in snap.items():
                if k in f:
                    f[k] = v
            return np.zeros((0, 0))
        return fn

    # ---------- poses / profiles / targets ----------
    POSE_FIELDS = ["ActorID", "Position", "Velocity",
                   "Roll", "Pitch", "Yaw", "AngularVelocity"]

    def pose_dict(ac, ego=None):
        if ego is None:
            pos = ac["pos"].reshape(1, 3).copy()
            vel = ac["vel"].reshape(1, 3).copy()
            yaw = ac["yaw"]
        else:
            pos = to_ego(ac["pos"].reshape(1, 3), ego)
            th = math.radians(ego["yaw"])
            rot = np.array([[math.cos(th), math.sin(th)],
                            [-math.sin(th),
                             math.cos(th)]])
            vel = np.zeros((1, 3))
            vel[0, :2] = rot @ (ac["vel"][:2]
                                - ego["vel"][:2])
            vel[0, 2] = ac["vel"][2] - ego["vel"][2]
            yaw = wrap_deg(ac["yaw"] - ego["yaw"])
        return {
            "ActorID": np.array([[float(ac["id"])]]),
            "Position": pos, "Velocity": vel,
            "Roll": np.array([[ac["roll"]]]),
            "Pitch": np.array([[ac["pitch"]]]),
            "Yaw": np.array([[yaw]]),
            "AngularVelocity": ac["angvel"].reshape(1, 3)
            .copy(),
        }

    def all_actors(st):
        return list(st["actors"]) + list(st["barriers"])

    def actor_poses(it, a):
        name = "actorPoses"
        if len(a) != 1:
            err(name, "actorPoses(scenario) می‌خواهد")
        _, st = scenario_state(name, a[0])
        for ac in st["actors"]:
            apply_trajectory(ac, st["time"])
        return struct_col(POSE_FIELDS,
                          [pose_dict(ac)
                           for ac in all_actors(st)])

    def origin_offset(ac):
        if ac["kind"] == "vehicle":
            x = ac["length"] / 2.0 - ac["rear"]
        else:
            x = 0.0
        return np.array([[x, 0.0, ac["height"] / 2.0]])

    PROFILE_FIELDS = ["ActorID", "ClassID", "Length",
                      "Width", "Height", "OriginOffset",
                      "MeshVertices", "MeshFaces",
                      "RCSPattern", "RCSAzimuthAngles",
                      "RCSElevationAngles"]

    def actor_profiles(it, a):
        name = "actorProfiles"
        if len(a) != 1:
            err(name, "actorProfiles(scenario) می‌خواهد")
        _, st = scenario_state(name, a[0])
        dicts = []
        for ac in all_actors(st):
            L, W, Hh = ac["length"], ac["width"], \
                ac["height"]
            ox = float(origin_offset(ac)[0, 0])
            verts = np.array([
                [ox - L / 2, -W / 2, 0],
                [ox + L / 2, -W / 2, 0],
                [ox + L / 2, W / 2, 0],
                [ox - L / 2, W / 2, 0],
                [ox - L / 2, -W / 2, Hh],
                [ox + L / 2, -W / 2, Hh],
                [ox + L / 2, W / 2, Hh],
                [ox - L / 2, W / 2, Hh]], dtype=float)
            faces = np.array([
                [1, 2, 3, 4], [5, 6, 7, 8], [1, 2, 6, 5],
                [2, 3, 7, 6], [3, 4, 8, 7], [4, 1, 5, 8]],
                dtype=float)
            dicts.append({
                "ActorID": np.array([[float(ac["id"])]]),
                "ClassID": np.array(
                    [[float(ac["classid"])]]),
                "Length": np.array([[L]]),
                "Width": np.array([[W]]),
                "Height": np.array([[Hh]]),
                "OriginOffset": origin_offset(ac),
                "MeshVertices": verts,
                "MeshFaces": faces,
                "RCSPattern": np.zeros((2, 2)),
                "RCSAzimuthAngles": np.array(
                    [[-180.0, 180.0]]),
                "RCSElevationAngles": np.array(
                    [[-90.0, 90.0]]),
            })
        return struct_col(PROFILE_FIELDS, dicts)

    def target_poses(it, a):
        name = "targetPoses"
        if len(a) != 1:
            err(name, "targetPoses(actor) می‌خواهد")
        _, ego = actor_state_of(name, a[0])
        st = ego["scenario"]
        for ac in st["actors"]:
            apply_trajectory(ac, st["time"])
        return struct_col(
            POSE_FIELDS,
            [pose_dict(ac, ego) for ac in st["actors"]
             if ac is not ego])

    def target_outlines(it, a):
        name = "targetOutlines"
        if not 1 <= len(a) <= 2:
            err(name, "targetOutlines(actor[,'Barriers']) "
                "می‌خواهد")
        _, ego = actor_state_of(name, a[0])
        barriers = False
        if len(a) == 2:
            text_arg(name, a[1], "option", ["Barriers"])
            barriers = True
        st = ego["scenario"]
        for ac in st["actors"]:
            apply_trajectory(ac, st["time"])
        targets = [ac for ac in st["actors"]
                   if ac is not ego]
        if barriers:
            targets = targets + list(st["barriers"])
        pos = []
        yaw = []
        length = []
        width = []
        offset = []
        color = []
        for ac in targets:
            pos.append(to_ego(ac["pos"].reshape(1, 3),
                              ego)[0])
            yaw.append([wrap_deg(ac["yaw"] - ego["yaw"])])
            length.append([ac["length"]])
            width.append([ac["width"]])
            offset.append(origin_offset(ac)[0])
            color.append(ac["color"])
        outs = [
            np.array(pos).reshape(-1, 3),
            np.array(yaw).reshape(-1, 1),
            np.array(length).reshape(-1, 1),
            np.array(width).reshape(-1, 1),
            np.array(offset).reshape(-1, 3),
            np.array(color).reshape(-1, 3),
        ]
        if barriers:
            outs.append(np.array(
                [[float(len(st["barriers"]))]]))
        return multi_out(it, outs)

    # ---------- vehicle dimensions / costmap ----------
    def dims_state(name, v):
        f = fields_of(v)
        if f is None or f.get(CLS) != "vehicleDimensions":
            err(name, "ابعاد خودرو باشد "
                "(vehicleDimensions)")
        return f["State562"]

    def vehicle_dimensions(it, a):
        name = "vehicleDimensions"
        rest = list(a)
        positional = []
        while rest and text_of(rest[0]) is None:
            positional.append(rest[0])
            rest = rest[1:]
        if len(positional) not in (0, 2, 3):
            err(name, "vehicleDimensions([l,w[,h]]) "
                "می‌خواهد")
        length = pos_of(name, positional[0], "length") \
            if len(positional) >= 1 else 4.7
        width = pos_of(name, positional[1], "width") \
            if len(positional) >= 2 else 1.8
        height = pos_of(name, positional[2], "height") \
            if len(positional) == 3 else 1.4
        opts = opts_of(name, rest, ["Wheelbase",
                                    "FrontOverhang",
                                    "RearOverhang",
                                    "WorldUnits"])
        front = scalar_of(name, opts["FrontOverhang"],
                          "FrontOverhang") \
            if "FrontOverhang" in opts else 0.9
        rear = scalar_of(name, opts["RearOverhang"],
                         "RearOverhang") \
            if "RearOverhang" in opts else 1.0
        if "Wheelbase" in opts:
            wheelbase = pos_of(name, opts["Wheelbase"],
                               "Wheelbase")
            if abs(wheelbase + front + rear - length) \
                    > 1e-9 and ("FrontOverhang" in opts
                                 or "RearOverhang" in opts):
                err(name, "Length برابر Wheelbase+"
                    "FrontOverhang+RearOverhang باشد")
            if "FrontOverhang" not in opts and \
                    "RearOverhang" not in opts:
                rest_len = length - wheelbase
                if rest_len <= 0:
                    err(name, "Wheelbase از Length کوچک‌تر "
                        "باشد")
                front = rest_len * 0.9 / 1.9
                rear = rest_len * 1.0 / 1.9
        elif not positional and "FrontOverhang" not in opts \
                and "RearOverhang" not in opts:
            wheelbase = 2.8
        else:
            wheelbase = length - front - rear
        if wheelbase <= 0:
            err(name, "Wheelbase مثبت باشد")
        units = text_arg(name, opts["WorldUnits"],
                         "WorldUnits",
                         ["meters", "feet"]) \
            if "WorldUnits" in opts else "meters"
        state = {"length": length, "width": width,
                 "height": height, "wheelbase": wheelbase,
                 "front": front, "rear": rear,
                 "units": units}
        return struct_of([
            ("Length", np.array([[length]])),
            ("Width", np.array([[width]])),
            ("Height", np.array([[height]])),
            ("Wheelbase", np.array([[wheelbase]])),
            ("FrontOverhang", np.array([[front]])),
            ("RearOverhang", np.array([[rear]])),
            ("WorldUnits", units),
            ("State562", state),
            (CLS, "vehicleDimensions"),
        ])

    def checker_state(name, v):
        f = fields_of(v)
        if f is None or f.get(CLS) != \
                "inflationCollisionChecker":
            err(name, "پیکربندی بررسی برخورد باشد "
                "(inflationCollisionChecker)")
        return f["State562"]

    def circle_geometry(dims, n):
        length = dims["length"]
        radius = 0.5 * math.hypot(length / n,
                                  dims["width"])
        lo = -dims["rear"]
        centers = lo + (np.arange(n) + 0.5) * length / n
        return centers, radius

    def inflation_checker(it, a):
        name = "inflationCollisionChecker"
        if not 1 <= len(a) <= 2:
            err(name, "inflationCollisionChecker(dims"
                "[,numCircles]) می‌خواهد")
        dims = dims_state(name, a[0])
        n = 3
        if len(a) == 2:
            nv = scalar_of(name, a[1], "numCircles")
            if nv != int(nv) or nv < 1:
                err(name, "numCircles عدد صحیح مثبت باشد")
            n = int(nv)
        centers, radius = circle_geometry(dims, n)
        state = {"dims": dims, "n": n, "centers": centers,
                 "radius": radius}
        return struct_of([
            ("VehicleDimensions", a[0]),
            ("NumCircles", np.array([[float(n)]])),
            ("InflationRadius", np.array([[radius]])),
            ("CircleCenters", centers.reshape(1, n)),
            ("State562", state),
            (CLS, "inflationCollisionChecker"),
        ])

    def costmap_state(name, v):
        f = fields_of(v)
        if f is None or f.get(CLS) != "vehicleCostmap":
            err(name, "نقشهٔ هزینهٔ خودرو باشد "
                "(vehicleCostmap)")
        st = f["State562"]
        # CollisionChecker may be assigned through the field
        cc = f.get("CollisionChecker")
        if isinstance(cc, StructArray) and \
                cls_of(cc) == "inflationCollisionChecker":
            st["checker"] = checker_state(name, cc)
            st["checker_obj"] = cc
        return f, st

    def sync_costmap(f):
        st = f["State562"]
        rows, cols = st["costs"].shape
        f["Costmap"] = st["costs"].copy()
        f["CellSize"] = np.array([[st["cell"]]])
        f["MapLocation"] = st["loc"].reshape(1, 2).copy()
        f["MapSize"] = np.array(
            [[rows * st["cell"], cols * st["cell"]]])
        f["MapExtent"] = np.array([[
            st["loc"][0], cols * st["cell"],
            st["loc"][1], rows * st["cell"]]])
        f["FreeThreshold"] = np.array([[st["free"]]])
        f["OccupiedThreshold"] = np.array(
            [[st["occupied"]]])

    def vehicle_costmap(it, a):
        name = "vehicleCostmap"
        if not a:
            err(name, "vehicleCostmap(costvalues) می‌خواهد")
        costs = arr_of(name, a[0], "costvalues")
        if costs.size == 0 or not np.all(
                np.isfinite(costs)):
            err(name, "costvalues ماتریس متناهی ناتهی باشد")
        if np.any(costs < 0) or np.any(costs > 1):
            err(name, "costvalues در بازهٔ 0 تا 1 باشد")
        opts = opts_of(name, a[1:], ["CellSize",
                                     "MapLocation",
                                     "FreeThreshold",
                                     "OccupiedThreshold",
                                     "CollisionChecker"])
        cell = pos_of(name, opts["CellSize"], "CellSize") \
            if "CellSize" in opts else 1.0
        loc = vec_of(name, opts["MapLocation"],
                     "MapLocation", 2) \
            if "MapLocation" in opts else np.zeros(2)
        free = scalar_of(name, opts["FreeThreshold"],
                         "FreeThreshold") \
            if "FreeThreshold" in opts else 0.2
        occupied = scalar_of(name, opts["OccupiedThreshold"],
                             "OccupiedThreshold") \
            if "OccupiedThreshold" in opts else 0.65
        if not 0 <= free < occupied <= 1:
            err(name, "آستانه‌ها 0<=Free<Occupied<=1 باشند")
        checker = None
        checker_obj = np.zeros((0, 0))
        if "CollisionChecker" in opts:
            checker = checker_state(
                name, opts["CollisionChecker"])
            checker_obj = opts["CollisionChecker"]
        state = {"costs": costs.copy(), "cell": cell,
                 "loc": loc.copy(), "free": free,
                 "occupied": occupied, "checker": checker,
                 "checker_obj": checker_obj}
        cm = struct_of([
            ("Costmap", costs.copy()),
            ("CellSize", np.array([[cell]])),
            ("MapLocation", loc.reshape(1, 2)),
            ("MapSize", np.zeros((1, 2))),
            ("MapExtent", np.zeros((1, 4))),
            ("FreeThreshold", np.array([[free]])),
            ("OccupiedThreshold", np.array([[occupied]])),
            ("CollisionChecker", checker_obj),
            ("State562", state),
            (CLS, "vehicleCostmap"),
        ])
        sync_costmap(fields_of(cm))
        return cm

    def cell_index(st, xy):
        rows, cols = st["costs"].shape
        c = np.floor((xy[:, 0] - st["loc"][0])
                     / st["cell"]).astype(int)
        r_from_bottom = np.floor(
            (xy[:, 1] - st["loc"][1]) / st["cell"]).astype(int)
        r = rows - 1 - r_from_bottom
        inside = (r >= 0) & (r < rows) & (c >= 0) \
            & (c < cols)
        return r, c, inside

    def cell_centers(st):
        rows, cols = st["costs"].shape
        xs = st["loc"][0] + (np.arange(cols) + 0.5) \
            * st["cell"]
        ys = st["loc"][1] + (rows - np.arange(rows) - 0.5) \
            * st["cell"]
        xx, yy = np.meshgrid(xs, ys)
        return np.column_stack([xx.ravel(), yy.ravel()])

    def get_costs(it, a):
        name = "getCosts"
        if len(a) != 2:
            err(name, "getCosts(costmap,xy) می‌خواهد")
        _, st = costmap_state(name, a[0])
        xy = arr_of(name, a[1], "xy")
        if xy.shape[1] != 2:
            err(name, "xy ماتریس N-by-2 باشد")
        r, c, inside = cell_index(st, xy)
        out = np.full((len(xy), 1), np.nan)
        out[inside, 0] = st["costs"][r[inside], c[inside]]
        return out

    def set_costs(it, a):
        name = "setCosts"
        if len(a) != 3:
            err(name, "setCosts(costmap,xy,costs) می‌خواهد")
        f, st = costmap_state(name, a[0])
        xy = arr_of(name, a[1], "xy")
        if xy.shape[1] != 2:
            err(name, "xy ماتریس N-by-2 باشد")
        vals = vec_of(name, a[2], "costs")
        if vals.size == 1:
            vals = np.full(len(xy), vals[0])
        if vals.size != len(xy):
            err(name, "costs اسکالر یا به شمار نقطه‌ها باشد")
        if np.any(vals < 0) or np.any(vals > 1):
            err(name, "costs در بازهٔ 0 تا 1 باشد")
        r, c, inside = cell_index(st, xy)
        if not np.all(inside):
            err(name, "نقطه‌ای بیرون نقشه است")
        st["costs"][r, c] = vals
        sync_costmap(f)
        return np.zeros((0, 0))

    def check_map(occupied_want):
        def fn(it, a):
            name = "checkOccupied" if occupied_want \
                else "checkFree"
            if len(a) != 2:
                err(name, f"{name}(costmap,poses) می‌خواهد")
            _, st = costmap_state(name, a[0])
            poses = arr_of(name, a[1], "poses")
            if poses.shape[1] not in (2, 3):
                err(name, "poses ماتریس N-by-2 یا "
                    "N-by-3 باشد")
            if not np.all(np.isfinite(poses)):
                err(name, "poses متناهی باشد")
            out = np.zeros((len(poses), 1), dtype=bool)
            centers = cell_centers(st)
            occ_mask = (st["costs"].ravel()
                        > st["occupied"])
            occ_centers = centers[occ_mask]
            for i, pose in enumerate(poses):
                if poses.shape[1] == 3 and \
                        st["checker"] is not None:
                    chk = st["checker"]
                    th = pose[2]
                    direction = np.array([math.cos(th),
                                          math.sin(th)])
                    circle_xy = pose[:2] + np.outer(
                        chk["centers"], direction)
                    r, c, inside = cell_index(st, circle_xy)
                    if not np.all(inside):
                        occ = True
                    elif len(occ_centers) == 0:
                        occ = False
                    else:
                        d = np.hypot(
                            circle_xy[:, None, 0]
                            - occ_centers[None, :, 0],
                            circle_xy[:, None, 1]
                            - occ_centers[None, :, 1])
                        occ = bool(np.any(
                            d <= chk["radius"]))
                    out[i, 0] = occ if occupied_want \
                        else not occ
                else:
                    r, c, inside = cell_index(
                        st, pose[:2].reshape(1, 2))
                    if not inside[0]:
                        out[i, 0] = occupied_want
                    else:
                        cost = st["costs"][r[0], c[0]]
                        out[i, 0] = cost > st["occupied"] \
                            if occupied_want \
                            else cost < st["free"]
            return out
        return fn

    # ---------- registration ----------
    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("drivingScenario", driving_scenario,
        "scenario = drivingScenario(Name,Value)\n"
        "سناریوی رانندگی؛ SampleTime پیش‌فرض 0.01 و "
        "StopTime پیش‌فرض Inf.\n"
        "مثال: sc = drivingScenario('SampleTime',0.1,"
        "'StopTime',60); s = sc.SampleTime")
    reg("road", road_fn,
        "rd = road(scenario,roadcenters[,roadwidth])\n"
        "افزودن جاده؛ با 'Lanes' و lanespec خط‌ها مشخص "
        "می‌شود.\n"
        "مثال: sc = drivingScenario(); "
        "rd = road(sc,[-10 0 0;45 -20 0]); s = rd.RoadWidth")
    reg("lanespec", lanespec,
        "ls = lanespec(numlanes,Name,Value)\n"
        "مشخصات خط‌های جاده؛ Width پیش‌فرض 3.6 و "
        "numlanes اسکالر یا [NL NR].\n"
        "مثال: ls = lanespec([2 2]); s = ls.Width(1)")
    reg("laneMarking", lane_marking,
        "lm = laneMarking(type,Name,Value)\n"
        "نشانهٔ خط جاده؛ Width پیش‌فرض 0.15.\n"
        "مثال: lm = laneMarking('Solid','Width',0.3); "
        "s = lm.Width")
    reg("laneType", lane_type,
        "lt = laneType(type,Name,Value)\n"
        "گونهٔ خط جاده با رنگ و Strength پیش‌فرض.\n"
        "مثال: lt = laneType('Parking','Color',[1 0 0],"
        "'Strength',0.1); s = lt.Strength")
    reg("actor", make_actor("actor"),
        "ac = actor(scenario,Name,Value)\n"
        "افزودن بازیگر به سناریو.\n"
        "مثال: sc = drivingScenario(); "
        "ac = actor(sc,'ClassID',3,'Position',[706 376 0]',"
        "'Length',2,'Width',0.45,'Height',1.5); "
        "s = ac.ActorID")
    reg("vehicle", make_actor("vehicle"),
        "v = vehicle(scenario,Name,Value)\n"
        "افزودن خودرو؛ پیش‌فرض 4.7 در 1.8 در 1.4 و "
        "Wheelbase برابر 2.8.\n"
        "مثال: sc = drivingScenario(); "
        "v = vehicle(sc,'ClassID',1,'Position',[700 0 0],"
        "'Length',3,'Width',2,'Height',1.6); s = v.Length")
    reg("barrier", barrier_fn,
        "b = barrier(scenario,road,'RoadEdge','left')\n"
        "مانع لبهٔ جاده به قطعه‌های بازیگر.\n"
        "مثال: sc = drivingScenario(); "
        "rd = road(sc,[0 0 0;40 0 0]); "
        "b = barrier(sc,rd); s = numel(b)")
    reg("trajectory", trajectory_fn(False),
        "trajectory(actor,waypoints[,speed,waittime])\n"
        "مسیر خطی بازیگر؛ سرعت پیش‌فرض 30.\n"
        "مثال: sc = drivingScenario(); v = vehicle(sc); "
        "trajectory(v,[0 0;30 0],10); "
        "p = actorPoses(sc); s = p(1).Position(1)")
    reg("smoothTrajectory", trajectory_fn(True),
        "smoothTrajectory(actor,waypoints[,speed,waittime])\n"
        "مسیر هموار بازیگر با سرعت پیش‌فرض 30.\n"
        "مثال: sc = drivingScenario(); v = vehicle(sc); "
        "smoothTrajectory(v,[0 0;30 0],10); "
        "p = actorPoses(sc); s = p(1).Position(1)")
    reg("restart", restart,
        "restart(scenario)\n"
        "بازنشانی زمان شبیه‌سازی به صفر.\n"
        "مثال: sc = drivingScenario(); restart(sc); "
        "s = sc.SimulationTime")
    reg("actorPoses", actor_poses,
        "poses = actorPoses(scenario)\n"
        "موقعیت و سرعت و جهت همهٔ بازیگرها و مانع‌ها.\n"
        "مثال: sc = drivingScenario(); v = vehicle(sc); "
        "p = actorPoses(sc); s = numel(p)")
    reg("actorProfiles", actor_profiles,
        "profiles = actorProfiles(scenario)\n"
        "ابعاد و مش مکعب بازیگرها.\n"
        "مثال: sc = drivingScenario(); v = vehicle(sc); "
        "p = actorProfiles(sc); s = p(1).Length")
    reg("roadBoundaries", road_boundaries,
        "rb = roadBoundaries(scenario|actor)\n"
        "مرزهای جاده؛ برای بازیگر در چارچوب خودش.\n"
        "مثال: sc = drivingScenario(); "
        "road(sc,[0 0 0;40 0 0]); rb = roadBoundaries(sc); "
        "s = numel(rb)")
    reg("currentLane", current_lane,
        "lane = currentLane(actor)\n"
        "شمارهٔ خط کنونی بازیگر از چپ، صفر بیرون جاده.\n"
        "مثال: sc = drivingScenario(); "
        "road(sc,[0 0 0;40 0 0]); "
        "v = vehicle(sc,'Position',[20 1.8 0]); "
        "s = currentLane(v)")
    reg("laneBoundaries", lane_boundaries,
        "lb = laneBoundaries(actor)\n"
        "دو مرز خط کنونی در چارچوب بازیگر.\n"
        "مثال: sc = drivingScenario(); "
        "road(sc,[0 0 0;40 0 0]); "
        "v = vehicle(sc,'Position',[20 1.8 0]); "
        "lb = laneBoundaries(v); s = numel(lb)")
    reg("laneMarkingVertices", lane_marking_vertices,
        "[vertices,faces] = laneMarkingVertices(actor)\n"
        "رأس‌ها و وجه‌های نوار نشانه‌های خط.\n"
        "مثال: sc = drivingScenario(); "
        "road(sc,[0 0 0;40 0 0]); "
        "v = vehicle(sc,'Position',[20 0 0]); "
        "[verts,faces] = laneMarkingVertices(v); "
        "s = size(verts,1)", (-1, 2))
    reg("targetPoses", target_poses,
        "poses = targetPoses(actor)\n"
        "ژست بازیگرهای دیگر در چارچوب بازیگر میزبان.\n"
        "مثال: sc = drivingScenario(); a = vehicle(sc); "
        "b = vehicle(sc,'Position',[10 0 0]); "
        "p = targetPoses(a); s = p(1).Position(1)")
    reg("targetOutlines", target_outlines,
        "[pos,yaw,len,wid,offset,color] = "
        "targetOutlines(actor)\n"
        "چارچوب هدف‌ها در چارچوب میزبان.\n"
        "مثال: sc = drivingScenario(); a = vehicle(sc); "
        "b = vehicle(sc,'Position',[10 0 0]); "
        "[pos,yaw] = targetOutlines(a); s = pos(1,1)",
        (-1, 7))
    reg("vehicleDimensions", vehicle_dimensions,
        "dims = vehicleDimensions([l,w[,h]],Name,Value)\n"
        "ابعاد خودرو؛ Length برابر Wheelbase+"
        "FrontOverhang+RearOverhang.\n"
        "مثال: d = vehicleDimensions(2.2,0.6,1.5,"
        "'FrontOverhang',0.37,'RearOverhang',0.32,"
        "'Wheelbase',1.51); s = d.Wheelbase")
    reg("vehicleCostmap", vehicle_costmap,
        "map = vehicleCostmap(costvalues,Name,Value)\n"
        "نقشهٔ هزینهٔ پیرامون خودرو با CellSize و "
        "MapLocation و آستانه‌ها.\n"
        "مثال: m = vehicleCostmap(zeros(4,5),"
        "'CellSize',0.5); s = m.CellSize")
    reg("inflationCollisionChecker", inflation_checker,
        "cc = inflationCollisionChecker(dims[,numCircles])\n"
        "تقریب بدنه با دایره‌ها برای بررسی برخورد.\n"
        "مثال: cc = inflationCollisionChecker("
        "vehicleDimensions(5,3),3); s = cc.NumCircles")
    reg("checkFree", check_map(False),
        "free = checkFree(costmap,poses)\n"
        "آزادبودن نقطه‌ها یا ژست‌های خودرو در نقشه.\n"
        "مثال: m = vehicleCostmap(zeros(4,4)); "
        "s = double(checkFree(m,[0.5 0.5]))")
    reg("checkOccupied", check_map(True),
        "occ = checkOccupied(costmap,poses)\n"
        "اشغال نقطه‌ها یا ژست‌های خودرو در نقشه.\n"
        "مثال: m = vehicleCostmap(ones(4,4)); "
        "s = double(checkOccupied(m,[0.5 0.5]))")
    reg("getCosts", get_costs,
        "costs = getCosts(costmap,xy)\n"
        "هزینهٔ خانه‌های نقشه در نقطه‌های خواسته.\n"
        "مثال: m = vehicleCostmap(0.5*ones(4,4)); "
        "s = getCosts(m,[0.5 0.5])")
    reg("setCosts", set_costs,
        "setCosts(costmap,xy,costs)\n"
        "نشاندن هزینهٔ خانه‌های نقشه.\n"
        "مثال: m = vehicleCostmap(zeros(4,4)); "
        "setCosts(m,[0.5 0.5],1); s = getCosts(m,[0.5 0.5])")
    return S
