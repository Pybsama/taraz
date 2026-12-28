"""گام ۷۳۰ — هستهٔ OPC (Industrial Communication Toolbox، لاین ۲).

نامزدها با grep در PHASES-fa.md سنجیده شدند: OPC و
ThingSpeak و Video و Industrial Communication هر چهار صفر
اشاره داشتند. ThingSpeak در سند رسمی MathWorks فقط چند نام
ساده دارد (thingSpeakRead و thingSpeakWrite و مانند آن‌ها،
کمتر از بیست) و ماندهٔ Video نیز نام سادهٔ مستند کافی
نمی‌دهد (VideoReader و VideoWriter و نام‌های نقطه‌دار
vision.* که به BUILTINS نمی‌رسند)، پس هر دو صادقانه رد
شدند و OPC برگزیده شد. غیبت هر ۵۵ نام زیر پیش از ساخت در
برابر mr.BUILTINS راستی‌آزمایی شد (جمع کل هنگام بررسی
۵۷۸۶ بود و با لاین‌های موازی در حرکت است؛ افزودهٔ این
فایل دقیقاً ۵۵ است). قراردادها از صفحه‌های رسمی MathWorks
Industrial Communication Toolbox خوانده شد: opcserverinfo
با فیلدهای Host و ServerID و ServerDescription و
OPCSpecification و ObjectConstructor، opcda با host و
ServerID و addgroup و additem و serveritems با wildcard و
serveritemprops و clonegroup با مثال مستند Dummy.Server،
opchdaserverinfo و opchda و readRaw و readModified و
readAtTime و readProcessed و readItemAttributes و
getDescription با مثال مستند TIMEAVERAGE با ID چهار و
شش شرح aggregate، opcuaserverinfo و findDescription و
opcua با host و port و Status و ServerState و Timeout ده
و opcuanode با index و identifier و findNodeByName با
'-once' و '-partial' و readValue با [value,timestamp,
quality] و writeValue و readHistory با بازهٔ [start,end)
و isGood و isRaw و isInterpolated و کیفیت HDA با بیت‌های
RAW و INTERPOLATED و CALCULATED و QQSSSSLL. سرور واقعی
OPC نیست: فضای نام شبیه‌سازی‌شدهٔ درون‌حافظه‌ای با نام‌های
مثال مستند (Random.Real8 و Saw-toothed Waves.Real8 و
Triangle Waves.Real8 و Bucket Brigade.Real8 و
StaticData.DoubleDataItem) و سیگنال تحلیلی و رجیستر
نوشتنی و تاریخچهٔ نوشتن است؛ مرزها در fuzz730-fa.md با
D1 تا D8 ثبت است. نام‌های نقطه‌دار opc.ua.* و opc.hda.*
ساخته نشدند و نام موجودی override نمی‌شود (connect و
disconnect و read و write از آنِ جعبه‌ابزارهای دیگرند؛
D1). سیم‌کشی با glob خودکار ext_*.py در mr.py است؛
mr.py دست نخورد و وابستگی تازه‌ای افزوده نشد.
"""

