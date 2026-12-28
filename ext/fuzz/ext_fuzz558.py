"""گام ۵۵۸ — هستهٔ Vehicle Network Toolbox (لاین ۲).

خانواده در تراز غایب بود: canMessage و canFDMessage و pack و
unpack و canDatabase و canChannel و canFDChannel و transmit و
receive و start و stop هیچ‌یک builtin نبودند (۴٬۳۰۶ نام در
آغاز لاین؛ Mapping گام‌های ۴۲۶/۴۷۸ و Antenna گام ۵۱۴ و RF
گام‌های ۴۳۰/۵۱۸ پیش‌تر پوشش یافته بودند). قراردادها از
صفحه‌های رسمی MathWorks خوانده شد: canMessage(id,extended,
datalength) با شناسهٔ استاندارد ۰ تا ۲۰۴۷ و گسترده ۰ تا
536870911 و طول CAN از ۰ تا ۸ و CAN FD از میان ۰ تا ۸ و 12
و 16 و 20 و 24 و 32 و 48 و 64 با ProtocolMode و مثال‌های
canMessage(2500,true,4) و canMessage(1000,false,64,
ProtocolMode="CAN FD") با DLC برابر 15 و canMessage(candb,
"WheelSpeeds") با ID برابر 1200؛ pack(message,value,
startbit,signalsize,byteorder) با startbit جای کم‌ارزش‌ترین
بیت از ۰ تا ۶۳ و signalsize از ۱ تا ۶۴ و 'LittleEndian' یا
'BigEndian' و مثال pack با int16(1000) در بیت ۰ که Data را
[232 3 0 0 0 0 0 0] می‌کند و double برابر 3.14 در ۶۴ بیت و
single برابر -40 در ۳۲ بیت؛ unpack(message,startbit,
signalsize,byteorder,datatype) با گونه‌های uint8 تا int64 و
single و double؛ canDatabase(dbcFile) با ویژگی‌های Name و
Path و Nodes و NodeInfo و Messages و MessageInfo و
Attributes و AttributeInfo؛ messageInfo و signalInfo و
nodeInfo و attributeInfo و valueTableText(db,MsgName,
SignalName,TableVal) با مثال 'pump error' و میدان‌های سیگنال
Name و Comment و StartBit و SignalSize و ByteOrder و Signed
و ValueType و Class و Factor و Offset و Minimum و Maximum
و Units و ValueTable و Multiplexor و Multiplexed و
MultiplexMode و RxNodes؛ attachDatabase(message,database) و
attachDatabase(message,[])؛ canChannel('MathWorks',
'Virtual 1',1) با BusSpeed پیش‌فرض 500000 و FilterHistory
برابر 'Standard ID Filter: Allow All | Extended ID Filter:
Allow All' و canFDChannel با ArbitrationBusSpeed برابر
500000 و DataBusSpeed برابر 2000000 و configBusSpeed(ch,
500000,1000000) و canFDMessage(500,false,12)؛ filterAllowOnly
با [500 2000] و 'Standard' و filterAllowAll و filterBlockAll؛
extractAll و extractRecent و extractTime(message,starttime,
endtime) فراگیر. شیءها ساختار خانه‌اند با میدان کلاس درونی
VNTClass558 و جهش‌ها درجا روی همان شیء انجام می‌شود؛ کانال
مجازی MathWorks درون فرایند حلقه‌باز است و دو کانال یک
دستگاه مجازی به هم پیام می‌رسانند. ثبت با glob خودکار
ext_*.py در mr.py است؛ mr.py دست نخورده و هیچ نام موجودی
override نمی‌شود. شاهد فازینگ در test_fuzz558.py و گزارش
fuzz558-fa.md است.
"""

