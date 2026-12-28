# -*- coding: utf-8 -*-
"""گام ۵۶۵ — رسیدگی به کاتالوگ D1 تا D8 هستهٔ Automated
Driving Toolbox گام ۵۶۲.

قراردادها از صفحه‌های رسمی MathWorks خوانده شد:
advance(scenario) یک گام SampleTime پیش می‌رود و isRunning
منطقی برمی‌گرداند و شبیه‌سازی با گذشتن از StopTime یا رسیدن
بازیگری به پایان مسیرش می‌ایستد و IsRunning و Actors و
Barriers و ParkingLots فقط‌خواندنی‌اند و کلاس‌ها
drivingScenario و driving.scenario.Vehicle و
driving.scenario.Barrier و driving.scenario.ParkingLot
هستند و ویژگی رنگ بازیگر PlotColor است و Mesh و
RCSPattern و RCSAzimuthAngles برابر [-180 180] و
RCSElevationAngles برابر [-90 90] دارد؛
smoothTrajectory با TimeOfArrival (از R2024b) و Course و
Yaw (با NaN بی‌قید) و Jerk دست‌کم 0.1 و MotionDirection و
ReferenceSteerPosition برابر rear-axle یا front-axle (فقط
خودرو) و InitialHeading فقط با front-axle و سرعت منفی
حرکت وارونه و جدایی جهت با سرعت صفر؛
vehicleCostmap(mapWidth,mapLength[,costVal]) و
vehicleCostmap(occMap) و هزینهٔ پیش‌فرض
(FreeThreshold+OccupiedThreshold)/2 برابر 0.425 و
FreeThreshold برابر 0.2 و OccupiedThreshold برابر 0.65 و
CellSize پیش‌فرض 1 و پس از ساخت فقط‌خواندنی و MapSize
برابر [nrows ncols] و MapExtent برابر [xmin xmax ymin
ymax] و مثال vehicleCostmap(10,20,0.5,'CellSize',0.5) با
MapSize برابر [40 20] و MapExtent برابر [0 10 0 20] و
getCosts(costmap) ماتریس کامل و getCosts(costmap,xy) و
صورت grid مستند نیست؛ pathPlannerRRT(costmap,Name,Value)
با GoalTolerance و GoalBias و ConnectionMethod برابر
Dubins یا Reeds-Shepp و MaxConnectionDistance و
MinTurningRadius و MinIterations و MaxIterations و
plan(planner,startPose,goalPose) با ژست [x y Theta] به
درجه؛ compositeLaneSpec(lsArray) با SegmentRange و
Connector و laneSpecConnector با TaperShape برابر Linear
(پیش‌فرض) یا None و TaperLength با پیش‌فرض کوچک‌ترِ 241
متر یا 75 درصد طول قطعه و Position برابر Right یا Left یا
Both و مثال lanespec(3) و lanespec(2) با رابط
Position برابر Left و TaperLength برابر 30؛
parkingLot(scenario,vertices,ParkingSpace=parkingSpace)
و parkingSpace با Width پیش‌فرض 2.6 و Length پیش‌فرض 5.5
و Angle پیش‌فرض 90 و MarkingWidth پیش‌فرض 0.15 و
insertParkingSpaces(lot,space[,numSpaces],Edge=edge) و
صورت Position و Rows و Offset و یکی از Edge یا Position
واجب است؛ visionDetectionGenerator با SensorIndex و
UpdateInterval پیش‌فرض 0.1 و SensorLocation پیش‌فرض
[3.4 0] و Height پیش‌فرض 1.1 و DetectorOutput پیش‌فرض
'Objects only' و FieldOfView و MaxRange و فراخوان
[dets,numValid] = sensor(poses,time)؛
drivingRadarDataGenerator(id) با SensorIndex پیش‌فرض 0 و
UpdateRate پیش‌فرض 10 و MountingLocation پیش‌فرض
[3.4 0 0.2] و MountingAngles پیش‌فرض [0 0 0] و
FieldOfView و RangeLimits؛ ultrasonicDetectionGenerator
با MountingLocation و MountingAngles و FieldOfView و
UpdateRate و DetectionRange؛ addSensors(scenario,
{sensors},hostVehicleID) و targetPoses(scenario,
sensorIndex)؛ roadNetwork(scenario,'OpenDRIVE',filename)
و 'OpenStreetMap' و 'HEREHDLiveMap' و 'ZenrinJapanMap'؛
export(scenario,'OpenDRIVE',filename) و
export(scenario,'OpenSCENARIO',filename)؛
record(scenario) با rec.SimulationTime؛ chasePlot(ac)؛
barrier با SegmentLength و SegmentGap و RoadEdgeOffset و
PlotColor؛ laneMarking با کلاس‌های LaneMarking و
SolidMarking و DashedMarking و CompoundMarking.
ثبت با glob خودکار ext_*.py است و این ماژول پس از
ext_fuzz562 بار می‌شود؛ mr.py دست نخورده و قلاب انتساب
_HANDLE_STRUCT_ASSIGN_HOOK و قلاب فراخوان
_STRUCT_CALL_HOOK با زنجیرهٔ قلاب پیشین به کار می‌رود.

D1 بسته: انتساب ویژگی بازیگر و سناریو و ابعاد خودرو و
نقشهٔ هزینه و حسگرها بی‌درنگ حالت مشترک و همهٔ
نسخه‌های ثبت‌شده و عکس scenario.Actors را همگام می‌کند.
D2 بسته: class و isa و isobject و fieldnames و
properties و disp و copy و get و set برای شیءهای ADT و
جهش از راه alias دیده می‌شود.
D3 بسته: advance روی drivingScenario گام می‌زند و در
StopTime و پایان مسیر می‌ایستد؛ صورت UAV به پیاده‌سازی
پیشین واگذار می‌شود. record نیز ساخته شد.
D4 نیمه: visionDetectionGenerator و
drivingRadarDataGenerator و ultrasonicDetectionGenerator
و addSensors و targetPoses(scenario,sensorIndex) و
chasePlot و roadNetwork برای OpenDRIVE و OpenStreetMap
و export برای OpenDRIVE و OpenSCENARIO ساخته شد.
مانده: drivingScenarioDesigner و lidarPointCloudGenerator
و سرویس‌های HERE و Zenrin و وفاداری کامل قالب‌های
OpenDRIVE و OpenSCENARIO و نویز و انسداد حسگرها.
D5 نیمه: TimeOfArrival و Course و Yaw با NaN و Jerk و
MotionDirection و ReferenceSteerPosition و
InitialHeading ساخته شد. مانده: پروفایل jerk واقعی
MathWorks و هندسهٔ front-axle کامل نیست؛ هموارسازی
smoothstep قطعه‌ای ماند تا شاهد گام ۵۶۲ نشکند.
D6 نیمه: getCosts(costmap) کامل و
vehicleCostmap(width,length[,costVal]) و صورت occMap و
pathPlannerRRT و plan و checkPathValidity ساخته شد؛
صورت grid در سند نیست و رد می‌شود. مانده: کنترل‌کننده‌های
جانبی و طولی Stanley بلوک سیمولینک‌اند نه تابع MATLAB و
ساخته نشدند و اتصال Dubins و Reeds-Shepp تقریب خطی است.
D7 نیمه: compositeLaneSpec و laneSpecConnector و
parkingLot و parkingSpace و insertParkingSpaces و
parkingLaneMarkingVertices و اثر بانکینگ و Heading و
قطعه‌بندی barrier با SegmentLength ساخته شد. مانده:
گروه جاده و تقاطع و taper کامل هندسی نیست.
D8 جزئی: MapExtent و MapSize و آستانه‌ها و CellSize و
هزینهٔ پیش‌فرض و PlotColor و کلاس نشانه از سند وارسی و
اصلاح شد. مانده‌های برچسب‌خورده در compat565-fa.md است؛
برابری عددی با MATLAB زنده وارسی نشده است.
"""

import math
import os
import random
import xml.etree.ElementTree as _ET


