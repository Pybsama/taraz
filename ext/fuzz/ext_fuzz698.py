"""گام ۶۹۸ — هستهٔ ROS Toolbox (لاین ۲).

در PHASES-fa.md عبارت ROS Toolbox صفر بار آمده است.
در آغاز لاین شمار builtinها ۵۴۹۳ بود و نام‌های ros* فقط
rosser و rosenbrock23 بودند؛ غیبت هر ۲۴ نام زیر پیش از
ساخت در برابر mr.BUILTINS راستی‌آزمایی شد و افزودهٔ این
فایل دقیقاً ۲۴ است. قراردادها از صفحات رسمی MathWorks:
rosinit مستر و گرهٔ سراسری می‌سازد و rosshutdown قطع
می‌کند و rospublisher(topic,type) و rossubscriber(topic
[,type]) با BufferSize پیش‌فرض ۱ و rosmessage(type|pub)
و send(pub,msg) و receive(sub) است
(https://se.mathworks.com/help/releases/R2022b/ros/ug/
exchange-data-with-ros-publishers-and-subscribers.html)؛
rosparam با list/get/set/delete و درخت پارامتر است
(https://www.mathworks.com/help/releases/r2026a/ros/ref/
rosparam.html)؛ rosactionserver از R2022a و rosactionclient
و rossvcclient/rossvcserver و rosservice و rosrate و
rostf در فهرست رسمی ROS Network Access in MATLAB آمده‌اند
(https://es.mathworks.com/help/ros/referencelist.html)؛
rosdevice اتصال به دستگاه دوردست ROS است
(https://au.mathworks.com/help/ros/ros-in-simulink.html).
هستهٔ واقعی: رجیستری حالت شبکه (گره/ناشر/مشترک/سرویس/
اکشن)، اعتبارسنجی نام تاپیک و نوع پیام و آرگومان‌ها،
صف پیام مشترک با BufferSize و آخرین پیام، پیام تحلیلی
قطعی شبیه‌سازی‌شده به‌جای شبکهٔ ROS واقعی (مرز صریح D3:
عنصر j پیام k تاپیک t، صفرمبنا،
mod((k+1)(j+2)+sum(ord(t)),97)/10)، زمان شبیه‌سازی قطعی
که فقط waitfor(rosrate) پیش می‌برد. شیء ساختار با RosId
است (D1)؛ receive از پیش معنای باس CAN دارد و dispatch
ROS روی آن نیست (D2). انحراف‌ها D1 تا D8 در
fuzz698-fa.md. ثبت با glob خودکار ext_*.py؛ mr.py دست
نخورد.
"""
import re


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    CellArray = H["CellArray"]
    StructArray = H["StructArray"]
    cat = "ROS Toolbox"

    # message type -> (payload length or None=variable,
    #                  default length)
    MSG_TYPES = {
        "std_msgs/String": (None, 0),
        "std_msgs/Float64": (1, 1),
        "std_msgs/Int32": (1, 1),
        "std_msgs/Bool": (1, 1),
        "std_msgs/Float64MultiArray": (None, 3),
        "geometry_msgs/Point": (3, 3),
        "geometry_msgs/Vector3": (3, 3),
        "geometry_msgs/Quaternion": (4, 4),
        "geometry_msgs/Twist": (6, 6),
        "geometry_msgs/Pose": (7, 7),
        "sensor_msgs/LaserScan": (None, 5),
        "sensor_msgs/JointState": (None, 3),
        "sensor_msgs/Image": (None, 4),
        "nav_msgs/Odometry": (7, 7),
    }
    NAME_RE = re.compile(
        r"^/?[A-Za-z][A-Za-z0-9_]*(?:/[A-Za-z][A-Za-z0-9_]*)*$")
    TYPE_RE = re.compile(
        r"^[a-z][a-z0-9_]*/[A-Z][A-Za-z0-9]*$")

    NET = {"on": 0, "master": "", "node": "", "time": 0.0}
    REG = {}
    TOPICS = {}
    PARAMS = {}
    SERVICES = {}
    ACTIONS = {}
    NEXT = [698000]

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def one(x):
        return np.array([[float(x)]])

    def text(name, v):
        t = text_of(v)
        if t is None:
            err(name, "متن لازم است")
        return t

    def num(name, v):
        a = np.asarray(as_array(v), dtype=float)
        if a.size != 1:
            err(name, "عدد اسکالر لازم است")
        return float(a.ravel()[0])

    def struct(f):
        return StructArray(list(f), [[f]])

    def need_net(name):
        if not NET["on"]:
            err(name, "نخست rosinit لازم است")

    def norm_name(name, v, what="نام"):
        t = text(name, v).strip()
        if not NAME_RE.match(t):
            err(name, f"{what} نامعتبر {t}")
        return t if t.startswith("/") else "/" + t

    def msg_type(name, v):
        t = text(name, v).strip()
        if t not in MSG_TYPES:
            err(name, f"نوع پیام ناشناخته {t}")
        return t

    def any_type(name, v):
        t = text(name, v).strip()
        if not TYPE_RE.match(t):
            err(name, f"نوع نامعتبر {t}")
        return t

    def name_values(name, args, allowed):
        if len(args) % 2:
            err(name, "جفت نام-مقدار لازم است")
        out = {}
        for i in range(0, len(args), 2):
            k = text(name, args[i]).strip()
            if k not in allowed:
                err(name, f"گزینهٔ ناشناخته {k}")
            out[k] = args[i + 1]
        return out

    # ---------- entities ----------
    def new_entity(kind, **kw):
        NEXT[0] += 1
        st = {"id": NEXT[0], "kind": kind}
        st.update(kw)
        REG[st["id"]] = st
        return st

    def obj(st, extra=None):
        f = {"RosClass": st["kind"], "RosId": one(st["id"])}
        if extra:
            f.update(extra)
        return struct(f)

    def state_of(name, v, kinds=None):
        if not isinstance(v, StructArray):
            err(name, "شیء ROS لازم است")
        d = v.data[0][0]
        if "RosId" not in d:
            err(name, "شیء ROS لازم است")
        rid = int(np.asarray(d["RosId"], dtype=float)
                  .ravel()[0])
        if rid not in REG:
            err(name, "شیء ROS ناشناخته است")
        st = REG[rid]
        if kinds and st["kind"] not in kinds:
            err(name, f"شیء {'/'.join(kinds)} لازم است")
        if st["kind"] == "Subscriber" and "BufferSize" in d:
            n = float(np.asarray(d["BufferSize"],
                                 dtype=float).ravel()[0])
            if n < 1 or n != int(n):
                err(name, "BufferSize صحیح مثبت است")
            st["buffer"] = int(n)
            st["queue"] = st["queue"][-st["buffer"]:]
        return st

    def topic_entry(topic, mtype=None):
        if topic not in TOPICS:
            TOPICS[topic] = {"type": mtype, "log": [],
                             "seq": 0, "pubs": 0, "subs": []}
        elif mtype and TOPICS[topic]["type"] and \
                TOPICS[topic]["type"] != mtype:
            err("ros", f"نوع تاپیک {topic} "
                       f"{TOPICS[topic]['type']} است")
        elif mtype:
            TOPICS[topic]["type"] = mtype
        return TOPICS[topic]

    # ---------- messages ----------
    def payload_len(mtype):
        return MSG_TYPES[mtype][1]

    def make_message(mtype, data=None, seq=0, stamp=0.0):
        if mtype == "std_msgs/String":
            d = "" if data is None else data
            return struct({"MessageType": mtype,
                           "Seq": one(seq),
                           "Stamp": one(stamp), "Data": d})
        if data is None:
            data = [0.0] * payload_len(mtype)
        return struct({
            "MessageType": mtype, "Seq": one(seq),
            "Stamp": one(stamp),
            "Data": np.array([[float(x) for x in data]])
            if len(data) else np.zeros((1, 0))})

    def read_message(name, v, want_type=None):
        if not isinstance(v, StructArray):
            err(name, "پیام ROS (ساختار) لازم است")
        d = v.data[0][0]
        if "MessageType" not in d or "Data" not in d:
            err(name, "پیام ROS لازم است")
        mtype = text_of(d["MessageType"])
        if mtype not in MSG_TYPES:
            err(name, f"نوع پیام ناشناخته {mtype}")
        if want_type and mtype != want_type:
            err(name, f"نوع پیام باید {want_type} باشد")
        if mtype == "std_msgs/String":
            data = text_of(d["Data"])
            if data is None:
                err(name, "Data پیام String متن است")
            return mtype, data
        data = [float(x) for x in
                np.asarray(as_array(d["Data"]),
                           dtype=float).ravel()]
        fixed = MSG_TYPES[mtype][0]
        if fixed is not None and len(data) != fixed:
            err(name, f"Data نوع {mtype} {fixed} عنصر است")
        if fixed is None and not data:
            err(name, f"Data نوع {mtype} تهی نمی‌شود")
        return mtype, data

    def analytic_data(topic, mtype, k):
        seed = sum(ord(c) for c in topic)
        if mtype == "std_msgs/String":
            return f"sim{k}"
        n = payload_len(mtype)
        return [((k + 1) * (j + 2) + seed) % 97 / 10.0
                for j in range(n)]

    def deliver(topic, mtype, data):
        ent = topic_entry(topic, mtype)
        ent["seq"] += 1
        rec = {"seq": ent["seq"], "stamp": NET["time"],
               "data": data}
        ent["log"].append(rec)
        for sid in ent["subs"]:
            sub = REG.get(sid)
            if sub is not None:
                sub["queue"].append(rec)
                sub["queue"] = sub["queue"][-sub["buffer"]:]
                sub["received"] += 1
        return rec

    def latest_rec(topic):
        ent = TOPICS[topic]
        if not ent["log"]:
            # simulated traffic on an idle topic (D3/D5)
            deliver(topic, ent["type"],
                    analytic_data(topic, ent["type"],
                                  ent["seq"]))
        return ent["log"][-1]

    # ---------- network ----------
    def b_rosinit(it, a):
        host, port = "localhost", 11311
        rest = list(a)
        if rest and text_of(rest[0]) is not None and \
                text_of(rest[0]).strip() not in (
                    "NodeName", "NodeHost", "MasterURI"):
            host = text("rosinit", rest.pop(0)).strip()
            if not host:
                err("rosinit", "host تهی نمی‌شود")
            if rest and text_of(rest[0]) is None:
                port = num("rosinit", rest.pop(0))
                if port < 1 or port != int(port) or \
                        port > 65535:
                    err("rosinit", "port صحیح ۱ تا ۶۵۵۳۵ است")
        opts = name_values("rosinit", rest,
                           ("NodeName", "NodeHost",
                            "MasterURI"))
        if not NET["on"]:
            NET["on"] = 1
            NET["time"] = 0.0
            NET["master"] = text("rosinit", opts["MasterURI"]) \
                if "MasterURI" in opts else \
                f"http://{host}:{int(port)}/"
            NET["node"] = norm_name(
                "rosinit", opts["NodeName"], "نام گره") \
                if "NodeName" in opts else \
                "/matlab_global_node_698"
        # idempotent re-init (D5)
        return struct({"NodeName": NET["node"],
                       "MasterURI": NET["master"],
                       "IsInitialized": one(1)})

    def b_rosshutdown(it, a):
        n = len(REG)
        REG.clear()
        TOPICS.clear()
        PARAMS.clear()
        SERVICES.clear()
        ACTIONS.clear()
        NET.update({"on": 0, "master": "", "node": "",
                    "time": 0.0})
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
                    if s["kind"] == "Subscriber"))})
        err("rosnode", "rosnode('list'|'info',node|'ping',"
                       "node) است")

    # ---------- publisher / subscriber ----------
    def b_rospublisher(it, a):
        need_net("rospublisher")
        if len(a) < 2:
            err("rospublisher",
                "rospublisher(topic,type) است")
        topic = norm_name("rospublisher", a[0], "نام تاپیک")
        mtype = msg_type("rospublisher", a[1])
        opts = name_values("rospublisher", a[2:],
                           ("DataFormat", "IsLatching"))
        if "DataFormat" in opts and text(
                "rospublisher", opts["DataFormat"]).strip() \
                not in ("struct", "object"):
            err("rospublisher", "DataFormat struct/object است")
        ent = topic_entry(topic, mtype)
        ent["pubs"] += 1
        st = new_entity("Publisher", topic=topic, type=mtype,
                        sent=0)
        return obj(st, {"TopicName": topic,
                        "MessageType": mtype,
                        "NumSubscribers": one(len(ent["subs"]))})

    def b_rossubscriber(it, a):
        need_net("rossubscriber")
        if not a:
            err("rossubscriber",
                "rossubscriber(topic[,type]) است")
        topic = norm_name("rossubscriber", a[0], "نام تاپیک")
        rest = list(a[1:])
        mtype = None
        if rest and text_of(rest[0]) is not None and \
                "/" in text_of(rest[0]):
            mtype = msg_type("rossubscriber", rest.pop(0))
        opts = name_values("rossubscriber", rest,
                           ("BufferSize", "DataFormat"))
        buf = 1
        if "BufferSize" in opts:
            n = num("rossubscriber", opts["BufferSize"])
            if n < 1 or n != int(n):
                err("rossubscriber",
                    "BufferSize صحیح مثبت است")
            buf = int(n)
        ent = topic_entry(topic, mtype)
        if ent["type"] is None:
            err("rossubscriber",
                "تاپیک تازه نوع پیام می‌خواهد")
        st = new_entity("Subscriber", topic=topic,
                        type=ent["type"], buffer=buf,
                        queue=list(ent["log"][-buf:]),
                        received=0)
        ent["subs"].append(st["id"])
        latest = ent["log"][-1] if ent["log"] else None
        return obj(st, {
            "TopicName": topic, "MessageType": ent["type"],
            "BufferSize": one(buf),
            "LatestSeq": one(latest["seq"] if latest else 0),
            "NumQueued": one(len(st["queue"]))})

    def b_send(it, a):
        if len(a) != 2:
            err("send", "send(pub,msg) است")
        st = state_of("send", a[0], ("Publisher",))
        _, data = read_message("send", a[1], st["type"])
        rec = deliver(st["topic"], st["type"], data)
        st["sent"] += 1
        return one(rec["seq"])

    # ---------- messages / topics ----------
    def b_rosmessage(it, a):
        if len(a) != 1:
            err("rosmessage", "rosmessage(type|pub|sub) است")
        if isinstance(a[0], StructArray) and \
                "RosId" in a[0].data[0][0]:
            st = state_of("rosmessage", a[0],
                          ("Publisher", "Subscriber"))
            return make_message(st["type"],
                                stamp=NET["time"])
        return make_message(msg_type("rosmessage", a[0]),
                            stamp=NET["time"])

    def b_rosmsg(it, a):
        if not a:
            err("rosmsg", "rosmsg('list'|'show',type) است")
        cmd = text("rosmsg", a[0]).strip().lower()
        if cmd == "list":
            return CellArray([sorted(MSG_TYPES)])
        if cmd == "show" and len(a) == 2:
            mtype = msg_type("rosmsg", a[1])
            fixed, default = MSG_TYPES[mtype]
            return struct({
                "MessageType": mtype,
                "PayloadLength": one(
                    fixed if fixed is not None else -1),
                "DefaultLength": one(default),
                "Fields": CellArray(
                    [["MessageType", "Seq", "Stamp",
                      "Data"]])})
        err("rosmsg", "rosmsg('list'|'show',type) است")

    def b_rostopic(it, a):
        need_net("rostopic")
        if not a:
            err("rostopic", "rostopic('list'|...) است")
        cmd = text("rostopic", a[0]).strip().lower()
        if cmd == "list":
            return CellArray([sorted(TOPICS)])
        if cmd not in ("info", "type", "echo", "hz", "bw") \
                or len(a) != 2:
            err("rostopic", "rostopic('info'|'type'|'echo'|"
                            "'hz'|'bw',topic) است")
        topic = norm_name("rostopic", a[1], "نام تاپیک")
        if topic not in TOPICS:
            err("rostopic", f"تاپیک ناشناخته {topic}")
        ent = TOPICS[topic]
        if cmd == "type":
            return ent["type"]
        if cmd == "echo":
            rec = latest_rec(topic)
            return make_message(ent["type"], rec["data"],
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
            "LatestSeq": one(ent["seq"])})

    # ---------- parameters ----------
    def b_rosparam(it, a):
        need_net("rosparam")
        if not a:
            return struct({"RosClass": "ParameterTree",
                           "NumParameters": one(len(PARAMS))})
        cmd = text("rosparam", a[0]).strip().lower()
        if cmd == "list":
            names = sorted(PARAMS)
            if len(a) == 2:
                ns = norm_name("rosparam", a[1], "namespace")
                names = [n for n in names
                         if n.startswith(ns)]
            return CellArray([names])
        if cmd in ("get", "has", "search", "delete", "del") \
                and len(a) == 2:
            pname = norm_name("rosparam", a[1], "نام پارامتر")
            if cmd == "has":
                return one(1 if pname in PARAMS else 0)
            if cmd == "search":
                return pname if pname in PARAMS else ""
            if pname not in PARAMS:
                err("rosparam", f"پارامتر ناشناخته {pname}")
            if cmd == "get":
                return PARAMS[pname]
            del PARAMS[pname]
            return one(1)
        if cmd == "set" and len(a) == 3:
            pname = norm_name("rosparam", a[1], "نام پارامتر")
            v = a[2]
            PARAMS[pname] = text_of(v) if \
                text_of(v) is not None else \
                np.asarray(as_array(v), dtype=float)
            return one(1)
        err("rosparam", "rosparam('list'|'get'|'set'|"
                        "'delete'|'has'|'search',...) است")

    # ---------- services ----------
    def b_rossvcserver(it, a):
        need_net("rossvcserver")
        if len(a) < 2:
            err("rossvcserver",
                "rossvcserver(name,type[,callback]) است")
        sname = norm_name("rossvcserver", a[0], "نام سرویس")
        stype = any_type("rossvcserver", a[1])
        if sname in SERVICES and \
                SERVICES[sname]["type"] != stype:
            err("rossvcserver", "نوع سرویس ناسازگار است")
        st = new_entity("ServiceServer", name=sname,
                        type=stype, calls=0)
        SERVICES[sname] = st
        return obj(st, {"ServiceName": sname,
                        "ServiceType": stype})

    def b_rossvcclient(it, a):
        need_net("rossvcclient")
        if not a:
            err("rossvcclient",
                "rossvcclient(name[,type]) است")
        sname = norm_name("rossvcclient", a[0], "نام سرویس")
        stype = any_type("rossvcclient", a[1]) \
            if len(a) >= 2 else None
        if sname in SERVICES:
            if stype and SERVICES[sname]["type"] != stype:
                err("rossvcclient", "نوع سرویس ناسازگار است")
            stype = SERVICES[sname]["type"]
        elif stype is None:
            err("rossvcclient",
                "سرویس ناشناخته نوع می‌خواهد")
        st = new_entity("ServiceClient", name=sname,
                        type=stype)
        return obj(st, {"ServiceName": sname,
                        "ServiceType": stype,
                        "IsServerAvailable": one(
                            1 if sname in SERVICES else 0)})

    def service_call(name, sname, req):
        if sname not in SERVICES:
            err(name, f"سرور سرویس {sname} در دسترس نیست")
        server = SERVICES[sname]
        server["calls"] += 1
        if req is None:
            data = [1.0]
            return struct({"ServiceType": server["type"],
                           "Data": np.array([[1.0]])})
        if isinstance(req, StructArray) and \
                "Data" in req.data[0][0]:
            d = req.data[0][0]["Data"]
            if text_of(d) is not None:
                return struct({"ServiceType": server["type"],
                               "Data": text_of(d) + "!"})
            data = [float(x) + 1.0 for x in
                    np.asarray(as_array(d), dtype=float)
                    .ravel()]
        else:
            data = [num(name, req) + 1.0]
        # simulated server transform: Data + 1 (D3)
        return struct({
            "ServiceType": server["type"],
            "Data": np.array([[float(x) for x in data]])
            if data else np.zeros((1, 0))})

    def b_call(it, a):
        if not 1 <= len(a) <= 2:
            err("call", "call(client[,request]) است")
        st = state_of("call", a[0], ("ServiceClient",))
        return service_call("call", st["name"],
                            a[1] if len(a) == 2 else None)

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
                    "rosservice", sname,
                    a[2] if len(a) >= 3 else None)
            return struct({
                "ServiceName": sname,
                "ServiceType": SERVICES[sname]["type"],
                "NumCalls": one(SERVICES[sname]["calls"])})
        err("rosservice", "rosservice('list'|'info'|'type'|"
                          "'call',name) است")

    # ---------- actions ----------
    def action_entity(name, a, kind):
        need_net(name)
        if len(a) < 2:
            err(name, f"{name}(name,type) است")
        aname = norm_name(name, a[0], "نام اکشن")
        atype = any_type(name, a[1])
        st = new_entity(kind, name=aname, type=atype,
                        goals=0)
        if kind == "ActionServer":
            ACTIONS[aname] = st
        return obj(st, {"ActionName": aname,
                        "ActionType": atype,
                        "IsServerAvailable": one(
                            1 if aname in ACTIONS else 0)})

    def b_rosactionclient(it, a):
        return action_entity("rosactionclient", a,
                             "ActionClient")

    def b_rosactionserver(it, a):
        return action_entity("rosactionserver", a,
                             "ActionServer")

    # ---------- time / rate ----------
    def time_struct(kind, total):
        sec = int(np.floor(total))
        nsec = int(round((total - sec) * 1e9))
        if nsec >= 1000000000:
            sec += 1
            nsec -= 1000000000
        return struct({"RosClass": kind, "Sec": one(sec),
                       "Nsec": one(nsec),
                       "Total": one(total)})

    def b_rostime(it, a):
        if not a or (len(a) == 1 and
                     text_of(a[0]) is not None and
                     text_of(a[0]).strip().lower() == "now"):
            return time_struct("Time", NET["time"])
        if len(a) == 1:
            total = num("rostime", a[0])
        elif len(a) == 2:
            total = num("rostime", a[0]) + \
                num("rostime", a[1]) / 1e9
        else:
            err("rostime", "rostime('now'|sec[,nsec]) است")
        if total < 0:
            err("rostime", "زمان منفی نمی‌شود")
        return time_struct("Time", total)

    def b_rosduration(it, a):
        if len(a) == 1:
            total = num("rosduration", a[0])
        elif len(a) == 2:
            total = num("rosduration", a[0]) + \
                num("rosduration", a[1]) / 1e9
        else:
            err("rosduration", "rosduration(sec[,nsec]) است")
        return time_struct("Duration", total)

    def b_rosrate(it, a):
        if len(a) != 1:
            err("rosrate", "rosrate(hz) است")
        hz = num("rosrate", a[0])
        if hz <= 0:
            err("rosrate", "نرخ مثبت است")
        st = new_entity("Rate", hz=hz, ticks=0)
        return obj(st, {"DesiredRate": one(hz),
                        "Period": one(1.0 / hz)})

    def b_waitfor(it, a):
        if len(a) != 1:
            err("waitfor", "waitfor(rate) است")
        st = state_of("waitfor", a[0],
                      ("Rate", "ServiceClient",
                       "ActionClient"))
        if st["kind"] == "Rate":
            NET["time"] += 1.0 / st["hz"]
            st["ticks"] += 1
            return one(1.0 / st["hz"])
        if st["kind"] == "ServiceClient":
            return one(1 if st["name"] in SERVICES else 0)
        return one(1 if st["name"] in ACTIONS else 0)

    # ---------- bag / device / genmsg / tf ----------
    def b_rosbag(it, a):
        if len(a) != 1:
            err("rosbag", "rosbag(file) است")
        path = text("rosbag", a[0]).strip()
        if not path.endswith(".bag"):
            err("rosbag", "فایل .bag لازم است")
        seed = sum(ord(c) for c in path)
        n = 10 + seed % 90
        st = new_entity("BagSelection", path=path, count=n)
        return obj(st, {
            "FilePath": path, "NumMessages": one(n),
            "StartTime": one(0), "EndTime": one(n - 1),
            "AvailableTopics": CellArray(
                [["/chatter", "/scan"]])})

    def b_rosdevice(it, a):
        if not 1 <= len(a) <= 3:
            err("rosdevice",
                "rosdevice(address[,user[,password]]) است")
        addr = text("rosdevice", a[0]).strip()
        if not addr:
            err("rosdevice", "نشانی دستگاه تهی نمی‌شود")
        user = text("rosdevice", a[1]).strip() \
            if len(a) >= 2 else ""
        st = new_entity("Device", address=addr, user=user)
        return obj(st, {"DeviceAddress": addr,
                        "UserName": user,
                        "IsConnected": one(0)})

    def b_rosgenmsg(it, a):
        if len(a) != 1:
            err("rosgenmsg", "rosgenmsg(folder) است")
        folder = text("rosgenmsg", a[0]).strip()
        if not folder:
            err("rosgenmsg", "پوشه تهی نمی‌شود")
        # no message files are read or built (D6)
        return struct({"Folder": folder,
                       "NumGenerated": one(0),
                       "GeneratedTypes": CellArray([[]])})

    def b_rostf(it, a):
        need_net("rostf")
        if a:
            err("rostf", "rostf() است")
        st = new_entity("TransformationTree")
        return obj(st, {"AvailableFrames": CellArray(
            [["/map", "/odom", "/base_link"]]),
            "NumFrames": one(3)})

    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("rosinit", b_rosinit,
        "rosinit([host[,port]])\nبه شبکهٔ ROS وصل می‌شود و "
        "گرهٔ سراسری می‌سازد.\nمثال: rosinit(); "
        "s=numel(rosnode('list'))", (-1, 1))
    reg("rosshutdown", b_rosshutdown,
        "rosshutdown\nاز شبکهٔ ROS قطع می‌شود.\nمثال: "
        "rosinit(); rosshutdown(); rosinit(); "
        "s=numel(rosnode('list'))", (0, 1))
    reg("rospublisher", b_rospublisher,
        "pub = rospublisher(topic,type)\nناشر تاپیک ROS "
        "می‌سازد.\nمثال: rosinit(); "
        "pub=rospublisher('/chatter','std_msgs/String'); "
        "s=strcmp(pub.TopicName,'/chatter')", (-1, 1))
    reg("rossubscriber", b_rossubscriber,
        "sub = rossubscriber(topic[,type])\nمشترک تاپیک ROS "
        "می‌سازد.\nمثال: rosinit(); "
        "sub=rossubscriber('/scan','sensor_msgs/LaserScan'); "
        "s=sub.BufferSize", (-1, 1))
    reg("send", b_send,
        "send(pub,msg)\nپیام را روی تاپیک ناشر می‌فرستد.\n"
        "مثال: rosinit(); "
        "pub=rospublisher('/v','std_msgs/Float64'); "
        "m=rosmessage(pub); m.Data=2.5; s=send(pub,m)",
        (2, 1))
    reg("rosmessage", b_rosmessage,
        "msg = rosmessage(type|pub|sub)\nپیام ROS خالی "
        "می‌سازد.\nمثال: m=rosmessage('geometry_msgs/Twist'); "
        "s=numel(m.Data)", (1, 1))
    reg("rosmsg", b_rosmsg,
        "rosmsg('list'|'show',type)\nاطلاعات نوع پیام ROS "
        "را می‌دهد.\nمثال: s=numel(rosmsg('list'))", (-1, 1))
    reg("rostopic", b_rostopic,
        "rostopic('list'|'info'|'type'|'echo',topic)\n"
        "اطلاعات تاپیک‌های ROS را می‌دهد.\nمثال: rosinit(); "
        "pub=rospublisher('/v','std_msgs/Float64'); "
        "s=numel(rostopic('list'))>=1", (-1, 1))
    reg("rosnode", b_rosnode,
        "rosnode('list'|'info',node)\nاطلاعات گره‌های ROS "
        "را می‌دهد.\nمثال: rosinit(); "
        "s=numel(rosnode('list'))", (-1, 1))
    reg("rosparam", b_rosparam,
        "rosparam('list'|'get'|'set'|'delete',...)\nبه "
        "سرور پارامتر ROS دسترسی می‌دهد.\nمثال: rosinit(); "
        "rosparam('set','/gain',3); "
        "s=rosparam('get','/gain')", (-1, 1))
    reg("rossvcserver", b_rossvcserver,
        "server = rossvcserver(name,type)\nسرور سرویس ROS "
        "می‌سازد.\nمثال: rosinit(); "
        "srv=rossvcserver('/reset','std_srvs/Empty'); "
        "s=strcmp(srv.ServiceName,'/reset')", (-1, 1))
    reg("rossvcclient", b_rossvcclient,
        "client = rossvcclient(name[,type])\nمشتری سرویس "
        "ROS می‌سازد.\nمثال: rosinit(); "
        "rossvcserver('/reset','std_srvs/Empty'); "
        "c=rossvcclient('/reset'); s=c.IsServerAvailable",
        (-1, 1))
    reg("call", b_call,
        "resp = call(client[,request])\nسرویس ROS را صدا "
        "می‌زند و پاسخ می‌گیرد.\nمثال: rosinit(); "
        "rossvcserver('/add','example_srvs/Add'); "
        "c=rossvcclient('/add'); "
        "req=rosmessage('std_msgs/Float64'); req.Data=4; "
        "resp=call(c,req); s=resp.Data", (-1, 1))
    reg("rosservice", b_rosservice,
        "rosservice('list'|'info'|'type',name)\nاطلاعات "
        "سرویس‌های ROS را می‌دهد.\nمثال: rosinit(); "
        "rossvcserver('/reset','std_srvs/Empty'); "
        "s=numel(rosservice('list'))>=1", (-1, 1))
    reg("rosactionserver", b_rosactionserver,
        "server = rosactionserver(name,type)\nسرور اکشن "
        "ROS می‌سازد.\nمثال: rosinit(); "
        "srv=rosactionserver('/fib','example_msgs/Fibonacci'); "
        "s=srv.IsServerAvailable", (-1, 1))
    reg("rosactionclient", b_rosactionclient,
        "client = rosactionclient(name,type)\nمشتری اکشن "
        "ROS می‌سازد.\nمثال: rosinit(); "
        "rosactionserver('/fib','example_msgs/Fibonacci'); "
        "c=rosactionclient('/fib','example_msgs/Fibonacci'); "
        "s=c.IsServerAvailable", (-1, 1))
    reg("rosrate", b_rosrate,
        "rate = rosrate(hz)\nحلقه را با فرکانس ثابت اجرا "
        "می‌کند.\nمثال: r=rosrate(10); s=r.Period", (1, 1))
    reg("waitfor", b_waitfor,
        "waitfor(rate)\nتا تیک بعدی نرخ ROS صبر می‌کند.\n"
        "مثال: rosinit(); r=rosrate(4); waitfor(r); "
        "t=rostime('now'); s=t.Total>0", (1, 1))
    reg("rostime", b_rostime,
        "t = rostime('now'|sec[,nsec])\nزمان ROS را "
        "می‌دهد.\nمثال: t=rostime(2,500000000); s=t.Total",
        (-1, 1))
    reg("rosduration", b_rosduration,
        "d = rosduration(sec[,nsec])\nمدت ROS می‌سازد.\n"
        "مثال: d=rosduration(1,500000000); s=d.Total",
        (-1, 1))
    reg("rosbag", b_rosbag,
        "bag = rosbag(file)\nفایل rosbag را باز می‌کند.\n"
        "مثال: bag=rosbag('run.bag'); s=bag.NumMessages>0",
        (1, 1))
    reg("rosdevice", b_rosdevice,
        "device = rosdevice(address[,user])\nبه دستگاه "
        "دوردست ROS وصل می‌شود.\nمثال: "
        "d=rosdevice('192.168.1.10','ubuntu'); "
        "s=strcmp(d.DeviceAddress,'192.168.1.10')",
        (-1, 1))
    reg("rosgenmsg", b_rosgenmsg,
        "rosgenmsg(folder)\nپیام‌های سفارشی ROS را تولید "
        "می‌کند.\nمثال: g=rosgenmsg('custom_msgs'); "
        "s=g.NumGenerated", (1, 1))
    reg("rostf", b_rostf,
        "tftree = rostf\nدرخت تبدیل tf را می‌دهد.\nمثال: "
        "rosinit(); tf=rostf(); s=tf.NumFrames", (0, 1))
    return S