import fnmatch
import math
import time


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "Industrial Communication Toolbox"

    # registry: structs are value snapshots carrying an ID;
    # live state (clients, groups, items, values, history)
    # sits here so a compat lane can wrap connect/read/write
    S = {"objs": {}, "next": 1, "values": {}}

    Q_GOOD = 192            # major quality 3 << 6
    Q_UNCERTAIN = 64        # major quality 1 << 6
    Q_BAD = 0
    Q_INTERPOLATED = 0x00020000
    Q_RAW = 0x00040000
    Q_CALCULATED = 0x00080000

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def need(name, a, lo, hi=None):
        if len(a) < lo or (hi is not None and len(a) > hi):
            err(name, "شمار ورودی نادرست است")

    def sc(x):
        return np.array([[float(x)]])

    def lg(x):
        return np.array([[bool(x)]])

    def col(vals):
        return np.asarray(vals, dtype=float).reshape(-1, 1) \
            if len(vals) else np.empty((0, 1))

    def empty():
        return np.empty((0, 0))

    def now_dn():
        # MATLAB datenum: days since 0000-01-01 (proleptic,
        # datenum(1970,1,1) = 719529)
        return time.time() / 86400.0 + 719529.0

    def num(name, v, what):
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} عددی لازم است")
        return a

    def scalar(name, v, what):
        a = num(name, v, what)
        if a.size != 1 or not np.isfinite(a.ravel()[0]):
            err(name, f"{what} اسکالر متناهی باشد")
        return float(a.ravel()[0])

    def is_struct(v):
        return isinstance(v, StructArray)

    def cell_items(v):
        if isinstance(v, CellArray):
            return [v.data[i][j] for i in range(v.shape[0])
                    for j in range(v.shape[1])]
        return None

    def cell_of(items):
        return CellArray([list(items)]) if items \
            else CellArray([])

    def cell_col(items):
        return CellArray([[x] for x in items]) if items \
            else CellArray([])

    def texts(name, v, what):
        t = text_of(v)
        if t is not None:
            return [t]
        items = cell_items(v)
        if items is not None and all(
                text_of(x) is not None for x in items):
            return [text_of(x) for x in items]
        err(name, f"{what} متن یا سلول متن باشد")

    def struct(fields, d):
        return StructArray(fields, [[d]])

    def struct_array(fields, dicts):
        return StructArray(fields, [list(dicts)]) if dicts \
            else StructArray(fields, [[]])

    def new_id():
        i = S["next"]
        S["next"] += 1
        return i

    def rec_of(v):
        if is_struct(v) and v.size == 1 and "ID" in v.fields:
            try:
                i = int(np.asarray(v.data[0][0]["ID"],
                                   dtype=float).ravel()[0])
            except Exception:
                return None
            return S["objs"].get(i)
        return None

    def need_rec(name, v, kinds, what):
        r = rec_of(v)
        if r is None or r["kind"] not in kinds:
            err(name, f"{what} لازم است")
        return r

    # ---------- simulated namespace ----------
    def _frac(x):
        return x - math.floor(x)

    def _tri(t):
        p = _frac(t * 86400.0 / 60.0)
        return 1.0 - 4.0 * abs(p - 0.5)

    def _saw(t):
        return 2.0 * _frac(t * 86400.0 / 60.0) - 1.0

    def _sine(t):
        return math.sin(2.0 * math.pi * t * 86400.0 / 60.0)

    def _rand(t):
        s = math.floor(t * 86400.0)
        return 2.0 * _frac(math.sin(s) * 43758.5453) - 1.0

    # itemID -> (datatype, writable, analytic fn or None,
    #            initial register value)
    ITEMS = {
        "Random.Real8": ("double", False, _rand, 0.0),
        "Saw-toothed Waves.Real8": ("double", False, _saw, 0.0),
        "Triangle Waves.Real8": ("double", False, _tri, 0.0),
        "Triangle Waves.UInt2": (
            "uint16", False,
            lambda t: round((_tri(t) + 1.0) / 2.0 * 65535.0),
            0.0),
        "Simulation.Sinusoid": ("double", False, _sine, 0.0),
        "Sinusoid": ("double", False, _sine, 0.0),
        "Bucket Brigade.Real8": ("double", True, None, 0.0),
        "Bucket Brigade.Int2": ("int16", True, None, 0.0),
        "Bucket Brigade.String": ("char", True, None, ""),
        "StaticData.DoubleDataItem": ("double", True, None, 0.0),
        "StaticData.FloatDataItem": ("single", True, None, 0.0),
        "StaticData.Int16DataItem": ("int16", True, None, 0.0),
    }

    def value_state(item_id):
        st = S["values"].get(item_id)
        if st is None:
            init = ITEMS[item_id][3] if item_id in ITEMS else 0.0
            st = {"value": init, "ts": now_dn(),
                  "history": [], "modified": []}
            S["values"][item_id] = st
        return st

    def current_value(item_id, t=None):
        """(value, quality) at datenum t (default now)."""
        if t is None:
            t = now_dn()
        spec = ITEMS.get(item_id)
        if spec is None:
            return empty(), Q_BAD
        if spec[2] is not None:
            return float(spec[2](t)), Q_GOOD | Q_RAW
        st = value_state(item_id)
        return st["value"], Q_GOOD | Q_RAW

    def convert(name, item_id, v):
        dtype = ITEMS[item_id][0]
        if dtype == "char":
            t = text_of(v)
            if t is None:
                err(name, "مقدار متنی لازم است")
            return t
        x = scalar(name, v, "مقدار")
        if dtype == "int16":
            return float(min(32767, max(-32768, round(x))))
        if dtype == "uint16":
            return float(min(65535, max(0, round(x))))
        if dtype == "single":
            return float(np.float32(x))
        return x

    def write_item(name, item_id, v):
        spec = ITEMS.get(item_id)
        if spec is None:
            err(name, f"آیتم '{item_id}' در فضای نام نیست")
        if not spec[1]:
            err(name, f"آیتم '{item_id}' نوشتنی نیست")
        val = convert(name, item_id, v)
        st = value_state(item_id)
        t = now_dn()
        st["value"] = val
        st["ts"] = t
        st["history"].append((t, val))
        st["modified"].append((t, val))
        return val

    def samples(item_id, t0, t1, end_inclusive=False):
        """Raw (ts, value, quality) samples in [t0, t1)."""
        spec = ITEMS.get(item_id)
        if spec is None:
            return []
        out = []
        if spec[2] is not None:
            span = t1 - t0
            step = max(1.0 / 86400.0, span / 10000.0)
            k = 0
            while True:
                t = t0 + k * step
                if t > t1 or (t == t1 and not end_inclusive):
                    break
                if t >= t1 and not end_inclusive:
                    break
                out.append((t, float(spec[2](t)),
                            Q_GOOD | Q_RAW))
                k += 1
                if k > 10001:
                    break
            return out
        st = value_state(item_id)
        for t, v in st["history"]:
            if t0 <= t < t1 or (end_inclusive and t == t1):
                out.append((t, v, Q_GOOD | Q_RAW))
        return out

    def value_at(item_id, t):
        """Interpolated (value, quality) at exact time t."""
        spec = ITEMS.get(item_id)
        if spec is None:
            return float("nan"), Q_BAD
        if spec[2] is not None:
            on_grid = abs(t * 86400.0
                          - round(t * 86400.0)) < 1e-6
            q = Q_GOOD | (Q_RAW if on_grid else Q_INTERPOLATED)
            return float(spec[2](t)), q
        st = value_state(item_id)
        hist = st["history"]
        if not hist or t < hist[0][0]:
            return st["value"] if not hist else ITEMS[item_id][3], \
                Q_UNCERTAIN | Q_INTERPOLATED
        if t >= hist[-1][0]:
            return hist[-1][1], Q_GOOD | Q_INTERPOLATED
        for (ta, va), (tb, vb) in zip(hist, hist[1:]):
            if ta <= t <= tb:
                if tb == ta:
                    return vb, Q_GOOD | Q_RAW
                w = (t - ta) / (tb - ta)
                if isinstance(va, str) or isinstance(vb, str):
                    return va, Q_GOOD | Q_INTERPOLATED
                return va + w * (vb - va), \
                    Q_GOOD | Q_INTERPOLATED
        return hist[-1][1], Q_GOOD | Q_INTERPOLATED

    DATA_F = ["ItemID", "Value", "TimeStamp", "Quality"]

    def data_struct(item_id, rows):
        vals = [r[1] for r in rows]
        if vals and isinstance(vals[0], str):
            v = cell_col(vals)
        else:
            v = col([float(x) for x in vals])
        return {"ItemID": item_id, "Value": v,
                "TimeStamp": col([r[0] for r in rows]),
                "Quality": col([float(r[2]) for r in rows])}

    def data_array(item_ids, rows_per_item):
        return struct_array(DATA_F, [
            data_struct(i, r)
            for i, r in zip(item_ids, rows_per_item)])

    def parse_data(name, v):
        if not is_struct(v) or "TimeStamp" not in v.fields:
            err(name, "شیء دادهٔ OPC لازم است")
        out = []
        for i in range(v.shape[0]):
            for j in range(v.shape[1]):
                d = v.data[i][j]
                ts = np.asarray(d["TimeStamp"], dtype=float) \
                    .ravel()
                out.append((d.get("ItemID", ""), ts))
        return out

    # ---------- server discovery ----------
    DA_SERVERS = [
        ("Matrikon.OPC.Simulation.1",
         "Matrikon OPC Simulation Server (simulated)"),
        ("Taraz.OPC.Simulation.1",
         "Taraz simulated OPC DA server"),
    ]
    HDA_SERVERS = [
        ("Matrikon.OPC.Simulation.1", "HDA1",
         "Matrikon OPC Simulation Server (simulated)"),
        ("Taraz.OPC.Simulation.1", "HDA1",
         "Taraz simulated OPC HDA server"),
    ]
    UA_SERVERS = [
        ("SimulationServer", 53530,
         "Prosys OPC UA Simulation Server (simulated)"),
        ("TarazUaServer", 4840,
         "Taraz simulated OPC UA server"),
    ]

    def host_arg(name, a, default="localhost"):
        if not a:
            return default
        t = text_of(a[0])
        if t is None:
            err(name, "نام میزبان متن باشد")
        return t

    def is_local(host):
        return host.lower() in ("localhost", "127.0.0.1", "")

    def opcserverinfo(it, a):
        need("opcserverinfo", a, 0, 1)
        host = host_arg("opcserverinfo", a)
        if not is_local(host):
            return struct(
                ["Host", "ServerID", "ServerDescription",
                 "OPCSpecification", "ObjectConstructor"],
                {"Host": host, "ServerID": CellArray([]),
                 "ServerDescription": CellArray([]),
                 "OPCSpecification": CellArray([]),
                 "ObjectConstructor": CellArray([])})
        return struct(
            ["Host", "ServerID", "ServerDescription",
             "OPCSpecification", "ObjectConstructor"],
            {"Host": host,
             "ServerID": cell_of([s[0] for s in DA_SERVERS]),
             "ServerDescription":
                 cell_of([s[1] for s in DA_SERVERS]),
             "OPCSpecification":
                 cell_of(["DA2"] * len(DA_SERVERS)),
             "ObjectConstructor": cell_of([
                 f"opcda('{host}','{s[0]}')"
                 for s in DA_SERVERS])})

    HDA_INFO_F = ["Host", "ServerID", "HDASpecification",
                  "Description"]

    def opchdaserverinfo(it, a):
        need("opchdaserverinfo", a, 0, 1)
        host = host_arg("opchdaserverinfo", a)
        if not is_local(host):
            return struct_array(HDA_INFO_F, [])
        return struct_array(HDA_INFO_F, [
            {"Host": host, "ServerID": s[0],
             "HDASpecification": s[1], "Description": s[2]}
            for s in HDA_SERVERS])

    UA_INFO_F = ["Name", "Hostname", "Port", "Description"]

    def opcuaserverinfo(it, a):
        need("opcuaserverinfo", a, 0, 1)
        host = host_arg("opcuaserverinfo", a)
        if not is_local(host):
            return struct_array(UA_INFO_F, [])
        return struct_array(UA_INFO_F, [
            {"Name": s[0], "Hostname": host, "Port": sc(s[1]),
             "Description": s[2]} for s in UA_SERVERS])

    def find_description(it, a):
        need("findDescription", a, 2, 2)
        info, pat = a
        t = text_of(pat)
        if t is None or not is_struct(info) \
                or "Description" not in info.fields:
            err("findDescription",
                "findDescription(serverInfo,text) است")
        fields = info.fields
        keep = []
        for i in range(info.shape[0]):
            for j in range(info.shape[1]):
                d = info.data[i][j]
                if t.lower() in str(d["Description"]).lower():
                    keep.append(d)
        return struct_array(fields, keep)

    def find_authentication(it, a):
        need("findAuthentication", a, 2, 2)
        info, kind = a
        t = text_of(kind)
        if t is None or not is_struct(info):
            err("findAuthentication",
                "findAuthentication(serverInfo,type) است")
        if t.lower() not in ("anonymous", "username",
                             "certificate"):
            err("findAuthentication",
                f"نوع احراز '{t}' مستند نیست")
        # simulated servers accept anonymous only
        if t.lower() != "anonymous":
            return struct_array(info.fields, [])
        dicts = [info.data[i][j]
                 for i in range(info.shape[0])
                 for j in range(info.shape[1])]
        return struct_array(info.fields, dicts)

    # ---------- DA client / group / item ----------
    DA_F = ["ID", "Host", "ServerID", "Status", "Timeout",
            "Group", "EventLog"]
    GROUP_F = ["ID", "Name", "Parent", "Active", "UpdateRate",
               "RecordsToAcquire", "Item"]
    ITEM_F = ["ID", "ItemID", "Parent", "DataType", "Active",
              "Value", "Quality", "TimeStamp"]

    def da_struct(rec):
        groups = [group_struct(S["objs"][g])
                  for g in rec["groups"]
                  if g in S["objs"]]
        return struct(DA_F, {
            "ID": sc(rec["id"]), "Host": rec["host"],
            "ServerID": rec["server"],
            "Status": "Connected" if rec["connected"]
                      else "Disconnected",
            "Timeout": sc(rec["timeout"]),
            "Group": cell_of(groups),
            "EventLog": CellArray([])})

    def group_struct(rec):
        items = [item_struct(S["objs"][i])
                 for i in rec["items"] if i in S["objs"]]
        parent = S["objs"].get(rec["parent"])
        return struct(GROUP_F, {
            "ID": sc(rec["id"]), "Name": rec["name"],
            "Parent": parent["server"] if parent else "",
            "Active": lg(rec["active"]),
            "UpdateRate": sc(rec["rate"]),
            "RecordsToAcquire": sc(rec["records"]),
            "Item": cell_of(items)})

    def item_struct(rec):
        val, q = current_value(rec["item"])
        if isinstance(val, str):
            v = val
        elif isinstance(val, np.ndarray):
            v = val
        else:
            v = sc(val)
        return struct(ITEM_F, {
            "ID": sc(rec["id"]), "ItemID": rec["item"],
            "Parent": rec["group_name"],
            "DataType": ITEMS.get(rec["item"],
                                  ("double",))[0],
            "Active": lg(rec["active"]), "Value": v,
            "Quality": sc(q), "TimeStamp": sc(now_dn())})

    def opcda(it, a):
        need("opcda", a, 2, 2)
        host, server = text_of(a[0]), text_of(a[1])
        if host is None or server is None:
            err("opcda", "opcda(host,serverID) است")
        rec = {"kind": "da", "id": new_id(), "host": host,
               "server": server, "connected": True,
               "timeout": 10.0, "groups": [], "group_seq": 0}
        S["objs"][rec["id"]] = rec
        return da_struct(rec)

    def addgroup(it, a):
        need("addgroup", a, 1, 2)
        da = need_rec("addgroup", a[0], ("da",), "کلاینت opcda")
        if len(a) == 2:
            name = text_of(a[1])
            if name is None:
                err("addgroup", "نام گروه متن باشد")
        else:
            name = f"Group{da['group_seq']}"
        da["group_seq"] += 1
        rec = {"kind": "group", "id": new_id(),
               "name": name, "parent": da["id"],
               "active": True, "rate": 0.5,
               "records": float("inf"), "items": []}
        S["objs"][rec["id"]] = rec
        da["groups"].append(rec["id"])
        return group_struct(rec)

    def additem(it, a):
        need("additem", a, 2, 2)
        grp = need_rec("additem", a[0], ("group",),
                       "گروه dagroup")
        ids = texts("additem", a[1], "ItemID")
        made = []
        for item_id in ids:
            rec = {"kind": "item", "id": new_id(),
                   "item": item_id, "group": grp["id"],
                   "group_name": grp["name"], "active": True}
            S["objs"][rec["id"]] = rec
            grp["items"].append(rec["id"])
            made.append(rec)
        if len(made) == 1:
            return item_struct(made[0])
        return struct_array(ITEM_F, [
            item_struct(r).data[0][0] for r in made])

    def clonegroup(it, a):
        need("clonegroup", a, 2, 2)
        grp = need_rec("clonegroup", a[0], ("group",),
                       "گروه dagroup")
        name = text_of(a[1])
        if name is None:
            err("clonegroup", "نام گروه تازه متن باشد")
        da = S["objs"][grp["parent"]]
        rec = {"kind": "group", "id": new_id(), "name": name,
               "parent": da["id"], "active": grp["active"],
               "rate": grp["rate"], "records": grp["records"],
               "items": []}
        S["objs"][rec["id"]] = rec
        da["groups"].append(rec["id"])
        for iid in grp["items"]:
            old = S["objs"][iid]
            item = {"kind": "item", "id": new_id(),
                    "item": old["item"], "group": rec["id"],
                    "group_name": name, "active": old["active"]}
            S["objs"][item["id"]] = item
            rec["items"].append(item["id"])
        return group_struct(rec)

    def serveritems(it, a):
        need("serveritems", a, 1, 2)
        need_rec("serveritems", a[0], ("da",), "کلاینت opcda")
        pat = "*"
        if len(a) == 2:
            pat = text_of(a[1])
            if pat is None:
                err("serveritems", "الگوی wildcard متن باشد")
        hits = [i for i in ITEMS
                if fnmatch.fnmatchcase(i, pat)]
        return cell_col(hits)

    def serveritemprops(it, a):
        need("serveritemprops", a, 2, 2)
        need_rec("serveritemprops", a[0], ("da",),
                 "کلاینت opcda")
        ids = texts("serveritemprops", a[1], "ItemID")
        fields = ["ItemID", "DataType", "AccessRights",
                  "Description"]
        out = []
        for item_id in ids:
            spec = ITEMS.get(item_id)
            if spec is None:
                err("serveritemprops",
                    f"آیتم '{item_id}' در فضای نام نیست")
            out.append({
                "ItemID": item_id, "DataType": spec[0],
                "AccessRights":
                    "read/write" if spec[1] else "read",
                "Description": item_id})
        return struct_array(fields, out)

    def getnamespace_da(it, a):
        need("getnamespace", a, 1, 1)
        need_rec("getnamespace", a[0], ("da",), "کلاینت opcda")
        branches = sorted({i.split(".")[0] for i in ITEMS})
        return struct(["Name", "Children", "ItemIDs"], {
            "Name": "Root", "Children": cell_of(branches),
            "ItemIDs": cell_col(list(ITEMS))})

    # ---------- HDA client / aggregates ----------
    AGGREGATES = [
        (1, "INTERPOLATIVE", "Retrieve interpolated values."),
        (4, "TIMEAVERAGE",
         "Retrieve the time weighted average data over the "
         "resample interval."),
        (7, "MINIMUMACTUALTIME",
         "Retrieve the minimum value in the resample "
         "interval and the timestamp of the minimum value."),
        (8, "MINIMUM",
         "Retrieve the minimum value in the resample "
         "interval."),
        (9, "MAXIMUMACTUALTIME",
         "Retrieve the maximum value in the resample "
         "interval and the timestamp of the maximum value."),
        (10, "MAXIMUM",
         "Retrieve the maximum value in the resample "
         "interval."),
    ]
    ATTRIBUTES = [
        (1, "Data Type", "Data type of the item."),
        (2, "Description", "Item Description"),
        (3, "High EU", "High EU"),
        (4, "Low EU", "Low EU"),
    ]
    HDA_F = ["ID", "Host", "ServerID", "Status", "Timeout",
             "Aggregates", "ItemAttributes"]
    PROP_F = ["ID", "Kind"]

    def prop_struct(kind):
        rec = {"kind": kind, "id": new_id()}
        S["objs"][rec["id"]] = rec
        return struct(PROP_F, {"ID": sc(rec["id"]),
                               "Kind": kind})

    def hda_struct(rec):
        return struct(HDA_F, {
            "ID": sc(rec["id"]), "Host": rec["host"],
            "ServerID": rec["server"],
            "Status": "Connected" if rec["connected"]
                      else "Disconnected",
            "Timeout": sc(rec["timeout"]),
            "Aggregates": prop_struct("aggregates"),
            "ItemAttributes": prop_struct("attributes")})

    def opchda(it, a):
        need("opchda", a, 2, 2)
        host, server = text_of(a[0]), text_of(a[1])
        if host is None or server is None:
            err("opchda", "opchda(host,serverID) است")
        rec = {"kind": "hda", "id": new_id(), "host": host,
               "server": server, "connected": True,
               "timeout": 10.0}
        S["objs"][rec["id"]] = rec
        return hda_struct(rec)

    def prop_list(name, v):
        r = need_rec(name, v, ("aggregates", "attributes"),
                     "شیء Aggregates یا ItemAttributes")
        return AGGREGATES if r["kind"] == "aggregates" \
            else ATTRIBUTES

    def get_description(it, a):
        need("getDescription", a, 1, 2)
        lst = prop_list("getDescription", a[0])
        if len(a) == 1:
            return cell_col([x[2] for x in lst])
        t = text_of(a[1])
        if t is not None:
            for x in lst:
                if x[1].lower() == t.lower():
                    return x[2]
            err("getDescription", f"نام '{t}' نیست")
        ids = num("getDescription", a[1], "ID").ravel()
        out = []
        for i in ids:
            hit = [x[2] for x in lst if x[0] == int(i)]
            if not hit:
                err("getDescription", f"ID {int(i)} نیست")
            out.append(hit[0])
        return out[0] if len(out) == 1 else cell_col(out)

    def get_id_from_name(it, a):
        need("getIDFromName", a, 2, 2)
        lst = prop_list("getIDFromName", a[0])
        names = texts("getIDFromName", a[1], "نام")
        out = []
        for t in names:
            hit = [x[0] for x in lst
                   if x[1].lower() == t.lower()]
            if not hit:
                err("getIDFromName", f"نام '{t}' نیست")
            out.append(float(hit[0]))
        return col(out)

    def get_id_list(it, a):
        need("getIDList", a, 1, 1)
        lst = prop_list("getIDList", a[0])
        return col([float(x[0]) for x in lst])

    def get_name_list(it, a):
        need("getNameList", a, 1, 1)
        lst = prop_list("getNameList", a[0])
        return cell_col([x[1] for x in lst])

    def read_item_attributes(it, a):
        need("readItemAttributes", a, 2, 3)
        need_rec("readItemAttributes", a[0], ("hda",),
                 "کلاینت opchda")
        ids = texts("readItemAttributes", a[1], "ItemID")
        if len(a) == 3:
            attrs = texts("readItemAttributes", a[2],
                          "نام ویژگی")
        else:
            attrs = [x[1] for x in ATTRIBUTES]
        fields = ["ItemID", "Attribute", "Value"]
        out = []
        for item_id in ids:
            spec = ITEMS.get(item_id)
            if spec is None:
                err("readItemAttributes",
                    f"آیتم '{item_id}' در فضای نام نیست")
            vals = []
            for at in attrs:
                low = at.lower()
                if low == "data type":
                    vals.append(spec[0])
                elif low == "description":
                    vals.append(item_id)
                elif low == "high eu":
                    vals.append(sc(1.0))
                elif low == "low eu":
                    vals.append(sc(-1.0))
                else:
                    err("readItemAttributes",
                        f"ویژگی '{at}' نیست")
            out.append({"ItemID": item_id,
                        "Attribute": cell_col(attrs),
                        "Value": cell_col(vals)})
        return struct_array(fields, out)

    # ---------- UA client / nodes ----------
    # (Name, NamespaceIndex, Identifier, NodeType, children)
    NODE_TREE = [
        ("Objects", 0, 85, "Object", [
            ("Simulation", 2, "Simulation", "Object", [
                ("Sinusoid", 2, "Sinusoid", "Variable", []),
                ("Sawtooth", 2, "Saw-toothed Waves.Real8",
                 "Variable", []),
                ("Triangle", 2, "Triangle Waves.Real8",
                 "Variable", []),
            ]),
            ("StaticData", 2, "StaticData", "Object", [
                ("DoubleDataItem", 2,
                 "StaticData.DoubleDataItem", "Variable", []),
                ("FloatDataItem", 2,
                 "StaticData.FloatDataItem", "Variable", []),
                ("Int16DataItem", 2,
                 "StaticData.Int16DataItem", "Variable", []),
            ]),
        ]),
        ("Server", 0, 2253, "Object", [
            ("ServerCapabilities", 0, 2268, "Object", []),
            ("ServerStatus", 0, 2256, "Variable", []),
        ]),
    ]
    NODE_F = ["Name", "NamespaceIndex", "Identifier",
              "NodeType", "Children", "Historizing",
              "Description", "ClientID"]

    def node_dict(node, client_id=0):
        name, ns, ident, ntype, children = node
        kids = [node_dict(c, client_id) for c in children]
        return {"Name": name, "NamespaceIndex": sc(ns),
                "Identifier": sc(ident)
                    if isinstance(ident, (int, float))
                    else ident,
                "NodeType": ntype,
                "Children": struct_array(NODE_F, kids)
                    if kids else CellArray([]),
                "Historizing": lg(ntype == "Variable"),
                "Description": name,
                "ClientID": sc(client_id)}

    def node_structs(client_id=0):
        return struct_array(NODE_F, [
            node_dict(n, client_id) for n in NODE_TREE])

    def walk_nodes(dicts):
        for d in dicts:
            yield d
            kids = d.get("Children")
            if is_struct(kids):
                yield from walk_nodes([
                    kids.data[i][j]
                    for i in range(kids.shape[0])
                    for j in range(kids.shape[1])])

    def node_dicts_of(name, v):
        if not is_struct(v) or "NodeType" not in v.fields:
            err(name, "گرهٔ OPC UA لازم است")
        return [v.data[i][j] for i in range(v.shape[0])
                for j in range(v.shape[1])]

    def node_item_id(d):
        ident = d["Identifier"]
        t = text_of(ident)
        if t is not None:
            return t
        return None

    UA_F = ["ID", "Hostname", "Port", "Status",
            "ServerState", "Timeout", "Namespace",
            "AggregateFunctions", "SecurityModel"]

    def ua_struct(rec):
        return struct(UA_F, {
            "ID": sc(rec["id"]), "Hostname": rec["host"],
            "Port": sc(rec["port"]),
            "Status": "Connected" if rec["connected"]
                      else "Disconnected",
            "ServerState": "Running" if rec["connected"]
                           else "<Not connected>",
            "Timeout": sc(rec["timeout"]),
            "Namespace": node_structs(rec["id"]),
            "AggregateFunctions": cell_of(
                [x[1].title() for x in AGGREGATES]),
            "SecurityModel": rec["security"]})

    def opcua(it, a):
        need("opcua", a, 1, 2)
        host, port = None, 4840
        if is_struct(a[0]) and "Hostname" in a[0].fields:
            d = a[0].data[0][0]
            host = d["Hostname"]
            port = int(np.asarray(d["Port"], dtype=float)
                       .ravel()[0])
        else:
            t = text_of(a[0])
            if t is None:
                err("opcua", "opcua(host,port) است")
            if t.startswith("opc.tcp://"):
                rest = t[len("opc.tcp://"):]
                if ":" in rest:
                    host, p = rest.rsplit(":", 1)
                    port = int(p.split("/")[0])
                else:
                    host = rest
            else:
                host = t
            if len(a) == 2:
                port = int(scalar("opcua", a[1], "port"))
                if not 1 <= port <= 65535:
                    err("opcua", "port بیرون بازه است")
        rec = {"kind": "ua", "id": new_id(), "host": host,
               "port": port, "connected": True,
               "timeout": 10.0, "security": "None"}
        S["objs"][rec["id"]] = rec
        return ua_struct(rec)

    def opcuanode(it, a):
        need("opcuanode", a, 0, 3)
        if not a:
            return struct(NODE_F, {
                "Name": "", "NamespaceIndex": sc(0),
                "Identifier": "", "NodeType": "",
                "Children": CellArray([]),
                "Historizing": lg(False), "Description": "",
                "ClientID": sc(0)})
        ns = scalar("opcuanode", a[0], "namespace index")
        if len(a) < 2:
            err("opcuanode", "opcuanode(index,id) است")
        ident_t = text_of(a[1])
        ident = ident_t if ident_t is not None else \
            scalar("opcuanode", a[1], "identifier")
        client_id = 0
        if len(a) == 3:
            ua = need_rec("opcuanode", a[2], ("ua",),
                          "کلاینت opcua")
            client_id = ua["id"]
        for d in walk_nodes([node_dict(n, client_id)
                             for n in NODE_TREE]):
            d_id = node_item_id(d)
            d_num = None
            if d_id is None:
                d_num = float(np.asarray(d["Identifier"],
                                         dtype=float)
                              .ravel()[0])
            if float(np.asarray(d["NamespaceIndex"],
                                dtype=float).ravel()[0]) == ns \
                    and (d_id == ident or d_num == ident):
                return struct(NODE_F, d)
        name = ident if isinstance(ident, str) else ""
        return struct(NODE_F, {
            "Name": name, "NamespaceIndex": sc(ns),
            "Identifier": ident if isinstance(ident, str)
                          else sc(ident),
            "NodeType": "Variable",
            "Children": CellArray([]),
            "Historizing": lg(True), "Description": name,
            "ClientID": sc(client_id)})

    def get_namespace_ua(it, a):
        need("getNamespace", a, 1, 1)
        ua = need_rec("getNamespace", a[0], ("ua",),
                      "کلاینت opcua")
        return node_structs(ua["id"])

    def get_namespace_hda(it, a):
        need("getNameSpace", a, 1, 1)
        need_rec("getNameSpace", a[0], ("hda",),
                 "کلاینت opchda")
        branches = sorted({i.split(".")[0] for i in ITEMS})
        return struct(["Name", "Children", "ItemIDs"], {
            "Name": "Root", "Children": cell_of(branches),
            "ItemIDs": cell_col(list(ITEMS))})

    def browse_namespace(it, a):
        need("browseNamespace", a, 1, 2)
        r = rec_of(a[0])
        if r is not None and r["kind"] == "ua":
            return node_structs(r["id"])
        if r is not None and r["kind"] in ("hda", "da"):
            return cell_col(list(ITEMS))
        err("browseNamespace", "کلاینت OPC لازم است")

    def is_connected(it, a):
        need("isConnected", a, 1, 1)
        r = need_rec("isConnected", a[0], ("da", "hda", "ua"),
                     "کلاینت OPC")
        return lg(r["connected"])

    def get_server_status(it, a):
        need("getServerStatus", a, 1, 1)
        ua = need_rec("getServerStatus", a[0], ("ua",),
                      "کلاینت opcua")
        return struct(
            ["State", "CurrentTime", "Hostname", "Port"],
            {"State": "Running" if ua["connected"]
                      else "Shutdown",
             "CurrentTime": sc(now_dn()),
             "Hostname": ua["host"], "Port": sc(ua["port"])})

    def set_security_model(it, a):
        need("setSecurityModel", a, 1)
        ua = need_rec("setSecurityModel", a[0], ("ua",),
                      "کلاینت opcua")
        parts = []
        for v in a[1:]:
            t = text_of(v)
            parts.append(t if t is not None else "?")
        ua["security"] = ",".join(parts) if parts else "None"
        return ua_struct(ua)

    def find_node_by_name(it, a):
        need("findNodeByName", a, 2, 3)
        dicts = node_dicts_of("findNodeByName", a[0])
        name = text_of(a[1])
        if name is None:
            err("findNodeByName", "نام گره متن باشد")
        once = partial = False
        if len(a) == 3:
            opt = text_of(a[2])
            if opt == "-once":
                once = True
            elif opt == "-partial":
                partial = True
            else:
                err("findNodeByName",
                    "گزینه '-once' یا '-partial' است")
        hits = []
        for d in walk_nodes(dicts):
            if (name in d["Name"]) if partial \
                    else (d["Name"] == name):
                hits.append(d)
                if once:
                    break
        return struct_array(NODE_F, hits)

    def find_node_by_id(it, a):
        need("findNodeById", a, 3, 3)
        if is_struct(a[0]) and "NodeType" in a[0].fields:
            dicts = node_dicts_of("findNodeById", a[0])
        else:
            ua = need_rec("findNodeById", a[0], ("ua",),
                          "کلاینت opcua یا گره")
            dicts = [node_dict(n, ua["id"]) for n in NODE_TREE]
        ns = scalar("findNodeById", a[1], "namespace index")
        ident_t = text_of(a[2])
        ident = ident_t if ident_t is not None else \
            scalar("findNodeById", a[2], "identifier")
        hits = []
        for d in walk_nodes(dicts):
            d_ns = float(np.asarray(d["NamespaceIndex"],
                                    dtype=float).ravel()[0])
            d_id = node_item_id(d)
            d_num = None
            if d_id is None:
                d_num = float(np.asarray(d["Identifier"],
                                         dtype=float)
                              .ravel()[0])
            if d_ns == ns and (d_id == ident
                               or d_num == ident):
                hits.append(d)
        return struct_array(NODE_F, hits)

    def get_all_children(it, a):
        need("getAllChildren", a, 1, 1)
        dicts = node_dicts_of("getAllChildren", a[0])
        out = []
        for d in dicts:
            kids = d.get("Children")
            if is_struct(kids):
                out.extend(walk_nodes([
                    kids.data[i][j]
                    for i in range(kids.shape[0])
                    for j in range(kids.shape[1])]))
        return struct_array(NODE_F, out)

    def get_node_attributes(it, a):
        need("getNodeAttributes", a, 1, 2)
        node_arg = a[-1]
        dicts = node_dicts_of("getNodeAttributes", node_arg)
        fields = ["Name", "NamespaceIndex", "Identifier",
                  "NodeType", "Description", "Historizing",
                  "DataType", "AccessLevel"]
        out = []
        for d in dicts:
            item_id = node_item_id(d)
            spec = ITEMS.get(item_id) if item_id else None
            out.append({
                "Name": d["Name"],
                "NamespaceIndex": d["NamespaceIndex"],
                "Identifier": d["Identifier"],
                "NodeType": d["NodeType"],
                "Description": d["Description"],
                "Historizing": d["Historizing"],
                "DataType": spec[0] if spec else "",
                "AccessLevel": sc(3 if spec and spec[1]
                                  else 1)})
        return struct_array(fields, out)

    def node_type_is(want):
        def fn(it, a):
            need(want, a, 1, 1)
            dicts = node_dicts_of(want, a[0])
            kind = {"isVariableType": "Variable",
                    "isObjectType": "Object",
                    "isMethodType": "Method"}[want]
            return np.array(
                [[d["NodeType"] == kind for d in dicts]],
                dtype=bool)
        return fn

    def is_empty_node(it, a):
        need("isEmptyNode", a, 1, 1)
        dicts = node_dicts_of("isEmptyNode", a[0])
        return np.array(
            [[not d["Name"] and not d["NodeType"]
              for d in dicts]], dtype=bool)

    def split_client_nodes(name, a, kinds=("ua",)):
        r = rec_of(a[0]) if a else None
        if r is not None and r["kind"] in kinds:
            return r, a[1:]
        return None, a

    def read_value(it, a):
        need("readValue", a, 1, 2)
        ua, rest = split_client_nodes("readValue", a)
        if len(rest) != 1:
            err("readValue", "readValue(uaClient,nodeList) است")
        dicts = node_dicts_of("readValue", rest[0])
        t = now_dn()
        vals, quals = [], []
        for d in dicts:
            if d["NodeType"] != "Variable":
                vals.append(empty())
                quals.append(float(Q_BAD))
                continue
            item_id = node_item_id(d)
            if item_id is None and d["Name"] == "ServerStatus":
                vals.append("Running")
                quals.append(float(Q_GOOD | Q_RAW))
                continue
            v, q = current_value(item_id, t) \
                if item_id else (empty(), Q_BAD)
            vals.append(v if isinstance(v, str)
                        else (v if isinstance(v, np.ndarray)
                              else sc(v)))
            quals.append(float(q))
        if len(dicts) == 1:
            return multi_out(it, [vals[0], sc(t),
                                  sc(quals[0])])
        return multi_out(it, [cell_of(vals),
                              col([t] * len(dicts)),
                              col(quals)])

    def write_value(it, a):
        need("writeValue", a, 2, 3)
        ua, rest = split_client_nodes("writeValue", a)
        if len(rest) != 2:
            err("writeValue",
                "writeValue(uaClient,nodeList,values) است")
        dicts = node_dicts_of("writeValue", rest[0])
        items = cell_items(rest[1])
        values = items if items is not None and \
            len(dicts) > 1 else [rest[1]]
        if len(values) != len(dicts):
            err("writeValue",
                "شمار مقدارها با گره‌ها برابر باشد")
        for d, v in zip(dicts, values):
            if d["NodeType"] != "Variable":
                err("writeValue", "گرهٔ Object نوشتنی نیست")
            item_id = node_item_id(d)
            if item_id is None:
                err("writeValue", "گره شناسهٔ آیتم ندارد")
            write_item("writeValue", item_id, v)
        return empty()

    def subscribe(it, a):
        need("subscribe", a, 2, 3)
        ua = need_rec("subscribe", a[0], ("ua",),
                      "کلاینت opcua")
        dicts = node_dicts_of("subscribe", a[1])
        for d in dicts:
            if d["NodeType"] != "Variable":
                err("subscribe", "فقط گرهٔ Variable اشتراک دارد")
        rec = {"kind": "subscription", "id": new_id(),
               "client": ua["id"],
               "nodes": [node_item_id(d) for d in dicts]}
        S["objs"][rec["id"]] = rec
        return struct(["ID", "Active", "Nodes",
                       "PublishingInterval"], {
            "ID": sc(rec["id"]), "Active": lg(True),
            "Nodes": cell_of(rec["nodes"]),
            "PublishingInterval": sc(1000.0)})

    # ---------- history reads ----------
    def history_items(name, a):
        """(kind, item_ids, rest) for HDA/UA history forms."""
        r = rec_of(a[0]) if a else None
        if r is not None and r["kind"] == "hda":
            return "hda", texts(name, a[1], "ItemID"), a[2:]
        if r is not None and r["kind"] == "ua":
            dicts = node_dicts_of(name, a[1])
            ids = []
            for d in dicts:
                if d["NodeType"] != "Variable":
                    err(name, "فقط گرهٔ Variable تاریخچه دارد")
                ids.append(node_item_id(d))
            return "ua", ids, a[2:]
        if is_struct(a[0]) and "NodeType" in a[0].fields:
            dicts = node_dicts_of(name, a[0])
            return "ua", [node_item_id(d) for d in dicts], a[1:]
        err(name, "کلاینت OPC لازم است")

    def read_raw(it, a):
        need("readRaw", a, 4, 4)
        kind, ids, rest = history_items("readRaw", a)
        t0 = scalar("readRaw", rest[0], "startTime")
        t1 = scalar("readRaw", rest[1], "endTime")
        if t1 < t0:
            err("readRaw", "endTime پیش از startTime است")
        return data_array(ids, [
            samples(i, t0, t1, end_inclusive=True)
            for i in ids])

    def read_modified(it, a):
        need("readModified", a, 4, 4)
        kind, ids, rest = history_items("readModified", a)
        t0 = scalar("readModified", rest[0], "startTime")
        t1 = scalar("readModified", rest[1], "endTime")
        if t1 < t0:
            err("readModified", "endTime پیش از startTime است")
        rows = []
        for i in ids:
            st = value_state(i) if i in ITEMS else None
            rows.append([(t, v, Q_GOOD | Q_RAW)
                         for t, v in (st["modified"]
                                      if st else [])
                         if t0 <= t <= t1])
        return data_array(ids, rows)

    def read_history(it, a):
        need("readHistory", a, 3, 5)
        kind, ids, rest = history_items("readHistory", a)
        if len(rest) < 2:
            err("readHistory",
                "readHistory(uaClient,nodeList,start,end) است")
        t0 = scalar("readHistory", rest[0], "startTime")
        t1 = scalar("readHistory", rest[1], "endTime")
        if t1 < t0:
            err("readHistory", "endTime پیش از startTime است")
        return data_array(ids, [
            samples(i, t0, t1, end_inclusive=False)
            for i in ids])

    def read_at_time(it, a):
        need("readAtTime", a, 3, 3)
        kind, ids, rest = history_items("readAtTime", a)
        times = num("readAtTime", rest[0], "times").ravel()
        rows = []
        for i in ids:
            row = []
            for t in times:
                v, q = value_at(i, float(t))
                row.append((float(t), v, q))
            rows.append(row)
        return data_array(ids, rows)

    AGG_ALIASES = {
        "INTERPOLATIVE": "INTERPOLATIVE",
        "AVERAGE": "AVERAGE", "TIMEAVERAGE": "TIMEAVERAGE",
        "MINIMUM": "MINIMUM", "MAXIMUM": "MAXIMUM",
        "MINIMUMACTUALTIME": "MINIMUMACTUALTIME",
        "MAXIMUMACTUALTIME": "MAXIMUMACTUALTIME",
        "COUNT": "COUNT", "START": "START", "END": "END",
        "DELTA": "DELTA", "RANGE": "RANGE",
        "STDDEV": "STDDEV", "VARIANCE": "VARIANCE",
        "TOTAL": "TOTAL",
    }

    def aggregate(name, agg, rows, t_start, interval_sec):
        vals = [float(r[1]) for r in rows
                if not isinstance(r[1], str)]
        ts = [r[0] for r in rows]
        if agg == "COUNT":
            return float(len(vals)), t_start
        if not vals:
            return float("nan"), t_start
        if agg == "AVERAGE":
            return sum(vals) / len(vals), t_start
        if agg in ("TIMEAVERAGE", "TOTAL"):
            if len(vals) == 1:
                avg = vals[0]
            else:
                area = 0.0
                for (ta, va), (tb, vb) in zip(
                        zip(ts, vals), zip(ts[1:], vals[1:])):
                    area += 0.5 * (va + vb) * (tb - ta) * 86400.0
                avg = area / interval_sec if interval_sec \
                    else vals[0]
            return (avg if agg == "TIMEAVERAGE"
                    else avg * interval_sec), t_start
        if agg == "MINIMUM":
            return min(vals), t_start
        if agg == "MAXIMUM":
            return max(vals), t_start
        if agg == "MINIMUMACTUALTIME":
            k = vals.index(min(vals))
            return vals[k], ts[k]
        if agg == "MAXIMUMACTUALTIME":
            k = vals.index(max(vals))
            return vals[k], ts[k]
        if agg == "START":
            return vals[0], t_start
        if agg == "END":
            return vals[-1], t_start
        if agg == "DELTA":
            return vals[-1] - vals[0], t_start
        if agg == "RANGE":
            return max(vals) - min(vals), t_start
        if agg in ("STDDEV", "VARIANCE"):
            m = sum(vals) / len(vals)
            var = sum((v - m) ** 2 for v in vals) / len(vals)
            return (math.sqrt(var) if agg == "STDDEV"
                    else var), t_start
        if agg == "INTERPOLATIVE":
            return vals[0], t_start
        err(name, f"aggregate '{agg}' مستند نیست")

    def read_processed(it, a):
        need("readProcessed", a, 6, 6)
        kind, ids, rest = history_items("readProcessed", a)
        if len(rest) != 4:
            err("readProcessed",
                "readProcessed(client,items,aggregate,"
                "interval,start,end) است")
        agg_t = text_of(rest[0])
        if agg_t is not None:
            agg = AGG_ALIASES.get(
                agg_t.upper().replace(" ", ""))
            if agg is None:
                err("readProcessed",
                    f"aggregate '{agg_t}' مستند نیست")
        else:
            aid = int(scalar("readProcessed", rest[0],
                             "aggregate ID"))
            hit = [x[1] for x in AGGREGATES if x[0] == aid]
            if not hit:
                err("readProcessed", f"aggregate ID {aid} نیست")
            agg = hit[0]
        interval = scalar("readProcessed", rest[1],
                          "aggregate interval (seconds)")
        if interval <= 0:
            err("readProcessed", "بازهٔ aggregate مثبت باشد")
        t0 = scalar("readProcessed", rest[2], "startTime")
        t1 = scalar("readProcessed", rest[3], "endTime")
        if t1 <= t0:
            err("readProcessed", "endTime پس از startTime باشد")
        step = interval / 86400.0
        rows_per_item = []
        for item_id in ids:
            rows = []
            k = 0
            while t0 + k * step < t1:
                b0 = t0 + k * step
                b1 = min(b0 + step, t1)
                raw = samples(item_id, b0, b1,
                              end_inclusive=False)
                if agg == "INTERPOLATIVE":
                    v, q = value_at(item_id, b0)
                    rows.append((b0, v,
                                 Q_GOOD | Q_INTERPOLATED))
                else:
                    v, ts = aggregate("readProcessed", agg,
                                      raw, b0, interval)
                    q = Q_GOOD | Q_CALCULATED if raw \
                        else Q_BAD
                    rows.append((ts, v, q))
                k += 1
            rows_per_item.append(rows)
        return data_array(ids, rows_per_item)

    def get_index_from_id(it, a):
        need("getIndexFromID", a, 2, 2)
        data = parse_data("getIndexFromID", a[0])
        want = texts("getIndexFromID", a[1], "ItemID")
        out = [float(i + 1) for i, (item_id, ts)
               in enumerate(data) if item_id in want]
        return col(out)

    def array_has_same_timestamp(it, a):
        need("arrayHasSameTimeStamp", a, 1, 1)
        data = parse_data("arrayHasSameTimeStamp", a[0])
        if len(data) <= 1:
            return lg(True)
        first = data[0][1]
        return lg(all(ts.shape == first.shape
                      and np.allclose(ts, first)
                      for _, ts in data[1:]))

    def ts_intersect(it, a):
        need("tsintersect", a, 1, 1)
        data = parse_data("tsintersect", a[0])
        if not data:
            return col([])
        common = set(data[0][1].tolist())
        for _, ts in data[1:]:
            common &= set(ts.tolist())
        return col(sorted(common))

    def ts_union(it, a):
        need("tsunion", a, 1, 1)
        data = parse_data("tsunion", a[0])
        all_ts = set()
        for _, ts in data:
            all_ts |= set(ts.tolist())
        return col(sorted(all_ts))

    # ---------- quality ----------
    def quality_codes(name, v):
        if is_struct(v) and "Value" in v.fields:
            return np.asarray(
                v.data[0][0]["Value"], dtype=float)
        t = text_of(v)
        if t is not None:
            low = t.lower()
            if low.startswith("good"):
                return np.array([[float(Q_GOOD | Q_RAW)]])
            if low.startswith("uncertain"):
                return np.array([[float(Q_UNCERTAIN)]])
            if low.startswith("bad"):
                return np.array([[float(Q_BAD)]])
            err(name, f"کیفیت '{t}' شناخته نیست")
        return num(name, v, "quality")

    def is_good(it, a):
        need("isGood", a, 1, 1)
        q = quality_codes("isGood", a[0]).astype(np.int64)
        return ((q >> 6) & 3) == 3

    def is_raw(it, a):
        need("isRaw", a, 1, 1)
        q = quality_codes("isRaw", a[0]).astype(np.int64)
        return (q & Q_RAW) != 0

    def is_interpolated(it, a):
        need("isInterpolated", a, 1, 1)
        q = quality_codes("isInterpolated", a[0]) \
            .astype(np.int64)
        return (q & Q_INTERPOLATED) != 0

    # ---------- registry-wide ----------
    def opcfind(it, a):
        if len(a) % 2:
            err("opcfind", "جفت ویژگی-مقدار لازم است")
        pairs = []
        for i in range(0, len(a), 2):
            k, v = text_of(a[i]), text_of(a[i + 1])
            if k is None or v is None:
                err("opcfind", "جفت ویژگی-مقدار متنی باشد")
            pairs.append((k.lower(), v))
        out = []
        for rec in list(S["objs"].values()):
            kind = rec["kind"]
            if kind == "da":
                obj, typ = da_struct(rec), "opcda"
            elif kind == "hda":
                obj, typ = hda_struct(rec), "opchda"
            elif kind == "ua":
                obj, typ = ua_struct(rec), "opcua"
            elif kind == "group":
                obj, typ = group_struct(rec), "dagroup"
            elif kind == "item":
                obj, typ = item_struct(rec), "daitem"
            else:
                continue
            ok = True
            for k, v in pairs:
                if k == "type":
                    ok = ok and typ == v.lower()
                elif k == "name":
                    ok = ok and rec.get("name") == v
                elif k == "serverid":
                    ok = ok and rec.get("server") == v
                elif k == "itemid":
                    ok = ok and rec.get("item") == v
                else:
                    err("opcfind", f"ویژگی '{k}' مستند نیست")
            if ok:
                out.append(obj)
        return cell_of(out)

    def opcreset(it, a):
        need("opcreset", a, 0, 0)
        S["objs"].clear()
        S["values"].clear()
        return empty()

    def opcregister(it, a):
        need("opcregister", a, 0, 2)
        for v in a:
            t = text_of(v)
            if t is None or t.lower() not in (
                    "install", "repair", "remove", "-silent"):
                err("opcregister",
                    "گزینه install یا repair یا remove یا "
                    "-silent است")
        return empty()  # no OPC Foundation components here

    DESC = {}
    EX = {}

    def reg(name, fn, desc, ex, arity=(-1, 1)):
        DESC[name] = desc
        EX[name] = ex
        return fn, arity

    FNS = {}
    FNS["opcserverinfo"] = reg(
        "opcserverinfo", opcserverinfo,
        "سرورهای DA روی میزبان؛ در تراز سرور شبیه‌سازی‌شدهٔ localhost.",
        "h=opcserverinfo('localhost'); s=numel(h.ServerID);",
        (0, 1))
    FNS["opcda"] = reg(
        "opcda", opcda,
        "کلاینت OPC DA از host و ServerID؛ در تراز به سرور شبیه‌سازی‌شده وصل است.",
        "da=opcda('localhost','Matrikon.OPC.Simulation.1'); s=strcmp(da.Status,'Connected');",
        (2, 1))
    FNS["addgroup"] = reg(
        "addgroup", addgroup,
        "گروه dagroup تازه روی کلاینت DA، با نام اختیاری.",
        "da=opcda('localhost','Dummy.Server'); g=addgroup(da); s=strcmp(g.Name,'Group0');",
        (-1, 1))
    FNS["additem"] = reg(
        "additem", additem,
        "آیتم یا آیتم‌های ItemID به گروه می‌افزاید.",
        "da=opcda('localhost','Dummy.Server'); g=addgroup(da); i=additem(g,'Random.Real8'); s=strcmp(i.ItemID,'Random.Real8');",
        (2, 1))
    FNS["clonegroup"] = reg(
        "clonegroup", clonegroup,
        "گروه را با همان آیتم‌ها و نام تازه کلون می‌کند.",
        "da=opcda('localhost','Dummy.Server'); g=addgroup(da,'OriginalGroup'); additem(g,'Device1.Item1'); g2=clonegroup(g,'ClonedGroup'); s=numel(g2.Item);",
        (2, 1))
    FNS["serveritems"] = reg(
        "serveritems", serveritems,
        "ItemIDهای فضای نام سرور، با الگوی wildcard اختیاری.",
        "da=opcda('localhost','Matrikon.OPC.Simulation.1'); s=numel(serveritems(da,'*Real*'));",
        (-1, 1))
    FNS["serveritemprops"] = reg(
        "serveritemprops", serveritemprops,
        "ویژگی آیتم‌های فضای نام: DataType و AccessRights.",
        "da=opcda('localhost','Matrikon.OPC.Simulation.1'); p=serveritemprops(da,'Random.Real8'); s=strcmp(p.DataType,'double');",
        (2, 1))
    FNS["getnamespace"] = reg(
        "getnamespace", getnamespace_da,
        "فضای نام سرور DA با شاخه‌ها و ItemIDها.",
        "da=opcda('localhost','Matrikon.OPC.Simulation.1'); ns=getnamespace(da); s=numel(ns.ItemIDs);",
        (1, 1))
    FNS["browsenamespace"] = reg(
        "browsenamespace", browse_namespace,
        "مرور فضای نام DA؛ در تراز فهرست ItemIDها (بی GUI).",
        "da=opcda('localhost','Matrikon.OPC.Simulation.1'); s=numel(browsenamespace(da));",
        (-1, 1))
    FNS["opcfind"] = reg(
        "opcfind", opcfind,
        "اشیای OPC موجود، با فیلتر ویژگی-مقدار اختیاری.",
        "da=opcda('localhost','Dummy.Server'); s=numel(opcfind('Type','opcda'))>=1;",
        (-1, 1))
    FNS["opcreset"] = reg(
        "opcreset", opcreset,
        "همهٔ اشیای OPC را قطع و حذف می‌کند.",
        "da=opcda('localhost','Dummy.Server'); opcreset; s=numel(opcfind());",
        (0, 1))
    FNS["opcregister"] = reg(
        "opcregister", opcregister,
        "نصب/تعمیر/حذف اجزای OPC Foundation؛ در تراز بی‌اثر است.",
        "opcregister('install','-silent'); s=1;",
        (0, 1))
    FNS["opchelp"] = reg(
        "opchelp", None,
        "راهنمای تابع OPC؛ در تراز متن راهنما برمی‌گرداند.",
        "s=numel(opchelp('opcda'))>0;", (1, 1))
    FNS["opchdaserverinfo"] = reg(
        "opchdaserverinfo", opchdaserverinfo,
        "سرورهای HDA روی میزبان؛ در تراز شبیه‌سازی‌شدهٔ localhost.",
        "h=opchdaserverinfo('localhost'); s=numel(h);",
        (0, 1))
    FNS["opchda"] = reg(
        "opchda", opchda,
        "کلاینت OPC HDA از host و ServerID.",
        "h=opchda('localhost','Matrikon.OPC.Simulation.1'); s=h.Timeout;",
        (2, 1))
    FNS["readRaw"] = reg(
        "readRaw", read_raw,
        "دادهٔ خام تاریخی آیتم‌ها در بازهٔ زمانی.",
        "h=opchda('localhost','Matrikon.OPC.Simulation.1'); d=readRaw(h,{'Triangle Waves.Real8'},now-10/86400,now); s=numel(d.Value)>0;",
        (4, 1))
    FNS["readModified"] = reg(
        "readModified", read_modified,
        "دادهٔ ویرایش‌شدهٔ تاریخی در بازهٔ زمانی.",
        "h=opchda('localhost','Matrikon.OPC.Simulation.1'); d=readModified(h,{'Bucket Brigade.Real8'},now-1,now+1); s=numel(d.Value)>=0;",
        (4, 1))
    FNS["readAtTime"] = reg(
        "readAtTime", read_at_time,
        "مقدار آیتم یا گره در زمان‌های مشخص، با درون‌یابی.",
        "h=opchda('localhost','Matrikon.OPC.Simulation.1'); d=readAtTime(h,{'Triangle Waves.Real8'},now); s=abs(d.Value)<=1;",
        (3, 1))
    FNS["readProcessed"] = reg(
        "readProcessed", read_processed,
        "دادهٔ aggregate تاریخی در بازه‌های interval ثانیه‌ای.",
        "h=opchda('localhost','Matrikon.OPC.Simulation.1'); d=readProcessed(h,{'Triangle Waves.Real8'},'Maximum',10,now-60/86400,now); s=max(d.Value)<=1;",
        (6, 1))
    FNS["readItemAttributes"] = reg(
        "readItemAttributes", read_item_attributes,
        "ویژگی‌های آیتم HDA از سرور.",
        "h=opchda('localhost','Matrikon.OPC.Simulation.1'); a=readItemAttributes(h,{'Random.Real8'}); s=numel(a.Attribute);",
        (-1, 1))
    FNS["getDescription"] = reg(
        "getDescription", get_description,
        "شرح aggregate یا ویژگی آیتم با ID یا نام.",
        "h=opchda('localhost','Matrikon.OPC.Simulation.1'); s=strcmp(getDescription(h.Aggregates,4),'Retrieve the time weighted average data over the resample interval.');",
        (-1, 1))
    FNS["getIDFromName"] = reg(
        "getIDFromName", get_id_from_name,
        "ID عددی aggregate یا ویژگی آیتم از نامش.",
        "h=opchda('localhost','Matrikon.OPC.Simulation.1'); s=getIDFromName(h.Aggregates,'TIMEAVERAGE');",
        (2, 1))
    FNS["getIDList"] = reg(
        "getIDList", get_id_list,
        "همهٔ IDهای aggregate یا ویژگی آیتم.",
        "h=opchda('localhost','Matrikon.OPC.Simulation.1'); s=numel(getIDList(h.Aggregates));",
        (1, 1))
    FNS["getNameList"] = reg(
        "getNameList", get_name_list,
        "همهٔ نام‌های aggregate یا ویژگی آیتم.",
        "h=opchda('localhost','Matrikon.OPC.Simulation.1'); s=numel(getNameList(h.Aggregates));",
        (1, 1))
    FNS["getIndexFromID"] = reg(
        "getIndexFromID", get_index_from_id,
        "شاخص عنصرهای داده با ItemID خواسته‌شده.",
        "h=opchda('localhost','Matrikon.OPC.Simulation.1'); d=readRaw(h,{'Random.Real8','Triangle Waves.Real8'},now-2/86400,now); s=getIndexFromID(d,'Triangle Waves.Real8');",
        (2, 1))
    FNS["findDescription"] = reg(
        "findDescription", find_description,
        "سرورهایی که شرحشان متن خواسته‌شده را دارد.",
        "info=opcuaserverinfo('localhost'); s=numel(findDescription(info,'Simulation'));",
        (2, 1))
    FNS["arrayHasSameTimeStamp"] = reg(
        "arrayHasSameTimeStamp", array_has_same_timestamp,
        "درستی اگر همهٔ عنصرهای داده timestamp یکسان دارند.",
        "h=opchda('localhost','Matrikon.OPC.Simulation.1'); d=readRaw(h,{'Random.Real8'},now-2/86400,now); s=arrayHasSameTimeStamp(d);",
        (1, 1))
    FNS["tsintersect"] = reg(
        "tsintersect", ts_intersect,
        "اشتراک timestampهای عنصرهای دادهٔ HDA.",
        "h=opchda('localhost','Matrikon.OPC.Simulation.1'); d=readRaw(h,{'Random.Real8','Triangle Waves.Real8'},now-2/86400,now); s=numel(tsintersect(d))>0;",
        (1, 1))
    FNS["tsunion"] = reg(
        "tsunion", ts_union,
        "اجتماع timestampهای عنصرهای دادهٔ HDA.",
        "h=opchda('localhost','Matrikon.OPC.Simulation.1'); d=readRaw(h,{'Random.Real8','Triangle Waves.Real8'},now-2/86400,now); s=numel(tsunion(d))>0;",
        (1, 1))
    FNS["getNameSpace"] = reg(
        "getNameSpace", get_namespace_hda,
        "فضای نام سرور HDA با شاخه‌ها و ItemIDها.",
        "h=opchda('localhost','Matrikon.OPC.Simulation.1'); ns=getNameSpace(h); s=numel(ns.ItemIDs);",
        (1, 1))
    FNS["browseNameSpace"] = reg(
        "browseNameSpace", browse_namespace,
        "مرور فضای نام HDA؛ در تراز فهرست ItemIDها (بی GUI).",
        "h=opchda('localhost','Matrikon.OPC.Simulation.1'); s=numel(browseNameSpace(h));",
        (-1, 1))
    FNS["opcuaserverinfo"] = reg(
        "opcuaserverinfo", opcuaserverinfo,
        "سرورهای OPC UA روی میزبان؛ در تراز شبیه‌سازی‌شدهٔ localhost.",
        "info=opcuaserverinfo('localhost'); s=numel(info);",
        (0, 1))
    FNS["findAuthentication"] = reg(
        "findAuthentication", find_authentication,
        "سرورهای UA با نوع احراز خواسته‌شده.",
        "info=opcuaserverinfo('localhost'); s=numel(findAuthentication(info,'anonymous'));",
        (2, 1))
    FNS["opcua"] = reg(
        "opcua", opcua,
        "کلاینت OPC UA از host و port یا ServerInfo.",
        "ua=opcua('localhost',53530); s=strcmp(ua.Status,'Connected');",
        (-1, 1))
    FNS["opcuanode"] = reg(
        "opcuanode", opcuanode,
        "گرهٔ OPC UA از namespace index و identifier.",
        "n=opcuanode(0,2268); s=strcmp(n.Name,'ServerCapabilities');",
        (0, 1))
    FNS["getNamespace"] = reg(
        "getNamespace", get_namespace_ua,
        "گره‌های سطح بالای فضای نام سرور UA.",
        "ua=opcua('localhost',53530); s=numel(getNamespace(ua));",
        (1, 1))
    FNS["browseNamespace"] = reg(
        "browseNamespace", browse_namespace,
        "مرور فضای نام UA؛ در تراز گره‌های سطح بالا (بی GUI).",
        "ua=opcua('localhost',53530); s=numel(browseNamespace(ua));",
        (-1, 1))
    FNS["getServerStatus"] = reg(
        "getServerStatus", get_server_status,
        "وضعیت سرور UA: State و CurrentTime.",
        "ua=opcua('localhost',53530); st=getServerStatus(ua); s=strcmp(st.State,'Running');",
        (1, 1))
    FNS["isConnected"] = reg(
        "isConnected", is_connected,
        "درستی اگر کلاینت OPC به سرور وصل است.",
        "ua=opcua('localhost',53530); s=isConnected(ua);",
        (1, 1))
    FNS["readValue"] = reg(
        "readValue", read_value,
        "مقدار و timestamp و کیفیت گره‌های UA.",
        "ua=opcua('localhost',53530); n=findNodeByName(ua.Namespace,'DoubleDataItem','-once'); [v,t,q]=readValue(ua,n); s=isGood(q);",
        (-1, 3))
    FNS["writeValue"] = reg(
        "writeValue", write_value,
        "نوشتن مقدار در گره‌های نوشتنی UA.",
        "ua=opcua('localhost',53530); n=findNodeByName(ua.Namespace,'DoubleDataItem','-once'); writeValue(ua,n,3.14159); s=readValue(ua,n);",
        (-1, 1))
    FNS["readHistory"] = reg(
        "readHistory", read_history,
        "تاریخچهٔ گره‌های UA در بازهٔ [start,end).",
        "ua=opcua('localhost',53530); n=findNodeByName(ua.Namespace,'Sinusoid','-once'); d=readHistory(ua,n,now-5/86400,now); s=numel(d.Value)>0;",
        (-1, 1))
    FNS["findNodeByName"] = reg(
        "findNodeByName", find_node_by_name,
        "گره‌های UA با نام، با '-once' یا '-partial'.",
        "ua=opcua('localhost',53530); n=findNodeByName(ua.Namespace,'StaticData','-once'); s=strcmp(n.NodeType,'Object');",
        (-1, 1))
    FNS["findNodeById"] = reg(
        "findNodeById", find_node_by_id,
        "گرهٔ UA با namespace index و identifier.",
        "ua=opcua('localhost',53530); n=findNodeById(ua,0,2268); s=strcmp(n.Name,'ServerCapabilities');",
        (3, 1))
    FNS["getAllChildren"] = reg(
        "getAllChildren", get_all_children,
        "همهٔ فرزندهای بازگشتی گرهٔ UA.",
        "ua=opcua('localhost',53530); n=findNodeByName(ua.Namespace,'StaticData','-once'); s=numel(getAllChildren(n));",
        (1, 1))
    FNS["getNodeAttributes"] = reg(
        "getNodeAttributes", get_node_attributes,
        "ویژگی‌های گرهٔ UA: NodeType و DataType و مانند آن‌ها.",
        "ua=opcua('localhost',53530); n=findNodeByName(ua.Namespace,'DoubleDataItem','-once'); a=getNodeAttributes(ua,n); s=strcmp(a.DataType,'double');",
        (-1, 1))
    FNS["isEmptyNode"] = reg(
        "isEmptyNode", is_empty_node,
        "درستی برای گره‌های خالی آرایهٔ گره.",
        "s=isEmptyNode(opcuanode);", (1, 1))
    FNS["isVariableType"] = reg(
        "isVariableType", node_type_is("isVariableType"),
        "درستی برای گره‌های Variable.",
        "ua=opcua('localhost',53530); n=findNodeByName(ua.Namespace,'DoubleDataItem','-once'); s=isVariableType(n);",
        (1, 1))
    FNS["isObjectType"] = reg(
        "isObjectType", node_type_is("isObjectType"),
        "درستی برای گره‌های Object.",
        "ua=opcua('localhost',53530); n=findNodeByName(ua.Namespace,'StaticData','-once'); s=isObjectType(n);",
        (1, 1))
    FNS["isMethodType"] = reg(
        "isMethodType", node_type_is("isMethodType"),
        "درستی برای گره‌های Method.",
        "ua=opcua('localhost',53530); n=findNodeByName(ua.Namespace,'StaticData','-once'); s=isMethodType(n)==0;",
        (1, 1))
    FNS["subscribe"] = reg(
        "subscribe", subscribe,
        "اشتراک پایش تغییر دادهٔ گره‌های Variable.",
        "ua=opcua('localhost',53530); n=findNodeByName(ua.Namespace,'Sinusoid','-once'); sub=subscribe(ua,n); s=sub.Active;",
        (-1, 1))
    FNS["setSecurityModel"] = reg(
        "setSecurityModel", set_security_model,
        "پیکربندی امنیت کلاینت UA؛ در تراز فقط ثبت می‌شود.",
        "ua=opcua('localhost',53530); ua=setSecurityModel(ua,'None'); s=strcmp(ua.SecurityModel,'None');",
        (-1, 1))
    FNS["isGood"] = reg(
        "isGood", is_good,
        "درستی اگر کیفیت OPC از نوع Good است.",
        "s=isGood(192);", (1, 1))
    FNS["isRaw"] = reg(
        "isRaw", is_raw,
        "درستی اگر کیفیت OPC خام (Raw) است.",
        "s=isRaw(192+262144);", (1, 1))
    FNS["isInterpolated"] = reg(
        "isInterpolated", is_interpolated,
        "درستی اگر کیفیت OPC درون‌یابی‌شده است.",
        "s=isInterpolated(192+131072);", (1, 1))

    def opchelp(it, a):
        need("opchelp", a, 1, 1)
        t = text_of(a[0])
        if t is None or t not in DESC:
            err("opchelp", "نام تابع OPC لازم است")
        return f"{t}\n{DESC[t]}\nمثال: {EX[t]}"

    FNS["opchelp"] = (opchelp, (1, 1))

    out = {}
    for nm, (fn, arity) in FNS.items():
        help_text = f"{nm}\n{DESC[nm]}\nمثال: {EX[nm]}"
        out[nm] = (fn, help_text, arity, cat)
    return out
