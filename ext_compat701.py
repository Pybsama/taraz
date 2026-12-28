# -*- coding: utf-8 -*-
"""گام ۷۰۱ — سازگاری ROS Toolbox: نقص‌های D1 تا D8
گام ۶۹۸ (fuzz698-fa.md). ثبت با glob خودکار
ext_compat*.py پس از ext_fuzz698؛ mr.py دست نخورد.
درون هستهٔ ۶۹۸ (رجیستری، تاپیک‌ها، پارامترها،
سرویس‌ها، اکشن‌ها، زمان شبیه‌سازی) از closure خوانده
می‌شود تا سبد فازینگ ۶۹۸ صفر بماند. قراردادها از
صفحات رسمی MathWorks: rossubscriber با LatestMessage
و NewMessageFcn و BufferSize و receive
(https://www.mathworks.com/help/releases/r2026a/ros/ref/subscriber.html)؛
sendGoal و cancelGoal و cancelAllGoals و
sendGoalAndWait و waitForServer و rosaction
(https://es.mathworks.com/help/ros/referencelist.html?type=function&category=ros-in-matlab&s_tid=CRUX_topnav)؛
ParameterTree با get/set/has/search/del
(https://www.mathworks.com/help/releases/r2026a/ros/ref/parametertree.html)؛
call و isServerAvailable و waitForServer سرویس
(https://www.mathworks.com/help/releases/r2026a/ros/ref/serviceclient.call.html)؛
rosbagreader و select و readMessages
(https://ch.mathworks.com/help/releases/R2026b/ros/ref/rosbagreader.html)؛
getTransform و canTransform و waitForTransform و
sendTransform و transform
(https://ch.mathworks.com/help/ros/ros-network-connection-and-exploration.html)؛
نام‌های ROS 2 (ros2node و ros2publisher و
ros2subscriber و ros2message و ros2svcclient و
ros2svcserver و ros2actionclient و ros2actionserver و
ros2param و ros2rate و ros2genmsg و ros2bagreader)
(https://www.mathworks.com/help/ros/ros2-in-matlab.html?s_tid=CRUX_lftnav)؛
rosShowDetails
(https://ch.mathworks.com/help/ros/ug/work-with-basic-ros-messages.html).
غیبت هر ۲۸ نام تازه پیش از ساخت در برابر mr.BUILTINS
راستی‌آزمایی شد (جمع کل آن لحظه ۵۵۱۷؛ لاین‌های
موازی جمع کل را جابه‌جا می‌کنند). نام‌های
latestmessage و getparam و setparam و
ros2serviceclient و ros2serviceserver و sendgoal و
cancelgoal و waitforserver و runNode و stopNode سند
رسمی در منابع بالا نداشتند و ساخته نشدند و در تست
پین‌اند. شبکه و سخت‌افزار واقعی ساخته نمی‌شود:
Transport='simulated-analytic' در هر عکس آشکار است.

D1 نیمه‌بسته: انتساب ویژگی با قلاب
_HANDLE_STRUCT_ASSIGN_HOOK (زنجیرهٔ PREV گام ۶۹۷ حفظ
شد) اعتبارسنجی و به رجیستری همگام می‌شود و عکس تازه
برمی‌گردد؛ get/set مقدار زنده می‌دهند و class و isa
و isvalid و isobject و properties و methods و
fieldnames روی شیء کار می‌کنند و رجیستری مرجع است
(عکس کهنه BufferSize را برنمی‌گرداند). خواندن مستقیم
sub.LatestSeq عکس لحظه‌ای است و سنجاق است، چون قلاب
خواندن فیلد در موتور نیست.
D2 نیمه‌بسته: receive و readMessages و select و
getTransform و showdetails و get و set و class و isa
و isvalid و isobject و properties و methods و
fieldnames و delete و reset روی شیء ROS dispatch
می‌شوند و روی ورودی دیگر معنای پیشین را دارند
(باس CAN و ابر نقطه و ربات). سنجاق D2 گام ۶۹۸
برداشته شد. ماندهٔ سنجاق: متد نقطه‌ای sub.receive
به BUILTINS نمی‌رسد.
D3 نیمه‌بسته: شبکهٔ واقعی نیست و ساختگی ادعا
نمی‌شود: Transport آشکار است، rosinit نشانی IPv4
نامعتبر (256.256.256.256) را رد می‌کند و rosinit
دوم با مستر دیگر خطاست، callback سرور سرویس و
ExecuteGoalFcn اکشن و NewMessageFcn مشترک واقعاً
صدا زده می‌شوند و rosdevice وصل نمی‌شود
(IsConnected صفر). سنجاق D3 گام ۶۹۸ برداشته شد.
ماندهٔ سنجاق: rosinit به host معتبر ولی دسترس‌ناپذیر
در شبیه‌سازی پذیرفته می‌شود.
D4 نیمه‌بسته: پیام فیلدهای تودرتوی واقعی دارد
(Twist.Linear.X و Pose.Position و Orientation و
LaserScan.Ranges و Header برای نوع‌های سربرگ‌دار) و
با Data همگام است و rosmsg show فیلد و Definition
می‌دهد و rosShowDetails متن خلاصه برمی‌گرداند و
rostime/rosduration با عملگر + و - و مقایسه کار
می‌کنند و خروجی دوم rossvcclient/rosactionclient
پیام درخواست/هدف است. سنجاق D4 گام ۶۹۸ برداشته شد.
ماندهٔ سنجاق: rostime ساختار است نه شیء ros.Time و
send مقدار عددی برمی‌گرداند و میدان RosSync برای
همگام‌سازی در پیام هست.
D5 نیمه‌بسته: receive صف را مصرف می‌کند و روی صف
تهی خطای timeout می‌دهد (چندخروجی status و متن
می‌دهد) و callbackها هنگام send صدا زده می‌شوند و
هدف اکشن تا sendGoalAndWait فعال می‌ماند و
cancelGoal آن را لغو می‌کند. ماندهٔ سنجاق: rostopic
echo تاپیک بی‌ناشر برای سبد فازینگ ۶۹۸ همچنان پیام
تحلیلی می‌سازد و انتظار دیواری نیست.
D6 نیمه‌بسته: نام‌های ROS 2 و rosaction و
sendGoal و cancelGoal و waitForServer و
isServerAvailable و has و search و del و
canTransform و waitForTransform و sendTransform و
transform و rosbagreader و rosShowDetails افزوده شد
و rosgenmsg/ros2genmsg پوشهٔ واقعی را می‌خواند و
نوع سفارشی از فایل .msg ثبت می‌شود (با rosshutdown
پاک می‌شود) و اجرای هدف اکشن مدل شد. ماندهٔ سنجاق:
ros2('topic','list') و بلوک Simulink و استقرار گره
و تولید کد نیست.
D7 نیمه‌بسته: مقدار پارامتر سلول و ساختار هم
می‌پذیرد و rosparam delete فضای نام را پاک می‌کند
و rosbag/ros2bagreader/rosbagreader فایل یا پوشهٔ
نبوده و سربرگ غیر rosbag را رد می‌کند و select با
Topic و Time و MessageType و readMessages پیام‌های
گزینش را می‌دهد و تبدیل tf روی گراف قاب‌ها حساب
می‌شود. سنجاق D7 گام ۶۹۸ برداشته شد. ماندهٔ سنجاق:
شمار پیام bag از فرمول نام فایل است نه تجزیهٔ
باینری واقعی و ساعت /clock مدل نشده است.
D8 نیمه‌بسته: delete شیء را از رجیستری برمی‌دارد و
tombstone می‌گذارد و isvalid پس از آن نادرست است و
کار با شیء حذف‌شده خطاست و rosshutdown همه را
tombstone و پاک می‌کند. ماندهٔ سنجاق: متد نقطه‌ای
pub.send و نام کلاسی ros.Publisher مرز موتور است.
"""
import os
import re


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    CellArray = H["CellArray"]
    StructArray = H["StructArray"]
    multi_out = H["multi_out"]
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    PREV_ASSIGN = getattr(_mr, "_HANDLE_STRUCT_ASSIGN_HOOK",
                          None)
    PREV_BINOP = getattr(_mr, "_SYS_BINOP_HOOK", None)
    CAT = "ROS Toolbox"
    S = {}

    # ---- core internals of step 698, read from closures ----
    CORE = {}

    def _collect(fn, depth=0):
        if not callable(fn) or \
                not getattr(fn, "__closure__", None):
            return
        for k, c in zip(fn.__code__.co_freevars,
                        fn.__closure__):
            try:
                v = c.cell_contents
            except ValueError:
                continue
            if k not in CORE and k != "fname":
                CORE[k] = v
            if depth < 2 and callable(v):
                _collect(v, depth + 1)

    for _n in ("rosinit rospublisher rossubscriber send "
               "rosmessage rostopic rosparam rossvcserver "
               "call rosactionserver rosrate rostime "
               "rosbag rostf").split():
        _collect(ORIG[_n])

    MSG_TYPES = CORE["MSG_TYPES"]
    NET = CORE["NET"]
    REG = CORE["REG"]
    TOPICS = CORE["TOPICS"]
    PARAMS = CORE["PARAMS"]
    SERVICES = CORE["SERVICES"]
    ACTIONS = CORE["ACTIONS"]
    new_entity = CORE["new_entity"]
    topic_entry = CORE["topic_entry"]
    deliver = CORE["deliver"]
    analytic_data = CORE["analytic_data"]
    latest_rec = CORE["latest_rec"]
    norm_name = CORE["norm_name"]
    any_type = CORE["any_type"]
    name_values = CORE["name_values"]
    time_struct = CORE["time_struct"]

    OV = {}       # RosId -> overlay dict
    TOMB = set()  # deleted RosIds (D8)
    CUSTOM = {}   # custom type -> [field names] (D6)
    LAST_IT = [None]
    NAME_RE = re.compile(
        r"^/?[A-Za-z][A-Za-z0-9_]*(?:/[A-Za-z][A-Za-z0-9_]*)*$")
    HOST_RE = re.compile(
        r"^[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?"
        r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)*$")
    HEADER_TYPES = {"sensor_msgs/LaserScan",
                    "sensor_msgs/JointState",
                    "sensor_msgs/Image",
                    "nav_msgs/Odometry"}
    # nested field path -> payload index (D4)
    NESTED = {
        "geometry_msgs/Point": [(("X",), 0), (("Y",), 1),
                                (("Z",), 2)],
        "geometry_msgs/Vector3": [(("X",), 0), (("Y",), 1),
                                  (("Z",), 2)],
        "geometry_msgs/Quaternion": [(("X",), 0),
                                     (("Y",), 1),
                                     (("Z",), 2),
                                     (("W",), 3)],
        "geometry_msgs/Twist": [
            (("Linear", "X"), 0), (("Linear", "Y"), 1),
            (("Linear", "Z"), 2), (("Angular", "X"), 3),
            (("Angular", "Y"), 4), (("Angular", "Z"), 5)],
        "geometry_msgs/Pose": [
            (("Position", "X"), 0), (("Position", "Y"), 1),
            (("Position", "Z"), 2),
            (("Orientation", "X"), 3),
            (("Orientation", "Y"), 4),
            (("Orientation", "Z"), 5),
            (("Orientation", "W"), 6)],
        "nav_msgs/Odometry": [
            (("Pose", "Position", "X"), 0),
            (("Pose", "Position", "Y"), 1),
            (("Pose", "Position", "Z"), 2),
            (("Pose", "Orientation", "X"), 3),
            (("Pose", "Orientation", "Y"), 4),
            (("Pose", "Orientation", "Z"), 5),
            (("Pose", "Orientation", "W"), 6)],
    }
    CLASS_OF = {
        "Publisher": "ros.Publisher",
        "Subscriber": "ros.Subscriber",
        "ServiceServer": "ros.ServiceServer",
        "ServiceClient": "ros.ServiceClient",
        "ActionServer": "ros.ActionServer",
        "ActionClient": "ros.SimpleActionClient",
        "Rate": "ros.Rate",
        "BagSelection": "BagSelection",
        "Device": "rosdevice",
        "TransformationTree": "TransformationTree",
        "ParameterTree": "ParameterTree",
        "Node": "ros2node",
        "Ros2Param": "ros2param",
    }

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def one(x):
        return np.array([[float(x)]])

    def num(name, v):
        a = np.asarray(as_array(v), dtype=float)
        if a.size != 1:
            err(name, "عدد اسکالر لازم است")
        return float(a.ravel()[0])

    def text(name, v):
        t = text_of(v)
        if t is None:
            err(name, "متن لازم است")
        return t

    def struct(f):
        return StructArray(list(f), [[f]])

    def is_handle(v):
        return type(v).__name__ == "FunctionHandle"

    def requested(it):
        return it._nout_stack[-1] \
            if getattr(it, "_nout_stack", None) else 1

    def need_net(name):
        if not NET["on"]:
            err(name, "نخست rosinit لازم است")

    def msg_type(name, v):
        t = text(name, v).strip()
        if t not in MSG_TYPES and t not in CUSTOM:
            err(name, f"نوع پیام ناشناخته {t}")
        return t

    def payload_len(mtype):
        if mtype in CUSTOM:
            return len(CUSTOM[mtype])
        return MSG_TYPES[mtype][1]

    def ov(st):
        return OV.setdefault(st["id"], {
            "ros2": 0, "class_name": None,
            "data_format": "struct", "is_latching": 0,
            "new_message_fcn": None, "cb_count": 0,
            "cb_error": "", "latest": None,
            "service_fcn": None, "execute_fcn": None,
            "feedback_fcn": None, "result_fcn": None,
            "activation_fcn": None, "goals": [],
            "overrun": "slip", "buffer_time": 10.0,
            "is_persistent": 1, "node": "",
            "bag_topics": None, "bag_sel": None,
            "tf_frames": ["/map", "/odom", "/base_link"],
            # simulated frame chain, labelled guess (D7)
            "tf_edges": {
                ("/map", "/odom"): ([1.0, 0.0, 0.0],
                                    [0.0, 0.0, 0.0, 1.0]),
                ("/odom", "/base_link"): ([0.0, 1.0, 0.0],
                                          [0.0, 0.0, 0.0,
                                           1.0])},
        })

    # ---------- identity / snapshot (D1/D3/D8) ----------
    def ros_id(v):
        if not isinstance(v, StructArray) or v.size != 1:
            return None
        d = v.data[0][0]
        if "RosId" not in d or "RosClass" not in d:
            return None
        try:
            return int(np.asarray(d["RosId"], dtype=float)
                       .ravel()[0])
        except Exception:
            return None

    def is_ros(v):
        rid = ros_id(v)
        return rid is not None and (rid in REG or rid in TOMB)

    def st_of(name, v, kinds=None):
        rid = ros_id(v)
        if rid is None:
            err(name, "شیء ROS لازم است")
        if rid in TOMB:
            err(name, "شیء ROS حذف شده است (D8)")
        if rid not in REG:
            err(name, "شیء ROS ناشناخته است")
        st = REG[rid]  # registry is authoritative (D1)
        if kinds and st["kind"] not in kinds:
            err(name, f"شیء {'/'.join(kinds)} لازم است")
        return st

    def latest_of(st):
        cands = []
        if st.get("queue"):
            cands.append(st["queue"][-1])
        if ov(st)["latest"] is not None:
            cands.append(ov(st)["latest"])
        ent = TOPICS.get(st.get("topic", ""))
        if ent and ent["log"] and not cands:
            cands.append(ent["log"][-1])
        return max(cands, key=lambda r: r["seq"]) \
            if cands else None

    def snapshot(st):
        o = ov(st)
        kind = st["kind"]
        f = {"RosClass": kind, "RosId": one(st["id"]),
             "Transport": "simulated-analytic"}
        if kind == "Publisher":
            ent = TOPICS.get(st["topic"], {"subs": [],
                                           "seq": 0})
            f.update({
                "TopicName": st["topic"],
                "MessageType": st["type"],
                "NumSubscribers": one(len(ent["subs"])),
                "IsLatching": one(o["is_latching"]),
                "DataFormat": o["data_format"],
                "NumSent": one(st.get("sent", 0)),
                "LatestSeq": one(ent["seq"])})
        elif kind == "Subscriber":
            latest = latest_of(st)
            f.update({
                "TopicName": st["topic"],
                "MessageType": st["type"],
                "BufferSize": one(st["buffer"]),
                "LatestMessage": make_msg(
                    st["type"], latest["data"],
                    latest["seq"], latest["stamp"])
                if latest else np.zeros((0, 0)),
                "LatestSeq": one(latest["seq"]
                                 if latest else 0),
                "NumQueued": one(len(st["queue"])),
                "NewMessageFcn": o["new_message_fcn"]
                if o["new_message_fcn"] is not None else "",
                "DataFormat": o["data_format"],
                "CallbackCount": one(o["cb_count"]),
                "LastCallbackError": o["cb_error"]})
            if o["ros2"]:
                f.update({"History": "keeplast",
                          "Depth": one(st["buffer"]),
                          "Reliability": "reliable",
                          "Durability": "volatile"})
        elif kind == "ServiceServer":
            f.update({"ServiceName": st["name"],
                      "ServiceType": st["type"],
                      "NumCalls": one(st.get("calls", 0))})
        elif kind == "ServiceClient":
            f.update({
                "ServiceName": st["name"],
                "ServiceType": st["type"],
                "IsServerAvailable": one(
                    1 if st["name"] in SERVICES else 0),
                "IsPersistent": one(o["is_persistent"]),
                "DataFormat": o["data_format"]})
        elif kind in ("ActionServer", "ActionClient"):
            f.update({
                "ActionName": st["name"],
                "ActionType": st["type"],
                "IsServerAvailable": one(
                    1 if st["name"] in ACTIONS else 0),
                "NumGoals": one(st.get("goals", 0))})
            if kind == "ActionServer":
                f["ExecuteGoalFcn"] = o["execute_fcn"] \
                    if o["execute_fcn"] is not None else ""
            else:
                f["FeedbackFcn"] = o["feedback_fcn"] \
                    if o["feedback_fcn"] is not None else ""
                f["ResultFcn"] = o["result_fcn"] \
                    if o["result_fcn"] is not None else ""
                f["GoalState"] = o["goals"][-1]["state"] \
                    if o["goals"] else ""
        elif kind == "Rate":
            f.update({
                "DesiredRate": one(st["hz"]),
                "Period": one(1.0 / st["hz"]),
                "DesiredPeriod": one(1.0 / st["hz"]),
                "TotalElapsedTime": one(
                    st.get("ticks", 0) / st["hz"]),
                "LastPeriod": one(
                    1.0 / st["hz"] if st.get("ticks")
                    else 0.0),
                "OverrunAction": o["overrun"]})
        elif kind == "BagSelection":
            topics = o["bag_topics"] or []
            f.update({
                "FilePath": st["path"],
                "NumMessages": one(st["count"]),
                "StartTime": one(st.get("start", 0)),
                "EndTime": one(st.get(
                    "end", max(st["count"] - 1, 0))),
                "AvailableTopics": CellArray(
                    [[t for t, _, _ in topics]]),
                "TopicTypes": CellArray(
                    [[t for _, t, _ in topics]]),
                "TopicCounts": np.array(
                    [[float(c) for _, _, c in topics]])
                if topics else np.zeros((1, 0)),
                "AvailableFrames": CellArray([[]]),
                "MessageList": bag_message_list(st)})
        elif kind == "Device":
            f.update({"DeviceAddress": st["address"],
                      "UserName": st["user"],
                      "IsConnected": one(0)})
        elif kind == "TransformationTree":
            f.update({
                "AvailableFrames": CellArray(
                    [list(o["tf_frames"])]),
                "NumFrames": one(len(o["tf_frames"])),
                "BufferTime": one(o["buffer_time"]),
                "DataFormat": o["data_format"],
                "LastUpdateTime": one(NET["time"])})
        elif kind == "ParameterTree":
            f["NumParameters"] = one(len(PARAMS))
        elif kind == "Node":
            f.update({"NodeName": st["name"],
                      "DomainId": one(st.get("domain", 0))})
        elif kind == "Ros2Param":
            f.update({"NodeName": st["name"],
                      "NumParameters": one(len(
                          param_names(st["name"])))})
        return struct(f)

    def snap_of(v):
        rid = ros_id(v)
        if rid is None or rid not in REG:
            return None
        return snapshot(REG[rid])

    # ---------- messages (D4) ----------
    def nested_struct(mtype, data):
        out = {}
        for path, idx in NESTED.get(mtype, []):
            cur = out
            for p in path[:-1]:
                cur = cur.setdefault(p, {})
            cur[path[-1]] = one(data[idx])
        return {k: (struct(v) if isinstance(v, dict)
                    else v) for k, v in out.items()}

    def make_msg(mtype, data=None, seq=0, stamp=0.0):
        if mtype == "std_msgs/String":
            d = "" if data is None else data
            return struct({"MessageType": mtype,
                           "Seq": one(seq),
                           "Stamp": one(stamp), "Data": d,
                           "RosSync": np.zeros((1, 0))})
        if data is None:
            data = [0.0] * payload_len(mtype)
        data = [float(x) for x in data]
        f = {"MessageType": mtype, "Seq": one(seq),
             "Stamp": one(stamp)}
        if mtype in HEADER_TYPES:
            f["Header"] = struct({
                "Seq": one(seq), "Stamp": one(stamp),
                "FrameId": ""})
        f.update(nested_struct(mtype, data))
        if mtype == "sensor_msgs/LaserScan":
            f["Ranges"] = np.array([data]) if data \
                else np.zeros((1, 0))
        if mtype == "sensor_msgs/JointState":
            f["Position"] = np.array([data]) if data \
                else np.zeros((1, 0))
        if mtype in CUSTOM:
            for i, fname in enumerate(CUSTOM[mtype]):
                f[fname] = one(data[i])
        f["Data"] = np.array([data]) if data \
            else np.zeros((1, 0))
        f["RosSync"] = np.array([data]) if data \
            else np.zeros((1, 0))
        return struct(f)

    def nested_data(mtype, d):
        if mtype not in NESTED:
            return None
        vals = [0.0] * payload_len(mtype)
        for path, idx in NESTED[mtype]:
            cur = d
            for p in path:
                if not isinstance(cur, dict) and \
                        not isinstance(cur, StructArray):
                    return None
                cur = cur.data[0][0][p] \
                    if isinstance(cur, StructArray) \
                    else cur.get(p)
                if cur is None:
                    return None
            vals[idx] = float(np.asarray(
                as_array(cur), dtype=float).ravel()[0])
        return vals

    def read_msg(name, v, want_type=None):
        if not isinstance(v, StructArray):
            err(name, "پیام ROS (ساختار) لازم است")
        d = v.data[0][0]
        if "MessageType" not in d or "Data" not in d:
            err(name, "پیام ROS لازم است")
        mtype = text_of(d["MessageType"])
        if mtype not in MSG_TYPES and mtype not in CUSTOM:
            err(name, f"نوع پیام ناشناخته {mtype}")
        if want_type and mtype != want_type:
            err(name, f"نوع پیام باید {want_type} باشد")
        if mtype == "std_msgs/String":
            data = text_of(d["Data"])
            if data is None:
                err(name, "Data پیام String متن است")
            return mtype, data
        data = [float(x) for x in np.asarray(
            as_array(d["Data"]), dtype=float).ravel()]
        # nested assignment wins over a stale Data (D4):
        # RosSync holds the last synchronised payload
        sync = [float(x) for x in np.asarray(
            as_array(d["RosSync"]), dtype=float).ravel()] \
            if "RosSync" in d else None
        nest = nested_data(mtype, d)
        if nest is not None and sync is not None and \
                nest != sync and data == sync:
            data = nest
        if mtype == "sensor_msgs/LaserScan" and \
                "Ranges" in d and sync is not None:
            ranges = [float(x) for x in np.asarray(
                as_array(d["Ranges"]), dtype=float).ravel()]
            if ranges != sync and data == sync:
                data = ranges
        if mtype in CUSTOM and sync is not None and \
                data == sync:
            vals = []
            for fname in CUSTOM[mtype]:
                if fname not in d:
                    vals = None
                    break
                vals.append(float(np.asarray(
                    as_array(d[fname]), dtype=float)
                    .ravel()[0]))
            if vals is not None and vals != sync:
                data = vals
        fixed = MSG_TYPES[mtype][0] \
            if mtype in MSG_TYPES else len(CUSTOM[mtype])
        if fixed is not None and len(data) != fixed:
            err(name, f"Data نوع {mtype} {fixed} عنصر است")
        if fixed is None and not data:
            err(name, f"Data نوع {mtype} تهی نمی‌شود")
        return mtype, data

    def is_message(v):
        return isinstance(v, StructArray) and v.size == 1 \
            and "MessageType" in v.data[0][0] \
            and "RosId" not in v.data[0][0]

    # ---------- callbacks (D2/D5) ----------
    def call_cb(it, fcn, args, nout=0):
        runner = it if it is not None else LAST_IT[0]
        if runner is None or fcn is None:
            return None
        extra = []
        if isinstance(fcn, CellArray):
            items = [x for r in fcn.data for x in r]
            if not items:
                return None
            fcn, extra = items[0], items[1:]
        if is_handle(fcn):
            return runner.call_handle(fcn, list(args) + extra,
                                      nout)
        if isinstance(fcn, str) and fcn:
            return runner.call_named(fcn, list(args) + extra,
                                     nout)
        return None

    def fire_subscriber(it, st, rec):
        o = ov(st)
        o["latest"] = rec
        if o["new_message_fcn"] is None:
            return
        o["cb_count"] += 1
        msg = make_msg(st["type"], rec["data"], rec["seq"],
                       rec["stamp"])
        try:
            if o["ros2"]:
                call_cb(it, o["new_message_fcn"], [msg], 0)
            else:
                call_cb(it, o["new_message_fcn"],
                        [snapshot(st), msg], 0)
        except Exception as exc:  # recorded, never hidden
            o["cb_error"] = str(exc)

    # ---------- property write sync (D1) ----------
    READ_ONLY = {
        "RosId", "RosClass", "Transport", "TopicName",
        "MessageType", "NumSubscribers", "LatestMessage",
        "LatestSeq", "NumQueued", "ServiceName",
        "ServiceType", "IsServerAvailable", "ActionName",
        "ActionType", "NumGoals", "GoalState",
        "DesiredRate", "Period", "DesiredPeriod",
        "TotalElapsedTime", "LastPeriod", "FilePath",
        "NumMessages", "StartTime", "EndTime",
        "AvailableTopics", "AvailableFrames", "NumFrames",
        "DeviceAddress", "UserName", "IsConnected",
        "NodeName", "DomainId", "NumParameters",
        "CallbackCount", "LastCallbackError", "NumSent",
        "NumCalls", "History", "Depth", "Reliability",
        "Durability", "LastUpdateTime", "MessageList",
        "TopicTypes", "TopicCounts",
    }
    WRITABLE = {
        "Subscriber": ("BufferSize", "NewMessageFcn",
                       "DataFormat"),
        "Publisher": ("IsLatching", "DataFormat"),
        "Rate": ("OverrunAction",),
        "ActionServer": ("ExecuteGoalFcn",),
        "ActionClient": ("FeedbackFcn", "ResultFcn",
                         "ActivationFcn"),
        "TransformationTree": ("BufferTime", "DataFormat"),
        "ServiceClient": ("IsPersistent", "DataFormat"),
    }

    def set_fcn(name, o, key, v):
        if is_handle(v) or isinstance(v, CellArray):
            o[key] = v
        else:
            t = text(name, v).strip()
            o[key] = t if t else None

    def set_property(name, st, prop, v):
        o = ov(st)
        if prop in READ_ONLY:
            err(name, f"ویژگی {prop} خواندنی‌تنهاست (D1)")
        if prop not in WRITABLE.get(st["kind"], ()):
            err(name, f"ویژگی ناشناخته {prop} (D1)")
        if prop == "BufferSize":
            n = num(name, v)
            if n < 1 or n != int(n):
                err(name, "BufferSize صحیح مثبت است")
            st["buffer"] = int(n)
            st["queue"] = st["queue"][-st["buffer"]:]
        elif prop == "NewMessageFcn":
            set_fcn(name, o, "new_message_fcn", v)
        elif prop == "DataFormat":
            df = text(name, v).strip()
            if df not in ("struct", "object"):
                err(name, "DataFormat struct/object است")
            o["data_format"] = df
        elif prop == "IsLatching":
            o["is_latching"] = 1 if num(name, v) else 0
        elif prop == "IsPersistent":
            o["is_persistent"] = 1 if num(name, v) else 0
        elif prop == "OverrunAction":
            act = text(name, v).strip().lower()
            if act not in ("slip", "drop"):
                err(name, "OverrunAction slip/drop است")
            o["overrun"] = act
        elif prop == "BufferTime":
            bt = num(name, v)
            if bt <= 0:
                err(name, "BufferTime مثبت است")
            o["buffer_time"] = bt
        elif prop in ("ExecuteGoalFcn", "FeedbackFcn",
                      "ResultFcn", "ActivationFcn"):
            set_fcn(name, o, {
                "ExecuteGoalFcn": "execute_fcn",
                "FeedbackFcn": "feedback_fcn",
                "ResultFcn": "result_fcn",
                "ActivationFcn": "activation_fcn"}[prop], v)

    def assign_hook(value, prop, val):
        rid = ros_id(value)
        if rid is not None and rid in REG:
            st = REG[rid]
            set_property("set", st, prop, val)
            return snapshot(st)
        if is_message(value):
            d = value.data[0][0]
            mtype = text_of(d["MessageType"])
            seq = float(np.asarray(d["Seq"], dtype=float)
                        .ravel()[0]) if "Seq" in d else 0
            stamp = float(np.asarray(d["Stamp"],
                                     dtype=float)
                          .ravel()[0]) if "Stamp" in d else 0
            if prop in ("MessageType", "RosSync"):
                err("set", f"ویژگی {prop} خواندنی‌تنهاست (D4)")
            if prop == "Data":
                if mtype == "std_msgs/String":
                    return make_msg(mtype, text("set", val),
                                    seq, stamp)
                data = [float(x) for x in np.asarray(
                    as_array(val), dtype=float).ravel()]
                return make_msg(mtype, data, seq, stamp)
            if prop in ("Seq", "Stamp"):
                _, data = read_msg("set", value)
                if prop == "Seq":
                    seq = num("set", val)
                else:
                    stamp = num("set", val)
                return make_msg(mtype, data, seq, stamp)
            if prop == "Header":
                out = make_msg(mtype, read_msg("set", value)[1]
                               if mtype != "std_msgs/String"
                               else text_of(d["Data"]),
                               seq, stamp)
                od = out.data[0][0]
                if "Header" not in od:
                    out.fields.append("Header")
                od["Header"] = val
                return out
            tops = {p[0] for p, _ in NESTED.get(mtype, [])}
            if prop in tops or prop in ("Ranges",
                                        "Position") or \
                    (mtype in CUSTOM and
                     prop in CUSTOM[mtype]):
                _, data = read_msg("set", value)
                if prop in ("Ranges", "Position"):
                    data = [float(x) for x in np.asarray(
                        as_array(val), dtype=float).ravel()]
                elif mtype in CUSTOM and \
                        prop in CUSTOM[mtype]:
                    data[CUSTOM[mtype].index(prop)] = \
                        num("set", val)
                else:
                    vd = val.data[0][0] \
                        if isinstance(val, StructArray) \
                        else {}
                    for path, idx in NESTED[mtype]:
                        if path[0] != prop:
                            continue
                        cur = vd
                        for p in path[1:]:
                            cur = cur.data[0][0][p] \
                                if isinstance(cur,
                                              StructArray) \
                                else cur[p]
                        data[idx] = float(np.asarray(
                            as_array(cur), dtype=float)
                            .ravel()[0]) \
                            if len(path) > 1 else num("set",
                                                       val)
                return make_msg(mtype, data, seq, stamp)
            return None  # plain struct field, untouched
        if PREV_ASSIGN is not None:
            return PREV_ASSIGN(value, prop, val)
        return None

    _mr._HANDLE_STRUCT_ASSIGN_HOOK = assign_hook

    # ---------- time algebra (D4) ----------
    def time_of(v):
        if not isinstance(v, StructArray) or v.size != 1:
            return None
        d = v.data[0][0]
        if d.get("RosClass") in ("Time", "Duration") and \
                "Total" in d:
            return d["RosClass"], float(np.asarray(
                d["Total"], dtype=float).ravel()[0])
        return None

    def binop_hook(op, x, y):
        tx, ty = time_of(x), time_of(y)
        if tx is None and ty is None:
            if PREV_BINOP is not None:
                return PREV_BINOP(op, x, y)
            return None
        def scalar_of(t, v):
            if t is not None:
                return t[1]
            a = np.asarray(as_array(v), dtype=float)
            return float(a.ravel()[0]) if a.size == 1 \
                else None
        sx, sy = scalar_of(tx, x), scalar_of(ty, y)
        if sx is None or sy is None:
            err("rostime", "عملگر زمان اسکالر می‌خواهد (D4)")
        if op in ("==", "~=", "<", "<=", ">", ">="):
            r = {"==": sx == sy, "~=": sx != sy,
                 "<": sx < sy, "<=": sx <= sy,
                 ">": sx > sy, ">=": sx >= sy}[op]
            return one(1 if r else 0)
        if op == "+":
            kind = "Time" if "Time" in (
                tx[0] if tx else "", ty[0] if ty else "") \
                else "Duration"
            return time_struct(kind, sx + sy)
        if op == "-":
            kind = "Duration" if tx and ty and \
                tx[0] == ty[0] == "Time" else \
                (tx[0] if tx else "Duration")
            return time_struct(kind, sx - sy)
        err("rostime", f"عملگر {op} روی زمان نیست (D4)")

    _mr._SYS_BINOP_HOOK = binop_hook

    # ---------- network (D3) ----------
    def valid_host(name, host):
        if not host:
            err(name, "host تهی نمی‌شود")
        if re.fullmatch(r"[0-9.]+", host):
            parts = host.split(".")
            if len(parts) != 4 or any(
                    not p.isdigit() or int(p) > 255
                    for p in parts):
                err(name, f"نشانی IPv4 نامعتبر {host} (D3)")
        elif not HOST_RE.match(host):
            err(name, f"host نامعتبر {host} (D3)")

    def b_rosinit(it, a):
        host, port = "localhost", 11311
        rest = list(a)
        if rest and text_of(rest[0]) is not None and \
                text_of(rest[0]).strip() not in (
                    "NodeName", "NodeHost", "MasterURI"):
            host = text("rosinit", rest.pop(0)).strip()
            valid_host("rosinit", host)
            if rest and text_of(rest[0]) is None:
                port = num("rosinit", rest.pop(0))
                if port < 1 or port != int(port) or \
                        port > 65535:
                    err("rosinit",
                        "port صحیح ۱ تا ۶۵۵۳۵ است")
        opts = name_values("rosinit", rest,
                           ("NodeName", "NodeHost",
                            "MasterURI"))
        master = text("rosinit", opts["MasterURI"]) \
            if "MasterURI" in opts else \
            f"http://{host}:{int(port)}/"
        if NET["on"]:
            if master != NET["master"] and a:
                err("rosinit",
                    "ROS از پیش با مستر دیگری وصل است (D3/D5)")
            return struct({"NodeName": NET["node"],
                           "MasterURI": NET["master"],
                           "IsInitialized": one(1),
                           "Transport":
                           "simulated-analytic"})
        NET["on"] = 1
        NET["time"] = 0.0
        NET["master"] = master
        NET["node"] = norm_name(
            "rosinit", opts["NodeName"], "نام گره") \
            if "NodeName" in opts else \
            "/matlab_global_node_698"
        return struct({"NodeName": NET["node"],
                       "MasterURI": NET["master"],
                       "IsInitialized": one(1),
                       "Transport": "simulated-analytic"})

    def b_rosshutdown(it, a):
        n = len(REG)
        for rid in list(REG):
            TOMB.add(rid)
        OV.clear()
        CUSTOM.clear()
        ORIG["rosshutdown"](it, [])
        return one(n)

    def b_rosnode(it, a):
        need_net("rosnode")
        if not a:
            err("rosnode", "rosnode('list'|'info'|'ping') است")
        cmd = text("rosnode", a[0]).strip().lower()
        if cmd == "list":
            return CellArray([[NET["node"]]])
        if cmd in ("info", "ping") and len(a) == 2:
            node = norm_name("rosnode", a[1], "نام گره")
            if node != NET["node"]:
                err("rosnode", f"گرهٔ ناشناخته {node}")
            if cmd == "ping":
                return one(1)
            return struct({
                "NodeName": node,
                "MasterURI": NET["master"],
                "NumPublishers": one(sum(
                    1 for s in REG.values()
                    if s["kind"] == "Publisher")),
                "NumSubscribers": one(sum(
                    1 for s in REG.values()
                    if s["kind"] == "Subscriber")),
                "Transport": "simulated-analytic"})
        err("rosnode",
            "rosnode('list'|'info',node|'ping',node) است")

    # ---------- publisher / subscriber (D1/D2/D5) ----------
    def make_publisher(name, topic, mtype, opts, ros2=0,
                       node=""):
        ent = topic_entry(topic, mtype)
        ent["pubs"] += 1
        st = new_entity("Publisher", topic=topic, type=mtype,
                        sent=0)
        o = ov(st)
        o["ros2"] = ros2
        o["node"] = node
        o["class_name"] = "ros2publisher" if ros2 else None
        if "DataFormat" in opts:
            set_property(name, st, "DataFormat",
                         opts["DataFormat"])
        if "IsLatching" in opts:
            set_property(name, st, "IsLatching",
                         opts["IsLatching"])
        return st

    def make_subscriber(name, topic, mtype, buf, callback,
                        opts, ros2=0, node=""):
        ent = topic_entry(topic, mtype)
        if ent["type"] is None:
            err(name, "تاپیک تازه نوع پیام می‌خواهد")
        st = new_entity("Subscriber", topic=topic,
                        type=ent["type"], buffer=buf,
                        queue=list(ent["log"][-buf:]),
                        received=0)
        ent["subs"].append(st["id"])
        o = ov(st)
        o["ros2"] = ros2
        o["node"] = node
        o["class_name"] = "ros2subscriber" if ros2 else None
        if callback is not None:
            o["new_message_fcn"] = callback
        if "NewMessageFcn" in opts:
            set_fcn(name, o, "new_message_fcn",
                    opts["NewMessageFcn"])
        if "DataFormat" in opts:
            set_property(name, st, "DataFormat",
                         opts["DataFormat"])
        return st

    def b_rospublisher(it, a):
        need_net("rospublisher")
        if len(a) < 2:
            err("rospublisher", "rospublisher(topic,type) است")
        topic = norm_name("rospublisher", a[0], "نام تاپیک")
        mtype = msg_type("rospublisher", a[1])
        opts = name_values("rospublisher", a[2:],
                           ("DataFormat", "IsLatching"))
        return snapshot(make_publisher(
            "rospublisher", topic, mtype, opts))

    def parse_subscriber_args(name, a, ros2=0):
        if not a:
            err(name, f"{name}(topic[,type][,callback]) است")
        topic = norm_name(name, a[0], "نام تاپیک")
        rest = list(a[1:])
        mtype = None
        callback = None
        if rest and text_of(rest[0]) is not None and \
                "/" in text_of(rest[0]):
            mtype = msg_type(name, rest.pop(0))
        if rest and (is_handle(rest[0]) or
                     isinstance(rest[0], CellArray)):
            callback = rest.pop(0)
        allowed = ("BufferSize", "DataFormat",
                   "NewMessageFcn", "Depth", "History",
                   "Reliability", "Durability")
        opts = name_values(name, rest, allowed)
        buf = 10 if ros2 else 1
        for key in ("BufferSize", "Depth"):
            if key in opts:
                n = num(name, opts[key])
                if n < 1 or n != int(n):
                    err(name, f"{key} صحیح مثبت است")
                buf = int(n)
        return topic, mtype, buf, callback, opts

    def b_rossubscriber(it, a):
        need_net("rossubscriber")
        topic, mtype, buf, callback, opts = \
            parse_subscriber_args("rossubscriber", a)
        return snapshot(make_subscriber(
            "rossubscriber", topic, mtype, buf, callback,
            opts))

    def b_send(it, a):
        if len(a) != 2 or not is_ros(a[0]):
            return ORIG["send"](it, a)
        LAST_IT[0] = it
        st = st_of("send", a[0], ("Publisher",))
        _, data = read_msg("send", a[1], st["type"])
        rec = deliver(st["topic"], st["type"], data)
        st["sent"] += 1
        for sid in list(TOPICS[st["topic"]]["subs"]):
            sub = REG.get(sid)
            if sub is not None:
                fire_subscriber(it, sub, rec)
        return one(rec["seq"])

    def b_receive(it, a):
        if not a or not is_ros(a[0]):
            return ORIG["receive"](it, a)
        st = st_of("receive", a[0], ("Subscriber",))
        timeout = None
        if len(a) >= 2:
            timeout = num("receive", a[1])
            if timeout < 0:
                err("receive", "timeout منفی نمی‌شود")
        if not st["queue"]:
            if requested(it) > 1:
                return multi_out(it, [
                    make_msg(st["type"],
                             stamp=NET["time"]),
                    one(0),
                    "timeout (simulated-analytic)"])
            err("receive",
                "پیامی نرسید و timeout شد (D5؛ "
                "انتظار دیواری در شبیه‌سازی نیست)")
        rec = st["queue"].pop(0)  # consumed (D2/D5)
        ov(st)["latest"] = rec
        msg = make_msg(st["type"], rec["data"], rec["seq"],
                       rec["stamp"])
        return multi_out(it, [msg, one(1), "success"])

    # ---------- messages / topics (D4/D5) ----------
    def b_rosmessage(it, a):
        if len(a) != 1:
            err("rosmessage", "rosmessage(type|pub|sub) است")
        if is_ros(a[0]):
            st = st_of("rosmessage", a[0],
                       ("Publisher", "Subscriber",
                        "ServiceClient", "ServiceServer",
                        "ActionClient", "ActionServer"))
            if st["kind"] in ("Publisher", "Subscriber"):
                return make_msg(st["type"],
                                stamp=NET["time"])
            # request/goal message: payload length is a
            # labelled guess (service/action type unknown)
            return struct({
                "MessageType": st["type"], "Seq": one(0),
                "Stamp": one(NET["time"]),
                "Data": np.zeros((1, 1)),
                "RosSync": np.zeros((1, 1))})
        return make_msg(msg_type("rosmessage", a[0]),
                        stamp=NET["time"])

    def definition_text(mtype):
        if mtype in CUSTOM:
            return "\n".join(f"float64 {f}"
                             for f in CUSTOM[mtype])
        tops = []
        for path, _ in NESTED.get(mtype, []):
            if path[0] not in tops:
                tops.append(path[0])
        if mtype == "sensor_msgs/LaserScan":
            tops = ["Header", "Ranges", "Intensities"]
        elif mtype == "sensor_msgs/JointState":
            tops = ["Header", "Name", "Position",
                    "Velocity", "Effort"]
        elif mtype == "sensor_msgs/Image":
            tops = ["Header", "Height", "Width",
                    "Encoding", "Data"]
        elif mtype == "std_msgs/String":
            tops = ["Data"]
        elif not tops:
            tops = ["Data"]
        return "\n".join(tops)

    def b_rosmsg(it, a):
        if not a:
            err("rosmsg", "rosmsg('list'|'show',type) است")
        cmd = text("rosmsg", a[0]).strip().lower()
        if cmd == "list":
            return CellArray([sorted(
                list(MSG_TYPES) + list(CUSTOM))])
        if cmd == "show" and len(a) == 2:
            mtype = msg_type("rosmsg", a[1])
            if mtype in CUSTOM:
                fixed = default = len(CUSTOM[mtype])
            else:
                fixed, default = MSG_TYPES[mtype]
            fields = definition_text(mtype).splitlines()
            return struct({
                "MessageType": mtype,
                "PayloadLength": one(
                    fixed if fixed is not None else -1),
                "DefaultLength": one(default),
                "Fields": CellArray([fields]),
                "Definition": definition_text(mtype)})
        err("rosmsg", "rosmsg('list'|'show',type) است")

    def b_rostopic(it, a):
        need_net("rostopic")
        if not a:
            err("rostopic", "rostopic('list'|...) است")
        cmd = text("rostopic", a[0]).strip().lower()
        if cmd == "list":
            return CellArray([sorted(TOPICS)])
        if cmd == "find" and len(a) == 2:
            mtype = msg_type("rostopic", a[1])
            return CellArray([[t for t in sorted(TOPICS)
                               if TOPICS[t]["type"]
                               == mtype]])
        if cmd not in ("info", "type", "echo", "hz", "bw") \
                or len(a) != 2:
            err("rostopic", "rostopic('info'|'type'|'echo'|"
                            "'hz'|'bw'|'find',topic) است")
        topic = norm_name("rostopic", a[1], "نام تاپیک")
        if topic not in TOPICS:
            err("rostopic", f"تاپیک ناشناخته {topic}")
        ent = TOPICS[topic]
        if cmd == "type":
            return ent["type"]
        if cmd == "echo":
            rec = latest_rec(topic)
            return make_msg(ent["type"], rec["data"],
                            rec["seq"], rec["stamp"])
        if cmd == "hz":
            return one(len(ent["log"]) /
                       max(NET["time"], 1.0))
        if cmd == "bw":
            size = sum(len(r["data"]) if
                       isinstance(r["data"], list)
                       else len(r["data"])
                       for r in ent["log"])
            return one(8.0 * size / max(NET["time"], 1.0))
        return struct({
            "TopicName": topic, "MessageType": ent["type"],
            "NumPublishers": one(ent["pubs"]),
            "NumSubscribers": one(len(ent["subs"])),
            "NumMessages": one(len(ent["log"])),
            "LatestSeq": one(ent["seq"]),
            "Transport": "simulated-analytic"})

    def show_details_text(v):
        if is_message(v):
            d = v.data[0][0]
            lines = [f"MessageType: {text_of(d['MessageType'])}"]
            for f in v.fields:
                if f in ("MessageType", "RosSync"):
                    continue
                val = d[f]
                t = text_of(val)
                if t is not None:
                    lines.append(f"{f}: {t}")
                elif isinstance(val, StructArray):
                    lines.append(f"{f}: [struct]")
                else:
                    arr = np.asarray(as_array(val),
                                     dtype=float).ravel()
                    lines.append(
                        f"{f}: " + " ".join(
                            f"{x:g}" for x in arr))
            return "\n".join(lines)
        err("rosShowDetails", "پیام ROS لازم است")

    def b_ros_show_details(it, a):
        if len(a) != 1:
            err("rosShowDetails", "rosShowDetails(msg) است")
        return show_details_text(a[0])

    def b_showdetails(it, a):
        if a and is_message(a[0]):
            return show_details_text(a[0])
        return ORIG["showdetails"](it, a)

    # ---------- parameters (D2/D7) ----------
    def param_names(prefix=""):
        return sorted(n for n in PARAMS
                      if n.startswith(prefix))

    def param_set(name, pname, v):
        PARAMS[pname] = v  # cell/struct kept as-is (D7)
        return one(1)

    def param_get(name, pname):
        if pname not in PARAMS:
            err(name, f"پارامتر ناشناخته {pname}")
        return PARAMS[pname]

    def b_rosparam(it, a):
        need_net("rosparam")
        if not a:
            st = new_entity("ParameterTree")
            return snapshot(st)
        cmd = text("rosparam", a[0]).strip().lower()
        if cmd == "list":
            names = param_names()
            if len(a) == 2:
                ns = norm_name("rosparam", a[1], "namespace")
                names = [n for n in names
                         if n.startswith(ns)]
            return CellArray([names])
        if cmd in ("get", "has", "search", "delete", "del") \
                and len(a) == 2:
            pname = norm_name("rosparam", a[1],
                              "نام پارامتر")
            if cmd == "has":
                return one(1 if pname in PARAMS else 0)
            if cmd == "search":
                return pname if pname in PARAMS else ""
            if cmd == "get":
                return param_get("rosparam", pname)
            # delete: exact name or whole namespace (D7)
            victims = [n for n in PARAMS
                       if n == pname or
                       n.startswith(pname + "/")]
            if not victims:
                err("rosparam",
                    f"پارامتر ناشناخته {pname}")
            for n in victims:
                del PARAMS[n]
            return one(len(victims))
        if cmd == "set" and len(a) == 3:
            pname = norm_name("rosparam", a[1],
                              "نام پارامتر")
            return param_set("rosparam", pname, a[2])
        err("rosparam", "rosparam('list'|'get'|'set'|"
                        "'delete'|'has'|'search',...) است")

    def param_prefix(st):
        return f"/{st['name'].strip('/')}/" \
            if st["kind"] == "Ros2Param" else "/"

    def param_obj_name(name, st, v):
        raw = text(name, v).strip()
        if st["kind"] == "Ros2Param" and \
                not raw.startswith("/"):
            return param_prefix(st) + raw
        return norm_name(name, v, "نام پارامتر")

    def b_has(it, a):
        if len(a) != 2 or not is_ros(a[0]):
            err("has", "has(ptree,name) است")
        st = st_of("has", a[0],
                   ("ParameterTree", "Ros2Param"))
        return one(1 if param_obj_name("has", st, a[1])
                   in PARAMS else 0)

    def b_search(it, a):
        if len(a) != 2 or not is_ros(a[0]):
            err("search", "search(ptree,substr) است")
        st = st_of("search", a[0],
                   ("ParameterTree", "Ros2Param"))
        sub = text("search", a[1]).strip()
        for n in param_names(param_prefix(st)
                             if st["kind"] == "Ros2Param"
                             else ""):
            if sub in n:
                return n
        return ""

    def b_del(it, a):
        if len(a) != 2 or not is_ros(a[0]):
            err("del", "del(ptree,name) است")
        st = st_of("del", a[0],
                   ("ParameterTree", "Ros2Param"))
        pname = param_obj_name("del", st, a[1])
        if pname not in PARAMS:
            err("del", f"پارامتر ناشناخته {pname}")
        del PARAMS[pname]
        return one(1)

    # ---------- services (D2/D3/D5) ----------
    def make_service_server(name, sname, stype, callback,
                            ros2=0, node=""):
        if sname in SERVICES and \
                SERVICES[sname]["type"] != stype:
            err(name, "نوع سرویس ناسازگار است")
        st = new_entity("ServiceServer", name=sname,
                        type=stype, calls=0)
        SERVICES[sname] = st
        o = ov(st)
        o["ros2"] = ros2
        o["node"] = node
        o["class_name"] = "ros2serviceserver" if ros2 \
            else None
        if callback is not None:
            o["service_fcn"] = callback
        return st

    def make_service_client(name, sname, stype, opts,
                            ros2=0, node=""):
        if sname in SERVICES:
            if stype and SERVICES[sname]["type"] != stype:
                err(name, "نوع سرویس ناسازگار است")
            stype = SERVICES[sname]["type"]
        elif stype is None:
            err(name, "سرویس ناشناخته نوع می‌خواهد")
        st = new_entity("ServiceClient", name=sname,
                        type=stype)
        o = ov(st)
        o["ros2"] = ros2
        o["node"] = node
        o["class_name"] = "ros2serviceclient" if ros2 \
            else None
        if "DataFormat" in opts:
            set_property(name, st, "DataFormat",
                         opts["DataFormat"])
        if "IsPersistent" in opts:
            set_property(name, st, "IsPersistent",
                         opts["IsPersistent"])
        return st

    def b_rossvcserver(it, a):
        need_net("rossvcserver")
        if len(a) < 2:
            err("rossvcserver",
                "rossvcserver(name,type[,callback]) است")
        sname = norm_name("rossvcserver", a[0], "نام سرویس")
        stype = any_type("rossvcserver", a[1])
        callback = None
        rest = list(a[2:])
        if rest and (is_handle(rest[0]) or
                     isinstance(rest[0], CellArray)):
            callback = rest.pop(0)
        opts = name_values("rossvcserver", rest,
                           ("DataFormat",))
        st = make_service_server("rossvcserver", sname,
                                 stype, callback)
        if "DataFormat" in opts:
            ov(st)["data_format"] = text(
                "rossvcserver", opts["DataFormat"]).strip()
        return snapshot(st)

    def b_rossvcclient(it, a):
        need_net("rossvcclient")
        if not a:
            err("rossvcclient",
                "rossvcclient(name[,type]) است")
        sname = norm_name("rossvcclient", a[0], "نام سرویس")
        rest = list(a[1:])
        stype = None
        if rest and text_of(rest[0]) is not None and \
                "/" in text_of(rest[0]):
            stype = any_type("rossvcclient", rest.pop(0))
        opts = name_values("rossvcclient", rest,
                           ("DataFormat", "IsPersistent"))
        st = make_service_client("rossvcclient", sname,
                                 stype, opts)
        req = struct({"MessageType": st["type"],
                      "Seq": one(0), "Stamp": one(NET["time"]),
                      "Data": np.zeros((1, 1)),
                      "RosSync": np.zeros((1, 1))})
        return multi_out(it, [snapshot(st), req])

    def service_call(it, name, sname, req):
        if sname not in SERVICES:
            err(name, f"سرور سرویس {sname} در دسترس نیست")
        server = SERVICES[sname]
        server["calls"] += 1
        fcn = ov(server)["service_fcn"]
        if fcn is not None:
            # real server callback (D3/D5)
            out = call_cb(it, fcn, [req] if req is not None
                          else [struct({
                              "MessageType": server["type"],
                              "Data": np.zeros((1, 1))})], 1)
            if isinstance(out, StructArray):
                return out
            if text_of(out) is not None:
                return struct({"ServiceType": server["type"],
                               "Data": text_of(out)})
            data = [float(x) for x in np.asarray(
                as_array(out), dtype=float).ravel()]
            return struct({
                "ServiceType": server["type"],
                "Data": np.array([data]) if data
                else np.zeros((1, 0))})
        # simulated server transform: Data + 1 (D3, labelled)
        if req is None:
            return struct({"ServiceType": server["type"],
                           "Data": np.array([[1.0]])})
        if isinstance(req, StructArray) and \
                "Data" in req.data[0][0]:
            d = req.data[0][0]["Data"]
            if text_of(d) is not None:
                return struct({"ServiceType": server["type"],
                               "Data": text_of(d) + "!"})
            data = [float(x) + 1.0 for x in np.asarray(
                as_array(d), dtype=float).ravel()]
        else:
            data = [num(name, req) + 1.0]
        return struct({
            "ServiceType": server["type"],
            "Data": np.array([data]) if data
            else np.zeros((1, 0))})

    def b_call(it, a):
        if not a or not is_ros(a[0]):
            return ORIG["call"](it, a)
        LAST_IT[0] = it
        st = st_of("call", a[0], ("ServiceClient",))
        req = None
        rest = list(a[1:])
        if rest and not (text_of(rest[0]) is not None and
                         text_of(rest[0]).strip()
                         == "Timeout"):
            req = rest.pop(0)
        opts = name_values("call", rest, ("Timeout",))
        if "Timeout" in opts and \
                num("call", opts["Timeout"]) < 0:
            err("call", "Timeout منفی نمی‌شود")
        return service_call(it, "call", st["name"], req)

    def b_rosservice(it, a):
        need_net("rosservice")
        if not a:
            err("rosservice", "rosservice('list'|...) است")
        cmd = text("rosservice", a[0]).strip().lower()
        if cmd == "list":
            return CellArray([sorted(SERVICES)])
        if cmd in ("info", "type", "call") and len(a) >= 2:
            sname = norm_name("rosservice", a[1],
                              "نام سرویس")
            if sname not in SERVICES:
                err("rosservice", f"سرویس ناشناخته {sname}")
            if cmd == "type":
                return SERVICES[sname]["type"]
            if cmd == "call":
                return service_call(
                    it, "rosservice", sname,
                    a[2] if len(a) >= 3 else None)
            return struct({
                "ServiceName": sname,
                "ServiceType": SERVICES[sname]["type"],
                "NumCalls": one(SERVICES[sname]["calls"]),
                "IsServerAvailable": one(1),
                "Transport": "simulated-analytic"})
        err("rosservice", "rosservice('list'|'info'|'type'|"
                          "'call',name) است")

    def b_is_server_available(it, a):
        if len(a) != 1 or not is_ros(a[0]):
            err("isServerAvailable",
                "isServerAvailable(client) است")
        st = st_of("isServerAvailable", a[0],
                   ("ServiceClient", "ActionClient"))
        avail = st["name"] in (SERVICES
                               if st["kind"]
                               == "ServiceClient"
                               else ACTIONS)
        return one(1 if avail else 0)

    def b_wait_for_server(it, a):
        if not a or not is_ros(a[0]):
            err("waitForServer", "waitForServer(client) است")
        st = st_of("waitForServer", a[0],
                   ("ServiceClient", "ActionClient"))
        if len(a) >= 2 and num("waitForServer", a[1]) < 0:
            err("waitForServer", "timeout منفی نمی‌شود")
        avail = st["name"] in (SERVICES
                               if st["kind"]
                               == "ServiceClient"
                               else ACTIONS)
        return multi_out(it, [
            one(1 if avail else 0),
            "success" if avail
            else "timeout (simulated-analytic)"])

    # ---------- actions (D5/D6) ----------
    def make_action(name, aname, atype, kind, opts,
                    ros2=0, node=""):
        st = new_entity(kind, name=aname, type=atype,
                        goals=0)
        if kind == "ActionServer":
            ACTIONS[aname] = st
        o = ov(st)
        o["ros2"] = ros2
        o["node"] = node
        o["class_name"] = ("ros2actionserver" if kind
                           == "ActionServer"
                           else "ros2actionclient") if ros2 \
            else None
        for key, prop in (("ExecuteGoalFcn",
                           "ExecuteGoalFcn"),
                          ("FeedbackFcn", "FeedbackFcn"),
                          ("ResultFcn", "ResultFcn"),
                          ("ActivationFcn", "ActivationFcn")):
            if key in opts:
                set_property(name, st, prop, opts[key])
        return st

    def action_entity(name, a, kind):
        need_net(name)
        if len(a) < 2:
            err(name, f"{name}(name,type) است")
        aname = norm_name(name, a[0], "نام اکشن")
        atype = any_type(name, a[1])
        opts = name_values(name, a[2:], (
            "DataFormat", "ExecuteGoalFcn", "FeedbackFcn",
            "ResultFcn", "ActivationFcn"))
        st = make_action(name, aname, atype, kind, opts)
        if "DataFormat" in opts:
            ov(st)["data_format"] = text(
                name, opts["DataFormat"]).strip()
        return st

    def goal_message(st, data=None):
        return struct({
            "MessageType": st["type"], "Seq": one(0),
            "Stamp": one(NET["time"]),
            "Data": np.array([data]) if data
            else np.zeros((1, 1)),
            "RosSync": np.array([data]) if data
            else np.zeros((1, 1))})

    def b_rosactionserver(it, a):
        return snapshot(action_entity(
            "rosactionserver", a, "ActionServer"))

    def b_rosactionclient(it, a):
        st = action_entity("rosactionclient", a,
                           "ActionClient")
        return multi_out(it, [snapshot(st),
                              goal_message(st)])

    def b_rosaction(it, a):
        need_net("rosaction")
        if not a:
            err("rosaction", "rosaction('list'|'info') است")
        cmd = text("rosaction", a[0]).strip().lower()
        if cmd == "list":
            return CellArray([sorted(ACTIONS)])
        if cmd in ("info", "type") and len(a) == 2:
            aname = norm_name("rosaction", a[1], "نام اکشن")
            if aname not in ACTIONS:
                err("rosaction", f"اکشن ناشناخته {aname}")
            if cmd == "type":
                return ACTIONS[aname]["type"]
            return struct({
                "ActionName": aname,
                "ActionType": ACTIONS[aname]["type"],
                "NumGoals": one(ACTIONS[aname]["goals"]),
                "Transport": "simulated-analytic"})
        err("rosaction",
            "rosaction('list'|'info'|'type',name) است")

    def goal_data(name, goal):
        if goal is None:
            return [0.0]
        if isinstance(goal, StructArray) and \
                "Data" in goal.data[0][0]:
            d = goal.data[0][0]["Data"]
            if text_of(d) is not None:
                err(name, "Data هدف عددی است")
            return [float(x) for x in np.asarray(
                as_array(d), dtype=float).ravel()] or [0.0]
        return [num(name, goal)]

    def register_goal(name, st, goal):
        if st["name"] not in ACTIONS:
            err(name, f"سرور اکشن {st['name']} در دسترس نیست")
        server = ACTIONS[st["name"]]
        server["goals"] += 1
        st["goals"] += 1
        g = {"id": server["goals"], "state": "active",
             "data": goal_data(name, goal), "result": None}
        ov(st)["goals"].append(g)
        return g

    def execute_goal(it, name, st, g):
        server = ACTIONS[st["name"]]
        o = ov(st)
        if o["activation_fcn"] is not None:
            call_cb(it, o["activation_fcn"],
                    [snapshot(st)], 0)
        fcn = ov(server)["execute_fcn"]
        if fcn is not None:
            out = call_cb(it, fcn,
                          [snapshot(server),
                           goal_message(st, g["data"])], 1)
            if isinstance(out, StructArray) and \
                    "Data" in out.data[0][0]:
                result = [float(x) for x in np.asarray(
                    as_array(out.data[0][0]["Data"]),
                    dtype=float).ravel()]
            else:
                result = [float(x) for x in np.asarray(
                    as_array(out), dtype=float).ravel()]
        else:
            # simulated execution: Data + 1 (D3, labelled)
            result = [x + 1.0 for x in g["data"]]
        g["state"] = "succeeded"
        g["result"] = result
        if o["feedback_fcn"] is not None:
            call_cb(it, o["feedback_fcn"],
                    [goal_message(st, g["data"])], 0)
        if o["result_fcn"] is not None:
            call_cb(it, o["result_fcn"],
                    [goal_message(st, result)], 0)
        return result

    def b_send_goal(it, a):
        if not 1 <= len(a) <= 2 or not is_ros(a[0]):
            err("sendGoal", "sendGoal(client,goal) است")
        LAST_IT[0] = it
        st = st_of("sendGoal", a[0], ("ActionClient",))
        g = register_goal("sendGoal", st,
                          a[1] if len(a) == 2 else None)
        return struct({"ActionName": st["name"],
                       "GoalId": one(g["id"]),
                       "State": g["state"],
                       "RosClass": "GoalHandle",
                       "RosId": one(st["id"])})

    def b_send_goal_and_wait(it, a):
        if not 1 <= len(a) <= 3 or not is_ros(a[0]):
            err("sendGoalAndWait",
                "sendGoalAndWait(client,goal[,timeout]) است")
        LAST_IT[0] = it
        st = st_of("sendGoalAndWait", a[0],
                   ("ActionClient",))
        if len(a) == 3 and num("sendGoalAndWait", a[2]) < 0:
            err("sendGoalAndWait", "timeout منفی نمی‌شود")
        g = register_goal("sendGoalAndWait", st,
                          a[1] if len(a) >= 2 else None)
        result = execute_goal(it, "sendGoalAndWait", st, g)
        return multi_out(it, [goal_message(st, result),
                              g["state"]])

    def b_cancel_goal(it, a):
        if not a or not is_ros(a[0]):
            err("cancelGoal", "cancelGoal(client) است")
        st = st_of("cancelGoal", a[0], ("ActionClient",))
        goals = ov(st)["goals"]
        target = None
        if len(a) >= 2 and isinstance(a[1], StructArray) \
                and "GoalId" in a[1].data[0][0]:
            gid = int(np.asarray(
                a[1].data[0][0]["GoalId"], dtype=float)
                .ravel()[0])
            target = next((g for g in goals
                           if g["id"] == gid), None)
        else:
            target = next((g for g in reversed(goals)
                           if g["state"] == "active"), None)
        if target is None or target["state"] != "active":
            return one(0)
        target["state"] = "canceled"
        return one(1)

    def b_cancel_all_goals(it, a):
        if len(a) != 1 or not is_ros(a[0]):
            err("cancelAllGoals", "cancelAllGoals(client) است")
        st = st_of("cancelAllGoals", a[0],
                   ("ActionClient",))
        n = 0
        for g in ov(st)["goals"]:
            if g["state"] == "active":
                g["state"] = "canceled"
                n += 1
        return one(n)

    # ---------- time / rate (D2/D4/D5) ----------
    def b_rostime(it, a):
        return ORIG["rostime"](it, a)

    def b_rosduration(it, a):
        return ORIG["rosduration"](it, a)

    def make_rate(name, hz, ros2=0, node=""):
        if hz <= 0:
            err(name, "نرخ مثبت است")
        st = new_entity("Rate", hz=hz, ticks=0)
        o = ov(st)
        o["ros2"] = ros2
        o["node"] = node
        o["class_name"] = "ros2rate" if ros2 else None
        return st

    def b_rosrate(it, a):
        if len(a) != 1:
            err("rosrate", "rosrate(hz) است")
        return snapshot(make_rate(
            "rosrate", num("rosrate", a[0])))

    def b_waitfor(it, a):
        if len(a) != 1 or not is_ros(a[0]):
            return ORIG["waitfor"](it, a)
        st = st_of("waitfor", a[0],
                   ("Rate", "ServiceClient",
                    "ActionClient"))
        if st["kind"] == "Rate":
            NET["time"] += 1.0 / st["hz"]
            st["ticks"] += 1
            return one(1.0 / st["hz"])
        if st["kind"] == "ServiceClient":
            return one(1 if st["name"] in SERVICES else 0)
        return one(1 if st["name"] in ACTIONS else 0)

    def b_reset(it, a):
        if a and is_ros(a[0]):
            st = st_of("reset", a[0], ("Rate",))
            st["ticks"] = 0
            return one(1)
        return ORIG["reset"](it, a)

    # ---------- bag (D2/D7) ----------
    def bag_topics(count):
        chatter = (count + 1) // 2
        return [("/chatter", "std_msgs/String", chatter),
                ("/scan", "sensor_msgs/LaserScan",
                 count - chatter)]

    def bag_message_list(st):
        o = ov(st)
        sel = o["bag_sel"]
        rows = []
        for i in range(st.get("total", st["count"])):
            topic = "/chatter" if i % 2 == 0 else "/scan"
            if sel:
                if sel.get("topic") and \
                        topic != sel["topic"]:
                    continue
                if sel.get("mtype") and dict(
                        (t, ty) for t, ty, _
                        in bag_topics(st["total"]))[topic] \
                        != sel["mtype"]:
                    continue
                if sel.get("time") and not (
                        sel["time"][0] <= i
                        <= sel["time"][1]):
                    continue
            rows.append({
                "Time": one(i), "Topic": topic,
                "MessageType": "std_msgs/String"
                if topic == "/chatter"
                else "sensor_msgs/LaserScan"})
        if not rows:
            return StructArray(
                ["Time", "Topic", "MessageType"], [[]])
        return StructArray(list(rows[0]), [rows])

    def make_bag(name, path, ros2=0):
        if not os.path.exists(path):
            err(name, f"فایل bag نیست {path} (D7)")
        if os.path.isfile(path) and not ros2:
            with open(path, "rb") as fh:
                head = fh.read(13)
            if not head.startswith(b"#ROSBAG V2.0"):
                err(name, "سربرگ #ROSBAG V2.0 نیست (D7)")
        seed = sum(ord(c) for c in path)
        n = 10 + seed % 90  # simulated count (D7 remainder)
        st = new_entity("BagSelection", path=path, count=n,
                        total=n, start=0, end=n - 1)
        o = ov(st)
        o["ros2"] = ros2
        o["class_name"] = "ros2bagreader" if ros2 else None
        o["bag_topics"] = bag_topics(n)
        return st

    def b_rosbag(it, a):
        if len(a) != 1:
            err("rosbag", "rosbag(file) است")
        path = text("rosbag", a[0]).strip()
        if not path.endswith(".bag"):
            err("rosbag", "فایل .bag لازم است")
        return snapshot(make_bag("rosbag", path))

    def b_rosbagreader(it, a):
        if len(a) != 1:
            err("rosbagreader", "rosbagreader(file) است")
        return snapshot(make_bag(
            "rosbagreader",
            text("rosbagreader", a[0]).strip()))

    def b_ros2bagreader(it, a):
        if len(a) != 1:
            err("ros2bagreader",
                "ros2bagreader(folder|file) است")
        return snapshot(make_bag(
            "ros2bagreader",
            text("ros2bagreader", a[0]).strip(), ros2=1))

    def b_select(it, a):
        if not a or not is_ros(a[0]):
            return ORIG["select"](it, a)
        st = st_of("select", a[0], ("BagSelection",))
        opts = name_values("select", a[1:],
                           ("Topic", "Time", "MessageType"))
        sel = dict(ov(st)["bag_sel"] or {})
        if "Topic" in opts:
            sel["topic"] = norm_name(
                "select", opts["Topic"], "نام تاپیک")
        if "MessageType" in opts:
            sel["mtype"] = msg_type(
                "select", opts["MessageType"])
        if "Time" in opts:
            t = np.asarray(as_array(opts["Time"]),
                           dtype=float).ravel()
            if t.size != 2 or t[0] > t[1]:
                err("select", "Time بازهٔ [t0 t1] است")
            sel["time"] = (float(t[0]), float(t[1]))
        new = new_entity("BagSelection", path=st["path"],
                         count=0, total=st["total"],
                         start=st["start"], end=st["end"])
        o = ov(new)
        o["ros2"] = ov(st)["ros2"]
        o["class_name"] = ov(st)["class_name"]
        o["bag_sel"] = sel
        rows = bag_message_list(new)
        new["count"] = rows.size
        if sel.get("time"):
            new["start"] = max(st["start"], sel["time"][0])
            new["end"] = min(st["end"], sel["time"][1])
        counts = {}
        for r in rows.data[0]:
            counts[r["Topic"]] = counts.get(r["Topic"], 0) + 1
        o["bag_topics"] = [
            (t, ty, counts.get(t, 0))
            for t, ty, _ in bag_topics(st["total"])
            if counts.get(t, 0)]
        return snapshot(new)

    def b_read_messages(it, a):
        if not a or not is_ros(a[0]):
            return ORIG["readMessages"](it, a)
        st = st_of("readMessages", a[0], ("BagSelection",))
        rows = bag_message_list(st)
        idx = list(range(rows.size))
        if len(a) >= 2:
            raw = np.asarray(as_array(a[1]),
                             dtype=float).ravel()
            idx = []
            for x in raw:
                if x != int(x) or not 1 <= int(x) \
                        <= rows.size:
                    err("readMessages",
                        "شاخص پیام بیرون گزینش است")
                idx.append(int(x) - 1)
        msgs = []
        for i in idx:
            row = rows.data[0][i]
            mtype = row["MessageType"]
            t = float(np.asarray(row["Time"], dtype=float)
                      .ravel()[0])
            data = analytic_data(row["Topic"], mtype,
                                 int(t)) \
                if mtype != "std_msgs/String" \
                else f"sim{int(t)}"
            msgs.append([make_msg(mtype, data, int(t) + 1,
                                  t)])
        return CellArray(msgs)

    # ---------- device / genmsg / tf (D3/D6/D7) ----------
    def b_rosdevice(it, a):
        if not 1 <= len(a) <= 3:
            err("rosdevice",
                "rosdevice(address[,user[,password]]) است")
        addr = text("rosdevice", a[0]).strip()
        valid_host("rosdevice", addr)
        user = text("rosdevice", a[1]).strip() \
            if len(a) >= 2 else ""
        # password (a[2]) is neither used nor stored (D7)
        st = new_entity("Device", address=addr, user=user)
        return snapshot(st)

    def scan_genmsg(name, folder):
        if not os.path.isdir(folder):
            err(name, f"پوشهٔ پیام نیست {folder} (D6)")
        found = {}
        for root, _dirs, files in os.walk(folder):
            for fn in sorted(files):
                if not fn.endswith(".msg"):
                    continue
                parts = os.path.relpath(root, folder) \
                    .split(os.sep)
                if parts[-1] == "msg" and len(parts) >= 2:
                    pkg = parts[-2]
                else:
                    pkg = os.path.basename(
                        os.path.abspath(folder))
                fields = []
                with open(os.path.join(root, fn),
                          encoding="utf-8",
                          errors="replace") as fh:
                    for line in fh:
                        line = line.split("#")[0].strip()
                        if not line or "=" in line:
                            continue
                        bits = line.split()
                        if len(bits) >= 2:
                            fields.append(bits[1])
                if fields:
                    found[f"{pkg}/{fn[:-4]}"] = fields
        if not found:
            err(name, "فایل .msg در پوشه نیست (D6)")
        CUSTOM.update(found)
        return struct({
            "Folder": folder,
            "NumGenerated": one(len(found)),
            "GeneratedTypes": CellArray([sorted(found)]),
            "Transport": "simulated-analytic"})

    def b_rosgenmsg(it, a):
        if len(a) != 1:
            err("rosgenmsg", "rosgenmsg(folder) است")
        return scan_genmsg(
            "rosgenmsg", text("rosgenmsg", a[0]).strip())

    def b_ros2genmsg(it, a):
        if len(a) != 1:
            err("ros2genmsg", "ros2genmsg(folder) است")
        return scan_genmsg(
            "ros2genmsg", text("ros2genmsg", a[0]).strip())

    def b_rostf(it, a):
        need_net("rostf")
        if a:
            err("rostf", "rostf() است")
        st = new_entity("TransformationTree")
        return snapshot(st)

    def frame_name(name, v):
        t = text(name, v).strip()
        if not NAME_RE.match(t):
            err(name, f"نام قاب نامعتبر {t}")
        return t if t.startswith("/") else "/" + t

    def quat_rotate(q, p):
        x, y, z, w = q
        # v + 2*cross(q_vec, cross(q_vec, v) + w*v)
        cx = y * p[2] - z * p[1] + w * p[0]
        cy = z * p[0] - x * p[2] + w * p[1]
        cz = x * p[1] - y * p[0] + w * p[2]
        return [p[0] + 2 * (y * cz - z * cy),
                p[1] + 2 * (z * cx - x * cz),
                p[2] + 2 * (x * cy - y * cx)]

    def tf_lookup(st, target, source):
        o = ov(st)
        if target == source:
            return [0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 1.0]
        edges = o["tf_edges"]
        # BFS over the frame graph (D7)
        seen = {source: ([0.0, 0.0, 0.0],
                         [0.0, 0.0, 0.0, 1.0])}
        frontier = [source]
        while frontier:
            cur = frontier.pop(0)
            t0, q0 = seen[cur]
            for (a_, b_), (t, q) in list(edges.items()):
                nxt = None
                if b_ == cur:
                    nxt = a_
                    tt, qq = t, q
                elif a_ == cur:
                    nxt = b_
                    qi = [-q[0], -q[1], -q[2], q[3]]
                    tt = [-x for x in quat_rotate(qi, t)]
                    qq = qi
                if nxt is None or nxt in seen:
                    continue
                # compose: p_nxt = R(tt) applied after cur
                trans = [x + y for x, y in zip(
                    quat_rotate(qq, t0), tt)]
                # quaternion product qq * q0 (identity-safe)
                x1, y1, z1, w1 = qq
                x2, y2, z2, w2 = q0
                quat = [
                    w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
                    w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
                    w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2,
                    w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2]
                seen[nxt] = (trans, quat)
                if nxt == target:
                    return seen[nxt]
                frontier.append(nxt)
        return None

    def tf_struct(target, source, trans, quat):
        return struct({
            "MessageType": "geometry_msgs/TransformStamped",
            "Header": struct({"Seq": one(0),
                              "Stamp": one(NET["time"]),
                              "FrameId": target}),
            "ChildFrameId": source,
            "Transform": struct({
                "Translation": struct({
                    "X": one(trans[0]), "Y": one(trans[1]),
                    "Z": one(trans[2])}),
                "Rotation": struct({
                    "X": one(quat[0]), "Y": one(quat[1]),
                    "Z": one(quat[2]), "W": one(quat[3])})}),
            "Data": np.array([list(trans) + list(quat)]),
            "Transport": "simulated-analytic"})

    def b_get_transform(it, a):
        if not a or not is_ros(a[0]):
            return ORIG["getTransform"](it, a)
        st = st_of("getTransform", a[0],
                   ("TransformationTree", "BagSelection"))
        if len(a) < 3:
            err("getTransform",
                "getTransform(tftree,target,source) است")
        if st["kind"] == "BagSelection":
            err("getTransform",
                "در bag شبیه‌سازی‌شده تبدیل نیست (D7)")
        target = frame_name("getTransform", a[1])
        source = frame_name("getTransform", a[2])
        found = tf_lookup(st, target, source)
        if found is None:
            err("getTransform",
                f"تبدیل {source} به {target} نیست")
        return tf_struct(target, source, found[0], found[1])

    def b_can_transform(it, a):
        if len(a) != 3 or not is_ros(a[0]):
            err("canTransform",
                "canTransform(tftree,target,source) است")
        st = st_of("canTransform", a[0],
                   ("TransformationTree",))
        target = frame_name("canTransform", a[1])
        source = frame_name("canTransform", a[2])
        return one(1 if tf_lookup(st, target, source)
                   else 0)

    def b_wait_for_transform(it, a):
        if len(a) != 3 or not is_ros(a[0]):
            err("waitForTransform",
                "waitForTransform(tftree,target,source) است")
        st = st_of("waitForTransform", a[0],
                   ("TransformationTree",))
        target = frame_name("waitForTransform", a[1])
        source = frame_name("waitForTransform", a[2])
        if tf_lookup(st, target, source) is None:
            err("waitForTransform",
                f"تبدیل {source} به {target} نیامد (D5)")
        return one(1)

    def b_send_transform(it, a):
        if len(a) != 2 or not is_ros(a[0]):
            err("sendTransform",
                "sendTransform(tftree,tfStamped) است")
        st = st_of("sendTransform", a[0],
                   ("TransformationTree",))
        if not isinstance(a[1], StructArray):
            err("sendTransform", "پیام TransformStamped لازم است")
        d = a[1].data[0][0]
        try:
            target = frame_name(
                "sendTransform",
                d["Header"].data[0][0]["FrameId"])
            source = frame_name("sendTransform",
                                d["ChildFrameId"])
            tr = d["Transform"].data[0][0]
            trans = [float(np.asarray(
                tr["Translation"].data[0][0][k],
                dtype=float).ravel()[0])
                for k in ("X", "Y", "Z")]
            quat = [float(np.asarray(
                tr["Rotation"].data[0][0][k],
                dtype=float).ravel()[0])
                for k in ("X", "Y", "Z", "W")]
        except (KeyError, AttributeError, TypeError):
            err("sendTransform",
                "Header.FrameId و ChildFrameId و Transform "
                "لازم است")
        o = ov(st)
        o["tf_edges"][(target, source)] = (trans, quat)
        for fr in (target, source):
            if fr not in o["tf_frames"]:
                o["tf_frames"].append(fr)
        return one(1)

    def b_transform(it, a):
        if len(a) != 3 or not is_ros(a[0]):
            err("transform",
                "transform(tftree,target,point) است")
        st = st_of("transform", a[0],
                   ("TransformationTree",))
        target = frame_name("transform", a[1])
        point = a[2]
        source = "/base_link"  # labelled guess if unstated
        if is_message(point):
            d = point.data[0][0]
            if "Header" in d and isinstance(
                    d["Header"], StructArray):
                fid = text_of(d["Header"].data[0][0]
                              .get("FrameId", ""))
                if fid:
                    source = frame_name("transform", fid)
            _, data = read_msg("transform", point)
            p = (data + [0.0, 0.0, 0.0])[:3]
        else:
            p = [float(x) for x in np.asarray(
                as_array(point), dtype=float).ravel()]
            if len(p) != 3:
                err("transform", "نقطه سه عنصر است")
        found = tf_lookup(st, target, source)
        if found is None:
            err("transform",
                f"تبدیل {source} به {target} نیست")
        trans, quat = found
        out = [x + y for x, y in zip(
            quat_rotate(quat, p), trans)]
        msg = make_msg("geometry_msgs/Point", out,
                       stamp=NET["time"])
        d = msg.data[0][0]
        msg.fields.append("Header")
        d["Header"] = struct({"Seq": one(0),
                              "Stamp": one(NET["time"]),
                              "FrameId": target})
        return msg

    # ---------- ROS 2 (D6) ----------
    def node_of(name, v):
        st = st_of(name, v, ("Node",))
        return st

    def b_ros2node(it, a):
        name = "/matlab_ros2_node_701"
        domain = 0
        if a and text_of(a[0]) is not None:
            name = norm_name("ros2node", a[0], "نام گره")
            a = a[1:]
        if a:
            domain = num("ros2node", a[0])
            if domain < 0 or domain != int(domain):
                err("ros2node", "domainId صحیح نامنفی است")
        st = new_entity("Node", name=name, domain=int(domain))
        ov(st)["ros2"] = 1
        return snapshot(st)

    def b_ros2publisher(it, a):
        if len(a) < 3:
            err("ros2publisher",
                "ros2publisher(node,topic,type) است")
        node = node_of("ros2publisher", a[0])
        topic = norm_name("ros2publisher", a[1], "نام تاپیک")
        mtype = msg_type("ros2publisher", a[2])
        opts = name_values("ros2publisher", a[3:],
                           ("DataFormat", "IsLatching",
                            "History", "Depth",
                            "Reliability", "Durability"))
        return snapshot(make_publisher(
            "ros2publisher", topic, mtype, opts, ros2=1,
            node=node["name"]))

    def b_ros2subscriber(it, a):
        if len(a) < 2:
            err("ros2subscriber",
                "ros2subscriber(node,topic[,type]) است")
        node = node_of("ros2subscriber", a[0])
        topic, mtype, buf, callback, opts = \
            parse_subscriber_args("ros2subscriber", a[1:],
                                  ros2=1)
        return snapshot(make_subscriber(
            "ros2subscriber", topic, mtype, buf, callback,
            opts, ros2=1, node=node["name"]))

    def b_ros2message(it, a):
        return b_rosmessage(it, a)

    def b_ros2svcserver(it, a):
        if len(a) < 3:
            err("ros2svcserver",
                "ros2svcserver(node,name,type[,callback]) است")
        node = node_of("ros2svcserver", a[0])
        sname = norm_name("ros2svcserver", a[1], "نام سرویس")
        stype = any_type("ros2svcserver", a[2])
        callback = None
        rest = list(a[3:])
        if rest and (is_handle(rest[0]) or
                     isinstance(rest[0], CellArray)):
            callback = rest.pop(0)
        name_values("ros2svcserver", rest, ("DataFormat",))
        return snapshot(make_service_server(
            "ros2svcserver", sname, stype, callback,
            ros2=1, node=node["name"]))

    def b_ros2svcclient(it, a):
        if len(a) < 2:
            err("ros2svcclient",
                "ros2svcclient(node,name[,type]) است")
        node = node_of("ros2svcclient", a[0])
        sname = norm_name("ros2svcclient", a[1], "نام سرویس")
        rest = list(a[2:])
        stype = None
        if rest and text_of(rest[0]) is not None and \
                "/" in text_of(rest[0]):
            stype = any_type("ros2svcclient", rest.pop(0))
        opts = name_values("ros2svcclient", rest,
                           ("DataFormat", "IsPersistent"))
        st = make_service_client("ros2svcclient", sname,
                                 stype, opts, ros2=1,
                                 node=node["name"])
        return multi_out(it, [snapshot(st),
                              goal_message(st)])

    def ros2_action(name, a, kind):
        if len(a) < 3:
            err(name, f"{name}(node,name,type) است")
        node = node_of(name, a[0])
        aname = norm_name(name, a[1], "نام اکشن")
        atype = any_type(name, a[2])
        opts = name_values(name, a[3:], (
            "DataFormat", "ExecuteGoalFcn", "FeedbackFcn",
            "ResultFcn", "ActivationFcn", "MultiGoalMode"))
        return make_action(name, aname, atype, kind, opts,
                           ros2=1, node=node["name"])

    def b_ros2actionclient(it, a):
        st = ros2_action("ros2actionclient", a,
                         "ActionClient")
        return multi_out(it, [snapshot(st),
                              goal_message(st)])

    def b_ros2actionserver(it, a):
        return snapshot(ros2_action(
            "ros2actionserver", a, "ActionServer"))

    def b_ros2param(it, a):
        if len(a) != 1:
            err("ros2param", "ros2param(node|name) است")
        if is_ros(a[0]):
            name = node_of("ros2param", a[0])["name"]
        else:
            name = norm_name("ros2param", a[0], "نام گره")
        st = new_entity("Ros2Param", name=name)
        ov(st)["ros2"] = 1
        return snapshot(st)

    def b_ros2rate(it, a):
        if len(a) != 2:
            err("ros2rate", "ros2rate(node,hz) است")
        node = node_of("ros2rate", a[0])
        return snapshot(make_rate(
            "ros2rate", num("ros2rate", a[1]), ros2=1,
            node=node["name"]))

    # ---------- object protocol (D1/D2/D8) ----------
    METHODS = {
        "Publisher": ["send", "rosmessage", "delete"],
        "Subscriber": ["receive", "rosmessage", "delete"],
        "ServiceClient": ["call", "waitForServer",
                          "isServerAvailable", "delete"],
        "ServiceServer": ["delete"],
        "ActionClient": ["sendGoal", "sendGoalAndWait",
                         "cancelGoal", "cancelAllGoals",
                         "waitForServer", "delete"],
        "ActionServer": ["delete"],
        "Rate": ["waitfor", "reset", "delete"],
        "BagSelection": ["select", "readMessages",
                         "getTransform", "delete"],
        "TransformationTree": ["getTransform",
                               "canTransform",
                               "waitForTransform",
                               "sendTransform", "transform",
                               "delete"],
        "ParameterTree": ["get", "set", "has", "search",
                          "del", "delete"],
        "Node": ["delete"],
        "Ros2Param": ["get", "set", "has", "search",
                      "del", "delete"],
        "Device": ["delete"],
    }

    def class_name(st):
        return ov(st)["class_name"] or CLASS_OF[st["kind"]]

    def b_get(it, a):
        if a and is_ros(a[0]):
            st = st_of("get", a[0])
            if st["kind"] in ("ParameterTree", "Ros2Param"):
                if len(a) == 1:
                    prefix = param_prefix(st)
                    f = {}
                    for n in param_names(
                            prefix if st["kind"]
                            == "Ros2Param" else ""):
                        f[n.rsplit("/", 1)[-1]] = PARAMS[n]
                    return struct(f) if f else \
                        struct({"NumParameters": one(0)})
                return param_get(
                    "get", param_obj_name("get", st, a[1]))
            snap = snapshot(st)
            if len(a) == 1:
                return snap
            d = snap.data[0][0]
            if isinstance(a[1], CellArray):
                vals = []
                for nm in [x for r in a[1].data for x in r]:
                    if nm not in d:
                        err("get",
                            f"ویژگی ناشناخته {nm} (D1)")
                    vals.append(d[nm])
                return CellArray([vals])
            prop = text("get", a[1]).strip()
            if prop not in d:
                err("get", f"ویژگی ناشناخته {prop} (D1)")
            return d[prop]
        return ORIG["get"](it, a)

    def b_set(it, a):
        if a and is_ros(a[0]):
            st = st_of("set", a[0])
            if st["kind"] in ("ParameterTree", "Ros2Param"):
                if len(a) != 3:
                    err("set", "set(ptree,name,value) است")
                param_set("set",
                          param_obj_name("set", st, a[1]),
                          a[2])
                return snapshot(st)
            if len(a) == 1:
                names = list(WRITABLE.get(st["kind"], ()))
                return CellArray([[n] for n in names])
            if len(a) % 2 == 0:
                err("set", "set(obj,Name,Value,...) است")
            for i in range(1, len(a), 2):
                set_property("set", st,
                             text("set", a[i]).strip(),
                             a[i + 1])
            return snapshot(st)
        return ORIG["set"](it, a)

    def b_class(it, a):
        if a and is_ros(a[0]):
            return class_name(st_of("class", a[0]))
        return ORIG["class"](it, a)

    def b_isa(it, a):
        if a and is_ros(a[0]) and len(a) == 2:
            st = st_of("isa", a[0])
            want = text("isa", a[1]).strip()
            names = {class_name(st), st["kind"], "handle",
                     CLASS_OF[st["kind"]]}
            return one(1 if want in names else 0)
        return ORIG["isa"](it, a)

    def b_isvalid(it, a):
        if a and ros_id(a[0]) is not None and is_ros(a[0]):
            return one(1 if ros_id(a[0]) in REG else 0)
        return ORIG["isvalid"](it, a)

    def b_isobject(it, a):
        if a and is_ros(a[0]):
            return one(1)
        return ORIG["isobject"](it, a)

    def b_properties(it, a):
        snap = snap_of(a[0]) if a else None
        if snap is not None:
            names = [f for f in snap.fields
                     if f not in ("RosId", "RosClass",
                                  "Transport")]
            return CellArray([[n] for n in names])
        return ORIG["properties"](it, a)

    def b_methods(it, a):
        if a and is_ros(a[0]):
            st = st_of("methods", a[0])
            return CellArray(
                [[n] for n in METHODS[st["kind"]]])
        return ORIG["methods"](it, a)

    def b_fieldnames(it, a):
        snap = snap_of(a[0]) if a else None
        if snap is not None:
            names = [f for f in snap.fields
                     if f not in ("RosId", "RosClass",
                                  "Transport")]
            return CellArray([[n] for n in names])
        return ORIG["fieldnames"](it, a)

    def delete_one(st):
        kind = st["kind"]
        if kind == "Publisher":
            ent = TOPICS.get(st["topic"])
            if ent and ent["pubs"] > 0:
                ent["pubs"] -= 1
        elif kind == "Subscriber":
            ent = TOPICS.get(st["topic"])
            if ent and st["id"] in ent["subs"]:
                ent["subs"].remove(st["id"])
        elif kind == "ServiceServer":
            if SERVICES.get(st["name"], {}).get("id") \
                    == st["id"]:
                del SERVICES[st["name"]]
        elif kind == "ActionServer":
            if ACTIONS.get(st["name"], {}).get("id") \
                    == st["id"]:
                del ACTIONS[st["name"]]
        TOMB.add(st["id"])
        OV.pop(st["id"], None)
        REG.pop(st["id"], None)

    def b_delete(it, a):
        if a and all(is_ros(x) for x in a):
            for x in a:
                delete_one(st_of("delete", x))
            return one(1)
        return ORIG["delete"](it, a)

    # ---------- registration -------------------------------
    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, CAT)

    def keep(name, fn, note, arity=None):
        help_text = ORIG_HELP.get(name, name)
        head = help_text.splitlines()[0] \
            if help_text else name
        reg(name, fn, head + "\n" + note,
            arity or ORIG_ARITY.get(name, (-1, 1)))

    R = "rosshutdown(); rosinit(); "
    reg("rosinit", b_rosinit,
        "rosinit([host[,port]])\nبه شبکهٔ ROS وصل می‌شود "
        "(شبیه‌سازی‌شدهٔ آشکار) و گرهٔ سراسری می‌سازد.\n"
        "مثال: rosshutdown(); rosinit(); "
        "s=numel(rosnode('list'))", (-1, 1))
    reg("rosshutdown", b_rosshutdown,
        "rosshutdown\nاز شبکهٔ ROS قطع می‌شود و همهٔ "
        "شیءها tombstone می‌شوند.\nمثال: rosinit(); "
        "rosshutdown(); rosinit(); "
        "s=numel(rosnode('list'))", (0, 1))
    reg("rospublisher", b_rospublisher,
        "pub = rospublisher(topic,type)\nناشر تاپیک ROS "
        "می‌سازد.\nمثال: " + R
        + "pub=rospublisher('/chatter','std_msgs/String'); "
        "s=strcmp(pub.TopicName,'/chatter')", (-1, 1))
    reg("rossubscriber", b_rossubscriber,
        "sub = rossubscriber(topic[,type][,callback])\n"
        "مشترک تاپیک ROS می‌سازد.\nمثال: " + R
        + "sub=rossubscriber('/scan','sensor_msgs/LaserScan'); "
        "s=sub.BufferSize", (-1, 1))
    reg("send", b_send,
        "send(pub,msg)\nپیام را روی تاپیک ناشر می‌فرستد و "
        "callback مشترک‌ها را صدا می‌زند.\nمثال: " + R
        + "pub=rospublisher('/v','std_msgs/Float64'); "
        "m=rosmessage(pub); m.Data=2.5; s=send(pub,m)",
        (2, 1))
    reg("rosmessage", b_rosmessage,
        "msg = rosmessage(type|pub|sub)\nپیام ROS خالی با "
        "فیلدهای تودرتو می‌سازد.\nمثال: "
        "m=rosmessage('geometry_msgs/Twist'); "
        "s=m.Linear.X+numel(m.Data)", (1, 1))
    reg("rosmsg", b_rosmsg,
        "rosmsg('list'|'show',type)\nاطلاعات نوع پیام ROS "
        "را می‌دهد.\nمثال: s=numel(rosmsg('list'))>=14",
        (-1, 1))
    reg("rostopic", b_rostopic,
        "rostopic('list'|'info'|'type'|'echo'|'find',topic)\n"
        "اطلاعات تاپیک‌های ROS را می‌دهد.\nمثال: " + R
        + "pub=rospublisher('/v','std_msgs/Float64'); "
        "s=numel(rostopic('list'))>=1", (-1, 1))
    reg("rosnode", b_rosnode,
        "rosnode('list'|'info',node)\nاطلاعات گره‌های ROS "
        "را می‌دهد.\nمثال: " + R
        + "s=numel(rosnode('list'))", (-1, 1))
    reg("rosparam", b_rosparam,
        "rosparam('list'|'get'|'set'|'delete',...) یا "
        "ptree = rosparam\nبه سرور پارامتر ROS دسترسی "
        "می‌دهد.\nمثال: " + R
        + "rosparam('set','/gain',3); "
        "s=rosparam('get','/gain')", (-1, 1))
    reg("rossvcserver", b_rossvcserver,
        "server = rossvcserver(name,type[,callback])\n"
        "سرور سرویس ROS می‌سازد.\nمثال: " + R
        + "srv=rossvcserver('/reset','std_srvs/Empty'); "
        "s=strcmp(srv.ServiceName,'/reset')", (-1, 1))
    reg("rossvcclient", b_rossvcclient,
        "[client,req] = rossvcclient(name[,type])\nمشتری "
        "سرویس ROS می‌سازد.\nمثال: " + R
        + "rossvcserver('/reset','std_srvs/Empty'); "
        "c=rossvcclient('/reset'); s=c.IsServerAvailable",
        (-1, 2))
    reg("call", b_call,
        "resp = call(client[,request])\nسرویس ROS را صدا "
        "می‌زند و پاسخ می‌گیرد.\nمثال: " + R
        + "rossvcserver('/add','example_srvs/Add'); "
        "c=rossvcclient('/add'); "
        "req=rosmessage('std_msgs/Float64'); req.Data=4; "
        "resp=call(c,req); s=resp.Data", (-1, 1))
    reg("rosservice", b_rosservice,
        "rosservice('list'|'info'|'type',name)\nاطلاعات "
        "سرویس‌های ROS را می‌دهد.\nمثال: " + R
        + "rossvcserver('/reset','std_srvs/Empty'); "
        "s=numel(rosservice('list'))>=1", (-1, 1))
    reg("rosactionserver", b_rosactionserver,
        "server = rosactionserver(name,type)\nسرور اکشن "
        "ROS می‌سازد.\nمثال: " + R
        + "srv=rosactionserver('/fib',"
        "'example_msgs/Fibonacci'); "
        "s=srv.IsServerAvailable", (-1, 1))
    reg("rosactionclient", b_rosactionclient,
        "[client,goal] = rosactionclient(name,type)\n"
        "مشتری اکشن ROS می‌سازد.\nمثال: " + R
        + "rosactionserver('/fib','example_msgs/Fibonacci'); "
        "c=rosactionclient('/fib','example_msgs/Fibonacci'); "
        "s=c.IsServerAvailable", (-1, 2))
    reg("rosrate", b_rosrate,
        "rate = rosrate(hz)\nحلقه را با فرکانس ثابت اجرا "
        "می‌کند.\nمثال: r=rosrate(10); s=r.Period", (1, 1))
    reg("waitfor", b_waitfor,
        "waitfor(rate)\nتا تیک بعدی نرخ ROS صبر می‌کند "
        "(زمان شبیه‌سازی پیش می‌رود).\nمثال: " + R
        + "r=rosrate(4); waitfor(r); t=rostime('now'); "
        "s=t.Total>0", (1, 1))
    reg("rostime", b_rostime,
        "t = rostime('now'|sec[,nsec])\nزمان ROS را "
        "می‌دهد و با + و - کار می‌کند.\nمثال: "
        "t=rostime(2,500000000)+1; s=t.Total", (-1, 1))
    reg("rosduration", b_rosduration,
        "d = rosduration(sec[,nsec])\nمدت ROS می‌سازد.\n"
        "مثال: d=rosduration(1,500000000); s=d.Total",
        (-1, 1))
    reg("rosbag", b_rosbag,
        "bag = rosbag(file)\nفایل rosbag موجود را باز "
        "می‌کند.\nمثال: fid=fopen('/tmp/run701.bag','w'); "
        "fprintf(fid,'#ROSBAG V2.0\\n'); fclose(fid); "
        "bag=rosbag('/tmp/run701.bag'); "
        "s=bag.NumMessages>0", (1, 1))
    reg("rosdevice", b_rosdevice,
        "device = rosdevice(address[,user])\nدستگاه "
        "دوردست ROS (وصل نمی‌شود؛ شبیه‌سازی آشکار).\n"
        "مثال: d=rosdevice('192.168.1.10','ubuntu'); "
        "s=strcmp(d.DeviceAddress,'192.168.1.10')",
        (-1, 1))
    reg("rosgenmsg", b_rosgenmsg,
        "rosgenmsg(folder)\nپیام‌های سفارشی را از فایل‌های "
        ".msg پوشهٔ واقعی ثبت می‌کند.\nمثال: "
        "mkdir('/tmp/ros701msgs/custom_msgs/msg'); "
        "fid=fopen('/tmp/ros701msgs/custom_msgs/msg/"
        "Foo701.msg','w'); "
        "fprintf(fid,'float64 x\\nfloat64 y\\n'); "
        "fclose(fid); g=rosgenmsg('/tmp/ros701msgs'); "
        "m=rosmessage('custom_msgs/Foo701'); "
        "s=g.NumGenerated+numel(m.Data); rosshutdown()",
        (1, 1))
    reg("rostf", b_rostf,
        "tftree = rostf\nدرخت تبدیل tf را می‌دهد.\nمثال: "
        + R + "tf=rostf(); s=tf.NumFrames", (0, 1))

    keep("receive", b_receive,
         "گام ۷۰۱: روی مشترک ROS پیام بعدی صف را مصرف "
         "می‌کند؛ روی ورودی دیگر رفتار پیشین.\nمثال: "
         + R + "pub=rospublisher('/v','std_msgs/Float64'); "
         "sub=rossubscriber('/v','std_msgs/Float64'); "
         "m=rosmessage(pub); m.Data=7; send(pub,m); "
         "r=receive(sub); s=r.Data", (-1, 3))
    keep("readMessages", b_read_messages,
         "گام ۷۰۱: پیام‌های گزینش rosbag را می‌خواند؛ "
         "روی ورودی دیگر رفتار پیشین.\nمثال: "
         "fid=fopen('/tmp/run701.bag','w'); "
         "fprintf(fid,'#ROSBAG V2.0\\n'); fclose(fid); "
         "bag=rosbag('/tmp/run701.bag'); "
         "msgs=readMessages(bag); s=numel(msgs)>0",
         (-1, 1))
    keep("select", b_select,
         "گام ۷۰۱: زیرمجموعهٔ پیام‌های rosbag را برمی‌گزیند؛ "
         "روی ورودی دیگر رفتار پیشین.\nمثال: "
         "fid=fopen('/tmp/run701.bag','w'); "
         "fprintf(fid,'#ROSBAG V2.0\\n'); fclose(fid); "
         "bag=rosbag('/tmp/run701.bag'); "
         "sel=select(bag,'Topic','/scan'); "
         "s=sel.NumMessages>0", (-1, 1))
    keep("getTransform", b_get_transform,
         "گام ۷۰۱: تبدیل میان دو قاب tf را می‌دهد؛ روی "
         "ورودی دیگر رفتار پیشین.\nمثال: " + R
         + "tf=rostf(); "
         "t=getTransform(tf,'/map','/base_link'); "
         "s=t.Transform.Translation.X", (-1, 1))
    keep("showdetails", b_showdetails,
         "گام ۷۰۱: جزئیات پیام ROS را به متن می‌دهد؛ روی "
         "ورودی دیگر رفتار پیشین.\nمثال: "
         "m=rosmessage('geometry_msgs/Twist'); "
         "s=numel(showdetails(m))>0", (-1, 1))
    keep("get", b_get,
         "گام ۷۰۱: ویژگی زندهٔ شیء ROS و مقدار پارامتر را "
         "می‌خواند؛ روی ورودی دیگر رفتار پیشین.\nمثال: "
         + R + "sub=rossubscriber('/v','std_msgs/Float64'); "
         "s=get(sub,'BufferSize')", (-1, 1))
    keep("set", b_set,
         "گام ۷۰۱: ویژگی شیء ROS و پارامتر را با "
         "اعتبارسنجی می‌نویسد؛ روی ورودی دیگر رفتار "
         "پیشین.\nمثال: " + R
         + "sub=set(rossubscriber('/v','std_msgs/Float64'),"
         "'BufferSize',5); s=sub.BufferSize", (-1, 1))
    keep("class", b_class,
         "گام ۷۰۱: کلاس شیء ROS را می‌دهد؛ روی ورودی "
         "دیگر رفتار پیشین.\nمثال: " + R
         + "pub=rospublisher('/v','std_msgs/Float64'); "
         "s=strcmp(class(pub),'ros.Publisher')", (-1, 1))
    keep("isa", b_isa,
         "گام ۷۰۱: isa روی شیء ROS؛ روی ورودی دیگر رفتار "
         "پیشین.\nمثال: " + R
         + "pub=rospublisher('/v','std_msgs/Float64'); "
         "s=isa(pub,'handle')", (-1, 1))
    keep("isvalid", b_isvalid,
         "گام ۷۰۱: isvalid روی شیء ROS (پس از delete "
         "نادرست)؛ روی ورودی دیگر رفتار پیشین.\nمثال: "
         + R + "pub=rospublisher('/v','std_msgs/Float64'); "
         "s=isvalid(pub)", (-1, 1))
    keep("isobject", b_isobject,
         "گام ۷۰۱: isobject روی شیء ROS؛ روی ورودی دیگر "
         "رفتار پیشین.\nمثال: " + R
         + "pub=rospublisher('/v','std_msgs/Float64'); "
         "s=isobject(pub)", (-1, 1))
    keep("properties", b_properties,
         "گام ۷۰۱: ویژگی‌های شیء ROS؛ روی ورودی دیگر "
         "رفتار پیشین.\nمثال: " + R
         + "pub=rospublisher('/v','std_msgs/Float64'); "
         "s=numel(properties(pub))>0", (-1, 1))
    keep("methods", b_methods,
         "گام ۷۰۱: متدهای شیء ROS؛ روی ورودی دیگر رفتار "
         "پیشین.\nمثال: " + R
         + "sub=rossubscriber('/v','std_msgs/Float64'); "
         "s=numel(methods(sub))>0", (-1, 1))
    keep("fieldnames", b_fieldnames,
         "گام ۷۰۱: میدان‌های شیء ROS؛ روی ورودی دیگر "
         "رفتار پیشین.\nمثال: " + R
         + "pub=rospublisher('/v','std_msgs/Float64'); "
         "s=numel(fieldnames(pub))>0", (-1, 1))
    keep("delete", b_delete,
         "گام ۷۰۱: شیء ROS را حذف و tombstone می‌کند؛ روی "
         "ورودی دیگر رفتار پیشین.\nمثال: " + R
         + "pub=rospublisher('/v','std_msgs/Float64'); "
         "delete(pub); s=isvalid(pub)", (-1, 1))
    keep("reset", b_reset,
         "گام ۷۰۱: نرخ ROS را بازنشانی می‌کند؛ روی ورودی "
         "دیگر رفتار پیشین.\nمثال: r=rosrate(4); "
         "waitfor(r); reset(r); s=get(r,'TotalElapsedTime')",
         (-1, 1))

    # ---- new documented names (28) ----
    reg("has", b_has,
        "tf = has(ptree,name)\nوجود پارامتر ROS را "
        "می‌سنجد.\nمثال: " + R
        + "ptree=rosparam(); set(ptree,'/gain',3); "
        "s=has(ptree,'/gain')", (2, 1))
    reg("search", b_search,
        "name = search(ptree,substr)\nنام پارامتر ROS را "
        "می‌جوید.\nمثال: " + R
        + "ptree=rosparam(); set(ptree,'/gain',3); "
        "s=numel(search(ptree,'gain'))>0", (2, 1))
    reg("del", b_del,
        "del(ptree,name)\nپارامتر ROS را حذف می‌کند.\n"
        "مثال: " + R
        + "ptree=rosparam(); set(ptree,'/gain',3); "
        "del(ptree,'/gain'); s=has(ptree,'/gain')", (2, 1))
    reg("isServerAvailable", b_is_server_available,
        "tf = isServerAvailable(client)\nدسترس‌پذیری سرور "
        "سرویس یا اکشن را می‌دهد.\nمثال: " + R
        + "rossvcserver('/reset','std_srvs/Empty'); "
        "c=rossvcclient('/reset'); "
        "s=isServerAvailable(c)", (1, 1))
    reg("sendGoal", b_send_goal,
        "handle = sendGoal(client,goal)\nهدف اکشن را "
        "می‌فرستد و فعال نگه می‌دارد.\nمثال: " + R
        + "rosactionserver('/fib','example_msgs/Fibonacci'); "
        "c=rosactionclient('/fib','example_msgs/Fibonacci'); "
        "g=rosmessage(c); g.Data=4; h=sendGoal(c,g); "
        "s=h.GoalId", (-1, 1))
    reg("sendGoalAndWait", b_send_goal_and_wait,
        "[result,state] = sendGoalAndWait(client,goal)\n"
        "هدف اکشن را اجرا و نتیجه را می‌دهد.\nمثال: " + R
        + "rosactionserver('/fib','example_msgs/Fibonacci'); "
        "c=rosactionclient('/fib','example_msgs/Fibonacci'); "
        "g=rosmessage(c); g.Data=4; "
        "r=sendGoalAndWait(c,g); s=r.Data", (-1, 2))
    reg("cancelGoal", b_cancel_goal,
        "cancelGoal(client)\nهدف فعال اکشن را لغو "
        "می‌کند.\nمثال: " + R
        + "rosactionserver('/fib','example_msgs/Fibonacci'); "
        "c=rosactionclient('/fib','example_msgs/Fibonacci'); "
        "g=rosmessage(c); g.Data=4; sendGoal(c,g); "
        "s=cancelGoal(c)", (-1, 1))
    reg("cancelAllGoals", b_cancel_all_goals,
        "cancelAllGoals(client)\nهمهٔ هدف‌های فعال اکشن "
        "را لغو می‌کند.\nمثال: " + R
        + "rosactionserver('/fib','example_msgs/Fibonacci'); "
        "c=rosactionclient('/fib','example_msgs/Fibonacci'); "
        "g=rosmessage(c); g.Data=4; sendGoal(c,g); "
        "s=cancelAllGoals(c)", (1, 1))
    reg("waitForServer", b_wait_for_server,
        "[status,text] = waitForServer(client)\nآمادگی "
        "سرور سرویس یا اکشن را می‌دهد.\nمثال: " + R
        + "rossvcserver('/reset','std_srvs/Empty'); "
        "c=rossvcclient('/reset'); s=waitForServer(c)",
        (-1, 2))
    reg("rosaction", b_rosaction,
        "rosaction('list'|'info',name)\nاطلاعات اکشن‌های "
        "ROS را می‌دهد.\nمثال: " + R
        + "rosactionserver('/fib','example_msgs/Fibonacci'); "
        "s=numel(rosaction('list'))>=1", (-1, 1))
    reg("canTransform", b_can_transform,
        "tf = canTransform(tftree,target,source)\nوجود "
        "تبدیل tf را می‌سنجد.\nمثال: " + R
        + "tf=rostf(); "
        "s=canTransform(tf,'/map','/base_link')", (3, 1))
    reg("waitForTransform", b_wait_for_transform,
        "waitForTransform(tftree,target,source)\nتا آمدن "
        "تبدیل tf صبر می‌کند.\nمثال: " + R
        + "tf=rostf(); "
        "s=waitForTransform(tf,'/map','/base_link')",
        (3, 1))
    reg("sendTransform", b_send_transform,
        "sendTransform(tftree,tfStamped)\nتبدیل tf را "
        "ثبت می‌کند.\nمثال: " + R
        + "tf=rostf(); "
        "t=getTransform(tf,'/map','/odom'); "
        "s=sendTransform(tf,t)", (2, 1))
    reg("transform", b_transform,
        "point2 = transform(tftree,target,point)\nنقطه را "
        "به قاب مقصد می‌برد.\nمثال: " + R
        + "tf=rostf(); p=rosmessage('geometry_msgs/Point'); "
        "q=transform(tf,'/map',p); s=q.Data(1)", (3, 1))
    reg("rosbagreader", b_rosbagreader,
        "reader = rosbagreader(file)\nفایل rosbag موجود "
        "را می‌خواند.\nمثال: "
        "fid=fopen('/tmp/run701.bag','w'); "
        "fprintf(fid,'#ROSBAG V2.0\\n'); fclose(fid); "
        "bag=rosbagreader('/tmp/run701.bag'); "
        "s=bag.NumMessages>0", (1, 1))
    reg("ros2node", b_ros2node,
        "node = ros2node([name[,domainId]])\nگرهٔ ROS 2 "
        "می‌سازد (شبیه‌سازی‌شدهٔ آشکار).\nمثال: "
        "node=ros2node('/node701'); "
        "s=strcmp(node.NodeName,'/node701')", (-1, 1))
    reg("ros2publisher", b_ros2publisher,
        "pub = ros2publisher(node,topic,type)\nناشر ROS 2 "
        "می‌سازد.\nمثال: node=ros2node('/node701'); "
        "pub=ros2publisher(node,'/chatter',"
        "'std_msgs/String'); s=strcmp(pub.TopicName,"
        "'/chatter')", (-1, 1))
    reg("ros2subscriber", b_ros2subscriber,
        "sub = ros2subscriber(node,topic[,type])\nمشترک "
        "ROS 2 می‌سازد.\nمثال: node=ros2node('/node701'); "
        "sub=ros2subscriber(node,'/scan',"
        "'sensor_msgs/LaserScan'); s=sub.Depth", (-1, 1))
    reg("ros2message", b_ros2message,
        "msg = ros2message(type|pub|sub)\nپیام ROS 2 خالی "
        "می‌سازد.\nمثال: "
        "m=ros2message('geometry_msgs/Twist'); "
        "s=numel(m.Data)", (1, 1))
    reg("ros2svcclient", b_ros2svcclient,
        "client = ros2svcclient(node,name[,type])\nمشتری "
        "سرویس ROS 2 می‌سازد.\nمثال: "
        "node=ros2node('/node701'); "
        "ros2svcserver(node,'/reset','std_srvs/Empty'); "
        "c=ros2svcclient(node,'/reset'); "
        "s=c.IsServerAvailable", (-1, 2))
    reg("ros2svcserver", b_ros2svcserver,
        "server = ros2svcserver(node,name,type[,callback])\n"
        "سرور سرویس ROS 2 می‌سازد.\nمثال: "
        "node=ros2node('/node701'); "
        "srv=ros2svcserver(node,'/reset','std_srvs/Empty'); "
        "s=strcmp(srv.ServiceName,'/reset')", (-1, 1))
    reg("ros2actionclient", b_ros2actionclient,
        "client = ros2actionclient(node,name,type)\n"
        "مشتری اکشن ROS 2 می‌سازد.\nمثال: "
        "node=ros2node('/node701'); "
        "ros2actionserver(node,'/fib',"
        "'example_msgs/Fibonacci'); "
        "c=ros2actionclient(node,'/fib',"
        "'example_msgs/Fibonacci'); "
        "s=c.IsServerAvailable", (-1, 2))
    reg("ros2actionserver", b_ros2actionserver,
        "server = ros2actionserver(node,name,type)\nسرور "
        "اکشن ROS 2 می‌سازد.\nمثال: "
        "node=ros2node('/node701'); "
        "srv=ros2actionserver(node,'/fib',"
        "'example_msgs/Fibonacci'); "
        "s=srv.IsServerAvailable", (-1, 1))
    reg("ros2param", b_ros2param,
        "paramObj = ros2param(node|name)\nپارامترهای گرهٔ "
        "ROS 2 را می‌دهد.\nمثال: node=ros2node('/node701'); "
        "p=ros2param(node); set(p,'gain',3); "
        "s=get(p,'gain')", (1, 1))
    reg("ros2rate", b_ros2rate,
        "rate = ros2rate(node,hz)\nنرخ اجرای ROS 2 "
        "می‌سازد.\nمثال: node=ros2node('/node701'); "
        "r=ros2rate(node,10); s=r.Period", (2, 1))
    reg("ros2genmsg", b_ros2genmsg,
        "ros2genmsg(folder)\nپیام‌های سفارشی ROS 2 را از "
        "فایل‌های .msg ثبت می‌کند.\nمثال: "
        "mkdir('/tmp/ros701msgs/custom_msgs/msg'); "
        "fid=fopen('/tmp/ros701msgs/custom_msgs/msg/"
        "Foo701.msg','w'); "
        "fprintf(fid,'float64 x\\nfloat64 y\\n'); "
        "fclose(fid); g=ros2genmsg('/tmp/ros701msgs'); "
        "s=g.NumGenerated; rosshutdown()", (1, 1))
    reg("ros2bagreader", b_ros2bagreader,
        "reader = ros2bagreader(folder|file)\nbag ROS 2 "
        "موجود را می‌خواند.\nمثال: "
        "bag=ros2bagreader('/tmp'); "
        "s=bag.NumMessages>0", (1, 1))
    reg("rosShowDetails", b_ros_show_details,
        "rosShowDetails(msg)\nجزئیات پیام ROS را به متن "
        "می‌دهد.\nمثال: "
        "m=rosmessage('geometry_msgs/Twist'); "
        "s=numel(rosShowDetails(m))>0", (1, 1))
    return S