import math
import os
import re
import struct as _struct
import time


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    multi_out = H["multi_out"]
    name_value = H["name_value"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    TableArray = H["TableArray"]
    cat = "شبکهٔ خودرو"
    CLS = "VNTClass558"
    BUS = {}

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

    def cell_col(items):
        return CellArray([[x] for x in items]) if items \
            else CellArray([], ncols=1)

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
        return a

    def scalar_of(name, v, what):
        a = arr_of(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر باشد")
        return float(a.ravel()[0].astype(float)) \
            if a.dtype != bool else float(bool(a.ravel()[0]))

    def int_of(name, v, what, lo=None, hi=None):
        x = scalar_of(name, v, what)
        if not math.isfinite(x) or x != int(x):
            err(name, f"{what} عدد صحیح متناهی باشد")
        x = int(x)
        if lo is not None and x < lo:
            err(name, f"{what} دست‌کم {lo} باشد")
        if hi is not None and x > hi:
            err(name, f"{what} حداکثر {hi} باشد")
        return x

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

    def text_list(name, v, what):
        t = text_of(v)
        if t is not None:
            return [t]
        if isinstance(v, CellArray):
            out = []
            for x in v.flat_column_major():
                xt = text_of(x)
                if xt is None:
                    err(name, f"{what} رشته یا سلول رشته‌ای باشد")
                out.append(xt)
            return out
        err(name, f"{what} رشته یا سلول رشته‌ای باشد")

    def opts_of(name, a, keys):
        return name_value(name, list(a), keys) if a else {}

    # ---------- bit packing core ----------
    def bit_positions(name, start, size, order, nbytes):
        pos = []
        p = start
        for _ in range(size):
            if p < 0 or p >= 8 * nbytes:
                err(name, "ترکیب نامعتبر بیت آغاز و اندازهٔ "
                    "سیگنال و ترتیب بایت")
            pos.append(p)
            if order == "LittleEndian":
                p += 1
            else:  # BigEndian: up within byte, then bit 0
                # of the previous byte (LSB-first counting)
                p = p - 15 if p % 8 == 7 else p + 1
        return pos

    def pack_bits(name, data, value_bits, start, size, order):
        pos = bit_positions(name, start, size, order,
                            len(data))
        for i, p in enumerate(pos):
            byte, bit = p // 8, p % 8
            if (value_bits >> i) & 1:
                data[byte] |= (1 << bit)
            else:
                data[byte] &= ~(1 << bit)
        return data

    def unpack_bits(name, data, start, size, order):
        pos = bit_positions(name, start, size, order,
                            len(data))
        bits = 0
        for i, p in enumerate(pos):
            if (data[p // 8] >> (p % 8)) & 1:
                bits |= (1 << i)
        return bits

    def dbc_be_lsb_start(msb_start, size):
        p = msb_start
        for _ in range(size - 1):
            p = p + 15 if p % 8 == 0 else p - 1
        return p

    # ---------- DBC parsing ----------
    def parse_dbc(name, path):
        try:
            with open(path, "r", encoding="utf-8",
                      errors="replace") as fh:
                lines = fh.read().splitlines()
        except OSError:
            err(name, f"فایل پایگاه داده یافت نشد: {path}")
        nodes = []
        node_comments = {}
        messages = []
        by_raw_id = {}
        val_tables = {}
        msg_comments = {}
        sig_comments = {}
        attributes = {}
        sig_valtypes = {}
        cur = None
        num = r"[-+0-9.eE]+"
        for raw in lines:
            line = raw.strip()
            m = re.match(r"BU_:\s*(.*)$", line)
            if m:
                nodes = m.group(1).split()
                continue
            m = re.match(r"BO_\s+(\d+)\s+(\S+)\s*:\s*(\d+)"
                         r"\s+(\S+)", line)
            if m:
                raw_id = int(m.group(1))
                extended = bool(raw_id & 0x80000000)
                msg = {
                    "raw_id": raw_id,
                    "id": raw_id & 0x1FFFFFFF if extended
                    else raw_id,
                    "extended": extended,
                    "name": m.group(2),
                    "length": int(m.group(3)),
                    "sender": m.group(4),
                    "signals": [],
                    "comment": "",
                }
                messages.append(msg)
                by_raw_id[raw_id] = msg
                cur = msg
                continue
            m = re.match(
                r"SG_\s+(\S+?)(?:\s+(M|m\d+))?\s*:\s*"
                r"(\d+)\|(\d+)@([01])([+-])\s*"
                r"\(\s*(%s)\s*,\s*(%s)\s*\)\s*"
                r"\[\s*(%s)\s*\|\s*(%s)\s*\]\s*"
                r'"([^"]*)"\s*(.*)$' % (num, num, num, num),
                line)
            if m and cur is not None:
                mux = m.group(2)
                order = "LittleEndian" if m.group(5) == "1" \
                    else "BigEndian"
                start_dbc = int(m.group(3))
                size = int(m.group(4))
                start = start_dbc if order == "LittleEndian" \
                    else dbc_be_lsb_start(start_dbc, size)
                rx = [r for r in re.split(r"[,\s]+",
                                          m.group(12).strip())
                      if r and r != "Vector__XXX"]
                cur["signals"].append({
                    "name": m.group(1),
                    "start": start,
                    "start_dbc": start_dbc,
                    "size": size,
                    "order": order,
                    "signed": m.group(6) == "-",
                    "factor": float(m.group(7)),
                    "offset": float(m.group(8)),
                    "minimum": float(m.group(9)),
                    "maximum": float(m.group(10)),
                    "units": m.group(11),
                    "rx": rx,
                    "mux": mux,
                    "comment": "",
                    "valtype": 0,
                    "value_table": [],
                })
                continue
            m = re.match(r"VAL_\s+(\d+)\s+(\S+)\s+(.*?)\s*;",
                         line)
            if m:
                pairs = re.findall(r'(-?\d+)\s+"([^"]*)"',
                                   m.group(3))
                val_tables[(int(m.group(1)), m.group(2))] = \
                    [(int(v), t) for v, t in pairs]
                continue
            m = re.match(r'CM_\s+BO_\s+(\d+)\s+"([^"]*)"',
                         line)
            if m:
                msg_comments[int(m.group(1))] = m.group(2)
                continue
            m = re.match(r'CM_\s+SG_\s+(\d+)\s+(\S+)\s+'
                         r'"([^"]*)"', line)
            if m:
                sig_comments[(int(m.group(1)),
                              m.group(2))] = m.group(3)
                continue
            m = re.match(r'CM_\s+BU_\s+(\S+)\s+"([^"]*)"',
                         line)
            if m:
                node_comments[m.group(1)] = m.group(2)
                continue
            m = re.match(r"SIG_VALTYPE_\s+(\d+)\s+(\S+)\s*:"
                         r"\s*(\d+)", line)
            if m:
                sig_valtypes[(int(m.group(1)),
                              m.group(2))] = int(m.group(3))
                continue
            m = re.match(r'BA_\s+"([^"]+)"\s+(.*?)\s*;', line)
            if m:
                attributes[m.group(1)] = m.group(2).strip()
                continue
        for msg in messages:
            msg["comment"] = msg_comments.get(msg["raw_id"],
                                              "")
            for sig in msg["signals"]:
                sig["comment"] = sig_comments.get(
                    (msg["raw_id"], sig["name"]), "")
                sig["valtype"] = sig_valtypes.get(
                    (msg["raw_id"], sig["name"]), 0)
                sig["value_table"] = val_tables.get(
                    (msg["raw_id"], sig["name"]), [])
            msg["protocol"] = "CAN FD" if msg["length"] > 8 \
                else "CAN"
        return {"nodes": nodes,
                "node_comments": node_comments,
                "messages": messages,
                "attributes": attributes}

    def sig_class(sig):
        if sig["valtype"] == 1:
            return "single"
        if sig["valtype"] == 2:
            return "double"
        for bits in (8, 16, 32, 64):
            if sig["size"] <= bits:
                return ("int" if sig["signed"] else "uint") \
                    + str(bits)
        return "uint64"

    def signal_info_dict(sig):
        vt = sig["value_table"]
        return {
            "Name": sig["name"],
            "Comment": sig["comment"],
            "StartBit": np.array([[float(sig["start"])]]),
            "SignalSize": np.array([[float(sig["size"])]]),
            "ByteOrder": sig["order"],
            "Signed": np.array([[float(sig["signed"])]]),
            "ValueType": "Float" if sig["valtype"] else
            "Integer",
            "Class": sig_class(sig),
            "Factor": np.array([[sig["factor"]]]),
            "Offset": np.array([[sig["offset"]]]),
            "Minimum": np.array([[sig["minimum"]]]),
            "Maximum": np.array([[sig["maximum"]]]),
            "Units": sig["units"],
            "ValueTable": struct_col(
                ["Value", "Text"],
                [{"Value": np.array([[float(v)]]),
                  "Text": t} for v, t in vt]),
            "Multiplexor": np.array(
                [[1.0 if sig["mux"] == "M" else 0.0]]),
            "Multiplexed": np.array(
                [[1.0 if sig["mux"] and sig["mux"] != "M"
                  else 0.0]]),
            "MultiplexMode": np.array(
                [[float(sig["mux"][1:]) if sig["mux"]
                  and sig["mux"] != "M" else 0.0]]),
            "RxNodes": cell_col(sig["rx"]),
            "Attributes": cell_col([]),
            "AttributeInfo": struct_col(
                ["Name", "Value"], []),
        }

    SIG_FIELDS = ["Name", "Comment", "StartBit",
                  "SignalSize", "ByteOrder", "Signed",
                  "ValueType", "Class", "Factor", "Offset",
                  "Minimum", "Maximum", "Units",
                  "ValueTable", "Multiplexor",
                  "Multiplexed", "MultiplexMode", "RxNodes",
                  "Attributes", "AttributeInfo"]
    MSG_FIELDS = ["Name", "ProtocolMode", "Comment", "ID",
                  "Extended", "J1939", "Length", "DLC",
                  "BRS", "Signals", "SignalInfo",
                  "TxNodes", "Attributes", "AttributeInfo"]

    def dlc_of(length):
        table = {12: 9, 16: 10, 20: 11, 24: 12, 32: 13,
                 48: 14, 64: 15}
        return table.get(length, length)

    def message_info_dict(msg):
        return {
            "Name": msg["name"],
            "ProtocolMode": msg["protocol"],
            "Comment": msg["comment"],
            "ID": np.array([[float(msg["id"])]]),
            "Extended": np.array(
                [[1.0 if msg["extended"] else 0.0]]),
            "J1939": np.zeros((0, 0)),
            "Length": np.array([[float(msg["length"])]]),
            "DLC": np.array([[float(dlc_of(msg["length"]))]]),
            "BRS": np.array([[0.0]]),
            "Signals": cell_col(
                [s["name"] for s in msg["signals"]]),
            "SignalInfo": struct_col(
                SIG_FIELDS,
                [signal_info_dict(s)
                 for s in msg["signals"]]),
            "TxNodes": cell_col(
                [] if msg["sender"] == "Vector__XXX"
                else [msg["sender"]]),
            "Attributes": cell_col([]),
            "AttributeInfo": struct_col(
                ["Name", "Value"], []),
        }

    def db_fields_of(name, v):
        if cls_of(v) != "canDatabase":
            err(name, "پایگاه دادهٔ CAN باشد "
                "(canDatabase)")
        return fields_of(v)

    def find_msg(name, db, key, extended=None):
        for msg in db["messages"]:
            if isinstance(key, str):
                if msg["name"] == key:
                    return msg
            elif msg["id"] == key and \
                    msg["extended"] == bool(extended):
                return msg
        err(name, "پیام در پایگاه داده یافت نشد")

    # ---------- signal encode/decode ----------
    def decode_signal(name, data, sig):
        bits = unpack_bits(name, data, sig["start"],
                           sig["size"], sig["order"])
        if sig["valtype"] == 1 and sig["size"] == 32:
            return _struct.unpack(
                "<f", _struct.pack("<I", bits & 0xFFFFFFFF))[0]
        if sig["valtype"] == 2 and sig["size"] == 64:
            return _struct.unpack(
                "<d", _struct.pack("<Q", bits))[0]
        raw = bits
        if sig["signed"] and bits >= (1 << (sig["size"] - 1)):
            raw = bits - (1 << sig["size"])
        return raw * sig["factor"] + sig["offset"]

    def encode_signal(name, data, sig, physical):
        if sig["valtype"] == 1 and sig["size"] == 32:
            bits = _struct.unpack(
                "<I", _struct.pack("<f", float(physical)))[0]
        elif sig["valtype"] == 2 and sig["size"] == 64:
            bits = _struct.unpack(
                "<Q", _struct.pack("<d", float(physical)))[0]
        else:
            if sig["factor"] == 0:
                err(name, "Factor سیگنال صفر است")
            raw = int(round((float(physical)
                             - sig["offset"]) / sig["factor"]))
            if sig["signed"]:
                lo = -(1 << (sig["size"] - 1))
                hi = (1 << (sig["size"] - 1)) - 1
            else:
                lo, hi = 0, (1 << sig["size"]) - 1
            raw = max(lo, min(hi, raw))
            bits = raw % (1 << sig["size"])
        return pack_bits(name, data, bits, sig["start"],
                         sig["size"], sig["order"])

    def signals_struct(name, data, msg_def):
        pairs = [(s["name"],
                  np.array([[decode_signal(name, data, s)]]))
                 for s in msg_def["signals"]]
        return struct_of(pairs) if pairs else \
            StructArray([], [[]])

    # ---------- message ----------
    def make_message(protocol, mid, extended, length,
                     msg_def=None, db_struct=None, db=None):
        data = np.zeros((1, length), dtype=np.uint8)
        signals = np.zeros((0, 0))
        if msg_def is not None:
            signals = signals_struct(
                "canMessage", bytearray(length), msg_def)
        return struct_of([
            ("ProtocolMode", protocol),
            ("ID", np.array([[float(mid)]])),
            ("Extended", np.array(
                [[1.0 if extended else 0.0]])),
            ("Name", msg_def["name"] if msg_def else ""),
            ("Timestamp", np.array([[0.0]])),
            ("Data", data),
            ("Signals", signals),
            ("Length", np.array([[float(length)]])),
            ("DLC", np.array([[float(dlc_of(length))]])),
            ("BRS", np.array([[0.0]])),
            ("ESI", np.array([[0.0]])),
            ("Error", np.array([[0.0]])),
            ("Remote", np.array([[0.0]])),
            ("Database", db_struct if db_struct is not None
             else np.zeros((0, 0))),
            ("UserData", np.zeros((0, 0))),
            ("Db558", db),
            ("MsgDef558", msg_def),
            (CLS, "canMessage"),
        ])

    def msg_dicts(name, v):
        if isinstance(v, StructArray) and v.size >= 1 and \
                all(d.get(CLS) == "canMessage"
                    for d in v.flat_column_major()):
            return v.flat_column_major()
        err(name, "پیام CAN باشد (canMessage)")

    def data_bytes(name, f):
        a = arr_of(name, f.get("Data"), "Data").ravel()
        length = int(scalar_of(name, f.get("Length"),
                               "Length"))
        if a.size != length:
            err(name, "شمار بایت‌های Data با Length "
                "نمی‌خواند")
        if np.any(a < 0) or np.any(a > 255) or \
                np.any(a != np.round(a)):
            err(name, "Data بایت‌های uint8 باشد")
        return bytearray(int(x) for x in a)

    def sync_signals_from_data(name, f):
        if f.get("MsgDef558") is not None:
            f["Signals"] = signals_struct(
                name, data_bytes(name, f), f["MsgDef558"])

    def sync_data_from_signals(name, f):
        msg_def = f.get("MsgDef558")
        sig = f.get("Signals")
        if msg_def is None or not isinstance(sig, StructArray):
            return
        sf = fields_of(sig)
        if sf is None:
            return
        data = data_bytes(name, f)
        for s in msg_def["signals"]:
            if s["name"] in sf:
                encode_signal(
                    name, data, s,
                    scalar_of(name, sf[s["name"]], s["name"]))
        f["Data"] = np.array([list(data)], dtype=np.uint8) \
            if data else np.zeros((1, 0), dtype=np.uint8)

    def can_message(name, protocol_default):
        def fn(it, a):
            if a and cls_of(a[0]) == "canDatabase":
                if len(a) != 2:
                    err(name, f"{name}(candb,messagename) "
                        "می‌خواهد")
                dbf = db_fields_of(name, a[0])
                msg_name = text_arg(name, a[1], "messagename")
                msg_def = find_msg(name, dbf["Db558"],
                                   msg_name)
                return make_message(
                    msg_def["protocol"], msg_def["id"],
                    msg_def["extended"], msg_def["length"],
                    msg_def, a[0], dbf["Db558"])
            if len(a) < 3:
                err(name, f"{name}(id,extended,datalength) "
                    "می‌خواهد")
            opts = opts_of(name, a[3:], ["ProtocolMode"])
            protocol = protocol_default
            if "ProtocolMode" in opts:
                protocol = text_arg(
                    name, opts["ProtocolMode"], "ProtocolMode",
                    ["CAN", "CAN FD"])
            mid = int_of(name, a[0], "id", 0)
            extended = bool_of(name, a[1], "extended")
            limit = 536870911 if extended else 2047
            if mid > limit:
                err(name, f"id برای شناسهٔ "
                    f"{'گسترده' if extended else 'استاندارد'} "
                    f"حداکثر {limit} باشد")
            length = int_of(name, a[2], "datalength", 0)
            if protocol == "CAN":
                if length > 8:
                    err(name, "datalength در CAN از ۰ تا ۸ "
                        "باشد")
            elif length not in (0, 1, 2, 3, 4, 5, 6, 7, 8,
                                12, 16, 20, 24, 32, 48, 64):
                err(name, "datalength در CAN FD از میان ۰ تا "
                    "۸ و 12 و 16 و 20 و 24 و 32 و 48 و 64 "
                    "باشد")
            return make_message(protocol, mid, extended,
                                length)
        return fn

    # ---------- pack / unpack ----------
    def pack(it, a):
        name = "pack"
        if len(a) != 5:
            err(name, "pack(message,value,startbit,"
                "signalsize,byteorder) می‌خواهد")
        f = msg_dicts(name, a[0])[0]
        start = int_of(name, a[2], "startbit", 0)
        size = int_of(name, a[3], "signalsize", 1, 64)
        order = text_arg(name, a[4], "byteorder",
                         ["LittleEndian", "BigEndian"])
        v = a[1]
        va = arr_of(name, v, "value")
        if va.size != 1:
            err(name, "value اسکالر باشد")
        raw_arr = as_array(v)
        dtype = getattr(raw_arr, "dtype", None)
        if dtype is not None and dtype.kind == "f":
            x = float(raw_arr.ravel()[0])
            if dtype == np.float32 and size == 32:
                bits = _struct.unpack(
                    "<I", _struct.pack("<f", x))[0]
            elif dtype == np.float64 and size == 64:
                bits = _struct.unpack(
                    "<Q", _struct.pack("<d", x))[0]
            elif x == int(x) and abs(x) < 2 ** 63:
                bits = int(x) % (1 << size)
            else:
                err(name, "value اعشاری با signalsize "
                    "هم‌اندازه باشد (single با 32 و double "
                    "با 64)")
        elif dtype is not None and dtype.kind in "iu":
            bits = int(raw_arr.ravel()[0]) % (1 << size)
        elif dtype is not None and dtype.kind == "b":
            bits = int(bool(raw_arr.ravel()[0]))
        else:
            x = scalar_of(name, v, "value")
            if x != int(x):
                err(name, "value صحیح یا گونه‌دار باشد")
            bits = int(x) % (1 << size)
        data = data_bytes(name, f)
        pack_bits(name, data, bits, start, size, order)
        f["Data"] = np.array([list(data)], dtype=np.uint8) \
            if data else np.zeros((1, 0), dtype=np.uint8)
        sync_signals_from_data(name, f)
        return np.zeros((0, 0))

    def unpack(it, a):
        name = "unpack"
        if len(a) != 5:
            err(name, "unpack(message,startbit,signalsize,"
                "byteorder,datatype) می‌خواهد")
        f = msg_dicts(name, a[0])[0]
        start = int_of(name, a[1], "startbit", 0)
        size = int_of(name, a[2], "signalsize", 1, 64)
        order = text_arg(name, a[3], "byteorder",
                         ["LittleEndian", "BigEndian"])
        dtype_name = text_arg(
            name, a[4], "datatype",
            ["uint8", "int8", "uint16", "int16", "uint32",
             "int32", "uint64", "int64", "single", "double"])
        bits = unpack_bits(name, data_bytes(name, f),
                           start, size, order)
        if dtype_name == "single":
            if size != 32:
                err(name, "single به signalsize برابر 32 "
                    "می‌خواهد")
            return np.array(
                [[_struct.unpack(
                    "<f", _struct.pack(
                        "<I", bits & 0xFFFFFFFF))[0]]],
                dtype=np.float32)
        if dtype_name == "double":
            if size != 64:
                err(name, "double به signalsize برابر 64 "
                    "می‌خواهد")
            return np.array(
                [[_struct.unpack(
                    "<d", _struct.pack("<Q", bits))[0]]])
        signed = dtype_name.startswith("int")
        value = bits
        if signed and size >= 1 and \
                bits >= (1 << (size - 1)):
            value = bits - (1 << size)
        return np.array([[value]],
                        dtype=np.dtype(dtype_name))

    # ---------- database ----------
    def can_database(it, a):
        name = "canDatabase"
        if len(a) != 1:
            err(name, "canDatabase(dbcFile) می‌خواهد")
        path = text_arg(name, a[0], "dbcFile")
        if not path.lower().endswith(".dbc"):
            err(name, "dbcFile پسوند .dbc داشته باشد")
        if not os.path.isfile(path):
            err(name, f"فایل پایگاه داده یافت نشد: {path}")
        db = parse_dbc(name, path)
        base = os.path.splitext(os.path.basename(path))[0]
        attr_names = sorted(db["attributes"])
        return struct_of([
            ("Name", base),
            ("Path", os.path.abspath(path)),
            ("Nodes", cell_col(db["nodes"])),
            ("NodeInfo", struct_col(
                ["Name", "Comment", "Attributes",
                 "AttributeInfo"],
                [{"Name": n,
                  "Comment": db["node_comments"].get(n, ""),
                  "Attributes": cell_col([]),
                  "AttributeInfo": struct_col(
                      ["Name", "Value"], [])}
                 for n in db["nodes"]])),
            ("Messages", cell_col(
                [m["name"] for m in db["messages"]])),
            ("MessageInfo", struct_col(
                MSG_FIELDS,
                [message_info_dict(m)
                 for m in db["messages"]])),
            ("Attributes", cell_col(attr_names)),
            ("AttributeInfo", struct_col(
                ["Name", "Value"],
                [{"Name": k, "Value": db["attributes"][k]}
                 for k in attr_names])),
            ("UserData", np.zeros((0, 0))),
            ("Db558", db),
            (CLS, "canDatabase"),
        ])

    def message_info(it, a):
        name = "messageInfo"
        if not 1 <= len(a) <= 3:
            err(name, "messageInfo(candb[,msgName|id,"
                "msgIsExtended]) می‌خواهد")
        db = db_fields_of(name, a[0])["Db558"]
        if len(a) == 1:
            return struct_col(
                MSG_FIELDS,
                [message_info_dict(m) for m in db["messages"]])
        if text_of(a[1]) is not None:
            msg = find_msg(name, db, text_arg(name, a[1],
                                              "msgName"))
        else:
            if len(a) != 3:
                err(name, "messageInfo با id به "
                    "msgIsExtended می‌خواهد")
            msg = find_msg(name, db,
                           int_of(name, a[1], "id", 0),
                           bool_of(name, a[2],
                                   "msgIsExtended"))
        return struct_of(list(message_info_dict(msg).items()))

    def signal_info(it, a):
        name = "signalInfo"
        if not 2 <= len(a) <= 4:
            err(name, "signalInfo(candb,msgName) یا "
                "signalInfo(candb,id,extended[,signalName]) "
                "می‌خواهد")
        db = db_fields_of(name, a[0])["Db558"]
        sig_name = None
        if text_of(a[1]) is not None:
            msg = find_msg(name, db, text_arg(name, a[1],
                                              "msgName"))
            if len(a) == 3:
                sig_name = text_arg(name, a[2], "signalName")
            elif len(a) != 2:
                err(name, "signalInfo(candb,msgName"
                    "[,signalName]) می‌خواهد")
        else:
            if len(a) < 3:
                err(name, "signalInfo با id به extended "
                    "می‌خواهد")
            msg = find_msg(name, db,
                           int_of(name, a[1], "id", 0),
                           bool_of(name, a[2], "extended"))
            if len(a) == 4:
                sig_name = text_arg(name, a[3], "signalName")
        sigs = msg["signals"]
        if sig_name is not None:
            sigs = [s for s in sigs if s["name"] == sig_name]
            if not sigs:
                err(name, "سیگنال در پیام یافت نشد")
            return struct_of(
                list(signal_info_dict(sigs[0]).items()))
        return struct_col(
            SIG_FIELDS,
            [signal_info_dict(s) for s in sigs])

    def node_info(it, a):
        name = "nodeInfo"
        if not 1 <= len(a) <= 2:
            err(name, "nodeInfo(candb[,nodeName]) می‌خواهد")
        db = db_fields_of(name, a[0])["Db558"]
        nodes = db["nodes"]
        if len(a) == 2:
            want = text_arg(name, a[1], "nodeName")
            nodes = [n for n in nodes if n == want]
            if not nodes:
                err(name, "گره در پایگاه داده یافت نشد")
        dicts = [{"Name": n,
                  "Comment": db["node_comments"].get(n, ""),
                  "Attributes": cell_col([]),
                  "AttributeInfo": struct_col(
                      ["Name", "Value"], [])}
                 for n in nodes]
        fields = ["Name", "Comment", "Attributes",
                  "AttributeInfo"]
        if len(a) == 2:
            return struct_of(list(dicts[0].items()))
        return struct_col(fields, dicts)

    def attribute_info(it, a):
        name = "attributeInfo"
        if not 1 <= len(a) <= 2:
            err(name, "attributeInfo(candb[,attributeName]) "
                "می‌خواهد")
        db = db_fields_of(name, a[0])["Db558"]
        names = sorted(db["attributes"])
        if len(a) == 2:
            want = text_arg(name, a[1], "attributeName")
            names = [n for n in names if n == want]
            if not names:
                err(name, "ویژگی در پایگاه داده یافت نشد")
        dicts = [{"Name": n, "Value": db["attributes"][n]}
                 for n in names]
        if len(a) == 2:
            return struct_of(list(dicts[0].items()))
        return struct_col(["Name", "Value"], dicts)

    def value_table_text(it, a):
        name = "valueTableText"
        if len(a) != 4:
            err(name, "valueTableText(db,MsgName,SignalName,"
                "TableVal) می‌خواهد")
        db = db_fields_of(name, a[0])["Db558"]
        msg = find_msg(name, db, text_arg(name, a[1],
                                          "MsgName"))
        sig_name = text_arg(name, a[2], "SignalName")
        table_val = scalar_of(name, a[3], "TableVal")
        for sig in msg["signals"]:
            if sig["name"] == sig_name:
                for v, t in sig["value_table"]:
                    if v == table_val:
                        return t
                return ""
        err(name, "سیگنال در پیام یافت نشد")

    def attach_database(it, a):
        name = "attachDatabase"
        if len(a) != 2:
            err(name, "attachDatabase(message,database) "
                "می‌خواهد")
        dicts = msg_dicts(name, a[0])
        empty = isinstance(a[1], np.ndarray) and \
            a[1].size == 0
        if empty:
            for f in dicts:
                f["Database"] = np.zeros((0, 0))
                f["Db558"] = None
                f["MsgDef558"] = None
                f["Signals"] = np.zeros((0, 0))
                f["Name"] = ""
            return np.zeros((0, 0))
        dbf = db_fields_of(name, a[1])
        db = dbf["Db558"]
        for f in dicts:
            f["Database"] = a[1]
            f["Db558"] = db
            mid = int(scalar_of(name, f["ID"], "ID"))
            ext = bool(scalar_of(name, f["Extended"],
                                 "Extended"))
            match = [m for m in db["messages"]
                     if m["id"] == mid
                     and m["extended"] == ext]
            if match:
                f["MsgDef558"] = match[0]
                f["Name"] = match[0]["name"]
                if int(scalar_of(name, f["Length"],
                                 "Length")) == \
                        match[0]["length"]:
                    sync_signals_from_data(name, f)
            else:
                f["MsgDef558"] = None
        return np.zeros((0, 0))

    # ---------- channel ----------
    def filter_history(state):
        def part(kind):
            mode = state["filter"][kind][0]
            label = {"all": "Allow All", "only": "Allow Only",
                     "block": "Block All"}[mode]
            return f"{kind} ID Filter: {label}"
        return part("Standard") + " | " + part("Extended")

    def sync_channel(f):
        state = f["State558"]
        f["Running"] = np.array(
            [[1.0 if state["running"] else 0.0]])
        f["MessagesAvailable"] = np.array(
            [[float(len(state["queue"]))]])
        f["MessagesReceived"] = np.array(
            [[float(state["rx"])]])
        f["MessagesTransmitted"] = np.array(
            [[float(state["tx"])]])
        f["FilterHistory"] = filter_history(state)
        f["BusSpeed"] = np.array([[float(state["bus_speed"])]])
        f["ArbitrationBusSpeed"] = np.array(
            [[float(state["arb_speed"])]])
        f["DataBusSpeed"] = np.array(
            [[float(state["data_speed"])]])

    def make_channel(name, protocol):
        def fn(it, a):
            if not 2 <= len(a) <= 5:
                err(name, f"{name}(vendor,device[,index]) "
                    "می‌خواهد")
            vendor = text_arg(name, a[0], "vendor")
            device = text_arg(name, a[1], "device")
            rest = list(a[2:])
            index = 1
            if rest and text_of(rest[0]) is None:
                index = int_of(name, rest[0], "index", 1)
                rest = rest[1:]
            opts = opts_of(name, rest, ["ProtocolMode"])
            if "ProtocolMode" in opts:
                protocol_want = text_arg(
                    name, opts["ProtocolMode"], "ProtocolMode",
                    ["CAN", "CAN FD"])
                if protocol_want != protocol:
                    err(name, "ProtocolMode با سازنده "
                        "نمی‌خواند")
            if vendor.lower() != "mathworks":
                err(name, "سخت‌افزار CAN در این محیط نیست؛ "
                    "فقط کانال مجازی MathWorks ساخته شده "
                    "است")
            device_norm = device.lower().replace("_", " ") \
                .strip()
            if not device_norm.startswith("virtual"):
                err(name, "دستگاه مجازی MathWorks باشد "
                    "('Virtual 1')")
            if index not in (1, 2):
                err(name, "کانال مجازی MathWorks شاخص 1 یا "
                    "2 دارد")
            state = {
                "running": False, "queue": [], "rx": 0,
                "tx": 0,
                "filter": {"Standard": ("all", None),
                           "Extended": ("all", None)},
                "bus_speed": 500000, "arb_speed": 500000,
                "data_speed": 2000000,
                "protocol": protocol,
                "device_norm": device_norm,
                "index": index, "start_clock": None,
            }
            BUS.setdefault((protocol, device_norm),
                           {})[index] = state
            f_pairs = [
                ("DeviceVendor", "MathWorks"),
                ("Device", device),
                ("DeviceChannelIndex",
                 np.array([[float(index)]])),
                ("ChannelIndex", np.array([[float(index)]])),
                ("DeviceSerialNumber", np.array([[0.0]])),
                ("ProtocolMode", protocol),
                ("Running", np.array([[0.0]])),
                ("MessagesAvailable", np.array([[0.0]])),
                ("MessagesReceived", np.array([[0.0]])),
                ("MessagesTransmitted", np.array([[0.0]])),
                ("InitializationAccess", np.array([[1.0]])),
                ("FilterHistory", filter_history(state)),
                ("BusStatus", "N/A"),
                ("SilentMode", np.array([[0.0]])),
                ("BusSpeed", np.array([[500000.0]])),
                ("ArbitrationBusSpeed",
                 np.array([[500000.0]])),
                ("DataBusSpeed", np.array([[2000000.0]])),
                ("Database", np.zeros((0, 0))),
                ("UserData", np.zeros((0, 0))),
                ("State558", state),
                (CLS, "canChannel"),
            ]
            ch = struct_of(f_pairs)
            sync_channel(fields_of(ch))
            return ch
        return fn

    def channel_fields(name, v):
        if cls_of(v) != "canChannel":
            err(name, "کانال CAN باشد (canChannel)")
        return fields_of(v)

    def channel_list(protocol):
        def fn(it, a):
            if a:
                err("canChannelList", "بی‌آرگومان است")
            names = ["Vendor", "Device", "Channel",
                     "DeviceModel", "ProtocolMode",
                     "SerialNumber"]
            cols = [cell_col(["MathWorks", "MathWorks"]),
                    cell_col(["Virtual 1", "Virtual 1"]),
                    np.array([[1.0], [2.0]]),
                    cell_col(["Virtual", "Virtual"]),
                    cell_col([protocol, protocol]),
                    np.array([[0.0], [0.0]])]
            return TableArray(names, cols)
        return fn

    def start(it, a):
        name = "start"
        if len(a) != 1:
            err(name, "start(canch) می‌خواهد")
        f = channel_fields(name, a[0])
        state = f["State558"]
        if state["running"]:
            err(name, "کانال از پیش آنلاین است")
        state["running"] = True
        state["start_clock"] = time.monotonic()
        sync_channel(f)
        return np.zeros((0, 0))

    def stop(it, a):
        name = "stop"
        if len(a) != 1:
            err(name, "stop(canch) می‌خواهد")
        f = channel_fields(name, a[0])
        f["State558"]["running"] = False
        sync_channel(f)
        return np.zeros((0, 0))

    def config_bus_speed(it, a):
        name = "configBusSpeed"
        if len(a) not in (2, 3):
            err(name, "configBusSpeed(canch,speed) یا "
                "configBusSpeed(canch,arbitrationSpeed,"
                "dataSpeed) می‌خواهد")
        f = channel_fields(name, a[0])
        state = f["State558"]
        if state["running"]:
            err(name, "سرعت باس پیش از start تنظیم شود")
        if state["protocol"] == "CAN FD":
            if len(a) != 3:
                err(name, "CAN FD سرعت داوری و داده "
                    "می‌خواهد")
            state["arb_speed"] = int_of(
                name, a[1], "arbitrationSpeed", 1)
            state["data_speed"] = int_of(
                name, a[2], "dataSpeed", 1)
            state["bus_speed"] = state["arb_speed"]
        else:
            if len(a) != 2:
                err(name, "CAN یک سرعت می‌خواهد")
            state["bus_speed"] = int_of(name, a[1],
                                        "speed", 1)
            state["arb_speed"] = state["bus_speed"]
        sync_channel(f)
        return np.zeros((0, 0))

    def filter_passes(state, f):
        kind = "Extended" if scalar_of(
            "transmit", f["Extended"], "Extended") \
            else "Standard"
        mode, allowed = state["filter"][kind]
        if mode == "all":
            return True
        if mode == "block":
            return False
        mid = int(scalar_of("transmit", f["ID"], "ID"))
        return mid in allowed or f.get("Name") in allowed

    def copy_message(f):
        g = dict(f)
        data = f["Data"]
        g["Data"] = np.array(data, dtype=np.uint8) \
            if isinstance(data, np.ndarray) else data
        return g

    def transmit(it, a):
        name = "transmit"
        if len(a) != 2:
            err(name, "transmit(canch,message) می‌خواهد")
        f = channel_fields(name, a[0])
        state = f["State558"]
        if not state["running"]:
            err(name, "کانال آنلاین نیست؛ نخست start")
        dicts = msg_dicts(name, a[1])
        peers = BUS.get((state["protocol"],
                         state["device_norm"]), {})
        for msg in dicts:
            if msg["ProtocolMode"] != state["protocol"]:
                err(name, "ProtocolMode پیام با کانال "
                    "نمی‌خواند")
            sync_data_from_signals(name, msg)
            for index, peer in peers.items():
                if peer is state or not peer["running"]:
                    continue
                if not filter_passes(peer, msg):
                    continue
                got = copy_message(msg)
                elapsed = 0.0
                if peer["start_clock"] is not None:
                    elapsed = time.monotonic() \
                        - peer["start_clock"]
                got["Timestamp"] = np.array([[elapsed]])
                peer["queue"].append(got)
                peer["rx"] += 1
            state["tx"] += 1
        sync_channel(f)
        return np.zeros((0, 0))

    def receive(it, a):
        name = "receive"
        if len(a) < 1:
            err(name, "receive(canch[,count]) می‌خواهد")
        f = channel_fields(name, a[0])
        state = f["State558"]
        if not state["running"]:
            err(name, "کانال آنلاین نیست؛ نخست start")
        count = math.inf
        rest = list(a[1:])
        if rest and text_of(rest[0]) is None:
            count = scalar_of(name, rest[0], "count")
            if count < 0 or (math.isfinite(count)
                             and count != int(count)):
                err(name, "count نامنفی صحیح یا Inf باشد")
            rest = rest[1:]
        opts = opts_of(name, rest, ["OutputFormat"])
        if "OutputFormat" in opts:
            fmt = text_arg(name, opts["OutputFormat"],
                           "OutputFormat",
                           ["message", "timetable"])
            if fmt == "timetable":
                err(name, "خروجی timetable ساخته نشده است؛ "
                    "آرایهٔ پیام برگردانده می‌شود")
        n = len(state["queue"]) if math.isinf(count) \
            else min(int(count), len(state["queue"]))
        got = state["queue"][:n]
        state["queue"] = state["queue"][n:]
        db_struct = f.get("Database")
        if isinstance(db_struct, StructArray) and \
                cls_of(db_struct) == "canDatabase":
            db = fields_of(db_struct)["Db558"]
            for msg in got:
                match = [m for m in db["messages"]
                         if m["id"] == int(scalar_of(
                             name, msg["ID"], "ID"))
                         and m["extended"] == bool(
                             scalar_of(name, msg["Extended"],
                                       "Extended"))]
                if match:
                    msg["Database"] = db_struct
                    msg["Db558"] = db
                    msg["MsgDef558"] = match[0]
                    msg["Name"] = match[0]["name"]
                    sync_signals_from_data(name, msg)
        sync_channel(f)
        if not got:
            empty = make_message(state["protocol"], 0,
                                 False, 0)
            return StructArray(empty.fields, [])
        fields = list(got[0].keys())
        return StructArray(fields, [[g] for g in got])

    def filter_fn(mode):
        def fn(it, a):
            name = {"all": "filterAllowAll",
                    "only": "filterAllowOnly",
                    "block": "filterBlockAll"}[mode]
            if len(a) not in (2, 3):
                err(name, f"{name}(canch,...) می‌خواهد")
            f = channel_fields(name, a[0])
            state = f["State558"]
            if mode == "only" and len(a) == 2:
                names = text_list(name, a[1], "name")
                db_struct = f.get("Database")
                allowed = set(names)
                if isinstance(db_struct, StructArray) and \
                        cls_of(db_struct) == "canDatabase":
                    db = fields_of(db_struct)["Db558"]
                    for msg_name in names:
                        msg = find_msg(name, db, msg_name)
                        kind = "Extended" if msg["extended"] \
                            else "Standard"
                        cur_mode, cur = state["filter"][kind]
                        keep = set(cur) if cur_mode == "only" \
                            and cur else set()
                        keep.add(msg["id"])
                        keep.add(msg_name)
                        state["filter"][kind] = ("only", keep)
                else:
                    for kind in ("Standard", "Extended"):
                        state["filter"][kind] = \
                            ("only", set(allowed))
                sync_channel(f)
                return np.zeros((0, 0))
            if mode == "only":
                ids = arr_of(name, a[1], "IDs").ravel()
                kind = text_arg(name, a[2], "type",
                                ["Standard", "Extended"])
                allowed = set()
                for x in ids.astype(float):
                    if x != int(x) or x < 0:
                        err(name, "IDs صحیح نامنفی باشد")
                    allowed.add(int(x))
                state["filter"][kind] = ("only", allowed)
            else:
                kind = text_arg(name, a[1], "type",
                                ["Standard", "Extended"])
                state["filter"][kind] = (mode, None)
            sync_channel(f)
            return np.zeros((0, 0))
        return fn

    # ---------- extract ----------
    def match_selector(name, a):
        if len(a) == 1:
            return ("names", text_list(name, a[0], "name"))
        if len(a) == 2:
            ids = arr_of(name, a[0], "id").ravel()
            exts = arr_of(name, a[1], "extended").ravel()
            if ids.size != exts.size:
                err(name, "id و extended هم‌اندازه باشند")
            pairs = set()
            for x, e in zip(ids.astype(float),
                            exts.astype(float)):
                pairs.add((int(x), bool(e)))
            return ("ids", pairs)
        err(name, "گزینش با نام یا id و extended باشد")

    def matches(f, selector):
        kind, allowed = selector
        if kind == "names":
            return f.get("Name") in allowed
        mid = int(scalar_of("extract", f["ID"], "ID"))
        ext = bool(scalar_of("extract", f["Extended"],
                             "Extended"))
        return (mid, ext) in allowed

    def as_msg_array(dicts, template_fields):
        if not dicts:
            return StructArray(template_fields, [])
        return StructArray(template_fields,
                           [[d] for d in dicts])

    def extract_all(it, a):
        name = "extractAll"
        if len(a) not in (2, 3):
            err(name, "extractAll(message,name) یا "
                "extractAll(message,id,extended) می‌خواهد")
        dicts = msg_dicts(name, a[0]) \
            if isinstance(a[0], StructArray) \
            and a[0].size else []
        fields = a[0].fields if isinstance(
            a[0], StructArray) else []
        selector = match_selector(name, a[1:])
        got = [d for d in dicts if matches(d, selector)]
        rest = [d for d in dicts
                if not matches(d, selector)]
        return multi_out(it, [as_msg_array(got, fields),
                              as_msg_array(rest, fields)])

    def extract_recent(it, a):
        name = "extractRecent"
        if len(a) not in (1, 2, 3):
            err(name, "extractRecent(message[,name|id,"
                "extended]) می‌خواهد")
        dicts = msg_dicts(name, a[0]) \
            if isinstance(a[0], StructArray) \
            and a[0].size else []
        fields = a[0].fields if isinstance(
            a[0], StructArray) else []
        if len(a) > 1:
            selector = match_selector(name, a[1:])
            dicts = [d for d in dicts
                     if matches(d, selector)]
            groups = {}
            for d in dicts:
                if selector[0] == "names":
                    key = d.get("Name")
                else:
                    key = (int(scalar_of(name, d["ID"],
                                         "ID")),
                           bool(scalar_of(name, d["Extended"],
                                          "Extended")))
                groups.setdefault(key, []).append(d)
        else:
            groups = {}
            for d in dicts:
                if d.get("Name"):
                    key = ("name", d["Name"])
                else:
                    key = ("id",
                           int(scalar_of(name, d["ID"],
                                         "ID")),
                           bool(scalar_of(name, d["Extended"],
                                          "Extended")))
                groups.setdefault(key, []).append(d)
        got = []
        for group in groups.values():
            best = max(
                enumerate(group),
                key=lambda p: (scalar_of(
                    name, p[1]["Timestamp"], "Timestamp"),
                    p[0]))[1]
            got.append(best)
        got.sort(key=lambda d: scalar_of(
            name, d["Timestamp"], "Timestamp"))
        return as_msg_array(got, fields)

    def extract_time(it, a):
        name = "extractTime"
        if len(a) != 3:
            err(name, "extractTime(message,starttime,"
                "endtime) می‌خواهد")
        dicts = msg_dicts(name, a[0]) \
            if isinstance(a[0], StructArray) \
            and a[0].size else []
        fields = a[0].fields if isinstance(
            a[0], StructArray) else []
        t0 = scalar_of(name, a[1], "starttime")
        t1 = scalar_of(name, a[2], "endtime")
        if t0 < 0 or t1 < t0:
            err(name, "بازهٔ زمان صعودی و نامنفی باشد")
        got = [d for d in dicts
               if t0 <= scalar_of(name, d["Timestamp"],
                                  "Timestamp") <= t1]
        return as_msg_array(got, fields)

    # ---------- registration ----------
    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("canMessage", can_message("canMessage", "CAN"),
        "message = canMessage(id,extended,datalength)\n"
        "پیام CAN؛ id استاندارد تا 2047 و گسترده تا "
        "536870911، طول 0 تا 8 و با ProtocolMode برابر "
        "'CAN FD' طول‌های FD. صورت پایگاه داده: "
        "canMessage(candb,name).\n"
        "مثال: m = canMessage(2500,true,4); s = m.ID")
    reg("canFDMessage", can_message("canFDMessage", "CAN FD"),
        "message = canFDMessage(id,extended,datalength)\n"
        "پیام CAN FD؛ طول از میان 0 تا 8 و 12 و 16 و 20 و "
        "24 و 32 و 48 و 64.\n"
        "مثال: m = canFDMessage(500,false,12); s = m.Length")
    reg("pack", pack,
        "pack(message,value,startbit,signalsize,byteorder)\n"
        "بسته‌بندی سیگنال در Data پیام؛ startbit جای "
        "کم‌ارزش‌ترین بیت و byteorder از 'LittleEndian' یا "
        "'BigEndian'.\n"
        "مثال: m = canMessage(500,false,8); "
        "pack(m,int16(1000),0,16,'LittleEndian'); "
        "s = m.Data(1)")
    reg("unpack", unpack,
        "value = unpack(message,startbit,signalsize,"
        "byteorder,datatype)\n"
        "گشودن سیگنال از Data پیام با گونهٔ خواسته.\n"
        "مثال: m = canMessage(500,false,8); "
        "pack(m,int16(1000),0,16,'LittleEndian'); "
        "v = unpack(m,0,16,'LittleEndian','int16'); "
        "s = double(v)")
    reg("canDatabase", can_database,
        "candb = canDatabase(dbcFile)\n"
        "دستهٔ فایل پایگاه دادهٔ Vector با پسوند .dbc؛ "
        "Nodes و Messages و MessageInfo.\n"
        "مثال: p = fullfile(tempdir,'taraz558.dbc'); "
        "fid = fopen(p,'w'); "
        "fprintf(fid,'BU_: ECU\\nBO_ 500 M: 8 ECU\\n "
        "SG_ S : 0|8@1+ (1,0) [0|255] \"\" ECU\\n'); "
        "fclose(fid); db = canDatabase(p); "
        "s = numel(db.Messages)")
    reg("messageInfo", message_info,
        "info = messageInfo(candb[,msgName|id,extended])\n"
        "اطلاعات پیام‌های پایگاه دادهٔ CAN.\n"
        "مثال: p = fullfile(tempdir,'taraz558.dbc'); "
        "fid = fopen(p,'w'); "
        "fprintf(fid,'BU_: ECU\\nBO_ 500 M: 8 ECU\\n "
        "SG_ S : 0|8@1+ (1,0) [0|255] \"\" ECU\\n'); "
        "fclose(fid); db = canDatabase(p); "
        "info = messageInfo(db); s = numel(info)")
    reg("signalInfo", signal_info,
        "info = signalInfo(candb,msgName)\n"
        "اطلاعات سیگنال‌های پیام؛ StartBit و SignalSize و "
        "Factor و Offset.\n"
        "مثال: p = fullfile(tempdir,'taraz558.dbc'); "
        "fid = fopen(p,'w'); "
        "fprintf(fid,'BU_: ECU\\nBO_ 500 M: 8 ECU\\n "
        "SG_ S : 0|8@1+ (1,0) [0|255] \"\" ECU\\n'); "
        "fclose(fid); db = canDatabase(p); "
        "info = signalInfo(db,'M'); s = numel(info)")
    reg("nodeInfo", node_info,
        "info = nodeInfo(candb[,nodeName])\n"
        "اطلاعات گره‌های پایگاه دادهٔ CAN.\n"
        "مثال: p = fullfile(tempdir,'taraz558.dbc'); "
        "fid = fopen(p,'w'); "
        "fprintf(fid,'BU_: ECU\\nBO_ 500 M: 8 ECU\\n "
        "SG_ S : 0|8@1+ (1,0) [0|255] \"\" ECU\\n'); "
        "fclose(fid); db = canDatabase(p); "
        "info = nodeInfo(db); s = numel(info)")
    reg("attributeInfo", attribute_info,
        "info = attributeInfo(candb[,attributeName])\n"
        "اطلاعات ویژگی‌های پایگاه دادهٔ CAN.\n"
        "مثال: p = fullfile(tempdir,'taraz558.dbc'); "
        "fid = fopen(p,'w'); "
        "fprintf(fid,'BU_: ECU\\nBO_ 500 M: 8 ECU\\n "
        "SG_ S : 0|8@1+ (1,0) [0|255] \"\" ECU\\n'); "
        "fclose(fid); db = canDatabase(p); "
        "info = attributeInfo(db); s = numel(info)")
    reg("valueTableText", value_table_text,
        "text = valueTableText(db,MsgName,SignalName,"
        "TableVal)\n"
        "متن جدول مقدار سیگنال از پایگاه داده.\n"
        "مثال: p = fullfile(tempdir,'taraz558.dbc'); "
        "fid = fopen(p,'w'); "
        "fprintf(fid,'BU_: ECU\\nBO_ 500 M: 8 ECU\\n "
        "SG_ S : 0|8@1+ (1,0) [0|255] \"\" ECU\\n'); "
        "fclose(fid); db = canDatabase(p); "
        "t = valueTableText(db,'M','S',0); s = numel(t)")
    reg("attachDatabase", attach_database,
        "attachDatabase(message,database)\n"
        "چسباندن پایگاه داده به پیام و گشودن Signals؛ با "
        "[] برداشته می‌شود.\n"
        "مثال: m = canMessage(500,false,8); "
        "attachDatabase(m,[]); s = m.ID")
    reg("canChannel", make_channel("canChannel", "CAN"),
        "canch = canChannel(vendor,device[,index])\n"
        "کانال CAN؛ در این محیط کانال مجازی MathWorks با "
        "BusSpeed پیش‌فرض 500000.\n"
        "مثال: ch = canChannel('MathWorks','Virtual 1',1); "
        "s = ch.BusSpeed")
    reg("canFDChannel", make_channel("canFDChannel",
                                     "CAN FD"),
        "canch = canFDChannel(vendor,device[,index])\n"
        "کانال CAN FD مجازی MathWorks؛ سرعت داوری 500000 و "
        "داده 2000000.\n"
        "مثال: ch = canFDChannel('MathWorks','Virtual 1',1); "
        "s = ch.DataBusSpeed")
    reg("canChannelList", channel_list("CAN"),
        "list = canChannelList\n"
        "جدول دستگاه‌ها و کانال‌های CAN در دسترس.\n"
        "مثال: t = canChannelList(); s = height(t)")
    reg("canFDChannelList", channel_list("CAN FD"),
        "list = canFDChannelList\n"
        "جدول دستگاه‌ها و کانال‌های CAN FD در دسترس.\n"
        "مثال: t = canFDChannelList(); s = height(t)")
    reg("start", start,
        "start(canch)\n"
        "آنلاین‌کردن کانال CAN.\n"
        "مثال: ch = canChannel('MathWorks','Virtual 1',1); "
        "start(ch); s = ch.Running; stop(ch)")
    reg("stop", stop,
        "stop(canch)\n"
        "آفلاین‌کردن کانال CAN.\n"
        "مثال: ch = canChannel('MathWorks','Virtual 1',1); "
        "start(ch); stop(ch); s = ch.Running")
    reg("transmit", transmit,
        "transmit(canch,message)\n"
        "فرستادن پیام روی باس؛ کانال مجازی به کانال دیگر "
        "همان دستگاه می‌رساند.\n"
        "مثال: a = canChannel('MathWorks','Virtual 1',1); "
        "b = canChannel('MathWorks','Virtual 1',2); "
        "start(a); start(b); "
        "transmit(a,canMessage(500,false,8)); "
        "msgs = receive(b,Inf); s = numel(msgs); "
        "stop(a); stop(b)")
    reg("receive", receive,
        "messages = receive(canch[,count])\n"
        "دریافت پیام از باس؛ count برابر Inf همهٔ در دسترس.\n"
        "مثال: a = canChannel('MathWorks','Virtual 1',1); "
        "b = canChannel('MathWorks','Virtual 1',2); "
        "start(a); start(b); "
        "transmit(a,canMessage(500,false,8)); "
        "msgs = receive(b,Inf); s = msgs(1).ID; "
        "stop(a); stop(b)")
    reg("filterAllowAll", filter_fn("all"),
        "filterAllowAll(canch,type)\n"
        "گشودن فیلتر کانال برای گونهٔ 'Standard' یا "
        "'Extended'.\n"
        "مثال: ch = canChannel('MathWorks','Virtual 1',2); "
        "filterAllowAll(ch,'Standard'); "
        "s = numel(ch.FilterHistory)")
    reg("filterAllowOnly", filter_fn("only"),
        "filterAllowOnly(canch,IDs,type)\n"
        "فیلتر کانال برای گذر تنها شناسه‌های خواسته؛ صورت "
        "نام پیام با پایگاه دادهٔ چسبیده به کانال.\n"
        "مثال: ch = canChannel('MathWorks','Virtual 1',2); "
        "filterAllowOnly(ch,[500 2000],'Standard'); "
        "s = numel(ch.FilterHistory)")
    reg("filterBlockAll", filter_fn("block"),
        "filterBlockAll(canch,type)\n"
        "بستن فیلتر کانال برای گونهٔ شناسه.\n"
        "مثال: ch = canChannel('MathWorks','Virtual 1',2); "
        "filterBlockAll(ch,'Extended'); "
        "s = numel(ch.FilterHistory)")
    reg("extractAll", extract_all,
        "[extracted,remainder] = extractAll(message,name)\n"
        "همهٔ نمونه‌های پیام با نام یا id و extended از "
        "آرایهٔ پیام.\n"
        "مثال: m = canMessage(500,false,8); "
        "x = extractAll(m,500,false); s = numel(x)",
        (-1, 2))
    reg("extractRecent", extract_recent,
        "extracted = extractRecent(message[,name|id,"
        "extended])\n"
        "تازه‌ترین نمونهٔ هر پیام یکتا از آرایهٔ پیام.\n"
        "مثال: m = canMessage(500,false,8); "
        "x = extractRecent(m); s = numel(x)")
    reg("extractTime", extract_time,
        "extracted = extractTime(message,starttime,endtime)\n"
        "پیام‌های بازهٔ زمانی فراگیر از آرایهٔ پیام.\n"
        "مثال: m = canMessage(500,false,8); "
        "x = extractTime(m,0,10); s = numel(x)")
    reg("configBusSpeed", config_bus_speed,
        "configBusSpeed(canch,speed)\n"
        "تنظیم سرعت باس پیش از start؛ CAN FD دو سرعت "
        "داوری و داده می‌خواهد.\n"
        "مثال: ch = canChannel('MathWorks','Virtual 1',1); "
        "configBusSpeed(ch,250000); s = ch.BusSpeed")
    return S