def register(H):
    import copy as _copy

    import mr as _mr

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
    INTERNAL = {CLS, "State562"}
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    ORIG_CAT = {}
    for _t, _ns in _mr._HELP_CATEGORIES:
        for _n in _ns:
            ORIG_CAT[_n] = _t
    PREV_HOOK = getattr(
        _mr, "_HANDLE_STRUCT_ASSIGN_HOOK", None)
    PREV_CALL = getattr(_mr, "_STRUCT_CALL_HOOK", None)

    CLASS_OF = {
        "drivingScenario": "drivingScenario",
        "vehicle": "driving.scenario.Vehicle",
        "actor": "driving.scenario.Actor",
        "barrier": "driving.scenario.Barrier",
        "road": "driving.scenario.Road",
        "lanespec": "lanespec",
        "laneType": "laneType",
        "vehicleDimensions": "vehicleDimensions",
        "vehicleCostmap": "vehicleCostmap",
        "inflationCollisionChecker":
            "driving.costmap.InflationCollisionChecker",
        "compositeLaneSpec": "compositeLaneSpec",
        "laneSpecConnector": "laneSpecConnector",
        "parkingLot": "driving.scenario.ParkingLot",
        "parkingSpace": "parkingSpace",
        "pathPlannerRRT": "pathPlannerRRT",
        "drivingPath": "driving.Path",
        "visionDetectionGenerator":
            "visionDetectionGenerator",
        "drivingRadarDataGenerator":
            "drivingRadarDataGenerator",
        "ultrasonicDetectionGenerator":
            "ultrasonicDetectionGenerator",
    }
    HANDLE_CLS = {
        "drivingScenario", "vehicle", "actor", "barrier",
        "road", "parkingLot", "vehicleCostmap",
        "pathPlannerRRT", "visionDetectionGenerator",
        "drivingRadarDataGenerator",
        "ultrasonicDetectionGenerator",
    }
    # id(state) -> {"cls", "state", "dicts": [field dicts]}
    REG = {}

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

    def is_adt(v):
        return cls_of(v) in CLASS_OF or \
            cls_of(v) == "laneMarking"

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
            return np.array(COLORS[key], dtype=float)
        a = vec_of(name, v, what, 3)
        if np.any(a < 0) or np.any(a > 1):
            err(name, f"{what} در بازهٔ 0 تا 1 باشد")
        return a

    def wrap_deg(x):
        return (x + 180.0) % 360.0 - 180.0

    # ---------- registry / synchronisation (D1/D2) -------
    def register_fields(f):
        if not isinstance(f, dict):
            return None
        cls = f.get(CLS)
        st = f.get("State562")
        if cls not in CLASS_OF and cls != "laneMarking":
            return None
        if not isinstance(st, dict):
            return None
        ent = REG.get(id(st))
        if ent is None or ent["state"] is not st:
            ent = {"cls": cls, "state": st, "dicts": []}
            REG[id(st)] = ent
        if not any(d is f for d in ent["dicts"]):
            ent["dicts"].append(f)
        return ent

    def register_obj(obj):
        if isinstance(obj, StructArray):
            for d in obj.flat_column_major():
                register_fields(d)
        return obj

    def dicts_of(st):
        ent = REG.get(id(st))
        if ent is None or ent["state"] is not st:
            return []
        return ent["dicts"]

    ACTOR_FIELDS = [
        "ActorID", "ClassID", "Name", "Position",
        "Velocity", "Yaw", "Pitch", "Roll",
        "AngularVelocity", "Length", "Width", "Height",
        "EntryTime", "ExitTime", "Color", "PlotColor",
        "Mesh", "RCSPattern", "RCSAzimuthAngles",
        "RCSElevationAngles", CLS, "State562"]

    def actor_snapshot(st):
        color = st["color"].reshape(1, 3).copy()
        return {
            "ActorID": np.array([[float(st["id"])]]),
            "ClassID": np.array([[float(st["classid"])]]),
            "Name": st["name"],
            "Position": st["pos"].reshape(1, 3).copy(),
            "Velocity": st["vel"].reshape(1, 3).copy(),
            "Yaw": np.array([[st["yaw"]]]),
            "Pitch": np.array([[st["pitch"]]]),
            "Roll": np.array([[st["roll"]]]),
            "AngularVelocity":
                st["angvel"].reshape(1, 3).copy(),
            "Length": np.array([[st["length"]]]),
            "Width": np.array([[st["width"]]]),
            "Height": np.array([[st["height"]]]),
            "EntryTime": np.array([[st["entry"]]]),
            "ExitTime": np.array([[st["exit"]]]),
            "Color": color,
            "PlotColor": color.copy(),
            "Mesh": st.get("mesh", np.zeros((0, 0))),
            "RCSPattern": st.get(
                "rcs_pattern", np.zeros((2, 2))),
            "RCSAzimuthAngles": st.get(
                "rcs_az", np.array([[-180.0, 180.0]])),
            "RCSElevationAngles": st.get(
                "rcs_el", np.array([[-90.0, 90.0]])),
            CLS: st["kind"],
            "State562": st,
        }

    def vehicle_snapshot(st):
        snap = actor_snapshot(st)
        out = {
            "FrontOverhang": np.array([[st["front"]]]),
            "RearOverhang": np.array([[st["rear"]]]),
            "Wheelbase": np.array([[st["wheelbase"]]]),
        }
        out.update(snap)
        return out

    def snapshot_of(st):
        return vehicle_snapshot(st) \
            if st["kind"] == "vehicle" \
            else actor_snapshot(st)

    def sync_actor(st):
        snap = snapshot_of(st)
        for f in dicts_of(st):
            keep = {k: f[k] for k in ("RoadEdge",)
                    if k in f}
            f.update(snap)
            f.update(keep)
            register_fields(f)

    def parking_snapshot(lot):
        return {
            "Name": lot.get("name", ""),
            "Vertices": lot["vertices"].copy(),
            "ParkingSpaces": struct_col(
                SPACE_FIELDS,
                [space_snapshot(s)
                 for s in lot.get("spaces", [])]),
            CLS: "parkingLot",
            "State562": lot,
        }

    SPACE_FIELDS = ["Type", "Width", "Length", "Angle",
                    "MarkingColor", "MarkingWidth",
                    "MarkingStrength", "Center",
                    "Orientation", CLS, "State562"]

    def space_snapshot(sp):
        return {
            "Type": sp["type"],
            "Width": np.array([[sp["width"]]]),
            "Length": np.array([[sp["length"]]]),
            "Angle": np.array([[sp["angle"]]]),
            "MarkingColor":
                sp["marking_color"].reshape(1, 3).copy(),
            "MarkingWidth": np.array([[sp["marking_width"]]]),
            "MarkingStrength":
                np.array([[sp["marking_strength"]]]),
            "Center": sp.get("center", np.zeros(2))
            .reshape(1, 2).copy()
            if isinstance(sp.get("center"), np.ndarray)
            else np.zeros((1, 2)),
            "Orientation":
                np.array([[sp.get("orientation", 0.0)]]),
            CLS: "parkingSpace",
            "State562": sp,
        }

    def sync_scenario(st):
        for f in dicts_of(st):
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
            lots = st.get("parking_lots", [])
            f["ParkingLots"] = struct_col(
                ["Name", "Vertices", "ParkingSpaces",
                 CLS, "State562"],
                [parking_snapshot(lot) for lot in lots])
            f["GeoReference"] = st["geo"].reshape(1, -1) \
                .copy() if st["geo"].size \
                else np.zeros((0, 0))
            register_fields(f)

    def sync_all_actors(st):
        for ac in st["actors"] + st["barriers"]:
            apply_trajectory(ac, st["time"])
            sync_actor(ac)
        sync_scenario(st)

    def sync_road(rd):
        for f in dicts_of(rd):
            f["RoadCenters"] = rd["centers"].copy()
            f["RoadWidth"] = np.array([[rd["width"]]])
            f["BankAngle"] = rd["banking"].reshape(-1, 1) \
                .copy()
            f["Heading"] = rd["heading"].reshape(-1, 1) \
                .copy()
            f["Name"] = rd["name"]
            if "lanes_obj" in rd:
                f["Lanes"] = rd["lanes_obj"]
            register_fields(f)

    def sync_costmap(st):
        rows, cols = st["costs"].shape
        for f in dicts_of(st):
            f["Costmap"] = st["costs"].copy()
            f["CellSize"] = np.array([[st["cell"]]])
            f["MapLocation"] = st["loc"].reshape(1, 2).copy()
            # documented: MapSize [nrows ncols],
            # MapExtent [xmin xmax ymin ymax]
            f["MapSize"] = np.array(
                [[float(rows), float(cols)]])
            f["MapExtent"] = np.array([[
                st["loc"][0],
                st["loc"][0] + cols * st["cell"],
                st["loc"][1],
                st["loc"][1] + rows * st["cell"]]])
            f["FreeThreshold"] = np.array([[st["free"]]])
            f["OccupiedThreshold"] = np.array(
                [[st["occupied"]]])
            if st.get("checker_obj") is not None:
                f["CollisionChecker"] = st["checker_obj"]
            register_fields(f)

    def sync_dims(st):
        for f in dicts_of(st):
            f["Length"] = np.array([[st["length"]]])
            f["Width"] = np.array([[st["width"]]])
            f["Height"] = np.array([[st["height"]]])
            f["Wheelbase"] = np.array([[st["wheelbase"]]])
            f["FrontOverhang"] = np.array([[st["front"]]])
            f["RearOverhang"] = np.array([[st["rear"]]])
            f["WorldUnits"] = st["units"]
            register_fields(f)

    def sync_checker(st):
        for f in dicts_of(st):
            f["NumCircles"] = np.array([[float(st["n"])]])
            f["InflationRadius"] = np.array([[st["radius"]]])
            f["CircleCenters"] = st["centers"] \
                .reshape(1, -1).copy()
            register_fields(f)

    def sync_spec(st):
        for f in dicts_of(st):
            nl, nr = st["nl"], st["nr"]
            f["NumLanes"] = np.array(
                [[float(nl)]] if nr == 0
                else [[float(nl), float(nr)]])
            f["Width"] = st["widths"].reshape(1, -1).copy()
            f["Marking"] = struct_col(
                ["Type", "Width", "Length", "Space",
                 "Color", "Strength", CLS],
                [dict(m) for m in st["markings"]])
            f["Type"] = struct_col(
                ["Type", "Color", "Strength", CLS],
                [dict(t) for t in st["types"]])
            register_fields(f)

    def sync_props(st):
        for f in dicts_of(st):
            for k, v in st["props"].items():
                f[k] = v
            register_fields(f)

    def public_fields(v):
        f = v if isinstance(v, dict) else fields_of(v)
        if f is None:
            if isinstance(v, StructArray) and v.size:
                f = v.flat_column_major()[0]
            else:
                return []
        return [k for k in f
                if k != CLS and k != "State562"
                and not k.endswith("562")
                and not k.endswith("565")]

    # ---------- trajectory evaluation (shared) -----------
    def apply_trajectory(ac, t):
        traj = ac.get("traj")
        if traj is None:
            return
        wp = traj["wp"]
        yaw_arr = traj.get("yaw")
        course = traj.get("course")

        def set_yaw(i, s, seg_dir):
            y = None
            if yaw_arr is not None:
                y0 = yaw_arr[i]
                y1 = yaw_arr[min(i + 1, len(wp) - 1)]
                if math.isfinite(y0) and math.isfinite(y1):
                    y = y0 + s * wrap_deg(y1 - y0)
                elif math.isfinite(y0):
                    y = y0
                elif math.isfinite(y1):
                    y = y1
            if y is None and course is not None:
                c0 = course[i]
                c1 = course[min(i + 1, len(wp) - 1)]
                if math.isfinite(c0) and math.isfinite(c1):
                    y = c0 + s * wrap_deg(c1 - c0)
                elif math.isfinite(c0):
                    y = c0
                elif math.isfinite(c1):
                    y = c1
            if y is None and seg_dir is not None:
                y = seg_dir
                if traj["speeds"][i] < 0:
                    y = wrap_deg(y + 180.0)
            if y is not None:
                ac["yaw"] = float(y)

        if t <= ac["entry"] + traj["waits"][0]:
            ac["pos"] = wp[0].copy()
            ac["vel"] = np.zeros(3)
            set_yaw(0, 0.0, None)
            return
        for i in range(len(wp) - 1):
            start = traj["starts"][i]
            dur = traj["durations"][i]
            wait_next = traj["waits"][i + 1]
            if t < start:
                ac["pos"] = wp[i].copy()
                ac["vel"] = np.zeros(3)
                set_yaw(i, 0.0, None)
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
                d = wp[i + 1, :2] - wp[i, :2]
                seg_dir = float(np.degrees(
                    np.arctan2(d[1], d[0]))) \
                    if np.hypot(*d) > 0 else None
                set_yaw(i, s, seg_dir)
                return
            if t <= start + dur + wait_next:
                ac["pos"] = wp[i + 1].copy()
                ac["vel"] = np.zeros(3)
                set_yaw(i + 1, 0.0, None)
                return
        ac["pos"] = wp[-1].copy()
        ac["vel"] = np.zeros(3)
        set_yaw(len(wp) - 1, 0.0, None)

    def scenario_state(name, v):
        f = fields_of(v)
        if f is None or f.get(CLS) != "drivingScenario":
            err(name, "سناریوی رانندگی باشد "
                "(drivingScenario)")
        register_fields(f)
        st = f["State562"]
        t = f.get("SimulationTime")
        if t is not None:
            try:
                tv = float(np.asarray(t, dtype=float)
                           .ravel()[0])
                if math.isfinite(tv) and tv >= 0 \
                        and abs(tv - st["time"]) > 0:
                    # field written without the hook
                    st["time"] = tv
                    for ac in st["actors"]:
                        apply_trajectory(ac, tv)
            except (TypeError, ValueError, IndexError):
                pass
        return f, st

    def actor_state_of(name, v):
        f = fields_of(v)
        if f is None or f.get(CLS) not in (
                "actor", "vehicle", "barrier"):
            err(name, "بازیگر یا خودرو باشد "
                "(actor/vehicle)")
        register_fields(f)
        return f, f["State562"]

    def road_state_of(name, v):
        f = fields_of(v)
        if f is None or f.get(CLS) != "road":
            err(name, "جاده باشد (road)")
        register_fields(f)
        return f, f["State562"]

    def costmap_state(name, v):
        f = fields_of(v)
        if f is None or f.get(CLS) != "vehicleCostmap":
            err(name, "نقشهٔ هزینهٔ خودرو باشد "
                "(vehicleCostmap)")
        register_fields(f)
        st = f["State562"]
        cc = f.get("CollisionChecker")
        if isinstance(cc, StructArray) \
                and cls_of(cc) == \
                "inflationCollisionChecker":
            register_obj(cc)
            st["checker"] = fields_of(cc)["State562"]
            st["checker_obj"] = cc
        return f, st

    def dims_state(name, v):
        f = fields_of(v)
        if f is None or f.get(CLS) != "vehicleDimensions":
            err(name, "ابعاد خودرو باشد "
                "(vehicleDimensions)")
        register_fields(f)
        return f["State562"]

    # ---------- road geometry: banking / composite -------
    def road_headings(centers):
        d = np.diff(centers[:, :2], axis=0)
        ang = np.degrees(np.arctan2(d[:, 1], d[:, 0]))
        return np.append(ang, ang[-1]) if len(ang) \
            else np.zeros(len(centers))

    def offset_polyline(rd, lateral):
        """Offset by lateral (scalar or per-center array);
        banking tilts z by lateral*sin(bank)."""
        centers = rd["centers"]
        th = np.radians(rd["heading"])
        lat = np.broadcast_to(
            np.asarray(lateral, dtype=float),
            (len(centers),)).astype(float)
        out = centers.copy()
        out[:, 0] += -np.sin(th) * lat
        out[:, 1] += np.cos(th) * lat
        bank = rd.get("banking", np.zeros(len(centers)))
        out[:, 2] += lat * np.sin(np.radians(bank))
        return out

    def lane_offsets(spec):
        widths = spec["widths"]
        total = float(widths.sum())
        offs = [total / 2.0]
        for w in widths:
            offs.append(offs[-1] - float(w))
        return offs

    def spec_at(rd, frac):
        """Lane spec state governing arc-length fraction,
        with taper interpolation near segment joins."""
        spec = rd.get("spec")
        if not spec:
            return None
        if "composite" not in spec:
            return spec if "widths" in spec else None
        specs = spec["composite"]
        ranges = spec["ranges"]
        edges = np.concatenate([[0.0], np.cumsum(ranges)])
        idx = int(np.searchsorted(edges, frac,
                                  side="right") - 1)
        idx = min(max(idx, 0), len(specs) - 1)
        return specs[idx]

    def boundary_offsets_at(rd, fracs):
        """For each center fraction, boundary offsets of the
        governing spec; taper blends offsets of adjacent
        specs over the connector taper length (arc metres
        converted with the road length)."""
        spec = rd.get("spec")
        if not spec or ("widths" not in spec
                        and "composite" not in spec):
            return None
        if "composite" not in spec:
            offs = lane_offsets(spec)
            return [list(offs) for _ in fracs], spec
        specs = spec["composite"]
        ranges = spec["ranges"]
        conns = spec["connectors"]
        edges = np.concatenate([[0.0], np.cumsum(ranges)])
        total_len = rd.get("length", 0.0) or 1.0
        out = []
        for frac in fracs:
            idx = int(np.searchsorted(edges, frac,
                                      side="right") - 1)
            idx = min(max(idx, 0), len(specs) - 1)
            offs = lane_offsets(specs[idx])
            # taper at the end of this segment
            if idx < len(specs) - 1:
                conn = conns[idx] if idx < len(conns) \
                    else {}
                taper = conn.get("taper_length")
                seg_len = ranges[idx] * total_len
                if taper is None:
                    taper = min(241.0, 0.75 * seg_len)
                if conn.get("taper_shape", "Linear") \
                        == "Linear" and taper > 0:
                    dist_to_edge = (edges[idx + 1] - frac) \
                        * total_len
                    if dist_to_edge < taper:
                        u = 1.0 - dist_to_edge / taper
                        nxt = lane_offsets(specs[idx + 1])
                        # align by the connector position:
                        # Left keeps left edges aligned,
                        # Right keeps right edges, Both
                        # centres; pad the shorter list by
                        # repeating its edge offset.
                        pos = conn.get("position", "Both")
                        n = max(len(offs), len(nxt))
                        a = list(offs)
                        b = list(nxt)
                        if pos == "Left":
                            a += [a[-1]] * (n - len(a))
                            b += [b[-1]] * (n - len(b))
                        elif pos == "Right":
                            a = [a[0]] * (n - len(a)) + a
                            b = [b[0]] * (n - len(b)) + b
                        else:
                            a += [a[-1]] * (n - len(a))
                            b += [b[-1]] * (n - len(b))
                        offs = [x + u * (y - x)
                                for x, y in zip(a, b)]
            out.append(list(offs))
        return out, spec

    def center_fracs(rd):
        centers = rd["centers"]
        seg = np.hypot(*np.diff(centers[:, :2],
                                 axis=0).T)
        cum = np.concatenate([[0.0], np.cumsum(seg)])
        rd["length"] = float(cum[-1])
        return cum / cum[-1] if cum[-1] > 0 \
            else np.zeros(len(centers))

    def to_ego(points, ego):
        th = math.radians(ego["yaw"])
        rel = points[:, :2] - ego["pos"][:2]
        rot = np.array([[math.cos(th), math.sin(th)],
                        [-math.sin(th), math.cos(th)]])
        out = points.copy()
        out[:, :2] = rel @ rot.T
        out[:, 2] = points[:, 2] - ego["pos"][2]
        return out

    def nearest_road(ego):
        best = None
        for rd in ego["scenario"]["roads"]:
            centers = rd["centers"]
            fracs = center_fracs(rd)
            for i in range(len(centers) - 1):
                p0 = centers[i, :2]
                p1 = centers[i + 1, :2]
                d = p1 - p0
                u = float(np.clip(
                    (ego["pos"][:2] - p0) @ d
                    / float(d @ d), 0, 1))
                proj = p0 + u * d
                dist = float(np.hypot(
                    *(ego["pos"][:2] - proj)))
                th = math.atan2(d[1], d[0])
                left = np.array([-math.sin(th),
                                 math.cos(th)])
                lateral = float((ego["pos"][:2] - proj)
                                @ left)
                frac = fracs[i] + u * (fracs[i + 1]
                                       - fracs[i])
                if best is None or dist < best[0]:
                    best = (dist, rd, lateral, frac)
        return best

    def lane_at(ego):
        best = nearest_road(ego)
        if best is None:
            return None
        _, rd, lateral, frac = best
        got = boundary_offsets_at(rd, [frac])
        if got is None:
            return None
        offs = got[0][0]
        for i in range(len(offs) - 1):
            if offs[i + 1] <= lateral <= offs[i]:
                return rd, i, offs, lateral, frac
        return rd, None, offs, lateral, frac

    # ---------- constructor overrides (register/sync) ----
    def wrap_ctor(name):
        def fn(it, a):
            out = ORIG[name](it, a)
            register_obj(out)
            if name in ("vehicle", "actor", "barrier"):
                # enrich fields + sync scenario snapshot
                dicts = out.flat_column_major() \
                    if isinstance(out, StructArray) else []
                for d in dicts:
                    st = d.get("State562")
                    if isinstance(st, dict):
                        sync_actor(st)
                        sync_scenario(st["scenario"])
                if isinstance(out, StructArray):
                    extra = [k for k in ACTOR_FIELDS
                             if k not in out.fields]
                    if name == "vehicle":
                        extra = [k for k in
                                 ("FrontOverhang",
                                  "RearOverhang",
                                  "Wheelbase") + tuple(extra)
                                 if k not in out.fields]
                    out.fields = list(out.fields) + extra
            if name == "road" and a:
                _, rd = road_state_of(name, out)
                rd["lanes_obj"] = fields_of(out).get(
                    "Lanes", np.zeros((0, 0)))
                center_fracs(rd)
                sync_road(rd)
            if name == "vehicleCostmap":
                _, st = costmap_state(name, out)
                if st.get("checker") is None:
                    # documented default: one circle
                    dims = {"length": 4.7, "width": 1.8,
                            "height": 1.4, "wheelbase": 2.8,
                            "front": 0.9, "rear": 1.0,
                            "units": "meters"}
                    radius = 0.5 * math.hypot(4.7, 1.8)
                    chk = {"dims": dims, "n": 1,
                           "centers": np.array(
                               [-1.0 + 4.7 / 2]),
                           "radius": radius}
                    chk_obj = struct_of([
                        ("VehicleDimensions",
                         np.zeros((0, 0))),
                        ("NumCircles", np.array([[1.0]])),
                        ("InflationRadius",
                         np.array([[radius]])),
                        ("CircleCenters",
                         chk["centers"].reshape(1, 1)),
                        ("State562", chk),
                        (CLS, "inflationCollisionChecker"),
                    ])
                    register_obj(chk_obj)
                    st["checker"] = chk
                    st["checker_obj"] = chk_obj
                sync_costmap(st)
            if name == "inflationCollisionChecker":
                f = fields_of(out)
                sync_checker(f["State562"])
            if name == "vehicleDimensions":
                sync_dims(fields_of(out)["State562"])
            if name == "lanespec":
                sync_spec(fields_of(out)["State562"])
            if name == "drivingScenario":
                sync_scenario(fields_of(out)["State562"])
            return out
        return fn

    def road565(it, a):
        # documented positional form
        # road(scenario,centers,lanes[,bankingangle])
        args = list(a)
        if len(args) >= 3 and cls_of(args[2]) in (
                "lanespec", "compositeLaneSpec"):
            spec_arg = args[2]
            rest = args[3:]
            banking = None
            if rest and text_of(rest[0]) is None:
                banking, rest = rest[0], rest[1:]
            args = args[:2] \
                + ([banking] if banking is not None
                   else []) \
                + ["Lanes", spec_arg] + rest
        # composite lane spec in 'Lanes'
        comp = None
        for i in range(len(args) - 1):
            if text_of(args[i]) is not None \
                    and text_of(args[i]).lower() == "lanes" \
                    and cls_of(args[i + 1]) == \
                    "compositeLaneSpec":
                comp = args[i + 1]
                first = fields_of(comp)["State562"][
                    "ls_objects"][0]
                args[i + 1] = first
        out = ORIG["road"](it, args)
        register_obj(out)
        _, rd = road_state_of("road", out)
        if comp is not None:
            cst = fields_of(comp)["State562"]
            rd["spec"] = {
                "composite": cst["specs"],
                "ranges": cst["ranges"],
                "connectors": cst["connectors"],
            }
            rd["width"] = max(
                float(s["widths"].sum()) + 0.15
                for s in cst["specs"])
            rd["lanes_obj"] = comp
        else:
            rd["lanes_obj"] = fields_of(out).get(
                "Lanes", np.zeros((0, 0)))
        center_fracs(rd)
        sync_road(rd)
        return out

    def barrier565(it, a):
        name = "barrier"
        keys = ["RoadEdge", "Length", "Width", "Height",
                "Name", "SegmentLength", "SegmentGap",
                "RoadEdgeOffset", "PlotColor", "ClassID"]
        # split documented extras from the fuzz562 call
        extra = {}
        rest = []
        i = 2
        while i < len(a):
            t = text_of(a[i])
            if t is not None and i + 1 < len(a) \
                    and t in keys:
                extra[t] = a[i + 1]
                if t not in ("SegmentLength",
                             "SegmentGap", "RoadEdgeOffset",
                             "PlotColor", "ClassID"):
                    rest += [a[i], a[i + 1]]
                i += 2
            else:
                rest.append(a[i])
                i += 1
        if "SegmentLength" not in extra \
                and "RoadEdgeOffset" not in extra:
            out = ORIG[name](it, list(a[:2]) + rest)
            register_obj(out)
            for d in out.flat_column_major():
                st = d["State562"]
                if "PlotColor" in extra:
                    st["color"] = color_of(
                        name, extra["PlotColor"],
                        "PlotColor")
                if "ClassID" in extra:
                    cv = scalar_of(name, extra["ClassID"],
                                   "ClassID")
                    if cv != int(cv) or cv < 0:
                        err(name, "ClassID صحیح نامنفی باشد")
                    st["classid"] = int(cv)
                sync_actor(st)
                sync_scenario(st["scenario"])
            out.fields = list(out.fields) + [
                k for k in ACTOR_FIELDS + ["RoadEdge"]
                if k not in out.fields]
            return out
        # segmented barrier along the road polyline
        if len(a) < 2:
            err(name, "barrier(scenario,road) می‌خواهد")
        f, st = scenario_state(name, a[0])
        _, rd = road_state_of(name, a[1])
        edge = text_arg(name, extra["RoadEdge"], "RoadEdge",
                        ["left", "right"]) \
            if "RoadEdge" in extra else "right"
        seg_len = pos_of(name, extra["SegmentLength"],
                         "SegmentLength") \
            if "SegmentLength" in extra else None
        gap = scalar_of(name, extra["SegmentGap"],
                        "SegmentGap") \
            if "SegmentGap" in extra else 0.0
        if gap < 0:
            err(name, "SegmentGap نامنفی باشد")
        offset = scalar_of(name, extra["RoadEdgeOffset"],
                           "RoadEdgeOffset") \
            if "RoadEdgeOffset" in extra else 0.0
        width = pos_of(name, extra["Width"], "Width") \
            if "Width" in extra else 0.5
        height = pos_of(name, extra["Height"], "Height") \
            if "Height" in extra else 0.8
        lat = (rd["width"] / 2.0 + offset) \
            if edge == "left" \
            else -(rd["width"] / 2.0 + offset)
        centers = rd["centers"]
        # arc-length table
        pts = [centers[0]]
        cum = [0.0]
        for i in range(len(centers) - 1):
            cum.append(cum[-1] + float(np.hypot(
                *(centers[i + 1, :2] - centers[i, :2]))))
        total = cum[-1]
        if seg_len is None:
            seg_len = total

        def at(s):
            s = min(max(s, 0.0), total)
            i = int(np.searchsorted(cum, s,
                                    side="right") - 1)
            i = min(i, len(centers) - 2)
            seg = cum[i + 1] - cum[i]
            u = (s - cum[i]) / seg if seg else 0.0
            pos = centers[i] + u * (centers[i + 1]
                                    - centers[i])
            heading = rd["heading"][i]
            return pos, heading

        made = []
        s = 0.0
        while s < total - 1e-12:
            end = min(s + seg_len, total)
            mid, heading = at((s + end) / 2.0)
            th = math.radians(heading)
            pos = mid.copy()
            pos[:2] += np.array([-math.sin(th),
                                 math.cos(th)]) * lat
            b = {
                "id": st["next_id"], "classid": 0,
                "name": text_arg(name, extra["Name"],
                                 "Name")
                if "Name" in extra else "",
                "pos": pos, "vel": np.zeros(3),
                "yaw": float(heading), "pitch": 0.0,
                "roll": 0.0, "angvel": np.zeros(3),
                "length": end - s, "width": width,
                "height": height, "entry": 0.0,
                "exit": math.inf,
                "color": color_of(name,
                                  extra["PlotColor"],
                                  "PlotColor")
                if "PlotColor" in extra
                else np.array([0.5, 0.5, 0.5]),
                "kind": "barrier", "front": 0.0,
                "rear": 0.0, "wheelbase": 0.0,
                "traj": None, "scenario": st,
                "initial_pos": pos.copy(), "edge": edge,
            }
            if "ClassID" in extra:
                b["classid"] = int(scalar_of(
                    name, extra["ClassID"], "ClassID"))
            st["next_id"] += 1
            st["barriers"].append(b)
            made.append(b)
            s = end + gap
        sync_scenario(st)
        dicts = []
        for b in made:
            d = actor_snapshot(b)
            d["RoadEdge"] = edge
            dicts.append(d)
            register_fields(d)
            sync_actor(b)
        return struct_col(ACTOR_FIELDS + ["RoadEdge"],
                          dicts)

    # ---------- trajectory / smoothTrajectory (D5) -------
    def build_traj565(name, ac, a, smooth):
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
        n = len(wp)
        rest = list(a[2:])
        positional = []
        while rest and text_of(rest[0]) is None:
            positional.append(rest[0])
            rest = rest[1:]
        if len(positional) > 2:
            err(name, f"{name}(actor,waypoints,speed,"
                "waittime) می‌خواهد")
        opts = opts_of(name, rest,
                       ["Yaw", "Course", "Jerk",
                        "TimeOfArrival", "MotionDirection",
                        "ReferenceSteerPosition",
                        "InitialHeading"])
        toa = None
        if "TimeOfArrival" in opts:
            if positional:
                err(name, "TimeOfArrival با speed و "
                    "waittime جمع نمی‌شود")
            toa = vec_of(name, opts["TimeOfArrival"],
                         "TimeOfArrival", n)
            if np.any(np.diff(toa) <= 0):
                err(name, "TimeOfArrival اکیداً صعودی باشد")
        jerk = None
        if "Jerk" in opts:
            jerk = scalar_of(name, opts["Jerk"], "Jerk")
            if jerk < 0.1:
                err(name, "Jerk دست‌کم 0.1 باشد")
        ref = "rear-axle"
        if "ReferenceSteerPosition" in opts:
            ref = text_arg(
                name, opts["ReferenceSteerPosition"],
                "ReferenceSteerPosition",
                ["rear-axle", "front-axle"])
            if ref == "front-axle" \
                    and ac["kind"] != "vehicle":
                err(name, "front-axle فقط برای vehicle است")
        if "InitialHeading" in opts and ref != "front-axle":
            err(name, "InitialHeading فقط با "
                "ReferenceSteerPosition برابر front-axle "
                "است")
        motion = None
        if "MotionDirection" in opts:
            if toa is None:
                err(name, "MotionDirection فقط با "
                    "TimeOfArrival است")
            mv = opts["MotionDirection"]
            if isinstance(mv, CellArray):
                words = [text_of(x) for x in
                         mv.flat_column_major()]
                table = {"forward": 1.0, "reverse": -1.0,
                         "stopped": 0.0}
                if len(words) != n or any(
                        w is None
                        or w.lower() not in table
                        for w in words):
                    err(name, "MotionDirection بردار "
                        "Forward و Reverse و Stopped باشد")
                motion = np.array(
                    [table[w.lower()] for w in words])
            else:
                motion = vec_of(name, mv,
                                "MotionDirection", n)
                if not set(motion.tolist()) <= {-1.0, 0.0,
                                                1.0}:
                    err(name, "MotionDirection از 1 و 0 و "
                        "-1 باشد")
        yaw = None
        if "Yaw" in opts:
            yaw = arr_of(name, opts["Yaw"], "Yaw").ravel()
            if yaw.size == 1:
                yaw = np.full(n, yaw[0])
            elif yaw.size != n:
                err(name, "Yaw اسکالر یا به شمار نقطه‌ها "
                    "باشد")
        course = None
        if "Course" in opts:
            course = arr_of(name, opts["Course"],
                            "Course").ravel()
            if course.size != n:
                err(name, "Course به شمار نقطه‌ها باشد")
        if toa is not None:
            waits = np.zeros(n)
            # arrival times are relative to entry; the
            # first waypoint is reached at entry+toa[0]
            durations = np.diff(toa)
            speeds = np.zeros(n)
            for i in range(n - 1):
                dist = float(np.hypot(
                    *(wp[i + 1, :2] - wp[i, :2])))
                sp = dist / durations[i] \
                    if durations[i] > 0 else 0.0
                if motion is not None \
                        and motion[i] < 0:
                    sp = -sp
                speeds[i] = sp
            speeds[-1] = speeds[-2]
            if motion is not None:
                for i in range(n):
                    if motion[i] == 0:
                        speeds[i] = 0.0
                    elif motion[i] < 0 and speeds[i] > 0:
                        speeds[i] = -speeds[i]
            total = ac["entry"] + toa[-1]
            starts = ac["entry"] + toa[:-1]
            waits[0] = toa[0]
        else:
            speed = vec_of(name, positional[0], "speed") \
                if positional else None
            wait = vec_of(name, positional[1], "waittime") \
                if len(positional) == 2 else None
            if speed is None:
                speeds = np.full(n, 30.0)
            elif speed.size == 1:
                speeds = np.full(n, speed[0])
            elif speed.size == n:
                speeds = speed.copy()
            else:
                err(name, "speed اسکالر یا به شمار "
                    "نقطه‌ها باشد")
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
            starts = []
            durations = []
            t = ac["entry"]
            for i in range(n - 1):
                t += waits[i]
                dist = float(np.hypot(
                    *(wp[i + 1, :2] - wp[i, :2])))
                sp = (abs(speeds[i])
                      + abs(speeds[i + 1])) / 2.0
                if dist == 0:
                    dur = 0.0
                else:
                    if sp == 0:
                        err(name, "سرعت قطعهٔ ناصفر صفر "
                            "نباشد")
                    dur = dist / sp
                starts.append(t)
                durations.append(dur)
                t += dur
            total = t + waits[-1]
            starts = np.array(starts)
            durations = np.array(durations)
        ac["traj"] = {
            "wp": wp, "speeds": speeds, "waits": waits,
            "yaw": yaw, "course": course,
            "starts": np.asarray(starts, dtype=float),
            "durations": np.asarray(durations,
                                    dtype=float),
            "total": float(total), "smooth": smooth,
            "jerk": jerk, "toa": toa,
            "motion": motion, "ref_steer": ref,
        }
        apply_trajectory(ac, ac["scenario"]["time"])
        sync_actor(ac)
        sync_scenario(ac["scenario"])

    def trajectory565(smooth):
        def fn(it, a):
            name = "smoothTrajectory" if smooth \
                else "trajectory"
            if not a:
                err(name, f"{name}(actor,waypoints) "
                    "می‌خواهد")
            # plain documented form: delegate to fuzz562
            # unless new options are present
            has_new = any(
                text_of(x) is not None and text_of(x) in (
                    "TimeOfArrival", "Course", "Jerk",
                    "MotionDirection",
                    "ReferenceSteerPosition",
                    "InitialHeading")
                for x in a[2:])
            if not has_new:
                for i in range(2, len(a) - 1):
                    if text_of(a[i]) == "Yaw":
                        try:
                            yv = np.asarray(a[i + 1],
                                            dtype=float)
                        except (TypeError, ValueError):
                            yv = None
                        if yv is not None and np.any(
                                np.isnan(yv)):
                            has_new = True
            _, ac = actor_state_of(name, a[0])
            if has_new:
                build_traj565(name, ac, a, smooth)
            else:
                ORIG[name](it, a)
                # re-apply with NaN-aware evaluator and sync
                apply_trajectory(
                    ac, ac["scenario"]["time"])
                sync_actor(ac)
                sync_scenario(ac["scenario"])
            return np.zeros((0, 0))
        return fn

    # ---------- advance / restart / record / state -------
    def traj_end(st):
        ends = [ac["traj"]["total"] for ac in st["actors"]
                if ac.get("traj") is not None]
        return min(ends) if ends else math.inf

    def advance565(it, a):
        if a and cls_of(a[0]) == "drivingScenario":
            if len(a) != 1:
                err("advance", "advance(scenario) می‌خواهد")
            _, st = scenario_state("advance", a[0])
            if not st["running"]:
                return np.array([[False]])
            st["time"] += st["sample_time"]
            for ac in st["actors"]:
                apply_trajectory(ac, st["time"])
            stop = st["stop_time"]
            end = traj_end(st)
            running = st["time"] <= stop \
                and st["time"] < end
            # reaching the end exactly stops after this
            # step; exceeding StopTime stops as documented
            if st["time"] > stop or st["time"] >= end:
                running = False
            st["running"] = bool(running)
            sync_all_actors(st)
            return np.array([[bool(running)]])
        return ORIG["advance"](it, a)

    def restart565(it, a):
        if a and cls_of(a[0]) == "drivingScenario":
            _, st = scenario_state("restart", a[0])
            st["time"] = 0.0
            st["running"] = True
            for ac in st["actors"]:
                apply_trajectory(ac, 0.0)
            sync_all_actors(st)
            return np.zeros((0, 0))
        return ORIG["restart"](it, a)

    def record565(it, a):
        name = "record"
        if len(a) != 1:
            err(name, "record(scenario) می‌خواهد")
        _, st = scenario_state(name, a[0])
        restart565(it, a)
        rows = []

        def snap():
            rows.append({
                "SimulationTime":
                    np.array([[st["time"]]]),
                "Actors": struct_col(
                    ["ActorID", "Position", "Velocity",
                     "Roll", "Pitch", "Yaw",
                     "AngularVelocity"],
                    [{
                        "ActorID":
                            np.array([[float(ac["id"])]]),
                        "Position":
                            ac["pos"].reshape(1, 3).copy(),
                        "Velocity":
                            ac["vel"].reshape(1, 3).copy(),
                        "Roll": np.array([[ac["roll"]]]),
                        "Pitch": np.array([[ac["pitch"]]]),
                        "Yaw": np.array([[ac["yaw"]]]),
                        "AngularVelocity":
                            ac["angvel"].reshape(1, 3)
                            .copy(),
                    } for ac in st["actors"]]),
            })

        snap()
        limit = 1000000
        while st["running"] and len(rows) < limit:
            advance565(it, a)
            snap()
            if math.isinf(st["stop_time"]) \
                    and math.isinf(traj_end(st)):
                err(name, "StopTime و پایان مسیر هر دو "
                    "Inf است؛ ضبط پایان نمی‌یابد")
        return struct_col(["SimulationTime", "Actors"],
                          rows)

    def state565(it, a):
        if a and cls_of(a[0]) in ("actor", "vehicle",
                                  "barrier"):
            _, ac = actor_state_of("state", a[0])
            apply_trajectory(ac, ac["scenario"]["time"])
            sync_actor(ac)
            # acceleration from the trajectory profile
            acc = np.zeros(3)
            traj = ac.get("traj")
            t = ac["scenario"]["time"]
            if traj is not None and traj["smooth"]:
                for i in range(len(traj["wp"]) - 1):
                    start = traj["starts"][i]
                    dur = traj["durations"][i]
                    if dur > 0 and start <= t <= start + dur:
                        u = (t - start) / dur
                        dds = (6 - 12 * u) / (dur * dur)
                        acc = dds * (traj["wp"][i + 1]
                                     - traj["wp"][i])
                        break
            return struct_of([
                ("Position", ac["pos"].reshape(1, 3).copy()),
                ("Velocity", ac["vel"].reshape(1, 3).copy()),
                ("Acceleration", acc.reshape(1, 3)),
                ("Orientation", np.array(
                    [[ac["yaw"], ac["pitch"], ac["roll"]]])),
                ("AngularVelocity",
                 ac["angvel"].reshape(1, 3).copy()),
            ])
        return ORIG["state"](it, a)

    # ---------- boundaries / lanes (banking, composite) --
    def road_boundaries565(it, a):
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
            fracs = center_fracs(rd)
            got = boundary_offsets_at(rd, fracs)
            if got is not None:
                offs_list = got[0]
                # road edge sits half a marking width
                # beyond the outer lane boundaries
                left = np.array([o[0] + 0.075
                                 for o in offs_list])
                right = np.array([o[-1] - 0.075
                                  for o in offs_list])
            else:
                left = rd["width"] / 2.0
                right = -rd["width"] / 2.0
            for lat in (left, right):
                pts = offset_polyline(rd, lat)
                if ego is not None:
                    pts = to_ego(pts, ego)
                cells.append(pts)
        return CellArray([[c] for c in cells]) if cells \
            else CellArray([], ncols=1)

    def current_lane565(it, a):
        name = "currentLane"
        if len(a) != 1:
            err(name, "currentLane(actor) می‌خواهد")
        _, ego = actor_state_of(name, a[0])
        apply_trajectory(ego, ego["scenario"]["time"])
        got = lane_at(ego)
        if got is None or got[1] is None:
            return np.array([[0.0]])
        return np.array([[float(got[1] + 1)]])

    def lane_boundaries565(it, a):
        name = "laneBoundaries"
        if not 1 <= len(a) <= 5:
            err(name, "laneBoundaries(actor) می‌خواهد")
        _, ego = actor_state_of(name, a[0])
        apply_trajectory(ego, ego["scenario"]["time"])
        opts = opts_of(name, a[1:],
                       ["XDistance", "AllBoundaries"])
        got = lane_at(ego)
        if got is None or got[1] is None:
            return CellArray([], ncols=1)
        rd, lane, _, _, _ = got
        fracs = center_fracs(rd)
        offs_list = boundary_offsets_at(rd, fracs)[0]
        if "AllBoundaries" in opts and scalar_of(
                name, opts["AllBoundaries"],
                "AllBoundaries"):
            idxs = list(range(max(len(o) for o in
                                  offs_list)))
        else:
            idxs = [lane, lane + 1]
        cells = []
        for bi in idxs:
            lat = np.array([
                o[min(bi, len(o) - 1)] for o in offs_list])
            pts = to_ego(offset_polyline(rd, lat), ego)
            if "XDistance" in opts:
                xd = vec_of(name, opts["XDistance"],
                            "XDistance")
                # resample boundary at ego x distances
                order = np.argsort(pts[:, 0])
                xs = pts[order, 0]
                ys = np.interp(xd, xs, pts[order, 1])
                zs = np.interp(xd, xs, pts[order, 2])
                pts = np.column_stack([xd, ys, zs])
            cells.append(pts)
        return CellArray([[c] for c in cells])

    def lane_marking_vertices565(it, a):
        name = "laneMarkingVertices"
        if len(a) != 1:
            err(name, "laneMarkingVertices(actor) می‌خواهد")
        _, ego = actor_state_of(name, a[0])
        apply_trajectory(ego, ego["scenario"]["time"])
        best = nearest_road(ego)
        if best is None:
            return multi_out(it, [np.zeros((0, 3)),
                                  np.zeros((0, 4))])
        _, rd, _, frac = best
        spec = spec_at(rd, frac)
        if spec is None:
            return multi_out(it, [np.zeros((0, 3)),
                                  np.zeros((0, 4))])
        fracs = center_fracs(rd)
        offs_list = boundary_offsets_at(rd, fracs)[0]
        verts = []
        faces = []
        n_b = max(len(o) for o in offs_list)
        for mi in range(n_b):
            mk = spec["markings"][min(
                mi, len(spec["markings"]) - 1)]
            if mk["Type"] == "Unmarked":
                continue
            half = float(mk["Width"][0, 0]) / 2.0
            lat = np.array([o[min(mi, len(o) - 1)]
                            for o in offs_list])
            left = to_ego(offset_polyline(rd, lat + half),
                          ego)
            right = to_ego(offset_polyline(rd, lat - half),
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

    POSE_FIELDS = ["ActorID", "Position", "Velocity",
                   "Roll", "Pitch", "Yaw",
                   "AngularVelocity"]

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
            "AngularVelocity":
                ac["angvel"].reshape(1, 3).copy(),
        }

    def sensor_geometry(sensor_st):
        """(mount xy in ego frame, yaw deg, fov deg,
        max range) for a sensor state."""
        kind = sensor_st["kind"]
        p = sensor_st["props"]
        def num(key, default):
            v = p.get(key)
            return float(np.asarray(v, dtype=float)
                         .ravel()[0]) if v is not None \
                else default
        if kind == "visionDetectionGenerator":
            loc = np.asarray(p["SensorLocation"],
                             dtype=float).ravel()[:2]
            fov = float(np.asarray(p["FieldOfView"],
                                   dtype=float).ravel()[0])
            return loc, num("Yaw", 0.0), fov, \
                num("MaxRange", 150.0)
        loc = np.asarray(p["MountingLocation"],
                         dtype=float).ravel()[:2]
        ang = np.asarray(p["MountingAngles"],
                         dtype=float).ravel()
        fov = float(np.asarray(p["FieldOfView"],
                               dtype=float).ravel()[0])
        if kind == "drivingRadarDataGenerator":
            rng = float(np.asarray(p["RangeLimits"],
                                   dtype=float).ravel()[-1])
        else:
            rng = float(np.asarray(p["DetectionRange"],
                                   dtype=float).ravel()[-1])
        return loc, float(ang[0]), fov, rng

    def in_sensor_fov(sensor_st, ego, ac):
        loc, yaw, fov, rng = sensor_geometry(sensor_st)
        rel = to_ego(ac["pos"].reshape(1, 3), ego)[0, :2] \
            - loc
        dist = float(np.hypot(*rel))
        if dist > rng:
            return False
        bearing = math.degrees(math.atan2(rel[1], rel[0]))
        return abs(wrap_deg(bearing - yaw)) <= fov / 2.0

    def target_poses565(it, a):
        name = "targetPoses"
        if len(a) == 2 and cls_of(a[0]) == \
                "drivingScenario":
            _, st = scenario_state(name, a[0])
            idx = scalar_of(name, a[1], "sensorIndex")
            sensors = st.get("sensors", {})
            if idx not in sensors:
                err(name, "حسگری با این SensorIndex به "
                    "سناریو افزوده نشده است")
            sensor_st, host_id = sensors[idx]
            host = next((x for x in st["actors"]
                         if x["id"] == host_id), None)
            if host is None:
                err(name, "خودروی میزبان حسگر نیست")
            for ac in st["actors"]:
                apply_trajectory(ac, st["time"])
            return struct_col(POSE_FIELDS, [
                pose_dict(ac, host) for ac in st["actors"]
                if ac is not host
                and in_sensor_fov(sensor_st, host, ac)])
        if len(a) != 1:
            err(name, "targetPoses(actor) یا "
                "targetPoses(scenario,sensorIndex) می‌خواهد")
        _, ego = actor_state_of(name, a[0])
        st = ego["scenario"]
        for ac in st["actors"]:
            apply_trajectory(ac, st["time"])
        sync_all_actors(st)
        return struct_col(POSE_FIELDS, [
            pose_dict(ac, ego) for ac in st["actors"]
            if ac is not ego])

    def actor_poses565(it, a):
        out = ORIG["actorPoses"](it, a)
        if a and cls_of(a[0]) == "drivingScenario":
            _, st = scenario_state("actorPoses", a[0])
            sync_all_actors(st)
        return out

    def sync_wrap(name):
        def fn(it, a):
            out = ORIG[name](it, a)
            for v in a:
                register_obj(v)
                f = fields_of(v)
                if f is not None and isinstance(
                        f.get("State562"), dict):
                    st = f["State562"]
                    if f.get(CLS) == "drivingScenario":
                        sync_all_actors(st)
                    elif f.get(CLS) in ("actor", "vehicle",
                                        "barrier"):
                        sync_actor(st)
                        sync_scenario(st["scenario"])
            return out
        return fn

    # ---------- costmap forms / planner (D6) -------------
    def vehicle_costmap565(it, a):
        name = "vehicleCostmap"
        if not a:
            err(name, "vehicleCostmap(costvalues) یا "
                "vehicleCostmap(mapWidth,mapLength) می‌خواهد")
        f0 = fields_of(a[0])
        if f0 is not None and f0.get("NavClass538") in (
                "occupancyMap", "binaryOccupancyMap"):
            grid = np.asarray(f0["Grid538"], dtype=float)
            res = float(np.asarray(f0["Resolution"],
                                   dtype=float).ravel()[0])
            loc = np.asarray(
                f0.get("GridLocationInWorld", [[0, 0]]),
                dtype=float).ravel()[:2]
            args = [grid, "CellSize",
                    np.array([[1.0 / res]]),
                    "MapLocation", loc.reshape(1, 2)]
            for key in ("FreeThreshold",
                        "OccupiedThreshold"):
                if key in f0:
                    args += [key, f0[key]]
            out = ORIG[name](it, args + list(a[1:]))
            register_obj(out)
            _, st = costmap_state(name, out)
            sync_costmap(st)
            return out
        # width/length form: two positive scalars
        if len(a) >= 2 and text_of(a[0]) is None \
                and text_of(a[1]) is None:
            try:
                w = scalar_of(name, a[0], "mapWidth")
                length = scalar_of(name, a[1],
                                   "mapLength")
            except EvalError:
                w = length = None
            if w is not None and w > 0 and length > 0:
                rest = list(a[2:])
                cost_val = None
                if rest and text_of(rest[0]) is None:
                    cost_val = scalar_of(
                        name, rest[0], "costVal")
                    if not 0 <= cost_val <= 1:
                        err(name, "costVal در بازهٔ 0 تا 1 "
                            "باشد")
                    rest = rest[1:]
                opts = opts_of(
                    name, rest,
                    ["CellSize", "MapLocation",
                     "FreeThreshold", "OccupiedThreshold",
                     "CollisionChecker"])
                cell = pos_of(name, opts["CellSize"],
                              "CellSize") \
                    if "CellSize" in opts else 1.0
                cols = int(round(w / cell))
                rows = int(round(length / cell))
                if rows < 1 or cols < 1:
                    err(name, "ابعاد نقشه از CellSize "
                        "کوچک‌تر است")
                if cost_val is None:
                    free = scalar_of(
                        name, opts["FreeThreshold"],
                        "FreeThreshold") \
                        if "FreeThreshold" in opts else 0.2
                    occ = scalar_of(
                        name, opts["OccupiedThreshold"],
                        "OccupiedThreshold") \
                        if "OccupiedThreshold" in opts \
                        else 0.65
                    cost_val = (free + occ) / 2.0
                costs = np.full((rows, cols), cost_val)
                out = ORIG[name](
                    it, [costs] + list(a[2 + (
                        1 if len(a) > 2 and text_of(
                            a[2]) is None else 0):]))
                register_obj(out)
                _, st = costmap_state(name, out)
                sync_costmap(st)
                return out
        out = ORIG[name](it, a)
        register_obj(out)
        _, st = costmap_state(name, out)
        # documented default collision checker
        wrap_ctor("vehicleCostmap")  # (no-op reference)
        if st.get("checker") is None:
            dims = {"length": 4.7, "width": 1.8,
                    "height": 1.4, "wheelbase": 2.8,
                    "front": 0.9, "rear": 1.0,
                    "units": "meters"}
            radius = 0.5 * math.hypot(4.7, 1.8)
            chk = {"dims": dims, "n": 1,
                   "centers": np.array([-1.0 + 4.7 / 2]),
                   "radius": radius}
            chk_obj = struct_of([
                ("VehicleDimensions", np.zeros((0, 0))),
                ("NumCircles", np.array([[1.0]])),
                ("InflationRadius", np.array([[radius]])),
                ("CircleCenters",
                 chk["centers"].reshape(1, 1)),
                ("State562", chk),
                (CLS, "inflationCollisionChecker"),
            ])
            register_obj(chk_obj)
            st["checker"] = chk
            st["checker_obj"] = chk_obj
        sync_costmap(st)
        return out

    def get_costs565(it, a):
        name = "getCosts"
        if len(a) == 1:
            _, st = costmap_state(name, a[0])
            return st["costs"].copy()
        if len(a) == 3 and text_of(a[2]) is not None:
            err(name, "صورت grid در سند MathWorks نیست؛ "
                "getCosts(costmap,xy) یا getCosts(costmap) "
                "بنویس")
        out = ORIG[name](it, a)
        if a:
            _, st = costmap_state(name, a[0])
            sync_costmap(st)
        return out

    def set_costs565(it, a):
        name = "setCosts"
        if len(a) == 4 and text_of(a[3]) is not None:
            err(name, "صورت grid در سند MathWorks نیست؛ "
                "setCosts(costmap,xy,costs) بنویس")
        out = ORIG[name](it, a)
        if a:
            _, st = costmap_state(name, a[0])
            sync_costmap(st)
        return out

    def check565(name):
        def fn(it, a):
            out = ORIG[name](it, a)
            if a:
                _, st = costmap_state(name, a[0])
                sync_costmap(st)
            return out
        return fn

    def pose_free(st, pose):
        """Collision check of one [x y thetaDeg] pose
        against occupied cells (inflation circles if a
        checker is set, else the pose point)."""
        costs = st["costs"]
        rows, cols = costs.shape
        cell = st["cell"]
        loc = st["loc"]

        def cell_of(xy):
            c = math.floor((xy[0] - loc[0]) / cell)
            rb = math.floor((xy[1] - loc[1]) / cell)
            return rows - 1 - rb, c

        chk = st.get("checker")
        if chk is None:
            r, c = cell_of(pose[:2])
            if not (0 <= r < rows and 0 <= c < cols):
                return False
            return costs[r, c] <= st["occupied"]
        th = math.radians(pose[2])
        direction = np.array([math.cos(th), math.sin(th)])
        circle_xy = pose[:2] + np.outer(chk["centers"],
                                        direction)
        occ = np.argwhere(costs > st["occupied"])
        centers = np.column_stack([
            loc[0] + (occ[:, 1] + 0.5) * cell,
            loc[1] + (rows - occ[:, 0] - 0.5) * cell]) \
            if len(occ) else np.zeros((0, 2))
        for xy in circle_xy:
            r, c = cell_of(xy)
            if not (0 <= r < rows and 0 <= c < cols):
                return False
            if len(centers):
                d = np.hypot(centers[:, 0] - xy[0],
                             centers[:, 1] - xy[1])
                if np.any(d <= chk["radius"]):
                    return False
        return True

    def segment_free(st, p0, p1):
        dist = float(np.hypot(*(p1[:2] - p0[:2])))
        steps = max(1, int(math.ceil(
            dist / max(st["cell"] / 2.0, 0.05))))
        for i in range(steps + 1):
            u = i / steps
            pose = p0 + u * (p1 - p0)
            pose[2] = p0[2] + u * wrap_deg(p1[2] - p0[2])
            if not pose_free(st, pose):
                return False
        return True

    def path_planner_rrt(it, a):
        name = "pathPlannerRRT"
        if not a:
            err(name, "pathPlannerRRT(costmap) می‌خواهد")
        _, cm = costmap_state(name, a[0])
        opts = opts_of(name, a[1:],
                       ["GoalTolerance", "GoalBias",
                        "ConnectionMethod",
                        "MaxConnectionDistance",
                        "MinTurningRadius", "MinIterations",
                        "MaxIterations"])
        props = {
            "Costmap": a[0],
            "GoalTolerance": np.array([[1.0, 1.0, 15.0]]),
            "GoalBias": np.array([[0.1]]),
            "ConnectionMethod": "Dubins",
            "MaxConnectionDistance": np.array([[10.0]]),
            "MinTurningRadius": np.array([[5.0]]),
            "MinIterations": np.array([[100.0]]),
            "MaxIterations": np.array([[10000.0]]),
        }
        if "GoalTolerance" in opts:
            props["GoalTolerance"] = vec_of(
                name, opts["GoalTolerance"],
                "GoalTolerance", 3).reshape(1, 3)
        if "GoalBias" in opts:
            gb = scalar_of(name, opts["GoalBias"],
                           "GoalBias")
            if not 0 <= gb <= 1:
                err(name, "GoalBias در بازهٔ 0 تا 1 باشد")
            props["GoalBias"] = np.array([[gb]])
        if "ConnectionMethod" in opts:
            props["ConnectionMethod"] = text_arg(
                name, opts["ConnectionMethod"],
                "ConnectionMethod",
                ["Dubins", "Reeds-Shepp"])
        for key in ("MaxConnectionDistance",
                    "MinTurningRadius"):
            if key in opts:
                props[key] = np.array(
                    [[pos_of(name, opts[key], key)]])
        for key in ("MinIterations", "MaxIterations"):
            if key in opts:
                v = scalar_of(name, opts[key], key)
                if v != int(v) or v < 1:
                    err(name, f"{key} عدد صحیح مثبت باشد")
                props[key] = np.array([[float(v)]])
        st = {"kind": "pathPlannerRRT", "props": props,
              "costmap": cm, "path": None}
        pairs = list(props.items()) + [
            ("State562", st), (CLS, "pathPlannerRRT")]
        out = struct_of(pairs)
        register_obj(out)
        return out

    def plan565(it, a):
        if not a or cls_of(a[0]) != "pathPlannerRRT":
            return ORIG["plan"](it, a)
        name = "plan"
        if len(a) != 3:
            err(name, "plan(planner,startPose,goalPose) "
                "می‌خواهد")
        register_obj(a[0])
        st = fields_of(a[0])["State562"]
        cm = st["costmap"]
        start = vec_of(name, a[1], "startPose", 3)
        goal = vec_of(name, a[2], "goalPose", 3)
        if not pose_free(cm, start):
            err(name, "ژست آغاز در برخورد است")
        if not pose_free(cm, goal):
            err(name, "ژست هدف در برخورد است")
        p = st["props"]
        tol = np.asarray(p["GoalTolerance"],
                         dtype=float).ravel()
        bias = float(p["GoalBias"][0, 0])
        max_conn = float(p["MaxConnectionDistance"][0, 0])
        max_iter = int(p["MaxIterations"][0, 0])
        min_iter = int(p["MinIterations"][0, 0])
        rng = random.Random(565565)
        rows, cols = cm["costs"].shape
        lo = cm["loc"]
        hi = lo + np.array([cols, rows]) * cm["cell"]
        nodes = [start]
        parents = [-1]
        costs = [0.0]
        goal_idx = None

        def reached(pose):
            return abs(pose[0] - goal[0]) <= tol[0] \
                and abs(pose[1] - goal[1]) <= tol[1] \
                and abs(wrap_deg(pose[2] - goal[2])) \
                <= tol[2]

        if reached(start):
            goal_idx = 0
        iters = 0
        while goal_idx is None and iters < max_iter:
            iters += 1
            if rng.random() < bias:
                sample = goal.copy()
            else:
                sample = np.array([
                    rng.uniform(lo[0], hi[0]),
                    rng.uniform(lo[1], hi[1]),
                    rng.uniform(-180, 180)])
            arr = np.array(nodes)
            d = np.hypot(arr[:, 0] - sample[0],
                         arr[:, 1] - sample[1])
            near = int(np.argmin(d))
            delta = sample[:2] - nodes[near][:2]
            dist = float(np.hypot(*delta))
            if dist < 1e-9:
                continue
            step = min(dist, max_conn)
            new_xy = nodes[near][:2] + delta / dist * step
            heading = math.degrees(
                math.atan2(delta[1], delta[0]))
            # blend heading toward the sample heading
            new_pose = np.array([new_xy[0], new_xy[1],
                                 heading])
            if not segment_free(cm, nodes[near],
                                new_pose):
                continue
            # RRT* parent choice among near nodes
            best_parent = near
            best_cost = costs[near] + step
            radius = max_conn * 1.5
            for j in range(len(nodes)):
                dj = float(np.hypot(
                    *(nodes[j][:2] - new_xy)))
                if dj <= radius and costs[j] + dj \
                        < best_cost and segment_free(
                            cm, nodes[j], new_pose):
                    best_parent = j
                    best_cost = costs[j] + dj
            nodes.append(new_pose)
            parents.append(best_parent)
            costs.append(best_cost)
            new_idx = len(nodes) - 1
            # rewire neighbours through the new node
            for j in range(len(nodes) - 1):
                dj = float(np.hypot(
                    *(nodes[j][:2] - new_xy)))
                if dj <= radius and best_cost + dj \
                        < costs[j] and segment_free(
                            cm, new_pose, nodes[j]):
                    parents[j] = new_idx
                    costs[j] = best_cost + dj
            if reached(new_pose) and segment_free(
                    cm, new_pose, goal):
                if float(np.hypot(
                        *(goal[:2] - new_xy))) < 1e-9:
                    nodes[new_idx] = goal.copy()
                    goal_idx = new_idx
                else:
                    nodes.append(goal.copy())
                    parents.append(new_idx)
                    costs.append(best_cost + float(
                        np.hypot(*(goal[:2] - new_xy))))
                    goal_idx = len(nodes) - 1
        if goal_idx is None:
            err(name, "مسیر در MaxIterations یافت نشد")
        # honour MinIterations as extra exploration only
        # when it does not change the found path contract
        _ = min_iter
        chain = []
        idx = goal_idx
        while idx >= 0:
            chain.append(nodes[idx])
            idx = parents[idx]
        poses = np.array(chain[::-1])
        length = float(np.sum(np.hypot(
            *np.diff(poses[:, :2], axis=0).T))) \
            if len(poses) > 1 else 0.0
        path_st = {"kind": "drivingPath",
                   "props": {"Poses": poses,
                             "Length": np.array([[length]])},
                   "costmap": cm}
        st["path"] = path_st
        out = struct_of([
            ("Poses", poses),
            ("Length", np.array([[length]])),
            ("State562", path_st),
            (CLS, "drivingPath"),
        ])
        register_obj(out)
        return out

    def check_path_validity(it, a):
        name = "checkPathValidity"
        if len(a) != 2 or cls_of(a[0]) != "drivingPath":
            err(name, "checkPathValidity(path,costmap) "
                "می‌خواهد")
        register_obj(a[0])
        poses = fields_of(a[0])["State562"]["props"][
            "Poses"]
        _, cm = costmap_state(name, a[1])
        ok = all(segment_free(cm, poses[i], poses[i + 1])
                 for i in range(len(poses) - 1)) \
            if len(poses) > 1 else pose_free(cm, poses[0])
        return np.array([[bool(ok)]])

    def interpolate565(it, a):
        if a and cls_of(a[0]) == "drivingPath":
            name = "interpolate"
            if len(a) != 2:
                err(name, "interpolate(path,distances) "
                    "می‌خواهد")
            register_obj(a[0])
            poses = fields_of(a[0])["State562"]["props"][
                "Poses"]
            dists = vec_of(name, a[1], "distances")
            seg = np.hypot(*np.diff(poses[:, :2],
                                     axis=0).T)
            cum = np.concatenate([[0.0], np.cumsum(seg)])
            out = []
            for d in dists:
                d = min(max(d, 0.0), cum[-1])
                i = int(np.searchsorted(cum, d,
                                        side="right") - 1)
                i = min(i, len(poses) - 2) \
                    if len(poses) > 1 else 0
                if len(poses) == 1:
                    out.append(poses[0])
                    continue
                u = (d - cum[i]) / seg[i] if seg[i] else 0
                pose = poses[i] + u * (poses[i + 1]
                                       - poses[i])
                pose[2] = poses[i][2] + u * wrap_deg(
                    poses[i + 1][2] - poses[i][2])
                out.append(pose)
            return np.array(out).reshape(-1, 3)
        return ORIG["interpolate"](it, a)

    # ---------- composite lanes / parking (D7) -----------
    def lane_spec_connector(it, a):
        name = "laneSpecConnector"
        opts = opts_of(name, a,
                       ["TaperShape", "TaperLength",
                        "Position"])
        props = {
            "TaperShape": "Linear",
            "TaperLength": np.zeros((0, 0)),
            "Position": "Both",
        }
        if "TaperShape" in opts:
            props["TaperShape"] = text_arg(
                name, opts["TaperShape"], "TaperShape",
                ["Linear", "None"])
        if "TaperLength" in opts:
            props["TaperLength"] = np.array(
                [[pos_of(name, opts["TaperLength"],
                         "TaperLength")]])
        if "Position" in opts:
            props["Position"] = text_arg(
                name, opts["Position"], "Position",
                ["Right", "Left", "Both"])
        st = {"kind": "laneSpecConnector", "props": props,
              "taper_shape": props["TaperShape"],
              "position": props["Position"],
              "taper_length": float(
                  props["TaperLength"][0, 0])
              if props["TaperLength"].size else None}
        out = struct_of(list(props.items()) + [
            ("State562", st), (CLS, "laneSpecConnector")])
        register_obj(out)
        return out

    def connector_dict(obj):
        st = fields_of(obj)["State562"]
        return {"taper_shape": st["taper_shape"],
                "position": st["position"],
                "taper_length": st["taper_length"]}

    def composite_lane_spec(it, a):
        name = "compositeLaneSpec"
        if not a or not isinstance(a[0], StructArray) \
                or a[0].size < 1 or not all(
                    d.get(CLS) == "lanespec"
                    for d in a[0].flat_column_major()):
            err(name, "compositeLaneSpec(lsArray) می‌خواهد؛ "
                "lsArray آرایهٔ lanespec باشد")
        ls_dicts = a[0].flat_column_major()
        specs = []
        ls_objects = []
        for d in ls_dicts:
            register_fields(d)
            specs.append(d["State562"])
            ls_objects.append(struct_of(list(d.items())))
        n = len(specs)
        opts = opts_of(name, a[1:],
                       ["SegmentRange", "Connector"])
        if "SegmentRange" in opts:
            ranges = vec_of(name, opts["SegmentRange"],
                            "SegmentRange", n)
            if np.any(ranges <= 0) or abs(
                    ranges.sum() - 1.0) > 1e-9:
                err(name, "SegmentRange مثبت با مجموع 1 "
                    "باشد")
        else:
            ranges = np.full(n, 1.0 / n)
        connectors = []
        conn_obj = np.zeros((0, 0))
        if "Connector" in opts:
            cv = opts["Connector"]
            if not isinstance(cv, StructArray) \
                    or not all(
                        d.get(CLS) == "laneSpecConnector"
                        for d in cv.flat_column_major()):
                err(name, "Connector از laneSpecConnector "
                    "باشد")
            conn_dicts = cv.flat_column_major()
            if len(conn_dicts) == 1:
                connectors = [connector_dict(
                    struct_of(list(conn_dicts[0].items())))
                    for _ in range(max(n - 1, 0))]
            elif len(conn_dicts) == n - 1:
                connectors = [connector_dict(
                    struct_of(list(d.items())))
                    for d in conn_dicts]
            else:
                err(name, "Connector یکی یا N-1 رابط باشد")
            conn_obj = cv
        else:
            connectors = [{"taper_shape": "Linear",
                           "position": "Both",
                           "taper_length": None}
                          for _ in range(max(n - 1, 0))]
        props = {
            "LaneSpec": a[0],
            "SegmentRange": ranges.reshape(1, n),
            "Connector": conn_obj,
        }
        st = {"kind": "compositeLaneSpec", "props": props,
              "specs": specs, "ranges": ranges,
              "connectors": connectors,
              "ls_objects": ls_objects}
        out = struct_of(list(props.items()) + [
            ("State562", st), (CLS, "compositeLaneSpec")])
        register_obj(out)
        return out

    def parking_space(it, a):
        name = "parkingSpace"
        opts = opts_of(name, a,
                       ["Type", "Width", "Length", "Angle",
                        "MarkingColor", "MarkingWidth",
                        "MarkingStrength"])
        sp = {
            "kind": "parkingSpace",
            "type": text_arg(name, opts["Type"], "Type",
                             ["Regular", "Accessible",
                              "NoParking"])
            if "Type" in opts else "Regular",
            "width": pos_of(name, opts["Width"], "Width")
            if "Width" in opts else 2.6,
            "length": pos_of(name, opts["Length"],
                             "Length")
            if "Length" in opts else 5.5,
            "angle": scalar_of(name, opts["Angle"],
                               "Angle")
            if "Angle" in opts else 90.0,
            "marking_color": color_of(
                name, opts["MarkingColor"],
                "MarkingColor")
            if "MarkingColor" in opts
            else np.array([1.0, 1.0, 1.0]),
            "marking_width": pos_of(
                name, opts["MarkingWidth"], "MarkingWidth")
            if "MarkingWidth" in opts else 0.15,
            "marking_strength": scalar_of(
                name, opts["MarkingStrength"],
                "MarkingStrength")
            if "MarkingStrength" in opts else 1.0,
            "center": np.zeros(2), "orientation": 0.0,
        }
        if not 20 <= sp["angle"] <= 160:
            err(name, "Angle در بازهٔ 20 تا 160 باشد")
        if not 0.5 <= sp["width"] <= 100 \
                or not 0.5 <= sp["length"] <= 100:
            err(name, "Width و Length در بازهٔ 0.5 تا "
                "100 باشد")
        if not 0 <= sp["marking_strength"] <= 1:
            err(name, "MarkingStrength در بازهٔ 0 تا 1 "
                "باشد")
        out = struct_of(list(space_snapshot(sp).items()))
        register_obj(out)
        return out

    def parking_lot(it, a):
        name = "parkingLot"
        if len(a) < 2:
            err(name, "parkingLot(scenario,vertices) "
                "می‌خواهد")
        _, st = scenario_state(name, a[0])
        verts = arr_of(name, a[1], "vertices")
        if verts.shape[1] == 3:
            verts = verts[:, :2]
        if verts.shape[1] != 2 or len(verts) < 3:
            err(name, "vertices ماتریس N-by-2 با دست‌کم "
                "سه رأس باشد")
        if not np.all(np.isfinite(verts)):
            err(name, "vertices متناهی باشد")
        opts = opts_of(name, a[2:],
                       ["ParkingSpace", "Name"])
        lot = {"kind": "parkingLot", "vertices": verts,
               "spaces": [], "scenario": st,
               "name": text_arg(name, opts["Name"], "Name")
               if "Name" in opts else ""}
        st.setdefault("parking_lots", []).append(lot)
        out = struct_of(list(parking_snapshot(lot).items()))
        register_obj(out)
        if "ParkingSpace" in opts:
            # populate along every edge with the space type
            insert_parking_spaces(
                it, [out, opts["ParkingSpace"],
                     "Edge", np.array(
                         [[float(i + 1) for i in
                           range(len(verts))]])])
        sync_scenario(st)
        return out

    def insert_parking_spaces(it, a):
        name = "insertParkingSpaces"
        if len(a) < 2 or cls_of(a[0]) != "parkingLot":
            err(name, "insertParkingSpaces(lot,space) "
                "می‌خواهد")
        register_obj(a[0])
        lot = fields_of(a[0])["State562"]
        if not isinstance(a[1], StructArray) or not all(
                d.get(CLS) == "parkingSpace"
                for d in a[1].flat_column_major()):
            err(name, "space از parkingSpace باشد")
        templates = [d["State562"] for d in
                     a[1].flat_column_major()]
        rest = list(a[2:])
        num = None
        if rest and text_of(rest[0]) is None:
            num = vec_of(name, rest[0], "numSpaces")
            rest = rest[1:]
        opts = opts_of(name, rest,
                       ["Edge", "Offset", "Rows",
                        "Position", "Orientation"])
        if ("Edge" in opts) == ("Position" in opts):
            err(name, "یکی از Edge یا Position واجب است "
                "و هر دو با هم نمی‌شود")
        offset = scalar_of(name, opts["Offset"], "Offset") \
            if "Offset" in opts else 0.0
        if offset < 0:
            err(name, "Offset نامنفی باشد")
        rows = 1
        if "Rows" in opts:
            rv = scalar_of(name, opts["Rows"], "Rows")
            if rv != int(rv) or rv < 1:
                err(name, "Rows عدد صحیح مثبت باشد")
            rows = int(rv)
        made = []

        def add_space(template, center, orientation):
            sp = dict(template)
            sp["center"] = np.asarray(center, dtype=float)
            sp["orientation"] = float(orientation)
            lot["spaces"].append(sp)
            made.append(sp)

        if "Position" in opts:
            base = vec_of(name, opts["Position"],
                          "Position", 2)
            orient = scalar_of(name, opts["Orientation"],
                               "Orientation") \
                if "Orientation" in opts else 0.0
            th = math.radians(orient)
            along = np.array([math.cos(th), math.sin(th)])
            across = np.array([-math.sin(th),
                               math.cos(th)])
            counts = num if num is not None \
                else np.ones(len(templates))
            if counts.size == 1:
                counts = np.full(len(templates),
                                 counts[0])
            if counts.size != len(templates):
                err(name, "numSpaces به شمار گونه‌های "
                    "فضا باشد")
            x = 0.0
            for template, count in zip(templates, counts):
                for _ in range(int(count)):
                    for r in range(rows):
                        center = base + along * (
                            x + template["width"] / 2) \
                            + across * (
                                r * template["length"]
                                + template["length"] / 2)
                        add_space(template, center,
                                  orient + 90.0)
                    x += template["width"]
        else:
            edges = vec_of(name, opts["Edge"], "Edge")
            verts = lot["vertices"]
            centroid = verts.mean(axis=0)
            for e in edges:
                ei = int(e)
                if e != ei or not 1 <= ei <= len(verts):
                    err(name, "Edge شمارهٔ لبهٔ پارکینگ "
                        "باشد")
                p0 = verts[ei - 1]
                p1 = verts[ei % len(verts)]
                edge_vec = p1 - p0
                edge_len = float(np.hypot(*edge_vec))
                direction = edge_vec / edge_len
                inward = np.array([-direction[1],
                                   direction[0]])
                if np.dot(inward, centroid - p0) < 0:
                    inward = -inward
                template = templates[0]
                count = int(num[0]) if num is not None \
                    else int((edge_len - offset + 1e-9)
                             // template["width"])
                orient = math.degrees(math.atan2(
                    inward[1], inward[0]))
                for i in range(max(count, 0)):
                    s = offset + (i + 0.5) \
                        * template["width"]
                    if s > edge_len:
                        break
                    for r in range(rows):
                        center = p0 + direction * s \
                            + inward * (
                                r * template["length"]
                                + template["length"] / 2)
                        add_space(template, center, orient)
        # sync lot dicts + scenario snapshot
        for f in dicts_of(lot):
            f.update(parking_snapshot(lot))
            register_fields(f)
        sync_scenario(lot["scenario"])
        return np.zeros((0, 0))

    def parking_lane_marking_vertices(it, a):
        name = "parkingLaneMarkingVertices"
        if len(a) != 1:
            err(name, "parkingLaneMarkingVertices(actor) "
                "می‌خواهد")
        _, ego = actor_state_of(name, a[0])
        apply_trajectory(ego, ego["scenario"]["time"])
        verts = []
        faces = []
        for lot in ego["scenario"].get("parking_lots", []):
            for sp in lot.get("spaces", []):
                th = math.radians(sp["orientation"])
                along = np.array([math.cos(th),
                                  math.sin(th)])
                across = np.array([-math.sin(th),
                                   math.cos(th)])
                corners = []
                for dl, dw in ((-0.5, -0.5), (0.5, -0.5),
                               (0.5, 0.5), (-0.5, 0.5)):
                    c = sp["center"] \
                        + along * dl * sp["length"] \
                        + across * dw * sp["width"]
                    corners.append([c[0], c[1], 0.0])
                base = len(verts)
                verts.extend(corners)
                faces.append([base + 1, base + 2,
                              base + 3, base + 4])
        if verts:
            v = to_ego(np.array(verts), ego)
        else:
            v = np.zeros((0, 3))
        return multi_out(it, [
            v, np.array(faces, dtype=float).reshape(-1, 4)])

    # ---------- sensors (D4) -----------------------------
    def sensor_ctor(kind, defaults, num_keys, vec_keys,
                    enum_keys, checks):
        def ctor(it, a):
            name = kind
            opts = opts_of(name, a,
                           list(defaults))
            props = dict(defaults)
            for key, v in opts.items():
                if key in num_keys:
                    props[key] = np.array(
                        [[scalar_of(name, v, key)]])
                elif key in vec_keys:
                    n = vec_keys[key]
                    props[key] = vec_of(
                        name, v, key,
                        n if n else None).reshape(1, -1)
                elif key in enum_keys:
                    props[key] = text_arg(
                        name, v, key, enum_keys[key])
                else:
                    props[key] = v
            for key, fn in checks.items():
                val = float(np.asarray(props[key],
                                       dtype=float)
                            .ravel()[0])
                if not fn(val):
                    err(name, f"{key} بیرون بازهٔ سند است")
            st = {"kind": kind, "props": props}
            out = struct_of(list(props.items()) + [
                ("State562", st), (CLS, kind)])
            register_obj(out)
            return out
        return ctor

    vision_ctor = sensor_ctor(
        "visionDetectionGenerator",
        {"SensorIndex": np.array([[1.0]]),
         "DetectorOutput": "Objects only",
         "UpdateInterval": np.array([[0.1]]),
         "SensorLocation": np.array([[3.4, 0.0]]),
         "Height": np.array([[1.1]]),
         "Yaw": np.array([[0.0]]),
         "Pitch": np.array([[0.0]]),
         "Roll": np.array([[0.0]]),
         "FieldOfView": np.array([[43.6028, 33.3985]]),
         "MaxRange": np.array([[150.0]]),
         "MaxSpeed": np.array([[100.0]]),
         "MaxAllowedOcclusion": np.array([[0.5]]),
         "MinObjectImageSize": np.array([[15.0, 15.0]]),
         "DetectionProbability": np.array([[0.9]]),
         "FalsePositivesPerImage": np.array([[0.1]])},
        {"SensorIndex", "UpdateInterval", "Height", "Yaw",
         "Pitch", "Roll", "MaxRange", "MaxSpeed",
         "MaxAllowedOcclusion", "DetectionProbability",
         "FalsePositivesPerImage"},
        {"SensorLocation": 2, "FieldOfView": 2,
         "MinObjectImageSize": 2},
        {"DetectorOutput": ["Objects only", "Lanes only",
                            "Lanes with occlusion",
                            "Lanes and objects"]},
        {"SensorIndex": lambda v: v >= 0 and v == int(v),
         "UpdateInterval": lambda v: v > 0,
         "MaxRange": lambda v: v > 0,
         "DetectionProbability": lambda v: 0 <= v <= 1,
         "MaxAllowedOcclusion": lambda v: 0 <= v <= 1})

    radar_ctor = sensor_ctor(
        "drivingRadarDataGenerator",
        {"SensorIndex": np.array([[0.0]]),
         "UpdateRate": np.array([[10.0]]),
         "MountingLocation": np.array([[3.4, 0.0, 0.2]]),
         "MountingAngles": np.array([[0.0, 0.0, 0.0]]),
         "FieldOfView": np.array([[20.0, 5.0]]),
         "RangeLimits": np.array([[0.0, 100.0]]),
         "DetectionProbability": np.array([[0.9]]),
         "FalseAlarmRate": np.array([[1e-6]])},
        {"SensorIndex", "UpdateRate",
         "DetectionProbability", "FalseAlarmRate"},
        {"MountingLocation": 3, "MountingAngles": 3,
         "FieldOfView": 2, "RangeLimits": 2},
        {},
        {"SensorIndex": lambda v: v >= 0 and v == int(v),
         "UpdateRate": lambda v: v > 0,
         "DetectionProbability": lambda v: 0 <= v <= 1})

    ultrasonic_ctor = sensor_ctor(
        "ultrasonicDetectionGenerator",
        {"SensorIndex": np.array([[1.0]]),
         "UpdateRate": np.array([[10.0]]),
         "MountingLocation": np.array([[0.0, 0.0, 0.0]]),
         "MountingAngles": np.array([[0.0, 0.0, 0.0]]),
         "FieldOfView": np.array([[70.0, 35.0]]),
         "DetectionRange": np.array([[0.0, 5.0]]),
         "DetectionProbability": np.array([[0.9]])},
        {"SensorIndex", "UpdateRate",
         "DetectionProbability"},
        {"MountingLocation": 3, "MountingAngles": 3,
         "FieldOfView": 2, "DetectionRange": None},
        {},
        {"SensorIndex": lambda v: v >= 0 and v == int(v),
         "UpdateRate": lambda v: v > 0,
         "DetectionProbability": lambda v: 0 <= v <= 1})

    def add_sensors(it, a):
        name = "addSensors"
        if len(a) != 3:
            err(name, "addSensors(scenario,sensors,"
                "hostVehicleID) می‌خواهد")
        _, st = scenario_state(name, a[0])
        host_id = scalar_of(name, a[2], "hostVehicleID")
        if not any(x["id"] == host_id
                   for x in st["actors"]):
            err(name, "خودروی میزبان با این شناسه نیست")
        if isinstance(a[1], CellArray):
            items = [x for row in a[1].data for x in row]
        elif isinstance(a[1], StructArray):
            items = [struct_of(list(d.items()))
                     for d in a[1].flat_column_major()]
        else:
            items = [a[1]]
        sensors = st.setdefault("sensors", {})
        for item in items:
            if cls_of(item) not in (
                    "visionDetectionGenerator",
                    "drivingRadarDataGenerator",
                    "ultrasonicDetectionGenerator"):
                err(name, "حسگرها از مولدهای تشخیص "
                    "Automated Driving باشند")
            register_obj(item)
            s_st = fields_of(item)["State562"]
            idx = float(s_st["props"]["SensorIndex"][0, 0])
            if idx in sensors:
                err(name, "SensorIndex تکراری است")
            sensors[idx] = (s_st, host_id)
        return np.zeros((0, 0))

    DET_FIELDS = ["Time", "Measurement",
                  "MeasurementNoise", "SensorIndex",
                  "ObjectClassID", "MeasurementParameters",
                  "ObjectAttributes", "TargetIndex",
                  "FieldOfView"]

    def sensor_call(it, obj, a):
        """System-object call sensor(poses,time): ideal
        detections of the poses inside FOV and range."""
        name = cls_of(obj)
        register_obj(obj)
        st = fields_of(obj)["State562"]
        if not 1 <= len(a) <= 2:
            err(name, "sensor(poses,time) می‌خواهد")
        poses = a[0]
        if not isinstance(poses, StructArray):
            err(name, "poses ساختار ژست هدف باشد")
        time = scalar_of(name, a[1], "time") \
            if len(a) == 2 else 0.0
        loc, yaw, fov, rng = sensor_geometry(st)
        p = st["props"]
        idx = float(p["SensorIndex"][0, 0])
        dets = []
        for d in poses.flat_column_major():
            pos = np.asarray(d.get("Position",
                                   np.zeros((1, 3))),
                             dtype=float).ravel()[:3]
            vel = np.asarray(d.get("Velocity",
                                   np.zeros((1, 3))),
                             dtype=float).ravel()[:3]
            rel = pos[:2] - loc
            dist = float(np.hypot(*rel))
            bearing = math.degrees(
                math.atan2(rel[1], rel[0]))
            if dist > rng or abs(wrap_deg(bearing - yaw)) \
                    > fov / 2.0:
                continue
            class_id = float(np.asarray(
                d.get("ClassID", [[1.0]]), dtype=float)
                .ravel()[0]) if "ClassID" in d else 1.0
            if st["kind"] == \
                    "ultrasonicDetectionGenerator":
                measurement = np.array([[dist]])
                noise = np.array([[0.01]])
                fov_v = np.asarray(p["FieldOfView"],
                                   dtype=float)
            else:
                measurement = np.concatenate(
                    [pos, vel]).reshape(6, 1)
                noise = np.diag([0.1, 0.1, 0.1,
                                 0.5, 0.5, 0.5])
                fov_v = np.asarray(p["FieldOfView"],
                                   dtype=float)
            dets.append({
                "Time": np.array([[time]]),
                "Measurement": measurement,
                "MeasurementNoise": noise,
                "SensorIndex": np.array([[idx]]),
                "ObjectClassID": np.array([[class_id]]),
                "MeasurementParameters":
                    np.zeros((0, 0)),
                "ObjectAttributes": np.zeros((0, 0)),
                "TargetIndex": np.array(
                    [[float(np.asarray(
                        d.get("ActorID", [[0.0]]),
                        dtype=float).ravel()[0])]]),
                "FieldOfView": fov_v,
            })
        if st["kind"] == "ultrasonicDetectionGenerator":
            # closest object only per ultrasonic sensor
            dets = sorted(
                dets, key=lambda d:
                d["Measurement"][0, 0])[:1]
        out = struct_col(DET_FIELDS, dets)
        return multi_out(it, [out,
                              np.array([[float(len(dets))]])])

    PREV_CALL = getattr(_mr, "_STRUCT_CALL_HOOK", None)

    def struct_call_hook(it, obj):
        if cls_of(obj) in ("visionDetectionGenerator",
                           "drivingRadarDataGenerator",
                           "ultrasonicDetectionGenerator"):
            return lambda a: sensor_call(it, obj, a)
        if PREV_CALL is not None:
            return PREV_CALL(it, obj)
        return None

    def chase_plot(it, a):
        name = "chasePlot"
        if not a:
            err(name, "chasePlot(actor) می‌خواهد")
        _, ego = actor_state_of(name, a[0])
        st = ego["scenario"]
        for ac in st["actors"]:
            apply_trajectory(ac, st["time"])
        bounds = road_boundaries565(it, [a[0]])
        drawn = 0
        for row in bounds.data:
            pts = row[0]
            if isinstance(pts, np.ndarray) and len(pts):
                ORIG["plot"](it, [pts[:, 0].reshape(1, -1),
                                          pts[:, 1].reshape(1, -1)])
                drawn += 1
        ORIG["plot"](it, [np.array([[0.0, 0.0]]),
                          np.array([[0.0, 0.0]])])
        return np.zeros((0, 0))

    # ---------- road network import / export (D4) --------
    def road_network(it, a):
        name = "roadNetwork"
        if len(a) < 3:
            err(name, "roadNetwork(scenario,source,...) "
                "می‌خواهد")
        _, st = scenario_state(name, a[0])
        source = text_arg(
            name, a[1], "source",
            ["OpenDRIVE", "OpenStreetMap", "HEREHDLiveMap",
             "ZenrinJapanMap"])
        if source in ("HEREHDLiveMap", "ZenrinJapanMap"):
            err(name, f"{source} خدمت وب با اعتبارنامه "
                "است و در Taraz ساخته نشده است")
        path = text_of(a[2])
        if path is None:
            err(name, "نام فایل نقشه متن باشد")
        if not os.path.isfile(path):
            err(name, f"فایل نقشه یافت نشد: {path}")
        opts = opts_of(name, a[3:], ["ShowLaneTypes"])
        _ = opts
        made = 0
        if source == "OpenDRIVE":
            tree = _ET.parse(path)
            for road_el in tree.getroot().iter("road"):
                pts = []
                widths = []
                for geo in road_el.iter("geometry"):
                    x = float(geo.get("x", 0))
                    y = float(geo.get("y", 0))
                    hdg = float(geo.get("hdg", 0))
                    length = float(geo.get("length", 0))
                    pts.append([x, y])
                    pts.append([x + length
                                * math.cos(hdg),
                                y + length
                                * math.sin(hdg)])
                for lane in road_el.iter("lane"):
                    if lane.get("type") == "driving":
                        w_el = lane.find("width")
                        widths.append(float(
                            w_el.get("a", 3.6))
                            if w_el is not None else 3.6)
                if len(pts) < 2:
                    continue
                centers = np.array(pts)
                args = [a[0], centers]
                if widths:
                    n = len(widths)
                    ls = ORIG["lanespec"](
                        it, [np.array([[float(n)]]),
                             "Width",
                             np.array([widths])])
                    args += ["Lanes", ls]
                road565(it, args)
                made += 1
        else:  # OpenStreetMap subset
            tree = _ET.parse(path)
            nodes = {}
            for node in tree.getroot().iter("node"):
                nodes[node.get("id")] = (
                    float(node.get("lat")),
                    float(node.get("lon")))
            if not nodes:
                err(name, "گره‌ای در فایل OpenStreetMap "
                    "نیست")
            lat0 = float(np.mean([v[0]
                                  for v in nodes.values()]))
            lon0 = float(np.mean([v[1]
                                  for v in nodes.values()]))
            for way in tree.getroot().iter("way"):
                tags = {t.get("k"): t.get("v")
                        for t in way.iter("tag")}
                if "highway" not in tags:
                    continue
                pts = []
                for nd in way.iter("nd"):
                    lat, lon = nodes[nd.get("ref")]
                    pts.append([
                        (lon - lon0) * 111320.0
                        * math.cos(math.radians(lat0)),
                        (lat - lat0) * 110540.0])
                if len(pts) < 2:
                    continue
                road565(it, [a[0], np.array(pts)])
                made += 1
        sync_scenario(st)
        return np.array([[float(made)]])

    def export565(it, a):
        name = "export"
        if a and cls_of(a[0]) != "drivingScenario":
            if "export" in ORIG:
                return ORIG["export"](it, a)
            err(name, "export(scenario,format,filename) "
                "می‌خواهد")
        if len(a) < 3:
            err(name, "export(scenario,format,filename) "
                "می‌خواهد")
        _, st = scenario_state(name, a[0])
        fmt = text_arg(name, a[1], "format",
                       ["OpenDRIVE", "OpenSCENARIO"])
        path = text_of(a[2])
        if path is None:
            err(name, "نام فایل خروجی متن باشد")
        opts = opts_of(name, a[3:],
                       ["Version", "Overwrite"])
        _ = opts
        for ac in st["actors"]:
            apply_trajectory(ac, st["time"])
        if fmt == "OpenDRIVE":
            write_xodr(st, path)
            return np.zeros((0, 0))
        # OpenSCENARIO: scenario file + companion road file
        base, _ext = os.path.splitext(path)
        xodr_path = base + "_OpenDRIVE.xodr"
        write_xodr(st, xodr_path)
        root = _ET.Element("OpenSCENARIO")
        header = _ET.SubElement(root, "FileHeader")
        header.set("revMajor", "1")
        header.set("revMinor", "0")
        header.set("description", "Taraz export")
        road_net = _ET.SubElement(root, "RoadNetwork")
        logic = _ET.SubElement(road_net, "LogicFile")
        logic.set("filepath",
                  os.path.basename(xodr_path))
        entities = _ET.SubElement(root, "Entities")
        for ac in st["actors"]:
            obj = _ET.SubElement(entities, "ScenarioObject")
            obj.set("name", ac["name"] or
                    f"Actor{ac['id']}")
            vehicle = _ET.SubElement(obj, "Vehicle")
            vehicle.set("name", "car")
            vehicle.set("vehicleCategory", "car")
        story = _ET.SubElement(root, "Storyboard")
        init = _ET.SubElement(story, "Init")
        actions = _ET.SubElement(init, "Actions")
        for ac in st["actors"]:
            private = _ET.SubElement(actions, "Private")
            private.set("entityRef", ac["name"] or
                        f"Actor{ac['id']}")
            act = _ET.SubElement(private, "PrivateAction")
            teleport = _ET.SubElement(act, "TeleportAction")
            pos_el = _ET.SubElement(teleport, "Position")
            world = _ET.SubElement(pos_el, "WorldPosition")
            world.set("x", repr(float(ac["pos"][0])))
            world.set("y", repr(float(ac["pos"][1])))
            world.set("z", repr(float(ac["pos"][2])))
            world.set("h", repr(math.radians(ac["yaw"])))
        _ET.ElementTree(root).write(
            path, encoding="utf-8", xml_declaration=True)
        return np.zeros((0, 0))

    def write_xodr(st, path):
        root = _ET.Element("OpenDRIVE")
        header = _ET.SubElement(root, "header")
        header.set("revMajor", "1")
        header.set("revMinor", "6")
        header.set("name", "Taraz")
        for i, rd in enumerate(st["roads"]):
            road_el = _ET.SubElement(root, "road")
            road_el.set("name", rd.get("name") or "")
            road_el.set("id", str(i + 1))
            centers = rd["centers"]
            total = float(np.sum(np.hypot(
                *np.diff(centers, axis=0).T))) \
                if len(centers) > 1 else 0.0
            road_el.set("length", repr(total))
            plan = _ET.SubElement(road_el, "planView")
            for j in range(len(centers) - 1):
                d = centers[j + 1] - centers[j]
                geo = _ET.SubElement(plan, "geometry")
                geo.set("s", repr(float(np.sum(np.hypot(
                    *np.diff(centers[:j + 1], axis=0).T)))
                    if j else 0.0))
                geo.set("x", repr(float(centers[j][0])))
                geo.set("y", repr(float(centers[j][1])))
                geo.set("hdg", repr(math.atan2(d[1], d[0])))
                geo.set("length", repr(float(
                    math.hypot(float(d[0]),
                               float(d[1])))))
                _ET.SubElement(geo, "line")
            lanes_el = _ET.SubElement(road_el, "lanes")
            section = _ET.SubElement(lanes_el, "laneSection")
            section.set("s", "0")
            spec = rd.get("spec")
            if isinstance(spec, dict) and "composite" in spec:
                spec = spec["composite"][0]
            if isinstance(spec, dict) and "widths" in spec:
                left = _ET.SubElement(section, "left")
                right = _ET.SubElement(section, "right")
                for k, w in enumerate(spec["widths"]):
                    side = left if k < spec["nl"] else right
                    lane = _ET.SubElement(side, "lane")
                    lane.set("id", str(
                        spec["nl"] - k if k < spec["nl"]
                        else -(k - spec["nl"] + 1)))
                    lane.set("type", "driving")
                    width_el = _ET.SubElement(lane, "width")
                    width_el.set("sOffset", "0")
                    width_el.set("a", repr(float(w)))
                    width_el.set("b", "0")
                    width_el.set("c", "0")
                    width_el.set("d", "0")
            for ac in st["actors"]:
                objects = _ET.SubElement(road_el, "objects")
                obj = _ET.SubElement(objects, "object")
                obj.set("id", str(ac["id"]))
                obj.set("name", ac["name"] or "")
                obj.set("x", repr(float(ac["pos"][0])))
                obj.set("y", repr(float(ac["pos"][1])))
                obj.set("z", repr(float(ac["pos"][2])))
                obj.set("hdg", repr(math.radians(
                    ac["yaw"])))
                obj.set("length", repr(float(
                    ac["length"])))
                obj.set("width", repr(float(ac["width"])))
                obj.set("height", repr(float(
                    ac["height"])))
                break
        _ET.ElementTree(root).write(
            path, encoding="utf-8", xml_declaration=True)

    # ---------- object protocol (D2) ---------------------
    def display_class(v):
        cls = cls_of(v)
        if cls is None:
            return None
        if cls == "laneMarking":
            f = fields_of(v)
            typ = f.get("Type", "")
            return {"Solid": "SolidMarking",
                    "Dashed": "DashedMarking",
                    "DoubleSolid": "CompoundMarking",
                    "DoubleDashed": "CompoundMarking",
                    }.get(typ, "LaneMarking")
        return CLASS_OF.get(cls, cls)

    def class565(it, a):
        if a and cls_of(a[0]) is not None:
            return display_class(a[0])
        return ORIG["class"](it, a)

    def isa565(it, a):
        if len(a) == 2 and cls_of(a[0]) is not None:
            want = text_of(a[1])
            if want is None:
                err("isa", "isa(x,'class') می‌خواهد")
            mine = display_class(a[0])
            if want == mine:
                return np.array([[True]])
            if want == "handle" and cls_of(a[0]) in \
                    HANDLE_CLS:
                return np.array([[True]])
            return np.array([[False]])
        return ORIG["isa"](it, a)

    def isobject565(it, a):
        if a and cls_of(a[0]) is not None:
            return np.array([[True]])
        return ORIG["isobject"](it, a)

    def fieldnames565(it, a):
        if a and cls_of(a[0]) is not None:
            register_obj(a[0])
            f = fields_of(a[0])
            st = f.get("State562")
            if isinstance(st, dict) and st.get("kind") \
                    in ("actor", "vehicle", "barrier"):
                sync_actor(st)
            return CellArray([[x] for x in
                              public_fields(f)])
        return ORIG["fieldnames"](it, a)

    def properties565(it, a):
        if a and cls_of(a[0]) is not None:
            return fieldnames565(it, a)
        return ORIG["properties"](it, a)

    METHODS = {
        "drivingScenario": ["advance", "restart", "record",
                            "road", "actor", "vehicle",
                            "barrier", "parkingLot",
                            "actorPoses", "actorProfiles",
                            "roadBoundaries", "targetPoses",
                            "addSensors", "roadNetwork",
                            "export", "plot"],
        "vehicle": ["trajectory", "smoothTrajectory",
                    "currentLane", "laneBoundaries",
                    "laneMarkingVertices",
                    "parkingLaneMarkingVertices",
                    "targetPoses", "targetOutlines",
                    "chasePlot", "state"],
        "actor": ["trajectory", "smoothTrajectory",
                  "currentLane", "laneBoundaries",
                  "targetPoses", "chasePlot", "state"],
        "barrier": ["targetOutlines"],
        "vehicleCostmap": ["getCosts", "setCosts",
                           "checkFree", "checkOccupied"],
        "pathPlannerRRT": ["plan"],
        "drivingPath": ["checkPathValidity",
                        "interpolate"],
        "parkingLot": ["insertParkingSpaces"],
    }

    def methods565(it, a):
        if a and cls_of(a[0]) is not None:
            names = METHODS.get(cls_of(a[0]), [])
            return CellArray([[x] for x in names])
        return ORIG["methods"](it, a)

    def disp565(it, a):
        if a and cls_of(a[0]) is not None:
            register_obj(a[0])
            f = fields_of(a[0])
            st = f.get("State562")
            if isinstance(st, dict):
                if st.get("kind") in ("actor", "vehicle",
                                      "barrier"):
                    apply_trajectory(
                        st, st["scenario"]["time"])
                    sync_actor(st)
                elif f.get(CLS) == "drivingScenario":
                    sync_all_actors(st)
            lines = [f"  {display_class(a[0])} with "
                     "properties:"]
            for key in public_fields(f):
                v = f[key]
                if isinstance(v, np.ndarray) \
                        and v.size == 1:
                    shown = f"{float(v.ravel()[0]):g}"
                elif isinstance(v, np.ndarray):
                    shown = f"[{v.shape[0]}x{v.shape[1]} "
                    shown += "double]"
                elif isinstance(v, StructArray):
                    shown = f"[{v.nrows}x{v.ncols} " \
                        "struct]"
                elif isinstance(v, str):
                    shown = f"'{v}'"
                else:
                    shown = type(v).__name__
                lines.append(f"    {key}: {shown}")
            print("\n".join(lines))
            return np.zeros((0, 0))
        return ORIG["disp"](it, a)

    def copy565(it, a):
        if a and cls_of(a[0]) is not None:
            register_obj(a[0])
            f = fields_of(a[0])
            st = f.get("State562")
            new_st = _copy.deepcopy(st)
            # scenario back-reference: a copied actor
            # keeps pointing at the original scenario
            # state (half: MATLAB copy semantics for
            # scenario-owned actors are not modelled)
            if isinstance(st, dict) and "scenario" in st:
                new_st["scenario"] = st["scenario"]
            pairs = []
            for k, v in f.items():
                if k == "State562":
                    pairs.append((k, new_st))
                else:
                    pairs.append(
                        (k, _copy.deepcopy(v)))
            out = struct_of(pairs)
            register_obj(out)
            if isinstance(new_st, dict) and new_st.get(
                    "kind") in ("actor", "vehicle",
                                "barrier"):
                sync_actor(new_st)
            return out
        return ORIG["copy"](it, a)

    def get565(it, a):
        if a and cls_of(a[0]) is not None:
            register_obj(a[0])
            f = fields_of(a[0])
            st = f.get("State562")
            if isinstance(st, dict) and st.get("kind") \
                    in ("actor", "vehicle", "barrier"):
                apply_trajectory(st,
                                 st["scenario"]["time"])
                sync_actor(st)
            elif isinstance(st, dict) and f.get(CLS) \
                    == "drivingScenario":
                sync_all_actors(st)
            if len(a) == 1:
                return struct_of([
                    (k, f[k]) for k in public_fields(f)])
            if len(a) == 2:
                key = text_of(a[1])
                if key is None or key not in f \
                        or key in INTERNAL:
                    err("get", "نام ویژگی ناشناخته است")
                return f[key]
            err("get", "get(obj) یا get(obj,'prop') "
                "می‌خواهد")
        return ORIG["get"](it, a)

    def set565(it, a):
        if a and cls_of(a[0]) is not None:
            if len(a) < 3 or len(a) % 2 == 0:
                err("set", "set(obj,'prop',value,...) "
                    "می‌خواهد")
            for i in range(1, len(a), 2):
                key = text_of(a[i])
                if key is None:
                    err("set", "نام ویژگی متن باشد")
                if assign_hook(a[0], key, a[i + 1]) \
                        is None:
                    err("set", f"ویژگی {key} روی این شیء "
                        "نیست")
            return np.zeros((0, 0))
        return ORIG["set"](it, a)

    def plot565(it, a):
        if a and cls_of(a[0]) in ("drivingScenario",
                                  "actor", "vehicle"):
            name = "plot"
            if cls_of(a[0]) == "drivingScenario":
                _, st = scenario_state(name, a[0])
                for ac in st["actors"]:
                    apply_trajectory(ac, st["time"])
                bounds = road_boundaries565(it, [a[0]])
                for row in bounds.data:
                    pts = row[0]
                    if isinstance(pts, np.ndarray) \
                            and len(pts):
                        ORIG["plot"](
                            it,
                            [pts[:, 0].reshape(1, -1),
                             pts[:, 1].reshape(1, -1)])
                for ac in st["actors"]:
                    ORIG["plot"](
                        it, [np.array([[ac["pos"][0],
                                        ac["pos"][0]]]),
                             np.array([[ac["pos"][1],
                                        ac["pos"][1]]])])
            else:
                return chase_plot(it, a)
            return np.zeros((0, 0))
        return ORIG["plot"](it, a)

    # ---------- assignment hook (D1/D2) ------------------
    def assign_hook(value, field, val):
        cls = cls_of(value)
        if cls is None:
            if PREV_HOOK is not None:
                return PREV_HOOK(value, field, val)
            return None
        register_obj(value)
        f = fields_of(value)
        st = f.get("State562")
        if not isinstance(st, dict):
            return None
        name = display_class(value)
        if field in INTERNAL:
            err(name, f"ویژگی {field} خواندنی است")
        kind = st.get("kind", cls)
        if cls == "drivingScenario":
            if field in ("IsRunning", "Actors", "Barriers",
                         "ParkingLots"):
                err(name, f"ویژگی {field} خواندنی است")
            if field == "SampleTime":
                st["sample_time"] = pos_of(
                    name, val, "SampleTime")
            elif field == "StopTime":
                v = scalar_of(name, val, "StopTime")
                if not (v > 0 or math.isinf(v)):
                    err(name, "StopTime مثبت یا Inf باشد")
                st["stop_time"] = v
            elif field == "SimulationTime":
                v = scalar_of(name, val, "SimulationTime")
                if v < 0:
                    err(name, "SimulationTime نامنفی باشد")
                st["time"] = v
                st["running"] = v > 0
            elif field == "GeoReference":
                st["geo"] = vec_of(name, val,
                                   "GeoReference", 3) \
                    .reshape(1, 3)
            else:
                err(name, f"ویژگی {field} روی "
                    "drivingScenario نیست")
            sync_all_actors(st)
            return value
        if kind in ("actor", "vehicle", "barrier"):
            if field == "ActorID":
                err(name, "ActorID خواندنی است")
            if field == "Position":
                st["pos"] = vec_of(name, val, "Position",
                                   3)
                st["traj"] = None
            elif field == "Velocity":
                st["vel"] = vec_of(name, val, "Velocity",
                                   3)
            elif field in ("Yaw", "Pitch", "Roll"):
                st[field.lower()] = scalar_of(
                    name, val, field)
                if field == "Yaw":
                    st["traj"] = None
            elif field == "AngularVelocity":
                st["angvel"] = vec_of(
                    name, val, "AngularVelocity", 3)
            elif field in ("Length", "Width", "Height"):
                st[field.lower()] = pos_of(name, val,
                                           field)
                if kind == "vehicle":
                    if field == "Length":
                        wb = st["length"] - st["front"] \
                            - st["rear"]
                        if wb <= 0:
                            err(name, "Length از مجموع "
                                "FrontOverhang و "
                                "RearOverhang بزرگ‌تر باشد")
                        st["wheelbase"] = wb
            elif field in ("FrontOverhang",
                           "RearOverhang", "Wheelbase"):
                if kind != "vehicle":
                    err(name, f"ویژگی {field} روی این "
                        "بازیگر نیست")
                key = {"FrontOverhang": "front",
                       "RearOverhang": "rear",
                       "Wheelbase": "wheelbase"}[field]
                st[key] = pos_of(name, val, field)
                st["length"] = st["wheelbase"] \
                    + st["front"] + st["rear"]
            elif field == "ClassID":
                v = scalar_of(name, val, "ClassID")
                if v != int(v) or v < 0:
                    err(name, "ClassID عدد صحیح نامنفی "
                        "باشد")
                st["classid"] = v
            elif field == "Name":
                t = text_of(val)
                if t is None:
                    err(name, "Name متن باشد")
                st["name"] = t
            elif field in ("Color", "PlotColor"):
                st["color"] = color_of(name, val, field)
            elif field == "EntryTime":
                st["entry"] = scalar_of(name, val,
                                        "EntryTime")
            elif field == "ExitTime":
                st["exit"] = scalar_of(name, val,
                                       "ExitTime")
            elif field == "RoadEdge" and kind == "barrier":
                st["edge"] = text_arg(name, val, "RoadEdge",
                                      ["left", "right"])
            elif field in ("Mesh", "RCSPattern",
                           "RCSAzimuthAngles",
                           "RCSElevationAngles"):
                st[field] = val
            else:
                err(name, f"ویژگی {field} روی {name} "
                    "نیست")
            sync_actor(st)
            sync_scenario(st["scenario"])
            return value
        if cls == "vehicleDimensions":
            if field in ("Length", "Width", "Height",
                         "Wheelbase", "FrontOverhang",
                         "RearOverhang"):
                key = {"Length": "length", "Width": "width",
                       "Height": "height",
                       "Wheelbase": "wheelbase",
                       "FrontOverhang": "front",
                       "RearOverhang": "rear"}[field]
                st[key] = pos_of(name, val, field)
                if field == "Length":
                    wb = st["length"] - st["front"] \
                        - st["rear"]
                    if wb <= 0:
                        err(name, "Length از مجموع "
                            "FrontOverhang و RearOverhang "
                            "بزرگ‌تر باشد")
                    st["wheelbase"] = wb
                else:
                    st["length"] = st["wheelbase"] \
                        + st["front"] + st["rear"]
            elif field == "Units":
                st["units"] = text_arg(
                    name, val, "Units",
                    ["meters", "feet", "inches"])
            else:
                err(name, f"ویژگی {field} روی "
                    "vehicleDimensions نیست")
            sync_dims(st)
            return value
        if cls == "vehicleCostmap":
            if field in ("CellSize", "MapSize",
                         "MapExtent"):
                err(name, f"ویژگی {field} پس از ساخت "
                    "خواندنی است")
            if field == "MapLocation":
                st["loc"] = vec_of(name, val,
                                   "MapLocation", 2)
            elif field == "FreeThreshold":
                v = scalar_of(name, val, "FreeThreshold")
                if not 0 <= v <= 1:
                    err(name, "FreeThreshold در بازهٔ 0 "
                        "تا 1 باشد")
                st["free"] = v
            elif field == "OccupiedThreshold":
                v = scalar_of(name, val,
                              "OccupiedThreshold")
                if not 0 <= v <= 1:
                    err(name, "OccupiedThreshold در "
                        "بازهٔ 0 تا 1 باشد")
                st["occupied"] = v
            elif field == "CollisionChecker":
                if val is None or (isinstance(
                        val, np.ndarray) and val.size == 0):
                    st["checker"] = None
                    st["checker_obj"] = np.zeros((0, 0))
                elif cls_of(val) == \
                        "inflationCollisionChecker":
                    register_obj(val)
                    st["checker"] = fields_of(val)[
                        "State562"]
                    st["checker_obj"] = val
                else:
                    err(name, "CollisionChecker از "
                        "inflationCollisionChecker باشد")
            else:
                err(name, f"ویژگی {field} روی "
                    "vehicleCostmap نیست")
            sync_costmap(st)
            return value
        if cls == "inflationCollisionChecker":
            if field == "InflationRadius":
                st["radius"] = pos_of(name, val,
                                      "InflationRadius")
            elif field == "NumCircles":
                v = scalar_of(name, val, "NumCircles")
                if v != int(v) or v < 1:
                    err(name, "NumCircles عدد صحیح مثبت "
                        "باشد")
                st["n"] = int(v)
                dims = st["dims"]
                st["centers"] = np.array([
                    -dims["rear"] + (i + 0.5)
                    * dims["length"] / st["n"]
                    for i in range(st["n"])])
                st["radius"] = 0.5 * math.hypot(
                    dims["length"] / st["n"],
                    dims["width"])
            elif field == "VehicleDimensions":
                if cls_of(val) != "vehicleDimensions":
                    err(name, "VehicleDimensions از "
                        "vehicleDimensions باشد")
                register_obj(val)
                st["dims"] = fields_of(val)["State562"]
                dims = st["dims"]
                st["centers"] = np.array([
                    -dims["rear"] + (i + 0.5)
                    * dims["length"] / st["n"]
                    for i in range(st["n"])])
                st["radius"] = 0.5 * math.hypot(
                    dims["length"] / st["n"],
                    dims["width"])
            else:
                err(name, f"ویژگی {field} روی "
                    "inflationCollisionChecker نیست")
            sync_checker(st)
            return value
        if cls == "lanespec":
            err(name, "ویژگی‌های lanespec پس از ساخت "
                "خواندنی است")
        if cls == "laneMarking":
            if field in ("Width", "Length", "Space"):
                st[field] = np.array(
                    [[pos_of(name, val, field)]])
            elif field == "Color":
                st["Color"] = color_of(name, val,
                                       "Color").reshape(1, 3)
            elif field == "Strength":
                v = scalar_of(name, val, "Strength")
                if not 0 <= v <= 1:
                    err(name, "Strength در بازهٔ 0 تا 1 "
                        "باشد")
                st["Strength"] = np.array([[v]])
            else:
                err(name, f"ویژگی {field} روی "
                    "laneMarking نیست")
            for d in dicts_of(st):
                d.update(st)
            return value
        if kind in ("visionDetectionGenerator",
                    "drivingRadarDataGenerator",
                    "ultrasonicDetectionGenerator",
                    "laneSpecConnector",
                    "compositeLaneSpec", "pathPlannerRRT"):
            props = st["props"]
            if field not in props:
                err(name, f"ویژگی {field} روی {name} "
                    "نیست")
            if kind == "pathPlannerRRT" and field \
                    == "Costmap":
                _, cm = costmap_state(name, val)
                st["costmap"] = cm
                props["Costmap"] = val
            elif isinstance(props[field], str):
                props[field] = text_of(val) or err(
                    name, f"{field} متن باشد")
            elif isinstance(props[field], np.ndarray):
                props[field] = np.asarray(
                    val, dtype=float).reshape(
                        props[field].shape) \
                    if props[field].size else np.asarray(
                        val, dtype=float)
            else:
                props[field] = val
            if kind == "laneSpecConnector":
                st["taper_shape"] = props["TaperShape"]
                st["position"] = props["Position"]
                tl = props["TaperLength"]
                st["taper_length"] = float(tl[0, 0]) \
                    if isinstance(tl, np.ndarray) \
                    and tl.size else None
            if kind == "pathPlannerRRT":
                st["path"] = None
            sync_props(st)
            return value
        if kind == "parkingSpace":
            if field == "Width":
                st["width"] = pos_of(name, val, "Width")
            elif field == "Length":
                st["length"] = pos_of(name, val, "Length")
            elif field == "Angle":
                v = scalar_of(name, val, "Angle")
                if not 20 <= v <= 160:
                    err(name, "Angle در بازهٔ 20 تا 160 "
                        "باشد")
                st["angle"] = v
            elif field == "Type":
                st["type"] = text_arg(
                    name, val, "Type",
                    ["Regular", "Accessible", "NoParking"])
            elif field == "MarkingColor":
                st["marking_color"] = color_of(
                    name, val, "MarkingColor")
            elif field == "MarkingWidth":
                st["marking_width"] = pos_of(
                    name, val, "MarkingWidth")
            elif field == "MarkingStrength":
                v = scalar_of(name, val, "MarkingStrength")
                if not 0 <= v <= 1:
                    err(name, "MarkingStrength در بازهٔ "
                        "0 تا 1 باشد")
                st["marking_strength"] = v
            else:
                err(name, f"ویژگی {field} روی "
                    "parkingSpace نیست")
            for d in dicts_of(st):
                d.update(space_snapshot(st))
                register_fields(d)
            return value
        if kind == "parkingLot":
            if field == "Name":
                t = text_of(val)
                if t is None:
                    err(name, "Name متن باشد")
                st["name"] = t
                for d in dicts_of(st):
                    d.update(parking_snapshot(st))
                    register_fields(d)
                sync_scenario(st["scenario"])
                return value
            err(name, f"ویژگی {field} روی parkingLot "
                "خواندنی است")
        if kind == "drivingPath":
            err(name, "ویژگی‌های مسیر برنامه‌ریزی خواندنی "
                "است")
        if PREV_HOOK is not None:
            return PREV_HOOK(value, field, val)
        return None

    # ---------- registration -----------------------------
    S = {}
    new_names = []

    def override(name, fn, note):
        note = "\nگام ۵۶۵: " + note
        help_text = ORIG_HELP.get(name, name)
        if "مثال:" in help_text:
            head, tail = help_text.split("مثال:", 1)
            help_text = head.rstrip() + note \
                + "\nمثال:" + tail
        else:
            help_text = help_text + note
        S[name] = (fn, help_text,
                   ORIG_ARITY.get(name, (-1, 1)),
                   ORIG_CAT.get(name, cat))

    def add(name, fn, help_text, category, arity,
            examples):
        S[name] = (fn, help_text + "\nمثال: "
                   + examples[0], arity,
                   ORIG_CAT.get(name, category))
        if name not in ORIG:
            new_names.append(name)

    add("advance", advance565,
        "advance گام شبیه‌سازی سناریوی رانندگی یا صحنهٔ "
        "پهپاد را پیش می‌برد. r=advance(scenario) یک "
        "SampleTime پیش می‌رود و تا وقتی شبیه‌سازی "
        "ادامه دارد true می‌دهد؛ با گذر از StopTime یا "
        "پایان مسیر هر بازیگر می‌ایستد.",
        cat, (-1, 1),
        ["sc=drivingScenario('SampleTime',0.1); "
         "v=vehicle(sc); trajectory(v,[0 0;30 0],10); "
         "r=advance(sc); s=sc.SimulationTime"])
    add("record", record565,
        "record(scenario) سناریو را از آغاز تا StopTime "
        "یا پایان مسیر اجرا و حالت بازیگران را در هر گام "
        "ثبت می‌کند؛ خروجی آرایهٔ ساختار با "
        "SimulationTime و Actors است.",
        cat, (1, 1),
        ["sc=drivingScenario('SampleTime',0.5,"
         "'StopTime',1); v=vehicle(sc); "
         "trajectory(v,[0 0;10 0],10); rec=record(sc); "
         "s=rec(end).SimulationTime"])
    add("visionDetectionGenerator", vision_ctor,
        "visionDetectionGenerator مولد تشخیص بینایی "
        "است؛ حسگر با فراخوانی sensor(poses,time) "
        "تشخیص‌های ایده‌آل اهداف درون میدان دید و برد "
        "را می‌دهد.",
        cat, (-1, 1),
        ["vis=visionDetectionGenerator('SensorIndex',1,"
         "'SensorLocation',[4 0],'Height',1.1); "
         "s=vis.SensorIndex"])
    add("drivingRadarDataGenerator", radar_ctor,
        "drivingRadarDataGenerator مولد دادهٔ رادار "
        "رانندگی است؛ حسگر با فراخوانی "
        "sensor(poses,time) تشخیص‌های ایده‌آل اهداف "
        "درون میدان دید و RangeLimits را می‌دهد.",
        cat, (-1, 1),
        ["rad=drivingRadarDataGenerator("
         "'SensorIndex',2); s=rad.UpdateRate"])
    add("ultrasonicDetectionGenerator", ultrasonic_ctor,
        "ultrasonicDetectionGenerator مولد تشخیص "
        "فراصوت است؛ حسگر با فراخوانی sensor(poses,"
        "time) فاصلهٔ نزدیک‌ترین هدف درون میدان دید و "
        "DetectionRange را می‌دهد.",
        cat, (-1, 1),
        ["ult=ultrasonicDetectionGenerator("
         "'SensorIndex',3,'MountingLocation',"
         "[0.5 1 0.2]); s=ult.SensorIndex"])
    add("addSensors", add_sensors,
        "addSensors(scenario,sensors,hostVehicleID) "
        "حسگرها را به خودروی میزبان در سناریو می‌افزاید؛ "
        "پس از آن targetPoses(scenario,sensorIndex) "
        "ژست‌های درون میدان دید همان حسگر را می‌دهد.",
        cat, (3, 0),
        ["sc=drivingScenario(); ego=vehicle(sc); "
         "vis=visionDetectionGenerator(); "
         "addSensors(sc,{vis},ego.ActorID); "
         "tp=targetPoses(sc,1); s=numel(tp)"])
    add("chasePlot", chase_plot,
        "chasePlot(actor) نمای تعقیبی از دید بازیگر را "
        "می‌کشد: مرزهای جاده و خود بازیگر در چارچوب "
        "خودرو.",
        cat, (-1, 0),
        ["sc=drivingScenario(); road(sc,[0 0;50 0]); "
         "v=vehicle(sc); chasePlot(v); s=1"])
    add("roadNetwork", road_network,
        "roadNetwork(scenario,'OpenDRIVE',filename) یا "
        "'OpenStreetMap' شبکهٔ جاده را از فایل "
        ".xodr/.osm می‌خواند و جاده‌ها را به سناریو "
        "می‌افزاید؛ HEREHDLiveMap و ZenrinJapanMap "
        "خدمت وب‌اند و ساخته نشده‌اند.",
        cat, (-1, 1),
        ["f=[tempname '.xodr']; sc=drivingScenario(); "
         "road(sc,[0 0;40 0]); export(sc,'OpenDRIVE',f); "
         "sc2=drivingScenario(); "
         "n=roadNetwork(sc2,'OpenDRIVE',f); delete(f); "
         "s=n"])
    add("export", export565,
        "export(scenario,'OpenDRIVE',filename) یا "
        "'OpenSCENARIO' سناریو را به فایل .xodr یا "
        ".xosc (با فایل جادهٔ همراه) صادر می‌کند.",
        cat, (-1, 1),
        ["f=[tempname '.xodr']; sc=drivingScenario(); "
         "road(sc,[0 0;40 0]); export(sc,'OpenDRIVE',f); "
         "s=exist(f,'file'); delete(f)"])
    add("compositeLaneSpec", composite_lane_spec,
        "compositeLaneSpec(lsArray) مشخصات خط چندبخشی "
        "از آرایهٔ lanespec می‌سازد؛ SegmentRange "
        "سهم هر بخش و Connector رابط‌های میان بخش‌ها "
        "را می‌دهد.",
        cat, (-1, 1),
        ["cl=compositeLaneSpec([lanespec(3) "
         "lanespec(2)]); s=cl.SegmentRange(1)"])
    add("laneSpecConnector", lane_spec_connector,
        "laneSpecConnector رابط میان دو بخش مشخصات خط "
        "است: TaperShape خطی یا پله‌ای، TaperLength "
        "طول مخروط و Position لبهٔ افزودن یا کاستن خط.",
        cat, (-1, 1),
        ["lc=laneSpecConnector('Position','Left',"
         "'TaperLength',30); s=lc.TaperLength"])
    add("parkingLot", parking_lot,
        "parkingLot(scenario,vertices) پارکینگ چندضلعی "
        "به سناریو می‌افزاید؛ با 'ParkingSpace' فضاها "
        "خودکار روی لبه‌ها چیده می‌شوند.",
        cat, (-1, 1),
        ["sc=drivingScenario(); "
         "lot=parkingLot(sc,[0 9;18 9;18 -9;0 -9]); "
         "s=size(lot.Vertices,1)"])
    add("parkingSpace", parking_space,
        "parkingSpace فضای پارک است: Width پیش‌فرض "
        "2.6، Length پیش‌فرض 5.5 و Angle پیش‌فرض 90 "
        "درجه.",
        cat, (-1, 1),
        ["sp=parkingSpace('Width',3.3); s=sp.Width"])
    add("insertParkingSpaces", insert_parking_spaces,
        "insertParkingSpaces(lot,space,...) فضاهای "
        "پارک را با Edge روی لبه یا با Position در "
        "شبکه می‌چیند؛ Rows و Offset گزینه‌های آن‌اند.",
        cat, (-1, 0),
        ["sc=drivingScenario(); "
         "lot=parkingLot(sc,[0 9;26 9;26 -9;0 -9]); "
         "insertParkingSpaces(lot,parkingSpace(),"
         "'Edge',1); s=numel(lot.ParkingSpaces)"])
    add("parkingLaneMarkingVertices",
        parking_lane_marking_vertices,
        "parkingLaneMarkingVertices(actor) رأس‌ها و "
        "وجه‌های خط‌کشی فضاهای پارک را در چارچوب "
        "بازیگر می‌دهد.",
        cat, (1, 2),
        ["sc=drivingScenario(); "
         "lot=parkingLot(sc,[0 9;26 9;26 -9;0 -9]); "
         "insertParkingSpaces(lot,parkingSpace(),"
         "'Edge',1); v=vehicle(sc); "
         "[verts,faces]=parkingLaneMarkingVertices(v); "
         "s=size(faces,1)"])
    add("pathPlannerRRT", path_planner_rrt,
        "pathPlannerRRT(costmap) برنامه‌ریز مسیر RRT* "
        "روی vehicleCostmap است؛ plan(planner,"
        "startPose,goalPose) مسیر با ژست‌های درجه‌ای "
        "می‌دهد.",
        cat, (-1, 1),
        ["m=vehicleCostmap(20,20); "
         "pl=pathPlannerRRT(m); s=pl.GoalBias"])
    add("checkPathValidity", check_path_validity,
        "checkPathValidity(path,costmap) درستی مسیر "
        "برنامه‌ریزی‌شده را برابر سلول‌های اشغال‌شده و "
        "برخوردگیر نقشه می‌سنجد.",
        cat, (2, 1),
        ["m=vehicleCostmap(20,20); "
         "pl=pathPlannerRRT(m); "
         "p=plan(pl,[2 2 0],[18 18 90]); "
         "s=checkPathValidity(p,m)"])

    override("drivingScenario",
             wrap_ctor("drivingScenario"),
             "شیء سناریو اکنون دستهٔ واقعی است؛ انتساب "
             "ویژگی و تازگی snapshotها بسته شد.")
    override("vehicle", wrap_ctor("vehicle"),
             "انتساب Position و دیگر ویژگی‌ها بازیگر را "
             "واقعاً جابه‌جا می‌کند و PlotColor و Mesh و "
             "RCS مستند افزوده شد.")
    override("actor", wrap_ctor("actor"),
             "انتساب ویژگی بازیگر را واقعاً جابه‌جا "
             "می‌کند و PlotColor مستند افزوده شد.")
    override("barrier", barrier565,
             "SegmentLength و SegmentGap و "
             "RoadEdgeOffset و PlotColor و ClassID "
             "مستند افزوده شد.")
    override("road", road565,
             "Lanes از compositeLaneSpec نیز پذیرفته "
             "می‌شود.")
    override("lanespec", wrap_ctor("lanespec"),
             "دستهٔ واقعی با انتساب خواندنی.")
    override("laneMarking", wrap_ctor("laneMarking"),
             "class نشانه SolidMarking و DashedMarking "
             "و CompoundMarking مستند را می‌دهد.")
    override("vehicleDimensions",
             wrap_ctor("vehicleDimensions"),
             "ناوردایی Length برابر Wheelbase و دو "
             "برآمدگی در انتساب نگه داشته می‌شود.")
    override("inflationCollisionChecker",
             wrap_ctor("inflationCollisionChecker"),
             "InflationRadius و NumCircles قابل انتساب "
             "شد.")
    override("trajectory", trajectory565(False),
             "Course و Yaw با NaN و Jerk و "
             "ReferenceSteerPosition پذیرفته می‌شود.")
    override("smoothTrajectory",
             trajectory565(True),
             "TimeOfArrival و Course و MotionDirection "
             "و Jerk مستند افزوده شد؛ نیم‌رخ jerk واقعی "
             "هنوز بسته نیست.")
    override("roadBoundaries", road_boundaries565,
             "banking در هندسهٔ مرز اعمال و مشخصات "
             "چندبخشی با مخروط خوانده می‌شود.")
    override("laneBoundaries", lane_boundaries565,
             "XDistance و AllBoundaries مستند و "
             "banking و مخروط چندبخشی افزوده شد.")
    override("laneMarkingVertices",
             lane_marking_vertices565,
             "banking و مشخصات چندبخشی در رأس‌های "
             "خط‌کشی اعمال می‌شود.")
    override("currentLane", current_lane565,
             "با مشخصات چندبخشی و مخروط سازگار شد.")
    override("actorPoses", actor_poses565,
             "snapshot سناریو پس از خواندن ژست‌ها تازه "
             "می‌ماند.")
    override("actorProfiles", sync_wrap("actorProfiles"),
             "snapshotها تازه می‌مانند.")
    override("targetPoses", target_poses565,
             "صورت targetPoses(scenario,sensorIndex) "
             "مستند افزوده شد.")
    override("targetOutlines",
             sync_wrap("targetOutlines"),
             "snapshotها تازه می‌مانند.")
    override("vehicleCostmap", vehicle_costmap565,
             "صورت‌های mapWidth و mapLength و "
             "occupancyMap مستند، هزینهٔ پیش‌فرض 0.425 "
             "و MapSize و MapExtent مستند افزوده شد.")
    override("getCosts", get_costs565,
             "getCosts(costmap) ماتریس کامل هزینه را "
             "می‌دهد؛ صورت grid مستند نیست و رد "
             "می‌شود.")
    override("setCosts", set_costs565,
             "صورت grid مستند نیست و رد می‌شود.")
    override("checkFree", check565("checkFree"),
             "snapshot نقشه تازه می‌ماند.")
    override("checkOccupied", check565("checkOccupied"),
             "snapshot نقشه تازه می‌ماند.")
    override("plan", plan565,
             "plan روی pathPlannerRRT مسیر RRT* "
             "می‌دهد؛ برنامه‌ریزهای Navigation "
             "دست‌نخورده‌اند.")
    override("interpolate", interpolate565,
             "interpolate روی مسیر برنامه‌ریزی‌شده "
             "ژست در فاصله‌های داده‌شده می‌دهد.")
    override("state", state565,
             "state(actor) حالت زمینی بازیگر را "
             "می‌دهد؛ صورت‌های پهپاد دست‌نخورده‌اند.")
    override("restart", restart565,
             "restart سناریوی رانندگی را به زمان صفر "
             "برمی‌گرداند.")
    override("class", class565,
             "class اشیای Automated Driving نام کلاس "
             "مستند را می‌دهد.")
    override("isa", isa565,
             "isa کلاس مستند و handle را می‌شناسد.")
    override("isobject", isobject565,
             "اشیای Automated Driving شیء شمرده "
             "می‌شوند.")
    override("fieldnames", fieldnames565,
             "ویژگی‌های عمومی مستند، بی میدان‌های "
             "درونی.")
    override("properties", properties565,
             "ویژگی‌های عمومی مستند.")
    override("methods", methods565,
             "روش‌های مستند هر کلاس.")
    override("disp", disp565,
             "نمایش ویژگی‌های عمومی شیء.")
    override("copy", copy565,
             "رونوشت عمیق شیء Automated Driving.")
    override("get", get565,
             "خواندن ویژگی‌های عمومی شیء.")
    override("set", set565,
             "نوشتن ویژگی از راه همان اعتبارسنجی "
             "انتساب.")
    override("plot", plot565,
             "plot(scenario) مرزهای جاده و بازیگران را "
             "می‌کشد.")

    _mr._HANDLE_STRUCT_ASSIGN_HOOK = assign_hook
    _mr._STRUCT_CALL_HOOK = struct_call_hook
    return S
