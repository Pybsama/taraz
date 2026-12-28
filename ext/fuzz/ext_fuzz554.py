"""گام ۵۵۴ — هستهٔ UAV Toolbox (لاین ۲).

خانواده در تراز غایب بود: uavScenario و uavPlatform و
uavSensor و uavWaypointFollower و multirotor و fixedwing
هیچ‌یک builtin نبودند (۴٬۲۷۹ نام در آغاز لاین؛ gpsSensor و
insSensor از گام ۵۵۰ و derivative و read و move از پیش
builtin بودند و دست نخوردند). قراردادها از صفحه‌های رسمی
MathWorks خوانده شد: uavScenario با UpdateRate و StopTime و
ReferenceLocation و CurrentTime و حلقهٔ setup و advance و
addMesh(scene,type,geometry,color) با گونه‌های polygon و
cylinder و surface و terrain و buildings و custom؛
uavPlatform(name,scene) با StartTime و InitialPosition و
InitialOrientation کواترنیون [w x y z] و InitialVelocity و
InitialAcceleration و InitialAngularVelocity و
ReferenceFrame و حسگرهای gpsSensor و insSensor و
uavLidarPointCloudGenerator و بادهای uavWindSteady و
uavWindGust و uavWindTurbulence با addWind و windVelocity؛
uavSensor(name,platform,model) با MountingLocation و
MountingAngles به صورت [z y x] درجه و UpdateRate از مدل؛
uavWaypointFollower با UAVType از fixed-wing یا multirotor
و StartFrom از first یا closest و Waypoints ماتریس n-by-3
NED و YawAngles در (-pi,pi] و TransitionRadius مثبت و
MinLookaheadDistance مثبت و InterpolateYaw و خروجی
[lookaheadPoint,desiredCourse,desiredYaw,lookaheadDistFlag,
crossTrackError,status,waypointIndex] با course و yaw در
(-pi,pi] و برابری‌شان برای fixed-wing؛ multirotor با
Configuration پیش‌فرض PDRoll و PDPitch برابر [3402.97
116.67] و PYawRate برابر 1950 و PThrust برابر 3900 و Mass
برابر 0.1 و Type برابر MultirotorGuidance و حالت سیزده‌عضوی
با roll در ردیف نهم و فرمان Roll و Thrust؛ fixedwing با
PDRoll همان و PHeight برابر 3.9 و PFlightPathAngle برابر
39 و PAirspeed برابر 0.39 و FlightPathAngleLimits برابر
[-pi/2 pi/2] و Type برابر FixedWingGuidance و حالت
هشت‌عضوی با airspeed در عضو چهارم و roll در ردیف هفتم و
فرمان RollAngle و AirSpeed؛ state و control و environment
سازندهٔ حالت و فرمان و محیط مدل راهنمایی‌اند و derivative
مستند آن‌ها از پیش builtin گام ۴۸۲ است و دیسپچ UAV ندارد،
پس مشتق با نام داخلی step554 انجام می‌شود؛
uavLidarPointCloudGenerator با UpdateRate و MaxRange و
RangeAccuracy و AzimuthResolution و ElevationResolution و
AzimuthLimits و ElevationLimits و HasNoise و
HasOrganizedOutput؛ uavWindSteady با Velocity و
uavWindGust با GustAmplitude و StartTime. شیءها ساختار
خانه‌اند با میدان کلاس درونی UAVClass554. ثبت با glob
خودکار ext_*.py است و mr.py دست نخورده و هیچ نام موجودی
override نمی‌شود. شاهد فازینگ در test_fuzz554.py و گزارش
fuzz554-fa.md است.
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
    cat = "هواپیمای بی‌سرنشین"
    CLS = "UAVClass554"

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

    def vec(name, v, what, n=None):
        a = arr_of(name, v, what).ravel()
        if n is not None and a.size != n:
            err(name, f"{what} بردار {n} عضوی باشد")
        if np.any(~np.isfinite(a)):
            err(name, f"{what} متناهی باشد")
        return a

    def scalar_of(name, v, what, positive=False,
                  nonnegative=False):
        a = arr_of(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر باشد")
        x = float(a.ravel()[0])
        if positive and not x > 0:
            err(name, f"{what} مثبت باشد")
        if nonnegative and not x >= 0:
            err(name, f"{what} نامنفی باشد")
        return x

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

    def bool_of(name, v, what):
        t = text_of(v)
        if t is not None:
            s = t.strip().lower()
            if s in ("true", "on"):
                return True
            if s in ("false", "off"):
                return False
            err(name, f"{what} منطقی باشد")
        x = scalar_of(name, v, what)
        if x not in (0.0, 1.0):
            err(name, f"{what} منطقی اسکالر باشد")
        return bool(x)

    def prop_scalar(name, f, key, default):
        v = f.get(key, default)
        if isinstance(v, (int, float, np.floating)):
            return float(v)
        return scalar_of(name, v, key)

    def prop_vec(name, f, key, default, n=3):
        v = f.get(key, default)
        if isinstance(v, np.ndarray) and v.size == n:
            return v.astype(float).ravel()
        return vec(name, v, key, n)

    def prop_text(name, f, key, default, allowed=None):
        v = f.get(key, default)
        if isinstance(v, str) and allowed is None:
            return v
        return text_arg(name, v, key, allowed)

    def opts_of(name, a, keys):
        return name_value(name, list(a), keys) if a else {}

    def wrap_pi(x):
        y = (x + math.pi) % (2 * math.pi) - math.pi
        return math.pi if y == -math.pi else y

    # ---------- rotation helpers ----------
    def quat_to_rot(q):
        q = np.asarray(q, dtype=float).ravel()
        n = np.linalg.norm(q)
        if n == 0:
            return np.eye(3)
        w, x, y, z = q / n
        return np.array([
            [1 - 2 * (y * y + z * z), 2 * (x * y - w * z),
             2 * (x * z + w * y)],
            [2 * (x * y + w * z), 1 - 2 * (x * x + z * z),
             2 * (y * z - w * x)],
            [2 * (x * z - w * y), 2 * (y * z + w * x),
             1 - 2 * (x * x + y * y)]])

    def quat_mul(p, q):
        pw, px, py, pz = p
        qw, qx, qy, qz = q
        return np.array([
            pw * qw - px * qx - py * qy - pz * qz,
            pw * qx + px * qw + py * qz - pz * qy,
            pw * qy - px * qz + py * qw + pz * qx,
            pw * qz + px * qy - py * qx + pz * qw])

    def eul_zyx_rot(yaw, pitch, roll):
        cy, sy = math.cos(yaw), math.sin(yaw)
        cp, sp = math.cos(pitch), math.sin(pitch)
        cr, sr = math.cos(roll), math.sin(roll)
        Rz = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]])
        Ry = np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])
        Rx = np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])
        return Rz @ Ry @ Rx

    # ---------- uavScenario ----------
    def uav_scenario(it, a):
        name = "uavScenario"
        opts = opts_of(name, a, [
            "UpdateRate", "StopTime", "ReferenceLocation",
            "InitialTime", "HistoryBufferSize",
            "MaxNumFrames"])
        rate = scalar_of(name, opts["UpdateRate"],
                         "UpdateRate", positive=True) \
            if "UpdateRate" in opts else 100.0
        stop = scalar_of(name, opts["StopTime"], "StopTime",
                         nonnegative=True) \
            if "StopTime" in opts else np.inf
        ref = vec(name, opts["ReferenceLocation"],
                  "ReferenceLocation", 3) \
            if "ReferenceLocation" in opts else np.zeros(3)
        if not -90 <= ref[0] <= 90 or not -180 <= ref[1] <= 180:
            err(name, "ReferenceLocation عرض و طول جغرافیایی "
                "معتبر باشد")
        hist = scalar_of(name, opts["HistoryBufferSize"],
                         "HistoryBufferSize", positive=True) \
            if "HistoryBufferSize" in opts else 1000.0
        return struct_of([
            ("UpdateRate", np.array([[rate]])),
            ("StopTime", np.array([[stop]])),
            ("ReferenceLocation", ref.reshape(1, 3)),
            ("HistoryBufferSize", np.array([[hist]])),
            ("CurrentTime", np.array([[0.0]])),
            ("IsRunning", np.array([[False]])),
            ("InertialFrames", CellArray([["ENU", "NED"]])),
            ("Meshes", CellArray([[]])),
            ("Platforms", CellArray([[]])),
            ("MeshData554", []),
            ("PlatformData554", []),
            (CLS, "uavScenario"),
        ])

    def scene_fields(name, v):
        if cls_of(v) != "uavScenario":
            err(name, "scene شیء uavScenario باشد")
        return fields_of(v)

    def setup(it, a):
        name = "setup"
        if len(a) != 1:
            err(name, "setup(scene) می‌خواهد")
        f = scene_fields(name, a[0])
        f["CurrentTime"] = np.array([[0.0]])
        f["IsRunning"] = np.array([[True]])
        for pf in f["PlatformData554"]:
            pf["Pos554"] = pf["InitialPos554"].copy()
            pf["Quat554"] = pf["InitialQuat554"].copy()
            pf["Vel554"] = pf["InitialVel554"].copy()
            pf["Acc554"] = pf["InitialAcc554"].copy()
            pf["AngVel554"] = pf["InitialAngVel554"].copy()
        return np.zeros((0, 0))

    def advance(it, a):
        name = "advance"
        if len(a) != 1:
            err(name, "advance(scene) می‌خواهد")
        f = scene_fields(name, a[0])
        rate = prop_scalar(name, f, "UpdateRate", 100.0)
        if rate <= 0:
            err(name, "UpdateRate مثبت باشد")
        stop = prop_scalar(name, f, "StopTime", np.inf)
        t = prop_scalar(name, f, "CurrentTime", 0.0)
        if t >= stop:
            f["IsRunning"] = np.array([[False]])
            return np.array([[False]])
        dt = 1.0 / rate
        t_new = t + dt
        for pf in f["PlatformData554"]:
            if t_new <= prop_scalar(name, pf, "StartTime", 0.0):
                continue
            acc = pf["Acc554"]
            pf["Pos554"] = pf["Pos554"] + pf["Vel554"] * dt \
                + 0.5 * acc * dt ** 2
            pf["Vel554"] = pf["Vel554"] + acc * dt
            w = pf["AngVel554"]
            ang = np.linalg.norm(w) * dt
            if ang > 0:
                dq = np.concatenate(
                    [[math.cos(ang / 2)],
                     math.sin(ang / 2) * w / np.linalg.norm(w)])
                q = quat_mul(dq, pf["Quat554"])
                pf["Quat554"] = q / np.linalg.norm(q)
        f["CurrentTime"] = np.array([[t_new]])
        f["IsRunning"] = np.array([[t_new < stop]])
        return np.array([[True]])

    # ---------- addMesh ----------
    def cell_items(name, v, what):
        if not isinstance(v, CellArray):
            err(name, f"{what} سلول‌آرایه باشد")
        return [v.data[i][j]
                for i in range(v.shape[0])
                for j in range(v.shape[1])]

    def add_mesh(it, a):
        name = "addMesh"
        if len(a) < 4:
            err(name, "addMesh(scene,type,geometry,color) "
                "می‌خواهد")
        f = scene_fields(name, a[0])
        mtype = text_arg(name, a[1], "type", [
            "polygon", "cylinder", "surface", "terrain",
            "buildings", "custom", "unreal scene"]).lower()
        geom = cell_items(name, a[2], "geometry")
        color = vec(name, a[3], "color", 3)
        if np.any(color < 0) or np.any(color > 1):
            err(name, "color در [0,1] باشد")
        opts = opts_of(name, a[4:], [
            "ReferenceFrame", "UseLatLon", "Verbose"])
        if mtype == "polygon":
            if len(geom) != 2:
                err(name, "geometry چندضلعی {corners,[zmin "
                    "zmax]} باشد")
            corners = arr_of(name, geom[0], "corners")
            if corners.shape[1] != 2 or corners.shape[0] < 3:
                err(name, "corners ماتریس N-by-2 با N>=3 باشد")
            zr = vec(name, geom[1], "zRange", 2)
            if zr[0] > zr[1]:
                err(name, "zmin از zmax بزرگ‌تر نباشد")
            mesh = {"Type": mtype, "Corners": corners,
                    "ZRange": zr, "Color": color}
        elif mtype == "cylinder":
            if len(geom) != 2:
                err(name, "geometry استوانه {[cx cy radius],"
                    "[zmin zmax]} باشد")
            c = vec(name, geom[0], "centerRadius", 3)
            if c[2] <= 0:
                err(name, "radius مثبت باشد")
            zr = vec(name, geom[1], "zRange", 2)
            if zr[0] > zr[1]:
                err(name, "zmin از zmax بزرگ‌تر نباشد")
            mesh = {"Type": mtype, "CenterRadius": c,
                    "ZRange": zr, "Color": color}
        elif mtype == "surface":
            if len(geom) != 3:
                err(name, "geometry سطح {X,Y,Z} باشد")
            mats = [arr_of(name, g, "surface") for g in geom]
            if not (mats[0].shape == mats[1].shape
                    == mats[2].shape):
                err(name, "X و Y و Z هم‌اندازه باشند")
            mesh = {"Type": mtype, "X": mats[0], "Y": mats[1],
                    "Z": mats[2], "Color": color}
        else:
            err(name, f"گونهٔ {mtype} در این لاین ساخته نشده "
                "است (دادهٔ بیرونی می‌خواهد)")
        f["MeshData554"].append(mesh)
        meshes = f["Meshes"]
        items = [meshes.data[0][j]
                 for j in range(meshes.shape[1])] \
            if meshes.shape[1] else []
        items.append(struct_of([
            ("Type", mtype),
            ("Color", color.reshape(1, 3)),
            (CLS, "extendedObjectMesh")]))
        f["Meshes"] = CellArray([items])
        if "Verbose" in opts and bool_of(
                name, opts["Verbose"], "Verbose"):
            return struct_of([("Type", mtype)])
        return np.zeros((0, 0))

    # ---------- uavPlatform / uavSensor ----------
    def uav_platform(it, a):
        name = "uavPlatform"
        if len(a) < 2:
            err(name, "uavPlatform(name,scene) می‌خواهد")
        pname = text_arg(name, a[0], "name")
        sf = scene_fields(name, a[1])
        opts = opts_of(name, a[2:], [
            "StartTime", "InitialPosition",
            "InitialOrientation", "InitialVelocity",
            "InitialAcceleration", "InitialAngularVelocity",
            "ReferenceFrame", "Trajectory"])
        if "Trajectory" in opts:
            err(name, "Trajectory در این لاین ساخته نشده است")
        start = scalar_of(name, opts["StartTime"],
                          "StartTime", nonnegative=True) \
            if "StartTime" in opts else 0.0
        pos = vec(name, opts["InitialPosition"],
                  "InitialPosition", 3) \
            if "InitialPosition" in opts else np.zeros(3)
        quat = vec(name, opts["InitialOrientation"],
                   "InitialOrientation", 4) \
            if "InitialOrientation" in opts \
            else np.array([1.0, 0, 0, 0])
        if np.linalg.norm(quat) == 0:
            err(name, "InitialOrientation صفر نباشد")
        quat = quat / np.linalg.norm(quat)
        vel = vec(name, opts["InitialVelocity"],
                  "InitialVelocity", 3) \
            if "InitialVelocity" in opts else np.zeros(3)
        acc = vec(name, opts["InitialAcceleration"],
                  "InitialAcceleration", 3) \
            if "InitialAcceleration" in opts else np.zeros(3)
        ang = vec(name, opts["InitialAngularVelocity"],
                  "InitialAngularVelocity", 3) \
            if "InitialAngularVelocity" in opts else np.zeros(3)
        rf = text_arg(name, opts["ReferenceFrame"],
                      "ReferenceFrame", ["ENU", "NED"]) \
            if "ReferenceFrame" in opts else "ENU"
        plat = struct_of([
            ("Name", pname),
            ("ReferenceFrame", rf),
            ("StartTime", np.array([[start]])),
            ("Sensors", CellArray([[]])),
            ("SensorData554", []),
            ("WindData554", []),
            ("Scene554", sf),
            ("InitialPos554", pos.copy()),
            ("InitialQuat554", quat.copy()),
            ("InitialVel554", vel.copy()),
            ("InitialAcc554", acc.copy()),
            ("InitialAngVel554", ang.copy()),
            ("Pos554", pos.copy()),
            ("Quat554", quat.copy()),
            ("Vel554", vel.copy()),
            ("Acc554", acc.copy()),
            ("AngVel554", ang.copy()),
            (CLS, "uavPlatform"),
        ])
        sf["PlatformData554"].append(fields_of(plat))
        plats = sf["Platforms"]
        items = [plats.data[0][j]
                 for j in range(plats.shape[1])] \
            if plats.shape[1] else []
        items.append(plat)
        sf["Platforms"] = CellArray([items])
        return plat

    def platform_fields(name, v):
        if cls_of(v) != "uavPlatform":
            err(name, "platform شیء uavPlatform باشد")
        return fields_of(v)

    def uav_sensor(it, a):
        name = "uavSensor"
        if len(a) < 3:
            err(name, "uavSensor(name,platform,model) "
                "می‌خواهد")
        sname = text_arg(name, a[0], "name")
        pf = platform_fields(name, a[1])
        model = a[2]
        mcls = cls_of(model)
        if mcls not in ("uavLidarPointCloudGenerator",
                        "gpsSensor", "insSensor"):
            err(name, "model حسگر gpsSensor یا insSensor یا "
                "uavLidarPointCloudGenerator باشد")
        opts = opts_of(name, a[3:], [
            "MountingLocation", "MountingAngles",
            "UpdateRate"])
        loc = vec(name, opts["MountingLocation"],
                  "MountingLocation", 3) \
            if "MountingLocation" in opts else np.zeros(3)
        angles = vec(name, opts["MountingAngles"],
                     "MountingAngles", 3) \
            if "MountingAngles" in opts else np.zeros(3)
        mf = fields_of(model)
        default_rate = prop_scalar(
            name, mf, "UpdateRate",
            prop_scalar(name, mf, "SampleRate", 1.0))
        rate = scalar_of(name, opts["UpdateRate"],
                         "UpdateRate", positive=True) \
            if "UpdateRate" in opts else default_rate
        sensor = struct_of([
            ("Name", sname),
            ("SensorModel", model),
            ("MountingLocation", loc.reshape(1, 3)),
            ("MountingAngles", angles.reshape(1, 3)),
            ("UpdateRate", np.array([[rate]])),
            ("Platform554", pf),
            (CLS, "uavSensor"),
        ])
        pf["SensorData554"].append(fields_of(sensor))
        sensors = pf["Sensors"]
        items = [sensors.data[0][j]
                 for j in range(sensors.shape[1])] \
            if sensors.shape[1] else []
        items.append(sensor)
        pf["Sensors"] = CellArray([items])
        return sensor

    # ---------- wind ----------
    def wind_ctor(kind):
        def ctor(it, a):
            if kind == "uavWindSteady":
                opts = opts_of(kind, a, [
                    "Velocity", "StartTime", "StopTime",
                    "ReferenceFrame"])
                vel = vec(kind, opts["Velocity"], "Velocity",
                          3) if "Velocity" in opts \
                    else np.zeros(3)
                pairs = [("Velocity", vel.reshape(1, 3))]
                default_frame = "inertial"
            else:
                opts = opts_of(kind, a, [
                    "GustAmplitude", "StartTime", "StopTime",
                    "ReferenceFrame", "GustLength"])
                amp = vec(kind, opts["GustAmplitude"],
                          "GustAmplitude", 3) \
                    if "GustAmplitude" in opts else np.zeros(3)
                pairs = [("GustAmplitude", amp.reshape(1, 3))]
                default_frame = "body"
            start = scalar_of(kind, opts["StartTime"],
                              "StartTime", nonnegative=True) \
                if "StartTime" in opts else 0.0
            stop = scalar_of(kind, opts["StopTime"],
                             "StopTime", nonnegative=True) \
                if "StopTime" in opts else np.inf
            if stop < start:
                err(kind, "StopTime از StartTime کوچک‌تر نباشد")
            frame = text_arg(kind, opts["ReferenceFrame"],
                             "ReferenceFrame",
                             ["inertial", "body"]) \
                if "ReferenceFrame" in opts else default_frame
            pairs += [
                ("StartTime", np.array([[start]])),
                ("StopTime", np.array([[stop]])),
                ("ReferenceFrame", frame),
                (CLS, kind)]
            return struct_of(pairs)
        return ctor

    def add_wind(it, a):
        name = "addWind"
        if len(a) != 2:
            err(name, "addWind(platform,wind) می‌خواهد")
        pf = platform_fields(name, a[0])
        if cls_of(a[1]) not in ("uavWindSteady",
                                "uavWindGust"):
            err(name, "wind شیء uavWindSteady یا uavWindGust "
                "باشد")
        pf["WindData554"].append(fields_of(a[1]))
        return np.zeros((0, 0))

    def wind_velocity(it, a):
        name = "windVelocity"
        if len(a) != 1:
            err(name, "windVelocity(platform) می‌خواهد")
        pf = platform_fields(name, a[0])
        sf = pf["Scene554"]
        t = prop_scalar(name, sf, "CurrentTime", 0.0)
        R = quat_to_rot(pf["Quat554"])
        total = np.zeros(3)
        for wf in pf["WindData554"]:
            start = prop_scalar(name, wf, "StartTime", 0.0)
            stop = prop_scalar(name, wf, "StopTime", np.inf)
            if not start <= t <= stop:
                continue
            if wf[CLS] == "uavWindSteady":
                v = prop_vec(name, wf, "Velocity", np.zeros(3))
            else:
                amp = prop_vec(name, wf, "GustAmplitude",
                               np.zeros(3))
                if np.isfinite(stop) and stop > start:
                    phase = (t - start) / (stop - start)
                    v = amp * 0.5 * (1 - math.cos(
                        2 * math.pi * phase))
                else:
                    v = amp
            frame = prop_text(name, wf, "ReferenceFrame",
                              "inertial", ["inertial", "body"])
            total = total + (R @ v if frame == "body" else v)
        return total.reshape(1, 3)

    # ---------- uavWaypointFollower ----------
    def waypoint_follower(it, a):
        name = "uavWaypointFollower"
        opts = opts_of(name, a, [
            "UAVType", "StartFrom", "Waypoints", "YawAngles",
            "TransitionRadius", "MinLookaheadDistance",
            "InterpolateYaw"])
        utype = text_arg(name, opts["UAVType"], "UAVType",
                         ["fixed-wing", "multirotor"]) \
            if "UAVType" in opts else "fixed-wing"
        start_from = text_arg(name, opts["StartFrom"],
                              "StartFrom",
                              ["first", "closest"]) \
            if "StartFrom" in opts else "first"
        wps = arr_of(name, opts["Waypoints"], "Waypoints") \
            if "Waypoints" in opts else np.array(
                [[0.0, 0, 0], [10.0, 10, 10]])
        if wps.shape[1] != 3 or wps.shape[0] < 2:
            err(name, "Waypoints ماتریس n-by-3 با n>=2 باشد")
        if np.any(~np.isfinite(wps)):
            err(name, "Waypoints متناهی باشد")
        n = wps.shape[0]
        if "YawAngles" in opts:
            yaw = vec(name, opts["YawAngles"], "YawAngles")
            if yaw.size == 1:
                yaw = np.repeat(yaw, n)
            elif yaw.size != n:
                err(name, "YawAngles اسکالر یا n عضوی باشد")
            if np.any(yaw <= -math.pi) or np.any(
                    yaw > math.pi):
                err(name, "YawAngles در (-pi,pi] باشد")
            yaw_field = yaw.reshape(-1, 1)
        else:
            yaw_field = np.zeros((0, 0))
        if "TransitionRadius" in opts:
            rad = vec(name, opts["TransitionRadius"],
                      "TransitionRadius")
            if rad.size == 1:
                rad = np.repeat(rad, n)
            elif rad.size != n:
                err(name, "TransitionRadius اسکالر یا n "
                    "عضوی باشد")
            if np.any(rad <= 0):
                err(name, "TransitionRadius مثبت باشد")
        else:
            rad = np.repeat(10.0, n)
        min_look = scalar_of(
            name, opts["MinLookaheadDistance"],
            "MinLookaheadDistance", positive=True) \
            if "MinLookaheadDistance" in opts else 1.0
        interp = bool_of(name, opts["InterpolateYaw"],
                         "InterpolateYaw") \
            if "InterpolateYaw" in opts else False
        return struct_of([
            ("UAVType", utype),
            ("StartFrom", start_from),
            ("Waypoints", wps),
            ("YawAngles", yaw_field),
            ("TransitionRadius", rad.reshape(-1, 1)),
            ("MinLookaheadDistance",
             np.array([[min_look]])),
            ("InterpolateYaw", np.array([[interp]])),
            ("Seg554", None),
            (CLS, "uavWaypointFollower"),
        ])

    def step_follower(f, a):
        name = "uavWaypointFollower"
        if len(a) != 2:
            err(name, "step554(wf,currentPose,"
                "lookaheadDistance) می‌خواهد")
        pose = vec(name, a[0], "currentPose", 4)
        if not -math.pi < pose[3] <= math.pi:
            err(name, "chi در (-pi,pi] باشد")
        look = scalar_of(name, a[1], "lookaheadDistance",
                         positive=True)
        wps = arr_of(name, f["Waypoints"], "Waypoints")
        n = wps.shape[0]
        rad = np.asarray(f["TransitionRadius"],
                         dtype=float).ravel()
        if rad.size == 1:
            rad = np.repeat(rad, n)
        pos = pose[:3]
        seg = f.get("Seg554")
        if seg is None:
            start_from = prop_text(name, f, "StartFrom",
                                   "first",
                                   ["first", "closest"])
            if start_from == "closest":
                best, seg = np.inf, 0
                for i in range(n - 1):
                    d = wps[i + 1] - wps[i]
                    L2 = d @ d
                    s = 0.0 if L2 == 0 else float(np.clip(
                        (pos - wps[i]) @ d / L2, 0, 1))
                    dist = np.linalg.norm(
                        pos - (wps[i] + s * d))
                    if dist < best:
                        best, seg = dist, i
            else:
                seg = 0
        # transition: within radius of next waypoint, or
        # past its hyperplane along the segment
        while seg < n - 2:
            nxt = wps[seg + 1]
            d = nxt - wps[seg]
            if np.linalg.norm(pos - nxt) <= rad[seg + 1] \
                    or (pos - nxt) @ d >= 0:
                seg += 1
            else:
                break
        f["Seg554"] = seg
        a_wp, b_wp = wps[seg], wps[seg + 1]
        d = b_wp - a_wp
        seg_len = np.linalg.norm(d)
        if seg_len == 0:
            err(name, "نقاط مسیر پیاپی یکی نباشند")
        unit = d / seg_len
        s_proj = float((pos - a_wp) @ unit)
        closest = a_wp + np.clip(s_proj, 0, seg_len) * unit
        cross = float(np.linalg.norm(pos - closest))
        min_look = prop_scalar(name, f, "MinLookaheadDistance",
                               1.0)
        flag = 1.0 if look < min_look else 0.0
        eff = max(look, min_look)
        # circle (radius eff around pos) meets segment line
        proj_point = a_wp + s_proj * unit
        d2 = float(np.sum((pos - proj_point) ** 2))
        if eff ** 2 > d2:
            s_look = s_proj + math.sqrt(eff ** 2 - d2)
        else:
            s_look = s_proj
        s_look = min(s_look, seg_len) if seg < n - 2 \
            else s_look
        look_point = a_wp + s_look * unit
        course = wrap_pi(math.atan2(look_point[1] - pos[1],
                                    look_point[0] - pos[0]))
        utype = prop_text(name, f, "UAVType", "fixed-wing",
                          ["fixed-wing", "multirotor"])
        yaw_field = np.asarray(f.get("YawAngles",
                                     np.zeros((0, 0))),
                               dtype=float).ravel()
        if utype == "fixed-wing" or yaw_field.size == 0:
            yaw = course
        else:
            interp = bool(np.asarray(
                f.get("InterpolateYaw", False)).ravel()[0]) \
                if not isinstance(f.get("InterpolateYaw"),
                                  bool) else f["InterpolateYaw"]
            if interp:
                frac = float(np.clip(s_proj / seg_len, 0, 1))
                dyaw = wrap_pi(yaw_field[seg + 1]
                               - yaw_field[seg])
                yaw = wrap_pi(yaw_field[seg] + frac * dyaw)
            else:
                yaw = float(yaw_field[seg])
            course_out = course
            status = 1.0 if seg == n - 2 and np.linalg.norm(
                pos - wps[-1]) <= rad[-1] else 0.0
            return [look_point.reshape(1, 3),
                    np.array([[course_out]]),
                    np.array([[yaw]]), np.array([[flag]]),
                    np.array([[cross]]),
                    np.array([[status]]),
                    np.array([[seg + 1.0], [seg + 2.0]])]
        status = 1.0 if seg == n - 2 and np.linalg.norm(
            pos - wps[-1]) <= rad[-1] else 0.0
        return [look_point.reshape(1, 3),
                np.array([[course]]), np.array([[yaw]]),
                np.array([[flag]]), np.array([[cross]]),
                np.array([[status]]),
                np.array([[seg + 1.0], [seg + 2.0]])]

    # ---------- guidance models ----------
    def guidance_ctor(kind):
        def ctor(it, a):
            rest = list(a)
            dtype = "double"
            if rest and text_of(rest[0]) is not None:
                dtype = text_arg(kind, rest[0], "DataType",
                                 ["double", "single"])
                rest = rest[1:]
            opts = opts_of(kind, rest, ["Name", "Configuration"])
            mname = text_arg(kind, opts["Name"], "Name") \
                if "Name" in opts else ""
            if kind == "multirotor":
                config = struct_of([
                    ("PDRoll", np.array([[3402.97, 116.67]])),
                    ("PDPitch", np.array([[3402.97, 116.67]])),
                    ("PYawRate", np.array([[1950.0]])),
                    ("PThrust", np.array([[3900.0]])),
                    ("Mass", np.array([[0.1]]))])
                mtype = "MultirotorGuidance"
            else:
                config = struct_of([
                    ("PDRoll", np.array([[3402.97, 116.67]])),
                    ("PHeight", np.array([[3.9]])),
                    ("PFlightPathAngle", np.array([[39.0]])),
                    ("PAirspeed", np.array([[0.39]])),
                    ("FlightPathAngleLimits",
                     np.array([[-math.pi / 2, math.pi / 2]]))])
                mtype = "FixedWingGuidance"
            if "Configuration" in opts:
                cf = fields_of(opts["Configuration"])
                if cf is None:
                    err(kind, "Configuration ساختار باشد")
                base = fields_of(config)
                for k, v in cf.items():
                    if k not in base:
                        err(kind, f"میدان Configuration ناشناخته:"
                            f" {k}")
                    base[k] = v
            return struct_of([
                ("Name", mname),
                ("Configuration", config),
                ("Type", mtype),
                ("DataType", dtype),
                (CLS, kind)])
        return ctor

    def guidance_fields(name, v):
        if cls_of(v) not in ("multirotor", "fixedwing"):
            err(name, "model شیء multirotor یا fixedwing باشد")
        return fields_of(v)

    def state_fn(it, a):
        name = "state"
        if len(a) != 1:
            err(name, "state(model) می‌خواهد")
        f = guidance_fields(name, a[0])
        n = 13 if f[CLS] == "multirotor" else 8
        return np.zeros((n, 1))

    def control_fn(it, a):
        name = "control"
        if len(a) != 1:
            err(name, "control(model) می‌خواهد")
        f = guidance_fields(name, a[0])
        if f[CLS] == "multirotor":
            pairs = [("Roll", np.zeros((1, 1))),
                     ("Pitch", np.zeros((1, 1))),
                     ("YawRate", np.zeros((1, 1))),
                     ("Thrust", np.zeros((1, 1)))]
        else:
            pairs = [("AirSpeed", np.zeros((1, 1))),
                     ("Height", np.zeros((1, 1))),
                     ("RollAngle", np.zeros((1, 1)))]
        return struct_of(pairs)

    def environment_fn(it, a):
        name = "environment"
        if len(a) != 1:
            err(name, "environment(model) می‌خواهد")
        guidance_fields(name, a[0])
        return struct_of([
            ("WindNorth", np.zeros((1, 1))),
            ("WindEast", np.zeros((1, 1))),
            ("WindDown", np.zeros((1, 1))),
            ("Gravity", np.array([[9.8]]))])

    def config_of(f):
        return fields_of(f["Configuration"])

    def derivative_guidance(f, a):
        name = "step554"
        if len(a) != 3:
            err(name, "step554(model,state,control,environment)"
                " می‌خواهد")
        cf = config_of(f)
        u = fields_of(a[1])
        e = fields_of(a[2])
        if u is None or e is None:
            err(name, "control و environment ساختار باشند")
        g = prop_scalar(name, e, "Gravity", 9.8)
        wind = np.array([
            prop_scalar(name, e, "WindNorth", 0.0),
            prop_scalar(name, e, "WindEast", 0.0),
            prop_scalar(name, e, "WindDown", 0.0)])
        if f[CLS] == "multirotor":
            s = vec(name, a[0], "state", 13)
            mass = prop_scalar(name, cf, "Mass", 0.1)
            if mass <= 0:
                err(name, "Mass مثبت باشد")
            pd_roll = prop_vec(name, cf, "PDRoll",
                               [3402.97, 116.67], 2)
            pd_pitch = prop_vec(name, cf, "PDPitch",
                                [3402.97, 116.67], 2)
            p_yaw = prop_scalar(name, cf, "PYawRate", 1950.0)
            p_thrust = prop_scalar(name, cf, "PThrust", 3900.0)
            vel = s[3:6]
            yaw, pitch, roll = s[6], s[7], s[8]
            p, q, r = s[9], s[10], s[11]
            thrust = s[12]
            R = eul_zyx_rot(yaw, pitch, roll)
            accel = np.array([0.0, 0, g]) \
                - (thrust / mass) * R[:, 2]
            if abs(math.cos(pitch)) < 1e-12:
                err(name, "pitch نزدیک pi/2 تکین است")
            roll_dot = p + (q * math.sin(roll)
                            + r * math.cos(roll)) \
                * math.tan(pitch)
            pitch_dot = q * math.cos(roll) \
                - r * math.sin(roll)
            yaw_dot = (q * math.sin(roll)
                       + r * math.cos(roll)) / math.cos(pitch)
            roll_cmd = prop_scalar(name, u, "Roll", 0.0)
            pitch_cmd = prop_scalar(name, u, "Pitch", 0.0)
            yaw_rate_cmd = prop_scalar(name, u, "YawRate", 0.0)
            thrust_cmd = prop_scalar(name, u, "Thrust", 0.0)
            sdot = np.concatenate([
                vel, accel,
                [yaw_dot, pitch_dot, roll_dot],
                [pd_roll[0] * (roll_cmd - roll)
                 - pd_roll[1] * p,
                 pd_pitch[0] * (pitch_cmd - pitch)
                 - pd_pitch[1] * q,
                 p_yaw * (yaw_rate_cmd - r)],
                [p_thrust * (thrust_cmd - thrust)]])
            return sdot.reshape(-1, 1)
        s = vec(name, a[0], "state", 8)
        pd_roll = prop_vec(name, cf, "PDRoll",
                           [3402.97, 116.67], 2)
        p_height = prop_scalar(name, cf, "PHeight", 3.9)
        p_fpa = prop_scalar(name, cf, "PFlightPathAngle", 39.0)
        p_air = prop_scalar(name, cf, "PAirspeed", 0.39)
        lim = prop_vec(name, cf, "FlightPathAngleLimits",
                       [-math.pi / 2, math.pi / 2], 2)
        height, va, chi, gamma, phi, phi_dot = \
            s[2], s[3], s[4], s[5], s[6], s[7]
        if va <= 0:
            err(name, "AirSpeed حالت مثبت باشد")
        air_cmd = prop_scalar(name, u, "AirSpeed", 0.0)
        height_cmd = prop_scalar(name, u, "Height", 0.0)
        roll_cmd = prop_scalar(name, u, "RollAngle", 0.0)
        gamma_cmd = math.atan2(p_height * (height_cmd - height),
                               va)
        gamma_cmd = float(np.clip(gamma_cmd, lim[0], lim[1]))
        xdot = va * math.cos(gamma) * math.cos(chi) + wind[0]
        ydot = va * math.cos(gamma) * math.sin(chi) + wind[1]
        hdot = va * math.sin(gamma) - wind[2]
        vadot = p_air * (air_cmd - va)
        chidot = g / va * math.tan(phi)
        gammadot = p_fpa * (gamma_cmd - gamma)
        phiddot = pd_roll[0] * (roll_cmd - phi) \
            - pd_roll[1] * phi_dot
        return np.array([[xdot], [ydot], [hdot], [vadot],
                         [chidot], [gammadot], [phi_dot],
                         [phiddot]])

    # ---------- lidar ----------
    def lidar_ctor(it, a):
        name = "uavLidarPointCloudGenerator"
        opts = opts_of(name, a, [
            "UpdateRate", "MaxRange", "RangeAccuracy",
            "AzimuthResolution", "ElevationResolution",
            "AzimuthLimits", "ElevationLimits", "HasNoise",
            "HasOrganizedOutput"])
        vals = {}
        for key, default in (("UpdateRate", 10.0),
                             ("MaxRange", 120.0),
                             ("RangeAccuracy", 0.002),
                             ("AzimuthResolution", 0.16),
                             ("ElevationResolution", 1.25)):
            vals[key] = scalar_of(name, opts[key], key,
                                  positive=True) \
                if key in opts else default
        limits = {}
        for key, default in (("AzimuthLimits", [-180.0, 180]),
                             ("ElevationLimits", [-20.0, 20])):
            v = vec(name, opts[key], key, 2) \
                if key in opts else np.array(default)
            if v[0] > v[1]:
                err(name, f"{key} صعودی باشد")
            limits[key] = v
        has_noise = bool_of(name, opts["HasNoise"], "HasNoise") \
            if "HasNoise" in opts else True
        organized = bool_of(name, opts["HasOrganizedOutput"],
                            "HasOrganizedOutput") \
            if "HasOrganizedOutput" in opts else False
        return struct_of([
            ("UpdateRate", np.array([[vals["UpdateRate"]]])),
            ("MaxRange", np.array([[vals["MaxRange"]]])),
            ("RangeAccuracy",
             np.array([[vals["RangeAccuracy"]]])),
            ("AzimuthResolution",
             np.array([[vals["AzimuthResolution"]]])),
            ("ElevationResolution",
             np.array([[vals["ElevationResolution"]]])),
            ("AzimuthLimits",
             limits["AzimuthLimits"].reshape(1, 2)),
            ("ElevationLimits",
             limits["ElevationLimits"].reshape(1, 2)),
            ("HasNoise", np.array([[has_noise]])),
            ("HasOrganizedOutput", np.array([[organized]])),
            (CLS, name)])

    def ray_mesh(origin, direction, mesh):
        """Nearest positive ray parameter or None.  Mesh xy
        is ENU, z up; polygon/cylinder are z-extrusions."""
        best = None

        def consider(t):
            nonlocal best
            if t is not None and t > 1e-9 and (
                    best is None or t < best):
                best = t

        if mesh["Type"] == "polygon":
            corners = mesh["Corners"]
            z0, z1 = mesh["ZRange"]
            o2, d2 = origin[:2], direction[:2]
            # side walls: ray vs each edge segment in xy
            for i in range(len(corners)):
                p1 = corners[i]
                p2 = corners[(i + 1) % len(corners)]
                edge = p2 - p1
                M = np.column_stack([d2, -edge])
                if abs(np.linalg.det(M)) < 1e-14:
                    continue
                t, u = np.linalg.solve(M, p1 - o2)
                if 0 <= u <= 1:
                    z = origin[2] + t * direction[2]
                    if z0 <= z <= z1:
                        consider(t)
            # top/bottom caps: xy inside polygon (even-odd)
            if abs(direction[2]) > 1e-14:
                for zc in (z0, z1):
                    t = (zc - origin[2]) / direction[2]
                    if t <= 1e-9:
                        continue
                    px, py = o2 + t * d2
                    inside = False
                    for i in range(len(corners)):
                        x1, y1 = corners[i]
                        x2, y2 = corners[(i + 1)
                                         % len(corners)]
                        if (y1 > py) != (y2 > py):
                            xin = x1 + (py - y1) * (x2 - x1) \
                                / (y2 - y1)
                            if px < xin:
                                inside = not inside
                    if inside:
                        consider(t)
        elif mesh["Type"] == "cylinder":
            cx, cy, radius = mesh["CenterRadius"]
            z0, z1 = mesh["ZRange"]
            o2 = origin[:2] - np.array([cx, cy])
            d2 = direction[:2]
            A = d2 @ d2
            if A > 1e-14:
                B = 2 * o2 @ d2
                C = o2 @ o2 - radius ** 2
                disc = B * B - 4 * A * C
                if disc >= 0:
                    for t in ((-B - math.sqrt(disc)) / (2 * A),
                              (-B + math.sqrt(disc)) / (2 * A)):
                        z = origin[2] + t * direction[2]
                        if z0 <= z <= z1:
                            consider(t)
            if abs(direction[2]) > 1e-14:
                for zc in (z0, z1):
                    t = (zc - origin[2]) / direction[2]
                    if t > 1e-9:
                        p = origin + t * direction
                        if (p[0] - cx) ** 2 + (p[1] - cy) ** 2 \
                                <= radius ** 2:
                            consider(t)
        return best

    def step_lidar_sensor(f):
        name = "uavLidarPointCloudGenerator"
        pf = f["Platform554"]
        sf = pf["Scene554"]
        model = fields_of(f["SensorModel"])
        if cls_of(f["SensorModel"]) != name:
            err(name, "step554 فقط برای حسگر لیدار این لاین "
                "است")
        az_res = prop_scalar(name, model, "AzimuthResolution",
                             0.16)
        el_res = prop_scalar(name, model,
                             "ElevationResolution", 1.25)
        az_lim = prop_vec(name, model, "AzimuthLimits",
                          [-180, 180], 2)
        el_lim = prop_vec(name, model, "ElevationLimits",
                          [-20, 20], 2)
        max_range = prop_scalar(name, model, "MaxRange", 120.0)
        # sensor frame: mounting angles [z y x] degrees
        ma = np.radians(prop_vec(name, f, "MountingAngles",
                                 np.zeros(3)))
        R_mount = eul_zyx_rot(ma[0], ma[1], ma[2])
        R_plat = quat_to_rot(pf["Quat554"])
        origin = pf["Pos554"] + R_plat @ prop_vec(
            name, f, "MountingLocation", np.zeros(3))
        R_sensor = R_plat @ R_mount
        azimuths = np.arange(az_lim[0], az_lim[1] + 1e-9,
                             az_res)
        elevations = np.arange(el_lim[0], el_lim[1] + 1e-9,
                               el_res)
        points = []
        for el in elevations:
            for az in azimuths:
                azr, elr = math.radians(az), math.radians(el)
                d_sensor = np.array([
                    math.cos(elr) * math.cos(azr),
                    math.cos(elr) * math.sin(azr),
                    math.sin(elr)])
                d_world = R_sensor @ d_sensor
                best = None
                for mesh in sf["MeshData554"]:
                    t = ray_mesh(origin, d_world, mesh)
                    if t is not None and (best is None
                                          or t < best):
                        best = t
                if best is not None and best <= max_range:
                    points.append(best * d_sensor)
        t_now = prop_scalar(name, sf, "CurrentTime", 0.0)
        pts = np.array(points) if points else np.zeros((0, 3))
        return [np.array([[True]]), np.array([[t_now]]), pts]

    # ---------- step554 dispatch ----------
    def step554(it, a):
        name = "step554"
        if not a:
            err(name, "step554(obj,...) می‌خواهد")
        cls = cls_of(a[0])
        f = fields_of(a[0])
        if cls == "uavWaypointFollower":
            return multi_out(it, step_follower(f, a[1:]))
        if cls in ("multirotor", "fixedwing"):
            return derivative_guidance(f, a[1:])
        if cls == "uavSensor":
            if len(a) != 1:
                err(name, "step554(sensor) می‌خواهد")
            return multi_out(it, step_lidar_sensor(f))
        if cls == "uavPlatform":
            if len(a) != 1:
                err(name, "step554(platform) می‌خواهد")
            motion = np.concatenate([
                f["Pos554"], f["Quat554"], f["Vel554"],
                f["Acc554"], f["AngVel554"]]).reshape(1, 16)
            return multi_out(it, [motion])
        err(name, "شیء UAV گام ۵۵۴ باشد")

    # ---------- registration ----------
    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("uavScenario", uav_scenario,
        "scene = uavScenario('UpdateRate',rate,'StopTime',t)\n"
        "صحنهٔ UAV؛ ReferenceLocation پیش‌فرض [0 0 0] و "
        "CurrentTime صفر. حلقه با setup و advance.\n"
        "مثال: scene = uavScenario('UpdateRate',10,"
        "'StopTime',1); setup(scene); advance(scene); "
        "s = scene.CurrentTime")
    reg("uavPlatform", uav_platform,
        "platform = uavPlatform(name,scene)\n"
        "سکوی UAV در صحنه؛ InitialPosition و "
        "InitialOrientation کواترنیون [w x y z] و "
        "ReferenceFrame از ENU یا NED.\n"
        "مثال: scene = uavScenario(); "
        "plat = uavPlatform('UAV',scene,"
        "'InitialPosition',[0 0 -5]); s = plat.Name")
    reg("uavSensor", uav_sensor,
        "sensor = uavSensor(name,platform,model)\n"
        "حسگر نصب‌شده بر سکو؛ MountingLocation و "
        "MountingAngles به صورت [z y x] درجه.\n"
        "مثال: scene = uavScenario(); "
        "plat = uavPlatform('UAV',scene); "
        "lidar = uavSensor('Lidar',plat,"
        "uavLidarPointCloudGenerator()); s = lidar.Name")
    reg("uavWaypointFollower", waypoint_follower,
        "wf = uavWaypointFollower('Waypoints',wps)\n"
        "دنبال‌کنندهٔ نقاط مسیر NED؛ اجرا با [lookaheadPoint,"
        "desiredCourse,desiredYaw,flag,crossTrackError,"
        "status,waypointIndex] = step554(wf,pose,lookahead).\n"
        "مثال: wf = uavWaypointFollower('UAVType',"
        "'multirotor','Waypoints',[0 0 -5; 0 20 -5]); "
        "[p,c,y] = step554(wf,[0 0 -5 0],6); s = p(2)")
    reg("multirotor", guidance_ctor("multirotor"),
        "model = multirotor\n"
        "مدل راهنمایی چندپروانه؛ Mass پیش‌فرض 0.1 و حالت "
        "سیزده‌عضوی NED. مشتق با step554(model,s,u,e).\n"
        "مثال: model = multirotor(); s0 = state(model); "
        "u = control(model); e = environment(model); "
        "sd = step554(model,s0,u,e); s = sd(6)")
    reg("fixedwing", guidance_ctor("fixedwing"),
        "model = fixedwing\n"
        "مدل راهنمایی بال‌ثابت؛ PHeight پیش‌فرض 3.9 و حالت "
        "هشت‌عضوی NED. مشتق با step554(model,s,u,e).\n"
        "مثال: model = fixedwing(); s0 = state(model); "
        "s0(4) = 5; u = control(model); u.AirSpeed = 5; "
        "e = environment(model); "
        "sd = step554(model,s0,u,e); s = sd(1)")
    reg("state", state_fn,
        "s = state(model)\n"
        "حالت آغازین مدل راهنمایی UAV؛ چندپروانه 13 و "
        "بال‌ثابت 8 عضو.\n"
        "مثال: s0 = state(multirotor()); s = numel(s0)")
    reg("control", control_fn,
        "u = control(model)\n"
        "فرمان مدل راهنمایی UAV؛ چندپروانه Roll و Pitch و "
        "YawRate و Thrust، بال‌ثابت AirSpeed و Height و "
        "RollAngle.\n"
        "مثال: u = control(multirotor()); u.Roll = pi/12; "
        "s = u.Roll")
    reg("environment", environment_fn,
        "e = environment(model)\n"
        "محیط مدل راهنمایی UAV؛ WindNorth و WindEast و "
        "WindDown و Gravity.\n"
        "مثال: e = environment(fixedwing()); s = e.Gravity")
    reg("uavLidarPointCloudGenerator", lidar_ctor,
        "lidar = uavLidarPointCloudGenerator()\n"
        "مدل لیدار UAV؛ MaxRange و AzimuthLimits و "
        "ElevationLimits و وضوح‌های زاویه‌ای درجه.\n"
        "مثال: lidar = uavLidarPointCloudGenerator("
        "'MaxRange',10,'UpdateRate',2); s = lidar.MaxRange")
    reg("uavWindSteady", wind_ctor("uavWindSteady"),
        "wind = uavWindSteady('Velocity',v)\n"
        "باد پایدار سکو؛ با addWind به سکو افزوده می‌شود.\n"
        "مثال: w = uavWindSteady('Velocity',[3.5 3.5 0]); "
        "s = w.Velocity(1)")
    reg("uavWindGust", wind_ctor("uavWindGust"),
        "wind = uavWindGust('GustAmplitude',a,'StartTime',t)\n"
        "تندباد سکو در قاب بدنه؛ با addWind افزوده می‌شود.\n"
        "مثال: w = uavWindGust('GustAmplitude',[3.5 3.5 0],"
        "'StartTime',30); s = w.GustAmplitude(1)")
    reg("addMesh", add_mesh,
        "addMesh(scene,type,geometry,color)\n"
        "مش ایستای صحنه؛ گونه‌های polygon و cylinder و "
        "surface ساخته شده‌اند.\n"
        "مثال: scene = uavScenario(); addMesh(scene,"
        "'polygon',{[-10 -10; 10 -10; 10 10; -10 10],"
        "[-1 0]},[0.3 0.3 0.3]); s = numel(scene.Meshes)")
    reg("advance", advance,
        "running = advance(scene)\n"
        "پیش‌برد صحنه یک گام 1/UpdateRate؛ پس از StopTime "
        "نادرست برمی‌گرداند.\n"
        "مثال: scene = uavScenario('UpdateRate',10,"
        "'StopTime',1); setup(scene); r = advance(scene); "
        "s = scene.CurrentTime")
    reg("setup", setup,
        "setup(scene)\n"
        "آغاز شبیه‌سازی صحنه و بازنشانی سکوها به حالت آغازین.\n"
        "مثال: scene = uavScenario(); setup(scene); "
        "s = scene.CurrentTime")
    reg("addWind", add_wind,
        "addWind(platform,wind)\n"
        "افزودن مدل باد uavWindSteady یا uavWindGust به سکو.\n"
        "مثال: scene = uavScenario(); "
        "plat = uavPlatform('UAV',scene); addWind(plat,"
        "uavWindSteady('Velocity',[1 0 0])); "
        "v = windVelocity(plat); s = v(1)")
    reg("windVelocity", wind_velocity,
        "v = windVelocity(platform)\n"
        "سرعت باد انتقالی کنونی بر سکو در قاب صحنه.\n"
        "مثال: scene = uavScenario(); "
        "plat = uavPlatform('UAV',scene); addWind(plat,"
        "uavWindSteady('Velocity',[1 2 0])); "
        "v = windVelocity(plat); s = v(2)")
    reg("step554", step554,
        "step554(obj,...)\n"
        "اجرای داخلی اشیای UAV گام ۵۵۴؛ نام داخلی خانه است، "
        "نه MATLAB.\n"
        "مثال: wf = uavWaypointFollower('Waypoints',"
        "[0 0 -5; 0 20 -5]); [p,c,y] = step554(wf,"
        "[0 0 -5 0],6); s = p(2)",
        (-1, 7))
    return S
